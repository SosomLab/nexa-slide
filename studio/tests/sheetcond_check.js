// 조건부 서식 판정(화면, sheetcalc.js condEval) - sheetcond_cases.json 의 결과를 JSON 으로 낸다. sheetcalc_test.py 가 파이썬(cond_eval) 결과 · 기대값과 대조한다.
const fs = require("fs"), path = require("path");
const C = require(path.join(__dirname, "..", "sheetcalc.js"));
const spec = JSON.parse(fs.readFileSync(path.join(__dirname, "sheetcond_cases.json"), "utf8"));
const colName = (c) => { let s = ""; for (c++; c; c = Math.floor((c - 1) / 26)) s = String.fromCharCode(65 + ((c - 1) % 26)) + s; return s; };
const out = { shift: spec.shift.map(([f, dr, dc]) => C.shiftRefs(f, dr, dc)), cases: [] };
for (const k of spec.cases) {
  const sh = JSON.parse(JSON.stringify(spec.sheet)), m = C.condEval(sh, k.conds, { today: spec.today, rows: 7 }), got = {};
  for (const [key, o] of [...m.entries()].sort((a, b) => a[0] - b[0])) got[colName(key % 4096) + (Math.floor(key / 4096) + 1)] = o;
  out.cases.push(got);
}
process.stdout.write(JSON.stringify(out));
