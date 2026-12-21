// 기호 삽입 창(공용) - 자주 쓰는 기호 · 특수문자 표(화살표 · 수학 · 통화 · 괄호 · 단위 · 원문자 · 기호 · 그리스) + 최근 쓴 것.
//   세 편집기가 같이 쓴다(지금 연결 = 페이지). 고른 글자는 onPick(ch) 로 넘기고 창은 열어 둔다(여러 개를 이어 넣기 - Word 의 기호 창과 같다). Esc · 바깥 누르기 · ✕ = 닫기.
//   NexaSymbols.open(anchor, { onPick(ch), title? }) → 창 요소 · close() · SETS · pushRecent(list, ch, max) · recent() (브라우저 localStorage "nexa-symbols-recent")
//   창은 누를 때 초점을 가져가지 않는다(편집기의 커서 · 고른 글이 그대로 - 넣을 자리) · 모양은 공용 .menu(nexa-shell.css)
(function (root) {
  "use strict";
  const SETS = [
    ["화살표", "←→↑↓↔↕⇐⇒⇑⇓⇔↖↗↘↙➔➜➡⬅⬆⬇▶◀▷◁↺↻"],
    ["수학", "±×÷≠≈≡≤≥≪≫∞√∛∑∏∫∮∂∆∇∈∉∋∩∪⊂⊃⊆⊇∧∨¬∀∃∴∵∝∠⊥∥°′″‰½⅓¼¾²³ⁿ"],
    ["통화", "₩$€£¥¢₹₽₺₿฿₫₱"],
    ["괄호", "「」『』【】〔〕〈〉《》（）［］｛｝‘’“”‹›«»"],
    ["단위", "㎜㎝㎞㎟㎠㎡㎢㎣㎤㎥㎦㎎㎏㎐㎑㎒㎖㎗ℓ㎘㏄℃℉Å㎳㎲㎰㎾㎿"],
    ["원문자", "①②③④⑤⑥⑦⑧⑨⑩⑪⑫⑬⑭⑮⑯⑰⑱⑲⑳ⓐⓑⓒⓓⓔⓕⓖⓗ㉠㉡㉢㉣㉤㉥㉦㉧㉮㉯㉰㉱㉲㉳㉴㉵ⅠⅡⅢⅣⅤⅥⅦⅧⅨⅩ"],
    ["기호", "※★☆●○◎◇◆□■△▲▽▼♠♣♥♦♤♧♡♢✓✔✗✘☑☐☒§¶†‡©®™…·•‥〃〓☎☏♪♬"],
    ["그리스", "αβγδεζηθικλμνξοπρστυφχψωΑΒΓΔΕΘΛΞΠΣΦΨΩ"],
  ].map(([name, s]) => [name, Array.from(s)]);
  const KEY = "nexa-symbols-recent", MAX = 24;
  /** 최근 목록에 ch 를 맨 앞으로(겹치면 옮김 · max 개까지) - 새 배열 */
  function pushRecent(list, ch, max = MAX) {
    if (typeof ch !== "string" || !ch) return (list || []).slice(0, max);
    return [ch, ...(list || []).filter((x) => x !== ch)].slice(0, max);
  }
  function recent() {
    try { const v = JSON.parse((root.localStorage && root.localStorage.getItem(KEY)) || "[]"); return Array.isArray(v) ? v.filter((x) => typeof x === "string" && x).slice(0, MAX) : []; } catch (e) { return []; }
  }
  function saveRecent(list) { try { if (root.localStorage) root.localStorage.setItem(KEY, JSON.stringify(list)); } catch (e) { /* 사생활 모드 등 - 기억하지 않는다 */ } }
  const CSS = `.nx-sym { width: 340px; padding: 8px; }
.nx-sym .nx-sym-head { display: flex; align-items: center; gap: 6px; margin-bottom: 6px; font-weight: 600; font-size: 13px; }
.nx-sym .nx-sym-head span { flex: 1; } .nx-sym .nx-sym-x { border: 0; background: none; cursor: pointer; font-size: 14px; padding: 2px 6px; }
.nx-sym .nx-sym-tabs { display: flex; flex-wrap: wrap; gap: 3px; margin-bottom: 6px; }
.nx-sym .nx-sym-tabs button { border: 1px solid rgba(0,0,0,.12); background: #fff; border-radius: 6px; padding: 2px 7px; font-size: 12px; cursor: pointer; }
.nx-sym .nx-sym-tabs button.on { background: #222; color: #fff; border-color: #222; }
.nx-sym .nx-sym-grid { display: grid; grid-template-columns: repeat(10, 1fr); gap: 2px; max-height: 220px; overflow: auto; }
.nx-sym .nx-sym-grid button { height: 28px; border: 1px solid rgba(0,0,0,.08); background: #fff; border-radius: 4px; font-size: 16px; cursor: pointer; padding: 0; }
.nx-sym .nx-sym-grid button:hover { background: #f0ede8; border-color: rgba(0,0,0,.25); }
.nx-sym .nx-sym-empty { grid-column: 1 / -1; color: #888; font-size: 12px; padding: 8px 2px; }`;
  let box = null, offKeys = null;
  function close() { if (box) { box.remove(); box = null; } if (offKeys) { offKeys(); offKeys = null; } }
  function open(anchor, opts = {}) {
    close();
    const d = root.document;
    if (!d.getElementById("nx-sym-css")) { const st = d.createElement("style"); st.id = "nx-sym-css"; st.textContent = CSS; d.head.appendChild(st); }
    const m = d.createElement("div"); m.className = "menu nx-sym"; m.setAttribute("role", "dialog"); m.setAttribute("aria-label", "기호");
    const tabs = [["최근", null], ...SETS];
    let cur = recent().length ? 0 : 1;
    const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
    const draw = () => {
      const list = cur === 0 ? recent() : tabs[cur][1];
      m.innerHTML = `<div class="nx-sym-head"><span>${esc(opts.title || "기호")}</span><button type="button" class="nx-sym-x" title="닫기 (Esc)">✕</button></div>`
        + `<div class="nx-sym-tabs">${tabs.map(([n], i) => `<button type="button" data-tab="${i}" class="${i === cur ? "on" : ""}">${esc(n)}</button>`).join("")}</div>`
        + `<div class="nx-sym-grid">${list.length ? list.map((ch) => `<button type="button" data-ch="${esc(ch)}" title="${esc(ch)} U+${ch.codePointAt(0).toString(16).toUpperCase().padStart(4, "0")}">${esc(ch)}</button>`).join("") : '<div class="nx-sym-empty">최근 쓴 기호가 없습니다</div>'}</div>`;
    };
    draw();
    m.addEventListener("mousedown", (e) => e.preventDefault());  // 편집기의 커서 · 고른 글을 그대로(넣을 자리)
    m.addEventListener("click", (e) => {
      const t = e.target.closest("button"); if (!t) return;
      if (t.classList.contains("nx-sym-x")) { close(); return; }
      if (t.dataset.tab !== undefined) { cur = +t.dataset.tab; draw(); return; }
      if (t.dataset.ch) { const ch = t.dataset.ch; saveRecent(pushRecent(recent(), ch)); if (opts.onPick) opts.onPick(ch); }
    });
    d.body.appendChild(m); box = m;
    const r = anchor && anchor.getBoundingClientRect ? anchor.getBoundingClientRect() : { left: (anchor && anchor.x) || 40, bottom: (anchor && anchor.y) || 40, top: (anchor && anchor.y) || 40 };
    let x = Math.max(6, Math.min(r.left, root.innerWidth - m.offsetWidth - 6)), y = r.bottom + 4;
    if (y + m.offsetHeight > root.innerHeight - 6) y = Math.max(6, r.top - 4 - m.offsetHeight);
    m.style.left = x + "px"; m.style.top = y + "px";
    const onKey = (e) => { if (e.key === "Escape") { e.preventDefault(); e.stopImmediatePropagation(); close(); } };
    const onDown = (e) => { if (box && !box.contains(e.target) && !(anchor && anchor.contains && anchor.contains(e.target))) close(); };
    root.addEventListener("keydown", onKey, true); d.addEventListener("mousedown", onDown, true);
    offKeys = () => { root.removeEventListener("keydown", onKey, true); d.removeEventListener("mousedown", onDown, true); };
    return m;
  }
  root.NexaSymbols = { SETS, MAX, pushRecent, recent, open, close, isOpen: () => !!box };
})(typeof window !== "undefined" ? window : globalThis);
