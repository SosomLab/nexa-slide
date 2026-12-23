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
  // 그림 원본 크기 · 배율 - '비율 고정'(🔗 · 그림 기본 켬 · 도형 · 차트 기본 끔)은 공용 기억(NexaShape.lockOn - 이 브라우저 · 편집기 · 종류별 · 문서에 저장하지 않는다) · 원본을 모르는 옛 그림은 파일을 한 번 읽어 둔다(src → {nw, nh} | "load" | "fail")
  const lockKind = (d) => (d.type === "chart" ? "chart" : d.type === "shape" ? "shape" : "image"), LOCK = (d) => NexaShape.lockOn("sheet", lockKind(d));
  const NAT = new Map();
  /** 그림의 원래 px { nw, nh } | null - 모형의 nw · nh → 격자에 그린 img → 읽어 둔 것 순. 모르면 파일을 읽기 시작하고(다 읽으면 패널을 다시 그린다) null */
  function natOf(id, d) {
    if (+d.nw > 0 && +d.nh > 0) return { nw: +d.nw, nh: +d.nh };
    const el = $(`#draws .drw[data-did="${CSS.escape(String(id))}"]`), im = el && (el.tagName === "IMG" ? el : el.querySelector("img"));  // 잘린 그림은 상자(div.drw) 안의 img
    if (im && im.naturalWidth > 0 && im.naturalHeight > 0) return { nw: im.naturalWidth, nh: im.naturalHeight };
    const src = d.src || "", got = NAT.get(src);
    if (got && typeof got === "object") return got;
    if (!got && src) {
      NAT.set(src, "load");
      const pic = new Image();
      pic.onload = () => { NAT.set(src, pic.naturalWidth > 0 && pic.naturalHeight > 0 ? { nw: pic.naturalWidth, nh: pic.naturalHeight } : "fail"); renderProps(); };
      pic.onerror = () => { NAT.set(src, "fail"); renderProps(); };
      pic.src = X().assetUrl(src) || "";
    }
    return null;
  }
  /** 배율 칸 두 개의 숫자 칸을 지금 크기 칸(w × h) 값에 맞춘다 - 크기를 치는 동안(값은 change 때 저장) */
  function scaleSync(box, d, base) {
    const s = NexaObjects.scaleOf(+$("[data-d=w]", box).value || +d.w, +$("[data-d=h]", box).value || +d.h, base); if (!s) return;
    for (const [k, v] of [["psx", s.x], ["psy", s.y]]) { const sel = $(`select[data-d=${k}]`, box), inp = sel && sel.closest(".nx-size") && sel.closest(".nx-size").querySelector(".nx-size-in"); if (inp) inp.value = String(v); }
  }
  const selDraws = () => { const x = X(), S = N().S, sh = x.sheet(); if (!S.drawSel || !S.drawSel.size) return []; return (sh.drawings || []).map((d, i) => [x.drawId(d, i), d, i]).filter(([id]) => S.drawSel.has(id)); };
  function renderProps(force) {
    if (P.tab !== "props" || !N() || !N().S.deck) return;
    const box = $("#sp-props"), a = document.activeElement, inBox = !!a && box.contains(a);
    if (!force && inBox && typingIn(a)) { P.pend = true; return; }  // 글 칸을 고치는 중 - 칸을 떠날 때 다시 그린다(단추 · 체크를 눌러 바뀐 값은 바로 - 전에는 단추에 남은 초점 때문에 '원래 크기' 뒤 배율 칸이 옛 값으로 남았다)
    P.pend = false;
    const fk = inBox && !typingIn(a) ? focusKey(a) : null;  // 누른 단추 · 체크 - 다시 그린 뒤 같은 것으로 초점을 돌려준다(키보드 사용자)
    const ds = selDraws();
    box.innerHTML = ds.length ? drawPropsHtml() : cellPropsHtml();
    if (ds.length && ds.every(([, d]) => d.locked)) NexaShape.lockPanel(box.querySelector("[data-dsec]"), true);  // 잠긴 개체 - 자물쇠 단추만 남기고 칸을 끈다(0.26.58 · 세 편집기 같다)
    const pv = $("[data-p=prev]", box); if (pv) fmtPrev();
    if (fk) { const b = $(fk, box); if (b) b.focus({ preventScroll: true }); }
  }
  /** 글을 넣는 칸인가 - 글 입력 · 글 상자 · 목록 · 색 · 범위 칸 · contenteditable(체크 · 라디오 · 단추 꼴 input 은 아니다). 이 칸에 초점이 있을 때만 패널 다시 그리기를 미룬다 */
  function typingIn(el) {
    if (!el || !el.tagName) return false;
    if (el.isContentEditable || el.tagName === "TEXTAREA" || el.tagName === "SELECT") return true;
    return el.tagName === "INPUT" && !/^(checkbox|radio|button|submit|reset)$/i.test(el.type || "");
  }
  /** 다시 그린 패널에서 같은 단추 · 체크를 찾을 선택자 - 태그 + 모든 data-* 값(data-da="natural" · data-z · data-t · data-a + data-v · data-ns + data-v …) · data-* 가 없으면 null */
  function focusKey(el) {
    const ks = Object.keys(el.dataset || {}); if (!ks.length) return null;
    return el.tagName.toLowerCase() + ks.map((k) => `[data-${k.replace(/[A-Z]/g, (m) => "-" + m.toLowerCase())}="${CSS.escape(el.dataset[k])}"]`).join("");
  }
  function cellPropsHtml() {
    const x = X(), S = N().S, sh = x.sheet(), g = x.clampRange(S.sel), k = x.key(S.cur.r, S.cur.c), o = N().effCell(sh.cells[k]), raw = x.cellObj(sh, k);
    const opt = (v, cur, label) => `<option value="${esc(v)}"${v === (cur || "") ? " selected" : ""}>${esc(label)}</option>`;
    const known = x.FMTS.some(([f]) => f === (o.fmt || ""));
    // 고른 범위의 값이 서로 다르면 '섞임'(커서 칸 값을 보이지 않는다 - 페이지 표 칸과 같은 표시 · DP-P69). 넣는 길은 그대로(범위 전부). 판정은 sheet.js selMix(위 도구줄과 공용 - 범위가 크면 판정하지 않고 전처럼 커서 칸 값 · 합친 칸에 가려진 칸 제외)
    const mixed = x.selMix(), mixOpt = '<option value="__mix" selected disabled hidden>섞임</option>', mixTag = (keys) => { const m = keys.filter(mixed); return m.length ? ` <span class="hint" data-mixed="${m.join(" ")}">섞임</span>` : ""; };
    const tog = (t, html, title) => `<button data-t="${t}" class="${o[t] && !mixed(t) ? "on" : ""}" title="${title}">${html}</button>`;
    const seg = (a, list) => list.map(([v, l]) => `<button data-a="${a}" data-v="${v}" class="${(o[a] || "") === v && !mixed(a) ? "on" : ""}">${l}</button>`).join("");
    const hex = (c, d) => (/^#[0-9a-f]{6}$/i.test(c || "") ? c : d);
    const cols = g.c1 === g.c2 ? x.colName(g.c1) : `${x.colName(g.c1)}~${x.colName(g.c2)}`, rows = g.r1 === g.r2 ? `${g.r1 + 1}` : `${g.r1 + 1}~${g.r2 + 1}`;
    const cw = (sh.cols && sh.cols[x.colName(S.cur.c)]) || "", rh = (sh.rows && sh.rows[String(S.cur.r + 1)]) || "";
    const sizes = NexaFormat.SIZES, cs = +(o.size || x.defSize());
    return `<div class="sec"><h3>셀 <span class="hint">${esc(sh.name)}!${esc(x.rangeName(g))}</span></h3><div class="pp">
        <label>값·수식</label><input type="text" data-p="input" value="${esc(x.rawText(sh, k))}" title="${esc(k)} - Enter 로 넣기(= 로 시작하면 수식)" spellcheck="false">
        <label>표시 형식</label><div class="two"><select data-p="fmtp"${mixed("fmt") ? ' data-mixed="fmt"' : ""}>${mixed("fmt") ? mixOpt : ""}${x.FMTS.map(([f, l]) => opt(f, mixed("fmt") ? "__mix" : known ? o.fmt : "__", l)).join("")}<option value="__"${known || mixed("fmt") ? "" : " selected"}>직접 입력</option></select><input type="text" data-p="fmt" value="${mixed("fmt") ? "" : esc(o.fmt || "")}" placeholder="${mixed("fmt") ? "섞임" : "#,##0.00"}" spellcheck="false"></div>
        <label></label><div class="hint" data-p="prev"></div></div></div>
      <div class="sec"><h3>글꼴</h3><div class="pp">
        <label>꾸밈${mixTag(["b", "i", "u", "strike"])}</label><div class="pseg">${tog("b", "<b>가</b>", "굵게 (Ctrl+B)")}${tog("i", "<i>가</i>", "기울임 (Ctrl+I)")}${tog("u", "<u>가</u>", "밑줄 (Ctrl+U)")}${tog("strike", "<s>가</s>", "취소선 (Ctrl+5)")}</div>
        <label>크기</label><div>${NexaFormat.sizeHtml({ attr: `data-p="size"${mixed("size") ? ' data-mixed="size"' : ""}`, list: sizes, value: mixed("size") ? "" : cs, first: mixed("size") ? "섞임" : "", title: "글자 크기(pt)", unit: "pt" })}</div>
        <label>글자색</label><div class="pclr"><input type="color" data-p="color" value="${esc(hex(o.color, "#000000"))}"><button type="button" class="chip sm" data-colorpick-p="1" title="다른 색 고르기(표준 색 · 직접 고르기)">색…</button><span class="hint"${mixed("color") ? ' data-mixed="color"' : ""}>${mixed("color") ? "섞임" : o.color ? esc(o.color) : "기본"}</span><span style="flex:1"></span><button class="chip sm" data-clr="color"${raw.color ? "" : " disabled"}>기본으로</button></div>
        <label>채우기</label><div class="pclr"><input type="color" data-p="fill" value="${esc(hex(o.fill, "#FFFFFF"))}"><button type="button" class="chip sm" data-colorpick-p="1" title="다른 색 고르기(표준 색 · 직접 고르기)">색…</button><span class="hint"${mixed("fill") ? ' data-mixed="fill"' : ""}>${mixed("fill") ? "섞임" : o.fill ? esc(o.fill) : "없음"}</span><span style="flex:1"></span><button class="chip sm" data-clr="fill"${raw.fill ? "" : " disabled"}>없음</button></div></div></div>
      <div class="sec"><h3>맞춤</h3><div class="pp">
        <label>가로${mixTag(["align"])}</label><div class="pseg">${seg("align", [["", "일반"], ["left", "왼쪽"], ["center", "가운데"], ["right", "오른쪽"]])}</div>
        <label>세로${mixTag(["valign"])}</label><div class="pseg">${seg("valign", [["", "아래"], ["middle", "가운데"], ["top", "위"]])}</div>
        <label>줄바꿈${mixTag(["wrap"])}</label><label style="color:inherit"><input type="checkbox" data-p="wrap"${o.wrap && !mixed("wrap") ? " checked" : ""}> 칸 너비에서 줄을 바꾼다</label></div></div>
      <div class="sec"><h3>메모 <span class="hint">${esc(k)}</span></h3><div class="pp" style="grid-template-columns:1fr">${raw.cm ? `<div class="hint">이 칸에는 댓글이 있습니다 - 메모와 댓글은 한 칸에 함께 둘 수 없습니다(댓글 탭)</div>` : `<textarea data-p="note" placeholder="메모 없음 - 적으면 칸 오른쪽 위에 빨간 삼각형">${esc(raw.note || "")}</textarea>`}</div></div>
      <div class="sec"><h3>크기 <span class="hint">열 ${esc(cols)} · 행 ${esc(rows)}</span></h3><div class="pp">
        <label>열 너비</label><div class="two"><input type="number" min="0" data-p="colw" value="${esc(cw)}" placeholder="기본"><span>px</span></div>
        <label>행 높이</label><div class="two"><input type="number" min="0" data-p="rowh" value="${esc(rh)}" placeholder="기본"><span>px</span></div></div></div>
      <div class="sec"><h3>탭 <span class="hint">${esc(sh.name)}</span></h3><div class="pp">
        <label>눈금선</label><label style="color:inherit"><input type="checkbox" data-p="grid"${(sh.grid !== undefined ? sh.grid !== false : true) ? " checked" : ""}> 보이기</label>
        <label>틀 고정</label><span class="hint">${sh.freeze ? esc(sh.freeze) + " 왼쪽 위" : "없음"}</span>
        <label>그림</label><span class="hint">${(sh.drawings || []).length}개 - 누르면 고른다</span></div></div>`;
  }
  /** 여럿 고른 것이 모양 칸을 같이 쓸 수 있나 - 모두 도형이고 같은 무리(닫힌 도형끼리 / 선·화살표끼리). 그러면 채움 · 선 · 그림자 칸을 보이고 모두에 적용한다(DP-P73) */
  function shapeGroup(list) {
    const lined = (d) => d.shape === "line" || d.shape === "arrow";
    return list.length > 1 && list.every(([, d]) => d.type === "shape" && lined(d) === lined(list[0][1]));
  }
  function drawPropsHtml() {
    const x = X(), list = selDraws(), S = N().S;
    // 순서 = 공용 그림 단추 4개(NexaShape.orderRow - 세 편집기 같은 그림 · 풍선말 · 단축키 · 이미 맨 앞 · 맨 뒤면 끔). 선택자는 그대로 data-z
    // 그 바로 아래 맞춤 줄(NexaShape.alignRow · 0.26.57) - 순서를 넣는 자리(<label>순서</label>${ord})가 그대로 맞춤 이름표와 단추 줄까지 받는다. 실행 = x.drawAlign(단추 data-nal)
    const ord = NexaShape.orderRow({ bare: true, attr: (h) => `data-z="${h}"`, can: NexaShape.orderCan((x.sheet().drawings || []).map((d, i) => !!(S.drawSel && S.drawSel.has(x.drawId(d, i))))) }) + NexaShape.alignRow(x.sheetAlignOpt());
    if (list.length > 1) {
      const same = (k) => (list.every(([, d]) => d[k] === list[0][1][k]) ? list[0][1][k] : "");
      const kw = (d) => ({ shape: "도형", chart: "차트" }[d.type] || "그림"), ws = new Set(list.map(([, d]) => kw(d))), word = ws.size > 1 ? "개체" : [...ws][0];
      return `<div class="sec" data-dsec="1"><h3>${word} ${list.length}개${NexaShape.lockBtn(list.every(([, d]) => !!d.locked))}</h3><div class="hint" style="margin-bottom:8px">${list.map(([id]) => `<code>${esc(id)}</code>`).join(" · ")}</div><div class="pp">
          ${NexaShape.sizeRows({ w: same("w"), h: same("h") }, { unit: "px", ed: "sheet", lock: null, min: 8, attr: (k) => `data-d="${k}"`, mixed: ["w", "h"].filter((k) => same(k) === "") })}
          <label>순서</label>${ord}
          ${((t) => NexaShape.rotRow(t[0] || list[0][1], { disabled: !t.length, mixed: t.length > 1 && t.some((d) => (+d.rot || 0) !== (+t[0].rot || 0)) }))(list.map(([, d]) => d).filter(NexaShape.canTurn))}
          ${shapeGroup(list) ? NexaShape.rows(list[0][1], { unit: "px", no: ["rot", "radius", "falpha", "lalpha"], mixed: NexaShape.mixedOf(list.map(([, d]) => d)) }) : ""}</div>
        <div class="row" style="margin-top:10px;gap:6px;flex-wrap:wrap"><button class="chip sm" data-da="req">고른 ${list.length}개에 요청</button><span style="flex:1"></span><button class="chip sm" data-da="del">지우기</button></div></div>`;
    }
    const [id, d] = list[0];
    if (d.type === "shape") return shapePropsHtml(id, d, ord);
    if (d.type === "chart" && window.NexaSheetChart) return NexaSheetChart.propsHtml(id, d, ord);  // 차트 - 슬라이드 차트 속성과 같은 항목(sheetchart.js)
    // 크기 묶음 = 공용(NexaShape.sizeRows - 세 편집기 같은 꼴): 크기 가로 🔗 세로 · 크기 배율(%) · 원본 크기 [원래 크기]. 기준 = 자른 뒤 원래 크기(NexaObjects.naturalSize - '원래 크기' = 배율 100%) · 원본을 아직 모르면 '원본 크기 확인 중'
    const nat = natOf(id, d), failed = !nat && NAT.get(d.src || "") === "fail";
    // 칸 차례(세 편집기 같은 기준 - 0.26.56): 머리 → 위치 → 크기 묶음 → 순서 → 모양(테두리) → 그림(효과 · 자르기 · 투명도) → 그림자 → 대체 텍스트
    return `<div class="sec" data-dsec="1"><h3>그림 <span class="hint">${esc(id)}</span>${NexaShape.lockBtn(!!d.locked)}</h3><img class="pthumb" src="${esc(x.assetUrl(d.src) || "")}" alt=""><div class="pp">
        <label>이름(id)</label><input type="text" data-d="id" value="${esc(id)}" spellcheck="false" title="요청 대상 id - 탭 안에서 겹치지 않게">
        <label>파일</label><code title="${esc(d.src || "")}" style="overflow:hidden;text-overflow:ellipsis;white-space:nowrap">${esc(d.src || "")}</code>
        <label>고정 칸</label><input type="text" data-d="at" value="${esc(d.at || "A1")}" spellcheck="false" title="그림 왼쪽 위가 붙는 칸">
        <label>칸 안 위치</label><div class="two"><input type="number" data-d="dx" value="${esc(+d.dx || 0)}" title="가로 px"><span>,</span><input type="number" data-d="dy" value="${esc(+d.dy || 0)}" title="세로 px"></div>
        ${NexaShape.sizeRows({ w: +d.w || 120, h: +d.h || 60, crop: d.crop }, { unit: "px", ed: "sheet", kind: "image", lock: LOCK(d), min: 8, attr: (k) => `data-d="${k}"`, picture: true, nat, natFail: failed, naturalAttr: 'data-da="natural"' })}
        <label>순서</label>${ord}
        ${NexaShape.rotRow(d, { disabled: !NexaShape.canTurn(d) })}
        ${NexaShape.rows(d, { kind: "image", only: ["border"] })}${NexaShape.rows(d, { kind: "image", only: ["effect", "tone", "crop", "opacity"] })}${NexaShape.rows(d, { kind: "image", only: ["shadow"] })}
        <label>대체 텍스트</label><input type="text" data-d="alt" value="${esc(d.alt || "")}" placeholder="그림 설명(엑셀 대체 텍스트)">
        ${NexaShape.linkRow(d, { placeholder: "https://… · #탭!A1 · #A1", title: "누르면 이동하는 주소 또는 문서 안 칸(#탭!A1 · #A1 · #이름 - 칸 링크와 같은 표기) - 편집 중에는 Ctrl+클릭 또는 [열기] · XLSX 도 같은 링크" })}</div>
      <div class="row" style="margin-top:10px;gap:6px;flex-wrap:wrap"><button class="chip sm" data-da="dup">복제</button><button class="chip sm" data-da="req">이 그림에 요청</button><span style="flex:1"></span><button class="chip sm" data-da="del">지우기</button></div></div>`;
  }
  /** 도형 한 개의 속성 - 페이지 도형 속성과 같은 항목(채움 · 선 · 굵기 · 회전 · 모서리 · 그림자 · 투명도)에 글 */
  function shapePropsHtml(id, d, ord) {
    const lined = d.shape === "line" || d.shape === "arrow";  // 선·화살표 - 채움 · 회전 · 모서리 · 그림자 · 글 없음(기울기는 크기와 뒤집기로)
    const sel = (k, list, now) => `<select data-d="${k}">${list.map(([v, l]) => `<option value="${v}"${v === now ? " selected" : ""}>${l}</option>`).join("")}</select>`;
    return `<div class="sec" data-dsec="1"><h3>도형 <span class="hint">${esc(id)}</span>${NexaShape.lockBtn(!!d.locked)}</h3><div class="pp">
        <label>이름(id)</label><input type="text" data-d="id" value="${esc(id)}" spellcheck="false" title="요청 대상 id - 탭 안에서 겹치지 않게">
        <label>모양</label>${sel("shape", NexaShape.kindList("sheet", lined ? "line" : "closed"), d.shape || "rect")}
        <label>고정 칸</label><input type="text" data-d="at" value="${esc(d.at || "A1")}" spellcheck="false" title="도형 왼쪽 위가 붙는 칸">
        <label>칸 안 위치</label><div class="two"><input type="number" data-d="dx" value="${esc(+d.dx || 0)}" title="가로 px"><span>,</span><input type="number" data-d="dy" value="${esc(+d.dy || 0)}" title="세로 px"></div>
        ${NexaShape.sizeRows({ w: lined ? +d.w || 0 : +d.w || 120, h: lined ? +d.h || 0 : +d.h || 60 }, { unit: "px", ed: "sheet", kind: "shape", lock: lined ? null : LOCK(d), min: lined ? 0 : 8, label: lined ? "가로 × 세로" : "크기", attr: (k) => `data-d="${k}"` })}
        <label>순서</label>${ord}
        ${lined ? `<label>기울기</label><label style="color:inherit"><input type="checkbox" data-d="flip"${d.flip ? " checked" : ""}> 뒤집기(↗)</label>` : ""}
        ${lined ? "" : NexaShape.rotRow(d, { disabled: !NexaShape.canTurn(d) })}${NexaShape.rows(d, { unit: "px", no: ["rot"] })}
        ${lined ? "" : `<label>글</label><textarea data-d="text" rows="2" placeholder="도형 안의 글(가운데)">${esc(d.text || "")}</textarea>`}
        ${lined ? "" : NexaShape.linkRow(d, { placeholder: "https://… · #탭!A1 · #A1", title: "누르면 이동하는 주소 또는 문서 안 칸(#탭!A1 · #A1 · #이름 - 칸 링크와 같은 표기) - 편집 중에는 Ctrl+클릭 또는 [열기] · XLSX 도 같은 링크" })}</div>
      <div class="row" style="margin-top:10px;gap:6px;flex-wrap:wrap"><button class="chip sm" data-da="dup">복제</button><button class="chip sm" data-da="req">이 도형에 요청</button><span style="flex:1"></span><button class="chip sm" data-da="del">지우기</button></div></div>`;
  }
  /** 도형 속성 칸 → 모형. 처리했으면 true(drawChange 가 여기서 끝낸다) */
  function shapeChange(k, t) {
    if (k === "shape") {  // 닫힌 도형끼리 · 선끼리만 바꾼다(필드가 다르다) - 규칙은 공용(NexaShape.swapShape: 타원이면 radius · 화살표가 아니면 head 를 지운다 - sheet_doc 검사)
      drawEdit((d) => { const n = NexaShape.swapShape(d, t.value); if (n === d) return; for (const x of Object.keys(d)) delete d[x]; Object.assign(d, n); });
      return true;
    }
    if (k === "flip") { drawEdit((d) => { if (t.checked) d.flip = true; else delete d.flip; }); return true; }
    if (k === "text") { drawEdit((d) => { if (t.value.trim()) d.text = t.value; else delete d.text; }); return true; }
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
      if (d && $("select[data-d=psx]", $("#sp-props"))) { const nat = natOf(d[0], d[1]), base = nat && NexaObjects.naturalSize(nat.nw, nat.nh, d[1].crop); if (base) scaleSync($("#sp-props"), d[1], base); }  // 배율 칸도 따라 보인다(그림 하나)
    }
  }
  function onPropsChange(e) {
    const t = e.target, x = X(), S = N().S, p = t.dataset.p, dk = t.dataset.d;
    if (p === "input") { const k = x.key(S.cur.r, S.cur.c); x.mutate(() => { const sh = x.sheet(); N().setInput(sh, k, t.value); x.growSize(sh, S.cur.r, S.cur.c); }); return; }
    if (p === "fmt") return setPatch({ fmt: t.value.trim() || undefined });
    if (p === "size") { if (!(+t.value > 0)) return; return setPatch({ size: +t.value === x.defSize() ? undefined : +t.value }); }  // 공용 크기 칸(pt) - 섞임의 빈 값은 그대로 둔다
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
    if (b.dataset.t) return setPatch({ [b.dataset.t]: x.toggleOn(b.dataset.t) ? true : undefined });  // 엑셀과 같게 - 하나라도 꺼져 있으면 켠다(도구줄·단축키와 같은 판정)
    if (b.dataset.a !== undefined) return setPatch({ [b.dataset.a]: b.dataset.v || undefined });
    if (b.dataset.clr) return setPatch({ [b.dataset.clr]: undefined });
    if (b.dataset.colorpickP && window.NexaColor) {  // 공용 색 고르기 창(도구줄의 글자색·배경과 같은 창) - 고른 값은 옆의 색 칸을 고친 것과 같은 길로
      const inp = b.parentNode.querySelector("input[type=color][data-p]"); if (!inp) return;
      return NexaColor.open(b, { value: inp.value, groups: N().colorGroups ? N().colorGroups() : {}, lastKey: { color: "text", fill: "cell" }[inp.dataset.p], noneLabel: inp.dataset.p === "color" ? "색 없음(기본)" : "없음", onPick: (v) => { if (!inp.isConnected) return; if (!v) return setPatch({ [inp.dataset.p]: undefined }); inp.value = v; inp.dispatchEvent(new Event("change", { bubbles: true })); inp.dispatchEvent(new Event("input", { bubbles: true })); } });
    }
    if (b.dataset.nxLockb) return x.drawLock();  // 자물쇠 단추(패널 머리 오른쪽 - 고른 것 모두)
    if (b.dataset.z) return drawOrder(b.dataset.z);
    if (b.dataset.nal) return x.drawAlign(b.dataset.nal);  // 맞춤 줄 - 메뉴 '맞춤 ›' · 기능 찾기와 같은 함수
    if (b.dataset.da) return drawAct(b.dataset.da);
  }
  // ---------------------------------------------------------------- 그림 고치기
  /** 고른 그림마다 fn(d) - 고친 그림은 id 를 남긴다(요청 대상이 그대로이게) */
  function drawEdit(fn) {
    const x = X(), ids = new Set(N().S.drawSel || []);
    x.mutate(() => {
      const sh = x.sheet(); (sh.drawings || []).forEach((d, i) => { const id = x.drawId(d, i); if (!ids.has(id) || d.locked) return; if (!d.id) d.id = id; fn(d); });  // 잠긴 개체는 고치지 않는다(0.26.58)
      if (x.growDraws) x.growDraws(sh, ids);  // 크기 · 배율 · 고정 칸 · 칸 안 위치 · 원래 크기 · 자르기로 끝이 격자 밖이면 행 · 열을 늘린다(같은 실행 취소)
    });
  }
  function drawChange(k, t) {
    const x = X(), S = N().S;
    if (k === "lock") return;
    if (selDraws().length && selDraws().every(([, d]) => d.locked)) { x.toast("잠긴 개체입니다 - 잠금을 풀어야 고칠 수 있습니다"); return renderProps(true); }  // 칸은 꺼 두지만 다른 길로 와도  // 옵션 - 공용 NexaShape.bindSize(lockOnly)가 이 브라우저에 기억한다(패널을 다시 그려도 남는다 · 문서에는 저장하지 않는다)
    if (k === "psx" || k === "psy") {  // 배율(원본 대비 % - 자른 뒤 기준) → 크기. 비율 고정이면 두 쪽 같은 % · 아니면 바꾼 쪽만. 원본을 처음 알았으면 nw · nh 도 남긴다
      const [id, d] = selDraws()[0] || []; if (!d || t.value === "") return renderProps(true);
      const nat = natOf(id, d), base = nat && NexaObjects.naturalSize(nat.nw, nat.nh, d.crop);
      if (!base) { x.toast("그림 파일을 아직 읽지 못했습니다 - 잠시 뒤 다시 해 주세요"); return renderProps(true); }
      const lk = $("[data-d=lock]", $("#sp-props")), n = NexaObjects.sizeAtScale({ w: +d.w || 120, h: +d.h || 60 }, base, k === "psx" ? "x" : "y", +t.value, lk ? lk.checked : LOCK(d), { min: 8 });
      if (!n || (n.w === +d.w && n.h === +d.h && +d.nw > 0 && +d.nh > 0)) return renderProps(true);  // 바뀌는 것이 없으면 실행 취소 단계를 만들지 않는다
      const typing = !!(document.activeElement && document.activeElement.classList && document.activeElement.classList.contains("nx-size-in") && $("#sp-props").contains(document.activeElement));
      drawEdit((o) => { o.w = n.w; o.h = n.h; if (!(+o.nw > 0 && +o.nh > 0)) { o.nw = nat.nw; o.nh = nat.nh; } });
      if (typing) {  // 배율 칸에서 Enter - 크기 칸 · 다른 배율 칸을 바로 새 값으로(패널은 고치는 중이면 다시 그리기를 미룬다) · 초점은 같은 칸에
        renderProps(true);
        const s2 = $(`select[data-d=${k}]`, $("#sp-props")), i2 = s2 && s2.closest(".nx-size") && s2.closest(".nx-size").querySelector(".nx-size-in"); if (i2) { i2.focus(); i2.select(); }
      }
      return;
    }
    if (k === "id") {
      const v = t.value.trim(), [old] = selDraws()[0] || []; if (!old || !v || v === old) return renderProps(true);
      if ((x.sheet().drawings || []).some((d, i) => x.drawId(d, i) === v)) { x.toast(`이 탭에 이미 '${v}' 그림이 있습니다`); return renderProps(true); }
      drawEdit((d) => { d.id = v; }); S.drawSel = new Set([v]); x.markDrawings(); return;
    }
    if (k === "at") { const p = x.parseRef(t.value); if (!p) { x.toast("칸 주소를 적으세요(예: B3)"); return renderProps(true); } return drawEdit((d) => { d.at = x.key(p.r, p.c); }); }
    if (k === "alt") return drawEdit((d) => { if (t.value.trim()) d.alt = t.value.trim(); else delete d.alt; });
    if (window.NexaSheetChart && NexaSheetChart.change(k, t, drawEdit)) return;  // 차트 속성(data-d="c-…" - sheetchart.js)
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
    const x = X(), ids = new Set([...(N().S.drawSel || [])].filter((id) => !x.drawLocked(id))); if (!ids.size) return;  // 잠긴 것은 빼고(슬라이드 · 페이지와 같다)
    // 계산은 공용(nexa-objects.js) - 바뀌는 것이 없으면(이미 맨 앞 · 맨 뒤) 아무것도 하지 않는다: 알림 · 실행 취소 단계 없음(페이지 개체와 같다)
    const ord = NexaObjects.reorder((x.sheet().drawings || []).map((d, i) => ids.has(x.drawId(d, i))), how); if (!ord) return;
    x.mutate(() => {
      const sh = x.sheet(), all = (sh.drawings || []).map((d, i) => { if (ids.has(x.drawId(d, i)) && !d.id) d.id = x.drawId(d, i); return d; });
      sh.drawings = ord.map((i) => all[i]);
    });
    x.toast({ front: "맨 앞으로", back: "맨 뒤로", fwd: "앞으로", bwd: "뒤로" }[how] + " 옮겼습니다");
  }
  async function drawAct(a) {
    const x = X(), S = N().S, list = selDraws(); if (!list.length) return;
    const d0 = S.deck, same = () => S.deck === d0 || (x.toast("그 사이 문서가 밖에서 바뀌어 그만두었습니다 - 다시 해 주세요", 4000), false);  // 물음(공용 대화 상자)이 떠 있는 사이 다시 읽었으면 그만둔다
    if (a === "del") return x.drawDelete();
    if (window.NexaSheetChart && NexaSheetChart.act(a, drawEdit)) return;  // 차트 단추(행/열 바꾸기 · 고른 범위 - sheetchart.js)
    if (a === "req") { document.body.classList.remove("noside"); showTab("reqs"); $("#reqWhole").checked = false; $("#reqText").focus(); return; }
    if (a === "natural") {
      const nat = natOf(list[0][0], list[0][1]);  // 원래 px - 모형의 nw · nh → 그린 img → 읽어 둔 것(배율 칸과 같은 기준 = 배율 100%)
      if (!nat) return x.toast("그림 파일을 읽지 못했습니다");
      // 잘린 그림 = 남은 부분의 원래 크기(원본 × 남는 비율 - 보이는 부분의 비율이 원본과 같아진다) · 자르기가 없으면 전과 같다. 계산은 공용(nexa-objects.js naturalSize - 페이지 · 슬라이드와 같은 것)
      const n = NexaObjects.naturalSize(nat.nw, nat.nh, (list[0][1] || {}).crop);
      if (!n) return x.toast("그림 파일을 읽지 못했습니다");
      return drawEdit((d) => { d.w = n.w; d.h = n.h; if (!(+d.nw > 0 && +d.nh > 0)) { d.nw = nat.nw; d.nh = nat.nh; } });
    }
    if (a === "dup") {
      const sh = x.sheet(), have = new Set((sh.drawings || []).map(x.drawId)), out = [];
      x.mutate(() => {
        for (const [id, d] of list) { let n = 2, nid = `${id}-${n}`; while (have.has(nid)) nid = `${id}-${++n}`; have.add(nid); const c = { ...x.clone(d), id: nid, dx: (+d.dx || 0) + 16, dy: (+d.dy || 0) + 16 }; delete c.locked; sh.drawings.push(c); out.push(nid); }
        if (x.growDraws) x.growDraws(sh, out);
      });
      S.drawSel = new Set(out); x.markDrawings(); x.toast(`그림 ${out.length}개를 복제했습니다`);
    }
    if (a === "alt") { const v = await NexaDialog.prompt("대체 텍스트 - 그림 설명", list[0][1].alt || "", { title: "대체 텍스트" }); if (v != null && same()) drawEdit((d) => { if (v.trim()) d.alt = v.trim(); else delete d.alt; }); }
    if (a === "rename") {
      const v = await NexaDialog.prompt("그림 이름(id) - 요청 대상으로 쓰인다", list[0][0], { title: "그림 이름" }); if (v == null || !v.trim() || v.trim() === list[0][0] || !same()) return;
      if ((x.sheet().drawings || []).some((d, i) => x.drawId(d, i) === v.trim())) return x.toast(`이 탭에 이미 '${v.trim()}' 그림이 있습니다`);
      drawEdit((d) => { d.id = v.trim(); }); S.drawSel = new Set([v.trim()]); x.markDrawings();
    }
  }
  /** 그림 오른쪽 클릭 메뉴 - 슬라이드 요소 메뉴(studio.js ctxMenu)와 같은 묶음 */
  function drawMenu(e) {
    const x = X(), list = selDraws(); if (!list.length) return;
    const one = list.length === 1, src = one ? x.assetUrl(list[0][1].src) : null;
    // 항목과 순서는 공용(NexaShape.menu - 페이지 개체 메뉴와 같은 것): 복제 · 지우기 → 순서 → 채움 → 선 → 회전 · 그림자 → 아래의 시트 고유 항목 → 속성…
    const allShape = list.every(([, d]) => d.type === "shape"), anyShape = list.some(([, d]) => d.type === "shape"), d0 = list[0][1];
    const anyChart = list.some(([, d]) => d.type === "chart"), allChart = list.every(([, d]) => d.type === "chart");
    const word = allChart ? "차트" : anyChart ? "개체" : allShape ? "도형" : anyShape ? "그림·도형" : "그림";
    const extra = [], locked = list.every(([, d]) => !!d.locked);  // 모두 잠김 - 바꾸는 항목은 끈다(슬라이드 lk 와 같은 판정)
    if (allChart && window.NexaSheetChart) extra.push(...NexaSheetChart.menuExtra(d0, drawEdit));  // 차트 종류 › · 행/열 바꾸기
    if (one && d0.type === "shape" && NexaShape.isLine(d0)) extra.push({ label: "기울기 뒤집기(↗ ↘)", on: !!d0.flip, act: () => drawEdit((d) => { if (d.flip) delete d.flip; else d.flip = true; }) });
    if (!allShape && !allChart) extra.push({ label: "원래 크기", disabled: !one || d0.type === "shape" || d0.type === "chart", act: () => drawAct("natural") }, { label: "대체 텍스트…", disabled: !one || d0.type === "shape", act: () => drawAct("alt") });
    extra.push({ label: "이름(id) 바꾸기…", disabled: !one, act: () => drawAct("rename") },
      { label: one ? `이 ${word}에 요청 메모` : `고른 ${list.length}개에 요청 메모`, keep: true, act: () => drawAct("req") },
      ...(src ? [{ label: "그림 새 탭에서 열기", keep: true, act: () => window.open(src, "_blank") }] : []));
    x.openMenu({ x: e.clientX, y: e.clientY }, NexaShape.menu(anyChart ? { shape: "chart" } : d0, {  // 차트가 섞이면 채움 · 선 · 테두리 · 그림자 항목 없이(차트 모양은 속성 패널) - 공용 메뉴는 shape 가 있으면 그림 테두리를 넣지 않는다
      kind: allShape ? "shape" : "image", rotate: !anyChart, shadow: !anyChart,  // 회전 = 도형 · 그림(0.26.59 - 차트가 섞이면 없음 · 선은 공용 메뉴가 뺀다) title: one ? `${word} ${list[0][0]}` : `${word} ${list.length}개`,
      set: (fn) => drawEdit((d) => { if (d.type !== "shape" && !NexaShape.canBorder(d)) return; const n = fn(d); if (n === d) return; for (const k of Object.keys(d)) delete d[k]; Object.assign(d, n); }),  // 고른 도형 모두에 · 그림은 테두리 · 그림자 · 회전 항목(공용 apply 가 못 고치는 값은 그대로 돌려준다 - 선의 회전 등)
      dup: () => drawAct("dup"), del: locked ? null : () => drawAct("del"), delLabel: one ? "지우기" : `지우기 (${list.length}개)`, order: drawOrder, align: NexaShape.alignMenu(x.sheetAlignOpt()), extra: NexaShape.lockExtra(extra, locked),
      locked, lock: () => x.drawLock(),  // 잠금 / 잠금 풀기(0.26.58)
      props: () => { document.body.classList.remove("noside"); showTab("props"); },
      link: one && NexaShape.canLink(d0) && !(d0.link && typeof d0.link === "object") ? { v: d0.link, focus: () => x.drawLinkFocus(), open: (v) => x.openDrawLink(v), clear: () => drawEdit((d) => { if (typeof d.link === "string") delete d.link; }) } : null,  // 링크… · 링크 열기 · 링크 지우기(0.26.65 - 하나 고른 그림 · 도형 · 선 · 차트 뺌 · 잠기면 열기만)
    }));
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
    box.innerHTML = out.map((g, i) => `<div class="cm" data-i="${i}"></div>`).join("");  // data-i - 사분면 층으로 옮겨도 P.marks 와 짝(placeMarks)
    placeMarks();
    $$("#draws .drw").forEach((im) => im.classList.toggle("chg", m.draws.has(im.dataset.did)));
  }
  /** 변경 표시 놓기 - 지금 격자 좌표(rectOf)로 칸이 든 사분면 층에(sheet.js placeParts - 선택 상자와 같은 층 규칙: 고정 칸 쪽은 sticky 층이 스스로 따라가고 스크롤 쪽은 고정 칸 밑으로) */
  function placeMarks() {
    const x = X(), box = $("#chgMarks"); if (!x || !box || !P.marks) return;
    if (P.markTab !== x.sheet().id) return renderMarks();  // 탭이 바뀌었다 - 그 탭의 표시로
    for (const el of box.querySelectorAll(".cm[data-i]:not(.pq-x)")) { const g = P.marks[+el.dataset.i]; if (g) x.placeParts(el, g); }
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
    NexaShape.bindSize(pp, { lockOnly: true });  // 크기 묶음의 🔗 비율 고정 - 공용 기억(편집기 · 종류별) · 치는 동안 따라 보이기와 저장은 아래 처리기(onPropsInput · drawChange)
    pp.addEventListener("input", onPropsInput);
    pp.addEventListener("change", onPropsChange);
    // 도형의 모양 속성 칸(채움 · 선 · 회전 · 모서리 · 그림자)과 그림의 테두리 · 그림자 칸 - 칸과 규칙은 공용(nexa-shape.js - 페이지 도형 · 그림 개체와 같은 것). 여기는 저장만(고른 도형·그림 하나 · 실행 취소 한 단계)
    NexaShape.bind(pp, {
      target: (el) => { const l = selDraws(); if (l.length > 1 && el && el.closest && el.closest(".nx-rotrow")) { const t = l.find(([, d]) => NexaShape.canTurn(d)); return t ? t[0] : null; } return (l.length === 1 && (l[0][1].type === "shape" || NexaShape.canBorder(l[0][1]))) || shapeGroup(l) ? l[0][0] : null; },  // 여럿 = 같은 무리 도형 - set(drawEdit)이 고른 것 모두에 적용  · 여럿 고름의 회전 · 뒤집기 줄(rotRow) = 고른 것 모두에(set = drawEdit 가 잠긴 것을 빼고 공용 apply 의 canTurn 이 선 · 차트를 뺀다 · 0.26.59)
      set: (id, fn) => drawEdit((d) => { const n = fn(d); for (const k of Object.keys(d)) delete d[k]; Object.assign(d, n); }),
      locked: (id) => X().drawLocked(id),  // 잠긴 개체 - 공용 칸이 고치지 않는다(0.26.58)
      groups: (k) => (k === "shc" || !N().colorGroups ? {} : N().colorGroups()),  // 테마 색 묶음 = 시트 테마 팔레트를 #hex 로(공용 어댑터) · 채움 · 선 · 테두리 색 창은 투명도 줄까지(NexaShape.bind)
    });
    NexaShape.bindLink(pp, {  // 개체 링크 칸(공용 · 0.26.61) - 하나 고른 그림 · 도형 · 거른 값만 저장(빈 값 = 지움 · 실행 취소 한 단계) · [열기] = Ctrl+클릭과 같은 길(칸 링크 followHref)
      target: () => { const l = selDraws(); return l.length === 1 && NexaShape.canLink(l[0][1]) ? l[0][0] : null; },
      get: () => { const l = selDraws(); return l.length === 1 ? l[0][1] : null; }, locked: (id) => X().drawLocked(id), toast: (m, ms) => X().toast(m, ms),
      set: (id, v) => drawEdit((d) => { const n = NexaShape.setLink(d, v); if (!n || n === d) return; if (n.link) d.link = n.link; else delete d.link; }),
      open: (v) => X().openDrawLink(v), check: (v) => X().drawLinkWhy(v),  // 없는 탭 · 칸 주소가 아닌 #… 는 저장하지 않는다(세 편집기 같은 check 길)
    });
    pp.addEventListener("click", onPropsClick);
    pp.addEventListener("keydown", (e) => { e.stopPropagation(); if (e.key === "Enter" && e.target.tagName === "INPUT") { e.preventDefault(); e.target.blur(); } if (e.key === "Escape") { e.target.blur(); renderProps(true); x.focusGrid(); } });
    // 미뤄 둔 다시 그리기(P.pend) - 글 칸을 떠나면 한다. 패널 밖으로 = 바로 · 패널의 단추 · 체크로 = 그 누름(click)이나 키(keyup - Tab)가 끝난 뒤
    // (누르는 사이에 다시 그리면 단추가 바뀌어 click 이 사라진다 · 누른 단추가 값을 바꿨으면 그 다시 그리기가 이미 한다 - renderProps 는 단추 초점이면 미루지 않는다)
    pp.addEventListener("focusout", () => setTimeout(() => {
      if (!P.pend) return;
      const a = document.activeElement;
      if (!pp.contains(a)) return renderProps();
      if (typingIn(a)) return;
      const go = () => { document.removeEventListener("click", go, true); document.removeEventListener("keyup", go, true); setTimeout(() => { if (P.pend && !(pp.contains(document.activeElement) && typingIn(document.activeElement))) renderProps(); }, 0); };
      document.addEventListener("click", go, true); document.addEventListener("keyup", go, true);
    }, 0));
    SIDE.start();  // 기억해 둔 탭으로 + 원장 첫 읽기
  }
  let started = false;
  window.NexaSheetSide = {
    showTab, drawMenu, drawOrder, get P() { return P; }, renderProps, loadChanges, restoreFrom,
    onPlace() { if (started) placeMarks(); },
    onAi() { if (started && SIDE) SIDE.renderChanges(); },
    onSel() { if (!started) return; renderProps(); const m = marked(), x = X(), cur = m[x.sheet().id]; $$("#draws .drw").forEach((im) => im.classList.toggle("chg", !!(cur && cur.draws.has(im.dataset.did)))); },
    onRender() {
      if (!started && X() && N().S.deck) { started = true; init(); }
      if (!started) return;
      renderProps(); renderMarks();
    },
    onVersion(v) { if (started && SIDE) SIDE.onVersion(v); },
    setOff(off) { if (started && SIDE) SIDE.setOff(off); },  // 옵션 창 '변경 표시'(공용 nexa-prefs.js) - 시작 전이면 키만(옵션이 써 둔 값을 mount 가 읽는다)
  };
})();
