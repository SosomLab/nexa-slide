// 시트 행 · 열 삽입/삭제 메뉴 = 엑셀과 같게(feat/sheet-rowcol-menu) - 화면 · 서버 없이 sheet.js 원문에서 함수를 떼어 가짜 상태로 돌린다.
//   ① 행 · 열 머리 메뉴(headMenuItems) - 한 단계(하위 메뉴 없음) · 차례 · 삽입/삭제가 처음 화면 · 고른 행(열) 수만큼 · 숨기기 취소 켜짐 조건
//   ② 칸 메뉴(gridMenuItems) - '삽입…' · '삭제…'(창) · 행/열 전체를 골랐으면 '삽입' · '삭제'(바로) · 들머리 insDel 로
//   ③ 셀 삽입/삭제 창 - 고르기 넷 · 기본값(아래로 밀기 · 위로 밀기) · 글자 단축키 · 고르기 → 할 일(insDelPlan)
//   ④ 들머리 insDel - 행/열 전체면 바로(axisOp) · 시트 전체면 알림 · 그 밖은 창 · 보호(protDeny)
//   ⑤ 단축키(insDelKey) - Ctrl++ · Ctrl+Shift+= · 숫자패드 + · Ctrl+- · 숫자패드 − · Ctrl+= 는 건드리지 않음 · 배선(onEditorKey)
//   ⑥ 머리 오른쪽 클릭 선택(headKeep) · 도구줄 '행·열 ▾'(rowColMenu) 한 단계 ≤ 14 · 단축키 창 글 · 영어 사전
// 실행: node studio/tests/sheet_rowcol_menu_check.js
const fs = require("fs"), path = require("path");
const dir = path.join(__dirname, "..");
const src = fs.readFileSync(path.join(dir, "sheet.js"), "utf8");
let n = 0, bad = 0;
const J = JSON.stringify;
const eq = (name, got, want) => { n++; const ok = J(got) === J(want); if (!ok) bad++; console.log(`${ok ? "PASS" : "FAIL"} ${name}${ok ? "" : " :: " + J(got) + " ≠ " + J(want)}`); };

function cut(name) {  // "function name(" 부터 짝이 맞는 닫는 중괄호까지
  let i = src.indexOf("  function " + name + "("); if (i < 0) i = src.indexOf("  async function " + name + "("); if (i < 0) throw new Error("없음 " + name);
  let d = 0; const j = src.indexOf("{", src.indexOf(")", i));
  for (let k = j; k < src.length; k++) { if (src[k] === "{") d++; else if (src[k] === "}") { d--; if (!d) return src.slice(i, k + 1); } }
  throw new Error("짝 없음 " + name);
}
const line = (start) => { const i = src.indexOf(start); if (i < 0) throw new Error("없음 " + start); return src.slice(i, src.indexOf("\n", i)); };
function run(code, env) {  // 떼어 낸 함수가 쓰는 이름 - env 에 있으면 그 값, 전역이면 그것, 아니면 아무것도 안 하는 함수
  const stub = () => undefined;
  const scope = new Proxy({}, { has: (o, k) => typeof k === "string", get: (o, k) => (k === Symbol.unscopables ? undefined : k in env ? env[k] : k in globalThis ? globalThis[k] : stub) });
  return new Function("__scope", `with (__scope) { ${code} }`)(scope);
}
const colName = (c) => { let s = ""; c++; while (c > 0) { const m = (c - 1) % 26; s = String.fromCharCode(65 + m) + s; c = Math.floor((c - 1) / 26); } return s; };
const isBtn = (it) => it !== "-" && it && !it.h && !it.html;
const labels = (items) => items.filter(isBtn).map((x) => x.label);
const PURE = ["insDelKey", "selWhole", "headKeep", "insDelPlan"].map(cut).join("\n") + "\n" + ["const INS_OPTS = ", "const DEL_OPTS = ", "const INSDEL_DEF = "].map(line).join("\n");
const P = run(`${PURE}\nreturn { insDelKey, selWhole, headKeep, insDelPlan, INS_OPTS, DEL_OPTS, INSDEL_DEF };`, {});

// ---------------------------------------------------------------- ① 행 · 열 머리 메뉴
const calls = [];
const headEnv = (hidden) => ({ colName, insDelPlan: P.insDelPlan, sheet: () => hidden || {}, axisOp: (...a) => calls.push(["axisOp", ...a]), sizeDialog: (a) => calls.push(["sizeDialog", a]), clearRange: (g) => calls.push(["clearRange", g]),
  window: { NexaSheetX: { hide: (a, on) => calls.push(["hide", a, on]) } } });
const head = (axis, g, hidden) => run(`${cut("headMenuItems")}\nreturn headMenuItems;`, headEnv(hidden))(axis, g);
const rowG = { r1: 2, r2: 4, c1: 0, c2: 25 }, colG = { r1: 0, r2: 99, c1: 1, c2: 1 };
const R = head("r", rowG), C = head("c", colG);
eq("행 머리 메뉴 차례(엑셀) - 잘라내기 · 복사 · 붙여넣기 | 삽입 · 삭제 · 내용 지우기 | 셀 서식… · 행 높이… · 숨기기 · 숨기기 취소 | AI 요청", labels(R),
  ["잘라내기", "복사", "붙여넣기", "삽입", "삭제", "내용 지우기", "셀 서식…", "행 높이…", "숨기기", "숨기기 취소", "이 범위에 AI 요청 남기기"]);
eq("열 머리 메뉴 = 같은 구성 + '열 너비…'", labels(C), ["잘라내기", "복사", "붙여넣기", "삽입", "삭제", "내용 지우기", "셀 서식…", "열 너비…", "숨기기", "숨기기 취소", "이 범위에 AI 요청 남기기"]);
eq("머리 메뉴 - 하위 메뉴 없음(한 단계) · 처음 화면 ≤ 14", [R.some((x) => isBtn(x) && x.sub), C.some((x) => isBtn(x) && x.sub), labels(R).length <= 14], [false, false, true]);
eq("머리 메뉴 제목 - 행 3~5 (3개) · 열 B", [R[0].h, C[0].h], ["행 3~5 (3개)", "열 B"]);
eq("머리 메뉴 단축키 표시 - 삽입 Ctrl++ · 삭제 Ctrl+- · 숨기기 Ctrl+9 / Ctrl+0", [R, C].map((m) => ["삽입", "삭제", "숨기기"].map((l) => m.find((x) => x && x.label === l).key)), [["Ctrl++", "Ctrl+-", "Ctrl+9"], ["Ctrl++", "Ctrl+-", "Ctrl+0"]]);
calls.length = 0;
for (const l of ["삽입", "삭제", "행 높이…", "숨기기", "숨기기 취소"]) R.find((x) => x && x.label === l).act();
C.find((x) => x.label === "삽입").act(); C.find((x) => x.label === "열 너비…").act();
eq("머리 메뉴 실행 - 행 3~5 위에 3개 삽입 · 3개 삭제(바로) · 행 높이 창 · 숨기기 · 숨기기 취소 / 열 B 왼쪽에 1개 · 열 너비 창", calls,
  [["axisOp", "r", 2, 3], ["axisOp", "r", 2, -3], ["sizeDialog", "r"], ["hide", "r", true], ["hide", "r", false], ["axisOp", "c", 1, 1], ["sizeDialog", "c"]]);
const dis = (axis, g, hidden) => head(axis, g, hidden).find((x) => x && x.label === "숨기기 취소").disabled;
eq("숨기기 취소 켜짐 - 숨긴 행 없음 = 꺼짐 · 고른 범위 안 · 바로 위 · 바로 아래 = 켜짐 · 멀리 = 꺼짐 · 필터로 가린 행은 세지 않음", [
  dis("r", rowG, {}), dis("r", rowG, { hiddenRows: ["4"] }), dis("r", rowG, { hiddenRows: ["2"] }), dis("r", rowG, { hiddenRows: ["6"] }), dis("r", rowG, { hiddenRows: ["9"] }), dis("r", rowG, { filter: { rows: ["4"] } })],
  [true, false, false, false, true, true]);
eq("숨기기 취소 켜짐 - 열(열 B 옆 A · C)", [dis("c", colG, { hiddenCols: ["C"] }), dis("c", colG, { hiddenCols: ["A"] }), dis("c", colG, { hiddenCols: ["E"] })], [false, false, true]);

// ---------------------------------------------------------------- ② 칸 메뉴
const CMT = { menuItem: () => ({ label: "새 댓글", key: "Ctrl+Alt+M" }) };
const grid = (g, note) => {
  const env = { S: { cur: { r: 0, c: 0 } }, G: { rows: 100, cols: 26 }, CMT, sheet: () => ({ name: "Sheet1" }), rangeName: () => "A1", key: (r, c) => r + "," + c, cellObj: () => (note ? { note: "메모" } : {}), mergeAt: () => null,
    insDel: (d) => calls.push(["insDel", d]), NexaShape: { kindList: () => [] } };
  return run(`${cut("selWhole")}\n${cut("gridMenuItems")}\nreturn gridMenuItems;`, env)(g, { x: 1, y: 1 });
};
const cellM = grid({ r1: 1, c1: 1, r2: 2, c2: 2 }), rowM = grid(rowG), colM = grid(colG), allM = grid({ r1: 0, c1: 0, r2: 99, c2: 25 });
const pair = (m) => labels(m).filter((l) => /^(삽입|삭제)/.test(l));
eq("칸 메뉴 - 칸 범위 = '삽입…' · '삭제…'(창) · 행 전체 · 열 전체 = '삽입' · '삭제'(바로) · 시트 전체 = 창 문구('…')", [pair(cellM), pair(rowM), pair(colM), pair(allM)],
  [["삽입…", "삭제…"], ["삽입", "삭제"], ["삽입", "삭제"], ["삽입…", "삭제…"]]);
eq("칸 메뉴 - 옛 하위 메뉴 '행·열 삽입·삭제…' 없음 · 삽입/삭제는 '셀 병합' 바로 뒤", [labels(cellM).includes("행·열 삽입·삭제…"), labels(cellM).indexOf("삽입…") - labels(cellM).indexOf("셀 병합")], [false, 1]);
calls.length = 0; cellM.find((x) => x && x.label === "삽입…").act(); cellM.find((x) => x && x.label === "삭제…").act();
eq("칸 메뉴 실행 - 들머리 insDel(삽입 false · 삭제 true)", calls, [["insDel", false], ["insDel", true]]);
eq("칸 메뉴 처음 화면 ≤ 14(메모 없는 칸 · 메모 있는 칸)", [labels(cellM).length <= 14, labels(grid({ r1: 1, c1: 1, r2: 2, c2: 2 }, true)).length <= 14], [true, true]);

// ---------------------------------------------------------------- ③ 셀 삽입/삭제 창
eq("창 고르기 - 삽입 = 오른쪽으로 밀기(I) · 아래로 밀기(D) · 행 전체(R) · 열 전체(C) / 삭제 = 왼쪽으로 밀기(L) · 위로 밀기(U) · 행 전체(R) · 열 전체(C)", [P.INS_OPTS, P.DEL_OPTS],
  [[["right", "셀을 오른쪽으로 밀기", "i"], ["down", "셀을 아래로 밀기", "d"], ["row", "행 전체", "r"], ["col", "열 전체", "c"]], [["left", "셀을 왼쪽으로 밀기", "l"], ["up", "셀을 위로 밀기", "u"], ["row", "행 전체", "r"], ["col", "열 전체", "c"]]]);
eq("창 기본값 - 삽입 = 아래로 밀기 · 삭제 = 위로 밀기(엑셀과 같다)", P.INSDEL_DEF, { ins: "down", del: "up" });
const g2 = { r1: 1, c1: 2, r2: 3, c2: 3 };
eq("고르기 → 할 일 - 셀 밀기 넷 · 행 전체(범위 행 수 3) · 열 전체(범위 열 수 2) · 삭제는 n < 0", ["right", "down", "row", "col"].map((h) => P.insDelPlan(g2, false, h)).concat(["left", "up", "row", "col"].map((h) => P.insDelPlan(g2, true, h))),
  [{ cells: "right" }, { cells: "down" }, { axis: "r", at: 1, n: 3 }, { axis: "c", at: 2, n: 2 }, { cells: "left" }, { cells: "up" }, { axis: "r", at: 1, n: -3 }, { axis: "c", at: 2, n: -2 }]);
const dlg = cut("insDelDialog");
eq("창 배선 - ↑↓←→ 로 고르기 · 글자 단축키(e.code Key? - 한글 입력 상태도) · Enter 확인([취소]에 초점이면 취소) · Esc 취소 · 셀 밀기는 cellsOp · 행/열은 axisOp · 다른 문서로 바뀌면 안 함", [
  /k === "ArrowDown" \|\| k === "ArrowRight" \|\| k === "ArrowUp" \|\| k === "ArrowLeft"/.test(dlg), /e\.code === "Key" \+ o\[2\]\.toUpperCase\(\)/.test(dlg), /if \(k === "Enter"\) \{ e\.preventDefault\(\); if \(e\.target\.closest && e\.target\.closest\('\[data-d="no"\]'\)\) close\(\); else ok\(\);/.test(dlg),
  /if \(k === "Escape"\) \{ e\.preventDefault\(\); close\(\);/.test(dlg), /if \(p\.cells\) cellsOp\(g, p\.cells\); else axisOp\(p\.axis, p\.at, p\.n\)/.test(dlg), /if \(S\.deck !== d0\) return;/.test(dlg), /e\.stopPropagation\(\)/.test(dlg)], [true, true, true, true, true, true, true]);
eq("셀 밀기 막기(병합 · 표 · 조건부 서식 · 필터)는 그대로 shiftCells 안 cellBlock - 창에서 고른 뒤 알림", [/shiftCells\(g, how\)/.test(cut("cellsOp")), /const why = cellBlock\(sheet\(\), axis, at, lo, hi\);/.test(cut("shiftCells"))], [true, true]);

// ---------------------------------------------------------------- ④ 들머리 insDel · 보호
const route = (g, del) => { const log = []; run(`${cut("insDel")}\nreturn insDel;`, { S: { sel: g }, G: { rows: 100, cols: 26 }, selWhole: P.selWhole, insDelPlan: P.insDelPlan, axisOp: (...a) => log.push(["axisOp", ...a]), insDelDialog: (d) => log.push(["dialog", d]), toast: (t) => log.push(["toast", t]) })(del); return log; };
eq("insDel - 행 전체 = 바로 행(고른 수만큼) · 열 전체 = 바로 열 · 칸 범위 = 창 · 시트 전체 = 알림", [route(rowG, false), route(colG, true), route(g2, false), route(g2, true), route({ r1: 0, c1: 0, r2: 99, c2: 25 }, true)],
  [[["axisOp", "r", 2, 3]], [["axisOp", "c", 1, -1]], [["dialog", false]], [["dialog", true]], [["toast", "시트 전체를 고른 채로는 삭제할 수 없습니다 - 행이나 열을 고르세요"]]]);
const prot = (protect, what) => { const log = []; const r = run(`${cut("protDeny")}\nreturn protDeny;`, { sheet: () => ({ protect }), PROT_DEF: ["selectLockedCells", "selectUnlockedCells"], toast: (t) => log.push(t) })(what); return [r, log.length]; };
eq("보호 - 보호 없음 = 막지 않음 · 허용(insertRows) = 막지 않음 · 허용 안 함 = 알리고 막음 · 셀 밀기 = 보호 중 늘 막음", [prot(undefined, "insertRows"), prot({ allow: ["insertRows"] }, "insertRows"), prot({ allow: [] }, "deleteRows"), prot({ allow: ["insertRows", "deleteRows"] }, "cells")],
  [[false, 0], [false, 0], [true, 1], [true, 1]]);
eq("axisOp - 보호 이름(insertRows · deleteRows · insertColumns · deleteColumns) 뒤 shiftAxis", [/protDeny\(\(n < 0 \? "delete" : "insert"\) \+ \(axis === "r" \? "Rows" : "Columns"\)\)/.test(cut("axisOp")), /shiftAxis\(axis, at, n\)/.test(cut("axisOp"))], [true, true]);
eq("행 높이… · 열 너비… - 보호(formatRows · formatColumns) · 한 번에 mutate(실행 취소 한 단위) · 기본 크기면 적은 값을 지운다", [/protDeny\(isR \? "formatRows" : "formatColumns"\)/.test(cut("sizeDialog")), (cut("sizeDialog").match(/mutate\(/g) || []).length, /if \(v === def\) delete box\[nm\(i\)\]/.test(cut("sizeDialog"))], [true, 1, true]);

// ---------------------------------------------------------------- ⑤ 단축키
const K = (key, o) => P.insDelKey({ key, code: "", shiftKey: false, ...(o || {}) });
eq("insDelKey - '+' · Shift+'=' · 숫자패드 + · code Equal+Shift = 삽입 / '-' · 숫자패드 − = 삭제 / '=' · '_'(Shift+-) · 'a' = 없음", [
  K("+"), K("=", { shiftKey: true }), K("+", { code: "NumpadAdd" }), K("+", { code: "Equal", shiftKey: true }), K("-"), K("-", { code: "NumpadSubtract" }), K("=", { code: "Equal" }), K("_", { code: "Minus", shiftKey: true }), K("a")],
  ["ins", "ins", "ins", "ins", "del", "del", "", "", ""]);
const ek = cut("onEditorKey"), ctrlAt = ek.indexOf("if (ctrl && !e.altKey) {"), insAt = ek.indexOf("if (insDelKey(e)) { e.preventDefault(); insDel(insDelKey(e) === \"del\"); return; }"), editRet = ek.indexOf("if (S.edit) {");
eq("배선 - onEditorKey 의 Ctrl 갈래에서 insDelKey → preventDefault(브라우저 확대/축소보다 먼저) → insDel · 편집 중(S.edit)은 그 앞에서 돌아간다", [ctrlAt > 0, insAt > ctrlAt, editRet >= 0 && editRet < ctrlAt], [true, true, true]);
eq("배선 - 확대는 Ctrl+휠만(NexaZoom keys: false - Ctrl+− · Ctrl++ 는 시트 몫)", /NexaZoom\.bind\(\{[^\n]*keys: false/.test(src), true);

// ---------------------------------------------------------------- ⑥ 머리 오른쪽 클릭 · 도구줄 · 단축키 창 · 사전
eq("headKeep - 행 전체 고름 안 = 그대로 · 밖 = 바꿈 · 칸 범위 = 바꿈 · 열 머리인데 행 전체 = 바꿈 · 시트 전체 = 바꿈", [
  P.headKeep(rowG, "r", 3, 100, 26), P.headKeep(rowG, "r", 7, 100, 26), P.headKeep(g2, "r", 1, 100, 26), P.headKeep(rowG, "c", 0, 100, 26), P.headKeep(colG, "c", 1, 100, 26), P.headKeep({ r1: 0, c1: 0, r2: 99, c2: 25 }, "r", 3, 100, 26)],
  [true, false, false, false, true, false]);
const gd = cut("onGridDown"), right = gd.slice(gd.indexOf("if (e.button === 2) {"), gd.indexOf("if (td && td.classList.contains(\"cm\")"));
eq("배선 - 오른쪽 누름(onGridDown) 머리 = headKeep 아니면 그 행(열) 하나를 고른다 · 메뉴(gridMenu) 머리 = headMenuItems", [
  /if \(!headKeep\(S\.sel, axis, i, G\.rows, G\.cols\)\)/.test(right), /S\.sel = \{ r1: i, r2: i, c1: 0, c2: G\.cols - 1 \}/.test(right), /S\.sel = \{ r1: 0, r2: G\.rows - 1, c1: i, c2: i \}/.test(right),
  /if \(thr \|\| thc\) \{ openMenu\(at, headMenuItems\(thr \? "r" : "c", S\.sel\)\); return; \}/.test(cut("gridMenu"))], [true, true, true, true]);
let tb = null;
run(`${cut("rowColMenu")}\nreturn rowColMenu;`, { S: { sel: { r1: 1, c1: 2, r2: 2, c2: 2 } }, rangeName: () => "C2:C3", colName, openMenu: (a, items) => { tb = items; }, window: {} })({});
const tbTop = labels(tb);
eq("도구줄 '행·열 ▾' - 처음 화면 ≤ 14 · 삽입/삭제 여덟이 맨 앞(셀 삽입… · 셀 삭제… 포함) · 묶음은 숨기기 · 끝에 더만", [tbTop.length <= 14, tbTop.slice(0, 8), tb.filter((x) => isBtn(x) && x.sub).map((x) => x.label)],
  [true, ["위에 행 2개 삽입", "아래에 행 2개 삽입", "왼쪽에 열 1개 삽입", "오른쪽에 열 1개 삽입", "행 2~3 삭제", "열 C 삭제", "셀 삽입…", "셀 삭제…"], ["숨기기 및 숨기기 취소", "끝에 더"]]);
eq("도구줄 '행·열 ▾' - 크기(행 높이… · 행 높이 자동 맞춤 · 열 너비… · 열 너비 자동 맞춤)도 처음 화면", ["행 높이…", "행 높이 자동 맞춤", "열 너비…", "열 너비 자동 맞춤"].every((l) => tbTop.includes(l)), true);
const help = line('["행 · 열", ');
eq("단축키 창 '행 · 열' 줄 - Ctrl++ 삽입 · Ctrl+- 삭제 · 창 안내", /<kbd>Ctrl<\/kbd>\+<kbd>\+<\/kbd> 삽입 · <kbd>Ctrl<\/kbd>\+<kbd>-<\/kbd> 삭제 - 행·열 전체를 골랐으면 바로, 아니면 셀 삽입\/삭제 창/.test(help), true);
const enk = fs.readFileSync(path.join(dir, "i18n", "en.keys.js"), "utf8");
eq("영어 사전(en.keys.js) - 새 조각 둘", ['"삽입 ·"', '"삭제 - 행·열 전체를 골랐으면 바로, 아니면 셀 삽입/삭제 창(↑↓ 로 고르고 Enter) ·"'].map((k) => enk.includes(k + ":")), [true, true]);
console.log(`${bad ? "실패" : "통과"} ${n - bad}/${n}`);
if (bad) process.exit(1);
