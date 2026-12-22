// 시트 격자 다시 그리기 빠르게 시험 - 화면 · 서버 없이 sheet.js · sheetx.js 원문에서 함수를 떼어 node 로 확인 + 배선 정적 확인.
// 스크롤로 다시 그릴 때(renderGrid(true))만 탭 전체를 훑어 만든 사전 결과(G.prep - gridPrep)를 다시 쓰고, 문서를 바꾸는 길마다 버린다(prepDrop).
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
  const S = { deck: null }, TH = { theme: null }, G = { prep: null };
  let cf = 0, tb = 0;
  const window = { NexaSheetX: { condMap: () => { cf++; return new Map([[1, { fill: "#FF0000" }]]); }, tableMap: () => { tb++; return null; } } }, NexaSheetX = window.NexaSheetX;
  const effCell = (raw) => (raw && typeof raw === "object" ? raw : { v: raw }), bdSides = (bd) => bd, SB = { win: (a, b) => a || b };
  ${lineOf("  const prepOk = ")}
  ${fnOf("gridPrep")}
  return { S, TH, G, prepOk, gridPrep, merges, calls: () => [cf, tb] };`)();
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
// ---- merges 기억(P4) - 같은 배열 · 같은 내용이면 전 것 · 배열은 사본 · 그 자리에서 고쳐도(push) 따라온다
{
  const t = { merges: ["A1:B2"] }, a = F.merges(t), b = F.merges(t);
  a.push({ r1: 9, c1: 9, r2: 9, c2: 9 });
  const c = F.merges(t); t.merges.push("D4:E5"); const d = F.merges(t);
  eq("merges - 기억 · 사본 · 그 자리 push 도 따라온다 · 목록 없음", [a !== b, b.length, c.length, d.length, J(d[1]), F.merges({}).length], [true, 1, 1, 2, J({ r1: 3, c1: 3, r2: 4, c2: 4 }), 0]);
}

// ---- 배선(정적)
const rg = fnOf("renderGrid"), gp = fnOf("gridPrep");
eq("renderGrid - 스크롤로 부를 때(true)만 prepOk 로 다시 쓰고 · 아니면 새로 만들어 G.prep 에", [/const P0 = fromScroll === true && prepOk\(G\.prep, sh\) \? G\.prep : null;/.test(rg), /= P0 \|\| \(G\.prep = gridPrep\(sh, rows, cols\)\);/.test(rg), /const \{ rows, cols \} = P0 \|\| viewDims\(sh\);/.test(rg)], [true, true, true]);
eq("renderGrid - 탭 전체를 훑는 일은 gridPrep 에만(칸 전체 · 조건부 서식 · 표)", [/Object\.(entries|keys)\(sh\.cells\)|condMap\(|tableMap\(|merges\(sh\)/.test(rg), /Object\.entries\(sh\.cells\)/.test(gp) && /Object\.keys\(sh\.cells\)/.test(gp) && /condMap\(sh\)/.test(gp) && /tableMap\(sh\)/.test(gp)], [false, true]);
eq("스크롤 경로 = onGridScroll · scrollIntoView(창 밖) 두 곳만 renderGrid(true)", [count(sj, "renderGrid(true); renderSel();"), /renderGrid\(true\); renderSel\(\);/.test(fnOf("onGridScroll")), /renderGrid\(true\); renderSel\(\);/.test(fnOf("scrollIntoView"))], [2, true, true]);
const saver = sj.slice(sj.indexOf("    onMerged: (r) => {"), sj.indexOf("\n    },", sj.indexOf("    onMerged: (r) => {")));
eq("무효화 - snapshot · afterChange · recalc · 합친 저장 · 탭 전환 · 확대 · VBA 결과", [/prepDrop\(\)/.test(lineOf("  function snapshot() ")), /prepDrop\(\)/.test(fnOf("afterChange")), /prepDrop\(\)/.test(fnOf("recalc")), /prepDrop\(\)/.test(saver), /prepDrop\(\)/.test(lineOf("  function switchTab(")), /prepDrop\(\)/.test(fnOf("setZoom")), /prepDrop\(\)/.test(fnOf("vbaReady"))], [true, true, true, true, true, true, true]);
eq("실행 취소 · 다시 읽기 - afterChange · recalc 를 지난다(HIST apply · loadDeck)", [/S\.deck = deck; S\.struct = \[\]; afterChange\(\);/.test(sj), /if \(recalc\(\) && !reqBusy\(\)\)/.test(fnOf("loadDeck"))], [true, true]);
eq("탭 전환(P4) - 스크롤을 먼저 맨 위로 · 한 번만 그린다", /prepDrop\(\); \$\("#gridWrap"\)\.scrollTo\(0, 0\); renderGrid\(\); renderTabs\(\); selectRange\(/.test(lineOf("  function switchTab(")), true);
eq("onGridScroll(P4) - 위쪽 끝 = 틀 고정 아래 첫 행(G.winLo)", [/r0 > \(G\.winLo \|\| 0\)/.test(fnOf("onGridScroll")), /G\.winLo = fz\.r;/.test(rg)], [true, true]);
eq("fmlHl(P4) - 거울 크기 읽기는 참조가 있을 때만(box 함수)", [/\.\.\.box\(\)/.test(fnOf("mirror")), /mirror\(e, \$\("#edHl"\), S\.edit \? fmlRefs\(e\.value\) : \[\], \(\) => \(/.test(fnOf("fmlHl")), /^\s*const fcs = /m.test(fnOf("fmlHl").split("mirror(fx")[0])], [true, true, false]);

console.log(`\n${n - bad}/${n} 통과`);
process.exit(bad ? 1 : 0);
