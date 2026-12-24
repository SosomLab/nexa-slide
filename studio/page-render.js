// 페이지 문서(kind = "page") 그리기 - 블록 → DOM. 편집기(page.js)·인쇄 미리 보기(page-print.html)가 같이 쓴다.
//   규칙은 서버 page_doc.py 와 같다(스타일 상속 · 목록 머리 기호 · 쪽 상자) - tests/page_render_check.js 가 같은 사례로 맞춘다.
//   NexaPage.styleOf(doc, name) · markers(blocks) · pageBox(doc) · blockCss(doc, block, ctx) → 인라인 스타일 객체
//          decorate(el, block, doc, ctx, marker) 문단 요소 꾸미기(NexaText.mount 의 decorate 로 쓴다)
//          blockEl(doc, block, ctx) 글이 아닌 블록(표·그림·나누기)의 요소 · renderInto(host, doc, blocks, ctx) 통째로 그리기(편집 없음)
//   ctx: { color(c), font(f) } 토큰 → CSS 값, asset(src) → 그림 주소
(function (root) {
  "use strict";
  const SIZES = { A4: [210, 297], A5: [148, 210], B5: [182, 257], Letter: [215.9, 279.4], Legal: [215.9, 355.6] };  // mm(세로 방향)
  const DEFAULT_MARGIN = { t: 25, r: 20, b: 25, l: 20 };
  const LIST_INDENT = 6;  // mm - 목록 한 단계의 들여쓰기(머리 기호 자리 포함)

  /** 쪽 크기와 본문 영역(mm) - {w, h, t, r, b, l, cw, ch} */
  function pageBox(doc) {
    const page = doc.page || {}, size = page.size || "A4";
    let [w, h] = SIZES[size] || [size.w, size.h];
    if (page.orient === "landscape") [w, h] = [h, w];
    const m = { ...DEFAULT_MARGIN, ...(page.margin || {}) };
    return { w, h, t: m.t, r: m.r, b: m.b, l: m.l, cw: w - m.l - m.r, ch: h - m.t - m.b };
  }
  /** 스타일의 상속(based)을 풀어 한 벌로 - 없는 이름은 body */
  function styleOf(doc, name) {
    const styles = doc.styles || {}, chain = [], seen = new Set();
    let cur = name && styles[name] ? name : "body";
    while (cur && styles[cur] && !seen.has(cur)) { seen.add(cur); chain.push(styles[cur]); cur = styles[cur].based; }
    const out = {};
    for (const st of chain.reverse()) for (const [k, v] of Object.entries(st)) if (k !== "based" && k !== "name") out[k] = v;
    return out;
  }
  function numberLabel(n, level) {
    const kind = level % 3;
    if (kind === 0) return n + ".";
    if (kind === 1) { let s = ""; while (n > 0) { const r = (n - 1) % 26; s = String.fromCharCode(97 + r) + s; n = Math.floor((n - 1) / 26); } return s + "."; }
    let out = "";
    for (const [v, t] of [[1000, "m"], [900, "cm"], [500, "d"], [400, "cd"], [100, "c"], [90, "xc"], [50, "l"], [40, "xl"], [10, "x"], [9, "ix"], [5, "v"], [4, "iv"], [1, "i"]]) while (n >= v) { out += t; n -= v; }
    return out + ".";
  }
  // 목록 번호 꼴(DOCX 충실도 8 - page_doc.py NUM_FMTS · fmt_num · list_pat · list_label 과 같은 규칙). list 의 선택 필드: fmt · pat(%1~%9) · start · multi · cont · bullet
  const NUM_FMTS = ["decimal", "lowerLetter", "upperLetter", "lowerRoman", "upperRoman", "ganada", "chosung", "decimalEnclosedCircle"], LEVEL_FMTS = ["decimal", "lowerLetter", "lowerRoman"];
  const GANADA = "가나다라마바사아자차카타파하", CHOSUNG = "ㄱㄴㄷㄹㅁㅂㅅㅇㅈㅊㅋㅌㅍㅎ";
  function fmtNum(n, fmt) {
    if (fmt === "lowerLetter" || fmt === "upperLetter") { const s = numberLabel(n, 1).slice(0, -1); return fmt === "upperLetter" ? s.toUpperCase() : s; }
    if (fmt === "lowerRoman" || fmt === "upperRoman") { const s = n > 0 ? numberLabel(n, 2).slice(0, -1) : String(n); return fmt === "upperRoman" ? s.toUpperCase() : s; }
    if ((fmt === "ganada" || fmt === "chosung") && n > 0) { const t = fmt === "ganada" ? GANADA : CHOSUNG; return t[(n - 1) % t.length]; }
    if (fmt === "decimalEnclosedCircle" && n >= 1 && n <= 20) return String.fromCharCode(0x2460 + n - 1);
    return String(n);
  }
  /** 쪽 번호 글 - fmt = decimal(없음) · lowerRoman · upperRoman · lowerLetter · upperLetter · dash("- 1 -") - page_doc.page_label 과 같다 */
  const pageLabel = (n, fmt) => (fmt === "dash" ? `- ${n} -` : ["lowerRoman", "upperRoman", "lowerLetter", "upperLetter"].includes(fmt) ? fmtNum(n, fmt) : String(n));
  const listPat = (ls, lv) => (ls.multi ? Array.from({ length: lv + 1 }, (_, k) => "%" + (k + 1)).join(".") + "." : ls.pat || `%${lv + 1}.`);
  const listLabel = (ls, lv, counts, fmts) => listPat(ls, lv).replace(/%([1-9])/g, (m, k) => fmtNum(counts[k - 1] !== undefined ? counts[k - 1] : 1, fmts[k - 1] || LEVEL_FMTS[(k - 1) % 3]));
  /** 목록 문단의 머리 기호 {id: 글} - 번호는 이어진 목록 문단 안에서 단계별로 센다(끊기거나 restart 면 시작 값부터 · cont 면 끊기기 전 번호에 이어) */
  function markers(blocks) {
    const out = {}; let counts = {}, fmts = {}, prev = null, saved = null;
    for (const b of blocks || []) {
      const ls = b && b.type === "p" ? b.list : null;
      if (!ls) { if (prev) saved = [counts, fmts]; counts = {}; fmts = {}; prev = null; continue; }
      const lv = ls.level || 0;
      if (!prev && ls.cont && saved) { counts = { ...saved[0] }; fmts = { ...saved[1] }; }
      else if (!prev || ls.restart) { counts = {}; fmts = {}; }
      for (const k of Object.keys(counts)) if (+k > lv) delete counts[k];
      if (ls.kind === "number") {
        counts[lv] = counts[lv] !== undefined ? counts[lv] + 1 : Number.isInteger(ls.start) ? ls.start : 1;
        fmts[lv] = ls.multi ? "decimal" : ls.fmt || LEVEL_FMTS[lv % 3];
        out[b.id] = listLabel(ls, lv, counts, fmts);
      } else if (ls.kind === "check") out[b.id] = ls.done ? "☑" : "☐";
      else out[b.id] = ls.bullet || "•◦▪"[lv % 3];
      prev = ls;
    }
    return out;
  }

  /** 번호 목록의 셈(markers 와 같은 셈) - 블록 id → { run: 이어진 목록 문단 묶음 번호, lv, n: 셈 값, first: 그 단계를 처음 세나, base: 그 단계를 처음 셀 때의 시작 값 } */
  function listCounts(blocks) {
    const out = {}; let counts = {}, bases = {}, prev = null, saved = null, run = 0;
    for (const b of blocks || []) {
      const ls = b && b.type === "p" ? b.list : null;
      if (!ls) { if (prev) { saved = [counts, bases]; run++; } counts = {}; bases = {}; prev = null; continue; }
      const lv = ls.level || 0;
      if (!prev && ls.cont && saved) { counts = { ...saved[0] }; bases = { ...saved[1] }; } else if (!prev || ls.restart) { counts = {}; bases = {}; }
      for (const k of Object.keys(counts)) if (+k > lv) { delete counts[k]; delete bases[k]; }
      if (ls.kind === "number") {
        const first = counts[lv] === undefined;
        if (first) { counts[lv] = Number.isInteger(ls.start) ? ls.start : 1; bases[lv] = counts[lv]; } else counts[lv]++;
        out[b.id] = { run, lv, n: counts[lv], first, base: bases[lv] };
      } else out[b.id] = { run, lv, n: 0, first: false, base: 0 };
      prev = ls;
    }
    return out;
  }
  /** 목록 시작 값(start) 저장 규칙 - 그 목록 · 그 단계를 **처음 세는 문단에만**(DOCX 가져오기 _strip_starts 와 같다). 고친 뒤(prev → next) 부른다:
   *  ① 처음 세는 문단이 아닌데 start 가 있으면 뺀다(보이는 번호는 그대로 - 셈에 쓰이지 않는다)
   *  ② 시작 값을 가진 첫 문단이 지워지거나 합쳐져 다음 문단이 처음 세게 되면 그 단계의 시작 값을 옮긴다(번호가 그대로 이어지게 - Word 와 같다)
   *  고친 목록 묶음(블록이 바뀌었거나 셈이 달라진 묶음)만 본다 - 손대지 않은 목록의 옛 꼴(모든 문단에 start)은 그대로 읽힌다. 바뀐 블록만 새 객체 */
  function fixStarts(prev, next) {
    const old = listCounts(prev), now = listCounts(next), pb = new Set(prev || []), dirty = new Set();
    for (const b of next || []) { const c = now[b.id]; if (!c) continue; const o = old[b.id]; if (!pb.has(b) || !o || o.n !== c.n || o.first !== c.first) dirty.add(c.run); }
    if (!dirty.size) return next;
    let changed = false;
    const out = (next || []).map((b) => {
      const c = now[b.id]; if (!c || !dirty.has(c.run) || b.list.kind !== "number") return b;
      const has = Number.isInteger(b.list.start), o = old[b.id];
      if (!c.first && b.list.start !== undefined) { const l = { ...b.list }; delete l.start; changed = true; return { ...b, list: l }; }
      if (c.first && !has && o && !o.first && o.base !== 1) { changed = true; return { ...b, list: { ...b.list, start: o.base } }; }
      return b;
    });
    return changed ? out : next;
  }

  /** 쪽 테두리(page.border - Word 충실도 3-3) → 종이 장 안 테두리 상자의 CSS(쪽 상자 기준 절대 자리) · 없으면 null.
   *  자리 = 쪽 가장자리에서 space pt(기본 24) · from "text" 면 본문 가장자리에서 바깥으로 space pt(export_docx _pg_borders 와 같은 뜻) */
  function pageBorderCss(doc) {
    const b = doc && doc.page && doc.page.border; if (!b || !(+b.w > 0) || !/^#[0-9a-f]{6}$/i.test(b.c || "")) return null;
    const box = pageBox(doc), PT = 0.3528, sp = (b.space !== undefined ? +b.space : b.from === "text" ? 4 : 24) * PT, w = Math.max(0.25, Math.min(6, +b.w));
    const ins = b.from === "text" ? { t: box.t - sp, r: box.r - sp, b: box.b - sp, l: box.l - sp } : { t: sp, r: sp, b: sp, l: sp };
    const st = { double: "double", dot: "dotted", dash: "dashed" }[b.dash] || "solid";
    return { position: "absolute", pointerEvents: "none", top: Math.max(0, ins.t) + "mm", right: Math.max(0, ins.r) + "mm", bottom: Math.max(0, ins.b) + "mm", left: Math.max(0, ins.l) + "mm",
      border: `${b.dash === "double" ? Math.max(w, 1.5) : w}pt ${st} ${b.c}`, boxSizing: "border-box" };
  }

  /** 글자 수 세기(Word 충실도 3-7 - Word 의 '단어 개수' 창) - 본문 맨 위 문단 + (opt.cells) 표 칸 문단 + (opt.notes) 각주 · 미주 글 · 글 상자 안 글.
   *  머리말 · 꼬리말 · 목차 · 미주 묶음 블록은 세지 않는다. 그림 · 필드 자리 글자(U+FFFC)는 뺀다. 줄바꿈은 글자로 세지 않는다.
   *  → { chars(공백 포함), noSpace(공백 제외), words(빈칸으로 나눈 낱말 - 한국어는 어절), paras(글이 있는 문단), cells(센 표 칸 수) } */
  function countText(doc, opt = {}) {
    const out = { chars: 0, noSpace: 0, words: 0, paras: 0, cells: 0 };
    const add = (t) => {
      for (const ln of String(t).replace(/\uFFFC/g, "").split("\n")) {
        const cs = Array.from(ln); out.chars += cs.length; out.noSpace += cs.filter((c) => !/\s/.test(c)).length;
        out.words += ln.split(/\s+/).filter(Boolean).length;
      }
      if (/\S/.test(String(t).replace(/\uFFFC/g, ""))) out.paras++;
    };
    const para = (b) => {
      add((b.runs || []).map((r) => r.t || "").join(""));
      if (opt.notes) for (const r of b.runs || []) { if (r && typeof r.fn === "string" && r.fn) add(r.fn); if (r && typeof r.en === "string" && r.en) add(r.en); }
    };
    for (const b of (doc && doc.blocks) || []) {
      if (!b) continue;
      if (Array.isArray(b.runs)) para(b);
      else if (b.type === "table" && opt.cells) for (const row of b.rows || []) for (const c of (row && row.cells) || []) { out.cells++; for (const x of (c && c.blocks) || []) if (x && Array.isArray(x.runs)) para(x); }
    }
    if (opt.notes) for (const o of (doc && doc.objects) || []) for (const x of (o && o.blocks) || []) if (x && Array.isArray(x.runs)) para(x);
    return out;
  }

  // ---------------------------------------------------------------- 미주(PG-105) - 글 조각의 en(미주 글). 번호 = 로마자 소문자(i, ii …) 문서 순서, 글은 본문 끝의 묶음 블록 {type: "endnotes"}
  /** 미주 번호 글(1 → i · 4 → iv) - 목록의 셋째 단계 번호와 같은 꼴에서 점을 뺀다 */
  const roman = (n) => numberLabel(n, 2).slice(0, -1);
  /** 문서의 미주를 문서 순서로 - [{block: 문단 id, text}]. 본문 문단과 표 칸(행·칸 순서)만 센다 - 머리말·꼬리말·글 상자 안의 en 은 미주가 아니다(Word 로는 글로 나간다).
   *  page_doc.py endnotes 와 같은 규칙(tests/page_render_check.js) */
  function endnoteList(doc) {
    const out = [];
    const runsOf = (b) => { for (const r of (b && Array.isArray(b.runs) ? b.runs : [])) if (r && typeof r.en === "string" && r.en) out.push({ block: b.id, text: r.en, ...(Array.isArray(r.enr) ? { runs: r.enr } : {}) }); };
    for (const b of (doc && doc.blocks) || []) {
      if (!b) continue;
      if (b.type === "table") { for (const row of b.rows || []) for (const c of (row && row.cells) || []) for (const x of (c && c.blocks) || []) runsOf(x); }
      else runsOf(b);
    }
    return out;
  }
  /** 미주 묶음 요소의 안을 (다시) 채운다 - 가는 구분선 + 제목 "미주" + 항목마다 "번호. 글"(항목 data-k = 0부터의 순번) */
  function fillEndnotes(el, doc, ctx = {}) {
    const d = ctx.document || el.ownerDocument || document, list = endnoteList(doc);
    // 표로 그린다(행 = 미주 하나) - 쪽 나눔(page-flow)이 표를 행 단위로 나누므로 미주가 길어도 쪽을 넘어 이어진다. 첫 행(구분선 + 제목)은 머리글 행(.head)이라 넘어간 쪽에도 되풀이된다
    const body = d.createElement("tbody");
    const head = d.createElement("tr"); head.className = "head pg-en-head";
    const hc = d.createElement("td"); hc.colSpan = 2;
    const rule = d.createElement("div"); rule.className = "pg-en-rule";
    const title = d.createElement("div"); title.className = "pg-en-title"; title.textContent = "미주";
    hc.append(rule, title); head.appendChild(hc);
    const items = list.map((x, k) => {
      const it = d.createElement("tr"); it.className = "pg-en-item"; it.dataset.k = String(k);
      const no = d.createElement("td"); no.className = "pg-en-no"; no.textContent = roman(k + 1) + ".";
      const tx = d.createElement("td"); tx.className = "pg-en-text";
      if (x.runs && root.NexaText) root.NexaText.fillRuns(tx, root.NexaText.noteRuns(x.runs), ctx); else tx.textContent = x.text;  // 서식 있는 미주 글(enr)
      it.append(no, tx); return it;
    });
    body.append(head, ...items);
    el.replaceChildren(body);
    el.dataset.count = String(list.length);
    return el;
  }

  // ---------------------------------------------------------------- 자동 목차(DOCX 충실도 12) - 블록 {type: "toc", levels?: 1~6(기본 3), title?(없으면 "목차" · "" = 제목 없음)}
  //   항목은 저장하지 않고 그릴 때 본문 맨 위 단계의 제목 문단(h1~h{levels})에서 만든다(page_doc.toc_entries 와 같다). 표로 그린다(행 = 항목) - 쪽 나눔(page-flow)이 행 단위로 나눈다.
  //   쪽 번호 칸은 폭이 고정이라 번호가 바뀌어도 목차 높이가 그대로다 - 쪽 나눔이 끝난 뒤 setTocPages 로 채운다(번호 때문에 흐름을 다시 돌지 않는다)
  const TOC_LEVELS = 3, TOC_TITLE = "목차";
  function tocEntries(doc, levels) {
    const out = [], lv = levels >= 1 && levels <= 6 ? levels : TOC_LEVELS;
    for (const b of (doc && doc.blocks) || []) {
      if (!b || b.type !== "p") continue;
      const m = /^h([1-6])$/.exec(String(b.style || "")), t = String((b.runs || []).map((r) => r.t || "").join("")).replace(/\uFFFC/g, "").split(/\s+/).filter(Boolean).join(" ");
      if (m && +m[1] <= lv && t) out.push([b.id, +m[1], t]);
    }
    return out;
  }
  // ---------------------------------------------------------------- 책갈피 · 문서 안 링크 · 상호 참조 · 캡션 번호(page_doc.py 의 같은 이름 함수와 같다)
  //   책갈피 = 문단 bm(이름) · 문서 안 링크 = 글 조각 link "#대상" · 상호 참조 = 필드 조각 {t: OBJ, ref: {to, show?: text | page}} · 캡션 번호 = {t: OBJ, seq: "그림"}
  //   대상(to) = 책갈피 이름이 먼저, 없으면 블록 id(제목으로 가기). 본문(맨 위 문단 · 표 칸 안 문단)만 센다 - 머리말 · 개체 안은 뺀다
  const BM_RE = /^[\p{L}_][\p{L}\p{N}_]{0,39}$/u;
  function* bodyBlocks(doc) {
    for (const b of (doc && doc.blocks) || []) {
      if (!b) continue;
      if (Array.isArray(b.runs)) yield b;
      if (b.type === "table") for (const row of b.rows || []) for (const c of (row && row.cells) || []) for (const x of (c && c.blocks) || []) if (x && Array.isArray(x.runs)) yield x;
    }
  }
  /** 책갈피 이름 → 블록 id(같은 이름이 둘이면 앞의 것) */
  function bookmarks(doc) { const out = {}; for (const b of bodyBlocks(doc)) if (typeof b.bm === "string" && !(b.bm in out)) out[b.bm] = b.id; return out; }
  /** 상호 참조 · 문서 안 링크의 대상 블록 - 없으면 null */
  function refTarget(doc, to) {
    let byId = null;
    for (const b of bodyBlocks(doc)) { if (b.bm === to) return b; if (!byId && b.id === to) byId = b; }
    return byId;
  }
  /** 캡션 번호 - "블록 id|조각 위치" → 번호(이름마다 문서 순서로 1 부터) */
  function seqNumbers(doc) {
    const count = {}, out = {};
    for (const b of bodyBlocks(doc)) { let pos = 0; for (const r of b.runs) { if (r && typeof r.seq === "string") { count[r.seq] = (count[r.seq] || 0) + 1; out[b.id + "|" + pos] = count[r.seq]; } pos += ((r && r.t) || "").length; } }
    return out;
  }
  /** 블록의 보이는 글(상호 참조의 '글' 값) - 캡션 번호는 번호로 · 그림 · 상호 참조 자리는 뺀다 · 빈칸은 하나로 */
  function blockText(doc, b, seqs, label) {  // label = 첫 캡션 번호까지만(레이블 + 번호 - show label)
    seqs = seqs || seqNumbers(doc); const out = []; let pos = 0;
    for (const r of (b && b.runs) || []) { if (typeof r.seq === "string") { out.push(String(seqs[b.id + "|" + pos] || "")); if (label) break; } else if (!r.img && !r.ref) out.push(r.t || ""); pos += (r.t || "").length; }
    return out.join("").replace(/￼/g, "").split(/\s+/).filter(Boolean).join(" ");
  }
  /** 본문의 필드 요소(.nt-fld)를 다시 채운다 - 캡션 번호(DOM 순서 = 문서 순서) · 상호 참조 글. 쪽 번호 참조는 pages(대상 블록 id → 쪽 글)가 있을 때만 · 없으면 그대로.
   *  바뀐 수를 돌려준다. host = 편집기 본문(#ed) 또는 인쇄 본문 */
  function fillFields(host, doc, pages) {
    let n = 0; const count = {}, seqs = seqNumbers(doc), set = (el, v) => { v = v === null || v === undefined || v === "" ? "?" : String(v); if (el.dataset.v !== v) { el.dataset.v = v; n++; } };
    for (const el of host.querySelectorAll(".nt-fld")) {
      if (el.closest(".pg-headrep")) continue;
      if (el.dataset.seq) { count[el.dataset.seq] = (count[el.dataset.seq] || 0) + 1; set(el, count[el.dataset.seq]); continue; }
      const t = refTarget(doc, el.dataset.ref || "");
      if (!t) set(el, "참조 없음");
      else if (el.dataset.show === "page") { if (pages && pages[t.id] !== undefined) set(el, pages[t.id]); }
      else set(el, blockText(doc, t, seqs, el.dataset.show === "label"));
    }
    return n;
  }
  /** 필드 조각 하나의 값 - 그릴 때(fillRuns opts.field) 첫 값. 쪽 번호는 모른다(null - 쪽 나눔 뒤 fillFields) · 캡션 번호도 문서 순서를 보고 다시 채운다 */
  function fieldValue(doc, r) {
    if (r.seq) return null;
    const t = refTarget(doc, r.ref && r.ref.to); if (!t) return "참조 없음";
    return r.ref.show === "page" ? null : blockText(doc, t, null, r.ref.show === "label");
  }
  /** 쪽 번호 상호 참조가 가리키는 블록 id 들(문서 순서 · 겹침 없음) */
  function pageRefTargets(doc) {
    const out = [];
    for (const b of bodyBlocks(doc)) for (const r of b.runs) if (r && r.ref && r.ref.show === "page") { const t = refTarget(doc, r.ref.to); if (t && !out.includes(t.id)) out.push(t.id); }
    return out;
  }
  /** 목차 요소의 안을 (다시) 채운다 - 제목 행(.pg-toc-head) + 항목 행(.pg-toc-item data-bid · data-lv). 바뀌지 않았으면 그대로(false) */
  function fillToc(el, doc, b, ctx = {}) {
    const d = ctx.document || el.ownerDocument || document, list = tocEntries(doc, b.levels), title = b.title === undefined ? TOC_TITLE : String(b.title || "");
    const key = JSON.stringify([title, list]); if (el.dataset.key === key) return false;
    const body = d.createElement("tbody"), rows = [];
    if (title) { const tr = d.createElement("tr"); tr.className = "pg-toc-head"; const td = d.createElement("td"); td.colSpan = 2; td.textContent = title; tr.appendChild(td); rows.push(tr); }
    for (const [id, lv, t] of list) {
      const tr = d.createElement("tr"); tr.className = "pg-toc-item"; tr.dataset.bid = id; tr.dataset.lv = String(lv);
      const a = d.createElement("td"); a.className = "pg-toc-t"; a.style.paddingLeft = ((lv - 1) * 5) + "mm";
      const w = d.createElement("div"), tx = d.createElement("span"), ld = d.createElement("span"); tx.className = "pg-toc-txt"; tx.textContent = t; ld.className = "pg-toc-lead"; w.append(tx, ld); a.appendChild(w);
      const no = d.createElement("td"); no.className = "pg-toc-no"; no.textContent = "";
      tr.append(a, no); rows.push(tr);
    }
    if (!list.length) { const tr = d.createElement("tr"); tr.className = "pg-toc-empty"; const td = d.createElement("td"); td.colSpan = 2; td.textContent = `제목 문단(제목 1~${b.levels || TOC_LEVELS})이 없습니다`; tr.appendChild(td); rows.push(tr); }
    body.append(...rows); el.replaceChildren(body); el.dataset.key = key; el.dataset.levels = String(b.levels || TOC_LEVELS);
    return true;
  }
  /** DOCX 내보내기 요청 본문 - 목차가 있는 문서만 {tocPages: {제목 블록 id: 쪽 번호 글}}(가장 깊은 목차 수준까지의 항목 중 pages 에 있는 것), 목차가 없으면 null(본문 없는 요청 그대로).
   *  pages = 편집기가 쪽 나눔 뒤 매긴 값(page.js tocPages - 시작 번호 · 꼴 적용). 서버는 항목이 다 있으면 PAGEREF 결과로 채우고 updateFields 를 넣지 않는다(export_docx.build toc_pages) */
  function tocExportBody(doc, pages) {
    const tocs = ((doc && doc.blocks) || []).filter((b) => b && b.type === "toc"), refs = pageRefTargets(doc); if (!tocs.length && !refs.length) return null;
    const lv = tocs.length ? Math.max(...tocs.map((b) => (b.levels >= 1 && b.levels <= 6 ? b.levels : TOC_LEVELS))) : 0, out = {};
    for (const id of [...(lv ? tocEntries(doc, lv).map((e) => e[0]) : []), ...refs]) if (pages && typeof pages[id] === "string" && pages[id]) out[id] = pages[id];
    return { tocPages: out };  // 쪽 번호 상호 참조(PAGEREF)의 대상도 같은 표로(서버 export_docx 가 toc_pages 하나로 받는다)
  }
  /** 쪽 번호를 채운다 - pages = {제목 블록 id: 번호 글}. 바뀐 칸만 고친다 → 고친 칸 수 */
  function setTocPages(el, pages) {
    let n = 0;
    for (const tr of el.querySelectorAll ? el.querySelectorAll("tr.pg-toc-item") : []) { const td = tr.lastChild, v = (pages && pages[tr.dataset.bid]) || ""; if (td && td.textContent !== v) { td.textContent = v; n++; } }
    return n;
  }
  /** 문단의 CSS(스타일 + 문단 속성) - 길이 mm · 글자 pt 그대로(인쇄 치수) */
  function blockCss(doc, block, ctx = {}) {
    const st = styleOf(doc, block.style), css = {};
    if (st.font) css.fontFamily = ctx.font ? ctx.font(st.font) : st.font;
    if (st.size) css.fontSize = st.size + "pt";
    if (st.bold) css.fontWeight = "700";
    if (st.italic) css.fontStyle = "italic";
    if (st.color) css.color = ctx.color ? ctx.color(st.color) : st.color;
    const line = block.line !== undefined ? block.line : st.line;  // 문단이 직접 정한 줄 간격이 스타일보다 먼저
    const num = (k) => typeof block[k] === "number" && isFinite(block[k]);  // 문단이 직접 정한 서식(있을 때만 - page_doc.PARA_NUM)
    if (num("lineExact") && block.lineExact > 0) css.lineHeight = block.lineExact + "pt";  // 줄 간격 고정(pt) > 최소(pt) > 배수
    else if (num("lineMin") && block.lineMin > 0) css.lineHeight = `max(${line || 1.2}em, ${block.lineMin}pt)`;
    else if (line) css.lineHeight = String(line);
    css.marginTop = (num("before") ? block.before : st.before || 0) + "pt"; css.marginBottom = (num("after") ? block.after : st.after || 0) + "pt";
    const align = block.align || st.align;
    if (align === "distribute") { css.textAlign = "justify"; css.textAlignLast = "justify"; }  // 배분 정렬 - 마지막 줄까지 양쪽
    else if (align) css.textAlign = align;
    const lv = block.list ? (block.list.level || 0) + 1 : 0;
    const indent = (block.indent !== undefined ? block.indent : st.indent || 0) + lv * LIST_INDENT;
    if (indent) css.paddingLeft = indent + "mm";
    const right = num("right") ? block.right : 0;  // 오른쪽 들여쓰기(mm)
    if (right) css.paddingRight = right + "mm";
    const fill = block.fill !== undefined ? block.fill : st.fill;  // 문단 음영 - 배경색(상자처럼 보이게 안쪽 여백을 조금 둔다)
    if (fill) { css.backgroundColor = ctx.color ? ctx.color(fill) : fill; css.paddingRight = (right + 2) + "mm"; css.paddingLeft = (indent + 2) + "mm"; css.paddingTop = "1mm"; css.paddingBottom = "1mm"; }
    if (num("firstCh") && block.firstCh) css.textIndent = block.firstCh + "em";  // 첫 줄 들여쓰기 · 내어쓰기(글자) - mm 보다 먼저
    else if (block.first !== undefined || st.first) css.textIndent = (block.first !== undefined ? block.first : st.first) + "mm";
    return css;
  }
  /** 문단 요소 꾸미기 - 스타일·정렬·들여쓰기와 목록 머리 기호(::before 가 data-marker 를 그린다) */
  /** 그림 배치 '위아래'(wrap topbottom · 문단 기준) - 그 문단 위에 그림이 차지할 높이(mm). 문단 위쪽에 그만큼 빈 자리를 두고 그림을 거기에 놓는다(글은 그림 위·아래로만 흐른다).
   *  빈 자리는 문단의 투명한 위 테두리라 쪽 나눔이 문단 높이로 같이 센다(편집 화면 · 인쇄 · 미리 보기 같은 기준) */
  const WRAP_GAP = 1.5;
  /** 돌린 개체의 외접 상자(PG-129) - 개체는 가운데 기준으로 돈다(objectEl 의 transform-origin 50% 50%).
   *  돌린 뒤 보이는 상자 = 가로 |w·cos| + |h·sin| · 세로 |w·sin| + |h·cos| 이고 가운데는 돌리기 전과 같다.
   *  dx · dy = 돌리기 전 상자에서 한쪽으로 넓어진(음수면 좁아진) 길이(mm · 0.01 단위 반올림 - 0° · 180° 에서 정확히 0 이 되어 돌리지 않은 개체는 전과 같은 값). rot 는 objectEl 과 같은 규칙(숫자 · 360 의 배수가 아닐 때) */
  function rotBox(w, h, rot) {
    const r = (typeof rot === "number" && rot % 360 ? rot : 0) * Math.PI / 180, c = Math.abs(Math.cos(r)), s = Math.abs(Math.sin(r));
    const W = w * c + h * s, H = w * s + h * c, half = (v) => Math.round(v * 50) / 100 + 0;
    return { w: W, h: H, dx: half(W - w), dy: half(H - h) };
  }
  /** 돌린 그림의 둘러싸기 상자 - Word 와 같은 규칙(Word 16.0 대조). Word 는 45° ≤ r < 135° · 225° ≤ r < 315° 에서 레이아웃 상자를 가로세로 바꿔(h×w) 잡고 그 밖은 w×h,
   *  글은 레이아웃 상자 + effectExtent(외접 상자가 넘친 몫 - 좁아지는 쪽은 0) 를 비켜 간다 → 둘러싸기 상자 = 가로 max(레이아웃 가로, 외접 가로) · 세로도 같게. 가운데는 돌리기 전과 같다.
   *  dx · dy = 돌리기 전 w×h 상자에서 한쪽으로 넓어진(음수면 좁아진) 길이(0.01 반올림) · w · h = w + 2dx · h + 2dy. 0° · 180° 는 dx = dy = 0(전과 같은 값).
   *  export_docx.rot_effect_extent 가 같은 상자를 effectExtent 로 낸다. 자리(x · y)는 Word 도 돌리기 전 상자 기준이라 그대로 · 옆으로 흐름(단 끝 맞춤)만 이 상자를 단 끝에 붙인다 */
  function wrapBox(w, h, rot) {
    const b = rotBox(w, h, rot), a = typeof rot === "number" && rot % 360 ? ((rot % 360) + 360) % 360 : 0, sw = (a >= 45 && a < 135) || (a >= 225 && a < 315);
    const half = (v) => Math.round(v * 50) / 100 + 0, dx = half(Math.max(sw ? h : w, b.w) - w), dy = half(Math.max(sw ? w : h, b.h) - h);
    return { w: w + 2 * dx, h: h + 2 * dy, dx, dy };
  }
  /** 돌린 '옆으로 흐름' · '위아래' 그림을 화면에서 아래로 내리는 길이(mm · PG-196) - 둘러싸기 상자(wrapBox) 위 끝이 매인 문단 꼭대기보다 올라가지 않게.
   *  올라간 몫은 앞 문단(또는 쪽 위 여백) 자리라 편집기가 비울 수 없어 그림이 앞 문단 글과 겹쳤다(rotwrap2 g1 100×10 45° = 5줄).
   *  Word 는 쪽 첫 문단이면 그림을 위 여백 아래로 내리고(실측 270° · 60° 7.5mm) · 쪽 가운데면 앞 문단 줄이 둘러싸기 상자를 비켜 간다(흐름 엔진 몫 - 편집기는 그림을 내려 겹치지 않게만).
   *  저장 값(y)은 그대로 · 화면 자리만(floatX 와 같은 방식). 돌리지 않은 그림 · 0° · 180° 는 dy = 0 이라 0(전과 같은 자리) */
  const floatY = (o) => {
    if (!o || !o.rot || o.type !== "image" || o.rel !== "para" || (o.wrap !== "square" && o.wrap !== "topbottom")) return 0;
    const v = wrapBox(+o.w || 0, +o.h || 0, o.rot).dy - Math.max(0, +o.y || 0);
    return v > 0 ? Math.round(v * 100) / 100 : 0;
  };
  function reserveOf(doc, id) {
    let mm = 0;
    // 돌린 그림은 둘러싸기 상자(wrapBox - Word 와 같은 상자)의 아래 끝까지(그림은 돌리기 전 상자 자리 y 에 그려지고 가운데 기준으로 돈다 - 위로 넘칠 몫은 floatY 만큼 내려 문단 안에 둔다)
    for (const o of (doc && doc.objects) || []) if (o && o.type === "image" && o.wrap === "topbottom" && o.rel === "para" && o.anchor === id) mm = Math.max(mm, Math.max(0, +o.y || 0) + floatY(o) + (+o.h || 0) + wrapBox(+o.w || 0, +o.h || 0, o.rot).dy + WRAP_GAP);
    return mm > 0 ? Math.round(mm * 10) / 10 : 0;
  }
  /** 바뀌었을 때만 고친다(같은 값을 다시 적어 쪽 나눔을 헛돌리지 않게) → 바뀌었나 */
  function applyReserve(el, mm) {
    const want = mm > 0 ? mm + "mm" : "", now = el.style.getPropertyValue("--pg-res");
    if (want === now) return false;
    if (want) { el.dataset.res = "1"; el.style.setProperty("--pg-res", want); } else { delete el.dataset.res; el.style.removeProperty("--pg-res"); }
    return true;
  }
  /** 그림 배치 '옆으로 흐름'(wrap square · 문단 기준) - 그 문단의 왼쪽/오른쪽에 그림만 한 자리를 띄워(문단의 ::before 를 float 으로) 글이 그 옆으로 흐르게 한다.
   *  글이 그림보다 짧으면 다음 문단들도 그 옆으로 이어 흐르고, 그림 아래에서 다시 온 너비가 된다(Word 의 정사각형 둘러싸기와 같은 모양). 목록 문단은 ::before 가 글머리라 쓰지 않는다 */
  /*  돌린 그림(PG-129 · Word 규칙): Word 는 맞춤(단 왼쪽/오른쪽)을 둘러싸기 상자(wrapBox = 레이아웃 상자 + effectExtent)로 해 그 상자가 단 끝에 붙는다.
   *  그래서 편집기도 그림(돌리기 전 상자)을 단 끝에서 dx 만큼 안쪽(좁아지면 바깥쪽)에 그리고(page.js drawObjects - floatX) 띄우는 자리 = 둘러싸기 상자 너비 + 간격.
   *  위 = 둘러싸기 상자 위 끝(문단 위로는 못 올라감 - 0) · 아래 = 둘러싸기 상자 아래 끝 + 간격. 0° · 180° 에서는 dx = dy = 0 이라 전과 같은 값 */
  function floatOf(doc, id) {
    for (const o of (doc && doc.objects) || []) if (o && o.type === "image" && o.wrap === "square" && o.rel === "para" && o.anchor === id) {
      const w = +o.w || 0, h = +o.h || 0, b = wrapBox(w, h, o.rot), y0 = Math.max(0, +o.y || 0) + floatY(o), top = Math.max(0, y0 - b.dy);  // y0 = 화면에 그리는 자리(floatY 로 내린 뒤)
      return { side: o.side === "right" ? "right" : "left", w: b.w + WRAP_GAP * 2, h: h + WRAP_GAP + (y0 - top) + b.dy, y: top };
    }
    return null;
  }
  /** 옆으로 흐름 그림을 그릴 가로 자리 - 단 끝(왼쪽이면 왼쪽 끝 · 오른쪽이면 오른쪽 끝)에서 돌리기 전 상자의 가까운 변까지 안쪽으로 들어간 길이(mm · 음수면 바깥으로).
   *  둘러싸기 상자(wrapBox)가 단 끝에 붙게 = dx. 돌리지 않은 그림은 0(전과 같은 자리) */
  const floatX = (o) => (o && o.rot ? wrapBox(+o.w || 0, +o.h || 0, o.rot).dx : 0);
  /** 옆으로 흐름 그림 자리가 앞 문단의 그림 자리와 겹칠 때(PG-196) - 줄마다 들여쓰기 = 그 줄을 덮는 같은 쪽 그림 자리 가운데 **가장 넓은 것**(Word 와 같다 · 쌓지 않는다).
   *  CSS float 는 앞 float 가 아직 내려와 있으면 그 오른쪽(오른쪽 그림이면 왼쪽)에 쌓여 두 너비의 합만큼 비키고 빈 띠가 생겼다(rotwrap ③ - 80.78 + 23).
   *  items = 문서 차례의 그림 자리 [{ side, top(문단 내용 위 끝) · L · R(문단 내용 왼쪽 · 오른쪽 끝) · w(자리 너비 · 글머리 몫 포함) · h · y(floatOf) }] - 모두 같은 기준의 mm(배치 뒤 잰 값).
   *  앞 그림 자리 가운데 이 문단 위 끝보다 아래까지 내려온 같은 쪽 것(cand)의 바깥 끝까지 A · 가장 아래 끝 e(문단 기준):
   *   A 없음 → 그대로 / w > A → 쌓이는 자리에 너비 w − A(바깥 끝 = 이 문단의 w - 겹친 구간 max = w · 아래도 w) /
   *   w ≤ A → 겹친 구간은 앞 자리(A ≥ w)로 충분 - 이 자리는 clear 로 앞 자리 아래(e)부터 원래 아래 끝까지만(다 덮이면 0).
   *  → [{ w, h, y, clear, box: { t0, t1, x } }] (box = 그 자리가 실제로 차지하는 세로 구간과 바깥 끝 - 시험 · 다음 문단 셈용). 겹침이 없으면 floatOf 값 그대로(전과 같은 배치) */
  function floatStack(items) {
    const done = [], out = [], r2 = (v) => Math.round(v * 100) / 100 + 0;
    for (const it of items) {
      const left = it.side !== "right", reach = (x) => (left ? x - it.L : it.R - x), bot = it.top + it.y + it.h, edge = left ? it.L + it.w : it.R - it.w;
      const cand = done.filter((d) => d.left === left && d.t1 > it.top + 0.01);
      const A = cand.reduce((m, d) => Math.max(m, reach(d.x)), 0), e = cand.reduce((m, d) => Math.max(m, d.t1), it.top) - it.top;
      let o;
      if (A <= 0.01) o = { w: it.w, h: it.h, y: it.y, clear: "", box: { t0: it.top, t1: bot, x: edge } };
      else if (it.w > A) o = { w: r2(it.w - A), h: it.h, y: it.y, clear: "", box: { t0: it.top, t1: bot, x: edge } };
      else if (e >= it.y + it.h) o = { w: 0, h: 0, y: 0, clear: "", box: null };
      else o = { w: it.w, h: r2(it.y + it.h - Math.max(it.y, e)), y: r2(Math.max(0, it.y - e)), clear: left ? "left" : "right", box: { t0: it.top + e, t1: bot, x: edge } };
      if (o.box) done.push({ left, ...o.box });
      out.push(o);
    }
    return out;
  }
  function applyFloat(el, f, isList) {
    // 목록 문단의 글머리 자리(--pg-lx · --pg-ly) = 문단 안쪽 여백의 끝에서 글머리 폭만큼 왼쪽 · 그림이 왼쪽이면 그림 너비만큼 더 오른쪽(글머리가 글과 함께 그림 옆으로 간다 - Word 와 같다)
    const pl = el.style.paddingLeft || "0mm", pt = el.style.paddingTop || "0mm", li = !!isList;
    const sig = f ? `${f.side}:${f.w}:${f.h}:${f.y}:${pl}:${pt}:${li}` : "", now = el.dataset.flSig || "";
    if (sig === now) return false;
    if (f) {
      // 목록 문단 + 왼쪽 그림: 그림 자리를 글머리 폭(LIST_INDENT)만큼 넓혀 글이 그만큼 더 오른쪽에서 시작하고, 글머리는 그림 여백이 끝나는 자리에 놓는다(그림에 가리지 않게 - 전에는 글머리 상자가 그림 위에 겹쳤다)
      const lead = li && f.side === "left";
      el.dataset.fl = f.side; el.dataset.flSig = sig; el.style.setProperty("--pg-fw", (f.w + (lead ? LIST_INDENT : 0)) + "mm"); el.style.setProperty("--pg-fh", f.h + "mm"); el.style.setProperty("--pg-fy", f.y + "mm");
      el.style.setProperty("--pg-lx", lead ? `calc(${pl} + ${f.w}mm)` : `calc(${pl} - ${LIST_INDENT}mm)`); el.style.setProperty("--pg-ly", pt);
    } else { delete el.dataset.fl; delete el.dataset.flSig; for (const k of ["--pg-fw", "--pg-fh", "--pg-fy", "--pg-fc", "--pg-lx", "--pg-ly"]) el.style.removeProperty(k); }
    return true;
  }
  function decorate(el, block, doc, ctx, marker) {
    Object.assign(el.style, blockCss(doc, block, ctx));
    applyReserve(el, reserveOf(doc, block.id));
    applyFloat(el, floatOf(doc, block.id), !!block.list);
    el.classList.add("pg-p"); if (block.style) el.dataset.style = block.style;
    for (const k of ["keepNext", "keepLines"]) { if (block[k] === true) el.dataset[k] = "1"; else delete el.dataset[k]; }  // 쪽 나눔(page-flow)이 읽는다 - 다음 문단과 함께 · 줄 나눔 금지
    if (typeof block.bm === "string" && block.bm) { el.dataset.bm = block.bm; el.title = "책갈피: " + block.bm; } else if (el.dataset.bm) { delete el.dataset.bm; el.removeAttribute("title"); }  // 책갈피(문서 안 링크 · 상호 참조의 대상)
    if (block.list) { el.classList.add("pg-li"); el.dataset.marker = marker || ""; el.dataset.list = block.list.kind; if (block.list.done) el.classList.add("done"); }
  }

  /** 표 테두리 종류의 클래스 - border: none(배치용, 테두리 없음) · inner-v(칸 사이 세로선만) */
  const tableClass = (b) => (b.border === "none" ? " pg-noborder" : b.border === "inner-v" ? " pg-noborder pg-innerv" : "");
  /** 표·행·칸의 모양 - 편집 화면(page.js tableEl)과 인쇄·미리 보기가 같은 함수를 쓴다(한 기준).
   *  표: width(본문 너비의 % · 없으면 100) · align(left 기본 | center | right - 너비가 100 보다 작을 때) / 행: h(mm · 최소 높이 - 글이 많으면 늘어난다) / 칸: fill · valign(top 기본 | middle | bottom) */
  function tableLook(t, b) {
    // 선 굵기·색 · 칸 여백 · 머리글 바탕 - CSS 변수로(아래 CSS 가 기본값과 함께 쓴다). 줄무늬는 행에(rowLook)
    const ln = b.line || {};
    if (+ln.w > 0) t.style.setProperty("--tb-w", +ln.w + "pt");
    if (/^#[0-9a-f]{6}$/i.test(ln.c || "")) t.style.setProperty("--tb-c", ln.c);
    if (typeof b.pad === "number" && b.pad >= 0) t.style.setProperty("--tb-pad", b.pad + "mm");
    if (/^#[0-9a-f]{6}$/i.test(b.headFill || "")) t.style.setProperty("--tb-head", b.headFill);
    const w = +b.width, ind = +b.indent > 0 && b.align !== "center" && b.align !== "right" ? +b.indent : 0;  // 들여쓰기(mm) - 왼쪽 정렬 표만
    if (ind) t.style.marginLeft = ind + "mm";
    if (t.dataset) { if (ind) t.dataset.ind = String(ind); else delete t.dataset.ind; }  // data-ind = 다단 흐름(page-flow)이 단 너비에서 뺄 값(mm)
    if (!(w >= 10 && w < 100)) { if (ind) t.style.width = `calc(100% - ${ind}mm)`; return; }  // 본문 너비 표는 들여쓴 만큼 좁아진다(오른쪽 끝은 본문에 맞춤)
    t.style.width = ind ? `min(${w}%, calc(100% - ${ind}mm))` : w + "%";  // 너비 % + 들여쓰기가 본문을 넘으면 본문 오른쪽 끝까지만
    if (b.align === "center") { t.style.marginLeft = "auto"; t.style.marginRight = "auto"; } else if (b.align === "right") t.style.marginLeft = "auto";
  }
  function rowLook(tr, row, band) { if (+row.h > 0) tr.style.height = +row.h + "mm"; if (band) tr.classList.add("pg-bandrow"); }
  /** 줄무늬(band)에서 이 행에 바탕을 까는가 - 머리글 행을 뺀 행들의 짝수 번째(둘째·넷째 …) */
  const bandOf = (b, row) => b.band === true && !row.head && (b.rows || []).filter((r) => !r.head).indexOf(row) % 2 === 1;
  function cellLook(td, c, ctx) {
    if (c.fill) td.style.backgroundColor = ctx && ctx.color ? ctx.color(c.fill) : c.fill;
    if (c.valign === "middle" || c.valign === "bottom") td.style.verticalAlign = c.valign;
    if (c.pads && typeof c.pads === "object") td.style.padding = ["t", "r", "b", "l"].map((k) => (+c.pads[k] >= 0 ? +c.pads[k] : 0) + "mm").join(" ");  // 네 변이 다른 칸 여백(pad 보다 먼저)
    else if (typeof c.pad === "number" && c.pad >= 0) td.style.padding = c.pad + "mm";  // 그 칸만의 여백(표의 칸 여백을 덮어쓴다)
    if (c.dir === "vert") td.style.writingMode = "vertical-rl";  // 칸 글 방향 - 세로(Word tbRl)
    // 칸별 테두리 - 변마다 none(선 없음) | thick(굵게). 적지 않은 변은 표의 테두리 그대로. 이웃 칸과 맞닿은 선은 none 이 이기고(hidden) 그다음 굵은 쪽이 이긴다(표의 선 겹침 규칙)
    const bd = c.border;
    if (bd) for (const s of ["top", "right", "bottom", "left"]) {
      const S = s[0].toUpperCase() + s.slice(1);
      if (bd[s] === "none") td.style["border" + S + "Style"] = "hidden";
      else if (bd[s] === "thick") { td.style["border" + S + "Style"] = "solid"; td.style["border" + S + "Width"] = "1.5pt"; td.style["border" + S + "Color"] = "#333"; }
      else if (bd[s] && typeof bd[s] === "object") {  // 굵기·색·종류를 적은 변
        const v = bd[s];
        td.style["border" + S + "Style"] = { dash: "dashed", dot: "dotted", double: "double" }[v.dash] || "solid";
        td.style["border" + S + "Width"] = (+v.w > 0 ? +v.w : v.dash === "double" ? 2.25 : 0.5) + "pt";
        td.style["border" + S + "Color"] = /^#[0-9a-f]{6}$/i.test(v.c || "") ? v.c : "#333";
      }
    }
  }
  function tableEl(doc, b, ctx) {
    const d = (ctx && ctx.document) || document, t = d.createElement("table"); t.className = "pg-table" + tableClass(b); tableLook(t, b);
    const total = b.cols.reduce((a, c) => a + c, 0) || 1, cg = d.createElement("colgroup");
    for (const c of b.cols) { const col = d.createElement("col"); col.style.width = (c / total * 100).toFixed(3) + "%"; cg.appendChild(col); }
    t.appendChild(cg);
    const body = d.createElement("tbody");
    for (const row of b.rows) {
      const tr = d.createElement("tr"); tr.dataset.id = row.id; if (row.head) tr.className = "head"; rowLook(tr, row, bandOf(b, row));
      for (const c of row.cells) {
        const td = d.createElement(row.head ? "th" : "td"); td.dataset.id = c.id;
        if (c.colspan > 1) td.colSpan = c.colspan; if (c.rowspan > 1) td.rowSpan = c.rowspan;
        cellLook(td, c, ctx);
        renderInto(td, doc, c.blocks && c.blocks.length ? c.blocks : [{ id: c.id + "-p", type: "p", runs: [] }], ctx);
        tr.appendChild(td);
      }
      body.appendChild(tr);
    }
    t.appendChild(body);
    return t;
  }
  /** 표의 칸이 놓인 격자 열 번호 - 행마다 [{c: 칸, col: 시작 열}]. 위에서 내려온 세로 병합(rowspan)이 차지한 열은 건너뛴다(export_docx.py 의 표 배치와 같은 규칙) */
  function tableGrid(t) {
    const busy = {}, out = [];  // busy[열] = 그 열이 위의 칸에 잡혀 있는 남은 행 수
    for (const row of t.rows || []) {
      const line = []; let col = 0;
      for (const c of row.cells || []) {
        while (busy[col] > 0) col++;
        line.push({ c, col });
        const span = c.colspan > 1 ? c.colspan : 1;
        if (c.rowspan > 1) for (let k = 0; k < span; k++) busy[col + k] = c.rowspan;  // 이 행 것까지 센다(아래에서 1 뺀다)
        col += span;
      }
      for (const k of Object.keys(busy)) if (busy[k] > 0) busy[k]--;
      out.push(line);
    }
    return out;
  }
  /** 글이 아닌 블록의 요소 - 표 · 그림 · 나누기 */
  /** 단 너비 비율(columns.widths - PG-101) - 단이 여럿이고 count 만큼의 양수이며 모두 같지는 않을 때만 그 목록, 아니면 null(같은 너비). page_doc.col_ratio 와 같은 규칙 */
  function colRatio(c) {
    const n = c && c.count > 1 ? c.count : 1, w = c && c.widths;
    if (n < 2 || !Array.isArray(w) || w.length !== n || !w.every((v) => typeof v === "number" && v > 0) || w.every((v) => v === w[0])) return null;
    return w.slice();
  }
  function blockEl(doc, b, ctx = {}) {
    const d = ctx.document || document; let el;
    if (b.type === "table") el = tableEl(doc, b, ctx);
    else if (b.type === "image") {
      el = d.createElement("div"); el.className = "pg-image"; el.style.textAlign = b.align || "center";
      const img = d.createElement("img"); img.src = ctx.asset ? ctx.asset(b.src) : b.src; img.alt = b.alt || "";
      if (b.w) img.style.width = b.w + "mm"; if (b.h) img.style.height = b.h + "mm";
      el.appendChild(img);
      if (b.caption) { const c = d.createElement("div"); c.className = "pg-caption"; c.textContent = b.caption; Object.assign(c.style, blockCss(doc, { style: "caption" }, ctx)); el.appendChild(c); }
    } else if (b.type === "toc") { el = d.createElement("table"); el.className = "pg-toc"; el.contentEditable = "false"; fillToc(el, doc, b, { ...ctx, document: d }); }  // 자동 목차 - 글은 제목 문단에서 그 자리에서 만든다
    else if (b.type === "endnotes") { el = d.createElement("table"); el.className = "pg-endnotes"; fillEndnotes(el, doc, { ...ctx, document: d }); }  // 문서 끝 미주 묶음 - 글은 문서의 en 에서 그 자리에서 모은다
    else { el = d.createElement("div"); el.className = "pg-break " + (b.kind || "page"); el.dataset.label = { page: "쪽 나누기", column: "단 나누기", section: "구역 나누기" }[b.kind || "page"];
      if (b.kind === "section") { const c = b.columns || {}, n = c.count > 1 ? c.count : 1; el.dataset.cols = n; if (c.gap !== undefined) el.dataset.gap = c.gap; if (c.line && n > 1) el.dataset.line = "1";
        const wr = colRatio(c); if (wr) el.dataset.widths = wr.join(",");  // 너비가 다른 단 - 단마다 너비 비율(쪽 나눔이 읽는다)
        el.dataset.label = `여기서부터 ${n}단${wr ? " (" + wr.join(":") + ")" : ""}`; } }
    el.dataset.id = b.id;
    return el;
  }
  // ---------------------------------------------------------------- 개체(도형·글 상자) - export_docx.py 의 _object 와 같은 모양·기본값
  const OBJ_CLOSED = ["rect", "round", "ellipse"], OBJ_LINES = ["line", "arrow"], PT = 0.3528;  // 1pt = 0.3528mm
  const safeColor = (c, ctx, dflt) => { const v = c && ctx.color ? ctx.color(c) : c; return typeof v === "string" && /^(#[0-9a-fA-F]{3,8}|[a-zA-Z]+|var\(--[\w-]+\))$/.test(v) ? v : dflt; };
  const f2 = (v) => Math.round(v * 100) / 100;
  /** 그라데이션 채움({ gradient: { angle, stops } } - nexa-shape.js · shape_style.py 와 같은 표기) → { angle, stops: [[위치 0~1, 색], …] } · 아니면 null */
  function gradOf(f) {
    if (!f || typeof f !== "object" || !f.gradient || !Array.isArray(f.gradient.stops) || f.gradient.stops.length < 2) return null;
    const raw = f.gradient.stops, n = raw.length, stops = [];
    for (let i = 0; i < n; i++) { const s = raw[i]; if (typeof s === "string" && s) stops.push([i / (n - 1), s]); else if (Array.isArray(s) && isFinite(+s[0]) && typeof s[1] === "string" && s[1]) stops.push([Math.max(0, Math.min(1, +s[0])), s[1]]); else return null; }
    const a = +f.gradient.angle;
    return { angle: isFinite(a) ? ((a % 360) + 360) % 360 : 0, stops: stops.sort((p, q) => p[0] - q[0]) };
  }
  /** 그림 테두리(border { c, w(pt), dash } - nexa-shape.js · shape_style.check_line 과 같은 표기) → 인라인 CSS 글("" = 없음). 상자 안쪽에 그린다(border-box - 크기가 변하지 않는다).
   *  unit "mm"(페이지 · 1pt = 0.3528mm) | "px"(시트 · 1pt = 96/72px) · 색은 safeColor(토큰 · #RRGGBBAA 의 투명도 그대로 · 기본 #333333) */
  /** 그림 테두리 선 모양(dash - 슬라이드 LINE_DASHES 와 같은 9가지 · 0.26.65) → CSS border-style. CSS 로 못 그리는 꼴은 가까운 것으로(dot · sysDot = dotted · 그 밖 무늬 = dashed · 모르는 값 = solid - 전과 같다) - 저장값 · DOCX/XLSX prstDash 는 그대로.
   *  render.js imageBorderCss 와 같은 규칙 */
  const BORDER_DASHED = ["dash", "sysDash", "dashDot", "lgDash", "lgDashDot", "lgDashDotDot"];
  const borderStyle = (d) => (d === "dot" || d === "sysDot" ? "dotted" : BORDER_DASHED.includes(d) ? "dashed" : "solid");
  function borderCss(b, ctx = {}, unit = "mm") {
    if (!b || typeof b !== "object") return "";
    const w = typeof b.w === "number" && b.w > 0 ? Math.min(b.w, 20) : 1, len = unit === "px" ? f2(w * 96 / 72) + "px" : f2(w * PT) + "mm";
    return `box-sizing:border-box;border:${len} ${borderStyle(b.dash)} ${safeColor(b.c, ctx || {}, "#333333")}`;
  }
  /** 그림자(shadow - true | {blur, dx, dy, color, alpha} · px · 세 화면 같은 표기 = shape_style.py · nexa-shape.js) → CSS filter 값("" = 없음).
   *  true = 전부터 쓰던 고정 글 그대로(번짐 6px · 2px, 3px · 검정 30%) · 객체 = 슬라이드 render.js shadowCss 와 같은 수식(drop-shadow(dx dy blur/2 rgba)) · 빠진 키는 기본값.
   *  페이지 도형·그림 개체와 시트 도형·그림(sheet.js)이 같이 쓴다 */
  const SHADOW_DEF = { blur: 6, dx: 2, dy: 3, color: "#000000", alpha: 0.3 };
  function shadowCss(v) {
    if (!v) return "";
    if (v === true) return "drop-shadow(2px 3px 3px rgba(0,0,0,.3))";
    if (typeof v !== "object") return "";
    const n = (k) => (typeof v[k] === "number" && isFinite(v[k]) ? v[k] : SHADOW_DEF[k]);
    const c = typeof v.color === "string" && /^#[0-9a-f]{6}$/i.test(v.color) ? v.color : SHADOW_DEF.color, h = c.slice(1);
    return `drop-shadow(${n("dx")}px ${n("dy")}px ${n("blur") / 2}px rgba(${parseInt(h.slice(0, 2), 16)},${parseInt(h.slice(2, 4), 16)},${parseInt(h.slice(4, 6), 16)},${Math.max(0, Math.min(1, n("alpha")))}))`;
  }
  /** 그림 효과(effect "round" | "circle" | "softEdge" · effectLevel 1~3, 없으면 2 - 슬라이드 그림과 같은 표기 · 같은 값 = render.js effectCss · shape_style.py) → img 에 줄 인라인 CSS 글("" = 없음).
   *  round = 모서리 반경 px(8/16/32) · circle = 50% · softEdge = 가장자리 흐림 px(6/12/24 - 슬라이드와 같은 가로·세로 마스크 겹침) · 단위는 페이지 · 시트 모두 CSS px.
   *  페이지 그림 개체(objectEl)와 시트 그림(sheet.js renderDrawings)이 같이 쓴다. 테두리(img 의 border)는 border-radius 를 저절로 따라간다 */
  /*  0.26.63 - 액자(frame · 테두리 frameWidth px(없으면 수준 3/6/10) · 색 frameColor(없으면 흰색) + 그림자 상자) · 빛(glow · 수준 8/16/24 · 색 effectColor(없으면 GLOW_DEF) 60% 상자 그림자)도
   *  슬라이드 render.js effectCss 와 같은 CSS. 액자면 부르는 쪽이 테두리(border)를 그리지 않는다(액자가 이긴다 - 슬라이드 imageBorderCss 와 같다) */
  const EFFECT_PX = { softEdge: [6, 12, 24], round: [8, 16, 32], frame: [3, 6, 10], glow: [8, 16, 24] }, GLOW_DEF = "#C8553D", HEX6 = /^#[0-9a-f]{6}$/i;  // GLOW_DEF = shape_style.GLOW_DEF
  const fxPx = (o) => (EFFECT_PX[o.effect] || [0, 0, 0])[Math.max(1, Math.min(3, +o.effectLevel || 2)) - 1];
  const glowColor = (o) => (HEX6.test(o.effectColor || "") ? o.effectColor : GLOW_DEF);
  const softMask = (px) => { const g = (dir) => `linear-gradient(${dir},transparent,#000 ${px}px,#000 calc(100% - ${px}px),transparent)`, m = `${g("to right")},${g("to bottom")}`; return `-webkit-mask-image:${m};-webkit-mask-composite:source-in;mask-image:${m};mask-composite:intersect`; };
  function effectCss(o) {
    const e = o && o.effect; if (!["round", "circle", "softEdge", "frame", "glow"].includes(e)) return "";
    if (e === "circle") return "border-radius:50%";
    const px = fxPx(o);
    if (e === "round") return `border-radius:${px}px`;
    if (e === "frame") return `box-sizing:border-box;border:${typeof o.frameWidth === "number" && o.frameWidth > 0 ? o.frameWidth : px}px solid ${HEX6.test(o.frameColor || "") ? o.frameColor : "#fff"};box-shadow:0 2px 6px rgba(0,0,0,.3)`;
    if (e === "glow") return `box-shadow:0 0 ${px}px ${Math.round(px / 2)}px ${glowColor(o)}99`;
    return softMask(px);
  }
  /** 그림 톤(tone gray · blur · dim · sepia - 0.26.63 · 슬라이드 render.js elImage TONE 과 같은 값) → CSS filter 값("" = 원본). 그림(img)에만 - 그림자 drop-shadow 앞에 붙인다 */
  const TONE_CSS = { gray: "grayscale(1)", blur: "blur(4px)", dim: "brightness(.5)", sepia: "sepia(.8)" };
  const toneCss = (o) => (o && TONE_CSS[o.tone]) || "";
  /** 도형 효과(effect glow · softEdge - 0.26.63 · 슬라이드 render.js 도형(경로)과 같은 CSS) - 도형 그림(SVG)에 줄 것.
   *  filter = 빛(경로를 따라 drop-shadow 둘 · 그림자 뒤에 붙인다) · css = 부드러운 가장자리(마스크). 둘 다 "" = 없음 · 선 · 화살표는 부르지 않는다 */
  function shapeFx(o) {
    const e = o && o.effect;
    if (e === "glow") { const px = fxPx(o), c = glowColor(o), b = Math.round(px / 2); return { filter: `drop-shadow(0 0 ${b}px ${c}) drop-shadow(0 0 ${b}px ${c}99)`, css: "" }; }
    if (e === "softEdge") return { filter: "", css: softMask(fxPx(o)) };
    return { filter: "", css: "" };
  }
  /** 그림 자르기(crop [왼, 위, 오른, 아래] 비율 - 슬라이드 그림과 같은 표기 · shape_style.check_crop) → null(없음 · 넷 다 0) 또는 { l, t, r, b }(각 0~0.95 로 묶음).
   *  render.js elImage 와 같은 규칙 - 남는 폭(1 - l - r · 1 - t - b)은 그림을 키울 때 최소 0.05 로 본다(cropImgCss) */
  const CROP_MAX = 0.95;
  function cropBox(o) {
    const c = o && o.crop;
    if (!Array.isArray(c) || !c.some((v) => v)) return null;
    const [l, t, r, b] = [0, 1, 2, 3].map((i) => Math.max(0, Math.min(CROP_MAX, +c[i] || 0)));
    return l || t || r || b ? { l, t, r, b } : null;
  }
  /** 자르기의 안쪽 img CSS 글("" = 자르기 없음) - 상자(래퍼 · overflow hidden)를 기준으로 원본을 W% × H% 로 키워 왼 · 위로 민다(PowerPoint crop 과 같은 뜻 · 비율은 상자 비율).
   *  W = 100 / max(0.05, 1 - l - r) · 왼쪽 = -l × W(세로도 같게) - render.js elImage 의 px 수식을 상자 % 로 바꾼 것. 페이지 그림 개체(objectEl)와 시트 그림(sheet.js renderDrawings)이 같이 쓴다 */
  function cropImgCss(o) {
    const c = cropBox(o); if (!c) return "";
    const r4 = (v) => Math.round(v * 10000) / 10000, W = 100 / Math.max(0.05, 1 - c.l - c.r), H = 100 / Math.max(0.05, 1 - c.t - c.b);
    return `position:absolute;left:${r4(-c.l * W)}%;top:${r4(-c.t * H)}%;width:${r4(W)}%;height:${r4(H)}%;max-width:none;max-height:none;object-fit:fill`;
  }
  /** 개체 선 모양 → 굵기 배수 무늬(dash · dot 은 전부터의 무늬 그대로 · 그 밖은 슬라이드 render.js LINE_DASHES 와 같은 이름 · 무늬 - nexa-shape.js DASH_PAT) */
  const OBJ_DASH = { dash: [4, 3], dot: [1, 2], sysDot: [1, 2], sysDash: [3, 1], dashDot: [4, 3, 1, 3], lgDash: [8, 3], lgDashDot: [8, 3, 1, 3], lgDashDotDot: [8, 3, 1, 3, 1, 3] };
  /** 화살촉 종류 · 크기(nexa-shape.js ARROW_TYPES · ARROW_SIZES · render.js 와 같다) */
  const OBJ_ARROWS = ["triangle", "arrow", "stealth", "diamond", "oval"], OBJ_ARROW_K = { sm: 2, med: 3, lg: 5 };
  /** 한 끝의 화살촉 {type, size} | null - arrowStart · arrowEnd 가 있으면 그것 · 없으면 옛 head(화살표만 · 삼각 · 크게) - nexa-shape.js arrowOf · shape_style.arrow_of 와 같은 규칙 */
  function objArrowOf(o, end) {
    const a = o[end === "start" ? "arrowStart" : "arrowEnd"];
    if (a && typeof a === "object") return OBJ_ARROWS.includes(a.type) ? { type: a.type, size: OBJ_ARROW_K[a.size] ? a.size : "med" } : null;
    const head = o.head || (o.shape === "arrow" ? "end" : "none");
    return head === "both" || head === end ? { type: "triangle", size: "lg" } : null;
  }
  /** 화살촉을 고른 선의 SVG 몸(0.26.62) - 선(0,y1)→(W,y2) · 끝마다 종류 · 크기(굵기 × 2 · 3 · 5) · 선은 촉 안쪽까지만(촉 끝이 선 굵기로 뭉개지지 않게 - render.js lineSvg2 와 같은 꼴) */
  function objArrows(o, W, y1, y2, sw, stroke, at) {
    const len = Math.hypot(W, y2 - y1) || 1, dx = W / len, dy = (y2 - y1) / len, P = [[0, y1], [W, y2]];
    let marks = "";
    for (const end of ["start", "end"]) {
      const a = objArrowOf(o, end); if (!a) continue;
      const k = OBJ_ARROW_K[a.size], hl = sw * k, hw = sw * k, ux = end === "end" ? dx : -dx, uy = end === "end" ? dy : -dy, i = end === "end" ? 1 : 0, [tx, ty] = P[i], nx = -uy * hw / 2, ny = ux * hw / 2;
      const pt = (d, n) => `${f2(tx - ux * d + nx * n)},${f2(ty - uy * d + ny * n)}`;
      let cut = 0;
      if (a.type === "triangle") { marks += `<polygon points="${pt(0, 0)} ${pt(hl, 1)} ${pt(hl, -1)}" fill="${stroke}" stroke="none"/>`; cut = hl * 0.9; }
      else if (a.type === "stealth") { marks += `<polygon points="${pt(0, 0)} ${pt(hl, 1)} ${pt(hl * 0.6, 0)} ${pt(hl, -1)}" fill="${stroke}" stroke="none"/>`; cut = hl * 0.55; }
      else if (a.type === "arrow") { marks += `<polyline points="${pt(hl, 1)} ${pt(0, 0)} ${pt(hl, -1)}" fill="none" stroke="${stroke}" stroke-width="${f2(sw)}" stroke-linejoin="miter"/>`; cut = sw / 2; }
      else if (a.type === "diamond") marks += `<polygon points="${pt(-hl / 2, 0)} ${pt(0, 1)} ${pt(hl / 2, 0)} ${pt(0, -1)}" fill="${stroke}" stroke="none"/>`;
      else if (a.type === "oval") marks += `<ellipse cx="${f2(tx)}" cy="${f2(ty)}" rx="${f2(hl / 2)}" ry="${f2(hw / 2)}" transform="rotate(${f2(Math.atan2(uy, ux) * 180 / Math.PI)} ${f2(tx)} ${f2(ty)})" fill="${stroke}" stroke="none"/>`;
      P[i] = [tx - ux * cut, ty - uy * cut];
    }
    return `<line x1="${f2(P[0][0])}" y1="${f2(P[0][1])}" x2="${f2(P[1][0])}" y2="${f2(P[1][1])}" ${at.replace(' stroke-linecap="round"', ' stroke-linecap="butt"')}/>${marks}`;
  }
  let GRAD_SEQ = 0;  // 그라데이션 정의의 id(문서 안에서 겹치지 않게)
  /** 개체의 모양 → SVG 글(단위 mm). 선 = 기본 1pt #333(line: null 이면 없음) · 채움은 닫힌 도형만 */
  function objectSvg(o, ctx = {}) {
    const w = Math.max(o.w || 0, 0.01), h = Math.max(o.h || 0, 0.01), ln = o.line === null ? null : o.line || {};
    const sw = ln ? (ln.w === undefined ? 1 : ln.w) * PT : 0, stroke = ln && sw > 0 ? safeColor(ln.c, ctx, "#333333") : "none";
    const dp = ln && sw ? OBJ_DASH[ln.dash] : null, dash = dp ? ` stroke-dasharray="${dp.map((k) => f2(sw * k)).join(" ")}"` : "";  // 선 모양(dash · dot 은 전과 같은 무늬 · 그 밖은 슬라이드 LINE_DASHES 와 같은 이름 · 0.26.62)
    let fill = "none", defs = "";
    if (OBJ_CLOSED.includes(o.shape) && o.fill) {
      const g = gradOf(o.fill);
      if (g) {  // 선형 그라데이션 - 0 = 왼 → 오 · 90 = 위 → 아래(시계 방향 - 슬라이드 · PowerPoint 와 같다)
        const id = "nxg" + (++GRAD_SEQ), a = g.angle * Math.PI / 180, dx = Math.cos(a) / 2, dy = Math.sin(a) / 2;
        defs = `<defs><linearGradient id="${id}" x1="${f2(0.5 - dx)}" y1="${f2(0.5 - dy)}" x2="${f2(0.5 + dx)}" y2="${f2(0.5 + dy)}">${g.stops.map(([p, c]) => `<stop offset="${f2(p * 100)}%" stop-color="${safeColor(c, ctx, "#ffffff")}"/>`).join("")}</linearGradient></defs>`;
        fill = `url(#${id})`;
      } else if (typeof o.fill === "string") fill = safeColor(o.fill, ctx, "none");
    }
    const at = `fill="${fill}" stroke="${stroke}" stroke-width="${f2(sw)}"${dash} stroke-linecap="round" stroke-linejoin="round"`, i = sw / 2;
    let body;
    if (o.shape === "rect" || o.shape === "round") { const r = typeof o.radius === "number" ? Math.max(0, Math.min(o.radius, Math.min(w, h) / 2)) : o.shape === "round" ? Math.min(w, h) / 6 : 0; body = `<rect x="${f2(i)}" y="${f2(i)}" width="${f2(Math.max(0, w - sw))}" height="${f2(Math.max(0, h - sw))}" rx="${f2(r)}" ${at}/>`; }
    else if (o.shape === "ellipse") body = `<ellipse cx="${f2(w / 2)}" cy="${f2(h / 2)}" rx="${f2(Math.max(0, (w - sw) / 2))}" ry="${f2(Math.max(0, (h - sw) / 2))}" ${at}/>`;
    else if (OBJ_LINES.includes(o.shape)) {
      const W = o.w || 0, Hh = o.h || 0, y1 = o.flip ? Hh : 0, y2 = o.flip ? 0 : Hh;
      body = `<line x1="0" y1="${f2(y1)}" x2="${f2(W)}" y2="${f2(y2)}" ${at}/>`;
      if (o.arrowStart || o.arrowEnd) body = objArrows(o, W, y1, y2, sw, stroke, at);  // 화살촉 종류 · 크기를 고른 선(0.26.62 - 슬라이드 lineSvg2 와 같은 꼴) · 없으면 아래 전과 같은 글
      else if (o.shape === "arrow") {  // 화살 머리 - head(none | start | end | both · 없으면 end - 슬라이드 화살표 · shape_style.ARROW_HEADS 와 같은 표기). 시작 머리는 끝 머리를 뒤집어(s = -1) 같은 수식으로
        const a = Math.atan2(y2 - y1, W), len = Math.max(2, sw * 5), wd = len * 0.4, hd = ["none", "start", "both"].includes(o.head) ? o.head : "end";
        const tip = (tx, ty, s) => { const bx = tx - s * len * Math.cos(a), by = ty - s * len * Math.sin(a);
          return `<polygon points="${f2(tx)},${f2(ty)} ${f2(bx - wd * Math.sin(a))},${f2(by + wd * Math.cos(a))} ${f2(bx + wd * Math.sin(a))},${f2(by - wd * Math.cos(a))}" fill="${stroke}" stroke="none"/>`; };
        if (hd === "end" || hd === "both") body += tip(W, y2, 1);
        if (hd === "start" || hd === "both") body += tip(0, y1, -1);
      }
    } else {
      const brace = o.shape.startsWith("brace"), r = Math.min(brace ? w / 2 : w, h / (brace ? 4 : 2)), m = w / 2;
      const d = brace ? `M ${f2(w)},0 Q ${f2(m)},0 ${f2(m)},${f2(r)} L ${f2(m)},${f2(h / 2 - r)} Q ${f2(m)},${f2(h / 2)} 0,${f2(h / 2)} Q ${f2(m)},${f2(h / 2)} ${f2(m)},${f2(h / 2 + r)} L ${f2(m)},${f2(h - r)} Q ${f2(m)},${f2(h)} ${f2(w)},${f2(h)}`
        : `M ${f2(w)},0 Q 0,0 0,${f2(r)} L 0,${f2(h - r)} Q 0,${f2(h)} ${f2(w)},${f2(h)}`;
      body = `<path d="${d}" ${at}/>`;
      if (o.shape.endsWith("-r")) body = `<g transform="translate(${f2(w)},0) scale(-1,1)">${body}</g>`;
    }
    return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${f2(w)} ${f2(h)}" width="${f2(w)}mm" height="${f2(h)}mm" aria-hidden="true">${defs}${body}</svg>`;
  }
  /** 좌우 · 상하 뒤집기(flipH · flipV - 슬라이드와 같은 필드 · 0.26.59)를 개체 안쪽 그림(도형 SVG · 그림 래퍼)에 - 바깥 상자(.pg-obj)의 rotate 와 합치면
   *  슬라이드 render.js 의 rotate → scaleX(-1) → scaleY(-1)(가운데 기준)과 같은 결과. 상자째 뒤집지 않는 까닭 = 손잡이(.nx-h · .pg-rot)가 상자 안에 있다 · 글은 뒤집지 않는다 */
  function flipInto(node, o) {
    const fx = [o.flipH ? "scaleX(-1)" : "", o.flipV ? "scaleY(-1)" : ""].filter(Boolean).join(" ");
    if (fx) { node.style.transform = fx; node.style.transformOrigin = "50% 50%"; }
  }
  /** 개체의 요소(자리는 부르는 쪽이 잡는다) - 모양(SVG) + 안의 글(.pg-obj-text > .pg-obj-body). ctx.noText 면 글은 그리지 않는다(편집기가 붙인다) */
  function objectEl(doc, o, ctx = {}) {
    const d = ctx.document || document, el = d.createElement("div");
    el.dataset.id = o.id; el.style.width = (o.w || 0) + "mm"; el.style.height = (o.h || 0) + "mm";
    if (typeof o.link === "string" && o.link && !OBJ_LINES.includes(o.shape)) el.dataset.link = o.link;  // 개체 링크(0.26.61 - 슬라이드 요소 data-link 와 같은 표시 · 여는 것은 편집기가 거른 뒤)
    if (o.type === "image") {  // 떠 있는 그림 - 상자를 그림으로 채운다(자리·크기·앞뒤는 도형과 같다)
      el.className = "pg-obj image";
      const img = d.createElement("img"); img.src = ctx.asset ? ctx.asset(o.src) : o.src; img.alt = o.alt || ""; img.draggable = false;
      // 자르기(crop)가 있을 때만 래퍼(span.pg-crop - 상자 크기 · overflow hidden) 안에 그림을 키워 넣는다(cropImgCss). 테두리 · 효과 · 그림자 · 투명도는 래퍼에 -
      //   잘린 결과에 테두리 · 둥근 모양이 그려진다(슬라이드 .rs-fx 와 같은 결과). 자르기가 없으면 전과 같은 길(img 하나에 다 붙인다)
      const crop = cropImgCss(o), box = crop ? d.createElement("span") : img;
      if (crop) { box.className = "pg-crop"; img.style.cssText = crop; box.appendChild(img); }
      el.appendChild(box);
      const bcss = [o.effect === "frame" ? "" : borderCss(o.border, ctx, "mm"), effectCss(o)].filter(Boolean).join(";"); if (bcss) box.style.cssText = bcss;  // 액자면 테두리 대신 액자(슬라이드 규칙)  // 그림 테두리(상자 안쪽 · 크기 그대로) + 효과 - 한 번에 넣고 그림자 · 투명도는 뒤에 따로(지우지 않게)
      // 그림 개체의 회전·그림자 - 도형과 같은 필드 · 같은 방식(상자를 통째로 돌린다 · 그림에 drop-shadow)
      const irot = typeof o.rot === "number" && o.rot % 360 ? o.rot : 0;
      if (irot) { el.style.transform = `rotate(${f2(irot)}deg)`; el.style.transformOrigin = "50% 50%"; el.dataset.rot = String(f2(irot)); }
      flipInto(box, o);  // 뒤집기 - 상자 안 그림(래퍼)만(손잡이 · 고른 테두리는 그대로)
      const tone = toneCss(o);  // 그림 톤(0.26.63) - 그림(img)에만: 잘린 그림은 안쪽 img · 아니면 상자(= img)에 그림자 앞으로
      if (tone && crop) img.style.filter = tone;
      if (o.shadow || (tone && !crop)) box.style.filter = [crop ? "" : tone, o.shadow ? shadowCss(o.shadow) : ""].filter(Boolean).join(" ");
      if (typeof o.opacity === "number" && o.opacity >= 0 && o.opacity < 1) box.style.opacity = String(f2(o.opacity));  // 투명도 - 슬라이드 그림의 opacity 와 같은 뜻
      return el;
    }
    el.className = "pg-obj " + o.shape;
    el.innerHTML = objectSvg(o, ctx);
    // 회전(rot 도 · 시계 방향 · 가운데 기준) - 개체 상자(.pg-obj)를 통째로 돌린다: 도형 그림 · 안의 글 · 선택 테두리 · 손잡이가 같이 돈다.
    //   끌기 미리 보기는 이 회전에 옮김(translate)을 앞에 붙여 쓴다(page.js - data-rot 을 본다)
    //   그림자(shadow) = 도형 그림에 drop-shadow(shadowCss - true = 슬라이드 요소의 기본 그림자와 같은 값: 번짐 6px · 2px, 3px · 검정 30% · 객체 = 그 값)
    const rot = !OBJ_LINES.includes(o.shape) && typeof o.rot === "number" && o.rot % 360 ? o.rot : 0, svg = el.firstElementChild;
    if (rot) { el.style.transform = `rotate(${f2(rot)}deg)`; el.style.transformOrigin = "50% 50%"; el.dataset.rot = String(f2(rot)); }
    if (svg && !OBJ_LINES.includes(o.shape)) flipInto(svg, o);  // 뒤집기 - 도형 그림만(안의 글은 읽히게 · 선은 기울기 flip 으로 따로)
    const sfx = svg && !OBJ_LINES.includes(o.shape) ? shapeFx(o) : { filter: "", css: "" };  // 도형 효과(빛 · 부드러운 가장자리 - 0.26.63) · 없으면 전과 같다
    if (svg && (o.shadow || sfx.filter) && !OBJ_LINES.includes(o.shape)) svg.style.filter = [o.shadow ? shadowCss(o.shadow) : "", sfx.filter].filter(Boolean).join(" ");
    if (sfx.css) svg.style.cssText += ";" + sfx.css;
    if (Array.isArray(o.blocks) && !OBJ_LINES.includes(o.shape)) {
      const t = d.createElement("div"); t.className = "pg-obj-text"; t.style.padding = (o.pad === undefined ? 1.5 : o.pad) + "mm";
      t.style.justifyContent = { middle: "center", bottom: "flex-end" }[o.valign] || "flex-start";
      const inner = d.createElement("div"); inner.className = "pg-obj-body"; if (!ctx.noText) renderInto(inner, doc, o.blocks, ctx);
      t.appendChild(inner); el.appendChild(t);
      if (o.flipV) { t.style.transform = "scaleY(-1)"; t.style.transformOrigin = "50% 50%"; }  // 상하 뒤집기의 글 = 슬라이드 · 시트와 같게(좌우 뒤집기만 글을 되돌린다 - 슬라이드 [data-fliph] .rs-box)
    }
    return el;
  }
  /** 블록들을 host 에 통째로 그린다(편집 없음 - 미리 보기·인쇄·표 셀) */
  function renderInto(host, doc, blocks, ctx = {}) {
    const d = ctx.document || document, mk = markers(blocks), T = root.NexaText;
    for (const b of blocks || []) {
      if (b.type === "p") {
        const el = d.createElement("div"); el.className = "nt-p"; el.dataset.id = b.id;
        T.fillRuns(el, b.runs, ctx); decorate(el, b, doc, ctx, mk[b.id]); host.appendChild(el);
      } else host.appendChild(blockEl(doc, b, ctx));
    }
    return host;
  }

  // 화면·인쇄 공용 스타일 - 편집기와 미리 보기가 같은 것을 싣는다(쪽 상자 치수는 mm 그대로)
  const CSS = `
.pg-p { margin: 0; white-space: pre-wrap; overflow-wrap: anywhere; position: relative; min-height: 1em; }
.pg-li::before { content: attr(data-marker); position: absolute; margin-left: -${LIST_INDENT}mm; width: ${LIST_INDENT - 1}mm; text-align: right; white-space: nowrap; font-weight: 400; font-style: normal; }
.pg-li[data-list="bullet"]::before, .pg-li[data-list="check"]::before { text-align: center; }
.pg-li.done { opacity: .6; text-decoration: line-through; }
.pg-table { border-collapse: collapse; width: 100%; table-layout: fixed; margin: 4pt 0 8pt; }
.pg-table td, .pg-table th { border: var(--tb-w, .5pt) solid var(--tb-c, #8a8a8a); padding: var(--tb-pad, 3pt 5pt); vertical-align: top; text-align: left; font-weight: 400; }
.pg-table tr.head th { background: var(--tb-head, #f0f0f0); font-weight: 700; }
.pg-table tr.pg-bandrow > td { background: #f5f5f5; }
.pg-table .pg-p { margin: 0 !important; }
.pg-table.pg-noborder td, .pg-table.pg-noborder th { border-color: transparent; padding: 0 6pt; }
.pg-table.pg-noborder tr.head th { background: transparent; }
.pg-table.pg-innerv td + td, .pg-table.pg-innerv th + th { border-left-color: var(--tb-c, #8a8a8a); }
.pg-table.pg-noborder td:first-child, .pg-table.pg-noborder th:first-child { padding-left: 0; } .pg-table.pg-noborder td:last-child, .pg-table.pg-noborder th:last-child { padding-right: 0; }
.pg-table.pg-noborder .pg-p { margin-bottom: 3pt !important; }
.pg-table.pg-coltable { border-collapse: separate; border-spacing: 0; }  /* 다단 구역의 표 - 행을 다른 단으로 옮겨 그릴 때(page-flow colrow) 선이 칸을 따라가게 칸마다 제 선을 갖는다(겹친 선은 표 격자에 붙어 따라가지 않는다) */
.pg-table.pg-coltable td, .pg-table.pg-coltable th { border-width: 0 var(--tb-w, .5pt) var(--tb-w, .5pt) 0; }
.pg-table.pg-coltable td:first-child, .pg-table.pg-coltable th:first-child { border-left-width: var(--tb-w, .5pt); }
.pg-table.pg-coltable tr:first-child > * { border-top-width: var(--tb-w, .5pt); }
.pg-table.pg-coltable tr.pg-colfirst > * { box-shadow: inset 0 1.5px 0 0 #8a8a8a; }  /* 다음 단 머리에 온 행의 윗선 - 높이를 바꾸지 않게 그림자로, 칸 안쪽에. 1.5px = 쪽 위 여백 가림막이 본문 머리를 1px 못 되게 덮는 만큼을 더해(1px 이면 통째로 가려져 안 보인다) */
.pg-table.pg-coltable.pg-noborder tr.pg-colfirst > * { box-shadow: none; }
/* 조각 머리에 되풀이한 머리글 사본은 원본 머리글 행과 **같은 높이**여야 한다 - 원본은 표의 첫 행이라 윗선(.5pt)이 있다. 사본에 그림자로만 그리면 그만큼 낮아
   쪽 나눔이 잡은 자리(원본 높이)와 어긋나고, 뒤 블록이 사본 수만큼 위로 올라가 쪽 머리 여백에 걸친다(PG-121 - 150% 에서 드러남) */
.pg-table.pg-coltable tr.pg-headrep.pg-colfirst > * { border-top-width: .5pt; box-shadow: inset 0 1px 0 0 #8a8a8a; }  /* 그림자도 남긴다 - 쪽 머리에서는 윗선이 여백 가림막에 덮여 안 보일 수 있다 */
#ed .pg-table.pg-coltable tr.pg-colfirst > *:focus-within { box-shadow: inset 0 0 0 1.5px var(--accent); }  /* 편집 중인 칸의 초점 표시가 이긴다 */
.pg-table.pg-coltable.pg-innerv td:not(:last-child), .pg-table.pg-coltable.pg-innerv th:not(:last-child) { border-right-color: #8a8a8a; }
.nt-img { display: inline-block; vertical-align: baseline; line-height: 0; max-width: 100%; position: relative; white-space: normal; text-indent: 0; }  /* 글자처럼 놓인 그림 - 아래 끝이 글의 기준선에 놓이고 글과 함께 줄을 따라 흐른다 */
.nt-img > img { display: block; max-width: 100%; height: auto; user-select: none; }
.nt-img-ch { position: absolute; left: 0; bottom: 0; width: 0; height: 0; overflow: hidden; font-size: 0; line-height: 0; color: transparent; user-select: none; pointer-events: none; }  /* 위치 셈용 U+FFFC - 보이지 않고 자리도 차지하지 않는다 */
.nt-img.sel { outline: 2px solid var(--accent, #c8553d); outline-offset: 1px; }
.nt-img.nt-fld { display: inline; line-height: inherit; max-width: none; white-space: nowrap; background: rgba(0, 0, 0, .07); border-radius: 1px; }  /* 필드(상호 참조 · 캡션 번호) - 값은 data-v(글 길이 1 그대로) · Word 의 필드 음영처럼 옅은 회색 */
.nt-img.nt-fld::before { content: attr(data-v); }
@media print { .nt-img.nt-fld { background: none; } }
@media print { .nt-img.sel { outline: none; } }
.pg-image { margin: 6pt 0; }
.pg-image img { max-width: 100%; }
.pg-break { border-top: 1px dashed #b5b5b5; margin: 8pt 0; height: 0; position: relative; }
.pg-break.page { break-after: page; }  /* 인쇄 - 쪽 나누기만 쪽을 넘긴다. 단 나누기·구역 나누기는 같은 쪽에서 이어진다(전에는 셋 다 쪽을 넘겨 다단 문서의 인쇄 쪽 수가 늘었다) */
.pg-break::after { content: attr(data-label); position: absolute; top: -.7em; left: 50%; transform: translateX(-50%); background: #fff; padding: 0 8px; font-size: 8pt; color: #999; }
.nt-link { color: #1a5fb4; text-decoration: underline; }
[data-fn]::after, [data-en]::after { content: attr(data-fnn); vertical-align: super; font-size: .62em; line-height: 1; font-weight: 400; font-style: normal; text-decoration: none; color: var(--accent, #c8553d); margin-left: .5px; }
[data-en]::after { content: attr(data-enn); }
[data-fn][data-en]::after { content: attr(data-fnn) "," attr(data-enn); }  /* 한 조각에 각주와 미주가 같이 걸리면 둘 다(1,i) */
.pg-toc { border-collapse: collapse; border-spacing: 0; width: 100%; table-layout: fixed; margin: 4pt 0 10pt; }
.pg-toc td { border: 0; padding: 1.5pt 0; vertical-align: bottom; text-align: left; font-weight: 400; }
.pg-toc .pg-toc-head td { font-size: 1.25em; font-weight: 700; padding-bottom: 6pt; }
.pg-toc .pg-toc-t > div { display: flex; align-items: baseline; min-width: 0; }
.pg-toc .pg-toc-txt { overflow-wrap: anywhere; }
.pg-toc .pg-toc-lead { flex: 1 1 auto; min-width: 2em; margin: 0 3pt; border-bottom: 1.2px dotted #8a857d; transform: translateY(-.25em); }
.pg-toc td.pg-toc-no { width: 3.6em; text-align: right; white-space: nowrap; font-variant-numeric: tabular-nums; }
.pg-toc tr.pg-toc-item[data-lv="1"] { font-weight: 600; }
.pg-toc .pg-toc-empty td { color: #999; font-style: italic; }
#ed .pg-toc .pg-toc-item { cursor: pointer; } #ed .pg-toc .pg-toc-item:hover { background: rgba(0, 0, 0, .04); }
@media print { #ed .pg-toc .pg-toc-item:hover { background: none; } .pg-toc .pg-toc-empty { display: none; } }
.pg-endnotes { border-collapse: collapse; border-spacing: 0; width: 100%; table-layout: auto; margin: 14pt 0 0; font-size: 9pt; line-height: 1.4; color: #333; }
.pg-endnotes td { border: 0; padding: 0; vertical-align: top; text-align: left; font-weight: 400; }
.pg-en-rule { width: 33%; border-top: .5pt solid #8a857d; margin-bottom: 3pt; }  /* 구분선은 왼쪽 1/3 만(각주와 같다) */
.pg-en-title { font-size: 8.5pt; font-weight: 700; color: #555; margin-bottom: 2pt; }
.pg-en-no { width: 2.6em; padding-right: 4pt !important; text-align: right !important; white-space: nowrap; }
.pg-en-text { white-space: pre-wrap; overflow-wrap: anywhere; }
#ed .pg-en-item { cursor: pointer; } #ed .pg-en-item:hover { background: rgba(0, 0, 0, .04); }
@media print { #ed .pg-en-item:hover { background: none; } }
[data-ruby] { position: relative; }
[data-ruby]::before { content: attr(data-ruby); position: absolute; left: 50%; bottom: 100%; transform: translateX(-50%); font-size: .55em; line-height: 1.1; white-space: nowrap; font-weight: 400; font-style: normal; text-decoration: none; pointer-events: none; }
.pg-obj { position: absolute; box-sizing: border-box; pointer-events: auto; }
.pg-obj > svg { position: absolute; left: 0; top: 0; overflow: visible; }
.pg-p[data-fl]::before { content: ""; position: static; width: var(--pg-fw); height: var(--pg-fh); margin: var(--pg-fy, 0) 0 0 0; clear: var(--pg-fc, none); }
.pg-p[data-fl="left"]::before { float: left; } .pg-p[data-fl="right"]::before { float: right; }
/* 목록 문단에 옆으로 흐름이 걸리면 ::before 는 그림 자리(float)라, 글머리는 ::after 로 문단 첫 줄 자리에 그린다 */
.pg-li[data-fl] { position: relative; }
.pg-li[data-fl]::after { content: attr(data-marker); position: absolute; left: var(--pg-lx, 0); top: var(--pg-ly, 0); width: ${LIST_INDENT - 1}mm; text-align: right; white-space: nowrap; font-weight: 400; font-style: normal; }
.pg-li[data-fl][data-list="bullet"]::after, .pg-li[data-fl][data-list="check"]::after { text-align: center; }
.pg-p[data-res] { border-top: var(--pg-res) solid transparent; background-clip: padding-box; }
.pg-obj.image > img { position: absolute; left: 0; top: 0; width: 100%; height: 100%; display: block; pointer-events: none; user-select: none; }
.pg-obj.image > .pg-crop { position: absolute; left: 0; top: 0; width: 100%; height: 100%; display: block; overflow: hidden; box-sizing: border-box; pointer-events: none; user-select: none; }
.pg-crop > img { display: block; pointer-events: none; user-select: none; }
.pg-obj-text { position: absolute; inset: 0; display: flex; flex-direction: column; overflow: hidden; }
.pg-obj-body { outline: none; min-height: 1.2em; }
@media print { .pg-break { border: 0; margin: 0; } .pg-break::after { content: none; } }
`;
  function injectCss(d) { d = d || document; if (d.getElementById("pg-css")) return; const s = d.createElement("style"); s.id = "pg-css"; s.textContent = CSS; d.head.appendChild(s); }

  root.NexaPage = { SIZES, LIST_INDENT, pageBox, colRatio, styleOf, numberLabel, NUM_FMTS, fmtNum, listPat, pageLabel, markers, listCounts, fixStarts, pageBorderCss, countText, blockCss, decorate, tableGrid, tableClass, tableLook, rowLook, bandOf, cellLook, reserveOf, applyReserve, rotBox, wrapBox, floatOf, floatX, floatY, floatStack, applyFloat, roman, endnoteList, fillEndnotes, tocEntries, fillToc, setTocPages, tocExportBody, TOC_LEVELS, BM_RE, bodyBlocks, bookmarks, refTarget, seqNumbers, blockText, fillFields, fieldValue, pageRefTargets, blockEl, objectSvg, borderCss, shadowCss, effectCss, toneCss, shapeFx, GLOW_DEF, cropBox, cropImgCss, objectEl, renderInto, CSS, injectCss };
})(typeof window !== "undefined" ? window : globalThis);
