/* nexa-slide 시트 - 댓글(스레드)의 셀 쪽 순수 규칙(DOM 없음 - tests/sheet_comments_check.js). 화면 · 패널 · 표지 · 명령은 공용 nexa-comments.js 그대로.
   저장 = 셀 키 cm = 스레드 하나 { id, author, at, text, resolved?, replies? }(Excel 처럼 칸마다 스레드 하나 · anchor 는 저장하지 않는다 - 셀과 함께 움직인다).
   읽을 때 anchor = { sheet: 탭 id, ref: "B3" } 를 붙여 공용 모듈에 넘기고, 저장할 때 셀로 되돌려 쓴다.
   셀 note(엑셀 '메모(노트)')와 한 칸에 함께 두지 않는다 - 메모 칸에 새 댓글 = 메모를 첫 글로 옮긴다(fromNote).
   복사 · 채우기는 cm 을 복제하지 않고(붙일 자리의 cm 은 남긴다) · 잘라 붙이기 · 행열 삽입 · 정렬은 셀 객체째 옮기므로 따라간다(carry).
     threads(sh) → 스레드 배열 · save(sh, threads) → sh.cells 를 고친다 · strip(raw) · carry(next, prev, move) · fromNote(raw, o) · reid(sh, mk) · cmOf(raw) · markHit(칸 사각형, x, y, size) = 표지를 눌렀나 */
(function (root) {
  "use strict";
  const REF = /^([A-Z]{1,3})([1-9][0-9]*)$/;
  const obj = (raw) => (raw == null ? {} : typeof raw === "object" ? { ...raw } : { v: raw });
  /** 셀 객체 → 저장 꼴(키가 없으면 지움 · v 하나면 값 그대로 - sheet.js putCell 과 같은 모양. 다른 키의 값은 건드리지 않는다) */
  function pack(o) {
    const x = {}; for (const [k, v] of Object.entries(o)) if (v !== undefined) x[k] = v;
    const ks = Object.keys(x);
    if (!ks.length) return undefined;
    return ks.length === 1 && ks[0] === "v" ? x.v : x;
  }
  const put = (sh, k, o) => { const p = pack(o); if (p === undefined) delete sh.cells[k]; else sh.cells[k] = p; };
  const cmOf = (raw) => (raw && typeof raw === "object" && raw.cm && typeof raw.cm === "object" ? raw.cm : null);
  /** 셀에 넣을 스레드 - anchor · 모르는 키는 뺀다 */
  function bare(t) {
    const o = { id: String(t.id), author: String(t.author || ""), at: String(t.at || ""), text: String(t.text || "") };
    if (t.resolved) o.resolved = true;
    if (Array.isArray(t.replies) && t.replies.length) o.replies = t.replies.map((r) => ({ id: String(r.id), author: String(r.author || ""), at: String(r.at || ""), text: String(r.text || "") }));
    return o;
  }
  /** 행 · 열 순서 열쇠(위 → 아래, 왼 → 오른) */
  function order(ref) {
    const m = REF.exec(String(ref || "")); if (!m) return null;
    let c = 0; for (const ch of m[1]) c = c * 26 + ch.charCodeAt(0) - 64;
    return (+m[2]) * 20000 + c;
  }
  /** 이 탭의 스레드들(셀 순) - anchor = {sheet, ref} */
  function threads(sh) {
    const out = [];
    for (const [k, raw] of Object.entries((sh && sh.cells) || {})) { const t = cmOf(raw); if (t && REF.test(k)) out.push({ ...t, anchor: { sheet: sh.id, ref: k } }); }
    return out.sort((a, b) => order(a.anchor.ref) - order(b.anchor.ref));
  }
  /** 스레드 배열 → 셀(없어진 스레드의 cm 은 지운다). 다른 탭 · 주소가 잘못된 스레드는 버린다. 한 칸에 둘이 오면 뒤의 것은 앞 스레드의 답글로(글을 잃지 않게) */
  function save(sh, list) {
    const want = new Map();
    for (const t of Array.isArray(list) ? list : []) {
      const a = t && t.anchor; if (!a || !REF.test(String(a.ref || "")) || (a.sheet && a.sheet !== sh.id)) continue;
      const b = bare(t), cur = want.get(a.ref);
      if (!cur) { want.set(a.ref, b); continue; }
      cur.replies = [...(cur.replies || []), { id: b.id, author: b.author, at: b.at, text: b.text }, ...(b.replies || [])];
    }
    for (const [k, raw] of Object.entries(sh.cells || {})) if (cmOf(raw) && !want.has(k)) { const o = obj(raw); delete o.cm; put(sh, k, o); }
    for (const [k, t] of want) { if (!sh.cells) sh.cells = {}; const o = obj(sh.cells[k]); o.cm = t; delete o.note; put(sh, k, o); }
    return sh;
  }
  /** cm 을 뺀 셀(복사한 것) - 값만 있는 셀 · 빈 칸은 그대로 */
  function strip(raw) {
    if (!cmOf(raw)) return raw;
    const o = obj(raw); delete o.cm; const p = pack(o);
    return p === undefined ? null : p;
  }
  /** 붙이기 · 채우기의 결과 칸 next(값 · 객체 · null)에 댓글 규칙 - move(잘라 붙이기)면 next 의 cm 을 그대로, 아니면 뺀다.
   *  결과에 cm 이 없으면 붙일 자리 prev 의 cm 을 남긴다(붙여넣기가 남의 댓글을 조용히 지우지 않게). → 새 칸 값 | null(빈 칸) */
  function carry(next, prev, move) {
    let n = move ? next : strip(next);
    const keep = cmOf(prev);
    if (keep && !cmOf(n)) { const o = obj(n); o.cm = keep; delete o.note; n = pack(o); }
    return n === undefined ? null : n;
  }
  /** 메모 칸 → 메모를 첫 글로 한 스레드(note 는 지운다). o = {id, author, at} → {cell, thread} */
  function fromNote(raw, o) {
    const c = obj(raw), txt = String(c.note || "").trim();
    if (!txt) return null;
    const t = { id: String(o.id), author: String(o.author || "사용자"), at: String(o.at || new Date().toISOString()), text: txt };
    delete c.note; c.cm = t;
    return { cell: pack(c), thread: t };
  }
  /** 탭 복제 - 스레드 id 를 새로(mk() → 새 id) */
  function reid(sh, mk) {
    for (const raw of Object.values((sh && sh.cells) || {})) {
      const t = cmOf(raw); if (!t) continue;
      t.id = mk();
      if (Array.isArray(t.replies)) for (const r of t.replies) r.id = mk();
    }
    return sh;
  }
  /** 칸 표지 누르기 판정 - 칸 사각형(화면 좌표 left · top · right · bottom)의 오른쪽 위 size × size(표지 8px + 여유) 안인가 */
  const markHit = (R, x, y, size) => !!R && x >= R.right - size && x <= R.right && y >= R.top && y <= R.top + size;
  /** 패널 · 칸 풍선말의 한 줄 요약 */
  const tip = (t) => (t ? `${t.author}: ${String(t.text || "").split("\n")[0].slice(0, 80)}${t.replies && t.replies.length ? ` (+${t.replies.length})` : ""}` : "");
  root.NexaSheetCmt = { threads, save, strip, carry, fromNote, reid, cmOf, order, tip, bare, markHit };
})(typeof window !== "undefined" ? window : globalThis);
