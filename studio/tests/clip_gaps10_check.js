// 클립보드 P3 4차(feat/clip-gaps10) 단위 검사 - 화면 · 서버 없이 nexa-clip.js(와 page.js 원문에서 뗀 함수)를 node 로 확인.
// ① PG-160(F16) 칸 선을 칸마다 · 변마다 - 읽기(htmlTable) · 쓰기(tableHtml) · portableOf · 받는 쪽(tableObj borders · 페이지 칸 border · 시트는 HTML 로) · 모두 같으면 rule 하나로(전과 같은 모형)
// node clip_gaps10_check.js
const fs = require("fs"), path = require("path"), dir = path.join(__dirname, "..");
let n = 0, bad = 0;
const ok = (name, cond, info) => { n++; if (!cond) { bad++; console.log("  실패", name, info === undefined ? "" : JSON.stringify(info).slice(0, 600)); } };
const same = (a, b) => JSON.stringify(a) === JSON.stringify(b);
const srcOf = (file) => fs.readFileSync(path.join(dir, file), "utf8");
function fnOf(src, name) {  // "  function name(" 부터 짝이 맞는 닫는 중괄호까지
  const i = src.indexOf("  function " + name + "("); if (i < 0) throw new Error("없음 " + name);
  let d = 0, j = src.indexOf("{", i);
  for (; j < src.length; j++) { if (src[j] === "{") d++; else if (src[j] === "}") { d--; if (!d) break; } }
  return src.slice(i, j + 1);
}
const store = {}; global.window = global;
global.localStorage = { setItem: (k, v) => { store[k] = String(v); }, getItem: (k) => (k in store ? store[k] : null) };
global.location = { pathname: "/w/ws1/studio/index.html", href: "http://h/w/ws1/studio/index.html" };
// 브라우저 없이 htmlTable 을 돌리는 DOM 흉내(nexa_clip_check.js 와 같은 것 - 표 · 칸 · style 만)
(function fakeDom() {
  const ent = (s) => s.replace(/&nbsp;/g, " ").replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&quot;/g, '"').replace(/&amp;/g, "&");
  const attrs = (a) => { const o = {}; const re = /([\w:-]+)\s*=\s*(?:'([^']*)'|"([^"]*)"|([^\s>]+))/g; let m; while ((m = re.exec(a))) o[m[1].toLowerCase()] = ent(m[2] !== undefined ? m[2] : m[3] !== undefined ? m[3] : m[4]); return o; };
  const BR = String.fromCharCode(1);
  const el = (tag, attrText, inner) => {
    const at = attrs(attrText || "");
    const find = (tg) => { const out = []; const re = new RegExp("<" + tg + "(\\s[^>]*)?>([\\s\\S]*?)</" + tg + ">", "gi"); let m; while ((m = re.exec(inner))) out.push(el(tg, m[1] || "", m[2])); return out; };
    const self = {
      tagName: tag.toUpperCase(), getAttribute: (k) => (k in at ? at[k] : null),
      get textContent() { return ent(inner.replace(/<[^>]+>/g, "")); },
      cloneNode: () => ({ querySelectorAll: () => [], textContent: ent(inner.replace(/<br[^>]*>/gi, BR).replace(/<[^>]+>/g, "")) }),
      querySelectorAll: (sel) => sel.split(",").map((x) => x.trim()).flatMap((tg) => (tg === "br" ? [] : find(tg))),
      querySelector: (sel) => self.querySelectorAll(sel)[0] || null,
    };
    if (tag === "table") {
      self.rows = find("tr").map((tr) => { tr.cells = tr.querySelectorAll("td, th"); return tr; });
      self.querySelectorAll = (sel) => (sel === "col" ? [...inner.matchAll(/<col(\s[^>]*)?>/gi)].map((m) => el("col", m[1] || "", "")) : find(sel));
    }
    return self;
  };
  global.DOMParser = class { parseFromString(h) {
    const tm = /<table(\s[^>]*)?>([\s\S]*?)<\/table>/i.exec(h), styles = [...h.matchAll(/<style[^>]*>([\s\S]*?)<\/style>/gi)].map((m) => ({ textContent: m[1] }));
    return { querySelector: (s) => (s === "table" && tm ? el("table", tm[1] || "", tm[2]) : null), querySelectorAll: (s) => (s === "style" ? styles : []) };
  } };
})();
// 전 판(비교용) - 환경 변수 CLIP_BASE = 전 판 studio 폴더(있을 때만 - 없으면 '전과 같다' 판정은 고정 기대값으로)
let OLD = null;
if (process.env.CLIP_BASE && fs.existsSync(path.join(process.env.CLIP_BASE, "nexa-clip.js"))) { require(path.join(process.env.CLIP_BASE, "nexa-clip.js")); OLD = global.NexaClip; delete global.NexaClip; }
require(path.join(dir, "nexa-clip.js"));
const C = global.NexaClip;
require(path.join(dir, "nexa-rich.js"));

// ---------------------------------------------------------------- ① PG-160(F16)
(function pg160() {
  const n0 = n, b0 = bad;
  // 변 하나 읽기 - 옛 꼴(색 글) · 새 꼴 · 선 없음 · 모름
  ok("① bdSide - 색 글 = 1px · {c,w,dash} · {w:0} = 선 없음 · 'none' · 모름(null · 이상한 값)",
    same(C.bdSide("#abc"), { c: "#aabbcc", w: 1 }) && same(C.bdSide({ c: "#C00000", w: 2, dash: "dash" }), { c: "#C00000", w: 2, dash: "dash" }) && same(C.bdSide({ w: 0 }), { w: 0 }) && same(C.bdSide("none"), { w: 0 })
    && C.bdSide(null) === null && C.bdSide("primary") === null && C.bdSide({ c: "red" }) === null && same(C.bdSide({ c: "#112233", dash: "wavy" }), { c: "#112233", w: 1 }));
  ok("① bdOfCss - Excel(.5pt windowtext) · 굵기/모양/색 · none · 굵기 0",
    same(C.bdOfCss(".5pt solid windowtext"), { c: "#000000", w: 0.67 }) && same(C.bdOfCss("1.5pt dashed #C00000"), { c: "#C00000", w: 2, dash: "dash" }) && same(C.bdOfCss("2px double rgb(0, 0, 255)"), { c: "#0000FF", w: 2, dash: "double" })
    && same(C.bdOfCss("none"), { w: 0 }) && same(C.bdOfCss("0 solid #000"), { w: 0 }) && C.bdOfCss("") === null && same(C.bdOfCss("thin solid #123456"), { c: "#123456", w: 1 }), [C.bdOfCss(".5pt solid windowtext"), C.bdOfCss("1.5pt dashed #C00000")]);

  // 쓰기 - 칸 bd 가 있는 칸만 네 변 따로 · 없는 칸은 전과 같은 border:1px solid rule
  const it = { kind: "table", rows: [["가", "나"], ["다", "라"]], cells: [[{ bd: { b: { c: "#C00000", w: 2 } } }, {}], [{ bd: { t: { w: 0 }, l: { c: "#0000FF", w: 1, dash: "dot" } } }, { b: true }]], rule: "#ECE8E8" };
  const h = C.tableHtml(it);
  ok("① tableHtml - 정한 변 = 그 선(pt · 모양) · 모르는 변 = rule 기본 선 · 선 없음 = none",
    h.includes("border-top:1px solid #ECE8E8;border-right:1px solid #ECE8E8;border-bottom:1.5pt solid #C00000;border-left:1px solid #ECE8E8")
    && h.includes("border-top:none;border-right:1px solid #ECE8E8;border-bottom:1px solid #ECE8E8;border-left:0.75pt dotted #0000FF") && (h.match(/border:1px solid #ECE8E8/g) || []).length === 2, h);
  const hb = C.tableHtml({ kind: "table", rows: [["가", "나"]], cells: [[{ bd: { t: "#FF0000", r: "#FF0000", b: "#FF0000", l: "#FF0000" } }, { b: true }]] }, { bare: true });
  ok("① tableHtml bare(시트로) - rule 없음 = 모르는 변은 적지 않음 · 옛 꼴(색 글) 변 = 0.75pt", hb.includes("border-top:0.75pt solid #FF0000;border-right:0.75pt solid #FF0000;border-bottom:0.75pt solid #FF0000;border-left:0.75pt solid #FF0000") && !/border:1px/.test(hb), hb);
  // 회귀 - bd 가 없으면 전과 같은 HTML(고정 기대값 + 전 판이 있으면 그것과도)
  const plainT = { kind: "table", rows: [["a", "b"]], cells: [[{ b: true }, {}]], colW: [80, 90], rule: "#ABCDEF" };
  ok("① tableHtml 회귀 - bd 없는 표 = border:1px solid rule 그대로", C.tableHtml(plainT).includes('style="border:1px solid #ABCDEF;padding:3pt 6pt;width:60pt;font-weight:bold"') && (!OLD || C.tableHtml(plainT) === OLD.tableHtml(plainT)), C.tableHtml(plainT));

  // 읽기 - 칸 style 의 border-* 를 변마다 · 모두 같으면 접힘(전과 같은 모형)
  const uni = "<table><tr><td style='border:.75pt solid #ECE8E8'>a</td><td style='border:.75pt solid #ECE8E8'>b</td></tr></table>";
  const U = C.htmlTable(uni);
  ok("① htmlTable - 모든 칸 같은 선 = bd 없음 · rule 그 색(전과 같음)", !!U && U.rule === "#ECE8E8" && U.rows[0].every((c) => !("bd" in c)) && (!OLD || same(U, OLD.htmlTable(uni))), U);
  const none = "<html><head><style>td{border:none}</style></head><body><table><tr><td>a</td><td>b</td></tr></table></body></html>";
  const N = C.htmlTable(none);
  ok("① htmlTable - 모든 칸 선 없음(Excel 의 빈 칸) = bd 없음 · rule 없음(전과 같음)", !!N && N.rule === null && N.rows[0].every((c) => !("bd" in c)) && (!OLD || same(N, OLD.htmlTable(none))), N);
  // Excel 꼴 - 합계 행 위 굵은 선 · 나머지는 얇은 선(가장 많은 색 = rule) · 한 칸은 선 없음
  const xl = "<html><head><style>.xl1{border:.5pt solid windowtext}\n.xl2{border-top:1.5pt solid #C00000;border-right:.5pt solid windowtext;border-bottom:.5pt solid windowtext;border-left:.5pt solid windowtext}\n.xl3{border:none}</style></head><body>"
    + "<table><tr><td class=xl1 style='border:.5pt solid #000000'>a</td><td class=xl1 style='border:.5pt solid #000000'>b</td></tr><tr><td class=xl2 style='border-right:.5pt solid #000000;border-bottom:.5pt solid #000000;border-left:.5pt solid #000000'>합</td><td class=xl3>c</td></tr></table></body></html>";
  const X = C.htmlTable(xl);
  // PG-202 - 보이는 선이 없는 자리가 있으면(선 없음 칸 c 의 오른쪽 · 아래 바깥 변) rule 없이 아는 변을 모두 칸 선으로(전에는 rule #000000 + 다른 변만)
  const thin = { c: "#000000", w: 0.67 }, all4 = (s) => ({ t: s, r: s, b: s, l: s });
  ok("① htmlTable - 칸마다 다르면 rule 없이 아는 변을 모두 칸 선으로(굵은 위 선 · 선 없음 - PG-202)", !!X && X.rule === null && same(X.rows[0][0].bd, all4(thin)) && same(X.rows[1][0].bd, { t: { c: "#C00000", w: 2 }, r: thin, b: thin, l: thin }) && same(X.rows[1][1].bd, all4({ w: 0 })), X && X.rows);
  // 0.25.224 PG-160d - 칸 style 에 색 없이 windowtext 만(실제 Excel) · 합계 행 위만 굵은 빨강 → rule #000000 로 접히고 그 변만 남음 · 모두 windowtext 같은 선 = rule 하나(전과 같은 꼴)
  const wt = "<html><head><style>.w1{border:.5pt solid windowtext}\n.w2{border-top:1.5pt solid #C00000;border-right:.5pt solid windowtext;border-bottom:.5pt solid windowtext;border-left:.5pt solid windowtext}</style></head><body>"
    + "<table><tr><td class=w1>a</td><td class=w1>b</td></tr><tr><td class=w2>합</td><td class=w2>c</td></tr></table></body></html>";
  const WT = C.htmlTable(wt), WU = C.htmlTable("<table><tr><td style='border:.5pt solid windowtext'>a</td><td style='border:.5pt solid windowtext'>b</td></tr></table>");
  ok("0.25.224 PG-160d htmlTable - windowtext 가는 선 + 한 변만 굵은 빨강 = rule #000000 · bd 는 그 행 위 변만 · 모두 windowtext = rule 하나 · bd 없음",
    !!WT && WT.rule === "#000000" && !("bd" in WT.rows[0][0]) && !("bd" in WT.rows[0][1]) && same(WT.rows[1][0].bd, { t: { c: "#C00000", w: 2 } }) && same(WT.rows[1][1].bd, { t: { c: "#C00000", w: 2 } })
    && !!WU && WU.rule === "#000000" && WU.rows[0].every((c) => !("bd" in c)), [WT && WT.rule, WT && WT.rows, WU]);
  // 오가기 - 모형 → HTML → 모형: 다른 변이 그대로 돌아온다
  const back = C.htmlTable(C.tableHtml(it));
  ok("① tableHtml → htmlTable 오가기 - 굵은 아래 선 · 점선 왼쪽 선 · 선 없음 위 선", !!back && back.rule === "#ECE8E8" && same(back.rows[0][0].bd, { b: { c: "#C00000", w: 2 } }) && same(back.rows[1][0].bd, { t: { w: 0 }, l: { c: "#0000FF", w: 1, dash: "dot" } }) && !("bd" in back.rows[1][1]), back && back.rows);
  // PG-202 - 표 rule(과 슬라이드 격자)은 보이는 선(맞닿은 변을 합친 것)이 모든 자리에 있을 때만(색 · 굵기는 섞여도 - 다른 변은 칸 bd)
  const td = (st, t) => `<td${st ? ` style='${st}'` : ""}>${t}</td>`, tbl = (rows) => "<table>" + rows.map((r) => "<tr>" + r.join("") + "</tr>").join("") + "</table>";
  const A1 = C.htmlTable(tbl([[td("border:1pt solid #FF0000", "a"), td("", "b")], [td("", "c"), td("", "d")]]));
  ok("PG-202 ⓐ 2×2 에서 한 칸에만 선 = rule 없음 · 그 칸 bd 만(전에는 rule #FF0000 · bd 없음 → 슬라이드 격자가 모든 칸에)", !!A1 && A1.rule === null && same(A1.rows[0][0].bd, all4({ c: "#FF0000", w: 1.33 })) && [A1.rows[0][1], A1.rows[1][0], A1.rows[1][1]].every((c) => !("bd" in c)), A1);
  const B1h = tbl([[td("border:.75pt solid #ECE8E8", "a"), td("border:.75pt solid #ECE8E8", "b")], [td("border:.75pt solid #ECE8E8", "c"), td("border:.75pt solid #ECE8E8", "d")]]), B1 = C.htmlTable(B1h);
  ok("PG-202 ⓑ 모든 변 같은 선 = 전과 같다(rule + bd 없음)", !!B1 && B1.rule === "#ECE8E8" && B1.rows.every((r) => r.every((c) => !("bd" in c))) && (!OLD || same(B1, OLD.htmlTable(B1h))), B1);
  // Word 꼴 - 맞닿은 변 한쪽을 none 으로 적어도 보이는 선은 모든 자리에 같다 → 전과 같다(rule + none 변만 칸 bd)
  const wd = "border:solid windowtext 1.0pt", W1h = tbl([[td(wd, "a"), td(wd + ";border-left:none", "b")], [td(wd + ";border-top:none", "c"), td(wd + ";border-top:none;border-left:none", "d")]]), W1 = C.htmlTable(W1h);
  ok("PG-202 ⓑ' Word 꼴(맞닿은 변 한쪽 none) = 전과 같다(rule #000000 · none 변만 bd)", !!W1 && W1.rule === "#000000" && !("bd" in W1.rows[0][0]) && same(W1.rows[0][1].bd, { l: { w: 0 } }) && same(W1.rows[1][0].bd, { t: { w: 0 } }) && same(W1.rows[1][1].bd, { t: { w: 0 }, l: { w: 0 } }) && (!OLD || same(W1, OLD.htmlTable(W1h))), W1);
  const C1 = C.htmlTable(tbl([[td("border:.75pt solid #FF0000", "a"), td("border:.75pt solid #0000FF", "b")], [td("border:.75pt solid #FF0000", "c"), td("border:.75pt solid #FF0000", "d")]]));
  ok("PG-202 ⓒ 모든 칸에 선 · 색이 둘 = rule 다수색(#FF0000) · 다른 색 칸만 bd(네 변 파랑)", !!C1 && C1.rule === "#FF0000" && same(C1.rows[0][1].bd, all4({ c: "#0000FF", w: 1 })) && [C1.rows[0][0], C1.rows[1][0], C1.rows[1][1]].every((c) => !("bd" in c)), C1);
  const ln = "border:.75pt solid #000000", E5 = C.htmlTable(tbl([[td(ln + ";border-bottom:2.25pt solid #000000", "a"), td(ln, "b")], [td(ln, "c"), td(ln, "d")]]));
  ok("PG-202 ⓔ 모든 변에 선 · 한 변만 굵음 = rule #000000 · 그 변만 bd(전과 같은 모형)", !!E5 && E5.rule === "#000000" && same(E5.rows[0][0].bd, { b: { c: "#000000", w: 3 } }) && [E5.rows[0][1], E5.rows[1][0], E5.rows[1][1]].every((c) => !("bd" in c)), E5);
  const D1 = C.htmlTable(tbl([[td("border-bottom:1pt solid #000000", "머리 가"), td("border-bottom:1pt solid #000000", "머리 나")], [td("", "c"), td("", "d")], [td("", "e"), td("", "f")]]));
  ok("PG-202 ⓓ 머리 행 아래 선만 = rule 없음 · 머리 칸 아래 변만 bd", !!D1 && D1.rule === null && D1.rows[0].every((c) => same(c.bd, { b: { c: "#000000", w: 1.33 } })) && D1.rows.slice(1).every((r) => r.every((c) => !("bd" in c))), D1);
  const E0 = C.bdEdges([[{ bd: all4("#111111") }, { bd: { t: "#111111", r: "#111111", b: "#111111" } }]]), E1 = C.bdEdges([[{}, {}]]), E2 = C.bdEdges([[{ t: "합", cs: 2, bd: all4("#111111") }, null]]);
  const E3 = C.bdEdges([[{ bd: all4("#111111") }, { bd: { ...all4("#111111"), b: { c: "#111111", w: 3 } } }]]), E4 = C.bdEdges([[{ bd: all4("#111111") }, {}]]);
  ok("PG-202 bdEdges - 맞닿은 변 한쪽만 선이어도 그 자리는 선 · 선 없는 표 = any 거짓 · 합친 칸 둘레 · 굵기가 섞여도 all · 빈 자리가 있으면 all 거짓",
    E0.any && E0.all && E0.one && !E1.any && !E1.all && E2.any && E2.all && E2.one && E3.all && !E3.one && E4.any && !E4.all, [E0, E1, E2, E3, E4]);

  // bdFold - 모든 칸 · 모든 변이 같으면 rule 로 접기(rule 없으면 그 색) · 하나라도 모르는 변이 있으면 접지 않음
  const g1 = [[{ bd: { t: "#111111", r: "#111111", b: "#111111", l: "#111111" } }, { bd: { t: { c: "#111111", w: 1 }, r: "#111111", b: "#111111", l: "#111111" } }]];
  const g2 = [[{ bd: { b: { c: "#111111", w: 3 } } }, {}]];
  ok("① bdFold - 모두 같은 선 = 지우고 rule · 한 칸만 정한 선 = 남김", C.bdFold(g1, null) === "#111111" && g1[0].every((c) => !("bd" in c)) && C.bdFold(g2, null) === null && same(g2[0][0].bd, { b: { c: "#111111", w: 3 } }), [g1, g2]);

  // portableOf - table-obj borders · 칸 bd → 칸 선 · borders 없으면 전과 같은 모형
  const tobj = { type: "table-obj", x: 0, y: 0, w: 200, h: 60, cols: [{ w: 1 }, { w: 1 }], rows: [{ h: 30, cells: ["가", "나"] }, { h: 30, cells: [{ v: "합", bd: { L: ["#00FF00", 3] } }, "끝"] }], style: { rule: "#ECE8E8" },
    borders: [[1, null, "T", "#C00000", 2], [0, 0, "B", "", 1]] };
  const P = C.portableOf([tobj]).list[0];
  ok("① portableOf - borders(행 전체 · 색 없음 = rule) · 칸 bd → 칸 선(px) · rule 기본 선과 같은 변은 뺌", P.rule === "#ECE8E8" && same(P.cells[1][0].bd, { t: { c: "#C00000", w: 2 }, l: { c: "#00FF00", w: 3 } }) && same(P.cells[1][1].bd, { t: { c: "#C00000", w: 2 } }) && !("bd" in P.cells[0][0]), P.cells);
  const tobj0 = { ...tobj, rows: [{ h: 30, cells: ["가", "나"] }, { h: 30, cells: ["합", "끝"] }] }; delete tobj0.borders;
  const P0 = C.portableOf([tobj0]).list[0];
  ok("① portableOf 회귀 - 칸 선 없는 표 = 전과 같은 모형", P0.cells.every((r) => r.every((c) => !("bd" in c))) && (!OLD || same(P0, OLD.portableOf([tobj0]).list[0])), P0);
  const tobjD = { ...tobj, rows: [{ h: 30, cells: [{ v: "가", bd: { T: ["#0000FF", 2, "dot"] } }, "나"] }, { h: 30, cells: ["합", "끝"] }], borders: [[1, null, "B", "#C00000", 2, "dash"], [1, 1, "R", "#C00000", 1, "solid"]] };
  const PD = C.portableOf([tobjD]).list[0];
  ok("① portableOf 선 종류(PG-134 ④) - 칸 bd 셋째 자리 · borders 여섯째 자리 dash · dot → 모형 dash(전에는 실선) · solid 는 실선", same(PD.cells[0][0].bd, { t: { c: "#0000FF", w: 2, dash: "dot" } }) && same(PD.cells[1][0].bd, { b: { c: "#C00000", w: 2, dash: "dash" } }) && same(PD.cells[1][1].bd, { r: { c: "#C00000", w: 1 }, b: { c: "#C00000", w: 2, dash: "dash" } }), PD.cells);

  // 받는 슬라이드 - tableObj: 칸 선 → 칸 bd { 변: [색, 굵기 px, 종류?] }(PG-134 ⑤ ⑥ - 0.26.8 칸 bd > 격자 · 전에는 덧씌우기 borders) · 선 없음 · 모르는 변은 싣지 않음 · 옛 꼴 그대로
  const bdOf = (t) => (t.rows || []).map((r) => (r.cells || []).map((c) => (c && typeof c === "object" && c.bd) || null));
  const T = C.tableObj({ kind: "table", rows: [["가", "나"]], cells: [[{ bd: { t: "#000", b: { c: "#FF0000", w: 2.67 }, l: { w: 0 } } }, { bd: { r: { c: "#123456", w: 1, dash: "dash" } } }]] });
  ok("① tableObj - 칸 bd 굵기 px · 선 없음은 뺌(격자선) · 긴 점선 · 점선은 셋째 자리로(PG-134 ④ - 전에는 실선) · 두 줄은 실선(슬라이드에 없음) · borders 없음", same(bdOf(T), [[{ T: ["#000000", 1], B: ["#FF0000", 2.67] }, { R: ["#123456", 1, "dash"] }]]) && !("borders" in T)
    && same(bdOf(C.tableObj({ kind: "table", rows: [["가"]], cells: [[{ bd: { t: { c: "#000000", w: 1, dash: "dot" }, b: { c: "#000000", w: 2, dash: "double" } } }]] })), [[{ T: ["#000000", 1, "dot"], B: ["#000000", 2] }]]), bdOf(T));
  ok("① bdOfSlide - 슬라이드 칸 선 셋째 자리 dash · dot 은 모형 dash 로 · 그 밖(solid · 모르는 값)은 실선", same(C.bdOfSlide({ T: ["#FF0000", 2, "dash"], B: ["#00FF00", 1, "dot"], L: ["#0000FF", 1, "solid"], R: ["#000000", 1] }, (c) => c), { t: { c: "#FF0000", w: 2, dash: "dash" }, r: { c: "#000000", w: 1 }, b: { c: "#00FF00", w: 1, dash: "dot" }, l: { c: "#0000FF", w: 1 } }), C.bdOfSlide({ T: ["#FF0000", 2, "dash"] }, (c) => c));
  const T0 = { kind: "table", rows: [["가"]], cells: [[{ bd: { t: "#000", b: { c: "#FF0000", w: 2 } } }]] };
  const oldBd = (o) => { const g = (o.rows || []).map((r) => (r.cells || []).map(() => null)); for (const [i, j, K, ...v] of o.borders || []) (g[i][j] = g[i][j] || {})[K] = v; return g; };  // 옛 결과(덧씌우기 borders)를 칸 bd 격자로 - 같은 선이 같은 칸 · 같은 변에
  ok("① tableObj 회귀 - 옛 꼴(색 글 · {c, w px}) = 전과 같은 선(자리만 borders → 칸 bd)", same(bdOf(C.tableObj(T0)), [[{ T: ["#000000", 1], B: ["#FF0000", 2] }]]) && (!OLD || same(bdOf(C.tableObj(T0)), oldBd(OLD.tableObj(T0)))));

  // 페이지 칸 border ↔ 모형
  const pb = C.bdOfPage({ top: "none", right: "thick", bottom: { w: 1.5, c: "#c00000", dash: "dash" }, left: { c: "#00ff00" } });
  ok("① bdOfPage - none · thick(1.5pt #333333) · {w pt, c, dash} · w 없음 = 0.5pt", same(pb, { t: { w: 0 }, r: { c: "#333333", w: 2 }, b: { c: "#C00000", w: 2, dash: "dash" }, l: { c: "#00FF00", w: 0.67 } }) && C.bdOfPage(null) === null && C.bdOfPage({}) === null, pb);
  ok("① pageOfBd - 모형 → 페이지 border(pt) · 오가기 · 모르는 변 없음", same(C.pageOfBd(pb), { top: "none", right: { w: 1.5, c: "#333333" }, bottom: { w: 1.5, c: "#C00000", dash: "dash" }, left: { w: 0.5, c: "#00FF00" } }) && same(C.pageOfBd("#FF0000"), { top: { w: 0.75, c: "#FF0000" }, right: { w: 0.75, c: "#FF0000" }, bottom: { w: 0.75, c: "#FF0000" }, left: { w: 0.75, c: "#FF0000" } }) && C.pageOfBd(null) === null, C.pageOfBd(pb));
  ok("① bdOfSlide - { T: [색, px] } → 모형(px) · 못 푼 색은 뺌", same(C.bdOfSlide({ T: ["#C00000", 2], B: ["primary", 1], L: ["#000000", 0] }, (v) => (/^#/.test(v) ? v : null)), { t: { c: "#C00000", w: 2 }, l: { w: 0 } }));

  // 페이지 받기 - portableTableBlock(page.js 원문) = nexa-rich 표 + 모형 칸 bd → 칸 border(합친 칸 자리 맞춤)
  const src = srcOf("page.js");
  let seq = 0;
  const mk = new Function("NexaClip", "window", "newId", "rid", "BASE", `${fnOf(src, "portableTableBlock")}; return portableTableBlock;`);
  const ptb = mk(C, { NexaRich: global.NexaRich }, () => "b" + ++seq, (p) => p + ++seq, "");
  const pit = { kind: "table", rows: [["가", "", "다"], ["라", "마", "바"]], spans: [{ r: 0, c: 0, rs: 1, cs: 2 }], cells: [[{ b: true }, {}, { bd: { b: { c: "#C00000", w: 2 } } }], [{}, { bd: { t: { w: 0 } } }, {}]], colW: [50, 50, 50], rule: "#999999" };
  const tb = ptb(pit);
  const cellAt = (ri, k) => tb && tb.rows[ri] && tb.rows[ri].cells[k];
  ok("① 페이지 portableTableBlock - 칸 bd → border(합친 칸 뒤 자리 · 선 없음) · 나머지 칸은 border 없음", !!tb && same(cellAt(0, 1).border, { bottom: { w: 1.5, c: "#C00000" } }) && same(cellAt(1, 1).border, { top: "none" }) && !cellAt(0, 0).border && !cellAt(1, 0).border, tb && tb.rows.map((r) => r.cells.map((c) => c.border || null)));
  const tb0 = ptb({ ...pit, cells: [[{ b: true }, {}, {}], [{}, {}, {}]] });
  ok("① 페이지 portableTableBlock 회귀 - 칸 선 없으면 border 없음", !!tb0 && tb0.rows.every((r) => r.cells.every((c) => !c.border)));

  console.log(`  ① PG-160 칸 선 칸마다: ${n - n0 - (bad - b0)}/${n - n0}`);
})();

// ---------------------------------------------------------------- ② PG-170(F27 뒤 절반) 메모장 글이 개체로 붙지 않게 - rec.html
async function pg170() {
  const n0 = n, b0 = bad;
  const dt = (m) => ({ getData: (k) => m[k] || "" });
  const base = { id: "abc123", kind: "slide", ws: "", data: [{ id: "e1" }], portable: [], plain: "같은 글\n둘째", t: Date.now() };
  const mark = '<div data-nexa-clip="abc123"></div><p>같은 글</p>';
  C.put({ ...base, html: true });
  ok("② 메모장 꼴(text/plain 만 · 같은 글) = 개체 아님 - loose 여도", C.match(dt({ "text/plain": "같은 글\r\n둘째\r\n" })) === null && C.match(dt({ "text/plain": "같은 글\n둘째" }), true) === null);
  ok("② 표식 있는 HTML = 개체(loose 든 아니든)", (C.match(dt({ "text/html": mark, "text/plain": "x" })) || {}).id === "abc123" && (C.match(dt({ "text/html": mark }), true) || {}).id === "abc123");
  ok("② loose + 표식 없는 HTML(다듬어진 HTML) + 같은 글 = 개체 · loose 아니면 아님(전과 같음)", (C.match(dt({ "text/html": "<p>같은 글</p>", "text/plain": "같은 글\n둘째" }), true) || {}).id === "abc123" && C.match(dt({ "text/html": "<p>같은 글</p>", "text/plain": "같은 글\n둘째" })) === null);
  C.put({ ...base });
  ok("② 옛 rec(표시 없음) + text/plain 만 = 전과 같이 개체", (C.match(dt({ "text/plain": "같은 글\n둘째" })) || {}).id === "abc123" && (C.match(dt({ "text/plain": "같은 글\n둘째" }), true) || {}).id === "abc123");
  C.put({ ...base, html: false });
  ok("② HTML 쓰기 실패(html: false) + text/plain 만 = 글 일치로 개체 · 다른 글 = 아님", (C.match(dt({ "text/plain": "같은 글\n둘째" })) || {}).id === "abc123" && C.match(dt({ "text/plain": "다른 글" })) === null);
  C.put({ ...base, html: true, t: Date.now() - 13 * 3600 * 1000 });
  ok("② 오래된 복사(12시간) - 표식이면 개체 · 글만이면 아님(전과 같음)", (C.match(dt({ "text/html": mark })) || {}).id === "abc123" && C.match(dt({ "text/html": "<p>x</p>", "text/plain": base.plain }), true) === null);

  // 복사 길마다 표시 - nexa-objects attach(가짜 문서): copy 이벤트(setData) · 메뉴 복사(clipboard.write 성공 / 실패 → writeText 폴백 / write 없음 → writeText / 클립보드 없음)
  require(path.join(dir, "nexa-objects.js"));
  const keepLoc = global.location; global.location = { pathname: "/studio/index.html" };
  const mkDoc = (nav) => { const H = {}; const doc = { addEventListener: (t, f) => { (H[t] = H[t] || []).push(f); }, removeEventListener: () => {}, activeElement: null, defaultView: { navigator: nav, addEventListener() {}, removeEventListener() {}, Blob: class { constructor(p) { this.p = p; } }, ClipboardItem: function (o) { this.o = o; } } };
    const layer = { ownerDocument: doc, addEventListener() {}, removeEventListener() {}, querySelectorAll: () => [] }; return { doc, layer, fire: (t, e) => { for (const f of H[t] || []) f(e); return e; } }; };
  const ev = (type, data) => { const m = { ...(data || {}) }; return { type, target: { closest: () => null }, clipboardData: { getData: (k) => m[k] || "", setData: (k, v) => { m[k] = v; } }, _m: m, preventDefault() {}, stopPropagation() {}, stopImmediatePropagation() {} }; };
  const att = (D) => { const a = NexaObjects.attach({ layers: [D.layer], el: () => null, rect: () => ({ x: 0, y: 0, w: 1, h: 1 }), scale: () => 1, hit: () => null, preview() {}, commit() {}, toast() {},
    kind: "slide", copy: (ids) => ids.map((id) => ({ id })), paste: (d) => d.map((x) => x.id), portable: (ids) => ids.map((id) => ({ kind: "text", x: 0, y: 0, w: 10, h: 10, text: "글 " + id })), text: (ids) => ids.map((id) => "글 " + id).join("\n"), remove() {} }); a.select(["e1"]); return a; };
  const wait = (ms) => new Promise((r) => setTimeout(r, ms));
  const keepNav = Object.getOwnPropertyDescriptor(global, "navigator");
  Object.defineProperty(global, "navigator", { value: {}, configurable: true });  // 그림 더하기(writeWithPng)는 끔 - 이 판정은 rec 표시만 본다
  const D1 = mkDoc({}); att(D1); const c1 = D1.fire("copy", ev("copy"));
  ok("② copy 이벤트 - text/html 을 쓰고 rec.html = true · 그 뒤 메모장 꼴(글만)은 개체 아님", C.get().html === true && /data-nexa-clip/.test(c1._m["text/html"] || "") && C.match(dt({ "text/plain": c1._m["text/plain"] })) === null && (C.match(dt(c1._m)) || {}).id === C.get().id, C.get());
  let wrote = 0, texts = 0;
  const a2 = att(mkDoc({ clipboard: { write: () => { wrote++; return Promise.resolve(); }, writeText: () => { texts++; return Promise.resolve(); } } }));
  a2.copy(false); const r2a = C.get().html; await wait(10);
  ok("② 메뉴 복사 - 쓰기 전 false · clipboard.write 가 끝나면 true", r2a === false && C.get().html === true && wrote === 1 && texts === 0, [r2a, C.get().html, wrote, texts]);
  const a3 = att(mkDoc({ clipboard: { write: () => Promise.reject(new Error("권한")), writeText: () => { texts++; return Promise.resolve(); } } }));
  a3.copy(false); await wait(10);
  ok("② 메뉴 복사 - write 실패 → writeText(글만) 폴백 = html false(글 일치로 알아봄)", C.get().html === false && texts === 1 && (C.match(dt({ "text/plain": "글 e1" })) || {}).id === C.get().id, [C.get().html, texts]);
  const a4 = att(mkDoc({ clipboard: { writeText: () => { texts++; return Promise.resolve(); } } }));
  a4.copy(false); await wait(10);
  ok("② 메뉴 복사 - write 없음 → writeText = html false", C.get().html === false && texts === 2);
  const a5 = att(mkDoc({})); a5.copy(false); await wait(10);
  ok("② 메뉴 복사 - 클립보드 없음 = html false", C.get().html === false);
  // 쓰기가 끝나기 전에 다른 복사가 오면 앞 복사의 표시를 새 rec 에 덮지 않는다
  let fin = null; const a6 = att(mkDoc({ clipboard: { write: () => new Promise((r) => { fin = r; }), writeText: () => Promise.resolve() } }));
  a6.copy(false); C.put({ ...base, id: "zzz999", html: false }); fin(); await wait(10);
  ok("② 메뉴 복사 - 그 사이 다른 복사가 보관되면 그 rec 은 그대로", C.get().id === "zzz999" && C.get().html === false);
  if (keepNav) Object.defineProperty(global, "navigator", keepNav); else delete global.navigator;
  global.location = keepLoc;
  console.log(`  ② PG-170 메모장 글 개체 아님: ${n - n0 - (bad - b0)}/${n - n0}`);
}

// ③ svgPng 시간 상한(0.25.224) - 그림이 onload · onerror 를 끝내 부르지 않아도 상한이 지나면 null(svgPics 가 lost 로 센다)
async function svgLimit() {
  const keepDoc = global.document, keepImg = global.Image; let made = 0;
  global.document = { createElement: () => ({}) }; global.Image = function () { made++; };  // 콜백을 끝내 부르지 않는 가짜 그림
  const t0 = Date.now(); const r = await C.svgPng('<svg xmlns="http://www.w3.org/2000/svg" width="10" height="10"></svg>', 10, 10, 40); const dt = Date.now() - t0;
  ok("③ svgPng - 콜백이 오지 않으면 상한(40ms) 뒤 null", r === null && made === 1 && dt >= 35 && dt < 2000, [r, made, dt]);
  if (keepDoc === undefined) delete global.document; else global.document = keepDoc;
  if (keepImg === undefined) delete global.Image; else global.Image = keepImg;
}

// ④ 0.25.225 W14 - 시트 parseHtmlTable 의 엑셀 꼴 판정(out.excel)이 실물 Word HTML(머리에 xmlns:x …office:excel)을 엑셀로 보지 않는다
function wordNotExcel() {
  const src = srcOf("sheet.js"), m = /^\s*out\.excel = (.+);$/m.exec(src);
  if (!m) { ok("④ sheet.js out.excel 줄을 찾음", false); return; }
  const isXl = new Function("html", "return " + m[1] + ";");
  const WORD = '<html xmlns:o="urn:schemas-microsoft-com:office:office" xmlns:w="urn:schemas-microsoft-com:office:word" xmlns:x="urn:schemas-microsoft-com:office:excel"><head><meta name=ProgId content=Word.Document></head><body><p class=MsoNormal>머리</p><table class=MsoNormalTable><tr><td>항목</td><td>값</td></tr></table><p class=MsoNormal>꼬리</p></body></html>';
  const XL = '<html xmlns:o="urn:schemas-microsoft-com:office:office" xmlns:x="urn:schemas-microsoft-com:office:excel"><head><meta name=ProgId content=Excel.Sheet></head><body><table><tr><td>1</td></tr></table></body></html>';
  ok("④ W14 실물 Word HTML(xmlns:x 있음) = 엑셀 아님", isXl(WORD) === false);
  ok("④ 엑셀 HTML = 엑셀 · 웹 표 = 아님 · ProgId 없는 mso-number-format = 엑셀(전과 같음)", isXl(XL) === true && isXl("<table><tr><td>1</td></tr></table>") === false && isXl('<td style="mso-number-format:0">1</td>') === true);
}

pg170().then(svgLimit).then(wordNotExcel).then(() => {
  console.log(`${n - bad}/${n} ${bad ? "실패 있음" : "통과"}`);
  process.exit(bad ? 1 : 0);
});
