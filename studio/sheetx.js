/* nexa-slide 시트 - 엑셀 기본 기능 모음(sheet.js 의 NexaSheet.x 를 쓴다). 조사: docs/research/sheet-survey.md, 계획: docs/sheets.md 6절.
   - 상태 표시줄: 고른 범위의 평균·개수·합계(누르면 최소·최대·숫자 개수까지)
   - 찾기·바꾸기(Ctrl+F · Ctrl+H): 이 탭/모든 탭, 대소문자, 셀 전체 일치, 수식 안
   - 채우기 단축키: Ctrl+D 아래로 · Ctrl+R 오른쪽으로 · 편집 중 Ctrl+Enter 고른 범위 모두에 같은 값(수식은 상대 참조 이동)
   - 값만 붙여넣기(Ctrl+Shift+V) · 자동 합계(Alt+=) · 정렬(도구 막대 ⇅ - 지금 열 기준, 첫 줄 머리글 자동 판정 · 사용자 지정 정렬 = 여러 기준 · 셀 색/글꼴 색 · 대/소문자)
   - 데이터 ▾: 필터(Ctrl+Shift+L, 탭 filter 에 저장 - 머리글 ▼: 정렬·값 검색·체크·텍스트/숫자 조건·상위 10·색 기준) · 행·열 숨기기/숨기기 취소(저장 - 탭 hiddenRows·hiddenCols)
             드롭다운 목록(탭 validations [{range, list|source}] - 고른 칸 옆 ▼ 로 고르기, 목록에 없는 값은 칸 모서리 표시)
   - 함수 자동 완성: 수식 입력 중 =SU… → 맞는 함수 목록(Tab·클릭 = 넣기, ↑↓ 고르기, Esc 닫기) 뒤에 이름 · 표 · 탭, 표1[ 안에서는 열 이름,
             괄호 안에서는 인수 도움말(지금 인수 굵게 + 그 설명) · 정해진 값을 받는 인수는 값 제안(Enter · Tab 넣기) - 자료 · 판정 sheetfnargs.js · 칸 안 편집기와 수식 입력줄 같게
             조건부 서식(탭 conds - 값 비교 · 글 · 날짜 · 빈 칸/오류 · 상위/하위 · 평균 · 중복/고유 · 수식 · 2/3색 색조 · 데이터 막대 · 아이콘 집합 · 앞 규칙 우선 · 중지, xlsx 왕복)
   모든 고치기는 x.mutate 로 - 실행 취소·저장·다시 계산이 같이 된다. */
(function () {
  "use strict";
  const N = () => window.NexaSheet, X = () => window.NexaSheet && window.NexaSheet.x;
  const $ = (s) => document.querySelector(s);
  const isNum = (v) => typeof v === "number" && isFinite(v);
  const valOf = (raw) => (raw == null ? null : typeof raw === "object" ? (raw.v === undefined ? null : raw.v) : raw);
  const fmtN = (v) => (Number.isInteger(v) ? v.toLocaleString("ko-KR") : Number(v.toPrecision(10)).toLocaleString("ko-KR", { maximumFractionDigits: 6 }));
  /** 옵션 창(공용 nexa-prefs.js)의 켬/끔 - 기본 켬 · 모듈이 없으면 늘 켬(sheet.js PREF 와 같다) */
  const PREF = (id) => !window.NexaPrefs || NexaPrefs.get(id);

  // ---------------------------------------------------------------- 상태 표시줄
  let more = false;
  function onSel() {
    const x = X(), bar = $("#sumBar"); if (!x || !bar) return;
    if (!PREF("statusSum")) { bar.hidden = true; return; }  // 옵션 statusSum 을 끄면 고른 범위를 훑지 않는다(합계 자리는 비움)
    const S = N().S, sh = x.sheet(), g = x.clampRange(S.sel);
    const cells = (g.r2 - g.r1 + 1) * (g.c2 - g.c1 + 1);
    if (cells < 2 || cells > 200000) { bar.hidden = true; return; }
    let cnt = 0, n = 0, sum = 0, mn = Infinity, mx = -Infinity;
    x.eachCell(g, (r, c, k) => {
      const v = valOf(sh.cells[k]); if (v == null || v === "") return;
      cnt++;
      if (isNum(v)) { n++; sum += v; if (v < mn) mn = v; if (v > mx) mx = v; }
    });
    if (!cnt) { bar.hidden = true; return; }
    const parts = [];
    if (n) parts.push(`평균 ${fmtN(sum / n)}`);
    parts.push(`개수 ${cnt.toLocaleString("ko-KR")}`);
    if (n) parts.push(`합계 ${fmtN(Number(sum.toPrecision(15)))}`);
    if (more && n) parts.push(`숫자 ${n}`, `최소 ${fmtN(mn)}`, `최대 ${fmtN(mx)}`);
    bar.textContent = parts.join(" · "); bar.hidden = false;
  }

  // ---------------------------------------------------------------- 찾기·바꾸기
  // 창은 공용(search.js NexaSearch.box - 세 화면 같은 모양 · 같은 규칙). 여기는 시트 어댑터: 칸을 훑고 · 그 칸으로 가고 · 칸 글을 바꾼다
  function cellText(raw, inF) {
    if (inF && raw && typeof raw === "object" && raw.f) return raw.f;
    return N().display(N().effCell(raw));
  }
  /** 일치 목록(탭 순서 · 탭 안은 행 → 열 → 칸 안 자리) - 일치 하나가 한 항목 [{ti, r, c, k, from, to, ord}]. '셀 전체 일치'면 칸 글 전체가 일치 하나일 때만 */
  function findHits(fx, ex) {
    const S = N().S, x = X(), out = [];
    const tabs = ex.fbAllTabs ? S.deck.sheets.map((_, i) => i) : [S.ti];
    for (const ti of tabs) {
      const sh = S.deck.sheets[ti], ks = [];
      for (const k of Object.keys(sh.cells)) {
        const p = x.parseRef(k); if (!p) continue;
        const t = String(cellText(sh.cells[k], ex.fbF)), sp = fx.spans(t); if (!sp.length) continue;
        if (ex.fbWhole) { if (sp.length === 1 && sp[0][0] === 0 && sp[0][1] === t.length) ks.push({ ti, r: p.r, c: p.c, k, from: 0, to: t.length }); }
        else for (const [from, to] of sp) ks.push({ ti, r: p.r, c: p.c, k, from, to });
      }
      ks.sort((a, b) => a.r - b.r || a.c - b.c || a.from - b.from);
      for (const h of ks) { h.ord = [h.ti, h.r, h.c, h.from]; out.push(h); }
    }
    return out;
  }
  function findShow(h) {
    const S = N().S, x = X();
    if (h.ti !== S.ti) { const b = document.querySelector(`#tabs [data-ti="${h.ti}"]`); if (b) b.click(); }
    x.selectCell(h.r, h.c);
  }
  /** 일치들을 바꾼다 → 바꾼 일치 수. 수식 칸은 '수식 안'일 때만(f 글을) · 값 칸은 값을. 칸 글이 그 사이 달라져 일치가 그 자리에 없으면 건너뛴다. 실행 취소 한 번 */
  function findReplace(hs, rep, fx, ex) {
    const S = N().S, x = X(), by = new Map();
    for (const h of hs) { const key = h.ti + "!" + h.k; if (!by.has(key)) by.set(key, []); by.get(key).push(h); }
    const plan = [];
    for (const list of by.values()) {
      const sh = S.deck.sheets[list[0].ti], k = list[0].k, o = x.cellObj(sh, k);
      if (o.f && !ex.fbF) continue;
      const t = String(cellText(sh.cells[k], ex.fbF)), sp = fx.spans(t);
      let nt = t, n = 0;
      for (const h of list.slice().sort((p, r) => r.from - p.from)) {
        if (!sp.some(([f0, t0]) => f0 === h.from && t0 === h.to)) continue;
        nt = nt.slice(0, h.from) + rep + nt.slice(h.to); n++;
      }
      if (n && nt !== t) plan.push({ sh, k, o, nt, n });
    }
    if (!plan.length) return 0;
    let n = 0;
    x.mutate(() => {
      for (const p of plan) {
        if (p.o.f) x.putCell(p.sh, p.k, { ...p.o, f: p.nt.startsWith("=") ? p.nt : "=" + p.nt, v: undefined });
        else { const keep = { ...p.o }; delete keep.v; x.putCell(p.sh, p.k, keep); N().setInput(p.sh, p.k, p.nt); }
        n += p.n;
      }
    });
    return n;
  }
  const FIND = NexaSearch.box({
    key: "sheet-find", pos: { top: 96, right: 380 },
    extras: [{ id: "fbAllTabs", label: "모든 탭" }, { id: "fbWhole", label: "셀 전체 일치" }, { id: "fbF", label: "수식 안" }],
    hits: findHits, show: findShow, replace: findReplace,
    cursor: (dir) => { const S = N().S; return [S.ti, S.cur.r, S.cur.c, dir > 0 ? -1 : Infinity]; },
    // 미리 채우기(DP-P57) - 찾을 칸이 비었고 칸 하나만 골랐을 때 그 칸 값
    seed: (now) => { const x = X(), S = N().S, g = x.clampRange(S.sel); if (now || g.r1 !== g.r2 || g.c1 !== g.c2) return null; const v = valOf(x.sheet().cells[x.key(S.cur.r, S.cur.c)]); return v != null && v !== "" ? String(v) : null; },
    onClose: () => X().focusGrid(),
  });
  const findBox = (replace) => FIND.open(replace);

  // ---------------------------------------------------------------- 채우기 단축키·값만 붙여넣기·자동 합계
  function fillDir(down) {  // Ctrl+D · Ctrl+R - 범위의 첫 줄(열)을 나머지로 복사, 한 줄만 고르면 위(왼쪽) 칸에서
    const S = N().S, x = X(), sh = x.sheet(), g = x.clampRange(S.sel);
    const one = down ? g.r1 === g.r2 : g.c1 === g.c2;
    const srcAt = (r, c) => (down ? (one ? [r - 1, c] : [g.r1, c]) : (one ? [r, c - 1] : [r, g.c1]));
    if (one && (down ? g.r1 === 0 : g.c1 === 0)) return;
    x.mutate(() => {
      x.eachCell(g, (r, c, k) => {
        const [sr, scc] = srcAt(r, c); if (sr === r && scc === c) return;
        const src = sh.cells[x.key(sr, scc)];
        const v = src == null ? null : x.clone(src);
        if (v && typeof v === "object" && v.f) { v.f = N().shiftFormula(v.f, r - sr, c - scc); delete v.v; }
        const n = window.NexaSheetCmt ? NexaSheetCmt.carry(v, sh.cells[k], false) : v;  // 댓글(cm)은 복제하지 않고 자리의 것은 남긴다(sheetcmt.js)
        if (n == null) delete sh.cells[k]; else sh.cells[k] = n;
      });
    });
  }
  function fillSelectionWithEdit() {  // 편집 중 Ctrl+Enter - 입력한 값을 고른 범위 모두에(수식은 칸마다 상대 참조 이동)
    const S = N().S, x = X(), ed = x.ED(), text = ed.value, g = x.clampRange(S.sel), at = { r: S.edit.r, c: S.edit.c };
    x.endEdit(false);
    x.mutate(() => {
      const sh = x.sheet();
      x.eachCell(g, (r, c, k) => {
        const t = text[0] === "=" ? N().shiftFormula(text, r - at.r, c - at.c) : text;
        N().setInput(sh, k, t);
      });
    });
  }
  async function pasteValues() {
    let t = "";
    try { t = await navigator.clipboard.readText(); } catch (e) { X().toast("클립보드를 읽을 수 없습니다 - 브라우저가 막았습니다(Ctrl+V 는 됩니다)", 4000); return; }
    if (!t) return;
    const S = N().S, keep = S.clip; S.clip = null;  // 이 화면 안 복사도 값(보이는 글)으로
    X().pasteText(t); if (keep && !keep.cut) S.clip = { ...keep, show: false };
  }
  function autoSum() {  // Alt+= - 위(없으면 왼쪽)로 이어진 숫자 칸의 =SUM(…)
    const S = N().S, x = X(), sh = x.sheet(), r = S.cur.r, c = S.cur.c;
    const num = (rr, cc) => isNum(valOf(sh.cells[x.key(rr, cc)]));
    let f = null;
    if (r > 0 && num(r - 1, c)) { let a = r - 1; while (a > 0 && num(a - 1, c)) a--; f = `=SUM(${x.key(a, c)}:${x.key(r - 1, c)})`; }
    else if (c > 0 && num(r, c - 1)) { let a = c - 1; while (a > 0 && num(r, a - 1)) a--; f = `=SUM(${x.key(r, a)}:${x.key(r, c - 1)})`; }
    x.startEdit("edit", f || "=SUM()");
    if (!f) { const ed = x.ED(); ed.setSelectionRange(5, 5); }
  }

  // ---------------------------------------------------------------- 정렬
  function region(sh, r, c) {  // 지금 칸을 둘러싼 이어진 데이터 블록(엑셀 "현재 영역")
    const x = X(), has = (rr, cc) => rr >= 0 && cc >= 0 && valOf(sh.cells[x.key(rr, cc)]) != null && valOf(sh.cells[x.key(rr, cc)]) !== "";
    let g = { r1: r, c1: c, r2: r, c2: c }, grow = true;
    while (grow) {
      grow = false;
      const rowHas = (rr) => { for (let cc = g.c1; cc <= g.c2; cc++) if (has(rr, cc)) return true; return false; };
      const colHas = (cc) => { for (let rr = g.r1; rr <= g.r2; rr++) if (has(rr, cc)) return true; return false; };
      if (rowHas(g.r1 - 1)) { g.r1--; grow = true; } if (rowHas(g.r2 + 1)) { g.r2++; grow = true; }
      if (colHas(g.c1 - 1)) { g.c1--; grow = true; } if (colHas(g.c2 + 1)) { g.c2++; grow = true; }
    }
    return g;
  }
  /** 정렬할 범위 · 머리글 판정 - 고른 범위(한 칸이면 이어진 데이터 전체) · 첫 줄이 머리글인가(모두 글이고 굵게·스타일이 있거나, 기준 열의 아래 칸에 숫자가 있는데 첫 칸은 글) */
  function sortPrep(col) {
    const S = N().S, x = X(), sh = x.sheet();
    let g = x.clampRange(S.sel);
    if (g.r1 === g.r2 && g.c1 === g.c2) g = region(sh, S.cur.r, S.cur.c);
    if (col == null) col = Math.min(Math.max(S.cur.c, g.c1), g.c2);
    const first = [], keyFirst = valOf(sh.cells[x.key(g.r1, col)]);
    for (let c = g.c1; c <= g.c2; c++) first.push(sh.cells[x.key(g.r1, c)]);
    const styled = first.some((o) => o && typeof o === "object" && (o.b || o.s || o.fill));
    const below = valOf(sh.cells[x.key(g.r1 + 1, col)]);
    const header = first.every((o) => typeof valOf(o) === "string" || valOf(o) == null) && (styled || (typeof keyFirst === "string" && isNum(below)));
    return { g, col, header };
  }
  /** 여러 기준 정렬(엑셀 '사용자 지정 정렬') - keys [{c(열 번호), by: "value"|"fill"|"color", v(색 - 색 기준), desc(값 = 내림차순 · 색 = 아래에)}] · cs 대/소문자 구분.
   *  값: 숫자 → 글 → 불 → 빈 칸(빈 칸은 늘 뒤) · 색: 그 색인 줄을 위(desc 면 아래)로 · 같으면 다음 기준 · 모두 같으면 원래 차례(안정 정렬) */
  function sortBy(g, header, keys, cs) {
    const S = N().S, x = X(), sh = x.sheet();
    const r0 = header ? g.r1 + 1 : g.r1;
    if (g.r2 < r0) { x.toast("정렬할 줄이 없습니다"); return false; }
    const rank = (v) => (v == null || v === "" ? 3 : isNum(v) ? 0 : typeof v === "string" ? 1 : 2);
    const keyOf = (r, k) => (k.by === "fill" || k.by === "color" ? (String(N().effCell(sh.cells[x.key(r, k.c)])[k.by] || "").toUpperCase() === String(k.v || "").toUpperCase() ? 0 : 1) : valOf(sh.cells[x.key(r, k.c)]));
    const rows = [];
    for (let r = r0; r <= g.r2; r++) { const cells = []; for (let c = g.c1; c <= g.c2; c++) cells.push(sh.cells[x.key(r, c)]); rows.push({ r, cells, ks: keys.map((k) => keyOf(r, k)) }); }
    const cmp1 = (k, a, b) => {
      if (k.by === "fill" || k.by === "color") return k.desc ? b - a : a - b;
      const ra = rank(a), rb = rank(b);
      if (ra === 3 || rb === 3) return ra - rb;
      if (ra !== rb) return k.desc ? rb - ra : ra - rb;
      const d = ra === 0 ? a - b : ra === 2 ? Number(a) - Number(b) : String(a).localeCompare(String(b), "ko", cs ? { numeric: true, sensitivity: "variant", caseFirst: "lower" } : { numeric: true, sensitivity: "base" });
      return k.desc ? -d : d;
    };
    rows.sort((a, b) => { for (let i = 0; i < keys.length; i++) { const d = cmp1(keys[i], a.ks[i], b.ks[i]); if (d) return d; } return 0; });
    x.mutate(() => {
      rows.forEach((row, i) => {
        const r = r0 + i;
        row.cells.forEach((v, j) => {
          const k = x.key(r, g.c1 + j);
          if (v == null) { delete sh.cells[k]; return; }
          const o = x.clone(v);
          if (typeof o === "object" && o.f && r !== row.r) { o.f = N().shiftFormula(o.f, r - row.r, 0); delete o.v; }
          sh.cells[k] = o;
        });
      });
      S.sel = g;
    });
    return true;
  }
  function sortRange(desc, header, byColor) {  // byColor {k: "fill"|"color", v} - 그 색인 줄을 위로(나머지 순서는 그대로, 엑셀 "색 기준 정렬")
    const x = X(), p = sortPrep();
    if (p.g.r2 <= p.g.r1) { x.toast("정렬할 줄이 없습니다"); return; }
    if (header === undefined) header = p.header;
    if (!sortBy(p.g, header, [byColor ? { c: p.col, by: byColor.k, v: byColor.v } : { c: p.col, desc: !!desc }])) return;
    x.toast(`${x.rangeName({ ...p.g, r1: header ? p.g.r1 + 1 : p.g.r1 })} 를 ${x.colName(p.col)} 열 ${byColor ? "색 기준" : desc ? "내림차순" : "오름차순"}으로 정렬했습니다${header ? " (첫 줄은 머리글)" : ""}`, 3500);
  }
  /** 정렬 창(엑셀 데이터 → 정렬) - 기준 추가 · 삭제 · 차례 · 열 · 값/셀 색/글꼴 색 · 오름/내림(색 = 위에/아래에) · 머리글 포함 · 대/소문자 구분 */
  function sortDialog() {
    const x = X(), S = N().S, sh = x.sheet(), esc = x.esc, d0 = S.deck;
    if (S.edit) x.endEdit(true);
    const p = sortPrep(); if (p.g.r2 <= p.g.r1) { x.toast("정렬할 줄이 없습니다"); return; }
    document.querySelectorAll(".sortDlg").forEach((y) => y.remove());
    const g = p.g, dlg = document.createElement("div"); dlg.className = "fmtDlg sortDlg";
    let header = p.header, cs = false, keys = [{ c: p.col, by: "value", desc: false }];
    const colLabel = (c) => { const h = header ? N().display(N().effCell(sh.cells[x.key(g.r1, c)])) : ""; return h ? `${h} (${x.colName(c)})` : `열 ${x.colName(c)}`; };
    const colorsIn = (c, k) => { const set = new Set(); for (let r = header ? g.r1 + 1 : g.r1; r <= g.r2; r++) { const v = N().effCell(sh.cells[x.key(r, c)])[k]; if (v) set.add(String(v).toUpperCase()); } return [...set].slice(0, 40); };
    const draw = () => {
      const cols = []; for (let c = g.c1; c <= g.c2; c++) cols.push(c);
      dlg.innerHTML = `<b>정렬 - ${esc(x.rangeName(g))}</b>
        <div class="row"><button class="chip sm" data-s="add">+ 기준 추가</button><span style="flex:1"></span><label><input type="checkbox" data-k="header"${header ? " checked" : ""}> 내 데이터에 머리글 표시</label><label><input type="checkbox" data-k="cs"${cs ? " checked" : ""}> 대/소문자 구분</label></div>
        <div class="sec">${keys.map((k, i) => {
          const isC = k.by !== "value", cl = isC ? colorsIn(k.c, k.by) : [];
          if (isC && !k.v && cl.length) k.v = cl[0];
          return `<div class="row" data-i="${i}"><span style="width:58px">${i ? "다음 기준" : "정렬 기준"}</span>
            <select data-f="c">${cols.map((c) => `<option value="${c}"${c === k.c ? " selected" : ""}>${esc(colLabel(c))}</option>`).join("")}</select>
            <select data-f="by"><option value="value"${k.by === "value" ? " selected" : ""}>셀 값</option><option value="fill"${k.by === "fill" ? " selected" : ""}>셀 색</option><option value="color"${k.by === "color" ? " selected" : ""}>글꼴 색</option></select>
            ${isC ? (cl.length ? `<select data-f="v">${cl.map((v) => `<option value="${esc(v)}"${v === k.v ? " selected" : ""} style="background:${esc(v)}">■ ${esc(v)}</option>`).join("")}</select>` : '<span class="hint">이 열에 색이 없습니다</span>')
              + `<select data-f="desc"><option value="0"${k.desc ? "" : " selected"}>위에 표시</option><option value="1"${k.desc ? " selected" : ""}>아래쪽에 표시</option></select>`
              : `<select data-f="desc"><option value="0"${k.desc ? "" : " selected"}>오름차순</option><option value="1"${k.desc ? " selected" : ""}>내림차순</option></select>`}
            <span style="flex:1"></span><button class="chip sm" data-s="up"${i ? "" : " disabled"} title="위로">▲</button><button class="chip sm" data-s="down"${i < keys.length - 1 ? "" : " disabled"} title="아래로">▼</button><button class="chip sm" data-s="del"${keys.length > 1 ? "" : " disabled"} title="기준 삭제">✕</button></div>`;
        }).join("")}</div>
        <div class="hint">위 기준이 먼저 - 값이 같으면 다음 기준으로 · 빈 칸은 늘 맨 뒤 · 수식의 상대 참조는 줄과 함께 옮긴다</div>
        <div class="acts"><span style="flex:1"></span><button class="chip sm" data-s="no">취소</button><button class="chip sm primary" data-s="ok">확인</button></div>`;
    };
    draw(); document.body.appendChild(dlg);
    const close = () => { dlg.remove(); x.focusGrid(); };
    dlg.addEventListener("change", (e) => {
      const k = e.target.dataset.k; if (k === "header") { header = e.target.checked; draw(); return; } if (k === "cs") { cs = e.target.checked; return; }
      const row = e.target.closest("[data-i]"), f = e.target.dataset.f; if (!row || !f) return;
      const key = keys[+row.dataset.i];
      if (f === "c") { key.c = +e.target.value; key.v = undefined; } else if (f === "by") { key.by = e.target.value; key.v = undefined; } else if (f === "v") key.v = e.target.value; else if (f === "desc") key.desc = e.target.value === "1";
      draw();
    });
    const ok = () => {
      const use = keys.filter((k) => k.by === "value" || k.v); if (!use.length) { x.toast("정렬 기준을 고르세요"); return; }
      close(); if (N().S.deck !== d0) return;
      if (sortBy(g, header, use, cs)) x.toast(`${x.rangeName({ ...g, r1: header ? g.r1 + 1 : g.r1 })} 를 기준 ${use.length}개로 정렬했습니다${header ? " (첫 줄은 머리글)" : ""}`, 3500);
    };
    dlg.addEventListener("click", (e) => {
      const b = e.target.closest("[data-s]"); if (!b) return;
      const a = b.dataset.s, row = b.closest("[data-i]"), i = row ? +row.dataset.i : -1;
      if (a === "ok") { ok(); return; } if (a === "no") { close(); return; }
      if (a === "add") { const used = new Set(keys.map((k) => k.c)); let c = g.c1; while (used.has(c) && c < g.c2) c++; keys.push({ c, by: "value", desc: false }); }
      else if (a === "del") keys.splice(i, 1);
      else if (a === "up" && i > 0) [keys[i - 1], keys[i]] = [keys[i], keys[i - 1]];
      else if (a === "down" && i < keys.length - 1) [keys[i + 1], keys[i]] = [keys[i], keys[i + 1]];
      draw();
    });
    dlg.addEventListener("keydown", (e) => { e.stopPropagation(); if (e.key === "Escape") close(); if (e.key === "Enter" && e.target.tagName !== "SELECT") { e.preventDefault(); ok(); } });
  }

  // ---------------------------------------------------------------- 행·열 숨기기(저장)
  function hide(axis, on) {
    const S = N().S, x = X(), g = x.clampRange(S.sel), sh = x.sheet();
    x.mutate(() => {
      const keyN = axis === "r" ? "hiddenRows" : "hiddenCols", set = new Set(sh[keyN] || []);
      const a = axis === "r" ? g.r1 : g.c1, b = axis === "r" ? g.r2 : g.c2;
      for (let i = on ? a : Math.max(0, a - 1); i <= (on ? b : b + 1); i++) { const id = axis === "r" ? String(i + 1) : x.colName(i); if (on) set.add(id); else set.delete(id); }
      if (set.size) sh[keyN] = [...set].sort((p, q) => (axis === "r" ? p - q : x.colIndex(p) - x.colIndex(q))); else delete sh[keyN];
    });
  }

  // ---------------------------------------------------------------- 행 · 열 그룹(엑셀 데이터 → 윤곽) - 탭 outline {rows{"5": 수준}, cols{"B": 수준}, closedRows, closedCols, above, left}
  // 수준 1~7 · 접기 = 그룹 안 줄을 숨기고(hiddenRows · hiddenCols) 요약 줄(그룹 바로 아래 행 · 오른쪽 열 - above/left 면 위 · 왼쪽)에 접힘 표시 · 펴기 = 그 반대
  const olId = (axis, i) => (axis === "r" ? String(i + 1) : X().colName(i));
  const olMap = (sh, axis) => ((sh.outline || {})[axis === "r" ? "rows" : "cols"] || {});
  const olLv = (sh, axis, i) => +olMap(sh, axis)[olId(axis, i)] || 0;
  function olTidy(sh) {  // 빈 것은 지운다
    const o = sh.outline; if (!o) return;
    for (const k of ["rows", "cols"]) if (o[k] && !Object.keys(o[k]).length) delete o[k];
    for (const k of ["closedRows", "closedCols"]) if (o[k] && !o[k].length) delete o[k];
    if (!o.rows && !o.cols) delete sh.outline;
  }
  /** 고른 행(열)을 그룹으로 묶기(d = 1) · 풀기(d = -1) - 수준을 하나 올리거나 내린다 */
  function group(axis, d) {
    const S = N().S, x = X(), g = x.clampRange(S.sel), sh = x.sheet();
    const a = axis === "r" ? g.r1 : g.c1, b = axis === "r" ? g.r2 : g.c2;
    if (d < 0 && ![...Array(b - a + 1)].some((_, k) => olLv(sh, axis, a + k))) { x.toast("고른 범위에 그룹이 없습니다"); return; }
    x.mutate(() => {
      const o = (sh.outline = sh.outline || {}), k = axis === "r" ? "rows" : "cols", m = (o[k] = o[k] || {});
      for (let i = a; i <= b; i++) { const n = Math.max(0, Math.min(7, (+m[olId(axis, i)] || 0) + d)); if (n) m[olId(axis, i)] = n; else delete m[olId(axis, i)]; }
      olTidy(sh);
    });
  }
  /** 지금 줄이 든 그룹(같은 수준 이상이 이어진 범위) - 요약 줄에 있으면 그 옆 그룹 */
  function olBlock(sh, axis, i, max) {
    const before = (sh.outline || {})[axis === "r" ? "above" : "left"], step = before ? 1 : -1;
    let at = i; if (!olLv(sh, axis, at) && olLv(sh, axis, at + step)) at += step;
    const lv = olLv(sh, axis, at); if (!lv) return null;
    let a = at, b = at; while (a > 0 && olLv(sh, axis, a - 1) >= lv) a--; while (b < max && olLv(sh, axis, b + 1) >= lv) b++;
    return { a, b, lv, sum: before ? a - 1 : b + 1 };
  }
  /** 그룹 접기(on) · 펴기 - 지금 칸의 행(axis r) 또는 열(axis c) */
  function fold(axis, on) {
    const S = N().S, x = X(), sh = x.sheet(), G = x.G, blk = olBlock(sh, axis, axis === "r" ? S.cur.r : S.cur.c, axis === "r" ? G.rows - 1 : G.cols - 1);
    if (!blk) { x.toast("지금 칸에 그룹이 없습니다 - 데이터 ▾ 그룹 › 로 먼저 묶으세요"); return; }
    x.mutate(() => {
      const hk = axis === "r" ? "hiddenRows" : "hiddenCols", ck = axis === "r" ? "closedRows" : "closedCols", hid = new Set(sh[hk] || []), o = (sh.outline = sh.outline || {}), cl = new Set(o[ck] || []);
      for (let i = blk.a; i <= blk.b; i++) { if (on) hid.add(olId(axis, i)); else if (olLv(sh, axis, i) >= blk.lv) hid.delete(olId(axis, i)); }
      if (blk.sum >= 0) { if (on) cl.add(olId(axis, blk.sum)); else cl.delete(olId(axis, blk.sum)); }
      if (hid.size) sh[hk] = [...hid].sort((p, q) => (axis === "r" ? p - q : x.colIndex(p) - x.colIndex(q))); else delete sh[hk];
      o[ck] = [...cl]; olTidy(sh);
    });
    if (on) { const to = Math.max(0, blk.sum); if (axis === "r") x.selectCell(Math.min(to, G.rows - 1), S.cur.c); else x.selectCell(S.cur.r, Math.min(to, G.cols - 1)); }
  }
  /** 그룹 수준 n 까지 보이기(엑셀 여백의 1 2 3 단추) - n 보다 깊은 줄은 숨기고 나머지는 보인다 */
  function showLevel(axis, n) {
    const x = X(), sh = x.sheet(), m = olMap(sh, axis); if (!Object.keys(m).length) { x.toast("이 탭에 그룹이 없습니다"); return; }
    x.mutate(() => {
      const hk = axis === "r" ? "hiddenRows" : "hiddenCols", hid = new Set(sh[hk] || []);
      for (const [id, lv] of Object.entries(m)) { if (+lv >= n) hid.add(id); else hid.delete(id); }
      if (hid.size) sh[hk] = [...hid].sort((p, q) => (axis === "r" ? p - q : x.colIndex(p) - x.colIndex(q))); else delete sh[hk];
    });
  }
  function groupMenu() {
    const sh = X().sheet(), has = (a) => Object.keys(olMap(sh, a)).length > 0, mx = (a) => Math.max(0, ...Object.values(olMap(sh, a)).map(Number));
    return [{ label: "행 그룹", act: () => group("r", 1) }, { label: "열 그룹", act: () => group("c", 1) }, { label: "행 그룹 해제", act: () => group("r", -1) }, { label: "열 그룹 해제", act: () => group("c", -1) }, "-",
      { label: "행 그룹 접기", disabled: !has("r"), act: () => fold("r", true) }, { label: "행 그룹 펴기", disabled: !has("r"), act: () => fold("r", false) },
      { label: "열 그룹 접기", disabled: !has("c"), act: () => fold("c", true) }, { label: "열 그룹 펴기", disabled: !has("c"), act: () => fold("c", false) }, "-",
      { label: "행 수준까지 보이기", disabled: !has("r"), sub: [...Array(mx("r") + 1)].map((_, k) => ({ label: `수준 ${k + 1}`, act: () => showLevel("r", k + 1) })) },
      { label: "열 수준까지 보이기", disabled: !has("c"), sub: [...Array(mx("c") + 1)].map((_, k) => ({ label: `수준 ${k + 1}`, act: () => showLevel("c", k + 1) })) }];
  }

  // ---------------------------------------------------------------- 필터(엑셀 자동 필터 - 탭 filter 에 저장, Ctrl+Shift+L)
  // filter = { ref: "A1:D20"(첫 줄 = 머리글), cols: { 열 문자: 조건 }, rows: ["5", …](조건으로 가린 행) }
  // 가린 행은 엑셀처럼 조건을 바꾸거나 [다시 적용] 할 때만 다시 계산한다 - 값을 고쳤다고 그 행이 바로 사라지지 않는다
  // 조건: {vals: [보일 글…, ""=빈 칸]} · {cond: [{op, v}, {op, v}], or} · {top: n, bottom, pct} · {fill: "#RRGGBB"|""(채우기 없음)} · {font: "#RRGGBB"|""(자동)}
  const OPS = { eq: "같음", ne: "같지 않음", gt: "보다 큼", ge: "크거나 같음", lt: "보다 작음", le: "작거나 같음", begins: "시작 문자", ends: "끝 문자", contains: "포함", notContains: "포함하지 않음" };
  const fRange = (sh) => (sh.filter ? X().parseRange(sh.filter.ref || "") : null);
  const fText = (sh, r, c) => N().display(N().effCell(sh.cells[X().key(r, c)]));
  const fColor = (sh, r, c, k) => String(N().effCell(sh.cells[X().key(r, c)])[k] || "").toUpperCase();
  const wildRe = (p) => new RegExp("^" + String(p).replace(/[.+^${}()|[\]\\]/g, "\\$&").replace(/\*/g, ".*").replace(/\?/g, ".") + "$", "i");  // 엑셀 같음·같지 않음의 * ?
  function condOk(op, want, v, t) {  // v 값, t 보이는 글
    const w = want === "" || want == null ? NaN : Number(want), numCmp = typeof v === "number" && !isNaN(w);
    const s = t.toLowerCase(), q = String(want == null ? "" : want).toLowerCase();
    if (op === "eq") return numCmp ? v === w : wildRe(want == null ? "" : want).test(t);
    if (op === "ne") return numCmp ? v !== w : !wildRe(want == null ? "" : want).test(t);
    if (op === "begins") return s.startsWith(q);
    if (op === "ends") return s.endsWith(q);
    if (op === "contains") return s.includes(q);
    if (op === "notContains") return !s.includes(q);
    let d;
    if (numCmp) d = v - w; else if (typeof v !== "number" && isNaN(w) && t !== "") d = s.localeCompare(q, "ko"); else return false;  // 숫자끼리·글끼리만, 빈 칸은 안 맞음
    return op === "gt" ? d > 0 : op === "ge" ? d >= 0 : op === "lt" ? d < 0 : op === "le" ? d <= 0 : true;
  }
  function topCut(sh, g, c, cr) {  // 상위·하위 n(%) 의 경계값
    const nums = [];
    for (let r = g.r1 + 1; r <= g.r2; r++) { const v = valOf(sh.cells[X().key(r, c)]); if (isNum(v)) nums.push(v); }
    if (!nums.length) return null;
    nums.sort((a, b) => (cr.bottom ? a - b : b - a));
    const k = cr.pct ? Math.max(1, Math.floor((nums.length * cr.top) / 100)) : Math.max(1, cr.top);
    return nums[Math.min(k, nums.length) - 1];
  }
  function critOk(sh, r, c, cr, cut) {
    const t = fText(sh, r, c);
    if (cr.vals) return cr.vals.includes(t);
    if (cr.cond) { const rs = cr.cond.filter((q) => q && q.op).map((q) => condOk(q.op, q.v, valOf(sh.cells[X().key(r, c)]), t)); return !rs.length || (cr.or ? rs.some(Boolean) : rs.every(Boolean)); }
    if (cr.top) { const v = valOf(sh.cells[X().key(r, c)]); return isNum(v) && cut != null && (cr.bottom ? v <= cut : v >= cut); }
    if ("fill" in cr) return fColor(sh, r, c, "fill") === String(cr.fill).toUpperCase();
    if ("font" in cr) return fColor(sh, r, c, "color") === String(cr.font).toUpperCase();
    return true;
  }
  function hiddenBy(sh, skip) {  // 조건으로 가릴 행 번호(0부터) - skip 열의 조건은 빼고(▼ 목록은 다른 열 조건을 통과한 행의 값만)
    const x = X(), g = fRange(sh), out = new Set(); if (!g) return out;
    const crit = Object.entries((sh.filter && sh.filter.cols) || {}).map(([L, cr]) => [x.colIndex(L), cr]).filter(([c]) => c >= g.c1 && c <= g.c2 && c !== skip);
    const cuts = new Map(crit.filter(([, cr]) => cr.top).map(([c, cr]) => [c, topCut(sh, g, c, cr)]));
    for (let r = g.r1 + 1; r <= g.r2; r++) if (!crit.every(([c, cr]) => critOk(sh, r, c, cr, cuts.get(c)))) out.add(r);
    return out;
  }
  function growRange(sh) {  // 범위 아래에 이어 붙인 줄이 있으면 넓힌다(엑셀도 다시 적용할 때 넓힌다)
    const x = X(), g = fRange(sh); if (!g) return;
    const has = (r) => { for (let c = g.c1; c <= g.c2; c++) { const v = valOf(sh.cells[x.key(r, c)]); if (v != null && v !== "") return true; } return false; };
    let r2 = g.r2; while (has(r2 + 1)) r2++;
    if (r2 !== g.r2) sh.filter.ref = x.rangeName({ ...g, r2 });
  }
  function shownMsg(sh) { const g = fRange(sh); if (!g) return ""; const n = g.r2 - g.r1, h = (sh.filter.rows || []).length; return `${n}줄 중 ${n - h}줄 보임`; }
  /** 고치기(실행 취소·저장) - fn 으로 필터를 바꾸고 가릴 행을 다시 계산 */
  function setFilter(fn, msg) {
    const x = X(), sh = x.sheet();
    x.mutate(() => {
      fn(sh);
      const f = sh.filter; if (!f) return;
      if (f.cols && !Object.keys(f.cols).length) delete f.cols;
      growRange(sh);
      const rows = [...hiddenBy(sh)].sort((a, b) => a - b).map((r) => String(r + 1));
      if (rows.length) f.rows = rows; else delete f.rows;
    });
    renderFilterBtns();
    const m = typeof msg === "function" ? msg(x.sheet()) : msg; if (m) x.toast(m, 3500);
  }
  function filterToggle() {
    const S = N().S, x = X(), sh = x.sheet();
    if (sh.filter) { setFilter((t) => { delete t.filter; }, "필터를 껐습니다"); return; }
    let g = x.clampRange(S.sel);
    if (g.r1 === g.r2) g = region(sh, S.cur.r, S.cur.c);
    if (g.r2 <= g.r1) { x.toast("머리글과 데이터가 있는 범위에서 켭니다"); return; }
    setFilter((t) => { t.filter = { ref: x.rangeName(g) }; }, `필터: ${x.rangeName(g)} - 머리글의 ▼ 로 고릅니다 (Ctrl+Shift+L = 끄기)`);
  }
  const filterClear = () => setFilter((t) => { delete t.filter.cols; }, (t) => `필터 조건을 모두 지웠습니다 · ${shownMsg(t)}`);
  const filterReapply = () => setFilter(() => {}, shownMsg);
  function setCrit(c, cr) { setFilter((t) => { const cols = (t.filter.cols = t.filter.cols || {}); const L = X().colName(c); if (cr) cols[L] = cr; else delete cols[L]; }, shownMsg); }
  /** 필터 ▼ 단추의 자리 - 머리 칸(td) 안쪽 가장자리에서 띄울 px(right·bottom). 단추는 칸 안의 요소라 칸과 한 몸으로 움직인다(틀 고정 sticky · 가로·세로 스크롤 · 가상 스크롤).
   *  box = 단추가 든 td 의 상자(병합이면 병합 범위)의 rectOf · one = 머리 행 · 그 열 한 칸의 rectOf - 병합 칸이면 그 열의 오른쪽 끝 · 머리 행의 아래 끝에 맞춘다.
   *  틀 고정 경계 칸(fzr · fzc)은 선이 2px 라 1px 덜 띄운다 - 어느 칸이든 단추 끝이 칸 끝에서 1px 안(옛 자리와 같다) */
  function fltOff(box, one, thickR, thickB) {
    return { right: box.x + box.w - (one.x + one.w) - (thickR ? 1 : 0), bottom: box.y + box.h - (one.y + one.h) - (thickB ? 1 : 0) };
  }
  /** 필터 ▼ 단추 - 머리 행 칸(td) 안에 넣는다. 전에는 #gridIn 위 겹층(#fltLay)에 두고 스크롤 이벤트로 좌표를 다시 계산해(placeFilterBtns) 틀 고정 머리글을 따라가게 했는데,
   *  스크롤은 합성기가 먼저 화면을 옮기고 scroll 이벤트는 그 뒤 프레임에 와서, 그 사이 단추가 내용과 같이 밀려(데이터 행 위에 떠) 있다가 제자리로 돌아왔다(사용자 2026-12-20).
   *  칸 안에 두면 sticky 칸과 같은 합성 층이라 한 프레임도 어긋나지 않는다. 격자를 다시 그리면(renderGrid - 가상 스크롤 · 확대 포함) 끝에서 다시 붙인다.
   *  tbody 에 옛 겹층 이름(fltLay)을 붙여 둔다 - 선택자 #fltLay .flt 가 그대로 맞는다 */
  function renderFilterBtns() {
    const x = X(); if (!x) return;
    for (const b of document.querySelectorAll("#grid .flt")) b.remove();
    for (const t of document.querySelectorAll("#grid td.fh")) t.classList.remove("fh");
    const body = $("#grid tbody"); if (!body) return;
    body.id = "fltLay";
    const sh = x.sheet(), g = fRange(sh); if (!g) return;
    const cols = sh.filter.cols || {};
    for (let c = g.c1; c <= g.c2; c++) {
      if (x.colHidden(sh, c)) continue;
      const m = x.mergeAt(sh, g.r1, c), a = m || { r1: g.r1, c1: c, r2: g.r1, c2: c };
      const td = body.querySelector(`td[data-r="${a.r1}"][data-c="${a.c1}"]`); if (!td) continue;  // 가상 스크롤로 빠진 행 · 숨긴 머리 행 - 다시 그릴 때 붙는다
      const on = !!cols[x.colName(c)], o = fltOff(x.rectOf(a), x.rectOf({ r1: g.r1, c1: c, r2: g.r1, c2: c }), td.classList.contains("fzc"), td.classList.contains("fzr"));
      td.classList.add("fh");
      td.insertAdjacentHTML("beforeend", `<button class="flt${on ? " on" : ""}" data-fc="${c}" data-fr="${g.r1}" style="right:${o.right}px;bottom:${o.bottom}px" title="${on ? "필터 걸림 - " : ""}값 고르기·조건·정렬">${on ? "⏷" : "▼"}</button>`);
    }
  }
  function filterMenu(btn, c) {
    const x = X(), sh = x.sheet(), g = fRange(sh), L = x.colName(c), cr = (sh.filter.cols || {})[L] || null;
    const other = hiddenBy(sh, c), vals = new Map(), fills = new Set(), fonts = new Set(); let nums = 0, texts = 0;
    const cut = cr && cr.top ? topCut(sh, g, c, cr) : null, pass = new Set();
    for (let r = g.r1 + 1; r <= g.r2; r++) {
      if (other.has(r)) continue;
      const t = fText(sh, r, c), v = valOf(sh.cells[x.key(r, c)]);
      vals.set(t, (vals.get(t) || 0) + 1); fills.add(fColor(sh, r, c, "fill")); fonts.add(fColor(sh, r, c, "color"));
      if (isNum(v)) nums++; else if (t !== "") texts++;
      if (!cr || critOk(sh, r, c, cr, cut)) pass.add(t);
    }
    const isNumCol = nums > texts, list = [...vals.keys()].sort((a, b) => (a === "" ? 1 : b === "" ? -1 : a.localeCompare(b, "ko", { numeric: true })));
    const kind = isNumCol ? "숫자" : "텍스트";
    const condItems = isNumCol ? [["eq", "같음…"], ["ne", "같지 않음…"], ["gt", "보다 큼…"], ["ge", "크거나 같음…"], ["lt", "보다 작음…"], ["le", "작거나 같음…"], ["between", "해당 범위…"], ["top", "상위 10…"], ["custom", "사용자 지정 필터…"]]
      : [["eq", "같음…"], ["ne", "같지 않음…"], ["begins", "시작 문자…"], ["ends", "끝 문자…"], ["contains", "포함…"], ["notContains", "포함하지 않음…"], ["custom", "사용자 지정 필터…"]];
    const sw = (col, k, at = "col") => `<button class="sw" data-${at}="${k}:${x.esc(col)}" title="${col ? x.esc(col) : k === "fill" ? "채우기 없음" : "자동(기본 글자색)"}"><i style="background:${col || (k === "fill" ? "#fff" : "#000")}"></i>${col ? "" : k === "fill" ? "채우기 없음" : "자동"}</button>`;
    const colorSec = (at) => (fills.size > 1 ? `<div class="sub"><small>셀 색</small>${[...fills].map((f) => sw(f, "fill", at)).join("")}</div>` : "") + (fonts.size > 1 ? `<div class="sub"><small>글꼴 색</small>${[...fonts].map((f) => sw(f, "font", at)).join("")}</div>` : "");
    const hasColor = fills.size > 1 || fonts.size > 1;
    document.querySelectorAll(".fltPop").forEach((m) => m.remove());
    const pop = document.createElement("div"); pop.className = "fltPop";
    pop.innerHTML = `<button data-fs="a">오름차순 정렬</button><button data-fs="d">내림차순 정렬</button>
      <button data-fx="csort" ${hasColor ? "" : "disabled"}>색 기준 정렬 ▸</button><div class="more" data-more="csort" hidden>${colorSec("scol")}</div><hr>
      <button data-fx="clear" ${cr ? "" : "disabled"}>"${x.esc(fText(sh, g.r1, c) || L)}"에서 필터 해제</button>
      <button data-fx="color" ${hasColor ? "" : "disabled"}>색 기준 필터 ▸</button><div class="more" data-more="color" hidden>${colorSec("col")}</div>
      <button data-fx="cond">${kind} 필터 ▸</button><div class="more" data-more="cond" hidden>${condItems.map(([k, t]) => `<button data-op="${k}">${t}</button>`).join("")}</div><hr>
      <input type="search" class="q" placeholder="검색">
      <label class="all"><input type="checkbox" data-all checked> <span>(모두 선택)</span></label>
      <label class="add" hidden title="지금 필터에 걸린 값은 그대로 두고 검색 결과에서 고른 값을 더합니다"><input type="checkbox" data-add> 현재 선택 영역을 필터에 추가</label>
      <div class="vals">${list.map((t, i) => `<label data-t="${i}"><input type="checkbox" data-i="${i}" ${pass.has(t) ? "checked" : ""}> ${x.esc(t === "" ? "(빈 칸)" : t)} <small>${vals.get(t)}</small></label>`).join("")}</div>
      <div class="acts"><button data-fa="ok" class="primary">확인</button><button data-fa="no">취소</button></div>`;
    const R = btn.getBoundingClientRect(); Object.assign(pop.style, { left: Math.min(R.left, innerWidth - 260) + "px", top: Math.min(R.bottom + 2, innerHeight - 420) + "px" });
    document.body.appendChild(pop);
    const shown = () => [...pop.querySelectorAll("label[data-t]")].filter((l) => !l.hidden).map((l) => l.querySelector("input"));
    const syncAll = () => { const b = shown(); pop.querySelector("[data-all]").checked = b.length > 0 && b.every((i) => i.checked); };
    syncAll();
    const q = pop.querySelector(".q");
    q.oninput = () => {  // 검색 - 맞는 값만 보이고 모두 체크(엑셀과 같다)
      const s = q.value.trim().toLowerCase();
      pop.querySelectorAll("label[data-t]").forEach((l) => { const t = list[+l.dataset.t]; l.hidden = !!s && !(t === "" ? "(빈 칸)" : t).toLowerCase().includes(s); if (s) l.querySelector("input").checked = !l.hidden; });
      pop.querySelector("label.all span").textContent = s ? "(검색 결과 모두 선택)" : "(모두 선택)"; pop.querySelector("label.add").hidden = !s; syncAll();
    };
    pop.querySelector("[data-all]").onchange = (e) => shown().forEach((b) => (b.checked = e.target.checked));
    pop.addEventListener("change", (e) => { if (e.target.matches("input[data-i]")) syncAll(); });
    const close = () => { pop.remove(); document.removeEventListener("mousedown", off); };
    function off(e) { if (!pop.contains(e.target) && !e.target.closest(".fltDlg")) close(); }
    setTimeout(() => document.addEventListener("mousedown", off), 0);
    pop.addEventListener("keydown", (e) => { if (e.key === "Escape") close(); if (e.key === "Enter" && e.target === q) pop.querySelector('[data-fa="ok"]').click(); e.stopPropagation(); });
    pop.addEventListener("click", (e) => {
      const fs = e.target.closest("[data-fs]"), fx = e.target.closest("[data-fx]"), op = e.target.closest("[data-op]"), col = e.target.closest("[data-col]"), scol = e.target.closest("[data-scol]"), fa = e.target.closest("[data-fa]");
      if (fs) {
        close(); const S = N().S, keep = { sel: S.sel, cur: S.cur };
        S.sel = { ...g }; S.cur = { r: g.r1, c };
        sortRange(fs.dataset.fs === "d", true); S.sel = keep.sel; S.cur = keep.cur; filterReapply();
      } else if (fx && !fx.disabled) {
        if (fx.dataset.fx === "clear") { close(); setCrit(c, null); }
        else { const m = pop.querySelector(`[data-more="${fx.dataset.fx}"]`); m.hidden = !m.hidden; }
      } else if (scol) {
        close(); const S = N().S, keep = { sel: S.sel, cur: S.cur }, i = scol.dataset.scol.indexOf(":");
        S.sel = { ...g }; S.cur = { r: g.r1, c };
        sortRange(false, true, { k: scol.dataset.scol.slice(0, i) === "fill" ? "fill" : "color", v: scol.dataset.scol.slice(i + 1) }); S.sel = keep.sel; S.cur = keep.cur; filterReapply();
      } else if (col) { close(); const i = col.dataset.col.indexOf(":"), k = col.dataset.col.slice(0, i), v = col.dataset.col.slice(i + 1); setCrit(c, k === "fill" ? { fill: v } : { font: v }); }
      else if (op) { close(); condDlg(c, op.dataset.op, cr, list.filter((t) => t !== ""), isNumCol); }
      else if (fa) {
        if (fa.dataset.fa === "ok") {
          const searching = !!q.value.trim(), picked = (searching ? shown() : [...pop.querySelectorAll("input[data-i]")]).filter((b) => b.checked).map((b) => list[+b.dataset.i]);
          const add = searching && pop.querySelector("[data-add]").checked;  // 엑셀 "현재 선택 영역을 필터에 추가" - 지금 보이는 값에 검색해 고른 값을 더한다
          const keep = add ? (cr && cr.vals ? cr.vals : [...pass]) : [], vs = [...new Set([...keep, ...picked])];
          const all = (!searching || add) && list.every((t) => vs.includes(t)) && !other.size;
          setCrit(c, all ? null : { vals: vs });
        }
        close();
      }
    });
    q.focus();
  }
  function condDlg(c, op, cr, items, isNumCol) {  // 사용자 지정 자동 필터 - 조건 두 개(그리고·또는) · 상위 10
    const x = X(), L = x.colName(c);
    document.querySelectorAll(".fltDlg").forEach((m) => m.remove());
    const dlg = document.createElement("div"); dlg.className = "fltDlg";
    const opts = (sel) => `<option value="">(없음)</option>` + Object.entries(OPS).map(([k, t]) => `<option value="${k}"${k === sel ? " selected" : ""}>${t}</option>`).join("");
    const dl = `<datalist id="fltVals">${items.slice(0, 300).map((t) => `<option value="${x.esc(t)}">`).join("")}</datalist>`;
    if (op === "top") {
      const t = cr && cr.top ? cr : { top: 10 };
      dlg.innerHTML = `<b>상위 10 자동 필터 - ${L} 열</b><div class="row"><select data-k="dir"><option value="top">상위</option><option value="bottom"${t.bottom ? " selected" : ""}>하위</option></select><input type="number" data-k="n" min="1" value="${t.top}" style="width:70px"><select data-k="pct"><option value="">항목</option><option value="1"${t.pct ? " selected" : ""}>%</option></select></div><div class="acts"><button data-d="ok" class="primary">확인</button><button data-d="no">취소</button></div>`;
    } else {
      const cur = cr && cr.cond ? cr.cond : [], a = op === "custom" ? cur[0] || { op: "eq" } : op === "between" ? { op: "ge" } : { op }, b = op === "custom" ? cur[1] || {} : op === "between" ? { op: "le" } : {};
      const orOn = op === "custom" ? !!(cr && cr.or) : false;
      const row = (q, i) => `<div class="row"><select data-k="op${i}">${opts(q.op)}</select><input type="text" list="fltVals" data-k="v${i}" value="${x.esc(q.v == null ? "" : String(q.v))}"></div>`;
      dlg.innerHTML = `<b>사용자 지정 자동 필터 - ${L} 열</b><small>찾을 조건 · 같음·같지 않음은 ? = 한 글자, * = 여러 글자</small>${row(a, 0)}<div class="row andor"><label><input type="radio" name="fao" value="and"${orOn ? "" : " checked"}> 그리고</label><label><input type="radio" name="fao" value="or"${orOn ? " checked" : ""}> 또는</label></div>${row(b, 1)}${dl}<div class="acts"><button data-d="ok" class="primary">확인</button><button data-d="no">취소</button></div>`;
    }
    document.body.appendChild(dlg);
    const get = (k) => dlg.querySelector(`[data-k="${k}"]`);
    const ok = () => {
      if (op === "top") { const n = Math.max(1, Math.round(+get("n").value || 10)); setCrit(c, { top: n, ...(get("dir").value === "bottom" ? { bottom: true } : {}), ...(get("pct").value ? { pct: true } : {}) }); }
      else {
        const num = (s) => (s !== "" && isFinite(+s) ? +s : s);
        const cond = [0, 1].map((i) => ({ op: get("op" + i).value, v: num(get("v" + i).value.trim()) })).filter((q) => q.op);
        if (!cond.length) { setCrit(c, null); dlg.remove(); return; }
        setCrit(c, { cond, ...(dlg.querySelector('input[name="fao"]:checked').value === "or" && cond.length > 1 ? { or: true } : {}) });
      }
      dlg.remove();
    };
    dlg.addEventListener("click", (e) => { const d = e.target.closest("[data-d]"); if (!d) return; if (d.dataset.d === "ok") ok(); else dlg.remove(); });
    dlg.addEventListener("keydown", (e) => { if (e.key === "Escape") dlg.remove(); if (e.key === "Enter") ok(); e.stopPropagation(); });
    const first = dlg.querySelector("input"); if (first) { first.focus(); first.select(); }
  }
  // ---------------------------------------------------------------- 표(엑셀 ListObject) - 탭 tables [{name, ref, cols, header(false = 머리글 없음), totals, style}]
  // 표로 만들기(Ctrl+L · 브라우저가 Ctrl+T 를 가져가면 Ctrl+L) · 표 스타일(엑셀 내장 이름의 줄무늬 · 머리 · 요약 색을 화면에 - 근사) · 요약 행(SUBTOTAL) · 아래 줄에 넣으면 표가 넓어짐 · 범위로 변환
  const TB_STYLES = [["TableStyleLight1", "밝게 1"], ["TableStyleLight9", "밝게 9"], ["TableStyleLight15", "밝게 15"], ["TableStyleMedium2", "보통 2"], ["TableStyleMedium3", "보통 3"],
    ["TableStyleMedium4", "보통 4"], ["TableStyleMedium7", "보통 7"], ["TableStyleMedium9", "보통 9"], ["TableStyleDark1", "어둡게 1"], ["TableStyleDark2", "어둡게 2"]];
  const hexMix = (a, b, t) => "#" + [1, 3, 5].map((i) => Math.round(parseInt(a.slice(i, i + 2), 16) * (1 - t) + parseInt(b.slice(i, i + 2), 16) * t).toString(16).padStart(2, "0")).join("").toUpperCase();
  const TB_ACC = ["#000000", "#4472C4", "#ED7D31", "#A5A5A5", "#FFC000", "#5B9BD5", "#70AD47"];  // 오피스 테마 강조색 1~6(앞 = 검정 묶음)
  /** 엑셀 표 스타일 이름 → 화면 색 {head{fill, color, b, line}, band1, band2, color(본문 글자), tot{b, line, fill, color}} - 엑셀 내장 표의 대표 모양을 근사 */
  function tableLook(name) {
    const m = /^TableStyle(Light|Medium|Dark)(\d+)$/i.exec(String(name || "TableStyleMedium2").replace(/\s+/g, ""));
    if (!m) return null;
    const kind = m[1].toLowerCase(), n = +m[2], i = (n - 1) % 7, grp = Math.floor((n - 1) / 7), acc = TB_ACC[i], blk = i === 0;
    const tint = (t) => hexMix(blk ? "#808080" : acc, "#FFFFFF", t), shade = (t) => hexMix(acc, "#000000", t);
    if (kind === "light") {
      if (grp === 1) return { head: { fill: acc, color: "#FFFFFF", b: true }, line: acc, tot: { b: true, line: acc } };
      return { head: { b: true, line: acc }, band1: blk ? "#D9D9D9" : tint(0.8), color: blk || grp === 2 ? null : shade(0.25), tot: { b: true, line: acc } };
    }
    if (kind === "medium") {
      if (grp === 0) return { head: { fill: acc, color: "#FFFFFF", b: true }, band1: blk ? "#D9D9D9" : tint(0.8), tot: { b: true, line: acc } };
      if (grp === 1) return { head: { fill: acc, color: "#FFFFFF", b: true }, band1: blk ? "#A6A6A6" : tint(0.6), band2: blk ? "#D9D9D9" : tint(0.8), tot: { b: true, line: acc } };
      if (grp === 2) return { head: { fill: "#000000", color: "#FFFFFF", b: true }, band1: blk ? "#D9D9D9" : tint(0.8), tot: { b: true, line: "#000000" } };
      return { head: { fill: blk ? "#BFBFBF" : tint(0.6), b: true }, band1: blk ? "#D9D9D9" : tint(0.8), band2: blk ? "#F2F2F2" : tint(0.9), tot: { b: true, line: acc } };
    }
    if (grp === 0) return { head: { fill: "#000000", color: "#FFFFFF", b: true }, band1: blk ? "#595959" : shade(0.25), band2: blk ? "#737373" : acc, color: "#FFFFFF", tot: { b: true, fill: blk ? "#262626" : shade(0.5), color: "#FFFFFF" } };
    return { head: { fill: "#000000", color: "#FFFFFF", b: true }, band1: tint(0.6), band2: tint(0.8), tot: { b: true, line: "#000000" } };
  }
  const tbRange = (tb) => X().parseRange(String(tb.ref || ""));
  function tableAt(sh, r, c) { for (const tb of sh.tables || []) { const g = tbRange(tb); if (g && r >= g.r1 && r <= g.r2 && c >= g.c1 && c <= g.c2) return tb; } return null; }
  /** 탭의 표 → Map(행*4096+열 → 표 스타일 서식 {fill, color, b, tbB(머리 아래 선), tbT(요약 위 선)}) - 칸에 직접 준 서식이 이긴다(엑셀과 같다) */
  function tableMap(sh) {
    if (!sh.tables || !sh.tables.length) return null;
    const out = new Map();
    for (const tb of sh.tables) {
      const g = tbRange(tb), L = g && tableLook(tb.style); if (!L) continue;
      const hd = tb.header !== false, d1 = hd ? g.r1 + 1 : g.r1, d2 = tb.totals ? g.r2 - 1 : g.r2;
      for (let c = g.c1; c <= g.c2; c++) {
        if (hd) out.set(g.r1 * 4096 + c, { ...(L.head.fill ? { fill: L.head.fill } : {}), ...(L.head.color ? { color: L.head.color } : {}), b: true, ...(L.head.line ? { tbB: L.head.line } : {}) });
        for (let r = d1; r <= d2; r++) { const band = (r - d1) % 2 === 0 ? L.band1 : L.band2; const o = {}; if (band) o.fill = band; if (L.color) o.color = L.color; if (o.fill || o.color) out.set(r * 4096 + c, o); }
        if (tb.totals && g.r2 >= d1) out.set(g.r2 * 4096 + c, { b: true, ...(L.tot.fill ? { fill: L.tot.fill } : {}), ...(L.tot.color ? { color: L.tot.color } : {}), ...(L.tot.line ? { tbT: L.tot.line } : {}) });
      }
    }
    return out;
  }
  function tbName(doc) { const used = new Set(); for (const s of doc.sheets || []) for (const t of s.tables || []) used.add(String(t.name).toLowerCase()); let i = 1; while (used.has("표" + i)) i++; return "표" + i; }
  function tbCols(sh, g, header) {
    const x = X(), seen = new Set(), out = [];
    for (let c = g.c1; c <= g.c2; c++) {
      let h = header ? String(N().display(N().effCell(sh.cells[x.key(g.r1, c)])) || "").trim() : "";
      if (!h) h = "열" + (c - g.c1 + 1);
      let u = h, k = 2; while (seen.has(u.toLowerCase())) u = h + k++;
      seen.add(u.toLowerCase()); out.push(u);
    }
    return out;
  }
  /** 표로 만들기 창 - 범위(고른 범위 · 한 칸이면 이어진 데이터) · 머리글 포함 · 스타일 */
  function tableCreate() {
    const x = X(), S = N().S, sh = x.sheet(), esc = x.esc, d0 = S.deck;
    if (S.edit) x.endEdit(true);
    if (tableAt(sh, S.cur.r, S.cur.c)) { x.toast("이미 표 안입니다 - 데이터 ▾ 표 › 에서 스타일 · 요약 행 · 범위로 변환"); return; }
    let g = x.clampRange(S.sel); if (g.r1 === g.r2 && g.c1 === g.c2) g = region(sh, S.cur.r, S.cur.c);
    const p = sortPrep(); const head0 = p.header || [...Array(g.c2 - g.c1 + 1)].every((_, j) => typeof valOf(sh.cells[x.key(g.r1, g.c1 + j)]) === "string");
    document.querySelectorAll(".tblDlg").forEach((y) => y.remove());
    const dlg = document.createElement("div"); dlg.className = "fmtDlg tblDlg";
    const sw = (st) => { const L = tableLook(st); return `<span class="cfSw" style="background:linear-gradient(${L.head.fill || "#fff"} 0 34%,${L.band1 || "#fff"} 34% 67%,${L.band2 || "#fff"} 67%);width:30px;min-width:30px"></span>`; };
    dlg.innerHTML = `<b>표 만들기</b>
      <div class="row">표에 사용할 데이터 <input data-k="ref" value="${esc(x.rangeName(g))}" style="flex:1"></div>
      <div class="row"><label><input type="checkbox" data-k="head"${head0 ? " checked" : ""}> 머리글 포함</label></div>
      <div class="sec"><h4>표 스타일</h4><div class="row" style="flex-wrap:wrap">${TB_STYLES.map(([k, l], i) => `<label title="${esc(k)}"><input type="radio" name="tbst" value="${k}"${i === 3 ? " checked" : ""}> ${sw(k)} ${esc(l)}</label>`).join("")}</div></div>
      <div class="hint">머리글에 필터 단추 · 줄무늬 · 아래 줄에 넣으면 표가 넓어집니다 · 수식에서 표1[열] 로 부를 수 있습니다</div>
      <div class="acts"><span style="flex:1"></span><button class="chip sm" data-t="no">취소</button><button class="chip sm primary" data-t="ok">확인</button></div>`;
    document.body.appendChild(dlg);
    const q = (k) => dlg.querySelector(`[data-k="${k}"]`), close = () => { dlg.remove(); x.focusGrid(); };
    const ok = () => {
      const h = x.parseRange(q("ref").value.trim().replace(/\$/g, "").toUpperCase()); if (!h) { x.toast("범위를 A1:D9 꼴로 적으세요"); return; }
      const hd = q("head").checked; if (h.r2 <= h.r1 && hd) { x.toast("머리글 아래에 데이터 줄이 하나는 있어야 합니다"); return; }
      for (const s of N().S.deck.sheets) for (const t of s.tables || []) { const o = s === sh && tbRange(t); if (o && !(o.r2 < h.r1 || o.r1 > h.r2 || o.c2 < h.c1 || o.c1 > h.c2)) { x.toast(`표 ${t.name} 와 겹칩니다`); return; } }
      const st = (dlg.querySelector('input[name="tbst"]:checked') || {}).value || "TableStyleMedium2";
      close(); if (N().S.deck !== d0) return;
      const tb = { name: tbName(N().S.deck), ref: x.rangeName(h), cols: tbCols(sh, h, hd), ...(hd ? {} : { header: false }), style: st };
      x.mutate(() => {
        sh.tables = (sh.tables || []).concat([tb]);
        if (hd) for (let c = h.c1; c <= h.c2; c++) { const k = x.key(h.r1, c), v = valOf(sh.cells[k]); if (v == null || v === "") N().setInput(sh, k, tb.cols[c - h.c1]); }  // 빈 머리글 칸 = 열1 · 열2
        if (hd && !sh.filter) sh.filter = { ref: tb.ref };  // 머리글 필터 단추 = 탭 자동 필터(같은 범위 - 내보낼 때는 표의 필터로)
      });
      x.toast(`${tb.ref} 를 표 ${tb.name} 로 만들었습니다`);
    };
    dlg.addEventListener("click", (e) => { const b = e.target.closest("[data-t]"); if (!b) return; if (b.dataset.t === "ok") ok(); else close(); });
    dlg.addEventListener("keydown", (e) => { e.stopPropagation(); if (e.key === "Escape") close(); if (e.key === "Enter") { e.preventDefault(); ok(); } });
    q("ref").focus(); q("ref").select();
  }
  function tableEdit(fn, msg) {
    const x = X(), S = N().S, sh = x.sheet(), tb = tableAt(sh, S.cur.r, S.cur.c);
    if (!tb) { x.toast("지금 칸이 표 안이 아닙니다 - 표 안의 칸을 고른 뒤 쓰세요"); return; }
    const i = sh.tables.indexOf(tb), r = x.mutate(() => { const t = { ...tb }; const res = fn(t, sh); if (res === false) return false; sh.tables = sh.tables.map((y, j) => (j === i ? t : y)).filter((y) => !y._drop); if (!sh.tables.length) delete sh.tables; return true; });
    if (r !== false && msg) x.toast(typeof msg === "function" ? msg(tb) : msg);
  }
  /** 요약 행 켜기 · 끄기 - 켜면 표 아래 줄을 표에 넣고 첫 열 '요약' · 끝 열 =SUBTOTAL(109,표1[열])(엑셀 기본) · 끄면 그 줄을 비우고 표에서 뺀다 */
  function tableTotals() {
    const x = X();
    tableEdit((t, sh) => {
      const g = tbRange(t), last = t.cols[t.cols.length - 1];
      if (t.totals) { for (let c = g.c1; c <= g.c2; c++) delete sh.cells[x.key(g.r2, c)]; delete t.totals; t.ref = x.rangeName({ ...g, r2: g.r2 - 1 }); return true; }
      const r = g.r2 + 1; for (let c = g.c1; c <= g.c2; c++) { const v = valOf(sh.cells[x.key(r, c)]); if (v != null && v !== "") { x.toast("표 바로 아래 줄이 비어 있어야 요약 행을 넣을 수 있습니다"); return false; } }
      t.totals = true; t.ref = x.rangeName({ ...g, r2: r });
      N().setInput(sh, x.key(r, g.c1), "요약");
      if (g.c2 > g.c1 || typeof valOf(sh.cells[x.key(g.r2, g.c2)]) === "number") N().setInput(sh, x.key(r, g.c2), `=SUBTOTAL(109,${t.name}[${last}])`);
      if (x.growSize) x.growSize(sh, r, g.c2);
      if (sh.filter && sh.filter.ref === x.rangeName(g)) sh.filter = { ...sh.filter, ref: x.rangeName({ ...g, r2: r - 1 }) };
      return true;
    }, (tb) => (tb.totals ? "요약 행을 뺐습니다" : "요약 행을 넣었습니다 - 끝 열 = SUBTOTAL(109, …)"));
  }
  function tableStyle(st) { tableEdit((t) => { t.style = st; return true; }, "표 스타일을 바꿨습니다"); }
  /** 탭 필터가 표 t(범위 g)가 건 것인가 - 필터 범위 = 표 범위 또는 요약 행을 뺀 머리+본문 범위(요약 행을 켜면 필터는 요약 행 앞까지 - tableTotals). 순수(sheet_table_filter_check.js) */
  function tableFilterOwned(flt, t, g, rangeName) {
    if (!flt || !t || !g) return false;
    const body = t.totals && g.r2 > g.r1 ? rangeName({ ...g, r2: g.r2 - 1 }) : null;
    return flt.ref === t.ref || flt.ref === rangeName(g) || (body !== null && flt.ref === body);
  }
  /** 범위로 변환 - 표 정의만 지우고 칸 · 서식은 그대로. 표를 부르는 수식(표1[열] · [@열])은 칸 주소로 바꾼다(엑셀과 같다) */
  function tableToRange() {
    const x = X();
    tableEdit((t, sh) => {
      const g = tbRange(t), hd = t.header !== false, d1 = hd ? g.r1 + 1 : g.r1, d2 = t.totals ? g.r2 - 1 : g.r2, esc = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
      const colOf = (nm) => { const j = t.cols.findIndex((c) => c.toLowerCase() === String(nm).replace(/'/g, "").trim().toLowerCase()); return j < 0 ? null : g.c1 + j; };
      const abs = (r, c) => "$" + x.colName(c) + "$" + (r + 1);
      let left = 0;
      for (const s of N().S.deck.sheets) for (const [k, raw] of Object.entries(s.cells)) {
        if (!raw || typeof raw !== "object" || !raw.f) continue;
        const p = x.parseRef(k), own = s === sh && p && p.r >= g.r1 && p.r <= g.r2 && p.c >= g.c1 && p.c <= g.c2;
        let f = raw.f.replace(new RegExp(`(?:${esc(t.name)})?\\[@\\[?([^\\]]+)\\]?\\]`, "gi"), (m0, nm) => { if (!own && !m0.toLowerCase().startsWith(t.name.toLowerCase())) return m0; const c = colOf(nm); return c == null || !p ? m0 : x.colName(c) + (p.r + 1); });
        f = f.replace(new RegExp(`${esc(t.name)}\\[([^\\[\\]#@]+)\\]`, "gi"), (m0, nm) => { const c = colOf(nm); return c == null ? m0 : `${abs(d1, c)}:${abs(d2, c)}`; });
        f = f.replace(new RegExp(`${esc(t.name)}(?![\\p{L}\\p{N}_\\[])`, "giu"), () => `${abs(d1, g.c1)}:${abs(d2, g.c2)}`);
        if (new RegExp(`${esc(t.name)}\\[`, "i").test(f)) left++;
        if (f !== raw.f) { s.cells[k] = { ...raw, f }; delete s.cells[k].v; }
      }
      if (tableFilterOwned(sh.filter, t, g, x.rangeName)) delete sh.filter;  // 표가 건 필터(표 범위 · 요약 행을 뺀 머리+본문)는 같이 없앤다 - 가린 행(filter.rows)도 다시 보인다(엑셀과 같다). 따로 건 다른 범위 필터는 그대로
      t._drop = true;
      if (left) x.toast(`표를 부르는 수식 ${left}개는 바꾸지 못했습니다(#Headers · #Totals 같은 특수 지정)`, 4000);
      return true;
    }, (tb) => `표 ${tb.name} 를 범위로 바꿨습니다`);
  }
  /** 칸에 넣은 뒤(sheet.js endEdit 의 mutate 안) - 표 바로 아래 줄(또는 머리글 오른쪽 칸)에 넣으면 표를 넓히고, 머리글 칸을 고치면 열 이름을 맞춘다 */
  function tableGrow(sh, r, c, text) {
    const x = X();
    if (!sh.tables || !sh.tables.length) return;
    sh.tables = sh.tables.map((tb) => {
      const g = tbRange(tb); if (!g) return tb;
      const hd = tb.header !== false;
      if (hd && r === g.r1 && c >= g.c1 && c <= g.c2) { const cols = tb.cols.slice(); cols[c - g.c1] = String(text || "").trim() || "열" + (c - g.c1 + 1); return { ...tb, cols }; }
      if (String(text || "") === "") return tb;
      if (!tb.totals && r === g.r2 + 1 && c >= g.c1 && c <= g.c2) {
        const ng = { ...g, r2: r };
        if (sh.filter && sh.filter.ref === tb.ref) sh.filter = { ...sh.filter, ref: x.rangeName(ng) };
        return { ...tb, ref: x.rangeName(ng) };
      }
      if (hd && r === g.r1 && c === g.c2 + 1 && !tableAt(sh, r, c)) {
        const ng = { ...g, c2: c };
        if (sh.filter && sh.filter.ref === tb.ref) sh.filter = { ...sh.filter, ref: x.rangeName(ng) };
        return { ...tb, ref: x.rangeName(ng), cols: tb.cols.concat([String(text).trim()]) };
      }
      return tb;
    });
  }
  function tableMenu() {
    const x = X(), S = N().S, sh = x.sheet(), tb = tableAt(sh, S.cur.r, S.cur.c);
    const cur = tb ? String(tb.style || "TableStyleMedium2").replace(/\s+/g, "") : "";
    return [{ label: "표로 만들기…", key: "Ctrl+L", disabled: !!tb, act: tableCreate },
      { label: "표 스타일", disabled: !tb, sub: TB_STYLES.map(([k, l]) => ({ label: `${l} (${k.replace("TableStyle", "")})`, on: k === cur, act: () => tableStyle(k) })) },
      { label: tb && tb.totals ? "요약 행 끄기" : "요약 행 켜기", disabled: !tb, act: tableTotals },
      { label: "범위로 변환", disabled: !tb, act: tableToRange }];
  }

  // ---------------------------------------------------------------- 중복된 항목 제거 · 텍스트 나누기(엑셀 데이터 탭)
  function dataRange() {
    const S = N().S, x = X(); let g = x.clampRange(S.sel);
    if (g.r1 === g.r2 && g.c1 === g.c2) g = region(x.sheet(), S.cur.r, S.cur.c);
    return g;
  }
  // 확인·입력은 공용 대화 상자(nexa-dialog.js). 물음이 떠 있는 사이 문서가 밖에서 바뀌었으면 그만둔다(sheet.js 와 같은 기준)
  const ask = (t, v, o) => NexaDialog.prompt(t, v, o), sure = (t, o) => NexaDialog.confirm(t, o);
  const sameDoc = (d0) => N().S.deck === d0 || (X().toast("그 사이 문서가 밖에서 바뀌어 그만두었습니다 - 다시 해 주세요", 4000), false);
  async function removeDuplicates() {
    const x = X(), sh = x.sheet(), g = dataRange();
    if (g.r2 <= g.r1) { x.toast("두 줄 이상인 범위에서 씁니다"); return; }
    const first = [];
    for (let c = g.c1; c <= g.c2; c++) first.push(valOf(sh.cells[x.key(g.r1, c)]));
    const head = first.every((v) => typeof v === "string" || v == null) && first.some((v) => v);
    const d0 = N().S.deck;
    const hasHead = head && (await sure(`${x.rangeName(g)} 의 중복된 행을 지웁니다(모든 열이 같은 행 - 처음 것만 남김).\n\n첫 줄(${first.filter(Boolean).slice(0, 4).join(", ")}…)이 머리글인가요?`, { title: "중복된 행 지우기", ok: "머리글 - 그대로 둔다", cancel: "첫 줄도 데이터" }));
    if (!sameDoc(d0)) return;
    const r0 = hasHead ? g.r1 + 1 : g.r1, seen = new Set(), keep = [];
    for (let r = r0; r <= g.r2; r++) {
      const sig = JSON.stringify(Array.from({ length: g.c2 - g.c1 + 1 }, (_, j) => String(N().display(N().effCell(sh.cells[x.key(r, g.c1 + j)]))).toLowerCase()));
      if (seen.has(sig)) continue; seen.add(sig); keep.push(r);
    }
    const removed = g.r2 - r0 + 1 - keep.length;
    if (!removed) { x.toast("중복된 행이 없습니다"); return; }
    x.mutate(() => {
      const rows = keep.map((r) => Array.from({ length: g.c2 - g.c1 + 1 }, (_, j) => sh.cells[x.key(r, g.c1 + j)]));
      for (let i = 0; i <= g.r2 - r0; i++) for (let j = 0; j <= g.c2 - g.c1; j++) {
        const k = x.key(r0 + i, g.c1 + j), v = rows[i] ? rows[i][j] : undefined;
        if (v === undefined) delete sh.cells[k];
        else { const o = x.clone(v); if (o && typeof o === "object" && o.f && keep[i] !== r0 + i) { o.f = N().shiftFormula(o.f, r0 + i - keep[i], 0); delete o.v; } sh.cells[k] = o; }
      }
    });
    x.toast(`중복된 행 ${removed}개를 지웠습니다 - ${keep.length}개 남음`, 3500);
  }
  async function textToColumns() {
    const S = N().S, x = X(), sh = x.sheet(), g = x.clampRange(S.sel), d0 = S.deck;
    if (g.c1 !== g.c2) { x.toast("한 열만 고른 뒤 씁니다(나눈 값은 오른쪽 열로)"); return; }
    const ans = await ask("나눌 기호 - 쉼표(,) · 탭 · 공백 · 세미콜론(;) 또는 직접 입력", ",", { title: "텍스트 나누기", ok: "나누기" }); if (ans == null || !sameDoc(d0)) return;
    const sep = { "탭": "\t", "tab": "\t", "공백": " ", "space": " " }[ans.trim().toLowerCase()] || ans;
    if (!sep) return;
    const parts = []; let width = 0;
    for (let r = g.r1; r <= g.r2; r++) { const t = String(N().display(N().effCell(sh.cells[x.key(r, g.c1)])) || ""); const ps = t === "" ? [] : sep === " " ? t.trim().split(/\s+/) : t.split(sep); parts.push(ps); width = Math.max(width, ps.length); }
    if (width < 2) { x.toast(`"${ans}" 로 나눌 값이 없습니다`); return; }
    let busy = 0; for (let r = g.r1; r <= g.r2; r++) for (let j = 1; j < width; j++) { const v = valOf(sh.cells[x.key(r, g.c1 + j)]); if (v != null && v !== "") busy++; }
    if (busy && !((await sure(`오른쪽 ${width - 1}열에 값이 있는 칸 ${busy}개를 덮어씁니다. 계속할까요?`, { title: "텍스트 나누기", ok: "덮어쓰기", danger: true })) && sameDoc(d0))) return;
    x.mutate(() => { for (let i = 0; i < parts.length; i++) for (let j = 0; j < width; j++) { const k = x.key(g.r1 + i, g.c1 + j); const t = parts[i][j]; if (t === undefined) { if (j) { const o = { ...x.cellObj(sh, k) }; delete o.v; delete o.f; x.putCell(sh, k, o); } continue; } N().setInput(sh, k, t.trim()); } });
    x.toast(`${parts.length}줄을 ${width}열로 나눴습니다`);
  }
  function dataMenu(btn) {
    const x = X(), sh = x.sheet();
    x.openMenu(btn, [
      { label: sh.filter ? "필터 끄기 (Ctrl+Shift+L)" : "필터 켜기 (Ctrl+Shift+L)", act: filterToggle },
      { label: "필터 지우기(모든 조건)", disabled: !(sh.filter && sh.filter.cols), act: filterClear },
      { label: "다시 적용", disabled: !sh.filter, act: filterReapply }, { label: "정렬…", act: sortDialog },  // 사용자 지정 정렬(여러 기준)
      "-",
      { label: "중복된 항목 제거…", act: removeDuplicates }, { label: "텍스트 나누기…(한 열 → 여러 열)", act: textToColumns },
      "-",
      { label: "숨기기", sub: [{ label: "고른 행 숨기기", act: () => hide("r", true) }, { label: "고른 열 숨기기", act: () => hide("c", true) },
        { label: "행 숨기기 취소(고른 범위와 그 옆)", act: () => hide("r", false) }, { label: "열 숨기기 취소(고른 범위와 그 옆)", act: () => hide("c", false) }] },  // 메뉴 14개 상한 - 넷을 하위 메뉴로
      { label: "표", sub: tableMenu() },  // 표로 만들기 · 스타일 · 요약 행 · 범위로 변환
      { label: "그룹", sub: groupMenu() },  // 행 · 열 그룹(윤곽) - 묶기 · 풀기 · 접기 · 펴기 · 수준까지 보이기
      "-",
      { label: "데이터 유효성 검사…", act: dvDialog },
      { label: "드롭다운 목록 만들기·고치기…", act: dvCreate }, { label: "유효성 지우기(고른 범위)", act: dvClear },
      "-",
      { label: "이동 옵션…", act: gotoSpecial },  // 빈 셀 · 수식 · 상수 · 조건부 서식 · 유효성 칸 찾아 차례로
      { label: "조건부 서식", sub: [{ label: "새 규칙…", act: () => condDialog() }, { label: "규칙 관리…", act: condManage }, { label: "조건부 서식 지우기(고른 범위)", act: condClear }] },  // 새 규칙(맨 앞 = 우선순위 1) · 관리(차례 · 중지 · 고치기)
    ]);
  }

  // ---------------------------------------------------------------- 이동 옵션(엑셀 홈 → 찾기 및 선택 → 이동 옵션) - 빈 셀 · 수식 · 상수 · 조건부 서식 · 데이터 유효성
  // 여러 범위 선택이 없으므로 찾은 칸을 표시(테두리)하고 첫 칸을 고른 뒤 막대(◀ ▶)로 차례로 옮겨 다닌다
  let GS = null;  // {tab, list[{r, c}], i, label}
  const GS_KINDS = [["blank", "빈 셀"], ["formula", "수식"], ["const", "상수"], ["cond", "조건부 서식"], ["dv", "데이터 유효성"]];
  /** 찾기(순수 - 탭 · 범위 · 종류 · 값 종류 {num, text, bool, err}) → [{r, c}] 행 → 열 차례 */
  function gsFind(sh, g, kind, types) {
    const x = X(), out = [], errs = /^#(DIV\/0!|VALUE!|REF!|NAME\?|NUM!|N\/A|NULL!|SPILL!|CALC!)$/;
    const typeOk = (v) => (typeof v === "number" ? types.num : typeof v === "boolean" ? types.bool : typeof v === "string" && errs.test(v) ? types.err : types.text);
    const inParts = (list) => (r, c) => list.some((d) => String(d.range || "").split(/\s+/).some((p) => { const h = x.parseRange(p); return h && r >= h.r1 && r <= h.r2 && c >= h.c1 && c <= h.c2; }));
    const cf = kind === "cond" ? inParts(sh.conds || []) : null, dv = kind === "dv" ? inParts(sh.validations || []) : null;
    for (let r = g.r1; r <= g.r2; r++) for (let c = g.c1; c <= g.c2; c++) {
      const raw = sh.cells[x.key(r, c)], v = valOf(raw), f = raw && typeof raw === "object" && raw.f;
      const hit = kind === "blank" ? !f && (v == null || v === "") : kind === "formula" ? !!f && typeOk(v) : kind === "const" ? !f && v != null && v !== "" && typeOk(v) : kind === "cond" ? cf(r, c) : dv(r, c);
      if (hit) out.push({ r, c });
    }
    return out;
  }
  function gsUsed(sh) { const x = X(); let r2 = 0, c2 = 0; for (const k of Object.keys(sh.cells)) { const p = x.parseRef(k); if (p) { r2 = Math.max(r2, p.r); c2 = Math.max(c2, p.c); } } return { r1: 0, c1: 0, r2, c2 }; }
  function gotoSpecial() {
    const x = X(), S = N().S, sh = x.sheet(), esc = x.esc;
    if (S.edit) x.endEdit(true);
    const g0 = x.clampRange(S.sel), one = g0.r1 === g0.r2 && g0.c1 === g0.c2;
    document.querySelectorAll(".gsDlg").forEach((y) => y.remove());
    const dlg = document.createElement("div"); dlg.className = "fmtDlg gsDlg cfDlg";
    dlg.innerHTML = `<b>이동 옵션 - ${one ? "사용한 범위 전체" : esc(x.rangeName(g0))}</b>
      <div class="sec">${GS_KINDS.map(([k, l], i) => `<div class="row"><label><input type="radio" name="gsk" value="${k}"${i === 0 ? " checked" : ""}> ${esc(l)}</label></div>`).join("")}
        <div class="row" data-w="types" style="padding-left:22px">${[["num", "숫자"], ["text", "텍스트"], ["bool", "논리값"], ["err", "오류"]].map(([k, l]) => `<label><input type="checkbox" data-t="${k}" checked> ${l}</label>`).join("")}</div></div>
      <div class="hint">찾은 칸에 테두리를 두르고 첫 칸을 고릅니다 - 막대의 ◀ ▶ 로 차례로 옮겨 갑니다</div>
      <div class="acts"><span style="flex:1"></span><button class="chip sm" data-g="no">취소</button><button class="chip sm primary" data-g="ok">확인</button></div>`;
    document.body.appendChild(dlg);
    const close = () => { dlg.remove(); x.focusGrid(); };
    const sync = () => { const k = (dlg.querySelector('input[name="gsk"]:checked') || {}).value; dlg.querySelector('[data-w="types"]').hidden = k !== "formula" && k !== "const"; };
    dlg.addEventListener("change", sync); sync();
    const ok = () => {
      const k = (dlg.querySelector('input[name="gsk"]:checked') || {}).value || "blank", types = {};
      for (const b of dlg.querySelectorAll("[data-t]")) types[b.dataset.t] = b.checked;
      const list = gsFind(sh, one ? gsUsed(sh) : g0, k, types);
      close();
      if (!list.length) { gsOff(); x.toast("해당하는 칸이 없습니다"); return; }
      GS = { tab: sh.id, list, i: 0, label: (GS_KINDS.find((y) => y[0] === k) || [, k])[1] };
      gsGo(0);
    };
    dlg.addEventListener("click", (e) => { const b = e.target.closest("[data-g]"); if (!b) return; if (b.dataset.g === "ok") ok(); else close(); });
    dlg.addEventListener("keydown", (e) => { e.stopPropagation(); if (e.key === "Escape") close(); if (e.key === "Enter") { e.preventDefault(); ok(); } });
  }
  function gsGo(d) {
    const x = X(); if (!GS || x.sheet().id !== GS.tab) { gsOff(); return; }
    GS.i = (GS.i + d + GS.list.length) % GS.list.length;
    const h = GS.list[GS.i]; x.selectCell(h.r, h.c);
    let bar = $("#gsBar");
    if (!bar) {
      bar = document.createElement("div"); bar.id = "gsBar";
      Object.assign(bar.style, { position: "fixed", right: "24px", bottom: "64px", zIndex: 90, display: "flex", gap: "6px", alignItems: "center", padding: "6px 10px", background: "var(--card, #fff)", border: "1px solid var(--line, #ccc)", borderRadius: "10px", boxShadow: "0 4px 14px rgba(0,0,0,.18)", font: "12.5px var(--font, sans-serif)" });
      bar.addEventListener("mousedown", (e) => { e.preventDefault(); const b = e.target.closest("[data-gs]"); if (!b) return; if (b.dataset.gs === "x") gsOff(); else gsGo(b.dataset.gs === "n" ? 1 : -1); });
      document.body.appendChild(bar);
    }
    bar.innerHTML = `<span>이동 옵션 - ${x.esc(GS.label)} ${GS.i + 1}/${GS.list.length}</span><button class="chip sm" data-gs="p" title="이전">◀</button><button class="chip sm" data-gs="n" title="다음">▶</button><button class="chip sm" data-gs="x" title="닫기(표시 지우기)">✕</button>`;
    gsMarks();
  }
  function gsOff() { GS = null; const b = $("#gsBar"); if (b) b.remove(); document.querySelectorAll("#grid td.gsp").forEach((td) => td.classList.remove("gsp")); }
  function gsMarks() {
    document.querySelectorAll("#grid td.gsp").forEach((td) => td.classList.remove("gsp"));
    if (!GS || !X() || X().sheet().id !== GS.tab) { if (GS) gsOff(); return; }
    for (const h of GS.list) { const td = document.querySelector(`#grid td[data-r="${h.r}"][data-c="${h.c}"]`); if (td) td.classList.add("gsp"); }
  }

  // ---------------------------------------------------------------- 드롭다운(목록 유효성)
  function dvAt(sh, r, c) {  // 이 칸에 걸린 목록 유효성(뒤에 정한 것이 이긴다)
    const x = X(); let hit = null;
    for (const dv of sh.validations || []) for (const part of String(dv.range || "").split(/\s+/)) { const g = x.parseRange(part); if (g && r >= g.r1 && r <= g.r2 && c >= g.c1 && c <= g.c2) hit = dv; }
    return hit;
  }
  function dvItems(dv) {  // 목록 - 직접 적은 것 또는 범위('탭'!A1:A5 · $D$1:$D$3)의 보이는 값
    if (dv.list) return dv.list.map(String);
    const x = X(), S = N().S, src = String(dv.source || "").replace(/^=/, "");
    const m = x.splitTab(src); if (!m) return [];  // 탭 접두 읽기는 공용(sheet.js splitTab - 'O''Neil'!A1 · 'A!B'!A1)
    const sh = m.sheet != null ? S.deck.sheets.find((t) => String(t.name).toLowerCase() === m.sheet.toLowerCase()) : x.sheet(), g = sh && x.parseRange(m.ref.replace(/\$/g, ""));
    if (!g) return [];
    const out = []; x.eachCell(g, (r, c, k) => { const t = N().display(N().effCell(sh.cells[k])); if (t !== "" && !out.includes(t)) out.push(t); });
    return out;
  }
  /** 유효성 ▼ 의 자리 - 활성 칸(td) 안쪽 오른쪽 아래(right · bottom px). 칸 안의 요소라 칸과 한 몸으로 움직인다(틀 고정 sticky · 스크롤 · 가상 스크롤).
   *  채우기 손잡이(칸 오른쪽 아래 모서리 · 안쪽 5px)와 칸 테두리(#curBox 2px)를 비켜 오른쪽 5 · 아래 2 띄운다. 같은 칸에 필터 ▼ 가 있으면 그 왼쪽(17)에 */
  function dvOff(hasFlt) { return { right: hasFlt ? 17 : 5, bottom: 2 }; }
  /** 유효성 ▼ - 활성 칸 td 안에 넣는다. 전에는 #gridIn 위에 절대 좌표로 두고 틀 고정이면 scroll 이벤트로 좌표를 되돌려(placeFilterBtns) 스크롤 때 딸려 갔다 돌아왔다(필터 ▼ 와 같은 까닭).
   *  칸을 옮기면(onSel) 새 칸으로 옮겨 붙이고, 격자를 다시 그리면(renderGrid → onGrid) 다시 붙인다. 감출 때(유효성 없음 · 편집 중 · 칸이 그려지지 않음)는 #gridIn 에 숨겨 둔다(늘 있다 - Alt+↓ · 시나리오가 hidden 을 본다) */
  function renderDv() {
    const x = X(); if (!x) return;
    let b = $("#dvBtn"); if (!b) { b = document.createElement("button"); b.id = "dvBtn"; b.textContent = "▼"; b.title = "목록에서 고르기 (Alt+↓)"; b.hidden = true; $("#gridIn").appendChild(b); }
    for (const t of document.querySelectorAll("#grid td.dvh")) t.classList.remove("dvh");
    const S = N().S, sh = x.sheet(), dv0 = dvAt(sh, S.cur.r, S.cur.c), dv = dv0 && dvType(dv0) === "list" && !dv0.noDrop ? dv0 : null;  // ▼ 는 목록(드롭다운 감춤이 아닌 것)만
    dvTip(dv0);
    const m = x.mergeAt(sh, S.cur.r, S.cur.c) || { r1: S.cur.r, c1: S.cur.c };
    const td = dv && !S.edit ? $(`#grid td[data-r="${m.r1}"][data-c="${m.c1}"]`) : null;
    if (!td) { b.hidden = true; if (b.parentNode !== $("#gridIn")) $("#gridIn").appendChild(b); return; }
    const o = dvOff(!!td.querySelector(".flt"));
    Object.assign(b.dataset, { fr: S.cur.r, fc: S.cur.c }); Object.assign(b.style, { right: o.right + "px", bottom: o.bottom + "px" });
    td.classList.add("dvh"); if (b.parentNode !== td) td.appendChild(b); b.hidden = false;
  }
  /** 목록에 없는 값 - 칸 왼쪽 위 붉은 삼각형(td.dvx 의 .cv::before). 칸의 표지라 칸과 한 몸으로 움직인다(전에는 #gridIn 위 겹층 #dvLay 에 절대 좌표 · 스크롤 이벤트로 되돌림).
   *  자리 - 오른쪽 위는 메모(td.nt ::after) · 댓글(td.cm ::before), 오른쪽 아래는 필터 · 유효성 ▼ 라 왼쪽 위에 둔다 */
  // 그린 칸만 본다(가상 스크롤 창 + 틀 고정 행 - 빠진 행 · 병합에 덮인 칸은 td 가 없다 · 다시 그릴 때 붙는다). 같은 격자 판(G.gen)이면 건너뛴다
  // - 그리기 한 번에 onGrid · onChange 가 같이 부른다. 표지는 고른 칸과 무관해 onSel 은 부르지 않는다. 수식 조건은 계산기 하나(DVC)를 그 호출 안에서 같이 쓴다
  let dvGen = null, DVC = null;
  function dvMarks() {
    const x = X(); if (!x) return;
    const on = !window.NexaPrefs || NexaPrefs.get("dvMarks"), gen = x.G && x.G.gen != null && !on ? "off:" + x.G.gen : x.G && x.G.gen;  // 옵션 dvMarks(기본 켬)를 끈 판은 따로 센다 - 켬/끔이 바뀌면 같은 격자 판이어도 다시
    if (gen != null && gen === dvGen) return;
    dvGen = gen;
    for (const t of document.querySelectorAll("#grid td.dvx")) t.classList.remove("dvx");
    if (!on) return;  // 옵션 dvMarks 를 끄면 표지만 그리지 않는다(▼ 단추 · 입력 때 검사 · 경고는 그대로)
    const sh = x.sheet(), vs = sh.validations || []; if (!vs.length) return;
    const tds = new Map(), rowsOn = new Set();  // 그린 칸 행*4096+열 → td(칸마다 querySelector 대신 한 번 훑는다)
    for (const td of document.querySelectorAll("#grid td[data-r]")) { const r = +td.dataset.r; tds.set(r * 4096 + +td.dataset.c, td); rowsOn.add(r); }
    const rows = [...rowsOn].sort((a, b) => a - b);
    DVC = window.NexaCalc && NexaCalc.evaluator ? NexaCalc.evaluator(N().S.deck) : null;
    try {
      for (const dv of vs) {
        const list = dvType(dv) === "list", items = list ? new Set(dvItems(dv)) : null;
        for (const part of String(dv.range || "").split(/\s+/)) {
          const g0 = x.parseRange(part); if (!g0) continue;
          const g = x.clampRange(g0);
          for (const r of rows) {
            if (r < g.r1 || r > g.r2) continue;
            for (let c = g.c1; c <= g.c2; c++) {
              const td = tds.get(r * 4096 + c); if (!td) continue;
              const t = N().display(N().effCell(sh.cells[x.key(r, c)])); if (t === "" || (list ? items.has(t) : dvOk(sh, dv, r, c))) continue;  // 목록 밖 값 · 규칙(정수 · 날짜 · 길이 · 수식 …)에 맞지 않는 값
              td.classList.add("dvx");
            }
          }
        }
      }
    } finally { DVC = null; }
  }
  // ---------------------------------------------------------------- 데이터 유효성 전 종류(엑셀 데이터 → 데이터 유효성 검사) - 항목 {range, type, op, v1, v2, list | source, blank, noDrop, prompt{title, text}, noPrompt, error{title, text, style}, noError}
  // type 이 없으면 목록(전의 드롭다운). v1 · v2 = 수 또는 수식 글(= 없이 - 참조 $A$1 · 날짜/시간은 엑셀 일련번호) · 사용자 지정의 v1 = 참 · 거짓을 내는 수식(범위 왼쪽 위 칸 기준 상대 참조)
  const DV_TYPES = [["any", "모든 값"], ["whole", "정수"], ["decimal", "소수"], ["list", "목록"], ["date", "날짜"], ["time", "시간"], ["textLength", "글 길이"], ["custom", "사용자 지정(수식)"]];
  const DV_OPS = [["between", "사이"], ["notBetween", "사이 밖"], ["eq", "="], ["ne", "≠"], ["gt", ">"], ["lt", "<"], ["ge", "≥"], ["le", "≤"]];
  const dvType = (dv) => dv.type || (dv.list || dv.source ? "list" : "any");
  /** 이 칸이 든 범위 조각의 왼쪽 위(사용자 지정 수식 · 경계 수식의 상대 참조 기준) */
  function dvOrigin(dv, r, c) { const x = X(); for (const part of String(dv.range || "").split(/\s+/)) { const g = x.parseRange(part); if (g && r >= g.r1 && r <= g.r2 && c >= g.c1 && c <= g.c2) return g; } return { r1: r, c1: c }; }
  /** 수식 글을 이 칸 자리에서 계산(범위 왼쪽 위 기준 상대 참조를 옮겨서) - 계산기가 없거나 오류면 null */
  function dvEval(src, dv, r, c) {
    if (!window.NexaCalc || !NexaCalc.evalText) return null;
    const x = X(), o = dvOrigin(dv, r, c), f = N().shiftFormula("=" + String(src).replace(/^=/, ""), r - o.r1, c - o.c1);
    const v = DVC ? DVC(x.sheet().id, x.key(r, c), f) : NexaCalc.evalText(N().S.deck, x.sheet().id, x.key(r, c), f);  // dvMarks 안이면 계산기 하나를 같이 쓴다(DVC)
    return v && typeof v === "object" && !Array.isArray(v) && !(v instanceof Date) && !("v" in v) ? null : Array.isArray(v) ? v.flat(Infinity)[0] : v;
  }
  const dvNum = (v, dv, r, c) => (typeof v === "number" ? v : v == null || v === "" ? null : !isNaN(+v) ? +v : (() => { const e = dvEval(v, dv, r, c); return typeof e === "number" ? e : null; })());
  /** 칸 값이 규칙에 맞나(빈 칸은 늘 맞다 - 엑셀도 비우기는 검사하지 않는다) */
  function dvOk(sh, dv, r, c) {
    const x = X(), raw = sh.cells[x.key(r, c)], o = N().effCell(raw), v = o.v, t = dvType(dv);
    if (v == null || v === "") return true;
    if (t === "any") return true;
    if (t === "list") return new Set(dvItems(dv)).has(N().display(o));
    if (t === "custom") { const e = dvEval(dv.v1, dv, r, c); return e === true || (typeof e === "number" && e !== 0); }
    let n;
    if (t === "textLength") n = String(N().display(o)).length;
    else { if (typeof v !== "number") return false; n = v; if (t === "whole" && !Number.isInteger(v)) return false; if (t === "time" && (v < 0 || v >= 1)) return false; }
    const a = dvNum(dv.v1, dv, r, c), b = dvNum(dv.v2, dv, r, c), op = dv.op || "between", eps = 1e-9;
    if (a == null) return true;  // 경계를 계산하지 못하면 막지 않는다
    if (op === "between") return b == null || (n >= a - eps && n <= b + eps);
    if (op === "notBetween") return b == null || n < a - eps || n > b + eps;
    return { eq: Math.abs(n - a) <= eps, ne: Math.abs(n - a) > eps, gt: n > a + eps, lt: n < a - eps, ge: n >= a - eps, le: n <= a + eps }[op] !== false;
  }
  /** 규칙을 사람이 읽는 글 - 오류 알림의 기본 문구 */
  function dvRule(dv) {
    const t = dvType(dv), tn = (DV_TYPES.find((x) => x[0] === t) || [, t])[1], op = DV_OPS.find((x) => x[0] === (dv.op || "between"));
    if (t === "list") return "목록에 있는 값";
    if (t === "custom") return `수식 =${String(dv.v1 || "").replace(/^=/, "")} 이 참인 값`;
    return `${tn} ${op && (op[0] === "between" || op[0] === "notBetween") ? `${dv.v1} ~ ${dv.v2} ${op[1]}` : `${op ? op[1] : ""} ${dv.v1}`}`;
  }
  /** 칸을 넣은 뒤(sheet.js endEdit) - 규칙에 맞지 않으면 {style stop|warning|information, title, text} · 맞거나 규칙 없음 · 오류 알림 끔이면 null */
  function dvVerdict(r, c) {
    const x = X(); if (!x) return null;
    const sh = x.sheet(), dv = dvAt(sh, r, c); if (!dv || dv.noError || dvOk(sh, dv, r, c)) return null;
    const er = dv.error || {};
    return { style: er.style || "stop", title: er.title || "데이터 유효성", text: er.text || `이 칸에는 ${dvRule(dv)}만 넣을 수 있습니다` };
  }
  /** 입력 메시지 - 고른 칸 아래 작은 상자(엑셀 '설명 메시지') */
  function dvTip(dv) {
    let b = $("#dvTip"); const S = N().S, pr = dv && !dv.noPrompt && dv.prompt;
    if (!pr || !(pr.title || pr.text) || S.edit) { if (b) b.hidden = true; return; }
    if (!b) { b = document.createElement("div"); b.id = "dvTip"; Object.assign(b.style, { position: "absolute", zIndex: 9, maxWidth: "260px", padding: "6px 9px", background: "#FFFFE1", border: "1px solid #999", borderRadius: "3px", font: "12px/1.4 var(--font, sans-serif)", color: "#222", whiteSpace: "pre-wrap", pointerEvents: "none", boxShadow: "0 2px 6px rgba(0,0,0,.15)" }); $("#gridIn").appendChild(b); }
    const x = X(), R = x.rectOf({ r1: S.cur.r, c1: S.cur.c, r2: S.cur.r, c2: S.cur.c });
    b.innerHTML = (pr.title ? `<b>${x.esc(pr.title)}</b>\n` : "") + x.esc(pr.text || "");
    Object.assign(b.style, { left: R.x + Math.min(R.w, 40) + "px", top: R.y + R.h + 4 + "px" }); b.hidden = false;
  }
  /** 데이터 유효성 검사 창 - 고른 범위에 규칙 · 입력 메시지 · 오류 메시지(셀 서식 창과 같은 틀 .fmtDlg) */
  function dvDialog() {
    const x = X(), S = N().S, g = x.clampRange(S.sel), sh = x.sheet(), d0 = S.deck, rn = x.rangeName(g);
    if (S.edit) x.endEdit(true);
    const cur = dvAt(sh, S.cur.r, S.cur.c) || {}, t0 = cur.range ? dvType(cur) : "any", esc = x.esc;
    document.querySelectorAll(".fmtDlg").forEach((y) => y.remove());
    const dlg = document.createElement("div"); dlg.className = "fmtDlg";
    const opt = (list, v) => list.map(([k, l]) => `<option value="${k}"${k === v ? " selected" : ""}>${esc(l)}</option>`).join("");
    const lv = cur.list ? cur.list.join(",") : cur.source ? "=" + String(cur.source).replace(/^=/, "") : cur.v1 != null ? String(cur.v1) : "";
    dlg.innerHTML = `<b>데이터 유효성 검사 - ${esc(sh.name)}!${esc(rn)}</b>
      <div class="sec"><h4>설정</h4><div class="row">제한 대상 <select data-k="type">${opt(DV_TYPES, t0)}</select> <span data-k="opW">조건 <select data-k="op">${opt(DV_OPS, cur.op || "between")}</select></span></div>
        <div class="row"><span data-k="l1">최솟값</span> <input data-k="v1" value="${esc(lv)}" style="flex:1"><span data-k="v2W"> <span>최댓값</span> <input data-k="v2" value="${esc(cur.v2 != null ? String(cur.v2) : "")}" style="width:110px"></span></div>
        <div class="hint" data-k="hint"></div>
        <div class="row"><label><input type="checkbox" data-k="blank"${cur.blank === false ? "" : " checked"}> 빈 칸 무시</label><label data-k="dropW"><input type="checkbox" data-k="drop"${cur.noDrop ? "" : " checked"}> 칸 안 드롭다운</label></div></div>
      <div class="sec"><h4>입력 메시지</h4><div class="row"><label><input type="checkbox" data-k="pOn"${cur.noPrompt ? "" : " checked"}> 칸을 고르면 보이기</label></div>
        <div class="row">제목 <input data-k="pt" maxlength="32" value="${esc((cur.prompt || {}).title || "")}" style="flex:1"></div><div class="row">내용 <input data-k="px" maxlength="255" value="${esc((cur.prompt || {}).text || "")}" style="flex:1"></div></div>
      <div class="sec"><h4>오류 메시지</h4><div class="row"><label><input type="checkbox" data-k="eOn"${cur.noError ? "" : " checked"}> 맞지 않는 값을 넣으면 알리기</label> 스타일 <select data-k="es">${opt([["stop", "중지"], ["warning", "경고"], ["information", "정보"]], (cur.error || {}).style || "stop")}</select></div>
        <div class="row">제목 <input data-k="et" maxlength="32" value="${esc((cur.error || {}).title || "")}" style="flex:1"></div><div class="row">내용 <input data-k="ex" maxlength="255" value="${esc((cur.error || {}).text || "")}" style="flex:1"></div></div>
      <div class="acts"><button class="chip sm" data-d="clear">모두 지우기</button><span style="flex:1"></span><button class="chip sm" data-d="no">취소</button><button class="chip sm primary" data-d="ok">확인</button></div>`;
    document.body.appendChild(dlg);
    const q = (k) => dlg.querySelector(`[data-k="${k}"]`);
    const sync = () => {
      const t = q("type").value, two = q("op").value === "between" || q("op").value === "notBetween", plain = t === "list" || t === "custom" || t === "any";
      q("opW").hidden = plain; q("v2W").hidden = plain || !two; q("dropW").hidden = t !== "list"; q("v1").disabled = t === "any";
      q("l1").textContent = t === "list" ? "원본" : t === "custom" ? "수식 =" : plain ? "" : two ? "최솟값" : "값";
      q("hint").textContent = { list: "쉼표로 항목(대기,진행,완료) 또는 = 로 범위(=$D$1:$D$5 · ='코드'!A2:A20)", date: "날짜는 2026-01-31 처럼 · 엑셀 일련번호 · 참조($A$1)", time: "시간은 9:30 처럼 · 하루의 몫(0.5) · 참조",
        custom: "참 · 거짓을 내는 수식 - 범위 왼쪽 위 칸 기준(예: =ISNUMBER(A1))", textLength: "글자 수" }[t] || "";
    };
    q("type").onchange = sync; q("op").onchange = sync; sync();
    const close = () => { dlg.remove(); x.focusGrid(); };
    const bound = (s, t) => {  // 경계 입력 → 수 · 수식 글 - 날짜(yyyy-mm-dd) · 시간(h:mm)은 입력처럼 알아본다
      s = String(s || "").trim(); if (!s) return null; if (s[0] === "=") return s.slice(1);
      const n = N().parseNumberText(s); if (n && (t === "date" || t === "time" || typeof n.v === "number")) return n.v;
      return !isNaN(+s) ? +s : s;
    };
    const ok = () => {
      const t = q("type").value, op = q("op").value, dv = { range: rn };
      if (t === "list") { const s = q("v1").value.trim(); if (!s) { x.toast("목록 원본을 적으세요"); return; } if (s[0] === "=") dv.source = s.slice(1); else dv.list = s.split(",").map((y) => y.trim()).filter(Boolean); }
      else if (t === "custom") { const s = q("v1").value.trim().replace(/^=/, ""); if (!s) { x.toast("수식을 적으세요"); return; } dv.type = t; dv.v1 = s; }
      else if (t !== "any") {
        dv.type = t; if (op !== "between") dv.op = op;
        dv.v1 = bound(q("v1").value, t); if (dv.v1 == null) { x.toast("값을 적으세요"); return; }
        if (op === "between" || op === "notBetween") { dv.v2 = bound(q("v2").value, t); if (dv.v2 == null) { x.toast("최댓값을 적으세요"); return; } }
      } else dv.type = "any";
      if (!q("blank").checked) dv.blank = false;
      if (t === "list" && !q("drop").checked) dv.noDrop = true;
      const pr = { title: q("pt").value.trim(), text: q("px").value.trim() }, er = { title: q("et").value.trim(), text: q("ex").value.trim(), style: q("es").value };
      if (pr.title || pr.text) { dv.prompt = Object.fromEntries(Object.entries(pr).filter(([, v]) => v)); if (!q("pOn").checked) dv.noPrompt = true; }
      if (er.title || er.text || er.style !== "stop") dv.error = Object.fromEntries(Object.entries(er).filter(([k, v]) => v && !(k === "style" && v === "stop")));
      if (!q("eOn").checked) dv.noError = true;
      if (t === "any" && !dv.prompt) { x.toast("모든 값은 입력 메시지가 있을 때만 남깁니다"); return; }
      close(); if (N().S.deck !== d0) return;
      x.mutate(() => { sh.validations = (sh.validations || []).filter((d) => d.range !== dv.range).concat([dv]); });
      x.toast(`${dv.range} 에 데이터 유효성을 걸었습니다`);
    };
    dlg.addEventListener("click", (e) => { const b = e.target.closest("[data-d]"); if (!b) return; if (b.dataset.d === "ok") ok(); else if (b.dataset.d === "clear") { close(); dvClear(); } else close(); });
    dlg.addEventListener("keydown", (e) => { e.stopPropagation(); if (e.key === "Escape") close(); if (e.key === "Enter" && e.target.tagName !== "SELECT") { e.preventDefault(); ok(); } });
    q("type").focus();
  }
  function dvPick() {
    const x = X(), S = N().S, sh = x.sheet(), dv = dvAt(sh, S.cur.r, S.cur.c); if (!dv) return;
    const items = dvItems(dv), at = { r: S.cur.r, c: S.cur.c };
    x.openMenu($("#dvBtn"), items.length ? items.map((t) => ({ label: t, act: () => { x.mutate(() => N().setInput(x.sheet(), x.key(at.r, at.c), t)); x.focusGrid(); } })) : [{ h: "목록이 비었습니다" }]);
  }
  async function dvCreate() {
    const x = X(), S = N().S, g = x.clampRange(S.sel), sh = x.sheet(), d0 = S.deck;
    const cur = dvAt(sh, S.cur.r, S.cur.c);
    const t = await ask(`드롭다운 목록 - ${x.rangeName(g)}\n쉼표로 항목을 적거나(대기,진행,완료) = 로 범위를 적습니다(=$D$1:$D$5 · ='코드'!A2:A20)`, cur ? (cur.list ? cur.list.join(",") : "=" + String(cur.source || "").replace(/^=/, "")) : "", { title: "드롭다운 목록" });
    if (t == null || !t.trim() || !sameDoc(d0)) return;
    const dv = { range: x.rangeName(g) };
    if (t.trim().startsWith("=")) dv.source = t.trim().slice(1); else dv.list = t.split(",").map((y) => y.trim()).filter(Boolean);
    x.mutate(() => { sh.validations = (sh.validations || []).filter((d) => d.range !== dv.range).concat([dv]); });
    x.toast(`${dv.range} 에 드롭다운을 걸었습니다 - 칸을 고르면 ▼`);
  }
  function dvClear() {
    const x = X(), S = N().S, g = x.clampRange(S.sel), sh = x.sheet();
    const over = (d) => String(d.range || "").split(/\s+/).some((part) => { const h = x.parseRange(part); return h && !(h.r2 < g.r1 || h.r1 > g.r2 || h.c2 < g.c1 || h.c1 > g.c2); });
    const n = (sh.validations || []).filter(over).length; if (!n) { x.toast("고른 범위에 유효성 규칙이 없습니다"); return; }
    x.mutate(() => { sh.validations = sh.validations.filter((d) => !over(d)); if (!sh.validations.length) delete sh.validations; });
    x.toast(`유효성 규칙 ${n}개를 지웠습니다`);
  }

  // ---------------------------------------------------------------- 조건부 서식
  // 탭 conds [{range, type, value, value2, op, pct, eq, style{fill, color, b, i, u, strike, bd}, colors[2|3], bar{color, solid, neg}, icons{set, rev, only, cut}, stop}] -
  // 앞 규칙이 우선(엑셀 우선순위 1 = 맨 앞 · 내보내기도 이 차례로 priority 1, 2, …). 판정은 sheetcalc.js condEval(= sheet_calc.py cond_eval)
  const CF_TYPES = [["gt", "보다 큼"], ["ge", "이상"], ["lt", "보다 작음"], ["le", "이하"], ["eq", "같음"], ["ne", "같지 않음"], ["between", "사이(값1~값2)"], ["notBetween", "사이 밖"],
    ["text", "글 포함"], ["date", "날짜"], ["blank", "빈 칸"], ["noblank", "빈 칸 아님"], ["error", "오류"], ["noerror", "오류 아님"],
    ["top", "상위 N"], ["bottom", "하위 N"], ["above", "평균 초과"], ["below", "평균 미만"], ["dup", "중복 값"], ["unique", "고유 값"],
    ["formula", "수식(참이면 서식)"], ["scale", "색조(작은 값 → 큰 값)"], ["bar", "데이터 막대"], ["icons", "아이콘 집합"]];
  const CF_STYLES = [["빨강 채움", { fill: "#FFC7CE", color: "#9C0006" }], ["초록 채움", { fill: "#C6EFCE", color: "#006100" }], ["노랑 채움", { fill: "#FFEB9C", color: "#9C5700" }],
    ["굵은 빨강 글자", { color: "#C0392B", b: true }], ["파랑 채움", { fill: "#DDEBF7", color: "#1F4E79" }]];
  const CF_TEXT_OPS = [["contains", "포함"], ["notContains", "포함 안 함"], ["begins", "시작"], ["ends", "끝"]];
  const CF_PERIODS = [["today", "오늘"], ["yesterday", "어제"], ["tomorrow", "내일"], ["last7Days", "지난 7일"], ["thisWeek", "이번 주"], ["lastWeek", "지난주"], ["nextWeek", "다음 주"],
    ["thisMonth", "이번 달"], ["lastMonth", "지난달"], ["nextMonth", "다음 달"]];
  // 아이콘 집합 - 낮은 값 → 높은 값 차례의 [글리프, 색](유니코드 - 그림 파일 없이)
  const G3 = ["#E0453A", "#F2B800", "#2EA04E"], GR = "#7F7F7F", BLUE = "#4472C4";
  const CF_ICONS = {
    "3Arrows": [["↓", G3[0]], ["→", G3[1]], ["↑", G3[2]]], "3ArrowsGray": [["↓", GR], ["→", GR], ["↑", GR]], "3Triangles": [["▼", G3[0]], ["▬", G3[1]], ["▲", G3[2]]],
    "3TrafficLights1": [["●", G3[0]], ["●", G3[1]], ["●", G3[2]]], "3TrafficLights2": [["⬤", G3[0]], ["⬤", G3[1]], ["⬤", G3[2]]], "3Signs": [["◆", G3[0]], ["▲", G3[1]], ["●", G3[2]]],
    "3Symbols": [["✖", G3[0]], ["!", G3[1]], ["✔", G3[2]]], "3Symbols2": [["✕", G3[0]], ["!", G3[1]], ["✓", G3[2]]], "3Flags": [["⚑", G3[0]], ["⚑", G3[1]], ["⚑", G3[2]]],
    "3Stars": [["☆", "#F2B800"], ["✬", "#F2B800"], ["★", "#F2B800"]],
    "4Arrows": [["↓", G3[0]], ["↘", G3[1]], ["↗", G3[1]], ["↑", G3[2]]], "4ArrowsGray": [["↓", GR], ["↘", GR], ["↗", GR], ["↑", GR]],
    "4RedToBlack": [["●", "#000000"], ["●", "#808080"], ["●", "#F4A6A6"], ["●", G3[0]]], "4Rating": [["▁", BLUE], ["▃", BLUE], ["▅", BLUE], ["▇", BLUE]],
    "4TrafficLights": [["●", "#000000"], ["●", G3[0]], ["●", G3[1]], ["●", G3[2]]],
    "5Arrows": [["↓", G3[0]], ["↘", G3[1]], ["→", G3[1]], ["↗", G3[1]], ["↑", G3[2]]], "5ArrowsGray": [["↓", GR], ["↘", GR], ["→", GR], ["↗", GR], ["↑", GR]],
    "5Rating": [["▁", BLUE], ["▂", BLUE], ["▄", BLUE], ["▆", BLUE], ["█", BLUE]], "5Quarters": [["○", "#404040"], ["◔", "#404040"], ["◑", "#404040"], ["◕", "#404040"], ["●", "#404040"]],
    "5Boxes": [["□", BLUE], ["▖", BLUE], ["▚", BLUE], ["▙", BLUE], ["■", BLUE]],
  };
  const CF_SETS = [["3Arrows", "3방향 화살표"], ["3ArrowsGray", "3방향 화살표(회색)"], ["3Triangles", "3 삼각형"], ["3TrafficLights1", "3 신호등"], ["3Signs", "3 표지"], ["3Symbols", "3 기호"],
    ["3Flags", "3 깃발"], ["3Stars", "3 별"], ["4Arrows", "4방향 화살표"], ["4RedToBlack", "빨강 → 검정"], ["4Rating", "4 등급"], ["4TrafficLights", "4 신호등"],
    ["5Arrows", "5방향 화살표"], ["5Rating", "5 등급"], ["5Quarters", "5 사분원"], ["5Boxes", "5 상자"]];
  /** 아이콘 [글리프, 색] - 화면(sheet.js)이 칸 왼쪽에 그린다 */
  const cfIcon = (ic) => { const s = CF_ICONS[ic && ic.set] || CF_ICONS["3Arrows"]; return s[Math.max(0, Math.min(s.length - 1, (ic && ic.i) || 0))]; };
  /** 탭의 조건부 서식 → Map(행*4096+열 → 덧씌울 서식 · cfBar · cfIcon · cfBd). 앞 규칙이 이긴다(엑셀 우선순위) */
  function condMap(sh) {
    if (!sh.conds || !sh.conds.length || !window.NexaCalc || !NexaCalc.condEval) return null;
    const x = X(), all = x.clampRange({ r1: 0, c1: 0, r2: 1048575, c2: 16383 });
    return NexaCalc.condEval(sh, sh.conds, { rows: all.r2 + 1, cols: all.c2 + 1, doc: N().S.deck, text: (r, c) => String(N().display(N().effCell(sh.cells[x.key(r, c)]))) });
  }
  const cfName = (t) => (CF_TYPES.find((y) => y[0] === t) || [, t])[1];
  /** 규칙을 사람이 읽는 글(규칙 관리 창) */
  function cfDesc(cd) {
    const t = cd.type, v = cd.value == null ? "" : String(cd.value);
    if (t === "between" || t === "notBetween") return `${cfName(t)} ${v} ~ ${cd.value2 == null ? "" : cd.value2}`;
    if (["gt", "ge", "lt", "le", "eq", "ne"].includes(t)) return `값 ${{ gt: ">", ge: "≥", lt: "<", le: "≤", eq: "=", ne: "≠" }[t]} ${v}`;
    if (t === "text") return `글 ${(CF_TEXT_OPS.find((y) => y[0] === (cd.op || "contains")) || [, ""])[1]} "${v}"`;
    if (t === "date") return `날짜 - ${(CF_PERIODS.find((y) => y[0] === v) || [, v])[1]}`;
    if (t === "top" || t === "bottom") return `${t === "top" ? "상위" : "하위"} ${v || 10}${cd.pct ? "%" : ""}`;
    if (t === "above" || t === "below") return `평균 ${t === "above" ? "초과" : "미만"}${cd.eq ? "(같음 포함)" : ""}`;
    if (t === "formula") return `수식 =${v.replace(/^=/, "")}`;
    if (t === "scale") return `${(cd.colors || []).length >= 3 ? 3 : 2}색 색조`;
    if (t === "icons") return `아이콘 - ${(CF_SETS.find((y) => y[0] === (cd.icons || {}).set) || [, "3방향 화살표"])[1]}`;
    return cfName(t);
  }
  /** 서식 견본(규칙 관리 · 미리 보기) */
  function cfSample(cd) {
    const esc = X().esc;
    if (cd.type === "scale") { const cs = cd.colors || ["#FFFFFF", "#63BE7B"]; return `<span class="cfSw" style="background:linear-gradient(90deg,${cs.map(esc).join(",")})"></span>`; }
    if (cd.type === "bar") { const b = cd.bar || {}, c = esc(b.color || "#638EC6"); return `<span class="cfSw" style="background:${b.solid ? c : `linear-gradient(90deg,${c},#fff)`}"></span>`; }
    if (cd.type === "icons") { const s = CF_ICONS[(cd.icons || {}).set] || CF_ICONS["3Arrows"]; return `<span class="cfSw">${s.map(([g, c]) => `<i style="color:${c};font-style:normal">${g}</i>`).join("")}</span>`; }
    const st = cd.style || {}, css = [st.fill ? `background:${st.fill}` : "", st.color ? `color:${st.color}` : "", st.b ? "font-weight:700" : "", st.i ? "font-style:italic" : "",
      st.u || st.strike ? `text-decoration:${[st.u ? "underline" : "", st.strike ? "line-through" : ""].filter(Boolean).join(" ")}` : "", st.bd ? `box-shadow:inset 0 0 0 1px ${st.bd}` : ""].filter(Boolean).map(esc).join(";");
    return `<span class="cfSw" style="${css}">가A1</span>`;
  }
  /** 새 규칙 · 규칙 고치기 창 - idx 가 있으면 그 규칙을 고친다(없으면 고른 범위에 새 규칙 - 맨 앞 = 우선순위 1, 엑셀과 같다) */
  function condDialog(idx, back) {
    const x = X(), S = N().S, sh = x.sheet(), d0 = S.deck, esc = x.esc;
    if (S.edit) x.endEdit(true);
    const old = idx != null && sh.conds ? sh.conds[idx] : null, cd0 = old || { range: x.rangeName(x.clampRange(S.sel)), type: "gt", style: { ...CF_STYLES[0][1] } };
    document.querySelectorAll(".cfDlg").forEach((y) => y.remove());
    const dlg = document.createElement("div"); dlg.className = "fmtDlg cfDlg";
    const opt = (list, v) => list.map(([k, l]) => `<option value="${k}"${k === v ? " selected" : ""}>${esc(l)}</option>`).join("");
    const st0 = cd0.style || {}, pre = old ? CF_STYLES.findIndex(([, s]) => JSON.stringify(s) === JSON.stringify(st0)) : 0;
    const col = { fill: st0.fill || "", color: st0.color || "", bd: st0.bd || "", s0: (cd0.colors || [])[0] || "#F8696B", s1: (cd0.colors || [])[2] ? cd0.colors[1] : "#FFEB84",
      s2: (cd0.colors || [])[(cd0.colors || []).length - 1] || "#63BE7B", bar: (cd0.bar || {}).color || "#638EC6" };
    if (cd0.type === "scale" && (cd0.colors || []).length === 2) col.s0 = cd0.colors[0];
    const cb = (k, l) => `<label><input type="checkbox" data-k="${k}"${st0[k] ? " checked" : ""}> ${l}</label>`, sw = (k, l) => `${l} <button class="chip sm cfC" data-c="${k}" title="${esc(l)}"><i></i></button>`;
    const isPeriod = cd0.type === "date", v1 = isPeriod ? "" : cd0.value == null ? "" : String(cd0.value);
    dlg.innerHTML = `<b>${old ? "조건부 서식 규칙 고치기" : "새 조건부 서식 규칙"} - ${esc(sh.name)}</b>
      <div class="row">적용 범위 <input data-k="range" value="${esc(cd0.range || "")}" style="flex:1" title="여러 범위는 띄어 쓴다(A1:A9 C1:C9)"></div>
      <div class="row">조건 <select data-k="type">${opt(CF_TYPES, cd0.type)}</select>
        <select data-k="op">${opt(CF_TEXT_OPS, cd0.op || "contains")}</select><select data-k="period">${opt(CF_PERIODS, isPeriod ? String(cd0.value) : "today")}</select></div>
      <div class="row" data-w="v"><span data-k="l1">값</span> <input data-k="v1" value="${esc(v1)}" placeholder="예: 1000 · 완료" style="flex:1"><span data-w="v2">~ <input data-k="v2" value="${esc(cd0.value2 == null ? "" : String(cd0.value2))}" style="width:110px"></span>
        <label data-w="pct"><input type="checkbox" data-k="pct"${cd0.pct ? " checked" : ""}> %</label><label data-w="eq"><input type="checkbox" data-k="eq"${cd0.eq ? " checked" : ""}> 평균과 같음 포함</label></div>
      <div class="hint" data-k="hint"></div>
      <div class="sec" data-w="fmt"><h4>서식</h4><div class="row">미리 정한 서식 <select data-k="st"><option value="">직접 고르기</option>${CF_STYLES.map(([l], i) => `<option value="${i}"${i === pre ? " selected" : ""}>${esc(l)}</option>`).join("")}</select></div>
        <div class="row">${sw("fill", "채움")} ${sw("color", "글자색")} ${sw("bd", "테두리")}</div>
        <div class="row">${cb("b", "굵게")}${cb("i", "기울임")}${cb("u", "밑줄")}${cb("strike", "취소선")}</div></div>
      <div class="sec" data-w="scale"><h4>색조</h4><div class="row"><select data-k="sn"><option value="2">2색</option><option value="3"${(cd0.colors || []).length >= 3 ? " selected" : ""}>3색</option></select>
        ${sw("s0", "최소")} <span data-w="s1">${sw("s1", "중간(50%)")}</span> ${sw("s2", "최대")}</div></div>
      <div class="sec" data-w="bar"><h4>데이터 막대</h4><div class="row">${sw("bar", "막대 색")} <label><input type="checkbox" data-k="solid"${(cd0.bar || {}).solid ? " checked" : ""}> 단색 채우기(끄면 그라데이션)</label></div>
        <div class="hint">최소 · 최대 = 자동(0 과 값 범위) · 음수는 빨강으로 0 축 왼쪽</div></div>
      <div class="sec" data-w="icons"><h4>아이콘 집합</h4><div class="row"><select data-k="set">${opt(CF_SETS, (cd0.icons || {}).set || "3Arrows")}</select> <span data-k="iconPv"></span></div>
        <div class="row"><label><input type="checkbox" data-k="rev"${(cd0.icons || {}).rev ? " checked" : ""}> 아이콘 순서 거꾸로</label><label><input type="checkbox" data-k="only"${(cd0.icons || {}).only ? " checked" : ""}> 아이콘만 표시</label></div>
        <div class="hint" data-k="cutHint"></div></div>
      <div class="row" data-w="stopW"><label><input type="checkbox" data-k="stop"${cd0.stop ? " checked" : ""}> True 일 경우 중지(아래 규칙은 이 칸에 적용하지 않음)</label></div>
      <div class="row">미리 보기 <span data-k="pv"></span></div>
      <div class="acts">${back ? '<button class="chip sm" data-fa="back">‹ 규칙 관리</button>' : ""}<span style="flex:1"></span><button class="chip sm" data-fa="no">취소</button><button class="chip sm primary" data-fa="ok">확인</button></div>`;
    document.body.appendChild(dlg);
    const q = (k) => dlg.querySelector(`[data-k="${k}"]`), W = (k) => dlg.querySelector(`[data-w="${k}"]`);
    const paint = () => { for (const b of dlg.querySelectorAll("[data-c]")) { const v = col[b.dataset.c]; b.firstElementChild.style.cssText = `display:inline-block;width:16px;height:12px;vertical-align:middle;border:1px solid var(--line);background:${v || "repeating-linear-gradient(45deg,#fff 0 3px,#ddd 3px 6px)"}`; } };
    const styleNow = () => {
      if (q("st").value !== "") return { ...CF_STYLES[+q("st").value][1] };
      const s = {}; for (const k of ["fill", "color", "bd"]) if (col[k]) s[k] = col[k].toUpperCase();
      for (const k of ["b", "i", "u", "strike"]) if (q(k).checked) s[k] = true;
      return s;
    };
    const build = () => {
      const t = q("type").value, cd = { range: q("range").value.trim().replace(/\s+/g, " ").toUpperCase(), type: t };
      const num = (v) => (v !== "" && !isNaN(+v) ? +v : v);
      if (["gt", "ge", "lt", "le", "eq", "ne", "between", "notBetween", "text", "top", "bottom", "formula"].includes(t)) cd.value = t === "formula" ? q("v1").value.trim().replace(/^=/, "") : t === "text" ? q("v1").value.trim() : num(q("v1").value.trim());
      if (t === "between" || t === "notBetween") cd.value2 = num(q("v2").value.trim());
      if (t === "text" && q("op").value !== "contains") cd.op = q("op").value;
      if (t === "date") cd.value = q("period").value;
      if ((t === "top" || t === "bottom") && q("pct").checked) cd.pct = true;
      if ((t === "above" || t === "below") && q("eq").checked) cd.eq = true;
      if (t === "scale") cd.colors = q("sn").value === "3" ? [col.s0, col.s1, col.s2].map((c) => c.toUpperCase()) : [col.s0, col.s2].map((c) => c.toUpperCase());
      else if (t === "bar") cd.bar = { color: col.bar.toUpperCase(), ...(q("solid").checked ? { solid: true } : {}) };
      else if (t === "icons") cd.icons = { set: q("set").value, ...(q("rev").checked ? { rev: true } : {}), ...(q("only").checked ? { only: true } : {}) };
      else { cd.style = styleNow(); if (q("stop").checked) cd.stop = true; }
      return cd;
    };
    const sync = () => {
      const t = q("type").value, cmp = ["gt", "ge", "lt", "le", "eq", "ne", "between", "notBetween"].includes(t), rich = ["scale", "bar", "icons"].includes(t);
      W("v").hidden = !(cmp || ["text", "top", "bottom", "formula", "above", "below"].includes(t)); q("v1").hidden = q("l1").hidden = t === "above" || t === "below";
      W("v2").hidden = t !== "between" && t !== "notBetween"; W("pct").hidden = t !== "top" && t !== "bottom"; W("eq").hidden = t !== "above" && t !== "below";
      q("op").hidden = t !== "text"; q("period").hidden = t !== "date";
      q("l1").textContent = t === "formula" ? "수식 =" : t === "top" || t === "bottom" ? "개수" : t === "between" || t === "notBetween" ? "값1" : "값";
      q("hint").textContent = t === "formula" ? "참 · 거짓을 내는 수식 - 적용 범위 왼쪽 위 칸 기준(예: =$B2>100 · =MOD(ROW(),2)=0) - 칸마다 상대 참조를 옮겨 계산" : "";
      W("fmt").hidden = rich; W("stopW").hidden = rich; W("scale").hidden = t !== "scale"; W("bar").hidden = t !== "bar"; W("icons").hidden = t !== "icons";
      W("s1").hidden = q("sn").value !== "3";
      const set = CF_ICONS[q("set").value] || CF_ICONS["3Arrows"], cut = { 3: "33 · 67", 4: "25 · 50 · 75", 5: "20 · 40 · 60 · 80" }[set.length];
      q("iconPv").innerHTML = (q("rev").checked ? [...set].reverse() : set).map(([g, c]) => `<i style="color:${c};font-style:normal;font-size:15px">${g}</i>`).join(" ");
      q("cutHint").textContent = `백분율 기준 - 낮은 값부터 ${cut}% 에서 다음 아이콘`;
      q("pv").innerHTML = cfSample(build());
      paint();
    };
    const toPreset = () => { const s = q("st").value === "" ? null : CF_STYLES[+q("st").value][1]; if (!s) return; col.fill = s.fill || ""; col.color = s.color || ""; col.bd = s.bd || ""; for (const k of ["b", "i", "u", "strike"]) q(k).checked = !!s[k]; };
    toPreset();
    dlg.addEventListener("change", (e) => { if (e.target === q("st")) toPreset(); else if (["b", "i", "u", "strike"].includes(e.target.dataset.k)) q("st").value = ""; sync(); });
    dlg.addEventListener("input", (e) => { if (e.target.tagName === "INPUT" && e.target.type !== "checkbox") sync(); });
    const close = () => { if (window.NexaColor) NexaColor.close(); dlg.remove(); x.focusGrid(); };
    const ok = () => {
      const cd = build(), parts = cd.range.split(" ").filter(Boolean);
      if (!parts.length || !parts.every((p) => x.parseRange(p))) { x.toast("적용 범위를 A1:B9 꼴로 적으세요"); return; }
      if ((["gt", "ge", "lt", "le", "eq", "ne", "between", "notBetween", "text", "formula"].includes(cd.type)) && (cd.value === "" || cd.value == null)) { x.toast("값을 적으세요"); return; }
      if ((cd.type === "between" || cd.type === "notBetween") && (cd.value2 === "" || cd.value2 == null)) { x.toast("값2를 적으세요"); return; }
      if (cd.type === "formula" && window.NexaCalc) { try { NexaCalc.parse(String(cd.value).replace(/^=/, "")); } catch (e) { x.toast("수식을 읽을 수 없습니다"); return; } }
      close(); if (N().S.deck !== d0) return;
      x.mutate(() => { const list = (sh.conds || []).slice(); if (old && list.indexOf(old) >= 0) list[list.indexOf(old)] = cd; else list.unshift(cd); sh.conds = list; });
      x.toast(old ? "조건부 서식 규칙을 고쳤습니다" : `${cd.range} 에 조건부 서식을 걸었습니다`);
      if (back) condManage();
    };
    dlg.addEventListener("click", (e) => {
      const c = e.target.closest("[data-c]");
      if (c && window.NexaColor) { const k = c.dataset.c; NexaColor.open(c, { value: col[k] ? col[k].toLowerCase() : "", z: 120, allowNone: ["fill", "color", "bd"].includes(k), noneLabel: "없음", onPick: (v) => { col[k] = v ? String(v).slice(0, 7).toUpperCase() : ""; if (["fill", "color", "bd"].includes(k)) q("st").value = ""; sync(); } }); return; }
      const fa = e.target.closest("[data-fa]"); if (!fa) return;
      if (fa.dataset.fa === "ok") ok(); else { close(); if (fa.dataset.fa === "back") condManage(); }
    });
    dlg.addEventListener("keydown", (e) => { e.stopPropagation(); if (e.key === "Escape") close(); if (e.key === "Enter" && e.target.tagName !== "SELECT") { e.preventDefault(); ok(); } });
    sync(); q("type").focus();
  }
  /** 조건부 서식 규칙 관리 - 위가 우선(엑셀 우선순위) · ▲▼ 로 차례 · 중지 · 고치기 · 지우기. 바꿀 때마다 실행 취소 한 단계 */
  function condManage() {
    const x = X(), S = N().S, sh = x.sheet(), esc = x.esc;
    if (S.edit) x.endEdit(true);
    document.querySelectorAll(".cfDlg").forEach((y) => y.remove());
    const g = x.clampRange(S.sel), dlg = document.createElement("div"); dlg.className = "fmtDlg cfDlg cfMgr";
    let scope = sh.conds && sh.conds.some((d) => over(d, g)) ? "sel" : "all";
    function over(d, h) { return String(d.range || "").split(/\s+/).some((part) => { const p = x.parseRange(part); return p && !(p.r2 < h.r1 || p.r1 > h.r2 || p.c2 < h.c1 || p.c1 > h.c2); }); }
    const draw = () => {
      const list = (sh.conds || []).map((d, i) => [d, i]).filter(([d]) => scope === "all" || over(d, g));
      dlg.innerHTML = `<b>조건부 서식 규칙 관리 - ${esc(sh.name)}</b>
        <div class="row">보기 <select data-k="scope"><option value="sel"${scope === "sel" ? " selected" : ""}>고른 범위(${esc(x.rangeName(g))})</option><option value="all"${scope === "all" ? " selected" : ""}>이 탭 전체</option></select></div>
        <div class="sec cfList">${list.length ? list.map(([d, i], n) => `<div class="row cfRow" data-i="${i}"><span class="cfN">${i + 1}</span>${cfSample(d)}<span class="cfD" title="${esc(cfDesc(d))}">${esc(cfDesc(d))}</span><code>${esc(d.range || "")}</code>
          ${["scale", "bar", "icons"].includes(d.type) ? "<span></span>" : `<label title="True 일 경우 중지"><input type="checkbox" data-a="stop"${d.stop ? " checked" : ""}> 중지</label>`}
          <button class="chip sm" data-a="up"${n ? "" : " disabled"} title="위로(우선순위 올림)">▲</button><button class="chip sm" data-a="down"${n < list.length - 1 ? "" : " disabled"} title="아래로">▼</button>
          <button class="chip sm" data-a="edit">고치기</button><button class="chip sm" data-a="del">지우기</button></div>`).join("") : '<div class="hint">규칙이 없습니다</div>'}</div>
        <div class="hint">위에 있는 규칙이 먼저입니다(엑셀 우선순위) - 같은 서식 속성은 위 규칙이 이기고, 겹치지 않는 속성은 합쳐집니다</div>
        <div class="acts"><button class="chip sm primary" data-a="new">새 규칙…</button><span style="flex:1"></span><button class="chip sm" data-a="close">닫기</button></div>`;
      dlg._list = list;
    };
    draw(); document.body.appendChild(dlg);
    const close = () => { dlg.remove(); x.focusGrid(); };
    dlg.addEventListener("change", (e) => {
      if (e.target.dataset.k === "scope") { scope = e.target.value; draw(); return; }
      const row = e.target.closest(".cfRow"); if (!row || e.target.dataset.a !== "stop") return;
      const i = +row.dataset.i, on = e.target.checked;
      x.mutate(() => { const d = { ...sh.conds[i] }; if (on) d.stop = true; else delete d.stop; sh.conds = sh.conds.map((y, j) => (j === i ? d : y)); });
      draw();
    });
    dlg.addEventListener("click", (e) => {
      const b = e.target.closest("[data-a]"); if (!b || b.dataset.a === "stop") return;
      const a = b.dataset.a, row = b.closest(".cfRow"), i = row ? +row.dataset.i : -1;
      if (a === "close") { close(); return; }
      if (a === "new") { dlg.remove(); condDialog(null, true); return; }
      if (a === "edit") { dlg.remove(); condDialog(i, true); return; }
      if (a === "del") { x.mutate(() => { sh.conds = sh.conds.filter((_, j) => j !== i); if (!sh.conds.length) delete sh.conds; }); draw(); return; }
      if (a === "up" || a === "down") {  // 보이는 목록의 이웃과 자리를 바꾼다
        const L = dlg._list, n = L.findIndex(([, j]) => j === i), m = a === "up" ? n - 1 : n + 1; if (m < 0 || m >= L.length) return;
        const j = L[m][1];
        x.mutate(() => { const list = sh.conds.slice(); [list[i], list[j]] = [list[j], list[i]]; sh.conds = list; });
        draw();
      }
    });
    dlg.addEventListener("keydown", (e) => { e.stopPropagation(); if (e.key === "Escape") close(); });
  }
  function condClear() {
    const x = X(), S = N().S, g = x.clampRange(S.sel), sh = x.sheet();
    const over = (d) => String(d.range || "").split(/\s+/).some((part) => { const h = x.parseRange(part); return h && !(h.r2 < g.r1 || h.r1 > g.r2 || h.c2 < g.c1 || h.c1 > g.c2); });
    const n = (sh.conds || []).filter(over).length; if (!n) { x.toast("고른 범위에 조건부 서식이 없습니다"); return; }
    x.mutate(() => { sh.conds = sh.conds.filter((d) => !over(d)); if (!sh.conds.length) delete sh.conds; });
    x.toast(`조건부 서식 ${n}개를 지웠습니다`);
  }
  // ---------------------------------------------------------------- 함수 자동 완성·인수 안내
  const FN_HELP = {
    SUM: ["수1, [수2], …", "합계"], AVERAGE: ["수1, [수2], …", "평균"], MIN: ["수1, …", "최솟값"], MAX: ["수1, …", "최댓값"], COUNT: ["값1, …", "숫자 칸 수"],
    COUNTA: ["값1, …", "비어 있지 않은 칸 수"], COUNTBLANK: ["범위", "빈 칸 수"], MEDIAN: ["수1, …", "가운데 값"], PRODUCT: ["수1, …", "곱"],
    SUMIF: ["범위, 조건, [합 범위]", "조건에 맞는 합계"], SUMIFS: ["합 범위, 조건 범위1, 조건1, …", "여러 조건 합계"], COUNTIF: ["범위, 조건", "조건에 맞는 칸 수"],
    COUNTIFS: ["조건 범위1, 조건1, …", "여러 조건 칸 수"], AVERAGEIF: ["범위, 조건, [평균 범위]", "조건에 맞는 평균"], AVERAGEIFS: ["평균 범위, 조건 범위1, 조건1, …", "여러 조건 평균"],
    SUMPRODUCT: ["배열1, [배열2], …", "곱의 합"], ROUND: ["수, 자릿수", "반올림"], ROUNDUP: ["수, 자릿수", "올림"], ROUNDDOWN: ["수, 자릿수", "내림"], INT: ["수", "정수(내림)"],
    MOD: ["수, 나눌 수", "나머지"], ABS: ["수", "절댓값"], IF: ["조건, 참일 때, [거짓일 때]", "조건에 따라 값"], IFS: ["조건1, 값1, …", "처음 맞는 조건의 값"],
    IFERROR: ["값, 오류일 때", "오류면 대신할 값"], IFNA: ["값, #N/A 일 때", "#N/A 면 대신할 값"], SWITCH: ["식, 값1, 결과1, …, [기본]", "값에 맞는 결과"],
    CHOOSE: ["번호, 값1, 값2, …", "번호째 값"], AND: ["조건1, …", "모두 참"], OR: ["조건1, …", "하나라도 참"], NOT: ["조건", "반대"],
    VLOOKUP: ["찾을 값, 표, 열 번호, [근사=TRUE]", "세로로 찾기"], HLOOKUP: ["찾을 값, 표, 행 번호, [근사]", "가로로 찾기"], MATCH: ["찾을 값, 범위, [방식 1·0·-1]", "위치"],
    INDEX: ["범위, 행, [열]", "그 자리의 값(0 = 줄 전체)"], XLOOKUP: ["찾을 값, 찾을 범위, 돌려줄 범위, [없을 때], [0·-1·1·2], [1·-1·2·-2]", "찾기(새)"],
    LOOKUP: ["찾을 값, 찾을 줄, [결과 줄]", "근사 찾기(오름차순)"], ADDRESS: ["행, 열, [1~4], [A1 꼴], [탭]", "주소 글"], RAND: ["", "0~1 난수(F9 마다)"],
    RANDBETWEEN: ["아래, 위", "정수 난수(F9 마다)"], CONCAT: ["글1, …", "이어 붙이기"],
    CONCATENATE: ["글1, …", "이어 붙이기"], TEXTJOIN: ["구분자, 빈칸 무시, 글1, …", "구분자로 잇기"], LEFT: ["글, [글자 수]", "왼쪽"], RIGHT: ["글, [글자 수]", "오른쪽"],
    MID: ["글, 시작, 글자 수", "가운데"], LEN: ["글", "글자 수"], TRIM: ["글", "공백 정리"], UPPER: ["글", "대문자"], LOWER: ["글", "소문자"],
    SUBSTITUTE: ["글, 옛 글, 새 글, [몇 번째]", "바꾸기"], FIND: ["찾을 글, 글, [시작]", "위치(대소문자 구분)"], SEARCH: ["찾을 글, 글, [시작]", "위치(* ? 가능)"],
    VALUE: ["글", "숫자로"], TEXT: ["값, 형식", "형식 글로(#,##0 · yyyy-mm-dd)"], TODAY: ["", "오늘"], NOW: ["", "지금"], DATE: ["년, 월, 일", "날짜"],
    YEAR: ["날짜", "년"], MONTH: ["날짜", "월"], DAY: ["날짜", "일"], WEEKDAY: ["날짜, [1·2·3·11~17]", "요일 번호(일=1)"], EDATE: ["날짜, 개월", "몇 달 뒤"],
    EOMONTH: ["날짜, 개월", "그 달 마지막 날"], ROW: ["[참조]", "행 번호"], COLUMN: ["[참조]", "열 번호"], ROWS: ["범위", "행 수"], COLUMNS: ["범위", "열 수"],
    INDIRECT: ["주소 글", "글로 적은 참조"], OFFSET: ["기준, 행, 열, [높이], [너비]", "옮긴 범위"], SUBTOTAL: ["함수 번호, 범위", "부분합(9=합계)"],
    HYPERLINK: ["주소, [보일 글]", "링크(보이는 글)"], ISBLANK: ["값", "빈 칸?"], ISNUMBER: ["값", "숫자?"], ISTEXT: ["값", "글?"], ISERROR: ["값", "오류?"], ISNA: ["값", "#N/A?"],
    FILTER: ["범위, 조건 배열, [없을 때]", "조건에 맞는 행만(넘침)"], SORT: ["범위, [기준 열], [1·-1], [열 방향]", "정렬(넘침)"], SORTBY: ["범위, 기준 범위1, [1·-1], …", "다른 범위로 정렬(넘침)"],
    UNIQUE: ["범위, [열 방향], [한 번만]", "중복 빼기(넘침)"], SEQUENCE: ["행 수, [열 수], [시작], [간격]", "일련번호(넘침)"], TRANSPOSE: ["범위", "행·열 바꾸기(넘침)"],
    LET: ["이름1, 값1, …, 계산", "이름을 붙여 계산"], XMATCH: ["찾을 값, 범위, [0·-1·1·2], [1·-1·2·-2]", "위치(새 - 정렬 안 해도 근사)"], DATEDIF: ["시작, 끝, \"Y·M·D·YM·MD·YD\"", "두 날짜 사이"],
    NETWORKDAYS: ["시작, 끝, [휴일]", "평일 수"], WORKDAY: ["시작, 평일 수, [휴일]", "평일로 며칠 뒤"],
    GROUPBY: ["행 필드, 값, SUM·AVERAGE·COUNT…|LAMBDA, [머리글 0·1·2·3], [합계 1·0·-1 · 2↑ 소계], [정렬 ±n|{±n,±m}], [거르기]", "묶어서 요약(넘침)"],
    LAMBDA: ["매개변수1, …, 계산", "함수 만들기 - MAP 등에 넘기거나 LET·이름 정의에 담아 f(값)"], MAP: ["범위1, …, LAMBDA(값1, …)", "칸마다(넘침)"],
    BYROW: ["범위, LAMBDA(행)", "행마다 한 값(넘침)"], BYCOL: ["범위, LAMBDA(열)", "열마다 한 값(넘침)"], REDUCE: ["[처음 값], 범위, LAMBDA(누적, 값)", "누적해서 한 값"],
    SCAN: ["[처음 값], 범위, LAMBDA(누적, 값)", "누적 과정(넘침)"], MAKEARRAY: ["행 수, 열 수, LAMBDA(행, 열)", "배열 만들기(넘침)"],
    PIVOTBY: ["행 필드, 열 필드, 값, SUM·AVERAGE·COUNT…|LAMBDA, [머리글 0·1·2·3], [행 합계 · 2↑ 소계], [행 정렬 ±n], [열 합계], [열 정렬 ±n], [거르기]", "피벗 요약(넘침)"],
    TAKE: ["범위, 행 수, [열 수]", "앞(음수면 뒤)에서 가져오기(넘침)"], DROP: ["범위, 행 수, [열 수]", "앞(음수면 뒤)에서 빼기(넘침)"], CHOOSECOLS: ["범위, 열 번호1, …", "열 고르기(넘침)"],
    CHOOSEROWS: ["범위, 행 번호1, …", "행 고르기(넘침)"], HSTACK: ["범위1, 범위2, …", "옆으로 잇기(넘침)"], VSTACK: ["범위1, 범위2, …", "아래로 잇기(넘침)"],
    TOCOL: ["범위, [무시 0·1·2·3], [열 방향]", "한 열로(넘침)"], TOROW: ["범위, [무시], [열 방향]", "한 행으로(넘침)"], TEXTSPLIT: ["글, 열 구분자, [행 구분자], [빈 값 무시]", "글 나누기(넘침)"],
    TRUNC: ["수, [자릿수]", "버림(0 쪽)"], CEILING: ["수, 배수", "배수로 올림"], FLOOR: ["수, 배수", "배수로 내림"], "CEILING.MATH": ["수, [배수], [음수 방식]", "배수로 올림(새)"],
    "FLOOR.MATH": ["수, [배수], [음수 방식]", "배수로 내림(새)"], MROUND: ["수, 배수", "가장 가까운 배수"], SQRT: ["수", "제곱근"], POWER: ["수, 지수", "거듭제곱"],
    LARGE: ["범위, k", "k번째로 큰 값"], SMALL: ["범위, k", "k번째로 작은 값"], "RANK.EQ": ["수, 범위, [0 내림·1 오름]", "순위"], RANK: ["수, 범위, [0 내림·1 오름]", "순위"],
    MAXIFS: ["최대 범위, 조건 범위1, 조건1, …", "조건에 맞는 최댓값"], MINIFS: ["최소 범위, 조건 범위1, 조건1, …", "조건에 맞는 최솟값"],
    "STDEV.S": ["수1, …", "표본 표준 편차"], STDEV: ["수1, …", "표본 표준 편차"], REPT: ["글, 번 수", "되풀이"], PROPER: ["글", "낱말 첫 글자 대문자"],
    REPLACE: ["글, 시작, 글자 수, 새 글", "자리로 바꾸기"], EXACT: ["글1, 글2", "똑같은가(대소문자 구분)"],
    TEXTBEFORE: ["글, 구분자, [몇 번째], [대소문자 무시 1], [끝도 구분자 1], [없을 때]", "구분자 앞"], TEXTAFTER: ["글, 구분자, [몇 번째], [대소문자 무시 1], [끝도 구분자 1], [없을 때]", "구분자 뒤"],
    TIME: ["시, 분, 초", "시각"], HOUR: ["시각", "시"], MINUTE: ["시각", "분"], SECOND: ["시각", "초"], DAYS: ["끝 날짜, 시작 날짜", "두 날짜 사이 날 수"],
    WEEKNUM: ["날짜, [1 일·2 월·11~17·21 ISO]", "몇째 주"], ISERR: ["값", "#N/A 아닌 오류?"], ISLOGICAL: ["값", "논리값?"], NA: ["", "#N/A"], N: ["값", "숫자로(글 0)"],
    XOR: ["조건1, …", "참이 홀수 개"], DATEVALUE: ["날짜 글", "날짜 일련값(2026-12-20 · 2026년 12월 20일)"], TIMEVALUE: ["시각 글", "시각 소수(6:45 PM · 12:45:30)"],
    SIGN: ["수", "부호(1 · 0 · -1)"], EXP: ["수", "e 의 거듭제곱"], LN: ["수", "자연로그"], LOG: ["수, [밑 10]", "로그"], LOG10: ["수", "상용로그"], PI: ["", "원주율"],
    QUOTIENT: ["나뉠 수, 나눌 수", "몫(정수)"], GCD: ["수1, …", "최대공약수"], LCM: ["수1, …", "최소공배수"], FACT: ["수", "계승(n!)"], COMBIN: ["n, k", "조합 수"],
    PERMUT: ["n, k", "순열 수"], SUMSQ: ["수1, …", "제곱의 합"], RADIANS: ["도", "라디안으로"], DEGREES: ["라디안", "도로"], SIN: ["라디안", "사인"], COS: ["라디안", "코사인"],
    TAN: ["라디안", "탄젠트"], ASIN: ["-1~1", "아크사인"], ACOS: ["-1~1", "아크코사인"], ATAN: ["수", "아크탄젠트"], ATAN2: ["x, y", "x·y 의 각"], ODD: ["수", "홀수로 올림"],
    EVEN: ["수", "짝수로 올림"], ISODD: ["수", "홀수?"], ISEVEN: ["수", "짝수?"],
    PERCENTILE: ["범위, k(0~1)", "백분위수"], "PERCENTILE.INC": ["범위, k(0~1)", "백분위수"], "PERCENTILE.EXC": ["범위, k(0~1 사이)", "백분위수(양끝 제외)"],
    QUARTILE: ["범위, 0~4", "사분위수"], "QUARTILE.INC": ["범위, 0~4", "사분위수"], "QUARTILE.EXC": ["범위, 1~3", "사분위수(양끝 제외)"],
    "VAR.S": ["수1, …", "표본 분산"], VAR: ["수1, …", "표본 분산"], "VAR.P": ["수1, …", "모분산"], VARP: ["수1, …", "모분산"], "STDEV.P": ["수1, …", "모표준 편차"], STDEVP: ["수1, …", "모표준 편차"],
    MODE: ["수1, …", "최빈값"], "MODE.SNGL": ["수1, …", "최빈값"], AVERAGEA: ["값1, …", "평균(글 0 · TRUE 1)"], MAXA: ["값1, …", "최댓값(글 0 · TRUE 1)"], MINA: ["값1, …", "최솟값(글 0 · TRUE 1)"],
    GEOMEAN: ["수1, …", "기하 평균"], HARMEAN: ["수1, …", "조화 평균"], CORREL: ["범위1, 범위2", "상관 계수"], SLOPE: ["y 범위, x 범위", "회귀 기울기"], INTERCEPT: ["y 범위, x 범위", "회귀 절편"],
    RSQ: ["y 범위, x 범위", "결정 계수"], FORECAST: ["x, y 범위, x 범위", "선형 예측"], "FORECAST.LINEAR": ["x, y 범위, x 범위", "선형 예측"], "RANK.AVG": ["수, 범위, [0 내림·1 오름]", "순위(같으면 평균)"],
    PERCENTRANK: ["범위, 값, [자릿수 3]", "백분율 순위"], "PERCENTRANK.INC": ["범위, 값, [자릿수 3]", "백분율 순위"], AVEDEV: ["수1, …", "평균 절대 편차"], DEVSQ: ["수1, …", "편차 제곱합"],
    PMT: ["이율, 기간 수, 현재 가치, [미래 가치], [0 끝·1 처음]", "정기 납입액"], PV: ["이율, 기간 수, 납입액, [미래 가치], [종류]", "현재 가치"], FV: ["이율, 기간 수, 납입액, [현재 가치], [종류]", "미래 가치"],
    NPER: ["이율, 납입액, 현재 가치, [미래 가치], [종류]", "기간 수"], RATE: ["기간 수, 납입액, 현재 가치, [미래 가치], [종류], [추정 0.1]", "이율(뉴턴법)"],
    IPMT: ["이율, 회차, 기간 수, 현재 가치, [미래 가치], [종류]", "그 회차 이자"], PPMT: ["이율, 회차, 기간 수, 현재 가치, [미래 가치], [종류]", "그 회차 원금"],
    NPV: ["할인율, 값1, …", "순현재가치"], IRR: ["현금 흐름 범위, [추정 0.1]", "내부 수익률"], SLN: ["취득가, 잔존가, 내용 연수", "정액법 감가상각"],
    DB: ["취득가, 잔존가, 내용 연수, 기간, [첫해 개월 12]", "정률법 감가상각"], DDB: ["취득가, 잔존가, 내용 연수, 기간, [배율 2]", "이중 체감법"],
    CUMIPMT: ["이율, 기간 수, 현재 가치, 시작 회차, 끝 회차, 종류", "누적 이자"], CUMPRINC: ["이율, 기간 수, 현재 가치, 시작 회차, 끝 회차, 종류", "누적 원금"],
    EFFECT: ["명목 이율, 연 복리 횟수", "실효 이율"], NOMINAL: ["실효 이율, 연 복리 횟수", "명목 이율"],
    "NETWORKDAYS.INTL": ["시작, 끝, [주말 1~7·11~17·\"0000011\"], [휴일]", "평일 수(주말 지정)"], "WORKDAY.INTL": ["시작, 평일 수, [주말], [휴일]", "평일로 며칠 뒤(주말 지정)"],
    YEARFRAC: ["시작, 끝, [기준 0~4]", "연 단위 기간"], ISOWEEKNUM: ["날짜", "ISO 주 번호"], DAYS360: ["시작, 끝, [유럽식]", "360일 기준 날 수"],
    CHAR: ["코드(1~255)", "글자"], CODE: ["글", "첫 글자 코드(949)"], UNICHAR: ["유니코드 번호", "글자"], UNICODE: ["글", "첫 글자 유니코드"], CLEAN: ["글", "제어 문자 빼기"],
    FIXED: ["수, [자릿수 2], [쉼표 없음]", "자릿수 글"], DOLLAR: ["수, [자릿수 0]", "통화 글(₩)"], NUMBERVALUE: ["글, [소수점], [자릿점]", "숫자로(구분자 지정)"], T: ["값", "글이면 그대로"],
    ARRAYTOTEXT: ["범위, [0 간단·1 엄격]", "배열을 글로"], VALUETOTEXT: ["값, [0 간단·1 엄격]", "값을 글로"], ISFORMULA: ["참조", "수식 칸?"], ISREF: ["값", "참조?"],
    "ERROR.TYPE": ["오류", "오류 번호"], TYPE: ["값", "형(1 수·2 글·4 논리·16 오류·64 배열)"], ISNONTEXT: ["값", "글이 아닌가?"], SHEET: ["[참조·탭 이름]", "탭 번호"], SHEETS: ["[참조]", "탭 수"],
    CELL: ["\"row\"·\"col\"·\"address\"·\"contents\"·\"type\", [참조]", "칸 정보"],
  };
  // 상자 하나(#acBox)에 위 = 인수 도움말(.sig 서명 - 지금 인수 굵게 · .ad 그 인수 설명), 아래 = 후보 목록(함수 · 이름 · 표 · 열 · 탭 · 값 제안). 판정은 sheetfnargs.js(NexaFnArgs.complete - 순수)
  // 칸 안 편집기와 수식 입력줄(#fxIn) 둘 다 - 초점이 있는 쪽. 한글 조합 중에는 갱신하지 않는다(조합이 끝나면 한 번)
  const AC = { list: [], i: 0, from: 0, mode: "", shut: "" };
  function fnNames() { return (window.NexaCalc && NexaCalc.FUNCS) || Object.keys(FN_HELP); }
  function acBox() { let b = $("#acBox"); if (!b) { b = document.createElement("div"); b.id = "acBox"; document.body.appendChild(b); } return b; }
  function acHide() { const b = $("#acBox"); if (b) b.hidden = true; AC.list = []; AC.mode = ""; }
  /** 수식을 쓰는 입력 칸 - 수식 입력줄에 초점이 있으면 그것, 아니면 편집 중인 칸 안 편집기 */
  function acEl() { const x = X(), fx = $("#fxIn"); if (!x) return null; if (fx && document.activeElement === fx) return fx; return N().S.edit ? x.ED() : null; }
  function acEnv() {
    const S = N().S, x = X(), sh = x.sheet(), deck = S.deck || {}, names = [], tables = [];
    for (const b of [sh.names, deck.names]) for (const k of Object.keys(b || {})) if (!/^_xlnm\./i.test(k)) names.push([k, typeof b[k] === "string" ? b[k] : ""]);
    for (const s of deck.sheets || []) for (const t of s.tables || []) if (t.name) tables.push({ name: String(t.name), ref: String(t.ref || ""), cols: t.cols || [] });
    const cur = S.cur ? tableAt(sh, S.cur.r, S.cur.c) : null;
    return { fns: fnNames(), names, tables, curTable: cur && cur.name ? { name: String(cur.name), cols: cur.cols || [] } : null, tabs: (deck.sheets || []).map((s) => String(s.name)), curTab: String(sh.name) };
  }
  function acSig(res) {
    const F = window.NexaFnArgs, x = X(), a = res.arg, I = a && F.info(a.fn); if (!I) return "";
    const parts = F.sigParts(a.fn, res.slot), cur = res.slot >= 0 ? I.args[res.slot] : null, desc = (FN_HELP[I.name] || ["", ""])[1];
    const body = parts.map((p) => (p.on ? `<b>${x.esc(p.t)}</b>` : x.esc(p.t))).join("");
    const line = cur && cur.d ? `<b>${x.esc(cur.n)}</b> - ${x.esc(cur.d)}` : x.esc(desc);
    return `<div class="sig${res.over ? " over" : ""}" title="${x.esc(desc)}"><span class="fn">${I.name}</span>(${body})</div>` + (line ? `<div class="ad">${line}</div>` : "");
  }
  function acItem(o, i) {
    const x = X(), on = i === AC.i ? " on" : "", attr = `class="it${on}" data-ac="${x.esc(o.v)}" data-aci="${i}"`;
    if (o.t === "fn") return `<div ${attr}><b>${o.v}</b>(${x.esc((FN_HELP[o.v] || [""])[0])}) <span>${x.esc((FN_HELP[o.v] || ["", ""])[1])}</span></div>`;
    const label = o.t === "col" ? "[" + o.v.slice(0, -1) + "]" : o.v;
    return `<div ${attr}><b>${x.esc(label)}</b> <span>${x.esc(o.d || "")}</span></div>`;
  }
  function acUpdate() {
    const x = X(), ed = acEl(), F = window.NexaFnArgs;
    if (!ed || !F || !PREF("formulaHelp")) { acHide(); return; }  // 옵션 formulaHelp 를 끄면 상자를 띄우지 않는다(목록이 없으니 acKey 도 키를 편집기로 넘긴다)
    const v = ed.value, pos = ed.selectionStart;
    if (v[0] !== "=" || ed.selectionEnd !== pos) { acHide(); return; }
    const res = F.complete(v, pos, acEnv()), sig = acSig(res), shut = AC.shut === v + "\u0000" + pos;
    AC.list = shut ? [] : res.items; AC.from = res.from; AC.mode = AC.list.length ? res.mode : "";
    if (!sig && !AC.list.length) { acHide(); return; }
    AC.i = Math.min(AC.i, Math.max(0, AC.list.length - 1));
    const hint = AC.mode === "val" ? "Enter · Tab = 넣기 · ↑↓ 고르기 · Esc 닫기" : "Tab = 넣기 · ↑↓ 고르기 · Esc 닫기";
    const box = acBox(), R = ed.getBoundingClientRect();
    box.innerHTML = sig + AC.list.map(acItem).join("") + (AC.list.length ? `<div class="hint">${hint}</div>` : "");
    box.classList.toggle("withSig", !!sig && AC.list.length > 0);
    box.classList.toggle("sigOnly", !AC.list.length);  // 서명만이면 마우스가 통과(sheet.html) - 입력줄 편집에서 상자가 열 머리 · 첫 행 칸을 가려 누르거나 끌 수 없던 것
    box.hidden = false;
    // 자리 - 입력 칸 바로 아래(전과 같다). 화면 오른쪽 · 아래를 넘으면 안으로(아래가 모자라면 입력 칸 위로)
    const W = window.innerWidth || 1e4, H = window.innerHeight || 1e4, bw = box.offsetWidth, bh = box.offsetHeight;
    const left = Math.max(4, Math.min(R.left, W - bw - 4)), top = R.bottom + 2 + bh > H && R.top - bh - 2 >= 0 ? R.top - bh - 2 : R.bottom + 2;
    Object.assign(box.style, { left: left + "px", top: top + "px" });
  }
  function acPick(i) {
    if (typeof i === "string") i = AC.list.findIndex((o) => o.v === i);
    const o = AC.list[i], ed = acEl(); if (!o || !ed) return;
    const r = window.NexaFnArgs.applyPick(ed.value, ed.selectionStart, AC.from, o);
    ed.value = r.text; ed.setSelectionRange(r.caret, r.caret); AC.i = 0;
    if (o.t !== "fn") AC.shut = r.text + "\u0000" + r.caret;  // 값 · 이름을 골라 넣으면 그 자리에서는 목록을 다시 열지 않는다(Excel 은 고르면 닫힘 - 다음 Enter = 칸 확정). 함수는 괄호 안 인수 목록이 바로 열려도 된다
    ed.dispatchEvent(new Event("input", { bubbles: true })); acUpdate();
  }
  /** 후보 목록이 열렸을 때의 키 - Tab = 넣기 · 값 제안이면 Enter 도 넣기 · ↑↓ 고르기 · Esc = 목록만 닫기(도움말은 남김 · 한 번 더 Esc = 편집 취소). 목록이 없으면 false(키는 편집기로) */
  function acKey(e) {
    const b = $("#acBox"); if (!b || b.hidden || !AC.list.length) return false;
    const stop = () => { e.preventDefault(); e.stopPropagation(); };
    if (e.key === "Tab") { stop(); acPick(AC.i); return true; }
    if (e.key === "Enter" && AC.mode === "val" && !e.altKey && !e.ctrlKey && !e.metaKey && !e.shiftKey) { stop(); acPick(AC.i); return true; }
    if (e.key === "ArrowDown" || e.key === "ArrowUp") { stop(); AC.i = (AC.i + (e.key === "ArrowDown" ? 1 : AC.list.length - 1)) % AC.list.length; acUpdate(); return true; }
    if (e.key === "Escape") { stop(); const ed = acEl(); AC.shut = ed ? ed.value + "\u0000" + ed.selectionStart : ""; acUpdate(); return true; }
    return false;
  }

  // ---------------------------------------------------------------- 연결
  // ---------------------------------------------------------------- 서식 복사(엑셀 서식 복사 붓) - 누르면 고른 칸의 서식을 잡고, 다음에 고른 칸(범위)에 바둑판처럼 붙인다. 두 번 누르면 계속(Esc 끝)
  const PAINT = { grid: null, keep: false };
  const CONTENT = ["v", "f", "sp", "da", "farRef", "note", "cm"];  // 서식 복사가 옮기지 않는 내용(값 · 수식 · 메모 · 댓글)
  function paintArm(keep) {
    const S = N().S, x = X(), sh = x.sheet(), g = x.clampRange(S.sel);
    if (PAINT.grid && !keep) { paintOff(); return; }
    const grid = [];
    for (let r = g.r1; r <= g.r2; r++) { const row = []; for (let c = g.c1; c <= g.c2; c++) { const o = { ...x.cellObj(sh, x.key(r, c)) }; for (const k of CONTENT) delete o[k]; row.push(o); } grid.push(row); }
    PAINT.grid = grid; PAINT.keep = !!keep;
    const b = $("#xPaint"); if (b) b.classList.add("on");
    document.body.classList.add("painting");
    x.toast(keep ? "서식 복사(계속) - 칸을 고를 때마다 붙입니다 · Esc 끝" : "서식 복사 - 붙일 칸(범위)을 고르세요 · Esc 취소", 3000);
  }
  function paintOff() { PAINT.grid = null; PAINT.keep = false; const b = $("#xPaint"); if (b) b.classList.remove("on"); document.body.classList.remove("painting"); }
  function paintApply() {
    if (!PAINT.grid) return;
    const S = N().S, x = X(), g = x.clampRange(S.sel), src = PAINT.grid, h = src.length, w = src[0].length;
    x.mutate(() => {
      const sh = x.sheet();
      for (let r = g.r1; r <= g.r2; r++) for (let c = g.c1; c <= g.c2; c++) {
        const k = x.key(r, c), o = x.cellObj(sh, k), keep = {};
        for (const kk of CONTENT) if (o[kk] !== undefined) keep[kk] = o[kk];
        x.putCell(sh, k, { ...src[(r - g.r1) % h][(c - g.c1) % w], ...keep });
      }
    });
    if (!PAINT.keep) paintOff();
  }
  document.addEventListener("mouseup", (e) => { if (PAINT.grid && e.target.closest && e.target.closest("#gridWrap td[data-r]")) setTimeout(paintApply, 0); }, true);
  function onKey(e) {
    if (PAINT.grid && e.key === "Escape") { paintOff(); return; }
    if (!X() || e.isComposing) return;
    const S = N().S, x = X(), ctrl = e.ctrlKey || e.metaKey, k = e.key.toLowerCase();
    const inGrid = document.activeElement === x.ED();
    if (((S.edit && inGrid) || document.activeElement === $("#fxIn")) && acKey(e)) return;  // 자동 완성 · 값 제안 목록이 열렸으면 그 키가 먼저(칸 안 편집기 · 수식 입력줄 같게)
    if (S.edit && inGrid && ctrl && e.key === "Enter") { e.preventDefault(); e.stopPropagation(); fillSelectionWithEdit(); return; }
    if (ctrl && !e.altKey && (k === "f" || k === "h") && (inGrid || document.activeElement === document.body || e.target.closest("#findBox"))) { e.preventDefault(); e.stopPropagation(); if (S.edit) x.endEdit(true); findBox(k === "h"); return; }
    if (!inGrid || S.edit) return;
    if (ctrl && !e.altKey && !e.shiftKey && k === "d" && !(S.drawSel && S.drawSel.size)) { e.preventDefault(); e.stopPropagation(); fillDir(true); return; }  // 그림을 골랐으면 Ctrl+D = 그림 복제(공용 개체 기준 · 엑셀도 같다)
    if (ctrl && !e.altKey && !e.shiftKey && k === "r") { e.preventDefault(); e.stopPropagation(); fillDir(false); return; }
    if (ctrl && e.shiftKey && k === "v") { e.preventDefault(); e.stopPropagation(); pasteValues(); return; }
    if (ctrl && e.shiftKey && !e.altKey && k === "l") { e.preventDefault(); e.stopPropagation(); filterToggle(); return; }  // 엑셀 필터 켜기·끄기
    if (ctrl && !e.shiftKey && !e.altKey && (k === "l" || k === "t")) { e.preventDefault(); e.stopPropagation(); tableCreate(); return; }  // 표로 만들기(엑셀 Ctrl+T · Ctrl+L - 브라우저가 Ctrl+T 를 먼저 가져가면 Ctrl+L)
    if (e.altKey && !ctrl && (e.key === "=" || e.code === "Equal")) { e.preventDefault(); e.stopPropagation(); autoSum(); return; }
    if (e.altKey && !ctrl && e.key === "ArrowDown" && $("#dvBtn") && !$("#dvBtn").hidden) { e.preventDefault(); e.stopPropagation(); dvPick(); return; }
  }
  function tools() {
    const t = $("#tools"); if (!t || $("#xSort")) return;
    const sep = document.createElement("span"); sep.className = "vsep";
    const sort = document.createElement("button"); sort.className = "ib"; sort.id = "xSort"; sort.title = "정렬 - 지금 열 기준(범위를 고르지 않으면 이어진 데이터 전체, 첫 줄 머리글 자동 판정)"; sort.textContent = "⇅ 정렬 ▾";
    sort.onclick = () => X().openMenu(sort, [{ label: "오름차순 (가 → 하, 작은 수 → 큰 수)", act: () => sortRange(false) }, { label: "내림차순", act: () => sortRange(true) }, "-", { label: "사용자 지정 정렬…", act: sortDialog }]);  // 여러 기준 · 색 기준 · 대/소문자
    const sum = document.createElement("button"); sum.className = "ib"; sum.title = "자동 합계 (Alt+=) - 위(왼쪽)로 이어진 숫자의 합계"; sum.textContent = "Σ";
    sum.onclick = () => autoSum();
    // 계산(엑셀 수식 → 계산 그룹) - 지금 계산 · 시트 계산 · 전체 다시 계산 · 계산 옵션 ›(자동 · 수동). 수동에서 남은 계산은 상태 줄 '계산'(sheet.js calcMark)
    const calc = document.createElement("button"); calc.className = "ib"; calc.id = "xCalc"; calc.title = "계산 - 지금 계산 (F9) · 시트 계산 (Shift+F9) · 계산 옵션(자동 · 수동)"; calc.textContent = "계산 ▾";
    calc.onclick = () => {
      const s = N(), man = s.calcMode() === "manual";
      X().openMenu(calc, [{ label: "지금 계산", key: "F9", act: () => s.calcNow("all") }, { label: "시트 계산", key: "Shift+F9", act: () => s.calcNow("sheet") },
        { label: "전체 다시 계산", key: "Ctrl+Alt+F9", act: () => s.calcNow("all") }, "-",
        { label: "계산 옵션", sub: [{ label: "자동", on: !man, act: () => s.setCalcMode("auto") }, { label: "수동", on: man, act: () => s.setCalcMode("manual") }] }]);
    };
    const find =document.createElement("button"); find.className = "ib"; find.title = "찾기·바꾸기 (Ctrl+F · Ctrl+H)"; find.textContent = "🔍";
    find.onclick = () => findBox(true);
    const paint = document.createElement("button"); paint.className = "ib"; paint.id = "xPaint"; paint.title = "서식 복사 - 고른 칸의 서식을 다음에 고르는 칸에 붙인다(두 번 누르면 계속 · Esc 끝)"; paint.textContent = "🖌";
    let pt = 0; paint.onclick = () => { clearTimeout(pt); pt = setTimeout(() => paintArm(false), 220); }; paint.ondblclick = () => { clearTimeout(pt); paintOff(); paintArm(true); };
    const data = document.createElement("button"); data.className = "ib"; data.id = "xData"; data.title = "필터·행/열 숨기기"; data.textContent = "데이터 ▾";
    data.onclick = () => dataMenu(data);
    paint.dataset.prio = "5"; sum.dataset.prio = "4"; sort.dataset.prio = "3"; data.dataset.prio = "2"; calc.dataset.prio = "1"; find.dataset.prio = "1";  /* 넘침 차례(PG-128 · sheet.html #tools 표) - 서식 복사 5 · 자동 합계 4 · 정렬 3 · 데이터 2 · 계산 1(F9) · 찾기 1(Ctrl+F) */
    t.append(sep, paint, sum, calc, sort, data, find);
  }
  document.addEventListener("keydown", onKey, true);
  document.addEventListener("click", (e) => { if (e.target.closest("#sumBar")) { more = !more; onSel(); } });
  document.addEventListener("mousedown", (e) => {
    const b = e.target.closest("#fltLay .flt"); if (b) { e.preventDefault(); e.stopPropagation(); filterMenu(b, +b.dataset.fc); return; }
    if (e.target.closest("#dvBtn")) { e.preventDefault(); e.stopPropagation(); dvPick(); }
  }, true);
  for (const ev of ["dblclick", "contextmenu"]) document.addEventListener(ev, (e) => { if (e.target.closest && e.target.closest("#fltLay .flt, #dvBtn")) { e.preventDefault(); e.stopPropagation(); } }, true);  // 필터 ▼ · 유효성 ▼ 는 칸(td) 안 - 두 번 누름이 칸 편집 · 오른쪽 클릭이 칸 메뉴로 가지 않게(겹층일 때와 같다)
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", tools); else tools();
  // 자동 완성 · 인수 도움말 - 편집칸 · 수식 입력줄의 입력 · 커서 이동마다(편집이 끝나면 닫힘). 한글 조합 중 입력은 건너뛰고 조합이 끝날 때 한 번
  const isFml = (t) => !!X() && (t === X().ED() || t === $("#fxIn"));
  document.addEventListener("input", (e) => { if (isFml(e.target) && !e.isComposing) { AC.i = 0; setTimeout(acUpdate, 0); } }, true);
  document.addEventListener("compositionend", (e) => { if (isFml(e.target)) { AC.i = 0; setTimeout(acUpdate, 0); } }, true);
  document.addEventListener("keyup", (e) => { if (isFml(e.target) && !e.isComposing && /^(Arrow(Left|Right|Up|Down)|Home|End)$/.test(e.key)) acUpdate(); }, true);
  document.addEventListener("mouseup", (e) => { if (isFml(e.target) || isFml(document.activeElement)) setTimeout(acUpdate, 0); }, true);  // 편집기 안에서 끌다 밖에서 놓아도(대상은 다른 칸) 캐럿 · 고른 글에 맞춘다
  document.addEventListener("focusin", (e) => { if (e.target === $("#fxIn")) setTimeout(acUpdate, 0); }, true);
  /** 칸 · 열/행 머리를 눌러 참조를 넣을 자리인가(sheetpoint canRef) - 그러면 이 mousedown 의 기본 동작(초점 옮기기 → 편집기 blur → 확정)을 여기서 먼저 막는다 */
  function acPointDown(e) {
    const P = window.NexaSheetPoint, el = acEl();
    if (e.button !== 0 || !P || !el || !N().S.edit || !e.target.closest("#gridWrap td[data-r], #gridWrap th[data-col], #gridWrap th[data-row]")) return false;
    return P.canRef(el.value, el.selectionStart, el.selectionEnd) || !!(P.refAt && P.refAt(el.value, el.selectionStart, el.selectionEnd));  // 참조를 넣을 자리 · 바꿀 참조(캐럿이 참조 뒤 · 안 · 고른 참조)
  }
  document.addEventListener("mousedown", (e) => {
    const it = e.target.closest("#acBox [data-aci]");
    if (it) { e.preventDefault(); AC.i = +it.dataset.aci; acPick(AC.i); return; }
    if (e.target.closest("#acBox")) { e.preventDefault(); return; }  // 도움말을 눌러도 편집 칸의 초점을 뺏지 않는다
    if (acPointDown(e)) e.preventDefault();  // 목록이 열린 채 칸을 눌렀다 - 목록만 닫고 참조는 sheet.js onGridDown(point)
    acHide();
    const b = $("#acBox"); if (b) b.classList.add("thru");  // 끄는 동안(참조 · 채우기 · 선택)은 상자가 elementFromPoint 를 가로채지 않게 - 놓으면 되돌림
  }, true);
  window.addEventListener("mouseup", () => { const b = $("#acBox"); if (b) b.classList.remove("thru"); }, true);  // 도움말을 눌러도 편집 칸의 초점을 뺏지 않는다
  let acRaf = 0;
  const acFollow = () => { const b = $("#acBox"); if (b && !b.hidden && !acRaf) acRaf = requestAnimationFrame(() => { acRaf = 0; acUpdate(); }); };  // 스크롤 · 창 크기 - 편집 칸을 따라간다(한 프레임에 한 번)
  document.addEventListener("scroll", acFollow, true); window.addEventListener("resize", acFollow);
  setInterval(() => { if (X() && !N().S.edit && document.activeElement !== $("#fxIn")) acHide(); }, 400);
  window.NexaSheetX = { onSel: () => { onSel(); renderFilterBtns(); renderDv(); }, onChange: () => { onSel(); renderFilterBtns(); renderDv(); dvMarks(); }, dvCreate, dvClear, dvPick, dvDialog, dvVerdict, dvOk, group, fold, showLevel, condMap, condDialog, condManage, condClear, cfIcon, sortRange, sortBy, sortDialog, tableMap, tableLook, tableAt, tableCreate, tableTotals, tableStyle, tableToRange, tableGrow, fillDir, findBox, autoSum, hide, renderFilterBtns, onGrid: () => { renderFilterBtns(); renderDv(); dvMarks(); gsMarks(); }, gotoSpecial, gsFind, filterToggle, filterClear, filterReapply, setCrit, hiddenBy, paintArm, paintOff, paintApply, removeDuplicates, textToColumns, acSync: acUpdate, dvMarks };
})();
