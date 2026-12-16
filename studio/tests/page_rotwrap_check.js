// 돌린 그림의 글 비켜 가기(PG-129) - page-render.js 의 rotBox(외접 상자) · floatOf(옆으로 흐름) · reserveOf(위아래)가 돌린 뒤 외접 상자를 쓰는지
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
// 30° 40×10 y 12: dx -0.18 → 너비 40 + 3 - 0.18 · dy 9.33 → 위 12 - 9.33 = 2.67 · 높이 = 외접 세로 28.66 + 1.5(반올림 차 0.01 안)
eq("floatOf 30° 가로로 긴 40×10 y12 - 너비 42.82 · 위 2.67 · 높이 = 외접 세로 + 1.5", fr({ y: 12, w: 40, h: 10, rot: 30 }), { side: "left", w: 42.82, h: 30.16, y: 2.67 });
// 위로 넘친 몫이 문단 위 끝을 넘으면 0 에서 시작(높이 = y + h + dy + 1.5)
eq("floatOf 30° 40×10 y0 - 위 0 · 높이 = 0 + 10 + 9.33 + 1.5", fr({ y: 0, w: 40, h: 10, rot: 30 }), { side: "left", w: 42.82, h: 20.83, y: 0 });
eq("floatOf 90° 오른쪽 30×20 y10 - 너비 30 + 3 - 5 · 위 5 · 높이 30 + 1.5", fr({ side: "right", y: 10, w: 30, h: 20, rot: 90 }), { side: "right", w: 28, h: 31.5, y: 5 });
eq("floatOf 45° 정사각형 20 y10 - 너비 27.14 · 위 5.86 · 높이 29.78", fr({ y: 10, w: 20, h: 20, rot: 45 }), { side: "left", w: 27.14, h: 29.78, y: 5.86 });
eq("floatOf 30° 세로로 긴 10×40 y5 - 위로 좁아짐(dy -0.18 → 위 5.18) · 너비 22.33", fr({ y: 5, w: 10, h: 40, rot: 30 }), { side: "left", w: 22.33, h: 41.14, y: 5.18 });
eq("floatOf 270° = 90° 와 같다", fr({ side: "right", y: 10, w: 30, h: 20, rot: 270 }), fr({ side: "right", y: 10, w: 30, h: 20, rot: 90 }));
eq("floatOf 도형(그림 아님)은 회전과 무관하게 null", P.floatOf({ objects: [{ id: "s", type: "shape", anchor: "p", rel: "para", wrap: "square", w: 30, h: 20, rot: 30 }] }, "p"), null);

// 3. 위아래 - 0° 는 기존 값(max(0, y) + h + 1.5 · 0.1 반올림)
const tb = (o) => P.reserveOf({ objects: [{ id: "g", type: "image", src: "a.png", anchor: "p", rel: "para", wrap: "topbottom", ...o }] }, "p");
eq("reserveOf 0° · 180° · 360° · rot 없음 · w 없음 = 기존(y + h + 1.5)", [tb({ y: 5, w: 30, h: 20 }), tb({ y: 5, w: 30, h: 20, rot: 0 }), tb({ y: 5, w: 30, h: 20, rot: 180 }), tb({ y: 5, w: 30, h: 20, rot: 360 }), tb({ y: -8, h: 10 }), tb({ y: 0, h: 30 })],
  [26.5, 26.5, 26.5, 26.5, 11.5, 31.5]);
eq("reserveOf 90° 30×20 y5 - 아래 끝 5 + 20 + 5 + 1.5 = 31.5", tb({ y: 5, w: 30, h: 20, rot: 90 }), 31.5);
eq("reserveOf 30° 40×10 y0 - 0 + 10 + 9.33 + 1.5 = 20.8", tb({ y: 0, w: 40, h: 10, rot: 30 }), 20.8);
eq("reserveOf 30° 세로로 긴 10×40 y0 - 좁아짐 0 + 40 - 0.18 + 1.5 = 41.3", tb({ y: 0, w: 10, h: 40, rot: 30 }), 41.3);
eq("reserveOf 45° 가로로 긴 100×10 - 아래로 33.89 더", tb({ y: 0, w: 100, h: 10, rot: 45 }), 45.4);

console.log(fails ? `\n실패 ${fails}` : `\n전부 통과 (${n}사례)`);
process.exit(fails ? 1 : 0);
