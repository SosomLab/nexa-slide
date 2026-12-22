/* nexa-slide 기능 찾기 + 넣기 공용(NexaCmd) - 슬라이드 · 페이지 · 시트 편집기와 앱 서랍(menu.js)이 같이 쓴다.
 *   NexaCmd.app(name, cfg)   이 화면의 편집기 이름(slide · page · sheet)과 화면 도우미 - 명령을 더하기 전에 한 번
 *       cfg.openMenu(anchor, items, o) · cfg.closeMenu()   화면의 메뉴(nexa-shell.js) - 넣기 패널은 이 메뉴 안에 뜬다(슬라이드 #menu .inspanel 그대로)
 *       cfg.recentKey   최근 쓴 것의 localStorage 키(기본 nexa-cmd-recent-<편집기> · 슬라이드는 전의 nexa-cmd-recent 를 그대로)
 *       cfg.off()       지금은 열지 않는가(발표 중 · 다른 창이 떠 있을 때) · cfg.refocus()  실행 뒤 초점이 body 면 부른다(시트 = 격자로)
 *       cfg.placeholder · cfg.insPlaceholder · cfg.insHint   창 · 패널 안내 글(없으면 기본 글)
 *   NexaCmd.add(list | () => list)   명령 [{ id, label, group, key, kw, icon, run, disabled, why, ins, insKey }]
 *       group = 기능 찾기 창의 묶음 머리 · key = 보이기만 하는 단축키 · kw = 찾을 낱말(한국어 + 영어 - 이름과 함께 찾는다)
 *       icon = 넣기 타일 · 창 줄 앞의 글자/기호(HTML 가능 - 슬라이드 도형 그림) · disabled = () => 지금 못 쓰는가(true 면 흐리게 + why = 까닭)
 *       ins = 넣기 패널의 묶음 이름(없으면 패널에 안 보임) · insKey = 타일의 data-ins(기본 = id 에서 앞의 "ins:" 를 뺀 것)
 *       함수를 주면 창 · 패널을 열 때마다 불러 그때의 목록을 쓴다(지금 고른 요소에 따라 바뀌는 항목)
 *   NexaCmd.list() → 정리한 명령(disabled 는 불 값) · search(q, list) · recent() · remember(id) · sorted(list)
 *   NexaCmd.open(ret) · close() · isOpen() · ready()   기능 찾기 창(#cmdpal - 슬라이드의 명령 팔레트를 옮긴 것: 같은 id · class)
 *   NexaCmd.insert(btn, o)   넣기 패널(검색 칸 + 묶음 타일 - 슬라이드 ＋ 넣기 패널을 옮긴 것: .inspanel · .insq · .insg[data-g] · .tile[data-ins])
 * 여는 길(세 화면 같다): Alt+Q(글 입력 중에도) · 머리줄 🔍(#cmdBtn) · ⋯ 더보기 맨 위 '기능 찾기…' · ☰ 서랍 '기능 찾기'.
 * 찾기 규칙(전의 슬라이드 팔레트 그대로): 친 글(소문자)이 이름 또는 kw 에 들어 있으면 · 최근 쓴 것(8개)이 위 · 못 쓰는 항목도 보이되 흐리게(Enter 해도 실행 안 함).
 * 초점: 열면 검색 칸 · Esc/바깥 누름으로 닫으면 연 단추(없거나 숨었으면 ⋯ → ☰ - nexa-prefs.js backTarget 과 같은 규칙) ·
 *   실행할 때는 연 때의 편집 자리(글 편집 상자의 커서 · 시트 격자 입력)로 먼저 돌려준 뒤 실행한다 - 커서 자리에 넣는 명령(표 · 목차 · 기호)이 자리를 잃지 않게 */
(function (root) {
  "use strict";
  const esc = (s) => String(s == null ? "" : s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
  const LSR = (k) => { try { return root.localStorage.getItem(k); } catch (e) { return null; } };
  const LSW = (k, v) => { try { root.localStorage.setItem(k, v); } catch (e) { /* 저장소 없음 - 이번 창에서만 */ } };
  const call = (f, ...a) => { try { return typeof f === "function" ? f(...a) : f; } catch (e) { return undefined; } };
  const RECENT_N = 8, SHOW_N = 60, HEAD_RECENT = "최근 쓴 것";
  const TXT = {
    ph: "무엇을 할까요? 기능 이름을 치세요 - 예: 화살표, 정렬, 목차 (↑↓ 고르고 Enter)",
    insPh: "무엇을 넣을까요? 예: 화살표, 차트, 그림  (Enter = 첫 항목)",
    insHint: "기능 찾기 <kbd>Alt</kbd>+<kbd>Q</kbd> 에서도 넣을 수 있습니다",
    empty: "찾는 것이 없습니다", title: "기능 찾기", insTitle: "넣기",
  };
  let APP = "", CFG = {}, back = null, ctx = null;
  const providers = [];

  function app(name, cfg) { APP = String(name || ""); CFG = cfg || {}; bindButton(); }
  function add(x) { if (x) providers.push(x); return x; }
  const recentKey = () => CFG.recentKey || `nexa-cmd-recent-${APP || "app"}`;
  function recent() { return (LSR(recentKey()) || "").split(",").filter(Boolean); }
  function remember(id) { if (id) LSW(recentKey(), [id, ...recent().filter((x) => x !== id)].slice(0, RECENT_N).join(",")); }
  /** 명령 하나 정리 - 못 쓰는가는 지금 값으로(불 값) · 찾을 낱말은 소문자 */
  function norm(c) {
    if (!c || !c.id || !c.label) return null;
    const dis = !!call(c.disabled);
    return { ...c, label: String(c.label), group: c.group || "", key: c.key || "", kw: String(c.kw || "").toLowerCase(), disabled: dis, why: dis ? c.why || "" : "", insKey: c.insKey || String(c.id).replace(/^ins:/, "") };
  }
  function list() {
    const out = [], seen = new Set();
    for (const p of providers) {
      const arr = typeof p === "function" ? call(p) : p;
      for (const c of arr || []) { const n = norm(c); if (n && !seen.has(n.id)) { seen.add(n.id); out.push(n); } }
    }
    return out;
  }
  /** 최근 쓴 것이 위(최근일수록 위 · 나머지는 더한 차례 그대로 - 전의 슬라이드 팔레트와 같은 셈) */
  function sorted(all) {
    const rc = recent(), score = (c) => { const i = rc.indexOf(c.id); return i >= 0 ? rc.length - i : 0; };
    return all.map((c, i) => [c, i]).sort((a, b) => (score(b[0]) - score(a[0])) || (a[1] - b[1])).map(([c]) => c);
  }
  const hit = (c, t) => !t || c.label.toLowerCase().includes(t) || c.kw.includes(t);
  function search(q, all) { const t = String(q || "").trim().toLowerCase(); return (all || list()).filter((c) => hit(c, t)); }
  const ready = () => providers.length > 0;
  const isOpen = () => !!back;

  // ---------------------------------------------------------------- 초점 - 연 자리를 기억했다가 돌려준다
  const doc = () => root.document;
  function shown(el) {
    const d = doc();
    if (!el || !el.focus || el === d.body || !d.contains(el)) return false;
    try { return el.getClientRects().length > 0; } catch (e) { return false; }
  }
  /** 닫을 때 초점을 돌려줄 곳 - 연 단추가 숨었으면 ⋯ 더보기 → ☰ 메뉴 단추 가운데 보이는 것(nexa-prefs.js 와 같은 규칙) */
  function backTarget(el) {
    if (shown(el)) return el;
    for (const sel of ["#moreBtn", "#menuBtn"]) { const b = doc().querySelector(sel); if (shown(b)) return b; }
    return null;
  }
  const isField = (el) => !!el && (/^(INPUT|TEXTAREA|SELECT)$/.test(el.tagName || "") || !!el.isContentEditable);
  /** 연 때의 편집 자리 - 초점 요소 · 글 선택(범위) · 범위를 품은 글 편집 상자 */
  function grab(ret) {
    const d = doc(), a = d.activeElement, sel = root.getSelection ? root.getSelection() : null, ranges = [];
    if (sel) for (let i = 0; i < sel.rangeCount; i++) ranges.push(sel.getRangeAt(i).cloneRange());
    let host = null;
    if (ranges.length) { let n = ranges[0].startContainer; if (n && n.nodeType !== 1) n = n.parentNode; while (n && n.nodeType === 1 && !n.isContentEditable) n = n.parentNode; host = n && n.nodeType === 1 && n.isContentEditable ? n : null; if (host) while (host.parentNode && host.parentNode.isContentEditable) host = host.parentNode; }
    return { ret: ret || a, el: a, ranges, host };
  }
  /** 실행 앞 - 연 때의 편집 자리로(글 편집 상자 = 커서까지 · 입력 칸 = 초점만). 편집 자리가 없으면 그대로(전처럼 body) */
  function settle(c) {
    if (!c) return;
    try {
      if (c.host && c.host.isConnected && c.ranges.length) {
        c.host.focus({ preventScroll: true });
        const sel = root.getSelection(); sel.removeAllRanges(); for (const r of c.ranges) if (r.startContainer.isConnected) sel.addRange(r);
      } else if (isField(c.el) && shown(c.el)) c.el.focus({ preventScroll: true });
    } catch (e) { /* 자리를 못 돌려도 실행은 한다 */ }
  }
  function giveBack(c) { const to = c && backTarget(c.ret); if (to) try { to.focus({ preventScroll: true }); } catch (e) { /* 그대로 */ } }
  function after() { root.setTimeout(() => { if (doc().activeElement === doc().body && CFG.refocus) call(CFG.refocus); }, 0); }
  function runCmd(c, how) {
    if (!c || c.disabled) return false;
    remember(c.id); settle(how); call(c.run); after();
    return true;
  }

  // ---------------------------------------------------------------- 꾸밈(슬라이드 index.html 의 #cmdpal · .menu .inspanel 규칙이 먼저 - :where 로 무게 0)
  const CSS = `:where(#cmdpal){position:fixed;inset:0;background:rgba(0,0,0,.25);z-index:9000;display:flex;align-items:flex-start;justify-content:center;padding-top:12vh}
:where(#cmdpal) .box{width:min(560px,92vw);background:var(--card,#fff);color:var(--ink,#1f1b1b);border-radius:14px;box-shadow:0 12px 40px rgba(0,0,0,.3);overflow:hidden;font-size:13.5px}
:where(#cmdpal) input{width:100%;box-sizing:border-box;border:0;border-bottom:1px solid var(--line,#d8c2c0);padding:14px 16px;font:inherit;font-size:15px;outline:none;background:transparent;color:inherit}
:where(#cmdpal) .list{max-height:50vh;overflow-y:auto;padding:6px}
:where(#cmdpal) .it{display:flex;align-items:center;gap:10px;padding:7px 10px;border-radius:8px;cursor:pointer}
:where(#cmdpal) .it.on,:where(#cmdpal) .it:hover{background:var(--tone,#f2efef)}
:where(#cmdpal) .it.dis{opacity:.45}
:where(#cmdpal) .it .l{flex:1}
:where(#cmdpal) .it .k{color:var(--ink2,#534343);font:11.5px Consolas,monospace}
:where(#cmdpal) .empty{padding:14px;color:var(--ink2,#534343);text-align:center}
#cmdpal .gh{padding:8px 10px 2px;color:var(--ink2,#534343);font-size:11.5px;font-weight:700}
#cmdpal .it .ic{width:22px;flex:none;text-align:center;color:var(--p,#a91f24);display:inline-flex;justify-content:center}
#cmdpal .it .ic svg{width:20px;height:16px}
#cmdpal .it .why{color:var(--ink2,#534343);font-size:11.5px}
:where(.menu) .inspanel{width:min(460px,92vw)}
:where(.menu) .insq{width:100%;box-sizing:border-box;border:1px solid var(--line,#d8c2c0);border-radius:10px;padding:8px 12px;font:inherit;font-size:13px;margin:2px 0 6px}
:where(.menu) .insq:focus{outline:2px solid var(--pc,#ffdad6);border-color:var(--p,#a91f24)}
:where(.menu) .inspanel .h{padding:6px 8px 2px;font-size:11.5px;color:var(--ink2,#534343);font-weight:700}
:where(.menu) .instiles{display:grid;grid-template-columns:repeat(auto-fill,minmax(72px,1fr));gap:4px;padding:0 2px 6px}
:where(.menu) .tile{display:flex;flex-direction:column;align-items:center;justify-content:center;gap:3px;width:auto;height:64px;border:1px solid transparent;border-radius:10px;padding:4px 2px;background:var(--tone,#f2efef);color:var(--ink,#1f1b1b);cursor:pointer}
:where(.menu) .tile:hover,:where(.menu) .tile:focus-visible{border-color:var(--p,#a91f24);background:#fff}
:where(.menu) .tile:disabled{opacity:.45;cursor:default}
:where(.menu) .tile .ic{font-size:18px;line-height:1;color:var(--p,#a91f24);display:flex;align-items:center;height:26px}
:where(.menu) .tile .lb{font-size:11px;line-height:1.15;color:var(--ink2,#534343);overflow:hidden;max-width:100%;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;text-align:center;word-break:keep-all}`;
  function css() { const d = doc(); if (d.getElementById("nxq-css")) return; const st = d.createElement("style"); st.id = "nxq-css"; st.textContent = CSS; d.head.appendChild(st); }

  // ---------------------------------------------------------------- 기능 찾기 창
  function open(ret) {
    if (back) { close(); return; }  // 다시 누르면(Alt+Q · 🔍) 닫는다
    if (!ready() || call(CFG.off)) return;
    if (CFG.closeMenu) call(CFG.closeMenu);
    css();
    const d = doc(); ctx = grab(ret);
    back = d.createElement("div"); back.id = "cmdpal";
    back.innerHTML = `<div class="box" role="dialog" aria-modal="true" aria-label="${esc(TXT.title)}"><input type="search" placeholder="${esc(CFG.placeholder || TXT.ph)}" autocomplete="off" spellcheck="false" role="combobox" aria-expanded="true" aria-autocomplete="list" aria-controls="cmdpalList" aria-label="${esc(TXT.title)}"><div class="list" id="cmdpalList" role="listbox" aria-label="${esc(TXT.title)}"></div></div>`;
    d.body.appendChild(back);
    const q = back.querySelector("input"), box = back.querySelector(".list"), items = sorted(list()), rc = recent();
    let cur = 0, show = [];
    const render = () => {
      const t = q.value.trim().toLowerCase();
      show = items.filter((c) => hit(c, t)).slice(0, SHOW_N);
      cur = Math.max(0, Math.min(cur, show.length - 1));
      let prev = null, html = "";
      show.forEach((c, i) => {
        const g = !t && rc.includes(c.id) ? HEAD_RECENT : c.group;
        if (g && g !== prev) html += `<div class="gh" role="presentation">${esc(g)}</div>`;
        prev = g;
        html += `<div class="it${i === cur ? " on" : ""}${c.disabled ? " dis" : ""}" role="option" id="cmdpal-o${i}" aria-selected="${i === cur}"${c.disabled ? ' aria-disabled="true"' : ""} data-i="${i}">${c.icon ? `<span class="ic" aria-hidden="true">${c.icon}</span>` : ""}<span class="l">${esc(c.label)}</span>${c.why ? `<span class="why">${esc(c.why)}</span>` : ""}${c.key ? `<span class="k">${esc(c.key)}</span>` : ""}</div>`;
      });
      box.innerHTML = show.length ? html : `<div class="empty">${esc(TXT.empty)}</div>`;
      box.dataset.n = show.length; box._show = show;
      if (show.length) { q.setAttribute("aria-activedescendant", "cmdpal-o" + cur); const on = box.querySelector(".it.on"); if (on && on.scrollIntoView) on.scrollIntoView({ block: "nearest" }); }
      else q.removeAttribute("aria-activedescendant");
    };
    const pick = (c) => { if (!c || c.disabled) return; const how = ctx; close(true); runCmd(c, how); };
    q.addEventListener("input", () => { cur = 0; render(); });
    q.addEventListener("keydown", (e) => {
      if (e.key === "ArrowDown") { cur = Math.min(show.length - 1, cur + 1); render(); e.preventDefault(); }
      else if (e.key === "ArrowUp") { cur = Math.max(0, cur - 1); render(); e.preventDefault(); }
      else if (e.key === "Home" && e.ctrlKey) { cur = 0; render(); e.preventDefault(); }
      else if (e.key === "End" && e.ctrlKey) { cur = show.length - 1; render(); e.preventDefault(); }
      else if (e.key === "Enter") { if (!e.isComposing) pick(show[cur]); e.preventDefault(); }
      else if (e.key === "Escape") { e.preventDefault(); close(); }
      else if (e.key === "Tab") e.preventDefault();  // 창 안에 하나뿐인 칸 - 초점이 밖으로 나가지 않게
      e.stopPropagation();  // 창 안의 키는 편집기 단축키로 가지 않는다
    });
    box.addEventListener("mousedown", (e) => e.preventDefault());  // 줄을 눌러도 검색 칸 초점 그대로
    box.addEventListener("click", (e) => { const it = e.target.closest(".it"); if (it) pick(show[+it.dataset.i]); });
    back.addEventListener("mousedown", (e) => { if (e.target === back) { e.preventDefault(); close(); } });  // 바깥 누름 = 닫기
    render(); q.focus();
  }
  /** ran = 명령을 실행하려고 닫는다(초점은 실행이 정한다 - 편집 자리로) · 아니면 연 단추로 돌려준다 */
  function close(ran) {
    if (!back) return;
    back.remove(); back = null;
    const c = ctx; ctx = null;
    if (!ran) giveBack(c);
  }

  // ---------------------------------------------------------------- 넣기 패널(화면의 메뉴 안 - 검색 칸 + 묶음별 타일)
  /** 등록표에서 ins 가 있는 명령 → [[묶음, [명령…]]](처음 나온 차례) · only = 이 묶음들만 */
  function insGroups(only) {
    const out = new Map();
    for (const c of list()) { if (!c.ins || (only && !only.includes(c.ins))) continue; if (!out.has(c.ins)) out.set(c.ins, []); out.get(c.ins).push(c); }
    return [...out];
  }
  function insert(btn, o) {
    o = o || {};
    if (!CFG.openMenu) return null;
    css();
    const groups = insGroups(o.only), how = grab(btn), byKey = new Map();
    for (const [, cs] of groups) for (const c of cs) byKey.set(c.insKey, c);
    const tile = (c) => `<button type="button" class="tile" role="option" data-ins="${esc(c.insKey)}" data-kw="${esc((c.label + " " + c.kw).toLowerCase())}" title="${esc(c.disabled && c.why ? `${c.label} - ${c.why}` : c.label)}" aria-label="${esc(c.label)}"${c.disabled ? " disabled" : ""}><span class="ic" aria-hidden="true">${c.icon || "＋"}</span><span class="lb">${esc(c.label)}</span></button>`;
    const html = `<div class="inspanel" role="dialog" aria-label="${esc(o.title || TXT.insTitle)}"><input type="search" class="insq" placeholder="${esc(o.placeholder || CFG.insPlaceholder || TXT.insPh)}" autocomplete="off" spellcheck="false" aria-label="${esc(o.title || TXT.insTitle)}">
      ${groups.map(([g, cs]) => `<div class="insg" data-g="${esc(g)}" role="group" aria-label="${esc(g)}"><div class="h">${esc(g)}</div><div class="instiles" role="listbox" aria-label="${esc(g)}">${cs.map(tile).join("")}</div></div>`).join("")}
      <div class="hint" style="padding:4px 8px 2px">${o.hint || CFG.insHint || TXT.insHint}</div></div>`;
    const fire = (k) => { const c = byKey.get(k); if (!c || c.disabled) return; call(CFG.closeMenu); runCmd(c, how); };
    return CFG.openMenu(btn, [{ html, bind: (div) => {
      const q = div.querySelector(".insq"); root.setTimeout(() => q.focus(), 0);
      const filter = () => { const t = q.value.trim().toLowerCase(); div.querySelectorAll(".tile").forEach((b) => { b.style.display = !t || b.dataset.kw.includes(t) ? "" : "none"; }); div.querySelectorAll(".insg").forEach((g) => { g.style.display = [...g.querySelectorAll(".tile")].some((b) => b.style.display !== "none") ? "" : "none"; }); };
      q.addEventListener("input", filter);
      q.addEventListener("keydown", (e) => {
        if (e.key === "Enter" && !e.isComposing) { const first = [...div.querySelectorAll(".tile")].find((b) => b.style.display !== "none" && !b.disabled); if (first) fire(first.dataset.ins); e.preventDefault(); }
        else if (e.key === "ArrowDown") { const first = [...div.querySelectorAll(".tile")].find((b) => b.style.display !== "none" && !b.disabled); if (first) { e.preventDefault(); first.focus(); } }
        else if (e.key === "Escape") { e.preventDefault(); call(CFG.closeMenu); giveBack(how); }
        e.stopPropagation();
      });
      div.addEventListener("keydown", (e) => {  // 타일 위에서 - ← → ↑ ↓ 로 옮기기 · Esc 닫기(초점은 연 단추로)
        const b = e.target.closest && e.target.closest(".tile"); if (!b) return;
        if (e.key === "Escape") { e.preventDefault(); e.stopPropagation(); call(CFG.closeMenu); giveBack(how); return; }
        const d = { ArrowRight: 1, ArrowLeft: -1, ArrowDown: 4, ArrowUp: -4 }[e.key]; if (!d) return;
        const vis = [...div.querySelectorAll(".tile")].filter((t) => t.style.display !== "none" && !t.disabled && t.closest(".insg").style.display !== "none"), i = vis.indexOf(b);
        e.preventDefault(); e.stopPropagation();
        if (i + d < 0) { q.focus(); return; }
        const n = vis[Math.min(vis.length - 1, i + d)]; if (n) n.focus();
      });
      div.querySelectorAll(".tile").forEach((b) => { b.onclick = () => fire(b.dataset.ins); });
    } }], o.menu || {});
  }

  // ---------------------------------------------------------------- 여는 길 - Alt+Q · 머리줄 🔍
  function bindButton() {
    const b = doc() && doc().getElementById("cmdBtn"); if (!b || b._nxq) return;
    b._nxq = true;
    b.addEventListener("mousedown", (e) => e.preventDefault());  // 누를 때 편집 자리의 초점 · 커서를 잃지 않게(실행하면 그 자리로)
    b.addEventListener("click", (e) => { e.preventDefault(); open(b); });
  }
  /** Alt+Q - 창 캡처(글 입력 중 · 칸 편집 중에도 먼저). 한글 자판이면 e.key 가 'ㅂ' 이라 e.code 로 본다 */
  function onKey(e) {
    if (!e.altKey || e.ctrlKey || e.metaKey || e.shiftKey) return;
    if (e.code !== "KeyQ" && String(e.key || "").toLowerCase() !== "q") return;
    if (!ready() || (root.NexaKeys && root.NexaKeys.isOpen()) || (root.NexaPrefs && root.NexaPrefs.isOpen())) return;  // 단축키 · 옵션 창이 떠 있으면 그 창이 먼저
    e.preventDefault(); e.stopPropagation();
    if (back) close(); else open(doc().getElementById("cmdBtn"));
  }
  if (root.addEventListener) root.addEventListener("keydown", onKey, true);
  if (root.document && root.document.addEventListener) {
    if (root.document.readyState === "loading") root.document.addEventListener("DOMContentLoaded", bindButton); else bindButton();
  }
  root.NexaCmd = { app, add, list, search, sorted, recent, remember, open, close, isOpen, ready, insert, insGroups, backTarget, TXT, _onKey: onKey, _app: () => APP };
})(typeof window !== "undefined" ? window : globalThis);
