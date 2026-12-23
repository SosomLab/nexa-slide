/* 요소 모델 → HTML(절대 위치) 순수 렌더러 - 썸네일·캔버스·검증 페이지 공용.
   export_pptx.py 와 같은 규칙으로 그린다. 한쪽을 고치면 다른 쪽(common.py·export_pptx.py)도 고친다.
     - 좌표·크기 px(1280×720), 글자 size px (PPT pt = px × 0.75)
     - 줄마다 한 단락, 줄 높이 = size × lineHeight (PPT "정확히" 줄 간격)
     - 인라인: **굵게**, ==강조==, [[토큰|색 글자]], {page}
     - plan: [[글자]] = warn 강조, [[ok:글자]] = ok 강조 (배경·글자색·굵게만 - 폭 불변) */
(function (root) {
  "use strict";
  let T = null; // tokens.json

  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

  function setTokens(t) { T = t; }
  function color(v, dflt) {
    if (!v) return dflt || null;
    let x = v;
    for (let i = 0; i < 5; i++) {
      if (typeof x === "string" && x[0] === "#") return x.length === 7 ? x.toUpperCase() : (dflt || "#000000");
      if (T && T.colors && x in T.colors) x = T.colors[x]; else return dflt || "#000000";
    }
    return dflt || "#000000";
  }
  /** 토큰명 또는 #RRGGBB·#RRGGBBAA → ["#RRGGBB", 불투명도 0~1] (common.color_alpha 와 같은 규칙) */
  function colorAlpha(v, dflt) {
    if (!v) return null;
    let x = v;
    for (let i = 0; i < 5; i++) {
      if (typeof x !== "string") return [dflt || "#000000", 1];
      if (x[0] === "#") {
        if (x.length === 7) return [x.toUpperCase(), 1];
        if (x.length === 9 && /^[0-9A-Fa-f]{2}$/.test(x.slice(7, 9))) return [x.slice(0, 7).toUpperCase(), Math.round(parseInt(x.slice(7, 9), 16) / 255 * 1000) / 1000];
        return [dflt || "#000000", 1];
      }
      if (T && T.colors && x in T.colors) x = T.colors[x]; else return [dflt || "#000000", 1];
    }
    return [dflt || "#000000", 1];
  }
  const clamp01 = (v, d) => { const n = parseFloat(v); return isNaN(n) ? d : Math.max(0, Math.min(1, n)); };
  const r3 = (n) => Math.round(n * 1000) / 1000;
  /** 도형 채우기(fill) 값 정규화 - common.fill_spec 와 같은 규칙. 없으면 null.
   *  토큰·"#RRGGBB"·"#RRGGBBAA"·{color, alpha} → {kind:"solid", color, alpha}
   *  {gradient:{angle, stops:[[위치, 색, (불투명도)]…] | [색…]}, alpha} → {kind:"gradient", angle(0 = 왼→오, 90 = 위→아래, 시계 방향), stops:[[위치, "#RRGGBB", 불투명도]…]} */
  function fillSpec(v) {
    if (!v) return null;
    if (typeof v === "string") { const ca = colorAlpha(v); return ca ? { kind: "solid", color: ca[0], alpha: ca[1] } : null; }
    if (typeof v !== "object") return null;
    const baseA = clamp01(v.alpha === undefined ? 1 : v.alpha, 1);
    const g = v.gradient;
    if (!g || typeof g !== "object") { const ca = colorAlpha(v.color); return ca ? { kind: "solid", color: ca[0], alpha: r3(ca[1] * baseA) } : null; }
    const raw = Array.isArray(g.stops) ? g.stops : [], n = raw.length, stops = [];
    raw.forEach((st, i) => {
      let pos, col, a;
      if (typeof st === "string") { pos = n > 1 ? i / (n - 1) : 0; col = st; a = 1; }  // 색만 → 고른 간격
      else if (Array.isArray(st) && st.length >= 2) { pos = st[0]; col = st[1]; a = st.length > 2 ? st[2] : 1; }
      else return;
      const ca = colorAlpha(col);
      if (ca) stops.push([Math.round(clamp01(pos, 0) * 10000) / 10000, ca[0], r3(ca[1] * clamp01(a, 1) * baseA)]);
    });
    stops.sort((p, q) => p[0] - q[0]);
    if (!stops.length) return null;
    if (stops.length === 1) return { kind: "solid", color: stops[0][1], alpha: stops[0][2] };
    const ang = parseFloat(g.angle);
    return { kind: "gradient", angle: Math.round((((isNaN(ang) ? 0 : ang) % 360) + 360) % 360 * 100) / 100, stops };
  }
  const rgba = (hex, a) => a >= 1 ? hex : `rgba(${parseInt(hex.slice(1, 3), 16)},${parseInt(hex.slice(3, 5), 16)},${parseInt(hex.slice(5, 7), 16)},${a})`;
  /** 선·테두리 색(stroke · 선 color · 표 테두리 · 액자) - 토큰·#RRGGBB·#RRGGBBAA → CSS 색(불투명하면 #RRGGBB, 아니면 rgba()). PPTX 는 a:ln 의 a:alpha(export_pptx.stroke_rgb, common.color_alpha 와 같은 규칙) */
  const strokeCss = (v, dflt) => { const ca = colorAlpha(v, dflt); return ca ? rgba(ca[0], ca[1]) : dflt || null; };
  /** fill → CSS background 값. 그라데이션 각도: PPT 0 = 왼→오 = CSS 90deg */
  function fillCss(v) {
    const f = fillSpec(v);
    if (!f) return "transparent";
    if (f.kind === "solid") return rgba(f.color, f.alpha);
    return `linear-gradient(${f.angle + 90}deg, ${f.stops.map(([p, c, a]) => `${rgba(c, a)} ${+(p * 100).toFixed(2)}%`).join(", ")})`;
  }
  function radius(v, w, h) {
    if (v === undefined || v === null || v === 0 || v === "0" || v === "") return 0;
    let r = typeof v === "string" ? (T && T.radius && v in T.radius ? T.radius[v] : parseFloat(v)) : v;
    r = Number(r) || 0;
    return Math.max(0, Math.min(r, Math.min(w, h) / 2));
  }
  // style="…" 속성 안에 들어가므로 큰따옴표를 작은따옴표로 바꾼다
  /** 글꼴 역할 이름 정규화(common.font_role 와 같은 규칙): mono·code → mono, heading → heading, 그 밖(없음·body·모르는 값) → body */
  const fontRole = (k) => (k === "mono" || k === "code") ? "mono" : k === "heading" ? "heading" : "body";
  const shift = (k, s, lh) => {
    // PowerPoint 줄 배치 보정 - 서버가 글꼴 파일 메트릭으로 역할마다 계산해 tokens.fonts.pptTextShift(세트는 fontPresets[*].pptTextShift)에 넣는다(common.ppt_text_shift)
    k = fontRole(k);
    const fs = FO || (T && T.fonts), ps = fs && fs.pptTextShift;
    const c = ps && (ps[k] || ps[k === "mono" ? "mono" : "body"]);
    return c ? +(s * (c[0] * lh + c[1])).toFixed(2) : 0;
  };
  // 슬라이드·덱 글꼴 세트(fontPreset) - common.preset_fonts 와 같은 규칙. FO = 지금 그리는 장의 글꼴(없으면 작업 공간 글꼴)
  let FO = null, DECK_FP = null;
  function presetFonts(name) {
    const p = name && T && T.fontPresets && T.fontPresets[name]; if (!p) return null;
    const f = JSON.parse(JSON.stringify(p));
    for (const k of ["body", "mono"]) if (!f[k]) f[k] = T.fonts[k];
    for (const [k, v] of Object.entries(T.fontOverrides || {})) f[k] = { ...(f[k] || {}), ...v };
    if (!f.heading) f.heading = f.body;
    return f;
  }
  function setDeckFonts(name) { DECK_FP = name || null; }
  /** 글꼴 역할 → 설치된 글꼴 이름 { latin, ea }(PPTX 에 쓰는 이름 - 없으면 css 목록의 첫 이름 · serif 같은 일반 이름이면 ""). 다른 프로그램에 복사할 때 쓴다 */
  function fontNames(k) {
    const fs = FO || (T && T.fonts), f = (fs && (fs[fontRole(k)] || fs.body)) || {};
    const first = String(f.css || "").split(",")[0].trim().replace(/^['"]|['"]$/g, ""), css1 = /^(sans-serif|serif|monospace|system-ui|cursive|fantasy)?$/i.test(first) ? "" : first;
    const latin = String(f.latin || css1 || ""), ea = String(f.ea || latin);
    return { latin, ea };
  }
  const font = (k) => { const fs = FO || (T && T.fonts), r = fontRole(k); return (fs && (fs[r] || fs.body) ? (fs[r] || fs.body).css : "'Malgun Gothic', sans-serif").replace(/"/g, "'"); };
  /** 글꼴 이름(face) 정리(common.font_face 와 같은 규칙) - 문자열 · 앞뒤 빈칸(공백 · NBSP · 전각 공백)을 뗀 뒤 1~64자 · 따옴표 · 역슬래시 · ;{}<> · 제어 문자가 없을 때만 그 이름, 아니면 "" */
  const fontFace = (v) => {
    if (typeof v !== "string" || /['"\\;{}<>\u0000-\u001f\u007f]/.test(v)) return "";
    const s = v.replace(/^[ \u00a0\u3000]+|[ \u00a0\u3000]+$/g, ""), n = [...s].length;
    return n >= 1 && n <= 64 ? s : "";
  };
  /** 글꼴 css - 이름(face)이 있으면 '이름', 지금 세트의 본문 스택 / 없으면 역할(k)의 스택 */
  const fontOf = (face, k) => { const f = fontFace(face); return f ? `'${f}', ${font("body")}` : font(k); };
  /** 줄 위치 보정용 역할 - 이름 글꼴은 pptTextShift 값이 없어 본문 값을 쓴다 */
  const shiftRole = (face, k) => (fontFace(face) ? "body" : k);

  // ---------- 인라인 강조 ----------
  const MARK = /\*\*(.+?)\*\*|==(.+?)==|\[\[([#A-Za-z0-9_-]+(?:,bg:[#A-Za-z0-9_-]+)?(?:,sz:\d{1,3}(?:\.\d{1,2})?)?)\|(.+?)\]\]|__(.+?)__|(?<![A-Za-z0-9_*])\*([^*\s](?:[^*]*?[^*\s])?)\*(?![A-Za-z0-9_*])|~~(.+?)~~|\^\{(.+?)\}|_\{(.+?)\}|\[\[(?:link|url):(\S+?)\|(.+?)\]\]|\[\[bg:([#A-Za-z0-9_-]+(?:,sz:\d{1,3}(?:\.\d{1,2})?)?)\|(.+?)\]\]|\[\[sz:(\d{1,3}(?:\.\d{1,2})?)\|(.+?)\]\]/g;
  // [[sz:24|글]] = 글자 단위 크기(px - 덱 단위 · PPTX run sz = px × 0.75) - 색 · 형광과 한 꼴로도: [[색,sz:24|글]] · [[색,bg:색,sz:24|글]] · [[bg:색,sz:24|글]] (common._MARK 와 같다)
  const splitSz = (s) => { const k = s.indexOf(",sz:"); return k < 0 ? [s, null] : [s.slice(0, k), parseFloat(s.slice(k + 4))]; };
  // [[색,bg:색|글]] = 글자색과 형광을 같이([[…]] 꼴은 서로 겹쳐 적을 수 없어 한 꼴로 적는다)
  // 낱말 글자는 [A-Za-z0-9_] 로 적는다(\w 아님 - PG-183): JS 의 \w 는 ASCII · Python 의 \w 는 유니코드라 `*강조*는` · `가*x*나` 가 화면과 PPTX 에서 갈렸다.
  //   기준은 화면(한글 조사가 붙은 `*강조*는` 도 기울임) - common._MARK 도 같은 글자로 적는다(re.ASCII 는 \s 까지 바꿔 막음 글자 U+200A 가 깨져 쓰지 않는다)
  // **굵게** ==강조== [[색|글]] __밑줄__ *기울임* ~~취소선~~ ^{위첨자} _{아래첨자} [[link:url|글]](글자 링크, #3 = 슬라이드) [[bg:색|글]](형광펜 배경) - common._MARK 와 같다
  function runs(text, page, base) {
    // 강조는 겹쳐 쓸 수 있다 - 안쪽 글을 다시 풀어 바깥 스타일과 합친다(예: [[s1|**굵은 색 글자**]], **[[s1|색]]**). common.runs 와 같은 규칙
    let s = String(text == null ? "" : text);
    if (page != null) s = s.split("{page}").join(String(page));
    const b = base || {}, out = [], re = new RegExp(MARK.source, "g");  // 재귀마다 새 정규식(lastIndex 공유 안 함)
    let pos = 0, m;
    const push = (t, st) => { for (const r of runs(t, null, { ...b, ...st })) out.push(r); };
    while ((m = re.exec(s))) {
      if (m.index > pos) out.push([s.slice(pos, m.index), { ...b }]);
      if (m[1] !== undefined) push(m[1], { bold: true });
      else if (m[2] !== undefined) push(m[2], { bold: true, color: "primary" });
      else if (m[5] !== undefined) push(m[5], { underline: true });
      else if (m[6] !== undefined) push(m[6], { italic: true });
      else if (m[7] !== undefined) push(m[7], { strike: true });
      else if (m[8] !== undefined) push(m[8], { sup: true });
      else if (m[9] !== undefined) push(m[9], { sub: true });
      else if (m[11] !== undefined) push(m[11], { link: m[10] });
      else if (m[13] !== undefined) { const [g, z] = splitSz(m[12]); push(m[13], z ? { bg: g, size: z } : { bg: g }); }
      else if (m[15] !== undefined) push(m[15], { size: parseFloat(m[14]) });  // [[sz:24|글]] 글자 단위 크기(px)
      else { const [cg, z] = splitSz(m[3]), cb = cg.split(",bg:"), st = cb[1] ? { color: cb[0], bg: cb[1] } : { color: cb[0] }; push(m[4], z ? { ...st, size: z } : st); }
      pos = re.lastIndex;
    }
    if (pos < s.length) out.push([s.slice(pos), { ...b }]);
    return out.length ? out : [["", { ...b }]];
  }
  const plain = (s) => runs(s).map((r) => r[0]).join("");
  // ---------- 표기 막기(PG-183 - 막음 규칙은 여기 하나 · common.mark_esc · mark_unesc(markup_esc.py)와 같다) ----------
  //   studio.js rawText · nexa-clip.js markEsc · zwOff 는 이것을 부른다(Render 가 없는 화면 · 단위 검사에서만 제 사본). runs 는 막음 글자를 지우지 않는다(PPTX a:t 그대로 - PG-174)
  /** 글 → 표기로 읽히지 않는 글. 별(*) 뒤에는 아주 좁은 공백(U+200A) - 기울임 표기는 '별 바로 뒤가 공백이 아닐 때'만 읽히고, 폭 없는 공백(U+200B)은
   *  공백으로 치지 않아 `*\u200b*` 가 기울임으로 읽힌다. 나머지 겹친 표기 글자(== __ ~~ [[ ]] ^{ _{)와 {page} 는 사이에 폭 없는 공백 */
  const markEsc = (t) => String(t == null ? "" : t).replace(/\*/g, "*\u200a").replace(/(=(?==)|_(?=[_{])|~(?=~)|\[(?=\[)|\](?=\])|\^(?=\{))/g, "$1\u200b").replace(/\{page\}/g, "{\u200bpage}");
  /** 막음 글자 빼기 - 별 뒤 U+200A 를 떼고 남은 U+200A · U+200B(기울임 앞뒤 · 조각 경계 · 겹친 표기 사이)를 모두 지운다. 편집 상자 · 복사 글에 보이지 않게 */
  const markUnesc = (t) => String(t == null ? "" : t).replace(/\*\u200a/g, "*").replace(/[\u200a\u200b]/g, "");
  // 서식 → 표기 글을 만드는 공용 규칙(PG-183) - NexaText.toMarkup(슬라이드 글 편집)과 NexaClip.markRun(서식 있는 붙여넣기)이 같이 쓴다. 넣는 막음 글자는 모두 U+200B(markUnesc 가 뺀다)
  const MARK_DELIM = /[*_~=[\]^{}]/, MARK_ZW = "\u200b";
  /** 조각들 잇기 - 앞 조각 끝과 뒷 조각 앞이 둘 다 표기 글자(* _ ~ = [ ] ^ { })면 사이에 폭 없는 빈칸(앞뒤 표기가 붙어 잘못 읽히지 않게) */
  const markJoin = (list) => list.reduce((a, s) => (a && s && MARK_DELIM.test(a.slice(-1)) && MARK_DELIM.test(s[0]) ? a + MARK_ZW + s : a + s), "");
  /** 감싸기 a + 안 글 + z - 안 글이 닫는 표기의 첫 글자로 끝나면(`__a_` + `__` · `==a=` + `==` · `[[c|a]` + `]]`) 사이에 폭 없는 빈칸(게으른 짝 맞춤이 먼저 닫지 않게) */
  const markWrap = (a, inner, z) => a + inner + (inner && z && inner.slice(-1) === z[0] ? MARK_ZW : "") + z;
  /** 기울임 *…* - 막은 글 s 의 앞뒤 빈칸은 밖으로 · 표기 양쪽에 폭 없는 빈칸(앞뒤 글자가 낱말 글자 · 별이어도 읽히게).
   *  안 글이 비었거나 별(*)이 있으면 적을 수 없다 → null(기울임 표기의 안 글은 [^*] - 막힌 별 `*\u200a` 도 안 된다. 부르는 쪽이 별을 밖으로 빼서 나눈다) */
  const markItalic = (s) => { const m = /^(\s*)([\s\S]*?)(\s*)$/.exec(String(s)); return m[2] && !m[2].includes("*") ? m[1] + MARK_ZW + "*" + m[2] + "*" + MARK_ZW + m[3] : null; };

  // ---------- 코드 하이라이트 (concept.html hlSQL() 이식 - common.py hl_sql 과 같은 결과) ----------
  // 역할: k 예약어·타입·함수(굵게) · tb 테이블·CTE · al 테이블 별칭(기울임) · ca 결과 컬럼 별칭(기울임)
  //       st 문자열 · nu 숫자 · co 주석 · bi 바인드 · null 일반
  const SQL_KW = new Set(("select from where and or not in exists join left right full outer inner cross on as group by order having union all with recursive " +
    "case when then else end between like is null distinct insert into values update set delete merge using matched connect prior start table desc asc over " +
    "partition fetch first rows only create index primary key foreign references constraint default level nocycle siblings search depth breadth cycle to").split(" "));
  const SQL_TYPE = new Set("varchar varchar2 number date text char integer int timestamp clob blob boolean".split(" "));
  const WS = /^\s+$/;
  function hlSQL(src) {
    const re = /(--[^\n]*|\/\*[\s\S]*?\*\/)|('(?:[^']|'')*')|(:[A-Za-z_]\w*)|(\b\d+(?:\.\d+)?\b)|("[^"]+"|[A-Za-z_][\w$#]*)|(\s+|[^\s])/g;
    const toks = []; let m;
    while ((m = re.exec(src))) toks.push(m[1] ? ["co", m[0]] : m[2] ? ["st", m[0]] : m[3] ? ["bi", m[0]] : m[4] ? ["nu", m[0]] : m[5] ? ["id", m[0]] : ["p", m[0]]);
    const tables = new Set(), aliases = new Set();
    const next = (i) => { for (let j = i + 1; j < toks.length; j++) if (!WS.test(toks[j][1])) return toks[j]; return null; };
    const pass = () => {
      let prev = "", expect = false;
      return toks.map(([t, v], i) => {
        if (t !== "id") {
          if (!(t === "p" && (WS.test(v) || v === "."))) expect = false;
          if (t === "p" && v === ",") prev = prev === "_t" ? "from" : prev;
          return [v, t === "p" ? null : t];
        }
        const low = v.toLowerCase(), nx = next(i);
        if (SQL_TYPE.has(low)) { prev = low; return [v, "k"]; }
        if (SQL_KW.has(low)) { if (low !== "recursive") prev = low; expect = false; return [v, "k"]; }
        if (nx && nx[1] === "(" && !["with", "_t"].includes(prev)) { prev = ""; return [v, "k"]; }
        if (nx && nx[1] === ".") return [v, aliases.has(low) ? "al" : "tb"];
        if (["from", "join", "into", "update", "with", "table", "using", "merge"].includes(prev)) { tables.add(low); prev = "_t"; expect = true; return [v, "tb"]; }
        if (expect && prev === "_t") { aliases.add(low); expect = false; prev = ""; return [v, "al"]; }
        if (prev === "as") { prev = ""; return [v, tables.has(low) ? "tb" : "ca"]; }
        if (tables.has(low)) return [v, "tb"];
        if (aliases.has(low)) return [v, "al"];
        prev = ""; return [v, null];
      });
    };
    pass();         // 1차: 테이블·별칭 수집
    return pass();  // 2차: 색 입히기
  }
  const PY_KW = new Set("def return import from as for in if elif else while with try except finally class lambda and or not is None True False yield pass break continue raise async await".split(" "));
  function hlPython(src) {
    const re = /(#[^\n]*)|('[^'\n]*'|"[^"\n]*")|(\b\d+(?:\.\d+)?\b)|([A-Za-z_]\w*)|(\s+|[^\s])/g;
    const out = []; let m;
    while ((m = re.exec(src))) out.push([m[0], m[1] ? "co" : m[2] ? "st" : m[3] ? "nu" : m[4] ? (PY_KW.has(m[0]) ? "k" : null) : null]);
    return out;
  }
  // ---------- 여러 언어 하이라이트 - 언어 정의는 code_langs.json(common.py 와 같은 파일·같은 알고리즘). setLangs 로 받는다 ----------
  let LANGS = null, LANG_SETS = {};
  function setLangs(d) { LANGS = d || null; LANG_SETS = {}; }
  /** el.lang → 정의 이름(별칭 포함, 대소문자 무시). 없으면 sql(예전 기본), 모르면 plain */
  function langOf(el) {
    const l = String(el.lang || "sql").toLowerCase();
    if (!LANGS) return l === "python" || l === "sql" ? l : "plain";
    if (LANGS[l] && l[0] !== "_") return l;
    for (const k of Object.keys(LANGS)) if (k[0] !== "_" && (LANGS[k].alias || []).includes(l)) return k;
    return "plain";
  }
  const isA = (c) => (c >= "A" && c <= "Z") || (c >= "a" && c <= "z") || c === "_";
  const isD = (c) => c >= "0" && c <= "9";
  function hlGeneric(src, name) {
    const sp = LANGS[name], n = src.length, out = [];
    if (!LANG_SETS[name]) { const low = (w) => (sp.ci ? w.toLowerCase() : w); LANG_SETS[name] = ["kw", "types", "lits", "fn"].map((k) => new Set((sp[k] || []).map(low))); }
    const [KW, TY, LI, FN] = LANG_SETS[name], idx = sp.idx || "";
    const id0 = (c) => isA(c) || (c !== "" && idx.includes(c)), id1 = (c) => isA(c) || isD(c) || (c !== "" && idx.includes(c));
    const push = (v, r) => { const L = out[out.length - 1]; if (L && L[1] === null && r === null) L[0] += v; else out.push([v, r]); };
    const eol = (i) => { const e = src.indexOf("\n", i); return e < 0 ? n : e; };
    const skipSp = (j) => { while (j < n && (src[j] === " " || src[j] === "\t")) j++; return j; };
    let i = 0;
    while (i < n) {
      const c = src[i], prev = i ? src[i - 1] : "\n", nx = i + 1 < n ? src[i + 1] : "";
      let k = i - 1; while (k >= 0 && (src[k] === " " || src[k] === "\t")) k--;
      const atLine = k < 0 || src[k] === "\n";
      let j = -1, role = null;
      if (sp.diff && (i === 0 || prev === "\n")) { j = eol(i); role = c === "+" ? "st" : c === "-" ? "bi" : c === "@" ? "co" : null; }
      if (j < 0 && sp.md && atLine && c === "#") { j = eol(i); role = "k"; }
      if (j < 0) for (const [a, b] of sp.block || []) if (src.startsWith(a, i)) { const e = src.indexOf(b, i + a.length); j = e < 0 ? n : e + b.length; role = "co"; break; }
      if (j < 0 && sp.vars && c === "$" && nx) {
        if (nx === "{" || nx === "(") { const e = src.indexOf(nx === "{" ? "}" : ")", i); j = e < 0 ? n : e + 1; }
        else if (id0(nx) || isD(nx)) { j = i + 2; while (j < n && id1(src[j])) j++; }
        else if ("@#?*!$-".includes(nx)) j = i + 2;
        if (j >= 0) role = "bi";
      }
      if (j < 0) for (const a of sp.line || []) if (src.startsWith(a, i) && !(sp.hashWs && a === "#" && !/\s/.test(prev))) { j = eol(i); role = "co"; break; }
      if (j < 0 && sp.pre && c === "#" && atLine) { j = eol(i); role = "bi"; }
      if (j < 0) for (const [a, b, raw] of sp.str || []) {
        if (!src.startsWith(a, i)) continue;
        let m = i + a.length;
        while (m < n) {
          if (!raw && sp.esc && src[m] === "\\") { m += 2; continue; }
          if (src.startsWith(b, m)) { if (raw && b.length === 1 && src[m + 1] === b) { m += 2; continue; } m += b.length; break; }
          if (b.length === 1 && !sp.ml && !raw && src[m] === "\n") break;
          m++;
        }
        j = Math.min(m, n); role = "st";
        if (sp.keys && src[skipSp(j)] === sp.keys) role = "tb";
        break;
      }
      if (j < 0 && sp.tags && c === "<" && (isA(nx) || nx === "/" || nx === "!" || nx === "?")) { j = i + 1; while (j < n && (id1(src[j]) || "/!?:-.".includes(src[j]))) j++; role = "tb"; }
      if (j < 0 && sp.deco && c === "@" && isA(nx)) { j = i + 1; while (j < n && (id1(src[j]) || src[j] === ".")) j++; role = "bi"; }
      if (j < 0 && (isD(c) || (c === "." && isD(nx))) && !(i > 0 && id1(prev))) { j = i + 1; while (j < n && (isA(src[j]) || isD(src[j]) || src[j] === ".")) j++; role = "nu"; }
      if (j < 0 && (id0(c) || ((KW.size || LI.size) && "@!$~".includes(c) && id0(nx)))) {
        j = i + 1; while (j < n && id1(src[j])) j++;
        const w = src.slice(i, j), lw = sp.ci ? w.toLowerCase() : w;
        role = KW.has(lw) ? "k" : TY.has(lw) ? "tb" : LI.has(lw) ? "nu" : FN.has(lw) ? "ca" : null;
        if (role === null && sp.keys) { const t = skipSp(j); if (src[t] === sp.keys && src[t + 1] !== sp.keys) role = "tb"; }
        if (role === null && sp.attrs && src[skipSp(j)] === "=") role = "ca";
        if (role === null && sp.calls !== false && src[skipSp(j)] === "(") role = "ca";
        if (role === null && !id0(c)) { j = i + 1; }  // 기호로 시작했는데 예약어가 아니면 기호 한 글자만
      }
      if (j < 0) { j = i + 1; role = null; }
      push(src.slice(i, j), role); i = j;
    }
    return out;
  }
  function highlight(src, el) {
    const name = langOf(el);
    if (name === "sql") return hlSQL(src);
    if (!LANGS) return name === "python" ? hlPython(src) : [[src, null]];
    return name === "plain" ? [[src, null]] : hlGeneric(src, name);
  }
  /** code 요소 → 표시 줄 [{n, focus, gap, runs:[[글자, 역할]]}] - start·focus·show(구간 발췌, 사이는 ⋮) */
  function codeLines(el) {
    const src = String(el.text == null ? "" : el.text);
    const toks = highlight(src, el);
    const lines = [[]];
    for (const [v, role] of toks) {
      v.split("\n").forEach((p, i) => { if (i) lines.push([]); if (p) lines[lines.length - 1].push([p, role]); });
    }
    const start = parseInt(el.start || 1, 10) || 1, focus = new Set((el.focus || []).map(Number)), show = el.show && el.show.length ? el.show : null;
    const out = []; let gap = false;
    lines.forEach((ln, i) => {
      const n = start + i;
      if (show && !show.some(([a, b]) => n >= a && n <= b)) {
        if (!gap) { out.push({ n: "⋮", focus: false, gap: true, runs: [] }); gap = true; }
        return;
      }
      gap = false;
      out.push({ n: String(n), focus: focus.has(n), gap: false, runs: ln });
    });
    return out;
  }
  const CODE_GUTTER_W = 48, CODE_PAD_Y = 12;
  function codeStyle(role) {
    const cs = (T && T.codeStyle) || {};
    return cs[role || "ink"] || cs.ink || ["code-ink", false, false];
  }

  // ---------- plan 강조 ----------
  const HL_ROLE = { warn: ["primary-container", "primary"], ok: ["lab-container", "lab"] };
  function planRuns(line) {
    const rx = /\[\[(?:(warn|ok):)?(.+?)\]\]/g; const out = []; let pos = 0, m;
    while ((m = rx.exec(line))) {
      if (m.index > pos) out.push([line.slice(pos, m.index), null]);
      out.push([m[2], m[1] || "warn"]);
      pos = rx.lastIndex;
    }
    if (pos < line.length) out.push([line.slice(pos), null]);
    return out;
  }

  // ---------- 표 격자 (common.py table_grid 와 같은 규칙) ----------
  const NUM = /^[\s*+\-]?[\d,.\s%:]*\d[\d,.\s%KMG]*$/;
  /** 행 높이(px) - rowH(행별 비율, colW 처럼)를 h 에 맞춰 나눈다. 없으면 고르게, 모자란 행은 준 값의 평균, 0 이하·숫자 아님이 있으면 무시. */
  function rowHeights(el, n) {
    const N = Math.max(1, n);
    let r = Array.isArray(el.rowH) ? el.rowH.map(Number) : [];
    if (!r.length || r.some((v) => !(v > 0))) return Array.from({ length: n }, () => el.h / N);
    const avg = r.reduce((a, b) => a + b, 0) / r.length;
    r = r.slice(0, n); while (r.length < n) r.push(avg);
    const tot = r.reduce((a, b) => a + b, 0);
    return r.map((v) => (el.h * v) / tot);
  }
  /** 셀 좌표 - null·'*'·'' = 그 줄 전체, 그 밖은 정수. 못 읽으면 false (common._tidx 와 같다) */
  const tidx = (v) => (v == null || v === "*" || v === "" ? null : isNaN(parseInt(v, 10)) ? false : parseInt(v, 10));
  /** 칸 선 종류(PG-134 ④) - "dash"(긴 점선) · "dot"(점선)만 살리고 그 밖(없음 · "solid" · 모르는 값)은 "" = 실선 (common._line_dash 와 같다) */
  const lineDash = (v) => (v === "dash" || v === "dot" ? v : "");
  /** 칸 선 하나 [색, 두께, 종류?] → CSS border 값의 종류 낱말(solid · dashed · dotted) */
  const cssDash = (v) => ({ dash: "dashed", dot: "dotted" })[lineDash(v && v[2])] || "solid";
  /** 셀별 채움·테두리(0.22.12) - common.table_cell_styles 와 같은 규칙. cellFill [[행,열,색]] · gridLines(격자) · borders [[행,열,변,색?,두께?,종류?]] → cells[r][c].fill / .bd = {T|B|L|R: [색, 두께, 종류?]} (종류 dash·dot 일 때만 셋째 자리 - 없으면 실선 · 옛 덱은 두 자리 그대로) */
  function tableCellStyles(el, cells, nc) {
    const nr = cells.length;
    for (const f of el.cellFill || []) {
      if (!Array.isArray(f) || f.length < 3) continue;
      const r = tidx(f[0]), c = tidx(f[1]), col = f[2];
      if (r === false || c === false || !col) continue;
      for (let i = 0; i < nr; i++) { if (r != null && i !== r) continue; for (let j = 0; j < nc; j++) if (c == null || j === c) cells[i][j].fill = col; }
    }
    if (el.banding) { let k = 0; for (let i = 0; i < nr; i++) { if (cells[i] && cells[i][0] && cells[i][0].head) continue; if (k % 2 === 1) for (let j = 0; j < nc; j++) if (!cells[i][j].fill) cells[i][j].fill = el.bandFill || "surface-container"; k++; } }
    const rule = el.rule || "surface-container-high", bds = new Map(), gridOnly = new Set();  // gridOnly = 격자(gridLines)가 그은 변 "행,열,변" - 맞닿은 변 해소에서 표 기본 선으로 본다(resolveEdges)
    if (el.gridLines) for (let i = 0; i < nr; i++) for (let j = 0; j < nc; j++) { const d = { B: [rule, 1], R: [rule, 1] }; if (i === 0) d.T = [rule, 1]; if (j === 0) d.L = [rule, 1]; const own = (cells[i][j] && cells[i][j].bd) || {}; for (const sd of Object.keys(d)) { if (own[sd]) delete d[sd]; else gridOnly.add(`${i},${j},${sd}`); } bds.set(`${i},${j}`, d); }  // 칸 자신의 bd(표 객체) 가 있는 변은 격자가 덮지 않는다(명시 값 > 격자 기본 선)
    for (const b of el.borders || []) {
      if (!Array.isArray(b) || b.length < 3) continue;
      const r = tidx(b[0]), c = tidx(b[1]), sides = String(b[2] || "").toUpperCase(), col = b.length > 3 && b[3] ? b[3] : rule, w = b.length > 4 && b[4] != null && b[4] !== "" && !isNaN(+b[4]) ? +b[4] : 1, ds = lineDash(b[5]);
      if (r === false || c === false || !sides) continue;
      for (let i = 0; i < nr; i++) { if (r != null && i !== r) continue; for (let j = 0; j < nc; j++) { if (c != null && j !== c) continue; const k = `${i},${j}`; const d = bds.get(k) || {}; for (const sd of sides) if ("TBLR".includes(sd)) { d[sd] = ds ? [col, w, ds] : [col, w]; gridOnly.delete(`${k},${sd}`); } bds.set(k, d); } }
    }
    for (const [k, d] of bds) { if (Object.keys(d).length) { const [i, j] = k.split(",").map(Number); cells[i][j].bd = { ...(cells[i][j].bd || {}), ...d }; } }
    return gridOnly;
  }
  /** 맞닿은 변 해소(edge resolution) - common.resolve_edges 와 같은 규칙. g = tableGrid 결과, mg = tableMerges 결과 → E[행][열] = {T, B, L, R} (값 [색, 두께, 종류?] | null, 덮인 칸 포함 모든 바닥 칸).
      칸 한 변의 값 = 칸 bd(격자가 그은 변은 표 기본 선) · 없으면 기본(본문 행 아래 rule) · 합친 칸 바깥 변은 원점 칸의 값(안쪽 변은 제 값 그대로).
      맞닿은 변(위 칸 B ↔ 아래 칸 T · 왼쪽 칸 R ↔ 오른쪽 칸 L, 같은 합친 칸 안은 제외)마다 이긴 값 하나: ① 명시한 선(borders · 칸 bd)이 기본 선·없음을 이긴다 ② 둘 다 명시면 굵은 쪽 ③ 같으면 위·왼쪽 칸 -
      이긴 값을 두 칸 모두에 쓴다(PPTX 가 그대로 씀 · PowerPoint 는 둘이 다르면 위·왼쪽 것을 그린다). ④ 둘 다 기본·없음이면 두 칸 제 값 그대로(옛 결과와 같다). */
  function resolveEdges(g, mg) {
    const cells = g.cells, nr = cells.length, nc = g.colW.length, go = g.gridOnly || new Set(), area = [];
    for (let i = 0; i < nr; i++) { area.push([]); for (let j = 0; j < nc; j++) area[i].push([i, j, 1, 1]); }
    for (const [k, sp] of (mg && mg.span) || new Map()) { const [r, c] = k.split(",").map(Number); for (let i = r; i < r + sp[0]; i++) for (let j = c; j < c + sp[1]; j++) area[i][j] = [r, c, sp[0], sp[1]]; }
    const own = (i, j, s) => { const v = (cells[i][j].bd || {})[s]; return v ? [v, !go.has(`${i},${j},${s}`)] : [s === "B" && !cells[i][j].head ? [g.rule, 1] : null, false]; };
    const E = [], X = [];
    for (let i = 0; i < nr; i++) {
      E.push([]); X.push([]);
      for (let j = 0; j < nc; j++) {
        const [r, c, rs, cs] = area[i][j], e = {}, x = {};
        const edge = { T: i === r, B: i === r + rs - 1, L: j === c, R: j === c + cs - 1 };
        for (const s of "TBLR") { const [v, ex] = edge[s] ? own(r, c, s) : own(i, j, s); e[s] = v; x[s] = edge[s] && ex; }
        E[i].push(e); X[i].push(x);
      }
    }
    const wt = (v) => +v[1] || 0;
    const win = (i1, j1, s1, i2, j2, s2) => {
      const a1 = area[i1][j1], a2 = area[i2][j2];
      if (a1[0] === a2[0] && a1[1] === a2[1]) return;  // 같은 합친 칸 안
      const a = E[i1][j1][s1], b = E[i2][j2][s2], ax = X[i1][j1][s1], bx = X[i2][j2][s2];
      if (!ax && !bx) return;
      const w = ax && bx ? (wt(b) > wt(a) ? b : a) : ax ? a : b;
      E[i1][j1][s1] = w; E[i2][j2][s2] = w; X[i1][j1][s1] = X[i2][j2][s2] = true;
    };
    for (let i = 1; i < nr; i++) for (let j = 0; j < nc; j++) win(i - 1, j, "B", i, j, "T");
    for (let i = 0; i < nr; i++) for (let j = 1; j < nc; j++) win(i, j - 1, "R", i, j, "L");
    return E;
  }
  const TABLE_OBJ_CELL_KEYS = ["fill", "color", "bold", "italic", "align", "valign", "font", "face", "size", "pad", "bd"];
  const numOr = (v, d) => { const x = +v; return x > 0 ? x : d; };
  /** 표 객체(table-obj) → tableGrid 와 같은 격자 (common.table_obj_grid 와 같은 규칙 - 셀 > 행 > 열 > style > 기본, 병합은 셀 span) */
  function tableObjGrid(el) {
    const st = el.style || {};
    const rows = (el.rows || []).map((r) => (r && !Array.isArray(r) && typeof r === "object" ? r : { cells: [...(r || [])] }));
    let cols = (el.cols || []).map((c) => (c && typeof c === "object" ? c : { w: c }));
    const nc = Math.max(cols.length, ...rows.map((r) => (r.cells || []).length), 1);
    cols = cols.slice(0, nc); while (cols.length < nc) cols.push({});
    const ratios = cols.map((c) => numOr(c.w == null ? 1 : c.w, 1)), tot = ratios.reduce((a, b) => a + b, 0) || 1;
    const colW = ratios.map((r) => (el.w * r) / tot);
    const rowH = rows.length ? rowHeights({ h: el.h, rowH: rows.map((r) => numOr(r.h == null ? 1 : r.h, 1)) }, rows.length) : [];
    const headFill = st.headFill || "surface-container-high", headColor = st.headColor || "on-surface", baseFont = st.font, baseColor = st.color || "on-surface";
    const cells = [], merge = [];
    rows.forEach((r, i) => {
      const rc = [...(r.cells || [])].slice(0, nc); while (rc.length < nc) rc.push("");
      const hd = "header" in r ? !!r.header : (i === 0 && st.header !== false);
      const row = [];
      for (let j = 0; j < nc; j++) {
        const c = rc[j] && typeof rc[j] === "object" ? rc[j] : { v: rc[j] }, col = cols[j];
        const pick = (k, d) => { for (const src of [c, r, col]) if (src[k] != null) return src[k]; return d; };
        const font = pick("font", null), face = [c, r, col, st, el].map((src) => fontFace(src.face)).find(Boolean);
        const cell = { text: c.v == null ? "" : String(c.v), fill: pick("fill", hd ? headFill : null), color: pick("color", hd ? headColor : baseColor), bold: !!pick("bold", hd),
          align: pick("align", "left"), font: hd && font == null ? "body" : fontRole(font != null ? font : baseFont), head: hd };
        if (face) cell.face = face;
        for (const k of ["italic", "size", "valign", "pad", "bd"]) { const v = pick(k, null); if (v != null) cell[k] = k === "bd" && typeof v === "object" ? { ...v } : v; }
        row.push(cell);
        const sp = c.span;
        if (Array.isArray(sp) && sp.length === 2) { const rs = parseInt(sp[0], 10), cs = parseInt(sp[1], 10); if (!isNaN(rs) && !isNaN(cs) && (rs > 1 || cs > 1)) merge.push([i, j, rs, cs]); }
      }
      cells.push(row);
    });
    const rule = st.rule || el.rule || "surface-container-high";
    const gridOnly = tableCellStyles({ cellFill: el.cellFill, borders: el.borders, gridLines: st.gridLines != null ? st.gridLines : el.gridLines, rule, banding: st.banding != null ? st.banding : el.banding, bandFill: st.bandFill != null ? st.bandFill : el.bandFill }, cells, nc);
    return { x: el.x, y: el.y, tw: el.w, colW, rowH, cells, rule, size: st.size || 16, callouts: [], merge, gridOnly };
  }
  /** 렌더 표 → 표 객체 (common.table_to_obj 와 같다) */
  function tableToObj(el) {
    const rows = el.rows || [], nc = Math.max(1, ...rows.map((r) => r.length));
    const fonts = el.colFont || [], aligns = el.align || [], colw = el.colW || [], rowh = el.rowH || [], header = el.header !== false;
    const cols = []; for (let j = 0; j < nc; j++) { const c = { w: j < colw.length ? numOr(colw[j], 1) : 1 }; if (fonts[j]) c.font = fontRole(fonts[j]); if (aligns[j]) c.align = aligns[j]; cols.push(c); }
    const fills = new Map();
    for (const f of el.cellFill || []) { if (!Array.isArray(f) || f.length < 3) continue; const r = tidx(f[0]), c = tidx(f[1]), col = f[2]; if (r === false || c === false || !col) continue; for (let i = 0; i < rows.length; i++) { if (r != null && i !== r) continue; for (let j = 0; j < nc; j++) if (c == null || j === c) fills.set(`${i},${j}`, col); } }
    const spans = new Map(); for (const m of el.merge || []) if (Array.isArray(m) && m.length >= 4) spans.set(`${+m[0]},${+m[1]}`, [+m[2], +m[3]]);
    const outRows = rows.map((r, i) => {
      const cells = []; for (let j = 0; j < nc; j++) { const v = j < r.length ? String(r[j]) : ""; const o = {}; if (fills.has(`${i},${j}`)) o.fill = fills.get(`${i},${j}`); if (spans.has(`${i},${j}`)) o.span = spans.get(`${i},${j}`); cells.push(Object.keys(o).length ? { v, ...o } : v); }
      const ro = { cells }; if (i === 0 && header) { ro.header = true; if (fonts.some(Boolean)) ro.font = "body"; } if (i < rowh.length) ro.h = numOr(rowh[i], 1); return ro;
    });
    const style = {}; for (const k of ["headFill", "headColor", "rule", "gridLines", "size", "font", "face", "color"]) if (el[k] != null) style[k] = el[k]; if (!header) style.header = false;
    const drop = new Set(["rows", "colW", "rowH", "colFont", "align", "merge", "cellFill", "header", "headFill", "headColor", "rule", "gridLines", "size", "font", "face", "color"]);
    const out = {}; for (const k of Object.keys(el)) if (!drop.has(k)) out[k] = el[k];
    Object.assign(out, { type: "table-obj", cols, rows: outRows, style }); if (el.borders) out.borders = el.borders;
    return out;
  }
  /** 표 객체 → 렌더 표 - 셀·행 단위 글자 서식은 버린다. → {el, dropped[]} (common.obj_to_table 와 같다) */
  function objToTable(el) {
    const g = tableObjGrid(el), nc = g.colW.length, st = el.style || {};
    const rows = (el.rows || []).map((r) => (r && !Array.isArray(r) && typeof r === "object" ? r : { cells: [...(r || [])] }));
    let cols = (el.cols || []).map((c) => (c && typeof c === "object" ? c : { w: c })); cols = cols.slice(0, nc); while (cols.length < nc) cols.push({});
    const out = {}; for (const k of Object.keys(el)) if (!["rows", "cols", "style"].includes(k)) out[k] = el[k];
    out.type = "table";
    const padRow = (r) => { const rc = [...(r.cells || [])].slice(0, nc); while (rc.length < nc) rc.push(""); return rc; };
    out.rows = rows.map((r) => padRow(r).map((c) => (c && typeof c === "object" ? (c.v == null ? "" : String(c.v)) : (c == null ? "" : String(c)))));
    out.colW = cols.map((c) => numOr(c.w == null ? 1 : c.w, 1));
    if (cols.some((c) => c.font)) out.colFont = cols.map((c) => (c.font ? fontRole(c.font) : ""));
    if (cols.some((c) => c.align)) out.align = cols.map((c) => c.align || "");
    if (rows.some((r) => r.h != null)) out.rowH = rows.map((r) => numOr(r.h == null ? 1 : r.h, 1));
    if (rows.length && !("header" in rows[0] ? !!rows[0].header : st.header !== false)) out.header = false;
    for (const k of ["headFill", "headColor", "rule", "gridLines", "size", "font", "face", "color"]) if (st[k] != null) out[k] = st[k];
    const fills = [], merge = [], dropped = new Set();
    if (cols.some((c) => c.face != null)) dropped.add("face");
    rows.forEach((r, i) => {
      for (const k of TABLE_OBJ_CELL_KEYS) if (r[k] != null && k !== "fill" && !(k === "font" && r.header && r.font === "body")) dropped.add(k);
      if (r.fill != null) fills.push([i, null, r.fill]);
      padRow(r).forEach((c, j) => {
        if (!c || typeof c !== "object") return;
        if (c.fill != null) fills.push([i, j, c.fill]);
        if (Array.isArray(c.span) && c.span.length === 2) merge.push([i, j, +c.span[0], +c.span[1]]);
        for (const k of TABLE_OBJ_CELL_KEYS) if (k !== "fill" && k !== "bd" && c[k] != null) dropped.add(k);
        if (c.bd) dropped.add("bd");
      });
    });
    if (fills.length || el.cellFill) out.cellFill = [...(el.cellFill || []), ...fills];
    if (merge.length) out.merge = merge;
    return { el: out, dropped: [...dropped].sort() };
  }
  function tableGrid(el) {
    if (el.type === "table-obj") return tableObjGrid(el);
    const isPlan = el.type === "plan-table";
    let cols, n, tw, cw = 0, body = [];
    if (isPlan) {
      cols = el.columns || []; body = el.rows || []; n = body.length + 1;
      const hasNote = body.some((r) => r.note);
      cw = hasNote ? (el.calloutW || 0) : 0;
      tw = el.w - (cw ? cw + 24 : 0);
    } else {
      const rows = el.rows || []; cols = rows[0] || []; n = rows.length; tw = el.w;
    }
    const nc = Math.max(1, cols.length);
    let ratios = (el.colW && el.colW.length ? el.colW.slice() : []);
    while (ratios.length < nc) ratios.push(1);
    ratios = ratios.slice(0, nc);
    const tot = ratios.reduce((a, b) => a + b, 0) || 1;
    const colW = ratios.map((r) => (tw * r) / tot);
    const rowH = rowHeights(el, n);
    const even = rowH.every((v) => v === rowH[0]);
    const rowTop = (k) => (even ? rowH[0] * k : rowH.slice(0, k).reduce((a, b) => a + b, 0));
    const headFill = el.headFill || "surface-container-high", headColor = el.headColor || "on-surface";
    // 본문 셀 글꼴 = colFont[열](비어 있으면 el.font, 둘 다 없으면 body) - 값은 body·heading·mono("code" 도 mono). 머리 행은 항상 본문
    const fonts = el.colFont || [], aligns = el.align || [], defFont = fontRole(el.font), face = fontFace(el.face);
    const cells = [];
    if (isPlan) {
      const op = el.opCol == null ? 1 : el.opCol;
      const auto = [];
      for (let j = 0; j < nc; j++) {
        const vals = body.map((r) => (r.cells && j < r.cells.length ? String(r.cells[j]) : ""));
        auto.push(j !== op && vals.some((v) => v.trim()) && vals.every((v) => !v.trim() || NUM.test(v)) ? "right" : "left");
      }
      cells.push(cols.map((c, j) => ({ text: String(c), fill: headFill, color: headColor, bold: true, font: "body", align: aligns[j] || auto[j], head: true })));
      for (const r of body) {
        const rc = (r.cells || []).slice(); while (rc.length < nc) rc.push("");
        const hl = r.hl || {};
        const row = [];
        for (let j = 0; j < nc; j++) {
          let t = String(rc[j]);
          if (j === op) t = "  ".repeat(parseInt(r.depth || 0, 10)) + t;
          const role = hl[j] || hl[String(j)];
          const [fill, col] = HL_ROLE[role] || [null, el.color || "on-surface"];
          row.push({ text: t, fill, color: col, bold: !!role, font: "mono", align: aligns[j] || auto[j], head: false });
        }
        cells.push(row);
      }
    } else {
      (el.rows || []).forEach((r, i) => {
        const rc = r.slice(); while (rc.length < nc) rc.push("");
        const hd = (el.header !== false) && i === 0;
        cells.push(rc.slice(0, nc).map((t, j) => ({
          text: String(t), fill: hd ? headFill : null, color: hd ? headColor : (el.color || "on-surface"), bold: hd,
          align: aligns[j] || "left", font: hd ? "body" : fontRole(fonts[j] || defFont), head: hd, ...(face ? { face } : {}),
        })));
      });
    }
    const gridOnly = tableCellStyles(el, cells, nc);
    const callouts = [];
    if (isPlan && cw) {
      const size = el.size || 15;
      body.forEach((r, i) => {
        if (!r.note) return;
        const roles = Object.values(r.hl || {});
        const role = roles.includes("warn") ? "warn" : roles.includes("ok") ? "ok" : null;
        let [fill, col] = HL_ROLE[role] || ["surface-container", "on-surface-variant"];
        if (role && T && T.colors["on-" + fill]) col = "on-" + fill;
        const lines = String(r.note).split("\n").length;
        const bh = Math.max(rowH[i + 1] - 8, lines * size * 1.5 + 12);
        const cy = el.y + rowTop(i + 1) + rowH[i + 1] / 2;
        callouts.push({ row: i + 1, text: r.note, fill, color: col, line: role ? HL_ROLE[role][1] : "outline-variant",
          x: el.x + tw + 24, y: cy - bh / 2, w: cw, h: bh, cy, tx: el.x + tw });
      });
    }
    return { x: el.x, y: el.y, tw, colW, rowH, cells, rule: el.rule || "surface-container-high", size: el.size || 16, callouts, gridOnly };
  }
  /** 표 → {g, mg, E} - 격자 · 병합 · 맞닿은 변 해소(common.table_edges 와 같다) */
  function tableEdges(el, g) {
    g = g || tableGrid(el);
    const mg = el.type === "plan-table" ? { span: new Map(), skip: new Set() } : tableMerges(g.merge ? { merge: g.merge } : el, g.cells.length, g.colW.length);
    return { g, mg, E: resolveEdges(g, mg) };
  }

  /** 글 앞의 번호("1. " "1) " "(1) " "a. " "A) " "①" "가. " + 공백)를 떼어 {label, scheme, start, rest} - 없으면 null (common.bullet_num 과 같은 규칙).
      두 자리까지(2024. 같은 연도 제외), "1.5배" 처럼 공백 없는 것 제외. scheme 은 PPTX 자동 번호 종류(없으면 글자 그대로). */
  const NUM_PATTERNS = [
    [/^\s*(\d{1,2})([.)])\s+(?=\S)/, "arabic"], [/^\s*\((\d{1,2})\)\s+(?=\S)/, "arabicBoth"],
    [/^\s*([a-z])([.)])\s+(?=\S)/, "alphaLc"], [/^\s*([A-Z])([.)])\s+(?=\S)/, "alphaUc"],
    [/^\s*([\u2460-\u2473])\s*(?=\S)/, "circle"], [/^\s*([\uac00-\ud7a3])([.)])\s+(?=\S)/, "korean"],
    [/^\s*([*+\-\u2013\u2014])\s+(?=\S)/, "symbol"],  // * + - – — + 공백 → 그 기호가 글머리
    [/^\s*([·‧∙ㆍ•●○◦◎■□▪▫◆◇◈▲△▼▽▶►▸▹▷→➜➤➢✓✔✗✘✦✧★☆※◉⦁])\s*(?=\S)/, "symbol"],  // 글머리 기호(공백 없어도)
  ];
  const BULLET_HEAVY = "●■◆▲▼★◉";  // 글자 크기의 60% 로 그리는 굵은 기호(● 과 같게) - 나머지 기호·번호는 100%
  /** 로마 숫자 번호 - 글 앞 "II. " "iv) " 꼴(1~39 · I V X 만 - "CV." 같은 낱말은 아니다). 여러 글자(II · iv …)면 로마 숫자,
      한 글자(I · V · X · i · v · x)는 같은 목록(형제 항목)에 같은 꼴(대소문자 · 구두점)의 여러 글자 로마 번호가 있을 때만 로마 숫자(아니면 알파벳 - "I. " 뒤 "J. ") - common 과 같다 */
  const ROMAN_HEAD = /^\s*([ivx]+|[IVX]+)([.)])\s+(?=\S)/, ROMAN_OK = /^X{0,3}(IX|IV|V?I{0,3})$/;
  const romanVal = (t) => { const u = t.toUpperCase(); if (!ROMAN_OK.test(u)) return 0; let n = 0, hi = 0; for (const ch of [...u].reverse()) { const v = { I: 1, V: 5, X: 10 }[ch]; n += v < hi ? -v : v; hi = Math.max(hi, v); } return n; };
  /** 한 목록의 글들 → 그 목록에 있는 여러 글자 로마 번호 꼴 Set("I." · "i)" …) */
  function romanCtx(texts) {
    const out = new Set();
    for (const t of texts) { const m = ROMAN_HEAD.exec(String(t == null ? "" : t)); if (m && m[1].length > 1 && romanVal(m[1])) out.add((m[1] === m[1].toUpperCase() ? "I" : "i") + m[2]); }
    return out;
  }
  function bulletNum(text, roman) {
    const s = String(text == null ? "" : text), rm = ROMAN_HEAD.exec(s);
    if (rm && romanVal(rm[1]) && (rm[1].length > 1 || (roman && roman.has((rm[1] === rm[1].toUpperCase() ? "I" : "i") + rm[2])))) {
      return { label: rm[1] + rm[2], scheme: (rm[1] === rm[1].toUpperCase() ? "romanUc" : "romanLc") + (rm[2] === "." ? "Period" : "ParenR"), start: romanVal(rm[1]), rest: s.slice(rm[0].length) };
    }
    for (const [rx, kind] of NUM_PATTERNS) {
      const m = rx.exec(s); if (!m) continue;
      const rest = s.slice(m[0].length);
      if (kind === "arabic") { const n = +m[1]; return { label: `${n}${m[2]}`, scheme: m[2] === "." ? "arabicPeriod" : "arabicParenR", start: n, rest }; }
      if (kind === "arabicBoth") { const n = +m[1]; return { label: `(${n})`, scheme: "arabicParenBoth", start: n, rest }; }
      if (kind === "alphaLc" || kind === "alphaUc") return { label: `${m[1]}${m[2]}`, scheme: (kind === "alphaLc" ? "alphaLc" : "alphaUc") + (m[2] === "." ? "Period" : "ParenR"), start: m[1].toLowerCase().charCodeAt(0) - 96, rest };
      if (kind === "circle") return { label: m[1], scheme: "circleNumDbPlain", start: m[1].charCodeAt(0) - 0x2460 + 1, rest };
      if (kind === "symbol") return { label: m[1], scheme: null, start: 0, kind: "symbol", rest };  // 글머리 기호 - 글머리 색으로
      return { label: `${m[1]}${m[2]}`, scheme: null, start: 1, rest };
    }
    return null;
  }
  /** 번호 글머리의 내어쓰기 폭 px - 번호가 ●보다 넓으면 넓힌다 (common.num_hang 과 같은 식) */
  const numHang = (label, size, hang) => label.length <= 1 ? hang : Math.max(hang, Math.ceil(size * ([...label].reduce((a, ch) => a + (ch.charCodeAt(0) > 0x2E80 ? 1.0 : 0.55), 0) + 0.25)));  // 한글·한자 같은 전각 글자는 1em

  /** 수준별 내어쓰기 하나(PowerPoint 처럼 같은 목록 · 같은 수준의 글이 같은 x 에서 시작) - 그 수준 행(글머리 없음 제외)의 가장 넓은 번호 폭. common.level_hangs 와 같다 */
  function levelHangs(rows, size, sub) {
    const out = BULLET_LVL.map((b) => b[2]);
    for (const [, lvl, , num] of rows) if (!(num && (num.kind === "none" || num.kind === "off"))) out[lvl] = Math.max(out[lvl], num ? numHang(num.label, lvl ? sub : size, BULLET_LVL[lvl][2]) : BULLET_LVL[lvl][2]);
    return out;
  }
  /** 글머리 종류(marker · subMarker) - 번호 매기기 종류 → PPTX 자동 번호 type (common.NUM_STYLES 와 같다) */
  const NUM_STYLES = { "1.": "arabicPeriod", "1)": "arabicParenR", "(1)": "arabicParenBoth", "a.": "alphaLcPeriod", "a)": "alphaLcParenR", "A.": "alphaUcPeriod", "A)": "alphaUcParenR", "①": "circleNumDbPlain", "가.": null,
    "i.": "romanLcPeriod", "i)": "romanLcParenR", "I.": "romanUcPeriod", "I)": "romanUcParenR" };
  /** 순번 → 로마 숫자(대문자 · 1~3999, 그 밖은 아라비아 숫자) */
  const romanOf = (n) => { if (!(n >= 1 && n <= 3999)) return String(n); let out = ""; for (const [v, r] of [[1000, "M"], [900, "CM"], [500, "D"], [400, "CD"], [100, "C"], [90, "XC"], [50, "L"], [40, "XL"], [10, "X"], [9, "IX"], [5, "V"], [4, "IV"], [1, "I"]]) while (n >= v) { out += r; n -= v; } return out; };
  const KOR_NUM = "가나다라마바사아자차카타파하";
  function numLabel(style, n) {
    if (!(style in NUM_STYLES)) return null;
    if (style === "①") return n >= 1 && n <= 20 ? String.fromCharCode(0x2460 + n - 1) : `(${n})`;
    if (style === "가.") return (n >= 1 && n <= KOR_NUM.length ? KOR_NUM[n - 1] : String(n)) + ".";
    if (/^[iI][.)]$/.test(style)) return (style[0] === "I" ? romanOf(n) : romanOf(n).toLowerCase()) + style[1];
    const a = n >= 1 && n <= 26 ? String.fromCharCode(96 + n) : String(n);
    return { "1.": `${n}.`, "1)": `${n})`, "(1)": `(${n})`, "a.": `${a}.`, "a)": `${a})`, "A.": `${a.toUpperCase()}.`, "A)": `${a.toUpperCase()})` }[style];
  }
  /** 요소의 marker(수준 0)/subMarker(수준 1) → 행의 번호·기호 {label, scheme, start, kind} 또는 null(기본 ●/–). common.marker_num 과 같은 규칙 */
  function markerNum(style, lvl, n) {
    if (!style || style === (lvl === 0 ? "●" : "–")) return null;
    if (style in NUM_STYLES) return { label: numLabel(style, n), scheme: NUM_STYLES[style], start: n, kind: "auto" };
    if (style === "none") return { label: "", scheme: null, start: 0, kind: "none" };
    return { label: String(style), scheme: null, start: 0, kind: "symbol" };
  }

  /** bullets → [[글자, 수준, 뒤 간격 px, 번호]] (common.bullet_rows 와 같은 규칙). 번호 = 글 앞의 "1. " 같은 번호를 자동 감지한 {label, scheme, start}(글자에서는 뗀다) 또는 null - autoNum: false 면 감지하지 않는다.
      spread = 균등 간격: 행 높이(줄 수 = 줄바꿈 수 + 1, 자동 줄바꿈은 세지 않음)를 뺀 나머지를 행 사이에 고르게 - 마지막 행 뒤는 0 */
  /** 글머리 수준(0~4 = 5단계)별 기본 글머리 · 글 시작(marL) · 글머리 폭(hang) px - PowerPoint 기본(• – • – ») 꼴. 0 · 1 단계는 전과 같다(common.BULLET_LVL 과 같다).
      2단계 이상은 하위(subSize · subColor)와 같은 크기 · 색, 글머리 종류는 기본 기호(subMarker 는 1단계만) */
  const BULLET_LVL = [["●", 28, 28], ["–", 48, 20], ["●", 72, 20], ["–", 96, 20], ["»", 120, 20]];
  function bulletRows(el) {
    const gap = el.gap == null ? 14 : el.gap, sub = el.subGap == null ? 6 : el.subGap, rows = [], auto = el.autoNum !== false, cnt = [0, 0, 0, 0, 0];
    const st = parseInt(el.start, 10); let off = st > 1 ? st - 1 : 0;  // 번호 시작 값(start - 항목 수준의 번호 매기기만 · 기본 1)
    const row = (text, lvl, roman, nob) => {
      cnt[lvl] += 1; for (let k = lvl + 1; k < cnt.length; k++) cnt[k] = 0;  // 수준별 순번(번호 매기기용) - 하위는 상위 항목마다 다시 1부터
      if (nob) { cnt[lvl] = 0; if (!lvl) off = 0; return [text, lvl, 0, { label: "", scheme: null, start: 0, kind: "off" }]; }  // 항목 {bullet: false} = 글머리 없음(kind off - 글은 목록 왼쪽 끝 · marL 0 · indent 0) · 뒤 번호는 1부터 다시(PowerPoint buNone 끊김 - start 도 더하지 않는다)
      let num = auto ? bulletNum(text, roman) : null;  // 글 앞에 적은 번호·기호가 먼저
      if (num) { text = num.rest; delete num.rest; } else num = lvl > 1 ? null : markerNum(lvl === 0 ? el.marker : el.subMarker, lvl, cnt[lvl] + (lvl ? 0 : off));  // 요소에 고른 글머리 종류
      return [text, lvl, 0, num];
    };
    // items = 문자열 또는 {text, sub:[…]} - sub 의 항목도 {text, sub} 면 한 단계 더(4 단계 아래는 4 단계로)
    const walk = (list, lvl) => {
      const roman = romanCtx((list || []).map((it) => (it && typeof it === "object" ? it.text : it)));  // 이 목록(형제 항목)의 로마 번호 꼴
      for (let it of list || []) {
        if (lvl === 0 && typeof it === "string") it = { text: it };
        const obj = lvl === 0 || (it && typeof it === "object");
        rows.push(row(obj ? it.text || "" : it, lvl, roman, obj && it.bullet === false));
        if (obj && it.sub && it.sub.length) walk(it.sub, Math.min(lvl + 1, BULLET_LVL.length - 1));
      }
    };
    walk(el.items, 0);
    rows.forEach((r, i) => { r[2] = i < rows.length - 1 && rows[i + 1][1] > 0 ? sub : gap; });  // 뒤 간격 - 다음 행이 하위면 subGap, 아니면(마지막 포함) gap
    if (el.spread && rows.length > 1) {
      const size = +el.size || 20, subSz = +el.subSize || 17, lh = +(el.lineHeight || 1.55), [pt, , pb] = padOf(el);
      const used = rows.reduce((a, [t, lvl]) => a + (lvl ? subSz : size) * lh * String(t == null ? "" : t).split("\n").length, 0) + paraSpec(el).before * Math.max(0, rows.length - 1);  // 첫 문단 앞 간격은 PowerPoint 가 그리지 않는다
      const g = Math.max(0, (+el.h - pt - pb - used) / (rows.length - 1));
      rows.forEach((r, i) => { r[2] = i < rows.length - 1 ? g : 0; });
    }
    return rows;
  }

  // ---------- HTML 조각 ----------
  function spanRuns(text, page, base, bold) {
    return runs(text, page).map(([t, st]) => {
      if (!t) return "";
      const c = st.color ? color(st.color) : base;
      const b = st.bold !== undefined ? st.bold : bold;
      const deco = [st.underline || st.link ? "underline" : "", st.strike ? "line-through" : ""].filter(Boolean).join(" ");
      // 위·아래 첨자: 글자 65%, 기준선에서 ±(PowerPoint baseline 30000/-25000 과 같은 모양) - 줄 높이는 바꾸지 않는다(line-height 0)
      const fz = st.size ? `${R2(+st.size * 0.65)}px` : "65%";  // 글자 단위 크기(size px)가 있으면 첨자는 그 크기의 65%
      const pos = st.sup ? `;font-size:${fz};line-height:0;position:relative;top:-0.45em` : st.sub ? `;font-size:${fz};line-height:0;position:relative;top:0.2em` : st.size ? `;font-size:${+st.size}px` : "";
      const bg = st.bg ? `;background:${color(st.bg)};border-radius:2px;padding:0 .08em;margin:0 -.08em` : "";
      const span = `<span style="color:${c};font-weight:${b ? 700 : 400}${st.italic ? ";font-style:italic" : ""}${deco ? `;text-decoration:${deco}` : ""}${pos}${bg}">${esc(t)}</span>`;
      return st.link ? `<a class="rs-a" data-link="${esc(String(st.link))}" style="color:inherit;text-decoration:none">${span}</a>` : span;  // href 없음 - 발표 화면의 [data-link] 처리기(followLink)가 이동(요소 링크와 같다), 편집 중 눌러도 안 움직인다
    }).join("");
  }
  function padOf(el, d) {
    let p = el.pad == null ? (d || 0) : el.pad;
    if (typeof p === "number") return [p, p, p, p];
    p = p.slice(); while (p.length < 4) p.push(0);
    return p;
  }
  const JUST = { top: "flex-start", middle: "center", bottom: "flex-end" };
  const HJUST = { left: "flex-start", center: "center", right: "flex-end" };

  /** 문단 서식(요소 단위) → {before, after, marL, first} px (common.para_spec 와 같은 규칙 - check_parity).
      spaceBefore · spaceAfter = 문단 앞 · 뒤 간격(PPTX a:spcBef · a:spcAft) · indentLeft = 왼쪽 들여쓰기(marL) · indentFirst = 첫 줄(양수 들여쓰기 · 음수 내어쓰기 - indent, marL 보다 왼쪽으로는 못 감).
      숫자가 아니거나 음수인 간격 · 들여쓰기는 0 - 0 이면 아무것도 쓰지 않는다(새 필드가 없는 덱은 화면 · PPTX 그대로) */
  const pnum = (v) => { const n = parseFloat(v); return isFinite(n) ? Math.round(n * 100) / 100 : 0; };
  function paraSpec(el) {
    const before = Math.max(0, pnum(el.spaceBefore)), after = Math.max(0, pnum(el.spaceAfter)), marL = Math.max(0, pnum(el.indentLeft));
    return { before, after, marL, first: Math.max(-marL, pnum(el.indentFirst)) };
  }
  /** 문단 서식 CSS 덧붙임(앞에 ;) - wrap = 줄바꿈 문단(text-indent) / 아니면 한 줄(첫 줄 자리만큼 왼쪽 여백) */
  function paraCss(p, wrap) {
    let s = "";
    if (p.before) s += `;margin-top:${p.before}px`;
    if (p.after) s += `;margin-bottom:${p.after}px`;
    if (wrap) { if (p.marL) s += `;padding-left:${p.marL}px`; if (p.first) s += `;text-indent:${p.first}px`; }
    else if (p.marL + p.first) s += `;padding-left:${R2(p.marL + p.first)}px`;
    return s;
  }

  /** 글자 단락들(한 줄 = 한 단락) */
  function textLines(el, page, o) {
    const size = +el.size || 20, lh = +(el.lineHeight || o.lh), L = size * lh;
    const base = color(el.color || "on-surface"), bold = el.bold !== undefined ? !!el.bold : !!o.bold;
    const align = el.align || o.align, wrap = el.wrap !== undefined ? el.wrap : o.wrap;
    const sh = shift(shiftRole(el.face, el.font), size, lh), P = paraSpec(el), pc = paraCss(P, wrap), pc0 = paraCss({ ...P, before: 0 }, wrap);  // 첫 문단은 앞 간격 0(PowerPoint 가 글 상자 첫 문단의 spcBef 를 그리지 않는다)
    return String(el.text == null ? "" : el.text).split("\n").map((line, li) => {
      const pcl = li ? pc : pc0;
      const inner = spanRuns(line, page, base, bold) || "&#8203;";
      return wrap
        ? `<div class="rs-p" style="position:relative;top:${sh}px;line-height:${L}px;height:auto;min-height:${L}px;text-align:${align}${pcl}">${inner}</div>`
        : `<div class="rs-p rs-nw" style="position:relative;top:${sh}px;line-height:${L}px;height:${L}px;justify-content:${HJUST[align] || "flex-start"}${pcl}">${inner}</div>`;
    }).join("");
  }

  function boxStyle(el, kind) {
    const w = el.w, h = el.h;
    let r = 0;
    if (kind === "ellipse") r = "50%";
    else if (kind === "pill") r = Math.min(w, h) / 2 + "px";
    else r = radius(el.radius, w, h) + "px";
    let s = `border-radius:${r};`;
    if (el.fill) s += `background:${fillCss(el.fill)};`;
    if (el.stroke && !dashArray(el.strokeDash, 1)) s += `box-shadow:inset 0 0 0 ${el.strokeWidth || 1}px ${strokeCss(el.stroke)};`;  // 점선·파선은 strokeDashSvg 가 그린다
    if (el.effect === "glow" || el.effect === "softEdge") {  // 도형 효과(0.22.18) - 그림과 같은 수치(effectPx), 광선은 테두리 그림자와 같이
      const px = effectPx(el);
      if (el.effect === "glow") { const c = color(el.effectColor || "primary"); s += (el.stroke && !dashArray(el.strokeDash, 1) ? s.includes("box-shadow:") ? "" : "" : ""); s = s.replace(/box-shadow:([^;]*);/, (m, v) => `box-shadow:${v},0 0 ${px}px ${Math.round(px / 2)}px ${c}99;`); if (!s.includes("box-shadow:")) s += `box-shadow:0 0 ${px}px ${Math.round(px / 2)}px ${c}99;`; }
      else s += `-webkit-mask-image:linear-gradient(to right,transparent,#000 ${px}px,#000 calc(100% - ${px}px),transparent),linear-gradient(to bottom,transparent,#000 ${px}px,#000 calc(100% - ${px}px),transparent);-webkit-mask-composite:source-in;mask-image:linear-gradient(to right,transparent,#000 ${px}px,#000 calc(100% - ${px}px),transparent),linear-gradient(to bottom,transparent,#000 ${px}px,#000 calc(100% - ${px}px),transparent);mask-composite:intersect;`;
    }
    return s;
  }
  /** 선 모양 dash(solid·dash·dot) → SVG stroke-dasharray (선 요소 lineSvg 와 같은 간격, PPTX prstDash dash·sysDot) */
  /** 선 모양(dash · strokeDash) → 굵기 배수 무늬 - PowerPoint prstDash 와 같은 이름 · 무늬(dash · dot 은 옛 값 그대로: dot = sysDot). common.LINE_DASHES 와 같은 목록(check_parity) */
  const LINE_DASHES = { solid: [], dash: [4, 3], dot: [1, 1], sysDash: [3, 1], sysDot: [1, 1], dashDot: [4, 3, 1, 3], lgDash: [8, 3], lgDashDot: [8, 3, 1, 3], lgDashDotDot: [8, 3, 1, 3, 1, 3] };
  const dashArray = (d, w) => (!d || d === "solid" ? "" : (typeof d === "string" && Object.prototype.hasOwnProperty.call(LINE_DASHES, d) ? LINE_DASHES[d] : LINE_DASHES.dash).map((k) => w * k).join(" "));
  /** 도형(rect·pill·ellipse·글 상자) 테두리의 점선·파선 - box-shadow 는 점선을 못 그려 안쪽 선 자리에 SVG 로 */
  function strokeDashSvg(el, shape) {
    const sw = +el.strokeWidth || 1, da = dashArray(el.strokeDash, sw);
    if (!el.stroke || !da) return "";
    const w = +el.w, h = +el.h, sc = strokeCss(el.stroke), hf = sw / 2;
    const g = shape === "ellipse" ? `<ellipse cx="${R2(w / 2)}" cy="${R2(h / 2)}" rx="${R2(w / 2 - hf)}" ry="${R2(h / 2 - hf)}"`
      : `<rect x="${R2(hf)}" y="${R2(hf)}" width="${R2(w - sw)}" height="${R2(h - sw)}" rx="${R2(Math.max(0, (shape === "pill" ? Math.min(w, h) / 2 : radius(el.radius, w, h)) - hf))}"`;
    return `<svg class="rs-svg" style="left:0;top:0" width="${w}" height="${h}">${g} fill="none" stroke="${sc}" stroke-width="${sw}" stroke-dasharray="${da}"/></svg>`;
  }

  /** PowerPoint 기본 도형의 글 영역 들여넣기 - 타원 = 폭·높이 × 0.14645, 둥근 사각형·칩 = 반경 × 0.29289 (export_pptx.text_pad 와 같다). 글 상자(fill 없는 text)는 0 */
  function shapeInset(el, shape, isShape) {
    if (!isShape) return [0, 0];
    const w = +el.w, h = +el.h;
    if (shape === "ellipse") return [w * 0.14645, h * 0.14645];
    const r = shape === "pill" ? Math.min(w, h) / 2 : radius(el.radius, w, h);
    return [0.29289 * r, 0.29289 * r];
  }
  function elBox(el, page) {
    const t = el.type, pad0 = padOf(el);
    const shape = t === "text" ? "rect" : t;
    const isShape = t !== "text" || el.fill;
    const [ix, iy] = shapeInset(el, shape, isShape);  // 편집기 글 영역 = PowerPoint 와 같게(여백은 max(pad, 들여넣기)) - 줄바꿈이 같아진다
    const [pt, pr, pb, pl] = [Math.max(pad0[0], iy), Math.max(pad0[1], ix), Math.max(pad0[2], iy), Math.max(pad0[3], ix)];
    const valign = el.valign || (t === "text" ? "top" : "middle");
    const o = { lh: (t === "text" ? 1.4 : 1.2), bold: t === "pill", align: t === "pill" || t === "ellipse" ? "center" : "left", wrap: t === "text" || t === "rect" };
    const hasText = el.text != null && String(el.text) !== "";
    return `<div class="rs-box" style="${isShape ? boxStyle(el, shape) : ""}padding:${pt}px ${pr}px ${pb}px ${pl}px;justify-content:${JUST[valign]};font-family:${fontOf(el.face, el.font)};font-size:${+el.size || 20}px">${hasText ? textLines(el, page, o) : ""}</div>${isShape ? strokeDashSvg(el, shape) : ""}`;
  }


  // ---------- 도형(shape) - PowerPoint 기본 도형. 경로·글 영역(rect)은 프리셋의 기본 조정값 기하와 같게(export_pptx 는 prstGeom 으로 내보낸다).
  //   path(w,h,ss) → SVG 경로(d) · rect → 글 상자 [l,t,r,b] · faces → 면(정육면체 윗면·옆면: 밝게/어둡게) · over → 상자 아래로 더 그릴 비율(설명선 꼬리)
  const R2 = (v) => Math.round(v * 100) / 100;
  const P = (...pts) => "M" + pts.map(([x, y]) => `${R2(x)} ${R2(y)}`).join("L") + "Z";
  const starPts = (w, h, n, inner) => {  // 별 - PowerPoint 처럼 꼭짓점이 상자에 닿게(hf·vf), 안쪽 반지름 = inner × 바깥
    const cx = w / 2, cy = h * 0.5528, rx = w / 2, ry = h * 0.5528, out = [];
    for (let i = 0; i < n * 2; i++) { const a = -Math.PI / 2 + (i * Math.PI) / n, r = i % 2 ? inner : 1; out.push([cx + rx * r * Math.cos(a), cy + ry * r * Math.sin(a)]); }
    return out;
  };
  const SHAPES = {
    triangle: { ko: "삼각형", path: (w, h) => P([w / 2, 0], [w, h], [0, h]), rect: (w, h) => [w / 4, h / 2, (3 * w) / 4, h] },
    rtTriangle: { ko: "직각 삼각형", path: (w, h) => P([0, 0], [w, h], [0, h]), rect: (w, h) => [w / 12, h / 2, (7 * w) / 12, (11 * h) / 12] },
    diamond: { ko: "마름모", path: (w, h) => P([w / 2, 0], [w, h / 2], [w / 2, h], [0, h / 2]), rect: (w, h) => [w / 4, h / 4, (3 * w) / 4, (3 * h) / 4] },
    parallelogram: { ko: "평행사변형", path: (w, h, ss) => { const x = ss / 4; return P([x, 0], [w, 0], [w - x, h], [0, h]); }, rect: (w, h, ss) => [ss / 8, 0, w - ss / 8, h] },
    trapezoid: { ko: "사다리꼴", path: (w, h, ss) => { const x = ss / 4; return P([0, h], [x, 0], [w - x, 0], [w, h]); }, rect: (w, h, ss) => [ss / 8, 0, w - ss / 8, h] },
    pentagon: { ko: "오각형", path: (w, h) => P([w / 2, 0], [w, 0.382 * h], [0.809 * w, h], [0.191 * w, h], [0, 0.382 * h]), rect: (w, h) => [0.191 * w, 0.382 * h, 0.809 * w, h] },
    hexagon: { ko: "육각형", path: (w, h, ss) => { const x = ss / 4; return P([x, 0], [w - x, 0], [w, h / 2], [w - x, h], [x, h], [0, h / 2]); }, rect: (w, h, ss) => [ss / 8, 0, w - ss / 8, h] },
    octagon: { ko: "팔각형", path: (w, h, ss) => { const x = ss * 0.29289; return P([x, 0], [w - x, 0], [w, x], [w, h - x], [w - x, h], [x, h], [0, h - x], [0, x]); }, rect: (w, h, ss) => { const x = ss * 0.29289 / 2; return [x, x, w - x, h - x]; } },
    rightArrow: { ko: "오른쪽 화살표", path: (w, h, ss) => { const dx = ss / 2, y = h / 4; return P([0, y], [w - dx, y], [w - dx, 0], [w, h / 2], [w - dx, h], [w - dx, h - y], [0, h - y]); }, rect: (w, h, ss) => [0, h / 4, w - ss / 4, (3 * h) / 4] },
    leftArrow: { ko: "왼쪽 화살표", path: (w, h, ss) => { const dx = ss / 2, y = h / 4; return P([w, y], [dx, y], [dx, 0], [0, h / 2], [dx, h], [dx, h - y], [w, h - y]); }, rect: (w, h, ss) => [ss / 4, h / 4, w, (3 * h) / 4] },
    upArrow: { ko: "위쪽 화살표", path: (w, h, ss) => { const dy = ss / 2, x = w / 4; return P([x, h], [x, dy], [0, dy], [w / 2, 0], [w, dy], [w - x, dy], [w - x, h]); }, rect: (w, h, ss) => [w / 4, ss / 4, (3 * w) / 4, h] },
    downArrow: { ko: "아래쪽 화살표", path: (w, h, ss) => { const dy = ss / 2, x = w / 4; return P([x, 0], [x, h - dy], [0, h - dy], [w / 2, h], [w, h - dy], [w - x, h - dy], [w - x, 0]); }, rect: (w, h, ss) => [w / 4, 0, (3 * w) / 4, h - ss / 4] },
    leftRightArrow: { ko: "좌우 화살표", path: (w, h, ss) => { const dx = ss / 2, y = h / 4; return P([0, h / 2], [dx, 0], [dx, y], [w - dx, y], [w - dx, 0], [w, h / 2], [w - dx, h], [w - dx, h - y], [dx, h - y], [dx, h]); }, rect: (w, h, ss) => [ss / 4, h / 4, w - ss / 4, (3 * h) / 4] },
    chevron: { ko: "갈매기형 수장", path: (w, h, ss) => { const x = Math.min(ss / 2, w / 2); return P([0, 0], [w - x, 0], [w, h / 2], [w - x, h], [0, h], [x, h / 2]); }, rect: (w, h, ss) => { const x = Math.min(ss / 2, w / 2); return [x, 0, w - x / 2, h]; } },
    homePlate: { ko: "오각 화살표", path: (w, h, ss) => { const x = Math.min(ss / 2, w); return P([0, 0], [w - x, 0], [w, h / 2], [w - x, h], [0, h]); }, rect: (w, h, ss) => [0, 0, w - Math.min(ss / 2, w) / 2, h] },
    star5: { ko: "별", path: (w, h) => P(...starPts(w, h, 5, 0.382)), rect: (w, h) => [0.318 * w, 0.382 * h, 0.682 * w, 0.764 * h] },
    plus: { ko: "십자형", path: (w, h, ss) => { const x = ss / 4; return P([x, 0], [w - x, 0], [w - x, x], [w, x], [w, h - x], [w - x, h - x], [w - x, h], [x, h], [x, h - x], [0, h - x], [0, x], [x, x]); }, rect: (w, h, ss) => { const x = ss / 4; return [x, x, w - x, h - x]; } },
    callout: { ko: "사각형 설명선", over: 0.14, path: (w, h) => P([0, 0], [w, 0], [w, h], [0.4167 * w, h], [0.2917 * w, 1.125 * h], [0.1667 * w, h], [0, h]), rect: (w, h) => [0, 0, w, h] },
    roundCallout: { ko: "모서리가 둥근 설명선", over: 0.14, path: (w, h, ss) => { const r = ss / 6; return `M${R2(r)} 0L${R2(w - r)} 0A${R2(r)} ${R2(r)} 0 0 1 ${R2(w)} ${R2(r)}L${R2(w)} ${R2(h - r)}A${R2(r)} ${R2(r)} 0 0 1 ${R2(w - r)} ${R2(h)}L${R2(0.4167 * w)} ${R2(h)}L${R2(0.2917 * w)} ${R2(1.125 * h)}L${R2(Math.max(r, 0.1667 * w))} ${R2(h)}L${R2(r)} ${R2(h)}A${R2(r)} ${R2(r)} 0 0 1 0 ${R2(h - r)}L0 ${R2(r)}A${R2(r)} ${R2(r)} 0 0 1 ${R2(r)} 0Z`; }, rect: (w, h, ss) => { const r = ss / 6 * 0.29; return [r, r, w - r, h - r]; } },
    can: { ko: "원기둥", path: (w, h, ss) => { const y = ss / 8, rx = w / 2; return `M0 ${R2(y)}L0 ${R2(h - y)}A${R2(rx)} ${R2(y)} 0 0 0 ${R2(w)} ${R2(h - y)}L${R2(w)} ${R2(y)}A${R2(rx)} ${R2(y)} 0 0 0 0 ${R2(y)}Z`; }, rect: (w, h, ss) => [0, ss / 4, w, h - ss / 8],
      faces: (w, h, ss) => { const y = ss / 8, rx = w / 2; return [{ d: `M0 ${R2(y)}A${R2(rx)} ${R2(y)} 0 1 1 ${R2(w)} ${R2(y)}A${R2(rx)} ${R2(y)} 0 1 1 0 ${R2(y)}Z`, tint: "rgba(255,255,255,.3)" }]; } },
    cube: { ko: "정육면체", path: (w, h, ss) => { const y = ss / 4; return P([0, y], [y, 0], [w, 0], [w, h - y], [w - y, h], [0, h]); }, rect: (w, h, ss) => { const y = ss / 4; return [0, y, w - y, h]; },
      faces: (w, h, ss) => { const y = ss / 4; return [{ d: P([0, y], [y, 0], [w, 0], [w - y, y]), tint: "rgba(255,255,255,.3)" }, { d: P([w - y, y], [w, 0], [w, h - y], [w - y, h]), tint: "rgba(0,0,0,.2)" }]; } },
    // 순서도(flowChart*, 0.22.23) - 모양은 사각형·마름모·평행사변형과 비슷하지만 prstGeom 이 달라 PowerPoint 가 순서도 기호로 인식한다. 기하 = ECMA-376 presetShapeDefinitions
    flowChartProcess: { ko: "순서도: 프로세스", path: (w, h) => P([0, 0], [w, 0], [w, h], [0, h]), rect: (w, h) => [0, 0, w, h] },
    flowChartDecision: { ko: "순서도: 판단", path: (w, h) => P([w / 2, 0], [w, h / 2], [w / 2, h], [0, h / 2]), rect: (w, h) => [w / 4, h / 4, (3 * w) / 4, (3 * h) / 4] },
    flowChartDocument: { ko: "순서도: 문서", path: (w, h) => { const y1 = h * 17322 / 21600; return `M0 0L${R2(w)} 0L${R2(w)} ${R2(y1)}C${R2(w / 2)} ${R2(y1)} ${R2(w / 2)} ${R2(h * 23922 / 21600)} 0 ${R2(h * 20172 / 21600)}Z`; }, rect: (w, h) => [0, 0, w, h * 17322 / 21600] },  // 아래 변 = 21600 격자 (21600,17322)→(0,20172) 3차 곡선
    flowChartInputOutput: { ko: "순서도: 데이터", path: (w, h) => P([0, h], [w / 5, 0], [w, 0], [(4 * w) / 5, h]), rect: (w, h) => [w / 5, 0, (4 * w) / 5, h] },  // 5×5 격자 평행사변형(기울기 = 폭/5)
  };
  // ---------- 프리셋 기하(도형 43종 더함) - ECMA-376 presetShapeDefinitions 의 avLst · gdLst · rect · pathLst 를 그대로 옮겨 기본 조절값으로 계산한다.
  //   a = 조절값 · g = 안내식 · r = 글 상자 [l,t,r,b] · p = [[경로 w, h(0 = 도형 좌표), 채움(norm | none | darken · darkenLess · lighten · lightenLess), 선(1 | 0), 명령]]
  //   글 상자는 common.py PRESET_GEOM(a · g · r 같은 자료)과 같다(check_parity). 이름(키) = PowerPoint prst 그대로(export_pptx · import_pptx 가 이름을 그대로 쓴다)
  const PRESET_GEOM = {"upDownArrow":{"a":[["adj1","val 50000"],["adj2","val 50000"]],"g":[["maxAdj2","*/ 50000 h ss"],["a1","pin 0 adj1 100000"],["a2","pin 0 adj2 maxAdj2"],["y2","*/ ss a2 100000"],["y3","+- b 0 y2"],["dx1","*/ w a1 200000"],["x1","+- hc 0 dx1"],["x2","+- hc dx1 0"],["dy1","*/ x1 y2 wd2"],["y1","+- y2 0 dy1"],["y4","+- y3 dy1 0"]],"r":["x1","y1","x2","y4"],"p":[[0,0,"norm",1,"M l y2 L hc t L r y2 L x2 y2 L x2 y3 L r y3 L hc b L l y3 L x1 y3 L x1 y2 Z"]]},"bentArrow":{"a":[["adj1","val 25000"],["adj2","val 25000"],["adj3","val 25000"],["adj4","val 43750"]],"g":[["a2","pin 0 adj2 50000"],["maxAdj1","*/ a2 2 1"],["a1","pin 0 adj1 maxAdj1"],["a3","pin 0 adj3 50000"],["th","*/ ss a1 100000"],["aw2","*/ ss a2 100000"],["th2","*/ th 1 2"],["dh2","+- aw2 0 th2"],["ah","*/ ss a3 100000"],["bw","+- r 0 ah"],["bh","+- b 0 dh2"],["bs","min bw bh"],["maxAdj4","*/ 100000 bs ss"],["a4","pin 0 adj4 maxAdj4"],["bd","*/ ss a4 100000"],["bd3","+- bd 0 th"],["bd2","max bd3 0"],["x3","+- th bd2 0"],["x4","+- r 0 ah"],["y3","+- dh2 th 0"],["y4","+- y3 dh2 0"],["y5","+- dh2 bd 0"],["y6","+- y3 bd2 0"]],"r":["l","t","r","b"],"p":[[0,0,"norm",1,"M l b L l y5 A bd bd cd2 cd4 L x4 dh2 L x4 t L r aw2 L x4 y4 L x4 y3 L x3 y3 A bd2 bd2 3cd4 -5400000 L th b Z"]]},"uturnArrow":{"a":[["adj1","val 25000"],["adj2","val 25000"],["adj3","val 25000"],["adj4","val 43750"],["adj5","val 75000"]],"g":[["a2","pin 0 adj2 25000"],["maxAdj1","*/ a2 2 1"],["a1","pin 0 adj1 maxAdj1"],["q2","*/ a1 ss h"],["q3","+- 100000 0 q2"],["maxAdj3","*/ q3 h ss"],["a3","pin 0 adj3 maxAdj3"],["q1","+- a3 a1 0"],["minAdj5","*/ q1 ss h"],["a5","pin minAdj5 adj5 100000"],["th","*/ ss a1 100000"],["aw2","*/ ss a2 100000"],["th2","*/ th 1 2"],["dh2","+- aw2 0 th2"],["y5","*/ h a5 100000"],["ah","*/ ss a3 100000"],["y4","+- y5 0 ah"],["x9","+- r 0 dh2"],["bw","*/ x9 1 2"],["bs","min bw y4"],["maxAdj4","*/ bs 100000 ss"],["a4","pin 0 adj4 maxAdj4"],["bd","*/ ss a4 100000"],["bd3","+- bd 0 th"],["bd2","max bd3 0"],["x3","+- th bd2 0"],["x8","+- r 0 aw2"],["x6","+- x8 0 aw2"],["x7","+- x6 dh2 0"],["x4","+- x9 0 bd"],["x5","+- x7 0 bd2"],["cx","+/ th x7 2"]],"r":["l","t","r","b"],"p":[[0,0,"norm",1,"M l b L l bd A bd bd cd2 cd4 L x4 t A bd bd 3cd4 cd4 L x9 y4 L r y4 L x8 y5 L x6 y4 L x7 y4 L x7 x3 A bd2 bd2 0 -5400000 L x3 th A bd2 bd2 3cd4 -5400000 L th b Z"]]},"stripedRightArrow":{"a":[["adj1","val 50000"],["adj2","val 50000"]],"g":[["maxAdj2","*/ 84375 w ss"],["a1","pin 0 adj1 100000"],["a2","pin 0 adj2 maxAdj2"],["x4","*/ ss 5 32"],["dx5","*/ ss a2 100000"],["x5","+- r 0 dx5"],["dy1","*/ h a1 200000"],["y1","+- vc 0 dy1"],["y2","+- vc dy1 0"],["dx6","*/ dy1 dx5 hd2"],["x6","+- r 0 dx6"]],"r":["x4","y1","x6","y2"],"p":[[0,0,"norm",1,"M l y1 L ssd32 y1 L ssd32 y2 L l y2 Z M ssd16 y1 L ssd8 y1 L ssd8 y2 L ssd16 y2 Z M x4 y1 L x5 y1 L x5 t L r vc L x5 b L x5 y2 L x4 y2 Z"]]},"notchedRightArrow":{"a":[["adj1","val 50000"],["adj2","val 50000"]],"g":[["maxAdj2","*/ 100000 w ss"],["a1","pin 0 adj1 100000"],["a2","pin 0 adj2 maxAdj2"],["dx2","*/ ss a2 100000"],["x2","+- r 0 dx2"],["dy1","*/ h a1 200000"],["y1","+- vc 0 dy1"],["y2","+- vc dy1 0"],["x1","*/ dy1 dx2 hd2"],["x3","+- r 0 x1"]],"r":["x1","y1","x3","y2"],"p":[[0,0,"norm",1,"M l y1 L x2 y1 L x2 t L r vc L x2 b L x2 y2 L l y2 L x1 vc Z"]]},"rightArrowCallout":{"a":[["adj1","val 25000"],["adj2","val 25000"],["adj3","val 25000"],["adj4","val 64977"]],"g":[["maxAdj2","*/ 50000 h ss"],["a2","pin 0 adj2 maxAdj2"],["maxAdj1","*/ a2 2 1"],["a1","pin 0 adj1 maxAdj1"],["maxAdj3","*/ 100000 w ss"],["a3","pin 0 adj3 maxAdj3"],["q2","*/ a3 ss w"],["maxAdj4","+- 100000 0 q2"],["a4","pin 0 adj4 maxAdj4"],["dy1","*/ ss a2 100000"],["dy2","*/ ss a1 200000"],["y1","+- vc 0 dy1"],["y2","+- vc 0 dy2"],["y3","+- vc dy2 0"],["y4","+- vc dy1 0"],["dx3","*/ ss a3 100000"],["x3","+- r 0 dx3"],["x2","*/ w a4 100000"],["x1","*/ x2 1 2"]],"r":["l","t","x2","b"],"p":[[0,0,"norm",1,"M l t L x2 t L x2 y2 L x3 y2 L x3 y1 L r vc L x3 y4 L x3 y3 L x2 y3 L x2 b L l b Z"]]},"flowChartTerminator":{"a":[],"g":[["il","*/ w 1018 21600"],["ir","*/ w 20582 21600"],["it","*/ h 3163 21600"],["ib","*/ h 18437 21600"]],"r":["il","it","ir","ib"],"p":[[21600,21600,"norm",1,"M 3475 0 L 18125 0 A 3475 10800 3cd4 cd2 L 3475 21600 A 3475 10800 cd4 cd2 Z"]]},"flowChartMultidocument":{"a":[],"g":[["y2","*/ h 3675 21600"],["y8","*/ h 20782 21600"],["x3","*/ w 9298 21600"],["x4","*/ w 12286 21600"],["x5","*/ w 18595 21600"]],"r":["l","y2","x5","y8"],"p":[[21600,21600,"norm",0,"M 0 20782 C 9298 23542 9298 18022 18595 18022 L 18595 3675 L 0 3675 Z M 1532 3675 L 1532 1815 L 20000 1815 L 20000 16252 C 19298 16252 18595 16352 18595 16352 L 18595 3675 Z M 2972 1815 L 2972 0 L 21600 0 L 21600 14392 C 20800 14392 20000 14467 20000 14467 L 20000 1815 Z"],[21600,21600,"none",1,"M 0 3675 L 18595 3675 L 18595 18022 C 9298 18022 9298 23542 0 20782 Z M 1532 3675 L 1532 1815 L 20000 1815 L 20000 16252 C 19298 16252 18595 16352 18595 16352 M 2972 1815 L 2972 0 L 21600 0 L 21600 14392 C 20800 14392 20000 14467 20000 14467"],[21600,21600,"none",0,"M 0 20782 C 9298 23542 9298 18022 18595 18022 L 18595 16352 C 18595 16352 19298 16252 20000 16252 L 20000 14467 C 20000 14467 20800 14392 21600 14392 L 21600 0 L 2972 0 L 2972 1815 L 1532 1815 L 1532 3675 L 0 3675 Z"]]},"flowChartPredefinedProcess":{"a":[],"g":[["x2","*/ w 7 8"]],"r":["wd8","t","x2","b"],"p":[[1,1,"norm",0,"M 0 0 L 1 0 L 1 1 L 0 1 Z"],[8,8,"none",1,"M 1 0 L 1 8 M 7 0 L 7 8"],[1,1,"none",1,"M 0 0 L 1 0 L 1 1 L 0 1 Z"]]},"flowChartManualInput":{"a":[],"g":[],"r":["l","hd5","r","b"],"p":[[5,5,"norm",1,"M 0 1 L 5 0 L 5 5 L 0 5 Z"]]},"flowChartPreparation":{"a":[],"g":[["x2","*/ w 4 5"]],"r":["wd5","t","x2","b"],"p":[[10,10,"norm",1,"M 0 5 L 2 0 L 8 0 L 10 5 L 8 10 L 2 10 Z"]]},"flowChartConnector":{"a":[],"g":[["idx","cos wd2 2700000"],["idy","sin hd2 2700000"],["il","+- hc 0 idx"],["ir","+- hc idx 0"],["it","+- vc 0 idy"],["ib","+- vc idy 0"]],"r":["il","it","ir","ib"],"p":[[0,0,"norm",1,"M l vc A wd2 hd2 cd2 cd4 A wd2 hd2 3cd4 cd4 A wd2 hd2 0 cd4 A wd2 hd2 cd4 cd4 Z"]]},"flowChartOffpageConnector":{"a":[],"g":[["y1","*/ h 4 5"]],"r":["l","t","r","y1"],"p":[[10,10,"norm",1,"M 0 0 L 10 0 L 10 8 L 5 10 L 0 8 Z"]]},"flowChartOnlineStorage":{"a":[],"g":[["x2","*/ w 5 6"]],"r":["wd6","t","x2","b"],"p":[[6,6,"norm",1,"M 1 0 L 6 0 A 1 3 3cd4 -10800000 L 1 6 A 1 3 cd4 cd2 Z"]]},"flowChartMagneticDisk":{"a":[],"g":[["y3","*/ h 5 6"]],"r":["l","hd3","r","y3"],"p":[[6,6,"norm",0,"M 0 1 A 3 1 cd2 cd2 L 6 5 A 3 1 0 cd2 Z"],[6,6,"none",1,"M 6 1 A 3 1 0 cd2"],[6,6,"none",1,"M 0 1 A 3 1 cd2 cd2 L 6 5 A 3 1 0 cd2 Z"]]},"flowChartDelay":{"a":[],"g":[["idx","cos wd2 2700000"],["idy","sin hd2 2700000"],["ir","+- hc idx 0"],["it","+- vc 0 idy"],["ib","+- vc idy 0"]],"r":["l","it","ir","ib"],"p":[[0,0,"norm",1,"M l t L hc t A wd2 hd2 3cd4 cd2 L l b Z"]]},"flowChartMerge":{"a":[],"g":[["x2","*/ w 3 4"]],"r":["wd4","t","x2","vc"],"p":[[2,2,"norm",1,"M 0 0 L 2 0 L 1 2 Z"]]},"flowChartCollate":{"a":[],"g":[["ir","*/ w 3 4"],["ib","*/ h 3 4"]],"r":["wd4","hd4","ir","ib"],"p":[[2,2,"norm",1,"M 0 0 L 2 0 L 1 1 L 2 2 L 0 2 L 1 1 Z"]]},"wedgeEllipseCallout":{"a":[["adj1","val -20833"],["adj2","val 62500"]],"g":[["dxPos","*/ w adj1 100000"],["dyPos","*/ h adj2 100000"],["xPos","+- hc dxPos 0"],["yPos","+- vc dyPos 0"],["sdx","*/ dxPos h 1"],["sdy","*/ dyPos w 1"],["pang","at2 sdx sdy"],["stAng","+- pang 660000 0"],["enAng","+- pang 0 660000"],["dx1","cos wd2 stAng"],["dy1","sin hd2 stAng"],["x1","+- hc dx1 0"],["y1","+- vc dy1 0"],["dx2","cos wd2 enAng"],["dy2","sin hd2 enAng"],["x2","+- hc dx2 0"],["y2","+- vc dy2 0"],["stAng1","at2 dx1 dy1"],["enAng1","at2 dx2 dy2"],["swAng1","+- enAng1 0 stAng1"],["swAng2","+- swAng1 21600000 0"],["swAng","?: swAng1 swAng1 swAng2"],["idx","cos wd2 2700000"],["idy","sin hd2 2700000"],["il","+- hc 0 idx"],["ir","+- hc idx 0"],["it","+- vc 0 idy"],["ib","+- vc idy 0"]],"r":["il","it","ir","ib"],"p":[[0,0,"norm",1,"M xPos yPos L x1 y1 A wd2 hd2 stAng1 swAng Z"]]},"cloudCallout":{"a":[["adj1","val -20833"],["adj2","val 62500"]],"g":[["dxPos","*/ w adj1 100000"],["dyPos","*/ h adj2 100000"],["xPos","+- hc dxPos 0"],["yPos","+- vc dyPos 0"],["ht","cat2 hd2 dxPos dyPos"],["wt","sat2 wd2 dxPos dyPos"],["g2","cat2 wd2 ht wt"],["g3","sat2 hd2 ht wt"],["g4","+- hc g2 0"],["g5","+- vc g3 0"],["g6","+- g4 0 xPos"],["g7","+- g5 0 yPos"],["g8","mod g6 g7 0"],["g9","*/ ss 6600 21600"],["g10","+- g8 0 g9"],["g11","*/ g10 1 3"],["g12","*/ ss 1800 21600"],["g13","+- g11 g12 0"],["g14","*/ g13 g6 g8"],["g15","*/ g13 g7 g8"],["g16","+- g14 xPos 0"],["g17","+- g15 yPos 0"],["g18","*/ ss 4800 21600"],["g19","*/ g11 2 1"],["g20","+- g18 g19 0"],["g21","*/ g20 g6 g8"],["g22","*/ g20 g7 g8"],["g23","+- g21 xPos 0"],["g24","+- g22 yPos 0"],["g25","*/ ss 1200 21600"],["g26","*/ ss 600 21600"],["x23","+- xPos g26 0"],["x24","+- g16 g25 0"],["x25","+- g23 g12 0"],["il","*/ w 2977 21600"],["it","*/ h 3262 21600"],["ir","*/ w 17087 21600"],["ib","*/ h 17337 21600"],["g27","*/ w 67 21600"],["g28","*/ h 21577 21600"],["g29","*/ w 21582 21600"],["g30","*/ h 1235 21600"],["pang","at2 dxPos dyPos"]],"r":["il","it","ir","ib"],"p":[[43200,43200,"norm",1,"M 3900 14370 A 6753 9190 -11429249 7426832 A 5333 7267 -8646143 5396714 A 4365 5945 -8748475 5983381 A 4857 6595 -7859164 7034504 A 5333 7273 -4722533 6541615 A 6775 9220 -2776035 7816140 A 5785 7867 37501 6842000 A 6752 9215 1347096 6910353 A 7720 10543 3974558 4542661 A 4360 5918 -16496525 8804134 A 4345 5945 -14809710 9151131 Z"],[0,0,"norm",1,"M x23 yPos A g26 g26 0 21600000 Z"],[0,0,"norm",1,"M x24 g17 A g25 g25 0 21600000 Z"],[0,0,"norm",1,"M x25 g24 A g12 g12 0 21600000 Z"],[43200,43200,"none",1,"M 4693 26177 A 4345 5945 5204520 1585770 M 6928 34899 A 4360 5918 4416628 686848 M 16478 39090 A 6752 9215 8257449 844866 M 28827 34751 A 6752 9215 387196 959901 M 34129 22954 A 5785 7867 -4217541 4255042 M 41798 15354 A 5333 7273 1819082 1665090 M 38324 5426 A 4857 6595 -824660 891534 M 29078 3952 A 4857 6595 -8950887 1091722 M 22141 4720 A 4365 5945 -9809656 1061181 M 14000 5192 A 6753 9190 -4002417 739161 M 4127 15789 A 6753 9190 9459261 711490"]]},"borderCallout1":{"a":[["adj1","val 18750"],["adj2","val -8333"],["adj3","val 112500"],["adj4","val -38333"]],"g":[["y1","*/ h adj1 100000"],["x1","*/ w adj2 100000"],["y2","*/ h adj3 100000"],["x2","*/ w adj4 100000"]],"r":["l","t","r","b"],"p":[[0,0,"norm",1,"M l t L r t L r b L l b Z"],[0,0,"none",1,"M x1 y1 L x2 y2"]]},"star4":{"a":[["adj","val 12500"]],"g":[["a","pin 0 adj 50000"],["iwd2","*/ wd2 a 50000"],["ihd2","*/ hd2 a 50000"],["sdx","cos iwd2 2700000"],["sdy","sin ihd2 2700000"],["sx1","+- hc 0 sdx"],["sx2","+- hc sdx 0"],["sy1","+- vc 0 sdy"],["sy2","+- vc sdy 0"],["yAdj","+- vc 0 ihd2"]],"r":["sx1","sy1","sx2","sy2"],"p":[[0,0,"norm",1,"M l vc L sx1 sy1 L hc t L sx2 sy1 L r vc L sx2 sy2 L hc b L sx1 sy2 Z"]]},"star6":{"a":[["adj","val 28868"],["hf","val 115470"]],"g":[["a","pin 0 adj 50000"],["swd2","*/ wd2 hf 100000"],["dx1","cos swd2 1800000"],["x1","+- hc 0 dx1"],["x2","+- hc dx1 0"],["y2","+- vc hd4 0"],["iwd2","*/ swd2 a 50000"],["ihd2","*/ hd2 a 50000"],["sdx2","*/ iwd2 1 2"],["sx1","+- hc 0 iwd2"],["sx2","+- hc 0 sdx2"],["sx3","+- hc sdx2 0"],["sx4","+- hc iwd2 0"],["sdy1","sin ihd2 3600000"],["sy1","+- vc 0 sdy1"],["sy2","+- vc sdy1 0"],["yAdj","+- vc 0 ihd2"]],"r":["sx1","sy1","sx4","sy2"],"p":[[0,0,"norm",1,"M x1 hd4 L sx2 sy1 L hc t L sx3 sy1 L x2 hd4 L sx4 vc L x2 y2 L sx3 sy2 L hc b L sx2 sy2 L x1 y2 L sx1 vc Z"]]},"star8":{"a":[["adj","val 37500"]],"g":[["a","pin 0 adj 50000"],["dx1","cos wd2 2700000"],["x1","+- hc 0 dx1"],["x2","+- hc dx1 0"],["dy1","sin hd2 2700000"],["y1","+- vc 0 dy1"],["y2","+- vc dy1 0"],["iwd2","*/ wd2 a 50000"],["ihd2","*/ hd2 a 50000"],["sdx1","*/ iwd2 92388 100000"],["sdx2","*/ iwd2 38268 100000"],["sdy1","*/ ihd2 92388 100000"],["sdy2","*/ ihd2 38268 100000"],["sx1","+- hc 0 sdx1"],["sx2","+- hc 0 sdx2"],["sx3","+- hc sdx2 0"],["sx4","+- hc sdx1 0"],["sy1","+- vc 0 sdy1"],["sy2","+- vc 0 sdy2"],["sy3","+- vc sdy2 0"],["sy4","+- vc sdy1 0"],["yAdj","+- vc 0 ihd2"]],"r":["sx1","sy1","sx4","sy4"],"p":[[0,0,"norm",1,"M l vc L sx1 sy2 L x1 y1 L sx2 sy1 L hc t L sx3 sy1 L x2 y1 L sx4 sy2 L r vc L sx4 sy3 L x2 y2 L sx3 sy4 L hc b L sx2 sy4 L x1 y2 L sx1 sy3 Z"]]},"star16":{"a":[["adj","val 37500"]],"g":[["a","pin 0 adj 50000"],["dx1","*/ wd2 92388 100000"],["dx2","*/ wd2 70711 100000"],["dx3","*/ wd2 38268 100000"],["dy1","*/ hd2 92388 100000"],["dy2","*/ hd2 70711 100000"],["dy3","*/ hd2 38268 100000"],["x1","+- hc 0 dx1"],["x2","+- hc 0 dx2"],["x3","+- hc 0 dx3"],["x4","+- hc dx3 0"],["x5","+- hc dx2 0"],["x6","+- hc dx1 0"],["y1","+- vc 0 dy1"],["y2","+- vc 0 dy2"],["y3","+- vc 0 dy3"],["y4","+- vc dy3 0"],["y5","+- vc dy2 0"],["y6","+- vc dy1 0"],["iwd2","*/ wd2 a 50000"],["ihd2","*/ hd2 a 50000"],["sdx1","*/ iwd2 98079 100000"],["sdx2","*/ iwd2 83147 100000"],["sdx3","*/ iwd2 55557 100000"],["sdx4","*/ iwd2 19509 100000"],["sdy1","*/ ihd2 98079 100000"],["sdy2","*/ ihd2 83147 100000"],["sdy3","*/ ihd2 55557 100000"],["sdy4","*/ ihd2 19509 100000"],["sx1","+- hc 0 sdx1"],["sx2","+- hc 0 sdx2"],["sx3","+- hc 0 sdx3"],["sx4","+- hc 0 sdx4"],["sx5","+- hc sdx4 0"],["sx6","+- hc sdx3 0"],["sx7","+- hc sdx2 0"],["sx8","+- hc sdx1 0"],["sy1","+- vc 0 sdy1"],["sy2","+- vc 0 sdy2"],["sy3","+- vc 0 sdy3"],["sy4","+- vc 0 sdy4"],["sy5","+- vc sdy4 0"],["sy6","+- vc sdy3 0"],["sy7","+- vc sdy2 0"],["sy8","+- vc sdy1 0"],["idx","cos iwd2 2700000"],["idy","sin ihd2 2700000"],["il","+- hc 0 idx"],["it","+- vc 0 idy"],["ir","+- hc idx 0"],["ib","+- vc idy 0"],["yAdj","+- vc 0 ihd2"]],"r":["il","it","ir","ib"],"p":[[0,0,"norm",1,"M l vc L sx1 sy4 L x1 y3 L sx2 sy3 L x2 y2 L sx3 sy2 L x3 y1 L sx4 sy1 L hc t L sx5 sy1 L x4 y1 L sx6 sy2 L x5 y2 L sx7 sy3 L x6 y3 L sx8 sy4 L r vc L sx8 sy5 L x6 y4 L sx7 sy6 L x5 y5 L sx6 sy7 L x4 y6 L sx5 sy8 L hc b L sx4 sy8 L x3 y6 L sx3 sy7 L x2 y5 L sx2 sy6 L x1 y4 L sx1 sy5 Z"]]},"irregularSeal1":{"a":[],"g":[["x5","*/ w 4627 21600"],["x12","*/ w 8485 21600"],["x21","*/ w 16702 21600"],["x24","*/ w 14522 21600"],["y3","*/ h 6320 21600"],["y6","*/ h 8615 21600"],["y9","*/ h 13937 21600"],["y18","*/ h 13290 21600"]],"r":["x5","y3","x21","y9"],"p":[[21600,21600,"norm",1,"M 10800 5800 L 14522 0 L 14155 5325 L 18380 4457 L 16702 7315 L 21097 8137 L 17607 10475 L 21600 13290 L 16837 12942 L 18145 18095 L 14020 14457 L 13247 19737 L 10532 14935 L 8485 21600 L 7715 15627 L 4762 17617 L 5667 13937 L 135 14587 L 3722 11775 L 0 8615 L 4627 7617 L 370 2295 L 7312 6320 L 8352 2295 Z"]]},"ribbon2":{"a":[["adj1","val 16667"],["adj2","val 50000"]],"g":[["a1","pin 0 adj1 33333"],["a2","pin 25000 adj2 75000"],["x10","+- r 0 wd8"],["dx2","*/ w a2 200000"],["x2","+- hc 0 dx2"],["x9","+- hc dx2 0"],["x3","+- x2 wd32 0"],["x8","+- x9 0 wd32"],["x5","+- x2 wd8 0"],["x6","+- x9 0 wd8"],["x4","+- x5 0 wd32"],["x7","+- x6 wd32 0"],["dy1","*/ h a1 200000"],["y1","+- b 0 dy1"],["dy2","*/ h a1 100000"],["y2","+- b 0 dy2"],["y4","+- t dy2 0"],["y3","+/ y4 b 2"],["hR","*/ h a1 400000"],["y6","+- b 0 hR"],["y7","+- y1 0 hR"]],"r":["x2","t","x9","y2"],"p":[[0,0,"norm",0,"M l b L x4 b A wd32 hR cd4 -10800000 L x3 y1 A wd32 hR cd4 cd2 L x8 y2 A wd32 hR 3cd4 cd2 L x7 y1 A wd32 hR 3cd4 -10800000 L r b L x10 y3 L r y4 L x9 y4 L x9 hR A wd32 hR 0 -5400000 L x3 t A wd32 hR 3cd4 -5400000 L x2 y4 L l y4 L wd8 y3 Z"],[0,0,"darkenLess",0,"M x5 y6 A wd32 hR 0 -5400000 L x3 y1 A wd32 hR cd4 cd2 L x5 y2 Z M x6 y6 A wd32 hR cd2 cd4 L x8 y1 A wd32 hR cd4 -10800000 L x6 y2 Z"],[0,0,"none",1,"M l b L wd8 y3 L l y4 L x2 y4 L x2 hR A wd32 hR cd2 cd4 L x8 t A wd32 hR 3cd4 cd4 L x9 y4 L x9 y4 L r y4 L x10 y3 L r b L x7 b A wd32 hR cd4 cd2 L x8 y1 A wd32 hR cd4 -10800000 L x3 y2 A wd32 hR 3cd4 -10800000 L x4 y1 A wd32 hR 3cd4 cd2 Z M x5 y2 L x5 y6 M x6 y6 L x6 y2 M x2 y7 L x2 y4 M x9 y4 L x9 y7"]]},"wave":{"a":[["adj1","val 12500"],["adj2","val 0"]],"g":[["a1","pin 0 adj1 20000"],["a2","pin -10000 adj2 10000"],["y1","*/ h a1 100000"],["dy2","*/ y1 10 3"],["y2","+- y1 0 dy2"],["y3","+- y1 dy2 0"],["y4","+- b 0 y1"],["y5","+- y4 0 dy2"],["y6","+- y4 dy2 0"],["dx1","*/ w a2 100000"],["of2","*/ w a2 50000"],["x1","abs dx1"],["dx2","?: of2 0 of2"],["x2","+- l 0 dx2"],["dx5","?: of2 of2 0"],["x5","+- r 0 dx5"],["dx3","+/ dx2 x5 3"],["x3","+- x2 dx3 0"],["x4","+/ x3 x5 2"],["x6","+- l dx5 0"],["x10","+- r dx2 0"],["x7","+- x6 dx3 0"],["x8","+/ x7 x10 2"],["x9","+- r 0 x1"],["xAdj","+- hc dx1 0"],["xAdj2","+- hc 0 dx1"],["il","max x2 x6"],["ir","min x5 x10"],["it","*/ h a1 50000"],["ib","+- b 0 it"]],"r":["il","it","ir","ib"],"p":[[0,0,"norm",1,"M x2 y1 C x3 y2 x4 y3 x5 y1 L x10 y4 C x8 y6 x7 y5 x6 y4 Z"]]},"frame":{"a":[["adj1","val 12500"]],"g":[["a1","pin 0 adj1 50000"],["x1","*/ ss a1 100000"],["x4","+- r 0 x1"],["y4","+- b 0 x1"]],"r":["x1","x1","x4","y4"],"p":[[0,0,"norm",1,"M l t L r t L r b L l b Z M x1 x1 L x1 y4 L x4 y4 L x4 x1 Z"]]},"donut":{"a":[["adj","val 25000"]],"g":[["a","pin 0 adj 50000"],["dr","*/ ss a 100000"],["iwd2","+- wd2 0 dr"],["ihd2","+- hd2 0 dr"],["idx","cos wd2 2700000"],["idy","sin hd2 2700000"],["il","+- hc 0 idx"],["ir","+- hc idx 0"],["it","+- vc 0 idy"],["ib","+- vc idy 0"]],"r":["il","it","ir","ib"],"p":[[0,0,"norm",1,"M l vc A wd2 hd2 cd2 cd4 A wd2 hd2 3cd4 cd4 A wd2 hd2 0 cd4 A wd2 hd2 cd4 cd4 Z M dr vc A iwd2 ihd2 cd2 -5400000 A iwd2 ihd2 cd4 -5400000 A iwd2 ihd2 0 -5400000 A iwd2 ihd2 3cd4 -5400000 Z"]]},"noSmoking":{"a":[["adj","val 18750"]],"g":[["a","pin 0 adj 50000"],["dr","*/ ss a 100000"],["iwd2","+- wd2 0 dr"],["ihd2","+- hd2 0 dr"],["ang","at2 w h"],["ct","cos ihd2 ang"],["st","sin iwd2 ang"],["m","mod ct st 0"],["n","*/ iwd2 ihd2 m"],["drd2","*/ dr 1 2"],["dang","at2 n drd2"],["dang2","*/ dang 2 1"],["swAng","+- -10800000 dang2 0"],["t3","at2 w h"],["stAng1","+- t3 0 dang"],["stAng2","+- stAng1 0 cd2"],["ct1","cos ihd2 stAng1"],["st1","sin iwd2 stAng1"],["m1","mod ct1 st1 0"],["n1","*/ iwd2 ihd2 m1"],["dx1","cos n1 stAng1"],["dy1","sin n1 stAng1"],["x1","+- hc dx1 0"],["y1","+- vc dy1 0"],["x2","+- hc 0 dx1"],["y2","+- vc 0 dy1"],["idx","cos wd2 2700000"],["idy","sin hd2 2700000"],["il","+- hc 0 idx"],["ir","+- hc idx 0"],["it","+- vc 0 idy"],["ib","+- vc idy 0"]],"r":["il","it","ir","ib"],"p":[[0,0,"norm",1,"M l vc A wd2 hd2 cd2 cd4 A wd2 hd2 3cd4 cd4 A wd2 hd2 0 cd4 A wd2 hd2 cd4 cd4 Z M x1 y1 A iwd2 ihd2 stAng1 swAng Z M x2 y2 A iwd2 ihd2 stAng2 swAng Z"]]},"heart":{"a":[],"g":[["dx1","*/ w 49 48"],["dx2","*/ w 10 48"],["x1","+- hc 0 dx1"],["x2","+- hc 0 dx2"],["x3","+- hc dx2 0"],["x4","+- hc dx1 0"],["y1","+- t 0 hd3"],["il","*/ w 1 6"],["ir","*/ w 5 6"],["ib","*/ h 2 3"]],"r":["il","hd4","ir","ib"],"p":[[0,0,"norm",1,"M hc hd4 C x3 y1 x4 hd4 hc b C x1 hd4 x2 y1 hc hd4 Z"]]},"lightningBolt":{"a":[],"g":[["x1","*/ w 5022 21600"],["x3","*/ w 8472 21600"],["x4","*/ w 8757 21600"],["x5","*/ w 10012 21600"],["x8","*/ w 12860 21600"],["x9","*/ w 13917 21600"],["x11","*/ w 16577 21600"],["y1","*/ h 3890 21600"],["y2","*/ h 6080 21600"],["y4","*/ h 7437 21600"],["y6","*/ h 9705 21600"],["y7","*/ h 12007 21600"],["y10","*/ h 14277 21600"],["y11","*/ h 14915 21600"]],"r":["x4","y4","x9","y10"],"p":[[21600,21600,"norm",1,"M 8472 0 L 12860 6080 L 11050 6797 L 16577 12007 L 14767 12877 L 21600 21600 L 10012 14915 L 12222 13987 L 5022 9705 L 7602 8382 L 0 3890 Z"]]},"moon":{"a":[["adj","val 50000"]],"g":[["a","pin 0 adj 87500"],["g0","*/ ss a 100000"],["g0w","*/ g0 w ss"],["g1","+- ss 0 g0"],["g2","*/ g0 g0 g1"],["g3","*/ ss ss g1"],["g4","*/ g3 2 1"],["g5","+- g4 0 g2"],["g6","+- g5 0 g0"],["g6w","*/ g6 w ss"],["g7","*/ g5 1 2"],["g8","+- g7 0 g0"],["dy1","*/ g8 hd2 ss"],["g10h","+- vc 0 dy1"],["g11h","+- vc dy1 0"],["g12","*/ g0 9598 32768"],["g12w","*/ g12 w ss"],["g13","+- ss 0 g12"],["q1","*/ ss ss 1"],["q2","*/ g13 g13 1"],["q3","+- q1 0 q2"],["q4","sqrt q3"],["dy4","*/ q4 hd2 ss"],["g15h","+- vc 0 dy4"],["g16h","+- vc dy4 0"],["g17w","+- g6w 0 g0w"],["g18w","*/ g17w 1 2"],["dx2p","+- g0w g18w w"],["dx2","*/ dx2p -1 1"],["dy2","*/ hd2 -1 1"],["stAng1","at2 dx2 dy2"],["enAngp1","at2 dx2 hd2"],["enAng1","+- enAngp1 0 21600000"],["swAng1","+- enAng1 0 stAng1"]],"r":["g12w","g15h","g0w","g16h"],"p":[[0,0,"norm",1,"M r b A w hd2 cd4 cd2 A g18w dy1 stAng1 swAng1 Z"]]},"cloud":{"a":[],"g":[["il","*/ w 2977 21600"],["it","*/ h 3262 21600"],["ir","*/ w 17087 21600"],["ib","*/ h 17337 21600"],["g27","*/ w 67 21600"],["g28","*/ h 21577 21600"],["g29","*/ w 21582 21600"],["g30","*/ h 1235 21600"]],"r":["il","it","ir","ib"],"p":[[43200,43200,"norm",1,"M 3900 14370 A 6753 9190 -11429249 7426832 A 5333 7267 -8646143 5396714 A 4365 5945 -8748475 5983381 A 4857 6595 -7859164 7034504 A 5333 7273 -4722533 6541615 A 6775 9220 -2776035 7816140 A 5785 7867 37501 6842000 A 6752 9215 1347096 6910353 A 7720 10543 3974558 4542661 A 4360 5918 -16496525 8804134 A 4345 5945 -14809710 9151131 Z"],[43200,43200,"none",1,"M 4693 26177 A 4345 5945 5204520 1585770 M 6928 34899 A 4360 5918 4416628 686848 M 16478 39090 A 6752 9215 8257449 844866 M 28827 34751 A 6752 9215 387196 959901 M 34129 22954 A 5785 7867 -4217541 4255042 M 41798 15354 A 5333 7273 1819082 1665090 M 38324 5426 A 4857 6595 -824660 891534 M 29078 3952 A 4857 6595 -8950887 1091722 M 22141 4720 A 4365 5945 -9809656 1061181 M 14000 5192 A 6753 9190 -4002417 739161 M 4127 15789 A 6753 9190 9459261 711490"]]},"arc":{"a":[["adj1","val 16200000"],["adj2","val 0"]],"g":[["stAng","pin 0 adj1 21599999"],["enAng","pin 0 adj2 21599999"],["sw11","+- enAng 0 stAng"],["sw12","+- sw11 21600000 0"],["swAng","?: sw11 sw11 sw12"],["wt1","sin wd2 stAng"],["ht1","cos hd2 stAng"],["dx1","cat2 wd2 ht1 wt1"],["dy1","sat2 hd2 ht1 wt1"],["wt2","sin wd2 enAng"],["ht2","cos hd2 enAng"],["dx2","cat2 wd2 ht2 wt2"],["dy2","sat2 hd2 ht2 wt2"],["x1","+- hc dx1 0"],["y1","+- vc dy1 0"],["x2","+- hc dx2 0"],["y2","+- vc dy2 0"],["sw0","+- 21600000 0 stAng"],["da1","+- swAng 0 sw0"],["g1","max x1 x2"],["ir","?: da1 r g1"],["sw1","+- cd4 0 stAng"],["sw2","+- 27000000 0 stAng"],["sw3","?: sw1 sw1 sw2"],["da2","+- swAng 0 sw3"],["g5","max y1 y2"],["ib","?: da2 b g5"],["sw4","+- cd2 0 stAng"],["sw5","+- 32400000 0 stAng"],["sw6","?: sw4 sw4 sw5"],["da3","+- swAng 0 sw6"],["g9","min x1 x2"],["il","?: da3 l g9"],["sw7","+- 3cd4 0 stAng"],["sw8","+- 37800000 0 stAng"],["sw9","?: sw7 sw7 sw8"],["da4","+- swAng 0 sw9"],["g13","min y1 y2"],["it","?: da4 t g13"],["cang1","+- stAng 0 cd4"],["cang2","+- enAng cd4 0"],["cang3","+/ cang1 cang2 2"]],"r":["il","it","ir","ib"],"p":[[0,0,"norm",0,"M x1 y1 A wd2 hd2 stAng swAng L hc vc Z"],[0,0,"none",1,"M x1 y1 A wd2 hd2 stAng swAng"]]},"pie":{"a":[["adj1","val 0"],["adj2","val 16200000"]],"g":[["stAng","pin 0 adj1 21599999"],["enAng","pin 0 adj2 21599999"],["sw1","+- enAng 0 stAng"],["sw2","+- sw1 21600000 0"],["swAng","?: sw1 sw1 sw2"],["wt1","sin wd2 stAng"],["ht1","cos hd2 stAng"],["dx1","cat2 wd2 ht1 wt1"],["dy1","sat2 hd2 ht1 wt1"],["x1","+- hc dx1 0"],["y1","+- vc dy1 0"],["wt2","sin wd2 enAng"],["ht2","cos hd2 enAng"],["dx2","cat2 wd2 ht2 wt2"],["dy2","sat2 hd2 ht2 wt2"],["x2","+- hc dx2 0"],["y2","+- vc dy2 0"],["idx","cos wd2 2700000"],["idy","sin hd2 2700000"],["il","+- hc 0 idx"],["ir","+- hc idx 0"],["it","+- vc 0 idy"],["ib","+- vc idy 0"]],"r":["il","it","ir","ib"],"p":[[0,0,"norm",1,"M x1 y1 A wd2 hd2 stAng swAng L hc vc Z"]]},"chord":{"a":[["adj1","val 2700000"],["adj2","val 16200000"]],"g":[["stAng","pin 0 adj1 21599999"],["enAng","pin 0 adj2 21599999"],["sw1","+- enAng 0 stAng"],["sw2","+- sw1 21600000 0"],["swAng","?: sw1 sw1 sw2"],["wt1","sin wd2 stAng"],["ht1","cos hd2 stAng"],["dx1","cat2 wd2 ht1 wt1"],["dy1","sat2 hd2 ht1 wt1"],["wt2","sin wd2 enAng"],["ht2","cos hd2 enAng"],["dx2","cat2 wd2 ht2 wt2"],["dy2","sat2 hd2 ht2 wt2"],["x1","+- hc dx1 0"],["y1","+- vc dy1 0"],["x2","+- hc dx2 0"],["y2","+- vc dy2 0"],["x3","+/ x1 x2 2"],["y3","+/ y1 y2 2"],["midAng0","*/ swAng 1 2"],["midAng","+- stAng midAng0 cd2"],["idx","cos wd2 2700000"],["idy","sin hd2 2700000"],["il","+- hc 0 idx"],["ir","+- hc idx 0"],["it","+- vc 0 idy"],["ib","+- vc idy 0"]],"r":["il","it","ir","ib"],"p":[[0,0,"norm",1,"M x1 y1 A wd2 hd2 stAng swAng Z"]]},"mathPlus":{"a":[["adj1","val 23520"]],"g":[["a1","pin 0 adj1 73490"],["dx1","*/ w 73490 200000"],["dy1","*/ h 73490 200000"],["dx2","*/ ss a1 200000"],["x1","+- hc 0 dx1"],["x2","+- hc 0 dx2"],["x3","+- hc dx2 0"],["x4","+- hc dx1 0"],["y1","+- vc 0 dy1"],["y2","+- vc 0 dx2"],["y3","+- vc dx2 0"],["y4","+- vc dy1 0"]],"r":["x1","y2","x4","y3"],"p":[[0,0,"norm",1,"M x1 y2 L x2 y2 L x2 y1 L x3 y1 L x3 y2 L x4 y2 L x4 y3 L x3 y3 L x3 y4 L x2 y4 L x2 y3 L x1 y3 Z"]]},"mathMinus":{"a":[["adj1","val 23520"]],"g":[["a1","pin 0 adj1 100000"],["dy1","*/ h a1 200000"],["dx1","*/ w 73490 200000"],["y1","+- vc 0 dy1"],["y2","+- vc dy1 0"],["x1","+- hc 0 dx1"],["x2","+- hc dx1 0"]],"r":["x1","y1","x2","y2"],"p":[[0,0,"norm",1,"M x1 y1 L x2 y1 L x2 y2 L x1 y2 Z"]]},"mathMultiply":{"a":[["adj1","val 23520"]],"g":[["a1","pin 0 adj1 51965"],["th","*/ ss a1 100000"],["a","at2 w h"],["sa","sin 1 a"],["ca","cos 1 a"],["ta","tan 1 a"],["dl","mod w h 0"],["rw","*/ dl 51965 100000"],["lM","+- dl 0 rw"],["xM","*/ ca lM 2"],["yM","*/ sa lM 2"],["dxAM","*/ sa th 2"],["dyAM","*/ ca th 2"],["xA","+- xM 0 dxAM"],["yA","+- yM dyAM 0"],["xB","+- xM dxAM 0"],["yB","+- yM 0 dyAM"],["xBC","+- hc 0 xB"],["yBC","*/ xBC ta 1"],["yC","+- yBC yB 0"],["xD","+- r 0 xB"],["xE","+- r 0 xA"],["yFE","+- vc 0 yA"],["xFE","*/ yFE 1 ta"],["xF","+- xE 0 xFE"],["xL","+- xA xFE 0"],["yG","+- b 0 yA"],["yH","+- b 0 yB"],["yI","+- b 0 yC"],["xC2","+- r 0 xM"],["yC3","+- b 0 yM"]],"r":["xA","yB","xE","yH"],"p":[[0,0,"norm",1,"M xA yA L xB yB L hc yC L xD yB L xE yA L xF vc L xE yG L xD yH L hc yI L xB yH L xA yG L xL vc Z"]]},"mathDivide":{"a":[["adj1","val 23520"],["adj2","val 5880"],["adj3","val 11760"]],"g":[["a1","pin 1000 adj1 36745"],["ma1","+- 0 0 a1"],["ma3h","+/ 73490 ma1 4"],["ma3w","*/ 36745 w h"],["maxAdj3","min ma3h ma3w"],["a3","pin 1000 adj3 maxAdj3"],["m4a3","*/ -4 a3 1"],["maxAdj2","+- 73490 m4a3 a1"],["a2","pin 0 adj2 maxAdj2"],["dy1","*/ h a1 200000"],["yg","*/ h a2 100000"],["rad","*/ h a3 100000"],["dx1","*/ w 73490 200000"],["y3","+- vc 0 dy1"],["y4","+- vc dy1 0"],["a","+- yg rad 0"],["y2","+- y3 0 a"],["y1","+- y2 0 rad"],["y5","+- b 0 y1"],["x1","+- hc 0 dx1"],["x3","+- hc dx1 0"],["x2","+- hc 0 rad"]],"r":["x1","y3","x3","y4"],"p":[[0,0,"norm",1,"M hc y1 A rad rad 3cd4 21600000 Z M hc y5 A rad rad cd4 21600000 Z M x1 y3 L x3 y3 L x3 y4 L x1 y4 Z"]]},"mathEqual":{"a":[["adj1","val 23520"],["adj2","val 11760"]],"g":[["a1","pin 0 adj1 36745"],["2a1","*/ a1 2 1"],["mAdj2","+- 100000 0 2a1"],["a2","pin 0 adj2 mAdj2"],["dy1","*/ h a1 100000"],["dy2","*/ h a2 200000"],["dx1","*/ w 73490 200000"],["y2","+- vc 0 dy2"],["y3","+- vc dy2 0"],["y1","+- y2 0 dy1"],["y4","+- y3 dy1 0"],["x1","+- hc 0 dx1"],["x2","+- hc dx1 0"],["yC1","+/ y1 y2 2"],["yC2","+/ y3 y4 2"]],"r":["x1","y1","x2","y4"],"p":[[0,0,"norm",1,"M x1 y1 L x2 y1 L x2 y2 L x1 y2 Z M x1 y3 L x2 y3 L x2 y4 L x1 y4 Z"]]}};
  const GEO_ANG = Math.PI / 10800000;  // 각 단위 = 1/60000 도
  const FMLA = { val: (x) => x, "*/": (x, y, z) => (x * y) / z, "+-": (x, y, z) => x + y - z, "+/": (x, y, z) => (x + y) / z, "?:": (x, y, z) => (x > 0 ? y : z), abs: (x) => Math.abs(x),
    at2: (x, y) => Math.atan2(y, x) / GEO_ANG, cat2: (x, y, z) => x * Math.cos(Math.atan2(z, y)), sat2: (x, y, z) => x * Math.sin(Math.atan2(z, y)), cos: (x, y) => x * Math.cos(y * GEO_ANG),
    sin: (x, y) => x * Math.sin(y * GEO_ANG), tan: (x, y) => x * Math.tan(y * GEO_ANG), max: (x, y) => Math.max(x, y), min: (x, y) => Math.min(x, y), mod: (x, y, z) => Math.sqrt(x * x + y * y + z * z),
    pin: (x, y, z) => (y < x ? x : y > z ? z : y), sqrt: (x) => Math.sqrt(x) };
  /** 안내식을 계산한 값 찾기 함수(이름 · 수 글 → 수) - common.geo_vars 와 같다 */
  function geoVars(def, w, h) {
    const v = { w, h, ss: Math.min(w, h), ls: Math.max(w, h), l: 0, t: 0, r: w, b: h, hc: w / 2, vc: h / 2, cd2: 10800000, cd4: 5400000, cd8: 2700000, "3cd4": 16200000, "3cd8": 8100000, "5cd8": 13500000, "7cd8": 18900000 };
    const val = (x) => { if (x in v) return v[x]; const m = /^(w|h|ss)d(\d+)$/.exec(x); return m ? v[m[1]] / +m[2] : +x; };
    for (const [n, f] of def.a.concat(def.g)) { const [op, ...s] = f.trim().split(/\s+/), [x, y, z] = s.map(val); v[n] = FMLA[op](x, y, z); }
    return val;
  }
  /** 경로 → { fill: 채우는 경로(norm), stroke: 선 경로, faces: [{d, mode}](밝게 · 어둡게 면), box: [x0,y0,x1,y1](원 상자 밖 꼬리 포함) } - (ox, oy) 만큼 빼서 쓴다 */
  function geoPaths(def, w, h, ox, oy) {
    const val = geoVars(def, w, h), out = { fill: "", stroke: "", faces: [], box: [0, 0, w, h] };
    for (const [pw, ph, mode, st, cmd] of def.p) {
      const sx = pw ? w / pw : 1, sy = ph ? h / ph : 1, t = cmd.split(" ");
      let d = "", x = 0, y = 0, i = 0;
      const pt = (px, py) => { const X = px * sx, Y = py * sy, b = out.box; b[0] = Math.min(b[0], X); b[1] = Math.min(b[1], Y); b[2] = Math.max(b[2], X); b[3] = Math.max(b[3], Y); return `${R2(X - ox)} ${R2(Y - oy)}`; };
      while (i < t.length) {
        const c = t[i++];
        if (c === "M" || c === "L") { x = val(t[i]); y = val(t[i + 1]); i += 2; d += c + pt(x, y); }
        else if (c === "C" || c === "Q") { const n = c === "C" ? 3 : 2, ps = []; for (let k = 0; k < n; k++, i += 2) ps.push(pt(val(t[i]), val(t[i + 1]))); x = val(t[i - 2]); y = val(t[i - 1]); d += c + ps.join(" "); }
        else if (c === "A") {
          const wr = val(t[i]), hr = val(t[i + 1]), a0 = val(t[i + 2]), sw = val(t[i + 3]); i += 4;
          const par = (a) => Math.atan2(wr * Math.sin(a * GEO_ANG), hr * Math.cos(a * GEO_ANG)), t0 = par(a0), cx = x - wr * Math.cos(t0), cy = y - hr * Math.sin(t0);
          const n = Math.max(1, Math.ceil(Math.abs(sw) / 5400000 - 1e-9));  // 90° 이하 조각으로(큰 호 · 온 원도 SVG 호 하나씩)
          for (let k = 1; k <= n; k++) {
            for (let q = 1; q < 4; q++) { const tq = par(a0 + (sw * (k - 1 + q / 4)) / n); pt(cx + wr * Math.cos(tq), cy + hr * Math.sin(tq)); }
            const tk = par(a0 + (sw * k) / n); x = cx + wr * Math.cos(tk); y = cy + hr * Math.sin(tk);
            d += `A${R2(wr * sx)} ${R2(hr * sy)} 0 0 ${sw > 0 ? 1 : 0} ${pt(x, y)}`;
          }
        } else if (c === "Z") d += "Z";
      }
      if (mode === "norm") out.fill += d; else if (mode !== "none") out.faces.push({ d, mode });
      if (st) out.stroke += d;
    }
    return out;
  }
  const GEO_TINT = { darken: "rgba(0,0,0,.2)", darkenLess: "rgba(0,0,0,.1)", lighten: "rgba(255,255,255,.3)", lightenLess: "rgba(255,255,255,.15)" };
  const geoShape = (name, ko) => ({ ko, geo: PRESET_GEOM[name], path: (w, h) => { const g = geoPaths(PRESET_GEOM[name], w, h, 0, 0); return g.fill || g.stroke; },
    rect: (w, h) => { const val = geoVars(PRESET_GEOM[name], w, h); return PRESET_GEOM[name].r.map(val); } });
  [["upDownArrow", "상하 화살표"], ["bentArrow", "굽은 화살표"], ["uturnArrow", "U자형 화살표"], ["stripedRightArrow", "줄무늬 오른쪽 화살표"], ["notchedRightArrow", "톱니 오른쪽 화살표"],
    ["rightArrowCallout", "오른쪽 화살표 설명선"],
    ["flowChartTerminator", "순서도: 종료"], ["flowChartMultidocument", "순서도: 다중 문서"], ["flowChartPredefinedProcess", "순서도: 미리 정의된 처리"], ["flowChartManualInput", "순서도: 수동 입력"],
    ["flowChartPreparation", "순서도: 준비"], ["flowChartConnector", "순서도: 연결자"], ["flowChartOffpageConnector", "순서도: 페이지 연결자"], ["flowChartOnlineStorage", "순서도: 저장 데이터"],
    ["flowChartMagneticDisk", "순서도: 자기 디스크"], ["flowChartDelay", "순서도: 지연"], ["flowChartMerge", "순서도: 병합"], ["flowChartCollate", "순서도: 대조"],
    ["wedgeEllipseCallout", "타원형 설명선"], ["cloudCallout", "구름 모양 설명선"], ["borderCallout1", "선 설명선 1"],
    ["star4", "별: 꼭짓점 4개"], ["star6", "별: 꼭짓점 6개"], ["star8", "별: 꼭짓점 8개"], ["star16", "별: 꼭짓점 16개"], ["irregularSeal1", "폭발 1"], ["ribbon2", "리본"], ["wave", "물결"],
    ["frame", "액자"], ["donut", "도넛"], ["noSmoking", "금지"], ["heart", "하트"], ["lightningBolt", "번개"], ["moon", "달"], ["cloud", "구름"], ["arc", "원호"], ["pie", "부분 원"], ["chord", "현"],
    ["mathPlus", "더하기 기호"], ["mathMinus", "빼기 기호"], ["mathMultiply", "곱하기 기호"], ["mathDivide", "나누기 기호"], ["mathEqual", "등호"],
  ].forEach(([k, ko]) => { SHAPES[k] = geoShape(k, ko); });
  /** 옛 도형 9종의 글 상자 = PowerPoint 프리셋 rect 식(기본 조절값 - presetShapeDefinitions · 덱 이름 → prst: roundCallout = wedgeRoundRectCallout).
      모양(경로)은 그대로 · PPTX 는 PowerPoint 가 프리셋 글 상자를 쓰므로 바뀌지 않는다(화면 줄바꿈이 PowerPoint 와 같아진다). common.RECT_GEOM 과 같은 자료 */
  const RECT_GEOM = {"rtTriangle":{"a":[],"g":[["it","*/ h 7 12"],["ir","*/ w 7 12"],["ib","*/ h 11 12"]],"r":["wd12","it","ir","ib"]},"parallelogram":{"a":[["adj","val 25000"]],"g":[["maxAdj","*/ 100000 w ss"],["a","pin 0 adj maxAdj"],["x1","*/ ss a 200000"],["x2","*/ ss a 100000"],["x6","+- r 0 x1"],["x5","+- r 0 x2"],["x3","*/ x5 1 2"],["x4","+- r 0 x3"],["il","*/ wd2 a maxAdj"],["q1","*/ 5 a maxAdj"],["q2","+/ 1 q1 12"],["il","*/ q2 w 1"],["it","*/ q2 h 1"],["ir","+- r 0 il"],["ib","+- b 0 it"],["q3","*/ h hc x2"],["y1","pin 0 q3 h"],["y2","+- b 0 y1"]],"r":["il","it","ir","ib"]},"trapezoid":{"a":[["adj","val 25000"]],"g":[["maxAdj","*/ 50000 w ss"],["a","pin 0 adj maxAdj"],["x1","*/ ss a 200000"],["x2","*/ ss a 100000"],["x3","+- r 0 x2"],["x4","+- r 0 x1"],["il","*/ wd3 a maxAdj"],["it","*/ hd3 a maxAdj"],["ir","+- r 0 il"]],"r":["il","it","ir","b"]},"pentagon":{"a":[["hf","val 105146"],["vf","val 110557"]],"g":[["swd2","*/ wd2 hf 100000"],["shd2","*/ hd2 vf 100000"],["svc","*/ vc  vf 100000"],["dx1","cos swd2 1080000"],["dx2","cos swd2 18360000"],["dy1","sin shd2 1080000"],["dy2","sin shd2 18360000"],["x1","+- hc 0 dx1"],["x2","+- hc 0 dx2"],["x3","+- hc dx2 0"],["x4","+- hc dx1 0"],["y1","+- svc 0 dy1"],["y2","+- svc 0 dy2"],["it","*/ y1 dx2 dx1"]],"r":["x2","it","x3","y2"]},"hexagon":{"a":[["adj","val 25000"],["vf","val 115470"]],"g":[["maxAdj","*/ 50000 w ss"],["a","pin 0 adj maxAdj"],["shd2","*/ hd2 vf 100000"],["x1","*/ ss a 100000"],["x2","+- r 0 x1"],["dy1","sin shd2 3600000"],["y1","+- vc 0 dy1"],["y2","+- vc dy1 0"],["q1","*/ maxAdj -1 2"],["q2","+- a q1 0"],["q3","?: q2 4 2"],["q4","?: q2 3 2"],["q5","?: q2 q1 0"],["q6","+/ a q5 q1"],["q7","*/ q6 q4 -1"],["q8","+- q3 q7 0"],["il","*/ w q8 24"],["it","*/ h q8 24"],["ir","+- r 0 il"],["ib","+- b 0 it"]],"r":["il","it","ir","ib"]},"chevron":{"a":[["adj","val 50000"]],"g":[["maxAdj","*/ 100000 w ss"],["a","pin 0 adj maxAdj"],["x1","*/ ss a 100000"],["x2","+- r 0 x1"],["x3","*/ x2 1 2"],["dx","+- x2 0 x1"],["il","?: dx x1 l"],["ir","?: dx x2 r"]],"r":["il","t","ir","b"]},"star5":{"a":[["adj","val 19098"],["hf","val 105146"],["vf","val 110557"]],"g":[["a","pin 0 adj 50000"],["swd2","*/ wd2 hf 100000"],["shd2","*/ hd2 vf 100000"],["svc","*/ vc  vf 100000"],["dx1","cos swd2 1080000"],["dx2","cos swd2 18360000"],["dy1","sin shd2 1080000"],["dy2","sin shd2 18360000"],["x1","+- hc 0 dx1"],["x2","+- hc 0 dx2"],["x3","+- hc dx2 0"],["x4","+- hc dx1 0"],["y1","+- svc 0 dy1"],["y2","+- svc 0 dy2"],["iwd2","*/ swd2 a 50000"],["ihd2","*/ shd2 a 50000"],["sdx1","cos iwd2 20520000"],["sdx2","cos iwd2 3240000"],["sdy1","sin ihd2 3240000"],["sdy2","sin ihd2 20520000"],["sx1","+- hc 0 sdx1"],["sx2","+- hc 0 sdx2"],["sx3","+- hc sdx2 0"],["sx4","+- hc sdx1 0"],["sy1","+- svc 0 sdy1"],["sy2","+- svc 0 sdy2"],["sy3","+- svc ihd2 0"],["yAdj","+- svc 0 ihd2"]],"r":["sx1","sy1","sx4","sy3"]},"plus":{"a":[["adj","val 25000"]],"g":[["a","pin 0 adj 50000"],["x1","*/ ss a 100000"],["x2","+- r 0 x1"],["y2","+- b 0 x1"],["d","+- w 0 h"],["il","?: d l x1"],["ir","?: d r x2"],["it","?: d x1 t"],["ib","?: d y2 b"]],"r":["il","it","ir","ib"]},"roundCallout":{"a":[["adj1","val -20833"],["adj2","val 62500"],["adj3","val 16667"]],"g":[["dxPos","*/ w adj1 100000"],["dyPos","*/ h adj2 100000"],["xPos","+- hc dxPos 0"],["yPos","+- vc dyPos 0"],["dq","*/ dxPos h w"],["ady","abs dyPos"],["adq","abs dq"],["dz","+- ady 0 adq"],["xg1","?: dxPos 7 2"],["xg2","?: dxPos 10 5"],["x1","*/ w xg1 12"],["x2","*/ w xg2 12"],["yg1","?: dyPos 7 2"],["yg2","?: dyPos 10 5"],["y1","*/ h yg1 12"],["y2","*/ h yg2 12"],["t1","?: dxPos l xPos"],["xl","?: dz l t1"],["t2","?: dyPos x1 xPos"],["xt","?: dz t2 x1"],["t3","?: dxPos xPos r"],["xr","?: dz r t3"],["t4","?: dyPos xPos x1"],["xb","?: dz t4 x1"],["t5","?: dxPos y1 yPos"],["yl","?: dz y1 t5"],["t6","?: dyPos t yPos"],["yt","?: dz t6 t"],["t7","?: dxPos yPos y1"],["yr","?: dz y1 t7"],["t8","?: dyPos yPos b"],["yb","?: dz t8 b"],["u1","*/ ss adj3 100000"],["u2","+- r 0 u1"],["v2","+- b 0 u1"],["il","*/ u1 29289 100000"],["ir","+- r 0 il"],["ib","+- b 0 il"]],"r":["il","il","ir","ib"]}};
  for (const k of Object.keys(RECT_GEOM)) SHAPES[k].rect = (w, h) => { const val = geoVars(RECT_GEOM[k], w, h); return RECT_GEOM[k].r.map((x) => val(x)); };
  /** 프리셋 기하 도형(geo) 그리기 - 채움(clip-path) · 밝게/어둡게 면 · 선(SVG) 을 원 상자 밖 꼬리까지 덮는 상자에 */
  function geoShapeHtml(g, el, w, h, fill) {
    const b = geoPaths(g.geo, w, h, 0, 0).box, x0 = Math.min(0, b[0]), y0 = Math.min(0, b[1]), bw = Math.max(w, b[2]) - x0, bh = Math.max(h, b[3]) - y0;
    const G = geoPaths(g.geo, w, h, x0, y0), at = `position:absolute;left:${R2(x0)}px;top:${R2(y0)}px;width:${R2(bw)}px;height:${R2(bh)}px`;
    let html = G.fill ? `<div class="rs-shp" style="${at};background:${fill};clip-path:path('${G.fill}')"></div>` : "";
    for (const f of G.faces) html += `<div class="rs-shp" style="${at};background:linear-gradient(${GEO_TINT[f.mode] || GEO_TINT.darken},${GEO_TINT[f.mode] || GEO_TINT.darken}),${fill};clip-path:path('${f.d}')"></div>`;
    if (el.stroke && G.stroke) {
      const sw = +el.strokeWidth || 1, sc = strokeCss(el.stroke), da = dashArray(el.strokeDash, sw), dd = da ? ` stroke-dasharray="${da}"` : "";
      html += `<svg style="${at};overflow:visible" width="${R2(bw)}" height="${R2(bh)}" viewBox="0 0 ${R2(bw)} ${R2(bh)}"><path d="${G.stroke}" fill="none" stroke="${sc}" stroke-width="${sw}" stroke-linejoin="round"${dd}/></svg>`;
    }
    return html;
  }
  const shapePath = (name, w, h) => (SHAPES[name] || SHAPES.diamond).path(w, h, Math.min(w, h));
  const shapeNames = () => Object.keys(SHAPES).map((k) => [k, SHAPES[k].ko]);
  const shapeRect = (name, w, h) => (SHAPES[name] || SHAPES.diamond).rect(w, h, Math.min(w, h));  // 글 영역 [l,t,r,b] - common.shape_text_rect 와 같다(check_parity)

  function elShape(el, page) {
    const w = +el.w, h = +el.h, ss = Math.min(w, h), g = SHAPES[el.shape] || SHAPES.diamond;
    const d = g.path(w, h, ss), [l, t, r, b] = g.rect(w, h, ss), over = g.over || 0;
    const fill = el.fill ? fillCss(el.fill) : "transparent", faces = g.faces ? g.faces(w, h, ss) : [];
    if (g.geo) return geoShapeHtml(g, el, w, h, fill) + shapeTextHtml(el, page, l, t, r, b);
    let html = `<div class="rs-shp" style="position:absolute;left:0;top:0;width:${w}px;height:${R2(h * (1 + over))}px;background:${fill};clip-path:path('${d}')"></div>`;
    for (const f of faces) html += `<div class="rs-shp" style="position:absolute;left:0;top:0;width:${w}px;height:${h}px;background:linear-gradient(${f.tint},${f.tint}),${fill};clip-path:path('${f.d}')"></div>`;
    if (el.stroke) {
      const sw = +el.strokeWidth || 1, sc = strokeCss(el.stroke), da = dashArray(el.strokeDash, sw), dd = da ? ` stroke-dasharray="${da}"` : "";
      html += `<svg style="position:absolute;left:0;top:0;overflow:visible" width="${w}" height="${h}" viewBox="0 0 ${w} ${h}"><path d="${d}" fill="none" stroke="${sc}" stroke-width="${sw}" stroke-linejoin="round"${dd}/>${faces.map((f) => `<path d="${f.d}" fill="none" stroke="${sc}" stroke-width="${sw}" stroke-linejoin="round"${dd}/>`).join("")}</svg>`;
    }
    return html + shapeTextHtml(el, page, l, t, r, b);
  }
  /** 도형 안 글(프리셋 글 상자 [l,t,r,b] 에 가운데) - 글이 없으면 "" */
  function shapeTextHtml(el, page, l, t, r, b) {
    if (el.text == null || String(el.text) === "") return "";
    const [pt, pr, pb, pl] = padOf(el);
    return `<div class="rs-box" style="position:absolute;left:${R2(l)}px;top:${R2(t)}px;width:${R2(r - l)}px;height:${R2(b - t)}px;right:auto;bottom:auto;padding:${pt}px ${pr}px ${pb}px ${pl}px;justify-content:${JUST[el.valign || "middle"]};font-family:${fontOf(el.face, el.font)};font-size:${+el.size || 20}px">${textLines(el, page, { lh: 1.2, bold: false, align: "center", wrap: true })}</div>`;
  }


  // ---------- 차트(chart) - 데이터에서 SVG 로 그린다. PPTX 는 PowerPoint 차트(export_pptx.do_chart, 같은 색·범례·눈금 규칙 - 그림은 PowerPoint 가 그린다)
  const CHART_PALETTE = ["primary", "#4C7A9E", "#E0A458", "#7BAE7F", "#B57BA6", "#8C8C8C", "#D97B66", "#5FA8A3"];
  /** 차트 종류 목록 [키, 아이콘, 이름] - 슬라이드 차트 메뉴 · 속성(studio.js)과 시트 차트(sheetchart.js)가 같은 목록을 쓴다. elChart · export_pptx.CHART_TYPES · export_xlsx.CHART_XL 과 같은 키 */
  const CHART_KINDS = [["column", "▮▮", "세로 막대"], ["stackedColumn", "▮", "누적 세로 막대"], ["stackedColumn100", "▮%", "세로 100%"], ["bar", "▬", "가로 막대"], ["stackedBar", "▬▬", "누적 가로"], ["stackedBar100", "▬%", "가로 100%"], ["line", "⟋", "꺾은선"], ["area", "◢", "영역"], ["combo", "▮⟋", "콤보 막대+선"], ["pie", "◔", "원형"], ["doughnut", "◎", "도넛"]];
  const chartColor = (el, i) => color((el.colors && el.colors[i]) || CHART_PALETTE[i % CHART_PALETTE.length]) || "#888";
  /** 축 눈금 - 최댓값을 1·2·5 단위로 올려 5칸 안팎 (common.chart_axis 와 같은 규칙) */
  function chartAxis(max, min) {
    const hi = Math.max(max, 0), lo = Math.min(min, 0), span = Math.max(hi - lo, 1e-9);
    const raw = span / 5, p = Math.pow(10, Math.floor(Math.log10(raw))), step = [1, 2, 5, 10].map((k) => k * p).find((s) => span / s <= 5.5) || 10 * p;
    return { max: Math.ceil(hi / step) * step, min: Math.floor(lo / step) * step, step };
  }
  const chartNum = (v) => (Math.abs(v) >= 1000 ? v.toLocaleString("en-US") : String(Math.round(v * 100) / 100));
  /** 숫자 형식(numFmt, Excel 식 - PPTX 는 같은 문자열을 formatCode 로 쓴다): "#,##0" "0" "0.0" "0%" "#,##0.0" + 앞뒤 글자('#,##0"억"' 또는 '#,##0억'). 없으면 chartNum */
  function chartFmt(v, fmt) {
    if (v == null) return "";
    if (!fmt) return chartNum(v);
    const m = /^([^#0]*)([#,0]*)(?:\.(0+))?(%?)([^#0]*)$/.exec(String(fmt).replace(/"/g, ""));
    if (!m) return chartNum(v);
    const [, pre, intp, dec, pct, suf] = m;
    const x = pct ? v * 100 : v, d = dec ? dec.length : 0;
    let s = Math.abs(x).toFixed(d);
    if (intp.includes(",")) { const [a, b] = s.split("."); s = a.replace(/\B(?=(\d{3})+(?!\d))/g, ",") + (b ? "." + b : ""); }
    return (x < 0 ? "-" : "") + pre + s + pct + suf;
  }
  function chartData(el) {
    const cats = (el.categories || []).map((c) => String(c == null ? "" : c));
    const series = (el.series || []).map((s, i) => ({ name: String((s && s.name) || `계열 ${i + 1}`), values: ((s && s.values) || []).map((v) => (v == null || v === "" || isNaN(+v) ? null : +v)) }));
    const n = Math.max(cats.length, ...series.map((s) => s.values.length), 0);
    while (cats.length < n) cats.push("");
    series.forEach((s) => { while (s.values.length < n) s.values.push(null); });
    return { cats, series, n };
  }
  const CHART_H = new Set(["bar", "stackedBar", "stackedBar100"]), CHART_STK = new Set(["stackedColumn", "stackedBar", "stackedColumn100", "stackedBar100"]), CHART_PCT = new Set(["stackedColumn100", "stackedBar100"]);
  /** 콤보(combo) - 선으로 그릴 계열 번호 집합. lineSeries = 계열 이름 또는 0부터 번호(배열 또는 하나), 기본 = 마지막 계열. export_pptx._combo_lines 와 같은 규칙 */
  function comboLines(el, series) {
    if ((el.chart || "column") !== "combo" || series.length < 2) return new Set();
    const raw = el.lineSeries == null || el.lineSeries === "" ? null : Array.isArray(el.lineSeries) ? el.lineSeries : [el.lineSeries];
    if (!raw) return new Set([series.length - 1]);
    const out = new Set();
    for (const v of raw) {
      const byName = series.findIndex((s) => s.name === String(v));
      if (byName >= 0) out.add(byName);
      else if (/^\d+$/.test(String(v).trim()) && +v < series.length) out.add(+v);
    }
    return out.size && out.size < series.length ? out : new Set([series.length - 1]);  // 없거나 전부 선이면 마지막만 선
  }
  function elChart(el, page) {
    const w = +el.w, h = +el.h, kind = el.chart || "column", size = +el.size || 14, fam = fontOf(el.face, "body"), ink = color("on-surface"), ink2 = color("on-surface-variant"), rule = color("outline-variant") || "#ddd";
    const { cats, series, n } = chartData(el);
    const pie = kind === "pie" || kind === "doughnut";
    const legend = el.legend === undefined ? (series.length > 1 || pie ? "bottom" : "none") : el.legend;
    const labels = !!el.labels, stacked = CHART_STK.has(kind), pct = CHART_PCT.has(kind), horiz = CHART_H.has(kind), lines = comboLines(el, series);
    const sec = lines.size > 0 && !!el.secondaryAxis;  // 보조 축(오른쪽) - 콤보의 선 계열
    const afmt = el.numFmt || (pct ? "0%" : ""), lfmt = el.numFmt || "", afmt2 = el.numFmt2 || "", lfmt2 = el.numFmt2 || "";  // 축 눈금·값 표시 형식(보조 축은 2)
    let out = "", top = 6, bottom = h - 6, left = 6, right = w - 6;
    const T = (x, y, t, o = {}) => `<text x="${R2(x)}" y="${R2(y)}" font-family="${fam}" font-size="${o.size || size}" fill="${o.fill || ink}" text-anchor="${o.anchor || "start"}" dominant-baseline="${o.base || "middle"}"${o.bold ? ' font-weight="700"' : ""}${o.rot ? ` transform="rotate(${o.rot} ${R2(x)} ${R2(y)})"` : ""}>${esc(t)}</text>`;
    if (el.title) { out += T(w / 2, top + size * 0.8, String(el.title), { anchor: "middle", size: size * 1.15, bold: true }); top += size * 1.9; }
    const mark = (x, y, c, i) => (lines.has(i) ? `<line x1="${R2(x)}" y1="${R2(y)}" x2="${R2(x + size * 0.8)}" y2="${R2(y)}" stroke="${c}" stroke-width="2.5"/><circle cx="${R2(x + size * 0.4)}" cy="${R2(y)}" r="3" fill="${c}"/>` : `<rect x="${R2(x)}" y="${R2(y - size * 0.4)}" width="${R2(size * 0.8)}" height="${R2(size * 0.8)}" rx="2" fill="${c}"/>`);
    if (legend === "bottom" && series.length) {  // 범례 - 아래 한 줄(원형은 범주, 콤보의 선 계열은 선 표식)
      const items = pie ? cats.map((c, i) => [c, chartColor(el, i)]) : series.map((s, i) => [s.name, chartColor(el, i)]);
      const est = items.reduce((a, [t]) => a + t.length * size * 0.62 + size * 1.6 + 12, 0); let x = Math.max(left, (w - est) / 2); const y = bottom - size * 0.6;
      items.forEach(([t, c], i) => { out += mark(x, y, c, pie ? -1 : i); out += T(x + size * 1.1, y, t, { size: size * 0.9, fill: ink2 }); x += t.length * size * 0.62 + size * 1.6 + 12; });
      bottom -= size * 1.8;
    } else if (legend === "right" && series.length) {
      const items = pie ? cats.map((c, i) => [c, chartColor(el, i)]) : series.map((s, i) => [s.name, chartColor(el, i)]);
      const lw = Math.max(...items.map(([t]) => t.length * size * 0.62)) + size * 1.6 + 8; const x = right - lw; let y = top + size;
      items.forEach(([t, c], i) => { out += mark(x, y, c, pie ? -1 : i); out += T(x + size * 1.1, y, t, { size: size * 0.9, fill: ink2 }); y += size * 1.5; });
      right = x - 8;
    }
    if (pie) {
      const vals = (series[0] ? series[0].values : []).map((v) => Math.max(0, v || 0)), tot = vals.reduce((a, b) => a + b, 0) || 1;
      const cx = (left + right) / 2, cy = (top + bottom) / 2, r = Math.max(8, Math.min(right - left, bottom - top) / 2 - (labels ? size * 1.2 : 4)), r0 = kind === "doughnut" ? r * 0.55 : 0;
      let a0 = -Math.PI / 2;
      vals.forEach((v, i) => {
        const a1 = a0 + (v / tot) * Math.PI * 2, big = a1 - a0 > Math.PI ? 1 : 0;
        const P = (a, rr) => [cx + rr * Math.cos(a), cy + rr * Math.sin(a)];
        const [x0, y0] = P(a0, r), [x1, y1] = P(a1, r);
        let d = `M${R2(x0)} ${R2(y0)}A${R2(r)} ${R2(r)} 0 ${big} 1 ${R2(x1)} ${R2(y1)}`;
        if (r0) { const [u1, v1] = P(a1, r0), [u0, v0] = P(a0, r0); d += `L${R2(u1)} ${R2(v1)}A${R2(r0)} ${R2(r0)} 0 ${big} 0 ${R2(u0)} ${R2(v0)}Z`; } else d += `L${R2(cx)} ${R2(cy)}Z`;
        if (v > 0) out += `<path d="${d}" fill="${chartColor(el, i)}" stroke="#fff" stroke-width="1"/>`;
        if (labels && v > 0) { const am = (a0 + a1) / 2, [lx, ly] = P(am, r0 ? (r + r0) / 2 : r * 0.62); out += T(lx, ly, `${Math.round((v / tot) * 100)}%`, { anchor: "middle", size: size * 0.9, fill: "#fff", bold: true }); }
        a0 = a1;
      });
      return `<svg width="${w}" height="${h}" viewBox="0 0 ${w} ${h}" style="position:absolute;left:0;top:0">${out}</svg>`;
    }
    // 세로/가로 막대 · 누적(100%) · 선 · 영역 · 콤보 - 축과 눈금. 100% 누적은 범주 합 대비 비율(축 0~100%, 값 표시는 원래 값)
    const barIdx = series.map((_, i) => i).filter((i) => !lines.has(i)), lineIdx = [...lines].sort((a, b) => a - b), primIdx = sec ? barIdx : series.map((_, i) => i);
    const sums = cats.map((_, i) => barIdx.reduce((a, si) => a + Math.max(0, series[si].values[i] || 0), 0));
    const val = (si, i) => { const v = series[si].values[i]; return v == null ? null : pct ? (sums[i] ? Math.max(0, v) / sums[i] : 0) : v; };
    const allv = stacked ? (pct ? [1] : sums) : primIdx.flatMap((si) => series[si].values.filter((v) => v != null));
    const ax = pct ? { max: 1, min: 0, step: 0.2 } : chartAxis(Math.max(0, ...allv), Math.min(0, ...allv));
    if (!pct && el.axisMax != null && +el.axisMax > 0) ax.max = +el.axisMax;
    const lv2 = lineIdx.flatMap((si) => series[si].values.filter((v) => v != null)), ax2 = sec ? chartAxis(Math.max(0, ...lv2), Math.min(0, ...lv2)) : null;
    if (ax2 && el.axisMax2 != null && +el.axisMax2 > 0) ax2.max = +el.axisMax2;
    const tk = (a) => { const t = []; for (let v = a.min; v <= a.max + 1e-9; v += a.step) t.push(Math.round(v * 1e6) / 1e6); return t; };
    const ticks = tk(ax), ticks2 = ax2 ? tk(ax2) : [];
    const lab = (v) => chartFmt(v, afmt), lab2 = (v) => chartFmt(v, afmt2), catH = size * 1.5;
    const axW = Math.max(...ticks.map((v) => lab(v).length)) * size * 0.6 + 8, ax2W = ax2 ? Math.max(...ticks2.map((v) => lab2(v).length)) * size * 0.6 + 8 : 0;
    const tl = el.axisTitle ? size * 1.3 : 0, tc = el.catTitle ? size * 1.3 : 0, tr = ax2 && el.axisTitle2 ? size * 1.3 : 0;  // 축 제목 자리(값 축 = 왼쪽 세로, 범주 축 = 아래, 보조 축 = 오른쪽 세로; 가로 막대는 값·범주 자리가 바뀜)
    const px0 = (horiz ? left + Math.max(...cats.map((c) => c.length)) * size * 0.62 + 8 : left + axW) + (horiz ? tc : tl), py1 = bottom - catH - (horiz ? tl : tc), px1 = right - 4 - ax2W - tr, py0 = top + 4;
    const pw = px1 - px0, ph = py1 - py0;
    const vx = (v) => px0 + ((v - ax.min) / (ax.max - ax.min || 1)) * pw, vy = (v) => py1 - ((v - ax.min) / (ax.max - ax.min || 1)) * ph;
    const vy2 = ax2 ? (v) => py1 - ((v - ax2.min) / (ax2.max - ax2.min || 1)) * ph : vy;
    ticks.forEach((v) => {
      if (horiz) { const x = vx(v); if (el.grid !== false) out += `<line x1="${R2(x)}" y1="${R2(py0)}" x2="${R2(x)}" y2="${R2(py1)}" stroke="${rule}" stroke-width="1"/>`; out += T(x, py1 + catH / 2, lab(v), { anchor: "middle", size: size * 0.85, fill: ink2 }); }
      else { const y = vy(v); if (el.grid !== false) out += `<line x1="${R2(px0)}" y1="${R2(y)}" x2="${R2(px1)}" y2="${R2(y)}" stroke="${rule}" stroke-width="1"/>`; out += T(px0 - 6, y, lab(v), { anchor: "end", size: size * 0.85, fill: ink2 }); }
    });
    if (ax2) { ticks2.forEach((v) => { out += T(px1 + 6, vy2(v), lab2(v), { size: size * 0.85, fill: ink2 }); }); out += `<line x1="${R2(px1)}" y1="${R2(py0)}" x2="${R2(px1)}" y2="${R2(py1)}" stroke="${ink2}" stroke-width="1"/>`; }
    out += horiz ? `<line x1="${R2(px0)}" y1="${R2(py0)}" x2="${R2(px0)}" y2="${R2(py1)}" stroke="${ink2}" stroke-width="1"/>` : `<line x1="${R2(px0)}" y1="${R2(vy(0))}" x2="${R2(px1)}" y2="${R2(vy(0))}" stroke="${ink2}" stroke-width="1"/>`;
    const tO = { anchor: "middle", size: size * 0.9, fill: ink2 };
    if (el.axisTitle) out += horiz ? T((px0 + px1) / 2, bottom - size * 0.55, String(el.axisTitle), tO) : T(left + size * 0.6, (py0 + py1) / 2, String(el.axisTitle), { ...tO, rot: -90 });
    if (el.catTitle) out += horiz ? T(left + size * 0.6, (py0 + py1) / 2, String(el.catTitle), { ...tO, rot: -90 }) : T((px0 + px1) / 2, bottom - size * 0.55, String(el.catTitle), tO);
    if (ax2 && el.axisTitle2) out += T(right - size * 0.6, (py0 + py1) / 2, String(el.axisTitle2), { ...tO, rot: 90 });
    const slot = horiz ? ph / Math.max(1, n) : pw / Math.max(1, n), gw = slot / 1.8, nb = Math.max(1, barIdx.length);  // gap 80% (PowerPoint gapWidth 80 과 같다)
    cats.forEach((c, i) => { if (horiz) out += T(px0 - 6, py1 - slot * (i + 0.5), c, { anchor: "end", size: size * 0.9 }); else out += T(px0 + slot * (i + 0.5), py1 + catH / 2, c, { anchor: "middle", size: size * 0.9 }); });
    const drawLine = (si, yfn, fmt, area) => {
      const s = series[si], pts = s.values.map((v, i) => (v == null ? null : [px0 + slot * (i + 0.5), yfn(v)]));
      const segs = pts.filter(Boolean), c = chartColor(el, si);
      if (area && segs.length) out += `<path d="M${R2(segs[0][0])} ${R2(yfn(0))}${segs.map((p) => `L${R2(p[0])} ${R2(p[1])}`).join("")}L${R2(segs[segs.length - 1][0])} ${R2(yfn(0))}Z" fill="${c}" fill-opacity=".3"/>`;
      out += `<polyline points="${segs.map((p) => `${R2(p[0])},${R2(p[1])}`).join(" ")}" fill="none" stroke="${c}" stroke-width="2.5" stroke-linejoin="round"/>`;
      segs.forEach((p) => { out += `<circle cx="${R2(p[0])}" cy="${R2(p[1])}" r="3.5" fill="${c}"/>`; });
      if (labels) pts.forEach((p, i) => { if (p) out += T(p[0], p[1] - size * 0.8, chartFmt(s.values[i], fmt), { anchor: "middle", size: size * 0.85, fill: ink2 }); });
    };
    if (kind === "line" || kind === "area") series.forEach((_, si) => drawLine(si, vy, lfmt, kind === "area"));
    else {
      cats.forEach((_, i) => {
        let acc = 0;
        barIdx.forEach((si, bi) => {
          const v = val(si, i); if (v == null) return;
          const c = chartColor(el, si), vl = chartFmt(series[si].values[i], lfmt);
          if (stacked && horiz) {
            const v0 = acc, v1 = acc + Math.max(0, v); acc = v1;
            const y = py1 - slot * (i + 0.5) - gw / 2, x0 = vx(v0), x1 = vx(v1);
            out += `<rect x="${R2(x0)}" y="${R2(y)}" width="${R2(Math.max(0, x1 - x0))}" height="${R2(gw)}" fill="${c}"/>`;
            if (labels && v) out += T((x0 + x1) / 2, y + gw / 2, vl, { anchor: "middle", size: size * 0.85, fill: "#fff", bold: true });
          } else if (stacked) {
            const v0 = acc, v1 = acc + Math.max(0, v); acc = v1;
            const x = px0 + slot * (i + 0.5) - gw / 2, y = vy(v1), hh = vy(v0) - vy(v1);
            out += `<rect x="${R2(x)}" y="${R2(y)}" width="${R2(gw)}" height="${R2(Math.max(0, hh))}" fill="${c}"/>`;
            if (labels && v) out += T(x + gw / 2, y + hh / 2, vl, { anchor: "middle", size: size * 0.85, fill: "#fff", bold: true });
          } else if (horiz) {
            const bw = gw / nb, y = py1 - slot * (i + 0.5) - gw / 2 + bw * bi, x0 = vx(Math.min(0, v)), x1 = vx(Math.max(0, v));
            out += `<rect x="${R2(x0)}" y="${R2(y)}" width="${R2(x1 - x0)}" height="${R2(bw)}" fill="${c}"/>`;
            if (labels) out += T(x1 + 4, y + bw / 2, vl, { size: size * 0.85, fill: ink2 });
          } else {
            const bw = gw / nb, x = px0 + slot * (i + 0.5) - gw / 2 + bw * bi, y0 = vy(Math.max(0, v)), y1 = vy(Math.min(0, v));
            out += `<rect x="${R2(x)}" y="${R2(y0)}" width="${R2(bw)}" height="${R2(y1 - y0)}" fill="${c}"/>`;
            if (labels) out += T(x + bw / 2, y0 - size * 0.7, vl, { anchor: "middle", size: size * 0.85, fill: ink2 });
          }
        });
      });
      lineIdx.forEach((si) => drawLine(si, sec ? vy2 : vy, sec ? lfmt2 : lfmt, false));
    }
    return `<svg width="${w}" height="${h}" viewBox="0 0 ${w} ${h}" style="position:absolute;left:0;top:0">${out}</svg>`;
  }

  // ---------- 아이콘(icon) - 내장 아이콘(24×24 채움꼴, 층: fill = 아이콘 색 / on = 대비색). PPTX 는 custGeom 자유형(export_pptx.do_icon)
  const ICONS = {"check": {"ko": "확인 표시", "layers": [["M9 16.2L4.8 12l-1.4 1.4L9 19 21 7l-1.4-1.4z", "fill"]]}, "close": {"ko": "닫기 ×", "layers": [["M19 6.4L17.6 5 12 10.6 6.4 5 5 6.4 10.6 12 5 17.6 6.4 19 12 13.4 17.6 19 19 17.6 13.4 12z", "fill"]]}, "plus": {"ko": "더하기", "layers": [["M19 13h-6v6h-2v-6H5v-2h6V5h2v6h6z", "fill"]]}, "minus": {"ko": "빼기", "layers": [["M19 13H5v-2h14z", "fill"]]}, "arrowRight": {"ko": "오른쪽 화살", "layers": [["M4 11v2h12l-5.5 5.5 1.4 1.4L20 12l-8.1-7.9-1.4 1.4L16 11z", "fill"]]}, "arrowLeft": {"ko": "왼쪽 화살", "layers": [["M20 11v2H8l5.5 5.5-1.4 1.4L4 12l8.1-7.9 1.4 1.4L8 11z", "fill"]]}, "arrowUp": {"ko": "위 화살", "layers": [["M13 20h-2V8l-5.5 5.5-1.4-1.4L12 4l7.9 8.1-1.4 1.4L13 8z", "fill"]]}, "arrowDown": {"ko": "아래 화살", "layers": [["M11 4h2v12l5.5-5.5 1.4 1.4L12 20l-7.9-8.1 1.4-1.4L11 16z", "fill"]]}, "chevronRight": {"ko": "오른쪽 꺾쇠", "layers": [["M8.6 4.6L7.2 6l6 6-6 6 1.4 1.4L16 12z", "fill"]]}, "chevronLeft": {"ko": "왼쪽 꺾쇠", "layers": [["M15.4 4.6L16.8 6l-6 6 6 6-1.4 1.4L8 12z", "fill"]]}, "play": {"ko": "재생", "layers": [["M7 4l13 8-13 8z", "fill"]]}, "pause": {"ko": "일시정지", "layers": [["M6 4h4v16H6zM14 4h4v16h-4z", "fill"]]}, "stop": {"ko": "정지", "layers": [["M5 5h14v14H5z", "fill"]]}, "info": {"ko": "정보", "layers": [["M22 12C22 17.523 17.523 22 12 22C6.477 22 2 17.523 2 12C2 6.477 6.477 2 12 2C17.523 2 22 6.477 22 12Z", "fill"], ["M11 10h2v7h-2zM11 7h2v2h-2z", "on"]]}, "checkCircle": {"ko": "확인 원", "layers": [["M22 12C22 17.523 17.523 22 12 22C6.477 22 2 17.523 2 12C2 6.477 6.477 2 12 2C17.523 2 22 6.477 22 12Z", "fill"], ["M10 15.6l-3.3-3.3 1.4-1.4 1.9 1.9 5.5-5.5 1.4 1.4z", "on"]]}, "xCircle": {"ko": "취소 원", "layers": [["M22 12C22 17.523 17.523 22 12 22C6.477 22 2 17.523 2 12C2 6.477 6.477 2 12 2C17.523 2 22 6.477 22 12Z", "fill"], ["M15.5 7.1L12 10.6 8.5 7.1 7.1 8.5l3.5 3.5-3.5 3.5 1.4 1.4 3.5-3.5 3.5 3.5 1.4-1.4-3.5-3.5 3.5-3.5z", "on"]]}, "warning": {"ko": "경고", "layers": [["M12 2L1 21h22z", "fill"], ["M11 9h2v6h-2zM11 16.5h2v2h-2z", "on"]]}, "question": {"ko": "물음표", "layers": [["M22 12C22 17.523 17.523 22 12 22C6.477 22 2 17.523 2 12C2 6.477 6.477 2 12 2C17.523 2 22 6.477 22 12Z", "fill"], ["M11 16.5h2v2h-2zM12 6c-2.2 0-4 1.6-4 3.8h2c0-1 .9-1.8 2-1.8s2 .7 2 1.6c0 .8-.5 1.1-1.4 1.7-1 .7-1.6 1.3-1.6 2.9v.8h2v-.6c0-.9.3-1.2 1.2-1.8 1-.7 1.8-1.4 1.8-3 0-2.1-1.7-3.6-4-3.6z", "on"]]}, "home": {"ko": "집", "layers": [["M12 3l9 8h-3v9h-5v-6h-2v6H6v-9H3z", "fill"]]}, "user": {"ko": "사람", "layers": [["M16.5 8C16.5 10.48535 14.48535 12.5 12 12.5C9.51465 12.5 7.5 10.48535 7.5 8C7.5 5.51465 9.51465 3.5 12 3.5C14.48535 3.5 16.5 5.51465 16.5 8Z", "fill"], ["M4 21c0-4.4 3.6-7 8-7s8 2.6 8 7z", "fill"]]}, "users": {"ko": "사람들", "layers": [["M12.8 8C12.8 10.09874 11.09874 11.8 9 11.8C6.901260000000001 11.8 5.2 10.09874 5.2 8C5.2 5.901260000000001 6.901260000000001 4.2 9 4.2C11.09874 4.2 12.8 5.901260000000001 12.8 8Z", "fill"], ["M2 20c0-3.8 3-6.2 7-6.2s7 2.4 7 6.2z", "fill"], ["M20 8.5C20 10.1569 18.6569 11.5 17 11.5C15.3431 11.5 14 10.1569 14 8.5C14 6.8431 15.3431 5.5 17 5.5C18.6569 5.5 20 6.8431 20 8.5Z", "fill"], ["M15.5 13.2c3.7.2 6.5 2.5 6.5 6.8h-4.2c0-2.7-.8-4.9-2.3-6.8z", "fill"]]}, "mail": {"ko": "메일", "layers": [["M4 5L20 5C21.1046 5 22 5.8954 22 7L22 17C22 18.1046 21.1046 19 20 19L4 19C2.8954 19 2 18.1046 2 17L2 7C2 5.8954 2.8954 5 4 5Z", "fill"], ["M4 7.5l8 5.5 8-5.5V9.8l-8 5.4-8-5.4z", "on"]]}, "doc": {"ko": "문서", "layers": [["M6 2h8l5 5v15H6z", "fill"], ["M8 12h8v1.6H8zM8 15.5h8v1.6H8zM13 3.5V8h4.5z", "on"]]}, "folder": {"ko": "폴더", "layers": [["M2 5h7l2 2h11v13H2z", "fill"]]}, "calendar": {"ko": "달력", "layers": [["M5 4L19 4C20.1046 4 21 4.8954 21 6L21 19C21 20.1046 20.1046 21 19 21L5 21C3.8954 21 3 20.1046 3 19L3 6C3 4.8954 3.8954 4 5 4Z", "fill"], ["M3 9h18v1.5H3z", "on"], ["M7 2h2v4H7zM15 2h2v4h-2z", "fill"], ["M7 12h3v3H7zM11.5 12h3v3h-3zM16 12h3v3h-3z", "on"]]}, "clock": {"ko": "시계", "layers": [["M22 12C22 17.523 17.523 22 12 22C6.477 22 2 17.523 2 12C2 6.477 6.477 2 12 2C17.523 2 22 6.477 22 12Z", "fill"], ["M11 6h2v6.6l4 2.4-1 1.7-5-3z", "on"]]}, "pin": {"ko": "위치", "layers": [["M12 2c-4 0-7 3-7 7 0 5 7 13 7 13s7-8 7-13c0-4-3-7-7-7z", "fill"], ["M14.6 9C14.6 10.43598 13.43598 11.6 12 11.6C10.56402 11.6 9.4 10.43598 9.4 9C9.4 7.56402 10.56402 6.4 12 6.4C13.43598 6.4 14.6 7.56402 14.6 9Z", "on"]]}, "chat": {"ko": "말풍선", "layers": [["M3 4h18v12H8l-5 4z", "fill"]]}, "heart": {"ko": "하트", "layers": [["M12 21s-8-5.6-8-11.2C4 7 6 5 8.5 5c1.6 0 2.8.8 3.5 2 .7-1.2 1.9-2 3.5-2C18 5 20 7 20 9.8 20 15.4 12 21 12 21z", "fill"]]}, "bolt": {"ko": "번개", "layers": [["M13 2L4 14h6l-1 8 9-12h-6z", "fill"]]}, "search": {"ko": "찾기", "layers": [["M17 10C17 13.8661 13.8661 17 10 17C6.1339 17 3 13.8661 3 10C3 6.1339 6.1339 3 10 3C13.8661 3 17 6.1339 17 10Z", "fill"], ["M14.6 10C14.6 12.54058 12.54058 14.6 10 14.6C7.45942 14.6 5.4 12.54058 5.4 10C5.4 7.45942 7.45942 5.4 10 5.4C12.54058 5.4 14.6 7.45942 14.6 10Z", "on"], ["M14.5 15.9l1.4-1.4L21 19.6 19.6 21z", "fill"]]}, "star": {"ko": "별", "layers": [["M12 2.5l2.9 6 6.6.9-4.8 4.6 1.2 6.5L12 17.4 6.1 20.5l1.2-6.5L2.5 9.4l6.6-.9z", "fill"]]}, "flag": {"ko": "깃발", "layers": [["M5 2h2v20H5zM7 3h12l-3 4 3 4H7z", "fill"]]}, "gear": {"ko": "톱니", "layers": [["M12 2l1.8 2.6 3-.9 .9 3L20.3 8.5 19 11.3l1.3 2.8-2.6 1.8.3 3.1-3.1.3-1.5 2.7L12 20.5l-1.4 1.5-1.5-2.7-3.1-.3.3-3.1-2.6-1.8L5 11.3 3.7 8.5l2.6-1.8-.9-3 3 .9z", "fill"], ["M15.2 11.5C15.2 13.26736 13.76736 14.7 12 14.7C10.23264 14.7 8.8 13.26736 8.8 11.5C8.8 9.73264 10.23264 8.3 12 8.3C13.76736 8.3 15.2 9.73264 15.2 11.5Z", "on"]]}};
  const iconNames = () => Object.keys(ICONS).map((k) => [k, ICONS[k].ko]);
  function elIcon(el) {
    const ic = ICONS[el.icon] || ICONS.check, w = +el.w, h = +el.h, s = Math.min(w, h), ox = (w - s) / 2, oy = (h - s) / 2;
    const c1 = color(el.fill || "primary"), c2 = color(el.color || "white");
    return `<svg width="${w}" height="${h}" viewBox="0 0 ${w} ${h}" style="position:absolute;left:0;top:0"><g transform="translate(${R2(ox)} ${R2(oy)}) scale(${R2(s / 24)})">${ic.layers.map(([d, tone]) => `<path d="${d}" fill="${tone === "on" ? c2 : c1}"/>`).join("")}</g></svg>`;
  }

  /** 그림 프레임 효과(effect · effectLevel 1~3, 원본 파일은 그대로) - export_pptx.apply_effect 와 같은 수치. softEdge 는 가장자리 흐림(px), round 는 모서리 반경, frame 은 흰 테두리 두께, glow 는 빛 번짐 */
  const EFFECT_PX = { softEdge: [6, 12, 24], round: [8, 16, 32], frame: [3, 6, 10], glow: [8, 16, 24] };
  function effectPx(el) { const lv = Math.max(1, Math.min(3, +el.effectLevel || 2)); return (EFFECT_PX[el.effect] || [0, 0, 0])[lv - 1]; }
  function effectCss(el) {
    const e = el.effect, px = effectPx(el);
    if (e === "softEdge") return `-webkit-mask-image:linear-gradient(to right,transparent,#000 ${px}px,#000 calc(100% - ${px}px),transparent),linear-gradient(to bottom,transparent,#000 ${px}px,#000 calc(100% - ${px}px),transparent);-webkit-mask-composite:source-in;mask-image:linear-gradient(to right,transparent,#000 ${px}px,#000 calc(100% - ${px}px),transparent),linear-gradient(to bottom,transparent,#000 ${px}px,#000 calc(100% - ${px}px),transparent);mask-composite:intersect;`;
    if (e === "round") return `border-radius:${px}px;overflow:hidden;`;
    if (e === "circle") return "border-radius:50%;overflow:hidden;";
    if (e === "frame") return `border:${+el.frameWidth || px}px solid ${el.frameColor ? strokeCss(el.frameColor) : "#fff"};box-sizing:border-box;box-shadow:0 2px 6px rgba(0,0,0,.3);overflow:hidden;`;  // 액자 - 두께 frameWidth(기본 = 수준)·색 frameColor(기본 흰색)
    if (e === "glow") { const c = color(el.effectColor || "primary"); return `box-shadow:0 0 ${px}px ${Math.round(px / 2)}px ${c}99;`; }
    return "";
  }
  let LAZY = true;  // 그림을 보일 때 읽기(loading=lazy) - 그림 많은 덱에서 썸네일 수십 장이 한꺼번에 내려받다 끊기지 않게. 인쇄·발표자 보기는 setLazy(false)
  function setLazy(v) { LAZY = !!v; }
  const IMG_ATTR = () => (LAZY ? ' loading="lazy" decoding="async"' : ' decoding="sync"');
  /** 그림 테두리 border {c, w(pt), dash} → CSS(상자 안쪽 · 1pt = 4/3px · 기본 색 #333333) - page-render.js borderCss 와 같은 방식 · export_pptx.image_border 와 같은 값.
   *  없거나 액자(effect frame)면 "" - 액자가 이긴다 */
  /** 그림 테두리 선 모양(border.dash - LINE_DASHES 9가지 · 0.26.65) → CSS border-style. CSS 로 못 그리는 꼴은 가까운 것으로(점 무늬 dot · sysDot = dotted · 그 밖 무늬 = dashed · 모르는 값 = solid - 전과 같다) - 저장값 · PPTX prstDash 는 그대로.
   *  page-render.js borderCss 와 같은 규칙 */
  const imgBorderStyle = (d) => (d === "dot" || d === "sysDot" ? "dotted" : typeof d === "string" && d !== "solid" && Object.prototype.hasOwnProperty.call(LINE_DASHES, d) ? "dashed" : "solid");
  function imageBorderCss(el) {
    const b = el.border;
    if (!b || typeof b !== "object" || el.effect === "frame") return "";
    const w = typeof b.w === "number" && b.w > 0 ? Math.min(b.w, 20) : 1;
    return `box-sizing:border-box;border:${R2(w * 4 / 3)}px ${imgBorderStyle(b.dash)} ${strokeCss(b.c || "#333333", "#333333")};`;
  }
  function elImage(el) {
    const TONE = { gray: "grayscale(1)", blur: "blur(4px)", dim: "brightness(.5)", sepia: "sepia(.8)" };  // export_pptx.do_image 의 a:grayscl·a:blur·a:lum 과 같은 뜻
    const src = `${esc(root.RENDER_BASE || "/")}${esc(el.src)}`, op = (el.opacity != null && el.opacity !== 1 ? `opacity:${+el.opacity};` : "") + (TONE[el.tone] ? `filter:${TONE[el.tone]};` : "");
    const c = Array.isArray(el.crop) && el.crop.some((v) => v) ? el.crop.map((v) => Math.max(0, Math.min(0.95, +v || 0))) : null;
    const fx = effectCss(el) + imageBorderCss(el);  // 테두리는 효과 래퍼에 - 둥근 모양(round · circle)을 따라가고, 그림의 투명도 · 톤(op)이 테두리에 먹지 않는다(PPTX a:ln 과 같다)
    const wrap = (inner) => (fx ? `<div class="rs-fx" style="position:absolute;inset:0;${fx}">${inner}</div>` : inner);
    const alt = esc(el.alt || "");
    if (!c) return wrap(`<img class="rs-img" src="${src}" alt="${alt}" draggable="false"${IMG_ATTR()}${op ? ` style="${op}"` : ""}>`);
    const [l, t, r, b] = c, W = el.w / Math.max(0.05, 1 - l - r), H = el.h / Math.max(0.05, 1 - t - b);  // 자르기 - 원본을 키워 상자 밖은 감춘다(PowerPoint crop 과 같은 뜻, 비율은 상자 비율)
    return wrap(`<div style="position:absolute;inset:0;overflow:hidden;${op}"><img class="rs-img" src="${src}" alt="${alt}" draggable="false"${IMG_ATTR()} style="position:absolute;left:${R2(-l * W)}px;top:${R2(-t * H)}px;width:${R2(W)}px;height:${R2(H)}px;object-fit:fill"></div>`);
  }

  /** 선·화살표: 요소 상자(x,y,w,h) 기준 SVG. 화살 머리 = 선 두께 × 5 (PPT 'lg') */
  function lineSvg(el, ox, oy) {
    const x1 = el.x1 - ox, y1 = el.y1 - oy, x2 = el.x2 - ox, y2 = el.y2 - oy;
    const w = +el.width || 2, c = strokeCss(el.color || "on-surface");
    const head = el.head || (el.type === "arrow" ? "end" : "none");
    const hl = w * 5, hw = w * 5;
    const len = Math.hypot(x2 - x1, y2 - y1) || 1, ux = (x2 - x1) / len, uy = (y2 - y1) / len;
    let ax = x1, ay = y1, bx = x2, by = y2, polys = "";
    const tri = (tx, ty, dx, dy) => {
      const bx0 = tx - dx * hl, by0 = ty - dy * hl, nx = -dy * hw / 2, ny = dx * hw / 2;
      return `<polygon points="${tx},${ty} ${bx0 + nx},${by0 + ny} ${bx0 - nx},${by0 - ny}" fill="${c}"/>`;
    };
    if (head === "end" || head === "both") { bx = x2 - ux * hl * 0.9; by = y2 - uy * hl * 0.9; polys += tri(x2, y2, ux, uy); }
    if (head === "start" || head === "both") { ax = x1 + ux * hl * 0.9; ay = y1 + uy * hl * 0.9; polys += tri(x1, y1, -ux, -uy); }
    const dash = dashArray(el.dash, w) ? `stroke-dasharray="${dashArray(el.dash, w)}"` : "";
    return `<line x1="${ax}" y1="${ay}" x2="${bx}" y2="${by}" stroke="${c}" stroke-width="${w}" ${dash}/>${polys}`;
  }
  /** 화살촉 종류 · 크기(a:headEnd · a:tailEnd type · w · len) - 크기 배수(굵기 × k - lg 5 = 옛 삼각 머리 크기). common.ARROW_TYPES · ARROW_SIZES 와 같다 */
  const ARROW_TYPES = ["none", "triangle", "arrow", "stealth", "diamond", "oval"], ARROW_SIZES = { sm: 2, med: 3, lg: 5 };
  /** 한 끝의 화살촉 {type, size} | null - arrowStart · arrowEnd({type, size?}) 가 있으면 그것, 없으면 옛 head(삼각 · 크게) */
  function arrowOf(el, end) {
    const o = el[end === "start" ? "arrowStart" : "arrowEnd"];
    if (o && typeof o === "object") return ARROW_TYPES.includes(o.type) && o.type !== "none" ? { type: o.type, size: o.size in ARROW_SIZES ? o.size : "med" } : null;
    const head = el.head || (el.type === "arrow" ? "end" : "none");
    return head === "both" || head === end ? { type: "triangle", size: "lg" } : null;
  }
  /** 선 경로(route: elbow · elbowV 꺾인 연결선 · curved · curvedV 굽은 연결선 - 꺾임 50% · V = 세로 먼저) → 점들(꺾임) 또는 3차 곡선 조각 */
  function routeGeom(route, x1, y1, x2, y2) {
    const v = /V$/.test(route), xm = (x1 + x2) / 2, ym = (y1 + y2) / 2;
    if (/^elbow/.test(route)) return { pts: v ? [[x1, y1], [x1, ym], [x2, ym], [x2, y2]] : [[x1, y1], [xm, y1], [xm, y2], [x2, y2]] };
    if (/^curved/.test(route)) return { cubic: v ? [[x1, y1], [x1, (y1 + ym) / 2], [x1 + (x2 - x1) / 4, ym], [xm, ym], [x1 + (3 * (x2 - x1)) / 4, ym], [x2, (ym + y2) / 2], [x2, y2]]
      : [[x1, y1], [(x1 + xm) / 2, y1], [xm, y1 + (y2 - y1) / 4], [xm, ym], [xm, y1 + (3 * (y2 - y1)) / 4], [(xm + x2) / 2, y2], [x2, y2]] };
    return { pts: [[x1, y1], [x2, y2]] };
  }
  /** 새 선(종류 route · 화살촉 arrowStart/arrowEnd 중 하나라도 있을 때) - 경로 + 화살촉. 옛 선은 lineSvg 그대로(바이트 같음) */
  function lineSvg2(el, ox, oy) {
    const x1 = el.x1 - ox, y1 = el.y1 - oy, x2 = el.x2 - ox, y2 = el.y2 - oy, w = +el.width || 2, c = strokeCss(el.color || "on-surface");
    const g = routeGeom(el.route, x1, y1, x2, y2), P = (g.pts || g.cubic).map((q) => q.slice());
    const dirAt = (end) => {  // 끝 쪽 접선(바깥 방향 단위 벡터) - 길이 0 인 조각은 건너뛴다
      const seq = end === "end" ? P.slice().reverse() : P, [tx, ty] = seq[0];
      for (let i = 1; i < seq.length; i++) { const dx = tx - seq[i][0], dy = ty - seq[i][1], l = Math.hypot(dx, dy); if (l > 1e-6) return [dx / l, dy / l]; }
      return end === "end" ? [1, 0] : [-1, 0];
    };
    let marks = "";
    for (const end of ["start", "end"]) {
      const a = arrowOf(el, end); if (!a) continue;
      const k = ARROW_SIZES[a.size], hl = w * k, hw = w * k, [ux, uy] = dirAt(end), i = end === "end" ? P.length - 1 : 0, [tx, ty] = P[i], nx = -uy * hw / 2, ny = ux * hw / 2;
      const pt = (d, n) => `${R2(tx - ux * d + nx * n)},${R2(ty - uy * d + ny * n)}`;
      let cut = 0;
      if (a.type === "triangle") { marks += `<polygon points="${pt(0, 0)} ${pt(hl, 1)} ${pt(hl, -1)}" fill="${c}"/>`; cut = hl * 0.9; }
      else if (a.type === "stealth") { marks += `<polygon points="${pt(0, 0)} ${pt(hl, 1)} ${pt(hl * 0.6, 0)} ${pt(hl, -1)}" fill="${c}"/>`; cut = hl * 0.55; }
      else if (a.type === "arrow") { marks += `<polyline points="${pt(hl, 1)} ${pt(0, 0)} ${pt(hl, -1)}" fill="none" stroke="${c}" stroke-width="${w}" stroke-linejoin="miter"/>`; cut = w / 2; }
      else if (a.type === "diamond") marks += `<polygon points="${pt(-hl / 2, 0)} ${pt(0, 1)} ${pt(hl / 2, 0)} ${pt(0, -1)}" fill="${c}"/>`;
      else if (a.type === "oval") marks += `<ellipse cx="${R2(tx)}" cy="${R2(ty)}" rx="${R2(hl / 2)}" ry="${R2(hw / 2)}" transform="rotate(${R2(Math.atan2(uy, ux) * 180 / Math.PI)} ${R2(tx)} ${R2(ty)})" fill="${c}"/>`;
      P[i] = [tx - ux * cut, ty - uy * cut];  // 선 끝을 화살촉 안쪽까지만(촉 끝이 선 굵기로 뭉개지지 않게)
    }
    const d = g.cubic ? `M${R2(P[0][0])} ${R2(P[0][1])}C${P.slice(1, 4).map((q) => `${R2(q[0])} ${R2(q[1])}`).join(" ")}C${P.slice(4).map((q) => `${R2(q[0])} ${R2(q[1])}`).join(" ")}`
      : "M" + P.map((q) => `${R2(q[0])} ${R2(q[1])}`).join("L");
    const da = dashArray(el.dash, w);
    return `<path d="${d}" fill="none" stroke="${c}" stroke-width="${w}" stroke-linejoin="round"${da ? ` stroke-dasharray="${da}"` : ""}/>${marks}`;
  }
  const isNewLine = (el) => !!(el.route || el.arrowStart || el.arrowEnd);
  function elLine(el) {
    const m = 20; // 화살 머리가 상자 밖으로 나가도 보이게
    return `<svg class="rs-svg" style="left:${-m}px;top:${-m}px" width="${Math.max(1, el.w) + 2 * m}" height="${Math.max(1, el.h) + 2 * m}">${(isNewLine(el) ? lineSvg2 : lineSvg)(el, el.x - m, el.y - m)}</svg>`;
  }

  /** 곡선(꺾은선 근사): points = 요소 상자 기준 [[x,y],…], head = end/none - 화살 머리는 마지막 선분 방향 */
  function elCurve(el) {
    const m = 20, pts = el.points || [], w = +el.width || 2, c = strokeCss(el.color || "on-surface");
    const dash = dashArray(el.dash, w) ? `stroke-dasharray="${dashArray(el.dash, w)}"` : "";
    if (pts.length < 2) return "";
    const P = pts.map(([x, y]) => [x + m, y + m]);
    let polys = "";
    if ((el.head || "end") !== "none") {
      const [ax, ay] = P[P.length - 2], [bx, by] = P[P.length - 1];
      const len = Math.hypot(bx - ax, by - ay) || 1, ux = (bx - ax) / len, uy = (by - ay) / len, hl = w * 5, hw = w * 5;
      const b0x = bx - ux * hl, b0y = by - uy * hl, nx = -uy * hw / 2, ny = ux * hw / 2;
      polys = `<polygon points="${bx},${by} ${b0x + nx},${b0y + ny} ${b0x - nx},${b0y - ny}" fill="${c}"/>`;
      P[P.length - 1] = [bx - ux * hl * 0.9, by - uy * hl * 0.9];
    }
    return `<svg class="rs-svg" style="left:${-m}px;top:${-m}px" width="${Math.max(1, el.w) + 2 * m}" height="${Math.max(1, el.h) + 2 * m}">` +
      `<polyline points="${P.map((q) => q.join(",")).join(" ")}" fill="none" stroke="${c}" stroke-width="${w}" stroke-linejoin="round" ${dash}/>${polys}</svg>`;
  }

  /** 표 merge → {span: Map("r,c" → [rows, cols]), skip: Set("r,c")} (common.table_merges 와 같은 규칙) */
  function tableMerges(el, nr, nc) {
    const span = new Map(), skip = new Set();
    for (const m of el.merge || []) {
      if (!Array.isArray(m) || m.length < 4) continue;
      let [r, c, rs, cs] = m.map((v) => parseInt(v, 10));
      if ([r, c, rs, cs].some((v) => isNaN(v)) || r < 0 || c < 0 || r >= nr || c >= nc) continue;
      rs = Math.max(1, Math.min(rs, nr - r)); cs = Math.max(1, Math.min(cs, nc - c));
      if (rs === 1 && cs === 1) continue;
      const cells = []; for (let i = 0; i < rs; i++) for (let j = 0; j < cs; j++) cells.push(`${r + i},${c + j}`);
      if (cells.some((k) => skip.has(k) || span.has(k))) continue;
      span.set(`${r},${c}`, [rs, cs]); cells.slice(1).forEach((k) => skip.add(k));
    }
    return { span, skip };
  }
  function elTable(el, page) {
    const { g, mg, E } = tableEdges(el);
    let html = "", y = 0;
    const size = g.size, VJ = { top: "flex-start", middle: "center", bottom: "flex-end" }, SIDE = { T: "top", B: "bottom", L: "left", R: "right" };
    // 맞닿은 변은 한 번만 그린다(resolveEdges 의 이긴 값) - 위·왼쪽 칸이 제 B·R 로 그리고 맞은편 칸의 T·L 은 그리지 않는다(PowerPoint 와 같은 모습 · 두 겹 없음).
    // 합친 칸의 B·R 이 여러 토막으로 값이 갈리면(이웃 칸마다 다른 선) 그 칸은 그 변을 그리지 않고 맞은편 칸들이 제 T·L 로 토막마다 그린다.
    const nr = g.cells.length, nc = g.colW.length, J = JSON.stringify;
    const hSeg = (i, j) => (i === 0 ? E[0][j].T : i === nr ? E[nr - 1][j].B : E[i - 1][j].B || E[i][j].T);
    const vSeg = (i, j) => (j === 0 ? E[i][0].L : j === nc ? E[i][nc - 1].R : E[i][j - 1].R || E[i][j].L);
    const pick = (segs) => segs.every((v) => J(v || null) === J(segs[0] || null)) ? segs[0] || null : segs.filter(Boolean).reduce((a, v) => (!a || (+v[1] || 0) > (+a[1] || 0) ? v : a), null);
    const drawn = new Set(), sides = new Map();
    for (let i = 0; i < nr; i++) for (let j = 0; j < nc; j++) {
      if (mg.skip.has(`${i},${j}`)) continue;
      const [rs, cs] = mg.span.get(`${i},${j}`) || [1, 1], d = {};
      const bs = []; for (let q = j; q < j + cs; q++) bs.push(hSeg(i + rs, q));
      if (bs.every((v) => J(v || null) === J(bs[0] || null))) { d.B = bs[0] || null; for (let q = j; q < j + cs; q++) drawn.add(`h${i + rs},${q}`); }
      const rsg = []; for (let q = i; q < i + rs; q++) rsg.push(vSeg(q, j + cs));
      if (rsg.every((v) => J(v || null) === J(rsg[0] || null))) { d.R = rsg[0] || null; for (let q = i; q < i + rs; q++) drawn.add(`v${q},${j + cs}`); }
      sides.set(`${i},${j}`, d);
    }
    for (const [k, d] of sides) {
      const [i, j] = k.split(",").map(Number), [rs, cs] = mg.span.get(k) || [1, 1];
      const ts = []; for (let q = j; q < j + cs; q++) if (!drawn.has(`h${i},${q}`)) ts.push(hSeg(i, q));
      const ls = []; for (let q = i; q < i + rs; q++) if (!drawn.has(`v${q},${j}`)) ls.push(vSeg(q, j));
      d.T = ts.length ? pick(ts) : null; d.L = ls.length ? pick(ls) : null;
    }
    g.cells.forEach((row, i) => {
      let x = 0;
      row.forEach((c, j) => {
        const cs = +c.size || size, pad = c.pad != null ? padOf({ pad: c.pad }) : [0, 14, 0, 14];
        const sp = mg.span.get(`${i},${j}`);
        if (mg.skip.has(`${i},${j}`)) { x += g.colW[j]; return; }  // 병합에 덮인 셀
        const w = sp ? g.colW.slice(j, j + sp[1]).reduce((a, b) => a + b, 0) : g.colW[j], h = sp ? g.rowH.slice(i, i + sp[0]).reduce((a, b) => a + b, 0) : g.rowH[i];
        const sd = sides.get(`${i},${j}`), side = (k) => { const v = sd[k]; return v ? `border-${SIDE[k]}:${v[1]}px ${cssDash(v)} ${strokeCss(v[0])};` : ""; };
        const bb = side("T") + side("B") + side("L") + side("R");  // 해소된 변(resolveEdges) - 기본 = 본문 행 아래 선(rule), 셀별 bd 가 덮어씀(export_pptx.do_table 과 같다)
        html += `<div class="rs-cell" style="left:${x}px;top:${y}px;width:${w}px;height:${h}px;${c.fill ? `background:${strokeCss(c.fill)};` : ""}${bb}justify-content:${HJUST[c.align] || "flex-start"};align-items:${VJ[c.valign] || "center"};padding:${pad[0]}px ${pad[1]}px ${pad[2]}px ${pad[3]}px;font-family:${fontOf(c.face, c.font)};font-size:${cs}px;line-height:${cs * 1.4}px;text-align:${c.align}${c.italic ? ";font-style:italic" : ""}">` +
          `<div class="rs-ct" style="position:relative;top:${shift(shiftRole(c.face, c.font), cs, 1.4)}px">${spanRuns(c.text, page, color(c.color), c.bold) || "&#8203;"}</div></div>`;
        x += g.colW[j];
      });
      y += g.rowH[i];
    });
    for (const co of g.callouts) {
      const lx = co.tx + 4 - el.x, ly = co.cy - el.y;
      html += `<div class="rs-cell" style="left:${lx}px;top:${ly - 1}px;width:${co.x - co.tx - 4}px;height:2px;background:${color(co.line)}"></div>`;
      const box = { type: "text", x: 0, y: 0, w: co.w, h: co.h, text: co.text, size, lineHeight: 1.5, fill: co.fill, color: co.color, radius: "r-s", pad: [6, 14, 6, 14], valign: "middle" };
      html += `<div class="rs-cell" style="left:${co.x - el.x}px;top:${co.y - el.y}px;width:${co.w}px;height:${co.h}px;display:block">${elBox(box, page)}</div>`;
    }
    return html;
  }

  /** plan: 실행계획 원문(고정폭) + [[강조]] - 배경·글자색·굵게만(폭 불변) */
  function elPlan(el) {
    const size = +el.size || 14, lh = +(el.lineHeight || 1.5), L = size * lh;
    const [pt, pr, pb, pl] = padOf(el, [16, 18, 16, 18]);
    const base = color(el.color || "on-surface");
    const body = String(el.text || "").split("\n").map((ln) => planRuns(ln).map(([t, role]) => {
      if (!role) return `<span style="color:${base}">${esc(t)}</span>`;
      const [bg, fg] = HL_ROLE[role] || HL_ROLE.warn;
      return `<span style="background:${color(bg)};color:${color(fg)};font-weight:700">${esc(t)}</span>`;
    }).join("")).map((h) => `<div class="rs-p rs-pre" style="position:relative;top:${shift("mono", size, lh)}px;line-height:${L}px;height:${L}px">${h || "&#8203;"}</div>`).join("");
    return `<div class="rs-box" style="${boxStyle({ ...el, fill: el.fill || "surface-container", radius: el.radius == null ? "r-m" : el.radius }, "rect")}padding:${pt}px ${pr}px ${pb}px ${pl}px;justify-content:flex-start;font-family:${font("mono")};font-size:${size}px">${body}</div>`;
  }

  /** code: DBeaver 라이트 - 줄 번호 여백 + 강조 줄 면 + 역할별 색·굵게·기울임 (export_pptx.do_code 와 같은 배치) */
  function elCode(el) {
    const size = +el.size || 15, lh = +(el.lineHeight || 1.6), L = size * lh, gw = el.lineNo === false ? 0 : el.gutterW || CODE_GUTTER_W;
    const r = radius(el.radius == null ? "r-m" : el.radius, el.w, el.h);
    const lines = codeLines(el);
    let html = `<div class="rs-code" style="border-radius:${r}px;background:${color("code-bg")};box-shadow:inset 0 0 0 1px ${color("surface-container-high")};font-family:${font("mono")};font-size:${size}px">`;
    if (gw) html += `<div class="rs-abs" style="left:0;top:0;width:${gw}px;height:100%;background:${color("code-gutter-bg")}"></div>`;
    const sh = shift("mono", size, lh);
    lines.forEach((ln, i) => {
      const top = CODE_PAD_Y + i * L;
      if (ln.focus) html += `<div class="rs-abs" style="left:${gw}px;top:${top}px;right:0;height:${L}px;background:${color("code-focus")}"></div>`;
      const gc = ln.focus ? color("on-surface") : color("code-gutter");
      if (gw) html += `<div class="rs-abs rs-pre" style="left:0;top:${top + sh}px;width:${gw - 12}px;height:${L}px;line-height:${L}px;text-align:right;color:${gc};font-weight:${ln.focus ? 700 : 400}">${esc(ln.n)}</div>`;
      const body = ln.runs.map(([t, role]) => {
        const [c, b, it] = codeStyle(role);
        return `<span style="color:${color(c)};font-weight:${b ? 700 : 400};font-style:${it ? "italic" : "normal"}">${esc(t)}</span>`;
      }).join("");
      html += `<div class="rs-abs rs-pre" style="left:${gw + 14}px;top:${top + sh}px;right:0;height:${L}px;line-height:${L}px">${body || "&#8203;"}</div>`;
    });
    return html + "</div>";
  }

  function elBullets(el, page) {
    const size = +el.size || 20, sub = +el.subSize || 17, lh = +(el.lineHeight || 1.55);
    const [pt, pr, pb, pl] = padOf(el), P = paraSpec(el);  // 문단 앞 간격(spaceBefore) · 왼쪽 들여쓰기(indentLeft - 모든 수준의 글 시작에 더함). 뒤 간격은 gap · subGap
    const BR = bulletRows(el), LH = levelHangs(BR, size, sub);
    const rows = BR.map(([t, lvl, after, num], ri) => {  // ri = 0 첫 문단은 앞 간격 0(PowerPoint 와 같다)
      const [glyph, marL0, hang0] = BULLET_LVL[lvl], sz = lvl ? sub : size, none = num && (num.kind === "none" || num.kind === "off"), hang = num && num.kind === "none" ? 0 : LH[lvl], marL = num && num.kind === "off" ? P.marL : marL0 - hang0 + hang + P.marL;  // off(항목 bullet:false) = 목록 왼쪽 끝(marL 0 · indent 0 + indentLeft - PowerPoint 가 글머리를 끈 문단 실측)
      const base = color(lvl ? el.subColor || "on-surface-variant" : el.color || "on-surface");
      const sym = num && num.kind === "symbol";
      const bc = num && !sym ? base : color(lvl ? el.subColor || "on-surface-variant" : el.dot || "primary");  // 번호는 글 색(PowerPoint 자동 번호 기본), 기호는 글머리 색
      const pct = num ? (sym && BULLET_HEAVY.includes(num.label) ? 60 : 100) : BULLET_HEAVY.includes(glyph) ? 60 : 100;
      const L = sz * lh;  // 글머리는 첫 줄 상자(높이 L)의 세로 가운데 - 글자 기준선에 두면 작은 ● 가 아래로 처진다. 글은 marL 에서 시작(내어쓰기 = 여백)
      const bu = none ? "" : `<span class="rs-bu" style="left:${marL - hang}px;width:${hang}px;height:${L}px;font-size:${pct}%;color:${bc}">${num ? esc(num.label) : glyph}</span>`;
      return `<div class="rs-p" style="position:relative;top:${shift("body", sz, lh)}px;font-size:${sz}px;line-height:${L}px;padding-left:${marL}px;padding-bottom:${after}px${P.before && ri ? `;margin-top:${P.before}px` : ""}">${bu}${spanRuns(t, page, base, false)}</div>`;
    }).join("");
    return `<div class="rs-box" style="padding:${pt}px ${pr}px ${pb}px ${pl}px;justify-content:${JUST[el.valign || "top"]};font-family:${fontOf(el.face, "body")}">${rows}</div>`;
  }

  function lineBox(el) {
    // 선 요소의 x,y,w,h 를 끝점에서 다시 계산(편집 중 어긋남 방지)
    if (el.x1 == null) return el;
    return { ...el, x: Math.min(el.x1, el.x2), y: Math.min(el.y1, el.y2), w: Math.abs(el.x2 - el.x1), h: Math.abs(el.y2 - el.y1) };
  }

  const isLineType = (t) => t === "line" || t === "arrow" || t === "curve";
  /** 그림자 - true 면 기본(blur 6 · dx 2 · dy 3 · 검정 30%), 객체면 {blur, dx, dy, color, alpha}. export_pptx.apply_shadow 와 같은 기본값 */
  const SHADOW_DEF = { blur: 6, dx: 2, dy: 3, color: "#000000", alpha: 0.3 };
  function shadowSpec(v) { const o = typeof v === "object" && v ? v : {}; const s = { ...SHADOW_DEF, ...o }; s.color = color(s.color) || "#000000"; return s; }
  function shadowCss(v) { const s = shadowSpec(v); const h = s.color.replace("#", ""), r = parseInt(h.slice(0, 2), 16), g = parseInt(h.slice(2, 4), 16), b = parseInt(h.slice(4, 6), 16); return `;filter:drop-shadow(${s.dx}px ${s.dy}px ${s.blur / 2}px rgba(${r},${g},${b},${s.alpha}))`; }
  function renderElement(el0, page) {
    const el = (el0.type === "line" || el0.type === "arrow") ? lineBox(el0) : el0;
    let inner = "";
    switch (el.type) {
      case "rect": case "ellipse": case "pill": case "text": inner = elBox(el, page); break;
      case "image": inner = elImage(el); break;
      case "shape": inner = elShape(el, page); break;
      case "chart": inner = elChart(el, page); break;
      case "icon": inner = elIcon(el); break;
      case "group": inner = (el.children || []).map((c) => renderElement(c, page)).join(""); break;  // 자식은 묶음 상자 기준 좌표 - 묶음의 회전·뒤집기가 함께 적용된다
      case "line": case "arrow": inner = elLine(el); break;
      case "curve": inner = elCurve(el); break;
      case "table": case "plan-table": case "table-obj": inner = elTable(el, page); break;
      case "code": inner = elCode(el); break;
      case "plan": inner = elPlan(el); break;
      case "bullets": inner = elBullets(el, page); break;
      default: inner = `<div class="rs-box" style="outline:1px dashed red">? ${esc(el.type)}</div>`;
    }
    const fl = []; if (el.shadow && !isLineType(el.type)) fl.push(shadowCss(el.shadow).replace(";filter:", ""));
    if (el.type === "shape" && el.effect === "glow") { const px = effectPx(el), c = color(el.effectColor || "primary"); fl.push(`drop-shadow(0 0 ${Math.round(px / 2)}px ${c}) drop-shadow(0 0 ${Math.round(px / 2)}px ${c}99)`); }  // 도형(경로)은 상자가 아니라 경로를 따라 빛나게
    let sh = fl.length ? `;filter:${fl.join(" ")}` : "";
    if (el.type === "shape" && el.effect === "softEdge") { const px = effectPx(el); sh += `;-webkit-mask-image:linear-gradient(to right,transparent,#000 ${px}px,#000 calc(100% - ${px}px),transparent),linear-gradient(to bottom,transparent,#000 ${px}px,#000 calc(100% - ${px}px),transparent);-webkit-mask-composite:source-in;mask-image:linear-gradient(to right,transparent,#000 ${px}px,#000 calc(100% - ${px}px),transparent),linear-gradient(to bottom,transparent,#000 ${px}px,#000 calc(100% - ${px}px),transparent);mask-composite:intersect`; }
    const xf = !isLineType(el.type) && (el.rot || el.flipH || el.flipV) ? `;transform:${el.rot ? `rotate(${+el.rot}deg) ` : ""}${el.flipH ? "scaleX(-1) " : ""}${el.flipV ? "scaleY(-1)" : ""};transform-origin:center center` : "";  // PPT 처럼 중심 기준 - 뒤집은 뒤 회전
    return `<div class="rs-el" data-id="${esc(el.id)}" data-type="${esc(el.type)}"${el.flipH && !isLineType(el.type) ? ' data-fliph="1"' : ""} style="left:${el.x}px;top:${el.y}px;width:${el.w}px;height:${el.h}px${xf}${sh}"${el.link ? ` data-link="${esc(String(el.link))}"` : ""}>${inner}</div>`;  // 좌우 뒤집기는 글은 읽히게(PowerPoint 와 같다) - css 의 [data-fliph] .rs-box
  }

  function sorted(els) {
    return (els || []).map((e, i) => [e, i]).sort((a, b) => ((a[0].z || 0) - (b[0].z || 0)) || (a[1] - b[1])).map((x) => x[0]);
  }

  /** 슬라이드 배경(bg) → {kind: solid|gradient|image, …} (common.bg_spec 과 같은 규칙 - check_parity).
      글자(토큰 · #RRGGBB) = 전과 같은 단색 · 객체 = 도형 채우기(fillSpec - {color, alpha} · {gradient}) 또는 {image: assetRoot 기준 경로}(채우기 cover · 밑색 surface). 모르는 값은 surface */
  function bgSpec(v) {
    if (!v || typeof v === "string") return { kind: "solid", color: color(v || "surface"), alpha: 1 };
    if (typeof v === "object" && !Array.isArray(v) && typeof v.image === "string" && v.image.trim()) return { kind: "image", src: v.image.trim() };
    return fillSpec(v) || { kind: "solid", color: color("surface"), alpha: 1 };
  }
  /** 슬라이드 배경 CSS(background 값) - 글자 bg 는 전과 같은 #RRGGBB, 그림은 밑색 위에 cover */
  function bgCss(v) {
    if (!v || typeof v === "string") return color(v || "surface");
    const b = bgSpec(v);
    if (b.kind === "image") return `${color("surface")} url('${esc(`${root.RENDER_BASE || "/"}${b.src}`).replace(/'/g, "%27")}') center / cover no-repeat`;
    return b.kind === "solid" ? rgba(b.color, b.alpha) : fillCss(v);
  }

  /** 슬라이드 → HTML 문자열 (1280×720, 축소는 호출자가 transform 으로) */
  function renderSlide(slide, page) {
    const bg = bgCss(slide.bg);
    FO = presetFonts(slide.fontPreset || DECK_FP);
    return `<div class="rs-slide" style="background:${bg}${FO ? `;font-family:${font("body")}` : ""}">${sorted(slide.elements).map((e) => renderElement(e, page)).join("")}</div>`;
  }

  /** 렌더러용 CSS (토큰 → CSS 변수 포함) */
  function css() {
    const vars = T ? Object.keys(T.colors).map((k) => `--${k}:${color(k)};`).join("") : "";
    return `:root{${vars}}
.rs-slide{position:relative;width:1280px;height:720px;overflow:hidden;font-family:${font("body")};color:${color("on-surface")};-webkit-font-smoothing:antialiased;text-rendering:geometricPrecision;font-kerning:none;font-variant-ligatures:none}
.rs-el{position:absolute;box-sizing:border-box}.rs-el[data-fliph] .rs-box{transform:scaleX(-1)}
.rs-box{position:absolute;inset:0;box-sizing:border-box;display:flex;flex-direction:column;overflow:visible}
.rs-p{white-space:pre-wrap;word-break:keep-all;overflow-wrap:break-word;margin:0;flex:none}
.rs-nw{display:flex;white-space:pre;align-items:center}
.rs-pre{white-space:pre}
.rs-code{position:absolute;inset:0;overflow:hidden}
.rs-abs{position:absolute;box-sizing:border-box}
.rs-bu{position:absolute;top:0;display:flex;align-items:center;justify-content:flex-start;text-indent:0;line-height:1;white-space:nowrap}
.rs-img{position:absolute;inset:0;width:100%;height:100%;display:block;user-select:none}
.rs-svg{position:absolute;overflow:visible;pointer-events:none}
.rs-cell{position:absolute;box-sizing:border-box;display:flex;align-items:center;padding:0 14px;overflow:visible}
.rs-cell>.rs-ct{white-space:pre-wrap;word-break:keep-all;flex:1}`;
  }

  const api = { setLazy, setDeckFonts, presetFonts, fontRole, fontFace, fontNames, setTokens, setLangs, langOf, color, colorAlpha, fillSpec, fillCss, radius, runs, plain, markEsc, markUnesc, markJoin, markWrap, markItalic, hlSQL, hlPython, codeLines, planRuns, tableGrid, tableMerges, resolveEdges, tableEdges, chartAxis, chartData, chartFmt, comboLines, chartKinds: CHART_KINDS, elChart, tableToObj, objToTable, iconNames, bulletRows, bulletNum, numHang, levelHangs, markerNum, numLabel, paraSpec, BULLET_LVL, bgSpec, bgCss, LINE_DASHES, ARROW_TYPES, ARROW_SIZES, arrowOf, routeGeom, shapePath, shapeNames, shapeRect, strokeCss, renderElement, renderSlide, css, esc, lineBox };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  root.Render = api;
})(typeof window !== "undefined" ? window : globalThis);
