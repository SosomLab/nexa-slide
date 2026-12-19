// 시트 칸 테두리(셀 키 bd · PG-194) 검사 - sheetborder.js 순수 규칙: 읽기(옛 꼴 3 + 새 꼴) · 저장 꼴(enc · setSide · pack) ·
// 적용 계획(where 8가지 · 소유 칸 한 곳 · 이웃 변 지움 · 병합 칸) · 겹침(win) · 그리기 도우미(px · strip) · 복사 꼴(clipSide · cssSide) · 붙여넣기(fromCss).
// 화면 · 서버 없음.   node studio/tests/sheet_border_check.js
"use strict";
const path = require("path"), dir = path.join(__dirname, "..");
let n = 0, bad = 0;
const ok = (name, c, info) => { n++; if (!c) bad++; console.log(`${c ? "PASS" : "FAIL"} ${name}${c ? "" : " :: " + JSON.stringify(info === undefined ? "" : info).slice(0, 500)}`); };
require(path.join(dir, "nexa-table.js"));
require(path.join(dir, "nexa-htmlgrid.js"));
require(path.join(dir, "sheetborder.js"));
const B = globalThis.NexaSheetBd, J = (o) => JSON.stringify(o);
const PAL = { line: "#BFBFBF", primary: "#102030" };
const color = (v) => { if (v === true) v = "line"; if (typeof v !== "string" || !v) return null; const c = PAL[v] || v; return /^#[0-9a-f]{3,8}$/i.test(c) ? c : "#BFBFBF"; };

// ---------------------------------------------------------------- 읽기
{
  const thin = { c: "#BFBFBF", w: 0.75 };
  ok("sides - 옛 꼴 'line' = 네 변 가는 실선(팔레트 색)", J(B.sides("line", color)) === J({ t: thin, r: thin, b: thin, l: thin }), B.sides("line", color));
  ok("sides - 옛 꼴 '#hex' = 네 변 그 색", B.sides("#FF0000", color).b.c === "#FF0000" && B.sides("#FF0000", color).b.w === 0.75 && B.sides("#FF0000", color).b.dash === undefined);
  ok("sides - 옛 꼴 {t, b: 색} = 그 변만 · 없는 변 = 선 없음", J(B.sides({ t: "primary", b: "#00FF00" }, color)) === J({ t: { c: "#102030", w: 0.75 }, b: { c: "#00FF00", w: 0.75 } }), B.sides({ t: "primary", b: "#00FF00" }, color));
  ok("sides - null · false · {} = 없음", J(B.sides(null, color)) === "{}" && J(B.sides(false, color)) === "{}" && J(B.sides({}, color)) === "{}");
  const nw = B.sides({ b: { c: "primary", w: 1.5, dash: "dash" }, r: { w: 2.25 }, t: { c: "#000000", dash: "dot" }, l: { c: "#000000", w: 0 } }, color);
  ok("sides - 새 꼴 {c, w, dash} · c 없으면 line · w 없으면 0.75 · w 0 = 선 없음", J(nw) === J({ t: { c: "#000000", w: 0.75, dash: "dot" }, r: { c: "#BFBFBF", w: 2.25 }, b: { c: "#102030", w: 1.5, dash: "dash" } }), nw);
  ok("sides - 모르는 dash 는 실선", B.sides({ b: { w: 1.5, dash: "double" } }, color).b.dash === undefined);
}
// ---------------------------------------------------------------- 저장 꼴
{
  ok("enc - 0.75pt 실선 = 색 글 · 색 없으면 line · 0.5 · 1pt 실선은 객체(PG-134 ⑤ 얇은 실선 보존 - 전에는 1pt 이하가 모두 글)", B.enc({ c: "#FF0000", w: 0.75 }) === "#FF0000" && B.enc({ w: 0.75 }) === "line" && J(B.enc({ w: 1 })) === J({ w: 1 }) && J(B.enc({ c: "", w: 0.5, dash: "solid" })) === J({ w: 0.5 }));
  ok("enc - 굵기 · 모양이 있으면 객체(c 가 line 이면 뺀다)", J(B.enc({ c: "#FF0000", w: 1.5 })) === J({ c: "#FF0000", w: 1.5 }) && J(B.enc({ w: 0.75, dash: "dash" })) === J({ w: 0.75, dash: "dash" }) && J(B.enc({ c: "line", w: 2.25, dash: "dot" })) === J({ w: 2.25, dash: "dot" }));
  ok("setSide - 글 하나 → 한 변 바꾸면 변마다 · 다시 같게 하면 글 하나로 접는다", J(B.setSide("line", "b", "#FF0000")) === J({ t: "line", r: "line", b: "#FF0000", l: "line" }) && B.setSide({ t: "line", r: "line", b: "#FF0000", l: "line" }, "b", "line") === "line");
  ok("setSide - 변 지우기 · 다 지우면 null", J(B.setSide("line", "t", null)) === J({ r: "line", b: "line", l: "line" }) && B.setSide({ t: "line" }, "t", null) === null);
  ok("setSide - 객체 변은 접지 않는다", J(B.setSide({ t: { w: 1.5 }, r: { w: 1.5 }, b: { w: 1.5 } }, "l", { w: 1.5 })) === J({ t: { w: 1.5 }, r: { w: 1.5 }, b: { w: 1.5 }, l: { w: 1.5 } }));
  ok("norm - 네 변 같은 글을 접는다 · {} = null", B.norm({ t: "a", r: "a", b: "a", l: "a" }) === "a" && B.norm({}) === null && B.norm(null) === null);
}
// ---------------------------------------------------------------- 적용 계획
// 시트 흉내: cells {키: bd} · plan 결과를 칸마다 setSide 로 쓴다(sheet.js applyBorder 와 같은 길)
const key = (r, c) => String.fromCharCode(65 + c) + (r + 1);
function apply(cells, g, where, ln, ms) {
  const val = where === "clear" ? null : B.enc(ln || {}), out = { ...cells };
  for (const e of B.plan(g, ms || [], where)) { const k = key(e.r, e.c), nb = B.setSide(out[k], e.s, e.on ? val : null); if (nb == null) delete out[k]; else out[k] = nb; }
  return out;
}
// 그린 결과: 칸 사이 변 → 그릴 변(sheet.js renderGrid 와 같은 겹침 규칙)
function drawn(cells, ms) {
  const E = new Map(), cover = new Map();
  for (const m of ms || []) for (let r = m.r1; r <= m.r2; r++) for (let c = m.c1; c <= m.c2; c++) cover.set(`${r},${c}`, r === m.r1 && c === m.c1 ? m : "x");
  const put = (k, s, p) => E.set(k, B.win(E.get(k), { s, p }));
  for (const [k, bd] of Object.entries(cells)) {
    const r = +k.slice(1) - 1, c = k.charCodeAt(0) - 65, cm = cover.get(`${r},${c}`); if (cm === "x") continue;
    const g = cm || { r1: r, c1: c, r2: r, c2: c }, sd = B.sides(bd, color);
    for (let cc = g.c1; cc <= g.c2; cc++) { if (sd.b) put(`h${g.r2 + 1}:${cc}`, sd.b, 1); if (sd.t) put(`h${g.r1}:${cc}`, sd.t, 0); }
    for (let rr = g.r1; rr <= g.r2; rr++) { if (sd.r) put(`v${g.c2 + 1}:${rr}`, sd.r, 1); if (sd.l) put(`v${g.c1}:${rr}`, sd.l, 0); }
  }
  const o = {}; for (const [k, v] of [...E].sort()) o[k] = v.s.w + (v.s.dash ? v.s.dash : "") + (v.s.c === "#BFBFBF" ? "" : v.s.c); return o;
}
// 한 변이 두 칸에 겹쳐 적혔는가(소유 칸 한 곳 규칙)
function doubled(cells, ms) {
  const own = new Map(), cover = new Map(), dup = [];
  for (const m of ms || []) for (let r = m.r1; r <= m.r2; r++) for (let c = m.c1; c <= m.c2; c++) cover.set(`${r},${c}`, r === m.r1 && c === m.c1 ? m : "x");
  for (const [k, bd] of Object.entries(cells)) {
    const r = +k.slice(1) - 1, c = k.charCodeAt(0) - 65, cm = cover.get(`${r},${c}`), g = cm && cm !== "x" ? cm : { r1: r, c1: c, r2: r, c2: c }, sd = B.sides(bd, color);
    const add = (s) => { if (own.has(s)) dup.push(s); own.set(s, k); };
    for (let cc = g.c1; cc <= g.c2; cc++) { if (sd.b) add(`h${g.r2 + 1}:${cc}`); if (sd.t) add(`h${g.r1}:${cc}`); }
    for (let rr = g.r1; rr <= g.r2; rr++) { if (sd.r) add(`v${g.c2 + 1}:${rr}`); if (sd.l) add(`v${g.c1}:${rr}`); }
  }
  return dup;
}
const G = { r1: 1, c1: 1, r2: 2, c2: 2 };  // B2:C3
const THICK = { w: 2.25, c: "#FF0000" };
{
  const a = apply({}, G, "all", THICK), d = drawn(a);
  ok("all - 2×2 의 바깥 8 + 안쪽 4 조각 = 12 · 모두 굵은 빨강", Object.keys(d).length === 12 && Object.values(d).every((v) => v === "2.25#FF0000"), d);
  ok("all - 한 변은 한 칸에만(겹친 변 없음)", !doubled(a).length, doubled(a));
  ok("all - 칸 사이 변은 위·왼쪽 칸의 b · r(아래·오른쪽 칸에는 t · l 없음)", a.B2.b && a.B2.r && !a.C3.t && !a.C3.l && a.C3.b && a.C3.r, a);
  ok("all - 가는 실선이면 전처럼 'line' 네 변 글(왼쪽 위 칸)", apply({}, G, "all", { w: 0.75 }).B2 === "line", apply({}, G, "all", { w: 0.75 }));
}
{
  const a = apply({}, G, "box", THICK), d = drawn(a);
  ok("box - 바깥 8 조각만", J(Object.keys(d)) === J(["h1:1", "h1:2", "h3:1", "h3:2", "v1:1", "v1:2", "v3:1", "v3:2"]), d);
  const i = apply({}, G, "inner", THICK), di = drawn(i);
  ok("inner - 안쪽 4 조각만(위·왼쪽 칸이 갖는다)", J(Object.keys(di)) === J(["h2:1", "h2:2", "v2:1", "v2:2"]) && !doubled(i).length, di);
  for (const [w, want] of [["top", ["h1:1", "h1:2"]], ["bottom", ["h3:1", "h3:2"]], ["left", ["v1:1", "v1:2"]], ["right", ["v3:1", "v3:2"]]]) {
    const x = drawn(apply({}, G, w, THICK)); ok(`${w} - 그 변 2 조각만`, J(Object.keys(x)) === J(want), x);
  }
}
{
  // 이웃 변 지우기 - 범위 밖 칸이 맞닿은 변을 갖고 있으면 지운다(소유 칸 한 곳)
  const base = { B1: { b: "#00FF00" }, A2: { r: { c: "#00FF00", w: 1.5 } }, B4: "line", D2: { l: "#00FF00", t: "#00FF00" } };
  const a = apply(base, G, "box", THICK);
  ok("box - 윗칸 B1 의 b · 왼칸 A2 의 r · 오른칸 D2 의 l 은 지우고 다른 변은 그대로", !("B1" in a) && !("A2" in a) && J(a.D2) === J({ t: "#00FF00" }), a);
  ok("box - 아랫칸 B4('line' 네 변)는 t 만 지운다", J(a.B4) === J({ r: "line", b: "line", l: "line" }), a.B4);
  ok("box - 한 변 한 칸", !doubled(a).length, doubled(a));
  const c = apply({ ...a, C2: { b: "line" } }, G, "clear");
  ok("clear - 범위 칸의 변과 이웃의 맞닿은 변을 지운다(이웃 다른 변은 그대로)", !("B2" in c) && !("C3" in c) && !("C2" in c) && J(c.B4) === J({ r: "line", b: "line", l: "line" }) && J(c.D2) === J({ t: "#00FF00" }), c);
  const b2 = apply({ B4: { t: { w: 2.25 } } }, G, "bottom", { w: 0.75 });
  ok("bottom - 가는 선으로 다시 그으면 아랫칸의 굵은 t 는 지워진다(겹침이 남지 않는다)", !("B4" in b2) && drawn(b2)["h3:1"] === "0.75", b2);
  const t1 = apply({}, { r1: 0, c1: 0, r2: 0, c2: 0 }, "all", THICK);
  ok("A1 - 1행 · A열의 위 · 왼쪽(이웃 없음)도 그 칸에", J(B.sides(t1.A1, color)) === J({ t: { c: "#FF0000", w: 2.25 }, r: { c: "#FF0000", w: 2.25 }, b: { c: "#FF0000", w: 2.25 }, l: { c: "#FF0000", w: 2.25 } }), t1);
}
{
  // 병합 칸 - 상자 하나(왼쪽 위 칸에) · 병합 이웃은 맞닿은 변이 줄 안에 다 들 때만 지운다
  const ms = [{ r1: 1, c1: 1, r2: 1, c2: 2 }];  // B2:C2
  const a = apply({}, { r1: 1, c1: 1, r2: 2, c2: 2 }, "all", THICK, ms);
  ok("병합 - B2:C2 상자 하나는 B2 에 · 가려진 C2 에는 없다 · 아래 B3 · C3 의 t 없음", a.B2 && !("C2" in a) && !(a.B3 && a.B3.t) && !(a.C3 && a.C3.t) && !doubled(a, ms).length, a);
  const d = drawn(a, ms);
  ok("병합 - 병합 안 세로 v2:1 은 그리지 않는다 · 조각 11(가로 6 + 세로 5)", !("v2:1" in d) && Object.keys(d).length === 11, d);
  const nb = apply({ B1: { b: "#00FF00" } }, { r1: 1, c1: 1, r2: 1, c2: 1 }, "top", THICK, [{ r1: 0, c1: 1, r2: 0, c2: 2 }]);
  ok("병합 이웃 - 윗칸 B1:C1 병합의 b 는 B2 위 한 조각만 덮으므로 남긴다(그리기는 굵은 쪽)", nb.B1 && J(nb.B1) === J({ b: "#00FF00" }) && drawn(nb, [{ r1: 0, c1: 1, r2: 0, c2: 2 }])["h1:1"] === "2.25#FF0000", nb);
  const nb2 = apply({ B1: { b: "#00FF00" } }, { r1: 1, c1: 1, r2: 1, c2: 2 }, "top", THICK, [{ r1: 0, c1: 1, r2: 0, c2: 2 }]);
  ok("병합 이웃 - 맞닿은 변이 다 덮이면 지운다", !("B1" in nb2), nb2);
  const sel = apply({}, { r1: 1, c1: 2, r2: 1, c2: 2 }, "all", THICK, ms);
  ok("병합 - 병합에 걸친 범위(C2)는 병합 상자(B2) 전체에", sel.B2 && !("C2" in sel) && Object.keys(drawn(sel, ms)).length === 6, sel);
}
{
  const p = B.plan(G, [], "all", (bx, w) => { const r = globalThis.NexaTable.borderSides(bx, w); return r; });
  ok("plan - 지우기가 먼저 · 걸기가 뒤", p.findIndex((e) => e.on) > p.findLastIndex((e) => !e.on), p);
}
// ---------------------------------------------------------------- 겹침
{
  const thin = { s: { c: "#000000", w: 0.75 }, p: 1 }, thick0 = { s: { c: "#FF0000", w: 2.25 }, p: 0 }, thin0 = { s: { c: "#00FF00", w: 0.75 }, p: 0 };
  ok("win - 굵은 쪽이 이긴다(아래 칸의 t 라도)", B.win(thin, thick0) === thick0 && B.win(thick0, thin) === thick0);
  ok("win - 같으면 그 칸의 b · r(p 1)", B.win(thin0, thin) === thin && B.win(thin, thin0) === thin);
  ok("win - 하나뿐이면 그것", B.win(undefined, thin0) === thin0 && B.win(thin, null) === thin);
  const old = { B1: { b: "#00FF00" }, B2: { t: { c: "#FF0000", w: 1.5 } } };
  ok("옛 문서 - 한 변에 두 값이면 그리기는 굵은 쪽", drawn(old)["h1:1"] === "1.5#FF0000", drawn(old));
  const eq = { B1: { b: "#00FF00" }, B2: { t: "#FF0000" } };
  ok("옛 문서 - 같은 굵기면 위 칸의 b(전과 같다)", drawn(eq)["h1:1"] === "0.75#00FF00", drawn(eq));
}
// ---------------------------------------------------------------- 그리기 · 복사 · 붙여넣기
{
  ok("px - 0.25 · 0.75 · 1 = 1px · 1.5 = 2 · 2.25 = 3 · 3 = 4 · 6 = 8", [0.25, 0.75, 1, 1.5, 2.25, 3, 6].map(B.px).join() === "1,1,1,2,3,4,8");
  const s = B.strip("bottom", 3, "#FF0000", "dash"), v = B.strip("right", 2, "#00FF00", "dot");
  ok("strip - 가로 띠(아래) = 90deg · 100% 3px · left bottom", /^repeating-linear-gradient\(90deg,#FF0000 0 9px,transparent 9px 15px\)$/.test(s.img) && s.size === "100% 3px" && s.pos === "left bottom", s);
  ok("strip - 세로 띠(오른쪽 점선) = 180deg · 2px 100% · right top", /^repeating-linear-gradient\(180deg,#00FF00 0 2px,transparent 2px 4px\)$/.test(v.img) && v.size === "2px 100%" && v.pos === "right top", v);
  ok("clipSide - 가는 실선 = 색 글(전과 같다) · 그 밖 = {c, w(px), dash}", B.clipSide({ c: "#BFBFBF", w: 0.75 }) === "#BFBFBF" && J(B.clipSide({ c: "#FF0000", w: 1.5, dash: "dash" })) === J({ c: "#FF0000", w: 2, dash: "dash" }) && J(B.clipSide({ c: "#FF0000", w: 2.25 })) === J({ c: "#FF0000", w: 3 }));
  ok("cssSide - 가는 실선 = '.5pt solid 색'(전과 같다) · 굵은 대시 · 점선", B.cssSide({ c: "#BFBFBF", w: 0.75 }) === ".5pt solid #BFBFBF" && B.cssSide({ c: "#FF0000", w: 1.5, dash: "dash" }) === "1.5pt dashed #FF0000" && B.cssSide({ c: "#FF0000", w: 0.75, dash: "dot" }) === "0.75pt dotted #FF0000" && B.cssSide({ c: "#000000", w: 2.25 }) === "2.25pt solid #000000");
  ok("fromCss - 가는 선(.5pt · 1px · windowtext) = 색 글", B.fromCss(".5pt solid windowtext") === "#000000" && B.fromCss("1px solid #8a8a8a") === "#8A8A8A" && B.fromCss("0.5pt solid #8a8a8a") === "#8A8A8A");
  ok("fromCss - 굵기 · 모양(px → pt) · 선 없음 = null", J(B.fromCss("2px dashed #C00000")) === J({ c: "#C00000", w: 1.5, dash: "dash" }) && J(B.fromCss("2.25pt solid #0000ff")) === J({ c: "#0000FF", w: 2.25 }) && J(B.fromCss("1pt dotted red")) === J({ c: "#FF0000", w: 1, dash: "dot" }) && B.fromCss("none") === null && B.fromCss("") === null);
  ok("fromCss - Excel HTML(.5 · 1.0 · 2.0pt) = 가는 · 중간 · 굵은", B.fromCss(".5pt solid windowtext", true) === "#000000" && J(B.fromCss("1.0pt dashed #C00000", true)) === J({ c: "#C00000", w: 1.5, dash: "dash" }) && J(B.fromCss("2.0pt double windowtext", true)) === J({ c: "#000000", w: 2.25 }));
  ok("복사 → 붙여넣기 왕복(cssSide → fromCss)", [{ c: "#FF0000", w: 1.5, dash: "dash" }, { c: "#000000", w: 2.25 }, { c: "#00FF00", w: 0.75, dash: "dot" }].every((x) => J(B.fromCss(B.cssSide(x))) === J(B.enc(x))) && B.fromCss(B.cssSide({ c: "#BFBFBF", w: 0.75 })) === "#BFBFBF");
}
// ---------------------------------------------------------------- 겹침 접기(fold) - 공용 사례(sheet_border.py 와 같이 읽는다)
{
  const C = require(path.join(__dirname, "sheet_border_fold_cases.json")).cases;
  for (const k of C) { const bx = JSON.parse(J(k.boxes)); B.fold(bx); ok("fold - " + k.name, J(bx.map((b) => b.bd)) === J(k.want), bx.map((b) => b.bd)); }
  ok("fromCss - Excel 쇄선(dot-dash · dot-dot-dash · dot-dash-slanted) = 대시 · hairline = 가는 실선", J(B.fromCss(".5pt dot-dash windowtext", true)) === J({ c: "#000000", w: 0.75, dash: "dash" }) && J(B.fromCss("1.0pt dot-dot-dash #C00000", true)) === J({ c: "#C00000", w: 1.5, dash: "dash" }) && J(B.fromCss("1.0pt dot-dash-slanted #0070C0", true)) === J({ c: "#0070C0", w: 1.5, dash: "dash" }) && B.fromCss(".5pt hairline windowtext", true) === "#000000");
}
console.log(`\nsheet_border_check: ${n - bad}/${n} 통과${bad ? ` · 실패 ${bad}` : ""}`);
process.exit(bad ? 1 : 0);
