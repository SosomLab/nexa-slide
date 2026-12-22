// 시트 겹층 사분면 층 시험 - 화면 · 서버 없이 sheet.js 원문에서 순수 함수(paneParts · partBox · drawQ)를 떼어 node 로 확인 + 배선 · CSS 정적 확인.
// 틀 고정 때 선택 상자 · 채우기 손잡이 · 표시(data-pin · 변경 표시) · 편집 칸 · 그림 층은 칸이 든 사분면의 층(.pqh > .pq[data-q])에 층 좌표로 한 번 놓이고,
// 고정 쪽 층은 sticky(브라우저가 고정 칸과 같은 프레임에 붙인다) - 스크롤 이벤트로 좌표를 다시 놓지 않는다(전에는 한 프레임 늦어 흔들렸다)
// node studio/tests/sheet_pane_layers_check.js
const fs = require("fs"), path = require("path"), dir = path.join(__dirname, "..");
let n = 0, bad = 0;
const J = JSON.stringify;
const eq = (name, got, want) => { n++; const ok = J(got) === J(want); if (!ok) bad++; console.log(`${ok ? "PASS" : "FAIL"} ${name}${ok ? "" : " :: " + J(got) + " ≠ " + J(want)}`); };
const sj = fs.readFileSync(path.join(dir, "sheet.js"), "utf8"), side = fs.readFileSync(path.join(dir, "sheetside.js"), "utf8"), html = fs.readFileSync(path.join(dir, "sheet.html"), "utf8");
function fnOf(src, name) {  // "  function name(" 부터 짝이 맞는 닫는 중괄호까지
  const i = src.indexOf("  function " + name + "("); if (i < 0) throw new Error("없음 " + name);
  let d = 0, j = src.indexOf(") {", i) + 2;  // 인자 기본값({})을 건너 몸통 여는 중괄호
  for (; j < src.length; j++) { if (src[j] === "{") d++; else if (src[j] === "}") { d--; if (!d) break; } }
  return src.slice(i, j + 1);
}
const F = new Function(`${fnOf(sj, "drawQ")}\n${fnOf(sj, "paneParts")}\n${fnOf(sj, "partBox")}\nreturn { drawQ, paneParts, partBox };`)();

// 격자: 행 번호 너비 40 · 열 너비 100 · 머리글 높이 24 · 행 높이 20 / 틀 고정 = C3(행 2 · 열 1)
const colX = [40, 140, 240, 340, 440, 540], rowY = [24, 44, 64, 84, 104, 124], fz = { r: 2, c: 1 }, none = { r: 0, c: 0 };
const rect = (g) => ({ x: colX[g.c1], y: rowY[g.r1], w: colX[g.c2 + 1] - colX[g.c1], h: rowY[g.r2 + 1] - rowY[g.r1] });
const G = (r1, c1, r2, c2) => ({ r1, c1, r2, c2 });
const qs = (parts) => parts.map((p) => `${p.q}:${p.r1},${p.c1}-${p.r2},${p.c2}`);

// ---- 사분면 조각
eq("조각 - 틀 고정이 없으면 범위 하나 · 스크롤 층(00)", qs(F.paneParts(G(0, 0, 4, 3), none)), ["00:0,0-4,3"]);
eq("조각 - 모서리 안 칸 하나 = 11", qs(F.paneParts(G(1, 0, 1, 0), fz)), ["11:1,0-1,0"]);
eq("조각 - 고정 행 띠 · 고정 열 띠 · 스크롤 칸 하나씩", [qs(F.paneParts(G(0, 3, 0, 3), fz)), qs(F.paneParts(G(4, 0, 4, 0), fz)), qs(F.paneParts(G(3, 2, 3, 2), fz))], [["10:0,3-0,3"], ["01:4,0-4,0"], ["00:3,2-3,2"]]);
eq("조각 - 네 사분면에 걸친 범위 = 모서리 → 고정 행 띠 → 고정 열 띠 → 스크롤(첫 조각에 왼쪽 위)", qs(F.paneParts(G(0, 0, 4, 3), fz)), ["11:0,0-1,0", "10:0,1-1,3", "01:2,0-4,0", "00:2,1-4,3"]);
eq("조각 - 고정 행과 스크롤 쪽에만 걸친 범위(열은 스크롤 쪽)", qs(F.paneParts(G(1, 2, 3, 4), fz)), ["10:1,2-1,4", "00:2,2-3,4"]);
eq("조각 - 행만 고정(열 0)", qs(F.paneParts(G(0, 0, 3, 1), { r: 2, c: 0 })), ["10:0,0-1,1", "00:2,0-3,1"]);
eq("조각 - 열만 고정(행 0)", qs(F.paneParts(G(0, 0, 3, 1), { r: 0, c: 1 })), ["01:0,0-3,0", "00:0,1-3,1"]);
eq("조각 - 틀 고정 70% 풀림(effFz off = {r:0, c:0}) = 없을 때와 같다", qs(F.paneParts(G(0, 0, 4, 3), { r: 0, c: 0, off: true })), ["00:0,0-4,3"]);

// ---- 층 안 상자(층 좌표 = 스크롤 0 의 내용 좌표 · 스크롤 값이 들어가지 않는다)
const g4 = G(0, 0, 4, 3), P = F.paneParts(g4, fz);
eq("상자 - 선택 상자(off 1) = 네 변이 격자선 위(x-1 · y-1 · w+1 · h+1)", (({ x, y, w, h }) => [x, y, w, h])(F.partBox(G(3, 2, 3, 2), G(3, 2, 3, 2), 1, null, rect)), [239, 83, 101, 21]);
eq("상자 - 표시(off 0) = 칸 왼쪽 위 그대로", (({ x, y, w, h }) => [x, y, w, h])(F.partBox(G(3, 2, 3, 2), G(3, 2, 3, 2), 0, null, rect)), [240, 84, 101, 21]);
eq("상자 - 조각 사이 변은 안 그림(위 · 오른쪽 · 아래 · 왼쪽)", P.map((p) => F.partBox(p, g4, 1, null, rect).edges), [[false, true, true, false], [false, false, true, true], [true, true, false, false], [true, false, false, true]]);
eq("상자 - 조각 좌표는 제 칸 자리(모서리 조각 · 스크롤 조각)", [P[0], P[3]].map((p) => { const b = F.partBox(p, g4, 1, null, rect); return [b.x, b.y, b.w, b.h]; }), [[39, 23, 101, 41], [139, 63, 301, 61]]);
eq("상자 - 조각이 하나면 변을 모두 그린다", F.partBox(G(3, 2, 3, 2), G(3, 2, 3, 2), 1, null, rect).edges, [false, false, false, false]);
// 구멍(기준 칸) - 칸 안쪽만 · 범위 테두리 2px 은 남긴다 · 상자 기준 상대 좌표
eq("구멍 - 기준 칸(범위 왼쪽 위 3,2) = 테두리 2px 안쪽부터 칸 오른쪽·아래 선 앞까지", F.partBox(G(3, 2, 4, 3), G(3, 2, 4, 3), 1, G(3, 2, 3, 2), rect).clip, 'path(evenodd, "M0 0H201V41H0Z M2 2H100V20H2Z")');
eq("구멍 - 기준 칸이 다른 조각이면 이 조각에는 구멍 없음", F.partBox(P[3], g4, 1, G(0, 0, 0, 0), rect).clip, "");
eq("구멍 - 기준 칸이 있는 조각(모서리)에만", F.partBox(P[0], g4, 1, G(0, 0, 0, 0), rect).clip, 'path(evenodd, "M0 0H101V41H0Z M2 2H99V20H2Z")');
eq("구멍 - 없으면 빈 값", F.partBox(G(3, 2, 3, 2), G(3, 2, 3, 2), 1, null, rect).clip, "");

// ---- 배선(정적) - (a) 선택 상자 · 채우기 손잡이
const ps = fnOf(sj, "placeSel"), pp = fnOf(sj, "placeParts");
eq("placeSel - 선택 상자 · 기준 칸 상자 · 복사 상자는 placeParts(off 1) · 스크롤 값(sx · sy · paneOf)을 쓰지 않는다",
  [/placeParts\(\$\("#selBox"\), g, \{ off: 1, hole: cm \}\)/.test(ps), /placeParts\(\$\("#curBox"\), cm, \{ off: 1 \}\)/.test(ps), /placeParts\(cb, /.test(ps), /sx\(\)|sy\(\)|paneOf|placeQ/.test(ps)], [true, true, true, false]);
eq("placeSel - 채우기 손잡이 = 범위 오른쪽 아래 칸의 사분면 층(#selLay) · 편집 중에만 숨김", [/paneLayer\(\$\("#selLay"\), drawQ\(g\.r2, g\.c2, frz\(\)\)\)/.test(ps), /H\.hidden = !!S\.edit;/.test(ps)], [true, true]);
eq("placeParts - 조각마다 사분면 층으로 옮기고 덧 조각(.pq-x · q-<id>)은 남는 만큼 지운다", [/paneLayer\(host, q\.q\)/.test(pp), /classList\.add\("pq-x"\)/.test(pp), /classList\.add\(`q-\$\{el\.id\}`\)/.test(pp), /ex\.splice\(Math\.max\(0, parts\.length - 1\)\)\.forEach\(\(e\) => e\.remove\(\)\)/.test(pp), /sx\(\)|sy\(\)/.test(pp)], [true, true, true, true, false]);
eq("마크업 - #selLay(.pqh) > .pq[00] 안에 #clipBox · #selBox · #curBox · #fillHandle", /<div id="selLay" class="pqh"><div class="pq" data-q="00">\s*<div id="clipBox" class="ov" hidden><\/div>\s*<div id="selBox" class="ov"><\/div>\s*<div id="curBox" class="ov"><\/div>\s*<div id="fillHandle"/.test(html), true);
// (b) 표시(data-pin) · 변경 표시
const pins = fnOf(sj, "placePins"), pm = fnOf(side, "placeMarks"), rm = fnOf(side, "renderMarks");
eq("placePins - data-pin 표시마다 placeParts(덧 조각 .pq-x 는 건너뜀) · 스크롤 값 · paneOf 없음", [/querySelectorAll\("#gridIn \[data-pin\]:not\(\.pq-x\)"\)/.test(pins), /placeParts\(el, \{ r1, c1, r2, c2 \}\)/.test(pins), /sx\(\)|sy\(\)|paneOf|clipPath/.test(pins)], [true, true, false]);
eq("변경 표시 - 표지마다 data-i(층으로 옮겨도 P.marks 와 짝) · placeMarks = x.placeParts · paneOf 없음", [/<div class="cm" data-i="\$\{i\}"><\/div>/.test(rm), /querySelectorAll\("\.cm\[data-i\]:not\(\.pq-x\)"\)/.test(pm), /x\.placeParts\(el, g\)/.test(pm), /paneOf|clipPath/.test(side)], [true, true, true, false]);
eq("api - paneOf 대신 placeParts 를 내보낸다 · sheet.js 에 paneOf · placeQ 없음", [/undo: aiUndo \}, placeParts, mergeAt,/.test(sj), /paneOf|placeQ/.test(sj)], [true, false]);
eq("마크업 - 표시 · 변경 표시 · 참조 테두리 · 그림 = 담는 틀(.pqh)", [/<div id="marks" class="pqh"><\/div>/.test(html), /<div id="chgMarks" class="pqh"><\/div>/.test(html), /<div id="refMarks" class="pqh"><\/div>/.test(html), /<div id="draws" class="pqh"><\/div>/.test(html)], [true, true, true, true]);
eq("onGridScroll - 선택 상자 · 표시 · 변경 표시를 스크롤 때 다시 놓지 않는다", /placeSel|placePins|onPlace|placeParts/.test(fnOf(sj, "onGridScroll")), false);
// (c) 편집 칸
const pe = fnOf(sj, "placeEditor");
eq("편집 칸 - #edPane 의 사분면(data-q)만 바꾼다(칸은 옮기지 않아 초점 · 한글 조합 유지) · 좌표는 rectOf 그대로", [/P\.dataset\.q = drawQ\(m\.r1, m\.c1, frz\(\)\)/.test(pe), /appendChild|insertBefore|\.after\(|\.before\(/.test(pe), /left: R\.x - 1 \+ "px", top: R\.y - 1 \+ "px"/.test(pe), /sx\(\)|sy\(\)/.test(pe)], [true, false, true, false]);
eq("마크업 - #edLay(.pqh) > #edPane.pq[00] 안에 #edHl · #editor(같은 층 - 거울 좌표 그대로)", /<div id="edLay" class="pqh"><div id="edPane" class="pq" data-q="00">[^\n]*\n\s*<div id="edHl" aria-hidden="true"><\/div>\s*<textarea id="editor"[^>]*><\/textarea>\s*<\/div><\/div>/.test(html), true);
// (d) 그림 층 · 손잡이 층 - 자세한 것은 sheet_draw_pane_check.js
eq("그림 층 = .drw-q.pq(sticky 사분면 층) · 옛 absolute 층 규칙 · 스크롤마다 transform 없음", [/class="drw-q pq" data-q=/.test(fnOf(sj, "renderDrawings")), /#draws > \.drw-q, #drawUi \{/.test(html), /transform: p\.dx \|\| p\.dy/.test(sj)], [true, false, false]);
eq("onGridScroll 에 겹층 좌표 일이 남지 않았다(가상 스크롤 다시 그리기만)", [/placeSel|placePins|placeDraws|onPlace|placeParts|placeEditor/.test(fnOf(sj, "onGridScroll")), /renderGrid\(true\); renderSel\(\);/.test(fnOf(sj, "onGridScroll"))], [false, true]);
// CSS - 층 · 쌓임
eq("CSS - .pqh = #gridIn 크기 · 누름은 지나감 / .pq 00 = absolute z 1 · 10 = sticky 위 z 3 · 01 = sticky 왼쪽 z 3 · 11 = sticky 둘 다 z 5", [
  /\.pqh \{ position: absolute; left: 0; top: 0; right: 0; bottom: 0; pointer-events: none; \}/.test(html),
  /\.pq \{ position: absolute; left: 0; top: 0; width: 0; height: 0; z-index: 1; \}/.test(html),
  /\.pq\[data-q="10"\] \{ position: sticky; left: auto; z-index: 3; \}/.test(html),
  /\.pq\[data-q="01"\] \{ position: sticky; top: auto; z-index: 3; \}/.test(html),
  /\.pq\[data-q="11"\] \{ position: sticky; z-index: 5; \}/.test(html)], [true, true, true, true, true]);
eq("CSS - 쌓임: 띠 칸 2 · 모서리 칸 4(인라인) · 머리글 6 · 고정 행 번호 · 모서리 머리 7 · 고정 열 머리 7(인라인) · #gridWrap isolate", [
  /#grid td\.fz \{ position: sticky; z-index: 2; \}/.test(html), /if \(r < fz\.r && c < fz\.c\) extra\.push\("z-index:4"\);/.test(sj),
  /#grid thead th \{ top: 0; z-index: 6;/.test(html), /#grid tbody th \{ left: 0; z-index: 6;/.test(html), /#grid tbody th\.fz \{ z-index: 7; \}/.test(html), /#grid thead th\.corner \{ left: 0; z-index: 7;/.test(html),
  /c < fz\.c \? `left:\$\{G\.colX\[c\]\}px;z-index:7`/.test(sj), /#gridWrap \{[^}]*isolation: isolate;/.test(html)], [true, true, true, true, true, true, true, true]);
eq("CSS - 층 안에서 누를 것만 pointer-events: auto(그림 · 손잡이 · 회전 · 도형 글 · 채우기 손잡이)", [
  /#draws \.drw \{[^}]*pointer-events: auto;/.test(html), /#drawHandles \.nx-h \{[^}]*pointer-events: auto;/.test(html), /#drawHandles \.drw-rot \{[^}]*pointer-events: auto;/.test(html),
  /#shapeEd \{[^}]*pointer-events: auto;/.test(html), /#fillHandle \{[^}]*pointer-events: auto;/.test(html)], [true, true, true, true, true]);

console.log(`${bad ? "실패" : "통과"} ${n - bad}/${n}`);
if (bad) process.exit(1);
