/* nexa-slide 표시 형식(엑셀 숫자 서식 코드) 엔진 - 시트 화면 · TEXT 함수 공용. 파이썬 짝 numfmt.py 와 같은 규칙 · 같은 결과
   (같은 사례 파일 tests/numfmt_cases.json - tests/numfmt_check.js · numfmt_test.py). DOM 없음 · 브라우저(전역 NexaNumFmt)와 node(module.exports) 양쪽.
     NexaNumFmt.format(v, code)  → { text, color }   color = "#rrggbb" | null(형식 색 [Red] · [Color5] · [빨강] - 칸 글자색보다 앞선다) · 날짜 범위 밖이면 bad: true("####")
     NexaNumFmt.text(v, code)    → 글만(TEXT 함수)
     NexaNumFmt.general(v)       → 일반(General) 숫자 글
     NexaNumFmt.isDate(code)     → 숫자 구역에 날짜·시간 코드가 있는가
     NexaNumFmt.builtin(id)      → 내장 형식 번호(0~49) → 코드 | null(가져오기 쪽이 쓴다)
     NexaNumFmt.compile(code)    → 해석 결과(형식 코드마다 캐시)
   v = 숫자 · 글 · 논리값 · null(빈 칸) · 오류({code: "#N/A"} - FErr 꼴).
   규칙 - 구역 1~4개(양수;음수;0;글 · 2개면 첫째가 양수와 0 · 조건 [>=100] · 둘째 구역과 조건 있는 첫 구역은 부호를 뗀다) · 숫자 자리 0 # ? · 천 단위 , · 끝의 , = 1000 으로 나눔 ·
   % · 지수 E+00 · 분수 # ?/? · ?/8 · 글 "…" \x · _x = 빈칸 한 칸 · *x = 채움(생략) · @ · 날짜·시간(m 은 h 뒤 · s 앞이면 분) · [h] [m] [s] 경과 · [$₩-412] = 기호만. */
(function (root) {
  "use strict";
  const COLORS = { black: "#000000", blue: "#0000ff", cyan: "#00ffff", green: "#00ff00", magenta: "#ff00ff", red: "#ff0000", white: "#ffffff", yellow: "#ffff00",
    "검정": "#000000", "파랑": "#0000ff", "녹청": "#00ffff", "녹색": "#00ff00", "자홍": "#ff00ff", "빨강": "#ff0000", "흰색": "#ffffff", "노랑": "#ffff00" };
  const PALETTE = ["000000", "ffffff", "ff0000", "00ff00", "0000ff", "ffff00", "ff00ff", "00ffff", "800000", "008000", "000080", "808000", "800080", "008080", "c0c0c0", "808080",
    "9999ff", "993366", "ffffcc", "ccffff", "660066", "ff8080", "0066cc", "ccccff", "000080", "ff00ff", "ffff00", "00ffff", "800080", "800000", "008080", "0000ff",
    "00ccff", "ccffff", "ccffcc", "ffff99", "99ccff", "ff99cc", "cc99ff", "ffcc99", "3366ff", "33cccc", "99cc00", "ffcc00", "ff9900", "ff6600", "666699", "969696",
    "003366", "339966", "003300", "333300", "993300", "993366", "333399", "333333"];  // [Color1]~[Color56] - 엑셀 기본 56색
  const MON = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];
  const WDAY = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"], KDAY = ["일", "월", "화", "수", "목", "금", "토"];
  const BUILTIN = { 0: "General", 1: "0", 2: "0.00", 3: "#,##0", 4: "#,##0.00", 5: '"$"#,##0_);("$"#,##0)', 6: '"$"#,##0_);[Red]("$"#,##0)', 7: '"$"#,##0.00_);("$"#,##0.00)',
    8: '"$"#,##0.00_);[Red]("$"#,##0.00)', 9: "0%", 10: "0.00%", 11: "0.00E+00", 12: "# ?/?", 13: "# ??/??", 14: "mm-dd-yy", 15: "d-mmm-yy", 16: "d-mmm", 17: "mmm-yy",
    18: "h:mm AM/PM", 19: "h:mm:ss AM/PM", 20: "h:mm", 21: "h:mm:ss", 22: "m/d/yy h:mm", 37: "#,##0 ;(#,##0)", 38: "#,##0 ;[Red](#,##0)", 39: "#,##0.00;(#,##0.00)",
    40: "#,##0.00;[Red](#,##0.00)", 41: '_(* #,##0_);_(* (#,##0);_(* "-"_);_(@_)', 42: '_("$"* #,##0_);_("$"* (#,##0);_("$"* "-"_);_(@_)',
    43: '_(* #,##0.00_);_(* (#,##0.00);_(* "-"??_);_(@_)', 44: '_("$"* #,##0.00_);_("$"* (#,##0.00);_("$"* "-"??_);_(@_)', 45: "mm:ss", 46: "[h]:mm:ss", 47: "mmss.0",
    48: "##0.0E+0", 49: "@" };  // ECMA-376 18.8.30 표준 표(5~8 · 41~44 는 로캘마다 다르다 - 여기는 en-US)
  const DATE_T = new Set(["y", "m", "d", "h", "s", "ap", "wk", "eh", "em", "es"]);
  const MAXDAY = 2958466;  // 10000-01-01 - 이 이상 · 음수는 날짜로 보일 수 없다(####)

  // ---------------------------------------------------------------- 십진 글 산수(부동소수 오차 없이 - 파이썬 짝과 같은 결과)
  /** x > 0 → [유효 숫자 15자리 글, 10 의 지수] (x ≈ d0.d1d2… × 10^e · 반올림은 절댓값 반 올림) */
  function sci(x, p) {
    const s = x.toExponential(p - 1), i = s.indexOf("e");
    return [s.slice(0, i).replace(".", ""), +s.slice(i + 1)];
  }
  /** 숫자 글 d(d0.d1… × 10^e) → [정수 글, 소수 글] - 정수는 앞 0 없이("0" 가능) · 소수는 끝 0 없이 */
  function plain(d, e) {
    let ip, fp;
    if (e >= 0) { ip = d.length > e + 1 ? d.slice(0, e + 1) : d + "0".repeat(e + 1 - d.length); fp = d.slice(e + 1); }
    else { ip = "0"; fp = "0".repeat(-e - 1) + d; }
    ip = ip.replace(/^0+(?=\d)/, ""); fp = fp.replace(/0+$/, "");
    return [ip, fp];
  }
  const dec = (x) => (x === 0 ? ["0", ""] : plain(...sci(x, 15)));
  /** 정수 글 + 1 */
  function inc(s) {
    const a = s.split(""); let i = a.length - 1;
    while (i >= 0 && a[i] === "9") a[i--] = "0";
    if (i < 0) a.unshift("1"); else a[i] = String(+a[i] + 1);
    return a.join("");
  }
  /** [정수, 소수] 를 소수 nd 자리로 반올림(절댓값 반 올림) → [정수, 소수(nd 자리)] */
  function roundDec(ip, fp, nd) {
    if (fp.length <= nd) return [ip, fp + "0".repeat(nd - fp.length)];
    const up = fp.charCodeAt(nd) >= 53; let s = ip + fp.slice(0, nd);
    if (up) s = inc(s);
    const k = s.length - nd; let a = s.slice(0, k).replace(/^0+(?=\d)/, "");
    if (a === "") a = "0";
    return [a, s.slice(k)];
  }

  // ---------------------------------------------------------------- 일반(General)
  function general(v) {
    if (typeof v !== "number") return String(v);
    if (!isFinite(v)) return "#NUM!";
    if (v === 0) return "0";
    const a = Math.abs(v), sg = v < 0 ? "-" : "";
    if (Number.isInteger(v) && a < 1e15) return sg + dec(a)[0];
    if (a < 1e-9 || a >= 1e15) {
      const [d, e] = sci(a, 6), m = (d[0] + "." + d.slice(1)).replace(/\.?0+$/, ""), ea = Math.abs(e);
      return sg + m + "E" + (e < 0 ? "-" : "+") + (ea < 10 ? "0" : "") + ea;
    }
    const [ip, fp] = plain(...sci(a, 10));  // 유효 10자리(Excel 실측)
    return sg + ip + (fp ? "." + fp : "");
  }

  // ---------------------------------------------------------------- 해석(형식 코드 → 구역 → 토큰)
  function splitSections(code) {
    const out = []; let cur = "", q = false;
    for (let i = 0; i < code.length; i++) {
      const ch = code[i];
      if (q) { cur += ch; if (ch === '"') q = false; continue; }
      if (ch === '"') { q = true; cur += ch; continue; }
      if (ch === "\\" || ch === "_" || ch === "*") { cur += ch + (code[i + 1] || ""); i++; continue; }
      if (ch === "[") { const j = code.indexOf("]", i); if (j > 0) { cur += code.slice(i, j + 1); i = j; continue; } }
      if (ch === ";") { out.push(cur); cur = ""; continue; }
      cur += ch;
    }
    out.push(cur);
    return out;
  }
  const COND_RX = /^(<=|>=|<>|<|>|=)\s*([-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?)$/;
  const SYS_FMT = { F800: '[$-412]yyyy"년" m"월" d"일" dddd', F400: "[$-412]AM/PM h:mm:ss" };  // 시스템 긴 날짜 · 시간(numfmt.py SYS_FMT 와 같다)
  function parseSection(src) {
    { const m = /\[\$-(F800|F400)\]/i.exec(src); if (m) src = SYS_FMT[m[1].toUpperCase()]; }
    const T = [], sec = { T, color: null, cond: null, date: false, at: false, gen: false, empty: src === "" };
    const lit = (s, r) => T.push({ t: "lit", v: s, r: r == null ? s : r });
    let i = 0; const n = src.length;
    while (i < n) {
      const ch = src[i], lo = ch.toLowerCase();
      if (ch === '"') { let j = src.indexOf('"', i + 1); if (j < 0) j = n; lit(src.slice(i + 1, j)); i = j + 1; continue; }
      if (ch === "\\") { lit(src[i + 1] || ""); i += 2; continue; }
      if (ch === "_") { lit(" "); i += 2; continue; }
      if (ch === "*") { lit(src.slice(i + 1, i + 2)); i += 2; continue; }  // 채움 - 되풀이 글자를 한 번만(Excel 은 적어도 한 번 · 화면 · TEXT 는 칸 너비를 모른다)
      if (ch === "[") {
        const j = src.indexOf("]", i);
        if (j < 0) { lit(src.slice(i)); break; }
        const b = src.slice(i + 1, j), bl = b.toLowerCase(); let m;
        i = j + 1;
        if ((m = COND_RX.exec(b.trim()))) { sec.cond = [m[1], +m[2]]; continue; }
        if (b[0] === "$") { const sym = b.slice(1).split("-")[0]; if (sym) lit(sym); if (b.includes("-") && /^(?:[0-9a-f]*412|ko(?:-kr)?)$/i.test(b.slice(b.indexOf("-") + 1).trim())) sec.ko = true; continue; }  // 로캘 표지 412(한국어) - AM/PM = 오전/오후 · ddd/dddd = 요일(numfmt.py 와 같다)
        if (/^(h+|m+|s+)$/i.test(b)) { T.push({ t: "e" + bl[0], n: b.length, r: "[" + b + "]" }); sec.date = true; continue; }
        if (COLORS[bl]) { sec.color = COLORS[bl]; continue; }
        if ((m = /^(?:color|색)\s*(\d+)$/i.exec(b.trim()))) { const k = +m[1]; if (k >= 1 && k <= 56) sec.color = "#" + PALETTE[k - 1]; continue; }
        continue;  // [DBNum1] 등 - 무시
      }
      if (ch === "0" || ch === "#" || ch === "?") { T.push({ t: "dig", v: ch, r: ch }); i++; continue; }
      if (ch === ".") { T.push({ t: "dot", r: "." }); i++; continue; }
      if (ch === ",") { T.push({ t: "comma", r: "," }); i++; continue; }
      if (ch === "%") { T.push({ t: "pct", r: "%" }); i++; continue; }
      if (ch === "/") { T.push({ t: "slash", r: "/" }); i++; continue; }
      if (ch === "@") { T.push({ t: "at", r: "@" }); sec.at = true; i++; continue; }
      if ((ch === "E" || ch === "e") && (src[i + 1] === "+" || src[i + 1] === "-")) { T.push({ t: "exp", r: src.slice(i, i + 2) }); i += 2; continue; }
      if (lo === "g" && src.slice(i, i + 7).toLowerCase() === "general") { T.push({ t: "gen", r: src.slice(i, i + 7) }); sec.gen = true; i += 7; continue; }
      if (lo === "a" && src.slice(i, i + 5).toUpperCase() === "AM/PM") { T.push({ t: "ap", k: 5, r: src.slice(i, i + 5) }); sec.date = true; i += 5; continue; }
      if (lo === "a" && src.slice(i, i + 3).toUpperCase() === "A/P") { T.push({ t: "ap", k: 3, r: src.slice(i, i + 3) }); sec.date = true; i += 3; continue; }
      if (src.startsWith("오전/오후", i)) { T.push({ t: "ap", k: 0, r: "오전/오후" }); sec.date = true; i += 5; continue; }
      if (lo === "y" || lo === "m" || lo === "d" || lo === "h" || lo === "s" || lo === "a") {
        let j = i; while (j < n && src[j].toLowerCase() === lo) j++;
        const k = j - i;
        if (lo === "a") { if (k >= 3) { T.push({ t: "wk", n: k, r: src.slice(i, j) }); sec.date = true; } else lit(src.slice(i, j)); i = j; continue; }
        T.push({ t: lo, n: k, r: src.slice(i, j) }); sec.date = true; i = j; continue;
      }
      lit(ch); i++;
    }
    if (sec.date) prepDate(sec); else if (!sec.at && !sec.gen) prepNum(sec);
    return sec;
  }
  /** 날짜 구역 - m · mm 이 분인지(h 뒤 · s 앞), 초 뒤 .0 = 소수 초 */
  function prepDate(sec) {
    const T = sec.T, isD = (t) => DATE_T.has(t.t);
    for (let i = 0; i < T.length; i++) {
      const t = T[i];
      if (t.t === "m" && t.n <= 2) {
        let p = i - 1; while (p >= 0 && !isD(T[p])) p--;
        let q = i + 1; while (q < T.length && !isD(T[q])) q++;
        if ((p >= 0 && (T[p].t === "h" || T[p].t === "eh")) || (q < T.length && (T[q].t === "s" || T[q].t === "es"))) t.t = "mi";
      }
      if (t.t === "dot" && i > 0 && (T[i - 1].t === "s" || T[i - 1].t === "es") && T[i + 1] && T[i + 1].t === "dig" && T[i + 1].v === "0") {
        let j = i + 1; while (j < T.length && T[j].t === "dig" && T[j].v === "0") j++;
        T.splice(i, j - i, { t: "sub", n: Math.min(3, j - i - 1), r: "." + "0".repeat(j - i - 1) });
      }
    }
    sec.ap = T.some((t) => t.t === "ap");
    sec.sub = T.reduce((m, t) => (t.t === "sub" ? Math.max(m, t.n) : m), 0);
  }
  /** 숫자 구역 - 정수 · 소수 · 지수 · 분수 자리, 천 단위 쉼표와 1000 나눔 쉼표, % */
  function prepNum(sec) {
    const T = sec.T;
    sec.pct = T.filter((t) => t.t === "pct").length;
    const si = T.findIndex((t, i) => t.t === "slash" && i > 0 && T[i - 1].t === "dig");
    if (si > 0) {  // 분수
      let a = si - 1; while (a > 0 && T[a - 1].t === "dig") a--;
      let b = si + 1, den = ""; const dph = [];
      while (b < T.length && (T[b].t === "dig" || (T[b].t === "lit" && /^\d+$/.test(T[b].v)))) { den += T[b].t === "dig" ? T[b].v : T[b].v; dph.push(b); b++; }
      if (dph.length) {
        const fixed = /^[1-9]\d*$/.test(den) && T[si + 1].t === "lit";
        sec.frac = { num: Array.from({ length: si - a }, (_, k) => a + k), slash: si, den: dph, fixed: fixed ? +den : 0, w: dph.length,
          ip: T.map((t, k) => (t.t === "dig" && k < a ? k : -1)).filter((k) => k >= 0) };
        sec.scale = 0;
        return;
      }
    }
    const ei = T.findIndex((t) => t.t === "exp"), end = ei < 0 ? T.length : ei;
    let di = -1; for (let i = 0; i < end; i++) if (T[i].t === "dot") { if (di < 0) di = i; else T[i] = { t: "lit", v: ".", r: "." }; }
    const intEnd = di < 0 ? end : di, ip = [], fp = [], ep = [];
    for (let i = 0; i < T.length; i++) if (T[i].t === "dig") (i < intEnd ? ip : i < end ? fp : ep).push(i);
    const lastDig = Math.max(ip.length ? ip[ip.length - 1] : -1, fp.length ? fp[fp.length - 1] : -1);
    let group = false, scale = 0;
    for (let i = 0; i < end; i++) {
      if (T[i].t !== "comma") continue;
      if (i < intEnd && ip.length && ip[0] < i && ip[ip.length - 1] > i) { T[i] = { t: "grp", r: "," }; group = true; }
      else if (lastDig >= 0 && i > lastDig && T.slice(lastDig + 1, i).every((t) => t.t === "scl" || t.t === "dot")) { T[i] = { t: "scl", r: "," }; scale++; }
      else T[i] = { t: "lit", v: ",", r: "," };
    }
    Object.assign(sec, { ip, fp, ep, di, ei, group, scale });
  }
  const cache = new Map();
  /** 그리기 전 정규화(numfmt.py excel_code 와 같다) - Excel 이 받지 않아 General 로 내보내는 코드(%% 잇달음)는 General · 지수의 소문자 e 는 E */
  function excelCode(code) {
    if (!code || /^general$/i.test(code)) return code;
    let out = "", q = false, b = false, bare = "";
    for (let i = 0; i < code.length; i++) {
      let ch = code[i];
      if (q) q = ch !== '"';
      else if (b) b = ch !== "]";
      else if (ch === '"') q = true;
      else if (ch === "[") b = true;
      else { if (ch === "e" && "+-".includes(code[i + 1] || "x") && i && "0#?.".includes(code[i - 1]) && (i < 2 || !"\\_*".includes(code[i - 2]))) ch = "E"; bare += ch; }
      out += ch;
    }
    return /%%/.test(bare) ? "General" : out;
  }
  function compile(code) {
    code = code == null ? "" : String(code);
    let c = cache.get(code); if (c) return c;
    const key = code; code = excelCode(code);  // Excel 이 보일 꼴로 그린다(캐시는 원래 코드로)
    let secs = splitSections(code).slice(0, 4).map(parseSection);
    if (code === "" || /^general$/i.test(code)) secs = [];
    let text = null, nums = secs;
    if (secs.length === 4) { text = secs[3]; nums = secs.slice(0, 3); }
    else if (secs.length && secs[secs.length - 1].at) { text = secs[secs.length - 1]; nums = secs.slice(0, -1); }
    c = { nums, text, date: nums.some((s) => s.date) };
    if (cache.size > 2000) cache.clear();
    cache.set(key, c);
    return c;
  }

  // ---------------------------------------------------------------- 그리기
  const test = (cond, v) => { const [op, x] = cond; return op === "<" ? v < x : op === "<=" ? v <= x : op === ">" ? v > x : op === ">=" ? v >= x : op === "=" ? v === x : v !== x; };
  /** 숫자 구역 고르기 - [구역 번호, 구역] | null(맞는 구역이 없음 → 일반) */
  function pick(nums, v) {
    const L = nums.length; if (!L) return null;
    const s0 = nums[0];
    if (s0.cond) { if (test(s0.cond, v)) return 0; }
    else if (L === 1 || (L === 2 && v >= 0) || v > 0) return 0;
    if (L < 2) return null;
    const s1 = nums[1];
    if (s1.cond) { if (test(s1.cond, v)) return 1; }
    else if (v < 0 || (L === 2 && s0.cond)) return 1;
    return L < 3 ? null : 2;
  }
  /** 정수 자리에 숫자 글을 오른쪽부터 - 남는 숫자는 맨 왼쪽 자리로. 빈 자리 0 → "0" · ? → " " · # → "" */
  function fillInt(T, ph, ds, out) {
    let j = ds.length;
    for (let k = ph.length - 1; k >= 0; k--) {
      let s;
      if (k === 0) { s = ds.slice(0, j); j = 0; } else { s = j > 0 ? ds[j - 1] : ""; if (j > 0) j--; }
      if (s === "") { const p = T[ph[k]].v; s = p === "0" ? "0" : p === "?" ? " " : ""; }
      out[ph[k]] = s;
    }
  }
  function groupInt(ph, out) {
    let D = 0; for (const k of ph) for (const ch of out[k]) if (ch >= "0" && ch <= "9") D++;
    let e = 0;
    for (const k of ph) {
      let s = "";
      for (const ch of out[k]) { s += ch; if (ch >= "0" && ch <= "9") { e++; const r = D - e; if (r > 0 && r % 3 === 0) s += ","; } }
      out[k] = s;
    }
  }
  function fillDec(T, ph, ds, out) {
    let trim = true;
    for (let k = ph.length - 1; k >= 0; k--) {
      const p = T[ph[k]].v, c = ds[k];
      if (trim && c === "0" && p !== "0") { out[ph[k]] = p === "?" ? " " : ""; continue; }
      trim = false; out[ph[k]] = c;
    }
  }
  function renderNum(sec, x) {
    const T = sec.T, out = new Array(T.length);
    if (sec.pct) x *= Math.pow(100, sec.pct);
    if (sec.scale) x /= Math.pow(1000, sec.scale);
    if (sec.frac) return renderFrac(sec, x, out);
    const ip = sec.ip, fp = sec.fp, nd = fp.length;
    let I, F, E = null;
    if (sec.ei >= 0) {
      const ni = ip.length, eng = ni > 1 && ip.some((k) => T[k].v === "#");
      if (x === 0) { I = "0"; F = "0".repeat(nd); E = 0; }
      else {
        const [d, e] = sci(x, 15);
        const expOf = (ee) => (eng ? Math.floor(ee / ni) * ni : ee + (ni === 0 ? 1 : 0));  // 정수부가 0 만이면 정수 한 자리 + 앞 0 채움(Excel 실측)
        E = expOf(e); [I, F] = roundDec(...plain(d, e - E), nd);
        const lim = eng ? ni : 1 - (ni === 0 ? 1 : 0);
        if ((I === "0" ? 0 : I.length) > lim) { E = expOf(e + 1); [I, F] = roundDec(...plain(d, e - E), nd); }
      }
    } else [I, F] = roundDec(...dec(x), nd);
    const ids = I === "0" ? "" : I;
    if (ip.length) { fillInt(T, ip, ids, out); if (sec.group) groupInt(ip, out); }
    if (nd) fillDec(T, fp, F, out);
    if (E != null) {
      const ep = sec.ep, ea = String(Math.abs(E)), w = ep.filter((k) => T[k].v === "0").length;
      const s = ea.length < w ? "0".repeat(w - ea.length) + ea : ea;
      ep.forEach((k, i) => { out[k] = i === 0 ? s : ""; });
      out[sec.ei] = T[sec.ei].r[0] + (E < 0 ? "-" : T[sec.ei].r[1] === "+" ? "+" : "");
    }
    let r = "";
    for (let i = 0; i < T.length; i++) {
      const t = T[i];
      if (out[i] != null) r += out[i];
      else if (t.t === "dot") r += (ip.length ? "" : ids) + ".";
      else if (t.t === "lit") r += t.v;
      else if (t.t === "pct") r += "%";
      else if (t.t === "grp" || t.t === "scl") r += "";
      else r += t.r;
    }
    if (!ip.length && sec.di < 0 && ids && (fp.length || sec.ep.length)) r = ids + r;
    return r;
  }
  function renderFrac(sec, x, out) {
    const T = sec.T, f = sec.frac, hasI = f.ip.length > 0;
    let I = 0, rest = x, n, d;
    if (hasI) { I = Math.floor(x); rest = x - I; }
    if (f.fixed) { d = f.fixed; n = Math.floor(rest * d + 0.5); }
    else {
      const maxD = Math.pow(10, f.w) - 1; n = 0; d = 1;  // 연분수 수렴 분수 가운데 분모가 자리 수 안인 마지막 것(numfmt.py 와 같다 - Excel 실측)
      let h0 = 0, h1 = 1, k0 = 1, k1 = 0, y = rest;
      for (let it = 0; it < 64; it++) { const a = Math.floor(y), h2 = a * h1 + h0, k2 = a * k1 + k0; if (k2 > maxD) break; n = h2; d = k2; h0 = h1; h1 = h2; k0 = k1; k1 = k2; if (y - a < 1e-12) break; y = 1 / (y - a); }
    }
    if (hasI && n >= d) { I += 1; n -= d; }
    const blank = hasI && n === 0;
    if (hasI) fillInt(T, f.ip, I === 0 ? (blank ? "0" : "") : dec(I)[0], out);
    if (blank) {
      const w = f.num.length + 1 + f.w;
      f.num.forEach((k, i) => { out[k] = i === 0 ? " ".repeat(w) : ""; }); out[f.slash] = ""; f.den.forEach((k) => { out[k] = ""; });
    } else {
      fillInt(T, f.num, String(n), out);
      if (f.fixed) f.den.forEach((k, i) => { out[k] = i === 0 ? String(d) : ""; });
      else {
        const ds = String(d);
        f.den.forEach((k, i) => { const p = T[k].v; out[k] = i < ds.length ? ds[i] : p === "?" ? " " : p === "0" ? "0" : ""; });
        if (ds.length > f.den.length) out[f.den[f.den.length - 1]] += ds.slice(f.den.length);
      }
    }
    let r = "";
    for (let i = 0; i < T.length; i++) { const t = T[i]; r += out[i] != null ? out[i] : t.t === "lit" ? t.v : t.t === "pct" ? "%" : t.t === "slash" ? "/" : t.r; }
    return r;
  }
  const p2 = (x) => (x < 10 ? "0" : "") + x;
  /** 날짜 일련번호(정수) → [년, 월, 일] - 계산 엔진(sheetcalc.js · sheet_calc.py DAY0)과 같은 기준일 1899-12-30 · 1900 윤년 버그 미적용(0.26.20).
      일련번호 61 이상은 엑셀과 같고, 60(엑셀 1900-02-29)과 그 앞은 엑셀보다 하루 앞 날짜다 */
  function ymd(day) {
    let z = day - 25569 + 719468;  // 25569 = 1899-12-30 → 1970-01-01 일 수 · 그레고리력(H. Hinnant civil_from_days)
    const era = Math.floor(z / 146097), doe = z - era * 146097, yoe = Math.floor((doe - Math.floor(doe / 1460) + Math.floor(doe / 36524) - Math.floor(doe / 146096)) / 365);
    const doy = doe - (365 * yoe + Math.floor(yoe / 4) - Math.floor(yoe / 100)), mp = Math.floor((5 * doy + 2) / 153);
    const d = doy - Math.floor((153 * mp + 2) / 5) + 1, m = mp < 10 ? mp + 3 : mp - 9;
    z = yoe + era * 400 + (m <= 2 ? 1 : 0);
    return [z, m, d];
  }
  function renderDate(sec, x) {
    if (!(x >= 0) || x >= MAXDAY) return null;
    const k = sec.sub, unit = Math.pow(10, k), ticks = Math.floor(x * 86400 * unit + 0.5), tot = Math.floor(ticks / unit), sub = ticks - tot * unit;
    const day = Math.floor(tot / 86400), tod = tot - day * 86400, H = Math.floor(tod / 3600), Mi = Math.floor(tod / 60) % 60, Sx = tod % 60;
    const [Y, M, D] = ymd(day), wd = (day + 6) % 7;
    let r = "";
    for (const t of sec.T) {
      switch (t.t) {
        case "y": r += t.n <= 2 ? p2(Y % 100) : String(Y); break;
        case "m": r += t.n === 1 ? M : t.n === 2 ? p2(M) : t.n === 3 ? MON[M - 1].slice(0, 3) : t.n === 5 ? MON[M - 1][0] : MON[M - 1]; break;
        case "mi": r += t.n === 1 ? Mi : p2(Mi); break;
        case "d": r += t.n === 1 ? D : t.n === 2 ? p2(D) : sec.ko ? KDAY[wd] + (t.n >= 4 ? "요일" : "") : t.n === 3 ? WDAY[wd].slice(0, 3) : WDAY[wd]; break;
        case "h": { const h = sec.ap ? H % 12 || 12 : H; r += t.n === 1 ? h : p2(h); break; }
        case "s": r += t.n === 1 ? Sx : p2(Sx); break;
        case "sub": r += "." + String(sub).padStart(k, "0").slice(0, t.n); break;
        case "eh": case "em": case "es": { const v = String(t.t === "eh" ? Math.floor(tot / 3600) : t.t === "em" ? Math.floor(tot / 60) : tot); r += v.length < t.n ? "0".repeat(t.n - v.length) + v : v; break; }
        case "ap": {
          const pm = H >= 12;
          if (t.k === 0) r += pm ? "오후" : "오전";
          else if (t.k === 5) r += sec.ko ? (pm ? "오후" : "오전") : pm ? t.r.slice(3, 5) : t.r.slice(0, 2);
          else r += pm ? t.r[2] : t.r[0];
          break;
        }
        case "wk": r += KDAY[wd] + (t.n >= 4 ? "요일" : ""); break;
        case "lit": r += t.v; break;
        default: r += t.r;
      }
    }
    return r;
  }
  function renderGen(sec, x) {
    let r = "";
    for (const t of sec.T) r += t.t === "gen" ? general(x) : t.t === "lit" ? t.v : t.r;
    return r;
  }
  function renderText(sec, s) {
    let r = "";
    for (const t of sec.T) r += t.t === "at" ? s : t.t === "lit" ? t.v : t.r;
    return r;
  }
  function format(v, code) {
    if (v == null || v === "") return { text: "", color: null };
    if (typeof v === "boolean") { const t = compile(code).text; return t ? { text: renderText(t, v ? "TRUE" : "FALSE"), color: t.color } : { text: v ? "TRUE" : "FALSE", color: null }; }  // 논리값 - 글 구역(@)이 있으면 그 구역으로(Excel 실측)
    if (typeof v === "object") return { text: String(v.code != null ? v.code : v), color: null };
    const c = compile(code);
    if (typeof v === "string") return c.text ? { text: renderText(c.text, v), color: c.text.color } : { text: v, color: null };
    if (typeof v !== "number") return { text: String(v), color: null };
    if (!isFinite(v)) return { text: "#NUM!", color: null };
    const i = pick(c.nums, v);
    if (i == null) return { text: general(v), color: null };
    const sec = c.nums[i], cd = sec.cond, abs = (i === 1 && !c.nums.some((s) => s.cond)) || !!(cd && ((cd[0] === "<" && cd[1] <= 0) || (cd[0] === "<=" && cd[1] < 0))), x = Math.abs(v), neg = v < 0 && !abs && !roundsZero(sec, x);  // 둘째 구역만 부호를 뗀다(조건 구역이 있으면 어느 구역이든 -) · 0 으로 반올림된 음수는 부호 없음(Excel 실측)
    if (sec.empty) return { text: "", color: sec.color };
    if (sec.date) { const t = renderDate(sec, neg ? -x : x); return t == null ? { text: "####", color: sec.color, bad: true } : { text: t, color: sec.color }; }
    const body = sec.gen ? renderGen(sec, x) : sec.at ? renderText(sec, general(x)) : renderNum(sec, x);
    return { text: (neg ? "-" : "") + body, color: sec.color };
  }
  /** 보이는 숫자가 0 인가(소수 자리에서 반올림 - numfmt.py _rounds_zero 와 같다) */
  function roundsZero(sec, x) {
    if (sec.date || sec.gen || sec.at || sec.frac || sec.ei >= 0 || !sec.fp) return false;
    if (sec.pct) x *= Math.pow(100, sec.pct);
    if (sec.scale) x /= Math.pow(1000, sec.scale);
    const [I, F] = roundDec(...dec(x), sec.fp.length);
    return I === "0" && !/[1-9]/.test(F);
  }
  const text = (v, code) => format(v, code).text;
  const isDate = (code) => compile(code).date;
  const builtin = (id) => (BUILTIN[id] != null ? BUILTIN[id] : null);

  root.NexaNumFmt = { format, text, general, isDate, builtin, compile, ymd, COLORS, PALETTE, BUILTIN };
  if (typeof module !== "undefined" && module.exports) module.exports = root.NexaNumFmt;
})(typeof window !== "undefined" ? window : globalThis);
