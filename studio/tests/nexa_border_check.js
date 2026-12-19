// 표 칸 테두리 codec(nexa-border.js · PG-134 ⑤ 1단계) - 네 저장 형식 ↔ 기준 꼴 왕복 · 껍데기(nexa-clip · sheetborder)가 옛 결과와 같은가 ·
// 시트 얇은 실선 보존 · '없음' 과 '지우기'(세 형식) · 슬라이드 · 페이지 화면 함수(studio.js · page.js 에서 떼어 가짜 표로) · 표 객체 붙여넣기(칸 선 = 칸 bd - PG-134 ⑤ ⑥) · 두 겹 선.
// 실행: node studio/tests/nexa_border_check.js
const fs = require("fs"), path = require("path"), dir = path.join(__dirname, "..");
global.window = global;
for (const f of ["nexa-border.js", "render.js", "nexa-table.js", "nexa-htmlgrid.js", "nexa-rich.js", "nexa-clip.js", "sheetborder.js"]) require(path.join(dir, f));
const NB = global.NexaBorder, C = global.NexaClip, SB = global.NexaSheetBd, Render = global.Render, NexaTable = global.NexaTable, J = (o) => JSON.stringify(o);
let pass = 0, fail = 0;
const ok = (n, c, d) => { if (c) pass++; else { fail++; console.log("FAIL " + n + (d === undefined ? "" : " :: " + J(d))); } };
const same = (a, b) => J(a) === J(b);
const sortK = (o) => (Array.isArray(o) ? o.map(sortK) : o && typeof o === "object" ? Object.fromEntries(Object.keys(o).sort().map((k) => [k, sortK(o[k])])) : o), sameSet = (a, b) => J(sortK(a)) === J(sortK(b));  // 키 순서는 보지 않는다

// ---------------------------------------------------------------- ① 네 형식 ↔ 기준 꼴 왕복(값 보존)
{
  // 페이지 - 옛 낱말 "thick" · "none" 은 그대로 · 객체는 키 순서까지 · double 은 지나간다
  for (const v of ["thick", "none", { w: 1.5, c: "#c00000", dash: "dash" }, { w: 0.5, c: "#333333" }, { w: 2.25, dash: "double" }, { w: 3, c: "#00FF00", dash: "dot" }])
    ok("페이지 변 왕복 " + J(v), same(NB.toPageSide(NB.fromPageSide(v)), v), NB.toPageSide(NB.fromPageSide(v)));
  ok("페이지 'thick' = 1.5pt #333333 실선(기준 꼴 - old 표시는 셀 수 없음)", same(NB.fromPageSide("thick"), { c: "#333333", w: 1.5 }) && NB.fromPageSide("thick").old === "thick");
  ok("페이지 같은 굵기 · 색으로 새로 만든 선은 객체(낱말로 바꾸지 않는다)", same(NB.toPageSide({ c: "#333333", w: 1.5 }), { w: 1.5, c: "#333333" }));
  ok("페이지 굵기 없는 객체 = 0.5pt · 두 줄은 2.25pt(그리기 cellLook 과 같다)", NB.fromPageSide({ c: "#111111" }).w === 0.5 && NB.fromPageSide({ dash: "double" }).w === 2.25);
  const pg = { top: "thick", right: "none", bottom: { w: 1, c: "#123456" } };
  ok("페이지 칸 왕복 · 모르는 변 없음", same(NB.toPage(NB.fromPage(pg)), pg) && NB.toPage({}) === null && same(NB.fromPage(null), {}), NB.toPage(NB.fromPage(pg)));
  // 슬라이드 - 변 [색, px, 종류?] · 실선은 두 자리(옛 표기) · 색 "" = rule
  for (const v of [["primary", 2, "dash"], ["", 1], ["#FF0000", 1.5], ["outline-variant", 3, "dot"], ["", 0.5]])
    ok("슬라이드 변 왕복 " + J(v), same(NB.toSlideSide(NB.fromSlideSide(v)), v), NB.toSlideSide(NB.fromSlideSide(v)));
  ok("슬라이드 굵기 없음 · 못 읽음 = 1px · 0 이하 = 선 없음 · 모르는 종류 = 실선", NB.fromSlideSide(["s1"]).w === 0.75 && NB.fromSlideSide(["s1", "x"]).w === 0.75 && same(NB.fromSlideSide(["s1", 0]), { w: 0 }) && !NB.fromSlideSide(["s1", 1, "wavy"]).dash);
  const ob = { T: ["s1", 1], R: ["#FF0000", 1.5, "dash"] };
  ok("표 객체 칸 bd 왕복", same(NB.toObjBd(NB.fromObjBd(ob)), ob) && NB.toObjBd({}) === null, NB.toObjBd(NB.fromObjBd(ob)));
  const bs = [[1, 1, "TBLR", "s1", 1], [null, 1, "L"], [1, 1, "T", "", 2, "dot"]], g = NB.fromSlideBorders(bs, 3, 3);
  ok("렌더 표 borders → 칸 격자(줄 전체 · 뒤 항목이 덮는다 · 색 없음 = 기본)", same(g[1][1], { t: { w: 1.5, dash: "dot" }, b: { c: "s1", w: 0.75 }, l: { w: 0.75 }, r: { c: "s1", w: 0.75 } }) && same(g[0][1], { l: { w: 0.75 } }) && same(g[2][0], {}), g[1][1]);
  ok("칸 격자 → borders(칸마다 같은 선의 변을 한 항목으로) → 다시 격자 = 같다", sameSet(NB.fromSlideBorders(NB.toSlideBorders(g), 3, 3), g), NB.toSlideBorders(g));
  // 시트 - 0.75pt 실선만 색 글 · 그 밖은 객체 · 색 "line" = 기본
  for (const v of ["line", "#FF0000", "accent", { w: 0.5 }, { c: "#FF0000", w: 0.25 }, { w: 1 }, { c: "accent", w: 1.5, dash: "dot" }, { w: 2.25, dash: "dash" }])
    ok("시트 변 왕복 " + J(v), same(NB.toSheetSide(NB.fromSheetSide(v)), v), NB.toSheetSide(NB.fromSheetSide(v)));
  ok("시트 true = line · 칸 글 하나 = 네 변 · 네 변 같은 글이면 글 하나로", same(NB.toSheetSide(NB.fromSheetSide(true)), "line") && NB.toSheet(NB.fromSheet("#FF0000")) === "#FF0000" && same(NB.toSheet(NB.fromSheet({ t: "line", b: { w: 2.25 } })), { t: "line", b: { w: 2.25 } }));
  ok("시트 두 줄(double)은 저장 꼴에 없다 → 실선", same(NB.toSheetSide({ w: 2.25, dash: "double" }), { w: 2.25 }));
  // 클립 모형(px)
  for (const v of [{ c: "#C00000", w: 2, dash: "dash" }, { c: "#112233", w: 1 }, { w: 0 }, { c: "#112233", w: 3, dash: "double" }, { c: "#11223344", w: 1.5 }])
    ok("클립 변 왕복 " + J(v), same(NB.toClip(NB.fromClip(v)), v), NB.toClip(NB.fromClip(v)));
  ok("클립 색 글 = 1px(0.75pt) · 'none' = 선 없음 · 모르는 값 = 정하지 않음", same(NB.fromClip("#abc"), { c: "#aabbcc", w: 0.75 }) && same(NB.fromClip("none"), { w: 0 }) && NB.fromClip("primary") === undefined && NB.fromClip(null) === undefined);
  // 반올림 · 세 상태
  ok("px/pt 반올림 2자리", same(NB.toSlideSide({ w: 1 }), ["", 1.33]) && NB.toPageSide({ w: 0.333 }).w === 0.33 && NB.toClip({ c: "#000000", w: 2 }).w === 2.67 && same(NB.toSheetSide({ w: 0.7501 }), "line"));
  const none = { w: 0 };
  ok("세 상태 - 정하지 않음(undefined)은 어느 형식에도 쓰지 않는다", NB.toPageSide(undefined) === undefined && NB.toSlideSide(undefined) === undefined && NB.toSheetSide(undefined) === null && NB.toClip(undefined) === null);
  ok("세 상태 - 선 없음 = 페이지 'none' · 슬라이드 [\"\", 0] · 시트 null(지우기와 같다) · 클립 {w:0}", NB.toPageSide(none) === "none" && same(NB.toSlideSide(none), ["", 0]) && NB.toSheetSide(none) === null && same(NB.toClip(none), none));
  ok("세 상태 - 선 = 각 형식 단위(pt · px)", same(NB.toPageSide({ w: 1.5 }), { w: 1.5 }) && same(NB.toSlideSide({ w: 1.5 }), ["", 2]) && same(NB.toSheetSide({ w: 1.5 }), { w: 1.5 }));
  ok("double 은 페이지 · 클립으로 지나가고 슬라이드 · 시트는 실선", NB.toPageSide({ w: 2.25, dash: "double" }).dash === "double" && NB.toClip({ c: "#000000", w: 2.25, dash: "double" }).dash === "double" && NB.toSlideSide({ w: 2.25, dash: "double" }).length === 2);
  // 테두리 창 값 → 기준 꼴
  ok("fromPick - 실선 · 기본 색 · 모양 없음", same(NB.fromPick({ where: "all", w: 1, c: "", dash: "solid" }), { w: 1 }) && same(NB.fromPick({ w: 2.25, c: "#FF0000", dash: "dash" }), { c: "#FF0000", w: 2.25, dash: "dash" }) && same(NB.fromPick({ w: 3, dash: "none" }), { w: 0 }));
}

// ---------------------------------------------------------------- ② 껍데기 = 옛 결과(nexa-clip 0.26.3 의 식을 그대로 옮겨 견준다)
{
  const BD_CSS = { dash: "dashed", dot: "dotted", double: "double" };
  const bdHex = (v) => { const s = String(v || ""); return /^#[0-9a-f]{3}$/i.test(s) ? "#" + [...s.slice(1)].map((x) => x + x).join("") : /^#[0-9a-f]{6}([0-9a-f]{2})?$/i.test(s) ? s : null; };
  function bdSide(v) {
    if (v == null || v === false || v === "") return null;
    if (v === "none") return { w: 0 };
    if (typeof v === "string") { const c = bdHex(v); return c ? { c, w: 1 } : null; }
    if (typeof v !== "object") return null;
    if ("w" in v && +v.w === 0) return { w: 0 };
    const c = bdHex(v.c); if (!c) return null;
    const w = +v.w > 0 ? Math.min(20, Math.round(+v.w * 100) / 100) : 1;
    return { c, w, ...(BD_CSS[v.dash] ? { dash: v.dash } : {}) };
  }
  const bdPt = (px) => Math.round(px * 0.75 * 100) / 100, bdPx = (pt) => Math.round(((pt * 4) / 3) * 100) / 100, slideDash = (v) => (v === "dash" || v === "dot" ? v : "");
  function bdOfPage(border) {
    if (!border || typeof border !== "object") return null;
    const o = {};
    [["top", "t"], ["right", "r"], ["bottom", "b"], ["left", "l"]].forEach(([s, k]) => {
      const v = border[s]; if (v == null) return;
      if (v === "none") o[k] = { w: 0 };
      else if (v === "thick") o[k] = { c: "#333333", w: 2 };
      else if (typeof v === "object") { const c = bdHex(v.c) || "#333333"; o[k] = { c: c.slice(0, 7).toUpperCase(), w: bdPx(+v.w > 0 ? +v.w : v.dash === "double" ? 2.25 : 0.5), ...(BD_CSS[v.dash] ? { dash: v.dash } : {}) }; }
    });
    return Object.keys(o).length ? o : null;
  }
  function pageOfBd(bd) {
    if (!bd) return null;
    const b = typeof bd === "string" ? { t: bd, r: bd, b: bd, l: bd } : bd, o = {};
    [["t", "top"], ["r", "right"], ["b", "bottom"], ["l", "left"]].forEach(([k, s]) => { const v = bdSide(b[k]); if (!v) return; o[s] = v.w > 0 ? { w: bdPt(v.w), c: String(v.c).slice(0, 7).toUpperCase(), ...(v.dash ? { dash: v.dash } : {}) } : "none"; });
    return Object.keys(o).length ? o : null;
  }
  function bdOfSlide(bd, col) {
    if (!bd || typeof bd !== "object") return null;
    const o = {};
    for (const K of ["T", "R", "B", "L"]) { const v = bd[K]; if (!Array.isArray(v)) continue; const c = col(v[0]), px = +v[1]; if (!c) continue; o[K.toLowerCase()] = isFinite(px) && px <= 0 ? { w: 0 } : { c, w: Math.min(20, isFinite(px) && px > 0 ? px : 1), ...(slideDash(v[2]) ? { dash: v[2] } : {}) }; }
    return Object.keys(o).length ? o : null;
  }
  function bdBorders(cells, nr, nc) {
    const out = [];
    for (let i = 0; i < nr; i++) for (let j = 0; j < nc; j++) {
      const b = cells && cells[i] && cells[i][j] && cells[i][j].bd; if (!b || typeof b !== "object") continue;
      for (const k of ["t", "r", "b", "l"]) { const s = bdSide(b[k]); if (s && s.w > 0) out.push([i, j, k.toUpperCase(), s.c, Math.max(0.5, Math.min(20, s.w)), ...(slideDash(s.dash) ? [s.dash] : [])]); }
    }
    return out;
  }
  let seed = 1345; const rnd = (k) => { seed = (seed * 1103515245 + 12345) % 2147483648; return seed % k; }, pick = (a) => a[rnd(a.length)];
  const COLS = ["#c00000", "#ABC", "#112233", "#11223344", "primary", "", null, "red"], DS = [undefined, "dash", "dot", "double", "solid", "wavy"], WS = [undefined, 0, 0.5, 0.75, 1, 1.5, 2, 2.25, 3, 25, "x", -1];
  const side = () => { const k = rnd(6); if (k === 0) return pick(COLS); if (k === 1) return "none"; if (k === 2) return null; const o = {}; const c = pick(COLS); if (c != null) o.c = c; const w = pick(WS); if (w !== undefined) o.w = w; const d = pick(DS); if (d) o.dash = d; return o; };
  const bad = { side: [], page: [], pob: [], slide: [], bb: [] };
  const col = (v) => (/^#/.test(v || "") ? String(v).toUpperCase() : v === "primary" ? "#2C3E50" : null);
  for (let n = 0; n < 4000; n++) {
    const v = side(); if (!same(C.bdSide(v), bdSide(v)) && bad.side.length < 3) bad.side.push([v, C.bdSide(v), bdSide(v)]);
    const pgSide = () => { const k = rnd(4); if (k === 0) return "thick"; if (k === 1) return "none"; if (k === 2) return undefined; const o = {}; const w = pick([undefined, 0.25, 0.5, 1, 1.5, 2.25, 3, 6]); if (w) o.w = w; const c = pick(["#c00000", "#ABC", undefined, "red"]); if (c) o.c = c; const d = pick([undefined, "dash", "dot", "double"]); if (d) o.dash = d; return o; };
    const pg = { top: pgSide(), right: pgSide(), bottom: pgSide(), left: pgSide() };
    if (!same(C.bdOfPage(pg), bdOfPage(pg)) && bad.page.length < 3) bad.page.push([pg, C.bdOfPage(pg), bdOfPage(pg)]);
    const bd = { t: side(), r: side(), b: side(), l: side() };
    if (!same(C.pageOfBd(bd), pageOfBd(bd)) && bad.pob.length < 3) bad.pob.push([bd, C.pageOfBd(bd), pageOfBd(bd)]);
    const sl = {}; for (const K of "TRBL") if (rnd(3)) sl[K] = [pick(["#c00000", "primary", "s1", ""]), pick([1, 2, 0, 1.5, 0.5, 3, 25, "x", undefined]), pick([undefined, "dash", "dot", "solid"])].filter((x, i) => i < 2 || x !== undefined);
    if (!same(C.bdOfSlide(sl, col), bdOfSlide(sl, col)) && bad.slide.length < 3) bad.slide.push([sl, C.bdOfSlide(sl, col), bdOfSlide(sl, col)]);
    const cells = [[{ bd }, { bd: { t: side() } }], [{}, { bd: { r: side(), l: side() } }]];
    if (!same(C.bdBorders(cells, 2, 2), bdBorders(cells, 2, 2)) && bad.bb.length < 3) bad.bb.push([cells, C.bdBorders(cells, 2, 2), bdBorders(cells, 2, 2)]);
  }
  ok("껍데기 bdSide = 옛 식(무작위 4천)", !bad.side.length, bad.side);
  ok("껍데기 bdOfPage = 옛 식(무작위 4천 - thick · none · 굵기 없음 · double)", !bad.page.length, bad.page);
  ok("껍데기 pageOfBd = 옛 식(무작위 4천)", !bad.pob.length, bad.pob);
  ok("껍데기 bdOfSlide = 옛 식(무작위 4천)", !bad.slide.length, bad.slide);
  ok("껍데기 bdBorders = 옛 식(무작위 4천)", !bad.bb.length, bad.bb);
  // 시트 side · enc · clipSide - 옛 식과 같되 0.75 가 아닌 1pt 이하 실선만 다르다(의도 - 얇은 실선 보존)
  const THIN = 0.75, color = (v) => (v === "line" ? "#BFBFBF" : /^#/.test(v) ? v : v === "accent" ? "#C8553D" : null);
  const oldSide = (v) => { if (v === true) v = "line"; if (typeof v === "string") { const c = v ? color(v) : null; return c ? { c, w: THIN } : null; } if (!v || typeof v !== "object") return null; if ("w" in v && !(+v.w > 0)) return null; const c = color(typeof v.c === "string" && v.c ? v.c : "line"); if (!c) return null; const o = { c, w: +v.w > 0 ? +v.w : THIN }; if (v.dash === "dash" || v.dash === "dot") o.dash = v.dash; return o; };
  const oldEnc = (ln) => { const l = ln || {}, c = typeof l.c === "string" && l.c ? l.c : "line", w = +l.w > 0 ? Math.round(+l.w * 100) / 100 : THIN, dash = l.dash === "dash" || l.dash === "dot" ? l.dash : null; if (!dash && w <= 1) return c; const o = {}; if (c !== "line") o.c = c; o.w = w; if (dash) o.dash = dash; return o; };
  const sbad = [], ebad = [];
  for (const v of [true, "line", "#FF0000", "accent", "nope", "", null, { w: 0 }, { w: 1.5 }, { c: "accent", w: 2.25, dash: "dot" }, { c: "line", dash: "dash" }, { w: 0.5 }, { c: "#00FF00", dash: "double" }, { c: "nope", w: 2 }])
    if (!same(SB.side(v, color), oldSide(v))) sbad.push([v, SB.side(v, color), oldSide(v)]);
  for (const c of ["", "line", "#FF0000", "accent"]) for (const w of [undefined, 0.25, 0.5, 0.75, 1, 1.5, 2.25, 3]) for (const dash of [undefined, "solid", "dash", "dot"]) {
    const ln = { c, w, dash }, a = SB.enc(ln), b = oldEnc(ln), thinOther = !(dash === "dash" || dash === "dot") && w != null && w <= 1 && w !== THIN;
    if (thinOther ? !(typeof a === "object" && a.w === w && typeof b === "string") : !same(a, b)) ebad.push([ln, a, b]);
  }
  ok("껍데기 sheetborder side = 옛 식", !sbad.length, sbad);
  ok("껍데기 sheetborder enc = 옛 식(0.75 가 아닌 1pt 이하 실선만 객체로 - 의도)", !ebad.length, ebad.slice(0, 3));
  ok("껍데기 clipSide - 0.75 = 색 글(전과 같다) · 0.5pt = {c, w 0.67px} · 굵은 · 대시 = 전과 같다", SB.clipSide({ c: "#BFBFBF", w: 0.75 }) === "#BFBFBF" && same(SB.clipSide({ c: "#BFBFBF", w: 0.5 }), { c: "#BFBFBF", w: 0.67 }) && same(SB.clipSide({ c: "#FF0000", w: 1.5, dash: "dash" }), { c: "#FF0000", w: 2, dash: "dash" }));
}

// ---------------------------------------------------------------- ③ 시트 얇은 실선 보존 · XLSX 굵기 나눔은 그대로
{
  ok("시트 0.25 · 0.5 · 1pt 실선은 그 굵기 그대로 저장 · 0.75 만 색 글", same(SB.enc({ c: "#FF0000", w: 0.25 }), { c: "#FF0000", w: 0.25 }) && same(SB.enc({ w: 0.5 }), { w: 0.5 }) && same(SB.enc({ w: 1 }), { w: 1 }) && SB.enc({ w: 0.75 }) === "line" && SB.enc({ c: "#FF0000", w: 0.75 }) === "#FF0000");
  const col = (v) => (v === "line" ? "#BFBFBF" : v);
  ok("시트 읽기 - 얇은 굵기가 그대로 읽힌다(옛 색 글은 0.75)", SB.side({ w: 0.5 }, col).w === 0.5 && SB.side("line", col).w === 0.75 && SB.px(0.25) === 1 && SB.px(1) === 1);
  ok("Excel XML(xlsBorder) - 0.25 · 0.5 · 0.75 · 1pt 실선 = 모두 Weight 1(가는 선 - 전과 같은 나눔)", [0.25, 0.5, 0.75, 1].every((w) => /ss:Weight="1"/.test(C.xlsXml({ rows: [[{ v: 1, bd: { t: { c: "#000000", w } } }]] }) || "")));
  ok("HTML 붙여넣기(fromCss)의 1pt 이하 실선 = 가는 선(전과 같다 - 굵기를 가를 수 없다)", SB.fromCss(".5pt solid #FF0000") === "#FF0000" && SB.fromCss("1px solid #FF0000") === "#FF0000" && same(SB.fromCss("2pt solid #FF0000"), { c: "#FF0000", w: 2 }));
}

// ---------------------------------------------------------------- ④ '없음' 과 '지우기'(세 형식)
{
  // 지우기 계획 - 3×3 가운데 칸 → 네 이웃의 맞닿은 변 · 합친 이웃이 지우는 줄 밖으로 이어지면 남긴다
  const one = (ms) => (r, c) => NexaTable.cellBoxes([[r, c]], ms)[0];
  const p1 = NB.clearPlan([{ r: 1, c: 1, rs: 1, cs: 1 }], one([]), 3, 3);
  ok("clearPlan - 가운데 칸 = 위 칸 b · 아래 칸 t · 왼 칸 r · 오른 칸 l", same(p1.map((y) => `${y.r},${y.c},${y.s}`).sort(), ["0,1,b", "1,0,r", "1,2,l", "2,1,t"]), p1);
  const p2 = NB.clearPlan([{ r: 1, c: 1, rs: 1, cs: 1 }], one([{ r: 0, c: 0, rs: 1, cs: 3 }]), 3, 3);
  ok("clearPlan - 위의 합친 칸(3열)의 아래 변은 지우는 줄(1열) 밖으로 이어지므로 남김", !p2.some((y) => y.r === 0), p2);
  const p3 = NB.clearPlan([{ r: 0, c: 0, rs: 1, cs: 1 }, { r: 0, c: 1, rs: 1, cs: 1 }], one([]), 2, 2);
  ok("clearPlan - 표 가장자리 · 고른 칸끼리는 빼고 아래 칸들의 위 변만", same(p3.map((y) => `${y.r},${y.c},${y.s}`).sort(), ["1,0,t", "1,1,t"]), p3);

  // 슬라이드 - studio.js 의 cellBorderPick · cellBorderApply 를 떼어 가짜 표로(slide_cells_check 와 같은 방식)
  const src = fs.readFileSync(path.join(dir, "studio.js"), "utf8");
  const line = (key) => { const l = src.split("\n").find((x) => x.includes(key)); if (!l) throw new Error("없음 " + key); return l; };
  const a = src.indexOf("  const objRows = (el) =>"), b = src.indexOf("  function cellsClearStyle() {");
  const body = [
    "const GRID = 8, SW = 1280, SH = 720; const toast = () => {};",
    "let snaps = 0; const snapshot = () => { snaps++; }, afterChange = () => {}, drawSel = () => {}, renderFtb = () => {}, renderProps = () => {};",
    "const slide = () => SL, selEl = () => SL.elements.find((x) => x.id === S.sel) || null, textToTable = () => [], startCellEdit = () => {}, fitRows = () => {}, refitTables = () => {}, evenLines = () => {}, cellRowCol = () => {};",
    "const elPortable = () => [], elPlain = () => '';",
    line("const clone = (o) =>"), line("const isTbl = (x) =>"), line("const rawText = (t) =>"),
    src.slice(a, b),
    "return { cellBorderPick, cellBorderApply, cellsPasteBlock, get snaps() { return snaps; } };",
  ].join("\n");
  const NexaColor = { tbWhere: (w) => (/^each:/.test(w || "") ? "top" : w || "all") };
  const mk = () => {
    const SL = { elements: [
      { id: "t1", type: "table", x: 0, y: 0, w: 300, h: 90, rows: [["a", "b", "c"], ["d", "e", "f"], ["g", "h", "i"]], colW: [1, 1, 1], size: 16 },
      { id: "t2", type: "table-obj", x: 0, y: 100, w: 300, h: 90, cols: [{ w: 1 }, { w: 1 }, { w: 1 }], rows: [0, 1, 2].map((i) => ({ h: 30, cells: ["a", "b", "c"].map((x) => x + i) })), style: { header: false, rule: "#ECE8E8" } },
    ] };
    const S = { sel: "t1", cell: null };
    const F = new Function("Render", "NexaTable", "NexaClip", "NexaColor", "NexaBorder", "SL", "S", "OBJ", body)(Render, NexaTable, C, NexaColor, NB, SL, S, null);
    return { SL, S, F };
  };
  const sel = (o, id, cells) => { o.S.sel = id; o.S.cell = { id, set: new Set(cells.map(([r, c]) => `${r},${c}`)), anchor: cells[0] }; };
  const el = (o, id) => o.SL.elements.find((x) => x.id === id);
  const s1 = mk(); sel(s1, "t1", [[1, 1]]);
  s1.F.cellBorderPick({ where: "box", w: 1.5, c: "", dash: "none" });
  ok("슬라이드 렌더 표 '없음'(바깥) = 굵기 0 항목(화면 0px - 표 기본 선을 가린다)", same(el(s1, "t1").borders, [[1, 1, "TBLR", "", 0]]) && Render.tableGrid(el(s1, "t1")).cells[1][1].bd.T[1] === 0, el(s1, "t1").borders);
  s1.F.cellBorderPick({ where: "all", w: 2.25, c: "primary", dash: "dash" });
  ok("슬라이드 렌더 표 창 값(pt) → px 저장(2.25pt = 3px) · 종류 여섯째 자리", same(el(s1, "t1").borders, [[1, 1, "TBLR", "primary", 3, "dash"]]), el(s1, "t1").borders);
  el(s1, "t1").borders.push([0, 1, "BL", "s1", 1], [1, 0, "R", "s1", 1], [2, 1, "T", "s1", 1], [null, 2, "L"]);
  s1.F.cellBorderPick({ where: "clear", w: 1, c: "", dash: "solid" });
  ok("슬라이드 렌더 표 '지우기' = 고른 칸 항목 + 이웃의 맞닿은 변(위 칸 B · 왼 칸 R · 아래 칸 T)까지 · 이웃의 다른 변 · 줄 전체 항목은 남음", same(el(s1, "t1").borders, [[0, 1, "L", "s1", 1], [null, 2, "L"]]) && s1.F.snaps === 3, el(s1, "t1").borders);
  const s2 = mk(); sel(s2, "t2", [[0, 0], [0, 1]]);
  s2.F.cellBorderPick({ where: "inner", w: 1, c: "#FF0000", dash: "solid" });
  ok("슬라이드 표 객체(격자 끔) 안쪽 = 칸 bd(1pt = 1.33px · 실선 두 자리)", same(el(s2, "t2").rows[0].cells[0].bd, { R: ["#FF0000", 1.33] }) && same(el(s2, "t2").rows[0].cells[1].bd, { L: ["#FF0000", 1.33] }), el(s2, "t2").rows[0].cells);
  s2.F.cellBorderPick({ where: "bottom", dash: "none" });
  ok("슬라이드 표 객체 '없음'(아래) = 칸 bd 굵기 0 · 색 = 표 rule", same(el(s2, "t2").rows[0].cells[0].bd, { R: ["#FF0000", 1.33], B: ["#ECE8E8", 0] }), el(s2, "t2").rows[0].cells[0].bd);
  el(s2, "t2").rows[1].cells[0] = { v: "a1", bd: { T: ["s1", 1], L: ["s1", 1] } }; el(s2, "t2").rows[0].cells[2] = { v: "c0", bd: { L: ["s1", 2] } };
  s2.F.cellBorderPick({ where: "clear" });
  const r2 = el(s2, "t2").rows;
  ok("슬라이드 표 객체 '지우기' = 고른 칸 bd 없앰 · 아래 칸 T · 오른 칸 L 도 없앰(이웃의 다른 변은 남음)", !r2[0].cells[0].bd && !r2[0].cells[1].bd && same(r2[1].cells[0].bd, { L: ["s1", 1] }) && !r2[0].cells[2].bd, r2.map((r) => r.cells));
  const s3 = mk(); sel(s3, "t2", [[0, 0], [0, 1]]); el(s3, "t2").style.gridLines = true;
  s3.F.cellBorderPick({ where: "inner", w: 1.5, c: "", dash: "dot" });
  ok("슬라이드 격자 켠 표 객체 = 덧씌우기 borders(전과 같은 자리) · 1.5pt = 2px", same(el(s3, "t2").borders, [[0, 0, "R", "", 2, "dot"], [0, 1, "L", "", 2, "dot"]]), el(s3, "t2").borders);

  // 칸에 붙여넣기(cellsPasteBlock) - 붙인 칸 bd 의 변은 그 칸을 콕 집은 덧씌우기에서 뺀다(덧씌우기 > 칸 bd 라 안 빼면 붙인 선이 안 보인다) · 줄 전체 항목 · 다른 변은 남음 (PG-134 ⑤ ⑥)
  const RED = ["#FF0000", 2], GR = ["#ECE8E8", 1];
  const s4 = mk(); el(s4, "t2").style.gridLines = true; el(s4, "t2").borders = [[0, 0, "TBLR", "#00FF00", 1], [null, 0, "L", "#0000FF", 1], [1, 1, "T", "#00FF00", 1]]; sel(s4, "t2", [[0, 0]]);
  s4.F.cellsPasteBlock([[{ v: "x", bd: { B: RED, R: RED } }]]);
  const g4 = Render.tableGrid(el(s4, "t2"));
  ok("칸에 붙여넣기 - 칸 bd 로 · 겹친 덧씌우기 변(B · R)만 지움 · 다른 변 · 줄 전체 · 다른 칸 항목은 남음 · 격자 켠 표에서 붙인 아래 · 오른 변이 보임", same(el(s4, "t2").rows[0].cells[0], { v: "x", bd: { B: RED, R: RED } }) && same(el(s4, "t2").borders, [[0, 0, "TL", "#00FF00", 1], [null, 0, "L", "#0000FF", 1], [1, 1, "T", "#00FF00", 1]])
    && same(g4.cells[0][0].bd, { B: RED, R: RED, T: ["#00FF00", 1], L: ["#0000FF", 1] }), [el(s4, "t2").borders, g4.cells[0][0].bd]);
  const s5 = mk(); el(s5, "t2").style.gridLines = true; el(s5, "t2").borders = [[0, 0, "B", "#00FF00", 1]]; sel(s5, "t2", [[0, 0]]);
  s5.F.cellsPasteBlock([[{ v: "x", bd: { B: RED } }]]);
  ok("칸에 붙여넣기 - 덧씌우기 항목의 변이 모두 겹치면 항목째 · 마지막이면 borders 키째 지움", !("borders" in el(s5, "t2")) && same(Render.tableGrid(el(s5, "t2")).cells[0][0].bd.B, RED), el(s5, "t2"));
  const s6 = mk(); el(s6, "t2").borders = [[0, 0, "B", "#00FF00", 1]]; sel(s6, "t2", [[0, 0]]);
  s6.F.cellsPasteBlock([[{ v: "x" }]]);
  ok("칸에 붙여넣기 - 붙인 칸에 선이 없으면 덧씌우기는 그대로(지울 변 없음)", same(el(s6, "t2").borders, [[0, 0, "B", "#00FF00", 1]]), el(s6, "t2").borders);

  // 붙여넣은 칸 bd(격자 켠 표 객체) 위에 테두리 창 - '이 변만' · '없음' · '지우기' 가 붙인 선과 어긋나지 않는다(0.26.8 - 격자에 가려 있던 B · R 도 이제 보이는 칸 bd)
  const pasted = () => { const o = mk(); const t = el(o, "t2"); t.style.gridLines = true; t.rows[0].cells[0] = { v: "a0", bd: { T: RED, B: RED, L: RED, R: RED } }; t.rows[1].cells[0] = { v: "a1", bd: { T: RED } }; sel(o, "t2", [[0, 0]]); return o; };
  const q1 = pasted(); q1.F.cellBorderApply("each:T", { w: 1, c: "#0000FF", dash: "" });
  const gq1 = Render.tableGrid(el(q1, "t2"));
  ok("붙인 칸 bd + '이 변만(위)' = 칸 bd 지우고 덧씌우기 위만 · 아래 · 오른 변은 격자로 돌아감(붙인 B · R 이 남지 않음)", !el(q1, "t2").rows[0].cells[0].bd && same(el(q1, "t2").borders, [[0, 0, "T", "#0000FF", 1]]) && same(gq1.cells[0][0].bd, { B: GR, R: GR, T: ["#0000FF", 1], L: GR }), [el(q1, "t2").rows[0].cells[0], gq1.cells[0][0].bd]);
  const q2 = pasted(); q2.F.cellBorderPick({ where: "right", dash: "none" });
  ok("붙인 칸 bd + '없음'(오른쪽) = 덧씌우기 굵기 0 이 붙인 R 을 덮음 · 다른 붙인 변은 남음", same(el(q2, "t2").borders, [[0, 0, "R", "", 0]]) && Render.tableGrid(el(q2, "t2")).cells[0][0].bd.R[1] === 0 && same(Render.tableGrid(el(q2, "t2")).cells[0][0].bd.B, RED), Render.tableGrid(el(q2, "t2")).cells[0][0].bd);
  const q3 = pasted(); q3.F.cellBorderPick({ where: "clear" });
  const gq3 = Render.tableGrid(el(q3, "t2"));
  ok("붙인 칸 bd + '지우기' = 그 칸 bd · 아래 칸의 맞닿은 T 까지 지움 → 격자 선만(붙인 선이 남지 않음)", !el(q3, "t2").rows[0].cells[0].bd && !el(q3, "t2").rows[1].cells[0].bd && !el(q3, "t2").borders && same(gq3.cells[0][0].bd, { B: GR, R: GR, T: GR, L: GR }), [el(q3, "t2").rows[1].cells[0], gq3.cells[0][0].bd]);
  // 한 변은 한 칸에만(0.26.11 objpastebd ⑦b) - 테두리 창으로 변을 정하면 맞닿은 이웃 칸의 마주 보는 변(칸 bd · 그 칸을 콕 집은 덧씌우기)을 지운다 → 맞닿은 변 해소 결과 = 적용 값
  const EE = (o) => Render.tableEdges(el(o, "t2")).E;
  const nb = () => { const o = mk(); const t = el(o, "t2"); t.style.gridLines = true; t.rows[0].cells[0] = { v: "a0", bd: { B: RED, R: RED } }; t.rows[0].cells[1] = { v: "b0", bd: { L: RED, T: RED } }; t.rows[1].cells[0] = { v: "a1", bd: { T: RED, L: RED } }; sel(o, "t2", [[0, 0]]); return o; };
  const n1 = nb(); n1.F.cellBorderPick({ where: "right", dash: "none" });
  const e1 = EE(n1);
  ok("한 변 한 칸 - '없음'(오른쪽) = 이웃(0,1) 칸 bd 의 L 을 지움(다른 변 T 는 남음) → 해소 결과 0,0 R · 0,1 L 모두 굵기 0(전에는 이웃 빨강 2 가 이김)", same(el(n1, "t2").borders, [[0, 0, "R", "", 0]]) && same(el(n1, "t2").rows[0].cells[1].bd, { T: RED }) && e1[0][0].R[1] === 0 && e1[0][1].L[1] === 0, [el(n1, "t2").rows[0].cells[1], e1[0][0].R, e1[0][1].L]);
  const n2 = nb(); n2.F.cellBorderApply("bottom", { w: 1, c: "#0000FF", dash: "" });
  const e2 = EE(n2);
  ok("한 변 한 칸 - '아래' 1px = 이웃(1,0) 칸 bd 의 T 를 지움(L 은 남음) → 해소 결과 = 적용 값(이웃 빨강 2 를 이김)", same(el(n2, "t2").rows[1].cells[0].bd, { L: RED }) && same(e2[0][0].B, ["#0000FF", 1]) && same(e2[1][0].T, ["#0000FF", 1]), [el(n2, "t2").rows[1].cells[0], e2[0][0].B, e2[1][0].T]);
  const n3 = nb(); el(n3, "t2").borders = [[0, 1, "LB", "#00FF00", 3], [null, 1, "T", "#00FF00", 1]]; n3.F.cellBorderApply("right", { w: 1, c: "#0000FF", dash: "" });
  ok("한 변 한 칸 - 이웃을 콕 집은 덧씌우기에서도 그 변 글자만 뺌 · 줄 전체 항목은 그대로", same(el(n3, "t2").borders, [[0, 1, "B", "#00FF00", 3], [null, 1, "T", "#00FF00", 1], [0, 0, "R", "#0000FF", 1]]) && same(EE(n3)[0][1].L, ["#0000FF", 1]), [el(n3, "t2").borders, EE(n3)[0][1].L]);
  const n4 = nb(); n4.F.cellBorderApply("top", { w: 1, c: "#0000FF", dash: "" });
  ok("한 변 한 칸 - 표 가장자리 변(맨 위)은 이웃 없음 · 다른 칸 bd 그대로", same(el(n4, "t2").rows[0].cells[1].bd, { L: RED, T: RED }) && same(el(n4, "t2").rows[1].cells[0].bd, { T: RED, L: RED }) && same(el(n4, "t2").borders, [[0, 0, "T", "#0000FF", 1]]), [el(n4, "t2").rows[0].cells[1], el(n4, "t2").borders]);
  // 병합 칸 - 이웃은 병합 사각형의 바깥 변 기준: 아래 행 (1,0)-(1,1) 합친 칸의 T 는 거는 줄이 두 열을 다 덮을 때만 지운다(한 열만이면 밖으로 이어지므로 남긴다 - clearPlan 과 같다)
  const mm = () => { const o = mk(); const t = el(o, "t2"); t.style.gridLines = true; t.rows[1].cells[0] = { v: "a1", span: [1, 2], bd: { T: RED } }; t.rows[1].cells[1] = ""; return o; };
  const m1 = mm(); sel(m1, "t2", [[0, 0], [0, 1]]); m1.F.cellBorderApply("bottom", { w: 1, c: "#0000FF", dash: "" });
  const em1 = EE(m1);
  ok("한 변 한 칸 - 합친 칸 바깥 변: 두 열을 다 덮는 '아래' = 합친 칸 T 지움 → 해소 결과 = 적용 값", !el(m1, "t2").rows[1].cells[0].bd && same(em1[1][0].T, ["#0000FF", 1]) && same(em1[1][1].T, ["#0000FF", 1]), [el(m1, "t2").rows[1].cells[0], em1[1][0].T, em1[1][1].T]);
  const m2 = mm(); sel(m2, "t2", [[0, 0]]); m2.F.cellBorderApply("bottom", { w: 1, c: "#0000FF", dash: "" });
  ok("한 변 한 칸 - 합친 칸 바깥 변이 거는 줄 밖으로 이어지면(한 열만) 합친 칸 T 는 남김", same(el(m2, "t2").rows[1].cells[0].bd, { T: RED }), el(m2, "t2").rows[1].cells[0]);
  const m3 = mk(); el(m3, "t2").style.gridLines = true; el(m3, "t2").rows[0].cells[0] = { v: "a0", span: [2, 1], bd: { R: RED } }; el(m3, "t2").rows[1].cells[0] = ""; sel(m3, "t2", [[0, 1], [1, 1]]); m3.F.cellBorderApply("left", { w: 1, c: "#0000FF", dash: "none" });
  const em3 = EE(m3);
  ok("한 변 한 칸 - 고른 칸들의 '왼쪽 없음'이 합친 칸(2행) 오른 변 전체를 덮으면 그 R 을 지움 → 해소 결과 굵기 0", !el(m3, "t2").rows[0].cells[0].bd && em3[0][1].L[1] === 0 && em3[1][1].L[1] === 0 && em3[0][0].R[1] === 0, [el(m3, "t2").rows[0].cells[0], em3[0][0].R, em3[1][1].L]);
  ok("한 변 한 칸 - '지우기' 뒤 해소 결과 = 격자 선(붙인 선 없음)", same(Render.tableEdges(el(q3, "t2")).E[0][0].B, GR) && !Render.tableEdges(el(q3, "t2")).E[1][0].T, Render.tableEdges(el(q3, "t2")).E[0][0]);
  ok("clearPlan sides - 상자에 sides 가 있으면 그 변들의 이웃만(없으면 네 변 - 지우기 그대로)", same(NB.clearPlan([{ r: 1, c: 1, rs: 1, cs: 1, sides: "B" }], (r, c) => ({ r, c, rs: 1, cs: 1 }), 3, 3), [{ r: 2, c: 1, s: "t" }]) && NB.clearPlan([{ r: 1, c: 1, rs: 1, cs: 1 }], (r, c) => ({ r, c, rs: 1, cs: 1 }), 3, 3).length === 4);

  // 페이지 - page.js 의 setCellBordersStd · setCellBordersX · cellBoxes 를 떼어 가짜 표로
  const psrc = fs.readFileSync(path.join(dir, "page.js"), "utf8");
  const fn = (name) => { const i = psrc.indexOf("  function " + name + "("); if (i < 0) throw new Error("없음 " + name); let d = 0, j = psrc.indexOf("{", i); for (; j < psrc.length; j++) { if (psrc[j] === "{") d++; else if (psrc[j] === "}") { d--; if (!d) break; } } return psrc.slice(i, j + 1); };
  const P = require(path.join(dir, "page-render.js")), NP = P.tableGrid ? P : (globalThis.NexaPage || P.NexaPage);
  const pcode = `const S = { csel: null }; const tableGrid = (t) => NP.tableGrid(t), spanOf = (c) => [c.colspan > 1 ? c.colspan : 1, c.rowspan > 1 ? c.rowspan : 1];
    ${fn("cellBoxes")}\n${fn("setCellBordersStd")}\n${fn("setCellBordersX")}\n return { setCellBordersStd };`;
  const PG = new Function("NP", "NexaTable", "NexaBorder", "NexaColor", pcode)(NP, NexaTable, NB, { tbWhere: (w) => w || "all" });
  const ptab = () => ({ cols: [1, 1, 1], rows: [0, 1, 2].map((r) => ({ id: "r" + r, cells: [0, 1, 2].map((c) => ({ id: `k${r}${c}`, blocks: [] })) })) });
  const cellOf = (t, r, c) => t.rows[r].cells[c];
  const t1 = ptab(); PG.setCellBordersStd(t1, ["k11"], { where: "box", w: 1.5, c: "#C00000", dash: "dash" });
  ok("페이지 바깥 = 네 변 { w, c, dash }(pt 그대로)", same(cellOf(t1, 1, 1).border, { top: { w: 1.5, c: "#C00000", dash: "dash" }, bottom: { w: 1.5, c: "#C00000", dash: "dash" }, left: { w: 1.5, c: "#C00000", dash: "dash" }, right: { w: 1.5, c: "#C00000", dash: "dash" } }), cellOf(t1, 1, 1).border);
  PG.setCellBordersStd(t1, ["k11"], { where: "top", w: 1, c: "", dash: "none" });
  ok("페이지 '없음'(위) = \"none\"(옛 값과 같은 낱말 - 그리기 hidden · DOCX 그대로)", cellOf(t1, 1, 1).border.top === "none" && cellOf(t1, 1, 1).border.left.w === 1.5, cellOf(t1, 1, 1).border);
  PG.setCellBordersStd(t1, ["k12"], { where: "all", w: 0.5, c: "", dash: "solid" });
  ok("페이지 기본 색 = c 없음(그리기 #333 · 표 기본 선 색)", same(cellOf(t1, 1, 2).border.top, { w: 0.5 }), cellOf(t1, 1, 2).border);
  cellOf(t1, 0, 1).border = { bottom: "thick", top: "thick" }; cellOf(t1, 2, 1).border = { top: "none" };
  PG.setCellBordersStd(t1, ["k11"], { where: "clear" });
  ok("페이지 '지우기' = 고른 칸 border 없앰 · 이웃 맞닿은 변(위 칸 bottom · 오른 칸 left · 아래 칸 top)도 · 이웃 다른 변은 남음", !cellOf(t1, 1, 1).border && same(cellOf(t1, 0, 1).border, { top: "thick" }) && !cellOf(t1, 2, 1).border && same(Object.keys(cellOf(t1, 1, 2).border).sort(), ["bottom", "right", "top"]), [cellOf(t1, 0, 1).border, cellOf(t1, 1, 2).border, cellOf(t1, 2, 1).border]);

  // 시트 - '없음' = 그 변을 지운다(지우기와 같은 결과) · plan 의 지우기 · 걸기
  const g = { r1: 1, c1: 1, r2: 1, c2: 1 }, offs = SB.plan(g, [], "box"), clr = SB.plan(g, [], "clear");
  const run = (pl, val) => { const m = {}; for (const e of pl) { const k = e.r + "," + e.c; m[k] = SB.setSide(m[k] || { t: "line", r: "line", b: "line", l: "line" }, e.s, e.on ? val : null); } return m; };
  ok("시트 '없음'(바깥) = 걸 변을 지움 = '지우기'와 같은 결과(이웃 맞닿은 변 포함)", sameSet(run(offs, null), run(clr, null)), [run(offs, null), run(clr, null)]);
}

// ---------------------------------------------------------------- ⑤ 표 객체 붙여넣기 · 두 겹 선(렌더 규칙 확인 - 바꾸지 않는다)
{
  // 붙여넣은 표 객체(tableObj · tableObjEl)는 격자(gridLines)가 켜져 있다 - 0.26.8 부터 칸 자신의 bd 가 격자를 이기므로(render tableCellStyles · common.table_cell_styles) 칸 선은 칸 bd 에 둔다(PG-134 ⑤ ⑥ · DR-P51 - 전에는 덧씌우기 borders)
  const R2 = ["#FF0000", 2], G9 = ["#999999", 1];
  const four = { kind: "table", rows: [["a", "b"]], colW: [100, 100], rowH: [30], rule: "#999999", cells: [[{ bd: { t: { c: "#FF0000", w: 2 }, r: { c: "#FF0000", w: 2 }, b: { c: "#FF0000", w: 2 }, l: { c: "#FF0000", w: 2 } } }, {}]] };
  const t4 = C.tableObj(four), g4 = Render.tableGrid(t4);
  ok("붙여넣기 근거 - 격자 켠 표 객체에서 칸 bd 네 변이 모두 보인다(아래 · 오른 변도 격자에 가려지지 않음 · 0.26.8)", t4.style.gridLines === true && sameSet(g4.cells[0][0].bd, { T: R2, B: R2, L: R2, R: R2 }) && same(g4.cells[0][1].bd, { B: G9, R: G9, T: G9 }), [g4.cells[0][0].bd, g4.cells[0][1].bd]);
  const E4 = Render.tableEdges(t4, g4).E;
  ok("붙여넣기 근거 - 맞닿은 변 해소에서도 붙인 오른 변이 이웃 격자 선을 이긴다(오른 칸 L = 붙인 선)", same(E4[0][0].R, R2) && same(E4[0][1].L, R2) && same(E4[0][0].B, R2), E4[0]);
  const it = { kind: "table", rows: [["a", "b"]], colW: [100, 100], rowH: [30], rule: "#999999", cells: [[{ bd: { b: { c: "#FF0000", w: 2 } } }, {}]] };
  const to = C.tableObj(it), g = Render.tableGrid(to);
  ok("붙여넣은 표 객체(tableObj) - 격자 켬 · 칸 선은 칸 bd · borders 없음 · 격자 위에 보임", to.style.gridLines === true && !("borders" in to) && same(to.rows[0].cells[0], { v: "a", bd: { B: R2 } }) && to.rows[0].cells[1] === "b" && same(g.cells[0][0].bd.B, R2), [to.rows[0].cells, g.cells[0][0].bd]);
  const oldEl = { ...to, rows: [{ h: 30, cells: ["a", "b"] }], borders: [[0, 0, "B", "#FF0000", 2]] };
  ok("옛 문서(표 객체 + 덧씌우기 borders) = 그대로 읽히고 새 꼴(칸 bd)과 같은 그림", same(Render.tableGrid(oldEl).cells, g.cells), [Render.tableGrid(oldEl).cells[0], g.cells[0]]);
  // tableObjEl(밖에서 온 HTML 표 → 표 객체 · studio.js) - 칸 선이 칸 bd 로
  const ssrc = fs.readFileSync(path.join(dir, "studio.js"), "utf8"), si = ssrc.indexOf("  function tableObjEl(");
  let sd = 0, sj = ssrc.indexOf("{", si); for (; sj < ssrc.length; sj++) { if (ssrc[sj] === "{") sd++; else if (ssrc[sj] === "}") { sd--; if (!sd) break; } }
  const rawLine = ssrc.split("\n").find((x) => x.includes("const rawText = (t) =>"));
  const tableObjEl = new Function("NexaClip", "window", ["const SW = 1280, SH = 720;", rawLine, ssrc.slice(si, sj + 1), "return tableObjEl;"].join("\n"))(C, { NexaClip: C });
  const tb = { colW: [100, 100], rowH: [30, 30], rule: "#999999", rows: [[{ t: "가", bd: { b: { c: "#FF0000", w: 2 }, r: { c: "#0000FF", w: 1, dash: "dash" } } }, { t: "나" }], [{ t: "다", cs: 2, bd: { t: { c: "#00FF00", w: 3 } } }, null]] };
  const m = tableObjEl(tb), te = m && m.el;
  ok("붙여넣은 표 객체(tableObjEl · HTML 표) - 칸 선은 칸 bd(종류 셋째 자리) · 합친 칸은 원점 칸에 · borders 없음", !!te && te.style.gridLines === true && !("borders" in te) && sameSet(te.rows[0].cells[0], { v: "가", bd: { B: R2, R: ["#0000FF", 1, "dash"] } }) && te.rows[0].cells[1] === "나" && same(te.rows[1].cells[0], { v: "다", span: [1, 2], bd: { T: ["#00FF00", 3] } }), te && te.rows);
  const viaBd = { ...to, rows: [{ h: 30, cells: [{ v: "a", bd: { B: ["#FF0000", 2] } }, "b"] }] };
  ok("격자 켠 표 객체의 칸 bd 아래 변이 격자 선을 이긴다(0.26.8 · 칸 bd > 격자 - 전에는 격자가 덮었다)", same(Render.tableGrid(viaBd).cells[0][0].bd.B, ["#FF0000", 2]), Render.tableGrid(viaBd).cells[0][0].bd);
  // 한 줄 - '안쪽/모두' 는 맞닿은 두 칸 모두에 변을 두지만 화면은 맞닿은 변을 위·왼쪽 칸의 B/R 한 번만 그린다(0.26.8 resolveEdges - 전에는 두 겹)
  const t = { type: "table", x: 0, y: 0, w: 200, h: 30, rows: [["a", "b"]], colW: [1, 1], size: 16, borders: [[0, 0, "R", "#000000", 2], [0, 1, "L", "#000000", 2]] };
  const html = Render.renderElement ? Render.renderElement(t, 1) : "";
  ok("한 줄 - 안쪽 선은 왼 칸 border-right 하나로만 그린다(오른 칸 border-left 2px 없음 · 0.26.8)", (html.match(/border-right:2px/g) || []).length === 1 && !/border-left:2px/.test(html), html.slice(0, 400));
}

console.log(`nexa_border_check: ${pass}/${pass + fail} 통과${fail ? " · 실패 " + fail : ""}`);
process.exit(fail ? 1 : 0);
