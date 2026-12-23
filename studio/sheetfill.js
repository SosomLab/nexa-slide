/* nexa-slide 시트 자동 채우기 옵션(엑셀의 채우기 핸들 뒤 '자동 채우기 옵션' 단추) - 화면 없는 순수 계산. sheet.js 가 화면(단추 · 메뉴 · 다시 채우기)을 맡는다.
     NexaFill.plan(src, ks, mode, o)   → 한 줄(원본 src[0..n-1])을 위치 ks 로 늘린 셀 객체들 - 방식(mode)별
        mode: auto(끌어 놓은 그대로 - sheet.js fillSeries) · copy(셀 복사) · series(연속 데이터) · fmt(서식만) · nofmt(서식 없이) · day · weekday · month · year(날짜 단위)
        o: { series(src, ks, ctrl) = sheet.js fillSeries(방향 묶음) · shift(f, k, j) = 수식 상대 이동 · kind(o) = sheet.js fillKind · ctrl · before = 채우기 전 대상 칸들(ks 차례) }
     NexaFill.autoMode(K, ctrl) · canSeries(K) · allDate(K) - 메뉴 표시(지금 적용된 것) · 항목이 뜨는 조건
     NexaFill.flashFill(rows) → { ok, outs, prog } - 빠른 채우기(Flash Fill): rows = [{ ins: [이웃 칸 글…], out: 예시 글 | null }] - 예시 전부를 설명하는 가장 단순한 규칙으로 나머지를 채운다
   node 에서도 쓴다(module.exports) - tests/sheet_fill_opts_check.js */
(function (root) {
  "use strict";
  const DAY0 = Date.UTC(1899, 11, 30), DAY = 864e5;
  const mod = (a, n) => ((a % n) + n) % n;
  const CONTENT = ["v", "f", "sp", "da", "farRef", "note", "cm"];  // 서식이 아닌 것(값 · 수식 · 넘침 · 메모 · 댓글) - sheetx.js 서식 복사와 같은 목록
  /** 셀 객체를 내용 · 서식으로 나눈다 */
  function split(o) {
    const c = {}, f = {};
    for (const [k, v] of Object.entries(o || {})) (CONTENT.includes(k) ? c : f)[k] = v;
    return { c, f };
  }
  const isNumK = (x) => x.k === "n", isSerK = (x) => x.k === "n" || x.k === "l" || x.k === "t";
  /** 연속 데이터가 될 수 있는 원본(숫자 · 날짜 · 목록 · 숫자가 붙은 글) - 글만 · 수식만이면 메뉴에 '연속 데이터 채우기'를 두지 않는다(엑셀과 같다) */
  const canSeries = (K) => K.some(isSerK);
  /** 원본이 모두 날짜(날짜 표시 형식의 숫자) - 일 · 평일 · 월 · 연 단위 채우기를 보인다 */
  const allDate = (K) => K.length > 0 && K.every((x) => x.k === "n" && x.date);
  /** 끌어 놓은 그대로(sheet.js fillSeries)가 셀 복사인지 연속 데이터인지 - 메뉴의 표시. fillSeries 의 규칙을 그대로 따른다:
   *  숫자 한 칸 = 복사(Ctrl = 연속) · 날짜 한 칸 = 연속(Ctrl = 복사) · 숫자 둘 이상 · 목록 · 숫자가 붙은 글 = 연속(Ctrl = 복사) · 글 · 수식 = 복사 */
  function autoMode(K, ctrl) {
    if (!canSeries(K)) return "copy";
    if (K.every(isNumK)) return K.length === 1 ? (K[0].date !== !!ctrl ? "series" : "copy") : ctrl ? "copy" : "series";
    if (ctrl) return "copy";
    return "series";  // 목록 · 숫자가 붙은 글 · 섞인 것(돌아가며 복사하되 숫자가 붙은 글은 한 바퀴마다 +1)
  }
  /** 연속 데이터 채우기 = fillSeries 가 연속으로 채우는 쪽의 Ctrl - 숫자 한 칸(날짜 아님)만 Ctrl 을 눌러야 연속이다 */
  const seriesCtrl = (K) => K.length === 1 && K[0].k === "n" && !K[0].date;

  // ---- 날짜 단위
  const toD = (s) => new Date(DAY0 + Math.floor(s) * DAY), frac = (s) => s - Math.floor(s);
  const toS = (d, fr) => Math.round((d.getTime() - DAY0) / DAY) + fr;
  const wk = (s) => { const w = toD(s).getUTCDay(); return w !== 0 && w !== 6; };
  /** 평일 n 개 앞(뒤) - 엑셀 WORKDAY 와 같다(시작이 주말이어도 n = 1 이면 다음 평일) */
  function workday(s, n) {
    let d = Math.floor(s); const st = n < 0 ? -1 : 1;
    for (let i = Math.abs(n); i > 0;) { d += st; if (wk(d)) i--; }
    return d + frac(s);
  }
  /** 두 날짜 사이 평일 수(부호 있음 · 끝 포함 · 시작 뺌) */
  function wdiff(a, b) {
    const st = b < a ? -1 : 1; let n = 0;
    for (let d = Math.floor(a); d !== Math.floor(b);) { d += st; if (wk(d)) n += st; }
    return n;
  }
  /** 달 m 개 앞(뒤) - 그 달에 없는 날은 말일(1/31 → 2/28 → 3/31, 엑셀과 같다) */
  function addMonths(s, m) {
    const d = toD(s), y = d.getUTCFullYear(), mo = d.getUTCMonth() + m, day = d.getUTCDate();
    const ty = y + Math.floor(mo / 12), tm = mod(mo, 12), last = new Date(Date.UTC(ty, tm + 1, 0)).getUTCDate();
    return toS(new Date(Date.UTC(ty, tm, Math.min(day, last))), frac(s));
  }
  const monthsBetween = (a, b) => { const x = toD(a), y = toD(b); return (y.getUTCFullYear() - x.getUTCFullYear()) * 12 + y.getUTCMonth() - x.getUTCMonth(); };
  /** 날짜(일련번호) 원본 vals 를 위치 ks 로 - 단위 day · weekday · month · year. 간격은 첫 두 칸(한 칸이면 1) */
  function dateSeries(vals, ks, unit) {
    const s0 = vals[0], s1 = vals.length > 1 ? vals[1] : null;
    if (unit === "weekday") { const st = s1 == null ? 1 : wdiff(s0, s1) || 1; return ks.map((k) => workday(s0, st * k)); }
    if (unit === "month" || unit === "year") {
      const per = unit === "year" ? 12 : 1, st = s1 == null ? 1 : Math.round(monthsBetween(s0, s1) / per) || 1;
      return ks.map((k) => addMonths(s0, st * k * per));
    }
    const st = s1 == null ? 1 : s1 - s0 || 1;
    return ks.map((k) => s0 + st * k);
  }

  /** 한 줄 채우기 - 방식별. before[i] = 채우기 전 ks[i] 칸(서식만 · 서식 없이가 남길 것) */
  function plan(src, ks, mode, o) {
    const n = src.length, K = src.map(o.kind), before = o.before || [];
    const copy = () => ks.map((k) => {  // 셀 복사 - 원본을 돌아가며(값 · 수식 · 서식) · 수식은 상대 이동 · 숫자가 붙은 글도 그대로
      const j = mod(k, n), x = { ...src[j] };
      if (x.f) { x.f = o.shift(src[j].f, k, j); delete x.v; }
      return x;
    });
    if (mode === "copy") return copy();
    if (mode === "series") return canSeries(K) ? o.series(src, ks, seriesCtrl(K)) : copy();
    if (mode === "fmt") return copy().map((x, i) => ({ ...split(x).f, ...split(before[i]).c }));  // 서식만 - 값은 채우기 전 그대로
    if (mode === "nofmt") return o.series(src, ks, !!o.ctrl).map((x, i) => ({ ...split(before[i]).f, ...split(x).c }));  // 서식 없이 - 끌어 놓은 그대로의 값(연속 · 복사 · 수식) + 대상 칸의 원래 서식
    if (/^(day|weekday|month|year)$/.test(mode) && allDate(K)) {
      const vs = dateSeries(K.map((x) => x.v), ks, mode);
      return ks.map((k, i) => ({ ...src[mod(k, n)], v: vs[i] }));
    }
    return o.series(src, ks, !!o.ctrl);  // auto - 끌어 놓은 그대로
  }

  // ---------------------------------------------------------------- 빠른 채우기(Flash Fill)
  // 규칙 = 조각을 이어 붙인 것. 조각 = 고정 글 또는 이웃 칸 j 의 ① 통째 ② 구분자로 나눈 i번째(뒤에서 -1…) ③ 앞/뒤 n글자 - 각각 대/소문자 바꾸기(대 U · 소 L · 첫 글자만 대 P) 가능
  const SEPS = [" ", ",", "-", "@", ".", "/"], ANY = /[\s,\-@./]+/;
  const CASES = ["", "U", "L", "P"];
  const caseOf = (s, c) => (c === "U" ? s.toUpperCase() : c === "L" ? s.toLowerCase() : c === "P" ? s.charAt(0).toUpperCase() + s.slice(1).toLowerCase() : s);
  const parts = (s, sep) => (sep === "*" ? s.split(ANY) : s.split(sep)).map((x) => x.trim()).filter((x) => x !== "");
  /** 조각 d 를 이웃 칸 글들 ins 에 - 없으면 null */
  function evalAtom(d, ins) {
    const s = ins[d.j]; if (s == null || s === "") return null;
    let t = null;
    if (d.op === "w") t = s;
    else if (d.op === "tok") { const p = parts(s, d.sep); if (d.sep !== "*" && !s.includes(d.sep)) return null; const i = d.i < 0 ? p.length + d.i : d.i; t = i >= 0 && i < p.length ? p[i] : null; }
    else if (d.op === "pre") t = s.length >= d.n ? s.slice(0, d.n) : null;
    else if (d.op === "suf") t = s.length >= d.n ? s.slice(s.length - d.n) : null;
    return t == null || t === "" ? null : caseOf(t, d.c);
  }
  /** 이웃 칸 글들에서 나올 수 있는 조각들 - [{ d, t, cost }] (첫 예시에 맞춰 본다) */
  function atomsOf(ins) {
    const out = [], add = (d, base) => { for (const c of CASES) { const x = { ...d, c }, t = evalAtom(x, ins); if (t != null) out.push({ d: x, t, cost: base + (c ? 0.3 : 0) }); } };
    ins.forEach((s, j) => {
      if (s == null || s === "") return;
      add({ op: "w", j }, 1);
      for (const sep of [...SEPS, "*"]) {
        if (sep !== "*" && !s.includes(sep)) continue;
        const p = parts(s, sep); if (p.length < 2) continue;
        const any = sep === "*" ? 0.05 : 0;  // 첫 조각 < 마지막 조각 < 가운데(앞에서) < 가운데(뒤에서) - "성 · 이름"은 첫 · 마지막이 흔하다
        for (let i = 0; i < p.length; i++) { add({ op: "tok", j, sep, i }, (i === 0 ? 1.2 : 1.3) + any); add({ op: "tok", j, sep, i: i - p.length }, (i === p.length - 1 ? 1.25 : 1.35) + any); }
      }
      for (let n = 1; n < Math.min(s.length, 24); n++) { add({ op: "pre", j, n }, 1.6); add({ op: "suf", j, n }, 1.6); }
    });
    return out;
  }
  const runProg = (prog, ins) => { let s = ""; for (const p of prog) { if (p.k != null) { s += p.k; continue; } const t = evalAtom(p, ins); if (t == null) return null; s += t; } return s; };
  /** 예시 전부를 설명하는 가장 단순한(조각 비용 합이 가장 작은) 규칙 - 없으면 null */
  function flashInfer(ex) {
    if (!ex.length) return null;
    const out0 = ex[0].out, A = atomsOf(ex[0].ins), L = out0.length;
    let best = null, bestCost = Infinity, nodes = 0;
    const ok = (prog) => ex.every((e) => runProg(prog, e.ins) === e.out);
    const at = (pos) => A.filter((a) => out0.startsWith(a.t, pos)).sort((a, b) => b.t.length - a.t.length || a.cost - b.cost);
    const memo = new Map(), atomsAt = (pos) => { if (!memo.has(pos)) memo.set(pos, at(pos)); return memo.get(pos); };
    const longs = A.filter((a) => a.t.length >= 2 && a.d.op !== "pre" && a.d.op !== "suf").map((a) => a.t), longIn = (s) => longs.some((t) => s.includes(t));
    (function dfs(pos, prog, cost, lastConst, atoms) {
      if (++nodes > 200000 || cost >= bestCost) return;
      if (pos === L) { if (atoms && ok(prog)) { best = prog.slice(); bestCost = cost; } return; }
      for (const a of atomsAt(pos)) { prog.push(a.d); dfs(pos + a.t.length, prog, cost + a.cost, false, atoms + 1); prog.pop(); }
      if (lastConst) return;  // 고정 글 둘을 잇지 않는다(한 덩어리로)
      for (let q = pos + 1; q <= L; q++) {
        if (q < L && !atomsAt(q).length) continue;
        if (q - pos >= 2 && longIn(out0.slice(pos, q))) break;  // 이웃 칸에서 나오는 글(2글자 이상)을 고정 글로 삼키지 않는다 - 예시 하나로도 "홍길동 (영업)"의 영업은 이웃 칸
        prog.push({ k: out0.slice(pos, q) }); dfs(q, prog, cost + 2 + (q - pos) * 0.01, true, atoms); prog.pop();
      }
    })(0, [], 0, false, 0);
    return best;
  }
  /** rows = [{ ins, out }] - out 이 있는(빈 글 아님) 줄이 예시, 없는 줄을 채운다. 규칙을 못 찾으면 { ok: false }.
   *  o.head = 첫 줄이 머리글일 수 있다(Ctrl+E - 이어진 데이터의 첫 행) - 예시 전부로 못 찾고 예시가 둘 이상이면 첫 줄을 빼고 다시(첫 줄은 그대로) */
  function flashFill(rows, o) {
    const S = (v) => (v == null ? "" : String(v));
    const R = rows.map((r) => ({ ins: (r.ins || []).map(S), out: r.out == null || r.out === "" ? null : S(r.out) }));
    const ex = R.filter((r) => r.out != null && r.ins.some((s) => s !== ""));
    let prog = flashInfer(ex);
    if (!prog && o && o.head && ex.length >= 2 && ex[0] === R[0]) prog = flashInfer(ex.slice(1));
    if (!prog) return { ok: false };
    return { ok: true, prog, outs: R.map((r) => (r.out != null ? r.out : r.ins.some((s) => s !== "") ? runProg(prog, r.ins) : null)) };
  }

  const API = { CONTENT, split, canSeries, allDate, autoMode, seriesCtrl, dateSeries, workday, addMonths, plan, flashInfer, flashFill, evalAtom };
  root.NexaFill = API;
  if (typeof module === "object" && module.exports) module.exports = API;
})(typeof window !== "undefined" ? window : globalThis);
