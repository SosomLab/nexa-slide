// nexa-color.js - 색 고르기(공용 컴포넌트) - 세 편집기가 같은 창으로 색을 고른다(글자색 · 형광 · 채우기 · 선 …).
//   NexaColor.open(anchor, opts) - anchor 아래에 뜬다(자리가 없으면 위로). 누름이 끝난 뒤(다음 틱)에 뜬다.
//     opts: value(지금 값 - 견본에 표시) · groups {묶음 이름: [토큰 이름…]}(테마 색 - 없으면 표준 색만) · color(값) → CSS 색(토큰 풀기 - 없으면 값 그대로) ·
//           presets [hex…](표준 색 - 기본 STD) · allowNone(기본 true) · noneLabel · custom(직접 고르기 - 기본 true) ·
//           onPick(값 | null)  값 = 토큰 이름 또는 "#rrggbb"(소문자) · null = 색 없음 · onClose(picked) 창이 닫힌 뒤(고르지 않고 닫혀도)
//   창을 눌러도 글 편집 상자의 선택·초점을 뺏지 않는다(mousedown 기본 동작을 막는다). 직접 고르기의 색 입력만 초점을 가져간다 -
//   그동안 글 편집기가 "초점을 잃었으니 편집 끝"으로 보지 않게 NexaColor.busy() 로 알린다.
//   NexaColor.close() · NexaColor.busy() → 창이 떠 있는가 · NexaColor.STD
//   최근 쓴 색: 표준 색에 없는 색(직접 고른 색)을 고르면 localStorage "nexa-recent-colors" 에 8개까지 적고, 세 편집기의 색 창에 '최근 쓴 색' 줄로 보인다(opts.recent === false 면 숨김).
//   opts.z = 창의 z-index(대화 상자 위에 띄울 때)
//   견본 단추 = [data-nc](= [data-c] - 슬라이드의 옛 팔레트 메뉴와 같은 이름) · 테마 색 묶음 = .nx-pal.pal
(function (root) {
  "use strict";
  const STD = ["#000000", "#434343", "#7f7f7f", "#bfbfbf", "#ffffff", "#c00000", "#e5484d", "#f59e0b",
    "#ffd400", "#22a06b", "#0b8f8f", "#1a73e8", "#0b4a9e", "#7c3aed", "#c026d3", "#8b5e34"];
  const esc = (s) => String(s == null ? "" : s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
  const LS_RECENT = "nexa-recent-colors", RECENT_MAX = 8, HEX6 = /^#[0-9a-f]{6}$/;
  function recent() { try { const a = JSON.parse(root.localStorage.getItem(LS_RECENT) || "[]"); return Array.isArray(a) ? a.filter((x) => typeof x === "string" && HEX6.test(x)).slice(0, RECENT_MAX) : []; } catch (e) { return []; } }
  function remember(v) { const x = String(v || "").toLowerCase(); if (!HEX6.test(x)) return; try { root.localStorage.setItem(LS_RECENT, JSON.stringify([x, ...recent().filter((y) => y !== x)].slice(0, RECENT_MAX))); } catch (e) { /* 저장소를 못 쓰면 기억하지 않는다 */ } }
  let cur = null, pending = null;  // cur = {el, off(), opts} 떠 있는 창 · pending = 띄우려고 기다리는 중(누름이 끝난 뒤 띄운다)

  function close(picked, keepPending) {
    if (!keepPending) pending = null;
    const c = cur; if (!c) return;
    cur = null; c.off(); c.el.remove();
    if (c.opts.onClose) c.opts.onClose(!!picked);
  }
  /** 밖에서 창 요소만 지워졌으면(다른 메뉴 닫기 등) 남은 상태를 정리한다 */
  function sweep() { if (cur && !cur.el.isConnected) close(false); }
  /** 창을 띄운다 - 단추를 누른 그 mousedown/click 이 문서까지 다 올라간 뒤(다음 틱)에 띄운다: 화면의 "메뉴 밖을 누르면 닫기"가 방금 띄운 창을 바로 지우지 않게 */
  function open(anchor, opts = {}) {
    close(false);
    const tok = {}; pending = tok;
    setTimeout(() => { if (pending !== tok) return; pending = null; show(anchor, opts); }, 0);
  }
  function show(anchor, opts) {
    const d = document, css = opts.color || ((v) => v), raw = opts.value == null ? "" : String(opts.value), val = /^#[0-9a-f]{8}$/i.test(raw) ? raw.slice(0, 7) : raw;  // #RRGGBBAA 는 색 부분으로 견준다(투명도는 부르는 쪽이 다룬다)
    const m = d.createElement("div"); m.className = "menu nx-color";
    const sw = (v, title) => `<button type="button" data-nc="${esc(v)}" data-c="${esc(v)}" class="${String(v).toLowerCase() === val.toLowerCase() ? "on" : ""}" title="${esc(title || v)}" style="background:${esc(css(v))}"></button>`;
    let h = "";
    if (opts.allowNone !== false) h += `<button type="button" data-nc-none="1">${val ? "" : "✓ "}${esc(opts.noneLabel || "색 없음")}</button>`;
    for (const [g, names] of Object.entries(opts.groups || {})) h += `<div class="h">${esc(g)}</div><div class="nx-pal pal">${names.map((n) => sw(n, n + " " + css(n))).join("")}</div>`;
    const std = (opts.presets || STD).map((x) => String(x).toLowerCase());
    h += `<div class="h">표준 색</div><div class="nx-pal">${(opts.presets || STD).map((x) => sw(x)).join("")}</div>`;
    const rc = opts.recent === false ? [] : recent().filter((x) => !std.includes(x));
    if (rc.length) h += `<div class="h">최근 쓴 색</div><div class="nx-pal nx-recent">${rc.map((x) => sw(x)).join("")}</div>`;
    const hex = /^#[0-9a-f]{6}$/i.test(css(val) || "") ? css(val) : "#c8553d";
    if (opts.custom !== false) h += `<div class="h">직접 고르기</div><div class="nx-pal-custom"><input type="color" value="${esc(hex)}" aria-label="색 직접 고르기"><button type="button" class="chip sm" data-nc-apply="1">이 색 쓰기</button></div>`;
    m.innerHTML = h;
    if (opts.z) m.style.zIndex = String(opts.z);
    d.body.appendChild(m);
    const r = anchor && anchor.getBoundingClientRect ? anchor.getBoundingClientRect() : null;
    let x = r ? r.left : (anchor && anchor.x) || 0, y = r ? r.bottom + 4 : (anchor && anchor.y) || 0;
    x = Math.max(6, Math.min(x, root.innerWidth - m.offsetWidth - 6));
    if (y + m.offsetHeight > root.innerHeight - 6) y = Math.max(6, (r ? r.top - 4 : y) - m.offsetHeight);
    m.style.left = x + "px"; m.style.top = y + "px";
    const pick = (v) => { const f = opts.onPick; if (v && !std.includes(String(v).toLowerCase())) remember(v); close(true); if (f) f(v); };  // 표준 색에 없는 #rrggbb 만 '최근 쓴 색'에 남는다(토큰 이름은 남기지 않는다)
    m.addEventListener("mousedown", (e) => { if (!e.target.closest("input")) e.preventDefault(); });  // 글 편집 상자의 선택·초점을 지킨다
    m.addEventListener("click", (e) => {
      const b = e.target.closest("button"); if (!b) return;
      if (b.dataset.ncNone) pick(null);
      else if (b.dataset.ncApply) pick(m.querySelector("input[type=color]").value.toLowerCase());
      else if (b.dataset.nc !== undefined) pick(b.dataset.nc);
    });
    const out = (e) => { if (cur && !cur.el.contains(e.target) && !(anchor && anchor.contains && anchor.contains(e.target))) close(false); };
    const key = (e) => { if (e.key === "Escape" && cur) { e.preventDefault(); e.stopPropagation(); close(false); } };
    d.addEventListener("mousedown", out, true); d.addEventListener("keydown", key, true);
    cur = { el: m, opts, off: () => { d.removeEventListener("mousedown", out, true); d.removeEventListener("keydown", key, true); } };
    return m;
  }
  // dismiss = 떠 있는 창만 닫는다(띄우려고 기다리는 것은 그대로) - 화면의 "메뉴 닫기"(공용 closeMenu)가 부른다: 창을 연 바로 그 누름에서 불려도 예약한 열기를 지우지 않게
  root.NexaColor = { open, close: () => close(false), dismiss: () => close(false, true), busy: () => { sweep(); return !!cur || !!pending; }, STD };
})(typeof window !== "undefined" ? window : globalThis);
