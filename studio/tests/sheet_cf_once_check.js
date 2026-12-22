// 조건부 서식 수식 규칙 한 번만 구문 분석(sheetcalc.js cfTemplate · cfTree · condEval) 동등성 시험 - 화면 · 서버 없이 node 로.
// 새 길(규칙마다 틀 하나 → 칸마다 상대 좌표만 옮긴 트리) = 옛 길(칸마다 shiftRefs 로 옮긴 글을 parse)인지 본다.
// ① 트리: 수식 풀 + 무작위 수식 × 옮김(음수 · 시트 끝 밖 · 큰 열)마다 cfShifted 트리 = parse(shiftRefs(…)) (틀이 없거나 그 칸만 옛 길이면 센다)
// ② 판정: 문서(탭 셋 · 표 [@열] · 이름 · 넘침) × 수식 규칙 × 범위(여러 조각 · 열/행 전체 · 끝)마다 condEval 결과(칸 단위) 새 길 = 옛 길(API.cfOld)
// ③ 보이는 글(opt.text)은 글로 견주는 규칙에서만 부른다 · 값만 보는 규칙은 부르지 않는다
// node studio/tests/sheet_cf_once_check.js
const path = require("path");
const C = require(path.join(__dirname, "..", "sheetcalc.js"));
let n = 0, bad = 0;
const J = JSON.stringify;
const ok = (name, cond, info) => { n++; if (!cond) bad++; if (!cond || process.env.VERBOSE || / 동등 - /.test(name)) console.log(`${cond ? "PASS" : "FAIL"} ${name}${cond ? "" : " :: " + (info || "")}`); };
const oldTree = (src, dr, dc) => { try { return C.parse(C.shiftRefs(src, dr, dc)); } catch (e) { return "ERR:" + (e && e.code); } };

// ---- 수식 풀
const POOL = [
  "AND($B2=6,C2=\"▶\")", "A1>3", "$A1>3", "A$1>3", "$A$1>3", "a1>3", "B2+$C$3*D$4-$E5", "SUM(A1:B3)>5", "SUM($A$1:B2)>5", "SUM(A$1:$B2)", "SUM($A1:B$5)",
  "SUM(B3:A1)", "COUNTIF(A:A,A1)>1", "COUNTIF($A:$A,$A1)>1", "SUM(2:3)>0", "SUM($2:3)", "SUM(B:A)", "'B탭'!A1>0", "B탭!$A1+B탭!B$2", "SUM('B탭'!A1:B2)",
  "세율*A1>1", "기준>A1", "[@값]>3", "표1[@값]>2", "ROW()=3", "COLUMN()=2", "MOD(ROW(),2)=0", "ROW(A1)>2", "COLUMN(B1)", "INDIRECT(\"A\"&ROW())>2", "INDIRECT(\"A1\")",
  "OFFSET(A1,1,1)>2", "OFFSET($A$1,ROW()-1,0)", "E1#", "SUM(E1#)>2", "E1#+A1", "LEN(\"A1\")=2", "\"B2\"=A1", "A1:INDEX(B1:B5,2)", "SUM(A1:INDEX(B1:B5,2))", "{1,2;3,4}", "SUM({1,2}*A1)",
  "A1+", "SUM(A1", "1D5", "1+.5", ".5E1", "1E1+A1", "A1 B1", "#REF!", "A1=#N/A", "-A1%", "-(A1)", "LET(x,A1,x+1)>2", "LAMBDA(x,x*2)(A1)>3", "IF(A1>2,B1,C1)", "NOT(ISBLANK(A1))",
  "A1<>\"\"", "TRUE", "1", "XFD1>0", "ZZZ1", "ZZY1", "A1048576", "$ZZZ$1+A1", "SUMPRODUCT((A1:A10>2)*1)>3", "AND(A1>1,'B탭'!$B$1<5,B$1)", "  A1  >  2  ", "=A1>2",
];
// 무작위 수식(정해진 씨앗)
let seed = 12345; const rnd = (k) => { seed = (seed * 1103515245 + 12345) & 0x7fffffff; return seed % k; };
const pick = (a) => a[rnd(a.length)];
const COLS = ["A", "B", "C", "D", "E", "F", "Z", "AA", "XFD", "ZZZ"];
const d = () => (rnd(2) ? "$" : "");
const cellRef = () => d() + pick(COLS) + d() + (1 + rnd(12));
const leaf = () => {
  switch (rnd(12)) {
    case 0: case 1: case 2: return cellRef();
    case 3: return cellRef() + ":" + cellRef();
    case 4: return d() + pick(COLS.slice(0, 8)) + ":" + d() + pick(COLS.slice(0, 8));
    case 5: return d() + (1 + rnd(9)) + ":" + d() + (1 + rnd(9));
    case 6: return pick(["'B탭'!", "B탭!", "C!"]) + cellRef();
    case 7: return String(rnd(10));
    case 8: return pick(["\"A1\"", "\"x\"", "TRUE", "세율", "[@값]", "ROW()", "COLUMN()", "{1,2}"]);
    case 9: return cellRef() + "#";
    case 10: return cellRef() + ":INDEX(" + cellRef() + ":" + cellRef() + ",1)";
    default: return "-" + cellRef();
  }
};
const expr = (depth) => {
  if (depth <= 0 || rnd(3) === 0) return leaf();
  switch (rnd(5)) {
    case 0: return expr(depth - 1) + pick(["+", "-", "*", "/", "&", "=", "<>", ">", "<=", "^"]) + expr(depth - 1);
    case 1: return pick(["SUM", "AND", "OR", "IF", "MAX", "COUNTIF", "ISBLANK", "N", "OFFSET", "INDIRECT"]) + "(" + Array.from({ length: 1 + rnd(3) }, () => expr(depth - 1)).join(",") + ")";
    case 2: return "(" + expr(depth - 1) + ")";
    case 3: return expr(depth - 1) + "%";
    default: return "-" + expr(depth - 1);
  }
};
const FUZZ = Array.from({ length: 3000 }, () => expr(3));

// ---- ① 트리 동등성
const SHIFTS = [[0, 0], [1, 0], [0, 1], [-1, 0], [0, -1], [5, 3], [-5, -3], [-12, 0], [0, -6], [100, 26], [-2, 1], [3, -30], [1048570, 0], [0, 18270], [0, 18300], [7, -1]];
const cnt = { cells: 0, same: 0, noTpl: 0, cellOld: 0, tpl: 0, formulas: 0 };
for (const src of [...POOL.map((s) => s.replace(/^=/, "")), ...FUZZ]) {
  cnt.formulas++;
  let tpl = false;
  for (const [dr, dc] of SHIFTS) {
    cnt.cells++;
    const t = C.cfShifted(src, dr, dc);
    if (t === undefined) { cnt.noTpl++; continue; }
    tpl = true;
    if (t === null) { cnt.cellOld++; continue; }
    const want = oldTree(src, dr, dc), same = J(t) === J(want);
    if (same) cnt.same++;
    else ok(`트리 ${src} (${dr},${dc})`, false, J(t) + " ≠ " + J(want));
  }
  if (tpl) cnt.tpl++;
}
ok(`트리 동등 - 수식 ${cnt.formulas}개(틀 ${cnt.tpl}) × 옮김 ${SHIFTS.length} = ${cnt.cells}칸: 같음 ${cnt.same} · 틀 없음(옛 길) ${cnt.noTpl} · 그 칸만 옛 길 ${cnt.cellOld}`, cnt.same + cnt.noTpl + cnt.cellOld === cnt.cells);
// 틀이 있어야 할 것(옛 길로 떨어지면 빠르지 않다)
for (const s of ["AND($B2=6,C2=\"▶\")", "A1>3", "SUM($A$1:B2)>5", "COUNTIF($A:$A,$A1)>1", "'B탭'!A1>0", "[@값]>3", "ROW()=3", "INDIRECT(\"A\"&ROW())>2", "OFFSET(A1,1,1)>2", "SUM({1,2}*A1)", "LET(x,A1,x+1)>2", "A1:INDEX(B1:B5,2)", "$A$1>3"])
  ok(`틀 있음 ${s}`, C.cfShifted(s, 1, 1) !== undefined);
// 옛 길로 떨어질 것
for (const s of ["E1#", "E1#+A1", "SUM(A1", "A1+", "1D5", "SUM(.5D1)"]) ok(`틀 없음(옛 길) ${s}`, C.cfShifted(s, 1, 1) === undefined);
ok("열이 세 글자를 넘으면 그 칸만 옛 길", C.cfShifted("ZZY1", 0, 5) === null && C.cfShifted("$ZZY1", 0, 5) !== null);
ok("시트 밖(위 · 왼쪽)은 #REF!", J(C.cfShifted("A1+1", -1, 0)) === J(["bin", "+", ["err", "#REF!"], ["lit", 1]]) && J(C.cfShifted("'B탭'!A1:B2", 0, -1)) === J(["err", "#REF!"]));
ok("절대 참조만이면 칸마다 같은 트리(새로 만들지 않음)", C.cfShifted("$A$1>3", 4, 4) === C.cfShifted("$A$1>3", 9, 2));
{
  const a = C.cfShifted("AND($A$1>0,B2)", 1, 0), b = C.cfShifted("AND($A$1>0,B2)", 2, 0);
  ok("바뀌지 않는 가지는 틀 것을 같이 씀", a[2][0] === b[2][0] && a[2][1] !== b[2][1]);
}

// ---- ② condEval 판정 동등성
const sheet1 = { id: "s1", name: "시트1", cells: {}, tables: [{ name: "표1", ref: "A1:C10", cols: ["이름", "값", "표시"] }] };
const vals = ["가", 3, 7, "▶", 6, "", 0, -2, "A1", true, 12.5, "#N/A"];
for (let r = 1; r <= 10; r++) for (const [j, col] of ["A", "B", "C", "D", "F"].entries()) { const v = vals[(r * 3 + j * 5) % vals.length]; if (v !== "") sheet1.cells[col + r] = { v }; }
sheet1.cells.A1 = { v: "이름" }; sheet1.cells.B1 = { v: "값" }; sheet1.cells.C1 = { v: "표시" };
sheet1.cells.E1 = { f: "SEQUENCE(3)" }; sheet1.cells.F2 = { f: "B2*2" };
const doc = { sheets: [sheet1, { id: "s2", name: "B탭", cells: { A1: { v: 1 }, A2: { v: 5 }, B1: { v: 4 }, B2: { v: 0 }, A3: { v: 9 } } }, { id: "s3", name: "C", cells: {} }], names: { 세율: "0.3", 기준: "$B$2" } };
C.recalc(doc);
const RANGES = ["B2:D6", "A1:F10", "C3", "B2:B6 D2:D6", "C3:D4 A1:B2", "A:B", "2:3", "E8:F10", "F10", "A1:A10"];
const ruleSrc = [...POOL, ...FUZZ.slice(0, 300)];
const dump = (m) => J([...m.entries()].sort((a, b) => a[0] - b[0]));
let rules = 0, diff = 0, hits = 0;
const evalBoth = (conds) => {
  C.cfOld = true; const a = dump(C.condEval(sheet1, conds, { rows: 10, cols: 6, doc, today: 46000 }));
  C.cfOld = false; const b = dump(C.condEval(sheet1, conds, { rows: 10, cols: 6, doc, today: 46000 }));
  return [a, b];
};
for (const f of ruleSrc) for (const range of RANGES) {
  rules++;
  const [a, b] = evalBoth([{ type: "formula", value: f, range, style: { fill: "#FF0000" } }]);
  if (a !== b) { diff++; ok(`판정 ${f} @ ${range}`, false, b + " ≠ " + a); }
  hits += (a.match(/fill/g) || []).length;
}
ok(`판정 동등 - 규칙 ${rules}개(수식 ${ruleSrc.length} × 범위 ${RANGES.length}) · 칠한 칸 ${hits} · 다름 ${diff}`, diff === 0);
{
  // 여러 규칙이 섞인 묶음(앞 규칙 우선 · 멈춤) - 같은 판정
  const conds = [{ type: "formula", value: "AND($B2=6,C2=\"▶\")", range: "A1:F10", style: { fill: "#111111" }, stop: true }, { type: "formula", value: "MOD(ROW(),2)=0", range: "A1:F10", style: { b: true, fill: "#222222" } },
    { type: "gt", value: 2, range: "B1:D10", style: { color: "#333333" } }, { type: "formula", value: "[@값]>3", range: "A2:C10", style: { i: true } }, { type: "scale", range: "B2:B10" }];
  const [a, b] = evalBoth(conds); ok("규칙 묶음(멈춤 · 우선 · 섞임) 같은 판정", a === b, b + " ≠ " + a);
}

// ---- ③ 보이는 글은 필요한 규칙에서만
{
  let calls = 0; const text = (r, c, v) => { calls++; return v == null ? "" : String(v); };
  const run = (cd) => { calls = 0; C.condEval(sheet1, [{ ...cd, range: "A1:F10", style: { fill: "#FF0000" } }], { rows: 10, cols: 6, doc, text, today: 46000 }); return calls; };
  for (const cd of [{ type: "formula", value: "A1>2" }, { type: "scale" }, { type: "bar" }, { type: "icons" }, { type: "top", value: 3 }, { type: "above" }, { type: "blank" }, { type: "error" }, { type: "date", value: "today" }, { type: "between", value: 1, value2: 5 }, { type: "gt", value: 3 }, { type: "eq", value: "7" }])
    ok(`보이는 글 안 부름 - ${cd.type}`, run(cd) === 0);
  for (const cd of [{ type: "dup" }, { type: "unique" }, { type: "text", value: "가" }, { type: "eq", value: "가" }, { type: "ne", value: "x" }])
    ok(`보이는 글 부름 - ${cd.type}`, run(cd) === 60);
}

console.log(`${bad ? "FAIL" : "PASS"} sheet_cf_once_check ${n - bad}/${n}`);
process.exit(bad ? 1 : 0);
