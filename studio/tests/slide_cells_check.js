// 슬라이드 표의 '고른 칸만' 복사 · 잘라내기 · 붙여넣기(studio.js cellsEl · cellsPart · cellsPasteBlock · tableInsert) - 화면 없이, studio.js 에서 그 함수들만 떼어 가짜 표로 돌린다
//   고른 범위만 든 표 객체(서식을 칸에 구움 · 합친 칸은 통째로) · 잘라내기 = 글만 비움 · 칸에 붙이기(글 + 서식 · 표 늘리기 · 한 칸짜리 채우기 · 합친 칸 건너뛰기) · 새 줄 크기 = 옆 줄
// 실행: node studio/tests/slide_cells_check.js
const fs = require("fs"), path = require("path");
const dir = path.join(__dirname, "..");
const src = fs.readFileSync(path.join(dir, "studio.js"), "utf8");
global.window = global;
for (const f of ["render.js", "nexa-table.js", "nexa-rich.js", "nexa-clip.js"]) require(path.join(dir, f));
const Render = global.Render, NexaTable = global.NexaTable;
function cut(name) { const i = src.indexOf("function " + name + "("); if (i < 0) throw new Error("없음 " + name); let d = 0; const j = src.indexOf("{", i); for (let k = j; k < src.length; k++) { if (src[k] === "{") d++; else if (src[k] === "}") { d--; if (!d) return src.slice(i, k + 1); } } }
const line = (key) => { const l = src.split("\n").find((x) => x.includes(key)); if (!l) throw new Error("없음 " + key); return l; };
const a = src.indexOf("  const objRows = (el) =>"), b = src.indexOf("  function cellsClearStyle() {");
const body = [
  "const GRID = 8, SW = 1280, SH = 720; let toasts = []; const toast = (m) => { toasts.push(m); };",
  "let snaps = 0; const snapshot = () => { snaps++; }, afterChange = () => {}, drawSel = () => {}, renderFtb = () => {}, renderProps = () => {};",
  "const slide = () => SL, selEl = () => SL.elements.find((x) => x.id === S.sel) || null, textToTable = () => [], startCellEdit = () => {}, fitRows = () => {}, refitTables = () => {}, evenLines = () => {}, cellRowCol = () => {};",
  "const elPortable = (els) => els.map((x) => ({ kind: 'table', rows: Render.tableGrid(x).cells.map((r) => r.map((c) => c.text)) })), elPlain = (x) => Render.tableGrid(x).cells.map((r) => r.map((c) => Render.plain(String(c.text))).join('\\t')).join('\\n');",
  line("const clone = (o) =>"), line("const isTbl = (x) =>"), line("const rawText = (t) =>"),
  src.slice(a, b), cut("tableInsert"), cut("shiftOverlays"),
  "return { cellEl, cellsEl, cellsPart, cellsPasteBlock, cellsPastePart, blockOfEl, blockOfHtml, blockOfTsv, cellsClearText, setCells, tblDims, tableInsert, objRows, cellVal, cellBorderApply, cellApply, splitPlan, tableSplit, tableSortRows, tblMerges, get toasts() { return toasts; }, get snaps() { return snaps; } };",
].join("\n");
let fail = 0; const t = (n, c, d) => { console.log((c ? "PASS " : "FAIL ") + n + (c || d === undefined ? "" : " :: " + JSON.stringify(d))); if (!c) fail = 1; };
const mk = () => {
  const SL = { elements: [
    { id: "t1", type: "table", x: 100, y: 100, w: 400, h: 160, rows: [["머리1", "머리2", "머리3", "머리4"], ["a1", "a2", "a3", "a4"], ["b1", "b2", "b3", "b4"], ["c1", "c2", "c3", "c4"]], colW: [1, 1, 1, 1], size: 16, cellFill: [[2, 1, "#FFEE00"]], merge: [[2, 2, 2, 2]] },
    { id: "t2", type: "table-obj", x: 100, y: 300, w: 300, h: 90, cols: [{ w: 100 }, { w: 150 }, { w: 50 }], rows: [{ h: 30, cells: [{ v: "가", fill: "#2F4250", color: "#FFFFFF", bold: true }, "나", "다"] }, { h: 30, cells: ["라", { v: "마", align: "right" }, "바"] }, { h: 30, cells: ["사", "아", "자"] }], style: { header: false, size: 13, gridLines: true, color: "#1F1B1B", rule: "#ECE8E8" } },
  ] };
  const S = { sel: "t1", cell: null };
  const F = new Function("Render", "NexaTable", "NexaClip", "SL", "S", "OBJ", body)(Render, NexaTable, global.NexaClip, SL, S, null);
  return { SL, S, F };
};
const sel = (o, id, cells) => { o.S.sel = id; o.S.cell = { id, set: new Set(cells.map(([r, c]) => `${r},${c}`)), anchor: cells[0] }; };
const el = (o, id) => o.SL.elements.find((x) => x.id === id);
{ // 1) 렌더 표에서 2×2 칸 범위 → 그 범위만 든 표 객체
  const o = mk(); sel(o, "t1", [[1, 0], [1, 1], [2, 0], [2, 1]]);
  const x = o.F.cellsEl(el(o, "t1"));
  t("범위 표 객체 - 2행 × 2열 · 자리 · 크기", x.type === "table-obj" && x.rows.length === 2 && x.cols.length === 2 && x.x === 100 && x.y === 140 && x.w === 200 && x.h === 80, x);
  t("범위 표 객체 - 글 · 덧씌운 채움이 칸에", o.F.cellVal(x.rows[0].cells[0]) === "a1" && o.F.cellVal(x.rows[1].cells[1]) === "b2" && x.rows[1].cells[1].fill === "#FFEE00" && x.style.header === false, x.rows);
  const p = o.F.cellsPart(false);
  t("part - 종류 · 사본 · 글(TSV)", p.kind === "cells" && p.data.length === 1 && p.plain === "a1\ta2\nb1\tb2" && /칸 4개를 복사/.test(o.F.toasts[0]), [p.plain, o.F.toasts]);
}
{ // 2) 머리 행을 포함한 범위 - 머리 서식이 칸에 구워진다 · 합친 칸에 걸치면 범위가 넓어진다
  const o = mk(); sel(o, "t1", [[0, 0], [0, 1]]);
  const x = o.F.cellsEl(el(o, "t1")), c0 = x.rows[0].cells[0];
  t("머리 행 칸 - 굵게 · 채움이 칸에(새 표는 머리 행 표시 없음)", typeof c0 === "object" && c0.bold === true && !!c0.fill && x.style.header === false, c0);
  sel(o, "t1", [[2, 2]]);
  const y = o.F.cellsEl(el(o, "t1"));
  t("합친 칸(2×2)의 한 칸만 골라도 통째로 - 2행 × 2열 · span", y.rows.length === 2 && y.cols.length === 2 && JSON.stringify(y.rows[0].cells[0].span) === "[2,2]" && o.F.cellVal(y.rows[1].cells[1]) === "", y.rows);
}
{ // 3) 잘라내기 = 칸은 남고 글만 비움
  const o = mk(); sel(o, "t1", [[1, 0], [1, 1]]);
  const p = o.F.cellsPart(true); p.cut();
  t("잘라내기 - 고른 칸 글만 비고 표는 그대로(4행 × 4열)", el(o, "t1").rows[1][0] === "" && el(o, "t1").rows[1][1] === "" && el(o, "t1").rows[1][2] === "a3" && el(o, "t1").rows.length === 4 && p.plain === "a1\ta2", el(o, "t1").rows);
  const o2 = mk(); el(o2, "t1").locked = true; sel(o2, "t1", [[1, 0]]);
  t("잠긴 표 - 잘라내기 막음 · 복사는 됨", o2.F.cellsPart(true).blocked === true && o2.F.cellsPart(false).kind === "cells");
}
{ // 4) 복사한 칸을 다른 표(표 객체)의 칸에 - 글 + 서식
  const o = mk(); sel(o, "t2", [[0, 0], [0, 1], [1, 0], [1, 1]]);
  const data = o.F.cellsPart(false).data;
  sel(o, "t2", [[1, 1]]);
  const ok = o.F.cellsPastePart(data), T = el(o, "t2"), R = o.F.objRows(T);
  t("칸에 붙이기(표 객체) - 글이 (1,1) 부터", ok === true && o.F.cellVal(R[1].cells[1]) === "가" && o.F.cellVal(R[1].cells[2]) === "나" && o.F.cellVal(R[2].cells[1]) === "라" && o.F.cellVal(R[2].cells[2]) === "마", R.map((r) => r.cells.map(o.F.cellVal)));
  t("칸에 붙이기 - 서식(채움 · 글자색 · 굵게 · 맞춤)이 따라옴 · 표 기본과 같은 색 · 크기는 적지 않음", R[1].cells[1].fill === "#2F4250" && R[1].cells[1].color === "#FFFFFF" && R[1].cells[1].bold === true && R[2].cells[2].align === "right" && R[1].cells[2].color === undefined && R[1].cells[2].size === undefined, [R[1].cells[1], R[1].cells[2], R[2].cells[2]]);
  t("칸에 붙이기 - 실행 취소 한 단계 · 붙인 칸이 골라짐", o.F.snaps === 1 && o.S.cell.set.size === 4, [o.F.snaps, [...o.S.cell.set]]);
  o.S.cell = null;
  t("칸을 고른 중이 아니면 받지 않음(새 표로 붙는다)", o.F.cellsPastePart(data) === false);
}
{ // 5) 표가 모자라면 늘린다 - 행 · 열 · 새 줄 크기 = 옆 줄 · 높이도 늘어남
  const o = mk(); sel(o, "t2", [[0, 0], [0, 1], [1, 0], [1, 1]]);
  const data = o.F.cellsPart(false).data;
  sel(o, "t2", [[2, 2]]);
  o.F.cellsPastePart(data); const T = el(o, "t2"), R = o.F.objRows(T);
  t("늘리기 - 4행 × 4열 · 새 행 높이 30 · 새 열 너비 50 · 요소 높이 120", R.length === 4 && T.cols.length === 4 && R[3].h === 30 && T.cols[3].w === 50 && T.h === 120 && o.F.cellVal(R[3].cells[3]) === "마", [R.length, T.cols, T.h]);
  t("늘리기 - 알림", /늘렸습니다/.test(o.F.toasts[o.F.toasts.length - 1]), o.F.toasts);
}
{ // 6) 렌더 표의 칸에 서식 있는 칸을 붙이면 표 객체로 바뀜 · 글만(TSV)이면 그대로 렌더 표
  const o = mk(); sel(o, "t2", [[0, 0]]);
  const data = o.F.cellsPart(false).data;
  sel(o, "t1", [[1, 0], [1, 1], [3, 0]]);
  o.F.cellsPastePart(data); const T = el(o, "t1"), R = o.F.objRows(T);
  t("한 칸짜리 = 고른 칸 전부에(서식째) · 렌더 표 → 표 객체", T.type === "table-obj" && [[1, 0], [1, 1], [3, 0]].every(([r, c]) => o.F.cellVal(R[r].cells[c]) === "가" && R[r].cells[c].fill === "#2F4250") && o.F.cellVal(R[1].cells[2]) === "a3", R.map((r) => r.cells.map(o.F.cellVal)));
  const o2 = mk(); sel(o2, "t1", [[1, 1]]);
  o2.F.cellsPasteBlock(o2.F.blockOfTsv("x\ty\nz\tw"));
  t("탭 구분 글 = 글만 · 렌더 표 그대로 · 합친 칸에 가려진 자리는 건너뜀", el(o2, "t1").type === "table" && el(o2, "t1").rows[1][1] === "x" && el(o2, "t1").rows[1][2] === "y" && el(o2, "t1").rows[2][1] === "z" && el(o2, "t1").rows[2][2] === "w", el(o2, "t1").rows);
}
{ // 7) 밖에서 온 HTML 표(NexaClip.htmlTable 꼴)를 칸에 - 서식까지 · 표기 문자 무력화
  const o = mk(); sel(o, "t2", [[0, 0]]);
  const tb = { rows: [[{ t: "**별**", bg: "#C00000", c: "#FFFFFF", b: true, size: 9.8 }, { t: "x", al: "center" }], [{ t: "y" }, null]], colW: [10, 10], rowH: [10, 10], rule: null };
  o.F.cellsPasteBlock(o.F.blockOfHtml(tb), ["fill", "color", "bold", "italic", "align", "valign", "size"]);
  const R = o.F.objRows(el(o, "t2")), c = R[0].cells[0];
  t("HTML 표 칸 - 채움 · 글자색 · 굵게 · 크기 px(13 = 표 기본이라 생략) · 가운데", c.fill === "#C00000" && c.color === "#FFFFFF" && c.bold === true && c.size === undefined && R[0].cells[1].align === "center" && Render.plain(c.v).includes("*"), [c, R[0].cells[1]]);
  t("HTML 표 칸 - 원본에 없는 서식은 지워짐(맞춤 right → 없음) · 가려진 칸은 빈 글", R[1].cells[1].align === undefined && o.F.cellVal(R[1].cells[1]) === "" && o.F.cellVal(R[1].cells[0]) === "y", R[1].cells);
}
{ // 8) 행 · 열 넣기 - 새 줄 크기 = 옆 줄(렌더 표는 비율 그대로 1)
  const o = mk(); const T1 = el(o, "t1"); T1.rowH = [1, 2, 1, 1];
  o.F.tableInsert(T1, "r", 2); o.F.tableInsert(T1, "c", 0);
  t("렌더 표 - 새 행 = 앞 행(2) · 맨 앞 열 = 뒷 열(1)", JSON.stringify(T1.rowH) === "[1,2,2,1,1]" && JSON.stringify(T1.colW) === "[1,1,1,1,1]" && T1.rows.length === 5 && T1.rows[0].length === 5, [T1.rowH, T1.colW]);
}
{ // 9) 밖에서 온 표 → 표 객체(addTableObj) - '원본 글꼴 유지'(골라 붙여넣기 · opt.face)만 칸 글꼴 이름(ff)을 face 로: 가장 많은 것 = style.face · 다른 칸만 칸 face
  const mkAdd = () => {
    const SL = { elements: [] }, S = { sel: null, multi: [] }, tl = [];
    const f = new Function("NexaClip", "SL", "S", "tl", [
      "const GRID = 8, SW = 1280, SH = 720, slide = () => SL, snapshot = () => {}, afterChange = () => {}, toast = (m) => { tl.push(m); };",
      line("const rawText = (t) =>"), cut("newElId"), cut("addTableObj"), cut("tableObjEl"), "return addTableObj;"].join("\n"))(global.NexaClip, SL, S, tl);
    return { SL, add: f };
  };
  const tb = { colW: [100, 100], rowH: [30, 30, 30], rule: "#999999", rows: [
    [{ t: "머리", b: true, size: 11, ff: "Arial" }, { t: "가", size: 11, ff: "맑은 고딕" }],
    [{ t: "나", size: 11, ff: "맑은 고딕" }, { t: "다", size: 11, ff: "Segoe UI" }],
    [{ t: "라", size: 11, ff: "맑은 고딕" }, { t: "마", size: 11 }]] };
  const A = mkAdd(), B = mkAdd();
  A.add(tb); B.add(tb, { face: true });
  const a = A.SL.elements[0], b = B.SL.elements[0], faces = (e) => e.rows.map((r) => r.cells.map((c) => (c && typeof c === "object" ? c.face || null : null)));
  t("표 객체 - 옵션이 없으면 face 없음(DR-P48 덱 글꼴 · 칸에 ff 가 있어도)", !JSON.stringify(a).includes('"face"'), a);
  t("표 객체 - 원본 글꼴 유지: 가장 많은 글꼴 → style.face · 다른 칸만 칸 face · 글꼴 없는 칸은 표 글꼴", b.style.face === "맑은 고딕" && JSON.stringify(faces(b)) === JSON.stringify([["Arial", null], [null, "Segoe UI"], [null, null]]), [b.style, faces(b)]);
  const strip = (e) => JSON.parse(JSON.stringify(e, (k, v) => (k === "face" ? undefined : v)).replace(/\{"v":("(?:[^"\\]|\\.)*")\}/g, "$1"));
  t("표 객체 - face 말고는 옵션이 없을 때와 같다", JSON.stringify(strip(b)) === JSON.stringify(a), [strip(b), a]);
  // 0.26.15 ②s Word 표: 머리 두 칸 검정 음영 + 흰 글자 · 노랑칸 '자동'(색 없음) · 보통칸 색 없음 → 표 style.color 없음 · 흰색은 머리 칸 color 로만
  const W = mkAdd(); W.add({ colW: [100, 100], rowH: [30, 30], rule: "#000000", rows: [
    [{ t: "머리가", bg: "#000000", c: "#FFFFFF" }, { t: "머리나", bg: "#000000", c: "#FFFFFF" }],
    [{ t: "노랑", bg: "#FFFF00" }, { t: "보통" }]] });
  const w = W.SL.elements[0], wc = w.rows.map((r) => r.cells);
  t("표 객체 ②s - 글 칸 일부만 명시색이면 style.color 로 올리지 않는다 · 머리 칸 color #FFFFFF · 노랑칸 fill 만 · 보통칸 그대로", !("color" in w.style) && wc[0][0].color === "#FFFFFF" && wc[0][0].fill === "#000000" && wc[0][1].color === "#FFFFFF" && wc[1][0].fill === "#FFFF00" && !("color" in wc[1][0]) && wc[1][1] === "보통", [w.style, wc]);
  const U = mkAdd(); U.add({ colW: [100, 100], rowH: [30, 30], rule: null, rows: [[{ t: "가", c: "#C00000" }, { t: "나", c: "#C00000" }], [{ t: "" }, { t: "다", c: "#C00000" }]] });
  const u = U.SL.elements[0];
  t("표 객체 ②s - 글 있는 모든 칸이 같은 명시색이면 style.color 로(빈 칸은 세지 않음) · 칸 color 없음", u.style.color === "#C00000" && u.rows.every((r) => r.cells.every((c) => typeof c === "string" || !("color" in c))), [u.style, u.rows]);
  // PG-202 붙여넣은 표 선 - htmlTable 이 rule 없이 칸 선만 준 표(선이 섞인 표) = 격자 끔 · rule 없음 · 선 있는 변만 칸 bd · 아래 선 없는 칸은 B 없음(["", 0] - 본문 행 아래 기본 선을 이긴다)
  const red = { c: "#FF0000", w: 1.33 }, all4 = (s) => ({ t: s, r: s, b: s, l: s }), cellsOf = (e) => e.rows.map((r) => r.cells);
  const PA = mkAdd(); PA.add({ colW: [100, 100], rowH: [30, 30], rule: null, rows: [[{ t: "a", bd: all4(red) }, { t: "b" }], [{ t: "c" }, { t: "d" }]] });
  const pa = PA.SL.elements[0], pac = cellsOf(pa);
  t("PG-202 ⓐ 한 칸에만 선 - 격자 끔 · rule 없음 · 그 칸 네 변 · 나머지 칸은 아래 '없음'만", !("gridLines" in pa.style) && !("rule" in pa.style) && "TRBL".split("").every((k) => pac[0][0].bd[k][0] === "#FF0000" && pac[0][0].bd[k][1] > 0)
    && [pac[0][1], pac[1][0], pac[1][1]].every((c) => JSON.stringify(c.bd) === JSON.stringify({ B: ["", 0] })), [pa.style, pac]);
  const PB = mkAdd(); PB.add({ colW: [100, 100], rowH: [30, 30], rule: "#ECE8E8", rows: [[{ t: "a" }, { t: "b" }], [{ t: "c" }, { t: "d" }]] });
  const pb = PB.SL.elements[0];
  t("PG-202 ⓑ 모든 변 같은 선(rule 있음 · 칸 bd 없음) = 전과 같다(격자 켬 · rule · 칸 글만)", JSON.stringify(pb.style) === JSON.stringify({ header: false, size: 16, gridLines: true, rule: "#ECE8E8" }) && cellsOf(pb).every((r) => r.every((c) => typeof c === "string")), [pb.style, cellsOf(pb)]);
  const PW = mkAdd(); PW.add({ colW: [100, 100], rowH: [30, 30], rule: "#000000", rows: [[{ t: "a" }, { t: "b", bd: { l: { w: 0 } } }], [{ t: "c", bd: { t: { w: 0 } } }, { t: "d", bd: { t: { w: 0 }, l: { w: 0 } } }]] });
  const pw = PW.SL.elements[0];
  t("PG-202 ⓑ' Word 꼴(rule + 선 없음 변만) = 전과 같다(격자 켬 · rule · 칸 bd 없음)", pw.style.gridLines === true && pw.style.rule === "#000000" && cellsOf(pw).every((r) => r.every((c) => typeof c === "string")), [pw.style, cellsOf(pw)]);
  const PD = mkAdd(); PD.add({ colW: [100, 100], rowH: [30, 30, 30], rule: null, rows: [[{ t: "머리 가", bd: { b: { c: "#000000", w: 1.33 } } }, { t: "머리 나", bd: { b: { c: "#000000", w: 1.33 } } }], [{ t: "c" }, { t: "d" }], [{ t: "e" }, { t: "f" }]] });
  const pd = PD.SL.elements[0], pdc = cellsOf(pd);
  t("PG-202 ⓓ 머리 행 아래 선만 - 격자 끔 · 머리 칸 B 선 · 본문 칸 B 없음", !("gridLines" in pd.style) && !("rule" in pd.style) && pdc[0].every((c) => Object.keys(c.bd).join() === "B" && c.bd.B[0] === "#000000" && c.bd.B[1] > 0) && pdc.slice(1).every((r) => r.every((c) => JSON.stringify(c.bd) === JSON.stringify({ B: ["", 0] }))), [pd.style, pdc]);
  const PN = mkAdd(); PN.add({ colW: [100, 100], rowH: [30, 30], rule: null, rows: [[{ t: "a", bd: all4({ w: 0 }) }, { t: "b" }], [{ t: "c" }, { t: "d" }]] });
  const pn = PN.SL.elements[0];
  t("PG-202 선이 하나도 없는 표(선 없음 · 모름뿐) = 전과 같다(격자 켬 · rule 없음 · 칸 bd 없음)", JSON.stringify(pn.style) === JSON.stringify({ header: false, size: 16, gridLines: true }) && cellsOf(pn).every((r) => r.every((c) => typeof c === "string")), [pn.style, cellsOf(pn)]);
  // ⓔ 모든 변에 선 · 한 변만 굵음(htmlTable = rule #000000 + 그 변만 bd) → 격자 켬 · rule · 그 칸 B 만 bd - 0.26.8 변 해소로 그린 변이 원본과 같다(굵은 변 = 위 칸 B · 아래 칸 T 3px · 나머지 1px)
  const PE = mkAdd(); PE.add({ colW: [100, 100], rowH: [30, 30], rule: "#000000", rows: [[{ t: "a", bd: { b: { c: "#000000", w: 3 } } }, { t: "b" }], [{ t: "c" }, { t: "d" }]] });
  const pe = PE.SL.elements[0], pec = cellsOf(pe), ee = Render.tableEdges ? Render.tableEdges(pe).E : null, wOf = (v) => (v ? +v[1] : 0);
  // 자리마다 보이는 선 = 맞닿은 두 값 가운데 있는 것(render.js 가 한 번만 그린다 - hSeg · vSeg)
  const hS = (i, j) => (i === 0 ? ee[0][j].T : i === 2 ? ee[1][j].B : ee[i - 1][j].B || ee[i][j].T), vS = (i, j) => (j === 0 ? ee[i][0].L : j === 2 ? ee[i][1].R : ee[i][j - 1].R || ee[i][j].L);
  const thinAll = ee && [[0, 0], [0, 1], [1, 1], [2, 0], [2, 1]].every(([i, j]) => wOf(hS(i, j)) === 1) && [0, 1].every((i) => [0, 1, 2].every((j) => wOf(vS(i, j)) === 1));
  t("PG-202 ⓔ 한 변만 굵은 표 - 격자 켬 · rule #000000 · 그 칸 B 만 bd · 그린 변 = 굵은 변 3px(위 B · 아래 T) · 나머지 1px", pe.style.gridLines === true && pe.style.rule === "#000000" && Object.keys(pec[0][0].bd).join() === "B" && pec[0][0].bd.B[1] === 3
    && typeof pec[0][1] === "string" && typeof pec[1][0] === "string" && (!ee || (wOf(ee[0][0].B) === 3 && wOf(ee[1][0].T) === 3 && thinAll)), [pe.style, pec, ee]);
  // 그린 모습(Render.tableGrid + 맞닿은 변 해소) - ⓐ 선 없던 칸의 변은 그리지 않는다(전에는 rule 격자가 모든 칸에)
  const ed = Render.tableEdges ? Render.tableEdges(pa).E : null, on = (v) => !!v && +v[1] > 0;
  t("PG-202 ⓐ 그린 변 - 선 있는 칸의 네 변과 맞닿은 변만 · 오른쪽 아래 칸은 위 · 왼쪽 변도 없음", !ed || (on(ed[0][0].T) && on(ed[0][0].B) && on(ed[0][1].L) && on(ed[1][0].T) && !on(ed[1][1].T) && !on(ed[1][1].L) && !on(ed[1][1].B) && !on(ed[1][1].R) && !on(ed[0][1].R) && !on(ed[1][0].B)), ed);
}
{ // 10) F2 표와 글이 섞인 HTML → 글 상자 · 표 객체를 차례대로 위에서 아래로(addHtmlParts) · 실행 취소 한 번 · 알림(빠진 그림 · 넘침)
  //     F1 다른 화면에서 온 서식 있는 표(공용 모형) → 표 객체(portableTable - 공용 NexaClip.tableObj · 배율)
  const mk2 = () => {
    const SL = { id: "s1", elements: [] }, S = { sel: null, multi: [] }, tl = [], snaps = { n: 0 };
    const f = new Function("NexaClip", "SL", "S", "tl", "snaps", [
      "const GRID = 8, SW = 1280, SH = 720, slide = () => SL, snapshot = () => { snaps.n++; }, afterChange = () => {}, toast = (m) => { tl.push(m); };",
      line("const rawText = (t) =>"), cut("newElId"), cut("tableObjEl"), cut("addHtmlParts"), cut("textElOf"), cut("portableTable"), "return { addHtmlParts, portableTable };"].join("\n"))(global.NexaClip, SL, S, tl, snaps);
    return { SL, S, tl, snaps, ...f };
  };
  const tb = { colW: [100, 100], rowH: [30, 30], rule: "#999999", rows: [[{ t: "가", bg: "#FFFF00", b: true }, { t: "나" }], [{ t: "다", cs: 2 }, null]] };
  const A = mk2(), ids = A.addHtmlParts({ parts: [{ kind: "text", text: "앞 글\n둘째 줄" }, { kind: "table", tb }, { kind: "text", text: "뒤 글" }], images: 1 });
  const E = A.SL.elements;
  t("F2 섞인 HTML - 글 상자 · 표 객체 · 글 상자 차례 · 새 id 셋 · 모두 고름", ids.length === 3 && E.map((e) => e.type).join() === "text,table-obj,text" && A.S.sel === ids[0] && A.S.multi.join() === ids.slice(1).join(), E.map((e) => e.type));
  t("F2 섞인 HTML - 위에서 아래로 16px 사이 · 겹치지 않음 · 가운데 맞춤", E[1].y === E[0].y + E[0].h + 16 && E[2].y === E[1].y + E[1].h + 16 && E[0].x === (1280 - E[0].w) / 2 && Math.abs(E[1].x + E[1].w / 2 - 640) <= 8, E.map((e) => [e.x, e.y, e.w, e.h]));
  t("F2 섞인 HTML - 표는 서식 · 병합째(addTableObj 와 같은 변환)", E[1].rows[0].cells[0].fill === "#FFFF00" && E[1].rows[0].cells[0].bold === true && JSON.stringify(E[1].rows[1].cells[0].span) === "[1,2]", E[1].rows);
  t("F2 섞인 HTML - 실행 취소 한 번(기록 1) · 알림 = 개수 · 빠진 그림", A.snaps.n === 1 && A.tl.length === 1 && A.tl[0].includes("표 1개와 글 상자 2개") && A.tl[0].includes("그림 1개는 넣지 않았습니다"), A.tl);
  const B = mk2(), many = Array.from({ length: 6 }, () => ({ kind: "text", text: "줄\n".repeat(8) + "끝" }));
  B.addHtmlParts({ parts: [many[0], { kind: "table", tb }, ...many.slice(1)], images: 0 });
  t("F2 섞인 HTML - 슬라이드보다 길면 위 32px 부터 · 넘친다고 알림", B.SL.elements[0].y === 32 && B.tl[0].includes("슬라이드 아래로 넘쳤습니다"), [B.SL.elements[0].y, B.tl]);
  const it = { kind: "table", x: 0, y: 0, w: 300, h: 60, rows: [["가", "나*"], ["합침", ""]], cells: [[{ b: true, bg: "#FFFF00", size: 12 }, { c: "#FF0000", al: "right", va: "top", size: 12 }], [{ size: 12 }, { size: 12 }]], colW: [100, 200], rowH: [30, 30], spans: [{ r: 1, c: 0, rs: 1, cs: 2 }], rule: "#8A8A8A" };
  const P = B.portableTable(it, { x: 40, y: 48 }, 0.5), c0 = P.rows[0].cells[0], c1 = P.rows[0].cells[1];
  t("F1 다른 화면의 표 → 표 객체 - 자리 · 배율(열 너비 · 행 높이 · 글자 크기) · 선 색", P.type === "table-obj" && P.x === 40 && P.y === 48 && P.w === 150 && P.h === 30 && P.cols.map((c) => c.w).join() === "50,100" && c0.size === 8 && P.style.rule === "#8A8A8A", P);
  { // F8 · F4: 글 조각에 블록이 있으면 서식째(NexaClip.slideText → 요소 필드) · 서식 없는 블록은 전과 같은 글 상자 · 그림 조각 = 그림 요소
    const C = mk2(), rich = [{ id: "p1", type: "p", align: "center", runs: [{ t: "가 " }, { t: "굵게", b: true }] }, { id: "p2", type: "p", align: "center", list: { kind: "bullet", level: 0 }, runs: [{ t: "항목" }] }];
    const plainB = [{ id: "p3", type: "p", runs: [{ t: "서식 없는 글 a*b" }] }];
    C.addHtmlParts({ parts: [{ kind: "text", text: "가 굵게\n항목", blocks: rich }, { kind: "table", tb }, { kind: "text", text: "서식 없는 글 a*b", blocks: plainB }, { kind: "image", src: "assets/images/a.png", w: 300, h: 150 }], images: 0 });
    const [x0, , x2, x3] = C.SL.elements, ref = mk2(); ref.addHtmlParts({ parts: [{ kind: "text", text: "서식 없는 글 a*b" }], images: 0 });
    const runs = Render.runs(x0.text.split("\n")[0]);
    t("F8 섞인 HTML - 서식 있는 글 조각 = 슬라이드 글 표기 + 요소 맞춤 · 목록 글머리 · render.js 가 굵게로 읽는다", x0.type === "text" && x0.text === "가 **굵게**\n• 항목" && x0.align === "center" && runs[1][0] === "굵게" && runs[1][1].bold === true, [x0, runs]);
    const pick = (e) => ({ w: e.w, h: e.h, text: e.text, size: e.size, color: e.color, lineHeight: e.lineHeight, align: e.align, bold: e.bold });
    t("F8 회귀 - 서식 없는 블록 조각 = 블록 없는 조각과 같은 글 상자(글 · 크기 · 색 · 높이)", JSON.stringify(pick(x2)) === JSON.stringify(pick(ref.SL.elements[0])), [pick(x2), pick(ref.SL.elements[0])]);
    t("F4 섞인 HTML - 그림 조각 = 그림 요소(주소 · 크기) · 알림에 그림 수 · 실행 취소 한 번", x3.type === "image" && x3.src === "assets/images/a.png" && x3.w === 300 && x3.h === 150 && C.snaps.n === 1 && C.tl[0].startsWith("표 1개, 글 상자 2개, 그림 1개를 차례로"), [x3, C.tl]);
  }
  t("F1 다른 화면의 표 → 표 객체 - 칸 서식(채움 · 굵게 · 글자색 · 맞춤 · 세로 맞춤) · 병합 · 슬라이드 표기 막음(*)", c0.fill === "#FFFF00" && c0.bold && c1.color === "#FF0000" && c1.align === "right" && c1.valign === "top" && JSON.stringify(P.rows[1].cells[0].span) === "[1,2]" && c1.v === "나*\u200a", P.rows);
}
{ // 9) 칸 테두리 '선 적용'(PG-134 ④) - 고른 범위 → 공용 변 계산(NexaTable.borderSides) → 렌더 표 borders 여섯째 자리 · 표 객체 칸 bd 셋째 자리
  const J = JSON.stringify, o = mk(); sel(o, "t1", [[1, 1], [1, 2], [2, 1], [2, 2]]);
  o.F.cellBorderApply("box", { w: 2, c: "primary", dash: "dash" });
  t("렌더 표 바깥 - 합친 칸(2,2 2×2)은 왼쪽 위 칸에 · 범위 끝(4행 · 4열)까지 · 종류는 여섯째 자리 · 실행 취소 한 번", J(el(o, "t1").borders) === J([[1, 1, "TL", "primary", 2, "dash"], [1, 2, "T", "primary", 2, "dash"], [2, 1, "L", "primary", 2, "dash"], [2, 2, "BR", "primary", 2, "dash"]]) && o.F.snaps === 1, el(o, "t1").borders);
  const g = Render.tableGrid(el(o, "t1"));
  t("렌더 표 바깥 - 격자 칸 bd 에 종류 · 덮인 칸은 없음", J(g.cells[2][2].bd) === J({ B: ["primary", 2, "dash"], R: ["primary", 2, "dash"] }) && !g.cells[3][3].bd, [g.cells[2][2].bd, g.cells[3][3].bd]);
  const o2 = mk(); el(o2, "t1").borders = [[1, 1, "TBLR", "s1", 1], [null, 1, "L"]]; sel(o2, "t1", [[1, 1]]);
  o2.F.cellBorderApply("top", { w: 1, c: "", dash: "" });
  t("렌더 표 위 · 실선 - 같은 칸 옛 항목에서 그 변만 빼고 덧붙임 · 줄 전체 항목은 그대로 · 실선은 다섯 자리(옛 표기)", J(el(o2, "t1").borders) === J([[1, 1, "BLR", "s1", 1], [null, 1, "L"], [1, 1, "T", "", 1]]), el(o2, "t1").borders);
  o2.F.cellBorderApply("clear", {});
  t("렌더 표 지우기 = 예전 '테두리 지우기'(고른 칸 항목 모두 · 줄 전체 항목은 남음)", J(el(o2, "t1").borders) === J([[null, 1, "L"]]) && o2.F.snaps === 2, el(o2, "t1").borders);
  const o3 = mk(); delete el(o3, "t2").style.gridLines; sel(o3, "t2", [[0, 0], [0, 1]]); el(o3, "t2").borders = [[0, 0, "TB", "s2", 1]];
  o3.F.cellBorderApply("all", { w: 3, c: "", dash: "dot" });
  const r0 = el(o3, "t2").rows[0].cells, D = ["#ECE8E8", 3, "dot"];
  t("표 객체 모두 · 점선 - 칸 bd 네 변(색 없음 = 표 rule) · 칸 서식 유지 · 글 칸은 객체로 · 덧씌우기에서 그 변 빠짐", J(r0[0].bd) === J({ T: D, B: D, L: D, R: D }) && r0[0].fill === "#2F4250" && r0[1].v === "나" && J(r0[1].bd) === J({ T: D, B: D, L: D, R: D }) && !el(o3, "t2").borders && o3.F.snaps === 1, [r0, el(o3, "t2").borders]);
  const o4 = mk(); delete el(o4, "t2").style.gridLines; sel(o4, "t2", [[0, 0], [0, 1]]); el(o4, "t2").rows[0].cells[0].bd = { T: ["s1", 1] };
  o4.F.cellBorderApply("inner", { w: 1.5, c: "#FF0000", dash: "" });
  const q = el(o4, "t2").rows[0].cells, gq = Render.tableGrid(el(o4, "t2"));
  t("표 객체 안쪽 · 실선 - 맞닿은 변만 · 옛 bd 변은 남음 · 실선은 두 자리", J(q[0].bd) === J({ T: ["s1", 1], R: ["#FF0000", 1.5] }) && J(q[1].bd) === J({ L: ["#FF0000", 1.5] }), [q[0].bd, q[1].bd]);
  t("표 객체 안쪽 - 격자 칸 bd 그대로", J(gq.cells[0][0].bd) === J({ T: ["s1", 1], R: ["#FF0000", 1.5] }), gq.cells[0][0].bd);
  const o6 = mk(); sel(o6, "t2", [[0, 0], [0, 1]]); o6.F.cellBorderApply("inner", { w: 2, c: "primary", dash: "dash" });
  const g6 = Render.tableGrid(el(o6, "t2"));
  t("격자(gridLines)를 켠 표 객체 = 덧씌우기 borders 에(격자가 칸 bd 를 덮으므로) · 격자 위에 보임", J(el(o6, "t2").borders) === J([[0, 0, "R", "primary", 2, "dash"], [0, 1, "L", "primary", 2, "dash"]]) && !el(o6, "t2").rows[0].cells[0].bd && J(g6.cells[0][0].bd.R) === J(["primary", 2, "dash"]) && J(g6.cells[0][0].bd.B) === J(["#ECE8E8", 1]), [el(o6, "t2").borders, g6.cells[0][0].bd]);
  const o5 = mk(); sel(o5, "t1", [[0, 0]]); o5.F.cellBorderApply("inner", { w: 1, c: "", dash: "dash" });
  t("한 칸 안쪽 = 걸 변 없음 - 바꾸지 않고 실행 취소 기록도 없음", !el(o5, "t1").borders && o5.F.snaps === 0, el(o5, "t1").borders);
  // PG-192 - 아래 예전 항목(모든 변 · 위 · … · 굵은 선 위)도 같은 함수(each:<변>) - 격자 켠 표 객체는 덧씌우기에 걸려 보이고 · 꺼진 표 객체 · 렌더 표는 전과 같은 자리 · 같은 값
  const OV = ["outline-variant", 1];
  const p1 = mk(); sel(p1, "t2", [[0, 0], [0, 1]]); el(p1, "t2").rows[0].cells[0].bd = { L: ["s1", 1] };
  p1.F.cellBorderApply("each:TBLR", { w: 1, c: "outline-variant", dash: "" });
  const gp1 = Render.tableGrid(el(p1, "t2"));
  t("PG-192 격자 켠 표 객체 '모든 변' = 덧씌우기 borders 에(칸의 옛 bd 는 지움) · 격자 위에 보임 · 실행 취소 한 번", J(el(p1, "t2").borders) === J([[0, 0, "TBLR", "outline-variant", 1], [0, 1, "TBLR", "outline-variant", 1]]) && !el(p1, "t2").rows[0].cells[0].bd && typeof el(p1, "t2").rows[0].cells[1] === "string" && J(gp1.cells[0][0].bd) === J({ B: OV, R: OV, T: OV, L: OV }) && J(gp1.cells[0][1].bd.B) === J(OV) && p1.F.snaps === 1, [el(p1, "t2").borders, gp1.cells[0][0].bd]);
  p1.F.cellBorderApply("each:T", { w: 2, c: "primary", dash: "" });
  t("PG-192 격자 켠 표 객체 '굵은 선(2px) 위' = 그 칸의 덧씌우기 다른 변은 지우고 위만(예전 뜻)", J(el(p1, "t2").borders) === J([[0, 0, "T", "primary", 2], [0, 1, "T", "primary", 2]]) && J(Render.tableGrid(el(p1, "t2")).cells[0][0].bd.T) === J(["primary", 2]), el(p1, "t2").borders);
  el(p1, "t2").rows[0].cells[0] = { v: "가", bd: { T: ["s2", 1] } };
  p1.F.cellBorderApply("clear", {});
  t("PG-192 격자 켠 표 객체 '테두리 지우기' = 덧씌우기 · 칸 bd 두 곳 모두에서 지움(격자는 남음)", !el(p1, "t2").borders && !el(p1, "t2").rows[0].cells[0].bd && J(Render.tableGrid(el(p1, "t2")).cells[0][0].bd) === J({ B: ["#ECE8E8", 1], R: ["#ECE8E8", 1], T: ["#ECE8E8", 1], L: ["#ECE8E8", 1] }) && p1.F.snaps === 3, [el(p1, "t2").borders, el(p1, "t2").rows[0].cells[0]]);
  const p2 = mk(); delete el(p2, "t2").style.gridLines; sel(p2, "t2", [[0, 0], [0, 1]]); el(p2, "t2").rows[0].cells[0].bd = { L: ["s1", 1] };
  p2.F.cellBorderApply("each:TBLR", { w: 1, c: "outline-variant", dash: "" });
  const r2 = el(p2, "t2").rows[0].cells;
  t("PG-192 격자 끈 표 객체 '모든 변' = 전과 같이 칸 bd(옛 bd 를 갈아 끼움 · outline-variant 1px) · 덧씌우기 없음", J(r2[0].bd) === J({ T: OV, B: OV, L: OV, R: OV }) && J(r2[1].bd) === J({ T: OV, B: OV, L: OV, R: OV }) && r2[0].fill === "#2F4250" && !el(p2, "t2").borders, [r2, el(p2, "t2").borders]);
  const p3 = mk(); el(p3, "t1").borders = [[1, 1, "BL", "s1", 1], [null, 1, "L"]]; sel(p3, "t1", [[1, 1], [2, 2], [2, 3], [3, 2], [3, 3]]);
  p3.F.cellBorderApply("each:T", { w: 1, c: "", dash: "" });
  t("PG-192 렌더 표 '위' = 전과 같은 항목 [r, c, 변, \"\", 1] · 그 칸의 옛 항목은 갈아 끼움 · 줄 전체 항목은 남음 · 합친 칸은 왼쪽 위 칸 하나", J(el(p3, "t1").borders) === J([[null, 1, "L"], [1, 1, "T", "", 1], [2, 2, "T", "", 1]]), el(p3, "t1").borders);
}
{ const J = JSON.stringify; // 칸 나누기(PG-134 ④) - 공용 계획(NexaTable.splitCell)을 두 모형에 적은 결과
  const sum = (a) => a.reduce((x, v) => x + v, 0), near = (a, b) => Math.abs(a - b) < 0.01;
  const o = mk(), t1 = el(o, "t1"), g0 = Render.tableGrid(t1); t1.borders = [[2, 1, "T", "primary", 2], [null, 1, "LR"], [1, 0, "B"]];
  const P = o.F.splitPlan(t1, 1, 0, 3, 2), x = o.F.tableSplit(t1, P), g = Render.tableGrid(x);
  t("렌더 표 나누기 3열 × 2행 - 그대로 렌더 표 · 5행 × 6열 · 글은 첫 조각 · 다른 줄 글은 새 첫 줄로", x === t1 && x.type === "table" && x.rows.length === 5 && x.rows.every((r) => r.length === 6) && x.rows[1][0] === "a1" && x.rows[1][1] === "" && x.rows[1][3] === "a2" && x.rows[0][3] === "머리2" && x.rows[3][3] === "b2" && x.rows[4][4] === "c3", x.rows);
  t("렌더 표 나누기 - 표 크기 그대로(열 너비 합 · 행 높이 합) · 가른 열 = 3등분 · 가른 행 = 2등분 · 다른 줄 크기 그대로", near(sum(g.colW), sum(g0.colW)) && near(sum(g.rowH), sum(g0.rowH)) && [0, 1, 2].every((j) => near(g.colW[j], g0.colW[0] / 3)) && near(g.colW[3], g0.colW[1]) && near(g.rowH[1], g0.rowH[1] / 2) && near(g.rowH[2], g0.rowH[1] / 2) && near(g.rowH[0], g0.rowH[0]), [g.colW, g.rowH]);
  t("렌더 표 나누기 - 병합 = 계획 · 옛 병합은 새 번호로(2,2 → 3,4) · 같은 열 · 행 칸은 합친 칸", J(o.F.tblMerges(x)) === J(P.merges) && P.merges.some((m) => m.r === 3 && m.c === 4 && m.rs === 2 && m.cs === 2) && P.merges.some((m) => m.r === 0 && m.c === 0 && m.cs === 3), x.merge);
  t("렌더 표 나누기 - 덧씌우기 번호 옮김(채움 2,1 → 3,3 · 테두리 2,1 → 3,3 · 줄 전체 null 그대로) · 원래 칸 (1,0) 테두리는 조각마다 복제", J(x.cellFill) === J([[3, 3, "#FFEE00"]]) && J(x.borders.slice(0, 3)) === J([[3, 3, "T", "primary", 2], [null, 3, "LR"], [1, 0, "B"]]) && J(x.borders.slice(3).map((b) => [b[0], b[1], b[2]])) === J([[1, 1, "B"], [1, 2, "B"], [2, 0, "B"], [2, 1, "B"], [2, 2, "B"]]), x.borders);
  const o2 = mk(), P2 = o2.F.splitPlan(el(o2, "t1"), 0, 1, 1, 2), x2 = o2.F.tableSplit(el(o2, "t1"), P2);
  t("렌더 표 머리 행을 아래로 나누기 = 표 객체로 바꿈(새 행도 머리) · 알림", x2.type === "table-obj" && o2.SL.elements[0] === x2 && x2.rows.length === 5 && x2.rows[1].header === true && x2.rows[0].cells[1] && /머리 행을 나누려고/.test(o2.F.toasts.join(" ")), [x2.rows[1], o2.F.toasts]);
  const o3 = mk(), t2 = el(o3, "t2"), h0 = Render.tableGrid(t2), P3 = o3.F.splitPlan(t2, 0, 0, 2, 2), x3 = o3.F.tableSplit(t2, P3), h = Render.tableGrid(x3);
  t("표 객체 나누기 2×2 - 열 w 100 → 50 · 50 · 행 h 30 → 15 · 15 · 표 크기 그대로", J(x3.cols.map((c) => c.w)) === J([50, 50, 150, 50]) && J(x3.rows.map((r) => r.h)) === J([15, 15, 30, 30]) && near(sum(h.colW), sum(h0.colW)) && near(sum(h.rowH), sum(h0.rowH)), [x3.cols, x3.rows.map((r) => r.h)]);
  const c = x3.rows;
  t("표 객체 나누기 - 글은 첫 조각 · 다른 조각은 칸 서식 복제(채움 · 글자색 · 굵게) · 글 없음", o3.F.cellVal(c[0].cells[0]) === "가" && [c[0].cells[1], c[1].cells[0], c[1].cells[1]].every((y) => y.v === "" && y.fill === "#2F4250" && y.color === "#FFFFFF" && y.bold === true && !y.span), c.slice(0, 2).map((r) => r.cells));
  t("표 객체 나누기 - 같은 행 · 열의 다른 칸은 span(나 = 2행 · 라 = 2열) · 계획의 병합과 같음 · 머리글 없음 표는 새 행도 머리 아님", J(c[0].cells[2].span) === J([2, 1]) && J(c[2].cells[0].span) === J([1, 2]) && J(o3.F.tblMerges(x3)) === J(P3.merges) && !("header" in c[1]), [c[0].cells[2], c[2].cells[0]]);
  const o4 = mk(), P4 = o4.F.splitPlan(el(o4, "t1"), 3, 3, 2, 2), x4 = o4.F.tableSplit(el(o4, "t1"), P4);
  t("합친 칸(2×2)을 2×2 = 줄이 늘지 않고 병합만 풀린다", x4.rows.length === 4 && x4.rows[0].length === 4 && !x4.merge && x4.rows[2][2] === "b3", [x4.rows, x4.merge]);
  const o5 = mk(), wide = el(o5, "t1"); wide.rows = wide.rows.map((r) => Array.from({ length: 19 }, (_, j) => r[j] || "")); wide.colW = Array(19).fill(1);
  t("한도 - 19열 표의 칸을 3열로 = 21열 → 나누지 않고 알림", o5.F.splitPlan(wide, 1, 0, 3, 1) === null && /20열까지/.test(o5.F.toasts.join(" ")) && o5.F.splitPlan(wide, 1, 0, 2, 1) !== null, o5.F.toasts);
}
{ const J = JSON.stringify; // 칸 나누기 무작위(시드 99) - 렌더 표 · 표 객체 모두 표 크기 · 병합 = 계획 · 옛 칸 글이 새 첫 줄 자리에
  let seed = 99; const rnd = () => ((seed = (seed * 1103515245 + 12345) % 2147483648) / 2147483648), ri = (k) => Math.floor(rnd() * k), bad = [];
  for (let k = 0; k < 600; k++) {
    const o = mk(), nr = 1 + ri(5), nc = 1 + ri(5), t1 = el(o, "t1"), own = Array.from({ length: nr }, () => Array(nc).fill(0)), ms = [];
    t1.rows = Array.from({ length: nr }, (_, i) => Array.from({ length: nc }, (_, j) => `${i}.${j}`)); t1.colW = Array.from({ length: nc }, () => 1 + ri(3)); if (ri(2)) t1.rowH = Array.from({ length: nr }, () => 1 + ri(3)); else delete t1.rowH; delete t1.cellFill;
    for (let q = ri(3); q > 0; q--) { const r = ri(nr), c = ri(nc), rs = 1 + ri(nr - r), cs = 1 + ri(nc - c); let free = rs * cs > 1; for (let i = r; i < r + rs; i++) for (let j = c; j < c + cs; j++) if (own[i][j]) free = false; if (!free) continue; for (let i = r; i < r + rs; i++) for (let j = c; j < c + cs; j++) own[i][j] = 1; ms.push([r, c, rs, cs]); }
    if (ms.length) t1.merge = ms; else delete t1.merge;
    if (ri(2)) { const x0 = Render.tableToObj(t1); o.SL.elements[0] = x0; }
    const e = o.SL.elements[0], g0 = Render.tableGrid(e), r = ri(nr), c = ri(nc), n2 = 1 + ri(3), m2 = 1 + ri(3), P = o.F.splitPlan(e, r, c, n2, m2); if (!P) { bad.push(["plan", k]); continue; }
    const tl = new Set(NexaTable.gridBoxes(nr, nc, o.F.tblMerges(e)).map((b) => `${b.r},${b.c}`)), txt = g0.cells.map((row) => row.map((y) => y.text));
    const x = o.F.tableSplit(e, P), g = Render.tableGrid(x), sm = (a) => a.reduce((p, v) => p + v, 0);
    const okSize = Math.abs(sm(g.colW) - sm(g0.colW)) < 0.01 && Math.abs(sm(g.rowH) - sm(g0.rowH)) < 0.01 && g.colW.length === P.cols && g.rowH.length === P.rows;
    const okText = [...tl].every((key) => { const [i, j] = key.split(",").map(Number); return g.cells[P.rowAt[i]][P.colAt[j]].text === txt[i][j]; });
    const okLine = P.colFrom.every((o2, j) => P.colFrom.filter((y) => y === o2).length > 1 || Math.abs(g.colW[j] - g0.colW[o2]) < 0.01);
    if (!okSize || !okText || !okLine || J(o.F.tblMerges(x)) !== J(P.merges)) bad.push({ k, nr, nc, ms, r, c, n2, m2, obj: e.type, okSize, okText, okLine });
  }
  t("칸 나누기 무작위 600(두 모형) - 표 크기 · 안 가른 줄 크기 그대로 · 병합 = 계획 · 글 자리", bad.length === 0, bad.slice(0, 2));
}
{ const J = JSON.stringify; // 행 정렬(PG-134 ④) - 공용 sortRows 를 두 모형에 적은 결과
  const o = mk(), t1 = el(o, "t1"); delete t1.merge; t1.rows = [["머리", "값"], ["b", "10"], ["a", ""], ["c", "9"]]; t1.rowH = [1, 2, 3, 4]; t1.cellFill = [[1, 0, "#f00"], [null, 1, "#0f0"]]; t1.borders = [[3, 0, "T"], ["*", 0, "B"]];
  const r = o.F.tableSortRows(t1, 1, false);
  t("렌더 표 오름차순(수) - 머리 행 그대로 · 빈 칸 끝 · 행 높이 · 덧씌우기 행 번호가 따라감 · 줄 전체 항목 그대로", r === true && J(t1.rows) === J([["머리", "값"], ["c", "9"], ["b", "10"], ["a", ""]]) && J(t1.rowH) === J([1, 4, 2, 3]) && J(t1.cellFill) === J([[2, 0, "#f00"], [null, 1, "#0f0"]]) && J(t1.borders) === J([[1, 0, "T"], ["*", 0, "B"]]), [t1.rows, t1.rowH, t1.cellFill, t1.borders]);
  t("렌더 표 글 오름 → 내림 · 이미 그 차례면 same", o.F.tableSortRows(t1, 0, false) === true && J(t1.rows.map((x) => x[0])) === J(["머리", "a", "b", "c"]) && o.F.tableSortRows(t1, 0, true) === true && J(t1.rows.map((x) => x[0])) === J(["머리", "c", "b", "a"]) && o.F.tableSortRows(t1, 0, true) === "same", t1.rows);
  const o2 = mk(), n0 = J(el(o2, "t1"));
  t("합친 칸이 있는 표 = 정렬하지 않고 알림(표 그대로)", o2.F.tableSortRows(el(o2, "t1"), 0, false) === false && J(el(o2, "t1")) === n0 && /합친 칸이 있는 표는 정렬할 수 없습니다/.test(o2.F.toasts.join(" ")), o2.F.toasts);
  const o3 = mk(), t2 = el(o3, "t2");
  t("표 객체(머리글 없음) 내림차순 - 행 객체째(칸 서식 · 높이) 옮김", o3.F.tableSortRows(t2, 0, true) === true && J(t2.rows.map((x) => o3.F.cellVal(x.cells[0]))) === J(["사", "라", "가"]) && t2.rows[2].cells[0].fill === "#2F4250" && !("header" in t2.rows[0]), t2.rows);
  const o4 = mk(), t4 = el(o4, "t2"); delete t4.style.header; t4.rows[1].h = 50;
  t("표 객체(첫 행 머리글) - 머리 행 그대로 · 본문만 정렬", o4.F.tableSortRows(t4, 0, true) === true && J(t4.rows.map((x) => o4.F.cellVal(x.cells[0]))) === J(["가", "사", "라"]) && t4.rows[2].h === 50, t4.rows);
  const o5 = mk(), t5 = el(o5, "t2"); delete t5.style.header; t5.rows[0].header = false;
  t("표 객체(첫 행 header:false) 내림차순 - 새 첫 행이 머리로 보이지 않게 header:false", o5.F.tableSortRows(t5, 0, true) === true && t5.rows[0].header === false && Render.tableGrid(t5).cells[0][0].head === false, t5.rows[0]);
}
console.log(`RESULT ${fail ? "FAIL" : "PASS"}`); process.exit(fail);
