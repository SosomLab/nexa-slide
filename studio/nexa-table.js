// nexa-table.js - 표의 공용 계산(DOM 없음 · 슬라이드 · 시트 · 페이지가 같은 규칙을 쓴다 - PG-134).
//   1단계 = 클립보드로 주고받는 표: 탭 구분 글(엑셀 규칙)과 HTML 표의 칸 배치.
//     tsvField(s)            칸 하나 → 탭·줄바꿈·따옴표가 들었으면 "…" 로 감싸고 " 는 ""
//     toTsv(grid, eol)       글 격자 [[글, …], …] → 탭 구분 글(eol 기본 "\n" · 시트는 "\r\n")
//     parseTsv(text, opt)    탭 구분 글 → 글 격자. 끝의 줄바꿈 하나는 뺀다. opt.pad = 짧은 행을 빈 칸으로 채워 네모로
//                            따옴표 칸 = 칸의 첫 글자가 " 이고 닫는 " 뒤가 탭·줄바꿈·끝일 때만(아니면 글자 그대로 - 엑셀과 같다)
//     layout(tb, opt)        HTML 표(tb.rows[].cells[] · colSpan · rowSpan) → { cells: [{td, r, c, rs, cs}], rows, cols }
//                            합친 칸이 차지한 자리를 건너뛰며 칸마다 격자 자리를 정한다(브라우저와 같은 규칙).
//                            opt.maxCs · opt.maxRs = 상한 · opt.clip = rowspan 이 표 끝을 넘으면 끝까지만
//     toHtml(grid)           글 격자(+ grid.spans [{r, c, rs, cs}]) → <table>(합친 칸은 왼쪽 위에 colspan·rowspan, 덮인 자리는 안 적음)
//   2단계 = 합친 칸(병합): shiftMerges · moveLineMerges · mergesIn · expandRange · rangeGrid · pasteCells · cutRefs(잘라 붙이기 수식 참조)(아래 각 함수 주석)
//   3단계 = 줄 크기:
//     evenSizes(sizes, from, to, opts)  열 너비·행 높이 고르게 - from~to(끝 포함) 구간을 고르게 나눈 새 배열(구간 밖은 그대로)
//                            opts.digits = 반올림 자릿수(없으면 반올림 안 함) · opts.total = 나눌 합(없으면 구간의 지금 합)
//                            opts.keepSum = false 면 모든 칸 = 반올림한 평균(합이 조금 달라질 수 있다 - 페이지 열 비율 %)
//   4단계 = 줄 옮기기 · 경계 끌기: lineOrder · reorderLines · remapLines · boundarySizes(아래 각 함수 주석)
//   5단계 = 테두리 적용(PG-134 ④): cellBoxes(고른 칸 → 병합 인식 상자) · borderSides(상자 + 바깥/안쪽/모두/변 → 칸마다 걸 변)
//   6단계 = 칸 나누기 · 행 정렬(PG-134 ④): gridBoxes(표 전체 칸 상자) · splitCell(N×M 나누기 계획) · sortRows(행 차례) - 페이지 규칙을 옮김
//   7단계 = 칸 합치기 · 범위 붙여넣기(PG-134 ④): mergeTargets(오른쪽 · 아래 이웃) · mergePlan(고른 칸 → N×M 병합 계획) · pastePlan(칸 묶음 → 붙일 자리 · 표 늘리기 · 병합)
//   (시험: tests/nexa_table_check.js · tests/table_cells_plan_check.js)
(function (root) {
  "use strict";
  const esc = (s) => String(s == null ? "" : s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);

  const tsvField = (s) => { s = String(s == null ? "" : s); return /[\t\n"]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s; };
  const toTsv = (grid, eol) => grid.map((row) => row.map(tsvField).join("\t")).join(eol || "\n");

  function parseTsv(text, opt) {
    let t = String(text == null ? "" : text).replace(/\r\n?/g, "\n"); if (t.endsWith("\n")) t = t.slice(0, -1);
    const rows = [[]]; let i = 0, f = "";
    while (i <= t.length) {
      const ch = t[i];
      if (f === "" && ch === '"') {  // 따옴표 칸
        let j = i + 1, s = "";
        for (;;) { if (j >= t.length) break; if (t[j] === '"') { if (t[j + 1] === '"') { s += '"'; j += 2; continue; } j++; break; } s += t[j++]; }
        if (j >= t.length || t[j] === "\t" || t[j] === "\n") { f = s; i = j; continue; }
        f = t.slice(i, j); i = j; continue;  // 닫는 " 뒤에 글이 이어진다 - 따옴표 칸이 아니다(글자 그대로)
      }
      if (ch === undefined) { rows[rows.length - 1].push(f); break; }
      if (ch === "\t") { rows[rows.length - 1].push(f); f = ""; i++; continue; }
      if (ch === "\n") { rows[rows.length - 1].push(f); f = ""; rows.push([]); i++; continue; }
      f += ch; i++;
    }
    if (!(opt && opt.pad)) return rows;
    const w = Math.max(...rows.map((r) => r.length));
    return rows.map((r) => [...r, ...Array.from({ length: w - r.length }, () => "")]);
  }

  // 칸 자리 계산 = HTML 표 읽기 공용 낮은 층(nexa-htmlgrid.js place - PG-159 · 세 화면이 이 파일보다 먼저 싣는다 · node 시험은 require)
  const HG = root.NexaHtmlGrid || (typeof module !== "undefined" && typeof require === "function" ? require("./nexa-htmlgrid.js") : null);
  function layout(tb, opt) {
    opt = opt || {};
    const P = HG.place([...tb.rows], (tr) => tr.cells, (td, r, n) => {
      let cs = Math.max(1, +td.colSpan || 1), rs = Math.max(1, +td.rowSpan || 1);
      if (opt.maxCs) cs = Math.min(cs, opt.maxCs);
      if (opt.maxRs) rs = Math.min(rs, opt.maxRs);
      if (opt.clip) rs = Math.min(rs, n - r);
      // 엑셀은 옆 칸으로 넘쳐 보이는 글을 colspan + mso-ignore:colspan 으로 적는다 - 병합이 아니다(자리만 차지하고 나머지 칸은 빈칸)
      return /mso-ignore\s*:\s*colspan/i.test(td.getAttribute("style") || "") ? { rs, cs: 1, occ: cs } : { rs, cs };
    });
    return { cells: P.cells.map(({ td, r, c, rs, cs }) => ({ td, r, c, rs, cs })), rows: P.rows, cols: P.cols };
  }

  function toHtml(grid) {
    const sp = grid.spans || [], at = (i, j) => sp.find((x) => x.r === i && x.c === j), covered = (i, j) => sp.some((x) => i >= x.r && i < x.r + x.rs && j >= x.c && j < x.c + x.cs && !(i === x.r && j === x.c));
    return "<table>" + grid.map((row, i) => "<tr>" + row.map((v, j) => { if (covered(i, j)) return ""; const m = at(i, j); return "<td" + (m && m.cs > 1 ? ` colspan="${m.cs}"` : "") + (m && m.rs > 1 ? ` rowspan="${m.rs}"` : "") + ">" + esc(v).replace(/\n/g, '<br style="mso-data-placement:same-cell">') + "</td>"; }).join("") + "</tr>").join("") + "</table>";
  }  // 칸 안 줄바꿈 - 엑셀이 아래 행으로 나누지 않게(엑셀이 쓰는 표기 · 워드·브라우저에는 그냥 줄바꿈)

  // ---------------------------------------------------------------- 2단계 - 합친 칸(병합)의 계산. 병합 하나 = { r, c, rs, cs }(왼쪽 위 자리 + 크기 · layout · toHtml 의 spans 와 같은 꼴)
  //   화면마다 표기는 다르다(슬라이드 merge [[r, c, rs, cs]] · span [rs, cs] / 시트 "B2:C3" / 페이지 colspan · rowspan) - 어댑터가 이 꼴로 바꿔 부른다.
  const AX = (axis) => (axis === "r" ? ["r", "rs"] : ["c", "cs"]);
  /** 행·열을 넣거나(n > 0 - at 앞에 n 줄) 지울 때(n < 0 - at 부터 |n| 줄) 병합이 가야 할 자리 - 시트(sheet.js shiftAxis · sheet_struct.py)의 규칙.
   *  넣는 자리가 병합 안이면 늘어나고, 지우는 줄이 병합 안이면 줄어들고(시작 줄이 지워지면 남은 줄로), 통째로 지워지거나 1×1 이 되면 없어진다. */
  function shiftMerges(ms, axis, at, n) {
    const [p, s] = AX(axis), out = [];
    for (const m of ms || []) {
      let a = m[p], b = m[p] + m[s] - 1;
      if (n > 0) { if (a >= at) a += n; if (b >= at) b += n; }
      else if (n < 0) {
        const cnt = -n, end = at + cnt - 1;
        if (a >= at && b <= end) continue;
        const na = a > end ? a - cnt : a >= at ? at : a, nb = b > end ? b - cnt : b >= at ? at - 1 : b; a = na; b = nb;
      }
      const o = { ...m, [p]: a, [s]: b - a + 1 };
      if (o.rs > 1 || o.cs > 1) out.push(o);
    }
    return out;
  }
  /** 줄 from 을 to 자리로 옮길 때의 병합 - 병합을 가르게 되면(병합 안의 줄을 빼내거나 병합 사이에 끼워 넣기) null = 옮기지 않는다(페이지 moveRow 와 같은 규칙) */
  function moveLineMerges(ms, axis, from, to, n) {
    const [p, s] = AX(axis), order = Array.from({ length: n }, (_, i) => i); order.splice(from, 1); order.splice(to, 0, from);
    const at = new Map(order.map((old, nw) => [old, nw])), out = [];
    for (const m of ms || []) {
      const ks = []; for (let i = 0; i < m[s]; i++) ks.push(at.has(m[p] + i) ? at.get(m[p] + i) : m[p] + i);
      const lo = Math.min(...ks);
      if (ks.some((k, i) => k !== lo + i)) return null;  // 줄 순서가 바뀌거나 사이가 벌어진다
      out.push({ ...m, [p]: lo });
    }
    return out;
  }
  /** 사각 범위 {r0, c0, r1, c1}(끝 포함)과 겹치는 병합들 */
  const mergesIn = (R, ms) => (ms || []).filter((m) => m.r <= R.r1 && m.r + m.rs - 1 >= R.r0 && m.c <= R.c1 && m.c + m.cs - 1 >= R.c0);
  /** 범위를 걸친 병합까지 넓힌다(더 넓어지지 않을 때까지 - 시트 expandForMerges · 페이지 rangeIds 와 같은 뜻) */
  function expandRange(R, ms) {
    let g = { ...R };
    for (;;) {
      const n = { ...g };
      for (const m of mergesIn(g, ms)) { n.r0 = Math.min(n.r0, m.r); n.c0 = Math.min(n.c0, m.c); n.r1 = Math.max(n.r1, m.r + m.rs - 1); n.c1 = Math.max(n.c1, m.c + m.cs - 1); }
      if (n.r0 === g.r0 && n.c0 === g.c0 && n.r1 === g.r1 && n.c1 === g.c1) return g;
      g = n;
    }
  }

  /** 범위 R {r0, c0, r1, c1}(끝 포함)의 글 격자 - text(r, c) 로 글을 읽는다. 합친 칸은 왼쪽 위 자리에만 글(덮인 자리는 빈 글),
   *  grid.spans = 범위 안으로 자른 병합(격자 기준 자리) → toTsv · toHtml 에 그대로 넘긴다 */
  function rangeGrid(R, text, ms) {
    const hit = mergesIn(R, ms), covered = (r, c) => hit.some((m) => r >= m.r && r < m.r + m.rs && c >= m.c && c < m.c + m.cs && !(r === m.r && c === m.c));
    const grid = [];
    for (let r = R.r0; r <= R.r1; r++) { const row = []; for (let c = R.c0; c <= R.c1; c++) row.push(covered(r, c) ? "" : String(text(r, c) == null ? "" : text(r, c))); grid.push(row); }
    grid.spans = hit.filter((m) => m.r >= R.r0 && m.c >= R.c0).map((m) => ({ r: m.r - R.r0, c: m.c - R.c0, rs: Math.min(m.rs, R.r1 - m.r + 1), cs: Math.min(m.cs, R.c1 - m.c + 1) })).filter((m) => m.rs > 1 || m.cs > 1);
    return grid;
  }
  /** 글 격자를 범위 R 의 왼쪽 위부터 붙일 때 바뀔 칸 - { cells: [[r, c, 글]], clipped }. 표(nr × nc) 밖으로 나가는 부분은 버리고 clipped = true.
   *  격자가 한 칸(1×1)이면 범위 R 의 모든 칸에 그 글을 채운다(시트 · 페이지와 같은 규칙) */
  function pasteCells(grid, R, nr, nc) {
    const cells = [];
    if (grid.length === 1 && grid[0].length === 1) { for (let r = R.r0; r <= Math.min(R.r1, nr - 1); r++) for (let c = R.c0; c <= Math.min(R.c1, nc - 1); c++) cells.push([r, c, grid[0][0]]); return { cells, clipped: false }; }
    let clipped = false;
    grid.forEach((row, i) => row.forEach((v, j) => { const r = R.r0 + i, c = R.c0 + j; if (r < nr && c < nc) cells.push([r, c, v]); else clipped = true; }));
    return { cells, clipped };
  }
  /** 잘라 붙이기(시트 F7)의 수식 참조 - 참조 끝점들(ends = [{ r, c, ra, ca }] - 칸 하나 또는 범위의 두 끝 · r/c 가 null 이면 행 · 열 전체)이
   *  잘라낸 범위 g({ r1, c1, r2, c2 }) 안을 가리키면 dr · dc 만큼 옮긴 새 끝점들, 아니면 ends 그대로(Excel 과 같게 $ 절대 참조도 따라간다).
   *  범위 참조는 범위 전체가 g 안일 때만 따라간다(일부만 옮긴 범위 · 열 전체 A:A · 행 전체 3:5 는 그대로 - DP 후보) */
  function cutRefs(ends, g, dr, dc) {
    if (!ends || !ends.length || ends.some((e) => e.r == null || e.c == null)) return ends;
    if (!ends.every((e) => e.r >= g.r1 && e.r <= g.r2 && e.c >= g.c1 && e.c <= g.c2)) return ends;
    return ends.map((e) => ({ ...e, r: e.r + dr, c: e.c + dc }));
  }

  // ---------------------------------------------------------------- 3단계 - 줄 크기(열 너비 · 행 높이)
  /** 크기 배열에서 from~to(끝 포함) 구간을 고르게 나눈 새 배열 - 구간 밖은 그대로, from > to 거나 범위 밖이면 원본 복사.
   *  기본 = 구간의 합(opts.total 이 있으면 그 값)을 유지: 모든 칸 = 반올림한 평균, 반올림 나머지(단위의 배수)는 끝 칸부터 한 단위씩 몰아
   *  합이 변하지 않게 한다(나머지가 한 단위 이하면 마지막 칸만 · 구간 안 값의 차는 반올림 단위 이하).
   *  합이 반올림 단위의 배수가 아니면(opts.digits 보다 잘게 적힌 값) 그 끝수만큼은 합이 달라진다(단위의 절반 이하).
   *  opts.keepSum = false = 나머지를 맞추지 않는다(모든 칸 = 반올림한 평균 - 페이지 "열 너비 고르게"의 % 규칙) */
  function evenSizes(sizes, from, to, opts) {
    const o = opts || {}, out = Array.from(sizes || [], Number), n = out.length;
    if (!Number.isInteger(from) || !Number.isInteger(to) || from > to || from < 0 || to >= n) return out;
    const k = to - from + 1, f = o.digits == null ? 0 : 10 ** o.digits, rd = (v) => (f ? Math.round(v * f) / f : v);
    let total = 0; if (o.total != null) total = +o.total; else for (let i = from; i <= to; i++) total += out[i];
    const each = rd(total / k);
    for (let i = from; i <= to; i++) out[i] = each;
    if (f && o.keepSum !== false) {
      const m = Math.round((total - each * k) * f);  // 남거나 모자란 단위 수(|m| ≤ k/2)
      for (let j = 0; j < Math.abs(m); j++) out[to - j] = rd(each + Math.sign(m) / f);
    }
    return out;
  }

  // 4단계 = 줄 옮기기 · 경계 끌기(슬라이드 표에서 옮겨 온 계산 - PG-134 ③ · DOM · 모델 없음)
  /** 줄 from 을 to 자리로 옮긴 새 순서 - order[새 자리] = 옛 자리. 옮길 수 없으면(같은 자리 · 범위 밖) null */
  function lineOrder(n, from, to) {
    if (!(n > 0) || from === to || from < 0 || to < 0 || from >= n || to >= n) return null;
    const order = Array.from({ length: n }, (_, i) => i); order.splice(from, 1); order.splice(to, 0, from);
    return order;
  }
  /** 줄마다 하나씩 든 배열을 새 순서로(길이가 줄 수와 다르면 그대로 - 짧게 적어 둔 속성 배열) */
  const reorderLines = (arr, order) => (Array.isArray(arr) && arr.length === order.length ? order.map((o) => arr[o]) : arr);
  /** 줄 번호를 든 항목 목록([[r, c, …], …] - 칸 채움 · 칸 테두리)의 idx 자리(0 = 행 · 1 = 열) 번호를 새 순서로. null · "*"(모든 줄)은 그대로 */
  function remapLines(list, idx, order) {
    const remap = new Map(order.map((old, nw) => [old, nw]));
    return (list || []).map((m) => { const v = m[idx]; if (v == null || v === "*") return m; const o = [...m]; o[idx] = remap.has(+v) ? remap.get(+v) : +v; return o; });
  }
  /** 경계 끌기 - 경계 idx(1 ~ 줄 수-1)를 pos 로 옮겼을 때의 줄 크기 배열. edges = 시작 때의 경계 자리(줄 수 + 1개 · 오름차순).
   *  이웃한 두 줄만 바뀌고 합은 그대로. opts.min = 줄의 최소 크기(기본 16) · opts.digits = 반올림 자릿수(기본 1) */
  function boundarySizes(edges, idx, pos, opts) {
    const o = opts || {}, min = o.min == null ? 16 : o.min, f = Math.pow(10, o.digits == null ? 1 : o.digits);
    const lo = edges[idx - 1] + min, hi = edges[idx + 1] - min, np = Math.max(lo, Math.min(hi, pos)), sizes = [];
    for (let k = 0; k < edges.length - 1; k++) sizes.push(k === idx - 1 ? np - edges[k] : k === idx ? edges[k + 1] - np : edges[k + 1] - edges[k]);
    return sizes.map((v) => Math.round(v * f) / f);
  }

  /** 고른 칸 [[r, c], …] → 칸 상자 [{r, c, rs, cs}] - 합친 칸(ms [{r, c, rs, cs}])에 든 자리는 그 병합의 왼쪽 위 상자 하나로(처음 나온 순서 · 겹침 없음) */
  function cellBoxes(cells, ms) {
    const out = [], seen = new Set();
    for (const [r, c] of cells || []) {
      const m = (ms || []).find((x) => r >= x.r && r < x.r + x.rs && c >= x.c && c < x.c + x.cs), b = m ? { r: m.r, c: m.c, rs: m.rs, cs: m.cs } : { r, c, rs: 1, cs: 1 }, k = b.r + "," + b.c;
      if (!seen.has(k)) { seen.add(k); out.push(b); }
    }
    return out;
  }
  /** 테두리 걸 변(PG-134 ④ - 워드의 "테두리"와 같은 자리) - 칸 상자들 boxes [{r, c, rs, cs}] 의 바깥 테두리(모든 상자를 감싼 사각형) 기준으로
   *  where = box(바깥) · inner(안쪽 - 바깥 테두리에 닿지 않은 변) · all(모두) · top · bottom · left · right(바깥 테두리의 그 변)
   *  → [{r, c, rs, cs, sides}] (boxes 순서 그대로 · sides = "T" "B" "L" "R" 이 그 순서로 든 글 · 걸 변이 없으면 "") */
  function borderSides(boxes, where) {
    const bx = boxes || []; if (!bx.length) return [];
    let r0 = Infinity, r1 = -Infinity, c0 = Infinity, c1 = -Infinity;  // 펼치기(Math.min(...))는 칸이 아주 많으면(시트 전체 고르기) 인자 수를 넘는다
    for (const y of bx) { r0 = Math.min(r0, y.r); r1 = Math.max(r1, y.r + y.rs); c0 = Math.min(c0, y.c); c1 = Math.max(c1, y.c + y.cs); }
    const out = where === "box", inn = where === "inner", all = where === "all";
    return bx.map((y) => {
      const T0 = y.r === r0, B0 = y.r + y.rs === r1, L0 = y.c === c0, R0 = y.c + y.cs === c1;
      let s = "";
      if (all || ((out || where === "top") && T0) || (inn && !T0)) s += "T";
      if (all || ((out || where === "bottom") && B0) || (inn && !B0)) s += "B";
      if (all || ((out || where === "left") && L0) || (inn && !L0)) s += "L";
      if (all || ((out || where === "right") && R0) || (inn && !R0)) s += "R";
      return { r: y.r, c: y.c, rs: y.rs, cs: y.cs, sides: s };
    });
  }

  // 6단계 = 칸 나누기 · 행 정렬(PG-134 ④ - 페이지 표 tSplitCell · tableSort 의 규칙을 옮겨 왔다 · 세 편집기가 같은 계산)
  /** 표 전체의 칸 상자 [{r, c, rs, cs}] - 병합(ms)에 든 자리는 그 병합 하나, 나머지는 1×1(왼쪽 위 자리의 읽는 순서 - 행 → 열) */
  function gridBoxes(nr, nc, ms) {
    const own = Array.from({ length: nr }, () => Array(nc).fill(null)), out = [];
    for (const m of ms || []) for (let i = m.r; i < Math.min(nr, m.r + m.rs); i++) for (let j = m.c; j < Math.min(nc, m.c + m.cs); j++) if (i >= 0 && j >= 0 && !own[i][j]) own[i][j] = m;
    for (let i = 0; i < nr; i++) for (let j = 0; j < nc; j++) { const m = own[i][j]; if (!m) out.push({ r: i, c: j, rs: 1, cs: 1 }); else if (m.r === i && m.c === j) out.push({ r: m.r, c: m.c, rs: m.rs, cs: m.cs }); }
    return out;
  }
  /** 칸 나누기(워드의 셀 분할 - 페이지 tSplitCell 의 규칙) - 표 grid {rows, cols, merges [{r, c, rs, cs}]} 의 (r, c) 자리 칸을 n열 × m행으로.
   *  칸이 걸친 열(행)이 n(m)보다 적으면 칸의 마지막 열(행)을 하나씩 둘로 가른다(그 열을 지나는 다른 칸은 한 칸 넓어져 합친 칸이 된다 · 새 열은 가른 열 바로 뒤).
   *  그 뒤 칸이 걸친 열 수를 n 조각으로 나눈다(앞 조각부터 하나씩 더 - 합친 4열을 3조각 = 2 · 1 · 1). 행도 같다. 글은 첫 조각(왼쪽 위)에 두는 것이 화면 쪽 규칙.
   *  → { rows, cols(새 크기), box(옛 칸 상자), colSplits · rowSplits(가른 옛→새 번호를 차례로 - 각 k 뒤에 한 줄이 생긴다),
   *      colFrom · rowFrom(새 줄 → 옛 줄 · 가른 조각은 같은 옛 줄), colAt · rowAt(옛 줄 → 새 첫 줄), cw · rh(조각 열 수 · 행 수 배열),
   *      parts [{r, c, rs, cs}](조각 - 읽는 순서 · 첫 조각 = 원래 칸), merges(나눈 뒤 표 전체의 병합) } | null(자리 · n · m 이 틀림) */
  function splitCell(grid, r, c, n, m) {
    let nr = grid.rows, nc = grid.cols;
    if (!(n >= 1 && m >= 1 && Number.isInteger(n) && Number.isInteger(m)) || !(r >= 0 && c >= 0 && r < nr && c < nc)) return null;
    const boxes = gridBoxes(nr, nc, grid.merges), b = boxes.find((q) => r >= q.r && r < q.r + q.rs && c >= q.c && c < q.c + q.cs); if (!b) return null;
    const box = { ...b }, colSplits = [], rowSplits = [], colFrom = Array.from({ length: nc }, (_, i) => i), rowFrom = Array.from({ length: nr }, (_, i) => i);
    while (b.cs < n) {  // 칸의 마지막 열을 둘로 가른다
      const k = b.c + b.cs - 1;
      for (const q of boxes) { if (q.c <= k && k < q.c + q.cs) q.cs++; else if (q.c > k) q.c++; }
      colSplits.push(k); colFrom.splice(k + 1, 0, colFrom[k]); nc++;
    }
    while (b.rs < m) {  // 칸의 마지막 행을 둘로 가른다
      const k = b.r + b.rs - 1;
      for (const q of boxes) { if (q.r <= k && k < q.r + q.rs) q.rs++; else if (q.r > k) q.r++; }
      rowSplits.push(k); rowFrom.splice(k + 1, 0, rowFrom[k]); nr++;
    }
    const part = (tot, k) => Array.from({ length: k }, (_, i) => Math.floor(tot / k) + (i < tot % k ? 1 : 0)), cw = part(b.cs, n), rh = part(b.rs, m), parts = [];
    for (let i = 0, rr = b.r; i < m; rr += rh[i], i++) for (let j = 0, cc = b.c; j < n; cc += cw[j], j++) parts.push({ r: rr, c: cc, rs: rh[i], cs: cw[j] });
    const all = boxes.filter((q) => q !== b).concat(parts).sort((x, y) => x.r - y.r || x.c - y.c);
    const firstAt = (from, len) => Array.from({ length: len }, (_, o) => from.indexOf(o));
    return { rows: nr, cols: nc, box, colSplits, rowSplits, colFrom, rowFrom, colAt: firstAt(colFrom, grid.cols), rowAt: firstAt(rowFrom, grid.rows), cw, rh, parts, merges: all.filter((q) => q.rs > 1 || q.cs > 1) };
  }
  /** 글이 수로 읽히는가(페이지 tableSort 와 같은 규칙 - 천 단위 쉼표 · 끝의 % 를 받는다) → 수 | null */
  const sortNum = (v) => (/^-?[\d,]*\.?\d+%?$/.test(v) ? parseFloat(v.replace(/[,%]/g, "")) : null);
  /** 행 정렬(페이지 tableSort 의 규칙) - rows = 글 격자(rows[i][col] = 그 행의 열쇠 글 · 앞뒤 빈칸은 뺀다), opt = { desc, head(행마다 머리글이면 참인 배열), merges }.
   *  머리글 행은 원래 차례대로 맨 위에 모으고, 나머지를 열쇠로 안정 정렬한다: 둘 다 수면 수로, 아니면 글자 순(ko · 숫자 섞임은 자연스러운 순서) · 빈 칸은 오름 · 내림 모두 맨 아래.
   *  → { order(새 자리 → 옛 행) | null, reason("merge" = 합친 칸이 있는 표는 정렬하지 않는다 - 페이지와 같다) } */
  function sortRows(rows, col, opt) {
    const o = opt || {}, list = rows || [];
    if ((o.merges || []).some((m) => m.rs > 1 || m.cs > 1)) return { order: null, reason: "merge" };
    const key = (i) => { const v = (list[i] || [])[col]; return (v == null ? "" : String(v)).trim(); }, isHead = (i) => !!(o.head && o.head[i]);
    const idx = list.map((_, i) => i), head = idx.filter(isHead), body = idx.filter((i) => !isHead(i));
    body.sort((a, b) => {
      const p1 = key(a), p2 = key(b); if (!p1 || !p2) return p1 ? -1 : p2 ? 1 : 0;
      const n1 = sortNum(p1), n2 = sortNum(p2), c = n1 !== null && n2 !== null ? n1 - n2 : p1.localeCompare(p2, "ko", { numeric: true });
      return o.desc ? -c : c;
    });
    return { order: [...head, ...body], reason: "" };
  }

  // 7단계 = 칸 합치기 · 범위 붙여넣기 배치(PG-134 ④ - 페이지 mergeRange · mergeTargets · pasteGrid, 시트 pasteText 의 규칙을 계산만 모았다)
  /** 합칠 수 있는 이웃(페이지 mergeTargets 와 같은 규칙) - (r, c) 자리 칸 상자의 오른쪽 = 같은 행에서 바로 붙어 시작하고 행 수가 같은 칸 ·
   *  아래 = 바로 아래 행에서 같은 열로 시작하고 열 수가 같은 칸 → { box, right: 상자 | null, below: 상자 | null } | null(자리가 표 밖) */
  function mergeTargets(nr, nc, ms, r, c) {
    if (!(r >= 0 && c >= 0 && r < nr && c < nc)) return null;
    const bx = gridBoxes(nr, nc, ms), box = bx.find((q) => r >= q.r && r < q.r + q.rs && c >= q.c && c < q.c + q.cs); if (!box) return null;
    const right = bx.find((q) => q.r === box.r && q.c === box.c + box.cs && q.rs === box.rs) || null;
    const below = bx.find((q) => q.c === box.c && q.r === box.r + box.rs && q.cs === box.cs) || null;
    return { box, right, below };
  }
  /** 고른 칸 합치기 계획(워드 · 파워포인트 · 페이지 '고른 칸 합치기' · 시트 병합과 같은 결과) - 고른 칸 [[r, c], …] · 표의 병합 ms [{r, c, rs, cs}].
   *  고른 칸의 바깥 사각형 안에 고르지 않은 자리가 있으면(Ctrl 로 띄엄띄엄 고름) 합치지 않는다(reason "rect" - 페이지와 같은 거절).
   *  사각형에 반쯤 걸친 옛 병합이 있으면 그 병합까지 넓혀(expandRange) 하나로 - 걸친 옛 병합은 모두 없앤다. 넓힌 뒤에도 한 칸이면 reason "one".
   *  → { R(합칠 범위 {r0, c0, r1, c1}), box(새 병합 {r, c, rs, cs}), merges(합친 뒤 표 전체의 병합), from([[r, c]] - 범위 안 칸들의 왼쪽 위 자리 · 읽는 순서 · 첫째 = 남는 칸 - 글을 이 순서로 모은다), reason: "" }
   *    | { reason: "rect" | "one" | "none" } */
  function mergePlan(cells, ms) {
    const list = cells || []; if (!list.length) return { reason: "none" };
    let r0 = Infinity, r1 = -Infinity, c0 = Infinity, c1 = -Infinity;
    for (const [r, c] of list) { r0 = Math.min(r0, r); r1 = Math.max(r1, r); c0 = Math.min(c0, c); c1 = Math.max(c1, c); }
    const boxes = cellBoxes(list, ms), inBox = (r, c) => boxes.some((b) => r >= b.r && r < b.r + b.rs && c >= b.c && c < b.c + b.cs);
    for (let r = r0; r <= r1; r++) for (let c = c0; c <= c1; c++) if (!inBox(r, c)) return { reason: "rect" };
    const R = expandRange({ r0, c0, r1, c1 }, ms);
    if (R.r0 === R.r1 && R.c0 === R.c1) return { reason: "one" };
    const hit = new Set(mergesIn(R, ms)), box = { r: R.r0, c: R.c0, rs: R.r1 - R.r0 + 1, cs: R.c1 - R.c0 + 1 };
    if (hit.size === 1 && [...hit].every((m) => m.r === box.r && m.c === box.c && m.rs === box.rs && m.cs === box.cs)) return { reason: "one" };  // 이미 그 범위 하나로 합친 칸
    const from = gridBoxes(R.r1 + 1, R.c1 + 1, ms).filter((q) => q.r >= R.r0 && q.c >= R.c0).map((q) => [q.r, q.c]);
    return { R, box, merges: (ms || []).filter((m) => !hit.has(m)).concat([box]), from, reason: "" };
  }
  /** 칸 묶음을 표 칸 범위에 붙이는 배치(시트 pasteText · 페이지 pasteGrid · 슬라이드 cellsPasteBlock 공용 계산 - 칸 내용은 부르는 쪽이 넣는다).
   *  h × w = 묶음 크기(행 수 · 가장 긴 행의 칸 수) · R = 고른 범위 {r0, c0, r1, c1} · 표 nr × nc. opt = {
   *    ms: 표의 병합 [{r, c, rs, cs}] · spans: 묶음 안의 병합(묶음 기준 자리) · sel: 고른 칸 [[r, c]](한 칸짜리 채우기 - 없으면 R 의 모든 칸) ·
   *    grow: { r, c }(모자라면 늘릴지 - 기본 둘 다) · max: { r, c }(늘릴 상한 - 기본 60 × 30) }.
   *  규칙: 묶음이 한 칸(1×1)이면 고른 칸 모두에 채운다(합친 칸에 가려진 자리는 건너뜀 · 병합 그대로 · 표 크기 그대로).
   *    아니면 고른 범위의 왼쪽 위부터 - 표가 모자라면 상한까지 늘리고, 그래도 밖이면 버린다(clipped).
   *    묶음에 병합이 있으면 붙인 범위에 걸친 표의 옛 병합을 없애고 묶음의 병합을 그 자리에(범위 끝에서 자름 - 시트와 같다) · 병합 안의 가려진 자리도 비운다.
   *    묶음에 병합이 없으면 표의 병합은 그대로 · 가려진 자리는 건너뛴다(페이지와 같다).
   *  → { rows, cols(붙인 뒤 표 크기), put: [[r, c, i, j]](표 자리 ← 묶음 자리), merges(붙인 뒤 표의 병합), mergesChanged, rect(붙인 범위), clipped(버린 칸이 있다), fill(한 칸 채우기) } */
  function pastePlan(h, w, R, nr, nc, opt) {
    const o = opt || {}, ms = o.ms || [], spans = (o.spans || []).filter((m) => m.rs > 1 || m.cs > 1);
    const cov = (list) => (r, c) => list.some((m) => r >= m.r && r < m.r + m.rs && c >= m.c && c < m.c + m.cs && !(r === m.r && c === m.c));
    if (!(h > 0 && w > 0)) return { rows: nr, cols: nc, put: [], merges: ms, mergesChanged: false, rect: null, clipped: false, fill: false };
    if (h === 1 && w === 1) {
      const hid = cov(ms), sel = o.sel && o.sel.length ? o.sel : (() => { const a = []; for (let r = R.r0; r <= R.r1; r++) for (let c = R.c0; c <= R.c1; c++) a.push([r, c]); return a; })();
      const put = sel.filter(([r, c]) => r >= 0 && c >= 0 && r < nr && c < nc && !hid(r, c)).map(([r, c]) => [r, c, 0, 0]);
      return { rows: nr, cols: nc, put, merges: ms, mergesChanged: false, rect: { r0: R.r0, c0: R.c0, r1: Math.min(R.r1, nr - 1), c1: Math.min(R.c1, nc - 1) }, clipped: false, fill: true };
    }
    const g = o.grow || { r: true, c: true }, mx = o.max || { r: 60, c: 30 };
    const rows = g.r ? Math.max(nr, Math.min(mx.r, R.r0 + h)) : nr, cols = g.c ? Math.max(nc, Math.min(mx.c, R.c0 + w)) : nc;
    const rect = { r0: R.r0, c0: R.c0, r1: Math.min(rows - 1, R.r0 + h - 1), c1: Math.min(cols - 1, R.c0 + w - 1) }, clipped = R.r0 + h > rows || R.c0 + w > cols;
    let merges = ms, hid;
    if (spans.length) {
      const keep = ms.filter((m) => !(m.r <= rect.r1 && m.r + m.rs - 1 >= rect.r0 && m.c <= rect.c1 && m.c + m.cs - 1 >= rect.c0));
      const add = spans.map((m) => ({ r: rect.r0 + m.r, c: rect.c0 + m.c, rs: Math.min(m.rs, rect.r1 - (rect.r0 + m.r) + 1), cs: Math.min(m.cs, rect.c1 - (rect.c0 + m.c) + 1) })).filter((m) => m.r <= rect.r1 && m.c <= rect.c1 && (m.rs > 1 || m.cs > 1));
      merges = keep.concat(add); hid = () => false;
    } else hid = cov(ms);
    const put = [];
    for (let i = 0; i <= rect.r1 - rect.r0; i++) for (let j = 0; j <= rect.c1 - rect.c0; j++) { const r = rect.r0 + i, c = rect.c0 + j; if (!hid(r, c)) put.push([r, c, i, j]); }
    return { rows, cols, put, merges, mergesChanged: merges !== ms, rect, clipped, fill: false };
  }

  root.NexaTable = { tsvField, toTsv, parseTsv, layout, toHtml, shiftMerges, moveLineMerges, mergesIn, expandRange, rangeGrid, pasteCells, cutRefs, evenSizes, lineOrder, reorderLines, remapLines, boundarySizes, cellBoxes, borderSides, gridBoxes, splitCell, sortNum, sortRows, mergeTargets, mergePlan, pastePlan };
  if (typeof module !== "undefined" && module.exports) module.exports = root.NexaTable;
})(typeof window !== "undefined" ? window : globalThis);
