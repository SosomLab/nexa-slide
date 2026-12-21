// 글 편집 엔진(공용) - 서식 있는 글의 모델과 연산. 페이지 본문·표 셀·머리말이 쓰고, 뒤에 슬라이드 글 상자·시트 셀도 쓴다(docs/dev/page-editor/design.md 5절).
//   문단의 글 = runs: [{t: "글", b, i, u, s, c, hl, sup, sub, font, size, link, ruby, fn, en}] - t 말고는 모두 서식(mark). 없는 키 = 꺼짐. fn = 각주 글(이 조각 뒤에 번호가 붙는다) · en = 미주 글(번호 i, ii … - 글은 문서 끝 미주 묶음에).
//   위치(offset)는 문단 안 UTF-16 코드 단위 - DOM Range 의 offset 과 같은 단위라 선택 변환이 단순하다.
//   모든 연산은 **새 배열을 돌려주고 입력을 고치지 않는다**. 결과는 늘 정규화돼 있다(빈 조각 없음 · 서식이 같은 이웃은 합침 · 꺼진 서식 키 없음).
//   이 파일은 모델만 다룬다(DOM 없음 - node 에서 시험: tests/nexa_text_check.js). 입력·선택·그리기는 같은 파일의 뒤쪽 절에 더한다(PG-031).
(function (root) {
  "use strict";
  // img = 글자처럼 놓인 그림(Word 의 '텍스트 줄 안') {src, w(mm), h?(mm), alt?} - 그 조각의 글은 늘 정확히 OBJ 한 글자(U+FFFC)다.
  //   서식처럼 조각에 붙지만 글 서식이 아니다: 이웃과 합치지 않고 · 치는 글로 번지지 않고 · setMark/toggleMark 로 걸 수 없고 · 서식 지우기로 벗겨지지 않는다
  // cm = 댓글 범위(공용 nexa-comments.js 의 스레드 id 를 공백으로 이은 **정렬된** 글 - "c1 c7" = 두 댓글이 겹친 자리). 서식이 아니라 표지다:
  //   setMark/toggleMark 로 걸 수 없고(cmAdd · cmRemove 전용) · 서식 지우기로 벗겨지지 않고 · 끝에서 치면 빠지고 가운데서 치면 범위 안(Word 와 같다)
  // ds = 이중 취소선 · caps = "all" | "small"(모두 · 작은 대문자) · sp = 자간(pt) · uc = 밑줄 색(#RRGGBB) - page_doc.py MARKS 와 같은 표(Word 글자 서식)
  // ref = 상호 참조 필드 {to: 책갈피 이름 | 블록 id, show?: "text" | "page"(기본 text)} · seq = 캡션 번호 필드(이름 - "그림" · "표") - img 처럼 OBJ 한 글자 조각(필드 조각).
  //   보이는 값은 모형에 두지 않고 그릴 때 화면이 채운다(.nt-fld 의 data-v - 글 길이는 늘 1). 서식(굵게 등)은 걸리고 치는 글로 번지지 않는다
  // fnr · enr = 각주 · 미주 글의 서식(글 조각 목록 - 굵게 · 기울임 · 링크 …). fn · en 글과 글자까지 같을 때만 뜻이 있다(다르면 정규화가 뗀다 - 각주 글을 고치면 서식은 풀린다)
  const MARKS = ["b", "i", "u", "s", "c", "hl", "sup", "sub", "ds", "caps", "sp", "uc", "font", "size", "link", "ruby", "fn", "en", "img", "cm", "ref", "seq", "fnr", "enr"];
  const NOTE_MARKS = ["b", "i", "u", "s", "c", "hl", "sup", "sub", "ds", "link"];  // 각주 · 미주 글이 갖는 서식
  const ATOMS = ["img", "ref", "seq"];
  /** 글 한 글자(OBJ)짜리 조각인가 - 그림 · 필드 */
  const atom = (r) => !!(r && (r.img || r.ref || r.seq));
  /** 각주 · 미주 글의 서식 조각 - 글 + 허용 서식만(정규화 · 합침은 하지 않는다 - 내보내기와 같은 꼴로 둔다) */
  const noteRuns = (rs) => (Array.isArray(rs) ? rs : []).filter((r) => r && typeof r.t === "string" && r.t).map((r) => { const o = { t: r.t }; for (const k of NOTE_MARKS) if (r[k]) o[k] = r[k]; return o; });
  const OBJ = "￼";
  const OBJ_RE = /￼/g;
  const BOOL = new Set(["b", "i", "s", "sup", "sub", "ds"]);  // 켜짐/꺼짐뿐인 서식(u 는 종류가 있다: true | "double" | "dot" …)
  const EXCL = { sup: "sub", sub: "sup", s: "ds", ds: "s" };  // 함께 켤 수 없는 짝 - 하나를 켜면 다른 하나는 끈다
  /** 글에서 그림 자리 글자(U+FFFC)를 뺀다 - 그림 없는 U+FFFC 가 생기지 않게(치기·붙여넣기) */
  const stripObj = (s) => String(s).replace(OBJ_RE, "");
  /** 댓글 표지 cm 글 → id 목록 · id 목록 → 정렬된 글(같은 것은 하나로) */
  const cmList = (v) => (typeof v === "string" ? v.split(/\s+/).filter(Boolean) : []);
  const cmStr = (ids) => [...new Set(ids)].sort().join(" ");
  /** 치는 글에 붙일 서식 - 그림과 링크·윗주·각주·미주·댓글처럼 이어 붙지 않는 것을 뗀다 */
  function typingMarks(m, alsoLink) { delete m.img; delete m.ref; delete m.seq; if (alsoLink) { delete m.link; delete m.ruby; delete m.fn; delete m.en; delete m.cm; delete m.fnr; delete m.enr; } return m; }

  /** 조각의 서식만 - 꺼진 것(false · null · undefined · "")은 뺀다 */
  function marksOf(r) {
    const m = {};
    for (const k of MARKS) { const v = r[k]; if (v !== undefined && v !== null && v !== false && v !== "" && v !== 0) m[k] = BOOL.has(k) ? true : v; }
    return m;
  }
  function sameMarks(a, b) {
    for (const k of MARKS) if ((a[k] === undefined ? null : a[k]) !== (b[k] === undefined ? null : b[k])) return false;
    return true;
  }
  const mk = (t, m) => ({ t, ...m });

  /** 정규화 - 빈 조각을 버리고, 서식이 같은 이웃을 합치고, 꺼진 서식 키를 뺀다. 글이 없으면 [].
   *  그림 조각(img)은 글이 늘 OBJ 한 글자이고 이웃과 합치지 않는다. 그림 없는 조각의 OBJ 글자는 지운다(page_doc.py norm_runs 와 같다) */
  function normalize(runs) {
    const out = [];
    for (const r of runs || []) {
      if (!r || typeof r.t !== "string" || !r.t) continue;
      const m = marksOf(r), last = out[out.length - 1];
      if (m.img && (typeof m.img !== "object" || Array.isArray(m.img))) delete m.img;  // 그림 정보가 객체가 아니면 그림이 아니다(글로 남는다)
      if (m.cm !== undefined) { const s = cmStr(cmList(m.cm)); if (s) m.cm = s; else delete m.cm; }  // 댓글 표지는 정렬된 글 하나로(겹침 비교가 !== 로 된다)
      if (m.ref && (typeof m.ref !== "object" || Array.isArray(m.ref) || typeof m.ref.to !== "string" || !m.ref.to)) delete m.ref;  // 가리킬 곳이 없는 참조는 필드가 아니다
      if (m.seq !== undefined && typeof m.seq !== "string") delete m.seq;
      if (m.img) { delete m.ref; delete m.seq; } else if (m.ref) delete m.seq;  // 한 조각에 필드는 하나
      for (const [k, rk] of [["fn", "fnr"], ["en", "enr"]]) if (m[rk] !== undefined && !(Array.isArray(m[rk]) && m[k] && noteRuns(m[rk]).map((x) => x.t).join("") === m[k])) delete m[rk];  // 각주 글과 어긋난 서식은 뗀다
      if (atom(m)) { out.push(mk(OBJ, m)); continue; }
      const t = r.t.indexOf(OBJ) >= 0 ? stripObj(r.t) : r.t; if (!t) continue;
      if (last && !atom(last) && sameMarks(last, m)) last.t += t; else out.push(mk(t, m));
    }
    return out;
  }
  const length = (runs) => (runs || []).reduce((n, r) => n + (r.t ? r.t.length : 0), 0);
  const text = (runs) => (runs || []).map((r) => r.t || "").join("");
  const fromPlain = (s, marks) => (s ? [mk(String(s), marksOf(marks || {}))] : []);
  const clamp = (runs, at) => Math.max(0, Math.min(length(runs), at | 0));

  /** [from, to) 구간의 조각들 */
  function slice(runs, from, to) {
    const n = length(runs); from = clamp(runs, from); to = to === undefined ? n : clamp(runs, to);
    const out = []; let pos = 0;
    for (const r of runs || []) {
      const end = pos + r.t.length;
      if (end > from && pos < to) out.push(mk(r.t.slice(Math.max(0, from - pos), Math.min(r.t.length, to - pos)), marksOf(r)));
      pos = end;
    }
    return normalize(out);
  }
  /** at 에서 둘로 - [앞, 뒤] */
  const split = (runs, at) => [slice(runs, 0, at), slice(runs, at)];
  const join = (a, b) => normalize([...(a || []), ...(b || [])]);

  /** 그 위치에서 글을 치면 붙을 서식 - 바로 앞 글자의 서식(문단 맨 앞이면 첫 글자의 것). 링크·윗주는 이어 붙지 않는다(끝에서 치면 빠져나온다) */
  function marksAt(runs, at) {
    at = clamp(runs, at); let pos = 0, hit = null;
    for (const r of runs || []) { const end = pos + r.t.length; if (at > pos && at <= end) { hit = { r, atEnd: at === end }; break; } pos = end; }
    if (!hit) { const first = (runs || [])[0]; if (!first) return {}; hit = { r: first, atEnd: false, head: true }; }
    if (atom(hit.r)) {  // 그림 · 필드 바로 뒤(또는 문단 머리의 그림) - 그림 앞의 글, 없으면 뒤의 글의 서식을 잇는다(Word 와 같다 · 그림 자체는 서식이 아니다)
      const rs = runs || [], k = rs.indexOf(hit.r);
      const near = [...rs.slice(0, k)].reverse().find((r) => !atom(r)) || rs.slice(k + 1).find((r) => !atom(r));
      return near ? typingMarks(marksOf(near), true) : {};
    }
    const m = typingMarks(marksOf(hit.r), hit.atEnd || hit.head);
    if (hit.atEnd && !hit.head && hit.r.cm) {  // 조각 끝 - 다음 조각에도 이어지는 댓글(겹친 범위의 경계)은 범위 안이다. 범위의 진짜 끝이면 빠진다
      const rs = runs || [], nx = rs[rs.indexOf(hit.r) + 1], both = nx ? cmList(hit.r.cm).filter((x) => cmList(nx.cm).includes(x)) : [];
      if (both.length) m.cm = cmStr(both);
    }
    return m;
  }
  /** 구간 전체에 공통인 서식(서식 막대의 켜짐 표시) - 구간이 비면 marksAt. 그림(img)은 서식이 아니라 빼고 돌려준다 */
  function commonMarks(runs, from, to) {
    if (to <= from) return marksAt(runs, from);
    const part = slice(runs, from, to); if (!part.length) return {};
    const m = marksOf(part[0]);
    for (const r of part.slice(1)) for (const k of Object.keys(m)) if (m[k] !== (r[k] === undefined ? null : r[k])) delete m[k];
    return typingMarks(m);
  }

  /** at 에 조각들을 끼운다 */
  function insertRuns(runs, at, ins) { const [a, b] = split(runs, at); return normalize([...a, ...(ins || []), ...b]); }
  /** at 에 글을 끼운다 - marks 를 안 주면 그 자리의 서식을 잇는다 */
  function insertText(runs, at, s, marks) { s = s ? stripObj(s) : s; return s ?insertRuns(runs, at, [mk(String(s), typingMarks(marks ? marksOf(marks) : marksAt(runs, at)))]) : normalize(runs); }
  /** [from, to) 를 지운다 */
  function remove(runs, from, to) { if (to <= from) return normalize(runs); return join(slice(runs, 0, from), slice(runs, to)); }
  /** [from, to) 를 글로 바꾼다 - 서식은 지워지는 구간의 첫 글자 것을 잇는다(낱말을 골라 치면 그 서식으로 · 그림을 골라 치면 그림은 빼고) */
  function replaceText(runs, from, to, s, marks) {
    const head = to > from ? slice(runs, from, from + 1)[0] : null;  // 고른 첫 글자가 그림이면 그 자리(앞 글)의 서식으로
    const m = typingMarks(marks ? marksOf(marks) : (head && !atom(head) ? marksOf(head) : marksAt(runs, head ? from + 1 : from)));
    return insertRuns(remove(runs, from, to), from, s ? [mk(String(s), m)] : []);
  }
  // ---- 글자처럼 놓인 그림(img 조각)
  /** at 에 그림 조각 하나를 끼운다 - img = {src, w, h?, alt?}. 앞뒤 글의 서식은 잇지 않는다 */
  function insertImage(runs, at, img) { return img && img.src ? insertRuns(runs, at, [{ t: OBJ, img: { ...img } }]) : normalize(runs); }
  /** [at, at+1) 이 그림 조각이면 그 조각(없으면 null) */
  function imageAt(runs, at) { let pos = 0; for (const r of runs || []) { if (pos === at && r.img) return r; pos += r.t.length; if (pos > at) break; } return null; }
  /** at 의 그림 조각을 바꾼다(img 객체를 통째로) - null 이면 그 그림을 지운다. 그림이 아니면 그대로 */
  function setImage(runs, at, img) {
    if (!imageAt(runs, at)) return normalize(runs);
    if (!img) return remove(runs, at, at + 1);
    let pos = 0; return normalize((runs || []).map((r) => { const hit = pos === at && r.img; pos += r.t.length; return hit ? { ...r, img: { ...img } } : r; }));
  }

  /** [from, to) 에 서식을 건다 - value 가 꺼짐 값이면 벗긴다. 위·아래 첨자처럼 함께 켤 수 없는 짝은 다른 쪽을 끈다 */
  function setMark(runs, from, to, key, value) {
    if (!MARKS.includes(key) || ATOMS.includes(key) || key === "cm" || to <= from) return normalize(runs);  // 그림은 서식으로 걸고 떼지 않는다(insertImage · setImage) · 댓글 표지는 cmAdd · cmRemove 만
    const on = !(value === undefined || value === null || value === false || value === "" || value === 0);
    const mid = slice(runs, from, to).map((r) => {
      const m = marksOf(r);
      if (atom(r) && (key === "ruby" || key === "fn" || key === "en")) return mk(r.t, m);  // 그림에는 윗주·각주·미주를 달지 않는다(글자에만)
      if (on) { m[key] = BOOL.has(key) ? true : value; if (EXCL[key]) delete m[EXCL[key]]; } else delete m[key];
      return mk(r.t, m);
    });
    return normalize([...slice(runs, 0, from), ...mid, ...slice(runs, to)]);
  }
  /** 켜고 끄기 - 구간 전체가 이미 켜져 있으면 끄고, 하나라도 꺼져 있으면 전체를 켠다(Word 와 같다) */
  function toggleMark(runs, from, to, key, value) {
    if (to <= from) return normalize(runs);
    const want = value === undefined ? true : value;
    const all = slice(runs, from, to).every((r) => (BOOL.has(key) ? !!r[key] : r[key] === want));
    return setMark(runs, from, to, key, all ? null : want);
  }
  /** [from, to) 의 서식을 모두 벗긴다(서식 지우기) - keep 에 적은 키는 남긴다(예: 링크). 그림(img) · 댓글 표지(cm)는 서식이 아니라 늘 남는다 */
  function clearMarks(runs, from, to, keep) {
    if (to <= from) return normalize(runs);
    const mid = slice(runs, from, to).map((r) => { const m = {}; for (const k of [...(keep || []), ...ATOMS, "cm"]) if (r[k] !== undefined) m[k] = r[k]; return mk(r.t, m); });
    return normalize([...slice(runs, 0, from), ...mid, ...slice(runs, to)]);
  }

  // ---------------------------------------------------------------- 문단(블록) 단위
  /** 문단을 at 에서 둘로(Enter) - 뒤 문단은 newId 를 받고 문단 속성(정렬·스타일 등)을 물려받는다. 제목 끝에서 나누면 뒤는 본문 스타일(next) */
  function splitBlock(block, at, newId, next) {
    const [a, b] = split(block.runs || [], at);
    const tail = { ...block, id: newId, runs: b }; delete tail.bm;  // 책갈피(페이지 문단 bm)는 앞 문단에만 - 이름이 겹치지 않게
    if (next !== undefined && !b.length) { if (next === null) delete tail.style; else tail.style = next; }
    return [{ ...block, runs: a }, tail];
  }
  /** 두 문단을 하나로(문단 맨 앞에서 Backspace) - 앞 문단의 속성을 따르고, 이은 자리(앞 문단의 길이)를 함께 돌려준다 */
  function joinBlocks(a, b) { return { block: { ...a, runs: join(a.runs, b.runs) }, at: length(a.runs) }; }

  /** 글 → 조각 → 글 왕복용 - 줄바꿈으로 나눠 문단별 runs 목록으로(붙여넣기의 일반 글) */
  //   그림 자리 글자(U+FFFC)는 지운다 - 붙여넣은 글에 그림 없는 U+FFFC 가 생기지 않게. 붙일 서식에서 그림(img)은 뗀다
  const plainToParagraphs = (s, marks) => stripObj(String(s || "")).replace(/\r\n?/g, "\n").split("\n").map((ln) => fromPlain(ln, typingMarks(marksOf(marks || {}))));

  // ---------------------------------------------------------------- 블록 목록 단위(여러 문단에 걸친 선택) - 위치 = {id, off}
  //   글 블록 = runs 배열이 있는 블록. 그 밖(표·그림·쪽 나누기)은 통째로 다룬다(구간에 끼면 지워진다).
  const isText = (b) => !!b && Array.isArray(b.runs);
  const idx = (blocks, id) => blocks.findIndex((b) => b.id === id);
  /** 두 위치를 문서 순서로 - [앞, 뒤]. 모르는 id 면 null */
  function ordered(blocks, a, b) {
    const ia = idx(blocks, a.id), ib = idx(blocks, b.id);
    if (ia < 0 || ib < 0) return null;
    return ia < ib || (ia === ib && a.off <= b.off) ? [a, b] : [b, a];
  }
  const collapsed = (a, b) => a.id === b.id && a.off === b.off;
  /** 구간을 지운다 → {blocks, pos}. 여러 문단에 걸치면 첫 문단에 끝 문단의 나머지를 잇는다(첫 문단의 속성을 따른다) */
  function deleteRange(blocks, a, b) {
    const o = ordered(blocks, a, b); if (!o) return { blocks, pos: a };
    const [s, e] = o, is = idx(blocks, s.id), ie = idx(blocks, e.id), first = blocks[is], last = blocks[ie];
    if (is === ie) {
      if (!isText(first) || s.off === e.off) return { blocks, pos: s };
      return { blocks: blocks.map((x, k) => (k === is ? { ...x, runs: remove(x.runs, s.off, e.off) } : x)), pos: s };
    }
    const head = isText(first) ? slice(first.runs, 0, s.off) : [], tail = isText(last) ? slice(last.runs, e.off) : [];
    const keep = isText(first) ? first : last;  // 첫 블록이 글이 아니면(그림 등) 끝 문단이 남는다
    const merged = isText(keep) ? { ...keep, runs: join(head, tail) } : null;
    const out = [...blocks.slice(0, is), ...(merged ? [merged] : []), ...blocks.slice(ie + 1)];
    return { blocks: out, pos: merged ? { id: merged.id, off: length(head) } : s };
  }
  /** 위치에 글을 넣는다 → {blocks, pos} */
  function insertAt(blocks, pos, s, marks) {
    s = s ? stripObj(s) : s;
    const i = idx(blocks, pos.id); if (i < 0 || !isText(blocks[i]) || !s) return { blocks, pos };
    return { blocks: blocks.map((x, k) => (k === i ? { ...x, runs: insertText(x.runs, pos.off, s, marks) } : x)), pos: { id: pos.id, off: pos.off + String(s).length } };
  }
  /** 위치에 글자처럼 놓인 그림을 넣는다 → {blocks, pos: 그림 바로 뒤} */
  function insertImageAt(blocks, pos, img) {
    const i = idx(blocks, pos.id); if (i < 0 || !isText(blocks[i]) || !img || !img.src) return { blocks, pos };
    return { blocks: blocks.map((x, k) => (k === i ? { ...x, runs: insertImage(x.runs, pos.off, img) } : x)), pos: { id: pos.id, off: pos.off + 1 } };
  }
  /** 위치에서 문단을 나눈다(Enter) → {blocks, pos: 새 문단의 맨 앞} */
  function splitAt(blocks, pos, newId, next) {
    const i = idx(blocks, pos.id); if (i < 0 || !isText(blocks[i])) return { blocks, pos };
    const [p1, p2] = splitBlock(blocks[i], pos.off, newId, next);
    return { blocks: [...blocks.slice(0, i), p1, p2, ...blocks.slice(i + 1)], pos: { id: newId, off: 0 } };
  }
  /** 문단 맨 앞에서 Backspace - 앞 글 문단과 잇는다. 앞이 글이 아니면(표·그림) 그 블록을 지운다. 할 것이 없으면 null */
  function joinBackward(blocks, pos) {
    const i = idx(blocks, pos.id); if (i <= 0 || pos.off !== 0 || !isText(blocks[i])) return null;
    const prev = blocks[i - 1];
    if (!isText(prev)) return { blocks: [...blocks.slice(0, i - 1), ...blocks.slice(i)], pos };
    const j = joinBlocks(prev, blocks[i]);
    return { blocks: [...blocks.slice(0, i - 1), j.block, ...blocks.slice(i + 1)], pos: { id: prev.id, off: j.at } };
  }
  /** 문단 끝에서 Delete - 뒤 문단을 끌어온다 */
  function joinForward(blocks, pos) {
    const i = idx(blocks, pos.id); if (i < 0 || i >= blocks.length - 1 || !isText(blocks[i]) || pos.off !== length(blocks[i].runs)) return null;
    const nxt = blocks[i + 1];
    if (!isText(nxt)) return { blocks: [...blocks.slice(0, i + 1), ...blocks.slice(i + 2)], pos };
    return { blocks: [...blocks.slice(0, i), joinBlocks(blocks[i], nxt).block, ...blocks.slice(i + 2)], pos };
  }
  /** 구간에 든 글 블록과 그 안의 범위 [{i, from, to}] */
  function spans(blocks, a, b) {
    const o = ordered(blocks, a, b); if (!o) return [];
    const [s, e] = o, is = idx(blocks, s.id), ie = idx(blocks, e.id), out = [];
    for (let k = is; k <= ie; k++) {
      if (!isText(blocks[k])) continue;
      const from = k === is ? s.off : 0, to = k === ie ? e.off : length(blocks[k].runs);
      if (to > from) out.push({ i: k, from, to });
    }
    return out;
  }
  /** 구간에 서식을 건다. toggle 이면 구간 전체가 이미 그 값일 때 벗긴다(여러 문단에 걸쳐도 한 번에 판단) */
  function markRange(blocks, a, b, key, value, toggle) {
    const sp = spans(blocks, a, b); if (!sp.length) return blocks;
    let v = value === undefined ? true : value;
    if (toggle) {
      const all = sp.every((x) => slice(blocks[x.i].runs, x.from, x.to).every((r) => (BOOL.has(key) ? !!r[key] : r[key] === v)));
      if (all) v = null;
    }
    const by = new Map(sp.map((x) => [x.i, x]));
    return blocks.map((x, k) => (by.has(k) ? { ...x, runs: setMark(x.runs, by.get(k).from, by.get(k).to, key, v) } : x));
  }
  /** 구간 전체에 공통인 서식 - 구간이 비면 그 자리에서 칠 때 붙을 서식 */
  function marksInRange(blocks, a, b) {
    const sp = spans(blocks, a, b);
    if (!sp.length) { const i = idx(blocks, a.id); return i >= 0 && isText(blocks[i]) ? marksAt(blocks[i].runs, a.off) : {}; }
    let m = null;
    for (const x of sp) { const c = commonMarks(blocks[x.i].runs, x.from, x.to); if (!m) m = c; else for (const k of Object.keys(m)) if (m[k] !== c[k]) delete m[k]; }
    return m || {};
  }
  /** 구간에 걸친 글 블록의 문단 속성을 바꾼다(정렬·스타일 등) - attrs 의 null 값은 그 키를 지운다 */
  function setBlockAttrs(blocks, a, b, attrs) {
    const o = ordered(blocks, a, b); if (!o) return blocks;
    const is = idx(blocks, o[0].id), ie = idx(blocks, o[1].id);
    return blocks.map((x, k) => {
      if (k < is || k > ie || !isText(x)) return x;
      const y = { ...x };
      for (const [key, v] of Object.entries(attrs)) { if (v === null || v === undefined) delete y[key]; else y[key] = v; }
      return y;
    });
  }
  /** 위치에 문단들을 넣는다(붙여넣기) - 첫 문단은 그 자리에 잇고, 가운데는 새 문단, 마지막은 뒤 글 앞에 잇는다. paras = [runs, …] */
  function insertParas(blocks, pos, paras, newId) {
    const i = idx(blocks, pos.id); if (i < 0 || !isText(blocks[i]) || !paras || !paras.length) return { blocks, pos };
    const cur = blocks[i], [head, tail] = split(cur.runs, pos.off);
    if (paras.length === 1) return { blocks: blocks.map((x, k) => (k === i ? { ...x, runs: join(join(head, paras[0]), tail) } : x)), pos: { id: cur.id, off: length(head) + length(paras[0]) } };
    const made = [{ ...cur, runs: join(head, paras[0]) }];
    for (let k = 1; k < paras.length; k++) made.push({ ...cur, id: newId(), runs: k === paras.length - 1 ? join(paras[k], tail) : normalize(paras[k]) });
    const lastB = made[made.length - 1];
    return { blocks: [...blocks.slice(0, i), ...made, ...blocks.slice(i + 1)], pos: { id: lastB.id, off: length(paras[paras.length - 1]) } };
  }

  /** 구간의 블록 사본(복사) - 첫·끝 문단은 고른 부분만, 가운데 블록(표·그림 포함)은 통째로. 미주 묶음은 뺀다 */
  function sliceBlocks(blocks, a, b) {
    const o = ordered(blocks, a, b); if (!o) return [];
    const [s, e] = o, is = idx(blocks, s.id), ie = idx(blocks, e.id), out = [];
    for (let k = is; k <= ie; k++) {
      const x = blocks[k]; if (!x || x.type === "endnotes") continue;
      if (!isText(x)) { out.push(x); continue; }
      const from = k === is ? s.off : 0, to = k === ie ? e.off : length(x.runs);
      if (is === ie && to <= from) continue;
      out.push({ ...x, runs: slice(x.runs, from, to) });
    }
    return out;
  }
  const PARA_KEYS = ["style", "align", "list", "indent", "first", "line", "fill"];
  /** base 의 문단 속성을 from 의 것으로(from 에 없는 키는 지운다) */
  const withAttrs = (base, from) => { const y = { ...base }; for (const k of PARA_KEYS) { if (from[k] !== undefined) y[k] = from[k]; else delete y[k]; } return y; };
  /** 위치에 블록들을 넣는다(서식 있는 붙여넣기) → {blocks, pos}. 첫 글 블록은 그 자리 앞 글에, 끝 글 블록은 뒤 글에 잇는다.
   *  문단 속성: 앞(뒤) 글이 없는 쪽 문단은 붙인 문단의 속성(제목·목록 등)을, 있으면 원래 문단의 속성을 따른다(Word 와 같다). 원래 문단의 id 는 남는 문단이 잇는다
   *  closed = 붙이는 내용이 문단 끝으로 끝난다(복사한 글이 줄바꿈으로 끝남 · 블록 2개 이상) - 끝 블록은 뒤 글과 잇지 않고 제 속성째 따로, 뒤 글은 원래 문단(속성)으로 남는다.
   *           뒤 글이 없으면 빈 문단을 남기지 않는다(DP-P85 · Word 와 같다). 블록 하나(한 줄 복사)는 closed 여도 지금처럼 잇는다 */
  function insertBlocks(blocks, pos, list, newId, closed) {
    const i = idx(blocks, pos.id); if (i < 0 || !isText(blocks[i]) || !list || !list.length) return { blocks, pos };
    const cur = blocks[i], [head, tail] = split(cur.runs, pos.off), hasHead = length(head) > 0, hasTail = length(tail) > 0;
    const items = list.map((b) => (isText(b) ? { ...b, runs: normalize(b.runs) } : b));
    if (items.length === 1 && isText(items[0])) {
      const p = items[0], base = !hasHead && !hasTail ? { ...withAttrs(cur, p), id: cur.id } : cur;
      return { blocks: blocks.map((x, k) => (k === i ? { ...base, runs: join(join(head, p.runs), tail) } : x)), pos: { id: cur.id, off: length(head) + length(p.runs) } };
    }
    const made = []; let curUsed = false, k0 = 0, pos2 = null;
    if (isText(items[0])) { made.push({ ...(hasHead ? cur : withAttrs(cur, items[0])), id: cur.id, runs: join(head, items[0].runs) }); curUsed = true; k0 = 1; }
    else if (hasHead) { made.push({ ...cur, runs: head }); curUsed = true; }
    for (let k = k0; k < items.length; k++) {
      const b = items[k], last = k === items.length - 1;
      if (!isText(b)) { made.push(b); continue; }
      if (last && closed) {  // 끝 문단이 닫혀 있다 - 끝 블록은 제 속성째 따로 · 뒤 글은 아래에서 원래 문단으로(없으면 빈 문단을 만들지 않고 끝 블록 끝에 커서)
        const nid = curUsed ? b.id || newId() : cur.id; curUsed = true; made.push({ ...b, id: nid });
        if (!hasTail) pos2 = { id: nid, off: length(b.runs) };
      } else if (last) { const nid = curUsed ? b.id || newId() : cur.id; curUsed = true; made.push({ ...(hasTail ? withAttrs(b, cur) : b), id: nid, runs: join(b.runs, tail) }); pos2 = { id: nid, off: length(b.runs) }; }
      else made.push({ ...b, id: b.id || newId() });
    }
    if (!pos2) { const nid = curUsed ? newId() : cur.id; made.push({ ...cur, id: nid, runs: tail }); pos2 = { id: nid, off: 0 }; }  // 끝이 표·그림이면 뒤 글은 새 문단으로(커서 자리)
    return { blocks: [...blocks.slice(0, i), ...made, ...blocks.slice(i + 1)], pos: pos2 };
  }

  // ---------------------------------------------------------------- 댓글 표지(cm) - 순수 함수(페이지 어댑터 · DOCX 와 같은 규칙 · tests/nexa_text_check.js)
  //   blocks 는 한 편집기의 블록 목록(본문 · 표 칸 · 글 상자). cmRemove · cmIds · cmPaste · cmText 는 표 칸 안까지 내려간다(바뀐 것만 새 객체)
  /** 블록들의 글 조각마다 fn(runs) → runs(같은 배열이면 그대로) - 표 칸 안까지. 바뀐 것이 없으면 같은 배열을 돌려준다 */
  function cmMapRuns(blocks, fn) {
    let changed = false;
    const out = (blocks || []).map((b) => {
      if (!b || typeof b !== "object") return b;
      if (isText(b)) { const r = fn(b.runs); if (r === b.runs) return b; changed = true; return { ...b, runs: r }; }
      if (b.type !== "table" || !Array.isArray(b.rows)) return b;
      let tch = false;
      const rows = b.rows.map((row) => {
        if (!row || !Array.isArray(row.cells)) return row;
        let rch = false;
        const cells = row.cells.map((c) => { if (!c || !Array.isArray(c.blocks)) return c; const nb = cmMapRuns(c.blocks, fn); if (nb === c.blocks) return c; rch = true; return { ...c, blocks: nb }; });
        if (!rch) return row; tch = true; return { ...row, cells };
      });
      if (!tch) return b; changed = true; return { ...b, rows };
    });
    return changed ? out : blocks;
  }
  /** 글 조각들의 댓글 표지에서 keep(id) 가 거짓인 id 를 뗀다 - 바뀐 것이 없으면 같은 배열 */
  function cmFilterRuns(runs, keep) {
    if (!(runs || []).some((r) => r && r.cm)) return runs;
    let ch = false;
    const out = runs.map((r) => {
      if (!r || !r.cm) return r;
      const ids = cmList(r.cm), k = ids.filter(keep); if (k.length === ids.length) return r;
      ch = true; const y = { ...r }; if (k.length) y.cm = cmStr(k); else delete y.cm; return y;
    });
    return ch ? normalize(out) : runs;
  }
  /** 조각들의 [from, to) 에 댓글 id 를 더한다(겹치면 "c1 c7") */
  function cmAddRuns(runs, from, to, id) {
    if (to <= from || !id) return normalize(runs);
    const mid = slice(runs, from, to).map((r) => { const m = marksOf(r); m.cm = cmStr([...cmList(m.cm), String(id)]); return mk(r.t, m); });
    return normalize([...slice(runs, 0, from), ...mid, ...slice(runs, to)]);
  }
  /** 구간(위치 a · f - 이 블록 목록 맨 위 단계의 글 블록)에 댓글 id 를 단다 → 새 블록 목록. 여러 문단에 걸쳐도 된다(사이의 표 · 그림은 건너뛴다) */
  function cmAdd(blocks, a, f, id) {
    const sp = spans(blocks, a, f); if (!sp.length || !id) return blocks;
    const by = new Map(sp.map((x) => [x.i, x]));
    return blocks.map((x, k) => (by.has(k) ? { ...x, runs: cmAddRuns(x.runs, by.get(k).from, by.get(k).to, id) } : x));
  }
  /** 그 댓글의 표지를 모두 뗀다(표 칸 안까지) */
  const cmRemove = (blocks, id) => cmMapRuns(blocks, (rs) => cmFilterRuns(rs, (x) => x !== id));
  /** 표지를 모두 뗀다(복제한 글 상자 등) */
  const cmStrip = (blocks) => cmMapRuns(blocks, (rs) => cmFilterRuns(rs, () => false));
  /** 블록들에 달린 댓글 id 전부(표 칸 안까지) - into 에 더해 돌려준다 */
  function cmIds(blocks, into) {
    const out = into || new Set();
    cmMapRuns(blocks, (rs) => { for (const r of rs || []) for (const x of cmList(r && r.cm)) out.add(x); return rs; });
    return out;
  }
  const asSet = (v) => (v instanceof Set ? v : new Set(Array.isArray(v) ? v : []));
  /** 붙여넣는 블록의 댓글 표지 - 문서에 이미 달린 id(복사 = 복제 금지)와 스레드가 없는 id(다른 문서에서 온 것)는 떼고,
   *  스레드는 있는데 문서에 표지가 없는 id(잘라 낸 것 = 옮기기)만 남긴다. inDoc = 지금 문서의 표지 id · threads = 문서 comments 의 스레드 id */
  function cmPaste(blocks, inDoc, threads) {
    const d = asSet(inDoc), t = asSet(threads);
    return cmMapRuns(blocks, (rs) => cmFilterRuns(rs, (x) => t.has(x) && !d.has(x)));
  }
  /** 이 블록 목록 맨 위 단계에서 그 댓글이 걸친 구간 {a, f} - 첫 표지 글자부터 마지막 표지 글자까지(없으면 null) */
  function cmSpan(blocks, id) {
    let a = null, f = null;
    for (const b of blocks || []) {
      if (!isText(b)) continue;
      let pos = 0;
      for (const r of b.runs || []) { const end = pos + r.t.length; if (cmList(r.cm).includes(id)) { if (!a) a = { id: b.id, off: pos }; f = { id: b.id, off: end }; } pos = end; }
    }
    return a ? { a, f } : null;
  }
  /** 그 댓글이 걸친 글(표 칸 안까지 · 그림 자리 글자는 뺀다) */
  function cmText(blocks, id) {
    const out = [];
    cmMapRuns(blocks, (rs) => { for (const r of rs || []) if (cmList(r && r.cm).includes(id) && !atom(r)) out.push(r.t); return rs; });
    return out.join("");
  }

  // ---------------------------------------------------------------- 슬라이드 글 표기(**굵게** 등) ↔ runs (PG-108)
  //   슬라이드 편집기는 덱에 글을 표기 문자열로 둔다(render.js runs / common.py runs 가 푼다). 글을 고칠 때만 이 엔진을 쓰고, 끝나면 다시 표기로 적는다.
  const MARKUP_KEYS = ["b", "i", "u", "s", "sup", "sub", "c", "hl", "link", "size"];  // size = 글자 단위 크기(pt - 표기는 [[sz:px|글]], px = pt ÷ 0.75)
  /** 표기 막음 글자 빼기(Render.markUnesc - 별 뒤 U+200A · 기울임 앞뒤 · 조각 경계 · 겹친 표기 사이 U+200B) - 편집 상자 · 복사에 보이지 않게(PG-183).
   *  막아 둔 쪽 번호 글 {\u200bpage} 만은 그대로 둔다 - 빼면 다시 적을 때 쪽 번호 자리({page})가 된다. Render 가 없으면 그대로 */
  const unescRun = (t) => {
    const R = root.Render; if (!R || !R.markUnesc) return t;
    return R.markUnesc(String(t).split("{\u200bpage}").join("\u0001")).split("\u0001").join("{\u200bpage}");
  };
  /** render.js runs() 의 결과 [[글, {bold, italic, underline, strike, sup, sub, color, bg, link}]] → runs.
   *  run 글의 막음 글자는 뺀다(unescRun) - 편집 상자를 여는 자리(studio.js richEdit)와 '손대지 않은 줄' 판정 · 다시 적은 표기의 견줌이 모두 이 함수를 거쳐 같은 변환이다 */
  function fromPairs(pairs) {
    return normalize((pairs || []).map((p) => {
      const st = p[1] || {}, r = { t: unescRun(p[0]) };
      if (st.bold) r.b = true; if (st.italic) r.i = true; if (st.underline) r.u = true; if (st.strike) r.s = true;
      if (st.sup) r.sup = true; if (st.sub) r.sub = true; if (st.color) r.c = st.color; if (st.bg) r.hl = st.bg; if (st.link) r.link = st.link;
      if (st.size) r.size = Math.round(st.size * 75) / 100;  // 표기 크기 px → 편집 엔진 pt
      return r;
    }));
  }
  /** 표기로 적을 수 있는 서식만 남긴다(글꼴·윗주·각주는 슬라이드 글 표기에 없다 · 밑줄 종류는 한 가지 · 크기는 [[sz:px|글]]) */
  //   글자처럼 놓인 그림(img 조각)은 슬라이드 글에 없다 - 버린다(슬라이드로 새지 않게)
  function markupRuns(runs) { return normalize((runs || []).filter((r) => r && !atom(r)).map((r) => { const o = { t: r.t }; for (const k of MARKUP_KEYS) if (r[k]) o[k] = k === "u" ? true : r[k]; return o; })); }
  /** runs → 표기 글. 안쪽부터 첨자 · 취소선 · 기울임 · 밑줄 · 형광 · 색 · 굵게 · 링크 순으로 감싼다(굵게 + primary 색 = ==강조==).
   *  표기로 못 적는 조합(기울임 앞뒤 빈칸 · 기울임 안의 별 · 대괄호 꼴 겹침 · 첨자 안의 } 등)은 다시 풀어 보면 달라진다 - 부르는 쪽이 fromPairs(파서(결과))와 견줘 알아낸다.
   *  PG-183: run 글은 Render.markEsc 로 막고(글 속 * == [[ {page} 가 표기로 읽히지 않게) · 기울임은 Render.markItalic(앞뒤 빈칸은 밖 · 양쪽 U+200B) ·
   *  감싸기는 Render.markWrap · 이웃 조각 잇기는 Render.markJoin - NexaClip.markRun(서식 있는 붙여넣기)과 같은 함수다. 기울임 글 속의 별은 그 글자만 기울임 밖으로 뺀다.
   *  Render 가 없는 화면(페이지 편집기 - 슬라이드 표기를 쓰지 않는다)에서는 막지 않고 예전처럼 이어 붙인다.
   *  왕복: fromPairs(Render.runs(toMarkup(runs))) 의 (글 · 서식) = markupRuns(runs) - 위의 못 적는 조합만 빼고(nexa_text_check) */
  function toMarkup(runs) {
    const R = root.Render && root.Render.markEsc ? root.Render : null;
    // {page}(쪽 번호 자리)는 막지 않는다 - 편집 상자에 보이는 {page} 는 덱의 자리 표시였다(막아 둔 글 {\u200bpage} 는 fromPairs 가 그대로 두어 글로 남는다)
    //   ({ 는 남겨 앞의 _ ^ 가 _\u200b{page} 로 막히게 - 아래 첨자 _{page} 로 읽히지 않게)
    const E = R ? (t) => R.markEsc(String(t).split("{page}").join("{\u0001")).split("{\u0001").join("{page}") : (t) => String(t), W = R ? R.markWrap : (a, s, z) => a + s + z, I = R ? R.markItalic : (s) => "*" + s + "*", J = R ? R.markJoin : (l) => l.join("");
    const list = [];
    for (const r of markupRuns(runs)) {
      if (!(R && r.i && r.t.includes("*"))) { list.push(r); continue; }
      const { i, ...noI } = r;  // 기울임 표기의 안 글에는 별을 둘 수 없다 - 별 글자만 기울임 없이
      for (const p of r.t.split(/(\*+)/)) if (p) list.push(p[0] === "*" ? { ...noI, t: p } : { ...r, t: p });
    }
    return J(list.map((r) => {
      let s = E(r.t);
      if (r.sup) s = W("^{", s, "}"); else if (r.sub) s = W("_{", s, "}");
      if (r.s) s = W("~~", s, "~~");
      if (r.i) { const it = I(s); if (it != null) s = it; }  // 빈칸뿐인 기울임은 적지 않는다(표기가 없다)
      if (r.u) s = W("__", s, "__");
      // [[…|…]] 꼴(형광 · 색 · 링크)은 서로 겹쳐 적을 수 없다(안쪽의 ]] 에서 끊긴다) - 색과 형광은 한 꼴([[색,bg:색|글]])로, 링크가 있으면 링크만 적는다. 빠진 것은 부르는 쪽이 알아낸다
      const strong = r.b && r.c === "primary" && !r.link, sz = r.size > 0 && !r.link ? ",sz:" + Math.round((r.size / 0.75) * 100) / 100 : "";  // 크기(pt → px)는 색 · 형광 꼴 끝에 ,sz:px
      if (r.hl && !r.link && (!r.c || strong)) s = W("[[bg:" + r.hl + sz + "|", s, "]]");
      if (r.c && !strong && !r.link) s = W("[[" + r.c + (r.hl ? ",bg:" + r.hl : "") + sz + "|", s, "]]");  // 색 + 형광은 한 꼴로 [[색,bg:색|글]]
      if (sz && !(r.hl && (!r.c || strong)) && !(r.c && !strong)) s = W("[[sz:" + sz.slice(4) + "|", s, "]]");  // 크기만 - [[sz:px|글]]
      if (strong) s = W("==", s, "=="); else if (r.b) s = W("**", s, "**");
      if (r.link) s = W("[[link:" + r.link + "|", s, "]]");
      return s;
    }));
  }
  /** runs 를 줄바꿈에서 나눈다 - 슬라이드 글은 한 줄이 한 문단이라 문단 안 줄바꿈도 줄 나눔이 된다 */
  function splitLines(runs) {
    const out = [[]];
    for (const r of runs || []) { const parts = String(r.t).split("\n"); parts.forEach((t, k) => { if (k) out.push([]); if (t) out[out.length - 1].push({ ...r, t }); }); }
    return out;
  }

  // ---------------------------------------------------------------- 그리기(DOM)
  function paintRun(span, r, opts) {
    opts = opts || {};
    const st = span.style;
    if (r.b) st.fontWeight = "700";
    if (r.i) st.fontStyle = "italic";
    const deco = [r.u ? "underline" : "", r.s || r.ds ? "line-through" : ""].filter(Boolean).join(" ");
    if (deco) st.textDecoration = deco;
    if (r.u && r.u !== true) st.textDecorationStyle = { double: "double", dot: "dotted", dash: "dashed", wave: "wavy" }[r.u] || "";
    else if (r.ds) st.textDecorationStyle = "double";  // 이중 취소선
    if (r.u && r.uc) st.textDecorationColor = r.uc;  // 밑줄 색(취소선이 같이 있으면 둘 다 그 색 - CSS 한계)
    if (r.caps === "all") st.textTransform = "uppercase"; else if (r.caps === "small") st.fontVariant = "small-caps";
    if (typeof r.sp === "number" && r.sp) st.letterSpacing = r.sp + "pt";
    if (r.c) st.color = opts.color ? opts.color(r.c) : r.c;
    if (r.hl) st.backgroundColor = opts.color ? opts.color(r.hl) : r.hl;
    if (r.sup || r.sub) { st.verticalAlign = r.sup ? "super" : "sub"; st.fontSize = "0.7em"; }
    if (r.font) st.fontFamily = opts.font ? opts.font(r.font) : r.font;
    if (r.size) st.fontSize = r.size + "pt";
    if (r.link) { span.dataset.link = r.link; span.classList.add("nt-link"); }
    if (r.ruby) span.dataset.ruby = r.ruby;
    if (r.fn) { span.dataset.fn = r.fn; span.title = r.fn; if (r.fnr) span._fnr = r.fnr; }  // 서식 있는 각주 글 - 쪽 아래 각주가 그린다(page.js drawNotes)
    if (r.en) { span.dataset.en = r.en; span.title = r.fn ? `${r.fn}\n미주: ${r.en}` : `미주: ${r.en}`; }  // 번호(data-enn)는 화면이 문서 순서로 단다(page.js numberNotes)
    if (r.cm) span.dataset.cm = r.cm;  // 댓글 범위(공백으로 이은 스레드 id - 화면이 [data-cm~=id] 로 칠하고 표지 자리를 잰다 · 인쇄 · 렌더에는 보이지 않는다)
  }
  /** 문단 요소에 글 조각을 그린다 - 편집기(mount)와 인쇄·미리 보기(page-render.js)가 같이 쓴다. opts: color(c) · font(f) 토큰 → CSS 값 */
  /** 글자처럼 놓인 그림 - <span.nt-img contenteditable=false><img><span.nt-img-ch>OBJ</span></span>.
   *  안쪽 글자는 화면에서 숨기지만 텍스트 노드로 남긴다 - 위치(Range 글 길이)·조합 뒤 비교(textContent)·쪽 나눔의 글자 위치가 모형과 그대로 맞게. opts.asset(src) → 주소 */
  function imageRunEl(doc, r, opts) {
    const im = r.img || {}, sp = doc.createElement("span");
    sp.className = "nt-img"; sp.dataset.img = "1"; sp.contentEditable = "false";
    const img = doc.createElement("img"); img.draggable = false;
    img.src = opts && opts.asset ? opts.asset(im.src || "") : im.src || ""; img.alt = im.alt || "";
    // 너비(mm) + 비율(w/h) - 칸이 좁아 max-width 로 줄어도 비율이 지켜지게 높이는 aspect-ratio 로(그림이 뜨기 전에도 자리를 잡는다)
    if (+im.w > 0) img.style.width = +im.w + "mm";
    if (+im.w > 0 && +im.h > 0) img.style.aspectRatio = `${+im.w} / ${+im.h}`; else if (+im.h > 0) img.style.height = +im.h + "mm";
    const ch = doc.createElement("span"); ch.className = "nt-img-ch"; ch.textContent = OBJ;
    sp.append(img, ch);
    if (r.link) { sp.dataset.link = r.link; sp.classList.add("nt-link"); }
    if (r.cm) sp.dataset.cm = r.cm;
    return sp;
  }
  /** 필드 조각(상호 참조 ref · 캡션 번호 seq) - <span.nt-img.nt-fld contenteditable=false data-v><span.nt-img-ch>OBJ</span></span>.
   *  그림 조각과 같은 틀(.nt-img - 커서 · 고르기 · 쪽 나눔이 한 단위로 다룬다). 보이는 값은 data-v 를 ::before 로 - 글 길이는 늘 1(값이 바뀌어도 위치가 그대로).
   *  값은 opts.field(r) 가 주면 그것, 아니면 "?" - 화면이 그린 뒤 문서 전체를 보고 다시 채운다(page.js fillFields · 쪽 번호는 쪽 나눔 뒤) */
  function fieldRunEl(doc, r, opts) {
    const sp = doc.createElement("span");
    sp.className = "nt-img nt-fld"; sp.contentEditable = "false";
    if (r.ref) { sp.dataset.ref = r.ref.to; sp.dataset.show = r.ref.show === "page" || r.ref.show === "label" ? r.ref.show : "text"; } else sp.dataset.seq = r.seq;
    const v = opts && opts.field ? opts.field(r) : null; sp.dataset.v = v === null || v === undefined ? "?" : String(v);
    paintRun(sp, r, opts || {});
    const ch = doc.createElement("span"); ch.className = "nt-img-ch"; ch.textContent = OBJ; sp.appendChild(ch);
    return sp;
  }
  function fillRuns(el, runs, opts) {
    const doc = el.ownerDocument;
    el.replaceChildren();
    for (const r of runs || []) {
      if (r.img) { el.appendChild(imageRunEl(doc, r, opts)); continue; }
      if (r.ref || r.seq) { el.appendChild(fieldRunEl(doc, r, opts)); continue; }
      const sp = doc.createElement("span"); sp.textContent = r.t; paintRun(sp, r, opts); el.appendChild(sp);
    }
    // 빈 문단, 또는 줄바꿈으로 끝나는 문단은 마지막 줄이 높이를 갖게 <br> 을 둔다(글 길이에는 세지 않는다)
    if (!runs || !runs.length || /\n$/.test(runs[runs.length - 1].t)) el.appendChild(doc.createElement("br"));
  }

  // ---------------------------------------------------------------- 입력(DOM) - contenteditable 호스트에 붙인다(PG-031)
  //   mount(host, opts) → 편집기. **모델이 진실**이다: 입력(beforeinput)을 가로채 모델을 고치고 바뀐 블록만 다시 그린 뒤 선택을 되돌린다.
  //   한글 조합(IME) 중에는 브라우저가 DOM 을 고치게 두고 조합이 끝나면 그 문단의 글을 모델과 비교해(앞뒤 같은 부분을 빼고) 읽어 들인다.
  //   opts: get() → blocks · set(blocks, why) 저장(why = "type" | "delete" | "enter" | "format" | "paste" | "ime" - 실행 취소 묶음용)
  //         newId() · nextStyle(block) → 문단 끝에서 Enter 뒤의 스타일(없으면 물려받음) · renderBlock(block) → 글이 아닌 블록의 요소
  //         decorate(el, block) 문단 요소 꾸미기(스타일·정렬) · color(c) · font(f) 토큰 → CSS 값 · onSelect(state) · undo() · redo()
  //         pasteHtml(html, plain) → 붙일 블록 [{ type: "p", runs }] | null(선택 - 붙여넣기(Ctrl+V)의 text/html 을 화면이 블록으로 바꾼다 · null = 전처럼 text/plain 글.
  //           슬라이드 글 편집만 준다(PG-182 - 슬라이드 글 표기로 옮길 수 있는 서식만) · 페이지는 제 paste 듣개(richPaste)가 먼저 받는다)
  function mount(host, opts) {
    const doc = host.ownerDocument, win = doc.defaultView;
    host.contentEditable = "true"; host.spellcheck = false; host.classList.add("nt-host");
    let drawn = new Map();   // id → {block, el} - 블록 객체가 그대로면 요소를 다시 만들지 않는다
    let pending = null;      // 선택이 비었을 때 켜 둔 서식(굵게를 누르고 치기) - 다음 입력에 쓰고, 다른 곳으로 가면 버린다
    let pendAt = null, composing = false, compId = null;
    const blocks = () => opts.get() || [];
    const esc = (s) => (win.CSS && win.CSS.escape ? win.CSS.escape(s) : String(s).replace(/"/g, '\\"'));

    const fill = (el, runs) => fillRuns(el, runs, opts);
    function blockEl(b) {
      let el;
      if (isText(b)) { el = doc.createElement("div"); el.className = "nt-p"; fill(el, b.runs); if (opts.decorate) opts.decorate(el, b); }
      else { el = (opts.renderBlock && opts.renderBlock(b)) || doc.createElement("div"); el.classList.add("nt-obj"); el.contentEditable = "false"; }
      el.dataset.id = b.id;
      return el;
    }
    /** 모델대로 그린다 - 객체가 바뀐 블록만 새로 만든다. force = 그 id 는 무조건 다시(조합 뒤 DOM 이 어긋났을 때) */
    function render(force) {
      const next = new Map(), els = [];
      for (const b of blocks()) {
        const old = drawn.get(b.id);
        const el = old && old.block === b && b.id !== force && old.el.isConnected ? old.el : blockEl(b);
        next.set(b.id, { block: b, el }); els.push(el);
      }
      drawn = next;
      let same = host.childNodes.length === els.length;
      for (let k = 0; same && k < els.length; k++) same = host.childNodes[k] === els[k];
      if (same) return;
      // 남는 요소의 차례가 그대로면(블록을 넣고 빼기만 - 예: 문서 끝 미주 묶음) 바뀐 것만 고친다 - 선택이 든 요소를 떼었다 붙이지 않게
      const keep = new Set(els), kids = [...host.childNodes], had = new Set(kids), stay = kids.filter((x) => keep.has(x)), order = els.filter((x) => had.has(x));
      if (stay.length !== order.length || stay.some((x, k) => x !== order[k])) { host.replaceChildren(...els); return; }
      for (const x of kids) if (!keep.has(x)) x.remove();
      els.forEach((x, k) => { if (host.childNodes[k] !== x) host.insertBefore(x, host.childNodes[k] || null); });
    }
    const elOf = (id) => (drawn.get(id) || {}).el || host.querySelector(`[data-id="${esc(id)}"]`);

    /** DOM 위치 → 모델 위치 */
    function pointFrom(node, offset) {
      if (!node || !host.contains(node)) return null;
      if (node === host) {  // 호스트 자체가 선택 기준(블록 사이) - 그 자리 블록의 맨 앞 또는 앞 블록의 끝
        const kids = host.children; if (!kids.length) return null;
        if (offset < kids.length) return { id: kids[offset].dataset.id, off: 0 };
        const last = kids[kids.length - 1], lb = (drawn.get(last.dataset.id) || {}).block;
        return { id: last.dataset.id, off: isText(lb) ? length(lb.runs) : 0 };
      }
      let el = node.nodeType === 1 ? node : node.parentElement;
      while (el && el.parentElement !== host) el = el.parentElement;
      if (!el || !el.dataset.id) return null;
      const b = (drawn.get(el.dataset.id) || {}).block;
      if (!isText(b)) return { id: el.dataset.id, off: 0 };
      const r = doc.createRange(); r.selectNodeContents(el);
      try { r.setEnd(node, offset); } catch (e) { return { id: b.id, off: 0 }; }
      return { id: b.id, off: Math.min(r.toString().length, length(b.runs)) };  // <br> 은 글이 아니라 세지 않는다
    }
    /** 모델 위치 → DOM 위치 [node, offset] */
    function domPoint(pos) {
      const el = elOf(pos.id); if (!el) return null;
      const w = doc.createTreeWalker(el, 4 /* SHOW_TEXT */); let left = pos.off, n, last = null;
      // 그림(.nt-img - 고칠 수 없는 span) 안의 글자에 커서를 두지 않는다 - 그 span 의 앞/뒤(부모 요소 기준 자식 색인)로
      const outside = (t, after) => { const sp = t.parentNode.closest(".nt-img"), par = sp.parentNode; return [par, [...par.childNodes].indexOf(sp) + (after ? 1 : 0)]; };
      const inImg = (t) => t.parentNode && t.parentNode.closest && !!t.parentNode.closest(".nt-img");
      while ((n = w.nextNode())) { if (left <= n.data.length) return inImg(n) ? outside(n, left > 0) : [n, left]; left -= n.data.length; last = n; }
      return last ? (inImg(last) ? outside(last, true) : [last, last.data.length]) : [el, 0];
    }
    /** 문단 요소 안에서 위치 off 의 그림 요소(.nt-img) - 없으면 null */
    function imageElAt(id, off) {
      const el = elOf(id); if (!el) return null;
      const w = doc.createTreeWalker(el, 4); let left = off, n;
      while ((n = w.nextNode())) { if (left < n.data.length) { const sp = n.parentNode && n.parentNode.closest && n.parentNode.closest(".nt-img"); return left === 0 && sp ? sp : null; } left -= n.data.length; }
      return null;
    }
    /** 선택이 그림 조각 하나를 꼭 덮으면 {id, off, img} - 속성 탭의 '그림 (글자처럼)' · 지우기·크기 바꾸기 */
    function imageSel(s) {
      s = s || selection(); if (!s || s.a.id !== s.f.id) return null;
      const off = Math.min(s.a.off, s.f.off); if (Math.max(s.a.off, s.f.off) !== off + 1) return null;
      const b = blocks()[idx(blocks(), s.a.id)], r = isText(b) ? imageAt(b.runs, off) : null;
      return r ? { id: b.id, off, img: r.img } : null;
    }
    let imgMarked = null;
    function markImage() {
      const hit = imageSel(), el = hit ? imageElAt(hit.id, hit.off) : null;
      if (imgMarked && imgMarked !== el) imgMarked.classList.remove("sel");
      if (el) el.classList.add("sel"); imgMarked = el;
    }
    /** 이 편집기의 것인가 - 안에 다른 편집기(표 칸)가 들어 있을 수 있다. 가장 가까운 편집기 호스트가 이 호스트일 때만 */
    const mine = (node) => { const el = node && (node.nodeType === 1 ? node : node.parentElement); return !!el && el.closest(".nt-host") === host; };
    function selection() {
      const s = doc.getSelection(); if (!s || !s.rangeCount || !host.contains(s.anchorNode) || !mine(s.anchorNode) || !mine(s.focusNode)) return null;
      const a = pointFrom(s.anchorNode, s.anchorOffset), f = pointFrom(s.focusNode, s.focusOffset);
      return a && f ? { a, f } : null;
    }
    function select(a, f) {
      const pa = domPoint(a), pf = domPoint(f || a); if (!pa || !pf) return;
      const s = doc.getSelection();
      if (s.setBaseAndExtent) s.setBaseAndExtent(pa[0], pa[1], pf[0], pf[1]);
      else { const r = doc.createRange(); r.setStart(pa[0], pa[1]); r.collapse(true); s.removeAllRanges(); s.addRange(r); }
    }
    function commit(bs, pos, why, force) { opts.set(bs, why); render(force); if (pos) select(pos); notify(); }
    const state = () => { const s = selection(); return { sel: s, marks: s ? { ...marksInRange(blocks(), s.a, s.f), ...(pending && collapsed(s.a, s.f) ? pending : {}) } : {} }; };
    function notify() { markImage(); if (opts.onSelect) opts.onSelect(state()); }
    function usePending(pos) { const m = pending && pendAt && collapsed(pendAt, pos) ? cleanPending(pos) : undefined; pending = pendAt = null; return m; }
    function cleanPending(pos) {  // 그 자리의 서식에 켜 둔 것을 얹는다(false 는 끔)
      const i = idx(blocks(), pos.id), base = i >= 0 && isText(blocks()[i]) ? marksAt(blocks()[i].runs, pos.off) : {};
      const m = { ...base, ...pending }; for (const k of Object.keys(m)) if (m[k] === false) delete m[k];
      return m;
    }

    /** 선택 구간을 지우고 그 자리에 무언가를 한다 - fn(blocks, pos) → {blocks, pos} */
    function replaceSel(fn, why, range) {
      const s = range || selection(); if (!s) return;
      let r = collapsed(s.a, s.f) ? { blocks: blocks(), pos: s.a } : deleteRange(blocks(), s.a, s.f);
      if (fn) r = fn(r.blocks, r.pos);
      commit(r.blocks, r.pos, why);
    }
    function typeText(s, range) {
      // 고른 글 위에 치면 그 글의 첫 글자 서식을 잇는다(굵은 낱말을 골라 치면 굵게) - 지운 뒤의 자리 서식(앞 글자)이 아니라
      const cur = range || selection(); let first;
      if (cur && !collapsed(cur.a, cur.f)) {
        const o = ordered(blocks(), cur.a, cur.f), b = o && blocks()[idx(blocks(), o[0].id)];
        const r = isText(b) ? slice(b.runs, o[0].off, o[0].off + 1)[0] : null;
        if (r && !atom(r)) { first = typingMarks(marksOf(r), true); if (r.cm) first.cm = r.cm; }  // 고른 글이 댓글 안이면 친 글도 그 댓글 안(replaceText 와 같다) · 그림을 골라 치면 그 자리(앞 글)의 서식으로 - 지운 뒤 insertAt 의 marksAt 이 정한다
      }
      replaceSel((bs, pos) => { const m = usePending(pos) || first; return insertAt(bs, pos, s, m); }, "type", range);
    }
    function del(forward, e) {
      const s = selection(); if (!s) return;
      if (!collapsed(s.a, s.f)) return replaceSel(null, "delete");
      // 지울 범위는 브라우저가 계산한 것을 쓴다(낱말 단위 · 이모지·조합 문자 한 덩어리) - 없으면 한 코드 단위
      const tr = e && e.getTargetRanges ? e.getTargetRanges()[0] : null;
      if (tr) {
        const a = pointFrom(tr.startContainer, tr.startOffset), b = pointFrom(tr.endContainer, tr.endOffset);
        if (a && b && !collapsed(a, b)) return replaceSel(null, "delete", { a, f: b });
      }
      const j = forward ? joinForward(blocks(), s.a) : joinBackward(blocks(), s.a);
      if (j) return commit(j.blocks, j.pos, "delete");
      const i = idx(blocks(), s.a.id), b = blocks()[i]; if (!isText(b)) return;
      const from = forward ? s.a.off : s.a.off - 1; if (from < 0 || from >= length(b.runs)) return;
      replaceSel(null, "delete", { a: { id: b.id, off: from }, f: { id: b.id, off: from + 1 } });
    }
    function enter() {
      replaceSel((bs, pos) => {
        const i = idx(bs, pos.id), b = bs[i];
        const atEnd = isText(b) && pos.off === length(b.runs);
        return splitAt(bs, pos, opts.newId(), atEnd && opts.nextStyle ? opts.nextStyle(b) : undefined);
      }, "enter");
    }
    function paste(dt, rich) {
      const plain = dt ? dt.getData("text/plain") : "";
      if (rich && opts.pasteHtml && dt) {  // 서식 있는 붙여넣기(화면이 opts.pasteHtml 을 줄 때만 - PG-182) - 못 바꾸면(null) 아래 글 붙여넣기
        let html = "", list = null; try { html = dt.getData("text/html") || ""; } catch (x) { html = ""; }
        if (html) { try { list = opts.pasteHtml(html, plain); } catch (x) { list = null; } }
        if (list && list.length) { replaceSel((bs, pos) => insertBlocks(bs, pos, list, opts.newId), "paste"); return; }
      }
      if (!plain) return;
      replaceSel((bs, pos) => insertParas(bs, pos, plainToParagraphs(plain, usePending(pos) || marksInRange(bs, pos, pos)), opts.newId), "paste");
    }
    /** 서식 켜고 끄기 - 선택이 비었으면 다음 입력에 쓸 서식으로 켜 둔다 */
    function toggle(key, value) {
      const s = selection(); if (!s) return;
      const v = value === undefined ? true : value;
      if (collapsed(s.a, s.f)) {
        const cur = { ...marksInRange(blocks(), s.a, s.f), ...(pending && pendAt && collapsed(pendAt, s.a) ? pending : {}) };
        pending = { ...(pendAt && collapsed(pendAt, s.a) ? pending : {}), [key]: (BOOL.has(key) ? !!cur[key] : cur[key] === v) ? false : v };
        pendAt = s.a; return notify();
      }
      const [a, f] = [s.a, s.f];
      opts.set(markRange(blocks(), a, f, key, v, true), "format"); render(); select(a, f); notify();
    }
    /** 서식 값을 정한다(색·크기·글꼴처럼 켜고 끄기가 아닌 것) - null 이면 벗긴다 */
    function setMarkSel(key, value) {
      const s = selection(); if (!s) return;
      if (collapsed(s.a, s.f)) { pending = { ...(pendAt && collapsed(pendAt, s.a) ? pending : {}), [key]: value === null || value === undefined ? false : value }; pendAt = s.a; return notify(); }
      opts.set(markRange(blocks(), s.a, s.f, key, value === undefined ? null : value, false), "format"); render(); select(s.a, s.f); notify();
    }
    function blockAttrs(attrs) {
      const s = selection(); if (!s) return;
      opts.set(setBlockAttrs(blocks(), s.a, s.f, attrs), "format"); render(); select(s.a, s.f); notify();
    }
    /** DOM 이 모델과 어긋났을 때(조합 입력 · 맞춤법 교정 · 끌어 놓기) 그 문단의 글을 읽어 들인다 - 앞뒤 같은 부분을 빼고 가운데만 바꾼다 */
    function syncBlock(id, why) {
      const el = elOf(id), i = idx(blocks(), id), b = blocks()[i]; if (!el || !isText(b)) return;
      const now = el.textContent, old = text(b.runs);
      const s = selection(), caret = s && s.f.id === id ? null : s && s.f;  // 같은 문단이면 아래에서 DOM 기준으로 다시 잰다
      let off = null;
      if (s && s.f.id === id) { const ds = doc.getSelection(), r = doc.createRange(); r.selectNodeContents(el); try { r.setEnd(ds.focusNode, ds.focusOffset); off = r.toString().length; } catch (e) { off = now.length; } }
      if (now === old) { render(id); if (off !== null) select({ id, off }); return; }
      let p = 0; while (p < now.length && p < old.length && now[p] === old[p]) p++;
      let q = 0; while (q < now.length - p && q < old.length - p && now[now.length - 1 - q] === old[old.length - 1 - q]) q++;
      const m = usePending({ id, off: p });
      const runs = replaceText(b.runs, p, old.length - q, now.slice(p, now.length - q), m);
      commit(blocks().map((x, k) => (k === i ? { ...x, runs } : x)), off !== null ? { id, off: Math.min(off, now.length) } : caret, why || "ime", id);
    }

    const FMT = { formatBold: "b", formatItalic: "i", formatUnderline: "u", formatStrikeThrough: "s", formatSuperscript: "sup", formatSubscript: "sub" };
    function onBeforeInput(e) {
      if (!mine(e.target)) return;
      const t = e.inputType || "";
      if (composing || e.isComposing || t === "insertCompositionText" || t === "deleteCompositionText") return;  // 조합 중 - 브라우저에 맡긴다
      e.preventDefault();
      if (t === "insertText" || t === "insertReplacementText") typeText(e.data != null ? e.data : (e.dataTransfer ? e.dataTransfer.getData("text/plain") : ""));
      else if (t === "insertParagraph") enter();
      else if (t === "insertLineBreak") typeText("\n");
      else if (t === "insertFromPaste" || t === "insertFromDrop" || t === "insertFromYank") paste(e.dataTransfer, t === "insertFromPaste");  // 서식 있는 붙여넣기는 붙여넣기만(끌어 놓기 · yank 는 전처럼 글)
      else if (t.startsWith("delete")) del(/Forward/.test(t), e);
      else if (FMT[t]) toggle(FMT[t]);
      else if (t === "historyUndo") { if (opts.undo) opts.undo(); }
      else if (t === "historyRedo") { if (opts.redo) opts.redo(); }
      // 그 밖(insertOrderedList 등)은 막기만 한다 - 목록·표는 문단 속성으로 다룬다
    }
    function onCompStart(e) {
      if (e && !mine(e.target)) return;
      const s = selection();
      if (s && !collapsed(s.a, s.f)) replaceSel(null, "delete");  // 고른 글 위에서 조합을 시작하면 먼저 모델에서 지운다(DOM 이 여러 문단을 합치기 전에)
      const s2 = selection(); compId = s2 ? s2.f.id : null; composing = true;
    }
    function onCompEnd() { composing = false; const id = compId; compId = null; if (id) syncBlock(id, "ime"); }
    function onInput(e) {  // 우리가 막지 못한 DOM 변경
      if (e && !mine(e.target)) return;  // 안쪽 편집기(표 칸)의 일(조합은 compositionend 가 처리) - 선택이 있는 문단을 읽어 들인다
      if (composing || (e && e.isComposing)) return;
      const s = selection(); if (s) syncBlock(s.f.id, "type");
    }
    function onKeyDown(e) {
      if (!mine(e.target) || composing || e.isComposing) return;
      const mod = e.ctrlKey || e.metaKey; if (!mod || e.altKey) return;
      const k = e.key.toLowerCase();
      if (k === "b" || k === "i" || k === "u") { e.preventDefault(); toggle(k); }
      else if (k === "z") { e.preventDefault(); if (e.shiftKey) { if (opts.redo) opts.redo(); } else if (opts.undo) opts.undo(); }
      else if (k === "y") { e.preventDefault(); if (opts.redo) opts.redo(); }
    }
    /** 그림(.nt-img)을 누르면 그 그림 한 글자를 고른다(Delete·Backspace 로 지우고, 치면 바뀐다 - 속성 탭이 크기·배치를 보인다) */
    function onMouseDown(e) {
      const sp = e.button === 0 && e.target && e.target.closest ? e.target.closest(".nt-img") : null;
      if (!sp || !mine(sp) || composing) return;
      const p = pointFrom(sp.parentNode, [...sp.parentNode.childNodes].indexOf(sp)); if (!p) return;
      e.preventDefault();
      if (doc.activeElement !== host) host.focus({ preventScroll: true });
      select(p, { id: p.id, off: p.off + 1 }); notify();
    }
    function onSelChange() {
      if (composing) return;
      const s = selection(); if (!s) { if (imgMarked) { imgMarked.classList.remove("sel"); imgMarked = null; } return; }  // 선택이 이 편집기를 떠났다(안쪽 편집기 포함) - 그림 고른 표시를 끈다
      if (pending && !(pendAt && collapsed(s.a, s.f) && collapsed(pendAt, s.a))) pending = pendAt = null;
      notify();
    }
    /** 복사·잘라내기 - opts.richCopy(블록 사본, 잘라내기인가) → {html, plain} 이 있으면 서식 있는 HTML 로(Word · 다른 페이지에 서식째). 없으면 브라우저 기본 */
    function onCopy(e, cut) {
      if (!opts.richCopy || e.defaultPrevented || !e.clipboardData || composing || !mine(e.target)) return;
      const s = selection(); if (!s || collapsed(s.a, s.f)) return;
      const part = sliceBlocks(blocks(), s.a, s.f); if (!part.length) return;
      let r = null; try { r = opts.richCopy(part, !!cut); } catch (x) { r = null; }
      if (!r || !r.html) return;
      e.clipboardData.setData("text/plain", r.plain || ""); e.clipboardData.setData("text/html", r.html); e.preventDefault();
      if (cut) replaceSel(null, "delete");
    }
    const onCopyEv = (e) => onCopy(e, false), onCutEv = (e) => onCopy(e, true);
    host.addEventListener("copy", onCopyEv);
    host.addEventListener("cut", onCutEv);
    host.addEventListener("beforeinput", onBeforeInput);
    host.addEventListener("compositionstart", onCompStart);
    host.addEventListener("compositionend", onCompEnd);
    host.addEventListener("input", onInput);
    host.addEventListener("keydown", onKeyDown);
    host.addEventListener("mousedown", onMouseDown);
    doc.addEventListener("selectionchange", onSelChange);
    render();
    return {
      render, selection, select, state, toggle, setMark: setMarkSel, blockAttrs, typeText, enter, syncBlock,
      /** 잡아 둔 범위(a·f)에 서식을 건다 - DOM 선택·초점은 건드리지 않는다(도구줄 숫자 칸처럼 초점을 가진 컨트롤이 쓴다) */
      setMarkAt(a, f, key, value) { if (!a || !f || collapsed(a, f)) return; opts.set(markRange(blocks(), a, f, key, value === undefined ? null : value, false), "format"); render(); },
      /** 지금 자리(고른 것은 지우고)에 글을 붙인다 - 줄마다 문단(붙여넣기와 같은 길 · 골라 붙여넣기의 '글로') */
      pasteText(s) { if (s) paste({ getData: (k) => (k === "text/plain" ? String(s) : "") }); },  // 글만(text/html 은 빈 글 - 골라 붙여넣기의 '글로')
      /** 지금 자리(또는 range - 붙여넣기를 시작할 때 잡아 둔 선택)에 블록들을 넣는다(서식 있는 붙여넣기 · insertBlocks) */
      insertBlocks(list, range, closed) { if (list && list.length) replaceSel((bs, pos) => insertBlocks(bs, pos, list, opts.newId, closed), "paste", range); },
      /** 지금 자리(고른 것은 지우고)에 글자처럼 놓인 그림을 넣는다 - img = {src, w, h?, alt?}. 넣은 뒤 그 그림을 고른다 */
      insertImage(img, range) {
        if (!img || !img.src) return;
        replaceSel((bs, pos) => { const r = insertImageAt(bs, pos, img); return { blocks: r.blocks, pos: r.pos }; }, "paste", range);
        const s = selection(); if (s && s.f.off > 0) { select({ id: s.f.id, off: s.f.off - 1 }, s.f); notify(); }
      },
      /** 서식 복사(붓) 적용 - [a, f) 글의 서식을 marks 로 바꾸고(링크 · 윗주 · 각주 · 미주 · 댓글 · 그림 · 필드는 남김) 걸친 문단에 attrs 를 건다. 한 번의 실행 취소 */
      paint(a, f, marks, attrs) {
        if (!a || !f) return;
        let bs = blocks();
        if (!collapsed(a, f) && marks) for (const x of spans(bs, a, f)) bs = bs.map((y, k) => {
          if (k !== x.i) return y;
          let rs = clearMarks(y.runs, x.from, x.to, ["link", "ruby", "fn", "en"]);
          for (const [key, v] of Object.entries(marks)) rs = setMark(rs, x.from, x.to, key, v);
          return { ...y, runs: rs };
        });
        if (attrs) bs = setBlockAttrs(bs, a, f, attrs);
        opts.set(bs, "format"); render(); select(a, f); notify();
      },
      /** 지금 자리(고른 것은 지우고)에 필드 조각을 넣는다 - f = {ref: {to, show}} | {seq: 이름}. 앞 글자의 서식(굵게 등)을 잇는다 */
      insertField(f, range) {
        if (!f || !(f.ref || f.seq)) return;
        replaceSel((bs, pos) => {
          const i = idx(bs, pos.id); if (i < 0 || !isText(bs[i])) return { blocks: bs, pos };
          const m = typingMarks(marksAt(bs[i].runs, pos.off), true), run = normalize([{ ...m, t: OBJ, ...(f.ref ? { ref: { ...f.ref } } : { seq: f.seq }) }]);
          return { blocks: bs.map((x, k) => (k === i ? { ...x, runs: insertRuns(x.runs, pos.off, run) } : x)), pos: { id: pos.id, off: pos.off + 1 } };
        }, "paste", range);
      },
      imageSel: (s) => imageSel(s),
      /** 그 자리 그림을 바꾼다(img 객체) - null 이면 지운다. 바꾼 뒤 그 그림을 다시 고른다 */
      setImage(pos, img) {
        const i = idx(blocks(), pos.id), b = blocks()[i]; if (!isText(b) || !imageAt(b.runs, pos.off)) return;
        opts.set(blocks().map((x, k) => (k === i ? { ...x, runs: setImage(x.runs, pos.off, img) } : x)), "format"); render();
        if (img) select(pos, { id: pos.id, off: pos.off + 1 }); else select(pos);
        notify();
      },
      focus() { host.focus(); },
      /** 밖에서 문서를 바꾼 뒤(실행 취소 · 남의 변경) - 다시 그리고 선택을 되돌린다 */
      refresh(sel) { render(); if (sel) select(sel.a, sel.f); notify(); },
      /** 모델대로 다시 그리기만 - 선택·초점·onSelect 는 건드리지 않는다(밖에서 블록을 넣고 뺀 뒤 - 예: 미주 묶음) */
      redraw() { render(); },
      destroy() {
        host.removeEventListener("beforeinput", onBeforeInput); host.removeEventListener("compositionstart", onCompStart);
        host.removeEventListener("compositionend", onCompEnd); host.removeEventListener("input", onInput);
        host.removeEventListener("keydown", onKeyDown); host.removeEventListener("mousedown", onMouseDown); doc.removeEventListener("selectionchange", onSelChange);
        host.removeEventListener("copy", onCopyEv); host.removeEventListener("cut", onCutEv);
      },
    };
  }

  root.NexaText = { MARKS, ATOMS, NOTE_MARKS, noteRuns, atom, OBJ, marksOf, sameMarks, normalize, length, text, fromPlain, slice, split, join, marksAt, commonMarks,
    insertRuns, insertText, remove, replaceText, setMark, toggleMark, clearMarks, splitBlock, joinBlocks, plainToParagraphs,
    insertImage, imageAt, setImage, insertImageAt, stripObj,
    isText, ordered, deleteRange, insertAt, splitAt, joinBackward, joinForward, spans, markRange, marksInRange, setBlockAttrs, insertParas, sliceBlocks, insertBlocks, paintRun, fillRuns, mount,
    fromPairs, markupRuns, toMarkup, splitLines,
    cmList, cmStr, cmAdd, cmAddRuns, cmRemove, cmStrip, cmIds, cmPaste, cmSpan, cmText, cmMapRuns };
})(typeof window !== "undefined" ? window : globalThis);
