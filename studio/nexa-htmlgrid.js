/* nexa-htmlgrid.js - HTML 표 읽기의 공용 낮은 층(PG-159 · F15 · DR-P49). 세 화면의 표 읽기 넷이 같은 사실을 여기서 읽고, 각자 제 모형으로 옮기는 얇은 어댑터만 갖는다:
 *     슬라이드 NexaClip.htmlTable(서식째 → 표 객체) · NexaClip.htmlGrid(글 격자) / 페이지 칸 parseHtmlGrid(글 격자 + 병합) / 페이지 본문 NexaRich tableOf(블록 - 자체 파서 나무) / 시트 parseHtmlTable(칸 값 + 서식 + Excel 메타).
 *   이 층은 해석을 덜 한 사실만 준다(병합 원점 · 덮인 자리 · 칸 style · 칸 글 · Excel 메타 · 출처). 모형마다 다른 해석(글자 서식 고르기 · 기본값 빼기 · 단위)은 어댑터 몫.
 *   읽기마다 달랐던 세부(span 읽는 법 · CSS 규칙 모으는 법 · 칸 글 걷기)는 옵션 이름으로 남겼다 - 옮기면서 출력을 글자 그대로 지키기 위해서이고(특성 고정 시험 tests/html_grid_check.js),
 *   나중에 하나로 맞출 후보다(옵션마다 주석에 '남긴 차이').
 *
 *   NexaHtmlGrid.htmlGrid(html | <table> 요소, opt) → null | {
 *       doc, tb, trs: [<tr>], rows(격자 행 수), cols(격자 열 수),
 *       cells: [{ td, r, c, rs, cs, ign(엑셀 넘친 글 - colspan 은 자리만), th, st?(opt.css "clip"), css?(opt.css "sheet"), text?(opt.text), xl: { num, str, fmla }(속성 원문 | null) }] (문서 차례),
 *       grid: [[칸 | { of: 칸 }(덮인 자리) | undefined]], colEls: [<col>], src: excel | word | ppt | own | web, excel: 시트의 Excel 판정 }
 *     opt.find  : "strict"(기본 - /<table[\s>]/) | "loose"(/<table/ - 시트. <table/> 도 표로) - 남긴 차이
 *     opt.span  : { maxCs, maxRs(모형 크기 상한 - 어댑터마다), ignore: "inline"(기본 - 칸 style 속성 - 페이지 칸 · 시트) | "css"(규칙까지 합친 style - opt.css "clip" 과 함께 - htmlTable · htmlGrid) | false(넘친 글도 병합으로 - 지금 쓰는 곳 없음) }
 *     opt.css   : "clip"(태그 · .클래스 규칙(대소문자 무시) → 인라인을 합친 객체 - htmlTable) | "sheet"(.클래스 규칙(쉼표 목록의 선택자마다 · 대소문자 그대로 · 태그 규칙은 넣지 않음 - 남긴 차이) + 인라인 선언 글 - 선언 차례가 뜻을 가진다) | 없음
 *     opt.text  : "flat"(br = 줄 · 나머지 글은 빈칸 하나로 - htmlTable · htmlGrid) | "lines"(문단 · 목록 · tr 경계도 줄 · 줄마다 다듬기 - 페이지 칸) | "cell"(문단 · 목록 경계 · &nbsp; 는 남김 - 시트) | 없음
 *     span 읽기는 하나(spanAttrs - 속성 글을 HTML 규칙으로 · "3px" = 3 · colspan 1000 까지 · rowspan 0 = 표 끝까지 · 표 끝을 넘으면 끝까지 - PG-185 ③ 에서 from · clip 옵션을 없앰)
 *   NexaHtmlGrid.spanAttrs(colspan, rowspan, r, n) → { cs, rs } - 위 규칙(DOM 없이 - NexaRich 나무도 같이 쓴다)
 *   NexaHtmlGrid.place(trs, cellsOf, spanOf) → { cells: [{ td, r, c, rs, cs, occ }], rows, cols } - 칸 자리(합친 칸이 덮은 자리를 건너뜀 · 브라우저와 같은 규칙). DOM 이 아닌 나무(NexaRich)도 쓴다
 *   작은 도우미(넷이 따로 갖던 것 가운데 동작이 같은 것): cssColor(v, kind - 시스템 색 windowtext · auto … 를 글자 · 배경 · 선마다 한 규칙으로 - PG-185 ④) · cssDecl · cssPx · bdOfCss · appOf · flatText · blockText · isExcel · srcOf
 *   DOM 이 필요한 것(htmlGrid · flatText · blockText)은 브라우저 DOMParser 를 · place 와 도우미는 문자열만으로 돈다.
 */
(function (root) {
  "use strict";
  // ---------------------------------------------------------------- 색 · 길이 · 선언
  const NAMED = { white: "#FFFFFF", black: "#000000", red: "#FF0000", blue: "#0000FF", green: "#008000", yellow: "#FFFF00", gray: "#808080", grey: "#808080", silver: "#C0C0C0", navy: "#000080",
    maroon: "#800000", orange: "#FFA500", purple: "#800080", teal: "#008080", lime: "#00FF00", aqua: "#00FFFF", fuchsia: "#FF00FF", olive: "#808000" };
  /** 시스템 색 · 키워드(Office 가 붙여넣기 HTML 에 쓰는 windowtext · window · auto 와 CSS 의 initial · inherit · currentcolor · transparent) - 쓰임(kind)마다 한 규칙(PG-185 ④).
   *    "text"(글자색)  : windowtext · auto · initial · window · transparent … = ""(기본색 - 색을 지정하지 않음 · 문서 · 테마의 기본 글자색을 따른다. 검정으로 굳히면 어두운 테마 · 색 있는 칸에서 안 보인다)
   *    "fill"(배경)    : window · auto · initial · transparent … = ""(채움 없음) · windowtext = "#000000"(검정 음영)
   *    "border"(선 색) : windowtext · auto · initial · currentcolor … = "#000000"(Excel · Word 표의 선은 실제로 검정 - 받는 쪽 기본 선 색(시트는 옅은 회색)으로 두면 원본과 달라진다 · DP-P123) · window = "#FFFFFF"(창 바탕색) · transparent = ""(선 없음)
   *    inherit · currentcolor(글자 · 배경) = null(정하지 않음 - 물려받은 것 그대로). 시스템 낱말이 없으면 undefined */
  const SYS = /\b(windowtext|window|auto|initial|unset|revert|inherit|currentcolor|transparent|none|canvastext|canvas|buttontext|buttonface|windowframe|captiontext|graytext|infotext)\b/;
  function sysColor(s, kind) {
    const m = SYS.exec(s); if (!m) return undefined;
    const w = m[1];
    if (kind === "border") return w === "transparent" || w === "none" ? "" : /^(window|canvas|buttonface)$/.test(w) ? "#FFFFFF" : "#000000";  // window = 창 바탕(흰색) 선
    if (w === "inherit" || w === "currentcolor") return null;
    if (kind === "fill" && w === "windowtext") return "#000000";  // 배경의 windowtext = 검정 음영(Word 반전 머리 행 - 빠지면 흰 글자만 남는다)
    return "";
  }
  /** CSS 색 값 → #RRGGBB | null - #rgb · #rrggbb · rgb() · 흔한 이름(값에 다른 낱말이 섞여도 찾는다 - "1pt solid #ECE8E8").
   *  kind("text" | "fill" | "border") 를 주면 시스템 색 · 키워드를 위 sysColor 규칙으로: "" = 기본(색 없음 · 채움 없음 - 물려받은 글자색도 끊는다) · "#000000"(선) · null = 정하지 않음.
   *  kind 없이는 전처럼 시스템 색 = null. 거의 투명한 rgba(알파 < 0.1 - 웹 복사의 rgba(0, 0, 0, 0)) = 색 없음("" | null) */
  function cssColor(v, kind) {
    const s = String(v == null ? "" : v).toLowerCase(); if (!s) return null;
    const none = kind ? "" : null;
    let m = /rgba?\(\s*(\d+)[\s,]+(\d+)[\s,]+(\d+)(?:\s*[,/]\s*([\d.]+%?))?/.exec(s);
    if (m) { if (m[4] != null && (/%$/.test(m[4]) ? parseFloat(m[4]) / 100 : +m[4]) < 0.1) return none; return "#" + [1, 2, 3].map((i) => Math.min(255, +m[i]).toString(16).padStart(2, "0")).join("").toUpperCase(); }
    m = /#([0-9a-f]{6})(?![0-9a-f])/.exec(s); if (m) return "#" + m[1].toUpperCase();
    m = /#([0-9a-f]{3})(?![0-9a-f])/.exec(s); if (m) return "#" + [...m[1]].map((ch) => ch + ch).join("").toUpperCase();
    for (const w of s.split(/[^a-z]+/)) if (NAMED[w]) return NAMED[w];
    if (!kind) return null;
    const y = sysColor(s, kind); return y === undefined ? null : y;
  }
  /** Word '자동' 글자색 - color:black 과 함께 mso-color-alt:windowtext(또는 auto)를 적는다 → 기본색(""). 검정일 때만(color:white + mso-color-alt:windowtext = 어두운 음영 위 '자동' 글자 - 흰색 그대로).
   *  decl = 선언 묶음({ "mso-color-alt": … }) · col = 이미 읽은 글자색 → col | "" (세 읽기 htmlTable · NexaRich · 시트가 같이 쓴다 - PG-185 ④ 실물) */
  function autoText(decl, col) {
    if (col !== "#000000" || !decl) return col;
    return /\b(windowtext|auto)\b/i.test(String(decl["mso-color-alt"] || "")) ? "" : col;
  }
  /** 선언 묶음의 글자색 → cssColor(color, "text") + 위 autoText */
  const textColorOf = (decl) => (decl ? autoText(decl, cssColor(decl.color, "text")) : null);
  /** "속성: 값; …" → { 속성: 값 }(속성 이름은 소문자) */
  function cssDecl(text) { const o = {}; for (const part of String(text == null ? "" : text).split(";")) { const i = part.indexOf(":"); if (i > 0) o[part.slice(0, i).trim().toLowerCase()] = part.slice(i + 1).trim(); } return o; }
  /** CSS 길이 → px | null(pt · px · in · cm · mm · 단위 없는 수 = px) */
  function cssPx(v) {
    const m = /^\s*(-?[\d.]+)\s*(pt|px|in|cm|mm)?\s*$/i.exec(String(v == null ? "" : v)); if (!m) return null;
    const n = parseFloat(m[1]), u = (m[2] || "px").toLowerCase(); if (!isFinite(n)) return null;
    return u === "pt" ? (n * 96) / 72 : u === "in" ? n * 96 : u === "cm" ? (n * 96) / 2.54 : u === "mm" ? (n * 96) / 25.4 : n;
  }
  const BD_OF_CSS = { dashed: "dash", dotted: "dot", double: "double" };
  /** CSS 테두리 값(border · border-top …) → 변 { c, w(px), dash? } | { w: 0 }(선 없음 · 투명한 선) | null(값 없음). 굵기 없으면 1px · 색 없으면 검정(windowtext · auto = cssColor "border") - 공용 모형 칸 bd(F16 · PG-160) */
  function bdOfCss(v) {
    const s = String(v == null ? "" : v).trim().toLowerCase(); if (!s) return null;
    if (/^(none|hidden)\b|^0(?![\d.])/.test(s) || /\b(none|hidden)\b/.test(s)) return { w: 0 };
    const wm = /(-?[\d.]+(?:pt|px|in|cm|mm)?)(?![\w#])/.exec(s.replace(/#[0-9a-f]+|rgba?\([^)]*\)/g, " ")), kw = /\b(thin|medium|thick)\b/.exec(s);
    const px = wm ? cssPx(wm[1]) : kw ? { thin: 1, medium: 3, thick: 5 }[kw[1]] : 1;
    if (px != null && px <= 0) return { w: 0 };
    const dm = /\b(dot-dot-dash|dot-dash-slanted|dot-dash)\b/.test(s) ? [0, "dashed"] : /\b(dashed|dotted|double)\b/.exec(s);  // Excel HTML 의 일점·이점 쇄선(dot-dash · dot-dot-dash · dot-dash-slanted)은 대시로(XLSX 가져오기 dashDot 류와 같다) · hairline = 가는 실선
    const c = cssColor(s, "border"); if (c === "") return { w: 0 };  // 투명한 선 = 선 없음
    return { c: c || "#000000", w: Math.min(20, Math.round((px == null ? 1 : px) * 100) / 100), ...(dm ? { dash: BD_OF_CSS[dm[1]] } : {}) };
  }

  // ---------------------------------------------------------------- 출처
  /** HTML 을 만든 Office 앱(ProgId · Generator 메타) → "powerpoint" | "word" | "excel" | "" */
  function appOf(html) {
    const s = String(html || "").slice(0, 4000), m = /<meta[^>]*name=["']?ProgId["']?[^>]*content=["']?(PowerPoint|Word|Excel)\./i.exec(s) || /<meta[^>]*content=["']?(PowerPoint|Word|Excel)\.[^>]*name=["']?ProgId/i.exec(s) || /<meta[^>]*name=["']?Generator["']?[^>]*content=["']?Microsoft (PowerPoint|Word|Excel)\b/i.exec(s);
    return m ? m[1].toLowerCase() : "";
  }
  /** 시트의 'Excel 표인가' 판정(숫자 원값 · 형식을 믿는가) - Word 문서 머리에도 xmlns:x(…office:excel)가 있어 Word.Document 는 빼고 본다(0.25.225 · W14) */
  const isExcel = (html) => !/content=["']?Word\.Document/i.test(html) && /urn:schemas-microsoft-com:office:excel|x:num|mso-number-format|content="?Excel/i.test(html);
  /** 출처 한 낱말 - own(이 앱이 복사 - 표식) · excel · word · ppt(ProgId · Generator) · excel(ProgId 없는 Excel 꼴 - isExcel) · web */
  function srcOf(html) {
    const s = String(html || "");
    if (/data-nexa-(clip|page)=/.test(s)) return "own";
    const a = appOf(s); if (a) return a === "powerpoint" ? "ppt" : a;
    return isExcel(s) ? "excel" : "web";
  }

  // ---------------------------------------------------------------- 칸 글
  /** 칸 글(flat) - <br> 만 줄바꿈 · 나머지 빈칸(줄바꿈 · 탭 · &nbsp;)은 빈칸 하나 · 앞뒤 다듬기 */
  const flatText = (el) => { const k = el.cloneNode(true); for (const br of k.querySelectorAll("br")) br.replaceWith("\x01"); return (k.textContent || "").replace(/[ \t\r\n\xa0]+/g, " ").replace(/ ?\x01 ?/g, "\n").trim(); };
  /** 칸 글(블록 걷기) - <br> 과 블록 요소(block 정규식) 경계에서 줄바꿈 · 글 노드의 빈칸(ws 정규식)은 빈칸 하나. 다듬기는 부르는 쪽(페이지 · 시트가 다르다) */
  function blockText(td, block, ws) {
    let s = "";
    const walk = (n) => {
      for (const k of n.childNodes) {
        if (k.nodeType === 3) { s += k.nodeValue.replace(ws, " "); continue; }
        if (k.nodeType !== 1) continue;
        const tag = k.nodeName.toLowerCase(); if (tag === "br") { s += "\n"; continue; }
        const b = block.test(tag); if (b && s && !s.endsWith("\n")) s += "\n";
        walk(k);
        if (b && !s.endsWith("\n")) s += "\n";
      }
    };
    walk(td);
    return s;
  }
  const TEXT = {
    flat: flatText,
    // 페이지 칸(남긴 차이 - tr 도 경계 · 빈칸 = \s(&nbsp; 포함) · 줄마다 다듬기)
    lines: (td) => blockText(td, /^(p|div|li|h[1-6]|tr)$/, /\s+/g).split("\n").map((x) => x.trim()).join("\n").replace(/^\n+|\n+$/g, ""),
    // 시트(남긴 차이 - 빈칸 = 공백 · 탭 · 줄바꿈만(&nbsp; = mso-spacerun 은 남김) · 줄 앞뒤 빈칸만 떼기)
    cell: (td) => blockText(td, /^(p|div|li|h[1-6])$/, /[ \t\r\n\f]+/g).replace(/ *\n */g, "\n").replace(/^[ \n]+|[ \n]+$/g, ""),
  };

  // ---------------------------------------------------------------- 칸 자리
  // HTML 의 음이 아닌 정수 읽기(앞 빈칸 · + · 숫자 앞부분 - "3px" = 3) | null(못 읽음 · 음수)
  const nonNeg = (v) => { const m = /^\s*\+?(\d+)/.exec(String(v == null ? "" : v)); return m ? parseInt(m[1], 10) : null; };
  /** 칸의 colspan · rowspan 속성 글 → { cs, rs } - 네 읽기(슬라이드 · 페이지 칸 · 페이지 본문 · 시트)가 같이 쓰는 HTML 규칙 하나(PG-185 ③).
   *  colspan: 못 읽음 · 0 = 1 · 1000 까지(브라우저와 같다). rowspan: 못 읽음 = 1 · 0 = 표 끝까지 · 표 끝을 넘으면 끝까지(r = 이 행 · n = 행 수 - 없으면 자르지 않음).
   *  브라우저는 행 묶음(thead · tbody) 끝에서 자르지만 여기는 표 끝에서 자른다. 모형 크기 상한(페이지 본문 20열 등)은 어댑터 몫 */
  function spanAttrs(colspan, rowspan, r, n) {
    const c = nonNeg(colspan), s = nonNeg(rowspan), left = n == null ? Infinity : Math.max(1, n - (r || 0));
    return { cs: c == null || c < 1 ? 1 : Math.min(1000, c), rs: s == null ? 1 : s === 0 ? (left === Infinity ? 1 : left) : Math.max(1, Math.min(65534, s, left)) };
  }
  /** 행들 → 칸 자리. cellsOf(tr) = 칸 목록 · spanOf(td, r, 행 수) = { rs, cs, occ?(차지하는 열 수 - 없으면 cs) }.
   *  합친 칸이 덮은 자리는 건너뛴다(브라우저 · Word 와 같은 규칙) → { cells: [{ td, r, c, rs, cs, occ }], rows(행 수 · 끝을 넘는 rowspan 포함), cols } */
  function place(trs, cellsOf, spanOf) {
    const taken = [], cells = []; let cols = 0, rows = trs.length;
    trs.forEach((tr, r) => {
      let c = 0;
      for (const td of cellsOf(tr)) {
        while (taken[r] && taken[r][c]) c++;
        const sp = spanOf(td, r, trs.length), rs = sp.rs, cs = sp.cs, occ = sp.occ || cs;
        for (let i = 0; i < rs; i++) for (let j = 0; j < occ; j++) (taken[r + i] = taken[r + i] || [])[c + j] = true;
        cells.push({ td, r, c, rs, cs, occ });
        cols = Math.max(cols, c + occ); rows = Math.max(rows, r + rs);
        c += occ;
      }
    });
    return { cells, rows, cols };
  }

  // ---------------------------------------------------------------- CSS 규칙
  /** clip 꼴 - 태그 · .클래스 규칙(선택자가 tag 나 .cls 하나일 때만 · 소문자) → { "td": {…}, ".xl65": {…} } */
  function rulesClip(doc) {
    const rules = {};
    for (const st of doc.querySelectorAll("style")) {
      const css = String(st.textContent || "").replace(/<!--|-->/g, ""), re = /([^{}]+)\{([^}]*)\}/g; let m;
      while ((m = re.exec(css))) for (const sel of m[1].split(",")) { const k = sel.trim().toLowerCase(); if (/^\.?[\w-]+$/.test(k)) rules[k] = { ...(rules[k] || {}), ...cssDecl(m[2]) }; }
    }
    return rules;
  }
  /** clip 꼴 칸 style - 태그 규칙 → 클래스 규칙(속성 차례) → 인라인.
   *  요소 규칙(td · th · tr · table · body { … })의 color 는 '문서 기본 글자색'(Excel 365 = td {color:black})이라 넣지 않는다 - 기본색(색 지정 없음).
   *  명시 색은 클래스 · 인라인 · <font> 에서 온 것만(시트(요소 규칙을 안 읽음) · NexaRich(tagRule) 와 같은 결과 - PG-185 ④ 실물). 배경 · 테두리의 요소 규칙은 그대로 */
  const DOC_TAG = /^(td|th|tr|table|body)$/;
  /** 요소 규칙 선언 묶음 → 문서 기본 글자색(color · mso-color-alt)을 뺀 사본(td · th · tr · table · body 만 - 그 밖의 태그는 그대로) - styleClip · NexaRich 가 같이 쓴다 */
  function tagRule(tag, decl) {
    if (!decl || !DOC_TAG.test(String(tag || "").toLowerCase()) || (!("color" in decl) && !("mso-color-alt" in decl))) return decl;
    const o = { ...decl }; delete o.color; delete o["mso-color-alt"]; return o;
  }
  function styleClip(rules, el) {
    if (!el) return {};
    const tag = String(el.tagName || "").toLowerCase();
    let o = { ...(tagRule(tag, rules[tag]) || {}) };
    for (const k of String(el.getAttribute("class") || "").split(/\s+/).filter(Boolean)) o = { ...o, ...(rules["." + k.toLowerCase()] || {}) };
    return { ...o, ...cssDecl(el.getAttribute("style")) };
  }
  /** sheet 꼴 - 쉼표 목록의 선택자마다 끝의 .클래스(td.num 도 num)에 규칙 글을 이어 붙인다(대소문자 그대로).
   *  태그 규칙(td { … })은 넣지 않는다 - Excel 은 td 에 문서 기본 글꼴 · 크기 · 세로 맞춤 · 숫자 형식을 적어, 넣으면 모든 칸에 서식이 붙는다(남긴 차이 - clip 과 다르다).
   *  규칙 나누기는 clip 과 같다(@media 같은 묶음 안의 규칙은 읽지 않는다) */
  function rulesSheet(doc) {
    const rules = {};
    for (const st of doc.querySelectorAll("style")) {
      const css = String(st.textContent || "").replace(/<!--|-->/g, ""), re = /([^{}]+)\{([^}]*)\}/g; let m;
      while ((m = re.exec(css))) for (const sel of m[1].split(",")) { const k = /\.([\w-]+)$/.exec(sel.trim()); if (k) rules[k[1]] = (rules[k[1]] || "") + ";" + m[2]; }
    }
    return rules;
  }
  const cssSheet = (rules, td) => [...td.classList].map((c) => rules[c] || "").join(";") + ";" + (td.getAttribute("style") || "");

  // ---------------------------------------------------------------- 표 하나 읽기
  /** HTML(또는 <table> 요소)의 첫 표 → 칸 자리 · 칸 사실 | null (머리 주석 참고) */
  function htmlGrid(src, opt) {
    opt = opt || {};
    let doc = null, tb = null, html = "";
    if (src && typeof src === "object" && src.nodeType === 1) { tb = src; doc = src.ownerDocument; }
    else {
      html = String(src == null ? "" : src);
      if (!(opt.find === "loose" ? /<table/i : /<table[\s>]/i).test(html) || !root.DOMParser) return null;
      try { doc = new root.DOMParser().parseFromString(html, "text/html"); } catch (e) { doc = null; }
      tb = doc && doc.querySelector("table");
    }
    if (!tb) return null;
    const sp = opt.span || {}, ign = sp.ignore === undefined ? "inline" : sp.ignore;
    const rules = opt.css === "clip" ? rulesClip(doc) : opt.css === "sheet" ? rulesSheet(doc) : null;
    const stOf = (td) => (opt.css === "clip" ? styleClip(rules, td) : null);
    const trs = [...tb.rows], sts = new Map();
    const P = place(trs, (tr) => tr.cells, (td, r, n) => {
      let { cs, rs } = spanAttrs(td.getAttribute("colspan"), td.getAttribute("rowspan"), r, n);
      if (sp.maxCs) cs = Math.min(cs, sp.maxCs);
      if (sp.maxRs) rs = Math.min(rs, sp.maxRs);
      const st = stOf(td); if (st) sts.set(td, st);
      // 엑셀은 옆 칸으로 넘쳐 보이는 글을 colspan + mso-ignore:colspan 으로 적는다 - 병합이 아니다(자리만 차지하고 나머지 칸은 빈칸)
      const off = ign === "inline" ? /mso-ignore\s*:\s*colspan/i.test(td.getAttribute("style") || "") : ign === "css" ? cs > 1 && /colspan/i.test((st && st["mso-ignore"]) || "") : false;
      return off ? { rs, cs: 1, occ: cs } : { rs, cs };
    });
    const grid = Array.from({ length: P.rows }, () => []), tf = opt.text ? TEXT[opt.text] : null;
    const cells = P.cells.map((p) => {
      const td = p.td, cell = { td, r: p.r, c: p.c, rs: p.rs, cs: p.cs, ign: p.occ !== p.cs, occ: p.occ, th: /^th$/i.test(td.tagName || ""),
        xl: { num: td.getAttribute("x:num"), str: td.getAttribute("x:str"), fmla: td.getAttribute("x:fmla") } };
      if (opt.css === "clip") cell.st = sts.get(td) || styleClip(rules, td);
      else if (opt.css === "sheet") cell.css = cssSheet(rules, td);
      if (tf) cell.text = tf(td);
      for (let i = 0; i < p.rs; i++) for (let j = 0; j < p.occ; j++) grid[p.r + i][p.c + j] = i || j ? { of: cell } : cell;
      return cell;
    });
    return { doc, tb, trs, rows: P.rows, cols: P.cols, cells, grid, colEls: [...tb.querySelectorAll("col")], rules, styleOf: (el) => (opt.css === "clip" ? styleClip(rules, el) : {}),
      src: html ? srcOf(html) : "web", excel: html ? isExcel(html) : false };
  }

  root.NexaHtmlGrid = { htmlGrid, place, spanAttrs, cssColor, autoText, textColorOf, tagRule, cssDecl, cssPx, bdOfCss, appOf, isExcel, srcOf, flatText, blockText, TEXT };
  if (typeof module !== "undefined" && module.exports) module.exports = root.NexaHtmlGrid;
})(typeof window !== "undefined" ? window : globalThis);
