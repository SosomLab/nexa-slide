// 페이지 표 합친 칸 계산 - page.js 원문에서 cellBoxes · mergeRange · tAddRow · tRemRow · tMoveCol 을 뽑아 node 로 확인(PG-134 ③ 1b352be · ⑤ e4d54cf).
// ① 재현 두 건(세로 합침 뒤 네 칸 합침 · 덮인 자리 행 넣기) + 무작위 합치기/행 넣기/지우기 2만(시드 777)에서 격자 온전
// ② 열 옮기기 - 병합 없음 · 세로 병합 같이 · 가로 병합 걸치면 거절 · 되돌리기 + 무작위 2만(시드 4242)에서 온전 · 칸 보존 · 되돌리면 원래
// 원본 = 개발 세션 scratchpad t5_page.js · mc10_page.js(기대값 그대로). node page_table_merge_check.js
const dir = require("path").join(__dirname, "..");
function partA(dir) {
const fs = require("fs"), path = require("path");
const src = fs.readFileSync(path.join(dir, "page.js"), "utf8");
const P = require(path.join(dir, "page-render.js")), NP = P.tableGrid ? P : (globalThis.NexaPage || P.NexaPage);
function fn(name) {  // "  function name(" 부터 짝이 맞는 닫는 중괄호까지
  const i = src.indexOf("  function " + name + "("); if (i < 0) throw new Error("없음 " + name);
  let d = 0, j = src.indexOf("{", i);
  for (; j < src.length; j++) { if (src[j] === "{") d++; else if (src[j] === "}") { d--; if (!d) break; } }
  return src.slice(i, j + 1);
}
let seq = 0;
const code = `
  const T = { isText: (p) => p && p.type === "p" }, P = NP;
  const rid = (p) => p + (++seq), newPara = () => ({ id: rid("p"), type: "p", runs: [] }), newCell = () => ({ id: rid("c"), blocks: [newPara()] });
  const tableGrid = (t) => P.tableGrid(t), spanOf = (c) => [c.colspan > 1 ? c.colspan : 1, c.rowspan > 1 ? c.rowspan : 1];
  ${fn("cellBoxes")}
  ${fn("mergeRange")}
  ${fn("tAddRow")}
  ${fn("tRemRow")}
  return { cellBoxes, mergeRange, tAddRow, tRemRow, newCell };`;
let api;
try { api = new Function("NP", "seq", code)(NP, 0); } catch (e) { console.log("추출 실패", e.message); process.exit(1); }
const { cellBoxes, mergeRange, tAddRow, tRemRow, newCell } = api;
const mk = (nr, nc) => ({ cols: Array(nc).fill(100 / nc), rows: Array.from({ length: nr }, (_, r) => ({ id: "r" + r, cells: Array.from({ length: nc }, (_, c) => ({ id: `k${r}${c}`, blocks: [{ type: "p", runs: [{ t: `${r}${c}` }] }] })) })) });
// 격자가 온전한가 = 모든 자리(행 × 열)를 정확히 한 칸이 덮는다
const sound = (t) => {
  const nr = t.rows.length, nc = t.cols.length, seen = Array.from({ length: nr }, () => Array(nc).fill(0));
  for (const b of cellBoxes(t)) for (let i = 0; i < b.rs; i++) for (let j = 0; j < b.cs; j++) { if (b.r + i >= nr || b.col + j >= nc) return `밖 ${b.c.id}`; seen[b.r + i][b.col + j]++; }
  for (let r = 0; r < nr; r++) for (let c = 0; c < nc; c++) if (seen[r][c] !== 1) return `(${r},${c}) = ${seen[r][c]}`;
  return "";
};
let n = 0, bad = 0; const ok = (name, cond, extra) => { n++; if (!cond) { bad++; console.log("실패", name, extra || ""); } };
// ① 조사에서 나온 재현: 3×3 · (0,0)-(1,0) 세로 합침 → (0,1)-(1,2) 합침
{
  const t = mk(3, 3); mergeRange(t, ["k00", "k10"]); ok("①-가 세로 합침", sound(t) === "", sound(t));
  mergeRange(t, ["k01", "k02", "k11", "k12"]); ok("①-나 빈 행 지움 뒤 온전", sound(t) === "", sound(t));
  ok("①-다 행 수 2", t.rows.length === 2); ok("①-라 k00 rowspan 없음", !t.rows[0].cells[0].rowspan && !t.rows[0].cells[1].rowspan);
}
// ② 2열 표 (0,0) 이 2×2 일 때 0행 아래 행 넣기
{
  const t = mk(2, 2); mergeRange(t, ["k00", "k01", "k10", "k11"]);
  ok("②-가 통째 합침", sound(t) === "" , sound(t));
  const t2 = mk(3, 2); t2.rows[0].cells = [{ id: "m", blocks: [], colspan: 2, rowspan: 2 }]; t2.rows[1].cells = [];
  ok("②-나 준비", sound(t2) === "", sound(t2));
  tAddRow(t2, 0, 1); ok("②-다 덮인 자리에 행 넣기", sound(t2) === "" && t2.rows.length === 4 && t2.rows[0].cells[0].rowspan === 3 && t2.rows[1].cells.length === 0, sound(t2));
}
// ③ 무작위: 합치기 · 행 넣기 · 행 지우기를 섞어도 격자가 온전
let seed = 777; const rnd = (k) => { seed = (seed * 1103515245 + 12345) & 0x7fffffff; return seed % k; };
for (let k = 0; k < 20000; k++) {
  const nr = 1 + rnd(5), nc = 1 + rnd(5), t = mk(nr, nc); let log = [];
  for (let s = 0; s < 6; s++) {
    const bx = cellBoxes(t); if (!bx.length || !t.rows.length) break;
    const op = rnd(4);
    if (op < 2) {  // 사각형을 이루는 칸들 고르기(걸친 칸은 넓힌다)
      const a = bx[rnd(bx.length)], z = bx[rnd(bx.length)];
      let r0 = Math.min(a.r, z.r), r1 = Math.max(a.r + a.rs, z.r + z.rs), c0 = Math.min(a.col, z.col), c1 = Math.max(a.col + a.cs, z.col + z.cs);
      const hit = (x) => x.r < r1 && x.r + x.rs > r0 && x.col < c1 && x.col + x.cs > c0;
      for (let g = true; g;) { g = false; for (const x of bx) if (hit(x) && (x.r < r0 || x.r + x.rs > r1 || x.col < c0 || x.col + x.cs > c1)) { r0 = Math.min(r0, x.r); r1 = Math.max(r1, x.r + x.rs); c0 = Math.min(c0, x.col); c1 = Math.max(c1, x.col + x.cs); g = true; } }
      const ids = bx.filter(hit).map((x) => x.c.id); log.push("merge " + ids.join(",")); mergeRange(t, ids);
    } else if (op === 2) { const ri = rnd(t.rows.length), d = rnd(2); log.push(`add ${ri} ${d}`); tAddRow(t, ri, d); }
    else if (t.rows.length > 1) { const ri = rnd(t.rows.length); log.push(`rem ${ri}`); tRemRow(t, ri); }
    const e = sound(t); n++; if (e) { bad++; if (bad < 6) console.log("실패 ③", nr + "x" + nc, log.join(" | "), e); break; }
  }
}
console.log(`  ① 합치기 · 행 넣기/지우기(1b352be): ${n - bad}/${n} 통과`); return [n, bad];

}
function partB(dir) {
const fs = require("fs"), path = require("path");
const src = fs.readFileSync(path.join(dir, "page.js"), "utf8");
const P = require(path.join(dir, "page-render.js")), NP = P.tableGrid ? P : (globalThis.NexaPage || P.NexaPage);
const NT = require(path.join(dir, "nexa-table.js")), NexaTable = NT.moveLineMerges ? NT : (globalThis.NexaTable || NT.NexaTable);
function fn(name) {
  const i = src.indexOf("  function " + name + "("); if (i < 0) throw new Error("없음 " + name);
  let d = 0, j = src.indexOf("{", i);
  for (; j < src.length; j++) { if (src[j] === "{") d++; else if (src[j] === "}") { d--; if (!d) break; } }
  return src.slice(i, j + 1);
}
const code = `
  let seq = 0;
  const T = { isText: (p) => p && p.type === "p" }, P = NP;
  const rid = (p) => p + (++seq), newPara = () => ({ id: rid("p"), type: "p", runs: [] }), newCell = () => ({ id: rid("c"), blocks: [newPara()] });
  const tableGrid = (t) => P.tableGrid(t), spanOf = (c) => [c.colspan > 1 ? c.colspan : 1, c.rowspan > 1 ? c.rowspan : 1];
  ${fn("cellBoxes")}
  ${fn("mergeRange")}
  ${fn("tMoveCol")}
  return { cellBoxes, mergeRange, tMoveCol };`;
let api;
try { api = new Function("NP", "NexaTable", code)(NP, NexaTable); } catch (e) { console.log("추출 실패", e.message); process.exit(1); }
const { cellBoxes, mergeRange, tMoveCol } = api;
const mk = (nr, nc) => ({ cols: Array.from({ length: nc }, (_, c) => 10 + c), rows: Array.from({ length: nr }, (_, r) => ({ id: "r" + r, cells: Array.from({ length: nc }, (_, c) => ({ id: `k${r}${c}`, blocks: [{ type: "p", runs: [{ t: `${r}${c}` }] }] })) })) });
const sound = (t) => {
  const nr = t.rows.length, nc = t.cols.length, seen = Array.from({ length: nr }, () => Array(nc).fill(0));
  for (const b of cellBoxes(t)) for (let i = 0; i < b.rs; i++) for (let j = 0; j < b.cs; j++) { if (b.r + i >= nr || b.col + j >= nc) return `밖 ${b.c.id}`; seen[b.r + i][b.col + j]++; }
  for (let r = 0; r < nr; r++) for (let c = 0; c < nc; c++) if (seen[r][c] !== 1) return `(${r},${c}) = ${seen[r][c]}`;
  return "";
};
const J = JSON.stringify, cp = (x) => JSON.parse(J(x));
const ids = (t) => t.rows.map((r) => r.cells.map((c) => c.id).join(",")).join("|");
const txt = (t) => new Map(cellBoxes(t).map((b) => [b.c.id, J(b.c)]));
let n = 0, bad = 0, moved = 0, refused = 0; const ok = (name, cond, extra) => { n++; if (!cond) { bad++; if (bad < 10) console.log("실패", name, extra || ""); } };
// ① 병합 없음
{
  const t = mk(2, 3), r = tMoveCol(t, 0, 1);
  ok("① 옮김", r === t && ids(t) === "k01,k00,k02|k11,k10,k12" && J(t.cols) === "[11,10,12]", ids(t) + " " + J(t.cols));
  const t2 = mk(2, 3); ok("①-끝 열 바깥 = 그대로", tMoveCol(t2, 2, 1) === t2 && J(t2) === J(mk(2, 3)));
}
// ② 세로 병합이 한 열 안에
{
  const t = mk(3, 3); mergeRange(t, ["k01", "k11"]); ok("②-준비", sound(t) === "" && t.rows[0].cells[1].rowspan === 2, sound(t));
  const r = tMoveCol(t, 1, 1);
  ok("②-가 옮김 · 온전", r && sound(t) === "", r ? sound(t) : "null");
  const b = cellBoxes(t).find((x) => x.c.id === "k01"); ok("②-나 병합 칸이 2열 · rs 2", b && b.col === 2 && b.rs === 2, J(b && { col: b.col, rs: b.rs }));
  ok("②-다 1행 = k10,k12", t.rows[1].cells.map((c) => c.id).join(",") === "k10,k12", ids(t));
  const t3 = mk(3, 3); mergeRange(t3, ["k01", "k11"]); const t3o = J(t3); tMoveCol(t3, 1, -1);
  ok("②-라 왼쪽으로 · 1행 순서", sound(t3) === "" && t3.rows[1].cells.map((c) => c.id).join(",") === "k10,k12" && cellBoxes(t3).find((x) => x.c.id === "k01").col === 0, ids(t3));
  tMoveCol(t3, 0, 1); ok("②-마 되돌리기", J(t3) === t3o);
}
// ③ 가로 병합이 걸치면 거절
{
  const t = mk(2, 3); mergeRange(t, ["k00", "k01"]); const o = J(t);
  ok("③-가 경계 가로지름(0→1)", tMoveCol(t, 0, 1) === null && J(t) === o);
  ok("③-나 걸침(1→2)", tMoveCol(t, 1, 1) === null && J(t) === o);
  ok("③-다 다른 행의 칸이 걸친 열(1행 1열 → 2열)", tMoveCol(t, 1, 1) === null && J(t) === o);
  const t2 = mk(2, 4); mergeRange(t2, ["k02", "k03"]); const o2 = J(t2);
  ok("③-라 병합 밖 열(0↔1)은 옮김", tMoveCol(t2, 0, 1) !== null && sound(t2) === "");
  ok("③-마 병합과 이웃(1↔2) 거절", tMoveCol(cp(JSON.parse(o2)), 1, 1) === null);
}
// ④ 오른쪽 → 왼쪽 = 원래대로
{
  const t = mk(3, 4), o = J(t); tMoveCol(t, 1, 1); ok("④-가 바뀜", J(t) !== o); tMoveCol(t, 2, -1); ok("④-나 원래대로", J(t) === o);
}
// ⑤ 무작위 2만
let seed = 4242; const rnd = (k) => { seed = (seed * 1103515245 + 12345) & 0x7fffffff; return (seed >>> 12) % k; };  // 아래 자리 비트는 주기가 짧아(LCG) 위 비트를 쓴다
for (let k = 0; k < 20000; k++) {
  const nr = 1 + rnd(5), nc = 2 + rnd(4), t = mk(nr, nc);
  for (let s = rnd(4); s > 0; s--) {
    const bx = cellBoxes(t); if (!bx.length) break;
    const a = bx[rnd(bx.length)], z = bx[rnd(bx.length)];
    let r0 = Math.min(a.r, z.r), r1 = Math.max(a.r + a.rs, z.r + z.rs), c0 = Math.min(a.col, z.col), c1 = Math.max(a.col + a.cs, z.col + z.cs);
    const hit = (x) => x.r < r1 && x.r + x.rs > r0 && x.col < c1 && x.col + x.cs > c0;
    for (let g = true; g;) { g = false; for (const x of bx) if (hit(x) && (x.r < r0 || x.r + x.rs > r1 || x.col < c0 || x.col + x.cs > c1)) { r0 = Math.min(r0, x.r); r1 = Math.max(r1, x.r + x.rs); c0 = Math.min(c0, x.col); c1 = Math.max(c1, x.col + x.cs); g = true; } }
    mergeRange(t, bx.filter(hit).map((x) => x.c.id));
  }
  if (sound(t)) { ok("⑤ 준비 온전", false, sound(t)); continue; }
  if (t.cols.length < 2) continue;
  const o = J(t), before = txt(t), col = rnd(t.cols.length), d = rnd(2) ? 1 : -1;
  const r = tMoveCol(t, col, d);
  if (col + d < 0 || col + d >= t.cols.length) { ok("⑤ 끝 = 불변", r === t && J(t) === o); continue; }
  if (r === null) { refused++; ok("⑤ 거절 = 불변", J(t) === o); continue; }
  moved++;
  const e = sound(t); ok("⑤ 온전", e === "", e + " " + o);
  const after = txt(t); ok("⑤ 칸 · 글 보존", after.size === before.size && [...before].every(([id, v]) => after.get(id) === v));
  tMoveCol(t, col + d, -d); ok("⑤ 되돌리면 원래", J(t) === o);
}
console.log(`  ② 열 옮기기(e4d54cf): ${n - bad}/${n} 통과 (무작위: 옮김 ${moved} · 거절 ${refused})`); return [n, bad];

}
const a = partA(dir), b = partB(dir), n = a[0] + b[0], bad = a[1] + b[1];
console.log(`${n - bad}/${n} 통과`);
process.exit(bad ? 1 : 0);
