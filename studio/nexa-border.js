/* nexa-slide 표 칸 테두리 codec(PG-134 ⑤ 1단계) - 네 저장 형식 ↔ 공용 기준 꼴. DOM 없음(tests/nexa_border_check.js).
   저장 형식은 바꾸지 않는다(옛 문서 · PPTX/DOCX/XLSX 결과 그대로) - 기준 꼴은 메모리 안에서만 쓴다.
   기준 꼴 - 변마다 세 상태:
     undefined          = 정하지 않음(표 기본 선을 따른다)
     { w: 0 }           = 선 없음(명시)
     { c?, w, dash? }   = 선. c = 색(화면의 토큰 · 팔레트 이름 또는 #hex - 없으면 그 화면의 기본 선 색) · w = pt ·
                          dash = 없음(실선) | "dash" | "dot" | "double"(페이지만 저장할 수 있다 - 지나가게만)
   칸 = { t, r, b, l }.
   형식:
     슬라이드 변 [색, 굵기 px, 종류?] - 렌더 표 borders [[행, 열, 변, 색?, 굵기?, 종류?]] · 표 객체 칸 bd { T, B, L, R }   fromSlideSide · toSlideSide · fromSlideBorders · toSlideBorders · fromObjBd · toObjBd
     페이지 칸 border { top, right, bottom, left: "none" | "thick" | { w(pt), c, dash } }                                   fromPageSide · toPageSide · fromPage · toPage
     시트 칸 bd "line" | 색 | { t, r, b, l: 색 | { c?, w(pt), dash? } } - 색 글 = 0.75pt 실선(그 밖 굵기는 객체)               fromSheetSide · toSheetSide · fromSheet · toSheet
     클립 모형 변 색(1px) | { c, w(px), dash? } | { w: 0 }(nexa-clip.js 공용 모형)                                          fromClip · toClip
   지우기 = clearPlan(고른 상자의 변 + 이웃 칸의 맞닿은 변). 파이썬 codec 은 없다(파이썬은 형식 사이를 바꾸지 않는다). */
(function (root) {
  "use strict";
  const SIDES = ["t", "r", "b", "l"], OPP = { t: "b", b: "t", l: "r", r: "l" }, THIN = 0.75, PX = 4 / 3;
  const DASH = { dash: "dash", dot: "dot", double: "double" }, DASH2 = { dash: "dash", dot: "dot" };  // DASH2 = 슬라이드 · 시트가 저장하는 종류(두 줄 double 은 실선으로)
  const r2 = (v) => Math.round(v * 100) / 100;
  /** 색 → #rrggbb(#rgb 는 늘림 · #rrggbbaa 는 그대로) | null */
  const hex = (v) => { const s = String(v || ""); return /^#[0-9a-f]{3}$/i.test(s) ? "#" + [...s.slice(1)].map((x) => x + x).join("") : /^#[0-9a-f]{6}([0-9a-f]{2})?$/i.test(s) ? s : null; };
  /** 기준 꼴 선 하나를 만든다(키 순서 c · w · dash 고정) */
  function line(c, w, dash, kinds) { const o = {}; if (c) o.c = c; o.w = w; if ((kinds || DASH)[dash]) o.dash = dash; return o; }
  const isNone = (s) => !!s && !(+s.w > 0);

  // ---------------------------------------------------------------- 클립 모형(px)
  /** 클립 모형 변 → 기준 꼴 - 색 글(옛 꼴 1px) · { c, w(px) ≤ 20, dash? } · { w: 0 } · "none" */
  function fromClip(v) {
    if (v == null || v === false || v === "") return undefined;
    if (v === "none") return { w: 0 };
    if (typeof v === "string") { const c = hex(v); return c ? { c, w: THIN } : undefined; }
    if (typeof v !== "object") return undefined;
    if ("w" in v && +v.w === 0) return { w: 0 };
    const c = hex(v.c); if (!c) return undefined;
    return line(c, (+v.w > 0 ? Math.min(20, r2(+v.w)) : 1) * 0.75, v.dash);
  }
  /** 기준 꼴 → 클립 모형 변 { c, w(px - 2자리 · ≤ 20), dash? } | { w: 0 } | null - c 가 없으면 defC(없으면 null) */
  function toClip(s, defC) {
    if (!s) return null;
    if (isNone(s)) return { w: 0 };
    const c = hex(s.c) || hex(defC); if (!c) return null;
    return line(c, Math.min(20, r2(s.w * PX)), s.dash);
  }

  // ---------------------------------------------------------------- 슬라이드(px)
  /** 슬라이드 변 [색, 굵기 px, 종류?] → 기준 꼴 - 굵기를 못 읽으면 1px · 0 이하 = 선 없음 · 색 "" = 표 선 색(rule - 기준 꼴의 '기본') */
  function fromSlideSide(v) {
    if (!Array.isArray(v)) return undefined;
    const px = v.length > 1 && v[1] != null && v[1] !== "" && !isNaN(+v[1]) ? +v[1] : 1;
    if (px <= 0) return { w: 0 };
    return line(typeof v[0] === "string" && v[0] ? v[0] : "", px * 0.75, v[2], DASH2);
  }
  /** 기준 꼴 → 슬라이드 변 [색, 굵기 px, 종류?](실선은 두 자리 - 옛 표기) | undefined. 선 없음 = [색, 0](화면은 0px · 색 "" = rule) */
  function toSlideSide(s) {
    if (!s) return undefined;
    if (isNone(s)) return [s.c || "", 0];
    const px = r2(s.w * PX), d = DASH2[s.dash];
    return d ? [s.c || "", px, d] : [s.c || "", px];
  }
  /** 표 객체 칸 bd { T, B, L, R } → 기준 꼴 칸 */
  function fromObjBd(bd) { const o = {}; if (bd && typeof bd === "object") for (const k of SIDES) { const s = fromSlideSide(bd[k.toUpperCase()]); if (s) o[k] = s; } return o; }
  /** 기준 꼴 칸 → 표 객체 칸 bd | null(정한 변 없음) */
  function toObjBd(cell) { const o = {}; for (const k of SIDES) { const v = toSlideSide(cell && cell[k]); if (v) o[k.toUpperCase()] = v; } return Object.keys(o).length ? o : null; }
  const tix = (v) => (v == null || v === "*" || v === "" ? null : isNaN(parseInt(v, 10)) ? false : parseInt(v, 10));
  /** 렌더 표 borders(덧씌우기 - 뒤 항목이 앞을 덮는다 · 행 · 열 null|"*" = 줄 전체) → 기준 꼴 칸 격자 nr × nc(render.js tableCellStyles 의 덮기 - 격자선은 넣지 않는다) */
  function fromSlideBorders(borders, nr, nc) {
    const g = Array.from({ length: nr }, () => Array.from({ length: nc }, () => ({})));
    for (const b of borders || []) {
      if (!Array.isArray(b) || b.length < 3) continue;
      const r = tix(b[0]), c = tix(b[1]), sd = String(b[2] || "").toUpperCase(); if (r === false || c === false || !sd) continue;
      const s = fromSlideSide([b.length > 3 && b[3] ? b[3] : "", b[4], b[5]]);
      for (let i = 0; i < nr; i++) { if (r != null && i !== r) continue; for (let j = 0; j < nc; j++) { if (c != null && j !== c) continue; for (const K of sd) if ("TBLR".includes(K)) g[i][j][K.toLowerCase()] = { ...s }; } }
    }
    return g;
  }
  /** 기준 꼴 칸 격자 → 렌더 표 borders - 칸마다 같은 선인 변을 한 항목으로(변 순서 T B L R) */
  function toSlideBorders(grid) {
    const out = [];
    (grid || []).forEach((row, i) => (row || []).forEach((cell, j) => {
      const by = new Map();
      for (const K of "TBLR") { const v = toSlideSide(cell && cell[K.toLowerCase()]); if (!v) continue; const k = JSON.stringify(v); if (!by.has(k)) by.set(k, [v, ""]); by.get(k)[1] += K; }
      for (const [v, sd] of by.values()) out.push([i, j, sd, ...v]);
    }));
    return out;
  }

  // ---------------------------------------------------------------- 페이지(pt)
  const PAGE = [["t", "top"], ["r", "right"], ["b", "bottom"], ["l", "left"]];
  /** 페이지 변 → 기준 꼴 - "none" = 선 없음 · "thick" = 1.5pt #333333(옛 낱말 - 다시 쓸 때 "thick" 으로 돌아가게 old 표시) · 객체(굵기 없으면 0.5pt · 두 줄 2.25pt) */
  function fromPageSide(v) {
    if (v == null) return undefined;
    if (v === "none") return { w: 0 };
    if (v === "thick") { const o = { c: "#333333", w: 1.5 }; Object.defineProperty(o, "old", { value: "thick" }); return o; }  // old 는 셀 수 없는 표시(JSON · 견주기에 안 보인다)
    if (typeof v !== "object") return undefined;
    const c = hex(v.c);
    return line(c ? c.slice(0, 7) : "", +v.w > 0 ? +v.w : v.dash === "double" ? 2.25 : 0.5, v.dash);
  }
  /** 기준 꼴 → 페이지 변 - 선 없음 = "none" · 옛 "thick" 은 그대로 · 그 밖 { w(pt 2자리), c?, dash? }(c 없으면 화면 기본 #333) | undefined */
  function toPageSide(s) {
    if (!s) return undefined;
    if (isNone(s)) return "none";
    if (s.old === "thick" && s.c === "#333333" && s.w === 1.5 && !s.dash) return "thick";
    const o = { w: r2(s.w) }, c = hex(s.c); if (c) o.c = c.slice(0, 7); if (DASH[s.dash]) o.dash = s.dash;
    return o;
  }
  /** 페이지 칸 border → 기준 꼴 칸 */
  function fromPage(border) { const o = {}; if (border && typeof border === "object") for (const [k, n] of PAGE) { const s = fromPageSide(border[n]); if (s) o[k] = s; } return o; }
  /** 기준 꼴 칸 → 페이지 칸 border | null(정한 변 없음) */
  function toPage(cell) { const o = {}; for (const [k, n] of PAGE) { const v = toPageSide(cell && cell[k]); if (v) o[n] = v; } return Object.keys(o).length ? o : null; }

  // ---------------------------------------------------------------- 시트(pt)
  /** 시트 변 → 기준 꼴 - 색 글(true = "line") = 0.75pt 실선 · 객체 { c?, w, dash? }(w 0 = 선 없음) · 색 "line" = 테마 선 색(기준 꼴의 '기본') */
  function fromSheetSide(v) {
    if (v === true) v = "line";
    if (typeof v === "string") return v ? line(v === "line" ? "" : v, THIN) : undefined;
    if (!v || typeof v !== "object") return undefined;
    if ("w" in v && !(+v.w > 0)) return { w: 0 };
    return line(typeof v.c === "string" && v.c && v.c !== "line" ? v.c : "", +v.w > 0 ? +v.w : THIN, v.dash, DASH2);
  }
  /** 기준 꼴 → 시트 변 - 0.75pt 실선만 색 글(옛 꼴 · c 없으면 "line") · 그 밖은 { c?, w(2자리), dash? }(0.25 · 0.5 · 1pt 가 0.75 로 바뀌지 않게) · 선 없음 = null(시트는 지우기와 같다) */
  function toSheetSide(s) {
    if (!s || isNone(s)) return null;
    const c = typeof s.c === "string" && s.c ? s.c : "line", w = r2(s.w), d = DASH2[s.dash];
    if (!d && w === THIN) return c;
    const o = {}; if (c !== "line") o.c = c; o.w = w; if (d) o.dash = d;
    return o;
  }
  /** 시트 칸 bd → 기준 꼴 칸 */
  function fromSheet(bd) {
    if (bd == null || bd === false) return {};
    const o = {};
    if (typeof bd === "object") { for (const k of SIDES) { const s = fromSheetSide(bd[k]); if (s) o[k] = s; } return o; }
    const s = fromSheetSide(bd); if (s) for (const k of SIDES) o[k] = { ...s };
    return o;
  }
  /** 기준 꼴 칸 → 시트 칸 bd(네 변이 같은 글이면 글 하나 - sheetborder.js pack 과 같다) | null */
  function toSheet(cell) {
    const o = {}; for (const k of SIDES) { const v = toSheetSide(cell && cell[k]); if (v != null) o[k] = v; }
    const ks = Object.keys(o); if (!ks.length) return null;
    if (ks.length === 4 && SIDES.every((k) => typeof o[k] === "string" && o[k] === o.t)) return o.t;
    return o;
  }

  // ---------------------------------------------------------------- 테두리 창 값 → 기준 꼴 · 지우기
  /** 공용 테두리 창 · 마지막 테두리(tborder = { where, w(pt), c("" 기본), dash: solid | dash | dot | none }) → 걸 선의 기준 꼴 - 모양 '없음' = { w: 0 } */
  function fromPick(v) {
    const o = v && typeof v === "object" ? v : {};
    if (o.dash === "none") return { w: 0 };
    return line(typeof o.c === "string" ? o.c : "", +o.w > 0 ? +o.w : THIN, o.dash === "solid" ? "" : o.dash);
  }
  /** 지우기의 이웃 변 - 고른 칸 상자 boxes [{r, c, rs, cs}] 의 네 변이 지나는 줄에 맞닿은 이웃 칸의 반대쪽 변(그 변이 모두 지우는 줄 안일 때만 - 밖으로 이어지면 남긴다).
   *  boxAt(r, c) → 그 자리 칸 상자 {r, c, rs, cs}(병합이면 왼쪽 위) · nr · nc = 표 크기 → [{r, c, s}](고른 상자 자신은 빼고 · 같은 칸 · 변은 한 번).
   *  상자에 sides("TBLR" 일부 - NexaTable.borderSides 결과)가 있으면 그 변들만 본다 = 테두리 창으로 선을 거는 변의 이웃 변(한 변은 한 칸에만 - 걸린 값이 그 변의 유일한 명시 값이 되게 · PG-134 ⑤ ⑥) */
  function clearPlan(boxes, boxAt, nr, nc) {
    const bx = boxes || [], mine = new Set(bx.map((b) => b.r + "," + b.c)), lines = new Set(), out = [], seen = new Set();
    const sidesOf = (b) => (typeof b.sides === "string" ? SIDES.filter((s) => b.sides.toLowerCase().includes(s)) : SIDES);
    const segs = (b, s) => {  // 상자의 한 변이 지나는 칸 사이 조각들(sheetborder.js segs 와 같다) - r · c = 그 조각 건너편 칸
      const o = [];
      if (s === "t" || s === "b") { const y = s === "t" ? b.r : b.r + b.rs; for (let c = b.c; c < b.c + b.cs; c++) o.push({ k: `h:${y}:${c}`, r: s === "t" ? y - 1 : y, c }); }
      else { const x = s === "l" ? b.c : b.c + b.cs; for (let r = b.r; r < b.r + b.rs; r++) o.push({ k: `v:${x}:${r}`, r, c: s === "l" ? x - 1 : x }); }
      return o;
    };
    for (const b of bx) for (const s of sidesOf(b)) for (const q of segs(b, s)) lines.add(q.k);
    for (const b of bx) for (const s of sidesOf(b)) for (const q of segs(b, s)) {
      if (q.r < 0 || q.c < 0 || q.r >= nr || q.c >= nc) continue;
      const n = boxAt(q.r, q.c); if (!n || mine.has(n.r + "," + n.c)) continue;
      const k = n.r + "," + n.c + "," + OPP[s]; if (seen.has(k)) continue; seen.add(k);
      if (segs(n, OPP[s]).every((p) => lines.has(p.k))) out.push({ r: n.r, c: n.c, s: OPP[s] });
    }
    return out;
  }

  root.NexaBorder = { SIDES, OPP, THIN, PX, hex, r2, fromClip, toClip, fromSlideSide, toSlideSide, fromObjBd, toObjBd, fromSlideBorders, toSlideBorders,
    fromPageSide, toPageSide, fromPage, toPage, fromSheetSide, toSheetSide, fromSheet, toSheet, fromPick, clearPlan };
  if (typeof module !== "undefined" && module.exports) module.exports = root.NexaBorder;
})(typeof window !== "undefined" ? window : globalThis);
