// 시트 틀 고정과 그림 · 도형(매인 칸의 사분면) 계산 시험 - 화면 · 서버 없이 sheet.js 원문에서 순수 함수를 떼어 node 로 확인.
// drawQ(매인 칸 → 사분면) · drawPane(층 이동량 · 자를 선 · 손잡이 자를 선 · 쌓임) · drawClip(clip-path) · drawDrop(끌어 놓은 자리 → 내용 좌표) + 배선 정적 확인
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
const F = new Function(`${fnOf("drawQ")}\n${fnOf("drawPane")}\n${fnOf("drawClip")}\n${fnOf("drawDrop")}\nreturn { drawQ, drawPane, drawClip, drawDrop };`)();

// 격자: 행 번호 너비 40 · 열 너비 100 · 머리글 높이 24 · 행 높이 20 / 틀 고정 = C3(행 2 · 열 1) / 스크롤 sx 150 · sy 30
const colX = [40, 140, 240, 340, 440, 540], rowY = [24, 44, 64, 84, 104, 124], fz = { r: 2, c: 1 }, sx = 150, sy = 30;
const pick = (p) => [p.dx, p.dy, p.l, p.t, p.hl, p.ht, p.z];

eq("사분면 - 모서리 · 고정 행 띠 · 고정 열 띠 · 스크롤", [F.drawQ(0, 0, fz), F.drawQ(1, 3, fz), F.drawQ(5, 0, fz), F.drawQ(2, 1, fz)], ["11", "10", "01", "00"]);
eq("사분면 - 틀 고정이 없으면 모두 스크롤 쪽", [F.drawQ(0, 0, { r: 0, c: 0 }), F.drawQ(9, 9, { r: 0, c: 0 })], ["00", "00"]);
eq("사분면 - 행만 고정(열 0)", [F.drawQ(0, 0, { r: 2, c: 0 }), F.drawQ(3, 0, { r: 2, c: 0 })], ["10", "00"]);
// 스크롤 쪽: 옮기지 않고 고정 칸 경계(내용 좌표 sx + colX[1] = 290 · sy + rowY[2] = 94)에서 자른다
eq("층 - 스크롤 쪽 = 이동 0 · 고정 경계에서 자름 · z 1", pick(F.drawPane("00", fz, sx, sy, colX, rowY)), [0, 0, 290, 94, 290, 94, 1]);
// 고정 행 띠: 세로로 고정(dy = sy) · 가로는 스크롤하며 고정 열 경계에서 자름 · 손잡이는 열 머리글(층 좌표 24)도 덮지 않게
eq("층 - 고정 행 띠 = 세로만 따라옴 · 왼쪽만 자름", pick(F.drawPane("10", fz, sx, sy, colX, rowY)), [0, 30, 290, null, 290, 24, 1]);
eq("층 - 고정 열 띠 = 가로만 따라옴 · 위만 자름 · 손잡이는 행 번호(층 좌표 40) 밖", pick(F.drawPane("01", fz, sx, sy, colX, rowY)), [150, 0, null, 94, 40, 94, 1]);
eq("층 - 모서리 = 둘 다 따라옴 · 자르지 않음 · z 2(모서리 고정 칸 위)", pick(F.drawPane("11", fz, sx, sy, colX, rowY)), [150, 30, null, null, 40, 24, 2]);
eq("층 - 행만 고정이면 스크롤 쪽은 위만 자른다(왼쪽은 손잡이만 행 번호에서)", pick(F.drawPane("00", { r: 2, c: 0 }, sx, sy, colX, rowY)), [0, 0, null, 94, 190, 94, 1]);
eq("층 - 스크롤하지 않았을 때 = 경계는 고정 칸 끝 그대로", pick(F.drawPane("00", fz, 0, 0, colX, rowY)), [0, 0, 140, 64, 140, 64, 1]);
eq("자르기 - 없으면 빈 값(지금과 같다)", F.drawClip(null, null), "");
eq("자르기 - 왼쪽만 · 위만 · 둘 다", [F.drawClip(290, null), F.drawClip(null, 94), F.drawClip(40, 24)],
  ["polygon(290px -10000000px, 10000000px -10000000px, 10000000px 10000000px, 290px 10000000px)", "polygon(-10000000px 94px, 10000000px 94px, 10000000px 10000000px, -10000000px 10000000px)", "polygon(40px 24px, 10000000px 24px, 10000000px 10000000px, 40px 10000000px)"]);
// 끌어 놓기: 화면 자리(층 좌표 + 이동량)가 고정 칸 자리면 고정 사분면 좌표로, 아니면 스크롤 쪽 좌표로
eq("놓기 - 모서리 그림을 모서리 안에서 = 그대로", F.drawDrop(60, 30, 150, 30, fz, sx, sy, colX, rowY), [60, 30]);
eq("놓기 - 모서리 그림을 스크롤 쪽에 = 화면 자리(내용 좌표 350 · 130)", F.drawDrop(200, 100, 150, 30, fz, sx, sy, colX, rowY), [350, 130]);
eq("놓기 - 스크롤 그림을 고정 열 자리에 = 고정 열 좌표(250 - 150)", F.drawDrop(250, 200, 0, 0, fz, sx, sy, colX, rowY), [100, 200]);
eq("놓기 - 스크롤 그림을 고정 행 자리에 = 고정 행 좌표(80 - 30)", F.drawDrop(400, 80, 0, 0, fz, sx, sy, colX, rowY), [400, 50]);
eq("놓기 - 틀 고정이 없으면 그대로", F.drawDrop(123, 45, 0, 0, { r: 0, c: 0 }, sx, sy, colX, rowY), [123, 45]);
eq("놓기 - 스크롤하지 않았으면 자리 그대로(사분면만 화면 자리로)", [F.drawDrop(100, 50, 0, 0, fz, 0, 0, colX, rowY), F.drawDrop(300, 200, 0, 0, fz, 0, 0, colX, rowY)], [[100, 50], [300, 200]]);

// 배선(정적) - 틀 고정이 없으면 전과 같은 길 · 스크롤 · 다시 그리기 · 고르기 · 글 편집 칸이 같은 층 규칙을 탄다
const body = (name) => fnOf(name);
eq("배선 - renderDrawings: 틀 고정이 없으면 innerHTML = out.join(\"\") 그대로 · 있으면 사분면 층", [/if \(!fzOn\) box\.innerHTML = out\.join\(""\)/.test(body("renderDrawings")), /class="drw-q" data-q=/.test(body("renderDrawings"))], [true, true]);
eq("배선 - onGridScroll 틀 고정 분기 · markDrawings 에서 placeDraws", [/sheet\(\)\.freeze\) placeDraws\(\);/.test(body("onGridScroll")), /placeDraws\(\)/.test(body("markDrawings"))], [true, true]);
eq("배선 - 손잡이 상자 · 도형 글 편집 칸은 손잡이 층(#drawUi) 안", [/drawUi\(\)\.appendChild\(box\)/.test(body("drawHandles")), /drawUi\(\)\.appendChild\(box\)/.test(body("startShapeEdit"))], [true, true]);
eq("배선 - placeDraws 는 층도 손잡이 층 표시도 없으면 바로 돌아간다(틀 고정 없음 = 불변)", /if \(!layers\.length && !\(ui && ui\.style\.zIndex\)\) return;/.test(body("placeDraws")), true);
eq("배선 - 끌어 놓기(move)만 화면 자리의 사분면으로(화살표 · 크기는 매인 사분면 그대로)", /why === "move"[^\n]*drawDrop\(/.test(src), true);

console.log(`${bad ? "실패" : "통과"} ${n - bad}/${n}`);
if (bad) process.exit(1);
