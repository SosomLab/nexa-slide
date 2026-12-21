// 시트 수식 인수 도움말(sheetfnargs.js - 화면 미연결).  node sheet_arg_help_check.js
// 1 argAt(지금 함수 · 몇 번째 인수) · 2 인수 자료(함수 237개 = sheetcalc FUNCS 1:1 · 선택은 필수 뒤 · 반복은 마지막) · 3 인수 자리 · 서명 · 4 값 제안 거르기
// 5 자동 완성 후보(함수 · 이름 · 표 · 열 · 탭 · 값) · 넣기 · 6 화면 배선(sheetx.js · sheet.html · server.py 원문)
const fs = require("fs"), path = require("path");
const dir = path.join(__dirname, "..");
let n = 0, bad = 0;
const eq = (name, got, want) => { n++; const ok = JSON.stringify(got) === JSON.stringify(want); if (!ok) bad++; console.log(`${ok ? "PASS" : "FAIL"} ${name}${ok ? "" : " :: " + JSON.stringify(got) + " != " + JSON.stringify(want)}`); };
const A = require(path.join(dir, "sheetfnargs.js"));
const C = require(path.join(dir, "sheetcalc.js"));

// ---------------------------------------------------------------- 1. argAt - '|' 자리가 커서
const at = (s) => { const c = s.indexOf("|"), t = s.slice(0, c) + s.slice(c + 1), r = A.argAt(t, c); return r && [r.fn, r.index, r.depth]; };
const span = (s) => { const c = s.indexOf("|"), t = s.slice(0, c) + s.slice(c + 1), r = A.argAt(t, c); return r && t.slice(r.start, r.end); };
const cases = [
  ["=SUM(|", ["SUM", 0, 1]], ["=SUM(A1|", ["SUM", 0, 1]], ["=SUM(A1,|", ["SUM", 1, 1]], ["=SUM(A1, B1, |", ["SUM", 2, 1]], ["=SUM(A1|)", ["SUM", 0, 1]],
  ["=SUM(A1)|", null], ["|=SUM(A1)", null], ["=|SUM(A1)", null], ["=SU|M(A1)", null], ["=SUM|(A1)", null],
  ["A1, B1|", null], ["=A1+B1|", null], ["=(A1,|B1)", null],
  ["=VLOOKUP(A1, B:C, 2, |", ["VLOOKUP", 3, 1]], ["=VLOOKUP(A1, B:C, |2, FALSE)", ["VLOOKUP", 2, 1]],
  ["=IF(A1>0, SUM(B1,|", ["SUM", 1, 2]], ["=IF(A1>0, SUM(B1, C1), |", ["IF", 2, 1]], ["=IF(SUM(A1, B1)|, 1", ["IF", 0, 1]],
  ["=IF(A1, VLOO|", ["IF", 1, 1]], ["=IF(A1, VLOOKUP|(", ["IF", 1, 1]],
  ['=IF(A1="a,b", |', ["IF", 1, 1]], ['=IF(A1="a,b|", 1)', ["IF", 0, 1]], ['=CONCAT("x""y,z", |', ["CONCAT", 1, 1]], ['=CONCAT("""", |', ["CONCAT", 1, 1]],
  ["=SUM({1,2,3}, |", ["SUM", 1, 1]], ["=SUM({1,2;3,|4})", ["SUM", 0, 1]], ["=INDEX({1,2|", ["INDEX", 0, 1]],
  ["=SUM('탭, 하나'!A1, |", ["SUM", 1, 1]], ["=SUM('it''s, x'!A1|", ["SUM", 0, 1]], ["=SUM(탭2!A1:B2, |", ["SUM", 1, 1]],
  ["=SUM(표1[[#Headers],[열]], |", ["SUM", 1, 1]], ["=SUM(표1[[#Headers],|[열]])", ["SUM", 0, 1]], ["=SUM(표1['[a,b']], |", ["SUM", 1, 1]], ["=SUM([@열], |", ["SUM", 1, 1]],
  ["=SUM((A1,B1), |", ["SUM", 1, 1]], ["=SUM((A1,|B1))", ["SUM", 0, 1]],
  ["=ROUND(SUM(A1, B1), |", ["ROUND", 1, 1]], ["=IFERROR(VLOOKUP(A1, B:C, |", ["VLOOKUP", 2, 2]], ["=IF(AND(A1, OR(B1, |", ["OR", 1, 3]],
  ["=_xlfn.XLOOKUP(A1, B:B, C:C, , |", ["XLOOKUP", 4, 1]], ["=sum(a1, |", ["SUM", 1, 1]], ["=CEILING.MATH(1, |", ["CEILING.MATH", 1, 1]], ["=LOG10(|", ["LOG10", 0, 1]],
  ["=LET(x, 1, 합(|", ["합", 0, 2]], ["=SUM(A1:B2|", ["SUM", 0, 1]], ["=SUM(A1, B1|  )", ["SUM", 1, 1]], ["=MAX(1,2,3)+MIN(|", ["MIN", 0, 1]],
  ["=SUM(1,\n|", ["SUM", 1, 1]], ['=TEXT(A1, "#,##0|"', ["TEXT", 1, 1]],
];
for (const [s, want] of cases) eq(`argAt ${JSON.stringify(s)}`, at(s), want);
eq("argAt 인수 글 자리 - 쉼표 · 닫는 괄호 사이", [span("=VLOOKUP(A1, B|:C, 2)"), span("=SUM(A1, (B1,C|1), 3)"), span("=SUM(A|1"), span('=IF(A1="x,y|", 2)')], [" B:C", " (B1,C1)", "A1", 'A1="x,y"']);
{
  const r = A.argAt("=MATCH(A1, B:B, )", 16);
  eq("argAt 인수 수 · 닫힘 · prefix", [r.count, r.closed, r.prefix, r.at], [3, true, "", 16]);
  const u = A.argAt("=MATCH(A1, B:B,  -", 18);
  eq("argAt 닫지 않음 · prefix 앞 공백 뺌", [u.count, u.closed, u.prefix, u.at], [3, false, "-", 17]);
  eq("argAt - = 로 시작하지 않으면 null · 빈 글", [A.argAt("SUM(A1,", 7), A.argAt("", 0), A.argAt(null, 0)], [null, null, null]);
  eq("argAt ctx - 글 안 · 시트 이름 안 · [ ] 안", [A.argAt('=IF("ab', 7).ctx.kind, A.argAt("=SUM('탭", 8).ctx.kind, A.argAt("=SUM(표1[열", 10).ctx.kind, A.argAt("=SUM(A1", 7).ctx], ["str", "sheet", "br", null]);
}

// ---------------------------------------------------------------- 2. 인수 자료
{
  const F = C.FUNCS, K = Object.keys(A.ARGS);
  eq("자료 함수 수 = 계산 엔진 함수 수(237)", [K.length, F.length], [237, 237]);
  eq("빠진 함수 0", F.filter((f) => !A.ARGS[f]), []);
  eq("남는 함수 0", K.filter((f) => !F.includes(f)), []);
  const LEAD_OPT = new Set(["REDUCE", "SCAN"]);  // Excel 도 첫 인수가 선택([initial_value])
  const optBad = [], repBad = [], endBad = [], form = [];
  for (const [f, I] of Object.entries(A.ARGS)) {
    const a = I.args, r0 = a.findIndex((x) => x.rep), e = a.findIndex((x) => x.end);
    if (I.name !== f) form.push(f + " name");
    for (const x of a) if (typeof x.n !== "string" || !x.n || typeof x.d !== "string" || !x.d || typeof x.opt !== "boolean" || typeof x.rep !== "boolean" || /[[\]…]/.test(x.n)) form.push(f + ":" + x.n);
    for (const x of a) if (x.vals && !(Array.isArray(x.vals) && x.vals.length && x.vals.every((v) => Array.isArray(v) && typeof v[0] === "string" && v[0] && typeof v[1] === "string" && v[1]))) form.push(f + " vals " + x.n);
    let seenOpt = false;
    a.forEach((x, i) => { if (x.end) return; if (x.opt) seenOpt = true; else if (seenOpt && !(LEAD_OPT.has(f) && i > 0 && a.slice(0, i).every((y, j) => j === 0 ? y.opt : !y.opt))) optBad.push(f + ":" + x.n); });
    if (r0 >= 0) { const tail = a.slice(r0); if (!tail.every((x) => x.rep || x.end)) repBad.push(f); if (tail.filter((x) => x.end).length > 1) repBad.push(f + " end×2"); }
    if (e >= 0 && (e !== a.length - 1 || r0 < 0 || a[e].opt)) endBad.push(f);
  }
  eq("인수 꼴 - 이름 · 설명 · opt/rep 불리언 · 이름에 [ ] … 없음 · 값 목록 [값, 설명]", form, []);
  eq("선택 인수는 필수 인수 뒤(REDUCE · SCAN 의 첫 [처음 값] 만 예외 - Excel 과 같다)", optBad, []);
  eq("반복 인수는 마지막 묶음(뒤에는 마지막 인수 end 하나만)", repBad, []);
  eq("end(반복 뒤 마지막 인수)는 맨 끝 · 반복이 있을 때만 · 필수", endBad, []);
  eq("인수 없는 함수 - RAND · TODAY · NOW · NA · PI", ["RAND", "TODAY", "NOW", "NA", "PI"].map((f) => A.ARGS[f].args.length), [0, 0, 0, 0, 0]);
  eq("VLOOKUP 서명(한국어 이름)", A.sigText("VLOOKUP", -1), "VLOOKUP(찾을 값, 표 범위, 열 번호, [일치 방식])");
  eq("SUM · SUMIFS · LET 서명(반복은 …)", [A.sigText("SUM"), A.sigText("SUMIFS"), A.sigText("LET")],
    ["SUM(수1, [수2], …)", "SUMIFS(합 범위, 조건 범위1, 조건1, [조건 범위2], [조건2], …)", "LET(이름1, 값1, [이름2], [값2], …, 계산)"]);
  eq("SUMIF 서명 - 화면 시나리오(sheetx_test '범위, 조건')", A.sigText("SUMIF").includes("범위, 조건"), true);
  const withVals = Object.values(A.ARGS).flatMap((I) => I.args.filter((x) => x.vals).map((x) => I.name + "." + x.n));
  eq("값 제안이 있는 인수 수 ≥ 50", withVals.length >= 50, true);
  console.log("  값 제안 인수 " + withVals.length + "개: " + withVals.join(" "));
}

// ---------------------------------------------------------------- 3. 인수 자리 · 서명 굵게
{
  const s = (f, i, cnt, cl) => A.slotOf(f, i, cnt, cl);
  eq("자리 - 고정 인수 · 너무 많음(흐리게 · 굵게 없음)", [s("VLOOKUP", 0), s("VLOOKUP", 3), s("VLOOKUP", 4), s("ROUND", 5)], [{ slot: 0, over: false }, { slot: 3, over: false }, { slot: -1, over: true }, { slot: -1, over: true }]);
  eq("자리 - 반복 하나(SUM) 넘어가도 마지막 반복 인수", [s("SUM", 0).slot, s("SUM", 1).slot, s("SUM", 7).slot, s("SUM", 300).over], [0, 1, 1, false]);
  eq("자리 - 반복 둘(SUMIFS) 돌아가며", [0, 1, 2, 3, 4, 5, 6].map((i) => s("SUMIFS", i).slot), [0, 1, 2, 3, 4, 3, 4]);
  eq("자리 - LET 닫힌 호출의 마지막 = 계산 · 열린 호출은 반복", [s("LET", 2, 3, true).slot, s("LET", 2, 3, false).slot, s("LET", 4, 5, true).slot, s("LET", 3, 5, true).slot], [4, 2, 4, 3]);
  eq("자리 - LAMBDA · MAP 마지막", [s("LAMBDA", 1, 2, true).slot, s("LAMBDA", 0, 2, true).slot, s("MAP", 1, 2, true).slot, s("MAP", 1, 3, true).slot], [1, 0, 2, 1]);
  eq("자리 - 인수 없는 함수 · 모르는 함수", [s("RAND", 0), s("RAND", 1), s("FOO", 0)], [{ slot: -1, over: false }, { slot: -1, over: true }, { slot: -1, over: false }]);
  const on = (f, slot) => A.sigParts(f, slot).filter((p) => p.on).map((p) => p.t);
  eq("서명 굵게 - 지금 인수 하나 · 선택은 [ ]", [on("VLOOKUP", 3), on("SUM", 1), on("VLOOKUP", -1)], [["[일치 방식]"], ["[수2]"], []]);
  eq("모르는 함수 - 서명 없음", [A.sigParts("FOO", 0), A.sigText("FOO", 0)], [null, ""]);
}

// ---------------------------------------------------------------- 4. 값 제안 거르기
{
  const v = (f, slot, p) => A.suggest(f, slot, p).map((o) => o.v);
  eq("VLOOKUP 일치 방식 - 모두 · T · f · 없음", [v("VLOOKUP", 3, ""), v("VLOOKUP", 3, "T"), v("VLOOKUP", 3, "f"), v("VLOOKUP", 3, "x")], [["TRUE", "FALSE"], ["TRUE"], ["FALSE"], []]);
  eq("MATCH 일치 방식 1 · 0 · -1 · '-' 로 거름", [v("MATCH", 2, ""), v("MATCH", 2, "-")], [["1", "0", "-1"], ["-1"]]);
  eq("XLOOKUP 일치 · 검색 방식", [v("XLOOKUP", 4, ""), v("XLOOKUP", 5, "")], [["0", "-1", "1", "2"], ["1", "-1", "2", "-2"]]);
  eq("DATEDIF 단위 - 따옴표 있든 없든", [v("DATEDIF", 2, ""), v("DATEDIF", 2, '"Y'), v("DATEDIF", 2, "m")], [['"Y"', '"M"', '"D"', '"MD"', '"YM"', '"YD"'], ['"Y"', '"YM"', '"YD"'], ['"M"', '"MD"']]);
  eq("SUBTOTAL 1 로 거름(다 친 1 은 뺌) · 모두 22개(1~11 · 101~111)", [v("SUBTOTAL", 0, "1"), v("SUBTOTAL", 0, "").length], [["10", "11", "101", "102", "103", "104", "105", "106", "107", "108", "109", "110", "111"], 22]);
  eq("값 목록 없는 인수 · 모르는 함수 · 없는 자리", [v("ROUND", 1, ""), v("FOO", 0, ""), v("VLOOKUP", 9, "")], [[], [], []]);
  eq("설명 함께", A.suggest("MATCH", 2, "-")[0], { v: "-1", d: "크거나 같은 값 중 가장 작은 값 - 내림차순" });
  eq("다 친 값은 뺀다 - TRUE · true · \"Y\" · 따옴표 없는 Y 는 남음 · 0 은 남는 것 없음", [v("VLOOKUP", 3, "TRUE"), v("VLOOKUP", 3, "true"), v("DATEDIF", 2, "\"Y\""), v("DATEDIF", 2, "Y"), v("MATCH", 2, "0"), v("SUBTOTAL", 0, "10")], [[], [], [], ["\"Y\"", "\"YM\"", "\"YD\""], [], ["101", "102", "103", "104", "105", "106", "107", "108", "109"]]);
  {
    const vs2 = (s) => { const c = s.indexOf("|"), t = s.slice(0, c) + s.slice(c + 1), r = A.complete(t, c, { fns: C.FUNCS }); return [r.mode, r.items.map((o) => o.v)]; };
    eq("값을 넣은 뒤 목록 없음(Enter = 칸 확정) - TRUE · \"Y\" · 0 · 함수 이름은 전과 같음", [vs2("=VLOOKUP(A1,B:C,2,TRUE|"), vs2("=VLOOKUP(A1,B:C,2,TRUE|)"), vs2('=DATEDIF(A1,B1,"Y"|'), vs2("=MATCH(A1,B:B,0|)"), vs2("=SUMSQ|")],
      [["", []], ["", []], ["", []], ["", []], ["fn", ["SUMSQ"]]]);
  }
}

// ---------------------------------------------------------------- 5. 자동 완성 후보 · 넣기
{
  const env = { fns: C.FUNCS, names: [["매출", "=Sheet1!$B$2:$B$9"], ["SUMMARY", "=1"], ["_xlnm.x", ""]], tables: [{ name: "표1", ref: "A1:C9", cols: ["이름", "금액", "a[b]"] }, { name: "Sales", ref: "E1:F5", cols: ["Qty"] }],
    curTable: { name: "표1", cols: ["이름", "금액", "a[b]"] }, tabs: ["Sheet1", "월별 합계", "Sheet2"], curTab: "Sheet1" };
  const cp = (s) => { const c = s.indexOf("|"), t = s.slice(0, c) + s.slice(c + 1); return A.complete(t, c, env); };
  const vs = (s) => { const r = cp(s); return [r.mode, r.items.map((o) => o.v)]; };
  eq("함수 자동 완성 - 전과 같은 차례(함수 먼저 · 정렬 · 8개)", vs("=sumi|"), ["fn", ["SUMIF", "SUMIFS"]]);
  eq("함수 뒤에 이름(함수 차례는 그대로)", vs("=SUM|"), ["fn", ["SUM", "SUMIF", "SUMIFS", "SUMPRODUCT", "SUMSQ", "SUMMARY"]]);
  eq("이름 · 표 · 탭 - 한국어 · 대소문자 무시 · 따옴표 탭", [vs("=매|"), vs("=s|")[1].filter((v) => !C.FUNCS.includes(v)), vs("=월|")], [["fn", ["매출"]], ["SUMMARY", "Sales", "Sheet2!"], ["fn", ["'월별 합계'!"]]]);
  eq("정확히 친 함수 + ( 이미 있으면 목록 없음(전과 같다)", vs("=SUMSQ|(A1)"), ["", []]);
  eq("칸 주소 · 따옴표 안 · 숫자 뒤는 목록 없음", [vs("=A1:B|")[0], vs('="su|')[0], vs("=1.5E|")[0]], ["", "", ""]);
  eq("값 제안 - 쉼표 바로 뒤 · 닫는 괄호 앞 · 친 글로 거름", [vs("=VLOOKUP(A1,B:C,2,|"), vs("=VLOOKUP(A1,B:C,2,|)"), vs("=VLOOKUP(A1,B:C,2, f|")], [["val", ["TRUE", "FALSE"]], ["val", ["TRUE", "FALSE"]], ["val", ["FALSE"]]]);
  eq("값 제안 - 인수 뒤에 글이 남았으면 없음 · 맞는 값이 없으면 함수 자동 완성", [vs("=VLOOKUP(A1,B:C,2,|FALSE)")[0], vs("=VLOOKUP(A1,B:C,2,TR|")[1], vs("=VLOOKUP(A1,B:C,2,TA|")[1].slice(0, 2)], ["", ["TRUE"], ["TAKE", "TAN"]]);
  eq("값 제안 - DATEDIF 따옴표 안 · CELL 첫 인수 · TEXT 형식", [vs('=DATEDIF(A1,B1,"Y|')[1], vs("=CELL(|")[1].length, vs("=TEXT(A1,|")[1][0]], [['"Y"', '"YM"', '"YD"'], 5, '"#,##0"']);
  eq("값 제안 넣는 자리 = 인수 시작(앞 공백 뒤)", cp("=MATCH(A1,B:B,  -|").from, 16);
  eq("구조적 참조 열 - 표 이름[ · [@ · 이 칸의 표 · # 특수", [vs("=SUM(표1[금|"), vs("=SUM([@이|")[1], vs("=SUM(Sales[|")[1], vs("=SUM(표1[#H|")[1], vs("=SUM(표1[[#Headers],[a|")[1]],
    [["col", ["금액]"]], ["이름]"], ["Qty]"], ["#Headers]"], ["a'[b']]"]]);
  eq("탭 이름 - ' 뒤", vs("='Sh|"), ["tab", ["'Sheet2'!"]]);
  const pick = (s, i) => { const c = s.indexOf("|"), t = s.slice(0, c) + s.slice(c + 1), r = A.complete(t, c, env), o = A.applyPick(t, c, r.from, r.items[i || 0]); return o.text.slice(0, o.caret) + "|" + o.text.slice(o.caret); };
  eq("넣기 - 함수 이름( · 뒤 ( 하나만 · 값 · 열 ] 하나만 · 탭 !", [pick("=sumi|"), pick("=SUMI|(A1)"), pick("=MATCH(A1,B:B,|)", 1), pick("=SUM(표1[금|])"), pick("='Sh|"), pick('=DATEDIF(A1,B1,"y|', 1)],
    ["=SUMIF(|", "=SUMIF(|A1)", "=MATCH(A1,B:B,0|)", "=SUM(표1[금액]|)", "='Sheet2'!|", '=DATEDIF(A1,B1,"YM"|']);
  eq("탭 꼴 - 그대로 · 공백 · 주소 꼴 · 따옴표", [A.tabRef("Sheet1"), A.tabRef("월별 합계"), A.tabRef("A1"), A.tabRef("it's")], ["Sheet1", "'월별 합계'", "'A1'", "'it''s'"]);
  eq("수식이 아니면 아무것도 없음", cp("sum|"), { arg: null, slot: -1, over: false, mode: "", from: 3, items: [] });
  eq("도움말만(후보 없음) - 함수 안 · 값 목록 없는 인수", (() => { const r = cp("=ROUND(A1, |"); return [r.arg.fn, r.slot, r.mode, r.items.length]; })(), ["ROUND", 1, "", 0]);
}

// ---------------------------------------------------------------- 6. 화면 배선(원문)
{
  const sx = fs.readFileSync(path.join(dir, "sheetx.js"), "utf8"), html = fs.readFileSync(path.join(dir, "sheet.html"), "utf8"), srv = fs.readFileSync(path.join(dir, "server.py"), "utf8");
  const a = html.indexOf('src="sheet.js"'), b = html.indexOf('src="sheetfnargs.js"'), c = html.indexOf('src="sheetx.js"');
  eq("불러오는 순서 - sheet.js → sheetfnargs.js → sheetx.js", a > 0 && a < b && b < c, true);
  eq("server.py ENGINE_UI 에 sheetfnargs.js", /ENGINE_UI = \([^)]*"sheetfnargs\.js"/.test(srv), true);
  eq("sheetx - 판정은 NexaFnArgs.complete · 넣기는 applyPick", /NexaFnArgs/.test(sx) && /F\.complete\(v, pos, acEnv\(\)\)/.test(sx) && /\.applyPick\(/.test(sx), true);
  eq("sheetx - 수식 입력줄(#fxIn)도 - 입력 · 키 · 초점", /const isFml = \(t\) => !!X\(\) && \(t === X\(\)\.ED\(\) \|\| t === \$\("#fxIn"\)\)/.test(sx) && /document\.activeElement === \$\("#fxIn"\)\) && acKey\(e\)/.test(sx), true);
  eq("sheetx - 한글 조합 중 갱신 안 함 · 조합 끝에 한 번", /isFml\(e\.target\) && !e\.isComposing/.test(sx) && /"compositionend"/.test(sx), true);
  eq("sheetx - 값 제안이면 Enter 도 넣기 · Esc 는 목록만", /e\.key === "Enter" && AC\.mode === "val"/.test(sx) && /AC\.shut = /.test(sx), true);
  eq("sheetx - 항목 data-ac = 넣을 글(시나리오 sheetx_test) · .sig 는 #acBox 안", /data-ac="\$\{x\.esc\(o\.v\)\}"/.test(sx) && /<div class="sig/.test(sx), true);
  const sj = fs.readFileSync(path.join(dir, "sheet.js"), "utf8"), es = sj.indexOf("function edSet("), ee = sj.indexOf("\n  }", es);
  eq("point 로 참조를 넣은 뒤(edSet - input 이벤트 없음)도 도움말 갱신 · sheetx 가 acSync 를 내놓음", es > 0 && /NexaSheetX\.acSync\(\)/.test(sj.slice(es, ee)) && /acSync: acUpdate/.test(sx), true);
  eq("상자 mousedown 은 초점을 옮기지 않음(입력줄 blur 확정이 일어나지 않게)", /if \(e\.target\.closest\("#acBox"\)\) \{ e\.preventDefault\(\); return; \}/.test(sx) && /if \(it\) \{ e\.preventDefault\(\); AC\.i = \+it\.dataset\.aci; acPick\(AC\.i\); return; \}/.test(sx), true);
  {
    const md = sx.slice(sx.indexOf("function acPointDown("), sx.indexOf('window.addEventListener("mouseup"'));
    eq("목록이 열린 채 칸 · 머리를 누르면 - 참조 자리면 capture 에서 기본 동작(초점 이동 → blur 확정)을 막고 목록만 닫음", /P\.canRef\(el\.value, el\.selectionStart, el\.selectionEnd\)/.test(md) && /#gridWrap td\[data-r\], #gridWrap th\[data-col\], #gridWrap th\[data-row\]/.test(md) && /if \(acPointDown\(e\)\) e\.preventDefault\(\);[^\n]*\n\s*acHide\(\);/.test(md), true);
    eq("끄는 동안 상자가 elementFromPoint 를 가로채지 않음(thru) · 놓으면 되돌림", /b\.classList\.add\("thru"\)/.test(md) && /window\.addEventListener\("mouseup", \(\) => \{ const b = \$\("#acBox"\); if \(b\) b\.classList\.remove\("thru"\); \}, true\)/.test(sx), true);
    eq("서명만이면 상자가 마우스를 통과(sigOnly) · CSS", /box\.classList\.toggle\("sigOnly", !AC\.list\.length\)/.test(sx) && /#acBox\.sigOnly, #acBox\.thru \{ pointer-events: none; \}/.test(html), true);
  }
  eq("값 · 이름을 골라 넣은 자리에서는 목록을 다시 열지 않음(함수는 열어도 됨)", /if \(o\.t !== "fn"\) AC\.shut = r\.text \+ "\\u0000" \+ r\.caret;/.test(sx), true);
  eq("server.py ENGINE_UI 에 sheetpoint.js · sheetfill.js", /ENGINE_UI = \([^)]*"sheetpoint\.js"[^)]*"sheetfill\.js"/.test(srv), true);
  eq("sheet.html - .sig 줄바꿈 · .ad · 흐림", /#acBox \.sig \{[^}]*white-space: normal/.test(html) && /#acBox \.ad \{/.test(html) && /#acBox \.sig\.over \{/.test(html), true);
}

console.log(`\n${n - bad}/${n} 통과`);
process.exit(bad ? 1 : 0);
