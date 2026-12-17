// nexa-format.js - 글자 서식 단추(공용 컴포넌트) - 글 편집 엔진(nexa-text.js)에 붙는 굵게·기울임·밑줄·취소선·첨자·색·형광 단추.
//   페이지 편집기의 서식 막대와 슬라이드 편집기의 "글 편집 중" 서식 줄이 같이 쓴다(PG-043 · PG-108 - 시트 셀이 nexa-text 를 쓰게 되면 거기도).
//   NexaFormat.html(keys, opts)   → 단추들의 HTML. keys = ["b","i","u","s","sup","sub","c","hl"] 중에서, opts: cls(단추 class) · color(c) → CSS 색(강조 색 견본) ·
//        attr(key) → 단추에 더할 속성 글(예: 화면이 쓰던 data-t) · title(key) → 풍선말을 바꿀 때(단축키가 다른 화면) ·
//        label(key) → 단추 안 HTML 을 바꿀 때(없거나 빈 값 = 공용 그림 - 시트 글자색 · 배경 단추가 지금 칸 색 막대를 그대로 보이게)
//   editor() 는 글 편집기가 아니어도 된다 - {toggle(key[, 값])} 만 있으면 붙는다(시트: 고른 칸들의 굵게·기울임·밑줄·취소선)
//   NexaFormat.bind(host, editor, opts) → 단추를 누르면 editor()(지금 편집기 - nexa-text mount 의 결과)의 선택에 서식을 건다.
//        mousedown 에서 처리하고 기본 동작을 막는다 - 편집 상자의 선택·초점을 잃지 않게. opts: values {c, hl} 색·형광 값(함수면 누를 때 부른다) · after() 누른 뒤 ·
//        pick(key, 단추, apply(값 | null), 지금 값) - 색·형광 단추를 누르면 켜고 끄는 대신 색을 고르게 한다(공용 nexa-color.js 창을 띄우는 자리 - 고른 값으로 apply 를 부른다) ·
//        focus() - 고른 뒤 편집 상자로 초점을 돌려놓는다(직접 고르기의 색 입력이 초점을 가져갔을 때)
//   NexaFormat.sync(host, marks)  → 지금 선택의 서식(editor.state().marks)대로 단추에 on 표시
//   NexaFormat.alignHtml(keys, opts) · syncAlign(host, value) → 정렬 단추([data-align] - 세 화면 같은 그림) · SIZES · LINES · options(list, first, cur) → 크기 · 줄 간격 고르기 목록
//   분리형 색 단추(워드 · PPT 방식 · NexaColor.button): html 의 opts.split = { hl: 형광 단추의 색 종류(기본 "hl" - 시트는 칸 배경이라 "cell"), ownBar } 이면 c · hl 이 단추 두 개 -
//        왼쪽 [data-mark-last] = 마지막 색 바로 적용(종류 = 글자색 "text" · 형광 "hl" - 세 화면이 같은 기억) · 오른쪽 [data-mark] = 색 창(전과 같은 길 - pick). 창에서 고른 색이 다음 '마지막 색'
(function (root) {
  "use strict";
  const DEFS = {
    b: ["<b>가</b>", "굵게 (Ctrl+B)"], i: ["<i>가</i>", "기울임 (Ctrl+I)"], u: ["<u>가</u>", "밑줄 (Ctrl+U)"], s: ["<s>가</s>", "취소선"],
    sup: ["x²", "위 첨자"], sub: ["x₂", "아래 첨자"], c: [null, "글자색"], hl: [null, "형광펜"],
  };
  const VALUES = { c: "primary", hl: "#fff59d" };
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);

  // 문단 정렬 단추(세 화면 같은 그림 · 같은 풍선말) - 가로줄 네 개의 길이·자리로 맞춤을 그린다(글꼴에 없는 기호가 네모로 나오지 않게 SVG)
  const ALIGNS = {
    left: ["왼쪽 맞춤", "M2 3.5h12M2 7h7M2 10.5h12M2 14h7"], center: ["가운데 맞춤", "M2 3.5h12M4.5 7h7M2 10.5h12M4.5 14h7"],
    right: ["오른쪽 맞춤", "M2 3.5h12M7 7h7M2 10.5h12M7 14h7"], justify: ["양쪽 맞춤", "M2 3.5h12M2 7h12M2 10.5h12M2 14h12"],
  };
  /** 정렬 단추 HTML - keys = left · center · right · justify 중(없으면 넷 다). opts: cls(단추 class) · on(켜 둘 값) · attr(key) → 화면 고유 속성 글(시트 data-t="al" data-v · 슬라이드 data-f="align" data-v) */
  function alignHtml(keys, opts = {}) {
    const cls = opts.cls || "btn";
    return (keys || Object.keys(ALIGNS)).filter((k) => ALIGNS[k]).map((k) => `<button type="button" class="${esc(cls)}${opts.on === k ? " on" : ""}" data-align="${k}"${opts.attr ? " " + opts.attr(k) : ""} title="${esc(ALIGNS[k][0])}">`
      + `<svg viewBox="0 0 16 17" width="15" height="15" aria-hidden="true" style="vertical-align:-2px;pointer-events:none"><path d="${ALIGNS[k][1]}" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/></svg></button>`).join("");
  }
  /** 정렬 단추의 켜짐 표시 - value 와 같은 단추만 on(null · 섞임이면 모두 끔) */
  function syncAlign(host, value) { if (!host) return; for (const b of host.querySelectorAll("[data-align]")) b.classList.toggle("on", !!value && b.dataset.align === value); }
  // 고르기 목록(pt · 배) - 시트 도구줄 · 시트 속성 칸 · 페이지 서식 막대가 같은 목록을 쓴다
  const SIZES = [8, 9, 10, 10.5, 11, 12, 14, 16, 18, 20, 24, 28, 36], LINES = [1, 1.15, 1.2, 1.4, 1.5, 1.6, 1.8, 2, 2.5, 3];  // 줄 간격 - 세 화면의 도구줄 · 속성 칸 · 메뉴가 같은 목록(슬라이드 기본 1.2 · 1.4 포함)
  /** <option> 목록 - first = 맨 위의 빈 항목 글(없으면 안 넣음) · cur = 고른 값(목록에 없으면 그 값도 끼워 넣는다 - 가져온 문서의 13pt 같은 값이 빈칸으로 보이지 않게) */
  function options(list, first, cur) {
    const all = cur !== undefined && cur !== null && cur !== "" && !list.some((v) => +v === +cur) ? [...list, +cur].sort((a, b) => a - b) : list;
    return (first ? `<option value="">${esc(first)}</option>` : "") + all.map((v) => `<option value="${v}"${cur !== undefined && cur !== null && cur !== "" && +v === +cur ? " selected" : ""}>${v}</option>`).join("");
  }

  /** 글꼴 이름 목록 - 글꼴 세트(tokens.fontPresets)에 든 글꼴(ea · latin) + 글꼴 목록 파일(font_catalog.json 의 이름들) + 지금 값(목록에 없어도 보이게). 가나다순 */
  function fontNames(tokens, catalog, cur, roles) {
    const names = new Set();
    for (const p of Object.values((tokens && tokens.fontPresets) || {})) for (const r of Object.values(p || {})) for (const k of ["ea", "latin"]) if (r && r[k]) names.add(r[k]);
    for (const n of catalog || []) if (n) names.add(n);
    if (cur && !(roles || []).some(([v]) => v === cur)) names.add(cur);
    return [...names].sort((a, b) => a.localeCompare(b, "ko"));
  }
  /** 글꼴 이름 → CSS font-family(따옴표로 감싸고 뒤에 기본 스택 - 그 글꼴이 없으면 문서 기본으로) */
  function fontFamily(name, base) { return `'${String(name).replace(/["']/g, "")}', ${base || "sans-serif"}`; }
  /** 글꼴 고르기 <option> 목록 - o.first = 맨 위 빈 값의 글(기본) · o.roles = [[값, 이름]…](역할 - 본문 · 제목 · 고정폭) · o.names = 글꼴 이름들 · o.base = 미리 보기의 기본 스택 */
  function fontOptions(o) {
    const names = o.names || [];
    return `<option value="">${esc(o.first || "기본")}</option>` + (o.roles || []).map(([v, l]) => `<option value="${esc(v)}">${esc(l)}</option>`).join("")
      + (names.length ? `<option disabled>──────</option>` + names.map((n) => `<option value="${esc(n)}" style="font-family:${esc(fontFamily(n, o.base))}">${esc(n)}</option>`).join("") : "");
  }

  /** 분리형 단추의 색 종류(NexaColor.LAST_DEF 의 이름) - c = text · hl = opts.split.hl 또는 hl(split 이 없으면 null) */
  const lastKey = (opts, k) => (opts && opts.split && (k === "c" || k === "hl") ? (k === "c" ? "text" : opts.split.hl || "hl") : null);
  const lastDef = (opts, k) => (root.NexaColor && root.NexaColor.LAST_DEF[lastKey(opts, k)]) || (k === "c" ? "#ff0000" : "#ffff00");
  function html(keys, opts = {}) {
    const cls = opts.cls || "btn", col = opts.color ? opts.color(VALUES.c) : "#c8553d";
    return (keys || Object.keys(DEFS)).filter((k) => DEFS[k]).map((k) => {
      const title = (opts.title && opts.title(k)) || DEFS[k][1], attr = opts.attr ? " " + opts.attr(k) : "";
      if (lastKey(opts, k) && root.NexaColor && root.NexaColor.button) {  // 분리형 - 왼쪽 = 마지막 색 바로 · 오른쪽 ▾ = 창(data-mark 는 오른쪽 - 전과 같은 선택자로 창이 뜬다)
        const icon = (opts.label && opts.label(k)) || (k === "c" ? "<b>가</b>" : "<span>가</span>");
        return root.NexaColor.button({ key: lastKey(opts, k), def: lastDef(opts, k), color: opts.color, icon, title, cls, bar: !(opts.split.ownBar), attr: `data-mark="${k}"${attr}`, mainAttr: `data-mark-last="${k}"`, moreTitle: title });
      }
      const label = (opts.label && opts.label(k)) || (k === "c" ? `<span style="color:${esc(col)}">가</span>` : k === "hl" ? `<span style="background:${VALUES.hl}">가</span>` : DEFS[k][0]);
      return `<button type="button" class="${esc(cls)}" data-mark="${k}"${attr} title="${esc(title)}">${label}</button>`;
    }).join("");
  }
  function bind(host, editor, opts = {}) {
    const vals = { ...VALUES, ...(opts.values || {}) };
    const on = (e) => {
      const lm = e.target.closest("[data-mark-last]");
      if (lm && host.contains(lm) && !lm.disabled) {  // 분리형 단추의 왼쪽 - 마지막 색을 바로 건다(창 없이)
        const ed = editor(); if (!ed) return;
        e.preventDefault();
        const k = lm.dataset.markLast, v = root.NexaColor ? root.NexaColor.last(lastKey(opts, k), lastDef(opts, k)) : lastDef(opts, k);
        if (ed.setMark) ed.setMark(k, v || null); else ed.toggle(k, v);
        if (opts.after) opts.after(k);
        return;
      }
      const b = e.target.closest("[data-mark]"); if (!b || !host.contains(b) || b.disabled) return;
      const ed = editor(); if (!ed) return;
      e.preventDefault();
      const k = b.dataset.mark;
      if ((k === "c" || k === "hl") && opts.pick) {  // 색을 고른다 - 창을 여는 지금의 선택을 기억해 두었다가 고른 뒤 그 구간에 건다
        const sel = ed.selection ? ed.selection() : null, st = ed.state ? ed.state().marks : {};
        opts.pick(k, b, (v) => {
          if (v && lastKey(opts, k) && root.NexaColor) root.NexaColor.setLast(lastKey(opts, k), v, opts.color);  // 창에서 고른 색 = 다음 '마지막 색'
          const e2 = editor(); if (!e2) return;
          if (opts.focus) opts.focus();
          if (sel && e2.select && !(e2.selection && e2.selection())) e2.select(sel.a, sel.f);
          e2.setMark(k, v || null);
          if (opts.after) opts.after(k);
        }, st ? st[k] : undefined);
        return;
      }
      if (k === "c" || k === "hl") ed.toggle(k, typeof vals[k] === "function" ? vals[k]() : vals[k]); else ed.toggle(k);
      if (opts.after) opts.after(k);
    };
    host.addEventListener("mousedown", on);
    // 마우스 없이 누른 경우(키보드 · 스크립트의 click()) - 마우스로 누른 click 은 detail 이 1 이상이라 건너뛴다(mousedown 에서 이미 처리)
    host.addEventListener("click", (e) => { if (!e.detail) on(e); });
    return () => host.removeEventListener("mousedown", on);
  }
  function sync(host, marks) { for (const el of host.querySelectorAll("[data-mark]")) el.classList.toggle("on", !!(marks || {})[el.dataset.mark]); }

  root.NexaFormat = { DEFS, VALUES, html, bind, sync, ALIGNS, alignHtml, syncAlign, SIZES, LINES, options, fontNames, fontFamily, fontOptions };
})(typeof window !== "undefined" ? window : globalThis);
