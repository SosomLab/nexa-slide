// 돌린 그림의 글 비켜 가기(PG-129) - page-render.js 의 rotBox(외접 상자) · wrapBox(Word 와 같은 둘러싸기 상자) · floatOf(옆으로 흐름) · floatX(단 끝 맞춤 자리) · reserveOf(위아래)
//   Word 규칙(Word 16.0 대조): 45° ≤ r < 135° · 225° ≤ r < 315° 는 레이아웃 상자를 h×w 로 바꿔 잡고, 글은 레이아웃 상자 + effectExtent(외접이 넘친 몫) = max(레이아웃, 외접) 을 비켜 간다
//   node studio/tests/page_rotwrap_check.js - 서버 · DOM · 자식 프로세스 없음
require("../nexa-text.js"); require("../page-render.js");
const P = globalThis.NexaPage;
let fails = 0, n = 0;
const J = JSON.stringify;
function eq(name, got, want) { n++; if (J(got) !== J(want)) { fails++; console.log(`FAIL ${name}\n     기대 ${J(want)}\n     실제 ${J(got)}`); } }
const r2 = (v) => Math.round(v * 100) / 100;
const box = (w, h, rot) => { const b = P.rotBox(w, h, rot); return [r2(b.w), r2(b.h), b.dx, b.dy]; };

// 1. 외접 상자 = 가로 |w·cos| + |h·sin| · 세로 |w·sin| + |h·cos| · dx · dy = 한쪽으로 넓어진 길이(0.01 반올림)
eq("rotBox 0° · 360° · 없음 · 글자 rot - 그대로 · dx dy 0", [box(30, 20, 0), box(30, 20, 360), box(30, 20, undefined), box(30, 20, "30")], [[30, 20, 0, 0], [30, 20, 0, 0], [30, 20, 0, 0], [30, 20, 0, 0]]);
eq("rotBox 180° · -180° - 그대로(부동소수 sin π 찌꺼기는 반올림으로 0)", [box(30, 20, 180), box(30, 20, -180)], [[30, 20, 0, 0], [30, 20, 0, 0]]);
eq("rotBox 90° · 270° · -90° - 가로 세로 맞바꿈 · dx -5 · dy +5", [box(30, 20, 90), box(30, 20, 270), box(30, 20, -90)], [[20, 30, -5, 5], [20, 30, -5, 5], [20, 30, -5, 5]]);
eq("rotBox 45° 정사각형 20 - 20√2 = 28.28 · dx dy 4.14", box(20, 20, 45), [28.28, 28.28, 4.14, 4.14]);
eq("rotBox 30° 가로로 긴 40×10 - 가로 39.64 · 세로 28.66", box(40, 10, 30), [39.64, 28.66, -0.18, 9.33]);
eq("rotBox 30° 세로로 긴 10×40 - 가로 28.66 · 세로 39.64", box(10, 40, 30), [28.66, 39.64, 9.33, -0.18]);
eq("rotBox 45° 가로로 긴 100×10 - 외접 상자가 원래보다 좁다(dx 음수)", box(100, 10, 45), [77.78, 77.78, -11.11, 33.89]);
eq("rotBox 정사각형 90° - 그대로", box(20, 20, 90), [20, 20, 0, 0]);

// 2. 옆으로 흐름 - 0° 는 기존 값(w + 3 · h + 1.5 · y)과 같다(page_render_check 의 FD 그대로 + rot 0 · 180 · 360)
const img = (id, anchor, extra) => ({ id, type: "image", src: "a.png", anchor, rel: "para", wrap: "square", ...extra });
const FD = { objects: [img("g1", "p1", { y: 4, w: 30, h: 20 }), img("g2", "p2", { side: "right", y: -5, w: 10, h: 10 }), img("g3", "p3", { y: 4, w: 30, h: 20, rot: 0 }),
  img("g4", "p4", { y: 4, w: 30, h: 20, rot: 180 }), img("g5", "p5", { y: 4, w: 30, h: 20, rot: 360 }), img("g6", "p6", { y: 2.35, w: 33.333, h: 17.77, rot: 180 })] };
eq("floatOf 0° · 180° · 360° = 기존 식(w + 3 · h + 1.5 · max(0, y)) 그대로", ["p1", "p2", "p3", "p4", "p5", "p6"].map((id) => P.floatOf(FD, id)),
  [{ side: "left", w: 33, h: 21.5, y: 4 }, { side: "right", w: 13, h: 11.5, y: 0 }, { side: "left", w: 33, h: 21.5, y: 4 }, { side: "left", w: 33, h: 21.5, y: 4 }, { side: "left", w: 33, h: 21.5, y: 4 },
    { side: "left", w: 33.333 + 3, h: 17.77 + 1.5, y: 2.35 }]);
const fr = (o) => { const f = P.floatOf({ objects: [img("g", "p", o)] }, "p"); return f && { side: f.side, w: r2(f.w), h: r2(f.h), y: r2(f.y) }; };
// 30° 40×10 y 12: 외접 가로 39.64 < 레이아웃 40 → 둘러싸기 가로 40(dx 0) → 너비 40 + 3 · dy 9.33 → 위 12 - 9.33 = 2.67 · 높이 = 외접 세로 28.66 + 1.5(반올림 차 0.01 안)
eq("floatOf 30° 가로로 긴 40×10 y12 - 너비 43 · 위 2.67 · 높이 = 외접 세로 + 1.5", fr({ y: 12, w: 40, h: 10, rot: 30 }), { side: "left", w: 43, h: 30.16, y: 2.67 });
// 위로 넘친 몫이 문단 위 끝을 넘으면 0 에서 시작(높이 = y + h + dy + 1.5)
eq("floatOf 30° 40×10 y0 - 둘러싸기 상자가 문단 위로 9.33 넘쳐 그림을 9.33 내림(PG-196 floatY) → 위 0 · 높이 = 9.33 + 10 + 9.33 + 1.5", fr({ y: 0, w: 40, h: 10, rot: 30 }), { side: "left", w: 43, h: 30.16, y: 0 });
eq("floatOf 90° 오른쪽 30×20 y10 - 너비 = 둘러싸기 20 + 3 · 위 5 · 높이 30 + 1.5", fr({ side: "right", y: 10, w: 30, h: 20, rot: 90 }), { side: "right", w: 23, h: 31.5, y: 5 });
eq("floatOf 45° 정사각형 20 y10 - 너비 28.28 + 3 · 위 5.86 · 높이 29.78", fr({ y: 10, w: 20, h: 20, rot: 45 }), { side: "left", w: 31.28, h: 29.78, y: 5.86 });
eq("floatOf 30° 세로로 긴 10×40 y5 - 세로는 레이아웃 40(외접 39.64 보다 큼 · dy 0 → 위 5) · 너비 28.66 + 3", fr({ y: 5, w: 10, h: 40, rot: 30 }), { side: "left", w: 31.66, h: 41.5, y: 5 });
eq("floatOf 270° = 90° 와 같다", fr({ side: "right", y: 10, w: 30, h: 20, rot: 270 }), fr({ side: "right", y: 10, w: 30, h: 20, rot: 90 }));
eq("floatOf 도형(그림 아님)은 회전과 무관하게 null", P.floatOf({ objects: [{ id: "s", type: "shape", anchor: "p", rel: "para", wrap: "square", w: 30, h: 20, rot: 30 }] }, "p"), null);

// 3. 위아래 - 0° 는 기존 값(max(0, y) + h + 1.5 · 0.1 반올림)
const tb = (o) => P.reserveOf({ objects: [{ id: "g", type: "image", src: "a.png", anchor: "p", rel: "para", wrap: "topbottom", ...o }] }, "p");
eq("reserveOf 0° · 180° · 360° · rot 없음 · w 없음 = 기존(y + h + 1.5)", [tb({ y: 5, w: 30, h: 20 }), tb({ y: 5, w: 30, h: 20, rot: 0 }), tb({ y: 5, w: 30, h: 20, rot: 180 }), tb({ y: 5, w: 30, h: 20, rot: 360 }), tb({ y: -8, h: 10 }), tb({ y: 0, h: 30 })],
  [26.5, 26.5, 26.5, 26.5, 11.5, 31.5]);
eq("reserveOf 90° 30×20 y5 - 아래 끝 5 + 20 + 5 + 1.5 = 31.5", tb({ y: 5, w: 30, h: 20, rot: 90 }), 31.5);
eq("reserveOf 30° 40×10 y0 - 내림 9.33 + 10 + 9.33 + 1.5 = 30.2 (PG-196 floatY)", tb({ y: 0, w: 40, h: 10, rot: 30 }), 30.2);
eq("reserveOf 30° 세로로 긴 10×40 y0 - 레이아웃 40 이 외접 39.64 보다 커 그대로 0 + 40 + 1.5 = 41.5", tb({ y: 0, w: 10, h: 40, rot: 30 }), 41.5);
eq("reserveOf 45° 가로로 긴 100×10 - Word 는 h×w(10×100)로 잡아 세로 100 → 위로 넘칠 45 를 내리고 아래로 45 더(외접 77.78 이 아니라) = 45 + 10 + 45 + 1.5", tb({ y: 0, w: 100, h: 10, rot: 45 }), 101.5);
eq("reserveOf 90° 30×15 · 270° · 45° · 135° (y0 - 내림 7.5 · 7.5 · 8.41 · 8.41 포함) - 31.5 · 31.5 · 33.3 · 33.3", [90, 270, 45, 135].map((r) => tb({ y: 0, w: 30, h: 15, rot: r })), [31.5, 31.5, 33.3, 33.3]);
eq("reserveOf 90° 30×15 y 7.5 이상이면 내리지 않음 - 7.5 + 15 + 7.5 + 1.5 = 31.5 · y 20 → 44", [tb({ y: 7.5, w: 30, h: 15, rot: 90 }), tb({ y: 20, w: 30, h: 15, rot: 90 })], [31.5, 44]);

// 4. wrapBox - Word 의 둘러싸기 상자(레이아웃 상자 + effectExtent) · 0° · 180° 는 그대로 · 90° 의 배수는 외접 = 레이아웃
const wb = (w, h, rot) => { const b = P.wrapBox(w, h, rot); return [r2(b.w), r2(b.h), b.dx, b.dy]; };
eq("wrapBox 0° · 180° · 360° · 없음 - 그대로", [wb(30, 15, 0), wb(30, 15, 180), wb(30, 15, 360), wb(30, 15, undefined)], [[30, 15, 0, 0], [30, 15, 0, 0], [30, 15, 0, 0], [30, 15, 0, 0]]);
eq("wrapBox 넓은 30×15 - 90° · 270° · -90° 는 15×30(맞바꿈)", [wb(30, 15, 90), wb(30, 15, 270), wb(30, 15, -90)], [[15, 30, -7.5, 7.5], [15, 30, -7.5, 7.5], [15, 30, -7.5, 7.5]]);
eq("wrapBox 세로로 긴 15×30 - 90° · 270° 는 30×15", [wb(15, 30, 90), wb(15, 30, 270)], [[30, 15, 7.5, -7.5], [30, 15, 7.5, -7.5]]);
eq("wrapBox 30×15 - 45° · 135° · 225° · 315° · -45° 는 외접 31.82 정사각형(경계 양쪽 다 외접이 더 큼)", [45, 135, 225, 315, -45].map((r) => wb(30, 15, r)), Array(5).fill([31.82, 31.82, 0.91, 8.41]));
eq("wrapBox 30×15 30° · 60° - 외접 33.48×28 · 28×33.48", [wb(30, 15, 30), wb(30, 15, 60)], [[33.48, 28, 1.74, 6.5], [28, 33.48, -1, 9.24]]);
eq("wrapBox 15×30 45° - 31.82 정사각형(dx 8.41 · dy 0.91)", wb(15, 30, 45), [31.82, 31.82, 8.41, 0.91]);
eq("wrapBox 100×10 - 44.9° 는 레이아웃 100×10 · 45° 는 10×100(Word 경계 45 ≤ r)", [wb(100, 10, 44.9), wb(100, 10, 45)], [[100, 77.68, 0, 33.84], [77.78, 100, -11.11, 45]]);
eq("wrapBox 100×10 - 134.9° 는 10×100 · 135° 는 100×10(경계 r < 135)", [wb(100, 10, 134.9), wb(100, 10, 135)], [[77.68, 100, -11.16, 45], [100, 77.78, 0, 33.89]]);

// 5. floatX - 옆으로 흐름 그림을 단 끝에서 안쪽으로 그릴 길이 = wrapBox dx(Word 는 둘러싸기 상자를 단 끝에 붙인다 - Word 16.0 PDF: 30×15 90° 왼쪽 맞춤 → 보이는 왼쪽 끝 = 단 끝 · 30° → 단 끝)
eq("floatX 안 돌림 · 0 · 180 → 0 · 30×15 90° → -7.5 · 15×30 90° → 7.5 · 30° → 1.74 · 45° → 0.91",
  [{ w: 30, h: 15 }, { w: 30, h: 15, rot: 0 }, { w: 30, h: 15, rot: 180 }, { w: 30, h: 15, rot: 90 }, { w: 15, h: 30, rot: 90 }, { w: 30, h: 15, rot: 30 }, { w: 30, h: 15, rot: 45 }].map(P.floatX), [0, 0, 0, -7.5, 7.5, 1.74, 0.91]);
// 보이는(돌린 뒤) 왼쪽 끝 = floatX + (w - 외접 가로) / 2 = 단 끝(외접이 레이아웃보다 크거나 같을 때) - Word PDF 와 같은 자리
eq("보이는 왼쪽 끝 = 단 끝(0) - 30×15 · 15×30 × 30 · 45 · 60 · 90 · 135 · 270 · 315", [[30, 15], [15, 30]].flatMap(([w, h]) => [30, 45, 60, 90, 135, 270, 315].map((r) => r2(P.floatX({ w, h, rot: r }) + (w - P.rotBox(w, h, r).w) / 2))),
  Array(14).fill(0));

// 6. floatY(PG-196) - 돌린 square · topbottom 그림의 둘러싸기 상자 위 끝이 매인 문단 꼭대기(쪽 첫 문단이면 본문 꼭대기 = Word 의 위 여백 clamp)보다 올라가지 않게 화면에서 내리는 길이
const fy = (o) => P.floatY({ id: "g", type: "image", src: "a.png", anchor: "p", rel: "para", wrap: "square", x: 0, ...o });
eq("floatY 안 돌림 · 0° · 180° · 360° → 0(전과 같은 자리)", [fy({ y: 0, w: 30, h: 15 }), fy({ y: 0, w: 30, h: 15, rot: 0 }), fy({ y: 0, w: 30, h: 15, rot: 180 }), fy({ y: 0, w: 30, h: 15, rot: 360 })], [0, 0, 0, 0]);
eq("floatY 30×15 y0 - 270° 7.5(Word 실측 7.5mm) · 90° 7.5 · 60° 9.24 · 45° 8.41 · 30° 6.5", [270, 90, 60, 45, 30].map((r) => fy({ y: 0, w: 30, h: 15, rot: r })), [7.5, 7.5, 9.24, 8.41, 6.5]);
eq("floatY 100×10 45° y0 = 45(rotwrap2 g1 - 위 문단 5줄과 겹치던 몫) · y 30 → 15 · y 50 → 0", [fy({ y: 0, w: 100, h: 10, rot: 45 }), fy({ y: 30, w: 100, h: 10, rot: 45 }), fy({ y: 50, w: 100, h: 10, rot: 45 })], [45, 15, 0]);
eq("floatY 위로 나간 y(음수)는 0 으로 본다 · 세로로 줄어드는 쪽(15×30 90° dy -7.5)은 0", [fy({ y: -5, w: 30, h: 15, rot: 90 }), fy({ y: 0, w: 15, h: 30, rot: 90 })], [7.5, 0]);
eq("floatY topbottom 도 같음 · 글 앞(wrap 없음) · 쪽 기준 · 도형은 0", [fy({ wrap: "topbottom", y: 0, w: 30, h: 15, rot: 90 }), fy({ wrap: undefined, y: 0, w: 30, h: 15, rot: 90 }), fy({ rel: "page", y: 0, w: 30, h: 15, rot: 90 }), fy({ type: "shape", y: 0, w: 30, h: 15, rot: 90 })], [7.5, 0, 0, 0]);
// 내린 뒤 둘러싸기 상자 위 끝 = 문단 꼭대기 이상(겹침 없음) - 여러 각도 · 크기 · y
eq("floatY 뒤 둘러싸기 위 끝 ≥ 0 (각도 0~345 · 30×15 · 15×30 · 100×10 · y 0 · 3)", [[30, 15], [15, 30], [100, 10]].flatMap(([w, h]) => [0, 3].flatMap((y) => Array.from({ length: 24 }, (_, k) => k * 15).map((r) => r2(y + fy({ y, w, h, rot: r }) - P.wrapBox(w, h, r).dy) >= 0))).every(Boolean), true);

// 7. floatStack(PG-196) - 앞 문단 그림 자리가 내려와 겹치면 쌓지 않고 줄마다 같은 쪽 자리 가운데 가장 넓은 것만큼 비킨다(Word 와 같다)
//   모형: 각 자리가 실제로 차지하는 상자(box: t0 ~ t1 · 바깥 끝 x) + clear/너비 조정 결과로 줄 높이 t 의 들여쓰기 = 덮는 상자들의 바깥 끝 max
//   기대: 원래 자리(문단 위 끝 ~ 위 끝 + y + h · 바깥 끝 L + w)들 가운데 t 를 덮는 것의 max(= Word)
const st = (items) => { const out = P.floatStack(items); return { out, ind: (side, t, L, R) => out.reduce((m, o) => (o.box && o.box.t0 <= t && t < o.box.t1 && ((side === "left") === (items[out.indexOf(o)].side !== "right")) ? Math.max(m, side === "left" ? o.box.x - L : R - o.box.x) : m), 0) }; };
const want = (items, side, t, L, R) => items.reduce((m, it) => ((it.side === "right" ? "right" : "left") === side && it.top <= t && t < it.top + it.y + it.h ? Math.max(m, side === "left" ? it.L + it.w - L : R - (it.R - it.w)) : m), 0);
const agree = (items, ts) => { const s = st(items); return ts.every(([side, t, L, R]) => Math.abs(s.ind(side, t, L, R) - want(items, side, t, L, R)) < 0.011); };
const it = (side, top, w, h, y, L, R) => ({ side, top, w, h, y: y || 0, L: L === undefined ? 20 : L, R: R === undefined ? 190 : R });
// rotwrap ③ 실측(협업 세션 0.26.13): r1 위 끝 62.66 · g1 45° 100×10 자리 80.78 × 101.5(→ 164.16) · r2 위 끝 124.02 · g2 90° 30×20 자리 23 × 31.5
const R3 = [it("left", 62.66, 80.78, 101.5), it("left", 124.02, 23, 31.5)];
eq("floatStack rotwrap ③ - g1 그대로 · g2 자리는 g1 아래로 다 덮여 0(쌓지 않음 · 전에는 80.78 오른쪽에 23 → 들여쓰기 103.78)", P.floatStack(R3).map((o) => [o.w, o.h, o.y, o.clear]), [[80.78, 101.5, 0, ""], [0, 0, 0, ""]]);
eq("floatStack rotwrap ③ - r2 줄 들여쓰기: 7째 줄(160mm) 80.78 · g1 아래(165mm) 0 · 빈 띠 없음", [st(R3).ind("left", 125, 20, 190), st(R3).ind("left", 160, 20, 190), st(R3).ind("left", 165, 20, 190)].map(r2), [80.78, 80.78, 0]);
// 앞 자리가 좁고(23) 이 자리가 넓으면(50) 쌓는 자리에 50 − 23 = 27 만 → 바깥 끝 50(겹친 구간 · 아래 모두)
const N1 = [it("left", 0, 23, 40), it("left", 30, 50, 30)];
eq("floatStack 이 자리가 넓음 - 너비 50 − 23 = 27 · clear 없음 · 들여쓰기 겹친 구간 50 · 아래 50 · 끝난 뒤 0", [P.floatStack(N1)[1].w, P.floatStack(N1)[1].clear, ...[35, 50, 61].map((t) => r2(st(N1).ind("left", t, 20, 190)))], [27, "", 50, 50, 0]);
// 앞 자리가 넓고 이 자리가 그 아래로 더 내려가면 clear 로 앞 자리 끝(40)부터 원래 아래 끝(30 + 5 + 30 = 65)까지 · y 는 0(앞 자리 끝이 그림 위 끝보다 아래)
const N2 = [it("left", 0, 60, 40), it("left", 30, 23, 30, 5)];
eq("floatStack 앞 자리가 넓고 이 자리가 더 내려감 - clear left · 높이 65 − 40 = 25 · y 0 · 들여쓰기 35:60 · 45:23 · 66:0", [P.floatStack(N2)[1].clear, P.floatStack(N2)[1].h, P.floatStack(N2)[1].y, ...[35, 45, 66].map((t) => r2(st(N2).ind("left", t, 20, 190)))], ["left", 25, 0, 60, 23, 0]);
// 앞 자리가 이 문단 위 끝 전에 끝나면 그대로(전과 같은 배치) · 반대쪽 그림끼리는 서로 상관없음
const N3 = [it("left", 0, 60, 30), it("left", 30, 23, 30)], N4 = [it("left", 0, 60, 80), it("right", 30, 23, 30)];
eq("floatStack 겹치지 않음 · 왼쪽+오른쪽 섞임 → floatOf 값 그대로", [P.floatStack(N3)[1], P.floatStack(N4)[1]].map((o) => [o.w, o.h, o.y, o.clear]), [[23, 30, 0, ""], [23, 30, 0, ""]]);
// 오른쪽 그림끼리 - 왼쪽과 같은 규칙(바깥 끝 = 오른쪽 끝에서 잰 너비)
const N5 = [it("right", 0, 60, 40), it("right", 30, 23, 30, 5)], N6 = [it("right", 0, 23, 40), it("right", 30, 50, 30)];
eq("floatStack 오른쪽끼리 - 넓은 앞 자리: clear right · 25 / 좁은 앞 자리: 27", [P.floatStack(N5)[1].clear, P.floatStack(N5)[1].h, P.floatStack(N6)[1].w], ["right", 25, 27]);
// 문단 들여쓰기가 달라도 같은 기준(절대 자리) - 이 문단이 10mm 더 들여 있으면 앞 자리 60 은 이 문단 기준 50
const N7 = [it("left", 0, 60, 40), { ...it("left", 30, 55, 30), L: 30 }];
eq("floatStack 들여쓴 문단 - 앞 자리 바깥 끝 80 = 이 문단 기준 50 < 55 → 너비 5", P.floatStack(N7)[1].w, 5);
// 셋이 차례로 겹침(돌리지 않은 큰 그림이 두 문단을 지나감) · 모든 경우 줄마다 max 와 같음
const N8 = [it("left", 0, 40, 100), it("left", 20, 23, 30), it("left", 60, 70, 20), it("left", 90, 30, 40, 10)];
eq("floatStack 넷 - 줄마다 들여쓰기 = 덮는 원래 자리의 max(0 ~ 140mm 1mm 간격)", agree(N8, Array.from({ length: 141 }, (_, t) => ["left", t, 20, 190])), true);
eq("floatStack 모든 앞 사례 - 줄마다 max", [R3, N1, N2, N3, N5, N6, N7].every((I) => agree(I, Array.from({ length: 200 }, (_, t) => [I[I.length - 1].side === "right" ? "right" : "left", t, I[I.length - 1].L, I[I.length - 1].R]))), true);
eq("floatStack 하나뿐 · 빈 목록 - floatOf 값 그대로", [P.floatStack([it("left", 5, 33, 21.5, 2)]).map((o) => [o.w, o.h, o.y, o.clear]), P.floatStack([])], [[[33, 21.5, 2, ""]], []]);

console.log(fails ? `\n실패 ${fails}` : `\n전부 통과 (${n}사례)`);
process.exit(fails ? 1 : 0);
