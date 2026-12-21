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
  /** F4 - 커서(s..e)가 걸친(또는 바로 뒤의) 참조의 절대/상대를 다음 단계로. → {text, s, e(커서 = 참조 끝)} · 참조가 없으면 null */
  function cycleAbs(text, s, e) {
    text = String(text); if (!isFormula(text)) return null; if (e == null) e = s;
    const m0 = mask(text); let m; TOKEN_RE.lastIndex = 0;
    while ((m = TOKEN_RE.exec(m0))) {
      const a = m.index, b = a + m[0].length;
      if (!(s <= b && e >= a)) continue;
      const pre = m[1] || "", body = text.slice(a + pre.length, b), parts = body.split(":");
      const cells = parts.every((p) => /[A-Za-z]/.test(p) && /\d/.test(p)), st = (partState(parts[0]) + 1) % (cells ? 4 : 2);
      const nb = parts.map((p) => cyclePart(p, st)).join(":"), t = text.slice(0, a) + pre + nb + text.slice(b);
      return { text: t, s: a, e: a + pre.length + nb.length };
    }
    return null;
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
  /** + · - 로 시작한 입력을 확정할 때 수식으로 바꿀지(Excel: -A1 → =-A1). 숫자로 읽히는 글(isNum)은 그대로 · 참조나 함수 호출이 있어야 수식 */
  function asTyped(text, isNum) {
    text = String(text == null ? "" : text);
    if (!/^[+\-]/.test(text) || text.length < 2 || isNum) return text;
    TOKEN_RE.lastIndex = 0; const m = mask(text);
    return TOKEN_RE.test(m) || /[A-Za-z_][\w.]*\(/.test(m) ? "=" + text : text;
  }
  root.NexaSheetPoint = { colName, cellName, mask, isFormula, canRef, refAt, span, refName, sheetPrefix, pointLive, inArgs, place, clickHow, step, cycleAbs, asTyped };
})(typeof window !== "undefined" ? window : globalThis);
