// 시트 차트(sheetchart.js) 순수 시험 - 화면 · 서버 없이 node 로. 범위 글 ↔ 범위 · 범위 → 차트 데이터(머리 규칙 · 행/열 · 숨김 · 숫자 형식) ·
// 차트 요소(기본 색 = 엑셀 강조 색) · 그리기는 render.js elChart(슬라이드와 같은 함수 - renderElement 안의 SVG 와 같은 글) · 배선 정적 확인.
// node studio/tests/sheet_chart_check.js
const fs = require("fs"), path = require("path"), dir = path.join(__dirname, "..");
let n = 0, bad = 0;
const J = JSON.stringify;
const eq = (name, got, want) => { n++; const ok = J(got) === J(want); if (!ok) bad++; console.log(`${ok ? "PASS" : "FAIL"} ${name}${ok ? "" : " :: " + J(got) + " ≠ " + J(want)}`); };
const Render = require(path.join(dir, "render.js"));
globalThis.Render = Render;
const C = require(path.join(dir, "sheetchart.js"));

// ---- 범위 글
eq("splitRef - 한 탭 범위 · $ · 거꾸로", C.splitRef("$D$6:a1"), { sheet: null, r1: 0, c1: 0, r2: 5, c2: 3 });
eq("splitRef - 다른 탭(따옴표 · '' )", C.splitRef("'내 ''탭'!B2:C3"), { sheet: "내 '탭", r1: 1, c1: 1, r2: 2, c2: 2 });
eq("splitRef - 따옴표 없는 탭 · 한 칸", C.splitRef("Data!B2"), { sheet: "Data", r1: 1, c1: 1, r2: 1, c2: 1 });
eq("splitRef - 못 읽는 꼴 → null", [C.splitRef("A1:"), C.splitRef("#REF!"), C.splitRef(""), C.splitRef("A0")], [null, null, null, null]);
eq("refText - 따옴표가 필요한 이름만", [C.refText({ sheet: null, r1: 0, c1: 0, r2: 5, c2: 3 }), C.refText({ sheet: "Data", r1: 0, c1: 0, r2: 0, c2: 0 }), C.refText({ sheet: "요약 탭", r1: 1, c1: 1, r2: 2, c2: 2 }), C.refText({ sheet: "A1", r1: 0, c1: 0, r2: 1, c2: 0 })],
  ["A1:D6", "Data!A1", "'요약 탭'!B2:C3", "'A1'!A1:A2"]);

// ---- 범위 → 데이터. 표: A1 빈 칸 · B1 매출 · C1 이익 / A2.. 분기 / 값(C3 은 글 · B4 는 비움)
const T = { A1: null, B1: "매출", C1: "이익", A2: "1Q", B2: 100, C2: 10, A3: "2Q", B3: 150, C3: "n/a", A4: "3Q", B4: null, C4: 30 };
const cell = (r, c) => { const k = String.fromCharCode(65 + c) + (r + 1), v = T[k]; return v == null ? null : { v, text: String(v), fmt: typeof v === "number" ? "#,##0" : undefined }; };
const g = C.splitRef("A1:C4");
eq("rangeData - 계열 = 열(첫 열 범주 · 첫 행 이름) · 글 · 빈 칸은 null · 형식 하나면 numFmt", C.rangeData(g, cell, null, false),
  { categories: ["1Q", "2Q", "3Q"], series: [{ name: "매출", values: [100, 150, null] }, { name: "이익", values: [10, null, 30] }], numFmt: "#,##0" });
eq("rangeData - 계열 = 행(첫 행 범주 · 첫 열 이름)", C.rangeData(g, cell, null, true),
  { categories: ["매출", "이익"], series: [{ name: "1Q", values: [100, 10] }, { name: "2Q", values: [150, null] }, { name: "3Q", values: [null, 30] }], numFmt: "#,##0" });
eq("rangeData - 숨긴 행(3행) · 열(C)은 뺀다", C.rangeData(g, cell, (r, c) => r === 2 || c === 2, false),
  { categories: ["1Q", "3Q"], series: [{ name: "매출", values: [100, null] }], numFmt: "#,##0" });
eq("rangeData - 한 열 범위 = 범주 없음(1, 2…) · 첫 칸은 이름", C.rangeData(C.splitRef("B1:B3"), cell, null, false),
  { categories: ["1", "2"], series: [{ name: "매출", values: [100, 150] }], numFmt: "#,##0" });
eq("rangeData - 이름 칸이 비면 '계열 n' · 형식이 둘 이상이면 numFmt 없음", C.rangeData(C.splitRef("A2:C3"), (r, c) => (c === 2 && r === 2 ? { v: 0.5, text: "50%", fmt: "0%" } : cell(r, c)), null, false),
  { categories: ["2Q"], series: [{ name: "100", values: [150] }, { name: "10", values: [0.5] }] });

// ---- 데이터 → 차트 요소 · 그리기
const d = { type: "chart", chart: "column", range: "A1:C4", title: "분기 실적", colors: [null, "#112233"], at: "E1", w: 400, h: 240 };
const data = C.rangeData(g, cell, null, false), el = C.chartEl(d, data, 400, 240);
eq("chartEl - 빈 색 자리는 엑셀 강조 색 · 범위 숫자 형식 · 기본 글자 12px · 위치 0", [el.colors, el.numFmt, el.size, el.x, el.y, el.title, el.range], [["#4472C4", "#112233"], "#,##0", 12, 0, 0, "분기 실적", undefined]);
eq("chartEl - 원형은 범주마다 색", C.chartEl({ chart: "pie" }, data, 300, 200).colors, ["#4472C4", "#ED7D31", "#A5A5A5"]);
Render.setTokens({ colors: { primary: "#4472C4", "on-surface": "#404040", "on-surface-variant": "#595959", "outline-variant": "#D9D9D9", surface: "#FFFFFF" } });
const svg = C.svg(d, data, 400, 240), viaSlide = Render.renderElement(el, 1);
eq("svg - 슬라이드 renderElement 안의 SVG 와 같은 글(render.js elChart 를 그대로 노출)", viaSlide.includes(svg) && svg.startsWith("<svg width=\"400\" height=\"240\""), true);
eq("svg - 막대 4개 + 범례 표식 2개(값 없는 칸은 그리지 않음) · 제목", [(svg.match(/<rect /g) || []).length, svg.includes(">분기 실적<")], [6, true]);
eq("svg - 데이터 없음 · 범위 못 읽음 안내", [/데이터 없음/.test(C.svg(d, { categories: [], series: [] }, 100, 80)), /읽지 못했/.test(C.svg(d, { categories: [], series: [], bad: true }, 100, 80))], [true, true]);
eq("dataOf - range 없으면 저장한 값(가져온 차트) · 글 숫자는 숫자로", C.dataOf({ categories: ["가", 2], series: [{ name: "s", values: ["3", "", null, "x"] }] }), { categories: ["가", "2"], series: [{ name: "s", values: [3, null, null, null] }] });
eq("dataOf - 다른 탭 이름을 못 찾으면 bad", C.dataOf({ range: "없는탭!A1:B2" }, () => null, null).bad, true);
eq("render.js - 종류 목록 11가지(슬라이드와 같은 것)", Render.chartKinds.map((k) => k[0]), ["column", "stackedColumn", "stackedColumn100", "bar", "stackedBar", "stackedBar100", "line", "area", "combo", "pie", "doughnut"]);

// ---- 배선(정적)
const sheet = fs.readFileSync(path.join(dir, "sheet.js"), "utf8"), side = fs.readFileSync(path.join(dir, "sheetside.js"), "utf8"), html = fs.readFileSync(path.join(dir, "sheet.html"), "utf8"), studio = fs.readFileSync(path.join(dir, "studio.js"), "utf8");
eq("배선 - 시트 화면이 render.js · sheetchart.js 를 sheet.js 앞에 싣는다", /<script src="render\.js"><\/script>[^\n]*\n<script src="sheetchart\.js"><\/script>[^\n]*\n(<script src="[\w-]+\.js"><\/script>[^\n]*\n)*<script src="sheet\.js"><\/script>/.test(html), true);
eq("배선 - renderDrawings 가 차트를 NexaSheetChart.html 로(chartHtml - 옵션 liveCharts 끔이면 멈춘 뒤 · 켬이면 바로) · 차트는 자유 비율 크기 · 구조 작업이 range 를 옮긴다", [/d\.type === "chart"\) \{ if \(window\.NexaSheetChart\) out\.push\(chartHtml\(/.test(sheet) && /if \(PREF\("liveCharts"\)\) \{ if \(CHC\.size\) CHC\.clear\(\); return NexaSheetChart\.html\(d, id, x, y, sh\); \}/.test(sheet),/if \(d && d\.type === "chart"\) return \{ ratio: "shift", min: 40, locked: lk \}/.test(sheet), /d\.type === "chart" && typeof d\.range === "string" && d\.range\) d\.range = nameDef\(d\.range, s2\)/.test(sheet)], [true, true, true]);
eq("배선 - 속성 패널 · 메뉴가 sheetchart 를 부른다 · 슬라이드는 같은 종류 목록(Render.chartKinds)", [/NexaSheetChart\.propsHtml\(id, d, ord\)/.test(side), /NexaSheetChart\.change\(k, t, drawEdit\)/.test(side), /const CHART_KINDS = Render\.chartKinds;/.test(studio)], [true, true, true]);

console.log(`${bad ? "실패" : "통과"} ${n - bad}/${n}`);
if (bad) process.exit(1);
