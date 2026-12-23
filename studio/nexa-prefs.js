/* nexa-slide 옵션 창 공용(NexaPrefs) - 슬라이드 · 페이지 · 시트 편집기와 앱 서랍(menu.js)이 같이 쓴다.
 *   NexaPrefs.app(name)                     이 화면의 편집기 이름(slide · page · sheet) - 저장 키의 가운데 말. 항목을 더하기 전에 한 번
 *   NexaPrefs.add({ id, tab, group, label, help, def, apply, store, later })   항목 하나(켬/끔 체크 하나)
 *       tab   = 왼쪽 탭(기본 "perf" = 성능) · group = 묶음 제목 · label = 이름 · help = 한 줄 설명(끄면 무엇이 빨라지고 무엇을 못 보는지)
 *       def   = 기본값(성능 항목은 모두 true = 켬) · apply(on) = 바뀐 값을 바로 적용(새로 고침 없이)
 *       store = { get() → bool, set(on), key } - 이미 다른 키로 저장되는 기존 스위치(키를 옮기지 않는다 - 그 함수로 읽고 씀)
 *               key = 그 localStorage 키 - 다른 창에서 이 키가 바뀌면(storage 이벤트) apply 를 부르고 열린 창의 체크를 맞춘다
 *       later = true 면 설명 끝에 "다시 열면 적용"(바로 적용할 수 없는 항목)
 *     COMMON 의 id(clipPng · changes · presence · guides)는 이름 · 설명 · 묶음 · 탭을 여기서 채운다(세 화면 같은 글 · guides 는 탭 "edit" = 편집)
 *   NexaPrefs.common({ chgKey, side, live })   공통 세 항목을 한 번에(변경 표시 끄개 키 · 옆 패널 · 실시간 연결을 돌려주는 함수)
 *   NexaPrefs.get(id) → bool(동기 - localStorage 에서 바로 · 값이 없으면 def · 모르는 항목 = true) · set(id, on) · reset(tab) · open(tab, ret) · close() · isOpen() · ready()
 *     open 의 ret = 닫을 때 초점을 돌려줄 요소(없으면 연 때의 초점). 그 요소가 문서에 없거나 보이지 않으면(숨은 서랍 · 닫힌 메뉴의 항목)
 *     ⋯ 더보기 단추(#moreBtn) → ☰ 메뉴 단추(#menuBtn) 가운데 보이는 것으로 준다(초점이 body 로 떨어지지 않게)
 * 저장: localStorage "nexa-perf-<편집기>-<항목>" 에 끈 것만 "0"(켬 = 키 없음 - 기본이 켬이므로). store 를 준 항목은 store 로.
 * 창: 가운데 대화 상자 · 왼쪽 탭 목록 · 오른쪽 묶음별 체크 줄 · 아래 "모두 켜기(기본값)" · "닫기". 체크를 바꾸면 바로 적용.
 *   Esc · 바깥 누름 = 닫기 · ↑↓ = 줄 이동 · Space = 켬/끔 · Tab = 창 안에서만 돈다(포커스가 창 밖으로 나가지 않는다).
 *   바깥 요소에 .dlg - 편집기 키 처리(실행 취소 등 - nexa-shell.js keys)가 창 안의 키를 건드리지 않게. 창의 keydown 은 창에서 멈춘다(편집기 단축키로 새지 않게) */
(function (root) {
  "use strict";
  const KEY = (app, id) => `nexa-perf-${app}-${id}`;
  const esc = (s) => String(s == null ? "" : s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
  const TABS = { perf: "성능", edit: "편집" };  // 편집 = 끄고 켜는 편집 동작(맞춤 안내선 - 0.26.57)
  const GROUP_COMMON = "공통";
  const LSR = (k) => { try { return root.localStorage.getItem(k); } catch (e) { return null; } };
  const LSW = (k, v) => { try { if (v == null) root.localStorage.removeItem(k); else root.localStorage.setItem(k, v); } catch (e) { /* 저장소 없음 - 이번 창에서만 */ } };
  /** 세 화면 공통 항목의 글 - 설명은 "끄면 무엇이 빨라지는지 · 무엇을 못 보는지" */
  const COMMON = {
    clipPng: { label: "복사할 때 그림도 함께 담기", help: "끄면 복사가 빨라집니다. 다른 프로그램에 그림으로 붙여넣을 수 없습니다",
      store: { key: "nexa-clipPng", get: () => LSR("nexa-clipPng") !== "0", set: (on) => LSW("nexa-clipPng", on ? "1" : "0") } },  // nexa-clip.js pngOn 과 같은 키 · 같은 뜻(골라 붙여넣기 창의 스위치와 값을 같이 쓴다)
    changes: { label: "변경 표시", help: "끄면 저장할 때마다 변경 기록을 불러와 표시하지 않아 가벼워집니다. 밖에서 바뀐 곳의 파란 점선과 배지가 나오지 않습니다(변경 탭을 열면 목록은 봅니다)" },
    presence: { label: "함께 보는 사람 표시", help: "끄면 다른 창이 고른 곳의 색 테두리 · 이름을 그리지 않아 가벼워집니다. 내 위치는 계속 보내므로 남에게는 내가 보입니다(머리줄의 '함께' 칩은 그대로)" },
    // 맞춤 안내선(0.26.57) - 세 편집기가 한 값(키 nexa-guides · 끈 것만 "0") · 읽는 곳은 NexaObjects.guidesOn(공용 attach · 슬라이드 표 끌기)
    guides: { tab: "edit", label: "맞춤 안내선", help: "끄면 개체를 옮기거나 크기를 바꿀 때 이웃 개체 · 같은 간격 · 같은 크기에 달라붙지 않고 안내선도 뜨지 않습니다. 격자 맞춤은 그대로입니다(Ctrl 을 누른 채 끌면 늘 자유)",
      store: { key: "nexa-guides", get: () => LSR("nexa-guides") !== "0", set: (on) => LSW("nexa-guides", on ? null : "0") } },
  };
  const items = new Map(), cache = new Map();
  let APP = "", back = null, tabNow = "perf", prevFocus = null;
  const call = (f, ...a) => { try { return f && f(...a); } catch (e) { return undefined; } };
  /** 선택자 안의 값 - 이 모듈의 CSS(창 꾸밈 글)가 전역 CSS 를 가리므로 root.CSS.escape 로 */
  const cssq = (s) => (root.CSS && root.CSS.escape ? root.CSS.escape(s) : String(s).replace(/["\\]/g, "\\$&"));

  function app(name) { APP = String(name || ""); cache.clear(); }
  function add(it) {
    if (!it || !it.id) return null;
    const c = COMMON[it.id] || {};
    const o = Object.assign({ tab: "perf", group: c.label ? GROUP_COMMON : "", def: true }, c, it);
    if (!o.store && c.store && !it.store) o.store = c.store;
    items.set(o.id, o); cache.delete(o.id);
    if (back) draw();
    return o;
  }
  function get(id) {
    const o = items.get(id), def = o ? o.def !== false : true;
    if (o && o.store) { const v = call(o.store.get); return v === undefined ? def : !!v; }
    if (cache.has(id)) return cache.get(id);
    if (!APP) return def;
    const raw = LSR(KEY(APP, id)), v = raw === "0" ? false : raw === "1" ? true : def;
    cache.set(id, v);
    return v;
  }
  function set(id, on) {
    on = !!on;
    const o = items.get(id); if (!o) return;
    if (o.store) call(o.store.set, on);
    else { if (APP) LSW(KEY(APP, id), on === (o.def !== false) ? null : on ? "1" : "0"); cache.set(id, on); }  // 기본값이면 키를 지운다(기본 켬 → 끈 것만 "0")
    call(o.apply, on);
    if (back) syncBoxes();
  }
  function reset(tab) {
    for (const o of items.values()) if (!tab || o.tab === tab) { const d = o.def !== false; if (get(o.id) !== d) set(o.id, d); }
  }
  /** 공통 세 항목 - chgKey = 변경 표시 끄개의 localStorage 키(nexa-side.js keys.off · 앞말 "nexa-" 까지) · side() → setOff(off) 가 있는 옆 패널 · live() → redraw() 가 있는 실시간 연결 */
  function common(o) {
    add({ id: "clipPng" });
    add({ id: "changes", store: { key: o.chgKey, get: () => LSR(o.chgKey) !== "1", set: (on) => LSW(o.chgKey, on ? null : "1") },
      apply: (on) => { const s = call(o.side); if (s && s.setOff) s.setOff(!on); } });
    add({ id: "presence", apply: () => { const l = call(o.live); if (l && l.redraw) l.redraw(); } });
    add({ id: "guides" });  // 탭 '편집' - 다음 끌기부터(끄는 중에는 시작 때 값)
  }
  const ready = () => items.size > 0;
  const isOpen = () => !!back;

  // ---------------------------------------------------------------- 창
  const CSS = `.nxp-back.dlg{position:fixed;inset:0;z-index:9000;background:rgba(0,0,0,.32);display:grid;place-items:center;width:auto;padding:0;border-radius:0;box-shadow:none}
.nxp-dlg{background:var(--card,#fff);color:var(--ink,#1f1b1b);border-radius:16px;box-shadow:var(--sh2,0 12px 40px rgba(0,0,0,.28));width:min(640px,calc(100vw - 32px));max-height:calc(100vh - 48px);display:flex;flex-direction:column;font-size:13px;line-height:1.5;outline:none}
.nxp-dlg h3{margin:0;padding:16px 20px 8px;font-size:16px}
.nxp-main{display:flex;min-height:0;flex:1;border-top:1px solid var(--tone2,#ece8e8);border-bottom:1px solid var(--tone2,#ece8e8)}
.nxp-tabs{flex:none;width:120px;padding:8px;display:flex;flex-direction:column;gap:2px;border-right:1px solid var(--tone2,#ece8e8)}
.nxp-tabs button{text-align:left;padding:6px 10px;border:0;border-radius:8px;background:transparent;color:inherit;font:inherit;cursor:pointer}
.nxp-tabs button[aria-selected=true]{background:var(--tone,#f2efef);font-weight:700}
.nxp-page{flex:1;overflow-y:auto;padding:10px 18px 14px}
.nxp-intro{color:var(--ink2,#534343);font-size:12px;margin:0 0 6px}
.nxp-page h4{margin:12px 0 4px;font-size:12px;color:var(--ink2,#534343)}
.nxp-row{display:flex;gap:10px;align-items:flex-start;padding:6px 8px;border-radius:8px;cursor:pointer}
.nxp-row:hover{background:var(--tone,#f2efef)}
.nxp-row input{margin:3px 0 0;flex:none;accent-color:var(--p,#a91f24)}
.nxp-row input:focus-visible{outline:2px solid var(--p,#a91f24);outline-offset:2px}
.nxp-row span{display:flex;flex-direction:column;gap:1px}
.nxp-row small{color:var(--ink2,#534343);font-size:12px}
.nxp-foot{display:flex;justify-content:flex-end;gap:8px;padding:10px 16px}
.nxp-foot button{padding:6px 14px;border-radius:999px;border:1px solid var(--line,#d8c2c0);background:transparent;color:inherit;cursor:pointer;font:inherit}
.nxp-foot button.pri{background:var(--p,#a91f24);border-color:var(--p,#a91f24);color:#fff}
.nxp-foot button:focus-visible,.nxp-tabs button:focus-visible{outline:2px solid var(--p,#a91f24);outline-offset:2px}`;
  /** 지금 화면에 보이는 묶음 - 공통이 먼저, 그다음 더한 차례 */
  function groups(tab) {
    const out = new Map();
    for (const o of items.values()) { if (o.tab !== tab) continue; const g = o.group || ""; if (!out.has(g)) out.set(g, []); out.get(g).push(o); }
    const ks = [...out.keys()].sort((a, b) => (b === GROUP_COMMON) - (a === GROUP_COMMON));
    return ks.map((k) => [k, out.get(k)]);
  }
  function tabsOf() { const ts = []; for (const o of items.values()) if (!ts.includes(o.tab)) ts.push(o.tab); return ts; }
  function draw() {
    const box = back.querySelector(".nxp-dlg"), ts = tabsOf();
    if (!ts.includes(tabNow)) tabNow = ts[0] || "perf";
    box.querySelector(".nxp-tabs").innerHTML = ts.map((t) => `<button type="button" role="tab" data-tab="${esc(t)}" aria-selected="${t === tabNow}" tabindex="${t === tabNow ? 0 : -1}">${esc(TABS[t] || t)}</button>`).join("");
    const pg = box.querySelector(".nxp-page");
    pg.setAttribute("aria-label", TABS[tabNow] || tabNow);
    pg.innerHTML = (tabNow === "perf" ? `<p class="nxp-intro">끄면 그 기능을 쓰지 않아 화면이 가벼워집니다. 문서 내용 · 저장 · 내보내기 결과는 바뀌지 않습니다.</p>` : "")
      + groups(tabNow).map(([g, list]) => `<section>${g ? `<h4>${esc(g)}</h4>` : ""}${list.map((o) => `<label class="nxp-row"><input type="checkbox" data-pref="${esc(o.id)}"${get(o.id) ? " checked" : ""}><span><b>${esc(o.label)}</b><small>${esc(o.help || "")}</small>${o.later ? "<small>다시 열면 적용</small>" : ""}</span></label>`).join("")}</section>`).join("");
  }
  function syncBoxes() { for (const b of back.querySelectorAll("input[data-pref]")) b.checked = get(b.dataset.pref); }
  const focusables = () => [...back.querySelectorAll("button, input")].filter((e) => !e.disabled && e.tabIndex !== -1 && e.offsetParent !== null);
  function onKey(e) {
    e.stopPropagation();  // 창 안의 키는 편집기 단축키로 가지 않는다
    if (e.key === "Escape") { e.preventDefault(); close(); return; }
    if (e.key === "Tab") {  // 포커스가 창 안에서만 돈다
      const f = focusables(); if (!f.length) return;
      const i = f.indexOf(document.activeElement), n = e.shiftKey ? (i <= 0 ? f.length - 1 : i - 1) : (i < 0 || i === f.length - 1 ? 0 : i + 1);
      e.preventDefault(); f[n].focus(); return;
    }
    const a = document.activeElement;
    if ((e.key === "ArrowDown" || e.key === "ArrowUp") && a && a.matches && a.matches("input[data-pref], .nxp-tabs button")) {  // 같은 목록 안에서 위아래로
      const list = [...back.querySelectorAll(a.matches("input[data-pref]") ? "input[data-pref]" : ".nxp-tabs button")], i = list.indexOf(a), d = e.key === "ArrowDown" ? 1 : -1;
      e.preventDefault(); list[(i + d + list.length) % list.length].focus();
      if (!a.matches("input[data-pref]")) { tabNow = document.activeElement.dataset.tab; draw(); back.querySelector(`.nxp-tabs [data-tab="${cssq(tabNow)}"]`).focus(); }
      return;
    }
    if (e.key === "Enter" && a && a.matches && a.matches("input[data-pref]")) { e.preventDefault(); a.click(); }  // Enter 도 켬/끔(Space 와 같게)
  }
  /** 초점을 줄 수 있게 보이는가 - 문서 안 · 상자가 있음(display:none 조상이면 getClientRects 가 빈다) · body 는 아님 */
  function shown(el) {
    const doc = root.document;
    if (!el || !el.focus || el === doc.body || !doc.contains(el)) return false;
    try { return el.getClientRects().length > 0; } catch (e) { return false; }
  }
  /** 닫을 때 초점을 돌려줄 곳 - 연 때의 요소가 숨었으면 ⋯ 더보기 → ☰ 메뉴 단추 가운데 보이는 것(없으면 null = 그대로) */
  function backTarget(el) {
    if (shown(el)) return el;
    for (const sel of ["#moreBtn", "#menuBtn"]) { const b = root.document.querySelector(sel); if (shown(b)) return b; }
    return null;
  }
  function open(tab, ret) {
    if (!ready()) return;
    if (tab) tabNow = tab;
    if (back) { draw(); return; }
    const doc = root.document;
    if (!doc.getElementById("nxp-css")) { const st = doc.createElement("style"); st.id = "nxp-css"; st.textContent = CSS; doc.head.appendChild(st); }
    prevFocus = ret || doc.activeElement;
    back = doc.createElement("div"); back.className = "nxp-back dlg";  // .dlg - 화면의 키 처리가 창 안의 키를 건드리지 않게(공용 가드 · nexa-clip.js 골라 붙여넣기 창과 같다)
    back.innerHTML = `<div class="nxp-dlg" role="dialog" aria-modal="true" aria-labelledby="nxpTitle"><h3 id="nxpTitle">옵션</h3><div class="nxp-main"><div class="nxp-tabs" role="tablist" aria-orientation="vertical"></div><div class="nxp-page" role="tabpanel"></div></div>`
      + `<div class="nxp-foot"><button type="button" data-reset>모두 켜기(기본값)</button><button type="button" class="pri" data-close>닫기</button></div></div>`;
    draw();
    back.addEventListener("keydown", onKey);
    back.addEventListener("mousedown", (e) => { if (e.target === back) { e.preventDefault(); close(); } });  // 바깥 누름 = 닫기
    back.addEventListener("change", (e) => { const b = e.target.closest && e.target.closest("input[data-pref]"); if (b) set(b.dataset.pref, b.checked); });
    back.addEventListener("click", (e) => {
      const t = e.target.closest && e.target.closest("button"); if (!t) return;
      if (t.hasAttribute("data-close")) close();
      else if (t.hasAttribute("data-reset")) reset(tabNow);
      else if (t.dataset.tab) { tabNow = t.dataset.tab; draw(); const nb = back.querySelector(`.nxp-tabs [data-tab="${cssq(tabNow)}"]`); if (nb) nb.focus(); }
    });
    doc.body.appendChild(back);
    const first = back.querySelector("input[data-pref]") || back.querySelector("[data-close]"); if (first) first.focus();
  }
  function close() {
    if (!back) return;
    back.remove(); back = null;
    const to = backTarget(prevFocus);
    if (to) try { to.focus(); } catch (e) { /* 그대로 */ }
    prevFocus = null;
  }
  /** 다른 창(탭)에서 바꾼 값 - 기억을 버리고 바로 적용. 이 편집기의 새 키(nexa-perf-<편집기>-<항목>) 또는 store.key(기존 키 - langTag · rail · clipPng · 변경 표시).
   *  기존 키를 쓰던 코드는 storage 이벤트를 따로 받지 않으므로 여기서 한 번만 적용한다 */
  function onStorage(e) {
    if (!e || !e.key || !APP) return;
    let o = null;
    if (e.key.indexOf(KEY(APP, "")) === 0) { o = items.get(e.key.slice(KEY(APP, "").length)); if (o && o.store) o = null; }
    else for (const x of items.values()) if (x.store && x.store.key === e.key) { o = x; break; }
    if (!o) return;
    cache.delete(o.id); call(o.apply, get(o.id)); if (back) syncBoxes();
  }
  if (root.addEventListener) root.addEventListener("storage", onStorage);
  root.NexaPrefs = { app, add, get, set, reset, common, open, close, isOpen, ready, COMMON, KEY, items: () => [...items.values()], groups, backTarget };
})(typeof window !== "undefined" ? window : globalThis);
