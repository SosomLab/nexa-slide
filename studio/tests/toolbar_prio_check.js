// 도구줄 넘침 우선순위 시험 - 공용 NexaShell.planOverflow(nexa-shell.js) - 화면 · 서버 없이 node 로(PG-194).
// 순수 계산(다 들어감 · 낮은 것부터 · 같으면 뒤에서부터 · 되넣기 · 구분선 정리 · 안 보이는 것) + 세 화면 도구줄 가늠(좁은 폭에서 서식 핵심이 남는지)
// + 정적 확인(페이지 #tools · 시트 #tools · 슬라이드 #ftb 의 data-prio - PG-128) + 배선(가짜 화면 - 옮기기 · 되돌리기 · .vsep 구분선 · 공용 unpop)
// node studio/tests/toolbar_prio_check.js
const fs = require("fs"), path = require("path"), vm = require("vm"), dir = path.join(__dirname, "..");
let n = 0, bad = 0;
const J = JSON.stringify;
const eq = (name, got, want) => { n++; const ok = J(got) === J(want); if (!ok) bad++; console.log(`${ok ? "PASS" : "FAIL"} ${name}${ok ? "" : " :: " + J(got) + " ≠ " + J(want)}`); };

const ctx = vm.createContext({ console });
vm.runInContext(fs.readFileSync(path.join(dir, "nexa-shell.js"), "utf8"), ctx);
const P = ctx.NexaShell.planOverflow, sh0 = fs.readFileSync(path.join(dir, "nexa-shell.js"), "utf8");
eq("내보냄 - NexaShell.planOverflow 가 함수", typeof P, "function");

// ---------------------------------------------------------------- 1. 순수 계산
const it = (w, prio, sep) => ({ w, prio, sep: !!sep });
eq("다 들어가면 아무것도 숨기지 않음", J(P([it(30, 1), it(30, 9), it(30, 5)], 98, 4, 30)), J([]));
eq("딱 맞음(간격 포함) - 숨기지 않음", J(P([it(30, 1), it(30, 9), it(30, 5)], 98, 4, 30)), J([]));
// 가용 100 · ⋯ 30 · 간격 4 → 자리 66 = 30 두 개(30+4+30=64)
eq("우선순위 낮은 것부터 숨김(가운데 것도)", J(P([it(30, 9), it(30, 1), it(30, 5), it(30, 8)], 100, 4, 30)), J([1, 2]));
eq("같은 우선순위면 뒤에서부터", J(P([it(30, 5), it(30, 5), it(30, 5), it(30, 5)], 100, 4, 30)), J([2, 3]));
eq("우선순위 없음 = 0(가장 먼저)", J(P([it(30, 2), it(30), it(30, 3)], 80, 4, 30)), J([0, 1]));
// 되넣기: 낮은 것(작음)을 숨겼는데 그다음(큼)도 숨겨야 맞으면, 큰 것을 뺀 자리에 작은 것을 되넣는다
eq("되넣기 - 큰 것을 숨긴 뒤 남은 자리에 앞서 숨긴 작은 것", J(P([it(30, 1), it(100, 2), it(150, 9)], 220, 4, 30)), J([1]));
eq("되넣기 - 자리가 없으면 그대로 숨김", J(P([it(60, 1), it(100, 2), it(150, 9)], 220, 4, 30)), J([0, 1]));
// 구분선 - 양옆에 남은 것이 있을 때만
const bar = [it(30, 1), it(1, 0, 1), it(30, 9), it(1, 0, 1), it(30, 2), it(30, 2), it(1, 0, 1), it(30, 8)];
eq("구분선 - 맨 앞이 된 구분선 · 연달아 남는 구분선은 숨김", J(P(bar, 120, 4, 30)), J([0, 1, 4, 5, 6]));
eq("구분선 - 양옆이 남으면 남김", J(P(bar, 150, 4, 30)), J([0, 1, 5]));
eq("구분선 너비도 자리에 셈(구분선이 빠져 들어가는 경우)", J(P([it(40, 9), it(9, 0, 1), it(40, 1), it(9, 0, 1), it(40, 8)], 131, 4, 30)), J([2, 3]));
eq("구분선 너비 - 1px 모자라면 더 숨김", J(P([it(40, 9), it(9, 0, 1), it(40, 1), it(9, 0, 1), it(40, 8)], 130, 4, 30)), J([1, 2, 3, 4]));
eq("안 보이는 것(w 0)은 건드리지 않음", J(P([it(30, 9), it(0, 1), it(30, 1), it(30, 8)], 95, 4, 20)), J([2]));
eq("하나도 안 들어가면 모두 숨김", J(P([it(80, 9), it(80, 8)], 60, 4, 30)), J([0, 1]));
eq("간격 없음(gap 0) · ⋯ 너비 없음", J(P([it(50, 1), it(50, 2), it(50, 3)], 120)), J([0]));
// tie - 분리형 단추(왼쪽 + ▾)는 한 덩어리: 둘 중 하나만 숨는 일 없음 · 되넣기도 함께 · 너비 합산
const tt = (w, prio, tie) => ({ w, prio, sep: false, tie: !!tie });
eq("tie - 묶음 없이는 ▾ 만 숨는 폭(대조 - 40)", J(P([tt(30, 9), tt(30, 10), tt(16, 10), tt(30, 8)], 40, 0, 0)), J([0, 2, 3]));
eq("tie - 같은 폭(40)에서 덩어리(46)가 안 들어가면 왼쪽 · ▾ 둘 다 숨김(빈자리엔 30 짜리가 되들어감)", J(P([tt(30, 9), tt(30, 10), tt(16, 10, 1), tt(30, 8)], 40, 0, 0)), J([1, 2, 3]));
eq("tie - 덩어리 너비 합산 - 들어가면(80) 낮은 다른 것만 숨김", J(P([tt(30, 9), tt(30, 10), tt(16, 10, 1), tt(30, 8)], 80, 0, 0)), J([3]));
eq("tie - 우선순위는 앞 단위의 것(▾ 의 prio 는 안 봄)", J(P([tt(30, 9), tt(30, 1), tt(16, 10, 1), tt(30, 8)], 90, 0, 0)), J([1, 2]));
eq("tie - 되넣기도 함께(큰 것을 숨긴 뒤 남은 자리에 덩어리째 - 240)", J(P([tt(30, 1), tt(16, 1, 1), tt(100, 2), tt(150, 9)], 240, 4, 30)), J([2]));
eq("tie - 되넣기 자리가 덩어리에 모자라면 둘 다 숨김(236)", J(P([tt(30, 1), tt(16, 1, 1), tt(100, 2), tt(150, 9)], 236, 4, 30)), J([0, 1, 2]));
eq("tie - 대조: 묶음 없이 236 이면 왼쪽만 되넣고 ▾ 는 숨음", J(P([tt(30, 1), tt(16, 1), tt(100, 2), tt(150, 9)], 236, 4, 30)), J([1, 2]));
eq("tie - 구분선 뒤의 tie 는 묶지 않음(앞이 구분선이면 홀로)", J(P([tt(30, 9), { w: 1, sep: true }, tt(16, 1, 1), tt(30, 8)], 70, 0, 0)), J([2]));
eq("tie - 안 보이는 짝(w 0)은 번호에 넣지 않음", J(P([tt(30, 9), tt(30, 1), tt(0, 1, 1), tt(30, 8)], 70, 0, 0)), J([1]));
{
  const bars = [];
  for (let a = 60; a <= 200; a += 3) bars.push(new Set(P([tt(30, 6), tt(40, 10), tt(16, 10, 1), tt(30, 7), tt(30, 5), tt(16, 5, 1), tt(30, 9)], a, 2, 30)));
  eq("tie - 어느 폭에서도 짝(1·2 · 4·5)이 갈라지지 않음", bars.every((h) => h.has(1) === h.has(2) && h.has(4) === h.has(5)), true);
}
eq("가운데서 빼도 결과는 오름차순 번호(같은 우선순위는 뒤의 것부터)", J(P([it(20, 3), it(20, 1), it(20, 2), it(20, 1), it(20, 9)], 80, 0, 20)), J([1, 3]));

// ---------------------------------------------------------------- 2. 페이지 도구줄 - 1384px 창(가운데 766 - 레일 226 · 옆 패널 392) 가늠
//   너비는 가늠값(글꼴에 따라 몇 px 다르다) - 서식 핵심(글꼴 · 크기 · B/I/U … 글자색 · 형광 · 정렬)이 남고 삽입류가 먼저 숨는지만 본다
{
  const units = [
    ["undo", 30, 6], ["redo", 30, 6, /data-act="redo"[^>]*data-tie/.test(fs.readFileSync(path.join(dir, "page.html"), "utf8"))], ["sep", 9], ["style", 96, 7], ["font", 130, 8], ["size", 82, 9], ["sep", 9], ["marks", 300, 10],
    ["link", 30, 5], ["fn", 40, 3], ["endnote", 40, 3], ["gloss", 66, 1], ["ruby", 40, 1], ["clear", 30, 5], ["sep", 9], ["shade", 30, 4],
    ["al", 30, 8], ["ac", 30, 8], ["ar", 30, 8], ["aj", 30, 7], ["line", 70, 5], ["sep", 9], ["bullet", 30, 7], ["number", 30, 7], ["check", 30, 4],
    ["outdent", 30, 6], ["indent", 30, 6], ["sep", 9], ["table", 30, 4], ["image", 40, 4], ["inImage", 0], ["shape", 40, 2], ["break", 66, 2], ["cols", 30, 2], ["setup", 56, 1], ["find", 40, 1],
  ];
  const spec = units.map(([k, w, p, tie]) => ({ w, prio: p, sep: k === "sep", tie: !!tie }));
  { const I = (k) => units.findIndex((u) => u[0] === k), bad = []; for (let w = 300; w <= 2400; w += 10) { const h = new Set(P(spec, w, 2, 30)); if (h.has(I("undo")) !== h.has(I("redo"))) bad.push(w); }
    eq("페이지 ↶ ↷ - 한 묶음(page.html ↷ data-tie) · 300~2400px 에서 갈라지는 폭 없음", [units[I("redo")][3], bad], [true, []]); }
  // 도구줄 gap = 공용 2px(0.26.5 · PG-012 - 전에는 페이지 4px)
  const shown = (avail) => { const h = new Set(P(spec, avail, 2, 30)); return units.filter((u, i) => u[1] > 0 && !h.has(i) && u[0] !== "sep").map((u) => u[0]); };
  const core = ["font", "size", "marks", "al", "ac", "ar", "aj"];
  const at742 = shown(742);
  eq("1384px(안쪽 742) - 서식 핵심이 모두 보임", core.every((k) => at742.includes(k)), true);
  eq("1384px - 삽입류 · 쪽 설정 · 찾기는 숨김", ["table", "image", "shape", "break", "cols", "setup", "find", "gloss", "ruby", "fn", "endnote"].some((k) => at742.includes(k)), false);
  const at358 = shown(358);
  eq("1000px(안쪽 358) - 글자 서식 묶음(10)이 남고 낮은 것만 빈자리에", at358.includes("marks"), true);
  eq("1000px - 글자 서식이 숨은 채 글꼴이 보이는 일 없음", !at358.includes("marks") && at358.includes("font"), false);
  const wide = shown(1100);
  eq("넓은 창(1100) - 스타일 · 실행 취소 · 글머리/번호도 보임", ["style", "undo", "redo", "bullet", "number"].every((k) => wide.includes(k)), true);
  eq("넓은 창 - 화면 순서 그대로", J(wide), J(units.map((u) => u[0]).filter((k) => wide.includes(k))));
  const narrow = shown(440);
  eq("좁은 창(440) - 가장 높은 우선순위(글자 서식 · 크기)는 남음", ["size", "marks"].every((k) => narrow.includes(k)), true);
}

// ---------------------------------------------------------------- 2-1. 슬라이드 서식 줄(#ftb) 가늠 - 차례는 studio.js 의 FTB_PRIO 를 그대로 읽는다(글자 상자를 고른 모양)
//   너비는 가늠값 - 좁아져도 서식 핵심(글자색 · 굵게 · 크기 · 글꼴 · 정렬)이 남고 복제 · 잠금 · 메모 같은 것이 먼저 숨는지
const sjs = fs.readFileSync(path.join(dir, "studio.js"), "utf8");
const FTB = (() => { const m = sjs.match(/const FTB_PRIO = (\{[\s\S]*?\n  \});/); return m ? vm.runInNewContext("(" + m[1] + ")") : null; })();
eq("studio.js - FTB_PRIO 표를 읽음", !!FTB && typeof FTB === "object", true);
if (FTB) {
  const fp = (k) => (FTB[k] !== undefined ? FTB[k] : 3);
  const units = [
    ["font", 120], ["size", 82], ["colorM", 30, "color"], ["colorV", 16, "color"], ["sep", 9], ["bold", 30], ["sep", 9], ["al", 30, "align"], ["ac", 30, "align"], ["ar", 30, "align"], ["spacing", 40], ["conv", 30],
    ["sep", 9], ["fillM", 30, "fill"], ["fillV", 16, "fill"], ["strokeM", 30, "stroke"], ["strokeV", 16, "stroke"], ["sep", 9], ["fmtcopy", 30], ["link", 30], ["shadow", 30], ["rot", 40],
    ["sep", 9], ["dup", 30], ["del", 30], ["lock", 30], ["pos", 40], ["sep", 9], ["memo", 30],
  ];
  const spec = units.map(([k, w, f]) => ({ w, prio: k === "sep" ? undefined : fp(f || k), sep: k === "sep" }));
  // 도구줄 gap = 공용 2px(0.26.5 · PG-012 - 전에는 슬라이드 1px)
  const shown = (avail) => { const h = new Set(P(spec, avail, 2, 30)); return units.filter((u, i) => !h.has(i) && u[0] !== "sep").map((u) => u[0]); };
  const core = ["font", "size", "colorM", "colorV", "bold", "al", "ac", "ar"];
  const at520 = shown(520);
  eq("슬라이드 #ftb 520 - 서식 핵심(글꼴 · 크기 · 글자색 · 굵게 · 정렬)이 모두 보임", core.every((k) => at520.includes(k)), true);
  eq("슬라이드 #ftb 520 - 메모 · 잠금 · 바꾸기는 숨김", ["memo", "lock", "conv"].some((k) => at520.includes(k)), false);
  const at300 = shown(300);
  eq("슬라이드 #ftb 300 - 글자색 · 굵게 · 크기는 남음", ["size", "colorM", "colorV", "bold"].every((k) => at300.includes(k)), true);
  eq("슬라이드 #ftb 300 - 글자색 · 굵게가 숨은 채 복제 · 삭제가 보이는 일 없음", ["dup", "del", "memo"].some((k) => at300.includes(k)), false);
  const wide = shown(2000);
  eq("슬라이드 #ftb 넓은 창 - 모두 보임 · 화면 순서 그대로", J(wide), J(units.map((u) => u[0]).filter((k) => k !== "sep")));
  // 글 편집 중 서식 줄 - 글자 서식 단추(mark 10) 가 안내 글(1)보다 오래 남음
  const ru = [["b", 30, 10], ["i", 30, 10], ["u", 30, 10], ["s", 30, 10], ["sup", 30, 10], ["sub", 30, 10], ["sep", 9], ["cM", 30, 10], ["cV", 16, 10], ["hM", 30, 10], ["hV", 16, 10], ["hint", 160, 1]];
  eq("FTB_PRIO.mark = 10(글 편집 중 글자 서식)", FTB.mark, 10);
  const rh = new Set(P(ru.map(([k, w, p]) => ({ w, prio: k === "sep" ? undefined : p, sep: k === "sep" })), 330, 1, 30));
  eq("슬라이드 글 편집 중 330 - 안내 글만 숨김", J(ru.filter((u, i) => rh.has(i)).map((u) => u[0])), J(["hint"]));
}

// ---------------------------------------------------------------- 2-2. 시트 도구줄(#tools) 가늠 - 정적 차례는 sheet.html 에서 읽는다 · sheet.js 가 붙이는 것(글자 서식 · 색 10 · 크기 9 · 정렬 8 · 테두리 5)은 그 값으로
{
  const sh = fs.readFileSync(path.join(dir, "sheet.html"), "utf8");
  const pr = (re) => { const m = sh.match(re); return m ? +m[1] : undefined; };
  const units = [
    ["undo", 30, pr(/id="undoBtn" data-prio="(\d+)"/)], ["redo", 30, pr(/id="redoBtn" data-prio="(\d+)"/), /id="redoBtn"[^>]*data-tie/.test(sh)], ["sep", 9],
    ["b", 30, 10], ["i", 30, 10], ["u", 30, 10], ["s", 30, 10], ["font", 92, pr(/id="fontSel" data-prio="(\d+)"/)], ["size", 82, 9], ["sep", 9],
    ["cM", 30, 10], ["cV", 16, 10], ["hM", 30, 10], ["hV", 16, 10], ["clearClr", 44, pr(/data-t="clearClr" data-prio="(\d+)"/)], ["sep", 9],
    ["al", 30, 8], ["ac", 30, 8], ["ar", 30, 8], ["wrap", 30, pr(/data-t="wrap" data-prio="(\d+)"/)], ["indDec", 30, pr(/data-t="indDec" data-prio="(\d+)"/)], ["indInc", 30, pr(/data-t="indInc" data-prio="(\d+)"/), /data-t="indInc"[^>]*data-tie/.test(sh)], ["sep", 9],
    ["fmt", 100, pr(/id="fmtSel" data-prio="(\d+)"/)], ["pct", 30, pr(/data-nf="pct" data-prio="(\d+)"/)], ["comma", 30, pr(/data-nf="comma" data-prio="(\d+)"/)], ["inc", 36, pr(/data-nf="inc" data-prio="(\d+)"/)], ["dec", 36, pr(/data-nf="dec" data-prio="(\d+)"/), /data-nf="dec"[^>]*data-tie/.test(sh)], ["sep", 9],
    ["merge", 60, pr(/data-t="merge" data-prio="(\d+)"/)], ["rowcol", 64, pr(/data-t="rowcol" data-prio="(\d+)"/)], ["freeze", 84, pr(/data-t="freeze" data-prio="(\d+)"/)], ["sep", 9],
    ["bdM", 30, 5], ["bdV", 70, 5], ["grid", 76, pr(/data-t="grid" data-prio="(\d+)"/)], ["chart", 60, pr(/data-t="chart" data-prio="(\d+)"/)], ["sep", 0], ["style", 0, pr(/id="styleSel" data-prio="(\d+)"/)],
    // sheetx.js tools() 가 끝에 붙이는 것(서식 복사 5 · 자동 합계 4 · 계산 1 · 정렬 3 · 데이터 2 · 찾기 1)
    ["sep", 9], ["paint", 30, 5], ["sum", 30, 4], ["calc", 52, 1], ["sort", 60, 3], ["data", 60, 2], ["find", 30, 1],
  ];
  eq("시트 sheet.html - 정적 단위의 차례를 모두 읽음", units.filter((u) => u[0] !== "sep" && u[2] === undefined).map((u) => u[0]).join(","), "");
  const spec = units.map(([k, w, p, tie]) => ({ w, prio: k === "sep" ? undefined : p, sep: k === "sep", tie: !!tie }));
  const sx = fs.readFileSync(path.join(dir, "sheetx.js"), "utf8");
  eq("시트 - sheetx 단추 차례가 시험 표와 같음(서식 복사 5 · 합계 4 · 정렬 3 · 데이터 2 · 계산 1 · 찾기 1)", /paint\.dataset\.prio = "5"; sum\.dataset\.prio = "4"; sort\.dataset\.prio = "3"; data\.dataset\.prio = "2"; calc\.dataset\.prio = "1"; find\.dataset\.prio = "1";/.test(sx), true);
  eq("시트 들여쓰기 ⇤ ⇥ - 한 묶음(⇥ data-tie) · 같은 prio · 이웃(줄바꿈 7)과 같은 차례", [/data-t="indInc"[^>]*data-tie/.test(sh), pr(/data-t="indDec" data-prio="(\d+)"/) === pr(/data-t="indInc" data-prio="(\d+)"/), pr(/data-t="indDec" data-prio="(\d+)"/) === pr(/data-t="wrap" data-prio="(\d+)"/)], [true, true, true]);
  eq("nexa-shell.js - data-tie 단위도 앞 단위와 tie", /tie: !!\(i > 0 && n\.dataset && n\.dataset\.tie !== undefined\)/.test(sh0), true);
  {  // 요소 단위 - 어느 폭에서도 ⇤ ⇥ 가 갈라지지 않음 · 보이는 것의 최소 prio ≥ ⋯ 안의 최대 prio(되넣기로 낮은 단위가 남는 폭은 따로 센다)
    const I = (k) => units.findIndex((u) => u[0] === k), split = [], broken = [];
    for (let w = 300; w <= 2400; w += 10) {
      const h = new Set(P(spec, w, 2, 30)); if (h.has(I("indDec")) !== h.has(I("indInc"))) split.push(w);
      const vis = units.map((u, i) => [u, i]).filter(([u, i]) => u[1] > 0 && u[0] !== "sep" && !h.has(i)).map(([u]) => u[2]), hid = [...h].map((i) => units[i][2]);
      if (hid.length && vis.length && Math.min(...vis) < Math.max(...hid)) broken.push(w);
    }
    eq("시트 300~2400px - ⇤ ⇥ 가 갈라지는 폭 없음", split, []);
    // 묶음 표 - 한 쌍(뒤 단위에 data-tie · 같은 prio · 바로 이웃): ↶ ↷ · 자릿수 .0+ .0− · 들여쓰기 ⇤ ⇥
    const PAIRS = [["undo", "redo"], ["inc", "dec"], ["indDec", "indInc"]];
    eq("시트 묶음 표 - 뒤 단위 data-tie · 같은 prio · 바로 이웃", PAIRS.map(([a, b]) => !!units[I(b)][3] && units[I(a)][2] === units[I(b)][2] && I(b) === I(a) + 1), [true, true, true]);
    const pairSplit = PAIRS.map(([a, b]) => { const bad = []; for (let w = 300; w <= 2400; w += 10) { const h = new Set(P(spec, w, 2, 30)); if (h.has(I(a)) !== h.has(I(b))) bad.push(w); } return bad; });
    eq("시트 300~2400px - ↶ ↷ · .0+ .0− · ⇤ ⇥ 가 갈라지는 폭 없음", pairSplit, [[], [], []]);
    eq("시트 1100px - ↶ ↷ 함께(보이든 숨든)", (() => { const h = new Set(P(spec, 1100, 2, 30)); return h.has(I("undo")) === h.has(I("redo")); })(), true);
    eq("시트 1300px - ⇤ ⇥ 가 보이면 자릿수 · 테두리 · 서식 복사(5)도 보임(⑨ 재현 폭)", (() => { const h = new Set(P(spec, 1300, 2, 30)); return h.has(I("indDec")) || ["inc", "dec", "bdM", "paint"].every((k) => !h.has(I(k))); })(), true);
    console.log("  참고: 되넣기로 최소 prio < ⋯ 최대 prio 인 폭 " + broken.length + "개" + (broken.length ? " (" + broken.slice(0, 8).join(",") + "…)" : ""));
  }
  // 도구줄 gap = 공용 2px(0.26.5 · PG-012 - 전에는 페이지 4px)
  const shown = (avail) => { const h = new Set(P(spec, avail, 2, 30)); return units.filter((u, i) => u[1] > 0 && !h.has(i) && u[0] !== "sep").map((u) => u[0]); };
  const core = ["b", "i", "u", "s", "font", "size", "cM", "cV", "hM", "hV", "al", "ac", "ar"];
  const at700 = shown(700);
  eq("시트 700 - 서식 핵심(B/I/U/S · 글꼴 · 크기 · 글자색 · 배경 · 정렬)이 모두 보임", core.every((k) => at700.includes(k)), true);
  eq("시트 700 - 눈금선 · 틀 고정은 숨김", ["grid", "freeze"].some((k) => at700.includes(k)), false);
  const at420 = shown(420);
  eq("시트 420 - 글자 서식 · 색 · 크기는 남음", ["b", "i", "u", "s", "size", "cM", "cV", "hM", "hV"].every((k) => at420.includes(k)), true);
  eq("시트 420 - 실행 취소 · 표시 형식은 숨김(서식보다 먼저)", ["undo", "redo", "fmt"].some((k) => at420.includes(k)), false);
  const wide = shown(2400);
  eq("시트 넓은 창 - 모두 보임 · 화면 순서 그대로", J(wide), J(units.filter((u) => u[1] > 0 && u[0] !== "sep").map((u) => u[0])));
}

// ---------------------------------------------------------------- 3. 정적 확인
{
  const html = fs.readFileSync(path.join(dir, "page.html"), "utf8");
  const tools = (html.match(/<div id="tools">([\s\S]*?)\n<\/div>/) || [])[1] || "";
  const lines = tools.split("\n").map((s) => s.trim()).filter((s) => /^<(button|select|span)/.test(s));
  const noPrio = lines.filter((s) => !/data-prio="\d+"/.test(s) && !/class="sep"/.test(s));
  eq("페이지 #tools - 구분선 · 나중에 바뀌는 자리표(크기 · 정렬) 말고는 모두 data-prio", J(noPrio.map((s) => (s.match(/id="(\w+)"/) || [])[1])), J(["selSize", "fmtAlign"]));
  // 단추 · 묶음마다 data-prio(자리표 말고) - 줄 단위가 아니라 요소 단위로 센다(한 줄에 둘이 있거나 줄이 나뉘어도)
  const els = [...tools.matchAll(/<(button|select|span)\b([^>]*)>/g)].filter((m) => !/class="sep"/.test(m[2]));
  eq("페이지 #tools - 요소마다(button · select · span) data-prio - 자리표(크기 · 정렬)만 빼고", J(els.filter((m) => !/data-prio="\d+"/.test(m[2])).map((m) => (m[2].match(/id="(\w+)"/) || m[2].match(/data-act="(\w+)"/) || [0, m[1]])[1])), J(["selSize", "fmtAlign"]));
  // 넓은 창 예산 - 2600px 창(레일 226 · 옆 패널 392 → 도구줄 약 1982px)에서 ⋯ 가 생기지 않아야 한다(tbprio ①). 너비는 가늠: 글자 단추 = 16 + 13 × 글자 수(최소 30) ·
  //   자리표 · 칸은 아는 너비 · 구분선 9 · 사이 2px. 단추를 더해 이 예산을 넘으면 넓은 창에서도 우선순위 낮은 단추(prio 1 - 찾기 · 쪽 설정 · 윗주)가 ⋯ 로 밀린다(2026-12-21 결함)
  const KNOWN = { selStyle: 96, selFont: 130, selSize: 82, selLine: 70, fmtMarks: 300, fmtAlign: 120 };
  const unitW = [...tools.matchAll(/<(button|select|span|input)\b([^>]*)>([^<]*)/g)].map((m) => {
    const id = (m[2].match(/id="(\w+)"/) || [])[1];
    if (/class="sep"/.test(m[2])) return 9;
    if (m[1] === "input") return 0;
    if (id && KNOWN[id] !== undefined) return KNOWN[id];
    if (m[1] !== "button") return 0;
    const label = m[3].trim(); return Math.max(30, 16 + 13 * [...label].length * (/^[\x00-\x7f]+$/.test(label) ? 0.6 : 1));
  });
  const budget = unitW.reduce((a, w) => a + w, 0) + 2 * (unitW.filter((w) => w > 0).length - 1);
  eq(`페이지 #tools - 넓은 창 예산(가늠 ${Math.round(budget)}px ≤ 1975 - 2600px 창의 도구줄 약 1982px · 0.26.15 main 1749 · page-toc 1938)`, budget <= 1975, true);
  const pjs = fs.readFileSync(path.join(dir, "page.js"), "utf8");
  eq("page.js - 정렬 단추에 data-prio 8(양쪽 맞춤 7 - 1384px 에서 먼저 숨김)", /b\.dataset\.prio = b\.dataset\.align === "justify" \? "7" : "8";/.test(pjs), true);
  eq("page.js - 자리표를 바꾸기 전에 ⋯ 창에서 제자리로(공용 NexaShell.unpop)", /NexaShell\.unpop\(fa\)/.test(pjs) && /NexaShell\.unpop\(ss\)/.test(pjs) && !/unpopMore/.test(pjs), true);
  eq("page.js - 크기 칸(.nx-size)에 data-prio 9", /closest\("\.nx-size"\)\.dataset\.prio = "9"/.test(pjs), true);
  // 시트 #tools - 구분선 · 나중에 바뀌는 자리표(크기 · 정렬) 말고는 모두 data-prio · 나중에 넣는 것은 sheet.js 가 만들며 단다
  const shtml = fs.readFileSync(path.join(dir, "sheet.html"), "utf8");
  const stools = (shtml.match(/<div id="tools">([\s\S]*?)\n<\/div>/) || [])[1] || "";
  const slines = stools.split("\n").map((s) => s.trim()).filter((s) => /^<(button|select|span)/.test(s));
  eq("시트 #tools - 구분선 · 자리표(크기 · 정렬) 말고는 모두 data-prio", J(slines.filter((s) => !/data-prio="\d+"/.test(s) && !/class="vsep"/.test(s)).map((s) => (s.match(/id="(\w+)"/) || [])[1])), J(["sizeSel", "alBtns"]));
  eq("시트 #tools - 머리 주석에 차례 표", /<div id="tools"><!-- data-prio = [^>]*10 글자 서식/.test(shtml), true);
  const sjs2 = fs.readFileSync(path.join(dir, "sheet.js"), "utf8");
  eq("sheet.js - 크기 칸(.nx-size) 9", /\$\("#sizeSel"\)\.closest\("\.nx-size"\)\.dataset\.prio = "9"/.test(sjs2), true);
  eq("sheet.js - 정렬 단추 8", /data-t="al" data-v="\$\{k\}" data-prio="8"/.test(sjs2), true);
  eq("sheet.js - 글자 서식 B/I/U/S 10", /attr: \(k\) => `data-t="\$\{k\}" data-prio="10"`/.test(sjs2), true);
  eq("sheet.js - 글자색 · 배경(▾ · 분리형 왼쪽) 10", /"color" : "fill"\}" data-prio="10"/.test(sjs2) && /\[data-mark-last\]"\)\) b\.dataset\.prio = "10"/.test(sjs2), true);
  eq("sheet.js - 분리형 테두리 두 단추 5", /attr: `data-t="border" data-prio="5"`, mainAttr: `data-t="borderlast" data-prio="5"`/.test(sjs2), true);
  eq("sheet.js - 바꾸거나 옆에 넣기 전에 NexaShell.unpop(크기 · 정렬 · 테두리 · 색 지우기 · 실행 취소 구분선)", ["unpop(ss)", "unpop(ab)", "unpop(bb)", "unpop($('#tools [data-t=\"clearClr\"]'))", "unpop($(\"#undoSep\"))"].every((k) => sjs2.includes("NexaShell." + k)), true);
  // 슬라이드 #ftb - 그릴 때마다(innerHTML) ftbPrio · 차례 표 주석
  eq("studio.js - #ftb 를 그린 두 곳 모두 ftbPrio(F)", (sjs.match(/F\.innerHTML = [^\n]*\n?\s*ftbPrio\(F\)|F\.innerHTML = h; ftbPrio\(F\)/g) || []).length >= 1 && /ftbPrio\(F\);\n\s*NexaFormat\.sync\(F, S\.editing/.test(sjs) && /F\.innerHTML = h; ftbPrio\(F\);/.test(sjs), true);
  eq("studio.js - 서식 핵심 차례(글자색 · 굵게 10 · 크기 9 · 글꼴 · 정렬 8 · 메모 1)", !!FTB && J([FTB.color, FTB.bold, FTB.size, FTB.font, FTB.align, FTB.memo]), J([10, 10, 9, 8, 8, 1]));
  const ihtml = fs.readFileSync(path.join(dir, "index.html"), "utf8");
  eq("index.html - #ftb 에 차례 표 주석", /<div id="ftb"><\/div><!-- [^>]*data-prio[\s\S]*?10 글자 서식/.test(ihtml), true);
  eq("render.js - data-prio 없음(편집기 도구줄만의 일)", /data-prio|dataset\.prio/.test(fs.readFileSync(path.join(dir, "render.js"), "utf8")), false);
  eq("nexa-shell.js - 분리형 ▾(.nx-cb-more)를 앞 .nx-cb-main 과 tie 로", sh0.includes('n.classList.contains("nx-cb-more")') && sh0.includes('contains("nx-cb-main")'), true);
  eq("nexa-color.js - 분리형 단추 클래스(nx-cb-main · nx-cb-more)가 그대로", (() => { const c = fs.readFileSync(path.join(dir, "nexa-color.js"), "utf8"); return c.includes(" nx-cb-main\"") && c.includes(" nx-cb-more\""); })(), true);
  eq("nexa-shell.js - 공용 unpop 을 내보냄 · .vsep 도 구분선", sh0.includes("root.NexaShell = { create, planOverflow, unpop };") && sh0.includes('n.classList.contains("vsep")'), true);
  eq("nexa-shell.js - data-prio 가 없을 때의 끝에서부터 계산이 남아 있음", sh0.includes("for (const n of items.slice(cut)) pop.appendChild(n);"), true);
}

// ---------------------------------------------------------------- 4. 배선 - 가짜 화면(왼쪽부터 한 줄로 놓는 배치)에서 overflowBar 의 옮기기 · 되돌리기
//   data-prio 없는 도구줄 = 끝에서부터(지금 동작) · 있는 도구줄 = 낮은 것부터 + 넓히면 원래 자리로 · 좁히고 넓혀도 순서가 그대로
function fakeBar(W, G, units) {
  class N {
    constructor(type, id) { this.nodeType = type; this.id = id; this.childNodes = []; this.parentNode = null; this.hidden = false; this.dataset = {}; this.style = {}; this.w = 0; this.cls = new Set(); const s = this.cls; this.classList = { add: (...a) => a.forEach((x) => s.add(x)), remove: (...a) => a.forEach((x) => s.delete(x)), contains: (x) => s.has(x), toggle: (x, v) => { if (v === undefined ? !s.has(x) : v) s.add(x); else s.delete(x); } }; }
    get children() { return this.childNodes.filter((c) => c.nodeType === 1); }
    get firstChild() { return this.childNodes[0] || null; }
    get nextSibling() { const p = this.parentNode; if (!p) return null; return p.childNodes[p.childNodes.indexOf(this) + 1] || null; }
    set className(v) { for (const c of String(v).split(/\s+/)) if (c) this.cls.add(c); }
    detach() { if (this.parentNode) { const a = this.parentNode.childNodes; a.splice(a.indexOf(this), 1); this.parentNode = null; } }
    insertBefore(n, ref) { n.detach(); const a = this.childNodes, i = ref ? a.indexOf(ref) : -1; if (i < 0) a.push(n); else a.splice(i, 0, n); n.parentNode = this; return n; }
    appendChild(n) { return this.insertBefore(n, null); }
    replaceChild(n, old) { this.insertBefore(n, old); old.detach(); return old; }
    replaceChildren() { for (const c of [...this.childNodes]) c.detach(); }
    contains(x) { for (let p = x; p; p = p.parentNode) if (p === this) return true; return false; }
    setAttribute() {} addEventListener() {}
    getBoundingClientRect() {
      if (this === bar) return { left: 0, right: W, width: W };
      if (this.parentNode !== bar || this.hidden) return { left: 0, right: 0, width: this.hidden ? 0 : this.w };
      let x = 0, first = true;
      for (const c of bar.children) { if (c.hidden || c.cls.has("nx-morepop")) continue; if (!first) x += G; first = false; if (c === this) return { left: x, right: x + c.w, width: c.w }; x += c.w; }
      return { left: 0, right: 0, width: 0 };
    }
  }
  let raf = null, made = 0;
  const doc = { createElement: () => { const e = new N(1); if (++made === 1) e.w = 30; return e; }, createComment: () => new N(8), addEventListener() {}, querySelectorAll: () => [bar] };  /* 처음 만드는 것 = ⋯ 단추(너비 30) */
  const bar = new N(1, "tools"); bar.clientWidth = W;
  for (const [id, w, prio, sep] of units) { const e = new N(1, id); e.w = w; if (prio !== undefined && prio !== null) e.dataset.prio = String(prio); if (sep) e.cls.add("sep"); bar.appendChild(e); }
  const win = { innerWidth: 2000, addEventListener() {}, requestAnimationFrame: (f) => { raf = f; return 1; } };
  win.getComputedStyle = (n) => (n === bar ? { columnGap: String(G), paddingLeft: "0", paddingRight: "0" } : { display: n.hidden ? "none" : "block", marginLeft: "0", marginRight: "0" });
  const c2 = vm.createContext({ window: win, document: doc, getComputedStyle: win.getComputedStyle, requestAnimationFrame: win.requestAnimationFrame, console });
  vm.runInContext(fs.readFileSync(path.join(dir, "nexa-shell.js"), "utf8"), c2);
  win.NexaShell.create({});
  raf();
  const more = bar.children.find((c) => c.cls.has("nx-more")), pop = bar.children.find((c) => c.cls.has("nx-morepop"));
  return {
    bar, more, NS: win.NexaShell, pop,
    vis: () => bar.children.filter((c) => c !== more && c !== pop).map((c) => c.id),
    hid: () => pop.children.map((c) => c.id),
    resize: (w) => { W = w; bar.clientWidth = w; bar._nxOvLayout(); },
  };
}
{
  const U = [["a", 30], ["b", 30], ["s1", 1, null, true], ["c", 30], ["d", 30], ["e", 30]];
  const L = fakeBar(130, 4, U);
  eq("data-prio 없음 - 끝에서부터 넘김(지금 동작)", J([L.vis(), L.hid()]), J([["a", "b", "s1"], ["c", "d", "e"]]));
  L.resize(500);
  eq("data-prio 없음 - 넓히면 모두 제자리", J([L.vis(), L.hid(), L.more.hidden]), J([["a", "b", "s1", "c", "d", "e"], [], true]));
}
{
  const U = [["undo", 30, 6], ["s1", 1, null, true], ["font", 60, 8], ["size", 40, 9], ["s2", 1, null, true], ["marks", 80, 9], ["fn", 30, 3], ["s3", 1, null, true], ["al", 30, 8], ["table", 30, 4], ["find", 30, 1]];
  const L = fakeBar(300, 4, U);
  eq("data-prio - 낮은 것부터 ⋯ 로(서식 핵심은 남음 · 남은 자리에 표를 되넣음)", J(L.vis()), J(["font", "size", "s2", "marks", "s3", "al", "table"]));
  eq("data-prio - ⋯ 창 안도 화면 순서", J(L.hid()), J(["undo", "s1", "fn", "find"]));
  eq("data-prio - ⋯ 단추가 도구줄 안쪽 끝을 넘지 않음", L.more.getBoundingClientRect().right <= 300, true);
  L.resize(1000);
  eq("data-prio - 넓히면 모두 원래 자리(표지 자리로)", J([L.vis(), L.hid(), L.more.hidden]), J([U.map((u) => u[0]), [], true]));
  eq("data-prio - 표지(주석 노드)가 남지 않음", L.bar.childNodes.filter((c) => c.nodeType === 8).length, 0);
  L.resize(250); L.resize(380); L.resize(160); L.resize(1000);
  eq("data-prio - 좁히고 넓히기를 거듭해도 전체 순서 그대로", J(L.vis()), J(U.map((u) => u[0])));
  L.resize(300);
  eq("data-prio - 같은 너비면 같은 결과", J(L.vis()), J(["font", "size", "s2", "marks", "s3", "al", "table"]));
}

{
  // 시트 · 슬라이드 구분선(.vsep)도 구분선으로 정리 - 맨 앞 · 연달아 남지 않음
  const U = [["undo", 30, 6], ["v1", 1, null, "vsep"], ["b", 30, 10], ["font", 60, 8], ["v2", 1, null, "vsep"], ["grid", 60, 2], ["v3", 1, null, "vsep"], ["memo", 30, 1]];
  const L = fakeBar(150, 4, U.map(([id, w, p, c]) => [id, w, p, false]));
  for (const c of L.bar.children) { const u = U.find((x) => x[0] === c.id); if (u && u[3]) c.cls.add("vsep"); }
  L.resize(151); L.resize(150);
  eq(".vsep - 구분선으로 정리(맨 앞 · 끝에 남지 않음)", J(L.vis()), J(["b", "font"]));
  L.resize(1000);
  eq(".vsep - 넓히면 모두 제자리", J(L.vis()), J(U.map((u) => u[0])));
}
{
  // 공용 unpop - ⋯ 창에 있는 것을 표지 자리로 되돌린 뒤 바꾸면 새 단추가 제자리(끝으로 가지 않음)
  const U = [["undo", 30, 6], ["s1", 1, null, true], ["font", 60, 8], ["size", 40, null], ["marks", 80, 10], ["find", 30, 1]];
  const L = fakeBar(200, 4, U);
  const size = L.bar.childNodes.concat(L.pop.childNodes).find((c) => c.id === "size");
  eq("unpop 전 - 차례 없는 자리표(크기)가 ⋯ 창에", size.parentNode === L.pop, true);
  L.NS.unpop(size);
  eq("unpop - 표지 자리(글꼴 뒤)로 돌아옴", J(L.bar.children.filter((c) => c !== L.more && c !== L.pop).map((c) => c.id).slice(0, 3)), J(["font", "size", "marks"]));
  eq("unpop - 창에 없는 것 · null 은 그대로", (() => { L.NS.unpop(null); L.NS.unpop(size); return size.parentNode === L.bar; })(), true);
}

{
  // 배선 - 분리형(왼쪽 .nx-cb-main + ▾ .nx-cb-more)이 함께 ⋯ 로 가고 함께 돌아옴
  const U = [["undo", 30, 6], ["cm", 30, 10], ["cv", 16, 10], ["font", 60, 8], ["bm", 30, 5], ["bv", 50, 5], ["grid", 60, 2]];
  const L = fakeBar(1000, 2, U);
  for (const c of L.bar.children) { if (c.id === "cm" || c.id === "bm") c.cls.add("nx-cb-main"); if (c.id === "cv" || c.id === "bv") c.cls.add("nx-cb-more"); }
  const split = () => { const v = L.vis(); return (v.includes("cm") !== v.includes("cv")) || (v.includes("bm") !== v.includes("bv")); };
  let bad2 = 0; for (let w = 80; w <= 320; w += 7) { L.resize(w); if (split()) bad2++; }
  eq("배선 tie - 어느 폭에서도 분리형 왼쪽 · ▾ 가 갈라지지 않음", bad2, 0);
  L.resize(200);
  eq("배선 tie - 200 에서 테두리 덩어리째 ⋯ 로", J(L.hid().filter((k) => k === "bm" || k === "bv")), J(["bm", "bv"]));
  L.resize(1000);
  eq("배선 tie - 넓히면 모두 제자리 · 순서 그대로", J(L.vis()), J(U.map((u) => u[0])));
}

console.log(`\n${n - bad}/${n} 통과`);
process.exit(bad ? 1 : 0);
