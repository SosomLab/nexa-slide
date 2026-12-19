// 표 칸 합치기 · 범위 붙여넣기(PG-134 ④) - 공용 계산(nexa-table.js mergeTargets · mergePlan · pastePlan)과 슬라이드 표 연결(studio.js cellMergeCells · cellMergeWith · cellUnmerge · cellsPasteBlock),
//   페이지 mergeTargets 가 공용으로 바뀐 뒤에도 예전 결과와 같은지(무작위 표 - 시드 134).
//   ① 공용: 오른쪽 · 아래 이웃 · N×M 합치기 · 반쯤 걸친 병합까지 넓히기 · 띄엄띄엄 거절 · 붙여넣기 배치(넘침 늘리기 · 상한 · 열 안 늘림 · 한 칸 채우기 · 병합 실어 옴 · 가려진 자리)
//   ② 페이지: 새 mergeTargets = 옛 mergeTargets(무작위 합치기 뒤 모든 칸)
//   ③ 슬라이드: 렌더 표 · 표 객체에서 합치기(글 모음) · 풀기 · 복사한 범위(합친 칸 포함) 붙이기 · 밖 HTML 표(rs/cs) 붙이기 · 복사 모형(Render.tableGrid merge → 공용 spans)
// 실행: node studio/tests/table_cells_plan_check.js
const fs = require("fs"), path = require("path");
const dir = path.join(__dirname, "..");
global.window = global;
for (const f of ["render.js", "nexa-table.js", "nexa-rich.js", "nexa-clip.js"]) require(path.join(dir, f));
const Render = global.Render, NT = global.NexaTable;
let fail = 0, n = 0; const t = (name, c, d) => { n++; console.log((c ? "PASS " : "FAIL ") + name + (c || d === undefined ? "" : " :: " + JSON.stringify(d))); if (!c) fail = 1; };
const J = JSON.stringify;

// ---------------------------------------------------------------- ① 공용 계산
{
  const ms = [{ r: 1, c: 1, rs: 2, cs: 2 }];
  const m = NT.mergeTargets(4, 4, ms, 1, 0);
  t("이웃 - (1,0) 오른쪽은 2행짜리 합친 칸과 행 수가 달라 없음 · 아래 (2,0)", m.right === null && J(m.below) === J({ r: 2, c: 0, rs: 1, cs: 1 }), m);
  const m2 = NT.mergeTargets(4, 4, ms, 2, 2);
  t("이웃 - 합친 칸 안 자리 → 그 칸 상자 · 오른쪽 없음(행 수 다름) · 아래 없음(열 수 다름)", J(m2.box) === J(ms[0]) && m2.right === null && m2.below === null, m2);
  const m3 = NT.mergeTargets(4, 4, [{ r: 1, c: 1, rs: 2, cs: 1 }, { r: 1, c: 2, rs: 2, cs: 1 }], 1, 1);
  t("이웃 - 행 수가 같은 오른쪽 합친 칸은 합칠 수 있음", J(m3.right) === J({ r: 1, c: 2, rs: 2, cs: 1 }), m3);
  t("이웃 - 표 밖 자리 = null", NT.mergeTargets(2, 2, [], 2, 0) === null);

  const p = NT.mergePlan([[0, 0], [0, 1], [0, 2], [1, 0], [1, 1], [1, 2]], []);
  t("N×M 합치기 - 2×3 한 번에 · 글 모을 차례 = 읽는 순서", p.reason === "" && J(p.box) === J({ r: 0, c: 0, rs: 2, cs: 3 }) && J(p.from) === J([[0, 0], [0, 1], [0, 2], [1, 0], [1, 1], [1, 2]]) && J(p.merges) === J([p.box]), p);
  const p2 = NT.mergePlan([[0, 1], [1, 1]], [{ r: 1, c: 1, rs: 2, cs: 2 }, { r: 3, c: 0, rs: 1, cs: 2 }]);
  t("반쯤 걸친 병합 - (0,1)~(1,1) 이 2×2 병합에 걸치면 그 병합까지 넓혀 3×2 · 걸친 옛 병합은 없어지고 다른 병합은 남음", p2.reason === "" && J(p2.box) === J({ r: 0, c: 1, rs: 3, cs: 2 }) && J(p2.merges) === J([{ r: 3, c: 0, rs: 1, cs: 2 }, p2.box]) && J(p2.from) === J([[0, 1], [0, 2], [1, 1]]), p2);
  t("띄엄띄엄(ㄱ자) 고름 = 거절 rect", NT.mergePlan([[0, 0], [0, 1], [1, 1]], []).reason === "rect");
  t("합친 칸 하나 + 옆 칸(덮인 자리 없이) = 사각형으로 인정", NT.mergePlan([[0, 0], [0, 2], [1, 2]], [{ r: 0, c: 0, rs: 2, cs: 2 }]).reason === "");
  t("한 칸 = one · 빈 고름 = none", NT.mergePlan([[2, 2]], []).reason === "one" && NT.mergePlan([], []).reason === "none");
  t("합친 칸 하나만 = one(이미 합침 - 넓어지지 않음)", NT.mergePlan([[1, 1], [2, 2]], [{ r: 1, c: 1, rs: 2, cs: 2 }]).reason === "one");

  const R = (r0, c0, r1, c1) => ({ r0, c0, r1, c1 });
  const q = NT.pastePlan(2, 3, R(2, 2, 2, 2), 3, 3, {});
  t("붙여넣기 - 표 끝을 넘으면 행 · 열을 늘림(3×3 → 4×5) · 자리 6개", q.rows === 4 && q.cols === 5 && q.put.length === 6 && !q.clipped && J(q.put[5]) === J([3, 4, 1, 2]) && !q.fill, q);
  const q2 = NT.pastePlan(2, 3, R(2, 2, 2, 2), 3, 3, { grow: { r: true, c: false } });
  t("붙여넣기 - 열을 늘리지 않으면(페이지 규칙) 넘친 열은 버림 · clipped", q2.rows === 4 && q2.cols === 3 && q2.put.length === 2 && q2.clipped, q2);
  const q3 = NT.pastePlan(5, 2, R(0, 0, 0, 0), 2, 2, { max: { r: 3, c: 30 } });
  t("붙여넣기 - 상한(3행)까지만 늘리고 나머지는 버림", q3.rows === 3 && q3.put.length === 6 && q3.clipped, q3);
  const q4 = NT.pastePlan(1, 1, R(0, 0, 1, 2), 4, 4, { ms: [{ r: 0, c: 1, rs: 2, cs: 1 }] });
  t("한 칸짜리 = 고른 범위 모두 채움 · 합친 칸에 가려진 (1,1) 은 건너뜀 · 표 크기 · 병합 그대로", q4.fill && q4.rows === 4 && q4.cols === 4 && J(q4.put.map((x) => x.slice(0, 2))) === J([[0, 0], [0, 1], [0, 2], [1, 0], [1, 2]]) && !q4.mergesChanged, q4.put);
  const q5 = NT.pastePlan(1, 1, R(0, 0, 1, 1), 4, 4, { sel: [[0, 0], [3, 3]] });
  t("한 칸짜리 - 고른 칸 목록(Ctrl 로 띄엄띄엄)이 있으면 그 칸들만", J(q5.put) === J([[0, 0, 0, 0], [3, 3, 0, 0]]), q5.put);
  const q6 = NT.pastePlan(2, 2, R(1, 1, 1, 1), 4, 4, { ms: [{ r: 1, c: 1, rs: 1, cs: 2 }] });
  t("묶음에 병합 없음 - 표의 병합 그대로 · 가려진 (1,2) 건너뜀(페이지와 같다)", !q6.mergesChanged && J(q6.put.map((x) => x.slice(0, 2))) === J([[1, 1], [2, 1], [2, 2]]), q6.put);
  const q7 = NT.pastePlan(2, 3, R(1, 0, 1, 0), 4, 4, { ms: [{ r: 0, c: 0, rs: 2, cs: 1 }, { r: 3, c: 3, rs: 1, cs: 1 }, { r: 0, c: 3, rs: 2, cs: 1 }], spans: [{ r: 0, c: 1, rs: 2, cs: 2 }] });
  t("묶음에 병합 있음 - 붙인 범위(1,0)~(2,2)에 걸친 옛 병합 (0,0) 은 없애고 · 밖의 병합은 남고 · 묶음 병합을 그 자리(1,1 2×2)에", q7.mergesChanged && J(q7.merges) === J([{ r: 3, c: 3, rs: 1, cs: 1 }, { r: 0, c: 3, rs: 2, cs: 1 }, { r: 1, c: 1, rs: 2, cs: 2 }]), q7.merges);
  t("묶음에 병합 있음 - 병합 안의 가려진 자리도 비우려고 자리 6개 모두", q7.put.length === 6, q7.put);
  const q8 = NT.pastePlan(2, 3, R(0, 2, 0, 2), 3, 3, { spans: [{ r: 0, c: 1, rs: 2, cs: 2 }], grow: { r: true, c: false } });
  t("묶음 병합이 표 끝에서 잘림 - 1열짜리가 되면 rs 만 남음 · 아예 밖이면 버림", J(q8.merges) === J([]) && q8.clipped, q8.merges);
  const q9 = NT.pastePlan(2, 3, R(0, 1, 0, 1), 3, 3, { spans: [{ r: 0, c: 1, rs: 2, cs: 2 }], grow: { r: true, c: false } });
  t("묶음 병합 잘림 - (0,2) 2×1 로", J(q9.merges) === J([{ r: 0, c: 2, rs: 2, cs: 1 }]), q9.merges);
}

// ---------------------------------------------------------------- ② 페이지 mergeTargets(공용으로 바꿈) = 옛 규칙
{
  const src = fs.readFileSync(path.join(dir, "page.js"), "utf8");
  const P = require(path.join(dir, "page-render.js")), NP = P.tableGrid ? P : (globalThis.NexaPage || P.NexaPage);
  const fn = (name) => { const i = src.indexOf("  function " + name + "("); if (i < 0) throw new Error("없음 " + name); let d = 0, j = src.indexOf("{", i); for (; j < src.length; j++) { if (src[j] === "{") d++; else if (src[j] === "}") { d--; if (!d) break; } } return src.slice(i, j + 1); };
  const code = `
    const T = { isText: (p) => p && p.type === "p" }, P = NP; let seq = 0;
    const rid = (p) => p + (++seq), newPara = () => ({ id: rid("p"), type: "p", runs: [] }), newCell = () => ({ id: rid("n"), blocks: [newPara()] }); let TB = null; const changeTable = (tid, f) => { TB = f(TB); }, setTB = (x) => { TB = x; };
    const tableGrid = (t) => P.tableGrid(t), spanOf = (c) => [c.colspan > 1 ? c.colspan : 1, c.rowspan > 1 ? c.rowspan : 1];
    ${fn("cellBoxes")}
    ${fn("mergeRange")}
    ${fn("mergeTargets")}
    ${fn("splitCell")}
    function oldTargets(t, ri, ci) {
      const g = tableGrid(t), me = g[ri][ci], [cs, rs] = spanOf(me.c);
      const right = g[ri][ci + 1] && g[ri][ci + 1].col === me.col + cs && spanOf(g[ri][ci + 1].c)[1] === rs ? ci + 1 : -1;
      const below = g[ri + rs] ? g[ri + rs].findIndex((x) => x.col === me.col && spanOf(x.c)[0] === cs) : -1;
      return { right, below, belowRow: ri + rs, cs, rs };
    }
    return { cellBoxes, mergeRange, mergeTargets, oldTargets, splitCell, setTB };`;
  const A = new Function("NP", "NexaTable", code)(NP, NT);
  let seed = 134; const rnd = (k) => { seed = (seed * 1103515245 + 12345) % 2147483648; return seed % k; };
  let cmp = 0, diff = [], unm = 0, bad = [];
  const sound = (t) => { const nr = t.rows.length, nc = t.cols.length, seen = Array.from({ length: nr }, () => Array(nc).fill(0)); for (const b of A.cellBoxes(t)) for (let i = 0; i < b.rs; i++) for (let j = 0; j < b.cs; j++) { if (b.r + i >= nr || b.col + j >= nc) return false; seen[b.r + i][b.col + j]++; } return seen.every((r) => r.every((v) => v === 1)); };
  for (let k = 0; k < 3000; k++) {
    const nr = 1 + rnd(5), nc = 1 + rnd(5);
    const tb = { cols: Array(nc).fill(100 / nc), rows: Array.from({ length: nr }, (_, r) => ({ id: "r" + r, cells: Array.from({ length: nc }, (_, c) => ({ id: `k${r}_${c}`, blocks: [{ type: "p", runs: [] }] })) })) };
    for (let z = rnd(4); z > 0; z--) {
      const bx = A.cellBoxes(tb); if (!bx.length) break; const a = bx[rnd(bx.length)], b = bx[rnd(bx.length)];
      const r0 = Math.min(a.r, b.r), r1 = Math.max(a.r + a.rs, b.r + b.rs), c0 = Math.min(a.col, b.col), c1 = Math.max(a.col + a.cs, b.col + b.cs);
      const ids = bx.filter((y) => y.r >= r0 && y.r + y.rs <= r1 && y.col >= c0 && y.col + y.cs <= c1).map((y) => y.c.id);
      A.mergeRange(tb, ids);
    }
    for (let z = 2; z > 0; z--) { const r0 = rnd(nr), r1 = r0 + rnd(nr - r0), c0 = rnd(nc), c1 = c0 + rnd(nc - c0), ids = A.cellBoxes(tb).filter((y) => y.r >= r0 && y.r + y.rs - 1 <= r1 && y.col >= c0 && y.col + y.cs - 1 <= c1).map((y) => y.c.id); if (ids.length > 1) A.mergeRange(tb, ids); }
    const mb = A.cellBoxes(tb).find((y) => y.rs > 1 || y.cs > 1);
    if (mb) { const cp = JSON.parse(JSON.stringify(tb)), ri = cp.rows.findIndex((r) => r.cells.some((c) => c.id === mb.c.id)), ci = cp.rows[ri].cells.findIndex((c) => c.id === mb.c.id), n0 = A.cellBoxes(cp).length; A.setTB(cp); A.splitCell("t", ri, ci, mb.c.id); unm++; if ((!sound(cp) || A.cellBoxes(cp).length !== n0 - 1 + mb.rs * mb.cs) && bad.length < 3) bad.push(mb); }
    tb.rows.forEach((row, ri) => row.cells.forEach((_, ci) => { cmp++; const x = A.mergeTargets(tb, ri, ci), y = A.oldTargets(tb, ri, ci); if (J(x) !== J(y) && diff.length < 3) diff.push({ ri, ci, x, y, rows: tb.rows.map((r) => r.cells.map((c) => [c.colspan || 1, c.rowspan || 1])) }); }));
  }
  t(`페이지 mergeTargets(공용 계산) = 옛 규칙 - 무작위 표 3천 · 칸 ${cmp}개`, !diff.length && cmp > 10000, diff);
  t(`페이지 '병합 풀기'(splitCell) - 무작위 합친 칸 ${unm}개를 풀어도 격자 온전 · 칸 수 = 풀린 만큼`, !bad.length && unm > 300, bad);
}

// ---------------------------------------------------------------- ③ 슬라이드 표(studio.js 의 함수를 떼어 가짜 표로 - slide_cells_check 와 같은 방식)
const src = fs.readFileSync(path.join(dir, "studio.js"), "utf8");
function cut(name) { const i = src.indexOf("function " + name + "("); if (i < 0) throw new Error("없음 " + name); let d = 0; const j = src.indexOf("{", i); for (let k = j; k < src.length; k++) { if (src[k] === "{") d++; else if (src[k] === "}") { d--; if (!d) return src.slice(i, k + 1); } } }
const line = (key) => { const l = src.split("\n").find((x) => x.includes(key)); if (!l) throw new Error("없음 " + key); return l; };
const a = src.indexOf("  const objRows = (el) =>"), b = src.indexOf("  function cellsClearStyle() {");
const body = [
  "const GRID = 8, SW = 1280, SH = 720; let toasts = []; const toast = (m) => { toasts.push(m); };",
  "let snaps = 0; const snapshot = () => { snaps++; }, afterChange = () => {}, drawSel = () => {}, renderFtb = () => {}, renderProps = () => {};",
  "const slide = () => SL, selEl = () => SL.elements.find((x) => x.id === S.sel) || null, textToTable = () => [], startCellEdit = () => {}, fitRows = () => {}, refitTables = () => {}, evenLines = () => {}, cellRowCol = () => {};",
  "const elPortable = (els) => els, elPlain = () => '';",
  line("const clone = (o) =>"), line("const isTbl = (x) =>"), line("const rawText = (t) =>"),
  src.slice(a, b), cut("tableInsert"), cut("shiftOverlays"),
  "return { cellsEl, cellsPart, cellsPasteBlock, cellsPastePart, blockOfEl, blockOfHtml, blockOfTsv, objRows, cellVal, tblMerges, cellMerge, cellMergeCells, cellMergeWith, cellUnmerge, get toasts() { return toasts; }, get snaps() { return snaps; } };",
].join("\n");
const mk = () => {
  const SL = { elements: [
    { id: "t1", type: "table", x: 0, y: 0, w: 400, h: 160, rows: [["h1", "h2", "h3", "h4"], ["a1", "a2", "a3", "a4"], ["b1", "b2", "b3", "b4"], ["c1", "c2", "c3", "c4"]], colW: [1, 1, 1, 1], size: 16, merge: [[2, 2, 2, 2]] },
    { id: "t2", type: "table-obj", x: 0, y: 200, w: 300, h: 90, cols: [{ w: 100 }, { w: 100 }, { w: 100 }], rows: [{ h: 30, cells: [{ v: "가", fill: "#2F4250" }, "나", "다"] }, { h: 30, cells: ["라", "마", "바"] }, { h: 30, cells: ["사", "아", "자"] }], style: { header: false, size: 13, color: "#1F1B1B" } },
  ] };
  const S = { sel: "t1", cell: null };
  const F = new Function("Render", "NexaTable", "NexaClip", "SL", "S", "OBJ", body)(Render, NT, global.NexaClip, SL, S, null);
  return { SL, S, F };
};
const sel = (o, id, cells, anchor) => { o.S.sel = id; o.S.cell = { id, set: new Set(cells.map(([r, c]) => `${r},${c}`)), anchor: anchor || cells[0] }; };
const el = (o, id) => o.SL.elements.find((x) => x.id === id);
const rect = (r0, c0, r1, c1) => { const o = []; for (let r = r0; r <= r1; r++) for (let c = c0; c <= c1; c++) o.push([r, c]); return o; };
{ // 합치기 - 렌더 표 N×M · 글 모음 · 반쯤 걸친 병합
  const o = mk(); sel(o, "t1", rect(0, 0, 1, 2));
  const ok = o.F.cellMergeCells(el(o, "t1"), [...rect(0, 0, 1, 2)]), T = el(o, "t1");
  t("렌더 표 2×3 고른 칸 합치기 - merge [0,0,2,3] · 옛 병합 그대로 · 실행 취소 한 번", ok && J(T.merge) === J([[2, 2, 2, 2], [0, 0, 2, 3]]) && o.F.snaps === 1, T.merge);
  t("합치기 - 글은 읽는 순서로 왼쪽 위 칸에 줄바꿈으로 · 나머지 칸은 빈 글 · 렌더 표 그대로", T.type === "table" && T.rows[0][0] === "h1\nh2\nh3\na1\na2\na3" && T.rows[0][1] === "" && T.rows[1][2] === "", T.rows);
  t("합치기 뒤 합친 칸이 골라짐", o.S.cell.set.size === 1 && o.S.cell.set.has("0,0"));
  const o2 = mk(); sel(o2, "t1", [[1, 2], [2, 2]]);
  o2.F.cellMergeCells(el(o2, "t1"), [[1, 2], [2, 2]]);
  t("반쯤 걸친 병합(2,2 2×2) - 넓혀 (1,2) 3×2 하나로 · 덮였던 b4 · c3 같은 가려진 글은 모으지 않음", J(el(o2, "t1").merge) === J([[1, 2, 3, 2]]) && el(o2, "t1").rows[1][2] === "a3\na4\nb3", el(o2, "t1"));
  const o3 = mk(); sel(o3, "t1", [[0, 0], [0, 1], [1, 1]]);
  t("띄엄띄엄 고름 - 합치지 않고 알림 · 기록 없음", o3.F.cellMergeCells(el(o3, "t1"), [[0, 0], [0, 1], [1, 1]]) === false && o3.F.snaps === 0 && /직사각형/.test(o3.F.toasts[0]) && !el(o3, "t1").merge.some((m) => m[0] === 0));
}
{ // 오른쪽 · 아래 칸과 합치기 - 표 객체 · 풀기
  const o = mk(); sel(o, "t2", [[0, 0]]);
  o.F.cellMergeWith("right"); let R = o.F.objRows(el(o, "t2"));
  t("표 객체 오른쪽 칸과 합치기 - 칸 span [1,2] · 글 '가\\n나' · 서식 그대로", J(R[0].cells[0].span) === J([1, 2]) && R[0].cells[0].v === "가\n나" && R[0].cells[0].fill === "#2F4250" && o.F.cellVal(R[0].cells[1]) === "", R[0].cells);
  sel(o, "t2", [[0, 0]]); o.F.cellMergeWith("below"); R = o.F.objRows(el(o, "t2"));
  t("이어서 아래 칸과 합치기 - 아래 행이 같은 2열을 차지하지 않으면(1열짜리 두 칸) 합치지 않음", J(R[0].cells[0].span) === J([1, 2]) && o.F.snaps === 1, R[0].cells[0]);
  sel(o, "t2", [[1, 0], [1, 1]]); o.F.cellMergeCells(el(o, "t2"), [[1, 0], [1, 1]]);
  sel(o, "t2", [[0, 0]]); o.F.cellMergeWith("below"); R = o.F.objRows(el(o, "t2"));
  t("아래도 2열 합친 칸이면 아래 칸과 합치기 - span [2,2] · 글 모음", J(R[0].cells[0].span) === J([2, 2]) && R[0].cells[0].v === "가\n나\n라\n마" && J(o.F.tblMerges(el(o, "t2"))) === J([{ r: 0, c: 0, rs: 2, cs: 2 }]), R.map((r) => r.cells));
  sel(o, "t2", [[1, 1]]); o.F.cellUnmerge(); R = o.F.objRows(el(o, "t2"));
  t("병합 풀기 - 합친 칸 안 아무 자리 · span 없어짐 · 글은 왼쪽 위 · 풀린 네 칸이 골라짐", !o.F.tblMerges(el(o, "t2")).length && R[0].cells[0].v === "가\n나\n라\n마" && o.S.cell.set.size === 4, [R[0].cells[0], [...o.S.cell.set]]);
  sel(o, "t2", [[0, 0], [0, 1]]); o.F.cellMerge(); sel(o, "t2", [[0, 1]]); o.F.cellMerge();
  t("서식 줄 ⊞ = 여러 칸이면 합치고 · 합친 칸 하나면 풀기", !o.F.tblMerges(el(o, "t2")).length && o.F.snaps === 6, o.F.snaps);
}
{ // 범위 복사 → 붙여넣기(합친 칸 실어 옴) · 복사 모형
  const o = mk(); sel(o, "t1", rect(1, 1, 2, 2));
  const x = o.F.cellsEl(el(o, "t1")), g = Render.tableGrid(x);
  t("복사한 범위(합친 칸에 걸침 → 1,1~3,3 3×3) - 표 객체 span [2,2] · 공용 모형 spans 의 근거(Render.tableGrid merge)", x.rows.length === 3 && x.cols.length === 3 && J(x.rows[1].cells[1].span) === J([2, 2]) && J(g.merge) === J([[1, 1, 2, 2]]), [x.rows, g.merge]);
  const model = { kind: "table", x: 0, y: 0, w: 300, h: 90, rows: g.cells.map((r) => r.map((c) => String(c.text))), spans: g.merge.map((m) => ({ r: m[0], c: m[1], rs: m[2], cs: m[3] })) };
  const html = global.NexaClip.tableHtml ? global.NexaClip.tableHtml(model) : "";
  t("공용 모형 → 표 HTML 에 colspan · rowspan(페이지 · 시트 · 밖으로)", /rowspan="?2"?/.test(html) && /colspan="?2"?/.test(html), html.slice(0, 300));
  sel(o, "t2", [[0, 0]]);
  o.F.cellsPastePart([x]); const T = el(o, "t2"), R = o.F.objRows(T);
  t("다른 표 객체(3×3)의 (0,0) 에 붙임 - 병합이 같은 꼴(1,1 2×2)로 · 글 · 표 크기 그대로", J(o.F.tblMerges(T)) === J([{ r: 1, c: 1, rs: 2, cs: 2 }]) && o.F.cellVal(R[0].cells[0]) === "a2" && o.F.cellVal(R[1].cells[1]) === "b3" && o.F.cellVal(R[2].cells[2]) === "" && R.length === 3, R.map((r) => r.cells.map(o.F.cellVal)));
  sel(o, "t2", [[1, 0]]);
  o.F.cellsPastePart([x]); const R2 = o.F.objRows(el(o, "t2"));
  t("(1,0) 에 다시 붙임 - 표가 늘고(4행) · 걸친 옛 병합(1,1)은 없어지고 새 병합 (2,1) 2×2", R2.length === 4 && J(o.F.tblMerges(el(o, "t2"))) === J([{ r: 2, c: 1, rs: 2, cs: 2 }]) && o.F.snaps === 2, o.F.tblMerges(el(o, "t2")));
}
{ // 밖 HTML 표(rs/cs) · 한 칸 채우기 · 글만(TSV)은 병합 그대로
  const o = mk(); sel(o, "t1", [[0, 0]]);
  const tb = { rows: [[{ t: "합침", cs: 2, b: true }, null, { t: "x" }], [{ t: "1" }, { t: "2" }, { t: "3" }]] };
  o.F.cellsPasteBlock(o.F.blockOfHtml(tb), ["fill", "color", "bold", "italic", "align", "valign", "size"]);
  const T = el(o, "t1");
  t("밖 HTML 표의 colspan → (0,0) 1×2 병합 · 굵게라 표 객체로 · 아래 옛 병합(2,2) 그대로", T.type === "table-obj" && J(o.F.tblMerges(T)) === J([{ r: 0, c: 0, rs: 1, cs: 2 }, { r: 2, c: 2, rs: 2, cs: 2 }].sort((p, q) => p.r - q.r)) && o.F.cellVal(o.F.objRows(T)[0].cells[0]) === "합침" && o.F.objRows(T)[0].cells[0].bold === true, o.F.tblMerges(T));
  const o2 = mk(); sel(o2, "t1", rect(1, 1, 3, 3));
  o2.F.cellsPasteBlock(o2.F.blockOfTsv("z"));
  const T2 = el(o2, "t1");
  t("한 칸짜리 글을 3×3 범위에 - 모든 칸 채움 · 합친 칸에 가려진 자리는 건너뜀 · 병합 그대로 · 렌더 표 그대로", T2.type === "table" && T2.rows[1][1] === "z" && T2.rows[2][2] === "z" && T2.rows[3][3] === "c4" && T2.rows[2][3] === "b4" && J(T2.merge) === J([[2, 2, 2, 2]]), T2.rows);
  const o3 = mk(); sel(o3, "t1", [[1, 2]]);
  o3.F.cellsPasteBlock(o3.F.blockOfTsv("p\tq\nr\ts"));
  t("글만(TSV) 2×2 를 (1,2) 에 - 병합 그대로 · 가려진 (2,3) 은 건너뛰고 (1,2) (1,3) (2,2) 만", J(el(o3, "t1").merge) === J([[2, 2, 2, 2]]) && el(o3, "t1").rows[1][2] === "p" && el(o3, "t1").rows[1][3] === "q" && el(o3, "t1").rows[2][2] === "r" && el(o3, "t1").rows[2][3] === "b4", el(o3, "t1").rows);
}
console.log(`${fail ? "실패 있음" : "모두 통과"} (${n}사례)`);
process.exit(fail);
