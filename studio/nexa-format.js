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
//   NexaFormat.sizeHtml(o) · bindSize(host) · syncSize(sel) → 글자 크기 칸(숫자 입력 + ▲▼ + 목록 - 세 화면 같은 모양 · pt 로 보인다). 아래 주석 · scaleHtml(o) = 그림 배율 칸(같은 칸 둘 · %)
//   NexaFormat.FONT_ROLES · fontHtml(o) · roleIn(v) → 글꼴 고르기(역할 키 = body · heading · mono - 세 화면 같은 이름 · 순서). 아래 주석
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

  // ---- 글자 크기 칸(세 화면 같은 모양) - 숫자 입력(pt) + ▲▼(목록의 다음 · 앞 값) + 목록(좁은 ▾ - 고르면 숫자 칸에)
  //   sizeHtml(o) → HTML. o: id(목록 select 의 id - 화면이 쓰던 #selSize · #sizeSel 그대로) · attr(목록 select 에 더할 속성 - 슬라이드 data-f="size") · list(pt 목록 - 기본 SIZES) ·
  //        first(빈 값의 글 - 있으면 빈 값을 받는다: "크기" · 표 기본 등) · value(지금 pt) · min · max(기본 1 · 400) · title · unit(숫자 뒤에 보일 단위 글 - 기본 없음)
  //   값의 원본은 목록 select 다 - 숫자 칸 · ▲▼ 로 바꾸면 select 에 그 값을 넣고(목록에 없으면 끼워 넣는다) change 를 일으킨다(화면은 전처럼 select 의 change 만 받는다).
  //   화면이 select.value 를 스크립트로 바꾼 뒤에는 syncSize(select) 로 숫자 칸을 맞춘다. bindSize(host) 는 host 안의 모든 크기 칸을 한 번에 잇는다(두 번 불러도 한 번만)
  //   pt 를 보이되 px 로 저장하는 화면(슬라이드)은 목록 값도 pt 이고 change 처리기에서 px = pt / 0.75 로 바꾼다(저장 형식은 그대로)
  const fmtNum = (v) => (v === "" || v == null || !isFinite(+v) ? "" : String(+(+v).toFixed(2)));
  function sizeHtml(o = {}) {
    const list = o.list || SIZES, v = fmtNum(o.value), min = o.min === undefined ? 1 : o.min, max = o.max === undefined ? 400 : o.max, title = o.title || "글자 크기(pt)";
    return `<span class="nx-size" data-nsz-list="${esc(JSON.stringify(list))}">`
      + `<input type="number" class="nx-size-in" min="${min}" max="${max}" step="0.5" value="${esc(v)}"${o.first ? ` placeholder="${esc(o.first)}"` : ""} title="${esc(title)}" aria-label="${esc(title)}">`
      + `<span class="nx-size-st"><button type="button" data-nsz="1" tabindex="-1" title="크게(목록의 다음 크기)" aria-label="크게">▲</button><button type="button" data-nsz="-1" tabindex="-1" title="작게(목록의 앞 크기)" aria-label="작게">▼</button></span>`
      + `<select class="nx-size-list"${o.id ? ` id="${esc(o.id)}"` : ""}${o.attr ? " " + o.attr : ""} title="${esc(title)} - 목록" aria-label="${esc(title)} 목록">${options(list, o.first || "", v === "" ? undefined : +v)}</select>`
      + `${o.unit ? `<span class="nx-size-u">${esc(o.unit)}</span>` : ""}</span>`;
  }
  /** 숫자 칸을 목록 select 의 값에 맞춘다(화면이 select.value 를 바꾼 뒤) */
  function syncSize(sel) {
    const w = sel && sel.closest && sel.closest(".nx-size"), inp = w && w.querySelector(".nx-size-in"); if (!inp) return;
    if (document.activeElement !== inp) inp.value = fmtNum(sel.value);
  }
  /** 크기 값을 넣는다 - 목록 select 에 값(없으면 끼워 넣음) → change(화면 처리기) · 숫자 칸도 같은 값 */
  function setSize(w, v) {
    const sel = w.querySelector("select.nx-size-list"), inp = w.querySelector(".nx-size-in"); if (!sel) return;
    const s = fmtNum(v);
    if (s !== "" && ![...sel.options].some((x) => x.value !== "" && +x.value === +s)) {
      let list = SIZES; try { list = JSON.parse(w.dataset.nszList || "null") || SIZES; } catch (e) { /* 기본 목록 */ }
      const first = sel.options[0] && sel.options[0].value === "" ? sel.options[0].textContent : "";
      sel.innerHTML = options(list, first, +s);
    }
    sel.value = s === "" ? "" : [...sel.options].find((x) => x.value !== "" && +x.value === +s).value;
    if (inp) inp.value = s;
    sel.dispatchEvent(new Event("change", { bubbles: true }));
  }
  function bindSize(host) {
    if (!host || host.__nsz) return; host.__nsz = true;
    const clamp = (inp, n) => Math.max(+inp.min || 1, Math.min(+inp.max || 400, n));
    host.addEventListener("mousedown", (e) => { if (e.target.closest && e.target.closest(".nx-size [data-nsz]")) e.preventDefault(); });  // ▲▼ 가 글 편집 상자의 선택·초점을 뺏지 않게
    host.addEventListener("click", (e) => {
      const b = e.target.closest && e.target.closest(".nx-size [data-nsz]"); if (!b || !host.contains(b)) return;
      e.preventDefault(); e.stopPropagation();
      const w = b.closest(".nx-size"), inp = w.querySelector(".nx-size-in"), sel = w.querySelector("select.nx-size-list"), dir = +b.dataset.nsz;
      let list = SIZES; try { list = JSON.parse(w.dataset.nszList || "null") || SIZES; } catch (er) { /* 기본 목록 */ }
      const now = +(inp.value || sel.value || inp.placeholder) || 0, s = [...list].map(Number).sort((a, c) => a - c);
      let n = dir > 0 ? s.find((x) => x > now + 1e-9) : [...s].reverse().find((x) => x < now - 1e-9);
      if (n === undefined) n = now + dir;  // 목록 끝을 넘으면 1pt 씩
      setSize(w, clamp(inp, n));
    }, true);
    host.addEventListener("change", (e) => {
      const t = e.target; if (!t || !t.closest || !host.contains(t)) return;
      if (t.classList && t.classList.contains("nx-size-in")) {  // 숫자 칸 - 목록 select 로 넘긴다(화면 처리기는 select 의 change 만 본다)
        e.stopPropagation();
        if (t.__nszDone === t.value) return;  /* Enter 로 이미 반영한 값 - 초점이 빠질 때 브라우저가 보내는 change 로 두 번 적용(실행 취소 두 번)하지 않게 */
        t.__nszDone = t.value;
        const w = t.closest(".nx-size"); if (t.value === "") { const sel = w.querySelector("select.nx-size-list"); if (sel && sel.options[0] && sel.options[0].value === "") setSize(w, ""); return; }
        if (!isFinite(+t.value) || +t.value <= 0) { syncSize(w.querySelector("select.nx-size-list")); return; }
        setSize(w, clamp(t, Math.round(+t.value * 2) / 2));
      } else if (t.classList && t.classList.contains("nx-size-list")) syncSize(t);
    }, true);
    host.addEventListener("input", (e) => { const t = e.target; if (t && t.classList && t.classList.contains("nx-size-in")) t.__nszDone = undefined; }, true);  /* 새로 치면 다시 반영 대상 */
    host.addEventListener("keydown", (e) => {  // 숫자 칸의 Enter = 바로 반영(change) · 다른 화면 단축키로 새지 않게
      const t = e.target; if (!t || !t.classList || !t.classList.contains("nx-size-in")) return;
      if (e.key === "Enter" && !e.isComposing) { e.preventDefault(); e.stopPropagation(); t.dispatchEvent(new Event("change", { bubbles: true })); }
      else if (e.key === "ArrowUp" || e.key === "ArrowDown") { e.preventDefault(); e.stopPropagation(); const b = t.closest(".nx-size").querySelector(`[data-nsz="${e.key === "ArrowUp" ? 1 : -1}"]`); if (b) b.click(); }
    }, true);
  }

  // ---- 그림 배율 칸(원본 대비 % - 세 화면 공용 마크업) = 크기 칸(sizeHtml) 둘: 가로 · 세로. ▲▼ = 목록(SCALES)의 다음 · 앞 값 · Enter = 바로 반영 · 목록 = 빠른 고르기(bindSize 그대로)
  //   scaleHtml(o) → HTML. o: x · y(지금 % - 모르면 "") · attrX · attrY(목록 select 에 더할 속성 - 화면의 data-* · 다른 칸과 겹치지 않는 이름) · first(빈 값 글 - 원본을 아직 모를 때)
  //   계산(% ↔ 크기 · 자르기 · 비율 고정)은 NexaObjects.scaleOf · sizeAtScale · 화면은 select 의 change 만 받는다(sizeHtml 과 같다)
  const SCALES = [10, 25, 50, 75, 100, 150, 200, 300];
  function scaleHtml(o = {}) {
    const one = (attr, v, w) => sizeHtml({ attr, list: SCALES, value: v, min: 1, max: 1000, first: o.first || "", title: `${w} 배율(원본 대비 %)`, unit: "%" });
    return `<div class="two nx-scale"><span>가로</span>${one(o.attrX || "", o.x, "가로")}<span>세로</span>${one(o.attrY || "", o.y, "세로")}</div>`;
  }

  // ---- 글꼴 고르기(세 화면 같은 역할 키 · 순서 · 이름) - 역할 = 문서 · 덱의 글꼴 세트를 따르는 값
  //   FONT_ROLES = [[body, 본문 글꼴], [heading, 제목 글꼴], [mono, 고정폭 글꼴]] · roleIn(v) = 화면의 옛 역할 키를 공용 키로(페이지 title → heading)
  //   fontHtml(o) → <select>. o: id · attr · title · first(빈 값의 글 - false 면 빈 값 없음) · value(지금 값 - 역할 또는 이름) · mixed(섞임 - 고른 것 없이 '섞임') · names · base ·
  //        inner(true = <option> 들만 - 화면에 이미 있는 select 의 innerHTML 로 넣을 때: 처리기를 그대로 둔다)
  //   페이지는 문서에 title 로 적는다(저장 형식 그대로) - 화면이 heading ↔ title 을 바꿔 적는다(page.js)
  const FONT_ROLES = [["body", "본문 글꼴"], ["heading", "제목 글꼴"], ["mono", "고정폭 글꼴"]];
  const roleIn = (v) => (v === "title" ? "heading" : v);
  function fontHtml(o = {}) {
    const cur = o.mixed ? "" : roleIn(o.value || "");
    let h = fontOptions({ first: o.first === false ? "" : o.first || "기본", roles: FONT_ROLES, names: o.names || [], base: o.base });
    if (o.first === false) h = h.replace(/^<option value="">[^<]*<\/option>/, "");
    if (o.mixed) h = `<option value="" disabled selected>섞임</option>` + h;
    else { const k = `<option value="${esc(cur)}"`, i = h.indexOf(k); if (i >= 0) h = h.slice(0, i + k.length) + " selected" + h.slice(i + k.length); }
    if (o.inner) return h;
    return `<select${o.id ? ` id="${esc(o.id)}"` : ""}${o.attr ? " " + o.attr : ""}${o.title ? ` title="${esc(o.title)}"` : ""}>${h}</select>`;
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
        // 글자색 · 형광 · 시트 칸 배경은 투명도가 없다 - 기억한 마지막 색이 "#rrggbbaa"(슬라이드 표 칸 채움 cell 이 투명도를 쓴 것)면 색 부분만(PG-194)
        const k = lm.dataset.markLast, v = root.NexaColor ? root.NexaColor.base6(root.NexaColor.last(lastKey(opts, k), lastDef(opts, k))) : lastDef(opts, k);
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

  root.NexaFormat = { DEFS, VALUES, html, bind, sync, ALIGNS, alignHtml, syncAlign, SIZES, LINES, options, fontNames, fontFamily, fontOptions,
    sizeHtml, bindSize, syncSize, SCALES, scaleHtml, FONT_ROLES, roleIn, fontHtml };
})(typeof window !== "undefined" ? window : globalThis);
