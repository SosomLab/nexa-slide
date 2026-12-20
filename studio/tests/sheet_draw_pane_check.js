// 시트 틀 고정과 그림 · 도형(매인 칸의 사분면) 계산 시험 - 화면 · 서버 없이 sheet.js 원문에서 순수 함수를 떼어 node 로 확인.
// drawQ(매인 칸 → 사분면) · drawPane(sticky 층의 지금 이동량 - 끌어 놓기 · 안내선용) · drawDrop(끌어 놓은 자리 → 내용 좌표) + 배선 정적 확인.
// 층의 자리 · 가림은 브라우저(sticky · 쌓임)가 맡는다 - 자를 선 · clip-path · 스크롤마다 transform 은 없다(sheet_pane_layers_check.js 가 층 CSS 를 본다)
// node studio/tests/sheet_draw_pane_check.js
const fs = require("fs"), path = require("path"), dir = path.join(__dirname, "..");
let n = 0, bad = 0;
const J = JSON.stringify;
const eq = (name, got, want) => { n++; const ok = J(got) === J(want); if (!ok) bad++; console.log(`${ok ? "PASS" : "FAIL"} ${name}${ok ? "" : " :: " + J(got) + " ≠ " + J(want)}`); };
const src = fs.readFileSync(path.join(dir, "sheet.js"), "utf8");
function fnOf(name) {  // "  function name(" 부터 짝이 맞는 닫는 중괄호까지
  const i = src.indexOf("  function " + name + "("); if (i < 0) throw new Error("없음 " + name);
  let d = 0, j = src.indexOf("{", i);
  for (; j < src.length; j++) { if (src[j] === "{") d++; else if (src[j] === "}") { d--; if (!d) break; } }
  return src.slice(i, j + 1);
}
const F = new Function(`${fnOf("drawQ")}\n${fnOf("drawPane")}\n${fnOf("drawDrop")}\nreturn { drawQ, drawPane, drawDrop };`)();

// 격자: 행 번호 너비 40 · 열 너비 100 · 머리글 높이 24 · 행 높이 20 / 틀 고정 = C3(행 2 · 열 1) / 스크롤 sx 150 · sy 30
const colX = [40, 140, 240, 340, 440, 540], rowY = [24, 44, 64, 84, 104, 124], fz = { r: 2, c: 1 }, sx = 150, sy = 30;
const pick = (p) => [p.dx, p.dy];

eq("사분면 - 모서리 · 고정 행 띠 · 고정 열 띠 · 스크롤", [F.drawQ(0, 0, fz), F.drawQ(1, 3, fz), F.drawQ(5, 0, fz), F.drawQ(2, 1, fz)], ["11", "10", "01", "00"]);
eq("사분면 - 틀 고정이 없으면 모두 스크롤 쪽", [F.drawQ(0, 0, { r: 0, c: 0 }), F.drawQ(9, 9, { r: 0, c: 0 })], ["00", "00"]);
eq("사분면 - 행만 고정(열 0)", [F.drawQ(0, 0, { r: 2, c: 0 }), F.drawQ(3, 0, { r: 2, c: 0 })], ["10", "00"]);
// 층의 이동량 = sticky 로 붙은 만큼(고정 쪽 = 스크롤 값 · 스크롤 쪽 = 0)
eq("층 - 스크롤 쪽 = 이동 0", pick(F.drawPane("00", sx, sy)), [0, 0]);
eq("층 - 고정 행 띠 = 세로만(dy = sy)", pick(F.drawPane("10", sx, sy)), [0, 30]);
eq("층 - 고정 열 띠 = 가로만(dx = sx)", pick(F.drawPane("01", sx, sy)), [150, 0]);
eq("층 - 모서리 = 둘 다", pick(F.drawPane("11", sx, sy)), [150, 30]);
eq("층 - 스크롤하지 않았으면 모두 0", ["00", "10", "01", "11"].map((q) => pick(F.drawPane(q, 0, 0))), [[0, 0], [0, 0], [0, 0], [0, 0]]);
eq("층 - 자를 선 · 쌓임 값 · drawClip 없음(브라우저 sticky · 쌓임이 맡는다)", [Object.keys(F.drawPane("00", sx, sy)), src.includes("function drawClip(")], [["dx", "dy"], false]);
// 끌어 놓기: 화면 자리(층 좌표 + 이동량)가 고정 칸 자리면 고정 사분면 좌표로, 아니면 스크롤 쪽 좌표로
eq("놓기 - 모서리 그림을 모서리 안에서 = 그대로", F.drawDrop(60, 30, 150, 30, fz, sx, sy, colX, rowY), [60, 30]);
eq("놓기 - 모서리 그림을 스크롤 쪽에 = 화면 자리(내용 좌표 350 · 130)", F.drawDrop(200, 100, 150, 30, fz, sx, sy, colX, rowY), [350, 130]);
eq("놓기 - 스크롤 그림을 고정 열 자리에 = 고정 열 좌표(250 - 150)", F.drawDrop(250, 200, 0, 0, fz, sx, sy, colX, rowY), [100, 200]);
eq("놓기 - 스크롤 그림을 고정 행 자리에 = 고정 행 좌표(80 - 30)", F.drawDrop(400, 80, 0, 0, fz, sx, sy, colX, rowY), [400, 50]);
eq("놓기 - 틀 고정이 없으면 그대로", F.drawDrop(123, 45, 0, 0, { r: 0, c: 0 }, sx, sy, colX, rowY), [123, 45]);
eq("놓기 - 스크롤하지 않았으면 자리 그대로(사분면만 화면 자리로)", [F.drawDrop(100, 50, 0, 0, fz, 0, 0, colX, rowY), F.drawDrop(300, 200, 0, 0, fz, 0, 0, colX, rowY)], [[100, 50], [300, 200]]);

// 배선(정적) - 틀 고정이 없으면 전과 같은 길 · 스크롤 · 다시 그리기 · 고르기 · 글 편집 칸이 같은 층 규칙을 탄다
const body = (name) => fnOf(name);
eq("배선 - renderDrawings: 틀 고정이 없으면 innerHTML = out.join(\"\") 그대로 · 있으면 사분면 층(.drw-q.pq - 고정 쪽 sticky)", [/if \(!fzOn\) box\.innerHTML = out\.join\(""\)/.test(body("renderDrawings")), /class="drw-q pq" data-q=/.test(body("renderDrawings"))], [true, true]);
eq("배선 - onGridScroll 에서 그림 층을 옮기지 않는다 · markDrawings 에서 placeDraws(손잡이 층 사분면)", [/placeDraws/.test(body("onGridScroll")), /placeDraws\(\)/.test(body("markDrawings"))], [false, true]);
eq("배선 - 손잡이 상자 · 도형 글 편집 칸은 손잡이 층(#drawUi) 안", [/drawUi\(\)\.appendChild\(box\)/.test(body("drawHandles")), /drawUi\(\)\.appendChild\(box\)/.test(body("startShapeEdit"))], [true, true]);
eq("배선 - placeDraws 는 손잡이 층의 data-q 만(고른 그림 층의 사분면 · 없으면 00) - transform · clip-path · 스크롤 값 없음", [/ui\.dataset\.q = L \? L\.dataset\.q : "00";/.test(body("placeDraws")), /transform|clipPath|sx\(\)|sy\(\)/.test(body("placeDraws"))], [true, false]);
eq("배선 - 손잡이 층 = 담는 틀 #drawUiH(.pqh) 안의 .pq · 그림 이동량은 층 사분면에서 바로(dataset.dx 없음)", [/h\.id = "drawUiH"; h\.className = "pqh";/.test(body("drawUi")), /u\.className = "pq"; u\.dataset\.q = "00";/.test(body("drawUi")), /const drawShift = \(el\) => \{ const L = el && el\.closest\("\.drw-q"\), p = L \? drawPane\(L\.dataset\.q, sx\(\), sy\(\)\)/.test(src), /dataset\.dx/.test(src)], [true, true, true, false]);
eq("배선 - 끌어 놓기(move)만 화면 자리의 사분면으로(화살표 · 크기는 매인 사분면 그대로)", /why === "move"[^\n]*drawDrop\(/.test(src), true);

console.log(`${bad ? "실패" : "통과"} ${n - bad}/${n}`);
if (bad) process.exit(1);
