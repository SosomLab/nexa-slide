// 시트 범위 찾기(Excel Range Finder - 수식 편집 중 참조 색 상자를 끌어 옮기기 · 모서리로 크기) - sheetpoint.js 순수 규칙 + 화면 배선 원문.  node sheet_range_finder_check.js
const fs = require("fs"), path = require("path"), vm = require("vm");
const dir = path.join(__dirname, "..");
let n = 0, bad = 0;
const eq = (name, got, want) => { n++; const ok = JSON.stringify(got) === JSON.stringify(want); if (!ok) bad++; console.log(`${ok ? "PASS" : "FAIL"} ${name}${ok ? "" : " :: " + JSON.stringify(got) + " != " + JSON.stringify(want)}`); };
const src = fs.readFileSync(path.join(dir, "sheetpoint.js"), "utf8"), js = fs.readFileSync(path.join(dir, "sheet.js"), "utf8"), html = fs.readFileSync(path.join(dir, "sheet.html"), "utf8");
const ctx = { globalThis: null }; ctx.globalThis = ctx; vm.createContext(ctx); vm.runInContext(src, ctx);
const P = ctx.NexaSheetPoint;
const R = 1048576, C = 16384;

// ---------------------------------------------------------------- 1. 읽기 · 쓰기
eq("읽기 - 칸 · $ · 범위 · 열 · 행 · 탭 앞머리", [P.rfParse("B5").kind, P.rfParse("$J$6:$J$19").a.ac, P.rfParse("A:C").kind, P.rfParse("5:7").kind, P.rfParse("'탭 이름'!A1:B2").pre, P.rfParse("Sheet2!A1").pre], ["cell", true, "col", "row", "'탭 이름'!", "Sheet2!"]);
eq("읽기 - 못 읽는 것(이름 · 구조적 참조 · 세 조각)", [P.rfParse("매출"), P.rfParse("표1[금액]"), P.rfParse("A1:B2:C3")], [null, null, null]);
eq("쓰기 - 뒤집힌 범위는 왼쪽 위 · 오른쪽 아래로 · 같은 칸이면 한 칸", [P.rfFormat(P.rfParse("C7:A1")), P.rfFormat(P.rfParse("B5:B5")), P.rfFormat(P.rfParse("$A$1:B2"))], ["A1:C7", "B5", "$A$1:B2"]);

// ---------------------------------------------------------------- 2. 옮기기
const mv = (t, dr, dc) => P.rfMove(t, dr, dc, R, C);
eq("옮기기 - 범위 오른쪽 한 칸(사진 J6:J19 → K6:K19)", mv("J6:J19", 0, 1), "K6:K19");
eq("옮기기 - 한 칸 · 아래 · 왼쪽 위", [mv("B5", 1, 0), mv("B5", 2, 3), mv("C3", -1, -1)], ["B6", "E7", "B2"]);
eq("옮기기 - $ 그대로(절대 · 섞임)", [mv("$J$6:$J$19", 0, 1), mv("A$1", 2, 2), mv("$A1:B$2", 1, 1)], ["$K$6:$K$19", "C$3", "$B2:C$3"]);
eq("옮기기 - 열 전체는 가로만 · 행 전체는 세로만", [mv("A:A", 5, 2), mv("$B:$C", -3, 1), mv("5:5", 2, 7), mv("$5:$7", -1, 0)], ["C:C", "$C:$D", "7:7", "$4:$6"]);
eq("옮기기 - 탭 앞머리 그대로", [mv("Sheet2!A1", 1, 1), mv("'탭 이름'!A1:B2", 0, 2)], ["Sheet2!B2", "'탭 이름'!C1:D2"]);
eq("옮기기 - 시트 끝(위 · 왼쪽)에서 멈춤 · 크기 그대로", [mv("A1:B2", -5, -5), mv("B2:C3", -9, 0)], ["A1:B2", "B1:C2"]);
eq("옮기기 - 시트 끝(아래 · 오른쪽 - 작은 격자)에서 멈춤", [P.rfMove("C9:C10", 5, 0, 10, 26), P.rfMove("Y1", 0, 9, 100, 26)], ["C9:C10", "Z1"]);
eq("옮기기 - 0 이동은 그대로 · 못 읽는 글은 null", [mv("B5", 0, 0), mv("매출", 1, 1)], ["B5", null]);

// ---------------------------------------------------------------- 3. 크기(네 모서리)
const sz = (t, k, r, c) => P.rfSize(t, k, r, c, R, C);
eq("크기 - 오른쪽 아래를 5행 아래로(J6:J19 → J6:J24)", sz("J6:J19", "se", 23, 9), "J6:J24");
eq("크기 - 한 칸 → 범위(B5 → B5:C7)", sz("B5", "se", 6, 2), "B5:C7");
eq("크기 - 왼쪽 위 모서리 · 반대쪽 고정", [sz("C3:E6", "nw", 0, 0), sz("C3:E6", "nw", 4, 3)], ["A1:E6", "D5:E6"]);
eq("크기 - 오른쪽 위 · 왼쪽 아래 모서리", [sz("C3:E6", "ne", 1, 6), sz("C3:E6", "sw", 8, 0)], ["C2:G6", "A3:E9"]);
eq("크기 - 반대쪽을 넘어 뒤집혀도 정규화", [sz("C3:E6", "se", 0, 0), sz("C3:E6", "nw", 9, 9)], ["A1:C3", "E6:J10"]);
eq("크기 - 한 칸으로 줄면 한 칸", [sz("J6:J19", "se", 5, 9), sz("B5:C7", "nw", 6, 2)], ["J6", "C7"]);
eq("크기 - $ 는 그 자리 끝의 것 · 한 칸에서 늘린 끝은 그 칸의 꼴", [sz("$A$1:B2", "se", 4, 4), sz("$B$5", "se", 6, 2)], ["$A$1:E5", "$B$5:$C$7"]);
eq("크기 - 열 전체는 가로만 · 행 전체는 세로만", [sz("A:A", "se", 30, 3), sz("C:E", "nw", 9, 1), sz("5:5", "se", 9, 9), sz("5:8", "nw", 2, 0)], ["A:D", "B:E", "5:10", "3:8"]);
eq("크기 - 탭 앞머리 그대로 · 시트 밖은 끝으로", [sz("Sheet2!A1", "se", 1, 1), P.rfSize("A1", "se", 50, 50, 10, 5)], ["Sheet2!A1:B2", "A1:E10"]);

// ---------------------------------------------------------------- 4. 수식 글의 그 구간만
{
  const t = "=SUM(A1,A1)+A1", second = 8, r = P.rfApply(t, second, second + 2, "B2");
  eq("같은 참조가 여러 번이면 잡은 그 구간만 · 캐럿은 바뀐 참조 뒤", [r.text, r.caret], ["=SUM(A1,B2)+A1", 10]);
  const m = "=MATCH(B5,J6:J19,0)", s = m.indexOf("J6"), o = P.rfApply(m, s, s + 6, mv("J6:J19", 0, 1));
  eq("사진 수식 - =MATCH(B5,J6:J19,0) → K6:K19 · 캐럿", [o.text, o.caret], ["=MATCH(B5,K6:K19,0)", s + 6]);
  const o2 = P.rfApply(m, 7, 9, sz("B5", "se", 6, 2));
  eq("사진 수식 - B5 모서리 → B5:C7 · 길이가 달라져도 뒤 글 그대로", [o2.text, o2.caret], ["=MATCH(B5:C7,J6:J19,0)", 12]);
  const o3 = P.rfApply(m, 7, 9, mv("B5", 0, -1));
  eq("사진 수식 - B5 상자 왼쪽으로 → A5", o3.text, "=MATCH(A5,J6:J19,0)");
}

// ---------------------------------------------------------------- 5. 화면 배선(원문)
{
  const rr = js.slice(js.indexOf("  function renderRefBoxes("), js.indexOf("\n  }", js.indexOf("  function renderRefBoxes(")));
  eq("상자 - 변 네 개(data-rfe) · 모서리 네 개(data-rfc) · fmlRefs 차례(data-ri) · 편집 중에만 rfOn", [/data-rfe="t"[\s\S]*data-rfe="r"[\s\S]*data-rfe="b"[\s\S]*data-rfe="l"/.test(rr), ["nw", "ne", "sw", "se"].every((k) => rr.includes(`data-rfc="${k}"`)), /data-ri="\$\{i\}"/.test(rr), /box\.classList\.toggle\("rfOn", !!S\.edit\)/.test(rr)], [true, true, true, true]);
  eq("CSS - 상자 본체는 지나감(.pqh 상속) · 편집 중에만 변 · 모서리가 받음 · 커서 move / 대각", [/#refMarks\.rfOn \.rf b \{ pointer-events: auto; cursor: move; \}/.test(html), /#refMarks\.rfOn \.rf i \{ pointer-events: auto;/.test(html), /i\[data-rfc="nw"\], #refMarks\.rfOn \.rf i\[data-rfc="se"\] \{ cursor: nwse-resize; \}/.test(html), /i\[data-rfc="ne"\], #refMarks\.rfOn \.rf i\[data-rfc="sw"\] \{ cursor: nesw-resize; \}/.test(html), !/#refMarks \.rf \{[^}]*pointer-events/.test(html)], [true, true, true, true, true]);
  eq("CSS - 끄는 동안 상자 · 편집기 · #acBox 가 elementFromPoint 를 가로채지 않음 · 커서 고정", [/body\.rfDrag #refMarks \*, body\.rfDrag #editor, body\.rfDrag #acBox \{ pointer-events: none !important; \}/.test(html), /body\.rfDrag \* \{ cursor: inherit !important; \}/.test(html)], [true, true]);
  const gd = js.slice(js.indexOf("  function onGridDown("), js.indexOf("\n  }", js.indexOf("  function onGridDown(")));
  const iEd = gd.indexOf("S.edit && e.target === ED()"), iRf = gd.indexOf("startRangeFinder(e, rh)"), iPt = gd.indexOf("canPointClick()");
  eq("onGridDown - 편집기 → 범위 찾기 → point 차례 · 편집 중 · 왼쪽 단추만", [iEd >= 0 && iEd < iRf && iRf < iPt, /const rh = e\.button === 0 && S\.edit && e\.target\.closest\("#refMarks \[data-rfe\], #refMarks \[data-rfc\]"\)/.test(gd)], [true, true]);
  const sf = js.slice(js.indexOf("  function startRangeFinder("), js.indexOf("\n  }", js.indexOf("  function startRangeFinder(")));
  eq("끌기 - preventDefault(초점 유지) · 크기 = rfSize · 옮기기 = rfMove(누른 칸부터의 이동량) · 그 구간만 rfApply · edSet(두 입력칸 · 도움말 갱신)", [/e\.preventDefault\(\); e\.stopPropagation\(\);/.test(sf), /PT\(\)\.rfSize\(tok, corner, at\.r, at\.c, G\.rows, G\.cols\)/.test(sf), /PT\(\)\.rfMove\(tok, at\.r - from\.r, at\.c - from\.c, G\.rows, G\.cols\)/.test(sf), /PT\(\)\.rfApply\(text0, ref\.s, ref\.e, nt\); edSet\(r\.text, r\.caret\)/.test(sf), !/endEdit|focusGrid/.test(sf)], [true, true, true, true, true]);
  eq("끌기 - Esc 는 끌기만 취소(원래 글 · 선택) · 편집기 Esc(편집 취소)로 가지 않음 · 놓으면 rfDrag 해제", [/ev\.key !== "Escape"\) return; ev\.preventDefault\(\); ev\.stopImmediatePropagation\(\); end\(\); if \(S\.edit\) \{ edSet\(text0, c0\[1\]\); edIn\(\)\.setSelectionRange\(c0\[0\], c0\[1\]\); \}/.test(sf), /addEventListener\("keydown", onKey, true\)/.test(sf), /document\.body\.classList\.remove\("rfDrag"\)/.test(sf)], [true, true, true]);
  eq("끌기 - 편집 중이 아니면 하지 않음 · 못 읽는 참조(구조적 · 이름)는 상자도 없음(fmlRefs = 칸 참조만)", [/if \(!S\.edit \|\| !PT\(\) \|\| !box \|\| !el\) return false;/.test(sf), /if \(!PT\(\)\.rfParse\(tok\)\) return true;/.test(sf)], [true, true]);
  eq("끌기 - 칸 위만(td) · point 는 끝(S.edit.point = null)", [/t\.closest\("td\[data-r\]"\); return d \? \{ r: \+d\.dataset\.r, c: \+d\.dataset\.c \} : null;/.test(sf), /S\.edit\.point = null;/.test(sf)], [true, true]);
  eq("sheetpoint 내보냄 - rfParse · rfFormat · rfMove · rfSize · rfApply", ["rfParse", "rfFormat", "rfMove", "rfSize", "rfApply"].every((k) => typeof P[k] === "function"), true);
}
console.log(`\n${n - bad}/${n} 통과`);
process.exit(bad ? 1 : 0);
