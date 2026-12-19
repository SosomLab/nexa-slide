// nexa-color.js - 색 고르기(공용 컴포넌트) - 세 편집기가 같은 창으로 색을 고른다(글자색 · 형광 · 채우기 · 선 …).
//   NexaColor.open(anchor, opts) - anchor 아래에 뜬다(자리가 없으면 위로). 누름이 끝난 뒤(다음 틱)에 뜬다.
//     opts: value(지금 값 - 견본에 표시 · "#RRGGBBAA" 면 투명도도) · groups {묶음 이름: [토큰 이름…]}(테마 색 - 없으면 표준 색만) · color(값) → CSS 색(토큰 풀기 - 없으면 값 그대로) ·
//           presets [hex…](표준 색 - 기본 STD) · allowNone(기본 true) · noneLabel · custom(직접 고르기 - 기본 true) · hex(직접 고르기 옆 #hex 입력 - 기본 true) ·
//           alpha(투명도 줄 - 기본 false · 켤 수 있는 곳 = 도형 채움 · 선 · 테두리) · lastKey(고른 값을 분리형 단추의 '마지막 색'으로 기억할 이름 - NexaColor.button 의 key) ·
//           onPick(값 | null)  값 = 토큰 이름 또는 "#rrggbb"(소문자) · 투명도가 0 이 아니면 "#rrggbbaa"(테마 색도 이때는 색 값으로 풀어 적는다 - 테마 연결은 끊긴다) · null = 색 없음 ·
//           onClose(picked) 창이 닫힌 뒤(고르지 않고 닫혀도)
//   순서 = 없음 → 테마 색 → 표준 색 → 최근 쓴 색 → 직접 고르기(색 입력 + #hex) → (alpha) 투명도(%) 슬라이더 · 숫자(0 = 불투명)
//   창을 눌러도 글 편집 상자의 선택·초점을 뺏지 않는다(mousedown 기본 동작을 막는다). 직접 고르기의 입력만 초점을 가져간다 -
//   그동안 글 편집기가 "초점을 잃었으니 편집 끝"으로 보지 않게 NexaColor.busy() 로 알린다.
//   NexaColor.close() · NexaColor.busy() → 창이 떠 있는가 · NexaColor.STD
//   최근 쓴 색: 직접 고른 색(색 입력 · #hex - 투명도 포함)을 localStorage "nexa-recent-colors" 에 10개까지 적고, 세 편집기의 색 창에 '최근 쓴 색' 줄로 보인다(opts.recent === false 면 숨김).
//   opts.z = 창의 z-index(대화 상자 위에 띄울 때)
//   견본 단추 = [data-nc](= [data-c] - 슬라이드의 옛 팔레트 메뉴와 같은 이름) · 테마 색 묶음 = .nx-pal.pal
//
//   분리형 색 단추(워드 방식 - 세 화면 같은 모양): NexaColor.button(o) → HTML(단추 두 개 - 나란히)
//     왼쪽 .nx-cb-main[data-ncb-last=key] = '마지막 색'을 바로 적용(안의 막대 .nx-cb-bar = 그 색) · 오른쪽 .nx-cb-more = 창 열기(▾)
//     o: key(= kind - 색 종류 text · hl · fill · line · cell · border) · def(기억이 없을 때의 색) · color(값 → CSS) · icon(왼쪽 단추 안 HTML) · title ·
//        cls(두 단추 공통 class) · attr(오른쪽 단추에 더할 속성 - 화면이 쓰던 data-f 등) · mainAttr(왼쪽 단추에 더할 속성) · bar(false = 막대를 그리지 않음 - icon 이 막대를 가질 때) · more(오른쪽 단추 글 - 기본 ▾)
//   NexaColor.last(kind, def) → 기억한 마지막 색(없으면 def → LAST_DEF) · NexaColor.setLast(kind, v, css) 색 값으로 풀어 기억하고 그 종류의 단추 막대를 칠한다
//   NexaColor.lastPick(kind, def) · setPick(kind, v, {swatch, label}) · splitButton(o) → 색이 아닌 '마지막 설정'(선 굵기 · 선 모양 · 표 테두리 묶음)도 같은 저장 · 같은 분리형 단추
//   최근 쓴 색 = 직접 고르기(색 입력 · #hex)로 고른 값만(투명도가 있으면 "#rrggbbaa" 그대로) · 10개 · 견본(테마 · 표준)을 누른 것은 넣지 않는다
//   NexaColor.isMain(el) → el 이 분리형 단추의 왼쪽(바로 적용)인가 - 화면의 처리기가 열기 대신 last 를 적용할 때
//   NexaColor.openBorder(anchor, opts) - 테두리 창(선 모양 = 굵기 · 색 · 모양 + 선 적용 = 어디에 - 페이지 표 칸의 같은 이름 칸과 같은 구성 · 시트 도구줄 테두리 ▾) → onPick({where, w, c, dash})
//   NexaColor.alphaPct(v) · withAlpha(v, pct, css) · base6(v) - "#RRGGBBAA" 투명도 도우미(NexaShape 와 같은 계산 - 0 = 불투명)
(function (root) {
  "use strict";
  const STD = ["#000000", "#434343", "#7f7f7f", "#bfbfbf", "#ffffff", "#c00000", "#e5484d", "#f59e0b",
    "#ffd400", "#22a06b", "#0b8f8f", "#1a73e8", "#0b4a9e", "#7c3aed", "#c026d3", "#8b5e34"];
  const esc = (s) => String(s == null ? "" : s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
  const LS_RECENT = "nexa-recent-colors", LS_LAST = "nexa-last-colors", RECENT_MAX = 10, HEX6 = /^#[0-9a-f]{6}$/, HEX8 = /^#[0-9a-f]{8}$/i, HEXIN = /^#?([0-9a-f]{6}|[0-9a-f]{3})$/i;
  function recent() { try { const a = JSON.parse(root.localStorage.getItem(LS_RECENT) || "[]"); return Array.isArray(a) ? a.filter((x) => typeof x === "string" && (HEX6.test(x) || HEX8.test(x))).map((x) => x.toLowerCase()).slice(0, RECENT_MAX) : []; } catch (e) { return []; } }
  function remember(v) { const x = String(v || "").toLowerCase(); if (!HEX6.test(x) && !HEX8.test(x)) return; try { root.localStorage.setItem(LS_RECENT, JSON.stringify([x, ...recent().filter((y) => y !== x)].slice(0, RECENT_MAX))); } catch (e) { /* 저장소를 못 쓰면 기억하지 않는다 */ } }

  /** "#RRGGBBAA" 의 색 부분 - 그 밖의 값은 그대로 */
  const base6 = (v) => (HEX8.test(v || "") ? String(v).slice(0, 7) : v || "");
  /** 투명도 %(0 = 불투명) - "#RRGGBBAA" 의 끝 두 자리에서 · 그 밖의 값은 0 */
  const alphaPct = (v) => (HEX8.test(v || "") ? Math.round((1 - parseInt(String(v).slice(7), 16) / 255) * 100) : 0);
  /** 색에 투명도 %를 붙인 값 - 0 이면 색 그대로(토큰도 그대로) · 0 보다 크면 css 로 풀어 "#rrggbbaa"(풀 수 없는 색이면 그대로) */
  function withAlpha(v, pct, css) {
    const p = Math.max(0, Math.min(100, Math.round(+pct || 0)));
    if (!v) return v;
    const c = String((css || ((x) => x))(base6(v)) || "").toLowerCase();
    if (!p) return HEX8.test(v) ? (HEX6.test(c) ? c : base6(v)) : v;
    if (!HEX6.test(c)) return v;
    return c + Math.round((1 - p / 100) * 255).toString(16).padStart(2, "0");
  }
  /** #hex 입력 글 → "#rrggbb"(소문자) | null - 세 자리는 늘린다 · # 은 없어도 된다 */
  function parseHex(s) { const m = HEXIN.exec(String(s || "").trim()); if (!m) return null; const h = m[1].length === 3 ? m[1].replace(/./g, (c) => c + c) : m[1]; return "#" + h.toLowerCase(); }

  // ---- 분리형 단추의 '마지막으로 고른 것'(종류별 · 워드/PPT 방식) - localStorage "nexa-last-colors" = {종류: 값} · 세 화면 · 새로고침 · 다른 문서에서도 같은 값
  //   색 종류(KINDS) = text 글자색 · hl 형광펜(글자 배경) · fill 도형 채움 · line 도형 선 · cell 표 칸 채움(음영 · 시트 칸 배경) · border 표 테두리 색 - 값 = "#rrggbb" 또는 "#rrggbbaa"
  //     (토큰 이름은 화면마다 달라 고른 순간 색 값으로 풀어 적는다 - setLast 의 css). 처음 값(LAST_DEF) = PPT 기본(글자 빨강 · 형광 노랑 · 채움/음영 = Office 강조 1 · 선/테두리 검정)
  //   색이 아닌 종류(선 굵기 lw · 선 모양 dash · 표 테두리 묶음 tborder 등 - NexaShape · 화면이 정한다)도 같은 키 아래 JSON 값으로 - lastPick · setPick · splitButton
  const LAST_DEF = { text: "#ff0000", hl: "#ffff00", fill: "#4472c4", line: "#000000", cell: "#4472c4", border: "#000000" };
  /** 막대에 칠할 CSS 색 - #hex(투명도 포함)는 그대로(CSS 가 #RRGGBBAA 를 받는다), 토큰은 css 로 */
  const barCss = (v, css) => (/^#[0-9a-f]{6}([0-9a-f]{2})?$/i.test(v || "") ? v : (css ? css(v) : v) || v);
  /** 색 값 → "#rrggbb[aa]"(소문자) | "" - 토큰은 css 로 풀고 투명도(끝 두 자리)는 남긴다 */
  function toHex(v, css) {
    if (typeof v !== "string" || !v) return "";
    if (/^#[0-9a-f]{6}([0-9a-f]{2})?$/i.test(v)) return v.toLowerCase();
    const c = String((css ? css(base6(v)) : "") || "").toLowerCase();
    return HEX6.test(c) ? c : HEX8.test(c) ? c : "";
  }
  function lastAll() { try { const o = JSON.parse(root.localStorage.getItem(LS_LAST) || "{}"); return o && typeof o === "object" && !Array.isArray(o) ? o : {}; } catch (e) { return {}; } }
  /** 그 종류의 마지막으로 고른 값(아무 JSON 값) - 없으면 def(색 종류는 LAST_DEF) */
  function lastPick(kind, def) { const o = lastAll(); return kind && o[kind] !== undefined && o[kind] !== null && o[kind] !== "" ? o[kind] : def !== undefined ? def : LAST_DEF[kind]; }
  /** 그 종류의 값을 기억한다 - 그 종류의 분리형 단추(왼쪽)의 견본을 다시 그린다(색 = 막대 · 그 밖 = o.swatch(v) 로 받은 HTML - setPick(kind, v, {swatch})) */
  function setPick(kind, v, o = {}) {
    if (!kind || v === undefined || v === null || v === "") return;
    const all = lastAll(); all[kind] = v;
    try { root.localStorage.setItem(LS_LAST, JSON.stringify(all)); } catch (e) { /* 저장소를 못 쓰면 이 창에서만 */ }
    if (typeof document === "undefined" || !document.querySelectorAll) return;
    for (const b of document.querySelectorAll(`[data-ncb-last="${String(kind).replace(/["\\]/g, "")}"]`)) {
      const bar = b.querySelector(".nx-cb-bar"); if (bar && typeof v === "string") bar.style.background = barCss(v, o.css);
      const sw = b.querySelector(".nx-cb-sw"); if (sw && o.swatch) sw.innerHTML = o.swatch(v);
      b.title = (b.dataset.ncbTitle || "") + " - " + (o.label ? o.label(v) : typeof v === "string" ? v : "마지막 설정");
    }
  }
  /** 색 종류의 마지막 색 - 값은 늘 색 값("#rrggbb[aa]") */
  const last = (kind, def) => { const v = lastPick(kind, def); return typeof v === "string" ? v : def !== undefined ? def : LAST_DEF[kind]; };
  /** 색을 기억한다 - 토큰은 css 로 풀어서(풀 수 없으면 기억하지 않는다) */
  function setLast(kind, v, css) { const h = toHex(v, css); if (h) setPick(kind, h, { css }); }
  const isMain = (el) => !!(el && el.closest && el.closest("[data-ncb-last]"));
  /** 분리형 단추 HTML(일반) - 왼쪽 [data-ncb-last=kind] = 마지막 값 바로 적용(견본 .nx-cb-sw = swatch(값) HTML) · 오른쪽 ▾ = 고르기(창 · 메뉴)
   *  o: kind(= key) · def · icon · swatch(값) → HTML · label(값) → 풍선말 글 · title · cls · attr(오른쪽) · mainAttr(왼쪽) · more · moreTitle */
  function splitButton(o = {}) {
    const kind = o.kind || o.key || "", v = lastPick(kind, o.def), cls = o.cls || "ib", title = o.title || "고르기";
    const lab = o.label ? o.label(v) : typeof v === "string" ? v : "마지막 설정";
    const sw = o.swatch ? `<span class="nx-cb-sw">${o.swatch(v)}</span>` : "";
    return `<button type="button" class="${esc(cls)} nx-cb-main" data-ncb-last="${esc(kind)}" data-ncb-title="${esc(title)}"${o.mainAttr ? " " + o.mainAttr : ""} title="${esc(title)}${lab ? " - " + esc(lab) : ""}" aria-label="${esc(title)} - 마지막 설정 다시 적용">${o.icon || ""}${sw}${o.bar || ""}</button>`
      + `<button type="button" class="${esc(cls)} nx-cb-more"${o.attr ? " " + o.attr : ""} title="${esc(o.moreTitle || title)}" aria-label="${esc(title)} - 고르기" aria-haspopup="dialog">${o.more === undefined ? "▾" : o.more}</button>`;
  }
  /** 분리형 색 단추 HTML(왼쪽 = 마지막 색 바로 적용 · 막대 = 그 색 · 오른쪽 ▾ = 색 창) - o.key(또는 kind) = 색 종류 */
  function button(o = {}) {
    const css = o.color || ((x) => x), kind = o.kind || o.key, v = last(kind, o.def);
    const bar = o.bar === false ? "" : `<span class="nx-cb-bar" style="background:${esc(v ? barCss(v, css) : "transparent")}"></span>`;
    return splitButton({ ...o, kind, def: v, bar, label: (x) => (typeof x === "string" ? x : "") });
  }

  // ---- 선 모양 고르기(분리형 단추의 ▾ - 색이 아닌 것) - 공용 목록 창 · 선 굵기(pt) · 선 모양의 '마지막 설정'(종류 lstyle = {w(pt), dash})
  const LINE_W = [0.25, 0.5, 0.75, 1, 1.5, 2.25, 3, 4.5, 6], LINE_DASH = [["solid", "실선"], ["dash", "긴 점선"], ["dot", "점선"]];
  /** 선 모양 견본 HTML(굵기 · 모양을 그린 짧은 선) */
  function lineSwatch(v) {
    const o = v && typeof v === "object" ? v : {}, w = Math.max(0.5, Math.min(4, (+o.w || 1) * 0.9)), da = o.dash === "dash" ? ' stroke-dasharray="5 3"' : o.dash === "dot" ? ' stroke-dasharray="1.5 2.5"' : "";
    return `<svg viewBox="0 0 22 8" width="22" height="8" aria-hidden="true" style="display:block;pointer-events:none"><path d="M1 4h20" stroke="currentColor" stroke-width="${w}"${da} fill="none"/></svg>`;
  }
  const lineLabel = (v) => (v && typeof v === "object" ? `${+v.w || 1}pt · ${(LINE_DASH.find(([k]) => k === (v.dash || "solid")) || LINE_DASH[0])[1]}` : "");
  /** 목록 창 - items [{h} | {label, value, on, html}] · onPick(value) · 밖을 누르거나 Esc 면 닫힌다(누름이 끝난 뒤 뜬다 - 색 창과 같은 규칙) */
  function openList(anchor, items, onPick, opts = {}) {
    close(false);
    const tok = {}; pending = tok;
    setTimeout(() => {
      if (pending !== tok) return; pending = null;
      const d = document, m = d.createElement("div"); m.className = "menu nx-color nx-list"; m.setAttribute("role", "menu");
      m.innerHTML = items.map((it, i) => (it.h ? `<div class="h">${esc(it.h)}</div>` : `<button type="button" role="menuitem" data-nl="${i}" class="${it.on ? "on" : ""}" style="display:flex;align-items:center;gap:8px">${it.html || ""}<span>${it.on ? "✓ " : ""}${esc(it.label)}</span></button>`)).join("");
      if (opts.z) m.style.zIndex = String(opts.z);
      d.body.appendChild(m);
      const r = anchor && anchor.getBoundingClientRect ? anchor.getBoundingClientRect() : { left: 0, bottom: 0, top: 0 };
      m.style.left = Math.max(6, Math.min(r.left, root.innerWidth - m.offsetWidth - 6)) + "px";
      m.style.top = (r.bottom + 4 + m.offsetHeight > root.innerHeight - 6 ? Math.max(6, r.top - 4 - m.offsetHeight) : r.bottom + 4) + "px";
      m.addEventListener("mousedown", (e) => e.preventDefault());
      m.addEventListener("click", (e) => { const b = e.target.closest("[data-nl]"); if (!b) return; const it = items[+b.dataset.nl]; close(true); if (onPick) onPick(it.value); });
      const out = (e) => { if (cur && !cur.el.contains(e.target) && !(anchor && anchor.contains && anchor.contains(e.target))) close(false); };
      const key = (e) => { if (e.key === "Escape" && cur) { e.preventDefault(); e.stopPropagation(); close(false); } };
      d.addEventListener("mousedown", out, true); d.addEventListener("keydown", key, true);
      cur = { el: m, opts: {}, off: () => { d.removeEventListener("mousedown", out, true); d.removeEventListener("keydown", key, true); } };
    }, 0);
  }
  /** 선 모양 목록 창(굵기 pt · 모양) - now = {w, dash} 지금 값 · onPick({w} | {dash}) 고른 한 가지 - 부르는 쪽이 마지막 설정에 합쳐 적는다(lineMerge) */
  function openLine(anchor, now, onPick, opts = {}) {
    const n = now && typeof now === "object" ? now : {};
    openList(anchor, [{ h: "선 굵기" }, ...LINE_W.map((w) => ({ label: w + "pt", value: { w }, on: +n.w === w, html: lineSwatch({ w, dash: n.dash }) })),
      { h: "선 모양" }, ...LINE_DASH.map(([k, l]) => ({ label: l, value: { dash: k }, on: (n.dash || "solid") === k, html: lineSwatch({ w: n.w, dash: k }) }))], onPick, opts);
  }
  // ---- 표 테두리의 '마지막 설정'(종류 tborder = {where, w(pt), c("#rrggbb" | "" 기본), dash}) - PPT 의 '테두리' 단추처럼 변 고르기까지 다시 적용
  //   where = 공용 이름: all 모두 · box 바깥 · inner 안쪽 · top · bottom · left · right · clear 지우기(세 화면이 자기 표 모형으로 옮긴다 - 못 하는 변은 가장 가까운 것으로)
  //   dash = solid · dash · dot · none(모양 '없음' = 고른 변에 선 없음을 명시 - 표 기본 선을 가린다 · 시트는 지우기와 같은 결과 · PG-134 ⑤)
  //   '지우기'(어디에) = 고른 범위의 칸 수준 설정을 없앤다(표 기본 선으로 돌아감 · 이웃 칸의 맞닿은 변도) - 세 화면 같은 뜻
  const TB_DEF = { where: "all", w: 1, c: "", dash: "solid" };
  /** 테두리 창의 모양 목록 - 선 모양(LINE_DASH) + 없음 */
  const BORDER_DASH = [...LINE_DASH, ["none", "없음"]];
  const TB_WHERE = { all: "모두", box: "바깥", inner: "안쪽", top: "위", bottom: "아래", left: "왼쪽", right: "오른쪽", clear: "지우기" };
  /** 슬라이드 셀 메뉴의 "each:<변>" 같은 화면 이름 → 공용 where */
  function tbWhere(w) { const m = /^each:([TBLR]+)$/.exec(w || ""); if (!m) return TB_WHERE[w] ? w : "all"; return { T: "top", B: "bottom", L: "left", R: "right" }[m[1]] || "all"; }
  /** 표 테두리 견본 HTML(네모 칸 넷 - 고른 변만 진하게) */
  function borderSwatch(v) {
    const o = v && typeof v === "object" ? v : TB_DEF, w = tbWhere(o.where), c = /^#[0-9a-f]{6}/i.test(o.c || "") ? String(o.c).slice(0, 7) : "currentColor";
    const on = { top: "M1 1h12", bottom: "M1 13h12", left: "M1 1v12", right: "M13 1v12", inner: "M7 1v12M1 7h12" };
    const want = w === "all" ? ["top", "bottom", "left", "right", "inner"] : w === "box" ? ["top", "bottom", "left", "right"] : w === "clear" ? [] : [w];
    const none = o.dash === "none", da = o.dash === "dash" ? ' stroke-dasharray="3 2"' : o.dash === "dot" ? ' stroke-dasharray="1 1.5"' : none ? ' stroke-dasharray="0.5 1.5" stroke-opacity="0.5"' : "";  // 없음 = 고른 변을 옅은 점으로
    return `<svg viewBox="0 0 14 14" width="14" height="14" aria-hidden="true" style="display:block;pointer-events:none"><path d="M1 1h12v12H1zM7 1v12M1 7h12" stroke="#bbb" stroke-width="0.6" fill="none" stroke-dasharray="1 1"/>`
      + (want.length ? `<path d="${want.map((k) => on[k]).join("")}" stroke="${esc(c)}" stroke-width="${none ? 1 : Math.max(1, Math.min(2.5, +o.w || 1))}"${da} fill="none"/>` : `<path d="M3 3l8 8M11 3l-8 8" stroke="currentColor" stroke-width="1"/>`) + `</svg>`;
  }
  const borderLabel = (v) => { const o = v && typeof v === "object" ? v : TB_DEF; return o.dash === "none" ? `${TB_WHERE[tbWhere(o.where)]} · 없음` : `${TB_WHERE[tbWhere(o.where)]} · ${+o.w || 1}pt · ${(LINE_DASH.find(([k]) => k === (o.dash || "solid")) || LINE_DASH[0])[1]}${o.c ? " · " + o.c : ""}`; };
  /** 표 테두리를 기억한다(공용 where 로 바꿔 · 색은 색 값으로) */
  function setBorder(v, css) { const o = { ...TB_DEF, ...(v || {}) }; o.where = tbWhere(o.where); o.c = toHex(o.c, css).slice(0, 7); o.w = +o.w || 1; o.dash = o.dash || "solid"; setPick("tborder", o, { swatch: borderSwatch, label: borderLabel }); return o; }
  /** 표 테두리 분리형 단추 HTML(왼쪽 = 마지막 테두리 · 오른쪽 ▾ = 화면의 테두리 메뉴) */
  const borderButton = (o = {}) => splitButton({ kind: "tborder", def: TB_DEF, swatch: borderSwatch, label: borderLabel, title: "테두리", ...o });
  /** 테두리 창(분리형 테두리 단추의 ▾ - 세 화면이 같이 쓴다: 슬라이드 서식 줄 '셀 테두리' · 페이지 옆 패널 칸 절 '테두리' · 시트 도구줄 · PG-134 ⑤) - 구성 · 문구 같음:
   *  선 모양 = 굵기(LINE_W pt) · 색(공용 색 창 - opts.groups 그 화면의 색 묶음 · '기본' = 그 화면의 표 기본 선 색) · 모양(BORDER_DASH - 실선 · 긴 점선 · 점선 · 없음) → 선 적용 = 어디에(TB_WHERE 의 여덟 - 지우기 포함).
   *  굵기 · 모양 · 색은 창 안에서 바꾸고(적용하지 않는다) '선 적용'의 한 자리를 누르면 onPick({where, w(pt), c, dash}) 후 닫힌다(기억은 부르는 쪽 - setBorder · 저장 형식으로 옮기기는 NexaBorder.fromPick).
   *  opts: now(시작 값 - 없으면 마지막 테두리 tborder) · groups · color(값 → CSS) · z · onPick */
  function openBorder(anchor, opts = {}) {
    const st = { ...TB_DEF, ...(opts.now || lastPick("tborder", TB_DEF)) };
    close(false);
    const tok = {}; pending = tok;
    setTimeout(() => {
      if (pending !== tok) return; pending = null;
      const d = document, m = d.createElement("div"); m.className = "menu nx-color nx-border"; m.setAttribute("role", "dialog"); m.setAttribute("aria-label", "테두리");
      const css = opts.color || ((v) => v), cHex = st.c ? barCss(st.c, css) : "";
      const sel = (k, list) => `<select data-nbd="${k}" title="${k === "w" ? "선 굵기(pt)" : "선 종류"}"${k === "w" && st.dash === "none" ? " disabled" : ""}>${list.map(([v, l]) => `<option value="${esc(v)}"${String(st[k]) === String(v) ? " selected" : ""}>${esc(l)}</option>`).join("")}</select>`;
      const ws = LINE_W.includes(+st.w) ? LINE_W : [...LINE_W, +st.w].sort((a, b) => a - b);
      m.innerHTML = `<div class="h">선 모양</div><div style="display:flex;gap:4px;align-items:center;padding:2px 8px 6px">${sel("w", ws.map((w) => [w, w + "pt"]))}`
        + `<button type="button" data-nbd-c="1" title="선 색${st.c ? " " + esc(st.c) : " - 기본"}" aria-label="선 색" style="width:34px;height:22px;padding:0;border:1px solid #bbb;background:${esc(cHex || "transparent")}">${cHex ? "" : "기본"}</button>`
        + `${sel("dash", BORDER_DASH)}</div><div class="h">선 적용</div>`
        + Object.entries(TB_WHERE).map(([k, l]) => `<button type="button" role="menuitem" data-nbd-w="${k}" style="display:flex;align-items:center;gap:8px">${borderSwatch({ ...st, where: k })}<span>${esc(l)}</span></button>`).join("");
      if (opts.z) m.style.zIndex = String(opts.z);
      d.body.appendChild(m);
      const r = anchor && anchor.getBoundingClientRect ? anchor.getBoundingClientRect() : { left: 0, bottom: 0, top: 0 };
      m.style.left = Math.max(6, Math.min(r.left, root.innerWidth - m.offsetWidth - 6)) + "px";
      m.style.top = (r.bottom + 4 + m.offsetHeight > root.innerHeight - 6 ? Math.max(6, r.top - 4 - m.offsetHeight) : r.bottom + 4) + "px";
      const redraw = () => { for (const b of m.querySelectorAll("[data-nbd-w]")) b.firstElementChild.outerHTML = borderSwatch({ ...st, where: b.dataset.nbdW }); };
      m.addEventListener("mousedown", (e) => { if (!e.target.closest("select")) e.preventDefault(); });
      m.addEventListener("change", (e) => { const s = e.target.closest("[data-nbd]"); if (!s) return; st[s.dataset.nbd] = s.dataset.nbd === "w" ? +s.value : s.value; const wsel = m.querySelector("[data-nbd=w]"); if (wsel) wsel.disabled = st.dash === "none"; redraw(); });  // 모양 '없음'이면 굵기는 쓰지 않는다
      m.addEventListener("click", (e) => {
        const b = e.target.closest("button"); if (!b) return;
        if (b.dataset.nbdC) {  // 색 - 공용 색 창(이 창은 닫혔다가 고른 색으로 다시 뜬다)
          const keep = { ...st };
          open(anchor, { value: st.c || "", groups: opts.groups || {}, color: opts.color, noneLabel: "기본", z: opts.z, lastKey: "border",
            onPick: (v) => { keep.c = v || ""; }, onClose: () => setTimeout(() => openBorder(anchor, { ...opts, now: keep }), 0) });
          return;
        }
        if (b.dataset.nbdW) { const v = { ...st, where: b.dataset.nbdW }; close(true); if (opts.onPick) opts.onPick(v); }
      });
      const out = (e) => { if (cur && !cur.el.contains(e.target) && !(anchor && anchor.contains && anchor.contains(e.target))) close(false); };
      const key = (e) => { if (e.key === "Escape" && cur) { e.preventDefault(); e.stopPropagation(); close(false); } };
      d.addEventListener("mousedown", out, true); d.addEventListener("keydown", key, true);
      cur = { el: m, opts: {}, off: () => { d.removeEventListener("mousedown", out, true); d.removeEventListener("keydown", key, true); } };
    }, 0);
  }
  /** 선 모양 마지막 설정에 고른 것을 합친 값({w, dash}) - 기억까지 한다 */
  function lineMerge(part) { const l = lastPick("lstyle", { w: 1, dash: "solid" }), v = { w: +l.w || 1, dash: l.dash || "solid", ...(part || {}) }; setPick("lstyle", v, { swatch: lineSwatch, label: lineLabel }); return v; }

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
    const d = document, css = opts.color || ((v) => v), raw = opts.value == null ? "" : String(opts.value), val = base6(raw);  // #RRGGBBAA 는 색 부분으로 견준다(투명도는 아래 투명도 줄)
    const useAlpha = !!opts.alpha, a0 = useAlpha ? alphaPct(raw) : 0;
    const m = d.createElement("div"); m.className = "menu nx-color"; m.setAttribute("role", "dialog"); m.setAttribute("aria-label", "색 고르기");
    const sw = (v, title) => `<button type="button" data-nc="${esc(v)}" data-c="${esc(v)}" class="${String(v).toLowerCase() === val.toLowerCase() ? "on" : ""}" title="${esc(title || v)}" aria-label="${esc(title || v)}" style="background:${esc(css(v))}"></button>`;
    let h = "";
    if (opts.allowNone !== false) h += `<button type="button" data-nc-none="1">${val ? "" : "✓ "}${esc(opts.noneLabel || "색 없음")}</button>`;
    for (const [g, names] of Object.entries(opts.groups || {})) if (Array.isArray(names) && names.length) h += `<div class="h">${esc(g)}</div><div class="nx-pal pal">${names.map((n) => sw(n, n + " " + css(n))).join("")}</div>`;
    const std = (opts.presets || STD).map((x) => String(x).toLowerCase());
    h += `<div class="h">표준 색</div><div class="nx-pal">${(opts.presets || STD).map((x) => sw(x)).join("")}</div>`;
    // 최근 쓴 색 - 직접 고른 색(투명도 포함 "#rrggbbaa" 도)만 · 투명도 줄이 없는 창에는 색 부분만 쓰이므로 투명도 있는 것은 뺀다(같은 색 두 번 보이지 않게)
    const rc = opts.recent === false ? [] : [...new Set(recent().filter((x) => !std.includes(x) && (useAlpha || HEX6.test(x))))];
    if (rc.length) h += `<div class="h">최근 쓴 색</div><div class="nx-recent">${rc.map((x) => `<button type="button" data-nc="${esc(x)}" data-c="${esc(x)}" data-nc-recent="1" class="${x === raw.toLowerCase() ? "on" : ""}" title="${esc(x)}" aria-label="${esc(x)}" style="background:${esc(barCss(x))}"></button>`).join("")}</div>`;
    const cv = String(css(val) || ""), hex = HEX6.test(cv.toLowerCase()) ? cv.toLowerCase() : HEX8.test(cv) ? cv.slice(0, 7).toLowerCase() : "#c8553d";
    if (opts.custom !== false) h += `<div class="h">직접 고르기</div><div class="nx-pal-custom"><input type="color" value="${esc(hex)}" aria-label="색 직접 고르기">`
      + (opts.hex !== false ? `<input type="text" class="nx-hex" data-nc-hex="1" value="${esc(hex)}" maxlength="7" spellcheck="false" aria-label="색 값(#RRGGBB)" title="색 값 #RRGGBB - Enter 로 적용">` : "")
      + `<button type="button" class="chip sm" data-nc-apply="1">이 색 쓰기</button></div>`;
    if (useAlpha) h += `<div class="h">투명도</div><div class="nx-alpha"><input type="range" min="0" max="100" step="5" value="${a0}" data-nc-alpha="1" aria-label="투명도(%) - 0 = 불투명">`
      + `<input type="number" min="0" max="100" step="5" value="${a0}" data-nc-alphan="1" aria-label="투명도(%)" title="투명도(%) - 0 = 불투명"><span>%</span>`
      + `<button type="button" class="chip sm" data-nc-alphaok="1"${val ? "" : " disabled"} title="지금 색에 이 투명도만 적용">적용</button></div>`;
    m.innerHTML = h;
    if (opts.z) m.style.zIndex = String(opts.z);
    d.body.appendChild(m);
    const r = anchor && anchor.getBoundingClientRect ? anchor.getBoundingClientRect() : null;
    let x = r ? r.left : (anchor && anchor.x) || 0, y = r ? r.bottom + 4 : (anchor && anchor.y) || 0;
    x = Math.max(6, Math.min(x, root.innerWidth - m.offsetWidth - 6));
    if (y + m.offsetHeight > root.innerHeight - 6) y = Math.max(6, (r ? r.top - 4 : y) - m.offsetHeight);
    m.style.left = x + "px"; m.style.top = y + "px";
    const alphaNow = () => { const n = m.querySelector("[data-nc-alphan]"); return n ? Math.max(0, Math.min(100, Math.round(+n.value || 0))) : 0; };
    const pick = (v0, how) => {  // how = "custom"(직접 고르기 · #hex - '최근 쓴 색'에 투명도까지 남긴다) · "recent"(최근 쓴 색 - 그 값 그대로 · 투명도 줄 값은 쓰지 않는다) · 그 밖(견본 - 최근에 넣지 않는다)
      const f = opts.onPick, v = v0 && how === "recent" ? (useAlpha ? v0 : base6(v0)) : v0 && useAlpha ? withAlpha(v0, alphaNow(), css) : v0;
      if (v && how === "custom") remember(v);
      if (v && opts.lastKey) setLast(opts.lastKey, v, css);
      close(true); if (f) f(v);
    };
    const colorIn = m.querySelector("input[type=color]"), hexIn = m.querySelector("[data-nc-hex]");
    let hexLast = false;  // 마지막으로 고친 것이 #hex 글인가(아니면 색 입력의 값을 쓴다 - 색 입력 값을 스크립트로 바꿔도 그 값)
    if (colorIn && hexIn) {
      colorIn.addEventListener("input", () => { hexLast = false; hexIn.value = colorIn.value.toLowerCase(); hexIn.classList.remove("bad"); });
      hexIn.addEventListener("input", () => { hexLast = true; const p = parseHex(hexIn.value); hexIn.classList.toggle("bad", !p && !!hexIn.value.trim()); if (p) colorIn.value = p; });
      hexIn.addEventListener("keydown", (e) => { if (e.key === "Enter" && !e.isComposing) { e.preventDefault(); e.stopPropagation(); const p = parseHex(hexIn.value); if (p) pick(p, "custom"); else hexIn.classList.add("bad"); } });
    }
    const rng = m.querySelector("[data-nc-alpha]"), num = m.querySelector("[data-nc-alphan]");
    if (rng && num) {
      rng.addEventListener("input", () => { num.value = rng.value; });
      num.addEventListener("input", () => { rng.value = String(alphaNow()); });
      num.addEventListener("keydown", (e) => { if (e.key === "Enter" && !e.isComposing && val) { e.preventDefault(); e.stopPropagation(); pick(val); } });
    }
    m.addEventListener("mousedown", (e) => { if (!e.target.closest("input")) e.preventDefault(); });  // 글 편집 상자의 선택·초점을 지킨다
    m.addEventListener("click", (e) => {
      const b = e.target.closest("button"); if (!b || b.disabled) return;
      if (b.dataset.ncNone) pick(null);
      else if (b.dataset.ncApply) { const p = hexLast && hexIn ? parseHex(hexIn.value) : null; if (hexLast && !p) { hexIn.classList.add("bad"); return; } pick(p || colorIn.value.toLowerCase(), "custom"); }
      else if (b.dataset.ncAlphaok) { if (val) pick(val); }
      else if (b.dataset.nc !== undefined) pick(b.dataset.nc, b.dataset.ncRecent ? "recent" : "");
    });
    const out = (e) => { if (cur && !cur.el.contains(e.target) && !(anchor && anchor.contains && anchor.contains(e.target))) close(false); };
    const key = (e) => { if (e.key === "Escape" && cur) { e.preventDefault(); e.stopPropagation(); close(false); } };
    d.addEventListener("mousedown", out, true); d.addEventListener("keydown", key, true);
    cur = { el: m, opts, off: () => { d.removeEventListener("mousedown", out, true); d.removeEventListener("keydown", key, true); } };
    return m;
  }
  // dismiss = 떠 있는 창만 닫는다(띄우려고 기다리는 것은 그대로) - 화면의 "메뉴 닫기"(공용 closeMenu)가 부른다: 창을 연 바로 그 누름에서 불려도 예약한 열기를 지우지 않게
  root.NexaColor = { open, close: () => close(false), dismiss: () => close(false, true), busy: () => { sweep(); return !!cur || !!pending; }, STD,
    LAST_DEF, button, splitButton, TB_DEF, TB_WHERE, BORDER_DASH, tbWhere, borderSwatch, borderLabel, setBorder, borderButton, openBorder, openList, openLine, lineSwatch, lineLabel, lineMerge, LINE_W, LINE_DASH, last, setLast, lastPick, setPick, toHex, isMain, base6, alphaPct, withAlpha, parseHex, recent, remember };
})(typeof window !== "undefined" ? window : globalThis);
