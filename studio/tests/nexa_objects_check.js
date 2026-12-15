// nexa-objects.js 계산 시험(DOM 없음) - node studio/tests/nexa_objects_check.js
const path = require("path");
const O = require(path.join(__dirname, "..", "nexa-objects.js"));
let fail = 0, n = 0;
const J = JSON.stringify, R = (r) => [r.x, r.y, r.w, r.h].map((v) => Math.round(v * 100) / 100);
const eq = (name, got, want) => { n++; const ok = J(got) === J(want); if (!ok) fail++; console.log(`${ok ? "PASS" : "FAIL"} ${name}${ok ? "" : " :: " + J(got) + " ≠ " + J(want)}`); };
const r0 = { x: 100, y: 50, w: 200, h: 100 };

eq("격자 붙이기 - 8 단위 · 격자 0 이면 그대로", [O.snap(13, 8), O.snap(12, 8), O.snap(13.4, 0)], [16, 16, 13.4]);
eq("한 축으로 - 더 많이 움직인 쪽만", [O.axisLock(30, -10), O.axisLock(5, 9), O.axisLock(7, 7)], [[30, 0], [0, 9], [7, 0]]);
eq("고르기 상자 - 완전히 들어간 것만", [O.inBox({ x: 10, y: 10, w: 20, h: 20 }, { x: 0, y: 0, w: 30, h: 30 }), O.inBox({ x: 10, y: 10, w: 21, h: 20 }, { x: 0, y: 0, w: 30, h: 30 })], [true, false]);
eq("화살표 - 한 걸음·큰 걸음·다른 키", [O.nudge("ArrowLeft", false, 1, 8), O.nudge("ArrowDown", true, 0.5, 5), O.nudge("a", false, 1, 8)], [[-1, 0], [0, 5], null]);
eq("크기 se - 오른쪽 아래로 늘림(왼쪽 위 고정)", R(O.resize(r0, "se", 40, 20)), [100, 50, 240, 120]);
eq("크기 nw - 왼쪽 위로 늘림(오른쪽 아래 고정)", R(O.resize(r0, "nw", -40, -20)), [60, 30, 240, 120]);
eq("크기 e · n - 한 변만", [R(O.resize(r0, "e", 30, 99)), R(O.resize(r0, "n", 99, -10))], [[100, 50, 230, 100], [100, 40, 200, 110]]);
eq("크기 w · s - 한 변만", [R(O.resize(r0, "w", 30, 0)), R(O.resize(r0, "s", 0, -30))], [[130, 50, 170, 100], [100, 50, 200, 70]]);
eq("최소 크기 - 그보다 작아지지 않고 고정점은 그대로", [R(O.resize(r0, "se", -500, -500, { min: 4 })), R(O.resize(r0, "nw", 500, 500, { min: 4 }))], [[100, 50, 4, 4], [296, 146, 4, 4]]);
eq("선(최소 0) - 높이 0 까지", R(O.resize({ x: 0, y: 0, w: 40, h: 0 }, "se", 10, 0, { min: 0 })), [0, 0, 50, 0]);
eq("비율 유지 - 모서리(더 많이 바뀐 쪽을 따른다)", [R(O.resize(r0, "se", 100, 0, { keep: true })), R(O.resize(r0, "se", 0, 50, { keep: true }))], [[100, 50, 300, 150], [100, 50, 300, 150]]);
eq("비율 유지 - nw 모서리는 오른쪽 아래 고정", R(O.resize(r0, "nw", -100, 0, { keep: true })), [0, 0, 300, 150]);
eq("비율 유지 - 변(e)은 세로 가운데를 지킨다", R(O.resize(r0, "e", 100, 0, { keep: true })), [100, 25, 300, 150]);
eq("비율 유지 + 최소", R(O.resize(r0, "se", -1000, -1000, { keep: true, min: 10 })), [100, 50, 20, 10]);
{ const g = O.guideSnap({ x: 97, y: 200, w: 50, h: 20 }, { x: [100, 300], y: [0, 400] }, 6);
  eq("안내선 - 왼쪽이 100 에 붙는다 · 세로는 붙을 선이 없다", [g.dx, g.gx, g.dy, g.gy], [3, 100, 0, null]); }
{ const g = O.guideSnap({ x: 250, y: 388, w: 96, h: 20 }, { x: [300], y: [400] }, 6);
  eq("안내선 - 가운데(298 → 300) · 가운데(398 → 400)", [g.dx, g.gx, g.dy, g.gy], [2, 300, 2, 400]); }
{ const g = O.guideSnap({ x: 0, y: 0, w: 10, h: 10 }, { x: [100] }, 6); eq("안내선 - 멀면 붙지 않는다", [g.dx, g.gx], [0, null]); }
// 선 · 화살표(bundle41 · opt.line) - Shift(keep) = 각도 유지: 가로선은 가로로 · 세로선은 세로로만 · 기운 선은 같은 각도로 길이만 · 선이 아니면 전과 같다
const L = (w, h) => ({ x: 10, y: 20, w, h });
eq("선 Shift - 가로선 160×0 을 (40,30) 끌면 200×0(각도 유지) · Shift 없이 200×30(자유)", [R(O.resize(L(160, 0), "se", 40, 30, { keep: true, line: true, min: 0 })), R(O.resize(L(160, 0), "se", 40, 30, { line: true, min: 0 }))], [[10, 20, 200, 0], [10, 20, 200, 30]]);
eq("선 Shift - 세로선 0×80 을 (20,30) 끌면 0×110", R(O.resize(L(0, 80), "se", 20, 30, { keep: true, line: true, min: 0 })), [10, 20, 0, 110]);
eq("선 Shift - 기운 선 120×60 을 (40,5) 끌면 160×80(같은 기울기 2:1)", R(O.resize(L(120, 60), "se", 40, 5, { keep: true, line: true, min: 0 })), [10, 20, 160, 80]);
eq("선이 아니면 전과 같다 - 사각형 160×80 Shift (40,0) → 200×100 · line 없이 keep 만 준 0 높이 상자는 비율 계산(전과 같음)", [R(O.resize(L(160, 80), "se", 40, 0, { keep: true })), R(O.resize(L(160, 80), "se", 40, 0, { keep: true, line: false }))], [[10, 20, 200, 100], [10, 20, 200, 100]]);
// 회전 각도(bundle44 · rotAngle - 페이지·시트 회전 손잡이의 한 기준): 가운데에서 본 마우스 방향 · 위쪽 = 0 · 시계 방향 · 0·90·180·270 의 ±3° 는 붙음 · Shift = 15° 단위
const at = (deg, r = 100) => [Math.cos((deg - 90) * Math.PI / 180) * r, Math.sin((deg - 90) * Math.PI / 180) * r];
eq("회전 각도 - 오른쪽 90 · 오른쪽 아래 대각 135 · 아래 180 · 왼쪽 270", [O.rotAngle(0, 0, 100, 0), O.rotAngle(0, 0, 100, 100), O.rotAngle(0, 0, 0, 100), O.rotAngle(0, 0, -100, 0)], [90, 135, 180, 270]);
eq("회전 각도 - 위쪽 근처(1°)는 0 · 87° → 90 붙음 · 86° 그대로 · 357° → 0 · 100° 그대로", [O.rotAngle(0, 0, ...at(1)), O.rotAngle(0, 0, ...at(87)), O.rotAngle(0, 0, ...at(86)), O.rotAngle(0, 0, ...at(357)), O.rotAngle(0, 0, ...at(100))], [0, 90, 86, 0, 100]);
eq("회전 각도 Shift - 100° → 105 · 7° → 0 · 353° → 0(360 은 0) · 352° → 345 · 45 그대로", [O.rotAngle(0, 0, ...at(100), true), O.rotAngle(0, 0, ...at(7), true), O.rotAngle(0, 0, ...at(353), true), O.rotAngle(0, 0, ...at(352), true), O.rotAngle(0, 0, ...at(45), true)], [105, 0, 0, 345, 45]);
eq("회전 각도 - 음수 좌표의 가운데(-50,-50)에서도 같다(오른쪽 90 · 대각 135)", [O.rotAngle(-50, -50, -40, -50), O.rotAngle(-50, -50, -40, -40)], [90, 135]);
// 정렬 · 같은 간격 분배(bundle106 · 6a809b6 - 슬라이드 정렬 메뉴가 쓰던 계산 그대로): 위치만 돌려주고 들어온 순서 그대로 · 가운데 · 분배는 Math.round
const X = (x, w) => ({ x, y: 0, w, h: 0 }), Y = (y, h) => ({ x: 0, y, w: 0, h }), xs = (ps) => ps.map((p) => p.x), ys = (ps) => ps.map((p) => p.y);
eq("둘러싼 상자 - 음수 · 서로 다른 크기", O.bounds([{ x: 10, y: 20, w: 30, h: 40 }, { x: -5, y: 50, w: 10, h: 5 }]), { x1: -5, y1: 20, x2: 40, y2: 60 });
{ const r = { x: 5, y: 6, w: 4, h: 2 }, bx = { x1: 0, y1: 0, x2: 20, y2: 10 };
  eq("정렬 - 왼쪽 · 오른쪽 · 위 · 아래(다른 축은 그대로)", ["l", "r", "t", "b"].map((k) => O.align([r], k, bx)[0]), [{ x: 0, y: 6 }, { x: 16, y: 6 }, { x: 5, y: 0 }, { x: 5, y: 8 }]); }
eq("정렬 가운데 반올림 - 3.5 → 4(가로 · 세로) · 음수 -5.5 → -5(Math.round)", [O.align([{ x: 9, y: 9, w: 3, h: 3 }], "c", { x1: 0, y1: 0, x2: 10, y2: 10 })[0].x, O.align([{ x: 9, y: 9, w: 3, h: 3 }], "m", { x1: 0, y1: 0, x2: 10, y2: 10 })[0].y,
  O.align([{ x: 0, y: 0, w: 2, h: 2 }], "c", { x1: -10, y1: 0, x2: 1, y2: 0 })[0].x], [4, 4, -5]);
eq("정렬 - 들어온 순서 그대로 · 모르는 방향은 그대로", [O.align([X(50, 10), X(0, 20)], "r", { x1: 0, y1: 0, x2: 100, y2: 0 }).map((p) => p.x), O.align([X(7, 1)], "z", { x1: 0, y1: 0, x2: 9, y2: 9 })[0]], [[90, 80], { x: 7, y: 0 }]);
eq("분배 - 양 끝 고정 · 사이 간격 같게 · 들어온 순서 그대로(뒤섞인 입력)", xs(O.distribute([X(100, 10), X(0, 20), X(47, 30)], "x")), [100, 0, 45]);
eq("분배 반올림 - 간격 5.5 → 가운데 15.5 → 16 · 끝 31 그대로", xs(O.distribute([X(0, 10), X(11, 10), X(31, 10)], "x")), [0, 16, 31]);
eq("분배 - 같은 좌표는 들어온 순서대로(안정 정렬)", xs(O.distribute([X(0, 10), X(0, 20), X(50, 10)], "x")), [0, 20, 50]);
eq("분배 - 2개 · 1개는 그대로(양 끝뿐)", [xs(O.distribute([X(40, 10), X(5, 10)], "x")), xs(O.distribute([X(9, 3)], "x"))], [[40, 5], [9]]);
eq("분배 세로 - y · h 로(가로 좌표는 그대로)", [ys(O.distribute([Y(0, 10), Y(100, 10), Y(30, 10)], "y")), xs(O.distribute([Y(0, 10), Y(100, 10), Y(30, 10)], "y"))], [[0, 100, 50], [0, 0, 0]]);
// 개체 키 → 명령(bundle110 · 241deed - 세 화면 같은 판정 · 자판 배열과 무관하게 e.code 도 · 해당 없으면 null)
{ const kc = (key, o) => O.keyCmd(Object.assign({ key, code: "", ctrlKey: false, metaKey: false, shiftKey: false, altKey: false }, o || {}));
  const C = { ctrlKey: true };
  eq("키 - Esc 고름 풀기 · Delete · Backspace 지움 · Ctrl+D · Cmd+D(대문자) 복제", [kc("Escape"), kc("Delete"), kc("Backspace"), kc("d", C), kc("D", { metaKey: true })],
     [{ cmd: "clear" }, { cmd: "remove" }, { cmd: "remove" }, { cmd: "duplicate" }, { cmd: "duplicate" }]);
  eq("키 - 순서 Ctrl+] 앞 · Ctrl+[ 뒤 · Ctrl+Alt+] 맨 앞 · Ctrl+Alt+[ 맨 뒤", [kc("]", C), kc("[", C), kc("]", { ctrlKey: true, altKey: true }), kc("[", { ctrlKey: true, altKey: true })],
     [{ cmd: "order", how: "fwd" }, { cmd: "order", how: "bwd" }, { cmd: "order", how: "front" }, { cmd: "order", how: "back" }]);
  eq("키 - 순서 자판 배열: key 가 달라도 e.code BracketRight · BracketLeft 면 순서", [kc("*", { ctrlKey: true, code: "BracketRight" }), kc("ü", { ctrlKey: true, altKey: true, code: "BracketLeft" })],
     [{ cmd: "order", how: "fwd" }, { cmd: "order", how: "back" }]);
  eq("키 - 순서 아님: Ctrl+Shift+] · Ctrl 없는 ] · Alt+] = null", [kc("}", { ctrlKey: true, shiftKey: true, code: "BracketRight" }), kc("]", { code: "BracketRight" }), kc("]", { altKey: true })], [null, null, null]);
  eq("키 - 화살표 4방향 · Shift = 큰 걸음", [kc("ArrowLeft"), kc("ArrowRight"), kc("ArrowUp"), kc("ArrowDown", { shiftKey: true })],
     [{ cmd: "nudge", key: "ArrowLeft", big: false }, { cmd: "nudge", key: "ArrowRight", big: false }, { cmd: "nudge", key: "ArrowUp", big: false }, { cmd: "nudge", key: "ArrowDown", big: true }]);
  eq("키 - Ctrl+화살표 · Alt+화살표 · Cmd+화살표 = null(화면이 따로)", [kc("ArrowLeft", C), kc("ArrowUp", { altKey: true }), kc("ArrowRight", { metaKey: true })], [null, null, null]);
  eq("키 - 그 밖의 키 = null(글자 · Ctrl+C · Enter · Tab · d 만)", [kc("a"), kc("c", C), kc("Enter"), kc("Tab"), kc("d")], [null, null, null, null, null]);
  // 모두 고르기(DR-P31 · 5a56ca9) - Ctrl+A · Cmd+A · 대문자 = all / Shift · Alt 가 섞이면 아님 · 복사 · 잘라내기 · 붙여넣기는 키가 아니라 copy · cut · paste 이벤트(여전히 null)
  eq("키 - Ctrl+A · Cmd+A · Ctrl+대문자 A = 모두 고르기", [kc("a", C), kc("a", { metaKey: true }), kc("A", C)], [{ cmd: "all" }, { cmd: "all" }, { cmd: "all" }]);
  eq("키 - Ctrl+Shift+A · Ctrl+Alt+A · A 만 = null", [kc("A", { ctrlKey: true, shiftKey: true }), kc("a", { ctrlKey: true, altKey: true }), kc("A")], [null, null, null]);
  eq("키 - Ctrl+C · Ctrl+X · Ctrl+V · Cmd+V = null(이벤트로 받음)", [kc("c", C), kc("x", C), kc("v", C), kc("v", { metaKey: true })], [null, null, null, null]); }
// 고르기 계산(bundle111 · 9d03883 - 공용 attach 누름 · 슬라이드 toggleSel · 고무줄이 같은 함수)
eq("pick 더하기 · 빼기(Shift · Ctrl) - 없으면 끝에 더함 · 있으면 뺌 · 빈 선택에 더함", [O.pick(["a"], "b", true), O.pick(["a", "b"], "a", true), O.pick([], "a", true)], [["a", "b"], ["b"], ["a"]]);
{ const s = ["a", "b"], t = ["a"], u = O.pick(t, "b", true);
  eq("pick 그냥 누름 - 안 고른 것 = 그것 하나 · 고른 것 = 같은 배열(=== · 여럿을 같이 끌 수 있게) / 더하기는 새 배열 · 원본 그대로", [O.pick(s, "c", false), O.pick(s, "b", false) === s, u !== t, t], [["c"], true, true, ["a"]]); }
{ const W = { x: 0, y: 0, w: 10, h: 5 };
  eq("marquee - 네 방향 어느 쪽으로 끌어도 같은 상자(왼쪽 위 · 양수 크기)", [O.marquee({ x: 0, y: 0 }, { x: 10, y: 5 }), O.marquee({ x: 10, y: 5 }, { x: 0, y: 0 }), O.marquee({ x: 10, y: 0 }, { x: 0, y: 5 }), O.marquee({ x: 0, y: 5 }, { x: 10, y: 0 })], [W, W, W, W]); }
{ const it = (id, x, y, w, h) => ({ id, rect: { x, y, w, h } }), items = [it("a", 10, 10, 20, 20), it("b", 25, 25, 30, 30), it("c", 40, 5, 5, 5)], box = { x: 0, y: 0, w: 50, h: 40 };
  eq("marqueePick - 완전히 든 것만(걸친 b 제외) · base 의 순서가 앞 · 이미 고른 것은 겹치지 않음 · inside = 상자 안 id", O.marqueePick(["c", "z"], items, box), { sel: ["c", "z", "a"], inside: ["a", "c"] });
  eq("marqueePick - 아무것도 안 들면 base 그대로 · inside 빈 배열", O.marqueePick(["z"], items, { x: 100, y: 100, w: 5, h: 5 }), { sel: ["z"], inside: [] }); }
// moveBy 의 place · anchor(bundle111 · 1ddddc8 - attach o.place 가 넘긴다 · 누른 개체의 자리를 격자에)
{ const P8 = (v) => O.snap(v, 8), A = { x: 13, y: 21 }, dd = (m) => [m.dx, m.dy];
  eq("moveBy place - 누른 개체(13,21)를 격자 8 에: (+10,+3) → x 24 · y 24 = (+11,+3)", dd(O.moveBy(10, 3, { place: P8, anchor: A })), [11, 3]);
  eq("moveBy place + Shift - 많이 움직인 축만 격자 · 잠근 축은 0: (+10,+3) → (+11,0) · (+2,+10) → (0,+11)", [dd(O.moveBy(10, 3, { shift: true, place: P8, anchor: A })), dd(O.moveBy(2, 10, { shift: true, place: P8, anchor: A }))], [[11, 0], [0, 11]]);
  eq("moveBy place free(Ctrl - 화면 place 가 반올림만) - 13.5 + 10.2 → 24 = +10.5 · y 그대로", dd(O.moveBy(10.2, 0, { place: Math.round, anchor: { x: 13.5, y: 21 } })), [10.5, 0]);
  eq("moveBy place 없음 · anchor 없음 - 이동량 그대로(전과 같음)", [O.moveBy(10, 3, {}), dd(O.moveBy(10, 3, { place: P8 })), dd(O.moveBy(10, 3, { anchor: A }))], [{ dx: 10, dy: 3, lines: null }, [10, 3], [10, 3]]); }
// 크기 조절 변 맞춤(bundle112 · 5046603 - 슬라이드 onMove 의 크기 계산을 공용 resizeEdges 로 · 계산 그대로)
{ const P8 = (v) => O.snap(v, 8), s = { x: 13, y: 21, w: 100, h: 50 }, b = { x: 0, y: 0, w: 100, h: 50 };
  eq("resizeEdges 격자 변 - e (+10) → 오른쪽 변 123 → 120 · nw (-5,-5) → 왼쪽 위 (8,16) · place 없으면 그대로 (+10)",
     [O.resizeEdges(s, "e", 10, 0, { place: P8, min: 4 }), O.resizeEdges(s, "nw", -5, -5, { place: P8, min: 4 }), O.resizeEdges(s, "e", 10, 0, { min: 4 })],
     [{ x: 13, y: 21, w: 107, h: 50 }, { x: 8, y: 16, w: 105, h: 55 }, { x: 13, y: 21, w: 110, h: 50 }]);
  // 그림 모서리 비율 = 더 많이 끈 쪽(사용자 결정 2026-12-07 · c961a07 - by 옵션 없앰 · 시트 · 페이지와 같다) - 세로로 더 끌면 높이 기준(옛 너비 기준이면 104×52)
  eq("resizeEdges 그림(keep · 모서리) - se (+20,0) → 120×60 · se (+4,+30) 세로로 더 → 160×80(높이 기준) · ne 는 아래 변 고정(y -10) · 변 e(keep 없음 - 부르는 쪽이 모서리에서만 keep) · Shift 면 자유",
     [O.resizeEdges(b, "se", 20, 0, { keep: true, min: 4 }), O.resizeEdges(b, "se", 4, 30, { keep: true, min: 4 }), O.resizeEdges(b, "ne", 20, 7, { keep: true, min: 4 }), O.resizeEdges(b, "e", 20, 9, { keep: false, min: 4 }), O.resizeEdges(b, "se", 20, 5, { keep: false, min: 4 })],
     [{ x: 0, y: 0, w: 120, h: 60 }, { x: 0, y: 0, w: 160, h: 80 }, { x: 0, y: -10, w: 120, h: 60 }, { x: 0, y: 0, w: 120, h: 50 }, { x: 0, y: 0, w: 120, h: 55 }]);
  eq("resizeEdges 도형 Shift(keep · by 없음) - resize 의 비율 유지와 같다(se +100 → 300×150) · 격자 place 는 비율 계산이 덮는다",
     [O.resizeEdges(r0, "se", 100, 0, { keep: true, min: 4 }), O.resizeEdges(r0, "se", 100, 0, { keep: true, place: P8, min: 4 })], [{ x: 100, y: 50, w: 300, h: 150 }, { x: 100, y: 50, w: 300, h: 150 }]);
  { const R4 = (r) => ({ x: Math.round(Math.min(r.x, r.x + r.w - 4)), y: Math.round(Math.min(r.y, r.y + r.h - 4)), w: Math.round(Math.max(4, r.w)), h: Math.round(Math.max(4, r.h)) });
    eq("resizeEdges 돌린 요소(rot 90 · 30) - resizeRot 결과를 반올림한 것과 같고 격자 place 는 쓰지 않는다 · 그림 모서리는 keep",
       [O.resizeEdges(s, "se", 30, 10, { rot: 90, place: P8, min: 4 }), O.resizeEdges(s, "e", 17, 3, { rot: 30, min: 4 }), O.resizeEdges(b, "se", 30, 10, { rot: 90, keep: true, min: 4 })],
       [R4(O.resizeRot(s, "se", 30, 10, 90, { keep: false, min: 4 })), R4(O.resizeRot(s, "e", 17, 3, 30, { keep: false, min: 4 })), R4(O.resizeRot(b, "se", 30, 10, 90, { keep: true, min: 4 }))]); }
  eq("resizeEdges 최소 4 - se 로 크게 줄이면 4×4(왼쪽 위 기준이 아니라 끈 쪽으로 · 옛 식 그대로) · nw 로 줄이면 오른쪽 아래 고정 · min 없으면 1",
     [O.resizeEdges({ x: 10, y: 10, w: 20, h: 20 }, "se", -100, -100, { min: 4 }), O.resizeEdges({ x: 10, y: 10, w: 20, h: 20 }, "nw", 100, 100, { min: 4 }), O.resizeEdges({ x: 10, y: 10, w: 20, h: 20 }, "e", -100, 0)],
     [{ x: -74, y: -74, w: 4, h: 4 }, { x: 26, y: 26, w: 4, h: 4 }, { x: -71, y: 10, w: 1, h: 20 }]);
  // 끈 변 격자 맞춤(c961a07 snapEdges - 시트 · 페이지 attach 크기 조절 · 반대쪽 변은 그대로 · 축 이름을 place 에 넘김 · 좌표 공간 어긋남 off 는 부르는 쪽)
  eq("snapEdges - se 오른쪽 113 → 112 · 아래 71 → 72 · nw 왼쪽 13 → 16 · 위 21 → 24(오른쪽 아래 고정) · e 는 오른쪽만",
     [O.snapEdges(s, "se", P8, 1), O.snapEdges(s, "nw", P8, 1), O.snapEdges(s, "e", P8, 1)],
     [{ x: 13, y: 21, w: 99, h: 51 }, { x: 16, y: 24, w: 97, h: 47 }, { x: 13, y: 21, w: 99, h: 50 }]);
  eq("snapEdges 최소 - 맞춘 변이 반대쪽을 넘으면 min 만큼 띄움(nw 3×3 → 2×2) · place 가 축(x/y)을 받는다(x 만 0 으로 → 너비 min 4) · 좌표 공간 어긋남(+2,+3)을 더해 맞추고 뺌",
     [O.snapEdges({ x: 13, y: 21, w: 3, h: 3 }, "nw", P8, 2), O.snapEdges({ x: 10, y: 10, w: 20, h: 20 }, "se", (v, ax) => (ax === "x" ? 0 : v), 4),
      O.snapEdges(s, "se", (v, ax) => P8(v + (ax === "x" ? 2 : 3)) - (ax === "x" ? 2 : 3), 1)],
     [{ x: 14, y: 22, w: 2, h: 2 }, { x: 10, y: 10, w: 4, h: 20 }, { x: 13, y: 21, w: 97, h: 48 }]); }

// 원래 크기(naturalSize - PG-133 ⑩ 247a066 · 원본 = 개발 세션 ns12_nat.js · 옛 시트 계산 대조는 뺌 · max 무작위는 5천(시드 12345))
{
  const N = O.naturalSize, fs = require("fs"), dir = path.join(__dirname, "..");
  eq("원래 크기 - 자르기 없음 · 0들 · 배열 · 객체", [N(800, 600, null), N(800, 600, [0, 0, 0, 0]), N(800, 600, [0.1, 0.2, 0.15, 0]), N(800, 600, { l: 0.1, t: 0.2, r: 0.15, b: 0 })],
     [{ w: 800, h: 600 }, { w: 800, h: 600 }, { w: 600, h: 480 }, { w: 600, h: 480 }]);
  eq("원래 크기 - 자르기 최소 0.05 · 최소 1px", [N(1000, 1000, [0.9, 0, 0.9, 0]), N(3, 3, [0.95, 0, 0, 0])], [{ w: 50, h: 1000 }, { w: 1, h: 3 }]);
  eq("원래 크기 - mm 변환 · digits 2 · digits 0", [N(96, 192, null, { unit: "mm" }), N(100, 50, null, { unit: "mm", digits: 2 }), N(100, 50, null, { unit: "mm", digits: 0 })],
     [{ w: 25.4, h: 50.8 }, { w: 26.46, h: 13.23 }, { w: 26, h: 13 }]);
  eq("원래 크기 - max 안 · 가로 초과 · 세로 초과 · 둘 다 · mm", [N(800, 600, null, { max: { w: 1280, h: 720 } }), N(2560, 720, null, { max: { w: 1280, h: 720 } }), N(400, 1440, null, { max: { w: 1280, h: 720 } }),
     N(3000, 2000, null, { max: { w: 1280, h: 720 } }), N(1920, 1080, null, { unit: "mm", max: { w: 170, h: 247 } })],
     [{ w: 800, h: 600 }, { w: 1280, h: 360 }, { w: 200, h: 720 }, { w: 1080, h: 720 }, { w: 170, h: 95.6 }]);
  eq("원래 크기 - 잘못된 값 = null(0 · NaN · 문자 · undefined · 음수)", [N(0, 100, null), N(NaN, 100, null), N("abc", 100, null), N(undefined, undefined, null), N(-5, 100, null)], [null, null, null, null, null]);
  let seed = 12345; const rnd = () => (seed = (seed * 1103515245 + 12345) % 2147483648) / 2147483648;
  const pickCrop = () => { const k = rnd(); if (k < 0.2) return undefined; if (k < 0.3) return [0, 0, 0, 0]; if (k < 0.35) return [-0.1, 0, 0, 0]; if (k < 0.4) return [1.2, 0.5, "0.3", null]; return [0, 1, 2, 3].map(() => (rnd() < 0.4 ? 0 : Math.round(rnd() * 1000) / 1000)); };
  const bad = [];
  for (let i = 0; i < 5000 && bad.length < 3; i++) {
    const mm = rnd() < 0.5, nw = 1 + Math.floor(rnd() * 8000), nh = 1 + Math.floor(rnd() * 8000), crop = pickCrop();
    const max = mm ? { w: 50 + Math.round(rnd() * 2000) / 10, h: 50 + Math.round(rnd() * 2500) / 10 } : { w: 100 + Math.floor(rnd() * 1800), h: 100 + Math.floor(rnd() * 1000) };
    const opts = mm ? { unit: "mm", digits: 1, max } : { max }, r = N(nw, nh, crop, opts), base = N(nw, nh, crop, mm ? { unit: "mm", digits: 6 } : {});
    const u = mm ? 0.05 : 0.5, fit = base.w > max.w || base.h > max.h, tolW = (base.w / base.h) * ((2 * u) / r.h) + (2 * u) / r.h;
    const inBox = r.w <= max.w + 1e-9 && r.h <= max.h + 1e-9;
    const ratio = !fit ? (mm ? Math.abs(r.w - base.w) <= u + 1e-6 && Math.abs(r.h - base.h) <= u + 1e-6 : r.w === base.w && r.h === base.h)
      : Math.abs(r.w / r.h - base.w / base.h) <= tolW + 1e-9 || (r.w <= 2 * u + 1e-9 || r.h <= 2 * u + 1e-9);
    if (!inBox || !ratio) bad.push([nw, nh, crop, opts, r, base]);
  }
  eq("원래 크기 - max 무작위 5천: max 안 · 줄였으면 비율이 반올림 범위 안 · 아니면 그대로", bad, []);
  function extract(src, name) {
    const i = src.indexOf(`function ${name}(`); if (i < 0) throw new Error(name + " 없음");
    let k = src.indexOf("{", i), depth = 0;
    for (let j = k; j < src.length; j++) { if (src[j] === "{") depth++; else if (src[j] === "}" && --depth === 0) return src.slice(i, j + 1); }
    throw new Error(name + " 끝 없음");
  }
  {  // 페이지 objNatural(page.js 원문에서 뽑아 대역으로)
    const fn = extract(fs.readFileSync(path.join(dir, "page.js"), "utf8"), "objNatural");
    const mk = (o, nat, crop) => {
      const S = { box: { cw: 170, ch: 247 }, deck: { objects: [o] } }, toasts = [], snaps = [];
      const im = { tagName: "IMG", naturalWidth: nat[0], naturalHeight: nat[1] }, el = crop ? { tagName: "SPAN", querySelector: (s) => (s === "img" ? im : null) } : im;
      const objEls = new Map([[o.id, el]]), objAt = (id) => S.deck.objects.find((x) => x.id === id);
      const changeObj = (id, f) => { snaps.push("format"); S.deck.objects = S.deck.objects.map((x) => (x.id === id ? f({ ...x }) : x)); };
      const run = new Function("S", "objEls", "objAt", "changeObj", "toast", "NexaObjects", fn + "; return objNatural;")(S, objEls, objAt, changeObj, (t) => toasts.push(t), O);
      return { S, toasts, snaps, run };
    };
    const o1 = { id: "o1", type: "image", src: "a.png", anchor: "p1", rel: "page", x: 30, y: 40, w: 10, h: 10, rot: 15, crop: null, border: { c: "#f00" } };
    let t = mk({ ...o1 }, [960, 480]); t.run("o1"); const r1 = t.S.deck.objects[0];
    eq("원래 크기 - 페이지 254×127mm → 쪽 본문 너비 170 으로 · 다른 키 그대로 · 실행 취소 한 단계", [[r1.w, r1.h], { ...r1, w: 0, h: 0 }, t.snaps.length], [[170, 85], { ...o1, w: 0, h: 0 }, 1]);
    t = mk({ ...o1, crop: [0.25, 0, 0.25, 0.5] }, [384, 384], true); t.run("o1"); eq("원래 크기 - 페이지 자르기(래퍼 안 img)", [t.S.deck.objects[0].w, t.S.deck.objects[0].h], [50.8, 50.8]);
    t = mk({ ...o1 }, [0, 0]); t.run("o1"); eq("원래 크기 - 페이지 그림 안 실림 = 그대로 + 알림", [t.S.deck.objects[0].w, t.toasts.length, t.snaps.length], [10, 1, 0]);
    t = mk({ ...o1, w: 25.4, h: 12.7 }, [96, 48]); t.run("o1"); eq("원래 크기 - 페이지 이미 원래 크기 = 기록 없음 + 알림", [t.snaps.length, t.toasts.length], [0, 1]);
    t = mk({ ...o1, type: "shape" }, [96, 48]); t.run("o1"); eq("원래 크기 - 페이지 도형 = 무시", [t.snaps.length, t.S.deck.objects[0].w], [0, 10]);
  }
  {  // 슬라이드 imageNatural(studio.js 원문에서 뽑아 대역으로)
    const fn = extract(fs.readFileSync(path.join(dir, "studio.js"), "utf8"), "imageNatural");
    const mk = (nat) => {
      const toasts = [], log = [], im = { naturalWidth: nat[0], naturalHeight: nat[1] }, node = { querySelector: (s) => (s === "img.rs-img" ? im : null) };
      const $ = (sel) => (/data-id="e1"/.test(sel) ? node : null);
      const run = new Function("$", "CSS", "SW", "SH", "NexaObjects", "toast", "snapshot", "afterChange", fn + "; return imageNatural;")($, { escape: (s) => s }, 1280, 720, O, (t) => toasts.push(t), () => log.push("snap"), () => log.push("after"));
      return { run, toasts, log };
    };
    const e0 = { id: "e1", type: "image", x: 100, y: 50, w: 200, h: 100, src: "a.png", rot: 10, crop: [0.1, 0, 0.1, 0], border: { c: "#000" } };
    let t = mk([500, 300]), e = { ...e0 }; t.run(e);
    eq("원래 크기 - 슬라이드 자르기 w·h · 다른 키 그대로 · 한 단계", [[e.w, e.h], { ...e, w: 0, h: 0 }, t.log], [[400, 300], { ...e0, w: 0, h: 0 }, ["snap", "after"]]);
    t = mk([2560, 2160]); e = { ...e0, crop: undefined }; t.run(e); eq("원래 크기 - 슬라이드 크기(1280×720) 안으로 줄이기", [e.w, e.h], [853, 720]);
    t = mk([0, 0]); e = { ...e0 }; t.run(e); eq("원래 크기 - 슬라이드 그림 안 실림 = 그대로 + 알림", [e.w, t.log.length, t.toasts.length], [200, 0, 1]);
    t = mk([500, 300]); e = { ...e0, locked: true }; t.run(e); eq("원래 크기 - 슬라이드 잠김 = 무시", [e.w, t.log.length], [200, 0]);
  }
}

// 선 끝점(PG-112) - 모형 {x, y, w, h, flip}: 시작 = 왼쪽 끝 · 끝 = 오른쪽 끝
{
  const L = { x: 10, y: 20, w: 30, h: 40 }, F = { ...L, flip: true };
  eq("끝점 - 보통 선", O.lineEnds(L), { x1: 10, y1: 20, x2: 40, y2: 60 });
  eq("끝점 - 뒤집힌 선(왼쪽 아래 → 오른쪽 위)", O.lineEnds(F), { x1: 10, y1: 60, x2: 40, y2: 20 });
  eq("끝점 → 상자 왕복", [O.lineRect(10, 20, 40, 60), O.lineRect(10, 60, 40, 20)], [{ x: 10, y: 20, w: 30, h: 40, flip: false, swap: false }, { x: 10, y: 20, w: 30, h: 40, flip: true, swap: false }]);
  eq("끝이 시작의 왼쪽 = 두 끝 바꿈", O.lineRect(40, 60, 10, 20), { x: 10, y: 20, w: 30, h: 40, flip: false, swap: true });
  eq("세로선 - 위가 시작", [O.lineRect(5, 50, 5, 10), O.lineRect(5, 10, 5, 50)], [{ x: 5, y: 10, w: 0, h: 40, flip: false, swap: true }, { x: 5, y: 10, w: 0, h: 40, flip: false, swap: false }]);
  eq("끝(p2) 끌기 = 시작은 제자리", O.moveEnd(L, "p2", 10, 5), { x: 10, y: 20, w: 40, h: 45, flip: false, swap: false });
  eq("시작(p1) 끌기 = 끝은 제자리", O.moveEnd(L, "p1", -10, 5), { x: 0, y: 25, w: 40, h: 35, flip: false, swap: false });
  eq("끝을 시작 위로 = 뒤집힘", O.moveEnd(L, "p2", 0, -60), { x: 10, y: 0, w: 30, h: 20, flip: true, swap: false });
  eq("끝을 시작 왼쪽으로 = 두 끝 바꿈 + 뒤집힘", O.moveEnd(L, "p2", -50, 0), { x: -10, y: 20, w: 20, h: 40, flip: true, swap: true });
  eq("뒤집힌 선의 시작 끌기", O.moveEnd(F, "p1", 0, -40), { x: 10, y: 20, w: 30, h: 0, flip: false, swap: false });
  eq("격자 - 끈 끝만 맞춤", O.moveEnd(L, "p2", 3, 3, { place: (v) => Math.round(v / 8) * 8 }), { x: 10, y: 20, w: 30, h: 44, flip: false, swap: false });
  eq("Shift = 15° 단위(가로로 잠김)", O.moveEnd({ x: 0, y: 0, w: 100, h: 0 }, "p2", 0, 5, { shift: true }), { x: 0, y: 0, w: 100.125, h: 0, flip: false, swap: false });
  eq("Shift = 45°", (() => { const r = O.moveEnd({ x: 0, y: 0, w: 100, h: 0 }, "p2", 0, 98, { shift: true }); return [Math.abs(r.w - r.h) < 0.01, r.flip, r.swap]; })(), [true, false, false]);
  eq("화살 머리 - 두 끝이 바뀌면 따라 옮김", [undefined, "end", "start", "both", "none"].map(O.headSwap), ["start", "start", "end", "both", "none"]);
}
eq("손잡이 8방향", O.HANDLES.length, 8);
{ // F23 보완 - 붙인 뒤 덧붙임 알림(차트를 그림으로 · 그림 못 가져옴 · 시트 연결 끊음)은 받는 화면의 결과 토스트를 덮지 않게 까닭 알림의 뒤따르는 줄(NexaClip.notice · 매번 새 열쇠)로 · 길이 없으면 바로 토스트
  const keys = [], toasts = [], tf = (m) => toasts.push(m);
  global.NexaClip = { notice: (k, m) => { keys.push([k, m]); return true; } };
  const a1 = O.afterSay("차트 1개는 그림으로 붙였습니다", tf), a2 = O.afterSay("차트 1개는 그림으로 붙였습니다", tf), a3 = O.afterSay("", tf);
  delete global.NexaClip;
  const a4 = O.afterSay("그림 1개는 가져오지 못했습니다", tf);
  eq("F23 afterSay - 뒤따르는 알림(매번 새 열쇠 · 토스트 안 덮음) · 빈 글 무시 · NexaClip 없으면 바로 토스트", [a1, a2, a3, a4, keys.length, keys[0][0] !== keys[1][0], toasts], [true, true, false, true, 2, true, ["그림 1개는 가져오지 못했습니다"]]);
}
// 개체 글 그 자리 편집(PG-129 - 시트 도형 글) - 열쇠 표 · 넣을지 판정
{
  const K = (o, multi) => O.textKey({ key: "x", ctrlKey: false, metaKey: false, altKey: false, shiftKey: false, isComposing: false, keyCode: 0, ...o }, multi);
  eq("textKey 여러 줄 - Enter 줄바꿈 · Shift+Enter 줄바꿈 · Ctrl/Cmd+Enter 넣기 · Esc 넣기(슬라이드 · 페이지와 같음) · 다른 키 null",
    [K({ key: "Enter" }, true), K({ key: "Enter", shiftKey: true }, true), K({ key: "Enter", ctrlKey: true }, true), K({ key: "Enter", metaKey: true }, true), K({ key: "Escape" }, true), K({ key: "a" }, true), K({ key: "Delete" }, true), K({ key: "ArrowLeft" }, true)],
    ["newline", "newline", "commit", "commit", "commit", null, null, null]);
  eq("textKey 한 줄 - Enter 넣기 · Alt+Enter · Ctrl+Esc 는 받지 않음", [K({ key: "Enter" }, false), K({ key: "Enter", altKey: true }, false), K({ key: "Escape", ctrlKey: true }, false)], ["commit", null, null]);
  eq("textKey 한글 조합 중 - Enter · Esc · Ctrl+Enter 모두 null(조합만 끝낸다) · keyCode 229 도", [K({ key: "Enter", isComposing: true }, true), K({ key: "Escape", isComposing: true }, true), K({ key: "Enter", ctrlKey: true, isComposing: true }, true), K({ key: "Enter", keyCode: 229 }, false), O.textKey(null, true)], [null, null, null, null, null]);
  eq("textResult - 같으면 same(헛저장 없음) · 바뀌면 값 · 공백만 = 지움 · \\r 정리 · 없던 글에 빈 글 = same",
    [O.textResult("글 상자", "글 상자"), O.textResult("글 상자", "새 글"), O.textResult("글 상자", "  \n"), O.textResult(undefined, ""), O.textResult(undefined, "   "), O.textResult("가\n나", "가\r\n나"), O.textResult("가", "가 "), O.textResult(null, "첫 글")],
    [{ same: true, value: "글 상자" }, { same: false, value: "새 글" }, { same: false, value: null }, { same: true, value: null }, { same: true, value: null }, { same: true, value: "가\n나" }, { same: false, value: "가 " }, { same: false, value: "첫 글" }]);
}
console.log(`RESULT ${fail ? "FAIL" : "PASS"} ${n - fail}/${n}`);
process.exit(fail ? 1 : 0);
