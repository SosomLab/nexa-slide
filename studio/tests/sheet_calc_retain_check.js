// 끝난 계산기 남기기 시험(sheetcalc.js recalc opt.retain · forget · retained) - 화면 · 서버 없이 node 로.
// recalc 가 끝난 계산기(칸 값 기억 memo)를 남기면 조건부 서식 판정(condEval) · 수식 조각 계산(evaluator)이 참조 칸을 다시 계산하지 않는다.
// 확인: ① 남긴 계산기로 낸 값 = 새 계산기로 낸 값(sheetcalc_cases 전 사례 · sheetcond_cases · 넘침 · 다른 탭 · 이름) ② 더 계산해도 memo · 넘침 · 스택이 그대로
// ③ 새 계산기와 값이 다를 수 있으면 남기지 않는다(keep · pend · cyc · rolls · odd · shape) ④ forget · 다른 recalc · setVba · 다른 문서 객체면 쓰지 않는다 ⑤ 화면 배선(sheet.js prepDrop · recalc)
// node studio/tests/sheet_calc_retain_check.js
const fs = require("fs"), path = require("path"), dir = path.join(__dirname, "..");
const C = require(path.join(dir, "sheetcalc.js"));
let n = 0, bad = 0;
const J = JSON.stringify;
const eq = (name, got, want) => { n++; const ok = J(got) === J(want); if (!ok) bad++; console.log(`${ok ? "PASS" : "FAIL"} ${name}${ok ? "" : " :: " + J(got) + " ≠ " + J(want)}`); };
const clone = (x) => JSON.parse(J(x));
const enc = (v) => (v == null ? null : v instanceof C.FErr ? "E" + v.code : typeof v === "object" && v.rows ? J(v.rows.map((r) => r.map(enc))) : typeof v === "object" && v.params ? "LAMBDA" : typeof v === "number" ? +v.toPrecision(12) : v);
const VOL = /\b(RAND|RANDBETWEEN|RANDARRAY|NOW)\s*\(/i;  // 휘발성 - 계산할 때마다 값이 달라 비교하지 않는다
/** 같은 문서 둘(a: retain · b: 보통)을 recalc 한 뒤 모든 수식 칸의 수식을 그 자리에서 다시 계산 - 남긴 계산기 값 = 새 계산기 값인지. 돌려줌 [남겼나, 다른 칸 목록] */
function same(doc) {
  const a = clone(doc), b = clone(doc);
  C.recalc(b); C.recalc(a, { retain: true });
  const kept = !!C.retained(), ea = C.evaluator(a), diff = [];
  for (let t = 0; t < a.sheets.length; t++) {
    const eb = C.evaluator(b);  // 새 계산기 - 탭마다 새로(앞 탭 계산이 섞이지 않게)
    for (const [k, raw] of Object.entries(a.sheets[t].cells || {})) {
      if (!raw || typeof raw !== "object" || !raw.f || VOL.test(raw.f)) continue;
      const x = enc(ea(a.sheets[t].id, k, raw.f)), y = enc(eb(b.sheets[t].id, k, raw.f));
      if (J(x) !== J(y)) diff.push(`${a.sheets[t].id}!${k} ${raw.f} → ${J(x)} ≠ ${J(y)}`);
    }
  }
  return [kept, diff];
}

// ---- ① sheetcalc_cases 전 사례(칸 사례 · 넘침 · 피벗 · 엑셀 실측) - 남긴 계산기 = 새 계산기
{
  const spec = JSON.parse(fs.readFileSync(path.join(__dirname, "sheetcalc_cases.json"), "utf8"));
  const docs = [];
  for (const [f] of spec.cases) { const d = { sheets: clone(spec.sheets), names: spec.names || {} }; d.sheets[0].cells[spec.at] = { f }; docs.push(d); }
  for (const sp of spec.spills || []) { const d = { sheets: clone(spec.sheets), names: spec.names || {} }; Object.assign(d.sheets[0].cells, clone(sp.cells)); if (sp.tables) d.sheets[0].tables = clone(sp.tables); if (sp.props) Object.assign(d.sheets[0], clone(sp.props)); docs.push(d); }
  const pv = spec.pivot || { arrays: [] };
  for (const [f] of pv.arrays) docs.push({ sheets: [...clone(spec.sheets), clone(pv.sheet), { id: "t04", name: "F", cells: { A1: { f } } }], names: spec.names || {} });
  const ex = spec.excel || { cases: [] };
  for (const [f] of ex.cases) { const d = { sheets: [clone(ex.sheet)] }; d.sheets[0].cells[ex.at] = { f }; docs.push(d); }
  let kept = 0; const diffs = [];
  for (const d of docs) { const [k, df] = same(d); if (k) kept++; diffs.push(...df); }
  // 한 번 더 recalc(넘친 칸이 이미 자리 잡은 문서 - 화면은 고칠 때마다 다시 계산한다)
  let kept2 = 0;
  for (const d of docs) { C.recalc(d); const [k, df] = same(d); if (k) kept2++; diffs.push(...df); }
  console.log(`  사례 ${docs.length}개 - 남김 ${kept} · 두 번째 recalc 뒤 남김 ${kept2}`);
  eq("sheetcalc_cases 전 사례 - 남긴 계산기로 다시 계산한 값 = 새 계산기 값(차이 0)", diffs.slice(0, 5), []);
  eq("sheetcalc_cases - 대부분 남긴다(두 번째 recalc 뒤 90% 넘게)", kept2 > docs.length * 0.9, true);
}

// ---- ① 조건부 서식 판정 - sheetcond_cases + 수식 규칙이 수식 칸 · 다른 탭 · 넘친 칸을 읽는 문서
{
  const spec = JSON.parse(fs.readFileSync(path.join(__dirname, "sheetcond_cases.json"), "utf8"));
  const diffs = []; let kept = 0;
  for (const k of spec.cases) {
    const a = { sheets: [clone(spec.sheet)] }, b = clone(a);
    C.recalc(b); C.recalc(a, { retain: true }); if (C.retained()) kept++;
    const ra = J([...C.condEval(a.sheets[0], k.conds, { today: spec.today, rows: 7, doc: a })]);
    const rb = J([...C.condEval(b.sheets[0], k.conds, { today: spec.today, rows: 7, doc: b })]);
    if (ra !== rb) diffs.push(k.name);
  }
  eq(`sheetcond_cases ${spec.cases.length}사례 - 남긴 계산기 판정 = 새 계산기 판정`, [diffs, kept], [[], spec.cases.length]);
  const doc = { sheets: [
    { id: "t01", name: "S", cells: { A1: 1, A2: 5, A3: 9, B1: { f: "=A1*2" }, B2: { f: "=A2*2" }, B3: { f: "=A3*2" }, C1: { f: "=SEQUENCE(3)" }, D1: { f: "=SUM(C1#)" }, E1: { f: "=T!A1+B1" } },
      conds: [{ range: "B1:B3", type: "formula", value: "=B1>5", style: { fill: "#FF0000" } }, { range: "A1:A3", type: "formula", value: "=AND(T!$A$1>1,$E$1>3,C1<3)", style: { b: true } }, { range: "D1", type: "formula", value: "=D1=6", style: { i: true } }, { range: "B1:B3", type: "gt", value: 4, style: { u: true } }] },
    { id: "t02", name: "T", cells: { A1: { f: "=S!B3/3" } } }], names: { 두배: "=S!$B$2" } };
  const a = clone(doc), b = clone(doc);
  C.recalc(a); C.recalc(b); C.recalc(b);  // 넘친 칸을 자리 잡히고(첫 recalc 는 넘친 칸이 생겨 남기지 않는다)
  C.recalc(a, { retain: true });
  const ka = !!C.retained();
  const ra = J([...C.condEval(a.sheets[0], a.sheets[0].conds, { doc: a })]), rb = J([...C.condEval(b.sheets[0], b.sheets[0].conds, { doc: b })]);
  eq("수식 규칙 - 수식 칸 · 다른 탭 · 넘친 칸(C1#) · 고정 참조 - 남긴 계산기 판정 = 새 계산기 판정", [ka, ra === rb, ra.length > 20], [true, true, true]);
}

// ---- ② 남긴 계산기로 더 계산해도 memo · 넘침 · 스택이 그대로(오류 · 구문 오류 · LET · 이름 · 열 전체 · 자기 칸)
{
  const doc = { sheets: [
    { id: "t01", name: "S", cells: { A1: 3, A2: { f: "=A1*2" }, A3: { f: "=SEQUENCE(2,2)" }, C1: { f: "=INDEX(A1:A4,2)" }, D1: { f: "=T!A1" } }, conds: [{ range: "A1:D6", type: "formula", value: "=OR(A1>2,ISERROR(1/0),두배>1)", style: { fill: "#00FF00" } }] },
    { id: "t02", name: "T", cells: { A1: { f: "=S!A2+1" } } }], names: { 두배: "=S!$A$2" } };
  C.recalc(doc); const fresh = clone(doc); C.recalc(doc, { retain: true });
  const c = C.retained();
  const snap = () => J({ memo: [...c.memo].map(([k, v]) => [k, enc(v)]), spill: [...c.spill].map(([k, v]) => [k, enc(v[0]), v[1]]), extent: [...c.extent], busy: c.busy.size, at: c.at.length, ids: c.ids.length, scope: c.scope.length, naming: c.naming.size, depth: c.depth, cyc: c.cyc, rolls: c.rolls, pend: c.pend.size });
  const s0 = snap();
  const ev = C.evaluator(doc), got = [], want = [];
  const srcs = ["=1/0", "=A1+", "=SUM(A:A)", "=LET(x,2,x*A2)", "=두배*2", "=A3#", "=SUM(A3#)", "=A2", "=INDEX(A3#,2,2)", "=T!A1", "=없는함수(1)", "=LAMBDA(x,x)", "=C1", "=D1*2"];
  for (const src of srcs) got.push(enc(ev("t01", "B5", src)));
  for (const src of srcs) want.push(enc(C.evaluator(fresh)("t01", "B5", src)));  // 새 계산기(조각마다 새로)
  const cf = J([...C.condEval(doc.sheets[0], doc.sheets[0].conds, { doc })]);
  eq("남긴 계산기 - 조각 계산 · 조건부 서식 판정 뒤 memo · 넘침 · 범위 크기 · 스택 · 순환 · 되돌림이 그대로", [!!c, snap() === s0, C.retained() === c], [true, true, true]);
  eq("남긴 계산기 - 조각 계산 값(오류 · 구문 오류 · 열 전체 · LET · 이름 · 넘친 범위 · 다른 탭 · 모르는 함수 · LAMBDA) = 새 계산기", got, want);
  eq("남긴 계산기 - 판정 = 새 계산기 판정 · 값이 실제로 나옴", [cf === J([...C.condEval(fresh.sheets[0], fresh.sheets[0].conds, { doc: fresh })]), got[2], got[9]], [true, 13, 7]);
}

// ---- ③ 새 계산기와 값이 다를 수 있으면 남기지 않는다
{
  const R = (doc, opt) => { C.recalc(doc, { retain: true, ...(opt || {}) }); return !!C.retained(); };
  const base = () => ({ sheets: [{ id: "t01", name: "S", cells: { A1: 1, B1: { f: "=A1*2" } } }] });
  eq("보통 문서 - 남긴다", R(base()), true);
  eq("retain 없이 recalc - 남기지 않는다(앞에 남긴 것도 버린다)", (() => { R(base()); C.recalc(base()); return C.retained(); })(), null);
  eq("keep(수동 계산 · 시트 계산) - 남기지 않는다", R(base(), { keep: () => true }), false);
  eq("순환(cyc) - 남기지 않는다", R({ sheets: [{ id: "t01", name: "S", cells: { A1: { f: "=B1+1" }, B1: { f: "=A1+1" } } }] }), false);
  eq("미리 계산 되돌림(rolls) - 남기지 않는다(빈 칸을 읽는 C1 이 먼저 · INDEX 기준 칸이 C1 을 읽음)", R({ sheets: [{ id: "t01", name: "S", cells: { C1: { f: "=B5" }, A1: { f: "=INDEX(C1:C2,1)" } } }] }), false);
  eq("계산 중인 기준 칸을 남의 칸이 건너뜀(odd) - 남기지 않는다(A1 이 먼저)", R({ sheets: [{ id: "t01", name: "S", cells: { A1: { f: "=INDEX(C1:C2,1)" }, C1: { f: "=B5" } } }] }), false);
  eq("기준 칸이 제 범위의 빈 칸을 바로 읽음 - 순서에 기대지 않는다(남긴다)", (() => { const d = { sheets: [{ id: "t01", name: "S", cells: { A1: { f: "=INDEX(B1:B5,1)" }, B1: 7 } }] }; C.recalc(d); return R(d); })(), true);
  eq("넘침이 겹침(odd · 먼저 계산한 쪽이 이긴다) - 남기지 않는다", (() => { const d = { sheets: [{ id: "t01", name: "S", cells: { B1: { f: "=SEQUENCE(2)" }, A2: { f: "=SEQUENCE(1,2)" } } }] }; C.recalc(d); return R(d); })(), false);
  {
    const d = { sheets: [{ id: "t01", name: "S", cells: { A1: { f: "=SEQUENCE(3)" }, B1: { f: "=SUM(A:A)" } } }] };
    const k1 = R(d), k2 = R(d);
    d.sheets[0].cells.A1.f = "=SEQUENCE(2)"; const k3 = R(d), k4 = R(d);
    d.sheets[0].cells.A1.f = "=SEQUENCE(4)"; const k5 = R(d);
    eq("넘친 칸이 새로 생기거나 줄면(shape) 그 recalc 는 남기지 않는다 · 모양이 그대로면 남긴다", [k1, k2, k3, k4, k5], [false, true, false, true, false]);
  }
  {
    class Pending {} class Unsupported {} class VErr {} class CVErr {} class VRange {} class VArr {}
    const lib = { Pending, Unsupported, VErr, CVErr, VRange, VArr, EMPTY: {}, MISSING: {}, toCell: (x) => x };
    let wait = true;
    C.setVba({ has: (nm) => nm === "MYF", call: () => { if (wait) throw new Pending(); return 5; } }, lib);
    const d = { sheets: [{ id: "t01", name: "S", cells: { A1: { f: "=MYF(1)" }, B1: { f: "=A1+1" } } }] };
    const k1 = R(d); wait = false; const k2 = R(d);
    C.setVba(null);
    eq("VBA 결과 대기(pend) - 남기지 않는다 · 결과가 오면 남긴다 · setVba 는 버린다", [k1, k2, C.retained()], [false, true, null]);
  }
}

// ---- ④ 쓰는 조건 - 같은 문서 객체 · forget 전 · 다른 recalc 전
{
  const mk = () => ({ sheets: [{ id: "t01", name: "S", cells: { A1: 1, B1: { f: "=A1*10" } }, conds: [{ range: "A1", type: "formula", value: "=B1>5", style: { fill: "#FF0000" } }] }] });
  const a = mk(); C.recalc(a, { retain: true });
  const b = mk(); b.sheets[0].cells.A1 = 0; C.recalc(b);  // 다른 문서 객체(retain 없이 recalc 하면 a 의 것도 버리므로 다시 남긴다)
  C.recalc(a, { retain: true });
  const cb = C.condEval(b.sheets[0], b.sheets[0].conds, { doc: b }).size, ca = C.condEval(a.sheets[0], a.sheets[0].conds, { doc: a }).size;
  const eb = enc(C.evaluator(b)("t01", "C1", "=B1"));
  eq("다른 문서 객체면 남긴 계산기를 쓰지 않는다(그 문서 값으로 판정 · 계산)", [cb, ca, eb], [0, 1, 0]);
  a.sheets[0].cells.A1 = 0; C.forget();  // 화면: 고치기 직전 prepDrop → forget
  eq("forget 뒤에는 새 계산기(바뀐 문서 값으로)", [C.retained(), C.condEval(a.sheets[0], a.sheets[0].conds, { doc: a }).size, enc(C.evaluator(a)("t01", "C1", "=B1"))], [null, 0, 0]);
  C.recalc(a, { retain: true });  // forget 은 조건부 서식 · 조각 계산용 계산기만 버린다 - 부분 재계산 상태는 다음 recalc 까지 남는다
  eq("forget 뒤 recalc - 부분 길(바뀐 칸만) · 계산기를 다시 남기고 그 값이 바뀐 문서 값", [C.incStat && C.incStat.path, !!C.retained(), C.condEval(a.sheets[0], a.sheets[0].conds, { doc: a }).size, enc(C.evaluator(a)("t01", "C1", "=B1"))], ["inc", true, 0, 0]);
  eq("doc 없이 부른 condEval 은 남긴 계산기를 쓰지 않는다", (() => { const d = mk(); C.recalc(d, { retain: true }); d.sheets[0].cells.A1 = 0; return C.condEval(d.sheets[0], d.sheets[0].conds, {}).size; })(), 0);
  C.forget();
}

// ---- ⑤ 화면 배선(sheet.js) - 고치기 직전(prepDrop)에 버리고 · 저장값을 쓰지 않는 recalc 만 남긴다
{
  const sj = fs.readFileSync(path.join(dir, "sheet.js"), "utf8");
  const line = (start) => { const i = sj.indexOf(start); return i < 0 ? "" : sj.slice(i, sj.indexOf("\n", i)); };
  eq("sheet.js prepDrop - NexaCalc.forget() 을 부른다", /NexaCalc\.forget\(\)/.test(line("  function prepDrop() ")), true);
  eq("sheet.js recalc - keep 이 없을 때만 retain", /NexaCalc\.recalc\(S\.deck, keep \? \{ keep \} : \{ retain: true \}\)/.test(sj), true);
}

console.log(`${n - bad}/${n} 통과`);
process.exit(bad ? 1 : 0);
