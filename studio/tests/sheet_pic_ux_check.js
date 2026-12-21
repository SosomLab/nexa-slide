// 시트 그림 UX 시험 - 화면 · 서버 없이 sheet.js 원문에서 순수 함수를 떼어 node 로 확인.
// 1) 개체(그림 · 도형 · 글 상자 · 차트)가 격자 밖으로 나가면 행 · 열을 늘린다 - drawNeed(개체 끝 → 필요한 격자 크기) + 배선(넣기 · 옮기기 · 크기 · 복제 · 붙여넣기가 같은 mutate 안에서 growDraws)
// node studio/tests/sheet_pic_ux_check.js
const fs = require("fs"), path = require("path"), dir = path.join(__dirname, "..");
let n = 0, bad = 0;
const J = JSON.stringify;
const eq = (name, got, want) => { n++; const ok = J(got) === J(want); if (!ok) bad++; console.log(`${ok ? "PASS" : "FAIL"} ${name}${ok ? "" : " :: " + J(got) + " ≠ " + J(want)}`); };
const read = (f) => fs.readFileSync(path.join(dir, f), "utf8");
const src = read("sheet.js"), side = read("sheetside.js"), chart = read("sheetchart.js");
/** "function name(" 부터 짝이 맞는 닫는 중괄호까지(async 포함) */
function fnOf(name, s = src) {
  const i = s.indexOf("function " + name + "("); if (i < 0) throw new Error("없음 " + name);
  let d = 0, j = s.indexOf("{", s.indexOf(")", i));
  for (; j < s.length; j++) { if (s[j] === "{") d++; else if (s[j] === "}") { d--; if (!d) break; } }
  return s.slice(i, j + 1);
}
/** 글 s 에서 start 부터 처음 나오는 end 앞까지 */
const between = (s, start, end) => { const i = s.indexOf(start); if (i < 0) return ""; const j = s.indexOf(end, i + start.length); return s.slice(i, j < 0 ? undefined : j); };
const F = new Function(`${fnOf("drawNeed")}\nreturn { drawNeed };`)();

// ---- 1. 개체 끝 → 필요한 격자 크기(여유 아래 2행 · 오른쪽 1열)
const W96 = () => 96, H24 = () => 24, MAX = { rows: 1048576, cols: 16384 };
// 사용자 사진: A117 에 960 × 578 그림(dx 4 · dy 4) - 아래 끝 582px = 116행 위에서 24행 + 6px → 141번째 행(0 기준 140) · 오른쪽 끝 964px = A 에서 10열 + 4px → K(10)
eq("사진 1 - A117 의 960×578 그림 = 143행 · 12열(끝 칸 141행 · K열 + 여유)", F.drawNeed({ r: 116, c: 0 }, { type: "image", dx: 4, dy: 4, w: 960, h: 578 }, W96, H24, MAX), { rows: 143, cols: 12, over: false });
eq("경계 - 끝이 칸 경계에 딱 닿으면 그 칸(다음 칸으로 넘기지 않는다)", F.drawNeed({ r: 0, c: 0 }, { type: "image", dx: 0, dy: 0, w: 96, h: 48 }, W96, H24, MAX), { rows: 4, cols: 2, over: false });
eq("작은 그림 - 매인 칸 안이면 그 칸 + 여유", F.drawNeed({ r: 4, c: 2 }, { type: "image", dx: 4, dy: 4, w: 20, h: 10 }, W96, H24, MAX), { rows: 7, cols: 4, over: false });
eq("선 - 높이 0 · 폭 0 도 그대로(기본 크기로 키우지 않는다)", F.drawNeed({ r: 9, c: 1 }, { type: "shape", shape: "line", dx: 0, dy: 0, w: 0, h: 0 }, W96, H24, MAX), { rows: 12, cols: 3, over: false });
eq("기본 크기 - w · h 가 없으면 그리기와 같은 120 × 60(그림 · 도형)", F.drawNeed({ r: 0, c: 0 }, { type: "shape", shape: "rect" }, W96, H24, MAX), { rows: 5, cols: 3, over: false });
eq("차트 기본 480 × 288", F.drawNeed({ r: 0, c: 0 }, { type: "chart" }, W96, H24, MAX), { rows: 14, cols: 6, over: false });
eq("숨긴 행(높이 0)은 건너뛰어 다음 보이는 행으로", F.drawNeed({ r: 0, c: 0 }, { type: "image", dx: 0, dy: 0, w: 10, h: 30 }, W96, (r) => (r === 1 ? 0 : 24), MAX), { rows: 5, cols: 2, over: false });
eq("한도 - 최대 행 · 열을 넘지 않고 over 표시", F.drawNeed({ r: 5, c: 5 }, { type: "image", dx: 0, dy: 0, w: 960, h: 960 }, W96, H24, { rows: 10, cols: 8 }), { rows: 10, cols: 8, over: true });
eq("음수 칸 안 위치 - 0 으로 묶는다(매인 칸 위로는 가지 않는다)", F.drawNeed({ r: 3, c: 3 }, { type: "image", dx: -500, dy: -500, w: 100, h: 100 }, W96, H24, MAX), { rows: 6, cols: 5, over: false });

// ---- 배선(정적) - 늘리기는 개체를 바꾸는 그 mutate 안(실행 취소 한 번에 개체와 늘어난 행이 함께)
const inMutate = (body) => /mutate\(\(\) => \{[\s\S]*growDraws\(/.test(body) && (body.match(/mutate\(/g) || []).length === 1;
eq("growDraws = drawNeed → growSize(문서 size) · 한도 알림", [/drawNeed\(p, d,/.test(fnOf("growDraws")), /growSize\(sh, n\.rows - 1, n\.cols - 1\)/.test(fnOf("growDraws")), /toast\(/.test(fnOf("growDraws"))], [true, true, true]);
eq("그림 넣기(붙여넣기 · 파일 · 끌어다 놓기 = insertImages) · 서버 그림(insertImageSrcs)", [inMutate(fnOf("insertImages")), inMutate(fnOf("insertImageSrcs"))], [true, true]);
eq("다른 화면에서 붙인 개체(pastePortable) · 도형 · 글 상자(insertShape)", [inMutate(fnOf("pastePortable")), inMutate(fnOf("insertShape"))], [true, true]);
const att = fnOf("attachDrawings");
eq("끌어 옮기기 · 크기 · 화살표(commit) · 복제(duplicate) · 붙여넣기(paste - 다른 탭에서 옮겨 붙이기)", [inMutate(between(att, "commit: (list, why) =>", "remove:")), inMutate(between(att, "duplicate: (ids) =>", "// 복사")), inMutate(between(att, "paste: (data, n) =>", "// 화면 사이"))], [true, true, true]);
eq("속성 패널(drawEdit - 크기 · 배율 · 고정 칸 · 칸 안 위치 · 원래 크기 · 자르기) · 패널 복제 · 차트 넣기", [inMutate(fnOf("drawEdit", side)), /growDraws\(sh, out\)/.test(between(side, 'if (a === "dup")', 'if (a === "alt")')), inMutate(fnOf("insert", chart))], [true, true, true]);
eq("NexaSheet.x 로 내보냄(growDraws · viewDims · drawNeed)", /growSize, growDraws, viewDims, drawNeed,/.test(src), true);
// 열 때 - 문서를 고치지 않고 그리기만(viewDims) · '+ 행' · '끝에 열 더' 는 보이는 끝에서
eq("격자 그리기 = viewDims(dims + 개체 끝) · viewDims 는 문서를 고치지 않는다(size 를 쓰지 않음)", [/\{ rows, cols \} = viewDims\(sh\)/.test(fnOf("renderGrid")), /sh\.size\s*=/.test(fnOf("viewDims")), /drawNeed\(/.test(fnOf("viewDims"))], [true, false, true]);
eq("'+ 행 20개 더' · '끝에 열 5개 더' = 보이는 끝(viewDims)에서", [/viewDims\(sh\)/.test(fnOf("addRows")), /끝에 열 5개 더", act: \(\) => mutate\(\(\) => \{ const sh = sheet\(\), d = viewDims\(sh\)/.test(src)], [true, true]);
eq("growSize 는 그대로(dims 기준 - 문서 size 만 늘린다)", /const d = dims\(sh\); if \(r < d\.rows && c < d\.cols\) return;/.test(fnOf("growSize")), true);

console.log(`${bad ? "실패" : "통과"} ${n - bad}/${n}`);
if (bad) process.exit(1);
