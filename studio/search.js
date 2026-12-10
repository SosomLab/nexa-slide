/* nexa-slide 공용 찾기(NexaSearch) - 편집기 요청 기록·서버 작업 목록이 같이 쓴다.
     기본은 퍼지: 질의를 공백으로 나눈 낱말마다, 부분 일치가 없으면 글자가 순서대로 나오되 글자 사이 틈이 2자 이하면 맞는 것으로(띄어쓰기·한두 글자 차이 허용).
     토글(일반 편집기의 찾기와 같음): Aa 대소문자 구분 · ab 단어 단위 · .* 정규식 - 단어 단위나 정규식을 켜면 퍼지 대신 그 규칙으로 찾는다.
       NexaSearch.matcher(q, {caseSens, word, regex}) → { empty, test(str), any([str…]), hl(str) (일치 부분 <mark>), error(정규식 오류) }
       NexaSearch.toggles(host, key, onChange)        → host 안에 토글 3개(상태는 localStorage nexa-search-<key>), 돌려주는 함수로 지금 옵션을 읽는다 */
(function () {
  const LSK = (k) => "nexa-search-" + k;
  const load = (key) => { try { return JSON.parse(localStorage.getItem(LSK(key)) || "{}") || {}; } catch (e) { return {}; } };
  const save = (key, o) => { try { localStorage.setItem(LSK(key), JSON.stringify(o)); } catch (e) { /* 저장 못 해도 동작 */ } };
  const escRe = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  const escH = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
  const GAP = 2;  // 퍼지에서 맞은 글자 사이에 건너뛸 수 있는 글자 수

  function fuzzyFind(text, word) {  // → [[시작, 끝]…] 또는 null
    const i = text.indexOf(word);
    if (i >= 0) return [[i, i + word.length]];
    if (word.length < 2) return null;
    for (let s = text.indexOf(word[0]); s >= 0; s = text.indexOf(word[0], s + 1)) {
      const pos = [s]; let p = s, ok = true;
      for (let k = 1; k < word.length; k++) {
        let j = -1;
        for (let g = 1; g <= GAP + 1; g++) if (text[p + g] === word[k]) { j = p + g; break; }
        if (j < 0) { ok = false; break; }
        pos.push(j); p = j;
      }
      if (ok) return pos.map((x) => [x, x + 1]);
    }
    return null;
  }

  function matcher(q, o) {
    o = o || {}; q = String(q || "").trim();
    if (!q) return { empty: true, test: () => true, any: () => true, hl: (s) => escH(s), error: null };
    const cs = !!o.caseSens;
    let re = null, error = null;
    if (o.regex || o.word) {
      let src = o.regex ? q : escRe(q);
      if (o.word) src = `(?<![\\p{L}\\p{N}_])(?:${src})(?![\\p{L}\\p{N}_])`;
      try { re = new RegExp(src, cs ? "gu" : "giu"); } catch (e) { error = e.message; re = null; }
    }
    const words = q.split(/\s+/).filter(Boolean).map((w) => (cs ? w : w.toLowerCase()));
    function spans(str) {
      const s = String(str ?? ""); if (!s) return null;
      if (error) return null;
      if (re) {
        const out = []; re.lastIndex = 0; let m;
        while ((m = re.exec(s))) { if (!m[0]) { re.lastIndex++; continue; } out.push([m.index, m.index + m[0].length]); if (out.length > 300) break; }
        return out.length ? out : null;
      }
      const t = cs ? s : s.toLowerCase(), out = [];
      for (const w of words) { const f = fuzzyFind(t, w); if (!f) return null; out.push(...f); }
      return out;
    }
    const test = (str) => !!spans(str);
    const any = (vals) => test(vals.filter((v) => v != null && v !== "").map(String).join("\n"));  // 낱말이 여러 칸에 나뉘어 있어도 맞는다
    const hl = (str) => {
      const s = String(str ?? ""), sp = spans(s); if (!sp) return escH(s);
      sp.sort((a, b) => a[0] - b[0]);
      let out = "", p = 0;
      for (const [a, b] of sp) { if (a < p) continue; out += escH(s.slice(p, a)) + "<mark>" + escH(s.slice(a, b)) + "</mark>"; p = b; }
      return out + escH(s.slice(p));
    };
    return { empty: false, test, any, hl, error, re };
  }

  /** 글자 그대로 찾기(퍼지 없음 - 문서 안 찾기·바꾸기용. 세 편집기가 같은 규칙을 쓴다) → { empty, error, spans(str) → [[시작, 끝]…] }.
   *  옵션은 matcher 와 같다(caseSens · word · regex). 겹치지 않게 앞에서부터, 빈 일치는 건너뛴다 */
  function exact(q, o) {
    o = o || {}; q = String(q ?? "");
    if (!q) return { empty: true, error: null, spans: () => [], replace: (s) => String(s ?? "") };
    let src = o.regex ? q : escRe(q), re = null, error = null;
    if (o.word) src = `(?<![\\p{L}\\p{N}_])(?:${src})(?![\\p{L}\\p{N}_])`;
    try { re = new RegExp(src, o.caseSens ? "gu" : "giu"); } catch (e) { error = e.message; }
    const spans = (str) => {
      const s = String(str ?? ""), out = []; if (!re || !s) return out;
      re.lastIndex = 0; let m;
      while ((m = re.exec(s))) { if (!m[0]) { re.lastIndex++; continue; } out.push([m.index, m.index + m[0].length]); if (out.length > 5000) break; }
      return out;
    };
    /** 일치한 곳을 모두 rep 로 바꾼 글(rep 는 글자 그대로 - $& · $1 을 풀지 않는다) */
    const replace = (str, rep) => {
      const s = String(str ?? ""), sp = spans(s); if (!sp.length) return s;
      let out = "", p = 0;
      for (const [a, b] of sp) { out += s.slice(p, a) + rep; p = b; }
      return out + s.slice(p);
    };
    return { empty: false, error, spans, replace };
  }

  const TG = [["caseSens", "Aa", "대소문자 구분"], ["word", "ab", "단어 단위"], ["regex", ".*", "정규식"]];
  let cssDone = false;
  function toggles(host, key, onChange) {
    if (!cssDone) {
      cssDone = true;
      const st = document.createElement("style");
      st.textContent = ".ns-tg{display:inline-flex;gap:2px;align-items:center}.ns-tg button{border:0;background:transparent;border-radius:6px;padding:2px 6px;font:12px/1.4 Consolas,monospace;color:var(--ink2,#555);cursor:pointer;min-width:26px}.ns-tg button:hover{background:rgba(0,0,0,.06)}.ns-tg button.on{background:var(--p,#A91F24);color:#fff}.ns-tg button[data-k=word]{text-decoration:underline;text-underline-offset:2px}";
      document.head.appendChild(st);
    }
    const o = load(key);
    host.classList.add("ns-tg");
    host.innerHTML = TG.map(([k, l, t]) => `<button type="button" data-k="${k}" class="${o[k] ? "on" : ""}" title="${t}" aria-label="${t}" aria-pressed="${!!o[k]}">${l}</button>`).join("");
    host.addEventListener("click", (e) => {
      const b = e.target.closest("button[data-k]"); if (!b) return;
      const k = b.dataset.k; o[k] = !o[k];
      b.classList.toggle("on", o[k]); b.setAttribute("aria-pressed", String(!!o[k]));
      save(key, o); if (onChange) onChange({ ...o });
    });
    return () => ({ ...o });
  }
  /** 질의에서 번호 지정(#4 · #4-6 · #4,5,7-10, 여러 토큰 가능)을 떼어 낸다 → { nums: Set(번호), text: 나머지 낱말 }. 번호의 뜻(슬라이드·요청 id)은 쓰는 쪽이 정한다 */
  function split(q) {
    const nums = new Set(), words = [];
    for (const w of String(q || "").split(/\s+/).filter(Boolean)) {
      if (/^#\d+(?:-\d+)?(?:,\d+(?:-\d+)?)*,?$/.test(w)) {
        for (const part of w.slice(1).split(",").filter(Boolean)) {
          const [a, b] = part.split("-").map(Number), lo = Math.min(a, b ?? a), hi = Math.max(a, b ?? a);
          for (let i = lo; i <= Math.min(hi, lo + 999); i++) nums.add(i);
        }
      } else words.push(w);
    }
    return { nums, text: words.join(" ") };
  }
  /** 찾기·바꾸기 상자(세 화면 공용 - DR-P34 모양 = 작은 떠 있는 상자 · DR-P35 결과 수 = 지금 위치 / 일치 수 · DR-P36 [바꾸기] = 일치 하나씩 · DR-P37 글자 그대로).
   *  첫 줄 = 찾을 칸 + Aa ab .* + [다음] ✕ / 둘째 줄 = 바꿀 칸 + [바꾸기][모두 바꾸기](open(true) 일 때만) / 셋째 줄 = 화면별 체크 + 결과 수.
   *  화면은 어댑터만 준다:
   *    key 옵션 저장 이름 · pos {top, right} 자리(px) · extras [{id, label, checked}] 셋째 줄 체크
   *    hits(fx, ex) → [{ord: [..., 시작 자리], …}] 일치 하나가 한 항목 · 문서 순서 · ord 의 마지막 값 = 그 글 안의 시작 자리
   *    cursor(dir) → ord 지금 커서 자리(여기서부터 찾는다) · show(hit) 그 일치로 가서 보여 준다
   *    replace(hits, rep, fx, ex, all) → 바꾼 일치 수(실행 취소 한 번 · 낡은 항목은 건너뛴다)
   *    seed(지금 찾을 글) → 미리 채울 글 | null(그대로) · onClose() · refocus: false = 다음을 찾은 뒤 초점을 찾을 칸으로 되돌리지 않는다
   *  → { open(replace), close(), isOpen(), next(dir) } */
  let boxCss = false;
  function box(a) {
    let el = null, at = null, opts = () => ({});
    const q = (s) => el.querySelector(s);
    const fx = () => exact(q("#fbFind").value, opts());
    const ex = () => Object.fromEntries((a.extras || []).map((x) => [x.id, q("#" + x.id).checked]));
    const say = (t) => { q("#fbMsg").textContent = t; };
    const cmp = (p, r) => { for (let i = 0; i < Math.max(p.length, r.length); i++) { const d = (p[i] || 0) - (r[i] || 0); if (d) return d; } return 0; };
    const reset = () => { at = null; say(""); };
    function build() {
      if (!boxCss) {
        boxCss = true;
        const st = document.createElement("style");
        st.textContent = "#findBox{position:fixed;top:96px;right:380px;z-index:60;background:var(--card,#fff);border:1px solid var(--line,#ddd);border-radius:12px;box-shadow:0 4px 16px rgba(0,0,0,.14);padding:8px 10px;display:flex;flex-direction:column;gap:6px;font-size:12.5px}"
          + "#findBox[hidden]{display:none}#findBox .row{display:flex;gap:6px;align-items:center}#findBox input:not([type]){width:220px;font:inherit;padding:4px 8px;border:1px solid var(--line,#ddd);border-radius:8px}"
          + "#findBox .rp{display:none}#findBox.rep .rp{display:flex}#findBox .opt{gap:10px;color:var(--ink2,#555)}#findBox .opt label{display:inline-flex;gap:3px;align-items:center}#fbMsg{margin-left:auto;color:var(--ink,#222)}"
          + "@media print{#findBox{display:none!important}}";
        document.head.appendChild(st);
      }
      el = document.createElement("div"); el.id = "findBox"; el.hidden = true;
      if (a.pos) { if (a.pos.top != null) el.style.top = a.pos.top + "px"; if (a.pos.right != null) el.style.right = a.pos.right + "px"; }
      const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
      el.innerHTML = `<div class="row"><input id="fbFind" placeholder="찾을 내용" spellcheck="false" autocomplete="off"><span id="fbOpts"></span><button type="button" class="chip sm" id="fbNext" title="다음 찾기(Enter) · 이전(Shift+Enter)">다음</button><button type="button" class="ib" id="fbClose" title="닫기(Esc)">✕</button></div>
        <div class="row rp"><input id="fbRep" placeholder="바꿀 내용" spellcheck="false" autocomplete="off"><button type="button" class="chip sm" id="fbOne">바꾸기</button><button type="button" class="chip sm" id="fbAll">모두 바꾸기</button></div>
        <div class="row opt">${(a.extras || []).map((x) => `<label><input type="checkbox" id="${esc(x.id)}"${x.checked ? " checked" : ""}> ${esc(x.label)}</label>`).join("")}<span id="fbMsg"></span></div>`;
      document.body.appendChild(el);
      q("#fbClose").onclick = close;
      q("#fbNext").onclick = () => next(1);
      q("#fbOne").onclick = one;
      q("#fbAll").onclick = all;
      el.addEventListener("keydown", (e) => {
        if (e.key === "Escape") { e.preventDefault(); e.stopPropagation(); close(); }
        else if (e.key === "Enter" && !e.isComposing) { e.preventDefault(); if (e.target.id === "fbRep") one(); else next(e.shiftKey ? -1 : 1); }
      });
      q("#fbFind").addEventListener("input", reset);
      for (const x of a.extras || []) q("#" + x.id).addEventListener("input", reset);
      opts = toggles(q("#fbOpts"), a.key, reset);
    }
    /** 다음(dir 1) · 이전(-1) 일치로. from = 여기(ord) 다음부터(없으면 지금 일치 · 처음이면 커서 자리) */
    function next(dir, from) {
      const f = fx();
      if (f.empty) { reset(); return null; }
      if (f.error) { at = null; say("정규식 오류"); return null; }
      const hs = a.hits(f, ex());
      if (!hs.length) { at = null; say("찾는 내용이 없습니다"); return null; }
      const cur = from || (at ? at.ord : a.cursor(dir));
      let i = -1;
      if (dir > 0) { i = hs.findIndex((h) => cmp(h.ord, cur) > 0); if (i < 0) i = 0; }
      else { for (let k = hs.length - 1; k >= 0; k--) if (cmp(hs[k].ord, cur) < 0) { i = k; break; } if (i < 0) i = hs.length - 1; }
      at = hs[i]; a.show(at); say(`${i + 1} / ${hs.length}`);
      // 보여 주느라 초점이 상자 밖으로 나갔으면(시트의 칸 고르기) 찾을 칸으로 되돌린다. 상자 안에 있으면 옮기지 않는다 - 입력칸으로 초점을 옮기면 본문에 고른 일치(선택)가 풀린다.
      // refocus: false 인 화면(페이지)은 아예 되돌리지 않는다(찾은 글이 선택으로 보여야 한다)
      if (a.refocus !== false && !el.contains(document.activeElement)) q("#fbFind").focus();
      return at;
    }
    /** [바꾸기] - 지금 짚은 일치 하나만 바꾸고 다음으로(짚은 것이 없으면 찾기만) */
    function one() {
      const f = fx(); if (f.empty || f.error || !at) { next(1); return; }
      const rep = q("#fbRep").value, n = a.replace([at], rep, f, ex(), false);
      const cur = at.ord.slice(); if (n) cur[cur.length - 1] += rep.length - 0.5;
      at = null; next(1, cur);
    }
    function all() {
      const f = fx(); if (f.empty) { reset(); return; }
      if (f.error) { say("정규식 오류"); return; }
      const hs = a.hits(f, ex()); if (!hs.length) { at = null; say("찾는 내용이 없습니다"); return; }
      const n = a.replace(hs, q("#fbRep").value, f, ex(), true);
      at = null; say(n ? `${n}곳을 바꿨습니다` : "바꿀 곳이 없습니다");
    }
    function open(replace) {
      if (!el) build();
      el.classList.toggle("rep", !!replace); el.hidden = false;
      const s = a.seed ? a.seed(q("#fbFind").value) : null;
      if (s != null && s !== q("#fbFind").value) { q("#fbFind").value = s; reset(); }
      q("#fbFind").focus(); q("#fbFind").select();
    }
    function close() { if (!el || el.hidden) return; el.hidden = true; if (a.onClose) a.onClose(); }
    return { open, close, isOpen: () => !!el && !el.hidden, next };
  }
  window.NexaSearch = { matcher, exact, toggles, split, options: load, box };
})();
