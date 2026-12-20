// 표시 형식 엔진(화면, nexa-numfmt.js) 시험 - numfmt_test.py 와 같은 사례 파일(numfmt_cases.json). 두 곳이 같은 글 · 같은 색을 내야 한다.
const fs = require("fs"), path = require("path");
const NF = require(path.join(__dirname, "..", "nexa-numfmt.js"));
const spec = JSON.parse(fs.readFileSync(path.join(__dirname, "numfmt_cases.json"), "utf8"));
const fails = [];
let ok = 0, unsure = 0;
const val = (v) => (v && typeof v === "object" && v.err ? { code: v.err } : v);
for (const k of spec.cases) {
  const r = NF.format(val(k.v), k.f), want = k.c || null;
  if (k.unsure) unsure++;
  if (r.text === k.t && (r.color || null) === want) ok++;
  else { fails.push(k.f); console.log(`FAIL ${JSON.stringify(k.f)} ${JSON.stringify(k.v)} → ${JSON.stringify(r.text)} ${r.color || ""} (기대 ${JSON.stringify(k.t)} ${want || ""})`); }
}
for (const [id, code] of spec.builtin) { if (NF.builtin(id) === code) ok++; else { fails.push("builtin " + id); console.log(`FAIL builtin(${id}) → ${NF.builtin(id)}`); } }
for (const [code, want] of spec.isDate) { if (NF.isDate(code) === want) ok++; else { fails.push("isDate " + code); console.log(`FAIL isDate(${code}) → ${NF.isDate(code)}`); } }
// 캐시 - 같은 코드는 같은 해석 결과
if (NF.compile("#,##0.00") === NF.compile("#,##0.00")) ok++; else { fails.push("cache"); console.log("FAIL 캐시"); }
console.log(`numfmt(js): ${ok} 통과 · ${fails.length} 실패 · 사례 ${spec.cases.length}(unsure ${unsure})`);
process.exit(fails.length ? 1 : 0);
