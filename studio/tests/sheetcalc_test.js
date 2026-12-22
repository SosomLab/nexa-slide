// 시트 수식 계산기(화면, sheetcalc.js) 시험 - sheetcalc_test.py 와 같은 사례 파일(sheetcalc_cases.json). 두 곳이 같은 값을 내야 한다.
const fs = require("fs"), path = require("path");
const C = require(path.join(__dirname, "..", "sheetcalc.js"));
const spec = JSON.parse(fs.readFileSync(path.join(__dirname, "sheetcalc_cases.json"), "utf8"));
const same = (a, b) => (typeof a === "number" && typeof b === "number" ? Math.abs(a - b) < 1e-9 : a === b);
const fails = [];
let ok = 0;
for (const [f, want] of spec.cases) {
  const doc = { sheets: JSON.parse(JSON.stringify(spec.sheets)), names: spec.names || {} };
  doc.sheets[0].cells[spec.at] = { f };
  C.recalc(doc);
  const got = doc.sheets[0].cells[spec.at].v;
  if (same(got, want)) ok++; else { fails.push(f); console.log(`FAIL ${f} → ${JSON.stringify(got)} (기대 ${JSON.stringify(want)})`); }
}
for (const sp of spec.spills || []) {  // 동적 배열 - 넘친 칸
  const doc = { sheets: JSON.parse(JSON.stringify(spec.sheets)), names: spec.names || {} };
  Object.assign(doc.sheets[0].cells, JSON.parse(JSON.stringify(sp.cells)));
  if (sp.tables) doc.sheets[0].tables = JSON.parse(JSON.stringify(sp.tables));
  if (sp.props) Object.assign(doc.sheets[0], JSON.parse(JSON.stringify(sp.props)));  // 탭 속성(숨긴 행 · 필터 - SUBTOTAL)
  C.recalc(doc);
  const cells = doc.sheets[0].cells, got = {};
  for (const k of Object.keys(sp.expect)) { const x = cells[k]; got[k] = x && typeof x === "object" ? (x.v === undefined ? null : x.v) : x === undefined ? null : x; }
  if (Object.entries(sp.expect).every(([k, w]) => same(got[k], w))) ok++; else { fails.push(sp.name); console.log(`FAIL ${sp.name} → ${JSON.stringify(got)} (기대 ${JSON.stringify(sp.expect)})`); }
}
const pv = spec.pivot || { arrays: [] }, a1 = (r, k) => { let s = ""; for (k++; k; k = Math.floor((k - 1) / 26)) s = String.fromCharCode(65 + ((k - 1) % 26)) + s; return s + (r + 1); };
for (const [f, grid] of pv.arrays) {  // GROUPBY·PIVOTBY - 넘친 배열 전체(엑셀 값)와 크기
  const doc = { sheets: [...JSON.parse(JSON.stringify(spec.sheets)), JSON.parse(JSON.stringify(pv.sheet)), { id: "t04", name: "F", cells: { A1: { f } } }], names: spec.names || {} };
  C.recalc(doc);
  const cells = doc.sheets[doc.sheets.length - 1].cells, val = (r, k) => { const x = cells[a1(r, k)], v = x && typeof x === "object" ? x.v : x; return v == null ? "" : v; };
  const got = grid.map((row, r) => row.map((_, k) => val(r, k))), extra = val(grid.length, 0) !== "" || val(0, grid[0].length) !== "";
  if (!extra && grid.every((row, r) => row.every((w, k) => same(got[r][k], w)))) ok++; else { fails.push(f); console.log(`FAIL ${f}\n  결과 ${JSON.stringify(got)}${extra ? " (더 넘침)" : ""}\n  기대 ${JSON.stringify(grid)}`); }
}
const ex = spec.excel || { cases: [] }, near = (a, b) => (typeof a === "number" && typeof b === "number" ? Math.abs(a - b) <= 1e-7 * Math.max(1, Math.abs(a), Math.abs(b)) : a === b);
for (const [f, want, g] of ex.cases) {  // 엑셀 실측(탭 Sheet1 의 H1) - 숫자는 상대 오차 1e-7
  const doc = { sheets: [JSON.parse(JSON.stringify(ex.sheet))] };
  doc.sheets[0].cells[ex.at] = { f };
  C.recalc(doc);
  const got = doc.sheets[0].cells[ex.at].v;
  if (near(got, want)) ok++; else { fails.push(f); console.log(`FAIL [엑셀 ${g}] ${f} → ${JSON.stringify(got)} (엑셀 ${JSON.stringify(want)})`); }
}
const cyc = { sheets: [{ id: "t01", name: "S", cells: { A1: { f: "=B1+1" }, B1: { f: "=A1+1" } } }] };
C.recalc(cyc);
if (cyc.sheets[0].cells.A1.v !== "#REF!") { fails.push("순환 참조"); console.log("FAIL 순환 참조 →", cyc.sheets[0].cells.A1.v); }
const nm = { sheets: [{ id: "t01", name: "S", cells: { A1: { f: "=없는이름*2", v: 42 } } }] };  // 이름 정의 없이 가져온 문서 - 엑셀 값을 #NAME? 로 덮지 않는다
C.recalc(nm);
if (nm.sheets[0].cells.A1.v !== 42) { fails.push("모르는 이름 - 엑셀 값 유지"); console.log("FAIL 모르는 이름 - 엑셀 값 유지 →", nm.sheets[0].cells.A1.v); }
const hl = { sheets: [{ id: "t01", name: "S", cells: { A1: "목록", A2: 3, B1: { f: '=IF(A2>0, HYPERLINK("#" & A1 & "!D" & A2, "◀"), "")' }, B2: { f: '=HYPERLINK("https://x.y")' }, B3: { f: "=B1" } } }] };  // HYPERLINK 주소(시트 화면 Ctrl+클릭) - 값은 보이는 글
C.recalc(hl);
const hlGot = [C.link(hl, "t01", "B1"), hl.sheets[0].cells.B1.v, C.link(hl, "t01", "B2"), hl.sheets[0].cells.B2.v, C.link(hl, "t01", "B3"), C.link(hl, "t01", "A1")];
if (JSON.stringify(hlGot) !== JSON.stringify(["#목록!D3", "◀", "https://x.y", "https://x.y", null, null])) { fails.push("HYPERLINK 주소"); console.log("FAIL HYPERLINK 주소 →", JSON.stringify(hlGot)); }
// 계산 범위(recalc opt.keep) - 수동 계산 · 시트 계산(Shift+F9) · 지금 계산(F9) · 휘발성 - sheetcalc_test.py calc_scope 와 같은 사례
{
  const chk = (name, got, want) => { if (JSON.stringify(got) !== JSON.stringify(want)) { fails.push(name); console.log(`FAIL ${name} → ${JSON.stringify(got)} (기대 ${JSON.stringify(want)})`); } };
  const mk = () => ({ sheets: [
    { id: "t01", name: "S", cells: { A1: 1, B1: { f: "=A1*2", v: 2 }, C1: { f: "=B1+1", v: 3 }, A3: { f: "=SEQUENCE(3)", v: 1 }, A4: { v: 2, sp: "A3" }, A5: { v: 3, sp: "A3" }, B3: { f: "=SUM(A3#)", v: 6 } } },
    { id: "t02", name: "T", cells: { A1: { f: "=S!B1*3", v: 6 } } }] });
  const v = (d, t, k) => { const x = d.sheets[t].cells[k]; return x && typeof x === "object" ? x.v : x; };
  const manual = (sh, k, raw) => raw.v !== undefined;  // 화면 수동 모드와 같은 기준(고친 수식 = v 없음)
  let d = mk(); d.sheets[0].cells.A1 = 5; C.recalc(d, { keep: manual });
  chk("수동 - 고친 칸에 딸린 수식은 그대로", [v(d, 0, "B1"), v(d, 0, "C1"), v(d, 1, "A1")], [2, 3, 6]);
  d.sheets[0].cells.D1 = { f: "=B1*10" }; C.recalc(d, { keep: manual });
  chk("수동 - 새로 넣은 수식은 지금 값(낡은 B1)으로 계산", v(d, 0, "D1"), 20);
  C.recalc(d);
  chk("지금 계산(F9) - 모두 다시", [v(d, 0, "B1"), v(d, 0, "C1"), v(d, 0, "D1"), v(d, 1, "A1")], [10, 11, 100, 30]);
  d = mk(); d.sheets[0].cells.A1 = 5; C.recalc(d, { keep: (sh) => sh.id !== "t02" });
  chk("시트 계산(Shift+F9) - 이 탭만, 다른 탭 수식은 저장값으로 읽음", [v(d, 0, "B1"), v(d, 1, "A1")], [2, 6]);
  d = mk(); d.sheets[0].cells.A1 = 5; C.recalc(d, { keep: (sh) => sh.id !== "t01" });
  chk("시트 계산 - 앞 탭만 하면 뒤 탭은 그대로", [v(d, 0, "B1"), v(d, 0, "C1"), v(d, 1, "A1")], [10, 11, 6]);
  d = mk(); d.sheets[0].cells.B3 = { f: "=SUM(A3#)*2" }; C.recalc(d, { keep: manual });
  chk("수동 - 다시 계산하지 않는 동적 배열의 넘친 값·범위(A3#)는 그대로", [v(d, 0, "B3"), v(d, 0, "A4"), d.sheets[0].cells.A5.sp], [12, 2, "A3"]);
  const vol = { sheets: [{ id: "t01", name: "S", cells: { A1: { f: "=RAND()" }, B1: { f: "=A1*0+1" } } }] };
  C.recalc(vol); const r1 = vol.sheets[0].cells.A1.v; C.recalc(vol, { keep: manual }); const r2 = vol.sheets[0].cells.A1.v; C.recalc(vol); const r3 = vol.sheets[0].cells.A1.v;
  chk("휘발성 - 수동에서는 그대로 · 지금 계산하면 바뀜", [r1 === r2, r1 !== r3, typeof r3 === "number" && r3 >= 0 && r3 < 1], [true, true, true]);
  chk("휘발성 함수 목록", C.VOLATILE.filter((f) => C.FUNCS.includes(f)), ["NOW", "TODAY", "RAND", "RANDBETWEEN", "OFFSET", "INDIRECT"]);
}
// 수식 글 기억(구문 트리가 recalc 사이에 남는다 - sheetcalc.js parseC) - 같은 문서를 연속으로 · 고친 뒤 · 이름 정의 / 표 / INDIRECT 글이 바뀐 뒤에도 값이 따라오는가
{
  const chk = (name, got, want) => { if (JSON.stringify(got) !== JSON.stringify(want)) { fails.push(name); console.log(`FAIL ${name} → ${JSON.stringify(got)} (기대 ${JSON.stringify(want)})`); } };
  const mk = () => ({ names: { 세율: "0.1", 범위: "S!$A$1:$A$3" }, sheets: [
    { id: "t01", name: "S", cells: { A1: 1, A2: 2, A3: 3, B1: "A1:A2",
      C1: { f: "=SUM(A1:A3)*세율" }, C2: { f: "=SUM(범위)" }, C3: { f: "=SUM(INDIRECT(B1))" }, C4: { f: "=SUM(표1[금액])" }, C5: { f: "=SUM({1,2,3})+SUM({1,2,3})" },
      C6: { f: "=SORT({3;1;2})" }, D6: { f: "=SUM(C6#)" }, C9: { f: "=LET(x,A1,x+1)" }, C10: { f: "=SUM(" }, C11: { f: "=SUM(" }, C12: { f: "=SUM({1,2,3})+SUM({1,2,3})" } },
      tables: [{ name: "표1", ref: "E1:E3", cols: ["금액"] }] }] });
  const dump = (d) => JSON.stringify(Object.entries(d.sheets[0].cells).map(([k, x]) => [k, x && typeof x === "object" ? x.v : x]));
  const d = mk(); d.sheets[0].cells.E2 = 10; d.sheets[0].cells.E3 = 20;
  C.recalc(d); const a = dump(d); C.recalc(d); const b = dump(d); C.recalc(d);
  chk("기억 - 연속 recalc 같은 값", [a === b, b === dump(d)], [true, true]);
  const v = (k) => d.sheets[0].cells[k].v;
  chk("기억 - 값", [v("C1"), v("C2"), v("C3"), v("C4"), v("C5"), v("C6"), d.sheets[0].cells.C7.v, v("D6"), v("C9"), v("C10"), v("C11"), v("C12")], [0.6, 6, 3, 30, 12, 1, 2, 6, 2, "#NAME?", "#NAME?", 12]);
  d.sheets[0].cells.C1 = { f: "=SUM(A1:A3)*세율*2" }; C.recalc(d);
  chk("기억 - 고친 수식", v("C1"), 1.2);
  d.names.세율 = "0.5"; d.names.범위 = "S!$A$1:$A$2"; C.recalc(d);
  chk("기억 - 이름 정의가 바뀌면 따라온다", [v("C1"), v("C2")], [6, 3]);
  d.sheets[0].cells.B1 = "A2:A3"; C.recalc(d);
  chk("기억 - INDIRECT 글이 바뀌면 따라온다", v("C3"), 5);
  d.sheets[0].tables = [{ name: "표1", ref: "E1:F3", cols: ["단가", "금액"] }]; d.sheets[0].cells.F2 = 7; d.sheets[0].cells.F3 = 8; C.recalc(d);
  chk("기억 - 표 구조가 바뀌면 따라온다", v("C4"), 15);
  const d2 = mk(); d2.names.세율 = "1"; C.recalc(d2);
  chk("기억 - 다른 문서(같은 수식 글)는 제 문서 값", [d2.sheets[0].cells.C1.v, d2.sheets[0].cells.C4.v], [6, 0]);
  const ev = C.evaluator(d), cells = ["A1", "B2", "C3", "H9"], srcs = ["=ROW()+COLUMN()", "SUM(A1:A3)*세율", "=INDIRECT(B1)", "=SUM(", "=C6#"];
  const same2 = (x, y) => JSON.stringify(x) === JSON.stringify(y);
  chk("evaluator = evalText(칸 자리 · 오류 · 넘친 범위)", cells.every((k) => srcs.every((s) => same2(ev("t01", k, s), C.evalText(d, "t01", k, s)))), true);
}
console.log(`사례 ${spec.cases.length + (spec.spills || []).length + pv.arrays.length + ex.cases.length}개 중 ${ok}개 같음`);
console.log("\n실패:", fails.length ? fails.join(", ") : "없음");
process.exit(fails.length ? 1 : 0);
