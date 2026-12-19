/* nexa-slide 시트 - 칸 테두리(셀 키 bd)의 순수 규칙(DOM 없음 - tests/sheet_border_check.js). 그리기 · 도구줄은 sheet.js, 고르기 창은 공용 NexaColor.openBorder.
   저장 = bd: "line" | "#hex" | {t, r, b, l: 변} - 변 = 색(팔레트 이름 · #hex = 0.75pt 실선) | {c?, w, dash?}(c 없으면 "line" · w = pt · dash = "dash" | "dot" · 없으면 실선).
     0.75pt 실선만 색 글로 쓰고(옛 꼴 그대로) 네 변이 같은 글이면 글 하나로 접는다 - 0.25 · 0.5 · 1pt 같은 다른 굵기나 모양이 있으면 객체(PG-134 ⑤ - 전에는 1pt 이하를 모두 글로 써서 0.75 로 바뀌었다).
     변 읽기 · 쓰기 · 클립 변은 공용 codec(nexa-border.js - fromSheetSide · toSheetSide · toClip)을 부르는 껍데기.
   읽기 = sides(bd, color) → {t, r, b, l: {c(풀린 색), w(pt), dash?}}(글 변 = w 0.75) - 그리기 · 복사 · 내보내기가 모두 이것을 쓴다.
   쓰기 = plan(g, ms, where) → 칸마다 고칠 변 - 한 변은 소유 칸 한 곳에만(Excel 과 같다): 그은 변의 이웃 칸 맞닿은 반대쪽 변은 지운다 ·
     범위 안 칸 사이 변은 위·왼쪽 칸의 b · r 이 갖는다. '지우기(clear)'도 이웃의 맞닿은 변까지 지운다(이웃 변이 지우는 줄 밖으로 이어지면 남긴다).
   겹침(옛 문서 · 붙여넣기로 한 변에 두 값) = win - 굵은 쪽 · 같으면 그 변이 아래·오른쪽 변인 칸(위·왼쪽 칸의 b · r).
   붙여넣기 · 가져오기 = fold - Excel 처럼 맞닿은 변이 두 칸에 겹쳐 온 것을 소유 칸 하나로(값이 다르면 굵은 쪽 · sheet_border.py 와 같은 규칙).
     sides · side · enc · setSide · pack · plan · win · fold · px · strip · clipSide · cssSide · fromCss */
(function (root) {
  "use strict";
  const NB = root.NexaBorder || (typeof module !== "undefined" && typeof require === "function" ? require("./nexa-border.js") : null);  // 표 칸 테두리 codec(세 화면이 먼저 싣는다)
  const SIDES = ["t", "r", "b", "l"], OPP = { t: "b", b: "t", l: "r", r: "l" }, THIN = 0.75;
  const r2 = (v) => Math.round(v * 100) / 100;
  /** 변 하나 → {c, w(pt), dash?} | null - color(이름) → CSS 색 | null(시트의 bdColor - 팔레트 · 테마 선 색). 객체 변의 w 0 = 선 없음 */
  function side(v, color) {  // 껍데기(codec fromSheetSide) - 색만 화면이 푼다
    const s = NB.fromSheetSide(v); if (!s || !(+s.w > 0)) return null;
    const c = color(s.c || "line"); if (!c) return null;
    const o = { c, w: s.w }; if (s.dash) o.dash = s.dash;
    return o;
  }
  /** 테두리 값 → {t, r, b, l} 변(없는 변은 선 없음) */
  function sides(bd, color) {
    if (bd == null || bd === false) return {};
    const o = {};
    if (typeof bd === "object") { for (const s of SIDES) { const x = side(bd[s], color); if (x) o[s] = x; } return o; }
    const x = side(bd, color); if (x) for (const s of SIDES) o[s] = { ...x };
    return o;
  }
  /** 선 {c, w(pt), dash} → 저장할 변 값 - 0.75pt 실선은 색 글(c 없으면 "line") · 그 밖은 {c?, w, dash?} - 껍데기(codec toSheetSide) */
  function enc(ln) {
    const l = ln || {}, c = typeof l.c === "string" && l.c && l.c !== "line" ? l.c : "";
    return NB.toSheetSide({ ...(c ? { c } : {}), w: +l.w > 0 ? +l.w : THIN, ...(l.dash === "dash" || l.dash === "dot" ? { dash: l.dash } : {}) });
  }
  /** 변 표 {t, r, b, l} → 저장 꼴 - 변이 없으면 null · 네 변이 같은 글이면 글 하나 */
  function pack(o) {
    const ks = SIDES.filter((k) => o[k] != null && o[k] !== false && o[k] !== "");
    if (!ks.length) return null;
    if (ks.length === 4 && ks.every((k) => typeof o[k] === "string" && o[k] === o.t)) return o.t;
    const x = {}; for (const k of ks) x[k] = o[k];
    return x;
  }
  const expand = (bd) => (bd == null || bd === false ? {} : typeof bd === "object" ? { ...bd } : { t: bd, r: bd, b: bd, l: bd });
  /** 테두리 값의 한 변을 바꾼 새 값(val null = 그 변 지움) - 다른 변은 그대로 · 결과가 비면 null */
  function setSide(bd, s, val) {
    const o = expand(bd);
    if (val == null) delete o[s]; else o[s] = val;
    return pack(o);
  }
  /** 저장 꼴로 다듬은 값(비면 null) - 바뀌었는지 견줄 때 */
  const norm = (bd) => pack(expand(bd));
  /** 병합 목록 [{r1, c1, r2, c2}] → (r, c) → 칸 상자 {r, c, rs, cs} */
  function boxer(ms) {
    const at = new Map();
    for (const m of ms || []) for (let r = m.r1; r <= m.r2; r++) for (let c = m.c1; c <= m.c2; c++) at.set(r * 16384 + c, m);
    return (r, c) => { const m = at.get(r * 16384 + c); return m ? { r: m.r1, c: m.c1, rs: m.r2 - m.r1 + 1, cs: m.c2 - m.c1 + 1 } : { r, c, rs: 1, cs: 1 }; };
  }
  /** 상자의 한 변이 지나는 칸 사이 조각들(줄 열쇠) - 가로 줄 h:y:c(y = 그 줄 아래 행) · 세로 줄 v:x:r */
  function segs(b, s) {
    const out = [];
    if (s === "t" || s === "b") { const y = s === "t" ? b.r : b.r + b.rs; for (let c = b.c; c < b.c + b.cs; c++) out.push({ k: `h:${y}:${c}`, r: s === "t" ? y - 1 : y, c }); }
    else { const x = s === "l" ? b.c : b.c + b.cs; for (let r = b.r; r < b.r + b.rs; r++) out.push({ k: `v:${x}:${r}`, r, c: s === "l" ? x - 1 : x }); }
    return out;  // r · c = 그 조각 건너편 칸
  }
  /** 테두리 적용 계획 - g {r1, c1, r2, c2} 고른 범위 · ms 병합 · where(all · box · inner · top · bottom · left · right · clear - NexaColor.TB_WHERE)
   *  → [{r, c, s, on}] (r · c = 칸(병합이면 왼쪽 위) · s = 변 · on = 선을 건다(false = 지운다)) - 지우기가 먼저, 걸기가 뒤(같은 변이면 건다).
   *  변 고르기는 공용 NexaTable.borderSides(sel 칸 상자 · where) - bs 로 바꿀 수 있다(시험) */
  function plan(g, ms, where, bs) {
    const box = boxer(ms), seen = new Set(), boxes = [];
    for (let r = g.r1; r <= g.r2; r++) for (let c = g.c1; c <= g.c2; c++) { const b = box(r, c), k = b.r * 16384 + b.c; if (!seen.has(k)) { seen.add(k); boxes.push(b); } }
    const clear = where === "clear", BS = bs || (root.NexaTable && root.NexaTable.borderSides);
    const picked = BS(boxes, clear ? "all" : where);
    const NM = { T: "t", B: "b", L: "l", R: "r" }, req = new Map(), want = [];  // req = 줄 조각 → 그 조각을 건 상자 변 [{i, s}]
    picked.forEach((y, i) => { for (const L of y.sides || "") { const s = NM[L], ss = segs(boxes[i], s); want.push({ i, s, ss }); for (const q of ss) (req.get(q.k) || req.set(q.k, []).get(q.k)).push({ i, s }); } });
    const offs = [], ons = [], key = (b) => b.r * 16384 + b.c;
    for (const w of want) {
      const b = boxes[w.i];
      if (clear) { offs.push({ r: b.r, c: b.c, s: w.s, on: false }); }
      else {
        // 범위 안 칸 사이(양쪽이 다 건 조각) = 위·왼쪽 칸의 b · r 이 갖는다 - 아래·오른쪽 칸의 t · l 은 지운다
        const shared = (q) => req.get(q.k).some((x) => x.s === OPP[w.s] && x.i !== w.i);
        if ((w.s === "t" || w.s === "l") && w.ss.every(shared)) offs.push({ r: b.r, c: b.c, s: w.s, on: false });
        else ons.push({ r: b.r, c: b.c, s: w.s, on: true });
      }
      // 건너편 이웃(이 조각을 걸지 않은 칸)의 맞닿은 변 - 그 변의 조각이 모두 이번에 걸거나 지우는 줄 안이면 지운다
      const done = new Set();
      for (const q of w.ss) {
        if (q.r < 0 || q.c < 0) continue;
        if (req.get(q.k).some((x) => x.s === OPP[w.s])) continue;
        const nb = box(q.r, q.c), nk = key(nb); if (done.has(nk)) continue; done.add(nk);
        if (segs(nb, OPP[w.s]).every((p) => req.has(p.k))) offs.push({ r: nb.r, c: nb.c, s: OPP[w.s], on: false });
      }
    }
    return offs.concat(ons);
  }
  /** 한 변 자리의 두 값 중 그릴 것 - x = {s: 변, p: 1(그 칸의 아래·오른쪽 변) | 0(아래·오른쪽 칸의 위·왼쪽 변)} · 굵은 쪽 · 같으면 p 큰 쪽 · 또 같으면 p 1 은 뒤의 것, p 0 은 앞의 것 */
  function win(cur, nxt) {
    if (!cur) return nxt; if (!nxt) return cur;
    const a = +cur.s.w || THIN, b = +nxt.s.w || THIN;
    if (b !== a) return b > a ? nxt : cur;
    if (nxt.p !== cur.p) return nxt.p > cur.p ? nxt : cur;
    return nxt.p ? nxt : cur;
  }
  const sideW = (v) => (v && typeof v === "object" ? (+v.w > 0 ? +v.w : THIN) : THIN);
  /** 겹친 변 접기(제자리) - 칸 상자 [{r, c, rs?, cs?, bd}] 에서 위 칸 b 와 아래 칸 t(왼 칸 r 과 오른 칸 l)가 둘 다 있으면 하나만 -
   *  굵은 쪽(win 과 같다) · 같으면 위·왼쪽 칸의 b · r. 지우는 변이 남기는 변의 줄 안에 다 들 때만 지운다. 비면 bd = null.
   *  Excel 의 '모든 테두리'(칸마다 네 변)를 붙여넣기 · 가져오기 때 소유 칸 하나로(sheet_border.py fold 와 같은 규칙 · 공용 사례 tests/sheet_border_fold_cases.json) */
  function fold(boxes) {
    const at = new Map();
    boxes.forEach((b, i) => { b.rs = b.rs || 1; b.cs = b.cs || 1; for (let r = b.r; r < b.r + b.rs; r++) for (let c = b.c; c < b.c + b.cs; c++) at.set(r * 16384 + c, i); });
    const sd = boxes.map((b) => expand(b.bd));
    boxes.forEach((u, i) => {
      for (const [s, o, row] of [["b", "t", true], ["r", "l", false]]) {
        if (!sd[i][s]) continue;
        const line = [], span = row ? [u.c, u.c + u.cs] : [u.r, u.r + u.rs];
        if (row) for (let c = u.c; c < u.c + u.cs; c++) line.push((u.r + u.rs) * 16384 + c); else for (let r = u.r; r < u.r + u.rs; r++) line.push(r * 16384 + u.c + u.cs);
        const seen = new Set();
        for (const p of line) {
          const j = at.get(p); if (j === undefined || j === i || seen.has(j)) continue; seen.add(j);
          if (!sd[j][o] || !sd[i][s]) continue;
          const n = boxes[j], ns = row ? [n.c, n.c + n.cs] : [n.r, n.r + n.rs];
          if (sideW(sd[i][s]) >= sideW(sd[j][o])) { if (span[0] <= ns[0] && ns[1] <= span[1]) delete sd[j][o]; }
          else if (ns[0] <= span[0] && span[1] <= ns[1]) delete sd[i][s];
        }
      }
    });
    boxes.forEach((b, i) => { b.bd = pack(sd[i]); });
    return boxes;
  }
  /** 굵기 pt → 화면 px(1 이상 - 0.75pt = 1px) */
  const px = (w) => Math.max(1, Math.round((+w || THIN) / THIN));
  /** 대시 · 점선 띠(칸 배경 그림 한 겹) - edge top · bottom · left · right · n px · 색 · dash → {img, size, pos} */
  function strip(edge, n, c, dash) {
    const on = dash === "dot" ? n : Math.max(4, 3 * n), off = dash === "dot" ? Math.max(2, n) : Math.max(3, 2 * n), hz = edge === "top" || edge === "bottom";
    return { img: `repeating-linear-gradient(${hz ? 90 : 180}deg,${c} 0 ${on}px,transparent ${on}px ${on + off}px)`, size: hz ? `100% ${n}px` : `${n}px 100%`,
      pos: edge === "bottom" ? "left bottom" : edge === "right" ? "right top" : "left top" };
  }
  /** 변 → 공용 클립 모형의 변(0.75pt 실선 = 색 글 - 전과 같다 · 그 밖 = {c, w(px), dash?} - 0.25 · 0.5 · 1pt 도 그 굵기로) - 껍데기(codec toClip) */
  const clipSide = (x) => (!x.dash && x.w === THIN ? x.c : NB.toClip(x) || { c: x.c, w: r2((x.w * 4) / 3), ...(x.dash ? { dash: x.dash } : {}) });
  /** 변 → CSS 테두리 값(가는 실선 = ".5pt solid 색" - 전과 같다 · 그 밖 = 실제 굵기 pt) */
  const cssSide = (x) => (!x.dash && x.w <= 1 ? `.5pt solid ${x.c}` : `${r2(x.w)}pt ${x.dash === "dot" ? "dotted" : x.dash ? "dashed" : "solid"} ${x.c}`);
  /** CSS 테두리 값 하나 → 저장할 변 값 | null(선 없음 · 값 없음) - 공용 NexaHtmlGrid.bdOfCss({c, w(px), dash}) → enc(pt).
   *  excel = Excel 이 만든 HTML(ProgId) - Excel 은 굵기를 실제보다 얇게 적는다(실측 Excel 16: 가는 .5pt · 중간 1.0pt · 굵은 1.5pt · 두 줄 2.0pt double) → 가는(0.75) · 중간(1.5) · 굵은(2.25)으로 */
  function fromCss(v, excel) {
    const HG = root.NexaHtmlGrid, b = HG && HG.bdOfCss ? HG.bdOfCss(v) : null;
    if (!b || !(+b.w > 0) || !b.c) return null;
    const pt = r2(b.w * 0.75), w = excel ? (pt <= 0.55 ? THIN : pt <= 1.05 ? 1.5 : 2.25) : !b.dash && pt <= 1 ? THIN : pt;  // HTML 의 1pt 이하 실선 = 가는 선(전과 같다 - Excel · 이 시트의 복사가 가는 선을 .5pt 로 적어 굵기를 가를 수 없다)
    return enc({ c: String(b.c).toUpperCase(), w, dash: b.dash });
  }
  root.NexaSheetBd = { SIDES, OPP, THIN, side, sides, enc, pack, norm, setSide, plan, win, fold, px, strip, clipSide, cssSide, fromCss };
})(typeof window !== "undefined" ? window : globalThis);
