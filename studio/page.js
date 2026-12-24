// 페이지 편집기(kind = "page", Word·Pages 형) - 실험 기능. 설계 = docs/dev/page-editor/design.md
//   뼈대(서버 요청·알림·상태·메뉴) = nexa-shell.js · 글 편집 = nexa-text.js · 그리기 = page-render.js · 종류 = nexa-kinds.js
//   1단계: 본문 문단 편집(서식·스타일·정렬·목록) · 저장(PUT ?merge=1) · 실행 취소 · 쪽 경계선(근사). 표·그림·머리말·내보내기는 뒤 단계.
(function () {
  "use strict";
  const BASE = (location.pathname.match(/^\/w\/[^/]+/) || [""])[0];
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const TAB = (() => { try { let t = sessionStorage.getItem("nexaTab"); if (!t) { t = (crypto.randomUUID ? crypto.randomUUID() : Math.random().toString(36).slice(2)).slice(0, 8); sessionStorage.setItem("nexaTab", t); } return t; } catch (e) { return "t" + Date.now().toString(36); } })();
  let ENG = null;  // 엔진·설정 변경 안내(공용 NexaShell.engineNotice - bind 에서 만든다)
  const { api, toast, setStatus, banner, openMenu, closeMenu, engineNotice, keys: shellKeys } = NexaShell.create({ base: BASE, tab: TAB, cache: "no-store", toastMs: 2400 });
  if (window.NexaClip && NexaClip.onNotice) NexaClip.onNotice((m, ms) => toast(m, ms));  // 클립보드가 낮춰 붙일 때의 까닭 알림(F10 · F11 - nexa-clip.js notice)
  const T = NexaText, P = NexaPage;
  const S = { id: new URLSearchParams(location.search).get("deck") || "", deck: null, version: null, savedJson: null, dirty: false, saving: false, conflict: false, undo: [], redo: [], lastWhy: "", lastAt: 0 };
  /** 옵션 창(공용 nexa-prefs.js)의 켬/끔 - 기본 켬 · 모듈이 없으면 늘 켬. 동기(localStorage 를 바로 읽는다) */
  const PREF = (id) => !window.NexaPrefs || NexaPrefs.get(id);
  // 옵션 창 '성능' 항목 - 끄면 그 기능을 쓰지 않을 뿐 문서 내용 · 저장 · 내보내기는 같다. 문서를 읽기 전에 등록한다(store 항목의 값을 처음부터 그 키로 읽게)
  if (window.NexaPrefs) {
    NexaPrefs.app("page");
    NexaPrefs.common({ chgKey: "nexa-pageChgOff", side: () => SIDE, live: () => LIVE });  // 변경 표시 끄개 = 변경 탭 [표시 끄기]와 같은 키(nexa-side 앞말 page + ChgOff)
    NexaPrefs.add({ id: "rail", group: "페이지", label: "쪽 미리보기 보이기", help: "끄면 왼쪽 쪽 미리보기를 숨기고 그리지 않아 가벼워집니다(⋯ 더보기 · Ctrl+Shift+\\ 와 값을 같이 씁니다)",
      store: { key: "nexaPageRail", get: () => { try { return localStorage.getItem("nexaPageRail") !== "0"; } catch (e) { return true; } }, set: (on) => { try { localStorage.setItem("nexaPageRail", on ? "1" : "0"); } catch (e) { /* 기억 못 해도 그대로 */ } } },
      apply: (on) => toggleRail(on) });
    NexaPrefs.add({ id: "liveRail", group: "페이지", label: "입력 중 쪽 미리보기 바로 갱신", help: "끄면 글을 치는 동안 쪽 미리보기를 다시 그리지 않고 입력이 멈춘 뒤(3초) 한 번에 그립니다" });
    NexaPrefs.add({ id: "liveCount", group: "페이지", label: "글자 수 바로 세기", help: "끄면 쪽 나눔마다 문서 전체 글자 수를 세지 않고 입력이 멈춘 뒤(1.5초) 셉니다. 쪽 수 표시는 그대로입니다",
      apply: (on) => { if (on && S.deck) pageInfo(); } });
  }
  let ed = null;   // 본문 편집기
  let edLast = null;  // 본문의 마지막 캐럿 자리 { a, f }(개체만 고른 채 밖의 글을 붙일 때 돌아갈 자리 - F20)
  let flow = null; // 실시간 쪽 나눔(page-flow.js)
  let cur = null;  // 지금 글을 치고 있는 편집기 - 본문이거나 표 칸(칸마다 따로 붙는다). 서식 막대는 이것에 건다
  // 색·글꼴 토큰 → CSS 값. 작업 공간 토큰(tokens.json)을 읽어 오는 것은 서식 막대 작업(PG-043)에서 - 그 전에는 기본값
  const COLORS = { accent: "#c8553d", muted: "#7a756d", ink: "#1f1f1f" };
  const FONTS = { body: '"Pretendard", "Malgun Gothic", "Apple SD Gothic Neo", sans-serif', title: '"Pretendard", "Malgun Gothic", "Apple SD Gothic Neo", sans-serif', mono: 'Consolas, "D2Coding", monospace' };
  // 템플릿 토큰(tokens.json - 슬라이드와 같은 것)을 읽으면 그 글꼴·색을 쓴다. 페이지 스타일의 이름 → 토큰 이름은 export_docx.py 의 별칭과 같다
  const TOKEN_ALIAS = { color: { accent: "primary", muted: "on-surface-variant", ink: "on-surface" }, font: { title: "heading" } };
  async function loadTokens() {
    try {
      const t = await (await fetch("tokens.json", { cache: "no-store" })).json();
      for (const [k, v] of Object.entries(t.colors || {})) if (typeof v === "string") COLORS[k] = v;
      for (const [a, n] of Object.entries(TOKEN_ALIAS.color)) if (t.colors && t.colors[n]) COLORS[a] = t.colors[n];
      for (const [k, v] of Object.entries(t.fonts || {})) if (v && v.css) FONTS[k] = v.css;
      for (const [a, n] of Object.entries(TOKEN_ALIAS.font)) if (t.fonts && t.fonts[n] && t.fonts[n].css) FONTS[a] = t.fonts[n].css;
      FT.tokens = t;
    } catch (e) { /* 토큰을 못 읽으면 기본값 */ }
    try { FT.catalog = ((await (await fetch("font_catalog.json", { cache: "no-store" })).json()).fonts || []).map((x) => x.name); } catch (e) { FT.catalog = []; }  // 글꼴 고르기 목록(시트와 같은 파일)
  }
  // 글꼴 고르기 - 역할(문서의 글꼴 세트를 따름)과 글꼴 이름. 목록은 공용(NexaFormat.fontOptions - 시트와 같은 것)
  //   역할 키는 공용(NexaFormat.FONT_ROLES - body · heading · mono)으로 보이고, 문서에는 전처럼 title 로 적는다(fontOut - 저장 형식 그대로) · 읽을 때 title → heading(NexaFormat.roleIn)
  const FT = { tokens: null, catalog: [] }, FONT_ROLES = NexaFormat.FONT_ROLES;
  const fontOut = (v) => (v === "heading" ? "title" : v);
  function fillFontSel(cur) {
    const sel = $("#selFont"); if (!sel) return;
    const v = NexaFormat.roleIn(cur || "");
    sel.innerHTML = NexaFormat.fontHtml({ inner: true, first: "글꼴", names: NexaFormat.fontNames(FT.tokens, FT.catalog, v, FONT_ROLES), base: FONTS.body });
    sel.value = v;
  }
  // 글꼴 값 → CSS: 역할(body · title · heading · mono …)은 세트의 스택, 글꼴 이름은 따옴표로 감싸고 뒤에 본문 스택(그 글꼴이 없으면 본문 글꼴로 - 시트와 같은 규칙)
  /** 색 창의 테마 색 묶음(어댑터) - 페이지 별칭(accent · ink · muted) + 템플릿 tokens.json 의 묶음(groups - 슬라이드와 같은 것) 중 색 값으로 풀리는 토큰만. 값은 토큰 이름으로 적힌다(ctx.color · export_docx 가 푼다) */
  function colorGroups() {
    const g = { "테마 색": ["accent", "ink", "muted"] }, tg = FT.tokens && FT.tokens.groups;
    if (tg && typeof tg === "object") for (const [n, names] of Object.entries(tg)) { const ok = (Array.isArray(names) ? names : []).filter((x) => /^#[0-9a-f]{6}$/i.test(COLORS[x] || "")); if (ok.length && !g[n]) g[n] = ok; }
    return g;
  }
  const ctx = { color: (c) => COLORS[c] || c, font: (f) => FONTS[f] || (f && !String(f).includes(",") ? NexaFormat.fontFamily(f, FONTS.body) : f), asset: (src) => (/^(https?:|data:|\/)/.test(src) ? src : `${BASE}/${src}`), field: (r) => P.fieldValue(S.deck, r) };
  const deckJson = () => JSON.stringify(S.deck);
  const blocks = () => S.deck.blocks;
  // 서식 있는 복사(0.25.202) - 고른 블록 → Word·웹에 붙일 HTML(제목 · 목록 · 서식 · 표 · 그림 - 그림은 이 서버의 절대 주소) + 글. 이 편집기끼리는 블록 그대로(nexa-rich.js)
  const absUrl = (u) => { try { return new URL(u, location.href).href; } catch (e) { return u; } };
  const richOpts = () => ({ asset: (s) => absUrl(ctx.asset(s)), color: ctx.color, font: ctx.font, base: NexaClip.baseUrl(BASE), bodyMm: S.deck ? P.pageBox(S.deck).cw : 0, text: { font: "body", size: 9.75 } });  // bodyMm = 표 열 너비를 pt 로 · text = 화면의 본문 글꼴 · 크기(#paper 13px = 9.75pt - 표 칸에 직접 적는다)
  const richCopy = (part) => (window.NexaRich ? { html: NexaRich.toHtml(part, richOpts()), plain: NexaRich.toPlain(part, { tsv: true }) } : null);  // 표 = 칸 범위 복사(cellText · gridTsv)와 같은 TSV(PG-170 - 칸 안 문단 = 줄바꿈 · 따옴표로 감싼 칸)
  /** 본문 범위 복사(F4) - richCopy 에 더해 공용 클립보드 길(nexa-clip.js)을 탄다:
   *  그림만 고른 범위 = 그림(PNG - NexaClip.picPng)도 같이 · 표 하나만 고른 범위 = 칸 범위 복사와 같은 PowerPoint 표 형식(표식 + nativeSend) · 그림(표 모형 draw).
   *  섞인 범위는 HTML 그대로(PowerPoint 도 HTML 을 읽는다 - 섞인 범위의 고유 형식은 만들지 않는다) */
  function bodyCopy(part, cut) {
    const r = richCopy(part); if (!r || !r.html || !window.NexaClip) return r;
    const C = NexaClip, filled = part.filter((b) => !(b.type === "p" && !(b.runs || []).some((x) => x.img || String(x.t || "").trim())));  // 빈 문단은 세지 않는다
    const pics = filled.every((b) => b.type === "image" || (b.type === "p" && (b.runs || []).every((x) => x.img || !String(x.t || "").trim())))
      ? filled.flatMap((b) => (b.type === "image" ? [b.src] : (b.runs || []).filter((x) => x.img).map((x) => x.img.src))).filter(Boolean) : [];
    if (pics.length) { if (C.writeWithPng && C.picPng) C.writeWithPng({ html: r.html, plain: r.plain, make: () => C.picPng(pics.map((s) => absUrl(ctx.asset(s)))) }); return r; }
    const tb = filled.length === 1 && filled[0].type === "table" ? blockAt(filled[0].id) : null;
    if (!tb || !C.markHtml) return r;
    const ids = (tb.rows || []).flatMap((row) => (row.cells || []).map((c) => c.id));
    const item = (() => { try { return rangeTable(tb, ids); } catch (err) { return null; } })(); if (!item) return r;
    const mk = C.markHtml(r.html);
    const native = () => { if (mk.id && C.nativeSend) C.nativeSend({ base: BASE, deck: S.id, marker: mk.id, els: [C.tableObj(item)] }); };
    if (!cut) setTimeout(native, 0);
    if (!cut && item.rows.length * item.rows[0].length > 3000 && C.bigNote) C.bigNote("pic");  // 상한 때문에 그림이 빠졌다 - 한 번 알린다(F25)
    if (C.writeWithPng && item.rows.length * item.rows[0].length <= 3000) C.writeWithPng({ html: mk.html, plain: r.plain, after: cut ? null : native, make: () => C.draw([item]) });
    return { ...r, html: mk.html };
  }
  let idSeq = 0;
  function newId() { const used = new Set(blocks().map((b) => b.id)); let id; do { id = "b" + Date.now().toString(36).slice(-4) + (idSeq++).toString(36); } while (used.has(id)); return id; }

  // ---------------------------------------------------------------- 실행 취소·저장
  // 기록·되돌리기·봉인은 공용(nexa-doc.js 의 history · 세 편집기가 같은 기준). 여기는 페이지 고유: 선택을 같이 적는다 · 이어 치는 글(1.2초 안)은 한 묶음 · 되돌린 뒤 쪽 나눔과 선택
  const TYPING = (w) => w === "type" || w === "ime";
  const HIST = NexaDoc.history({
    state: S, json: () => deckJson(), max: 200, selection: () => histSel(), onKept: (n) => toast(`그 뒤 다른 창·AI 가 고친 ${n}곳은 되돌리지 않았습니다(밖의 변경은 변경 탭에서 되돌립니다)`, 4000),
    join: (why, lastWhy, dt) => TYPING(why) && TYPING(lastWhy) && dt < 1200 && histAt === histWas,  // 같은 자리에서 이어 칠 때만 한 묶음(다른 칸 · 글상자로 옮겨 치면 끊는다)
    apply: (deck, sel) => { S.deck = deck; cur = ed; S.pick = null; S.cell = null; S.boxId = null; histAt = histWas = "?"; layout(); const far = sel && sel.k ? sel : null; ed.refresh(far ? undefined : sel); afterChange(true); if (far) histFocus(far); },
  });
  /** 기록에 같이 적는 '글을 치던 자리' - 본문이면 본문의 선택, 표 칸 · 글상자 안이면 {k: "cell" | "box", id, s: 그 안의 선택}.
   *  (전에는 본문의 선택만 적어, 칸 · 글상자 안에서 되돌리면 다시 그려진 뒤 초점이 빠져 이어 친 글자가 버려졌다) */
  function histSel() {
    if (!ed) return null;
    if (cur && cur !== ed && cur.selection) {
      const k = S.cell && cellEds.get(S.cell.cid); if (k && k.ce === cur) return { k: "cell", id: S.cell.cid, s: cur.selection() };
      const el = S.boxId && objEls.get(S.boxId); if (el && el._ce === cur) return { k: "box", id: S.boxId, s: cur.selection() };
    }
    return ed.selection();
  }
  /** 되돌린 뒤 그 칸 · 글상자의 (새로 그려진) 편집기에 초점과 캐럿을 돌려준다 - 그 판에 그 칸 · 개체가 없으면 아무것도 하지 않는다 */
  function histFocus(w) {
    let ce = null, host = null;
    if (w.k === "cell") { const k = cellEds.get(w.id); if (k && k.host.isConnected) { ce = k.ce; host = k.host; S.cell = { tid: k.tid, cid: w.id }; } }
    else {
      try { drawObjects(); } catch (e) { /* 쪽 나눔 뒤에 다시 그려진다 */ }  // 개체는 쪽 나눔 뒤(비동기)에 다시 그려진다 - 초점을 주려면 지금 요소가 있어야 한다
      const el = objEls.get(w.id), body = el && el.isConnected ? el.querySelector(".pg-obj-body") : null; if (body && el._ce) { ce = el._ce; host = body; S.boxId = w.id; }
    }
    if (!ce) return;
    host.focus(); cur = ce;
    if (w.s && w.s.a) ce.select(w.s.a, w.s.f || w.s.a);
    const sl = getSelection();
    if (!sl.rangeCount || !host.contains(sl.anchorNode)) { const rg = document.createRange(); rg.selectNodeContents(host); rg.collapse(false); sl.removeAllRanges(); sl.addRange(rg); }  // 그 자리가 그 판에 없으면 끝으로
  }
  /** 바꾸기 직전의 문서를 기록한다 - 이어서 치는 글(같은 이유, 1.2초 안)은 한 묶음으로 */
  function snapshot(why) { histWas = histAt; histAt = histPlace(); HIST.push(why); }
  /** 지금 글을 치는 자리의 이름 - 본문 "" · 칸 "c:칸 id" · 글상자 "b:개체 id" (이어 치는 글을 한 묶음으로 볼지 정할 때 쓴다) */
  let histAt = "", histWas = "";
  function histPlace() {
    if (!cur || cur === ed) return "";
    const k = S.cell && cellEds.get(S.cell.cid); if (k && k.ce === cur) return "c:" + S.cell.cid;
    const el = S.boxId && objEls.get(S.boxId); if (el && el._ce === cur) return "b:" + S.boxId;
    return "";
  }
  /** 남의 변경을 받기 직전 - 되돌릴 때 내 편집만 거꾸로 얹게 기록을 봉인한다(다시 실행 기록은 비운다) */
  function sealUndo(now) { HIST.seal(now); }
  // 되돌린 뒤에도 개체가 골라져 있으면 초점을 본문에서 뺀다 - 고른 표시는 남는데 초점이 본문 글로 돌아가 개체 키(순서 · Delete · 화살표 · Ctrl+D)가 듣지 않았다
  const objKeys = () => { const a = document.activeElement; if (OBJ && OBJ.selection().length && a && a !== document.body && a.closest && a.closest("#ed") && a.blur) a.blur(); };
  const undo = () => { HIST.undo(); objKeys(); setTimeout(objKeys, 0); }, redo = () => { HIST.redo(); objKeys(); setTimeout(objKeys, 0); };
  // 걸린 시간(PG-102 긴 문서 성능 - 시험·콘솔에서 window.NexaPagePerf 로 본다): change = afterChange 의 동기 부분 · flow = 쪽 나눔(모든 pass) · draw = 그 뒤 쪽 틀·개체·각주 그리기(ms)
  const PERF = (window.NexaPagePerf = { change: 0, flow: 0, draw: 0, passes: 0, blocks: 0, changed: 0, runs: 0 });
  function afterChange(noMark) {
    const perfAt = performance.now();
    if (syncEndnotes() && ed) ed.redraw();  // 미주 묶음을 같은 변경 안에서 맞춘다(실행 취소 기록을 따로 남기지 않는다)
    S.dirty = deckJson() !== S.savedJson;
    setStatus(S.dirty ? "dirty" : "saved", S.dirty ? "저장 대기" : "저장됨");
    if (!noMark) queueMicrotask(decorateAll); else decorateAll();
    updTools(); scheduleSave(); sweepCells();
    PERF.change = performance.now() - perfAt;
  }
  /** 화면에서 빠진 칸(행 · 열 · 표를 지웠거나 칸을 합쳐 없어진 칸)의 편집기를 정리한다 - 다시 그리기가 끝난 뒤에 본다 */
  let cellSweepT = 0;
  function sweepCells() {
    clearTimeout(cellSweepT);
    cellSweepT = setTimeout(() => {
      // 지금 편집 중인 편집기(cur)는 건드리지 않고 표에도 남긴다 - 빼 버리면 뒤에 아무도 정리하지 못한다(다음 정리 때 다시 본다)
      for (const [id, k] of [...cellEds]) if (!k.host.isConnected && k.ce !== cur) { if (k.ce.destroy) k.ce.destroy(); cellEds.delete(id); }
    }, 300);
  }
  // 자동 저장 - 상태기계는 공용(nexa-doc.js). 여기서는 페이지 고유: 합친 결과를 화면에 넣을 때 실행 취소 봉인·선택 되돌리기
  const SAVER = NexaDoc.saver({
    state: S, api, setStatus, banner, toast, id: () => S.id, json: () => deckJson(), delay: 700, onlyDirty: true, errorMs: 6000,
    // 병합 PUT(공용 기본과 같다) + save(force, {action, note}) 면 원장에 그 action 으로 남긴다(기록에서 되돌리기 = restore - 시트와 같다)
    // S.saveMeta - 상태에 두어, 저장 중이라 미뤄진 다음 저장도 그 action 으로 나간다(시트와 같다). 실패하면 되돌려 둔다
    send: async (body, force, extra) => {
      const meta = extra || S.saveMeta; S.saveMeta = null; extra = meta;
      const r = await api("PUT", `/api/deck/${encodeURIComponent(S.id)}?base=${encodeURIComponent(S.version || "")}${force ? "&force=1" : "&merge=1"}${extra && extra.action ? `&action=${encodeURIComponent(extra.action)}${extra.note ? "&note=" + encodeURIComponent(extra.note) : ""}` : ""}`, JSON.parse(body));
      if (!r.ok && meta && !S.saveMeta) S.saveMeta = meta;
      return r;
    },
    beforeMerged: (now) => { const sel = ed.selection(); sealUndo(now); return sel; },
    onMerged: (r, body, now, sel) => { cur = ed; layout(); ed.refresh(sel); sweepCells(); toast(NexaMerge.notice(r.data.conflicts).text, 3500); },
  });
  const scheduleSave = SAVER.schedule, save = SAVER.save;
  const stopSave = SAVER.cancel;

  // ---------------------------------------------------------------- 그리기
  /** 종이 치수(mm) - 쪽 나눔(어느 블록·줄·행이 어느 쪽인가)은 page-flow.js 가 그린 것을 재서 정하고, 정해지면 drawSheets 가 종이 장을 그린다 */
  function layout() {
    const box = P.pageBox(S.deck), paper = $("#paper");
    paper.style.width = box.w + "mm"; paper.style.padding = `${box.t}mm ${box.r}mm ${box.b}mm ${box.l}mm`;
    S.box = box; S.sheetKey = ""; drawSheets(S.pages || 1); pageLines();
    // 브라우저 인쇄(PDF 로 저장)도 같은 용지·여백으로 - 종이의 안쪽 여백은 인쇄 때 빼고 @page 여백이 대신한다
    let st = document.getElementById("pg-print"); if (!st) { st = document.createElement("style"); st.id = "pg-print"; document.head.appendChild(st); }
    // 머리말·꼬리말·쪽 번호는 @page 의 여백 상자로(Chrome 131+) - 한 줄 글과 정렬만 옮긴다. 아래 여백은 1mm 덜어 쪽 끝 줄이 반올림으로 넘치지 않게 한다
    const page = S.deck.page || {}, num = page.number || {}, q = (t) => `"${String(t).replace(/[\\"]/g, "\\$&").replace(/\n/g, " ")}"`;
    // 쪽 번호 꼴(counter 모양 · - 1 -) · 자리 표시 {page} {pages} {date} {title} → content 조각 · 첫 쪽(:first) · 짝수 쪽(:left)은 여섯 상자를 다 적는다(기본 것이 새어 들지 않게 - 빈 상자 = none)
    const cnt = `counter(page, ${{ lowerRoman: "lower-roman", upperRoman: "upper-roman", lowerLetter: "lower-alpha", upperLetter: "upper-alpha" }[num.fmt] || "decimal"})`, pageC = num.fmt === "dash" ? `"- " ${cnt} " -"` : cnt;
    const css = (t) => String(t).split(/(\{(?:page|pages|date|title)\})/).filter(Boolean).map((s) => (s === "{page}" ? pageC : s === "{pages}" ? "counter(pages)" : s === "{date}" ? q(hfToday()) : s === "{title}" ? q(S.deck.title || "") : q(s))).join(" ");
    const rules = (src, withNum, all) => {
      const out = [];
      for (const part of ["header", "footer"]) for (const al of ["left", "center", "right"]) {
        const c = [], t = hfText(part, src);
        if (t && hfAlign(part, src) === al) c.push(css(t));
        if (withNum && num.show && String(num.pos || "footer-center") === `${part}-${al}`) c.push(num.total ? `${pageC} " / " counter(pages)` : pageC);
        if (c.length || all) out.push(`@${part === "header" ? "top" : "bottom"}-${al} { content: ${c.length ? c.join(' " " ') : "none"}; font-size: 9pt; color: #8a857d; }`);
      }
      return out.join(" ");
    };
    st.textContent = `@page { size: ${box.w}mm ${box.h}mm; margin: ${box.t}mm ${box.r}mm ${Math.max(0, box.b - 1)}mm ${box.l}mm; ${rules(page, true, false)} }`
      + (page.even ? ` @page :left { ${rules(page.even, true, true)} }` : "") + (page.first ? ` @page :first { ${rules(page.first, !!page.first.number, true)} }` : "");
  }
  /** 종이 장 n 개와 덮개(여백 가림 · 쪽 틈 · 머리말·꼬리말·쪽 번호)를 그린다 - 쪽 수·쪽 설정이 같으면 다시 그리지 않는다.
   *  첫 쪽의 머리말·꼬리말은 id pgHeader · pgFooter(쪽 설정 확인용) */
  function drawSheets(n) {
    const box = S.box, page = S.deck.page || {}, num = page.number || {}, gap = flow ? flow.gap : 24;
    const key = JSON.stringify([n, box, page.header, page.footer, page.first, page.even, num, gap, S.deck.title, page.bg, page.border]);
    S.pages = n; $("#paper").style.minHeight = `calc(${n * box.h}mm + ${(n - 1) * gap}px)`;
    if (/^#[0-9a-f]{6}$/i.test(page.bg || "")) $("#paper").style.setProperty("--paper", page.bg); else $("#paper").style.removeProperty("--paper");  // 쪽 배경색 - 종이 장 · 여백 가림막이 같이 쓴다
    if (key === S.sheetKey) return; S.sheetKey = key;
    const sheets = $("#sheets"), covers = $("#covers"); sheets.replaceChildren(); covers.replaceChildren();
    for (let k = 0; k < n; k++) {
      const top = `calc(${k * box.h}mm + ${k * gap}px)`;
      const sh = document.createElement("div"); sh.className = "pg-sheet"; sh.style.top = top; sh.style.height = box.h + "mm"; sh.dataset.n = k + 1; sheets.appendChild(sh);
      const pb = document.createElement("div"); pb.className = "pg-pagebox"; pb.style.top = top; pb.style.height = box.h + "mm";
      for (const [cls, h] of [["t", box.t], ["b", box.b]]) { const m = document.createElement("div"); m.className = "pg-mask " + cls; m.style.height = h + "mm"; m.style[cls === "t" ? "top" : "bottom"] = "0"; pb.appendChild(m); }
      if (k < n - 1) { const bt = document.createElement("div"); bt.className = "pg-between"; bt.style.height = gap + "px"; pb.appendChild(bt); }
      const bd = P.pageBorderCss(S.deck); if (bd) { const d = document.createElement("div"); d.className = "pg-pgborder"; Object.assign(d.style, bd); pb.appendChild(d); }  // 쪽 테두리(Word 충실도 3-3)
      for (const part of ["header", "footer"]) {
        const el = document.createElement("div"); el.className = "pg-hf"; if (k === 0) el.id = part === "header" ? "pgHeader" : "pgFooter";
        el.style.padding = `0 ${box.r}mm 0 ${box.l}mm`;
        if (part === "header") el.style.top = Math.max(2, box.t / 2 - 2) + "mm"; else el.style.bottom = Math.max(2, box.b / 2 - 2) + "mm";
        // 첫 쪽(page.first) · 짝수 쪽(page.even) 머리말·꼬리말 - 있으면 그 쪽에는 그 갈래를(첫 쪽이 짝수 갈래보다 먼저 · Word 와 같다). 자리 표시는 그 쪽 값으로
        const vr = k === 0 && page.first ? page.first : page.even && k % 2 === 1 ? page.even : null, src = vr || page;
        el.dataset.hf = vr ? (vr === page.first ? "first" : "even") : "default";
        P.renderInto(el, S.deck, hfFill(((src[part] || {}).blocks) || [], k, n), ctx);
        if (num.show && String(num.pos || "footer-center").startsWith(part) && !(vr && vr === page.first && !page.first.number)) {
          const d = document.createElement("div"); d.className = "pg-p pg-num"; d.style.textAlign = String(num.pos || "footer-center").split("-")[1] || "center";
          d.textContent = num.total ? `${pageLabel(k)} / ${n}` : pageLabel(k); d.title = "쪽 번호"; el.appendChild(d);
        }
        pb.appendChild(el);
      }
      covers.appendChild(pb);
    }
  }
  // src = 머리말·꼬리말을 가진 것(기본 = 쪽 설정 · 첫 쪽 page.first · 짝수 쪽 page.even)
  const hfText = (part, src) => ((((src || S.deck.page || {})[part]) || {}).blocks || []).map((b) => T.stripObj(T.text(b.runs || []))).join(" ");  // 글자처럼 놓인 그림(U+FFFC)은 한 줄 글에 넣지 않는다
  const hfAlign = (part, src) => (((((src || S.deck.page || {})[part]) || {}).blocks || [])[0] || {}).align || "left";
  /** 쪽 번호 글(k = 0 부터의 쪽 순번) - 시작 번호(number.start) · 꼴(number.fmt - page_doc.page_label 과 같다) */
  const pageLabel = (k) => { const num = (S.deck.page || {}).number || {}; return P.pageLabel((Number.isInteger(num.start) ? num.start : 1) + k, num.fmt); };
  const hfToday = () => { const d = new Date(), p = (x) => String(x).padStart(2, "0"); return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}`; };
  /** 머리말 글의 자리 표시 {page} {pages} {date} {title} 를 그 쪽 값으로 바꾼 사본(모형은 그대로 - Word 로는 필드로 나간다) */
  const hfFill = (blocks, k, n) => blocks.map((b) => (Array.isArray(b.runs) && b.runs.some((r) => /\{(?:page|pages|date|title)\}/.test(r.t || ""))
    ? { ...b, runs: b.runs.map((r) => ({ ...r, t: String(r.t || "").replace(/\{page\}/g, pageLabel(k)).replace(/\{pages\}/g, String(n)).replace(/\{date\}/g, hfToday()).replace(/\{title\}/g, S.deck.title || "") })) } : b));
  /** 쪽 설정 대화 상자 - 용지·방향·여백(mm)·머리말·꼬리말(한 줄 글 + 정렬)·쪽 번호 */
  // 단 너비(columns.widths - PG-101) - 미리 정한 비율과 직접 입력. 비율은 단 수만큼의 양수 · 어느 단도 15% 보다 좁지 않게(page_doc 검사와 같다)
  const COLW_PRESETS = { 2: [[2, 1], [1, 2]], 3: [[2, 1, 1], [1, 1, 2], [1, 2, 1]], 4: [[2, 1, 1, 1], [1, 1, 1, 2]] };
  /** "2, 1" · "2:1" → [2, 1] | 오류 글. 모두 같으면 null(같은 너비) */
  function parseColW(text, n) {
    const a = String(text || "").split(/[,:\s]+/).filter(Boolean).map(Number);
    if (a.length !== n || a.some((x) => !isFinite(x) || x <= 0 || x > 1000)) return `단 너비 비율은 단 수(${n}개)만큼 양수를 쉼표로 나눠 적습니다 (예: ${n === 2 ? "2, 1" : n === 3 ? "2, 1, 1" : "2, 1, 1, 1"})`;
    if (Math.min(...a) / a.reduce((x, y) => x + y, 0) < 0.15 - 1e-9) return "어느 단도 15% 보다 좁을 수 없습니다";
    return a.every((x) => x === a[0]) ? null : a;
  }
  /** 단 설정에 너비 비율을 넣거나 뺀다(null = 같은 너비) */
  const withColW = (c, w) => { const x = { ...c }; if (w && x.count > 1) x.widths = w; else delete x.widths; return x; };
  const colWLabel = (c) => { const w = P.colRatio(c); return w ? w.join(":") : ""; };
  function pageSetup() {
    const page = S.deck.page || {}, m = { t: 25, r: 20, b: 25, l: 20, ...(page.margin || {}) }, num = page.number || {};
    const size = typeof page.size === "string" ? page.size : "A4";
    const opt = (list, cur) => list.map(([v, t]) => `<option value="${v}" ${v === cur ? "selected" : ""}>${t}</option>`).join("");
    const aligns = [["left", "왼쪽"], ["center", "가운데"], ["right", "오른쪽"]];
    const back = document.createElement("div"); back.className = "dlg-back";
    back.innerHTML = `<div class="dlg" role="dialog" aria-label="쪽 설정"><h3>쪽 설정</h3><div class="grid">
      <label>용지</label><select id="psSize">${opt(Object.keys(P.SIZES).map((k) => [k, `${k} (${P.SIZES[k][0]} × ${P.SIZES[k][1]} mm)`]), size)}</select>
      <label>방향</label><select id="psOrient">${opt([["portrait", "세로"], ["landscape", "가로"]], page.orient || "portrait")}</select>
      <label>여백 (mm)</label><div class="margins">${[["t", "위"], ["b", "아래"], ["l", "왼쪽"], ["r", "오른쪽"]].map(([k, t]) => `<div><label>${t}</label><input type="number" id="psM${k}" min="0" max="150" step="1" value="${m[k]}"></div>`).join("")}</div>
      <label>머리말</label><div style="display:flex;gap:6px"><input type="text" id="psHeader" maxlength="200"><select id="psHeaderAlign" style="width:96px">${opt(aligns, hfAlign("header"))}</select></div>
      <label>꼬리말</label><div style="display:flex;gap:6px"><input type="text" id="psFooter" maxlength="200"><select id="psFooterAlign" style="width:96px">${opt(aligns, hfAlign("footer"))}</select></div>
      <label>단</label><select id="psCols">${opt([["1", "1단"], ["2", "2단"], ["3", "3단"], ["4", "4단"]], String((page.columns || {}).count || 1))}</select>
      <label>단 너비</label><div style="display:flex;gap:6px"><select id="psColW"></select><input type="text" id="psColWc" placeholder="비율 - 쉼표로" style="width:120px" title="단마다 너비 비율 - 단 수만큼 쉼표로(예: 2, 1)"></div>
      <label>쪽 번호</label><select id="psNum">${opt([["", "없음"], ["footer-center", "아래 가운데"], ["footer-right", "아래 오른쪽"], ["footer-left", "아래 왼쪽"], ["header-right", "위 오른쪽"], ["header-center", "위 가운데"]], num.show ? num.pos || "footer-center" : "")}</select>
      <label>번호 꼴</label><div style="display:flex;gap:6px;align-items:center"><select id="psNumFmt" style="width:96px">${opt([["", "1"], ["lowerRoman", "i"], ["upperRoman", "I"], ["lowerLetter", "a"], ["upperLetter", "A"], ["dash", "- 1 -"]], num.fmt || "")}</select>
        <span>시작</span><input type="number" id="psNumStart" min="0" max="9999" step="1" style="width:64px" value="${Number.isInteger(num.start) ? num.start : ""}" placeholder="1"><label><input type="checkbox" id="psNumTotal" ${num.total ? "checked" : ""}> n / N</label></div>
      <label>첫 쪽</label><div style="display:flex;gap:10px"><label><input type="checkbox" id="psFirst" ${page.first ? "checked" : ""}> 첫 쪽만 다르게</label><label><input type="checkbox" id="psFirstNum" ${page.first && page.first.number ? "checked" : ""}> 첫 쪽에도 쪽 번호</label></div>
      <label>첫 쪽 머리말</label><div style="display:flex;gap:6px"><input type="text" id="psFHeader" maxlength="200" placeholder="비우면 첫 쪽 머리말 없음"><select id="psFHeaderAlign" style="width:96px">${opt(aligns, hfAlign("header", page.first || {}))}</select></div>
      <label>첫 쪽 꼬리말</label><div style="display:flex;gap:6px"><input type="text" id="psFFooter" maxlength="200"><select id="psFFooterAlign" style="width:96px">${opt(aligns, hfAlign("footer", page.first || {}))}</select></div>
      <label>짝수 쪽</label><div><label><input type="checkbox" id="psEven" ${page.even ? "checked" : ""}> 홀수 · 짝수 쪽 다르게</label></div>
      <label>쪽 배경색</label><div style="display:flex;gap:6px"><input type="text" id="psBg" placeholder="없음 (흰색)" value="${esc(page.bg || "")}" style="flex:1"><button class="btn" id="psBgPick" type="button">색…</button></div>
      <label>쪽 테두리</label><div style="display:flex;gap:6px;align-items:center"><select id="psBd" style="width:96px">${opt([["", "없음"], ["single", "실선"], ["double", "이중선"], ["dot", "점선"], ["dash", "파선"]], page.border ? page.border.dash || "single" : "")}</select>
        <input type="number" id="psBdW" min="0.25" max="6" step="0.25" style="width:64px" title="굵기 (pt)" value="${page.border ? page.border.w : 0.75}"><span>pt</span><input type="text" id="psBdC" style="width:84px" title="색 #RRGGBB" value="${esc(page.border ? page.border.c : "#000000")}"><button class="btn" id="psBdPick" type="button">색…</button></div>
      <label>줄 번호</label><div style="display:flex;gap:6px;align-items:center"><select id="psLn" style="width:110px">${opt([["", "없음"], ["1", "매 줄"], ["5", "5줄마다"], ["10", "10줄마다"]], page.lineNum ? String(page.lineNum.by) : "")}</select>
        <select id="psLnR" style="width:120px">${opt([["", "쪽마다 다시"], ["section", "구역마다 다시"], ["continuous", "이어서"]], (page.lineNum || {}).restart || "")}</select><span class="hint" title="줄 번호는 화면에 그리지 않고 Word 로 내보냅니다">Word 에서 보임</span></div>
      <label>짝수 쪽 머리말</label><div style="display:flex;gap:6px"><input type="text" id="psEHeader" maxlength="200"><select id="psEHeaderAlign" style="width:96px">${opt(aligns, hfAlign("header", page.even || {}))}</select></div>
      <label>짝수 쪽 꼬리말</label><div style="display:flex;gap:6px"><input type="text" id="psEFooter" maxlength="200"><select id="psEFooterAlign" style="width:96px">${opt(aligns, hfAlign("footer", page.even || {}))}</select></div>
      <div class="full hint" style="grid-column:1/-1">머리말 · 꼬리말 글의 자리 표시: {page} 쪽 번호 · {pages} 전체 쪽 수 · {date} 날짜 · {title} 문서 제목 (Word 로는 필드로 나갑니다)</div>
      </div><div class="err" id="psErr"></div><div class="foot"><button class="btn" id="psCancel">취소</button><button class="btn primary" id="psOk">적용</button></div></div>`;
    document.body.appendChild(back);
    const q = (s) => back.querySelector(s);
    q("#psHeader").value = hfText("header"); q("#psFooter").value = hfText("footer");
    q("#psFHeader").value = hfText("header", page.first || {}); q("#psFFooter").value = hfText("footer", page.first || {});
    q("#psEHeader").value = hfText("header", page.even || {}); q("#psEFooter").value = hfText("footer", page.even || {});
    const varOn = () => { for (const [cb, ids] of [["#psFirst", ["#psFHeader", "#psFHeaderAlign", "#psFFooter", "#psFFooterAlign", "#psFirstNum"]], ["#psEven", ["#psEHeader", "#psEHeaderAlign", "#psEFooter", "#psEFooterAlign"]]]) for (const x of ids) q(x).disabled = !q(cb).checked; };
    q("#psFirst").onchange = varOn; q("#psEven").onchange = varOn; varOn();
    for (const [btn, inp] of [["#psBgPick", "#psBg"], ["#psBdPick", "#psBdC"]]) q(btn).onclick = () => NexaColor.open(q(btn), { value: q(inp).value, color: (c) => ctx.color(c), noneLabel: btn === "#psBgPick" ? "없음 (흰색)" : "검정", onPick: (c) => { const v = c && /^#[0-9a-f]{6}$/i.test(ctx.color(c) || "") ? ctx.color(c) : c && /^#[0-9a-f]{6}$/i.test(c) ? c : ""; q(inp).value = v || (btn === "#psBdPick" ? "#000000" : ""); } });
    const colW = (n, cur) => {  // 단 수에 맞춰 단 너비 목록을 다시 채운다 - cur = 지금 비율(없으면 같게)
      const sel = q("#psColW"), inp = q("#psColWc"), list = [["", "같게"], ...(COLW_PRESETS[n] || []).map((w) => [w.join(","), w.join(":")]), ["custom", "비율 직접 입력"]];
      const k = cur ? (list.some(([v]) => v === cur.join(",")) ? cur.join(",") : "custom") : "";
      sel.innerHTML = opt(list, k); sel.disabled = n < 2; inp.value = cur && k === "custom" ? cur.join(", ") : "";
      inp.style.display = k === "custom" && n > 1 ? "" : "none";
    };
    colW((page.columns || {}).count || 1, P.colRatio(page.columns || {}));
    q("#psCols").onchange = () => colW(+q("#psCols").value, null);
    q("#psColW").onchange = () => { const c = q("#psColW").value === "custom"; q("#psColWc").style.display = c ? "" : "none"; if (c) q("#psColWc").focus(); };
    const close = () => { back.remove(); document.removeEventListener("keydown", onEsc, true); ed.focus(); };
    function onEsc(e) { if (e.key === "Escape") { e.stopPropagation(); close(); } }
    document.addEventListener("keydown", onEsc, true);
    back.addEventListener("mousedown", (e) => { if (e.target === back) close(); });
    q("#psCancel").onclick = close;
    q("#psOk").onclick = () => {
      const mg = {}; for (const k of "tblr") { const v = Number(q("#psM" + k).value); if (!Number.isFinite(v) || v < 0 || v > 150) { q("#psErr").textContent = "여백은 0~150 mm 로 적어 주세요"; return; } mg[k] = v; }
      const sz = P.SIZES[q("#psSize").value], land = q("#psOrient").value === "landscape", w = land ? sz[1] : sz[0], h = land ? sz[0] : sz[1];
      if (w - mg.l - mg.r < 30 || h - mg.t - mg.b < 30) { q("#psErr").textContent = "여백이 너무 커서 본문 자리가 없습니다"; return; }
      const part = (name, old, pre = "", src = null) => {  // 한 줄 글 - 글이 그대로면 있던 블록(서식 포함)을 두고 정렬만 바꾼다. pre = 입력 칸 이름 앞(첫 쪽 F · 짝수 쪽 E)
        const id0 = name === "header" ? "Header" : "Footer", text = q(`#ps${pre}${id0}`).value.trim(), align = q(`#ps${pre}${id0}Align`).value;
        if (!text) return { blocks: [] };
        const keep = (old.blocks || [])[0], same = keep && hfText(name, src || undefined) === text;
        const b = same ? { ...keep } : { id: (keep && keep.id) || `${pre ? (pre === "F" ? "first-" : "even-") : ""}${name}-1`, type: "p", runs: [{ t: text }] };
        if (align === "left") delete b.align; else b.align = align;
        return { blocks: [b] };
      };
      const nst = q("#psNumStart").value.trim(), nstart = nst === "" ? null : Number(nst);
      if (nstart !== null && !(Number.isInteger(nstart) && nstart >= 0 && nstart <= 9999)) { q("#psErr").textContent = "쪽 번호 시작은 0~9999 의 정수로 적어 주세요"; return; }
      const numX = { ...(q("#psNumFmt").value ? { fmt: q("#psNumFmt").value } : {}), ...(nstart !== null && nstart !== 1 ? { start: nstart } : {}), ...(q("#psNumTotal").checked ? { total: true } : {}) };  // 쪽 번호 꼴 · 시작 · n / N(있을 때만)
      const next = { ...page, size: q("#psSize").value, orient: q("#psOrient").value, margin: mg, header: part("header", page.header || {}), footer: part("footer", page.footer || {}),
        number: q("#psNum").value ? { show: true, pos: q("#psNum").value, ...numX } : { show: false, pos: num.pos || "footer-center", ...numX } };
      // 첫 쪽 · 짝수 쪽 머리말 갈래(DOCX 충실도 11) - 끄면 first = null(page_doc 기본값과 같다) · even 은 뺀다
      if (q("#psFirst").checked) next.first = { header: part("header", (page.first || {}).header || {}, "F", page.first || {}), footer: part("footer", (page.first || {}).footer || {}, "F", page.first || {}), ...(q("#psFirstNum").checked ? { number: true } : {}) };
      else if (page.first) next.first = null;
      if (q("#psEven").checked) next.even = { header: part("header", (page.even || {}).header || {}, "E", page.even || {}), footer: part("footer", (page.even || {}).footer || {}, "E", page.even || {}) };
      else delete next.even;
      const nc = +q("#psCols").value, wv = q("#psColW").value, cw = nc < 2 || !wv ? null : parseColW(wv === "custom" ? q("#psColWc").value : wv, nc);
      if (typeof cw === "string") { q("#psErr").textContent = cw; return; }
      if (nc > 1) next.columns = withColW({ count: nc, gap: (page.columns || {}).gap === undefined ? 8 : page.columns.gap, ...((page.columns || {}).line ? { line: true } : {}) }, cw); else delete next.columns;
      // 쪽 배경 · 테두리 · 줄 번호(Word 충실도 3-3) - 있을 때만 적는다
      const bg = q("#psBg").value.trim(); if (bg && !/^#[0-9a-f]{6}$/i.test(bg)) { q("#psErr").textContent = "쪽 배경색은 #RRGGBB 로 적어 주세요"; return; }
      if (bg && bg.toLowerCase() !== "#ffffff") next.bg = bg.toLowerCase(); else delete next.bg;
      if (q("#psBd").value) {
        const bw = Number(q("#psBdW").value), bc = q("#psBdC").value.trim();
        if (!(bw >= 0.25 && bw <= 6) || !/^#[0-9a-f]{6}$/i.test(bc)) { q("#psErr").textContent = "쪽 테두리 굵기는 0.25~6 pt, 색은 #RRGGBB 로 적어 주세요"; return; }
        const old = page.border || {};
        next.border = { w: bw, c: bc.toLowerCase(), ...(q("#psBd").value !== "single" ? { dash: q("#psBd").value } : {}), space: old.space !== undefined ? old.space : 24, ...(old.from ? { from: old.from } : {}) };
      } else delete next.border;
      if (q("#psLn").value) { const old = page.lineNum || {}; next.lineNum = { ...old, by: +q("#psLn").value }; if (q("#psLnR").value) next.lineNum.restart = q("#psLnR").value; else delete next.lineNum.restart; } else delete next.lineNum;
      if (JSON.stringify(next) !== JSON.stringify(page)) { snapshot("format"); S.deck.page = next; layout(); afterChange(true); }
      close();
    };
    q("#psSize").focus();
  }
  /** 커서가 있는 문단(본문 · 표 칸 · 글 상자 · 머리말) - 문단 대화 상자가 지금 값을 읽는다 */
  function caretPara() {
    const e0 = cur || ed, st0 = e0.state ? e0.state() : null, id = st0 && st0.sel && st0.sel.f && st0.sel.f.id; if (!id) return null;
    const look = (bs) => { for (const b of bs || []) { if (!b) continue; if (b.id === id) return b; if (b.type === "table") for (const r of b.rows || []) for (const c of r.cells || []) { const x = look(c.blocks); if (x) return x; } } return null; };
    return look(S.deck.blocks) || (S.deck.objects || []).reduce((a, o) => a || look(o.blocks), null);
  }
  /** 문단 대화 상자(DOCX 충실도 6) - 정렬(배분 포함) · 왼쪽/오른쪽 들여쓰기(mm) · 첫 줄 들여쓰기/내어쓰기(mm 또는 글자) · 문단 앞/뒤 간격(pt) ·
   *  줄 간격(배수 · 고정 pt · 최소 pt) · 다음 문단과 함께 · 줄 나눔 금지. 고른 문단들에 한 번에 건다(빈 칸 = 스타일 그대로 - 필드를 뺀다). 도구줄 들여쓰기 단추(6mm)는 그대로 */
  const STYLE_MANAGE = "*manage";  // 스타일 목록의 '스타일 관리…' 항목 값(스타일 이름(ID_RE)과 겹치지 않는다)
  /** 도구줄 스타일 목록(#selStyle) - 문서 스타일에서 다시 채운다(스타일 창에서 만들거나 지운 뒤) */
  function fillStyleSel() {
    const sel = $("#selStyle"); if (!sel) return; const v = sel.value;
    sel.replaceChildren(...Object.entries(S.deck.styles).map(([k, st]) => { const o = document.createElement("option"); o.value = k; o.textContent = st.name || k; return o; }));
    const m = document.createElement("option"); m.value = STYLE_MANAGE; m.textContent = "스타일 관리…"; sel.appendChild(m);  // 스타일 창(새 스타일 · 고치기 · 지우기)
    if (v && S.deck.styles[v]) sel.value = v;
  }
  /** 문서의 글 블록 전부(본문 · 표 칸 · 머리말 · 꼬리말 · 첫 쪽/짝수 쪽 · 개체 안) - fn(b) 가 돌려준 블록으로 바꾼다(그 자리에서) */
  function eachTextBlock(fn) {
    const walk = (bs) => (bs || []).map((b) => {
      if (!b) return b;
      if (b.type === "table") { for (const r of b.rows || []) for (const c of r.cells || []) c.blocks = walk(c.blocks); return b; }
      return T.isText(b) ? fn(b) : b;
    });
    S.deck.blocks = walk(S.deck.blocks);
    const pg = S.deck.page || {};
    for (const v of [pg, pg.first, pg.even]) if (v && typeof v === "object") for (const part of ["header", "footer"]) if (v[part] && Array.isArray(v[part].blocks)) v[part].blocks = walk(v[part].blocks);
    for (const o of S.deck.objects || []) if (Array.isArray(o.blocks)) o.blocks = walk(o.blocks);
  }
  /** 스타일을 고친 뒤 - 문단 요소의 스타일 CSS 를 모두 다시 입힌다(블록 객체가 그대로라 편집기가 다시 그리지 않는다) */
  const STYLE_CSS = ["fontFamily", "fontSize", "fontWeight", "fontStyle", "color", "lineHeight", "marginTop", "marginBottom", "textAlign", "textAlignLast", "paddingLeft", "paddingRight", "backgroundColor", "paddingTop", "paddingBottom", "textIndent"];
  function restyleAll() {
    const by = new Map(); eachTextBlock((b) => { by.set(b.id, b); return b; });
    for (const el of $$("#ed .pg-p[data-id]")) { const b = by.get(el.dataset.id); if (!b) continue; for (const k of STYLE_CSS) el.style[k] = ""; P.decorate(el, b, S.deck, ctx, el.dataset.marker); }
  }
  // ---------------------------------------------------------------- 스타일 창(Word 충실도 3-2) - 목록 · 새 스타일(지금 문단 서식에서) · 고치기 · 이름 바꾸기 · 지우기.
  //   스타일을 고치면 그 스타일을 쓰는 문단이 모두 바뀐다(문단은 이름으로 참조 - 그리기가 styleOf 로 푼다). 빈 칸 = 기준 스타일 값을 물려받음
  const STYLE_FIXED = ["body", "h1", "h2", "h3", "h4", "h5", "h6", "title", "quote", "caption"];  // 기본 스타일 - 지우지 않는다(Word 내장 스타일과 짝)
  const STYLE_NUM = [["size", "크기 (pt)", 4, 200, 0.5], ["before", "앞 간격 (pt)", 0, 200, 1], ["after", "뒤 간격 (pt)", 0, 200, 1], ["line", "줄 간격 (배수)", 0.5, 10, 0.1], ["indent", "들여쓰기 (mm)", 0, 200, 0.5], ["first", "첫 줄 (mm)", 0, 100, 0.5]];
  function styleDialog(pick) {
    const e0 = cur || ed, sel0 = e0.selection ? e0.selection() : null, b0 = caretPara();
    let now = pick || (b0 && b0.style) || "body", dirty = false;
    const opt = (list, v) => list.map(([k, t]) => `<option value="${esc(k)}" ${k === v ? "selected" : ""}>${esc(t)}</option>`).join("");
    const back = document.createElement("div"); back.className = "dlg-back";
    back.innerHTML = `<div class="dlg" role="dialog" aria-label="스타일" style="width:min(680px, calc(100vw - 32px))"><h3>스타일</h3><div style="display:flex;gap:14px;align-items:flex-start">
      <div style="display:flex;flex-direction:column;gap:6px;width:180px"><select id="syList" size="14" style="width:100%"></select>
        <button class="btn" id="syNew" title="커서 문단의 서식(스타일 · 정렬 · 간격 · 들여쓰기 · 글자 굵게 · 기울임 · 색 · 크기 · 글꼴)으로 새 스타일을 만들고 그 문단에 적용합니다">새 스타일 (지금 문단에서)</button>
        <button class="btn" id="syDel">지우기</button></div>
      <div class="grid" style="flex:1"><label>이름</label><input type="text" id="syName" maxlength="40">
        <label>기준 스타일</label><select id="syBased"></select>
        <label>글꼴</label><select id="syFont"></select>
        <label>글자</label><div style="display:flex;gap:12px"><label><input type="checkbox" id="syBold"> 굵게</label><label><input type="checkbox" id="syItalic"> 기울임</label></div>
        <label>색</label><div style="display:flex;gap:6px"><input type="text" id="syColor" placeholder="물려받음" style="flex:1"><button class="btn" id="syColorPick" title="색 고르기">색…</button></div>
        <label>정렬</label><select id="syAlign">${opt([["", "물려받음"], ["left", "왼쪽"], ["center", "가운데"], ["right", "오른쪽"], ["justify", "양쪽"], ["distribute", "배분"]], "")}</select>
        ${STYLE_NUM.map(([k, t, lo, hi, step]) => `<label>${t}</label><input type="number" id="sy_${k}" min="${lo}" max="${hi}" step="${step}">`).join("")}
      </div></div><div class="err" id="syErr"></div>
      <div class="foot"><span id="syUse" style="margin-right:auto;color:var(--muted, #888);font-size:12px"></span><button class="btn" id="syClose">닫기</button><button class="btn primary" id="syOk">적용</button></div></div>`;
    document.body.appendChild(back);
    const q = (x) => back.querySelector(x), close = () => { back.remove(); document.removeEventListener("keydown", onEsc, true); if (sel0 && e0.select) { try { e0.focus(); e0.select(sel0.a, sel0.f); } catch (e) { /* 고르던 문단이 없어졌다 */ } } };
    function onEsc(e) { if (e.key === "Escape" && !document.querySelector(".menu")) { e.stopPropagation(); close(); } }
    document.addEventListener("keydown", onEsc, true);
    back.addEventListener("mousedown", (e) => { if (e.target === back) close(); });
    const uses = (k) => { let n = 0; eachTextBlock((b) => { if ((b.style || "body") === k) n++; return b; }); return n; };
    const chainHas = (k, target) => { const seen = new Set(); let c = k; while (c && S.deck.styles[c] && !seen.has(c)) { if (c === target) return true; seen.add(c); c = S.deck.styles[c].based; } return false; };
    function list() {
      q("#syList").innerHTML = opt(Object.entries(S.deck.styles).map(([k, st]) => [k, (st.name || k) + (STYLE_FIXED.includes(k) ? "" : " ✎")]), now);
    }
    function load() {
      const st = S.deck.styles[now] || {}, inh = st.based ? P.styleOf(S.deck, st.based) : {}, val = (x) => (typeof x === "number" ? String(x) : "");
      q("#syName").value = st.name || now;
      q("#syBased").innerHTML = now === "body" ? `<option value="">(없음 - 바탕 스타일)</option>` : opt(Object.keys(S.deck.styles).filter((k) => k !== now && !chainHas(k, now)).map((k) => [k, S.deck.styles[k].name || k]), st.based || "body");
      q("#syBased").disabled = now === "body";
      const f = q("#syFont"); f.innerHTML = NexaFormat.fontHtml({ inner: true, first: "물려받음", names: NexaFormat.fontNames(FT.tokens, FT.catalog, NexaFormat.roleIn(st.font || ""), FONT_ROLES), base: FONTS.body }); f.value = NexaFormat.roleIn(st.font || "");
      q("#syBold").checked = st.bold === undefined ? !!inh.bold : !!st.bold; q("#syItalic").checked = st.italic === undefined ? !!inh.italic : !!st.italic;
      q("#syColor").value = st.color || ""; q("#syColor").placeholder = inh.color ? "물려받음 (" + inh.color + ")" : "물려받음";
      q("#syAlign").value = st.align || "";
      for (const [k] of STYLE_NUM) { q("#sy_" + k).value = val(st[k]); q("#sy_" + k).placeholder = val(inh[k]) || "물려받음"; }
      q("#syDel").disabled = STYLE_FIXED.includes(now);
      q("#syUse").textContent = `이 스타일을 쓰는 문단 ${uses(now)}개`;
      q("#syErr").textContent = ""; dirty = false;
    }
    /** 칸 → 스타일 정의(빈 칸 = 물려받음 - 키를 뺀다). 틀리면 Error */
    function form() {
      const st = S.deck.styles[now] || {}, inh = st.based ? P.styleOf(S.deck, st.based) : {}, out = {};
      const name = q("#syName").value.trim(); if (!name) throw new Error("이름을 적어 주세요");
      out.name = name; if (now !== "body") out.based = q("#syBased").value || "body";
      for (const k of ["next"]) if (st[k] !== undefined) out[k] = st[k];
      const font = fontOut(q("#syFont").value); if (font) out.font = font;
      if (q("#syBold").checked !== !!inh.bold || st.bold !== undefined) out.bold = q("#syBold").checked;
      if (q("#syItalic").checked !== !!inh.italic || st.italic !== undefined) out.italic = q("#syItalic").checked;
      const c = q("#syColor").value.trim(); if (c) { if (!/^#[0-9a-f]{6}$/i.test(c) && !COLORS[c]) throw new Error("색은 #RRGGBB 나 테마 색 이름으로 적어 주세요"); out.color = c; }
      if (q("#syAlign").value) out.align = q("#syAlign").value;
      for (const [k, t, lo, hi] of STYLE_NUM) { const v = q("#sy_" + k).value.trim(); if (v === "") continue; const n = Number(v); if (!isFinite(n) || n < lo || n > hi) throw new Error(`${t} 은(는) ${lo}~${hi}`); out[k] = n; }
      for (const k of Object.keys(st)) if (!(k in out) && !["name", "based", "font", "bold", "italic", "color", "align", ...STYLE_NUM.map((x) => x[0])].includes(k)) out[k] = st[k];  // 창에 없는 키(fill 등)는 그대로
      if (out.bold === false && !inh.bold && st.bold === undefined) delete out.bold;
      if (out.italic === false && !inh.italic && st.italic === undefined) delete out.italic;
      return out;
    }
    function apply() {
      if (!dirty) return true;
      let def; try { def = form(); } catch (err) { q("#syErr").textContent = err.message; return false; }
      if (JSON.stringify(def) === JSON.stringify(S.deck.styles[now])) { dirty = false; return true; }
      snapshot("format"); S.deck.styles = { ...S.deck.styles, [now]: def }; afterChange(); ed.redraw(); restyleAll(); fillStyleSel(); dirty = false; list(); return true;
    }
    q("#syList").onchange = () => { const to = q("#syList").value; if (!apply()) { q("#syList").value = now; return; } now = to; load(); };
    back.addEventListener("input", (e) => { if (e.target.closest(".grid")) dirty = true; });
    back.addEventListener("change", (e) => { if (e.target.closest(".grid")) dirty = true; });
    q("#syColorPick").onclick = () => NexaColor.open(q("#syColorPick"), { value: q("#syColor").value, groups: colorGroups(), color: (c) => ctx.color(c), noneLabel: "물려받음", onPick: (c) => { q("#syColor").value = c || ""; dirty = true; } });
    q("#syOk").onclick = () => { if (apply()) toast("스타일을 고쳤습니다 - 이 스타일을 쓰는 문단이 모두 바뀝니다"); };
    q("#syClose").onclick = () => { if (apply()) close(); };
    q("#syNew").onclick = async () => {
      if (!apply()) return;
      const b = b0; if (!b) { toast("문단에 커서를 두고 만드세요"); return; }
      const name = await ask("새 스타일 이름 - 커서 문단의 서식으로 만들고 그 문단에 적용합니다", "", { title: "새 스타일" }); if (!name || !name.trim()) return;
      if (Object.values(S.deck.styles).some((x) => (x.name || "") === name.trim())) { toast("같은 이름의 스타일이 있습니다"); return; }
      let k = 1; while (S.deck.styles["s" + k]) k++;
      const id = "s" + k, def = { name: name.trim().slice(0, 40), based: b.style || "body" }, m = (e0.state && e0.state().marks) || {};
      for (const [from, to] of [["b", "bold"], ["i", "italic"], ["c", "color"], ["size", "size"], ["font", "font"]]) if (m[from]) def[to] = m[from];
      for (const key of ["align", "before", "after", "line", "indent", "first", "fill"]) if (b[key] !== undefined && b[key] !== null) def[key] = b[key];
      snapshot("format"); S.deck.styles = { ...S.deck.styles, [id]: def };
      eachTextBlock((x) => { if (x.id !== b.id) return x; const y = { ...x, style: id }; for (const key of ["align", "before", "after", "line", "indent", "first", "fill"]) delete y[key]; return y; });
      afterChange(); ed.redraw(); restyleAll(); fillStyleSel(); now = id; list(); load();
    };
    q("#syDel").onclick = () => {
      if (STYLE_FIXED.includes(now)) return;
      const gone = now, st = S.deck.styles[gone] || {}, to = st.based && S.deck.styles[st.based] ? st.based : "body";
      snapshot("format");
      const styles = {}; for (const [k, x] of Object.entries(S.deck.styles)) { if (k === gone) continue; const y = { ...x }; if (y.based === gone) y.based = to; if (y.next === gone) delete y.next; styles[k] = y; }
      S.deck.styles = styles;
      let n = 0; eachTextBlock((x) => { if (x.style !== gone) return x; n++; const y = { ...x }; if (to === "body") delete y.style; else y.style = to; return y; });
      afterChange(); ed.redraw(); restyleAll(); fillStyleSel(); toast(`스타일 '${st.name || gone}'을(를) 지웠습니다 - 쓰던 문단 ${n}개는 '${(S.deck.styles[to] || {}).name || to}'(으)로`);
      now = to; list(); load();
    };
    list(); load(); q("#syList").focus();
  }
  // ---------------------------------------------------------------- 서식 복사(붓 - Word 충실도 3-2) - 슬라이드 · 시트와 같은 UX: 한 번 누르면 한 번 · 두 번 누르면 계속 · Esc 끝.
  //   잡는 것 = 커서(고른 글)의 글자 서식 + 커서 문단의 문단 서식(스타일 · 정렬 · 들여쓰기 · 간격 · 줄 간격 · 음영 · 쪽 나눔 규칙 - 목록은 빼고).
  //   붙이기 = 다음에 고른 글(그냥 누르면 그 낱말)에 글자 서식 · 걸친 문단에 문단 서식(링크 · 각주 · 윗주 · 댓글 · 그림 · 필드는 그대로)
  const PAINT_CHAR = ["b", "i", "u", "s", "c", "hl", "sup", "sub", "ds", "caps", "sp", "uc", "font", "size"];
  const PAINT_PARA = ["style", "align", "indent", "first", "firstCh", "right", "before", "after", "line", "lineExact", "lineMin", "fill", "keepNext", "keepLines"];
  const PAINT = { fmt: null, keep: false };
  function paintArm(keep) {
    if (PAINT.fmt && !keep) { paintOff(); return; }
    const e0 = cur || ed, st = e0.state(), b = caretPara(); if (!st.sel) { toast("서식을 가져올 글에 커서를 두세요"); return; }
    const marks = {}, para = {};
    for (const k of PAINT_CHAR) if (st.marks[k] !== undefined) marks[k] = st.marks[k];
    for (const k of PAINT_PARA) para[k] = b && b[k] !== undefined ? b[k] : null;
    PAINT.fmt = { marks, para }; PAINT.keep = !!keep;
    const btn = $("[data-act=paint]"); if (btn) btn.classList.add("on");
    document.body.classList.add("pg-painting");
    toast(keep ? "서식 복사(계속) - 글을 고를 때마다 붙입니다 · Esc 끝" : "서식 복사 - 붙일 글을 고르세요(누르면 그 낱말) · Esc 취소", 3000);
  }
  function paintOff() { PAINT.fmt = null; PAINT.keep = false; const btn = $("[data-act=paint]"); if (btn) btn.classList.remove("on"); document.body.classList.remove("pg-painting"); }
  function paintApply() {
    if (!PAINT.fmt) return;
    const e0 = cur || ed, st = e0.state(), s = st.sel; if (!s || !e0.paint) return;
    let a = s.a, f = s.f;
    if (a.id === f.id && a.off === f.off) {  // 그냥 누름 - 그 자리 낱말(Word 와 같다 · 낱말이 아니면 문단 서식만)
      const b = caretPara(), t = b ? T.text(b.runs || []) : "", W = /[\p{L}\p{N}_]/u; let i = a.off, j = a.off;
      while (i > 0 && W.test(t[i - 1])) i--; while (j < t.length && W.test(t[j])) j++;
      if (j > i) { a = { id: a.id, off: i }; f = { id: a.id, off: j }; }
    }
    e0.paint(a, f, PAINT.fmt.marks, PAINT.fmt.para);
    if (!PAINT.keep) paintOff();
    updTools();
  }
  document.addEventListener("mouseup", (e) => { if (PAINT.fmt && e.button === 0 && e.target.closest && e.target.closest("#ed")) setTimeout(paintApply, 0); }, true);
  document.addEventListener("keydown", (e) => { if (PAINT.fmt && e.key === "Escape") { e.preventDefault(); e.stopPropagation(); paintOff(); } }, true);
  let paintT = 0;
  const paintClick = () => { clearTimeout(paintT); paintT = setTimeout(() => paintArm(false), 220); };
  const paintDbl = () => { clearTimeout(paintT); paintOff(); paintArm(true); };
  function paraDialog() {
    const b = caretPara(); if (!b) { toast("문단에 커서를 두고 여세요"); return; }
    const e0 = cur || ed, sel = e0.selection ? e0.selection() : null;  // 대화 상자가 초점을 가져간다 - 적용할 때 고르던 범위를 되살린다(askSel 과 같다)
    const st = P.styleOf(S.deck, b.style), opt = (list, cur) => list.map(([v, t]) => `<option value="${v}" ${v === cur ? "selected" : ""}>${t}</option>`).join("");
    const val = (x) => (typeof x === "number" && isFinite(x) ? String(x) : "");
    const fk = b.firstCh ? (b.firstCh > 0 ? "first" : "hang") : b.first ? (b.first > 0 ? "first" : "hang") : "", fv = b.firstCh ? Math.abs(b.firstCh) : b.first ? Math.abs(b.first) : "", fu = b.firstCh ? "ch" : "mm";
    const lk = b.lineExact ? "exact" : b.lineMin ? "min" : b.line ? "multi" : "", lv = b.lineExact || b.lineMin || b.line || "";
    const back = document.createElement("div"); back.className = "dlg-back";
    back.innerHTML = `<div class="dlg" role="dialog" aria-label="문단"><h3>문단</h3><div class="grid">
      <label>정렬</label><select id="paAlign">${opt([["", "스타일 그대로"], ["left", "왼쪽"], ["center", "가운데"], ["right", "오른쪽"], ["justify", "양쪽"], ["distribute", "배분"]], b.align || "")}</select>
      <label>들여쓰기 (mm)</label><div style="display:flex;gap:6px;align-items:center"><span>왼쪽</span><input type="number" id="paLeft" min="0" max="200" step="0.5" style="width:72px" value="${val(b.indent)}"><span>오른쪽</span><input type="number" id="paRight" min="-100" max="200" step="0.5" style="width:72px" value="${val(b.right)}"></div>
      <label>첫 줄</label><div style="display:flex;gap:6px"><select id="paFirstK" style="width:110px">${opt([["", "없음"], ["first", "들여쓰기"], ["hang", "내어쓰기"]], fk)}</select><input type="number" id="paFirstV" min="0" max="100" step="0.5" style="width:72px" value="${fv}"><select id="paFirstU" style="width:72px">${opt([["mm", "mm"], ["ch", "글자"]], fu)}</select></div>
      <label>간격 (pt)</label><div style="display:flex;gap:6px;align-items:center"><span>앞</span><input type="number" id="paBefore" min="0" max="200" step="1" style="width:72px" value="${val(b.before)}" placeholder="${st.before || 0}"><span>뒤</span><input type="number" id="paAfter" min="0" max="200" step="1" style="width:72px" value="${val(b.after)}" placeholder="${st.after || 0}"></div>
      <label>줄 간격</label><div style="display:flex;gap:6px"><select id="paLineK" style="width:130px">${opt([["", "스타일 그대로"], ["multi", "배수"], ["exact", "고정 (pt)"], ["min", "최소 (pt)"]], lk)}</select><input type="number" id="paLineV" min="0.5" max="500" step="0.1" style="width:72px" value="${lv}"></div>
      <label>쪽 나눔</label><div style="display:flex;gap:12px"><label><input type="checkbox" id="paKeepNext" ${b.keepNext ? "checked" : ""}> 다음 문단과 함께</label><label><input type="checkbox" id="paKeepLines" ${b.keepLines ? "checked" : ""}> 줄 나눔 금지</label></div>
      </div><div class="err" id="paErr"></div><div class="foot"><button class="btn" id="paCancel">취소</button><button class="btn primary" id="paOk">적용</button></div></div>`;
    document.body.appendChild(back);
    const q = (s) => back.querySelector(s), close = () => { back.remove(); document.removeEventListener("keydown", onEsc, true); (cur || ed).focus(); };
    function onEsc(e) { if (e.key === "Escape") { e.stopPropagation(); close(); } }
    document.addEventListener("keydown", onEsc, true);
    back.addEventListener("mousedown", (e) => { if (e.target === back) close(); });
    q("#paCancel").onclick = close;
    q("#paOk").onclick = () => {
      const num = (sel, lo, hi, what) => { const t = q(sel).value.trim(); if (t === "") return null; const v = Number(t); if (!isFinite(v) || v < lo || v > hi) throw new Error(`${what}은(는) ${lo}~${hi} 로 적어 주세요`); return v; };
      try {
        const a = { align: q("#paAlign").value || null, indent: num("#paLeft", 0, 200, "왼쪽 들여쓰기"), right: num("#paRight", -100, 200, "오른쪽 들여쓰기"),
          before: num("#paBefore", 0, 200, "문단 앞 간격"), after: num("#paAfter", 0, 200, "문단 뒤 간격"), first: null, firstCh: null, line: null, lineExact: null, lineMin: null,
          keepNext: q("#paKeepNext").checked || null, keepLines: q("#paKeepLines").checked || null };
        if (a.right === 0) a.right = null; if (a.indent === 0) a.indent = null;
        const fk2 = q("#paFirstK").value, fv2 = num("#paFirstV", 0, 100, "첫 줄 값");
        if (fk2 && fv2) { const sgn = fk2 === "hang" ? -1 : 1; if (q("#paFirstU").value === "ch") { if (fv2 > 20) throw new Error("글자 단위는 20 글자까지입니다"); a.firstCh = sgn * fv2; } else a.first = sgn * fv2; }
        const lk2 = q("#paLineK").value, lv2 = lk2 ? num("#paLineV", lk2 === "multi" ? 0.5 : 1, lk2 === "multi" ? 10 : 500, "줄 간격") : null;
        if (lk2 && lv2) a[{ multi: "line", exact: "lineExact", min: "lineMin" }[lk2]] = lv2;
        if (sel && e0.select) { e0.focus(); e0.select(sel.a, sel.f); }
        fmtEd().blockAttrs(a);
      } catch (err) { q("#paErr").textContent = err.message; return; }
      close(); updTools();
    };
    q("#paAlign").focus();
  }
  /** 글자 대화 상자(DOCX 충실도 7) - 밑줄 종류 · 밑줄 색(공용 색 창) · 취소선(한 줄 · 두 줄) · 대문자(모두 · 작은) · 자간(pt).
   *  고른 글에 건다(바뀐 항목만 - 지금 값과 같으면 건드리지 않는다). 굵게 · 기울임 · 색 · 형광은 도구줄 그대로 */
  function charDialog() {
    const e0 = cur || ed, st0 = e0.state ? e0.state() : null, m = (st0 && st0.marks) || {}, sel = e0.selection ? e0.selection() : null;
    const opt = (list, now) => list.map(([v, t]) => `<option value="${v}" ${v === now ? "selected" : ""}>${t}</option>`).join("");
    const uNow = m.u === true ? "single" : m.u || "", sNow = m.ds ? "double" : m.s ? "single" : "", cNow = m.caps || "", spNow = typeof m.sp === "number" ? String(m.sp) : "";
    let uc = m.uc || "";
    const back = document.createElement("div"); back.className = "dlg-back";
    back.innerHTML = `<div class="dlg" role="dialog" aria-label="글자"><h3>글자</h3><div class="grid">
      <label>밑줄</label><div style="display:flex;gap:6px"><select id="chU" style="width:120px">${opt([["", "없음"], ["single", "실선"], ["double", "이중"], ["dot", "점선"], ["dash", "파선"], ["wave", "물결"]], uNow)}</select>
        <button class="btn" id="chUc" title="밑줄 색 - 공용 색 창">밑줄 색 <span id="chUcSw" style="display:inline-block;width:12px;height:12px;border:1px solid #999;vertical-align:-2px"></span></button></div>
      <label>취소선</label><select id="chS">${opt([["", "없음"], ["single", "한 줄"], ["double", "두 줄"]], sNow)}</select>
      <label>대문자</label><select id="chCaps">${opt([["", "그대로"], ["small", "작은 대문자"], ["all", "모두 대문자"]], cNow)}</select>
      <label>자간 (pt)</label><input type="number" id="chSp" min="-20" max="100" step="0.5" value="${spNow}" placeholder="0 = 보통 · 음수 = 좁게">
      </div><div class="err" id="chErr"></div><div class="foot"><button class="btn" id="chCancel">취소</button><button class="btn primary" id="chOk">적용</button></div></div>`;
    document.body.appendChild(back);
    const q = (s) => back.querySelector(s), close = () => { back.remove(); document.removeEventListener("keydown", onEsc, true); e0.focus(); };
    const sw = () => { q("#chUcSw").style.background = uc ? ctx.color(uc) : "transparent"; }; sw();
    function onEsc(e) { if (e.key === "Escape" && !document.querySelector(".nxc-pop, .nx-color")) { e.stopPropagation(); close(); } }
    document.addEventListener("keydown", onEsc, true);
    back.addEventListener("mousedown", (e) => { if (e.target === back) close(); });
    q("#chUc").onclick = (e) => NexaColor.open(e.currentTarget, { value: uc, groups: colorGroups(), color: (c) => ctx.color(c), noneLabel: "밑줄 색 없음(글자색)", onPick: (c) => { uc = /^#[0-9a-f]{6}$/i.test(c || "") ? c.toLowerCase() : ""; sw(); } });
    q("#chCancel").onclick = close;
    q("#chOk").onclick = () => {
      const spT = q("#chSp").value.trim(), sp = spT === "" ? 0 : Number(spT);
      if (!isFinite(sp) || sp < -20 || sp > 100) { q("#chErr").textContent = "자간은 -20~100 pt 로 적어 주세요"; return; }
      if (sel && e0.select) { e0.focus(); e0.select(sel.a, sel.f); }  // 고르던 글을 되살린 뒤 건다
      const t = fmtEd(), u = q("#chU").value, s = q("#chS").value, caps = q("#chCaps").value;
      if (u !== uNow) t.setMark("u", u ? (u === "single" ? true : u) : null);
      if ((uc || "") !== (m.uc || "")) t.setMark("uc", uc || null);
      if (s !== sNow) { if (s === "double") t.setMark("ds", true); else if (s === "single") t.setMark("s", true); else { t.setMark("s", null); t.setMark("ds", null); } }
      if (caps !== cNow) t.setMark("caps", caps || null);
      if (String(sp || "") !== String(spNow === "0" ? "" : spNow)) t.setMark("sp", sp || null);
      close(); updTools();
    };
    q("#chU").focus();
  }
  /** 확대 - 종이를 화면에서만 키우고 줄인다(CSS zoom). "fit" 은 창 너비에 종이를 맞춘다. 고른 값은 이 브라우저에 기억한다 */
  function applyZoom(v) {
    const paper = $("#paper"), box = S.box; if (!box) return;
    let z = Number(v);
    if (v === "fit" || !z) { paper.style.zoom = 1; const w = paper.getBoundingClientRect().width || 1; z = Math.max(0.3, Math.min(3, ($("#scroll").clientWidth - 32) / w)); }
    const changed = Math.abs((+paper.style.zoom || 1) - z) > 1e-4;
    paper.style.zoom = z; S.zoom = v;
    try { localStorage.setItem("nexaPageZoom", String(v)); } catch (e) { /* 저장 못 해도 그대로 */ }
    // 배율이 바뀌면 끼워 둔 것을 걷고 처음부터 다시 잰다 - 배율마다 글자 자리가 1px 안팎으로 달라, 끼워 둔 채 이어 재면 같은 배율로 돌아와도 처음과 다른 배치가 남는다(다단의 나눔 자리·단 균형)
    if (changed && flow) { flow.reflow(); pageInfo(); } else pageLines();
  }
  /** 목록에 없는 배율(Ctrl+휠 · 키의 한 걸음) - 30 ~ 300% · 1% 단위. 목록에는 "NN%" 한 칸을 만들어 보이고, 보던 자리(세로 비율)를 지킨다 */
  function zoomFree(z) {
    z = Math.round(Math.max(0.3, Math.min(3, z)) * 100) / 100;
    const sel = $("#selZoom"), sc = $("#scroll"), at = sc.scrollTop / (sc.scrollHeight || 1);
    let o = [...sel.options].find((x) => +x.value === z && x.value !== "fit");
    if (!o) { o = sel.querySelector("option[data-free]") || sel.appendChild(Object.assign(document.createElement("option"), {})); o.dataset.free = "1"; o.value = String(z); o.textContent = Math.round(z * 100) + "%"; }
    sel.value = o.value; applyZoom(o.value);
    sc.scrollTop = at * sc.scrollHeight;
  }
  /** 쪽 나눔을 다시 잡는다(글·서식·확대가 바뀔 때마다 - 실제 계산은 한 박자 뒤에 한 번) */
  function pageLines() { if (flow) flow.schedule(); pageInfo(); }
  // 글자 수 - 옵션 liveCount 를 끄면 쪽 나눔마다 세지 않고 지난 값을 보이다가 입력이 멈춘 뒤(1.5초) 다시 센다(쪽 수는 늘 바로)
  let charsN = null, charsT = 0;
  function pageInfo() {
    if (charsN === null || PREF("liveCount")) { clearTimeout(charsT); charsT = 0; charsN = blocks().reduce((a, b) => a + (T.isText(b) ? T.length(b.runs) : 0), 0); }
    else { clearTimeout(charsT); charsT = setTimeout(() => { charsN = null; pageInfo(); }, 1500); }
    const chars = charsN;
    $("#pageInfo").textContent = `${S.pages || 1}쪽 · ${typeof S.deck.page.size === "string" ? S.deck.page.size : "사용자 크기"} · ${chars.toLocaleString()}자`;
    $("#pageInfo").title = "쪽 수는 이 화면의 쪽 나눔 기준(Word 로 내보내면 글꼴·줄 나눔 차이로 달라질 수 있다) · 글자 수는 본문 문단 기준(표 칸 제외) · 누르면 글자 수 창(낱말 · 문단 · 표 칸 · 각주 포함)";
    if (!$("#pageInfo").onclick) $("#pageInfo").onclick = countDialog;
  }
  /** 글자 수 창(Word 충실도 3-7 - 아래 칩 #pageInfo 를 누르면) - 쪽 · 낱말 · 글자(공백 포함/제외) · 문단 · 표 칸 · 각주/미주/글 상자 포함 여부(이 브라우저에 기억) */
  function countDialog() {
    const LS_KEY = "nexa-page-count", saved = (() => { try { return JSON.parse(localStorage.getItem(LS_KEY) || "{}") || {}; } catch (e) { return {}; } })();
    const back = document.createElement("div"); back.className = "dlg-back";
    back.innerHTML = `<div class="dlg" role="dialog" aria-label="글자 수" style="width:min(380px, calc(100vw - 32px))"><h3>글자 수</h3><div class="grid" id="wcGrid"></div>
      <div style="display:flex;flex-direction:column;gap:4px;margin-top:10px"><label><input type="checkbox" id="wcCells" ${saved.cells !== false ? "checked" : ""}> 표 칸 포함</label>
      <label><input type="checkbox" id="wcNotes" ${saved.notes ? "checked" : ""}> 각주 · 미주 · 글 상자 포함</label></div>
      <div class="hint" style="margin-top:6px;font-size:12px;color:#888">쪽 수는 이 화면의 쪽 나눔 기준 · 낱말은 빈칸으로 나눈 수(한국어는 어절) · 머리말 · 꼬리말은 세지 않습니다</div>
      <div class="foot"><button class="btn primary" id="wcClose">닫기</button></div></div>`;
    document.body.appendChild(back);
    const q = (x) => back.querySelector(x), close = () => { back.remove(); document.removeEventListener("keydown", onEsc, true); };
    function onEsc(e) { if (e.key === "Escape" || e.key === "Enter") { e.stopPropagation(); e.preventDefault(); close(); } }
    const draw = () => {
      const o = { cells: q("#wcCells").checked, notes: q("#wcNotes").checked }, c = P.countText(S.deck, o);
      try { localStorage.setItem(LS_KEY, JSON.stringify(o)); } catch (e) { /* 기억하지 않는다 */ }
      const rows = [["쪽", S.pages || 1], ["낱말", c.words], ["글자 (공백 포함)", c.chars], ["글자 (공백 제외)", c.noSpace], ["문단", c.paras], ...(o.cells ? [["표 칸", c.cells]] : [])];
      q("#wcGrid").innerHTML = rows.map(([k, v]) => `<label>${esc(k)}</label><div style="text-align:right;font-variant-numeric:tabular-nums">${Number(v).toLocaleString()}</div>`).join("");
    };
    q("#wcCells").onchange = draw; q("#wcNotes").onchange = draw; q("#wcClose").onclick = close;
    document.addEventListener("keydown", onEsc, true);
    back.addEventListener("mousedown", (e) => { if (e.target === back) close(); });
    draw(); q("#wcClose").focus();
  }
  /** 목록 머리 기호는 다른 문단이 바뀌어도 달라진다(번호) - 저장할 때마다 전부 다시 단다 */
  function decorateAll() {
    const mk = P.markers(blocks());
    for (const el of $$("#ed > .pg-li")) el.dataset.marker = mk[el.dataset.id] || "";
    numberNotes();
    pageLines();
    if (SIDE) SIDE.drawMarks();  // 블록 요소가 새로 그려졌다 - 변경 표시를 다시
    reqMarks();  // 요청이 걸린 문단 표시도
    cmtMemo = null; if (CMT) CMT.refresh();  // 댓글 - 표지가 달린 스레드를 다시 세고 패널 · 표지 · 칠하기를(바뀐 것이 있을 때만 다시 그린다)
  }
  const blockAt = (id) => blocks().find((b) => b.id === id);
  /** 선택에 걸친 문단들을 fn(문단) → 새 문단으로 바꾼다(목록 단계처럼 문단마다 값이 다른 속성) */
  function mapSel(fn, why) {
    const s = ed.selection(); if (!s) return;
    const o = T.ordered(blocks(), s.a, s.f); if (!o) return;
    const ia = blocks().findIndex((b) => b.id === o[0].id), ib = blocks().findIndex((b) => b.id === o[1].id);
    snapshot(why || "format");
    S.deck.blocks = P.fixStarts(blocks(), blocks().map((b, k) => (k >= ia && k <= ib && T.isText(b) ? fn(b) : b)));  // 목록 시작 값은 그 단계 첫 문단에만
    ed.refresh(s); afterChange();
  }
  function setList(kind) {
    const s = ed.selection(); if (!s) return;
    const cur = blockAt(s.f.id), off = cur && cur.list && cur.list.kind === kind;  // 이미 그 목록이면 끈다
    mapSel((b) => { const y = { ...b }; if (off) delete y.list; else y.list = { kind, level: (b.list && b.list.level) || 0 }; return y; });
  }
  function shiftLevel(d) {
    mapSel((b) => {
      if (!b.list) { const ind = Math.max(0, (b.indent || 0) + d * 6); const y = { ...b }; if (ind) y.indent = ind; else delete y.indent; return y; }
      const lv0 = b.list.level || 0, lv1 = Math.max(0, Math.min(8, lv0 + d)), l = { ...b.list, level: lv1 };
      if (l.pat && lv1 !== lv0 && (l.pat.match(/%[1-9]/g) || []).join() === "%" + (lv0 + 1)) l.pat = l.pat.replace("%" + (lv0 + 1), "%" + (lv1 + 1));  // 한 단계 번호만 쓰는 꼴("%1)")은 새 단계 번호로
      return { ...b, list: l };
    });
  }
  /** 목록 대화 상자(DOCX 충실도 8) - 번호 꼴(1. 1) (1) a. A. i. I. 가. ㄱ. ① · 다단계 1.1.1) · 시작 값 · 번호 매기기(이어서 · 새로 시작 · 앞 목록에 이어) · 글머리 모양.
   *  고른 문단들에 건다(목록이 아니면 고른 종류의 목록으로). 새로 시작 · 앞 목록에 이어는 고른 첫 문단에만. 본문에서만(표 칸 목록은 아직 없다) */
  const LIST_PRESETS = [["", "단계별 기본 (1. → a. → i.)", {}], ["d.", "1.", { fmt: "decimal" }], ["d)", "1)", { fmt: "decimal", pat: "%)" }], ["(d)", "(1)", { fmt: "decimal", pat: "(%)" }],
    ["a.", "a.", { fmt: "lowerLetter" }], ["A.", "A.", { fmt: "upperLetter" }], ["i.", "i.", { fmt: "lowerRoman" }], ["I.", "I.", { fmt: "upperRoman" }], ["가.", "가.", { fmt: "ganada" }],
    ["ㄱ.", "ㄱ.", { fmt: "chosung" }], ["①", "①", { fmt: "decimalEnclosedCircle", pat: "%" }], ["multi", "다단계 1. → 1.1. → 1.1.1.", { multi: true }]];
  const BULLETS = ["•", "◦", "▪", "–", "✓", "➢", "■", "○", "◆", "★", "※", "▶"];
  function listDialog() {
    const s = ed.selection(); if (!s || cur !== ed) { toast("본문 목록 문단에 커서를 두고 여세요"); return; }
    const b = blockAt(s.f.id) || {}, ls = b.list || {}, lv = ls.level || 0;
    const presetOf = (l) => { if (l.multi) return "multi"; const p = (l.pat || "").replace(/%[1-9]/g, "%"); const f = l.fmt || ""; const k = LIST_PRESETS.find(([, , o]) => (o.fmt || "") === f && (o.pat || "%.") === (p || "%.")); return k ? k[0] : f ? "" : ""; };
    const opt = (list, now) => list.map(([v, t]) => `<option value="${v}" ${v === now ? "selected" : ""}>${t}</option>`).join("");
    const back = document.createElement("div"); back.className = "dlg-back";
    back.innerHTML = `<div class="dlg" role="dialog" aria-label="목록"><h3>목록</h3><div class="grid">
      <label>종류</label><select id="liKind">${opt([["bullet", "글머리"], ["number", "번호"], ["check", "확인란"]], ls.kind || "number")}</select>
      <label>번호 꼴</label><select id="liFmt">${opt(LIST_PRESETS.map(([v, t]) => [v, t]), presetOf(ls))}</select>
      <label>시작 값</label><input type="number" id="liStart" min="0" max="9999" step="1" value="${Number.isInteger(ls.start) ? ls.start : ""}" placeholder="1">
      <label>번호 매기기</label><select id="liRun">${opt([["", "이어서 (이 목록)"], ["restart", "여기서 새로 시작"], ["cont", "앞 목록에 이어 매기기"]], ls.restart ? "restart" : ls.cont ? "cont" : "")}</select>
      <label>글머리 모양</label><select id="liBul">${opt([["", "단계별 기본 (• ◦ ▪)"], ...BULLETS.map((c) => [c, c])], ls.bullet || "")}</select>
      </div><div class="err" id="liErr"></div><div class="foot"><button class="btn" id="liCancel">취소</button><button class="btn primary" id="liOk">적용</button></div></div>`;
    document.body.appendChild(back);
    const q = (x) => back.querySelector(x), close = () => { back.remove(); document.removeEventListener("keydown", onEsc, true); ed.focus(); };
    function onEsc(e) { if (e.key === "Escape") { e.stopPropagation(); close(); } }
    document.addEventListener("keydown", onEsc, true);
    back.addEventListener("mousedown", (e) => { if (e.target === back) close(); });
    q("#liCancel").onclick = close;
    q("#liOk").onclick = () => {
      const st = q("#liStart").value.trim(), start = st === "" ? null : Number(st);
      if (start !== null && !(Number.isInteger(start) && start >= 0 && start <= 9999)) { q("#liErr").textContent = "시작 값은 0~9999 의 정수로 적어 주세요"; return; }
      const kind = q("#liKind").value, pre = (LIST_PRESETS.find(([v]) => v === q("#liFmt").value) || LIST_PRESETS[0])[2], bul = q("#liBul").value, run = q("#liRun").value;
      let first = true;
      ed.focus(); ed.select(s.a, s.f);
      mapSel((x) => {
        const l = { kind, level: (x.list && x.list.level) || 0, ...(x.list && x.list.done && kind === "check" ? { done: true } : {}) };
        if (kind === "number") {
          if (pre.multi) l.multi = true; else { if (pre.fmt && pre.fmt !== ["decimal", "lowerLetter", "lowerRoman"][l.level % 3]) l.fmt = pre.fmt; if (pre.pat) l.pat = pre.pat.replace("%", "%" + (l.level + 1)); }
          if (pre.fmt === "decimal" && !pre.pat && l.level % 3) l.fmt = "decimal";
          if (start !== null && start !== 1) l.start = start;
          if (first && run) l[run] = true;
        } else if (kind === "bullet" && bul && bul !== "•◦▪"[l.level % 3]) l.bullet = bul;
        first = false;
        return { ...x, list: l };
      }, "format");
      close();
    };
    q("#liKind").focus();
  }
  // ---------------------------------------------------------------- 표 - 칸마다 편집기를 붙인다(칸 안에는 문단들)
  const rid = (p) => p + Date.now().toString(36).slice(-4) + (idSeq++).toString(36) + Math.random().toString(36).slice(2, 4);
  const newPara = () => ({ id: rid("p"), type: "p", runs: [] });
  const newCell = () => ({ id: rid("c"), blocks: [newPara()] });
  const newTable = (rows, cols) => ({ id: rid("t"), type: "table", cols: Array.from({ length: cols }, () => Math.round(100 / cols)),
    rows: Array.from({ length: rows }, (_, r) => ({ id: rid("r"), ...(r === 0 ? { head: true } : {}), cells: Array.from({ length: cols }, newCell) })) });
  /** 표 블록 → 요소. 칸의 글을 고치면 칸 객체를 **그 자리에서** 고친다(표 블록 객체가 그대로라 바깥 편집기가 표를 다시 그리지 않고, 칸 편집기의 초점이 남는다) */
  const cellEds = new Map();  // 칸 id → {ce: 그 칸의 편집기, host, tid} - 표를 다시 그린 뒤 같은 칸으로 돌아갈 때(속성 탭에서 표를 고친 뒤)
  function tableEl(b) {
    const t = document.createElement("table"); t.className = "pg-table" + P.tableClass(b); P.tableLook(t, b);
    const total = b.cols.reduce((a, c) => a + c, 0) || 1, cg = document.createElement("colgroup");
    for (const c of b.cols) { const col = document.createElement("col"); col.style.width = (c / total * 100).toFixed(3) + "%"; cg.appendChild(col); }
    t.appendChild(cg);
    const body = document.createElement("tbody");
    for (const row of b.rows) {
      const tr = document.createElement("tr"); tr.dataset.id = row.id; if (row.head) tr.className = "head"; P.rowLook(tr, row, P.bandOf(b, row));
      for (const c of row.cells) {
        const td = document.createElement(row.head ? "th" : "td"); td.dataset.id = c.id;
        if (c.colspan > 1) td.colSpan = c.colspan; if (c.rowspan > 1) td.rowSpan = c.rowspan;
        P.cellLook(td, c, ctx);
        if (!Array.isArray(c.blocks) || !c.blocks.length) c.blocks = [newPara()];
        const host = document.createElement("div"); host.className = "pg-cell"; td.appendChild(host);
        const ce = T.mount(host, {
          get: () => c.blocks, set: (bs, why) => { snapshot(why); c.blocks = bs.length ? bs : [newPara()]; afterChange(); }, newId: () => rid("p"),
          decorate: (el, x) => P.decorate(el, x, S.deck, ctx, P.markers(c.blocks)[x.id]), renderBlock: (x) => P.blockEl(S.deck, x, ctx),
          color: ctx.color, font: ctx.font, asset: ctx.asset, onSelect: () => { cur = ce; S.cell = { tid: b.id, cid: c.id }; updTools(); }, undo, redo, richCopy,
        });
        { const old = cellEds.get(c.id); if (old && old.ce !== ce && old.ce.destroy) setTimeout(() => { if (!old.host.isConnected) old.ce.destroy(); }, 0); }  // 새 표가 끼워진 뒤에 본다 - 옛 칸이 정말 빠졌을 때만  // 다시 그려져 버려진 이 칸의 옛 편집기 - 문서에 건 selectionchange 듣개를 뗀다(쌓이면 선택이 바뀔 때마다 모두 돈다)
        cellEds.set(c.id, { ce, host, tid: b.id });
        host.addEventListener("focus", () => { cur = ce; S.cell = { tid: b.id, cid: c.id }; });
        tr.appendChild(td);
      }
      body.appendChild(tr);
    }
    t.appendChild(body);
    t.addEventListener("contextmenu", (e) => {
      const td = e.target.closest("td,th"); if (!td) return; e.preventDefault();
      let cid = td.dataset.id;
      const hr = cid ? null : td.closest("tr.pg-headrep");  // 다음 쪽에 반복된 머리글 행(보기 전용 사본) - 원래 머리글 칸의 메뉴를 연다
      if (hr && hr._hk !== undefined) { const c = b.rows[hr._hk] && b.rows[hr._hk].cells[td.cellIndex]; cid = c ? c.id : undefined; }
      if (cid) tableMenu(b.id, cid, { x: e.clientX, y: e.clientY });
    });
    // 반복된 머리글 행(다음 쪽 · 옆 단의 사본)은 고칠 수 없다 - 두 번 누르면 원래 머리글 칸으로 옮겨 가 거기서 고치게 한다(고친 글은 모든 사본에 반영된다)
    t.addEventListener("dblclick", (e) => {
      const td = e.target.closest("td,th"), hr = td && !td.dataset.id ? td.closest("tr.pg-headrep") : null; if (!hr || hr._hk === undefined) return;
      const c = b.rows[hr._hk] && b.rows[hr._hk].cells[td.cellIndex]; if (!c) return;
      e.preventDefault(); focusCellById(c.id);
      const k = cellEds.get(c.id); if (k && k.host.isConnected && k.host.scrollIntoView) k.host.scrollIntoView({ block: "center" });
      toast("반복된 머리글 행입니다 - 원래 머리글 칸으로 옮겼습니다(여기서 고치면 모든 쪽에 반영됩니다)");
    });
    bindColDrag(t, b); bindRowDrag(t, b);
    bindCellRange(t, b);
    return t;
  }
  // ---- 여러 칸 범위 선택: 칸에서 다른 칸으로 끌거나, 한 칸에 커서를 두고 다른 칸을 Shift+누르면 그 둘을 모서리로 하는 직사각형의 칸들이 골라진다(S.csel).
  //      표시는 화면의 td 에 class 만(문서에는 남지 않는다). 속성 탭의 칸 채우기·세로 맞춤·합치기가 고른 칸 모두에 적용된다
  /** 표의 칸들이 격자에서 차지하는 자리 - [{c, r, col, cs, rs}] */
  function cellBoxes(t) {
    const out = []; tableGrid(t).forEach((line, r) => line.forEach((y) => { const [cs, rs] = spanOf(y.c); out.push({ c: y.c, r, col: y.col, cs, rs }); }));
    return out;
  }
  /** 두 칸을 모서리로 하는 직사각형 안의 칸 id 들 - 합친 칸이 걸치면 그 칸이 다 들어오게 넓힌다 */
  function rangeIds(t, aId, zId) {
    const bx = cellBoxes(t), a = bx.find((x) => x.c.id === aId), z = bx.find((x) => x.c.id === zId); if (!a || !z) return [];
    const ms = bx.map((x) => ({ r: x.r, c: x.col, rs: x.rs, cs: x.cs, id: x.c.id }));  // 칸마다 차지하는 자리 = 공용 꼴(nexa-table.js) - 넓히기 · 겹침 판정은 시트·슬라이드와 같은 계산
    const R = NexaTable.expandRange({ r0: Math.min(a.r, z.r), c0: Math.min(a.col, z.col), r1: Math.max(a.r + a.rs, z.r + z.rs) - 1, c1: Math.max(a.col + a.cs, z.col + z.cs) - 1 }, ms);
    return NexaTable.mergesIn(R, ms).map((m) => m.id);
  }
  function drawCellRange() {
    for (const x of document.querySelectorAll("#ed .pg-csel")) x.classList.remove("pg-csel");
    document.body.classList.toggle("pg-range", !!S.csel);
    if (!S.csel) return;
    const t = blockAt(S.csel.tid), live = t && t.type === "table" ? new Set(t.rows.flatMap((r) => r.cells.map((c) => c.id))) : new Set();
    S.csel.ids = S.csel.ids.filter((id) => live.has(id));
    if (S.csel.ids.length < 2) { S.csel = null; document.body.classList.remove("pg-range"); return; }
    const want = new Set(S.csel.ids);
    for (const td of document.querySelectorAll("#ed td[data-id], #ed th[data-id]")) if (want.has(td.dataset.id) && !td.closest("tr.pg-headrep")) td.classList.add("pg-csel");
  }
  function clearCellRange() { if (!S.csel) return; S.csel = null; drawCellRange(); }
  function setCellRange(tid, aId, zId) {
    const t = blockAt(tid); if (!t) return;
    const ids = rangeIds(t, aId, zId);
    S.csel = ids.length > 1 ? { tid, ids, a: aId } : null;
    drawCellRange(); renderProps(true);
  }
  /** 행·열·표를 통째로 고른다 - 지금 칸을 기준으로(범위 선택과 같은 표시·같은 속성 적용) */
  function selectLine(what) {
    const cc = curCell(); if (!cc) return;
    const { t, ri, col, c } = cc, bx = cellBoxes(t), me = bx.find((x) => x.c === c);
    const ids = bx.filter((x) => what === "table" || (what === "row" ? x.r < ri + me.rs && x.r + x.rs > ri : x.col < col + me.cs && x.col + x.cs > col)).map((x) => x.c.id);
    S.csel = ids.length > 1 ? { tid: t.id, ids, a: c.id } : null;
    drawCellRange(); renderProps(true);
  }
  /** 고른 칸들에 공용 테두리 창 값 v({where, w(pt), c(#hex | "" 기본), dash: solid | dash | dot | none} - NexaColor.openBorder · 마지막 테두리)를 건다(PG-134 ⑤ - 세 화면 같은 창).
   *  선 = codec(NexaBorder.fromPick → toPageSide - 모양 '없음' = "none") 을 setCellBordersX 로 그 변들에 · 지우기 = 고른 칸의 border 를 없애고(표 기본 선) 이웃 칸의 맞닿은 변도(NexaBorder.clearPlan).
   *  옛 문서의 "thick" · "none" 값은 그대로 읽고 그린다(page-render cellLook) - 새로 만드는 것은 { w, c, dash } · "none" */
  function setCellBordersStd(x, ids, v) {
    const where = NexaColor.tbWhere(v && v.where);
    if (where !== "clear") return setCellBordersX(x, ids, where, NexaBorder.toPageSide(NexaBorder.fromPick(v)));
    if (ids.length > 1 && S.csel && S.csel.loose) { for (const id of ids) setCellBordersStd(x, [id], v); return x; }  // 떨어진 칸 - 칸마다
    const all = cellBoxes(x), want = new Set(ids), bx = all.filter((y) => want.has(y.c.id)); if (!bx.length) return x;
    const at = new Map(); for (const y of all) for (let i = 0; i < y.rs; i++) for (let j = 0; j < y.cs; j++) at.set((y.r + i) + "," + (y.col + j), y);
    const box = (y) => ({ r: y.r, c: y.col, rs: y.rs, cs: y.cs }), NM = { t: "top", b: "bottom", l: "left", r: "right" };
    const near = NexaBorder.clearPlan(bx.map(box), (r, c) => { const y = at.get(r + "," + c); return y ? box(y) : null; }, x.rows.length, x.cols.length);
    for (const y of bx) delete y.c.border;
    for (const n of near) { const y = at.get(n.r + "," + n.c); if (!y || !y.c.border) continue; delete y.c.border[NM[n.s]]; if (!Object.keys(y.c.border).length) delete y.c.border; }
    return x;
  }
  /** 테두리 분리형 단추(옆 패널 칸 절)가 고른 값 → 지금 고른 칸들에(실행 취소 한 번) */
  function cellBorderPick(v) {
    const cc = curCell(); if (!cc || !S.cell) return;
    const tid = cc.t.id, keep = S.cell.cid, ids = pickedCells(tid, keep);
    changeTable(tid, (x) => setCellBordersStd(x, ids, v), keep);
  }
  /** 고른 칸들의 그 변(where: box 바깥 · inner 안쪽 · all 모두 · top · bottom · left · right)에 선 st({w, c, dash} | "none")을 건다 - 워드의 "테두리"와 같은 자리 */
  function setCellBordersX(x, ids, where, st) {
    if (ids.length > 1 && S.csel && S.csel.loose) { for (const id of ids) setCellBordersX(x, [id], where, st); return x; }  // 떨어진 칸 - 칸마다
    const want = new Set(ids), bx = cellBoxes(x).filter((y) => want.has(y.c.id)); if (!bx.length) return x;
    const NM = { T: "top", B: "bottom", L: "left", R: "right" }, sides = NexaTable.borderSides(bx.map((y) => ({ r: y.r, c: y.col, rs: y.rs, cs: y.cs })), where);  // 공용(nexa-table.js - 슬라이드 표와 같은 계산 · 옛 식과 같음은 nexa_table_check)
    bx.forEach((y, i) => {
      const b = { ...(y.c.border || {}) };
      for (const k of sides[i].sides) b[NM[k]] = st && typeof st === "object" ? { ...st } : st;
      if (Object.keys(b).length) y.c.border = b; else delete y.c.border;
    });
    return x;
  }
  /** 지금 고른 칸들의 id - 범위가 없으면 커서가 있는 칸 하나 */
  const pickedCells = (tid, cid) => (S.csel && S.csel.tid === tid && S.csel.ids.length > 1 ? S.csel.ids : [cid]);
  function bindCellRange(t, b) {
    let anchor = null;
    const tdOf = (e) => { const td = e.target.closest && e.target.closest("td,th"); return td && td.dataset.id && td.closest("table") === t && !td.closest("tr.pg-headrep") ? td : null; };
    t.addEventListener("mousedown", (e) => {
      if (e.button !== 0) return;
      const td = tdOf(e); if (!td) return;
      if (e.shiftKey && cur !== ed && S.cell && S.cell.tid === b.id && S.cell.cid !== td.dataset.id) { e.preventDefault(); setCellRange(b.id, S.cell.cid, td.dataset.id); return; }
      if ((e.ctrlKey || e.metaKey) && !e.shiftKey && !e.altKey && !S.printing) {  // Ctrl+누름 = 떨어진 칸을 하나씩 더하거나 뺀다(워드와 같다)
        e.preventDefault();
        const id = td.dataset.id, base = S.csel && S.csel.tid === b.id ? S.csel.ids.slice() : cur !== ed && S.cell && S.cell.tid === b.id ? [S.cell.cid] : [];
        const ids = base.includes(id) ? base.filter((x) => x !== id) : [...base, id];
        if (cur === ed || !S.cell || S.cell.tid !== b.id || !ids.includes(S.cell.cid)) focusCellEdge(ids.length ? ids[ids.length - 1] : id, "end");  // 키(서식 · Delete · Esc)가 이 표로 오게 초점은 고른 칸 가운데에
        S.csel = ids.length > 1 ? { tid: b.id, ids, a: ids[0], loose: true } : null;  // loose = 직사각형이 아닐 수 있다(행·열 줄 수 계산에는 쓰지 않는다)
        drawCellRange(); updTools(); renderProps(true); return;
      }
      if (S.csel) { clearCellRange(); renderProps(true); }
      anchor = td.dataset.id;
      if (e.target === td && !S.printing) { e.preventDefault(); focusCellEdge(td.dataset.id, "end"); updTools(); renderProps(true); }  // 글 아래 빈 자리(최소 높이로 높아진 행) - 칸 글 끝에 커서(워드와 같다)
    });
    t.addEventListener("mousemove", (e) => {
      if (!anchor) return;
      if (!(e.buttons & 1)) { anchor = null; return; }
      const td = tdOf(e); if (!td || (td.dataset.id === anchor && !S.csel)) return;
      e.preventDefault(); const sl = getSelection(); if (sl && !sl.isCollapsed) sl.collapseToStart();  // 칸을 넘어가면 글 선택이 아니라 칸 선택
      if (!S.csel || S.csel.z !== td.dataset.id) { setCellRange(b.id, anchor, td.dataset.id); if (S.csel) S.csel.z = td.dataset.id; }
    });
  }
  /** 고른 칸들을 하나로 합친다 - 직사각형일 때만. 글은 왼쪽 위 칸에 차례로 모으고, 통째로 비게 된 행은 없앤다. 돌려주는 값 = 남은 칸 id(못 합치면 null) */
  function mergeRange(x, ids) {
    const want = new Set(ids), all = cellBoxes(x), bx = all.filter((y) => want.has(y.c.id)); if (bx.length < 2) return null;
    const r0 = Math.min(...bx.map((y) => y.r)), r1 = Math.max(...bx.map((y) => y.r + y.rs)), c0 = Math.min(...bx.map((y) => y.col)), c1 = Math.max(...bx.map((y) => y.col + y.cs));
    const first = bx.find((y) => y.r === r0 && y.col === c0);
    if (!first || bx.reduce((a, y) => a + y.cs * y.rs, 0) !== (r1 - r0) * (c1 - c0)) return null;
    const keep = first.c, full = (o) => (o.blocks || []).filter((p) => !(T.isText(p) && !p.runs.length));
    keep.blocks = [...full(keep), ...bx.filter((y) => y !== first).sort((p, q) => p.r - q.r || p.col - q.col).flatMap((y) => full(y.c))];
    if (!keep.blocks.length) keep.blocks = [newPara()];
    for (const row of x.rows) row.cells = row.cells.filter((c) => c === keep || !want.has(c.id));
    let rs = r1 - r0; const cs = c1 - c0;
    const out = all.filter((y) => !want.has(y.c.id) && y.rs > 1);  // 범위 밖의 세로 병합 칸 - 지우는 빈 행을 지나가면 같이 한 행 줄인다(안 줄이면 아래 행이 한 열씩 밀린다)
    for (let r = r1 - 1; r > r0; r--) if (!x.rows[r].cells.length) {
      for (const y of out) if (y.r < r && r < y.r + y.rs) { if (y.c.rowspan > 2) y.c.rowspan--; else delete y.c.rowspan; }
      x.rows.splice(r, 1); rs--;
    }
    if (cs > 1) keep.colspan = cs; else delete keep.colspan;
    if (rs > 1) keep.rowspan = rs; else delete keep.rowspan;
    return keep.id;
  }
  /** 열 경계 끌기 - 칸 사이 세로 선 가까이(±4px)에서 누르고 끌면 그 경계 양쪽 두 열의 너비가 바뀐다(표 너비는 그대로 - Word 와 같다).
   *  표 DOM 에 손잡이를 넣지 않는다(쪽 나눔이 표를 그대로 본다) - 경계 자리는 모델의 열 비율로 계산하고, 끄는 동안은 col 너비만 바꿨다가 놓을 때 한 번 적는다(실행 취소 한 단계) */
  function bindColDrag(t, b) {
    const tot = () => b.cols.reduce((a, c) => a + c, 0) || 1;
    const edgeAt = (e) => {
      if (S.printing || b.cols.length < 2 || !(e.target.closest && e.target.closest("td,th"))) return -1;
      const r = t.getBoundingClientRect(), all = tot(); let x = r.left;
      for (let k = 0; k < b.cols.length - 1; k++) { x += b.cols[k] / all * r.width; if (Math.abs(e.clientX - x) <= 4) return k; }
      return -1;
    };
    let drag = null;
    t.addEventListener("mousemove", (e) => { if (!drag) t.classList.toggle("pg-colrz", edgeAt(e) >= 0); });
    t.addEventListener("mouseleave", () => { if (!drag) t.classList.remove("pg-colrz"); });
    t.addEventListener("mousedown", (e) => {
      const k = e.button === 0 ? edgeAt(e) : -1; if (k < 0) return;
      e.preventDefault(); e.stopPropagation();
      const all = tot(), tw = t.getBoundingClientRect().width || 1, x0 = e.clientX, a0 = b.cols[k], sum = a0 + b.cols[k + 1], min = Math.min(sum / 2, all * 0.03), cols = [...t.querySelectorAll("colgroup col")];
      drag = { next: null }; t.classList.add("pg-colrz");
      const mv = (ev) => {
        const na = Math.max(min, Math.min(sum - min, a0 + (ev.clientX - x0) / tw * all));
        drag.next = b.cols.map((c, j) => (j === k ? na : j === k + 1 ? sum - na : c));
        if (cols[k]) cols[k].style.width = (na / all * 100).toFixed(3) + "%"; if (cols[k + 1]) cols[k + 1].style.width = ((sum - na) / all * 100).toFixed(3) + "%";
      };
      const esc = (ev) => { if (ev.key !== "Escape") return; ev.preventDefault(); ev.stopPropagation(); drag.next = null; cols.forEach((c, j) => { c.style.width = (b.cols[j] / all * 100).toFixed(3) + "%"; }); up(); };  // Esc = 끌기 그만(원래 너비로)
      const up = () => {
        window.removeEventListener("mousemove", mv, true); window.removeEventListener("mouseup", up, true); window.removeEventListener("keydown", esc, true);
        const next = drag.next; drag = null; t.classList.remove("pg-colrz");
        if (next) changeTable(b.id, (x) => { x.cols = next.map(r1); return x; }, S.cell && S.cell.tid === b.id ? S.cell.cid : null, true);
      };
      window.addEventListener("mousemove", mv, true); window.addEventListener("mouseup", up, true); window.addEventListener("keydown", esc, true);
    }, true);
  }
  /** 행 높이 끌기 - 행의 아래 선 가까이(±3px)에서 누르고 끌면 그 행의 최소 높이(h mm)가 바뀐다. 글이 더 많으면 그 아래로는 줄지 않는다(최소 높이라서 - Word 의 "최소"와 같다).
   *  열 경계 위에서는 열 너비 끌기가 먼저다. 쪽 머리에 되풀이된 머리글 사본·쪽 나눔 빈 행은 대상이 아니다 */
  function bindRowDrag(t, b) {
    const real = (tr) => tr && tr.dataset.id && !tr.classList.contains("pg-headrep") && !tr.classList.contains("pg-gaprow");
    const edgeAt = (e) => {
      if (S.printing || t.classList.contains("pg-colrz") || !(e.target.closest && e.target.closest("td,th"))) return null;
      for (const tr of t.rows) { if (!real(tr)) continue; const r = tr.getBoundingClientRect(); if (Math.abs(e.clientY - r.bottom) <= 3 && e.clientX >= r.left && e.clientX <= r.right) return tr; }
      return null;
    };
    let drag = null;
    t.addEventListener("mousemove", (e) => { if (!drag) t.classList.toggle("pg-rowrz", !!edgeAt(e)); });
    t.addEventListener("mouseleave", () => { if (!drag) t.classList.remove("pg-rowrz"); });
    t.addEventListener("mousedown", (e) => {
      const tr = e.button === 0 ? edgeAt(e) : null; if (!tr) return;
      e.preventDefault(); e.stopPropagation();
      const y0 = e.clientY, h0 = tr.getBoundingClientRect().height, k = (geo ? geo.mm : 3.78) * edScale(), rid2 = tr.dataset.id;
      drag = { h: null }; t.classList.add("pg-rowrz");
      const mv = (ev) => { drag.h = Math.max(3 * k, h0 + (ev.clientY - y0)); tr.style.height = drag.h / edScale() + "px"; };
      const hs0 = tr.style.height, esc = (ev) => { if (ev.key !== "Escape") return; ev.preventDefault(); ev.stopPropagation(); drag.h = null; tr.style.height = hs0; up(); };  // Esc = 끌기 그만(원래 높이로)
      const up = () => {
        window.removeEventListener("mousemove", mv, true); window.removeEventListener("mouseup", up, true); window.removeEventListener("keydown", esc, true);
        const h = drag.h; drag = null; t.classList.remove("pg-rowrz");
        if (h !== null) changeTable(b.id, (x) => { const row = x.rows.find((r) => r.id === rid2); if (row) row.h = Math.min(250, r1(h / k)); return x; }, S.cell && S.cell.tid === b.id ? S.cell.cid : null, true);
      };
      window.addEventListener("mousemove", mv, true); window.addEventListener("mouseup", up, true); window.addEventListener("keydown", esc, true);
    }, true);
  }
  /** 표를 바꾼다 - fn(표 사본) 이 고친 표로 블록을 갈아 끼운다(새 객체라 표가 다시 그려진다). null 을 돌려주면 표를 지운다 */
  function changeTable(tid, fn, keep, noFocus) {
    const i = blocks().findIndex((b) => b.id === tid); if (i < 0) return;
    snapshot("format");
    const next = fn(JSON.parse(JSON.stringify(blocks()[i]))), range = S.csel && S.csel.tid === tid ? S.csel : null;  // 다시 그리는 사이 칸 범위가 풀린다 - 끝에 되살린다
    S.deck.blocks = next ? blocks().map((b, k) => (k === i ? next : b)) : blocks().filter((_, k) => k !== i);
    if (!S.deck.blocks.some(T.isText)) S.deck.blocks.push(newPara());
    cur = ed; S.cell = null; ed.refresh(); afterChange();
    // keep = 고친 뒤에도 대상으로 둘 칸 id(속성 탭에서 이어서 고치게) - 표가 다시 그려져 칸의 편집기가 새로 생겼으므로 그 칸의 것으로 잇는다. noFocus = 입력 칸에서 고치는 중이라 초점은 옮기지 않는다
    const k = keep && next ? cellEds.get(keep) : null;
    if (k && k.host.isConnected) {
      cur = k.ce; S.cell = { tid, cid: keep };
      if (!noFocus) { k.host.focus(); const rg = document.createRange(); rg.selectNodeContents(k.host); rg.collapse(false); const sl = getSelection(); sl.removeAllRanges(); sl.addRange(rg); }
    }
    S.csel = range && next && S.cell ? range : null; drawCellRange();
  }
  /** 그 칸에 초점을 둔다(메뉴에서 온 동작이 그 칸을 대상으로 하게) */
  function focusCellById(cid) { const k = cellEds.get(cid); if (k && k.host.isConnected) { k.host.focus(); cur = k.ce; S.cell = { tid: k.tid, cid }; } }
  /** 지금 글을 치고 있는(또는 속성 탭이 가리키는) 표 칸 - {t: 표, ri, ci, row, c, col: 격자 열 번호}. 칸 밖이면 null */
  function curCell() {
    if (cur === ed || !S.cell) return null;
    const t = blockAt(S.cell.tid); if (!t || t.type !== "table") return null;
    const ri = t.rows.findIndex((r) => r.cells.some((c) => c.id === S.cell.cid)); if (ri < 0) return null;
    const ci = t.rows[ri].cells.findIndex((c) => c.id === S.cell.cid);
    return { t, ri, ci, row: t.rows[ri], c: t.rows[ri].cells[ci], col: tableGrid(t)[ri][ci].col };
  }
  const tPlain = (t) => t.rows.every((r) => r.cells.every((c) => !(c.colspan > 1) && !(c.rowspan > 1)));  // 합친 칸이 없다 - 열 넣기·지우기는 이때만(칸 위치 계산이 달라진다)
  /** 그 행을 지워도 되는가 - 세로로 합친 칸이 그 행에서 시작하거나 그 행을 지나가면 안 된다(격자가 어긋난다) */
  const tRowFree = (t, ri) => t.rows[ri].cells.every((c) => !(c.rowspan > 1)) && t.rows[ri].cells.reduce((a, c) => a + (c.colspan > 1 ? c.colspan : 1), 0) === t.cols.length;
  /** 행 넣기 - 위에서 내려와 새 행 자리를 지나가는 세로 병합 칸은 한 행 늘리고, 새 행에는 그 칸이 차지하지 않는 열만큼만 칸을 넣는다 */
  function tAddRow(x, ri, d) {
    const at = ri + d, g = tableGrid(x); let covered = 0;
    for (let r = 0; r < at; r++) for (const y of g[r] || []) { const [cs, rs] = spanOf(y.c); if (r + rs > at) { y.c.rowspan = rs + 1; covered += cs; } }
    x.rows.splice(at, 0, { id: rid("r"), cells: Array.from({ length: Math.max(0, x.cols.length - covered) }, newCell) });  // 모든 열이 덮였으면 칸 없는 행(예전에는 한 칸을 넣어 표가 한 열 넓어졌다)
    return x;
  }
  const tAddCol = (x, ci, d) => { x.cols.splice(ci + d, 0, x.cols[ci]); for (const r of x.rows) r.cells.splice(ci + d, 0, newCell()); return x; };
  const tDelCol = (x, ci) => { x.cols.splice(ci, 1); for (const r of x.rows) r.cells.splice(ci, 1); return x; };
  /** 표 스타일 - 한 번에 고르는 모양(테두리 · 선 · 줄무늬 · 머리글 색의 조합). 고른 뒤 낱낱이 더 고칠 수 있다 */
  const TABLE_STYLES = [
    ["plain", "기본", {}],
    ["band", "줄무늬", { band: true, headFill: "#dbe5f1", line: { c: "#bbbbbb" } }],
    ["soft", "옅은 선", { line: { c: "#bbbbbb" } }],
    ["bold", "굵은 선", { line: { c: "#333333", w: 1 } }],
    ["none", "선 없음", { border: "none" }],
  ];
  /** 지금 표가 어느 스타일과 같은가(같은 것이 없으면 "") */
  const tableStyleOf = (t) => { const key = (v) => { const l = v.line || {}; return JSON.stringify([v.border || "all", l.c ? String(l.c).toLowerCase() : "", l.w === undefined ? "" : +l.w, v.band === true, v.headFill ? String(v.headFill).toLowerCase() : ""]); }, now = key(t); const hit = TABLE_STYLES.find(([, , v]) => key(v) === now); return hit ? hit[0] : ""; };  // 값으로 비교(키 순서·대소문자 무관 - Word 에서 가져온 표의 line 은 {w, c} 순서다)
  const CELL_FILLS = [["", "없음"], ["#eeeeee", "회색"], ["#fff59d", "노랑"], ["#e3f2fd", "하늘"], ["#e8f5e9", "연두"]];
  /** 프리셋 단추 묶음(.pseg) 끝에 [색…] 단추를 붙인다 - 누르면 공용 색 고르기 창(nexa-color.js)이 뜨고, 고른 값은 그 묶음의 단추를 누른 것과 같은 길로 간다(bindColorMore).
   *  list 에 없는 지금 값은 "지금 색" 단추로 보인다 */
  const base6 = (c) => (/^#[0-9a-f]{8}$/i.test(c || "") ? c.slice(0, 7).toLowerCase() : c || "");  // #RRGGBBAA 의 색 부분(투명도는 따로 칸이 있다) - 색 단추의 고른 표시에 쓴다
  const withNow = (list, now) => (now && !list.some(([v]) => v === now) ? [...list, [now, "지금 색"]] : list);
  //   색 종류(COLOR_KIND)가 있는 칸은 분리형(왼쪽 [data-colorlast] = 마지막 색 바로 - 공용 NexaColor 종류: 표 칸 채움 · 머리글 · 바탕 = cell · 표 선 = border · 선 = line) · 오른쪽 = [색…](전과 같은 data-colormore)
  const COLOR_KIND = { "pt-fill": "cell", "pt-headfill": "cell", "pa-fill": "cell", "pt-linec": "border", "po-lc": "line" };
  const moreColor = (html, attr, now) => html.replace(/<\/div>$/, (COLOR_KIND[attr] && window.NexaColor && NexaColor.button
    ? NexaColor.button({ key: COLOR_KIND[attr], cls: "", title: attr === "pt-linec" ? "표 선 색" : attr === "po-lc" ? "선 색" : "채우기", moreTitle: "다른 색 고르기(테마 색 · 표준 색 · 직접 고르기)", more: "색…", attr: `data-colormore="${attr}" data-now="${esc(now || "")}"`, mainAttr: `data-colorlast="${attr}"` })
    : `<button type="button" data-colormore="${attr}" data-now="${esc(now || "")}" title="다른 색 고르기(표준 색 · 직접 고르기)">색…</button>`) + "</div>");
  function bindColorMore() {
    /** 그 묶음의 단추를 누른 것과 같은 길로 값을 보낸다(숨은 단추 - 화면 처리기가 data-<묶음> 값을 읽는다) */
    const send = (near, attr, v) => { if (!near.isConnected) return; const key = attr.replace(/-([a-z])/g, (_, ch) => ch.toUpperCase()), b = document.createElement("button"); b.hidden = true; b.dataset[key] = v; near.parentNode.appendChild(b); b.click(); };
    $("#side").addEventListener("click", (e) => {
      const cl = e.target.closest("[data-colorlast]");
      if (cl && window.NexaColor) {  // 분리형 색 단추의 왼쪽 - 마지막 색 바로(창 없이)
        e.stopPropagation(); e.preventDefault();
        const attr = cl.dataset.colorlast; send(cl, attr, NexaColor.base6(NexaColor.last(COLOR_KIND[attr])));
        return;
      }
      const bl = e.target.closest("[data-bdlast],[data-bdmenu]");
      if (bl && window.NexaColor) {  // 표 테두리 분리형 - 왼쪽 = 마지막 테두리(변 · 굵기 · 모양 · 색)를 고른 칸에 · 오른쪽 ▾ = 공용 테두리 창(세 화면 같은 창 - PG-134 ⑤)
        e.stopPropagation(); e.preventDefault();
        if (bl.dataset.bdlast !== undefined) return cellBorderPick(NexaColor.lastPick("tborder", NexaColor.TB_DEF));
        return NexaColor.openBorder(bl, { groups: colorGroups(), color: (c) => ctx.color(c), onPick: (v) => cellBorderPick(NexaColor.setBorder(v, (c) => ctx.color(c))) });
      }
      const cm = e.target.closest("[data-colormore]"); if (!cm || !window.NexaColor) return;
      e.stopPropagation(); e.preventDefault();
      const attr = cm.dataset.colormore;
      NexaColor.open(cm, {
        value: cm.dataset.now || "", groups: attr === "po-lc" ? colorGroups() : {}, color: (c) => ctx.color(c), noneLabel: attr === "po-lc" ? "검정(기본)" : "없음", lastKey: COLOR_KIND[attr],
        onPick: (v) => send(cm, attr, v || ""),
      });
    }, true);
  }
  /** 속성 탭의 표 절 - 표 / 행 / 열 / 칸(이름·순서는 슬라이드 표 속성과 맞춘다). 같은 일을 칸의 오른쪽 단추 메뉴로도 한다 */
  function tableProps(cc, seg) {
    const { t, ri, ci, row, c, col } = cc, tot = t.cols.reduce((a, v) => a + v, 0) || 1, plain = tPlain(t), m = mergeTargets(t, ri, ci), id = esc(t.id);
    const nsel = pickedCells(t.id, c.id).length;
    // 고른 칸들의 값이 서로 다르면 '섞임'(기준 칸 값을 보이지 않는다 - 세 화면 공통 방향 · DP-P68). 값을 고르면 전처럼 고른 칸 전부에 들어간다
    const pcs = (() => { const want = new Set(pickedCells(t.id, c.id)), l = t.rows.flatMap((r) => r.cells.filter((x) => want.has(x.id))); return l.length ? l : [c]; })();
    const mixed = (f) => pcs.some((x) => f(x) !== f(pcs[0])), mixTag = (k, on) => (on ? ` <span class="hint" data-mixed="${k}">섞임</span>` : "");
    const fFill = (x) => x.fill || "", fVal = (x) => (x.valign === "middle" || x.valign === "bottom" ? x.valign : "top"), fPad = (x) => (typeof x.pad === "number" ? x.pad : "");
    const mFill = mixed(fFill), mVal = mixed(fVal), mPad = mixed(fPad);
    const btn = (k, label, dis, title) => `<button class="chip sm" data-pt-act="${k}"${dis ? " disabled" : ""}${title ? ` title="${esc(title)}"` : ""}>${label}</button>`;
    const needPlain = plain ? "" : "합친 칸이 있는 표는 열을 넣거나 지울 수 없습니다(먼저 칸 나누기)";
    return `<div class="sec"><h3>표 <span class="hint">${t.rows.length}×${t.cols.length}</span></h3><div class="pp" data-pt="${id}">
        <label>스타일</label>${seg("pt-style", TABLE_STYLES.map(([k, n]) => [k, n]), tableStyleOf(t))}
        <label>테두리</label>${seg("pt-border", [["all", "모든 칸"], ["inner-v", "세로선만"], ["none", "없음"]], t.border || "all")}
        <label>너비</label><input type="number" min="10" max="100" step="5" data-ptn="width" value="${Math.round(+t.width >= 10 && +t.width < 100 ? t.width : 100)}" title="본문 너비에 대한 %(100 = 본문 너비에 맞춤)">
        <label>정렬</label>${seg("pt-align", [["left", "왼쪽"], ["center", "가운데"], ["right", "오른쪽"]], t.align === "center" || t.align === "right" ? t.align : "left")}
        <label>들여쓰기(mm)</label><input type="number" min="0" max="100" step="1" data-ptn="indent" value="${+t.indent > 0 ? t.indent : 0}"${t.align === "center" || t.align === "right" ? " disabled" : ""} title="왼쪽 정렬 표를 본문 왼쪽에서 띄운다(0 = 없음 · 가운데·오른쪽 정렬에서는 쓰지 않는다)">
        <label>선 굵기(pt)</label><input type="number" min="0.25" max="6" step="0.25" data-ptn="linew" value="${t.line && +t.line.w > 0 ? t.line.w : 0.5}" title="표의 모든 선 굵기(기본 0.5pt)">
        <label>선 색</label>${moreColor(seg("pt-linec", withNow([["", "기본"], ["#333333", "검정"], ["#bbbbbb", "옅게"]], (t.line && t.line.c) || ""), (t.line && t.line.c) || ""), "pt-linec", t.line && t.line.c)}
        <label>칸 여백(mm)</label><input type="number" min="0" max="10" step="0.5" data-ptn="pad" value="${typeof t.pad === "number" ? t.pad : ""}" placeholder="기본" title="칸 안쪽 여백(네 변 같게) - 비우면 기본">
        <label>줄무늬</label>${seg("pt-band", [["off", "없음"], ["on", "있음"]], t.band === true ? "on" : "off")}
        <label>머리글 색</label>${moreColor(seg("pt-headfill", withNow([["", "기본"], ["#dbe5f1", "하늘"], ["#e2efda", "연두"], ["#fff2cc", "노랑"]], t.headFill || ""), t.headFill || ""), "pt-headfill", t.headFill)}
        <label>열 비율</label><input type="text" data-ptt="cols" value="${t.cols.map((v) => r1(v / tot * 100)).join(", ")}" title="열 너비 비율(%) - 열 수만큼 쉼표로 나눠 적는다">
        <div class="full">${btn("fit", "내용에 맞춤", false, "열마다 가장 긴 글이 한 줄에 들어가는 너비로(본문 너비를 넘으면 그 비율로 본문 너비에 맞춘다)")} ${btn("even", "열 너비 고르게")} ${btn("even-rows", "행 높이 고르게", false, "고른 행들(범위가 없으면 모든 행)의 높이를 가장 높은 행에 맞춘다")}</div>
        <div class="full">${btn("to-text", "표를 글로", false, "행마다 한 문단 · 칸은 탭으로")} ${btn("split-table", "여기서 표 나누기", ri < 1, "이 행부터 아래를 새 표로")} ${btn("del", "표 지우기")}</div></div></div>
      <div class="sec"><h3>행 <span class="hint">${ri + 1}번째</span></h3><div class="pp" data-pt="${id}">
        <label>머리글 행</label>${seg("pt-head", [["on", "있음"], ["off", "없음"]], row.head ? "on" : "off")}
        <label>높이</label><input type="number" min="0" step="1" data-ptn="rowh" value="${+row.h > 0 ? r1(+row.h) : ""}" placeholder="자동" title="행의 최소 높이(mm) - 비우면 글에 맞춘다. 글이 더 많으면 늘어난다">
        <div class="full">${btn("row-above", "위에 넣기")} ${btn("row-below", "아래에 넣기")} ${btn("row-del", "지우기", t.rows.length < 2)}</div></div></div>
      <div class="sec"><h3>열 <span class="hint">${col + 1}번째</span></h3><div class="pp" data-pt="${id}">
        <label>너비</label><input type="number" min="3" max="95" step="1" data-ptn="colw" value="${r1(t.cols[col] / tot * 100)}" title="이 열의 너비(표 너비의 %) - 나머지 열이 비율대로 나눠 가진다"${t.cols.length < 2 ? " disabled" : ""}>
        <label>정렬</label><div class="pseg"><button data-pt-act="sort-asc"${plain ? "" : " disabled"} title="이 열의 글로 행을 오름차순 정렬(머리글 행은 그대로)">오름차순</button><button data-pt-act="sort-desc"${plain ? "" : " disabled"} title="내림차순 정렬">내림차순</button></div>
        <div class="full">${btn("col-left", "왼쪽에 넣기")} ${btn("col-right", "오른쪽에 넣기")} ${btn("col-del", "지우기", t.cols.length < 2)}</div></div></div>
      <div class="sec"><h3>칸${nsel > 1 ? ` <span class="hint">${nsel}개 선택</span>` : ""}</h3><div class="pp" data-pt="${id}">
        <label>채우기${mixTag("fill", mFill)}</label>${moreColor(seg("pt-fill", withNow(CELL_FILLS, mFill ? "" : c.fill || ""), mFill ? null : c.fill || ""), "pt-fill", mFill ? "" : c.fill)}
        <label>세로 맞춤${mixTag("valign", mVal)}</label>${seg("pt-valign", [["top", "위"], ["middle", "가운데"], ["bottom", "아래"]], mVal ? null : fVal(c))}
        <label>칸 여백(mm)</label><input type="number" min="0" max="10" step="0.5" data-ptn="cellpad" value="${mPad ? "" : fPad(c)}" placeholder="${mPad ? "섞임" : "표와 같게"}"${mPad ? ' data-mixed="pad"' : ""} title="이 칸(고른 칸들)만의 여백 - 비우면 표의 칸 여백을 따른다">
        <label>테두리</label><div class="pseg">${window.NexaColor && NexaColor.borderButton ? NexaColor.borderButton({ cls: "", title: "테두리", moreTitle: "테두리 ▾", mainAttr: "data-bdlast", attr: "data-bdmenu" }) : ""}</div>
        <label>고르기</label><div class="pseg"><button data-pt-sel="row" title="이 행의 칸을 모두 고른다">행</button><button data-pt-sel="col" title="이 열의 칸을 모두 고른다">열</button><button data-pt-sel="table" title="표의 칸을 모두 고른다">표 전체</button></div>
        <div class="full">${nsel > 1 ? btn("merge-sel", "고른 칸 합치기") : btn("merge-right", "오른쪽 칸과 합치기", m.right < 0) + " " + btn("merge-below", "아래 칸과 합치기", m.below < 0)} ${btn("split", "칸 나누기…", nsel > 1, "이 칸을 열 수 × 행 수로 나눈다(합치지 않은 칸도)")}</div>
        <div class="full hint">여러 칸 고르기: 칸에서 다른 칸으로 끌거나, 다른 칸을 Shift+누르기 · 열 너비: 칸 사이 세로 선을 끌기</div></div></div>`;
  }
  /** 속성 탭의 표 단추 → 표 고치기. 고친 뒤에도 같은 칸을 대상으로 둔다(지운 칸이면 이웃 칸) */
  function tablePropClick(d) {
    const cc = curCell(); if (!cc) return;
    const { t, ri, ci } = cc, tid = t.id, keep = S.cell.cid, ch = (fn, k) => changeTable(tid, fn, k || keep);
    const picked = (x) => { const want = new Set(pickedCells(tid, keep)); return x.rows.flatMap((r) => r.cells.filter((c) => want.has(c.id))); };  // 고른 칸들(범위가 없으면 커서가 있는 칸)
    if (d.ptStyle) ch((x) => { const st = TABLE_STYLES.find(([k]) => k === d.ptStyle); if (!st) return x; for (const k of ["border", "line", "band", "headFill"]) delete x[k]; return Object.assign(x, JSON.parse(JSON.stringify(st[2]))); });
    else if (d.ptBorder) ch((x) => { if (d.ptBorder === "all") delete x.border; else x.border = d.ptBorder; return x; });
    else if (d.ptAlign) ch((x) => { if (d.ptAlign === "left") delete x.align; else x.align = d.ptAlign; return x; });
    else if (d.ptHead) ch((x) => { if (d.ptHead === "on") x.rows[ri].head = true; else delete x.rows[ri].head; return x; });
    else if (d.ptFill !== undefined) ch((x) => { for (const c of picked(x)) { if (d.ptFill) c.fill = d.ptFill; else delete c.fill; } return x; });
    else if (d.ptValign) ch((x) => { for (const c of picked(x)) { if (d.ptValign === "top") delete c.valign; else c.valign = d.ptValign; } return x; });
    else if (d.ptLinec !== undefined) ch((x) => { const l = { ...(x.line || {}) }; if (d.ptLinec) l.c = d.ptLinec; else delete l.c; if (Object.keys(l).length) x.line = l; else delete x.line; return x; });
    else if (d.ptHeadfill !== undefined) ch((x) => { if (d.ptHeadfill) x.headFill = d.ptHeadfill; else delete x.headFill; return x; });
    else if (d.ptBand) ch((x) => { if (d.ptBand === "on") x.band = true; else delete x.band; return x; });
    else if (d.ptSel) selectLine(d.ptSel);
    else if (d.ptAct === "merge-sel") mergeSel(tid, keep);
    else if (d.ptAct === "fit") fitCols(tid, keep);
    else if (d.ptAct === "even") ch((x) => { x.cols = NexaTable.evenSizes(x.cols, 0, x.cols.length - 1, { digits: 1, total: 100, keepSum: false }); return x; });  // 공용(nexa-table.js) - 열마다 100 % ÷ 열 수(0.1 반올림 · 나머지는 맞추지 않는다 - 옛 계산 그대로)
    else if (d.ptAct === "del") changeTable(tid, () => null);
    else if (d.ptAct === "even-rows") evenRows(tid, keep);
    else if (d.ptAct === "to-text") tableToText(tid);
    else if (d.ptAct === "split-table") splitTable(tid, ri);
    else if (d.ptAct === "sort-asc" || d.ptAct === "sort-desc") tableSort(tid, cc.col, d.ptAct === "sort-desc");
    else if (["row-above", "row-below", "row-del", "col-left", "col-right", "col-del"].includes(d.ptAct)) tableLines(tid, keep, d.ptAct);  // 범위를 골랐으면 고른 줄 수만큼
    else if (d.ptAct === "merge-right") mergeCell(tid, ri, ci, "right", keep);
    else if (d.ptAct === "merge-below") mergeCell(tid, ri, ci, "below", keep);
    else if (d.ptAct === "split") splitCellAsk(tid, keep);
  }
  /** 속성 탭의 표 입력 칸(너비 · 행 높이 · 열 너비 · 열 비율) - 입력 칸의 초점은 그대로 둔다 */
  function tablePropInput(d, value) {
    const cc = curCell(); if (!cc) return;
    const { t, ri, col } = cc, tid = t.id, keep = S.cell.cid, ch = (fn) => changeTable(tid, fn, keep, true), v = +value;
    if (d.ptn === "cellpad") { const want = new Set(pickedCells(tid, keep)), on = String(value).trim() !== "" && isFinite(v) && v >= 0; ch((x) => { for (const r of x.rows) for (const c of r.cells) if (want.has(c.id)) { if (on) c.pad = r1(Math.min(10, v)); else delete c.pad; } return x; }); }
    else if (d.ptn === "indent") ch((x) => { if (String(value).trim() && isFinite(v) && v > 0) x.indent = r1(Math.min(100, v)); else delete x.indent; return x; });
    else if (d.ptn === "width") { if (!isFinite(v)) return; const w = Math.max(10, Math.min(100, Math.round(v))); ch((x) => { if (w >= 100) delete x.width; else x.width = w; return x; }); }
    else if (d.ptn === "rowh") ch((x) => { if (String(value).trim() && isFinite(v) && v > 0) x.rows[ri].h = r1(Math.min(250, v)); else delete x.rows[ri].h; return x; });
    else if (d.ptn === "linew") ch((x) => { const l = { ...(x.line || {}) }; if (isFinite(v) && v > 0 && Math.abs(v - 0.5) > 1e-6) l.w = Math.max(0.25, Math.min(6, Math.round(v * 4) / 4)); else delete l.w; if (Object.keys(l).length) x.line = l; else delete x.line; return x; });
    else if (d.ptn === "pad") ch((x) => { if (String(value).trim() && isFinite(v) && v >= 0) x.pad = Math.min(10, r1(v)); else delete x.pad; return x; });
    else if (d.ptn === "colw") {
      if (!isFinite(v) || t.cols.length < 2) return;
      const w = Math.max(3, Math.min(95, v)), rest = t.cols.reduce((a, c, k) => a + (k === col ? 0 : c), 0) || 1;
      ch((x) => { x.cols = x.cols.map((c, k) => (k === col ? r1(w) : r1(c / rest * (100 - w)))); return x; });
    } else if (d.ptt === "cols") {
      const a = String(value).split(/[,\s]+/).filter(Boolean).map(Number);
      if (a.length !== t.cols.length || a.some((n) => !isFinite(n) || n <= 0)) { toast(`열 비율은 열 수(${t.cols.length}개)만큼 양수를 쉼표로 나눠 적습니다`); return; }
      ch((x) => { x.cols = a.map(r1); return x; });
    }
  }
  const tableGrid = (t) => P.tableGrid(t);  // 칸이 놓인 격자 열 번호(page-render.js)
  const spanOf = (c) => [c.colspan > 1 ? c.colspan : 1, c.rowspan > 1 ? c.rowspan : 1];
  /** 합칠 수 있는 이웃 - 오른쪽(같은 행의 다음 칸, 세로 크기가 같고 맞닿음) · 아래(바로 아래 행에서 같은 열·같은 너비로 시작하는 칸) */
  /** 고른 칸 합치기(속성 탭 · 오른쪽 클릭 메뉴 - 슬라이드 '고른 칸 합치기'와 같은 이름) - 직사각형이 아니면 알림만 */
  function mergeSel(tid, keep) {
    const ids = pickedCells(tid, keep), i = blocks().findIndex((b) => b.id === tid), probe = i < 0 ? null : JSON.parse(JSON.stringify(blocks()[i]));
    if (!probe || !mergeRange(probe, ids)) { toast("직사각형으로 고른 칸만 합칠 수 있습니다"); return; }
    S.csel = null;
    changeTable(tid, (x) => { mergeRange(x, ids); return x; }, ids.find((id2) => probe.rows.some((r) => r.cells.some((c) => c.id === id2))));
  }
  /** 고른 칸을 합칠 수 있나(메뉴 켜짐 - 사본으로 해 본다) */
  const canMergeSel = (t, ids) => ids.length > 1 && !!mergeRange(JSON.parse(JSON.stringify(t)), ids);
  function mergeTargets(t, ri, ci) {  // 이웃 계산은 공용(NexaTable.mergeTargets - 슬라이드 표와 같은 규칙) · 여기는 격자 자리 ↔ 행 안 칸 번호만
    const g = tableGrid(t), me = g[ri][ci], [cs, rs] = spanOf(me.c), bx = cellBoxes(t), nc = Math.max(t.cols.length, ...bx.map((b) => b.col + b.cs));
    const m = NexaTable.mergeTargets(Math.max(t.rows.length, ...bx.map((b) => b.r + b.rs)), nc, bx.map((b) => ({ r: b.r, c: b.col, rs: b.rs, cs: b.cs })), ri, me.col);
    const right = m && m.right && g[ri][ci + 1] && g[ri][ci + 1].col === m.right.c ? ci + 1 : -1;
    const below = m && m.below && g[m.below.r] ? g[m.below.r].findIndex((x) => x.col === m.below.c) : -1;
    return { right, below, belowRow: ri + rs, cs, rs };
  }
  function mergeCell(tid, ri, ci, dir, keep) {
    changeTable(tid, (x) => {
      const m = mergeTargets(x, ri, ci), c = x.rows[ri].cells[ci];
      const take = (o) => { const add = (o.blocks || []).filter((b) => !(T.isText(b) && !b.runs.length)); c.blocks = [...(c.blocks || []).filter((b, k, a) => a.length === 1 || !(T.isText(b) && !b.runs.length) || add.length === 0), ...add]; if (!c.blocks.length) c.blocks = [newPara()]; };
      if (dir === "right" && m.right >= 0) { const o = x.rows[ri].cells[m.right]; c.colspan = m.cs + spanOf(o)[0]; take(o); x.rows[ri].cells.splice(m.right, 1); }
      else if (dir === "below" && m.below >= 0) { const o = x.rows[m.belowRow].cells[m.below]; c.rowspan = m.rs + spanOf(o)[1]; take(o); x.rows[m.belowRow].cells.splice(m.below, 1); }
      return x;
    }, keep);
  }
  /** 합친 칸을 다시 나눈다 - 가로는 그 행에, 세로는 아래 행들의 제 열 자리에 빈 칸을 넣는다 */
  function splitCell(tid, ri, ci, keep) {
    changeTable(tid, (x) => {
      const g = tableGrid(x), me = g[ri][ci], [cs, rs] = spanOf(me.c), c = x.rows[ri].cells[ci];
      delete c.colspan; delete c.rowspan;
      x.rows[ri].cells.splice(ci + 1, 0, ...Array.from({ length: cs - 1 }, newCell));
      for (let r = 1; r < rs; r++) {
        const line = g[ri + r] || [], at = line.filter((y) => y.col < me.col).length;  // 그 행에서 이 열보다 앞에 있는 칸 수 = 끼워 넣을 자리
        x.rows[ri + r].cells.splice(at, 0, ...Array.from({ length: cs }, newCell));
      }
      return x;
    }, keep);
  }
  // ---------------------------------------------------------------- 표 - 합친 칸을 아는 구조 작업(격자가 어긋나지 않게)
  /** 격자 열 k 앞에 새 열 - 그 자리를 가로지르는 합친 칸(위에서 내려온 것 포함)은 한 칸 넓히고, 나머지 행에는 빈 칸을 제 자리에 넣는다 */
  function tInsCol(x, k) {
    const g = tableGrid(x), bx = cellBoxes(x), grow = new Set(), w = x.cols[Math.max(0, Math.min(k, x.cols.length - 1))];
    x.rows.forEach((row, r) => {
      const cross = bx.find((b) => b.r <= r && r < b.r + b.rs && b.col < k && k < b.col + b.cs);
      if (cross) grow.add(cross); else row.cells.splice(g[r].filter((y) => y.col < k).length, 0, newCell());
    });
    for (const b of grow) b.c.colspan = b.cs + 1;
    x.cols.splice(k, 0, w);
    return x;
  }
  /** 격자 열 k 지우기 - 그 열에 걸친 합친 칸은 한 칸 좁히고, 그 열만 차지하는 칸은 지운다 */
  function tRemCol(x, k) {
    for (const b of cellBoxes(x)) {
      if (!(b.col <= k && k < b.col + b.cs)) continue;
      if (b.cs > 1) { if (b.cs - 1 > 1) b.c.colspan = b.cs - 1; else delete b.c.colspan; }
      else { const row = x.rows[b.r], i = row.cells.indexOf(b.c); if (i >= 0) row.cells.splice(i, 1); }
    }
    x.cols.splice(k, 1);
    return x;
  }
  /** 행 r 지우기 - 위에서 내려와 걸친 합친 칸은 한 행 줄이고, 그 행에서 시작해 아래로 이어지는 합친 칸은 아래 행의 제 자리로 옮긴다(한 행 줄여서) */
  function tRemRow(x, r) {
    const g = tableGrid(x), bx = cellBoxes(x).filter((b) => b.r <= r && r < b.r + b.rs).sort((a, b) => a.col - b.col); let moved = 0;
    for (const b of bx) {
      if (b.rs === 1) continue;
      if (b.rs - 1 > 1) b.c.rowspan = b.rs - 1; else delete b.c.rowspan;
      if (b.r === r && x.rows[r + 1]) { x.rows[r + 1].cells.splice((g[r + 1] || []).filter((y) => y.col < b.col).length + moved, 0, b.c); moved++; }
    }
    x.rows.splice(r, 1);
    return x;
  }
  /** 칸 나누기(워드의 셀 분할) - 그 칸을 n열 × m행으로. 지금 걸친 열·행이 모자라면 격자에 열·행을 끼워 넣고(같은 열·행의 다른 칸은 그만큼 합친 칸이 된다), 글은 첫 칸에 둔다 */
  function tSplitCell(x, cid, n, m) {
    const find = () => cellBoxes(x).find((q) => q.c.id === cid), bx0 = cellBoxes(x), b0 = bx0.find((q) => q.c.id === cid); if (!b0) return x;
    const plan = NexaTable.splitCell({ rows: x.rows.length, cols: x.cols.length, merges: bx0.filter((q) => q.cs > 1 || q.rs > 1).map((q) => ({ r: q.r, c: q.col, rs: q.rs, cs: q.cs })) }, b0.r, b0.col, n, m);  // 가를 줄 · 조각 크기 = 공용(nexa-table.js - 슬라이드 표와 같은 계획)
    if (!plan) return x;
    for (const k of plan.colSplits) {  // 칸의 마지막 열을 둘로 가른다
      const w = x.cols[k];
      for (const q of cellBoxes(x)) if (q.col <= k && k < q.col + q.cs) q.c.colspan = q.cs + 1;
      x.cols.splice(k, 1, w / 2, w / 2);
    }
    for (const k of plan.rowSplits) {  // 칸의 마지막 행을 둘로 가른다
      const row = { id: rid("r"), cells: [] };
      for (const q of cellBoxes(x)) if (q.r <= k && k < q.r + q.rs) q.c.rowspan = q.rs + 1;
      if (x.rows[k].h > 0) { x.rows[k].h = r1(x.rows[k].h / 2); row.h = x.rows[k].h; }
      if (x.rows[k].head) row.head = true;
      x.rows.splice(k + 1, 0, row);
    }
    const b = find(), g = tableGrid(x), at = {}; for (let r = b.r; r < b.r + b.rs; r++) at[r] = (g[r] || []).filter((y) => y.col < b.col).length;
    const src = b.c, cw = plan.cw, rh = plan.rh;
    x.rows[b.r].cells.splice(at[b.r], 1);
    let rr = b.r;
    for (let i = 0; i < m; i++) {
      const cells = cw.map((span, j) => {
        const c = i === 0 && j === 0 ? src : { ...newCell(), ...(src.fill ? { fill: src.fill } : {}), ...(src.valign ? { valign: src.valign } : {}) };
        if (span > 1) c.colspan = span; else delete c.colspan;
        if (rh[i] > 1) c.rowspan = rh[i]; else delete c.rowspan;
        return c;
      });
      x.rows[rr].cells.splice(at[rr], 0, ...cells); rr += rh[i];
    }
    return x;
  }
  // 입력 물음은 공용 대화 상자(nexa-dialog.js - 세 편집기 같은 모양). 물음이 떠 있는 사이 문서가 밖에서 바뀌었으면(다시 읽기) 그만둔다 - 낡은 문서에 쓰지 않게
  const sameDoc = (d0) => S.deck === d0 || (toast("그 사이 문서가 밖에서 바뀌어 그만두었습니다 - 다시 해 주세요", 4000), false);
  async function ask(text, value, o) { const d0 = S.deck, t = await NexaDialog.prompt(text, value, o); return t === null || !sameDoc(d0) ? null : t; }
  /** 고른 글에 서식을 거는 물음(링크 · 각주 · 미주 · 윗주) - 대화 상자가 초점을 가져가므로 물은 뒤 그 편집기의 고르던 범위를 되살린다 */
  async function askSel(e0, text, value, o) {
    const sel = e0.selection ? e0.selection() : null, t = await ask(text, value, o); if (t === null) return null;
    if (sel && e0.select) { try { if (e0.focus) e0.focus(); e0.select(sel.a, sel.f); } catch (e) { toast("고르던 글을 찾지 못해 그만두었습니다"); return null; } }
    return t;
  }
  /** 칸 나누기 창 - 열 수 × 행 수를 묻는다(합친 칸이면 원래 칸 수가 기본값) */
  async function splitCellAsk(tid, cid) {
    const t = blockAt(tid), b = t && cellBoxes(t).find((q) => q.c.id === cid); if (!b) return;
    const ans = await ask("칸 나누기 - 열 수 × 행 수", b.cs > 1 || b.rs > 1 ? `${b.cs}×${b.rs}` : "2×1", { title: "칸 나누기", ok: "나누기" }); if (!ans) return;
    const mm = ans.match(/(\d+)\D+(\d+)/) || (/^\s*\d+\s*$/.test(ans) ? [0, ans.trim(), "1"] : null); if (!mm) { toast("열 수 × 행 수 꼴로 적어 주세요(예: 2×1)"); return; }
    const n = Math.max(1, Math.min(10, +mm[1])), m = Math.max(1, Math.min(10, +mm[2]));
    if (n === 1 && m === 1 && b.cs === 1 && b.rs === 1) return;
    if (t.cols.length + Math.max(0, n - b.cs) > 20) { toast("열이 너무 많아집니다(20열까지)"); return; }
    S.csel = null;
    changeTable(tid, (x) => tSplitCell(x, cid, n, m), cid);
  }
  // ---------------------------------------------------------------- 표 - 가장자리로 행·열·표 고르기 · 키보드
  /** 그 칸에서 한 칸 옆(dr · dc = -1 | 0 | 1)의 칸 id - 합친 칸은 통째로 건너뛴다. 표 끝이면 null */
  function cellNeighbor(t, cid, dr, dc) {
    const bx = cellBoxes(t), me = bx.find((x) => x.c.id === cid); if (!me) return null;
    const r = dr > 0 ? me.r + me.rs : dr < 0 ? me.r - 1 : me.r, col = dc > 0 ? me.col + me.cs : dc < 0 ? me.col - 1 : me.col;
    const n = bx.find((x) => x.r <= r && r < x.r + x.rs && x.col <= col && col < x.col + x.cs);
    return n ? n.c.id : null;
  }
  /** 그 칸의 글 처음(start) 또는 끝(end)에 커서 */
  function focusCellEdge(cid, where) {
    const k = cellEds.get(cid); if (!k || !k.host.isConnected) return false;
    k.host.focus(); cur = k.ce; S.cell = { tid: k.tid, cid };
    const rg = document.createRange(); rg.selectNodeContents(k.host); rg.collapse(where === "start"); const sl = getSelection(); sl.removeAllRanges(); sl.addRange(rg);
    return true;
  }
  /** 칸 안에서 커서가 어디에 닿아 있는가 - start(글 맨 앞) · end(맨 뒤) · first(첫 줄) · last(마지막 줄). 글을 골라 놓았으면 모두 false(칸 안에서 움직인다) */
  function caretEdges(host) {
    const sl = getSelection(); if (!sl || !sl.rangeCount || !host.contains(sl.focusNode)) return { start: true, end: true, first: true, last: true };
    if (!sl.isCollapsed) return { start: false, end: false, first: false, last: false };
    const pre = document.createRange(); pre.selectNodeContents(host); pre.setEnd(sl.focusNode, sl.focusOffset);
    const post = document.createRange(); post.selectNodeContents(host); post.setStart(sl.focusNode, sl.focusOffset);
    const hr = host.getBoundingClientRect(), fe = sl.focusNode.nodeType === 1 ? sl.focusNode : sl.focusNode.parentElement;
    const rc = sl.getRangeAt(0).getClientRects()[0] || (fe || host).getBoundingClientRect(), lh = parseFloat(getComputedStyle(host).lineHeight) || rc.height || 16;
    return { start: !pre.toString().length, end: !post.toString().length, first: rc.top - hr.top < lh * 0.8, last: hr.bottom - rc.bottom < lh * 0.8 };
  }
  /** 고른 범위(없으면 그 칸 하나)가 차지하는 격자 - 행 r0~r1(끝 제외) · 열 c0~c1(끝 제외) · rows = 행 수 · cols = 열 수 */
  function spanFor(t, cid) {
    const ids = S.csel && !S.csel.loose && S.csel.tid === t.id && S.csel.ids.includes(cid) ? new Set(S.csel.ids) : new Set([cid]);  // 떨어진 선택(loose)은 줄 수를 세지 않는다 - 그 칸 한 줄
    const bx = cellBoxes(t).filter((x) => ids.has(x.c.id)); if (!bx.length) return null;
    const r0 = Math.min(...bx.map((x) => x.r)), r1 = Math.max(...bx.map((x) => x.r + x.rs)), c0 = Math.min(...bx.map((x) => x.col)), c1 = Math.max(...bx.map((x) => x.col + x.cs));
    return { r0, r1, c0, c1, rows: r1 - r0, cols: c1 - c0 };
  }
  /** 고른 줄 수만큼 행·열을 넣거나 지운다(범위가 없으면 한 줄) - what: row-above · row-below · row-del · col-left · col-right · col-del. 못 하면 알림을 띄우고 false */
  function tableLines(tid, cid, what) {
    const t = blockAt(tid); if (!t) return false;
    const sp = spanFor(t, cid); if (!sp) return false;
    if (what === "row-del" && t.rows.length - sp.rows < 1) { toast("표의 모든 행을 지울 수는 없습니다(표 지우기를 씁니다)"); return false; }
    if (what === "col-del" && t.cols.length - sp.cols < 1) { toast("표의 모든 열을 지울 수는 없습니다(표 지우기를 씁니다)"); return false; }
    if (what.startsWith("col") && !what.endsWith("-del") && t.cols.length + sp.cols > 20) { toast("열이 너무 많아집니다(20열까지)"); return false; }
    if (what.endsWith("-del")) S.csel = null;  // 지운 칸의 범위는 남기지 않는다
    changeTable(tid, (x) => {
      if (what === "row-above") for (let i = 0; i < sp.rows; i++) tAddRow(x, sp.r0, 0);
      else if (what === "row-below") for (let i = 0; i < sp.rows; i++) tAddRow(x, sp.r1 - 1, 1);
      else if (what === "row-del") for (let r = sp.r1 - 1; r >= sp.r0; r--) tRemRow(x, r);
      else if (what === "col-left") for (let i = 0; i < sp.cols; i++) tInsCol(x, sp.c0);
      else if (what === "col-right") for (let i = 0; i < sp.cols; i++) tInsCol(x, sp.c1);
      else if (what === "col-del") for (let k = sp.c1 - 1; k >= sp.c0; k--) tRemCol(x, k);
      x.rows = x.rows.filter((r) => r.cells.length || cellBoxes(x).some((q) => q.r < x.rows.indexOf(r) && q.r + q.rs > x.rows.indexOf(r)));  // 칸이 하나도 안 남은 행(위의 합친 칸이 덮지도 않는)은 없앤다
      return x;
    }, cid);
    if (!S.cell) {  // 대상 칸이 지워졌다 - 가까운 칸으로
      const t2 = blockAt(tid), bx = t2 ? cellBoxes(t2) : [], near = bx.find((q) => q.r >= Math.min(sp.r0, t2.rows.length - 1) && q.col >= Math.min(sp.c0, t2.cols.length - 1)) || bx[bx.length - 1];
      if (near) { focusCellEdge(near.c.id, "start"); renderProps(true); }
    }
    return true;
  }
  /** 고른 칸들의 글을 비운다(Delete · Backspace) - 칸·서식은 그대로 */
  function clearRangeText() {
    if (!S.csel) return;
    const tid = S.csel.tid, want = new Set(S.csel.ids);
    changeTable(tid, (x) => { for (const r of x.rows) for (const c of r.cells) if (want.has(c.id)) c.blocks = [newPara()]; return x; }, S.cell && want.has(S.cell.cid) ? S.cell.cid : S.csel.ids[0]);
  }
  /** 고른 범위 전체에 서식을 거는 편집기 대역 - 서식 막대·도구줄이 편집기와 같은 이름의 함수(toggle · setMark · blockAttrs)를 그대로 부른다 */
  function rangeEditor() {
    const tid = S.csel.tid, want = new Set(S.csel.ids), base = cur || ed;
    const len = (b) => (b.runs || []).reduce((a, r) => a + String(r.t || "").length, 0);
    const texts = () => { const t = blockAt(tid); return t ? t.rows.flatMap((r) => r.cells.filter((c) => want.has(c.id)).flatMap((c) => c.blocks.filter(T.isText))) : []; };
    const each = (fn) => changeTable(tid, (x) => { for (const r of x.rows) for (const c of r.cells) if (want.has(c.id)) c.blocks = c.blocks.map((b) => (T.isText(b) ? fn(b) : b)); return x; }, S.cell && S.cell.cid);
    return {
      toggle: (key) => { const runs = texts().flatMap((b) => b.runs || []).filter((r) => String(r.t || "").length), on = !(runs.length && runs.every((r) => r[key])); each((b) => ({ ...b, runs: T.setMark(b.runs || [], 0, len(b), key, on ? true : null) })); },
      setMark: (key, v) => each((b) => ({ ...b, runs: T.setMark(b.runs || [], 0, len(b), key, v == null || v === "" ? null : v) })),
      blockAttrs: (attrs) => each((b) => { const y = { ...b }; for (const [k, v] of Object.entries(attrs)) { if (v == null) delete y[k]; else y[k] = v; } return y; }),
      state: () => base.state(), selection: () => base.selection(), focus: () => {},
    };
  }
  /** 서식을 받을 편집기 - 칸 범위를 골랐으면 그 범위 전체, 아니면 지금 편집기(본문 또는 칸) */
  const fmtEd = () => (S.csel && S.csel.ids.length > 1 ? rangeEditor() : cur || ed);
  /** 표 가장자리에서 행·열·표 고르기(워드와 같은 자리) - 표 왼쪽 바깥 22px = 그 행 · 위쪽 바깥 14px = 그 열 · 왼쪽 위 모서리 = 표 전체. 끌면 여러 줄 · Shift+누르기 = 앞서 고른 줄부터 */
  function bindTableEdges() {
    const realRow = (tr) => tr.dataset.id && !tr.classList.contains("pg-headrep") && !tr.classList.contains("pg-gaprow");
    const tidOf = (tb) => { const td = tb.querySelector("td[data-id], th[data-id]"), k = td && cellEds.get(td.dataset.id); return k ? k.tid : null; };
    // 다단 구역에서는 같은 높이에 여러 단의 행이 있다 - x 가 그 행의 가로 범위(왼쪽 가장자리 구역 22px 포함)에 드는 행을 먼저, 없으면 높이만 맞는 첫 행
    const rowAt = (tb, t, y, x) => {
      let any = null;
      for (const tr of tb.rows) {
        if (!realRow(tr)) continue; const r = tr.getBoundingClientRect(); if (y < r.top || y >= r.bottom) continue;
        if (x === undefined || (x >= r.left - 22 && x < r.right)) return t.rows.findIndex((q) => q.id === tr.dataset.id);
        if (!any) any = tr;
      }
      return any ? t.rows.findIndex((q) => q.id === any.dataset.id) : -1;
    };
    /** 표가 화면에 보이는 조각들의 상자 - 조각 = 빈 행(pg-gaprow)으로 끊기거나 옆 단의 첫 행(pg-colfirst)에서 새로 시작하는 행 묶음 */
    const fragsOf = (tb) => {
      const out = []; let first = null, last = null;
      const flush = () => { if (first) { const a = first.getBoundingClientRect(), z = last.getBoundingClientRect(); out.push({ top: a.top, bottom: z.bottom, left: a.left, right: a.right }); } first = last = null; };
      for (const tr of tb.rows) {
        if (tr.classList.contains("pg-gaprow")) { flush(); continue; }
        if (tr.classList.contains("pg-colfirst")) flush();
        if (!first) first = tr; last = tr;
      }
      flush(); return out;
    };
    const colAt = (tb, t, x) => {
      const bx = cellBoxes(t); let best = null;
      for (const td of tb.querySelectorAll("td[data-id], th[data-id]")) {
        if (td.closest("tr.pg-headrep")) continue;
        const r = td.getBoundingClientRect(); if (x < r.left || x >= r.right) continue;
        const b = bx.find((q) => q.c.id === td.dataset.id); if (b && (!best || b.cs < best.cs)) best = { ...b, left: r.left, width: r.width };
      }
      if (!best) return -1;
      return best.cs > 1 ? best.col + Math.min(best.cs - 1, Math.floor((x - best.left) / (best.width / best.cs))) : best.col;
    };
    const edgeAt = (e) => {
      if (!e.target.closest || !e.target.closest("#paper") || e.target.closest("#objs, #objsBack .pg-obj, input, textarea, select")) return null;
      for (const tb of document.querySelectorAll("#ed table.pg-table")) {
        // 표는 하나지만 화면에서는 조각으로 나뉘어 보인다(쪽을 넘으면 빈 행 pg-gaprow 뒤 · 다단 구역에서는 옆 단으로 옮겨진 pg-colfirst 부터).
        // 가장자리 구역은 조각마다 본다: 왼쪽 22px = 행 · 위 14px = 열 · 모서리 = 표 전체. Word 처럼 어느 조각에서 골라도 그 열 · 표 전체가 골라진다
        const r = tb.getBoundingClientRect(), multi = !!tb.querySelector("tr.pg-colrow");  // 다단 조각은 표 상자 밖(옆 단)에 그려진다 - 표 상자로 미리 거르지 않는다
        if (!multi && (e.clientY < r.top - 14 || e.clientY >= r.bottom || e.clientX < r.left - 22 || e.clientX >= r.right)) continue;
        const f = fragsOf(tb).find((q) => e.clientY >= q.top - 14 && e.clientY < q.bottom && e.clientX >= q.left - 22 && e.clientX < q.right); if (!f) continue;
        const rowZone = e.clientX < f.left + 3, colZone = e.clientY < f.top + 3; if (!rowZone && !colZone) continue;
        const tid = tidOf(tb), t = tid && blockAt(tid); if (!t || t.type !== "table") continue;
        if (rowZone && colZone) return { what: "table", tid, tb, t, at: 0 };
        const at = rowZone ? rowAt(tb, t, e.clientY, e.clientX) : colAt(tb, t, e.clientX); if (at < 0) continue;
        return { what: rowZone ? "row" : "col", tid, tb, t, at };
      }
      return null;
    };
    const pick = (tid, what, a, z) => {
      const t = blockAt(tid); if (!t) return;
      const lo = Math.min(a, z), hi = Math.max(a, z);
      const ids = cellBoxes(t).filter((x) => what === "table" || (what === "row" ? x.r <= hi && x.r + x.rs > lo : x.col <= hi && x.col + x.cs > lo)).map((x) => x.c.id); if (!ids.length) return;
      focusCellEdge(ids[0], "start");
      S.csel = ids.length > 1 ? { tid, ids, a: ids[0], z: ids[ids.length - 1], line: { what, a, z } } : null;
      drawCellRange(); renderProps(true); updTools();
    };
    // 다단 틈 클릭(gapPick)에서 고른 조각이 표일 때 - 그 높이의 행 고르기(가장자리 길과 같은 pick). 함수 속성이라 정의 전 접근(TDZ) 걱정이 없다
    bindTableEdges.rowPick = (tb, x, y) => { const tid = tidOf(tb), t = tid && blockAt(tid); if (!t || t.type !== "table") return false; const at = rowAt(tb, t, y, x); if (at < 0) return false; pick(tid, "row", at, at); return true; };
    let drag = null;
    document.addEventListener("mousemove", (e) => {
      if (drag) {
        if (!(e.buttons & 1)) { drag = null; return; }
        const t = blockAt(drag.tid); if (!t || !drag.tb.isConnected) { drag = null; return; }
        const at = drag.what === "row" ? rowAt(drag.tb, t, e.clientY, e.clientX) : colAt(drag.tb, t, e.clientX);
        if (at >= 0 && at !== drag.z) { drag.z = at; pick(drag.tid, drag.what, drag.a, at); }
        e.preventDefault(); return;
      }
      if (e.buttons) return;
      const h = edgeAt(e), v = h ? h.what : "";
      if ((document.body.dataset.tpick || "") !== v) { if (v) document.body.dataset.tpick = v; else delete document.body.dataset.tpick; }
    }, true);
    document.addEventListener("mousedown", (e) => {
      if (e.button !== 0) return;
      const h = edgeAt(e); if (!h) return;
      e.preventDefault(); e.stopPropagation();  // 본문 커서·열 너비 끌기로 넘어가지 않게
      const from = e.shiftKey && S.csel && S.csel.tid === h.tid && S.csel.line && S.csel.line.what === h.what ? S.csel.line.a : h.at;
      pick(h.tid, h.what, from, h.at);
      if (h.what !== "table") drag = { tid: h.tid, tb: h.tb, what: h.what, a: from, z: h.at };
    }, true);
    document.addEventListener("mouseup", () => { drag = null; }, true);
    // 범위를 고른 채 한글 등 조합 입력을 시작하면 범위를 푼다 - 조합 중의 키는 tableKey 가 받지 않아 범위가 남던 것(영문은 tableKey 가 푼다)
    document.addEventListener("compositionstart", (e) => { if (S.csel && e.target.closest && e.target.closest(".pg-cell")) { clearCellRange(); renderProps(true); } }, true);
  }
  // ---------------------------------------------------------------- 표 - 정렬 · 표 ↔ 글 · 나누기 · 행 높이 고르게 · 격자로 넣기
  /** 그 열의 글로 행을 정렬한다(머리글 행은 맨 위에 그대로) - 둘 다 수면 수로, 아니면 글자 순(한글 · 숫자 섞임은 자연스러운 순서). 빈 칸은 늘 아래 */
  function tableSort(tid, col, desc) {
    const t = blockAt(tid); if (!t) return;
    if (!tPlain(t)) { toast("합친 칸이 있는 표는 정렬할 수 없습니다(먼저 칸을 나눕니다)"); return; }
    changeTable(tid, (x) => {  // 차례 계산 = 공용(nexa-table.js sortRows - 슬라이드 표와 같은 규칙)
      const res = NexaTable.sortRows(x.rows.map((r) => [cellText(r.cells[col] || { blocks: [] })]), 0, { desc, head: x.rows.map((r) => !!r.head) });
      x.rows = res.order.map((i) => x.rows[i]);
      return x;
    }, S.cell && S.cell.cid);
  }
  /** 표를 글로 - 행마다 한 문단, 칸은 탭으로 나눈다(칸 안의 줄바꿈은 띄어쓰기로) */
  function tableToText(tid) {
    const i = blocks().findIndex((b) => b.id === tid), t = blocks()[i]; if (!t || t.type !== "table") return;
    snapshot("format");
    const paras = t.rows.map((r) => ({ id: rid("p"), type: "p", runs: [{ t: r.cells.map((c) => cellText(c).replace(/\n/g, " ")).join("\t") }].filter((x) => x.t) }));
    S.deck.blocks = [...blocks().slice(0, i), ...paras, ...blocks().slice(i + 1)];
    cur = ed; S.cell = null; S.csel = null; ed.refresh(); afterChange(); drawCellRange(); renderProps(true);
  }
  /** 고른 문단들을 표로 - 문단마다 한 행, 칸은 탭으로 나눈다(탭이 없으면 한 열). sel = 메뉴를 열 때의 본문 선택 */
  function textToTable(sel) {
    const s2 = sel || ed.selection(); if (!s2) { toast("표로 바꿀 문단을 먼저 고릅니다"); return; }
    const ia = blocks().findIndex((b) => b.id === s2.a.id), ib = blocks().findIndex((b) => b.id === s2.f.id); if (ia < 0 || ib < 0) return;
    const i0 = Math.min(ia, ib), i1 = Math.max(ia, ib), src = blocks().slice(i0, i1 + 1);
    if (!src.every(T.isText)) { toast("글 문단만 표로 바꿀 수 있습니다(표·그림이 사이에 있습니다)"); return; }
    const grid = src.map((b) => (b.runs || []).map((r) => r.t || "").join("").split("\t")), cols = Math.min(20, Math.max(...grid.map((r) => r.length)));
    if (grid.length === 1 && cols === 1) { toast("표로 바꿀 문단들을 끌어서 고릅니다(칸은 탭으로 나눕니다)"); return; }
    snapshot("format");
    const tb = newTable(grid.length, cols); delete tb.rows[0].head;
    tb.rows.forEach((r, a) => r.cells.forEach((c, b) => { c.blocks = textParas(b === cols - 1 ? grid[a].slice(b).join(" ") : grid[a][b] || ""); }));
    S.deck.blocks = [...blocks().slice(0, i0), tb, ...(blocks()[i1 + 1] && T.isText(blocks()[i1 + 1]) ? [] : [newPara()]), ...blocks().slice(i1 + 1)];
    ed.refresh(); afterChange();
  }
  /** 그 행부터 아래를 새 표로 떼어 낸다(표 사이에 빈 문단 하나) - 세로로 합친 칸이 경계를 지나가면 못 나눈다 */
  function splitTable(tid, ri) {
    const i = blocks().findIndex((b) => b.id === tid), t = blocks()[i]; if (!t || t.type !== "table" || ri < 1 || ri >= t.rows.length) return;
    if (cellBoxes(t).some((x) => x.r < ri && x.r + x.rs > ri)) { toast("세로로 합친 칸이 걸친 자리에서는 표를 나눌 수 없습니다"); return; }
    snapshot("format");
    const top = JSON.parse(JSON.stringify(t)), bottom = { ...JSON.parse(JSON.stringify(t)), id: rid("t") };
    top.rows = top.rows.slice(0, ri); bottom.rows = bottom.rows.slice(ri);
    S.deck.blocks = [...blocks().slice(0, i), top, newPara(), bottom, ...blocks().slice(i + 1)];
    cur = ed; S.cell = null; S.csel = null; ed.refresh(); afterChange(); drawCellRange(); renderProps(true);
  }
  /** 열 너비를 내용에 맞춘다(워드의 자동 맞춤 - 내용에 맞춤) - 열마다 그 열의 칸(합치지 않은 칸) 가운데 글이 가장 긴 것이 한 줄에 들어가는 너비.
   *  다 더한 것이 본문 너비보다 좁으면 표 너비(%)도 그만큼 줄이고, 넘으면 표는 본문 너비에 맞추고 열은 그 비율로 나눈다(긴 글은 줄이 바뀐다) */
  function fitCols(tid, keep) {
    const t = blockAt(tid), el = document.querySelector(`#ed table[data-id="${CSS.escape(tid)}"]`) || (document.querySelector(`#ed [data-id="${CSS.escape(t && t.rows[0].cells[0].id)}"]`) || { closest: () => null }).closest("table"); if (!t || !el) return;
    const pp = $("#paper"), z0 = pp ? pp.style.zoom : "", sc = $("#scroll"), st = sc ? [sc.scrollLeft, sc.scrollTop] : null;
    if (pp) pp.style.zoom = 1;  // 확대 100% 에서 잰다 - 확대된 화면에서 재면 글꼴 다듬기(힌팅) 때문에 배율마다 값이 조금씩 달랐다(같은 표가 50% 에서는 24% · 150% 에서는 22%). 그리기 전에 되돌리므로 화면은 안 바뀐다
    const k = edScale() || 1, need = t.cols.map(() => 24);  // 화면 px - 빈 열도 24px 은 둔다
    for (const x of cellBoxes(t)) {
      if (x.cs !== 1) continue;
      const td = el.querySelector(`[data-id="${CSS.escape(x.c.id)}"]`), host = td && td.querySelector(".pg-cell"); if (!host) continue;
      const probe = host.cloneNode(true), cs = getComputedStyle(td); probe.removeAttribute("contenteditable");
      probe.style.cssText = "position:absolute;left:-99999px;top:0;visibility:hidden;white-space:nowrap;width:max-content;max-width:none;";
      td.appendChild(probe);
      const w = probe.getBoundingClientRect().width / k + (parseFloat(cs.paddingLeft) || 0) + (parseFloat(cs.paddingRight) || 0) + (parseFloat(cs.borderLeftWidth) || 0) + (parseFloat(cs.borderRightWidth) || 0) + 4;  // 4 = 반올림 여유(열 너비가 0.1% 단위라)
      probe.remove();
      if (w > need[x.col]) need[x.col] = w;
    }
    const sum = need.reduce((a, b) => a + b, 0), full = el.getBoundingClientRect().width / k / ((+t.width >= 10 && +t.width < 100 ? +t.width : 100) / 100) || sum;  // full = 본문 너비(표 너비 100% 일 때의 px)
    if (pp) pp.style.zoom = z0;
    if (st) { sc.scrollLeft = st[0]; sc.scrollTop = st[1]; }  // 배율을 잠깐 바꾸는 사이 스크롤이 밀리지 않게
    let give = need.slice(), tot = sum;
    if (sum > full) {  // 본문 너비를 넘는다 - 짧은 열은 제 너비를 그대로 주고, 긴 열들이 남은 너비를 글 길이 비율로 나눈다(짧은 열까지 줄바꿈되지 않게)
      let fixed = new Set(), rest = full;
      for (let pass = 0; pass < need.length; pass++) {
        const open = need.map((_, j) => j).filter((j) => !fixed.has(j)), share = rest / (open.length || 1), add = open.filter((j) => need[j] <= share);
        if (!add.length || add.length === open.length) break;
        for (const j of add) { fixed.add(j); rest -= need[j]; }
      }
      const openSum = need.reduce((a, w, j) => a + (fixed.has(j) ? 0 : w), 0) || 1;
      give = need.map((w, j) => (fixed.has(j) ? w : Math.max(24, w / openSum * rest))); tot = give.reduce((a, b) => a + b, 0);
    }
    changeTable(tid, (x) => { x.cols = give.map((w) => r1(w / tot * 100)); const pct = Math.ceil(tot / full * 100); if (pct >= 100) delete x.width; else x.width = Math.max(10, pct); return x; }, keep, true);
  }
  /** 행을 위(-1)·아래(+1)로 한 줄 옮긴다(워드의 Alt+Shift+↑/↓). 세로로 합친 칸이 걸친 행은 옮기지 않는다. 머리글 표시는 자리에 남는다(첫 행이 머리글이면 올라온 행이 머리글이 된다) */
  function moveRow(tid, cid, dir) {
    const t = blockAt(tid); if (!t) return false;
    const ri = t.rows.findIndex((r) => r.cells.some((c) => c.id === cid)), to = ri + dir; if (ri < 0 || to < 0 || to >= t.rows.length) return false;
    if (cellBoxes(t).some((x) => x.rs > 1 && x.r <= Math.max(ri, to) && x.r + x.rs > Math.min(ri, to))) { toast("세로로 합친 칸이 걸친 행은 옮길 수 없습니다"); return false; }
    changeTable(tid, (x) => {
      const a = x.rows[ri], b = x.rows[to], ha = a.head, hb = b.head;
      if (hb) a.head = true; else delete a.head; if (ha) b.head = true; else delete b.head;  // 머리글 표시는 자리에
      x.rows[ri] = b; x.rows[to] = a; return x;
    }, cid);
    return true;
  }
  /** 표 사본 x 의 k 열을 이웃 열(dir = -1 왼쪽 · +1 오른쪽)과 바꾼다(순수 계산 - moveCol 이 쓴다). 합친 칸을 가르게 되면 null(x 는 그대로) · 끝 열에서 바깥쪽이면 x 그대로.
   *  판정 = 공용 moveLineMerges(슬라이드 tableMoveLine 과 같은 규칙) - 가로로 합친 칸이 두 열의 경계를 가로지르거나 걸치면 거절, 세로로만 합친 칸(한 열 안)은 같이 옮긴다.
   *  행마다 두 열에서 시작하는 칸의 자리를 맞바꾸고 행 안의 칸 순서를 새 격자 열 순서로 다시 놓는다(덮인 자리에는 칸이 없다) · 열 폭 비율(cols)도 같이 바꾼다 */
  function tMoveCol(x, k, dir) {
    const n = x.cols.length, to = k + dir; if (k < 0 || k >= n || to < 0 || to >= n) return x;
    const bx = cellBoxes(x), ms = bx.filter((b) => b.cs > 1 || b.rs > 1).map((b) => ({ r: b.r, c: b.col, rs: b.rs, cs: b.cs }));
    if (!NexaTable.moveLineMerges(ms, "c", k, to, n)) return null;
    const at = new Map(bx.map((b) => [b.c, b.col === k ? to : b.col === to ? k : b.col]));  // 칸 → 새 열(두 열에 닿는 칸은 위 판정으로 모두 한 열 폭)
    for (const row of x.rows) row.cells = row.cells.slice().sort((a, b) => at.get(a) - at.get(b));
    const w = x.cols[k]; x.cols[k] = x.cols[to]; x.cols[to] = w;
    return x;
  }
  /** 열을 왼쪽(-1)·오른쪽(+1)으로 한 줄 옮긴다(Alt+Shift+←/→ - 행 옮기기와 대칭). 대상 열 = 칸이 시작하는 열. 합친 칸을 가르게 되면 옮기지 않는다 */
  function moveCol(tid, cid, dir) {
    const t = blockAt(tid); if (!t) return false;
    const b = cellBoxes(t).find((x) => x.c.id === cid), to = b ? b.col + dir : -1; if (!b || to < 0 || to >= t.cols.length) return false;
    if (!tMoveCol(JSON.parse(JSON.stringify(t)), b.col, dir)) { toast("합친 셀을 가르게 되어 옮기지 않았습니다 - 병합을 풀고 옮기세요"); return false; }  // 슬라이드와 같은 문구(같은 규칙)
    changeTable(tid, (x) => tMoveCol(x, b.col, dir), cid);
    return true;
  }
  /** 표를 위(-1)·아래(+1)로 블록 하나만큼 옮긴다 */
  function moveTable(tid, cid, dir) {
    const bs = blocks(), i = bs.findIndex((b) => b.id === tid), j = i + dir; if (i < 0 || j < 0 || j >= bs.length) return;
    snapshot("format");
    const nb = bs.slice(); nb[i] = bs[j]; nb[j] = bs[i];
    S.deck.blocks = nb; S.csel = null; ed.refresh(); afterChange(); drawCellRange();
    focusCellById(cid); renderProps(true);
  }
  /** 위 표와 합칠 수 있는가 - 바로 위(빈 문단 하나는 건너뛴다)가 열 수가 같은 표일 때. 돌려주는 값 = { i 이 표 자리 · j 위 표 자리 } | null */
  function joinTarget(tid) {
    const bs = blocks(), i = bs.findIndex((b) => b.id === tid); if (i < 1) return null;
    const empty = (b) => b && b.type === "p" && !(b.runs || []).some((r) => r.t);
    const j = bs[i - 1].type === "table" ? i - 1 : i > 1 && empty(bs[i - 1]) && bs[i - 2].type === "table" ? i - 2 : -1;
    return j >= 0 && bs[j].cols.length === bs[i].cols.length ? { i, j } : null;
  }
  /** 위 표와 합친다(표 나누기의 반대) - 이 표의 행을 위 표 아래에 붙인다. 표 속성(너비 · 테두리 · 스타일 · 열 너비)은 위 표 것, 붙는 행의 머리글 표시는 지운다(머리글은 표 맨 위에만) */
  function joinTable(tid) {
    const k = joinTarget(tid); if (!k) { toast("바로 위에 열 수가 같은 표가 있을 때 합칠 수 있습니다"); return; }
    const bs = blocks(), top = JSON.parse(JSON.stringify(bs[k.j])), add = JSON.parse(JSON.stringify(bs[k.i].rows));
    for (const r of add) delete r.head;
    top.rows = [...top.rows, ...add];
    const nb = [...bs.slice(0, k.j), top, ...bs.slice(k.i + 1)];
    if (!nb.some((b) => b.type === "p") && objs().some((o) => !nb.some((b) => b.id === o.anchor))) { toast("사이 문단에 매인 개체를 옮길 문단이 없어 합칠 수 없습니다"); return; }
    snapshot("format");
    reanchor(bs, nb); S.deck.blocks = nb;  // 사이의 빈 문단에 매인 개체(도형·글 상자 등)는 앞 문단에 다시 맨다(문단 지우기와 같은 규칙 - 없는 블록을 가리키면 저장이 거절된다)
    cur = ed; S.cell = null; S.csel = null; ed.refresh(); afterChange(); drawCellRange(); renderProps(true);
  }
  /** 행 높이를 고르게 - 고른 행들(범위가 없으면 표의 모든 행)을 그 가운데 가장 높은 행의 높이(mm · 최소 높이)로 맞춘다 */
  function evenRows(tid, cid) {
    const t = blockAt(tid); if (!t || !geo) return;
    const sp = S.csel && S.csel.tid === tid ? spanFor(t, cid) : null, r0 = sp ? sp.r0 : 0, r1x = sp ? sp.r1 : t.rows.length;
    const hs = []; for (let r = r0; r < r1x; r++) { const tr = document.querySelector(`#ed tr[data-id="${CSS.escape(t.rows[r].id)}"]:not(.pg-headrep)`); if (tr) hs.push(tr.getBoundingClientRect().height / (geo.mm * edScale())); }
    if (hs.length < 2) { toast("높이를 고르게 할 행을 둘 이상 고릅니다"); return; }
    const avg = r1(Math.max(...hs));  // 가장 높은 행에 맞춘다 - 최소 높이라 평균으로는 내용이 많은 행이 그대로 남아 고르지 않았다(다시 눌러도 같은 값)
    changeTable(tid, (x) => { for (let r = r0; r < r1x; r++) x.rows[r].h = avg; return x; }, cid);
  }
  /** 표 넣기 - 격자에서 끌어 크기를 고른다(워드와 같다). 직접 입력 · 고른 문단을 표로 */
  function tablePicker(anchor) {
    const R = 8, C = 10, sel0 = ed.selection();
    openMenu(anchor, [
      { h: "표 넣기" },
      { html: `<div class="tpick" style="display:grid;grid-template-columns:repeat(${C},16px);gap:2px;padding:6px 10px 4px">${Array.from({ length: R * C }, (_, k) => `<i data-r="${Math.floor(k / C) + 1}" data-c="${k % C + 1}" style="width:16px;height:16px;border:1px solid var(--line);background:#fff;display:block;cursor:pointer"></i>`).join("")}</div><div class="tpick-n hint" style="padding:0 10px 6px">칸 위로 움직여 크기를 고르고 누릅니다 · 화살표 키 + Enter</div>`,
        bind: (el, m) => {
          const lab = el.querySelector(".tpick-n"), hint = lab.textContent;
          let r = 0, c = 0;  // 지금 고른 크기(0 = 아직 없음) - 마우스와 키가 같이 쓴다
          const paint = (nr, nc) => { r = nr; c = nc; for (const x of el.querySelectorAll("i[data-r]")) x.style.background = +x.dataset.r <= r && +x.dataset.c <= c ? "rgba(26,115,232,.3)" : "#fff"; lab.textContent = r ? `${r}행 × ${c}열` : hint; };
          el.addEventListener("mousemove", (e) => { const x = e.target.closest("i[data-r]"); if (!x) return; const k = m.querySelector("button.kb"); if (k) k.classList.remove("kb"); paint(+x.dataset.r, +x.dataset.c); });
          el.addEventListener("click", (e) => { const x = e.target.closest("i[data-r]"); if (!x) return; closeMenu(); insertTable(+x.dataset.r, +x.dataset.c, sel0); });
          // 키(DP-P67) - 화살표 = 크기(첫 키는 1×1 · 8×10 안) · Enter = 넣기. 맨 아래 행에서 ↓ = 아래 항목으로(공용 메뉴 키가 받는다 · 격자 칠은 지운다), 항목을 짚은 동안은 공용 키 그대로. Esc 도 공용.
          // bind 는 공용 onKey 등록보다 먼저 불리므로 같은 window 캡처에서 먼저 받는다
          const onKey = (e) => {
            if (!m.isConnected) { window.removeEventListener("keydown", onKey, true); return; }
            if (e.isComposing || e.ctrlKey || e.metaKey || e.altKey || e.shiftKey || m.querySelector("button.kb")) return;
            const eat = () => { e.preventDefault(); e.stopImmediatePropagation(); };
            const d = { ArrowRight: [0, 1], ArrowLeft: [0, -1], ArrowDown: [1, 0], ArrowUp: [-1, 0] }[e.key];
            if (d) {
              if (!r) { eat(); paint(1, 1); return; }
              if (e.key === "ArrowDown" && r === R) { paint(0, 0); return; }  // 격자를 벗어나 아래 항목으로
              eat(); paint(Math.max(1, Math.min(R, r + d[0])), Math.max(1, Math.min(C, c + d[1])));
            } else if (e.key === "Enter" && !r) eat();  // 아직 안 골랐으면 아무 일도 없다 - 본문으로 새면 메뉴 뒤에서 문단이 생긴다
            else if (e.key === "Enter") { eat(); window.removeEventListener("keydown", onKey, true); const nr = r, nc = c; closeMenu(); insertTable(nr, nc, sel0); }
          };
          window.addEventListener("keydown", onKey, true);
        } },
      "-",
      { label: "크기 직접 입력…", act: () => insertTable(0, 0, sel0) },
      { label: "고른 문단을 표로(칸 = 탭)", act: () => textToTable(sel0) },
    ]);
  }
  // ---------------------------------------------------------------- 표 - 칸 범위 복사·잘라내기·붙여넣기
  const cellText = (c) => (c.blocks || []).filter(T.isText).map((b) => (b.runs || []).map((r) => r.t || "").join("")).join("\n");
  const textParas = (text) => String(text).split("\n").map((line) => ({ id: rid("p"), type: "p", runs: line ? [{ t: line }] : [] }));
  /** 고른 칸들이 차지하는 직사각형의 글 격자(행 × 열) - 합친 칸은 왼쪽 위 자리에 글을 두고 나머지 자리는 비운다 */
  function rangeGrid(t, ids) {
    const want = new Set(ids), bx = cellBoxes(t).filter((x) => want.has(x.c.id)); if (!bx.length) return [];
    const r0 = Math.min(...bx.map((x) => x.r)), r1 = Math.max(...bx.map((x) => x.r + x.rs)), c0 = Math.min(...bx.map((x) => x.col)), c1 = Math.max(...bx.map((x) => x.col + x.cs));
    const grid = Array.from({ length: r1 - r0 }, () => Array.from({ length: c1 - c0 }, () => ""));
    for (const x of bx) grid[x.r - r0][x.col - c0] = cellText(x.c);
    grid.spans = bx.filter((x) => x.cs > 1 || x.rs > 1).map((x) => ({ r: x.r - r0, c: x.col - c0, cs: x.cs, rs: x.rs }));  // 합친 칸(격자 안 자리 · 크기) - HTML 로 복사할 때 쓴다
    return grid;
  }
  /** 칸 범위 → 페이지 표 블록(고른 칸의 사본 · 행의 머리글 · 높이 · 열 비율 · 표 단위 서식 그대로) - 서식 있는 HTML 로 복사할 때 본문 범위 복사와 같은 변환기(NexaRich.toHtml)에 준다.
   *  범위 안에서 고르지 않은 자리(Ctrl+누름으로 떨어진 칸을 골랐을 때 · 범위 밖에서 시작한 합친 칸이 덮은 자리)는 빈 칸 · 범위를 넘는 합친 칸은 범위까지만 */
  function rangeBlock(t, ids) {
    const want = new Set(ids), bx = cellBoxes(t).filter((x) => want.has(x.c.id)); if (!bx.length) return null;
    const r0 = Math.min(...bx.map((x) => x.r)), r1 = Math.max(...bx.map((x) => x.r + x.rs)), c0 = Math.min(...bx.map((x) => x.col)), c1 = Math.max(...bx.map((x) => x.col + x.cs));
    const nr = r1 - r0, nc = c1 - c0; if (nr * nc > 3000) return null;
    const taken = Array.from({ length: nr }, () => new Array(nc).fill(false)), put = [];
    for (const x of bx) {
      const r = x.r - r0, c = x.col - c0, cs = Math.min(x.cs, nc - c), rs = Math.min(x.rs, nr - r), cell = JSON.parse(JSON.stringify(x.c));
      if (cs > 1) cell.colspan = cs; else delete cell.colspan;
      if (rs > 1) cell.rowspan = rs; else delete cell.rowspan;
      for (let i = 0; i < rs; i++) for (let j = 0; j < cs; j++) taken[r + i][c + j] = true;
      put.push({ r, c, cell });
    }
    for (let r = 0; r < nr; r++) for (let c = 0; c < nc; c++) if (!taken[r][c]) put.push({ r, c, cell: newCell() });
    put.sort((a, b) => a.r - b.r || a.c - b.c);
    const sub = JSON.parse(JSON.stringify({ ...t, rows: [] }));
    sub.rows = t.rows.slice(r0, r1).map((row) => JSON.parse(JSON.stringify({ ...row, cells: [] })));
    for (const p of put) sub.rows[p.r].cells.push(p.cell);
    sub.cols = t.cols.slice(c0, c1);
    const all = t.cols.reduce((a, b) => a + b, 0) || 1, part = sub.cols.reduce((a, b) => a + b, 0), w = ((+t.width >= 10 && +t.width < 100 ? +t.width : 100) * part) / all;  // 고른 열만큼의 표 너비(본문 너비의 %)
    if (w < 99.5) sub.width = Math.max(10, Math.round(w)); else delete sub.width;
    return sub;
  }
  /** 칸 범위 → 공용 모형의 표(PowerPoint 표 형식 · 그림용 - PG-135). 열 너비 · 행 높이 = 그려진 칸의 크기(offset - 확대 배율과 무관),
   *  칸 서식 = 채움(머리글 행은 headFill) · 첫 문단의 맞춤 · 칸 세로 맞춤 · 글이 모두 굵게/기울임이면 그것 · 첫 글 조각의 색 · 크기 */
  function rangeTable(t, ids) {
    const want = new Set(ids), bx = cellBoxes(t).filter((x) => want.has(x.c.id)); if (!bx.length) return null;
    const r0 = Math.min(...bx.map((x) => x.r)), r1 = Math.max(...bx.map((x) => x.r + x.rs)), c0 = Math.min(...bx.map((x) => x.col)), c1 = Math.max(...bx.map((x) => x.col + x.cs));
    const nr = r1 - r0, nc = c1 - c0; if (nr * nc > 3000) return null;
    const colW = new Array(nc).fill(0), rowH = new Array(nr).fill(0), rows = Array.from({ length: nr }, () => new Array(nc).fill("")), cells = Array.from({ length: nr }, () => new Array(nc).fill(null)), spans = [];
    const tdOf = (id) => document.querySelector(`#ed td[data-id="${CSS.escape(id)}"], #ed th[data-id="${CSS.escape(id)}"]`);
    const hex = (v) => { const c = v && ctx.color(v); return c && /^#[0-9a-f]{6}$/i.test(c) ? c.toUpperCase() : null; };
    for (const x of bx) {
      const td = tdOf(x.c.id), r = x.r - r0, c = x.col - c0;
      if (td && x.cs === 1 && !colW[c]) colW[c] = td.offsetWidth;
      if (td && x.rs === 1 && !rowH[r]) rowH[r] = td.offsetHeight;
      rows[r][c] = cellText(x.c);
      const ps = (x.c.blocks || []).filter((b) => b.runs), runs = ps.flatMap((b) => b.runs).filter((q) => !q.img && String(q.t).trim()), first = runs[0] || {};
      const row = t.rows[x.r] || {}, bg = hex(x.c.fill) || (row.head ? hex(t.headFill) : null), al = (ps[0] && ps[0].align) || null, col = hex(first.c);
      const st = { ...(runs.length && runs.every((q) => q.b) ? { b: true } : {}), ...(runs.length && runs.every((q) => q.i) ? { i: true } : {}), ...(col ? { c: col } : {}), ...(bg ? { bg } : {}),
        ...(al === "center" || al === "right" ? { al } : {}), va: x.c.valign === "middle" || x.c.valign === "bottom" ? x.c.valign : "top", ...(first.size ? { size: +first.size } : {}) };
      const bd = NexaClip.bdOfPage ? NexaClip.bdOfPage(x.c.border) : null; if (bd) st.bd = bd;  // 칸이 정한 선(F16 - 변마다 색 · 굵기 · 점선) · 표 기본 선은 싣지 않는다(전과 같다)
      cells[r][c] = st;
      if (x.cs > 1 || x.rs > 1) spans.push({ r, c, rs: Math.min(x.rs, nr - r), cs: Math.min(x.cs, nc - c) });
    }
    const avg = (a, d) => { const k = a.filter(Boolean); return k.length ? k.reduce((p, q) => p + q, 0) / k.length : d; };
    const cw = avg(colW, 120), rh = avg(rowH, 28);
    const W = colW.map((w) => Math.round(w || cw)), Hh = rowH.map((h) => Math.round(h || rh));
    const w = W.reduce((a, b) => a + b, 0), h = Hh.reduce((a, b) => a + b, 0); if (w < 1 || h < 1 || w > 4000 || h > 4000) return null;
    if (NexaClip.bdFold) NexaClip.bdFold(cells, null);  // 모든 칸이 같은 선이면 rule 하나로(아래 rule 이 없으므로 칸 bd 만 지워진다 - 모양은 받는 쪽 기본 선)
    return { kind: "table", x: 0, y: 0, w, h, rows, colW: W, rowH: Hh, cells: cells.map((r) => r.map((c) => c || { va: "top" })), ...(spans.length ? { spans } : {}) };
  }
  /** 격자 → 탭 구분 글(엑셀 규칙 - 탭·줄바꿈·따옴표가 든 칸은 "…" 로 감싸고 " 는 "") */
  const gridTsv = (grid) => NexaTable.toTsv(grid), gridHtml = (grid) => NexaTable.toHtml(grid);  // 공용(nexa-table.js) - 합친 칸은 colspan·rowspan · 칸 안 줄바꿈은 엑셀 표기
  /** 탭 구분 글 → 격자(네모로 채움) - 공용 규칙(nexa-table.js · 시트와 같다) */
  const parseTsv = (text) => NexaTable.parseTsv(text, { pad: true });
  /** HTML 의 첫 표 → 격자(엑셀·워드·웹에서 복사한 표). 합친 칸은 왼쪽 위 자리에 글, 나머지는 빈 칸. 표가 없으면 null.
   *  칸 자리 · 칸 글 = 공용 낮은 층(NexaHtmlGrid.htmlGrid - colspan 50 · rowspan 200 까지 · rowspan 이 표 끝을 넘으면 끝까지만(브라우저·워드와 같다) ·
   *  글은 "lines"(줄바꿈은 <br> 과 문단·목록·행 경계에서만 · 원문의 줄바꿈·여러 칸 띄움은 한 칸으로 · 줄마다 다듬기)). 여기는 글 격자 + 합친 칸 목록으로 옮기기만 */
  function parseHtmlGrid(html) {
    const g = NexaHtmlGrid.htmlGrid(html || "", { span: { maxCs: 50, maxRs: 200 }, text: "lines" }); if (!g) return null;
    const grid = g.trs.map(() => []), spans = [];
    for (const { r, c, rs, cs, text } of g.cells) {  // 엑셀 넘친 글(mso-ignore:colspan)은 cs = 1(자리만 차지 - 병합 아님)
      for (let i = 0; i < rs; i++) for (let j = 0; j < cs; j++) grid[r + i][c + j] = i || j ? "" : text;
      if (cs > 1 || rs > 1) spans.push({ r, c, cs, rs });
    }
    const w = Math.max(0, ...grid.map((r) => r.length)); if (!w) return null;
    const out = Array.from({ length: grid.length }, (_, i) => Array.from({ length: w }, (_, j) => (grid[i] || [])[j] || ""));  // rowspan 이 표 끝을 넘겨도 빈 행 없이 네모로
    out.spans = spans.map((x) => ({ r: x.r, c: x.c, cs: Math.min(x.cs, w - x.c), rs: Math.min(x.rs, out.length - x.r) })).filter((x) => x.cs > 1 || x.rs > 1);  // 합친 칸 - 본문에 새 표로 넣을 때 되살린다
    return out;
  }
  /** 클립보드 → { grid, table } - table = HTML 표에서 왔다. 여러 칸이 아니면(1×1) wantOne 일 때만 돌려준다(범위에 값 하나 채우기). 표로 다룰 것이 없으면 null */
  function clipGrid(dt, wantOne) {
    const fromHtml = parseHtmlGrid(dt.getData("text/html")), plain = dt.getData("text/plain") || "";
    const grid = fromHtml || (/\t/.test(plain) ? parseTsv(plain) : wantOne && plain && !/\n/.test(plain.replace(/\r?\n$/, "")) ? [[plain.replace(/\r?\n$/, "")]] : null);
    if (!grid || !grid.length) return null;
    if (grid.length === 1 && grid[0].length === 1 && !wantOne) return null;
    return { grid, table: !!fromHtml };
  }
  /** HTML 표의 칸 서식(PG-158 · F14) - 본문 붙여넣기와 같은 변환기(NexaRich.fromHtml - Excel · Word · 웹 · 이 편집기의 칸 범위 복사)로 읽은 첫 표의 칸을 격자 자리("행:열")로.
   *  칸 모형이 가진 것만 옮긴다: 글(굵게 · 기울임 · 밑줄 · 색 · 크기 · 글꼴 · 문단 맞춤) · 채움 · 세로 맞춤 · 칸 여백 · 칸 선. 격자(parseHtmlGrid)와 행 수가 다르면 null(자리를 믿을 수 없다 - 글만).
   *  → { at: Map, merged: 합친 칸이 있었다, pics: 뺀 그림 수 } | null */
  function gridLooks(html, grid) {
    if (!html || !window.NexaRich) return null;
    let r = null; try { r = NexaRich.fromHtml(html, { id: (p) => rid(p === "b" ? "p" : p), base: NexaClip.baseUrl(BASE) }); } catch (e) { r = null; }
    const tb = r && r.blocks.find((b) => b.type === "table"); if (!tb || !tb.rows || tb.rows.length !== grid.length) return null;
    // 그림 - 받아 올리는 길(richPaste 의 clipPics · webPics)은 비동기라 칸 격자에서는 하지 않는다: 이 작업 공간 상대 주소 · http(s) 만 두고 file: · data: 는 뺀다(알림)
    const pics = NexaRich.mapImages ? NexaRich.mapImages([{ type: "table", rows: tb.rows }], (s) => (/^(file|data):/i.test(s) ? null : s)) : 0;
    const at = new Map(); let merged = false;
    for (const b of cellBoxes(tb)) {
      if (b.cs > 1 || b.rs > 1) merged = true;
      at.set(b.r + ":" + b.col, b.c);
    }
    return { at, merged, pics };
  }
  /** 칸 c 에 원본 칸 s 의 글 · 서식을 넣는다(열 너비 · 행 높이 · 병합은 건드리지 않는다 - gridLooks) */
  function putCellLook(c, s) {
    c.blocks = JSON.parse(JSON.stringify(s.blocks && s.blocks.length ? s.blocks : [{ type: "p", runs: [] }])).map((p) => ({ ...p, id: rid("p") }));
    for (const k of ["fill", "valign", "pad", "border"]) { if (s[k] != null) c[k] = JSON.parse(JSON.stringify(s[k])); else delete c[k]; }
  }
  /** 격자를 표 칸에 붙인다 - 고른 범위의 왼쪽 위(범위가 없으면 그 칸)부터 칸마다. 행이 모자라면 아래에 늘리고, 열이 모자라면 넘치는 열은 버린다(알림). 범위에 값 하나면 범위 전체에 채운다.
   *  html = 격자가 HTML 표에서 왔다(Ctrl+V) - 칸 서식도 옮긴다(PG-158 · gridLooks). 합친 칸은 풀어 왼쪽 위 칸에만 값(전과 같다) · 열 너비는 붙일 표 그대로 · 버린 것은 한 번 알린다.
   *  골라 붙여넣기 [표로](pasteAs)는 html 없이 부른다 - 글 격자 그대로(F9 · DP-P99) */
  function pasteGrid(tid, cid, grid, html) {
    const t = blockAt(tid); if (!t) return;
    const sp = spanFor(t, cid); if (!sp) return;
    const one = grid.length === 1 && grid[0].length === 1, fill = one && S.csel && S.csel.tid === tid && S.csel.ids.length > 1 ? new Set(S.csel.ids) : null;
    const lk = gridLooks(html, grid), look = (i, j) => (lk ? lk.at.get(i + ":" + j) : null);
    let dropped = 0, first = null, last = null;
    changeTable(tid, (x) => {
      if (fill) { const s = look(0, 0); for (const r of x.rows) for (const c of r.cells) if (fill.has(c.id)) { if (s) putCellLook(c, s); else c.blocks = textParas(grid[0][0]); } return x; }
      while (x.rows.length < sp.r0 + grid.length) tAddRow(x, x.rows.length - 1, 1);
      const bx = cellBoxes(x);
      grid.forEach((row, i) => row.forEach((v, j) => {
        const col = sp.c0 + j; if (col >= x.cols.length) { if (v) dropped++; return; }
        const b = bx.find((q) => q.r === sp.r0 + i && q.col === col); if (!b) return;  // 합친 칸이 덮은 자리 - 건너뛴다
        const s = look(i, j);
        if (s) putCellLook(b.c, s); else b.c.blocks = textParas(v);  // 원본에서 합친 칸이 덮은 자리(s 없음)는 빈 글 - 전과 같다
        if (!first) first = b.c.id; last = b.c.id;
      }));
      return x;
    }, cid);
    if (!fill && first && last && first !== last) { setCellRange(tid, first, last); if (S.csel) S.csel.z = last; }
    if (dropped) toast(`표의 열이 모자라 ${dropped}칸은 붙이지 않았습니다(열을 먼저 늘립니다)`);
    const lost = [...(lk && lk.merged && !fill ? ["병합"] : []), ...(lk && lk.pics ? ["그림"] : []), ...(html && !lk ? ["칸 서식"] : [])];
    const msg = `표 칸에 붙였습니다 - 바꾸지 못한 것: ${lost.join(" · ")}`;
    if (lost.length && window.NexaClip && NexaClip.notice) NexaClip.notice("gridLook:" + lost.join("|"), msg);  // 이 창에서 종류마다 한 번(까닭 알림 - F14)
  }
  /** 본문에 격자를 새 표로 넣는다(엑셀·워드에서 복사한 표) - 커서가 있는 문단 아래에. 머리글 행은 켜지 않는다. 합친 칸(grid.spans)은 합친 채로 */
  function insertTableGrid(grid, quiet) {  // quiet - 부르는 쪽이 이미 실행 취소 기록을 남겼다(개체와 표를 한 번에 붙일 때 한 단계로)
    const rows = Math.min(200, grid.length), cols = Math.min(20, grid[0].length); if (!rows || !cols) return;
    const s = ed.selection(), i = s ? blocks().findIndex((b) => b.id === s.f.id) : blocks().length - 1;
    if (!quiet) snapshot("paste");
    const tb = newTable(rows, cols); delete tb.rows[0].head;
    tb.rows.forEach((r, a) => r.cells.forEach((c, b) => { c.blocks = textParas(grid[a][b] || ""); }));
    const ids = (grid.spans || []).map((x) => { const o = []; for (let a = x.r; a < Math.min(rows, x.r + x.rs); a++) for (let b = x.c; b < Math.min(cols, x.c + x.cs); b++) o.push(tb.rows[a].cells[b].id); return o; });  // 합친 칸(복사한 표의 colspan · rowspan) - 자리를 먼저 다 잡고 합친다(합치면 행·칸이 줄어든다)
    for (const g of ids) if (g.length > 1) mergeRange(tb, g);
    putTableBlock(tb, i);
    if (grid.length > rows || grid[0].length > cols) toast(`표가 커서 ${rows}행 × ${cols}열까지만 넣었습니다`);
  }
  /** 표 블록을 본문의 i 번째 블록 다음에(뒤가 글 문단이 아니면 빈 문단도) - insertTableGrid · insertTableBlock 공용 */
  function putTableBlock(tb, i) {
    S.deck.blocks = [...blocks().slice(0, i + 1), tb, ...(blocks()[i + 1] && T.isText(blocks()[i + 1]) ? [] : [newPara()]), ...blocks().slice(i + 1)];
    ed.refresh(); afterChange();
  }
  /** 다 만든 표 블록을 커서가 있는 문단 아래에 - quiet 는 insertTableGrid 와 같다(부르는 쪽이 실행 취소 기록을 남겼다) */
  function insertTableBlock(tb, quiet) {
    const s = ed.selection(), i = s ? blocks().findIndex((b) => b.id === s.f.id) : blocks().length - 1;
    if (!quiet) snapshot("paste");
    putTableBlock(tb, i);
  }
  /** 공용 모형의 서식 있는 표 → 페이지 표 블록 | null - 공용 표 HTML(NexaClip.tableHtml - 칸 채움 · 글자 서식 · 맞춤 · 선 · 병합 · 열 너비)을 서식 있는 HTML 변환기(NexaRich.fromHtml)로 읽는다 */
  function portableTableBlock(t) {
    if (!window.NexaRich || !NexaClip.tableHtml) return null;
    let r = null; try { r = NexaRich.fromHtml(NexaClip.tableHtml(t), { id: (p) => (p === "b" ? newId() : rid(p)), base: NexaClip.baseUrl(BASE) }); } catch (e) { r = null; }
    const tb = (r && r.blocks.find((b) => b.type === "table")) || null;
    // 칸 선(F16) - 표 HTML 변환기(nexa-rich)는 표 전체 선만 읽는다 → 모형 칸 bd 를 칸 border 로 직접(합친 칸은 왼쪽 위 칸 자리)
    if (tb && Array.isArray(t.cells) && NexaClip.pageOfBd) {
      const at = {}; (tb.rows || []).forEach((row, ri) => { let col = 0; for (const cl of row.cells || []) { while (at[ri + ":" + col]) col++; const cs = cl.colspan || 1, rs = cl.rowspan || 1; for (let i = 0; i < rs; i++) for (let j = 0; j < cs; j++) at[(ri + i) + ":" + (col + j)] = i || j ? 1 : 2; const b = NexaClip.pageOfBd(t.cells[ri] && t.cells[ri][col] && t.cells[ri][col].bd); if (b) cl.border = { ...(cl.border || {}), ...b }; col += cs; } });
    }
    return tb;
  }
  /** 서식 있는 HTML(Word · 웹 · 다른 페이지) → 블록으로 붙이기(0.25.202 · nexa-rich.js). into = 붙일 편집기(본문 ed · 표 칸 · 글 상자), flat = 표·그림 블록을 문단·글자처럼.
   *  그림: Word 의 임시 파일 주소(file://…msohtmlclip…)는 서버가 읽어 저장(/api/clip-file - 이 PC 클립보드와 글 해시가 같을 때만) · data: 는 올리기 · 그 밖은 뺀다.
   *  http(s) = 브라우저가 받아 이 작업 공간에 올린다(PG-163 · NexaClip.webPics) - 못 받으면(CORS · 그림 아님) 빼지 않고 주소 그대로 두고 알린다(빼면 전보다 나빠진다 - 온라인에서는 보이던 그림).
   *  서식 없는 HTML 이면 false(글 붙여넣기로). 붙였으면 true */
  function richPaste(dt, into, flat) {
    if (!window.NexaRich || !into) return false;
    const html = dt.getData("text/html"); if (!html) return false;
    let r = null; try { r = NexaRich.fromHtml(html, { id: (p) => (p === "b" && !flat ? newId() : rid(p === "b" ? "p" : p)), flat, base: NexaClip.baseUrl(BASE) }); } catch (e) { r = null; }
    if (!r || !r.blocks.length || !r.rich) return false;
    const range = into.selection(); if (!range) return false;
    const plain = dt.getData("text/plain") || "";
    // 그림만 있는 HTML(Word 에서 그림만 복사 등)이고 클립보드에 그림 파일이 같이 있으면 그림 받기 길로(그림 · PowerPoint 도형 판정) - 글이 없어 Word 그림 주소를 서버에 증명할 수도 없다
    const onlyImages = r.blocks.every((b) => b.type === "image" || (b.type === "p" && (b.runs || []).every((x) => x.img || !String(x.t).trim())));
    const hasFiles = window.NexaImage && NexaImage.files(dt).length > 0;
    if (hasFiles && (onlyImages || (plain.replace(/\s/g, "").length < 4 && NexaRich.imageSrcs(r.blocks).some((s) => /^file:/i.test(s))))) { pasteImageFiles(dt); return true; }
    (async () => {
      // file:// = 서버가 받기(/api/clip-file) · data: = 올리기 - 세 화면 공용 받기(NexaClip.clipPics · F18). 페이지는 웹 HTML 의 data: 그림도 받는다(슬라이드 · 시트는 Word HTML 만 - pastePics)
      const srcs = NexaRich.imageSrcs(r.blocks), map = await NexaClip.clipPics({ api, deck: S.id, plain, urls: srcs });
      const web = NexaClip.webPics ? await NexaClip.webPics({ api, here: NexaClip.baseUrl(BASE), urls: srcs.filter((s) => !map[s] && /^https?:/i.test(s)) }) : { map: {}, failed: [] };
      Object.assign(map, web.map);
      const dropped = NexaRich.mapImages(r.blocks, (s) => (map[s] ? map[s] : /^https?:/i.test(s) || (!/^[a-z][\w+.-]*:/i.test(s) && !/^\/\//.test(s)) ? s : null));
      into.insertBlocks(cmtPaste(r.blocks), range, /\r?\n$/.test(plain) && r.blocks.length >= 2);  // 복사한 글이 문단 끝으로 끝나면 끝 문단은 뒤 글과 잇지 않는다(DP-P85)
      if (dropped) toast(`그림 ${dropped}개는 가져오지 못했습니다(다른 기기의 클립보드 · 지원하지 않는 형식) - 그림만 따로 복사해 붙이세요`, 5000);
      const kept = web.failed.length, km = `외부 주소 그대로 둔 그림 ${kept}개(오프라인에서는 보이지 않습니다)`;
      if (kept && !NexaClip.notice("webPic", km, false)) toast(km, 5000);  // 못 받은 웹 그림(PG-163) - 주소 그대로 · 붙일 때마다 알림
    })();
    return true;
  }
  /** 개체만 고르고 캐럿이 없을 때 밖에서 온 글 · HTML 붙여넣기(F20) - 전에는 초점이 본문 밖(개체를 고르면 본문 초점을 뺀다)이라 어느 듣개도 받지 않아 아무 일도 없었다.
   *  본문의 마지막 캐럿 자리(edLast - 지워졌으면 본문 끝 문단의 끝)로 캐럿을 돌려 본문 붙여넣기와 같은 길로(글로 붙여넣기 · PowerPoint 도형 · 서식 있는 HTML · 표 · 글).
   *  그림만 = 그림 받기 길(bindImageIntake) · nexa 개체 복사 = 공용 개체 붙여넣기가 받는다 → 받았으면 true */
  function pasteNoCaret(e) {
    const tg = e.target, dt = e.clipboardData;
    if (!dt || e.defaultPrevented || !ed || !OBJ || !OBJ.selection().length || !tg || !tg.closest || tg.isContentEditable) return false;
    if (tg.closest("#ed, .pg-obj-body, #side, .dlg-back, .dlg, .nxc-back, #findBox, input, textarea, select")) return false;
    if ((cur && cur.selection && cur.selection()) || ed.selection()) return false;
    const plain = dt.getData("text/plain") || "", html = dt.getData("text/html") || "";
    if (!plain.trim() && !html) return false;
    if (window.NexaClip && (NexaClip.match(dt) || (NexaClip.idOf && NexaClip.idOf(dt)))) return false;
    const live = new Set(blocks().map((b) => b.id)), sl = getSelection();
    sl.removeAllRanges();
    if (edLast && live.has(edLast.f.id)) try { ed.select(edLast.f); } catch (err) { /* 본문 끝으로 */ }
    if (!ed.selection()) {
      const paras = [...document.querySelectorAll("#ed > [data-id]")].filter((el) => { const b = blocks().find((x) => x.id === el.dataset.id); return b && b.type === "p"; }), last = paras[paras.length - 1];
      if (!last) return false;
      const rg = document.createRange(); rg.selectNodeContents(last); rg.collapse(false); sl.removeAllRanges(); sl.addRange(rg);
    }
    if (!ed.selection()) return false;
    e.preventDefault(); e.stopPropagation();
    OBJ.select([]); ed.focus(); cur = ed;
    toast("개체를 고른 채라 본문의 마지막 커서 자리에 붙였습니다", 3000);
    if (window.NexaClip && NexaClip.asText(true)) { if (plain) ed.pasteText(plain); return true; }
    if (pptFirst(dt) || richPaste(dt, ed, false)) return true;
    const g = clipGrid(dt, false);
    if (g && g.table) insertTableGrid(g.grid); else if (plain) ed.pasteText(plain);
    return true;
  }
  function bindTableClipboard() {
    const skip = (t) => !!(t && t.closest && t.closest("#side, .dlg-back, .dlg, #findBox, input, textarea, select"));
    const copy = (cut) => (e) => {
      if (!S.csel || skip(e.target) || !e.clipboardData) return;
      const t = blockAt(S.csel.tid); if (!t) return;
      const grid = rangeGrid(t, S.csel.ids); if (!grid.length) return;
      // text/html = 본문 범위 복사와 같은 변환기(NexaRich.toHtml - 선 · 채움 · 머리글 · 글자 서식 · 열 너비 · 행 높이 · 합친 칸을 Word 가 읽는 인라인으로 + 페이지끼리 되살릴 블록). 못 만들면 글만 있는 표
      const sub = (() => { try { return rangeBlock(t, S.csel.ids); } catch (err) { return null; } })(), rc = sub ? richCopy([sub]) : null, raw = rc && rc.html ? rc.html : gridHtml(grid);
      const plain = gridTsv(grid), mk = window.NexaClip && NexaClip.markHtml ? NexaClip.markHtml(raw) : { html: raw }, html = mk.html;
      e.clipboardData.setData("text/plain", plain); e.clipboardData.setData("text/html", html);
      const rows0 = grid.map((r) => r.map((v) => String(v == null ? "" : v)));  // PowerPoint 표 형식도 덧붙인다(서버 PC 에서 편집할 때 - 슬라이드 표와 같은 길) - 쓰기가 끝날 때마다(복사 직후 · 그림을 더한 뒤)
      const item = (() => { try { return rangeTable(t, S.csel.ids); } catch (err) { return null; } })() || { kind: "table", x: 0, y: 0, w: rows0[0].length * 120, h: rows0.length * 28, rows: rows0 };  // 칸 서식 · 실제 열 너비 · 행 높이(PG-135) - 못 재면 옛 꼴(칸 120 × 28)
      const native = () => { if (mk.id && NexaClip.nativeSend) NexaClip.nativeSend({ base: BASE, deck: S.id, marker: mk.id, els: [NexaClip.tableObj(item)] }); };
      if (!cut && rows0.length && rows0[0].length) setTimeout(native, 0);
      e.preventDefault(); e.stopPropagation();
      // 그림도 같이(다른 프로그램에 그림으로 붙일 수 있게 - nexa-clip.js) - 같은 표 모형(칸 서식 · 열 너비 · 행 높이)으로 그린다
      if (window.NexaClip && !cut && grid.length * grid[0].length > 3000 && NexaClip.bigNote) NexaClip.bigNote("pic");  // 상한 때문에 그림이 빠졌다 - 한 번 알린다(F25)
      if (window.NexaClip && NexaClip.writeWithPng && grid.length * grid[0].length <= 3000) {
        const pic = item.colW ? item : { ...item, w: Math.min(4000, item.w), h: Math.min(4000, item.h) };
        NexaClip.writeWithPng({ html, plain, after: cut ? null : native, make: () => NexaClip.draw([pic]) });
      }
      if (cut) clearRangeText();
    };
    document.addEventListener("copy", copy(false), true); document.addEventListener("cut", copy(true), true);
    document.addEventListener("paste", (e) => {
      if (pasteNoCaret(e)) return;  // 개체만 고르고 캐럿이 없을 때(F20)
      const tg = e.target, dt = e.clipboardData; if (!dt || e.defaultPrevented || skip(tg) || !tg || !tg.closest || !(tg.closest("#ed") || tg.closest(".pg-obj-body"))) return;  // defaultPrevented - 개체 붙여넣기(공용 배선)가 이미 받았다 · 글 상자(개체 층 #objs · #objsBack)는 #ed 밖이다
      const inCell = !!(cur !== ed && S.cell && tg.closest(".pg-cell"));
      if (!inCell && window.NexaClip && NexaClip.asText(true)) return;  // 글로 붙여넣기(Ctrl+Shift+V) - 본문에는 표를 만들지 않고 글만(본문 편집기의 글 붙여넣기로)
      const plainOnly = window.NexaClip && NexaClip.asText(true);
      const inBox = !inCell && !!tg.closest(".pg-obj") && cur && cur !== ed;
      // 글 있는 PowerPoint 도형(그림 + 글) - 본문에서는 슬라이드와 같은 공용 판정(NexaClip.pptAsk)이면 먼저 도형 길로(떠 있는 개체) · 아니면(안 되면) 아래 글 붙여넣기 그대로(F3)
      if (!plainOnly && !inCell && !tg.closest(".pg-obj") && pptFirst(dt)) { e.preventDefault(); e.stopPropagation(); return; }
      // 서식 있는 HTML(Word · 웹 · 다른 페이지) - 본문은 블록(표 · 그림 포함)으로, 글 상자는 문단으로. 표 칸은 표(격자)가 아닐 때만 문단으로
      if (!plainOnly && !inCell && (inBox || !tg.closest(".pg-obj")) && richPaste(dt, inBox ? cur : ed, inBox)) { e.preventDefault(); e.stopPropagation(); return; }
      const g = clipGrid(dt, inCell && !!S.csel);
      // 칸 하나에 목록을 붙일 때(Word 번호 · 글머리 목록의 글은 "1.<탭>항목" - 탭이 격자로 읽힌다) - HTML 에 표가 없고 목록이면 격자가 아니라 문단으로. 칸 범위를 골랐으면 격자 그대로
      if (g && !g.table && inCell && !S.csel && !plainOnly && /mso-list:|<(ul|ol|li)[\s>]/i.test(dt.getData("text/html") || "") && richPaste(dt, cur, true)) { e.preventDefault(); e.stopPropagation(); return; }
      if (!g) { if (inCell && !plainOnly && richPaste(dt, cur, true)) { e.preventDefault(); e.stopPropagation(); } return; }
      if (inCell) { e.preventDefault(); e.stopPropagation(); pasteGrid(S.cell.tid, S.cell.cid, g.grid, g.table && !plainOnly ? dt.getData("text/html") : null); }  // HTML 표 = 칸 서식도(PG-158) · 글로 붙여넣기는 글 격자
      else if (g.table && !tg.closest(".pg-obj")) { e.preventDefault(); e.stopPropagation(); insertTableGrid(g.grid); }  // 본문 - HTML 표만 새 표로(탭 구분 글은 그대로 글)
    }, true);
  }
  /** 표 칸 안의 키(Tab 은 onKey 가 먼저) - Esc = 범위 풀기 · Delete/Backspace = 고른 칸의 글 비우기 · 화살표 = 칸 가장자리에서 옆 칸으로 · Shift+화살표 = 칸 범위 · Ctrl+A = 칸의 글 → 표 전체 */
  function tableKey(e) {
    const host = e.target.closest(".pg-cell"), cc = curCell(), mod = e.ctrlKey || e.metaKey; if (!host || !cc) return;
    if (S.csel && e.key === "Escape") { e.preventDefault(); e.stopPropagation(); clearCellRange(); renderProps(true); return; }
    if (e.altKey && e.shiftKey && !mod && (e.key === "ArrowUp" || e.key === "ArrowDown")) { e.preventDefault(); e.stopPropagation(); moveRow(S.cell.tid, S.cell.cid, e.key === "ArrowUp" ? -1 : 1); return; }  // 행 옮기기(워드와 같은 키)
    if (e.altKey && e.shiftKey && !mod && (e.key === "ArrowLeft" || e.key === "ArrowRight")) { e.preventDefault(); e.stopPropagation(); moveCol(S.cell.tid, S.cell.cid, e.key === "ArrowLeft" ? -1 : 1); return; }  // 열 옮기기(행과 대칭)
    if (S.csel && (e.key === "Delete" || e.key === "Backspace") && !mod && !e.altKey) { e.preventDefault(); clearRangeText(); return; }
    if (S.csel && mod && !e.altKey && !e.shiftKey && ["b", "i", "u"].includes(e.key.toLowerCase())) {  // 굵게·기울임·밑줄 - 고른 범위 전체에(서식 단추와 같은 길). 칸 편집기의 단축키로 넘기지 않는다
      e.preventDefault(); e.stopPropagation(); fmtEd().toggle(e.key.toLowerCase()); updTools(); return;
    }
    if (S.csel && !mod && !e.altKey && e.key.length === 1) { clearCellRange(); renderProps(true); return; }  // 글자를 치면 범위를 풀고 그 칸에 친다
    if (mod && e.key.toLowerCase() === "a" && !e.shiftKey && !e.altKey) {  // 칸의 글을 이미 다 골랐으면(또는 빈 칸) 표 전체
      const sl = getSelection(), all = host.textContent.length;
      if (!all || (sl && host.contains(sl.anchorNode) && sl.toString().replace(/\n/g, "").length >= host.textContent.replace(/\n/g, "").length)) { e.preventDefault(); selectLine("table"); }
      return;
    }
    const dir = { ArrowLeft: [0, -1], ArrowRight: [0, 1], ArrowUp: [-1, 0], ArrowDown: [1, 0] }[e.key];
    if (!dir || mod || e.altKey) return;
    if (e.shiftKey && S.csel && S.csel.tid === cc.t.id) {  // 범위 넓히기·줄이기 - 끝 칸을 한 칸 옮긴다
      e.preventDefault();
      const n = cellNeighbor(cc.t, S.csel.z || S.csel.ids[S.csel.ids.length - 1], dir[0], dir[1]), a = S.csel.a;
      if (n) { setCellRange(cc.t.id, a, n); if (S.csel) S.csel.z = n; else updTools(); }
      return;
    }
    if (S.csel) { clearCellRange(); renderProps(true); }
    const at = caretEdges(host), edge = dir[1] < 0 ? at.start : dir[1] > 0 ? at.end : dir[0] < 0 ? at.first : at.last;
    if (!edge) return;  // 칸 안에서 움직인다(브라우저 기본)
    const n = cellNeighbor(cc.t, cc.c.id, dir[0], dir[1]); if (!n) return;  // 표 끝 - 본문으로 나가는 것은 브라우저 기본에 맡긴다
    e.preventDefault();
    if (e.shiftKey) { setCellRange(cc.t.id, cc.c.id, n); if (S.csel) S.csel.z = n; }
    else focusCellEdge(n, dir[0] < 0 || dir[1] < 0 ? "end" : "start");
  }
  /** 표 칸 오른쪽 클릭 메뉴 항목(PG-195 · DR-P29 - 슬라이드 표 칸 메뉴와 같은 기준) - 처음 화면 = 넣기 · 지우기 · 합치기 + 묶음(고르기 › · 칸 › · 모양 › · 표 ›) + 새 댓글 ≤ 14.
   *  묶음 이름 · 차례는 슬라이드와 같다: 칸 › = 칸 나누기 · 정렬(전의 '정렬 ›') · 모양 › = 머리글 행 · 채우기 · 테두리 · 행 높이 · 표 › = 옮기기(전의 '옮기기 ›') · 나누기 · 합치기 · 글로 · 지우기. 문구 · 단축키는 그대로(자리만) */
  function tableMenuItems(tid, cid) {
    const t = blockAt(tid); if (!t) return null;
    const ri = t.rows.findIndex((r) => r.cells.some((c) => c.id === cid)), ci = ri < 0 ? -1 : t.rows[ri].cells.findIndex((c) => c.id === cid); if (ri < 0) return null;
    const cb = cellBoxes(t).find((x) => x.c.id === cid) || { col: 0 };  // 칸이 시작하는 열(열 옮기기)
    const plain = tPlain(t);  // 합친 칸이 있으면 열 작업은 막는다(칸 위치 계산이 달라진다)
    const sp = spanFor(t, cid) || { rows: 1, cols: 1 }, nR = sp.rows > 1 ? ` ${sp.rows}개` : "", nC = sp.cols > 1 ? ` ${sp.cols}개` : "";  // 범위를 골랐으면 고른 줄 수만큼(워드와 같다)
    const lines = (what) => { focusCellById(cid); tableLines(tid, cid, what); };
    const picked = S.csel && S.csel.tid === tid && S.csel.ids.includes(cid) && S.csel.ids.length > 1 ? S.csel.ids : [cid], me = cellBoxes(t).find((x) => x.c.id === cid) || { rs: 1, cs: 1 };
    return [
      { label: `위에 행${nR} 넣기`, act: () => lines("row-above") }, { label: `아래에 행${nR} 넣기`, act: () => lines("row-below") },
      { label: `왼쪽에 열${nC} 넣기`, act: () => lines("col-left") }, { label: `오른쪽에 열${nC} 넣기`, act: () => lines("col-right") }, "-",
      { label: `행${nR} 지우기`, disabled: t.rows.length - sp.rows < 1, act: () => lines("row-del") },
      { label: `열${nC} 지우기`, disabled: t.cols.length - sp.cols < 1, act: () => lines("col-del") },
      ...(S.csel && S.csel.tid === tid && S.csel.ids.includes(cid) ? [{ label: "고른 칸의 글 지우기", key: "Del", act: clearRangeText }] : []), "-",
      // 합치기 - 슬라이드 표와 같은 규칙: 여러 칸을 골랐으면 '고른 칸 합치기' 하나 · 칸 하나면 오른쪽 · 아래 칸과(PG-134 ④)
      ...(picked.length > 1 ? [{ label: "고른 칸 합치기", disabled: !canMergeSel(t, picked), act: () => mergeSel(tid, cid) }]
        : [{ label: "오른쪽 칸과 합치기", disabled: mergeTargets(t, ri, ci).right < 0, act: () => mergeCell(tid, ri, ci, "right") },
          { label: "아래 칸과 합치기", disabled: mergeTargets(t, ri, ci).below < 0, act: () => mergeCell(tid, ri, ci, "below") }]), "-",
      // 아래는 묶음(누르면 같은 자리에서 하위 항목으로 - 메뉴가 한 화면에 들어오게) - 이름 · 차례 = 슬라이드 표 칸 메뉴(고르기 · 칸 · 모양 · 표)
      { label: "고르기", sub: [{ label: "행 전체 고르기", act: () => { focusCellById(cid); selectLine("row"); } }, { label: "열 전체 고르기", act: () => { focusCellById(cid); selectLine("col"); } }, { label: "표 전체 고르기", act: () => { focusCellById(cid); selectLine("table"); } }] },
      { label: "칸", sub: [
        { label: "칸 나누기…", act: () => splitCellAsk(tid, cid) }, { label: "병합 풀기", disabled: !(me.rs > 1 || me.cs > 1), act: () => splitCell(tid, ri, ci, cid) }, "-",
        { label: "이 열로 정렬 - 오름차순", disabled: !plain, act: () => { focusCellById(cid); tableSort(tid, tableGrid(t)[ri][ci].col, false); } },
        { label: "이 열로 정렬 - 내림차순", disabled: !plain, act: () => { focusCellById(cid); tableSort(tid, tableGrid(t)[ri][ci].col, true); } }] },
      { label: "모양", sub: [
        { label: "머리글 행", on: !!t.rows[ri].head, act: () => changeTable(tid, (x) => { if (x.rows[ri].head) delete x.rows[ri].head; else x.rows[ri].head = true; return x; }) }, "-",
        { label: "칸 채우기(회색)", on: !!t.rows[ri].cells[ci].fill, act: () => changeTable(tid, (x) => { const c = x.rows[ri].cells[ci]; if (c.fill) delete c.fill; else c.fill = "#eeeeee"; return x; }) }, "-",
        { label: "테두리 없음(배치용 표)", on: t.border === "none", act: () => changeTable(tid, (x) => { if (x.border === "none") delete x.border; else x.border = "none"; return x; }) },
        { label: "칸 사이 세로선만", on: t.border === "inner-v", act: () => changeTable(tid, (x) => { if (x.border === "inner-v") delete x.border; else x.border = "inner-v"; return x; }) }, "-",
        { label: "행 높이 고르게", act: () => { focusCellById(cid); evenRows(tid, cid); } }, "-",
        { label: "행을 쪽에서 나누지 않기 (Word)", on: !!t.rows[ri].cantSplit, act: () => changeTable(tid, (x) => { if (x.rows[ri].cantSplit) delete x.rows[ri].cantSplit; else x.rows[ri].cantSplit = true; return x; }) },
        { label: "칸 글 세로로", on: t.rows[ri].cells[ci].dir === "vert", act: () => changeTable(tid, (x) => { const c = x.rows[ri].cells[ci]; if (c.dir) delete c.dir; else c.dir = "vert"; return x; }) },
        { label: "칸 여백 (위 · 오른쪽 · 아래 · 왼쪽)…", act: () => cellPadsAsk(tid, ri, ci) }] },
      { label: "표", sub: [
        { label: "행 위로 옮기기", key: "Alt+Shift+↑", disabled: ri < 1, act: () => { focusCellById(cid); moveRow(tid, cid, -1); } },
        { label: "행 아래로 옮기기", key: "Alt+Shift+↓", disabled: ri >= t.rows.length - 1, act: () => { focusCellById(cid); moveRow(tid, cid, 1); } },
        { label: "열 왼쪽으로 옮기기", key: "Alt+Shift+←", disabled: cb.col < 1, act: () => { focusCellById(cid); moveCol(tid, cid, -1); } },
        { label: "열 오른쪽으로 옮기기", key: "Alt+Shift+→", disabled: cb.col >= t.cols.length - 1, act: () => { focusCellById(cid); moveCol(tid, cid, 1); } },
        { label: "표 위로 옮기기", disabled: blocks().findIndex((b) => b.id === tid) < 1, act: () => moveTable(tid, cid, -1) },
        { label: "표 아래로 옮기기", disabled: blocks().findIndex((b) => b.id === tid) >= blocks().length - 1, act: () => moveTable(tid, cid, 1) }, "-",
        { label: "여기서 표 나누기", disabled: ri < 1, act: () => splitTable(tid, ri) },
        { label: "위 표와 합치기", disabled: !joinTarget(tid), act: () => joinTable(tid) },
        { label: "표를 글로(칸 = 탭)", act: () => tableToText(tid) }, "-",
        { label: "표 지우기", act: () => changeTable(tid, () => null) }] },
      ...(CMT ? ["-", CMT.menuItem()] : []),  // 새 댓글(공용 - 칸에서 고른 글 · 커서 자리 낱말)
    ];
  }
  /** 칸 여백 네 변(mm) - "위, 오른쪽, 아래, 왼쪽" 또는 숫자 하나(네 변 같게 = pad) · 비우면 표의 칸 여백을 따른다 */
  async function cellPadsAsk(tid, ri, ci) {
    const t = blockAt(tid), c = t && t.rows[ri] && t.rows[ri].cells[ci]; if (!c) return;
    const now = c.pads ? [c.pads.t, c.pads.r, c.pads.b, c.pads.l].join(", ") : typeof c.pad === "number" ? String(c.pad) : "";
    const ans = await ask("칸 여백 (mm · 0~10) - 위, 오른쪽, 아래, 왼쪽 · 숫자 하나면 네 변 같게 · 비우면 표의 칸 여백", now, { title: "칸 여백" }); if (ans === null) return;
    const v = ans.trim() === "" ? [] : ans.split(/[,\s]+/).filter(Boolean).map(Number);
    if (v.some((x) => !(x >= 0 && x <= 10)) || ![0, 1, 4].includes(v.length)) { toast("0~10 의 수를 하나 또는 넷(위, 오른쪽, 아래, 왼쪽) 적어 주세요", 4000); return; }
    changeTable(tid, (x) => { const cc = x.rows[ri].cells[ci]; delete cc.pad; delete cc.pads; if (v.length === 1) cc.pad = v[0]; else if (v.length === 4) { if (v.every((y) => y === v[0])) cc.pad = v[0]; else cc.pads = { t: v[0], r: v[1], b: v[2], l: v[3] }; } return x; });
  }
  function tableMenu(tid, cid, at) {
    const items = tableMenuItems(tid, cid); if (items) openMenu(at, items);
  }
  async function insertTable(nr, nc, sel) {
    const s = sel || ed.selection(); let rows = +nr || 0, cols = +nc || 0;
    if (!rows || !cols) {  // 크기 직접 입력
      const ans = await ask("표 크기 - 행×열", "3×3", { title: "표 넣기", ok: "넣기" }); if (!ans) return;
      const m = ans.match(/(\d+)\D+(\d+)/); if (!m) { toast("행×열 꼴로 적어 주세요(예: 3×4)"); return; }
      rows = +m[1]; cols = +m[2];
    }
    rows = Math.max(1, Math.min(50, rows)); cols = Math.max(1, Math.min(12, cols));
    const i = s ? blocks().findIndex((b) => b.id === s.f.id) : blocks().length - 1;
    snapshot("format");
    const tb = newTable(rows, cols), after = newPara();
    S.deck.blocks = [...blocks().slice(0, i + 1), tb, ...(blocks()[i + 1] && T.isText(blocks()[i + 1]) ? [] : [after]), ...blocks().slice(i + 1)];
    ed.refresh(); afterChange();
    const first = document.querySelector(`[data-id="${tb.id}"] .pg-cell`); if (first) first.focus();
  }

  // ---------------------------------------------------------------- 그림 - 글자처럼 놓인 블록(가운데·왼쪽·오른쪽). Word 로 나갈 수 있는 png·jpg·gif 만
  /** 블록 뒤에 넣는다 - 선택이 있는 문단 뒤(없으면 맨 끝). 그림·표 뒤에 칠 자리가 없으면 빈 문단을 붙인다 */
  function insertAfterSel(block) {
    const s = ed.selection(), i = s ? blocks().findIndex((b) => b.id === s.f.id) : blocks().length - 1;
    snapshot("format");
    const tailP = blocks()[i + 1] && T.isText(blocks()[i + 1]) ? [] : [newPara()];
    S.deck.blocks = [...blocks().slice(0, i + 1), block, ...tailP, ...blocks().slice(i + 1)];
    ed.refresh(); afterChange();
  }
  async function insertImage(file) {
    if (!file) return;
    if (!NexaImage.WORD.includes(file.type)) { toast("png · jpg · gif 그림만 넣을 수 있습니다"); return; }
    const r = await NexaImage.upload(api, file);  // 읽기 · 크기 재기 · 올리기 = 공용(nexa-image.js - 슬라이드·시트와 같은 함수)
    if (!r.ok) { toast("그림을 올리지 못했습니다: " + r.error, 6000); return; }
    putImageSrc(r.src, r.nw, r.nh);
  }
  /** 올라간 그림(src) → 지금 자리: 본문이면 그림 블록(문단처럼) · 표 칸 · 글 상자 안이면 글자처럼 놓인 그림. nw · nh = 원래 크기(px · 96dpi) */
  function putImageSrc(src, nw, nh) {
    const r = { src, nw, nh };
    const w = Math.min(S.box.cw, Math.max(10, Math.round((r.nw || 400) * 25.4 / 96)));  // 원래 크기(96dpi 기준 mm), 본문 너비를 넘지 않게
    if (cur && cur !== ed) {  // 표 칸·글 상자 안 - 블록 그림을 둘 수 없으니 그 자리에 글자처럼 놓인 그림으로(그 칸·상자의 너비를 넘지 않게)
      const host = document.activeElement && document.activeElement.closest ? document.activeElement.closest(".nt-host") : null;
      const room = host && geo && host !== $("#ed") ? Math.max(5, Math.floor(host.clientWidth / geo.mm) - 1) : S.box.cw;
      const ww = Math.max(5, Math.min(w, room)), h = r.nw && r.nh ? r1(ww * r.nh / r.nw) : undefined;
      cur.insertImage({ src: r.src, w: ww, ...(h ? { h } : {}) });
      return;
    }
    insertAfterSel({ id: rid("i"), type: "image", src: r.src, w });
  }
  // ---------------------------------------------------------------- 쪽 미리보기 레일(왼쪽) - 슬라이드 미리보기 레일과 같은 모양·동작
  //   종이(#paper) 사본 하나를 레일 폭에 맞게 줄여 놓는다 - 종이에 이미 쪽 장(#sheets)이 틈을 두고 그려져 있어 줄이면 쪽 카드가 세로로 늘어선 모양이 된다.
  //   사본은 Shadow DOM 안에 둔다(같은 id 가 문서에 둘 생기지 않게 - 편집 코드·시험의 $("#ed") 가 사본을 보지 않는다). 쪽마다 번호·지금 쪽 테두리·누를 자리는 그 위에 겹친다.
  let railT = 0, railCur = -1, railSig = "", railPick = -1, railHold = 0;  // railPick = 카드·키보드로 고른 쪽(본문이 그 쪽으로 가는 동안은 스크롤 위치로 다시 세지 않는다 - railHold 까지)
  const railOn = () => !document.body.classList.contains("norail");
  function railGeo() {
    if (!geo || !S.box) return null;
    const pw = S.box.w * geo.mm, ph = S.box.h * geo.mm, inner = $("#railList").clientWidth;
    return pw > 0 && inner > 0 ? { pw, ph, step: ph + geo.gap, k: inner / pw } : null;
  }
  /** 지금 화면에 보이는 쪽(0부터) - 본문 영역 위에서 30% 자리가 놓인 쪽 */
  function currentPage() {
    const g = railGeo(), sc = $("#scroll").getBoundingClientRect(), pr = $("#paper").getBoundingClientRect(); if (!g) return 0;
    const z = pr.width / g.pw || 1, y = (sc.top + sc.height * 0.3 - pr.top) / z;
    return Math.max(0, Math.min((S.pages || 1) - 1, Math.floor(y / g.step)));
  }
  function scrollToPage(k) {
    const g = railGeo(), sc = $("#scroll"), pr = $("#paper").getBoundingClientRect(); if (!g) return;
    const z = pr.width / g.pw || 1;
    sc.scrollTop += pr.top + k * g.step * z - sc.getBoundingClientRect().top - 8;
  }
  function railMark(force) {
    if (!railOn()) return;
    if (railPick >= 0 && Date.now() >= railHold && !force) railPick = -1;  // 고른 뒤 사용자가 본문을 스크롤하면 다시 스크롤 위치를 따른다
    const c = railPick >= 0 ? Math.min(railPick, (S.pages || 1) - 1) : currentPage(); if (c === railCur && !force) return;
    railCur = c;
    for (const el of $$("#railFrames .thumb")) el.classList.toggle("cur", +el.dataset.i === c);
    const on = $(`#railFrames .thumb[data-i="${c}"]`), box = $("#railScroll");  // 레일 안에서도 지금 쪽이 보이게(슬라이드의 ensureThumbVisible 과 같다)
    if (on) { const a = on.getBoundingClientRect(), b = box.getBoundingClientRect(); if (a.top < b.top + 6) box.scrollTop -= b.top + 6 - a.top; else if (a.bottom > b.bottom - 6) box.scrollTop += a.bottom - b.bottom + 6; }
  }
  function drawRail() {
    clearTimeout(railT);
    if (!railOn() || S.printing || !S.deck) return;
    const g = railGeo(); if (!g) return;
    const n = S.pages || 1, mini = $("#railMini"), frames = $("#railFrames"), list = $("#railList");
    const sr = mini.shadowRoot || mini.attachShadow({ mode: "open" });
    const styles = [...document.querySelectorAll('style, link[rel="stylesheet"]')];
    if (sr._n !== styles.length) {  // 화면의 스타일을 그대로(같은 id 규칙이 사본에도 걸린다) - 스타일 수가 바뀌면 다시 가져온다
      for (const x of [...sr.querySelectorAll("style, link")]) x.remove();
      for (const x of styles) sr.insertBefore(x.cloneNode(true), sr.firstChild);
      sr._n = styles.length;
    }
    const paper = $("#paper").cloneNode(true);
    for (const x of paper.querySelectorAll("#fnMeasure, .nx-h, .pg-rot")) x.remove();
    for (const x of paper.querySelectorAll("[contenteditable]")) x.removeAttribute("contenteditable");
    for (const x of paper.querySelectorAll(".sel, .pg-csel, .pg-colrz, .nx-sel")) x.classList.remove("sel", "pg-csel", "pg-colrz", "nx-sel");
    paper.style.zoom = "1"; paper.style.margin = "0"; paper.inert = true;
    let wrap = sr.querySelector(".pg-railwrap");
    if (!wrap) { wrap = document.createElement("div"); wrap.className = "pg-railwrap"; sr.appendChild(wrap); }
    wrap.style.cssText = `position:absolute;left:0;top:0;width:${g.pw}px;transform:scale(${g.k});transform-origin:0 0;pointer-events:none;`;
    wrap.replaceChildren(paper);
    const total = (n * g.step - geo.gap) * g.k;
    mini.style.height = total + "px"; list.style.height = total + "px";
    // 높이를 주고 나면 세로 스크롤 막대가 생기거나 없어져 미리보기 칸의 너비가 달라질 수 있다 - 그러면 배율이 옛 너비 기준이라 사본의 오른쪽이 잘려 보인다(새로 고친 직후).
    //   너비가 달라졌으면 그 너비로 한 번 더 그린다(되풀이는 두 번까지 - 막대가 생겼다 없어졌다 하는 경계에서 돌지 않게)
    const g2 = railGeo();
    if (g2 && Math.abs(g2.k - g.k) > 1e-4 && (drawRail._re || 0) < 2) { drawRail._re = (drawRail._re || 0) + 1; try { drawRail(); } finally { drawRail._re = 0; } return; }
    const sig =n + ":" + g.k.toFixed(4) + ":" + g.step.toFixed(1);
    if (sig !== railSig) {  // 쪽 수·크기가 바뀌었을 때만 틀을 다시 만든다(글만 바뀌면 사본만 갈아 끼운다)
      railSig = sig;
      frames.innerHTML = Array.from({ length: n }, (_, i) => `<div class="thumb" data-i="${i}" title="${i + 1}쪽으로" style="top:${(i * g.step * g.k).toFixed(1)}px;height:${(g.ph * g.k).toFixed(1)}px"><span class="num">${i + 1}</span></div>`).join("");
    }
    railMark(true); railBadges();
  }
  /** 쪽 카드의 배지 - 그 쪽에 놓인 블록에 걸린 AI 요청(대기 · 처리 중)과 확인하지 않은 변경 수(슬라이드 미리보기의 배지와 같은 뜻) */
  function railBadges() {
    if (!railOn() || !geo) return;
    const n = S.pages || 1, req = new Array(n).fill(0), work = new Array(n).fill(0), chg = new Array(n).fill(0), pageOf = new Map();
    for (const el of $("#ed").children) { if (!el.dataset.id) continue; const p = Math.min(n - 1, elPos(el).page); pageOf.set(el.dataset.id, p); if (el.classList.contains("chg-on")) chg[p]++; }
    for (const r of S.reqs || []) {
      if (r.status !== "open" && r.status !== "working") continue;
      const id = [r.element, r.slide, ...(r.elements || [])].find((x) => x && pageOf.has(x)); if (!id) continue;  // 문서 전체에 건 요청은 쪽에 달지 않는다
      (r.status === "working" ? work : req)[pageOf.get(id)]++;
    }
    for (const el of $$("#railFrames .thumb")) {
      const i = +el.dataset.i, h = (req[i] ? `<span class="bd req" title="세션에 보낸 요청(대기)">요청${req[i]}</span>` : "") + (work[i] ? `<span class="bd work" title="세션이 처리 중">처리${work[i]}</span>` : "") + (chg[i] ? `<span class="bd chg" title="확인하지 않은 변경">변경${chg[i]}</span>` : "");
      let box = el.querySelector(".badges");
      if (!h) { if (box) el.removeChild(box); continue; }
      if (!box) { box = document.createElement("div"); box.className = "badges"; el.appendChild(box); }
      if (box.innerHTML !== h) box.innerHTML = h;
    }
  }
  /** 요청·변경 표시가 바뀐 뒤 - 쪽 나눔이 자리를 다시 잡은 다음에 센다(바로 세면 문서를 다시 읽은 직후 앞쪽 카드에 잠깐 붙는다) */
  let badgeT = 0;
  function railBadgesSoon() { if (!railOn()) return; clearTimeout(badgeT); badgeT = setTimeout(railBadges, 300); }
  /** 쪽 나눔이 끝날 때마다 불린다 - 치는 동안은 미루고 잠깐 멈추면 다시 그린다 */
  function railSoon(ms) { if (!railOn()) return; clearTimeout(railT); railT = setTimeout(drawRail, ms === undefined ? (PREF("liveRail") ? 500 : 3000) : ms); }  // 옵션 liveRail 을 끄면 입력이 멈춘 뒤 3초(창 크기 · 켜기처럼 ms 를 준 것은 그대로)
  function toggleRail(show) {
    const on = show === undefined ? !railOn() : !!show;
    document.body.classList.toggle("norail", !on);
    try { localStorage.setItem("nexaPageRail", on ? "1" : "0"); } catch (e) { /* 기억 못 해도 그대로 */ }
    if (S.zoom === "fit") applyZoom("fit"); else pageLines();
    if (on) { railSig = ""; railSoon(0); }
  }
  function bindRail() {
    { let on = "1"; try { on = localStorage.getItem("nexaPageRail") || "1"; } catch (e) { /* 기본 = 보임 */ } document.body.classList.toggle("norail", on === "0"); }
    $("#railBtn").onclick = () => toggleRail();
    document.addEventListener("keydown", (e) => { if ((e.ctrlKey || e.metaKey) && e.shiftKey && !e.altKey && (e.key === "\\" || e.key === "|")) { e.preventDefault(); toggleRail(); } });
    // 쪽 고르기 - 카드를 누르거나 미리보기에 초점이 있을 때 키보드로(슬라이드 미리보기와 같은 키: ↑↓ 한 쪽 · PageUp/PageDown 한 화면 · Home/End 처음·끝). 고른 쪽으로 본문이 가고, 미리보기 안에서도 그 카드가 보이게 한다(engine-request #31)
    const railGo = (k) => { k = Math.max(0, Math.min((S.pages || 1) - 1, k)); railPick = k; railHold = Date.now() + 700; scrollToPage(k); railMark(true); };
    $("#railScroll").tabIndex = 0;
    $("#railFrames").addEventListener("click", (e) => { const t = e.target.closest(".thumb"); if (t) { railGo(+t.dataset.i); $("#railScroll").focus({ preventScroll: true }); } });
    $("#rail").addEventListener("keydown", (e) => {
      if (e.ctrlKey || e.metaKey || e.altKey) return;
      const n = S.pages || 1, c = railCur < 0 ? currentPage() : railCur, f = $("#railFrames .thumb"), f2 = $$("#railFrames .thumb")[1];
      const step = f && f2 ? f2.getBoundingClientRect().top - f.getBoundingClientRect().top : 0, per = step > 0 ? Math.max(1, Math.floor($("#railScroll").clientHeight / step) - 1) : 1;  // 한 화면 = 미리보기에 보이는 카드 수 - 1
      const to = { ArrowUp: c - 1, ArrowDown: c + 1, PageUp: c - per, PageDown: c + per, Home: 0, End: n - 1 }[e.key];
      if (to === undefined) return;
      e.preventDefault(); e.stopPropagation(); railGo(to);
    });
    $("#railFrames").addEventListener("contextmenu", (e) => {
      const t = e.target.closest(".thumb"); if (!t) return;
      e.preventDefault(); const i = +t.dataset.i;
      openMenu({ x: e.clientX, y: e.clientY }, [{ h: `${i + 1}쪽 / ${S.pages || 1}쪽` }, { label: "이 쪽으로 가기", act: () => scrollToPage(i) }, "-", { label: "쪽 설정…", act: () => pageSetup() }, { label: "인쇄…", key: "Ctrl+P", act: () => window.print() }, "-", { label: "쪽 미리보기 숨기기", act: () => toggleRail(false) }, ...pageShot(i)]);
    });
    let raf = 0;
    $("#scroll").addEventListener("scroll", () => { if (raf) return; raf = requestAnimationFrame(() => { raf = 0; railMark(); }); }, { passive: true });
    // 폭 조절 = 공용 크기 띠(슬라이드 레일과 같은 컴포넌트 · 같은 범위 120 ~ min(480, 화면의 35%) · 가운데 최소 360 · 두 번 누르면 처음 폭 226px · ← → 키)
    // 바뀌면 쪽 레일 축척(railGeo - 레일 폭에서 셈)을 다시 그리고 종이 자리를 맞춘다. 끄는 동안은 맞춤 확대 · 레일만, 놓을 때 쪽 표시(pageLines)까지 - 본문 너비(mm)는 그대로라 쪽 나눔은 바뀌지 않는다
    if (window.NexaSide && NexaSide.resizer) NexaSide.resizer({ handle: $("#railSplit"), panel: $("#rail"), cssVar: "--railW", key: "nexaPageRailW", dir: 1, min: 120, max: 480, ratio: 0.35,
      onResize: (w, a) => { if (S.zoom === "fit") applyZoom("fit"); else if (!a.live) pageLines(); railSig = ""; railSoon(60); } });
    window.addEventListener("resize", () => railSoon(120));
  }
  /** 쪽 레일의 '이미지로 복사' 두 항목(공용 NexaClip.shotItems - 슬라이드 썸네일과 같은 기준) - 선명한 = 쪽 크기 96dpi · 썸네일 = 레일에 보이는 쪽 그림 크기(카드 틀 아님 - railGeo 배율).
   *  그림은 서버가 헤드리스 Chrome 으로 page.html?print=1&shot=<쪽> 을 찍는다(/api/clip-png page · 인쇄 쪽 사본과 같은 배치). 고친 내용이 있으면 먼저 저장 */
  function pageShot(i) {
    if (!window.NexaClip || !NexaClip.shotItems || !S.box) return [];
    const full = NexaClip.pagePx(S.box);
    const flush = async () => { if (S.dirty) { stopSave(); await save(); } return !S.dirty; };
    const make = () => NexaClip.shotFetch({ base: BASE, body: { deck: S.id, page: i, box: { x: 0, y: 0, w: full.w, h: full.h }, scale: 1 }, w: full.w, h: full.h, flush });
    return NexaClip.shotItems({ make, full, shown: () => { const g = railGeo(); return g ? { w: g.pw * g.k, h: g.ph * g.k } : null; }, say: toast });
  }
  /** 붙여넣기·끌어다 놓기로 온 그림들 - 본문의 지금 자리 다음에 차례로 넣는다. 표 칸·글 상자 안에서는 본문에 넣으라고 알린다 */
  async function insertImageFiles(files, hadOther) {
    if (!files.length) { if (hadOther) toast("png · jpg · gif 그림만 넣을 수 있습니다"); return; }
    if (cur !== ed && !(cur && cur.selection())) { toast("그림을 넣을 자리에 커서를 두세요", 4000); return; }  // 표 칸·글 상자 안이면 그 자리에 글자처럼(insertImage)
    for (const f of files) await insertImage(f);
    toast(files.length > 1 ? `그림 ${files.length}개를 넣었습니다` : "그림을 넣었습니다");
  }
  /** 서버가 바꾼 PowerPoint 도형(슬라이드 요소) → 공용 모형 → 이 문서의 떠 있는 개체 · 표(pastePortable 과 같은 자리 규칙) - 바꾸지 못한 것은 알린다 */
  function pastePpt(els, skipped) {
    // 그림 하나뿐이면(Word · PowerPoint 에서 그림만 복사) 떠 있는 개체가 아니라 본문 그림(갈무리 그림을 붙일 때와 같은 길 · 커서 자리 - DP-P86). 그림 + 다른 도형은 개체(DR-P48)
    if (els && els.length === 1 && els[0] && els[0].type === "image" && els[0].src && !(skipped || []).length) {
      putImageSrc(els[0].src, +els[0].w || 0, +els[0].h || 0); toast("그림을 넣었습니다");
      return [];
    }
    const r = NexaClip.portableOf(els, BASE), made = pastePortable(r.list, 1), why = [...new Set([...(skipped || []), ...r.approx])];
    if (made.length && OBJ) OBJ.select(made);
    if (why.length) toast(`PowerPoint 도형을 붙였습니다 - 바꾸지 못한 것: ${why.join(" · ")}`, 5000);
    return made;
  }
  /** 클립보드의 그림 파일 → PowerPoint 도형(서버 PC 클립보드의 고유 형식)이면 개체로 · 아니면 그림(본문 · 표 칸 · 글 상자 지금 자리). 서식 붙여넣기가 그림만 있는 HTML 을 넘길 때도 이 길 */
  function pasteImageFiles(dt) {
    const all = NexaImage.files(dt), ok = NexaImage.files(dt, NexaImage.WORD); if (!all.length) return;
    const png = all.find((f) => f.type === "image/png") || null, plainPaste = () => insertImageFiles(ok, all.length > ok.length);
    if (png && !NexaClip.asText(true) && NexaClip.pptPaste && NexaClip.pptPaste({ base: BASE, deck: S.id, png, plain: "", done: pastePpt, fallback: plainPaste })) return;
    plainPaste();
  }
  /** 본문 붙여넣기 - 글 있는 PowerPoint 도형(그림 + 글)이면 도형 길(서버 /api/clip-paste)로 → 받았으면 true(처리는 비동기). 물을지는 세 화면 공용 판정(NexaClip.pptAsk -
   *  Word · Excel 의 보통 글 · 표 · 표가 든 HTML · nexa 개체 복사는 묻지 않는다). 아니면(서버가 nomatch) 그때의 글 · HTML 로 원래 본문 붙여넣기(서식 있는 HTML → 표 → 글)를 그대로 (F3) */
  function pptFirst(dt) {
    if (!window.NexaClip || !NexaClip.pptAsk || !NexaClip.pptPaste || !window.NexaImage) return false;
    if (!NexaImage.hasText(dt)) return false;  // 그림만 = 그림 받기 길(bindImageIntake → pasteImageFiles 가 도형 길을 먼저 묻는다)
    const plain = dt.getData("text/plain") || "", html = dt.getData("text/html") || "", png = NexaImage.files(dt).find((f) => f.type === "image/png") || null;
    if (!NexaClip.pptAsk({ html, plain, png })) return false;
    const kept = { "text/plain": plain, "text/html": html }, fdt = { getData: (k) => kept[k] || "", items: [], files: [], types: Object.keys(kept).filter((k) => kept[k]) };  // 이벤트가 끝나면 클립보드 글을 다시 읽을 수 없다 - 붙일 때의 글을 잡아 둔다
    const fallback = () => {
      if (richPaste(fdt, ed, false)) return;
      const g = clipGrid(fdt, false);
      if (g && g.table) insertTableGrid(g.grid); else if (plain) ed.pasteText(plain);
    };
    return NexaClip.pptPaste({ base: BASE, deck: S.id, png, plain, html, done: pastePpt, fallback });
  }
  function bindImageIntake() {
    // 붙여넣기 - 클립보드에 그림만 있을 때(글이 같이 있으면 글 붙여넣기가 먼저 - 시트와 같은 규칙). 옆 패널·대화 상자의 입력칸에서는 받지 않는다
    document.addEventListener("paste", (e) => {
      const t = e.target, inPaper = t && t.closest && t.closest("#paper");
      if (!inPaper && t && (/^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName) || t.isContentEditable || (t.closest && t.closest("#side, .dlg-back, #findBox")))) return;
      const dt = e.clipboardData; if (!dt || e.defaultPrevented || NexaImage.hasText(dt)) return;  // defaultPrevented - 개체 붙여넣기(공용 배선)가 이미 받았다(같이 실린 그림을 또 넣지 않는다)
      if (!NexaImage.files(dt).length) return;
      e.preventDefault(); e.stopPropagation();
      pasteImageFiles(dt);
    }, true);
    NexaImage.bindDrop($("#scroll"), { accept: NexaImage.WORD, onFiles: (fs, e, other) => insertImageFiles(fs, other) });
  }
  /** 그림의 배치(오피스의 '텍스트 배치') - 문단처럼 = 본문의 그림 블록 · 글 앞 / 글 뒤 = 떠 있는 그림 개체(자유 배치 · 끌어서 옮긴다).
   *  본문 그림 → 떠 있는 그림: 지금 보이는 자리·크기 그대로 개체로 바꾸고 가까운 문단에 맨다 */
  function imageToObject(bid, z) {
    const i = blocks().findIndex((b) => b.id === bid), b = blocks()[i]; if (!b || b.type !== "image" || !geo) return;
    const paras = blocks().filter((x) => x.type === "p");
    const tb = z === "topbottom";  // 위아래 = 그림 다음 문단에 매고 그 문단 위에 놓는다(보이던 자리 그대로)
    const a = (tb ? blocks().slice(i + 1).find((x) => x.type === "p") : null) || [...blocks().slice(0, i)].reverse().find((x) => x.type === "p") || blocks().slice(i + 1).find((x) => x.type === "p") || paras[0];
    if (!a) { toast("문단이 하나는 있어야 떠 있는 그림으로 바꿀 수 있습니다"); return; }
    const host = blockElOf(bid), img = host && host.querySelector("img"); if (!img) return;
    const pos = elPos(img), box = S.box, w = Math.max(2, r1(img.offsetWidth / geo.mm)), h = Math.max(2, r1(img.offsetHeight / geo.mm));  // 그림 자체의 자리(블록 위쪽 여백은 빼고)
    const ir = img.getBoundingClientRect(), lr = $("#objs").getBoundingClientRect(), sc = edScale(), sheet = box.h * geo.mm + geo.gap;  // 개체 층에서 잰 그림의 자리 - 보이던 그대로
    const x = (ir.left - lr.left) / sc / geo.mm;
    const o = { id: rid("o"), type: "image", src: b.src, anchor: a.id, rel: "page", x: r1(x), y: r1(((ir.top - lr.top) / sc - pos.page * sheet) / geo.mm), w, h };
    if (b.alt) o.alt = b.alt;
    if (z === "behind") o.z = "behind";
    if (tb && blocks().indexOf(a) > i) { o.rel = "para"; o.x = r1(x - box.l); o.y = 0; o.wrap = "topbottom"; }
    snapshot("format");
    S.deck.blocks = blocks().filter((_, k) => k !== i); if (!S.deck.blocks.some(T.isText)) S.deck.blocks.push(newPara());
    S.deck.objects = [...objs(), o]; S.pick = null;
    ed.refresh(); drawObjects(); pickObj(o.id); afterChange(true);
    if (z === "square") placeImage(o.id, "square");  // 옆으로 흐름 - 떠 있는 그림으로 만든 자리에서 매일 문단·놓는 쪽을 정한다
  }
  /** 개체를 문단 기준(rel para)으로 바꾸는 좌표 - 화면의 자리는 그대로. 이미 문단 기준이면 빈 객체 */
  function paraPatch(o) {
    if (o.rel === "para") return {};
    const el = objEls.get(o.id), a = blockElOf(o.anchor); if (!el || !a || !geo) return {};
    const pos = elPos(a);
    return { rel: "para", x: r1(parseFloat(el.style.left) / geo.mm - S.box.l), y: r1((parseFloat(el.style.top) - S.box.t * geo.mm - pos.y) / geo.mm) };
  }
  /** 떠 있는 그림의 배치 바꾸기 - front(글 앞) · behind(글 뒤) · topbottom(위아래 - 문단 위에 자리를 차지하고 글을 밀어낸다) · inline(문단처럼) */
  function placeImage(id, how) {
    const o = objAt(id); if (!o || o.type !== "image") return;
    if (how === "inline") return imageToBlock(id);
    if (how === "char") return objectToRun(id);
    const clean = (y) => { for (const k of Object.keys(y)) if (y[k] === undefined) delete y[k]; return y; };
    if (how === "topbottom") {
      const el = objEls.get(id), top = el ? el.getBoundingClientRect().top : 0, ids = new Set(blocks().filter((b) => b.type === "p").map((b) => b.id));
      const below = el ? [...$("#ed").children].find((e) => ids.has(e.dataset.id) && e.getBoundingClientRect().top >= top - 2) : null;  // 그림 위쪽 아래에서 시작하는 첫 문단
      const p = paraPatch(o);
      changeObj(id, (x) => clean({ ...x, ...p, ...(below ? { anchor: below.dataset.id, y: 0 } : { y: Math.max(0, p.y !== undefined ? p.y : x.y) }), z: undefined, side: undefined, wrap: "topbottom" }));
    }
    else if (how === "square") {  // 옆으로 흐름 - 그림 위쪽 아래에서 시작하는 첫 문단(목록 아님)에 매고, 그림이 본문의 어느 쪽 절반에 있었는지로 왼쪽/오른쪽을 정한다
      const el = objEls.get(id), r = el ? el.getBoundingClientRect() : null, ids = new Set(blocks().filter((b) => b.type === "p").map((b) => b.id));  // 목록 문단도 된다(글머리는 글과 함께 그림 옆으로)
      const below = r ? [...$("#ed").children].find((e) => ids.has(e.dataset.id) && e.getBoundingClientRect().top >= r.top - 2) : null;
      const host = below || blockElOf(o.anchor), hr = host ? host.getBoundingClientRect() : null;
      const side = r && hr && r.left + r.width / 2 > hr.left + hr.width * 0.6 ? "right" : "left";  // 가운데에 있던 그림은 왼쪽(뚜렷이 오른쪽에 있을 때만 오른쪽)
      const p = paraPatch(o);
      changeObj(id, (x) => clean({ ...x, ...p, ...(below ? { anchor: below.dataset.id } : {}), x: 0, y: 0, z: undefined, wrap: "square", side: side === "right" ? "right" : undefined }));
    }
    else changeObj(id, (x) => clean({ ...x, wrap: undefined, side: undefined, z: how === "behind" ? "behind" : undefined }));
  }
  const placeOf = (o) => ((o.wrap === "topbottom" || o.wrap === "square") && o.rel === "para" ? o.wrap : o.z === "behind" ? "behind" : "front");
  const PLACES = [["char", "글자처럼"], ["inline", "문단처럼"], ["topbottom", "위아래"], ["square", "옆으로 흐름"], ["front", "글 앞"], ["behind", "글 뒤"]];
  /** 떠 있는 그림 → 본문 그림(문단처럼): 매인 문단 바로 다음에 넣는다 */
  function imageToBlock(oid) {
    const o = objAt(oid); if (!o || o.type !== "image") return;
    const i = blocks().findIndex((b) => b.id === o.anchor), b = { id: rid("i"), type: "image", src: o.src, w: Math.min(S.box.cw, Math.max(10, Math.round(o.w))) };
    if (o.alt) b.alt = o.alt;
    snapshot("format");
    S.deck.objects = objs().filter((x) => x.id !== oid);
    const at = i < 0 ? blocks().length : i + 1;
    S.deck.blocks = [...blocks().slice(0, at), b, ...blocks().slice(at)];
    S.obj = null; S.pick = b.id; ed.refresh(); drawObjects(); afterChange(true); markPick();
  }
  // ---- 글자처럼 놓인 그림(글 조각 img - Word 의 '텍스트 줄 안'). 그림 블록·떠 있는 그림 ↔ 글자처럼
  /** 글 조각 그림의 정보 - 블록·개체의 src·크기·설명에서. 너비는 본문 너비를 넘지 않게 */
  const runImg = (x, h) => { const w = Math.max(5, Math.min(S.box.cw, r1(+x.w || 60))), im = { src: x.src, w }; if (h && +h > 0) im.h = r1(+h * w / (+x.w || w)); if (x.alt) im.alt = x.alt; return im; };
  /** 그림 블록 → 글자처럼: 블록을 지우고 바로 앞 문단의 끝(없으면 다음 문단의 처음 · 둘 다 없으면 그 자리의 새 문단)에 그림 조각으로 */
  function blockToRun(bid) {
    const i = blocks().findIndex((b) => b.id === bid), b = blocks()[i]; if (!b || b.type !== "image") return;
    const img = runImg(b, b.h), prev = blocks()[i - 1], next = blocks()[i + 1];
    snapshot("format");
    let host, off;
    if (T.isText(prev)) { host = { ...prev, runs: T.insertImage(prev.runs, T.length(prev.runs), img) }; off = T.length(prev.runs); }
    else if (T.isText(next)) { host = { ...next, runs: T.insertImage(next.runs, 0, img) }; off = 0; }
    else { host = { id: rid("p"), type: "p", runs: T.insertImage([], 0, img) }; off = 0; }
    const nb = [];
    blocks().forEach((x, k) => { if (k === i) { if (!T.isText(prev) && !T.isText(next)) nb.push(host); return; } nb.push(x.id === host.id ? host : x); });
    reanchor(S.deck.blocks, nb); S.deck.blocks = nb; S.pick = null; cur = ed;
    ed.refresh({ a: { id: host.id, off }, f: { id: host.id, off: off + 1 } }); afterChange(true); markPick();
  }
  /** 떠 있는 그림 → 글자처럼: 개체를 지우고 매인 문단의 처음에 그림 조각으로 */
  function objectToRun(oid) {
    const o = objAt(oid); if (!o || o.type !== "image") return;
    const i = blocks().findIndex((b) => b.id === o.anchor && T.isText(b)); if (i < 0) return;
    const img = runImg(o, o.h);
    snapshot("format");
    S.deck.objects = objs().filter((x) => x.id !== oid);
    S.deck.blocks = blocks().map((b, k) => (k === i ? { ...b, runs: T.insertImage(b.runs, 0, img) } : b));
    S.obj = null; pickObj(null); cur = ed; const id = blocks()[i].id;
    ed.refresh({ a: { id, off: 0 }, f: { id, off: 1 } }); drawObjects(); afterChange(true);
  }
  /** 글자처럼 → 다른 배치(본문 문단의 그림만): 조각을 지우고 그 문단 다음에 그림 블록(= 문단처럼)으로 만든 뒤, 떠 있는 배치면 블록 → 개체 흐름을 그대로 탄다 */
  function runToPlace(at, how) {
    if (how === "char") return;
    const i = blocks().findIndex((b) => b.id === at.id), p = blocks()[i], r = p && T.isText(p) ? T.imageAt(p.runs, at.off) : null; if (!r) return;
    const im = r.img, b = { id: rid("i"), type: "image", src: im.src, w: Math.max(10, Math.min(S.box.cw, Math.round(+im.w || 60))) };
    if (im.alt) b.alt = im.alt;
    if (how !== "inline" && +im.h > 0 && +im.w > 0) b.h = r1(im.h * b.w / im.w);  // 떠 있는 그림으로 갈 때 - 그림이 아직 안 떴어도 imageToObject 가 잰 높이가 맞게(블록은 곧 개체로 바뀐다)
    snapshot("format");
    const nb = [...blocks().slice(0, i), { ...p, runs: T.remove(p.runs, at.off, at.off + 1) }, b, ...blocks().slice(i + 1)];
    if (!nb[i + 2] || !T.isText(nb[i + 2])) nb.splice(i + 2, 0, newPara());  // 그림 뒤에 칠 자리
    S.deck.blocks = nb; cur = ed; ed.refresh(); afterChange(true);
    if (how === "inline") { S.pick = b.id; markPick(); return; }
    imageToObject(b.id, how);  // 그림이 그려진 자리·크기를 재서 떠 있는 그림으로(위아래 · 옆으로 흐름 · 글 앞 · 글 뒤)
  }
  /** 그림·나누기 같은 블록을 바꾼다 - fn(블록 사본) → 새 블록(null 이면 지운다) */
  function changeBlock(id, fn) {
    const i = blocks().findIndex((b) => b.id === id); if (i < 0) return;
    snapshot("format");
    const next = fn({ ...blocks()[i] });
    S.deck.blocks = next ? blocks().map((b, k) => (k === i ? next : b)) : blocks().filter((_, k) => k !== i);
    if (!S.deck.blocks.some(T.isText)) S.deck.blocks.push(newPara());
    S.pick = next ? id : null; ed.refresh(); afterChange(); markPick();
  }
  function markPick() { for (const el of $$("#ed > .nt-obj")) el.classList.toggle("sel", el.dataset.id === S.pick); renderProps(); }
  function imageMenu(id, at) {
    const b = blockAt(id); if (!b) return;
    const width = (f) => changeBlock(id, (x) => ({ ...x, w: Math.max(10, Math.min(S.box.cw, Math.round(f(x.w || 60)))) }));
    const align = (a) => changeBlock(id, (x) => { const y = { ...x }; if (a === "center") delete y.align; else y.align = a; return y; });
    openMenu(at, [{ h: `그림 · 너비 ${Math.round(b.w || 0)}mm` },
      { label: "작게 (-20%)", act: () => width((w) => w * 0.8) }, { label: "크게 (+25%)", act: () => width((w) => w * 1.25) },
      { label: "본문 너비에 맞춤", act: () => width(() => S.box.cw) }, { label: "본문 너비의 절반", act: () => width(() => S.box.cw / 2) }, "-",
      { label: "왼쪽", on: b.align === "left", act: () => align("left") }, { label: "가운데", on: !b.align || b.align === "center", act: () => align("center") }, { label: "오른쪽", on: b.align === "right", act: () => align("right") }, "-",
      { label: "설명(캡션)", act: async () => { const t = await ask("그림 설명", b.caption || "", { title: "그림 설명" }); if (t === null) return; changeBlock(id, (x) => { const y = { ...x }; if (t.trim()) y.caption = t.trim(); else delete y.caption; return y; }); } },
      { label: "그림 지우기", key: "Del", act: () => changeBlock(id, () => null) }]);
  }

  // ---------------------------------------------------------------- 개체(도형·글 상자, PG-103) - 본문 문단에 매이고(anchor) 그 문단이 놓인 쪽(rel page) 또는 그 문단(rel para) 기준 자리에 뜬다
  const objEls = new Map(); let geo = null;
  /** 맞춤 · 간격 같게(0.26.57 - 속성 패널 맞춤 줄 · 메뉴 '맞춤 ›' · 기능 찾기). 대상 = 고른 떠 있는 개체 가운데 선 · 문단 기준(rel para) 개체를 뺀 것.
   *  하나 = 그 개체가 있는 쪽의 본문 영역 기준 · 둘 이상 = 둘레 상자 기준(토글 '쪽에 맞춤'이면 첫 개체의 쪽 본문) · 실행 = bindObjects 가 채운다(종이 기준 상자 objPaperBox 를 쓴다) */
  const alignIds = (id) => { const sel = OBJ ? OBJ.selection() : []; const ids = id && !sel.includes(id) ? [id] : sel.length ? sel : id ? [id] : []; return ids.filter((x) => { const o = objAt(x); return o && !o.locked && !lined(o) && o.rel !== "para"; }); };
  const pageAlignOpt = (id) => ({ n: alignIds(id).length, frame: true, toFrame: NexaShape.alignTo("page"), toLabel: "쪽에 맞춤", ed: "page", run: (how) => alignObjs(how, id) });
  let alignObjs = () => false;  // geo = 쪽 나눔이 정한 치수 {mm, H, G, gap}
  const objs = () => (Array.isArray(S.deck.objects) ? S.deck.objects : (S.deck.objects = []));
  const objAt = (id) => objs().find((o) => o.id === id);
  /** 잠긴 개체(locked: true - 슬라이드 el.locked 와 같은 필드 · 0.26.58)인가 · 막았을 때 알림 */
  const objLocked = (id) => !!(objAt(id) || {}).locked, LOCK_SAY = "잠긴 개체입니다 - 잠금을 풀어야 고칠 수 있습니다";
  /** 잠금 켜고 끄기 - 고른 것 모두(주 개체 id 가 고른 것 안이면) · on 이 없으면 주 개체의 반대 · 실행 취소 한 단계 */
  function objLock(id, on) {
    const sel = OBJ ? OBJ.selection() : [], ids = sel.length > 1 && sel.includes(id) ? sel : [id];
    if (!objAt(id)) return;
    const v = on === undefined ? !ids.every(objLocked) : !!on;  // 모두 잠겼으면 풀고 아니면 잠근다
    changeObjs(ids, (x) => { const y = { ...x }; if (v) y.locked = true; else delete y.locked; return y; }, "lock");
    toast(v ? "잠갔습니다 - 옮기기·크기·지우기를 막습니다" : "잠금을 풀었습니다");
    renderProps(true);
  }
  const lined = (o) => o.shape === "line" || o.shape === "arrow";
  /** 끝점을 끈 결과(rect {w, h, flip, swap})를 선 개체에 - 기울기 뒤집힘(flip)과, 두 끝이 바뀌었으면 화살 머리도 따라 옮긴다 */
  function lineAfter(o, r) {
    const n = { ...o, w: r.w, h: r.h }; if (r.flip) n.flip = true; else delete n.flip;
    if (r.swap && o.shape === "arrow") { const hd = NexaObjects.headSwap(o.head); if (hd === "end") delete n.head; else n.head = hd; }
    return r.swap ? NexaShape.swapEnds(n) : n;  // 화살촉 종류 · 크기도 끝을 따라(0.26.62 - 시트 lineAfter 와 같다)
  }
  const r1 = (v) => Math.round(v * 10) / 10;
  // 본문의 배치 너비(px · 소수까지) - offsetWidth 는 정수로 반올림돼 배율이 0.07% 쯤 틀어진다. 쪽 나눔(page-flow.js layoutW)과 같은 값을 써야 쪽 높이 · 개체 자리 환산이 서로 맞는다(PG-188)
  const edW = (h) => { const cs = getComputedStyle(h), f = (v) => parseFloat(v) || 0; let w = parseFloat(cs.width); if (!(w > 0)) return h.offsetWidth; if (cs.boxSizing !== "border-box") w += f(cs.paddingLeft) + f(cs.paddingRight) + f(cs.borderLeftWidth) + f(cs.borderRightWidth); return Math.abs(w - h.offsetWidth) <= 1 ? w : h.offsetWidth; };
  const edScale = () => { const h = $("#ed"); return h.getBoundingClientRect().width / edW(h) || 1; };
  const blockElOf = (id) => [...$("#ed").children].find((e) => e.dataset.id === id);
  /** 본문 블록 요소의 위(본문 맨 위 기준 px)와 놓인 쪽(0부터) */
  function elPos(el) { const y = (el.getBoundingClientRect().top - $("#ed").getBoundingClientRect().top) / edScale(); return { y, page: Math.max(0, Math.floor((y + 1) / (geo.H + geo.G))) }; }
  function objEl(o) {
    const el = P.objectEl(S.deck, o, { ...ctx, noText: true }); el._obj = o;
    if (el.dataset.link) el.title = NexaShape.linkTip(el.dataset.link);  // 개체 링크(0.26.61) - Ctrl+클릭으로 연다(그냥 누르면 고르기)
    const body = el.querySelector(".pg-obj-body");
    if (body) {  // 안의 글 - 표 칸처럼 편집기를 붙이고 개체를 그 자리에서 고친다(개체 객체가 그대로라 다시 그리지 않아 초점이 남는다)
      if (!o.blocks.length) o.blocks = [newPara()];
      const ce = T.mount(body, {
        get: () => o.blocks, set: (bs, why) => { snapshot(why); o.blocks = bs.length ? bs : [newPara()]; afterChange(); }, newId: () => rid("p"),
        decorate: (x, b) => P.decorate(x, b, S.deck, ctx, P.markers(o.blocks)[b.id]), renderBlock: (b) => P.blockEl(S.deck, b, ctx),
        color: ctx.color, font: ctx.font, asset: ctx.asset, onSelect: () => { cur = ce; S.boxId = o.id; updTools(); }, undo, redo, richCopy,
      });
      el._ce = ce;  // 되돌린 뒤 이 글상자에 초점을 돌려줄 때 찾는다(histFocus)
      if (o.locked) body.setAttribute("contenteditable", "false");  // 잠긴 글 상자 - 글을 고치지 않는다(슬라이드 startEdit 이 잠긴 요소를 막는 것과 같다)
      body.addEventListener("focus", () => { cur = ce; S.boxId = o.id; });  // S.boxId = 글을 치는 글상자의 개체 id(S.box 는 본문 상자 치수 - 다른 것)
      body.addEventListener("keydown", (e) => { if ((e.ctrlKey || e.metaKey) && !e.shiftKey && !e.altKey && e.key.toLowerCase() === "s") { e.preventDefault(); save(); } });
    }
    // 손잡이 - 선 · 화살표는 양 끝(p1 = 시작 · p2 = 끝 - 끌어서 길이 · 기울기 · 방향), 그 밖은 8방향. .pg-obj-h = 끝 손잡이(전의 se 자리)
    for (const k of lined(o) ? ["p1", "p2"] : NexaObjects.HANDLES) { const h = document.createElement("i"); h.className = "nx-h" + (k === "se" || k === "p2" ? " pg-obj-h" : ""); h.dataset.nxh = k; h.title = k[0] === "p" ? "끌어서 끝점 옮기기(Shift = 15° 단위)" : "크기"; el.appendChild(h); }
    if (lined(o)) el.classList.toggle("nx-flip", !!o.flip);
    if (!lined(o)) { const t = document.createElement("i"); t.className = "pg-rot"; t.title = "끌어서 회전(Shift = 15° 단위)"; el.appendChild(t); }  // 회전 손잡이(선·화살표는 기울기를 크기로 정한다)
    return el;
  }
  /** 앞 문단의 옆으로 흐름 그림 자리가 이 문단까지 내려와 겹치면 쌓지 않고 줄마다 넓은 쪽만 비키게 고친다(PG-196 · page-render.js floatStack).
   *  배치 뒤 잰 값(문단 내용 위 끝 · 왼쪽 · 오른쪽 끝)으로 셈해 --pg-fw · --pg-fh · --pg-fy · --pg-fc 를 덮어쓴다(applyFloat 가 floatOf 로 적은 값 위에 - 겹침이 없으면 그 값 그대로).
   *  고치면 배치가 바뀌어 다시 재므로 바뀐 횟수를 세어 연달아 두 번 넘게는 쪽 나눔을 다시 부르지 않는다(진동 막기) → 쪽 나눔을 다시 할까 */
  let stackRuns = 0;
  function stackFloats() {
    if (!geo) return false;
    const els = $$("#ed > .pg-p[data-fl]"); if (!els.length) { stackRuns = 0; return false; }  // 하나뿐이어도 돈다 - 앞서 고친 값(clear 등)이 남아 있으면 floatOf 값으로 되돌린다
    const sc = edScale(), M = geo.mm, er = $("#ed").getBoundingClientRect(), items = [];
    for (const el of els) {
      const f = P.floatOf(S.deck, el.dataset.id); if (!f) continue;
      const r = el.getBoundingClientRect(), cs = getComputedStyle(el), px = (v) => parseFloat(v) || 0, lead = el.classList.contains("pg-li") && f.side === "left" ? P.LIST_INDENT : 0;
      items.push({ el, side: f.side, w: f.w + lead, h: f.h, y: f.y, top: ((r.top - er.top) / sc + px(cs.borderTopWidth) + px(cs.paddingTop)) / M,
        L: ((r.left - er.left) / sc + px(cs.paddingLeft)) / M, R: ((r.right - er.left) / sc - px(cs.paddingRight)) / M });
    }
    let changed = false;
    P.floatStack(items).forEach((o, k) => {
      const st = items[k].el.style, want = { "--pg-fw": o.w + "mm", "--pg-fh": o.h + "mm", "--pg-fy": o.y + "mm", "--pg-fc": o.clear };
      for (const [n, v] of Object.entries(want)) if (st.getPropertyValue(n) !== v) { if (v) st.setProperty(n, v); else st.removeProperty(n); changed = true; }
    });
    stackRuns = changed ? stackRuns + 1 : 0;
    return changed && stackRuns <= 2;
  }
  /** 개체를 제자리에 놓는다 - 쪽 나눔이 끝날 때마다(매인 문단이 다른 쪽으로 가면 따라간다). 개체 객체가 바뀐 것만 다시 만든다 */
  function drawObjects() {
    { let moved = false; for (const el of $$("#ed > .pg-p")) { if (P.applyReserve(el, P.reserveOf(S.deck, el.dataset.id))) moved = true; if (P.applyFloat(el, P.floatOf(S.deck, el.dataset.id), el.classList.contains("pg-li"))) moved = true; } if (stackFloats()) moved = true; if (moved) pageLines(); }  // '위아래' 그림이 차지할 자리(바뀌면 쪽 나눔을 다시)
    if (!geo) return;
    const box = S.box, keep = new Set(), sheet = box.h * geo.mm + geo.gap;
    for (const o of objs()) {
      const a = blockElOf(o.anchor); if (!a) continue;
      const pos = elPos(a); let el = objEls.get(o.id);
      if (!el || el._obj !== o) { if (el) { el.remove(); if (el._ce && el._ce.destroy) el._ce.destroy(); } el = objEl(o); objEls.set(o.id, el); }
      const layer = $(o.z === "behind" ? "#objsBack" : "#objs"); if (el.parentNode !== layer) layer.appendChild(el);
      el.style.left = (o.rel === "para" ? box.l + o.x : o.x) * geo.mm + "px";
      // '위아래' 그림은 문단 위의 빈 자리에 꼭 맞아야 한다 - 문단 요소의 실제 자리(개체 층 기준)에서 잰다(#ed 는 첫 문단의 위 여백만큼 내려와 있어 box.t 로 셈하면 그만큼 어긋난다)
      const exact = o.type === "image" && (o.wrap === "topbottom" || o.wrap === "square") && o.rel === "para";
      if (exact && o.wrap === "square") {  // 옆으로 흐름 - 문단의 왼쪽/오른쪽 끝에 붙인다(가로 자리는 side 가 정한다 · 글이 비켜 가는 자리와 같게)
        const ar = a.getBoundingClientRect(), lr = $("#objs").getBoundingClientRect(), sc = edScale(), cs = getComputedStyle(a);
        const l0 = (ar.left - lr.left) / sc + parseFloat(cs.paddingLeft || 0), r0 = (ar.right - lr.left) / sc - parseFloat(cs.paddingRight || 0);
        const fx = P.floatX(o) * geo.mm;  // 돌린 그림 - Word 처럼 둘러싸기 상자(wrapBox)가 단 끝에 붙게 안쪽으로(page-render.js floatX)
        el.style.left = (o.side === "right" ? r0 - o.w * geo.mm - fx : l0 + fx) + "px";
      }
      // floatY = 돌린 그림의 둘러싸기 상자가 매인 문단 위로 넘치지 않게 내린 길이(page-render.js floatY · 저장 값 불변 · 돌리지 않은 그림은 0)
      el.style.top = (exact ? (a.getBoundingClientRect().top - $("#objs").getBoundingClientRect().top) / edScale() + (Math.max(0, o.y) + P.floatY(o)) * geo.mm
        : o.rel === "para" ? box.t * geo.mm + pos.y + o.y * geo.mm : pos.page * sheet + o.y * geo.mm) + "px";
      el._page = pos.page; keep.add(o.id);
    }
    for (const [id, el] of [...objEls]) if (!keep.has(id)) { el.remove(); if (el._ce && el._ce.destroy) el._ce.destroy(); objEls.delete(id); }
    // 겹침 순서 = 목록 순서(뒤에 있는 것이 위) - 이미 붙어 있는 요소는 위에서 다시 붙이지 않으므로, 순서가 어긋난 레이어만 목록대로 다시 놓는다
    //   (전에는 '앞으로 · 뒤로'가 목록만 바꾸고 화면은 그대로였다 - 저장 · 내보내기와 어긋남)
    for (const sel of ["#objs", "#objsBack"]) {
      const layer = $(sel); if (!layer) continue;
      const want = objs().map((o) => objEls.get(o.id)).filter((el) => el && el.parentNode === layer), set = new Set(want), now = [...layer.children].filter((c) => set.has(c));
      if (want.length < 2 || want.every((el, k) => el === now[k])) continue;
      const mark = document.createComment(""); layer.insertBefore(mark, now[0]); for (const el of want) layer.insertBefore(el, mark); mark.remove();
    }
    if (OBJ) { const live = OBJ.selection().filter((id) => objAt(id)); if (live.length !== OBJ.selection().length) OBJ.select(live); else OBJ.refresh(); }
  }
  /** 인쇄 직전 - 확대를 풀고 쪽 나눔을 다시 잡은 뒤(끼운 빈 자리가 인쇄의 강제 쪽 나눔이 된다) 개체를 매인 문단 안으로 옮긴다.
   *  인쇄에서는 쪽이 종이 장으로 나뉘어 화면의 자리(종이 기준 px)를 쓸 수 없다 - 문단 기준 자리로 바꿔 그 문단을 따라 찍히게 한다 */
  /** 인쇄(PG-110 2단계: 다단 문서 · 3단계: 모든 문서) - 화면 배치를 **쪽마다 그대로** 찍는다.
   *  다단은 블록을 위로 끌어올리거나(음수 여백) 꼬리 줄을 보이는 곳만 옮겨(.pg-colpart) 그리는데, 브라우저의 인쇄 쪽 나눔은 이것을 따라가지 못한다.
   *  그래서 종이(#paper)를 쪽 수만큼 복제해 쪽 크기 상자(.pg-printpage - 넘치는 것은 자른다)에 넣고 그 쪽의 세로 구간이 보이게 올린다.
   *  머리말·꼬리말·쪽 번호·쪽 아래 각주·개체가 화면 그대로 나온다(사본은 인쇄 동안만 있고 편집하지 않는다). @page 는 여백 0 */
  function printSheets() {
    const paper = $("#paper"), n = S.pages || 1, box = S.box, gap = flow.gap, host = document.createElement("div"), MM = 96 / 25.4, H = box.h * MM, step = H + gap;
    host.id = "printPages";
    const sheet = () => { const pg = document.createElement("div"); pg.className = "pg-printpage"; pg.style.width = box.w + "mm"; pg.style.height = `calc(${box.h}mm - 1px)`; return pg; };  // 1px 덜 - 반올림으로 빈 쪽이 하나 더 나오지 않게
    // 본 - 종이를 한 번만 통째로 복제해 다듬고 잰다. 쪽 사본은 본에서 **그 쪽에 보이는 것만** 다시 복제한다(쪽마다 문서 전체를 복제하면 긴 문서에서 쪽 수의 제곱으로 는다)
    const m = paper.cloneNode(true); m.classList.add("pg-paperclone"); m.style.zoom = 1;
    for (const x of m.querySelectorAll("#sheets, #fnMeasure, .nx-h, .pg-obj-h, .pg-rot")) x.remove();
    for (const x of m.querySelectorAll("[contenteditable]")) x.removeAttribute("contenteditable");
    for (const x of m.querySelectorAll(".sel, .nx-sel, .req-on, [data-live]")) { x.classList.remove("sel", "nx-sel", "req-on"); x.removeAttribute("data-live"); x.style.boxShadow = ""; }
    const mp = sheet(); mp.appendChild(m); host.appendChild(mp);
    host.style.cssText = "display:block;position:absolute;left:0;top:0;visibility:hidden";  // 재는 동안만 - 화면 매체에서도 본이 배치되게
    $("#scroll").appendChild(host);  // 원래 종이 뒤 - id 로 찾는 코드는 원래 요소를 먼저 찾는다
    const st = document.getElementById("pg-print"); if (st) { st._screen = st.textContent; st.textContent = `@page { size: ${box.w}mm ${box.h}mm; margin: 0; }`; }
    document.body.classList.add("print-sheets");  // 재기 전에 - 인쇄 매체에서 1단용 규칙(밀린 블록의 여백 0 등)이 본에 걸리지 않게
    const top0 = m.getBoundingClientRect().top;
    /** 보이는 세로 범위(종이 위 끝 기준) - 다른 단으로 옮겨 그린 꼬리 줄(.pg-colpart)까지. 배치되지 않은 것은 null */
    const ext = (el, deep) => {
      if (!el.getClientRects().length) return null;
      const r = el.getBoundingClientRect(); let a = r.top, b = r.bottom;
      if (deep) for (const q of el.querySelectorAll(".pg-colpart, .pg-colrow")) { const t = q.getBoundingClientRect(); a = Math.min(a, t.top); b = Math.max(b, t.bottom); }
      return [a - top0, b - top0];
    };
    const med = [...m.children].find((x) => x.id === "ed"), kids = med ? [...med.children] : [], ex = kids.map((x) => ext(x, true));
    const edTop = med ? med.getBoundingClientRect().top - top0 + med.clientTop + (parseFloat(getComputedStyle(med).paddingTop) || 0) : 0;
    // 다른 층(가림·각주·개체) - 절대 배치된 것만 쪽으로 거른다(크기가 0 인 것은 안에 넘치는 것이 있을 수 있어 그대로 둔다)
    const layers = [...m.children].filter((x) => x !== med).map((L) => ({ L, items: [...L.children].map((ch) => { const e = ext(ch, false); return { ch, e: e && e[1] > e[0] && getComputedStyle(ch).position === "absolute" ? e : null }; }) }));
    for (let k = 0; k < n; k++) {
      const a = k * step - 2, b = k * step + H + 2, pg = sheet(), c = m.cloneNode(false); c.style.marginTop = `calc(-${k} * (${box.h}mm + ${gap}px))`;
      for (const L of m.children) {
        if (L === med) {
          const e = med.cloneNode(false); let i = -1, j = -1;
          for (let x = 0; x < kids.length; x++) if (ex[x] && ex[x][1] > a && ex[x][0] < b) { if (i < 0) i = x; j = x; }  // 문서 순서로 처음 ~ 마지막(사이의 것은 다른 단·빈 자리라도 그대로 - 배치가 이어진다)
          if (i > 0) {  // 앞의 블록들 대신 빈 자리 하나 - 남긴 첫 블록의 테두리 위 끝이 본과 같은 자리에 오게(위 여백은 그 블록의 것만 남는다 - 음수 포함)
            const sp = document.createElement("div"), h = kids[i].getBoundingClientRect().top - top0 - edTop - (parseFloat(getComputedStyle(kids[i]).marginTop) || 0);
            sp.className = "pg-printskip"; sp.style.cssText = h > 0 ? `height:${h}px` : "height:0;padding-top:0.01px"; e.appendChild(sp);
          }
          for (let x = Math.max(i, 0); x <= j; x++) e.appendChild(kids[x].cloneNode(true));
          c.appendChild(e); continue;
        }
        const it = layers.find((y) => y.L === L), d = L.cloneNode(false);
        for (const y of it.items) if (!y.e || (y.e[1] > a && y.e[0] < b)) d.appendChild(y.ch.cloneNode(true));
        c.appendChild(d);
      }
      pg.appendChild(c); host.appendChild(pg);
    }
    mp.remove(); host.style.cssText = "";
  }
  function enterPrint() {
    if (S.printing || !flow) return;
    S.printBack = false;  // 매체가 돌아오기 전에 다시 인쇄 - 기다리던 재기는 이번 인쇄가 끝난 뒤에 다시 잡힌다
    $("#paper").style.zoom = 1; if (!(window.matchMedia && window.matchMedia("print").matches)) flow.rerun();  /* 이미 인쇄 배치면(종이 너비가 다르다) 다시 재지 않는다 */
    // 모든 문서를 쪽 사본으로 찍는다(PG-110 3단계) - 화면 배치 그대로라 쪽 아래 각주·개체·다단이 화면과 같은 쪽에 나온다.
    //   1단 문서로 잰 결과(문단만 · 각주 · 쪽을 넘는 표 · 쪽 나누기 · 글 상자): 쪽 사본은 다섯 모두 PDF 쪽별 글 = 화면, 아래의 예전 방식은 각주가 문서 끝으로 가고 글 상자가 제 쪽에 나오지 않았다.
    //   쪽 사본을 만들다 실패하면(예상 밖의 구조) 걷고 아래의 예전 방식으로 찍는다 - 인쇄가 아예 안 되는 일은 없게
    try { printSheets(); S.printing = true; return; }
    catch (e) {
      console.warn("쪽 사본 인쇄 실패 - 예전 방식으로 찍는다", e);
      document.body.classList.remove("print-sheets"); const h = $("#printPages"); if (h) h.remove();
      const st = document.getElementById("pg-print"); if (st && st._screen !== undefined) { st.textContent = st._screen; st._screen = undefined; }
    }
    if (geo) for (const o of objs()) {
      const el = objEls.get(o.id), a = blockElOf(o.anchor); if (!el || !a) continue;
      const pos = elPos(a), inPage = pos.y - pos.page * (geo.H + geo.G), box = S.box;
      el.style.left = (o.rel === "para" ? o.x : o.x - box.l) * geo.mm - a.offsetLeft + "px";
      el.style.top = (o.rel === "para" ? o.y * geo.mm : (o.y - box.t) * geo.mm - inPage) + "px";
      el.style.zIndex = o.z === "behind" ? "-1" : "2"; el.classList.remove("sel"); a.appendChild(el);
    }
    const refs = $$("#ed [data-fn]").filter((sp) => !sp.closest(".pg-headrep"));
    if (refs.length) {  // 브라우저 인쇄에서는 쪽 아래 각주를 놓을 수 없어 문서 끝에 모아 찍는다(쪽 아래 각주는 Word 로 내보낸 문서에서)
      const d = document.createElement("div"); d.className = "pg-printnotes"; d.contentEditable = "false";  // 미주 묶음(.pg-endnotes)과 다른 이름 - 걷을 때 미주 묶음을 지우지 않게
      for (const sp of refs) { const n = document.createElement("div"); n.className = "pg-fnote"; const s = document.createElement("sup"); s.textContent = sp.dataset.fnn || ""; n.append(s, sp.dataset.fn); d.appendChild(n); }
      $("#ed").appendChild(d);
    }
    S.printing = true;
  }
  /** 쪽 하나를 그림으로 찍는 모드(?print=1&shot=<쪽 0부터> - 서버 /api/clip-png 의 헤드리스 Chrome 이 찍는다 · 미리보기 '이미지로 복사').
   *  인쇄와 같은 쪽 사본(printSheets)을 만든 뒤 그 쪽만 화면 왼쪽 위(0, 0)에 흰 바탕으로 덮어 보인다(화면 매체 - 편집 UI 는 그 아래에 가려진다).
   *  그림이 늦게 뜨면 쪽 나눔이 달라지므로 본문 그림을 기다린 뒤(최대 3초) 사본을 만든다. 다 되면 body.dataset.ready = "1"(쪽 번호가 범위 밖이면 "range" - 빈 그림) */
  async function printShot(k) {
    const imgs = $$("#paper img").filter((im) => !im.complete);
    if (imgs.length) await Promise.race([Promise.all(imgs.map((im) => new Promise((r) => { im.addEventListener("load", r, { once: true }); im.addEventListener("error", r, { once: true }); }))), new Promise((r) => setTimeout(r, 3000))]);
    enterPrint();
    const pages = $$("#printPages > .pg-printpage");
    if (!document.body.classList.contains("print-sheets") || !pages.length) throw new Error("쪽 사본을 만들지 못했습니다");
    pages.forEach((pg, x) => pg.classList.toggle("pg-shoton", x === k));
    document.body.classList.add("pg-shot");
    if (Number.isInteger(k) && k >= 0 && k < pages.length) { document.body.dataset.ready = "1"; return; }
    shotBlank(`${k + 1}쪽이 없습니다(전체 ${pages.length}쪽)`, "range", pages.length); document.body.dataset.ready = "range";
  }
  /** 쪽 그림을 찍지 못할 때(사본 실패 · 쪽 번호가 범위 밖) - 편집 화면이 찍히지 않게 화면 전체를 흰 판으로 덮고 가운데에 까닭 한 줄만.
   *  왼쪽 위에는 서버가 읽는 표식(shotMark)을 남긴다 - 서버가 흰 그림 대신 422 + 까닭으로 답한다(표식을 못 읽는 옛 서버에는 흰 판이 안전판) */
  function shotBlank(why, kind, total) {
    const d = document.createElement("div"); d.id = "shotMsg";
    d.style.cssText = "position:fixed;inset:0;z-index:2147483647;background:#fff;display:flex;align-items:center;justify-content:center;font:14px sans-serif;color:#888";
    d.textContent = why; document.body.appendChild(d);
    shotMark(kind || "err", total || 0);
  }
  /** 찍기 실패 표식 - 화면 왼쪽 위 CSS 1px 칸 셋(표식 · 종류 · 전체 쪽 수). 읽는 쪽 = studio/shotmark.py(색 약속이 거기 있다 · slide.html 에 같은 것) */
  function shotMark(kind, total) {
    const t = Math.max(0, Math.min(4095, total | 0)), px = [[78, 88, 83], [kind === "range" ? 40 : 120, 165, 90], [(t >> 6) * 4 + 2, (t & 63) * 4 + 2, 128]];
    const m = document.createElement("div"); m.id = "shotMark";
    m.style.cssText = "position:fixed;left:0;top:0;width:3px;height:1px;z-index:2147483647;display:flex;pointer-events:none;zoom:1";
    for (const c of px) { const s = document.createElement("span"); s.style.cssText = `display:block;flex:none;width:1px;height:1px;background:rgb(${c.join(",")})`; m.appendChild(s); }
    document.body.appendChild(m);
  }
  function leavePrint() {
    if (!S.printing) return; S.printing = false;
    if (document.body.classList.contains("print-sheets")) {  // 쪽 사본을 걷고 @page 를 되돌린다
      document.body.classList.remove("print-sheets"); const h = $("#printPages"); if (h) h.remove();
      const st = document.getElementById("pg-print"); if (st && st._screen !== undefined) { st.textContent = st._screen; st._screen = undefined; }
      applyZoom(S.zoom || "1"); rerunOnScreen(); return;
    }
    for (const [, el] of objEls) { el.style.zIndex = ""; el.remove(); }
    for (const d of $$("#ed > .pg-printnotes")) d.remove();
    applyZoom(S.zoom || "1"); rerunOnScreen();
  }
  /** 인쇄가 끝난 뒤 쪽 나눔을 다시 잰다 - 아직 인쇄 매체면(afterprint 가 매체 복귀보다 먼저 올 수 있다) 인쇄용 너비로 재게 되므로 화면 매체로 돌아온 뒤에 */
  function rerunOnScreen() {
    const mq = window.matchMedia ? window.matchMedia("print") : null;
    if (!mq || !mq.matches) { flow.rerun(); return; }
    S.printBack = true;  // 그때까지는 예약된 재기도 쉰다(배율 되돌리기 등이 예약한 것이 인쇄용 너비로 돌지 않게 - flow 의 off)
    const back = () => { if (mq.matches) return; mq.removeEventListener("change", back); S.printBack = false; if (!S.printing) flow.rerun(); };
    mq.addEventListener("change", back);
  }
  /** 개체 고르기 - 고르기·끌기·크기·화살표·지우기·복제는 공용 모듈(nexa-objects.js - 세 편집기가 같은 기준)이 맡는다 */
  let OBJ = null;
  function pickObj(id) { if (OBJ) OBJ.select(id ? [id] : []); else S.obj = id || null; }
  /** 개체 여럿을 한 번에 고친다(실행 취소 한 단계) - fn(개체 사본) → 새 개체 | null(지움) */
  function changeObjs(ids, fn, why) {
    if (why !== "lock") { const all = ids.length; ids = ids.filter((id) => !objLocked(id)); if (!ids.length) { if (all) toast(LOCK_SAY); return; } }  // 잠긴 개체는 고치지 않는다(0.26.58 - 잠금 토글만 why "lock")
    snapshot(why === "lock" ? "format" : why || "format");
    S.deck.objects = objs().map((o) => (ids.includes(o.id) ? fn({ ...o }) : o)).filter(Boolean);
    drawObjects(); afterChange(true);
  }
  /** 끌어 옮긴 자리 → 개체(쪽 기준 개체가 다른 쪽으로 가면 그 쪽의 첫 문단에 다시 맨다) */
  function movedObj(o, x, y) {
    const el = objEls.get(o.id);
    if (o.rel === "para" || !el || !geo) return { ...o, x: r1(x), y: r1(y) };
    const sheet = S.box.h * geo.mm + geo.gap, top = el._page * sheet + y * geo.mm;
    const k = Math.max(0, Math.min((S.pages || 1) - 1, Math.floor((top + 1) / sheet)));
    let anchor = o.anchor, page = el._page;
    if (k !== el._page) { const on = [...$("#ed").children].find((e) => e.classList.contains("nt-p") && elPos(e).page === k); if (on) { anchor = on.dataset.id; page = k; } }
    return { ...o, anchor, x: r1(x), y: r1((top - page * sheet) / geo.mm) };
  }
  function changeObj(id, fn, why) {
    if (why !== "lock" && objLocked(id)) { toast(LOCK_SAY); return; }  // 잠긴 개체 - 메뉴 · 패널 · 회전 · 맞춤 어느 길로 와도 고치지 않는다(0.26.58)
    snapshot(why === "lock" ? "format" : why || "format");
    S.deck.objects = objs().map((o) => (o.id === id ? fn({ ...o }) : o)).filter(Boolean);
    if (!objAt(id)) S.obj = null;
    drawObjects(); afterChange(true);
  }
  /** 문단이 지워지면(합치기·지우기) 거기 매인 개체를 그 자리의 문단(없으면 앞 문단)에 다시 맨다 */
  function reanchor(old, next) {
    const ok = new Set(next.filter((b) => b.type === "p").map((b) => b.id));
    for (const o of objs()) {
      if (ok.has(o.anchor)) continue;
      let j = Math.max(0, Math.min(old.findIndex((b) => b.id === o.anchor), next.length - 1));
      while (j >= 0 && !(next[j] && next[j].type === "p")) j--;
      if (j < 0) j = next.findIndex((b) => b.type === "p");
      if (j >= 0) o.anchor = next[j].id;
    }
  }
  /** [단] 메뉴 - 지금 커서가 있는 구역의 단 수를 보이고, 여기서부터 단 수 바꾸기(구역 나누기)·단 나누기를 넣는다. 문서 전체의 단 수는 [쪽 설정] */
  function colsMenu(at) {
    const s = ed.selection(), i = s ? blocks().findIndex((b) => b.id === s.f.id) : -1;
    let now = ((S.deck.page || {}).columns || {}).count || 1, src = -1, line = !!((S.deck.page || {}).columns || {}).line, curC = (S.deck.page || {}).columns || { count: now };  // src = 지금 구역을 시작한 구역 나누기 블록(-1 = 문서의 쪽 설정)
    for (let k = 0; k <= i; k++) { const b = blocks()[k]; if (b.type === "break" && b.kind === "section") { now = (b.columns || {}).count || 1; line = !!(b.columns || {}).line; src = k; curC = b.columns || { count: now }; } }
    const setColW = (w) => {  // 지금 구역의 단 너비 비율(null = 같게)
      snapshot("format");
      if (src >= 0) S.deck.blocks = blocks().map((b, k) => (k === src ? { ...b, columns: withColW(b.columns || { count: now }, w) } : b));
      else S.deck.page = { ...(S.deck.page || {}), columns: withColW((S.deck.page || {}).columns || { count: now }, w) };
      layout(); ed.refresh(); afterChange(true);
    };
    const curW = colWLabel(curC), askColW = async () => {
      const t = await ask(`단 너비 비율 - ${now}개를 쉼표로(모두 같으면 같은 너비)`, (P.colRatio(curC) || Array(now).fill(1)).join(", "), { title: "단 너비" }); if (t === null) return;
      const w = parseColW(t, now); if (typeof w === "string") { toast(w); return; } setColW(w);
    };
    const toggleLine = () => {  // 지금 구역의 단 사이 구분선
      snapshot("format");
      if (src >= 0) S.deck.blocks = blocks().map((b, k) => (k === src ? { ...b, columns: { ...(b.columns || { count: now }), line: !line } } : b));
      else S.deck.page = { ...(S.deck.page || {}), columns: { ...((S.deck.page || {}).columns || { count: now }), line: !line } };
      layout(); ed.refresh(); afterChange(true);
    };
    openMenu(at, [{ h: `지금 구역 · ${now}단` }, ...[1, 2, 3, 4].map((n) => ({ label: `여기서부터 ${n}단`, on: n === now, disabled: n === now || i < 0, act: () => insertBreak("section", { count: n, gap: 8 }) })), "-",
      { label: "단 사이 구분선", on: line && now > 1, disabled: now < 2, act: toggleLine },
      ...(now > 1 ? [{ h: `단 너비${curW ? " · " + curW : " · 같게"}` }, { label: "같은 너비", on: !curW, disabled: !curW, act: () => setColW(null) },
        ...(COLW_PRESETS[now] || []).map((w) => ({ label: w.join(" : "), on: curW === w.join(":"), disabled: curW === w.join(":"), act: () => setColW(w) })),
        { label: "비율 직접 입력…", act: askColW }, "-"] : []),
      { label: "단 나누기(다음 단으로)", disabled: now < 2 || i < 0, act: () => insertBreak("column") }, { label: "문서 전체의 단 수…(쪽 설정)", act: pageSetup }]);
  }
  const SHAPES = NexaShape.kindList("page");  // 도형 종류 [[값, 이름], …] - 목록은 공용(nexa-shape.js KINDS · 시트와 같은 이름 · 순서)
  /** 도형 바꾸기 무리(속성 칸 '모양' - 공용 NexaShape.swapShape) - 닫힌 도형 3종 / 선 2종 / 괄호 4종(page_doc 검사 · objectSvg 가 넷 다 같은 키를 쓴다 - 채움은 그리지 않음 · 글 · 회전 · 그림자 허용).
   *  어느 무리도 글(blocks)을 갖는 종류와 못 갖는 종류(선)를 섞지 않아 글이 든 도형을 바꿔도 글은 남는다 */
  const SHAPE_GROUPS = NexaShape.kindGroups("page");
  // ---- 개체 클립보드의 공용 모형(nexa-clip.js) - 페이지 개체 ↔ 다른 화면(슬라이드 · 시트)
  const objPlain = (o) => (Array.isArray(o.blocks) ? o.blocks.map((b) => (b.runs || []).map((r) => r.t || "").join("")).join("\n") : o.type === "image" ? o.alt || "" : "");
  /** 문단 기준(rel para) 개체의 본문 위끝(#ed) 기준 y(mm · PG-177) - 화면에서 잰다(elPos · 줌 보정). 화면 자리 = 매인 문단의 y + o.y 와 같은 셈(drawObjects).
   *  쪽 기준 개체 · 잴 수 없을 때(화면 없음 · 쪽 계산 전 · 단위 검사)는 null */
  function objDocY(o) {
    if (!o || o.rel !== "para" || !geo) return null;
    try { const a = blockElOf(o.anchor); if (!a || !a.isConnected) return null; const y = elPos(a).y / geo.mm + (+o.y || 0); return isFinite(y) ? r1(y) : null; } catch (e) { return null; }
  }
  /** 본문 위끝 기준 y(mm)에 매일 블록(PG-177) - 그 y 를 넘지 않는 마지막 블록(위끝이 가장 아래인 것 · 다단이라 차례와 다를 수 있다) · 첫 블록보다 위면 첫 블록 · 문서 끝(마지막 블록 아래끝)을 넘으면
   *  마지막 블록에 매고 dy 는 그 블록 높이 안으로 줄인다 → { id, dy } | null(잴 수 없다 - 부르는 쪽이 전처럼 첫 블록에) */
  function anchorAtY(y) {
    if (!geo || typeof y !== "number" || !isFinite(y)) return null;
    let best = null, first = null, last = null;
    try {
      for (const b of blocks()) {
        const el = blockElOf(b.id); if (!el || !el.isConnected) continue;
        const top = elPos(el).y / geo.mm, x = { id: b.id, top, h: el.getBoundingClientRect().height / edScale() / geo.mm };
        if (!first) first = x;
        if (!last || top + x.h >= last.top + last.h) last = x;  // 문서 끝 = 아래끝이 가장 아래인 블록
        if (top <= y && (!best || top >= best.top)) best = x;
      }
    } catch (e) { return null; }
    if (!first) return null;
    if (y > last.top + last.h) return { id: last.id, dy: r1(Math.max(0, Math.min(y - last.top, last.h))) };  // 문서 끝을 넘음
    if (!best) return { id: first.id, dy: r1(y - first.top) };  // 첫 블록보다 위
    return { id: best.id, dy: r1(y - best.top) };
  }
  /** 개체 복사 - 개체 사본(공용 개체 클립보드의 data). 문단 기준 개체에는 본문 위끝 기준 y(_top - 모형이 아닌 붙일 때만 쓰는 값 · PG-177)를 덧붙인다 */
  function objCopy(ids) {
    return ids.map(objAt).filter(Boolean).map((o) => { const c = JSON.parse(JSON.stringify(o)), y = objDocY(o); if (y != null) c._top = y; return c; });
  }
  /** 개체 붙여넣기(같은 작업 공간 · moveIn 뒤의 다른 작업 공간) - 거듭 붙이면 2mm 씩 어긋나게 · 매인 문단이 없으면(다른 문서) 첫 블록에 맨다.
   *  문단 기준 개체는 복사 때 잰 본문 위끝 기준 y(_top)에 가장 가까운 블록에 매고 dy 를 다시 셈한다(PG-177 - 전에는 첫 블록에 문단 기준 좌표를 그대로 써 보이는 자리가 어긋났다). 잴 수 없으면 전처럼 */
  function objPaste(data, n) {
    const made = [], ids = new Set((S.deck.blocks || []).map((b) => b.id));
    snapshot("format");
    for (const o of data) {
      const c = JSON.parse(JSON.stringify(o)), y0 = c._top; delete c._top; delete c.locked;  // 사본은 잠기지 않는다(공용 pasteRec 이 NexaObjects.unlocked 로 이미 뗀다 · 이 화면 길도 복제 dupObjs · 슬라이드 dupEl 과 같은 규칙)
      c.id = rid("o"); c.x = r1((+o.x || 0) + 2 * n); c.y = r1((+o.y || 0) + 2 * n);
      if (c.anchor && !ids.has(c.anchor) && S.deck.blocks && S.deck.blocks[0]) {
        const at = c.rel === "para" ? anchorAtY(y0) : null;
        if (at) { c.anchor = at.id; c.y = r1(at.dy + 2 * n); } else c.anchor = S.deck.blocks[0].id;
      }
      for (const b of c.blocks || []) b.id = rid("p");
      if (Array.isArray(c.blocks)) c.blocks = cmtPaste(c.blocks);  // 글 상자의 댓글 표지 - 붙여넣기 규칙(복사 = 떼기 · 잘라 낸 것 = 옮기기)
      S.deck.objects = [...objs(), c]; made.push(c.id);
    }
    drawObjects(); afterChange(true); return made;
  }
  /** 다른 작업 공간에서 복사한 개체(사본)의 그림 주소 자리(NexaClip.moveIn 꼴 - F5) - 그림 개체의 src(못 가져오면 그 개체만 뺀다) · 글 상자 글 속 그림(못 가져오면 그 그림만 뺀다) */
  function objAssets(list) {
    const pics = [];
    for (const o of list || []) {
      if (!o || typeof o !== "object") continue;
      if (o.type === "image" && o.src) pics.push({ src: o.src, set: (v) => { o.src = v; }, drop: () => { const i = list.indexOf(o); if (i >= 0) list.splice(i, 1); } });
      if (Array.isArray(o.blocks)) for (const s of NexaRich.imageSrcs(o.blocks)) pics.push({ src: s, set: (v) => { NexaRich.mapImages(o.blocks, (x) => (x === s ? v : x)); }, drop: () => { NexaRich.mapImages(o.blocks, (x) => (x === s ? null : x)); } });
    }
    return { pics, links: [] };
  }
  /** 개체들 → 공용 모형(px · 자리는 화면에 놓인 대로 재어 묶음 상자 기준 - 개체마다 기준(쪽 · 문단)이 달라 좌표로는 못 견준다). 괄호 도형은 other */
  function objPortable(ids) {
    const k = (geo ? geo.mm : 3.78) * edScale(), MM = 96 / 25.4, out = [], col = (c) => { const v = typeof c === "string" && c ? ctx.color(c) : null; return v && /^#[0-9a-f]{6}/i.test(v) ? v.slice(0, 7) : null; };  // 색은 #RRGGBB 만 넘긴다(못 푼 토큰은 뺌)
    const absUrl = (src) => { try { return new URL(ctx.asset(src), location.href).href; } catch (e) { return ""; } };
    for (const id of ids) {
      const o = objAt(id), el = objEls.get(id); if (!o || !el) continue;
      const r = el.getBoundingClientRect(), w = (+o.w || 0) * MM, h = (+o.h || 0) * MM;  // 돌린 개체는 감싸는 상자가 커지므로 가운데로 잰다
      const rot = o.shape === "line" || o.shape === "arrow" ? 0 : NexaClip.rotNorm(o.rot);  // 회전(F6 - 선 · 화살표는 끝점으로)
      const base = { x: ((r.left + r.width / 2) / k) * MM - w / 2, y: ((r.top + r.height / 2) / k) * MM - h / 2, w, h, ...(rot ? { rot } : {}) };
      if (o.type === "image") out.push({ kind: "image", ...base, src: o.src, url: absUrl(o.src), ...(o.crop ? { crop: o.crop } : {}), ...(typeof o.opacity === "number" ? { opacity: o.opacity } : {}), ...(o.alt ? { alt: o.alt } : {}), ...NexaShape.fxPortable(o, "image") });  // 톤 · 효과(0.26.63)
      else if (["rect", "round", "ellipse", "line", "arrow"].includes(o.shape)) {
        const t = objPlain(o), f = col(o.fill);
        out.push({ kind: "shape", ...base, shape: o.shape, ...(f ? { fill: f } : {}), line: o.line === null ? null : { c: col(o.line && o.line.c) || "#333333", w: o.line && typeof o.line.w === "number" ? o.line.w : 1, ...(o.line && o.line.dash ? { dash: o.line.dash } : {}) },
          ...(o.flip ? { flip: true } : {}), ...(o.head ? { head: o.head } : {}), ...NexaShape.endsOf(o), ...(t ? { text: t, ...objTextFmt(o, col) } : {}), ...NexaShape.fxPortable(o, "shape") });  // 도형 효과(0.26.63 - 선은 fxPortable 이 거른다)
      } else out.push({ kind: "other", ...base, label: o.shape || o.type });
    }
    const b = NexaClip.bounds(out); return out.map((it) => ({ ...it, x: it.x - b.x, y: it.y - b.y }));
  }
  /** 개체 글의 서식 → 공용 모형 글 필드(F6): rich = 블록 사본(받는 슬라이드가 slideText 로 슬라이드 글 표기로) · 글 전체가 한 값인 것만 요소 단위로 - size(pt) · bold · color(#RRGGBB) · align.
   *  rich 를 모르는 쪽(시트 · PowerPoint 고유 형식 · 옛 판)도 요소 단위 값은 쓴다 */
  function objTextFmt(o, col) {
    const bs = Array.isArray(o.blocks) ? o.blocks : []; if (!bs.length) return {};
    const runs = bs.flatMap((b) => (b.runs || []).filter((x) => !x.img && String(x.t || "").trim())), one = (vals) => { const s = new Set(vals); return s.size === 1 ? [...s][0] : undefined; };
    const size = runs.length ? one(runs.map((x) => +x.size || 0)) : 0, c = runs.length ? one(runs.map((x) => (x.c ? col(x.c) || "?" : ""))) : "", al = one(bs.filter((b) => b.type === "p").map((b) => b.align || "left"));
    return { rich: JSON.parse(JSON.stringify(bs)), ...(size ? { size } : {}), ...(runs.length && runs.every((x) => x.b) ? { bold: true } : {}), ...(c && c !== "?" ? { color: c } : {}), ...(al && al !== "left" ? { align: al } : {}) };
  }
  /** 다른 화면(슬라이드 · 시트)에서 복사한 개체(공용 모형)를 이 문서에 - 그림 · 도형 · 글은 커서가 있는 문단 옆에 떠 있는 개체로(본문 폭보다 크면 줄여서 · 거듭 붙이면 2mm 씩 어긋나게) ·
   *  표는 본문에 표로(커서 아래) → 새 개체 id 들 */
  function pastePortable(list, n) {
    if (!geo || !list || !list.length) return [];
    const tables = list.filter((it) => it.kind === "table"), use = list.filter((it) => it.kind !== "table" && it.kind !== "other"), skipped = list.length - tables.length - use.length, made = [];
    if (use.length) {
      const paras = blocks().filter((b) => b.type === "p"), s = ed.selection(); if (!paras.length) { toast("문단이 하나는 있어야 개체를 붙일 수 있습니다"); return []; }
      let a = s && paras.find((b) => b.id === s.f.id);
      if (!a) { const top = $("#scroll").getBoundingClientRect().top; a = paras.find((b) => { const e = blockElOf(b.id); return e && e.getBoundingClientRect().bottom > top; }) || paras[0]; }
      const pos = elPos(blockElOf(a.id)), box = S.box, MM = NexaClip.PX_MM, d = 2 * Math.max(0, n - 1);
      const b = NexaClip.bounds(use), k = NexaClip.fit(use, Math.max(20, (box.cw || 160) - 10) / MM, 220 / MM);
      const x0 = box.l + 5 + d, y0 = box.t + (pos.y - pos.page * (geo.H + geo.G)) / geo.mm + 2 + d;
      // 서식 있는 글(rich - 슬라이드 글 상자 · 도형 글을 페이지 블록 꼴로 · F6 ③) → 문단 · run 그대로(알려진 서식만 · 크기는 배율). 없으면 아래 글 길(전과 같다)
      const RUNK = ["t", "b", "i", "u", "s", "sup", "sub", "c", "hl", "link"];
      const richParas = (it) => it.rich.filter((b) => b && b.type === "p").map((b) => ({ id: rid("p"), type: "p", ...(b.align && b.align !== "left" ? { align: b.align } : {}),
        runs: (b.runs || []).filter((r) => r && !r.img && typeof r.t === "string" && r.t).map((r) => { const o = {}; for (const key of RUNK) if (r[key] != null && r[key] !== false) o[key] = r[key]; if (+r.size > 0) o.size = Math.max(6, Math.round(+r.size * k * 2) / 2); return o; }) }));
      const paraOf = (it) => (Array.isArray(it.rich) && it.rich.some((b) => b && b.type === "p" && (b.runs || []).some((r) => r && r.t)) ? richParas(it) : String(it.text || "").split("\n").map((line) => ({ id: rid("p"), type: "p", ...(it.align && it.align !== "left" ? { align: it.align } : {}),
        runs: line ? [{ t: line, ...(it.size ? { size: Math.max(6, Math.round(it.size * k * 2) / 2) } : {}), ...(it.bold ? { b: true } : {}), ...(it.color ? { c: it.color } : {}) }] : [] })));
      snapshot("format");
      for (const it of use) {
        const g = { id: rid("o"), anchor: a.id, rel: "page", x: r1(x0 + (it.x - b.x) * k * MM), y: r1(y0 + (it.y - b.y) * k * MM), w: r1(it.w * k * MM), h: r1(it.h * k * MM) };
        let o;
        if (it.rot && !(it.kind === "shape" && (it.shape === "line" || it.shape === "arrow"))) g.rot = it.rot;  // 회전(F6 - 선 · 화살표 제외)
        if (it.kind === "image") o = { ...g, type: "image", src: it.src, ...(it.crop ? { crop: it.crop } : {}), ...(typeof it.opacity === "number" ? { opacity: it.opacity } : {}), ...(it.alt ? { alt: it.alt } : {}), ...NexaShape.fxPortable(it, "image") };  // 톤 · 효과(0.26.63)
        else if (it.kind === "shape") {
          const ln = it.shape === "line" || it.shape === "arrow";
          o = { ...g, type: "shape", shape: it.shape, ...(it.fill && !ln ? { fill: it.fill } : {}), ...(it.line === null ? { line: null } : it.line ? { line: it.line } : {}), ...(ln && it.flip ? { flip: true } : {}), ...(ln && it.head ? { head: it.head } : {}), ...(ln ? NexaShape.endsOf(it) : {}),
            ...(it.text && !ln ? { blocks: paraOf(it) } : {}), ...(ln ? {} : NexaShape.fxPortable(it, "shape")) };  // 도형 효과(0.26.63)
          if (ln && !o.w && !o.h) o.w = 1;
        } else o = { ...g, type: "shape", shape: "rect", line: null, blocks: paraOf(it) };  // 글 상자 - 테두리 · 채움 없는 사각형에 글
        S.deck.objects = [...objs(), o]; made.push(o.id);
      }
      drawObjects(); afterChange(true);
    }
    let snapped = made.length > 0;  // 개체를 붙였으면 기록을 이미 남겼다 - 표까지 실행 취소 한 번에 사라지게
    for (const t of tables) {
      // 칸 서식 · 병합 · 너비가 실린 표 = 공용 표 HTML(NexaClip.tableHtml) → 서식 있는 HTML 변환기(nexa-rich - Word · 웹 표 붙여넣기와 같은 것)로 페이지 표 블록(F1 - 전에는 글 격자만)
      const tb = t.cells || t.spans || t.colW ? portableTableBlock(t) : null;
      if (tb) insertTableBlock(tb, snapped);
      else { const cols = Math.max(1, ...t.rows.map((r) => r.length)); insertTableGrid(t.rows.map((r) => Array.from({ length: cols }, (_, i) => String(r[i] == null ? "" : r[i]))), snapped); }
      snapped = true;
    }
    const done = made.length + tables.length;
    if (done || skipped) toast(skipped ? `개체 ${done}개를 붙였습니다 - ${skipped}개는 페이지에 없는 종류라 뺐습니다` : `개체 ${done}개를 붙였습니다`, skipped ? 4000 : 2000);
    return made;
  }
  function insertObj(shape, text) {
    if (!geo) return;
    const paras = blocks().filter((b) => b.type === "p"), s = ed.selection(); if (!paras.length) { toast("문단이 하나는 있어야 도형을 넣을 수 있습니다"); return; }
    let a = s && paras.find((b) => b.id === s.f.id);
    if (!a) { const top = $("#scroll").getBoundingClientRect().top; a = paras.find((b) => { const e = blockElOf(b.id); return e && e.getBoundingClientRect().bottom > top; }) || paras[0]; }
    const pos = elPos(blockElOf(a.id)), box = S.box;
    const size = { line: [40, 0], arrow: [40, 0], "bracket-l": [4, 25], "bracket-r": [4, 25], "brace-l": [5, 25], "brace-r": [5, 25] }[shape] || (text ? [60, 20] : [40, 20]);
    const o = { id: rid("o"), type: "shape", shape, anchor: a.id, rel: "page", x: r1(box.l + 10), y: r1(box.t + (pos.y - pos.page * (geo.H + geo.G)) / geo.mm + 2), w: size[0], h: size[1] };
    if (text) { o.blocks = [newPara()]; o.fill = "#ffffff"; }
    snapshot("format"); S.deck.objects = [...objs(), o]; drawObjects(); pickObj(o.id); afterChange(true);
    if (text) { const b = objEls.get(o.id) && objEls.get(o.id).querySelector(".pg-obj-body"); if (b) b.focus(); }
  }
  function shapeMenu(at) {
    // 글 상자 / 닫힌 도형 / 선 / 괄호 - 무리마다 구분선(공용 목록의 무리 순서)
    openMenu(at, [{ label: "글 상자", act: () => insertObj("rect", true) }, ...SHAPE_GROUPS.flatMap((g) => ["-", ...g.map((k) => ({ label: NexaShape.kindName(k), act: () => insertObj(k) }))])]);
  }
  /** 떠 있는 그림 → 원래 크기(그림 파일의 px · 자르기면 남은 부분 - 공용 NexaObjects.naturalSize 를 mm 로). 쪽 본문(너비 cw × 높이 ch)을 넘으면 비율 유지로 그 안에.
   *  w · h 만 바꾼다(자리 · 회전 · 자르기 · 테두리는 그대로) · 실행 취소 한 단계(changeObj). 그림이 아직 안 실렸으면 아무것도 바꾸지 않는다 */
  function objNatural(id) {
    const o = objAt(id); if (!o || o.type !== "image") return;
    const el = objEls.get(id), im = el && (el.tagName === "IMG" ? el : el.querySelector("img"));  // 잘린 그림은 래퍼(span.pg-crop) 안의 img
    const n = im && NexaObjects.naturalSize(im.naturalWidth, im.naturalHeight, o.crop, { unit: "mm", digits: 1, max: S.box ? { w: S.box.cw, h: S.box.ch } : null });
    if (!n) { toast("그림 파일을 아직 읽지 못했습니다 - 잠시 뒤 다시 해 주세요"); return; }
    if (n.w === o.w && n.h === o.h) { toast("이미 원래 크기입니다"); return; }
    changeObj(id, (x) => ({ ...x, w: n.w, h: n.h }));
  }
  /** 떠 있는 그림의 원본 px { nw, nh } | null - 화면에 그린 img 에서(문서에는 적지 않는다). 아직 안 실렸으면 실린 뒤 속성 패널을 다시 그린다(배율 칸이 그때 켜진다) */
  function objNat(id) {
    const el = objEls.get(id), im = el && (el.tagName === "IMG" ? el : el.querySelector("img"));
    if (!im) return null;
    if (im.naturalWidth > 0 && im.naturalHeight > 0) return { nw: im.naturalWidth, nh: im.naturalHeight };
    if (!im.__nxNat) { im.__nxNat = true; im.addEventListener("load", () => { if (S.obj === id) renderProps(); }, { once: true }); }
    return null;
  }
  /** 선의 기울기 뒤집기(↗ ↘) - 메뉴 · 속성 패널이 같이 쓴다 */
  function objFlip(id, on) { changeObj(id, (x) => { const y = { ...x }; if (on === undefined ? !x.flip : on) y.flip = true; else delete y.flip; return y; }); }
  /** 글 상자의 글 세로 정렬(top 기본 · middle · bottom) - 메뉴 · 속성 패널이 같이 쓴다 */
  function objValign(id, v) { changeObj(id, (x) => { const y = { ...x }; if (v === "middle" || v === "bottom") y.valign = v; else delete y.valign; return y; }); }
  function objMenu(id, at) {
    const o = objAt(id); if (!o) return;
    const set = (patch) => changeObj(id, (x) => { const y = { ...x, ...patch }; for (const k of Object.keys(y)) if (y[k] === undefined) delete y[k]; return y; });
    const ln = o.line === null ? null : o.line || {}, closed = NexaShape.CLOSED.includes(o.shape), name = (SHAPES.find((x) => x[0] === o.shape) || [])[1] || o.shape;
    const line = (patch) => set({ line: { ...(ln || {}), ...patch } });
    const toRel = () => {  // 기준을 바꿔도 화면의 자리는 그대로 - 좌표만 다시 잰다
      const el = objEls.get(id), a = blockElOf(o.anchor); if (!el || !a) return;
      const pos = elPos(a), sheet = S.box.h * geo.mm + geo.gap, left = parseFloat(el.style.left) / geo.mm, top = parseFloat(el.style.top);
      if (o.rel === "para") set({ rel: "page", x: r1(left), y: r1((top - pos.page * sheet) / geo.mm) });
      else set({ rel: "para", x: r1(left - S.box.l), y: r1((top - S.box.t * geo.mm - pos.y) / geo.mm) });
    };
    // 항목과 순서는 공용(NexaShape.menu - 시트 그림·도형 메뉴와 같은 것): 복제 · 지우기 → 순서 → 채움 → 선 → 회전 · 그림자 → 아래의 페이지 고유 항목 → 속성…
    const common = {
      set: (fn) => changeObj(id, fn), dup: () => { const made = dupObjs([id]); if (made[0]) pickObj(made[0]); }, del: o.locked ? null : () => changeObj(id, () => null), order: (how) => objOrder(id, how), align: NexaShape.alignMenu(pageAlignOpt(id)),
      locked: !!o.locked, lock: () => objLock(id),  // 잠금 / 잠금 풀기(0.26.58 - 잠기면 바꾸는 항목은 꺼진다 · 복제 · 잠금 풀기는 된다)
      props: () => { document.body.classList.remove("noside"); const tab = $("#sideTabs [data-stab=props]"); if (tab) tab.click(); },
      link: NexaShape.canLink(o) && !(o.link && typeof o.link === "object") ? { v: o.link, focus: () => objLinkFocus(), open: (v) => openObjLink(v), clear: () => changeObj(id, (x) => NexaShape.setLink(x, "") || x) } : null,  // 링크… · 링크 열기 · 링크 지우기(0.26.65 - 그림 · 도형 · 글 상자 · 선 뺌 · 잠기면 열기만)
    };
    const moves = [{ label: "글 뒤로", on: o.z === "behind", act: () => set({ z: o.z === "behind" ? undefined : "behind" }) }, { label: "문단을 따라 움직임(문단 기준)", on: o.rel === "para", act: toRel }];
    if (o.type === "image") {  // 떠 있는 그림 - 채움·선·글은 없다
      return openMenu(at, NexaShape.menu(o, { ...common, kind: "image", title: `그림 · ${r1(o.w)} × ${r1(o.h)} mm`, extra: NexaShape.lockExtra([
        { label: "원래 크기", act: () => objNatural(id) },  // 시트 그림 메뉴와 같은 문구 · 자리(고유 항목의 첫째)
        ...PLACES.map(([k, t]) => ({ label: "배치 - " + t + (k === "char" ? "(매인 문단의 처음에 글과 함께)" : k === "inline" ? "(본문 그림으로)" : k === "topbottom" ? "(글을 밀어냄)" : k === "square" ? "(글이 그림 옆으로)" : ""), on: placeOf(o) === k, act: () => placeImage(id, k) })),
        ...(placeOf(o) === "square" ? [{ label: o.side === "right" ? "왼쪽에 놓기" : "오른쪽에 놓기", act: () => set({ side: o.side === "right" ? undefined : "right" }) }] : []), moves[1]], !!o.locked) }));
    }
    const extra = [];
    if (lined(o)) extra.push({ label: "기울기 뒤집기(↗ ↘)", on: !!o.flip, act: () => objFlip(id) });
    else if (Array.isArray(o.blocks)) extra.push({ label: "글 세로 - 위", on: !o.valign || o.valign === "top", act: () => objValign(id, "top") }, { label: "글 세로 - 가운데", on: o.valign === "middle", act: () => objValign(id, "middle") }, { label: "안의 글 지우기", act: () => set({ blocks: undefined, valign: undefined }) });
    else extra.push({ label: "글 넣기", act: () => { set({ blocks: [newPara()] }); const b = objEls.get(id) && objEls.get(id).querySelector(".pg-obj-body"); if (b) b.focus(); } });
    extra.push(...moves);
    openMenu(at, NexaShape.menu(o, { ...common, kind: "shape", title: `${Array.isArray(o.blocks) ? "글 상자 · " : ""}${name} · ${r1(o.w)} × ${r1(o.h)} mm`, extra: NexaShape.lockExtra(extra, !!o.locked) }));
  }
  /** 개체 복제(+2mm 옆에 - 격자 1mm 두 칸 · DR-P30 세 화면 같은 규칙) → 새 id 들. 메뉴와 Ctrl+D 가 같이 쓴다 */
  function dupObjs(ids) {
    const made = [];
    snapshot("format");
    for (const id of ids) { const o = objAt(id); if (!o) continue; const c = JSON.parse(JSON.stringify(o)); c.id = rid("o"); delete c.locked; c.x = r1(o.x + 2); c.y = r1(o.y + 2); for (const b of c.blocks || []) b.id = rid("p"); if (Array.isArray(c.blocks)) c.blocks = T.cmStrip(c.blocks); S.deck.objects = [...objs(), c]; made.push(c.id); }
    drawObjects(); afterChange(true); return made;
  }
  /** 개체의 앞뒤 순서(목록 순서 = 겹칠 때 위아래 - 뒤에 있는 것이 위) - front 맨 앞 · fwd 한 단계 앞 · bwd 한 단계 뒤 · back 맨 뒤. 시트 그림의 순서와 같은 뜻 */
  function objOrder(id, how) {  // id = 하나 또는 여럿(여럿이면 서로의 순서는 그대로 - 시트 그림과 같은 규칙)
    const ids = new Set((Array.isArray(id) ? id : [id]).filter((x) => !objLocked(x))), on = (x) => ids.has(x.id);  // 잠긴 개체는 빼고(슬라이드 zorder 와 같다)
    let all = objs().slice(); if (!all.some(on)) { if (!ids.size) toast(LOCK_SAY); return; }
    const ord = NexaObjects.reorder(all.map(on), how); if (!ord) return;  // 계산은 공용(nexa-objects.js) - 바뀌는 것이 없으면 아무것도 하지 않는다
    all = ord.map((i) => all[i]);
    snapshot("format");
    S.deck.objects = all;
    drawObjects(); afterChange(true); if (OBJ) OBJ.select([...ids]); else pickObj([...ids][0]);
    toast({ front: "맨 앞으로", back: "맨 뒤로", fwd: "앞으로", bwd: "뒤로" }[how] + " 옮겼습니다");
  }
  /** 그 자리 아래의 개체(글 뒤로 보낸 것 포함) */
  const objUnder = (e) => { const el = document.elementsFromPoint(e.clientX, e.clientY).find((x) => x.classList && x.classList.contains("pg-obj")); return el ? el.dataset.id : null; };
  /** 회전 손잡이(.pg-rot) 끌기 - 규칙은 공용(NexaObjects.rotator: 1° · 0·90·180·270 근처 3° 붙음 · Shift 15° · Esc 그만). 여기는 페이지 고유: 손잡이가 개체 안에 있다 · 글 뒤 개체의 손잡이 */
  function bindRotate() {
    // 글 뒤로 보낸 개체는 본문 아래라 손잡이가 눌리지 않는다 - 고른 글 뒤 개체의 손잡이 자리(±2px)를 누르면 그 손잡이를 누른 것으로 친다
    const behindHandle = (e) => {
      for (const el of document.querySelectorAll("#objsBack .pg-obj.sel")) for (const x of el.querySelectorAll(".pg-rot, .nx-h")) {
        const r = x.getBoundingClientRect(); if (r.width && e.clientX >= r.left - 2 && e.clientX <= r.right + 2 && e.clientY >= r.top - 2 && e.clientY <= r.bottom + 2) return x;
      }
      return null;
    };
    const inPaper = (e) => !!(e.target.closest && e.target.closest("#paper") && !e.target.closest("#objs, #objsBack"));  // 종이 안(본문·표 칸)을 눌렀을 때만 - 창·창 배경·배너·찾기 막대 같은 덮개는 넘겨받지 않는다
    NexaObjects.rotator({
      find: (e) => { const h = e.target.closest && e.target.closest(".pg-rot"); if (h) return h; const via = inPaper(e) ? behindHandle(e) : null; return via && via.classList.contains("pg-rot") ? via : null; },
      target: (h) => { const el = h.closest(".pg-obj"), o = el && objAt(el.dataset.id); return NexaShape.canTurn(o) && !o.locked ? { id: o.id, el, rot: +o.rot || 0 } : null; },  // 잠긴 개체는 돌리지 않는다
      start: (t) => t.el.classList.add("turning"), done: (t) => t.el.classList.remove("turning"),
      show: (t, a) => { t.el.style.transform = a ? `rotate(${a}deg)` : ""; },
      commit: (t, a) => changeObj(t.id, (x) => { const y = { ...x }; if (a) y.rot = a; else delete y.rot; return y; }),
      cancel: (t) => pickObj(t.id),  // Esc - 회전만 그만두고 고르기는 남긴다(공용 모듈의 Esc 가 먼저 받아 풀었으면 다시 고른다)
    });
    // 글 뒤 개체의 크기 손잡이 - 같은 자리의 누름을 손잡이에 다시 보낸다(공용 개체 모듈이 받는다)
    let relay = false;
    const down = (e) => {
      if (relay || !inPaper(e)) return;
      const via = behindHandle(e); if (!via || via.classList.contains("pg-rot")) return;
      e.preventDefault(); e.stopPropagation();
      if (e.type === "pointerdown" && e.button === 0) {
        relay = true;
        try { via.dispatchEvent(new PointerEvent("pointerdown", { bubbles: true, cancelable: true, clientX: e.clientX, clientY: e.clientY, button: 0, buttons: 1, pointerId: e.pointerId, isPrimary: true, shiftKey: e.shiftKey, ctrlKey: e.ctrlKey, metaKey: e.metaKey })); } finally { relay = false; }
        if (document.activeElement && document.activeElement.blur) document.activeElement.blur();
      }
    };
    document.addEventListener("pointerdown", down, true); document.addEventListener("mousedown", down, true);
  }
  /** 도형의 모양 속성 칸(채움 · 선 · 회전 · 모서리 · 그림자)과 그림 개체의 테두리 · 그림자 칸 - 칸과 규칙은 공용(nexa-shape.js - 시트 도형 · 그림과 같은 것). 여기는 저장만(둘 다 data-po) */
  /** 모양 칸이 함께 고치는 개체들 - 주 선택(id)과 같이 고른 것 가운데 같은 무리(도형·글 상자끼리 / 선·화살표끼리). 그림이거나 혼자 골랐으면 그것 하나 */
  function shapePeers(id) {
    const o = objAt(id), sel = OBJ ? OBJ.selection() : [], lined = (x) => x.shape === "line" || x.shape === "arrow";
    if (!o || o.type === "image" || !sel.includes(id)) return o ? [o] : [];
    return sel.map(objAt).filter((x) => x && x.type !== "image" && lined(x) === lined(o));
  }
  function bindShapeProps() {
    NexaShape.bind($("#side"), {
      target: (el) => { const po = el.closest("[data-po]"); return po ? po.dataset.po : null; },
      set: (id, fn) => { const ids = shapePeers(id).map((x) => x.id); if (ids.length > 1) changeObjs(ids, fn); else changeObj(id, fn); renderProps(true); },  // 여럿 고른 도형·글 상자는 같은 무리 모두(실행 취소 한 단계 - DP-P73)
      color: (c) => ctx.color(c), groups: (k) => (k === "lc" || k === "fill" ? colorGroups() : {}),  // 테마 색 묶음 = 공용 어댑터(colorGroups) · 채움 · 선 · 테두리 색 창은 투명도 줄까지(NexaShape.bind)
      shapeGroups: SHAPE_GROUPS,  // 도형 바꾸기(모양 칸) - 무리는 위 SHAPE_GROUPS · 실행 취소 한 단계(changeObj)
      locked: (id) => objLocked(id),  // 잠긴 개체 - 공용 칸이 고치지 않는다(0.26.58)
    });
  }
  /** 개체 링크 열기(0.26.61) - 주소는 새 창(noopener) · #책갈피 · #제목 문단 id 는 그 자리로(글자 링크 Ctrl+클릭과 같은 goRef) · 못 쓰는 값은 알림 */
  function openObjLink(v) { if (!NexaShape.linkOpen(v, (to) => goRef(to))) toast(`열 수 없는 링크: ${v}`); }
  /** 속성 탭을 열고 링크 칸에 초점(기능 찾기 objLink · 개체 오른쪽 메뉴 '링크…'가 같이 쓴다 - 0.26.65) */
  function objLinkFocus() { document.body.classList.remove("noside"); const tab = $("#sideTabs [data-stab=props]"); if (tab) tab.click(); renderProps(true); NexaShape.linkFocus($("#sp-props")); }
  function bindObjects() {
    for (const layer of [$("#objs"), $("#objsBack")]) {
      NexaShape.linkClick(layer, {  // Ctrl+누르기 = 개체 링크 열기(고르기 · 끌기보다 먼저 · Shift+누르기는 전처럼 여럿 고르기) - 글 상자 안의 글자 링크 · 상호 참조 · 손잡이 · 고치는 중인 글은 그쪽 몫
        find: (e) => { const el = e.target.closest && e.target.closest(".pg-obj"); if (!el || e.target.closest(".nt-link, .nt-fld, .nx-h") || (e.target.closest(".pg-obj-body") && el.contains(document.activeElement))) return ""; const o = objAt(el.dataset.id); return o && typeof o.link === "string" ? o.link : ""; },
        open: (v) => openObjLink(v),
      });
      layer.addEventListener("contextmenu", (e) => { const el = e.target.closest(".pg-obj"); if (!el || (e.target.closest(".pg-obj-body") && !objLocked(el.dataset.id))) return; e.preventDefault(); pickObj(el.dataset.id); objMenu(el.dataset.id, { x: e.clientX, y: e.clientY }); });
    }
    // 글 뒤로 보낸 개체는 본문에 가려 눌리지 않는다 - Alt+클릭으로 고르고 Alt+오른쪽 클릭으로 메뉴
    $("#ed").addEventListener("mousedown", (e) => { if (!e.altKey) return; const id = objUnder(e); if (id) { e.preventDefault(); e.stopPropagation(); pickObj(id); if (document.activeElement && document.activeElement.blur) document.activeElement.blur(); } }, true);
    $("#ed").addEventListener("contextmenu", (e) => { if (!e.altKey) return; const id = objUnder(e); if (id) { e.preventDefault(); e.stopPropagation(); pickObj(id); objMenu(id, { x: e.clientX, y: e.clientY }); } }, true);
    /** 개체의 화면 상자를 종이(#paper) 왼쪽 위 기준 mm 로(돌린 개체는 감싸는 상자) - 안내선 계산용 */
    const objPaperBox = (id) => {
      const el = objEls.get(id), paper = $("#paper"); if (!el || !paper || !geo) return null;
      const r = el.getBoundingClientRect(), p = paper.getBoundingClientRect(), k = geo.mm * edScale();
      const b = { x: (r.left - p.left) / k, y: (r.top - p.top) / k, w: r.width / k, h: r.height / k }, o = objAt(id);
      // 가로는 모형 값으로(돌리지 않은 개체 · 옆으로 흐르는 그림 제외) - 화면에서 잰 값은 배율·반올림으로 0.01~0.05mm 어긋나 붙은 뒤 0.1mm 차이가 났다. 세로는 문단 자리에 달려 있어 화면에서 잰다
      if (o && S.box && !(+o.rot) && !(o.type === "image" && o.wrap === "square")) { b.x = o.rel === "para" ? S.box.l + o.x : o.x; b.w = o.w; }
      return b;
    };
    /** 개체 끌기 · 크기 조절의 목표(0.26.57) - 끄는 개체와 **같은 쪽**의 다른 개체 상자 + 그 쪽 본문 영역의 왼쪽 · 가운데 · 오른쪽 세로선과 위 · 가운데 · 아래 가로선 + 쪽 가운데 세로선(모두 종이 기준 mm) */
    const objGuides = (ids) => {
      const b = S.box, pageOf = (id) => { const el = objEls.get(id); return el && el._page != null ? el._page : 0; }, pg = pageOf(ids[0]);
      const step = b && geo ? b.h + geo.gap / geo.mm : 0, top = pg * step;
      const boxes = objs().filter((x) => !ids.includes(x.id) && pageOf(x.id) === pg).map((x) => objPaperBox(x.id)).filter(Boolean);
      return NexaObjects.targetsOf(boxes, b ? { x: [b.l, b.l + b.cw / 2, b.l + b.cw, b.w / 2], y: [top + b.t, top + b.t + b.ch / 2, top + b.t + b.ch] } : null);
    };
    alignObjs = (how, id) => {
      const ids = alignIds(id), b = S.box, el0 = ids.length ? objEls.get(ids[0]) : null, pg = el0 && el0._page != null ? el0._page : 0, top = b && geo ? pg * (b.h + geo.gap / geo.mm) : 0;
      const boxes = ids.map((x) => objPaperBox(x)), to = ids.length > 1 && NexaShape.alignTo("page");
      if (!b || boxes.some((x) => !x)) { toast("개체 자리를 아직 재지 못했습니다 - 잠시 뒤 다시 하세요"); return false; }
      const ps = NexaObjects.alignPlan(boxes, how, { frame: { x1: b.l, y1: top + b.t, x2: b.l + b.cw, y2: top + b.t + b.ch }, toFrame: to });
      if (!ps) { toast(NexaObjects.alignWhy(ids.length, how, { frame: true, toFrame: to })); return false; }
      // 종이 기준 이동량을 모형 좌표에 더해 끌어 옮긴 뒤와 같은 길(commit → movedObj - 쪽이 바뀌면 그 쪽 문단에 다시 맨다 · 실행 취소 한 단계)
      return OBJ.apply(ids.map((x, i) => { const o = objAt(x); return { id: x, rect: { x: o.x + ps[i].x - boxes[i].x, y: o.y + ps[i].y - boxes[i].y, w: o.w, h: o.h } }; }));
    };
    OBJ = NexaObjects.attach({
      layers: [$("#objs"), $("#objsBack")], toast,
      place: (v, free) => (free ? v : Math.round(v)),  // 격자 1mm(종이 기준) - 떠 있는 개체에만: 옮기기 · 크기 조절의 끈 변 · Ctrl = 풀기(슬라이드와 같은 규칙)
      hit: (t) => { const el = t.closest && t.closest(".pg-obj"); if (!el || !objAt(el.dataset.id)) return null; return t.closest(".pg-obj-body") && !t.closest(".nx-h") && !objLocked(el.dataset.id) ? null : el.dataset.id; },  // 글 안을 누르면 글 편집(잠긴 글 상자는 고른다 - 글을 고치지 않는다)
      el: (id) => objEls.get(id), rect: (id) => { const o = objAt(id); return { x: o.x, y: o.y, w: o.w, h: o.h }; }, scale: () => (geo ? geo.mm : 3.78) * edScale(),
      rules: (id) => { const o = objAt(id) || {}; return { ratio: o.type === "image" ? "keep" : "shift", min: 2, line: lined(o), flip: !!o.flip, rot: lined(o) ? 0 : +o.rot || 0, locked: !!o.locked }; }, step: [0.5, 5],  // locked = 끌기 · 크기 · 키(지우기 · 순서 · 화살표) · 잘라내기를 공용 모듈이 막는다
      preview: (id, r) => {
        const el = objEls.get(id), o = objAt(id); if (!el || !o) return;
        const turn = el.dataset.rot ? `rotate(${el.dataset.rot}deg)` : "";  // 돌린 개체 - 회전은 남기고 옮김만 앞에 붙인다
        if (lined(o) && el.firstElementChild && el.firstElementChild.tagName.toLowerCase() === "svg" && (!r || "flip" in r)) {  // 선 끝점을 끄는 중 - 기울기 · 방향이 바뀌므로 선을 다시 그린다(끝나면 원래대로)
          const t = document.createElement("div"); t.innerHTML = P.objectSvg(r ? lineAfter(o, r) : o, ctx);
          if (t.firstElementChild) el.replaceChild(t.firstElementChild, el.firstElementChild);
          el.classList.toggle("nx-flip", !!(r ? r.flip : o.flip));
        }
        if (!r) { el.style.transform = turn; el.style.width = o.w + "mm"; el.style.height = o.h + "mm"; return; }
        el.style.transform = `translate(${(r.x - o.x) * geo.mm}px, ${(r.y - o.y) * geo.mm}px) ${turn}`.trim(); el.style.width = r.w + "mm"; el.style.height = r.h + "mm";
      },
      commit: (list, why) => {
        const by = new Map(list.map((it) => [it.id, it.rect]));
        changeObjs([...by.keys()], (o) => {
          const r = by.get(o.id); if (why !== "resize") return movedObj(o, r.x, r.y);
          if ("flip" in r && lined(o)) {  // 선 끝점 - 두 끝을 따로 반올림한다(x 와 w 를 따로 반올림하면 끌지 않은 끝이 0.1mm 움직일 수 있다)
            const x = r1(r.x), y = r1(r.y), w = r1(r1(r.x + r.w) - x), h = r1(r1(r.y + r.h) - y);
            return { ...lineAfter(o, r), x, y, w: w || (h ? 0 : 1), h };
          }
          const w = r1(r.w), h = r1(r.h); return { ...o, x: r1(r.x), y: r1(r.y), w: w || (h ? 0 : 1), h };
        });
      },
      remove: (ids) => changeObjs(ids, () => null),
      duplicate: (ids) => dupObjs(ids),
      // 복사 · 잘라내기 · 붙여넣기 · 모두 고르기(DR-P31 - 공용 개체 클립보드). 거듭 붙이면 2mm 씩 어긋나게 · 매인 문단이 없어졌으면 첫 블록에 맨다
      copy: (ids) => objCopy(ids),
      paste: (data, n) => objPaste(data, n),  // 문단 기준 개체를 다른 문서에 붙이면 본문 위끝 기준 y 로 매인 블록을 다시 고른다(PG-177)
      // 화면 사이 붙여넣기(nexa-clip.js) - 글 = 개체 안의 글 · 공용 모형 = 슬라이드 · 시트가 받는 꼴 · 다른 화면에서 온 것은 커서가 있는 문단 옆에(표는 본문에 표로)
      editing: (e) => !!(e.target && e.target.closest && e.target.closest(".pg-obj-body")),  // 개체 안의 글을 고치는 중 - 붙여넣기는 그 글에(개체로 붙이지 않는다)
      kind: "page", api, text: (ids) => ids.map((id) => objPlain(objAt(id) || {})).filter(Boolean).join("\n"),
      portable: (ids) => objPortable(ids), pasteForeign: (list, n) => pastePortable(list, n),
      assets: (data) => objAssets(data),  // 다른 작업 공간의 페이지에서 복사한 개체도 원본 그대로(F5 - 그림은 이 작업 공간으로 옮긴다)
      native: (cl, alive) => { if (window.NexaClip && NexaClip.nativeSend && cl && cl.portable) NexaClip.nativeSend({ base: BASE, deck: S.id, els: NexaClip.slideEls(cl.portable), marker: cl.id, alive }); },  // PowerPoint 형식 덧붙이기(슬라이드와 같은 공용 길 - nexa-clip.js)
      // 골라 붙여넣기(Ctrl+Alt+V) - 자리는 Ctrl+V 와 같게(F9): 그림 = 커서 자리에 그림(본문 · 표 칸 · 글 상자) · 글 = 커서 자리에 글 ·
      // 표 = 표 칸 안이면 그 칸부터 글 격자(pasteGrid - 표 속 표는 만들지 않는다) · 본문이면 커서 문단 뒤에 새 표 · 글 상자 안이면 항목을 끄고 까닭(글 상자에는 표를 넣을 수 없다)
      pasteCtx: (e) => {
        const tg = e.target && e.target.closest ? e.target : null;
        if (tg && tg.closest(".pg-obj-body")) return { box: true, off: { table: "글 상자 안에는 표를 넣을 수 없습니다 - 본문을 누른 뒤 붙이세요" } };
        return tg && tg.closest(".pg-cell") && S.cell && cur && cur !== ed ? { cell: { tid: S.cell.tid, cid: S.cell.cid } } : {};
      },
      pasteAs: (mode, d, ctx) => {
        const asTextAt = () => { const e2 = cur || ed; if (e2 && e2.selection && e2.selection() && d.plain) e2.pasteText(d.plain); else toast("글을 넣을 자리에 커서를 두세요", 3500); };
        if (mode === "picture") return d.file ? insertImageFiles([d.file]) : null;
        if (mode === "text") return asTextAt();
        if (d.grid && ctx && ctx.cell) return pasteGrid(ctx.cell.tid, ctx.cell.cid, d.grid);
        if (d.grid && !(ctx && ctx.box)) return insertTableGrid(d.grid);
        return d.file ? insertImageFiles([d.file]) : asTextAt();
      },
      all: () => objs().map((o) => o.id),
      order: (how, ids) => objOrder(ids, how),  // Ctrl+] [ (공용 키)
      // 안내선·붙음(공용) - 개체의 모형 좌표는 기준(쪽 · 문단)이 저마다라 종이(#paper) 기준 mm 로 맞춰 준다(objPaperBox - 돌린 개체는 감싸는 상자)
      box: (id) => objPaperBox(id),
      guides: (ids) => objGuides(ids),
      showGuides: (lines) => {
        for (const x of document.querySelectorAll("#paper > .nx-guide, #paper > .nx-gmarks")) x.remove();
        const paper = $("#paper"); if (!lines || !paper) return;
        paper.insertAdjacentHTML("beforeend", NexaObjects.guideHtml(lines, { unit: "mm" }));  // 그리기 = 공용(선은 #paper > .nx-guide 그대로 · 간격 · 크기 표시는 .nx-gmarks)
      },
      onSelect: (ids) => { S.obj = ids[0] || null; if (ids.length) { S.pick = null; markPick(); } renderProps(); },
      keepOn: (e) => e.altKey || !!(e.target.closest && e.target.closest("#side")),  // 옆 패널(속성 탭)을 누를 때는 고른 개체를 그대로 둔다 - 풀리면 속성 단추가 사라져 눌리지 않는다(시트와 같은 기준)
    });
  }

  // ---------------------------------------------------------------- AI 요청(공용 패널 nexa-requests.js · 세션 표시 wsession.js) - 슬라이드·시트 편집기와 같은 흐름(PG-081)
  //   요청의 대상 = 본문에서 고른 맨 위 단계 블록들. 요청에는 slide·element = 첫 블록 id, 여러 개면 elements = 블록 id 목록(문서 전체면 비운다) - agents/turn_prompt.md
  const esc = (s) => String(s == null ? "" : s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  let SESS = null, RQ = null, PANEL = null; S.reqs = []; S.reqSel = [];
  const topOf = (node) => { let el = node && (node.nodeType === 1 ? node : node.parentElement); const host = $("#ed"); while (el && el.parentElement !== host) el = el.parentElement; return el && el.dataset.id ? el.dataset.id : null; };
  /** 본문의 선택이 걸친 맨 위 단계 블록 id 들(표 칸 안이면 그 표) - 요청 칸으로 초점이 가도 남게 기억해 둔다 */
  function trackReqSel() {
    const s = document.getSelection(); if (!s || !s.rangeCount || !$("#ed").contains(s.anchorNode)) return;
    const a = topOf(s.anchorNode), f = topOf(s.focusNode), ids = blocks().map((b) => b.id), ia = ids.indexOf(a), ib = ids.indexOf(f); if (ia < 0 || ib < 0) return;
    S.reqSel = ids.slice(Math.min(ia, ib), Math.max(ia, ib) + 1); renderReqTarget();
  }
  const reqBlocks = () => ($("#reqWhole").checked ? [] : S.reqSel.filter((id) => blockAt(id)));
  const blockBrief = (b) => { if (!b) return "?"; if (b.type === "table") return "표"; if (b.type === "image") return "그림"; if (b.type === "break") return "쪽 나누기"; if (b.type === "toc") return "목차"; const t = T.stripObj(T.text(b.runs || [])).trim(); return t ? `"${t.length > 14 ? t.slice(0, 14) + "…" : t}"` : "빈 문단"; };
  function renderReqTarget() {
    const ids = reqBlocks(), on = document.activeElement && document.activeElement.closest && !!document.activeElement.closest("#side .compose");
    $("#reqTarget").textContent = !ids.length ? "문서 전체" : ids.length === 1 ? blockBrief(blockAt(ids[0])) : `${blockBrief(blockAt(ids[0]))} 부터 블록 ${ids.length}개`;
    for (const el of $("#ed").children) el.classList.toggle("req-on", on && ids.includes(el.dataset.id));
  }
  const reqIds = (r) => (Array.isArray(r.elements) && r.elements.length ? r.elements : r.element ? [r.element] : r.slide ? [r.slide] : []);
  /** 요청이 걸린 문단 표시(data-req = draft | open | working - 왼쪽 띠). 한 문단에 여럿이면 처리 중 > 대기 > 모아 둔 것.
   *  슬라이드의 요소 표시 · 시트의 범위 테두리와 같은 뜻 - 모아 둔 요청이 어디에 걸렸는지 보인다 */
  function reqMarks() {
    const rank = { working: 3, open: 2, draft: 1 }, st = new Map();
    for (const r of S.reqs || []) { if (!rank[r.status]) continue; for (const id of reqIds(r)) if (!st.has(id) || rank[r.status] > rank[st.get(id)]) st.set(id, r.status); }
    const TIP = { draft: "모아 둔 요청이 걸린 문단", open: "보낸 요청이 걸린 문단(대기)", working: "AI 가 처리 중인 문단" };
    for (const el of $("#ed").children) { const s = st.get(el.dataset.id); if (s) { el.dataset.req = s; el.dataset.reqTip = TIP[s]; } else if (el.dataset.req) { delete el.dataset.req; delete el.dataset.reqTip; } }
  }
  function gotoReq(r) {
    const ids = reqIds(r).filter((id) => blockAt(id)); if (!ids.length) return;
    const el = blockElOf(ids[0]); if (el) el.scrollIntoView({ block: "center", behavior: "smooth" });
    const a = blockAt(ids[0]), z = blockAt(ids[ids.length - 1]);
    if (T.isText(a) && T.isText(z)) { ed.focus(); ed.select({ id: a.id, off: 0 }, { id: z.id, off: T.length(z.runs) }); }
  }
  const PAGE_TARGET = { key: () => S.id, current: () => S.id, num: () => 1, scope: "문서", goto: gotoReq,
    label: (r) => { const ids = reqIds(r); return !ids.length ? "문서 전체" : ids.length === 1 ? blockBrief(blockAt(ids[0])) : `${blockBrief(blockAt(ids[0]))} 부터 ${ids.length}개`; } };
  const renderReqs = () => { if (PANEL) PANEL.render(); };
  function showSide(on) {
    document.body.classList.toggle("noside", !on);
    try { localStorage.setItem("nexaPageSide", on ? "1" : "0"); } catch (e) { /* 기억 못 해도 그대로 */ }
    if (S.zoom === "fit") applyZoom("fit");
  }
  // ---------------------------------------------------------------- 댓글(스레드) - 공용 nexa-comments.js(세 화면 같은 패널 · 표지 · 명령 · 문구). 요청 메모(요청 탭)와 별개.
  //   여기는 페이지 어댑터만: 저장 = doc.comments · 범위 = 글 조각의 cm 표지(nexa-text.js cmAdd · cmRemove - 본문 · 표 칸 · 글 상자) ·
  //   anchor = {cm: 스레드 id, block: 달 때 문단, quote: 달 때 글 앞 40자}. 새 댓글의 범위는 anchorFromSelection 이 _r(그 편집기의 위치 a · f)로 들고 와
  //   save 때 표지를 단다(쓰다 취소하면 아무것도 남지 않는다). 표지 = 범위 첫 줄 높이의 쪽 오른쪽 여백. 머리말·꼬리말(입력 칸)에는 달지 않는다
  let CMT = null, cmtMemo = null, cmtCss = "";
  const cmtThreads = () => (S.deck && Array.isArray(S.deck.comments) ? S.deck.comments : []);
  /** 글 목록들 - 본문 · 표 칸 · 글 상자 {blocks, kind, owner(칸 · 개체 객체)} (블록 id 로 어느 편집기 것인지 찾는다) */
  function cmtLists() {
    const out = [{ blocks: blocks(), kind: "body" }];
    const cells = (bs) => { for (const b of bs || []) if (b && b.type === "table") for (const r of b.rows || []) for (const c of r.cells || []) { out.push({ blocks: c.blocks || [], kind: "cell", owner: c }); cells(c.blocks); } };
    cells(blocks());
    for (const o of objs()) if (Array.isArray(o.blocks)) out.push({ blocks: o.blocks, kind: "box", owner: o });
    return out;
  }
  const cmtEditor = (L) => (L.kind === "body" ? ed : L.kind === "cell" ? (cellEds.get(L.owner.id) || {}).ce : (objEls.get(L.owner.id) || {})._ce);
  /** 문서에 표지가 달린 스레드 id(본문 · 칸 · 글 상자) - 바뀔 때마다(decorateAll) 다시 센다 */
  function cmtMarked(fresh) {
    if (cmtMemo && !fresh) return cmtMemo;
    const s = T.cmIds(blocks());
    for (const o of objs()) if (Array.isArray(o.blocks)) T.cmIds(o.blocks, s);
    if (!fresh) cmtMemo = s;
    return s;
  }
  const cmtEl = (id) => (id ? document.querySelector(`#ed [data-cm~="${CSS.escape(id)}"], #objs [data-cm~="${CSS.escape(id)}"], #objsBack [data-cm~="${CSS.escape(id)}"]`) : null);
  /** 지금 고른 글(커서만 있으면 그 자리 낱말 - Word 와 같다) → anchor. 고를 글이 없으면 null */
  function cmtFromSel() {
    const e0 = cur || ed, s = e0 && e0.selection ? e0.selection() : null; if (!s) return null;
    const L = cmtLists().find((l) => l.blocks.some((b) => b.id === s.a.id)), o = L && T.ordered(L.blocks, s.a, s.f); if (!o) return null;
    let [a, f] = o;
    if (a.id === f.id && a.off === f.off) {
      const b = L.blocks.find((x) => x.id === a.id); if (!T.isText(b)) return null;
      const tx = T.text(b.runs), isW = (ch) => /[\p{L}\p{N}_]/u.test(ch || "");
      let i = a.off, j = a.off;
      while (i > 0 && isW(tx[i - 1])) i--;
      while (j < tx.length && isW(tx[j])) j++;
      if (i === j) { if (j < tx.length) j++; else if (i > 0) i--; else return null; }  // 낱말 밖(빈칸 · 문장 부호) - 그 한 글자 · 빈 문단이면 달 곳이 없다
      a = { id: b.id, off: i }; f = { id: b.id, off: j };
    }
    if (!T.spans(L.blocks, a, f).length) return null;
    const quote = T.sliceBlocks(L.blocks, a, f).filter(T.isText).map((b) => T.text(b.runs)).join(" ").split(T.OBJ).join("").replace(/\s+/g, " ").trim().slice(0, 40);
    return { block: a.id, quote, _r: { a, f } };
  }
  /** 저장 - 새 스레드는 표지를 달고(_r) · 지운 스레드는 표지를 뗀다 · anchor 는 {cm, block, quote} 로 */
  function cmtSave(list) {
    const before = new Set(cmtThreads().map((t) => t.id)), now = new Set(list.map((t) => t.id)), redo = new Set();
    const out = list.map((t) => {
      const an = t.anchor || {}, r = an._r;
      if (!before.has(t.id) && r && r.a && r.f) {
        const L = cmtLists().find((l) => l.blocks.some((b) => b.id === r.a.id));
        if (L && L.kind === "body") { S.deck.blocks = T.cmAdd(blocks(), r.a, r.f, t.id); redo.add("body"); }
        else if (L) { L.owner.blocks = T.cmAdd(L.owner.blocks, r.a, r.f, t.id); redo.add(L); }  // 칸 · 글 상자 - 그 객체를 그 자리에서(편집기가 같은 객체를 본다)
      }
      return { ...t, anchor: { cm: t.id, ...(an.block ? { block: an.block } : {}), ...(an.quote ? { quote: an.quote } : {}) } };
    });
    for (const id of before) {
      if (now.has(id)) continue;
      const nb = T.cmRemove(blocks(), id); if (nb !== blocks()) { S.deck.blocks = nb; redo.add("body"); }  // 표 칸 안까지(바뀐 표는 새 객체 - 본문이 다시 그린다)
      for (const o of objs()) if (Array.isArray(o.blocks)) { const ob = T.cmRemove(o.blocks, id); if (ob !== o.blocks) { o.blocks = ob; redo.add({ kind: "box", owner: o }); } }
    }
    if (out.length) S.deck.comments = out; else delete S.deck.comments;
    cmtMemo = null;
    for (const L of redo) { const e0 = L === "body" ? ed : cmtEditor(L); if (e0 && e0.redraw) e0.redraw(); }
  }
  /** 쪽 오른쪽 여백 · 범위 첫 줄 아래 끝(#cmtMarks 좌표). 표지가 없으면 null(위치 없음) · 아직 그려지지 않았으면 NaN(표지만 건너뛴다) */
  function cmtRect(an) {
    const id = an && an.cm; if (!id || !cmtMarked().has(id)) return null;
    const el = cmtEl(id), lay = $("#cmtMarks"); if (!el || !lay) return { x: NaN, y: NaN };
    const r = el.getClientRects()[0] || el.getBoundingClientRect(), L = lay.getBoundingClientRect(), sc = edScale(), paper = $("#paper");
    const pw = paper.getBoundingClientRect().width / sc, pr = parseFloat(getComputedStyle(paper).paddingRight) || 0;
    return { x: Math.round(pw - pr + 4), y: Math.round((r.bottom - L.top) / sc) };
  }
  function cmtLabel(an) {
    const id = an && an.cm, el = id ? cmtEl(id) : null;
    let tx = "";
    if (id && cmtMarked().has(id)) { tx = T.cmText(blocks(), id); for (const o of objs()) if (!tx && Array.isArray(o.blocks)) tx = T.cmText(o.blocks, id); }
    tx = String(tx || (an && an.quote) || "").split(T.OBJ).join("").replace(/\s+/g, " ").trim();
    const pg = el && geo && el.closest("#ed") ? `${elPos(el).page + 1}쪽 · ` : "";
    return `${pg}${tx ? `“${tx.length > 28 ? tx.slice(0, 28) + "…" : tx}”` : "문단"}`;
  }
  function cmtReveal(an) {
    const id = an && an.cm, el = cmtEl(id); if (!el) return;
    el.scrollIntoView({ block: "center", behavior: "smooth" });
    for (const L of cmtLists()) {
      const sp = T.cmSpan(L.blocks, id), e0 = sp ? cmtEditor(L) : null; if (!e0) continue;
      e0.focus(); e0.select(sp.a, sp.f); cur = e0;
      if (L.kind === "cell") S.cell = { tid: (cellEds.get(L.owner.id) || {}).tid, cid: L.owner.id }; else if (L.kind === "box") S.boxId = L.owner.id;
      return;
    }
  }
  /** 댓글 범위 칠하기 - 스레드마다 [data-cm~=id] 규칙(해결한 것은 '해결된 댓글 보기'일 때만 옅게 · 연 것 · 고른 것은 진하게 - 뒤 규칙이 이긴다) */
  function cmtPaint() {
    let showRes = false; try { showRes = localStorage.getItem("nexa-cmtResolved") === "1"; } catch (e) { /* 저장소 없음 */ }
    const sel = (ts) => ts.map((t) => `body:not(.printing) #paper [data-cm~="${CSS.escape(t.id)}"]`).join(","), bg = (c) => `{background-image:linear-gradient(${c},${c})}`;
    const ts = cmtThreads(), fid = CMT && CMT.current ? CMT.current() : null, res = ts.filter((t) => t.resolved), open = ts.filter((t) => !t.resolved), on = ts.filter((t) => t.id === fid);
    const css = (showRes && res.length ? sel(res) + bg("var(--cmt-bg-done)") : "") + (open.length ? sel(open) + bg("var(--cmt-bg)") : "") + (on.length ? sel(on) + bg("var(--cmt-bg-on)") : "");
    if (css === cmtCss) return;
    cmtCss = css;
    let st = document.getElementById("pg-cmt-css"); if (!st) { st = document.createElement("style"); st.id = "pg-cmt-css"; document.head.appendChild(st); }
    st.textContent = css ? `@media screen { ${css} }` : "";
  }
  function mountComments() {
    if (!window.NexaComments) return;
    CMT = NexaComments.mount({ host: "#sp-cmts", toast, api, adapter: {
      list: () => cmtThreads(),
      save: cmtSave,
      undo: (fn) => { snapshot("format"); fn(); afterChange(); },
      anchorFromSelection: cmtFromSel,
      anchorRect: cmtRect,
      reveal: cmtReveal,
      label: cmtLabel,
      scope: () => S.id, scopeLabel: () => "문서",
      layer: () => $("#cmtMarks"), scale: () => edScale(),
      order: (an) => { const p = cmtRect(an); return p && Number.isFinite(p.y) ? p.y : null; },  // 문서 위 → 아래
      showPanel: () => { if (document.body.classList.contains("noside")) showSide(true); if (SIDE) SIDE.showTab("cmts"); },
      onCount: (n) => { const c = $("#cmtCnt"); if (c) { c.textContent = n; c.hidden = !n; c.style.display = n ? "" : "none"; } cmtPaint(); },
      canComment: () => !!S.deck && !S.printing && !document.body.classList.contains("printing"),
    } });
  }
  /** 붙여넣는 블록의 댓글 표지 - 문서에 이미 있는 id 는 떼고(복사 = 복제 금지) · 스레드가 없는 id 는 떼고 · 잘라 낸 것(스레드는 있고 표지는 없음)만 남긴다 */
  const cmtPaste = (bs) => T.cmPaste(bs, cmtMarked(true), cmtThreads().map((t) => t.id));
  // ---------------------------------------------------------------- 옆 패널: 속성 · 요청 · 기록 · 변경(슬라이드·시트와 같은 구조)
  //   탭 전환 · 기록(자동 백업 → 되돌리기) · 변경(원장 - 확인함 · 최근 3개 표시 · 표시 끄기 · 묶음별 표시 · 직전으로)은 공용 nexa-side.js.
  //   여기는 페이지 고유의 일만: 그 자리로 가기(블록) · 변경 표시(블록에 파란 점선) · 기록의 문서로 바꾸기 · 속성 탭의 폼
  let SIDE = null, propsPend = false;
  const LSX = { get: (k, d) => { try { const v = localStorage.getItem("nexa-" + k); return v == null ? d : v; } catch (e) { return d; } },
    set: (k, v) => { try { if (v === "" || v == null) localStorage.removeItem("nexa-" + k); else localStorage.setItem("nexa-" + k, String(v)); } catch (e) { /* 기억 못 해도 그대로 */ } } };
  function bindSide() {
    bindColorMore();
    if (!window.NexaSide) return;
    SIDE = NexaSide.mount({
      api, toast, LS: LSX, prefix: "page", tab: TAB, id: () => S.id, title: () => S.deck.title || S.id, ready: () => !!S.deck && !S.gone,
      tabs: "#sideTabs", count: "#chgCnt", first: "reqs", unit: "블록", what: "문단·표·그림(블록)", how: "파란 점선", skip: ["blocks"],
      goto: (sid) => {
        const b = blockAt(sid), el = blockElOf(sid); if (!b || !el) return false;
        el.scrollIntoView({ block: "center", behavior: "smooth" });
        if (T.isText(b)) { cur = ed; ed.focus(); ed.select({ id: b.id, off: 0 }, { id: b.id, off: 0 }); }
        return true;
      },
      marks: (map) => { for (const el of $("#ed").children) el.classList.toggle("chg-on", !!el.dataset.id && map.has(el.dataset.id)); railBadgesSoon(); },
      restore: async (d, file) => {  // 기록의 문서로 - 실행 취소에 남기고, 저장은 원장에 action restore 로
        if (!d || d.kind !== "page" || !Array.isArray(d.blocks) || !d.blocks.length) { toast("기록을 읽지 못했습니다(페이지 문서가 아님)"); return false; }
        snapshot("restore"); S.deck = d; cur = ed; S.pick = null; pickObj(null);
        $("#docTitle").value = S.deck.title || "";
        layout(); ed.refresh(); decorateAll(); updTools(); sweepCells();
        S.dirty = true; stopSave(); S.saveMeta = { action: "restore", note: file }; await save(false);  // 병합 저장(DR-P23) - 그 사이 다른 창·AI 가 저장한 다른 곳은 남는다
        return true;
      },
      onTab: (t) => { if (t === "props") renderProps(true); },
    });
    const pp = $("#sp-props");
    pp.addEventListener("mousedown", (e) => { if (e.target.closest("button")) e.preventDefault(); });  // 단추를 눌러도 본문 선택을 잃지 않게(서식 막대와 같다)
    pp.addEventListener("click", onPropsClick);
    NexaShape.bindSize(pp);  // 크기 묶음(공용) - 🔗 비율 고정 기억 · 치는 동안 다른 쪽 · 배율 칸을 따라 보인다(저장은 onPropsChange)
    NexaShape.bindLink(pp, {  // 개체 링크 칸(공용 · 0.26.61) - 거른 값만 저장(빈 값 = 지움) · 문서 안 링크는 있는 책갈피 · 제목만 · [열기] = Ctrl+클릭과 같은 길
      target: (el) => { const po = el.closest("[data-po]"); return po ? po.dataset.po : null; }, get: (id) => objAt(id), locked: (id) => objLocked(id), toast,
      check: (v) => (v[0] === "#" && !P.refTarget(S.deck, v.slice(1)) ? "그런 책갈피 · 제목이 없습니다: " + v : ""),
      set: (id, v) => changeObj(id, (x) => NexaShape.setLink(x, v) || x), open: (v) => openObjLink(v),
    });
    pp.addEventListener("change", onPropsChange);
    pp.addEventListener("keydown", (e) => { e.stopPropagation(); if (e.key === "Enter" && e.target.tagName === "INPUT") { e.preventDefault(); e.target.blur(); } });
    pp.addEventListener("focusout", () => setTimeout(() => { if (propsPend && !pp.contains(document.activeElement)) renderProps(); }, 0));
    SIDE.start();
  }
  /** 속성 탭 - 고른 것(도형·글 상자 → 그림 블록 → 표 칸 → 문단)의 속성을 보이고 바로 고친다. 고치기는 서식 막대·메뉴와 같은 진입점(blockAttrs · changeBlock · changeObj)으로 */
  function renderProps(force) {
    if (S.csel && (cur === ed || !S.cell || S.cell.tid !== S.csel.tid)) clearCellRange();  // 표 밖으로 나가면 칸 범위를 푼다
    if (!SIDE || SIDE.tab() !== "props" || !S.deck || !ed) return;
    const box = $("#sp-props");
    if (!force && box.contains(document.activeElement)) { propsPend = true; return; }  // 고치는 중 - 칸을 떠날 때 다시 그린다
    propsPend = false;
    const o = S.obj ? objAt(S.obj) : null, pb = !o && S.pick ? blockAt(S.pick) : null, e0 = cur || ed, st = e0.state(), inCell = e0 !== ed;
    const ir = !o && !pb && e0.imageSel ? e0.imageSel(st.sel) : null;  // 글자처럼 놓인 그림 하나를 골랐다
    const b = !o && !pb && !ir && st.sel && !inCell ? blockAt(st.sel.f.id) : null;
    const seg = (attr, list, now) => `<div class="pseg">${list.map(([v, l]) => `<button data-${attr}="${esc(v)}" class="${v === now ? "on" : ""}">${esc(l)}</button>`).join("")}</div>`;
    const num = (k, v, step) => `<input type="number" step="${step || 0.5}" data-pn="${k}" value="${esc(v)}">`;
    let h = "";
    // 떠 있는 개체 공용 칸(세 편집기 같은 꼴 · 0.26.56): 크기 묶음(NexaShape.sizeRows - 너비 · 높이는 전처럼 data-pn) · 순서 그림 단추(NexaShape.orderRow - 메뉴의 objOrder 와 같은 함수 · 여럿 고르면 고른 것 모두)
    const ordSel = (id) => { const sel = OBJ ? OBJ.selection() : []; return sel.length > 1 && sel.includes(id) ? sel : [id]; };
    const ordRow = (id) => { const ids = ordSel(id); return NexaShape.orderRow({ attr: (how) => `data-po-ord="${how}"`, can: NexaShape.orderCan(objs().map((x) => ids.includes(x.id))) }); };
    const sizeAttr = (k) => (k === "w" || k === "h" ? `data-pn="${k}"` : `data-nxs="${k}"`);
    if (o && o.type === "image") {
      // 칸 차례: 위치 → 크기 묶음 → 순서 → 회전 → 모양(테두리) → 그림(효과 · 자르기 · 투명도) → 그림자 → 대체 텍스트 → 페이지 고유(배치 · 놓는 쪽)
      h += `<div class="sec" data-po-sec="1"><h3>그림 <span class="hint">떠 있는 그림</span>${NexaShape.lockBtn(!!o.locked)}</h3><div class="pp" data-po="${esc(o.id)}">
        <label>가로 위치</label>${num("x", r1(o.x))}<label>세로 위치</label>${num("y", r1(o.y))}
        <label>기준</label><div>${o.rel === "para" ? "문단(문단을 따라 움직임)" : "쪽"} <span class="hint">· mm</span></div>
        ${NexaShape.sizeRows({ w: r1(o.w), h: r1(o.h), crop: o.crop }, { unit: "mm", ed: "page", kind: "image", attr: sizeAttr, picture: true, nat: objNat(o.id) })}
        ${ordRow(o.id)}${NexaShape.alignRow({ ...pageAlignOpt(o.id), attr: (how) => `data-po-al="${how}"` })}
        ${NexaShape.rotRow(o, { rot: 'data-pn="rot"', disabled: !NexaShape.canTurn(o) })}
        ${NexaShape.rows(o, { kind: "image", tokens: [["accent", "강조"]], only: ["border"] })}${NexaShape.rows(o, { kind: "image", only: ["effect", "tone", "crop", "opacity"] })}${NexaShape.rows(o, { kind: "image", only: ["shadow", "alt"] })}
        ${NexaShape.linkRow(o, { placeholder: "https://… · #책갈피 · #제목 문단 id", title: "누르면 이동하는 주소 또는 문서 안 대상(#책갈피 이름 · #제목 문단 id) - 편집 중에는 Ctrl+클릭 또는 [열기] · DOCX 도 같은 링크" })}
        <label>배치</label>${seg("po-place", PLACES, placeOf(o))}
        ${placeOf(o) === "square" ? `<label>놓는 쪽</label>${seg("po-side", [["left", "왼쪽"], ["right", "오른쪽"]], o.side === "right" ? "right" : "left")}` : ""}
        <div class="full"><button class="chip sm" data-po-more="1" data-nx-keep="1">더 보기(메뉴)…</button> <button class="chip sm" data-po-del="1">지우기</button></div>
        <div class="full hint">끌어서 옮기고 모서리로 크기를 바꿉니다(비율 유지 · Shift 로 풀기). 글 뒤의 그림은 Alt+누르기로 고릅니다.</div></div></div>`;
    } else if (o) {
      const closed = NexaShape.CLOSED.includes(o.shape), name = (SHAPES.find((x) => x[0] === o.shape) || [])[1] || o.shape, ln = o.line === null ? null : o.line || {};
      const peers = shapePeers(o.id), isLn = lined(o), box = Array.isArray(o.blocks);  // 여럿이면 모양 칸은 같은 무리 모두에 - 값이 다른 칸은 '섞임'
      h += `<div class="sec" data-po-sec="1"><h3>${box ? "글 상자 · " : "도형 · "}${esc(name)}${NexaShape.lockBtn(!!o.locked)}</h3>${peers.length > 1 ? `<div class="hint multi-hint" style="margin-bottom:6px"><b>${peers.length}개 선택</b> - 채움 · 선 · 그림자 등 모양 칸은 고른 ${peers.length}개에 함께 적용(값이 다른 칸은 '섞임'). 위치 · 크기는 처음 고른 것만 · 순서는 고른 것 모두.</div>` : ""}<div class="pp" data-po="${esc(o.id)}">
        <label>가로 위치</label>${num("x", r1(o.x))}<label>세로 위치</label>${num("y", r1(o.y))}
        <label>기준</label><div>${o.rel === "para" ? "문단(문단을 따라 움직임)" : "쪽"} <span class="hint">· mm</span></div>
        ${NexaShape.sizeRows({ w: r1(o.w), h: r1(o.h) }, { unit: "mm", ed: "page", kind: box ? "text" : "shape", attr: sizeAttr, lock: isLn ? null : undefined, min: isLn ? 0 : 1, label: isLn ? "가로 × 세로" : "크기" })}
        ${ordRow(o.id)}${NexaShape.alignRow({ ...pageAlignOpt(o.id), attr: (how) => `data-po-al="${how}"` })}
        ${isLn ? `<label>기울기</label><label style="color:inherit"><input type="checkbox" data-pn="flip"${o.flip ? " checked" : ""}> 뒤집기(↗)</label>` : ""}
        ${isLn ? "" : NexaShape.rotRow(o, { disabled: !shapePeers(o.id).some(NexaShape.canTurn) })}${NexaShape.rows(o, { unit: "mm", tokens: [["accent", "강조"]], shape: SHAPES, shapeGroups: SHAPE_GROUPS, mixed: NexaShape.mixedOf(peers), no: ["rot"] })}
        ${box ? `<label>글 세로 정렬</label>${seg("po-va", [["top", "위"], ["middle", "가운데"], ["bottom", "아래"]], o.valign === "middle" || o.valign === "bottom" ? o.valign : "top")}` : ""}
        ${NexaShape.canLink(o) ? NexaShape.linkRow(o, { placeholder: "https://… · #책갈피 · #제목 문단 id", title: "누르면 이동하는 주소 또는 문서 안 대상(#책갈피 이름 · #제목 문단 id) - 편집 중에는 Ctrl+클릭 또는 [열기] · DOCX 도 같은 링크" }) : ""}
        <label>글과의 관계</label>${seg("po-z", [["", "글 앞"], ["behind", "글 뒤"]], o.z === "behind" ? "behind" : "")}
        <div class="full"><button class="chip sm" data-po-more="1" data-nx-keep="1">더 보기(메뉴)…</button> <button class="chip sm" data-po-del="1">지우기</button></div></div></div>`;
    } else if (pb && pb.type === "image") {
      h += `<div class="sec"><h3>그림</h3><div class="pp" data-pb="${esc(pb.id)}">
        <label>너비</label><input type="number" step="1" min="10" data-pbn="w" value="${Math.round(pb.w || 60)}">
        ${(() => { const im = blockElOf(pb.id) && blockElOf(pb.id).querySelector("img"); const ok = im && im.naturalWidth > 0 && im.naturalHeight > 0; if (im && !ok && !im.__nxNat) { im.__nxNat = true; im.addEventListener("load", () => { if (S.pick === pb.id) renderProps(); }, { once: true }); }
          return `<label>원본 크기</label><span class="hint" data-pic-nat="1" title="그림 파일의 픽셀 크기 - 문단처럼 놓인 그림은 너비만 고치고 높이는 비율대로">${ok ? `${im.naturalWidth} × ${im.naturalHeight} px` : "원본 크기 확인 중"}</span>`; })()}
        <label>배치</label>${seg("pb-place", PLACES, "inline")}
        <label>정렬</label>${seg("pb-align", [["left", "왼쪽"], ["center", "가운데"], ["right", "오른쪽"]], pb.align || "center")}
        <label>설명</label><input type="text" data-pbt="caption" value="${esc(pb.caption || "")}" placeholder="그림 설명(캡션)">
        <div class="full"><button class="chip sm" data-pb-fit="1">본문 너비에 맞춤</button> <button class="chip sm" data-pb-del="1">지우기</button></div></div></div>`;
    } else if (ir) {
      const im = ir.img || {};
      h += `<div class="sec"><h3>그림 <span class="hint">글자처럼</span></h3><div class="pp" data-pr="${esc(ir.id)}" data-pr-off="${ir.off}">
        <label>배치</label>${inCell ? `<div>글자처럼 <span class="hint">· 표 칸·글 상자 안의 그림은 글자처럼만</span></div>` : seg("pr-place", PLACES, "char")}
        <label>너비</label><input type="number" step="1" min="5" data-prn="w" value="${Math.round(+im.w || 0) || ""}" placeholder="원래 크기"><span class="hint">mm</span>
        <div class="full"><button class="chip sm" data-pr-del="1">지우기</button></div>
        <div class="full hint">글과 함께 줄을 따라 움직입니다. Delete·Backspace 로 지우고, 그림 앞뒤에서 글을 칩니다.</div></div></div>`;
    } else if (pb) {
      if (pb.type === "toc") h += `<div class="sec"><h3>목차</h3><div class="pp" data-toc="${esc(pb.id)}">
        <label>수준</label><select data-tocn="levels">${[1, 2, 3, 4, 5, 6].map((n) => `<option value="${n}"${n === (pb.levels || 3) ? " selected" : ""}>제목 1~${n}</option>`).join("")}</select>
        <label>제목 글</label><input type="text" data-tocn="title" maxlength="100" value="${esc(pb.title === undefined ? "목차" : pb.title)}" placeholder="비우면 제목 없음">
        <div class="full hint">항목 · 쪽 번호는 제목 문단에서 저절로 만들어집니다(갱신 단추 없음). 항목을 누르면 그 제목으로 갑니다. Del 로 지웁니다.</div></div></div>`;
      else h += `<div class="sec"><h3>${esc(blockBrief(pb))}</h3><div class="hint">이 블록은 고칠 속성이 없습니다. Del 로 지웁니다.</div></div>`;
    } else if (b || inCell) {
      const style = b ? b.style || "body" : "", align = b ? b.align || P.styleOf(S.deck, b.style).align || "left" : "";
      const cc = inCell ? curCell() : null;
      if (cc) h += tableProps(cc, seg);
      h += `<div class="sec"><h3>${inCell ? "표 칸의 문단" : b.type === "table" ? "표" : "문단"}${b && T.isText(b) ? ` <span class="hint">${T.length(b.runs)}자</span>` : ""}</h3><div class="pp">
        ${b && T.isText(b) ? `<label>스타일</label><select data-pa="style">${Object.entries(S.deck.styles).map(([k, v]) => `<option value="${esc(k)}"${k === style ? " selected" : ""}>${esc(v.name || k)}</option>`).join("")}</select>` : ""}
        <label>정렬</label>${seg("pa-align", [["left", "왼쪽"], ["center", "가운데"], ["right", "오른쪽"], ["justify", "양쪽"], ["distribute", "배분"]], align)}
        ${b && T.isText(b) ? `<label>줄 간격</label><select data-pa="line">${NexaFormat.options(NexaFormat.LINES, "기본", b.line)}</select>
        <label>바탕</label>${moreColor(seg("pa-fill", withNow([["", "없음"], ["#e6e6e6", "회색"], ["#fff59d", "노랑"], ["#e3f2fd", "하늘"]], b.fill || ""), b.fill || ""), "pa-fill", b.fill)}
        <label>목록</label>${seg("pa-list", [["", "없음"], ["bullet", "글머리"], ["number", "번호"], ["check", "확인란"]], (b.list && b.list.kind) || "")}` : ""}
        ${b && T.isText(b) && b.list && !inCell ? `<div class="full"><button class="chip sm" data-li-dlg="1" title="번호 꼴 · 시작 값 · 이어 매기기 · 새로 시작 · 글머리 모양">목록 서식…</button></div>` : ""}
        ${b && T.isText(b) ? `<div class="full"><button class="chip sm" data-pa-dlg="1" title="간격 · 줄 간격(고정 · 최소) · 들여쓰기 · 첫 줄 · 쪽 나눔 규칙">문단 서식…</button></div>` : ""}
        </div>${inCell ? `<div class="hint" style="margin-top:8px">${cc ? "칸에서 오른쪽 단추 메뉴로도 같은 일을 할 수 있습니다." : "행·열·합치기는 칸에서 오른쪽 단추 메뉴."}</div>` : ""}</div>`;
    } else h += `<div class="sec"><h3>선택 없음</h3><div class="hint">문단·그림·도형을 고르면 그 속성이 여기에 보입니다.</div></div>`;
    const pg = S.deck.page || {}, cols = (pg.columns || {}).count || 1, colw = colWLabel(pg.columns || {});
    h += `<div class="sec"><h3>문서</h3><div class="pp"><label>용지</label><div>${esc(pg.size || "A4")} · ${pg.orient === "landscape" ? "가로" : "세로"}</div><label>쪽 수</label><div>${S.pages || 1}쪽</div><label>단</label><div>${cols}단${colw ? ` <span class="hint">(너비 ${colw})</span>` : ""}</div>
      <div class="full"><button class="chip sm" data-pd-setup="1">쪽 설정…</button></div></div></div>`;
    box.innerHTML = h;
    if (o && o.locked) NexaShape.lockPanel(box.querySelector("[data-po-sec]"), true);  // 잠긴 개체 - 자물쇠 단추만 남기고 칸을 끈다(0.26.58 · 세 편집기 같다)
  }
  function onPropsClick(e) {
    const t = e.target.closest("button"); if (!t) return;
    const d = t.dataset, po = t.closest("[data-po]"), pb = t.closest("[data-pb]"), pr = t.closest("[data-pr]");
    if (d.nxLockb) { const ps = t.closest("[data-po-sec]"), pp = ps && ps.querySelector("[data-po]"); if (pp) objLock(pp.dataset.po); return; }  // 자물쇠 단추(머리 오른쪽 - 패널 머리는 [data-po] 밖)
    if (d.pdSetup) return pageSetup();
    if (d.paDlg) return paraDialog();
    if (d.liDlg) return listDialog();
    if (pr) {  // 글자처럼 놓인 그림 - 지우기 · 배치 바꾸기(본문 문단만)
      const at = { id: pr.dataset.pr, off: +pr.dataset.prOff }, e0 = cur || ed;
      if (d.prDel) e0.setImage(at, null);
      else if (d.prPlace && e0 === ed) runToPlace(at, d.prPlace);
      updTools(); return renderProps(true);
    }
    if (po) {
      const id = po.dataset.po, o = objAt(id); if (!o) return;
      const set = (patch) => changeObj(id, (x) => { const y = { ...x, ...patch }; for (const k of Object.keys(y)) if (y[k] === undefined) delete y[k]; return y; });
      const ln = o.line === null ? null : o.line || {};
      if (d.poPlace) placeImage(id, d.poPlace);
      else if (d.poSide) set({ side: d.poSide === "right" ? "right" : undefined });
      else if (d.poFill !== undefined) changeObj(id, (x) => {  // 채움 색을 바꿔도 투명도(#RRGGBBAA 의 끝 두 자리)는 남긴다
        const y = { ...x }, aa = /^#[0-9a-f]{6}([0-9a-f]{2})$/i.exec(x.fill || "");
        if (!d.poFill) delete y.fill; else y.fill = d.poFill + (aa && /^#[0-9a-f]{6}$/i.test(d.poFill) ? aa[1] : "");
        return y;
      });
      else if (d.poLc !== undefined) changeObj(id, (x) => {  // 선 색을 바꿔도 투명도(끝 두 자리)는 남긴다 - 기본 검정은 #333333 으로 적어 붙인다
        const l = { ...(x.line || {}) }, aa = /^#[0-9a-f]{6}([0-9a-f]{2})$/i.exec(l.c || ""), c = d.poLc || "";
        if (aa && (!c || /^#[0-9a-f]{6}$/i.test(c))) l.c = (c || "#333333") + aa[1]; else if (c) l.c = c; else delete l.c;
        return { ...x, line: l };
      });
      else if (d.poDash !== undefined) set({ line: d.poDash === "none" ? null : { ...(ln || {}), dash: d.poDash } });
      else if (d.poLw !== undefined) set({ line: { ...(ln || {}), w: +d.poLw } });
      else if (d.poZ !== undefined) set({ z: d.poZ || undefined });
      else if (d.poOrd) { const sel = OBJ ? OBJ.selection() : []; objOrder(sel.length > 1 && sel.includes(id) ? sel : id, d.poOrd); }  // 순서 그림 단추 - 메뉴와 같은 함수(여럿 고르면 고른 것 모두 · 바뀌는 것이 없으면 아무것도 하지 않는다)
      else if (d.poAl) alignObjs(d.poAl, id);  // 맞춤 줄(공용 alignRow) - 메뉴 '맞춤 ›' · 기능 찾기와 같은 함수
      else if (d.poVa) objValign(id, d.poVa);  // 글 상자의 글 세로 정렬 - 메뉴와 같은 함수
      else if (d.nxs === "natural") objNatural(id);  // 크기 묶음의 [원래 크기] = 메뉴의 '원래 크기'(배율 100%)
      else if (d.poMore) { const r = t.getBoundingClientRect(); return objMenu(id, { x: r.left, y: r.bottom }); }
      else if (d.poDel) changeObj(id, () => null);
      return renderProps(true);
    }
    if (pb) {
      const id = pb.dataset.pb;
      if (d.pbPlace) { if (d.pbPlace === "char") blockToRun(id); else if (d.pbPlace !== "inline") imageToObject(id, d.pbPlace); }
      else if (d.pbAlign) changeBlock(id, (x) => { const y = { ...x }; if (d.pbAlign === "center") delete y.align; else y.align = d.pbAlign; return y; });
      else if (d.pbFit) changeBlock(id, (x) => ({ ...x, w: Math.round(S.box.cw) }));
      else if (d.pbDel) changeBlock(id, () => null);
      return renderProps(true);
    }
    if (t.closest("[data-pt]")) { tablePropClick(d); updTools(); return renderProps(true); }
    const now = cur || ed;
    if (d.paAlign) now.blockAttrs({ align: d.paAlign === "left" ? null : d.paAlign });
    else if (d.paFill !== undefined) now.blockAttrs({ fill: d.paFill || null });
    else if (d.paList !== undefined) { const b0 = now === ed && now.state().sel ? blockAt(now.state().sel.f.id) : null; const k0 = (b0 && b0.list && b0.list.kind) || ""; if (b0 && k0 !== d.paList) setList(d.paList || k0); }  // setList 는 같은 종류를 다시 고르면 끈다 - "없음" = 지금 종류를 한 번 더
    else return;
    updTools(); renderProps(true);
  }
  function onPropsChange(e) {
    const t = e.target, d = t.dataset, po = t.closest("[data-po]"), pb = t.closest("[data-pb]"), pr = t.closest("[data-pr]"), tc = t.closest("[data-toc]");
    if (po && objLocked(po.dataset.po)) { toast(LOCK_SAY); return renderProps(true); }  // 잠긴 개체의 칸(꺼 두지만 다른 길로 와도)
    if (tc && d.tocn) {  // 목차 - 수준(1~6 · 3 이면 필드를 뺀다) · 제목 글("목차" 면 필드를 뺀다 · 빈 글 = 제목 없음). 고유 data-toc · data-tocn(표 속성 data-pt · data-ptn 과 겹치지 않게) + 블록 종류 확인
      const tb = blockAt(tc.dataset.toc); if (!tb || tb.type !== "toc") return;
      const v = d.tocn === "levels" ? +t.value : String(t.value).trim().slice(0, 100);
      return changeBlock(tb.id, (x) => { if (x.type !== "toc") return x; const y = { ...x }; if (d.tocn === "levels") { if (v === 3) delete y.levels; else y.levels = v; } else if (v === "목차") delete y.title; else y.title = v; return y; });
    }
    if (pr && d.prn) {  // 글자처럼 놓인 그림의 너비(mm) - 높이가 있으면 비율대로 같이
      const v = +t.value, at = { id: pr.dataset.pr, off: +pr.dataset.prOff }, e0 = cur || ed, hit = e0.imageSel({ a: at, f: { id: at.id, off: at.off + 1 } });
      if (!hit || !isFinite(v) || v <= 0) return;
      const im = { ...hit.img }, w = Math.max(5, Math.min(S.box.cw, r1(v)));
      if (+im.h > 0 && +im.w > 0) im.h = r1(im.h * w / im.w);
      im.w = w; e0.setImage(at, im);
    }
    else if (po && d.pn === "lw") { const v = +t.value; if (!isFinite(v)) return; changeObj(po.dataset.po, (x) => ({ ...x, line: { ...(x.line || {}), w: Math.max(0, Math.min(20, Math.round(v * 100) / 100)) } })); }  // 선 굵기(pt) - 숫자로
    else if (po && d.pn === "lalpha") {  // 선 투명도(%) - 채움과 같은 표기(색의 끝 두 자리 = 불투명도). 색이 없으면(기본 검정) #333333 에 붙인다
      const v = +t.value; if (!isFinite(v)) return;
      changeObj(po.dataset.po, (x) => {
        if (x.line === null) return x;
        const l = { ...(x.line || {}) }, m = /^#([0-9a-f]{6})([0-9a-f]{2})?$/i.exec(l.c || "#333333"); if (!m) return x;
        const a = Math.round((1 - Math.max(0, Math.min(100, v)) / 100) * 255);
        if (a >= 255) { if (m[1].toLowerCase() === "333333" ) delete l.c; else l.c = "#" + m[1]; } else l.c = "#" + m[1] + a.toString(16).padStart(2, "0");
        return { ...x, line: l };
      });
    }
    else if (po && d.pn === "falpha") {  // 채움 투명도(%) - 0 = 불투명. 색의 끝 두 자리(불투명도)로 적는다(슬라이드와 같은 표기)
      const v = +t.value; if (!isFinite(v)) return;
      changeObj(po.dataset.po, (x) => { const m = /^#([0-9a-f]{6})([0-9a-f]{2})?$/i.exec(x.fill || ""); if (!m) return x; const a = Math.round((1 - Math.max(0, Math.min(100, v)) / 100) * 255); return { ...x, fill: "#" + m[1] + (a >= 255 ? "" : a.toString(16).padStart(2, "0")) }; });
    }
    else if (po && d.pn === "opacity") {  // 그림 투명도(%) - 0 = 불투명 → opacity(0~1 · 1 이면 지운다)
      const v = +t.value; if (!isFinite(v)) return;
      changeObj(po.dataset.po, (x) => { const y = { ...x }, op = Math.round((1 - Math.max(0, Math.min(100, v)) / 100) * 100) / 100; if (op < 1) y.opacity = op; else delete y.opacity; return y; });
    }
    else if (po && d.pn === "rot") { const v = +t.value; if (!isFinite(v)) return; changeObj(po.dataset.po, (x) => { const y = { ...x }, r = ((Math.round(v * 10) / 10) % 360 + 360) % 360; if (r) y.rot = r; else delete y.rot; return y; }); }  // 회전(도 · 시계 방향) - 0 이면 지운다
    else if (po && d.pn === "radius") { const v = +t.value; if (!isFinite(v)) return; changeObj(po.dataset.po, (x) => ({ ...x, radius: Math.max(0, Math.min(r1(Math.min(x.w, x.h) / 2), r1(v))) })); }  // 둥근 모서리(mm) - 짧은 변의 반까지
    else if (po && (d.pn === "w" || d.pn === "h") && t.closest(".nx-sz") && t.closest(".nx-sz").querySelector(".nx-lock input:checked")) {  // 크기 묶음 🔗 비율 고정 - 지금 비율로 다른 쪽도(한 번에 · 실행 취소 한 단계)
      const v = +t.value; if (!isFinite(v) || v <= 0) return;
      changeObj(po.dataset.po, (x) => { const n = NexaShape.lockedSize({ w: x.w, h: x.h }, d.pn, v, { digits: 1, min: 1 }); return n ? { ...x, w: n.w, h: n.h } : x; });
    }
    else if (po && (d.nxs === "psx" || d.nxs === "psy")) {  // 그림 배율(원본 대비 % - 자른 뒤 기준) → 크기(mm) · 비율 고정이면 두 쪽 같은 %(시트 그림과 같은 계산 · 원본은 화면의 img - 문서에 적지 않는다)
      const id = po.dataset.po, o0 = objAt(id), nat = o0 && objNat(id), base = nat && NexaObjects.naturalSize(nat.nw, nat.nh, o0.crop, { unit: "mm", digits: 1 });
      if (!base) { toast("그림 파일을 아직 읽지 못했습니다 - 잠시 뒤 다시 해 주세요"); return renderProps(true); }
      const lk = po.querySelector(".nx-lock input"), n = NexaObjects.sizeAtScale({ w: o0.w, h: o0.h }, base, d.nxs === "psx" ? "x" : "y", +t.value, lk ? lk.checked : NexaShape.lockOn("page", "image"), { digits: 1, min: 1 });
      if (!n || (n.w === o0.w && n.h === o0.h)) return renderProps(true);  // 바뀌는 것이 없으면 실행 취소 단계를 만들지 않는다
      changeObj(id, (x) => ({ ...x, w: n.w, h: n.h }));
    }
    else if (po && d.pn === "flip") objFlip(po.dataset.po, !!t.checked);  // 선의 기울기 뒤집기 - 메뉴와 같은 함수
    else if (po && d.pn) { const v = +t.value; if (!isFinite(v)) return; const k = d.pn, lim = k === "w" || k === "h" ? Math.max(k === "h" ? 0 : 1, v) : v; changeObj(po.dataset.po, (x) => ({ ...x, [k]: r1(lim) })); }
    else if (pb && d.pbn) { const v = +t.value; if (!isFinite(v)) return; changeBlock(pb.dataset.pb, (x) => ({ ...x, w: Math.max(10, Math.min(S.box.cw, Math.round(v))) })); }
    else if (pb && d.pbt) { const v = t.value.trim(); changeBlock(pb.dataset.pb, (x) => { const y = { ...x }; if (v) y.caption = v; else delete y.caption; return y; }); }
    else if (t.closest("[data-pt]") && (d.ptn || d.ptt)) tablePropInput(d, t.value);
    else if (d.pa === "style") fmtEd().blockAttrs({ style: t.value === "body" ? null : t.value });
    else if (d.pa === "line") fmtEd().blockAttrs({ line: t.value ? +t.value : null });
    else return;
    updTools(); propsPend = true;
  }
  /** 요청 패널 - 배선은 공용 컴포넌트(nexa-reqpanel.js - 시트와 같이 쓴다). 여기서는 페이지에만 있는 것: 대상 = 고른 블록들 · 패널 여닫기 */
  async function bindRequests() {
    if (!window.NexaReqPanel) return;
    PANEL = NexaReqPanel.mount({
      api, toast, openMenu, esc, base: BASE, deckId: () => S.id, state: S, target: PAGE_TARGET, ready: () => !!S.deck,
      buildBody: () => { const ids = reqBlocks(), body = { slide: ids[0] || null }; if (ids.length) { body.element = ids[0]; if (ids.length > 1) body.elements = ids.slice(0, 50); } return body; },
      beforeSend: async () => { stopSave(); if (S.dirty) await save(); },  // 세션이 지금 화면 내용을 보고 고치게 먼저 저장
      emptyText: () => "최근 요청이 없습니다<br>문단을 고르고 위에 적어 보내세요.",
      onRender: (info) => { $("#sideBtn").title = "오른쪽 패널 접기/펴기 (Ctrl+\\)" + (info.open ? ` · 열린 AI 요청 ${info.open}건` : ""); railBadgesSoon(); reqMarks(); },
      onDeckChanged: () => poll(),
    });
    if (!PANEL) return;
    SESS = PANEL.SESS; RQ = PANEL.RQ;
    // 오른쪽 패널 접기/펴기 - 슬라이드(#rightBtn · Ctrl+\)와 같은 단추·같은 단축키. 펴면 접기 전에 보던 탭 그대로
    const toggleSide = () => showSide(document.body.classList.contains("noside"));
    $("#sideBtn").onclick = toggleSide;
    document.addEventListener("keydown", (e) => { if ((e.ctrlKey || e.metaKey) && !e.altKey && e.key === "\\") { e.preventDefault(); toggleSide(); } });
    $("#reqWhole").addEventListener("change", renderReqTarget);
    $("#side .compose").addEventListener("focusin", renderReqTarget); $("#side .compose").addEventListener("focusout", () => setTimeout(renderReqTarget, 0));
    document.addEventListener("selectionchange", trackReqSel);
    await PANEL.load(); renderReqTarget();
  }

  // ---------------------------------------------------------------- 링크 · 찾기/바꾸기
  async function setLink() {
    const e0 = cur || ed, st = e0.state(); if (!st.sel) return;
    if (st.sel.a.id === st.sel.f.id && st.sel.a.off === st.sel.f.off) { toast("링크를 걸 글을 먼저 고르세요"); return; }
    const url = await askSel(e0, "링크 주소(비우면 링크를 풉니다)", st.marks.link || "https://", { title: "링크" }); if (url === null) return;
    const u = url.trim();
    if (u && u[0] === "#" && !P.refTarget(S.deck, u.slice(1))) { toast("그런 책갈피 · 제목이 없습니다: " + u, 4000); return; }  // 문서 안 링크(#책갈피 · #제목 문단 id)
    if (u && u[0] !== "#" && !/^(https?:|mailto:)/i.test(u)) { toast("http(s):// · mailto: 로 시작하는 주소나 #책갈피만 걸 수 있습니다", 4000); return; }
    e0.setMark("link", u || null);
  }
  // ---------------------------------------------------------------- 각주(PG-105) - 글 조각의 fn(각주 글). 번호는 문서 순서, 글은 그 참조가 놓인 쪽의 아래
  const FN = { cache: new Map() };
  /** 각주 한 줄의 높이(px) - 쪽 나눔이 자리를 내줄 때 쓴다. 본문 너비에 그려 재고 (글 + 자릿수)로 기억한다 */
  function noteH(span) {
    const key = (span.dataset.fnn || "0").length + "|" + S.box.cw + "|" + span.dataset.fn;
    if (!FN.cache.has(key)) {
      const m = $("#fnMeasure"); m.style.width = S.box.cw + "mm"; m.innerHTML = "";
      const d = document.createElement("div"); d.className = "pg-fnote"; const s = document.createElement("sup"); s.textContent = span.dataset.fnn || "0"; d.append(s, span.dataset.fn); m.appendChild(d);
      FN.cache.set(key, d.getBoundingClientRect().height / edScale()); if (FN.cache.size > 2000) FN.cache.clear();
    }
    return FN.cache.get(key);
  }
  const noteSep = () => (geo ? geo.mm : 3.78) * 2.5;  // 구분선 + 위아래 틈(mm 2.5)
  /** 각주 번호를 문서 순서로 다시 매긴다(쪽 나눔 전에 - 번호 자릿수가 줄 나눔에 든다) */
  function numberNotes() {
    let k = 0; for (const sp of $$("#ed [data-fn]")) { if (sp.closest(".pg-headrep")) continue; const v = String(++k); if (sp.dataset.fnn !== v) sp.dataset.fnn = v; }
    // 미주 - 번호 i, ii …(문서 순서 = 본문 DOM 순서: 본문 문단 · 표의 행·칸) · 문서 끝 묶음의 글도 다시(블록 객체가 그대로라 편집기가 요소를 다시 만들지 않는다)
    let e = 0; for (const sp of $$("#ed [data-en]")) { if (sp.closest(".pg-headrep, .pg-endnotes")) continue; const v = P.roman(++e); if (sp.dataset.enn !== v) sp.dataset.enn = v; }
    const box = $("#ed > .pg-endnotes");
    if (box) { const key = JSON.stringify(P.endnoteList(S.deck).map((x) => x.text)); if (box._key !== key) { P.fillEndnotes(box, S.deck); box._key = key; } }
    // 자동 목차 - 항목(제목 문단의 글 · 수준)은 쪽 나눔 전에 다시 만든다(높이가 바뀌는 것). 쪽 번호는 쪽 나눔이 끝난 뒤 tocPages 가 채운다
    for (const el of $$("#ed > .pg-toc")) { const b = blockAt(el.dataset.id); if (b && b.type === "toc") P.fillToc(el, S.deck, b); }
    // 필드(캡션 번호 · 상호 참조 글) - 대상 문단의 글이 바뀌어도 필드가 든 문단은 다시 그려지지 않으므로 여기서 문서 전체를 보고 채운다(쪽 번호 참조는 쪽 나눔 뒤 tocPages)
    P.fillFields($("#ed"), S.deck, tocLast);
  }
  /** 목차 쪽 번호(쪽 나눔이 끝날 때마다 - onPages) - 제목 블록 요소가 놓인 쪽(종이 좌표 / 쪽 걸음) → 쪽 번호 글(시작 번호 · 꼴 = pageLabel).
   *  번호 칸은 폭이 고정이라 번호를 채워도 목차 높이는 그대로다 - 흐름을 다시 돌지 않는다. 그래도 높이가 달라지면(긴 번호 꼴 등) 한 번만 더 흐르고,
   *  거기서도 달라지면 그 결과로 둔다(tocAgain - 최대 2회 · 무한 반복 없음) */
  let tocAgain = 0, tocLast = null;  // tocLast = 마지막으로 매긴 목차 쪽 번호 {제목 블록 id: 글} - DOCX 내보내기가 서버로 보낸다(P.tocExportBody)
  function tocPages() {
    const boxes = $$("#ed > .pg-toc"), refs = P.pageRefTargets(S.deck); if ((!boxes.length && !refs.length) || !geo || !S.box) return;
    const pr = $("#paper").getBoundingClientRect(), z = pr.width / (S.box.w * geo.mm) || 1, step = S.box.h * geo.mm + geo.gap, pages = {};
    for (const id of [...(boxes.length ? P.tocEntries(S.deck, 6).map((e) => e[0]) : []), ...refs]) {  // 목차 항목 + 쪽 번호 상호 참조의 대상(표 칸 안 문단도 - 되풀이된 머리 행 사본은 빼고)
      const el = [...$$(`#ed [data-id="${CSS.escape(id)}"]`)].find((x) => !x.closest(".pg-headrep")); if (!el) continue;
      pages[id] = pageLabel(Math.max(0, Math.floor((el.getBoundingClientRect().top - pr.top) / z / step + 1e-6)));
    }
    tocLast = pages;
    P.fillFields($("#ed"), S.deck, pages);  // 쪽 번호 참조 - 값 글이 짧아 흐름을 다시 돌리지 않는다(목차와 같은 규칙)
    const h0 = boxes.map((b) => b.offsetHeight); let n = 0;
    for (const box of boxes) n += P.setTocPages(box, pages);
    const grew = boxes.some((b, k) => b.offsetHeight !== h0[k]);
    if (grew && tocAgain < 1) { tocAgain++; flow.schedule(); } else if (!n || !grew) tocAgain = 0;
  }
  /** 목차 항목 누르기 - 그 제목 문단으로 가서 커서를 머리에 둔다(목차 고르기는 푼다) */
  function goHeading(id) {
    const el = $(`#ed > [data-id="${CSS.escape(id)}"]`); if (!el) return;
    S.pick = null; markPick(); cur = ed; el.scrollIntoView({ block: "center" }); ed.focus(); ed.select({ id, off: 0 }, { id, off: 0 });
  }
  /** 목차 넣기 - 커서 문단 뒤에(쪽 나누기와 같은 자리 규칙 · 뒤에 빈 문단 하나) */
  function insertToc(levels) {
    const s = ed.selection(); if (!s || cur !== ed) { toast("본문에 커서를 두고 넣으세요"); return; }
    const i = blocks().findIndex((b) => b.id === s.f.id); if (i < 0) return;
    snapshot("enter");
    const tc = { id: newId(), type: "toc", ...(levels !== 3 ? { levels } : {}) }, p = { id: newId(), type: "p", runs: [] };
    S.deck.blocks = [...blocks().slice(0, i + 1), tc, p, ...blocks().slice(i + 1)];
    ed.refresh({ a: { id: p.id, off: 0 }, f: { id: p.id, off: 0 } }); afterChange();
  }
  // ---------------------------------------------------------------- 책갈피 · 문서 안 링크 · 상호 참조 · 캡션 번호(Word 충실도 3-1)
  //   책갈피 = 문단 bm · 문서 안 링크 = 글 조각 link "#대상" · 상호 참조 = 필드 조각 ref {to, show} · 캡션 번호 = 필드 조각 seq(이름). 대상 = 책갈피 이름 또는 제목 문단 id
  const bodyBlock = (id) => { for (const b of P.bodyBlocks(S.deck)) if (b.id === id) return b; return null; };
  const brief = (t) => (t.length > 30 ? t.slice(0, 30) + "…" : t || "(빈 문단)");
  /** 갈 수 있는 곳 - 책갈피(문서 순서) + 책갈피 없는 제목 문단(제목 1~6) [{to, label}] */
  function refTargets() {
    const out = [], seen = new Set(), seqs = P.seqNumbers(S.deck);
    for (const b of P.bodyBlocks(S.deck)) if (typeof b.bm === "string" && !seen.has(b.bm)) { seen.add(b.bm); out.push({ to: b.bm, label: `책갈피 ${b.bm} - ${brief(P.blockText(S.deck, b, seqs))}` }); }
    for (const [id, lv, t] of P.tocEntries(S.deck, 6)) { const b = blockAt(id); if (!b || typeof b.bm === "string") continue; out.push({ to: id, label: `${"  ".repeat(lv - 1)}제목 ${lv} · ${brief(t)}` }); }
    return out;
  }
  /** 대상으로 가기 - 그 문단을 화면 가운데로 · 본문 맨 위 문단이면 커서를 머리에 */
  function goRef(to) {
    const t = P.refTarget(S.deck, to); if (!t) { toast("가리키는 책갈피 · 제목이 없습니다: " + to); return; }
    if (blockAt(t.id)) { goHeading(t.id); return; }
    const el = [...$$(`#ed [data-id="${CSS.escape(t.id)}"]`)].find((x) => !x.closest(".pg-headrep")); if (el) el.scrollIntoView({ block: "center" });
  }
  /** 커서 문단에 책갈피를 단다 · 바꾼다 · 뗀다(빈 이름 = 떼기) - 문단 하나에 하나 · 문서 안에서 겹치지 않게 */
  async function setBookmark() {
    const e0 = cur || ed, st = e0.state(), sel = st.sel; if (!sel || sel.a.id !== sel.f.id) { toast("책갈피는 문단 하나에 커서를 두고 답니다"); return; }
    const b = bodyBlock(sel.f.id); if (!b) { toast("본문 · 표 칸의 문단에만 책갈피를 달 수 있습니다"); return; }
    const name = await askSel(e0, "책갈피 이름(글자 · 숫자 · _ · 40자 이하 · 비우면 뗍니다) - 문서 안 링크 · 상호 참조가 이 문단을 가리킵니다", b.bm || "", { title: "책갈피" }); if (name === null) return;
    const n = name.trim();
    if (n && !P.BM_RE.test(n)) { toast("책갈피 이름은 글자나 _ 로 시작하고 글자 · 숫자 · _ 만 씁니다(40자 이하)", 4000); return; }
    const other = n ? P.bookmarks(S.deck)[n] : null; if (other && other !== b.id) { toast(`'${n}' 책갈피가 이미 다른 문단에 있습니다`, 4000); return; }
    e0.blockAttrs({ bm: n || null });
  }
  /** 고른 글에 문서 안 링크(#대상)를 건다 */
  function setInnerLink(to) {
    const e0 = cur || ed, st = e0.state(); if (!st.sel || (st.sel.a.id === st.sel.f.id && st.sel.a.off === st.sel.f.off)) { toast("링크를 걸 글을 먼저 고르세요"); return; }
    e0.setMark("link", "#" + to);
  }
  /** 커서 자리에 필드 조각(상호 참조 · 캡션 번호)을 넣는다 - 앞 글(label)이 있으면 그 글 뒤에 */
  function putField(f, label, range) {
    const e0 = cur || ed; if (!range) { toast("넣을 자리에 커서를 두세요"); return; }
    if (label) { e0.typeText(label, range); e0.insertField(f); } else e0.insertField(f, range);
  }
  function xrefMenu(anchor) {
    const e0 = cur || ed, range = e0.state().sel, list = refTargets(), none = [{ label: "책갈피 · 제목 문단이 없습니다", disabled: true }];
    const pick = (fn) => (list.length ? list.map((x) => ({ label: x.label, act: () => fn(x.to) })) : none);
    openMenu(anchor, [
      { h: "삽입 - 목차 · 기호 · 책갈피 · 문서 안 링크 · 상호 참조 · 캡션 번호" },
      ...(window.NexaCmd && NexaCmd.ready() ? [{ label: "모두 보기 · 찾기…", act: () => NexaCmd.insert(anchor) }, "-"] : []),  // 공용 넣기 패널(nexa-cmd.js - 표 · 그림 · 도형 · 각주 · 링크 · 댓글까지 · 시트 · 슬라이드 ＋ 넣기와 같은 것). 도구줄에 단추를 더하지 않는다(넓은 창 예산 - toolbar_prio_check · tbprio ①)
      { label: "기호…", act: () => symbolPick(anchor) },  // 기호 창(공용 NexaSymbols) - 도구줄 Ω 단추를 이 메뉴로 합침
      { label: "목차 넣기", sub: [[2, "제목 1~2"], [3, "제목 1~3 (기본)"], [4, "제목 1~4"], [6, "제목 1~6"]].map(([n, t]) => ({ label: t, act: () => insertToc(n) })) },  // 목차 단추를 이 메뉴로 합침(도구줄 자리)
      "-",
      { label: "책갈피…", act: setBookmark },
      { label: "문서 안 링크", sub: pick((to) => setInnerLink(to)) },
      { label: "상호 참조 - 글", sub: pick((to) => putField({ ref: { to } }, "", range)) },
      { label: "상호 참조 - 쪽 번호", sub: pick((to) => putField({ ref: { to, show: "page" } }, "", range)) },
      "-",
      { label: "캡션 번호 - 그림 n", act: () => putField({ seq: "그림" }, "그림 ", range) },
      { label: "캡션 번호 - 표 n", act: () => putField({ seq: "표" }, "표 ", range) },
    ]);
  }
  // ---------------------------------------------------------------- 기능 찾기 · 넣기 패널(공용 nexa-cmd.js) - 실행은 도구줄 · 메뉴가 부르던 함수 그대로(새 동작 없음)
  //   넣기(ins) = 넣기 패널(도구줄 '넣기' 메뉴 맨 위 '모두 보기 · 찾기…')의 묶음 · 나머지는 기능 찾기(Alt+Q · 🔍 · ⋯ 맨 위)에서만. 못 쓰는 것은 흐리게 + 까닭(표 칸 안 · 칸 밖)
  const WHY_BODY = "본문에서(표 칸 밖)", WHY_CELL = "표 칸에 커서를 둔 뒤";
  /** 자리를 잡아 뜨는 메뉴(표 고르기 · 다단 · 상호 참조 · 기호)의 기준 - 보이는 그 도구 단추 → 넣기(data-act=xref) 단추 → ⋯ 더보기 */
  const cmdAnchor = (act) => [`#tools [data-act="${act}"]`, `#tools [data-act="xref"]`, "#moreBtn"].map((q) => $(q)).find((b) => b && b.getClientRects().length && b.getBoundingClientRect().width > 0) || $("#moreBtn");
  /** 도구줄 단추를 누른 것과 같은 길(⋯ 넘침 창 안에 있어도 - 도구줄의 click 위임이 받는다) */
  const tool = (sel) => { const b = $(`#tools ${sel}`); if (b) b.click(); };
  const PAGE_SHAPE_ICON = { rect: "▭", round: "▢", ellipse: "◯", line: "╱", arrow: "→", "bracket-l": "[", "bracket-r": "]", "brace-l": "{", "brace-r": "}" };
  function pageCommands() {
    const inBody = () => (cur || ed) === ed, inCell = () => !!curCell(), sel = () => (cur || ed).state().sel;
    const lines = (what) => { const c = S.cell; if (!c) return; focusCellById(c.cid); tableLines(c.tid, c.cid, what); };
    const cellDo = (fn) => { const c = S.cell; if (!c) return; focusCellById(c.cid); fn(c.tid, c.cid); };
    const G_INS = "넣기 · ";
    const ins = [
      { id: "ins:table", ins: "표", icon: "▦", label: "표 넣기…", kw: "table 표 격자 grid", disabled: () => !inBody(), why: WHY_BODY, run: () => tablePicker(cmdAnchor("table")) },
      { id: "ins:image", ins: "그림", icon: "🖼", label: "그림 넣기…", kw: "image picture photo 그림 사진 파일", run: () => $("#inImage").click() },
      { id: "ins:textbox", ins: "도형", icon: "▤", label: "글 상자", kw: "text box textbox 글상자 글 상자 도형 shape", run: () => insertObj("rect", true) },
      ...NexaShape.kindList("page").map(([k, l]) => ({ id: "ins:shape:" + k, ins: "도형", icon: PAGE_SHAPE_ICON[k] || "▭", label: l, kw: `도형 shape ${k}${k === "arrow" ? " 화살표 arrow 선 line" : k === "line" ? " 선 line" : ""}`, run: () => insertObj(k) })),
      { id: "ins:break", ins: "쪽", icon: "⤓", label: "쪽 나누기", key: "Ctrl+Enter", kw: "page break 쪽 나누기 페이지", disabled: () => !inBody(), why: WHY_BODY, run: () => insertBreak() },
      { id: "ins:cols", ins: "쪽", icon: "▥", label: "다단…", kw: "columns 단 다단 구역 section", disabled: () => !inBody(), why: WHY_BODY, run: () => colsMenu(cmdAnchor("cols")) },
      { id: "ins:toc", ins: "참조", icon: "☰", label: "목차 넣기", kw: "toc table of contents 목차 차례", run: () => insertToc(3) },
      { id: "ins:bookmark", ins: "참조", icon: "🔖", label: "책갈피…", kw: "bookmark 책갈피", run: () => setBookmark() },
      { id: "ins:xref", ins: "참조", icon: "↪", label: "상호 참조 · 문서 안 링크…", kw: "cross reference xref 상호 참조 문서 안 링크 캡션", run: () => xrefMenu(cmdAnchor("xref")) },
      { id: "ins:capFig", ins: "참조", icon: "①", label: "캡션 번호 - 그림 n", kw: "caption figure 캡션 그림 번호", run: () => putField({ seq: "그림" }, "그림 ", sel()) },
      { id: "ins:capTbl", ins: "참조", icon: "①", label: "캡션 번호 - 표 n", kw: "caption table 캡션 표 번호", run: () => putField({ seq: "표" }, "표 ", sel()) },
      { id: "ins:symbol", ins: "글", icon: "Ω", label: "기호…", kw: "symbol 기호 특수 문자 화살표 수학 통화 원문자", run: () => symbolPick(cmdAnchor("xref")) },
      { id: "ins:fn", ins: "글", icon: "¹", label: "각주", kw: "footnote 각주", run: () => setFn() },
      { id: "ins:en", ins: "글", icon: "ⁱ", label: "미주", kw: "endnote 미주", run: () => setEn() },
      { id: "ins:link", ins: "글", icon: "🔗", label: "링크…", key: "Ctrl+K", kw: "link hyperlink 링크 주소", run: () => setLink() },
      { id: "ins:ruby", ins: "글", icon: "ᵃ", label: "윗주", kw: "ruby 윗주 읽는 법", run: () => setRuby() },
      { id: "ins:gloss", ins: "글", icon: "▤", label: "낱말 풀이 표", kw: "gloss 낱말 풀이", disabled: () => !inBody(), why: WHY_BODY, run: () => glossTable() },
      ...(CMT ? [{ id: "ins:comment", ins: "검토", icon: "💬", label: "새 댓글", key: "Ctrl+Alt+M", kw: "comment 댓글 메모", disabled: () => !!CMT.menuItem().disabled, why: "댓글을 달 수 있는 자리에서", run: () => CMT.menuItem().act() }] : []),
    ].map((c) => ({ group: G_INS + c.ins, ...c }));
    const cmds = [
      // 문서
      { id: "save", group: "문서", label: "저장", key: "Ctrl+S", kw: "save 저장", run: () => save() },
      { id: "undo", group: "문서", label: "실행 취소", key: "Ctrl+Z", kw: "undo 되돌리기", run: () => undo() },
      { id: "redo", group: "문서", label: "다시 실행", key: "Ctrl+Y", kw: "redo", run: () => redo() },
      { id: "setup", group: "문서", label: "쪽 설정 · 머리말 · 꼬리말 · 쪽 번호…", kw: "page setup paper margin header footer page number 용지 여백 방향 머리말 꼬리말 쪽 번호", run: () => pageSetup() },
      { id: "find", group: "문서", label: "찾기", key: "Ctrl+F", kw: "find search 찾기 검색", run: () => openFind(false) },
      { id: "replace", group: "문서", label: "찾기·바꾸기", key: "Ctrl+H", kw: "find replace 찾기 바꾸기", run: () => openFind(true) },
      { id: "count", group: "문서", label: "글자 수 세기", kw: "word count characters 글자 수 낱말 수", run: () => countDialog() },
      { id: "print", group: "문서", label: "인쇄…", key: "Ctrl+P", kw: "print pdf 인쇄", run: () => window.print() },
      { id: "docx", group: "문서", label: "Word 문서 (.docx) 내보내기", kw: "export word docx 내보내기", run: () => doExport(false) },
      { id: "pdfWord", group: "문서", label: "PDF 내보내기 (Word 로 변환)", kw: "export pdf 내보내기", run: () => doExport(true) },
      { id: "pdfChrome", group: "문서", label: "PDF 내보내기 (화면 그대로)", kw: "export pdf chrome 내보내기 화면", run: () => doExport(true, "chrome") },
      // 서식
      { id: "paint", group: "서식", label: "서식 복사", kw: "format painter 서식 복사 붓", run: () => paintClick() },
      { id: "paintKeep", group: "서식", label: "서식 복사 - 계속(여러 곳에)", kw: "format painter keep 서식 복사 계속", run: () => paintDbl() },
      { id: "clearFmt", group: "서식", label: "서식 지우기", kw: "clear format 서식 지우기", run: () => tool('[data-act="clear"]') },
      { id: "styles", group: "서식", label: "스타일 관리…", kw: "style styles 스타일 문단 스타일", run: () => styleDialog() },
      { id: "para", group: "서식", label: "문단 서식…", kw: "paragraph spacing indent 문단 간격 줄 간격 들여쓰기", run: () => paraDialog() },
      { id: "chars", group: "서식", label: "글자 서식…", kw: "character font underline spacing 글자 밑줄 자간 대문자", run: () => charDialog() },
      { id: "listfmt", group: "서식", label: "목록 서식…", kw: "list numbering bullet 목록 번호 매기기 글머리", run: () => listDialog() },
      { id: "bullet", group: "서식", label: "글머리 기호", kw: "bullet list 글머리 목록", disabled: () => !inBody(), why: WHY_BODY, run: () => setList("bullet") },
      { id: "number", group: "서식", label: "번호 매기기", kw: "numbered list 번호 목록", disabled: () => !inBody(), why: WHY_BODY, run: () => setList("number") },
      { id: "check", group: "서식", label: "확인란", kw: "checkbox check list 확인란 체크", disabled: () => !inBody(), why: WHY_BODY, run: () => setList("check") },
      { id: "indent", group: "서식", label: "들여쓰기", key: "Tab", kw: "indent 들여쓰기", disabled: () => !inBody(), why: WHY_BODY, run: () => shiftLevel(1) },
      { id: "outdent", group: "서식", label: "내어쓰기", key: "Shift+Tab", kw: "outdent 내어쓰기", disabled: () => !inBody(), why: WHY_BODY, run: () => shiftLevel(-1) },
      { id: "shade", group: "서식", label: "문단 음영", kw: "shading 음영 회색 상자", run: () => tool('[data-act="shade"]') },
      // 표(커서가 표 칸에 있을 때)
      { id: "rowAbove", group: "표", label: "위에 행 넣기", kw: "table row insert above 표 행 넣기", disabled: () => !inCell(), why: WHY_CELL, run: () => lines("row-above") },
      { id: "rowBelow", group: "표", label: "아래에 행 넣기", kw: "table row insert below 표 행 넣기", disabled: () => !inCell(), why: WHY_CELL, run: () => lines("row-below") },
      { id: "colLeft", group: "표", label: "왼쪽에 열 넣기", kw: "table column insert left 표 열 넣기", disabled: () => !inCell(), why: WHY_CELL, run: () => lines("col-left") },
      { id: "colRight", group: "표", label: "오른쪽에 열 넣기", kw: "table column insert right 표 열 넣기", disabled: () => !inCell(), why: WHY_CELL, run: () => lines("col-right") },
      { id: "rowDel", group: "표", label: "행 지우기", kw: "table row delete 표 행 지우기 삭제", disabled: () => !inCell(), why: WHY_CELL, run: () => lines("row-del") },
      { id: "colDel", group: "표", label: "열 지우기", kw: "table column delete 표 열 지우기 삭제", disabled: () => !inCell(), why: WHY_CELL, run: () => lines("col-del") },
      { id: "rowUp", group: "표", label: "행 위로 옮기기", key: "Alt+Shift+↑", kw: "table row move up 표 행 옮기기", disabled: () => !inCell(), why: WHY_CELL, run: () => cellDo((t, c) => moveRow(t, c, -1)) },
      { id: "rowDown", group: "표", label: "행 아래로 옮기기", key: "Alt+Shift+↓", kw: "table row move down 표 행 옮기기", disabled: () => !inCell(), why: WHY_CELL, run: () => cellDo((t, c) => moveRow(t, c, 1)) },
      { id: "colL", group: "표", label: "열 왼쪽으로 옮기기", key: "Alt+Shift+←", kw: "table column move left 표 열 옮기기", disabled: () => !inCell(), why: WHY_CELL, run: () => cellDo((t, c) => moveCol(t, c, -1)) },
      { id: "colR", group: "표", label: "열 오른쪽으로 옮기기", key: "Alt+Shift+→", kw: "table column move right 표 열 옮기기", disabled: () => !inCell(), why: WHY_CELL, run: () => cellDo((t, c) => moveCol(t, c, 1)) },
      { id: "evenRows", group: "표", label: "행 높이 고르게", kw: "table even rows 행 높이 고르게", disabled: () => !inCell(), why: WHY_CELL, run: () => cellDo((t, c) => evenRows(t, c)) },
      { id: "tableText", group: "표", label: "표를 글로(칸 = 탭)", kw: "table to text 표 글 변환", disabled: () => !inCell(), why: WHY_CELL, run: () => cellDo((t) => tableToText(t)) },
      // 보기 · 도움말
      { id: "behind", group: "보기", label: "글 뒤로 보낸 개체 고르기 - Alt+클릭", kw: "behind text object select alt click 글 뒤 개체 고르기", run: () => toast("글 뒤로 보낸 도형 · 그림은 Alt 를 누른 채 누르면 고릅니다", 4000) },
      { id: "rail", group: "보기", label: "쪽 미리보기 보이기/숨기기", key: "Ctrl+Shift+\\", kw: "page preview rail thumbnail 쪽 미리보기", run: () => toggleRail() },
      { id: "side", group: "보기", label: "오른쪽 패널 보이기/숨기기", key: "Ctrl+\\", kw: "panel side 오른쪽 패널", run: () => $("#sideBtn").click() },
      { id: "zoomFit", group: "보기", label: "폭 맞춤", key: "Ctrl+0", kw: "zoom fit width 확대 폭 맞춤", run: () => { $("#selZoom").value = "fit"; applyZoom("fit"); } },
      ...(window.NexaPrefs ? [{ id: "prefs", group: "보기", label: "옵션…", kw: "options preferences settings 옵션 설정 성능", run: () => NexaPrefs.open() }] : []),
      { id: "resetLayout", group: "보기", label: "편집기 화면 배치 초기화", kw: "reset layout 배치 초기화", run: () => resetPageLayout() },
      { id: "help", group: "도움말", label: "단축키 도움말", key: "F1", kw: "help shortcuts 단축키", run: () => NexaKeys.show() },
    ];
    const lkIds = S.obj ? (OBJ && OBJ.selection().includes(S.obj) ? OBJ.selection() : [S.obj]).filter((x) => objAt(x)) : [];
    const flIds = lkIds.filter((x) => NexaShape.canTurn(objAt(x)));  // 뒤집을 수 있는 것(닫힌 도형 · 글 상자 · 그림 - 선 · 화살표 · 잠긴 것 뺌 · 0.26.59)
    return [...ins, ...cmds, ...NexaShape.alignCommands({ ...pageAlignOpt(S.obj), group: "개체" }),
      NexaShape.lockCommand({ n: lkIds.length, on: !!S.obj && objLocked(S.obj), run: () => objLock(S.obj) }),
      ...NexaShape.lineCommands({ nDash: lkIds.filter((x) => { const o = objAt(x); return o && o.type !== "image" && !!o.shape && !objLocked(x); }).length, nArrow: lkIds.filter((x) => { const o = objAt(x); return o && NexaShape.isLine(o) && !objLocked(x); }).length, run: (w) => { document.body.classList.remove("noside"); const tab = $("#sideTabs [data-stab=props]"); if (tab) tab.click(); renderProps(true); NexaShape.lineFocus($("#sp-props"), w); } }),  // 선 모양… · 화살촉…(0.26.62 - 세 편집기 같은 id lineDash · arrowHeads)
      ...NexaShape.fxCommands({ nTone: lkIds.filter((x) => { const o = objAt(x); return o && o.type === "image" && !objLocked(x); }).length, nFx: lkIds.filter((x) => { const o = objAt(x); return o && (o.type === "image" || NexaShape.canFx(o)) && !objLocked(x); }).length, run: (w) => { document.body.classList.remove("noside"); const tab = $("#sideTabs [data-stab=props]"); if (tab) tab.click(); renderProps(true); NexaShape.fxFocus($("#sp-props"), w); } }),  // 그림 톤… · 효과…(0.26.63 - 세 편집기 같은 id picTone · objEffect)
      NexaShape.linkCommand({ n: S.obj && NexaShape.canLink(objAt(S.obj)) && !objLocked(S.obj) ? 1 : 0, run: () => objLinkFocus() }),  // 개체 링크…(0.26.61 - 세 편집기 같은 id objLink · 속성 탭의 링크 칸으로)
      ...NexaShape.flipCommands({ n: flIds.length, run: (k) => changeObjs(flIds, (x) => NexaShape.apply(x, "flip" + k, "toggle")) })];  // 뒤집기(0.26.59 - 고른 것마다 제자리에서 · 세 편집기 같은 id flipH · flipV) · 잠금 / 잠금 풀기(0.26.58 - 세 편집기 같은 이름 · id lock)  // 맞춤: 왼쪽 … 세로 간격 같게(0.26.57 - 세 편집기 같은 8개)
  }
  /** 화면 배치 초기화 - ⋯ 더보기 · 기능 찾기가 같이 쓴다 */
  function resetPageLayout() { try { ["nexaPageSide", "nexaPageSideW", "nexaPageRail", "nexaPageRailW"].forEach((k) => localStorage.removeItem(k)); } catch (err) { /* 저장소 없음 */ } location.reload(); }
  /** 기호 넣기(공용 NexaSymbols 창) - 고를 때마다 지금 커서 자리에(고른 글은 바뀐다) · 창은 열어 둔다 */
  function symbolPick(anchor) {
    if (!window.NexaSymbols) return;
    if (NexaSymbols.isOpen()) { NexaSymbols.close(); return; }
    NexaSymbols.open(anchor, { onPick: (ch) => { const e0 = cur || ed; if (!e0.state().sel) { toast("넣을 자리에 커서를 두세요"); return; } e0.typeText(ch); } });
  }
  const tocMenu = (anchor) => openMenu(anchor, [{ h: "목차 넣기 - 제목 문단에서 자동으로" }, ...[[2, "제목 1~2"], [3, "제목 1~3 (기본)"], [4, "제목 1~4"], [6, "제목 1~6"]].map(([n, t]) => ({ label: t, act: () => insertToc(n) }))]);
  /** 쪽마다 그 쪽에 참조가 있는 각주를 본문 아래에 그린다(쪽 나눔이 끝날 때마다) */
  /** 단 사이 구분선(구역의 columns.line) - 쪽 나눔이 알려 준 자리(본문 좌표)에 세로선을 그린다. 가림막 층(#covers)에 둬서 인쇄의 쪽 사본에도 그대로 나온다 */
  function drawColLines(lines) {
    const layer = $("#covers"), host = $("#ed"); for (const x of layer.querySelectorAll(".pg-colline")) x.remove();
    for (const l of lines || []) {
      const d = document.createElement("div"); d.className = "pg-colline";
      d.style.left = host.offsetLeft + l.x + "px"; d.style.top = host.offsetTop + l.top + "px"; d.style.height = Math.max(0, l.bottom - l.top) + "px"; layer.appendChild(d);
    }
  }
  function drawNotes() {
    const layer = $("#fnotes"); layer.replaceChildren(); if (!geo) return;
    const box = S.box, sheet = box.h * geo.mm + geo.gap, by = new Map(), top0 = $("#ed").getBoundingClientRect().top, z = edScale();
    for (const sp of $$("#ed [data-fn]")) {
      if (sp.closest(".pg-headrep")) continue;
      const rs = sp.getClientRects(), r = rs[rs.length - 1]; if (!r) continue;
      const k = Math.max(0, Math.floor(((r.top - top0) / z + 1) / (geo.H + geo.G)));
      if (!by.has(k)) by.set(k, []); by.get(k).push(sp);
    }
    for (const [k, list] of by) {
      const d = document.createElement("div"); d.className = "pg-fnotes"; d.dataset.page = k + 1;
      d.style.left = box.l + "mm"; d.style.width = box.cw + "mm"; d.style.top = `calc(${k * sheet}px + ${box.h - box.b}mm)`;
      for (const sp of list) {
        const n = document.createElement("div"); n.className = "pg-fnote"; const s = document.createElement("sup"); s.textContent = sp.dataset.fnn || ""; n.append(s);
        if (sp._fnr) { const w = document.createElement("span"); T.fillRuns(w, T.noteRuns(sp._fnr), ctx); if (w.lastChild && w.lastChild.tagName === "BR") w.lastChild.remove(); n.append(w); } else n.append(sp.dataset.fn);  // 서식 있는 각주 글(fnr)
        d.appendChild(n);
      }
      layer.appendChild(d);
    }
  }
  /** 각주 달기·고치기·떼기 - 고른 글 뒤(선택이 비었으면 커서 앞 글자 뒤)에 번호를 단다 */
  async function setFn() {
    const e0 = cur || ed, st = e0.state(); if (!st.sel) return;
    let { a, f } = st.sel;
    if (a.id === f.id && a.off === f.off) {
      if (a.off < 1) { toast("각주를 달 글자 뒤에 커서를 두거나 글을 고르세요"); return; }
      a = { id: f.id, off: f.off - 1 }; e0.select(a, f);
    }
    const cur0 = e0.state().marks.fn || "";
    const t = await askSel(e0, cur0 ? "각주 글(비우면 각주를 뗍니다)" : "각주 글", cur0, { title: "각주" }); if (t === null) return;
    e0.setMark("fn", t.trim().slice(0, 2000) || null);
    e0.select(f, f);
  }
  // ---------------------------------------------------------------- 미주(PG-105) - 글 조각의 en(미주 글). 번호 i, ii … 문서 순서, 글은 본문 맨 끝의 묶음 블록 {type: "endnotes"}
  //   묶음은 편집기가 맞춘다(syncEndnotes - afterChange 안): en 이 하나라도 있으면 맨 끝에 하나, 없으면 뺀다. 사용자가 고르거나 지울 수 없다(지워져도 다음 맞춤 때 다시 생긴다)
  /** 미주 묶음을 맞춘다 - 바꿨으면 true(본문 편집기를 다시 그려야 한다) */
  function syncEndnotes() {
    if (!S.deck || !Array.isArray(S.deck.blocks)) return false;
    const bs = S.deck.blocks, has = P.endnoteList(S.deck).length > 0, at = bs.map((b, k) => (b && b.type === "endnotes" ? k : -1)).filter((k) => k >= 0);
    const lastText = bs.length > 1 && T.isText(bs[bs.length - 2]);
    if (has ? at.length === 1 && at[0] === bs.length - 1 && lastText : !at.length) return false;
    const rest = bs.filter((b) => !(b && b.type === "endnotes"));
    if (has) {
      if (!rest.length || !T.isText(rest[rest.length - 1])) rest.push(newPara());  // 묶음 앞에 칠 자리(문단)가 늘 있게 - 표·그림으로 끝나는 문서
      const used = new Set(rest.map((b) => b.id));
      rest.push(at.length ? bs[at[0]] : { id: used.has("endnotes") ? rid("en") : "endnotes", type: "endnotes" });  // 같은 id - 두 창이 따로 만들어도 병합에서 하나가 된다
    }
    S.deck.blocks = rest.length ? rest : [newPara()];
    return true;
  }
  /** 미주를 단 자리들(문서 순서 - P.endnoteList 와 같은 순서) - [{cell, i, from, to, text}] (cell = 표 칸 객체 | null(본문)) */
  function enRefs() {
    const out = [];
    const scan = (b, i, cell) => { if (!T.isText(b)) return; let pos = 0; for (const r of b.runs) { if (r.en) out.push({ cell, i, from: pos, to: pos + r.t.length, text: r.en }); pos += r.t.length; } };
    blocks().forEach((b, i) => {
      if (b.type === "table") { for (const row of b.rows || []) for (const c of row.cells || []) (c.blocks || []).forEach((x, j) => scan(x, j, c)); }
      else scan(b, i, null);
    });
    return out;
  }
  /** 미주 달기·고치기·떼기 - 각주(setFn)와 같은 흐름. 본문과 표 칸에서만(글 상자·머리말 안의 미주는 Word 가 받지 않는다) */
  async function setEn() {
    const e0 = cur || ed, st = e0.state(); if (!st.sel) return;
    if (e0 !== ed && ![...cellEds.values()].some((x) => x.ce === e0)) { toast("미주는 본문과 표 칸에서만 달 수 있습니다"); return; }
    let { a, f } = st.sel;
    if (a.id === f.id && a.off === f.off) {
      if (a.off < 1) { toast("미주를 달 글자 뒤에 커서를 두거나 글을 고르세요"); return; }
      a = { id: f.id, off: f.off - 1 }; e0.select(a, f);
    }
    const cur0 = e0.state().marks.en || "";
    const t = await askSel(e0, cur0 ? "미주 글(비우면 미주를 뗍니다) - 문서 끝에 모입니다" : "미주 글 - 문서 끝에 모입니다", cur0, { title: "미주" }); if (t === null) return;
    e0.setMark("en", t.trim().slice(0, 2000) || null);
    e0.select(f, f);
  }
  /** 묶음의 k 번째 미주를 고친다(빈 글이면 그 미주를 뗀다 = 그 조각의 en 을 뺀다) */
  async function editEndnote(k) {
    const ref = enRefs()[k]; if (!ref) return;
    const t = await ask(`미주 ${P.roman(k + 1)} 글(비우면 미주를 뗍니다)`, ref.text, { title: "미주" }); if (t === null) return;
    const v = t.trim().slice(0, 2000) || null; if (v === ref.text) return;
    snapshot("format");
    if (ref.cell) {
      ref.cell.blocks = ref.cell.blocks.map((b, i) => (i === ref.i ? { ...b, runs: T.setMark(b.runs, ref.from, ref.to, "en", v) } : b));
      const ce = cellEds.get(ref.cell.id); if (ce) ce.ce.redraw();
    } else S.deck.blocks = blocks().map((b, i) => (i === ref.i ? { ...b, runs: T.setMark(b.runs, ref.from, ref.to, "en", v) } : b));
    ed.redraw(); afterChange();
  }

  /** 낱말 풀이 표(단어 아래 주석 - D-P01 의 추천안: Word 에서 그대로 나가는 방식) - 커서가 있는 문단을 낱말마다 한 칸인 테두리 없는 표로 바꾼다.
   *  윗줄 = 낱말(글자 서식 유지), 아랫줄 = 뜻을 적을 빈 칸(캡션 스타일). 한 줄에 다 못 넣는 문장은 낱말 수·글자 수로 끊어 표 여러 개로 잇는다 */
  function glossTable() {
    const s = ed.selection(); if (!s) return;
    const i = blocks().findIndex((b) => b.id === s.f.id), b = blocks()[i];
    if (!b || !T.isText(b)) { toast("낱말 풀이 표로 바꿀 문단에 커서를 두세요"); return; }
    const text = T.text(b.runs), words = [];
    for (const m of text.matchAll(/\S+/g)) words.push({ from: m.index, to: m.index + m[0].length, len: [...m[0]].reduce((a, ch) => a + (ch.charCodeAt(0) > 0x2e7f ? 2 : 1), 0) });
    if (words.length < 2) { toast("낱말이 둘 이상인 문단에서 쓸 수 있습니다"); return; }
    const size = b.size || P.styleOf(S.deck, b.style).size || 10.5, room = Math.max(20, Math.floor(S.box.cw / (size * 0.3528 * 0.56)));  // 한 줄에 들어가는 반각 글자 수(어림)
    const rows = []; let cur = [], used = 0;
    for (const w of words) { const need = w.len + 3; if (cur.length && (cur.length >= 12 || used + need > room)) { rows.push(cur); cur = []; used = 0; } cur.push(w); used += need; }
    if (cur.length) rows.push(cur);
    const cell = (blocksIn) => ({ id: rid("c"), blocks: blocksIn });
    const tables = rows.map((ws) => ({ id: rid("t"), type: "table", border: "none", cols: ws.map((w) => w.len + 3), rows: [
      { id: rid("r"), cells: ws.map((w) => cell([{ id: rid("p"), type: "p", runs: T.slice(b.runs, w.from, w.to).map((r) => { const o = { ...r }; delete o.fn; delete o.en; return o; }), ...(b.style ? { style: b.style } : {}) }])) },
      { id: rid("r"), cells: ws.map(() => cell([{ id: rid("p"), type: "p", style: S.deck.styles.caption ? "caption" : undefined, align: "left", runs: [] }].map((x) => { if (!x.style) delete x.style; return x; }))) }] }));
    snapshot("format");
    const next = blocks()[i + 1], tail = next && T.isText(next) ? [] : [newPara()];
    const nb = [...blocks().slice(0, i), ...tables, ...tail, ...blocks().slice(i + 1)];
    reanchor(S.deck.blocks, nb); S.deck.blocks = nb;
    ed.refresh(); afterChange();
    const first = document.querySelector(`[data-id="${tables[0].rows[1].cells[0].id}"] .pg-cell`); if (first) first.focus();
  }
  /** 윗주 - 고른 글 위에 작은 글을 단다(비우면 뗀다). 줄 간격이 좁으면 윗줄과 겹치므로 그 문단의 줄 간격이 2 보다 작으면 2 로 넓힌다 */
  async function setRuby() {
    const e0 = cur || ed, st = e0.state(); if (!st.sel) return;
    if (st.sel.a.id === st.sel.f.id && st.sel.a.off === st.sel.f.off) { toast("윗주를 달 글을 먼저 고르세요"); return; }
    const t = await askSel(e0, "윗주(비우면 뗍니다)", st.marks.ruby || "", { title: "윗주" }); if (t === null) return;
    const v = t.trim().slice(0, 60);
    e0.setMark("ruby", v || null);
    if (v && e0 === ed) {
      const b = blockAt(st.sel.f.id), line = b && (b.line !== undefined ? b.line : P.styleOf(S.deck, b.style).line || 1.6);
      if (b && line < 2) { ed.select(st.sel.a, st.sel.f); ed.blockAttrs({ line: 2 }); }
    }
  }
  // 찾기·바꾸기 - 창은 공용(search.js NexaSearch.box · 세 화면 같은 모양 · 같은 규칙 - DR-P34~P37). 여기는 페이지 어댑터: 본문 문단을 훑고 · 그 글을 고르고 · 서식을 이으며 바꾼다
  /** 본문 문단의 일치 목록(문서 순서) - 일치 하나가 한 항목 [{id, from, to, ord}]. 표 칸 안은 [모두 바꾸기]만 다룬다 */
  function findHits(fx) {
    const out = [];
    blocks().forEach((b, i) => {
      if (!T.isText(b)) return;
      for (const [from, to] of fx.spans(T.text(b.runs))) out.push({ id: b.id, from, to, ord: [i, from] });
    });
    return out;
  }
  function findShow(h) {
    cur = ed; ed.select({ id: h.id, off: h.from }, { id: h.id, off: h.to });
    const el = document.querySelector(`#ed > [data-id="${h.id}"]`); if (el) el.scrollIntoView({ block: "center" });
  }
  /** 일치들을 바꾼다 → 바꾼 일치 수(실행 취소 한 번). 그 자리의 서식을 잇고, 뒤에서부터 바꿔 앞의 위치가 밀리지 않게. 글이 그 사이 달라져 일치가 그 자리에 없으면 건너뛴다.
   *  all(모두 바꾸기)이면 표 칸 안의 문단도 - 표 블록을 새로 만들어 갈아 끼운다 */
  function findReplace(hs, repl, fx, ex, all) {
    const live = hs.filter((h) => { const b = blockAt(h.id); return b && T.isText(b) && fx.spans(T.text(b.runs)).some(([f0, t0]) => f0 === h.from && t0 === h.to); });
    let n = 0, bs = blocks();
    if (live.length) {
      snapshot("format");
      for (const h of live.slice().sort((p, r) => (p.id === r.id ? r.from - p.from : 0))) bs = bs.map((b) => (b.id === h.id ? { ...b, runs: T.replaceText(b.runs, h.from, h.to, repl) } : b));
      n = live.length;
    }
    if (all) {
      bs = bs.map((b) => {
        if (b.type !== "table") return b;
        let hit = 0;
        const rows = b.rows.map((r) => ({ ...r, cells: r.cells.map((c) => ({ ...c, blocks: (c.blocks || []).map((x) => {
          if (!T.isText(x)) return x;
          let runs = x.runs; const at = fx.spans(T.text(runs));
          for (const [i, j] of at.reverse()) { runs = T.replaceText(runs, i, j, repl); hit++; }
          return at.length ? { ...x, runs } : x;
        }) })) }));
        if (!hit) return b;
        if (!n) snapshot("format");
        n += hit; return { ...b, rows };
      });
    }
    if (!n) return 0;
    S.deck.blocks = bs; cur = ed; ed.refresh(); afterChange();
    return n;
  }
  const FIND = NexaSearch.box({
    key: "page-find", pos: { top: 92, right: 24 }, refocus: false,
    hits: findHits, show: findShow, replace: findReplace,
    // 커서 자리 - 처음에는 커서(선택의 끝) 뒤의 첫 것부터
    cursor: (dir) => { const sel = ed.selection(); if (!sel) return [0, dir > 0 ? -1 : Infinity]; const i = blocks().findIndex((b) => b.id === sel.f.id); return [Math.max(0, i), sel.f.off - (dir > 0 ? 0.5 : 0)]; },
    // 미리 채우기(DP-P57) - 한 문단 안에서 고른 글로 덮어쓴다
    seed: () => { const st = ed.state(); if (!(st.sel && st.sel.a.id === st.sel.f.id && st.sel.a.off !== st.sel.f.off)) return null; const b = blockAt(st.sel.a.id); return b ? T.text(b.runs).slice(Math.min(st.sel.a.off, st.sel.f.off), Math.max(st.sel.a.off, st.sel.f.off)) : null; },
    onClose: () => ed.focus(),
  });
  /** 찾기 상자를 연다 - replace = 바꾸기 줄도(Ctrl+H · 도구줄 · 메뉴), 아니면 찾기만(Ctrl+F) */
  function openFind(replace) { FIND.open(replace !== false); }

  /** 나누기 넣기 - 쪽(기본) · 단("column" - 다음 단으로) · 구역("section" + columns - 여기서부터 단 수를 바꾼다) */
  function insertBreak(kind, columns) {
    const s = ed.selection(); if (!s) return;
    const i = blocks().findIndex((b) => b.id === s.f.id); if (i < 0) return;
    snapshot("enter");
    const br = { id: newId(), type: "break", kind: typeof kind === "string" ? kind : "page", ...(columns ? { columns } : {}) }, p = { id: newId(), type: "p", runs: [] };
    S.deck.blocks = [...blocks().slice(0, i + 1), br, p, ...blocks().slice(i + 1)];
    ed.refresh({ a: { id: p.id, off: 0 }, f: { id: p.id, off: 0 } }); afterChange();
  }

  // ---------------------------------------------------------------- 서식 막대
  function updTools() {
    if (!ed) return;
    const e0 = cur || ed, st = e0.state(), inCell = e0 !== ed, b = st.sel ? (inCell ? null : blockAt(st.sel.f.id)) : null;
    NexaFormat.sync($("#fmtMarks"), st.marks);
    const align = b && (b.align || P.styleOf(S.deck, b.style).align || "left");
    for (const el of $$("#tools [data-align]")) el.classList.toggle("on", !!b && el.dataset.align === align);
    for (const el of $$("#tools [data-list]")) el.classList.toggle("on", !!(b && b.list && b.list.kind === el.dataset.list));
    $("#selStyle").value = (b && T.isText(b) && (b.style || "body")) || "body";
    { const ss = $("#selSize"), sv = st.marks.size ? String(st.marks.size) : ""; if (sv && ![...ss.options].some((o) => o.value !== "" && +o.value === +sv)) ss.innerHTML = NexaFormat.options(NexaFormat.SIZES, "크기", +sv); ss.value = sv; NexaFormat.syncSize(ss); }  // 목록에 없는 크기(가져온 문서의 13pt 등)도 보이게 · 숫자 칸 맞춤
    { const fv = NexaFormat.roleIn(st.marks.font || ""), fs = $("#selFont"); if (fv && ![...fs.options].some((o) => o.value === fv)) fillFontSel(fv); fs.value = fv; }  // 목록에 없는 글꼴(가져온 문서)도 보이게 · 문서의 title = 제목 글꼴(heading)
    $("#selLine").value = b && b.line ? String(b.line) : "";
    const lk = $("[data-act=link]"); if (lk) lk.classList.toggle("on", !!st.marks.link);
    const rb = $("[data-act=ruby]"); if (rb) rb.classList.toggle("on", !!st.marks.ruby);
    const fb = $("[data-act=fn]"); if (fb) fb.classList.toggle("on", !!st.marks.fn);
    const eb = $("[data-act=endnote]"); if (eb) eb.classList.toggle("on", !!st.marks.en);
    const sh = $("[data-act=shade]"); if (sh) sh.classList.toggle("on", !!(b && b.fill));
    $("[data-act=undo]").disabled = !S.undo.length; $("[data-act=redo]").disabled = !S.redo.length;
    renderProps();
  }
  function bindTools() {
    // 글자색·형광도 공용 단추 + 공용 색 고르기 창(nexa-color.js - 슬라이드의 글 편집 서식 줄과 같다). 값 = 테마 색 이름(accent 등) 또는 #rrggbb → runs 의 c · hl
    // 정렬 단추 · 크기 · 줄 간격 목록 = 공용(NexaFormat - 세 화면 같은 것)
    { const fa = $("#fmtAlign"); NexaShell.unpop(fa); if (fa) fa.outerHTML = NexaFormat.alignHtml(null, { cls: "ib" }); for (const b of $$("#tools [data-align]")) b.dataset.prio = b.dataset.align === "justify" ? "7" : "8"; }  /* 단추를 도구줄에 바로(좁은 창에서 하나씩 넘치게 - 자리표 span 은 없앤다) */ { const ss = $("#selSize"); NexaShell.unpop(ss); ss.outerHTML = NexaFormat.sizeHtml({ id: "selSize", first: "크기", title: ss.title || "글자 크기(pt)" }); $("#selSize").closest(".nx-size").dataset.prio = "9"; NexaFormat.bindSize(document); }  /* 크기 칸 = 공용(숫자 · ▲▼ · 목록 - 세 화면 같은 모양 · 값은 전처럼 #selSize 의 change) */ $("#selLine").innerHTML = NexaFormat.options(NexaFormat.LINES, "줄 간격");
    fillFontSel("");
    // 글자색 · 형광 = 분리형 단추(왼쪽 = 마지막 색 바로 · 오른쪽 ▾ = 색 창 - 세 화면 같은 모양 · [data-mark] 는 ▾ 쪽)
    $("#fmtMarks").innerHTML = NexaFormat.html(["b", "i", "u", "s", "sup", "sub", "c", "hl"], { cls: "ib", color: (c) => ctx.color(c), split: {} });
    NexaFormat.bind($("#fmtMarks"), () => fmtEd(), {
      after: updTools, split: {}, color: (c) => ctx.color(c),
      pick: (k, anchor, apply, now) => NexaColor.open(anchor, { value: now || "", groups: colorGroups(), color: (c) => ctx.color(c), noneLabel: k === "c" ? "색 없음(기본 글자색)" : "형광 없음", onPick: apply }),
    });
    const sel = $("#selStyle");
    fillStyleSel();
    sel.onchange = () => {
      if (sel.value === STYLE_MANAGE) { updTools(); styleDialog(); return; }  // 목록 끝 '스타일 관리…' = 스타일 창(도구줄 단추를 따로 두지 않는다 - 넓은 창에서도 넘치지 않게)
      fmtEd().blockAttrs({ style: sel.value === "body" ? null : sel.value });
    };
    let lastTxtSel = null;  /* 크기 숫자 칸을 누르면 문서 선택이 입력 칸으로 옮겨 가 본문 선택을 잃는다 - 마지막 글 선택을 기억했다가 되살린다 */
    document.addEventListener("selectionchange", () => { const t = cur || ed, s = t && t.selection && t.selection(); if (s) lastTxtSel = { t, s }; });
    $("#selSize").onchange = (e) => {
      const t = fmtEd();
      const v = e.target.value ? +e.target.value : null;
      if (lastTxtSel && lastTxtSel.t === t && t.setMarkAt && t.selection && !t.selection()) return t.setMarkAt(lastTxtSel.s.a, lastTxtSel.s.f, "size", v);  /* 숫자 칸에 초점이 있다 - 선택·초점을 옮기지 않고 잡아 둔 범위에 건다(옮기면 Enter 가 본문으로 샌다) */
      t.setMark("size", v);
    };
    $("#selFont").onchange = (e) => { fmtEd().setMark("font", fontOut(e.target.value) || null); };  // 제목 글꼴(heading)은 문서에 title 로(저장 형식 그대로)
    $("#selLine").onchange = (e) => { fmtEd().blockAttrs({ line: e.target.value ? +e.target.value : null }); };
    document.addEventListener("keydown", (e) => {
      if (!(e.ctrlKey || e.metaKey) || e.altKey) return;
      const k = e.key.toLowerCase();
      if (k === "f" || k === "h") { e.preventDefault(); openFind(k === "h"); } else if (k === "k") { e.preventDefault(); setLink(); }
    });
    $("#tools").addEventListener("mousedown", (e) => { if (e.target.closest("button")) e.preventDefault(); });
    $("#tools").addEventListener("dblclick", (e) => { if (e.target.closest("[data-act=paint]")) paintDbl(); });  // 서식 복사 두 번 누름 = 계속  // 누를 때 본문 선택을 잃지 않게
    $("#tools").addEventListener("click", (e) => {
      const b = e.target.closest("button"); if (!b || b.disabled) return;
      const now = cur || ed, body = now === ed;  // 표 칸 안에서는 글자 서식·정렬만(목록·들여쓰기·쪽 나누기는 본문에서)
      if (b.dataset.mark) return;  // 글자 서식 단추 - 공용 컴포넌트(nexa-format.js)가 처리한다
      else if (b.dataset.align) fmtEd().blockAttrs({ align: b.dataset.align === "left" ? null : b.dataset.align });
      else if (!body && (b.dataset.list || ["indent", "outdent", "break", "clear", "table", "gloss"].includes(b.dataset.act))) toast("표 칸 안에서는 아직 쓸 수 없습니다");
      else if (b.dataset.list) setList(b.dataset.list);
      else ({ undo, redo, indent: () => shiftLevel(1), outdent: () => shiftLevel(-1), break: insertBreak, toc: () => tocMenu(b), xref: () => xrefMenu(b), styles: () => styleDialog(), paint: paintClick, symbol: () => symbolPick(b), setup: pageSetup, para: paraDialog, chars: charDialog, listfmt: listDialog,
        table: () => tablePicker(b), cols: () => colsMenu(b), shape: () => shapeMenu(b), image: () => $("#inImage").click(), link: setLink, ruby: setRuby, gloss: glossTable, fn: setFn, endnote: setEn, find: () => openFind(true),
        shade: () => { const e0 = cur || ed, st0 = e0.state(), b0 = st0.sel && e0 === ed ? blockAt(st0.sel.f.id) : null; e0.blockAttrs({ fill: b0 && b0.fill ? null : "#e6e6e6" }); },
        clear: () => { const s = ed.selection(); if (s) { snapshot("format"); let bs = blocks(); for (const x of T.spans(bs, s.a, s.f)) bs = bs.map((y, k) => (k === x.i ? { ...y, runs: T.clearMarks(y.runs, x.from, x.to, ["link"]) } : y)); S.deck.blocks = bs; ed.refresh(s); afterChange(); } },
      })[b.dataset.act]?.();
      updTools();
    });
  }
  /** 본문 키 - 편집 엔진보다 먼저 본다(목록 단계 · 빈 목록 문단에서 Enter/Backspace 는 목록 풀기 · Ctrl+Enter 쪽 나누기 · Ctrl+S) */
  function onKey(e) {
    if (e.isComposing) return;
    if (e.target.closest && e.target.closest(".pg-cell")) {  // 표 칸 안 - Tab 은 다음 칸으로, 그 밖의 본문 전용 키는 건드리지 않는다
      if ((e.ctrlKey || e.metaKey) && !e.shiftKey && !e.altKey && e.key.toLowerCase() === "s") { e.preventDefault(); save(); }
      else if (e.key === "Tab") {  // 다음(Shift = 앞) 칸으로 - 마지막 칸에서는 새 행을 넣고 그 첫 칸으로(워드와 같다). 쪽 머리에 되풀이된 머리 행 사본은 건너뛴다
        e.preventDefault();
        if (S.csel) { clearCellRange(); renderProps(true); }
        const cells = [...e.target.closest("table").querySelectorAll(".pg-cell")].filter((c) => !c.closest("tr.pg-headrep")), k = cells.indexOf(e.target.closest(".pg-cell")) + (e.shiftKey ? -1 : 1);
        if (cells[k]) { cells[k].focus(); const r = document.createRange(); r.selectNodeContents(cells[k]); r.collapse(false); const sl = getSelection(); sl.removeAllRanges(); sl.addRange(r); }
        else if (!e.shiftKey && k >= cells.length) { const cc = curCell(); if (cc) { let nid = null; changeTable(cc.t.id, (x) => { tAddRow(x, x.rows.length - 1, 1); nid = (x.rows[x.rows.length - 1].cells[0] || {}).id || null; return x; }); if (nid) focusCellEdge(nid, "start"); } }
      }
      else tableKey(e);
      return;
    }
    const s = ed.selection(), b = s && blockAt(s.f.id), mod = e.ctrlKey || e.metaKey;
    if (mod && !e.shiftKey && !e.altKey && e.key.toLowerCase() === "s") { e.preventDefault(); save(); return; }
    if (mod && e.key === "Enter") { e.preventDefault(); e.stopPropagation(); insertBreak(); return; }
    if (e.key === "Tab" && !mod && !e.altKey) { e.preventDefault(); shiftLevel(e.shiftKey ? -1 : 1); return; }
    const emptyList = b && b.list && T.isText(b) && !b.runs.length && s.a.id === s.f.id;
    const headOfList = b && b.list && s.a.id === s.f.id && s.a.off === 0 && s.f.off === 0;
    if ((e.key === "Enter" && !e.shiftKey && emptyList) || (e.key === "Backspace" && headOfList)) {  // 단계가 있으면 한 단계 내어쓰고, 없으면 목록을 푼다
      e.preventDefault(); e.stopPropagation();
      mapSel((x) => { if ((x.list.level || 0) > 0) return { ...x, list: { ...x.list, level: x.list.level - 1 } }; const y = { ...x }; delete y.list; return y; });
    }
  }

  // ---------------------------------------------------------------- 시작
  /** keep = 충돌 배너의 '밖의 것 다시 읽기' - 실행 취소 기록을 비우지 않고 봉인한다(슬라이드·시트와 같다: 버린 내 편집을 Ctrl+Z 로 되살릴 수 있다) */
  async function loadDeck(keep) {
    if (!S.id) { setStatus("error", "문서 없음"); toast("주소에 ?deck=<문서 id> 가 필요합니다", 6000); return false; }
    // 읽기·실행 취소 정리는 공용 뼈대(nexa-doc.js 의 read · accept - 세 편집기가 같은 기준: 401 = 로그인 · 다른 종류면 그 편집기로)
    const got = await NexaDoc.read({ base: BASE, id: S.id, kind: "page", toast, setStatus, what: "문서를" });
    if (!got) return false;
    const deck = got.deck;
    if (!Array.isArray(deck.blocks) || !deck.blocks.length) deck.blocks = [{ id: "b01", type: "p", runs: [] }];
    if (keep && S.deck) sealUndo(deckJson()); else NexaDoc.accept(S, { keep: false });
    S.deck = deck; S.version = got.version; S.savedJson = deckJson(); S.dirty = false; S.conflict = false;
    return true;
  }
  // ---------------------------------------------------------------- 밖의 변경 받기 - 다른 창·AI(save_deck)가 저장하면 따라간다
  //   판을 보고 "고치는 중이면 저장해 서버에서 합치고(문단 단위 병합), 아니면 다시 읽는다"는 공용(nexa-doc.js 의 follower · 세 편집기가 같은 기준).
  //   여기는 페이지 고유의 일만 - 3초 폴링 · 요청 패널 · 다시 읽을 때 선택·표 칸 초점 지키기. 실시간 연결(SSE)·함께 보는 사람 표시는 다음(PG-109)
  /** 밖에서 바뀐 문서를 다시 읽는다 - 선택과 치던 표 칸을 지키고, 실행 취소 기록은 남긴다(되돌리면 내 편집만 거꾸로) */
  async function reloadExternal() {
    const savedSince = NexaDoc.readMark(S, () => FOLLOW.poll(true));
    const got = await NexaDoc.read({ base: BASE, id: S.id, keep: true, kind: "page" });  // 그 사이 지워졌을 수 있다 - 공용 read 가 {gone:true} 로 받아 null 을 준다
    if (!got) return;
    const deck = got.deck, ver = got.version;
    if (S.dirty || S.saving || savedSince()) return;  // 읽는 사이 내가 고쳤으면(저장까지 끝났어도 읽은 것은 내 저장 전의 문서) 다음 번에
    const sel = cur === ed ? ed.selection() : null;
    const cell = document.activeElement && document.activeElement.closest ? document.activeElement.closest("#ed td, #ed th") : null, cellId = cell && cell.dataset.id;  // 표 칸에서 치던 중이면 그 칸으로 돌아간다
    sealUndo(deckJson());  // 실행 취소 기록은 남긴다 - 되돌리면 내 편집만 거꾸로
    S.deck = deck; S.version = ver; S.savedJson = deckJson();
    cur = ed; S.pick = null; layout(); ed.refresh(sel && blockAt(sel.f.id) ? sel : null); decorateAll(); updTools(); sweepCells();
    if (cellId) {  // 표가 다시 그려져 칸의 초점이 빠졌다 - 같은 칸(id)이 남아 있으면 글 끝에 커서를 둔다
      const host = [...document.querySelectorAll("#ed td, #ed th")].find((x) => x.dataset.id === cellId);
      const box = host && host.querySelector(".pg-cell");
      if (box) { box.focus(); const rg = document.createRange(); rg.selectNodeContents(box); rg.collapse(false); const sl = getSelection(); sl.removeAllRanges(); sl.addRange(rg); }
    }
    $("#docTitle").value = S.deck.title || "";
    if (!(S.selfChange && Date.now() - S.selfChange < 5000)) toast("밖에서 바뀐 문서를 다시 불러왔습니다 - 무엇이 바뀌었는지는 변경 탭", 4000);  // 바뀐 블록은 파란 점선으로 표시된다(변경 탭 - 확인함으로 끈다)
  }
  // 실시간 연결(nexa-live.js SSE · 슬라이드·시트와 같다) - 살아 있으면 바뀔 때마다 FOLLOW.apply 가 바로 불리고 3초 폴링은 15초 안전망만. 함께 보는 사람은 머리줄 칩과 문단 왼쪽 띠
  let LIVE = null;
  function livePresence() { if (!LIVE || !S.deck || S.gone) return; const s = cur === ed ? ed.selection() : null; LIVE.where({ block: s ? s.f.id : null }, document.hasFocus() && !!s); }
  /** 함께 보는 사람이 있는 문단에 그 사람 색의 띠 */
  function renderOthers() {
    for (const el of document.querySelectorAll("#ed [data-live]")) { el.removeAttribute("data-live"); el.style.boxShadow = ""; el.removeAttribute("title"); }
    for (const x of LIVE ? LIVE.others() : []) {
      const id = x.where && x.where.block, el = id && document.querySelector(`#ed [data-id="${CSS.escape(String(id))}"]`); if (!el) continue;
      el.dataset.live = x.tab; el.style.boxShadow = `-3px 0 0 ${x.color || "#2F6FDB"}`; el.title = `${x.user || "다른 창"}${x.editing ? " · 편집 중" : ""}`;
    }
  }
  // 한글 등 조합 중 - 아직 input 이 오지 않아 '고친 것 없음'으로 보이는 사이 밖의 저장(AI·다른 창)을 다시 읽으면 치던 글자가 사라진다.
  // 조합이 끝날 때까지 다시 읽기·저장을 미룬다(슬라이드·시트의 '글·셀을 치는 중'과 같은 기준 - NexaDoc.follower 의 editing)
  let COMPOSING = false;
  document.addEventListener("compositionstart", () => { COMPOSING = true; }, true);
  document.addEventListener("compositionend", () => { COMPOSING = false; }, true);
  window.addEventListener("blur", () => { COMPOSING = false; });
  const FOLLOW = NexaDoc.follower({
    live: () => LIVE,
    editing: () => COMPOSING,
    state: S, api, id: () => S.id, ready: () => !!S.deck && !S.gone && !S.conflict && !document.hidden,  // 충돌 배너가 떠 있거나 창이 가려져 있으면 쉰다
    before: async (v) => {
      if (ENG) await ENG.check(v);  // 엔진·설정 변경 안내 - 세 화면 같은 띠(NexaShell.engineNotice)
      if (PANEL) await PANEL.onVersion(v); if (SIDE) SIDE.onVersion(v); if (TABS) TABS.onVersion(v);
    },  // 세션 연결 표시 · 요청 파일이 바뀌었으면 다시 읽기(공용 패널) · 원장이 바뀌었으면 변경 탭
    onGone: () => { S.gone = true; FOLLOW.stop(); if (LIVE) { LIVE.stop(); renderOthers(); } setStatus("error", "지워진 문서"); toast("이 문서가 지워졌습니다", 8000); },  // 지워진 문서 - 더 묻지 않는다
    save: async () => { stopSave(); await save(); }, reload: reloadExternal,
  });
  const poll = () => FOLLOW.poll(true);
  // 덱 탭 막대(머리줄 - ☰ · 덱 탭들 · ＋) - 공용 nexa-decktabs.js(슬라이드와 같은 모양·동작). 다른 덱으로 갈 때는 먼저 저장한다
  let TABS = null;
  const goDeck = async (d) => { if (S.dirty) await save(); location.href = NexaKinds.url(d); };
  const newDeck = async () => { const n = await NexaNewDoc.open({ api, kind: "page" }); if (!n) return; await goDeck(n); };
  function bindDeckTabs() {
    if (!window.NexaDeckTabs) return;
    if (window.NexaMenu && NexaMenu.mount && $("#menuBtn")) NexaMenu.mount($("#menuBtn"));  // 앱 메뉴(☰) - 슬라이드·시트와 같은 것
    shellKeys({ save: () => save(), undo: () => undo(), redo: () => redo() });  // 본문 밖(패널 · 창 · 개체를 고른 뒤)에서도 Ctrl+S 가 저장
    if (window.NexaKeys) NexaKeys.set([NexaKeys.ROW.cmd, ["넣기", "도구 줄 표 · 그림 · 도형 · 넣기 ▸ 모두 보기 · 찾기… - 표 · 그림 · 도형 · 글 상자 · 쪽 나누기 · 목차 · 기호 · 각주 · 링크 · 댓글(검색 칸에 글자를 치면 바로 걸러짐 · <kbd>Enter</kbd> = 첫 항목)"], NexaKeys.ROW.save, ["붙여넣기", "<kbd>Ctrl</kbd>+<kbd>V</kbd> 그대로(개체 · 표) · <kbd>Ctrl</kbd>+<kbd>Shift</kbd>+<kbd>V</kbd> 글로 · <kbd>Ctrl</kbd>+<kbd>Alt</kbd>+<kbd>V</kbd> 골라 붙여넣기(개체 · 표 / 그림 / 글)"], ["찾기/바꾸기", "<kbd>Ctrl</kbd>+<kbd>F</kbd> · <kbd>Ctrl</kbd>+<kbd>H</kbd> - 문서 전체 · <kbd>Enter</kbd> 다음 · <kbd>Shift</kbd>+<kbd>Enter</kbd> 이전 · Aa/ab/.* 토글 · <kbd>Esc</kbd> 닫기"], ["글자 서식", "<kbd>Ctrl</kbd>+<kbd>B</kbd> 굵게 · <kbd>Ctrl</kbd>+<kbd>I</kbd> 기울임 · <kbd>Ctrl</kbd>+<kbd>U</kbd> 밑줄 · <kbd>Ctrl</kbd>+<kbd>K</kbd> 링크"], ["쪽", "<kbd>Ctrl</kbd>+<kbd>Enter</kbd> 쪽 나누기 · <kbd>Ctrl</kbd>+<kbd>P</kbd> 인쇄"], ["표", "칸에서 <kbd>Alt</kbd>+<kbd>Shift</kbd>+<kbd>↑</kbd>/<kbd>↓</kbd> 행 옮기기 · <kbd>Alt</kbd>+<kbd>Shift</kbd>+<kbd>←</kbd>/<kbd>→</kbd> 열 옮기기"],["개체", "글 뒤로 보낸 개체는 <kbd>Alt</kbd>+클릭으로 고르기 · <kbd>Ctrl</kbd>+<kbd>D</kbd> 복제 · <kbd>Ctrl</kbd>+<kbd>C</kbd>/<kbd>X</kbd>/<kbd>V</kbd> 복사 · 잘라내기 · 붙여넣기 · <kbd>Ctrl</kbd>+<kbd>A</kbd> 모두 고르기 · <kbd>Ctrl</kbd>+<kbd>]</kbd> 앞으로 · <kbd>Ctrl</kbd>+<kbd>[</kbd> 뒤로(<kbd>Alt</kbd> 를 더하면 맨 앞/맨 뒤) · <kbd>Esc</kbd> 선택 풀기"], NexaKeys.ROW.zoom, NexaKeys.ROW.req, NexaKeys.ROW.cmt, ["패널", "<kbd>Ctrl</kbd>+<kbd>\\</kbd> 오른쪽 패널 · <kbd>Ctrl</kbd>+<kbd>Shift</kbd>+<kbd>\\</kbd> 쪽 미리보기"], NexaKeys.ROW.help], { typing: () => true });  // F1 = 단축키 도움말(공용 - 본문은 늘 글을 치는 자리라 ? 는 글자)
    TABS = NexaDeckTabs.mount({ host: "#deckBar", listId: "btnDecks", api, toast, openMenu, id: () => S.id, go: goDeck, make: newDeck,
      retitled: (t) => { S.deck.title = t; S.savedJson = deckJson(); $("#docTitle").value = t; document.title = `${t} - 페이지`; S.selfChange = Date.now(); },  // 곧 판이 바뀌어 다시 읽는다 - 내가 한 일이니 알림은 띄우지 않는다
      beforeGone: () => { S.gone = true; FOLLOW.stop(); stopSave(); },  // 지금 덱을 지운다 - 더 저장하지 않는다
      gone: (next) => { location.href = next ? NexaKinds.url(next) : BASE + "/studio/home.html"; } });
  }
  /** 내보내기 - 저장한 뒤 서버가 out/<id>.docx(·pdf)를 만들고 내려받는다. PDF 는 Word 가 있을 때만(없으면 [인쇄] 안내) */
  // 내보내기 - 흐름(진행 표시 · 저장 · 받기 · 알림)은 공용 nexa-export.js, 여기는 페이지가 내보낼 수 있는 것(Word · PDF 두 길)만
  let EXP = null;
  const exporter = () => EXP || (EXP = NexaExport.create({ button: $("#btnExport"), link: $("#dl"), api, base: BASE, toast, id: () => S.id, title: () => S.deck && S.deck.title,
    before: async () => { if (S.dirty) await save(); if (S.dirty || S.conflict) { toast("저장되지 않은 변경이 있어 내보내지 못했습니다", 5000); return false; } return true; } }));
  function doExport(pdf, via) {
    // 목차가 있으면 화면의 쪽 번호를 함께 보낸다(서버가 목차 PAGEREF 결과로 채우고 Word 가 열 때 묻지 않게) - 없으면 본문 없는 요청 그대로
    return exporter().run({ query: pdf ? "?pdf=1" + (via ? "&via=" + via : "") : "", body: P.tocExportBody(S.deck, tocLast), busy: pdf ? "PDF 만드는 중" : "Word 문서 만드는 중", ext: pdf ? ".pdf" : ".docx",
      done: (d, name) => `내보냈습니다: ${name}${d.pages ? ` (${d.pages}쪽)` : ""}` });
  }
  async function init() {
    { let on = "1"; try { on = localStorage.getItem("nexaPageSide") || "1"; } catch (e) { /* 기본값 */ } document.body.classList.toggle("noside", on !== "1"); }  // 처음 값 = 보임(슬라이드·시트와 같다 - engine-request #31) · 접으면 "0" 으로 기억
    // 오른쪽 패널 폭 = 공용 크기 띠(쪽 레일 · 슬라이드 · 시트와 같은 컴포넌트) - 끄는 동안은 맞춤 확대만, 놓을 때 쪽 표시까지
    if (window.NexaSide && NexaSide.resizer) NexaSide.resizer({ handle: $("#sideSplit"), panel: $("#side"), cssVar: "--sideW", key: "nexaPageSideW", onResize: (w, a) => { if (S.zoom === "fit") applyZoom("fit"); else if (!a.live) pageLines(); } });
    P.injectCss();
    await loadTokens(); fillFontSel(($("#selFont") || {}).value || "");  // 토큰 · 글꼴 목록을 읽은 뒤 고르기 목록을 다시 채운다
    if (!(await loadDeck())) return;
    document.title = `${S.deck.title || S.id} - 페이지`;
    $("#docTitle").value = S.deck.title || "";
    $("#docTitle").onkeydown = (e) => { if (e.key === "Enter" && !e.isComposing) { e.preventDefault(); e.target.blur(); } else if (e.key === "Escape") { e.target.value = S.deck.title || ""; e.target.blur(); } };  // Enter = 바로 반영 · Esc = 그만두기(전에는 다른 곳을 눌러야 반영됐다)
    $("#docTitle").onchange = (e) => { const t = e.target.value.trim(); if (!t || t === S.deck.title) { e.target.value = S.deck.title || ""; return; } snapshot("format"); S.deck.title = t; document.title = `${t} - 페이지`; afterChange(true); };
    layout();
    syncEndnotes();  // 밖(AI·가져오기)에서 미주를 단 문서 - 묶음을 그리기 전에 맞춘다(다음 저장에 함께 나간다)
    ed = T.mount($("#ed"), {
      get: blocks, set: (b, why) => { snapshot(why); reanchor(S.deck.blocks, b); S.deck.blocks = P.fixStarts(S.deck.blocks, b); afterChange(); }, newId,  // 목록 시작 값은 그 단계 첫 문단에만(fixStarts)
      nextStyle: (b) => { const n = P.styleOf(S.deck, b.style).next; return n === undefined ? undefined : n === "body" ? null : n; },
      decorate: (el, b) => P.decorate(el, b, S.deck, ctx, P.markers(blocks())[b.id]),
      renderBlock: (b) => (b.type === "table" ? tableEl(b) : P.blockEl(S.deck, b, ctx)),
      color: ctx.color, font: ctx.font, asset: ctx.asset, onSelect: () => { cur = ed; const s0 = ed && ed.selection(); if (s0) edLast = s0; updTools(); }, undo, redo, richCopy: bodyCopy,  // edLast = 마지막 캐럿 자리(F20)
    });
    cur = ed;
    // 실시간 쪽 나눔 - 쪽 경계에 빈 자리를 끼운다. 인쇄(브라우저·서버 Chrome)는 브라우저가 쪽을 나누므로 쉰다
    flow = NexaPageFlow.create({ colSplit: true, /* 다단 구역의 문단을 단 경계에서 나눈다(PG-101 2차) */ balance: true, /* 구역 나누기로 끝나는 다단 구역의 마지막 쪽은 단 높이를 고르게 */
      host: $("#ed"), box: () => S.box, off: () => !!S.printing || !!S.printBack,
      saveSel: () => (document.activeElement === $("#ed") ? ed.selection() : null), restoreSel: (s) => ed.select(s.a, s.f),
      noteH, noteSep, prepare: numberNotes, columns: () => (S.deck.page || {}).columns,
      onPages: (n, info) => { const at = performance.now(); geo = info; drawSheets(n); pageInfo(); drawObjects(); drawNotes(); drawColLines(info.lines); tocPages(); railSoon(); if (CMT) CMT.refresh(); Object.assign(PERF, { flow: info.ms, passes: info.passes, blocks: info.blocks, changed: info.changed, draw: performance.now() - at, runs: PERF.runs + 1 }); },
    });
    window.addEventListener("beforeprint", enterPrint);
    window.addEventListener("afterprint", leavePrint);
    if (document.fonts && document.fonts.ready) document.fonts.ready.then(() => flow.reflow());
    $("#ed").addEventListener("keydown", onKey, true);
    // 실행 취소·다시 실행 - 글 편집 상자 밖(개체를 끌어 옮긴 직후 등 초점이 본문에 없을 때)에서도 Ctrl+Z · Ctrl+Y · Ctrl+Shift+Z. 글 편집 상자·입력 칸 안에서는 그쪽 처리기가 맡는다
    //   = 공용 NexaShell.keys({ undo, redo })(세 화면 같은 조건 - 위 shellKeys 호출)
    // 단 조각(블록 - 너비가 다른 단의 꼬리 조각) 경계: 같은 글자 자리가 화면에 두 군데(머리 조각 줄 끝 · 꼬리 조각 머리)라 브라우저가 ← → 한 번을 그 사이 이동에 쓴다 -
    //   누른 뒤 글자 자리가 그대로이고 커서가 조각 경계를 넘었으면 한 글자 더 간다(Shift 면 선택을 늘린다). 조각이 없는 문단에서는 아무 일도 하지 않는다
    $("#ed").addEventListener("keydown", (e) => {
      if ((e.key !== "ArrowRight" && e.key !== "ArrowLeft") || e.ctrlKey || e.metaKey || e.altKey || e.isComposing) return;
      const s0 = ed.selection(); if (!s0) return;
      const inPart = (n) => { const x = n && (n.nodeType === 1 ? n : n.parentElement); return (x && x.closest(".pg-colpart")) || null; };  // 커서가 든 조각(없으면 null) - 조각에서 다음 조각으로 넘어간 것도 경계를 넘은 것
      const g0 = getSelection(), p0 = inPart(g0.focusNode), host = (g0.focusNode && (g0.focusNode.nodeType === 1 ? g0.focusNode : g0.focusNode.parentElement) || document.body).closest("#ed > [data-id]");
      if (!host || !host.querySelector(".pg-colpart")) return;
      const dir = e.key === "ArrowRight" ? "forward" : "backward";
      setTimeout(() => {
        const s1 = ed.selection(), g1 = getSelection(); if (!s1 || !g1.rangeCount) return;
        if (s1.f.id === s0.f.id && s1.f.off === s0.f.off && inPart(g1.focusNode) !== p0 && g1.modify) g1.modify(e.shiftKey ? "extend" : "move", dir, "character");
      }, 0);
    });
    // ↑ ↓ - 단 조각(.pg-colpart)은 보이는 곳만 다른 단으로 옮겨 그린 것이라 브라우저의 줄 이동이 경계에서 엉뚱한 데(경계 글자 자리)로 간다.
    //   조각의 마지막 줄에서 ↓ = 다음 조각의 첫 줄, 첫 줄에서 ↑ = 앞 조각(또는 머리 조각)의 마지막 줄 - 그 단 안에서의 가로 자리를 지킨다. Shift 면 선택을 늘린다. 그 밖의 줄에서는 브라우저에 맡긴다
    $("#ed").addEventListener("keydown", (e) => {
      if ((e.key !== "ArrowDown" && e.key !== "ArrowUp") || e.ctrlKey || e.metaKey || e.altKey || e.isComposing) return;
      const g = getSelection(); if (!g.rangeCount || !g.focusNode) return;
      const fe = g.focusNode.nodeType === 1 ? g.focusNode : g.focusNode.parentElement, host = fe && fe.closest("#ed > [data-id]");
      if (!host || !host.classList.contains("nt-p") || !host.querySelector(".pg-colpart")) return;
      const parts = [...host.children].filter((c) => c.classList.contains("pg-colpart")), cur = fe.closest(".pg-colpart"), segs = [null, ...parts], at = segs.indexOf(cur && cur.parentNode === host ? cur : null);
      const to = at + (e.key === "ArrowDown" ? 1 : -1); if (at < 0 || to < 0 || to >= segs.length) return;
      const rectsOf = (seg) => {  // 그 조각의 글자 사각형들(머리 조각 = 조각 밖의 글)
        const w = document.createTreeWalker(host, 4), rg = document.createRange(), out = []; let n;
        while ((n = w.nextNode())) { const pe = n.parentElement.closest(".pg-colpart"); if ((pe && pe.parentNode === host ? pe : null) !== seg) continue; rg.selectNodeContents(n); for (const r of rg.getClientRects()) if (r.width > 0 && r.height > 0) out.push(r); }
        return out;
      };
      const caret = () => {  // 커서의 사각형 - 접힌 범위에 사각형이 없으면 옆 글자의 가장자리
        const rg = document.createRange(); rg.setStart(g.focusNode, g.focusOffset); rg.collapse(true); let r = rg.getClientRects()[0];
        if (r && r.height > 0) return { x: r.left, top: r.top, bottom: r.bottom };
        if (g.focusNode.nodeType === 3) {
          const len = g.focusNode.data.length;
          if (g.focusOffset < len) { rg.setEnd(g.focusNode, g.focusOffset + 1); r = rg.getClientRects()[0]; if (r) return { x: r.left, top: r.top, bottom: r.bottom }; }
          if (g.focusOffset > 0) { rg.setStart(g.focusNode, g.focusOffset - 1); rg.setEnd(g.focusNode, g.focusOffset); const rs = rg.getClientRects(); r = rs[rs.length - 1]; if (r) return { x: r.right, top: r.top, bottom: r.bottom }; }
        }
        return null;
      };
      const c = caret(), A = rectsOf(segs[at]), B = rectsOf(segs[to]); if (!c || !A.length || !B.length) return;
      const mid = (c.top + c.bottom) / 2, down = e.key === "ArrowDown";
      const edge = down ? Math.max(...A.map((r) => r.top)) : Math.min(...A.map((r) => r.bottom));
      if (down ? mid < edge : mid > edge) return;  // 그 조각의 마지막(첫) 줄이 아니다 - 브라우저의 줄 이동 그대로
      const line = down ? B.reduce((a, r) => (r.top < a.top ? r : a)) : B.reduce((a, r) => (r.bottom > a.bottom ? r : a));  // 갈 줄 = 다음 조각의 첫 줄 · 앞 조각의 마지막 줄
      const row = B.filter((r) => Math.abs((r.top + r.bottom) / 2 - (line.top + line.bottom) / 2) < (line.bottom - line.top) / 2);
      const aLeft = Math.min(...A.map((r) => r.left)), bLeft = Math.min(...B.map((r) => r.left)), rowRight = Math.max(...row.map((r) => r.right));
      const x = Math.max(bLeft + 1, Math.min(rowRight - 1, bLeft + (c.x - aLeft))), y = (line.top + line.bottom) / 2, half = (line.bottom - line.top) / 2;
      // 그 줄의 글자들 가운데 가로 자리가 가장 가까운 글자의 앞(왼쪽 반) 또는 뒤(오른쪽 반)에 놓는다. 좌표로 찾는 caretRangeFromPoint 는 보이는 영역만 잡아, 갈 줄이 화면 밖이면 엉뚱한 데 놓였다.
      //   줄의 마지막 글자 뒤는 다음 줄 머리와 같은 자리라(화면에는 다음 줄에 보인다) 그 글자 앞까지만 간다
      const w = document.createTreeWalker(host, 4), rg = document.createRange(); let n, best = null, lastOnRow = null;
      while ((n = w.nextNode())) {
        const pe = n.parentElement.closest(".pg-colpart"); if ((pe && pe.parentNode === host ? pe : null) !== segs[to]) continue;
        rg.selectNodeContents(n); if (![...rg.getClientRects()].some((r) => Math.abs((r.top + r.bottom) / 2 - y) < half)) continue;
        for (let i = 0; i < n.data.length; i++) {
          rg.setStart(n, i); rg.setEnd(n, i + 1); const r = rg.getClientRects()[0]; if (!r || !(r.width > 0) || Math.abs((r.top + r.bottom) / 2 - y) >= half) continue;
          const dl = Math.abs(x - r.left), dr = Math.abs(x - r.right);
          if (!best || dl < best.d) best = { node: n, off: i, d: dl, r };
          if (!best || dr < best.d) best = { node: n, off: i + 1, d: dr, r, end: true };
          if (!lastOnRow || r.right >= lastOnRow.r.right) lastOnRow = { node: n, off: i, r };
        }
      }
      if (!best) return;
      if (best.end && lastOnRow && best.node === lastOnRow.node && best.off === lastOnRow.off + 1) best = lastOnRow;
      e.preventDefault();
      if (e.shiftKey && g.extend) g.extend(best.node, best.off); else g.collapse(best.node, best.off);
      const sc = $("#scroll"), sr = sc.getBoundingClientRect(), tr = best.r;  // 간 줄이 화면 밖이면 보이게
      if (tr.top < sr.top + 24) sc.scrollTop -= sr.top + 80 - tr.top; else if (tr.bottom > sr.bottom - 24) sc.scrollTop += tr.bottom - sr.bottom + 80;
    });
    // 세 번 클릭 = 문단 전체: 꼬리 조각이 블록이라 브라우저는 그 조각만 고른다 - 조각이 있는 문단이면 문단 전체로 넓힌다
    $("#ed").addEventListener("click", (e) => {
      if (e.detail !== 3) return;
      const host = e.target.closest && e.target.closest("#ed > [data-id]"); if (!host || !host.querySelector(".pg-colpart")) return;
      const b = blocks().find((x) => x.id === host.dataset.id); if (!b || !b.runs) return;
      ed.select({ id: b.id, off: 0 }, { id: b.id, off: b.runs.reduce((a, r) => a + (r.t || "").length, 0) });
    });
    // 종이의 빈 자리(마지막 문단 아래 · 옆 여백)를 누르면 가장 가까운 문단에 커서를 놓는다(Word 와 같다). 그대로 두면 초점이 본문을 떠나 글 입력 · 붙여넣기(Ctrl+V)가 먹지 않는다.
    // 문단과 같은 높이(옆 여백)면 그 줄의 가까운 끝, 위면 문단 처음, 아래면 문단 끝. 개체 · 표 가장자리 · 창이 먼저 받은 누름(defaultPrevented)은 건드리지 않는다
    // 다단 구역(PG-101): 단 사이 틈은 #ed 자신이 받는다(블록은 단 너비로 좁혀져 있다) - 그대로 두면 브라우저가 같은 높이의 옆 단 문단에 커서를 놓았다.
    //   보이는 조각(블록 · 나뉜 문단의 머리/꼬리 조각 · 옮긴 표 행)과 단 자리를 모아 NexaPageFlow.pickNear 로 누른 x 의 단에서 세로로 가장 가까운 조각을 고른다.
    //   1단 구역이면 null(예전 길 그대로 - #ed 를 누른 것은 브라우저에 맡기고, 여백은 아래의 예전 규칙)
    const gapPick = (e) => {
      const host = $("#ed"); if (![...host.children].some((el) => (el._pgN || 1) > 1)) return null;  // 다단 구역이 없는 문서 - 사각형을 재지 않는다
      const hr = host.getBoundingClientRect(), z = hr.width / (edW(host) || 1) || 1;
      const sheets = [...document.querySelectorAll("#sheets > .pg-sheet")].map((s) => s.getBoundingClientRect());
      const pageOf = (yy) => { let b = 0, d = Infinity; sheets.forEach((r, k) => { const dd = yy < r.top ? r.top - yy : yy > r.bottom ? yy - r.bottom : 0; if (dd < d) { d = dd; b = k; } }); return b; };
      const union = (rs) => { rs = rs.filter((r) => r.width > 0 && r.height > 0); return rs.length ? { left: Math.min(...rs.map((r) => r.left)), right: Math.max(...rs.map((r) => r.right)), top: Math.min(...rs.map((r) => r.top)), bottom: Math.max(...rs.map((r) => r.bottom)) } : null; };
      const pieces = [], secs = {}; let sec = 0, multi = false;
      for (const el of host.children) {
        if (!el.dataset.id) continue;
        const isSec = el.classList.contains("pg-break") && el.classList.contains("section"); if (isSec) sec++;
        if (el.classList.contains("pg-break")) { if (isSec) sec++; continue; }  // 나누기 블록(단 · 구역 · 쪽 - 높이 1px 줄)은 조각이 아니다 - 글 조각보다 가까워 뽑히면 글이 아니라 브라우저가 옆 단에 커서를 놓았다(PG-101 검증)
        const n = el._pgN || 1, s = sec;
        if (n > 1 && !secs[s]) {
          multi = true; const L = [], R = [];
          for (let k = 0; k < n; k++) { const x0 = el._pgXs ? el._pgXs[k] || 0 : k * (el._pgStep || 0), w = el._pgWs ? el._pgWs[k] || 0 : (el._pgStep || 0) - (el._pgGap || 0); L.push(hr.left + x0 * z); R.push(hr.left + (x0 + w) * z); }
          secs[s] = { n, L, R };
        }
        const add = (r) => { if (r && r.bottom - r.top > 0) pieces.push({ el, sec: s, pg: pageOf((r.top + r.bottom) / 2), top: r.top, bottom: r.bottom, left: r.left, right: r.right }); };
        const parts = n > 1 ? [...el.children].filter((c) => c.classList.contains("pg-colpart")) : [];
        if (parts.length) {  // 나뉜 문단 - 머리 조각(조각 밖의 글) · 꼬리 조각마다 글자 사각형을 묶는다
          const segs = new Map([[null, []], ...parts.map((p) => [p, []])]), w = document.createTreeWalker(el, 4), rg = document.createRange(); let t;
          while ((t = w.nextNode())) { const pe = t.parentElement.closest(".pg-colpart"), key = pe && pe.parentNode === el ? pe : null; rg.selectNodeContents(t); segs.get(key).push(...rg.getClientRects()); }
          for (const rs of segs.values()) add(union(rs));
        } else if (n > 1 && el.tagName === "TABLE" && el.querySelector("tr.pg-colrow")) {  // 행을 옆 단으로 옮긴 표 - 행마다
          for (const tr of el.rows) add(tr.getBoundingClientRect());
        } else add(el.getBoundingClientRect());
        if (isSec) sec++;  // 구역 나누기 블록은 저 혼자 한 구역(한 단 - 본문 너비)
      }
      if (!multi) return null;
      const r = NexaPageFlow.pickNear(pieces, e.clientX, e.clientY, secs);
      return r && r.multi ? { ...r, el: pieces[r.k].el } : null;
    };
    $("#paper").addEventListener("mousedown", (e) => {
      if (e.button !== 0 || e.defaultPrevented || e.altKey || e.ctrlKey || e.metaKey || e.shiftKey || (e.target !== e.currentTarget && e.target !== $("#ed"))) return;
      const gp = gapPick(e);
      if (gp) {  // 다단 구역 - 고른 단의 조각 안으로 x · y 를 들여 그 줄을 찾는다(왼쪽 단 = 줄 끝 · 오른쪽 단 = 줄 처음 - 아래 여백 규칙과 같다)
        const b = blocks().find((q) => q.id === gp.el.dataset.id); if (!b) return;
        e.preventDefault();
        if (!T.isText(b)) {  // 글이 아닌 조각 - 브라우저에 맡기면 커서가 블록 밖(#ed 뿌리)에 놓였다(PG-101 info ⑥): 표 = 그 높이의 행 고르기(표 가장자리 길과 같은 pick) · 그림 등 = 블록 고르기 · 그 밖은 커서 그대로
          if (b.type === "table" && bindTableEdges.rowPick && bindTableEdges.rowPick(gp.el, gp.x, gp.y)) return;
          if (gp.el.classList.contains("nt-obj") && !gp.el.classList.contains("pg-table") && !gp.el.classList.contains("pg-endnotes")) { S.pick = b.id; markPick(); }
          return;
        }
        if (S.csel) { clearCellRange(); renderProps(true); }
        cur = ed; ed.focus();
        const rg = document.caretRangeFromPoint ? document.caretRangeFromPoint(gp.x, gp.y) : null;
        if (rg && gp.el.contains(rg.startContainer)) { const s = getSelection(); s.removeAllRanges(); s.addRange(rg); }
        else ed.select({ id: b.id, off: e.clientY < gp.y ? 0 : T.length(b.runs) });
        return;
      }
      if (e.target !== e.currentTarget) return;  // 1단 구역에서 #ed 를 누른 것은 전처럼 브라우저에 맡긴다
      const paras = [...$("#ed").children].filter((el) => el.dataset.id).map((el) => ({ el, r: el.getBoundingClientRect() })).filter((x) => x.r.height > 0);  // 가장 가까운 것이 표 · 그림이면 그대로 둔다(표 옆 여백 = 행 고르기)
      if (!paras.length) return;
      const y = e.clientY, dist = (x) => (y < x.r.top ? x.r.top - y : y > x.r.bottom ? y - x.r.bottom : 0);
      let best = paras[0]; for (const x of paras) if (dist(x) <= dist(best)) best = x;  // 같은 거리면 뒤의 것
      const b = blocks().find((q) => q.id === best.el.dataset.id); if (!b || !T.isText(b)) return;
      e.preventDefault();
      if (S.csel) { clearCellRange(); renderProps(true); }
      cur = ed; ed.focus();
      const inside = y >= best.r.top && y <= best.r.bottom, cx = Math.max(best.r.left + 1, Math.min(best.r.right - 1, e.clientX)), cy = Math.max(best.r.top + 1, Math.min(best.r.bottom - 1, y));
      const rg = inside && document.caretRangeFromPoint ? document.caretRangeFromPoint(cx, cy) : null;
      if (rg && best.el.contains(rg.startContainer)) { const s = getSelection(); s.removeAllRanges(); s.addRange(rg); }
      else ed.select({ id: b.id, off: y < best.r.top ? 0 : T.length(b.runs) });
    });
    bindTools(); bindObjects(); bindShapeProps(); bindRotate(); bindTableEdges(); bindTableClipboard(); decorateAll(); updTools();
    $("#inImage").onchange = async (e) => { const f = e.target.files[0]; e.target.value = ""; await insertImage(f); };
    // 그림·쪽 나누기 고르기 - 누르면 고르고(Del·Backspace 로 지움), 그림은 오른쪽 클릭으로 크기·정렬
    $("#ed").addEventListener("mousedown", (e) => { const o = e.target.closest("#ed > .nt-obj"); S.pick = o && !o.classList.contains("pg-table") && !o.classList.contains("pg-endnotes") ? o.dataset.id : null; markPick(); });  // 미주 묶음은 고르지 않는다(지울 수 없다)
    // 미주 묶음의 항목을 누르면 그 미주 글을 고친다(비우면 뗀다)
    $("#ed").addEventListener("click", (e) => { const it = e.target.closest("#ed > .pg-toc .pg-toc-item"); if (!it) return; e.preventDefault(); goHeading(it.dataset.bid); });  // 목차 항목 → 그 제목으로
    $("#ed").addEventListener("click", (e) => {  // Ctrl+누르기 - 문서 안 링크 · 상호 참조 → 그 대상으로(Word 와 같다 · 그냥 누르면 커서)
      if (!(e.ctrlKey || e.metaKey)) return;
      const f = e.target.closest && e.target.closest(".nt-fld[data-ref], .nt-link[data-link^='#']"); if (!f) return;
      e.preventDefault(); goRef(f.dataset.ref || f.dataset.link.slice(1));
    });
    $("#ed").addEventListener("click", (e) => { const it = e.target.closest("#ed > .pg-endnotes .pg-en-item"); if (!it) return; e.preventDefault(); editEndnote(+it.dataset.k); });
    $("#ed").addEventListener("contextmenu", (e) => { const o = e.target.closest("#ed > .pg-image"); if (!o) return; e.preventDefault(); S.pick = o.dataset.id; markPick(); imageMenu(o.dataset.id, { x: e.clientX, y: e.clientY }); });
    document.addEventListener("keydown", (e) => {
      if (!S.pick || e.isComposing || (e.key !== "Delete" && e.key !== "Backspace")) return;
      if (e.target.closest && e.target.closest("input, select, textarea, .dlg, .nd-box")) return;
      e.preventDefault(); changeBlock(S.pick, () => null);
    }, true);
    bindDeckTabs();
    $("#btnPrint").onclick = () => window.print();
    bindImageIntake();
    bindRail();
    // 머리줄 = 슬라이드와 같은 구성: [인쇄] [내보내기 ▾] [⋯ 더보기] [▤] - 메뉴 모양(아이콘 · 구분선)도 같다
    $("#btnExport").onclick = (e) => openMenu(e.currentTarget, [
      { icon: "📄", label: "Word 문서 (.docx)", act: () => doExport(false) }, "-",
      { icon: "🧾", label: "PDF (Word 로 변환)", act: () => doExport(true) },
      { icon: "🧾", label: "PDF (화면 그대로)", act: () => doExport(true, "chrome") }, "-",
      { icon: "⎙", label: "인쇄…", key: "Ctrl+P", act: () => window.print() },
    ], { right: true });
    $("#moreBtn").onclick = (e) => openMenu(e.currentTarget, [
      ...(window.NexaCmd ? [{ label: "기능 찾기…", key: "Alt+Q", act: () => NexaCmd.open($("#moreBtn")) }, "-"] : []),  // 기능 찾기(공용 nexa-cmd.js - 세 화면 같은 자리: ⋯ 맨 위)
      { h: "문서" },
      { label: "쪽 설정…", act: () => pageSetup() },
      { label: "찾기·바꾸기", key: "Ctrl+H", act: () => openFind(true) }, ...(CMT ? [CMT.menuItem()] : []), "-",
      { label: "쪽 미리보기", on: !document.body.classList.contains("norail"), key: "Ctrl+Shift+\\", act: () => toggleRail() },
      ...(window.NexaPrefs ? [{ label: "옵션…", act: () => NexaPrefs.open() }] : []),  // 옵션 창(공용 nexa-prefs.js - 세 화면 같은 자리: 화면 배치 초기화 바로 위)
      { label: "편집기 화면 배치 초기화", act: resetPageLayout },
    ], { right: true });
    $("#bnMine").onclick = () => save(true);
    NexaCmd.app("page", { openMenu, closeMenu });  // 기능 찾기 · 넣기 패널(공용 nexa-cmd.js) - 창은 이 화면의 메뉴 · 최근 쓴 것 = nexa-cmd-recent-page
    NexaCmd.add(pageCommands);
    $("#bnTheirs").onclick = async () => { const mine = S.deck ? deckJson() : null; if (await loadDeck(true)) { HIST.revive(mine); toast("밖의 버전을 불러왔습니다(내 편집은 Ctrl+Z 로 복구)", 4000); banner(false); cur = ed; S.pick = null; layout(); ed.refresh(); decorateAll(); sweepCells(); setStatus("saved", "저장됨"); } };
    document.addEventListener("mousedown", (e) => { if (!e.target.closest(".menu")) closeMenu(); });
    window.addEventListener("resize", () => { if (S.zoom === "fit") applyZoom("fit"); else pageLines(); });
    $("#selZoom").onchange = (e) => applyZoom(e.target.value);
    { let z = "1"; try { z = localStorage.getItem("nexaPageZoom") || "1"; } catch (e) { /* 기본값 */ } if ([...$("#selZoom").options].some((o) => o.value === z)) { $("#selZoom").value = z; applyZoom(z); } else if (+z) zoomFree(+z); }
    // Ctrl+휠 · Ctrl+= − 0 1 - 세 편집기 같은 기준(공용 nexa-zoom.js). 전에는 목록의 고정 값만 골랐다. Ctrl+0 = 폭 맞춤
    NexaZoom.bind({ host: $("#scroll"), get: () => +$("#paper").style.zoom || 1, set: (z) => zoomFree(z), fit: () => { $("#selZoom").value = "fit"; applyZoom("fit"); } });
    window.addEventListener("beforeunload", (e) => { if (S.dirty) { e.preventDefault(); e.returnValue = ""; } });
    setStatus("saved", "저장됨");
    if (new URLSearchParams(location.search).get("print") === "1") {
      if (document.fonts && document.fonts.ready) await Promise.race([document.fonts.ready, new Promise((r) => setTimeout(r, 3000))]);  // 글꼴이 떠야 줄 나눔이 인쇄와 같다
      const shot = new URLSearchParams(location.search).get("shot");
      if (shot !== null) { try { await printShot(+shot); } catch (e) { shotBlank(String((e && e.message) || e)); document.body.dataset.ready = "err"; } return; }
      enterPrint(); document.body.classList.add("printing"); return;
    }  // 서버의 Chrome 인쇄(PDF) - 커서·초점 없이 그대로 찍힌다
    ENG = engineNotice({ dirty: () => !!S.dirty, save: async () => { if (S.dirty) { stopSave(); await save(); } }, onChange: () => { if (S.zoom === "fit") applyZoom("fit"); } });
    await bindRequests(); bindSide(); mountComments(); poll();
    FOLLOW.start(3000);  // 밖의 변경(다른 창·AI 저장) 따라가기
    if (window.NexaLive) { LIVE = NexaLive.create({ api, base: BASE, deckId: () => S.id, tab: TAB, onVersion: (v) => FOLLOW.apply(v), onPresence: () => renderOthers(), chip: "#sessChip" }); setInterval(livePresence, 1000); }
    const first = blocks().find(T.isText); if (first) { ed.focus(); ed.select({ id: first.id, off: T.length(first.runs) }); }
    window.NexaPageEditor = { S, ed, save, undo, redo, poll, flow, live: () => LIVE, side: () => SIDE, rail: { draw: drawRail, page: currentPage, go: scrollToPage } };  // 시험·디버깅용
    document.body.dataset.ready = "1";  // 준비 끝 표지(세 편집기 · 보기 화면 같은 이름 - PG-117) - 리스너 · 첫 그리기 · 요청 · 따라 읽기까지. 인쇄(?print=1)로 일찍 끝나거나 예외면 서지 않는다
  }
  init();
})();
