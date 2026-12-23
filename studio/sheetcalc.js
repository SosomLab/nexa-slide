/* nexa-slide 시트 수식 계산기(화면) - sheet_calc.py 와 같은 규칙(두 곳 동일성). 같은 사례 파일 tests/sheetcalc_cases.json 로 시험한다.
     NexaCalc.recalc(doc, {keep})   → 모든 탭의 수식 칸 v 를 계산값(오류는 "#…" 문자열)으로. 바뀐 칸 수. keep(탭, 칸, raw) 참인 칸은 저장값 그대로(수동 계산 · 시트 계산)
     NexaCalc.cell(doc, tab, "B3")  → 한 칸 값
   문법: 사칙연산·^·&·비교·%, 셀·범위(열 전체 A:A·행 전체 1:1), 다른 탭 '이름'!A1, 함수 FUNCS(엑셀 함수 237개 - 조회 MATCH·INDEX·VLOOKUP·HLOOKUP·LOOKUP·XLOOKUP·XMATCH·ADDRESS · 수학·통계 CEILING·MROUND·LARGE·RANK.EQ·MAXIFS·STDEV.S · 글 TEXTBEFORE·TEXTAFTER · 날짜 TIME·WEEKNUM 포함), 배열 수식(칸마다).
   node 에서도 쓴다(module.exports) - tests/sheetcalc_test.js. */
(function (root) {
  "use strict";
  const ERRS = ["#DIV/0!", "#VALUE!", "#REF!", "#NAME?", "#NUM!", "#N/A", "#NULL!", "#SPILL!", "#CALC!"];
  const DYN = new Set(["FILTER", "SORT", "SORTBY", "UNIQUE", "SEQUENCE", "TRANSPOSE", "TAKE", "DROP", "CHOOSECOLS", "CHOOSEROWS", "HSTACK", "VSTACK", "TOCOL", "TOROW", "TEXTSPLIT", "GROUPBY", "PIVOTBY", "MAP", "BYROW", "BYCOL", "SCAN", "MAKEARRAY"]);  // 동적 배열 함수 - 이 함수를 쓴(또는 가져온 동적 배열 da) 수식만 옆 칸으로 넘친다
  const SOFT = new Set(["INDEX", "XLOOKUP"]);  // 결과가 실제로 배열일 때만 넘치는 함수(INDEX(범위, 0, 2) · XLOOKUP 여러 열) - 한 값이면 넘침 없는 보통 수식 그대로
  const DAY0 = Date.UTC(1899, 11, 30);
  const NF = root.NexaNumFmt || (typeof require === "function" ? require("./nexa-numfmt.js") : null);  // 표시 형식 엔진 - 브라우저 · 작업자는 먼저 불러 둔 전역, node 는 require
  class FErr { constructor(code) { this.code = code; } }
  class Pend extends FErr { constructor() { super("#N/A"); } }  // VBA 사용자 함수가 Worker 에서 계산 중 - 이 칸과 이 칸에 기대는 칸은 저장된 값을 그대로(recalc)
  class Rng { constructor(rows) { this.rows = rows; } get vals() { return [].concat(...this.rows); } }
  const isNum = (v) => typeof v === "number";
  /** 가져오기 한도 밖 칸을 가리켜 엑셀 값(v)을 그대로 쓰는 수식 칸인가(PG-232) - 표지 farRef 가 지금 수식 글과 같고 v 가 있을 때만(편집 · 행 넣기 · 복사로 글이 바뀌면 저절로 풀린다 · sheet_calc.py far_kept 와 같다) */
  const farKept = (raw) => !!raw && typeof raw === "object" && !!raw.f && typeof raw.farRef === "string" && raw.farRef === raw.f && raw.v != null;
  const isMulti = (v) => v instanceof Rng && v.vals.length > 1;

  const L = "[\\p{L}_]";
  const TOK = new RegExp([
    "(\\s+)",
    '("(?:[^"]|"")*")',
    `((?:'(?:[^']|'')+'|${L}[\\p{L}\\p{N}_.]*)!)?(\\$?[A-Za-z]{1,3}\\$?\\d+(?::\\$?[A-Za-z]{1,3}\\$?\\d+)?|\\$?[A-Za-z]{1,3}:\\$?[A-Za-z]{1,3}|\\$?\\d+:\\$?\\d+)(?![\\p{L}\\p{N}_(])`,
    `(${L}[\\p{L}\\p{N}_.]*)(?=\\s*\\()`,
    "(TRUE|FALSE)(?![\\p{L}\\p{N}_])",
    "(\\d+(?:\\.\\d*)?(?:[eE][+-]?\\d+)?|\\.\\d+(?:[eE][+-]?\\d+)?)",
    "(<=|>=|<>|[-+*/^&=<>(),%{};:])",
    "(#N/A|#[A-Z/0]+[!?])",
    `((?:${L}[\\p{L}\\p{N}_.]*)?\\[(?:[^\\[\\]]|\\[[^\\[\\]]*\\])*\\])`,  // 표 구조적 참조 표1[열] · [@열] · 표1[[#Headers],[열]]
    `(${L}[\\p{L}\\p{N}_.]*)`,
  ].join("|"), "uiy");
  const colIndex = (s) => { let n = 0; for (const ch of s.toUpperCase()) n = n * 26 + ch.charCodeAt(0) - 64; return n - 1; };
  const colName = (c) => { let s = ""; c += 1; while (c > 0) { const m = (c - 1) % 26; s = String.fromCharCode(65 + m) + s; c = Math.floor((c - 1) / 26); } return s; };
  const parseRef = (s) => { const m = /^\$?([A-Za-z]{1,3})\$?(\d+)$/.exec(String(s).trim()); return m ? [+m[2] - 1, colIndex(m[1])] : null; };

  function tokenize(src) {
    const out = []; let i = 0;
    while (i < src.length) {
      TOK.lastIndex = i; const m = TOK.exec(src);
      if (!m || TOK.lastIndex === i) throw new FErr("#NAME?");
      i = TOK.lastIndex;
      if (m[1]) continue;
      if (m[2]) out.push(["str", m[2].slice(1, -1).replace(/""/g, '"')]);
      else if (m[4]) {
        const t = ["ref", m[4], m[3] ? m[3].slice(0, -1).replace(/^'|'$/g, "").replace(/''/g, "'") : null];
        if (src[i] === "#" && !m[4].includes(":")) { i++; t.push("#"); }  // 넘친 범위 참조 H2# (엑셀 파일에는 ANCHORARRAY(H2))
        out.push(t);
      }
      else if (m[5]) out.push(["fn", m[5].toUpperCase().replace(/^(?:_XL(?:FN|WS)\.)+/, "")]);  // 파일에 저장된 새 함수 접두사(_xlfn.TEXTJOIN)
      else if (m[6]) out.push(["bool", m[6].toUpperCase() === "TRUE"]);
      else if (m[7]) out.push(["num", parseFloat(m[7])]);
      else if (m[8]) out.push(["op", m[8]]);
      else if (m[9]) out.push(["err", m[9]]);
      else if (m[10]) { const k = m[10].indexOf("["); out.push(["sref", m[10].slice(0, k) || null, m[10].slice(k + 1, -1)]); }
      else out.push(["name", m[11]]);
    }
    return out;
  }
  /** 수식 글 → 구문 트리. T = 이미 나눈 토큰(같은 글을 tokenize 한 것 - Calc.isDyn 이 나눠 둔 것을 다시 쓴다 · sheet_calc.py parse 와 같다) */
  function parse(src, T) {
    if (!T) T = tokenize(src); let p = 0;
    const peek = () => T[p], isOp = (v) => T[p] && T[p][0] === "op" && T[p][1] === v;
    const eat = (v) => { if (!isOp(v)) throw new FErr("#NAME?"); p++; };
    const binl = (nxt, ops) => () => { let a = nxt(); while (T[p] && T[p][0] === "op" && ops.includes(T[p][1])) { const op = T[p++][1]; a = ["bin", op, a, nxt()]; } return a; };
    function unary() {
      if (isOp("-")) { p++; return ["neg", unary()]; }
      if (isOp("+")) { p++; return unary(); }
      let a = span(); while (isOp("%")) { p++; a = ["pct", a]; } return a;
    }
    /** 범위 연산자 A1:INDEX(…) · INDEX(…):INDEX(…) - 양쪽이 참조인 식(엑셀에서 가장 먼저 묶인다) */
    function span() { let a = prim(); while (isOp(":")) { p++; a = ["span", a, prim()]; } return a; }
    function prim() {
      const t = peek(); if (!t) throw new FErr("#NAME?"); p++;
      const k = t[0];
      if (k === "num" || k === "str" || k === "bool") return ["lit", t[1]];
      if (k === "err") return ["err", t[1]];
      if (k === "name") return ["name", t[1].toUpperCase()];  // LET 이름 - 밖에서는 #NAME?
      if (k === "sref") return ["sref", t[1], t[2]];
      if (k === "ref") {
        if (t.length > 3) { const a = parseRef(t[1]); return ["spill", t[2], a[0], a[1]]; }
        const ends = t[1].split(":");
        if (/^\$?[A-Za-z]{1,3}$/.test(ends[0])) return ["range", t[2], 0, colIndex(ends[0].replace("$", "")), -1, colIndex(ends[ends.length - 1].replace("$", ""))];
        if (/^\$?\d+$/.test(ends[0])) return ["range", t[2], +ends[0].replace("$", "") - 1, 0, +ends[ends.length - 1].replace("$", "") - 1, -1];
        const a = parseRef(ends[0]), b = parseRef(ends[ends.length - 1]);
        return ends.length > 1 ? ["range", t[2], Math.min(a[0], b[0]), Math.min(a[1], b[1]), Math.max(a[0], b[0]), Math.max(a[1], b[1])] : ["ref", t[2], a[0], a[1]];
      }
      if (k === "fn") {
        eat("("); const args = [];
        if (!isOp(")")) for (;;) { args.push(isOp(",") || isOp(")") ? ["lit", null] : cmp()); if (isOp(",")) { p++; continue; } break; }
        eat(")"); return ["fn", t[1], args];
      }
      if (k === "op" && t[1] === "(") { const a = cmp(); eat(")"); return a; }
      if (k === "op" && t[1] === "{") {  // 배열 상수 {1,-3;"가",TRUE} - 쉼표는 열, 세미콜론은 행
        const rows = [[]];
        for (;;) {
          const neg = isOp("-"); if (neg) p++;
          const e = peek(); if (!e || !["num", "str", "bool", "err"].includes(e[0]) || (neg && e[0] !== "num")) throw new FErr("#NAME?"); p++;
          rows[rows.length - 1].push(e[0] === "err" ? new FErr(e[1]) : neg ? -e[1] : e[1]);
          if (isOp(",")) { p++; continue; }
          if (isOp(";")) { p++; rows.push([]); continue; }
          eat("}"); break;
        }
        if (new Set(rows.map((r) => r.length)).size !== 1) throw new FErr("#VALUE!");
        return ["arr", new Rng(rows)];
      }
      throw new FErr("#NAME?");
    }
    const pow = binl(unary, ["^"]), mul = binl(pow, ["*", "/"]), add = binl(mul, ["+", "-"]), cat = binl(add, ["&"]), cmp = binl(cat, ["=", "<>", "<", ">", "<=", ">="]);
    const ast = cmp(); if (p < T.length) throw new FErr("#NAME?");
    return ast;
  }

  // ---------------------------------------------------------------- 값 바꾸기
  const fix = (x) => { if (typeof x !== "number") return x; if (!isFinite(x)) throw new FErr("#NUM!"); return Number(x.toPrecision(15)); };
  function parseNumberText(t) {
    const s = String(t).trim(); if (!s) return null;
    let m = /^([+-]?)((?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d*)?|\.\d+)(?:[eE]([+-]?\d+))?(%?)$/.exec(s);
    if (m) { let v = parseFloat(m[2].replace(/,/g, "")) * (m[3] ? Math.pow(10, +m[3]) : 1); if (m[1] === "-") v = -v; return m[4] ? v / 100 : v; }
    return dateTimeText(s);
  }
  // 날짜·시각 글 → 일련값(엑셀 실측 - 글이 숫자로 바뀌는 모든 자리: "12:45:30" · "6:45 PM" · "12시 45분" · "2026-12-20" · "20-Dec-2026" · "Dec 20, 2026" · "2026년 12월 20일" · 날짜 시각)
  // "6:45PM"(띄움 없음) · "10000:00" · "12/20/2026" · "오후 6:45" 는 못 읽는다(null) - sheet_calc.py date_time_text 와 같다
  const MONRX = "(jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)";
  const MONTHS = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"];
  const monNum = (w) => MONTHS.indexOf(w.slice(0, 3).toLowerCase()) + 1;
  const DATE_RX = [
    [/^(\d{4})[-./](\d{1,2})[-./](\d{1,2})/, (m) => [+m[1], +m[2], +m[3]]],
    [/^(\d{4})년\s*(\d{1,2})월\s*(\d{1,2})일/, (m) => [+m[1], +m[2], +m[3]]],
    [new RegExp("^(\\d{1,2})[- ]" + MONRX + "[- ](\\d{4})", "i"), (m) => [+m[3], monNum(m[2]), +m[1]]],
    [new RegExp("^" + MONRX + "\\s+(\\d{1,2}),?\\s+(\\d{4})", "i"), (m) => [+m[3], monNum(m[1]), +m[2]]],
  ];
  const TIME_RX = [/^(\d{1,4}):(\d{1,2})(?::(\d{1,2}(?:\.\d+)?))?(?:\s+([AP]M))?$/i, /^(\d{1,4})시(?:\s*(\d{1,2})분)?(?:\s*(\d{1,2}(?:\.\d+)?)초)?$/];
  function timeText(s) {  // 하루 안의 소수(시는 9999 까지 · AM/PM 이면 12 까지) 또는 null
    for (const rx of TIME_RX) {
      const m = rx.exec(s); if (!m) continue;
      let h = +m[1]; const mi = m[2] ? +m[2] : 0, sec = m[3] ? parseFloat(m[3]) : 0;
      if (h > 9999) return null;
      if (m[4]) { if (h > 12) return null; h = h % 12 + (/^p/i.test(m[4]) ? 12 : 0); }
      return (h * 3600 + mi * 60 + sec) / 86400;
    }
    return null;
  }
  function dateTimeText(s) {
    for (const [rx, ymd] of DATE_RX) {
      const m = rx.exec(s); if (!m) continue;
      const [y, mo, dd] = ymd(m), d = new Date(Date.UTC(y, mo - 1, dd));
      if (mo < 1 || d.getUTCMonth() !== mo - 1) return null;
      const day = (d - DAY0) / 864e5, rest = s.slice(m[0].length);
      if (!rest) return day;
      if (!/^\s/.test(rest)) return null;
      const t = timeText(rest.trim()); return t === null ? null : day + t;
    }
    return timeText(s);
  }
  function toNum(v) {
    if (v instanceof FErr) throw v;
    if (v == null || v === "") return 0;
    if (typeof v === "boolean") return v ? 1 : 0;
    if (isNum(v)) return v;
    if (ERRS.includes(v)) throw new FErr(v);
    const n = parseNumberText(v); if (n === null) throw new FErr("#VALUE!"); return n;
  }
  function general(v) {
    if (typeof v === "boolean") return v ? "TRUE" : "FALSE";
    if (Number.isInteger(v)) return String(v);
    const a = Math.abs(v);
    if (a && (a < 1e-9 || a >= 1e15)) return v.toExponential(5).replace(/\.?0+e/, "E").replace("E+", "E+");
    return String(Number(v.toPrecision(11)));
  }
  const toStr = (v) => { if (v instanceof FErr) throw v; if (v == null) return ""; if (typeof v === "boolean") return v ? "TRUE" : "FALSE"; if (isNum(v)) return general(v); return String(v); };
  const toBool = (v) => { if (v instanceof FErr) throw v; if (typeof v === "string") { if (/^true$/i.test(v)) return true; if (/^false$/i.test(v)) return false; throw new FErr("#VALUE!"); } return !!toNum(v); };
  const rank = (v) => (v == null ? 0 : isNum(v) ? 1 : typeof v === "string" ? 2 : 3);
  function compare(a, b, op) {
    if (a == null) a = typeof b === "string" ? "" : typeof b === "boolean" ? false : 0;
    if (b == null) b = typeof a === "string" ? "" : typeof a === "boolean" ? false : 0;
    let d;
    if (rank(a) !== rank(b)) d = rank(a) - rank(b);
    else if (typeof a === "string") { const x = a.toLowerCase(), y = b.toLowerCase(); d = x < y ? -1 : x > y ? 1 : 0; }
    else d = (a > b) - (a < b);
    return { "=": d === 0, "<>": d !== 0, "<": d < 0, ">": d > 0, "<=": d <= 0, ">=": d >= 0 }[op];
  }
  const dateOf = (n) => new Date(DAY0 + Math.floor(toNum(n)) * 864e5);
  /** 날짜 인수 - 음수면 #NUM!(EDATE · EOMONTH) */
  const posDate = (v) => { const x = toNum(v); if (x < 0) throw new FErr("#NUM!"); return x; };
  const serial = (d) => Math.round((d - DAY0) / 864e5);
  function addMonths(d, k) {
    const y = d.getUTCFullYear(), m = d.getUTCMonth() + k, last = new Date(Date.UTC(y, m + 1, 0)).getUTCDate();
    return new Date(Date.UTC(y, m, Math.min(d.getUTCDate(), last)));
  }
  /** 엑셀 와일드카드 → 정규식(대소문자 무시). ? 한 글자 · * 여러 글자 · ~ 뒤의 ~ * ? 는 글자 그대로. whole = 전체 일치(아니면 들어 있기만 - SEARCH) */
  function wildRx(s, whole = true) {
    let out = "";
    for (let i = 0; i < s.length; i++) {
      const ch = s[i];
      if (ch === "~" && i + 1 < s.length && "~*?".includes(s[i + 1])) { out += "\\" + s[++i]; continue; }
      out += ch === "*" ? "[\\s\\S]*" : ch === "?" ? "[\\s\\S]" : ch.replace(/[.+^${}()|[\]\\]/g, "\\$&");
    }
    return new RegExp(whole ? "^" + out + "$" : out, "i");
  }
  const hasWild = (s) => /[*?~]/.test(s);
  function criteria(c) {
    if (isNum(c)) return (v) => rank(v) === 1 && v === c;
    if (typeof c === "boolean") return (v) => v === c;  // 조건이 논리값 TRUE · FALSE 면 같은 논리값 칸만(엑셀 실측 - MINIFS(…, D1:D10, TRUE))
    const s = toStr(c), m = /^(<=|>=|<>|<|>|=)?([\s\S]*)$/.exec(s), op = m[1] || "=", rest = m[2];
    const n = parseNumberText(rest);
    if (n !== null) return op !== "<>" ? (v) => rank(v) === 1 && compare(v, n, op) : (v) => !(rank(v) === 1 && v === n);
    if ((op === "=" || op === "<>") && hasWild(rest)) {
      const rx = wildRx(rest);
      const hit = (v) => typeof v === "string" && rx.test(v);
      return op === "=" ? hit : (v) => !hit(v);
    }
    if (op === "=" && rest === "") return (v) => v == null || v === "";
    return (v) => (typeof v === "string" || v == null || op === "<>" ? compare(v == null ? "" : v, rest, op) : op === "<>");
  }
  function tref(t) { const [a, b] = String(t.ref || "").split(":"), pa = parseRef(a), pb = parseRef(b || a); if (!pa || !pb) throw new FErr("#REF!"); return [pa[0], pa[1], pb[0], pb[1]]; }
  /** 구조적 참조 안쪽 → [특수 지정 집합 {#all,#data,#headers,#totals,#this row,@}, 열 이름 [처음, 끝]] */
  function tableSpec(inner) {
    inner = inner.trim(); const spec = new Set(); let cols = [];
    if (inner.startsWith("@")) { spec.add("@"); inner = inner.slice(1).trim(); }
    const items = !inner.includes("[") ? (inner ? [inner] : []) : [...inner.matchAll(/\[([^\]]*)\]/g)].map((m) => m[1]);
    for (const it of items) { if (it.startsWith("#")) spec.add(it.toLowerCase()); else if (it) cols.push(it.replace(/'/g, "")); }
    if (cols.length > 2) cols = [cols[0], cols[cols.length - 1]];
    return [spec, cols];
  }
  const cellv = (f) => { try { return f(); } catch (e) { if (e instanceof FErr) return e; throw e; } };
  const amap = (f, r) => new Rng(r.rows.map((row) => row.map((v) => cellv(() => f(v)))));
  function azip(f, a, b) {
    const ra = a instanceof Rng ? a.rows : [[a]], rb = b instanceof Rng ? b.rows : [[b]];
    const h = Math.max(ra.length, rb.length), w = Math.max(ra[0].length, rb[0].length);
    const pick = (m, i, j) => m[m.length > 1 ? i : 0][m[0].length > 1 ? j : 0];
    return new Rng(Array.from({ length: h }, (_, i) => Array.from({ length: w }, (_, j) => cellv(() => f(pick(ra, i, j), pick(rb, i, j))))));
  }
  function roundX(x, n, how) {
    const f = Math.pow(10, n), y = Number((Math.abs(x) * f).toPrecision(15));
    const z = how === "up" ? Math.ceil(y) : how === "down" ? Math.floor(y) : Math.floor(y + 0.5);
    return z ? Math.sign(x) * z / f : 0;
  }

  // ---------------------------------------------------------------- 수식 글 기억(계산 사이에 남는다 - 화면은 고칠 때마다 recalc 를 새 Calc 로 부른다)
  // 수식 글(= 뺀 것) → {T 토큰(아직 트리를 만들지 않았으면), a 구문 트리 | bad 문법 오류(x = 던진 것), dyn 동적 배열 함수 · 넘친 범위 참조, soft INDEX · XLOOKUP 넘침 후보}.
  // 수식 글만으로 정해지는 것만 담는다 - 이름 정의(["name"]) · 표 구조적 참조(["sref"]) · 다른 탭 이름은 트리에 글 그대로 남고 계산(ev)할 때 문서에서 푼다.
  // 계산은 트리를 고치지 않는다(인수를 바꿀 때는 slice 한 사본 - subtotal) · 배열 상수 Rng 도 읽기만. 한도를 넘으면 통째로 비운다.
  // 조건부 서식의 칸마다 옮긴 수식(condEval 옛 길 - 틀(cfTemplate)을 만들지 못한 규칙만 · 칸 수만큼 다른 글)은 따로(PCF) -마지막으로 판정한 탭 하나 것만(다른 탭이면 비운다 · 한도 15만) · 칸 수식 기억(PC)을 밀어내지 않게.
  // 실측 일정표: 칸 수식 22,549개 ≈ 87MB(전에도 recalc 마다 이만큼 만들었다 - 최대 메모리는 그대로) · 조건부 서식 큰 탭 하나 83,404개 ≈ 60MB(새로 남는 몫)
  const PC = new Map(), PC_MAX = 200000, PCF = new Map(), PCF_MAX = 150000; let pcfTab = null;
  function pcEntry(src, M = PC) {
    let e = M.get(src);
    if (!e) { if (M.size >= (M === PC ? PC_MAX : PCF_MAX)) M.clear(); e = { T: null, a: null, bad: false, x: null, dyn: null, soft: null }; M.set(src, e); }
    return e;
  }
  /** 동적 배열인가 · 넘침 후보인가 - 한 번 토큰으로 나눠 같이 정한다(트리를 아직 만들지 않았으면 토큰을 남겨 parse 에 넘긴다 · 문법 오류면 둘 다 아니다) */
  function pcFlags(src) {
    const e = pcEntry(src);
    if (e.dyn === null) {
      let T = []; try { T = tokenize(src); if (!e.a && !e.bad) e.T = T; } catch (err) { if (err instanceof RangeError) throw err; }  // 문법 오류(스택 넘침은 기억하지 않고 던진다)
      e.dyn = T.some((t) => (t[0] === "fn" && DYN.has(t[1])) || (t[0] === "ref" && t.length > 3));
      e.soft = !e.dyn && T.some((t) => t[0] === "fn" && SOFT.has(t[1]));
    }
    return e;
  }
  /** 수식 글 → 구문 트리(기억) - 문법 오류면 parse 가 던진 것과 같은 것을 던진다(FErr 는 새 것) */
  function parseC(src, M) {
    const e = pcEntry(src, M);
    if (!e.a && !e.bad) { const T = e.T; e.T = null; try { e.a = parse(src, T || undefined); } catch (err) { if (err instanceof RangeError) throw err; e.bad = true; e.x = err; } }
    if (e.bad) throw e.x instanceof FErr ? new FErr(e.x.code) : e.x;
    return e.a;
  }

  // ---------------------------------------------------------------- 부분 재계산 의존 색인(recalc retain - 바뀐 칸에 기대는 수식만 다시 계산)
  // 수식 칸 id → 계산 중 읽은 것(칸 키 · 사각형 · 탭 크기 · 늘 다시 계산)과 그 역방향. 칸 키 = (탭 번호·2^24 + 행)·2^15 + 열(수 - 문자열을 만들지 않는다).
  // 사각형은 같은 것을 하나로 모으고(사각형 → 기대는 id 집합) 탭별 행 띠(32행) 색인에 올린다 - 띠를 64개 넘게 걸치면 좁은 열(8열 안)은 열 띠(8열) 색인, 아니면 탭별 큰 목록.
  const INF = 1e9, BAND = 5, BANDMAX = 64, CBAND = 3;
  /** 기록 배열의 칸 키만 */
  function ptsOf(a) { const o = []; for (let i = 0; i < a.length; ) { const t = a[i]; if (t >= 0) { o.push(t); i++; } else i += t === -1 ? 6 : 4; } return o; }
  class DepIx {
    constructor() { this.lz = []; this.H = new Map(); this.S = new Map(); this.F = new Map(); this.P = new Map(); this.R = new Map(); this.B = new Map(); this.CB = new Map(); this.BIG = new Map(); this.Q = new Map(); this.Dm = new Map(); this.W = new Set(); }
    sx(id) { if (id === this.li) return this.lx; let x = this.S.get(id); if (x === undefined) { x = this.S.size; this.S.set(id, x); } this.li = id; this.lx = x; return x; }
    key(id, r, c) { return r < 0 || c < 0 || r >= 16777216 || c >= 32768 ? -1 : (this.sx(id) * 16777216 + r) * 32768 + c; }
    /** 계산이 끝난 칸의 기록 - 전체 계산 중에는 모아 두고(lz) 부분 길에서 처음 쓸 때 색인에 올린다(전체 계산을 덜 느리게) */
    put(id, fr) { if (this.lz) this.lz.push(id, fr); else this.add(id, fr); }
    flush() { const l = this.lz; if (!l) return; this.lz = null; for (let i = 0; i < l.length; i += 2) this.add(l[i], l[i + 1]); }
    add(id, fr) {
      if (this.F.has(id)) this.drop(id);
      this.F.set(id, fr);
      const a = fr.a; fr.e = []; fr.qe = [];
      for (let i = 0; i < a.length; ) {
        const t = a[i];
        if (t >= 0) { i++; const o = this.P.get(t); if (o === undefined) this.P.set(t, id); else if (o === id) continue; else if (typeof o === "string") this.P.set(t, new Set([o, id])); else o.add(id); continue; }
        if (t === -1) {
          const rk = a[i + 1] + "," + a[i + 2] + "," + a[i + 3] + "," + a[i + 4] + "," + a[i + 5];
          let e = this.R.get(rk);
          if (!e) { e = { s: a[i + 1], r1: a[i + 2], c1: a[i + 3], r2: a[i + 4], c2: a[i + 5], ids: new Set() }; this.R.set(rk, e); this.place(e); }
          if (!e.ids.has(id)) { e.ids.add(id); fr.e.push(e); }
          i += 6; continue;
        }
        let m = this.Q.get(a[i + 1]); if (!m) this.Q.set(a[i + 1], (m = new Map()));
        const qk = a[i + 2] + "," + a[i + 3]; let e = m.get(qk);
        if (!e) m.set(qk, (e = { r: a[i + 2], c: a[i + 3], ids: new Set() }));
        if (!e.ids.has(id)) { e.ids.add(id); fr.qe.push(e); }
        i += 4;
      }
      if (fr.d) for (const x of fr.d) { let m = this.Dm.get(x); if (!m) this.Dm.set(x, (m = new Set())); m.add(id); }
      if (fr.w) this.W.add(id);
    }
    drop(id) {
      const fr = this.F.get(id); if (!fr) return;
      this.F.delete(id);
      const a = fr.a;
      for (let i = 0; i < a.length; ) { const t = a[i]; if (t >= 0) { i++; const o = this.P.get(t); if (o === id) this.P.delete(t); else if (o && typeof o !== "string") { o.delete(id); if (!o.size) this.P.delete(t); } } else i += t === -1 ? 6 : 4; }
      for (const e of fr.e) e.ids.delete(id);
      for (const e of fr.qe) e.ids.delete(id);
      if (fr.d) for (const x of fr.d) { const m = this.Dm.get(x); if (m) m.delete(id); }
      this.W.delete(id);
    }
    place(e) {
      const at = (M, s) => { let m = M.get(s); if (!m) M.set(s, (m = new Map())); return m; }, put = (m, b) => { const l = m.get(b); if (l) l.push(e); else m.set(b, [e]); };
      const b1 = e.r1 >> BAND, b2 = e.r2 >= INF ? INF : e.r2 >> BAND;
      if (b2 - b1 < BANDMAX) { const m = at(this.B, e.s); for (let b = b1; b <= b2; b++) put(m, b); }
      else if (e.c2 < INF && e.c2 - e.c1 < 8) { const m = at(this.CB, e.s); for (let b = e.c1 >> CBAND; b <= e.c2 >> CBAND; b++) put(m, b); }
      else { const l = this.BIG.get(e.s); if (l) l.push(e); else this.BIG.set(e.s, [e]); }
    }
    /** 넘칠 수 있는 기준 칸(동적 배열 · INDEX · XLOOKUP)이 (탭 번호 s, r, c) 에서 바뀌면 - 그 오른쪽 아래의 빈 칸을 읽은 수식 id 마다 hit(id)(계산 중 그 기준 칸을 먼저 계산했을 수 있다 - spilled).
     *  돌려줌 = 살펴본 항목 수 */
    anch(s, r, c, hit) {
      const m = this.Q.get(s); if (!m) return 0;
      for (const e of m.values()) if (e.ids.size && e.r >= r && e.c >= c) for (const id of e.ids) hit(id);
      return m.size;
    }
    /** 칸 (탭 번호 s, r, c) 를 읽는 수식 id 마다 hit(id) - 돌려줌 = 살펴본 사각형 수(조회 작업 상한) */
    look(s, r, c, hit) {
      const k = r < 16777216 && c < 32768 ? (s * 16777216 + r) * 32768 + c : -1, o = k < 0 ? undefined : this.P.get(k);
      if (o !== undefined) { if (typeof o === "string") hit(o); else for (const id of o) hit(id); }
      let ops = 0;
      const scan = (l) => { if (!l) return; ops += l.length; for (const e of l) if (e.ids.size && r >= e.r1 && r <= e.r2 && c >= e.c1 && c <= e.c2) for (const id of e.ids) hit(id); };
      const b = this.B.get(s); if (b) scan(b.get(r >> BAND));
      const cb = this.CB.get(s); if (cb) scan(cb.get(c >> CBAND));
      scan(this.BIG.get(s));
      return ops;
    }
  }

  // ---------------------------------------------------------------- 계산기
  /** LAMBDA 값 - 매개변수 이름·본문·만든 곳의 LET 이름 묶음 */
  class Lam { constructor(params, body, scope) { this.params = params; this.body = body; this.scope = scope; } }
  class Calc {
    constructor(doc) { this.doc = doc; this.sheets = doc.sheets || []; this.memo = new Map(); this.busy = new Set(); this.at = []; this.dims = new Map(); this.spill = new Map(); this.anchors = new Map(); this.extent = new Map(); this.scope = []; this.names = new Map(); this.naming = new Set(); this.depth = 0; this.ids = []; this.links = new Map(); this.pend = new Set(); this.keep = null; this.cyc = 0; this.trail = []; this.skip = new Set(); this.todo = new Map(); this.rolls = 0; this.hols = new Map(); this.odd = 0; this.oddq = []; this.oddw = null; this.oddp = new Set(); this.drec = null; this.dtop = null; this.dfr = []; this.spn = 0; }
    // ---- 부분 재계산용 의존 기록(drec = DepIx - recalc retain 일 때만 켠다). dtop = 지금 계산 중인 수식 칸의 기록 {a 읽은 것(칸 키 · -1 사각형 탭 번호·r1·c1·r2·c2 · -2 넘침 의존 모서리 탭 번호·r·c), d 탭 크기를 본 탭 id, w 늘 다시 계산, rv 휘발 함수 · VBA(wild - 검증 전용 표지), m 칸별 기록 끔(범위 안), h 의존 사슬 높이}
    /** 칸 하나를 읽었다(수식 · 상수 · 빈 칸 모두 - 빈 칸도 나중에 채워질 수 있다) */
    note(s, r, c) { const f = this.dtop; if (f && !f.m) { const k = this.drec.key(s.id, r, c); if (k < 0) f.w = true; else f.a.push(k); } }
    /** 사각형을 읽었다(끝 INF = 열·행 전체) */
    noteBox(s, r1, c1, r2, c2) { const f = this.dtop; if (f && !f.m) f.a.push(-1, this.drec.sx(s.id), r1, c1, r2, c2); }
    /** fn 안의 칸별 기록을 끈다(사각형 하나로 이미 적은 범위를 돌 때) - 그 안에서 새로 계산하는 수식 칸은 제 기록이 따로 있다 */
    quiet(fn) { const f = this.dtop; if (f) f.m++; try { return fn(); } finally { if (f) f.m--; } }
    /** 늘 다시 계산(시각 · 난수 · VBA 사용자 함수) - rv = 값이 부를 때마다 달라질 수 있다(검증기 incVolReach 의 출발 칸 · 범위 밖 읽기 w 와 가른다) */
    wild() { if (this.dtop) { this.dtop.w = true; this.dtop.rv = true; } }
    /** f(…) 의 f - LET 이름이나 이름 정의에 담긴 LAMBDA(없으면 null) */
    lamOf(nm, sh) {
      for (let i = this.scope.length - 1; i >= 0; i--) if (this.scope[i].has(nm)) { const v = this.scope[i].get(nm); return v instanceof Lam ? v : null; }
      const node = this.named(nm, sh); if (!node || this.naming.has(nm)) return null;
      this.naming.add(nm); let f; try { f = cellv(() => this.ev(node, sh)); } finally { this.naming.delete(nm); }
      return f instanceof Lam ? f : null;
    }
    /** LAMBDA 부르기 - 매개변수를 만든 곳의 이름 묶음 위에 얹는다. 이름 정의 LAMBDA 는 자기를 부를 수 있다(깊이 200까지) */
    call(f, vals, sh) {
      if (vals.length !== f.params.length) throw new FErr("#VALUE!");
      if (this.depth > 200) throw new FErr("#NUM!");
      const saved = this.scope; this.scope = [...f.scope, new Map(f.params.map((p, i) => [p, vals[i]]))]; this.depth++;
      try { return this.ev(f.body, sh); } finally { this.scope = saved; this.depth--; }
    }
    /** 이름 정의 → 구문 트리(없으면 null). 탭 names(엑셀 시트 범위 이름)가 문서 names 보다 먼저, 이름은 대소문자 무시.
     *  탭 이름의 참조에 탭이 없으면 그 탭을 가리킨다(문서 이름은 계산하는 칸의 탭) - sheet_calc.py named 와 같다 */
    named(nm, sh) {
      for (const owner of [sh, null]) {
        const book = (owner || this.doc).names || {}, k = Object.keys(book).find((x) => x.toUpperCase() === nm);
        if (k === undefined) continue;
        const key = (owner ? owner.id : "") + "!" + nm;
        if (!this.names.has(key)) {
          const src = String(book[k]); let node;
          try { node = parseC(src.replace(/^=/, "")); } catch (e) { if (e instanceof RangeError) this.odd++; node = ["err", e instanceof FErr ? e.code : "#NAME?"]; }
          if (owner && (node[0] === "ref" || node[0] === "range") && node[1] == null) node = [node[0], owner.name, ...node.slice(2)];
          this.names.set(key, node);
        }
        return this.names.get(key);
      }
      return null;
    }
    /** LET 이름이 아닌 이름 → 이름 정의의 참조·식 - 범위를 받는 함수(SUM·COUNT·ROW·OFFSET)가 참조로 보게 */
    deref(n, sh) {
      if (n[0] === "name" && !this.scope.some((sc) => sc.has(n[1]))) { const node = this.named(n[1], sh); if (node && !this.naming.has(n[1])) return node; }
      return n;
    }
    isDyn(raw) {
      if (raw.da) return true;
      return pcFlags(raw.f.replace(/^=/, "")).dyn;  // 수식 글 기억(pcFlags - 계산 사이에 남는다)
    }
    /** 결과가 배열일 때만 넘치는 수식인가(INDEX · XLOOKUP 을 쓰고 동적 배열 함수는 없는) - sheet_calc.py is_soft 와 같다 */
    isSoft(raw) {
      if (this.isDyn(raw)) return false;
      return pcFlags(raw.f.replace(/^=/, "")).soft;
    }
    /** 빈 칸을 읽다가 왼쪽 위의 INDEX · XLOOKUP 칸을 미리 계산해 본다 - 그 안에서 계산 중인 칸을 만나면(순환 #REF!) 그동안 계산한 값을 모두 버린다
     *  (넘치지 않는 보통 수식이 미리 계산 때문에 순환 오류로 굳지 않게 - 그 칸은 나중에 제 차례에 다시 계산된다) */
    probe(sh, k, id) {
      const t0 = this.trail.length, c0 = this.cyc;
      this.cell(sh, k);
      if (this.cyc === c0) return;
      const gone = new Set(this.trail.splice(t0));
      this.rolls++;  // 기억해 둔 휴일 집합이 되돌린 값을 담았을 수 있다 - 다음에 다시 읽는다
      for (const x of gone) { this.memo.delete(x); this.extent.delete(x); this.links.delete(x); this.pend.delete(x); }
      for (const [p, e] of this.spill) if (gone.has(e[2] + "!" + e[1])) this.spill.delete(p);
      this.todo.clear(); this.skip.add(id);  // 되돌린 칸이 다시 계산 대상 - 탭별 todo 를 다시 만든다
    }
    /** 표1[열] · [@열] · 표1[[#Headers],[열1]:[열2]] → ["ref"|"range", 탭 이름, …] */
    sref(n, sh) {
      const [, name, inner] = n, at = this.at[this.at.length - 1]; let hit = null;
      for (const s of this.sheets) for (const t of s.tables || []) {
        if (name && String(t.name || "").toLowerCase() === name.toLowerCase()) hit = [s, t];
        else if (!name && s === sh && at) { const [r1, c1, r2, c2] = tref(t); if (r1 <= at[0] && at[0] <= r2 && c1 <= at[1] && at[1] <= c2) hit = [s, t]; }
      }
      if (!hit) throw new FErr("#REF!");
      const [s, t] = hit, [spec, cols] = tableSpec(inner), [r1, c1, r2, c2] = tref(t), names = (t.cols || []).map((x) => String(x).toLowerCase());
      const head = t.header !== false, d1 = r1 + (head ? 1 : 0), d2 = r2 - (t.totals ? 1 : 0);
      let ra, rb;
      if (spec.has("@") || spec.has("#this row")) { if (!at || at[0] < d1 || at[0] > d2) throw new FErr("#VALUE!"); ra = rb = at[0]; }
      else if (spec.has("#all")) { ra = r1; rb = r2; }
      else {
        ra = d1; rb = d2;
        if (spec.has("#headers")) { ra = head ? r1 : d1; if (!spec.has("#data")) rb = ra; }
        if (spec.has("#totals")) { if (!t.totals) throw new FErr("#REF!"); rb = r2; if (!spec.has("#data")) ra = r2; }
      }
      let ca = c1, cb = c2;
      if (cols.length) { const k = cols.map((x) => names.indexOf(x.toLowerCase())); if (k.some((i) => i < 0)) throw new FErr("#REF!"); ca = c1 + Math.min(...k); cb = c1 + Math.max(...k); }
      const tab = s === sh ? null : s.name;
      return ra === rb && ca === cb ? ["ref", tab, ra, ca] : ["range", tab, ra, ca, rb, cb];
    }
    /** VBA 사용자 함수 부르기 - 칸 참조 인자는 Range(값·위치), 그 밖은 값. 못 쓰는 문법이면 #NAME?(엑셀이 저장한 값을 그대로 - recalc), 실행 오류는 #VALUE! */
    udf(name, args, sh) {
      this.wild();  // VBA 가 무엇을 읽는지 모른다 - 늘 다시 계산
      const V = API.vba.lib, conv = (v) => (v instanceof FErr ? new V.CVErr(v.code) : v == null ? V.EMPTY : v);
      const vals = args.map((a) => {
        const d = this.deref(a, sh);
        if (d[0] === "ref" || d[0] === "range" || d[0] === "sref") {
          const node = d[0] === "sref" ? this.sref(d, sh) : d, r = this.area(node, sh), t = node[1] == null ? sh : this.sheet(node[1], sh);
          return new V.VRange(r.rows.map((row) => row.map((x) => (x instanceof FErr ? { code: x.code } : x))), node[2], node[3], t ? t.name : "");
        }
        const v = cellv(() => this.ev(a, sh));
        if (v instanceof Rng) { if (v.vals.length === 1) return conv(v.vals[0]); const out = new V.VArr([[1, v.rows.length], [1, v.rows[0].length]]); v.rows.forEach((row, i) => row.forEach((x, j) => { out.d[out.at([i + 1, j + 1])] = conv(x); })); return out; }
        if (v instanceof Lam) throw new FErr("#VALUE!");
        return conv(v);
      });
      API.vba.ctx = { c: this, sh };
      let res;
      try { res = API.vba.call(name, vals); } catch (e) {
        if (V.Pending && e instanceof V.Pending) { for (const x of this.ids) this.pend.add(x); throw new Pend(); }  // 계산하는 칸·그 칸을 부른 칸 모두
        if (e instanceof V.Unsupported) throw new FErr("#NAME?");
        if (e instanceof V.VErr) throw new FErr("#VALUE!");
        throw e;
      }
      const out = V.toCell(res);
      if (out && typeof out === "object" && out.code) throw new FErr(out.code);
      if (out && typeof out === "object" && out.rows) return new Rng(out.rows.map((row) => row.map((x) => (x && typeof x === "object" && x.code ? new FErr(x.code) : x))));
      return out;
    }
    /** 탭의 넘칠 수 있는 수식 칸(동적 배열 · INDEX·XLOOKUP) [[위치, 칸, INDEX·XLOOKUP 인가, 칸 순서]] - 탭마다 한 번 만든다(sheet_calc.py anchor_list 와 같다) */
    anchorList(sh) {
      if (!this.anchors.has(sh.id)) this.anchors.set(sh.id, Object.entries(sh.cells || {}).filter(([k, raw]) => raw && typeof raw === "object" && raw.f && parseRef(k) && (this.isDyn(raw) || this.isSoft(raw))).map(([k, raw], n) => [parseRef(k), k, !this.isDyn(raw), n]));
      return this.anchors.get(sh.id);
    }
    /** 계산 순서에 기대는 것의 수 - spilled 가 계산 중인 기준 칸 X 를 건너뛴 읽기는 다음을 모두 만족하면 순서와 무관하다(oddq 에 미뤄 두고 계산이 끝난 뒤 센다):
     *  ① 그 읽기를 한 칸(맨 위 Y)이 다른 칸의 빈 칸 읽기에서 기준 칸으로 골려 계산 중(oddp - 수식이 읽어 들어온 것이 아님) ② X 가 계산 중인 동안 Y 를 수식으로 다시 읽지 않음(oddw - 읽으면 Y 를 먼저 계산하는 순서에서 순환)
     *  ③ X 부터 Y 까지 계산 중인 칸 가운데 넘친 칸이 없음(끝난 뒤 extent 1칸 - 넘침이 없으면 누구를 먼저 계산해도 그 빈 칸은 빈 칸).
     *  예: 행 넣기로 생긴 빈 줄을 1칸 결과 da 수식(SUMPRODUCT 등)들이 INDIRECT 로 서로 읽을 때. 그 밖은 바로 odd. 계산이 끝난 뒤에만 부른다 */
    oddN() {
      for (const seg of this.oddq) if (seg.some((id) => { const e = this.extent.get(id); return !!e && e[0] * e[1] > 1; })) this.odd++;
      this.oddq.length = 0; this.oddw = null;
      return this.odd;
    }
    /** 빈 칸(또는 넘친 칸)의 값 - 왼쪽 위의 동적 배열 수식을 먼저 계산해 넘친 값이 있으면 그것 */
    spilled(sh, r, c) {
      // 아직 계산하지 않은 기준 칸만 행 순서로(todo) - 이분으로 이 칸보다 위(ar ≤ r)인 앞부분만 보고, 계산이 끝난 것은 빼 나간다. 고르는 순서는 칸 순서 그대로(n)
      { const f = this.dtop; if (f && !f.m) f.a.push(-2, this.drec.sx(sh.id), r, c); }  // 이 칸의 값은 왼쪽 위 기준 칸들의 넘침에 기댄다(그 기준 칸이 바뀌면 다시 계산 - DepIx.anch)
      let todo = this.todo.get(sh.id);
      if (!todo) { todo = this.anchorList(sh).filter((a) => !this.memo.has(sh.id + "!" + a[1])).sort((a, b) => a[0][0] - b[0][0] || a[3] - b[3]); this.todo.set(sh.id, todo); }
      if (!todo.length) { const hit = this.spill.get(sh.id + "!" + r + "," + c); return hit ? hit[0] : null; }  // 계산을 기다리는 기준 칸이 없다(넘침이 없는 탭 · 다 계산했다) - 고르기·지우기가 할 일이 없으니 넘친 값만 본다(결과 같음)
      const upto = (rows) => { let lo = 0, hi = rows.length; while (lo < hi) { const mid = (lo + hi) >> 1; if (rows[mid][0][0] <= r) lo = mid + 1; else hi = mid; } return lo; };
      const pick = todo.slice(0, upto(todo)).filter((a) => a[0][1] <= c).sort((a, b) => a[3] - b[3]);
      for (const [, k, soft] of pick) {
        const id = sh.id + "!" + k; if (this.memo.has(id)) continue;
        if (this.busy.has(id)) { const y = this.ids[this.ids.length - 1]; if (y !== id) { if (!this.oddp.has(y)) this.odd++; else { this.oddq.push(this.ids.slice(this.ids.lastIndexOf(id))); const w = this.oddw || (this.oddw = new Map()); w.set(y, (w.get(y) || []).concat(id)); } } continue; }  // 계산 중인 기준 칸 - 자기 칸이 바로 읽은 것이 아니면 값이 계산 순서에 기댈 수 있다(oddN)
        this.oddp.add(id); try { if (!soft) this.cell(sh, k); else if (!this.skip.has(id)) this.probe(sh, k, id); } finally { this.oddp.delete(id); }  // 빈 칸 읽기로 골라 계산 중(oddN ①)
      }
      if (this.todo.get(sh.id) === todo) { const n = upto(todo); let w = 0; for (let i = 0; i < n; i++) if (!this.memo.has(sh.id + "!" + todo[i][1])) todo[w++] = todo[i]; if (w < n) todo.splice(w, n - w); }  // probe 되돌림이면 목록이 버려졌다(다음에 다시 만든다)
      const hit = this.spill.get(sh.id + "!" + r + "," + c);
      return hit ? hit[0] : null;
    }
    /** 배열 결과를 기준 칸 k 에서 오른쪽·아래로 넘긴다 - 자리에 값이 있으면 #SPILL! */
    spillOut(sh, k, v) {
      const [ar, ac] = parseRef(k), h = v.rows.length, w = v.rows[0].length, cells = sh.cells || {};
      if (h * w > 100000) return new FErr("#SPILL!");
      this.noteBox(sh, ar, ac, ar + h - 1, ac + w - 1);  // 넘칠 자리 전체를 읽었다(#SPILL! 로 끝나도 - 막던 칸이 비면 다시 계산돼야 한다)
      for (let i = 0; i < h; i++) for (let j = 0; j < w; j++) {
        if (!i && !j) continue;
        const raw = cells[colName(ac + j) + (ar + i + 1)];
        const busy = raw && typeof raw === "object" ? !!raw.f || (raw.v != null && raw.v !== "" && !raw.sp) : raw != null && raw !== "";
        if (busy) return new FErr("#SPILL!");
        if (this.spill.has(sh.id + "!" + (ar + i) + "," + (ac + j))) { this.odd++; return new FErr("#SPILL!"); }  // 다른 넘침과 겹침 - 먼저 계산한 쪽이 이긴다(계산 순서에 기댄다 · odd)
      }
      for (let i = 0; i < h; i++) for (let j = 0; j < w; j++) if (i || j) { const x = v.rows[i][j]; this.spill.set(sh.id + "!" + (ar + i) + "," + (ac + j), [x == null ? 0 : x, k, sh.id, colName(ac + j) + (ar + i + 1)]); }
      this.extent.set(sh.id + "!" + k, [h, w]); this.spn++;
      return v.rows[0][0];
    }
    sheet(name, cur) { if (name == null) return cur; return this.sheets.find((s) => String(s.name || "").toLowerCase() === name.toLowerCase()) || null; }
    /** 다시 계산하지 않고 저장된 값을 쓰는 수식 칸인가(수동 계산 · 시트 계산 - recalc 의 keep) */
    kept(sh, k) { const raw = (sh.cells || {})[k]; if (farKept(raw)) return true; if (!this.keep) return false; return !!(raw && typeof raw === "object" && raw.f) && !!this.keep(sh, k, raw); }
    value(sh, r, c) {
      if (this.dtop) this.note(sh, r, c);
      const k = colName(c) + (r + 1), raw = (sh.cells || {})[k];
      if (raw && typeof raw === "object" && raw.f) return this.cell(sh, k);
      if (raw && typeof raw === "object" && raw.sp && raw.v !== undefined && this.kept(sh, raw.sp)) return typeof raw.v === "string" && ERRS.includes(raw.v) ? new FErr(raw.v) : raw.v;  // 다시 계산하지 않는 동적 배열이 넘친 값
      let v = raw && typeof raw === "object" ? (raw.v === undefined || raw.sp ? null : raw.v) : raw === undefined ? null : raw;
      if (v == null) v = this.spilled(sh, r, c);
      return typeof v === "string" && ERRS.includes(v) ? new FErr(v) : v;
    }
    cell(sh, k) {
      const id = sh.id + "!" + k;
      if (this.memo.has(id)) {
        if (this.oddw !== null && this.oddw.has(id) && this.oddw.get(id).some((x) => this.busy.has(x))) this.odd++;  // oddN ② - 건너뛴 기준 칸 X 가 계산 중인데 Y 를 수식으로 읽음
        if (this.pend.has(id)) for (const x of this.ids) this.pend.add(x);
        if (this.dtop) { const h = (this.drec.H.get(id) || 1) + 1; if (h > this.dtop.h) this.dtop.h = h; }  // 의존 사슬 높이(부분 길의 스택 깊이 안전 판단)
        return this.memo.get(id);
      }
      if (this.busy.has(id)) { this.cyc++; return new FErr("#REF!"); }
      if (this.kept(sh, k)) {  // 저장된 값 그대로(수동 계산에서 고치지 않은 수식 · 시트 계산의 다른 탭) - 넘친 범위 크기는 넘친 칸(sp)에서
        const sv = sh.cells[k].v, v = sv === undefined || sv === null ? null : typeof sv === "string" && ERRS.includes(sv) ? new FErr(sv) : sv;
        const dyn = this.isDyn(sh.cells[k]), soft = this.isSoft(sh.cells[k]);
        if (dyn || soft) {  // INDEX · XLOOKUP 은 넘친 칸이 있을 때만
          const p = parseRef(k); let h = 1, w = 1, n = 0;
          for (const [kk, x] of Object.entries(sh.cells)) if (x && typeof x === "object" && x.sp === k) { const q = parseRef(kk); if (q) { n++; h = Math.max(h, q[0] - p[0] + 1); w = Math.max(w, q[1] - p[1] + 1); } }
          if (dyn || n) this.extent.set(id, [h, w]);
        }
        this.memo.set(id, v); this.trail.push(id); return v;
      }
      this.busy.add(id); this.at.push(parseRef(k)); this.ids.push(id);
      let fr = null; if (this.drec) { fr = { a: [], d: null, w: false, m: 0, h: 1, rv: false }; this.dfr.push(fr); this.dtop = fr; }
      const f = sh.cells[k].f; let v;
      try {
        let a; try { a = parseC(f.replace(/^=/, "")); } catch (e) { if (e instanceof RangeError) this.odd++; a = ["err", e instanceof FErr ? e.code : "#NAME?"]; }  // 구문 트리 - 수식 글 기억(parseC · 계산 사이에 남는다)
        v = this.ev(a, sh);
        if (this.isDyn(sh.cells[k])) {
          if (isMulti(v)) v = this.spillOut(sh, k, v);
          if (!(v instanceof FErr) && !this.extent.has(id)) this.extent.set(id, [1, 1]);
        } else if (isMulti(v) && this.isSoft(sh.cells[k])) v = this.spillOut(sh, k, v);  // INDEX · XLOOKUP 결과가 배열 - 넘친다(한 값이면 보통 수식 그대로)
        if (v instanceof Lam) v = new FErr("#CALC!");  // 칸 값이 함수 - 엑셀도 #CALC!
        if (v instanceof Rng) v = v.vals.length === 1 ? v.vals[0] : new FErr("#VALUE!");
        if (v == null) v = 0;
        if (!(v instanceof FErr)) v = fix(v);
      } catch (e) {
        if (e instanceof RangeError) this.odd++;  // 스택 넘침 - 어느 칸이 #VALUE! 가 되는지가 계산 순서에 기댄다(남기지 않는다)
        v = e instanceof FErr ? e : new FErr("#VALUE!");
      }
      this.busy.delete(id); this.at.pop(); this.ids.pop(); this.memo.set(id, v); this.trail.push(id);
      if (fr) { this.dfr.pop(); this.dtop = this.dfr.length ? this.dfr[this.dfr.length - 1] : null; this.drec.H.set(id, fr.h); if (this.dtop && fr.h + 1 > this.dtop.h) this.dtop.h = fr.h + 1; this.drec.put(id, fr); }
      if (!this.busy.size) this.skip.clear();  // 맨 바깥 칸을 다 계산했다 - 순환으로 미뤘던 미리 계산을 다시 해 볼 수 있다
      return v;
    }
    dim(s) {
      if (this.dtop) (this.dtop.d || (this.dtop.d = [])).push(s.id);  // 탭 크기에 기댄다(크기가 바뀌면 다시 계산)
      if (!this.dims.has(s.id)) { let rr = 0, cc = 0; for (const k of Object.keys(s.cells || {})) { const p = parseRef(k); if (p) { rr = Math.max(rr, p[0] + 1); cc = Math.max(cc, p[1] + 1); } } this.dims.set(s.id, [rr, cc]); }
      return this.dims.get(s.id);
    }
    bounds(n, s) {
      let [r1, c1, r2, c2] = [n[2], n[3], n[4], n[5]];
      if (r2 < 0 || c2 < 0) { const [rr, cc] = this.dim(s); if (r2 < 0) r2 = Math.max(rr - 1, r1); if (c2 < 0) c2 = Math.max(cc - 1, c1); }
      return [r1, c1, r2, c2];
    }
    rng(n, sh) {
      const s = this.sheet(n[1], sh); if (!s) throw new FErr("#REF!");
      const [r1, c1, r2, c2] = this.bounds(n, s), rows = [], f = this.dtop;
      if (f) { if (!f.m) { const x = this.drec.sx(s.id), R2 = n[4] < 0 ? INF : r2, C2 = n[5] < 0 ? INF : c2; f.a.push(-1, x, r1, c1, R2, C2, -2, x, R2, C2); } f.m++; }  // 사각형 하나로 적고 안쪽 칸별 기록은 끈다(빈 칸 넘침 의존은 오른쪽 아래 모서리 하나로 - q)
      try { for (let r = r1; r <= r2; r++) { const row = []; for (let c = c1; c <= c2; c++) row.push(this.value(s, r, c)); rows.push(row); } } finally { if (f) f.m--; }
      return new Rng(rows);
    }
    ev(n, sh) {
      switch (n[0]) {
        case "lit": return n[1];
        case "err": throw new FErr(n[1]);
        case "arr": return n[1];  // 계산된 배열을 범위처럼(GROUPBY 집계 - 빈 칸·글은 건너뜀)
        case "ref": { const s = this.sheet(n[1], sh); if (!s) throw new FErr("#REF!"); const v = this.value(s, n[2], n[3]); if (v instanceof FErr) throw v; return v; }
        case "range": return this.rng(n, sh);
        case "spill": {  // H2# - 그 칸의 동적 배열이 넘친 범위 전체
          const s = this.sheet(n[1], sh); if (!s) throw new FErr("#REF!");
          const key = colName(n[3]) + (n[2] + 1), raw = (s.cells || {})[key];
          this.note(s, n[2], n[3]);  // 기준 칸(value 를 거치지 않는다)
          if (raw && typeof raw === "object" && raw.f) this.cell(s, key);
          const [h, w] = this.extent.get(s.id + "!" + key) || [0, 0]; if (!h) throw new FErr("#REF!");
          return this.rng(["range", n[1], n[2], n[3], n[2] + h - 1, n[3] + w - 1], sh);
        }
        case "sref": return this.ev(this.sref(n, sh), sh);  // 표 구조적 참조 → 셀·범위
        case "span": return this.ev(this.refnode(n, sh), sh);  // A1:INDEX(…) - 두 참조를 감싸는 범위
        case "name": {
          for (let i = this.scope.length - 1; i >= 0; i--) if (this.scope[i].has(n[1])) { const v = this.scope[i].get(n[1]); if (v instanceof FErr) throw v; return v; }
          const node = this.named(n[1], sh); if (!node) throw new FErr("#NAME?");  // 이름 정의(매출 = 데이터!$B$2:$B$5 · 세율 = 0.1)
          if (this.naming.has(n[1])) throw new FErr("#REF!");  // 이름이 자기를 부른다
          this.naming.add(n[1]); try { return this.ev(node, sh); } finally { this.naming.delete(n[1]); }
        }
        case "neg": { const x = this.ev(n[1], sh); return isMulti(x) ? amap((v) => -toNum(v), x) : -toNum(this.sc(x)); }
        case "pct": return toNum(this.sc(this.ev(n[1], sh))) / 100;
        case "bin": {
          const ra = this.ev(n[2], sh), rb = this.ev(n[3], sh);
          if (isMulti(ra) || isMulti(rb)) return azip((x, y) => this.binop(n[1], x, y), ra, rb);
          return this.binop(n[1], this.sc(ra), this.sc(rb));
        }
        case "fn": {
          const fn = FUNCS[n[1]];
          if (!fn) {
            const lam = this.lamOf(n[1], sh);
            if (lam) return this.call(lam, n[2].map((a) => cellv(() => this.ev(a, sh))), sh);  // LET 이름·이름 정의에 담긴 LAMBDA - f(1, 2)
            if (API.vba && API.vba.has(n[1])) return this.udf(n[1], n[2], sh);  // VBA 사용자 함수(vba.js - 화면이 setVba 로 넣는다)
            throw new FErr("#NAME?");
          }
          if (SCALAR.has(n[1])) {  // 한 칸 함수에 배열이 오면 칸마다
            const vals = n[2].map((a) => (a[0] !== "lit" ? cellv(() => this.ev(a, sh)) : a[1]));
            if (vals.some(isMulti)) {
              const big = vals.filter((v) => v instanceof Rng).sort((a, b) => b.vals.length - a.vals.length)[0], h = big.rows.length, w = big.rows[0].length;
              const pick = (v, i, j) => (v instanceof Rng ? v.rows[v.rows.length > 1 ? i : 0][v.rows[0].length > 1 ? j : 0] : v);
              return new Rng(Array.from({ length: h }, (_, i) => Array.from({ length: w }, (_, j) => cellv(() => fn(this, vals.map((v) => ["lit", pick(v, i, j)]), sh)))));
            }
          }
          return fn(this, n[2], sh);
        }
      }
      throw new FErr("#VALUE!");
    }
    binop(op, a, b) {
      if (a instanceof FErr) throw a; if (b instanceof FErr) throw b;
      switch (op) {
        case "+": return toNum(a) + toNum(b);
        case "-": return toNum(a) - toNum(b);
        case "*": return toNum(a) * toNum(b);
        case "/": { const d = toNum(b); if (d === 0) throw new FErr("#DIV/0!"); return toNum(a) / d; }
        case "^": { const r = Math.pow(toNum(a), toNum(b)); if (!isFinite(r) || Number.isNaN(r)) throw new FErr("#NUM!"); return r; }
        case "&": return toStr(a) + toStr(b);
      }
      return compare(a, b, op);
    }
    sc(v) {
      if (v instanceof FErr) throw v;
      if (v instanceof Rng) { if (v.vals.length !== 1) throw new FErr("#VALUE!"); const x = v.vals[0]; if (x instanceof FErr) throw x; return x; }
      return v;
    }
    one(A, i, sh, d) { return i >= A.length ? d : this.sc(this.ev(A[i], sh)); }
    nums(A, sh, mode = "") {
      const out = [];
      for (const a0 of A) {
        const a = this.refish(a0, sh), isRef = a[0] === "ref" || a[0] === "range" || a[0] === "arr", v = this.ev(a, sh);
        for (const x of v instanceof Rng ? v.vals : [v]) {
          if (x instanceof FErr) { if (mode === "count" || mode === "counta" || mode === "blank") { if (mode === "counta") out.push(x); continue; } throw x; }
          if (mode === "blank") { if (x == null || x === "") out.push(x); }
          else if (isRef) { if (isNum(x)) out.push(x); else if (mode === "counta" && x != null && x !== "") out.push(x); }
          else if (mode === "counta") { if (x != null) out.push(x); }
          else if (mode === "count") { if (isNum(x) || typeof x === "boolean" || (typeof x === "string" && parseNumberText(x) !== null)) out.push(x); }
          else out.push(toNum(x));
        }
      }
      return out;
    }
    area(a, sh) { const v = this.ev(a, sh); return v instanceof Rng ? v : new Rng([[v]]); }
    /** 참조를 돌려주는 함수(INDEX · OFFSET · INDIRECT · CHOOSE · A1:INDEX(…))면 그 참조 노드 - SUM 등이 범위처럼(글·논리는 건너뜀) 보게. 아니면 그대로 */
    refish(n, sh) {
      n = this.deref(n, sh);
      if ((n[0] === "fn" && REFFN.has(n[1])) || n[0] === "span") { try { return this.refnode(n, sh); } catch (e) { if (!(e instanceof FErr)) throw e; } }
      return n;
    }
    refnode(n, sh) {
      n = this.deref(n, sh);
      if (n[0] === "ref" || n[0] === "range") return n;
      if (n[0] === "sref") return this.sref(n, sh);
      if (n[0] === "fn" && n[1] === "INDIRECT") {
        const A = n[2], txt = toStr(this.one(A, 0, sh)).trim(), a1 = A.length > 1 ? toBool(this.one(A, 1, sh)) : true;
        let node;
        if (!a1) node = r1c1(txt, this.at.length ? this.at[this.at.length - 1] : [0, 0]);
        else { try { node = parseC(txt); } catch (e) { if (e instanceof RangeError) this.odd++; throw new FErr("#REF!"); } }
        if (node && node[0] === "name") { const d = this.deref(node, sh); if (d !== node && (d[0] === "ref" || d[0] === "range")) node = d; }  // 이름 정의 INDIRECT("매출")
        if (!node || (node[0] !== "ref" && node[0] !== "range") || pastLim(node)) throw new FErr("#REF!");
        return node;
      }
      if (n[0] === "fn" && n[1] === "INDEX") {  // INDEX(범위, 행, 열) - 참조 꼴(A1:INDEX(…) · SUM(INDEX(…, 0, 2)))
        const base = this.refnode(n[2][0], sh), s = this.sheet(base[1], sh) || sh;
        const [r1, c1, r2, c2] = base[0] === "range" ? this.bounds(base, s) : [base[2], base[3], base[2], base[3]];
        const [a, b, e, f] = indexBox(r2 - r1 + 1, c2 - c1 + 1, n[2], this, sh);
        return a === e && b === f ? ["ref", base[1], r1 + a, c1 + b] : ["range", base[1], r1 + a, c1 + b, r1 + e, c1 + f];
      }
      if (n[0] === "fn" && n[1] === "CHOOSE") { const i = n0(this, n[2], sh, 0); if (i < 1 || i >= n[2].length) throw new FErr("#VALUE!"); return this.refnode(n[2][i], sh); }
      if (n[0] === "span") {  // 두 참조를 감싸는 범위 - 같은 탭이어야
        const a = this.refnode(n[1], sh), b = this.refnode(n[2], sh), sa = this.sheet(a[1], sh), sb = this.sheet(b[1], sh);
        if (!sa || sa !== sb) throw new FErr("#REF!");
        const box = (x) => (x[0] === "range" ? this.bounds(x, sa) : [x[2], x[3], x[2], x[3]]), p = box(a), q = box(b);
        return ["range", a[1], Math.min(p[0], q[0]), Math.min(p[1], q[1]), Math.max(p[2], q[2]), Math.max(p[3], q[3])];
      }
      if (n[0] === "fn" && n[1] === "OFFSET") {
        const A = n[2], base = this.refnode(A[0], sh), dr = Math.trunc(toNum(this.one(A, 1, sh, 0))), dc = Math.trunc(toNum(this.one(A, 2, sh, 0))), s = this.sheet(base[1], sh) || sh;
        let r1 = base[2], c1 = base[3], h = 1, w = 1;
        if (base[0] === "range") { const b = this.bounds(base, s); [r1, c1] = b; h = b[2] - b[0] + 1; w = b[3] - b[1] + 1; }
        if (A.length > 3 && !(A[3][0] === "lit" && A[3][1] == null)) h = Math.trunc(toNum(this.one(A, 3, sh)));
        if (A.length > 4 && !(A[4][0] === "lit" && A[4][1] == null)) w = Math.trunc(toNum(this.one(A, 4, sh)));
        r1 += dr; c1 += dc;
        if (r1 < 0 || c1 < 0 || h < 1 || w < 1 || r1 + h > 1048576 || c1 + w > 16384) throw new FErr("#REF!");
        return h === 1 && w === 1 ? ["ref", base[1], r1, c1] : ["range", base[1], r1, c1, r1 + h - 1, c1 + w - 1];
      }
      throw new FErr("#REF!");
    }
  }

  // ---------------------------------------------------------------- 조회 - MATCH · VLOOKUP · HLOOKUP · LOOKUP · XMATCH · XLOOKUP 이 같이 쓴다(sheet_calc.py 와 같은 규칙)
  /** 참조 노드가 시트 한계(1,048,576행 · 16,384열)를 넘는가 - INDIRECT("A20000000") · INDIRECT("R1C40000",FALSE) = #REF!(엑셀 · sheet_calc.py _past_lim 과 같다). 열 전체 · 행 전체의 없는 쪽(< 0)은 넘지 않음 */
  const pastLim = (n) => n[2] >= 1048576 || n[3] >= 16384 || (n[0] === "range" && (n[4] >= 1048576 || n[5] >= 16384));
  const REFFN = new Set(["INDEX", "OFFSET", "INDIRECT", "CHOOSE"]);  // 참조를 돌려줄 수 있는 함수
  /** 찾는 값과 비교할 수 있는 칸 - 빈 칸 · 오류 · 형(숫자 / 글 / 논리)이 다른 칸은 건너뛴다 */
  const same = (v, look) => v != null && !(v instanceof FErr) && rank(v) === rank(look);
  /** 정확히 같은 값 찾기 - 글은 대소문자 무시, wild 면 ? * ~ 와일드카드(글끼리만) */
  function exactOk(look, wild) {
    if (wild && typeof look === "string" && hasWild(look)) { const rx = wildRx(look); return (v) => typeof v === "string" && rx.test(v); }
    return (v) => same(v, look) && compare(v, look, "=");
  }
  /** 근사 일치 이진 탐색(엑셀 MATCH 1 · -1 · VLOOKUP TRUE · LOOKUP · XMATCH 2/-2) - 정렬돼 있다고 보고 반씩 좁힌다.
   *  오름차순이면 찾는 값 이하 중 마지막, desc(내림차순)이면 이상 중 마지막 - 같은 값이 여럿이면 마지막 칸. 없으면 -1.
   *  형이 다른 칸(빈 칸·오류·글/숫자)은 가운데서 아래로(없으면 위로) 건너뛴다 - 정렬되지 않은 자료에서는 엑셀처럼 뜻밖의 칸이 나올 수 있다 */
  function bsearch(look, vals, desc, stop, strict) {  // stop = 같은 값을 만나면 거기서(XMATCH 이진) · strict = 내림차순에서 찾는 값보다 큰 것만(MATCH -1)
    let lo = 0, hi = vals.length - 1, best = -1;
    while (lo <= hi) {
      const mid = (lo + hi) >> 1; let m = mid;
      while (m <= hi && !same(vals[m], look)) m++;
      if (m > hi) { m = mid - 1; while (m >= lo && !same(vals[m], look)) m--; if (m < lo) break; }
      if (stop && compare(vals[m], look, "=")) return m;
      if (compare(vals[m], look, desc ? (strict ? ">" : ">=") : "<=")) { best = m; lo = m + 1; } else hi = m - 1;
    }
    return best;
  }
  /** MATCH · VLOOKUP 위치(0 부터) - mode 0 정확(와일드카드) · 1 오름차순 근사(이하 중 가장 큰 - 같은 값이 여럿이면 마지막) ·
   *  -1 내림차순 근사(이상 중 가장 작은 - 같은 값이 여럿이면 첫 칸, 엑셀 실측). 빈 칸을 찾으면 #N/A */
  function matchPos(look, vals, mode) {
    if (look == null) throw new FErr("#N/A");
    if (mode === 0) { const ok = exactOk(look, true); for (let i = 0; i < vals.length; i++) if (ok(vals[i])) return i; throw new FErr("#N/A"); }
    if (mode < 0) {  // 찾는 값보다 큰 것 중 마지막 → 그다음 비교할 수 있는 칸이 같은 값이면 그 칸
      const p = bsearch(look, vals, true, false, true); let j = p + 1;
      while (j < vals.length && !same(vals[j], look)) j++;
      if (j < vals.length && compare(vals[j], look, "=")) return j;
      if (p < 0) throw new FErr("#N/A");
      return p;
    }
    const i = bsearch(look, vals, false); if (i < 0) throw new FErr("#N/A");
    return i;
  }
  /** XMATCH · XLOOKUP 찾기 → 위치(0 부터) 또는 -1. mode 0 정확 · -1 정확 또는 다음 작은 값 · 1 정확 또는 다음 큰 값 · 2 와일드카드
   *  search 1 처음부터 · -1 끝부터 · 2 이진(오름차순) · -2 이진(내림차순). 다음 작은/큰 값이 여럿이면 찾는 순서로 처음 것 */
  function xfind(look, vals, mode, search) {
    if (![0, -1, 1, 2].includes(mode) || ![1, -1, 2, -2].includes(search)) throw new FErr("#VALUE!");
    if (look == null) return -1;
    if (Math.abs(search) === 2) {
      if (mode === 2) throw new FErr("#VALUE!");  // 와일드카드는 이진 탐색과 함께 쓸 수 없다
      const desc = search < 0, i = bsearch(look, vals, desc, true);  // 가운데 칸이 같은 값이면 거기서 멈춘다(엑셀 실측 - 같은 값이 여럿이어도 처음·마지막이 아닐 수 있다)
      if (i >= 0 && compare(vals[i], look, "=")) return i;
      if (mode === 0) return -1;
      if ((mode === -1) !== desc) return i;  // 오름차순의 다음 작은 값 · 내림차순의 다음 큰 값 = 찾은 자리
      for (let j = i + 1; j < vals.length; j++) if (same(vals[j], look)) return j;  // 그다음 비교할 수 있는 칸
      return -1;
    }
    const idx = vals.map((_, i) => i); if (search < 0) idx.reverse();
    const ok = exactOk(look, mode === 2), hit = idx.find((i) => ok(vals[i]));
    if (hit !== undefined) return hit;
    if (mode !== 1 && mode !== -1) return -1;
    let best = -1;
    for (const i of idx) if (same(vals[i], look) && compare(vals[i], look, mode === 1 ? ">" : "<") && (best < 0 || compare(vals[i], vals[best], mode === 1 ? "<" : ">"))) best = i;
    return best;
  }
  /** INDEX 고르기 - h×w 영역에서 행 · 열(0 또는 생략 = 그 줄 전체) → [r1, c1, r2, c2](영역 안, 0 부터). 한 행 영역에 수 하나면 열 위치.
   *  음수 #VALUE! · 영역 밖 #REF! · 영역 번호(넷째 인수)는 1 만(여러 영역 (A1:B2,D1:E2) 은 아직 없다) */
  function indexBox(h, w, A, c, sh) {
    const num = (i) => (i < A.length && !(A[i][0] === "lit" && A[i][1] == null) ? Math.trunc(toNum(c.one(A, i, sh))) : 0);
    let r = num(1), k = num(2);
    if (A.length > 3 && (num(3) || 1) !== 1) throw new FErr("#REF!");
    if (A.length <= 2 && h === 1) { k = r; r = 0; }
    if (r < 0 || k < 0) throw new FErr("#VALUE!");
    if (r > h || k > w) throw new FErr("#REF!");
    return [r ? r - 1 : 0, k ? k - 1 : 0, r ? r - 1 : h - 1, k ? k - 1 : w - 1];
  }
  /** R1C1 주소 글(INDIRECT(…, FALSE)) → 참조 노드. R2C3 절대 · R[-1]C[2] 상대(at = 계산하는 칸) · 'Sheet 2'!R1C1:R2C2 · 못 읽으면 null */
  function r1c1(s, at) {
    const m = /^(?:('(?:[^']|'')+'|[^!:]+)!)?R(\[-?\d+\]|\d+)?C(\[-?\d+\]|\d+)?(?::R(\[-?\d+\]|\d+)?C(\[-?\d+\]|\d+)?)?$/i.exec(String(s).trim());
    if (!m) return null;
    const tab = m[1] ? m[1].replace(/^'|'$/g, "").replace(/''/g, "'") : null;
    const one = (x, base) => (x == null ? base : x[0] === "[" ? base + +x.slice(1, -1) : +x - 1);
    const r1 = one(m[2], at[0]), c1 = one(m[3], at[1]);
    if (r1 < 0 || c1 < 0) return null;
    if (m[0].indexOf(":") < 0) return ["ref", tab, r1, c1];
    const r2 = one(m[4], at[0]), c2 = one(m[5], at[1]);
    if (r2 < 0 || c2 < 0) return null;
    return ["range", tab, Math.min(r1, r2), Math.min(c1, c2), Math.max(r1, r2), Math.max(c1, c2)];
  }
  /** ADDRESS 의 탭 이름 - 글자·숫자·밑줄·점이 아닌 것이 있거나 숫자로 시작하면 작은따옴표로 감싼다 */
  const plainTab = (t) => /^[\p{L}_][\p{L}\p{N}_.]*$/u.test(t) && !/^[A-Za-z]{1,3}\d+$/.test(t) && !/^[Rr]\d*[Cc]\d*$/.test(t);
  /** 통합 문서 이름이 붙은 [Book1]Sheet1 은 탭 이름 부분만 보고 감싸지 않는다(엑셀 실측) */
  const tabRef = (t) => { const m = /^\[[^\]]+\](.*)$/.exec(t); return plainTab(m ? m[1] : t) ? t : "'" + t.replace(/'/g, "''") + "'"; };
  const raise = (v) => { if (v instanceof FErr) throw v; return v; };
  function ifAgg(kind) {
    return (c, A, sh) => {
      const multi = kind.endsWith("S"), cnt = kind.startsWith("COUNT");
      const sumR = multi ? (cnt ? null : c.area(A[0], sh)) : (A.length > 2 && !cnt ? c.area(A[2], sh) : null);
      const pairs = multi ? (cnt ? A : A.slice(1)) : A.slice(0, 2), conds = [];
      for (let i = 0; i + 1 < pairs.length; i += 2) {
        const r = c.area(pairs[i], sh);
        if ((kind === "MAXIFS" || kind === "MINIFS") && (r.rows.length !== sumR.rows.length || r.rows[0].length !== sumR.rows[0].length)) throw new FErr("#VALUE!");  // 범위 모양이 다르면(엑셀 실측)
        conds.push([r.vals, criteria(c.one(pairs, i + 1, sh))]);
      }
      const n = conds.length ? conds[0][0].length : 0, hits = [];
      for (let j = 0; j < n; j++) if (conds.every(([vals, ok]) => j < vals.length && ok(vals[j]))) hits.push(j);
      if (cnt) return hits.length;
      const src = sumR ? sumR.vals : conds[0][0], xs = hits.filter((j) => j < src.length && isNum(src[j])).map((j) => src[j]);
      if (kind.startsWith("AVERAGE")) { if (!xs.length) throw new FErr("#DIV/0!"); return xs.reduce((s, x) => s + x, 0) / xs.length; }
      if (kind === "MAXIFS") return xs.length ? Math.max(...xs) : 0;  // 맞는 것이 없으면 0(엑셀과 같게)
      if (kind === "MINIFS") return xs.length ? Math.min(...xs) : 0;
      return xs.reduce((s, x) => s + x, 0);
    };
  }
  function lookup(horiz) {
    return (c, A, sh) => {
      const look = c.one(A, 0, sh), tbl = c.area(A[1], sh), idx = Math.trunc(toNum(c.one(A, 2, sh)));
      const approx = A.length > 3 ? toBool(c.one(A, 3, sh, true)) : true;
      const rows = horiz ? tbl.rows[0].map((_, j) => tbl.rows.map((r) => r[j])) : tbl.rows;
      if (idx < 1) throw new FErr("#VALUE!");  // 열(행) 번호 1 미만 #VALUE! · 표 너비 밖 #REF!
      if (idx > (rows[0] ? rows[0].length : 0)) throw new FErr("#REF!");
      return raise(rows[matchPos(look, rows.map((r) => r[0]), approx ? 1 : 0)][idx - 1]);
    };
  }
  function rowCol(which) {
    const f = (c, A, sh) => {
      if (!A.length) { const at = c.at.length ? c.at[c.at.length - 1] : [0, 0]; return at[which] + 1; }
      const n = c.deref(A[0], sh);
      if (n[0] === "ref") return n[2 + which] + 1;
      if (n[0] === "range") {
        const s = c.sheet(n[1], sh) || sh, [r1, c1, r2, c2] = c.bounds(n, s);
        if (which === 0) return r2 > r1 ? new Rng(Array.from({ length: r2 - r1 + 1 }, (_, i) => [r1 + i + 1])) : r1 + 1;
        return c2 > c1 ? new Rng([Array.from({ length: c2 - c1 + 1 }, (_, i) => c1 + i + 1)]) : c1 + 1;
      }
      if ((n[0] === "fn" && REFFN.has(n[1])) || n[0] === "span" || n[0] === "sref") return f(c, [c.refnode(n, sh)], sh);
      throw new FErr("#VALUE!");
    };
    return f;
  }
  const isF = (test) => (c, A, sh) => { let v; try { v = c.one(A, 0, sh); } catch (e) { if (e instanceof FErr) return test(e); throw e; } return test(v); };
  const t1 = (f) => (c, A, sh) => f(toStr(c.one(A, 0, sh)));
  const findF = (ci) => (c, A, sh) => {
    const what = toStr(c.one(A, 0, sh)), s = toStr(c.one(A, 1, sh)), st = A.length > 2 ? Math.trunc(toNum(c.one(A, 2, sh))) : 1;
    if (st < 1 || st > s.length + 1) throw new FErr("#VALUE!");  // 시작이 1 미만이거나 글 길이+1 보다 크면(엑셀 실측)
    if (ci) {
      const rx = wildRx(what, false), m = rx.exec(s.slice(st - 1));
      if (!m) throw new FErr("#VALUE!"); return m.index + st;
    }
    const i = s.indexOf(what, st - 1); if (i < 0) throw new FErr("#VALUE!"); return i + 1;
  };
  function concatF(c, A, sh) { return A.map((a) => { const v = c.ev(a, sh); return v instanceof Rng ? v.vals.map(toStr).join("") : toStr(v); }).join(""); }
  /** 표시 형식 - 공용 엔진(nexa-numfmt.js · 파이썬 numfmt.py 와 같은 규칙). TEXT 함수와 화면 표시가 같은 것을 쓴다 */
  const formatValue = (v, fmt) => NF.text(v, fmt);
  const modF = (a, b) => { if (b === 0) throw new FErr("#DIV/0!"); return a - b * Math.floor(a / b); };
  const n0 = (c, A, sh, i, d) => Math.trunc(toNum(c.one(A, i, sh, d)));
  // SUBTOTAL(함수 번호, 참조1, …) - Excel 규칙(sheet_calc.py _subtotal 과 같다): 1~11 · 101~111(AVERAGE COUNT COUNTA MAX MIN PRODUCT STDEV STDEVP SUM VAR VARP)
  // 필터로 가린 행(탭 filter.rows)은 언제나 빼고, 101~111 은 손으로 숨긴 행(hiddenRows - 그룹 접기 포함)도 뺀다. 숨긴 열은 빼지 않는다. 참조 안의 다른 SUBTOTAL 칸은 건너뛴다(중첩 합계 방지)
  const SUBTOTAL_FN = { 1: "AVERAGE", 2: "COUNT", 3: "COUNTA", 4: "MAX", 5: "MIN", 6: "PRODUCT", 7: "STDEV.S", 8: "STDEV.P", 9: "SUM", 10: "VAR.S", 11: "VAR.P" };
  const rowSetOf = (list) => new Set((Array.isArray(list) ? list : []).map((x) => String(x)));
  function subtotal(c, A, sh) {
    const k = n0(c, A, sh, 0), fn = (k >= 1 && k <= 11) || (k >= 101 && k <= 111) ? SUBTOTAL_FN[k % 100] : null;
    if (!fn || A.length < 2) throw new FErr("#VALUE!");
    for (let i = 1; i < A.length; i++) {  // 참조 인수가 OFFSET 이면 행·열·높이·너비를 한 번만 계산해 넣는다 - 배열이면 원소마다 참조를 따로(참조 배열 - sheet_calc.py _subtotal 과 같다)
      const n = c.deref(A[i], sh);
      if (n[0] !== "fn" || n[1] !== "OFFSET" || n[2].length < 2) continue;
      const B = n[2].slice(), arr = new Map();
      for (let j = 1; j < Math.min(B.length, 5); j++) {
        if (B[j][0] === "lit") continue;
        const v = c.ev(B[j], sh);
        B[j] = ["lit", v];
        if (v instanceof Rng && v.vals.length > 1) arr.set(j, v);
      }
      A = A.slice(); A[i] = ["fn", "OFFSET", B];
      if (arr.size) return subtotalEach(c, A, i, arr, sh);
    }
    const args = A.slice(1).map((a0) => {
      let a = c.refish(a0, sh); if (a[0] === "sref") a = c.refnode(a, sh);
      if (a[0] !== "ref" && a[0] !== "range") return a0;
      const s = c.sheet(a[1], sh); if (!s) throw new FErr("#REF!");
      const [r1, c1, r2, c2] = a[0] === "ref" ? [a[2], a[3], a[2], a[3]] : c.bounds(a, s);
      const hid = rowSetOf(s.filter && s.filter.rows); if (k > 100) for (const x of rowSetOf(s.hiddenRows)) hid.add(x);
      const rows = [], cells = s.cells || {}, full = a[0] === "range";
      c.noteBox(s, r1, c1, full && a[4] < 0 ? INF : r2, full && a[5] < 0 ? INF : c2);  // 범위 하나로 적고(숨긴 행 · 필터는 구조 서명) 칸별 기록은 끈다
      c.quiet(() => {
        for (let r = r1; r <= r2; r++) {
          if (hid.has(String(r + 1))) continue;
          for (let cc = c1; cc <= c2; cc++) { const raw = cells[colName(cc) + (r + 1)]; if (raw && typeof raw === "object" && raw.f && /\b(?:SUBTOTAL|AGGREGATE)\s*\(/i.test(raw.f)) continue; rows.push([c.value(s, r, cc)]); }
        }
      });
      return ["arr", new Rng(rows.length ? rows : [[null]])];
    });
    return FUNCS[fn](c, args, sh);
  }
  // SUBTOTAL(103, OFFSET(Q11:Q454, ROW(…)-MIN(ROW(…)), 0, 1)) - OFFSET 의 행·열·높이·너비 가운데 배열인 것(arr 인수 자리 → Rng)의 원소마다
  // OFFSET 참조를 따로 만들어 SUBTOTAL 을 계산한 같은 꼴의 배열(엑셀 참조 배열 - sheet_calc.py _subtotal_each 와 같다). 한 칸·한 줄인 배열은 늘려 쓴다
  function subtotalEach(c, A, i, arr, sh) {
    let big = null;
    for (const v of arr.values()) if (!big || v.vals.length > big.vals.length) big = v;
    const h = big.rows.length, w = big.rows[0].length, B = A[i][2];
    const pick = (v, r, q) => v.rows[v.rows.length > 1 ? r : 0][v.rows[0].length > 1 ? q : 0];
    const el = (r, q) => { const C = B.slice(); for (const [j, v] of arr) C[j] = ["lit", pick(v, r, q)]; const D = A.slice(); D[i] = ["fn", "OFFSET", C]; return subtotal(c, D, sh); };
    return new Rng(Array.from({ length: h }, (_, r) => Array.from({ length: w }, (_, q) => cellv(() => el(r, q)))));
  }
  const FUNCS = {
    SUM: (c, A, sh) => c.nums(A, sh).reduce((s, x) => s + x, 0),
    AVERAGE: (c, A, sh) => { const l = c.nums(A, sh); if (!l.length) throw new FErr("#DIV/0!"); return l.reduce((s, x) => s + x, 0) / l.length; },
    MEDIAN: (c, A, sh) => { const l = c.nums(A, sh).sort((a, b) => a - b); if (!l.length) throw new FErr("#NUM!"); const m = l.length >> 1; return l.length % 2 ? l[m] : (l[m - 1] + l[m]) / 2; },
    PRODUCT: (c, A, sh) => { const l = c.nums(A, sh); return l.length ? l.reduce((p, x) => p * x, 1) : 0; },  // 숫자가 없으면 0(엑셀 실측)
    MIN: (c, A, sh) => { const l = c.nums(A, sh); return l.length ? Math.min(...l) : 0; },
    MAX: (c, A, sh) => { const l = c.nums(A, sh); return l.length ? Math.max(...l) : 0; },
    COUNT: (c, A, sh) => c.nums(A, sh, "count").length, COUNTA: (c, A, sh) => c.nums(A, sh, "counta").length, COUNTBLANK: (c, A, sh) => c.nums(A, sh, "blank").length,
    SUMIF: ifAgg("SUMIF"), SUMIFS: ifAgg("SUMIFS"), COUNTIF: ifAgg("COUNTIF"), COUNTIFS: ifAgg("COUNTIFS"), AVERAGEIF: ifAgg("AVERAGEIF"), AVERAGEIFS: ifAgg("AVERAGEIFS"),
    SUMPRODUCT: (c, A, sh) => {
      const arrs = A.map((a) => c.area(a, sh).vals); if (new Set(arrs.map((x) => x.length)).size > 1) throw new FErr("#VALUE!");
      let t = 0; for (let i = 0; i < (arrs[0] || []).length; i++) t += arrs.reduce((p, x) => p * (isNum(x[i]) ? x[i] : 0), 1); return t;
    },
    ROUND: (c, A, sh) => roundX(toNum(c.one(A, 0, sh)), n0(c, A, sh, 1, 0)), ROUNDUP: (c, A, sh) => roundX(toNum(c.one(A, 0, sh)), n0(c, A, sh, 1, 0), "up"),
    ROUNDDOWN: (c, A, sh) => roundX(toNum(c.one(A, 0, sh)), n0(c, A, sh, 1, 0), "down"),
    INT: (c, A, sh) => Math.floor(toNum(c.one(A, 0, sh))), ABS: (c, A, sh) => Math.abs(toNum(c.one(A, 0, sh))), MOD: (c, A, sh) => modF(toNum(c.one(A, 0, sh)), toNum(c.one(A, 1, sh))),
    IF: (c, A, sh) => {
      if (!A.length) throw new FErr("#VALUE!");
      const cond = c.ev(A[0], sh);
      if (isMulti(cond)) {
        const yes = A.length > 1 ? c.ev(A[1], sh) : true, no = A.length > 2 ? c.ev(A[2], sh) : false;
        const pick = (v, i, j) => (v instanceof Rng ? v.rows[v.rows.length > 1 ? i : 0][v.rows[0].length > 1 ? j : 0] : v);
        return new Rng(cond.rows.map((row, i) => row.map((v, j) => cellv(() => (toBool(v) ? pick(yes, i, j) : pick(no, i, j))))));
      }
      return toBool(c.sc(cond)) ? (A.length > 1 ? c.one(A, 1, sh, true) : true) : (A.length > 2 ? c.one(A, 2, sh, false) : false);
    },
    IFS: (c, A, sh) => { for (let i = 0; i + 1 < A.length; i += 2) if (toBool(c.one(A, i, sh))) return c.one(A, i + 1, sh); throw new FErr("#N/A"); },
    IFERROR: (c, A, sh) => { try { return c.one(A, 0, sh); } catch (e) { if (e instanceof FErr) return A.length > 1 ? c.one(A, 1, sh, "") : ""; throw e; } },
    IFNA: (c, A, sh) => { try { return c.one(A, 0, sh); } catch (e) { if (e instanceof FErr && e.code === "#N/A") return A.length > 1 ? c.one(A, 1, sh, "") : ""; throw e; } },
    SWITCH: (c, A, sh) => { const x = c.one(A, 0, sh); let i = 1; for (; i + 1 < A.length; i += 2) if (compare(x, c.one(A, i, sh), "=")) return c.one(A, i + 1, sh); if (i < A.length) return c.one(A, i, sh); throw new FErr("#N/A"); },
    CHOOSE: (c, A, sh) => { const i = n0(c, A, sh, 0); if (i < 1 || i >= A.length) throw new FErr("#VALUE!"); return c.ev(A[i], sh); },  // 고른 인수 그대로(범위도 - SUM(CHOOSE(2, A1:A3, B1:B3)))
    AND: (c, A, sh) => A.every((_, i) => toBool(c.one(A, i, sh))), OR: (c, A, sh) => A.some((_, i) => toBool(c.one(A, i, sh))), NOT: (c, A, sh) => !toBool(c.one(A, 0, sh)),
    VLOOKUP: lookup(false), HLOOKUP: lookup(true),
    MATCH: (c, A, sh) => {  // 찾는 범위는 한 줄(2차원이면 #N/A) · 방식 생략 = 1(오름차순 근사) · 비운 인수(MATCH(x, r, )) = 0
      const look = c.one(A, 0, sh), a = c.area(A[1], sh), mode = Math.sign(A.length > 2 ? n0(c, A, sh, 2, 1) : 1);
      if (a.rows.length > 1 && a.rows[0].length > 1) throw new FErr("#N/A");
      return matchPos(look, a.vals, mode) + 1;
    },
    INDEX: (c, A, sh) => {  // 행·열 0(또는 생략) = 그 줄 전체(배열) - 참조 꼴(A1:INDEX(…) · SUM(INDEX(…)))은 refnode
      const t = c.area(A[0], sh), [r1, c1, r2, c2] = indexBox(t.rows.length, t.rows[0].length, A, c, sh);
      if (r1 === r2 && c1 === c2) return raise(t.rows[r1][c1]);
      return new Rng(t.rows.slice(r1, r2 + 1).map((row) => row.slice(c1, c2 + 1)));
    },
    LOOKUP: (c, A, sh) => {  // 근사 일치만(이하 중 가장 큰 - 이진 탐색). 벡터 꼴 LOOKUP(값, 찾는 줄, 결과 줄) · 배열 꼴 LOOKUP(값, 표) = 넓으면 첫 행에서 찾아 끝 행, 아니면 첫 열 → 끝 열
      const look = c.one(A, 0, sh), a = c.area(A[1], sh), h = a.rows.length, w = a.rows[0].length, wide = w > h;
      const keys = wide ? a.rows[0] : a.rows.map((r) => r[0]);
      let res;
      if (A.length > 2) { const r = c.area(A[2], sh); res = r.rows.length === 1 ? r.rows[0] : r.rows.map((x) => x[0]); }
      else res = wide ? a.rows[h - 1] : a.rows.map((r) => r[w - 1]);
      if (look == null) throw new FErr("#N/A");
      const i = bsearch(look, keys, false);
      if (i < 0) throw new FErr("#N/A");
      if (i >= res.length && A.length > 2) {  // 결과 줄이 짧으면 같은 방향으로 늘려 읽는다(엑셀 실측 - LOOKUP(2, A1:A10, B1:B5) 가 B6)
        const n = c.refish(A[2], sh), s = n[0] === "ref" || n[0] === "range" ? c.sheet(n[1], sh) : null;
        if (s) {
          const [r1, c1, r2, c2] = n[0] === "range" ? c.bounds(n, s) : [n[2], n[3], n[2], n[3]], down = r2 > r1 || (c2 === c1 && !wide);
          return raise(down ? c.value(s, r1 + i, c1) : c.value(s, r1, c1 + i));
        }
      }
      if (i >= res.length) throw new FErr("#N/A");
      return raise(res[i]);
    },
    XLOOKUP: (c, A, sh) => {  // XLOOKUP(값, 찾는 줄, 돌려줄 범위, [없을 때], [방식 0], [찾는 순서 1]) - 돌려줄 범위가 여러 열(행)이면 그 행(열) 전체
      const look = c.one(A, 0, sh), la = c.area(A[1], sh), ra = c.area(A[2], sh), lh = la.rows.length, lw = la.rows[0].length;
      if (lh > 1 && lw > 1) throw new FErr("#VALUE!");
      const vert = lw === 1 && (lh > 1 || ra.rows.length === 1);
      if (vert ? ra.rows.length !== lh : ra.rows[0].length !== lw) throw new FErr("#VALUE!");
      const i = xfind(look, la.vals, Math.trunc(toNum(opt(c, A, 4, sh, 0))), Math.trunc(toNum(opt(c, A, 5, sh, 1))));
      if (i < 0) { if (A.length > 3 && !(A[3][0] === "lit" && A[3][1] == null)) return c.ev(A[3], sh); throw new FErr("#N/A"); }
      const out = vert ? [ra.rows[i]] : ra.rows.map((r) => [r[i]]);
      return out.length === 1 && out[0].length === 1 ? raise(out[0][0]) : new Rng(out);
    },
    ADDRESS: (c, A, sh) => {  // ADDRESS(행, 열, [1 $A$1 · 2 A$1 · 3 $A1 · 4 A1], [A1 꼴 TRUE / R1C1 FALSE], [탭 이름])
      const r = n0(c, A, sh, 0), k = n0(c, A, sh, 1), abs = Math.trunc(toNum(opt(c, A, 2, sh, 1))), a1 = toBool(opt(c, A, 3, sh, true)), st = opt(c, A, 4, sh, null);
      if (r < 1 || k < 1 || r > 1048576 || k > 16384 || abs < 1 || abs > 4) throw new FErr("#VALUE!");
      const ra = abs === 1 || abs === 2, ca = abs === 1 || abs === 3;
      const s = a1 ? (ca ? "$" : "") + colName(k - 1) + (ra ? "$" : "") + r : "R" + (ra ? r : `[${r}]`) + "C" + (ca ? k : `[${k}]`);
      if (st == null) return s;
      const t = toStr(st);
      return (t ? tabRef(t) : "") + "!" + s;  // 빈 글이어도 ! 를 붙인다(엑셀 실측 - !$C$2)
    },
    RAND: (c) => { c.wild(); return Math.random(); },
    RANDBETWEEN: (c, A, sh) => { c.wild(); const lo = Math.ceil(toNum(c.one(A, 0, sh))), hi = Math.floor(toNum(c.one(A, 1, sh))); if (lo > hi) throw new FErr("#NUM!"); return lo + Math.floor(Math.random() * (hi - lo + 1)); },
    CONCAT: concatF, CONCATENATE: concatF,
    TEXTJOIN: (c, A, sh) => { const dv = c.ev(A[0], sh), ds = (dv instanceof Rng ? dv.vals : [dv]).map(toStr), skip = toBool(c.one(A, 1, sh)), parts = []; for (const a of A.slice(2)) { const v = c.ev(a, sh); for (const x of v instanceof Rng ? v.vals : [v]) { const s = toStr(x); if (s || !skip) parts.push(s); } } return parts.reduce((o, p, i) => (i ? o + ds[(i - 1) % ds.length] + p : p), ""); },  // 구분자 배열이면 돌아가며(엑셀 실측)
    LEFT: (c, A, sh) => toStr(c.one(A, 0, sh)).slice(0, A.length > 1 ? n0(c, A, sh, 1) : 1),
    RIGHT: (c, A, sh) => { const s = toStr(c.one(A, 0, sh)), n = A.length > 1 ? n0(c, A, sh, 1) : 1; return n ? s.slice(-n) : ""; },
    MID: (c, A, sh) => { const s = toStr(c.one(A, 0, sh)), st = n0(c, A, sh, 1), n = n0(c, A, sh, 2); if (st < 1 || n < 0) throw new FErr("#VALUE!"); return s.slice(st - 1, st - 1 + n); },
    LEN: t1((s) => [...s].length), TRIM: t1((s) => s.replace(/^ +| +$/g, "").replace(/ +/g, " ")), UPPER: t1((s) => s.toUpperCase()), LOWER: t1((s) => s.toLowerCase()),
    SUBSTITUTE: (c, A, sh) => {
      const s = toStr(c.one(A, 0, sh)), o = toStr(c.one(A, 1, sh)), nw = toStr(c.one(A, 2, sh));
      if (A.length > 3) { const k = n0(c, A, sh, 3); if (k < 1) throw new FErr("#VALUE!"); let idx = -1; for (let i = 0; i < k; i++) { idx = s.indexOf(o, idx + 1); if (idx < 0) return s; } return s.slice(0, idx) + nw + s.slice(idx + o.length); }
      return o ? s.split(o).join(nw) : s;
    },
    FIND: findF(false), SEARCH: findF(true),
    // VALUE - 빈 칸 참조(null)는 0, 빈 글 ""(상수 · 수식이 낸 "")는 #VALUE! (엑셀 - sheet_calc.py _value 와 같다). 배열이면 칸마다 - 빈 칸은 0
    VALUE: (c, A, sh) => { const v = c.one(A, 0, sh); if (v == null) return 0; if (isNum(v)) return v; const n = parseNumberText(toStr(v)); if (n === null) throw new FErr("#VALUE!"); return n; },
    TEXT: (c, A, sh) => {  // 글 값은 형식의 글 구역(@)으로 · 날짜로 보일 수 없는 값(음수 날짜 등)은 #VALUE!
      const v = c.one(A, 0, sh), f = toStr(c.one(A, 1, sh)); let x; try { x = toNum(v); } catch (e) { return NF.text(toStr(v), f); }
      const r = NF.format(x, f); if (r.bad) throw new FErr("#VALUE!"); return r.text;
    },
    TODAY: (c) => { c.wild(); return serial(new Date(Date.UTC(new Date().getFullYear(), new Date().getMonth(), new Date().getDate()))); },
    NOW: (c) => { c.wild(); const t = new Date(); return serial(new Date(Date.UTC(t.getFullYear(), t.getMonth(), t.getDate()))) + (t.getHours() * 3600 + t.getMinutes() * 60 + t.getSeconds()) / 86400; },
    DATE: (c, A, sh) => { let y = n0(c, A, sh, 0); const m = n0(c, A, sh, 1), d = n0(c, A, sh, 2); if (y < 1900) y += 1900; return serial(addMonths(new Date(Date.UTC(y, 0, 1)), m - 1)) + d - 1; },
    YEAR: (c, A, sh) => dateOf(c.one(A, 0, sh)).getUTCFullYear(), MONTH: (c, A, sh) => dateOf(c.one(A, 0, sh)).getUTCMonth() + 1, DAY: (c, A, sh) => dateOf(c.one(A, 0, sh)).getUTCDate(),
    WEEKDAY: (c, A, sh) => {  // 방식 1 일=1 · 2 월=1 · 3 월=0 · 11~17 월~일=1 · 그 밖 #NUM! · 음수 날짜 #NUM!
      const x = toNum(c.one(A, 0, sh)); if (x < 0) throw new FErr("#NUM!");
      const d = dateOf(x).getUTCDay(), t = Math.trunc(toNum(opt(c, A, 1, sh, 1)));
      if (t === 1) return d + 1;
      if (t === 2) return (d + 6) % 7 + 1;
      if (t === 3) return (d + 6) % 7;
      if (t >= 11 && t <= 17) return (d - (t - 10) % 7 + 7) % 7 + 1;
      throw new FErr("#NUM!");
    },
    EDATE: (c, A, sh) => serial(addMonths(dateOf(posDate(c.one(A, 0, sh))), n0(c, A, sh, 1))),
    EOMONTH: (c, A, sh) => { const d = addMonths(dateOf(posDate(c.one(A, 0, sh))), n0(c, A, sh, 1)); return serial(new Date(Date.UTC(d.getUTCFullYear(), d.getUTCMonth() + 1, 0))); },
    ROW: rowCol(0), COLUMN: rowCol(1),
    ROWS: (c, A, sh) => { const n = c.refish(A[0], sh); if (n[0] === "range" && n[4] < 0) return 1048576 - n[2]; return c.area(n, sh).rows.length; },  // 열 전체 A:A = 1048576
    COLUMNS: (c, A, sh) => { const n = c.refish(A[0], sh); if (n[0] === "range" && n[5] < 0) return 16384 - n[3]; const r = c.area(n, sh); return r.rows.length ? r.rows[0].length : 0; },
    INDIRECT: (c, A, sh) => c.ev(c.refnode(["fn", "INDIRECT", A], sh), sh), OFFSET: (c, A, sh) => c.ev(c.refnode(["fn", "OFFSET", A], sh), sh),
    SUBTOTAL: (c, A, sh) => subtotal(c, A, sh),
    HYPERLINK: (c, A, sh) => {  // 값은 보이는 글 - 주소는 칸마다 links 에 둔다(시트 화면 Ctrl+클릭 이동, link())
      const v = A.length > 1 ? c.one(A, 1, sh) : c.one(A, 0, sh), id = c.ids[c.ids.length - 1];
      if (id) { const u = cellv(() => toStr(c.one(A, 0, sh))); if (!(u instanceof FErr)) c.links.set(id, u); }  // 값은 sheet_calc.py 와 같게 - 주소 오류는 값에 안 미친다
      return v;
    },
    ISBLANK: (c, A, sh) => (A[0] && A[0][0] === "lit" ? A[0][1] == null : isF((v) => v == null || v === "")(c, A, sh)), ISNUMBER: isF((v) => isNum(v)), ISTEXT: isF((v) => typeof v === "string"), ISERROR: isF((v) => v instanceof FErr), ISNA: isF((v) => v instanceof FErr && v.code === "#N/A"),  // ISBLANK - 직접 쓴 "" 는 빈 칸이 아니다(엑셀 실측)
  };
  // ---- 동적 배열 함수
  const opt = (c, A, i, sh, d) => (i >= A.length || (A[i][0] === "lit" && A[i][1] == null) ? d : c.one(A, i, sh));
  const truthy = (x) => { if (x instanceof FErr) throw x; if (x == null || x === "") return false; if (typeof x === "string") throw new FErr("#VALUE!"); return !!toNum(x); };
  const tr = (rows) => rows[0].map((_, j) => rows.map((r) => r[j]));
  /** 정렬 순서 - 숫자 < 글(대소문자 무시) < 논리 < 오류. 빈 칸은 따로 맨 뒤 */
  const skey = (v) => (v instanceof FErr ? [3, v.code] : typeof v === "boolean" ? [2, v ? 1 : 0] : isNum(v) ? [0, v] : [1, String(v).toLowerCase()]);
  function sortRows(rows, keys) {
    return rows.slice().sort((a, b) => {
      for (const [get, desc] of keys) {
        const x = get(a), y = get(b);
        if (x == null || y == null) { if ((x == null) !== (y == null)) return x == null ? 1 : -1; continue; }
        const kx = skey(x), ky = skey(y);
        if (kx[0] !== ky[0] || kx[1] !== ky[1]) return (kx[0] !== ky[0] ? kx[0] - ky[0] : kx[1] < ky[1] ? -1 : 1) * (desc ? -1 : 1);
      }
      return 0;
    });
  }
  const ukey = (v) => JSON.stringify(v instanceof FErr ? ["e", v.code] : typeof v === "boolean" ? ["b", v] : isNum(v) ? ["n", v] : v == null ? ["z"] : ["s", String(v).toLowerCase()]);
  Object.assign(FUNCS, {
    FILTER: (c, A, sh) => {
      const rows = c.area(A[0], sh).rows, inc = c.area(A[1], sh), h = rows.length, w = rows[0].length; let out;
      if (inc.rows.length === h && inc.rows[0].length === 1) out = rows.filter((_, i) => truthy(inc.rows[i][0]));
      else if (inc.rows.length === 1 && inc.rows[0].length === w) { const keep = inc.rows[0].map((x, j) => (truthy(x) ? j : -1)).filter((j) => j >= 0); out = keep.length ? rows.map((r) => keep.map((j) => r[j])) : []; }
      else throw new FErr("#VALUE!");
      if (!out.length) { if (A.length > 2 && !(A[2][0] === "lit" && A[2][1] == null)) return c.ev(A[2], sh); throw new FErr("#CALC!"); }
      return new Rng(out);
    },
    SORT: (c, A, sh) => {
      let rows = c.area(A[0], sh).rows; const idx = Math.trunc(toNum(opt(c, A, 1, sh, 1))), order = toNum(opt(c, A, 2, sh, 1)), byCol = toBool(opt(c, A, 3, sh, false));
      if (byCol) rows = tr(rows);
      if (idx < 1 || idx > rows[0].length || (order !== 1 && order !== -1)) throw new FErr("#VALUE!");
      const out = sortRows(rows, [[(r) => r[idx - 1], order === -1]]);
      return new Rng(byCol ? tr(out) : out);
    },
    SORTBY: (c, A, sh) => {
      const rows = c.area(A[0], sh).rows, h = rows.length, w = rows[0].length, keys = []; let byCol = null;
      for (let i = 1; i < A.length; i += 2) {
        const b = c.area(A[i], sh), order = toNum(opt(c, A, i + 1, sh, 1));
        if (order !== 1 && order !== -1) throw new FErr("#VALUE!");
        const col = (b.rows.length === h && b.rows[0].length === 1 && h > 1) || (h === 1 && w === 1), row = b.rows.length === 1 && b.rows[0].length === w;
        if (!(col || row) || (byCol !== null && byCol !== !col)) throw new FErr("#VALUE!");
        byCol = !col; const vals = byCol ? b.rows[0] : b.rows.map((r) => r[0]); keys.push([(k) => vals[k], order === -1]);
      }
      if (!keys.length) throw new FErr("#VALUE!");
      const base = byCol ? tr(rows) : rows, out = sortRows(base.map((_, i) => i), keys).map((i) => base[i]);
      return new Rng(byCol ? tr(out) : out);
    },
    UNIQUE: (c, A, sh) => {
      const rows = c.area(A[0], sh).rows, byCol = toBool(opt(c, A, 1, sh, false)), once = toBool(opt(c, A, 2, sh, false));
      const base = byCol ? tr(rows) : rows, seen = new Map();
      for (const r of base) { const k = r.map(ukey).join("|"); if (!seen.has(k)) seen.set(k, [r, 0]); seen.get(k)[1]++; }
      const out = [...seen.values()].filter(([, n]) => !once || n === 1).map(([r]) => r);
      if (!out.length) throw new FErr("#CALC!");
      return new Rng(byCol ? tr(out) : out);
    },
    SEQUENCE: (c, A, sh) => {
      const h = Math.trunc(toNum(c.one(A, 0, sh))), w = Math.trunc(toNum(opt(c, A, 1, sh, 1))), st = toNum(opt(c, A, 2, sh, 1)), step = toNum(opt(c, A, 3, sh, 1));
      if (h < 1 || w < 1) throw new FErr("#CALC!");
      if (h * w > 100000) throw new FErr("#NUM!");
      return new Rng(Array.from({ length: h }, (_, i) => Array.from({ length: w }, (_, j) => st + step * (i * w + j))));
    },
    TRANSPOSE: (c, A, sh) => new Rng(tr(c.area(A[0], sh).rows)),
    LET: (c, A, sh) => {  // LET(이름1, 값1, …, 계산)
      if (A.length < 3 || A.length % 2 === 0) throw new FErr("#VALUE!");
      c.scope.push(new Map());
      try {
        for (let i = 0; i + 1 < A.length; i += 2) { if (A[i][0] !== "name") throw new FErr("#NAME?"); c.scope[c.scope.length - 1].set(A[i][1], cellv(() => c.ev(A[i + 1], sh))); }
        return c.ev(A[A.length - 1], sh);
      } finally { c.scope.pop(); }
    },
    DATEDIF: (c, A, sh) => {
      const a = dateOf(c.one(A, 0, sh)), b = dateOf(c.one(A, 1, sh)), u = toStr(c.one(A, 2, sh)).toUpperCase();
      if (a > b) throw new FErr("#NUM!");
      const months = (b.getUTCFullYear() - a.getUTCFullYear()) * 12 + b.getUTCMonth() - a.getUTCMonth() - (b.getUTCDate() < a.getUTCDate() ? 1 : 0), days = (x, y) => Math.round((y - x) / 864e5);
      if (u === "Y") return Math.floor(months / 12);
      if (u === "M") return months;
      if (u === "D") return days(a, b);
      if (u === "YM") return months % 12;
      if (u === "MD") { const d1 = a.getUTCDate(), d2 = b.getUTCDate(); return d2 >= d1 ? d2 - d1 : d2 - d1 + new Date(Date.UTC(b.getUTCFullYear(), b.getUTCMonth(), 0)).getUTCDate(); }  // 앞 달 날 수로 - 음수도 나온다(엑셀 실측 1/31→3/1 = -1)
      if (u === "YD") { const y = a.getUTCFullYear(); let e = new Date(Date.UTC(y, b.getUTCMonth(), b.getUTCDate())); if (e < a) e = new Date(Date.UTC(y + 1, b.getUTCMonth(), b.getUTCDate())); return days(a, e); }  // 끝 날짜의 월·일을 시작 해(지났으면 다음 해)로 옮겨 센다(엑셀 실측)
      throw new FErr("#NUM!");
    },
    NETWORKDAYS: (c, A, sh) => {
      let a = Math.trunc(toNum(c.one(A, 0, sh))), b = Math.trunc(toNum(c.one(A, 1, sh))), sign = 1; const hol = holidays(c, A, 2, sh);
      if (a > b) { [a, b] = [b, a]; sign = -1; }
      let n = 0; for (let d = a; d <= b; d++) if (isWork(d) && !hol.has(d)) n++;
      return sign * n;
    },
    WORKDAY: (c, A, sh) => {
      let d = Math.trunc(toNum(c.one(A, 0, sh))), n = Math.trunc(toNum(c.one(A, 1, sh))); const hol = holidays(c, A, 2, sh), step = n >= 0 ? 1 : -1;
      while (n) { d += step; if (isWork(d) && !hol.has(d)) n -= step; }
      return d;
    },
    XMATCH: (c, A, sh) => {
      const look = c.one(A, 0, sh), a = c.area(A[1], sh);
      if (a.rows.length > 1 && a.rows[0].length > 1) throw new FErr("#VALUE!");
      const i = xfind(look, a.vals, Math.trunc(toNum(opt(c, A, 2, sh, 0))), Math.trunc(toNum(opt(c, A, 3, sh, 1))));
      if (i < 0) throw new FErr("#N/A");
      return i + 1;
    },
  });
  // ---- 배열 모양 함수
  const rowsOf = (c, A, i, sh) => c.area(A[i], sh).rows.map((r) => r.slice());
  const takeDrop = (drop) => (c, A, sh) => {
    const rows = rowsOf(c, A, 0, sh), h = rows.length, w = rows[0].length, r = opt(c, A, 1, sh, null), k = opt(c, A, 2, sh, null);
    const cut = (n, size) => { if (n == null) return [0, size]; n = Math.trunc(toNum(n)); if (drop) return n >= 0 ? [n, size] : [0, size + n]; return n >= 0 ? [0, n] : [size + n, size]; };
    const [r1, r2] = cut(r, h), [c1, c2] = cut(k, w);
    const out = rows.slice(Math.max(r1, 0), Math.max(r2, 0)).map((row) => row.slice(Math.max(c1, 0), Math.max(c2, 0)));
    if (!out.length || !out[0].length) throw new FErr("#CALC!");
    return new Rng(out);
  };
  const chooseRC = (cols) => (c, A, sh) => {
    const rows = rowsOf(c, A, 0, sh), size = cols ? rows[0].length : rows.length, idx = [];
    for (let i = 1; i < A.length; i++) for (const v of c.area(A[i], sh).vals) { const n = Math.trunc(toNum(v)); if (n === 0 || Math.abs(n) > size) throw new FErr("#VALUE!"); idx.push(n > 0 ? n - 1 : size + n); }
    if (!idx.length) throw new FErr("#VALUE!");
    return new Rng(cols ? rows.map((r) => idx.map((j) => r[j])) : idx.map((j) => rows[j]));
  };
  const stack = (horiz) => (c, A, sh) => {
    const parts = A.map((_, i) => rowsOf(c, A, i, sh));
    if (horiz) { const h = Math.max(...parts.map((p) => p.length)); return new Rng(Array.from({ length: h }, (_, i) => [].concat(...parts.map((p) => (i < p.length ? p[i] : Array(p[0].length).fill(new FErr("#N/A"))))))); }
    const w = Math.max(...parts.map((p) => p[0].length));
    return new Rng([].concat(...parts.map((p) => p.map((r) => r.concat(Array(w - r.length).fill(new FErr("#N/A")))))));
  };
  const toLine = (col) => (c, A, sh) => {
    const rows = rowsOf(c, A, 0, sh), ignore = Math.trunc(toNum(opt(c, A, 1, sh, 0))), byCol = toBool(opt(c, A, 2, sh, false));
    let vals = byCol ? [].concat(...rows[0].map((_, j) => rows.map((r) => r[j]))) : [].concat(...rows);
    vals = vals.filter((x) => !(((ignore === 1 || ignore === 3) && x == null) || ((ignore === 2 || ignore === 3) && x instanceof FErr)));
    if (!vals.length) throw new FErr("#CALC!");
    return new Rng(col ? vals.map((x) => [x]) : [vals]);
  };
  Object.assign(FUNCS, {
    TAKE: takeDrop(false), DROP: takeDrop(true), CHOOSECOLS: chooseRC(true), CHOOSEROWS: chooseRC(false), HSTACK: stack(true), VSTACK: stack(false), TOCOL: toLine(true), TOROW: toLine(false),
    TEXTSPLIT: (c, A, sh) => {
      const text = toStr(c.one(A, 0, sh)), cd = toStr(opt(c, A, 1, sh, "")), rd = opt(c, A, 2, sh, null), skip = toBool(opt(c, A, 3, sh, false));
      const pad = A.length > 5 && !(A[5][0] === "lit" && A[5][1] == null) ? opt(c, A, 5, sh, null) : new FErr("#N/A");
      const ci = toNum(opt(c, A, 4, sh, 0)) !== 0, rds = rd == null ? "" : toStr(rd);
      if (!cd && !rds) throw new FErr("#VALUE!");  // 구분자가 모두 비면(엑셀 실측)
      const cut = (s, d) => (ci ? s.split(new RegExp(d.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"), "i")) : s.split(d));  // 4번째 = 1 이면 대소문자 무시
      const lines = rds ? cut(text, rds) : [text];
      let rows = lines.map((ln) => (cd ? cut(ln, cd) : [ln]));
      if (skip) rows = rows.map((r) => r.filter((x) => x !== "")).filter((r) => r.length);
      if (!rows.length) throw new FErr("#CALC!");
      const w = Math.max(...rows.map((r) => r.length));
      return new Rng(rows.map((r) => r.concat(Array(w - r.length).fill(pad))));
    },
  });
  /** 휴일 인수를 기억해도 되는 꼴이면 [탭, 범위 글], 아니면 null - 칸·범위 참조이고 그 탭에 넘칠 수 있는 수식이 하나도 없을 때만(sheet_calc.py _hol_key 와 같다) */
  function holKey(c, n, sh) {
    if (n[0] !== "ref" && n[0] !== "range") return null;
    const s = c.sheet(n[1], sh);
    if (!s || c.anchorList(s).length) return null;
    return [s, (n[0] === "range" ? c.bounds(n, s) : [n[2], n[3], n[2], n[3]]).join(",")];
  }
  /** 휴일 인수 → 날짜 일련번호 집합. 같은 (탭, 범위)는 한 계산기 안에서 한 번만 읽는다 - 낡지 않는 까닭은 sheet_calc.py _holidays 주석.
   *  JS 는 하나 더: 읽는 동안 VBA 사용자 함수가 계산 중인 칸(pend)이 있으면 기억하지 않는다(그 칸에 기대는 칸 표시가 기억 때문에 빠지지 않게) */
  function holidays(c, A, i, sh) {
    if (i >= A.length || (A[i][0] === "lit" && A[i][1] == null)) return new Set();
    const key = holKey(c, A[i], sh), book = key && c.hols.get(key[0]), hit = book && book.get(key[1]);
    if (hit && hit[0] === c.rolls) { if (c.dtop) { const b = key[1].split(",").map(Number); c.noteBox(key[0], b[0], b[1], b[2], b[3]); } return hit[1]; }  // 기억에서 꺼내도 읽은 범위는 적는다(열 전체면 탭 크기는 holKey 의 bounds 가 적었다)
    const cyc0 = c.cyc, rolls0 = c.rolls, hol = new Set(c.area(A[i], sh).vals.filter((v) => v != null && v !== "").map((v) => Math.trunc(toNum(v))));
    if (key && c.cyc === cyc0 && c.rolls === rolls0 && !c.pend.size) { if (!c.hols.has(key[0])) c.hols.set(key[0], new Map()); c.hols.get(key[0]).set(key[1], [rolls0, hol]); }
    return hol;
  }
  function isWork(d) { const w = dateOf(d).getUTCDay(); return w !== 0 && w !== 6; }

  // ---------------------------------------------------------------- 수학 · 통계 · 글 · 날짜·시간 · 정보 함수(엑셀 규칙) - sheet_calc.py 와 같은 규칙
  /** 15자리로 맞춘 수 - 나눗셈 몫의 부동소수 오차(0.3/0.1 = 2.9999…)를 없앤 뒤 올림·내림한다(엑셀이 보는 값과 같게) */
  const q15 = (x) => Number(x.toPrecision(15)) || 0;
  /** CEILING · FLOOR(수, 배수) - 배수 0: CEILING 0 · FLOOR #DIV/0! / 양수 값 · 음수 배수 #NUM! / 음수 값 · 양수 배수: CEILING 0 쪽 · FLOOR 0 에서 멀리 / 둘 다 음수: CEILING 0 에서 멀리 · FLOOR 0 쪽 */
  const ceilFloor = (up) => (c, A, sh) => {
    const x = toNum(c.one(A, 0, sh)), s = toNum(opt(c, A, 1, sh, 1));
    if (s === 0) { if (up) return 0; throw new FErr("#DIV/0!"); }
    if (x > 0 && s < 0) throw new FErr("#NUM!");
    return q15((up ? Math.ceil : Math.floor)(q15(x / s)) * s);
  };
  /** CEILING.MATH · FLOOR.MATH(수, [배수 1], [방식 0]) - 배수 부호는 보지 않는다 · 배수 0 은 0 · 음수 값은 방식 0 이면 CEILING 0 쪽 · FLOOR 0 에서 멀리, 0 이 아니면 반대 */
  const ceilFloorMath = (up) => (c, A, sh) => {
    const x = toNum(c.one(A, 0, sh)), s = Math.abs(toNum(opt(c, A, 1, sh, 1))), mode = toNum(opt(c, A, 2, sh, 0));
    if (s === 0) return 0;
    const f = (x < 0 && mode !== 0) !== up ? Math.ceil : Math.floor;
    return q15(f(q15(x / s)) * s);
  };
  /** LARGE · SMALL(범위, k) - k 는 올림(1.5 → 2) · 1 미만이거나 숫자 개수보다 크면 #NUM! */
  const kth = (large) => (c, A, sh) => {
    const l = c.nums([A[0]], sh).sort((a, b) => a - b), k = Math.ceil(q15(toNum(c.one(A, 1, sh))));
    if (k < 1 || k > l.length) throw new FErr("#NUM!");
    return large ? l[l.length - k] : l[k - 1];
  };
  /** RANK.EQ(수, 범위, [0 내림차순 · 그 밖 오름차순]) - 같은 값은 같은 순위, 범위에 없으면 #N/A */
  /** 참조여야 하는 인수(RANK 계열의 범위)에 배열 상수 {…} 를 주면 #VALUE! - Excel 은 그런 수식을 받지 않는다(sheet_calc._ref_only 와 같다) */
  const REF_NODES = ["ref", "range", "name", "sref", "spill"], REF_FNS = ["INDIRECT", "OFFSET", "INDEX", "CHOOSE", "IF", "IFS", "SWITCH", "XLOOKUP", "LET"];  // sheet_calc.REF_NODES · REF_FNS 와 같다
  const notRef = (n) => Array.isArray(n) && n.length > 0 && !(REF_NODES.includes(n[0]) || (n[0] === "fn" && REF_FNS.includes(n[1])));
  const refOnly = (A, i) => { if (A[i] && notRef(A[i])) throw new FErr("#VALUE!"); };
  const rankEq = (c, A, sh) => {
    refOnly(A, 1);
    const x = toNum(c.one(A, 0, sh)), l = c.nums([A[1]], sh), asc = toNum(opt(c, A, 2, sh, 0)) !== 0;
    if (!l.includes(x)) throw new FErr("#N/A");
    return 1 + l.filter((v) => (asc ? v < x : v > x)).length;
  };
  /** STDEV.S - 표본 표준 편차(n-1). 범위 안 글·논리값은 건너뛰고 직접 쓴 값은 숫자로(SUM 과 같은 nums) · 2개 미만 #DIV/0! */
  const stdevS = (c, A, sh) => {
    const l = c.nums(A, sh); if (l.length < 2) throw new FErr("#DIV/0!");
    let m = 0; for (const x of l) m += x; m /= l.length;
    let s = 0; for (const x of l) s += (x - m) * (x - m);
    return Math.sqrt(s / (l.length - 1));
  };
  /** TEXTBEFORE · TEXTAFTER(글, 구분자(배열이면 아무거나), [몇 번째 1 · 음수 = 뒤에서], [1 = 대소문자 무시], [1 = 글 끝(음수면 처음)도 구분자], [없을 때 #N/A])
   *  몇 번째 0 이거나 글 길이보다 크면 #VALUE! · 빈 구분자는 글자 사이마다(앞에서 찾으면 처음 자리부터) */
  const textCut = (after) => (c, A, sh) => {
    if (A.length < 2) throw new FErr("#VALUE!");
    const text = toStr(c.one(A, 0, sh)), dv = c.ev(A[1], sh), keys0 = (dv instanceof Rng ? dv.vals : [dv]).map(toStr);
    const n = Math.trunc(toNum(opt(c, A, 2, sh, 1))), ci = toNum(opt(c, A, 3, sh, 0)), end = toNum(opt(c, A, 4, sh, 0)) !== 0;
    if (n === 0 || Math.abs(n) > text.length || (ci !== 0 && ci !== 1)) throw new FErr("#VALUE!");
    const hay = ci ? text.toLowerCase() : text, keys = keys0.map((k) => (ci ? k.toLowerCase() : k)), back = n < 0;
    const find = (from) => {  // from 부터 다음(뒤로면 from 앞에서 끝나는 이전) 구분자 [시작, 끝] - 같은 자리면 긴 것
      let best = null;
      for (const k of keys) {
        const i = back ? hay.lastIndexOf(k, from - k.length) : hay.indexOf(k, from);
        if (i < 0 || (back && (from - k.length < 0 || i + k.length > from))) continue;
        const e = i + k.length;
        if (!best || (back ? e > best[1] || (e === best[1] && i < best[0]) : i < best[0] || (i === best[0] && e > best[1]))) best = [i, e];
      }
      return best;
    };
    let from = back ? hay.length : 0, hit = null;
    for (let k = 0; k < Math.abs(n); k++) {
      hit = back ? (from < 0 ? null : find(from)) : (from > hay.length ? null : find(from));
      if (!hit) { if (end && k === Math.abs(n) - 1) hit = back ? [0, 0] : [hay.length, hay.length]; break; }
      from = back ? (hit[1] > hit[0] ? hit[0] : hit[0] - 1) : (hit[1] > hit[0] ? hit[1] : hit[1] + 1);
    }
    if (!hit) { if (A.length > 5 && !(A[5][0] === "lit" && A[5][1] == null)) return c.ev(A[5], sh); throw new FErr("#N/A"); }
    return after ? text.slice(hit[1]) : text.slice(0, hit[0]);
  };
  /** HOUR · MINUTE · SECOND - 일련값의 소수부를 가장 가까운 초로(24:00:00 은 0) · 음수 #NUM! */
  const hms = (part) => (c, A, sh) => {
    const x = toNum(c.one(A, 0, sh)); if (x < 0) throw new FErr("#NUM!");
    const s = Math.ceil((x - Math.floor(x)) * 86400 - 0.5) % 86400;  // 0.5초는 내림(엑셀 실측 SECOND(0.5+0.5/86400) = 0)
    return part === 0 ? Math.floor(s / 3600) : part === 1 ? Math.floor(s / 60) % 60 : s % 60;
  };
  /** WEEKNUM 의 주 시작 요일(0 = 일) - 1·17 일 · 2·11 월 · 12 화 · 13 수 · 14 목 · 15 금 · 16 토 (21 = ISO 는 따로) */
  const WEEKSTART = { 1: 0, 17: 0, 2: 1, 11: 1, 12: 2, 13: 3, 14: 4, 15: 5, 16: 6 };
  /** DATEVALUE · TIMEVALUE 의 인수 - 날짜·시각 글만(숫자 · 숫자 글은 #VALUE!) */
  const dtArg = (v) => { const n = typeof v === "string" ? dateTimeText(v.trim()) : null; if (n === null) throw new FErr("#VALUE!"); return n; };
  const jan1 = (d) => serial(new Date(Date.UTC(dateOf(d).getUTCFullYear(), 0, 1)));
  Object.assign(FUNCS, {
    TRUNC: (c, A, sh) => roundX(toNum(c.one(A, 0, sh)), n0(c, A, sh, 1, 0), "down"),
    CEILING: ceilFloor(true), FLOOR: ceilFloor(false), "CEILING.MATH": ceilFloorMath(true), "FLOOR.MATH": ceilFloorMath(false),
    MROUND: (c, A, sh) => {  // 0 에서 멀어지게 가장 가까운 배수 - 부호가 다르면 #NUM!
      const x = toNum(c.one(A, 0, sh)), m = toNum(c.one(A, 1, sh));
      if (x === 0 || m === 0) return 0;
      if ((x > 0) !== (m > 0)) throw new FErr("#NUM!");
      return Math.floor(x / m + 0.5 + 2e-15) * m;  // 몫 반올림에 2e-15 덤(엑셀 실측 120건 - 0.15/0.1 은 올림 · 6.05/0.1 은 내림) · 곱은 깎지 않는다
    },
    SQRT: (c, A, sh) => { const x = toNum(c.one(A, 0, sh)); if (x < 0) throw new FErr("#NUM!"); return Math.sqrt(x); },
    POWER: (c, A, sh) => {
      const x = toNum(c.one(A, 0, sh)), y = toNum(c.one(A, 1, sh));
      if (x === 0 && y === 0) throw new FErr("#NUM!");
      if (x === 0 && y < 0) throw new FErr("#DIV/0!");
      const odd = x < 0 && !Number.isInteger(y) && Math.abs(q15(1 / y)) % 2 === 1, r = odd ? -Math.pow(-x, y) : Math.pow(x, y); if (!isFinite(r) || Number.isNaN(r)) throw new FErr("#NUM!"); return r;
    },
    LARGE: kth(true), SMALL: kth(false), "RANK.EQ": rankEq, RANK: rankEq,
    MAXIFS: ifAgg("MAXIFS"), MINIFS: ifAgg("MINIFS"), "STDEV.S": stdevS, STDEV: stdevS,
    REPT: (c, A, sh) => { const s = toStr(c.one(A, 0, sh)), n = Math.trunc(toNum(c.one(A, 1, sh))); if (n < 0 || s.length * n > 32767) throw new FErr("#VALUE!"); return s.repeat(n); },
    PROPER: t1((s) => { let out = "", prev = false; for (const ch of s) { const isL = /\p{L}/u.test(ch); out += isL ? (prev ? ch.toLowerCase() : ch.toUpperCase()) : ch; prev = isL; } return out; }),
    REPLACE: (c, A, sh) => {
      const s = toStr(c.one(A, 0, sh)), st = Math.trunc(toNum(c.one(A, 1, sh))), n = Math.trunc(toNum(c.one(A, 2, sh))), nw = toStr(c.one(A, 3, sh));
      if (st < 1 || n < 0) throw new FErr("#VALUE!");
      return s.slice(0, st - 1) + nw + s.slice(st - 1 + n);
    },
    EXACT: (c, A, sh) => toStr(c.one(A, 0, sh)) === toStr(c.one(A, 1, sh)),
    TEXTBEFORE: textCut(false), TEXTAFTER: textCut(true),
    TIME: (c, A, sh) => {  // 하루 안의 소수(24시 넘으면 나머지) - 각 인수는 정수로 자르고 32767 넘으면 · 합이 음수면 #NUM!
      const h = n0(c, A, sh, 0), m = n0(c, A, sh, 1), s = n0(c, A, sh, 2);
      if (Math.abs(h) > 32767 || Math.abs(m) > 32767 || Math.abs(s) > 32767) throw new FErr("#NUM!");
      const t = h * 3600 + m * 60 + s; if (t < 0) throw new FErr("#NUM!");
      return (t % 86400) / 86400;
    },
    HOUR: hms(0), MINUTE: hms(1), SECOND: hms(2),
    DAYS: (c, A, sh) => { const e = toNum(c.one(A, 0, sh)), s = toNum(c.one(A, 1, sh)); if (e < 0 || s < 0) throw new FErr("#NUM!"); return Math.floor(e) - Math.floor(s); },
    WEEKNUM: (c, A, sh) => {
      const x = toNum(c.one(A, 0, sh)), t = Math.trunc(toNum(opt(c, A, 1, sh, 1)));
      if (x < 0) throw new FErr("#NUM!");
      const d = Math.floor(x), dow = dateOf(d).getUTCDay();
      if (t === 21) { const th = d + 3 - (dow + 6) % 7; return Math.floor((th - jan1(th)) / 7) + 1; }  // ISO - 그 주 목요일이 든 해의 몇째 주
      const st = WEEKSTART[t]; if (st === undefined) throw new FErr("#NUM!");
      const j = jan1(d); return Math.floor((d - j + (dateOf(j).getUTCDay() - st + 7) % 7) / 7) + 1;
    },
    ISERR: isF((v) => v instanceof FErr && v.code !== "#N/A"), ISLOGICAL: isF((v) => typeof v === "boolean"),
    NA: () => { throw new FErr("#N/A"); },
    N: (c, A, sh) => { const v = c.one(A, 0, sh); return isNum(v) ? v : v === true ? 1 : 0; },
    DATEVALUE: (c, A, sh) => Math.floor(dtArg(c.one(A, 0, sh))), TIMEVALUE: (c, A, sh) => { const n = dtArg(c.one(A, 0, sh)); return n - Math.floor(n); },
    XOR: (c, A, sh) => {  // 참이 홀수 개 - 범위 안 글·빈 칸은 건너뛰고, 논리값이 하나도 없으면 #VALUE!
      let n = 0, seen = 0;
      for (const a of A) {
        const r = c.refish(a, sh), v = c.ev(r, sh), inRef = v instanceof Rng || r[0] === "ref";
        for (const x of v instanceof Rng ? v.vals : [v]) {
          if (x instanceof FErr) throw x;
          if (x == null || (typeof x === "string" && inRef)) continue;
          seen++; if (toBool(x)) n++;
        }
      }
      if (!seen) throw new FErr("#VALUE!");
      return n % 2 === 1;
    },
  });

  // ---------------------------------------------------------------- 2순위 함수 - 수학 · 통계 · 재무 · 날짜 · 글 · 정보(엑셀 규칙, sheet_calc.py 와 같은 규칙)
  /** 결과가 무한·NaN 이면 #NUM!(오버플로 · 정의역 밖) */
  const nf = (f) => (c, A, sh) => { const r = f(c, A, sh); if (typeof r === "number" && !isFinite(r)) throw new FErr("#NUM!"); return r; };
  const x0 = (c, A, sh, i) => toNum(c.one(A, i, sh));
  /** 정수 인수(소수는 버림) - 음수면 #NUM! */
  const nn = (c, A, sh, i) => { const v = Math.trunc(toNum(c.one(A, i, sh))); if (v < 0) throw new FErr("#NUM!"); return v; };
  /** 삼각 함수 인수 - 2^27 이상이면 #NUM!(엑셀) */
  const trig = (f) => nf((c, A, sh) => { const x = x0(c, A, sh, 0); if (Math.abs(x) >= 134217728) throw new FErr("#NUM!"); return f(x); });
  /** ISODD · ISEVEN · 직접 준 논리값은 #VALUE! */
  const parity = (odd) => (c, A, sh) => { const v = c.one(A, 0, sh); if (typeof v === "boolean") throw new FErr("#VALUE!"); return Math.abs(Math.trunc(toNum(v))) % 2 === (odd ? 1 : 0); };
  /** GCD · LCM 의 수 - 범위도, 소수는 버림, 음수 #NUM! */
  const ints = (c, A, sh) => c.nums(A, sh).map((x) => { const v = Math.trunc(x); if (v < 0 || v >= 9007199254740992) throw new FErr("#NUM!"); return v; });
  const gcd2 = (a, b) => { while (b) [a, b] = [b, a % b]; return a; };
  /** AVERAGEA · MAXA · MINA - 범위 안 글은 0 · 논리값 1/0 · 빈 칸은 건너뜀, 직접 쓴 값은 숫자로 */
  function numsA(c, A, sh) {
    const out = [];
    for (const a0 of A) {
      const a = c.refish(a0, sh), isRef = a[0] === "ref" || a[0] === "range" || a[0] === "arr", v = c.ev(a, sh);
      for (const x of v instanceof Rng ? v.vals : [v]) {
        if (x instanceof FErr) throw x;
        if (x == null) continue;
        out.push(isRef ? (isNum(x) ? x : x === true ? 1 : 0) : toNum(x));
      }
    }
    return out;
  }
  /** 평균과 편차 제곱합 - 같은 순서로 더한다(Python 과 끝자리까지 같게) */
  const devs = (l) => { let m = 0; for (const x of l) m += x; m /= l.length; let s = 0; for (const x of l) s += (x - m) * (x - m); return [m, s]; };
  const varF = (pop, sd) => (c, A, sh) => { const l = c.nums(A, sh); if (l.length < (pop ? 1 : 2)) throw new FErr("#DIV/0!"); const v = devs(l)[1] / (l.length - (pop ? 0 : 1)); return sd ? Math.sqrt(v) : v; };
  /** PERCENTILE · QUARTILE - INC 는 (n-1)k, EXC 는 (n+1)k-1 자리를 앞뒤 값으로 나눠 잡는다 */
  function pctl(l, k, exc) {
    const n = l.length; if (!n) throw new FErr("#NUM!");
    let h;
    if (exc) { if (k <= 0 || k >= 1) throw new FErr("#NUM!"); const rk = q15(k * (n + 1)); if (rk < 1 || rk > n) throw new FErr("#NUM!"); h = rk - 1; }
    else { if (k < 0 || k > 1) throw new FErr("#NUM!"); h = k * (n - 1); }
    const lo = Math.floor(h), f = h - lo;
    return lo + 1 < n ? l[lo] + f * (l[lo + 1] - l[lo]) : l[lo];
  }
  const pctlF = (exc, quart) => nf((c, A, sh) => {
    const l = c.nums([A[0]], sh).sort((a, b) => a - b); let k = x0(c, A, sh, 1);
    if (quart) { k = Math.trunc(k); if (exc ? k < 1 || k > 3 : k < 0 || k > 4) throw new FErr("#NUM!"); k /= 4; }
    return pctl(l, k, exc);
  });
  /** 두 범위의 짝(둘 다 숫자인 자리만) - 길이가 다르면 #N/A · 오류는 그대로 */
  function pairs(c, ya, xa, sh) {
    const y = c.area(ya, sh).vals, x = c.area(xa, sh).vals;
    if (y.length !== x.length) throw new FErr("#N/A");
    const P = [];
    for (let i = 0; i < y.length; i++) { if (y[i] instanceof FErr) throw y[i]; if (x[i] instanceof FErr) throw x[i]; if (isNum(y[i]) && isNum(x[i])) P.push([x[i], y[i]]); }
    if (!P.length) throw new FErr("#DIV/0!");
    let mx = 0, my = 0; for (const [a, b] of P) { mx += a; my += b; } mx /= P.length; my /= P.length;
    let sxx = 0, syy = 0, sxy = 0; for (const [a, b] of P) { sxx += (a - mx) * (a - mx); syy += (b - my) * (b - my); sxy += (a - mx) * (b - my); }
    return { mx, my, sxx, syy, sxy };
  }
  const slopeOf = (p) => { if (p.sxx === 0) throw new FErr("#DIV/0!"); return p.sxy / p.sxx; };
  const correlOf = (p) => { if (p.sxx === 0 || p.syy === 0) throw new FErr("#DIV/0!"); return p.sxy / Math.sqrt(p.sxx * p.syy); };
  const forecast = (c, A, sh) => { const x = x0(c, A, sh, 0), p = pairs(c, A[1], A[2], sh), b = slopeOf(p); return p.my - b * p.mx + b * x; };
  /** 재무 - 종류(type) 0 = 기간 끝 · 그 밖 = 기간 처음 */
  const typ = (c, A, sh, i) => (toNum(opt(c, A, i, sh, 0)) !== 0 ? 1 : 0);
  const fo = (c, A, sh, i) => toNum(opt(c, A, i, sh, 0));
  function fvOf(r, n, pmt, pv, t) { if (r === 0) return -(pv + pmt * n); const g = Math.pow(1 + r, n); return -(pv * g + pmt * (1 + r * t) * (g - 1) / r); }
  function pmtOf(r, n, pv, fv, t) { if (n === 0 || r === -1) throw new FErr("#NUM!"); if (r === 0) return -(pv + fv) / n; const g = Math.pow(1 + r, n); return -(r * (fv + pv * g)) / ((1 + r * t) * (g - 1)); }
  function ipmtOf(r, per, n, pv, fv, t) {
    const pmt = pmtOf(r, n, pv, fv, t);
    const ip = per === 1 ? (t ? 0 : -pv) : t ? fvOf(r, per - 2, pmt, pv, 1) - pmt : fvOf(r, per - 1, pmt, pv, 0);
    return ip * r;
  }
  /** 뉴턴법 20회 · 고친 폭 1e-7 아래면 끝, 아니면 #NUM!(엑셀 RATE · IRR) */
  function newton(f, g) {
    let r = g;
    for (let i = 0; i < 20; i++) {
      const [y, d] = f(r), r2 = r - y / d;
      if (!isFinite(r2)) throw new FErr("#NUM!");
      if (Math.abs(r2 - r) < 1e-7) return r2;
      r = r2;
    }
    throw new FErr("#NUM!");
  }
  const cum = (prin) => nf((c, A, sh) => {
    const r = x0(c, A, sh, 0), n = x0(c, A, sh, 1), pv = x0(c, A, sh, 2), s = Math.trunc(x0(c, A, sh, 3)), e = Math.trunc(x0(c, A, sh, 4)), t = x0(c, A, sh, 5);
    if (r <= 0 || n <= 0 || pv <= 0 || s < 1 || e < s || e > n || (t !== 0 && t !== 1)) throw new FErr("#NUM!");
    const pmt = pmtOf(r, n, pv, 0, t); let sum = 0;
    for (let p = s; p <= e; p++) { const ip = ipmtOf(r, p, n, pv, 0, t); sum += prin ? pmt - ip : ip; }
    return sum;
  });
  /** 주말 요일(0 = 일) - 1~7 두 요일 · 11~17 한 요일 · "0000011"(월~일, 1 = 주말). all = "1111111" 을 받을지(NETWORKDAYS.INTL) */
  function weekendMask(c, A, i, sh, all) {
    const w = opt(c, A, i, sh, 1);
    if (typeof w === "string") { if (!/^[01]{7}$/.test(w) || (w === "1111111" && !all)) throw new FErr("#VALUE!"); return [w[6], w[0], w[1], w[2], w[3], w[4], w[5]].map((x) => x === "1"); }
    const k = Math.trunc(toNum(w)), m = Array(7).fill(false);
    if (k >= 1 && k <= 7) { m[(k + 5) % 7] = true; m[(k + 6) % 7] = true; } else if (k >= 11 && k <= 17) m[k - 11] = true; else throw new FErr("#NUM!");
    return m;
  }
  const workM = (d, m) => !m[dateOf(d).getUTCDay()];
  const leap = (y) => (y % 4 === 0 && y % 100 !== 0) || y % 400 === 0;
  const mdays = (y, m) => new Date(Date.UTC(y, m, 0)).getUTCDate();  // m 월(1~12)의 날 수
  /** YEARFRAC(시작, 끝, [0 미국 30/360 · 1 실제/실제 · 2 실제/360 · 3 실제/365 · 4 유럽 30/360]) */
  function yearFrac(s, e, basis) {
    if (s > e) [s, e] = [e, s];
    const a = dateOf(s), b = dateOf(e), y1 = a.getUTCFullYear(), m1 = a.getUTCMonth() + 1, y2 = b.getUTCFullYear(), m2 = b.getUTCMonth() + 1;
    let d1 = a.getUTCDate(), d2 = b.getUTCDate();
    const days = Math.floor(e) - Math.floor(s);
    if (basis === 0) {
      const lf1 = m1 === 2 && d1 === mdays(y1, 2), lf2 = m2 === 2 && d2 === mdays(y2, 2);
      if (d1 === 31 && d2 === 31) { d1 = 30; d2 = 30; } else if (d1 === 31) d1 = 30; else if (d1 === 30 && d2 === 31) d2 = 30; else if (lf1 && lf2) { d1 = 30; d2 = 30; } else if (lf1) d1 = 30;
      return (d2 + m2 * 30 + y2 * 360 - (d1 + m1 * 30 + y1 * 360)) / 360;
    }
    if (basis === 4) return (Math.min(d2, 30) + m2 * 30 + y2 * 360 - (Math.min(d1, 30) + m1 * 30 + y1 * 360)) / 360;
    if (basis === 2) return days / 360;
    if (basis === 3) return days / 365;
    if (y1 === y2 || (y1 + 1 === y2 && (m1 > m2 || (m1 === m2 && d1 >= d2)))) {
      const mar = (y) => serial(new Date(Date.UTC(y, 2, 1))), f29 = (leap(y1) && Math.floor(s) < mar(y1) && Math.floor(e) >= mar(y1)) || (leap(y2) && Math.floor(e) >= mar(y2) && Math.floor(s) < mar(y2));
      return days / ((y1 === y2 && leap(y1)) || f29 || (m2 === 2 && d2 === 29) ? 366 : 365);
    }
    const tot = serial(new Date(Date.UTC(y2 + 1, 0, 1))) - serial(new Date(Date.UTC(y1, 0, 1)));
    return days / (tot / (y2 - y1 + 1));
  }
  /** CODE · CHAR 의 코드 페이지 949(한국어 엑셀) - 128 이상 글자는 euc-kr 디코더를 거꾸로 써서 찾는다(한 번 만들어 둔다) */
  let CP949 = null;
  function cp949(ch) {
    if (!CP949) {
      CP949 = new Map();
      try {
        const dec = new TextDecoder("euc-kr"), buf = new Uint8Array(2);
        for (let a = 0x81; a <= 0xfe; a++) for (let b = 0x41; b <= 0xfe; b++) { buf[0] = a; buf[1] = b; const s = dec.decode(buf); if (s.length === 1 && s !== "�" && !CP949.has(s)) CP949.set(s, a * 256 + b); }
      } catch (e) { /* 디코더가 없으면 유니코드 그대로 */ }
    }
    return CP949.get(ch);
  }
  /** FIXED · DOLLAR - d 자리(음수면 10의 배수)로 반올림 · 쉼표 */
  function fixedText(x, d, comma) {
    if (d > 127) throw new FErr("#VALUE!");
    const v = roundX(x, d), s = Math.abs(v).toFixed(Math.min(Math.max(d, 0), 100)), [i, f] = s.split(".");
    return [v < 0, (comma ? i.replace(/\B(?=(\d{3})+(?!\d))/g, ",") : i) + (f ? "." + f : "")];
  }
  /** ARRAYTOTEXT · VALUETOTEXT 의 한 값 - strict 면 글을 따옴표로 */
  const v2t = (x, strict) => (x instanceof FErr ? x.code : x == null ? "" : typeof x === "string" ? (strict ? '"' + x.replace(/"/g, '""') + '"' : x) : toStr(x));
  const ETYPE = { "#NULL!": 1, "#DIV/0!": 2, "#VALUE!": 3, "#REF!": 4, "#NAME?": 5, "#NUM!": 6, "#N/A": 7, "#SPILL!": 9, "#CALC!": 14 };
  /** 참조 노드(ref · range) 또는 null - ISREF · ISFORMULA · SHEET · CELL */
  const refOf = (c, a, sh) => { let n; try { n = c.refish(a, sh); if (n[0] === "sref") n = c.sref(n, sh); } catch (e) { if (e instanceof FErr) return null; throw e; } return n[0] === "ref" || n[0] === "range" ? n : null; };
  const rankAvg = (c, A, sh) => {
    refOnly(A, 1);
    const x = x0(c, A, sh, 0), l = c.nums([A[1]], sh), asc = toNum(opt(c, A, 2, sh, 0)) !== 0, e = l.filter((v) => v === x).length;
    if (!e) throw new FErr("#N/A");
    return 1 + l.filter((v) => (asc ? v < x : v > x)).length + (e - 1) / 2;
  };
  /** PERCENTRANK.INC(범위, 값, [자릿수 3]) - 사이 값은 앞뒤로 나눠 잡고, 결과는 자릿수에서 잘라낸다 */
  const pctRank = (c, A, sh) => {
    const l = c.nums([A[0]], sh).sort((a, b) => a - b), x = x0(c, A, sh, 1), sig = Math.trunc(toNum(opt(c, A, 2, sh, 3))), n = l.length;
    if (!n || sig < 1) throw new FErr("#NUM!");
    if (x < l[0] || x > l[n - 1]) throw new FErr("#N/A");
    let lo = 0; while (lo < n && l[lo] < x) lo++;
    const r = l[lo] === x ? (n === 1 ? 1 : lo / (n - 1)) : (lo - 1 + (x - l[lo - 1]) / (l[lo] - l[lo - 1])) / (n - 1), p = Math.pow(10, sig);
    return Math.floor(q15(r * p)) / p;
  };
  const modeF = (c, A, sh) => {
    const l = c.nums(A, sh), cnt = new Map(); for (const x of l) cnt.set(x, (cnt.get(x) || 0) + 1);
    let best = null, bn = 1; for (const x of l) if (cnt.get(x) > bn) { bn = cnt.get(x); best = x; }
    if (best === null) throw new FErr("#N/A");
    return best;
  };
  Object.assign(FUNCS, {
    SIGN: (c, A, sh) => Math.sign(x0(c, A, sh, 0)) || 0, EXP: nf((c, A, sh) => Math.exp(x0(c, A, sh, 0))),
    LN: nf((c, A, sh) => { const x = x0(c, A, sh, 0); if (x <= 0) throw new FErr("#NUM!"); return Math.log(x); }),
    LOG: nf((c, A, sh) => { const x = x0(c, A, sh, 0), b = toNum(opt(c, A, 1, sh, 10)); if (x <= 0 || b <= 0) throw new FErr("#NUM!"); if (b === 1) throw new FErr("#DIV/0!"); return b === 10 ? Math.log10(x) : Math.log(x) / Math.log(b); }),
    LOG10: nf((c, A, sh) => { const x = x0(c, A, sh, 0); if (x <= 0) throw new FErr("#NUM!"); return Math.log10(x); }),
    PI: () => Math.PI,
    QUOTIENT: (c, A, sh) => { const a = x0(c, A, sh, 0), b = x0(c, A, sh, 1); if (b === 0) throw new FErr("#DIV/0!"); return Math.trunc(a / b); },
    GCD: (c, A, sh) => ints(c, A, sh).reduce(gcd2, 0),
    LCM: nf((c, A, sh) => { const l = ints(c, A, sh); if (l.includes(0)) return 0; return l.reduce((a, b) => (a / gcd2(a, b)) * b, 1); }),
    FACT: nf((c, A, sh) => { const n = nn(c, A, sh, 0); if (n > 170) throw new FErr("#NUM!"); let r = 1; for (let i = 2; i <= n; i++) r *= i; return r; }),
    COMBIN: nf((c, A, sh) => { const n = nn(c, A, sh, 0), k = nn(c, A, sh, 1); if (k > n) throw new FErr("#NUM!"); let r = 1; for (let i = 1; i <= k; i++) r = (r * (n - k + i)) / i; return Math.round(r); }),
    PERMUT: nf((c, A, sh) => { const n = nn(c, A, sh, 0), k = nn(c, A, sh, 1); if (k > n) throw new FErr("#NUM!"); let r = 1; for (let i = 0; i < k; i++) r *= n - i; return r; }),
    SUMSQ: nf((c, A, sh) => c.nums(A, sh).reduce((s, x) => s + x * x, 0)),
    RADIANS: (c, A, sh) => (x0(c, A, sh, 0) * Math.PI) / 180, DEGREES: (c, A, sh) => (x0(c, A, sh, 0) * 180) / Math.PI,
    SIN: trig(Math.sin), COS: trig(Math.cos), TAN: trig(Math.tan),
    ASIN: nf((c, A, sh) => { const x = x0(c, A, sh, 0); if (Math.abs(x) > 1) throw new FErr("#NUM!"); return Math.asin(x); }),
    ACOS: nf((c, A, sh) => { const x = x0(c, A, sh, 0); if (Math.abs(x) > 1) throw new FErr("#NUM!"); return Math.acos(x); }),
    ATAN: (c, A, sh) => Math.atan(x0(c, A, sh, 0)),
    ATAN2: (c, A, sh) => { const x = x0(c, A, sh, 0), y = x0(c, A, sh, 1); if (x === 0 && y === 0) throw new FErr("#DIV/0!"); return Math.atan2(y, x); },
    ODD: (c, A, sh) => { const x = x0(c, A, sh, 0); let a = Math.ceil(q15(Math.abs(x))); if (a % 2 === 0) a++; return x < 0 ? -a : a; },
    EVEN: (c, A, sh) => { const x = x0(c, A, sh, 0); let a = Math.ceil(q15(Math.abs(x))); if (a % 2) a++; return x < 0 ? -a : a; },
    ISODD: parity(true), ISEVEN: parity(false),
    PERCENTILE: pctlF(false, false), "PERCENTILE.INC": pctlF(false, false), "PERCENTILE.EXC": pctlF(true, false),
    QUARTILE: pctlF(false, true), "QUARTILE.INC": pctlF(false, true), "QUARTILE.EXC": pctlF(true, true),
    "VAR.S": varF(false, false), VAR: varF(false, false), "VAR.P": varF(true, false), VARP: varF(true, false), "STDEV.P": varF(true, true), STDEVP: varF(true, true),
    MODE: modeF, "MODE.SNGL": modeF,
    AVERAGEA: (c, A, sh) => { const l = numsA(c, A, sh); if (!l.length) throw new FErr("#DIV/0!"); return l.reduce((s, x) => s + x, 0) / l.length; },
    MAXA: (c, A, sh) => { const l = numsA(c, A, sh); return l.length ? Math.max(...l) : 0; }, MINA: (c, A, sh) => { const l = numsA(c, A, sh); return l.length ? Math.min(...l) : 0; },
    GEOMEAN: nf((c, A, sh) => { const l = c.nums(A, sh); if (!l.length || l.some((x) => x <= 0)) throw new FErr("#NUM!"); let s = 0; for (const x of l) s += Math.log(x); return Math.exp(s / l.length); }),
    HARMEAN: nf((c, A, sh) => { const l = c.nums(A, sh); if (!l.length || l.some((x) => x <= 0)) throw new FErr("#NUM!"); let s = 0; for (const x of l) s += 1 / x; return l.length / s; }),
    CORREL: (c, A, sh) => correlOf(pairs(c, A[0], A[1], sh)), RSQ: (c, A, sh) => { const r = correlOf(pairs(c, A[0], A[1], sh)); return r * r; },
    SLOPE: (c, A, sh) => slopeOf(pairs(c, A[0], A[1], sh)), INTERCEPT: (c, A, sh) => { const p = pairs(c, A[0], A[1], sh); return p.my - slopeOf(p) * p.mx; },
    FORECAST: forecast, "FORECAST.LINEAR": forecast, "RANK.AVG": rankAvg, PERCENTRANK: pctRank, "PERCENTRANK.INC": pctRank,
    AVEDEV: (c, A, sh) => { const l = c.nums(A, sh); if (!l.length) throw new FErr("#NUM!"); const m = devs(l)[0]; let s = 0; for (const x of l) s += Math.abs(x - m); return s / l.length; },
    DEVSQ: (c, A, sh) => { const l = c.nums(A, sh); if (!l.length) throw new FErr("#NUM!"); return devs(l)[1]; },
    PMT: nf((c, A, sh) => pmtOf(x0(c, A, sh, 0), x0(c, A, sh, 1), x0(c, A, sh, 2), fo(c, A, sh, 3), typ(c, A, sh, 4))),
    PV: nf((c, A, sh) => {
      const r = x0(c, A, sh, 0), n = x0(c, A, sh, 1), pmt = x0(c, A, sh, 2), fv = fo(c, A, sh, 3), t = typ(c, A, sh, 4);
      if (r === 0) return -(fv + pmt * n);
      const g = Math.pow(1 + r, n); return -(fv + (pmt * (1 + r * t) * (g - 1)) / r) / g;
    }),
    FV: nf((c, A, sh) => fvOf(x0(c, A, sh, 0), x0(c, A, sh, 1), x0(c, A, sh, 2), fo(c, A, sh, 3), typ(c, A, sh, 4))),
    NPER: nf((c, A, sh) => {
      const r = x0(c, A, sh, 0), pmt = x0(c, A, sh, 1), pv = x0(c, A, sh, 2), fv = fo(c, A, sh, 3), t = typ(c, A, sh, 4);
      if (r === 0) { if (pmt === 0) throw new FErr("#DIV/0!"); return -(pv + fv) / pmt; }
      const z = (pmt * (1 + r * t)) / r, a = (-fv + z) / (pv + z);
      if (!(a > 0)) throw new FErr("#NUM!");
      return Math.log(a) / Math.log(1 + r);
    }),
    RATE: nf((c, A, sh) => {
      const n = x0(c, A, sh, 0), pmt = x0(c, A, sh, 1), pv = x0(c, A, sh, 2), fv = fo(c, A, sh, 3), t = typ(c, A, sh, 4), g = toNum(opt(c, A, 5, sh, 0.1));
      if (n <= 0) throw new FErr("#NUM!");
      return newton((r) => {
        if (Math.abs(r) < 1e-10) return [pv + pmt * n + fv, pv * n + pmt * ((n * (n - 1)) / 2 + t * n)];
        const g1 = Math.pow(1 + r, n), g0 = Math.pow(1 + r, n - 1);
        return [pv * g1 + (pmt * (1 + r * t) * (g1 - 1)) / r + fv, pv * n * g0 + pmt * ((t * (g1 - 1)) / r + ((1 + r * t) * (n * g0 * r - (g1 - 1))) / (r * r))];
      }, g);
    }),
    IPMT: nf((c, A, sh) => {
      const r = x0(c, A, sh, 0), per = x0(c, A, sh, 1), n = x0(c, A, sh, 2), pv = x0(c, A, sh, 3), fv = fo(c, A, sh, 4), t = typ(c, A, sh, 5);
      if (per < 1 || per > n) throw new FErr("#NUM!");
      return ipmtOf(r, per, n, pv, fv, t);
    }),
    PPMT: nf((c, A, sh) => {
      const r = x0(c, A, sh, 0), per = x0(c, A, sh, 1), n = x0(c, A, sh, 2), pv = x0(c, A, sh, 3), fv = fo(c, A, sh, 4), t = typ(c, A, sh, 5);
      if (per < 1 || per > n) throw new FErr("#NUM!");
      return pmtOf(r, n, pv, fv, t) - ipmtOf(r, per, n, pv, fv, t);
    }),
    NPV: nf((c, A, sh) => { const r = x0(c, A, sh, 0); if (r === -1) throw new FErr("#DIV/0!"); let s = 0; c.nums(A.slice(1), sh).forEach((v, i) => { s += v / Math.pow(1 + r, i + 1); }); return s; }),
    IRR: nf((c, A, sh) => {
      const v = c.nums([A[0]], sh), g = toNum(opt(c, A, 1, sh, 0.1));
      if (!v.some((x) => x > 0) || !v.some((x) => x < 0)) throw new FErr("#NUM!");
      return newton((r) => { let f = 0, d = 0; for (let j = 0; j < v.length; j++) { const p = Math.pow(1 + r, j); f += v[j] / p; d -= (j * v[j]) / (p * (1 + r)); } return [f, d]; }, g);
    }),
    SLN: (c, A, sh) => { const l = x0(c, A, sh, 2); if (l === 0) throw new FErr("#DIV/0!"); return (x0(c, A, sh, 0) - x0(c, A, sh, 1)) / l; },
    DB: nf((c, A, sh) => {
      const cost = x0(c, A, sh, 0), salv = x0(c, A, sh, 1), life = x0(c, A, sh, 2), per = Math.trunc(x0(c, A, sh, 3)), mon = Math.trunc(toNum(opt(c, A, 4, sh, 12)));
      if (cost < 0 || salv < 0 || life <= 0 || per <= 0 || mon < 1 || mon > 12 || per > life + (mon < 12 ? 1 : 0)) throw new FErr("#NUM!");
      if (cost === 0) return 0;
      const rate = roundX(1 - Math.pow(salv / cost, 1 / life), 3);
      let total = (cost * rate * mon) / 12;
      if (per === 1) return total;
      for (let p = 2; p <= per; p++) { const dep = p > life ? ((cost - total) * rate * (12 - mon)) / 12 : (cost - total) * rate; if (p === per) return dep; total += dep; }
      return 0;
    }),
    DDB: nf((c, A, sh) => {
      const cost = x0(c, A, sh, 0), salv = x0(c, A, sh, 1), life = x0(c, A, sh, 2), per = x0(c, A, sh, 3), fac = toNum(opt(c, A, 4, sh, 2));
      if (cost < 0 || salv < 0 || life <= 0 || per <= 0 || per > life || fac <= 0) throw new FErr("#NUM!");
      let rate = fac / life, old;
      if (rate >= 1) { rate = 1; old = per === 1 ? cost : 0; } else old = cost * Math.pow(1 - rate, per - 1);
      const nw = cost * Math.pow(1 - rate, per), d = nw < salv ? old - salv : old - nw;
      return d < 0 ? 0 : d;
    }),
    CUMIPMT: cum(false), CUMPRINC: cum(true),
    EFFECT: nf((c, A, sh) => { const r = x0(c, A, sh, 0), p = Math.trunc(x0(c, A, sh, 1)); if (r <= 0 || p < 1) throw new FErr("#NUM!"); return Math.pow(1 + r / p, p) - 1; }),
    NOMINAL: nf((c, A, sh) => { const r = x0(c, A, sh, 0), p = Math.trunc(x0(c, A, sh, 1)); if (r <= 0 || p < 1) throw new FErr("#NUM!"); return (Math.pow(r + 1, 1 / p) - 1) * p; }),
    "NETWORKDAYS.INTL": (c, A, sh) => {
      let a = Math.trunc(x0(c, A, sh, 0)), b = Math.trunc(x0(c, A, sh, 1)), sign = 1; const m = weekendMask(c, A, 2, sh, true), hol = holidays(c, A, 3, sh);
      if (a > b) { [a, b] = [b, a]; sign = -1; }
      let n = 0; for (let d = a; d <= b; d++) if (workM(d, m) && !hol.has(d)) n++;
      return sign * n;
    },
    "WORKDAY.INTL": (c, A, sh) => {
      let d = Math.trunc(x0(c, A, sh, 0)), n = Math.trunc(x0(c, A, sh, 1)); const m = weekendMask(c, A, 2, sh, false), hol = holidays(c, A, 3, sh), step = n >= 0 ? 1 : -1;
      while (n) { d += step; if (workM(d, m) && !hol.has(d)) n -= step; }
      return d;
    },
    YEARFRAC: (c, A, sh) => { const s = x0(c, A, sh, 0), e = x0(c, A, sh, 1), b = Math.trunc(toNum(opt(c, A, 2, sh, 0))); if (b < 0 || b > 4 || s < 0 || e < 0) throw new FErr("#NUM!"); return yearFrac(s, e, b); },
    ISOWEEKNUM: (c, A, sh) => FUNCS.WEEKNUM(c, [A[0], ["lit", 21]], sh),
    DAYS360: (c, A, sh) => {
      const a = dateOf(c.one(A, 0, sh)), b = dateOf(c.one(A, 1, sh)), eu = toBool(opt(c, A, 2, sh, false));
      const y1 = a.getUTCFullYear(), m1 = a.getUTCMonth() + 1, y2 = b.getUTCFullYear(), m2 = b.getUTCMonth() + 1; let d1 = a.getUTCDate(), d2 = b.getUTCDate();
      if (d1 === 31) d1 = 30; else if (!eu && m1 === 2 && d1 === mdays(y1, 2)) d1 = 30;
      if (d2 === 31 && (eu || d1 === 30)) d2 = 30;
      return d2 + m2 * 30 + y2 * 360 - d1 - m1 * 30 - y1 * 360;
    },
    CHAR: (c, A, sh) => { const n = Math.trunc(x0(c, A, sh, 0)); if (n < 1 || n > 255) throw new FErr("#VALUE!"); return String.fromCharCode(n); },
    CODE: (c, A, sh) => { const s = toStr(c.one(A, 0, sh)); if (!s) throw new FErr("#VALUE!"); const ch = String.fromCodePoint(s.codePointAt(0)), u = ch.codePointAt(0); return u < 128 ? u : cp949(ch) || u; },
    UNICHAR: (c, A, sh) => { const n = Math.trunc(x0(c, A, sh, 0)); if (n < 1 || n > 0x10ffff || (n >= 0xd800 && n <= 0xdfff)) throw new FErr("#VALUE!"); return String.fromCodePoint(n); },
    UNICODE: (c, A, sh) => { const s = toStr(c.one(A, 0, sh)); if (!s) throw new FErr("#VALUE!"); return s.codePointAt(0); },
    CLEAN: t1((s) => s.replace(/[\x00-\x1f]/g, "")),
    FIXED: (c, A, sh) => { const [neg, s] = fixedText(x0(c, A, sh, 0), Math.trunc(toNum(opt(c, A, 1, sh, 2))), !toBool(opt(c, A, 2, sh, false))); return (neg ? "-" : "") + s; },
    DOLLAR: (c, A, sh) => { const [neg, s] = fixedText(x0(c, A, sh, 0), Math.trunc(toNum(opt(c, A, 1, sh, 0))), true); return (neg ? "-" : "") + "₩" + s; },
    NUMBERVALUE: (c, A, sh) => {
      const v = c.one(A, 0, sh); if (isNum(v)) return v;
      let s = toStr(v).replace(/\s/g, ""); const ds = toStr(opt(c, A, 1, sh, ".")), gs = toStr(opt(c, A, 2, sh, ","));
      if (!ds || !gs || ds[0] === gs[0]) throw new FErr("#VALUE!");
      if (!s) return 0;
      let pct = 0; while (s.endsWith("%")) { pct++; s = s.slice(0, -1); }
      const di = s.indexOf(ds[0]); if (di >= 0 && s.indexOf(gs[0], di) >= 0) throw new FErr("#VALUE!");
      s = s.split(gs[0]).join(""); if (s.split(ds[0]).length > 2) throw new FErr("#VALUE!"); s = s.replace(ds[0], ".");
      if (!/^[+-]?(\d+\.?\d*|\.\d+)([eE][+-]?\d+)?$/.test(s)) throw new FErr("#VALUE!");
      return parseFloat(s) / Math.pow(100, pct);
    },
    T: (c, A, sh) => { const v = c.one(A, 0, sh); return typeof v === "string" ? v : ""; },
    ARRAYTOTEXT: (c, A, sh) => {
      const r = c.area(A[0], sh), f = Math.trunc(toNum(opt(c, A, 1, sh, 0)));
      if (f !== 0 && f !== 1) throw new FErr("#VALUE!");
      return f ? "{" + r.rows.map((row) => row.map((x) => v2t(x, true)).join(",")).join(";") + "}" : r.vals.map((x) => v2t(x, false)).join(", ");
    },
    VALUETOTEXT: (c, A, sh) => { let v; try { v = c.one(A, 0, sh); } catch (e) { if (!(e instanceof FErr)) throw e; v = e; } const f = Math.trunc(toNum(opt(c, A, 1, sh, 0))); if (f !== 0 && f !== 1) throw new FErr("#VALUE!"); return v2t(v, f === 1); },
    ISFORMULA: (c, A, sh) => { const n = refOf(c, A[0], sh); if (!n) throw new FErr("#VALUE!"); const s = c.sheet(n[1], sh), raw = s && (s.cells || {})[colName(n[3]) + (n[2] + 1)]; if (s) c.note(s, n[2], n[3]); return !!(raw && typeof raw === "object" && raw.f); },
    ISREF: (c, A, sh) => !!refOf(c, A[0], sh),
    "ERROR.TYPE": (c, A, sh) => { try { c.one(A, 0, sh); } catch (e) { if (e instanceof FErr && ETYPE[e.code]) return ETYPE[e.code]; throw e; } throw new FErr("#N/A"); },
    TYPE: (c, A, sh) => {
      let v; try { v = c.ev(A[0], sh); } catch (e) { if (e instanceof FErr) return 16; throw e; }
      if (v instanceof Rng) { if (v.vals.length > 1) return 64; v = v.vals[0]; }
      return v instanceof Lam ? 128 : v instanceof FErr ? 16 : typeof v === "string" ? 2 : typeof v === "boolean" ? 4 : 1;
    },
    ISNONTEXT: isF((v) => typeof v !== "string"),
    SHEET: (c, A, sh) => {
      const idx = (s) => c.sheets.indexOf(s) + 1;
      if (!A.length || (A[0][0] === "lit" && A[0][1] == null)) return idx(sh);
      const n = refOf(c, A[0], sh); if (n) return idx(c.sheet(n[1], sh));
      const v = c.one(A, 0, sh); if (typeof v !== "string") throw new FErr("#N/A");
      const s = c.sheet(v, null); if (!s) throw new FErr("#N/A"); return idx(s);
    },
    SHEETS: (c, A, sh) => { if (!A.length || (A[0][0] === "lit" && A[0][1] == null)) return c.sheets.length; if (refOf(c, A[0], sh)) return 1; throw new FErr("#N/A"); },
    CELL: (c, A, sh) => {
      const info = toStr(c.one(A, 0, sh)).toLowerCase(); let s = sh, r, k;
      if (A.length > 1 && !(A[1][0] === "lit" && A[1][1] == null)) { const n = refOf(c, A[1], sh); if (!n) throw new FErr("#VALUE!"); s = c.sheet(n[1], sh) || sh; r = n[2]; k = n[3]; }
      else [r, k] = c.at.length ? c.at[c.at.length - 1] : [0, 0];
      if (info === "row") return r + 1;
      if (info === "col") return k + 1;
      if (info === "address") return (s === sh ? "" : tabRef(s.name) + "!") + "$" + colName(k) + "$" + (r + 1);
      if (info === "contents") { const v = c.value(s, r, k); if (v instanceof FErr) throw v; return v == null ? 0 : v; }
      if (info === "type") { c.note(s, r, k); const raw = (s.cells || {})[colName(k) + (r + 1)]; if (raw && typeof raw === "object" && raw.f) return "v"; const v = c.value(s, r, k); return v == null ? "b" : typeof v === "string" ? "l" : "v"; }  // 빈 칸 b · 글 l · 그 밖(숫자 · 수식) v
      throw new FErr("#VALUE!");
    },
  });
  const SCALAR = new Set(["ISNUMBER", "ISTEXT", "ISBLANK", "ISERROR", "ISNA", "SEARCH", "FIND", "LEFT", "RIGHT", "MID", "LEN", "TRIM", "UPPER", "LOWER", "SUBSTITUTE",
    "VALUE", "TEXT", "ABS", "INT", "ROUND", "ROUNDUP", "ROUNDDOWN", "MOD", "YEAR", "MONTH", "DAY", "NOT",
    "TRUNC", "CEILING", "FLOOR", "CEILING.MATH", "FLOOR.MATH", "MROUND", "SQRT", "POWER", "REPT", "PROPER", "REPLACE", "EXACT", "TIME", "HOUR", "MINUTE", "SECOND", "DAYS", "WEEKNUM", "ISERR", "ISLOGICAL",
    "SIGN", "EXP", "LN", "LOG", "LOG10", "QUOTIENT", "FACT", "COMBIN", "PERMUT", "RADIANS", "DEGREES", "SIN", "COS", "TAN", "ASIN", "ACOS", "ATAN", "ATAN2", "ODD", "EVEN", "ISODD", "ISEVEN",
    "EFFECT", "NOMINAL", "YEARFRAC", "ISOWEEKNUM", "WEEKDAY", "DAYS360", "CHAR", "CODE", "UNICHAR", "UNICODE", "CLEAN", "FIXED", "DOLLAR", "NUMBERVALUE", "T", "ISNONTEXT", "ERROR.TYPE"]);

  // 모르는 함수(매크로 사용자 함수 등)·읽지 못하는 수식(외부 통합 문서 참조 등) - 엑셀이 마지막에 계산한 값을 둔다
  // ---------------------------------------------------------------- LAMBDA (엑셀 365) - 값으로 넘기는 함수. MAP·BYROW·BYCOL·REDUCE·SCAN·MAKEARRAY·GROUPBY 가 부르고,
  // LET 이름·이름 정의(이름 관리자 사용자 함수 =세후(금액))에 담으면 f(값) 으로 부른다 - sheet_calc.py 와 같은 규칙
  /** 1×1 배열은 값, 더 크면 #CALC!(배열의 배열은 안 된다) */
  function scalar(v) { if (v instanceof Rng) { if (v.vals.length !== 1) throw new FErr("#CALC!"); v = v.vals[0]; } if (v instanceof FErr) throw v; return v; }
  function lamArg(c, A, i, sh) { const f = i < A.length ? c.ev(A[i], sh) : null; if (!(f instanceof Lam)) throw new FErr("#VALUE!"); return f; }
  function reduceF(scan) {
    return (c, A, sh) => {
      let acc = opt(c, A, 0, sh, 0); const arr = c.area(A[1], sh), lam = lamArg(c, A, 2, sh), out = arr.rows.map((row) => row.map((v) => (acc = scalar(c.call(lam, [acc, v], sh)))));
      return scan ? new Rng(out) : acc;
    };
  }
  Object.assign(FUNCS, {
    LAMBDA: (c, A) => { if (!A.length || A.slice(0, -1).some((a) => a[0] !== "name")) throw new FErr("#VALUE!"); return new Lam(A.slice(0, -1).map((a) => a[1]), A[A.length - 1], [...c.scope]); },
    MAP: (c, A, sh) => {
      if (A.length < 2) throw new FErr("#VALUE!");
      const f = lamArg(c, A, A.length - 1, sh), arrs = A.slice(0, -1).map((a) => c.area(a, sh)), h = arrs[0].rows.length, w = arrs[0].rows[0].length;
      if (arrs.some((a) => a.rows.length !== h || a.rows[0].length !== w)) throw new FErr("#VALUE!");
      return new Rng(Array.from({ length: h }, (_, i) => Array.from({ length: w }, (_, j) => cellv(() => scalar(c.call(f, arrs.map((a) => a.rows[i][j]), sh))))));
    },
    BYROW: (c, A, sh) => { const rows = c.area(A[0], sh).rows, lam = lamArg(c, A, 1, sh); return new Rng(rows.map((r) => [cellv(() => scalar(c.call(lam, [new Rng([r])], sh)))])); },
    BYCOL: (c, A, sh) => { const rows = c.area(A[0], sh).rows, lam = lamArg(c, A, 1, sh); return new Rng([rows[0].map((_, j) => cellv(() => scalar(c.call(lam, [new Rng(rows.map((r) => [r[j]]))], sh))))]); },
    REDUCE: reduceF(false), SCAN: reduceF(true),
    MAKEARRAY: (c, A, sh) => {
      const h = Math.trunc(toNum(c.one(A, 0, sh))), w = Math.trunc(toNum(c.one(A, 1, sh))), lam = lamArg(c, A, 2, sh);
      if (h < 1 || w < 1) throw new FErr("#VALUE!"); if (h * w > 100000) throw new FErr("#NUM!");
      return new Rng(Array.from({ length: h }, (_, i) => Array.from({ length: w }, (_, j) => cellv(() => scalar(c.call(lam, [i + 1, j + 1], sh))))));
    },
  });

  // ---------------------------------------------------------------- 수식형 요약 GROUPBY·PIVOTBY (엑셀 365) - sheet_calc.py 와 같은 규칙. 집계는 함수 이름(SUM, 파일에는 _xleta.SUM) 또는 LAMBDA
  const AGG = new Set(["SUM", "AVERAGE", "COUNT", "COUNTA", "MAX", "MIN", "MEDIAN", "PRODUCT"]);
  function aggFn(c, n, sh) { const nm = n[0] === "name" ? n[1].replace(/^_XLETA\./, "") : null; if (AGG.has(nm)) return nm; const f = c.ev(n, sh); if (!(f instanceof Lam)) throw new FErr("#VALUE!"); return f; }
  function agg(c, fn, vals, sh) {
    const arr = new Rng(vals.length ? vals.map((v) => [v]) : [[null]]);
    try { return fn instanceof Lam ? scalar(c.call(fn, [arr], sh)) : FUNCS[fn](c, [["arr", arr]], sh); } catch (e) { if (e instanceof FErr) return e; throw e; }
  }
  /** 머리글 인수(생략 = 값 첫 줄이 글이고 둘째 줄이 숫자면 1) → [자료 첫 줄이 머리글인가, 결과에 머리글을 보이나]. 0 없음 · 1 있음 · 2 없음(만들어 보임) · 3 있음(보임) */
  function fields(c, A, iHdr, vals, sh) {
    let hdr = opt(c, A, iHdr, sh, null);
    if (hdr == null) hdr = vals.length > 1 && typeof vals[0][0] === "string" && isNum(vals[1][0]) ? 1 : 0;
    hdr = Math.trunc(toNum(hdr));
    if (![0, 1, 2, 3].includes(hdr)) throw new FErr("#VALUE!");
    return [hdr === 1 || hdr === 3, hdr === 2 || hdr === 3];
  }
  /** 머리글 - 자료 첫 줄, 없으면 만든 이름(Row Field 1 · Column Field 1 · Value 1, 엑셀과 같게) */
  const names = (has, rows, w, label) => (has ? rows[0].map((v) => (v == null ? "" : v)) : Array.from({ length: w }, (_, i) => `${label} ${i + 1}`));
  /** 정렬 인수(한 값 또는 배열, 생략 = 1) → [단계별 내림차순인가, 값 정렬 [값 열, 내림차순인가] 또는 null]. ±n ≤ 키 열 수는 그 단계의 키(나머지 단계는 오름차순),
   *  그보다 크면 값 열 - 값 열은 혼자만(배열에 섞으면 #VALUE!). 0 은 #VALUE!(엑셀과 같게) */
  function sorts(c, A, i, sh, kw, vw) {
    const ks = i >= A.length || (A[i][0] === "lit" && A[i][1] == null) ? [1] : [].concat(...c.area(A[i], sh).rows).map((v) => Math.trunc(toNum(v)));
    const desc = Array(kw).fill(false); let val = null;
    for (const s of ks) {
      if (!s || Math.abs(s) > kw + vw) throw new FErr("#VALUE!");
      if (Math.abs(s) > kw) { if (ks.length > 1) throw new FErr("#VALUE!"); val = [Math.abs(s) - kw - 1, s < 0]; } else desc[Math.abs(s) - 1] = s < 0;
    }
    return [desc, val];
  }
  /** 필드(행 또는 열) → 줄 [보이는 키, 행 번호들, 소계·합계인가]. 단계마다 묶어 키로 정렬하고(desc), 값 정렬(val)이면 그 묶음의 집계값(score)으로 다시 - 같은 값은 키 순서.
   *  소계는 1 ~ |깊이|-1 단계, 합계는 맨 뒤(깊이 음수면 소계·합계가 묶음 앞). innerOnly: 소계 없는 바깥 단계는 값으로 정렬하지 않는다(PIVOTBY 열, 엑셀과 같게) */
  function tree(keys, idx, depth, desc, val, score, innerOnly) {
    const kw = keys[0].length, d = Math.abs(depth);
    if (d > kw) throw new FErr("#VALUE!");
    const cols = Array.from({ length: kw }, (_, lv) => keys.map((r) => [r[lv]]));
    const rec = (lv, ids, pre) => {
      let gs = sortRows(groups(cols[lv], ids), [[(g) => g[0][0], desc[lv]]]);
      if (val && (!innerOnly || lv === kw - 1 || lv < d - 1)) gs = sortRows(gs, [[(g) => score(g[1], val[0]), val[1]]]);
      const out = [];
      for (const [[k], ks] of gs) {
        if (lv === kw - 1) { out.push([[...pre, k], ks, false]); continue; }
        const sub = lv < d - 1 ? [[[...pre, k, ...Array(kw - lv - 1).fill("")], ks, true]] : [], kids = rec(lv + 1, ks, [...pre, k]);
        out.push(...(depth < 0 ? [...sub, ...kids] : [...kids, ...sub]));
      }
      return out;
    };
    let out = rec(0, idx, []);
    if (depth) { const tot = [[d === 1 ? "Total" : "Grand Total", ...Array(kw - 1).fill("")], idx.slice(), true]; out = depth < 0 ? [tot, ...out] : [...out, tot]; }
    return out;
  }
  function picked(c, A, i, n, sh) {  // 거르기 배열(행마다 참·거짓) → 남길 행 번호
    if (i >= A.length || (A[i][0] === "lit" && A[i][1] == null)) return [...Array(n).keys()];
    const f = c.area(A[i], sh).rows; if (f.length !== n) throw new FErr("#VALUE!");
    return [...Array(n).keys()].filter((k) => truthy(f[k][0]));
  }
  function groups(rows, idx) {  // 같은 키(대소문자 무시)끼리 - 처음 나온 순서, [보이는 키, 행 번호들]
    const seen = new Map(), out = [];
    for (const k of idx) { const key = rows[k].map(ukey).join("|"); if (!seen.has(key)) { const g = [rows[k].map((v) => (v == null ? "" : v)), []]; seen.set(key, g); out.push(g); } seen.get(key)[1].push(k); }
    return out;
  }
  Object.assign(FUNCS, {
    GROUPBY: (c, A, sh) => {  // GROUPBY(행 필드, 값, 함수, [머리글], [합계 깊이 1 - 2 이상은 소계], [정렬 1 - 배열이면 단계별], [거르기])
      let keys = c.area(A[0], sh).rows, vals = c.area(A[1], sh).rows; const fn = aggFn(c, A[2], sh);
      if (keys.length !== vals.length) throw new FErr("#VALUE!");
      const [has, show] = fields(c, A, 3, vals, sh), kw = keys[0].length, vw = vals[0].length, kh = names(has, keys, kw, "Row Field"), vh = names(has, vals, vw, "Value");
      if (has) { keys = keys.slice(1); vals = vals.slice(1); }
      const depth = Math.trunc(toNum(opt(c, A, 4, sh, 1))), [desc, val] = sorts(c, A, 5, sh, kw, vw), idx = picked(c, A, 6, keys.length, sh);
      if (!idx.length) throw new FErr("#CALC!");
      const v = (ks, j) => agg(c, fn, ks.map((i) => vals[i][j]), sh);
      const out = tree(keys, idx, depth, desc, val, v, false).map(([k, ks]) => [...k, ...Array.from({ length: vw }, (_, j) => v(ks, j))]);
      return new Rng(show ? [[...kh, ...vh], ...out] : out);
    },
    PIVOTBY: (c, A, sh) => {  // PIVOTBY(행 필드, 열 필드, 값, 함수, [머리글], [행 합계 1], [행 정렬 1], [열 합계 1], [열 정렬 1], [거르기]) - 필드·값 모두 여러 열 가능
      // 열 머리글은 열 필드 수만큼의 줄, 값이 여럿이면 열마다 값 수만큼 칸(이때 합계·소계 열은 빈 칸 - 엑셀과 같게)
      let rk = c.area(A[0], sh).rows, ck = c.area(A[1], sh).rows, vals = c.area(A[2], sh).rows; const fn = aggFn(c, A[3], sh);
      if (!(rk.length === ck.length && ck.length === vals.length)) throw new FErr("#VALUE!");
      const [has, show] = fields(c, A, 4, vals, sh), rw = rk[0].length, cw = ck[0].length, vw = vals[0].length;
      const rh = names(has, rk, rw, "Row Field"), ch = names(has, ck, cw, "Column Field"), vh = names(has, vals, vw, "Value");
      if (has) { rk = rk.slice(1); ck = ck.slice(1); vals = vals.slice(1); }
      const rd = Math.trunc(toNum(opt(c, A, 5, sh, 1))), cd = Math.trunc(toNum(opt(c, A, 7, sh, 1))), [rdesc, rval] = sorts(c, A, 6, sh, rw, vw), [cdesc, cval] = sorts(c, A, 8, sh, cw, vw);
      const idx = picked(c, A, 9, rk.length, sh);
      if (!idx.length) throw new FErr("#CALC!");
      const v = (ks, j) => agg(c, fn, ks.map((i) => vals[i][j]), sh);
      const rows = tree(rk, idx, rd, rdesc, rval, v, false), cols = tree(ck, idx, cd, cdesc, cval, v, true);
      const cell = (r, col, j) => { if (col[2] && vw > 1) return ""; const s = new Set(col[1]), both = r[1].filter((i) => s.has(i)); return both.length ? v(both, j) : ""; };
      const each = (f) => [].concat(...cols.map((col) => Array.from({ length: vw }, (_, j) => f(col, j))));
      const blank = Array(rw).fill(""), out = show ? [[...blank, ch.map(toStr).join(", "), ...Array(cols.length * vw - 1).fill("")]] : [];
      for (let lv = 0; lv < cw; lv++) out.push([...blank, ...each((col) => col[0][lv])]);
      if (show) out.push([...rh, ...each((_, j) => vh[j])]);
      for (const r of rows) out.push([...r[0], ...each((col, j) => cell(r, col, j))]);
      return new Rng(out);
    },
  });
  function unknownName(f, c, sh) { try { return tokenize(f.replace(/^=/, "")).some((t) => t[0] === "name" && !c.named(t[1].toUpperCase(), sh)); } catch (e) { return true; } }  // 정의를 모르는 이름(names 없이 가져온 문서)
  function unknownFn(f) { try { const src = f.replace(/^=/, ""); parse(src); return tokenize(src).some((t) => t[0] === "fn" && !FUNCS[t[1]]); } catch (e) { return true; } }
  /** 수식 칸 v 쓰기(전체 길 · 부분 길 같은 루프) - 모든 수식 칸 c.cell(부분 길이면 memo 에 다 있다) → 옛 값 유지 규칙 → raw.v. 바뀐 칸 수. F = 부분 길이 모아 둔 수식 칸(문서 순서 그대로 - 없으면 여기서 모은다) */
  function writeBack(doc, c, F) {
    let changed = 0; const noTables = !(doc.sheets || []).some((s) => s.tables && s.tables.length);
    if (!F) { F = []; for (const sh of doc.sheets || []) for (const [k, raw] of Object.entries(sh.cells || {})) if (raw && typeof raw === "object" && raw.f) F.push(sh, k, raw); }
    for (let i = 0; i < F.length; i += 3) {
      const sh = F[i], k = F[i + 1], raw = F[i + 2];
      if (c.keep && c.keep(sh, k, raw)) continue;
      if (farKept(raw)) continue;
      if (raw.farRef !== undefined) delete raw.farRef;  // 낡은 표지(글이 바뀜 · 값 없음) - 버리고 보통 수식(계산값으로 굳지 않게)
      let v = c.cell(sh, k); if (c.pend.size && c.pend.has(sh.id + "!" + k)) continue;  // VBA 결과를 기다리는 칸 - 지금 값을 그대로(결과가 오면 다시 계산)
      v = v instanceof FErr ? v.code : v;
      if (v === "#NAME?" && raw.v != null && raw.v !== "#NAME?" && (unknownFn(raw.f) || unknownName(raw.f, c, sh))) continue;  // 매크로(VBA) 사용자 함수·정의를 모르는 이름 - 엑셀이 마지막에 계산한 값을 그대로
      if (v === "#REF!" && noTables && raw.f.includes("[") && raw.v != null && raw.v !== "#REF!") continue;  // 표 정의 없이 가져온 옛 문서의 구조적 참조 - 엑셀 값을 그대로
      if (raw.v !== v) { raw.v = v; changed++; }
    }
    return changed;
  }
  /** 모든 탭의 수식 칸 v 를 계산값으로 - 바뀐 칸 수.
   *  opt.keep(탭, 칸, raw) 가 참인 수식 칸은 다시 계산하지 않고 저장된 v 를 그대로 쓴다(엑셀 수동 계산 - 고친 칸만 · 시트 계산 Shift+F9 - 다른 탭은 그대로)
   *  opt.retain(화면) - 끝난 계산기를 남기고(조건부 서식 · 조각 계산), 의존 기록을 남겨 다음 recalc 는 바뀐 칸에 기대는 수식만 다시 계산한다(부분 길 - incRecalc).
   *  부분 길은 언제나 전체 재계산과 같은 결과여야 한다 - 조금이라도 의심스러우면 전체로 떨어진다(API.incStat.why). API.incOff = 부분 길 끄개(남긴 상태도 건드리지 않는다) */
  function recalc(doc, opt) {
    KEPT = null;  // 문서가 바뀐다 - 남긴 계산기는 낡았다(아래 retain)
    const t0 = clock(), keep = (opt && opt.keep) || null, retain = !!(opt && opt.retain), off = !!API.incOff;
    let why = off ? "incOff" : keep ? "keep" : !retain ? "retain 아님" : !INCST ? "앞 계산: " + INCWHY : null;
    if (!why) {
      const ref = API.incVerify ? JSON.parse(JSON.stringify(doc)) : null;  // 검증 모드(시험 전용) - 계산 전 사본을 전체 계산해 견준다
      const r = incRecalc(doc, INCST, t0);
      if (typeof r === "number") { if (ref) incCheck(doc, ref, r); return r; }
      why = r;
    }
    if (!off) INCST = null;
    const rec = retain && !keep && !off, c = new Calc(doc);
    c.keep = keep; if (rec) c.drec = new DepIx();
    const ix = c.drec, changed = writeBack(doc, c), st = { shape: 0 }, n = syncSpill(doc, c, st);
    c.drec = null; c.dtop = null;  // 기록은 recalc 안에서만(조건부 서식 · 조각 계산은 적지 않는다)
    const clean = retain && !keep && !c.pend.size && !c.cyc && !c.rolls && !c.oddN() && !st.shape;
    if (clean) KEPT = { doc, c };
    if (rec) {
      if (!clean) INCWHY = c.pend.size ? "VBA 대기" : c.cyc ? "순환" : c.rolls ? "미리 계산 되돌림" : c.odd ? "계산 순서" : "넘친 칸 모양";
      else { const I = incState(doc, c, ix); if (I.hmax > HCAP) INCWHY = "사슬 깊음 " + I.hmax; else INCST = I; }
    } else if (!off) INCWHY = keep ? "keep" : "retain 아님";
    API.incStat = { path: "full", why, d: null, ms: clock() - t0 };
    return changed + n;
  }
  // ---- 부분 재계산(recalc retain) - 깨끗하게 끝난 전체 재계산(남김 조건 그대로)의 계산기 · 의존 색인 · 입력 서명 · 구조 서명을 남긴다(INCST - forget 은 건드리지 않는다 · setVba · 다른 recalc 는 버린다).
  // 다음 recalc 는 서명으로 바뀐 칸을 찾고(문서 객체가 달라도 - 실행 취소) 그 칸을 읽는 수식과 그 추이적 폐포만 다시 계산한 뒤, 전체 길과 같은 쓰기 루프를 돈다.
  // 입력 서명(칸 키 → 서명): 수식 = FSig(수식 글 · da · sp) · 넘친 칸 = SSig(기준 칸) · 값 없는 칸(서식만 · null) = 표지(없는 칸과 값이 같다 - 키는 탭 크기에 든다) · 상수 = 값 그대로(=== 로 형까지).
  // 비교는 칸 raw 와 필드끼리(sigSame) - 수식 글을 이어 붙인 새 글을 만들지 않는다(같은 문서 객체면 글 비교도 같은 글 하나)
  const SIG_N = "\u0000N", SIG_E = "\u0000E";
  class FSig { constructor(raw) { this.f = raw.f; this.da = !!raw.da; this.sp = raw.sp || null; this.fr = farKept(raw); } }
  class SSig { constructor(raw) { this.sp = raw.sp; } }
  const clock = () => (typeof performance !== "undefined" && performance.now ? performance.now() : Date.now());
  function sigOf(raw) {
    if (raw === undefined || raw === null) return SIG_N;
    if (typeof raw !== "object") return typeof raw === "string" && raw.charCodeAt(0) === 0 ? "\u0000C" + raw : raw;
    if (raw.f) return new FSig(raw);
    if (raw.sp) return new SSig(raw);
    const v = raw.v;
    if (v === undefined || v === null) return SIG_E;
    return typeof v === "string" && v.charCodeAt(0) === 0 ? "\u0000C" + v : v;
  }
  /** 옛 서명 o 와 지금 칸 raw 가 같은가 */
  function sigSame(o, raw) {
    if (o instanceof FSig) return !!raw && typeof raw === "object" && !!raw.f && raw.f === o.f && !!raw.da === o.da && (raw.sp || null) === o.sp && farKept(raw) === o.fr;
    if (o instanceof SSig) return !!raw && typeof raw === "object" && !raw.f && !!raw.sp && raw.sp === o.sp;
    if (raw && typeof raw === "object" && (raw.f || raw.sp)) return false;
    return sigOf(raw) === o;
  }
  const sigF = (s) => s instanceof FSig;
  const sigSp = (s) => s instanceof SSig || (s instanceof FSig && !!s.sp);
  /** 넘칠 수 있는 기준 칸인가(동적 배열 · da · INDEX · XLOOKUP - Calc.anchorList 와 같은 판정) */
  const rawAnchor = (raw) => !!raw.da || pcFlags(String(raw.f).replace(/^=/, "")).dyn || pcFlags(String(raw.f).replace(/^=/, "")).soft;
  const sigAnchor = (s) => s instanceof FSig && rawAnchor(s);
  /** 값으로 견줄 것 - 값 없는 칸 · 없는 칸은 같다(서명 객체는 바뀐 칸에서만 견주므로 늘 다름) */
  const sigV = (s) => (s === undefined || s === SIG_N || s === SIG_E ? undefined : s);
  /** 계산이 읽는 문서 수준 설정 - 탭(id · 이름 · 순서 · 탭 이름 정의 · 표 · 숨긴 행 · 필터로 가린 행) · 문서 이름 정의 */
  const structSig = (doc) => JSON.stringify([(doc.sheets || []).map((s) => [s.id, s.name, s.names || null, s.tables || null, s.hiddenRows || null, s.filter ? s.filter.rows || null : null]), doc.names || null]);
  function dimScan(cells) { let rr = 0, cc = 0; for (const k of Object.keys(cells || {})) { const p = parseRef(k); if (p) { rr = Math.max(rr, p[0] + 1); cc = Math.max(cc, p[1] + 1); } } return [rr, cc]; }
  /** 탭 크기에 기대는 수식이 있는 탭은 크기를 남긴다(다음 비교) */
  function dimKeep(doc, I) { for (const sh of doc.sheets || []) { const m = I.ix.Dm.get(sh.id); if (m && m.size && !I.dims.has(sh.id)) I.dims.set(sh.id, dimScan(sh.cells)); } }
  function incState(doc, c, ix) {
    const sig = new Map(); let nf = 0;
    for (const sh of doc.sheets || []) { const m = new Map(), cells = sh.cells || {}; for (const k of Object.keys(cells)) { const s = sigOf(cells[k]); m.set(k, s); if (sigF(s)) nf++; } sig.set(sh.id, m); }
    let hmax = 0; for (const h of ix.H.values()) if (h > hmax) hmax = h;
    const I = { c, ix, sig, nf, hmax, dims: new Map(c.dims), struct: structSig(doc) };
    dimKeep(doc, I);
    return I;
  }
  // 의존 사슬 높이 상한 - 이보다 깊으면 전체 계산 자체가 계산 순서에 따라 스택 넘침(#VALUE! · #NAME?)을 낼 수 있어(실측: 일정표 꼴 수식 사슬 약 310 칸에서 넘침)
  // 부분 길(다른 순서 · 얕은 재귀)과 같은 결과를 보장할 수 없다 - 부분 길을 쓰지 않는다. 실제 일정표 최대 39
  const HCAP = 100;
  let INCST = null, INCWHY = "처음";
  /** 부분 길 - 성공하면 바뀐 칸 수(전체 길과 같은 뜻), 전체로 떨어지면 그 까닭(글). 문서는 쓰기 루프 앞에서는 건드리지 않는다 */
  function incRecalc(doc, I, t0) {
    const c = I.c, ix = I.ix, sheets = doc.sheets || [];
    if (structSig(doc) !== I.struct) return "구조";
    ix.flush();
    // 1) 바뀐 칸 - [탭 id, 칸, 옛 서명, 새 서명(없어지면 undefined)]
    const ch = [], nd = new Map(), redo = new Set(), F = [], keyCh = new Set(), fCh = new Set(); let spN = 0;
    for (const sh of sheets) {
      const M = I.sig.get(sh.id), cells = sh.cells || {}, d0 = I.dims.get(sh.id), dm = d0 ? [d0[0], d0[1]] : null; let seen = 0;
      if (!M) return "구조";
      if (dm) nd.set(sh.id, dm);
      const ks = Object.keys(cells);
      for (let j = 0; j < ks.length; j++) {
        const k = ks[j], raw = cells[k], o = M.get(k);
        if (raw && typeof raw === "object") { if (raw.sp) spN++; if (raw.f) F.push(sh, k, raw); }
        if (o === undefined) { const s = sigOf(raw); ch.push([sh.id, k, undefined, s]); keyCh.add(sh.id); if (sigF(s)) fCh.add(sh.id); if (dm) { const p = parseRef(k); if (p) { dm[0] = Math.max(dm[0], p[0] + 1); dm[1] = Math.max(dm[1], p[1] + 1); } } }
        else { seen++; if (!sigSame(o, raw)) { const s = sigOf(raw); ch.push([sh.id, k, o, s]); if (sigF(o) || sigF(s)) fCh.add(sh.id); } }
      }
      if (seen !== M.size) for (const [k, o] of M) if (!(k in cells)) { ch.push([sh.id, k, o, undefined]); keyCh.add(sh.id); if (sigF(o)) fCh.add(sh.id); if (dm) { const p = parseRef(k); if (p && (p[0] + 1 >= d0[0] || p[1] + 1 >= d0[1])) redo.add(sh.id); } }
    }
    const byId = new Map(sheets.map((s) => [s.id, s])), t1 = clock();
    for (const sid of redo) nd.set(sid, dimScan(byId.get(sid).cells));
    const dimCh = []; for (const [sid, d] of nd) { const o = I.dims.get(sid); if (o[0] !== d[0] || o[1] !== d[1]) dimCh.push(sid); }
    for (const [, , o, s] of ch) if (sigSp(o) || sigSp(s)) return "넘친 칸";
    // 2) 없어진 수식 칸 · 더럽힘 집합 D(바뀐 수식 칸 + 바뀐 칸을 읽는 수식 + 크기가 바뀐 탭의 크기 의존 + 늘 다시 계산 → 추이적 폐포)
    const gone = [], D = new Set(), Q = []; let ops = 0, nf = I.nf;
    for (const [sid, k, o, s] of ch) { const was = sigF(o), now = sigF(s); if (was && !now) gone.push(sid + "!" + k); nf += (now ? 1 : 0) - (was ? 1 : 0); }
    for (const id of gone) { const e = c.extent.get(id); if (e && e[0] * e[1] > 1) return "넘침 기준 칸"; ix.drop(id); }
    const hit = (id) => { if (!D.has(id)) { D.add(id); Q.push(id); } };
    for (const [sid, k, o, s] of ch) {
      if (sigF(s)) hit(sid + "!" + k);
      if (sigV(o) !== sigV(s)) { const p = parseRef(k); if (p) { ops += ix.look(ix.sx(sid), p[0], p[1], hit); if (sigAnchor(o) || sigAnchor(s)) ops += ix.anch(ix.sx(sid), p[0], p[1], hit); } }
    }
    for (const sid of dimCh) { const m = ix.Dm.get(sid); if (m) for (const id of m) hit(id); }
    for (const id of ix.W) hit(id);
    const lim = Math.max(256, Math.floor(nf * 0.3));
    while (Q.length) {
      if (D.size > lim) return "D 큼";
      if (ops > 4e6) return "조회 많음";
      const id = Q.pop(), i = id.lastIndexOf("!"), sid = id.slice(0, i), k = id.slice(i + 1), p = parseRef(k);
      if (!p) continue;
      ops += ix.look(ix.sx(sid), p[0], p[1], hit);
      const sh = byId.get(sid), raw = sh && (sh.cells || {})[k];
      if (raw && typeof raw === "object" && raw.f && rawAnchor(raw)) ops += ix.anch(ix.sx(sid), p[0], p[1], hit);
    }
    if (D.size > lim) return "D 큼";
    const t2 = clock();
    // 3) 넘침이 있는 기준 칸이 다시 계산되면(모양이 바뀔 수 있다) 전체
    for (const id of D) { const e = c.extent.get(id); if (e && e[0] * e[1] > 1) return "넘침 기준 칸"; }
    // 4) D 를 기억에서 지우고 문서에 묶인 기억을 비운 뒤 다시 계산(문서 순서로 - memo 에 없는 수식 칸 모두)
    for (const id of D) { c.memo.delete(id); c.extent.delete(id); c.links.delete(id); c.pend.delete(id); ix.drop(id); }
    for (const id of gone) { c.memo.delete(id); c.extent.delete(id); c.links.delete(id); c.pend.delete(id); ix.H.delete(id); }
    // 탭 크기 기억은 키가 그대로인 탭만 · 넘칠 수 있는 칸 목록은 같은 문서 객체에서 수식 칸이 그대로인 탭만 남긴다(칸 순서 n 이 문서 객체의 키 순서라 새 객체면 버린다)
    for (const sid of [...c.dims.keys()]) if (keyCh.has(sid) || !byId.has(sid)) c.dims.delete(sid);
    if (c.doc !== doc) c.anchors.clear(); else for (const sid of [...c.anchors.keys()]) if (fCh.has(sid) || !byId.has(sid)) c.anchors.delete(sid);
    c.doc = doc; c.sheets = sheets; c.keep = null;
    c.todo.clear(); c.hols.clear(); c.skip.clear(); c.names.clear(); c.trail.length = 0;
    c.busy.clear(); c.at.length = 0; c.ids.length = 0; c.scope = []; c.naming.clear(); c.depth = 0; c.dfr.length = 0; c.dtop = null;
    c.cyc = 0; c.rolls = 0; c.odd = 0; c.oddq.length = 0; c.oddw = null; c.oddp.clear(); c.spn = 0;
    c.drec = ix;
    let miss = 0;
    try {
      for (let i = 0; i < F.length; i += 3) { const sh = F[i], k = F[i + 1], id = sh.id + "!" + k; if (!c.memo.has(id)) { if (!D.has(id)) miss++; c.cell(sh, k); } }
    } finally { c.drec = null; c.dtop = null; }
    for (const id of D) if ((ix.H.get(id) || 0) > HCAP) return "사슬 깊음";
    if (c.cyc) return "순환"; if (c.rolls) return "미리 계산 되돌림"; if (c.oddN()) return "계산 순서"; if (c.pend.size) return "VBA 대기"; if (c.spn) return "넘침 생김"; if (miss) return "기억 빠짐";
    for (const [, a, sid, k] of c.spill.values()) { const s = byId.get(sid), raw = s && (s.cells || {})[k]; if (!raw || typeof raw !== "object" || raw.sp !== a) return "넘친 칸 어긋남"; }
    if (spN !== c.spill.size) return "넘친 칸 어긋남";
    // 5) 전체 길과 같은 쓰기 루프 · 넘친 칸 맞추기(memo 에 다 있다 - 계산은 일어나지 않는다). 넘친 칸도 넘침도 없으면 syncSpill 이 할 일이 없다(건너뜀 - 결과 같음)
    const t3 = clock(), changed = writeBack(doc, c, F), st = { shape: 0 }, n = c.spill.size || spN ? syncSpill(doc, c, st) : 0;
    if (st.shape) return "넘친 칸 모양";  // 앞의 검사로 일어나지 않는다 - 일어나면 상태를 버리고 곧바로 전체 재계산
    // 6) 서명 갱신 · 다시 남기기
    for (const [sid, k, , s] of ch) { const M = I.sig.get(sid); if (s === undefined) M.delete(k); else M.set(k, s); }
    I.nf = nf; for (const [sid, d] of nd) I.dims.set(sid, d);
    dimKeep(doc, I);
    KEPT = { doc, c };
    const t4 = clock();
    API.incStat = { path: "inc", why: null, d: D.size, changed: ch.length, ms: t4 - t0, t: { sig: t1 - t0, dirty: t2 - t1, calc: t3 - t2, write: t4 - t3 } };
    return changed + n;
  }
  /** 검증기 전용 - 휘발 칸(의존 기록 rv - wild() 를 부른 칸: RAND · RANDBETWEEN · NOW · TODAY · VBA 사용자 함수)과 그 칸에서 닿는 칸(읽는 수식의 추이적 폐포 · 넘칠 수 있는 기준 칸의 빈 칸 의존 포함)의 id 집합.
   *  범위 밖 읽기(note 의 칸 키 < 0 - 직접 적은 참조가 색인 한계 너머 =A20000000 · OFFSET · INDIRECT 는 시트 한계를 넘으면 #REF! 라 여기 오지 않는다)로 w 만 붙은 칸은 결정적이라 출발 칸이 아니다(그대로 견준다).
   *  rv 는 그 함수를 부른 칸에만 붙고 읽는 칸에는 전이되지 않는다(부분 길은 D 의 폐포로 다시 계산) - 부분/전체가 서로 다른 난수 · 시각을 쓰니 이 칸들은 값으로 견줄 수 없다.
   *  색인을 읽기만 한다(sx 대신 S.get - 새 탭 번호를 만들지 않는다) */
  function incVolReach(doc, ix) {
    const V = new Set(), Q = []; if (!ix) return V;
    const byId = new Map((doc.sheets || []).map((s) => [s.id, s])), add = (id) => { if (!V.has(id)) { V.add(id); Q.push(id); } };
    for (const id of ix.W) { const f = ix.F.get(id); if (f && f.rv) add(id); }
    while (Q.length) {
      const id = Q.pop(), i = id.lastIndexOf("!"), sid = id.slice(0, i), k = id.slice(i + 1), p = parseRef(k), x = ix.S.get(sid);
      if (!p || x === undefined) continue;
      ix.look(x, p[0], p[1], add);
      const sh = byId.get(sid), raw = sh && (sh.cells || {})[k];
      if (raw && typeof raw === "object" && raw.f && rawAnchor(raw)) ix.anch(x, p[0], p[1], add);
    }
    return V;
  }
  /** 검증 모드(API.incVerify - 시험 · 시나리오 전용) - 계산 전 사본을 새 계산기로 전체 계산해 모든 칸(v · sp)과 반환값을 견준다. 다르면 예외(칸 · 두 값 · 그 칸의 의존 기록).
   *  휘발 칸과 그 칸에서 닿는 칸(incVolReach)은 값 비교에서 빼고, 반환값(바뀐 칸 수)에서도 그 칸들의 몫(계산 전 사본과 달라진 칸 수)을 뺀 뒤 견준다 - 나머지 칸은 그대로 엄격 */
  function incCheck(doc, ref, r) {
    const o0 = JSON.parse(JSON.stringify(ref)), c = new Calc(ref), n = writeBack(ref, c) + syncSpill(ref, c, { shape: 0 }), bad = [];
    const ix = INCST && INCST.ix, V = incVolReach(doc, ix), J = JSON.stringify;
    const vol = (sid, x, k) => V.has(sid + "!" + k) || (!!x && typeof x === "object" && !!x.sp && V.has(sid + "!" + x.sp));
    let dv = 0;
    (doc.sheets || []).forEach((sh, i) => {
      const a = sh.cells || {}, b = (ref.sheets[i] || {}).cells || {}, o = (o0.sheets[i] || {}).cells || {};
      for (const k of new Set([...Object.keys(a), ...Object.keys(b)])) {
        const x = a[k], y = b[k];
        if (vol(sh.id, x, k) || vol(sh.id, y, k)) { dv += (J(x) !== J(o[k]) ? 1 : 0) - (J(y) !== J(o[k]) ? 1 : 0); continue; }
        if (J(x) !== J(y)) bad.push([sh.id + "!" + k, x, y]);
      }
    });
    if (!bad.length && n + dv === r) return;
    const dec =(k) => { const c0 = k % 32768, q = (k - c0) / 32768, r0 = q % 16777216, s = (q - r0) / 16777216; return [...ix.S].find((e) => e[1] === s)[0] + "!" + colName(c0) + (r0 + 1); };
    const deps = (id) => { const f = ix && ix.F.get(id); return f ? { p: ptsOf(f.a).slice(0, 40).map(dec), r: f.e.map((e) => [e.s, e.r1, e.c1, e.r2, e.c2]), d: f.d, w: f.w } : null; };
    throw new Error("부분 재계산 검증 실패 - " + JSON.stringify({ n: [r, n], 휘발몫: dv, 휘발칸: V.size, cells: bad.slice(0, 5).map(([id, x, y]) => ({ id, 부분: x, 전체: y, 의존: deps(id) })) }));
  }
  // ---- 끝난 계산기 남기기(recalc opt.retain) - 조건부 서식 판정(condEval) · 수식 조각 계산(evaluator)이 같은 문서면 새 계산기 대신 이것으로(칸 값 기억 memo 에 모든 수식 칸 값이 있다 - 다시 계산하지 않는다).
  // 새 계산기와 값이 같을 때만 남긴다: 저장값을 쓰는 칸(keep) · VBA 결과 대기(pend) · 순환(cyc) · 미리 계산 되돌림(rolls) · 계산 순서에 기대는 것(odd) · 넘친 칸의 모양이 바뀜(shape -
  // 칸이 생기거나 없어지거나 sp 를 잃음: 계산 중의 칸 읽기 · 탭 크기 기억과 문서가 어긋난다)이 하나라도 있으면 남기지 않는다(전처럼 새 계산기).
  // 문서를 바꾸기 직전에 부르는 쪽이 forget() 으로 버린다(시트 화면 prepDrop) - recalc 를 지나지 않은 변경 뒤에는 남은 것이 없다. recalc · setVba 도 버린다
  let KEPT = null;
  const keptFor = (doc) => (KEPT && doc && KEPT.doc === doc ? KEPT.c : null);
  function forget() { KEPT = null; }
  /** 계산기의 넘친 값 → 칸 {v, sp: 기준 칸}. 더는 넘치지 않는 칸은 비운다(기준 칸 오른쪽·아래이거나 기준이 없어졌으면) - 다른 곳에 복사돼 온 sp 칸은 값만 남긴다.
   *  st.shape = 넘친 칸이 새로 생기거나(전에 sp 가 없던 칸) sp 를 잃은 칸 수(recalc retain 판단) */
  function syncSpill(doc, c, st) {
    let changed = 0;
    for (const sh of doc.sheets || []) {
      const cells = sh.cells || {}, nw = new Map();
      for (const [v, a, sid, k] of c.spill.values()) if (sid === sh.id) nw.set(k, [v, a]);
      for (const [k, raw] of Object.entries(cells)) {
        if (!raw || typeof raw !== "object" || !raw.sp || nw.has(k) || c.pend.has(sh.id + "!" + raw.sp) || c.kept(sh, raw.sp)) continue;  // 기준 칸이 VBA 결과를 기다리거나 다시 계산하지 않는 칸이면 넘친 값을 그대로
        const a = cells[raw.sp], p = parseRef(k), ap = parseRef(raw.sp);
        const gone = !(a && typeof a === "object" && a.f) || (p && ap && p[0] >= ap[0] && p[1] >= ap[1]);
        delete raw.sp;
        if (gone) { delete raw.v; if (!Object.keys(raw).length) delete cells[k]; }
        changed++; if (st) st.shape++;
      }
      for (const [k, [v0, a]] of nw) {
        let raw = cells[k]; if (!raw || typeof raw !== "object") raw = cells[k] = {};
        const v = v0 instanceof FErr ? v0.code : fix(v0);
        if (st && !raw.sp) st.shape++;
        if (raw.v !== v || raw.sp !== a) { raw.v = v; raw.sp = a; changed++; }
      }
    }
    return changed;
  }
  function cell(doc, tab, ref) {
    const sh = (doc.sheets || []).find((s) => s.id === tab || s.name === tab) || (doc.sheets || [])[0]; if (!sh) return null;
    const c = new Calc(doc), raw = (sh.cells || {})[ref];
    const v = raw && typeof raw === "object" && raw.f ? c.cell(sh, ref) : c.value(sh, parseRef(ref)[0], parseRef(ref)[1]);
    return v instanceof FErr ? v.code : v;
  }
  /** 칸의 HYPERLINK 주소(마지막으로 계산된 것) - 없거나 오류면 null */
  function link(doc, tab, ref) {
    const sh = (doc.sheets || []).find((s) => s.id === tab || s.name === tab), raw = sh && (sh.cells || {})[ref];
    if (!raw || typeof raw !== "object" || !raw.f) return null;
    const c = new Calc(doc); c.cell(sh, ref);
    return c.links.get(sh.id + "!" + ref) || null;
  }
  /** VBA 사용자 함수 - compiled = NexaVBA.compile(문서 macros.modules), lib = NexaVBA. WorksheetFunction.X 는 이 계산기 함수로 */
  function setVba(compiled, lib) {
    KEPT = null;  // 사용자 함수가 바뀌면 남긴 계산기의 값이 새 계산기와 다를 수 있다
    INCST = null;  // 부분 재계산 상태도(사용자 함수 칸은 늘 다시 계산하지만 함수 목록 · 본문이 바뀌면 모르는 함수였던 칸도 달라진다)
    if (!compiled) { API.vba = null; return; }
    API.vba = { has: compiled.has, call: compiled.call, lib, ctx: null };
    if (compiled.runtime) compiled.runtime.host.sheetFn = sheetFn(lib, () => API.vba.ctx);
  }
  /** WorksheetFunction.X → 이 계산기 함수. ctx() = {c: Calc, sh} - 없으면(Worker) 빈 문서 문맥(인자는 값뿐이라 결과가 같다) */
  function sheetFn(lib, ctx) {
    return (name, args) => {
      const f = Object.prototype.hasOwnProperty.call(FUNCS, String(name).toUpperCase()) && FUNCS[String(name).toUpperCase()], x = (ctx && ctx()) || blank(); if (!f) throw new lib.Unsupported(`WorksheetFunction.${name} 는 없습니다`);
      const node = (v) => (v instanceof lib.VRange ? ["arr", new Rng(v.rows.map((r) => r.map((x) => (x && typeof x === "object" && x.code ? new FErr(x.code) : x))))] : v instanceof lib.VArr ? ["arr", new Rng(((t) => t.rows ? t.rows : [[t]])(lib.toCell(v)))] : ["lit", v === lib.EMPTY || v === lib.MISSING ? null : v instanceof lib.CVErr ? new FErr(v.code) : v]);
      let r; try { r = f(x.c, args.map(node), x.sh); } catch (e) { if (e instanceof FErr) throw new lib.VErr(1004, `WorksheetFunction.${name}: ${e.code}`); throw e; }
      if (r instanceof Rng) { if (r.vals.length === 1) r = r.vals[0]; else { const a = new lib.VArr([[1, r.rows.length], [1, r.rows[0].length]]); r.rows.forEach((row, i) => row.forEach((x, j) => { a.d[a.at([i + 1, j + 1])] = x == null ? lib.EMPTY : x; })); return a; } }
      if (r instanceof FErr) throw new lib.VErr(1004, `WorksheetFunction.${name}: ${r.code}`);
      return r == null ? lib.EMPTY : r;
    };
  }
  /** 수식 조각 계산(편집 중 F9·선택 미리 보기) - 칸 k 자리에서 src(= 없어도 된다)를 계산한 값(FErr·Rng·Lam 그대로). 문서는 바꾸지 않는다 */
  function evalText(doc, tab, k, src) {
    const sh = (doc.sheets || []).find((s) => s.id === tab || s.name === tab) || (doc.sheets || [])[0]; if (!sh) return new FErr("#REF!");
    return evaluator(doc)(tab, k, src);
  }
  /** 같은 문서에서 수식 조각을 여러 칸 자리에서 계산하는 함수(tab, k, src) → 값 - 계산기 하나를 같이 쓴다(칸 값 기억을 나눠 쓴다 · 화면의 유효성 표지처럼 칸마다 부를 때).
   *  evalText 와 같은 값 - 그 사이 문서를 고치지 않을 때만 쓴다(고쳤으면 새로 만든다). 같은 문서의 남긴 계산기(recalc retain)가 있으면 그것을 쓴다 */
  function evaluator(doc) {
    let c = null;
    return (tab, k, src) => {
      const sh = (doc.sheets || []).find((s) => s.id === tab || s.name === tab) || (doc.sheets || [])[0]; if (!sh) return new FErr("#REF!");
      if (!c) c = keptFor(doc) || new Calc(doc);
      c.at.push(parseRef(k) || [0, 0]); c.ids.push(sh.id + "!" + k);
      try { return c.ev(parseC(String(src).replace(/^=/, "")), sh); } catch (e) { return e instanceof FErr ? e : new FErr("#VALUE!"); } finally { c.at.pop(); c.ids.pop(); }
    };
  }

  // ---------------------------------------------------------------- 조건부 서식 판정(sheet_calc.py cond_eval 과 같은 규칙 - tests/sheetcond_cases.json)
  /** 수식 글의 상대 참조를 dr 행 · dc 열 옮긴다($ 고정 · 따옴표 글은 그대로 · 범위를 벗어나면 #REF!) - 조건부 서식 수식을 칸마다 */
  function shiftRefs(src, dr, dc) {
    const one = (p) => {
      let m = /^(\$?)([A-Za-z]{1,3})(\$?)(\d+)$/.exec(p);
      if (m) { const c = colIndex(m[2]) + (m[1] ? 0 : dc), r = +m[4] + (m[3] ? 0 : dr); return c < 0 || r < 1 ? null : m[1] + colName(c) + m[3] + r; }
      if ((m = /^(\$?)([A-Za-z]{1,3})$/.exec(p))) { const c = colIndex(m[2]) + (m[1] ? 0 : dc); return c < 0 ? null : m[1] + colName(c); }
      if ((m = /^(\$?)(\d+)$/.exec(p))) { const r = +m[2] + (m[1] ? 0 : dr); return r < 1 ? null : m[1] + r; }
      return null;
    };
    let out = "", i = 0;
    while (i < src.length) {
      TOK.lastIndex = i; const m = TOK.exec(src);
      if (!m || TOK.lastIndex === i) return out + src.slice(i);
      i = TOK.lastIndex;
      if (m[4]) { const ps = m[4].split(":").map(one); out += ps.some((p) => p == null) ? "#REF!" : (m[3] || "") + ps.join(":"); }
      else out += m[0];
    }
    return out;
  }
  // ---- 조건부 서식 수식의 틀 - 규칙 수식을 한 번만 구문 분석하고, 칸 (dr, dc) 마다는 상대 좌표만 옮긴 트리를 만든다.
  // 칸마다 만든 트리 = parse(shiftRefs(src, dr, dc)) 와 같은 것(바뀌는 참조 노드와 그 조상만 새로 · 나머지는 틀 것을 같이 쓴다 - 계산은 트리를 고치지 않는다).
  // 틀을 만들지 않는(옛 길 - 칸마다 shiftRefs + parse) 수식: 구문 오류 · 넘친 범위 참조 A1#(shiftRefs 가 '#' 뒤를 옮기지 않는다) · 참조 바로 앞이 숫자나 '.'(옮긴 글이 지수 1E5 로 붙을 수 있다) · 모르는 노드.
  // 칸 하나만 옛 길: 옮긴 열이 세 글자(ZZZ)를 넘을 때(옮긴 글이 참조로 읽히지 않는다). 시트 밖(행 < 1 · 열 < A)은 shiftRefs 처럼 그 참조를 #REF! 로.
  const CFT = new Map(), CFT_MAX = 4000, CF_OLD = { old: true }, CF_COLMAX = 18277;
  function cfTemplate(src) {
    let t = CFT.get(src); if (t !== undefined) return t;
    if (CFT.size >= CFT_MAX) CFT.clear();
    try { t = cfBuild(src); } catch (e) { t = null; }
    CFT.set(src, t); return t;
  }
  function cfBuild(src) {
    const specs = []; let i = 0;
    while (i < src.length) {
      TOK.lastIndex = i; const m = TOK.exec(src);
      if (!m || TOK.lastIndex === i) return null;
      i = TOK.lastIndex;
      if (!m[4]) continue;
      if (src[i] === "#" && !m[4].includes(":")) return null;
      if (m.index > 0 && /[0-9.]/.test(src[m.index - 1])) return null;
      const ends = m[4].split(":").map((p) => {
        let q = /^(\$?)([A-Za-z]{1,3})(\$?)(\d+)$/.exec(p);
        if (q) return { k: "cell", ca: !!q[1], c: colIndex(q[2]), ra: !!q[3], r: +q[4] };
        if ((q = /^(\$?)([A-Za-z]{1,3})$/.exec(p))) return { k: "col", ca: !!q[1], c: colIndex(q[2]) };
        if ((q = /^(\$?)(\d+)$/.exec(p))) return { k: "row", ra: !!q[1], r: +q[2] };
        return null;
      });
      if (ends.some((e) => !e) || new Set(ends.map((e) => e.k)).size !== 1) return null;
      specs.push({ k: ends[0].k, ends, fixed: ends.every((e) => (e.k !== "row" ? e.ca : true) && (e.k !== "col" ? e.ra : true)) });
    }
    const ast = parse(src);
    let n = 0;
    const comp = (node) => {
      if (!Array.isArray(node)) throw new Error("cf");
      const h = node[0];
      if (h === "ref" || h === "range" || h === "spill") {
        const s = specs[n++]; if (!s || h === "spill") throw new Error("cf");
        if (JSON.stringify(cfNode(s, node[1], 0, 0)) !== JSON.stringify(node)) throw new Error("cf");
        if (s.fixed) return null;
        const tab = node[1]; return (dr, dc) => cfNode(s, tab, dr, dc);
      }
      if (h === "lit" || h === "err" || h === "name" || h === "sref" || h === "arr") return null;
      if (h === "bin") { const a = comp(node[2]), b = comp(node[3]); return a || b ? (dr, dc) => ["bin", node[1], a ? a(dr, dc) : node[2], b ? b(dr, dc) : node[3]] : null; }
      if (h === "span") { const a = comp(node[1]), b = comp(node[2]); return a || b ? (dr, dc) => ["span", a ? a(dr, dc) : node[1], b ? b(dr, dc) : node[2]] : null; }
      if (h === "neg" || h === "pct") { const a = comp(node[1]); return a ? (dr, dc) => [h, a(dr, dc)] : null; }
      if (h === "fn") {
        const fs = node[2].map(comp); if (!fs.some(Boolean)) return null;
        const nm = node[1], args = node[2];
        return (dr, dc) => ["fn", nm, args.map((x, j) => (fs[j] ? fs[j](dr, dc) : x))];
      }
      throw new Error("cf");
    };
    const f = comp(ast); if (n !== specs.length) return null;
    return { ast, f };
  }
  /** 참조 하나를 (dr, dc) 옮긴 노드 - parse(shiftRefs 한 글) 와 같다. 시트 밖이면 ["err", "#REF!"] · 옮긴 글이 참조로 읽히지 않으면 CF_OLD 를 던진다 */
  function cfNode(s, tab, dr, dc) {
    const e = s.ends.map((p) => ({ c: p.k === "row" ? 0 : p.c + (p.ca ? 0 : dc), r: p.k === "col" ? 1 : p.r + (p.ra ? 0 : dr) }));
    if (e.some((p) => p.c < 0 || p.r < 1)) return ["err", "#REF!"];
    if (e.some((p) => p.c > CF_COLMAX)) throw CF_OLD;
    const a = e[0], b = e[e.length - 1];
    if (s.k === "col") return ["range", tab, 0, a.c, -1, b.c];
    if (s.k === "row") return ["range", tab, a.r - 1, 0, b.r - 1, -1];
    return e.length > 1 ? ["range", tab, Math.min(a.r, b.r) - 1, Math.min(a.c, b.c), Math.max(a.r, b.r) - 1, Math.max(a.c, b.c)] : ["ref", tab, a.r - 1, a.c];
  }
  /** 틀 → 칸 (dr, dc) 의 트리(옛 길이 필요하면 null) */
  function cfTree(t, dr, dc) {
    if (!t.f) return t.ast;
    try { return t.f(dr, dc); } catch (e) { if (e === CF_OLD) return null; throw e; }
  }
  const CF_ICON_N = { "3Arrows": 3, "3ArrowsGray": 3, "3Flags": 3, "3TrafficLights1": 3, "3TrafficLights2": 3, "3Signs": 3, "3Symbols": 3, "3Symbols2": 3, "3Stars": 3, "3Triangles": 3,
    "4Arrows": 4, "4ArrowsGray": 4, "4RedToBlack": 4, "4Rating": 4, "4TrafficLights": 4, "5Arrows": 5, "5ArrowsGray": 5, "5Rating": 5, "5Quarters": 5, "5Boxes": 5 };
  const CF_CUTS = { 3: [33, 67], 4: [25, 50, 75], 5: [20, 40, 60, 80] };
  const cfMix = (a, b, t) => "#" + [1, 3, 5].map((i) => Math.round(parseInt(a.slice(i, i + 2), 16) * (1 - t) + parseInt(b.slice(i, i + 2), 16) * t).toString(16).padStart(2, "0")).join("").toUpperCase();
  function cfPctl(xs, p) { const s = [...xs].sort((a, b) => a - b), k = (s.length - 1) * p, f = Math.floor(k); return f + 1 < s.length ? s[f] + (s[f + 1] - s[f]) * (k - f) : s[f]; }
  function cfStyle(st) {
    const o = {}; if (!st) return o;
    for (const k of ["fill", "color", "b", "i", "u", "strike"]) if (st[k]) o[k] = st[k];
    if (st.bd) o.cfBd = st.bd;
    return o;
  }
  /** 날짜 칸(일련번호)이 기간에 드나 - 주는 일요일부터(엑셀 기본) */
  function cfPeriod(p, d, T) {
    const ws = T - ((T + 6) % 7), ym = (n) => { const x = new Date(DAY0 + n * 864e5); return x.getUTCFullYear() * 12 + x.getUTCMonth(); }, m = ym(d) - ym(T);
    return { today: d === T, yesterday: d === T - 1, tomorrow: d === T + 1, last7Days: d >= T - 6 && d <= T, thisWeek: d >= ws && d < ws + 7, lastWeek: d >= ws - 7 && d < ws,
      nextWeek: d >= ws + 7 && d < ws + 14, thisMonth: m === 0, lastMonth: m === -1, nextMonth: m === 1 }[p] === true;
  }
  /** 탭의 조건부 서식 → Map(행*4096+열 → 덧씌울 것 {fill, color, b, i, u, strike, cfBd, cfBar{a, b, c, solid}, cfIcon{set, i, only}}).
   *  conds 의 앞 규칙이 우선(엑셀 우선순위 1 = 맨 앞) - 같은 속성은 앞 규칙 것, 겹치지 않는 속성은 합친다. stop(True 일 경우 중지)이면 그 칸에서 뒤 규칙을 보지 않는다.
   *  opt: rows · cols(열 전체 A:A 범위의 끝 - 없으면 칸이 있는 곳까지) · text(r, c, v)(보이는 글 - 없으면 값 그대로) · doc(수식 규칙의 다른 탭 참조) · today(일련번호) */
  function condEval(sh, conds, opt) {
    opt = opt || {};
    const out = new Map(); if (!conds || !conds.length) return out;
    const cells = sh.cells || {};
    let R = opt.rows, C = opt.cols;
    if (R == null || C == null) { let mr = 0, mc = 0; for (const k of Object.keys(cells)) { const p = parseRef(k); if (p) { mr = Math.max(mr, p[0] + 1); mc = Math.max(mc, p[1] + 1); } } if (R == null) R = mr; if (C == null) C = mc; }
    const raw = (r, c) => cells[colName(c) + (r + 1)];
    const val = (r, c) => { const x = raw(r, c); return x == null ? null : typeof x === "object" ? (x.v === undefined ? null : x.v) : x; };
    const text = opt.text || ((r, c, v) => { if (v == null) return ""; const x = raw(r, c); return typeof v === "number" && x && typeof x === "object" && x.fmt ? NF.text(v, x.fmt) : toStr(v); });
    const today = opt.today != null ? opt.today : (() => { const d = new Date(); return Math.round((Date.UTC(d.getFullYear(), d.getMonth(), d.getDate()) - DAY0) / 864e5); })();
    const part = (s) => {
      const [a, b] = String(s).replace(/\$/g, "").toUpperCase().split(":"), e = b || a;
      let m1 = /^([A-Z]{1,3})(\d+)$/.exec(a), m2 = /^([A-Z]{1,3})(\d+)$/.exec(e), g;
      if (m1 && m2) g = { r1: +m1[2] - 1, c1: colIndex(m1[1]), r2: +m2[2] - 1, c2: colIndex(m2[1]) };
      else if (b && /^[A-Z]{1,3}$/.test(a) && /^[A-Z]{1,3}$/.test(b)) g = { r1: 0, c1: colIndex(a), r2: R - 1, c2: colIndex(b) };
      else if (b && /^\d+$/.test(a) && /^\d+$/.test(b)) g = { r1: +a - 1, c1: 0, r2: +b - 1, c2: C - 1 };
      else return null;
      g = { r1: Math.min(g.r1, g.r2), c1: Math.min(g.c1, g.c2), r2: Math.min(Math.max(g.r1, g.r2), R - 1), c2: Math.min(Math.max(g.c1, g.c2), C - 1) };
      return g.r1 <= g.r2 && g.c1 <= g.c2 ? g : null;
    };
    let calc = null;
    if (pcfTab !== sh.id) { PCF.clear(); pcfTab = sh.id; }  // 옮긴 수식 기억은 지금 탭 것만
    /** 칸 (r, c) 자리에서 계산 - a = 구문 트리(틀로 옮긴 것) 또는 수식 글(옛 길 - 칸마다 옮긴 글을 PCF 로 구문 분석) */
    const evalF = (a, r, c) => {
      if (!calc) calc = keptFor(opt.doc) || new Calc(opt.doc || { sheets: [sh] });  // 같은 문서의 남긴 계산기(recalc retain)면 참조 칸을 다시 계산하지 않는다
      calc.at.push([r, c]); calc.ids.push(sh.id + "!" + colName(c) + (r + 1));
      try { const v = calc.ev(typeof a === "string" ? parseC(a, PCF) : a, sh); return v instanceof Rng ? v.vals[0] : v; } catch (e) { return null; } finally { calc.at.pop(); calc.ids.pop(); }
    };
    const fin = (v) => typeof v === "number" && isFinite(v), stopped = new Set();
    for (const cd of conds) {
      if (!cd || !cd.type) continue;
      const gs = String(cd.range || "").split(/\s+/).filter(Boolean).map(part).filter(Boolean), pts = [], t = cd.type, v1 = cd.value, v2 = cd.value2;
      const n1 = typeof v1 === "number" ? v1 : parseFloat(v1), n2 = typeof v2 === "number" ? v2 : parseFloat(v2);
      const wantTx = t === "dup" || t === "unique" || t === "text" || (["gt", "ge", "lt", "le", "eq", "ne"].includes(t) && isNaN(n1));  // 보이는 글(표시 형식)은 글로 견주는 규칙만 - 나머지는 값만 본다
      for (const g of gs) for (let r = g.r1; r <= g.r2; r++) for (let c = g.c1; c <= g.c2; c++) { const v = val(r, c); pts.push([r, c, v, wantTx ? text(r, c, v) : ""]); }
      if (!pts.length) continue;
      const nums = pts.map((q) => q[2]).filter(fin);
      let test = null, put = null;
      if (t === "scale") {
        if (!nums.length) continue;
        const lo = Math.min(...nums), hi = Math.max(...nums), cs = cd.colors && cd.colors.length >= 2 ? cd.colors : ["#FFFFFF", "#63BE7B"];
        if (cs.length >= 3) { const mid = cfPctl(nums, 0.5); put = (v) => (fin(v) ? { fill: v <= mid ? cfMix(cs[0], cs[1], mid === lo ? 1 : (v - lo) / (mid - lo)) : cfMix(cs[1], cs[2], hi === mid ? 1 : (v - mid) / (hi - mid)) } : null); }
        else put = (v) => (fin(v) ? { fill: cfMix(cs[0], cs[cs.length - 1], hi === lo ? 1 : (v - lo) / (hi - lo)) } : null);
      } else if (t === "bar") {
        if (!nums.length) continue;
        const b = cd.bar || {}, lo = typeof b.min === "number" ? b.min : Math.min(0, ...nums), hi = typeof b.max === "number" ? b.max : Math.max(0, ...nums);
        if (!(hi > lo)) continue;
        const at = (x) => (Math.min(Math.max(x, lo), hi) - lo) / (hi - lo), ax = at(0);
        put = (v) => (fin(v) ? { cfBar: { a: Math.min(ax, at(v)), b: Math.max(ax, at(v)), c: v < 0 ? b.neg || "#FF0000" : b.color || "#638EC6", ...(b.solid ? { solid: true } : {}) } } : null);
      } else if (t === "icons") {
        if (!nums.length) continue;
        const ic = cd.icons || {}, set = CF_ICON_N[ic.set] ? ic.set : "3Arrows", n = CF_ICON_N[set], cut = Array.isArray(ic.cut) && ic.cut.length === n - 1 ? ic.cut : CF_CUTS[n];
        const lo = Math.min(...nums), hi = Math.max(...nums);
        put = (v) => { if (!fin(v)) return null; let i = 0; for (const p of cut) if (v >= lo + (hi - lo) * p / 100) i++; return { cfIcon: { set, i: ic.rev ? n - 1 - i : i, ...(ic.only ? { only: true } : {}) } }; };
      } else if (t === "formula") {
        const g0 = gs[0], src = String(v1 == null ? "" : v1).replace(/^=/, "");
        const tp = API.cfOld ? null : cfTemplate(src);  // 규칙마다 한 번 구문 분석한 틀(없으면 옛 길 - API.cfOld = 시험의 옛 길 끄개)
        test = (v, tx, r, c) => {
          const dr = r - g0.r1, dc = c - g0.c1, a = tp ? cfTree(tp, dr, dc) : null;
          const x = evalF(a || shiftRefs(src, dr, dc), r, c); return x === true || (fin(x) && x !== 0);
        };
      } else if (t === "dup" || t === "unique") {
        const cnt = new Map(); for (const q of pts) if (q[3] !== "") cnt.set(q[3], (cnt.get(q[3]) || 0) + 1);
        test = t === "dup" ? (v, tx) => tx !== "" && cnt.get(tx) > 1 : (v, tx) => tx !== "" && cnt.get(tx) === 1;
      } else if (t === "top" || t === "bottom") {
        const srt = [...nums].sort((a, b) => (t === "top" ? b - a : a - b)), k = cd.pct ? Math.max(1, Math.floor(nums.length * (n1 || 10) / 100)) : n1 || 10, cut = srt[Math.max(0, Math.min(srt.length, k) - 1)];
        test = (v) => fin(v) && (t === "top" ? v >= cut : v <= cut);
      } else if (t === "above" || t === "below") {
        if (!nums.length) continue;
        const avg = nums.reduce((a, b) => a + b, 0) / nums.length;
        test = (v) => fin(v) && (t === "above" ? (cd.eq ? v >= avg : v > avg) : cd.eq ? v <= avg : v < avg);
      } else if (t === "text") {
        const w = String(v1 == null ? "" : v1).toLowerCase(), op = cd.op || "contains";
        test = (v, tx) => { const s = tx.toLowerCase(); return op === "notContains" ? !s.includes(w) : tx !== "" && (op === "begins" ? s.startsWith(w) : op === "ends" ? s.endsWith(w) : s.includes(w)); };
      } else if (t === "blank" || t === "noblank") test = (v) => (v == null || (typeof v === "string" && v.trim() === "")) === (t === "blank");
      else if (t === "error" || t === "noerror") test = (v) => (typeof v === "string" && ERRS.includes(v)) === (t === "error");
      else if (t === "date") test = (v) => fin(v) && cfPeriod(String(v1), Math.floor(v), today);
      else if (t === "between" || t === "notBetween") test = (v) => fin(v) && !isNaN(n1) && !isNaN(n2) && (v >= Math.min(n1, n2) && v <= Math.max(n1, n2)) === (t === "between");
      else if (["gt", "ge", "lt", "le", "eq", "ne"].includes(t)) {
        const num = !isNaN(n1);
        test = (v, tx) => {
          if (num && !fin(v)) return false;
          const a = num ? v : tx, b = num ? n1 : String(v1);
          return { gt: a > b, ge: a >= b, lt: a < b, le: a <= b, eq: a === b, ne: a !== b }[t];
        };
      } else continue;
      const sty = cfStyle(cd.style);
      for (const [r, c, v, tx] of pts) {
        const key = r * 4096 + c; if (stopped.has(key)) continue;
        let add;
        if (put) { add = put(v); if (!add) continue; } else { if (!test(v, tx, r, c)) continue; add = sty; if (cd.stop) stopped.add(key); }
        const cur = out.get(key); out.set(key, cur ? { ...add, ...cur } : { ...add });
      }
    }
    return out;
  }
  const blank =() => { const sh = { id: "", name: "", cells: {} }; return { c: new Calc({ sheets: [sh] }), sh }; };
  const VOLATILE = ["NOW", "TODAY", "RAND", "RANDBETWEEN", "OFFSET", "INDIRECT"];  // 휘발성 함수(엑셀 - 계산할 때마다 다시) 가운데 여기 있는 것. CELL · INFO 는 아직 없다
  const API = { recalc, forget, retained: () => (KEPT ? KEPT.c : null), cell, link, evalText, evaluator, condEval, shiftRefs, cfOld: false, cfShifted: (src, dr, dc) => { const t = cfTemplate(src); return t ? cfTree(t, dr, dc) : undefined; }, CF_ICON_N, setVba, sheetFn, vba: null, incOff: false, incVerify: false, incStat: null, incInfo: () => INCST, farKept, parse, tokenize, formatValue, parseNumberText, FUNCS: Object.keys(FUNCS), VOLATILE, FErr };
  if (typeof module === "object" && module.exports) module.exports = API; else root.NexaCalc = API;
})(typeof window !== "undefined" ? window : globalThis);
