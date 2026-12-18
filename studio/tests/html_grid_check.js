// html_grid_check.js - HTML 표 읽기 특성 고정 시험(PG-159 · F15). 서버 · 브라우저 · 클립보드 없이 node 로.
//   같은 HTML 표를 읽는 길(페이지 칸 parseHtmlGrid · 페이지 본문 NexaRich.fromHtml · 슬라이드 NexaClip.htmlTable(+ htmlGrid 글 격자) · 시트 parseHtmlTable)에
//   고정 예제(fixtures/html_grid/*.html)를 넣은 출력이 기준선(fixtures/html_grid/baseline.json)과 글자 그대로 같은지 본다 - 공용 낮은 층으로 옮기는 리팩터링이 동작을 바꾸지 않았다는 증거.
//   DOM 이 필요한 읽기는 mini_dom.js(저장소의 NexaRich.parse 위의 작은 DOM)로 돌린다 - 브라우저와 똑같지는 않지만 바꾸기 전 · 뒤를 같은 DOM 으로 견준다.
//   page.js · sheet.js 의 읽기는 원문에서 함수를 떼어(fnOf) 돌린다(화면 없이).
// 실행: node studio/tests/html_grid_check.js            - 기준선과 견줌(다르면 예제 · 읽기마다 첫 차이를 보이고 실패)
//       node studio/tests/html_grid_check.js --update   - 기준선을 지금 출력으로 다시 쓴다(리팩터링 중에는 쓰지 않는다 - 기준선은 바꾸기 전 출력)
//       node studio/tests/html_grid_check.js --fixtures - 이 앱이 내보내는 표 HTML 예제(own_*.html)를 코드로 다시 만든다(NexaClip.tableHtml · NexaRich.toHtml)
"use strict";
const fs = require("fs"), path = require("path");
const DIR = path.join(__dirname, ".."), FIX = path.join(__dirname, "fixtures", "html_grid"), BASE = path.join(FIX, "baseline.json");
const store = {}; global.window = global;
global.localStorage = { setItem: (k, v) => { store[k] = String(v); }, getItem: (k) => (k in store ? store[k] : null) };
global.location = { pathname: "/w/ws1/studio/index.html", href: "http://h/w/ws1/studio/index.html" };
global.DOMParser = require("./mini_dom.js").DOMParser;
global.NexaCalc = { FUNCS: ["SUM", "AVERAGE", "MAX", "MIN", "IF"] };
if (fs.existsSync(path.join(DIR, "nexa-htmlgrid.js"))) require(path.join(DIR, "nexa-htmlgrid.js"));
require(path.join(DIR, "nexa-table.js"));
require(path.join(DIR, "nexa-rich.js"));
require(path.join(DIR, "nexa-clip.js"));
const C = global.NexaClip, R = global.NexaRich;

function fnOf(src, name) {  // "  function name(" 부터 짝이 맞는 닫는 중괄호까지 | null - 글 · 정규식 · 주석 · 템플릿 글 안의 중괄호는 세지 않는다
  const i = src.indexOf("\n  function " + name + "("); if (i < 0) return null;
  let d = 0, j = src.indexOf("{", i), prev = "";
  const tpl = [];  // 템플릿 글 안 ${ } 깊이
  for (; j < src.length; j++) {
    const ch = src[j];
    if (ch === "/" && src[j + 1] === "/") { j = src.indexOf("\n", j); continue; }
    if (ch === "/" && src[j + 1] === "*") { j = src.indexOf("*/", j + 2) + 1; continue; }
    if (ch === "\"" || ch === "'") { for (j++; src[j] !== ch; j++) if (src[j] === "\\") j++; prev = "a"; continue; }
    if (ch === "`" || (ch === "}" && tpl.length && tpl[tpl.length - 1] === d)) {
      if (ch === "}") { tpl.pop(); d--; }
      for (j++; src[j] !== "`"; j++) { if (src[j] === "\\") j++; else if (src[j] === "$" && src[j + 1] === "{") { j++; d++; tpl.push(d); break; } }
      prev = "a"; continue;
    }
    if (ch === "/" && /[(,=:[!&|?{};+\-*%<>~^]|^$|return$/.test(prev)) {  // 정규식
      let cls = false; for (j++; j < src.length; j++) { const c = src[j]; if (c === "\\") { j++; continue; } if (c === "[") cls = true; else if (c === "]") cls = false; else if (c === "/" && !cls) break; }
      prev = "a"; continue;
    }
    if (ch === "{") d++; else if (ch === "}") { d--; if (!d) break; }
    if (!/\s/.test(ch)) prev = /[\w$]/.test(ch) ? (/\w/.test(prev) ? prev + ch : ch).slice(-6) : ch;
  }
  return src.slice(i + 1, j + 1);
}
const pick = (file, names, ret, pre) => {
  const src = fs.readFileSync(path.join(DIR, file), "utf8"), code = names.map((n) => fnOf(src, n)).filter(Boolean).join("\n");
  return new Function((pre || "") + code + "\nreturn " + ret + ";")();
};
// 페이지 칸 격자 · 시트 표 읽기 - 원문에서 뗀다(낮은 층으로 옮긴 뒤에도 같은 이름 · 도우미가 없으면 건너뛴다)
const parseHtmlGrid = pick("page.js", ["parseHtmlGrid"], "parseHtmlGrid");
if (fs.existsSync(path.join(DIR, "sheetborder.js"))) require(path.join(DIR, "sheetborder.js"));  // 시트 칸 테두리 규칙(SB.fromCss · pack - PG-194)
const parseHtmlTable = pick("sheet.js", ["fmtOfMso", "bdOfCss", "parseHtmlTable"], "parseHtmlTable", "const defSize = () => 11;\nconst SB = globalThis.NexaSheetBd;\n");

const READERS = {
  "clip.htmlTable": (h) => C.htmlTable(h),
  "clip.htmlTable.face": (h) => C.htmlTable(h, { face: true }),
  "clip.htmlGrid": (h) => C.htmlGrid(h),
  "page.parseHtmlGrid": (h) => { const g = parseHtmlGrid(h); return g ? { grid: [...g], spans: g.spans } : g; },
  "rich.fromHtml": (h) => { let n = 0; return R.fromHtml(h, { id: (p) => p + (++n) }); },
  "sheet.parseHtmlTable": (h) => { const g = parseHtmlTable(h); return g ? { grid: [...g], excel: g.excel, cols: g.cols, rows: g.rows, fx: g.fx, fxAll: g.fxAll } : g; },
};
const run = (fn, h) => { try { const v = fn(h); return v === undefined ? "undefined" : JSON.parse(JSON.stringify(v)); } catch (e) { return { error: String(e && e.message) }; } };

// ---------------------------------------------------------------- 이 앱이 내보내는 표 HTML 예제 만들기
function makeOwn() {
  const hd = { bg: "#2F4250", c: "#FFFFFF", b: true, al: "center", va: "middle", size: 10, ff: "맑은 고딕" }, bd = { c: "#1F1B1B", al: "left", va: "top", size: 10 };
  const it = { kind: "table", rows: [["머리 A", "머리 B", "머리 C"], ["가\n나", "<1> & 2", "12"], ["합침", "", "끝"], ["세로", "x", "y"], ["", "z", "w"]],
    cells: [[hd, hd, hd], [bd, { ...bd, i: true, bd: { b: { c: "#C00000", w: 2, dash: "dash" } } }, { ...bd, al: "right" }], [bd, bd, { ...bd, bg: "#FFF2CC" }], [bd, bd, bd], [bd, bd, { ...bd, bd: { t: { w: 0 }, l: "#0000FF" } }]],
    colW: [100, 200, 60], rowH: [24, 48, 24, 24, 24], spans: [{ r: 2, c: 0, rs: 1, cs: 2 }, { r: 3, c: 0, rs: 2, cs: 1 }], rule: "#ECE8E8" };
  fs.writeFileSync(path.join(FIX, "own_tablehtml.html"), "<html><body><!--StartFragment-->" + C.tableHtml(it) + "<!--EndFragment--></body></html>\n");
  fs.writeFileSync(path.join(FIX, "own_tablehtml_bare.html"), C.tableHtml({ ...it, rule: undefined }, { bare: true }) + "\n");
  const p = (t, x) => ({ id: "p" + t, type: "p", ...(x || {}), runs: [{ t, ...((x && x.run) || {}) }] });
  const tb = { id: "t1", type: "table", cols: [30, 40, 30], rows: [
    { id: "r1", head: true, cells: [{ id: "c1", fill: "#D9E1F2", blocks: [p("머리", { run: { b: true } })] }, { id: "c2", colspan: 2, valign: "middle", blocks: [p("가로 합침", { align: "center" })] }] },
    { id: "r2", cells: [{ id: "c3", rowspan: 2, blocks: [p("첫 문단"), p("둘째", { run: { i: true, c: "#C00000" } })] }, { id: "c4", blocks: [p("1,000", { align: "right" })] }, { id: "c5", border: { b: "#FF0000" }, blocks: [p("")] }] },
    { id: "r3", cells: [{ id: "c6", blocks: [p("밑줄", { run: { u: true } })] }, { id: "c7", blocks: [p("크게", { run: { size: 14, font: "Consolas" } })] }] }] };
  const ph = R.toHtml([p("앞 글"), tb, p("뒤 글")], {});
  fs.writeFileSync(path.join(FIX, "own_page_range.html"), ph + "\n");
  fs.writeFileSync(path.join(FIX, "own_page_range_nomark.html"), ph.replace(/\sdata-nexa-page="[^"]*"/g, "").replace(/\sdata-nexa-base="[^"]*"/g, "") + "\n");
  console.log("이 앱 표 HTML 예제를 다시 만들었습니다: own_tablehtml · own_tablehtml_bare · own_page_range · own_page_range_nomark");
}

// ---------------------------------------------------------------- 견주기 · 기준선
function outputs() {
  const files = fs.readdirSync(FIX).filter((f) => f.endsWith(".html")).sort(), out = {};
  for (const f of files) { const h = fs.readFileSync(path.join(FIX, f), "utf8"); out[f] = {}; for (const [k, fn] of Object.entries(READERS)) out[f][k] = run(fn, h); }
  return out;
}
const firstDiff = (a, b) => { const x = JSON.stringify(a), y = JSON.stringify(b); let i = 0; while (i < x.length && x[i] === y[i]) i++; return { at: i, base: x.slice(Math.max(0, i - 60), i + 80), now: y.slice(Math.max(0, i - 60), i + 80) }; };
const arg = process.argv[2] || "";
if (arg === "--fixtures") { makeOwn(); process.exit(0); }
const now = outputs();
if (arg === "--update") { fs.writeFileSync(BASE, JSON.stringify(now, null, 1) + "\n"); console.log("기준선을 썼습니다:", Object.keys(now).length, "예제 ×", Object.keys(READERS).length, "읽기"); process.exit(0); }
if (!fs.existsSync(BASE)) { console.log("FAIL 기준선 없음 - --update 로 먼저 만든다"); process.exit(1); }
const base = JSON.parse(fs.readFileSync(BASE, "utf8"));
let pass = 0, fail = 0; const per = {};
for (const f of Object.keys(base)) for (const k of Object.keys(base[f])) {
  per[k] = per[k] || { ok: 0, n: 0 }; per[k].n++;
  const got = now[f] ? now[f][k] : "(예제 없음)";
  if (JSON.stringify(got) === JSON.stringify(base[f][k])) { pass++; per[k].ok++; }
  else { fail++; console.log("FAIL", f, k, JSON.stringify(firstDiff(base[f][k], got))); }
}
for (const f of Object.keys(now)) if (!(f in base)) { fail++; console.log("FAIL 기준선에 없는 예제", f, "(--update 는 리팩터링 전에만)"); }
// 낮은 층 자체(nexa-htmlgrid.js) - 출처 판정 · Excel 메타 · 덮인 자리 표시(기준선 밖 · 낮은 층이 생긴 뒤에만)
if (global.NexaHtmlGrid) {
  const HG = global.NexaHtmlGrid, rd = (f) => fs.readFileSync(path.join(FIX, f), "utf8"), chk = (name, cond, info) => { if (cond) pass++; else { fail++; console.log("FAIL 낮은 층", name, JSON.stringify(info)); } };
  const want = { "excel_basic.html": "excel", "excel_overflow.html": "excel", "word_basic.html": "word", "word_mixed.html": "word", "ppt_table.html": "ppt", "own_sheet_copy.html": "own", "own_page_range.html": "own", "web_thead.html": "web", "gsheets.html": "web" };
  const got = Object.fromEntries(Object.keys(want).map((f) => [f, HG.srcOf(rd(f))]));
  chk("출처 판정(srcOf)", JSON.stringify(got) === JSON.stringify(want), got);
  chk("Word 는 Excel 아님 · Excel 꼴 = isExcel", !HG.isExcel(rd("word_basic.html")) && HG.isExcel(rd("excel_basic.html")) && HG.isExcel(rd("own_sheet_copy.html")) && !HG.isExcel(rd("web_thead.html")));
  const g = HG.htmlGrid(rd("excel_basic.html"), { css: "clip", text: "flat" }), at = (r, c) => g.grid[r][c];
  chk("Excel 메타 · 병합 원점 · 덮인 자리", !!g && g.rows === 4 && g.cols === 3 && at(1, 1).xl.num === "1234" && at(3, 2).xl.str === "'0012" && at(2, 0).rs === 2 && at(3, 0).of === at(2, 0) && at(2, 2).of === at(2, 1) && at(0, 0).st["font-weight"] === "700" && at(2, 0).text === "세로\n병합", g && g.cells.map((x) => [x.r, x.c, x.rs, x.cs]));
  const o = HG.htmlGrid(rd("excel_overflow.html"), { span: { ignore: "inline" } });
  chk("엑셀 넘친 글(mso-ignore) = cs 1 · 자리 3 · 옆 자리는 덮임", !!o && o.cells[0].cs === 1 && o.cells[0].occ === 3 && o.cells[0].ign === true && o.grid[0][2].of === o.cells[0]);
  const th = HG.htmlGrid(rd("web_thead.html"));
  chk("thead · tfoot 행 · th 표시", !!th && th.rows === 4 && th.cells[0].th && !th.cells[3].th && th.grid[3][1].of === th.grid[3][0]);
  {  // 슬라이드 글 격자 NexaClip.htmlGrid - 엑셀 넘친 글(인라인 · 규칙의 mso-ignore:colspan)은 htmlTable 과 같은 기준으로 병합 아님(cs 1 · 자리만) - 글 격자 = Excel 에서 보이는 칸 자리
    const real = HG.htmlGrid, seen = []; HG.htmlGrid = (h, o) => { const r = real(h, o); seen.push(r); return r; };
    try {
      const t1 = C.htmlGrid(rd("excel_overflow.html")), c1 = seen.pop().cells[0];
      const t2 = C.htmlGrid("<style>.xl9{mso-ignore:colspan}</style><table><tr><td colspan=2 class=xl9>긴 글</td></tr><tr><td>a</td><td>b</td></tr></table>"), c2 = seen.pop().cells[0];
      const t3 = C.htmlGrid("<table><tr><td colspan=2>진짜 병합</td></tr><tr><td>a</td><td>b</td></tr></table>"), c3 = seen.pop().cells[0];
      chk("글 격자(NexaClip.htmlGrid) - 넘친 글은 병합 아님(인라인 · 규칙) · 진짜 병합은 그대로", c1.ign && c1.cs === 1 && c1.occ === 3 && JSON.stringify(t1[0]) === JSON.stringify(["넘쳐 보이는 아주 긴 제목 글", "", ""]) && t1[1][0] === "1,234.50"
        && c2.ign && c2.cs === 1 && JSON.stringify(t2) === JSON.stringify([["긴 글", ""], ["a", "b"]]) && !c3.ign && c3.cs === 2 && JSON.stringify(t3) === JSON.stringify([["진짜 병합", ""], ["a", "b"]]), { t1, t2, t3, c1: [c1.cs, c1.occ, c1.ign], c2: [c2.cs, c2.ign], c3: [c3.cs, c3.ign] });
    } finally { HG.htmlGrid = real; }
  }
  {  // 시트 규칙("sheet") - 쉼표 목록의 선택자마다 규칙 적용 · 태그 규칙(td)은 넣지 않음 · @media 안 규칙은 읽지 않음 · td.num 꼴은 끝 .클래스로(전과 같음)
    const s = HG.htmlGrid("<style><!--td {font-size:20pt} .a, .b {color:red} td.n {text-align:right} @media print { .a { color:blue } }--></style><table><tr><td class=a>1</td><td class=b>2</td><td class=n>3</td><td>4</td></tr></table>", { css: "sheet" });
    const cs = s ? s.cells.map((x) => x.css) : [];
    chk("시트 규칙 - 쉼표 목록 전부 · 태그 규칙 없음 · @media 무시", cs.length === 4 && /color:red/.test(cs[0]) && /color:red/.test(cs[1]) && !/blue/.test(cs.join("")) && /text-align:right/.test(cs[2]) && !/font-size/.test(cs.join("")), cs);
    const w = parseHtmlTable(rd("web_class.html"));
    chk("시트 parseHtmlTable - 쉼표 목록 앞 선택자(.hd) 칸도 서식", !!w && JSON.stringify(w[0][0].style) === JSON.stringify(w[0][1].style) && w[0][0].style.fill === "#004080", w && w[0]);
  }
  {  // x:str(PG-185) - 엑셀이 글이라고 적은 칸 = 글 그대로(앞의 0 유지) · 숫자 칸은 그대로 · 수식 칸의 x:str(글 결과값)은 수식을 살린다
    const e = parseHtmlTable(rd("excel_basic.html"));
    const f = parseHtmlTable("<html xmlns:x=\"urn:schemas-microsoft-com:office:excel\"><table><tr><td x:str=\"'0012\">0012</td><td x:num=\"7\">7</td><td x:str=\"ab\" x:fmla=\"=A1&amp;&quot;b&quot;\">ab</td><td x:str>0034</td></tr></table></html>");
    chk("시트 x:str = 글 칸(asText · 숫자 원값 없음) · x:num 칸 그대로 · 수식 칸의 x:str 은 글 아님", !!e && e[3][2].text === "0012" && e[3][2].asText === true && e[3][2].num === undefined && e[1][1].num === 1234 && !e[1][1].asText
      && !!f && f[0][0].asText === true && f[0][1].num === 7 && !f[0][1].asText && !f[0][2].asText && f[0][3].asText === true, { e: e && [e[3][2], e[1][1]], f: f && f[0] });
  }
  {  // span 읽기 하나(PG-185 ③) - 속성 글을 HTML 규칙으로 · 네 읽기가 같은 병합을 만든다(전에는 슬라이드 "3px" = 1 · 슬라이드 · 시트는 끝을 넘는 rowspan 만큼 행이 늘었다)
    const S = (c, r, i, n) => { const v = HG.spanAttrs(c, r, i, n); return [v.cs, v.rs]; };
    const got = [S("3px", " 2", 0, 5), S("0", "0", 1, 4), S("abc", null, 0, 3), S("5000", "-2", 0, 3), S(null, "9", 2, 4), S("2", "0", 0), S(undefined, "70000")];
    chk("spanAttrs - 3px = 3 · colspan 0 = 1 · rowspan 0 = 표 끝까지 · 못 읽음 = 1 · colspan 1000 까지 · 끝을 넘으면 끝까지 · 행 수 없으면 자르지 않음(65534 까지)",
      JSON.stringify(got) === JSON.stringify([[3, 2], [1, 3], [1, 1], [1000, 1], [1, 2], [2, 1], [1, 65534]]), got);
    const h = "<table><tr><td rowspan=\"4\" colspan=\"2px\">A</td><td>b</td></tr><tr><td>c</td></tr></table>";
    const t = C.htmlTable(h), gr = C.htmlGrid(h), pg = parseHtmlGrid(h), rb = R.fromHtml(h, { id: (p) => p }).blocks[0], sh = parseHtmlTable(h);
    const four = { slide: t && [t.rows.length, t.rows[0].length, t.rows[0][0].rs, t.rows[0][0].cs], grid: gr && [gr.length, gr[0].length], page: pg && [pg.length, pg[0].length, JSON.stringify(pg.spans)],
      rich: rb && [rb.rows.length, rb.rows[0].cells[0].rowspan, rb.rows[0].cells[0].colspan], sheet: sh && [sh.length, sh[0].length, JSON.stringify(sh[0][0].span)] };
    chk("네 읽기 같은 병합 - 끝을 넘는 rowspan 은 표 끝까지(2행) · colspan \"2px\" = 2(3열)", JSON.stringify(four) === JSON.stringify({ slide: [2, 3, 2, 2], grid: [2, 3], page: [2, 3, JSON.stringify([{ r: 0, c: 0, cs: 2, rs: 2 }])], rich: [2, 2, 2], sheet: [2, 3, "[2,2]"] }), four);
  }
  chk("place - DOM 이 아닌 나무(자체 칸 목록 · span 함수)", JSON.stringify(HG.place([["a", "b"], ["c"]], (tr) => tr, (td) => (td === "a" ? { rs: 2, cs: 1 } : { rs: 1, cs: 1 })).cells.map((x) => [x.td, x.r, x.c])) === JSON.stringify([["a", 0, 0], ["b", 0, 1], ["c", 1, 1]]));
}
for (const [k, v] of Object.entries(per)) console.log((v.ok === v.n ? "PASS " : "FAIL ") + k + " " + v.ok + "/" + v.n);
console.log(fail ? `FAIL html_grid ${pass}/${pass + fail}` : `PASS html_grid ${pass}/${pass}`);
process.exit(fail ? 1 : 0);
