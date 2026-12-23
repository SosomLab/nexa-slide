/* nexa-slide 시트 차트 - 탭의 떠 있는 개체(drawings)에 {type:"chart"} 를 더한다. 새로 만들지 않고 잇는다:
   - 모형 = 슬라이드 차트 요소의 필드(chart · title · legend · labels · colors · numFmt · lineSeries · secondaryAxis · axisTitle · catTitle · axisMax · grid · size …)
     + 시트 것: range(데이터 범위 "A1:D6" · 다른 탭은 "'탭'!A1:D6") · byRow(계열이 행) · at/dx/dy/w/h(그림 · 도형과 같은 앵커).
     range 가 없으면 categories · series(슬라이드와 같은 꼴 - 가져온 차트 중 범위로 못 읽은 것)를 그대로 그린다.
   - 화면 = render.js 의 차트 그리기(Render.elChart · chartKinds - 슬라이드와 같은 함수). 값은 범위에서 그릴 때마다 읽는다(계산 결과 값 · 숨긴 행 · 열은 빼고 - 엑셀 기본과 같다)
   - XLSX = export_xlsx.chart_options(같은 규칙 · 같은 색 PALETTE) · 가져오기 = sheet_import.import_charts(clip_paste._chart 를 다시 쓴다)
   범위 → 데이터 규칙(rangeData)은 순수 함수 - tests/sheet_chart_check.js 가 시험한다. 파이썬 쪽 같은 규칙 = export_xlsx.chart_series */
(function (root) {
  "use strict";
  /** 계열 색 기본 - 엑셀 기본 테마(Office)의 강조 색 차례. 화면과 XLSX 가 같은 색을 쓴다(export_xlsx.CHART_COLORS) */
  const PALETTE = ["#4472C4", "#ED7D31", "#A5A5A5", "#FFC000", "#5B9BD5", "#70AD47", "#264478", "#9E480E", "#636363", "#997300"];
  /** Render 의 색 토큰 - 시트 화면은 덱 토큰이 없다. 글 · 축 · 눈금선만 쓴다(엑셀 기본 차트의 회색 차례) */
  const TOKENS = { colors: { primary: PALETTE[0], "on-surface": "#404040", "on-surface-variant": "#595959", "outline-variant": "#D9D9D9", surface: "#FFFFFF" } };
  /** 모형에 남기는 차트 필드(슬라이드 차트와 같은 이름) - 속성 패널 · 복사 · 가져오기가 이 목록만 옮긴다 */
  const FIELDS = ["chart", "title", "legend", "labels", "colors", "numFmt", "numFmt2", "lineSeries", "secondaryAxis", "axisTitle", "axisTitle2", "catTitle", "axisMax", "axisMax2", "grid", "size"];
  const R = () => root.Render;
  const kinds = () => (R() && R().chartKinds) || [["column", "▮▮", "세로 막대"]];

  // ---------------------------------------------------------------- 범위 글
  const colIndex = (s) => { let n = 0; for (const ch of s.toUpperCase()) n = n * 26 + (ch.charCodeAt(0) - 64); return n - 1; };
  const colName = (c) => { let s = ""; c += 1; while (c > 0) { const m = (c - 1) % 26; s = String.fromCharCode(65 + m) + s; c = Math.floor((c - 1) / 26); } return s; };
  /** "A1:D6" · "$A$1:$D$6" · "탭!A1:D6" · "'내 탭'!A1:D6" · "B2"(한 칸) → { sheet(이름 | null), r1, c1, r2, c2 } | null */
  function splitRef(s) {
    const m = /^\s*(?:(?:'((?:[^']|'')+)'|([^'!:]+))!)?\$?([A-Za-z]{1,3})\$?(\d+)(?::\$?([A-Za-z]{1,3})\$?(\d+))?\s*$/.exec(String(s == null ? "" : s));
    if (!m) return null;
    const sheet = m[1] != null ? m[1].replace(/''/g, "'") : m[2] != null ? m[2].trim() : null;
    const a = { r: +m[4] - 1, c: colIndex(m[3]) }, b = m[5] ? { r: +m[6] - 1, c: colIndex(m[5]) } : a;
    if (a.r < 0 || b.r < 0) return null;
    return { sheet, r1: Math.min(a.r, b.r), c1: Math.min(a.c, b.c), r2: Math.max(a.r, b.r), c2: Math.max(a.c, b.c) };
  }
  /** 탭 이름을 참조에 쓸 꼴 - 글자 · 숫자 · _ 만이고 숫자로 시작하지 않으면 그대로, 아니면 작은따옴표(안의 ' 는 '') */
  const quoteSheet = (n) => (/^[A-Za-z_À-￿][\w.À-￿]*$/.test(n) && !/^[A-Za-z]{1,3}\d+$/.test(n) ? n : `'${String(n).replace(/'/g, "''")}'`);
  /** { sheet?, r1, c1, r2, c2 } → "A1:D6" 또는 "'탭'!A1:D6" */
  function refText(g) {
    const a = colName(g.c1) + (g.r1 + 1), b = colName(g.c2) + (g.r2 + 1), body = a === b ? a : `${a}:${b}`;
    return g.sheet ? `${quoteSheet(g.sheet)}!${body}` : body;
  }

  // ---------------------------------------------------------------- 범위 → 차트 데이터(순수)
  /** 범위 g 의 칸에서 슬라이드 차트 데이터 { categories, series:[{name, values}], numFmt? } 를 만든다 - export_xlsx.chart_series 와 같은 규칙.
   *  cell(r, c) → { v, text, fmt } | null(빈 칸) · hidden(r, c) → 숨긴 행 · 열이면 true(그 행 · 열은 뺀다 - 엑셀 '숨겨진 행 및 열에 데이터 표시' 끔과 같다)
   *  byRow = 계열이 행(첫 행 = 범주 · 첫 열 = 계열 이름). 아니면 계열이 열(첫 열 = 범주 · 첫 행 = 계열 이름 - 엑셀이 열이 행보다 많지 않은 표를 그릴 때의 기본).
   *  머리 규칙: 범주 쪽 길이가 2 이상이면 첫 줄이 계열 이름, 계열 쪽 길이가 2 이상이면 첫 줄이 범주(한 줄짜리 범위는 범주 없이 1, 2, 3…).
   *  값 = 숫자 칸만(글 · 빈 칸 · 참/거짓 · 오류는 없는 값 null) · 범주 = 보이는 글(표시 형식 반영) · 값 칸이 모두 같은 표시 형식이면 numFmt */
  function rangeData(g, cell, hidden, byRow) {
    const rows = [], cols = [];
    for (let r = g.r1; r <= g.r2; r++) if (!(hidden && hidden(r, null))) rows.push(r);
    for (let c = g.c1; c <= g.c2; c++) if (!(hidden && hidden(null, c))) cols.push(c);
    const lines = byRow ? rows : cols, pts = byRow ? cols : rows;  // lines = 계열 쪽 · pts = 범주 쪽
    const at = (li, pi) => (byRow ? cell(li, pi) : cell(pi, li));
    const hasCat = lines.length >= 2, hasName = pts.length >= 2;
    const catLine = hasCat ? lines[0] : null, serLines = hasCat ? lines.slice(1) : lines, valPts = hasName ? pts.slice(1) : pts;
    const text = (o) => (o == null ? "" : o.text != null ? String(o.text) : o.v == null ? "" : String(o.v));
    const categories = valPts.map((p, i) => (catLine != null ? text(at(catLine, p)) : String(i + 1)));
    const fmts = new Set();
    const series = serLines.map((l, i) => {
      const nm = hasName ? text(at(l, pts[0])).trim() : "";
      const values = valPts.map((p) => { const o = at(l, p); if (o && o.fmt && typeof o.v === "number") fmts.add(o.fmt); return o && typeof o.v === "number" && isFinite(o.v) ? o.v : null; });
      return { name: nm || `계열 ${i + 1}`, values };
    });
    const out = { categories, series };
    if (fmts.size === 1) out.numFmt = [...fmts][0];
    return out;
  }
  /** 차트 개체 d 의 데이터 - range 가 있으면 범위에서(find(이름|null) → 탭 · 못 찾으면 빈 데이터), 없으면 저장한 categories · series */
  function dataOf(d, find, read) {
    if (!d.range) return { categories: (d.categories || []).map(String), series: (d.series || []).map((s, i) => ({ name: String((s && s.name) || `계열 ${i + 1}`), values: ((s && s.values) || []).map((v) => (typeof v === "number" ? v : v == null || v === "" || isNaN(+v) ? null : +v)) })) };
    const g = splitRef(d.range), sh = g ? find(g.sheet) : null;
    if (!g || !sh || (g.r2 - g.r1 + 1) * (g.c2 - g.c1 + 1) > 20000) return { categories: [], series: [], bad: true };
    return rangeData(g, (r, c) => read(sh, r, c), (r, c) => read.hidden(sh, r, c), !!d.byRow);
  }
  /** 차트 개체 d + 데이터 → Render 차트 요소(색은 빈 자리를 엑셀 기본 색으로 채운다 - 원형은 범주마다 · 나머지는 계열마다) */
  function chartEl(d, data, w, h) {
    const el = { type: "chart", x: 0, y: 0, w, h, chart: d.chart || "column", categories: data.categories, series: data.series };
    for (const k of FIELDS) if (k !== "chart" && d[k] !== undefined && d[k] !== null && d[k] !== "") el[k] = d[k];
    if (el.numFmt === undefined && data.numFmt && !/^(General|@)$/i.test(data.numFmt)) el.numFmt = data.numFmt;
    if (el.size === undefined) el.size = 12;
    const n = el.chart === "pie" || el.chart === "doughnut" ? data.categories.length : data.series.length, own = Array.isArray(d.colors) ? d.colors : [];
    el.colors = Array.from({ length: Math.max(n, own.length) }, (_, i) => own[i] || PALETTE[i % PALETTE.length]);
    return el;
  }
  /** 차트 SVG 글(render.js elChart - 슬라이드와 같은 그리기). 데이터가 없으면 빈 상자에 안내 */
  function svg(d, data, w, h) {
    const r = R();
    if (!r || !r.elChart) return "";
    if (!svg.tok) { r.setTokens(TOKENS); svg.tok = true; }  // 시트 화면에는 덱 토큰이 없다 - 차트가 쓰는 색 토큰만(한 번)
    if (!data.series.length || !data.categories.length) return `<svg width="${w}" height="${h}" viewBox="0 0 ${w} ${h}"><text x="${w / 2}" y="${h / 2}" text-anchor="middle" dominant-baseline="middle" font-size="12" fill="#888">${data.bad ? "데이터 범위를 읽지 못했습니다" : "데이터 없음"}</text></svg>`;
    return r.elChart(chartEl(d, data, w, h), 1);
  }

  // ---------------------------------------------------------------- 시트 화면 배선(sheet.js NexaSheet.x 를 쓴다)
  const N = () => root.NexaSheet, X = () => root.NexaSheet && root.NexaSheet.x;
  const esc = (s) => String(s == null ? "" : s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
  /** 탭 이름 → 탭(null = 지금 탭) */
  function finder(cur) { return (nm) => (nm == null ? cur : (N().S.deck.sheets || []).find((t) => String(t.name).toLowerCase() === String(nm).toLowerCase()) || null); }
  function reader() {
    const x = X(), Nn = N();
    const read = (sh, r, c) => { const raw = sh.cells[x.key(r, c)]; if (raw == null) return null; const o = typeof raw === "object" ? raw : { v: raw }; if (o.v == null || o.v === "") return null; return { v: o.v, text: Nn.display(raw), fmt: o.fmt }; };
    read.hidden = (sh, r, c) => (r != null ? x.rowHidden(sh, r) : x.colHidden(sh, c));
    return read;
  }
  /** 시트 화면의 차트 한 개 HTML(div.drw.chart) - sheet.js renderDrawings 가 부른다 */
  function html(d, id, x0, y0, sh) {
    const w = Math.max(40, +d.w || 480), h = Math.max(40, +d.h || 288);
    let body = "";
    try { body = svg(d, dataOf(d, finder(sh), reader()), w, h); } catch (e) { body = ""; }
    return `<div class="drw chart" data-did="${esc(id)}" title="차트 ${esc(id)}${d.range ? " - " + esc(d.range) : ""} - 누르면 고르기 · 끌어서 옮기기 · 데이터 범위는 속성 패널" style="left:${x0}px;top:${y0}px;width:${w}px;height:${h}px">${body}</div>`;
  }
  /** 이 탭 안의 데이터 범위(고른 차트의 범위 표시용) | null(다른 탭 · 범위 없음) */
  function ownRange(d, sh) {
    const g = d && d.type === "chart" ? splitRef(d.range) : null;
    if (!g) return null;
    if (g.sheet != null && String(g.sheet).toLowerCase() !== String(sh.name || "").toLowerCase()) return null;
    return { r1: g.r1, c1: g.c1, r2: g.r2, c2: g.c2 };
  }
  /** 지금 칸을 둘러싼 이어진 데이터(엑셀 '현재 영역') - 한 칸만 골랐을 때 차트 범위 */
  function region(sh, r, c) {
    const x = X(), has = (rr, cc) => { if (rr < 0 || cc < 0) return false; const v = sh.cells[x.key(rr, cc)]; const o = v != null && typeof v === "object" ? v.v : v; return o != null && o !== ""; };
    const g = { r1: r, c1: c, r2: r, c2: c };
    for (let grow = true, n = 0; grow && n < 2000; n++) {
      grow = false;
      const rowHas = (rr) => { for (let cc = g.c1 - 1; cc <= g.c2 + 1; cc++) if (has(rr, cc)) return true; return false; };
      const colHas = (cc) => { for (let rr = g.r1 - 1; rr <= g.r2 + 1; rr++) if (has(rr, cc)) return true; return false; };
      if (rowHas(g.r1 - 1)) { g.r1--; grow = true; } if (rowHas(g.r2 + 1)) { g.r2++; grow = true; }
      if (colHas(g.c1 - 1)) { g.c1--; grow = true; } if (colHas(g.c2 + 1)) { g.c2++; grow = true; }
    }
    return g;
  }
  /** 차트 넣기 - 고른 범위(한 칸이면 이어진 데이터)를 데이터로, 범위 오른쪽 위 옆 칸에 480×288px. 범주 쪽(행)보다 계열 쪽(열)이 많으면 계열을 행으로(엑셀과 같다) */
  function insert(kind) {
    const x = X(), S = N().S; if (!x || !S.deck) return;
    if (S.edit) x.endEdit(true);
    const sh = x.sheet(); let g = x.clampRange(S.sel);
    if (g.r1 === g.r2 && g.c1 === g.c2) g = region(sh, g.r1, g.c1);
    const empty = !Object.keys(sh.cells).some((k) => { const p = x.parseRef(k); return p && x.inRange(g, p.r, p.c); });
    if (empty) { x.toast("차트로 그릴 데이터가 없습니다 - 표(첫 행 = 계열 이름 · 첫 열 = 범주)를 고르고 넣으세요", 4000); return; }
    const have = new Set((sh.drawings || []).map(x.drawId)); let n = 1; while (have.has("chart" + n)) n++;
    const pie = kind === "pie" || kind === "doughnut";
    const d = { type: "chart", id: "chart" + n, chart: kinds().some((k) => k[0] === kind) ? kind : "column", range: x.rangeName(g), at: x.key(g.r1, g.c2 + 1), dx: 16, dy: 0, w: 480, h: 288 };
    if (!pie && g.c2 - g.c1 > g.r2 - g.r1) d.byRow = true;
    if (pie) d.labels = true;
    x.mutate(() => { (sh.drawings = sh.drawings || []).push(d); if (x.growDraws) x.growDraws(sh, [d.id]); });  // 차트 끝이 격자 밖이면 행 · 열을 늘린다(같은 실행 취소)
    S.drawSel = new Set([d.id]); x.markDrawings();
    x.toast(`${d.range} 로 차트를 넣었습니다 - 값을 고치면 차트도 다시 그려집니다(속성 패널에서 종류 · 제목 · 범위)`, 3500);
  }
  /** 차트 종류 메뉴 항목(넣기) - 목록은 render.js chartKinds 하나(슬라이드와 같다) */
  const insertItems = () => [{ h: "차트 넣기 - 고른 범위로" }, ...kinds().map(([k, i, l]) => ({ icon: i, label: l, act: () => insert(k) }))];
  function menu(anchor) { const x = X(); if (x) x.openMenu(anchor, insertItems()); }

  // ---------------------------------------------------------------- 속성 패널(sheetside.js 가 부른다) - 슬라이드 차트 속성과 같은 항목 · 같은 낱말
  function propsHtml(id, d, ord) {
    const x = X(), sh = x.sheet(), data = (() => { try { return dataOf(d, finder(sh), reader()); } catch (e) { return { categories: [], series: [] }; } })();
    const kind = d.chart || "column", pie = kind === "pie" || kind === "doughnut";
    const sel = (k, list, now) => `<select data-d="${k}">${list.map(([v, l]) => `<option value="${esc(v)}"${v === now ? " selected" : ""}>${esc(l)}</option>`).join("")}</select>`;
    const txt = (k, v, ph, tip) => `<input type="text" data-d="${k}" value="${esc(v == null ? "" : v)}" placeholder="${esc(ph || "(없음)")}"${tip ? ` title="${esc(tip)}"` : ""} spellcheck="false">`;
    const chk = (k, on, label) => `<label style="color:inherit"><input type="checkbox" data-d="${k}"${on ? " checked" : ""}> ${esc(label)}</label>`;
    const legend = d.legend || (data.series.length > 1 || pie ? "bottom" : "none");
    const n = pie ? data.categories.length : data.series.length, names = pie ? data.categories : data.series.map((s) => s.name);
    // 계열 색 = 공용 칸(NexaShape.seriesRow - 슬라이드 차트와 같은 꼴 · 이름표) · 시트는 계열마다 색 입력(data-d="c-color" 그대로)
    const colors = Array.from({ length: Math.min(n, 12) }, (_, i) => { const c = (Array.isArray(d.colors) && d.colors[i]) || PALETTE[i % PALETTE.length]; return `<input type="color" data-d="c-color" data-i="${i}" value="${esc(/^#[0-9a-fA-F]{6}$/.test(c) ? c : PALETTE[i % PALETTE.length])}" title="${esc(names[i] || "")}">`; });
    return `<div class="sec" data-dsec="1"><h3>차트 <span class="hint">${esc(id)} · XLSX 는 엑셀 차트(편집 가능)</span>${root.NexaShape && root.NexaShape.lockBtn ? root.NexaShape.lockBtn(!!d.locked) : ""}</h3><div class="pp">
        <label>이름(id)</label><input type="text" data-d="id" value="${esc(id)}" spellcheck="false" title="요청 대상 id - 탭 안에서 겹치지 않게">
        <label>종류</label>${sel("c-chart", kinds().map(([k, , l]) => [k, l]), kind)}
        <label>데이터 범위</label><div class="two">${txt("c-range", d.range || "", "A1:D6", "첫 행 = 계열 이름 · 첫 열 = 범주(행/열 바꾸기로 반대) - 다른 탭은 '탭'!A1:D6")}<button class="chip sm" data-da="c-sel" title="지금 고른 칸 범위를 데이터 범위로">고른 범위</button></div>
        <label>계열</label>${sel("c-byRow", [["col", "열 - 첫 행이 계열 이름"], ["row", "행 - 첫 열이 계열 이름"]], d.byRow ? "row" : "col")}
        <label>제목</label>${txt("c-title", d.title)}
        <label>범례</label>${sel("c-legend", [["none", "없음"], ["bottom", "아래"], ["right", "오른쪽"]], legend)}
        <label>값 표시</label>${chk("c-labels", !!d.labels, "켬")}
        ${pie ? "" : `<label>눈금선</label>${chk("c-grid", d.grid !== false, "켬")}
        <label>값축 제목</label>${txt("c-axisTitle", d.axisTitle, "(없음) 예: 억 원")}
        <label>범주 제목</label>${txt("c-catTitle", d.catTitle, "(없음) 예: 분기")}
        <label>숫자 형식</label>${txt("c-numFmt", d.numFmt, data.numFmt ? `(칸 형식) ${data.numFmt}` : "#,##0 · 0.0 · 0%", "눈금 · 값 표시의 숫자 형식(엑셀 식) - 비우면 값 칸의 표시 형식")}
        <label>축 최댓값</label><input type="number" data-d="c-axisMax" value="${esc(d.axisMax == null ? "" : d.axisMax)}" placeholder="자동">`}
        ${kind === "combo" ? `<label>선 계열</label>${txt("c-lineSeries", Array.isArray(d.lineSeries) ? d.lineSeries.join(", ") : d.lineSeries, "계열 이름 또는 번호(0부터), 쉼표로 - 비우면 마지막 계열", "선으로 그릴 계열 - 나머지는 막대")}
        <label>보조 축</label>${chk("c-secondaryAxis", !!d.secondaryAxis, "선은 오른쪽 축")}
        ${d.secondaryAxis ? `<label>보조 제목</label>${txt("c-axisTitle2", d.axisTitle2)}<label>보조 형식</label>${txt("c-numFmt2", d.numFmt2, "0% · #,##0")}` : ""}` : ""}
        <label>글자 크기</label><input type="number" min="6" max="40" data-d="c-size" value="${esc(d.size || "")}" placeholder="12">
        ${n && root.NexaShape && root.NexaShape.seriesRow ? root.NexaShape.seriesRow(colors) : n ? `<label>계열 색</label><div class="nx-ser">${colors.join("")}</div>` : ""}
        <label>고정 칸</label><input type="text" data-d="at" value="${esc(d.at || "A1")}" spellcheck="false" title="차트 왼쪽 위가 붙는 칸">
        <label>칸 안 위치</label><div class="two"><input type="number" data-d="dx" value="${esc(+d.dx || 0)}" title="가로 px"><span>,</span><input type="number" data-d="dy" value="${esc(+d.dy || 0)}" title="세로 px"></div>
        ${NexaShape.sizeRows({ w: +d.w || 480, h: +d.h || 288 }, { unit: "px", ed: "sheet", kind: "chart", min: 40, attr: (k) => `data-d="${k}"` })}
        <label>순서</label>${ord}</div>
      <div class="hint" style="margin-top:6px">${d.range ? `값은 ${esc(d.range)} 에서 읽습니다(계산 결과 · 숨긴 행 · 열은 뺌).` : "데이터 범위가 없는 차트(가져온 값 그대로) - 범위를 적으면 칸 값으로 그립니다."}</div>
      <div class="row" style="margin-top:10px;gap:6px;flex-wrap:wrap"><button class="chip sm" data-da="c-swap" title="계열을 행 ↔ 열로">행/열 바꾸기</button><button class="chip sm" data-da="dup">복제</button><button class="chip sm" data-da="req">이 차트에 요청</button><span style="flex:1"></span><button class="chip sm" data-da="del">지우기</button></div></div>`;
  }
  /** 속성 칸 바뀜(data-d="c-…") → 모형. edit(fn) = 고른 차트마다(sheetside drawEdit). 처리했으면 true */
  function change(k, t, edit) {
    if (!/^c-/.test(k)) return false;
    const f = k.slice(2), x = X();
    const put = (d, key, v) => { if (v === undefined || v === null || v === "" || v === false) delete d[key]; else d[key] = v; };
    if (f === "range") {
      const v = t.value.trim().toUpperCase().replace(/^=/, ""), g = v ? splitRef(t.value.trim().replace(/^=/, "")) : null;
      if (v && !g) { x.toast("범위를 적으세요(예: A1:D6 · '탭'!A1:D6)"); return true; }
      edit((d) => { if (g) d.range = refText(g); else delete d.range; }); return true;
    }
    if (f === "byRow") { edit((d) => put(d, "byRow", t.value === "row")); return true; }
    if (f === "chart") { edit((d) => { d.chart = t.value; if ((t.value === "pie" || t.value === "doughnut") && d.labels === undefined) d.labels = true; }); return true; }
    if (f === "legend") { edit((d) => { d.legend = t.value; }); return true; }
    if (f === "labels" || f === "secondaryAxis") { edit((d) => put(d, f, t.checked)); return true; }
    if (f === "grid") { edit((d) => put(d, "grid", t.checked ? undefined : false)); return true; }
    if (f === "axisMax" || f === "axisMax2" || f === "size") { const v = t.value === "" ? undefined : +t.value; edit((d) => put(d, f, v != null && isFinite(v) && v > 0 ? v : undefined)); return true; }
    if (f === "lineSeries") { const v = t.value.split(",").map((s) => s.trim()).filter(Boolean).map((s) => (/^\d+$/.test(s) ? +s : s)); edit((d) => put(d, "lineSeries", v.length ? v : undefined)); return true; }
    if (f === "color") {
      const i = +t.dataset.i, v = String(t.value).toUpperCase();
      edit((d) => { const c = root.NexaShape && root.NexaShape.seriesColors ? root.NexaShape.seriesColors(d.colors, i, v, (j) => PALETTE[j % PALETTE.length]) : null; if (c) d.colors = c; else delete d.colors; });  // 공용 규칙(모자란 앞자리 = 기본 팔레트 색 - 전과 같다)
      return true;
    }
    if (["title", "axisTitle", "axisTitle2", "catTitle", "numFmt", "numFmt2"].includes(f)) { const v = t.value.trim(); edit((d) => put(d, f, v || undefined)); return true; }
    return false;
  }
  /** 속성 패널 단추(data-da="c-…") */
  function act(a, edit) {
    const x = X(), S = N().S;
    if (a === "c-swap") { edit((d) => { if (d.byRow) delete d.byRow; else d.byRow = true; }); return true; }
    if (a === "c-sel") { const g = x.clampRange(S.sel); edit((d) => { d.range = x.rangeName(g); }); return true; }
    return false;
  }
  /** 차트 오른쪽 클릭 메뉴의 차트 항목(공용 NexaShape.menu 의 extra) */
  function menuExtra(d, edit) {
    return [{ label: "차트 종류", sub: kinds().map(([k, i, l]) => ({ icon: i, label: l, on: (d.chart || "column") === k, act: () => edit((o) => { o.chart = k; }) })) },
      { label: "행/열 바꾸기", act: () => edit((o) => { if (o.byRow) delete o.byRow; else o.byRow = true; }) }];
  }

  const api = { PALETTE, FIELDS, splitRef, refText, quoteSheet, rangeData, dataOf, chartEl, svg, html, ownRange, insert, menu, insertItems, propsHtml, change, act, menuExtra };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  root.NexaSheetChart = api;
})(typeof window !== "undefined" ? window : globalThis);
