// 시트 자동 채우기 옵션 · 빠른 채우기 시험 - 화면 · 서버 없이. sheetfill.js(NexaFill - 순수)와 sheet.js 원문의 fillSeries · fillKind 를 떼어 node 로 확인 + 배선 정적 확인.
// 방식별 결과(셀 복사 · 연속 · 서식만 · 서식 없이 · 일/평일/월/연 단위 - 값과 서식 키) · 기본값(메뉴 표시) 판정 · 항목이 뜨는 조건 · 빠른 채우기 추정 사례
// node studio/tests/sheet_fill_opts_check.js
const fs = require("fs"), path = require("path"), dir = path.join(__dirname, "..");
let n = 0, bad = 0;
const J = JSON.stringify;
const eq = (name, got, want) => { n++; const ok = J(got) === J(want); if (!ok) bad++; console.log(`${ok ? "PASS" : "FAIL"} ${name}${ok ? "" : " :: " + J(got) + " ≠ " + J(want)}`); };
const NF = require(path.join(dir, "sheetfill.js"));
const sj = fs.readFileSync(path.join(dir, "sheet.js"), "utf8"), html = fs.readFileSync(path.join(dir, "sheet.html"), "utf8"), en = fs.readFileSync(path.join(dir, "i18n", "en.js"), "utf8");
function fnOf(src, name) {  // "  function name(" 부터 짝이 맞는 닫는 중괄호까지
  const i = src.indexOf("  function " + name + "("); if (i < 0) throw new Error("없음 " + name);
  let d = 0, j = src.indexOf(") {", i) + 2;
  for (; j < src.length; j++) { if (src[j] === "{") d++; else if (src[j] === "}") { d--; if (!d) break; } }
  return src.slice(i, j + 1);
}
const lineOf = (src, head) => { const i = src.indexOf(head); if (i < 0) throw new Error("없음 " + head); return src.slice(i, src.indexOf("\n", i)); };
const lists = sj.slice(sj.indexOf("  const FILL_LISTS = ["), sj.indexOf("];", sj.indexOf("  const FILL_LISTS = [")) + 2);
const shiftFormula = (f, dr, dc) => `${f}@${dr},${dc}`;  // 상대 이동 대신 이동량을 적는 대역
const F = new Function("shiftFormula", `${lineOf(sj, "  const fix = ")}\n${lists}\n${lineOf(sj, "  const mod = ")}\n${lineOf(sj, "  const isDateFmt = ")}\n${fnOf(sj, "fillKind")}\n${fnOf(sj, "trend")}\n${fnOf(sj, "fillSeries")}\nreturn { fillKind, fillSeries };`)(shiftFormula);

/** 세로 채우기 한 줄 - sheet.js fillPlan 과 같은 묶음 */
const plan = (src, m, mode, ctrl = false, before = []) => {
  const ks = Array.from({ length: m }, (_, i) => src.length + i);
  return NF.plan(src, ks, mode, { series: (s, kk, c) => F.fillSeries(s, kk, c, true), shift: (f, k, j) => shiftFormula(f, k - j, 0), kind: F.fillKind, ctrl, before });
};
const vals = (a) => a.map((o) => o.v !== undefined ? o.v : o.f !== undefined ? "=" + o.f : null);
const K = (src) => src.map(F.fillKind);

// ---- auto = 끌어 놓은 그대로(fillSeries) - 바뀌지 않았다
const n1 = [{ v: 5, b: true }], n2 = [{ v: 1 }, { v: 3 }];
eq("auto - 숫자 한 칸은 복사(기존 그대로)", vals(plan(n1, 3, "auto")), [5, 5, 5]);
eq("auto - 숫자 한 칸 + Ctrl = 1씩 증가(기존 그대로)", vals(plan(n1, 3, "auto", true)), [6, 7, 8]);
eq("auto - 숫자 둘 = 추세(기존 그대로)", vals(plan(n2, 3, "auto")), [5, 7, 9]);

// ---- 셀 복사 · 연속
eq("셀 복사 - 숫자 둘을 돌아가며", vals(plan(n2, 4, "copy")), [1, 3, 1, 3]);
eq("셀 복사 - 서식 키도(굵게)", plan(n1, 2, "copy").map((o) => o.b), [true, true]);
eq("셀 복사 - 숫자가 붙은 글도 그대로(1호 → 1호)", vals(plan([{ v: "1호" }], 2, "copy")), ["1호", "1호"]);
eq("셀 복사 - 수식은 상대 이동", vals(plan([{ f: "A1" }], 2, "copy")), ["=A1@1,0", "=A1@2,0"]);
eq("연속 - 숫자 한 칸도 1씩", vals(plan(n1, 3, "series")), [6, 7, 8]);
eq("연속 - 숫자 둘 = 추세", vals(plan(n2, 2, "series")), [5, 7]);
eq("연속 - 숫자가 붙은 글(1호 → 2호)", vals(plan([{ v: "1호" }], 2, "series")), ["2호", "3호"]);
eq("연속 - 요일 목록", vals(plan([{ v: "월" }], 3, "series")), ["화", "수", "목"]);
eq("연속 - 글만은 셀 복사와 같다", vals(plan([{ v: "A" }, { v: "B" }], 3, "series")), ["A", "B", "A"]);

// ---- 서식만 · 서식 없이
const fsrc = [{ v: 1, b: true, fill: "#FF0000" }, { v: 2, b: true, fill: "#FF0000" }], fbefore = [{ v: "x", i: true }, {}, { v: 9 }];
const pf = plan(fsrc, 3, "fmt", false, fbefore);
eq("서식만 - 값은 채우기 전 그대로", vals(pf), ["x", null, 9]);
eq("서식만 - 서식은 원본(굵게 · 채우기) · 대상의 원래 서식(기울임)은 덮인다", pf.map((o) => [o.b, o.fill, o.i]), [[true, "#FF0000", undefined], [true, "#FF0000", undefined], [true, "#FF0000", undefined]]);
const pn = plan(fsrc, 3, "nofmt", false, fbefore);
eq("서식 없이 - 값은 끌어 놓은 그대로(연속 3 4 5)", vals(pn), [3, 4, 5]);
eq("서식 없이 - 서식은 대상 칸의 원래 것(굵게 · 채우기 없음 · 기울임 유지)", pn.map((o) => [o.b, o.fill, o.i]), [[undefined, undefined, true], [undefined, undefined, undefined], [undefined, undefined, undefined]]);
eq("서식 없이 - 수식도 값처럼(상대 이동)", vals(plan([{ f: "B1", b: true }], 1, "nofmt", false, [{}])), ["=B1@1,0"]);
eq("서식 키 나누기 - 값 · 수식 · 메모 · 댓글은 내용", NF.split({ v: 1, f: "A1", note: "n", cm: "c", b: true, fmt: "0" }), { c: { v: 1, f: "A1", note: "n", cm: "c" }, f: { b: true, fmt: "0" } });

// ---- 날짜 단위(2026-01-30 금 = 46052)
const D = (y, m, d) => Math.round((Date.UTC(y, m - 1, d) - Date.UTC(1899, 11, 30)) / 864e5), dt = (s) => new Date(Date.UTC(1899, 11, 30) + s * 864e5).toISOString().slice(0, 10);
const d1 = [{ v: D(2026, 1, 30), fmt: "yyyy-mm-dd" }];
eq("날짜 - 일 단위", plan(d1, 3, "day").map((o) => dt(o.v)), ["2026-01-31", "2026-02-01", "2026-02-02"]);
eq("날짜 - 평일 단위(금 → 월 화 수)", plan(d1, 3, "weekday").map((o) => dt(o.v)), ["2026-02-02", "2026-02-03", "2026-02-04"]);
eq("날짜 - 월 단위(1/31 → 2/28 → 3/31 말일 맞춤)", plan([{ v: D(2026, 1, 31), fmt: "yyyy-mm-dd" }], 3, "month").map((o) => dt(o.v)), ["2026-02-28", "2026-03-31", "2026-04-30"]);
eq("날짜 - 연 단위(윤일 2/29 → 2/28)", plan([{ v: D(2024, 2, 29), fmt: "yyyy-mm-dd" }], 2, "year").map((o) => dt(o.v)), ["2025-02-28", "2026-02-28"]);
eq("날짜 - 두 칸 간격(월 2개씩)", plan([{ v: D(2026, 1, 15), fmt: "yyyy-mm-dd" }, { v: D(2026, 3, 15), fmt: "yyyy-mm-dd" }], 2, "month").map((o) => dt(o.v)), ["2026-05-15", "2026-07-15"]);
eq("날짜 - 서식 키(표시 형식)는 원본 그대로", plan(d1, 2, "weekday").map((o) => o.fmt), ["yyyy-mm-dd", "yyyy-mm-dd"]);
eq("날짜 - 위로 채우기(ks 음수 · 평일)", NF.dateSeries([D(2026, 2, 2)], [-1, -2], "weekday").map(dt), ["2026-01-30", "2026-01-29"]);
eq("날짜 - 시각(소수)은 남긴다", NF.dateSeries([D(2026, 1, 1) + 0.5], [1], "month").map((s) => s % 1), [0.5]);

// ---- 기본값(메뉴 표시) · 항목 조건 - 엑셀 규칙 = fillSeries 가 실제로 한 것
const am = (src, ctrl) => NF.autoMode(K(src), ctrl);
eq("기본 - 숫자 한 칸 = 셀 복사 · Ctrl = 연속", [am(n1, false), am(n1, true)], ["copy", "series"]);
eq("기본 - 숫자 둘 = 연속 · Ctrl = 셀 복사", [am(n2, false), am(n2, true)], ["series", "copy"]);
eq("기본 - 날짜 한 칸 = 연속 · Ctrl = 셀 복사", [am(d1, false), am(d1, true)], ["series", "copy"]);
eq("기본 - 요일 · 월 이름 · 1호 = 연속", [am([{ v: "월요일" }]), am([{ v: "Jan" }]), am([{ v: "1호" }])], ["series", "series", "series"]);
eq("기본 - 글 = 셀 복사", am([{ v: "A" }, { v: "B" }]), "copy");
for (const [name, src, ctrl] of [["숫자 한 칸", n1, false], ["숫자 한 칸 Ctrl", n1, true], ["숫자 둘", n2, false], ["날짜", d1, false], ["1호", [{ v: "1호" }], false], ["요일 Ctrl", [{ v: "월" }], true]]) {
  const m = am(src, ctrl);
  eq(`기본 표시 = 실제 적용(${name} → ${m})`, vals(plan(src, 3, "auto", ctrl)), vals(plan(src, 3, m, ctrl)));
}
eq("항목 - 글만이면 '연속 데이터 채우기' 없음 · 숫자 · 1호 · 목록은 있음", [NF.canSeries(K([{ v: "A" }, { v: "B" }])), NF.canSeries(K(n1)), NF.canSeries(K([{ v: "1호" }])), NF.canSeries(K([{ v: "월" }])), NF.canSeries(K([{ f: "A1" }]))], [false, true, true, true, false]);
eq("항목 - 날짜 단위는 원본이 모두 날짜일 때만", [NF.allDate(K(d1)), NF.allDate(K(n1)), NF.allDate(K([...d1, { v: 3 }]))], [true, false, false]);

// ---- 빠른 채우기
const ff = (rows) => { const r = NF.flashFill(rows.map(([ins, out]) => ({ ins, out }))); return r.ok ? r.outs : null; };
eq("빠른 - 영문 이름에서 이름(첫 조각)", ff([[["John Smith"], "John"], [["Jane Doe"], null], [["Kim Minsu"], null]]), ["John", "Jane", "Kim"]);
eq("빠른 - 영문 이름에서 성(마지막 조각)", ff([[["John Smith"], "Smith"], [["Mary Ann Lee"], null]]), ["Smith", "Lee"]);
eq("빠른 - 한글 이름에서 성(앞 1글자)", ff([[["홍길동"], "홍"], [["김민수"], null], [["이순신"], null]]), ["홍", "김", "이"]);
eq("빠른 - 한글 이름에서 이름(뒤 2글자)", ff([[["홍길동"], "길동"], [["김민수"], null]]), ["길동", "민수"]);
eq("빠른 - 이메일에서 아이디(@ 앞)", ff([[["kim.ms@corp.com"], "kim.ms"], [["lee@x.co.kr"], null]]), ["kim.ms", "lee"]);
eq("빠른 - 이메일에서 도메인(@ 뒤)", ff([[["kim@corp.com"], "corp.com"], [["lee@x.co.kr"], null]]), ["corp.com", "x.co.kr"]);
eq("빠른 - \"홍길동 (영업)\" 조합(두 이웃 칸 + 고정 글)", ff([[["홍길동", "영업"], "홍길동 (영업)"], [["김민수", "개발"], null]]), ["홍길동 (영업)", "김민수 (개발)"]);
eq("빠른 - 성 · 이름 뒤바꿔 쉼표로", ff([[["John Smith"], "Smith, John"], [["Jane Doe"], null]]), ["Smith, John", "Doe, Jane"]);
eq("빠른 - 대문자로", ff([[["seoul"], "SEOUL"], [["busan"], null]]), ["SEOUL", "BUSAN"]);
eq("빠른 - 첫 글자만 대문자", ff([[["john smith"], "John"], [["jane doe"], null]]), ["John", "Jane"]);
eq("빠른 - 날짜 글에서 연도(- 앞)", ff([[["2026-12-21"], "2026"], [["2025-01-02"], null]]), ["2026", "2025"]);
eq("빠른 - 경로에서 파일 이름(/ 마지막)", ff([[["a/b/c.txt"], "c.txt"], [["x/y.png"], null]]), ["c.txt", "y.png"]);
eq("빠른 - 예시 둘이 규칙을 가린다(첫 조각이 아니라 앞 3글자)", ff([[["Jonathan X"], "Jon"], [["Mary Y"], "Mar"], [["Robert Z"], null]]), ["Jon", "Mar", "Rob"]);
eq("빠른 - 이웃이 빈 줄은 비운다", ff([[["John Smith"], "John"], [[""], null], [["Jane Doe"], null]]), ["John", null, "Jane"]);
eq("빠른 - 못 찾음(예시끼리 맞는 규칙 없음)", ff([[["apple"], "red"], [["banana"], "yellow"], [["kiwi"], null]]), null);
eq("빠른 - 못 찾음(예시 없음)", ff([[["apple"], null], [["kiwi"], null]]), null);
eq("빠른 - 못 찾음(고정 글만으로는 규칙이 아니다)", ff([[["abc"], "zzz"], [["def"], null]]), null);
const fh = (rows, o) => { const r = NF.flashFill(rows.map(([ins, out]) => ({ ins, out })), o); return r.ok ? r.outs : null; }, hd = [[["이름"], "성"], [["홍길동"], "홍"], [["김민수"], null]];
eq("빠른 - Ctrl+E 머리글(첫 줄이 맞지 않으면 빼고 다시 · 첫 줄은 그대로)", [fh(hd), fh(hd, { head: true })], [null, ["성", "홍", "김"]]);

// ---- 배선(정적) - 단추 · 메뉴 · 단축키 · 숨김 · 번역 · 스크립트 순서
eq("배선 - sheet.html 이 sheetfill.js 를 sheet.js 보다 먼저", html.indexOf('src="sheetfill.js"') > 0 && html.indexOf('src="sheetfill.js"') < html.indexOf('src="sheet.js"'), true);
eq("배선 - 단추는 채우기 핸들과 같은 층(#selLay 사분면 · paneLayer)", /placeFillOpt\(\) \{[\s\S]*?paneLayer\(\$\("#selLay"\), drawQ\(U\.r2, U\.c2, frz\(\)\)\)/.test(sj), true);
eq("배선 - 다시 채우기는 기록을 넣지 않는다(snapshot · mutate 없이 afterChange)", (() => { const b = fnOf(sj, "fillOptApply"); return !/mutate\(|snapshot\(/.test(b) && /afterChange\(\)/.test(b) && /F\.before/.test(b); })(), true);
eq("배선 - 채우기 때 채우기 전 값을 잡는다(doFill → FOPT.before)", /before\.set\(k, /.test(fnOf(sj, "doFill")) && /FOPT = \{/.test(fnOf(sj, "doFill")), true);
eq("배선 - 다른 편집 · 입력 · Esc 때 사라진다", [/FOPT && !FOPT\.busy\) fillOptHide/.test(fnOf(sj, "afterChange")), /fillOptHide/.test(fnOf(sj, "startEdit")), /"Escape"\) \{ if \(FOPT\) fillOptHide\(\)/.test(sj)], [true, true, true]);
eq("배선 - Ctrl+E 빠른 채우기 · Alt+Shift+F10 메뉴", [/lk === "e" && !e\.shiftKey\) \{ e\.preventDefault\(\); flashFillKey\(\)/.test(sj), /"F10" && e\.altKey && e\.shiftKey/.test(sj)], [true, true]);
eq("배선 - 메뉴 문구(엑셀 한국어판)", ["셀 복사", "연속 데이터 채우기", "서식만 채우기", "서식 없이 채우기", "일 단위 채우기", "평일 단위 채우기", "월 단위 채우기", "연 단위 채우기", "빠른 채우기"].every((s) => sj.includes(`"${s}"]`)), true);
eq("번역 - 메뉴 · 알림 문구가 영어 사전에", ["연속 데이터 채우기", "서식만 채우기", "서식 없이 채우기", "빠른 채우기", "일 단위 채우기", "평일 단위 채우기", "월 단위 채우기", "연 단위 채우기", "빠른 채우기 패턴을 찾지 못했습니다", "자동 채우기 옵션 (Alt+Shift+F10)"].filter((s) => !en.includes(`"${s}": "`)), []);
eq("인쇄 - 단추는 인쇄에 나오지 않는다", /@media print \{ #fillOptBtn \{ display: none/.test(html), true);

{
  const sf = fnOf(sj, "startFill"), dbl = sj.slice(sj.indexOf('W.addEventListener("dblclick"'), sj.indexOf('W.addEventListener("dblclick"') + 600);
  eq("핸들 두 번 누르기 - 두 번째 mousedown(detail 2)에서 바로 fillDownAuto · 끌기는 시작하지 않음", /if \(e\.detail >= 2\) \{ fillDblAt = performance\.now\(\); fillDownAuto\(\); return; \}/.test(sf), true);
  eq("핸들 - pointer-events 는 실제로 끈 뒤(4px)에만 뚫는다 · 누르자마자 뚫지 않음", [/if \(!moved\) \{[^}]*< 4\) return; moved = true; H\.style\.pointerEvents = "none"; \}/.test(sf), /^\s*H\.style\.pointerEvents = "none";$/m.test(sf)], [true, false]);
  eq("핸들 dblclick - 두 번째 누름에서 이미 채웠으면 건너뜀(합성 dblclick 만이면 채움)", /closest\("#fillHandle"\)\) \{ e\.preventDefault\(\); if \(!S\.edit && performance\.now\(\) - fillDblAt > 800\) fillDownAuto\(\); return; \}/.test(dbl), true);
  eq("핸들을 누르면 열린 채우기 옵션 메뉴 · 단추를 닫는다(stopPropagation 으로 document 닫기에 안 가므로)", /closeMenu\(\); if \(FOPT\) fillOptHide\(\);/.test(sf) && sf.indexOf("closeMenu()") < sf.indexOf("e.detail >= 2"), true);
  eq("두 번 눌러 채워도 옵션 단추 - fillDownAuto 는 doFill 로(단추 FOPT)", /doFill\(g, \{ axis: "r"/.test(fnOf(sj, "fillDownAuto")) && /FOPT = \{/.test(fnOf(sj, "doFill")), true);
}
console.log(`\n${n - bad}/${n} 통과`);
process.exit(bad ? 1 : 0);
