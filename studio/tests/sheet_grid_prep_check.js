// 시트 격자 다시 그리기 빠르게 시험 - 화면 · 서버 없이 sheet.js · sheetx.js 원문에서 함수를 떼어 node 로 확인 + 배선 정적 확인.
// 스크롤로 다시 그릴 때(renderGrid(true)) · 탭 전환(renderGrid("tab"))만 탭 전체를 훑어 만든 사전 결과(G.preps - 탭별 gridPrep)를 다시 쓰고, 문서를 바꾸는 길마다 모두 버린다(prepDrop).
// node studio/tests/sheet_grid_prep_check.js
const fs = require("fs"), path = require("path"), dir = path.join(__dirname, "..");
let n = 0, bad = 0;
const J = JSON.stringify;
const eq = (name, got, want) => { n++; const ok = J(got) === J(want); if (!ok) bad++; console.log(`${ok ? "PASS" : "FAIL"} ${name}${ok ? "" : " :: " + J(got) + " ≠ " + J(want)}`); };
const read = (f) => fs.readFileSync(path.join(dir, f), "utf8");
const sj = read("sheet.js");
function fnOf(name, s = sj) {  // "  function name(" 부터 짝이 맞는 닫는 중괄호까지
  const m = new RegExp("\\n  (?:async )?function " + name + "\\(").exec(s); if (!m) throw new Error("없음 " + name); const i = m.index + 1;
  let d = 0, j = s.indexOf("{", s.indexOf(")", i));
  for (; j < s.length; j++) { if (s[j] === "{") d++; else if (s[j] === "}") { d--; if (!d) break; } }
  return s.slice(i, j + 1);
}
const lineOf = (start, s = sj) => { const i = s.indexOf(start); if (i < 0) throw new Error("없음 " + start); return s.slice(i, s.indexOf("\n", i)); };
const count = (s, sub) => s.split(sub).length - 1;

// ---- 사전 결과(gridPrep) · 다시 써도 되나(prepOk) - 순수
const F = new Function(`
  ${lineOf("  const colName = ")}
  ${lineOf("  const parseRef = ")}
  ${lineOf("  const key = ")}
  ${lineOf("  const colIndex = ")}
  ${fnOf("parseRange")}
  ${lineOf("  const merges = ")}
  const S = { deck: null }, TH = { theme: null }, G = { preps: null };
  let cf = 0, tb = 0, fg = 0;
  const window = { NexaSheetX: { condMap: () => { cf++; return new Map([[1, { fill: "#FF0000" }]]); }, tableMap: () => { tb++; return null; } }, NexaCalc: { forget: () => { fg++; } } }, NexaSheetX = window.NexaSheetX, NexaCalc = window.NexaCalc;
  const effCell = (raw) => (raw && typeof raw === "object" ? raw : { v: raw }), bdSides = (bd) => bd, SB = { win: (a, b) => a || b };
  ${lineOf("  const prepOk = ")}
  ${lineOf("  const PREP_MAX = ")}
  ${fnOf("prepDrop")}
  ${fnOf("prepGet")}
  ${fnOf("prepPut")}
  ${fnOf("gridPrep")}
  return { S, TH, G, prepOk, prepDrop, prepGet, prepPut, PREP_MAX, gridPrep, merges, calls: () => [cf, tb], forgets: () => fg };`)();
const sh = { id: "t01", name: "S", cells: { A1: 1, B2: { v: 2, bd: { b: { c: "#000", w: 1 } } }, C3: "x", A2: 3 }, merges: ["B2:C3"] };
F.S.deck = { sheets: [sh] };
const P = F.gridPrep(sh, 10, 5);
eq("gridPrep - 병합 덮개(시작 칸 = 범위 · 나머지 x)", [J(P.cover.get(1 * 4096 + 1)), P.cover.get(2 * 4096 + 2), P.cover.size], [J({ r1: 1, c1: 1, r2: 2, c2: 2 }), "x", 4]);
eq("gridPrep - 테두리 맵(병합 아래 변 = 병합 끝 행)", [...P.eB.keys()], [2 * 4096 + 1, 2 * 4096 + 2]);
eq("gridPrep - 행별 칸 목록 · 조건부 서식 · 표 스타일을 한 번씩", [J([...P.rowCells.entries()]), J(F.calls())], [J([[0, [0]], [1, [1, 0]], [2, [2]]]), J([1, 1])]);
eq("gridPrep - 격자 크기 · 확인용 정체(문서 · 탭 · 칸 묶음 · 병합 목록 · 테마)", [P.rows, P.cols, P.deck === F.S.deck, P.sh === sh, P.cells === sh.cells, P.mg === sh.merges, P.th === F.TH.theme], [10, 5, true, true, true, true, true]);
eq("prepOk - 그대로면 다시 쓴다 · 없으면 아니다", [F.prepOk(P, sh), F.prepOk(null, sh)], [true, false]);
{
  const chg = [];
  const d0 = F.S.deck; F.S.deck = { sheets: [sh] }; chg.push(F.prepOk(P, sh)); F.S.deck = d0;  // 실행 취소 · 다시 읽기 - 새 문서 객체
  chg.push(F.prepOk(P, { ...sh }));  // 다른 탭 객체
  const c0 = sh.cells; sh.cells = { ...c0 }; chg.push(F.prepOk(P, sh)); sh.cells = c0;
  const m0 = sh.merges; sh.merges = ["A1:A2"]; chg.push(F.prepOk(P, sh)); sh.merges = m0;
  F.TH.theme = { name: "t" }; chg.push(F.prepOk(P, sh)); F.TH.theme = null;
  const id0 = sh.id; sh.id = "t02"; chg.push(F.prepOk(P, sh)); sh.id = id0;
  eq("prepOk - 문서 · 탭 · 칸 묶음 · 병합 목록 · 테마 · 탭 id 가 바뀌면 다시 만든다", chg, [false, false, false, false, false, false]);
  eq("prepOk - 되돌리면 다시 쓴다", F.prepOk(P, sh), true);
}
// ---- 탭별 사전 결과(Q1 - G.preps) - 탭 id 마다 · prepOk 를 탭마다 · 최근 PREP_MAX 개 · prepDrop 은 모두 버리고 남긴 계산기도 버린다
{
  const tabs = Array.from({ length: 10 }, (_, i) => ({ id: "t" + (i + 10), name: "T" + i, cells: { A1: i }, merges: [] }));
  F.S.deck = { sheets: [sh, ...tabs] };
  F.prepDrop();
  const f0 = F.forgets();
  const Pa = F.prepPut(F.gridPrep(sh, 10, 5)), Pb = F.prepPut(F.gridPrep(tabs[0], 10, 5));
  eq("prepGet - 탭마다 제 것(다른 탭 것을 쓰지 않음) · 없는 탭은 null", [F.prepGet(sh) === Pa, F.prepGet(tabs[0]) === Pb, F.prepGet(tabs[1])], [true, true, null]);
  { const c0 = tabs[0].cells; tabs[0].cells = { ...c0 }; const x = F.prepGet(tabs[0]); tabs[0].cells = c0; eq("prepGet - 그 탭의 정체가 바뀌면(prepOk) null · 되돌리면 다시", [x, F.prepGet(tabs[0]) === Pb], [null, true]); }
  { const d0 = F.S.deck; F.S.deck = { sheets: d0.sheets }; const x = [F.prepGet(sh), F.prepGet(tabs[0])]; F.S.deck = d0; eq("prepGet - 문서 객체가 바뀌면(실행 취소 · 다시 읽기) 모든 탭 null", x, [null, null]); }
  for (const t of tabs.slice(1)) F.prepPut(F.gridPrep(t, 10, 5));  // 탭 11개를 차례로 그림 - 최근 8개만
  eq("최근 PREP_MAX(8)개만 - 오래 안 쓴 것부터 버림", [F.PREP_MAX, F.G.preps.size, F.prepGet(sh), F.prepGet(tabs[0]), F.prepGet(tabs[1]), !!F.prepGet(tabs[2]), !!F.prepGet(tabs[9])], [8, 8, null, null, null, true, true]);
  F.prepGet(tabs[2]); F.prepPut(F.gridPrep(sh, 10, 5));  // tabs[2] 를 다시 씀 → 최근 것 · 새 탭 하나 넣으면 그다음 오래된 tabs[3] 이 빠진다
  eq("prepGet 이 쓴 탭은 최근 것으로(LRU)", [!!F.prepGet(tabs[2]), F.prepGet(tabs[3]), !!F.prepGet(sh)], [true, null, true]);
  F.prepDrop();
  eq("prepDrop - 모든 탭 것을 버리고 남긴 계산기도 버림(NexaCalc.forget)", [F.G.preps, F.prepGet(tabs[9]), F.forgets() - f0], [null, null, 1]);
  F.S.deck = { sheets: [sh] };
}
// ---- merges 기억(P4) - 같은 배열 · 같은 내용이면 전 것 · 배열은 사본 · 그 자리에서 고쳐도(push) 따라온다
{
  const t = { merges: ["A1:B2"] }, a = F.merges(t), b = F.merges(t);
  a.push({ r1: 9, c1: 9, r2: 9, c2: 9 });
  const c = F.merges(t); t.merges.push("D4:E5"); const d = F.merges(t);
  eq("merges - 기억 · 사본 · 그 자리 push 도 따라온다 · 목록 없음", [a !== b, b.length, c.length, d.length, J(d[1]), F.merges({}).length], [true, 1, 1, 2, J({ r1: 3, c1: 3, r2: 4, c2: 4 }), 0]);
}

// ---- 배선(정적)
const rg = fnOf("renderGrid"), gp = fnOf("gridPrep");
eq("renderGrid - 스크롤(true) · 탭 전환(\"tab\")으로 부를 때만 그 탭의 것을 prepGet(prepOk)으로 다시 쓰고 · 아니면 새로 만들어 prepPut 으로 그 탭 자리에", [/const P0 = fromScroll === true \|\| fromScroll === "tab" \? prepGet\(sh\) : null;/.test(rg), /= P0 \|\| prepPut\(gridPrep\(sh, rows, cols\)\);/.test(rg), /const \{ rows, cols \} = P0 \|\| viewDims\(sh\);/.test(rg), /if \(!prepOk\(P, sh\)\) return null;/.test(fnOf("prepGet"))], [true, true, true, true]);
eq("탭 전환 경로 = switchTab 한 곳만 renderGrid(\"tab\")", [count(sj, 'renderGrid("tab");'), /renderGrid\("tab"\)/.test(lineOf("  function switchTab("))], [1, true]);
eq("renderGrid - 탭 전체를 훑는 일은 gridPrep 에만(칸 전체 · 조건부 서식 · 표)", [/Object\.(entries|keys)\(sh\.cells\)|condMap\(|tableMap\(|merges\(sh\)/.test(rg), /Object\.entries\(sh\.cells\)/.test(gp) && /Object\.keys\(sh\.cells\)/.test(gp) && /condMap\(sh\)/.test(gp) && /tableMap\(sh\)/.test(gp)], [false, true]);
eq("스크롤 경로 = onGridScroll · scrollIntoView(창 밖) 두 곳만 renderGrid(true)", [count(sj, "renderGrid(true); renderSel();"), /renderGrid\(true\); renderSel\(\);/.test(fnOf("onGridScroll")), /renderGrid\(true\); renderSel\(\);/.test(fnOf("scrollIntoView"))], [2, true, true]);
const saver = sj.slice(sj.indexOf("    onMerged: (r) => {"), sj.indexOf("\n    },", sj.indexOf("    onMerged: (r) => {")));
eq("무효화 - snapshot · afterChange · recalc · 합친 저장 · 확대 · VBA 결과는 버리고 · 탭 전환(Q1 - 문서 그대로)은 버리지 않음", [/prepDrop\(\)/.test(lineOf("  function snapshot() ")), /prepDrop\(\)/.test(fnOf("afterChange")), /prepDrop\(\)/.test(fnOf("recalc")), /prepDrop\(\)/.test(saver), /prepDrop\(\)/.test(lineOf("  function switchTab(")), /prepDrop\(\)/.test(fnOf("setZoom")), /prepDrop\(\)/.test(fnOf("vbaReady"))], [true, true, true, true, false, true, true]);
eq("사전 결과 자리 - G.preps 만(옛 G.prep 은 없음) · 고치는 곳은 prepDrop · prepPut · prepGet 뿐", [/\bG\.prep\b/.test(sj), /G\.preps = /.test(sj.replace(fnOf("prepDrop"), "").replace(fnOf("prepPut"), ""))], [false, false]);
eq("실행 취소 · 다시 읽기 - afterChange · recalc 를 지난다(HIST apply · loadDeck)", [/S\.deck = deck; S\.struct = \[\]; afterChange\(\);/.test(sj), /if \(recalc\(\) && !reqBusy\(\)\)/.test(fnOf("loadDeck"))], [true, true]);
eq("탭 전환(P4) - 스크롤을 먼저 맨 위로 · 한 번만 그린다(Q1 - 그 탭의 사전 결과를 다시 쓰는 renderGrid(\"tab\"))", /S\.drawSel = null; \$\("#gridWrap"\)\.scrollTo\(0, 0\); renderGrid\("tab"\); renderTabs\(\); selectRange\(/.test(lineOf("  function switchTab(")), true);
eq("onGridScroll(P4) - 위쪽 끝 = 틀 고정 아래 첫 행(G.winLo)", [/r0 > \(G\.winLo \|\| 0\)/.test(fnOf("onGridScroll")), /G\.winLo = fz\.r;/.test(rg)], [true, true]);
eq("fmlHl(P4) - 거울 크기 읽기는 참조가 있을 때만(box 함수)", [/\.\.\.box\(\)/.test(fnOf("mirror")), /mirror\(e, \$\("#edHl"\), S\.edit \? fmlRefs\(e\.value\) : \[\], \(\) => \(/.test(fnOf("fmlHl")), /^\s*const fcs = /m.test(fnOf("fmlHl").split("mirror(fx")[0])], [true, true, false]);

// ---- 유효성 표지 dvMarks(P2) - 그린 칸만 · 같은 격자 판이면 건너뜀 · 계산기 하나
{
  const sx = read("sheetx.js");
  const mkTd = (r, c) => { const cls = new Set(); return { dataset: { r: String(r), c: String(c) }, classList: { add: (k) => cls.add(k), remove: (k) => cls.delete(k), contains: (k) => cls.has(k) }, cls }; };
  const tds = [];
  for (const r of [0, 1, 2, ...Array.from({ length: 41 }, (_, i) => 100 + i)]) for (let c = 0; c < 3; c++) if (!(r === 101 && c === 1)) tds.push(mkTd(r, c));  // 틀 고정 0~2행 + 창 100~140행 · B102 는 병합에 덮임
  const G = { rows: 1000, cols: 10, gen: 1 };
  const cells = { A1: 5, A2: 20, A101: 50, B102: 99, A300: 99, C1: "다", C2: "가", B1: "" };
  const sh = { id: "t01", cells, validations: [{ range: "A1:B400", type: "whole", op: "le", v1: "10" }, { range: "C1:C3", list: ["가", "나"] }] };
  const D = new Function("tdsAll", "G", "sh", `
    ${lineOf("  const colName = ")}
    ${lineOf("  const parseRef = ")}
    ${lineOf("  const key = ")}
    ${lineOf("  const colIndex = ")}
    ${fnOf("parseRange")}
    ${fnOf("clampRange")}
    let oks = 0, evs = 0;
    const x = { G, sheet: () => sh, parseRange, clampRange, key };
    const X = () => x, N = () => ({ S: { deck: { sheets: [sh] } }, display: (o) => (o.v == null ? "" : String(o.v)), effCell: (raw) => (raw && typeof raw === "object" ? raw : { v: raw }) });
    const window = { NexaCalc: { evaluator: () => { evs++; return () => 0; } } }, NexaCalc = window.NexaCalc;
    const document = { querySelectorAll: (sel) => (sel === "#grid td.dvx" ? tdsAll.filter((t) => t.classList.contains("dvx")) : sel === "#grid td[data-r]" ? tdsAll : []) };
    const $ = () => { throw new Error("칸마다 querySelector 를 쓰지 않는다"); };
    ${lineOf("  const dvType = ", sx)}
    const dvItems = (dv) => dv.list;
    let dvGen = null, DVC = null, sawDvc = 0;
    const dvOk = (s, dv, r, c) => { oks++; if (DVC) sawDvc++; return +s.cells[key(r, c)] <= 10; };
    ${fnOf("dvMarks", sx)}
    return { dvMarks, st: () => ({ oks, evs, sawDvc, DVC }) };`)(tds, G, sh);
  const marked = () => tds.filter((t) => t.cls.has("dvx")).map((t) => key2(t)).sort();
  const key2 = (t) => String.fromCharCode(65 + +t.dataset.c) + (+t.dataset.r + 1);
  D.dvMarks();
  eq("dvMarks - 그린 칸에만 표지(창 밖 A300 · 덮인 B102 는 보지도 않음)", marked(), ["A101", "A2", "C1"]);
  eq("dvMarks - 규칙 판정은 그린 칸 가운데 값 있는 칸만 · 계산기 하나를 같이 씀 · 끝나면 놓음", [D.st().oks, D.st().evs, D.st().sawDvc, D.st().DVC], [3, 1, 3, null]);
  D.dvMarks();
  eq("dvMarks - 같은 격자 판(G.gen)이면 건너뜀(onGrid 뒤 onChange)", [D.st().oks, D.st().evs, marked().length], [3, 1, 3]);
  cells.A2 = 1; G.gen++; D.dvMarks();
  eq("dvMarks - 판이 바뀌면 다시(지운 뒤 붙임)", [marked(), D.st().evs], [["A101", "C1"], 2]);
  const dvm = fnOf("dvMarks", sx), api = sx.slice(sx.indexOf("  window.NexaSheetX = {"));
  eq("배선 - 칸마다 querySelector 없음 · onSel 은 dvMarks 를 부르지 않음 · onGrid · onChange 는 부름", [/\$\(`#grid td\[data-r=/.test(dvm), /onSel: \(\) => \{ [^}]*dvMarks\(\)/.test(api), /onGrid: \(\) => \{ [^}]*dvMarks\(\)/.test(api), /onChange: \(\) => \{ [^}]*dvMarks\(\)/.test(api)], [false, false, true, true]);
  eq("배선 - dvEval 은 dvMarks 안이면 계산기(DVC) · 아니면 evalText", /const v = DVC \? DVC\(x\.sheet\(\)\.id, x\.key\(r, c\), f\) : NexaCalc\.evalText\(/.test(fnOf("dvEval", sx)), true);
  eq("배선 - 격자 판: 칸을 새로 그리면 · 문서가 바뀌었을 수 있으면 늘린다", [/\$\("#grid"\)\.innerHTML = h\.join\(""\); G\.gen = \(G\.gen \|\| 0\) \+ 1;/.test(fnOf("renderGrid")), /G\.gen = \(G\.gen \|\| 0\) \+ 1/.test(lineOf("  function prepDrop() "))], [true, true]);
}

console.log(`\n${n - bad}/${n} 통과`);
process.exit(bad ? 1 : 0);
