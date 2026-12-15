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
  ok("① htmlTable - 칸마다 다르면 rule 과 같은 변은 빼고 다른 변만(굵은 위 선 · 선 없음)", !!X && X.rule === "#000000" && !("bd" in X.rows[0][0]) && same(X.rows[1][0].bd, { t: { c: "#C00000", w: 2 } }) && same(X.rows[1][1].bd, { t: { w: 0 }, r: { w: 0 }, b: { w: 0 }, l: { w: 0 } }), X && X.rows);
  // 오가기 - 모형 → HTML → 모형: 다른 변이 그대로 돌아온다
  const back = C.htmlTable(C.tableHtml(it));
  ok("① tableHtml → htmlTable 오가기 - 굵은 아래 선 · 점선 왼쪽 선 · 선 없음 위 선", !!back && back.rule === "#ECE8E8" && same(back.rows[0][0].bd, { b: { c: "#C00000", w: 2 } }) && same(back.rows[1][0].bd, { t: { w: 0 }, l: { c: "#0000FF", w: 1, dash: "dot" } }) && !("bd" in back.rows[1][1]), back && back.rows);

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

  // 받는 슬라이드 - tableObj: 칸 bd → borders [행, 열, 변, 색, 굵기 px] · 선 없음 · 모르는 변은 싣지 않음 · 옛 꼴 그대로
  const T = C.tableObj({ kind: "table", rows: [["가", "나"]], cells: [[{ bd: { t: "#000", b: { c: "#FF0000", w: 2.67 }, l: { w: 0 } } }, { bd: { r: { c: "#123456", w: 1, dash: "dash" } } }]] });
  ok("① tableObj - borders 굵기 px · 선 없음은 뺌(격자선) · 점선은 실선으로(슬라이드에 없음)", same(T.borders, [[0, 0, "T", "#000000", 1], [0, 0, "B", "#FF0000", 2.67], [0, 1, "R", "#123456", 1]]), T.borders);
  const T0 = { kind: "table", rows: [["가"]], cells: [[{ bd: { t: "#000", b: { c: "#FF0000", w: 2 } } }]] };
  ok("① tableObj 회귀 - 옛 꼴(색 글 · {c, w px}) = 전과 같은 borders", same(C.tableObj(T0).borders, [[0, 0, "T", "#000000", 1], [0, 0, "B", "#FF0000", 2]]) && (!OLD || same(C.tableObj(T0), OLD.tableObj(T0))));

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

console.log(`${n - bad}/${n} ${bad ? "실패 있음" : "통과"}`);
process.exit(bad ? 1 : 0);
