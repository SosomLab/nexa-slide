// 표 → 범위로 변환할 때 같이 지울 탭 필터 판정(sheetx.js tableFilterOwned) - 화면 · 서버 없이 원문에서 함수를 떼어 node 로.
// 표가 건 필터 = 표 범위 또는 요약 행을 뺀 머리+본문 범위(요약 행을 켜면 필터는 요약 행 앞까지). 따로 건 다른 범위 필터는 남긴다.
// node studio/tests/sheet_table_filter_check.js
const fs = require("fs"), path = require("path"), dir = path.join(__dirname, "..");
let n = 0, bad = 0;
const J = JSON.stringify;
const eq = (name, got, want) => { n++; const ok = J(got) === J(want); if (!ok) bad++; console.log(`${ok ? "PASS" : "FAIL"} ${name}${ok ? "" : " :: " + J(got) + " ≠ " + J(want)}`); };
const src = fs.readFileSync(path.join(dir, "sheetx.js"), "utf8");
function fnOf(name) {
  const i = src.indexOf("  function " + name + "("); if (i < 0) throw new Error("없음 " + name);
  let d = 0, j = src.indexOf("{", i);
  for (; j < src.length; j++) { if (src[j] === "{") d++; else if (src[j] === "}") { d--; if (!d) break; } }
  return src.slice(i, j + 1);
}
const owned = new Function(`${fnOf("tableFilterOwned")}\nreturn tableFilterOwned;`)();
const col = (c) => String.fromCharCode(65 + c), rangeName = (g) => `${col(g.c1)}${g.r1 + 1}:${col(g.c2)}${g.r2 + 1}`;
const g6 = { r1: 0, c1: 0, r2: 5, c2: 1 };
eq("요약 행 표(A1:B6) + 필터 A1:B5(요약 행 제외) → 지운다", owned({ ref: "A1:B5", rows: ["3"] }, { ref: "A1:B6", totals: true }, g6, rangeName), true);
eq("요약 행 표 + 필터 = 표 범위 → 지운다", owned({ ref: "A1:B6" }, { ref: "A1:B6", totals: true }, g6, rangeName), true);
eq("요약 행 없는 표 + 같은 범위 필터 → 지운다", owned({ ref: "A1:B6" }, { ref: "A1:B6" }, g6, rangeName), true);
eq("요약 행 없는 표 + 한 줄 짧은 필터 → 남긴다(따로 건 필터)", owned({ ref: "A1:B5" }, { ref: "A1:B6" }, g6, rangeName), false);
eq("다른 범위 필터 → 남긴다", owned({ ref: "D1:E9" }, { ref: "A1:B6", totals: true }, g6, rangeName), false);
eq("필터 없음 → false", owned(undefined, { ref: "A1:B6" }, g6, rangeName), false);
eq("배선 - tableToRange 가 tableFilterOwned 로 필터를 지운다", /if \(tableFilterOwned\(sh\.filter, t, g, x\.rangeName\)\) delete sh\.filter;/.test(fnOf("tableToRange")), true);
console.log(`${bad ? "실패" : "통과"} ${n - bad}/${n}`);
if (bad) process.exit(1);
