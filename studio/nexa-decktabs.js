/* nexa-decktabs.js - 머리줄의 덱 탭 막대(공용): [☰] [‹] 덱 탭들 … [＋] [›]. 슬라이드 편집기의 덱 탭과 같은 모양·같은 동작을 시트·페이지 편집기에도.
     - 탭 = 작업 공간의 덱(유형 기호 + 제목 · 시작 덱은 ★ · 지금 덱은 강조). 누르면 그 덱으로(유형이 다르면 그 유형의 편집기로)
     - [＋] = 새 덱(유형을 고르는 창 - nexa-newdoc.js) · [☰] = 덱 목록 메뉴(NexaNewDoc.menu - 세 편집기 공통)
     - 탭 오른쪽 클릭 = 제목 바꾸기 · 복제 · 시작 덱 · 덱 삭제(휴지통) · 새 덱…  (POST /api/decks - 슬라이드와 같다)
     - 탭이 넘치면 ‹ › 로 넘긴다 · 지금 덱 탭이 보이게
   const TABS = NexaDeckTabs.mount({ host: "#deckBar", api, toast, openMenu, id: () => 지금 덱 id, go(d) 그 덱으로, make() 새 덱 창, gone(next) 지금 덱을 지웠을 때, listId? ☰ 단추의 id })
     → { refresh() 목록 다시 받기, set(list) 받은 목록으로 다시 그리기, render(), onVersion(v) 판(/api/version)이 올 때 - 덱 목록이 바뀌었으면 다시 받는다, decks() }
   선택 항목(주지 않으면 지금 동작 그대로 - 슬라이드 편집기가 쓴다):
     ids: { list, prev, next, nav } 각 단추·탭 줄의 id · tab(d) → { text, title } 탭 글·툴팁 · titles: { nav, add } 탭 줄·＋ 툴팁
     탭 줄을 끌어서 좌우 이동(끈 뒤의 클릭은 무시) · 세로 휠로 좌우 이동은 **기본 동작**(세 화면 같다 - 사용자 지시 2026-12-03). 끄려면 drag: false · wheel: false
     decks: [...] 처음 목록(주면 처음에 받아 오지 않는다) · onList(list) 목록이 바뀔 때마다(편집기 쪽 목록을 맞춘다)
     beforeCopy(id) 복제 전(저장 등 - await) · goneFailed() 지우기 실패 - beforeGone 을 되돌린다
   스타일은 이 파일이 싣는다(공용 스타일 PG-012 뒤에 옮긴다) */
(function (root) {
  "use strict";
  // 확인·입력은 공용 대화 상자(nexa-dialog.js) - 없는 화면에서는 브라우저 기본 창
  const sure = (t, o) => (window.NexaDialog ? NexaDialog.confirm(t, o) : Promise.resolve(confirm(t)));
  const ask = (t, v, o) => (window.NexaDialog ? NexaDialog.prompt(t, v, o) : Promise.resolve(prompt(t, v)));
  const CSS = `
.nx-deckbar { display: flex; align-items: center; gap: 2px; max-width: 46vw; min-width: 0; }
.nx-deckbar .dk-list { border: 0; background: var(--tone, #f4f2ee); border-radius: 8px; padding: 5px 9px; color: var(--ink2, #5b564e); font: inherit; font-size: 14px; flex: none; cursor: pointer; }
.nx-deckbar .dk-list:hover { background: var(--line, #d9d6d0); }
.nx-deckbar .dk-arrow { border: 0; background: none; border-radius: 8px; padding: 4px 4px; color: var(--ink2, #5b564e); font-size: 18px; line-height: 1; flex: none; display: none; cursor: pointer; }
.nx-deckbar.scroll .dk-arrow { display: inline-block; }
.nx-deckbar .dk-arrow:hover { background: var(--tone, #f4f2ee); } .nx-deckbar .dk-arrow:disabled { opacity: .3; cursor: default; }
.nx-deckbar nav { display: flex; gap: 4px; overflow-x: auto; min-width: 0; scrollbar-width: none; user-select: none; }
.nx-deckbar nav::-webkit-scrollbar { display: none; }
.nx-deckbar.drag nav { cursor: grab; } .nx-deckbar nav.dragging { cursor: grabbing; }
.nx-deckbar nav button { border: 0; background: none; border-radius: 10px; padding: 6px 12px; white-space: nowrap; color: var(--ink2, #5b564e); max-width: 20em; overflow: hidden; text-overflow: ellipsis; flex: none; font: inherit; cursor: pointer; }
.nx-deckbar nav button:hover { background: var(--tone, #f4f2ee); }
.nx-deckbar nav button.on { background: var(--pc, #ffe9e3); color: var(--onpc, var(--ink, #1f1f1f)); font-weight: 700; }
.nx-deckbar nav button.add { padding: 6px 8px; font-weight: 700; }
@media print { .nx-deckbar { display: none !important; } }
`;
  const esc = (s) => String(s == null ? "" : s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);

  function mount(o) {
    const doc = document, bar = typeof o.host === "string" ? doc.querySelector(o.host) : o.host; if (!bar) return null;
    if (!doc.getElementById("nx-deckbar-css")) { const s = doc.createElement("style"); s.id = "nx-deckbar-css"; s.textContent = CSS; doc.head.appendChild(s); }
    const K = root.NexaKinds;
    bar.classList.add("nx-deckbar");
    const ids = { list: o.listId, ...(o.ids || {}) }, T = o.titles || {};
    const idAttr = (k) => (ids[k] ? ` id="${esc(ids[k])}"` : "");
    bar.innerHTML = `<button class="dk-list" data-dk="list"${idAttr("list")} title="덱 목록 - 골라서 이동 · 새 덱">☰</button><button class="dk-arrow" data-dk="prev"${idAttr("prev")} title="앞의 덱 탭 보기">‹</button><nav${idAttr("nav")} title="${esc(T.nav || "덱 - 누르면 바뀐다 · 끌거나 휠로 좌우 이동 · 오른쪽 클릭: 제목·복제·시작 덱·삭제")}"></nav><button class="dk-arrow" data-dk="next"${idAttr("next")} title="뒤의 덱 탭 보기">›</button>`;
    const nav = bar.querySelector("nav"), prev = bar.querySelector("[data-dk=prev]"), next = bar.querySelector("[data-dk=next]");
    let decks = [], stamp = null;
    const kindOf = (d) => K.of(d), unitText = (d) => { const k = kindOf(d); return k.kind === "deck" && d.slides != null ? `${d.slides}장` : k.label; };
    /** 탭 글·툴팁 - 기본 = (시작 덱 ★) 유형 기호 제목 */
    const tabOf = o.tab || ((d) => ({ text: `${d.start ? "★ " : ""}${kindOf(d).icon} ${d.title || d.id}`, title: `${d.title || d.id} (${unitText(d)}) · id ${d.id}${d.start ? " · 시작 덱" : ""} - 오른쪽 클릭: 제목·복제·시작 덱·삭제` }));

    let moved = false;  // 사용자가 끌기 · 휠 · ‹ › 로 탭 줄을 옮겨 두었다 - 그 뒤로는 폭이 바뀌어도 지금 탭 쪽으로 되돌리지 않는다(지금 덱이 바뀌면 풀린다)
    let autoPending = false;  // 우리가 스크롤 자리를 직접 맞췄다(자리가 실제로 바뀜) - 그 뒤 첫 scroll 이벤트는 사용자가 옮긴 것이 아니다
    const setLeft = (v) => { const b = nav.scrollLeft; nav.scrollLeft = v; if (nav.scrollLeft !== b) autoPending = true; };
    let shown;  // 마지막으로 '보이게' 맞춘 지금 덱 - 같은 덱이면 다시 그려도 스크롤 자리를 그대로 둔다
    function render() {
      const cur = o.id(), left = nav.scrollLeft;
      nav.innerHTML = decks.map((d) => { const t = tabOf(d); return `<button data-deck="${esc(d.id)}" class="${d.id === cur ? "on" : ""}${d.start ? " start" : ""}" title="${esc(t.title)}">${esc(t.text)}</button>`; }).join("")
        + `<button data-deckadd="1" class="add" title="${esc(T.add || "새 덱 만들기 - 유형(슬라이드·시트·페이지)을 고른다")}">＋</button>`;
      setLeft(left);  // 다시 그려도 보던 자리 그대로
      const reveal = cur !== shown; shown = cur; if (reveal) moved = false;
      requestAnimationFrame(() => fit(reveal));
    }
    /** 탭이 넘치면 ‹ › 를 보이고, reveal 이면(처음 · 지금 덱이 바뀜) 지금 덱 탭이 보이게.
     *  목록만 바뀐 다시 그리기(다른 창·사람이 덱을 만들거나 지움)와 끄는 중에는 스크롤 자리를 건드리지 않는다 - 끌거나 휠로 옮겨 둔 자리가 튕기던 것 */
    function fit(reveal) {
      bar.classList.toggle("scroll", nav.scrollWidth > nav.clientWidth + 1);
      const on = reveal && !drag ? nav.querySelector("button.on") : null; if (on) { const l = on.offsetLeft - nav.offsetLeft, r = l + on.offsetWidth; if (l < nav.scrollLeft) setLeft(l - 8); else if (r > nav.scrollLeft + nav.clientWidth) setLeft(r - nav.clientWidth + 8); }
      arrows();
    }
    function arrows() { prev.disabled = nav.scrollLeft <= 0; next.disabled = nav.scrollLeft + nav.clientWidth >= nav.scrollWidth - 1; }
    const setList = (list) => { decks = (list || []).map((d) => ({ id: d.id, title: d.title, slides: d.slides, start: !!d.start, kind: d.kind })); if (o.onList) o.onList(decks); render(); };
    async function refresh() { const r = await o.api("GET", "/api/decks"); if (r.ok && Array.isArray(r.data)) setList(r.data); }
    /** 덱 관리(POST /api/decks) - 성공하면 응답의 목록으로 탭을 다시 그린다 */
    async function admin(body, okMsg) {
      const r = await o.api("POST", "/api/decks", body);
      if (!r.ok) { o.toast("덱 관리 실패: " + ((r.data && r.data.error) || r.status), 6000); return null; }
      if (Array.isArray(r.data.decks)) setList(r.data.decks); else await refresh();
      if (okMsg) o.toast(okMsg, 4000);
      return r.data;
    }
    function tabMenu(id, at) {
      const d = decks.find((x) => x.id === id); if (!d) return;
      o.openMenu(at, [
        { h: `${d.title || d.id} · id ${d.id}` },
        { label: "제목 바꾸기", act: async () => { const t = ((await ask("덱 제목", d.title || "", { title: "제목 바꾸기", ok: "바꾸기" })) || "").trim(); if (!t || t === d.title) return; const r = await admin({ action: "retitle", id, title: t }, "제목을 바꿨습니다"); if (r && id === o.id() && o.retitled) o.retitled(t); } },
        { label: "복제", act: async () => { const t = ((await ask("복제한 덱의 제목", `${d.title || d.id} (복사)`, { title: "복제", ok: "복제" })) || "").trim(); if (!t) return; if (o.beforeCopy) await o.beforeCopy(id); const r = await admin({ action: "copy", id, title: t }, `복제했습니다: ${t}`); if (r && r.id) o.go({ id: r.id, kind: d.kind }); } },
        { label: d.start ? "시작 덱 해제" : "시작 덱으로", on: !!d.start, act: () => admin({ action: "start", id: d.start ? "" : id }, d.start ? "시작 덱을 해제했습니다" : `시작 덱: ${d.title || d.id}`) }, "-",
        { label: "덱 삭제(휴지통)", act: async () => {
          if (!(await sure(`덱 "${d.title || d.id}" 을 지울까요? decks/.trash/ 로 옮겨지며 요청·기록·첨부·content 도 같이 갑니다.`, { title: "덱 삭제", ok: "지우기", danger: true }))) return;
          const mine = id === o.id(); if (mine && o.beforeGone) o.beforeGone();
          const r = await admin({ action: "delete", id }, `휴지통으로 옮겼습니다: ${d.title || d.id}`);
          if (!r && mine && o.goneFailed) o.goneFailed();
          if (r && mine) { if (o.gone) o.gone(decks[0] || null); else if (decks[0]) o.go(decks[0]); }
        } },
        "-", { label: "새 덱…", act: () => o.make() },
      ]);
    }
    let drag = null, dragged = false;  // 끌어서 좌우 이동(drag) - 끈 뒤 바로 오는 클릭은 탭 누름이 아니다
    nav.addEventListener("click", (e) => {
      if (dragged) { dragged = false; return; }
      if (e.target.closest("[data-deckadd]")) { o.make(); return; }
      const b = e.target.closest("[data-deck]"); if (!b) return;
      const d = decks.find((x) => x.id === b.dataset.deck); if (d && d.id !== o.id()) o.go(d);
    });
    nav.addEventListener("contextmenu", (e) => { const b = e.target.closest("[data-deck]"); if (!b) return; e.preventDefault(); tabMenu(b.dataset.deck, { x: e.clientX, y: e.clientY }); });
    nav.addEventListener("scroll", () => { if (autoPending) autoPending = false; else moved = true; arrows(); });  // 터치패드 · 스크롤바 · scrollIntoView 로 옮긴 것도 '옮겨 둠' - 폭이 바뀌어도 되돌리지 않는다
    if (o.drag !== false) {  // 기본 켬 - 화면마다 옵션으로 켜던 것을 슬라이드에서만 켜 두어 페이지·시트에서는 끌어도 움직이지 않았다
      bar.classList.add("drag");
      nav.addEventListener("pointerdown", (e) => { if (e.button !== 0) return; drag = { x: e.clientX, l: nav.scrollLeft }; dragged = false; });
      root.addEventListener("pointermove", (e) => { if (!drag) return; const dx = e.clientX - drag.x; if (Math.abs(dx) > 5 && !dragged) { dragged = true; nav.classList.add("dragging"); } if (dragged) { nav.scrollLeft = drag.l - dx; moved = true; arrows(); } });
      root.addEventListener("pointerup", () => { if (!drag) return; drag = null; nav.classList.remove("dragging"); if (dragged) setTimeout(() => { dragged = false; }, 0); });
    }
    if (o.wheel !== false) nav.addEventListener("wheel", (e) => { if (nav.scrollWidth > nav.clientWidth && !e.shiftKey && Math.abs(e.deltaY) > Math.abs(e.deltaX)) { nav.scrollLeft += e.deltaY; moved = true; arrows(); e.preventDefault(); } }, { passive: false });
    bar.addEventListener("click", (e) => {
      const b = e.target.closest("[data-dk]"); if (!b) return;
      if (b.dataset.dk === "list") o.openMenu(b, root.NexaNewDoc.menu({ decks, id: o.id(), go: o.go, make: o.make }));
      else { moved = true; nav.scrollBy({ left: (b.dataset.dk === "prev" ? -1 : 1) * Math.max(120, nav.clientWidth * 0.7), behavior: "smooth" }); }
    });
    // 폭이 바뀌면 ‹ › 를 다시 맞추고, 사용자가 옮겨 두지 않았으면 지금 탭도 다시 보이게(처음 그릴 때는 머리줄 폭이 아직 덜 정해져 있다).
    //   rAF(fit) 은 rAF 시각이 reveal 로 들어가 옮겨 둔 자리까지 늘 튕겼다
    root.addEventListener("resize", () => requestAnimationFrame(() => fit(!moved)));
    // 창 크기는 그대로인데 탭 줄만 좁아지거나 넓어질 때(머리줄의 다른 칩·단추가 나중에 채워진다 - 판 · 쪽 수 · 세션 칩 등)도 지금 덱 탭이 보이게 다시 맞춘다
    if (root.ResizeObserver) { let w0 = -1; new root.ResizeObserver(() => { const w = nav.clientWidth; if (w !== w0) { w0 = w; requestAnimationFrame(() => fit(!moved)); } }).observe(nav); }
    if (Array.isArray(o.decks)) setList(o.decks); else refresh();
    return {
      refresh, render, set: setList, decks: () => decks,
      /** 판이 올 때 - 덱 목록·덱들의 마지막 변경이 달라졌으면 다시 받는다(다른 창·AI 가 덱을 만들거나 지움 · 제목 바꿈) */
      onVersion(v) { if (!v || !v.deckIds) return; const k = v.deckIds.join(",") + "|" + (v.decksVer || ""); if (stamp === null) { stamp = k; return; } if (k !== stamp) { stamp = k; refresh(); } },
    };
  }
  root.NexaDeckTabs = { mount };
})(typeof window !== "undefined" ? window : globalThis);
