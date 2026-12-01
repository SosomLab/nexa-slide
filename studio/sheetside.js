/* nexa-slide 시트 - 오른쪽 패널의 속성·기록·변경 탭과 그림 메뉴(sheet.js 의 NexaSheet.x 를 쓴다). 편집기(studio.js)의 같은 탭을 시트에 맞춘 것.
   - 속성: 고른 셀·범위(값·수식, 표시 형식, 글꼴, 채우기, 맞춤, 메모, 열 너비·행 높이, 탭 눈금선) 또는 고른 그림(이름·위치·크기·대체 텍스트·순서)을 바로 고친다
   - 기록: 저장 전 자동 백업(/api/history) - 그 시점으로 되돌리기(원장에 action restore)
   - 변경: 서버 원장(/api/changes, docs/change-ledger.md) - 탭 = 장, 셀·그림 = 요소. 확인하지 않은 변경은 격자에 파란 점선
   - 그림 오른쪽 클릭: 복제·지우기·순서·원래 크기·이름·대체 텍스트·속성·요청
   모든 고치기는 x.mutate 로 - 실행 취소·저장·다시 계산이 같이 된다. */
(function () {
  "use strict";
  const N = () => window.NexaSheet, X = () => window.NexaSheet && window.NexaSheet.x;
  const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const esc = (s) => String(s == null ? "" : s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
  // 패널 상태 - 탭 · 변경 목록 · 표시(shown/hidden/off) 등은 공용 nexa-side.js 의 것(SIDE.P)을 그대로 쓴다. 붙기 전에는 탭만
  let P = { tab: "reqs", pend: false }, SIDE = null;

  // ---------------------------------------------------------------- 패널 탭
  const showTab = (t) => { if (SIDE) SIDE.showTab(t); else P.tab = t; };  // 탭 전환 · 기록 · 변경의 기본 동작은 공용(nexa-side.js - 세 편집기가 같은 기준)

  // ---------------------------------------------------------------- 속성
  const selDraws = () => { const x = X(), S = N().S, sh = x.sheet(); if (!S.drawSel || !S.drawSel.size) return []; return (sh.drawings || []).map((d, i) => [x.drawId(d, i), d, i]).filter(([id]) => S.drawSel.has(id)); };
  function renderProps(force) {
    if (P.tab !== "props" || !N() || !N().S.deck) return;
    const box = $("#sp-props");
    if (!force && box.contains(document.activeElement)) { P.pend = true; return; }  // 고치는 중 - 칸을 떠날 때 다시 그린다
    P.pend = false;
    box.innerHTML = selDraws().length ? drawPropsHtml() : cellPropsHtml();
    const pv = $("[data-p=prev]", box); if (pv) fmtPrev();
  }
  function cellPropsHtml() {
    const x = X(), S = N().S, sh = x.sheet(), g = x.clampRange(S.sel), k = x.key(S.cur.r, S.cur.c), o = N().effCell(sh.cells[k]), raw = x.cellObj(sh, k);
    const opt = (v, cur, label) => `<option value="${esc(v)}"${v === (cur || "") ? " selected" : ""}>${esc(label)}</option>`;
    const known = x.FMTS.some(([f]) => f === (o.fmt || ""));
    const tog = (t, html, title) => `<button data-t="${t}" class="${o[t] ? "on" : ""}" title="${title}">${html}</button>`;
    const seg = (a, list) => list.map(([v, l]) => `<button data-a="${a}" data-v="${v}" class="${(o[a] || "") === v ? "on" : ""}">${l}</button>`).join("");
    const hex = (c, d) => (/^#[0-9a-f]{6}$/i.test(c || "") ? c : d);
    const cols = g.c1 === g.c2 ? x.colName(g.c1) : `${x.colName(g.c1)}~${x.colName(g.c2)}`, rows = g.r1 === g.r2 ? `${g.r1 + 1}` : `${g.r1 + 1}~${g.r2 + 1}`;
    const cw = (sh.cols && sh.cols[x.colName(S.cur.c)]) || "", rh = (sh.rows && sh.rows[String(S.cur.r + 1)]) || "";
    const sizes = [8, 9, 10, 11, 12, 14, 16, 18, 20, 24, 28, 36], cs = +(o.size || x.defSize());
    return `<div class="sec"><h3>셀 <span class="hint">${esc(sh.name)}!${esc(x.rangeName(g))}</span></h3><div class="pp">
        <label>값·수식</label><input type="text" data-p="input" value="${esc(x.rawText(sh, k))}" title="${esc(k)} - Enter 로 넣기(= 로 시작하면 수식)" spellcheck="false">
        <label>표시 형식</label><div class="two"><select data-p="fmtp">${x.FMTS.map(([f, l]) => opt(f, known ? o.fmt : "__", l)).join("")}<option value="__"${known ? "" : " selected"}>직접 입력</option></select><input type="text" data-p="fmt" value="${esc(o.fmt || "")}" placeholder="#,##0.00" spellcheck="false"></div>
        <label></label><div class="hint" data-p="prev"></div></div></div>
      <div class="sec"><h3>글꼴</h3><div class="pp">
        <label>꾸밈</label><div class="pseg">${tog("b", "<b>가</b>", "굵게 (Ctrl+B)")}${tog("i", "<i>가</i>", "기울임 (Ctrl+I)")}${tog("u", "<u>가</u>", "밑줄 (Ctrl+U)")}${tog("strike", "<s>가</s>", "취소선 (Ctrl+5)")}</div>
        <label>크기</label><select data-p="size">${(sizes.includes(cs) ? sizes : [...sizes, cs].sort((a, b) => a - b)).map((n) => opt(String(n), String(cs), n + "pt")).join("")}</select>
        <label>글자색</label><div class="pclr"><input type="color" data-p="color" value="${esc(hex(o.color, "#000000"))}"><button type="button" class="chip sm" data-colorpick-p="1" title="다른 색 고르기(표준 색 · 직접 고르기)">색…</button><span class="hint">${o.color ? esc(o.color) : "기본"}</span><span style="flex:1"></span><button class="chip sm" data-clr="color"${raw.color ? "" : " disabled"}>기본으로</button></div>
        <label>채우기</label><div class="pclr"><input type="color" data-p="fill" value="${esc(hex(o.fill, "#FFFFFF"))}"><button type="button" class="chip sm" data-colorpick-p="1" title="다른 색 고르기(표준 색 · 직접 고르기)">색…</button><span class="hint">${o.fill ? esc(o.fill) : "없음"}</span><span style="flex:1"></span><button class="chip sm" data-clr="fill"${raw.fill ? "" : " disabled"}>없음</button></div></div></div>
      <div class="sec"><h3>맞춤</h3><div class="pp">
        <label>가로</label><div class="pseg">${seg("align", [["", "일반"], ["left", "왼쪽"], ["center", "가운데"], ["right", "오른쪽"]])}</div>
        <label>세로</label><div class="pseg">${seg("valign", [["", "아래"], ["middle", "가운데"], ["top", "위"]])}</div>
        <label>줄바꿈</label><label style="color:inherit"><input type="checkbox" data-p="wrap"${o.wrap ? " checked" : ""}> 칸 너비에서 줄을 바꾼다</label></div></div>
      <div class="sec"><h3>메모 <span class="hint">${esc(k)}</span></h3><div class="pp" style="grid-template-columns:1fr"><textarea data-p="note" placeholder="메모 없음 - 적으면 칸 오른쪽 위에 빨간 삼각형">${esc(raw.note || "")}</textarea></div></div>
      <div class="sec"><h3>크기 <span class="hint">열 ${esc(cols)} · 행 ${esc(rows)}</span></h3><div class="pp">
        <label>열 너비</label><div class="two"><input type="number" min="0" data-p="colw" value="${esc(cw)}" placeholder="기본"><span>px</span></div>
        <label>행 높이</label><div class="two"><input type="number" min="0" data-p="rowh" value="${esc(rh)}" placeholder="기본"><span>px</span></div></div></div>
      <div class="sec"><h3>탭 <span class="hint">${esc(sh.name)}</span></h3><div class="pp">
        <label>눈금선</label><label style="color:inherit"><input type="checkbox" data-p="grid"${(sh.grid !== undefined ? sh.grid !== false : true) ? " checked" : ""}> 보이기</label>
        <label>틀 고정</label><span class="hint">${sh.freeze ? esc(sh.freeze) + " 왼쪽 위" : "없음"}</span>
        <label>그림</label><span class="hint">${(sh.drawings || []).length}개 - 누르면 고른다</span></div></div>`;
  }
  function drawPropsHtml() {
    const x = X(), list = selDraws();
    const ord = `<div class="pseg"><button data-z="back" title="맨 뒤로">⇊ 맨 뒤</button><button data-z="bwd" title="뒤로">↓ 뒤로</button><button data-z="fwd" title="앞으로">↑ 앞으로</button><button data-z="front" title="맨 앞으로">⇈ 맨 앞</button></div>`;
    if (list.length > 1) {
      const same = (k) => (list.every(([, d]) => d[k] === list[0][1][k]) ? list[0][1][k] : "");
      const word = new Set(list.map(([, d]) => d.type === "shape")).size > 1 ? "그림·도형" : list[0][1].type === "shape" ? "도형" : "그림";
      return `<div class="sec"><h3>${word} ${list.length}개</h3><div class="hint" style="margin-bottom:8px">${list.map(([id]) => `<code>${esc(id)}</code>`).join(" · ")}</div><div class="pp">
          <label>크기</label><div class="two"><input type="number" min="8" data-d="w" value="${esc(same("w"))}" placeholder="너비"><span>×</span><input type="number" min="8" data-d="h" value="${esc(same("h"))}" placeholder="높이"></div>
          <label>순서</label>${ord}</div>
        <div class="row" style="margin-top:10px;gap:6px;flex-wrap:wrap"><button class="chip sm" data-da="req">고른 ${list.length}개에 요청</button><span style="flex:1"></span><button class="chip sm" data-da="del">지우기</button></div></div>`;
    }
    const [id, d] = list[0];
    if (d.type === "shape") return shapePropsHtml(id, d, ord);
    return `<div class="sec"><h3>그림 <span class="hint">${esc(id)}</span></h3><img class="pthumb" src="${esc(x.assetUrl(d.src) || "")}" alt=""><div class="pp">
        <label>이름(id)</label><input type="text" data-d="id" value="${esc(id)}" spellcheck="false" title="요청 대상 id - 탭 안에서 겹치지 않게">
        <label>파일</label><code title="${esc(d.src || "")}" style="overflow:hidden;text-overflow:ellipsis;white-space:nowrap">${esc(d.src || "")}</code>
        <label>고정 칸</label><input type="text" data-d="at" value="${esc(d.at || "A1")}" spellcheck="false" title="그림 왼쪽 위가 붙는 칸">
        <label>칸 안 위치</label><div class="two"><input type="number" data-d="dx" value="${esc(+d.dx || 0)}" title="가로 px"><span>,</span><input type="number" data-d="dy" value="${esc(+d.dy || 0)}" title="세로 px"></div>
        <label>크기</label><div class="two"><input type="number" min="8" data-d="w" value="${esc(+d.w || 120)}"><span>×</span><input type="number" min="8" data-d="h" value="${esc(+d.h || 60)}"></div>
        <label></label><label style="color:inherit"><input type="checkbox" data-d="lock" checked> 비율 고정</label>
        <label>대체 텍스트</label><input type="text" data-d="alt" value="${esc(d.alt || "")}" placeholder="그림 설명(엑셀 대체 텍스트)">
        <label>순서</label>${ord}</div>
      <div class="row" style="margin-top:10px;gap:6px;flex-wrap:wrap"><button class="chip sm" data-da="natural" title="그림 파일의 원래 픽셀 크기로">원래 크기</button><button class="chip sm" data-da="dup">복제</button><button class="chip sm" data-da="req">이 그림에 요청</button><span style="flex:1"></span><button class="chip sm" data-da="del">지우기</button></div></div>`;
  }
  /** 도형 한 개의 속성 - 페이지 도형 속성과 같은 항목(채움 · 선 · 굵기 · 회전 · 모서리 · 그림자 · 투명도)에 글 */
  function shapePropsHtml(id, d, ord) {
    const lined = d.shape === "line" || d.shape === "arrow";  // 선·화살표 - 채움 · 회전 · 모서리 · 그림자 · 글 없음(기울기는 크기와 뒤집기로)
    const ln = d.line === null ? null : d.line || {}, hex = (c) => (/^#[0-9a-f]{6}/i.test(c || "") ? c.slice(0, 7) : ""), al = (c) => (/^#[0-9a-f]{8}$/i.test(c || "") ? Math.round((1 - parseInt(c.slice(7), 16) / 255) * 100) : 0);
    const sel = (k, list, now) => `<select data-d="${k}">${list.map(([v, l]) => `<option value="${v}"${v === now ? " selected" : ""}>${l}</option>`).join("")}</select>`;
    return `<div class="sec"><h3>도형 <span class="hint">${esc(id)}</span></h3><div class="pp">
        <label>이름(id)</label><input type="text" data-d="id" value="${esc(id)}" spellcheck="false" title="요청 대상 id - 탭 안에서 겹치지 않게">
        <label>모양</label>${sel("shape", lined ? [["line", "선"], ["arrow", "화살표"]] : [["rect", "사각형"], ["round", "둥근 사각형"], ["ellipse", "타원"]], d.shape || "rect")}
        <label>고정 칸</label><input type="text" data-d="at" value="${esc(d.at || "A1")}" spellcheck="false" title="도형 왼쪽 위가 붙는 칸">
        <label>칸 안 위치</label><div class="two"><input type="number" data-d="dx" value="${esc(+d.dx || 0)}" title="가로 px"><span>,</span><input type="number" data-d="dy" value="${esc(+d.dy || 0)}" title="세로 px"></div>
        <label>${lined ? "가로 × 세로" : "크기"}</label><div class="two"><input type="number" min="${lined ? 0 : 8}" data-d="w" value="${esc(lined ? +d.w || 0 : +d.w || 120)}"><span>×</span><input type="number" min="${lined ? 0 : 8}" data-d="h" value="${esc(lined ? +d.h || 0 : +d.h || 60)}"></div>
        ${lined ? `<label>기울기</label><label style="color:inherit"><input type="checkbox" data-d="flip"${d.flip ? " checked" : ""}> 뒤집기(↗)</label>` : `<label>채움</label><div class="two"><input type="color" data-d="fill" value="${esc(hex(d.fill) || "#ffffff")}" title="채움 색"><label style="color:inherit"><input type="checkbox" data-d="nofill"${d.fill ? "" : " checked"}> 없음</label></div>
        ${d.fill && hex(d.fill) ? `<label>채움 투명도(%)</label><input type="number" min="0" max="100" step="5" data-d="falpha" value="${al(d.fill)}">` : ""}`}
        <label>선</label>${sel("dash", [...(lined ? [] : [["none", "없음"]]), ["solid", "실선"], ["dash", "긴 점선"], ["dot", "점선"]], ln === null ? "none" : ln.dash || "solid")}
        ${ln === null ? "" : `<label>선 색</label><input type="color" data-d="lc" value="${esc(hex(ln.c) || "#333333")}" title="선 색">
        <label>굵기(pt)</label><input type="number" min="0" max="20" step="0.25" data-d="lw" value="${esc(ln.w === undefined ? 1 : ln.w)}">
        <label>선 투명도(%)</label><input type="number" min="0" max="100" step="5" data-d="lalpha" value="${al(ln.c)}">`}
        ${lined ? "" : `<label>회전(°)</label><input type="number" step="1" data-d="rot" value="${esc(+d.rot || 0)}">`}
        ${d.shape === "ellipse" || lined ? "" : `<label>모서리(px)</label><input type="number" min="0" step="1" data-d="radius" value="${esc(typeof d.radius === "number" ? d.radius : d.shape === "round" ? Math.round(Math.min(+d.w || 120, +d.h || 60) / 6) : 0)}">`}
        ${lined ? "" : `<label>그림자</label><label style="color:inherit"><input type="checkbox" data-d="shadow"${d.shadow === true ? " checked" : ""}> 있음</label>
        <label>글</label><textarea data-d="text" rows="2" placeholder="도형 안의 글(가운데)">${esc(d.text || "")}</textarea>`}
        <label>순서</label>${ord}</div>
      <div class="row" style="margin-top:10px;gap:6px;flex-wrap:wrap"><button class="chip sm" data-da="dup">복제</button><button class="chip sm" data-da="req">이 도형에 요청</button><span style="flex:1"></span><button class="chip sm" data-da="del">지우기</button></div></div>`;
  }
  /** 도형 속성 칸 → 모형. 처리했으면 true(drawChange 가 여기서 끝낸다) */
  function shapeChange(k, t) {
    const HEX = /^#([0-9a-f]{6})([0-9a-f]{2})?$/i, clampPct = (v) => Math.max(0, Math.min(100, v)), aa = (pct) => { const a = Math.round((1 - clampPct(pct) / 100) * 255); return a >= 255 ? "" : a.toString(16).padStart(2, "0"); };
    const line = (d, fn) => { if (d.line === null) return; const l = { ...(d.line || {}) }; fn(l); if (Object.keys(l).length) d.line = l; else delete d.line; };
    const num = () => { const v = +t.value; return isFinite(v) ? v : null; };
    if (k === "shape") {  // 닫힌 도형끼리 · 선끼리만 바꾼다(필드가 다르다)
      drawEdit((d) => { const L = ["line", "arrow"], C = ["rect", "round", "ellipse"], now = L.includes(d.shape) ? L : C; if (now.includes(t.value)) d.shape = t.value; if (d.shape === "ellipse") delete d.radius; });
      return true;
    }
    if (k === "flip") { drawEdit((d) => { if (t.checked) d.flip = true; else delete d.flip; }); return true; }
    if (k === "text") { drawEdit((d) => { if (t.value.trim()) d.text = t.value; else delete d.text; }); return true; }
    if (k === "fill") { drawEdit((d) => { const m = HEX.exec(d.fill || ""); d.fill = t.value.toUpperCase() + (m && m[2] ? m[2].toUpperCase() : ""); }); return true; }  // 색을 바꿔도 투명도는 남긴다
    if (k === "nofill") { drawEdit((d) => { if (t.checked) delete d.fill; else d.fill = "#FFFFFF"; }); return true; }
    if (k === "falpha") { const v = num(); if (v === null) return true; drawEdit((d) => { const m = HEX.exec(d.fill || ""); if (m) d.fill = ("#" + m[1] + aa(v)).toUpperCase(); }); return true; }
    if (k === "dash") { drawEdit((d) => { if (t.value === "none") d.line = null; else { const l = { ...(d.line || {}) }; if (t.value === "solid") delete l.dash; else l.dash = t.value; if (Object.keys(l).length) d.line = l; else delete d.line; } }); return true; }
    if (k === "lc") { drawEdit((d) => line(d, (l) => { const m = HEX.exec(l.c || ""); l.c = t.value.toUpperCase() + (m && m[2] ? m[2].toUpperCase() : ""); })); return true; }
    if (k === "lalpha") { const v = num(); if (v === null) return true; drawEdit((d) => line(d, (l) => { const m = HEX.exec(l.c || "#333333"); if (!m) return; const a = aa(v); if (!a && m[1] === "333333") delete l.c; else l.c = ("#" + m[1] + a).toUpperCase(); })); return true; }
    if (k === "lw") { const v = num(); if (v === null) return true; drawEdit((d) => line(d, (l) => { l.w = Math.max(0, Math.min(20, Math.round(v * 100) / 100)); })); return true; }
    if (k === "rot") { const v = num(); if (v === null) return true; drawEdit((d) => { const r = ((Math.round(v * 10) / 10) % 360 + 360) % 360; if (r) d.rot = r; else delete d.rot; }); return true; }
    if (k === "radius") { const v = num(); if (v === null) return true; drawEdit((d) => { d.radius = Math.max(0, Math.min(Math.round(Math.min(+d.w || 120, +d.h || 60) / 2), Math.round(v))); }); return true; }
    if (k === "shadow") { drawEdit((d) => { if (t.checked) d.shadow = true; else delete d.shadow; }); return true; }
    return false;
  }
  function fmtPrev() {
    const box = $("#sp-props"), f = $("[data-p=fmt]", box).value, S = N().S, sh = X().sheet(), o = N().effCell(sh.cells[X().key(S.cur.r, S.cur.c)]);
    const v = typeof o.v === "number" ? o.v : 1234.5;
    $("[data-p=prev]", box).textContent = "보기: " + (f ? N().fmtNumber(v, f) : N().display({ v }));
  }
  /** 고른 범위 모두에 서식 - undefined 는 지우기(테마 셀 스타일이 준 값이면 끈다). 셀 서식 창(Ctrl+1)과 같은 규칙 */
  function setPatch(patch) {
    const x = X(), S = N().S;
    x.mutate(() => {
      const sh = x.sheet();
      x.eachCell(S.sel, (r, c, k) => {
        const o = { ...x.cellObj(sh, k), ...patch };
        for (const kk of Object.keys(patch)) if (patch[kk] === undefined) { const st = x.styleOf(o.s); if (st && st[kk]) o[kk] = kk === "size" ? x.defSize() : false; else delete o[kk]; }
        x.putCell(sh, k, o);
      });
    });
  }
  function onPropsInput(e) {
    const t = e.target;
    if (t.dataset.p === "fmt") fmtPrev();
    if (t.dataset.p === "fmtp" && t.value !== "__") { $("[data-p=fmt]", $("#sp-props")).value = t.value; fmtPrev(); setPatch({ fmt: t.value || undefined }); }
    if (t.dataset.d === "w" || t.dataset.d === "h") {  // 비율 고정 - 한쪽을 바꾸면 다른 쪽도(그리기는 change 때)
      const lk = $("[data-d=lock]", $("#sp-props")), d = selDraws()[0];
      if (lk && lk.checked && d && +d[1].w && +d[1].h && +t.value > 0) { const o = $(`[data-d=${t.dataset.d === "w" ? "h" : "w"}]`, $("#sp-props")); o.value = Math.round(t.dataset.d === "w" ? (+t.value * d[1].h) / d[1].w : (+t.value * d[1].w) / d[1].h); }
    }
  }
  function onPropsChange(e) {
    const t = e.target, x = X(), S = N().S, p = t.dataset.p, dk = t.dataset.d;
    if (p === "input") { const k = x.key(S.cur.r, S.cur.c); x.mutate(() => { const sh = x.sheet(); N().setInput(sh, k, t.value); x.growSize(sh, S.cur.r, S.cur.c); }); return; }
    if (p === "fmt") return setPatch({ fmt: t.value.trim() || undefined });
    if (p === "size") return setPatch({ size: +t.value === x.defSize() ? undefined : +t.value });
    if (p === "color" || p === "fill") return setPatch({ [p]: t.value.toUpperCase() });
    if (p === "wrap") return setPatch({ wrap: t.checked || undefined });
    if (p === "note") { const k = x.key(S.cur.r, S.cur.c), v = t.value.trim(); return x.mutate(() => { const sh = x.sheet(), o = { ...x.cellObj(sh, k) }; if (v) o.note = t.value; else delete o.note; x.putCell(sh, k, o); }); }
    if (p === "colw" || p === "rowh") {
      const g = x.clampRange(S.sel), v = Math.round(+t.value);
      return x.mutate(() => {
        const sh = x.sheet(), ax = p === "colw" ? "cols" : "rows", a = p === "colw" ? g.c1 : g.r1, b = p === "colw" ? g.c2 : g.r2;
        sh[ax] = sh[ax] || {};
        for (let i = a; i <= b; i++) { const kk = p === "colw" ? x.colName(i) : String(i + 1); if (t.value === "" || !(v > 0)) delete sh[ax][kk]; else sh[ax][kk] = v; }
        if (!Object.keys(sh[ax]).length) delete sh[ax];
      });
    }
    if (p === "grid") return x.mutate(() => { x.sheet().grid = t.checked; });
    if (dk) return drawChange(dk, t);
  }
  function onPropsClick(e) {
    const x = X(), b = e.target.closest("button"); if (!b || !$("#sp-props").contains(b)) return;
    if (b.dataset.t) { const o = N().effCell(x.sheet().cells[x.key(N().S.cur.r, N().S.cur.c)]); return setPatch({ [b.dataset.t]: o[b.dataset.t] ? undefined : true }); }
    if (b.dataset.a !== undefined) return setPatch({ [b.dataset.a]: b.dataset.v || undefined });
    if (b.dataset.clr) return setPatch({ [b.dataset.clr]: undefined });
    if (b.dataset.colorpickP && window.NexaColor) {  // 공용 색 고르기 창(도구줄의 글자색·배경과 같은 창) - 고른 값은 옆의 색 칸을 고친 것과 같은 길로
      const inp = b.parentNode.querySelector("input[type=color][data-p]"); if (!inp) return;
      return NexaColor.open(b, { value: inp.value, noneLabel: inp.dataset.p === "color" ? "색 없음(기본)" : "없음", onPick: (v) => { if (!inp.isConnected) return; if (!v) return setPatch({ [inp.dataset.p]: undefined }); inp.value = v; inp.dispatchEvent(new Event("change", { bubbles: true })); inp.dispatchEvent(new Event("input", { bubbles: true })); } });
    }
    if (b.dataset.z) return drawOrder(b.dataset.z);
    if (b.dataset.da) return drawAct(b.dataset.da);
  }
  // ---------------------------------------------------------------- 그림 고치기
  /** 고른 그림마다 fn(d) - 고친 그림은 id 를 남긴다(요청 대상이 그대로이게) */
  function drawEdit(fn) {
    const x = X(), ids = new Set(N().S.drawSel || []);
    x.mutate(() => { const sh = x.sheet(); (sh.drawings || []).forEach((d, i) => { const id = x.drawId(d, i); if (!ids.has(id)) return; if (!d.id) d.id = id; fn(d); }); });
  }
  function drawChange(k, t) {
    const x = X(), S = N().S;
    if (k === "lock") return;
    if (k === "id") {
      const v = t.value.trim(), [old] = selDraws()[0] || []; if (!old || !v || v === old) return renderProps(true);
      if ((x.sheet().drawings || []).some((d, i) => x.drawId(d, i) === v)) { x.toast(`이 탭에 이미 '${v}' 그림이 있습니다`); return renderProps(true); }
      drawEdit((d) => { d.id = v; }); S.drawSel = new Set([v]); x.markDrawings(); return;
    }
    if (k === "at") { const p = x.parseRef(t.value); if (!p) { x.toast("칸 주소를 적으세요(예: B3)"); return renderProps(true); } return drawEdit((d) => { d.at = x.key(p.r, p.c); }); }
    if (k === "alt") return drawEdit((d) => { if (t.value.trim()) d.alt = t.value.trim(); else delete d.alt; });
    if (shapeChange(k, t)) return;  // 도형 속성(채움 · 선 · 회전 · 모서리 · 그림자 · 글)
    const v = Math.round(+t.value); if (!isFinite(v)) return;
    if (k === "w" || k === "h") {
      const box = $("#sp-props"), lk = $("[data-d=lock]", box), w = +$("[data-d=w]", box).value, h = +$("[data-d=h]", box).value;
      return drawEdit((d) => {
        if (d.type === "shape" && (d.shape === "line" || d.shape === "arrow")) { d[k] = Math.max(0, v); if (!d.w && !d.h) d.w = 1; return; }  // 선 - 한쪽은 0 이어도 된다(둘 다 0 은 안 됨)
        if (lk && lk.checked) { if (w > 0) d.w = Math.max(8, Math.round(w)); if (h > 0) d.h = Math.max(8, Math.round(h)); } else if (v > 0) d[k] = Math.max(8, v);
      });
    }
    if (k === "dx" || k === "dy") return drawEdit((d) => { if (v) d[k] = v; else delete d[k]; });
  }
  function drawOrder(how) {
    const x = X(), ids = new Set(N().S.drawSel || []); if (!ids.size) return;
    x.mutate(() => {
      const sh = x.sheet(), all = (sh.drawings || []).map((d, i) => { if (ids.has(x.drawId(d, i)) && !d.id) d.id = x.drawId(d, i); return d; });
      const on = (d) => ids.has(x.drawId(d, 0));
      if (how === "front") sh.drawings = [...all.filter((d) => !on(d)), ...all.filter(on)];
      else if (how === "back") sh.drawings = [...all.filter(on), ...all.filter((d) => !on(d))];
      else if (how === "fwd") { for (let i = all.length - 2; i >= 0; i--) if (on(all[i]) && !on(all[i + 1])) [all[i], all[i + 1]] = [all[i + 1], all[i]]; sh.drawings = all; }
      else { for (let i = 1; i < all.length; i++) if (on(all[i]) && !on(all[i - 1])) [all[i], all[i - 1]] = [all[i - 1], all[i]]; sh.drawings = all; }
    });
    x.toast({ front: "맨 앞으로", back: "맨 뒤로", fwd: "앞으로", bwd: "뒤로" }[how] + " 옮겼습니다");
  }
  function drawAct(a) {
    const x = X(), S = N().S, list = selDraws(); if (!list.length) return;
    if (a === "del") return x.drawDelete();
    if (a === "req") { document.body.classList.remove("noside"); showTab("reqs"); $("#reqWhole").checked = false; $("#reqText").focus(); return; }
    if (a === "natural") {
      const im = $(`#draws .drw[data-did="${CSS.escape(list[0][0])}"]`);
      if (!im || !im.naturalWidth) return x.toast("그림 파일을 읽지 못했습니다");
      return drawEdit((d) => { d.w = im.naturalWidth; d.h = im.naturalHeight; });
    }
    if (a === "dup") {
      const sh = x.sheet(), have = new Set((sh.drawings || []).map(x.drawId)), out = [];
      x.mutate(() => {
        for (const [id, d] of list) { let n = 2, nid = `${id}-${n}`; while (have.has(nid)) nid = `${id}-${++n}`; have.add(nid); const c = { ...x.clone(d), id: nid, dx: (+d.dx || 0) + 12, dy: (+d.dy || 0) + 12 }; sh.drawings.push(c); out.push(nid); }
      });
      S.drawSel = new Set(out); x.markDrawings(); x.toast(`그림 ${out.length}개를 복제했습니다`);
    }
    if (a === "alt") { const v = prompt("대체 텍스트 - 그림 설명", list[0][1].alt || ""); if (v != null) drawEdit((d) => { if (v.trim()) d.alt = v.trim(); else delete d.alt; }); }
    if (a === "rename") {
      const v = prompt("그림 이름(id) - 요청 대상으로 쓰인다", list[0][0]); if (v == null || !v.trim() || v.trim() === list[0][0]) return;
      if ((x.sheet().drawings || []).some((d, i) => x.drawId(d, i) === v.trim())) return x.toast(`이 탭에 이미 '${v.trim()}' 그림이 있습니다`);
      drawEdit((d) => { d.id = v.trim(); }); S.drawSel = new Set([v.trim()]); x.markDrawings();
    }
  }
  /** 그림 오른쪽 클릭 메뉴 - 슬라이드 요소 메뉴(studio.js ctxMenu)와 같은 묶음 */
  function drawMenu(e) {
    const x = X(), list = selDraws(); if (!list.length) return;
    const one = list.length === 1, src = one ? x.assetUrl(list[0][1].src) : null;
    x.openMenu({ x: e.clientX, y: e.clientY }, [
      { h: one ? `${list[0][1].type === "shape" ? "도형" : "그림"} ${list[0][0]}` : `${new Set(list.map(([, d]) => d.type === "shape")).size > 1 ? "그림·도형" : list[0][1].type === "shape" ? "도형" : "그림"} ${list.length}개` },
      { label: "복제", act: () => drawAct("dup") },
      { label: one ? "지우기" : `지우기 (${list.length}개)`, key: "Delete", act: () => drawAct("del") }, "-",
      { label: "앞으로 가져오기", act: () => drawOrder("fwd") }, { label: "뒤로 보내기", act: () => drawOrder("bwd") },
      { label: "맨 앞으로", act: () => drawOrder("front") }, { label: "맨 뒤로", act: () => drawOrder("back") }, "-",
      ...(list.every(([, d]) => d.type === "shape") ? [] : [{ label: "원래 크기", disabled: !one || list[0][1].type === "shape", act: () => drawAct("natural") }]),  // 그림 전용 - 도형만 골랐으면 뺀다
      { label: "이름(id) 바꾸기…", disabled: !one, act: () => drawAct("rename") },
      ...(list.every(([, d]) => d.type === "shape") ? [] : [{ label: "대체 텍스트…", disabled: !one || list[0][1].type === "shape", act: () => drawAct("alt") }]),
      { label: "속성…", act: () => { document.body.classList.remove("noside"); showTab("props"); } }, "-",
      { label: one ? `이 ${list[0][1].type === "shape" ? "도형" : "그림"}에 요청 메모` : `고른 ${list.length}개에 요청 메모`, act: () => drawAct("req") },
      ...(src ? [{ label: "그림 새 탭에서 열기", act: () => window.open(src, "_blank") }] : []),
    ]);
  }

  // ---------------------------------------------------------------- 기록 · 변경 - 공용 nexa-side.js 에 넘기는 시트 고유의 일
  /** 기록의 문서로 바꾼다 - 실행 취소에 남기고, 저장은 원장에 action restore 로(확인·읽기·알림은 공용이 한다) */
  async function applyRestore(d, file) {
    const x = X(), S = N().S;
    if (!d || d.kind !== "sheet" || !Array.isArray(d.sheets) || !d.sheets.length) { x.toast("기록을 읽지 못했습니다(시트 문서가 아님)"); return false; }
    if (!Array.isArray(d.slides)) d.slides = [];
    d.sheets.forEach(x.normSheet);
    await x.setupVba(d);
    const tid = x.sheet().id;
    x.snapshot(); S.deck = d; S.struct = []; S.drawSel = null;
    S.ti = Math.max(0, d.sheets.findIndex((t) => t.id === tid));
    S.saveMeta = { action: "restore", note: file };
    x.afterChange();
    return true;
  }
  const restoreFrom = (file, label) => (SIDE ? SIDE.restoreFrom(file, label) : false);
  const loadChanges = (more) => SIDE && SIDE.loadChanges(more);
  const isCellId = (id) => /^[A-Z]{1,3}\d+$/.test(id);
  /** 표시할 변경을 탭마다 셀·그림으로 가른다 - {탭 id: {cells: Set, draws: Set}} (map = 공용 marked(): Map(탭 id → [바뀐 요소…])) */
  function marked(map) {
    const out = {};
    for (const [sid, els] of map || (SIDE ? SIDE.marked() : new Map())) {
      const m = (out[sid] = { cells: new Set(), draws: new Set() });
      for (const e of els) ((e.kinds || []).includes("그림") ? m.draws : m.cells).add(e.id);
    }
    return out;
  }
  function renderMarks(map) {
    const x = X(), S = N().S, box = $("#chgMarks"); if (!x || !S.deck || !box) return;
    const all = marked(map), m = all[x.sheet().id] || { cells: new Set(), draws: new Set() };
    let n = 0; for (const v of Object.values(all)) n += v.cells.size + v.draws.size;
    const c = $("#chgCnt"); if (c) { c.hidden = !n; c.textContent = n > 99 ? "99+" : String(n); c.title = `확인하지 않은 변경 - 셀·그림 ${n}개`; }
    // 칸마다 범위(병합이면 병합 전체, 같은 병합은 한 번) - 놓기는 placeMarks(선택 표시와 같은 좌표·틀 고정 규칙)
    const sh = x.sheet(), seen = new Set(), out = [];
    for (const k of m.cells) {
      if (out.length >= 800) break;
      const p = x.parseRef(k); if (!p || p.r >= x.G.rows || p.c >= x.G.cols || x.rowHidden(sh, p.r) || x.colHidden(sh, p.c)) continue;
      const g = x.mergeAt(sh, p.r, p.c) || { r1: p.r, c1: p.c, r2: p.r, c2: p.c }, id = x.rangeName(g);
      if (!seen.has(id)) { seen.add(id); out.push(g); }
    }
    P.marks = out; P.markTab = sh.id;
    box.innerHTML = out.map(() => `<div class="cm"></div>`).join("");
    placeMarks();
    $$("#draws .drw").forEach((im) => im.classList.toggle("chg", m.draws.has(im.dataset.did)));
  }
  /** 변경 표시 놓기 - 지금 격자 좌표(rectOf)로, 틀 고정 칸은 스크롤을 따라가고 스크롤 쪽은 고정 칸 밑으로 가린다(sheet.js placeQ 와 같다) */
  function placeMarks() {
    const x = X(), box = $("#chgMarks"); if (!x || !box || !P.marks) return;
    if (P.markTab !== x.sheet().id) return renderMarks();  // 탭이 바뀌었다 - 그 탭의 표시로
    [...box.children].forEach((el, i) => {
      const g = P.marks[i]; if (!g) return;
      const R = x.rectOf(g), p = x.paneOf(g.r1, g.c1), X0 = R.x + p.dx, Y0 = R.y + p.dy, w = R.w + 1, h = R.h + 1;
      const t = p.cy == null ? 0 : Math.max(0, p.cy - Y0), l = p.cx == null ? 0 : Math.max(0, p.cx - X0);
      Object.assign(el.style, { left: X0 + "px", top: Y0 + "px", width: w + "px", height: h + "px", clipPath: t || l ? `inset(${t}px 0 0 ${l}px)` : "", visibility: t >= h || l >= w ? "hidden" : "" });
    });
  }
  /** AI 가 바꾼 셀 초록 표시(sheet.js AI.hl) - 요청이 끝날 때 켜진다. 변경 탭에서도 확인(끄기)·되돌리기 */
  function aiBar() {
    const hl = X().ai.hl(); if (!hl) return "";
    const n = hl.cells.length, tabs = new Set(hl.cells.map((c) => c.tab)).size;
    return `<div class="chg-ai"><span class="org o-claude">AI</span><span>바꾼 셀 <b>${n}</b>개 초록 표시 중${tabs > 1 ? ` · ${tabs}탭` : ""} <span class="hint">요청 ${esc(hl.rid)}</span></span>
      <button class="chip sm" data-chg-aiok="1" title="AI 변경을 확인한 것으로 - 초록 표시를 끈다">확인</button><button class="chip sm" data-aiundo="${esc(hl.rid)}" title="그 뒤 아무도 고치지 않은 셀만 AI 전 값으로 (Ctrl+Z 로 다시)">되돌리기</button></div>`;
  }
  const aiRid = (g) => (g.origin === "claude" && g.actor && g.actor.request) || "";
  /** 묶음 머리의 [AI 보기] - 그 요청으로 AI 가 바꾼 셀을 초록으로 */
  function groupBtns(g) {
    if (!aiRid(g)) return "";
    const hl = X().ai.hl(), on2 = hl && hl.rid === aiRid(g);
    return `<button class="chip sm${on2 ? " on" : ""}" data-chg-ai="${esc(aiRid(g))}" title="이 요청으로 AI 가 바꾼 셀을 초록으로 ${on2 ? "그만 표시(확인)" : "표시"}">${on2 ? "AI 확인" : "AI 보기"}</button>`;
  }
  /** 변경 탭의 시트 고유 단추(AI 표시) - 처리했으면 true(공용이 더 보지 않는다). 바로 답한다(읽어 와야 하는 일은 뒤에서 이어 한다) */
  function chgClick(e) {
    const x = X(), t = e.target;
    if (t.closest("[data-chg-aiok]")) { x.ai.show(null, false); return true; }
    const au = t.closest("[data-aiundo]"); if (au) { x.ai.undo(au.dataset.aiundo); return true; }
    const ai = t.closest("[data-chg-ai]");
    if (ai) {  // 요청 하나로 AI 가 바꾼 셀(/api/reqdiff) 초록 표시 켜기·끄기
      const rid = ai.dataset.chgAi, hl = x.ai.hl();
      if (hl && hl.rid === rid) { x.ai.show(rid, false); return true; }
      x.ai.load(rid).then((D) => {
        if (!D || !D.found || !D.count) { x.toast("이 요청으로 바뀐 셀을 찾지 못했습니다(백업이 지워졌거나 셀이 아닌 변경)"); return; }
        x.ai.show(rid, true);
      });
      return true;
    }
    return false;
  }
  /** 변경 항목을 눌렀을 때 - 그 탭으로, 셀이면 그 칸 · 그림이면 그 그림 */
  function gotoChange(sid, id) {
    const x = X(), S = N().S;
    const i = S.deck.sheets.findIndex((s) => s.id === sid); if (i < 0) { x.toast("그 탭이 지금은 없습니다"); return; }
    if (i !== S.ti) x.switchTab(i);
    if (id && isCellId(id)) { const p = x.parseRef(id); if (p) { S.drawSel = null; x.markDrawings(); x.selectCell(p.r, p.c); x.scrollIntoView(p.r, p.c); } }
    else if (id) { if ((x.sheet().drawings || []).some((d, j) => x.drawId(d, j) === id)) { x.drawPick(id, false); const im = $(`#draws .drw[data-did="${CSS.escape(id)}"]`); if (im) im.scrollIntoView({ block: "nearest", inline: "nearest" }); } else x.toast("그 그림이 지금은 없습니다"); }
  }

  // ---------------------------------------------------------------- 시작·훅
  function init() {
    const x = X(); if (!x || !window.NexaSide) return;
    SIDE = NexaSide.mount({
      api: x.api, toast: x.toast, LS: x.LS, prefix: "sheet", tab: x.TAB, id: () => N().S.id, title: () => N().S.deck.title || N().S.id, ready: () => !!(N() && N().S.deck),
      tabs: "#sideTabs", first: "reqs", unit: "탭", what: "셀·그림", how: "격자에 파란 점선", skip: ["sheets"],
      goto: gotoChange, marks: renderMarks, restore: applyRestore, onTab: (t) => { if (t === "props") renderProps(true); },
      bar: aiBar, groupBtns, click: chgClick,
      onSeen: () => { if (x.ai.hl()) x.ai.show(null, false); },  // 확인함 - AI 변경 초록 표시도 끈다
      onOff: (off) => { if (off && x.ai.hl()) x.ai.show(null, false); },
      onHide: (g) => { const hl = x.ai.hl(); if (hl && hl.rid === aiRid(g)) x.ai.show(null, false); },
    });
    P = Object.assign(SIDE.P, { pend: P.pend, marks: P.marks, markTab: P.markTab });
    const pp = $("#sp-props");
    pp.addEventListener("input", onPropsInput);
    pp.addEventListener("change", onPropsChange);
    pp.addEventListener("click", onPropsClick);
    pp.addEventListener("keydown", (e) => { e.stopPropagation(); if (e.key === "Enter" && e.target.tagName === "INPUT") { e.preventDefault(); e.target.blur(); } if (e.key === "Escape") { e.target.blur(); renderProps(true); x.focusGrid(); } });
    pp.addEventListener("focusout", () => setTimeout(() => { if (P.pend && !pp.contains(document.activeElement)) renderProps(); }, 0));
    SIDE.start();  // 기억해 둔 탭으로 + 원장 첫 읽기
  }
  let started = false;
  window.NexaSheetSide = {
    showTab, drawMenu, get P() { return P; }, renderProps, loadChanges, restoreFrom,
    onPlace() { if (started) placeMarks(); },
    onAi() { if (started && SIDE) SIDE.renderChanges(); },
    onSel() { if (!started) return; renderProps(); const m = marked(), x = X(), cur = m[x.sheet().id]; $$("#draws .drw").forEach((im) => im.classList.toggle("chg", !!(cur && cur.draws.has(im.dataset.did)))); },
    onRender() {
      if (!started && X() && N().S.deck) { started = true; init(); }
      if (!started) return;
      renderProps(); renderMarks();
    },
    onVersion(v) { if (started && SIDE) SIDE.onVersion(v); },
  };
})();
