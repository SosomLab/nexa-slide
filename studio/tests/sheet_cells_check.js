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
eq("배선 - 행·열 메뉴에 셀 넣기 · 지우기 네 가지 · 구조 작업(S.struct)으로 서버에", [/label: "셀 삽입 - 오른쪽으로 밀기", act: \(\) => shiftCells\(g, "right"\)/.test(src), /op: \{ right: "insertCellsRight", down: "insertCellsDown", left: "deleteCellsLeft", up: "deleteCellsUp" \}\[how\]/.test(fnOf("shiftCells"))], [true, true]);
console.log(`${bad ? "실패" : "통과"} ${n - bad}/${n}`);
if (bad) process.exit(1);
