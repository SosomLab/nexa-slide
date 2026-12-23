// 가져오기 한도 밖 칸을 참조하는 수식 칸(PG-232 · 표지 farRef) 시험 - 화면 · 서버 없이 node 로.
// 확인: ① 표지(farRef === f · v 있음) 칸은 다시 계산하지 않고 가져온 v 를 그대로 · 그 칸을 읽는 수식은 그 값으로 정상 계산
// ② v 가 없거나 farRef 가 지금 f 와 다르면 보통 수식 ③ 부분 재계산(retain · incVerify)도 같은 결과 - 표지만 풀린 칸(같은 글)도 다시 계산
// ④ 화면 배선(sheet.js 정적) - 직접 입력(setInput)이 표지를 지움 · putCell 이 낡은 표지를 지움 · 풍선말 문구가 en.js 사전에 있음 · CSS td.far
// node studio/tests/sheet_farref_check.js
const fs = require("fs"), path = require("path"), dir = path.join(__dirname, "..");
const C = require(path.join(dir, "sheetcalc.js"));
let n = 0, bad = 0;
const J = JSON.stringify;
const eq = (name, got, want) => { n++; const ok = J(got) === J(want); if (!ok) bad++; console.log(`${ok ? "PASS" : "FAIL"} ${name}${ok ? "" : " :: " + J(got) + " ≠ " + J(want)}`); };
const mk = () => ({ sheets: [{ id: "t01", name: "S", cells: {
  A1: 1,
  B1: { f: "=A20", v: 7, farRef: "=A20" },
  B3: { f: "=SUM(A1:A20)", v: 8, farRef: "=SUM(A1:A20)" },
  C1: { f: "=B1+1", v: 0 },
  C3: { f: "=B3*10" },
  B4: { f: "=A20", farRef: "=A20" },
  B5: { f: "=A20+0", v: 9, farRef: "=A20" },
} }, { id: "t02", name: "T", cells: { A1: { f: "=S!B1*2" } } }] });
const V = (d, k, t = 0) => { const x = d.sheets[t].cells[k]; return x && typeof x === "object" ? x.v : x; };

// ---- ① ② 전체 길
{
  const d = mk(); C.recalc(d);
  eq("① 표지 칸 = 가져온 값 B1", V(d, "B1"), 7);
  eq("① 표지 칸 = 가져온 값 B3(범위)", V(d, "B3"), 8);
  eq("① 표지 칸을 읽는 수식 C1", V(d, "C1"), 8);
  eq("① 표지 칸을 읽는 수식 C3", V(d, "C3"), 80);
  eq("① 다른 탭에서 읽음 T!A1", V(d, "A1", 1), 14);
  eq("② v 없는 표지 = 보통 수식 B4", V(d, "B4"), 0);
  eq("② farRef ≠ f = 보통 수식 B5", V(d, "B5"), 0);
  eq("farKept 판정", ["B1", "B3", "C1", "B4", "B5"].map((k) => C.farKept(d.sheets[0].cells[k])), [true, true, false, false, false]);
  eq("② 낡은 표지는 계산 뒤 지움(B4 · B5 - 계산값으로 굳지 않게)", ["B4", "B5"].map((k) => "farRef" in d.sheets[0].cells[k]), [false, false]);
  d.sheets[0].cells.A20 = 3; C.recalc(d);
  eq("② 지운 뒤 입력을 따라감 B4 · 표지 칸 B1 그대로", [V(d, "B4"), V(d, "B1")], [3, 7]);
  eq("farKept 꼴이 아닌 것", [C.farKept(null), C.farKept(5), C.farKept({ v: 1, farRef: "=A1" }), C.farKept({ f: "=A1", v: 1, farRef: true })], [false, false, false, false]);
}

// ---- ③ 부분 길(retain) - 전체 계산과 견주는 검증 모드
{
  C.incVerify = true;
  const d = mk(); C.recalc(d, { retain: true });
  d.sheets[0].cells.A1 = 5; C.recalc(d, { retain: true });
  eq("③ 입력이 바뀌어도 표지 칸 그대로 B3", V(d, "B3"), 8);
  eq("③ 의존 C1 그대로(B1 표지)", V(d, "C1"), 8);
  d.sheets[0].cells.B1 = { f: "=A20+0", v: 7, farRef: "=A20" }; C.recalc(d, { retain: true });
  eq("③ 수식 글이 바뀌면 풀림 B1", V(d, "B1"), 0);
  eq("③ 풀린 칸의 의존 C1 · T!A1", [V(d, "C1"), V(d, "A1", 1)], [1, 0]);
  const b3 = { ...d.sheets[0].cells.B3 }; delete b3.farRef; d.sheets[0].cells.B3 = b3; C.recalc(d, { retain: true });
  eq("③ 같은 글에서 표지만 지움 → 다시 계산 B3", V(d, "B3"), 5);
  eq("③ 그 의존 C3", V(d, "C3"), 50);
  eq("③ 부분 길로 돌았나(마지막)", C.incStat && C.incStat.path, "inc");
  C.incVerify = false;
}

// ---- ④ 화면 배선(정적)
{
  const sj = fs.readFileSync(path.join(dir, "sheet.js"), "utf8"), en = fs.readFileSync(path.join(dir, "i18n", "en.js"), "utf8"), html = fs.readFileSync(path.join(dir, "sheet.html"), "utf8");
  const tip = (/const FAR_TIP = \(\) => \{ const s = "([^"]+)"/.exec(sj) || [])[1];
  eq("④ 풍선말 문구", tip, "한도 밖 칸을 참조 - 가져온 값 표시 중 · 제한 없이 다시 가져오면 풀림");
  eq("④ en.js 사전에 있음", !!tip && en.includes(`"${tip}":`), true);
  eq("④ setInput 이 표지를 지움", /function setInput\(sh, k, text\) \{\s*const o = \{ \.\.\.cellObj\(sh, k\) \}; delete o\.f; delete o\.v; delete o\.sp; delete o\.farRef;/.test(sj), true);
  eq("④ farAt = NexaCalc.farKept", /const farAt = \(sh, k\) => !!\(window\.NexaCalc && NexaCalc\.farKept && NexaCalc\.farKept\(sh\.cells\[k\]\)\);/.test(sj), true);
  eq("④ endEdit(commit, sure) - 같은 글은 sure(Enter · Tab)일 때만 표지 칸 넣기", /function endEdit\(commit, sure\) \{/.test(sj) && /if \(commit && \(text !== orig \|\| \(sure && farAt\(sheet\(\), key\(r, c\)\)\)\)\) \{ mutate\(\(\) => \{ const sh = sheet\(\); setInput\(sh, key\(r, c\)/.test(sj), true);
  eq("④ sure 를 주는 곳은 칸 안 편집기의 Enter · Tab 두 곳뿐", [(sj.match(/endEdit\(true, true\)/g) || []).length, /if \(e\.key === "Enter"\) \{ e\.preventDefault\(\); endEdit\(true, true\); advance/.test(sj), /if \(e\.key === "Tab"\) \{ e\.preventDefault\(\); endEdit\(true, true\); advance/.test(sj)], [2, true, true]);
  eq("④ 그 밖의 endEdit 는 sure 없음(blur · 화살표 · 탭 전환 · 저장)", [/ed\.addEventListener\("blur", \(e\) => \{ if \(S\.edit && e\.relatedTarget !== \$\("#fxIn"\)\) endEdit\(true\); \}\);/.test(sj), /function switchTab\(i\) \{ if \(S\.edit\) endEdit\(true\);/.test(sj), /e\.preventDefault\(\); endEdit\(true\);\s*move\(/.test(sj)], [true, true, true]);
  eq("④ Esc = endEdit(false) 그대로", /if \(e\.key === "Escape"\) \{ e\.preventDefault\(\); endEdit\(false\); return; \}/.test(sj), true);
  eq("④ 입력줄 Enter/Tab - 같은 글이어도 표지 칸이면 setInput", /if \(tv !== rawText\(sheet\(\), k\) \|\| farAt\(sheet\(\), k\)\) \{ const r0 = S\.cur\.r, c0 = S\.cur\.c; mutate\(\(\) => setInput\(sheet\(\), k, tv\)\);/.test(sj), true);
  {  // 넣기 결정 + setInput 원문을 떼어 실행 - 표지 칸에 같은 글 → 표지 풀림 · 다시 계산 / 표지 없는 칸 같은 글 → 넣지 않음
    const body = (/function setInput\(sh, k, text\) \{([\s\S]*?)\n  \}/.exec(sj) || [])[1] || "";
    const cellObj = (sh, k) => { const v = sh.cells[k]; return v == null ? {} : typeof v === "object" ? v : { v }; };
    const putCell = (sh, k, o) => { if (o.farRef !== undefined && o.farRef !== o.f) delete o.farRef; sh.cells[k] = o; };
    const setInput = new Function("cellObj", "putCell", "parseNumberText", "sh", "k", "text", body).bind(null, cellObj, putCell, () => null);
    const farAt = (sh, k) => C.farKept(sh.cells[k]);
    const d = mk(), sh = d.sheets[0]; C.recalc(d);
    const commit = (k, text, sure) => { const orig = cellObj(sh, k).f || ""; if (text !== orig || (sure && farAt(sh, k))) { setInput(sh, k, text); C.recalc(d); return true; } return false; };
    eq("④ 표지 칸 B1 에 같은 글 + 다른 칸 누르기 · 화살표(sure 없음) → 넣지 않음 · 표지 · 7 유지", [commit("B1", "=A20", false), "farRef" in sh.cells.B1, V(d, "B1")], [false, true, 7]);
    eq("④ 표지 칸 B3 에 바뀐 글 + 다른 칸 누르기 → 넣음(전과 같다) · 표지 풀림", [commit("B3", "=SUM(A1:A19)", false), "farRef" in sh.cells.B3, V(d, "B3")], [true, false, 1]);
    eq("④ 표지 칸 B1 에 같은 글 + Enter/Tab(sure) → 넣음 · 표지 풀림 · 0 · 의존 C1 = 1", [commit("B1", "=A20", true), "farRef" in sh.cells.B1, V(d, "B1"), V(d, "C1")], [true, false, 0, 1]);
    eq("④ 표지 없는 칸 C1 에 같은 글 + Enter → 넣지 않음(변화 없음)", commit("C1", "=B1+1", true), false);
  }
  eq("④ putCell 이 낡은 표지를 지움", /if \(x\.farRef !== undefined && x\.farRef !== x\.f\) delete x\.farRef;/.test(sj), true);
  eq("④ 칸 class far", /if \(far\) cls\.push\("far"\);/.test(sj), true);
  eq("④ CSS td.far", /#grid td\.far > \.cv::before \{/.test(html), true);
  for (const f of ["sheetx.js", "sheetfill.js"]) eq(`④ ${f} CONTENT 에 farRef(서식 복사 · 채우기가 서식으로 옮기지 않음)`, /const CONTENT = \[[^\]]*"farRef"/.test(fs.readFileSync(path.join(dir, f), "utf8")), true);
}

console.log(`\n${n - bad}/${n} 통과`);
process.exit(bad ? 1 : 0);
