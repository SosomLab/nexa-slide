/* nexa-rich.js - 서식 있는 HTML(Word · 웹 · 이 편집기) ↔ 페이지 문서 블록 (0.25.202)
 *
 *   NexaRich.fromHtml(html, opts)  → {blocks, rich, own} | null
 *       Word·웹에서 복사한 HTML 을 페이지 블록으로 - 제목(h1~h3 · MsoTitle · MsoQuote · MsoCaption) · 목록(ul/ol · Word 의 mso-list) ·
 *       글자 서식(굵게 · 기울임 · 밑줄 · 취소선 · 위/아래 첨자 · 색 · 형광 · 글꼴 · 크기 · 링크) · 문단(맞춤 · 들여쓰기 · 음영) ·
 *       표(병합 · 열 너비 · 칸 채움 · 세로 맞춤 · 머리글 행) · 그림(src 는 그대로 - 부르는 쪽이 올린 뒤 mapImages 로 바꾼다).
 *       가장 많이 쓴 글꼴·크기(원본 문서의 기본값)는 빼서 이 문서의 스타일을 따르게 한다. 제목 문단의 크기·글꼴·굵게도 스타일에 맡긴다.
 *       이 편집기가 복사한 HTML(data-nexa-page)은 블록 그대로(id 만 새로) - own = true.
 *       rich = 글만으로 붙일 때와 달라지는 것(서식 · 목록 · 표 · 그림 · 문단 속성)이 있다. false 면 부르는 쪽은 글 붙여넣기로 가도 된다.
 *       opts: id(prefix) → 새 id("b" 본문 블록 · "p" 칸 문단 · "t" · "r" · "c") · flat(표를 문단으로 · 그림 블록을 글자처럼 - 표 칸 · 글 상자 안) · base(지금 문서의 그림 주소 앞부분)
 *   NexaRich.toHtml(blocks, opts)   → Word·웹에 붙일 HTML(제목 · 목록 · 서식 · 표 · 그림) + 이 편집기로 되돌릴 블록 JSON(data-nexa-page)
 *       opts: asset(src) → 그림 주소(절대) · color(토큰) → CSS 색 · font(글꼴 값) → CSS 글꼴 · base(그림 상대 주소의 앞부분 - 다른 문서에 붙일 때 절대 주소로)
 *   NexaRich.toPlain(blocks)        → 글(문단 = 줄 · 표 = 탭 구분)
 *   NexaRich.imageSrcs(blocks)      → 블록 안 그림 src 목록(중복 없이)
 *   NexaRich.mapImages(blocks, fn)  → fn(src) 이 준 주소로 바꾼다 · null 이면 그 그림을 뺀다 → 뺀 수
 *   NexaRich.parse(html)            → 간단한 노드 나무(시험용)
 *
 *   브라우저의 DOMParser 를 쓰지 않는다 - node 시험에서 같은 코드로 돌리고, Word 의 조건부 주석(<![if !supportLists]>)을 그대로 다루기 위해서다.
 */
(function (root) {
  "use strict";
  // HTML 표 읽기 공용 낮은 층(nexa-htmlgrid.js - 세 화면이 이 파일보다 먼저 싣는다 · node 시험은 require) - 표 칸 자리(place)를 거기서(PG-159 · F15)
  const HG = root.NexaHtmlGrid || (typeof module !== "undefined" && typeof require === "function" ? require("./nexa-htmlgrid.js") : null);
  const OBJ = "￼";
  const VOID = new Set(["br", "img", "col", "meta", "link", "hr", "input", "area", "base", "wbr", "source", "param", "embed"]);
  const RAW = new Set(["style", "script", "title", "textarea", "xml"]);
  const ENT = { nbsp: " ", amp: "&", lt: "<", gt: ">", quot: "\"", apos: "'", middot: "·", hellip: "…", ndash: "–", mdash: "—", lsquo: "‘", rsquo: "’", ldquo: "“", rdquo: "”",
    bull: "•", copy: "©", reg: "®", trade: "™", times: "×", deg: "°", shy: "", ensp: " ", emsp: " ", thinsp: " ", larr: "←", rarr: "→", uarr: "↑", darr: "↓" };
  const decode = (s) => String(s).replace(/&(#x[0-9a-f]+|#\d+|[a-z]+);?/gi, (m, e) => {
    if (e[0] === "#") { const n = e[1] === "x" || e[1] === "X" ? parseInt(e.slice(2), 16) : parseInt(e.slice(1), 10); try { return n > 0 && n < 0x110000 ? String.fromCodePoint(n) : ""; } catch (x) { return ""; } }
    const v = ENT[e.toLowerCase()]; return v != null ? v : m;
  });
  const escH = (s) => String(s == null ? "" : s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", "\"": "&quot;" })[c]);

  // ---------------------------------------------------------------- HTML → 노드 나무 {tag, attrs, kids} | {text}
  function parse(html) {
    const s = String(html || ""), n = s.length, top0 = { tag: "#root", attrs: {}, kids: [] }, stack = [top0], cond = [];
    let i = 0, low = null;
    const top = () => stack[stack.length - 1];
    const skipping = () => cond.some(Boolean);
    const text = (t) => { if (t && !skipping()) top().kids.push({ text: decode(t) }); };
    const closeTo = (tag, stop) => { for (let k = stack.length - 1; k > 0; k--) { const tg = stack[k].tag; if (tg === tag) { stack.length = k; return true; } if (stop && stop.includes(tg)) return false; } return false; };
    // Word 가 브라우저에만 보이는 것(줄바꿈 흉내 · 각주 표시)을 감싼다 - 빼고 읽는다. 목록 기호(!supportLists)는 남긴다 - mso-list:Ignore 칸에서 번호/글머리를 가르고 버린다
    const condOpen = (body) => cond.push(/!\s*support(LineBreakNewLine|Footnotes|Annotations)/i.test(body));
    while (i < n) {
      const lt = s.indexOf("<", i);
      if (lt < 0) { text(s.slice(i)); break; }
      if (lt > i) text(s.slice(i, lt));
      if (s.startsWith("<!--", lt)) {
        const end = s.indexOf("-->", lt + 4), body = s.slice(lt + 4, end < 0 ? n : end).trim();
        if (/^\[if [^\]]*\]$/i.test(body)) condOpen(body); else if (/^\[endif\]$/i.test(body)) cond.pop();
        i = end < 0 ? n : end + 3; continue;
      }
      if (s.startsWith("<![", lt)) {
        const end = s.indexOf(">", lt), body = s.slice(lt + 3, end < 0 ? n : end);
        if (/^if\b/i.test(body)) condOpen(body); else if (/^endif\b/i.test(body)) cond.pop();
        i = end < 0 ? n : end + 1; continue;
      }
      if (s[lt + 1] === "!" || s[lt + 1] === "?") { const end = s.indexOf(">", lt); i = end < 0 ? n : end + 1; continue; }
      const m = /^<\/?([a-zA-Z][\w:.-]*)/.exec(s.slice(lt, lt + 80));
      if (!m) { text("<"); i = lt + 1; continue; }
      let j = lt + m[0].length, q = null;
      for (; j < n; j++) { const ch = s[j]; if (q) { if (ch === q) q = null; } else if (ch === "\"" || ch === "'") q = ch; else if (ch === ">") break; }
      const raw = s.slice(lt + m[0].length, j), tag = m[1].toLowerCase(); i = j + 1;
      if (s[lt + 1] === "/") { if (!skipping()) closeTo(tag); continue; }
      if (skipping()) continue;
      const attrs = {};
      for (const a of raw.matchAll(/([^\s=/>]+)(?:\s*=\s*("[^"]*"|'[^']*'|[^\s>]+))?/g)) { let v = a[2] == null ? "" : a[2]; if (/^["']/.test(v)) v = v.slice(1, -1); attrs[a[1].toLowerCase()] = decode(v); }
      if (RAW.has(tag)) {
        if (low === null) low = s.toLowerCase();
        const end = low.indexOf("</" + tag, i), body = s.slice(i, end < 0 ? n : end);
        top().kids.push({ tag, attrs, kids: [{ text: body }] });
        const gt = end < 0 ? -1 : s.indexOf(">", end); i = gt < 0 ? n : gt + 1; continue;
      }
      if (tag === "p" || /^h[1-6]$/.test(tag)) closeTo("p", ["td", "th", "li", "div", "table", "blockquote", "body"]);
      else if (tag === "li") closeTo("li", ["ul", "ol", "table"]);
      else if (tag === "tr") closeTo("tr", ["table"]);
      else if (tag === "td" || tag === "th") { if (!closeTo("td", ["tr", "table"])) closeTo("th", ["tr", "table"]); }
      const el = { tag, attrs, kids: [] }; top().kids.push(el);
      if (!VOID.has(tag) && !/\/\s*$/.test(raw)) stack.push(el);
    }
    return top0;
  }
  const each = (node, fn) => { for (const k of node.kids || []) { if (fn(k) === false) continue; if (k.kids) each(k, fn); } };
  const textOf = (node) => { let t = ""; each(node, (k) => { if (k.text != null) t += k.text; }); return t; };

  // ---------------------------------------------------------------- CSS - <style> 의 단순 선택자(tag · .cls · tag.cls) + 인라인 style
  const decls = (css) => { const out = []; for (const d of String(css || "").split(";")) { const i = d.indexOf(":"); if (i > 0) out.push([d.slice(0, i).trim().toLowerCase(), d.slice(i + 1).trim()]); } return out; };
  function rulesOf(tree) {
    const out = { tag: {}, cls: {} };
    each(tree, (k) => {
      if (k.tag !== "style") return;
      const css = textOf(k).replace(/\/\*[\s\S]*?\*\//g, "").replace(/<!--|-->/g, "");
      for (const m of css.matchAll(/([^{}@]+)\{([^}]*)\}/g)) for (let sel of m[1].split(",")) {
        sel = sel.trim().toLowerCase(); const x = /^([a-z][a-z0-9]*)?(?:\.([\w-]+))?$/.exec(sel); if (!x || (!x[1] && !x[2])) continue;
        if (x[2]) (out.cls[x[2]] = out.cls[x[2]] || []).push({ tag: x[1] || null, d: decls(m[2]) });
        else (out.tag[x[1]] = out.tag[x[1]] || []).push(decls(m[2]));
      }
      return false;
    });
    return out;
  }
  function styleOf(el, rules) {
    const st = {}, put = (ds) => { for (const [k, v] of ds) st[k] = v; };
    for (const ds of rules.tag[el.tag] || []) put(ds);
    if (HG && HG.tagRule) { const t = HG.tagRule(el.tag, st); if (t !== st) { delete st.color; delete st["mso-color-alt"]; } }  // td · body … 요소 규칙의 color = 문서 기본 글자색 → 기본색(세 읽기 같은 규칙 - PG-185 ④)
    for (const c of String(el.attrs.class || "").toLowerCase().split(/\s+/)) for (const r of rules.cls[c] || []) if (!r.tag || r.tag === el.tag) put(r.d);
    put(decls(el.attrs.style));
    return st;
  }
  const NAMED = { black: "#000000", white: "#FFFFFF", red: "#FF0000", green: "#008000", lime: "#00FF00", blue: "#0000FF", yellow: "#FFFF00", cyan: "#00FFFF", aqua: "#00FFFF", magenta: "#FF00FF", fuchsia: "#FF00FF",
    gray: "#808080", grey: "#808080", silver: "#C0C0C0", maroon: "#800000", olive: "#808000", navy: "#000080", purple: "#800080", teal: "#008080", orange: "#FFA500", darkblue: "#00008B", darkred: "#8B0000",
    darkgreen: "#006400", darkcyan: "#008B8B", darkmagenta: "#8B008B", darkyellow: "#808000", darkgray: "#A9A9A9", lightgray: "#D3D3D3" };
  /** CSS 색 → #RRGGBB | null. kind("text" | "fill") 를 주면 시스템 색(windowtext · window · auto · transparent …)은 공용 규칙(NexaHtmlGrid.cssColor - 세 화면이 같은 규칙 · PG-185 ④):
   *  "" = 기본(글자색 지정 없음 - 물려받은 색도 끊는다 · 채움 없음) · null = 정하지 않음(inherit · currentcolor · 못 읽음). 전에는 windowtext = #000000 이라 <font color=windowtext> 가 검정으로 굳었다 */
  function hex(v, kind) {
    v = String(v || "").trim().toLowerCase().replace(/\s*!important$/, ""); if (!v) return null;
    let m = /#([0-9a-f]{6})\b/.exec(v); if (m) return "#" + m[1].toUpperCase();
    m = /#([0-9a-f]{3})\b/.exec(v); if (m) return ("#" + m[1].split("").map((x) => x + x).join("")).toUpperCase();
    m = /rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*(?:,\s*([\d.]+)\s*)?\)/.exec(v);
    if (m) { if (m[4] != null && +m[4] < 0.1) return kind ? "" : null; return "#" + [m[1], m[2], m[3]].map((x) => Math.min(255, +x).toString(16).padStart(2, "0")).join("").toUpperCase(); }
    const w = v.split(/\s+/).find((x) => NAMED[x]); if (w) return NAMED[w];
    return kind && HG && HG.cssColor ? HG.cssColor(v, kind) : null;
  }
  /** 길이 → mm (pt · px · cm · mm · in · 단위 없음 = px) - 못 읽으면 null */
  function mm(v) {
    const m = /^(-?[\d.]+)\s*(pt|px|cm|mm|in|pc)?$/i.exec(String(v || "").trim()); if (!m || !isFinite(+m[1])) return null;
    const f = { pt: 25.4 / 72, px: 25.4 / 96, cm: 10, mm: 1, in: 25.4, pc: 25.4 / 6 }[(m[2] || "px").toLowerCase()];
    return +m[1] * f;
  }
  const pt = (v) => { const m = /^([\d.]+)\s*(pt|px)?$/i.exec(String(v || "").trim()); if (!m) return null; return (m[2] || "").toLowerCase() === "px" ? +m[1] * 0.75 : +m[1]; };
  const r1 = (x) => Math.round(x * 10) / 10;

  // ---------------------------------------------------------------- HTML → 블록
  const STYLE_CLS = { msotitle: "title", msosubtitle: "h2", msoquote: "quote", msointensequote: "quote", msocaption: "caption", msoblocktext: "quote" };
  const HEAD = { h1: "h1", h2: "h2", h3: "h3", h4: "h3", h5: "h3", h6: "h3" };
  const BLOCK = new Set(["p", "div", "h1", "h2", "h3", "h4", "h5", "h6", "li", "blockquote", "pre", "address", "center", "dt", "dd", "figure", "figcaption", "section", "article", "header", "footer", "main", "nav", "aside", "body", "html", "form", "fieldset", "caption", "dl"]);
  const SKIP = new Set(["head", "style", "script", "title", "meta", "link", "xml", "noscript", "template", "object", "iframe", "button", "select", "input", "textarea", "svg", "math", "rt", "rp"]);
  const HL = { yellow: "#FFFF00", green: "#00FF00", cyan: "#00FFFF", magenta: "#FF00FF", blue: "#0000FF", red: "#FF0000", darkblue: "#000080", darkcyan: "#008080", darkgreen: "#008000", darkmagenta: "#800080", darkred: "#800000", darkyellow: "#808000", gray: "#808080", darkgray: "#808080", lightgray: "#C0C0C0", black: "#000000" };
  const NUMBERED = /^[([]?(\d{1,3}|[a-zA-Z]|[ivxlcdmIVXLCDM]{1,6}|[가-힣])[.)\]]|^[①-⑳㉠-㉻㈀-㈜]/;

  function fromHtml(html, opts) {
    const o = opts || {};
    let seq = 0;
    const id = (p) => (o.id ? o.id(p) : p + (++seq).toString(36) + Math.random().toString(36).slice(2, 6));
    // 이 편집기가 복사한 것 - 블록 그대로(id 만 새로 · 다른 문서의 그림은 절대 주소로)
    const own = /data-nexa-page="([^"]*)"/.exec(String(html || ""));
    if (own) {
      try {
        const bs = JSON.parse(decodeURIComponent(decode(own[1]))), b0 = /data-nexa-base="([^"]*)"/.exec(html), from = b0 ? decode(b0[1]) : null;
        if (Array.isArray(bs) && bs.length) {
          const out = freshIds(bs, id, !!o.flat);
          // 같은 작업 공간(뿌리 주소 전체가 같다)일 때만 상대 주소가 그대로 맞는다 - 같은 서버의 다른 작업 공간(/w/다른)이면 절대 주소로(D2 · 전에는 origin 만 견줘 이 작업 공간 자산을 가리켰다)
          const rootOf = (u) => String(u || "").replace(/\/+$/, "").replace(/^[a-z][\w+.-]*:\/\/[^/]+/i, (m) => m.toLowerCase());
          if (from && o.base && rootOf(from) !== rootOf(o.base)) mapImages(out, (s) => (/^(https?:|data:|\/)/.test(s) ? s : from.replace(/\/+$/, "") + "/" + s));
          return { blocks: out, rich: true, own: true };
        }
      } catch (e) { /* 깨진 표식 - 보통 HTML 로 읽는다 */ }
    }
    const tree = parse(html), rules = rulesOf(tree);
    let body = null; each(tree, (k) => { if (k.tag === "body") { body = k; return false; } }); body = body || tree;
    const out = convert(body, { rules, id, flat: !!o.flat, top: true });
    tidy(out);
    if (!out.length) return null;
    return { blocks: out, rich: isRich(out), own: false };
  }

  /** 노드들 → 블록 목록. c = {rules, id, flat, top} */
  function convert(node, c) {
    const out = [];
    let cur = null, made = 0;
    const PK = ["style", "align", "list", "indent", "first", "fill"];
    const flush = () => {
      if (!cur) return;
      const rs = cur.runs;
      while (rs.length && !rs[0].img && /^[  ]+/.test(rs[0].t)) { rs[0].t = rs[0].t.replace(/^[  ]+/, ""); if (!rs[0].t) rs.shift(); else break; }  // 문단 앞뒤 빈칸
      while (rs.length && !rs[rs.length - 1].img && /[  ]+$/.test(rs[rs.length - 1].t)) { const r = rs[rs.length - 1]; r.t = r.t.replace(/[  ]+$/, ""); if (!r.t) rs.pop(); else break; }
      if (rs.length) { const b = { id: c.id(c.top ? "b" : "p"), type: "p", ...cur.attrs, runs: rs }; out.push(b); made++; }  // 빈 문단은 그 요소가 끝날 때만(아래 isPara) - 안에 다른 블록이 든 li · div 가 빈 문단을 남기지 않게
      cur = null;
    };
    const start = (attrs) => { flush(); cur = { attrs: attrsOnly(attrs, PK), runs: [] }; };
    const add = (run, blk) => {
      if (!cur) start(blk);
      const rs = cur.runs, last = rs[rs.length - 1];
      if (!run.img && last && !last.img && same(last, run)) last.t += run.t; else rs.push(run);
    };
    const addText = (t, marks, blk, pre) => {
      if (!pre) { t = t.replace(/[\r\n\t ]+/g, " "); if (!cur || !cur.runs.length || /[ \n]$/.test(cur.runs[cur.runs.length - 1].t || "")) t = t.replace(/^ /, ""); }
      t = t.replace(/ /g, " ");
      if (!t) return;
      add({ t, ...marks }, blk);
    };
    function walk(n, marks, blk, pre) {
      if (n.text != null) return addText(n.text, marks, blk, pre);
      const tag = n.tag; if (SKIP.has(tag) || /^(v|m):/.test(tag) || (/^o:/.test(tag) && tag !== "o:p")) return;  // VML 도형 · 수식 · Office 속성은 건너뛴다(w:Sdt 같은 감싼 요소는 안을 읽는다)
      if (tag === "o:p") { if (textOf(n).replace(/[\s ]/g, "")) for (const k of n.kids) walk(k, marks, blk, pre); return; }  // Word 의 빈 문단 자리(&nbsp;)는 글이 아니다
      const st = styleOf(n, c.rules);
      if (/none/i.test(st.display || "") || /all/i.test(st["mso-hide"] || "") || /hidden/i.test(st.visibility || "")) return;
      if (/ignore/i.test(st["mso-list"] || "")) { blk.glyph = (blk.glyph || "") + textOf(n); return; }  // Word 목록 기호(1. · ·) - 번호인지 보려고 모은다
      if (st["mso-tab-count"]) { addText("\t", marks, blk, true); return; }
      if (st["mso-special-character"] && /footnote|comment/i.test(st["mso-special-character"])) return;
      if (tag === "a" && /^_?(ftn|edn|msoanchor|_ftn|_edn)/i.test(n.attrs.name || "") && !n.attrs.href) { for (const k of n.kids) walk(k, marks, blk, pre); return; }
      if (tag === "br") {
        if (/always|page/i.test(st["page-break-before"] || "") || /page/i.test(st["mso-break-type"] || "")) { if (c.top && !c.flat) { flush(); out.push({ id: c.id("b"), type: "break", kind: "page" }); } return; }
        if (cur && cur.runs.length) addText("\n", marks, blk, true);  // 문단 밖(블록 사이)의 <br> 은 버린다
        return;
      }
      if (tag === "img") { const im = imgOf(n, st); if (im) add({ t: OBJ, img: im }, blk); return; }
      if (tag === "hr") { flush(); return; }
      if (tag === "table") {
        if (c.top && !c.flat) { flush(); const t = tableOf(n, c); if (t) out.push(t); made++; }
        else { flush(); for (const tr of rowsOf(n)) { for (const td of tr.kids.filter((k) => k.tag === "td" || k.tag === "th")) { start(blk); for (const k of td.kids) walk(k, marks, { ...blk }, pre); flush(); } } }
        return;
      }
      const m2 = marksOf(n, st, marks);
      if (tag === "ul" || tag === "ol") {
        flush();
        const lv = blk.list ? Math.min(8, (blk.list.level || 0) + 1) : 0, kind = tag === "ol" ? "number" : "bullet";
        for (const k of n.kids) walk(k, m2, { ...blk, list: { kind, level: lv }, glyph: "" }, pre);
        flush(); return;
      }
      if (BLOCK.has(tag) || /block|list-item|table/i.test(st.display || "")) {
        flush();
        const b2 = { ...blk, ...paraOf(n, st, blk) }; delete b2.glyph;
        const before = made + out.length, own = { ...b2 };
        if (st["mso-list"] && /level(\d+)/i.test(st["mso-list"])) { own.list = { kind: "bullet", level: Math.min(8, Math.max(0, +/level(\d+)/i.exec(st["mso-list"])[1] - 1)) }; }
        const isPara = tag === "p" || HEAD[tag] || tag === "li" || tag === "dt" || tag === "dd" || tag === "pre";
        if (isPara) start(own);
        const holder = { ...own, glyph: "" };
        const isPre = pre || tag === "pre" || /^pre/i.test(st["white-space"] || "");
        for (const k of n.kids) walk(k, m2, holder, isPre);
        if (isPara && cur && holder.list && st["mso-list"]) cur.attrs.list = { kind: NUMBERED.test((holder.glyph || "").trim()) ? "number" : "bullet", level: holder.list.level };  // Word 목록 - 기호 글로 번호/글머리 가름
        flush();
        if (isPara && made + out.length === before) { out.push({ id: c.id(c.top ? "b" : "p"), type: "p", ...attrsOnly(own, PK), runs: [] }); made++; }
        return;
      }
      if (tag === "font") { const fc = n.attrs.color ? hex(n.attrs.color, "text") : null; if (fc === "") delete m2.c; else if (fc) m2.c = fc; if (n.attrs.face) m2.font = n.attrs.face.split(",")[0].replace(/["']/g, "").trim(); }
      for (const k of n.kids) walk(k, m2, blk, pre);
    }
    for (const k of node.kids) walk(k, c.marks || {}, c.blk || {}, false);
    flush();
    // 그림만 있는 본문 문단 → 그림 블록(문단처럼 놓인 그림)
    if (c.top && !c.flat) for (let i = 0; i < out.length; i++) {
      const b = out[i]; if (b.type !== "p" || b.list || b.runs.length !== 1 || !b.runs[0].img) continue;
      const im = b.runs[0].img; out[i] = { id: b.id, type: "image", src: im.src, ...(im.w ? { w: im.w } : {}), ...(b.align && b.align !== "left" ? { align: b.align } : {}), ...(im.alt ? { alt: im.alt } : {}) };
    }
    return out;
  }
  const attrsOnly = (o, keys) => { const y = {}; for (const k of keys) if (o[k] !== undefined) y[k] = o[k]; return y; };
  const same = (a, b) => { const ka = Object.keys(a).filter((k) => k !== "t"), kb = Object.keys(b).filter((k) => k !== "t"); return ka.length === kb.length && ka.every((k) => a[k] === b[k]); };
  /** 문단 속성 - 스타일(제목 · 인용 · 캡션) · 맞춤 · 들여쓰기 · 첫 줄 · 음영 */
  function paraOf(n, st, blk) {
    const a = {}, tag = n.tag;
    if (HEAD[tag]) a.style = HEAD[tag];
    else if (tag === "blockquote") a.style = "quote";
    for (const c of String(n.attrs.class || "").toLowerCase().split(/\s+/)) { if (STYLE_CLS[c]) a.style = STYLE_CLS[c]; const h = /^msoheading(\d)$/.exec(c); if (h) a.style = "h" + Math.min(3, +h[1]); }
    // Word 사용자 지정 스타일(<p class=1> + p.1{mso-style-name:"제목 1"; mso-outline-level:1}) - h 태그 · Mso 클래스가 없다. 이름이 문서 제목(Title)이면 title, 그 밖은 개요 수준대로(목록 문단 제외 · DP-P84)
    if (!a.style && !blk.list && !st["mso-list"] && tag !== "li") {
      const sn = String(st["mso-style-name"] || "").replace(/\\([0-9a-f]{1,6})\s?/gi, (m, h) => String.fromCodePoint(parseInt(h, 16))).replace(/["'\\]/g, "").trim(), lv = parseInt(st["mso-outline-level"], 10);
      if (/^(문서 제목|title|제목)$/i.test(sn)) a.style = "title"; else if (lv >= 1 && lv <= 9) a.style = "h" + Math.min(3, lv);
    }
    const al = String(st["text-align"] || n.attrs.align || "").toLowerCase();
    if (al === "center" || al === "right" || al === "justify") a.align = al; else if (al === "left" || al === "start") a.align = undefined;
    if (!blk.list && !st["mso-list"] && tag !== "li") {
      const ml = mm(st["margin-left"]); if (ml != null && ml >= 1 && ml <= 100) a.indent = r1(ml);
      const ti = mm(st["text-indent"]); if (ti != null && Math.abs(ti) >= 1 && Math.abs(ti) <= 50) a.first = r1(ti);
    }
    const bg = hex(st.background || st["background-color"], "fill"); if (bg && bg !== "#FFFFFF" && tag !== "body" && tag !== "html") a.fill = bg;
    return a;
  }
  /** 글자 서식 - 물려받은 것에 이 요소의 것을 얹는다 */
  function marksOf(n, st, marks) {
    const m = { ...marks }, tag = n.tag;
    const fw = String(st["font-weight"] || "").toLowerCase();
    if (tag === "b" || tag === "strong" || fw === "bold" || fw === "bolder" || +fw >= 600) m.b = true; else if (fw === "normal" || (+fw && +fw < 600)) delete m.b;
    const fs = String(st["font-style"] || "").toLowerCase();
    if (tag === "i" || tag === "em" || tag === "cite" || fs === "italic" || fs === "oblique") m.i = true; else if (fs === "normal") delete m.i;
    const td = String(st["text-decoration"] || st["text-decoration-line"] || "").toLowerCase();
    if (tag === "u" || tag === "ins" || /underline/.test(td)) m.u = true;
    if (tag === "s" || tag === "strike" || tag === "del" || /line-through/.test(td)) m.s = true;
    if (/^none$/.test(td) && tag !== "a") { delete m.u; delete m.s; }
    const va = String(st["vertical-align"] || "").toLowerCase();
    if (tag === "sup" || va === "super") { m.sup = true; delete m.sub; } else if (tag === "sub" || va === "sub") { m.sub = true; delete m.sup; } else if (va === "baseline") { delete m.sup; delete m.sub; }
    const col = HG && HG.autoText ? HG.autoText(st, hex(st.color, "text")) : hex(st.color, "text"); if (col === "") delete m.c; else if (col) { if (col === "#000000") delete m.c; else m.c = col; }  // windowtext · auto = 기본색(물려받은 색을 끊는다 - PG-185 ④)
    const inline = !BLOCK.has(tag) && !/^(td|th|tr|table|tbody|thead|tfoot|ul|ol)$/.test(tag);
    const hl = st["mso-highlight"] ? HL[String(st["mso-highlight"]).toLowerCase().trim()] || hex(st["mso-highlight"], "fill") : null;
    const bg = hl || (inline ? hex(st.background || st["background-color"], "fill") : null);
    if (bg && bg !== "#FFFFFF") m.hl = bg; else if (bg === "#FFFFFF") delete m.hl;
    if (tag === "mark" && !m.hl) m.hl = "#FFFF00";
    const ff = String(st["font-family"] || "").split(",")[0].replace(/["']/g, "").trim();
    if (ff && !/^(inherit|initial|serif|sans-serif|monospace|cursive|fantasy|system-ui|-apple-system)$/i.test(ff)) m.font = ff;
    const sz = pt(st["font-size"]); if (sz && sz >= 4 && sz <= 200) m.size = Math.round(sz * 2) / 2;
    if (tag === "a") { const h = String(n.attrs.href || "").trim(); if (/^(https?:|mailto:)/i.test(h)) m.link = h; }
    return m;
  }
  function imgOf(n, st) {
    const src = String(n.attrs.src || "").trim(); if (!src || /^(about:|javascript:)/i.test(src)) return null;
    const w = mm(st.width) || (n.attrs.width && /^\d+(\.\d+)?$/.test(n.attrs.width) ? +n.attrs.width * 25.4 / 96 : null);
    const h = mm(st.height) || (n.attrs.height && /^\d+(\.\d+)?$/.test(n.attrs.height) ? +n.attrs.height * 25.4 / 96 : null);
    const im = { src };
    if (w && w > 0 && w <= 2000) im.w = r1(w);
    if (h && h > 0 && h <= 2000) im.h = r1(h);
    const alt = String(n.attrs.alt || n.attrs.title || "").trim(); if (alt && alt.length < 300) im.alt = alt;
    return im;
  }
  /** 표의 행(<tr>) - thead · tbody · tfoot 안까지, 안쪽 표의 행은 빼고. 각 행에 head 표시 */
  function rowsOf(table) {
    const rows = [];
    const visit = (n, head) => { for (const k of n.kids || []) { if (k.tag === "tr") { k._head = head || (k.kids.some((x) => x.tag === "th") && k.kids.every((x) => (x.text != null ? !x.text.trim() : x.tag === "th"))); rows.push(k); } else if (k.tag === "thead") visit(k, true); else if (k.tag === "tbody" || k.tag === "tfoot") visit(k, false); } };
    visit(table, false);
    return rows;
  }
  /** <table> → 페이지 표 블록(200행 × 20열까지) */
  function tableOf(n, c) {
    const trs = rowsOf(n).slice(0, 200); if (!trs.length) return null;
    // 칸 자리 = 공용 낮은 층(nexa-htmlgrid.js place · span 읽기 spanAttrs - 이 파서 나무에도 네 읽기와 같은 규칙 · PG-185 ③) · colspan 20 = 이 모형의 열 상한
    const P = HG.place(trs, (tr) => tr.kids.filter((k) => k.tag === "td" || k.tag === "th"),
      (td, r, nr) => { const s = HG.spanAttrs(td.attrs.colspan, td.attrs.rowspan, r, nr); return { cs: Math.min(20, s.cs), rs: s.rs }; });
    const place = P.cells.map((p) => ({ td: p.td, r: p.r, col: p.c, rs: p.rs, cs: p.cs }));
    const ncol = Math.min(20, Math.max(1, P.cols));
    // 열 너비 - <col width> · 한 칸짜리 칸의 width · style width (pt · px) → 비율
    const w = new Array(ncol).fill(0);
    let ci = 0; each(n, (k) => { if (k.tag === "table" && k !== n) return false; if (k.tag === "col") { const span = Math.max(1, Math.min(20, parseInt(k.attrs.span, 10) || 1)), v = mm(styleOf(k, c.rules).width) || (/^\d+(\.\d+)?$/.test(k.attrs.width || "") ? +k.attrs.width : null); for (let s = 0; s < span && ci < ncol; s++, ci++) if (v && !w[ci]) w[ci] = v; } });
    for (const p of place) if (p.cs === 1 && p.col < ncol && !w[p.col]) { const st = styleOf(p.td, c.rules), v = mm(st.width) || (/^\d+(\.\d+)?$/.test(p.td.attrs.width || "") ? +p.td.attrs.width * 25.4 / 96 : null); if (v && v > 0) w[p.col] = v; }
    const known = w.filter((x) => x > 0), avg = known.length ? known.reduce((a, b) => a + b, 0) / known.length : 1;
    const ws = w.map((x) => (x > 0 ? x : avg)), sum = ws.reduce((a, b) => a + b, 0);
    const cols = ws.map((x) => Math.max(1, Math.round((x / sum) * 100)));
    let borders = /^[1-9]/.test(String(n.attrs.border || "")) || /solid|windowtext|#/i.test(String(styleOf(n, c.rules).border || ""));
    const rows = trs.map((tr) => ({ id: c.id("r"), ...(tr._head ? { head: true } : {}), cells: [] }));
    for (const p of place) {
      if (p.col >= ncol) continue;
      const st = styleOf(p.td, c.rules);
      if (!borders && Object.keys(st).some((k) => /^border/.test(k) && !/none/i.test(st[k]))) borders = true;
      const tm = marksOf(p.td, st, {}); delete tm.hl;  // 칸의 글자 서식(엑셀 .xl 규칙의 굵게 · 색 · 크기)은 칸 안 글에 · 칸 바탕은 채움으로
      const tal = String(st["text-align"] || p.td.attrs.align || "").toLowerCase();
      const blocks = convert(p.td, { ...c, top: false, flat: true, marks: tm, blk: tal === "center" || tal === "right" || tal === "justify" ? { align: tal } : {} }); trimEmpty(blocks);  // 글꼴·크기 정리는 표까지 한 번에(fromHtml 의 tidy)
      if (p.td.tag === "th" && !blocks.some((b) => b.runs && b.runs.some((r) => r.b))) for (const b of blocks) if (b.runs) b.runs = b.runs.map((r) => (r.img ? r : { ...r, b: true }));
      const cell = { id: c.id("c"), blocks: blocks.length ? blocks : [{ id: c.id("p"), type: "p", runs: [] }] };
      const cs = Math.min(p.cs, ncol - p.col); if (cs > 1) cell.colspan = cs; if (p.rs > 1) cell.rowspan = p.rs;
      const bg = hex(st.background || st["background-color"] || p.td.attrs.bgcolor, "fill"); if (bg && bg !== "#FFFFFF") cell.fill = bg;
      const va = String(st["vertical-align"] || p.td.attrs.valign || "").toLowerCase(); if (va === "middle" || va === "center") cell.valign = "middle"; else if (va === "bottom") cell.valign = "bottom";
      rows[p.r].cells.push(cell);
    }
    const t = { id: c.id("t"), type: "table", cols, rows };
    if (!borders) t.border = "none";
    const tw = String(styleOf(n, c.rules).width || n.attrs.width || ""); const pc = /^([\d.]+)%$/.exec(tw.trim()); if (pc && +pc[1] >= 10 && +pc[1] < 100) t.width = Math.round(+pc[1]);
    const al = String(n.attrs.align || "").toLowerCase(); if (al === "center" || al === "right") t.align = al;
    return t;
  }
  /** 끝 정리 - 가장 많이 쓴 글꼴·크기(원본의 기본값)는 빼고, 제목·인용 문단의 글꼴·크기·굵게는 스타일에 맡긴다. 맨 앞·뒤 빈 문단은 뺀다 */
  function trimEmpty(blocks) {
    while (blocks.length && blocks[0].type === "p" && !blocks[0].runs.length && !blocks[0].list) blocks.shift();
    while (blocks.length > 1 && blocks[blocks.length - 1].type === "p" && !blocks[blocks.length - 1].runs.length && !blocks[blocks.length - 1].list) blocks.pop();
  }
  function tidy(blocks) {
    const cnt = { font: {}, size: {} };
    const visit = (bs, fn) => { for (const b of bs) { if (b.runs) fn(b); if (b.rows) for (const r of b.rows) for (const cl of r.cells) visit(cl.blocks, fn); } };
    visit(blocks, (b) => { if (b.style) return; for (const r of b.runs) if (!r.img) { const n = r.t.length; if (r.font) cnt.font[r.font] = (cnt.font[r.font] || 0) + n; else cnt.font[""] = (cnt.font[""] || 0) + n; if (r.size) cnt.size[r.size] = (cnt.size[r.size] || 0) + n; else cnt.size[""] = (cnt.size[""] || 0) + n; } });
    const top = (m) => Object.keys(m).sort((a, b) => m[b] - m[a])[0];
    const bf = top(cnt.font), bz = top(cnt.size);
    visit(blocks, (b) => {
      const head = b.style && b.style !== "quote" && b.style !== "caption";
      b.runs = b.runs.map((r) => { if (r.img) return r; const y = { ...r }; if (y.font && (y.font === bf || head)) delete y.font; if (y.size && (String(y.size) === bz || head)) delete y.size; if (head) delete y.b; return y; });
      const merged = []; for (const r of b.runs) { const l = merged[merged.length - 1]; if (l && !l.img && !r.img && same(l, r)) l.t += r.t; else merged.push(r); } b.runs = merged;
    });
    trimEmpty(blocks);
  }
  function isRich(blocks) {
    return blocks.some((b) => b.type !== "p" || ["style", "align", "list", "indent", "first", "fill"].some((k) => b[k] !== undefined) || b.runs.some((r) => Object.keys(r).some((k) => k !== "t")));
  }
  /** 블록의 id 를 모두 새로(표의 행·칸 · 칸 안 문단까지). flat 이면 표는 칸의 문단으로 풀고 그림 블록은 글자처럼 */
  function freshIds(bs, id, flat) {
    const out = [];
    for (const b0 of bs) {
      if (!b0 || typeof b0 !== "object" || b0.type === "endnotes") continue;
      const b = JSON.parse(JSON.stringify(b0));
      if (b.type === "table") {
        if (flat) { for (const r of b.rows || []) for (const cl of r.cells || []) out.push(...freshIds(cl.blocks || [], id, true)); continue; }
        b.id = id("t"); for (const r of b.rows || []) { r.id = id("r"); for (const cl of r.cells || []) { cl.id = id("c"); cl.blocks = freshIds(cl.blocks || [], (p) => id(p === "b" ? "p" : p), true); } }
        out.push(b); continue;
      }
      if (b.type === "image" && flat) { out.push({ id: id("p"), type: "p", runs: [{ t: OBJ, img: { src: b.src, ...(b.w ? { w: b.w } : {}), ...(b.alt ? { alt: b.alt } : {}) } }] }); continue; }
      if (b.type === "break" && flat) continue;
      b.id = id("b"); out.push(b);
    }
    return out;
  }
  function imageSrcs(blocks) {
    const s = new Set();
    const visit = (bs) => { for (const b of bs || []) { if (b.type === "image" && b.src) s.add(b.src); for (const r of b.runs || []) if (r.img && r.img.src) s.add(r.img.src); for (const row of b.rows || []) for (const cl of row.cells || []) visit(cl.blocks); } };
    visit(blocks);
    return [...s];
  }
  function mapImages(blocks, fn) {
    let dropped = 0;
    const visit = (bs) => {
      for (let i = bs.length - 1; i >= 0; i--) {
        const b = bs[i];
        if (b.type === "image") { const v = fn(b.src); if (v) b.src = v; else { bs.splice(i, 1); dropped++; } continue; }
        if (b.runs) b.runs = b.runs.filter((r) => { if (!r.img) return true; const v = fn(r.img.src); if (v) { r.img = { ...r.img, src: v }; return true; } dropped++; return false; });
        for (const row of b.rows || []) for (const cl of row.cells || []) { visit(cl.blocks); if (!cl.blocks.length) cl.blocks.push({ id: "p" + Math.random().toString(36).slice(2, 9), type: "p", runs: [] }); }
      }
    };
    visit(blocks);
    return dropped;
  }

  // ---------------------------------------------------------------- 블록 → HTML(Word · 웹)
  function toHtml(blocks, opts) {
    const o = opts || {};
    const color = (c) => { if (!c) return null; if (/^#[0-9a-f]{6}$/i.test(c)) return c; const v = o.color ? o.color(c) : null; return v && /^(#[0-9a-f]{3,8}$|rgb)/i.test(String(v).trim()) ? String(v).trim() : null; };
    const fam = (f) => { if (!f) return null; const v = String(o.font ? o.font(f) || "" : f); const names = v.split(",").map((x) => x.trim()).filter((x) => x && !/^var\(/.test(x)); return names.length ? names.join(", ") : null; };
    const src = (s) => (o.asset ? o.asset(s) : s);
    const px = (v) => Math.round((v * 96) / 25.4);
    const runHtml = (r) => {
      if (r.ref || r.seq) return "";  // 필드 조각(상호 참조 · 캡션 번호) - 값은 문서를 보고 그리는 것이라 밖으로는 내지 않는다
      if (r.img) return `<img src="${escH(src(r.img.src))}"${r.img.w ? ` width="${px(r.img.w)}"` : ""}${r.img.h ? ` height="${px(r.img.h)}"` : ""}${r.img.alt ? ` alt="${escH(r.img.alt)}"` : ""}>`;
      let s = escH(r.t).replace(/ {2,}/g, (m) => " " + "&nbsp;".repeat(m.length - 1)).replace(/\t/g, "<span style=\"mso-tab-count:1\">&#9;</span>").replace(/\n/g, "<br>");
      if (r.ruby) s = `<ruby>${s}<rt>${escH(r.ruby)}</rt></ruby>`;
      const css = [];
      const c = color(r.c); if (c) css.push(`color:${c}`);
      const h = color(r.hl); if (h) css.push(`background:${h}`);
      const f = fam(r.font); if (f) { const first = f.split(",")[0].replace(/["']/g, "").trim(); css.push(`font-family:${f.replace(/"/g, "'")}`); if (first) css.push(`mso-fareast-font-family:'${first}'`); }  // Word 는 한글에 mso-fareast-font-family 를 본다(없으면 한글이 테마 글꼴로)
      if (r.size) css.push(`font-size:${+r.size}pt`);
      if (css.length) s = `<span style="${escH(css.join(";"))}">${s}</span>`;
      if (r.sup) s = `<sup>${s}</sup>`; if (r.sub) s = `<sub>${s}</sub>`;
      if (r.s) s = `<s>${s}</s>`; if (r.u) s = `<u>${s}</u>`; if (r.i) s = `<i>${s}</i>`; if (r.b) s = `<b>${s}</b>`;
      if (r.link && /^(https?:|mailto:)/i.test(r.link)) s = `<a href="${escH(r.link)}">${s}</a>`;
      return s;
    };
    const runsHtml = (runs) => (runs || []).map(runHtml).join("") || "&nbsp;";
    const pcss = (b, more) => { const css = [...(more || [])]; if (b.align && b.align !== "left") css.push(`text-align:${b.align}`); if (b.indent) css.push(`margin-left:${b.indent}mm`); if (b.first) css.push(`text-indent:${b.first}mm`); const f = color(b.fill); if (f) css.push(`background:${f}`); return css.length ? ` style="${escH(css.join(";"))}"` : ""; };
    // 칸 안 글의 기본 모양(o.text = { font, size(pt), c } - 화면의 본문 글꼴 · 크기) - Word 는 붙인 HTML 의 인라인 서식만 보므로 칸 · 칸 안 문단에 직접 적는다
    const baseCss = (() => {
      const tx = o.text || {}, css = [], f = fam(tx.font), c = color(tx.c);
      if (f) { const first = f.split(",")[0].replace(/["']/g, "").trim(); css.push(`font-family:${f.replace(/"/g, "'")}`); if (first) css.push(`mso-fareast-font-family:'${first}'`); }
      if (+tx.size > 0) css.push(`font-size:${+tx.size}pt`);
      if (c) css.push(`color:${c}`);
      return css;
    })();
    const para = (b, inCell) => {
      const inner = runsHtml(b.runs), st = pcss(b, inCell ? ["margin:0", ...baseCss] : null);
      const tg = { h1: "h1", h2: "h2", h3: "h3" }[b.style];
      if (tg) return `<${tg}${st}>${inner}</${tg}>`;
      const cls = { title: "MsoTitle", quote: "MsoQuote", caption: "MsoCaption" }[b.style];
      return `<p${cls ? ` class="${cls}"` : ""}${st}>${inner}</p>`;
    };
    /** 페이지 표 블록 → Word 가 읽는 표 HTML. 화면(page-render.js 의 tableLook · rowLook · cellLook 와 .pg-table CSS)과 같은 모양을 인라인으로 적는다 -
     *  선(표 기본 선 #8a8a8a .5pt · 선 굵기/색 · 테두리 없음 · 세로선만 · 칸별 선) · 머리글 행(바탕 headFill | #f0f0f0 · 굵게) · 줄무늬(#f5f5f5) · 칸 채움 · 세로 맞춤 · 칸 여백 ·
     *  열 너비(o.bodyMm = 본문 너비 mm 를 알면 pt · 모르면 %) · 행 높이 · 표 너비 · 맞춤 · 들여쓰기 · 합친 칸. 칸 글은 문단(<p style="margin:0">)과 글자 서식 <span> 으로 */
    const MM_PT = 72 / 25.4, ptOf = (mm) => Math.round(mm * MM_PT * 10) / 10, pxOf = (mm) => Math.round((mm * 96) / 25.4);
    const LINE0 = "#8a8a8a", HEAD0 = "#f0f0f0", BAND0 = "#f5f5f5";
    const table = (t) => {
      const none = t.border === "none", innerv = t.border === "inner-v", rows = t.rows || [], cols = t.cols && t.cols.length ? t.cols : [1], ncol = cols.length;
      const lw = t.line && +t.line.w > 0 ? +t.line.w : 0.5, lc = color(t.line && t.line.c) || LINE0;
      const sum = cols.reduce((a, b) => a + b, 0) || 1, pcts = cols.map((x) => (x / sum) * 100);
      const tPct = +t.width >= 10 && +t.width < 100 ? +t.width : 100, ind = +t.indent > 0 && t.align !== "center" && t.align !== "right" ? +t.indent : 0;
      const tMm = +o.bodyMm > 0 ? Math.max(10, (+o.bodyMm * tPct) / 100 - (tPct === 100 ? ind : 0)) : 0;
      const colMm = tMm ? pcts.map((p) => (tMm * p) / 100) : null;
      const padOf = (cl, col, cs) => {
        if (typeof cl.pad === "number" && cl.pad >= 0) return `${ptOf(cl.pad)}pt`;
        if (none) return `0 ${col + cs >= ncol ? 0 : 6}pt 0 ${col === 0 ? 0 : 6}pt`;
        return typeof t.pad === "number" && t.pad >= 0 ? `${ptOf(t.pad)}pt` : "3pt 5pt";
      };
      // 칸 자리(합친 칸 포함) - 이웃 칸과 맞닿은 선을 화면의 겹침 규칙(칸에서 지운 선이 이기고 · 그다음 굵은 쪽)으로 맞춘다
      const place = [], at = {};
      rows.forEach((row, ri) => { let col = 0; for (const cl of row.cells || []) { while (at[ri + ":" + col]) col++; const cs = cl.colspan || 1, rs = cl.rowspan || 1, p = { cl, row, ri, col, cs, rs }; for (let i = 0; i < rs; i++) for (let j = 0; j < cs; j++) at[(ri + i) + ":" + (col + j)] = p; place.push(p); col += cs; } });
      const SIDES = ["top", "right", "bottom", "left"];
      const own = (p, s) => {
        const v = p.cl.border && p.cl.border[s];
        if (v === "none") return { w: 0, hide: true };
        if (v === "thick") return { w: 1.5, st: "solid", c: "#333333" };
        if (v && typeof v === "object") return { w: +v.w > 0 ? +v.w : v.dash === "double" ? 2.25 : 0.5, st: { dash: "dashed", dot: "dotted", double: "double" }[v.dash] || "solid", c: /^#[0-9a-f]{6}$/i.test(v.c || "") ? v.c : "#333333" };
        if (none) return { w: 0 };
        if (innerv) return (s === "left" && p.col > 0) || (s === "right" && p.col + p.cs < ncol) ? { w: lw, st: "solid", c: lc } : { w: 0 };
        return { w: lw, st: "solid", c: lc };
      };
      const near = (p, s) => (s === "top" ? at[(p.ri - 1) + ":" + p.col] : s === "bottom" ? at[(p.ri + p.rs) + ":" + p.col] : s === "left" ? at[p.ri + ":" + (p.col - 1)] : at[p.ri + ":" + (p.col + p.cs)]);
      const OPP = { top: "bottom", bottom: "top", left: "right", right: "left" };
      const side = (p, s) => { const a = own(p, s), q = near(p, s); if (!q) return a; const b = own(q, OPP[s]); if (a.hide || b.hide) return { w: 0 }; return b.w > a.w ? b : a; };
      const bcss = (b) => (b.w > 0 ? `${b.w}pt ${b.st} ${b.c}` : "none");
      const nonHead = rows.filter((r) => !r.head);
      const tcss = ["border-collapse:collapse", tMm ? `width:${ptOf(tMm)}pt` : `width:${tPct}%`, "border:none"];
      if (ind) tcss.push(`margin-left:${ptOf(ind)}pt`); else if (tPct < 100 && t.align === "center") tcss.push("margin-left:auto", "margin-right:auto"); else if (tPct < 100 && t.align === "right") tcss.push("margin-left:auto");
      const h = [`<table border="${none || innerv ? 0 : 1}" cellspacing="0" cellpadding="0"${tMm ? ` width="${pxOf(tMm)}"` : ""}${tPct < 100 && (t.align === "center" || t.align === "right") ? ` align="${t.align}"` : ""} style="${escH(tcss.join(";"))}">`,
        "<colgroup>", ...pcts.map((p, i) => (colMm ? `<col width="${pxOf(colMm[i])}" style="width:${ptOf(colMm[i])}pt">` : `<col width="${Math.round(p * 10) / 10}%">`)), "</colgroup>"];
      rows.forEach((row, ri) => {
        const band = t.band === true && !row.head && nonHead.indexOf(row) % 2 === 1;
        const tr = [`<tr${+row.h > 0 ? ` style="height:${ptOf(+row.h)}pt"` : ""}>`];
        for (const p of place.filter((x) => x.ri === ri)) {
          const { cl, col, cs, rs } = p;
          const wMm = colMm ? colMm.slice(col, col + cs).reduce((a, b) => a + b, 0) : 0, wPct = pcts.slice(col, col + cs).reduce((a, b) => a + b, 0);
          const bg = color(cl.fill) || (row.head && !none ? color(t.headFill) || HEAD0 : null) || (band ? BAND0 : null);
          const va = cl.valign === "middle" || cl.valign === "bottom" ? cl.valign : "top";
          const css = [...SIDES.map((s) => `border-${s}:${bcss(side(p, s))}`), `padding:${padOf(cl, col, cs)}`, `vertical-align:${va}`, wMm ? `width:${ptOf(wMm)}pt` : `width:${Math.round(wPct * 10) / 10}%`];
          if (bg) css.push(`background:${bg}`);
          if (row.head) css.push("font-weight:bold");
          css.push(...baseCss);
          const bs = row.head ? (cl.blocks || []).map((b) => (b.runs ? { ...b, runs: b.runs.map((r) => (r.img ? r : { ...r, b: true })) } : b)) : cl.blocks || [];  // 머리글 행 = 굵게(화면 CSS 의 th 굵기 - Word 에는 글자에 직접)
          tr.push(`<td${cs > 1 ? ` colspan="${cs}"` : ""}${rs > 1 ? ` rowspan="${rs}"` : ""}${wMm ? ` width="${pxOf(wMm)}"` : ` width="${Math.round(wPct)}%"`}${bg ? ` bgcolor="${escH(bg)}"` : ""} valign="${va}" style="${escH(css.join(";"))}">${cellHtml(bs)}</td>`);
        }
        tr.push("</tr>"); h.push(tr.join(""));
      });
      h.push("</table>");
      return h.join("");
    };
    /** 칸 안 블록 → HTML. 칸 안 문단이 모두 보통 문단(목록 · 제목 스타일 없음)이고 맞춤 · 들여쓰기 · 채움이 같으면 한 <p> 에 담고 문단 사이를
     *  <br style="mso-data-placement:same-cell"> 로 잇는다 - Excel 이 칸 안 줄바꿈을 행으로 쪼개지 않게(d91c8fb · DP-P91). 섞였으면 문단 그대로(Word 충실도 우선) */
    const SAME_CELL = "<br style=\"mso-data-placement:same-cell\">";
    const cellHtml = (bs) => {
      const plain = bs.length > 1 && bs.every((b) => b.type === "p" && !b.list && !b.style);
      const look = (b) => [b.align && b.align !== "left" ? b.align : "", b.indent || 0, b.first || 0, b.fill || ""].join("|");
      if (!plain || bs.some((b) => look(b) !== look(bs[0]))) return blocksHtml(bs, true);
      return `<p${pcss(bs[0], ["margin:0", ...baseCss])}>${bs.map((b) => runsHtml(b.runs)).join(SAME_CELL)}</p>`;
    };
    function blocksHtml(bs, inCell) {
      const out = [], lists = [];
      const closeTo = (n) => { while (lists.length > n) out.push(`</${lists.pop()}>`); };
      for (const b of bs) {
        if (b.type === "p" && b.list) {
          const lv = Math.max(0, Math.min(8, b.list.level || 0)), tg = b.list.kind === "number" ? "ol" : "ul";
          closeTo(lv + 1);
          if (lists.length === lv + 1 && lists[lv] !== tg) closeTo(lv);
          while (lists.length < lv + 1) { lists.push(tg); out.push(b.list.kind === "check" ? "<ul style=\"list-style:none\">" : `<${tg}>`); }
          const box = b.list.kind === "check" ? (b.list.done ? "☑ " : "☐ ") : "";
          out.push(`<li${pcss({ ...b, indent: 0 })}>${box}${runsHtml(b.runs)}</li>`); continue;
        }
        closeTo(0);
        if (b.type === "p") out.push(para(b, inCell));
        else if (b.type === "table") out.push(table(b));
        else if (b.type === "image") { out.push(`<p style="${b.align ? `text-align:${b.align}` : ""}${inCell ? ";margin:0" : ""}"><img src="${escH(src(b.src))}"${b.w ? ` width="${px(b.w)}"` : ""}${b.h ? ` height="${px(b.h)}"` : ""}${b.alt ? ` alt="${escH(b.alt)}"` : ""}></p>`); if (b.caption) out.push(`<p class="MsoCaption">${escH(b.caption)}</p>`); }
        else if (b.type === "break" && (b.kind || "page") === "page") out.push("<br clear=\"all\" style=\"page-break-before:always\">");
      }
      closeTo(0);
      return out.join("");
    }
    const json = encodeURIComponent(JSON.stringify(blocks));
    return `<html xmlns:o="urn:schemas-microsoft-com:office:office" xmlns:w="urn:schemas-microsoft-com:office:word"><head><meta charset="utf-8"></head><body>`
      + `<div data-nexa-page="${json}"${o.base ? ` data-nexa-base="${escH(o.base)}"` : ""}>${blocksHtml(blocks, false)}</div></body></html>`;
  }
  /** 블록 → 글. opt.tsv = 표 칸을 페이지 칸 범위 복사와 같은 TSV 칸으로(칸 안 문단 = 줄바꿈 · 탭 · 줄바꿈 · 따옴표가 든 칸은 따옴표로 감싼다 - NexaTable.tsvField 와 같은 규칙 · PG-170 F27).
   *  opt 없음 = 전과 같다(칸 안 문단 = 빈칸 · 탭 · 줄바꿈 = 빈칸 - 공용 조각 htmlParts · 슬라이드 글 표기처럼 칸을 한 줄 글로 읽는 곳) */
  function toPlain(blocks, opt) {
    const lines = [], tsv = !!(opt && opt.tsv);
    const runsText = (runs) => (runs || []).filter((r) => !r.img && !r.ref && !r.seq).map((r) => r.t).join("");
    const field = (s) => (/[\t\n"]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s);
    // tsv(본문 범위 복사) = 범위 양 끝의 빈 문단 조각은 적지 않는다 - page.js bodyCopy 의 filled 와 같은 기준(표만 고른 범위면 칸 범위 복사와 같은 글 · 0.25.223 PG-170a). 가운데 빈 문단은 그대로
    const empty = (b) => b && b.type === "p" && !(b.runs || []).some((x) => x.img || String(x.t || "").trim());
    let list = blocks || [];
    if (tsv) { let i = 0, j = list.length; while (i < j && empty(list[i])) i++; while (j > i && empty(list[j - 1])) j--; list = list.slice(i, j); }
    for (const b of list) {
      if (b.type === "p") lines.push(runsText(b.runs));
      else if (b.type === "table" && tsv) for (const r of b.rows || []) lines.push((r.cells || []).map((c) => field((c.blocks || []).filter((x) => x && Array.isArray(x.runs)).map((x) => runsText(x.runs)).join("\n"))).join("\t"));
      else if (b.type === "table") for (const r of b.rows || []) lines.push((r.cells || []).map((c) => (c.blocks || []).map((x) => runsText(x.runs)).join(" ").replace(/[\t\n]/g, " ")).join("\t"));
      else if (b.type === "image" && b.caption) lines.push(b.caption);
    }
    return lines.join("\n");
  }

  root.NexaRich = { parse, fromHtml, toHtml, toPlain, imageSrcs, mapImages, hex, mm };
})(typeof window !== "undefined" ? window : globalThis);
