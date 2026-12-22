// 부분 재계산 차등 시험(sheetcalc.js recalc opt.retain 의 부분 길 - 바뀐 칸에 기대는 수식만 다시 계산) - 화면 · 서버 없이 node 로.
// 절대 조건: 부분 길의 결과 = 전체 재계산의 결과. 문서 A 는 recalc(A, {retain:true})(부분 길) · A 의 계산 전 깊은 사본 B 는 incOff 로 전체 계산 →
// 모든 탭 모든 칸(값 · sp · 생김/없어짐)과 반환값(바뀐 칸 수)을 깊게 비교한다. 시각 · 난수는 고정값으로 바꿔 끼운다(편집마다 다른 값 - 늘 다시 계산을 시험).
// 문서 풀 = sheetcalc_cases.json(칸 사례 · 넘침 · 피벗 · 엑셀 실측 · 이름) · sheetcond_cases.json + 생성기(사슬 · 누적 합 · 열 전체 · 조회 · 동적 배열 · 표 · 이름 · 탭 간 · 순환 · 문서 직접 읽기 · 시각/난수 · 띠 경계 · 큰 범위).
// 편집(씨앗 고정): 상수 · 형 바꾸기 · 수식 · 지우기 · 서식만 있는 칸 · 탭 크기 밖 · 넘침 자리 · 숨긴 행 · 필터 · 이름 · 표 범위 · 탭 이름/추가/삭제 · 새 객체(실행 취소 흉내 · 옛 상태) · 여러 칸 · forget · keep 계산.
// node studio/tests/sheet_calc_inc_check.js [--edits N(문서마다 · 기본 200)] [--seed S] [--part i/n(문서 나눠 돌리기)] [--only 이름조각] [--quiet]
const fs = require("fs"), path = require("path"), dir = path.join(__dirname, "..");
const C = require(path.join(dir, "sheetcalc.js"));
const J = JSON.stringify, clone = (x) => JSON.parse(J(x));
const argv = process.argv.slice(2), arg = (k, d) => { const i = argv.indexOf(k); return i >= 0 && i + 1 < argv.length ? argv[i + 1] : d; };
const EDITS = +arg("--edits", 200), SEED = +arg("--seed", 20261222), PART = arg("--part", "0/1").split("/").map(Number), ONLY = arg("--only", ""), QUIET = argv.includes("--quiet"), DUMP = arg("--dump", "");
let n = 0, bad = 0;
const eq = (name, got, want) => { n++; const ok = J(got) === J(want); if (!ok) bad++; console.log(`${ok ? "PASS" : "FAIL"} ${name}${ok ? "" : " :: " + J(got) + " ≠ " + J(want)}`); };

// ---------------------------------------------------------------- 씨앗 난수 · 시각/난수 고정
function rng(seed) { let a = seed >>> 0; return () => { a = (a + 0x6D2B79F5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
const RealDate = Date; let NOWMS = RealDate.UTC(2026, 11, 22, 9, 30, 0), RANDV = 0.25;
class FakeDate extends RealDate { constructor(...a) { if (a.length) super(...a); else super(NOWMS); } static now() { return NOWMS; } }
const freeze = () => { globalThis.Date = FakeDate; Math.random = () => RANDV; };
freeze();

// ---------------------------------------------------------------- 비교
const canonV = (x) => (x && typeof x === "object" && !Array.isArray(x) ? Object.keys(x).sort().reduce((o, k) => { o[k] = canonV(x[k]); return o; }, {}) : Array.isArray(x) ? x.map(canonV) : x);
function diffDocs(a, b) {
  const out = [];
  if (J(canonV(a.names || null)) !== J(canonV(b.names || null))) out.push("names");
  if ((a.sheets || []).length !== (b.sheets || []).length) { out.push("탭 수"); return out; }
  a.sheets.forEach((sa, i) => {
    const sb = b.sheets[i], ca = sa.cells || {}, cb = sb.cells || {};
    for (const k of new Set([...Object.keys(ca), ...Object.keys(cb)])) {
      const x = J(canonV(ca[k])), y = J(canonV(cb[k]));
      if (x !== y) out.push(`${sa.name}!${k} 부분=${x} 전체=${y}`);
    }
    const ra = { ...sa, cells: null }, rb = { ...sb, cells: null };
    if (J(canonV(ra)) !== J(canonV(rb))) out.push(`${sa.name} 탭 속성`);
  });
  return out;
}

// ---------------------------------------------------------------- 문서 풀
const specC = JSON.parse(fs.readFileSync(path.join(__dirname, "sheetcalc_cases.json"), "utf8"));
const specF = JSON.parse(fs.readFileSync(path.join(__dirname, "sheetcond_cases.json"), "utf8"));
const colName = (c) => { let s = ""; c += 1; while (c > 0) { const m = (c - 1) % 26; s = String.fromCharCode(65 + m) + s; c = Math.floor((c - 1) / 26); } return s; };
const parseRef = (k) => { const m = /^([A-Z]{1,3})(\d+)$/.exec(k); if (!m) return null; let c = 0; for (const ch of m[1]) c = c * 26 + ch.charCodeAt(0) - 64; return [+m[2] - 1, c - 1]; };
const DOCS = [];
const add = (kind, name, doc) => DOCS.push({ kind, name, doc });
{
  const base = () => ({ sheets: clone(specC.sheets), names: clone(specC.names || {}) });
  // 칸 사례 - 30개씩 한 문서(열 M · 30행 간격 - 넘침이 서로 막지 않게)
  for (let i = 0; i < specC.cases.length; i += 30) {
    const d = base(); specC.cases.slice(i, i + 30).forEach(([f], j) => { d.sheets[0].cells["M" + (10 + j * 30)] = { f }; });
    add("cases", `cases#${i / 30}`, d);
  }
  for (const sp of specC.spills || []) { const d = base(); Object.assign(d.sheets[0].cells, clone(sp.cells)); if (sp.tables) d.sheets[0].tables = clone(sp.tables); if (sp.props) Object.assign(d.sheets[0], clone(sp.props)); add("spills", "spill " + sp.name.slice(0, 30), d); }
  const pv = specC.pivot || { arrays: [] };
  for (let i = 0; i < pv.arrays.length; i += 10) {
    const F = { id: "t04", name: "F", cells: {} }; pv.arrays.slice(i, i + 10).forEach(([f], j) => { F.cells["A" + (1 + j * 40)] = { f }; });
    add("pivot", `pivot#${i / 10}`, { sheets: [...clone(specC.sheets), clone(pv.sheet), F], names: clone(specC.names || {}) });
  }
  const ex = specC.excel || { cases: [] };
  for (let i = 0; i < ex.cases.length; i += 30) {
    const d = { sheets: [clone(ex.sheet)] }; ex.cases.slice(i, i + 30).forEach(([f], j) => { d.sheets[0].cells["Z" + (1 + j * 30)] = { f }; });
    add("excel", `excel#${i / 30}`, d);
  }
  for (const k of specF.cases) { const s = clone(specF.sheet); s.conds = clone(k.conds); add("cond", "cond " + k.name.slice(0, 20), { sheets: [s] }); }
}
// 생성기 문서
{
  const A = (r) => "A" + r;
  // 사슬 · 누적 합 · 열 전체 · 조회 · 휴일 · 숨긴 행 · 문서 직접 읽기 · 띠 경계(31/32/33행)
  const g = { id: "g1", name: "S", cells: {}, hiddenRows: [3, 7] };
  for (let r = 1; r <= 40; r++) { g.cells[A(r)] = (r * 7) % 13; g.cells["B" + r] = { f: r === 1 ? "=A1" : `=B${r - 1}+A${r}` }; g.cells["C" + r] = { f: `=SUM($A$1:A${r})` }; }
  const D = ["=SUM(A:A)", "=COUNTBLANK(E:E)", "=ROWS(A:A)", "=MAX(B:B)", "=INDIRECT(\"A\"&D6)", "3", "=OFFSET(A1,D6,0)", "=INDEX(A1:A40,D6)", "=VLOOKUP(5,A1:B40,2,FALSE)",
    "=XLOOKUP(7,A1:A40,C1:C40,\"none\")", "=SUMIF(A1:A40,\">5\")", "=COUNTIFS(A1:A40,\">2\",C1:C40,\"<100\")", "=SUMPRODUCT(A1:A10,B1:B10)", "=SUBTOTAL(109,A1:A40)", "=SUBTOTAL(9,A1:A40)",
    "=WORKDAY(45000,D6,H1:H5)", "=TEXTJOIN(\",\",TRUE,A1:A8)", "=NETWORKDAYS(45000,45060,H1:H5)", "=MATCH(9,A1:A40,0)", "=COUNTA(E:E)", "=ROW()", "=COLUMN(B5)", "=CELL(\"type\",E3)",
    "=ISFORMULA(E2)", "=CELL(\"contents\",A3)", "=SUM(A31:A33)", "=A32*2", "=SUM(A1:A64)", "=SUM(30:34)", "=COUNT(1:1)", "=WORKDAY(45000,5,H:H)", "=SUM(E:F)", "=ISBLANK(E9)", "=E9&\"\"", "=SUBTOTAL(3,E1:E20)"];
  D.forEach((f, i) => { g.cells["D" + (i + 1)] = f.startsWith("=") ? { f } : +f; });
  [45001, 45005, 45010, 45020, 45030].forEach((v, i) => { g.cells["H" + (i + 1)] = v; });
  g.cells.E2 = { f: "=A2" }; g.cells.E3 = "글";
  add("gen", "사슬·조회·휴일·숨긴 행", { sheets: [g] });
  // 동적 배열 · 넘친 범위 참조 · 막힌 넘침 · INDEX/XLOOKUP 넘침
  const d = { id: "g2", name: "D", cells: { D1: 4, K2: 5 } };
  for (let r = 1; r <= 10; r++) { d.cells[A(r)] = (r * 5) % 7; d.cells["B" + r] = r * 10; }
  Object.assign(d.cells, { C1: { f: "=SEQUENCE(D1)" }, E1: { f: "=SUM(C1#)" }, E2: { f: "=ROWS(C1#)" }, F1: { f: "=FILTER(A1:A10,A1:A10>5,\"none\")" }, H1: { f: "=SORT(A1:A10)" },
    I1: { f: "=UNIQUE(A1:A10)" }, J1: { f: "=SUM(H1#)+COUNT(I1#)" }, K1: { f: "=SEQUENCE(3)" }, L1: { f: "=INDEX(A1:B10,0,2)" }, M1: { f: "=XLOOKUP(3,A1:A10,A1:B10)" },
    O1: { f: "=C3+1" }, O2: { f: "=H5*2" }, O3: { f: "=SUM(L1:L10)" }, O4: { f: "=K1" }, P1: { f: "=TRANSPOSE(A1:A3)" }, O5: { f: "=COUNTA(P1:S1)" } });
  add("gen", "동적 배열", { sheets: [d] });
  // 여러 탭 · 이름 정의(문서 · 탭) · 표 구조적 참조 · SHEET · INDIRECT 탭
  const m1 = { id: "m1", name: "S1", cells: { A1: "이름", B1: "금액", C1: "수량", D1: "계" }, names: { 로컬: "=$B$2" }, tables: [{ name: "표1", ref: "A1:D8", cols: ["이름", "금액", "수량", "계"], header: true }] };
  for (let r = 2; r <= 8; r++) { m1.cells[A(r)] = "가" + r; m1.cells["B" + r] = r * 100; m1.cells["C" + r] = r % 4; m1.cells["D" + r] = { f: "=[@금액]*[@수량]" }; }
  Object.assign(m1.cells, { F1: { f: "=SUM(표1[금액])" }, F2: { f: "=SUM(총액)*세율" }, F3: { f: "='Tab 2'!A1+S1!B2" }, F4: { f: "=Hol!A1" }, F5: { f: "=SHEET()" }, F6: { f: "=SHEETS()" },
    F7: { f: "=SHEET(\"Hol\")" }, F8: { f: "=INDIRECT(\"'Tab 2'!A\"&2)" }, F9: { f: "=로컬+첫칸" }, F10: { f: "=SUM(표1[[#All],[수량]])" }, F11: { f: "=COUNTA(표1[#Headers])" }, F12: { f: "=SUM(표1[계])" } });
  const m2 = { id: "m2", name: "Tab 2", cells: { A1: { f: "=S1!F1/10" }, A2: 7, A3: { f: "=SUM(S1!B:B)" }, A4: { f: "=첫칸*2" }, A5: { f: "=Hol!B1" } } };
  const m3 = { id: "m3", name: "Hol", cells: { A1: 45000, B1: { f: "=WORKDAY(A1,3,A2:A4)" }, A2: 45001, A3: 45002 } };
  add("gen", "여러 탭·이름·표", { sheets: [m1, m2, m3], names: { 총액: "=S1!$B$2:$B$8", 세율: "0.1", 첫칸: "='Tab 2'!$A$2" } });
  // 시각 · 난수(늘 다시 계산) - 이름 정의 안의 TODAY 도
  const v = { id: "v1", name: "V", cells: { A1: { f: "=NOW()" }, A2: { f: "=TODAY()" }, A3: { f: "=RAND()" }, A4: { f: "=RANDBETWEEN(1,100)" }, B1: { f: "=A1+1" }, B2: { f: "=INT(A3*10)" }, B3: { f: "=오늘+1" }, B4: { f: "=B3-A2" } } };
  for (let r = 1; r <= 10; r++) { v.cells["C" + r] = r; v.cells["D" + r] = { f: `=C${r}*2` }; }
  add("gen", "시각·난수", { sheets: [v], names: { 오늘: "=TODAY()" } });
  // 순환(늘 전체로 떨어짐) + 보통 칸
  add("gen", "순환", { sheets: [{ id: "c1", name: "C", cells: { A1: { f: "=B1+1" }, B1: { f: "=A1+1" }, C1: 5, D1: { f: "=C1*2" } } }] });
  // 큰 범위(띠 64개 넘음 · 큰 사각형 목록) · 많은 칸
  const b = { id: "b1", name: "B", cells: {} };
  for (let r = 1; r <= 2500; r++) { b.cells[A(r)] = r % 17; if (r % 5 === 0) b.cells["B" + r] = { f: `=A${r}*2` }; }
  Object.assign(b.cells, { C1: { f: "=SUM(A1:A2500)" }, C2: { f: "=SUM(A:A)" }, C3: { f: "=SUM(A1:B2500)" }, C4: { f: "=COUNTIF(A100:A2200,5)" }, C5: { f: "=SUM(A2040:A2050)" }, C6: { f: "=MAX(B:B)" }, C7: { f: "=SUM(A1:D3000)" } });
  add("gen", "큰 범위", { sheets: [b] });
}

// ---------------------------------------------------------------- 편집
const VALS = [() => 0, () => 1, () => 7, () => 12.5, () => -3, () => "1", () => "가", () => "", () => true, () => false, () => "#N/A", () => null, () => ({ v: 3, fmt: "0.00" }), () => ({ fmt: "0.00" }), () => ({ b: true, v: "" })];
function formulaPool(doc) {
  const out = new Set();
  for (const s of doc.sheets) for (const raw of Object.values(s.cells || {})) if (raw && typeof raw === "object" && raw.f) out.add(raw.f);
  const names = doc.sheets.map((s) => (/^[\p{L}_][\p{L}\p{N}_]*$/u.test(s.name) ? s.name : "'" + s.name + "'"));
  return { list: [...out], names };
}
function tmpl(R, P) {
  const r = () => 1 + Math.floor(R() * 14), c = () => "ABCDEFGH"[Math.floor(R() * 8)], ref = () => c() + r(), tab = () => P.names[Math.floor(R() * P.names.length)];
  const T = [() => `=${ref()}+1`, () => `=SUM(${c()}${r()}:${c()}${r() + 5})`, () => `=SUM(${c()}:${c()})`, () => `=COUNTBLANK(${c()}:${c()})`, () => `=INDEX(A1:D20,${r()},2)`, () => `=VLOOKUP(${r()},A1:C30,2,FALSE)`,
    () => `=SEQUENCE(${1 + Math.floor(R() * 4)})`, () => `=IFERROR(1/${ref()},"x")`, () => `=XLOOKUP(${r()},A1:A20,B1:B20,"-")`, () => `=SUMIF(A1:A30,">"&${ref()})`, () => `=ISFORMULA(${ref()})`, () => `=ROWS(A:A)`,
    () => `=NOW()`, () => `=RAND()`, () => `=${tab()}!${ref()}`, () => `=INDIRECT("${c()}"&${r()})`, () => `=OFFSET(A1,${r()},1)`, () => `=SUBTOTAL(9,A1:A30)`, () => `=WORKDAY(45000,${r()},H1:H5)`,
    () => `=SUM(${tab()}!A1:B10)`, () => `=CELL("type",${ref()})`, () => `=${ref()}&${ref()}`, () => `=COUNTA(${c()}:${c()})`, () => `=MAX(${c()}1:${c()}40)`, () => `=${ref()}#`, () => `=SUM(${ref()}#)`, () => `=TRANSPOSE(${c()}1:${c()}3)`,
    () => `=UNIQUE(${c()}1:${c()}10)`, () => `=INDEX(${c()}1:${c()}9,0,1)`, () => `=ROW(${c()}:${c()})`];
  if (P.list.length && R() < 0.5) return P.list[Math.floor(R() * P.list.length)];
  return T[Math.floor(R() * T.length)]();
}
function pickCell(R, s) {
  const keys = Object.keys(s.cells || {});
  if (keys.length && R() < 0.6) return keys[Math.floor(R() * keys.length)];
  let rr = 0, cc = 0; for (const k of keys) { const p = parseRef(k); if (p) { rr = Math.max(rr, p[0] + 1); cc = Math.max(cc, p[1] + 1); } }
  return colName(Math.floor(R() * (Math.min(cc, 14) + 2))) + (1 + Math.floor(R() * (Math.min(rr, 60) + 3)));
}
const putVal = (s, k, v) => { if (!s.cells) s.cells = {}; if (v === null) delete s.cells[k]; else s.cells[k] = v; };
/** 문서 A 를 고친다 - 돌려줌 [설명, 새 A(객체를 바꾼 경우), 계산 옵션 표지] */
function edit(R, st, P) {
  let A = st.A; const sh = () => A.sheets[Math.floor(R() * A.sheets.length)], x = R();
  if (x < 0.30) { const s = sh(), k = pickCell(R, s), v = VALS[Math.floor(R() * VALS.length)](); putVal(s, k, v); return [`상수 ${s.name}!${k}=${J(v)}`]; }
  if (x < 0.48) { const s = sh(), k = pickCell(R, s), f = tmpl(R, P); putVal(s, k, R() < 0.1 ? { f, da: true } : { f }); return [`수식 ${s.name}!${k}=${f}`]; }
  if (x < 0.53) { const s = sh(), k = pickCell(R, s); putVal(s, k, null); return [`지움 ${s.name}!${k}`]; }
  if (x < 0.57) {  // 탭 크기 밖
    const s = sh(), k = colName(20 + Math.floor(R() * 5)) + (80 + Math.floor(R() * 40)); const v = R() < 0.5 ? null : R() < 0.5 ? 5 : { fmt: "0" }; putVal(s, k, v); return [`밖 ${s.name}!${k}=${J(v)}`];
  }
  if (x < 0.62) {  // 넘침 자리에 값 넣기 · 치우기
    const s = sh(), sp = Object.keys(s.cells || {}).filter((k) => s.cells[k] && s.cells[k].sp);
    if (sp.length && R() < 0.6) { const k = sp[Math.floor(R() * sp.length)]; putVal(s, k, R() < 0.5 ? 9 : "막음"); return [`넘침 자리 ${s.name}!${k}`]; }
    const k = pickCell(R, s); putVal(s, k, null); return [`치움 ${s.name}!${k}`];
  }
  if (x < 0.66) { const s = sh(), rows = new Set((s.hiddenRows || []).map(Number)), r = 1 + Math.floor(R() * 12); if (rows.has(r)) rows.delete(r); else rows.add(r); s.hiddenRows = [...rows]; return [`숨긴 행 ${s.name} ${r}`]; }
  if (x < 0.69) { const s = sh(), r = 1 + Math.floor(R() * 12); s.filter = { ...(s.filter || {}), rows: R() < 0.3 ? [] : [r, r + 2] }; return [`필터 ${s.name} ${r}`]; }
  if (x < 0.72) {
    if (!A.names) A.names = {};
    const ks = Object.keys(A.names), s = A.sheets[0], nm = s.name.replace(/'/g, "''");
    const k = ks.length && R() < 0.7 ? ks[Math.floor(R() * ks.length)] : "새이름" + Math.floor(R() * 3);
    A.names[k] = [`='${nm}'!$A$1:$A$${2 + Math.floor(R() * 8)}`, `='${nm}'!$B$2`, "0.2", "=TODAY()", `=SUM('${nm}'!$A$1:$A$5)`][Math.floor(R() * 5)];
    return [`이름 ${k}=${A.names[k]}`];
  }
  if (x < 0.74) { const s = A.sheets.find((t) => t.tables && t.tables.length); if (!s) return ["(표 없음)"]; const t = s.tables[0], m = /^([A-Z]+)(\d+):([A-Z]+)(\d+)$/.exec(t.ref); if (m) t.ref = `${m[1]}${m[2]}:${m[3]}${Math.max(+m[2] + 1, +m[4] + (R() < 0.5 ? -1 : 1))}`; return [`표 범위 ${t.ref}`]; }
  if (x < 0.76) {
    const y = R();
    if (y < 0.4) { const s = sh(); s.name = s.name.endsWith("x") ? s.name.slice(0, -1) : s.name + "x"; return [`탭 이름 ${s.name}`]; }
    if (y < 0.8 || A.sheets.length < 2) { const id = "n" + st.step; A.sheets.push({ id, name: "새탭" + st.step, cells: { A1: 1, B1: { f: "=A1+1" } } }); return [`탭 추가 ${id}`]; }
    const i = 1 + Math.floor(R() * (A.sheets.length - 1)); const gone = A.sheets.splice(i, 1)[0]; return [`탭 삭제 ${gone.name}`];
  }
  if (x < 0.84) {  // 새 객체(실행 취소 흉내) - 지금 것 또는 옛 상태
    if (st.hist.length && R() < 0.5) { const h = st.hist[Math.floor(R() * st.hist.length)]; return ["옛 상태 새 객체", clone(h)]; }
    return ["새 객체", clone(A)];
  }
  if (x < 0.91) {  // 여러 칸 한꺼번에(붙여넣기)
    const s = sh(), k0 = pickCell(R, s), p = parseRef(k0) || [0, 0], h = 1 + Math.floor(R() * 3), w = 1 + Math.floor(R() * 3);
    for (let i = 0; i < h; i++) for (let j = 0; j < w; j++) { const k = colName(p[1] + j) + (p[0] + i + 1); putVal(s, k, R() < 0.3 ? { f: tmpl(R, P) } : VALS[Math.floor(R() * VALS.length)]()); }
    return [`붙여넣기 ${s.name}!${k0} ${h}x${w}`];
  }
  if (x < 0.94) { C.forget(); return ["forget"]; }
  if (x < 0.96) return ["keep 계산", null, "keep"];
  return ["그대로"];
}
const KEEP = (s, k) => k.length % 2 === 0;  // keep 계산 - 칸 이름 길이가 짝수인 수식 칸은 저장값(수동 계산 흉내)

// ---------------------------------------------------------------- 돌리기
const stat = new Map(), fails = [];
const T0 = RealDate.now();
let edits = 0;
DOCS.forEach((D, di) => {
  if (di % PART[1] !== PART[0]) return;
  if (ONLY && !D.name.includes(ONLY) && D.kind !== ONLY) return;
  const R = rng(SEED + di * 7919), st = { A: clone(D.doc), hist: [], step: 0 }, P = formulaPool(D.doc);
  const ks = stat.get(D.kind) || { docs: 0, edits: 0, inc: 0, why: new Map() }; stat.set(D.kind, ks); ks.docs++;
  C.forget();
  let stuck = 0;  // 전체로만 떨어진 편집이 이어진 수 - 순환 등이 문서에 남아 부분 길을 못 타면 처음 문서로 되돌린다(실행 취소 흉내)
  for (st.step = 0; st.step <= EDITS; st.step++) {
    let what = "처음", mode = null;
    if (st.step && stuck >= 6) { what = "처음 문서로(실행 취소)"; st.A = clone(D.doc); stuck = 0; }
    else if (st.step) { const [w, nA, md] = edit(R, st, P); what = w; mode = md || null; if (nA) st.A = nA; }
    NOWMS += 3600e3 * 5; RANDV = R();
    const B = clone(st.A), opt = mode === "keep" ? { keep: KEEP } : { retain: true }, B0 = DUMP ? clone(st.A) : null;
    let nA, err = null;
    try { nA = C.recalc(st.A, opt); } catch (e) { err = e; }
    const s = C.incStat || {};
    C.incOff = true; const nB = C.recalc(B, opt); C.incOff = false;
    edits++; ks.edits++;
    if (s.path === "inc") { ks.inc++; stuck = 0; } else { stuck++; if (s.why) ks.why.set(s.why, (ks.why.get(s.why) || 0) + 1); }
    const dd = err ? ["예외 " + (err.stack || err).toString().slice(0, 300)] : diffDocs(st.A, B);
    if (!err && nA !== nB) dd.push(`반환값 부분=${nA} 전체=${nB}`);
    if (dd.length) {
      if (DUMP && !fails.length) fs.writeFileSync(DUMP, J({ name: D.name, step: st.step, what, prev: st.prev, doc: B0 }));
      fails.push(`${D.name} 씨앗=${SEED} 문서=${di} 편집=${st.step} [${what}] 길=${s.path || "?"}/${s.why || ""} D=${s.d}: ${dd.slice(0, 4).join(" | ")}`);
      st.A = clone(B);  // 다음 편집은 맞는 상태에서
      C.forget();
      if (fails.length > 20) break;
    }
    if (DUMP) st.prev = clone(st.A);
    if (R() < 0.15) { st.hist.push(clone(st.A)); if (st.hist.length > 6) st.hist.shift(); }
  }
});
globalThis.Date = RealDate;
const sec = ((RealDate.now() - T0) / 1000).toFixed(1);
let incAll = 0;
for (const [k, s] of stat) {
  incAll += s.inc;
  if (!QUIET) console.log(`  ${k}: 문서 ${s.docs} · 편집 ${s.edits} · 부분 길 ${s.inc}(${(100 * s.inc / Math.max(1, s.edits)).toFixed(0)}%) · 전체로 ${[...s.why].sort((a, b) => b[1] - a[1]).slice(0, 6).map(([w, c]) => w + " " + c).join(", ")}`);
}
console.log(`  편집 ${edits}번 · 부분 길 ${incAll}번 · ${sec}s`);
for (const f of fails.slice(0, 10)) console.log("  ✗ " + f);
eq(`차등 - 부분 길 결과 = 전체 재계산(편집 ${edits}번 · 불일치 0)`, fails.length, 0);
// ---------------------------------------------------------------- 정해진 사례 - 의존 종류마다 "기대는 칸이 다시 계산됨" · 전체로 떨어지는 조건마다 하나 · 띠 경계 · 실행 취소 왕복 · forget · 검증 모드
freeze();
const S1 = (cells, more) => ({ sheets: [{ id: "s1", name: "S", cells, ...(more || {}) }] });
/** 깨끗한 상태(retain 두 번) → mut → 부분 길 결과와 전체 결과 비교. 돌려줌 {path, why, d, same, A} */
function step(doc0, mut, pre) {
  const A = clone(doc0); C.forget(); C.recalc({ sheets: [] });  // 남은 상태 버림
  C.recalc(A, { retain: true }); C.recalc(A, { retain: true }); if (pre) pre(A);
  const r = mut(A) || A, B = clone(r), nA = C.recalc(r, { retain: true }), s = C.incStat;
  C.incOff = true; const nB = C.recalc(B, { retain: true }); C.incOff = false;
  return { path: s.path, why: s.why, d: s.d, same: !diffDocs(r, B).length && nA === nB, A: r };
}
const v = (A, k, t = 0) => A.sheets[t].cells[k].v;
const kinds = [
  ["칸 하나", S1({ A1: 1, B1: { f: "=A1*2" } }), (A) => { A.sheets[0].cells.A1 = 2; }, "B1", 4],
  ["범위", S1({ A1: 1, A2: 2, A3: 3, B1: { f: "=SUM(A1:A5)" } }), (A) => { A.sheets[0].cells.A3 = 10; }, "B1", 13],
  ["열 전체(탭 크기 밖 새 칸)", S1({ A1: 1, B1: { f: "=SUM(A:A)" } }), (A) => { A.sheets[0].cells.A100 = 5; }, "B1", 6],
  ["탭 크기(다른 열에 새 칸)", S1({ A1: 1, B1: { f: "=COUNTBLANK(C:C)" } }), (A) => { A.sheets[0].cells.Z9 = 1; }, "B1", 9],
  ["INDIRECT", S1({ A1: 1, A2: 7, C1: 2, B1: { f: "=INDIRECT(\"A\"&C1)" } }), (A) => { A.sheets[0].cells.A2 = 8; }, "B1", 8],
  ["OFFSET", S1({ A1: 1, A3: 7, B1: { f: "=OFFSET(A1,2,0)" } }), (A) => { A.sheets[0].cells.A3 = 9; }, "B1", 9],
  ["SUBTOTAL(숨긴 행 밖)", S1({ A1: 1, A2: 2, A3: 3, B1: { f: "=SUBTOTAL(109,A1:A3)" } }, { hiddenRows: [3] }), (A) => { A.sheets[0].cells.A2 = 5; }, "B1", 6],
  ["휴일 기억(두 칸이 같은 범위)", S1({ H1: 45001, H2: 45002, B1: { f: "=WORKDAY(45000,1,H1:H2)" }, B2: { f: "=WORKDAY(45000,2,H1:H2)" } }), (A) => { A.sheets[0].cells.H1 = 45010; }, "B2", 45005],
  ["ISFORMULA", S1({ A1: 1, B1: { f: "=ISFORMULA(A1)" } }), (A) => { A.sheets[0].cells.A1 = { f: "=1" }; }, "B1", true],
  ["CELL type", S1({ A1: 1, B1: { f: "=CELL(\"type\",A1)" } }), (A) => { A.sheets[0].cells.A1 = "글"; }, "B1", "l"],
  ["이름 정의", { sheets: [{ id: "s1", name: "S", cells: { A1: 1, A2: 2, B1: { f: "=SUM(합)" } } }], names: { 합: "=S!$A$1:$A$3" } }, (A) => { A.sheets[0].cells.A2 = 5; }, "B1", 6],
  ["표 구조적 참조", S1({ A1: "이름", B1: "금액", A2: "가", B2: 5, A3: "나", B3: 6, D1: { f: "=SUM(표1[금액])" } }, { tables: [{ name: "표1", ref: "A1:B3", cols: ["이름", "금액"], header: true }] }), (A) => { A.sheets[0].cells.B3 = 10; }, "D1", 15],
  ["다른 탭", { sheets: [{ id: "s1", name: "S", cells: { A1: 1 } }, { id: "s2", name: "T", cells: { A1: { f: "=S!A1+1" } } }] }, (A) => { A.sheets[0].cells.A1 = 5; }, "A1", 6, 1],
  ["수식 사슬", S1({ A1: 1, A2: { f: "=A1+1" }, A3: { f: "=A2+1" }, A4: { f: "=A3*10" } }), (A) => { A.sheets[0].cells.A1 = 5; }, "A4", 70],
  ["넘친 범위 참조 H2#(기준 칸이 1칸 결과)", S1({ A1: 1, C1: { f: "=SEQUENCE(A1)" }, D1: { f: "=SUM(C1#)" } }), (A) => { A.sheets[0].cells.C1.f = "=SEQUENCE(A1)*1"; }, "D1", 1],
  ["빈 칸 → 왼쪽 위 기준 칸 의존(기준 칸만 읽힌 칸이 바뀌어도 그 아래 빈 칸을 읽은 칸까지)", S1({ A1: 1, D4: { f: "=MAX(A1:A2)", da: true }, F9: { f: "=ISBLANK(E5)" } }), (A) => { A.sheets[0].cells.A1 = 2; }, "F9", true, 0, 2],
];
for (const [name, doc, mut, k, want, t, wd] of kinds) {
  const r = step(doc, mut);
  eq(`의존 - ${name}: 부분 길 · 같은 결과 · 기대는 칸 값${wd ? " · D " + wd : ""}`, [r.path, r.same, v(r.A, k, t || 0), wd ? r.d : 0], ["inc", true, want, wd || 0]);
}
// 늘 다시 계산 - 시각이 바뀌면 다른 칸을 고쳐도 NOW · RAND 칸이 새 값
{
  const r = step(S1({ A1: { f: "=NOW()" }, A2: { f: "=RAND()" }, B1: 1, C1: { f: "=B1" } }), (A) => { NOWMS += 864e5; RANDV = 0.75; A.sheets[0].cells.B1 = 2; });
  eq("늘 다시 계산 - NOW · RAND 칸이 새 값(부분 길)", [r.path, r.same, v(r.A, "A2")], ["inc", true, 0.75]);
  const q = step({ sheets: [{ id: "s1", name: "S", cells: { A1: { f: "=오늘+1" } } }], names: { 오늘: "=TODAY()" } }, (A) => { NOWMS += 864e5 * 3; });
  eq("늘 다시 계산 - 이름 정의 안의 TODAY", [q.path, q.same], ["inc", true]);
}
// 전체로 떨어지는 조건
{
  const sp = S1({ A1: 3, C1: { f: "=SEQUENCE(A1)" }, D1: { f: "=SUM(C:C)" } });
  const conds = [
    ["구조(탭 이름)", S1({ A1: 1 }), (A) => { A.sheets[0].name = "T"; }, "구조"],
    ["구조(숨긴 행)", S1({ A1: 1 }), (A) => { A.sheets[0].hiddenRows = [1]; }, "구조"],
    ["구조(이름 정의)", { sheets: [{ id: "s1", name: "S", cells: { A1: 1 } }], names: { x: "1" } }, (A) => { A.names.x = "2"; }, "구조"],
    ["넘친 칸에 값", sp, (A) => { A.sheets[0].cells.C2 = 9; }, "넘친 칸"],
    ["넘침 기준 칸이 다시 계산", sp, (A) => { A.sheets[0].cells.A1 = 4; }, "넘침 기준 칸"],
    ["넘침이 새로 생김", S1({ A1: 1, B1: { f: "=A1" } }), (A) => { A.sheets[0].cells.B1 = { f: "=SEQUENCE(2)" }; }, "넘침 생김"],
    ["순환", S1({ A1: 1, B1: { f: "=A1" } }), (A) => { A.sheets[0].cells.A1 = { f: "=B1" }; }, "순환"],
    ["D 큼(30% 넘음)", S1(Object.assign({ A1: 1 }, ...Array.from({ length: 1000 }, (_, i) => ({ ["B" + (i + 1)]: { f: "=A1+" + i } })))), (A) => { A.sheets[0].cells.A1 = 2; }, "D 큼"],
    ["미리 계산 되돌림", S1({ B1: 1 }), (A) => { Object.assign(A.sheets[0].cells, { C1: { f: "=B5" }, A1: { f: "=INDEX(C1:C2,1)" } }); }, null],
  ];
  for (const [name, doc, mut, why] of conds) {
    const r = step(doc, mut);
    eq(`전체로 - ${name}`, [r.path === "full", why == null || r.why === why, r.same], [true, true, true]);
  }
  const chain = {}; chain.A1 = 1; for (let i = 2; i <= 150; i++) chain["A" + i] = { f: `=A${i - 1}+1` };
  { const A = S1(chain); C.recalc(A, { retain: true }); C.recalc(A, { retain: true }); eq("전체로 - 사슬 깊음(높이 150 > 100 - 상태를 남기지 않음)", [C.incStat.path, /사슬 깊음/.test(C.incStat.why), C.incInfo()], ["full", true, null]); }
  { const A = S1({ A1: 1, B1: { f: "=A1" } }); C.recalc(A, { retain: true }); C.recalc(A, { keep: () => false }); eq("keep 계산 뒤에는 상태가 없다", [C.incInfo(), (C.recalc(A, { retain: true }), C.incStat.why)], [null, "앞 계산: keep"]); }
  { const A = S1({ A1: 1, B1: { f: "=A1" } }); C.recalc(A, { retain: true }); C.recalc(A); eq("retain 없는 계산 뒤에는 상태가 없다", C.incInfo(), null); }
  { const A = S1({ A1: 1, B1: { f: "=A1" } }); C.recalc(A, { retain: true }); C.incOff = true; A.sheets[0].cells.A1 = 3; C.recalc(A, { retain: true }); const w = C.incStat.why; C.incOff = false; const I = C.incInfo(); A.sheets[0].cells.A1 = 4; C.recalc(A, { retain: true }); eq("incOff - 전체 계산 · 남은 상태는 건드리지 않음 · 다시 켜면 부분 길(값 맞음)", [w, !!I, C.incStat.path, v(A, "B1")], ["incOff", true, "inc", 4]); }
}
// 띠 경계(31/32/33행) · 띠 색인 · 열 띠 · 큰 목록
{
  const cells = {}; for (let r = 1; r <= 3000; r++) cells["A" + r] = r % 7;
  Object.assign(cells, { M1: { f: "=SUM(A31:A33)" }, M2: { f: "=A32" }, M3: { f: "=SUM(A1:A64)" }, M4: { f: "=SUM(A1:A3000)" }, M5: { f: "=SUM(A1:K3000)" }, M6: { f: "=SUM(A33:A40)" }, M7: { f: "=SUM(A1:A31)" } });
  const doc = S1(cells);
  for (const [row, want] of [[30, ["M3", "M4", "M5", "M7"]], [31, ["M1", "M3", "M4", "M5", "M7"]], [32, ["M1", "M2", "M3", "M4", "M5"]], [33, ["M1", "M3", "M4", "M5", "M6"]], [34, ["M3", "M4", "M5", "M6"]], [2999, ["M4", "M5"]]]) {
    const r = step(doc, (A) => { A.sheets[0].cells["A" + row] = 100; });
    const I = C.incInfo(), got = []; I.ix.look(I.ix.sx("s1"), row - 1, 0, (id) => got.push(id.split("!")[1]));
    eq(`띠 경계 - A${row} 를 고치면 기대는 칸만(${want.join(" ")})`, [r.path, r.same, r.d, [...new Set(got)].sort()], ["inc", true, want.length, want]);
  }
  const I = C.incInfo();
  eq("띠 색인 - 64띠 안은 행 띠 · 넘으면 좁은 열은 열 띠 · 넓으면 큰 목록", [I.ix.B.get(0).size > 0, I.ix.CB.has(0), (I.ix.BIG.get(0) || []).length], [true, true, 1]);
}
// 실행 취소 왕복(새 객체 · 옛 상태) · forget 뒤에도 부분 길
{
  const doc = S1({ A1: 1, A2: { f: "=A1*3" }, A3: { f: "=A2+1" }, Z1: 5 });
  const A = clone(doc); C.recalc(A, { retain: true }); C.recalc(A, { retain: true });
  const before = clone(A); A.sheets[0].cells.A1 = 2; C.recalc(A, { retain: true }); const p1 = C.incStat.path, v1 = A.sheets[0].cells.A3.v;
  const U = clone(before); C.recalc(U, { retain: true }); const p2 = C.incStat.path, d2 = C.incStat.d, v2 = U.sheets[0].cells.A3.v;
  const R2 = clone(A); R2.sheets[0].cells.A3.v = 999; C.recalc(R2, { retain: true }); const v3 = R2.sheets[0].cells.A3.v;
  eq("실행 취소 왕복 - 고침 · 옛 상태 새 객체 · 다시 하기 모두 부분 길이고 값이 맞다(저장값이 틀려도 바로잡음)", [p1, v1, p2, d2, v2, C.incStat.path, v3], ["inc", 7, "inc", 2, 4, "inc", 7]);
  C.forget(); R2.sheets[0].cells.A1 = 3; C.recalc(R2, { retain: true });
  eq("forget 은 조건부 서식 · 조각 계산용 계산기만 버린다 - 다음 recalc 는 부분 길", [C.incStat.path, R2.sheets[0].cells.A3.v], ["inc", 10]);
  eq("부분 길 뒤에도 남긴 계산기(조건부 서식 · 조각 계산용)가 있다", [!!C.retained(), C.evaluator(R2)("s1", "C1", "=A3*2")], [true, 20]);
}
// 검증 모드 - 무작위 편집을 incVerify 로(어긋나면 예외)
{
  C.incVerify = true; let thrown = null, cnt = 0;
  try {
    for (const D of DOCS.filter((d) => d.kind === "gen" && !/큰 범위/.test(d.name))) {
      const R = rng(SEED + 77), st = { A: clone(D.doc), hist: [], step: 0 }, P = formulaPool(D.doc);
      for (st.step = 0; st.step < 60; st.step++) { const [, nA, md] = edit(R, st, P); if (nA) st.A = nA; C.recalc(st.A, md === "keep" ? { keep: KEEP } : { retain: true }); if (C.incStat.path === "inc") cnt++; }
    }
  } catch (e) { thrown = String(e.message).slice(0, 300); }
  C.incVerify = false;
  eq("검증 모드(incVerify) - 생성 문서 무작위 편집에서 예외 없음 · 부분 길을 탐", [thrown, cnt > 50], [null, true]);
}
// 계산 순서(odd) - 계산 중인 da 기준 칸(1칸 결과)을 건너뛴 빈 칸 읽기는 그 칸에 넘친 값이 없으면 순서와 무관하다(실제 일정표: 행 넣기로 생긴 빈 줄을 da SUMPRODUCT 들이 INDIRECT 로 읽어
// 그 뒤 고침이 늘 "앞 계산: 계산 순서" 로 전체 계산). 넘친 값이 그 칸에 생기면 그대로 odd(부분 상태 안 만듦)
{
  const run = (cells, mut) => {
    C.forget(); C.recalc({ sheets: [] });
    const A = S1(cells); C.recalc(A, { retain: true }); C.recalc(A, { retain: true }); const p0 = C.incStat.path, i0 = !!C.incInfo();
    const out = [p0, i0];
    if (mut) { C.incVerify = true; try { mut(A); C.recalc(A, { retain: true }); out.push(C.incStat.path + (C.incStat.why ? ":" + C.incStat.why : "")); A.sheets[0].cells.T4 = 7; C.recalc(A, { retain: true }); out.push(C.incStat.path, v(A, "R1"), v(A, "R2")); } catch (e) { out.push(String(e.message).slice(0, 200)); } C.incVerify = false; }
    return out;
  };
  const da2 = { R1: { f: "=SUM(T3:T4)", da: true }, R2: { f: "=SUM(T3:T4)", da: true }, T4: 1 };
  eq("계산 순서 - 1칸 결과 da 기준 칸 둘이 서로 왼쪽 위의 빈 칸을 읽어도 부분 상태를 만든다", run(da2), ["inc", true]);
  eq("계산 순서 - 읽던 칸이 비게 된 뒤(행 넣기 꼴) 다음 고침도 부분 길 · 값 맞음(incVerify)", run({ ...da2, T3: 1 }, (A) => { delete A.sheets[0].cells.T3; }), ["inc", true, "inc", "inc", 7, 7]);
  eq("계산 순서 - 계산 중인 기준 칸이 그 빈 칸으로 넘치면 그대로 odd(부분 상태 없음)", [run({ R1: { f: "=SEQUENCE(2+0*S1)", da: true }, S1: { f: "=R2" } })[1], C.incStat.why], [false, "앞 계산: 계산 순서"]);
  eq("계산 순서 - 건너뛴 기준 칸(R1)이 그 칸(R2)을 수식으로도 읽으면 그대로 odd(R2 를 먼저 계산하면 순환)", [run({ R1: { f: "=SUM(T3:T4)+R2", da: true }, R2: { f: "=SUM(T3:T4)", da: true }, T4: 1 })[1], C.incStat.why], [false, "앞 계산: 계산 순서"]);
  eq("계산 순서 - 칸 수식이 읽어 들어온 칸이 계산 중인 기준 칸을 건너뛰면 그대로 odd", [run({ A1: { f: "=INDEX(C1:C2,1)" }, C1: { f: "=B5" } })[1], C.incStat.why], [false, "앞 계산: 계산 순서"]);
}
// 검증 모드 - 휘발 칸(RAND · RANDBETWEEN · NOW · TODAY)과 그 칸을 읽는 칸(한 단계 · 두 단계 · 범위 · 다른 탭)은 부분/전체가 서로 다른 난수 · 시각을 쓴다 - 값 · 바뀐 칸 수 비교에서 빠져야 한다(오탐 없음).
// 휘발과 무관한 칸은 그대로 엄격 - 의존 색인에서 칸 하나를 지워 부분 길이 그 칸을 다시 계산하지 않게 하면 잡는다
{
  let calls = 0; const RV = rng(SEED + 5);
  class TickDate extends RealDate { constructor(...a) { if (a.length) super(...a); else super(NOWMS + (++calls) * 864e5 * 0.37); } static now() { return NOWMS + (++calls) * 864e5 * 0.37; } }
  globalThis.Date = TickDate; Math.random = RV;
  const VDOC = () => ({ sheets: [
    { id: "s1", name: "S", cells: { A1: 1, A2: 2, A3: 3, A4: 4, A5: 5, C1: { f: "=RAND()" }, C2: { f: "=NOW()" }, C3: { f: "=RANDBETWEEN(1,1000)" }, C4: { f: "=TODAY()" },
      D1: { f: "=C1*2" }, D2: { f: "=D1+1" }, D3: { f: "=SUM(C1:C4)" }, D4: { f: "=SUM(A1:A5)" }, D5: { f: "=A1*3" }, D6: { f: "=D4+D5" }, D7: { f: "=C3+A2" }, D8: { f: "=SUM(D1:D2)+A3" } } },
    { id: "s2", name: "T", cells: { B1: 7, A1: { f: "=S!D2*10" }, A2: { f: "=SUM(S!D1:D3)" }, A3: { f: "=S!A1+B1" }, A4: { f: "=A1+A3" } } }] });
  {
    C.forget(); C.recalc({ sheets: [] });
    const A = VDOC(); C.recalc(A, { retain: true }); C.recalc(A, { retain: true });
    A.sheets[0].cells.A1 = 9; const B = clone(A); C.recalc(A, { retain: true }); const p = C.incStat.path;
    C.incOff = true; C.recalc(B, { retain: true }); C.incOff = false;
    const d = diffDocs(A, B).map((s) => s.split(" ")[0]), want = ["S!C1", "S!C2", "S!C3", "S!C4", "S!D1", "S!D2", "S!D3", "S!D7", "S!D8", "T!A1", "T!A2", "T!A4"];
    eq("휘발 - 부분/전체가 실제로 다른 값(휘발 칸 · 한 단계 · 두 단계 · 범위 · 다른 탭) · 무관한 칸(D4 D5 D6 T!A3)은 같다", [p, want.every((k) => d.includes(k)), d.filter((k) => ["S!D4", "S!D5", "S!D6", "T!A3"].includes(k))], ["inc", true, []]);
    const I = C.incInfo(), w = (id) => !!(I.ix.F.get(id) || {}).w;
    eq("휘발 - 의존 기록 w 는 휘발 함수를 부른 칸에만(읽는 칸에는 전이되지 않음 - 검증기가 폐포를 구한다)", ["s1!C1", "s1!C2", "s1!C3", "s1!C4", "s1!D1", "s1!D2", "s1!D3", "s2!A1"].map(w), [true, true, true, true, false, false, false, false]);
  }
  C.incVerify = true; let thrown = null, cnt = 0;
  try {
    C.forget(); C.recalc({ sheets: [] });
    const R = rng(SEED + 9); let A = VDOC(); C.recalc(A, { retain: true });
    for (let i = 0; i < 80; i++) {
      const t = R();
      if (t < 0.5) A.sheets[0].cells["A" + (1 + Math.floor(R() * 5))] = Math.floor(R() * 100);
      else if (t < 0.65) A.sheets[1].cells.B1 = Math.floor(R() * 100);
      else if (t < 0.75) A.sheets[0].cells.D5 = { f: R() < 0.5 ? "=A1*3" : "=A2*4" };
      else if (t < 0.85) A = clone(A);
      else if (t < 0.92) { C.recalc(A); C.recalc(A, { retain: true }); }
      C.recalc(A, { retain: true }); if (C.incStat.path === "inc") cnt++;
    }
  } catch (e) { thrown = String(e.message).slice(0, 300); }
  eq("검증 모드(incVerify) - 휘발 칸 · 그것을 읽는 칸이 있는 문서에서 칸 고침 · 전체 계산을 거듭해도 예외 없음 · 부분 길을 탐", [thrown, cnt > 40], [null, true]);
  let caught = "";
  try {
    C.forget(); C.recalc({ sheets: [] });
    const A = VDOC(); C.recalc(A, { retain: true }); C.recalc(A, { retain: true });
    C.incInfo().ix.drop("s1!D5"); A.sheets[0].cells.A1 = 50; C.recalc(A, { retain: true });
  } catch (e) { caught = String(e.message); }
  eq("검증 모드 - 같은 문서에서 휘발과 무관한 칸(D5 · 의존 기록을 지워 다시 계산 안 됨)이 틀리면 여전히 잡는다(휘발 칸은 목록에 없음)", [/부분 재계산 검증 실패/.test(caught), caught.includes("s1!D5"), caught.includes("s1!C1")], [true, true, false]);
  C.incVerify = false; C.forget(); C.recalc({ sheets: [] });
  freeze();
}
// 검증 모드 - 범위 밖 읽기(칸 키 < 0)로 w 만 붙은 칸은 결정적이다 - 그 칸과 읽는 칸은 그대로 견준다(휘발 출발 칸 = wild() 를 부른 칸 rv 만).
// OFFSET · INDIRECT 가 시트 한계(1,048,576행 · 16,384열)를 넘으면 이제 #REF!(엑셀과 같다 - 읽지 않으니 w 도 없음 · E1 · E6 · E8 은 그 길을 부분 재계산으로 견준다).
// 칸 키 < 0 은 직접 적은 참조가 색인 한계(16,777,216행)를 넘을 때만 남는다(=A20000000 - 엑셀은 받지 않는 꼴이지만 이 계산기는 읽는다 · E3)
{
  let calls = 0; const RV = rng(SEED + 11);
  class TickDate extends RealDate { constructor(...a) { if (a.length) super(...a); else super(NOWMS + (++calls) * 864e5 * 0.37); } static now() { return NOWMS + (++calls) * 864e5 * 0.37; } }
  globalThis.Date = TickDate; Math.random = RV;
  const ODOC = () => ({ sheets: [
    { id: "s1", name: "S", cells: { A1: 1, A2: 2, A3: 3, B1: 40000, B2: 20000000, C1: { f: "=RAND()" },
      E1: { f: "=IFERROR(OFFSET(A1,0,B1),7)+A2" }, E2: { f: "=E1*2" }, E3: { f: "=A20000000+A3" }, E4: { f: "=SUM(E1:E3)" }, E5: { f: "=E3+C1" },
      E6: { f: "=ISBLANK(INDIRECT(\"A\"&B2))" }, E7: { f: "=IF(E6,A1,A2)" }, E8: { f: "=SUM(OFFSET(A1,B2,0))+A1" } } },
    { id: "s2", name: "T", cells: { A1: { f: "=S!E2+S!E8" }, A2: { f: "=SUM(S!E1:E4)" } } }] });
  {
    C.forget(); C.recalc({ sheets: [] });
    const A = ODOC(); C.recalc(A, { retain: true }); C.recalc(A, { retain: true });
    const I = C.incInfo(), f = (id) => I.ix.F.get(id) || {};
    eq("범위 밖 읽기 - E3(직접 참조가 색인 한계 너머)은 w(늘 다시 계산)이지만 rv 아님 · 한계 너머 OFFSET · INDIRECT 칸 E1 · E6 · E8 은 #REF! 라 둘 다 아님 · RAND 칸 C1 은 w · rv · 읽는 칸 E2 는 둘 다 아님", ["s1!E1", "s1!E3", "s1!E6", "s1!E8", "s1!C1", "s1!E2"].map((id) => [!!f(id).w, !!f(id).rv]), [[false, false], [true, false], [false, false], [false, false], [true, true], [false, false]]);
    eq("범위 밖 OFFSET · INDIRECT = #REF!(IFERROR 로 7) · E6 = ISBLANK(#REF!) = FALSE", [A.sheets[0].cells.E1.v, A.sheets[0].cells.E8.v, A.sheets[0].cells.E6.v], [9, "#REF!", false]);
  }
  C.incVerify = true; let thrown = null, cnt = 0;
  try {
    C.forget(); C.recalc({ sheets: [] });
    const R = rng(SEED + 13); let A = ODOC(); C.recalc(A, { retain: true });
    for (let i = 0; i < 80; i++) {
      const t = R(), c = A.sheets[0].cells;
      if (t < 0.45) c["A" + (1 + Math.floor(R() * 3))] = Math.floor(R() * 100);
      else if (t < 0.6) c.B1 = R() < 0.5 ? 40000 : Math.floor(R() * 3);
      else if (t < 0.7) c.B2 = R() < 0.5 ? 20000000 : 1 + Math.floor(R() * 3);
      else if (t < 0.8) A = clone(A);
      else if (t < 0.88) { C.recalc(A); C.recalc(A, { retain: true }); }
      C.recalc(A, { retain: true }); if (C.incStat.path === "inc") cnt++;
    }
  } catch (e) { thrown = String(e.message).slice(0, 400); }
  eq("검증 모드(incVerify) - 범위 밖 읽기 칸 · 그것을 읽는 칸(다른 탭 포함)을 견주며 칸 고침 · 전체 계산을 거듭해도 예외 없음 · 부분 길을 탐", [thrown, cnt > 40], [null, true]);
  let caught = "";
  try {
    C.forget(); C.recalc({ sheets: [] });
    const A = ODOC(); C.recalc(A, { retain: true }); C.recalc(A, { retain: true });
    C.incInfo().ix.drop("s1!E3"); A.sheets[0].cells.A3 = 50; C.recalc(A, { retain: true });
  } catch (e) { caught = String(e.message); }
  eq("검증 모드 - 범위 밖 읽기 칸(E3 · 의존 기록을 지워 다시 계산 안 됨)이 틀리면 잡는다 · 범위 밖 읽기 칸 E3 을 읽는 E4 도 견준다 · 휘발 출발은 C1 · 닿는 칸 E5 둘뿐(E5 는 목록에 없음)", [/부분 재계산 검증 실패/.test(caught), caught.includes("s1!E3"), caught.includes("s1!E4"), caught.includes("\"휘발칸\":2,"), caught.includes("s1!E5")], [true, true, true, true, false]);
  C.incVerify = false; C.forget(); C.recalc({ sheets: [] });
  freeze();
}
globalThis.Date = RealDate;
console.log(`${n - bad}/${n} 통과`);
process.exit(bad ? 1 : 0);
