/* 시트 수식 편집 중 칸 · 범위 고르기(Excel 의 point 모드) - 순수 계산만(화면 연결은 sheet.js onGridDown · onEditorKey).
 *  - 수식(= · + · - 로 시작) 편집 중 커서가 '참조를 받을 수 있는 자리'(= · 연산자 · ( · , · : 뒤, 뒤에 피연산자가 붙어 있지 않음)이면
 *    칸을 누르면 그 자리에 A5 · 끌면 A5:B7 · 열 머리 A:A · 행 머리 5:5 를 넣는다. 넣은 참조는 point 상태로 기억해 두고
 *    연산자를 치기 전까지 다른 칸을 누르면 그 참조를 바꾼다(Shift = 범위로 넓힘 · Ctrl = 쉼표를 넣고 새 참조).
 *  - F4 = 커서가 있는 참조의 절대/상대 순환(A1 → $A$1 → A$1 → $A1 → A1).
 *  - 캐럿이 참조 바로 뒤 · 안이거나 참조를 골라 둔 채 칸을 누르면 그 참조를 누른 칸으로 바꾼다(refAt - Excel 과 같다 · 화살표는 그대로).
 *  - 받을 수 없는 자리(숫자 · 글 · 닫힌 괄호 뒤)면 sheet.js 가 편집을 확정하고 누른 칸으로 옮긴다(Excel 과 같다).
 *  시험 = tests/sheet_point_check.js */
(function (root) {
  "use strict";
  const colName = (c) => { let s = "", n = c + 1; while (n > 0) { const m = (n - 1) % 26; s = String.fromCharCode(65 + m) + s; n = Math.floor((n - 1) / 26); } return s; };
  const cellName = (r, c) => colName(c) + (r + 1);
  /** 글 상수("…")를 같은 길이의 빈칸으로 - 닫히지 않은 따옴표는 끝까지 */
  const mask = (t) => String(t || "").replace(/"(?:[^"]|"")*"?/g, (m) => " ".repeat(m.length));
  /** 편집 글이 수식인가 - = 로 시작 · + · - 로 시작해도 Excel 은 수식으로 받는다 */
  const isFormula = (t) => /^[=+\-]/.test(String(t || ""));
  const BEFORE = "=(+-*/^,&<>:;{";
  const AFTER_RE = /^[)+\-*/^,&<>=:;%}]/;
  /** 커서(선택 s..e)에 참조를 넣을 수 있는가 - 수식 · 글 상수 밖 · 앞이 연산자류 · 뒤에 피연산자가 바로 붙어 있지 않음 */
  function canRef(text, s, e) {
    text = String(text || ""); if (!isFormula(text)) return false;
    if (e == null) e = s; if (s == null || s < 1 || e < s || e > text.length) return false;
    if ((text.slice(0, s).match(/"/g) || []).length % 2) return false;  // 글 상수 안
    const m = mask(text), before = m.slice(0, s).trimEnd(); if (!before) return false;
    if (!BEFORE.includes(before[before.length - 1])) return false;
    const after = m.slice(e).trimStart();
    return !after || AFTER_RE.test(after);
  }
  /** 두 점(a · b = {r, c}) → 범위 {r1, c1, r2, c2} */
  const span = (a, b) => ({ r1: Math.min(a.r, b.r), c1: Math.min(a.c, b.c), r2: Math.max(a.r, b.r), c2: Math.max(a.c, b.c) });
  /** 참조 글 - kind cell(A5 · A5:B7) · col(A:A · A:C) · row(5:5 · 5:7) */
  function refName(g, kind) {
    if (kind === "col") return colName(g.c1) + ":" + colName(g.c2);
    if (kind === "row") return (g.r1 + 1) + ":" + (g.r2 + 1);
    const a = cellName(g.r1, g.c1); return g.r1 === g.r2 && g.c1 === g.c2 ? a : a + ":" + cellName(g.r2, g.c2);
  }
  /** 다른 탭 참조의 앞머리 - 이름만으로 쓸 수 있으면 이름!, 아니면(공백 · 기호 · 칸 주소처럼 보임 · 숫자로 시작) '이름'! (안의 ' 는 '') */
  function sheetPrefix(name) {
    name = String(name);
    const plain = /^[A-Za-z_ㄱ-힝][\w.ㄱ-힝]*$/.test(name) && !/^[A-Za-z]{1,3}\d+$/.test(name) && !/^(R\d*C?\d*|C\d*)$/i.test(name) && !/^(TRUE|FALSE)$/i.test(name);
    return (plain ? name : "'" + name.replace(/'/g, "''") + "'") + "!";
  }
  /** point 상태가 아직 살아 있는가 - 넣은 뒤 글이 그대로이고 커서가 넣은 참조 바로 뒤(고른 글 없음) */
  const pointLive = (pt, text, s, e) => !!pt && pt.text === text && s === e && s === pt.e;
  /** 함수 인수 자리인가 - 커서 앞에 닫히지 않은 ( 가 있다(글 상수 밖) */
  function inArgs(text, pos) { let d = 0; for (const ch of mask(text).slice(0, pos)) { if (ch === "(") d++; else if (ch === ")") d = Math.max(0, d - 1); } return d > 0; }
  /** 참조 넣기 · 바꾸기 - how: insert(커서 자리에) · replace(point 참조 자리에) · comma(point 참조 뒤에 , 를 넣고 새 참조).
   *  → {text, s, e} - 새 글과 넣은 참조의 자리(커서는 e) */
  function place(text, s, e, ref, pt, how) {
    text = String(text);
    if (how === "replace" && pt) { const t = text.slice(0, pt.s) + ref + text.slice(pt.e); return { text: t, s: pt.s, e: pt.s + ref.length }; }
    if (how === "comma" && pt) { const t = text.slice(0, pt.e) + "," + ref + text.slice(pt.e); return { text: t, s: pt.e + 1, e: pt.e + 1 + ref.length }; }
    const t = text.slice(0, s) + ref + text.slice(e); return { text: t, s, e: s + ref.length };
  }
  /** 누름 한 번의 처리 방법 - live(point 살아 있음) · shift · ctrl · args(함수 인수 자리) → insert | replace | extend | comma */
  function clickHow(live, shift, ctrl, args) {
    if (!live) return "insert";
    if (shift) return "extend";
    if (ctrl && args) return "comma";
    return "replace";
  }
  /** 화살표 한 걸음 - p {r, c} · rows · cols · hidden(axis "r"|"c", i) = 숨김(건너뛴다 - sheet.js move 와 같은 규칙) */
  function step(p, dr, dc, rows, cols, hidden) {
    let r = Math.max(0, Math.min(rows - 1, p.r + dr)), c = Math.max(0, Math.min(cols - 1, p.c + dc));
    if (hidden) {
      while (dr && r > 0 && r < rows - 1 && hidden("r", r)) r += dr > 0 ? 1 : -1;
      while (dc && c > 0 && c < cols - 1 && hidden("c", c)) c += dc > 0 ? 1 : -1;
    }
    return { r, c };
  }
  const TOKEN_RE = /(?<![\w.$ㄱ-힝'!])((?:'(?:[^']|'')+'|[A-Za-z_ㄱ-힝][\w.ㄱ-힝]*)!)?(\$?[A-Za-z]{1,3}\$?\d+(?::\$?[A-Za-z]{1,3}\$?\d+)?|\$?[A-Za-z]{1,3}:\$?[A-Za-z]{1,3}|\$?\d+:\$?\d+)(?![\w(!ㄱ-힝])/g;
  /** 참조 한 조각(A1 · A · 5)의 절대 상태 → 다음 꼴. 칸 = 4단계(A1 · $A$1 · A$1 · $A1) · 열 · 행만 = 2단계 */
  function cyclePart(part, st) {
    const m = /^(\$?)([A-Za-z]{1,3})?(\$?)(\d+)?$/.exec(part); if (!m) return part;
    const col = m[2], row = m[4];
    if (col && row) { const [cc, rr] = [[false, false], [true, true], [false, true], [true, false]][st]; return (cc ? "$" : "") + col + (rr ? "$" : "") + row; }
    const v = col || row; return (st % 2 ? "$" : "") + v;
  }
  function partState(part) {
    const m = /^(\$?)([A-Za-z]{1,3})?(\$?)(\d+)?$/.exec(part); if (!m) return 0;
    if (m[2] && m[4]) { const cc = !!m[1], rr = !!m[3]; return cc && rr ? 1 : !cc && rr ? 2 : cc && !rr ? 3 : 0; }
    return m[1] || m[3] ? 1 : 0;
  }
  /** F4(Excel) - 절대/상대 순환 A1 → $A$1 → A$1 → $A1 → A1(열 · 행 전체는 A:A ↔ $A:$A 두 단계).
   *  캐럿(s === e)이 참조의 앞 · 안 · 바로 뒤에 닿아 있으면 그 참조 · 글을 골라 두었으면(s < e) 선택에 걸친 참조 모두를 한꺼번에 -
   *  다음 단계는 첫 참조의 첫 끝에서 정하고 모든 참조의 모든 끝을 그 꼴로(범위의 두 끝이 달랐어도 맞춘다). 탭 앞머리 · 글 상수 안 · 함수 이름(LOG10() · 이름 정의는 건드리지 않음.
   *  → {text, s, e, sel} - 캐럿이면 s..e = 바뀐 참조(커서는 e) · 선택이면 sel = true 이고 s..e = 다시 고를 구간 · 닿은 참조가 없으면 null */
  function cycleAbs(text, s, e) {
    text = String(text); if (!isFormula(text)) return null; if (e == null) e = s;
    const m0 = mask(text), toks = []; let m; TOKEN_RE.lastIndex = 0;
    while ((m = TOKEN_RE.exec(m0))) {
      const a = m.index, b = a + m[0].length;
      if (s === e ? s >= a && s <= b : a < e && s < b) toks.push({ a, b, pre: m[1] || "" });
      if (s === e && toks.length) break;
    }
    if (!toks.length) return null;
    const body0 = text.slice(toks[0].a + toks[0].pre.length, toks[0].b), p0 = body0.split(":")[0];
    const isCell = (p) => /[A-Za-z]/.test(p) && /\d/.test(p);
    let ac, ar;  // 다음 단계 - 열 $ · 행 $
    if (isCell(p0)) { const st = (partState(p0) + 1) % 4; [ac, ar] = [[false, false], [true, true], [false, true], [true, false]][st]; }
    else { const abs = !/^\$/.test(p0); ac = ar = abs; }
    const one = (p) => { const mm = /^\$?([A-Za-z]{1,3})?\$?(\d+)?$/.exec(p); if (!mm) return p; const col = mm[1], row = mm[2];
      if (col && row) return (ac ? "$" : "") + col + (ar ? "$" : "") + row; if (col) return (ac ? "$" : "") + col; return (ar ? "$" : "") + row; };
    let out = "", at = 0, delta = 0, first = 0, last = 0;
    toks.forEach((k, i) => {
      const body = text.slice(k.a + k.pre.length, k.b), nb = body.split(":").map(one).join(":"), na = k.a + delta;
      out += text.slice(at, k.a) + k.pre + nb; at = k.b;
      if (i === 0) first = na;
      delta += nb.length - body.length; last = k.b + delta;
    });
    out += text.slice(at);
    if (s === e) return { text: out, s: first, e: last, sel: false };
    return { text: out, s: Math.min(s, toks[0].a), e: Math.max(e, toks[toks.length - 1].b) + delta, sel: true };
  }
  /** 칸을 누르면 바꿀 참조 구간(Excel - 캐럿이 참조 바로 뒤 · 안이거나 참조를 골라 둔 채 칸을 누르면 그 참조를 누른 칸으로 바꾼다).
   *  참조 = TOKEN_RE(편집 중 색 테두리 fmlRefs 와 같은 꼴 - A1 · $A$1 · A1:B3 · A:A · 5:5 · 탭!A1 · '탭 이름'!A1:B2 · 글 상수 안은 아님 · 함수 이름 · 이름 정의는 아님).
   *  - 캐럿만(s === e): 참조 토큰의 안이나 끝(시작 < s ≤ 끝)이면 그 토큰 전체(범위 · 탭 앞머리 · $ 포함)
   *  - 고른 글(s < e): 한 토큰 안이면 그 토큰 전체 · 토큰을 감싸고 남은 것이 공백뿐이면 그 토큰 · 참조가 아닌 피연산자 한 덩어리(숫자 · 이름 - 글자 · 숫자 · _ . $ 만)면 그 선택
   *    · 연산자 · 괄호 · 쉼표를 걸치거나 글 상수 안이면 null(수식이 깨진다 - 확정 쪽)
   *  → {s, e} | null */
  function refAt(text, s, e) {
    text = String(text || ""); if (!isFormula(text)) return null;
    if (e == null) e = s; if (s == null || s < 1 || e < s || e > text.length) return null;
    const m0 = mask(text), toks = []; let m; TOKEN_RE.lastIndex = 0;
    while ((m = TOKEN_RE.exec(m0))) toks.push({ s: m.index, e: m.index + m[0].length });
    if (s === e) { const t = toks.find((k) => k.s < s && s <= k.e); return t ? { s: t.s, e: t.e } : null; }
    if (m0.slice(s, e) !== text.slice(s, e)) return null;  // 글 상수를 걸침
    const over = toks.filter((k) => k.s < e && s < k.e);
    if (over.length === 1) {
      const t = over[0];
      if (t.s <= s && e <= t.e) return { s: t.s, e: t.e };
      if (s <= t.s && t.e <= e && !text.slice(s, t.s).trim() && !text.slice(t.e, e).trim()) return { s: t.s, e: t.e };
      return null;
    }
    if (over.length) return null;
    const sel = text.slice(s, e);
    if (/^\s*\(/.test(m0.slice(e))) return null;  // 함수 이름을 골랐다(SUM( ) - 바꾸면 수식이 깨진다
    const W = /[\w.$ㄱ-ㆎ가-힣]/;
    if (W.test(m0[s - 1] || "") || W.test(m0[e] || "")) return null;  // 낱말 일부만 골랐다(매|출) - 그 자리에 주소를 넣으면 이름이 깨진다
    return /^[\w.$ㄱ-ㆎ가-힣]+$/.test(sel) ? { s, e } : null;
  }
  // ---------------------------------------------------------------- 범위 찾기(Excel Range Finder) - 편집 중 색 상자를 끌어 참조 옮기기 · 모서리로 크기 바꾸기
  const colIdx = (s) => { let n = 0; for (const ch of String(s).toUpperCase()) n = n * 26 + ch.charCodeAt(0) - 64; return n - 1; };
  /** 참조 토큰 글(탭 앞머리 포함) → {pre, kind cell|col|row, a, b(없으면 한 칸)} - 끝마다 {r, c, ar, ac}(0부터 · $ 여부). 못 읽으면 null */
  function rfParse(tok) {
    tok = String(tok || ""); const k = tok.lastIndexOf("!"), pre = k >= 0 ? tok.slice(0, k + 1) : "", body = k >= 0 ? tok.slice(k + 1) : tok;
    const parts = body.split(":"); if (parts.length > 2) return null;
    const cell = /^(\$?)([A-Za-z]{1,3})(\$?)(\d+)$/, col = /^(\$?)([A-Za-z]{1,3})$/, row = /^(\$?)(\d+)$/;
    if (parts.every((p) => cell.test(p))) {
      const [a, b] = parts.map((p) => { const m = cell.exec(p); return { c: colIdx(m[2]), r: +m[4] - 1, ac: !!m[1], ar: !!m[3] }; });
      return { pre, kind: "cell", a, b: b || null };
    }
    if (parts.length === 2 && parts.every((p) => col.test(p))) { const [a, b] = parts.map((p) => { const m = col.exec(p); return { c: colIdx(m[2]), r: 0, ac: !!m[1], ar: false }; }); return { pre, kind: "col", a, b }; }
    if (parts.length === 2 && parts.every((p) => row.test(p))) { const [a, b] = parts.map((p) => { const m = row.exec(p); return { c: 0, r: +m[2] - 1, ac: false, ar: !!m[1] }; }); return { pre, kind: "row", a, b }; }
    return null;
  }
  /** rfParse 꼴 → 글. 범위는 왼쪽 위 · 오른쪽 아래로 맞추고($ 는 그 자리 끝의 것), 두 끝이 같은 칸이면 한 칸 */
  function rfFormat(p) {
    const end = (x) => p.kind === "col" ? (x.ac ? "$" : "") + colName(x.c) : p.kind === "row" ? (x.ar ? "$" : "") + (x.r + 1) : (x.ac ? "$" : "") + colName(x.c) + (x.ar ? "$" : "") + (x.r + 1);
    if (!p.b) return p.pre + end(p.a);
    const a = { ...p.a, r: Math.min(p.a.r, p.b.r), c: Math.min(p.a.c, p.b.c) }, b = { ...p.b, r: Math.max(p.a.r, p.b.r), c: Math.max(p.a.c, p.b.c) };
    if (p.kind === "cell" && a.r === b.r && a.c === b.c) return p.pre + end(a);
    return p.pre + end(a) + ":" + end(b);
  }
  const ROWS = 1048576, COLS = 16384;
  /** 옮기기 - 같은 크기로 dr · dc 만큼(열 전체는 가로만 · 행 전체는 세로만) · 시트 끝을 넘지 않게 멈춤 · $ 는 그대로. → 새 글 | null */
  function rfMove(tok, dr, dc, rows, cols) {
    const p = rfParse(tok); if (!p) return null; rows = rows || ROWS; cols = cols || COLS;
    if (p.kind === "col") dr = 0; if (p.kind === "row") dc = 0;
    const ends = [p.a, p.b || p.a], r1 = Math.min(...ends.map((x) => x.r)), r2 = Math.max(...ends.map((x) => x.r)), c1 = Math.min(...ends.map((x) => x.c)), c2 = Math.max(...ends.map((x) => x.c));
    dr = Math.max(-r1, Math.min(rows - 1 - r2, dr)); dc = Math.max(-c1, Math.min(cols - 1 - c2, dc));
    const mv = (x) => ({ ...x, r: x.r + dr, c: x.c + dc });
    return rfFormat({ ...p, a: mv(p.a), b: p.b ? mv(p.b) : null });
  }
  /** 크기 바꾸기 - 모서리 corner(nw · ne · sw · se)를 (r, c) 칸으로, 반대 모서리는 그대로. 한 칸이면 범위로 · 범위가 한 칸으로 줄면 한 칸. → 새 글 | null */
  function rfSize(tok, corner, r, c, rows, cols) {
    const p = rfParse(tok); if (!p) return null; rows = rows || ROWS; cols = cols || COLS;
    r = Math.max(0, Math.min(rows - 1, r)); c = Math.max(0, Math.min(cols - 1, c));
    const a0 = p.a, b0 = p.b || { ...p.a }, r1 = Math.min(a0.r, b0.r), r2 = Math.max(a0.r, b0.r), c1 = Math.min(a0.c, b0.c), c2 = Math.max(a0.c, b0.c);
    const n = corner[0] === "n", w = corner[1] === "w";
    const fix = { r: n ? r2 : r1, c: w ? c2 : c1 };
    let mr = r, mc = c;
    if (p.kind === "col") { mr = 0; fix.r = 0; } if (p.kind === "row") { mc = 0; fix.c = 0; }
    const a = { ...a0, r: Math.min(fix.r, mr), c: Math.min(fix.c, mc) }, b = { ...b0, r: Math.max(fix.r, mr), c: Math.max(fix.c, mc) };
    if (!p.b) b.ac = a.ac, b.ar = a.ar;  // 한 칸에서 범위로 - 새 끝은 그 칸의 $ 꼴
    return rfFormat({ ...p, a, b });
  }
  /** 수식 글의 한 구간(s..e - 끌어 잡은 상자의 참조)을 새 참조로 → {text, caret(바뀐 참조 뒤)} */
  function rfApply(text, s, e, ref) { text = String(text); return { text: text.slice(0, s) + ref + text.slice(e), caret: s + ref.length }; }
  /** + · - 로 시작한 입력을 확정할 때 수식으로 바꿀지(Excel: -A1 → =-A1). 숫자로 읽히는 글(isNum)은 그대로 · 참조나 함수 호출이 있어야 수식 */
  function asTyped(text, isNum) {
    text = String(text == null ? "" : text);
    if (!/^[+\-]/.test(text) || text.length < 2 || isNum) return text;
    TOKEN_RE.lastIndex = 0; const m = mask(text);
    return TOKEN_RE.test(m) || /[A-Za-z_][\w.]*\(/.test(m) ? "=" + text : text;
  }
  root.NexaSheetPoint = { colName, cellName, mask, isFormula, canRef, refAt, rfParse, rfFormat, rfMove, rfSize, rfApply, span, refName, sheetPrefix, pointLive, inArgs, place, clickHow, step, cycleAbs, asTyped };
})(typeof window !== "undefined" ? window : globalThis);
