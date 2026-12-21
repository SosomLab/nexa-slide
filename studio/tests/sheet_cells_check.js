// 셀 단위 삽입 · 삭제(sheet.js cellShift · cellBlock) = 서버 sheet_struct.shift_cells 골든 - 화면 · 서버 없이 sheet.js 원문에서 함수를 떼어 node 로.
// 사례 = tests/sheet_struct_cases.json 의 '셀 단위' 사례(파이썬 sheet_struct_test.py 가 같은 사례를 본다 - JS = Python)
// node studio/tests/sheet_cells_check.js
const fs = require("fs"), path = require("path"), dir = path.join(__dirname, "..");
let n = 0, bad = 0;
const J = JSON.stringify;
const eq = (name, got, want) => { n++; const ok = J(got) === J(want); if (!ok) bad++; console.log(`${ok ? "PASS" : "FAIL"} ${name}${ok ? "" : " :: " + J(got) + " ≠ " + J(want)}`); };
const src = fs.readFileSync(path.join(dir, "sheet.js"), "utf8");
function fnOf(name) {
  const i = src.indexOf("  function " + name + "("); if (i < 0) throw new Error("없음 " + name);
  let d = 0, j = src.indexOf("{", i);
  for (; j < src.length; j++) { if (src[j] === "{") d++; else if (src[j] === "}") { d--; if (!d) break; } }
  return src.slice(i, j + 1);
}
const line = (start) => { const i = src.indexOf(start); if (i < 0) throw new Error("없음 " + start); return src.slice(i, src.indexOf("\n", i)); };
const block = (start, stop) => { const i = src.indexOf(start); const j = src.indexOf(stop, i); if (i < 0 || j < 0) throw new Error("없음 " + start); return src.slice(i, j + stop.length); };
const code = [line("const colName = (c) =>"), line("const colIndex = (s) =>"), line("const key = (r, c) =>"), line("const parseRef = (s) =>"), fnOf("parseRange"), line("const rangeName = (g) =>"),
  fnOf("refParts"), line("const refText = (p) =>"), block("const REF_TOK = new RegExp([", '"uiy");'), fnOf("rewriteFormula"), fnOf("cellBlock"), fnOf("cellShift")].join("\n");
const F = new Function(`${code}\nreturn { cellShift, cellBlock };`)();
const OPS = { insertCellsDown: ["r", 1], deleteCellsUp: ["r", -1], insertCellsRight: ["c", 1], deleteCellsLeft: ["c", -1] };
const cases = JSON.parse(fs.readFileSync(path.join(__dirname, "sheet_struct_cases.json"), "utf8")).filter((c) => c.ops.some((o) => o.op in OPS));
for (const c of cases) {
  const deck = JSON.parse(J(c.doc));
  for (const o of c.ops) { const [axis, sign] = OPS[o.op], sh = deck.sheets.find((s) => s.id === o.tab); F.cellShift(deck, sh, axis, o.at, sign * o.n, o.lo, o.hi); }
  eq(`골든 - ${c.name}`, deck, c.expect);
}
eq("골든 사례가 셋 이상", cases.length >= 3, true);
eq("막기 - 표가 걸치면 까닭 · 안에 통째로 들면 막지 않음", [F.cellBlock({ tables: [{ name: "표1", ref: "A1:D5" }] }, "r", 2, 1, 2), F.cellBlock({ tables: [{ name: "표1", ref: "B1:C5" }] }, "r", 2, 1, 2), F.cellBlock({ tables: [{ name: "표1", ref: "A1:D1" }] }, "r", 2, 1, 2)], ["표(표1)", null, null]);
eq("배선 - 셀 삽입/삭제 창(insDelDialog)의 셀 밀기 네 가지 → cellsOp → shiftCells · 구조 작업(S.struct)으로 서버에", [
  /const INS_OPTS = \[\["right", [^\]]*\], \["down", /.test(src) && /const DEL_OPTS = \[\["left", [^\]]*\], \["up", /.test(src),
  /if \(p\.cells\) cellsOp\(g, p\.cells\)/.test(fnOf("insDelDialog")), /shiftCells\(g, how\)/.test(fnOf("cellsOp")),
  /op: \{ right: "insertCellsRight", down: "insertCellsDown", left: "deleteCellsLeft", up: "deleteCellsUp" \}\[how\]/.test(fnOf("shiftCells"))], [true, true, true, true]);
// ---- 칸 안 일부 글자 서식(runs) 표시 - sheet.js runsHtml(가져온 엑셀 rich text 왕복 보존)
const RH = new Function(`${line("const esc = (s) =>")}\n${fnOf("runsHtml")}\nreturn runsHtml;`)();
const runs = [{ t: "굵게", b: true }, { t: "<빨강>", c: "#FF0000", size: 14 }, { t: "끝" }];
eq("runsHtml - 조각마다 span(굵게 · 색 · pt) · 서식 없는 조각은 글만 · 글은 막음", RH({ v: "굵게<빨강>끝", runs }, "굵게<빨강>끝", false), '<span style="font-weight:700">굵게</span><span style="color:#FF0000;font-size:14pt">&lt;빨강&gt;</span>끝');
eq("runsHtml - 고친 글(runs 와 다름) · 수식 · 넘침 조각 · 보이는 글이 다르면 한 덩어리", [RH({ v: "다른 글", runs }, "다른 글", false), RH({ v: "굵게<빨강>끝", f: "=A1", runs }, "굵게<빨강>끝", false), RH({ v: "굵게<빨강>끝", runs }, "굵게<빨강>끝", true), RH({ v: "굵게<빨강>끝", runs }, "굵게", false)],
  ["다른 글", "굵게&lt;빨강&gt;끝", "굵게&lt;빨강&gt;끝", "굵게"]);
eq("runsHtml - 글꼴 이름에 위험한 글자는 버린다 · 위 첨자", RH({ v: "ab", runs: [{ t: "a", font: "x;y" }, { t: "b", sup: true }] }, "ab", false), 'a<span style="vertical-align:super;font-size:smaller">b</span>');
eq("배선 - setInput 이 글을 바꾸면 runs 를 버린다", /if \(o\.runs && \(o\.f \|\| o\.v !== cellObj\(sh, k\)\.v\)\) delete o\.runs;/.test(fnOf("setInput")), true);
console.log(`${bad ? "실패" : "통과"} ${n - bad}/${n}`);
if (bad) process.exit(1);
