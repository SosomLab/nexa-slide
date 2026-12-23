// 편집기 공용 뼈대 - 슬라이드(studio.js)·시트(sheet.js)·페이지(page.js)가 같이 쓰는 화면 도우미(docs/dev/page-editor/design.md 4-1).
//   NexaShell.create(opts) → { api, toast, setStatus, banner, closeMenu, openMenu, engineNotice }
//   화면 요소는 id 로 찾는다(세 화면이 같은 id 를 쓴다): #toast · #status · #banner · #bannerMsg. 팝업 메뉴는 body 에 .menu 로 붙인다.
//   opts: base(허브 중계 경로 접두) · tab(창 식별자 - X-Nexa-Tab) · esc(글 → HTML) ·
//         cache(fetch cache 값, 없으면 브라우저 기본) · guard(method, url) → 응답 객체를 돌려주면 요청을 보내지 않는다(미리 보기 등) ·
//         toastMs(기본 표시 시간) · toastBottom() → 토스트 아래 여백 CSS 값(다른 바와 겹치지 않게, "" = 기본 자리) ·
//         menuId(메뉴 요소 기본 id) · menuKeepFocus(메뉴를 눌러도 입력칸 초점을 뺏지 않는다) · menuFlipGap(화면 아래에 걸려 위로 뒤집을 때 좌표 기준 메뉴의 간격)
(function (root) {
  "use strict";
  /** 넘침 우선순위 계산(순수 - 화면 없이 시험) - 도구줄 단위마다 { w, prio, sep } → 숨길 번호(오름차순 배열).
   *  w = 차지 너비(0 이하 = 안 보이는 것 - 건드리지 않는다) · prio = 클수록 오래 남는다(없으면 0 - 가장 먼저 숨김) · sep = 구분선(우선순위 없이 정리만).
   *  avail = 도구줄 안쪽 너비 · gap = 단위 사이 간격 · more = ⋯ 단추 너비. 다 들어가면 [].
   *  모자라면 ⋯ 자리를 빼고 우선순위가 낮은 것부터(같으면 뒤에서부터) 숨기고, 다 들어간 뒤 남은 자리에 숨긴 것 중 우선순위가 높은 것부터 되넣어 본다.
   *  남은 것 사이에 낄 데 없는 구분선(맨 앞 · 맨 뒤 · 연달아)도 숨긴다. 순서는 바꾸지 않는다(숨길 집합만 정한다).
   *  tie = 앞 단위와 한 덩어리(분리형 단추의 ▾ - 왼쪽과 함께 숨고 함께 보인다 · 화면에서는 data-tie 를 단 단위도 - 시트 들여쓰기 ⇤ ⇥): 너비를 합치고 우선순위는 앞 단위의 것 · 숨김 · 되넣기 · 구분선 정리를 덩어리로 한다(PG-128) */
  function planOverflow(items, avail, gap, more) {
    gap = gap || 0;
    if (items.some((it, i) => it.tie && i > 0)) {  // 덩어리로 묶어 같은 계산 - 결과는 원래 번호로 펼친다
      const groups = [];
      items.forEach((it, i) => {
        const g = groups[groups.length - 1];
        if (it.tie && g && !g.sep) g.m.push(i);
        else groups.push({ m: [i], prio: it.prio, sep: !!it.sep });
      });
      const gw = (g) => { let w = 0, k = 0; for (const i of g.m) if (items[i].w > 0) { w += items[i].w + (k++ ? gap : 0); } return w; };
      const hide = planOverflow(groups.map((g) => ({ w: gw(g), prio: g.prio, sep: g.sep })), avail, gap, more);
      const out = []; for (const gi of hide) for (const i of groups[gi].m) if (items[i].w > 0) out.push(i);
      return out.sort((a, b) => a - b);
    }
    const pr = (i) => (typeof items[i].prio === "number" && isFinite(items[i].prio) ? items[i].prio : 0);
    const shown = (i) => items[i].w > 0;
    const vis = (hid) => {
      const out = []; let pend = -1;
      items.forEach((it, i) => {
        if (!shown(i) || hid.has(i)) return;
        if (it.sep) { if (out.length && pend < 0) pend = i; return; }
        if (pend >= 0) { out.push(pend); pend = -1; }
        out.push(i);
      });
      return out;
    };
    const used = (hid) => vis(hid).reduce((s, i, k) => s + items[i].w + (k ? gap : 0), 0);
    if (used(new Set()) <= avail + 0.5) return [];
    const room = avail - (more || 0) - gap, hid = new Set(), seq = [];
    const order = items.map((_, i) => i).filter((i) => shown(i) && !items[i].sep).sort((a, b) => (pr(a) - pr(b)) || (b - a));
    for (const i of order) { if (used(hid) <= room) break; hid.add(i); seq.push(i); }
    for (const i of seq.slice(0, -1).reverse()) { hid.delete(i); if (used(hid) > room) hid.add(i); }
    const keep = new Set(vis(hid));
    return items.map((_, i) => i).filter((i) => shown(i) && !keep.has(i));
  }
  /** 우선순위 줄이 ⋯ 창으로 옮긴 요소를 제자리(남겨 둔 표지 자리)로 되돌린다 - 그 요소를 outerHTML · insertAdjacentHTML 로 바꾸거나 옆에 넣기 **전에** 부른다.
   *  안 그러면 새 요소가 ⋯ 창 안에 표지 없이 생겨 다음 배치 때 도구줄 끝으로 간다(페이지 크기 칸 · 정렬 · 시트 글자 서식 단추). 창에 없으면 아무것도 안 한다 */
  /** 메뉴 키 이동(순수 - 화면 없이 시험) - 고를 수 있는 항목 n 개(구분선 · 머리 · 꺼진 항목은 이미 뺀 것) · 지금 짚은 번호 at(없으면 -1) · 키 이름 →
   *  다음에 짚을 번호. 이 함수가 맡지 않는 키 · 항목이 없을 때는 -1(화면의 원래 키 동작 그대로).
   *  ↓ = 다음(끝에서 처음으로 돈다 · 짚은 것이 없으면 첫 항목) · ↑ = 이전(처음에서 끝으로 · 짚은 것이 없으면 마지막) · Home = 첫 항목 · End = 마지막 항목(짚은 것이 없어도) */
  function menuStep(n, at, key) {
    if (!(n > 0)) return -1;
    if (key === "ArrowDown") return at < 0 ? 0 : (at + 1) % n;
    if (key === "ArrowUp") return at < 0 ? n - 1 : (at - 1 + n) % n;
    if (key === "Home") return 0;
    if (key === "End") return n - 1;
    return -1;
  }
  function unpop(n) { const mk = n && n._nxMark; if (mk && mk.parentNode) mk.parentNode.replaceChild(n, mk); }
  let menuSeq = 0;  // 메뉴 항목 id 의 앞말(nxm<번호>-<항목>) - 메뉴를 열 때마다 새 번호
  function create(opts = {}) {
    const $ = (s) => document.querySelector(s);
    const esc = opts.esc || ((s) => String(s == null ? "" : s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]));
    const base = opts.base || "";
    // 한 줄 도구줄(#tools 페이지·시트 · #ftb 슬라이드)이 넘쳐 가로 스크롤이 생겼으면 마우스 휠(세로)로도 넘긴다 - 세 화면 같은 동작
    for (const el of document.querySelectorAll("#tools, #ftb")) {
      el.addEventListener("wheel", (e) => {
        if (e.ctrlKey || e.shiftKey || Math.abs(e.deltaY) <= Math.abs(e.deltaX) || el.scrollWidth <= el.clientWidth + 1) return;
        const before = el.scrollLeft; el.scrollLeft += e.deltaY;
        if (el.scrollLeft !== before) e.preventDefault();  // 끝에 닿았으면 그대로 둔다(화면 스크롤로 넘어가게)
      }, { passive: false });
    }
    for (const el of document.querySelectorAll("#tools, #ftb")) overflowBar(el);

    /** 한 줄 도구줄에서 넘치는 것을 끝의 ⋯ 단추 뒤 창으로 모은다(페이지·시트 #tools · 슬라이드 서식 줄 #ftb) - 가운데 칸이 좁아도 모든 단추에 한 번에 닿게.
     *  넘친 요소는 **그 도구줄 안**의 창(.nx-morepop - position: fixed)으로 옮긴다: 도구줄에 건 클릭·mousedown 위임이 그대로 먹는다.
     *  도구줄 너비가 바뀌거나(ResizeObserver) 단추가 더해지면(MutationObserver) 다시 나눈다. display: contents 묶음(#fmtMarks)은 통째로 한 단위.
     *  단위에 data-prio(숫자 - 클수록 오래 남음)가 하나라도 있으면 우선순위 줄: 낮은 것부터 ⋯ 로 옮기고 화면 순서는 그대로(planOverflow - 페이지 #tools PG-194).
     *  세 화면 모두 data-prio 를 단다(페이지 #tools · 시트 #tools · 슬라이드 #ftb - PG-128). 하나도 없으면 전처럼 끝에서부터 넘긴다 */
    function overflowBar(el) {
      if (!el || el._nxOv) return; el._nxOv = true;
      const d = document, more = d.createElement("button"), pop = d.createElement("div");
      more.type = "button"; more.className = "ib nx-more"; more.textContent = "⋯"; more.title = "가려진 단추 더 보기"; more.setAttribute("aria-label", more.title); more.setAttribute("aria-haspopup", "true"); more.setAttribute("aria-expanded", "false"); more.hidden = true;
      const expd = () => more.setAttribute("aria-expanded", String(!pop.hidden));  // 넘침 창이 열렸는가(읽기 프로그램용) - 창을 열고 닫는 자리마다
      if (root.MutationObserver) new MutationObserver(expd).observe(pop, { attributes: true, attributeFilter: ["hidden"] });
      pop.className = "nx-morepop"; pop.hidden = true;
      el.classList.add("nx-ovbar");
      const own = (n) => n === more || n === pop;
      const all = () => [...el.children].filter((n) => !own(n)).concat([...pop.children]);
      const mx = (n) => { const c = getComputedStyle(n); return (parseFloat(c.marginLeft) || 0) + (parseFloat(c.marginRight) || 0); };
      const width = (n) => {  // 차지하는 너비 = 상자 + 바깥 여백(구분선 등). display: contents 묶음은 안의 것들이 차지한 너비
        const r = n.getBoundingClientRect(); if (n.nodeType !== 1) return r.width;
        const cs = getComputedStyle(n); if (cs.display === "none") return 0;
        if (cs.display !== "contents") return r.width > 0 ? r.width + mx(n) : 0;
        let a = Infinity, b = -Infinity; for (const c of n.children) { const k = c.getBoundingClientRect(); if (k.width > 0) { const m = getComputedStyle(c); a = Math.min(a, k.left - (parseFloat(m.marginLeft) || 0)); b = Math.max(b, k.right + (parseFloat(m.marginRight) || 0)); } }
        return b > a ? b - a : 0;
      };
      let known = [], raf = 0;
      const same = (x, y) => x.length === y.length && x.every((n, i) => n === y[i]);
      function layout() {
        raf = 0;
        if (more.parentNode !== el) { pop.replaceChildren(); pop.hidden = true; more.classList.remove("on"); }  // 도구줄이 통째로 다시 그려졌다(슬라이드 서식 줄 innerHTML) - 창은 닫고 새로 나눈다
        // 되돌려 놓고 처음부터 잰다 - 우선순위로 가운데서 뺀 것은 남겨 둔 표지(주석 노드) 자리로, 표지가 없으면 앞의 것 바로 뒤로(끝에서 넘긴 것은 전처럼 ⋯ 앞)
        let prev = null;
        while (pop.firstChild) {
          const n = pop.firstChild, mk = n._nxMark;
          if (mk && mk.parentNode === el) el.replaceChild(n, mk);
          else if (prev && prev.parentNode === el) el.insertBefore(n, prev.nextSibling);
          else el.insertBefore(n, more.parentNode === el ? more : null);
          prev = n;
        }
        el.appendChild(more); el.appendChild(pop); more.hidden = true;
        const items = [...el.children].filter((n) => !own(n)), cs = getComputedStyle(el), gap = parseFloat(cs.columnGap) || 0;
        const avail = el.clientWidth - (parseFloat(cs.paddingLeft) || 0) - (parseFloat(cs.paddingRight) || 0);
        /* 잴 때만 줄어들지 않게(flex-shrink 0) - 줄어드는 안내 글이 줄어든 폭으로 재여 낮은 차례인데도 남던 것. scrollWidth 는 안의 절대 위치 요소까지 세어 넉넉한데도 넘쳤다 */
        const shrink = items.map((n) => (n.style ? n.style.flexShrink : "")); for (const n of items) if (n.style) n.style.flexShrink = "0";
        const ws = items.map(width);
        items.forEach((n, i) => { if (n.style) n.style.flexShrink = shrink[i]; });
        let total = 0; for (const w of ws) if (w > 0) total += w + (total > 0 ? gap : 0);
        // 우선순위 줄(단위 하나라도 data-prio 가 있으면) - 낮은 것부터 ⋯ 로. data-prio 가 하나도 없는 도구줄은 아래의 끝에서부터 그대로
        if (total > avail + 0.5 && items.some((n) => n.dataset && n.dataset.prio !== undefined)) {
          more.hidden = false;
          const spec = items.map((n, i) => ({ w: ws[i], prio: n.dataset && n.dataset.prio !== undefined ? +n.dataset.prio : undefined, sep: !!(n.classList && (n.classList.contains("sep") || n.classList.contains("vsep"))), tie: !!(i > 0 && n.dataset && n.dataset.tie !== undefined) || !!(n.classList && n.classList.contains("nx-cb-more") && items[i - 1] && items[i - 1].classList && items[i - 1].classList.contains("nx-cb-main")) }));  /* 구분선 = 페이지 .sep · 시트 · 슬라이드 .vsep · 분리형 ▾(.nx-cb-more)는 바로 앞 왼쪽(.nx-cb-main)과 한 덩어리 */
          const mw = more.getBoundingClientRect().width, edge = () => el.getBoundingClientRect().right - (parseFloat(cs.paddingRight) || 0) + 0.5;
          let less = 0;
          for (let g = 0; g < 12; g++) {
            const hide = planOverflow(spec, avail - less, gap, mw);
            for (const n of [...pop.children]) { const mk = n._nxMark; if (mk && mk.parentNode === el) el.replaceChild(n, mk); }
            for (const i of hide) { const n = items[i]; const mk = n._nxMark || (n._nxMark = d.createComment("nx-more")); el.insertBefore(mk, n); pop.appendChild(n); }
            // 실제 배치로 확인 - 계산과 몇 px 어긋나면(반올림 · 글꼴) 그만큼 좁혀 다시 나눈다
            const over = more.getBoundingClientRect().right - edge();
            if (!(over > 0)) break;
            less += Math.max(1, Math.ceil(over));
          }
        } else if (total > avail + 0.5) {
          more.hidden = false;
          const room = avail - more.getBoundingClientRect().width - gap; let acc = 0, cut = items.length;
          for (let i = 0; i < items.length; i++) { const w = ws[i]; if (!(w > 0)) continue; const nx = acc + (acc > 0 ? gap : 0) + w; if (nx > room) { cut = i; break; } acc = nx; }
          for (const n of items.slice(cut)) pop.appendChild(n);
          // 실제 배치로 확인 - 계산과 몇 px 어긋나도(반올림 · 글꼴) ⋯ 가 도구줄 안쪽 끝을 넘지 않을 때까지 하나씩 더 넘긴다
          const edge = () => el.getBoundingClientRect().right - (parseFloat(cs.paddingRight) || 0) + 0.5;
          for (let g = 0; g < 60 && more.getBoundingClientRect().right > edge(); g++) {
            const rest = [...el.children].filter((n) => !own(n)); if (!rest.length) break;
            pop.insertBefore(rest[rest.length - 1], pop.firstChild);
          }
        }
        if (!pop.children.length) { more.hidden = true; pop.hidden = true; }
        else if (!pop.hidden) place();
        known = all();
      }
      const soon = () => { if (!raf) raf = requestAnimationFrame(layout); };
      function place() { const r = more.getBoundingClientRect(); pop.style.top = r.bottom + 4 + "px"; pop.style.right = Math.max(6, root.innerWidth - r.right) + "px"; }
      more.addEventListener("click", (e) => { e.stopPropagation(); pop.hidden = !pop.hidden; more.classList.toggle("on", !pop.hidden); if (!pop.hidden) place(); });
      d.addEventListener("mousedown", (e) => { if (pop.hidden || pop.contains(e.target) || e.target === more || (e.target.closest && e.target.closest(".menu"))) return; pop.hidden = true; more.classList.remove("on"); }, true);
      d.addEventListener("keydown", (e) => { if (e.key !== "Escape" || pop.hidden || d.querySelector(".menu")) return; pop.hidden = true; more.classList.remove("on"); if (pop.contains(d.activeElement)) more.focus(); });  // Esc - 메뉴가 떠 있으면 메뉴부터 닫힌다
      if (root.ResizeObserver) new ResizeObserver(soon).observe(el);
      root.addEventListener("resize", soon);
      // 단추가 더해지거나 빠졌을 때만 다시 나눈다(내가 옮긴 것은 요소 목록이 그대로라 건너뛴다)
      //   묶음 안이 나중에 채워지는 것(#fmtMarks 의 단추 · select 의 항목)도 너비가 달라지므로 안쪽 변화까지 본다
      if (root.MutationObserver) new MutationObserver((recs) => { if (recs.some((r) => r.target !== el && r.target !== pop) || !same(known, all())) soon(); }).observe(el, { childList: true, subtree: true });
      if (d.fonts && d.fonts.ready) d.fonts.ready.then(soon);
      soon();
      el._nxOvLayout = layout;
    }

    /** 서버 요청 → { ok, status, data, headers }. JSON 본문은 body 로(undefined 면 본문 없음) */
    async function api(method, url, body) {
      if (opts.guard) { const g = opts.guard(method, url); if (g) return g; }
      const headers = { "X-Nexa-Tab": opts.tab }; if (body !== undefined) headers["Content-Type"] = "application/json";
      const init = { method, headers, body: body !== undefined ? JSON.stringify(body) : undefined };
      if (opts.cache) init.cache = opts.cache;
      const r = await fetch(base + url, init);
      let data = null;
      try { data = await r.json(); } catch (e) { /* 빈 응답 */ }
      if (root.NexaMenu && root.NexaMenu.auth401) root.NexaMenu.auth401(r, data);  // 허브 로그인이 끊겼으면 로그인 페이지로(허브 중계로 열었을 때)
      return { ok: r.ok, status: r.status, data, headers: r.headers };
    }

    let toastT = 0;
    function toast(msg, ms = opts.toastMs || 2200) {
      const t = $("#toast"); t.textContent = msg; t.classList.add("show");
      if (opts.toastBottom) t.style.bottom = opts.toastBottom();
      clearTimeout(toastT); toastT = setTimeout(() => t.classList.remove("show"), ms);
      if (root.NexaClip && root.NexaClip.bump) root.NexaClip.bump();  // 대기 중인 클립보드 까닭 알림은 이 알림이 보인 뒤로 미룬다(PG-173 후속 · NexaClip 없는 화면은 그냥 지나감)
    }
    function setStatus(kind, text) { const s = $("#status"); s.className = "chip sm " + kind; s.textContent = text; }
    function banner(on, msg) { $("#banner").classList.toggle("show", !!on); if (msg) $("#bannerMsg").textContent = msg; }

    function closeMenu() { if (root.NexaColor) root.NexaColor.dismiss(); document.querySelectorAll(".menu").forEach((m) => m.remove()); }  // 색 고르기 창(.menu.nx-color)은 제 닫기로(상태가 남지 않게)
    /** items: [{label, key, icon, svg(이름 앞 그림 - 이름 칸 안 · 글이 없는 SVG), act, disabled, on, keep}] | "-" | {h: "제목"} | {html, bind(el, menu)} | {label, sub: [items…]} - anchor 요소 아래(또는 {x, y}). o: {id, right}
     *  sub = 묶음 항목(오른쪽에 ›) - 누르면 같은 자리에서 하위 항목으로 바뀌고, 맨 위 '‹ 이름'을 누르면 돌아간다(세 화면 같은 동작) */
    function openMenu(anchor, items, o = {}) {
      closeMenu();
      const m = document.createElement("div"); m.className = "menu";
      const id = o.id || opts.menuId; if (id) m.id = id;
      // 항목 이름 - 같은 낱말이 자리마다 뜻이 다르면(예: 표 묶음 '모양' ↔ 도형 종류 '모양') 항목에 i18n: { en: { label } } 을 달아 사전보다 먼저 쓴다(I18N.pick)
      const lab = (it) => (it.i18n && window.I18N && window.I18N.pick ? window.I18N.pick(it, "label") : it.label);
      // 읽기 프로그램용 - 단추가 있는 메뉴 = role menu · 항목 = menuitem(id 는 aria-activedescendant 가 가리킨다 - 키로 짚어도 실제 초점은 옮기지 않는다: 편집기 선택이 풀리지 않게)
      const mid = "nxm" + (++menuSeq);
      if (items.some((it) => it && it !== "-" && !it.h && !it.html)) m.setAttribute("role", "menu");
      m.innerHTML = items.map((it, i) => it === "-" ? '<hr role="separator">' : it.h ? `<div class="h" role="presentation">${esc(it.h)}</div>` : it.html ? `<div data-i="${i}">${it.html}</div>`
        : `<button data-i="${i}" id="${mid}-${i}" role="menuitem" ${it.disabled ? 'disabled aria-disabled="true"' : ""}${it.sub ? ' data-sub="1" aria-haspopup="true"' : ""}${it.back ? ' data-back="1"' : ""}>${it.on ? "✓ " : ""}${it.icon ? `<span>${it.icon}</span>` : ""}<span>${it.svg || ""}${esc(lab(it))}</span>${it.sub ? '<span class="k">›</span>' : it.key ? `<span class="k">${esc(it.key)}</span>` : ""}</button>`).join("");
      document.body.appendChild(m);
      const rect = anchor && anchor.getBoundingClientRect ? anchor.getBoundingClientRect() : null;
      let x, y;
      if (rect) { x = o.right ? rect.right - m.offsetWidth : rect.left; y = rect.bottom + 4; } else { x = anchor.x; y = anchor.y; }
      x = Math.max(6, Math.min(x, innerWidth - m.offsetWidth - 6));
      if (y + m.offsetHeight > innerHeight - 6) y = Math.max(6, (rect ? rect.top - 4 : y - (opts.menuFlipGap || 0)) - m.offsetHeight);  // 아래에 자리가 없으면 위로
      m.style.left = x + "px"; m.style.top = y + "px";
      if (opts.menuKeepFocus) m.addEventListener("mousedown", (e) => e.preventDefault());
      else m.addEventListener("mousedown", (e) => { if (e.target.closest && e.target.closest("button[data-sub], button[data-back]")) e.preventDefault(); });  // 묶음을 열고 돌아갈 때 초점을 가져가지 않는다 - 눌린 단추가 메뉴와 함께 지워지면 초점이 body 로 떨어져, 닫은 뒤 키가 칸으로 안 갔다
      m.addEventListener("click", (e) => {
        const b = e.target.closest("button[data-i]"); if (!b || b.disabled) return;
        const it = items[+b.dataset.i];
        if (it.sub) {  // 묶음 - 하위 항목은 누른 항목의 높이에서 뜬다(위로 뒤집힌 긴 메뉴에서도 누른 자리 곁에 · 아래가 모자라면 화면 안으로 올린다), 돌아가면 원래 자리
          const at = { x: parseFloat(m.style.left) || 0, y: parseFloat(m.style.top) || 0 }, sub = [{ label: "‹ " + lab(it), back: true, act: () => openMenu(at, items, o) }, "-", ...it.sub];
          const sm = openMenu({ x: at.x, y: Math.max(6, b.getBoundingClientRect().top - 4) }, sub, o);
          const over = sm.getBoundingClientRect().bottom - (innerHeight - 6); if (over > 0) sm.style.top = Math.max(6, parseFloat(sm.style.top) - over) + "px";
          return;
        }
        if (!it.keep && !it.back) closeMenu(); it.act && it.act();
      });
      items.forEach((it, i) => it.bind && it.bind(m.querySelector(`[data-i="${i}"]`), m));
      const onKey = (e) => {  // Esc = 메뉴만 닫는다(화면의 다른 Esc 동작 - 선택 풀기 등 - 으로 넘기지 않는다). 입력 칸이 든 메뉴(색 창 등)는 제 처리에 맡긴다
        if (!m.isConnected) { window.removeEventListener("keydown", onKey, true); return; }
        if (e.isComposing || (e.target && e.target.closest && e.target.closest(".menu input, .menu textarea, .menu select"))) return;
        if (e.key === "Escape") { e.preventDefault(); e.stopImmediatePropagation(); window.removeEventListener("keydown", onKey, true); closeMenu(); if (opts.menuAfterEsc) opts.menuAfterEsc(); return; }  // menuAfterEsc - 화면이 초점을 제자리로 돌릴 기회(시트 격자 등)
        // 키 이동(세 화면 같은 동작) - ↓ ↑ Home End 로 항목을 옮기고 Enter 로 고른다. → = 묶음 열기 · ← = 묶음에서 돌아가기. 꺼진 항목은 건너뛴다.
        // Enter · → · ← 는 키로 항목을 짚은 뒤에만 받는다(짚지 않았으면 화면의 원래 키 동작 그대로). ↓ ↑ Home End 는 짚은 것이 없어도 받는다(menuStep)
        if (e.ctrlKey || e.metaKey || e.altKey || e.shiftKey) return;
        const bs = [...m.querySelectorAll("button[data-i]:not(:disabled)")], cur = m.querySelector("button.kb"), at = bs.indexOf(cur);
        const mark = (b) => { if (cur) cur.classList.remove("kb"); if (b) { b.classList.add("kb"); if (b.id) m.setAttribute("aria-activedescendant", b.id); if (b.scrollIntoView) b.scrollIntoView({ block: "nearest" }); } };
        const eat = () => { e.preventDefault(); e.stopImmediatePropagation(); };
        const subOf = (menuEl, backBtn) => { const name = backBtn.textContent.replace(/^‹\s*/, "").trim(); return [...menuEl.querySelectorAll("button[data-sub]")].find((x) => x.textContent.replace("›", "").trim() === name) || menuEl.querySelector("button[data-sub]"); };  // 돌아왔을 때 나온 묶음을 짚는다
        if (!bs.length) return;
        const to = menuStep(bs.length, at, e.key);  // ↓ ↑ Home End - 짚은 것이 없어도 받는다(열자마자 End = 마지막 항목)
        if (to >= 0) { eat(); mark(bs[to]); }
        else if (at >= 0 && (e.key === "Enter" || (e.key === "ArrowRight" && cur.dataset.sub))) { eat(); const sub = !!cur.dataset.sub || !!cur.dataset.back; cur.click(); if (sub) { const n = document.querySelector(".menu button[data-i]:not(:disabled):not([data-back])") ; const nm = n && n.closest(".menu"); const first = nm && (cur.dataset.back ? subOf(nm, cur) : n); if (first) first.classList.add("kb"); } }
        else if (e.key === "ArrowLeft" && at >= 0) { const back = m.querySelector("button[data-back]"); if (back) { eat(); back.click(); const pm = document.querySelector(".menu"); const f = pm && subOf(pm, back); if (f) f.classList.add("kb"); } }
      };
      window.addEventListener("keydown", onKey, true);  // window 캡처 - document 에 먼저 걸린 리스너(공용 개체 선택 nexa-objects 의 Esc = 선택 풀기)보다 앞서 받아야 메뉴만 닫힌다
      return m;
    }
    /** 엔진(편집기 코드·템플릿)이나 작업 공간 설정(nexa-slide.json - 템플릿·글꼴·로고)이 바뀌었을 때의 안내 - 세 화면이 같은 띠 · 같은 문구 · 같은 단추 · 같은 동작.
     *  띠 = #engNotice(없으면 머리줄 바로 아래에 만든다 - 모양은 nexa-shell.css). 단추 = [새로 고침](고치는 중이면 [저장하고 새로 고침]) · ✕(닫기 - 다음 변경 때 다시 뜬다).
     *  새로 고침은 **저장된 뒤에만** 한다(저장이 안 되면 토스트로 알리고 그대로 둔다 - 고친 것을 잃지 않게).
     *  o: dirty() → 저장 안 한 변경이 있는가 · save() → 저장 시도(async) · onChange?() 띠가 뜨거나 닫힌 뒤(화면 맞춤 다시 재기 등) ·
     *     config?(v) → 설정 변경을 화면이 스스로 다시 적용한다(async - 끝나면 토스트만. 없으면 엔진과 같은 띠로 새로 고침 안내)
     *  돌려주는 것: { check(v) - 판(/api/version · SSE)을 받을 때마다 부른다(처음 본 값이 기준) · shown() } */
    function engineNotice(o) {
      const MSG = { engine: "편집기 코드·템플릿(엔진)이 바뀌었습니다. 새로 고침해야 반영됩니다.", config: "작업 공간 설정(템플릿·글꼴)이 바뀌었습니다. 새로 고침해야 반영됩니다." };
      let el = $("#engNotice"), eng = null, cfg = null;
      if (!el) { el = document.createElement("div"); el.id = "engNotice"; el.setAttribute("role", "status"); const h = $("header"); if (h) h.after(el); else document.body.prepend(el); }
      el.innerHTML = `<span id="engMsg"></span><span class="sp"></span><button type="button" class="chip sm primary" id="engReload">새로 고침</button><button type="button" class="chip sm" id="engClose" title="닫기">✕</button>`;
      const btn = el.querySelector("#engReload"), label = () => { btn.textContent = o.dirty() ? "저장하고 새로 고침" : "새로 고침"; };
      const changed = () => { if (o.onChange) o.onChange(); root.dispatchEvent(new Event("resize")); };
      const show = (kind) => { el.querySelector("#engMsg").textContent = MSG[kind]; el.dataset.kind = kind; label(); el.classList.add("show"); changed(); };
      el.addEventListener("pointerenter", label);  // 띠가 떠 있는 동안 고쳤으면 단추 이름도 따라간다
      btn.addEventListener("click", async () => {
        if (o.dirty()) await o.save();
        if (!o.dirty()) location.reload(); else { label(); toast("저장하지 못했습니다 - 저장된 뒤 다시 누르세요"); }
      });
      el.querySelector("#engClose").addEventListener("click", () => { el.classList.remove("show"); changed(); });
      async function check(v) {
        if (v.engine) { if (eng == null) eng = v.engine; else if (v.engine !== eng) { eng = v.engine; show("engine"); } }
        if (v.config && v.config !== "0") {
          if (cfg == null) cfg = v.config;
          else if (v.config !== cfg) { cfg = v.config; if (o.config) { await o.config(v); toast("작업 공간 설정이 바뀌어 다시 적용했습니다"); } else if (!el.classList.contains("show")) show("config"); }
        }
      }
      return { check, shown: () => el.classList.contains("show") };
    }
    /** 문서 수준 단축키(세 편집기 공용). keys({save}) - Ctrl+S 는 초점이 어디 있든(패널 · 창 · 개체를 고른 뒤 · 칸 편집 중) 저장한다.
     *  문서 bubble 에서 듣는다: 화면이 이미 처리한 키(defaultPrevented)와 스스로 막은 자리(stopPropagation - 매크로 편집 칸)는 건드리지 않는다. */
    function keys(o) {
      document.addEventListener("keydown", (e) => {
        if (e.defaultPrevented || e.altKey || e.isComposing || e.keyCode === 229 || !(e.ctrlKey || e.metaKey)) return;
        const k = (e.key || "").toLowerCase();
        if (k === "s") { if (o.save && !e.shiftKey) { e.preventDefault(); o.save(); } return; }
        // 실행 취소 · 다시 실행(Ctrl+Z · Ctrl+Y · Ctrl+Shift+Z) - 글 편집 상자 · 입력 칸 · 대화상자 안에서는 그쪽 처리기(또는 브라우저)가 맡는다.
        //   o.busy(e) 가 참이면(발표 중 · 창이 떠 있을 때 등 화면마다 다른 조건) 건드리지 않는다
        if ((k !== "z" && k !== "y") || !o.undo || !o.redo) return;
        const t = e.target; if (t && t.closest && t.closest("input, textarea, select, [contenteditable=true], [contenteditable=''], .dlg, .nd-box")) return;
        if (o.busy && o.busy(e)) return;
        e.preventDefault(); if (k === "y" || e.shiftKey) o.redo(); else o.undo();
      });
    }
    return { api, toast, setStatus, banner, closeMenu, openMenu, engineNotice, keys };
  }
  root.NexaShell = { create, planOverflow, unpop };
  root.NexaShell.menuStep = menuStep;  // 메뉴 키 이동 순수 계산 - menu_keys_check 가 쓴다
})(typeof window !== "undefined" ? window : globalThis);
