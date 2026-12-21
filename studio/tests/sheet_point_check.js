// 시트 수식 편집 중 칸 · 범위 고르기(엑셀 point 모드 - sheetpoint.js 순수 규칙 · 화면 미연결).  node sheet_point_check.js
// 참조를 받을 수 있는 자리 · 참조 글(칸 · 범위 · 열 · 행) · 넣기/바꾸기/넓히기/쉼표 · F4 순환 · 탭 이름 따옴표 · 화살표 걸음 · + - 수식 확정 + sheet.js 배선 정적 판정
const fs = require("fs"), path = require("path"), vm = require("vm");
const dir = path.join(__dirname, "..");
let n = 0, bad = 0;
const eq = (name, got, want) => { n++; const ok = JSON.stringify(got) === JSON.stringify(want); if (!ok) bad++; console.log(`${ok ? "PASS" : "FAIL"} ${name}${ok ? "" : " :: " + JSON.stringify(got) + " != " + JSON.stringify(want)}`); };
const src = fs.readFileSync(path.join(dir, "sheetpoint.js"), "utf8"), js = fs.readFileSync(path.join(dir, "sheet.js"), "utf8"), html = fs.readFileSync(path.join(dir, "sheet.html"), "utf8");
const ctx = { globalThis: null }; ctx.globalThis = ctx; vm.createContext(ctx); vm.runInContext(src, ctx);
const P = ctx.NexaSheetPoint;
const end = (t) => P.canRef(t, t.length, t.length);

// ---------------------------------------------------------------- 1. 참조를 받을 수 있는 자리
eq("= 바로 뒤", end("="), true);
eq("연산자 뒤 + - * / ^ & <", ["=1+", "=A1-", "=2*", "=B1/", "=2^", '="a"&', "=A1<"].map(end), [true, true, true, true, true, true, true]);
eq("비교 >= <> 뒤", ["=A1>=", "=A1<>"].map(end), [true, true]);
eq("( · , · : 뒤", ["=SUM(", "=SUM(A1,", "=A1:"].map(end), [true, true, true]);
eq("빈칸이 끼어도 앞 연산자를 본다", end("=SUM( "), true);
eq("받을 수 없는 자리 - 숫자 · 참조 · 닫힌 괄호 · 함수 이름 뒤", ["=1", "=A1", "=SUM(A1)", "=SU", "=A1%"].map(end), [false, false, false, false, false]);
eq("수식이 아니면 늘 못 받음(글 · 빈 글 · 숫자)", ["abc", "", "12+", "'=A1+"].map(end), [false, false, false, false]);
eq("+ · - 로 시작해도 수식(엑셀)", ["+", "-", "-A1*", "+5"].map(end), [true, true, true, false]);
eq("글 상수 안은 못 받음", ['="a+', '="a(" &'].map(end), [false, true]);
eq("가운데 커서 - 뒤가 ) · 연산자 · 끝이면 받음", [P.canRef("=SUM()", 5, 5), P.canRef("=1+*2", 3, 3), P.canRef("=(+)", 3, 3)], [true, true, true]);
eq("가운데 커서 - 뒤에 피연산자가 붙어 있으면 못 받음(B2A1 이 되지 않게)", [P.canRef("=SUM(A1)", 5, 5), P.canRef("=+5", 2, 2)], [false, false]);
eq("고른 글(s..e)을 바꿈 - =A1+|B2| 을 골랐으면 받음", P.canRef("=A1+B2", 4, 6), true);
eq("커서 0 · 범위 밖은 못 받음", [P.canRef("=", 0, 0), P.canRef("=", 5, 5)], [false, false]);

// ---------------------------------------------------------------- 2. 참조 글
eq("칸 · 범위 · 큰 열", [P.refName({ r1: 4, c1: 0, r2: 4, c2: 0 }), P.refName({ r1: 4, c1: 0, r2: 6, c2: 1 }), P.refName({ r1: 0, c1: 26, r2: 0, c2: 26 }), P.refName({ r1: 0, c1: 702, r2: 0, c2: 702 })], ["A5", "A5:B7", "AA1", "AAA1"]);
eq("열 전체 A:A · A:C", [P.refName({ r1: 0, c1: 0, r2: 99, c2: 0 }, "col"), P.refName({ r1: 0, c1: 0, r2: 99, c2: 2 }, "col")], ["A:A", "A:C"]);
eq("행 전체 5:5 · 5:7", [P.refName({ r1: 4, c1: 0, r2: 4, c2: 9 }, "row"), P.refName({ r1: 4, c1: 0, r2: 6, c2: 9 }, "row")], ["5:5", "5:7"]);
eq("두 점 → 범위(거꾸로 끌어도)", P.span({ r: 6, c: 1 }, { r: 4, c: 0 }), { r1: 4, c1: 0, r2: 6, c2: 1 });

// ---------------------------------------------------------------- 3. 넣기 · 바꾸기 · 넓히기 · 쉼표
{
  const a = P.place("=SUM(", 5, 5, "A5", null, "insert");
  eq("넣기 - 커서 자리에 · 커서는 참조 끝", a, { text: "=SUM(A5", s: 5, e: 7 });
  const pt = { s: a.s, e: a.e, text: a.text };
  eq("point 살아 있음 - 글 그대로 · 커서가 참조 끝", [P.pointLive(pt, "=SUM(A5", 7, 7), P.pointLive(pt, "=SUM(A5+", 8, 8), P.pointLive(pt, "=SUM(A5", 6, 6), P.pointLive(pt, "=SUM(A5", 5, 7), P.pointLive(null, "=", 1, 1)], [true, false, false, false, false]);
  eq("바꾸기 - 이어서 다른 칸을 누르면 방금 참조를 바꾼다", P.place("=SUM(A5", 7, 7, "C9", pt, "replace"), { text: "=SUM(C9", s: 5, e: 7 });
  eq("끌기 - 범위로 바꿈", P.place("=SUM(A5", 7, 7, "A5:B7", pt, "replace"), { text: "=SUM(A5:B7", s: 5, e: 10 });
  eq("쉼표 - Ctrl+누름 = , 를 넣고 새 참조", P.place("=SUM(A5", 7, 7, "D2", pt, "comma"), { text: "=SUM(A5,D2", s: 8, e: 10 });
  eq("고른 글을 참조로 바꿈", P.place("=A1+B2", 4, 6, "C3", null, "insert"), { text: "=A1+C3", s: 4, e: 6 });
  eq("가운데 넣기 - 뒤 글 유지", P.place("=SUM()", 5, 5, "A1", null, "insert"), { text: "=SUM(A1)", s: 5, e: 7 });
}
eq("누름 처리 - point 없음 = 넣기 · 있음 = 바꾸기 · Shift = 넓히기 · Ctrl(인수 자리) = 쉼표 · Ctrl(인수 밖) = 바꾸기",
  [P.clickHow(false, true, true, true), P.clickHow(true, false, false, false), P.clickHow(true, true, false, true), P.clickHow(true, false, true, true), P.clickHow(true, false, true, false)], ["insert", "replace", "extend", "comma", "replace"]);
eq("함수 인수 자리", [P.inArgs("=SUM(A1", 7), P.inArgs("=SUM(A1)+", 9), P.inArgs("=A1", 3), P.inArgs('="(("&A1', 8)], [true, false, false, false]);

// ---------------------------------------------------------------- 4. 다른 탭 이름
eq("탭 이름 - 그냥 · 공백 · 따옴표 · 칸 주소처럼 · 숫자로 시작 · 한글", [P.sheetPrefix("Sheet2"), P.sheetPrefix("탭 이름"), P.sheetPrefix("Bob's"), P.sheetPrefix("A1"), P.sheetPrefix("2024"), P.sheetPrefix("매출"), P.sheetPrefix("R1C1"), P.sheetPrefix("TRUE")],
  ["Sheet2!", "'탭 이름'!", "'Bob''s'!", "'A1'!", "'2024'!", "매출!", "'R1C1'!", "'TRUE'!"]);

// ---------------------------------------------------------------- 5. F4 절대/상대 순환
{
  const cyc = (t, p) => { const r = P.cycleAbs(t, p, p); return r && [r.text, r.e]; };
  eq("A1 → $A$1 → A$1 → $A1 → A1", [cyc("=A1", 3), cyc("=$A$1", 5), cyc("=A$1", 4), cyc("=$A1", 4)], [["=$A$1", 5], ["=A$1", 4], ["=$A1", 4], ["=A1", 3]]);
  eq("범위는 두 끝을 같이", [cyc("=SUM(A1:B2)", 10), cyc("=SUM($A$1:$B$2)", 14)], [["=SUM($A$1:$B$2)", 14], ["=SUM(A$1:B$2)", 12]]);
  eq("커서가 참조 가운데 · 앞 · 여러 참조 중 커서 쪽만", [cyc("=A1+B2", 2), cyc("=A1+B2", 1), cyc("=A1+B2", 5)], [["=$A$1+B2", 5], ["=$A$1+B2", 5], ["=A1+$B$2", 8]]);
  eq("열 · 행 전체는 두 단계", [cyc("=SUM(A:A)", 8), cyc("=SUM($A:$A)", 10), cyc("=SUM(5:7)", 8)], [["=SUM($A:$A)", 10], ["=SUM(A:A)", 8], ["=SUM($5:$7)", 10]]);
  eq("탭 이름 붙은 참조 - 이름은 그대로", [cyc("=Sheet2!A1", 10), cyc("='탭 이름'!B3", 10)], [["=Sheet2!$A$1", 12], ["='탭 이름'!$B$3", 12]]);
  eq("참조 없음 · 함수 이름 · 글 상수 안 · 수식 아님 = null", [cyc("=1+2", 3), cyc("=SUM(", 4), cyc('="A1"', 3), cyc("A1", 2)], [null, null, null, null]);
}

// ---------------------------------------------------------------- 6. 화살표 걸음
{
  const hid = (ax, i) => (ax === "r" && i === 3) || (ax === "c" && i === 2);
  eq("한 걸음 · 끝에서 멈춤", [P.step({ r: 0, c: 0 }, 1, 0, 100, 26), P.step({ r: 0, c: 0 }, -1, 0, 100, 26), P.step({ r: 99, c: 25 }, 1, 1, 100, 26)], [{ r: 1, c: 0 }, { r: 0, c: 0 }, { r: 99, c: 25 }]);
  eq("숨긴 행 · 열은 건너뛴다", [P.step({ r: 2, c: 0 }, 1, 0, 100, 26, hid), P.step({ r: 4, c: 0 }, -1, 0, 100, 26, hid), P.step({ r: 0, c: 1 }, 0, 1, 100, 26, hid)], [{ r: 4, c: 0 }, { r: 2, c: 0 }, { r: 0, c: 3 }]);
}

// ---------------------------------------------------------------- 7. + · - 로 시작한 입력 확정
eq("-A1 → =-A1 · +SUM(…) → =+SUM(…) · 숫자 · 글은 그대로", [P.asTyped("-A1", false), P.asTyped("+SUM(A1:A3)", false), P.asTyped("-5", true), P.asTyped("-abc", false), P.asTyped("=A1", false), P.asTyped("-", false), P.asTyped('-"A1"', false)], ["=-A1", "=+SUM(A1:A3)", "-5", "-abc", "=A1", "-", '-"A1"']);
eq("isFormula", ["=1", "+A1", "-1", "a", ""].map(P.isFormula), [true, true, true, false, false]);

// ---------------------------------------------------------------- 8. sheet.js · sheet.html 배선(정적)
eq("sheet.html - sheetpoint.js 가 sheet.js 보다 먼저", (() => { const a = html.indexOf('<script src="sheetpoint.js">'), b = html.indexOf('<script src="sheet.js">'); return a > 0 && a < b; })(), true);
eq("onGridDown - 칸 · 열 머리 · 행 머리 모두 point(예전 wantsRef 는 칸만 · 칸 안 편집기만 봤다)", [/if \(\(td \|\| thc \|\| thr\) && e\.button === 0 && canPointClick\(\)\)/.test(js), !/wantsRef/.test(js)], [true, true]);
eq("onGridDown - point 갈래는 편집 확정(endEdit) · 격자 초점(focusGrid) 앞에 있다", (() => { const a = js.indexOf("&& e.button === 0 && canPointClick()) {"), b = js.indexOf("if (S.edit) endEdit(true);\n    e.preventDefault(); focusGrid();"); return a > 0 && b > a; })(), true);
eq("point 갈래는 초점을 옮기지 않는다(preventDefault · focusGrid 없음)", (() => { const a = js.indexOf("&& e.button === 0 && canPointClick()) {"), b = js.indexOf("const im = e.button === 0", a), body = js.slice(a, b); return /e\.preventDefault\(\)/.test(body) && !/focusGrid|endEdit/.test(body); })(), true);
eq("편집 글은 초점 있는 입력칸(입력줄 · 칸 안) 기준 · 둘 다 같은 글로", [/const edIn = \(\) => document\.activeElement === \$\("#fxIn"\) \? \$\("#fxIn"\) : ED\(\);/.test(js), /e\.value = text; fx\.value = text; el\.setSelectionRange\(pos, pos\);/.test(js)], [true, true]);
eq("입력줄에서 치면 S.edit 시작 · 입력줄 blur 는 확정(칸 안으로 옮길 때만 이어서)", [/fx\.addEventListener\("input", \(\) => \{\n\s+if \(!S\.edit && S\.deck && !lockedIn/.test(js), /fx\.addEventListener\("blur", \(e\) => \{ if \(S\.edit && e\.relatedTarget !== ED\(\) && !\(e\.relatedTarget && e\.relatedTarget\.closest && e\.relatedTarget\.closest\("#fxSplit, #fxTog"\)\)\) endEdit\(true\);/.test(js)], [true, true]);
eq("화살표 point · F4 · F2 는 '입력' 상태 화살표 확정보다 먼저", (() => { const a = js.indexOf("pointKey(e)) return;"), f4 = js.indexOf('if (e.key === "F4" && !ctrl && !e.altKey) { e.preventDefault(); pointF4(ED()); return; }'), b = js.indexOf('if (S.edit.mode === "enter" && e.key.startsWith("Arrow")) {'); return a > 0 && f4 > a && b > f4; })(), true);
eq("입력줄 F4 · 확정 때 + - 수식에 = (칸 안 · 입력줄 둘 다)", [/pointF4\(fx\)/.test(js), /text = commit && e\.value !== orig \? typedText\(e\.value\) : e\.value/.test(js), /tv = v !== rawText\(sheet\(\), k\) \? typedText\(v\) : v/.test(js)], [true, true, true]);
eq("전체 선택 단추는 point 중 무시 · 편집 칸 안 누름은 확정하지 않음", [/th\.corner"\)\) \{ e\.preventDefault\(\); if \(e\.button === 0 && canPointClick\(\)\) return;/.test(js), /if \(S\.edit && e\.target === ED\(\)\) \{/.test(js)], [true, true]);
eq("S 에 새 최상위 필드 없음(point 는 S.edit 안)", /\bS\.point\b/.test(js), false);

{  // 편집 중 탭 누르기 · 데이터 유효성 '중지' 다시 고치기 · 입력줄 확정의 유효성
  const tabsDown = (js.match(/\$\("#tabs"\)\.addEventListener\("mousedown", [^\n]*/) || [""])[0], tabsClick = (js.match(/\$\("#tabs"\)\.addEventListener\("click", [^\n]*/) || [""])[0];
  eq("편집 중 탭 - mousedown 에서 초점 유지(preventDefault) · 확정 · 바로 전환(renderTabs 가 단추를 새로 만들어 click 이 사라지던 것)", /!S\.edit\) return; e\.preventDefault\(\); tabDownAt = performance\.now\(\); const i = \+b\.dataset\.ti; endEdit\(true\); switchTab\(i\); focusGrid\(\);/.test(tabsDown), true);
  eq("편집 중 탭 - 뒤따르는 click 은 두 번 전환하지 않음", /performance\.now\(\) - tabDownAt > 600\) switchTab/.test(tabsClick), true);
  const dv = js.slice(js.indexOf("  function dvAfter("), js.indexOf("\n  }", js.indexOf("  function dvAfter(")));
  eq("유효성 '중지' - 같은 문서 판정은 id(undo 가 S.deck 을 새 객체로) · 그 칸을 다시 편집(친 글 그대로)", /const id0 = S\.id, ti = S\.ti;/.test(dv) && /if \(S\.id !== id0 \|\| S\.ti !== ti \|\| S\.edit\) return; selectCell\(r, c\); startEdit\("edit", text\);/.test(dv) && !/S\.deck !== d0|S\.deck === d0/.test(dv), true);
  eq("입력줄 Enter/Tab 확정도 유효성(dvAfter)", /mutate\(\(\) => setInput\(sheet\(\), k, tv\)\); dvAfter\(r0, c0, tv\);/.test(js), true);
}
{  // 편집 중 편집기 글을 누르기(0.26.32 사용자 보고 - 두 번 눌러 연 뒤 다시 누르면 편집이 닫힘)
  const gd = js.slice(js.indexOf("  function onGridDown("), js.indexOf("\n  }", js.indexOf("  function onGridDown(")));
  const edLine = (gd.match(/\n    if \(S\.edit && e\.target === ED\(\)\)[^\n]*/) || [""])[0];
  eq("편집기를 누름 - onGridDown 맨 앞에서 '편집' 상태 · point 끝 · 기본 동작(캐럿 · 끌어 고르기 · 낱말) 살림(preventDefault · endEdit 없음)", [!!edLine, /S\.edit\.mode = "edit"; S\.edit\.point = null;/.test(edLine), /preventDefault\(|endEdit\(/.test(edLine.replace(/\/\/.*$/, "")), gd.indexOf(edLine) < gd.indexOf("endEdit(")], [true, true, false, true]);
  eq("편집기를 누름 - sheetx capture 안전망은 칸 · 머리만(편집기 textarea 는 막지 않음)", /e\.target\.closest\("#gridWrap td\[data-r\], #gridWrap th\[data-col\], #gridWrap th\[data-row\]"\)/.test(fs.readFileSync(path.join(dir, "sheetx.js"), "utf8")), true);
  const dbl = js.slice(js.indexOf('W.addEventListener("dblclick"'), js.indexOf('W.addEventListener("click"'));
  eq("편집기 안 두 번 누름 - 칸(td)만 startEdit · 편집기는 낱말 고르기 그대로 · 편집 중 채우기 핸들 두 번은 무시", [/const td = e\.target\.closest\("td\[data-r\]"\); if \(td\) \{ e\.preventDefault\(\); startEdit\("edit"\); \}/.test(dbl), /if \(!S\.edit && performance\.now\(\) - fillDblAt > 800\) fillDownAuto\(\)/.test(dbl)], [true, true]);
  eq("편집 중 채우기 핸들 - 눌러도 확정 안 함 · 편집을 열면 감춤(startEdit · 입력줄에서 시작)", [/closest\("#fillHandle"\)\) \{ if \(S\.edit\) \{ e\.preventDefault\(\); return; \} startFill\(e\); return; \}/.test(gd), /e\.classList\.add\("on"\); \{ const H = \$\("#fillHandle"\); if \(H\) H\.hidden = true; \}/.test(js), /ED\(\)\.classList\.add\("on"\); const H = \$\("#fillHandle"\); if \(H\) H\.hidden = true; \}/.test(js)], [true, true, true]);
  const gm = js.slice(js.indexOf("  function gridMenu("), js.indexOf("\n  }", js.indexOf("  function gridMenu(")));
  eq("편집기 위 오른쪽 클릭 - 칸 메뉴 대신 브라우저 글 메뉴(td · th 가 아니면 그냥 돌아감) · onGridDown 오른쪽은 편집기면 확정 안 함", [/if \(!e\.target\.closest\("td, th"\)\) return;/.test(gm), /if \(S\.edit && e\.target === ED\(\)\)/.test(gd.slice(0, gd.indexOf("e.button === 2")))], [true, true]);
  eq("칸 안 편집기 ↔ 입력줄 - blur 확정은 서로 옮길 때 타지 않음(relatedTarget)", [/ed\.addEventListener\("blur", \(e\) => \{ if \(S\.edit && e\.relatedTarget !== \$\("#fxIn"\)\) endEdit\(true\); \}\);/.test(js), /fx\.addEventListener\("blur", \(e\) => \{ if \(S\.edit && e\.relatedTarget !== ED\(\)/.test(js)], [true, true]);
  const lay = (id) => html.indexOf(`id="${id}"`);
  eq("편집기 층 - #edLay 가 그림 · 선택 · 참조 층보다 뒤(같은 z 면 위) · #editor z-index 2 · 켜졌을 때만 누름을 받음", [lay("edLay") > lay("draws") && lay("edLay") > lay("selLay") && lay("edLay") > lay("refMarks"), /#editor \{ position: absolute; z-index: 2;/.test(html), /#editor\.on \{ opacity: 1; pointer-events: auto; \}/.test(html)], [true, true, true]);
  eq("편집기 크기 - 칸(합친 칸)보다 작지 않음(min-width · height) - 편집 중인 칸의 어디를 눌러도 편집기", /minWidth: R\.w \+ 3 \+ "px", width: R\.w \+ 3 \+ "px", height: Math\.max\(R\.h \+ 3, 26\) \+ "px"/.test(js), true);
}
{  // 참조 바꾸기(Excel - 캐럿이 참조 뒤 · 안 · 참조를 골라 둔 채 칸을 누르면 그 참조를 누른 칸으로) - refAt + place replace
  // '|' = 캐럿 · '[' ']' = 고른 글
  const pos = (s) => { const t = s.replace(/[|[\]]/g, ""), c = s.indexOf("|"); if (c >= 0) return [t, c, c]; const a = s.indexOf("["), b = s.indexOf("]") - 1; return [t, a, b]; };
  const ra = (s) => { const [t, a, b] = pos(s), r = P.refAt(t, a, b); return r ? t.slice(r.s, r.e) : null; };
  const rep = (s, ref) => { const [t, a, b] = pos(s), r = P.refAt(t, a, b); if (!r) return null; const o = P.place(t, a, b, ref, { s: r.s, e: r.e }, "replace"); return o.text.slice(0, o.e) + "|" + o.text.slice(o.e); };
  const C = [
    ["=E4+E5|", "E5"], ["=E4|+E5", "E4"], ["=E4+E|5", "E5"], ["=E4+|E5", null], ["=|E4", null], ["=SUM(A1:B3|)", "A1:B3"], ["=SUM(A1:B|3)", "A1:B3"], ["=SUM(A|1:B3)", "A1:B3"],
    ["=$A$1|", "$A$1"], ["=A$1+$B2|", "$B2"], ["=Sheet2!A1|", "Sheet2!A1"], ["='탭 이름'!A1:B2|", "'탭 이름'!A1:B2"], ["='it''s'!C3|*2", "'it''s'!C3"], ["=SUM(A:A|)", "A:A"], ["=SUM(5:7|)", "5:7"],
    ['="E5|"', null], ['="E5"&E6|', "E6"], ["=SUM|(A1)", null], ["=SUM(A1)|", null], ["=5|", null], ["=1.5|+A1", null], ["=매출|", null], ["=LOG10|(A1)", null], ["E5|", null], ["=E5 |", null],
    ["=E4+[E5]", "E5"], ["=E4+[E]5", "E5"], ["=E4[+E5]", null], ["=[E4+E5]", null], ["=E4+ [E5 ]", "E5"], ["=[5]+1", "5"], ["=[매출]*2", "매출"], ["=[매]출*2", null], ["=[SUM](A1)", null], ['="[ab]"', null],
  ];
  for (const [s, want] of C) eq(`refAt ${s}`, ra(s), want);
  eq("바꾼 뒤 글과 캐럿 - 뒤 · 안 · 범위 · 탭 앞머리는 없앰 · 고른 글", [rep("=E4+E5|", "E6"), rep("=E4+E|5*2", "E6"), rep("=SUM(A1:B3|)", "C1"), rep("=Sheet2!A1|+1", "B2"), rep("=E4+[E5]", "E6:E8"), rep("=[5]+1", "A1")],
    ["=E4+E6|", "=E4+E6|*2", "=SUM(C1|)", "=B2|+1", "=E4+E6:E8|", "=A1|+1"]);
  {  // 바꾼 뒤는 point 규칙 그대로 - 끌어 범위 · Shift 넓히기 · Ctrl = 쉼표 + 새 참조
    const t = "=SUM(E4,E5)", r = P.refAt(t, 10, 10), p0 = { s: r.s, e: r.e, text: t }, o1 = P.place(t, 10, 10, "E6", p0, "replace"), p1 = { s: o1.s, e: o1.e, text: o1.text };
    const drag = P.place(o1.text, o1.e, o1.e, P.refName(P.span({ r: 5, c: 4 }, { r: 7, c: 4 }), "cell"), p1, "replace");
    const comma = P.place(t, 10, 10, "F1", p0, "comma");
    eq("바꾼 뒤 - point 살아 있음 · 끌기 = 범위 · Ctrl(함수 안) = 쉼표 + 새 참조", [P.pointLive(p1, o1.text, o1.e, o1.e), drag.text, comma.text, P.clickHow(true, true, false, true)], [true, "=SUM(E4,E6:E8)", "=SUM(E4,E5,F1)", "extend"]);
  }
  const gd = js.slice(js.indexOf("  function onGridDown("), js.indexOf("\n  }", js.indexOf("  function onGridDown(")));
  eq("배선 - 마우스는 canPointClick(canPoint || refHit) · 화살표(pointKey)는 canPoint 만", [/function canPointClick\(\) \{ return canPoint\(\) \|\| !!refHit\(\); \}/.test(js), /\(td \|\| thc \|\| thr\) && e\.button === 0 && canPointClick\(\)/.test(gd), /if \(!dr && !dc \|\| e\.altKey \|\| !canPoint\(\)\) return false;/.test(js)], [true, true, true]);
  eq("배선 - refHit 는 point 가 살아 있지 않을 때 refAt · 누른 자리를 point 로 잡고 replace(Ctrl+함수 안 = comma)", [/function refHit\(\) \{ if \(!S\.edit \|\| !PT\(\) \|\| !PT\(\)\.refAt \|\| ptLive\(\)\) return null;/.test(js), /if \(hit\) S\.edit\.point = \{ s: hit\.s, e: hit\.e, text: el\.value, a, b: a, kind \};/.test(gd), /const how0 = hit \? \(\(e\.ctrlKey \|\| e\.metaKey\) && args \? "comma" : "replace"\)/.test(gd)], [true, true, true]);
  eq("배선 - 편집기(자기 칸) 분기가 point 보다 먼저 · 모서리 · 댓글 표지도 canPointClick", [gd.indexOf("S.edit && e.target === ED()") >= 0 && gd.indexOf("S.edit && e.target === ED()") < gd.indexOf("canPointClick()"), /th\.corner"\)\) \{ e\.preventDefault\(\); if \(e\.button === 0 && canPointClick\(\)\) return;/.test(gd), /!canPointClick\(\) && cmMarkHit/.test(gd)], [true, true, true]);
  eq("배선 - sheetx capture 안전망도 refAt", /P\.refAt\(el\.value, el\.selectionStart, el\.selectionEnd\)/.test(fs.readFileSync(path.join(dir, "sheetx.js"), "utf8")), true);
}
{  // F4 절대/상대 순환(Excel) - '|' = 캐럿 · '[' ']' = 고른 글 → 바뀐 글(캐럿 | 또는 다시 고른 [ ])
  const run = (s) => {
    const t = s.replace(/[|[\]]/g, ""), c = s.indexOf("|"), a = c >= 0 ? c : s.indexOf("["), b = c >= 0 ? c : s.indexOf("]") - 1, r = P.cycleAbs(t, a, b);
    if (!r) return null;
    return r.sel ? r.text.slice(0, r.s) + "[" + r.text.slice(r.s, r.e) + "]" + r.text.slice(r.e) : r.text.slice(0, r.e) + "|" + r.text.slice(r.e);
  };
  const F = [
    ["=A1|", "=$A$1|"], ["=$A$1|", "=A$1|"], ["=A$1|", "=$A1|"], ["=$A1|", "=A1|"],
    ["=|A1+1", "=$A$1|+1"], ["=A|1+1", "=$A$1|+1"], ["=B2+|A1", "=B2+$A$1|"], ["=A1 |+ B2", null], ["=A1+ |B2", "=A1+ $B$2|"], ["=SUM(A1) |", null], ["=1+2|", null],
    ["=A1:B3|", "=$A$1:$B$3|"], ["=A|1:B3", "=$A$1:$B$3|"], ["=$A$1:$B$3|", "=A$1:B$3|"], ["=A$1:B$3|", "=$A1:$B3|"], ["=$A1:$B3|", "=A1:B3|"],
    ["=$A$1:B3|", "=A$1:B$3|"], ["=A1:$B$3|", "=$A$1:$B$3|"],
    ["=SUM(A:A|)", "=SUM($A:$A|)"], ["=SUM($A:$C|)", "=SUM(A:C|)"], ["=SUM(5:5|)", "=SUM($5:$5|)"], ["=SUM($5:$7|)", "=SUM(5:7|)"],
    ["=Sheet2!A1|", "=Sheet2!$A$1|"], ["='탭 이름'!A1:B2|", "='탭 이름'!$A$1:$B$2|"], ["=Sheet2!|A1", "=Sheet2!$A$1|"],
    ['="A1|"', null], ['="A1"&B2|', '="A1"&$B$2|'], ["=LOG10|(A1)", null], ["=LOG10(A1|)", "=LOG10($A$1|)"], ["=매출|*2", null], ["=표1[금액]|", null], ["A1|", null],
    ["=[A1+B2]", "=[$A$1+$B$2]"], ["=[A1+$B$2]*C3", "=[$A$1+$B$2]*C3"], ["=SUM([A1,B2:C3,D4])", "=SUM([$A$1,$B$2:$C$3,$D$4])"], ["=A[1+B]2", "=[$A$1+$B$2]"], ["=[1+2]+A1", null],
  ];
  for (const [s, want] of F) eq(`F4 ${s}`, run(s), want);
  eq("F4 - 네 번이면 처음으로(한 칸 · 범위)", (() => { let t = "=A1:B2", o = []; for (let i = 0; i < 4; i++) { const r = P.cycleAbs(t, t.length, t.length); t = r.text; o.push(t); } return o; })(), ["=$A$1:$B$2", "=A$1:B$2", "=$A1:$B2", "=A1:B2"]);
  const f4 = js.slice(js.indexOf("  function pointF4("), js.indexOf("\n  }", js.indexOf("  function pointF4(")));
  eq("F4 배선 - 칸 안 편집기 · 입력줄 둘 다 · 선택이면 바뀐 구간을 다시 고름 · point 는 캐럿일 때만 이어 감", [/e\.key === "F4" && !ctrl && !e\.altKey\) \{ e\.preventDefault\(\); pointF4\(ED\(\)\);/.test(js), /e\.key === "F4" && !e\.ctrlKey && !e\.metaKey && !e\.altKey && S\.edit\) \{ e\.preventDefault\(\); pointF4\(fx\);/.test(js), /if \(r\.sel\) \{ edIn\(\)\.setSelectionRange\(r\.s, r\.e\);/.test(f4), /if \(live && !r\.sel\) S\.edit\.point =/.test(f4)], [true, true, true, true]);
  eq("단축키 창 - '수식 편집' 줄에 F4 절대/상대", /\["수식 편집", "<kbd>F4<\/kbd> 참조 절대\/상대 바꾸기\(A1 → \$A\$1 → A\$1 → \$A1 → A1/.test(js), true);
}
console.log(`\n${n - bad}/${n} 통과`);
process.exit(bad ? 1 : 0);
