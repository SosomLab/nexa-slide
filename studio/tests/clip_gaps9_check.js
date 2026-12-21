// 클립보드 P3 3차(feat/clip-gaps9) 단위 검사 - 화면 · 서버 없이 page.js · sheet.js 원문에서 함수를 떼어 node 로 확인.
// ① PG-158(F14) 페이지 표 칸에 HTML 표 붙이기 - 칸 서식(글 서식 · 채움 · 세로 맞춤) 옮김 · 병합은 풀고 왼쪽 위에만 · 버린 것 알림 한 번 · html 없으면 글 격자(전과 같다)
// ② PG-165(F21) 시트 골라 붙여넣기 - spCell 규칙 · 창 항목(pasteMore) · 이 화면 복사의 행/열 바꿈(병합 뒤집기 · 수식 → 값 · 알림) · 서식만 · 수식만 · 빈 칸 건너뛰기 · 실행 취소 한 번
// ③ PG-177 문단 기준 페이지 개체를 다른 문서에 붙일 때 - 복사 때 잰 본문 위끝 기준 y 로 매인 블록 · dy 다시 셈 · 문서 끝 넘음 · 같은 문서 · 잴 수 없음 · 옛 복사는 전처럼
// node clip_gaps9_check.js
const fs = require("fs"), path = require("path"), dir = path.join(__dirname, "..");
let n = 0, bad = 0;
const ok = (name, cond, info) => { n++; if (!cond) { bad++; console.log("  실패", name, info === undefined ? "" : JSON.stringify(info).slice(0, 400)); } };
const srcOf = (file) => fs.readFileSync(path.join(dir, file), "utf8");
function fnOf(src, name) {  // "  function name(" 부터 짝이 맞는 닫는 중괄호까지
  const i = src.indexOf("  function " + name + "("); if (i < 0) throw new Error("없음 " + name);
  let d = 0, j = src.indexOf("{", i);
  for (; j < src.length; j++) { if (src[j] === "{") d++; else if (src[j] === "}") { d--; if (!d) break; } }
  return src.slice(i, j + 1);
}

// ---------------------------------------------------------------- ① PG-158
(function pg158() {
  const src = srcOf("page.js");
  const P = require(path.join(dir, "page-render.js")), NP = P.tableGrid ? P : (globalThis.NexaPage || P.NexaPage);
  require(path.join(dir, "nexa-rich.js")); const R = globalThis.NexaRich;
  const code = `
    let seq = 0; const rid = (p) => p + "_" + (++seq), newPara = () => ({ id: rid("p"), type: "p", runs: [] }), newCell = () => ({ id: rid("c"), blocks: [newPara()] });
    const P = NP, tableGrid = (t) => P.tableGrid(t), spanOf = (c) => [c.colspan > 1 ? c.colspan : 1, c.rowspan > 1 ? c.rowspan : 1];
    const textParas = (text) => String(text).split("\\n").map((line) => ({ id: rid("p"), type: "p", runs: line ? [{ t: line }] : [] }));
    const window = { NexaRich: R, NexaClip }, BASE = "";
    const S = { deck: { blocks: [] }, csel: null }, blocks = () => S.deck.blocks, blockAt = (id) => blocks().find((b) => b.id === id);
    const toasts = [], toast = (m) => toasts.push(m), setCellRange = () => {};
    function changeTable(tid, fn) { const i = blocks().findIndex((b) => b.id === tid); const next = fn(JSON.parse(JSON.stringify(blocks()[i]))); S.deck.blocks = blocks().map((b, k) => (k === i ? next : b)); }
    ${fnOf(src, "cellBoxes")}
    ${fnOf(src, "spanFor")}
    ${fnOf(src, "tAddRow")}
    ${fnOf(src, "gridLooks")}
    ${fnOf(src, "putCellLook")}
    ${fnOf(src, "pasteGrid")}
    return { S, pasteGrid, toasts };`;
  const notes = [], said = new Set();
  const NexaClip = { baseUrl: () => "http://x/", notice: (k, m) => { if (said.has(k)) return false; said.add(k); notes.push(m); return true; } };
  const mk = () => new Function("NP", "R", "NexaClip", code)(NP, R, NexaClip);
  const table = (nr, nc) => ({ id: "t1", type: "table", cols: Array(nc).fill(100 / nc), rows: Array.from({ length: nr }, (_, r) => ({ id: "r" + r, cells: Array.from({ length: nc }, (_, c) => ({ id: `k${r}${c}`, blocks: [{ id: "q", type: "p", runs: [{ t: "old" }] }] })) })) });
  const cell = (S, r, c) => S.deck.blocks[0].rows[r].cells[c];
  const txt = (cl) => (cl.blocks || []).map((b) => (b.runs || []).map((x) => x.t).join("")).join("\n");

  // (a) Excel 꼴 HTML - 굵게 · 색 · 채움 · 가운데 · 세로 가운데
  const xl = `<table><tr><td style="font-weight:700;color:#C00000;background:#FFFF00;text-align:center;vertical-align:middle">가</td><td>나</td></tr><tr><td><i>다</i></td><td>라</td></tr></table>`;
  let A = mk(); A.S.deck.blocks = [table(3, 3)];
  A.pasteGrid("t1", "k00", [["가", "나"], ["다", "라"]], xl);
  const c00 = cell(A.S, 0, 0), r00 = (c00.blocks[0].runs || [])[0] || {};
  ok("① 글 들어감", txt(c00) === "가" && txt(cell(A.S, 0, 1)) === "나" && txt(cell(A.S, 1, 1)) === "라", [txt(c00), txt(cell(A.S, 0, 1))]);
  ok("① 굵게 · 색", r00.b === true && /^#C00000$/i.test(r00.c || ""), r00);
  ok("① 채움 · 세로 맞춤", /^#FFFF00$/i.test(c00.fill || "") && c00.valign === "middle", c00);
  ok("① 문단 맞춤", c00.blocks[0].align === "center", c00.blocks[0]);
  ok("① 기울임", ((cell(A.S, 1, 0).blocks[0].runs || [])[0] || {}).i === true, cell(A.S, 1, 0));
  ok("① 붙이지 않은 칸 그대로", txt(cell(A.S, 2, 2)) === "old" && txt(cell(A.S, 0, 2)) === "old");
  ok("① 열 너비 그대로", A.S.deck.blocks[0].cols.length === 3 && A.S.deck.blocks[0].cols.every((w) => Math.abs(w - 100 / 3) < 1e-9));
  ok("① 버린 것 없음 = 알림 없음", notes.length === 0, notes);

  // (b) 병합 - 풀어서 왼쪽 위에만 · 알림 한 번
  const mg = `<table><tr><td colspan="2" style="background:#00B050">합침</td></tr><tr><td>x</td><td>y</td></tr></table>`;
  A = mk(); A.S.deck.blocks = [table(2, 2)];
  A.pasteGrid("t1", "k00", [["합침", ""], ["x", "y"]], mg);
  ok("② 병합 풀림 = 칸 넷", A.S.deck.blocks[0].rows.every((r) => r.cells.length === 2 && r.cells.every((c) => !c.colspan && !c.rowspan)));
  ok("② 왼쪽 위에 값 · 채움", txt(cell(A.S, 0, 0)) === "합침" && /^#00B050$/i.test(cell(A.S, 0, 0).fill || ""), cell(A.S, 0, 0));
  ok("② 덮인 자리 = 빈 글", txt(cell(A.S, 0, 1)) === "", cell(A.S, 0, 1));
  ok("② 알림 = 병합", notes.length === 1 && /바꾸지 못한 것: 병합$/.test(notes[0]), notes);
  A.pasteGrid("t1", "k00", [["합침", ""], ["x", "y"]], mg);
  ok("② 알림은 한 번", notes.length === 1, notes);

  // (c) html 없음(골라 붙여넣기 [표로] · 탭 글) = 글 격자 그대로 · 칸 서식 그대로
  A = mk(); const t0 = table(2, 2); t0.rows[0].cells[0].fill = "#123456"; A.S.deck.blocks = [t0];
  A.pasteGrid("t1", "k00", [["p", "q"]], null);
  ok("③ html 없음 = 글만 · 칸 채움 그대로", txt(cell(A.S, 0, 0)) === "p" && cell(A.S, 0, 0).fill === "#123456", cell(A.S, 0, 0));

  // (d) 행이 모자라면 늘림 + 서식 · 열 넘침 알림(전과 같다)
  A = mk(); A.S.deck.blocks = [table(1, 1)];
  A.pasteGrid("t1", "k00", [["a", "b"], ["c", "d"]], `<table><tr><td><b>a</b></td><td>b</td></tr><tr><td>c</td><td>d</td></tr></table>`);
  ok("④ 행 늘림", A.S.deck.blocks[0].rows.length === 2 && txt(cell(A.S, 1, 0)) === "c");
  ok("④ 굵게", ((cell(A.S, 0, 0).blocks[0].runs || [])[0] || {}).b === true, cell(A.S, 0, 0));
  ok("④ 열 넘침 알림", A.toasts.some((m) => /열이 모자라 2칸/.test(m)), A.toasts);

  // (e) 이 편집기 칸 범위 복사(data-nexa-page) - 칸 선 · 여백까지
  const blk = [{ id: "tX", type: "table", cols: [50, 50], rows: [{ id: "r", cells: [{ id: "a", fill: "#DDEEFF", pad: 1, border: { top: "thick" }, blocks: [{ id: "p", type: "p", runs: [{ t: "안", u: true }] }] }, { id: "b", blocks: [{ id: "p2", type: "p", runs: [{ t: "녕" }] }] }] }] }];
  const own = `<div data-nexa-page="${encodeURIComponent(JSON.stringify(blk))}"><table><tr><td>안</td><td>녕</td></tr></table></div>`;
  A = mk(); A.S.deck.blocks = [table(1, 2)];
  A.pasteGrid("t1", "k00", [["안", "녕"]], own);
  const o0 = cell(A.S, 0, 0);
  ok("⑤ 내부 복사 = 채움 · 여백 · 선 · 밑줄", o0.fill === "#DDEEFF" && o0.pad === 1 && o0.border && o0.border.top === "thick" && o0.blocks[0].runs[0].u === true, o0);
  ok("⑤ 칸 id 그대로", o0.id === "k00");

  // (f) 범위에 값 하나 채우기 - 서식도 같이
  A = mk(); A.S.deck.blocks = [table(2, 2)]; A.S.csel = { tid: "t1", ids: ["k00", "k01", "k10"] };
  A.pasteGrid("t1", "k00", [["v"]], `<table><tr><td style="background:#FF0000">v</td></tr></table>`);
  ok("⑥ 채우기 + 채움", ["k00", "k01", "k10"].every((id) => { const c = A.S.deck.blocks[0].rows.flatMap((r) => r.cells).find((x) => x.id === id); return txt(c) === "v" && /^#FF0000$/i.test(c.fill || ""); }) && txt(cell(A.S, 1, 1)) === "old");

  // (g) 그림 - file: 은 빼고 알림
  A = mk(); A.S.deck.blocks = [table(1, 1)];
  A.pasteGrid("t1", "k00", [["g"]], `<table><tr><td>g<img src="file:///C:/x.png"></td></tr></table>`);
  ok("⑦ file: 그림 뺌 · 알림", !JSON.stringify(cell(A.S, 0, 0)).includes("file:") && notes.some((m) => /그림/.test(m)), notes);
  console.log(`  ① PG-158 칸 서식 붙이기: ${n - bad}/${n}`);
})();

// ---------------------------------------------------------------- ② PG-165
(function pg165() {
  const n0 = n, bad0 = bad, src = srcOf("sheet.js");
  const a = src.indexOf("  const colName = "), b = src.indexOf("\n", src.indexOf("  const inRange = "));
  const lineOf = (name) => { const i = src.indexOf("  const " + name + " = "); return src.slice(i, src.indexOf("\n", i)); };
  const code = `
    ${src.slice(a, b)}
    ${lineOf("cellObj")}
    ${fnOf(src, "putCell")}
    ${lineOf("merges")}
    const clone = (o) => JSON.parse(JSON.stringify(o));
    function eachCell(g, fn) { for (let r = g.r1; r <= g.r2; r++) for (let c = g.c1; c <= g.c2; c++) fn(r, c, key(r, c)); }
    const shiftFormula = (f, dr, dc) => f + "@" + dr + "," + dc;  // 가짜 - 옮긴 거리만 적는다
    const growSize = () => {}, toasts = [], toast = (m) => toasts.push(m), window = { NexaClip: null };
    const sh = { id: "t01", cells: {} }, S = { clip: null, sel: { r1: 0, c1: 0, r2: 0, c2: 0 }, cur: null, anchor: null };
    let undo = 0; const sheet = () => sh, mutate = (fn) => { undo++; return fn(); };
    ${src.slice(src.indexOf("  const SP_MODES = "), src.indexOf("\n", src.indexOf("  const SP_MODES = ")))}
    ${lineOf("clipOf")}
    ${fnOf(src, "pasteMore")}
    ${fnOf(src, "spCell")}
    ${fnOf(src, "spLost")}
    ${fnOf(src, "pasteClipAs")}
    return { sh, S, spCell, pasteMore, pasteClipAs, toasts, undos: () => undo };`;
  const mk = () => new Function(code)();
  // spCell 순수 규칙
  let A = mk();
  const t = { v: 1, b: true, fill: "#FF0000", note: "메모" }, s = { f: "=A1", v: 9, i: true, color: "#00FF00", note: "원본 메모" }, fx = (f) => f + "!";
  ok("② 서식만 = 원본 서식 + 자리 값 · 메모", JSON.stringify(A.spCell("fmt", t, s, fx)) === JSON.stringify({ i: true, color: "#00FF00", v: 1, note: "메모" }), A.spCell("fmt", t, s, fx));
  ok("② 수식만 = 자리 서식 · 메모 + 원본 수식(옮김)", JSON.stringify(A.spCell("formula", t, s, fx)) === JSON.stringify({ b: true, fill: "#FF0000", note: "메모", v: 9, f: "=A1!" }), A.spCell("formula", t, s, fx));
  ok("② 빈 칸 건너뛰기 = 빈 원본은 null", A.spCell("skip", t, { fill: "#000000" }, fx) === null && A.spCell("skip", t, {}, fx) === null && A.spCell("skip", t, { v: "" }, fx) === null);
  ok("② 빈 칸 건너뛰기 = 값 있으면 원본(수식 옮김)", JSON.stringify(A.spCell("skip", t, s, fx)) === JSON.stringify({ ...s, f: "=A1!" }));
  ok("② 행/열 바꿈 = 수식은 값으로", JSON.stringify(A.spCell("transpose", t, s, fx)) === JSON.stringify({ v: 9, i: true, color: "#00FF00", note: "원본 메모" }));
  // 창 항목
  A.S.clip = { tsv: "a\tb", cells: [[1, 2]], g: { r1: 0, c1: 0, r2: 0, c2: 1 }, ti: "t01", merges: [] };
  const m1 = A.pasteMore({ plain: "a\tb\r\n", html: "" });
  ok("② 이 화면 복사 = 넷 + 연산 넷 다 켬", m1.map((o) => o[0]).join() === "fmt,formula,transpose,skip,add,sub,mul,div" && m1.every((o) => !o[3]), m1);
  A.S.clip.cut = true;
  ok("② 잘라낸 것 = 끄고 까닭", A.pasteMore({ plain: "a\tb" }).every((o) => /잘라낸 것은/.test(o[3] || "")));
  { const mh = A.pasteMore({ plain: "x", html: "<table><tr><td>x</td></tr></table>" }); ok("② 밖의 HTML 표 = 넷 + 연산 넷(연산은 끔 - 이 화면 복사만)", mh.length === 8 && mh.slice(4).every((o) => /이 화면에서 복사한/.test(o[3] || "") || /잘라낸/.test(o[3] || "")), mh); }
  ok("② 연산 - 더하기 · 곱하기 · 나누기 0 · 자리 빈 칸 = 0 · 글/빈 원본은 그대로 · 수식 칸은 =(수식)+값 · 서식 유지",
    JSON.stringify(A.spCell("add", { v: 2, b: true }, { v: 3 }, fx)) === JSON.stringify({ v: 5, b: true }) && A.spCell("mul", {}, { v: 4 }, fx).v === 0 && A.spCell("div", { v: 1 }, { v: 0 }, fx).v === "#DIV/0!"
    && A.spCell("sub", { v: "글" }, { v: 1 }, fx) === null && A.spCell("add", { v: 1 }, {}, fx) === null && A.spCell("add", { f: "=A1*2", v: 4 }, { v: 0.1 }, fx).f === "=(A1*2)+0.1" && A.spCell("add", { v: 0.1 }, { v: 0.2 }, fx).v === 0.3,
    [A.spCell("add", { v: 2, b: true }, { v: 3 }, fx), A.spCell("add", { v: 0.1 }, { v: 0.2 }, fx)]);
  ok("② 표 없는 글 · 개체 = 없음", A.pasteMore({ plain: "x\ty", html: "" }).length === 0 && A.pasteMore({ plain: "x", html: "<table>", rec: {} }).length === 0);
  // 이 화면 복사 붙이기 - 2×3 원본(B1 = 수식 · A2:B2 병합) → 행/열 바꿈
  A = mk();
  const clip = { tsv: "", cut: false, ti: "t01", g: { r1: 0, c1: 0, r2: 1, c2: 2 }, cells: [[{ v: 1, b: true }, { f: "=A1*2", v: 2 }, null], [{ v: "x" }, null, 3]], merges: [{ r1: 1, c1: 0, r2: 1, c2: 1 }] };
  A.S.sel = { r1: 4, c1: 4, r2: 4, c2: 4 };
  A.pasteClipAs("transpose", clip);
  const C = A.sh.cells;
  ok("③ 행/열 바꿈 - 자리", C.E5 && C.E5.v === 1 && C.E5.b === true && C.F5 === "x" && C.E6 === 2 && C.F7 === 3 && C.E7 === undefined, C);
  ok("③ 행/열 바꿈 - 수식은 값 · 알림", !(C.E6 && C.E6.f) && A.toasts.some((m) => /수식 1개는 값으로/.test(m)), A.toasts);
  ok("③ 행/열 바꿈 - 병합 뒤집힘(F5:F6)", JSON.stringify(A.sh.merges) === JSON.stringify(["F5:F6"]), A.sh.merges);
  ok("③ 실행 취소 한 번", A.undos() === 1);
  ok("③ 고른 범위 = 3행 × 2열", JSON.stringify(A.S.sel) === JSON.stringify({ r1: 4, c1: 4, r2: 6, c2: 5 }), A.S.sel);
  // 서식만 · 수식만 · 빈 칸 건너뛰기
  A = mk(); A.sh.cells = { A3: { v: 7, fill: "#123456" }, B3: "keep", C3: { v: 5, note: "n" } }; A.S.sel = { r1: 2, c1: 0, r2: 2, c2: 0 };
  const c2 = { tsv: "", ti: "t01", g: { r1: 0, c1: 0, r2: 0, c2: 2 }, cells: [[{ v: 1, b: true }, null, { f: "=A1", v: 1, i: true }]], merges: [] };
  A.pasteClipAs("fmt", c2);
  ok("④ 서식만", JSON.stringify(A.sh.cells.A3) === JSON.stringify({ b: true, v: 7 }) && A.sh.cells.B3 === "keep" && JSON.stringify(A.sh.cells.C3) === JSON.stringify({ i: true, v: 5, note: "n" }), A.sh.cells);
  A = mk(); A.sh.cells = { A3: { v: 7, fill: "#123456" }, B3: "keep" }; A.S.sel = { r1: 2, c1: 0, r2: 2, c2: 0 };
  A.pasteClipAs("formula", c2);
  ok("④ 수식만(수식 옮김 · 자리 서식)", JSON.stringify(A.sh.cells.A3) === JSON.stringify({ fill: "#123456", v: 1 }) && A.sh.cells.B3 === undefined && A.sh.cells.C3.f === "=A1@2,0" && !A.sh.cells.C3.i, A.sh.cells);
  A = mk(); A.sh.cells = { A3: 7, B3: "keep" }; A.S.sel = { r1: 2, c1: 0, r2: 2, c2: 0 };
  A.pasteClipAs("skip", c2);
  ok("④ 빈 칸 건너뛰기", A.sh.cells.B3 === "keep" && A.sh.cells.A3.v === 1 && A.sh.cells.C3.f === "=A1@2,0", A.sh.cells);
  // 수식만은 병합을 건드리지 않는다
  A = mk(); A.sh.merges = ["A1:B1"]; A.S.sel = { r1: 0, c1: 0, r2: 0, c2: 0 };
  A.pasteClipAs("formula", { ...clip, merges: [{ r1: 0, c1: 0, r2: 0, c2: 1 }] });
  ok("④ 수식만 = 병합 그대로", JSON.stringify(A.sh.merges) === JSON.stringify(["A1:B1"]), A.sh.merges);
  console.log(`  ② PG-165 시트 골라 붙여넣기: ${n - n0 - (bad - bad0)}/${n - n0}`);
})();

// ---------------------------------------------------------------- ③ PG-177
(function pg177() {
  const n0 = n, bad0 = bad, src = srcOf("page.js");
  const code = `
    let seq = 0; const rid = (p) => p + "_" + (++seq), r1 = (v) => Math.round(v * 10) / 10, edScale = () => 2;
    const S = { deck: { blocks: [], objects: [] } }, blocks = () => S.deck.blocks, objs = () => S.deck.objects || [], objAt = (id) => objs().find((o) => o.id === id);
    let geo = null; const els = new Map(), blockElOf = (id) => els.get(id), elPos = (el) => ({ y: el._y, page: 0 });
    const snapshot = () => {}, drawObjects = () => {}, afterChange = () => {};
    ${fnOf(src, "objDocY")}
    ${fnOf(src, "anchorAtY")}
    ${fnOf(src, "objCopy")}
    ${fnOf(src, "objPaste")}
    // 문서 = 블록 id 와 위끝(px · elPos 는 줌 보정된 값) · 높이(px · 화면 값이라 edScale 로 나눈다)
    const doc = (list, mm) => { geo = mm ? { mm } : null; els.clear(); S.deck.blocks = list.map(([id, y, h]) => { els.set(id, { _y: y, isConnected: true, getBoundingClientRect: () => ({ height: h * 2 }) }); return { id, type: "p", runs: [] }; }); };
    return { S, doc, objCopy, objPaste, anchorAtY };`;
  const A = new Function(code)();
  // 원본 문서: 블록 a(0px) · b(100px) · c(400px) - 1mm = 4px. 개체는 c 에 매인 문단 기준 dy 10mm → 본문 위끝 기준 y = 100 + 10 = 110mm
  A.doc([["a", 0, 100], ["b", 100, 300], ["c", 400, 40]], 4);
  A.S.deck.objects = [{ id: "o1", type: "shape", anchor: "c", rel: "para", x: 5, y: 10, w: 20, h: 10 }, { id: "o2", type: "shape", anchor: "b", rel: "page", x: 5, y: 30, w: 20, h: 10 }];
  const data = A.objCopy(["o1", "o2"]);
  ok("③ 복사 - 문단 기준에만 _top(본문 위끝 기준 mm)", data[0]._top === 110 && data[1]._top === undefined, data);
  ok("③ 복사 - 원본 개체는 그대로", A.S.deck.objects[0]._top === undefined);
  // 다른 문서: p(0px · 높이 200) · q(320px = 80mm · 높이 200px) · r(800px = 200mm) → 110mm 는 q 에서 30mm
  A.doc([["p", 0, 200], ["q", 320, 200], ["r", 800, 40]], 4); A.S.deck.objects = [];
  let m = A.objPaste(data, 0), o = A.S.deck.objects.find((x) => x.id === m[0]);
  ok("③ 다른 문서 - 그 y 를 넘지 않는 마지막 블록 · dy 다시 셈", o.anchor === "q" && o.y === 30 && o._top === undefined, o);
  ok("③ 쪽 기준 개체 = 전처럼 첫 블록", A.S.deck.objects.find((x) => x.id === m[1]).anchor === "p");
  m = A.objPaste(data, 1); o = A.S.deck.objects.find((x) => x.id === m[0]);
  ok("③ 거듭 붙이기 = 2mm 어긋남", o.anchor === "q" && o.y === 32, o);
  // 문서 끝을 넘음: 짧은 문서(끝 = 50mm) → 마지막 블록 · dy 는 블록 높이(100px = 25mm) 안
  A.doc([["p", 0, 100], ["z", 100, 100]], 4); A.S.deck.objects = [];
  m = A.objPaste(data, 0); o = A.S.deck.objects[0];
  ok("③ 문서 끝을 넘음 = 마지막 블록 · dy ≤ 블록 높이", o.anchor === "z" && o.y === 25, o);
  // 같은 문서(매인 문단 있음) = 전과 같다
  A.doc([["a", 0, 100], ["b", 100, 300], ["c", 400, 40]], 4); A.S.deck.objects = [];
  m = A.objPaste(data, 0); o = A.S.deck.objects[0];
  ok("③ 같은 문서 = 매인 문단 · 좌표 그대로", o.anchor === "c" && o.y === 10 && o._top === undefined, o);
  // 잴 수 없음(geo 없음) = 전처럼 첫 블록 · 문단 기준 좌표 그대로
  A.doc([["p", 0, 200], ["q", 320, 200]], 0); A.S.deck.objects = [];
  m = A.objPaste(data, 0); o = A.S.deck.objects[0];
  ok("③ 잴 수 없음 = 첫 블록 · 좌표 그대로", o.anchor === "p" && o.y === 10, o);
  ok("③ 잴 수 없을 때 복사 = _top 없음", A.objCopy([]).length === 0);
  // 옛 복사(_top 없음) = 전처럼
  A.doc([["p", 0, 200], ["q", 320, 200]], 4); A.S.deck.objects = [];
  m = A.objPaste([{ id: "o9", type: "shape", anchor: "gone", rel: "para", x: 1, y: 7, w: 2, h: 2 }], 0); o = A.S.deck.objects[0];
  ok("③ _top 없는 옛 복사 = 첫 블록 · 좌표 그대로", o.anchor === "p" && o.y === 7, o);
  console.log(`  ③ PG-177 문단 기준 개체 자리: ${n - n0 - (bad - bad0)}/${n - n0}`);
})();

console.log(`${n - bad}/${n} 통과`); process.exit(bad ? 1 : 0);
