/* nexa-slide 편집기 - 덱 JSON 편집(자동 저장·외부 변경 감지·요청 메모·검사·기록·발표·PPTX 내보내기).
   렌더링은 render.js(Render.*) 가 한다. 서버 API 는 server.py 참고.

   화면 구성(Genspark 작업 화면 방식 차용, 슬라이드 디자인은 기존 그대로)
     머리줄     덱 탭 · 저장 상태 · 세션 칩 · 발표 · 기록 · 내보내기 ▾ · 더보기 ⋯ · 오른쪽 패널
     왼쪽 레일  썸네일(초안·대기·처리 중 요청 / 검사 배지) · 끌어서 순서 · 폭 조절
     모드 바    편집(E) · 선택(M) · 그리기(D) · 실행 취소 · 추가 ▾ · 검사 · ✨ 레이아웃 고치기 · ✨ 다듬기
     서식 줄    (편집 모드 + 요소 선택) 글꼴 · 크기(px/pt·프리셋) · 글자색 · 굵게 · 정렬 · 줄 간격 · 채우기 · 테두리 · 복제 · 삭제 · 잠금 · 위치 조정
     캔버스     확대(10~300%·맞춤·Ctrl+휠) · 요청 표시(번호 배지·영역) · 메모 팝오버 · 보낼 요청 바
     아래       노트 · 개요 · 검사 탭 · 이전/쪽 번호/다음 · 확대 슬라이더
     오른쪽     속성(전체) · 요청 목록 · 기록(자동 백업으로 되돌리기) */
(function () {
  "use strict";
  // 허브 중계(/w/<id>/studio/)로 열렸으면 그 접두를 서버 경로(/api·/out·그림) 앞에 붙인다. 작업 공간 서버로 바로 열면 빈 값(지금과 같음).
  const BASE = (location.pathname.match(/^\/w\/[^/]+/) || [""])[0];
  const HUB_WS = BASE ? decodeURIComponent(BASE.slice(3)) : null;  // 허브 경유일 때 중계 이름 - 허브 API(/api/share)가 이 이름으로 작업 공간을 찾는다
  window.RENDER_BASE = BASE + "/";
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const esc = (s) => Render.esc(s == null ? "" : s);
  const GRID = 8, SW = 1280, SH = 720;
  const LS = { get(k, d) { try { const v = localStorage.getItem("nexa-" + k); return v == null ? d : v; } catch (e) { return d; } },
               set(k, v) { try { localStorage.setItem("nexa-" + k, v); } catch (e) { /* 저장소 없음 */ } } };
  /** 옵션 창(공용 nexa-prefs.js)의 켬/끔 - 기본 켬 · 모듈이 없으면 늘 켬. 동기(localStorage 를 바로 읽는다) */
  const PREF = (id) => !window.NexaPrefs || NexaPrefs.get(id);
  // 옵션 창 '성능' 항목 - 끄면 그 기능을 쓰지 않을 뿐 덱 내용 · 저장 · 내보내기는 같다. 덱을 읽기 전에 등록한다(store 항목의 값을 처음부터 그 키로 읽게)
  if (window.NexaPrefs) {
    NexaPrefs.app("slide");
    NexaPrefs.common({ chgKey: "nexa-chgOff", side: () => SIDE, live: () => LIVE });  // 변경 표시 끄개 = 변경 탭 [표시 끄기]와 같은 키(keys.off "chgOff")
    NexaPrefs.add({ id: "autoCheck", group: "슬라이드", label: "저장할 때마다 자동 검사", help: "끄면 저장 뒤의 레이아웃 검사를 건너뛰어 가벼워집니다. 검사 결과는 [다시 검사]를 눌러야 새로 나옵니다(그 전 결과는 '지난 결과'로 표시)",
      apply: (on) => { if (on && S.check && S.check.stale) scheduleCheck(0); } });
    NexaPrefs.add({ id: "liveThumbs", group: "슬라이드", label: "편집 중 미리보기 바로 갱신", help: "끄면 고칠 때마다 왼쪽 미리보기를 다시 그리지 않고 편집이 멈춘 뒤 한 번에 그립니다. 슬라이드를 바꾸거나 저장하면 바로 맞춥니다",
      apply: (on) => { if (on) thumbFlush(); } });
    NexaPrefs.add({ id: "overflowHint", group: "슬라이드", label: "넘침 예상 표시", help: "끄면 글을 고치는 동안 상자 높이를 재지 않아 입력이 가벼워집니다. '넘침 예상' 안내가 나오지 않습니다(다음 편집부터)" });
    NexaPrefs.add({ id: "langTag", group: "슬라이드", label: "코드 언어 이름표", help: "끄면 캔버스의 코드 블록 오른쪽 위 언어 이름표를 그리지 않습니다(⋯ 더보기의 같은 항목과 값을 같이 씁니다)",
      store: { key: "nexa-langTag", get: () => LS.get("langTag", "1") === "1", set: (on) => LS.set("langTag", on ? "1" : "0") }, apply: () => { renderMarks(); renderProps(); } });
  }
  // 아직 남기지 않은 요청 입력 - 덱·슬라이드(·요소)별로 보관해 슬라이드를 옮겨 다녀도·새로 고쳐도 남는다
  // 중계로 열면 여러 작업 공간이 한 주소(origin)의 저장소를 같이 쓰므로 작업 공간 이름을 앞에 붙여 섞이지 않게 한다
  const NS = BASE ? BASE.slice(3) + ":" : "";
  const typed = (key) => LS.get("typed-" + NS + key, "");
  const keep = (key, v) => { try { if (v.trim()) localStorage.setItem("nexa-typed-" + NS + key, v); else localStorage.removeItem("nexa-typed-" + NS + key); } catch (e) { /* 저장소 없음 */ } };

  // 편집기 창(탭) 식별자 - 변경 원장에서 "내 편집"(이 창에서 저장)과 다른 창의 저장을 구분한다. 탭마다 sessionStorage 가 따로라 새 탭은 새 id.
  const TAB = (() => { try { let t = sessionStorage.getItem("nexaTab"); if (!t) { t = (crypto.randomUUID ? crypto.randomUUID() : Math.random().toString(36).slice(2)).slice(0, 8); sessionStorage.setItem("nexaTab", t); } return t; } catch (e) { return Math.random().toString(36).slice(2, 10); } })();
  const S = {
    tokens: null, decks: [], id: null, deck: null, version: null, reqVersion: "0", savedJson: null,
    cur: 0, sel: null, undo: [], redo: [], dirty: false, saving: false, conflict: false,
    reqs: [], reqOnlySlide: true, layouts: [], preview: false, pngs: [], renderAt: 0, editing: null, clip: null,
    brand: {}, session: null, check: null, chkOnlySlide: true, chkBox: null, template: null,
    multi: [], multiSlide: null,
    chgMark: {},  // 변경 표시 - { [덱 id]: { [장 id]: Set(요소 id) } } (옆 패널의 변경 목록·표시 상태는 공용 nexa-side.js 의 SIDE.P)
    mode: LS.get("mode", "edit"), tool: "rect", zoom: null, btab: LS.get("btab", "notes"), memo: null, drawing: null, pan: null,
  };

  // ---------------------------------------------------------------- 공통
  // api · toast · setStatus · banner · openMenu · closeMenu = 공용 뼈대(nexa-shell.js) - 시트·페이지와 같은 것
  let ENG = null;  // 엔진·설정 변경 안내(공용 NexaShell.engineNotice - bind 에서 만든다)
  const { api, toast, setStatus, banner, closeMenu, openMenu, engineNotice, keys: shellKeys } = NexaShell.create({
    base: BASE, tab: TAB, esc, toastMs: 2200, menuId: "menu", menuFlipGap: 4,
    // "보낼 요청" 바가 떠 있으면 토스트를 그 바로 위에(겹치지 않게), 아니면 기본 자리
    toastBottom: () => { const mb = $("#markbar"); return mb && mb.classList.contains("show") ? `${Math.max(70, window.innerHeight - mb.getBoundingClientRect().top + 10)}px` : ""; },
  });
  if (window.NexaClip && NexaClip.onNotice) NexaClip.onNotice((m, ms) => toast(m, ms));  // 클립보드가 낮춰 붙일 때의 까닭 알림(F10 · F11 - nexa-clip.js notice)
  const slide = () => (S.deck && S.deck.slides[S.cur]) || null;
  const elById = (id, s = slide()) => (s ? s.elements.find((e) => e.id === id) : null);
  const selEl = () => (S.sel ? elById(S.sel) : null);
  // 다중 선택 - 주 선택(S.sel) + 함께 고른 요소(S.multi, 그 슬라이드에서만 유효). Shift/Ctrl+클릭 · 빈 곳 끌어 범위 선택
  const selIds = () => { const s = slide(); if (!S.sel || !s) return []; const extra = S.multiSlide === s.id ? S.multi.filter((id) => id !== S.sel && elById(id)) : []; return elById(S.sel) ? [S.sel, ...extra] : []; };
  const selEls = () => selIds().map((id) => elById(id)).filter(Boolean);
  const isMulti = () => selIds().length > 1;
  const isLine = (e) => e && (e.type === "line" || e.type === "arrow");
  const snap = (v, free) => (free ? Math.round(v) : Math.round(v / GRID) * GRID);
  const clone = (o) => JSON.parse(JSON.stringify(o));
  const deckJson = () => JSON.stringify(S.deck);


  // ---------------------------------------------------------------- 기록(실행 취소)·저장
  function snapshot() { HIST.push(); }  // 기록·되돌리기·봉인은 공용(nexa-doc.js 의 history · 세 편집기가 같은 기준)
  // AI 가 처리 중인 곳을 고치기 시작하면 한 번 알린다(잠그지 않음 - 저장은 병합되고 같은 곳은 사람 값이 남는다). 동시 편집 2단계 - docs/collab.md
  const aiWarned = new Set();
  function aiBusyWarn() {
    const s = slide(); if (!s || !S.reqs) return;
    const mine = new Set(selIds());
    for (const r of S.reqs) {
      if (r.status !== "working" || r.slide !== s.id) continue;
      const els = r.elements && r.elements.length ? r.elements : r.element ? [r.element] : [];
      const hit = els.length ? els.find((id) => mine.has(id)) : null;
      const k = `${r.id}:${hit || "slide"}`;
      if ((els.length && !hit) || aiWarned.has(k)) continue;
      aiWarned.add(k);
      notice(`${agentName()} 가 ${hit ? "이 요소를" : "이 슬라이드를"} 처리하는 중입니다 - 지금 고치면 AI 의 변경과 합쳐지고, 같은 곳은 내 값이 남습니다`, []);  // 머리 아래 안내 띠 - 편집 뒤 토스트(바꿨습니다 등)에 덮이지 않게
      return;
    }
  }
  function updUndo() { $("#undoBtn").disabled = !S.undo.length; $("#redoBtn").disabled = !S.redo.length; }
  // 남의 변경(다른 창·AI·병합 저장)을 받은 뒤의 실행 취소는 내 편집만 되돌린다 - NexaMerge.seal/undoTarget(nexa-merge.js, docs/collab.md 1단계)
  const HIST = NexaDoc.history({ state: S, json: () => deckJson(), max: 150, beforePush: () => aiBusyWarn(), onChange: () => updUndo(), apply: (deck) => { S.deck = deck; afterChange(true); }, onKept: (n) => toast(`그 뒤 다른 창·AI 가 고친 ${n}곳은 되돌리지 않았습니다(밖의 변경은 변경 탭에서 되돌립니다)`, 4000) });
  const undo = () => HIST.undo(), redo = () => HIST.redo();
  /** 변경 후: 화면 갱신 + 자동 저장 예약 */
  function afterChange(full) {
    if (S.cur >= S.deck.slides.length) S.cur = S.deck.slides.length - 1;
    if (S.sel && !selEl()) S.sel = null;
    S.dirty = true; setStatus("dirty", "저장 대기");
    cmtOrphans(slide());
    updUndo();
    if (full) { renderAll(); ensureThumbVisible(S.cur); } else { renderCanvas(); thumbSoon(S.cur); renderProps(); renderFtb(); renderOutline(); }
    scheduleSave();
  }
  // 미리보기 미루기 - 옵션 '편집 중 미리보기 바로 갱신'(liveThumbs)을 끄면 고친 슬라이드 번호를 모아 두었다가 편집이 멈춘 뒤(1.5초) 한 번에 그린다.
  //   슬라이드를 바꾸면(renderAll → renderThumbs 가 모두 그림 · 모아 둔 것을 비운다) · 저장하면(onSaved → thumbFlush) 바로 맞춘다
  let thumbT = 0;
  const thumbWait = new Set();
  function thumbSoon(i) { if (PREF("liveThumbs")) { renderThumb(i); return; } thumbWait.add(i); clearTimeout(thumbT); thumbT = setTimeout(thumbFlush, 1500); }
  function thumbFlush() { clearTimeout(thumbT); thumbT = 0; const l = [...thumbWait]; thumbWait.clear(); for (const i of l) if (S.deck && i < S.deck.slides.length) renderThumb(i); }
  /** 저장 뒤 검사 - 옵션 '저장할 때마다 자동 검사'(autoCheck)를 끄면 건너뛰고 지금 결과를 '지난 결과'로 표시한다(다시 검사 단추 · 수동 검사는 그대로) */
  function checkSoon() {
    if (PREF("autoCheck")) { scheduleCheck(); return; }
    if (S.check && !S.check.stale) { S.check.stale = true; renderCheck(); }
  }
  // 자동 저장 - 상태기계는 공용(nexa-doc.js · 시트·페이지 편집기와 같이 쓴다). 여기는 슬라이드 고유: 보내는 방법(작업 저장·action) · 합친 뒤 선택 보정·그리기·알림
  const SAVER = NexaDoc.saver({
    state: S, api, setStatus, banner, toast, id: () => S.id, json: () => deckJson(), delay: 700, errorMs: 2200,
    send: async (body, force, extra) => {
      // S.saveMeta - 기록에서 되돌리기처럼 원장에 action 을 남길 저장(시트와 같다). 상태에 두어, 저장 중이라 미뤄진 다음 저장도 그 action 으로 나간다. 실패하면 되돌려 둔다
      const meta = extra || S.saveMeta; S.saveMeta = null; extra = meta;
      const qs = extra ? "&" + new URLSearchParams(extra).toString() : "";
      // 병합 저장(merge=1) - 그 사이 다른 창·AI 가 저장했어도 서버가 요소 단위로 합친다(같은 곳은 나중 저장인 내 값). 409 는 기준본을 모를 때뿐
      // 작업 저장(동시 편집 3-4 다) - 큰 덱에서 조금 고쳤으면 바뀐 것만 POST /api/ops 로. 복원·강제 저장과 작업으로 보낼 수 없는 경우는 PUT
      let r = force || extra ? null : await NexaMerge.trySaveOps(api, S.id, S.version, S.savedJson, body);
      if (!r) r = await api("PUT", `/api/deck/${S.id}?base=${encodeURIComponent(S.version || "")}${force ? "&force=1" : "&merge=1"}${qs}`, JSON.parse(body));
      if (!r.ok && meta && !S.saveMeta) S.saveMeta = meta;
      return r;
    },
    beforeMerged: (now) => { HIST.seal(now); },  // 남의 변경은 내 실행 취소에 섞지 않는다
    onMerged: (r) => {
      if (S.cur >= S.deck.slides.length) S.cur = Math.max(0, S.deck.slides.length - 1);
      if (S.sel && !selEl()) S.sel = null;
      renderAll(); checkSoon();
      const nt = NexaMerge.notice(r.data.conflicts);
      const dn = r.viaOps ? NexaMerge.droppedNotice(r.data) : "";
      if (r.data.conflicts && r.data.conflicts.length) { notice(nt.text, [{ act: "changes", label: "변경 보기", primary: true }]); $("#noticeMsg").title = nt.detail; } else toast(dn ? nt.text + "\n" + dn : nt.text, dn ? 7000 : 3500);
    },
    onSaved: () => { thumbFlush(); checkSoon(); },  // 저장하면 미뤄 둔 미리보기를 바로(liveThumbs) · 검사는 옵션 autoCheck 를 따른다
    conflictText: () => "저장하려는 사이 덱 파일이 밖에서(Claude 등) 바뀌었고, 자동으로 합칠 수 없습니다(서버가 다시 시작됨 등). 어느 쪽을 남길까요?",
  });
  const scheduleSave = SAVER.schedule, save = SAVER.save, stopSave = SAVER.cancel;

  // ---------------------------------------------------------------- 불러오기·외부 변경 감지
  /** drawNow = 덱을 바꾼 같은 틱에 캔버스 · 썸네일을 먼저 그린다(PG-198 - 가져오기 직후 아래 loadReqs 를 기다리는 사이 앞 덱 렌더가 남던 틈). 덱 열기 · 다시 읽기는 그대로 */
  async function loadDeck(id, keep, drawNow) {
    const savedSince = NexaDoc.readMark(S, () => poll(true));
    // 읽기·받을지 판정·실행 취소 정리는 공용 뼈대(nexa-doc.js 의 read · accept - 세 편집기가 같은 기준). 시트·페이지 문서면 그 편집기로 옮긴다
    const got = await NexaDoc.read({ base: BASE, id, keep, kind: "deck", toast, setStatus, what: "덱을" });
    if (!got) return false;
    const deck = got.deck;
    if (!NexaDoc.accept(S, { keep: keep && S.id === id, editing: S.editing, savedSince, scheduleSave, hist: HIST, dump: deckJson })) return false;  // 다시 읽는 사이 내가 고쳤다 - 읽은 것을 버린다
    if (SIDE && S.id !== id) SIDE.reset();  // 덱을 바꿨다(한 창에서 여러 덱) - 앞 덱의 변경 목록·묶음별 표시를 비우고 아래에서 새로 받는다
    if (S.id !== id) S.pngs = [];  // 앞 덱의 렌더 그림을 새 덱에 보이지 않게 - 새 목록은 아래에서 기다리지 않고 받는다(PG-117)
    S.id = id; S.deck = deck; S.version = got.version; S.savedJson = deckJson();
    Render.setDeckFonts(deck.fontPreset);  // 덱 글꼴 세트(있으면)
    S.dirty = false; S.conflict = false; banner(false);
    if (!keep) { S.cur = 0; S.sel = null; closeMemo(); }
    if (S.cur >= deck.slides.length) S.cur = Math.max(0, deck.slides.length - 1);
    if (S.sel && !selEl()) S.sel = null;
    setStatus("saved", "저장됨"); updUndo();
    renderDeckTabs();
    if (drawNow) { S.reqs = []; renderThumbs(); renderCanvas(); }  // 앞 덱의 요청은 새 덱 것이 아니다 - 비우고 그린다(바로 아래 loadReqs 가 새 목록을 채운 뒤 renderAll)
    await loadReqs();  // 요청 표시(썸네일 배지 · 캔버스 표시)는 첫 그리기에 들어가므로 기다린다 - 아직 문서를 그리기 전이라 "보이는데 입력이 안 먹는" 구간이 아니다
    // 아래 둘은 기다리지 않는다(PG-117) - 첫 loadDeck 가 끝나야 init 이 입력 리스너를 다는데, 그리기 뒤에 기다리면 서버가 느릴 때 덱은 보이는데 키 · 마우스가 안 먹었다.
    //   렌더 그림 목록 = 미리 보기 칸만(도착하면 renderPng · 그 사이 덱을 바꿨으면 loadPngs 가 버린다) · 변경 목록 = 옆 패널 · 배지만(loadChanges 가 덱 id 를 비교해 버리고 도착하면 redraw)
    loadPngs().then(() => { if (S.id === id) renderPng(); }).catch(() => {});
    S.chkBox = null; scheduleCheck(50);
    renderAll(); revealThumb(S.cur, true);
    if (SIDE) {
      if (SIDE.tab() === "hist") SIDE.loadHist();
      if (keep) await SIDE.loadChanges();  // 다시 읽기(reloadExternal)는 받은 원장으로 무엇이 바뀌었는지 알리므로 기다린다 - 리스너는 이미 달려 있다
      else SIDE.loadChanges().catch(() => {});
    }
    if (!keep) refreshLinks(null, true);  // 시트 연결 - 원본이 바뀌었으면 따라 바꾼다(바뀐 것이 있을 때만 알림)
    return true;
  }
  // 갱신 - 실시간 연결(nexa-live.js SSE, 동시 편집 2단계)이 살아 있으면 바뀔 때마다 applyVersion 이 바로 불리고, 2초 폴링은 15초 안전망만.
  // 끊기면 예전처럼 2초 폴링. 둘 다 같은 applyVersion 을 거친다(처리 중에 온 것은 하나만 남겨 이어서)
  // 판을 보고 "고치는 중이면 저장, 아니면 다시 읽기"는 공용(nexa-doc.js 의 follower · 세 편집기가 같은 기준). 여기는 슬라이드 고유의 일만
  let LIVE = null;
  const FOLLOW = NexaDoc.follower({
    state: S, api, id: () => S.id, ready: () => !!S.id, live: () => LIVE, onError: () => setStatus("error", "서버 끊김"),
    before: async (v) => { if (v.session) renderSession(v.session, v.activity); await checkWorkspace(v); await RQ.sync(v); },  // 세션 표시 · 작업 공간(덱 목록·설정·엔진) · 요청 파일
    gone: () => S.id === S.goneId,  // 지우는 중인 덱 - 다음 덱을 열기 전에 다시 읽으면 404
    editing: () => !!S.editing, save: async () => { stopSave(); await save(); },
    reload: () => reloadExternal("밖에서 바뀐 덱을 다시 불러왔습니다"),
    after: async (v, gone) => { if (!gone && SIDE && v.changes !== undefined && v.changes !== SIDE.P.ver) { if (SIDE.paused()) SIDE.P.loaded = false; else await SIDE.loadChanges(); } },  // 내 저장·다른 창·Claude·빌드 - 원장이 자라면 변경 탭 갱신 · 변경 표시를 끈 동안은 읽지 않는다(옵션 changes - 켜거나 변경 탭을 열 때)
  });
  const poll = FOLLOW.poll, applyVersion = FOLLOW.apply;
  /** 함께 보는 사람에게 내 위치 - 장·고른 요소·글 편집 중(바뀔 때만 보낸다) */
  function livePresence() { const s = slide(); if (LIVE && s) LIVE.where({ slide: s.id, els: selIds() }, !!S.editing); }

  // ---------------------------------------------------------------- 옆 패널의 기록 · 변경(서버 원장) - 공용 nexa-side.js(페이지·시트와 같은 코드·같은 기본 동작)
  // 편집기·Claude·빌드·외부의 모든 변경을 서버가 decks/.history/<덱>/changes.jsonl 에 남기고 편집기는 묶음(group)과 슬라이드별 최근 수정(recent)을 받아 그린다.
  // 비교 규칙은 서버 deckdiff.py 한 곳. 확인함 · 최근 3개 표시 · 표시 끄기 · 묶음별 표시 · 직전으로 · 기록 되돌리기는 공용 모듈이 하고,
  // 여기는 슬라이드 고유의 일만: 그 장·요소로 가기 · 표시(썸네일 배지·개요 배지·캔버스 점선 = S.chgMark) · 기록의 덱으로 바꾸기 · 슬라이드의 글(번호 칸·병합 충돌 상세)
  const ORG = { editor: "편집기", claude: "AI", build: "빌드", external: "외부" };
  let SIDE = null;  // init 처음에 mountSide - 그 전에는 변경·기록 일을 건너뛴다
  const chgOf = (sid) => (S.chgMark[S.id] || {})[sid];
  /** 병합 저장의 같은 곳 충돌 - 어디서, 누구 값이 남았고 무엇이 졌는지(진 값은 여기와 원장에만 남는다) */
  function mergeHtml(g) {
    const cs = (g.merge && g.merge.conflicts) || []; if (!cs.length) return "";
    const where = (p) => String(p || "").replace(/^slides\//, "장 ").replace(/^sheets\//, "탭 ").replace(/\/elements\//, " · ").replace(/\/cells\//, " · ").replace(/\//g, " · ");
    const short = (v) => { const t = v == null ? "(없음)" : typeof v === "string" ? v : JSON.stringify(v); return t.length > 60 ? t.slice(0, 60) + "…" : t; };
    const who = g.origin === "claude" ? "AI" : "이 저장";
    return `<details class="chg-mg"><summary>같은 곳 충돌 ${cs.length}건 - 남은 값·진 값</summary>${cs.map((c) => {
      const keptMine = c.kept === "ours", lost = keptMine ? c.theirs : c.ours;
      return `<div class="chg-el"><code>${esc(where(c.path))}</code> ${esc(c.rule || "")} → <b>${keptMine ? esc(who) : "먼저 저장된"} 값</b>을 남김${c.rule ? "" : `<div class="chg-tx">진 값 <s>${esc(short(lost))}</s></div>`}</div>`;
    }).join("")}</details>`;
  }
  // ---------------------------------------------------------------- 댓글(스레드) - 공용 nexa-comments.js(세 화면 같은 패널 · 표지 · 명령 · 문구). 요청 메모(💬 · 요청 탭)와 별개.
  // 여기는 슬라이드 어댑터만: 저장 = slide.comments · anchor = {el, x, y}(요소 - x,y 는 요소가 사라졌을 때 남길 자리) | {x, y}(슬라이드 좌표) · 표지 = 요소 오른쪽 위 또는 그 점
  var CMT = null;
  const cmtLast = new Map();  // "장 id/요소 id" → 마지막으로 본 요소 오른쪽 위 - 요소가 지워지면 댓글을 그 자리 {x, y} 로 남긴다
  const cmtTopRight = (el) => { const b = boxOf(el); return { x: Math.round(b.x + b.w), y: Math.round(b.y) }; };
  function cmtPoint(a, s = slide()) {
    if (!a) return null;
    if (a.el && s) { const el = elById(a.el, s); if (el) { const p = cmtTopRight(el); cmtLast.set(s.id + "/" + a.el, p); return p; } }
    return typeof a.x === "number" && typeof a.y === "number" && Number.isFinite(a.x) && Number.isFinite(a.y) ? { x: a.x, y: a.y } : null;
  }
  /** 지운 요소에 달린 댓글 → 그 요소가 있던 자리 {x, y}(afterChange - 지운 편집과 같은 실행 취소 단계) */
  function cmtOrphans(s) {
    if (!s || !Array.isArray(s.comments) || !s.comments.length) return;
    for (const t of s.comments) {
      const a = t && t.anchor; if (!a || !a.el || elById(a.el, s)) continue;
      const p = cmtLast.get(s.id + "/" + a.el) || (typeof a.x === "number" && typeof a.y === "number" ? { x: a.x, y: a.y } : null);
      t.anchor = p ? { x: p.x, y: p.y } : {};
    }
  }
  function cmtAnchorOf(el) { const p = cmtTopRight(el); return { el: el.id, x: p.x, y: p.y }; }
  function cmtLabel(a) {
    const el = a && a.el ? elById(a.el) : null;
    if (!el) return "슬라이드 위 자리";
    const tx = String(el.text || el.title || (Array.isArray(el.items) && el.items[0] && (el.items[0].text || el.items[0])) || "").replace(/<[^>]*>|\*\*|\[\[|\]\]/g, "").split("\n")[0].trim();
    const word = TYPE_KO[el.type] || el.type;
    return tx ? `${word} · ${tx.length > 24 ? tx.slice(0, 24) + "…" : tx}` : `${word} ${el.id}`;
  }
  function mountComments() {
    if (!window.NexaComments) return;
    CMT = NexaComments.mount({ host: "#tab-cmts", toast, api, adapter: {
      list: () => (slide() && slide().comments) || [],
      save: (l) => { const s = slide(); if (!s) return; if (l.length) s.comments = l; else delete s.comments; },
      undo: (fn) => { snapshot(); fn(); afterChange(); },
      anchorFromSelection: () => { const el = selEl(); if (el) return cmtAnchorOf(el); return slide() ? { x: 24, y: 48 } : null; },  // 고른 것이 없으면 슬라이드 왼쪽 위(PowerPoint 와 같다)
      anchorRect: (a) => cmtPoint(a),
      reveal: (a) => { if (a && a.el && elById(a.el)) select(a.el); },
      label: cmtLabel,
      scope: () => (slide() ? slide().id : ""),
      scopeLabel: () => (slide() ? `슬라이드 ${S.cur + 1}` : ""),
      layer: () => $("#cmtMarks"), scale: () => scale,
      order: (a) => { const p = cmtPoint(a); return p ? Math.round(p.y / 40) * 100000 + p.x : null; },  // 위 → 아래(40px 띠) · 왼 → 오른
      showPanel: () => switchTab("cmts"),
      onCount: (n) => { const c = $("#cmtCnt"); if (c) { c.textContent = n || ""; c.hidden = !n; c.style.display = n ? "" : "none"; } },
      canComment: () => !!slide() && !$("#present").classList.contains("show") && !$("#addDlg").classList.contains("show"),
    } });
  }
  function mountSide() {
    if (!window.NexaSide) return;
    SIDE = NexaSide.mount({
      api, toast, LS, tab: TAB, id: () => S.id, title: () => S.id || "", ready: () => !!S.id && S.id !== S.goneId,  // 방금 지운 덱 - 예약돼 있던 갱신이 지운 id 로 나가지 않게
      ownTabs: true, panel: (t) => "#tab-" + t, count: "#chgCnt", first: "props", unit: "장", keys: { filter: "chgFilter", off: "chgOff" },
      heading: (t) => `${t === "hist" ? "기록" : "변경"} - ${S.id || ""}`,
      filters: [["all", "전체", "모든 변경 - 편집기·Claude·빌드·외부"], ["mine", "편집", "현재 편집기에서 수정"], ["editor", "협업", "다른 편집기에서 수정"],
        ["claude", "AI", "AI에서 수정, 파일 직접 수정은 추정"], ["build", "빌드", "build_deck 으로 content 에서 덱을 다시 만든 변경"],
        ["external", "외부", "출처를 알 수 없는 변경 - 파일 수동 복사·수정, 서버가 꺼진 사이의 변경"]],
      info: (keep) => `편집기·Claude·빌드·외부에서 덱이 바뀔 때마다 서버가 원장(덱당 최근 ${keep || 1000}건)에 남깁니다. 항목을 누르면 그 장·요소로 갑니다. 확인하지 않은 변경(내 편집 포함)은 썸네일 배지와 캔버스 파란 점선으로 표시하고, "확인함"은 지금까지를 미표시로, "최근 3개 표시"는 최근 묶음 3개를 표시, "표시 끄기"는 기록을 보지 않고 작업할 때 모든 표시를 감춥니다. 묶음마다 "표시/숨기기". 장기 보관을 대신하지 않습니다 - 되돌리기는 백업(최근 50개)이 남아 있을 때만.`,
      say: {
        here: "현재 편집기에서 수정", other: (t) => `다른 편집기(${t})에서 수정 - 협업`, ai: "Claude 세션", doc: "덱",
        seen: "최근 변경까지 확인한 것으로 - 모든 묶음을 미표시로 바꾼다(묶음마다 '표시'로 다시 볼 수 있다)",
        recent: "가장 최근 변경 묶음 3개를 표시한다(내 편집 포함) - 묶음마다 '표시'를 누르는 것과 같다",
        off: (off) => (off ? "변경 표시를 다시 켠다(묶음별 표시 상태는 그대로)" : "변경 기록을 보지 않고 작업 - 배지·점선을 모두 감춘다(묶음별 표시 상태는 그대로)"),
        tg: (on, mine) => `이 묶음의 변경을 썸네일 배지·캔버스 파란 점선으로 ${on ? "그만 표시" : "표시"}${mine ? "(내 편집은 기본으로 표시하지 않는다)" : ""}`,
        more: (n) => `요소 ${n}개 더`,
        histHint: "편집기가 저장할 때마다·build 로 덮어쓰기 전·밖에서 바뀌기 직전에 남긴 자동 백업이다(최근 50개 - 장기 보관이 아니다). 무엇이 바뀌었는지는 변경 탭. 되돌리면 지금 상태도 기록에 남으므로 다시 돌아올 수 있다(Ctrl+Z 도 가능).",
        histEmpty: "기록이 없다.",
      },
      infoCls: "ib chg-ibtn", hintStyle: "margin:0", recentWrap: "hscroll", fold: 0,
      groupExtra: mergeHtml,
      itemHead: (it) => `<b>${it.idx + 1}.</b> ${esc(it.title || "")}`,
      recentRow: (r, k, { orgBadge, ago }) => { const a = ago(r.ts); return `<tr data-csid="${esc(r.sid)}"><td class="n">${r.idx + 1}</td><td class="t" title="${esc(r.title || "")}${k ? ` - ${esc(k)}` : ""}">${esc(r.title || "")}</td><td class="o">${orgBadge(r)}</td><td class="hint a" title="${esc(r.ts || "")} (${esc(a && a !== "방금" ? a + " 전" : a)})">${esc(a)}</td></tr>`; },
      marks: (map) => {  // 표시할 변경 → S.chgMark[덱][장] = Set(요소 id) - 썸네일·개요 배지와 캔버스 점선이 chgOf 로 읽는다
        const mk = {}; for (const [sid, els] of map) mk[sid] = new Set(els.map((e) => e.id));
        S.chgMark = S.id ? { [S.id]: mk } : {};
        renderThumbs(); renderOutline(); if (!S.editing) renderCanvas();
      },
      goto: (sid, elId) => {
        const i = S.deck.slides.findIndex((s) => s.id === sid); if (i < 0) { toast("그 슬라이드가 지금은 없습니다"); return; }
        goSlide(i); revealThumb(i, true);
        if (elId && elById(elId)) { S.sel = elId; renderAll(); }
      },
      restore: async (d, file) => {  // 기록의 덱으로 - 실행 취소에 남기고 action restore 로 저장한 뒤 변경 목록을 다시 읽는다(기록 탭은 공용 모듈이 다시 읽는다)
        // 병합 저장(DR-P23) - 그 사이 다른 창·AI 가 저장한 다른 곳은 남는다(같은 곳은 되돌린 값). 전에는 덮어쓰기(force)라 그 저장분이 사라졌다
        if (!d.slides) { toast("기록을 읽지 못했습니다"); return false; }
        snapshot(); S.deck = d; S.deck.id = S.id; S.sel = null; afterChange(true); S.saveMeta = { action: "restore", note: file }; await save(false);
        await SIDE.loadChanges(); return true;
      },
    });
  }
  async function reloadExternal(msg) {
    if (!(await loadDeck(S.id, true))) return;  // loadDeck 가 원장도 다시 불러온다. 읽지 않았으면(읽는 사이 고쳤다 · 그 사이 지워졌다) 알리지 않는다
    const g = SIDE && SIDE.P.changes.find((x) => !SIDE.isMine(x));
    if (g && g.last > SIDE.seen()) notice(`${msg} - ${ORG[g.origin] || g.origin}${g.confidence === "inferred" ? "(추정)" : ""} · ${SIDE.chgSummary(g.summary) || "덱 설정"}. 되돌리려면 변경 탭에서(Ctrl+Z 는 내 편집만 되돌립니다).`, [{ act: "changes", label: "변경 보기", primary: true }]);
    else if (!(S.selfChange && Date.now() - S.selfChange < 5000)) toast(msg + " (바뀐 내용 없음)");
  }

  // 덱 목록·설정·엔진 변경 감지 - 지금 보는 슬라이드와 상관없이 머리 아래 안내 띠로 알린다.
  // 새 덱·지운 덱: 덱 탭을 바로 갱신(새로 고침 불필요)하고 [열기]를 준다. 설정·엔진: 화면을 새로 고쳐야 반영되므로 [새로 고침]을 준다.
  function notice(msg, acts) {
    $("#noticeMsg").textContent = msg;
    $("#noticeActs").innerHTML = (acts || []).map((a) => `<button class="chip sm${a.primary ? " primary" : ""}" data-nact="${esc(a.act)}" data-arg="${esc(a.arg || "")}">${esc(a.label)}</button>`).join(" ");
    $("#notice").classList.add("show");
  }
  async function checkWorkspace(v) {
    if (!v.deckIds) return;  // 이전 서버
    if (ENG) await ENG.check(v);  // 엔진·설정 변경 - 세 화면 같은 안내(설정은 아래 applyConfig 로 바로 다시 적용)
    const ids = v.deckIds.join(",");
    const W = S.ws;
    if (!W) { S.ws = { ids, decksVer: v.decksVer, config: v.config, engine: v.engine }; return; }
    if (ids !== W.ids || v.decksVer !== W.decksVer) {
      const before = new Set(S.decks.map((d) => d.id));
      const r = await api("GET", "/api/decks");
      if (r.ok) setDecks(r.data);
      const added = S.decks.filter((d) => !before.has(d.id));
      if (ids !== W.ids && !v.deckIds.includes(S.id)) {
        notice(`지금 보고 있는 덱(${S.id}) 파일이 없어졌습니다.`, [{ act: "reload", label: "새로 고침", primary: true }]);
      } else if (added.length) {
        notice(`새 덱 ${added.length}개가 생겼습니다 - ${added.map((d) => `${d.title || d.id}(${d.slides}장)`).join(", ")}. 위 덱 탭에도 추가했습니다.`,
          added.slice(0, 6).map((d, i) => ({ act: "open", arg: d.id, label: `${d.id} 열기`, primary: i === 0 })));
      }
      W.ids = ids; W.decksVer = v.decksVer;
    }
  }
  /** 설정(템플릿 색·글꼴·로고·제목)은 다시 불러와 바로 적용 - 새로 고침 불필요(ENG 가 설정이 바뀌었을 때 부른다) */
  async function applyConfig() {
    await loadConfig(); await loadFonts();
    S.tokens = await (await fetch("tokens.json", { cache: "no-store" })).json();
    Render.setTokens(S.tokens); $("#rs-css").textContent = Render.css();
    if (S.deck) { renderAll(); revealThumb(S.cur); }
  }

  // ---------------------------------------------------------------- 그리기(화면)
  function renderAll() {
    renderThumbs(); renderCanvas(); renderProps(); renderReqs(); renderNotes(); renderPng(); renderOutline(); renderCheck(); renderFtb(); renderCounter();
    location.hash = `${S.id}/${S.cur + 1}`;
  }
  // 덱 탭 막대(머리줄 - ☰ · ‹ 덱 탭들 ＋ ›) - 공용 nexa-decktabs.js(세 편집기 같은 모듈). 슬라이드만 쓰는 선택 항목: 끌어서·휠로 좌우 이동 · 예전 id(#deckTabs 등) · 탭 글(시트 ▦ · 시작 덱 ★)
  let TABS = null;
  function mountDeckTabs() {
    TABS = NexaDeckTabs.mount({ host: "#deckBar", api, toast, openMenu, decks: S.decks, onList: (l) => { S.decks = l; },
      ids: { list: "deckList", prev: "deckPrev", next: "deckNext", nav: "deckTabs" },  // 끌기 · 휠 · 탭 글(★ 종류 기호 제목) · 안내 문구 = 공용 기본(페이지·시트와 같다)
      id: () => S.id, go: (d) => switchDeck(d.id), make: () => deckNew(),
      retitled: (t) => { S.deck.title = t; S.savedJson = deckJson(); S.selfChange = Date.now(); },  // 곧 판이 바뀌어 다시 읽는다 - 내가 한 일이니 알림은 띄우지 않는다(시트·페이지와 같다)
      beforeCopy: async (id) => { if (S.dirty && S.id === id) await save(); },  // 고치던 덱을 복제 - 편집까지 복제되게 먼저 저장
      beforeGone: () => { S.goneId = S.id; }, goneFailed: () => { S.goneId = null; },  // 지우는 중인 덱 - 폴링이 지운 id 로 다시 읽지 않게
      gone: async (next) => { if (!next) location.href = BASE + "/studio/home.html"; else if (NexaKinds.of(next).kind !== "deck") location.href = NexaKinds.url(next); else await loadDeck(next.id); } });
  }
  function renderDeckTabs() { if (TABS) TABS.render(); }
  /** 덱 목록을 바꾼다(받은 목록 - 탭도 다시 그린다) */
  const setDecks = (list) => { if (TABS) TABS.set(list); else S.decks = list; };
  // 시트(엑셀) 문서 - kind:"sheet". 편집은 시트 화면(sheet.html)이 한다(docs/sheets.md)
  const isSheet = (d) => !!d && d.kind === "sheet";
  const sheetUrl = (id) => `sheet.html?deck=${encodeURIComponent(id)}`;
  // ---------------------------------------------------------------- 덱 관리 - 추가·이름(id)·제목·삭제(휴지통). 서버 /api/decks = CLI `nexa.py deck …`
  /** 새 문서 - 공용 대화 상자(nexa-newdoc.js)에서 슬라이드·시트·페이지 중 골라 만든다. 만든 뒤 그 문서의 편집기로 간다 */
  async function deckNew(kind) {
    const r = await NexaNewDoc.open({ api, kind }); if (!r) return;
    if (S.dirty) await save();
    if (r.kind && r.kind !== "deck") { location.href = NexaKinds.url(r); return; }
    // 덱 목록은 만들기 응답의 것을 바로 쓴다(예전 deckAdmin 과 같다) - 목록을 다시 받아 오는 사이 폴링이 새 덱을 "밖에서 생긴 덱"으로 알리지 않게
    let list = r.decks;
    if (!Array.isArray(list)) { const l = await api("GET", "/api/decks"); list = l.ok && Array.isArray(l.data) ? l.data : null; }
    if (list) setDecks(list);
    await loadDeck(r.id, false, Array.isArray(r.warnings)); toast(`만들었습니다: ${r.title || r.id}`, 4000);  // warnings 가 있는 응답 = 파일 가져오기(nexa-newdoc) - 같은 틱에 그린다(PG-198)
  }
  const reqsOf = (sid, st) => {  // 썸네일 배지 - 후속 요청은 thread 단위로 하나만 센다
    const l = S.reqs.filter((r) => r.slide === sid && (st ? r.status === st : r.status !== "done"));
    return [...new Map(l.map((r) => [r.thread || r.id, r])).values()];
  };
  function thumbHtml(s, i) {
    const dr = reqsOf(s.id, "draft").length, op = reqsOf(s.id, "open").length, wk = reqsOf(s.id, "working").length;
    return `<div class="thumb${i === S.cur ? " cur" : ""}" data-i="${i}" draggable="true"><span class="num">${i + 1}</span>
      <div class="vp">${Render.renderSlide(s, i + 1)}</div>
      <div class="tools"><button data-act="dup" title="슬라이드 복제" aria-label="복제">⧉</button><button data-act="del" title="슬라이드 삭제" aria-label="삭제">🗑</button></div>
      <div class="badges">${s.hidden ? `<span class="bd hid" title="숨김 슬라이드 - 발표·인쇄에서 건너뜀">숨김</span>` : ""}${dr ? `<span class="bd draft" title="보내지 않은 요청 메모">✎ ${dr}</span>` : ""}${op ? `<span class="bd req" title="세션에 보낸 요청(대기)">요청${op}</span>` : ""}${wk ? `<span class="bd work" title="세션 처리 중">처리${wk}</span>` : ""}${chgOf(s.id) ? `<span class="bd chg" title="내 편집이 아닌 변경이 있는 슬라이드 - 변경 탭">변경${chgOf(s.id).size || ""}</span>` : ""}${chkBadge(s.id)}</div></div>`;
  }
  function chkBadge(sid) {
    if (!S.check) return "";
    const its = S.check.issues.filter((x) => x.slide === sid && x.severity !== "INFO"); if (!its.length) return "";
    const e = its.filter((x) => x.severity === "ERROR").length;
    return `<span class="bd chk${e ? " err" : ""}" title="레이아웃 검사 - ERROR ${e} · WARNING ${its.length - e}">⚠ ${its.length}</span>`;
  }
  function fitThumbs() { $$("#left .thumb .vp").forEach((v) => { v.firstElementChild.style.transform = `scale(${v.clientWidth / SW})`; }); }
  /** 레일의 구분(섹션) - 슬라이드 section 필드 또는 장 표지(chapter) 레이아웃에서 시작. 접힌 구분은 브라우저에 기억(덱별) */
  const secName = (s) => (s.section ? String(s.section) : s.layout === "chapter" ? slideTitle(s) : "");
  const secFoldKey = () => "secfold-" + S.id;
  const secFolded = () => { try { return new Set(JSON.parse(LS.get(secFoldKey(), "") || "[]")); } catch (e) { return new Set(); } };
  function toggleSec(i) { const f = secFolded(); if (f.has(i)) f.delete(i); else f.add(i); LS.set(secFoldKey(), JSON.stringify([...f])); renderThumbs(); }
  function renderThumbs() {
    thumbWait.clear();  // 모두 다시 그린다 - 미뤄 둔 미리보기(thumbSoon)도 이것으로 맞는다
    const L = $("#railScroll"), top = L.scrollTop, folded = secFolded();  // 썸네일 목록 = 스크롤하는 안쪽 #railScroll(바깥 #left 는 손잡이 자리 - nexa-shell.css .nx-pane)
    $$("#left .thumb, #addSlide, #left .sechead").forEach((x) => x.remove());
    let html = "", fold = false, start = -1, n = 0;
    S.deck.slides.forEach((s, i) => {
      const name = secName(s);
      if (name) {
        if (start >= 0 && fold) html = html.replace("__SECN__", String(n));
        fold = folded.has(i); start = i; n = 0;
        html += `<div class="sechead${fold ? " fold" : ""}" data-sec="${i}" title="${fold ? "펼치기" : "접기"} - PPTX 구분(섹션)과 같다"><span class="tri">${fold ? "▸" : "▾"}</span><span class="nm">${esc(name)}</span>${fold ? `<span class="cnt">__SECN__장</span>` : ""}</div>`;
      }
      if (start >= 0) n++;
      html += thumbHtml(s, i).replace('class="thumb', `class="thumb${fold && i !== S.cur ? " secfold" : ""}`);
    });
    if (start >= 0 && fold) html = html.replace("__SECN__", String(n));
    L.insertAdjacentHTML("beforeend", html + `<button class="chip" id="addSlide">＋ 새 슬라이드</button>`);
    fitThumbs(); L.scrollTop = top;
  }
  function ensureThumbVisible(i) {
    const L = $("#railScroll"), t = $(`#left .thumb[data-i="${i}"]`); if (!L || !t) return;
    const lr = L.getBoundingClientRect(), tr = t.getBoundingClientRect(), m = 8;
    if (tr.top < lr.top) L.scrollTop -= lr.top - tr.top + m; else if (tr.bottom > lr.bottom) L.scrollTop += tr.bottom - lr.bottom + m;
  }
  function revealThumb(i, center) {
    const go = () => {
      const L = $("#railScroll"), t = $(`#left .thumb[data-i="${i}"]`); if (!L || !t) return;
      const lr = L.getBoundingClientRect(), tr = t.getBoundingClientRect();
      if ((tr.top < lr.top || tr.bottom > lr.bottom) && center) L.scrollTop += (tr.top + tr.height / 2) - (lr.top + lr.height / 2); else ensureThumbVisible(i);
    };
    go(); requestAnimationFrame(() => requestAnimationFrame(go));
  }
  function renderThumb(i) { const t = $(`#left .thumb[data-i="${i}"]`); if (!t) return renderThumbs(); t.outerHTML = thumbHtml(S.deck.slides[i], i); fitThumbs(); }

  // ---------------------------------------------------------------- 확대
  let scale = 1;
  function fitScale() { const vp = $("#vpEdit"); return Math.max(0.05, Math.min((vp.clientWidth - 24) / SW, (vp.clientHeight - 24) / SH)) || 0.5; }
  function fitStage() {
    scale = S.zoom ? S.zoom / 100 : fitScale();
    const st = $("#stage"), wr = $("#stageWrap");
    st.style.transform = `scale(${scale})`;
    wr.style.width = SW * scale + "px"; wr.style.height = SH * scale + "px";
    const pct = Math.round(scale * 100);
    $("#zoomSlider").value = pct; $("#zoomPct").textContent = pct + "%";
    $("#zoomFit").classList.toggle("on", !S.zoom);
    if (S.preview) { const vp2 = $("#vpPng"); $("#pngWrap").style.transform = `scale(${Math.min(vp2.clientWidth / SW, vp2.clientHeight / SH) || 0.5})`; }
    drawSel(); renderMarks(); placeMemo();
    if (CMT) CMT.refresh();  // 댓글 표지 · 패널(바뀐 것이 있을 때만 다시 그린다)
  }
  function setZoom(pct, anchor) {
    const vp = $("#vpEdit"), old = scale;
    S.zoom = pct == null ? null : Math.max(10, Math.min(300, Math.round(pct)));
    // 확대 기준점(마우스 위치)을 유지한다
    const ax = anchor ? anchor.x : vp.clientWidth / 2, ay = anchor ? anchor.y : vp.clientHeight / 2;
    const sx = (vp.scrollLeft + ax) / old, sy = (vp.scrollTop + ay) / old;
    fitStage();
    if (S.zoom) { vp.scrollLeft = sx * scale - ax; vp.scrollTop = sy * scale - ay; }
  }

  function renderCanvas() {
    const s = slide();
    $("#host").innerHTML = s ? Render.renderSlide(s, S.cur + 1) : "";
    fitStage();
  }
  function renderElementDom(el) {
    const node = $(`#host .rs-el[data-id="${CSS.escape(el.id)}"]`);
    if (node) node.outerHTML = Render.renderElement(el, S.cur + 1); else renderCanvas();
  }
  function boxOf(el) { return isLine(el) ? Render.lineBox(el) : el; }
  /** 클릭한 자리의 맨 바깥 요소(묶음 안의 자식을 눌러도 묶음이 잡힌다) */
  function topEl(target) { let n = target.closest("#host .rs-el"); while (n && n.parentElement) { const up = n.parentElement.closest("#host .rs-el"); if (!up) break; n = up; } return n; }
  // 묶음: 고른 요소(2개 이상, 잠기지 않은 것)를 한 요소(type group, children 은 묶음 상자 기준 좌표)로 · 풀기: 자식을 절대 좌표로 되돌리고 새 id
  function groupSel() {
    const s = slide(); if (!s) return;
    const els = selEls().filter((x) => !x.locked && x.type !== "group");
    if (els.length < 2) { toast("잠기지 않은 요소를 2개 이상 고르세요(묶음은 다시 묶지 않습니다)"); return; }
    if (els.some((x) => ["table", "plan-table", "table-obj", "chart"].includes(x.type))) { toast("표·차트는 묶을 수 없습니다 - PPTX 묶음에 넣지 못합니다"); return; }
    const bs = els.map(boxOf), x = Math.min(...bs.map((b) => b.x)), y = Math.min(...bs.map((b) => b.y)), w = Math.max(...bs.map((b) => b.x + b.w)) - x, h = Math.max(...bs.map((b) => b.y + b.h)) - y;
    snapshot();
    const kids = els.map((el) => { const c = clone(el); if (isLine(c)) { c.x1 -= x; c.x2 -= x; c.y1 -= y; c.y2 -= y; Object.assign(c, Render.lineBox(c)); } else { c.x -= x; c.y -= y; } return c; });
    const at = Math.min(...els.map((el) => s.elements.indexOf(el)));
    els.forEach((el) => s.elements.splice(s.elements.indexOf(el), 1));
    const g = { id: newElId(s), type: "group", x, y, w, h, children: kids };
    s.elements.splice(at, 0, g); select(g.id); afterChange();
  }
  function ungroupSel() {
    const s = slide(), g = selEl(); if (!s || !g || g.type !== "group") { toast("묶음 요소를 고르세요"); return; }
    snapshot();
    const at = s.elements.indexOf(g); s.elements.splice(at, 1);
    const ids = (g.children || []).map((c, i) => { const e = clone(c); e.id = newElId(s); if (isLine(e)) { e.x1 += g.x; e.x2 += g.x; e.y1 += g.y; e.y2 += g.y; Object.assign(e, Render.lineBox(e)); } else { e.x += g.x; e.y += g.y; } if (g.rot) e.rot = (e.rot || 0) + g.rot; s.elements.splice(at + i, 0, e); return e.id; });
    setSelection(ids); afterChange();
  }
  /** 스마트 가이드 선 - 끌기 중 #ov 에 덧그린다(drawSel 이 지운 뒤). 그리기는 공용(NexaObjects.guideHtml - 선은 #ov .guide 그대로 · 범위 선 · 같은 간격 · 같은 크기 표시는 .nx-gmarks) */
  function drawGuides(gs) {
    const ov = $("#ov"); if (!ov || !gs || !gs.length) return;
    ov.insertAdjacentHTML("beforeend", NexaObjects.guideHtml(gs, { cls: "guide", unit: "px", fullW: SW + "px", fullH: SH + "px" }));
  }
  /** 끌기 · 크기 조절의 목표(옮기기 공용 배선 · 표 끌기 옛 길이 같이 쓴다 - 0.26.57) = 슬라이드 테두리 · 가운데 · 안전 여백(템플릿 토큰 slide.pad) +
   *  움직이지 않는 요소의 상자(돌린 요소는 감싸는 상자 · 묶음은 묶음 상자 + 자식 상자). 쪽 번호 · 로고는 slide.elements 에 든 요소라 따로 재지 않는다(render.js renderSlide 는 elements 만 그린다) */
  function slideTargets(ids) {
    const s = slide(); if (!s) return null;
    const moving = new Set(ids), boxes = [], pad = +((S.tokens && S.tokens.slide) || {}).pad || 0;
    for (const x of s.elements) {
      if (moving.has(x.id)) continue;
      const rot = ROTATABLE(x) ? +x.rot || 0 : 0, b = boxOf(x);
      boxes.push(NexaObjects.rotBox({ x: b.x, y: b.y, w: b.w, h: b.h }, rot));
      if (x.type === "group" && !rot) for (const c of x.children || []) { const cb = boxOf(c); if (!(ROTATABLE(c) && (+c.rot || 0) % 360)) boxes.push({ x: x.x + cb.x, y: x.y + cb.y, w: cb.w, h: cb.h }); }
    }
    const fx = [0, SW / 2, SW], fy = [0, SH / 2, SH];
    if (pad > 0 && pad < SW / 2 && pad < SH / 2) { fx.push(pad, SW - pad); fy.push(pad, SH - pad); }  // 안전 여백 선(틀 선 - 전체 길이)
    return NexaObjects.targetsOf(boxes, { x: fx, y: fy });
  }
  var OBJ = null;  // 공용 개체 배선(초기화에서 건다) - var: drawSel 이 초기화보다 먼저 불려도 된다
  /** 선택 표시를 그리고, 공용 배선의 선택을 화면 상태(S.sel · S.multi)에 맞춘다(시트 markDrawings 와 같은 방식 · 조용히) */
  function drawSel() { drawSelOv(); if (OBJ) OBJ.select(selIds(), true); }
  function drawSelOv() {
    const ov = $("#ov"); const el = selEl();
    if (!el || S.editing || S.mode === "draw") { ov.innerHTML = drag && drag.mode === "marquee" ? marqueeHtml() : ""; drawChkBox(); return; }
    if (isMulti()) {  // 다중 선택 - 요소마다 얇은 상자 + 전체 묶음 상자(크기 조절 손잡이 없음)
      const els = selEls(), bw = 2 / scale, bs = els.map(boxOf);
      const x1 = Math.min(...bs.map((b) => b.x)), y1 = Math.min(...bs.map((b) => b.y)), x2 = Math.max(...bs.map((b) => b.x + b.w)), y2 = Math.max(...bs.map((b) => b.y + b.h));
      ov.innerHTML = bs.map((b, i) => `<div class="selbox multi${els[i].locked ? " locked" : ""}" style="left:${b.x - bw}px;top:${b.y - bw}px;width:${b.w + 2 * bw}px;height:${b.h + 2 * bw}px;border-width:${bw}px"></div>`).join("")
        + `<div class="selbox group" style="left:${x1 - 3 * bw}px;top:${y1 - 3 * bw}px;width:${x2 - x1 + 6 * bw}px;height:${y2 - y1 + 6 * bw}px;border-width:${bw}px"></div>` + (drag && drag.mode === "marquee" ? marqueeHtml() : "");
      drawChkBox(); return;
    }
    const b = boxOf(el), hs = 11 / scale, bw = 2 / scale;
    const rotv = ROTATABLE(el) && (+el.rot || 0) % 360 ? +el.rot : 0;  // 돌린 요소 - 선택 상자·손잡이를 요소 가운데 기준으로 같이 돌린다(페이지·시트와 같은 기준)
    let h = (rotv ? `<div class="selrot" style="position:absolute;left:0;top:0;width:0;height:0;transform-origin:${b.x + b.w / 2}px ${b.y + b.h / 2}px;transform:rotate(${rotv}deg)">` : "") + `<div class="selbox${el.locked ? " locked" : ""}${S.mode === "pick" ? " pick" : ""}" style="left:${b.x - bw}px;top:${b.y - bw}px;width:${b.w + 2 * bw}px;height:${b.h + 2 * bw}px;border-width:${bw * (S.mode === "pick" ? 1.5 : 1)}px"></div>`;
    if (isTbl(el)) h += cellSelHtml(el) + gutterHtml(el);
    if (!el.locked && S.mode === "edit") {
      const pts = isLine(el) ? [["p1", el.x1, el.y1], ["p2", el.x2, el.y2]]
        : [["nw", b.x, b.y], ["n", b.x + b.w / 2, b.y], ["ne", b.x + b.w, b.y], ["e", b.x + b.w, b.y + b.h / 2],
           ["se", b.x + b.w, b.y + b.h], ["s", b.x + b.w / 2, b.y + b.h], ["sw", b.x, b.y + b.h], ["w", b.x, b.y + b.h / 2]];
      h += pts.map(([d, x, y]) => `<div class="hd" data-h="${d}" data-nxh="${d}" style="left:${x - hs / 2}px;top:${y - hs / 2}px;width:${hs}px;height:${hs}px;border-width:${bw}px;cursor:${d.length === 2 && d[0] !== "p" ? d + "-resize" : d === "n" || d === "s" ? "ns-resize" : d === "e" || d === "w" ? "ew-resize" : "move"}"></div>`).join("");
      // 회전 손잡이 - 위쪽 가운데 바깥(페이지·시트와 같은 자리 · 같은 규칙: NexaObjects.rotator). 돌릴 수 있는 요소만
      if (ROTATABLE(el)) h += `<div class="hdrot" title="끌어서 회전(Shift = 15° 단위)" style="position:absolute;background:#fff;border:${bw}px solid var(--p);border-radius:50%;pointer-events:auto;cursor:grab;left:${b.x + b.w / 2 - hs / 2}px;top:${b.y - 24 / scale - hs / 2}px;width:${hs}px;height:${hs}px"></div>`;
    }
    ov.innerHTML = h + (rotv ? "</div>" : "") + (drag && drag.mode === "marquee" ? marqueeHtml() : ""); drawChkBox();
  }
  function marqueeHtml() {
    const m = drag.box, bw = 1 / scale;
    return `<div class="marquee" style="left:${m.x}px;top:${m.y}px;width:${m.w}px;height:${m.h}px;border-width:${bw}px"></div>`;
  }

  // ---------------------------------------------------------------- 요청 표시(초안·대기·처리 중) - 번호 배지 + 영역
  function regionBox(rg) {
    if (!rg) return null;
    if (rg.box) return rg.box;
    if (rg.points && rg.points.length) {
      const xs = rg.points.map((p) => p[0]), ys = rg.points.map((p) => p[1]);
      return [Math.min(...xs), Math.min(...ys), Math.max(...xs) - Math.min(...xs), Math.max(...ys) - Math.min(...ys)];
    }
    return null;
  }
  function renderMarks() {
    const s = slide(), M = $("#marks"), D = $("#draw"); if (!M || !D) return;
    let h = "", svg = "";
    if (s && S.mode !== "draw" && LS.get("langTag", "1") === "1") {  // 코드 요소 언어 이름표(⋯ 더보기에서 끄고 켬, 기본 켜짐) - 편집 화면에만(슬라이드·발표·PPTX 에는 없음). 크기는 확대와 무관하게 일정
      const inv = 1 / scale;
      for (const e of s.elements) if (e.type === "code" && e.lang) {  // 언어를 고르지 않았거나 일반 글자면 이름표 없음
        const k = Render.langOf(e); if (k === "plain") continue;
        h += `<div class="langtag" style="left:${e.x + e.w}px;top:${e.y}px;transform:translate(-100%, -100%) scale(${inv});transform-origin:100% 100%" title="코드 언어 - 서식 줄 또는 속성 탭에서 바꾼다">${esc(langLabel(k))}</div>`;
      }
    }
    if (s) {
      const list = S.reqs.filter((r) => r.slide === s.id && r.status !== "done");
      list.forEach((r, k) => {
        const st = r.status === "draft" ? "" : r.status, n = k + 1, inv = 1 / scale;
        let bx = null;
        if (r.region) {
          const g = r.region;
          if (g.kind === "pin" && g.points) { const [x, y] = g.points[0]; svg += `<circle class="pin" cx="${x}" cy="${y}" r="${7 * inv}"></circle>`; bx = [x, y, 0, 0]; }
          else if (g.kind === "pen" && g.points) { svg += `<path class="${st}" d="M${g.points.map((p) => p.join(" ")).join(" L")}"></path>`; bx = regionBox(g); }
          else if (g.box) { svg += `<rect class="dr ${st}" x="${g.box[0]}" y="${g.box[1]}" width="${g.box[2]}" height="${g.box[3]}" rx="4"></rect>`; bx = g.box; }
        } else if (r.element || (r.elements && r.elements.length)) {
          for (const id of (r.elements && r.elements.length ? r.elements : [r.element])) {  // 여러 요소면 모두 테두리, 번호는 첫 요소에
            const el = elById(id, s);
            if (el) { const b = boxOf(el); if (!bx) bx = [b.x, b.y, b.w, b.h]; h += `<div class="mk ${st}" style="left:${b.x - 3}px;top:${b.y - 3}px;width:${b.w + 6}px;height:${b.h + 6}px;border-width:${2 * inv}px"></div>`; }
          }
        }
        if (!bx) bx = [16 + k * 30, 16, 0, 0];
        h += `<div class="mkn ${st}" title="${esc(r.text)}" style="left:${bx[0]}px;top:${bx[1]}px;transform:translate(-50%,-50%) scale(${inv})">${n}</div>`;
      });
    }
    if (S.drawing) svg += S.drawing.svg || "";
    if (s && LIVE) {  // 함께 보는 사람(동시 편집 2단계) - 다른 창이 고른 요소에 그 창 색 테두리·이름
      const inv = 1 / scale;
      for (const x of LIVE.others()) {
        if (!x.where || x.where.slide !== s.id) continue;
        (x.where.els || []).forEach((id, k) => {
          const el = elById(id, s); if (!el) return; const b = boxOf(el);
          h += `<div class="pres" style="left:${b.x - 5}px;top:${b.y - 5}px;width:${b.w + 10}px;height:${b.h + 10}px;border-color:${esc(x.color)};border-width:${2 * inv}px"></div>`;
          if (!k) h += `<div class="presnm" style="left:${b.x - 5}px;top:${b.y - 5}px;background:${esc(x.color)};transform:translateY(-100%) scale(${inv});transform-origin:0 100%">${esc(x.user || "다른 창")}${x.editing ? " · 편집 중" : ""}</div>`;
        });
      }
      for (const r of S.reqs) {  // AI 가 처리 중인 요청의 대상 - "Claude 처리 중"(사람이 같은 곳을 고치기 전에 알 수 있게)
        if (r.status !== "working" || r.slide !== s.id) continue;
        const id = (r.elements && r.elements[0]) || r.element, el = id && elById(id, s); if (!el) continue; const b = boxOf(el);
        h += `<div class="presnm ai" style="left:${b.x + b.w + 5}px;top:${b.y - 5}px;transform:translate(-100%,-100%) scale(${inv});transform-origin:100% 100%">${esc(agentName())} 처리 중</div>`;
      }
    }
    const cm = s && chgOf(s.id);  // 밖에서 바뀐 요소 - 파란 점선
    if (cm) for (const id of cm) { const el = elById(id); if (!el) continue; const b = boxOf(el); h += `<div class="chgbox" style="left:${b.x - 4}px;top:${b.y - 4}px;width:${b.w + 8}px;height:${b.h + 8}px;border-width:${2 / scale}px"></div>`; }
    M.innerHTML = h; D.innerHTML = svg;
    renderMarkbar();
  }
  function renderMarkbar() {
    const drafts = S.reqs.filter((r) => r.status === "draft");
    const here = s => drafts.filter((r) => r.slide === s).length;
    const s = slide();
    $("#markbar").classList.toggle("show", drafts.length > 0);
    $("#markMsg").textContent = drafts.length ? `표시한 요청 ${drafts.length}개를 세션에 보낼까요?${s && here(s.id) !== drafts.length ? ` (이 슬라이드 ${here(s.id)}개)` : ""}` : "";
    $("#markSend").textContent = `요청 ${drafts.length}개 보내기`;
    $("#markDiscard").textContent = s && here(s.id) ? "이 슬라이드 취소" : "모두 취소";
  }

  // ---------------------------------------------------------------- 모드
  const MODE_HINT = { edit: "요소를 끌어 옮기고, 두 번 눌러 글자를 고친다", pick: "요소를 눌러 요청 메모를 단다 → 아래 바에서 한꺼번에 보내기", draw: "영역을 그려 요청 메모를 단다 → 아래 바에서 한꺼번에 보내기" };
  function setMode(m) {
    if (S.editing) endEdit(true);
    S.mode = m; LS.set("mode", m);
    document.body.classList.remove("m-edit", "m-pick", "m-draw"); document.body.classList.add("m-" + m);
    $$("#modeSeg button").forEach((b) => b.classList.toggle("on", b.dataset.mode === m));
    $("#modeHint").textContent = MODE_HINT[m];
    closeMemo(); drawSel(); renderFtb();
  }
  function setTool(t) { S.tool = t; $$("#drawTools [data-tool]").forEach((b) => b.classList.toggle("on", b.dataset.tool === t)); document.body.classList.toggle("t-pin", t === "pin"); }

  // ---------------------------------------------------------------- 메모 팝오버
  const QUICK = {
    text: ["다듬기", "더 길게", "더 짧게", "비즈니스 어투로", "영어로 번역", "다른 표현 2안", "검증"], bullets: ["항목 줄이기", "더 짧게", "두 장으로 나누기", "비즈니스 어투로", "글자 크게"],
    table: ["두 장으로 나누기", "열 너비 맞추기", "글자 크게"], "plan-table": ["설명 다듬기", "글자 크게"],
    code: ["강조 줄 다시", "주석 정리", "글자 크게"], plan: ["강조 다시", "글자 크게"],
    pill: ["문구 바꾸기", "색 맞추기"], rect: ["정렬 맞추기", "꾸미기", "크기 맞추기"], ellipse: ["정렬 맞추기", "꾸미기"],
    arrow: ["방향 바꾸기", "정렬 맞추기"], line: ["정렬 맞추기"], image: ["크기 맞추기", "위치 바꾸기"],
    region: ["이 영역 정리", "겹침 해결", "여백 맞추기", "글자 크게"],
  };
  function openMemo(target) {
    S.memo = target;
    const many = (target.elements || []).filter((id) => elById(id));  // 여러 요소를 고른 채 - Shift/Ctrl+클릭·범위 선택
    if (many.length > 1) { target.elements = many; target.element = many[0]; } else delete target.elements;
    target.key = target.region ? null : S.id + "/" + slide().id + (target.elements ? "/" + target.elements.join("+") : target.element ? "/" + target.element : "");
    const el = target.element ? elById(target.element) : null;
    $("#memoTitle").textContent = target.region ? "영역 요청" : "요청";
    const label = (id) => { const x = elById(id); return x ? `${TYPE_KO[x.type] || x.type} ${x.id}` : id; };
    $("#memoTarget").textContent = `슬라이드 ${S.cur + 1}` + (target.elements ? ` · 요소 ${target.elements.length}개 (${target.elements.map(label).join(", ")})` : el ? ` · ${label(el.id)}` : target.region ? ` · ${{ rect: "박스", pen: "펜", pin: "핀" }[target.region.kind]}` : "");
    const ta = $("#memoTa"); ta.value = target.key ? typed(target.key) : ""; ta.placeholder = target.region ? (target.region.kind === "pin" ? "이 지점에서 무엇을 바꿀까요?" : "이 영역에서 무엇을 바꿀까요?") : target.elements ? `이 요소 ${target.elements.length}개에서 무엇을 바꿀까요?` : `이 ${el ? TYPE_KO[el.type] || "요소" : "슬라이드"}에서 무엇을 바꿀까요?`;
    let q = (target.region ? QUICK.region : (el && QUICK[el.type]) || []).slice();
    const issues = S.check ? S.check.issues.filter((x) => x.slide === slide().id && (!el || (x.elements || []).includes(el.id))) : [];
    if (issues.length) q.unshift("검사 결과 고치기");
    $("#memoQuick").innerHTML = q.map((t) => `<button data-q="${esc(t)}">${esc(t)}</button>`).join("");
    memoInput(); $("#memo").classList.add("show"); placeMemo(); ta.focus();
  }
  function closeMemo() { S.memo = null; $("#memo").classList.remove("show"); if (S.drawing) { S.drawing = null; renderMarks(); } }
  function memoInput() { if (S.memo && S.memo.key) keep(S.memo.key, $("#memoTa").value); const n = $("#memoTa").value.length; $("#memoCnt").textContent = `${n} / 2000`; $("#memoOk").disabled = !$("#memoTa").value.trim() && !(typeof ATT !== "undefined" && ATT.memo.length); }
  function placeMemo() {
    if (!S.memo) return;
    const m = $("#memo"), pane = $("#editPane").getBoundingClientRect(), st = $("#stage").getBoundingClientRect();
    let b = S.memo.region ? regionBox(S.memo.region) : null;
    if (!b && S.memo.element) { const el = elById(S.memo.element); if (el) { const x = boxOf(el); b = [x.x, x.y, x.w, x.h]; } }
    if (!b) b = [SW / 2, SH / 2, 0, 0];
    const L = st.left - pane.left + b[0] * scale, T = st.top - pane.top + b[1] * scale, W = b[2] * scale, Hh = b[3] * scale;
    const mw = m.offsetWidth || 320, mh = m.offsetHeight || 180;
    let x = L, y = T - mh - 8;                               // 기본: 요소 위쪽, 왼쪽 끝 맞춤(Genspark 와 같음)
    if (y < 8) y = T + Hh + 8;                               // 위쪽 공간이 없으면 아래로
    if (y + mh > pane.height - 8) { y = Math.max(8, Math.min(pane.height - mh - 8, T)); x = L + W + 10; } // 위아래 모두 모자라면 오른쪽
    x = Math.max(8, Math.min(x, pane.width - mw - 8)); y = Math.max(8, y);
    m.style.left = x + "px"; m.style.top = y + "px";
  }
  async function memoOk() {
    const t = $("#memoTa").value.trim(); if ((!t && !ATT.memo.length) || !S.memo) return;
    const body = { action: "add", status: "draft", slide: slide().id, element: S.memo.element || null, text: t || "(첨부 참고)" };
    if (S.memo.region) body.region = S.memo.region;
    if (S.memo.elements) body.elements = S.memo.elements;  // 여러 요소 - 첫 요소는 element 에도(옛 세션·표시 호환)
    const r = await RQ.add(body, "memo");  // 공용 요청 모듈 - 첨부(memo 칸)를 싣고, 응답으로 목록·썸네일·표시를 다시 그린다(onChange)
    if (!r) return;
    if (S.memo.key) keep(S.memo.key, "");
    S.drawing = null; closeMemo(); renderMarks();
    const n = S.reqs.filter((q) => q.status === "draft").length;
    toast(`모아 두었습니다(${n}개) - 아래 바의 [요청 ${n}개 보내기]로 한꺼번에 보냅니다`, 3500);
  }

  // ---------------------------------------------------------------- 세션·요청 관리 - 시트 화면과 같은 뿌리(docs/collab.md 0단계)
  // 세션 칩·웹 AI 세션 = wsession.js(NexaSession) · 요청 목록·카드·후속·첨부·기록 창 = nexa-requests.js(NexaRequests). 여기는 슬라이드 쪽 대상(장·요소·영역)만
  // 요청 탭(입력 칸 · 모아 두기/바로 보내기 · 모아 둔 요청 막대 · 필터 · 목록)은 공용 요청 패널(nexa-reqpanel.js - 시트 · 페이지와 같은 것)
  const typedKey = () => (slide() ? S.id + "/" + slide().id : "");  // 적던 글은 장마다 따로 기억한다
  const PANEL = NexaReqPanel.mount({
    api, toast, openMenu, esc, base: BASE, deckId: () => S.id, state: S, compose: "#tab-reqs .compose", chip: false, ready: () => !!(S.deck && slide()),
    beforeSend: async () => { if (S.editing) endEdit(true); stopSave(); if (S.dirty) await save(); },  // 세션이 지금 화면 내용을 보고 고치게 먼저 저장(시트 · 페이지와 같다)
    buildBody: () => ({ slide: slide().id, element: null }),
    target: {  // 슬라이드 대상 - 장 · 요소(들) · 영역
      scope: "슬라이드", key: (r) => r.slide, current: () => (slide() || {}).id, num: (r) => reqIdx(r.slide),
      label: (r) => `슬라이드 ${reqIdx(r.slide) || "?"}${r.elements && r.elements.length > 1 ? ` · ${r.elements[0]} 외 ${r.elements.length - 1}` : r.element ? " · " + r.element : ""}${r.region ? " · 영역" : ""}`,
      goto: (r) => {  // 이미 그 장 · 그 요소면 다시 그리지 않는다(카드의 글을 끌어 고르는 중에 화면이 바뀌지 않게)
        const i = S.deck.slides.findIndex((x) => x.id === r.slide); if (i < 0) return;
        const to = r.element && elById(r.element, S.deck.slides[i]) ? r.element : null;
        if (i === S.cur && (to === null || (!isMulti() && S.sel === to))) return;
        S.cur = i; S.sel = to; renderAll(); revealThumb(S.cur);
      },
      extra: (r) => chkDelta(r),
    },
    att: { boxes: { memo: "#memoAtt" }, onRender: (w) => { if (w === "memo") memoInput(); } },
    typed: { get: () => (typedKey() ? typed(typedKey()) : ""), set: (v) => { if (typedKey()) keep(typedKey(), v); } },
    filter: {
      html: (recent) => `<span class="seg"><button data-v="1" class="${S.reqOnlySlide ? "on" : ""}">이 슬라이드</button><button data-v="0" class="${S.reqOnlySlide ? "" : "on"}">최근 (${recent.length})</button></span>`,
      test: (r) => !S.reqOnlySlide || r.slide === (slide() || {}).id,
      click: (b) => { if (b.dataset.v === undefined) return false; S.reqOnlySlide = b.dataset.v === "1"; return true; },
    },
    emptyText: () => "요청이 없다.",
    olderNote: `<div class="hint" style="font-size:11.5px;margin:2px 0 6px">최근 24시간에 진행된 요청과 아직 끝나지 않은 요청만 보입니다 - 이전 것은 [더보기]</div>`,
    onRender: () => {
      const open = S.reqs.filter((r) => r.status !== "done").length, c = $("#reqCnt"); if (c) { c.textContent = open || ""; c.hidden = !open; c.style.display = open ? "" : "none"; }
      $("#reqTitle").textContent = `${agentName()} 요청`;  // 세션이 없으면 "AI 요청"(시트 · 페이지와 같은 제목) · 연결되면 그 에이전트 이름
      $("#reqTarget").textContent = `슬라이드 ${S.cur + 1}`;  // 대상 줄 - 요청 탭의 요청은 장 전체(buildBody 의 element: null) · 요소 · 영역은 메모로
      // 장이 바뀌면 그 장에 적던 글로 바꾼다(입력 칸은 다시 만들지 않는다 - 초점 · 커서가 그대로)
      const ta = $("#reqText"), k = typedKey();
      if (ta.dataset.key !== k) { ta.dataset.key = k; ta.value = k ? typed(k) : ""; }
      ta.placeholder = `슬라이드 ${S.cur + 1} 전체에 대한 요청 - 예: 이 표를 두 장으로 나눠 줘 (Enter = 모아 두기 · Ctrl+Enter = 바로 보내기 · Shift+Enter = 줄바꿈)`;
    },
    onChange: () => { if (S.deck) { renderThumbs(); renderMarks(); } },
    onDeckChanged: () => poll(true),  // AI 제안을 받아 덱이 바뀜 - 바로 확인
  });
  const SESS = PANEL.SESS, RQ = PANEL.RQ;
  ["memo", "tab", "fu"].forEach((w) => RQ.att.slot(w));
  // 요청 첨부 - 클립보드 그림(Ctrl+V)·끌어다 놓기·📎. 올리면 out/attach/<덱>/ 에 저장되고 요청의 attachments 로 담긴다(메모 팝오버 memo · 요청 탭 tab · 후속 fu)
  const ATT = RQ.att.store;
  const attRender = (w) => RQ.att.render(w), attWire = (el, w) => RQ.att.wire(el, w), attPick = (w) => RQ.att.pick(w);
  const attListHtml = RQ.att.listHtml, lbItems = RQ.att.lbItems, attLightbox = RQ.att.lightbox;
  const sendDrafts = () => PANEL.sendDrafts();  // 모아 둔 요청 보내기 - 아래 막대 [보내기]와 요청 탭 막대가 같은 길(공용 패널)
  /** 이 슬라이드에 초안이 있으면 그 슬라이드만, 없으면 전체 초안을 지운다(Genspark 와 같은 범위) */
  async function discardDrafts() {
    const here = S.reqs.some((r) => r.status === "draft" && r.slide === slide().id);
    if (!here) {  // 이 장에는 없다 = 다른 장에 모아 둔 것까지 모두 지운다 - 보이지 않는 것을 지우므로 확인한다(요청 탭 막대의 [지우기]와 같은 창)
      const n = S.reqs.filter((r) => r.status === "draft").length; if (!n) return;
      if (!(await NexaDialog.confirm(`이 슬라이드에는 모아 둔 요청이 없습니다. 다른 슬라이드에 모아 둔 요청 ${n}개를 모두 지울까요?`, { title: "모아 둔 요청", ok: "지우기", danger: true }))) return;
    }
    const r = await RQ.post(here ? { action: "discard", slide: slide().id } : { action: "discard" }, { err: "지우지 못했습니다" });
    if (r) toast(here ? "이 슬라이드에 모아 둔 요청을 지웠습니다" : "모아 둔 요청을 모두 지웠습니다");
  }
  /** 바로 요청(모드 바 ✨ 버튼) - 초안을 거치지 않고 대기로 올리고 즉시 전달 */
  async function quickRequest(text) {
    const r = await RQ.post({ action: "add", status: "open", slide: slide().id, element: null, text }, { err: "요청하지 못했습니다", flush: true });
    if (!r) return;
    toast(S.session && S.session.connected ? "세션에 바로 요청했습니다" : "요청을 남겼습니다 - 세션이 연결되면 전달됩니다", 3000);
  }
  function aiFix() {
    const s = slide(), its = S.check ? S.check.issues.filter((x) => x.slide === s.id && x.severity !== "INFO") : [];
    if (!its.length) { toast("이 슬라이드는 검사 결과가 없습니다"); return; }
    quickRequest(`이 슬라이드의 레이아웃 검사 결과를 고쳐 줘 (검사 ${its.length}건) - 기존 디자인·구성은 유지하고, 요소를 지워서 경고를 없애지 말 것.\n` +
      its.map((x) => `- ${x.severity} ${x.rule}: ${x.message}`).join("\n"));
  }
  function aiPolish() { quickRequest("이 슬라이드를 다듬어 줘 - 기존 스타일·레이아웃 규칙은 유지하고, 내용 논리·문장 길이·정렬·여백만 정리. 원문(각주 근거)의 의미는 바꾸지 말 것."); }
  function afterReqs() { renderReqs(); renderThumb(S.cur); renderMarks(); }

  // ---------------------------------------------------------------- 그리기 모드(영역)
  function drawDown(e) {
    const p = toSlide(e);
    if (S.tool === "pin") { openMemo({ region: { kind: "pin", points: [[Math.round(p.x), Math.round(p.y)]] } }); S.drawing = { svg: `<circle class="pin" cx="${p.x}" cy="${p.y}" r="${7 / scale}"></circle>` }; renderMarks(); return; }
    S.drawing = { kind: S.tool, p0: p, pts: [[p.x, p.y]], svg: "" };
    closeMemo(); S.drawing = { kind: S.tool, p0: p, pts: [[p.x, p.y]], svg: "" };
    e.preventDefault();
  }
  function drawMove(e) {
    const d = S.drawing; if (!d || !d.p0) return;
    const p = toSlide(e);
    if (d.kind === "rect") {
      const x = Math.min(p.x, d.p0.x), y = Math.min(p.y, d.p0.y), w = Math.abs(p.x - d.p0.x), h = Math.abs(p.y - d.p0.y);
      d.box = [Math.round(x), Math.round(y), Math.round(w), Math.round(h)];
      d.svg = `<rect class="dr" x="${x}" y="${y}" width="${w}" height="${h}" rx="4"></rect>`;
    } else {
      const last = d.pts[d.pts.length - 1];
      if (Math.hypot(p.x - last[0], p.y - last[1]) > 3 / scale) d.pts.push([Math.round(p.x), Math.round(p.y)]);
      d.svg = `<path d="M${d.pts.map((q) => q.join(" ")).join(" L")}"></path>`;
    }
    renderMarks();
  }
  function drawUp() {
    const d = S.drawing; if (!d || !d.p0) return;
    d.p0 = null;
    if (d.kind === "rect" && (!d.box || d.box[2] < 6 || d.box[3] < 6)) { S.drawing = null; renderMarks(); return; }
    if (d.kind === "pen" && d.pts.length < 3) { S.drawing = null; renderMarks(); return; }
    const region = d.kind === "rect" ? { kind: "rect", box: d.box } : { kind: "pen", points: d.pts, box: regionBox({ points: d.pts }) };
    const svg = d.svg; openMemo({ region }); S.drawing = { svg }; renderMarks();
  }

  // ---------------------------------------------------------------- 서식 도구줄(편집 모드 · 요소 선택)
  const TEXTY = new Set(["text", "pill", "rect", "ellipse", "shape"]);
  const SIZED = new Set(["text", "pill", "rect", "ellipse", "shape", "bullets", "table", "plan-table", "table-obj", "code", "plan", "chart"]);
  const isTbl = (x) => !!x && (x.type === "table" || x.type === "table-obj");  // 셀 선택·셀 편집을 지원하는 표 두 종류
  /** 슬라이드 도형 종류(요소 type "shape" 의 shape 값 68종 · 갈래 = NexaShape.PRESET_CATS) - 이름 · 차례는 공용 목록(NexaShape.KINDS 무리 preset - PG-133 ⑤) · 모양(아이콘 · 렌더)은 render.js shapePath */
  const SHAPE_PRESETS = () => NexaShape.kindList("slide", "preset");
  /** 넣기 '기본'의 도형 다섯(사각형 · 둥근 사각형 · 타원 · 선 · 화살표 - 페이지 · 시트와 같은 이름 · 차례) → 넣기 키(addEl - 둥근 사각형 = 모서리 r-m 상자) · 아이콘 · 찾기 말 */
  const BASIC_SHAPE_TILE = { rect: ["▭", "상자 rect box"], round: ["▢", "상자 rect box 둥근 round"], ellipse: ["◯", "원 circle ellipse"], line: ["╱", "line"], arrow: ["→", "선 line connector arrow"] };
  const TYPE_KO = { text: "글자", pill: "칩", rect: "상자", ellipse: "원", image: "그림", line: "선", arrow: "화살표", table: "표", "plan-table": "실행계획 표", code: "코드", plan: "실행계획", bullets: "글머리", curve: "곡선", shape: "도형", group: "묶음", chart: "차트", icon: "아이콘", "table-obj": "표 객체" };
  // 글자 크기 목록(pt - PowerPoint 와 같은 단위로 보인다 · 저장은 px = pt ÷ 0.75 - 저장 형식은 그대로). 공용 크기 칸(NexaFormat.sizeHtml)의 목록
  const SIZE_PT = [8, 9, 10, 10.5, 11, 12, 14, 16, 18, 20, 24, 28, 32, 36, 40, 44, 48, 54, 60, 66, 72, 80, 96];
  const pxPt = (px) => +(+px * 0.75).toFixed(2), ptPx = (pt) => Math.round((+pt / 0.75) * 100) / 100;
  function defSize(el) { return { pill: 14, code: 15, plan: 14, "plan-table": 15, table: 16 }[el.type] || 20; }
  function swatch(v) { return v ? Render.fillCss(v) : "transparent"; }  // 토큰·#hex(투명도)·그라데이션 객체 모두
  const fillLabel = (v) => !v ? "없음" : typeof v === "object" ? "그라데이션·투명도 (요소 JSON 에서 고침)" : v;
  // 서식 줄 - 요소 종류마다 자주 쓰는 설정을 바로 고친다(속성 탭과 같은 값). 종류별 "종류" 선택 → 글자 → 면·테두리/종류별 설정 → 공통(링크·그림자·회전) → 복제·삭제·잠금·위치·메모
  const ROTATABLE = (x) => !isLine(x) && !["table", "plan-table", "table-obj", "bullets", "code", "plan"].includes(x.type);
  /** 회전 · 뒤집기 대상(0.26.59) - 돌릴 수 있는 종류이고 잠기지 않은 요소. 패널 회전 칸 · ⇋⇅ 단추 · 서식 줄 ↻ ▾ · 오른쪽 메뉴 · 기능 찾기가 모두 이 판정(여럿 중 잠긴 것 · 선 · 표는 건너뛴다) */
  const TURNABLE = (x) => ROTATABLE(x) && !x.locked;
  const hasShadow = (x) => hasFill(x) || x.type === "image";
  // 서식 복사(🖌) - 요소 종류마다 "서식"으로 치는 키. 복사한 뒤 다른 요소를 클릭하면 같은 종류의 키만 옮긴다(없는 값은 지움). Ctrl+Shift+C / Ctrl+Shift+V 도 같다
  const STYLE_KEYS = (x) => {
    if (isLine(x) || x.type === "curve") return ["color", "width", "dash", "head"];
    if (x.type === "bullets") return ["size", "subSize", "lineHeight", "color", "subColor", "dot", "marker", "subMarker", "gap", "subGap", "spread", "pad", "shadow", "face", "spaceBefore", "indentLeft"];
    if (x.type === "table") return ["size", "font", "face", "colFont", "headFill", "headColor", "rule", "gridLines", "shadow"];
    if (x.type === "table-obj") return ["style", "face", "shadow"];
    if (x.type === "image") return ["effect", "effectLevel", "effectColor", "frameColor", "frameWidth", "opacity", "shadow", "border"];
    if (x.type === "chart") return ["size", "face", "legend", "labels", "grid", "colors", "numFmt", "numFmt2"];
    if (x.type === "icon") return ["fill", "color", "shadow"];
    if (x.type === "code") return ["size", "lineHeight", "lineNo", "radius"];
    if (x.type === "plan") return ["size", "lineHeight", "fill", "color", "pad", "radius"];
    return ["size", "bold", "color", "font", "face", "align", "valign", "lineHeight", "wrap", "fill", "stroke", "strokeWidth", "strokeDash", "radius", "shadow", "pad", "spaceBefore", "spaceAfter", "indentLeft", "indentFirst"];  // text·pill·rect·ellipse·shape
  };
  const pickStyle = (x) => { const o = { _type: x.type }; for (const k of STYLE_KEYS(x)) if (x[k] !== undefined) o[k] = clone(x[k]); return o; };
  function applyStyle(x, st) {  // 같은 종류끼리는 전부, 다른 종류끼리는 공통 키만(글자류 ↔ 글머리 등)
    const keys = STYLE_KEYS(x), src = STYLE_KEYS({ type: st._type });
    let n = 0;
    for (const k of keys) { if (!src.includes(k)) continue; if (st[k] === undefined) { if (x[k] !== undefined) { delete x[k]; n++; } } else { x[k] = clone(st[k]); n++; } }
    return n;
  }
  function fmtCopy(sticky) { const el = selEl(); if (!el) return; S.fmt = pickStyle(el); S.fmtSticky = !!sticky; document.body.classList.add("fmt-paint"); renderFtb(); toast(sticky ? "서식 복사 - 요소를 눌러 계속 적용, Esc 로 끝" : "서식 복사 - 적용할 요소를 누르세요 (Esc 취소)"); }
  function fmtEnd() { S.fmt = null; S.fmtSticky = false; document.body.classList.remove("fmt-paint"); renderFtb(); }
  function fmtPasteTo(ids) { if (!S.fmt) return; const els = ids.map((id) => elById(id)).filter((x) => x && !x.locked); if (!els.length) return; snapshot(); let n = 0; els.forEach((x) => { n += applyStyle(x, S.fmt); }); afterChange(); toast(`서식을 적용했습니다 (${els.length}개 요소 · ${n}항목)`); if (!S.fmtSticky) fmtEnd(); }
  const defStyleKey = (t) => "defstyle-" + t;
  function setDefStyle(el) { LS.set(defStyleKey(el.type), JSON.stringify(pickStyle(el))); toast(`${TYPE_KO[el.type] || el.type} 요소의 기본 서식으로 기억했습니다 - 새로 넣을 때 적용(이 브라우저)`); }
  function defStyleOf(t) { try { return JSON.parse(LS.get(defStyleKey(t), "") || "null"); } catch (e) { return null; } }
  // 서식 줄(#ftb) 넘침 우선순위 - 맨 위 단위마다 data-prio(클수록 오래 남음 · 공용 nexa-shell.js planOverflow - 페이지 · 시트와 같은 규칙 PG-128 · 차례 표는 index.html #ftb 주석).
  //   열쇠 = data-f(크기 칸 .nx-size 는 안의 select 의 것) · 글 편집 중 글자 서식 단추(data-mark · 분리형 왼쪽 data-mark-last) = mark.
  //   표에 없는 열쇠 = 3 · '개 선택' = 3 · 글만 있는 표시(span.pt - 셀 수 · 행×열 · 안내) = 1 · 단, 숫자 칸 바로 뒤의 단위(%)는 그 칸과 같은 차례
  const FTB_PRIO = {
    mark: 10, bold: 10, color: 10, cbold: 10, citalic: 10, cfill: 10, ccolor: 10,
    size: 9, csize: 9, fill: 9, width: 9,
    font: 8, cfont: 8, align: 8, calign: 8, stroke: 8, head: 8,
    shape: 7, chart: 7, icon: 7, marker: 7, dot: 7, dash: 7, lstyle: 7, cvalign: 7, imgpick: 7, lang: 7,
    spacing: 6, headFill: 6, headColor: 6, legend: 6, labels: 6, crop: 6, mermaid: 6, ungroup: 6,
    fmtcopy: 5, grid: 5, lineno: 5, opacity: 5, effect: 5, cbd: 5, cbdlast: 5,
    link: 4, shadow: 4, rot: 4, tblop: 4, crowcol: 4, cmerge: 4,
    dup: 3, del: 3, pos: 3, csplit: 3, cclear: 3, tfit: 3, copy: 3,
    conv: 2, csort: 2, tconv: 2, lock: 2,
    memo: 1,
  };
  /** #ftb 를 다시 그린 뒤 단위마다 data-prio 를 단다(innerHTML 로 통째로 바뀌므로 그릴 때마다 - 넘침 배치는 그다음 프레임) */
  function ftbPrio(F) {
    let prev = null;
    for (const c of F.children) {
      if (!c.classList.contains("vsep")) {
        const inner = c.classList.contains("nx-size") ? c.querySelector("[data-f]") : null;
        const k = (inner || c).dataset.f || (c.dataset.mark || c.dataset.markLast ? "mark" : "");
        let p = FTB_PRIO[k] !== undefined ? FTB_PRIO[k] : 3;
        if (c.classList.contains("multi-n")) p = 3;
        else if (!k && c.classList.contains("pt")) p = prev && prev.tagName === "INPUT" && prev.dataset.prio ? +prev.dataset.prio : 1;
        c.dataset.prio = String(p);
      }
      prev = c;
    }
  }
  function renderFtb() {
    const F = $("#ftb"), el = selEl();
    if (S.mode === "edit" && S.editing && S.editing.rich) {  // 글을 고치는 중 - 고른 글에 거는 글자 서식(공용 글 편집 엔진, PG-108). 누를 때 편집 상자의 초점을 잃지 않게 mousedown 을 막는다
      const o = { cls: "ib", color: (c) => Render.color(c) };
      const E = S.editing, rsz = E.rich.ed.state().marks.size;  // 고른 글자의 크기(pt - 표기 [[sz:px|글]]) · 비우면 상자 크기
      F.innerHTML = NexaFormat.html(["b", "i", "u", "s", "sup", "sub"], o) + `<span class="vsep"></span>` + NexaFormat.html(["c", "hl"], { ...o, split: {} }) + `<span class="vsep"></span>`
        + NexaFormat.sizeHtml({ attr: `data-f="rsize"`, list: SIZE_PT, value: rsz || "", first: String(pxPt(E.el.size || defSize(E.el))), min: 4.5, max: 300, title: "고른 글자 크기(pt) - 비우면 상자 크기", unit: "pt" })
        + `<span class="pt" style="min-width:0">고른 글에 적용 · Esc 로 끝</span>`;
      ftbPrio(F);
      NexaFormat.sync(F, S.editing.rich.ed.state().marks);
      F.classList.add("show"); return;
    }
    if (S.mode !== "edit" || !el || S.editing) { F.classList.remove("show"); F.innerHTML = ""; return; }
    const lk = !!el.locked, t = el.type; let h = "";
    const sel = (f, title, opts, cur) => `<select data-f="${f}" title="${title}">${opts.map(([k, l]) => `<option value="${esc(k)}"${cur === k ? " selected" : ""}>${esc(l)}</option>`).join("")}</select>`;
    // 색 단추 = 분리형(공용 NexaColor.button - 페이지 · 시트와 같은 모양): 왼쪽 = 마지막 색 바로(막대 = 그 색) · 오른쪽 ▾ = 색 창(풍선말 = 지금 값). 두 단추 모두 data-f(왼쪽은 .nx-cb-main 으로 가른다)
    const sw = (f, icon, title, v, dflt) => (window.NexaColor && NexaColor.button ? NexaColor.button({ key: colorKind(f, el), color: swatch, icon, title, cls: "ib", attr: `data-f="${f}"`, mainAttr: `data-f="${f}"`, moreTitle: `${title} - 지금 ${fillLabel(v || dflt)} (색 고르기)` })
      : `<button class="ib" data-f="${f}" title="${title} - ${esc(fillLabel(v))}">${icon}<span class="sw" style="background:${swatch(v || dflt)}"></span></button>`);
    const vsep = `<span class="vsep"></span>`;
    if (t === "shape") h += sel("shape", "모양", SHAPE_PRESETS(), el.shape);  // 도형 바꾸기 - 페이지 · 시트 속성의 '모양' 칸과 같은 이름(목록 = 공용 NexaShape.KINDS)
    if (t === "chart") h += sel("chart", "차트 종류", CHART_KINDS.map(([k, , l]) => [k, l]), el.chart || "column");
    if (t === "icon") h += sel("icon", "아이콘 종류", Render.iconNames(), el.icon);
    if (SIZED.has(t)) {
      const sz = el.size || defSize(el);
      if (FONT_PICK_TYPES(el)) h += fontPickHtml(`data-f="font"`, fontPickOf(el), t === "table" || t === "table-obj" ? "글꼴 - 세트의 역할(본문·제목·고정폭) 또는 글꼴 이름 (역할은 표 본문 셀 · 이름은 모든 칸)" : "글꼴 - 세트의 역할(본문·제목·고정폭) 또는 글꼴 이름", mixedBy(fontPickOf));
      h += NexaFormat.sizeHtml({ attr: `data-f="size"`, list: SIZE_PT, value: pxPt(sz), min: 4.5, max: 300, title: "글자 크기(pt) - PowerPoint 와 같은 단위(저장은 px = pt ÷ 0.75)", unit: "pt" });  // 크기 칸 = 공용(페이지 · 시트와 같은 모양 · pt)
      if (TEXTY.has(t) || t === "bullets") h += sw("color", "<b>A</b>", "글자색", el.color, "on-surface");
      if (TEXTY.has(t)) {
        const alOf = (x) => x.align || (x.type === "pill" || x.type === "ellipse" || x.type === "shape" ? "center" : "left");
        const mxB = mixedBy(boldOf), mxA = mixedBy(alOf), mxAttr = (m) => (m ? ' data-mixed="1"' : "");  // 여러 요소의 값이 다르면 켜짐 없이(속성 패널과 같은 판정 - DP-P71)
        const bold = boldOf(el) && !mxB;
        h += `${vsep}<button class="ib${bold ? " on" : ""}" data-f="bold"${mxAttr(mxB)} title="굵게 (Ctrl+B)${mxB ? " - 섞임(누르면 모두 굵게)" : ""}"><b>B</b></button>`;
        const al = mxA ? "" : alOf(el);
        h += vsep + NexaFormat.alignHtml(["left", "center", "right", "justify"], { cls: "ib", on: al, attr: (k) => `data-f="align" data-v="${k}"${mxAttr(mxA)}` });  // 정렬 단추 = 공용 그림(선택자 data-f="align" 은 그대로)
        h += `<button class="ib" data-f="spacing" title="줄 간격 · 문단 간격 · 세로 정렬">↕ ▾</button>`;
        if (t === "text") h += `<button class="ib" data-f="conv" data-v="bullets" title="글머리 목록으로 바꾸기 - 줄마다 항목(앞에 공백 두 칸 = 하위 항목, 글 앞의 번호·기호는 자동 감지)">≡</button>`;
      }
      if (t === "bullets") {
        h += `${vsep}<button class="ib" data-f="marker" title="글머리 종류 - 항목 ${esc(el.marker || "●")} · 하위 ${esc(el.subMarker || "–")} (글 앞에 직접 적은 번호·기호가 우선)">${esc(el.marker === "none" ? "없음" : el.marker || "●")} ▾</button>` + sw("dot", "●", "점 색(기호 글머리)", el.dot, "primary")
          + `<button class="ib" data-f="spacing" title="줄 높이 · 항목 간격 · 문단 앞 간격 · 하위 크기">↕ ▾</button><button class="ib" data-f="conv" data-v="text" title="글자 상자로 바꾸기 - 항목을 줄로 펼침(하위 항목은 앞에 공백 두 칸)">T</button>`;
      }
      if (isTbl(el) && S.cell && S.cell.id === el.id) {  // 셀 선택 - 셀 서식·병합·행/열 삽입(고른 셀 기준)
        const n = S.cell.set.size, va = cellProp(el, "valign") || "middle";
        h += `${vsep}<span class="pt" title="고른 셀">셀 ${n}</span>` + sw("cfill", "🪣", "셀 채우기", cellProp(el, "fill")) + sw("ccolor", "A", "셀 글자색", cellProp(el, "color"), "on-surface")
          + `<button class="ib${cellProp(el, "bold") ? " on" : ""}" data-f="cbold" title="굵게"><b>B</b></button><button class="ib${cellProp(el, "italic") ? " on" : ""}" data-f="citalic" title="기울임"><i>I</i></button>`
          + [["left", "⇤"], ["center", "↔"], ["right", "⇥"]].map(([v, ic]) => `<button class="ib${cellProp(el, "align") === v ? " on" : ""}" data-f="calign" data-v="${v}" title="가로 ${v === "left" ? "왼쪽" : v === "center" ? "가운데" : "오른쪽"}">${ic}</button>`).join("")
          + `<button class="ib" data-f="cvalign" title="세로 정렬 - 누를 때마다 바뀜(지금 ${{ top: "위", middle: "가운데", bottom: "아래" }[va]})">${{ top: "⤒", middle: "↕", bottom: "⤓" }[va]}</button>`
          + fontPickHtml(`data-f="cfont"`, cellProp(el, "face") || cellProp(el, "font") || "body", "칸 글꼴 - 역할 또는 글꼴 이름(표 객체로 바뀐다)")
          + NexaFormat.sizeHtml({ attr: `data-f="csize"`, list: SIZE_PT.filter((v) => v <= 54), value: cellProp(el, "size") ? pxPt(cellProp(el, "size")) : "", first: String(pxPt((el.type === "table" ? el.size : (el.style || {}).size) || 16)), min: 4.5, max: 54, title: "셀 글자 크기(pt) - 비우면 표 기본" })
          + (window.NexaColor && NexaColor.borderButton ? NexaColor.borderButton({ cls: "ib", attr: `data-f="cbd"`, mainAttr: `data-f="cbdlast"`, title: "셀 테두리", moreTitle: "셀 테두리 ▾(선 모양 · 적용할 변)" }) : `<button class="ib" data-f="cbd" title="셀 테두리 ▾">▢ ▾</button>`)
          + `<button class="ib" data-f="cmerge" title="병합 / 풀기">⊞</button><button class="ib" data-f="csplit" title="칸 나누기…">⊟</button>`
          + `<button class="ib" data-f="csort" data-v="asc" title="이 열로 정렬 - 오름차순">▲</button><button class="ib" data-f="csort" data-v="desc" title="이 열로 정렬 - 내림차순">▼</button>`
          + `${vsep}` + [["row+", "＋행↓", "고른 셀 아래에 행"], ["row-", "－행", "고른 행 지우기"], ["col+", "＋열→", "고른 셀 오른쪽에 열"], ["col-", "－열", "고른 열 지우기"]].map(([k, l, tt]) => `<button class="ib" data-f="crowcol" data-v="${k}" title="${tt}">${l}</button>`).join("")
          + `<button class="ib" data-f="cclear" title="셀 선택 해제 (Esc)">✕</button>`;
      } else if (isTbl(el)) {
        const st = el.type === "table" ? el : (el.style || {}), [nr, nc] = tblDims(el);
        h += vsep + [["row+", "＋행", "맨 아래에 행 추가"], ["row-", "－행", "맨 아래 행 지우기"], ["col+", "＋열", "맨 오른쪽에 열 추가"], ["col-", "－열", "맨 오른쪽 열 지우기"]].map(([k, l, tt]) => `<button class="ib" data-f="tblop" data-v="${k}" title="${tt}">${l}</button>`).join("")
          + `<span class="pt" title="행 × 열">${nr}×${nc}</span>` + sw("headFill", "▀", "머리 행 면", st.headFill, "surface-container-high") + sw("headColor", "A", "머리 행 글자색", st.headColor, "on-surface")
          + `<button class="ib" data-f="tfit" title="행 높이를 글에 맞춤">↕</button><button class="ib" data-f="tconv" title="${el.type === "table" ? "표 객체로 변환 - 셀마다 서식(색·굵게·크기·세로·여백·테두리)을 가질 수 있다" : "렌더 표로 변환 - 셀·행 단위 글자 서식은 버린다"}">${el.type === "table" ? "⇄ 객체" : "⇄ 렌더"}</button>`;
      }
      if (t === "chart") {
        const lg = el.legend || (((el.series || []).length > 1 || el.chart === "pie" || el.chart === "doughnut") ? "bottom" : "none");
        h += `${vsep}<button class="ib" data-f="legend" title="범례 - 누를 때마다 바뀜 (없음 → 아래 → 오른쪽)">${{ none: "범례 없음", bottom: "범례 아래", right: "범례 오른쪽" }[lg]}</button><button class="ib${el.labels ? " on" : ""}" data-f="labels" title="값 표시">값</button><button class="ib${el.grid === false ? "" : " on"}" data-f="grid" title="눈금선">▦</button>`;
      }
    }
    if (hasFill(el)) h += vsep + sw("fill", "🪣", "채우기", el.fill);
    // 선 모양(굵기 · 모양) 분리형 - 왼쪽 = 마지막 선 모양 바로(공용 lstyle - 페이지 · 시트 도형 칸과 같은 기억) · 오른쪽 ▾ = 굵기 · 모양 목록
    const lsw = () => (window.NexaColor && NexaColor.splitButton ? NexaColor.splitButton({ kind: "lstyle", def: { w: 1, dash: "solid" }, swatch: NexaColor.lineSwatch, label: NexaColor.lineLabel, title: "선 모양(굵기 · 모양)", cls: "ib", attr: `data-f="lstyle"`, mainAttr: `data-f="lstyle"`, moreTitle: "선 굵기 · 모양 고르기" }) : "");
    if (hasStroke(el)) h += sw("stroke", "▢", "테두리", el.stroke) + (el.stroke ? lsw() : "");
    if (t === "icon") h += vsep + sw("fill", "🎨", "아이콘 색", el.fill) + sw("color", "◐", "대비 색(안쪽 무늬)", el.color);
    if (t === "image") h += `${vsep}<input class="num" type="number" min="0" max="100" step="5" data-f="opacity" value="${100 - Math.round((el.opacity == null ? 1 : el.opacity) * 100)}" title="투명도 % (0 = 불투명 - 페이지 · 시트 그림과 같은 뜻)" style="width:58px"><span class="pt" style="min-width:0">%</span><button class="ib${el.crop && el.crop.some((v) => v) ? " on" : ""}" data-f="crop" title="자르기 % - 왼쪽·위·오른쪽·아래">✂ ▾</button>${sel("effect", "프레임 효과 - 원본은 그대로", EFFECTS, el.effect || "")}<button class="ib" data-f="imgpick" title="그림 바꾸기 - 새 그림 파일을 올려 이 자리에(폭 유지, 높이는 비율로)">🖼</button>${el.mermaid != null ? `<button class="ib" data-f="mermaid" title="다이어그램 코드 수정 (mermaid)">⌘</button>` : ""}`;
    if (t === "group") h += `${vsep}<button class="ib" data-f="ungroup" title="묶음 풀기 (Ctrl+Shift+G) - 자식 ${(el.children || []).length}개를 낱개로">⧈ 풀기</button>`;
    if (isLine(el)) {
      h += sw("color", "━", "선 색", el.color, "on-surface") + `
        <input class="num" type="number" min="0.25" max="15" step="0.25" data-f="width" value="${NexaShape.lwPt(el.width || 2)}" title="두께(pt)">
        <button class="ib" data-f="head" title="화살 머리 - 누를 때마다 바뀜">${{ none: "-", end: "→", start: "←", both: "↔" }[el.head || (el.type === "arrow" ? "end" : "none")]}</button>
        <button class="ib" data-f="dash" title="선 모양 - 누를 때마다 바뀜">${{ solid: "실선", dash: "파선", dot: "점선" }[el.dash || "solid"] || "기타"}</button>` + lsw();
    }
    if (t === "code") h += `${vsep}<button class="ib" data-f="lang" title="코드 언어 - ${el.lang ? esc(langLabel(Render.langOf(el))) : "지정 안 함(SQL 색)"}">${el.lang ? esc(langLabel(Render.langOf(el))) : "언어"} ▾</button><button class="ib${el.lineNo === false ? "" : " on"}" data-f="lineno" title="줄 번호">#</button><button class="ib" data-f="copy" title="코드를 클립보드에 복사">📋</button>`;
    // 공통 - 링크(선 제외) · 그림자(면이 있는 것·그림) · 회전·뒤집기
    if (!isLine(el) || hasShadow(el) || ROTATABLE(el)) h += vsep;
    h += `<button class="ib${S.fmt ? " on" : ""}" data-f="fmtcopy" data-nx-keep="1" title="서식 복사 - 누른 뒤 적용할 요소를 클릭 (Ctrl+Shift+C 복사 · Ctrl+Shift+V 적용 · 두 번 클릭 = 여러 요소에 계속)">🖌</button>`;
    if (!isLine(el)) h += `<button class="ib${el.link ? " on" : ""}" data-f="link" title="링크 - ${esc(el.link || "없음")} (발표 화면에서 누르면 이동 · PPTX 도 같음)">🔗</button>`;
    if (hasShadow(el)) h += `<button class="ib${el.shadow ? " on" : ""}" data-f="shadow" title="그림자">◱</button>`;
    if (ROTATABLE(el)) h += `<button class="ib${el.rot || el.flipH || el.flipV ? " on" : ""}" data-f="rot" title="회전·뒤집기 - 지금 ${el.rot || 0}°${el.flipH ? " · 좌우" : ""}${el.flipV ? " · 상하" : ""}">↻ ▾</button>`;
    h += `${vsep}<button class="ib" data-f="dup" data-nx-keep="1" title="복제 (Ctrl+D)">⧉</button>
      <button class="ib" data-f="del" title="삭제 (Delete)" ${lk ? "disabled" : ""}>🗑</button>
      <button class="ib${lk ? " on" : ""}" data-f="lock" data-nx-keep="1" title="${esc(NexaShape.LOCK_TIP)}" aria-pressed="${lk ? "true" : "false"}">${NexaShape.lockIcon(lk)}</button>
      <button class="ib" data-f="pos" title="위치 조정 - 정렬·순서·크기·좌표">✥ ▾</button>
      <span class="vsep"></span><button class="ib" data-f="memo" data-nx-keep="1" title="${isMulti() ? `이 요소 ${selIds().length}개에 요청 메모(세션에 보냄)` : "이 요소에 요청 메모(세션에 보냄)"}">💬</button>`;
    if (isMulti()) h = `<span class="multi-n" title="Shift/Ctrl+클릭으로 더하거나 빼기 · 빈 곳을 끌어 범위 선택 · Esc 해제. 서식은 그 속성이 있는 요소에만 적용">${selIds().length}개 선택</span><span class="vsep"></span>` + h;
    F.innerHTML = h; ftbPrio(F); NexaShape.lockPanel(F, selEls().every((x) => x.locked)); F.classList.add("show");  // 모두 잠김 - 바꾸는 단추를 끈다(속성 패널 · 메뉴와 같은 규칙 · 0.26.58)
  }
  // 선택한 요소 모두에 같은 변경 - ok(요소)가 거짓인 요소는 건너뛴다(그 속성이 없는 종류). 서식 줄·위치 조정·속성 탭이 쓴다
  // 글꼴 고르기 - 역할 3개(세트의 본문 · 제목 · 고정폭) + 구분 + 글꼴 이름(공용 NexaFormat.fontNames · fontOptions - 시트 · 페이지와 같은 목록).
  // 이름 = face(render.js fontFace 로 정리), 역할 = font. 이름이 있으면 이름이 이긴다(역할은 굵기 · 크기 등 나머지에만)
  const FONT_ROLES = NexaFormat.FONT_ROLES;  // 공용 역할(body · heading · mono - 페이지 · 시트와 같은 키 · 이름)
  const isFontRole = (v) => FONT_ROLES.some(([k]) => k === v);
  /** 글꼴 고르기 <select> - attr = 속성(data-f 등) · cur = 지금 값(이름 또는 역할) · mixed = 여러 요소의 값이 다름 */
  function fontPickHtml(attr, cur, title, mixed) {
    // 공용 글꼴 고르기(NexaFormat.fontHtml - 세 화면 같은 역할 · 순서) · 슬라이드는 빈 값(기본) 줄이 없다 - 역할 '본문'이 기본
    return NexaFormat.fontHtml({ attr, title, first: false, value: cur, mixed, names: NexaFormat.fontNames(S.tokens, S.fontCat, cur, FONT_ROLES), base: "var(--font)" });
  }
  /** 요소의 글꼴 고르기 값 - 이름(face)이 있으면 이름, 아니면 역할. 표 객체는 style(없으면 요소)의 값 */
  function fontPickOf(x) {
    if (x.type === "table-obj") { const st = x.style || {}; return Render.fontFace(st.face) || Render.fontFace(x.face) || Render.fontRole(st.font); }
    return Render.fontFace(x.face) || Render.fontRole(x.font);
  }
  /** 요소에 글꼴 적용 - 역할이면 face 를 지우고 font(본문 = 지움), 이름이면 face. 표 객체는 style 에(요소의 face 는 지운다 - style 이 이기므로 하나만 둔다) */
  function setFontPick(x, v) {
    const o = x.type === "table-obj" ? (x.style = x.style || {}) : x;
    if (isFontRole(v)) { delete o.face; if (o !== x) delete x.face; if (v === "body") delete o.font; else o.font = v; return; }
    const f = Render.fontFace(v); if (!f) return;
    o.face = f; if (o !== x) delete x.face;
  }
  const FONT_PICK_TYPES = (x) => TEXTY.has(x.type) || x.type === "table" || x.type === "table-obj" || x.type === "bullets";
  /** 바꿀 대상 = 고른 요소 가운데 잠기지 않은 것(+ ok 판정) - mutate(서식 줄 · 메뉴) · 속성 패널 칸(data-k) · 묶음 단추(.seg)가 모두 이 함수로(여럿 중 일부만 잠겨도 잠긴 것은 건너뛴다 · 0.26.59). 잠금 토글은 예외(toggleLock) */
  const editEls = (ok) => selEls().filter((x) => !x.locked && (!ok || ok(x)));
  function mutate(fn, ok) {
    const els = editEls(ok); if (!els.length) return;  // 바꿀 대상 = 고른 것 중 잠기지 않은 것(editEls · 0.26.59 - 서식 줄 단추 · 색 · 메뉴가 모두 이 길)
    snapshot(); for (const el of els) { fn(el); if (isLine(el)) Object.assign(el, Render.lineBox(el)); } afterChange();
  }
  const hasFill = (x) => ["rect", "ellipse", "pill", "text", "plan", "shape"].includes(x.type);
  const hasStroke = (x) => ["rect", "ellipse", "pill", "text", "shape"].includes(x.type);
  const hasColor = (x) => TEXTY.has(x.type) || x.type === "bullets" || isLine(x);
  // 서식 줄 색 단추의 색 종류(분리형 단추의 '마지막 색' - 공용 NexaColor 종류: 세 화면 · 새로고침 · 다른 문서에서도 같은 기억). color = 선이면 선 색 · 아니면 글자색
  const COLOR_KIND = { fill: "fill", stroke: "line", dot: "text", cfill: "cell", ccolor: "text", headFill: "cell", headColor: "text", cbd: "border" };
  const colorKind = (f, el) => (f === "color" ? (el && isLine(el) ? "line" : "text") : COLOR_KIND[f] || "");
  function palette(anchor, cur, allowNone, apply, alpha) {
    // 공용 색 고르기 창(nexa-color.js - 페이지·시트와 같은 창): 테마 색(이름으로 저장 - 템플릿을 바꾸면 따라 바뀐다) + 표준 색·직접 고르기(#rrggbb 로 저장)
    // 분리형 단추(서식 줄)의 왼쪽이면 창 없이 마지막 색 · 오른쪽 ▾ 면 창(고른 색 = 다음 마지막 색). alpha = 투명도 줄(채움 · 테두리 · 선 - 고르면 "#rrggbbaa" · 테마 색도 색 값으로 풀린다)
    const lk = anchor && anchor.dataset && anchor.dataset.f ? colorKind(anchor.dataset.f, selEl()) : "";
    if (window.NexaColor && lk && NexaColor.isMain(anchor)) { const v = NexaColor.last(lk); if (v) return apply(alpha ? v : NexaColor.base6(v)); }
    if (window.NexaColor) return NexaColor.open(anchor, { value: typeof cur === "string" ? cur : "", groups: (S.tokens && S.tokens.groups) || {}, color: (c) => Render.color(c), allowNone: !!allowNone, noneLabel: "없음", alpha: !!alpha, lastKey: lk || undefined, onPick: (v) => apply(v || "") });
    const T = S.tokens, groups = Object.entries(T.groups || {});
    const items = [];
    if (allowNone) items.push({ label: "없음", on: !cur, act: () => apply("") });
    for (const [g, names] of groups) {
      items.push({ h: g });
      items.push({ html: `<div class="pal">${names.map((n) => `<button data-c="${esc(n)}" class="${n === cur ? "on" : ""}" title="${esc(n)} ${Render.color(n)}" style="background:${Render.color(n)}"></button>`).join("")}</div>`,
        bind: (node) => node.addEventListener("click", (e) => { const b = e.target.closest("[data-c]"); if (b) { closeMenu(); apply(b.dataset.c); } }) });
    }
    openMenu(anchor, items);
  }
  function posMenu(anchor) {
    const el = selEl(); if (!el) return;
    if (isMulti()) return multiPosMenu(anchor);
    const b = boxOf(el);
    const al = (k) => mutate((e) => {
      if (isLine(e)) return;
      const p = NexaObjects.align([e], k, { x1: 0, y1: 0, x2: SW, y2: SH })[0]; e.x = p.x; e.y = p.y;  // 계산은 공용(nexa-objects.js)
    });
    openMenu(anchor, [
      { h: "슬라이드 기준 정렬" },
      { icon: "⇤", label: "왼쪽 정렬", act: () => al("l") }, { icon: "↔", label: "가로 중앙", act: () => al("c") }, { icon: "⇥", label: "오른쪽 정렬", act: () => al("r") }, "-",
      { icon: "⤒", label: "위쪽 정렬", act: () => al("t") }, { icon: "↕", label: "세로 중앙", act: () => al("m") }, { icon: "⤓", label: "아래쪽 정렬", act: () => al("b") }, "-",
      NexaShape.alignMenu(slideAlign()), "-",  // 맞춤 ›(세 편집기 공용 묶음 - 간격 같게 포함 · 위 여섯 항목은 그대로)
      ...NexaShape.orderItems(zorder), "-",  // 순서 = 공용(개체 오른쪽 메뉴 · 페이지 · 시트와 같은 문구 · 차례 · 단축키)
      { html: `<div class="pos">${isLine(el) ? ["x1", "y1", "x2", "y2"].map((k) => `<div class="r"><label>${k}</label><input type="number" data-p="${k}" value="${el[k]}"> px</div>`).join("")
          : `<div class="r"><label>너비</label><input type="number" data-p="w" value="${b.w}"> <label>높이</label><input type="number" data-p="h" value="${b.h}"></div>
             <div class="r"><label>X</label><input type="number" data-p="x" value="${b.x}"> <label>Y</label><input type="number" data-p="y" value="${b.y}"></div>`}
          <div class="hint" style="margin:0">px · 슬라이드 1280×720</div></div>`,
        bind: (node) => node.addEventListener("change", (e) => { const k = e.target.dataset.p; if (k) mutate((x) => { x[k] = Math.round(+e.target.value); }); }) },
    ]);
  }
  /** 여럿 고른 요소의 맞춤(고른 묶음 기준 · 잠긴 요소 · 선은 뺀다) - 위치 조정 메뉴 · 속성 패널 맞춤 단추가 같이 쓴다. k = l · c · r · t · m · b */
  function alignSel(k) {
    const els = selEls().filter((x) => !x.locked && !isLine(x)); if (els.length < 2) { toast("잠기지 않은 상자 요소를 2개 이상 고르세요"); return; }
    const ps = NexaObjects.align(els, k, NexaObjects.bounds(els.map(boxOf)));  // 계산은 공용(nexa-objects.js)
    snapshot(); els.forEach((e, i) => { e.x = ps[i].x; e.y = ps[i].y; }); afterChange();
  }
  /** 맞춤 · 간격 같게(0.26.57 - 속성 패널 맞춤 줄 · 메뉴 '맞춤 ›' · 기능 찾기가 같이 쓴다). 하나 = 슬라이드 기준 · 둘 이상 = 고른 묶음 기준(토글 '슬라이드에 맞춤'이면 슬라이드) ·
   *  간격 같게 = 셋 이상(토글이면 둘 이상 - 슬라이드 폭에 고르게) · 잠긴 요소 · 선은 뺀다(위치 조정 메뉴와 같은 규칙) · 계산은 공용 NexaObjects.alignPlan · 실행 취소 한 단계 */
  const alignEls = () => selEls().filter((x) => !x.locked && !isLine(x));
  const slideAlign = () => { const n = alignEls().length; return { n, frame: true, toFrame: NexaShape.alignTo("slide"), toLabel: "슬라이드에 맞춤", ed: "slide", run: alignDo }; };
  function alignDo(how) {
    const els = alignEls(), to = els.length > 1 && NexaShape.alignTo("slide"), fr = { x1: 0, y1: 0, x2: SW, y2: SH };
    const ps = NexaObjects.alignPlan(els.map(boxOf), how, { frame: fr, toFrame: to });
    if (!ps) { toast(NexaObjects.alignWhy(els.length, how, { frame: true, toFrame: to })); return; }
    snapshot(); els.forEach((e, i) => { e.x = ps[i].x; e.y = ps[i].y; }); afterChange();
  }
  // 다중 선택 위치 조정 - 고른 요소 묶음 기준 정렬, 가로·세로 같은 간격 분배, 같은 크기
  function multiPosMenu(anchor) {
    const els = selEls().filter((x) => !x.locked && !isLine(x)); const bs = els.map(boxOf);
    if (els.length < 2) { toast("잠기지 않은 상자 요소를 2개 이상 고르세요"); return; }
    const BX = NexaObjects.bounds(bs), put = (ps) => els.forEach((e, i) => { e.x = ps[i].x; e.y = ps[i].y; });  // 정렬 · 분배 계산은 공용(nexa-objects.js)
    const run = (fn) => { snapshot(); fn(); afterChange(); };
    const al = (k) => alignSel(k);
    const dist = (ax) => run(() => put(NexaObjects.distribute(els, ax)));  // 양 끝은 그대로, 사이 간격을 같게
    const same = (k) => run(() => els.forEach((e) => { if (k !== "h") e.w = el.w; if (k !== "w") e.h = el.h; }));
    const el = selEl();
    openMenu(anchor, [
      { h: `선택한 ${els.length}개 기준 정렬` },
      { icon: "⇤", label: "왼쪽 맞춤", act: () => al("l") }, { icon: "↔", label: "가로 가운데", act: () => al("c") }, { icon: "⇥", label: "오른쪽 맞춤", act: () => al("r") }, "-",
      { icon: "⤒", label: "위쪽 맞춤", act: () => al("t") }, { icon: "↕", label: "세로 가운데", act: () => al("m") }, { icon: "⤓", label: "아래쪽 맞춤", act: () => al("b") }, "-",
      { h: "분배 (3개 이상)" },
      { icon: "⇹", label: "가로 같은 간격", disabled: els.length < 3, act: () => dist("x") }, { icon: "⇳", label: "세로 같은 간격", disabled: els.length < 3, act: () => dist("y") }, "-",
      { h: "크기 맞추기 (주 선택 기준)" },
      { label: "같은 너비", act: () => same("w") }, { label: "같은 높이", act: () => same("h") }, { label: "같은 크기", act: () => same("wh") }, "-",
      NexaShape.alignMenu(slideAlign()), "-",  // 맞춤 ›(세 편집기 공용 묶음 - 토글 '슬라이드에 맞춤' 포함)
      ...NexaShape.orderItems(zorder),  // 순서 = 공용(한 개 고른 위치 조정 · 개체 메뉴와 같은 네 항목)
    ]);
  }
  // 서식 줄 언어 고르기 - 찾기 칸이 있는 메뉴
  function langMenu(anchor) {
    const cur = Render.langOf(selEl());
    openMenu(anchor, [{ html: `<div class="lang-pick"><input type="search" placeholder="언어 찾기 - 이름·별칭" data-lq="1"><div class="lang-list"></div></div>`,
      bind: (node) => {
        const inp = node.querySelector("[data-lq]"), list = node.querySelector(".lang-list");
        const draw = () => {
          const q = inp.value.trim().toLowerCase();
          const ks = langKeys().filter((k) => !q || [k, S.langs[k].label, ...(S.langs[k].alias || [])].some((x) => x.toLowerCase().includes(q)));
          list.innerHTML = ks.map((k) => `<button data-lk="${esc(k)}" class="${k === cur ? "on" : ""}">${esc(S.langs[k].label)}<small>${esc(k)}</small></button>`).join("") || `<div class="hint">없음</div>`;
        };
        inp.addEventListener("input", draw);
        inp.addEventListener("keydown", (e) => { if (e.key === "Enter") { const b = list.querySelector("[data-lk]"); if (b) b.click(); } });
        list.addEventListener("click", (e) => { const b = e.target.closest("[data-lk]"); if (!b) return; closeMenu(); mutate((x) => { x.lang = b.dataset.lk; }, (x) => x.type === "code"); });
        draw(); setTimeout(() => inp.focus(), 0);
      } }]);
  }
  function zorder(k) {
    const s = slide(), els = selEls().filter((x) => !x.locked); if (!els.length) return;  // 잠긴 요소는 뺀다(페이지 개체 · 시트 그림과 같다)
    // 계산은 공용(nexa-objects.js - 페이지 개체 · 시트 그림과 같은 규칙): 고른 요소끼리의 순서를 지키고, 끝에 막힌 요소는 그대로 둔다
    const all = s.elements.slice(), ord = NexaObjects.reorder(all.map((x) => els.includes(x)), k);
    if (!ord && !els.some((x) => x.z != null)) return;  // 바뀌는 것이 없으면(이미 맨 앞 · 맨 뒤) 실행 취소 기록도 남기지 않는다(페이지 · 시트와 같다)
    snapshot(); els.forEach((x) => delete x.z);
    if (ord) s.elements.splice(0, all.length, ...ord.map((i) => all[i]));
    afterChange();
  }
  function onFtb(e) {
    const t = e.target.closest("[data-f]"); if (!t) return;
    const f = t.dataset.f, el = selEl(); if (!el) return;
    const same = (x) => x.type === el.type;
    if (e.type === "change") {
      if (f === "rsize") { richSize(t.value); return; }  // 글 편집 중 - 고른 글자 크기
      if (f === "size") mutate((x) => { x.size = +t.value > 0 ? Math.max(6, Math.min(400, ptPx(+t.value))) : defSize(x); }, (x) => SIZED.has(x.type));  // 칸은 pt · 저장은 px(전과 같은 형식)
      if (f === "csize") { const v = parseFloat(t.value); cellApply("size", v > 0 ? ptPx(v) : null); }  // 셀 크기(pt → px) - 빈 값 = 표 기본
      if (f === "width") { mutate((x) => { x.width = +t.value > 0 ? NexaShape.lwPx(+t.value, x.width) : 2; }, isLine); if (window.NexaColor && +t.value > 0) NexaColor.lineMerge({ w: +t.value }); }  // 굵기 칸은 pt · 저장은 px(lwPx - 같은 pt 면 옛 값 그대로) · 마지막 선 모양(pt)에도
      if (f === "font" && t.value) mutate((x) => setFontPick(x, t.value), FONT_PICK_TYPES);
      if (f === "cfont" && t.value) cellFont(t.value);
      if (f === "shape" || f === "chart" || f === "icon" || f === "effect") mutate((x) => setProp(x, f, t.value), same);
      if (f === "opacity") { const o = 1 - Math.max(0, Math.min(100, +t.value || 0)) / 100; mutate((x) => { if (o < 1) x.opacity = Math.round(o * 100) / 100; else delete x.opacity; }, (x) => x.type === "image"); }  // 칸 = 투명도 %(0 = 불투명) · 저장 = opacity(불투명도 0~1 - 전과 같은 값)
      return;
    }
    if (t.tagName === "INPUT" || t.tagName === "SELECT") return;
    // ---- 종류별
    if (f === "dot") palette(t, el.dot, true, (c) => mutate((x) => { if (c) x.dot = c; else delete x.dot; }, (x) => x.type === "bullets"));
    const stOf = (x) => (x.type === "table-obj" ? (x.style = x.style || {}) : x);
    // 표 칸 채움(머리 행 채움 · 칸 채움) = 투명도 줄을 켠다(PG-194 - "#rrggbbaa" · render.js strokeCss ↔ export_pptx a:alpha)
    if (f === "headFill") palette(t, (stOf(el)).headFill, true, (c) => mutate((x) => { const o = stOf(x); if (c) o.headFill = c; else delete o.headFill; }, isTbl), true);
    if (f === "headColor") palette(t, (stOf(el)).headColor, true, (c) => mutate((x) => { const o = stOf(x); if (c) o.headColor = c; else delete o.headColor; }, isTbl));
    if (f === "tfit") { snapshot(); fitRows(el); afterChange(); return; }
    if (f === "tconv") { snapshot(); if (el.type === "table") ensureObj(el, "표 객체로 바꿨습니다 - 셀을 눌러 서식을 넣을 수 있습니다 (Ctrl+Z 로 되돌리기)"); else objToTableEl(el); afterChange(); return; }
    if (f === "cfill") palette(t, cellProp(el, "fill"), true, (c) => cellApply("fill", c || null), true);
    if (f === "ccolor") palette(t, cellProp(el, "color"), true, (c) => cellApply("color", c || null));
    if (f === "cbold") cellApply("bold", !cellProp(el, "bold"));
    if (f === "citalic") cellApply("italic", !cellProp(el, "italic") || null);
    if (f === "calign") cellApply("align", t.dataset.v);
    if (f === "cvalign") { const o = ["top", "middle", "bottom"], v = o[(o.indexOf(cellProp(el, "valign") || "middle") + 1) % 3]; cellApply("valign", v === "middle" ? null : v); }
    if (f === "cmerge") cellMerge();
    if (f === "csplit") cellSplitAsk();
    if (f === "csort") cellSort(t.dataset.v === "desc");
    if (f === "crowcol") cellRowCol(t.dataset.v);
    if (f === "cclear") clearCells();
    if (f === "cbd" && window.NexaColor) NexaColor.openBorder(t, { groups: (S.tokens && S.tokens.groups) || {}, color: (c) => Render.color(c), onPick: (v) => { cellBorderPick(v); NexaColor.setBorder(v, (c) => Render.color(c)); } });  // ▾ = 공용 테두리 창(세 화면 같은 창 - PG-134 ⑤) · 고른 것 = 마지막 테두리
    if (f === "marker") openMenu(t, [
      { h: "항목" }, { html: `<div class="pal" style="grid-template-columns:repeat(6,auto)">${MARKER_OPTS.map(([k, l]) => `<button data-mk="${esc(k)}" class="${(el.marker || "●") === k ? " on" : ""}" style="width:auto;min-width:22px;padding:0 5px;background:#fff;font:12px var(--font)" title="${esc(l)}">${esc(l)}</button>`).join("")}</div>`, bind: (n) => n.addEventListener("click", (ev) => { const b = ev.target.closest("[data-mk]"); if (b) { closeMenu(); mutate((x) => setProp(x, "marker", b.dataset.mk), (x) => x.type === "bullets"); } }) },
      { h: "하위 항목" }, { html: `<div class="pal" style="grid-template-columns:repeat(6,auto)">${SUB_MARKER_OPTS.map(([k, l]) => `<button data-smk="${esc(k)}" class="${(el.subMarker || "–") === k ? " on" : ""}" style="width:auto;min-width:22px;padding:0 5px;background:#fff;font:12px var(--font)" title="${esc(l)}">${esc(l)}</button>`).join("")}</div>`, bind: (n) => n.addEventListener("click", (ev) => { const b = ev.target.closest("[data-smk]"); if (b) { closeMenu(); mutate((x) => setProp(x, "subMarker", b.dataset.smk), (x) => x.type === "bullets"); } }) }, "-",
      { label: "글 앞 번호·기호 감지", on: el.autoNum !== false, act: () => mutate((x) => setProp(x, "autoNum", x.autoNum === false ? "on" : "off"), (x) => x.type === "bullets") },
    ]);
    // 문단 앞 · 뒤 간격(spaceBefore · spaceAfter - px) 고르기 - 0 = 키를 지움(기본). 지금 값이 목록에 없으면 그 값도 끼워 보인다
    const paraGapItems = (key, label, ok) => { const cur = +el[key] || 0, list = [0, 4, 8, 12, 18, 24, 36]; if (!list.includes(cur)) list.push(cur); list.sort((x, y) => x - y);
      return [{ h: `${label} px (지금 ${cur})` }, { html: `<div class="pal" style="grid-template-columns:repeat(8,auto)">${list.map((v) => `<button data-pg="${v}" class="${cur === v ? " on" : ""}" style="width:auto;min-width:26px;padding:0 5px;background:#fff;font:12px var(--font)">${v}</button>`).join("")}</div>`,
        bind: (n) => n.addEventListener("click", (ev) => { const b = ev.target.closest("[data-pg]"); if (b) { closeMenu(); mutate((x) => setProp(x, key, +b.dataset.pg ? b.dataset.pg : ""), ok); } }) }]; };
    // 줄 간격 목록 = 공용(NexaFormat.LINES - 페이지 · 시트와 같은 것). 지금 값이 목록에 없으면(예: 1.3) 그 값도 끼워 보인다
    const lineList = (cur) => (NexaFormat.LINES.some((v) => Math.abs(v - cur) < 0.001) ? NexaFormat.LINES : [...NexaFormat.LINES, cur].sort((x, y) => x - y));
    if (f === "spacing" && el.type === "bullets") {
      const lh = el.lineHeight || 1.4, gap = el.gap == null ? 14 : el.gap, sub = el.subSize || Math.round((el.size || defSize(el)) * 0.85);
      openMenu(t, [
        { h: `줄 높이 (지금 ${lh})` }, ...lineList(lh).map((v) => ({ label: String(v), on: Math.abs(lh - v) < 0.001, act: () => mutate((x) => { x.lineHeight = v; }, (x) => x.type === "bullets") })), "-",
        { h: `항목 간격 px (지금 ${gap})` }, ...[0, 6, 10, 14, 20, 28, 35, 44].map((v) => ({ label: String(v), on: gap === v, act: () => mutate((x) => { x.gap = v; }, (x) => x.type === "bullets") })), "-",
        ...paraGapItems("spaceBefore", "문단 앞 간격", (x) => x.type === "bullets"), "-",
        { h: `하위 크기 px (지금 ${el.subSize || `자동 ${sub}`})` }, ...[-6, -4, -2, 0].map((d) => { const v = (el.size || defSize(el)) + d; return { label: `${v}${d ? ` (${d})` : " (같게)"}`, on: el.subSize === v, act: () => mutate((x) => { x.subSize = v; }, (x) => x.type === "bullets") }; }), { label: "자동", on: !el.subSize, act: () => mutate((x) => { delete x.subSize; }, (x) => x.type === "bullets") },
      ]);
      return;
    }
    if (f === "tblop") { snapshot(); tableOp(el, t.dataset.v); afterChange(); }
    if (f === "legend") { const o = ["none", "bottom", "right"], cur = el.legend || (((el.series || []).length > 1 || el.chart === "pie" || el.chart === "doughnut") ? "bottom" : "none"); const v = o[(o.indexOf(cur) + 1) % 3]; mutate((x) => setProp(x, "legend", v), same); }
    if (f === "labels") { const v = el.labels ? "off" : "on"; mutate((x) => setProp(x, "labels", v), same); }
    if (f === "grid") { const v = el.grid === false ? "on" : "off"; mutate((x) => setProp(x, "grid", v), same); }
    if (f === "crop") {
      const c = (el.crop || [0, 0, 0, 0]).map((v) => Math.round((v || 0) * 100));
      openMenu(t, [{ h: "자르기 % (왼쪽 · 위 · 오른쪽 · 아래)" }, { html: `<div style="display:flex;gap:4px;padding:4px 10px;align-items:center">${c.map((v, i) => `<input type="number" min="0" max="95" step="1" data-ci="${i}" value="${v}" title="${["왼쪽", "위", "오른쪽", "아래"][i]}" style="width:52px;border:1px solid var(--line);border-radius:6px;padding:3px 4px">`).join("")}<button class="chip sm primary" data-capply="1">적용</button></div>`,
        bind: (n) => { n.querySelector("[data-capply]").onclick = () => { const nv = [...n.querySelectorAll("[data-ci]")].map((i) => Math.max(0, Math.min(95, +i.value || 0)) / 100); closeMenu(); mutate((x) => { if (nv.some((v) => v)) x.crop = nv; else delete x.crop; }, (x) => x.type === "image"); }; n.addEventListener("keydown", (ev) => { if (ev.key === "Enter") n.querySelector("[data-capply]").click(); ev.stopPropagation(); }); } },
        "-", { label: "자르기 없음", disabled: !c.some(Boolean), act: () => mutate((x) => { delete x.crop; }, (x) => x.type === "image") }]);
    }
    if (f === "imgpick") imagePick(el);
    if (f === "mermaid") mermaidDialog(el);
    if (f === "ungroup") ungroupSel();
    if (f === "lineno") { const on = el.lineNo === false; mutate((x) => { if (on) delete x.lineNo; else x.lineNo = false; }, (x) => x.type === "code"); }
    if (f === "conv") { snapshot(); convertEl(el, t.dataset.v); afterChange(); }
    // ---- 공통
    if (f === "shadow") { const v = el.shadow ? "off" : "on"; mutate((x) => setProp(x, "shadow", v), hasShadow); }
    if (f === "link") openMenu(t, [{ h: "링크 - https://… · #3(슬라이드 번호) · #s07(슬라이드 id)" }, { html: `<div style="display:flex;gap:6px;padding:4px 10px"><input type="text" data-lk="1" value="${esc(el.link || "")}" placeholder="https://… · #3 · #s07" style="width:240px;border:1px solid var(--line);border-radius:6px;padding:4px 6px"><button class="chip sm primary" data-lapply="1">적용</button></div>`,
      bind: (n) => { const i = n.querySelector("[data-lk]"); n.querySelector("[data-lapply]").onclick = () => { const v = i.value; const why = NexaShape.linkWhy(v, slideLinkWhy); if (why) { toast(why, 4000); return; } closeMenu(); mutate((x) => setProp(x, "link", v), (x) => !isLine(x)); }; i.addEventListener("keydown", (ev) => { if (ev.key === "Enter") n.querySelector("[data-lapply]").click(); ev.stopPropagation(); }); setTimeout(() => i.focus(), 20); } },
      "-", { label: "링크 지우기", disabled: !el.link, act: () => mutate((x) => { delete x.link; }, (x) => !isLine(x)) }]);
    if (f === "rot") openMenu(t, [  // 회전 · 뒤집기 항목 = 공용(NexaShape.rotItems - 개체 오른쪽 메뉴 · 페이지 · 시트와 같은 문구 · 차례 · 그림) · 뒤집기 = 고른 요소마다 제자리에서
      ...NexaShape.rotItems(+el.rot || 0, (v) => mutate((x) => setProp(x, "rot", v), TURNABLE), (d) => mutate((x) => setProp(x, "rot", (((+x.rot || 0) + d) % 360 + 360) % 360), TURNABLE),
        { h: !!el.flipH, v: !!el.flipV, act: (k) => mutate((x) => { if (x["flip" + k]) delete x["flip" + k]; else x["flip" + k] = true; }, TURNABLE) }),
    ]);
    // 투명도 줄 - 채움 · 테두리 · 선 색만(글자색에는 없다 - 고른 요소에 글자 요소가 섞이면 끈다)
    if (f === "color") { const cs = selEls().filter(hasColor), lineOnly = cs.length > 0 && cs.every(isLine); palette(t, el.color, false, (c) => mutate((x) => { x.color = c; }, hasColor), lineOnly); }
    if (f === "fill") palette(t, el.fill, true, (c) => mutate((x) => { if (c) x.fill = c; else delete x.fill; }, hasFill), hasFill(el));
    if (f === "stroke") palette(t, el.stroke, true, (c) => mutate((x) => { if (c) x.stroke = c; else delete x.stroke; }, hasStroke), true);
    if (f === "bold") { const on = !selEls().filter((x) => TEXTY.has(x.type)).every(boldOf); mutate((x) => { x.bold = on; }, (x) => TEXTY.has(x.type)); }  // 엑셀 방식(DR-P24 와 같게) - 하나라도 보통이면 모두 굵게, 전부 굵을 때만 끈다
    if (f === "align") mutate((x) => { x.align = t.dataset.v; }, (x) => TEXTY.has(x.type));
    if (f === "spacing") {
      const lh = el.lineHeight || (el.type === "text" ? 1.4 : 1.2), va = el.valign || (el.type === "text" ? "top" : "middle");
      openMenu(t, [
        { h: `줄 간격 (지금 ${lh})` }, ...lineList(lh).map((v) => ({ label: String(v), on: Math.abs(lh - v) < 0.001, act: () => mutate((x) => { x.lineHeight = v; }, (x) => TEXTY.has(x.type)) })), "-",
        ...paraGapItems("spaceBefore", "문단 앞 간격", (x) => TEXTY.has(x.type)), "-", ...paraGapItems("spaceAfter", "문단 뒤 간격", (x) => TEXTY.has(x.type)), "-",
        { h: "세로 정렬" }, ...[["top", "위"], ["middle", "가운데"], ["bottom", "아래"]].map(([k, l]) => ({ label: l, on: va === k, act: () => mutate((x) => { x.valign = k; }, (x) => TEXTY.has(x.type)) })),
      ]);
    }
    if (f === "head") { const o = ["none", "end", "start", "both"], v = o[(o.indexOf(el.head || (el.type === "arrow" ? "end" : "none")) + 1) % 4]; mutate((x) => setHead(x, v), isLine); }
    if (f === "dash") { const o = ["solid", "dash", "dot"], v = o[(o.indexOf(el.dash || "solid") + 1) % 3]; mutate((x) => { x.dash = v; }, isLine); if (window.NexaColor) NexaColor.lineMerge({ dash: v }); }
    if (f === "lstyle" && window.NexaColor) {  // 선 모양 분리형 - 왼쪽 = 마지막 굵기 · 모양(선 · 테두리 있는 도형 모두) · 오른쪽 = 목록(고른 한 가지만 걸고 마지막 설정에 합친다)
      const put = (v) => mutate((x) => {
        const px = (old) => (+v.w > 0 ? NexaShape.lwPx(+v.w, old) : 0);  // pt → px(같은 pt 면 옛 값 그대로)
        if (isLine(x)) { const w = px(x.width); if (w) x.width = w; if (v.dash) x.dash = v.dash; return; }
        { const w = px(x.strokeWidth); if (w) x.strokeWidth = w; } if (v.dash) { if (v.dash === "solid") delete x.strokeDash; else x.strokeDash = v.dash; }
      }, (x) => isLine(x) || (hasStroke(x) && !!x.stroke));
      if (NexaColor.isMain(t)) put(NexaColor.lastPick("lstyle", { w: 1, dash: "solid" }));
      else NexaColor.openLine(t, isLine(el) ? { w: NexaShape.lwPt(el.width || 2), dash: el.dash || "solid" } : { w: NexaShape.lwPt(el.strokeWidth || 1), dash: el.strokeDash || "solid" }, (part) => { NexaColor.lineMerge(part); put(part); });
    }
    if (f === "cbdlast" && window.NexaColor) {  // 셀 테두리 분리형의 왼쪽 - 마지막 테두리(변 · 굵기 · 모양 · 색)를 고른 셀에 그대로(PPT 테두리 단추처럼)
      cellBorderPick(NexaColor.lastPick("tborder", NexaColor.TB_DEF));
    }
    if (f === "fmtcopy") { if (S.fmt) fmtEnd(); else fmtCopy(e.detail >= 2); }
    if (f === "copy") copyText(el.text || "");
    if (f === "lang") langMenu(t);
    if (f === "dup") dupEl();
    if (f === "del") delEl();
    if (f === "lock") toggleLock();
    if (f === "pos") posMenu(t);
    if (f === "memo") openMemo({ element: el.id, elements: selIds() });
  }

  /** 속성 탭을 열고 링크 칸에 초점(기능 찾기 objLink · 오른쪽 메뉴 '링크…'가 같이 쓴다 - 0.26.65) */
  function objLinkFocus() { switchTab("props"); renderProps(); NexaShape.linkFocus($("#tab-props")); }
  /** 잠금 켜고 끄기 - 고른 요소 모두 · 주 선택의 반대로(서식 줄 🔒 · 속성 패널 자물쇠 · 메뉴 · 기능 찾기가 같이 쓴다 · 실행 취소 한 단계) */
  function toggleLock() {
    const el = selEl(); if (!el) return;
    const on = !el.locked, els = selEls(); snapshot(); for (const x of els) { if (on) x.locked = true; else delete x.locked; } afterChange();  // 잠금 토글은 잠긴 것도 대상(mutate = editEls 는 잠긴 것을 빼므로 따로)
    toast(on ? "잠갔습니다 - 옮기기·크기·지우기를 막습니다" : "잠금을 풀었습니다");
  }
  // ---------------------------------------------------------------- 오른쪽 클릭 메뉴
  function ctxMenu(e) {
    if (S.mode !== "edit") return;
    let node = e.target.closest("#host .rs-el");
    if (!node && !S.editing && e.target.closest("#ov")) {  // 고른 요소 위의 덮개 층(표 경계 손잡이 · 행·열 띠 · 크기 손잡이)을 눌렀다 - 그 아래의 고른 요소 메뉴를 연다.
      // 전에는 표 칸을 한 번 고른 뒤 경계 손잡이가 덮은 자리를 다시 오른쪽 클릭하면 메뉴가 뜨지 않았다(글 편집 중에는 브라우저 메뉴 그대로)
      const pt = toSlide(e), hit = selEls().find((x) => pt.x >= x.x && pt.x <= x.x + x.w && pt.y >= x.y && pt.y <= x.y + x.h);
      if (hit) node = $(`#host .rs-el[data-id="${CSS.escape(hit.id)}"]`);
    }
    if (!node) {  // 빈 자리 - 그 점에 새 댓글(PowerPoint 의 '새 댓글'과 같다)
      if (!CMT || S.editing || !e.target.closest("#stage")) return;
      const pt = toSlide(e); e.preventDefault();
      openMenu({ x: e.clientX, y: e.clientY }, [CMT.menuItem({ x: Math.round(pt.x), y: Math.round(pt.y) })]);
      return;
    }
    e.preventDefault(); if (!selIds().includes(node.dataset.id)) select(node.dataset.id);
    const el = selEl(), lk = selEls().every((x) => x.locked);
    let tblItems = [];
    if (isTbl(el) && !isMulti() && !el.locked) {  // 표 안 오른쪽 클릭 - 누른 셀이 선택에 없으면 그 셀을 고르고, 셀 기준 메뉴
      const rc = cellAt(el, toSlide(e));
      if (rc) { if (!S.cell || S.cell.id !== el.id || !S.cell.set.has(cellKey(rc[0], rc[1]))) setCells(el, [rc], rc); tblItems = tableCtxItems(el); }
    }
    // 항목과 순서는 공용(NexaShape.menu - 페이지·시트 개체 메뉴와 같은 것): 머리 → 복제 · 지우기 → 순서 → 채움 → 선 → 회전 · 그림자 → 아래의 슬라이드 고유 항목
    const n = selIds().length, word = TYPE_KO[el.type] || el.type;
    const memo = { label: isMulti() ? `이 요소 ${n}개에 요청 메모` : "이 요소에 요청 메모", act: () => openMemo({ element: el.id, elements: selIds() }) };
    const extra = [
      { label: isMulti() ? `복사 (${n}개)` : "복사", key: "Ctrl+C", act: () => OBJ.copy() },
      { label: "잘라내기", key: "Ctrl+X", disabled: lk, act: () => OBJ.copy(true) },
      { label: "붙여넣기", key: "Ctrl+V", disabled: !OBJ.hasClip(), act: () => OBJ.paste() },
      { label: "묶기", key: "Ctrl+G", disabled: selEls().length < 2, act: () => groupSel() }, { label: "묶음 풀기", key: "Ctrl+Shift+G", disabled: !el || el.type !== "group", act: () => ungroupSel() }, "-",
      { label: "글자 편집", key: "Enter", act: () => startEdit(el) }, "-",
      ...(el.type === "image" ? [{ label: "원래 크기", disabled: isMulti() || !!el.locked, act: () => imageNatural(el) }, "-"] : []),  // 시트 · 페이지 그림 메뉴와 같은 문구(하나 · 잠기지 않은 그림만)
      ...(isTbl(el) ? [{ label: el.type === "table" ? "표 객체로 변환" : "렌더 표로 변환", act: () => { snapshot(); if (el.type === "table") ensureObj(el, "표 객체로 바꿨습니다 (Ctrl+Z 로 되돌리기)"); else objToTableEl(el); afterChange(); } }, "-"] : []),
      { label: "서식 복사", key: "Ctrl+Shift+C", act: () => fmtCopy(false) }, ...(S.fmt ? [{ label: "서식 적용", key: "Ctrl+Shift+V", act: () => fmtPasteTo(selIds()) }] : []),
      { label: `이 서식을 새 ${word} 요소의 기본으로`, act: () => setDefStyle(el) }, ...(defStyleOf(el.type) ? [{ label: `${word} 기본 서식 지우기`, act: () => { LS.set(defStyleKey(el.type), ""); toast("기본 서식을 지웠습니다"); } }] : []), "-",
      memo, ...(CMT ? [CMT.menuItem(cmtAnchorOf(el))] : []),
      ...(el.link && el.link.deck && !isMulti() ? ["-", { label: `시트에서 새로 고침 (${el.link.range})`, act: () => refreshLinks(el) },
        { label: "원본 시트 열기", act: () => window.open(`${sheetUrl(el.link.deck)}#${encodeURIComponent(el.link.tab)}!${el.link.range}`, "_blank") },
        { label: "시트 연결 끊기(지금 값은 남김)", act: () => { snapshot(); delete el.link; afterChange(); toast("연결을 끊었습니다 - 값은 그대로입니다"); } }] : []),
    ];
    const shaped = (x) => hasFill(x) || isLine(x);  // 채움·선 항목을 내는 종류(상자 · 원 · 칩 · 글자 · 도형 · 선 · 화살표)
    const objItems = NexaShape.menu(toShape(el), {
      title: isMulti() ? `요소 ${n}개` : `${word} ${el.id}`, kind: selEls().every(shaped) ? "shape" : "image", rotate: selEls().some(TURNABLE),  // 회전 · 뒤집기 묶음 = 대상이 하나라도 있으면(잠긴 것 · 선 · 표는 set · fromShape · 공용 canTurn 이 건너뛴다)
      set: (fn) => mutate((x) => fromShape(x, fn(toShape(x))), (x) => !x.locked),  // 고른 요소 모두에(잠긴 것은 빼고)
      dup: () => dupEl(), del: lk ? null : () => delEl(), order: zorder, align: NexaShape.alignMenu(slideAlign()), extra, locked: lk, lock: () => toggleLock(),  // 잠금 / 잠금 풀기(0.26.58 - 페이지 · 시트와 같은 자리)
      props: () => switchTab("props"),  // 속성… = 옆 패널 속성 탭(페이지 · 시트 개체 메뉴와 같은 끝 항목 · 패널을 접었으면 편다)
      link: !isMulti() && !isLine(el) && !(el.link && typeof el.link === "object") ? { v: el.link, focus: () => objLinkFocus(), open: (v) => followEdit(v), clear: () => mutate((x) => { delete x.link; }, (x) => !isLine(x) && typeof x.link === "string") } : null,  // 링크… · 링크 열기 · 링크 지우기(0.26.65 - 하나 고름 · 선 · 시트 연결 뺌 · 잠기면 열기만)
    });
    // 표 칸 메뉴(DR-P29) - 처음 화면은 표 항목(넣기 · 지우기 · 합치기 · 글)과 묶음(고르기 › · 칸 › · 모양 ›)뿐, 개체 공용 항목(복제 · 순서 · 채움 · 선 · 복사 · 서식 …)은 '표 ›' 묶음으로.
    // 전에는 개체 항목 20여 개 아래에 표 항목 19개가 이어져 한 화면에 35개가 넘었다(기능·문구는 그대로 · 자리만)
    // '새 댓글'은 처음 화면에(세 화면 우클릭 첫 화면 같게) - 대신 '이 요소에 요청 메모'는 '표 ›' 묶음 안에만(objItems 의 extra 에 이미 있다 · 처음 화면 14 = DR-P29)
    openMenu({ x: e.clientX, y: e.clientY }, tblItems.length ? tableCtxMenu(tblItems, objItems, CMT ? CMT.menuItem(cmtAnchorOf(el)) : null) : objItems);
  }
  /** 표 칸 메뉴의 처음 화면(DR-P29 · PG-195 단위 시험이 떼어 센다) = 표 항목(tableCtxItems) + '표 ›'(개체 공용 항목) + 새 댓글 */
  function tableCtxMenu(tblItems, objItems, cmtItem) {
    return [...tblItems, { label: "표", sub: objItems }, ...(cmtItem ? ["-", cmtItem] : [])];
  }
  /** 슬라이드 요소 → 공용 도형 모형(nexa-shape.js 의 { shape, w, h, fill, line{c,w,dash} | null, rot, shadow }) - 메뉴·속성이 세 화면에서 같은 규칙을 쓰게 하는 어댑터.
   *  테두리: 슬라이드는 stroke 가 없으면 "선 없음"(공용의 line: null) · 선·화살표는 color · width · dash.
   *  굵기: 저장은 px(strokeWidth · width) 그대로 · 공용 모형에는 pt 로(NexaShape.lwPt - 세 편집기 같은 '굵기(pt)' 칸 · 0.26.58). fromShape 가 바뀐 것만 px 로 되돌린다(lwPx - 같은 pt 면 옛 px 그대로) */
  function toShape(x) {
    const b = boxOf(x), o = { shape: isLine(x) ? x.type : x.type === "ellipse" ? "ellipse" : "rect", w: b.w, h: b.h };
    if (isLine(x)) {
      o.line = {}; if (x.color) o.line.c = x.color; if (x.width !== undefined) o.line.w = NexaShape.lwPt(x.width); if (x.dash && x.dash !== "solid") o.line.dash = x.dash;
      if (x.head) o.head = x.head;
      for (const k of ["arrowStart", "arrowEnd"]) if (x[k] && typeof x[k] === "object") o[k] = { ...x[k] };  // 화살촉(0.26.62 - 공용 화살촉 칸 arrowRow · setArrow 가 고친다 · 필드 이름 · 값은 슬라이드 그대로)
      return o;
    }
    if (typeof x.fill === "string" && x.fill) o.fill = x.fill; else if (x.fill && NexaShape.gradOf(x.fill) && Object.keys(x.fill).length === 1) o.fill = x.fill;  // 그라데이션 - 공용 칸이 고친다(페이지 · 시트와 같은 표기)
    else if (x.fill) { o.fillOther = true; o.fill = "\u0001other"; }  // 자리 표시 값 - '없음'을 고르면 바뀐 것으로 잡혀 그라데이션이 지워진다(그대로면 손대지 않음)  // 그라데이션 등 - 메뉴가 '채움 없음'으로 보이지 않게
    if (x.stroke) { o.line = { c: x.stroke }; if (x.strokeWidth !== undefined) o.line.w = NexaShape.lwPt(x.strokeWidth); if (x.strokeDash && x.strokeDash !== "solid") o.line.dash = x.strokeDash; } else o.line = null;
    if (+x.rot) o.rot = +x.rot;
    for (const k of ["flipH", "flipV"]) if (x[k]) o[k] = true;  // 뒤집기(공용 메뉴 회전 묶음의 좌우 · 상하 뒤집기 - 0.26.59)
    if (x.shadow) o.shadow = x.shadow && typeof x.shadow === "object" ? { ...x.shadow } : true;  // 그림자 - 값 객체({blur, dx, dy, color, alpha})는 그대로 넘긴다(공용 칸이 값을 고친다)
    if (imgBorderable(x)) { delete o.shape; if (NexaShape.borderOf(x)) o.border = x.border; }  // 그림 테두리 - 공용 모형의 그림(shape 없음 = NexaShape.canBorder)으로 넘긴다(페이지 · 시트 그림과 같은 칸 · 메뉴). 액자 그림은 도형 모형 그대로(테두리 없음 - 액자가 이긴다)
    return o;
  }
  /** 속성 패널 그림 칸의 공용 모형(NexaShape.imageRows 의 자르기 · 투명도 · 대체 텍스트 - 페이지 · 시트와 같은 값) - toShape + crop · opacity · alt.
   *  그림은 액자여도 공용 그림 모형(shape 없음 = NexaShape.canBorder)으로 넘긴다(자르기 · 투명도 · 대체 텍스트를 공용 apply 가 고치게 - 테두리는 fromImgModel 이 액자면 쓰지 않는다 · 메뉴는 그대로 toShape) */
  function toImgModel(x) {
    const o = toShape(x); if (x.type !== "image") return o;
    delete o.shape;
    for (const k of ["crop", "opacity", "alt"]) if (x[k] != null) o[k] = Array.isArray(x[k]) ? x[k].slice() : x[k];
    return o;
  }
  /** 공용 그림 모형에서 바뀐 것만 요소에(fromShape + 자르기 · 투명도 · 대체 텍스트 - 공용 apply 가 키를 지우면 요소에서도 지운다) */
  function fromImgModel(x, y) {
    if (x.type !== "image") return fromShape(x, y);
    const o = toImgModel(x), same = (a, b) => JSON.stringify(a === undefined ? null : a) === JSON.stringify(b === undefined ? null : b);
    fromShape(x, y);
    for (const k of ["crop", "opacity", "alt"]) if (!same(o[k], y[k])) { if (y[k] == null) delete x[k]; else x[k] = Array.isArray(y[k]) ? y[k].slice() : y[k]; }
    return x;
  }
  /** 그림 요소의 원본 px { nw, nh } | null - 화면의 img(.rs-img)에서(문서에는 적지 않는다). 아직 안 실렸으면 실린 뒤 속성 패널을 다시 그린다(배율 칸이 그때 켜진다) */
  function imageNat(el) {
    const node = $(`#host .rs-el[data-id="${CSS.escape(el.id)}"]`), im = node && node.querySelector("img.rs-img"); if (!im) return null;
    if (im.naturalWidth > 0 && im.naturalHeight > 0) return { nw: im.naturalWidth, nh: im.naturalHeight };
    if (!im.__nxNat) { im.__nxNat = true; im.addEventListener("load", () => { if (selEl() && selEl().id === el.id) renderProps(); }, { once: true }); }
    return null;
  }
  /** 그림 테두리(border {c, w(pt), dash})를 줄 수 있는 요소 - 그림이고 액자 효과가 아니다(액자는 frameColor · frameWidth 가 테두리) */
  function imgBorderable(x) { return x.type === "image" && x.effect !== "frame"; }
  /** 공용 도형 모형에서 바뀐 것만 요소에 되돌려 쓴다 - 손대지 않은 값(그라데이션 채움 · 그림자 객체 · 모서리 토큰)은 그대로 둔다 */
  function fromShape(x, y) {
    const o = toShape(x), same = (a, b) => JSON.stringify(a === undefined ? null : a) === JSON.stringify(b === undefined ? null : b);
    if (isLine(x)) {
      const l = y.line || {};
      if (!same(o.line, y.line)) { if (l.c) x.color = l.c; else delete x.color; if (l.w !== undefined) x.width = NexaShape.lwPx(l.w, x.width); else delete x.width; if (l.dash) x.dash = l.dash; else delete x.dash; }
      for (const k of ["head", "arrowStart", "arrowEnd"]) if (!same(o[k], y[k])) { if (y[k] == null) delete x[k]; else x[k] = typeof y[k] === "object" ? { ...y[k] } : y[k]; }  // 화살촉 · 머리 - 바뀐 것만(head 가 지워지면 슬라이드 기본 = 화살표 end · 선 none 으로 같은 뜻)
      return x;
    }
    if (!same(o.fill, y.fill) && hasFill(x)) { if (y.fill) x.fill = y.fill; else delete x.fill; }
    if (((o.line === null) !== (y.line === null) || !same(o.line, y.line)) && hasStroke(x)) {  // 선 없음(null) ↔ 기본 실선(필드 없음)도 바뀐 것으로
      if (y.line === null) { delete x.stroke; delete x.strokeWidth; delete x.strokeDash; }
      else { const l = y.line || {}; x.stroke = l.c || "#333333"; if (l.w !== undefined) x.strokeWidth = NexaShape.lwPx(l.w, x.strokeWidth); else delete x.strokeWidth; if (l.dash) x.strokeDash = l.dash; else delete x.strokeDash; }
    }
    if (!same(o.rot, y.rot) && ROTATABLE(x)) { if (y.rot) x.rot = y.rot; else delete x.rot; }
    for (const k of ["flipH", "flipV"]) if (!!o[k] !== !!y[k] && ROTATABLE(x)) { if (y[k]) x[k] = true; else delete x[k]; }  // 뒤집기 - 바뀐 것만(고른 요소마다 제자리에서 켜고 끈다)
    if (!same(o.shadow, y.shadow) && hasShadow(x)) { if (y.shadow) x.shadow = typeof y.shadow === "object" ? { ...y.shadow } : true; else delete x.shadow; }  // 공용 apply 가 켜기('있음')로는 값 객체를 덮지 않는다
    if (!same(o.border, y.border) && imgBorderable(x)) { if (y.border) x.border = y.border; else delete x.border; }  // 그림 테두리(bdash · bc · bw · balpha)
    return x;
  }

  // ---------------------------------------------------------------- PPT 렌더 미리보기 · 내보내기
  async function loadPngs() { const id = S.id, r = await api("GET", `/api/render/${id}`); if (id !== S.id) return; S.pngs = r.ok ? r.data.slides : []; }  // 기다리는 사이 덱을 바꿨으면 옛 덱의 목록을 버린다(loadDeck 가 기다리지 않고 부른다)
  function renderPng() {
    if (!S.preview) return;
    const u = S.pngs[S.cur];
    $("#pngWrap").innerHTML = u ? `<img src="${esc(BASE + u)}" alt="">` : `<div class="empty">아직 렌더 없음 - "다시 렌더"</div>`;
    const stale = S.renderAt && S.deck && S.deck.updated && new Date(S.deck.updated).getTime() > S.renderAt;
    $("#pngInfo").textContent = u ? (stale ? "· 렌더 뒤에 편집됨 - 다시 렌더 필요" : "") : "";
    fitStage();
  }
  function togglePreview() { S.preview = !S.preview; document.body.classList.toggle("preview", S.preview); renderPng(); setTimeout(fitStage, 0); }
  async function doRender() {
    const b = $("#renderBtn"); b.disabled = true; b.innerHTML = `<span class="spin"></span> PowerPoint 렌더 중`;
    if (S.dirty) await save();
    const r = await api("POST", `/api/render/${S.id}`);
    b.disabled = false; b.textContent = "다시 렌더";
    if (r.ok) { S.pngs = r.data.slides; S.renderAt = Date.now(); renderPng(); toast("PowerPoint 렌더 완료"); }
    else toast("렌더 실패: " + (r.data && (r.data.error + " " + (r.data.log || "")) || r.status), 5000);
  }
  // 내보내기 - 흐름(진행 표시 · 저장 · 받기 · 알림)은 공용 nexa-export.js, 여기는 슬라이드가 내보낼 수 있는 것(PPTX · 글꼴 포함 · PDF 배치)만
  let EXP = null;
  const exporter = () => EXP || (EXP = NexaExport.create({ button: $("#exportBtn"), link: $("#dl"), api, base: BASE, toast, id: () => S.id, title: () => S.deck && S.deck.title,
    before: async () => { if (S.dirty) await save(); return true; } }));
  const exportName = (suffix) => NexaExport.fileName(S.deck && S.deck.title, S.id, suffix);  // 받는 파일 이름 = 덱 제목 + 꼬리(server.export_name 과 같은 규칙)
  function doExport(embed, install) {
    return exporter().run({
      query: embed ? `?embed=1${install ? "&install=1" : ""}` : "", busy: embed ? "글꼴 넣는 중" : "만드는 중", ext: embed ? "-fonts.pptx" : ".pptx",
      onStatus: (r) => {
        if (!(embed && r.status === 409 && r.data && r.data.needInstall)) return false;  // PowerPoint 는 설치된 글꼴만 넣는다
        const names = r.data.needInstall.map((p) => p.split(/[\\/]/).pop()).join(", ");
        NexaDialog.confirm(`PowerPoint 가 글꼴을 넣으려면 작업 공간 글꼴을 이 PC 에 설치해야 합니다(현재 사용자, 관리자 권한 불필요).\n\n${names}\n\n설치하고 계속할까요?`, { title: "글꼴 설치", ok: "설치하고 계속" }).then((ok) => { if (ok) doExport(true, true); });
        return true;
      },
      done: (d) => (embed ? `글꼴을 넣은 PPTX 를 만들었습니다 - 글꼴 ${(d.typefaces || []).join(", ")} · ${d.sizeKB}KB` : "PPTX 를 만들었습니다 - ⬇ 로 다시 받기 (쓴 글꼴은 out/" + S.id + ".fonts.json 에 기록)"),
    });
  }
  function doExportPdf(layout) {  // layout: 없음 = 슬라이드마다 한 쪽 · notes = 노트 페이지 · h2·h3·h6 = 유인물(쪽당 2·3·6장)
    return exporter().run({ query: `?pdf=1${layout ? `&layout=${layout}` : ""}`, busy: "PDF 만드는 중", ext: ".pdf", fail: "PDF 내보내기 실패",
      done: (d) => `PDF 를 만들었습니다(${d.via === "powerpoint" ? "PowerPoint" : "Chrome"}) - ⬇ 로 다시 받기` });
  }
  function exportMenu(btn) {
    openMenu(btn, [
      { icon: "📄", label: "PPTX 내보내기 (편집 가능한 도형)", act: () => doExport() },
      { icon: "🔤", label: "PPTX 내보내기 - 글꼴 포함 (PowerPoint 필요)", act: () => doExport(true) }, "-",
      { icon: "🧾", label: "PDF 내보내기 (PowerPoint 또는 Chrome)", act: () => doExportPdf() },
      { icon: "📑", label: "유인물 PDF - 쪽당 3장 + 메모 줄", act: () => doExportPdf("h3") },
      { icon: "📑", label: "유인물 PDF - 쪽당 6장", act: () => doExportPdf("h6") },
      { icon: "📝", label: "노트 페이지 PDF - 슬라이드 + 발표자 노트", act: () => doExportPdf("notes") }, "-",
      { icon: "📋", label: "쓴 글꼴 기록 보기 (마지막 내보내기)", act: () => window.open(`${BASE}/out/${S.id}.fonts.json`, "_blank") },
      { icon: "❓", label: "글꼴 받기·설치 안내", act: () => window.open(`${BASE}/studio/fonts.html`, "_blank") },
      { icon: "🖼", label: S.preview ? "PowerPoint 렌더 미리보기 닫기" : "PowerPoint 렌더 미리보기 (나란히)", act: togglePreview },
      { icon: "↻", label: "PowerPoint 로 다시 렌더 (Windows)", act: () => { if (!S.preview) togglePreview(); doRender(); } },
      ...(HUB_WS ? ["-", { icon: "🔗", label: "공유 링크… (보기 전용)", act: () => shareDlg() }] : []),  // 허브 경유로 열었을 때만(토큰 주소는 허브가 낸다)
    ], { right: true });
  }

  // ---------------------------------------------------------------- 속성 패널(전체 속성 - 고급)
  function colorOptions(cur, allowNone) {
    const T = S.tokens; let h = allowNone ? `<option value="">(없음)</option>` : ""; let found = !cur;
    for (const [g, names] of Object.entries(T.groups)) {
      h += `<optgroup label="${esc(g)}">` + names.map((n) => { if (n === cur) found = true; return `<option value="${n}"${n === cur ? " selected" : ""}>${n}  ${Render.color(n)}</option>`; }).join("") + `</optgroup>`;
    }
    if (!found && cur) h += `<option value="${esc(cur)}" selected>${esc(cur)} (직접)</option>`;
    return h;
  }
  /** 여러 요소를 골랐을 때의 '섞임' 판정(DP-P71) - 주 선택과 같은 종류인 요소들(속성 칸이 함께 고치는 대상)의 값이 서로 다른가.
   *  get(x) = 견줄 값(기본값까지 채운 것). 하나만 골랐으면 늘 false. 페이지 표 칸(DP-P68)·시트 범위(DP-P69)와 같은 표시: '섞임' 글자 · 켜짐 없음 · data-mixed */
  const mixPeers = () => { const el = selEl(); return el && isMulti() ? selEls().filter((x) => x.type === el.type) : []; };
  const mixedBy = (get) => { const p = mixPeers(); if (p.length < 2) return false; const a = JSON.stringify(get(p[0])); return p.some((x) => JSON.stringify(get(x)) !== a); };
  const mixedKey = (el, key, dflt) => el === selEl() && mixedBy((x) => (x[key] == null || x[key] === "" ? (dflt === undefined ? "" : dflt) : x[key]));  // 가짜 객체(표 스타일 등)를 넘긴 칸은 판정하지 않는다
  const mixTag = (key) => ` <span class="hint" data-mixed="${key}">섞임</span>`;
  const boldOf = (x) => (x.bold === undefined ? x.type === "pill" : !!x.bold);
  const MIX_OPT = '<option value="__mix" selected disabled hidden>섞임</option>';
  function colorRow(label, key, el, allowNone) {
    const m = mixedKey(el, key), v = m ? "" : el[key] || "", obj = typeof v === "object";  // 객체 = 그라데이션·투명도(요소 JSON 에서 고침) - 고르면 단색으로 바뀜
    return `<div class="row"><label>${label}</label><span class="sw" style="background:${m ? "transparent" : swatch(v)}"></span><select class="colorSel" data-k="${key}" data-kind="color"${m ? ` data-mixed="${key}"` : ""}>${m ? MIX_OPT : ""}${obj ? `<option value="" selected disabled>${esc(fillLabel(v))}</option>` : ""}${colorOptions(obj ? "" : v, allowNone)}</select><button type="button" class="chip sm" data-colorpick="1" title="다른 색 고르기(테마 색 · 표준 색 · 직접 고르기)">색…</button></div>`;
  }
  const num = (label, key, el, step = 1) => { const m = mixedKey(el, key); return `<div class="row"><label>${label}</label><input type="number" step="${step}" data-k="${key}" value="${m || el[key] == null ? "" : el[key]}"${m ? ` placeholder="섞임" data-mixed="${key}"` : ""}></div>`; };
  // 글자 크기 칸 = 공용 크기 칸(NexaFormat.sizeHtml - 서식 줄 · 페이지 · 시트와 같은 모양 · pt). 저장은 px = pt ÷ 0.75 그대로(onPropChange 가 data-pt 칸을 px 로 바꾼다)
  //   빈 값 = 키를 지움(기본 · 자동 - 전의 숫자 칸과 같다) · 섞임이면 빈 값 + data-mixed(고르지 않고 나가면 그대로)
  const szNum = (key, el, first = "기본") => { const m = mixedKey(el, key); return NexaFormat.sizeHtml({ attr: `data-k="${key}" data-pt="1"${m ? ` data-mixed="${key}"` : ""}`, list: SIZE_PT, value: m || el[key] == null ? "" : pxPt(el[key]), first: m ? "섞임" : first, min: 4.5, max: 300, title: "글자 크기(pt) - PowerPoint 와 같은 단위(저장은 px = pt ÷ 0.75)", unit: "pt" }); };
  const szRow = (label, key, el, first) => `<div class="row"><label>${label}</label>${szNum(key, el, first)}</div>`;
  /** 문단 서식 칸(px) - 글 요소 = 앞 · 뒤 간격 · 왼쪽 들여쓰기 · 첫 줄(음수 = 내어쓰기) / 글머리 = 앞 간격 · 왼쪽 들여쓰기(뒤 간격은 항목 간격, 내어쓰기는 글머리 폭) */
  const paraRows = (el, text) => (text ? [["문단 앞 간격", "spaceBefore"], ["문단 뒤 간격", "spaceAfter"], ["왼쪽 들여쓰기", "indentLeft"], ["첫 줄 (음수 = 내어쓰기)", "indentFirst"]]
    : [["문단 앞 간격", "spaceBefore"], ["왼쪽 들여쓰기", "indentLeft"]]).map(([l, k]) => num(l, k, el)).join("");
  function seg(label, key, el, opts, dflt) {
    const v = el[key] || dflt, m = mixedKey(el, key, dflt);
    return `<div class="row"><label>${label}${m ? mixTag(key) : ""}</label><span class="seg" data-k="${key}">${opts.map(([k, t]) => `<button data-v="${k}" class="${k === v && !m ? "on" : ""}">${t}</button>`).join("")}</span></div>`;
  }
  /** 속성 패널의 글꼴 줄 - 서식 막대와 같은 고르기(같은 종류의 고른 요소에 함께) */
  function fontPickRow(el) {
    const mx = el === selEl() && mixedBy(fontPickOf);
    return `<div class="row"><label>글꼴${mx ? mixTag("face") : ""}</label>${fontPickHtml(`data-fontpick="1"`, fontPickOf(el), "글꼴 - 세트의 역할(본문·제목·고정폭) 또는 글꼴 이름", mx)}</div>`;
  }
  function elLabel(e) {
    const t = e.text || (e.items && (typeof e.items[0] === "string" ? e.items[0] : e.items[0] && e.items[0].text)) || e.src || "";
    return `${e.id} · ${TYPE_KO[e.type] || e.type}${t ? " · " + Render.plain(String(t)).slice(0, 28) : ""}`;
  }
  // 글머리 종류 선택지 - 기호 · 번호 매기기(순번 자동) · 없음 (render.js NUM_STYLES 와 같은 이름)
  const MARKER_OPTS = [["●", "●"], ["○", "○"], ["■", "■"], ["□", "□"], ["◆", "◆"], ["▪", "▪"], ["▸", "▸"], ["–", "–"], ["✓", "✓"], ["1.", "1."], ["1)", "1)"], ["(1)", "(1)"], ["a.", "a."], ["A.", "A."], ["I.", "I."], ["i.", "i."], ["I)", "I)"], ["①", "①"], ["가.", "가."], ["none", "없음"]];
  const SUB_MARKER_OPTS = [["–", "–"], ["·", "·"], ["◦", "◦"], ["▪", "▪"], ["▸", "▸"], ["✓", "✓"], ["1.", "1."], ["1)", "1)"], ["a.", "a."], ["a)", "a)"], ["i.", "i."], ["i)", "i)"], ["①", "①"], ["none", "없음"]];
  /** 글자 상자 ↔ 글머리 목록 변환 - 위치·크기·글자색은 그대로. 글자→글머리: 줄마다 항목(앞 공백 = 하위), 글머리→글자: 항목을 줄로(하위는 공백 두 칸) */
  function convertEl(el, to) {
    if (to === "bullets" && el.type === "text") {
      el.type = "bullets"; el.items = textToBullets(el.text || "") ; if (!el.items.length) el.items = ["항목"]; delete el.text;
      el.size = el.size || 20; el.subSize = el.subSize || Math.round(el.size * 0.85); el.lineHeight = el.lineHeight || 1.55;
      ["bold", "align", "valign", "spaceAfter", "indentFirst"].forEach((k) => delete el[k]);  // 글머리는 뒤 간격 = 항목 간격 · 내어쓰기 = 글머리 폭
    } else if (to === "text" && el.type === "bullets") {
      el.type = "text"; el.text = bulletsToText(el.items); el.lineHeight = el.lineHeight || 1.55;
      ["items", "subSize", "gap", "subGap", "dot", "subColor", "marker", "subMarker", "spread", "autoNum", "start"].forEach((k) => delete el[k]);
    }
  }
  const BUL_MAX = 4;  // 글머리 수준 0~4(5단계) - Render.BULLET_LVL 과 같다
  /** 글머리 항목 → 줄 글(하위는 수준마다 앞에 공백 두 칸) */
  function bulletsToText(items) {
    const out = [], walk = (list, lvl) => (list || []).forEach((it) => { const o = it && typeof it === "object"; out.push("  ".repeat(lvl) + (o ? it.text || "" : it)); if (o && it.sub && it.sub.length) walk(it.sub, Math.min(lvl + 1, BUL_MAX)); });
    walk(items, 0);
    return out.join("\n");
  }
  /** 줄 글 → 글머리 항목. 앞 공백(탭 = 두 칸) 한두 칸 = 1단계, 두 칸마다 한 단계(5단계까지) - 바로 위 행보다 한 단계 넘게 깊어지지 않는다.
      하위가 없는 항목은 글자 그대로(전과 같은 모양), 하위가 있으면 {text, sub} */
  function textToBullets(t) {
    const out = [], stack = [];  // stack[k] = k 수준의 마지막 항목을 담은 배열과 그 자리 [목록, 번호]
    for (const line of t.split("\n")) {
      if (!line.trim()) continue;
      const n = /^\s*/.exec(line)[0].replace(/\t/g, "  ").length;
      const lvl = Math.min(n ? Math.max(1, Math.floor(n / 2)) : 0, stack.length, BUL_MAX);
      stack.length = lvl;
      let list = out;
      if (lvl) {
        const [pl, pi] = stack[lvl - 1];
        if (typeof pl[pi] !== "object") pl[pi] = { text: pl[pi], sub: [] };
        list = pl[pi].sub = pl[pi].sub || [];
      }
      list.push(line.trim()); stack.push([list, list.length - 1]);
    }
    return out;
  }
  const CELL_SPLIT = /\s*\|\s*(?![^[]*\]\])/;
  const tableToText = (rows) => (rows || []).map((r) => r.join(" | ")).join("\n");
  const splitCells = (l) => (l.includes("\t") ? l.split("\t").map((x) => x.trim()) : l.split(CELL_SPLIT));  // Excel 에서 붙여 넣은 줄(탭 구분)도 칸으로
  const textToTable = (t) => t.split("\n").filter((l) => l.trim()).map(splitCells);
  const showToText = (sh) => (sh || []).map(([a, b]) => (a === b ? `${a}` : `${a}-${b}`)).join(", ");
  function textToShow(t) { const out = []; for (const p of t.split(/[,\s]+/).filter(Boolean)) { const m = p.match(/^(\d+)(?:-(\d+))?$/); if (m) out.push([+m[1], +(m[2] || m[1])]); } return out; }

  // 요소에 실제로 적용되는 글꼴 - 역할(el.font 또는 유형: code·plan·plan-table 본문 = 고정폭, 표는 el.font·colFont) → 덱 글꼴 세트(fontPreset) 또는 작업 공간 세트의 역할별 글꼴(render.js 와 같은 규칙)
  function fontOf(el) {
    const role = ["code", "plan", "plan-table"].includes(el.type) ? "mono" : Render.fontRole(el.font);
    const set = (S.deck && S.deck.fontPreset && Render.presetFonts(S.deck.fontPreset)) || (S.tokens && S.tokens.fonts) || {};
    const f = set[role] || set.body || {};
    const from = S.deck && S.deck.fontPreset ? `덱 세트 ${S.deck.fontPreset}` : S.fonts && S.fonts.current ? `${S.fonts.source === "workspace" ? "작업 공간" : "템플릿"} 세트 ${S.fonts.current}` : "템플릿 기본";
    const have = (name) => { try { return !name || document.fonts.check(`12px "${name}"`); } catch (e) { return true; } };
    return { role, latin: f.latin || "", ea: f.ea || "", css: f.css || "", from, haveLatin: have(f.latin), haveEa: have(f.ea) };
  }
  function fontInfoHtml(el) {
    const fi = fontOf(el), px = +el.size || (el.type === "code" ? 14 : 20), pt = Math.round(px * 0.75 * 100) / 100;
    const bold = el.bold === undefined ? el.type === "pill" : !!el.bold;
    const miss = [!fi.haveLatin && fi.latin, !fi.haveEa && fi.ea].filter(Boolean);
    const heavy = /\b(bold|black|heavy|extrabold|semibold)\b/i.test(fi.latin + " " + fi.ea) ? " · 세트의 이 역할 글꼴 자체가 굵은 서체(굵게 토글과 별개)" : "";
    // 표: 열별 글꼴(colFont)이 있으면 열마다 역할을 보인다(머리 행은 항상 본문)
    const cols = el.type === "table" && Array.isArray(el.colFont) && el.colFont.some(Boolean)
      ? `<br>열별(colFont) · ${el.colFont.map((f, j) => `${j + 1} ${ROLE[Render.fontRole(f || el.font)]}`).join(" · ")} · 머리 행 본문` : "";
    const face = el.type === "table-obj" ? Render.fontFace((el.style || {}).face) || Render.fontFace(el.face) : ["code", "plan", "plan-table"].includes(el.type) ? "" : Render.fontFace(el.face);
    if (face) {
      let have = true; try { have = document.fonts.check(`12px "${face}"`); } catch (e) { have = true; }
      return `<div class="finfo" title="이 요소에 실제로 적용되는 글꼴 - 역할·세트·크기">적용 글꼴 · 글꼴 이름 · <b>${esc(face)}</b> · ${px}px = ${pt}pt${bold ? " · 굵게" : ""}<br>PPTX 는 이 이름 그대로(영문 · 한글 · 기타 모두)${have ? "" : `<br><span style="color:var(--warn)">이 브라우저에 없음: ${esc(face)} - 대체 글꼴로 보이는 중(PPTX 는 받는 PC 의 글꼴)</span>`}</div>`;
    }
    return `<div class="finfo" title="이 요소에 실제로 적용되는 글꼴 - 역할·세트·크기">적용 글꼴 · ${ROLE[fi.role] || fi.role} · <b>${esc(fi.latin || "?")}</b>${fi.ea && fi.ea !== fi.latin ? ` + ${esc(fi.ea)}(한글)` : ""} · ${px}px = ${pt}pt${bold ? " · 굵게" : ""}${heavy}<br>${esc(fi.from)}${fi.css ? ` · CSS ${esc(fi.css)}` : ""}${cols}${miss.length ? `<br><span style="color:var(--warn)">이 브라우저에 없음: ${esc(miss.join(", "))} - 대체 글꼴로 보이는 중(PPTX 는 받는 PC 의 글꼴)</span>` : ""}</div>`;
  }
  /** 글꼴 세트 선택 줄 - 선택 상자는 세트 이름만(폭 안에서 말줄임), 그 아래 보조 글줄에 고른 세트의 글꼴 구성을 줄바꿈으로 전부 보인다(Material "supporting text" 꼴). 목록(펼침)은 브라우저가 내용 폭대로 그린다.
      cur = 고른 세트 이름(빈 값 = 기본), dflt = 기본일 때 실제로 쓰이는 세트 이름 */
  function fontSetRow(label, attr, cur, dfltLabel, dflt, scope) {
    const presets = (S.fonts && S.fonts.presets) || [];
    const eff = presets.find((p) => p.name === (cur || dflt));
    const sub = eff ? `${cur ? "" : `${esc(eff.name)} · `}${esc(eff.label)}` : (cur ? esc(cur) : "기본 글꼴");
    return `<div class="row"><label>${label}</label><select class="ell" ${attr} title="${esc(scope)} - ${esc(eff ? `${eff.name}: ${eff.label}` : "기본")}"><option value="">${dfltLabel}</option>${presets.map((p) => `<option value="${esc(p.name)}"${cur === p.name ? " selected" : ""}>${esc(p.name)} · ${esc(p.label)}</option>`).join("")}</select></div>
      <div class="sub" title="${esc(scope)}">${sub}</div>`;
  }
  /** 슬라이드 배경 칸 - 종류(단색 · 그라데이션 · 그림) + 종류별 칸(render.bgSpec 과 같은 뜻).
   *  단색 = 토큰 · #hex 글자(전과 같은 값) · 그라데이션 = {gradient: {angle, stops: [색, 색]}}(정지점이 셋 이상이면 첫 · 끝만 고친다) · 그림 = {image: assetRoot 기준 경로}(채우기 cover) */
  function slideBgRows(s) {
    const v = s.bg, b = Render.bgSpec(v), kind = b.kind === "image" || b.kind === "gradient" ? b.kind : "solid";
    const pick = `<button type="button" class="chip sm" data-colorpick="1" title="다른 색 고르기(테마 색 · 표준 색 · 직접 고르기)">색…</button>`;
    let h = `<div class="row"><label>배경</label><span class="seg">${[["solid", "단색"], ["gradient", "그라데이션"], ["image", "그림"]].map(([k, l]) => `<button type="button" data-bgkind="${k}" class="${kind === k ? "on" : ""}">${l}</button>`).join("")}</span></div>`;
    if (kind === "solid") h += `<div class="row"><label>색</label><select class="colorSel" data-slide="bg">${colorOptions(typeof v === "string" && v ? v : v && typeof v.color === "string" ? v.color : "surface")}</select>${pick}</div>`;
    if (kind === "gradient") {
      const [c0, c1] = bgStops(v), ang = parseFloat(v.gradient.angle) || 0;
      h += `<div class="row"><label>시작 색</label><select class="colorSel" data-slide="bgG0">${colorOptions(c0)}</select>${pick}</div>`
        + `<div class="row"><label>끝 색</label><select class="colorSel" data-slide="bgG1">${colorOptions(c1)}</select>${pick}</div>`
        + `<div class="row"><label>각도</label><input type="number" step="15" data-slide="bgAng" value="${ang}" title="0 = 왼쪽 → 오른쪽 · 90 = 위 → 아래(시계 방향 - PowerPoint 와 같다)"></div>`;
    }
    if (kind === "image") h += `<div class="row"><label>그림</label><input type="text" data-slide="bgImg" value="${esc(b.src)}" placeholder="assets/images/…" title="작업 공간(assetRoot) 기준 경로 - 슬라이드를 채우게 잘라 맞춘다(cover)"><button type="button" class="chip sm" data-bgimg="1" title="새 그림 파일을 올려 배경으로">그림 고르기…</button></div>`;
    return h;
  }
  /** 배경 그라데이션의 첫 · 끝 색(토큰 · #hex 글자) - 없으면 surface → primary */
  function bgStops(v) {
    const raw = ((v && v.gradient && v.gradient.stops) || []).map((x) => (typeof x === "string" ? x : Array.isArray(x) ? x[1] : "")).filter((x) => typeof x === "string" && x);
    return [raw[0] || "surface", raw.length > 1 ? raw[raw.length - 1] : "primary"];
  }
  /** 배경 그림 고르기 - 그림 파일을 올려(POST /api/image, 그림 요소와 같은 길) 이 장의 배경으로 */
  function slideBgImage() {
    const f = $("#imgFile"), sid = slide() && slide().id; if (!f || !sid) return;
    f.onchange = async () => {
      const file = [...f.files].find((x) => /^image\//.test(x.type || "")); f.value = ""; if (!file) return;
      const dataUrl = await new Promise((res) => { const rd = new FileReader(); rd.onload = () => res(String(rd.result)); rd.readAsDataURL(file); });
      const r = await api("POST", "/api/image", { name: file.name, type: file.type, data: dataUrl.split(",")[1] || "" });
      if (!r.ok) { toast("그림을 올리지 못했습니다: " + ((r.data && r.data.error) || r.status), 5000); return; }
      const s = S.deck.slides.find((x) => x.id === sid); if (!s) return;
      snapshot(); s.bg = { image: r.data.src }; afterChange();
      if (/\.svg$/i.test(r.data.src)) toast("SVG 그림은 PPTX 배경으로 넣지 못합니다(PPTX 는 밑색만) - PNG · JPG 를 쓰세요", 5000);
    };
    f.click();
  }
  function renderProps() {
    const P = $("#tab-props"), s = slide();
    if (!s) { P.innerHTML = ""; return; }
    const el = selEl();
    const list = `<div class="sec"><h3>요소 (${s.elements.length}) - 가려진 요소도 여기서 선택</h3><div class="ellist">${s.elements.map((e) => `<div data-sel="${esc(e.id)}" class="${selIds().includes(e.id) ? "on" : ""}" title="클릭 = 선택 · Ctrl+클릭 = 더하거나 빼기 · Shift+클릭 = 범위 선택">${esc(elLabel(e))}${e.locked ? " 🔒" : ""}</div>`).join("")}</div></div>`;
    if (!el) {
      P.innerHTML = `<div class="sec"><h3>슬라이드 ${S.cur + 1} · ${esc(s.id)} · 레이아웃 ${esc(s.layout || "-")}</h3>
        ${slideBgRows(s)}
        ${fontSetRow("이 장 글꼴", 'data-slide="fontPreset"', s.fontPreset, `(덱 기본${S.deck.fontPreset ? ` - ${esc(S.deck.fontPreset)}` : ""})`, S.deck.fontPreset || (S.fonts && S.fonts.current), "이 슬라이드만")}
        ${fontSetRow("덱 글꼴", 'data-deckfont="1"', S.deck.fontPreset, `(작업 공간 - ${esc((S.fonts && S.fonts.current) || "기본")})`, S.fonts && S.fonts.current, "덱 전체")}
        <div class="row"><label title="PPTX 구분(섹션)">섹션</label><input type="text" data-slide="section" value="${esc(s.section || "")}" placeholder="${s.layout === "chapter" ? "장 표지 - 제목으로 자동" : "(없음)"}" title="PPTX 구분(섹션) 이름 - 이 슬라이드부터 새 구분이 시작된다. 장 표지(chapter) 레이아웃은 비워도 제목으로 자동"></div>
        <div class="row"><label class="switch" title="발표·인쇄·PDF 에서 건너뛰고 PPTX 에서는 숨김 슬라이드가 된다"><input type="checkbox" data-slide="hidden" ${s.hidden ? "checked" : ""}><span class="track"></span>숨김 슬라이드</label></div>
        <div class="hint">요소를 누르면 위 서식 줄과 여기서 고칠 수 있다. 색은 토큰 이름으로 고른다(색의 의미 유지).</div></div>${list}`;
      return;
    }
    let h = `<div class="sec"><div class="elhead"><span class="ty">${esc(TYPE_KO[el.type] || el.type)}</span><span class="id">${esc(el.id)}</span>${NexaShape.lockBtn(!!el.locked)}</div>`;  // 잠금 = 공용 자물쇠 단추(0.26.58 - 세 편집기 같은 자리 · 꼴 · 전의 스위치 data-k="locked" 대신)
    if (isMulti()) { const n = selIds().length, same = selEls().filter((x) => x.type === el.type).length;
      h += `<div class="hint multi-hint"><b>${n}개 선택</b> - 아래 값은 주 선택(${esc(el.id)}) 기준(같은 종류끼리 값이 다른 칸은 '섞임'). 고치면 같은 종류 ${same}개에 함께 적용(위치·크기는 선이 아닌 모든 요소, 잠금은 전체, 글자 내용은 주 선택만).</div>`; }
    // 위치·크기의 '섞임' - 이 칸이 함께 고치는 대상끼리(x y w h = 선이 아닌 모든 고른 요소 · 선의 x1… = 같은 종류) 값이 다르면 빈 칸(placeholder 섞임 - 빈 값은 저장하지 않는다)
    const geoPeers = isMulti() ? selEls().filter((x) => (isLine(el) ? x.type === el.type : !isLine(x))) : [], geoMix = (k) => geoPeers.length > 1 && geoPeers.some((x) => x[k] !== geoPeers[0][k]);
    const grid = (keys) => `<div class="xywh">${keys.map((k) => `<div class="f"><label>${k}</label><input type="number" data-k="${k}" value="${geoMix(k) ? "" : el[k]}"${geoMix(k) ? ` placeholder="섞임" data-mixed="${k}"` : ""} title="${k} (px)"></div>`).join("")}</div>`;
    // 칸 차례(세 편집기 같은 기준 - 0.26.56): 머리 → 위치 → 크기 묶음(공용 NexaShape.sizeRows · 가로 🔗 세로 · 그림은 배율 · 원본 크기) → 순서(공용 그림 단추 NexaShape.orderRow) → 회전 · 뒤집기 → 모양 → 그림 → 그림자 → 대체 텍스트 → 슬라이드 고유
    const zSel = selEls().filter((x) => !x.locked), zCan = zSel.some((x) => x.z != null) ? {} : NexaShape.orderCan(s.elements.map((x) => zSel.includes(x)));  // zorder 와 같은 대상(잠긴 요소는 뺀다) · 바뀌는 것이 없으면 끔
    const szKind = el.type === "image" ? "image" : el.type === "chart" ? "chart" : TEXTY.has(el.type) ? "text" : "shape";
    const szRows = isLine(el) ? "" : NexaShape.sizeRows({ w: el.w, h: el.h, crop: el.crop }, { unit: "px", ed: "slide", kind: szKind, attr: (k) => (k === "w" || k === "h" ? `data-k="${k}"` : `data-nxs="${k}"`),
      mixed: ["w", "h"].filter(geoMix), picture: el.type === "image" && !isMulti(), nat: el.type === "image" ? imageNat(el) : null });
    const alRow = NexaShape.alignRow({ ...slideAlign(), attr: (k) => `data-alg="${k}"` });  // 맞춤 6 + 간격 같게 2 = 공용 줄(0.26.57 · 하나 = 슬라이드 기준 · 둘 이상 = 묶음 기준 · data-alg 선택자 그대로 · 실행 = alignDo)
    h += `<h3>위치·크기 <span class="hint">px · 슬라이드 1280×720</span></h3>${grid(isLine(el) ? ["x1", "y1", "x2", "y2"] : ["x", "y"])}
      <div class="pp" style="margin-top:6px">${szRows}${NexaShape.orderRow({ attr: (how) => `data-z="${how}"`, can: zCan })}${alRow}</div>
      ${!isLine(el) && !["table", "plan-table", "table-obj", "bullets", "code", "plan"].includes(el.type) ? `<div class="row" style="margin-top:6px"><label>회전(°)</label>${NexaShape.rotRow(el, { bare: true, rot: 'data-k="rot"', flip: (k) => `data-flip="${k}"`, mixed: ((p) => p.length > 1 && p.some((x) => (+x.rot || 0) !== (+p[0].rot || 0)))(editEls(TURNABLE)), disabled: !selEls().some(TURNABLE), title: "시계 방향, 중심 기준 - PPT 와 같다" })}</div>` : ""}</div>`;  // 회전 · 뒤집기 한 줄 = 공용(NexaShape.rotRow - 세 편집기 같은 꼴 · 선택자 data-k="rot" · data-flip 그대로)
    if (TEXTY.has(el.type)) {
      h += `${el.type === "text" ? `<div class="row" style="margin:0 0 6px"><button class="chip sm" data-conv="bullets" title="줄마다 항목인 글머리 목록으로 바꿉니다(앞에 공백 두 칸 = 하위 항목, 글 앞의 번호·기호는 자동 감지)">≡ 글머리 목록으로 바꾸기</button></div>` : ""}<div class="sec"><h3>글자 <span class="hint" style="cursor:help" title="인라인 표기(겹쳐 쓸 수 있다): **굵게** · ==강조== · [[토큰|색]] · __밑줄__ · *기울임* · ~~취소~~ · ^{위}_{아래} · [[bg:토큰|형광]] · [[link:url|글]]·[[link:#3|글]] · {page}">**굵게** · ==강조== · [[토큰|색]] … ⓘ</span></h3><textarea data-k="text" style="min-height:70px;font-family:var(--font);font-size:13px">${esc(el.text || "")}</textarea>
        <div class="row"><label>크기</label>${szNum("size", el)}${mixedBy(boldOf) ? mixTag("bold") : ""}<span class="seg" data-k="bold" style="margin-left:auto"><button data-v="0" class="${boldOf(el) || mixedBy(boldOf) ? "" : "on"}">보통</button><button data-v="1" class="${boldOf(el) && !mixedBy(boldOf) ? "on" : ""}" style="font-weight:700">굵게</button></span></div>
        ${seg("정렬", "align", el, [["left", "⇤ 왼쪽"], ["center", "↔ 가운데"], ["right", "⇥ 오른쪽"], ["justify", "☰ 양쪽"]], el.type === "pill" || el.type === "ellipse" ? "center" : "left")}
        ${seg("세로", "valign", el, [["top", "⤒ 위"], ["middle", "↕ 가운데"], ["bottom", "⤓ 아래"]], el.type === "text" ? "top" : "middle")}
        ${num("줄 높이", "lineHeight", el, 0.05)}${paraRows(el, true)}${colorRow("글자색", "color", el)}
        ${fontPickRow(el)}${fontInfoHtml(el)}</div>`;
    }
    if (el.type === "shape") h += `<div class="sec"><h3>도형</h3><div class="row"><label>모양</label><select data-k="shape">${SHAPE_PRESETS().map(([k, ko]) => `<option value="${k}"${el.shape === k ? " selected" : ""}>${ko}</option>`).join("")}</select></div><div class="hint">PowerPoint 기본 도형(기본 조정값). 글은 도형의 글 영역에 가운데.</div></div>`;
    if (["rect", "ellipse", "pill", "text", "plan", "shape"].includes(el.type)) {
      // 채움 · 선 · 그림자는 공용 칸(NexaShape.rows - 페이지·시트의 도형 속성과 같은 이름 · 순서 · 컨트롤). 모서리(토큰) · 효과는 슬라이드 고유라 사이·뒤에 둔다. 회전은 위치·크기 절에(뒤집기와 함께)
      const sh = toShape(el), nsNo = ["rot", "radius", ...(hasStroke(el) ? [] : ["line"])];  // 선(테두리) 투명도 칸도 보인다(페이지 · 시트와 같다 - 테두리 색이 테마 색 이름이면 공용 칸이 스스로 숨긴다 · 색 창의 투명도 줄로 고른다)
      // 여러 개의 '섞임' - 공용 모형으로 옮긴 값끼리 견준다(잠긴 요소는 공용 칸이 고치지 않으니 뺀다 · 주 선택이 잠겼으면 판정 없음)
      const nsMixed = el.locked ? [] : NexaShape.mixedOf(mixPeers().filter((x) => !x.locked).map(toShape));  // 공용 판정(페이지 · 시트와 같은 것)
      h += `<div class="sec"><h3>면·테두리</h3><div class="pp" data-nsp="1">${NexaShape.rows(sh, { unit: "px", lw0: 0.75, no: [...nsNo, "shadow", "effect"], mixed: nsMixed })}
        ${el.type !== "ellipse" && el.type !== "pill" && el.type !== "shape" ? `<label>모서리</label><select data-k="radius"${mixedKey(el, "radius") ? ' data-mixed="radius"' : ""}>${mixedKey(el, "radius") ? MIX_OPT : ""}${["", "r-s", "r-m", "r-l", "r-full"].map((r) => `<option value="${r}"${(el.radius || "") === r && !mixedKey(el, "radius") ? " selected" : ""}>${r || "없음"}</option>`).join("")}${typeof el.radius === "number" && !mixedKey(el, "radius") ? `<option selected value="${el.radius}">${el.radius}px</option>` : ""}</select>` : ""}
        ${NexaShape.rows(sh, { unit: "px", only: ["shadow"], mixed: nsMixed })}</div>
        ${el.type !== "plan" ? `${NexaShape.effectRow(el, { kind: "shape", attr: "k" })}${el.effect === "glow" ? colorRow("빛 색", "effectColor", el, true) : ""}` : ""}</div>`;  // 도형 효과 = 공용 그림 단추(effectRow · 0.26.63 - 페이지 · 시트와 같은 칸 · .seg[data-k=effect] · [data-k=effectLevel] 그대로)
    }
    if (el.type === "chart") h += `<div class="sec"><h3>차트 <span class="hint">PPTX 는 PowerPoint 차트(편집 가능)</span></h3>
        ${seg("종류", "chart", el, CHART_KINDS.map(([k, , l]) => [k, l]), "column")}
        <div class="row"><label>제목</label><input type="text" data-k="title" value="${esc(el.title || "")}" placeholder="(없음)"></div>
        <h3 style="margin-top:8px">데이터 - 첫 줄 = 범주 | 계열 이름…, 다음 줄 = 범주 | 값… <button class="chip sm" data-act="charttbl" style="margin-left:auto" title="표 격자에서 셀을 고쳐 쓴다(행·열 추가, Excel 붙여넣기)">▦ 표로 편집</button></h3><textarea data-chart="1" style="min-height:120px;font-family:Consolas,monospace;font-size:13px" title="Excel 에서 복사한 탭 구분 줄도 됩니다">${esc(chartToText(el))}</textarea>
        ${seg("범례", "legend", { legend: el.legend || (((el.series || []).length > 1 || el.chart === "pie" || el.chart === "doughnut") ? "bottom" : "none") }, [["none", "없음"], ["bottom", "아래"], ["right", "오른쪽"]], "none")}
        ${seg("값 표시", "labels", { labels: el.labels ? "on" : "off" }, [["off", "끔"], ["on", "켬"]], "off")}${seg("눈금선", "grid", { grid: el.grid === false ? "off" : "on" }, [["on", "켬"], ["off", "끔"]], "on")}
        ${szRow("글자 크기", "size", el)}${el.chart === "pie" || el.chart === "doughnut" ? "" : `${num("축 최댓값", "axisMax", el)}
        <div class="row"><label>값축 제목</label><input type="text" data-k="axisTitle" value="${esc(el.axisTitle || "")}" placeholder="(없음) 예: 억 원"></div>
        <div class="row"><label>범주 제목</label><input type="text" data-k="catTitle" value="${esc(el.catTitle || "")}" placeholder="(없음) 예: 분기"></div>
        <div class="row"><label>숫자 형식</label><input type="text" data-k="numFmt" value="${esc(el.numFmt || "")}" placeholder="#,##0 · 0.0 · 0% · #,##0&quot;억&quot;" title="눈금·값 표시의 숫자 형식(Excel 식) - PPTX 는 같은 형식 코드. 100% 누적은 비우면 0%"></div>`}
        ${el.chart === "combo" ? `<div class="row"><label>선 계열</label><input type="text" data-k="lineSeries" value="${esc(Array.isArray(el.lineSeries) ? el.lineSeries.join(", ") : el.lineSeries == null ? "" : el.lineSeries)}" placeholder="계열 이름 또는 번호(0부터), 쉼표로 - 비우면 마지막 계열" title="선으로 그릴 계열 - 나머지는 막대"></div>
        ${seg("보조 축", "secondaryAxis", { secondaryAxis: el.secondaryAxis ? "on" : "off" }, [["off", "없음"], ["on", "선은 오른쪽 축"]], "off")}
        ${el.secondaryAxis ? `<div class="row"><label>보조 제목</label><input type="text" data-k="axisTitle2" value="${esc(el.axisTitle2 || "")}" placeholder="(없음)"></div><div class="row"><label>보조 형식</label><input type="text" data-k="numFmt2" value="${esc(el.numFmt2 || "")}" placeholder="0% · #,##0"></div>${num("보조 축 최댓값", "axisMax2", el)}` : ""}` : ""}
        <div class="pp" style="margin-top:6px">${chartSerRow(el)}</div>
        <div class="hint">빈 값·글자는 없는 값. 데이터는 종류가 바뀌어도 그대로.</div></div>`;
    if (el.type === "icon") h += `<div class="sec"><h3>아이콘</h3><div class="row"><label>종류</label><select data-k="icon">${Render.iconNames().map(([k, ko]) => `<option value="${k}"${el.icon === k ? " selected" : ""}>${ko}</option>`).join("")}</select></div>${colorRow("아이콘 색", "fill", el)}${colorRow("대비 색", "color", el)}<div class="hint">정사각형으로 그려진다(짧은 변 기준). PPTX 는 자유형 도형이라 PowerPoint 에서 색·크기를 고칠 수 있다.</div></div>`;
    if (el.type === "group") h += `<div class="sec"><h3>묶음 (${(el.children || []).length}개)</h3><div class="row"><button class="chip sm" data-act="ungroup" title="자식을 낱개로 되돌립니다 (Ctrl+Shift+G)">묶음 풀기</button><span class="hint" style="margin:0">${(el.children || []).map((c) => TYPE_KO[c.type] || c.type).join(" · ")}</span></div><div class="hint">자식은 묶음 상자 기준 좌표. 크기를 바꾸면 자식 위치·크기가 비율로 따라간다. 두 번 클릭 편집은 풀어서.</div></div>`;
    // 그림 - 모양(테두리) → 그림(효과 · 자르기 · 투명도) → 그림자 → 대체 텍스트 → 톤(슬라이드 고유). 자르기 · 투명도 · 대체 텍스트는 공용 칸(NexaShape.imageRows - 페이지 · 시트와 같은 이름표 · 같은 값 · 어댑터 toImgModel)
    if (el.type === "image") { const im = toImgModel(el); h += `<div class="sec"><h3>그림</h3><div class="row"><label>경로</label><input type="text" data-k="src" value="${esc(el.src)}"></div>
        ${imgBorderable(el) ? `<div class="pp" data-nsp="1">${NexaShape.rows(im, { kind: "image", only: ["border"] })}</div>` : ""}
        ${NexaShape.effectRow(el, { kind: "image", attr: "k" })}${el.effect === "glow" ? colorRow("빛 색", "effectColor", el, true) : ""}${el.effect === "frame" ? `${colorRow("액자 색", "frameColor", el, true)}<div class="row"><label>액자 굵기(pt)</label><input type="number" min="0.75" max="30" step="0.25" data-k="frameWidth" data-lwpt="1" value="${el.frameWidth == null ? "" : NexaShape.lwPt(el.frameWidth)}" placeholder="수준 기본" title="액자 두께(pt) - 비우면 수준(약 2.25·중 4.5·강 7.5)" style="width:70px"></div>` : ""}
        <div class="pp" data-nsp="1">${NexaShape.rows(im, { kind: "image", only: ["crop", "opacity"] })}${NexaShape.rows(im, { kind: "image", only: ["shadow"] })}${NexaShape.rows(im, { kind: "image", only: ["alt"] }).replace('placeholder="그림 설명(대체 텍스트)"', 'placeholder="그림을 설명하는 한 문장(접근성 · PPTX 대체 텍스트)"')}</div>
        ${NexaShape.toneRow(el, { attr: "k", mixed: !!mixedKey(el, "tone", ""), mixTag: mixedKey(el, "tone", "") ? mixTag("tone") : "" })}
        <div class="row"><button class="chip sm" data-imgpick="1" title="새 그림 파일을 올려 이 자리에 바꿔 넣습니다(폭 유지, 높이는 비율로)">그림 바꾸기</button>${el.mermaid != null ? `<button class="chip sm" data-mermaid="1" title="mermaid 코드를 고쳐 다시 그립니다(폭 유지)">다이어그램 코드 수정</button>` : ""}<span class="hint" style="margin:0">assetRoot 기준 경로 · 모서리 핸들은 비율 유지</span></div></div>`; }
    // 선·화살표 - 선 종류 · 선 색 · 굵기는 공용 칸(페이지·시트의 선과 같은 이름 · 순서 · 컨트롤). 머리는 슬라이드 고유 칸(선에도 있다)이라 뒤에 - 공용 머리 칸(head)은 no 로 뺀다
    if (isLine(el)) h += `<div class="sec"><h3>선</h3><div class="pp" data-nsp="1">${NexaShape.rows(toShape(el), { unit: "px", lw0: 1.5, no: ["head", "arrow", ...(/^#[0-9a-f]{6}([0-9a-f]{2})?$/i.test(el.color || "") ? [] : ["lalpha"])] })}</div>
        ${seg("머리", "head", el, [["none", "없음"], ["end", "끝"], ["start", "시작"], ["both", "양쪽"]], el.type === "arrow" ? "end" : "none")}<div class="pp" data-nsp="1">${NexaShape.rows(toShape(el), { only: ["arrow"] })}</div>${el.type === "curve" ? "" : lineMoreRows(el)}</div>`;  // 화살촉 = 공용 칸(arrowRow · 0.26.62 - 머리 칸 바로 아래)
    if (el.type === "code") { const lk = Render.langOf(el), ln = el.lineNo !== false; h += `<div class="sec"><h3>코드</h3>${fontInfoHtml(el)}<textarea data-k="text" style="min-height:160px">${esc(el.text || "")}</textarea>
        <div class="row"><label>언어</label><label class="switch" style="margin:0 8px 0 0" title="캔버스 코드 블록 오른쪽 위 언어 이름표 표시 여부(편집 화면에만, 모든 코드 블록 공통)"><input type="checkbox" data-langtag="1"${LS.get("langTag", "1") === "1" ? " checked" : ""}><span class="track"></span></label>
          <input type="search" list="langList" data-lang="1" value="${el.lang ? esc(langLabel(lk)) : ""}" placeholder="언어 찾기 - 예: bash, c#, json, rust" title="입력하면 목록이 좁혀집니다 - 이름·별칭(sh, cs, js, py …)으로 찾기" style="flex:1;min-width:0"></div>
        <datalist id="langList">${langOptions()}</datalist>
        <div class="row"><label>줄 번호</label><label class="switch" style="margin-left:0" title="코드 왼쪽 줄 번호 열 - 끄면 화면·PPTX 모두 번호 없이"><input type="checkbox" data-linenosw="1"${ln ? " checked" : ""}><span class="track"></span></label>
          <button class="chip sm" data-copy="code" title="코드 글자를 클립보드에 복사(줄 번호·색 없이)" style="margin-left:auto">📋 복사</button></div>
        ${szRow("크기", "size", el)}${num("줄 높이", "lineHeight", el, 0.05)}${num("시작 번호", "start", el)}
        <div class="row"><label>강조 줄</label><input type="text" data-list="focus" value="${esc((el.focus || []).join(", "))}" placeholder="예: 1, 9"></div>
        <div class="row"><label>발췌</label><input type="text" data-list="show" value="${esc(showToText(el.show))}" placeholder="예: 2, 13-24 (비우면 전체)"></div>
        <div class="row"><button class="chip sm" data-fit="code">높이를 줄 수에 맞추기</button><span class="hint">표시 ${Render.codeLines(el).length}줄 (15~18줄 이내 권장)</span></div></div>`; }
    if (el.type === "plan") h += `<div class="sec"><h3>실행계획 원문 - [[값]] = 경고 강조, [[ok:값]] = 개선 강조 (폭 불변)</h3><textarea data-k="text" style="min-height:180px">${esc(el.text || "")}</textarea>
        ${szRow("크기", "size", el)}${num("줄 높이", "lineHeight", el, 0.05)}${fontInfoHtml(el)}</div>`;
    if (el.type === "bullets") h += `<div class="sec"><h3>글머리 - 줄마다 항목, 앞에 공백 두 칸 = 하위 항목(두 칸마다 한 단계 · 5단계까지)</h3><textarea data-bul="1" style="min-height:140px;font-family:var(--font);font-size:13px">${esc(bulletsToText(el.items))}</textarea>
        ${szRow("크기", "size", el)}${szRow("하위 크기", "subSize", el, "자동")}${num("줄 높이", "lineHeight", el, 0.05)}${num("항목 간격", "gap", el)}${paraRows(el, false)}
        ${colorRow("점 색", "dot", el)}${colorRow("글자색", "color", el)}${colorRow("하위 글자색", "subColor", el)}
        ${fontPickRow(el)}${fontInfoHtml(el)}</div>
        <details class="sec fold" data-fold="bul-marker"${LS.get("fold-bul-marker", "0") === "1" ? " open" : ""}><summary><h3 style="display:inline-flex;margin:0">글머리 종류 <span class="hint" title="항목 글 앞에 직접 적은 번호·기호(1. · a) · ① · - · • …)가 있으면 그것이 먼저 쓰인다">글 앞의 번호·기호가 우선</span></h3></summary>
        ${seg("항목", "marker", el, MARKER_OPTS, "●")}${seg("하위 항목", "subMarker", el, SUB_MARKER_OPTS, "–")}${num("시작 번호", "start", el)}
        ${seg("글 앞 번호·기호 감지", "autoNum", { autoNum: el.autoNum === false ? "off" : "on" }, [["on", "켬"], ["off", "끔"]], "on")}
        <div class="row"><button class="chip sm" data-conv="text" title="항목을 줄로 펼친 글자 상자로 바꿉니다(하위 항목은 앞에 공백 두 칸)">글자 상자로 바꾸기</button></div></details>`;
    if (isTbl(el) && S.cell && S.cell.id === el.id) {  // 고른 셀
      const n = S.cell.set.size, a = S.cell.anchor;
      h += `<div class="sec"><h3>셀 ${n}개 <span class="hint">주 셀 (${a[0] + 1},${a[1] + 1}) · 서식 줄에서 채움·색·굵게·정렬·테두리·병합·행/열</span></h3>
        <div class="hint">클릭 = 셀 · 끌기/Shift = 범위 · Ctrl = 더하기 · 두 번 클릭 = 셀 글 편집 · Tab = 다음 셀 · Delete = 비우기 · Esc = 셀 선택 해제. 표 이동은 바깥 점선 띠·✥ 손잡이·Alt+끌기, 위·왼쪽 띠는 열·행 선택, 경계를 끌면 폭·높이. 렌더 표에 글자 서식을 넣으면 표 객체로 바뀝니다.</div></div>`;
    }
    if (el.type === "table-obj") {
      const st = el.style || {}, [nr, nc] = tblDims(el);
      h += `<div class="sec"><h3>표 객체 - 줄 = 행, 칸은 " | " (셀 서식은 남음)</h3><textarea data-tbl="1" style="min-height:140px">${esc(objRowsText(el))}</textarea>
        <div class="row"><label>행·열</label><button class="chip sm" data-tblop="row+" title="맨 아래에 행 추가">＋행</button><button class="chip sm" data-tblop="row-" title="맨 아래 행 지우기">－행</button><button class="chip sm" data-tblop="col+" title="맨 오른쪽에 열 추가">＋열</button><button class="chip sm" data-tblop="col-" title="맨 오른쪽 열 지우기">－열</button><span class="hint" style="margin:0">${nr}×${nc}</span></div>
        <div class="row"><label>열 비율</label><input type="text" data-objcols="1" value="${esc((el.cols || []).map((c) => (c && typeof c === "object" ? c.w == null ? 1 : c.w : c)).join(", "))}" placeholder="예: 2, 1, 1"></div>
        ${szRow("크기", "style.size", { "style.size": st.size })}${fontPickRow(el)}${colorRow("머리 면", "style.headFill", { "style.headFill": st.headFill })}${colorRow("머리 글자", "style.headColor", { "style.headColor": st.headColor })}${colorRow("선 색", "style.rule", { "style.rule": st.rule })}
        ${seg("격자", "style.gridLines", { "style.gridLines": st.gridLines ? "on" : "off" }, [["off", "가로선만"], ["on", "모든 칸"]], "off")}${seg("머리 행", "style.header", { "style.header": st.header === false ? "off" : "on" }, [["on", "있음"], ["off", "없음"]], "on")}${seg("줄무늬", "style.banding", { "style.banding": st.banding ? "on" : "off" }, [["off", "없음"], ["on", "한 줄 걸러"]], "off")}
        <div class="row"><label>행 높이</label><button class="chip sm" data-act="tfit" title="글 양에 맞춰 행 높이를 다시 나눈다(표 높이도 바뀜)">↕ 글에 맞춤</button><span class="hint" style="margin:0">열·행 경계를 끌어 폭·높이 조절</span></div>
        <div class="row"><button class="chip sm" data-act="totable" title="렌더 표로 - 셀·행 단위 글자 서식은 버린다">⇄ 렌더 표로 변환</button><span class="hint" style="margin:0">표 안을 눌러 셀을 고르면 셀 서식을 넣을 수 있다</span></div></div>`;
    }
    if (el.type === "table") h += `<div class="sec"><h3>표 - 줄 = 행, 칸은 " | " 로 구분 (첫 행 = 머리)</h3>${fontInfoHtml(el)}<textarea data-tbl="1" style="min-height:140px">${esc(tableToText(el.rows))}</textarea>
        <div class="row"><button class="chip sm" data-act="toobj" title="표 객체로 - 셀마다 서식(색·굵게·크기·세로·여백·테두리)을 가질 수 있고 글·채움·병합은 그대로">⇄ 표 객체로 변환</button><span class="hint" style="margin:0">표 안을 다시 누르면 셀 선택</span></div>
        <div class="row"><label>행·열</label><button class="chip sm" data-tblop="row+" title="맨 아래에 행 추가">＋행</button><button class="chip sm" data-tblop="row-" title="맨 아래 행 지우기">－행</button><button class="chip sm" data-tblop="col+" title="맨 오른쪽에 열 추가">＋열</button><button class="chip sm" data-tblop="col-" title="맨 오른쪽 열 지우기">－열</button><span class="hint" style="margin:0">${(el.rows || []).length}×${((el.rows || [])[0] || []).length}</span></div>
        <div class="row"><label>셀 병합</label><input type="text" data-merge="1" value="${esc((el.merge || []).map((m) => m.join(",")).join("; "))}" placeholder="행,열,행수,열수; … (0부터 · 예: 0,0,1,2; 1,1,2,1)" title="왼쪽 위 셀이 행수×열수를 차지한다. 머리 행도 0행. 겹치면 앞 것만"></div>
        <div class="row"><label>셀 채움</label><input type="text" data-cellfill="1" value="${esc((el.cellFill || []).map((m) => m.map((v) => (v == null ? "*" : v)).join(",")).join("; "))}" placeholder="행,열,색; … (* = 줄 전체 · 예: 2,*,s1; 1,3,primary-container)" title="셀 바탕색 - 색은 토큰 이름(#hex 도 됨). 행이나 열에 * 를 쓰면 그 줄 전체. 머리 행도 0행. PPTX 셀 채움과 같다"></div>
        <div class="row"><label>셀 테두리</label><input type="text" data-borders="1" value="${esc((el.borders || []).map((m) => m.map((v) => (v == null ? "*" : v)).join(",")).join("; "))}" placeholder="행,열,변,색,두께; … (변 = T B L R 조합 · 예: 3,*,T,primary,2)" title="셀 테두리 - 변은 T(위) B(아래) L(왼) R(오른) 조합, 색·두께는 선택(기본 rule 색 1px). * = 그 줄 전체. 합계 행 위 굵은 선 = 행,*,T,색,2"></div>
        ${seg("격자", "gridLines", { gridLines: el.gridLines ? "on" : "off" }, [["off", "가로선만"], ["on", "모든 칸"]], "off")}${seg("줄무늬", "banding", { banding: el.banding ? "on" : "off" }, [["off", "없음"], ["on", "한 줄 걸러"]], "off")}
        <div class="row"><label>행 높이</label><button class="chip sm" data-act="tfit" title="글 양에 맞춰 행 높이를 다시 나눈다(표 높이도 바뀜)">↕ 글에 맞춤</button><span class="hint" style="margin:0">열·행 경계를 끌어 폭·높이 조절</span></div>
        <div class="row"><label>열 너비</label><button class="chip sm${el.colMode === "manual" ? "" : " on"}" data-act="tcolauto" title="내용에 맞춰 열을 나눈다 - 글이 짧은 열은 좁게, 남는 너비는 글이 긴 열에. 글을 고치면 다시 맞춘다(병합 칸이 있는 표는 지금 너비 그대로)">자동</button><button class="chip sm${el.colMode === "manual" ? " on" : ""}" data-act="tcolmanual" title="지금 열 너비를 그대로 둔다 - 열 경계를 끌거나 열 비율을 적으면 이쪽으로 바뀐다">사용자 지정</button><span class="hint" style="margin:0">${el.colMode === "manual" ? "지금 너비 유지" : "내용에 맞춰 나눔"}</span></div>
        <div class="row"><label>열 비율</label><input type="text" data-list="colW" value="${esc((el.colW || []).join(", "))}"></div>
        <div class="row"><label>행 비율</label><input type="text" data-list="rowH" value="${esc((el.rowH || []).join(", "))}" placeholder="비우면 고르게 · 예: 44, 46, 70"></div>
        ${szRow("크기", "size", el)}${colorRow("머리 면", "headFill", el)}${colorRow("머리 글자", "headColor", el)}
        ${fontPickRow(el)}<div class="hint">역할(본문 · 제목 · 고정폭) = 본문 셀 전체(머리 행은 항상 본문) · 글꼴 이름 = 머리 행까지 모든 칸. 열마다 역할을 다르게 하려면 아래 열별 글꼴.</div>
        <div class="row"><label>열별 글꼴</label><input type="text" data-list="colFont" value="${esc((el.colFont || []).map((f) => f || "").join(", "))}" placeholder="비우면 위 유형 · 예: body, mono, body" title="열마다 body(일반)·mono(코드)·heading(제목 글꼴) - 빈 칸은 위 유형. 머리 행은 항상 본문"></div></div>`;
    if (el.type === "plan-table") h += `<div class="sec"><h3>실행계획 표</h3>${fontInfoHtml(el)}<div class="hint">rows[].cells · depth(들여쓰기) · hl({열 번호: "warn"|"ok"}) · note(오른쪽 설명) - 아래 JSON 에서 고친다.</div></div>`;
    h += `<div class="sec"><h3>동작</h3>${!isLine(el) ? `<div class="row" style="margin:0 0 6px">${NexaShape.linkRow(el, { attr: 'data-k="link"', placeholder: "https://… · #3(슬라이드 번호) · #s07(슬라이드 id)", title: "발표 화면에서 누르면 이동(새 탭 또는 슬라이드). PPTX 도 같은 링크" })}</div>` : ""}<div class="zrow" style="grid-template-columns:repeat(3,1fr)"><button class="pbtn" data-act="dupEl" title="복제 (Ctrl+D)">⧉ 복제</button><button class="pbtn" data-act="reqEl" title="이 요소에 요청 메모(세션에 보냄)">💬 요청</button><button class="pbtn danger" data-act="delEl" title="삭제 (Del)" style="color:var(--err)">🗑 삭제</button></div></div>
      <details class="sec" style="padding:8px 12px"><summary class="hint" style="cursor:pointer;margin:0">요소 JSON (고급)</summary><textarea id="elJson" style="min-height:120px;margin-top:8px">${esc(JSON.stringify(el, null, 1))}</textarea>
      <div class="row"><button class="chip sm" id="applyJson">JSON 적용</button></div></details>`;
    P.innerHTML = h + list;
    NexaShape.lockPanel(P, selEls().every((x) => x.locked));  // 모두 잠겼으면 칸을 끈다 - 자물쇠 단추 · 복사만(0.26.58 · 요소 목록은 그대로 고를 수 있다)
  }
  // 코드 언어 목록(code_langs.json) - 이름 · 별칭으로 찾는다
  const langLabel = (k) => (S.langs && S.langs[k] ? S.langs[k].label : k);
  const langKeys = () => Object.keys(S.langs || {}).filter((k) => k[0] !== "_");
  const langOptions = () => langKeys().map((k) => `<option value="${esc(S.langs[k].label)}">${esc([k, ...(S.langs[k].alias || [])].join(" "))}</option>`).join("");
  function findLang(v) {
    const q = String(v || "").trim().toLowerCase(); if (!q) return null;
    return langKeys().find((k) => k === q || S.langs[k].label.toLowerCase() === q || (S.langs[k].alias || []).includes(q)) || null;
  }
  async function copyText(t) {
    try { await navigator.clipboard.writeText(t); }
    catch (e) { const ta = document.createElement("textarea"); ta.value = t; document.body.appendChild(ta); ta.select(); document.execCommand("copy"); ta.remove(); }
    toast(`클립보드에 복사했습니다 (${t.split("\n").length}줄)`);
  }
  /** 선 자세히(슬라이드 선 · 화살표) - 선 경로(직선 · 꺾인 · 굽은 연결선)만. 선 모양 9종 · 양 끝 화살촉 종류 · 크기는 0.26.62 부터 공용 칸(NexaShape.dashRow · arrowRow - 세 편집기 같은 그림 단추 · 위 '선' 절의 data-nsp 안) */
  const LINE_ROUTE_KO = [["", "직선"], ["elbow", "꺾인 연결선"], ["elbowV", "꺾인 연결선(세로 먼저)"], ["curved", "굽은 연결선"], ["curvedV", "굽은 연결선(세로 먼저)"]];
  function lineMoreRows(el) {
    const opt = (list, cur) => list.map(([k, l]) => `<option value="${k}"${cur === k ? " selected" : ""}>${esc(l)}</option>`).join("");
    return `<div class="row"><label>선 경로</label><select data-k="route">${opt(LINE_ROUTE_KO, el.route || "")}</select></div>`;
  }
  /** 화살 머리(head) 바꾸기 - 화살촉을 따로 고른 끝(arrowStart · arrowEnd)이 새 head 와 어긋나면 그 끝은 옛 꼴(head 따름)로 되돌린다 */
  function setHead(x, v) {
    x.head = v;
    for (const [key, end] of [["arrowStart", "start"], ["arrowEnd", "end"]]) if (x[key] && (x[key].type !== "none") !== (v === "both" || v === end)) delete x[key];
  }
  function setProp(el, k, v) {
    if (["x", "y", "w", "h", "x1", "y1", "x2", "y2", "size", "subSize", "lineHeight", "width", "gap", "start", "rot", "effectLevel", "strokeWidth", "frameWidth", "spaceBefore", "spaceAfter", "indentLeft", "indentFirst"].includes(k)) { if (v === "" || v == null || (k === "rot" && +v === 0)) delete el[k]; else el[k] = +v; }
    else if (k === "strokeDash") { if (v && v !== "solid") el.strokeDash = v; else delete el.strokeDash; }
    else if (k === "head" && isLine(el)) setHead(el, v);
    else if (k === "route") { if (v) el.route = v; else delete el.route; }  // 선 경로(꺾인 · 굽은 연결선)
    else if (k === "effect") NexaShape.setFx(el, v || "");  // 효과(0.26.63 - 페이지 · 시트와 같은 공용 정리: 없음 = 효과 필드 다섯 삭제 · 새 효과에 안 맞는 빛 색 · 액자 색 · 두께 삭제)
    else if (k === "dash" && isLine(el)) { if (v && v !== "solid") el.dash = v; else delete el.dash; }
    else if (/^arrow(Start|End)\.(type|size)$/.test(k)) {  // 화살촉 - 한 끝을 고치면 그 끝을 {type, size} 로 적고 head(옛 필드)도 맞춘다
      const [key, part] = k.split("."), end = key === "arrowStart" ? "start" : "end", cur = Render.arrowOf(el, end) || { type: "none", size: "med" };
      el[key] = { ...cur, [part]: v };
      const has = (e) => !!Render.arrowOf(el, e), hs = has("start"), he = has("end");
      el.head = hs && he ? "both" : hs ? "start" : he ? "end" : "none";
    }
    else if (k === "gridLines") { if (v === "on") el.gridLines = true; else delete el.gridLines; }  // 표 격자(모든 칸 테두리)
    else if (k === "banding") { if (v === "on") el.banding = true; else delete el.banding; }
    else if (k.startsWith("style.")) {  // 표 객체의 style.* (크기·머리 면·머리 글자·선 색·격자·머리 행)
      const kk = k.slice(6); el.style = el.style || {};
      if (kk === "gridLines" || kk === "banding") { if (v === "on") el.style[kk] = true; else delete el.style[kk]; }
      else if (kk === "header") { if (v === "off") el.style.header = false; else delete el.style.header; }
      else if (v === "" || v == null) delete el.style[kk]; else el.style[kk] = kk === "size" ? +v : v;
      if (!Object.keys(el.style).length) delete el.style;
    }
    else if (k === "locked") { if (v) el.locked = true; else delete el.locked; }
    else if (k === "bold") el.bold = v === "1";
    else if (k === "autoNum") { if (v === "off") el.autoNum = false; else delete el.autoNum; }  // 글 앞 번호·기호 감지(기본 켬)
    else if (k === "shadow") { if (v === "on") el.shadow = el.shadow || true; else delete el.shadow; }
    else if (k === "labels") { if (v === "on") el.labels = true; else delete el.labels; }
    else if (k === "grid") { if (v === "off") el.grid = false; else delete el.grid; }
    else if (k === "legend") { if (v === "none" && !((el.series || []).length > 1 || el.chart === "pie" || el.chart === "doughnut")) delete el.legend; else el.legend = v; }
    else if (k === "axisMax" || k === "axisMax2") { if (v === "" || v == null || +v <= 0) delete el[k]; else el[k] = +v; }
    else if (["axisTitle", "catTitle", "axisTitle2", "numFmt", "numFmt2", "alt"].includes(k)) { const t = String(v || "").trim(); if (t) el[k] = t; else delete el[k]; }  // 차트 축 제목·숫자 형식
    else if (k === "lineSeries") { const a = String(v || "").split(",").map((x) => x.trim()).filter(Boolean).map((x) => (/^\d+$/.test(x) ? +x : x)); if (a.length) el.lineSeries = a; else delete el.lineSeries; }  // 콤보 선 계열(이름 또는 번호)
    else if (k === "secondaryAxis") { if (v === "on") el.secondaryAxis = true; else delete el.secondaryAxis; }
    else if (k === "title") { const t = String(v || "").trim(); if (t) el.title = t; else delete el.title; }
    else if (k === "link") { const t = NexaShape.linkSafe(String(v || "")); if (el.link && typeof el.link === "object") return; if (t) el.link = t; else if (!String(v || "").trim()) delete el.link; }  // 못 쓰는 값(javascript: 등)은 그대로 둔다 · 시트 연결(객체)은 건드리지 않는다(0.26.61 공용 거르기)
    else if (v === "" && ["fill", "stroke", "radius", "frameColor", "effectColor", "tone"].includes(k)) delete el[k];  // 빛 색 '(없음)' = 키 삭제(0.26.63 - 전에는 "" 로 남았다)
    else el[k] = v;
    if (isLine(el)) Object.assign(el, Render.lineBox(el));
  }
  function onPropChange(e) {
    const t = e.target, el = selEl(), s = slide();
    if (t.dataset.slide === "bg") { snapshot(); s.bg = t.value; afterChange(); return; }
    if (t.dataset.slide === "bgG0" || t.dataset.slide === "bgG1" || t.dataset.slide === "bgAng") {  // 배경 그라데이션 - 첫 · 끝 색 · 각도(두 정지점으로 다시 쓴다)
      const st = bgStops(s.bg), g = (s.bg && s.bg.gradient) || {}; let ang = parseFloat(g.angle) || 0;
      if (t.dataset.slide === "bgAng") ang = ((parseFloat(t.value) || 0) % 360 + 360) % 360; else st[t.dataset.slide === "bgG0" ? 0 : 1] = t.value || st[0];
      snapshot(); s.bg = { gradient: { angle: ang, stops: st } }; afterChange(); return;
    }
    if (t.dataset.slide === "bgImg") { snapshot(); const v = t.value.trim(); if (v) s.bg = { image: v }; else delete s.bg; afterChange(); return; }  // 배경 그림 경로(비우면 배경 없음 = surface)
    if (t.dataset.slide === "fontPreset") { snapshot(); if (t.value) s.fontPreset = t.value; else delete s.fontPreset; afterChange(true); return; }  // 이 장만
    if (t.dataset.slide === "section") { snapshot(); const v = t.value.trim(); if (v) s.section = v; else delete s.section; afterChange(true); return; }  // PPTX 구분(섹션) 시작
    if (t.dataset.slide === "hidden") { snapshot(); if (t.checked) s.hidden = true; else delete s.hidden; afterChange(true); return; }
    if (t.dataset.deckfont) { snapshot(); if (t.value) S.deck.fontPreset = t.value; else delete S.deck.fontPreset; Render.setDeckFonts(S.deck.fontPreset); afterChange(true); return; }  // 덱 전체
    if (!el || t.id === "elJson") return;
    if (t.dataset.nalTo !== undefined) return;  // 맞춤 줄의 토글 '슬라이드에 맞춤' - 화면 기억뿐(nexa-shape.js 가 capture 에서 저장) · 요소 속성이 아니다(실행 취소 단계 · 다시 그리기 없음)
    if (t.dataset.fontpick) { if (t.value) mutate((x) => setFontPick(x, t.value), (x) => x === el || x.type === el.type); return; }
    if (t.dataset.mixed != null && t.tagName === "INPUT" && t.value === "") return;  // '섞임'으로 비워 둔 칸을 건드리지 않고 나감 - 고른 요소들의 값을 지우지 않는다(목록의 '(없음)'은 고른 것이라 그대로 적용)
    if (t.dataset.linenosw && el) { const on = t.checked; mutate((x) => { if (on) delete x.lineNo; else x.lineNo = false; }, (x) => x.type === "code"); return; }
    if (t.dataset.langtag) { LS.set("langTag", t.checked ? "1" : "0"); renderMarks(); return; }
    if (t.dataset.lang) {  // 언어 - 목록의 이름·별칭으로. 고른 코드 요소 모두
      if (!t.value.trim()) { mutate((x) => { delete x.lang; }, (x) => x.type === "code"); return; }  // 비우면 언어 지정 없음(이름표 없음)
      const k = findLang(t.value); if (!k) { toast(`모르는 언어: ${t.value} - 목록에서 고르세요`); return; }
      mutate((x) => { x.lang = k; }, (x) => x.type === "code"); return;
    }
    if (t.dataset.pt && t.dataset.mixed != null && t.value === "") return;  // 공용 크기 칸(pt)의 '섞임' 빈 값 - 고른 요소들의 크기를 지우지 않는다
    if (t.dataset.nxs === "psx" || t.dataset.nxs === "psy") {  // 그림 배율(원본 대비 % - 자른 뒤 기준) → 크기 px · 비율 고정이면 두 쪽 같은 %(시트 · 페이지 그림과 같은 계산 · 원본은 화면의 img - 문서에 적지 않는다)
      const nat = el.type === "image" && imageNat(el), base = nat && NexaObjects.naturalSize(nat.nw, nat.nh, el.crop);
      if (!base || el.locked) { if (!base) toast("그림 파일을 아직 읽지 못했습니다 - 잠시 뒤 다시 해 주세요"); renderProps(); return; }
      const lk = t.closest("#tab-props") && $("#tab-props .nx-lock input"), n = NexaObjects.sizeAtScale({ w: el.w, h: el.h }, base, t.dataset.nxs === "psx" ? "x" : "y", +t.value, lk ? lk.checked : NexaShape.lockOn("slide", "image"));
      if (!n || (n.w === el.w && n.h === el.h)) { renderProps(); return; }  // 바뀌는 것이 없으면 실행 취소 단계를 만들지 않는다
      snapshot(); el.w = n.w; el.h = n.h; afterChange(); return;
    }
    if (t.dataset.k === "link" && t.value.trim() && !NexaShape.linkSafe(t.value)) { toast(NexaShape.LINK_BAD, 4000); renderProps(); return; }  // 개체 링크 - 주소(http(s) · mailto) · #슬라이드만(javascript: 등은 저장하지 않는다 · 세 편집기 같은 거르기 · 0.26.61)
    snapshot();
    if (t.dataset.k) {  // 다중 선택이면 공통 속성으로 - 같은 종류 요소 모두(위치·크기·잠금은 선이 아닌 모든 요소). 글자 내용은 주 선택만
      const k = t.dataset.k, v = t.type === "checkbox" ? t.checked : t.dataset.pt && +t.value > 0 ? ptPx(+t.value) : t.value;  // data-pt = 공용 크기 칸(pt) → 저장은 px
      const geo = ["x", "y", "w", "h"].includes(k), all = k === "locked";
      const targets = (k === "text" ? [el] : selEls()).filter((x) => all || !x.locked).filter((x) => (k === "rot" ? TURNABLE(x) : x === el || all || (geo ? !isLine(x) && !isLine(el) : x.type === el.type)));  // 회전 = 종류와 무관하게 돌릴 수 있는 것 모두(TURNABLE - 서식 줄 ↻ · 메뉴 · ⇋⇅ 와 같은 대상 · 0.26.59)
      const keep = (k === "w" || k === "h") && +v > 0 && t.closest(".nx-sz") && t.closest(".nx-sz").querySelector(".nx-lock input:checked");  // 크기 묶음 🔗 비율 고정 - 요소마다 지금 비율로 다른 쪽도(한 번에 · 실행 취소 한 단계)
      const lwv = (x) => (t.dataset.lwpt && v !== "" && +v > 0 ? NexaShape.lwPx(+v, typeof x[k] === "number" ? x[k] : undefined) : v);  // data-lwpt = 굵기 칸(pt) → 저장은 px(요소마다 - 같은 pt 면 옛 값 그대로 · 0.26.58)
      targets.forEach((x) => { const n = keep && NexaShape.lockedSize({ w: x.w, h: x.h }, k, +v, { digits: 0, min: 1 }); if (n) { setProp(x, "w", n.w); setProp(x, "h", n.h); } else setProp(x, k, lwv(x)); });
    }
    else if (t.dataset.list) {
      if (t.dataset.list === "show") { const sh = textToShow(t.value); if (sh.length) el.show = sh; else delete el.show; }
      else if (t.dataset.list === "colFont") {  // 열별 글꼴 역할 - 쉼표로 나눠 body/heading/mono 로 정규화("code" 도 mono, "-"·빈 칸 = 위 글꼴). 모두 비면 뺀다
        const a = t.value.split(",").map((x) => x.trim()).map((x) => (!x || x === "-" ? "" : Render.fontRole(x)));
        while (a.length && !a[a.length - 1]) a.pop();
        if (a.some(Boolean)) el.colFont = a; else delete el.colFont;
      }
      else { const a = t.value.split(/[,\s]+/).filter(Boolean).map(Number).filter((x) => !isNaN(x)); if (a.length) el[t.dataset.list] = a; else delete el[t.dataset.list];
        if (t.dataset.list === "colW" && el.type === "table") { if (a.length) el.colMode = "manual"; else delete el.colMode; } }  // 열 비율을 직접 적으면 사용자 지정 · 비우면 자동
    } else if (t.dataset.chart) { textToChart(t.value, el); }
    else if (t.dataset.crop != null) { const c = (el.crop || [0, 0, 0, 0]).slice(); c[+t.dataset.crop] = Math.max(0, Math.min(95, +t.value || 0)) / 100; if (c.some((v) => v)) el.crop = c; else delete el.crop; }
    else if (t.dataset.opacity) { const o = 1 - Math.max(0, Math.min(100, +t.value || 0)) / 100; if (o < 1) el.opacity = Math.round(o * 100) / 100; else delete el.opacity; }  // 칸 = 투명도 %(0 = 불투명) · 저장 = opacity(불투명도 - 전과 같은 값)
    else if (t.dataset.merge) { const a = t.value.split(";").map((x) => x.split(",").map((v) => parseInt(v, 10))).filter((m) => m.length === 4 && m.every((v) => !isNaN(v))); if (a.length) el.merge = a; else delete el.merge; }
    else if (t.dataset.cellfill || t.dataset.borders) {  // 셀 채움 "행,열,색; …" · 셀 테두리 "행,열,변,색,두께; …" (* 또는 빈 칸 = 줄 전체)
      const ix = (v) => (v === "*" || v === "" ? null : parseInt(v, 10)), okIx = (v) => v == null || !isNaN(v);
      const rows = t.value.split(";").map((x) => x.split(",").map((v) => v.trim())).filter((m) => m.length >= 3 && m[2]);
      if (t.dataset.cellfill) { const a = rows.map((m) => [ix(m[0]), ix(m[1]), m[2]]).filter((m) => okIx(m[0]) && okIx(m[1])); if (a.length) el.cellFill = a; else delete el.cellFill; }
      else { const a = rows.filter((m) => /^[TBLRtblr]+$/.test(m[2])).map((m) => { const o = [ix(m[0]), ix(m[1]), m[2].toUpperCase()]; if (m[3] || (m[4] && !isNaN(+m[4]))) o.push(m[3] || ""); if (m[4] && !isNaN(+m[4])) o.push(+m[4]); if (m[5] === "dash" || m[5] === "dot") { if (o.length < 4) o.push(""); if (o.length < 5) o.push(1); o.push(m[5]); } return o; }).filter((m) => okIx(m[0]) && okIx(m[1])); if (a.length) el.borders = a; else delete el.borders; }
    }
    else if (t.dataset.bul) el.items = textToBullets(t.value);
    else if (t.dataset.tbl) { if (el.type === "table-obj") setObjRowsText(el, t.value); else el.rows = textToTable(t.value); }
    else if (t.dataset.objcols) { const a = t.value.split(/[,\s]+/).filter(Boolean).map(Number).filter((x) => x > 0); const [, nc] = tblDims(el); el.cols = Array.from({ length: nc }, (_, j) => { const c = (el.cols || [])[j]; const o = c && typeof c === "object" ? { ...c } : {}; o.w = a[j] || 1; return o; }); }
    afterChange();
  }
  document.addEventListener("toggle", (e) => { const d = e.target; if (d && d.matches && d.matches("details.fold[data-fold]")) LS.set("fold-" + d.dataset.fold, d.open ? "1" : "0"); }, true);
  // ---- 표 객체(table-obj) - 행 객체·셀 객체. 글 편집은 렌더 표처럼 "줄 = 행, | = 칸" 으로 하고 셀 객체의 서식은 남긴다
  const objRows = (el) => (el.rows || []).map((r) => (Array.isArray(r) || !r || typeof r !== "object" ? { cells: [...(r || [])] } : r));
  const cellVal = (c) => (c && typeof c === "object" ? (c.v == null ? "" : String(c.v)) : (c == null ? "" : String(c)));
  const objRowsText = (el) => objRows(el).map((r) => (r.cells || []).map(cellVal).join(" | ")).join("\n");
  function setObjRowsText(el, t) {
    const lines = textToTable(t), rows = objRows(el);
    el.rows = lines.map((cells, i) => { const r = rows[i] || { cells: [] }; const rc = cells.map((v, j) => { const c = (r.cells || [])[j]; if (c && typeof c === "object") { c.v = v; return c; } return v; }); return { ...r, cells: rc }; });
  }
  const tblDims = (el) => { const g = Render.tableGrid(el); return [g.rowH.length, g.colW.length]; };
  /** 렌더 표 → 표 객체로 바꿔 끼운다(같은 id). 셀 단위 글자 서식이 필요할 때 자동으로 부른다 */
  function ensureObj(el, why) {
    if (el.type !== "table") return el;
    const s = slide(), i = s.elements.indexOf(el); if (i < 0) return el;
    const o = Render.tableToObj(el); s.elements[i] = o;
    if (why !== false) toast(why || "셀 서식을 넣기 위해 표 객체로 바꿨습니다(서식·글은 그대로)", 3500);
    return o;
  }
  function objToTableEl(el) {
    if (el.type !== "table-obj") return el;
    const { el: t, dropped } = Render.objToTable(el);
    const s = slide(), i = s.elements.indexOf(el); if (i < 0) return el;
    s.elements[i] = t;
    toast(dropped.length ? `렌더 표로 바꿨습니다 - 셀·행 단위 서식(${dropped.join("·")})은 버렸습니다 (Ctrl+Z 로 되돌리기)` : "렌더 표로 바꿨습니다", 4000);
    return t;
  }
  /** 표 객체의 (r,c) 셀 객체(문자열이면 객체로 바꿔 둔다) */
  function objCell(el, r, c) {
    const rows = objRows(el); el.rows = rows;
    const row = rows[r] || (rows[r] = { cells: [] }); row.cells = row.cells || [];
    while (row.cells.length <= c) row.cells.push("");
    const x = row.cells[c]; if (x && typeof x === "object") return x;
    return (row.cells[c] = { v: x == null ? "" : String(x) });
  }
  // ---- 셀 선택 - 캔버스에서 표(렌더 표·표 객체)가 선택된 채 셀을 누르면 셀, 끌면 범위, Shift+클릭 범위, Ctrl+클릭 더하기/빼기
  function cellGeom(el) { const g = Render.tableGrid(el); const xs = [0]; g.colW.forEach((w) => xs.push(xs[xs.length - 1] + w)); const ys = [0]; g.rowH.forEach((h) => ys.push(ys[ys.length - 1] + h)); return { g, xs, ys, nr: g.rowH.length, nc: g.colW.length }; }
  function cellAt(el, p) {
    const { xs, ys, nr, nc } = cellGeom(el); const lx = p.x - el.x, ly = p.y - el.y;
    if (!nr || !nc || lx < 0 || ly < 0 || lx > xs[nc] || ly > ys[nr]) return null;
    let c = 0; while (c < nc - 1 && lx >= xs[c + 1]) c++; let r = 0; while (r < nr - 1 && ly >= ys[r + 1]) r++;
    return [r, c];
  }
  const cellKey = (r, c) => `${r},${c}`;
  const cellList = () => (S.cell ? [...S.cell.set].map((k) => k.split(",").map(Number)) : []);
  function cellRect(a, b) { const out = []; for (let r = Math.min(a[0], b[0]); r <= Math.max(a[0], b[0]); r++) for (let c = Math.min(a[1], b[1]); c <= Math.max(a[1], b[1]); c++) out.push([r, c]); return out; }
  function setCells(el, cells, anchor) { S.cell = { id: el.id, set: new Set(cells.map(([r, c]) => cellKey(r, c))), anchor: anchor || cells[0] }; drawSel(); renderFtb(); renderProps(); }
  function clearCells(quiet) { if (!S.cell) return; S.cell = null; if (!quiet) { drawSel(); renderFtb(); renderProps(); } }
  function cellSelHtml(el) {  // 선택 표시 - 셀마다 상자(병합된 셀은 span 만큼)
    if (!S.cell || S.cell.id !== el.id) return "";
    const { g, xs, ys, nr, nc } = cellGeom(el), mg = Render.tableMerges(g.merge ? { merge: g.merge } : el, nr, nc);
    return cellList().filter(([r, c]) => r < nr && c < nc && !mg.skip.has(cellKey(r, c))).map(([r, c]) => { const sp = mg.span.get(cellKey(r, c)) || [1, 1]; return `<div class="cellsel" style="left:${el.x + xs[c]}px;top:${el.y + ys[r]}px;width:${xs[Math.min(nc, c + sp[1])] - xs[c]}px;height:${ys[Math.min(nr, r + sp[0])] - ys[r]}px"></div>`; }).join("");
  }
  /** 고른 셀의 서식 하나 읽기(주 셀) */
  function cellProp(el, k) {
    const a = S.cell && S.cell.anchor; if (!a) return undefined;
    const g = Render.tableGrid(el), c = g.cells[a[0]] && g.cells[a[0]][a[1]]; if (!c) return undefined;
    return k === "fill" ? c.fill : k === "color" ? c.color : k === "bold" ? c.bold : k === "align" ? c.align : k === "valign" ? c.valign || "middle" : k === "size" ? c.size : k === "italic" ? !!c.italic : k === "font" ? c.font : k === "face" ? c.face : undefined;
  }
  /** 고른 칸의 글꼴 - 역할이면 칸의 face 를 지우고 font, 이름이면 face(표 객체로 바꿔서 · 실행 취소 한 번) */
  function cellFont(v) {
    let el = selEl(); if (!el || !S.cell || S.cell.id !== el.id) return;
    const cells = cellList(), f = isFontRole(v) ? "" : Render.fontFace(v); if (!cells.length || (!isFontRole(v) && !f)) return;
    snapshot(); el = ensureObj(el);
    cells.forEach(([r, c]) => { const o = objCell(el, r, c); if (f) o.face = f; else { delete o.face; o.font = v; } });
    afterChange();
  }
  /** 고른 셀에 서식 적용 - fill·테두리·병합은 렌더 표도 덧씌우기로 받고, 글자 서식(color·bold·italic·size·align·valign·pad·font)은 표 객체로 바꿔서 */
  function cellApply(k, v) {
    let el = selEl(); if (!el || !S.cell || S.cell.id !== el.id) return;
    const cells = cellList(); if (!cells.length) return;
    snapshot();
    if (el.type === "table" && ["fill", "bd"].includes(k)) {
      if (k === "fill") { el.cellFill = (el.cellFill || []).filter((f) => !cells.some(([r, c]) => +f[0] === r && +f[1] === c)); if (v) cells.forEach(([r, c]) => el.cellFill.push([r, c, v])); if (!el.cellFill.length) delete el.cellFill; }
      else { el.borders = (el.borders || []).filter((b) => !cells.some(([r, c]) => +b[0] === r && +b[1] === c)); if (v) cells.forEach(([r, c]) => el.borders.push([r, c, v.sides, v.color || "", v.width || 1])); if (!el.borders.length) delete el.borders; }
    } else {
      el = ensureObj(el);
      cells.forEach(([r, c]) => { const o = objCell(el, r, c); if (v === undefined || v === null || v === "") delete o[k]; else o[k] = v; });
    }
    afterChange();
  }
  /** 공용 테두리 창 · 마지막 테두리 값 v({where, w(pt), c("" = 표 선 색 rule), dash: solid | dash | dot | none}) → 고른 칸에(PG-134 ⑤ - 세 화면 같은 창).
   *  슬라이드 저장 형식(굵기 px = pt ÷ 0.75)으로 옮기기는 공용 codec(NexaBorder.fromPick → toSlideSide) · 모양 '없음' = 고른 변에 굵기 0(선 없음 - 표 기본 선을 가린다) */
  function cellBorderPick(v) {
    const sd = NexaBorder.fromPick(v), sv = NexaBorder.toSlideSide(sd);
    cellBorderApply(NexaColor.tbWhere(v && v.where), { w: sv[1], c: sv[0], dash: sd.w > 0 ? sv[2] || "" : "none" });
  }
  /** 렌더 표 borders 에서 (r, c) 를 콕 집은 항목(행 · 열이 숫자)의 그 변들을 뺀다 - 남은 변이 없으면 항목을 지운다(줄 전체 null · "*" 항목은 그대로 · 뒤에 붙는 새 항목이 덮는다) */
  function stripBorderSides(list, r, c, sides) {
    const exact = (v, k) => v != null && v !== "" && v !== "*" && +v === k;
    return (list || []).flatMap((b) => {
      if (!Array.isArray(b) || !exact(b[0], r) || !exact(b[1], c)) return [b];
      const s = [...String(b[2] || "").toUpperCase()].filter((k) => "TBLR".includes(k) && !sides.includes(k)).join("");
      if (!s) return [];
      const n = [...b]; n[2] = s; return [n];
    });
  }
  /** 고른 칸 범위의 바깥 · 안쪽 · 모두 · 변에 선 모양 ln({w, c, dash})을 건다 - 변 계산은 공용(NexaTable.cellBoxes · borderSides - 페이지 표와 같다) · 합친 칸은 왼쪽 위 칸에(화면이 그 칸의 선으로 그린다) · 실행 취소 한 단계.
   *  렌더 표 = borders [r, c, 변, 색, 굵기, 종류?] 를 덧붙이고(같은 칸의 옛 항목에서 그 변을 뺀다) · 표 객체 = 칸 bd {변: [색, 굵기, 종류?]}. ln.dash "none" = 굵기 0(선 없음).
   *  where "clear" = 지우기(세 화면 같은 뜻 - PG-134 ⑤): 고른 칸의 칸 수준 설정(덧씌우기 borders 의 그 칸 항목 · 표 객체 칸 bd)을 없애 표 기본 선으로 + 이웃 칸의 맞닿은 변도(NexaBorder.clearPlan)
   *  where "each:<변>" = 아래 예전 항목(모든 변 · 위 · … · 굵은 선 위 - PG-192): 고른 칸(합친 칸은 왼쪽 위 칸)마다 그 변을 걸고 그 칸의 다른 변은 지운다(예전 뜻 그대로) - 격자를 켠 표 객체도 덧씌우기에 걸려 보인다 */
  function cellBorderApply(where, ln) {
    if (where === "clear") {  // 표 객체는 칸 bd 와 덧씌우기 borders(격자 켠 표에 '선 적용'이 쓴 자리) 두 곳 모두에서 그 칸의 선을 지운다
      const el = selEl(); if (!el || !isTbl(el) || !S.cell || S.cell.id !== el.id) return;
      const cells = cellList(); if (!cells.length) return;
      const ms = tblMerges(el), [nr, nc] = tblDims(el), near = NexaBorder.clearPlan(NexaTable.cellBoxes(cells, ms), (r, c) => NexaTable.cellBoxes([[r, c]], ms)[0], nr, nc);
      const cellAt = (r, c) => { const row = (el.rows || [])[r], x = row && (Array.isArray(row) ? row : row.cells || [])[c]; return x && typeof x === "object" ? x : null; };
      snapshot();
      let bs = el.borders || [];
      for (const [r, c] of cells) bs = stripBorderSides(bs, r, c, "TBLR");
      for (const y of near) bs = stripBorderSides(bs, y.r, y.c, y.s.toUpperCase());
      if (bs.length) el.borders = bs; else delete el.borders;
      if (el.type === "table-obj") {
        for (const [r, c] of cells) { const x = cellAt(r, c); if (x) delete x.bd; }
        for (const y of near) { const x = cellAt(y.r, y.c); if (x && x.bd && typeof x.bd === "object") { delete x.bd[y.s.toUpperCase()]; if (!Object.keys(x.bd).length) delete x.bd; } }
      }
      return afterChange();
    }
    const el = selEl(); if (!el || !isTbl(el) || !S.cell || S.cell.id !== el.id) return;
    const each = /^each:[TBLR]+$/.test(where) ? where.slice(5) : "", boxes = NexaTable.cellBoxes(cellList(), tblMerges(el));
    const list = (each ? boxes.map((y) => ({ ...y, sides: each })) : NexaTable.borderSides(boxes, where)).filter((y) => y.sides);
    if (!list.length) return;
    const none = ln.dash === "none", w = none ? 0 : +ln.w > 0 ? +ln.w : 1, ds = ln.dash === "dash" || ln.dash === "dot" ? ln.dash : "", strip = (y) => (each ? "TBLR" : y.sides);  // 없음 = 굵기 0(화면 0px)
    snapshot();
    {  // 한 변은 한 칸에만(시트와 같은 방향 - PG-134 ⑤ ⑥): 거는 변과 맞닿은 이웃 칸의 마주 보는 변(칸 bd · 그 칸을 콕 집은 덧씌우기)을 먼저 지운다 - 맞닿은 변 해소(resolveEdges)는 둘 다 명시면 굵은 쪽이라 이웃의 굵은 선이 '없음' · 얇은 선을 이겼다.
      //   이웃 = 병합 사각형 바깥 변 기준(clearPlan · 이웃 변이 거는 줄 밖으로 이어지면 남긴다) · 표 가장자리는 이웃 없음 · 줄 전체 덧씌우기(null · "*")는 건드리지 않는다
      const ms = tblMerges(el), [nr, nc] = tblDims(el), near = NexaBorder.clearPlan(list, (r, c) => NexaTable.cellBoxes([[r, c]], ms)[0], nr, nc);
      if (near.length && el.borders) { let bs = el.borders; for (const y of near) bs = stripBorderSides(bs, y.r, y.c, y.s.toUpperCase()); if (bs.length) el.borders = bs; else delete el.borders; }
      if (el.type === "table-obj") for (const y of near) { const row = (el.rows || [])[y.r], x = row && (Array.isArray(row) ? row : row.cells || [])[y.c]; if (x && typeof x === "object" && x.bd && typeof x.bd === "object") { delete x.bd[y.s.toUpperCase()]; if (!Object.keys(x.bd).length) delete x.bd; } }
    }
    const st = el.style || {}, grid = el.type === "table-obj" && !!(st.gridLines != null ? st.gridLines : el.gridLines);
    if (el.type === "table" || grid) {  // 격자(gridLines)를 켠 표 객체는 덧씌우기 borders 에 - 렌더 표와 같은 꼴(전에는 격자가 칸 bd 를 덮어서 · 0.26.8 부터 칸 bd > 격자지만 옛 문서와 같은 자리를 지킨다). 덧씌우기 > 칸 bd 라 붙여넣은 칸 bd(PG-134 ⑤ ⑥)의 그 변도 덮어 보인다
      let bs = el.borders || [];
      for (const y of list) { bs = stripBorderSides(bs, y.r, y.c, strip(y)); const e = [y.r, y.c, y.sides, ln.c || "", w]; if (ds) e.push(ds); bs.push(e); }
      if (bs.length) el.borders = bs; else delete el.borders;
      if (grid && each) for (const y of list) { const row = (el.rows || [])[y.r], x = row && (Array.isArray(row) ? row : row.cells || [])[y.c]; if (x && typeof x === "object" && x.bd) delete x.bd; }  // 예전 항목은 칸의 다른 변을 지운다 - 칸 bd 의 옛 변(격자가 안 덮는 위 · 왼쪽)도
    } else {
      const col = ln.c || st.rule || el.rule || "surface-container-high";
      if (el.borders) { let bs = el.borders; for (const y of list) bs = stripBorderSides(bs, y.r, y.c, y.sides); if (bs.length) el.borders = bs; else delete el.borders; }  // 덧씌우기가 칸 bd 를 덮으므로 그 변은 뺀다
      for (const y of list) {
        const o = objCell(el, y.r, y.c), row = el.rows[y.r] || {}, cl = el.cols && el.cols[y.c] && typeof el.cols[y.c] === "object" ? el.cols[y.c] : {};
        const base = each ? null : [o.bd, row.bd, cl.bd].find((v) => v && typeof v === "object"), bd = base ? { ...base } : {};
        for (const k of y.sides) bd[k] = ds ? [col, w, ds] : [col, w];
        o.bd = bd;
      }
    }
    afterChange();
  }
  function cellsClearText() { const el = selEl(); if (!el || !S.cell) return; snapshot(); cellList().forEach(([r, c]) => { if (el.type === "table") { if (el.rows[r]) el.rows[r][c] = ""; } else objCell(el, r, c).v = ""; }); afterChange(); }
  /** 서식 줄 ⊞(병합 / 풀기) - 합친 칸 하나만 골랐으면 풀고, 아니면 고른 칸 합치기 */
  function cellMerge() {
    const el = selEl(); if (!el || !isTbl(el) || !S.cell || S.cell.id !== el.id) return; const cells = cellList(); if (!cells.length) return;
    const bx = NexaTable.cellBoxes(cells, tblMerges(el));
    if (bx.length === 1 && (bx[0].rs > 1 || bx[0].cs > 1)) return cellUnmerge();
    cellMergeCells(el, cells);
  }
  /** 칸 (r, c) 의 글 - 렌더 표 = rows 의 글 · 표 객체 = 칸 v */
  const cellTextAt = (el, r, c) => { if (el.type === "table") { const v = ((el.rows || [])[r] || [])[c]; return v == null ? "" : String(v); } return cellVal(((objRows(el)[r] || {}).cells || [])[c]); };
  function setCellTextAt(el, r, c, v) { if (el.type === "table") { if (el.rows[r]) el.rows[r][c] = v; } else objCell(el, r, c).v = v; }
  /** 고른 칸 합치기(PG-134 ④ - 페이지 '고른 칸 합치기' · 워드 · 파워포인트와 같은 결과) - 계산은 공용(NexaTable.mergePlan: 반쯤 걸친 옛 병합까지 넓혀 하나로 ·
   *  띄엄띄엄 고르면 거절). 범위 안 칸들의 글은 읽는 순서로 왼쪽 위 칸에 모으고(빈 글은 빼고 줄바꿈으로) 나머지 칸은 비운다 · 실행 취소 한 단계 */
  function cellMergeCells(el, cells) {
    const plan = NexaTable.mergePlan(cells, tblMerges(el));
    if (plan.reason === "rect") { toast("직사각형으로 고른 칸만 합칠 수 있습니다"); return false; }
    if (plan.reason) { toast("합칠 칸을 둘 이상 고릅니다"); return false; }
    snapshot();
    const texts = plan.from.map(([r, c]) => cellTextAt(el, r, c)).filter((v) => v.trim() !== "");
    plan.from.forEach(([r, c], i) => { if (i) setCellTextAt(el, r, c, ""); });
    setCellTextAt(el, plan.box.r, plan.box.c, texts.join("\n"));
    setTblMerges(el, plan.merges);
    afterChange(); setCells(el, [[plan.box.r, plan.box.c]], [plan.box.r, plan.box.c]);
    toast(`칸 ${plan.from.length}개를 합쳤습니다 - 글은 왼쪽 위 칸에 모았습니다 (Ctrl+Z 로 되돌리기)`);
    return true;
  }
  /** 오른쪽 칸과 · 아래 칸과 합치기(페이지 표와 같은 이름 · 같은 이웃 규칙 - NexaTable.mergeTargets) - dir = "right" | "below" */
  function cellMergeWith(dir) {
    const el = selEl(); if (!el || !isTbl(el) || !S.cell || S.cell.id !== el.id || !S.cell.anchor) return false;
    const [nr, nc] = tblDims(el), a = S.cell.anchor, m = NexaTable.mergeTargets(nr, nc, tblMerges(el), a[0], a[1]), t = m && m[dir]; if (!t) return false;
    return cellMergeCells(el, [[m.box.r, m.box.c], [t.r, t.c]]);
  }
  /** 병합 풀기 - 고른 칸이 든 합친 칸을 모두 푼다(글은 왼쪽 위 칸에 그대로 · 풀린 칸 모두를 고른 채로) */
  function cellUnmerge() {
    const el = selEl(); if (!el || !isTbl(el) || !S.cell || S.cell.id !== el.id) return false;
    const ms = tblMerges(el), bx = NexaTable.cellBoxes(cellList(), ms).filter((b) => b.rs > 1 || b.cs > 1); if (!bx.length) return false;
    snapshot(); setTblMerges(el, ms.filter((m) => !bx.some((b) => b.r === m.r && b.c === m.c))); afterChange();
    const all = []; for (const b of bx) for (let i = 0; i < b.rs; i++) for (let j = 0; j < b.cs; j++) all.push([b.r + i, b.c + j]);
    setCells(el, all, [bx[0].r, bx[0].c]); toast("병합을 풀었습니다 - 글은 왼쪽 위 칸에 남습니다 (Ctrl+Z 로 되돌리기)");
    return true;
  }
  /** 표의 합친 칸 → 공용 꼴 [{r, c, rs, cs}](nexa-table.js) - 렌더 표 = el.merge [[r, c, rs, cs]] · 표 객체 = 칸의 span [rs, cs] */
  function tblMerges(el) {
    const n = (v) => Math.max(1, +v || 1);
    if (el.type === "table") return (el.merge || []).map((m) => ({ r: +m[0] || 0, c: +m[1] || 0, rs: n(m[2]), cs: n(m[3]) }));
    const out = [];
    (el.rows || []).forEach((row, r) => (Array.isArray(row) ? row : (row && row.cells) || []).forEach((x, c) => { if (x && typeof x === "object" && Array.isArray(x.span)) out.push({ r, c, rs: n(x.span[0]), cs: n(x.span[1]) }); }));
    return out;
  }
  /** 공용 꼴의 병합을 표에 다시 적는다(없으면 지운다) */
  function setTblMerges(el, ms) {
    if (el.type === "table") { if (ms.length) el.merge = ms.map((m) => [m.r, m.c, m.rs, m.cs]); else delete el.merge; return; }
    for (const row of el.rows || []) for (const x of Array.isArray(row) ? row : (row && row.cells) || []) if (x && typeof x === "object") delete x.span;
    for (const m of ms) objCell(el, m.r, m.c).span = [m.rs, m.cs];
  }
  /** 행·열 삽입·삭제(렌더 표·표 객체 공통) - at 위치에. 렌더 표의 덧씌우기(cellFill·borders·merge) 좌표도 옮긴다 */
  function shiftOverlays(el, axis, at, delta) {
    const idx = axis === "r" ? 0 : 1;
    const fix = (arr) => (arr || []).map((m) => { const v = m[idx]; if (v == null || v === "*") return m; const n = +v; if (delta < 0 && n === at) return null; const o = [...m]; o[idx] = n >= at ? n + delta : n; return o; }).filter(Boolean);
    if (el.cellFill) { el.cellFill = fix(el.cellFill); if (!el.cellFill.length) delete el.cellFill; }
    if (el.borders) { el.borders = fix(el.borders); if (!el.borders.length) delete el.borders; }
    if (el.merge) setTblMerges(el, NexaTable.shiftMerges(tblMerges(el), axis, at, delta));  // 병합 - 공용 규칙(nexa-table.js · 시트와 같다): 안에 넣으면 늘고 · 안에서 지우면 줄고 · 시작 줄을 지워도 남은 줄로
  }
  /** 행(열) from 을 to 자리로 옮긴다(렌더 표·표 객체). 렌더 표의 덧씌우기 좌표도 새 순서로 바꾼다 */
  function tableMoveLine(el, axis, from, to) {
    const [nr, nc] = tblDims(el), n = axis === "r" ? nr : nc;
    if (from === to || from < 0 || to < 0 || from >= n || to >= n) return false;
    const ms0 = tblMerges(el), ms1 = NexaTable.moveLineMerges(ms0, axis, from, to, n);  // 병합을 가르는 옮기기는 하지 않는다(페이지와 같은 규칙)
    if (!ms1) { toast("합친 셀을 가르게 되어 옮기지 않았습니다 - 병합을 풀고 옮기세요"); return false; }
    const order = NexaTable.lineOrder(n, from, to), reorder = (arr) => NexaTable.reorderLines(arr, order);  // order[new] = old · 계산은 공용(nexa-table.js)
    if (el.type === "table") {
      if (axis === "r") { el.rows = reorder(el.rows); if (el.rowH) el.rowH = reorder(el.rowH); }
      else { el.rows = el.rows.map((r) => reorder(r)); for (const k of ["colW", "colFont", "align"]) if (el[k]) el[k] = reorder(el[k]); }
      const idx = axis === "r" ? 0 : 1, fix = (lst) => NexaTable.remapLines(lst, idx, order);
      if (el.cellFill) el.cellFill = fix(el.cellFill); if (el.borders) el.borders = fix(el.borders); if (el.merge) setTblMerges(el, ms1);
    } else {
      const rows = objRows(el); el.rows = rows;
      if (axis === "r") el.rows = reorder(rows);
      else { rows.forEach((r) => { r.cells = r.cells || []; while (r.cells.length < nc) r.cells.push(""); r.cells = reorder(r.cells); }); el.cols = (el.cols || []).map((c) => (c && typeof c === "object" ? c : { w: c })); while (el.cols.length < nc) el.cols.push({ w: 1 }); el.cols = reorder(el.cols); }
      const idx = axis === "r" ? 0 : 1, fix = (lst) => NexaTable.remapLines(lst, idx, order);
      if (el.cellFill) el.cellFill = fix(el.cellFill); if (el.borders) el.borders = fix(el.borders);
      if (ms0.length) setTblMerges(el, ms1);
    }
    return true;
  }
  // ---- 칸 나누기 · 행 정렬(PG-134 ④) - 계산은 공용(NexaTable.splitCell · sortRows - 페이지 표와 같은 규칙), 여기는 슬라이드 표 두 모형에 적기만
  const TBL_MAX_COLS = 20, TBL_MAX_ROWS = 60;  // 표 한도 - 열 = 표 붙이기(addTableEl) · 페이지 칸 나누기와 같은 20 · 행 = 칸 붙여넣기가 늘리는 한도 60
  /** 덧씌우기 목록([[행, 열, …]] - cellFill · borders)의 행 · 열 번호를 옛 → 새 첫 줄(at)로. null · "*" · "" · 못 읽는 값 · 표 밖 번호는 그대로 */
  function remapCellList(list, rowAt, colAt) {
    const mv = (v, at) => { if (v == null || v === "*" || v === "") return v; const k = parseInt(v, 10); return isNaN(k) || k < 0 || k >= at.length ? v : at[k]; };
    return (list || []).map((m) => { if (!Array.isArray(m)) return m; const o = [...m]; o[0] = mv(m[0], rowAt); o[1] = mv(m[1], colAt); return o; });
  }
  /** 줄 크기(비율) 배열을 나눈 뒤 줄로 - 가른 옛 줄의 크기를 조각 수만큼 고르게(공용 evenSizes · 0.0001 · 조각 합 = 옛 크기라 표 전체 크기는 그대로) */
  function spreadSizes(sizes, from, at) {
    let out = from.map((o) => +sizes[o] || 1);
    at.forEach((i, o) => { const k = from.filter((x) => x === o).length; if (k > 1) out = NexaTable.evenSizes(out, i, i + k - 1, { total: +sizes[o] || 1, digits: 4 }); });
    return out;
  }
  /** 칸 나누기 계획(공용) - 한도를 넘으면 알리고 null */
  function splitPlan(el, r, c, n, m) {
    const [nr, nc] = tblDims(el), plan = NexaTable.splitCell({ rows: nr, cols: nc, merges: tblMerges(el) }, r, c, n, m); if (!plan) return null;
    if (plan.cols > TBL_MAX_COLS) { toast(`열이 너무 많아집니다(${TBL_MAX_COLS}열까지)`); return null; }
    if (plan.rows > TBL_MAX_ROWS) { toast(`행이 너무 많아집니다(${TBL_MAX_ROWS}행까지)`); return null; }
    return plan;
  }
  /** 칸 나누기를 표에 적는다(렌더 표 · 표 객체) → 바뀐 표 요소(머리 행을 아래로 가르는 렌더 표는 표 객체로 바뀐다 - 렌더 표는 첫 행만 머리라 새 행을 머리로 적을 수 없다).
   *  글은 첫 조각(원래 칸)에 · 다른 조각은 원래 칸의 칸 서식(채움 · 글 서식 · 테두리)을 복제 · 가른 열 너비 · 행 높이는 조각 수만큼 고르게(표 크기 그대로) ·
   *  열(행) 서식은 가른 줄의 것을 조각 줄에 복제 · 덧씌우기(cellFill · borders)의 번호는 옛 줄 → 새 첫 줄, 원래 칸을 콕 집은 항목은 조각마다 복제 · 병합 = 계획의 merges */
  function tableSplit(el, plan) {
    const [nr, nc] = tblDims(el), { box, parts, rowFrom, colFrom, rowAt, colAt } = plan, nr2 = plan.rows, nc2 = plan.cols;
    if (el.type === "table" && el.header !== false && rowFrom[1] === 0 && nr2 > nr) el = ensureObj(el, "머리 행을 나누려고 표 객체로 바꿨습니다(서식·글은 그대로)");
    const exact = (v, k) => v != null && v !== "*" && v !== "" && parseInt(v, 10) === k;
    for (const k of ["cellFill", "borders"]) {
      if (!el[k]) continue;
      const src = el[k].filter((e) => Array.isArray(e) && exact(e[0], box.r) && exact(e[1], box.c)), out = remapCellList(el[k], rowAt, colAt);
      for (const p of parts.slice(1)) for (const e of src) { const o = [...e]; o[0] = p.r; o[1] = p.c; out.push(o); }
      el[k] = out;
    }
    if (el.type === "table") {
      const rows = Array.from({ length: nr2 }, () => Array(nc2).fill(""));
      (el.rows || []).forEach((row, i) => (row || []).forEach((v, j) => { if (i < nr && j < nc) rows[rowAt[i]][colAt[j]] = v; }));
      el.rows = rows;
      if (nc2 > nc) {
        const cw = (el.colW || []).slice(0, nc); while (cw.length < nc) cw.push(1);
        el.colW = spreadSizes(cw, colFrom, colAt);
        for (const k of ["colFont", "align"]) if (Array.isArray(el[k]) && el[k].length) el[k] = colFrom.map((o) => (o < el[k].length ? el[k][o] : ""));
      }
      if (nr2 > nr) {
        let rh = Array.isArray(el.rowH) ? el.rowH.map(Number) : [];
        if (!rh.length || rh.some((v) => !(v > 0))) rh = Array(nr).fill(1); else { const avg = rh.reduce((a, b) => a + b, 0) / rh.length; rh = rh.slice(0, nr); while (rh.length < nr) rh.push(avg); }
        el.rowH = spreadSizes(rh, rowFrom, rowAt);
      }
    } else {
      const rows0 = objRows(el), st = el.style || {}, hd = (o) => { const x = rows0[o] || {}; return "header" in x ? !!x.header : o === 0 && st.header !== false; };
      const split = (from, o) => from.filter((x) => x === o).length > 1, rhs = spreadSizes(rows0.map((x) => (x && x.h != null ? +x.h || 1 : 1)), rowFrom, rowAt);
      const rows = rowFrom.map((o, i) => {
        const s = rows0[o] || { cells: [] }, first = rowAt[o] === i, row = first ? { ...s } : clone(Object.fromEntries(Object.entries(s).filter(([k]) => k !== "cells" && k !== "h")));
        if (!first && hd(o)) row.header = true;
        if (split(rowFrom, o)) row.h = rhs[i];
        row.cells = Array(nc2).fill("");
        return row;
      });
      rows0.forEach((s, i) => (s.cells || []).forEach((v, j) => { if (j < nc) rows[rowAt[i]].cells[colAt[j]] = v && typeof v === "object" ? (({ span, ...rest }) => rest)(v) : v; }));
      const src = rows[parts[0].r].cells[parts[0].c], fmt = src && typeof src === "object" ? Object.fromEntries(CELL_FMT.filter((k) => src[k] != null).map((k) => [k, clone(src[k])])) : {};
      for (const p of parts.slice(1)) rows[p.r].cells[p.c] = Object.keys(fmt).length ? { v: "", ...clone(fmt) } : "";
      el.rows = rows;
      if (nc2 > nc) {
        const cols0 = (el.cols || []).map((c) => (c && typeof c === "object" ? c : { w: c })); while (cols0.length < nc) cols0.push({ w: 1 });
        const ws = spreadSizes(cols0.map((c) => (c.w == null ? 1 : +c.w || 1)), colFrom, colAt);
        el.cols = colFrom.map((o, j) => ({ ...clone(cols0[o]), ...(split(colFrom, o) ? { w: ws[j] } : {}) }));
      }
    }
    setTblMerges(el, plan.merges);
    return el;
  }
  /** 행 정렬(렌더 표 · 표 객체) - 열 col 의 글로(공용 sortRows - 페이지와 같은 규칙: 머리글 행 위 · 빈 칸 끝 · 수는 수로 · 합친 칸이 있으면 하지 않음).
   *  행의 칸(글 · 서식) · 행 높이 · 덧씌우기(cellFill · borders)의 행 번호가 같이 옮겨 간다(줄 전체 null · "*" 항목은 자리에 남는다) → true | false(못 함 - 까닭 알림) | "same"(차례 그대로) */
  function tableSortRows(el, col, desc) {
    const [nr] = tblDims(el), st = el.style || {}, obj = el.type === "table-obj", rows = obj ? objRows(el) : el.rows || [];
    const head = rows.map((x, i) => (obj ? ("header" in x ? !!x.header : i === 0 && st.header !== false) : i === 0 && el.header !== false));
    const keys = rows.map((x) => [Render.plain(obj ? cellVal((x.cells || [])[col]) : String((x || [])[col] == null ? "" : x[col]))]);
    const res = NexaTable.sortRows(keys, 0, { desc, head, merges: tblMerges(el) });
    if (!res.order) { toast("합친 칸이 있는 표는 정렬할 수 없습니다(먼저 칸을 나눕니다)"); return false; }
    const order = res.order; if (order.every((o, i) => o === i)) return "same";
    if (obj) {
      const was0 = head[order[0]];
      el.rows = order.map((o) => rows[o]);
      if (!was0 && st.header !== false && el.rows[0] && !("header" in el.rows[0])) el.rows[0].header = false;  // 머리글이 없던 표 - 첫 행에 온 본문 행이 머리글로 보이지 않게
    } else {
      el.rows = order.map((o) => rows[o]);
      if (Array.isArray(el.rowH) && el.rowH.length && el.rowH.every((v) => +v > 0)) {
        const avg = el.rowH.reduce((a, b) => a + +b, 0) / el.rowH.length, rh = el.rowH.slice(0, nr); while (rh.length < nr) rh.push(avg);
        el.rowH = NexaTable.reorderLines(rh, order);
      }
    }
    for (const k of ["cellFill", "borders"]) if (el[k]) el[k] = NexaTable.remapLines(el[k], 0, order);
    return true;
  }
  /** 칸 나누기 창(서식 줄 · 오른쪽 클릭) - 열 수 × 행 수를 묻는다(페이지와 같은 물음 · 기본값 · 1~10) · 칸 하나(합친 칸이면 그 칸)를 골랐을 때만 */
  async function cellSplitAsk() {
    const el = selEl(); if (!el || !isTbl(el) || el.locked || !S.cell || S.cell.id !== el.id) return;
    const bx = NexaTable.cellBoxes(cellList(), tblMerges(el)); if (bx.length !== 1) { toast("칸 하나를 고른 뒤에 나눕니다"); return; }
    const b = bx[0], ans = await NexaDialog.prompt("칸 나누기 - 열 수 × 행 수", b.cs > 1 || b.rs > 1 ? `${b.cs}×${b.rs}` : "2×1", { title: "칸 나누기", ok: "나누기" }); if (!ans) return;
    if (selEl() !== el) { toast("그 사이 표가 바뀌어 그만두었습니다 - 다시 해 주세요", 4000); return; }
    const mm = ans.match(/(\d+)\D+(\d+)/) || (/^\s*\d+\s*$/.test(ans) ? [0, ans.trim(), "1"] : null); if (!mm) { toast("열 수 × 행 수 꼴로 적어 주세요(예: 2×1)"); return; }
    const n = Math.max(1, Math.min(10, +mm[1])), m = Math.max(1, Math.min(10, +mm[2]));
    if (n === 1 && m === 1 && b.cs === 1 && b.rs === 1) return;
    const plan = splitPlan(el, b.r, b.c, n, m); if (!plan) return;
    snapshot(); const e2 = tableSplit(el, plan); afterChange();
    setCells(e2, plan.parts.map((p) => [p.r, p.c]), [plan.parts[0].r, plan.parts[0].c]);
    // 머리 행을 나눠 렌더 표가 표 객체로 바뀌었으면 그 사실을 한 문장에 같이 알린다(요소 종류가 바뀌는 일 - 나누기 알림이 tableSplit 의 바뀜 알림을 덮지 않게)
    if (e2.type !== el.type) toast(`머리 행을 나누려고 표 객체로 바꾸고 칸을 ${n}열 × ${m}행으로 나눴습니다(서식·글은 그대로 · Ctrl+Z 로 되돌리기)`, 4000);
    else toast(`칸을 ${n}열 × ${m}행으로 나눴습니다 (Ctrl+Z 로 되돌리기)`);
  }
  /** 이 열로 정렬(서식 줄 · 오른쪽 클릭) - 커서가 있는 칸(주 칸)의 열 기준 · 실행 취소 한 단계 */
  function cellSort(desc) {
    const el = selEl(); if (!el || !isTbl(el) || el.locked || !S.cell || S.cell.id !== el.id || !S.cell.anchor) return;
    snapshot(); const r = tableSortRows(el, S.cell.anchor[1], desc);
    if (r !== true) { HIST.drop(); if (r === "same") toast("이미 그 차례입니다"); return; }
    afterChange(); toast(desc ? "이 열로 내림차순 정렬했습니다 (Ctrl+Z 로 되돌리기)" : "이 열로 오름차순 정렬했습니다 (Ctrl+Z 로 되돌리기)");
  }
  /** 고른 셀들의 바깥 사각형 {r0, c0, r1, c1}(끝 포함) */
  function cellsRange() { const cells = cellList(); if (!cells.length) return null; const rs = cells.map((x) => x[0]), cs = cells.map((x) => x[1]); return { r0: Math.min(...rs), c0: Math.min(...cs), r1: Math.max(...rs), c1: Math.max(...cs) }; }
  // ---- 고른 칸만 복사 · 잘라내기 · 붙여넣기(PowerPoint 와 같게 - 사용자 지시 2026-12-13). 공용 복사 배선(nexa-objects attach 의 part · pastePart)에 물린다
  /** 표 칸을 고른 중이면 그 표 요소 | null */
  const cellEl = () => { const el = selEl(); return el && isTbl(el) && S.cell && S.cell.id === el.id && S.cell.set.size ? el : null; };
  const CELL_FMT = ["fill", "color", "bold", "italic", "align", "valign", "font", "face", "size", "pad", "bd"], CELL_FMT_HTML = ["fill", "color", "bold", "italic", "align", "valign", "size"];
  /** 고른 칸 범위만 담은 새 표 객체 - 합친 칸은 통째로 들어오게 범위를 넓히고, 칸 서식은 화면에 보이는 대로(머리 행 · 줄무늬 · 덧씌운 채움 · 행/열 서식까지) 칸마다 적어 넣는다.
   *  자리 = 원래 표 안의 그 범위 자리. 표 요소로 그대로 붙일 수 있고(새 표) 칸에 붙일 때는 칸 묶음으로 푼다 */
  function cellsEl(el) {
    const R0 = cellsRange(); if (!R0) return null;
    const ms = tblMerges(el), R = NexaTable.expandRange(R0, ms), g = Render.tableGrid(el), nr = g.rowH.length, nc = g.colW.length;
    if (R.r1 >= nr || R.c1 >= nc) return null;
    const covered = (r, c) => ms.some((m) => r >= m.r && r < m.r + m.rs && c >= m.c && c < m.c + m.cs && !(r === m.r && c === m.c));
    const sum = (a, i, j) => a.slice(i, j).reduce((x, v) => x + v, 0), st = el.type === "table-obj" ? el.style || {} : {}, src = objRows(el);
    const rawBd = (r, c) => { const x = src[r] && src[r].cells && src[r].cells[c]; return !!(x && typeof x === "object" && x.bd); };
    const ownBd = !!(el.borders && el.borders.length), colors = {}, rows = [];
    for (let r = R.r0; r <= R.r1; r++) for (let c = R.c0; c <= R.c1; c++) { const k = (g.cells[r][c] || {}).color; if (k) colors[k] = (colors[k] || 0) + 1; }
    const base = Object.keys(colors).sort((a, b) => colors[b] - colors[a])[0] || null;
    for (let r = R.r0; r <= R.r1; r++) {
      const cells = [];
      for (let c = R.c0; c <= R.c1; c++) {
        const gc = g.cells[r][c] || {}, o = { v: covered(r, c) || gc.text == null ? "" : String(gc.text) };
        if (gc.fill) o.fill = gc.fill;
        if (gc.color && gc.color !== base) o.color = gc.color;
        if (gc.bold) o.bold = true;
        if (gc.italic) o.italic = true;
        if (gc.align && gc.align !== "left") o.align = gc.align;
        if (gc.valign) o.valign = gc.valign;
        if (gc.font && gc.font !== "body") o.font = gc.font;
        if (gc.face && gc.face !== Render.fontFace(st.face)) o.face = gc.face;
        if (gc.size) o.size = gc.size;
        if (gc.pad != null) o.pad = clone(gc.pad);
        if (gc.bd && (ownBd || rawBd(r, c))) o.bd = clone(gc.bd);
        const m = ms.find((x) => x.r === r && x.c === c); if (m) o.span = [m.rs, m.cs];
        cells.push(Object.keys(o).length === 1 ? o.v : o);
      }
      rows.push({ h: Math.round(g.rowH[r] * 100) / 100, cells });
    }
    const lines = st.gridLines != null ? st.gridLines : el.gridLines;
    return { id: `${el.id}-cells`, type: "table-obj", x: Math.round(el.x + sum(g.colW, 0, R.c0)), y: Math.round(el.y + sum(g.rowH, 0, R.r0)), w: Math.max(8, Math.round(sum(g.colW, R.c0, R.c1 + 1))), h: Math.max(8, Math.round(sum(g.rowH, R.r0, R.r1 + 1))),
      cols: g.colW.slice(R.c0, R.c1 + 1).map((w) => ({ w: Math.round(w * 100) / 100 })), rows,
      style: { header: false, size: g.size || 16, ...(lines ? { gridLines: true } : {}), ...(base ? { color: base } : {}), ...(g.rule ? { rule: g.rule } : {}), ...(st.font ? { font: st.font } : {}), ...(Render.fontFace(st.face) ? { face: Render.fontFace(st.face) } : {}) } };
  }
  /** 공용 복사 배선에 넘기는 '고른 칸만' - 칸을 고른 중이 아니면 null(요소 전체 복사) · 잘라내기 = 칸은 남기고 글만 비운다 */
  function cellsPart(cut) {
    const el = cellEl(); if (!el) return null;
    if (cut && el.locked) { toast("잠긴 표의 칸은 잘라낼 수 없습니다"); return { blocked: true }; }
    const x = cellsEl(el); if (!x) return null;
    const n = x.rows.length * x.cols.length;
    toast(cut ? `칸 ${n}개를 잘라냈습니다(칸은 남고 글만 비움)` : `칸 ${n}개를 복사했습니다 - 표 전체를 복사하려면 Esc 를 누른 뒤에`, 3000);
    return { kind: "cells", data: [x], portable: elPortable([x]), plain: NexaClip.zwOff(elPlain(x)), cut: () => cellsClearText() };  // 표기 막음 글자는 복사 글에서 뺀다(PG-174)
  }
  // 붙일 칸 묶음 [[{ v, 서식… } | null(합친 칸에 가려짐)]] - 복사한 칸 범위(표 객체) / 밖에서 온 HTML 표(서식까지) / 탭 구분 글(글만)
  const blockOfEl = (x) => { const st = x.style || {}; return objRows(x).map((r) => (r.cells || []).map((c) => { const o = c && typeof c === "object" ? clone(c) : { v: c == null ? "" : String(c) }; if (o.color == null && st.color) o.color = st.color; if (o.size == null && st.size) o.size = st.size; return o; })); };
  const blockOfHtml = (tb) => tb.rows.map((r) => r.map((c) => {
    if (!c) return null;
    const o = { v: rawText(c.t) };
    if (c.bg) o.fill = c.bg;
    if (c.c) o.color = c.c;
    if (c.b) o.bold = true;
    if (c.i) o.italic = true;
    if (c.al && c.al !== "left") o.align = c.al;
    if (c.va) o.valign = c.va;
    if (c.size) o.size = Math.max(8, Math.round(c.size / 0.75));
    if (c.rs > 1 || c.cs > 1) o.span = [c.rs || 1, c.cs || 1];  // 합친 칸(colspan · rowspan) - 칸에 붙일 때 그 자리에 다시 합친다(PG-134 ④)
    return o;
  }));
  const blockOfTsv = (text) => NexaTable.parseTsv(text, { pad: true }).map((r) => r.map((v) => ({ v })));
  /** 칸 묶음을 고른 칸의 왼쪽 위부터 붙인다(한 번의 실행 취소) - 표가 모자라면 행 · 열을 늘리고(최대 60행 × 30열), 한 칸짜리는 고른 칸을 다 채운다.
   *  keys = 묶음이 실어 온 서식 종류(그 서식은 원본대로 - 없으면 지운다). 서식이 있으면 렌더 표는 표 객체로 바꾼다.
   *  배치는 공용(NexaTable.pastePlan - 시트 · 페이지와 같은 규칙): 묶음에 합친 칸(칸의 span [rs, cs])이 있으면 붙인 범위에 걸친 옛 병합을 없애고 그 자리에 다시 합친다(PG-134 ④) ·
   *  없으면 표의 병합은 그대로 두고 가려진 자리는 건너뛴다 */
  function cellsPasteBlock(block, keys) {
    let el = cellEl(); const R = el ? cellsRange() : null; if (!R || !block || !block.length) return false;
    const sr = Math.min(60, block.length), sc = Math.min(30, Math.max(1, ...block.map((r) => r.length)));
    const spans = []; block.slice(0, sr).forEach((row, i) => (row || []).slice(0, sc).forEach((s, j) => { const sp = s && Array.isArray(s.span) ? s.span : null, rs = sp ? Math.min(sr - i, Math.max(1, +sp[0] || 1)) : 1, cs = sp ? Math.min(sc - j, Math.max(1, +sp[1] || 1)) : 1; if (rs > 1 || cs > 1) spans.push({ r: i, c: j, rs, cs }); }));
    const K = keys || CELL_FMT, fmt = block.some((r) => r.some((c) => c && K.some((k) => c[k] != null)));
    snapshot();
    if (fmt) el = ensureObj(el, false);
    let [nr, nc] = tblDims(el);
    const plan = NexaTable.pastePlan(sr, sc, R, nr, nc, { ms: tblMerges(el), spans, sel: cellList() });
    const clipped = plan.clipped || block.length > sr || block.some((r) => r.length > sc), grew = plan.rows > nr || plan.cols > nc, rowPx = el.h / Math.max(1, nr);
    for (; nr < plan.rows; nr++) { tableInsert(el, "r", nr); el.h = Math.round(el.h + rowPx); }
    for (; nc < plan.cols; nc++) tableInsert(el, "c", nc);
    if (plan.mergesChanged) setTblMerges(el, plan.merges);
    const st = el.type === "table-obj" ? el.style || {} : {}, done = [];
    for (const [r, c, i, j] of plan.put) {
      const s = (block[i] || [])[j] || null, v = s && s.v != null ? String(s.v) : "";
      if (el.type === "table") { if (el.rows[r]) el.rows[r][c] = v; }
      else {
        const x = objCell(el, r, c); x.v = v;
        if (fmt) for (const k of K) { if (s && s[k] != null && !(k === "size" && s[k] === st.size) && !(k === "color" && s[k] === st.color)) x[k] = clone(s[k]); else delete x[k]; }
        if (fmt && x.bd && typeof x.bd === "object" && el.borders) { const bs = stripBorderSides(el.borders, r, c, Object.keys(x.bd).join("").toUpperCase()); if (bs.length) el.borders = bs; else delete el.borders; }  // 붙인 칸 bd 의 변은 그 칸을 콕 집은 덧씌우기에서 뺀다 - 덧씌우기가 칸 bd 를 덮어 붙인 선이 안 보이므로(PG-134 ⑤ ⑥ · cellBorderApply 와 같은 방식)
      }
      done.push([r, c]);
    }
    afterChange();
    if (done.length) setCells(el, done, [R.r0, R.c0]);
    toast(clipped ? "표가 너무 커서 들어가는 만큼만 붙였습니다" : grew ? "셀에 붙였습니다 - 모자란 행 · 열을 늘렸습니다" : "셀에 붙였습니다");
    return true;
  }
  /** 공용 복사 배선에서 온 '칸 복사'를 고른 칸에 - 칸을 고른 중이 아니면 false(새 표로 붙는다) */
  function cellsPastePart(data) { const x = cellEl() && data && data[0]; if (!x || x.type !== "table-obj") return false; return cellsPasteBlock(blockOfEl(x)); }
  /** 고른 셀 범위를 클립보드로(공용 배선이 없을 때의 옛 길) - 탭 구분 글 + HTML 표(합친 셀은 colspan·rowspan) */
  /** 클립보드의 표를 고른 셀의 왼쪽 위부터 붙인다 - given = 붙여넣기 이벤트로 받은 탭 구분 글(글만) · 없으면(메뉴) 클립보드를 읽어 HTML 표면 서식까지 */
  async function cellsPaste(given) {
    const el0 = cellEl(), id = el0 && el0.id; if (!el0) return;
    let text = typeof given === "string" ? given : null, html = "";
    if (text == null) {
      const CL = window.NexaClip || null;
      try { const d = CL && CL.readAll ? await CL.readAll() : null; if (d) { text = d.plain || ""; html = d.html || ""; } else text = await navigator.clipboard.readText(); }
      catch (err) { toast("클립보드를 읽지 못했습니다(브라우저 권한)"); return; }
    }
    const el = cellEl(); if (!el || el.id !== id) return;  // 기다리는 사이 선택이 바뀌었으면 그만
    const tb = html && window.NexaClip ? NexaClip.htmlTable(html) : null;
    if (tb) { cellsPasteBlock(blockOfHtml(tb), CELL_FMT_HTML); return; }
    if (text) cellsPasteBlock(blockOfTsv(text));
  }
  function cellsClearStyle() {  // 고른 셀의 서식만 지운다(글은 그대로) - 렌더 표는 덧씌우기에서, 표 객체는 셀 객체 키에서
    const el = selEl(); if (!el || !S.cell) return; const cells = cellList(); snapshot();
    const hit = (m) => cells.some(([r, c]) => +m[0] === r && +m[1] === c);
    if (el.cellFill) { el.cellFill = el.cellFill.filter((m) => !hit(m)); if (!el.cellFill.length) delete el.cellFill; }
    if (el.borders) { el.borders = el.borders.filter((m) => !hit(m)); if (!el.borders.length) delete el.borders; }
    if (el.type === "table-obj") cells.forEach(([r, c]) => { const row = objRows(el)[r]; const x = row && row.cells && row.cells[c]; if (x && typeof x === "object") { for (const k of ["fill", "color", "bold", "italic", "align", "valign", "font", "size", "pad", "bd"]) delete x[k]; if (Object.keys(x).length === 1 && "v" in x) row.cells[c] = x.v; } });
    afterChange(); toast("셀 서식을 지웠습니다(글은 그대로)");
  }
  /** 오른쪽 클릭 메뉴의 표 항목 - 셀 기준 행·열 삽입·삭제·병합·비우기·서식·선택 */
  function tableCtxItems(el) {
    const cells = cellList(), rs = [...new Set(cells.map((x) => x[0]))], cs = [...new Set(cells.map((x) => x[1]))], [nr, nc] = tblDims(el);
    const ms = tblMerges(el), boxes = NexaTable.cellBoxes(cells, ms), oneBox = boxes.length === 1;  // 칸 나누기 = 칸 하나(합친 칸이면 그 칸) · 정렬 = 합친 칸이 없는 표만(페이지와 같다)
    const mt = oneBox ? NexaTable.mergeTargets(nr, nc, ms, boxes[0].r, boxes[0].c) : null, plan = oneBox ? null : NexaTable.mergePlan(cells, ms), merged = boxes.some((b) => b.rs > 1 || b.cs > 1);
    const ins = (axis, at) => () => { snapshot(); tableInsert(el, axis, at); S.cell = null; afterChange(); };
    const selLine = (axis, k) => () => { const list = axis === "c" ? Array.from({ length: nr }, (_, i) => [i, k]) : Array.from({ length: nc }, (_, j) => [k, j]); S.cell = { id: el.id, set: new Set(list.map(([r, c]) => cellKey(r, c))), anchor: list[0], line: [axis, k] }; drawSel(); renderFtb(); renderProps(); };
    return [
      { h: `셀 (${rs.length === 1 ? rs[0] + 1 : `${Math.min(...rs) + 1}~${Math.max(...rs) + 1}`}행, ${cs.length === 1 ? cs[0] + 1 : `${Math.min(...cs) + 1}~${Math.max(...cs) + 1}`}열)` },
      { label: "행 위에 삽입", act: ins("r", Math.min(...rs)) }, { label: "행 아래에 삽입", act: ins("r", Math.max(...rs) + 1) },
      { label: "열 왼쪽에 삽입", act: ins("c", Math.min(...cs)) }, { label: "열 오른쪽에 삽입", act: ins("c", Math.max(...cs) + 1) },
      { label: rs.length > 1 ? `행 ${rs.length}개 삭제` : "행 삭제", disabled: nr <= 1, act: () => cellRowCol("row-") }, { label: cs.length > 1 ? `열 ${cs.length}개 삭제` : "열 삭제", disabled: nc <= 1, act: () => cellRowCol("col-") }, "-",
      // 합치기 - 페이지 표와 같은 문구 · 같은 이웃 규칙(칸 하나 = 오른쪽 · 아래 칸과 / 여러 칸 = 고른 칸 합치기 - PG-134 ④)
      ...(oneBox ? [{ label: "오른쪽 칸과 합치기", disabled: !(mt && mt.right) || !!el.locked, act: () => cellMergeWith("right") }, { label: "아래 칸과 합치기", disabled: !(mt && mt.below) || !!el.locked, act: () => cellMergeWith("below") }]
        : [{ label: "고른 칸 합치기", disabled: !plan || !!plan.reason || !!el.locked, act: () => cellMergeCells(el, cellList()) }]),
      { label: "셀 비우기", key: "Delete", act: () => cellsClearText() }, "-",
      // 묶음(DR-P29 - 페이지 표 메뉴의 고르기 › · 모양 › 과 같은 이름) - 처음 화면은 넣기 · 지우기 · 합치기 · 글뿐
      { label: "고르기", sub: [
        { label: "행 전체 선택", act: selLine("r", rs[0]) }, { label: "열 전체 선택", act: selLine("c", cs[0]) }, { label: "표 전체 선택", act: () => { const all = []; for (let i = 0; i < nr; i++) for (let j = 0; j < nc; j++) all.push([i, j]); setCells(el, all, [0, 0]); } }] },
      { label: "칸", sub: [
        { label: "셀 복사", key: "Ctrl+C", act: () => OBJ.copy() }, { label: "셀 잘라내기", key: "Ctrl+X", disabled: !!el.locked, act: () => OBJ.copy(true) }, { label: "셀에 붙여넣기", key: "Ctrl+V", act: () => cellsPaste() }, { label: "셀 서식 지우기", act: () => cellsClearStyle() }, "-",
        // 칸 나누기 · 정렬은 이 묶음 안에(DR-P29 처음 화면 ≤14 - 페이지 표 메뉴는 따로 정렬 › 묶음 · DP-P140)
        { label: "셀 글 편집", key: "Enter", act: () => startCellEdit(el, S.cell.anchor) }, "-",
        { label: "칸 나누기…", disabled: !oneBox || !!el.locked, act: () => cellSplitAsk() }, { label: "병합 풀기", disabled: !merged || !!el.locked, act: () => cellUnmerge() }, "-",
        { label: "이 열로 정렬 - 오름차순", disabled: ms.length > 0 || !!el.locked, act: () => cellSort(false) },
        { label: "이 열로 정렬 - 내림차순", disabled: ms.length > 0 || !!el.locked, act: () => cellSort(true) }] },
      { label: "모양", i18n: { en: { label: "Layout" } }, sub: [
        { label: "↕ 행 높이를 글에 맞춤", act: () => { snapshot(); fitRows(el); afterChange(); } },
        ...(el.type === "table" ? [el.colMode === "manual" ? { label: "↔ 열 너비 자동(내용에 맞춤)", act: () => { snapshot(); delete el.colMode; afterChange(); refitTables(true); } } : { label: "↔ 열 너비 사용자 지정(지금 너비 유지)", act: () => { snapshot(); el.colMode = "manual"; afterChange(); } }] : []),
        { label: "열 너비 고르게", disabled: nc <= 1, act: () => evenLines(el, "c") }, { label: "행 높이 고르게", disabled: nr <= 1, act: () => evenLines(el, "r") }] },  // 고른 범위(두 줄 이상)만 · 아니면 표 전체 - 페이지와 같은 문구
    ];
  }
  function tableInsert(el, axis, at) {
    const [nr, nc] = tblDims(el);
    if (el.type === "table") {
      const near = (a) => +a[at > 0 ? at - 1 : 0] || 1;  // 새 줄의 크기 = 옆 줄(앞 줄 · 맨 앞이면 뒷 줄)
      if (axis === "r") { el.rows.splice(at, 0, Array.from({ length: nc }, () => "")); if (el.rowH && el.rowH.length >= at) el.rowH.splice(at, 0, near(el.rowH)); }
      else { el.rows.forEach((r) => r.splice(at, 0, "")); if (el.colW) el.colW.splice(at, 0, near(el.colW)); if (el.colFont) el.colFont.splice(at, 0, ""); if (el.align) el.align.splice(at, 0, ""); }
      shiftOverlays(el, axis, at, 1);
    } else {
      const ms = tblMerges(el), rows = objRows(el); el.rows = rows;
      if (axis === "r") { const nb = rows[at > 0 ? at - 1 : 0]; rows.splice(at, 0, { ...(nb && nb.h != null ? { h: nb.h } : {}), cells: Array.from({ length: nc }, () => "") }); }  // 새 행의 높이 = 옆 행
      else { rows.forEach((r) => { r.cells = r.cells || []; while (r.cells.length < nc) r.cells.push(""); r.cells.splice(at, 0, ""); }); el.cols = (el.cols || []).map((c) => (c && typeof c === "object" ? c : { w: c })); while (el.cols.length < nc) el.cols.push({ w: 1 }); const nb = el.cols[at > 0 ? at - 1 : 0]; el.cols.splice(at, 0, { w: nb && +nb.w > 0 ? +nb.w : 1 }); }
      if (ms.length) setTblMerges(el, NexaTable.shiftMerges(ms, axis, at, 1));  // 합친 칸(span) - 렌더 표와 같은 공용 규칙
    }
  }
  function tableDelete(el, axis, ats) {
    const [nr, nc] = tblDims(el); ats = [...new Set(ats)].sort((a, b) => b - a);
    if ((axis === "r" ? nr : nc) - ats.length < 1) { toast("마지막 행·열은 지울 수 없습니다"); return false; }
    for (const at of ats) {
      if (el.type === "table") {
        if (axis === "r") { el.rows.splice(at, 1); if (el.rowH && el.rowH.length > at) el.rowH.splice(at, 1); }
        else { el.rows.forEach((r) => r.splice(at, 1)); for (const k of ["colW", "colFont", "align"]) if (el[k] && el[k].length > at) el[k].splice(at, 1); }
        shiftOverlays(el, axis, at, -1);
      } else {
        const ms = tblMerges(el), rows = objRows(el); el.rows = rows;
        if (axis === "r") rows.splice(at, 1); else { rows.forEach((r) => { if (r.cells && r.cells.length > at) r.cells.splice(at, 1); }); if (el.cols && el.cols.length > at) el.cols.splice(at, 1); }
        if (ms.length) setTblMerges(el, NexaTable.shiftMerges(ms, axis, at, -1));
      }
    }
    return true;
  }
  /** 행 높이를 글 양에 맞춤 - 셀마다 숨은 상자로 높이를 재서(글꼴·크기·폭 같게) 행 최대값 + 위아래 여백 */
  function fitRows(el) {
    const { g, nr, nc } = cellGeom(el); if (!nr) return;
    const probe = document.createElement("div"); probe.style.cssText = "position:absolute;left:-9999px;top:0;visibility:hidden;white-space:pre-wrap;word-break:keep-all;overflow-wrap:break-word;line-height:1.4"; document.body.appendChild(probe);
    const mg = Render.tableMerges(g.merge ? { merge: g.merge } : el, nr, nc), heights = [];
    for (let i = 0; i < nr; i++) {
      let hmax = 0;
      for (let j = 0; j < nc; j++) {
        if (mg.skip.has(cellKey(i, j))) continue;
        const c = g.cells[i][j], sz = +c.size || +g.size || 16, pad = c.pad != null ? padOf({ pad: c.pad }) : [0, 14, 0, 14], sp = mg.span.get(cellKey(i, j)) || [1, 1];
        if (sp[0] > 1) continue;  // 세로 병합 셀은 한 행 높이로 치지 않는다
        const w = g.colW.slice(j, j + sp[1]).reduce((a, b) => a + b, 0) - pad[1] - pad[3];
        probe.style.width = Math.max(10, w) + "px"; probe.style.fontSize = sz + "px"; probe.style.fontFamily = Render.css ? "" : ""; probe.style.fontWeight = c.bold ? "700" : "400";
        probe.innerHTML = Render.renderElement({ id: "p", type: "text", x: 0, y: 0, w: Math.max(10, w), h: 10, text: c.text, size: sz, lineHeight: 1.4, font: c.font, ...(c.face ? { face: c.face } : {}) }, 1);
        const box = probe.querySelector(".rs-box"); if (box) { box.style.position = "static"; box.style.height = "auto"; }
        hmax = Math.max(hmax, (box ? box.scrollHeight : sz * 1.4) + pad[0] + pad[2] + 8);
      }
      heights.push(Math.max(Math.round(hmax), 24));
    }
    probe.remove();
    const total = heights.reduce((a, b) => a + b, 0);
    if (el.type === "table") el.rowH = heights; else { const rows = objRows(el); el.rows = rows; rows.forEach((r, i) => { r.h = heights[i]; }); }
    el.h = total;
    toast(`행 높이를 글에 맞췄습니다 - 표 높이 ${total}px (Ctrl+Z 로 되돌리기)`);
  }
  /** 경계 끌기 - 이웃한 두 열(행)의 폭(높이)을 바꾼다(표 전체 크기는 그대로). xs·ys 는 시작 때의 px 경계 */
  function applyBoundary(el, axis, idx, pos, g0) {
    storeLineSizes(el, axis, NexaTable.boundarySizes(axis === "c" ? g0.xs : g0.ys, idx, pos, { min: 16, digits: 1 }));  // 계산은 공용(nexa-table.js)
  }
  /** 열 폭(행 높이) px 배열을 표에 적는다 - 렌더 표 = colW(+ colMode manual · 자동 맞춤이 되돌리지 않게) · rowH, 표 객체 = cols[].w · rows[].h (경계 끌기 · 고르게가 같은 꼴) */
  function storeLineSizes(el, axis, vals) {
    if (axis === "c") { if (el.type === "table") { el.colW = vals; el.colMode = "manual"; } else { el.cols = (el.cols || []).map((c) => (c && typeof c === "object" ? c : { w: c })); while (el.cols.length < vals.length) el.cols.push({ w: 1 }); vals.forEach((v, j) => { el.cols[j].w = v; }); } }
    else if (el.type === "table") el.rowH = vals; else { const rows = objRows(el); el.rows = rows; vals.forEach((v, i) => { if (rows[i]) rows[i].h = v; }); }
  }
  /** 열 너비(행 높이) 고르게 - 고른 셀 범위가 그 방향으로 두 줄 이상이면 그 열(행)만, 아니면 표 전체. 표 폭(높이)은 그대로(공용 NexaTable.evenSizes · 0.1 px).
   *  저장은 경계 끌기와 같은 꼴(storeLineSizes - 열이면 사용자 지정 열 너비) · 열을 바꾼 뒤에는 끌기처럼 행 높이를 글에 다시 맞춘다 */
  function evenLines(el, axis) {
    const { xs, ys } = cellGeom(el), arr = axis === "c" ? xs : ys, n = arr.length - 1, R = cellList().length > 1 ? cellsRange() : null;
    let a = R ? (axis === "c" ? R.c0 : R.r0) : 0, b = R ? (axis === "c" ? R.c1 : R.r1) : n - 1;
    if (b <= a) { a = 0; b = n - 1; }  // 고른 범위가 한 줄뿐이면 표 전체
    if (b <= a) return;
    const sizes = []; for (let k = 0; k < n; k++) sizes.push(Math.round((arr[k + 1] - arr[k]) * 10) / 10);
    snapshot(); storeLineSizes(el, axis, NexaTable.evenSizes(sizes, a, b, { digits: 1 })); afterChange();
    if (axis === "c") setTimeout(refitTables, 0);  // 열 폭이 바뀌면 줄 나눔이 달라진다(경계 끌기와 같다 - 열은 사용자 지정이라 그대로)
    toast(axis === "c" ? "열 너비를 고르게 했습니다 (Ctrl+Z 로 되돌리기)" : "행 높이를 고르게 했습니다 (Ctrl+Z 로 되돌리기)");
  }
  function gutterHtml(el) {  // 표가 고른 상태 - 위쪽 열 띠·왼쪽 행 띠(누르면 열·행 전체 선택), 안쪽 경계 손잡이(끌면 폭·높이)
    if (S.mode !== "edit" || el.locked) return "";
    const { xs, ys, nr, nc } = cellGeom(el), t = 12 / scale, hw = 7 / scale, mb = 10 / scale, off = mb + 4 / scale; let h = "";
    // 이동 - 표 바깥 점선 테두리 띠(10px)와 왼쪽 위 ✥ 손잡이를 끌면 표가 움직인다(표 안은 셀 선택, Alt+끌기도 이동)
    const band = (x, y, w, hh) => `<div class="tmove" title="끌어서 표 이동 (표 안은 셀 선택 · Alt+끌기도 이동)" style="left:${x}px;top:${y}px;width:${w}px;height:${hh}px"></div>`;
    h += band(el.x - mb, el.y - mb, el.w + 2 * mb, mb) + band(el.x - mb, el.y + el.h, el.w + 2 * mb, mb) + band(el.x - mb, el.y, mb, el.h) + band(el.x + el.w, el.y, mb, el.h);
    h += `<div class="tgrip tmove" title="끌어서 표 이동" style="left:${el.x - off - 22 / scale}px;top:${el.y - off - 22 / scale}px;width:${22 / scale}px;height:${22 / scale}px;font-size:${13 / scale}px">✥</div>`;
    for (let j = 0; j < nc; j++) h += `<div class="tgut col${S.cell && S.cell.id === el.id && S.cell.line && S.cell.line[0] === "c" && S.cell.set.has(cellKey(0, j)) ? " on" : ""}" data-c="${j}" title="열 ${j + 1} 선택 (Shift 범위 · Ctrl 더하기) · 고른 열의 띠를 끌면 옮기기" style="left:${el.x + xs[j] + 1}px;top:${el.y - off - t}px;width:${xs[j + 1] - xs[j] - 2}px;height:${t}px"></div>`;
    for (let i = 0; i < nr; i++) h += `<div class="tgut row${S.cell && S.cell.id === el.id && S.cell.line && S.cell.line[0] === "r" && S.cell.set.has(cellKey(i, 0)) ? " on" : ""}" data-r="${i}" title="행 ${i + 1} 선택 (Shift 범위 · Ctrl 더하기) · 고른 행의 띠를 끌면 옮기기" style="left:${el.x - off - t}px;top:${el.y + ys[i] + 1}px;width:${t}px;height:${ys[i + 1] - ys[i] - 2}px"></div>`;
    for (let j = 1; j < nc; j++) h += `<div class="tbnd col" data-c="${j}" title="끌어서 열 폭 조절" style="left:${el.x + xs[j] - hw / 2}px;top:${el.y}px;width:${hw}px;height:${el.h}px"></div>`;
    for (let i = 1; i < nr; i++) h += `<div class="tbnd row" data-r="${i}" title="끌어서 행 높이 조절" style="left:${el.x}px;top:${el.y + ys[i] - hw / 2}px;width:${el.w}px;height:${hw}px"></div>`;
    return h;
  }
  function cellRowCol(op) {  // 서식 줄 - 고른 셀 기준 행·열 삽입·삭제
    const el = selEl(); if (!el || !S.cell) return;
    const cells = cellList(), rs = [...new Set(cells.map((x) => x[0]))], cs = [...new Set(cells.map((x) => x[1]))];
    snapshot();
    if (op === "row+") tableInsert(el, "r", Math.max(...rs) + 1); else if (op === "col+") tableInsert(el, "c", Math.max(...cs) + 1);
    else if (op === "row-") { if (!tableDelete(el, "r", rs)) { HIST.drop(); return; } } else if (op === "col-") { if (!tableDelete(el, "c", cs)) { HIST.drop(); return; } }
    S.cell = null; afterChange();
  }
  function moveCellCursor(el, dr, dc, extend) {
    const [nr, nc] = tblDims(el); const a = S.cell ? S.cell.anchor : [0, 0], cur = S.cell && S.cell.cur ? S.cell.cur : a;
    let r = cur[0] + dr, c = cur[1] + dc;
    if (c >= nc) { c = 0; r++; } if (c < 0) { c = nc - 1; r--; }
    if (r >= nr) { if (dr === 0 && dc > 0) { snapshot(); tableInsert(el, "r", nr); afterChange(); r = nr; } else r = nr - 1; }
    if (r < 0) r = 0;
    const rc = [r, c];
    if (extend) { S.cell = { id: el.id, set: new Set(cellRect(a, rc).map(([x, y]) => cellKey(x, y))), anchor: a, cur: rc }; drawSel(); renderFtb(); renderProps(); }
    else setCells(el, [rc], rc);
    return rc;
  }
  function tableOp(el, op) {  // 표 행·열 더하기·빼기(머리 행·첫 열은 남긴다) - 속성 탭·서식 줄이 같이 쓴다(snapshot·afterChange 는 부르는 쪽)
    if (!el || !isTbl(el)) return;
    if (el.type === "table-obj") { const [nr, nc] = tblDims(el); if (op === "row+") tableInsert(el, "r", nr); else if (op === "row-") tableDelete(el, "r", [nr - 1]); else if (op === "col+") tableInsert(el, "c", nc); else if (op === "col-") tableDelete(el, "c", [nc - 1]); return; }
    const rows = el.rows || [], nc = (rows[0] || []).length;
    if (op === "row+") rows.push(Array.from({ length: nc }, () => ""));
    else if (op === "row-" && rows.length > 2) rows.pop();
    else if (op === "col+") { rows.forEach((r) => r.push("")); if (el.colW) el.colW.push(1); if (el.colFont) el.colFont.push(""); }
    else if (op === "col-" && nc > 1) { rows.forEach((r) => r.pop()); if (el.colW && el.colW.length > nc - 1) el.colW.pop(); if (el.colFont && el.colFont.length > nc - 1) el.colFont.pop(); }
    el.rows = rows;
  }
  function onPropClick(e) {
    const b = e.target.closest("button, [data-sel]"); if (!b) return;
    const el = selEl(), s = slide();
    if (b.dataset.nxLockb && el) { toggleLock(); return; }  // 자물쇠 단추(패널 머리 오른쪽)
    if (b.dataset.sercolor != null && el && el.type === "chart" && window.NexaColor) {  // 차트 계열 색 - 그 계열만(빈 값 = 기본 색 · 실행 취소 한 단계)
      const i = +b.dataset.sercolor, id = el.id;
      NexaColor.open(b, { value: b.dataset.now || "", groups: (S.tokens && S.tokens.groups) || {}, color: (c) => Render.color(c), allowNone: true, noneLabel: "기본 색",
        onPick: (v) => { const x = elById(id); if (!x || x.locked) return; const c = NexaShape.seriesColors(x.colors, i, v || ""); if (JSON.stringify(c) === JSON.stringify(x.colors || null)) return; snapshot(); if (c) x.colors = c; else delete x.colors; afterChange(); } });
      return;
    }
    if (b.dataset.sercolorReset && el && el.type === "chart") { if (!el.colors || el.locked) return; snapshot(); delete el.colors; afterChange(); return; }  // 계열 색 모두 기본으로
    if (b.dataset.bgimg) { slideBgImage(); return; }
    if (b.dataset.bgkind) {  // 배경 종류 - 단색 ← 그라데이션의 첫 색(그림이면 기본) · 그라데이션 ← 지금 단색에서 primary 로 · 그림 = 파일 고르기
      const k = b.dataset.bgkind, cur = Render.bgSpec(s.bg).kind, kind = cur === "image" || cur === "gradient" ? cur : "solid";
      if (k === kind) return;
      if (k === "image") { slideBgImage(); return; }
      snapshot();
      if (k === "solid") { if (kind === "gradient") s.bg = bgStops(s.bg)[0]; else delete s.bg; }
      else s.bg = { gradient: { angle: 90, stops: [typeof s.bg === "string" && s.bg ? s.bg : s.bg && typeof s.bg.color === "string" ? s.bg.color : "surface", "primary"] } };
      afterChange(); return;
    }
    if (b.dataset.sel) {  // 요소 목록: 클릭 = 선택(기준점) · Ctrl/⌘+클릭 = 더하거나 빼기 · Shift+클릭 = 기준점부터 이 요소까지 범위
      const id = b.dataset.sel, order = s.elements.map((x) => x.id);
      // 고른 요소에 따라 위쪽 절이 바뀌어 목록이 위아래로 움직인다 → 다시 그린 뒤 목록이 화면의 같은 자리에 있도록 패널 스크롤을 맞춘다
      const P = $("#tab-props"), before = $("#tab-props .ellist"), top0 = before ? before.getBoundingClientRect().top : null;
      if (e.shiftKey && (S.selAnchor || S.sel) && order.includes(S.selAnchor || S.sel)) {
        const a = order.indexOf(S.selAnchor || S.sel), c = order.indexOf(id), range = order.slice(Math.min(a, c), Math.max(a, c) + 1);
        setSelection([S.selAnchor || S.sel, ...range.filter((x) => x !== (S.selAnchor || S.sel))]);
      } else if (e.ctrlKey || e.metaKey) { toggleSel(id); if (!S.selAnchor) S.selAnchor = id; }
      else { select(id); S.selAnchor = id; }
      const after = $("#tab-props .ellist");
      if (after && top0 != null) {
        const want = P.scrollTop + (after.getBoundingClientRect().top - top0);
        P.scrollTop = want;
        if (P.scrollTop < want - 1) { P.style.paddingBottom = `${Math.ceil(want - P.scrollTop) + 40}px`; P.scrollTop = want; }  // 아래 내용이 모자라면 여백을 늘려 자리를 맞춘다
      }
      return;
    }
    if (b.dataset.lineno && el) { const on = b.dataset.lineno === "1"; mutate((x) => { if (on) delete x.lineNo; else x.lineNo = false; }, (x) => x.type === "code"); return; }
    if (b.dataset.copy === "code" && el) { copyText(el.text || ""); return; }
    const sg = b.closest(".seg");
    if (sg && el) { const ts = editEls((x) => x === el || x.type === el.type); if (!ts.length) return; snapshot(); ts.forEach((x) => setProp(x, sg.dataset.k, b.dataset.v)); afterChange(); return; }  // 묶음 단추 - 잠긴 것은 건너뛴다(editEls)
    if (b.dataset.z && el) { zorder(b.dataset.z); return; }
    if (b.dataset.alg && el) { alignDo(b.dataset.alg); return; }  // 맞춤 줄(공용 alignRow) - 여럿 고름 맞춤은 위치 조정 메뉴의 alignSel 과 같은 결과(토글을 켜면 슬라이드 기준)
    if (b.dataset.nxs === "natural" && el) { imageNatural(el); return; }  // 크기 묶음의 [원래 크기] = 메뉴의 '원래 크기'(배율 100%)
    if (b.dataset.fit === "code" && el) { snapshot(); el.h = Math.round(24 + Render.codeLines(el).length * (el.size || 15) * (el.lineHeight || 1.6)); afterChange(); return; }
    if (b.dataset.conv && el) { snapshot(); convertEl(el, b.dataset.conv); afterChange(); return; }
    if (b.dataset.imgpick && el && el.type === "image") { imagePick(el); return; }
    if (b.dataset.mermaid && el && el.type === "image") { mermaidDialog(el); return; }
    if (b.dataset.flip && el) { const k = "flip" + b.dataset.flip; mutate((x) => { if (x[k]) delete x[k]; else x[k] = true; }, TURNABLE); return; }  // 뒤집기 - 고른 것마다 제자리에서 · 잠긴 것 · 선 · 표는 건너뛴다(TURNABLE · 대상이 없으면 바꾸지 않는다)
    if (b.dataset.tblop && el && isTbl(el)) { snapshot(); tableOp(el, b.dataset.tblop); afterChange(); return; }
    if (b.id === "applyJson" && el) {
      try {
        const nv = JSON.parse($("#elJson").value);
        if (!nv || typeof nv !== "object" || !nv.type) throw new Error("type 필요");
        snapshot(); nv.id = nv.id || el.id; s.elements[s.elements.indexOf(el)] = nv; S.sel = nv.id;
        if (isLine(nv)) Object.assign(nv, Render.lineBox(nv));
        afterChange();
      } catch (err) { toast("JSON 오류: " + err.message); }
      return;
    }
    if (b.dataset.act === "dupEl") dupEl();
    if (b.dataset.act === "ungroup") ungroupSel();
    if (b.dataset.act === "charttbl" && el && el.type === "chart") { openChartTable(el); return; }
    if (b.dataset.act === "tfit" && el && isTbl(el)) { snapshot(); fitRows(el); afterChange(); return; }
    if (b.dataset.act === "tcolauto" && el && el.type === "table") { if (el.colMode === "manual") { snapshot(); delete el.colMode; afterChange(); } refitTables(true); return; }
    if (b.dataset.act === "tcolmanual" && el && el.type === "table") { if (el.colMode !== "manual") { snapshot(); el.colMode = "manual"; afterChange(); } return; }
    if (b.dataset.act === "toobj" && el && el.type === "table") { snapshot(); ensureObj(el, "표 객체로 바꿨습니다 - 표 안을 눌러 셀 서식을 넣을 수 있습니다 (Ctrl+Z 로 되돌리기)"); afterChange(); return; }
    if (b.dataset.act === "totable" && el && el.type === "table-obj") { snapshot(); objToTableEl(el); afterChange(); return; }
    if (b.dataset.act === "delEl") delEl();
    if (b.dataset.act === "reqEl") openMemo({ element: el.id });
  }

  // ---------------------------------------------------------------- 요청 목록(오른쪽 탭) - 목록·카드·후속·기록 창은 nexa-requests.js(RQ). 여기는 슬라이드 쪽 머리(메모 남기기·초안 보내기·필터)
  async function loadReqs() { await RQ.load(); }
  const ST = RQ.ST;
  const reqIdx = (sid) => S.deck.slides.findIndex((x) => x.id === sid) + 1;
  /** 레이아웃 고치기 요청 - 보낼 때 검사 건수(글에 적힘) → 완료 뒤 지금 건수(카드에 덧붙임) */
  function chkDelta(r) {  // 레이아웃 고치기 요청 - 보낼 때 검사 건수(글에 적힘) → 완료 뒤 지금 건수
    const m = /레이아웃 검사 결과를 고쳐 줘 \(검사 (\d+)건\)/.exec(r.text || ""); if (!m || r.status !== "done" || !S.check) return "";
    const now = S.check.issues.filter((x) => x.slide === r.slide).length, b = +m[1];
    return `<div class="hint" style="margin:2px 0 0"><span class="bd ${now < b ? "work" : now > b ? "chk err" : "chk"}" style="margin:0">검사 ${b} → ${now}건${now > b ? " · 늘었음" : now === 0 ? " · 해결" : ""}</span></div>`;
  }
  function renderReqs() { PANEL.render(); }  // 요청 탭 다시 그리기 = 공용 패널(목록 · 필터 · 안내 · 모아 둔 요청 막대만 - 입력 칸은 그대로 둔다)
  const openReqHist = () => RQ.openHist();
  const fuSend = (id) => RQ.fuSend(id);

  // ---------------------------------------------------------------- 레이아웃 검사 (아래 "검사" 탭)
  let chkT = 0;
  function scheduleCheck(ms = 600) { clearTimeout(chkT); chkT = setTimeout(runCheck, ms); }
  async function runCheck() {
    if (!S.id) return;
    const r = await api("GET", `/api/check/${S.id}?gone=ok`); if (!r.ok || (r.data && r.data.gone)) return;  // 예약해 둔 검사 - 그 사이 지워진 덱은 404 가 아니라 {gone:true}
    S.check = r.data; renderCheck(); renderThumbs(); drawChkBox();
  }
  function renderCheck() {
    const C = $("#bp-check"), c = S.check; if (!C) return;
    const cnts = [$("#chkCnt"), $("#chkCnt2")];
    if (!c) { C.innerHTML = `<div class="hint">검사 중…</div>`; cnts.forEach((x) => (x.style.display = "none")); return; }
    const s = slide(), mine = c.issues.filter((x) => s && x.slide === s.id);
    const tot = mine.filter((x) => x.severity !== "INFO").length;  // INFO(대체 텍스트 없음 등)는 목록에만, 건수 배지에는 안 센다
    cnts.forEach((x) => { x.textContent = tot; x.style.display = tot ? "" : "none"; x.style.background = mine.some((i) => i.severity === "ERROR") ? "var(--err)" : "var(--warn)"; x.style.opacity = c.stale ? ".5" : ""; x.title = c.stale ? "지난 검사 결과 - 저장할 때마다 자동 검사를 껐습니다(옵션)" : ""; });  // stale = 자동 검사를 끈 채 저장함(checkSoon) - 흐리게
    const list = S.chkOnlySlide ? mine : c.issues;
    C.innerHTML = (c.stale ? `<div class="hint" style="margin:0 0 4px">지난 검사 결과입니다 - 저장할 때마다 자동 검사를 껐습니다(옵션). [다시 검사]로 새로 봅니다</div>` : "") + `<div class="row" style="margin-top:0"><b>레이아웃 검사</b><span class="hint">덱 전체 ERROR ${c.errors} · WARNING ${c.warnings} · 템플릿 ${esc(c.template || "")} · 최소 ${Object.entries(c.minFontPt).map(([k, v]) => `${k} ${v}pt`).join(" · ")}</span>
      <span class="seg" id="chkFilter" style="margin-left:auto"><button data-v="1" class="${S.chkOnlySlide ? "on" : ""}">이 슬라이드 (${mine.length})</button><button data-v="0" class="${S.chkOnlySlide ? "" : "on"}">전체 (${c.issues.length})</button></span>
      <button class="chip sm" id="chkRun">다시 검사</button>${mine.length ? `<button class="chip sm" id="chkTidy" title="AI 없이 기계적으로 - 슬라이드 밖 요소를 안으로, 글자가 넘치는 상자를 늘린다(자리가 있을 때)">⚒ 자동 정리</button><button class="chip sm" id="chkFix">✨ 세션에 고치기 요청</button>` : ""}</div>
      ${list.length ? list.map((x) => `<div class="chk" data-k="${c.issues.indexOf(x)}"><span class="sev ${x.severity}">${x.severity}</span>
        <b>${x.n}</b> <span class="rule">${esc(x.rule)}</span><div class="msg">${esc(x.message)}</div></div>`).join("") : `<div class="hint">문제 없음.</div>`}`;
  }
  function drawChkBox() {
    $$("#ov .chkbox").forEach((b) => b.remove());
    const x = S.chkBox, s = slide(); if (!x || !s || x.slide !== s.id || !x.box) return;
    const d = document.createElement("div"); d.className = "chkbox";
    Object.assign(d.style, { left: x.box[0] + "px", top: x.box[1] + "px", width: Math.max(4, x.box[2]) + "px", height: Math.max(4, x.box[3]) + "px" });
    $("#ov").appendChild(d);
  }
  function onChkClick(e) {
    if (e.target.id === "chkRun") { S.check = null; renderCheck(); runCheck(); return; }
    if (e.target.id === "chkFix") { aiFix(); return; }
    if (e.target.id === "chkTidy") { autoTidy(); return; }
    const f = e.target.closest("#chkFilter button"); if (f) { S.chkOnlySlide = f.dataset.v === "1"; renderCheck(); return; }
    const it = e.target.closest(".chk"); if (!it || !S.check) return;
    const x = S.check.issues[+it.dataset.k]; const i = S.deck.slides.findIndex((s) => s.id === x.slide);
    if (i < 0) return;
    S.chkBox = x; S.cur = i; S.sel = x.elements && elById(x.elements[0], S.deck.slides[i]) ? x.elements[0] : null;
    renderAll(); revealThumb(S.cur); drawChkBox();
  }

  // ---------------------------------------------------------------- 세션 연결(요청 감시) - SESS(wsession.js)·RQ(nexa-requests.js) 는 위 "세션·요청 관리"에서 만든다
  const agentName = () => RQ.agentName();  // 요청 상대 이름 - 연결된 세션의 에이전트, 연결 없으면 "AI"
  const sessOffNote = () => SESS.offNote();
  function renderSession(st, act) { SESS.render(st, act); }
  function sessMenu(btn) { SESS.menu(btn); }
  function sessStartDlg() { SESS.startDlg(); }
  async function flushReqs(quiet) { await SESS.flush(quiet); }

  // ---------------------------------------------------------------- 아래 패널(노트·개요·검사)
  function setBtab(b) {
    S.btab = b; LS.set("btab", b);
    $$("#bTabs [data-b]").forEach((x) => x.classList.toggle("on", x.dataset.b === b));
    $$("#bottom .bpanel").forEach((p) => p.classList.toggle("on", p.id === "bp-" + b));
    $("#bottom").classList.remove("fold"); LS.set("bfold", "0"); $("#bFold").textContent = "▾";
    setTimeout(fitStage, 0);
  }
  function toggleBottom() { const f = !$("#bottom").classList.contains("fold"); $("#bottom").classList.toggle("fold", f); $("#bFold").textContent = f ? "▴" : "▾"; LS.set("bfold", f ? "1" : "0"); setTimeout(fitStage, 0); }
  function renderNotes() {
    if (!$("#notesChips") || !$("#notesChips").children.length) notesChips();
    const s = slide(), n = s ? s.notes || "" : "";
    if (document.activeElement !== $("#notesTa")) $("#notesTa").value = n;
    notesInfoSync(n);
  }
  function notesInfoSync(n) {  // 아래 탭 배지·패널 제목 옆 글자 수·지우기 칩 표시를 한 번에
    $("#notesInfo").textContent = n ? `· ${n.length}자` : "· 비어 있음";
    if ($("#notesInfo2")) $("#notesInfo2").textContent = n ? `${n.length}자` : "비어 있음";
    if ($("#notesClr")) $("#notesClr").style.display = n ? "" : "none";
  }
  let notesSnap = false, notesT = 0;
  function onNotes() {
    const s = slide(); if (!s) return;
    if (!notesSnap) { snapshot(); notesSnap = true; }
    s.notes = $("#notesTa").value; notesInfoSync(s.notes); S.dirty = true; setStatus("dirty", "저장 대기");
    clearTimeout(notesT); notesT = setTimeout(() => { notesSnap = false; }, 1500);
    scheduleSave();
  }
  function slideTitle(s) {
    const t = s.elements.find((e) => e.role === "title") || s.elements.find((e) => e.type === "text" && (e.size || 20) >= 28);
    return t ? Render.plain(String(t.text || "")).replace(/\n/g, " ") : `(${s.layout || "슬라이드"})`;
  }
  function renderOutline() {
    if (!S.deck) return;
    $("#outlineList").innerHTML = S.deck.slides.map((s, i) => `<div data-i="${i}" class="${i === S.cur ? "on" : ""}"><span class="n">${i + 1}</span><span>${esc(slideTitle(s))}</span>${chgOf(s.id) ? `<span class="bd chg">변경</span>` : ""}<span class="hint" style="margin:0 0 0 auto">${esc(s.layout || "")}</span></div>`).join("");
  }
  function renderCounter() { $("#slideCounter").textContent = S.deck ? `${S.cur + 1} / ${S.deck.slides.length}` : "- / -"; }

  // ---------------------------------------------------------------- 발표
  function present(fromCur) {
    const P = $("#present"); P.classList.add("show");
    S.pIdx = fromCur ? S.cur : 0; S.pStart = Date.now();
    try {  // 발표자 보기(presenter.html)와 쪽 맞추기
      if (S.pch) S.pch.close();
      S.pch = new BroadcastChannel("nexa-present:" + S.id);
      S.pch.onmessage = (e) => { const d = e.data || {}; if (typeof d.goto === "number") { S.pIdx = Math.max(0, Math.min(S.deck.slides.length - 1, d.goto)); renderPresent(); } else if (d.hello) S.pch.postMessage({ idx: S.pIdx }); };
    } catch (e) { S.pch = null; }
    if (P.requestFullscreen) P.requestFullscreen().catch(() => {});
    renderPresent();
  }
  function renderPresent() {
    const s = S.deck.slides[S.pIdx]; if (!s) return;
    inkClear();  // 장이 바뀌면 펜 그림은 지운다
    const st = $("#presentStage"); st.innerHTML = Render.renderSlide(s, S.pIdx + 1);
    const notes = $("#present").classList.contains("notes"), avail = innerHeight * (notes ? 0.64 : 1);
    const k = Math.min(innerWidth / SW, avail / SH);
    st.style.transform = `scale(${k})`; st.style.left = (innerWidth - SW * k) / 2 + "px"; st.style.top = (avail - SH * k) / 2 + "px";
    $("#presentNotes").textContent = s.notes || "(노트 없음)";
    const sec = Math.floor((Date.now() - S.pStart) / 1000);
    $("#presentInfo").textContent = `${S.pIdx + 1} / ${S.deck.slides.length} · ${String(Math.floor(sec / 60)).padStart(2, "0")}:${String(sec % 60).padStart(2, "0")}`;
    if (S.pch) S.pch.postMessage({ idx: S.pIdx });
  }
  function openPresenter() { window.open(`${BASE}/studio/presenter.html?deck=${encodeURIComponent(S.id)}&n=${S.pIdx + 1}`, "nexa-presenter", "width=1100,height=680"); }
  /** 요소 링크(link) - "#3" 은 3번 슬라이드, "#<슬라이드 id>", 그 밖은 주소(새 탭). 발표 화면에서 누르면 */
  /** 발표 화면 이동 - 숨김 슬라이드(hidden)는 건너뛴다. 끝이면 그대로 */
  function pStep(d) {
    const n = S.deck.slides.length; let i = S.pIdx;
    do { i += d; } while (i >= 0 && i < n && S.deck.slides[i].hidden);
    if (i >= 0 && i < n) S.pIdx = i; else S.pIdx = Math.max(0, Math.min(n - 1, S.pIdx));
  }
  /** 문서 안 링크(#번호 · #슬라이드 id - followLink · followEdit 가 이해하는 표기)의 장 번호(1부터) | 0(없는 장) */
  const slideLinkN = (key) => { const n = /^\d+$/.test(key) ? +key : S.deck.slides.findIndex((s) => s.id === key) + 1; return n >= 1 && n <= S.deck.slides.length ? n : 0; };
  /** 링크 칸 · 서식 줄 메뉴에 넣는 값 검사(NexaShape.bindLink · linkWhy 의 check - 0.26.61) - 없는 장이면 까닭 · 주소는 "" */
  const slideLinkWhy = (v) => (v[0] === "#" && !slideLinkN(v.slice(1)) ? `그런 슬라이드가 없습니다: ${v}` : "");
  /** 편집 화면에서 링크 따라가기(Ctrl+클릭) - #번호 · #슬라이드 id 는 그 장으로, 웹 주소 · 메일은 새 탭. 그 밖의 주소(javascript: 등)는 열지 않는다 */
  function followEdit(v) {
    if (v.startsWith("#")) {
      const key = v.slice(1), n = /^\d+$/.test(key) ? +key : S.deck.slides.findIndex((s) => s.id === key) + 1;
      if (n >= 1 && n <= S.deck.slides.length) goSlide(n - 1); else toast(`없는 슬라이드: ${v}`);
      return;
    }
    const u = NexaShape.linkSafe(v); if (u) window.open(u, "_blank", "noopener"); else toast(`열 수 없는 링크: ${v}`);  // 거르기 = 공용(NexaShape.linkSafe - 페이지 · 시트 개체 링크와 같다)
  }
  function followLink(v) {
    if (!v || v === "[object Object]") return false;  // 시트 연결(객체)이 data-link 로 그려진 것은 링크가 아니다
    if (v.startsWith("#")) { const key = v.slice(1); const n = /^\d+$/.test(key) ? +key : S.deck.slides.findIndex((s) => s.id === key) + 1; if (n >= 1 && n <= S.deck.slides.length) { S.pIdx = n - 1; renderPresent(); return true; } toast(`없는 슬라이드: ${v}`); return true; }
    const u = NexaShape.linkSafe(v); if (u) window.open(u, "_blank", "noopener"); else toast(`열 수 없는 링크: ${v}`);  // 주소는 http(s) · mailto 만(javascript: 등은 열지 않는다 - 공용 거르기 · 0.26.61)
    return true;
  }
  function endPresent() { INK.pen = INK.laser = false; $("#present").classList.remove("pen", "laser"); inkClear(); if (S.pch) { try { S.pch.close(); } catch (e) { /* 무시 */ } S.pch = null; } $("#present").classList.remove("show"); if (document.fullscreenElement) document.exitFullscreen().catch(() => {}); goSlide(S.pIdx); }
  function presentKey(e) {
    const k = e.key;
    if (k === "Escape") { endPresent(); return; }
    if (["ArrowRight", "ArrowDown", "PageDown", " ", "Enter"].includes(k)) pStep(1);
    else if (["ArrowLeft", "ArrowUp", "PageUp", "Backspace"].includes(k)) pStep(-1);
    else if (k === "Home") { S.pIdx = -1; pStep(1); } else if (k === "End") { S.pIdx = S.deck.slides.length; pStep(-1); }
    else if (k.toLowerCase() === "n") $("#present").classList.toggle("notes");
    else if ((e.ctrlKey || e.metaKey) && k.toLowerCase() === "p") inkMode("pen");
    else if ((e.ctrlKey || e.metaKey) && k.toLowerCase() === "l") inkMode("laser");
    else if (k.toLowerCase() === "e") inkClear();
    else if (k.toLowerCase() === "p") openPresenter();
    else return;
    e.preventDefault(); renderPresent();
  }

  // ---------------------------------------------------------------- 선택·끌기·크기 조절
  function select(id) { S.sel = id; S.multi = []; S.multiSlide = null; if (S.cell && S.cell.id !== id) S.cell = null; drawSel(); renderProps(); renderFtb(); }
  function setSelection(ids) {  // 여러 요소를 한 번에 고른다(첫 요소가 주 선택)
    ids = ids.filter((id) => elById(id));
    S.sel = ids[0] || null; S.multi = ids.slice(1); S.multiSlide = slide() ? slide().id : null;
    drawSel(); renderProps(); renderFtb();
  }
  function toggleSel(id) {  // Shift/Ctrl+클릭 - 더하거나 뺀다
    setSelection(NexaObjects.pick(selIds(), id, true));  // 규칙은 공용(페이지 · 시트 개체와 같은 함수)
  }
  function toSlide(e) { const r = $("#stage").getBoundingClientRect(); return { x: (e.clientX - r.left) / scale, y: (e.clientY - r.top) / scale }; }
  let drag = null;
  function onDown(e) {
    if (e.button === 1 || (e.button === 0 && spaceDown)) { // 가운데 버튼·스페이스+끌기 = 화면 이동
      const vp = $("#vpEdit"); S.pan = { x: e.clientX, y: e.clientY, l: vp.scrollLeft, t: vp.scrollTop }; document.body.classList.add("panning"); e.preventDefault(); return;
    }
    if (e.button !== 0 || S.editing) return;
    if (S.mode === "draw") { drawDown(e); return; }
    if ((e.ctrlKey || e.metaKey) && !e.shiftKey && !e.altKey && S.mode !== "pick" && !e.target.closest(".hd")) {  // 링크를 Ctrl+클릭 = 이동(시트와 같다) - 링크가 걸린 요소를 선택에 더하려면 Shift+클릭
      const ln = e.target.closest("#stage [data-link]"), lv = ln ? ln.dataset.link : "";
      if (lv && lv !== "[object Object]") { e.preventDefault(); followEdit(lv); return; }  // 시트 연결(객체)은 링크가 아니다
    }
    const hd = e.target.closest(".hd"), p = toSlide(e);
    if (S.mode === "pick") {
      const node = topEl(e.target);
      if (!node) { select(null); closeMemo(); return; }
      select(node.dataset.id); openMemo({ element: node.dataset.id }); e.preventDefault(); return;
    }
    if (S.fmt) {  // 서식 복사 중 - 누른 요소에 적용(빈 곳 = 끝)
      const node = topEl(e.target); e.preventDefault();
      if (!node) { fmtEnd(); return; }
      fmtPasteTo([node.dataset.id]); select(node.dataset.id); return;
    }
    if (hd && !isMulti()) { const el = selEl(); if (!el) return; e._nxMove = el.id; return; }  // 크기 조절 · 선 끝점(p1 · p2)도 공용 배선이(PG-112 ⑧ - 끝점 계산은 attach 의 endRect 훅)
    {  // 표 이동 띠·✥ 손잡이 - 표를 끌어 옮긴다(안쪽은 셀 선택이라 바깥 띠로)
      const mv = e.target.closest(".tmove"), tsel0 = selEl();
      if (mv && tsel0 && isTbl(tsel0) && !isMulti() && !tsel0.locked) { drag = { mode: "move", el: tsel0, els: [tsel0], origs: [clone(tsel0)], orig: clone(tsel0), p0: p, moved: false, before: deckJson() }; e.preventDefault(); return; }
    }
    {  // 표 띠·경계 손잡이(선택 표시 위의 요소) - 행/열 전체 선택 · 경계 끌기
      const gut = e.target.closest(".tgut"), bnd = e.target.closest(".tbnd"), tsel = selEl();
      if ((gut || bnd) && tsel && isTbl(tsel) && !isMulti()) {
        if (bnd) { drag = { mode: "tres", el: tsel, axis: bnd.dataset.c != null ? "c" : "r", idx: +(bnd.dataset.c != null ? bnd.dataset.c : bnd.dataset.r), p0: p, g0: cellGeom(tsel), moved: false, before: deckJson() }; e.preventDefault(); return; }
        const { nr, nc } = cellGeom(tsel), axis = gut.dataset.c != null ? "c" : "r", idx = +(gut.dataset.c != null ? gut.dataset.c : gut.dataset.r);
        const lineCells = (k) => (axis === "c" ? Array.from({ length: nr }, (_, i) => [i, k]) : Array.from({ length: nc }, (_, j) => [k, j]));
        if (e.ctrlKey || e.metaKey) { const set = new Set(S.cell && S.cell.id === tsel.id ? S.cell.set : []); lineCells(idx).forEach(([r, c]) => set.add(cellKey(r, c))); S.cell = { id: tsel.id, set, anchor: lineCells(idx)[0], line: [axis, idx] }; drawSel(); renderFtb(); renderProps(); }
        else if (e.shiftKey && S.cell && S.cell.id === tsel.id && S.cell.line && S.cell.line[0] === axis) { const a = S.cell.line[1], cells = []; for (let k = Math.min(a, idx); k <= Math.max(a, idx); k++) cells.push(...lineCells(k)); S.cell = { id: tsel.id, set: new Set(cells.map(([r, c]) => cellKey(r, c))), anchor: lineCells(a)[0], line: [axis, a] }; drawSel(); renderFtb(); renderProps(); }
        else if (S.cell && S.cell.id === tsel.id && S.cell.line && S.cell.line[0] === axis && S.cell.line[1] === idx && S.cell.set.size === (axis === "c" ? nr : nc)) { drag = { mode: "gutmove", el: tsel, axis, from: idx, to: idx, moved: false, before: deckJson() }; }  // 이미 고른 줄의 띠를 끌면 옮기기
        else { S.cell = { id: tsel.id, set: new Set(lineCells(idx).map(([r, c]) => cellKey(r, c))), anchor: lineCells(idx)[0], line: [axis, idx] }; drawSel(); renderFtb(); renderProps(); drag = { mode: "gutsel", el: tsel, axis, a: idx, moved: false }; }
        e.preventDefault(); return;
      }
    }
    {  // 이미 고른 표 안을 누르면 셀 선택(가장자리 6px 안쪽은 표 이동) - Shift 범위 · Ctrl 더하기/빼기 · 끌면 범위
      const n0 = topEl(e.target), t0 = n0 && !isMulti() && S.sel === n0.dataset.id ? elById(n0.dataset.id) : null;
      if (t0 && isTbl(t0) && !t0.locked && !e.altKey) {  // Alt+끌기는 표 이동
        const rc = cellAt(t0, p), edge = 2 / scale, lx = p.x - t0.x, ly = p.y - t0.y;
        if (rc && lx > edge && ly > edge && lx < t0.w - edge && ly < t0.h - edge) {
          if (e.ctrlKey || e.metaKey) { const set = new Set(S.cell && S.cell.id === t0.id ? S.cell.set : []); const k = cellKey(rc[0], rc[1]); const was = set.has(k); if (was) set.delete(k); else set.add(k); S.cell = { id: t0.id, set, anchor: was ? (S.cell && S.cell.anchor && set.has(cellKey(...S.cell.anchor)) ? S.cell.anchor : ([...set][0] || rc).toString().split(",").map(Number)) : rc }; drawSel(); renderFtb(); renderProps(); }
          else if (e.shiftKey && S.cell && S.cell.id === t0.id) setCells(t0, cellRect(S.cell.anchor, rc), S.cell.anchor);
          else { setCells(t0, [rc], rc); drag = { mode: "cellsel", el: t0, p0: p, a: rc, moved: false }; }
          e.preventDefault(); return;
        }
      }
    }
    const node = topEl(e.target), add = e.shiftKey || e.ctrlKey || e.metaKey;
    if (!node) {  // 빈 곳 - 끌면 범위 선택(Shift/Ctrl 이면 더하기), 그냥 누르면 선택 해제
      drag = { mode: "marquee", p0: p, box: { x: p.x, y: p.y, w: 0, h: 0 }, base: add ? selIds() : [], moved: false };
      e.preventDefault(); return;
    }
    const id = node.dataset.id;
    e._nxMove = id;  // 고르기 · 끌어 옮기기는 공용 배선이(초기화의 NexaObjects.attach)
  }
  function onMove(e) {
    if (S.pan) { const vp = $("#vpEdit"); vp.scrollLeft = S.pan.l - (e.clientX - S.pan.x); vp.scrollTop = S.pan.t - (e.clientY - S.pan.y); return; }
    if (S.drawing && S.drawing.p0) { drawMove(e); return; }
    if (!drag) return;
    if (drag.mode === "tres") { const p = toSlide(e); drag.moved = true; applyBoundary(drag.el, drag.axis, drag.idx, drag.axis === "c" ? p.x - drag.el.x : p.y - drag.el.y, drag.g0); renderCanvas(); drawSel(); return; }
    if (drag.mode === "gutmove") {  // 놓을 자리 = 포인터 위치의 줄(앞/뒤 반으로 나눠)
      const p = toSlide(e), { xs, ys, nr, nc } = cellGeom(drag.el), n = drag.axis === "c" ? nc : nr, arr = drag.axis === "c" ? xs : ys, v = drag.axis === "c" ? p.x - drag.el.x : p.y - drag.el.y;
      let to = n - 1; for (let k = 0; k < n; k++) if (v < (arr[k] + arr[k + 1]) / 2) { to = k; break; }
      if (to !== drag.to || !drag.moved) { drag.moved = true; drag.to = to; drawSel(); const ov = $("#ov"), gap = to <= drag.from ? arr[to] : arr[to + 1]; const d = document.createElement("div"); d.className = "tdrop"; if (drag.axis === "c") Object.assign(d.style, { left: (drag.el.x + gap - 2 / scale) + "px", top: (drag.el.y - 8 / scale) + "px", width: (4 / scale) + "px", height: (drag.el.h + 16 / scale) + "px" }); else Object.assign(d.style, { left: (drag.el.x - 8 / scale) + "px", top: (drag.el.y + gap - 2 / scale) + "px", width: (drag.el.w + 16 / scale) + "px", height: (4 / scale) + "px" }); ov.appendChild(d); }
      return;
    }
    if (drag.mode === "gutsel") { const p = toSlide(e), rc = cellAt(drag.el, p); if (!rc) return; const { nr, nc } = cellGeom(drag.el), k = drag.axis === "c" ? rc[1] : rc[0]; const cells = []; for (let q = Math.min(drag.a, k); q <= Math.max(drag.a, k); q++) { if (drag.axis === "c") for (let i = 0; i < nr; i++) cells.push([i, q]); else for (let j = 0; j < nc; j++) cells.push([q, j]); } S.cell = { id: drag.el.id, set: new Set(cells.map(([r, c]) => cellKey(r, c))), anchor: S.cell.anchor, line: [drag.axis, drag.a] }; drawSel(); return; }
    if (drag.mode === "cellsel") { const rc = cellAt(drag.el, toSlide(e)); if (rc && (rc[0] !== drag.a[0] || rc[1] !== drag.a[1] || drag.moved)) { drag.moved = true; S.cell = { id: drag.el.id, set: new Set(cellRect(drag.a, rc).map(([r, c]) => cellKey(r, c))), anchor: drag.a, cur: rc }; drawSel(); } return; }
    // 수식키는 세 편집기 공통 기준(nexa-objects.js): Shift = 옮길 때 한 축으로 · 크기에서 비율(도형은 유지, 그림 모서리는 풀기) / Ctrl = 격자·안내선 끄기(자유)
    const p = toSlide(e), dx = p.x - drag.p0.x, dy = p.y - drag.p0.y, free = e.ctrlKey || e.metaKey, el = drag.el, o = drag.orig;
    if (!drag.moved && Math.hypot(dx, dy) * scale < 3) return;
    drag.moved = true;
    if (drag.mode === "marquee") {
      drag.box = NexaObjects.marquee(drag.p0, p);
      drawSel(); return;
    }
    if (drag.mode === "move") {  // 잡은 요소 기준으로 격자에 맞춘 이동량을 고른 요소 모두에 - 그 뒤 스마트 가이드(다른 요소·슬라이드 가운데)에 붙인다
      // 이동량 계산은 공용(NexaObjects.moveBy - 페이지 · 시트 개체와 같은 함수): Shift = 더 많이 움직인 축만 → 잡은 요소를 격자에(Ctrl = 1px) → 묶음 상자를 안내선에
      // 목표 = 공용 배선과 같은 함수(slideTargets) · 끌기 시작 때 한 번 모은다 · 옵션 '맞춤 안내선'을 끄면 격자만
      let box = null, targets = null; const gfree = free || !NexaObjects.guidesOn();
      if (!gfree) {
        box = NexaObjects.bounds(drag.origs.map(boxOf)); box = { x: box.x1, y: box.y1, w: box.x2 - box.x1, h: box.y2 - box.y1 };
        if (!drag.gt) drag.gt = NexaObjects.nearTargets(slideTargets(drag.els.map((x) => x.id)), box, 40);
        targets = drag.gt;
      }
      const mv = NexaObjects.moveBy(dx, dy, { shift: e.shiftKey, free: gfree, place: (v) => snap(v, free), anchor: boxOf(o), box, targets, tol: 6 / scale + 2, eps: 0.5 / scale });
      const mx = mv.dx, my = mv.dy;
      drag.guides = mv.lines || [];
      drag.els.forEach((x, i) => {
        const q = drag.origs[i];
        if (isLine(x)) { x.x1 = q.x1 + mx; x.x2 = q.x2 + mx; x.y1 = q.y1 + my; x.y2 = q.y2 + my; Object.assign(x, Render.lineBox(x)); } else { x.x = q.x + mx; x.y = q.y + my; }
        renderElementDom(x);
      });
      drawSel(); drawGuides(drag.guides); renderMarks(); return;
    }
  }
  function onUp() {
    if (S.pan) { S.pan = null; document.body.classList.remove("panning"); return; }
    if (S.drawing && S.drawing.p0) { drawUp(); return; }
    if (!drag) return;
    const d = drag; drag = null;
    if (d.mode === "gutmove") { $$("#ov .tdrop").forEach((x) => x.remove()); if (d.moved && d.to !== d.from && tableMoveLine(d.el, d.axis, d.from, d.to)) { HIST.push("drag", d.before); const k = d.to, [nr, nc] = tblDims(d.el); const list = d.axis === "c" ? Array.from({ length: nr }, (_, i) => [i, k]) : Array.from({ length: nc }, (_, j) => [k, j]); S.cell = { id: d.el.id, set: new Set(list.map(([r, c]) => cellKey(r, c))), anchor: list[0], line: [d.axis, k] }; afterChange(); toast(`${d.axis === "c" ? "열" : "행"}을 ${d.from + 1} → ${d.to + 1} 로 옮겼습니다 (Ctrl+Z 로 되돌리기)`); } else drawSel(); return; }
    if (d.mode === "cellsel" || d.mode === "gutsel") { renderFtb(); renderProps(); return; }
    if (d.mode === "tres" && d.moved && d.axis === "c") setTimeout(refitTables, 0);  // 열 폭이 바뀌면 줄 나눔이 달라진다 - 행 높이를 글에 맞춘다(열은 사용자 지정이라 그대로)
    if (d.mode === "marquee") {
      if (!d.moved) { if (!d.base.length) select(null); else drawSel(); return; }
      const m = d.box, s = slide();  // 상자 안에 완전히 들어간 요소(잠긴 요소 포함 - 이동은 안 됨)
      const { sel: picked, inside } = NexaObjects.marqueePick(d.base, s.elements.map((x) => ({ id: x.id, rect: boxOf(x) })), m);  // 공용 기준 - 완전히 들어간 것만 · 고른 것에 더한다
      setSelection(picked);
      if (inside.length) toast(`${selIds().length}개 선택 - 끌어서 함께 이동, 서식 줄은 고른 요소 모두에 적용`);
      return;
    }
    if (d.moved) { HIST.push("drag", d.before); afterChange(); }
    else if (d.mode === "move" && d.el && selIds().length > 1) select(d.el.id);  // 공용 기준 - 여럿 고른 것 중 하나를 끌지 않고 누르기만 했으면 그것만 남긴다(페이지·시트와 같다)
  }

  // ---------------------------------------------------------------- 글자 직접 편집
  /** 화면에 그려진 그 칸(.rs-cell) - 칸은 행·열 순서로 그려지고 병합에 덮인 칸은 빠진다(render.js elTable) */
  function cellNode(el, rc, mg, nc) {
    const host = $(`#host .rs-el[data-id="${CSS.escape(el.id)}"]`); if (!host) return null;
    let k = 0;
    for (let i = 0; i <= rc[0]; i++) for (let j = 0; j < nc; j++) {
      if (i === rc[0] && j === rc[1]) return mg.skip.has(cellKey(i, j)) ? null : host.querySelectorAll(".rs-cell")[k] || null;
      if (!mg.skip.has(cellKey(i, j))) k++;
    }
    return null;
  }
  /** 표 맞춤 - 이 장의 표를 엔진의 한 기준(scale_fonts.fit_tables · 빌드·검사와 같다)으로 다시 맞춘다: 열 너비 자동인 표(colMode 가 manual 이 아님)는 내용에 맞춰 열을 다시 나누고,
   *  행 높이 = max(지금, 칸의 글 높이) · 늘어난 만큼 아래 요소를 민다. 칸의 글을 고친 뒤 · 열 경계를 끈 뒤 · "열 너비 자동"을 켠 뒤에 부른다.
   *  글을 고치는 중이면 미뤘다가 편집이 끝날 때 하고, 기다리는 사이 장이 바뀌었으면 결과를 버린다(다음 변경 때 다시 맞는다) */
  async function refitTables(say) {
    const s = slide(); if (!s || !(s.elements || []).some((e) => e.type === "table")) return;
    if (S.editing) { S.refitDue = true; return; }
    S.refitDue = false;
    const id = S.id, sent = JSON.stringify(s);
    const r = await api("POST", `/api/fittables/${id}`, { slide: JSON.parse(sent), fontPreset: S.deck.fontPreset });
    if (!r.ok || !r.data || !r.data.changed || !r.data.slide || !Array.isArray(r.data.slide.elements)) { if (say === true && r.ok) toast("이미 내용에 맞습니다"); return; }
    if (S.id !== id || slide() !== s || JSON.stringify(s) !== sent) return;
    if (S.editing) { S.refitDue = true; return; }
    s.elements = r.data.slide.elements; afterChange();
    if (say === true) toast("표를 내용에 맞췄습니다 (Ctrl+Z 로 되돌리기)");
  }
  /** 셀 하나 편집 - 셀 상자 자리에 글 편집기, Tab/Shift+Tab 으로 옆 셀(마지막이면 행 추가), Ctrl+Enter·Esc·바깥 클릭 = 확정 */
  function startCellEdit(el, rc) {
    if (!el || el.locked || S.mode !== "edit" || !isTbl(el)) return;
    const { g, xs, ys, nr, nc } = cellGeom(el); if (rc[0] >= nr || rc[1] >= nc) return;
    const mg = Render.tableMerges(g.merge ? { merge: g.merge } : el, nr, nc), sp = mg.span.get(cellKey(rc[0], rc[1])) || [1, 1];
    const cell = g.cells[rc[0]][rc[1]], raw = el.type === "table" ? String((el.rows[rc[0]] || [])[rc[1]] ?? "") : cellVal((objRows(el)[rc[0]] || { cells: [] }).cells[rc[1]]);
    const bx = el.x + xs[rc[1]], by = el.y + ys[rc[0]], bw = xs[Math.min(nc, rc[1] + sp[1])] - xs[rc[1]], bh = ys[Math.min(nr, rc[0] + sp[0])] - ys[rc[0]];
    setCells(el, [rc], rc);
    const ed = document.createElement("div"); ed.className = "editor cell"; ed.setAttribute("contenteditable", "plaintext-only");
    if (ed.contentEditable !== "plaintext-only") ed.setAttribute("contenteditable", "true");
    const sz = +cell.size || +g.size || 16, mono = cell.font === "mono", lh = Math.round(sz * 1.4);
    // flex 로 세로 가운데를 맞추면 빈 상자에서 Chrome 이 캐럿을 여백 밖(왼쪽 끝)에 그린다(사용자 지적) - 블록으로 두고 위 여백을 계산해 맞춘다
    const pad = cell.pad != null ? (typeof cell.pad === "number" ? [cell.pad, cell.pad, cell.pad, cell.pad] : [...cell.pad, 0, 0, 0, 0].slice(0, 4)) : [0, 14, 0, 14];
    const lines = raw ? raw.split("\n").length : 1, th = lh * lines, va = cell.valign || "middle";
    let pt = va === "top" ? pad[0] : Math.max(pad[0], va === "bottom" ? bh - th - pad[2] : (bh - th) / 2), pl = pad[3], pr = pad[1];
    // 보기와 같은 자리·같은 글꼴: 그려진 칸에서 글꼴·줄 높이·글 상자의 자리를 그대로 가져온다(전에는 맑은 고딕 고정 · 줄 높이 반올림 · 줄 수를 \n 으로만 세어
    //   줄이 넘어간 글은 편집 상자에서 아래로 밀리고 줄 나눔도 달랐다 - 사용자 지적 2026-11-29). 그려진 칸을 못 찾으면 위 계산 그대로
    const view = cellNode(el, rc, mg, nc), vct = view && view.querySelector(".rs-ct"), vcs = view ? getComputedStyle(view) : null;
    let up = 0;  // 글이 칸보다 커서 위로 넘쳐 있으면(가운데·아래 맞춤) 편집 상자도 그만큼 위에서 시작한다 - 보기와 같은 자리
    if (vct) { const a = view.getBoundingClientRect(), b = vct.getBoundingClientRect(), top = (b.top - a.top) / scale; up = Math.min(0, top); pt = Math.max(0, top); pl = Math.max(0, (b.left - a.left) / scale); pr = Math.max(0, (a.right - b.right) / scale); }
    Object.assign(ed.style, { left: bx + "px", top: by + up + "px", width: bw + "px", minHeight: bh - up + "px", fontSize: sz + "px", lineHeight: vcs ? vcs.lineHeight : lh + "px", padding: `${pt}px ${pr}px ${pad[2]}px ${pl}px`, display: "block", textAlign: cell.align || "left",
      fontFamily: vcs ? vcs.fontFamily : mono ? "Consolas, 'Malgun Gothic', monospace" : "'Malgun Gothic', sans-serif", fontWeight: cell.bold ? "700" : "", fontStyle: cell.italic ? "italic" : "" });
    ed.textContent = raw; ed.spellcheck = true;
    $("#stage").appendChild(ed);
    const rich = window.NexaText ? richEdit(ed, raw) : null;  // 표 칸의 글도 보이는 서식으로 고친다(글 요소와 같은 편집기 - PG-108)
    // 글이 늘고 줄면 세로 맞춤(가운데·아래)을 따라간다 - 처음 자리는 보기와 같고, 그 뒤로는 글 높이가 바뀐 만큼만 옮긴다
    const edH = () => { const r = document.createRange(); r.selectNodeContents(ed); return r.getBoundingClientRect().height / scale; };
    const th0 = edH(), pt0 = pt;
    const place = () => { if (va === "top" || !ed.isConnected) return; ed.style.paddingTop = Math.max(pad[0], pt0 - (edH() - th0) * (va === "bottom" ? 1 : 0.5)) + "px"; };
    ed.addEventListener("input", place); ed.addEventListener("nt-change", place);
    S.editing = { el, ed, before: deckJson(), cell: rc, rich, sid: slide().id };
    drawSel(); renderFtb(); ed.focus();
    const rg = document.createRange(); rg.selectNodeContents(ed); const sel = getSelection(); sel.removeAllRanges(); sel.addRange(rg);
    ed.addEventListener("keydown", (e) => {
      e.stopPropagation();
      if (findKey(e)) return;
      if (e.key === "Escape" || (e.key === "Enter" && (e.ctrlKey || e.metaKey))) { e.preventDefault(); endEdit(true); }
      else if (e.key === "Tab") { e.preventDefault(); const cur = S.editing && S.editing.el; endEdit(true); const el2 = elById(el.id); if (el2) { const next = moveCellCursor(el2, 0, e.shiftKey ? -1 : 1); startCellEdit(el2, next); } }
      else if (e.key === "Enter" && ed.contentEditable === "true" && !rich) { e.preventDefault(); document.execCommand("insertText", false, "\n"); }
    });
    ed.addEventListener("blur", (e) => { if (window.NexaColor && NexaColor.busy()) return; if (rich && rsizeFocus(e.relatedTarget, ed)) return; endEdit(true); });  // 색 고르기 창(직접 고르기) · 서식 줄 크기 칸(고른 글자 크기)이 초점을 가져간 동안은 편집을 끝내지 않는다
  }
  /** 글 요소 편집을 공용 글 편집 엔진(nexa-text - 페이지 편집기와 같은 것)으로: 표기(**굵게** 등)를 보이는 서식으로 고치고 Ctrl+B·I·U 가 듣는다.
   *  덱에는 전과 같은 표기 글로 적는다 - 손대지 않은 줄은 원래 표기 그대로(다시 적으며 표기가 달라져 헛저장이 나지 않게) (PG-108) */
  function richEdit(ed, raw) {
    const T = NexaText; let seq = 0;
    const lines = String(raw).split("\n"), blank = () => ({ id: "l" + (++seq), type: "p", runs: [] });
    const st = { undo: [], redo: [], blocks: lines.map((ln) => ({ id: "l" + (++seq), type: "p", runs: T.fromPairs(Render.runs(ln)) })) };
    const orig = new Map(st.blocks.map((b, k) => [b.id, { line: lines[k], key: JSON.stringify(b.runs) }]));
    ed.textContent = "";
    st.ed = T.mount(ed, {
      get: () => st.blocks, newId: () => "l" + (++seq), color: (c) => Render.color(c),
      onSelect: (x) => {
        const F = document.getElementById("ftb"); if (F && window.NexaFormat && F.querySelector("[data-mark]")) NexaFormat.sync(F, x.marks);
        const s = st.ed && st.ed.selection && st.ed.selection(); if (s) st.lastSel = s;  // 크기 칸에 초점이 가면 글 선택이 빠진다 - 마지막 선택에 건다(page.js lastTxtSel 과 같다)
        const zi = F && F.querySelector('.nx-size [data-f="rsize"]') && F.querySelector(".nx-size .nx-size-in"); if (zi && document.activeElement !== zi) zi.value = x.marks && x.marks.size ? x.marks.size : "";
      },
      set: (bs) => { st.undo.push(st.blocks); st.redo = []; st.blocks = bs.length ? bs : [blank()]; setTimeout(() => ed.dispatchEvent(new Event("nt-change")), 0); },
      undo: () => { if (st.undo.length) { st.redo.push(st.blocks); st.blocks = st.undo.pop(); st.ed.refresh(); } },
      redo: () => { if (st.redo.length) { st.undo.push(st.blocks); st.blocks = st.redo.pop(); st.ed.refresh(); } },
      // 고른 글 복사 - 서식(기울임 · 굵게 · 밑줄 · 색 …)을 HTML 로 · 표기를 막은 폭 없는 글자는 빼고(PG-175 - 전에는 브라우저 기본 복사). 색 토큰은 #hex 로
      richCopy: (part) => (window.NexaClip && NexaClip.slideCopy ? NexaClip.slideCopy(part, (v) => { if (typeof v !== "string") return null; if (/^#[0-9a-f]{6}/i.test(v)) return v.slice(0, 7).toUpperCase(); const c = Render.color(v, "?"); return /^#[0-9a-f]{6}$/i.test(String(c)) ? String(c).toUpperCase() : null; }) : null),
      // 글 편집 중 붙여넣기(Ctrl+V)의 서식 있는 HTML(슬라이드 · 페이지 · Word · 웹의 글) → 캔버스에 붙일 때와 같은 F8 길(NexaClip.htmlSlideText - 슬라이드 글 표기)로 줄마다 문단(PG-182).
      //   표기 → runs 는 화면의 표기 해석(Render.runs) 그대로 · 표기를 막은 글자(별 뒤 U+200A · U+200B)는 fromPairs 가 run 글에서 뺀다(PG-174 · PG-183 - 다시 적을 때 toMarkup 이 Render.markEsc 로 다시 막는다).
      //   요소 수준 서식(글 전체가 한 색 · 제목 = 굵게)은 그 줄 run 에(맞춤은 편집 중에 옮길 자리가 없어 뺀다). 표 · 그림만 · Excel · 서식 없는 HTML · 글로 붙여넣기(Ctrl+Shift+V) = null(전처럼 글)
      pasteHtml: (html) => {
        if (!html || !window.NexaClip || !NexaClip.htmlSlideText || (NexaClip.asText && NexaClip.asText())) return null;
        const st = NexaClip.htmlSlideText(html); if (!st || !st.rich) return null;
        const list = String(st.text).split("\n").map((ln) => ({ id: "l" + (++seq), type: "p",
          runs: T.fromPairs(Render.runs(ln)).map((r) => ({ ...r, ...(st.bold ? { b: true } : {}), ...(st.color && !r.c ? { c: st.color } : {}) })).filter((r) => r.t) }));
        return list.some((b) => b.runs.length) ? list : null;
      },
    });
    /** 지금 글 → {text: 표기 글, lossy: 표기로 못 적어 빠진 서식이 있다} */
    st.text = () => {
      // 편집 상자의 DOM 이 모델과 어긋났으면(밖에서 글을 통째로 넣은 경우) 보이는 글을 그대로 쓴다 - 전의 방식
      if ([...ed.children].map((c) => (c.dataset && c.dataset.id) || "").join() !== st.blocks.map((b) => b.id).join()) return { text: ed.innerText.replace(/\r/g, "").replace(/\n$/, ""), lossy: false };
      const out = []; let lossy = false;
      for (const b of st.blocks) {
        const o = orig.get(b.id);
        if (o && o.key === JSON.stringify(b.runs)) { out.push(o.line); continue; }
        for (const part of T.splitLines(b.runs)) { const clean = T.markupRuns(part), m = T.toMarkup(clean); if (JSON.stringify(T.fromPairs(Render.runs(m))) !== JSON.stringify(clean)) lossy = true; out.push(m); }
      }
      if (out.length > 1 && out[out.length - 1] === "") out.pop();
      return { text: out.join("\n"), lossy };
    };
    return st;
  }
  function startEdit(el) {
    if (!el || el.locked || S.mode !== "edit") return;
    if (isTbl(el) && S.cell && S.cell.id === el.id && S.cell.anchor) return startCellEdit(el, S.cell.anchor);
    let raw;
    if (TEXTY.has(el.type) || el.type === "code" || el.type === "plan") raw = el.text || "";
    else if (el.type === "bullets") raw = bulletsToText(el.items);
    else if (el.type === "table") raw = tableToText(el.rows);
    else if (el.type === "table-obj") raw = objRowsText(el);
    else return;
    const b = boxOf(el), ed = document.createElement("div");
    ed.className = "editor"; ed.setAttribute("contenteditable", "plaintext-only");
    if (ed.contentEditable !== "plaintext-only") ed.setAttribute("contenteditable", "true");
    const mono = el.type === "code" || el.type === "plan" || Render.fontRole(el.font) === "mono";
    // 편집 상자의 글꼴 = 화면에 그려진 그 요소의 글꼴(글꼴 세트 · 역할 · 템플릿에서 온 것 그대로 - 전에는 맑은 고딕 고정이라 전용 글꼴 세트에서 보기와 달랐다 · engine-request #30).
    //   그려진 요소의 첫 글자가 놓인 자리에서 글꼴 이름을 읽고, 굵기는 요소의 bold(낱말에만 걸린 굵게가 전체에 번지지 않게). 못 찾으면 전처럼
    const drawn = $(`#host .rs-el[data-id="${CSS.escape(el.id)}"]`), dbox = drawn && (drawn.querySelector(".rs-box") || drawn);
    let dfont = "", dweight = "";
    if (dbox) {
      const tw = document.createTreeWalker(dbox, NodeFilter.SHOW_TEXT, { acceptNode: (n) => (n.nodeValue.trim() ? NodeFilter.FILTER_ACCEPT : NodeFilter.FILTER_SKIP) }), first = tw.nextNode();
      dfont = getComputedStyle(first && first.parentElement ? first.parentElement : dbox).fontFamily; dweight = el.bold ? "700" : getComputedStyle(dbox).fontWeight;  // 요소 전체가 굵게(bold)면 편집 상자도 굵게
    }
    Object.assign(ed.style, { left: b.x + "px", top: b.y + "px", minWidth: Math.max(80, b.w) + "px", minHeight: Math.max(24, b.h) + "px",
      fontSize: (el.size || 20) + "px", lineHeight: (el.lineHeight || 1.4), fontFamily: dfont || (mono ? "Consolas, 'Malgun Gothic', monospace" : "'Malgun Gothic', sans-serif"), fontWeight: dweight || "" });
    ed.textContent = raw; ed.spellcheck = true; ed.lang = document.documentElement.lang || "ko";
    $("#stage").appendChild(ed);
    if (TEXTY.has(el.type) && (el.wrap === undefined ? el.type === "text" || el.type === "rect" : el.wrap) && PREF("overflowHint")) {  // 입력 중 넘침 예상(상자 높이 대비) - 차단하지 않고 알려만 준다 · 옵션 overflowHint 를 끄면 재지 않는다
      const ov = document.createElement("div"); ov.className = "ovwarn"; ov.style.left = b.x + "px"; ov.style.top = (b.y + Math.max(24, b.h)) + "px"; $("#stage").appendChild(ov);
      const chk = () => { const over = ed.scrollHeight - 4 - Math.max(24, b.h); ov.textContent = over > 2 ? `넘침 예상 +${Math.round(over)}px - 상자를 늘리거나 글을 줄이세요` : ""; ov.style.display = over > 2 ? "" : "none"; };
      ed.addEventListener("input", chk); ed.addEventListener("nt-change", chk); chk();
    }
    const rich = window.NexaText && TEXTY.has(el.type) ? richEdit(ed, raw) : null;  // 글·도형의 글은 보이는 서식으로 고친다(코드·글머리·표 전체는 전처럼 원문)
    S.editing = { el, ed, before: deckJson(), rich, sid: slide().id };
    drawSel(); renderFtb(); ed.focus();
    const rg = document.createRange(); rg.selectNodeContents(ed); const sel = getSelection(); sel.removeAllRanges(); sel.addRange(rg);
    ed.addEventListener("keydown", (e) => {
      e.stopPropagation();
      if (findKey(e)) return;
      if (e.key === "Escape" || (e.key === "Enter" && (e.ctrlKey || e.metaKey))) { e.preventDefault(); endEdit(true); }
      else if (e.key === "Enter" && ed.contentEditable === "true" && !rich) { e.preventDefault(); document.execCommand("insertText", false, "\n"); }
    });
    ed.addEventListener("blur", (e) => { if (window.NexaColor && NexaColor.busy()) return; if (rich && rsizeFocus(e.relatedTarget, ed)) return; endEdit(true); });  // 색 고르기 창(직접 고르기) · 서식 줄 크기 칸(고른 글자 크기)이 초점을 가져간 동안은 편집을 끝내지 않는다
  }
  /** 글 편집 중 서식 줄 크기 칸(.nx-size)으로 초점이 갔는가 - 그렇다면 편집을 이어 가고, 크기 칸에서 편집 상자 · 크기 칸이 아닌 곳으로 나가면 그때 끝낸다 */
  function rsizeFocus(to, ed) {
    const w = to && to.closest && to.closest("#ftb .nx-size"); if (!w) return false;
    if (!w.__rsz) {
      w.__rsz = true;
      w.addEventListener("focusout", () => setTimeout(() => {
        const a = document.activeElement;
        if (S.editing && S.editing.ed === ed && a !== ed && !(a && a.closest && a.closest("#ftb .nx-size"))) endEdit(true);
      }, 0));
    }
    return true;
  }
  /** 글 편집 중 고른 글자에 크기(pt - 빈 값 = 벗김 · 상자 크기) - 선택이 크기 칸으로 빠졌으면 마지막 글 선택에. 건 뒤 편집 상자로 초점을 돌린다 */
  function richSize(v) {
    const E = S.editing; if (!E || !E.rich) return;
    const r = E.rich.ed, pt = +v > 0 ? Math.max(4.5, Math.min(300, +v)) : null, s = r.selection && r.selection();
    if (!s && E.rich.lastSel && r.setMarkAt) r.setMarkAt(E.rich.lastSel.a, E.rich.lastSel.f, "size", pt); else r.setMark("size", pt);
    if (document.activeElement !== E.ed) E.ed.focus();
  }
  /** 글 · 표 칸 편집 중의 Ctrl+F · Ctrl+H - 편집 상자가 키를 모두 막아 문서 단축키에 닿지 않았다(브라우저 찾기가 떴다).
   *  고른 글을 먼저 읽고 → 편집을 끝내(고친 글이 덱에 들어간 뒤) → 찾기 창을 그 글로 연다. 처리했으면 true */
  function findKey(e) {
    const k = String(e.key || "").toLowerCase();
    if (!(e.ctrlKey || e.metaKey) || e.shiftKey || e.altKey || (k !== "f" && k !== "h" && k !== "s")) return false;
    e.preventDefault();
    if (k === "s") { endEdit(true); save(); return true; }  // 편집 중 Ctrl+S - 고친 글을 덱에 넣고 저장(전에는 편집 상자가 키를 막아 저장도 안 되고 브라우저 저장 창이 떴다)
    const picked = String((window.getSelection && window.getSelection()) || "");
    endEdit(true); openFind(picked, k === "h");
    return true;
  }
  function endEdit(commit) {
    const E = S.editing; if (!E) return;
    S.editing = null; $$("#stage .ovwarn").forEach((x) => x.remove());
    if (S.refitDue) setTimeout(refitTables, 0);  // 글을 고치는 동안 미뤄 둔 표 맞춤
    const R0 = E.rich ? E.rich.text() : null;
    if (E.rich) E.rich.ed.destroy();
    const t = R0 ? R0.text : E.ed.innerText.replace(/\r/g, "").replace(/\n$/, "");
    if (R0 && R0.lossy && commit) toast("일부 서식은 슬라이드 글에서 적을 수 없어 빠졌습니다(굵게와 기울임만 겹친 글 · 낱말 가운데의 기울임 등)", 5000);
    E.ed.remove();
    // 글을 고치는 사이 병합 저장(다른 창·AI 의 저장과 합침)이 끝나면 S.deck 이 새 객체가 된다 - 처음 잡은 요소(E.el)는 버려진 문서의 것이라
    // 거기에 쓰면 친 글이 사라진다. 지금 문서에서 같은 장·같은 id 의 요소를 다시 찾아 쓴다(지워졌으면 쓰지 않고 알린다)
    let el = E.el;
    if (!S.deck.slides.some((x) => x.elements.includes(el))) {
      const s2 = S.deck.slides.find((x) => x.id === E.sid);
      el = s2 && s2.elements.find((x) => x.id === E.el.id && x.type === E.el.type);
      if (!el) { if (commit) toast("고치는 사이 이 요소가 다른 저장으로 없어져 글을 넣지 못했습니다", 5000); drawSel(); renderFtb(); return; }
    }
    if (commit && E.cell) {  // 셀 하나
      const [r, c] = E.cell, old = el.type === "table" ? String((el.rows[r] || [])[c] ?? "") : cellVal((objRows(el)[r] || { cells: [] }).cells[c]);
      if (t !== old) { HIST.push("text", E.before); if (el.type === "table") { while (el.rows.length <= r) el.rows.push([]); el.rows[r][c] = t; } else objCell(el, r, c).v = t; afterChange(); refitTables(); return; }
    } else if (commit) {
      const old = el.type === "bullets" ? bulletsToText(el.items) : el.type === "table" ? tableToText(el.rows) : el.type === "table-obj" ? objRowsText(el) : el.text || "";
      if (t !== old) {
        HIST.push("text", E.before);
        if (el.type === "bullets") el.items = textToBullets(t); else if (el.type === "table") el.rows = textToTable(t); else if (el.type === "table-obj") setObjRowsText(el, t); else el.text = t;
        afterChange(); if (el.type === "table") refitTables(); return;
      }
    }
    drawSel(); renderFtb();
  }

  // ---------------------------------------------------------------- 요소·슬라이드 조작
  function newElId(s) { let n = s.elements.length + 1; while (s.elements.some((e) => e.id === "e" + String(n).padStart(2, "0"))) n++; return "e" + String(n).padStart(2, "0"); }
  function newSlideId() { let n = S.deck.slides.length + 1; while (S.deck.slides.some((s) => s.id === "s" + String(n).padStart(2, "0"))) n++; return "s" + String(n).padStart(2, "0"); }
  function delEl() {
    const s = slide(), els = selEls().filter((x) => !x.locked); if (!els.length) return;
    snapshot(); for (const el of els) s.elements.splice(s.elements.indexOf(el), 1); S.sel = null; S.multi = []; afterChange();
    if (els.length > 1) toast(`요소 ${els.length}개 삭제 (Ctrl+Z 로 되돌리기)`);
  }
  function dupEl(src, off) {  // src = 붙여넣기(복사한 요소 하나 또는 여러 개), 없으면 지금 선택 · off = 원본에서 떨어질 거리(기본 16 = 격자 두 칸 · 거듭 붙이면 16 × n)
    const s = slide(), list = src ? (Array.isArray(src) ? src : [src]) : selEls().filter((x) => !x.locked); if (!s || !list.length) return;  // 고른 것 복제 - 잠긴 요소는 뺀다(페이지 개체 · 시트 그림과 같다)
    snapshot(); const ids = [];
    for (const el of list) {
      const c = clone(el); c.id = newElId(s); delete c.locked;
      const d = off || 16; if (isLine(c)) { c.x1 += d; c.x2 += d; c.y1 += d; c.y2 += d; Object.assign(c, Render.lineBox(c)); } else { c.x += d; c.y += d; }
      s.elements.push(c); ids.push(c.id);
    }
    S.sel = ids[0]; S.multi = ids.slice(1); S.multiSlide = s.id; afterChange();
    return ids;
  }
  // ---- 개체 클립보드의 공용 모형(nexa-clip.js) - 슬라이드 요소 ↔ 다른 화면(페이지 · 시트)
  const clipCell = (c) => Render.plain(cellVal(c));  // 칸 값 - 글 또는 { v, … }(서식이 있는 칸)
  /** 표 요소(table · table-obj · plan-table) → 글 격자. plan-table = columns(머리 글) + rows[{ cells, … }] */
  function clipRows(x) {
    const row = (r) => (Array.isArray(r) ? r : (r && r.cells) || []).map(clipCell);
    if (x.type === "plan-table") return [(x.columns || []).map((c) => clipCell(c && typeof c === "object" ? c.label || c.key || "" : c)), ...(x.rows || []).map(row)];
    return (x.rows || []).map(row);
  }
  /** 밖에서 온 글을 요소의 글로 - 슬라이드 서식 표기(** == __ ~~ [[ ]] ^{ } _{ } *기울임* {page})로 읽히지 않게 한다.
   *  별(*) 뒤에는 아주 좁은 공백(U+200A)을 둔다 - 기울임 표기는 '별 바로 뒤가 공백이 아닐 때'만 읽히고, 폭 없는 공백(U+200B)은 공백으로 치지 않아 `*\u200b*` 가 기울임으로 읽힌다(별이 사라짐).
   *  나머지 겹친 표기 문자(== __ ~~ [[ ]] ^{ _{)와 {page} 는 사이에 폭 없는 공백을 끼운다. render.js MARK · common._MARK 양쪽에서 같은 결과다.
   *  규칙은 Render.markEsc 하나(PG-183) - 뒤의 사본은 Render 없이 이 줄만 떼어 도는 단위 검사용(slide_cells_check) */
  const rawText = (t) => (typeof Render !== "undefined" && Render.markEsc ? Render.markEsc(t) : String(t == null ? "" : t).replace(/\*/g, "*\u200a").replace(/(=(?==)|_(?=[_{])|~(?=~)|\[(?=\[)|\](?=\])|\^(?=\{))/g, "$1\u200b").replace(/\{page\}/g, "{\u200bpage}"));
  /** 요소의 글 - 복사할 때 text/plain 으로 · 다른 화면에 글 상자로(서식 표기 ** == 는 벗긴다) */
  function elPlain(x) {
    if (!x) return "";
    if (x.type === "bullets") { const out = [], walk = (list, lvl) => (list || []).forEach((it) => { const o = it && typeof it === "object"; out.push("  ".repeat(lvl) + Render.plain(String(o ? it.text || "" : it))); if (o) walk(it.sub, Math.min(lvl + 1, BUL_MAX)); }); walk(x.items, 0); return out.join("\n"); }
    if (["table", "table-obj", "plan-table"].includes(x.type)) return clipRows(x).map((r) => r.map((c) => c.replace(/[\t\n]/g, " ")).join("\t")).join("\n");
    if (x.type === "group") return (x.children || []).map(elPlain).filter(Boolean).join("\n");
    if (x.type === "code" || x.type === "plan") return String(x.text || "");
    if (x.type === "image") return String(x.alt || "");
    return x.text ? Render.plain(String(x.text)) : "";
  }
  /** 다른 작업 공간에서 복사한 요소(사본)의 그림 주소 자리 · 다른 덱 연결(NexaClip.moveIn 꼴 - F5). 묶음 안까지 본다.
   *  그림 = image 요소의 src(못 가져오면 그 요소만 뺀다) · 연결 = 시트 연결 link 객체({ deck, tab, range, as } - 값은 남긴다). 글 링크(https://… · #s07)는 그대로 */
  function elAssets(list) {
    const pics = [], links = [];
    // up = 이 요소를 가진 묶음이 비었는지 보는 함수 - 자식 그림을 모두 못 가져와 빈 묶음이 되면 묶음째 뺀다(자식이 하나라도 남으면 유지)
    const walk = (x, arr, up) => {
      if (!x || typeof x !== "object") return;
      if (x.type === "group" && Array.isArray(x.children)) { const empty = () => { if (x.children.length) return; const i = arr.indexOf(x); if (i >= 0) { arr.splice(i, 1); if (up) up(); } }; for (const c of x.children) walk(c, x.children, empty); }
      if (x.type === "image" && x.src) pics.push({ src: x.src, set: (v) => { x.src = v; }, drop: () => { const i = arr.indexOf(x); if (i >= 0) { arr.splice(i, 1); if (up) up(); } } });
      if (x.link && typeof x.link === "object") links.push({ cut: () => { delete x.link; } });
    };
    for (const x of list || []) walk(x, list, null);
    return { pics, links };
  }
  /** 요소들 → 공용 모형(px · 색은 #RRGGBB · 자리는 묶음 상자 기준). 묶음은 풀고(자식은 묶음 상자 기준 좌표) · 바꿀 수 없는 종류(차트 · 아이콘 · 도형 25종 …)는 other */
  function elPortable(els) {
    // 색 → #RRGGBB | null - 토큰은 풀고 · 반투명(#RRGGBBAA)은 색만 · 그라데이션은 첫 색 · 모르는 값은 null(Render.color 는 모르는 값을 검정으로 돌려준다)
    const hex = (v) => {
      if (!v) return null;
      if (typeof v === "object") { const g = v.gradient || v, st = g && Array.isArray(g.stops) ? g.stops[0] : null; return st ? hex(typeof st === "string" ? st : Array.isArray(st) ? st[1] : st.c || st.color) : null; }  // 그라데이션 { gradient: { angle, stops: [[자리, 색, (불투명도)], …] | [색, …] } } - 첫 색
      if (typeof v !== "string") return null;
      if (/^#[0-9a-f]{6}([0-9a-f]{2})?$/i.test(v)) return v.slice(0, 7).toUpperCase();
      const c = Render.color(v, "?"); return c === "?" ? null : c;
    };
    const out = [], absUrl = (src) => { try { return new URL((window.RENDER_BASE || "/") + src, location.href).href; } catch (e) { return ""; } };
    // 글꼴 역할 → 설치된 글꼴 이름(ff = 영문 · ffe = 한글이 다를 때만) - 다른 프로그램에 붙였을 때 같은 글꼴로 보이게
    const ffOf = (role, face) => { const f = Render.fontFace(face); if (f) return { ff: f }; try { const n = Render.fontNames(role); return n.latin ? { ff: n.latin, ...(n.ea && n.ea !== n.latin ? { ffe: n.ea } : {}) } : {}; } catch (e) { return {}; } };  // 글꼴 이름(face)이 있으면 그 이름 하나
    // 글의 서식 → rich(페이지 블록 꼴 - 페이지 → 슬라이드와 같은 필드 · F6 ③). 줄 = 문단 · 줄 안 표기는 Render.runs 로 풀어 run 서식(b i u s sup sub c hl link)으로 ·
    // 요소 단위 크기 · 굵게 · 글자색은 run 마다 · 맞춤은 문단에(pill · ellipse 는 화면처럼 가운데). 색 토큰은 #hex 로(못 풀면 뺌). 글 링크는 https · mailto 만(슬라이드 번호 #3 은 페이지에 뜻이 없다).
    // 표기를 막은 글자(rawText - 별 뒤 U+200A · 겹친 표기 사이 U+200B)와 기울임 앞뒤의 폭 없는 빈칸은 run 에 남기지 않는다(PG-175)
    const richOf = (x) => (typeof x.text === "string" && Render.runs ? NexaClip.slideRich(x.text, { align: x.align || (x.type === "pill" || x.type === "ellipse" ? "center" : ""), ...(x.size ? { size: Math.round(x.size * 0.75 * 2) / 2 } : {}), bold: boldOf(x), color: hex(x.color) }, Render.runs, hex) : null);
    const mark = (x) => { const rich = richOf(x); return { ...ffOf(x.font, x.face), ...(x.size ? { size: Math.round(x.size * 0.75 * 2) / 2 } : {}), ...(boldOf(x) ? { bold: true } : {}), ...(x.color && hex(x.color) ? { color: hex(x.color) } : {}), ...(x.align ? { align: x.align } : {}), ...(rich ? { rich } : {}) }; };
    // m = 이 요소의 좌표를 슬라이드 좌표로 바꾸는 변환(묶음 안이면 묶음의 자리 · 회전 · 뒤집기 - render.js transform 과 같은 순서 · NexaClip.grpXf). 회전 = 묶음 회전 + 자기 회전(F6)
    const walk = (x, m) => {
      if (x.type === "group") { const gm = NexaClip.grpXf(x, m); for (const c of x.children || []) walk(c, gm); return; }
      if (isLine(x)) {
        const p1 = NexaClip.xfPt(m, +x.x1 || 0, +x.y1 || 0), p2 = NexaClip.xfPt(m, +x.x2 || 0, +x.y2 || 0), r = NexaObjects.lineRect(p1[0], p1[1], p2[0], p2[1]); let head = x.head || (x.type === "arrow" ? "end" : "none"); if (r.swap) head = NexaObjects.headSwap(head);
        out.push({ kind: "shape", x: r.x, y: r.y, w: r.w, h: r.h, shape: head === "none" ? "line" : "arrow", ...(r.flip ? { flip: true } : {}), ...(head !== "none" && head !== "end" ? { head } : {}), ...NexaShape.endsOf(x, r.swap),
          line: { c: hex(x.color) || "#333333", w: Math.min(20, Math.max(0.5, Math.round((+x.width || 2) * 0.75 * 2) / 2)), ...(x.dash && x.dash !== "solid" ? { dash: x.dash } : {}) } });
        return;
      }
      const bx = NexaClip.xfBox(m, +x.x || 0, +x.y || 0, +x.w || 0, +x.h || 0, +x.rot || 0), base = { x: bx.x, y: bx.y, w: bx.w, h: bx.h, ...(bx.rot ? { rot: bx.rot } : {}) };  // 표 · 목록처럼 모형에 회전이 없는 종류는 clean 이 뺀다
      if (x.type === "image") out.push({ kind: "image", ...base, src: x.src, url: absUrl(x.src), ...(x.crop ? { crop: x.crop } : {}), ...(typeof x.opacity === "number" ? { opacity: x.opacity } : {}), ...(x.alt ? { alt: x.alt } : {}), ...NexaShape.fxPortable({ ...x, ...(x.effectColor ? { effectColor: hex(x.effectColor) } : {}), ...(x.frameColor ? { frameColor: hex(x.frameColor) } : {}) }, "image") });  // 톤 · 효과(0.26.63 - 색 토큰은 #RRGGBB 로)
      else if (["rect", "pill", "ellipse"].includes(x.type)) {
        const t = elPlain(x), f = hex(x.fill);
        out.push({ kind: "shape", ...base, shape: x.type === "ellipse" ? "ellipse" : x.type === "pill" || x.radius ? "round" : "rect", ...(f ? { fill: f } : {}),
          line: x.stroke && hex(x.stroke) ? { c: hex(x.stroke), w: Math.min(20, Math.max(0.5, (+x.strokeWidth || 1) * 0.75)) } : null, ...(t ? { text: t, ...mark(x) } : {}), ...NexaShape.fxPortable({ ...x, ...(x.effectColor ? { effectColor: hex(x.effectColor) } : {}) }, "shape") });  // 도형 효과(0.26.63)
      } else if (x.type === "text") out.push({ kind: "text", ...base, text: elPlain(x), ...mark(x) });
      else if (["bullets", "code", "plan"].includes(x.type)) out.push({ kind: "text", ...base, text: elPlain(x), ...ffOf(x.type === "code" ? "mono" : x.font, x.type === "bullets" ? x.face : null), ...(x.size ? { size: Math.round(x.size * 0.75 * 2) / 2 } : {}) });
      else if (["table", "table-obj", "plan-table"].includes(x.type)) {
        const item = { kind: "table", ...base, rows: clipRows(x) }; delete item.rot;  // 표는 모형에 회전이 없다
        try {  // 화면에 그리는 격자(Render.tableGrid - 칸마다 채움 · 글자색 · 굵게 · 맞춤 · 열 너비 · 행 높이 · 병합)를 같이 실어 다른 프로그램에 표로 붙을 때 모양이 남게 한다
          const g = Render.tableGrid(x);
          if (g && Array.isArray(g.cells) && g.cells.length && Array.isArray(g.colW) && g.cells.every((r) => r.length === g.colW.length)) {
            item.rows = g.cells.map((r) => r.map((cl) => Render.plain(String(cl.text == null ? "" : cl.text))));
            item.cells = g.cells.map((r) => r.map((cl) => ({ ...(cl.bold ? { b: true } : {}), ...(cl.italic ? { i: true } : {}), ...(hex(cl.color) ? { c: hex(cl.color) } : {}), ...(hex(cl.fill) ? { bg: hex(cl.fill) } : {}), ...ffOf(cl.font, cl.face),
              al: cl.align || "left", va: cl.valign || "middle", size: Math.round((+cl.size || +g.size || 16) * 0.75 * 10) / 10 })));
            item.colW = g.colW.slice(); if (Array.isArray(g.rowH) && g.rowH.length === g.cells.length) item.rowH = g.rowH.slice();
            if (Array.isArray(g.merge) && g.merge.length) item.spans = g.merge.map((mg) => ({ r: mg[0], c: mg[1], rs: mg[2], cs: mg[3] }));
            if (hex(g.rule)) item.rule = hex(g.rule);
            // 칸 선(F16 - 격자선 · borders 를 푼 칸 bd { T: [색, px] }) → 공용 모형 칸 bd(px). rule 기본 선과 같은 변은 빠지고 모두 같으면 접힌다(전과 같은 모형)
            if (NexaClip.bdOfSlide && NexaClip.bdFold) { g.cells.forEach((r, i) => r.forEach((cl, j) => { const b = NexaClip.bdOfSlide(cl.bd, hex); if (b) item.cells[i][j].bd = b; })); NexaClip.bdFold(item.cells, item.rule || null); }
          }
        } catch (e) { /* 글만 */ }
        out.push(item);
      }
      else if (x.type === "chart") {  // 차트 = 화면의 SVG 를 실어 받는 화면이 붙일 때 그림으로(F23 · NexaClip.svgPics) - 못 실으면 전처럼 other
        let svg = null; try { svg = NexaClip.chartSvg ? NexaClip.chartSvg(Render.renderElement({ ...x, x: 0, y: 0, rot: 0 }, S.cur + 1)) : null; } catch (e) { svg = null; }
        out.push({ kind: "other", ...base, label: x.type, ...(svg ? { svg } : {}) });
      } else out.push({ kind: "other", ...base, label: x.type });
    };
    for (const x of els) walk(x, null);
    const b = NexaClip.bounds(out); return NexaClip.zwPortable(out.map((it) => ({ ...it, x: it.x - b.x, y: it.y - b.y })));  // 표기 막음 글자는 모형 글에서 뺀다(PG-174)
  }
  /** 요소들을 화면 그대로 찍은 PNG(투명 바탕 · 2배) - 서버가 헤드리스 Chrome 으로 그 요소들만 그린다(/api/clip-png · 1~3초). 저장한 덱을 그리므로 먼저 저장한다.
   *  서버에 Chrome 이 없거나 실패하면 null(공용 배선이 공용 모형을 canvas 에 그린다) */
  async function elPng(ids) {
    const s = slide(), els = ids.map((id) => elById(id)).filter(Boolean); if (!s || !els.length) return null;
    if (S.editing) return null;
    if (S.dirty) { stopSave(); await save(); if (S.dirty) return null; }
    const turned = (el) => {  // 돌린 요소는 감싸는 상자가 커진다(모서리가 잘리지 않게)
      const b = boxOf(el), a = (((ROTATABLE(el) && +el.rot) || 0) * Math.PI) / 180; if (!a) return b;
      const w = Math.abs(b.w * Math.cos(a)) + Math.abs(b.h * Math.sin(a)), h = Math.abs(b.w * Math.sin(a)) + Math.abs(b.h * Math.cos(a));
      return { x: b.x + b.w / 2 - w / 2, y: b.y + b.h / 2 - h / 2, w, h };
    };
    const pad = 12, bs = els.map(turned), x = Math.floor(Math.min(...bs.map((b) => b.x))) - pad, y = Math.floor(Math.min(...bs.map((b) => b.y))) - pad;
    const w = Math.ceil(Math.max(...bs.map((b) => b.x + b.w))) + pad - x, h = Math.ceil(Math.max(...bs.map((b) => b.y + b.h))) + pad - y, scale = 2;
    try {
      const r = await fetch(BASE + "/api/clip-png", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ deck: S.id, n: S.cur + 1, ids: els.map((e) => e.id), box: { x, y, w, h }, scale }) });
      if (!r.ok || !/^image\/png/.test(r.headers.get("Content-Type") || "")) return null;
      return await NexaClip.cropPng(await r.blob(), w * scale, h * scale);
    } catch (e) { return null; }
  }
  /** 요소를 복사했으면 이 PC 의 클립보드에 PowerPoint 고유 형식도 올린다 - PowerPoint 는 HTML 을 글 상자 하나로(표는 채움 · 글자색을 버리고) 붙이는데,
   *  이 형식이 있으면 그냥 Ctrl+V 로 도형은 도형으로 · 표는 서식 있는 표로 붙는다(표 하나 · 고른 칸 = 표 형식 · 그 밖 = 도형 형식 - 서버가 고른다. 차트만 있으면 하지 않는다).
   *  서버가 한다(/api/clip-native) - 서버 PC 의 브라우저에서 편집할 때만 뜻이 있다(다른 기기에서는 서버가 {ok: false, reason: "gone"} 으로 답한다 - 한 번도 된 적 없이
   *  세 번 내리 그러면 그 뒤로 부르지 않는다. 꺼져 있거나 Windows 가 아니면 off: true). 클립보드를 비우지 않고 덧붙이며, 서버가 클립보드의 표식(cl.id)을 보고 그 사이 다른 것을 복사했으면 쓰지 않는다 */
  function elNative(cl, alive) {  // 공용(nexa-clip.js nativeSend) - 세 화면이 같은 판정 · 같은 끄기 상태를 쓴다
    const s = slide(); if (!window.NexaClip || !NexaClip.nativeSend || !cl || !Array.isArray(cl.data) || !cl.data.length) return;
    NexaClip.nativeSend({ base: BASE, deck: S.id, n: S.cur + 1, els: cl.data, marker: cl.id, fontPreset: (s && s.fontPreset) || (S.deck && S.deck.fontPreset) || "", alive });
  }
  /** 공용 모형의 서식 있는 표 → 표 객체(공용 NexaClip.tableObj - 열 너비 · 행 높이 · 칸 서식 · 병합) · p = 자리 { x, y } · k = 배율(너비 · 높이 · 글자 크기에) */
  function portableTable(it, p, k) {
    const sc = (a) => (Array.isArray(a) ? a.map((v) => (+v || 0) * k) : a);
    const cells = Array.isArray(it.cells) ? it.cells.map((r) => (r || []).map((c) => (c && c.size ? { ...c, size: c.size * k } : c))) : it.cells;
    const el = NexaClip.tableObj({ ...it, x: p.x, y: p.y, w: 0, h: 0, colW: sc(it.colW), rowH: sc(it.rowH), cells });
    for (const r of el.rows) r.cells = r.cells.map((c) => (c && typeof c === "object" ? { ...c, v: rawText(c.v), ...(c.size ? { size: Math.max(8, Math.round(c.size)) } : {}) } : rawText(c)));
    el.w = Math.max(4, el.cols.reduce((a, c) => a + c.w, 0)); el.h = Math.max(4, el.rows.reduce((a, r) => a + r.h, 0));
    return el;
  }
  /** 다른 화면(페이지 · 시트)에서 복사한 개체(공용 모형)를 이 슬라이드에 - 슬라이드 가운데에(크면 줄여서) · 거듭 붙이면 16px 씩 어긋나게 → 새 id 들 */
  function addPortable(list, n) {
    const s = slide(); if (!s || !list || !list.length) return [];
    const use = list.filter((it) => it.kind !== "other"), skipped = list.length - use.length, kinds = [...new Set(list.filter((it) => it.kind === "other").map((it) => it.label).filter(Boolean))].join(", ");
    if (!use.length) { toast("슬라이드에 붙일 수 없는 종류의 개체입니다", 3500); return []; }
    // 페이지 개체의 서식 있는 글(rich - 페이지 블록) → 슬라이드 글 표기 + 요소 단위 맞춤 · 글자색 · 크기 · 굵게(F6 - 섞인 HTML 의 글 상자 · addRichText 와 같은 기준 NexaClip.slideText). 서식이 없으면 null(전과 같은 글)
    const richOf = (it) => { if (!Array.isArray(it.rich) || !it.rich.length || !NexaClip.slideText) return null; try { const st = NexaClip.slideText(it.rich); return st && st.rich && String(st.text).trim() ? st : null; } catch (e) { return null; } };
    const b = NexaClip.bounds(use), k = NexaClip.fit(use, SW - 160, SH - 120), d = 16 * Math.max(0, n - 1), part = S.deck.part || "day1";
    const ox = Math.round((SW - b.w * k) / 2 / GRID) * GRID + d, oy = Math.round((SH - b.h * k) / 2 / GRID) * GRID + d;
    snapshot(); const ids = [];
    for (const it of use) {
      const x = Math.round(ox + (it.x - b.x) * k), y = Math.round(oy + (it.y - b.y) * k), w = Math.round(it.w * k), h = Math.round(it.h * k), p = { x, y, w: Math.max(4, w), h: Math.max(4, h) };
      const px = (pt, dflt) => (pt ? Math.max(8, Math.round((pt / 0.75) * k)) : dflt);
      let el;
      if (it.kind === "image") el = { type: "image", ...p, src: it.src, ...(it.crop ? { crop: it.crop } : {}), ...(typeof it.opacity === "number" ? { opacity: it.opacity } : {}), ...(it.alt ? { alt: it.alt } : {}), ...NexaShape.fxPortable(it, "image") };  // 톤 · 효과(0.26.63)
      else if (it.kind === "table" && (it.cells || it.spans || it.colW)) el = portableTable(it, p, k);  // 칸 서식 · 병합 · 너비가 실린 표 = 표 객체(F1 - 전에는 렌더 표에 글만)
      else if (it.kind === "table") {
        const cols = Math.max(1, ...it.rows.map((r) => r.length)), rows = it.rows.map((r) => Array.from({ length: cols }, (_, i) => rawText(r[i])));
        el = { type: "table", ...p, w: Math.max(p.w, 80 * cols), h: Math.max(p.h, 40 * rows.length), rows, colW: Array(cols).fill(1), size: 16, headFill: `${part}-container`, headColor: `on-${part}-container`, rule: "surface-container-high" };
      } else if (it.kind === "shape" && (it.shape === "line" || it.shape === "arrow")) {
        el = { type: it.shape, x1: x, y1: it.flip ? y + h : y, x2: x + w, y2: it.flip ? y : y + h, color: (it.line && it.line.c) || "on-surface", width: Math.max(1, Math.round(((it.line && it.line.w) || 1.5) / 0.75)),
          ...(it.shape === "arrow" ? { head: it.head || "end" } : {}), ...(it.line && it.line.dash ? { dash: it.line.dash } : {}), ...NexaShape.endsOf(it) };
        Object.assign(el, Render.lineBox(el));
      } else if (it.kind === "shape") {
        const st = richOf(it);
        el = { type: it.shape === "ellipse" ? "ellipse" : "rect", ...p, ...(it.fill ? { fill: it.fill } : {}), ...(it.shape === "round" ? { radius: "r-m" } : {}), ...(it.line && it.line.c ? { stroke: it.line.c, strokeWidth: Math.max(1, Math.round((it.line.w || 1) / 0.75)) } : {}),
          ...(it.text ? { text: st ? st.text : rawText(it.text), size: st && st.size ? Math.max(8, Math.round(st.size * k)) : px(it.size, 16), color: (st && st.color) || it.color || "on-surface", ...((st && st.bold) || it.bold ? { bold: true } : {}), ...((st && st.align) || it.align ? { align: (st && st.align) || it.align } : {}) } : {}), ...NexaShape.fxPortable(it, "shape") };  // 맞춤도(F6 - 전에는 빠졌다) · 도형 효과(0.26.63)
      } else {
        const st = richOf(it);
        el = { type: "text", ...p, text: st ? st.text : rawText(it.text), size: st && st.size ? Math.max(8, Math.round(st.size * k)) : px(it.size, 20), color: (st && st.color) || it.color || "on-surface", lineHeight: 1.4, ...((st && st.bold) || it.bold ? { bold: true } : {}), ...((st && st.align) || it.align ? { align: (st && st.align) || it.align } : {}) };
      }
      if (it.rot && ROTATABLE(el)) el.rot = it.rot;  // 회전(F6 - 공용 모형 rot · 선 · 표는 없음)
      el.id = newElId(s); s.elements.push(el); ids.push(el.id);
    }
    S.sel = ids[0]; S.multi = ids.slice(1); S.multiSlide = s.id; afterChange();
    toast(skipped ? `개체 ${ids.length}개를 붙였습니다 - ${skipped}개는 화면 사이에 옮길 수 없는 종류${kinds ? `(${kinds})` : ""}라 뺐습니다` : `개체 ${ids.length}개를 붙였습니다`, skipped ? 4000 : 2000);  // 차트 · 아이콘처럼 공용 모형에 없는 종류(슬라이드에도 있는 종류일 수 있다 - 전 문구가 틀렸다 F5)
    return ids;
  }
  /** 서식까지 읽은 표(NexaClip.htmlTable - PowerPoint · Excel · Word · 웹에서 복사한 표) → 새 표 객체(table-obj) → 새 id.
   *  칸 채움 · 글자색 · 굵게 · 기울임 · 맞춤 · 글자 크기 · 열 너비 · 행 높이 · 병합을 그대로 옮긴다(머리 행 꾸밈은 끄고 칸마다 준 서식만 쓴다). 슬라이드보다 크면 줄인다.
   *  opt.face(골라 붙여넣기의 '원본 글꼴 유지' - tb 는 htmlTable(…, { face: true }))면 칸 글꼴 이름(ff)도 - 가장 많은 것은 style.face · 그와 다른 칸만 칸 face. 없으면 덱 글꼴(DR-P48) */
  function addTableObj(tb, opt) {
    const s = slide(), m = s ? tableObjEl(tb, opt) : null; if (!m) return [];
    const { nr, nc } = m, w = m.el.w, h = m.el.h;
    snapshot();
    const el = { id: newElId(s), type: "table-obj", x: Math.round((SW - w) / 2 / GRID) * GRID, y: Math.round((SH - h) / 2 / GRID) * GRID, ...m.el };
    s.elements.push(el); S.sel = el.id; S.multi = []; afterChange();
    toast(m.cut ? `표가 커서 ${nr}행 × ${nc}열까지만 넣었습니다` : `표를 붙였습니다(${nr}행 × ${nc}열) - 그림으로 붙이려면 Ctrl+Alt+V`, 3500);
    return [el.id];
  }
  /** htmlTable 꼴 표 → { el: 표 객체(id · 자리 없음 · 슬라이드 −64px 안으로 줄임), nr, nc, cut(60행 × 30열을 넘어 잘랐는가) } | null - addTableObj · 섞인 HTML 붙이기(F2) 공용 */
  function tableObjEl(tb, opt) {
    if (!tb || !tb.rows || !tb.rows.length) return null;
    const nr = Math.min(60, tb.rows.length), nc = Math.min(30, tb.colW.length), sum = (a) => a.reduce((x, v) => x + v, 0);
    const tw = sum(tb.colW.slice(0, nc)), th = sum(tb.rowH.slice(0, nr)), k = Math.min(1, (SW - 64) / tw, (SH - 64) / th);
    const most = (vals, dflt) => { const n = {}; let best = dflt, top = 0; for (const v of vals) { if (v == null) continue; n[v] = (n[v] || 0) + 1; if (n[v] > top) { top = n[v]; best = v; } } return best; };
    const all = tb.rows.slice(0, nr).flatMap((r) => r.slice(0, nc)).filter(Boolean);
    const basePt = most(all.map((c) => c.size), 12), base = Math.max(8, Math.round((basePt / 0.75) * k));
    // 표 글자색(style.color) = 글이 있는 모든 칸이 같은 명시색일 때만 - 하나라도 색이 없거나(기본색) 다르면 올리지 않고 칸마다 color 로 둔다(0.26.15 ②s - 전에는 '가장 많은 색'이라 머리 두 칸의 흰색이 표 색이 되어 기본색 칸도 흰 글자 · 0.25.214)
    const txtCells = all.filter((c) => String(c.t == null ? "" : c.t).trim()), c0 = txtCells.length ? txtCells[0].c || "" : "", baseColor = c0 && txtCells.every((c) => (c.c || "") === c0) ? c0 : null;
    const keepFace = !!(opt && opt.face), baseFace = keepFace ? NexaClip.faceMost(all) : null;
    const bdg = window.NexaClip && NexaClip.bdCells ? NexaClip.bdCells(tb.rows, nr, nc) : null;  // 칸 선(F16 - htmlTable 이 rule 과 다른 변만 남긴다) → 칸 bd { 변: [색, 굵기 px, 종류?] }(PG-134 ⑤ ⑥ - 칸 bd 가 격자를 이긴다 · 전에는 덧씌우기 borders)
    // 칸마다 선이 다른 표(PG-202 - htmlTable 이 rule 없이 아는 변을 모두 칸 선으로 준다) = 격자를 끄고 칸 선만. 본문 행 아래 기본 선(rule)이 보이지 않게 아래 선이 없는 칸은 아래 '없음'(["", 0] - 명시 없음이 기본 선을 이긴다)
    const cellLines = !tb.rule && !!bdg && bdg.some((r) => r.some(Boolean));  // 선(굵기 > 0)이 있는 칸이 하나라도 - 선이 하나도 없는 표(선 없음 · 모름뿐)는 전과 같다
    const rows = tb.rows.slice(0, nr).map((r, i) => ({ h: Math.max(1, Math.round(tb.rowH[i])), cells: r.slice(0, nc).map((c, j) => {
      if (!c) return "";  // 합친 칸에 가려진 칸
      const o = { v: rawText(c.t) };
      if (c.bg) o.fill = c.bg;
      if (c.c && c.c !== baseColor) o.color = c.c;
      if (c.b) o.bold = true;
      if (c.i) o.italic = true;
      if (c.al && c.al !== "left") o.align = c.al;
      if (c.va) o.valign = c.va;
      if (keepFace && c.ff && c.ff !== baseFace) o.face = c.ff;
      const px = c.size ? Math.max(8, Math.round((c.size / 0.75) * k)) : 0; if (px && px !== base) o.size = px;
      const rs = Math.min(c.rs || 1, nr - i), cs = Math.min(c.cs || 1, nc - j); if (rs > 1 || cs > 1) o.span = [rs, cs];
      const b0 = bdg && bdg[i][j], bd = cellLines && !(b0 && b0.B) ? { ...(b0 || {}), B: ["", 0] } : b0;
      if (bd) o.bd = bd;
      return Object.keys(o).length === 1 ? o.v : o;
    }) }));
    const w = Math.max(40, Math.round(tw * k)), h = Math.max(20, Math.round(th * k));
    const el = { type: "table-obj", w, h, cols: tb.colW.slice(0, nc).map((v) => ({ w: Math.max(1, Math.round(v)) })), rows,
      style: { header: false, size: base, ...(cellLines ? {} : { gridLines: true }), ...(baseColor ? { color: baseColor } : {}), ...(baseFace ? { face: baseFace } : {}), ...(tb.rule ? { rule: tb.rule } : {}) } };
    return { el, nr, nc, cut: tb.rows.length > nr || tb.colW.length > nc };
  }
  /** 표와 글이 섞인 HTML(Word · 웹 · 페이지 본문 범위 - NexaClip.htmlParts) → 글은 글 상자 · 표는 표 객체로 차례대로 위에서 아래로(F2 - 전에는 첫 표만 남고 글은 버려졌다) → 새 id 들.
   *  글 상자 = addTextEl 과 같은 꼴(너비 640 · 줄 수에 맞춘 높이 · 20px) · 표 = addTableObj 와 같은 변환(tableObjEl). 가운데 맞춤 · 사이 16px · 다 들어가면 세로 가운데, 넘치면 위 32px 부터(넘친다고 알림).
   *  실행 취소 한 번에 모두 사라진다. 빠진 것(그림 · 잘린 표)은 알림에 */
  function addHtmlParts(r, opt) {
    const s = slide(); if (!s || !r || !r.parts || !r.parts.length) return [];
    const GAP = 16, made = [], cut = [];
    for (const p of r.parts) {
      if (p.kind === "table") { const m = tableObjEl(p.tb, opt); if (!m) continue; if (m.cut) cut.push(`${m.nr}행 × ${m.nc}열`); made.push(m.el); continue; }
      if (p.kind === "image") { if (p.src && p.w > 0 && p.h > 0) made.push({ type: "image", w: p.w, h: p.h, src: p.src, ...(p.alt ? { alt: p.alt } : {}) }); continue; }  // 그림 = pasteHtmlParts 가 주소 · 크기(px)를 정해 둔 것(F4)
      const st = p.blocks && typeof NexaClip !== "undefined" && NexaClip.slideText ? NexaClip.slideText(p.blocks) : null;  // 서식 있는 글 → 슬라이드 글 표기(F8) - 서식이 없으면 전과 같은 글
      if (st && st.rich) { made.push(textElOf(st)); continue; }
      const t = String(p.text || "").replace(/\r\n?/g, "\n").replace(/\n+$/, ""); if (!t.trim()) continue;
      const lines = t.split("\n").length, w = 640, h = Math.max(40, Math.min(560, Math.ceil((lines * 20 * 1.4 + 8) / GRID) * GRID));
      made.push({ type: "text", w, h, text: rawText(t), size: 20, color: "on-surface", lineHeight: 1.4 });
    }
    if (!made.length) return [];
    const total = made.reduce((a, el) => a + el.h, 0) + GAP * (made.length - 1), over = total > SH - 64;
    let y = over ? 32 : Math.round((SH - total) / 2 / GRID) * GRID;
    snapshot(); const ids = [];
    for (const m of made) {
      const { type, w, h, ...rest } = m, el = { id: newElId(s), type, x: type === "text" ? (SW - w) / 2 : Math.round((SW - w) / 2 / GRID) * GRID, y, w, h, ...rest };
      s.elements.push(el); ids.push(el.id); y += h + GAP;
    }
    S.sel = ids[0]; S.multi = ids.slice(1); S.multiSlide = s.id; afterChange();
    const nt = made.filter((el) => el.type === "table-obj").length, ni = made.filter((el) => el.type === "image").length, nx = made.length - nt - ni, more = [];
    if (cut.length) more.push(`큰 표는 ${cut.join(", ")}까지만 넣었습니다`);
    if (r.images) more.push(`그림 ${r.images}개는 넣지 않았습니다(그림만 따로 복사해 붙이세요)`);
    if (over) more.push("슬라이드 아래로 넘쳤습니다");
    toast([ni ? `표 ${nt}개, 글 상자 ${nx}개, 그림 ${ni}개를 차례로 붙였습니다` : `표 ${nt}개와 글 상자 ${nx}개를 차례로 붙였습니다`, ...more].join(" · "), more.length ? 6000 : 3500);  // 조각을 " · " 로 - 표시 언어가 조각마다 번역한다
    return ids;
  }
  /** NexaClip.slideText 결과 → 글 상자(자리 없음 - addTextEl 과 같은 꼴 · 너비 640 · 줄 수 × 글자 크기에 맞춘 높이). 요소 수준 서식(맞춤 · 글자색 · 크기 · 굵게)은 글 상자 전체가 한 값일 때만 실려 온다(F8) */
  function textElOf(st) {
    const size = st.size || 20, lines = String(st.text).split("\n").length, w = 640, h = Math.max(40, Math.min(560, Math.ceil((lines * size * 1.4 + 8) / GRID) * GRID));
    return { type: "text", w, h, text: st.text, size, color: st.color || "on-surface", lineHeight: 1.4, ...(st.align ? { align: st.align } : {}), ...(st.bold ? { bold: true } : {}) };
  }
  /** 섞인 HTML 조각(htmlParts)에 그림 조각이 있으면(페이지 본문 범위 - F4) 그림을 이 작업 공간에서 쓸 수 있게 한 뒤 addHtmlParts 로.
   *  같은 작업 공간의 자산 = 경로 그대로(원래 크기만 잰다) · 다른 작업 공간 · data: = 받아서 올린다(개체 붙이기의 그림 가져오기와 같은 길 - NexaImage.upload) · 못 쓰는 그림은 '넣지 않은 그림' 수에.
   *  크기 = 페이지에서의 너비(mm)를 px 로 · 없으면 원래 크기 - 640 × 400 안으로(그림 넣기와 같은 한도) */
  async function pasteHtmlParts(r) {
    const here = NexaClip.baseUrl(BASE), parts = []; let lost = 0;  // 작업 공간 뿌리(D1 - 복사한 쪽 data-nexa-base 와 같은 규칙)
    for (const p of r.parts) {
      if (p.kind !== "image") { parts.push(p); continue; }
      const plan = NexaClip.picPlan(p.src, r.base, here);
      try {
        let src = null, nw = 0, nh = 0;
        if (plan && plan.src) { src = plan.src; [nw, nh] = await imageSize(`${BASE}/${src}`); }
        else if (plan && plan.url) {
          const name = /^data:/i.test(p.src) ? "image.png" : String(p.src || "").split(/[?#]/)[0].split("/").filter(Boolean).pop() || "image.png";  // image.png = 올릴 때 시각 이름(NexaImage.nameOf)
          const up = await NexaClip.fetchPic(plan.url, name, api, { image: true });  // 받아서 올리기 = 공용(localize · 다른 작업 공간 붙여넣기와 같은 함수 - F5)
          if (up) { src = up.src; nw = up.nw; nh = up.nh; }
        }
        if (!src) { lost++; continue; }
        const want = p.w > 0 ? Math.round((p.w * 96) / 25.4) : nw || 320, ratio = nw > 0 && nh > 0 ? nh / nw : p.w > 0 && p.h > 0 ? p.h / p.w : 0.625;
        const [w, h] = NexaImage.fit(want, Math.round(want * ratio), IMG_MAX[0], IMG_MAX[1], 8);
        parts.push({ ...p, src, w, h });
      } catch (e) { lost++; }
    }
    return addHtmlParts({ ...r, parts, images: (r.images || 0) + lost });
  }
  /** 서식 있는 글(Word · 웹 · 페이지 본문 · PowerPoint 글 - 표 없음)을 새 글 상자 하나에 - 슬라이드 글 표기로 옮길 서식이 없으면 전처럼 서식 없는 글(addTextEl)(F8) → 새 id */
  function addRichText(html, plain) {
    const st = html && window.NexaClip && NexaClip.htmlSlideText ? NexaClip.htmlSlideText(html) : null;
    if (!st) return addTextEl(plain);
    const s = slide(); if (!s) return [];
    const m = textElOf(st);
    snapshot(); const el = { id: newElId(s), type: "text", x: (SW - m.w) / 2, y: Math.round((SH - m.h) / 2 / GRID) * GRID, ...m };
    s.elements.push(el); S.sel = el.id; S.multi = []; afterChange(); toast("서식째 글로 붙였습니다 - 서식 없이 붙이려면 Ctrl+Shift+V");
    return [el.id];
  }
  /** 글 격자 → 새 표 요소(슬라이드 가운데 · 칸 수에 맞춘 크기) → 새 id. 밖에서 복사한 표(PowerPoint · Excel · 웹)를 편집할 수 있는 표로 */
  function addTableEl(grid) {
    const s = slide(); if (!s || !grid || !grid.length) return [];
    const nr = Math.min(40, grid.length), nc = Math.min(20, Math.max(1, ...grid.map((r) => r.length))), part = S.deck.part || "day1";
    const rows = grid.slice(0, nr).map((r) => Array.from({ length: nc }, (_, i) => rawText(r[i])));
    const w = Math.min(SW - 128, Math.max(240, nc * 160)), h = Math.min(SH - 160, nr * 40);
    snapshot(); const el = { id: newElId(s), type: "table", x: Math.round((SW - w) / 2 / GRID) * GRID, y: Math.round((SH - h) / 2 / GRID) * GRID, w, h, rows, colW: Array(nc).fill(1), size: 16,
      headFill: `${part}-container`, headColor: `on-${part}-container`, rule: "surface-container-high" };
    s.elements.push(el); S.sel = el.id; S.multi = []; afterChange();
    toast(grid.length > nr || grid.some((r) => r.length > nc) ? `표가 커서 ${nr}행 × ${nc}열까지만 넣었습니다` : `표를 붙였습니다(${nr}행 × ${nc}열) - 그림으로 붙이려면 Ctrl+Alt+V`, 3500);
    return [el.id];
  }
  /** PowerPoint 에서 복사한 도형 → 요소(편집기 → PowerPoint 고유 형식 덧붙이기의 반대). PowerPoint 는 도형을 복사할 때 그림과 자기 형식만 올려 브라우저에는 그림만 보인다 -
   *  서버(/api/clip-paste)가 이 PC 클립보드의 고유 형식(Art::GVML)을 읽어 요소로 바꿔 준다. 이 PC 사용자의 붙여넣기인지는 붙여넣기에서 받은 그림(또는 4글자 이상의 글)의
   *  sha256 이 이 PC 클립보드의 것과 같은지로 가른다(서버 PC 의 클립보드를 다른 기기에 내주지 않는다). 받았으면 true(처리는 비동기 - 안 되면 fallback = 원래 붙여넣기).
   *  끄기 = 고유 형식 덧붙이기와 같은 스위치(localStorage nexa-clipNative = "0" · 작업 공간 nativeClipboard: false). 다른 기기에서 세 번 내리 nomatch 면 그 뒤로 묻지 않는다 */
  let pasteLast = "", pasteN = 0;
  const pptPaste = (png, plain, fallback, html) => !!(window.NexaClip && NexaClip.pptPaste && S.id) && NexaClip.pptPaste({ base: BASE, deck: S.id, png, plain, html, chart: true, done: addPptEls, fallback });  // 공용(nexa-clip.js) - 페이지 · 시트와 같은 판정
  /** 골라 붙여넣기의 PowerPoint 도형 '개체로'(F17) - Ctrl+V 와 같은 길(pptPaste). 서버가 못 바꾸면(다른 기기 · 고유 형식 없음) Ctrl+V 의 대체 길과 같게 그림(없으면 서식 있는 글) */
  function pptAs(d) {
    const fb = () => (d.file ? addImageFiles([d.file], null) : d.plain && d.plain.trim() ? addRichText(d.html, d.plain) : null);
    if (!pptPaste(d.file || null, d.plain || "", fb, d.html || "")) fb();
    return [];
  }
  /** 서버가 바꾼 PowerPoint 도형들 → 이 슬라이드에(원래 자리 그대로 - 슬라이드 밖으로 나가면 가운데로 · 크면 줄여서. 같은 것을 거듭 붙이면 16px 씩 어긋나게) → 새 id 들 */
  function addPptEls(list, skipped) {
    const s = slide(); if (!s) return [];
    const els = list.map(clone), key = JSON.stringify(list);
    pasteN = key === pasteLast ? pasteN + 1 : 0; pasteLast = key;
    const x0 = Math.min(...els.map((e) => e.x)), y0 = Math.min(...els.map((e) => e.y)), x1 = Math.max(...els.map((e) => e.x + e.w)), y1 = Math.max(...els.map((e) => e.y + e.h));
    // 쪽 안에 다 들어 있으면(반올림 오차 0.5px 허용) 줄이지도 옮기지도 않는다 - PowerPoint 끼리 붙일 때처럼 제자리(DP-P88). 쪽을 넘칠 때만 16px 여백을 두고 줄여 가운데로
    const inside = x0 >= -0.5 && y0 >= -0.5 && x1 <= SW + 0.5 && y1 <= SH + 0.5;
    const k = inside ? 1 : Math.min(1, (SW - 32) / Math.max(1, x1 - x0), (SH - 32) / Math.max(1, y1 - y0));
    const dx = (inside ? 0 : Math.round((SW - (x1 - x0) * k) / 2 - x0 * k)) + 16 * pasteN, dy = (inside ? 0 : Math.round((SH - (y1 - y0) * k) / 2 - y0 * k)) + 16 * pasteN;
    const r1 = (v) => Math.round(v * 10) / 10;
    const fix = (c, top) => {  // 줄이기(k) · 옮기기(top 만 - 묶음 자식은 묶음 상자 기준) · 선 상자 맞춤
      const mx = (v) => r1(v * k + (top ? dx : 0)), my = (v) => r1(v * k + (top ? dy : 0));
      if (isLine(c)) { c.x1 = mx(c.x1); c.x2 = mx(c.x2); c.y1 = my(c.y1); c.y2 = my(c.y2); Object.assign(c, Render.lineBox(c)); }
      else { c.x = mx(c.x); c.y = my(c.y); c.w = r1(c.w * k); c.h = r1(c.h * k); }
      if (k !== 1) {
        if (c.size) c.size = Math.max(6, r1(c.size * k));
        if (Array.isArray(c.points)) c.points = c.points.map(([px, py]) => [r1(px * k), r1(py * k)]);
        if (Array.isArray(c.pad)) c.pad = c.pad.map((v) => r1(v * k));
      }
      (c.children || []).forEach((ch, i) => { fix(ch, false); ch.id = "c" + (i + 1); });
    };
    snapshot(); const ids = [];
    for (const c of els) { fix(c, true); c.id = newElId(s); s.elements.push(c); ids.push(c.id); }
    S.sel = ids[0]; S.multi = ids.slice(1); S.multiSlide = s.id; afterChange();
    const sk = [...new Set(skipped)];
    toast(`PowerPoint 도형 ${ids.length}개를 붙였습니다` + (sk.length ? ` - 바꾸지 못한 것: ${sk.join(" · ")}` : "") + " · 그림으로 붙이려면 Ctrl+Alt+V", sk.length ? 5000 : 2500);
    return ids;
  }
  /** 글로 붙여넣기(Ctrl+Shift+V) - 새 글 상자 하나에(슬라이드 가운데) → 새 id */
  function addTextEl(text) {
    const s = slide(), t = String(text || "").replace(/\r\n?/g, "\n").replace(/\n+$/, ""); if (!s || !t.trim()) return [];
    const lines = t.split("\n").length, w = 640, h = Math.max(40, Math.min(560, Math.ceil((lines * 20 * 1.4 + 8) / GRID) * GRID));
    snapshot(); const el = { id: newElId(s), type: "text", x: (SW - w) / 2, y: Math.round((SH - h) / 2 / GRID) * GRID, w, h, text: rawText(t), size: 20, color: "on-surface", lineHeight: 1.4 };
    s.elements.push(el); S.sel = el.id; S.multi = []; afterChange(); toast("글로 붙였습니다");
    return [el.id];
  }
  function addEl(kind) {
    const s = slide(); if (!s) return;
    const part = S.deck.part || "day1";
    const base = {
      text: { type: "text", x: 480, y: 320, w: 320, h: 40, text: "새 글자", size: 20, color: "on-surface", lineHeight: 1.4 },
      bullets: { type: "bullets", x: 400, y: 260, w: 480, h: 180, items: ["첫째 항목", { text: "둘째 항목", sub: ["하위 항목"] }, "셋째 항목"], size: 20, subSize: 17, lineHeight: 1.55 },
      pill: { type: "pill", x: 560, y: 340, w: 120, h: 30, text: "칩", size: 14, fill: `${part}-container`, color: `on-${part}-container`, bold: true },
      rect: { type: "rect", x: 480, y: 280, w: 320, h: 160, fill: "surface-container" },
      round: { type: "rect", x: 480, y: 280, w: 320, h: 160, fill: "surface-container", radius: "r-m" },  // 둥근 사각형(전의 '상자' 기본값 그대로)
      line: { type: "line", x1: 480, y1: 360, x2: 800, y2: 360, color: "on-surface", width: 2 },
      ellipse: { type: "ellipse", x: 600, y: 320, w: 80, h: 80, fill: part, color: "white", text: "", size: 20, bold: true },
      arrow: { type: "arrow", x1: 480, y1: 360, x2: 800, y2: 360, color: "on-surface", width: 2, head: "end" },
      code: { type: "code", x: 64, y: 184, w: 640, h: 0, text: "SELECT d.item_cd\nFROM   trx_demand d\nWHERE  d.tenant_id = :t;", lang: "sql", size: 14, lineHeight: 1.6, radius: "r-m" },
      table: { type: "table", x: 64, y: 184, w: 640, h: 96, rows: [["열 1", "열 2"], ["값", "값"]], colW: [1, 1], size: 16, headFill: `${part}-container`, headColor: `on-${part}-container`, rule: "surface-container-high" },
      tableobj: { type: "table-obj", x: 64, y: 184, w: 640, h: 132, cols: [{ w: 1 }, { w: 1 }, { w: 1 }], rows: [{ header: true, cells: ["열 1", "열 2", "열 3"] }, { cells: ["", "", ""] }, { cells: ["", "", ""] }], style: { headFill: `${part}-container`, headColor: `on-${part}-container`, size: 16 } },
      image: { type: "image", x: 560, y: 320, w: Math.round(40 * (S.brand.logoRatio || 765 / 237)), h: 40, src: S.brand.logo || "assets/brand/logo.png" },
    }[kind] || (kind.startsWith("shape:") ? shapeBase(kind.slice(6), part) : kind.startsWith("chart:") ? chartBase(kind.slice(6)) : kind.startsWith("icon:") ? { type: "icon", icon: kind.slice(5), x: 600, y: 320, w: 80, h: 80, fill: part } : null);
    if (!base) return;
    snapshot();
    const el = { id: newElId(s), ...base };
    const ds = defStyleOf(el.type); if (ds) applyStyle(el, ds);  // 사용자가 기억시킨 기본 서식(오른쪽 클릭 → 이 서식을 기본으로)
    if (isLine(el)) Object.assign(el, Render.lineBox(el));
    if (el.type === "code") el.h = Math.round(24 + Render.codeLines(el).length * el.size * el.lineHeight);
    s.elements.push(el); S.sel = el.id; afterChange();
  }
  // 도형 기본 크기(PowerPoint 처럼 종류마다) - 채우기는 장 색, 글은 비워 둔다(두 번 클릭해 쓴다)
  const SHAPE_SIZE = { rightArrow: [200, 90], leftArrow: [200, 90], upArrow: [90, 200], downArrow: [90, 200], leftRightArrow: [240, 90], chevron: [160, 80], homePlate: [160, 80], callout: [200, 110], roundCallout: [200, 110], can: [120, 150], cube: [140, 140], star5: [140, 140], plus: [120, 120], flowChartProcess: [180, 90], flowChartDecision: [160, 120], flowChartDocument: [160, 120], flowChartInputOutput: [180, 90],
    upDownArrow: [90, 200], bentArrow: [160, 140], uturnArrow: [160, 140], stripedRightArrow: [200, 90], notchedRightArrow: [200, 90], rightArrowCallout: [220, 110], flowChartTerminator: [180, 70], flowChartMultidocument: [180, 120], flowChartPredefinedProcess: [180, 90], flowChartManualInput: [180, 90], flowChartPreparation: [180, 90], flowChartConnector: [100, 100], flowChartOffpageConnector: [100, 100], flowChartOnlineStorage: [180, 90], flowChartMagneticDisk: [140, 140], flowChartDelay: [160, 100], flowChartMerge: [120, 100], flowChartCollate: [100, 120],
    wedgeEllipseCallout: [200, 110], cloudCallout: [200, 120], borderCallout1: [200, 110], star4: [140, 140], star6: [140, 140], star8: [140, 140], star16: [140, 140], irregularSeal1: [160, 140], ribbon2: [260, 100], wave: [220, 110], frame: [140, 140], donut: [140, 140], noSmoking: [140, 140], heart: [140, 130], lightningBolt: [120, 140], moon: [90, 160], cloud: [200, 130], arc: [140, 140], pie: [140, 140], chord: [140, 140], mathPlus: [140, 140], mathMinus: [140, 140], mathMultiply: [140, 140], mathDivide: [140, 140], mathEqual: [140, 140] };
  // 차트 기본 데이터 - 범주 4개 · 계열 2개(원형은 1개)
  const CHART_KINDS = Render.chartKinds;  // 차트 종류 목록 - render.js 하나(시트 차트 sheetchart.js 와 같은 목록) · elChart · export_pptx.CHART_TYPES
  function chartBase(kind) {
    const pie = kind === "pie" || kind === "doughnut";
    return { type: "chart", chart: kind, x: 340, y: 180, w: 600, h: 360, size: 14, categories: ["1분기", "2분기", "3분기", "4분기"],
      series: pie ? [{ name: "비중", values: [35, 25, 25, 15] }] : kind === "combo" ? [{ name: "매출", values: [120, 150, 110, 180] }, { name: "성장률", values: [0.05, 0.25, -0.27, 0.64] }] : [{ name: "계열 1", values: [120, 150, 110, 180] }, { name: "계열 2", values: [80, 95, 130, 140] }], labels: pie,
      ...(kind === "combo" ? { lineSeries: ["성장률"], secondaryAxis: true, numFmt2: "0%" } : {}) };  // 콤보 기본 = 마지막 계열을 보조 축의 선으로
  }
  /** 차트 기본 계열 색 - render.js CHART_PALETTE 와 같은 값(칸의 견본 표시용 · 저장하지 않는다 - nexa_props_check 가 대조) */
  const CHART_PAL = ["primary", "#4C7A9E", "#E0A458", "#7BAE7F", "#B57BA6", "#8C8C8C", "#D97B66", "#5FA8A3"];
  /** 차트 '계열 색' 칸(0.26.58 - 시트 차트와 같은 꼴 · 이름표 · 공용 NexaShape.seriesRow) - 계열(원형 · 도넛 = 범주)마다 색 단추 하나(12개까지 · 시트와 같다).
   *  값 = colors[i](테마 색 이름 또는 #hex - render.js chartColor 가 읽는 그대로 · 빈 자리 = 기본 팔레트) · 고르기 = 공용 색 창(속성 칸 [색…] 과 같은 테마 색 + 표준 색 + 직접) */
  function chartSerRow(el) {
    let d = null; try { d = Render.chartData(el); } catch (e) { d = null; }
    const pie = el.chart === "pie" || el.chart === "doughnut", names = d ? (pie ? d.cats : d.series.map((x) => x.name)) : [], cs = Array.isArray(el.colors) ? el.colors : [];
    const items = names.slice(0, 12).map((nm, i) => { const c = typeof cs[i] === "string" ? cs[i] : "", shown = Render.color(c || CHART_PAL[i % CHART_PAL.length]) || "#888888";
      return `<button type="button" class="nx-ser-b" data-sercolor="${i}" data-now="${esc(c)}" title="${esc(nm)}" aria-label="${esc(nm)}"><i style="background:${esc(shown)}"></i></button>`; });
    return NexaShape.seriesRow(items, { reset: cs.some(Boolean) ? `<button type="button" class="chip sm" data-sercolor-reset="1" title="계열 색을 모두 기본 색(팔레트)으로">기본 색으로</button>` : "" });
  }
  const chartToText = (el) => ["범주 | " + (el.series || []).map((s) => s.name || "").join(" | "), ...(el.categories || []).map((c, i) => [c, ...(el.series || []).map((s) => (s.values || [])[i] == null ? "" : (s.values || [])[i])].join(" | "))].join("\n");
  function textToChart(t, el) {  // 첫 줄 = "범주 | 계열 이름…", 다음 줄들 = "범주 | 값…" (빈 값 = 없음)
    const rows = t.split("\n").map((l) => splitCells(l).map((x) => x.trim())).filter((r) => r.some(Boolean));
    if (!rows.length) return;
    const head = rows[0], names = head.slice(1);
    el.series = names.map((nm, j) => ({ name: nm || `계열 ${j + 1}`, values: rows.slice(1).map((r) => (r[j + 1] === "" || r[j + 1] == null || isNaN(+r[j + 1]) ? null : +r[j + 1])) }));
    el.categories = rows.slice(1).map((r) => r[0] || "");
  }
  function shapeBase(shape, part) {
    const [w, h] = SHAPE_SIZE[shape] || [160, 120];
    return { type: "shape", shape, x: Math.round(640 - w / 2), y: Math.round(360 - h / 2), w, h, fill: `${part}-container`, color: `on-${part}-container`, text: "", size: 18 };
  }
  // 도형 그림(아이콘 = render.js 경로) - ＋ 넣기 패널의 도형 갈래 타일(NexaShape.presetCats - 기본 도형 · 블록 화살표 · 순서도 · 설명선 · 별 및 현수막 · 수식 도형)
  const shapeIcon = (k, w, h) => `<svg viewBox="-2 -2 52 40" width="${w}" height="${h}"><path d="${Render.shapePath(k, 48, 36)}" fill="currentColor"/></svg>`;
  // ＋ 넣기 → 다이어그램 : 요소 묶음을 넣는다(SmartArt 대신 - 넣은 뒤 요소마다 자유롭게 고친다)
  const DIAGRAMS = [["process", "⮞⮞⮞", "프로세스 (갈매기)"], ["flow", "▭→▭", "흐름 (상자·화살표)"], ["cycle", "↻", "순환"], ["hierarchy", "⏢", "계층 (조직도)"], ["columns", "▥", "열 목록"], ["venn", "◎", "벤 다이어그램"], ["timeline", "⋯", "타임라인"], ["matrix", "▦", "매트릭스 2×2"], ["pyramid", "▲", "피라미드"]];
  function addDiagram(kind) {
    const s = slide(); if (!s) return;
    const part = S.deck.part || "day1", P1 = part, P2 = `${part}-container`, C1 = "white", C2 = `on-${part}-container`;
    const out = [], R = (o) => out.push(o);
    const box = (x, y, w, h, text, strong) => R({ type: "rect", x, y, w, h, text, size: 18, bold: !!strong, fill: strong ? P1 : P2, color: strong ? C1 : C2, radius: "r-m", align: "center" });
    const arrow = (x1, y1, x2, y2) => R({ type: "arrow", x1, y1, x2, y2, color: "on-surface-variant", width: 2, head: "end" });
    const line = (x1, y1, x2, y2) => R({ type: "line", x1, y1, x2, y2, color: "on-surface-variant", width: 2 });
    const label = (x, y, w, h, text, size = 16) => R({ type: "text", x, y, w, h, text, size, color: "on-surface", align: "center", lineHeight: 1.3 });
    if (kind === "process") [1, 2, 3, 4].forEach((n, i) => R({ type: "shape", shape: i ? "chevron" : "homePlate", x: 160 + i * 240, y: 300, w: 250, h: 100, text: `${n}단계`, size: 18, fill: i % 2 ? P2 : P1, color: i % 2 ? C2 : C1 }));
    else if (kind === "flow") [1, 2, 3, 4].forEach((n, i) => { box(160 + i * 250, 300, 190, 90, `${n}단계`, i === 0); if (i < 3) arrow(350 + i * 250, 345, 410 + i * 250, 345); });
    else if (kind === "cycle") {
      box(540, 160, 200, 80, "계획", true); box(820, 320, 200, 80, "실행"); box(540, 480, 200, 80, "점검"); box(260, 320, 200, 80, "개선");
      arrow(740, 200, 900, 320); arrow(920, 400, 760, 520); arrow(540, 520, 380, 400); arrow(360, 320, 520, 200);
    } else if (kind === "hierarchy") {
      box(540, 170, 200, 70, "최고 책임자", true);
      [0, 1, 2].forEach((i) => { box(260 + i * 280, 330, 200, 70, `부서 ${i + 1}`); line(360 + i * 280, 290, 360 + i * 280, 330); [0, 1].forEach((j) => { box(260 + i * 280, 440 + j * 80, 200, 60, `팀 ${i + 1}-${j + 1}`); }); line(300 + i * 280, 400, 300 + i * 280, 470); });
      line(640, 240, 640, 290); line(360, 290, 920, 290);
    } else if (kind === "columns") [0, 1, 2].forEach((i) => { box(170 + i * 330, 190, 300, 56, `항목 ${i + 1}`, true); R({ type: "rect", x: 170 + i * 330, y: 246, w: 300, h: 300, fill: "surface-container", radius: "r-m" }); R({ type: "bullets", x: 186 + i * 330, y: 262, w: 268, h: 270, items: ["요점 하나", "요점 둘", "요점 셋"], size: 17, subSize: 15 }); });
    else if (kind === "venn") { R({ type: "ellipse", x: 340, y: 200, w: 340, h: 340, fill: { color: P1, alpha: 0.55 }, text: "A", color: C1, size: 24, bold: true, pad: [0, 170, 0, 0] }); R({ type: "ellipse", x: 600, y: 200, w: 340, h: 340, fill: { color: `${part}-fixed-dim`, alpha: 0.55 }, text: "B", color: C1, size: 24, bold: true, pad: [0, 0, 0, 170] }); label(560, 340, 160, 60, "공통", 20); }
    else if (kind === "timeline") { line(160, 380, 1120, 380); [0, 1, 2, 3].forEach((i) => { const x = 240 + i * 270; R({ type: "ellipse", x: x - 12, y: 368, w: 24, h: 24, fill: P1 }); R({ type: "pill", x: x - 50, y: 320, w: 100, h: 30, text: `${2024 + i}년`, size: 14, fill: P2, color: C2, bold: true }); label(x - 110, 410, 220, 70, `단계 ${i + 1}\n설명`); }); }
    else if (kind === "matrix") { [["높음·높음", 0, 0, true], ["높음·낮음", 1, 0], ["낮음·높음", 0, 1], ["낮음·낮음", 1, 1]].forEach(([t, cx, cy, st]) => box(380 + cx * 270, 170 + cy * 200, 260, 190, t, st)); label(140, 170, 230, 390, "세로축 ↑", 16); label(380, 570, 530, 40, "가로축 →", 16); }
    else if (kind === "pyramid") [0, 1, 2].forEach((i) => { const w = 240 + i * 140; box(640 - w / 2, 190 + i * 120, w, 100, `${i + 1}단계`, i === 0); });
    if (!out.length) return;
    snapshot();
    const ids = out.map((o) => { const el = { id: newElId(s), ...o }; if (isLine(el)) Object.assign(el, Render.lineBox(el)); s.elements.push(el); return el.id; });
    setSelection(ids); afterChange();
  }
  // ---- 그림 삽입: 파일 고르기(＋ 추가 → 그림 파일) · 편집기에서 Ctrl+V(클립보드 그림) · 캔버스에 끌어다 놓기 → /api/image(작업 공간 assets/images/) → image 요소
  const EFFECTS = [...NexaShape.EFFECT_LIST, ["frame", "액자(흰 테두리·그림자)"], ["glow", "빛(글로우)"]];  // 앞 넷 = 공용(페이지 · 시트 그림 효과와 같은 이름 · 차례) · 액자 · 빛은 슬라이드 고유  // render.js effectCss · export_pptx.apply_effect
  const IMG_MAX = [640, 400];  // 처음 넣을 때 최대 크기(비율 유지) - 큰 사진이 슬라이드를 덮지 않게
  function imageSize(dataUrl) { return new Promise((res) => { const im = new Image(); im.onload = () => res([im.naturalWidth || 1, im.naturalHeight || 1]); im.onerror = () => res([320, 200]); im.src = dataUrl; }); }
  async function addImageFiles(files, at) {
    const s = slide(); if (!s) return;
    const list = [...files].filter((f) => f && f.size && /^image\//.test(f.type || ""));
    if (!list.length) { toast("그림 파일(png·jpg·gif·webp·svg)만 넣을 수 있습니다", 4000); return; }
    const ids = []; let k = 0;
    for (const f of list) {
      const r = await NexaImage.upload(api, f);  // 읽기 · 크기 재기 · 올리기 = 공용(nexa-image.js - 시트·페이지와 같은 함수)
      if (!r.ok) { toast("그림을 올리지 못했습니다: " + r.error, 5000); continue; }
      const [w, h] = NexaImage.fit(r.nw || 320, r.nh || 200, IMG_MAX[0], IMG_MAX[1], 8);
      const cx = at ? at.x : 640, cy = at ? at.y : 360;
      if (!ids.length) snapshot();
      const el = { id: newElId(s), type: "image", x: Math.round(Math.max(0, Math.min(1280 - w, cx - w / 2 + k * 24))), y: Math.round(Math.max(0, Math.min(720 - h, cy - h / 2 + k * 24))), w, h, src: r.src };
      s.elements.push(el); ids.push(el.id); k++;
    }
    if (ids.length) { setSelection(ids); afterChange(); toast(`그림 ${ids.length}개를 넣었습니다 - assets/images/`); }
  }
  /** 그림 요소 → 원래 크기(그림 파일의 px · 자르기면 남은 부분 - 공용 NexaObjects.naturalSize · 시트 · 페이지와 같은 계산). 슬라이드(SW × SH)를 넘으면 비율 유지로 그 안에.
   *  w · h 만 바꾼다(x · y · 회전 · 자르기 · 테두리는 그대로) · 실행 취소 한 단계. 화면의 img(.rs-img)가 아직 안 실렸으면 아무것도 바꾸지 않는다 */
  function imageNatural(el) {
    if (!el || el.type !== "image" || el.locked) return;
    const node = $(`#host .rs-el[data-id="${CSS.escape(el.id)}"]`), im = node && node.querySelector("img.rs-img");
    const n = im && NexaObjects.naturalSize(im.naturalWidth, im.naturalHeight, el.crop, { max: { w: SW, h: SH } });
    if (!n) { toast("그림 파일을 아직 읽지 못했습니다 - 잠시 뒤 다시 해 주세요"); return; }
    if (n.w === el.w && n.h === el.h) { toast("이미 원래 크기입니다"); return; }
    snapshot(); el.w = n.w; el.h = n.h; afterChange();
  }
  function imagePick(replaceEl) {
    const f = $("#imgFile"); if (!f) return;
    f.onchange = async () => {
      const files = [...f.files]; f.value = "";
      if (replaceEl) {  // 속성 [그림 바꾸기] - 같은 자리에 새 그림(폭 유지, 높이는 비율로)
        const file = files.find((x) => /^image\//.test(x.type || "")); if (!file) return;
        const dataUrl = await new Promise((res) => { const rd = new FileReader(); rd.onload = () => res(String(rd.result)); rd.readAsDataURL(file); });
        const [nw, nh] = await imageSize(dataUrl);
        const r = await api("POST", "/api/image", { name: file.name, type: file.type, data: dataUrl.split(",")[1] || "" });
        if (!r.ok) { toast("그림을 올리지 못했습니다: " + ((r.data && r.data.error) || r.status), 5000); return; }
        snapshot(); replaceEl.src = r.data.src; replaceEl.h = Math.max(8, Math.round(replaceEl.w * nh / nw)); afterChange();
      } else addImageFiles(files, null);
    };
    f.click();
  }
  // ---- 다이어그램(코드, mermaid): 코드 창 → POST /api/mermaid → PNG(assets/images/) → image 요소(mermaid 코드를 같이 둔다 - 속성 [다이어그램 코드 수정])
  const MERMAID_SAMPLE = "flowchart LR\n  A[요청] --> B{검토}\n  B -->|승인| C[처리]\n  B -->|거절| D[반려]";
  function codeDialog(title, value, hint, onOk) {
    const back = document.createElement("div");
    back.style.cssText = "position:fixed;inset:0;background:rgba(0,0,0,.35);z-index:60;display:flex;align-items:center;justify-content:center";
    back.innerHTML = `<div style="background:#fff;border-radius:14px;padding:16px 18px;width:min(640px,92vw);box-shadow:0 8px 30px rgba(0,0,0,.25);font:14px var(--font)"><h3 style="margin:0 0 8px;font-size:15px">${esc(title)}</h3><div class="hint" style="margin:0 0 6px">${hint}</div><textarea id="dlgCode" style="width:100%;min-height:220px;font:13px Consolas,monospace;border:1px solid var(--line);border-radius:8px;padding:8px">${esc(value)}</textarea><div style="display:flex;justify-content:flex-end;gap:6px;margin-top:10px"><button type="button" class="chip" id="dlgCancel">취소</button><button type="button" class="chip primary" id="dlgOk">그리기</button></div></div>`;
    document.body.appendChild(back);
    const ta = back.querySelector("#dlgCode"); ta.focus();
    const close = () => back.remove();
    back.querySelector("#dlgCancel").onclick = close;
    back.addEventListener("keydown", (e) => { if (e.key === "Escape") close(); if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) back.querySelector("#dlgOk").click(); });
    back.querySelector("#dlgOk").onclick = async () => { const ok = back.querySelector("#dlgOk"); ok.disabled = true; ok.textContent = "그리는 중…"; const done = await onOk(ta.value); if (done) close(); else { ok.disabled = false; ok.textContent = "그리기"; } };
  }
  async function renderMermaid(code, replaceEl) {
    const r = await api("POST", "/api/mermaid", { code, name: "diagram" });
    if (!r.ok) { toast("다이어그램을 그리지 못했습니다: " + ((r.data && r.data.error) || r.status), 8000); return false; }
    const s = slide(); if (!s) return false;
    const nw = r.data.w || 640, nh = r.data.h || 400, sc = Math.min(1, 800 / nw, 500 / nh), w = Math.max(8, Math.round(nw * sc)), h = Math.max(8, Math.round(nh * sc));
    snapshot();
    if (replaceEl) { replaceEl.src = r.data.src; replaceEl.mermaid = code; replaceEl.h = Math.max(8, Math.round(replaceEl.w * nh / nw)); }
    else { const el = { id: newElId(s), type: "image", x: Math.round(640 - w / 2), y: Math.round(360 - h / 2), w, h, src: r.data.src, mermaid: code }; s.elements.push(el); S.sel = el.id; }
    afterChange(); toast("다이어그램을 그렸습니다 - " + r.data.src); return true;
  }
  const mermaidDialog = (el) => codeDialog(el ? "다이어그램 코드 수정 (mermaid)" : "다이어그램 코드 (mermaid)", el ? el.mermaid || "" : MERMAID_SAMPLE,
    "flowchart · sequenceDiagram · classDiagram · stateDiagram · erDiagram · gantt · pie 등 mermaid 문법. 그리면 작업 공간 assets/images/ 에 PNG(+.mmd)로 저장되고 그림 요소가 된다. Ctrl+Enter = 그리기",
    (code) => renderMermaid(code.trim(), el));
  function wireImageDrop() {  // 캔버스에 그림 파일 끌어다 놓기(놓은 자리에) · 편집기 어디서나 Ctrl+V 그림(글 편집·메모·요청 입력 중이 아닐 때)
    const st = $("#stageWrap") || $("#stage"); if (!st) return;
    st.addEventListener("dragover", (e) => { if ([...e.dataTransfer.types].includes("Files")) { e.preventDefault(); st.classList.add("dropping"); } });
    st.addEventListener("dragleave", () => st.classList.remove("dropping"));
    st.addEventListener("drop", (e) => { st.classList.remove("dropping"); if (!e.dataTransfer.files.length) return; e.preventDefault(); e.stopPropagation(); addImageFiles(e.dataTransfer.files, toSlide(e)); });
    document.addEventListener("paste", (e) => {
      const t = e.target, tag = (t && t.tagName) || "";
      // 글 상자 · 표 칸 편집 중에 그림만 붙이면(글 없음) 편집기는 글만 받아 아무 일도 없었다 - 조용히 넘기지 않고 까닭을 알린다(PG-180). 글이 함께 있으면 전처럼 글을 붙인다
      if (S.editing && t && t.isContentEditable && S.editing.ed && S.editing.ed.contains(t) && e.clipboardData && !e.clipboardData.getData("text/plain")
        && [...(e.clipboardData.items || [])].some((it) => it.kind === "file" && /^image\//.test(it.type || ""))) { toast("글 편집 중에는 그림을 넣을 수 없습니다 - 편집을 끝낸 뒤(Esc) 붙이세요", 4000); return; }
      if (tag === "INPUT" || tag === "TEXTAREA" || (t && t.isContentEditable) || (t && t.closest && t.closest("#memo, #tab-reqs, .popover, .modal-back"))) return;  // 글 입력·메모·요청 양식은 제 처리기가 맡는다
      const dt = e.clipboardData; if (!dt || e.defaultPrevented) return;
      if (S.mode !== "edit" || S.editing || $("#present").classList.contains("show") || $("#addDlg").classList.contains("show") || (window.NexaKeys && NexaKeys.isOpen())) return;  // 발표 화면 · 대화 상자 · 도움말이 떠 있을 때는 받지 않는다(개체 키와 같은 기준)
      const files = []; for (const it of dt.items || []) if (it.kind === "file") { const f = it.getAsFile(); if (f && /^image\//.test(f.type || "")) files.push(f); }
      const plain = dt.getData("text/plain") || "", el0 = selEl();
      // 표 칸을 고른 채면 그 칸들에(메뉴의 붙여넣기와 같은 길 - 탭 구분 글)
      if (el0 && S.cell && S.cell.id === el0.id) {
        const CL0 = window.NexaClip || null, tb0 = CL0 && !CL0.asText(true) ? CL0.htmlTable(dt.getData("text/html")) : null;  // 밖에서 온 표(PowerPoint · Excel 의 칸 범위)는 서식까지 · Ctrl+Shift+V 는 글만
        if (tb0) { e.preventDefault(); cellsPasteBlock(blockOfHtml(tb0), CELL_FMT_HTML); }
        else if (plain) { e.preventDefault(); cellsPaste(plain); }
        return;
      }
      // 밖(PowerPoint · Excel · Word · 웹)에서 온 것 - 글로 붙여넣기(Ctrl+Shift+V) = 새 글 상자 / 표 = 편집할 수 있는 표 요소(사용자 결정 2026-12-12) / 그림 = 그림 / 글 = 새 글 상자
      const CL = window.NexaClip || null;
      if (CL && CL.asText(true)) { if (plain.trim()) { e.preventDefault(); addTextEl(plain); } return; }
      const html = dt.getData("text/html") || "";
      // 아래 길 - pd = 받았다(기본 동작 막기). Word 그림(file:// 주소)을 서버에서 받아 본 뒤에 다시 탈 수 있게 함수로(그때는 이미 막았다)
      const route = (pd) => {
        // 표와 글이 섞인 HTML(Word · 웹 · 페이지 본문 범위) - 글은 글 상자 · 표는 표 객체로 차례대로(F2). 표 하나뿐이면 아래 표 길(전과 같다)
        // 페이지 본문 범위의 그림(data-nexa-page)은 그림 요소로(F4) - 그림이 섞였으면 이 길(그림만이어도)
        const parts = CL && CL.htmlParts ? CL.htmlParts(html, { pics: true }) : null;
        if (parts && parts.parts.some((p) => p.kind === "image")) { pd(); pasteHtmlParts(parts); return; }
        if (parts && parts.parts.length > 1 && parts.parts.some((p) => p.kind === "table")) { pd(); addHtmlParts(parts); return; }
        const tb = CL ? CL.htmlTable(html) : null;
        if (tb && (tb.rows.length > 1 || tb.rows[0].length > 1)) { pd(); addTableObj(tb); return; }  // PowerPoint · Excel · 웹의 표 → 표 객체(칸 서식 · 열 너비 · 병합까지). 한 칸짜리(Excel 한 셀 · 웹의 배치용 표)는 표가 아니라 글로
        const plainPaste = () => { if (files.length && !(CL && CL.textOverPic && CL.textOverPic({ html, plain }))) addImageFiles(files, null); else if (plain.trim()) addRichText(html, plain); };  // Excel 칸 · 한 칸 표 = 그림보다 글(F12) · 서식 있는 글 = 슬라이드 글 표기로(F8 - 없으면 전과 같은 글 상자)
        // PowerPoint 도형(이 PC 클립보드의 고유 형식)이면 요소로 · 아니면 아래와 같게. 물을지는 세 화면 공용 판정(NexaClip.pptAsk - Word · Excel 의 보통 글 · 표는 묻지 않는다 · F3)
        const png = files.find((f) => f.type === "image/png") || null;
        if (CL && CL.pptAsk && CL.pptAsk({ html, plain, png }) && pptPaste(png, plain, plainPaste, html)) { pd(); return; }
        if (files.length || plain.trim()) { pd(); plainPaste(); }
      };
      // Word 의 글 + 그림 - 그림은 HTML 에 이 PC 임시 파일 주소(file://) 또는 브라우저가 읽어 넣은 data: 로 온다. 이 작업 공간에 두면(NexaClip.pastePics · clipPics - 페이지 · 시트와 같은 공용 기준)
      // 글 상자 · 표 · 그림 요소로 차례대로(F18 - 전에는 그림 또는 글 한쪽만). 못 받으면(다른 기기) 전과 같은 길
      const fsrc = CL && CL.pastePics && CL.clipPics && plain.trim().length >= 4 ? CL.pastePics(html) : [];  // Excel 범위(표 · 칸 그림)는 빈 목록 = 전과 같은 표 길
      if (fsrc.length && S.id) {
        e.preventDefault();
        CL.clipPics({ api, deck: S.id, plain, urls: fsrc }).then((map) => {
          const p2 = Object.keys(map).length ? CL.htmlParts(html, { pics: true, files: map }) : null;
          if (p2 && p2.parts.some((p) => p.kind === "image")) pasteHtmlParts(p2); else route(() => {});
        }, () => route(() => {}));
        return;
      }
      route(() => e.preventDefault());
    });
  }
  // ---- 삽입 패널: 한 단에 검색 + 묶음별 타일(하위 메뉴 없음). 글자를 치면 바로 걸러지고 Enter 는 첫 타일. Canva·Figma 의 '요소' 패널 꼴
  function insertItems() {
    const base = [["text", "T", "글자", "텍스트 text"], ["bullets", "≡", "글머리 목록", "bullets list 번호"], ["pill", "◖◗", "칩", "pill badge 태그"],
      ...[...NexaShape.kindList("slide", "closed"), ...NexaShape.kindList("slide", "line")].map(([k, l]) => [k, (BASIC_SHAPE_TILE[k] || ["▭"])[0], l, (BASIC_SHAPE_TILE[k] || ["", ""])[1]])];  // 도형 다섯 = 공용 목록(페이지 · 시트 넣기와 같은 이름 · 차례)
    const data = [["table", "▦", "표", "table 격자 렌더"], ["tableobj", "▦+", "표 객체", "table object cells 셀 서식"], ["sheetlink", "▦⇢", "시트에서 표·차트", "sheet 시트 엑셀 연결 link 범위"], ["code", "{ }", "코드", "code sql"]].concat(CHART_KINDS.map(([k, i, l]) => [`chart:${k}`, i, l, `차트 chart ${k}`]));
    const icons = Render.iconNames().map(([k, ko]) => [`icon:${k}`, `<svg viewBox="0 0 24 24" width="22" height="22"><g>${(Render.ICONS ? Render.ICONS[k] : null) ? "" : ""}</g>${iconSvgInner(k)}</svg>`, ko, `아이콘 icon ${k}`]);
    const media = [["imgfile", "🖼", "그림 파일", "image photo 사진 업로드"], ["image", "🏷", "로고", "brand logo"], ["mermaid", "⤳", "다이어그램 코드", "mermaid flowchart sequence 코드"]];
    const shapeCats = NexaShape.presetCats().map(([cat, ks]) => [cat, ks.map(([k, ko]) => [`shape:${k}`, shapeIcon(k, 34, 26), ko, `도형 shape ${k} ${cat}`])]);  // 도형 = 갈래(PRESET_CATS)마다 한 묶음
    const diagrams = DIAGRAMS.map(([k, i, l]) => [`diagram:${k}`, i, l, `다이어그램 diagram smartart ${k}`]);
    return [["기본", base], ["데이터", data], ["미디어", media], ...shapeCats, ["아이콘", icons], ["다이어그램", diagrams]];
  }
  function iconSvgInner(k) { const el = { type: "icon", icon: k, w: 24, h: 24, fill: "primary", color: "white" }; const m = Render.renderElement(el, 1).match(/<g[^>]*>([\s\S]*?)<\/g>/); return m ? `<g>${m[1]}</g>` : ""; }
  function runInsert(kind) {
    if (kind === "imgfile") return imagePick(null);
    if (kind === "mermaid") return mermaidDialog(null);
    if (kind === "sheetlink") return sheetLinkDialog();
    if (kind.startsWith("diagram:")) return addDiagram(kind.slice(8));
    return addEl(kind);
  }
  // ---- 시트 → 슬라이드 연결: 시트 범위를 표·차트로 넣고(요소 link {deck, tab, range, as, header}), 덱을 열 때·[시트에서 새로 고침] 에 원본 값으로 맞춘다
  const linkData = (el) => JSON.stringify(el.link.as === "chart" ? [el.categories, el.series, el.numFmt || null] : [el.rows]);
  async function sheetRange(lk) {
    const q = new URLSearchParams({ deck: lk.deck, tab: lk.tab, range: lk.range, as: lk.as === "chart" ? "chart" : "table", header: lk.header === false ? "0" : "1" });
    const r = await api("GET", `/api/sheet-range?${q}`);
    return r.ok ? r.data : { error: (r.data && r.data.error) || r.status };
  }
  function applyLink(el, d) {
    if (el.link.as === "chart") { el.categories = d.categories; el.series = d.series; if (d.numFmt) el.numFmt = d.numFmt; else delete el.numFmt; }
    else { el.rows = d.rows; const n = (d.rows[0] || []).length; if (!el.colW || el.colW.length !== n) el.colW = Array(n).fill(1); }
  }
  /** 연결된 요소 새로 고침 - only 를 주면 그 요소만. 바뀐 것이 있으면 한 번의 실행 취소로 */
  async function refreshLinks(only, quiet) {
    if (!S.deck) return;
    const els = only ? [only] : S.deck.slides.flatMap((sl) => sl.elements.filter((e) => e.link && e.link.deck));
    if (!els.length) return;
    const got = await Promise.all(els.map((e) => sheetRange(e.link)));
    const bad = got.filter((d) => d.error).length, chg = [];
    els.forEach((e, i) => { const d = got[i]; if (d.error) return; const t = { link: e.link, ...e }; applyLink(t, d); if (linkData(t) !== linkData(e)) chg.push([e, d]); });
    if (chg.length) { snapshot(); for (const [e, d] of chg) applyLink(e, d); afterChange(); }
    if (chg.length || !quiet) toast(chg.length ? `시트 연결 ${chg.length}개를 원본 값으로 새로 고쳤습니다` + (bad ? ` · ${bad}개는 원본을 찾지 못함` : "") : bad ? `시트 연결 ${bad}개의 원본을 찾지 못했습니다` : "시트 원본과 같습니다", chg.length ? 4000 : 2400);
  }
  async function sheetLinkDialog() {
    const sheets = (S.decks || []).filter((d) => d.kind === "sheet");
    if (!sheets.length) { toast("이 작업 공간에 시트가 없습니다 - 덱 메뉴 ☰ → 새 시트로 만듭니다", 4500); return; }
    document.querySelectorAll(".lnkDlg").forEach((d) => d.remove());
    const dlg = document.createElement("div"); dlg.className = "lnkDlg menu";
    dlg.innerHTML = `<div class="h">시트에서 표·차트 넣기</div>
      <label>시트 <select data-k="deck">${sheets.map((d) => `<option value="${esc(d.id)}">${esc(d.title || d.id)}</option>`).join("")}</select></label>
      <label>탭 <select data-k="tab"></select></label>
      <label>범위 <input data-k="range" value="A1:D10" spellcheck="false"></label>
      <label>넣기 <select data-k="as"><option value="table">표</option>${CHART_KINDS.map(([k, , l]) => `<option value="chart:${k}">차트 - ${esc(l)}</option>`).join("")}</select></label>
      <label class="ck"><input type="checkbox" data-k="header" checked> 첫 줄은 머리글(차트는 계열 이름)</label>
      <div class="hint">원본 시트 값이 바뀌면 덱을 열 때 따라 바뀝니다(오른쪽 클릭 → 시트에서 새로 고침).</div>
      <div class="err"></div>
      <div class="acts"><button data-a="ok" class="primary">넣기</button><button data-a="no">취소</button></div>`;
    Object.assign(dlg.style, { left: "50%", top: "120px", transform: "translateX(-50%)", position: "fixed", width: "360px", padding: "10px 12px" });
    document.body.appendChild(dlg);
    const q = (k) => dlg.querySelector(`[data-k="${k}"]`);
    const loadTabs = async () => {
      const r = await api("GET", `/api/deck/${encodeURIComponent(q("deck").value)}`);
      q("tab").innerHTML = r.ok ? (r.data.sheets || []).map((t) => `<option value="${esc(t.id)}">${esc(t.name || t.id)}</option>`).join("") : "";
    };
    q("deck").onchange = loadTabs; await loadTabs();
    dlg.addEventListener("click", async (e) => {
      const b = e.target.closest("[data-a]"); if (!b) return;
      if (b.dataset.a === "no") { dlg.remove(); return; }
      const as = q("as").value, lk = { deck: q("deck").value, tab: q("tab").value, range: q("range").value.trim().toUpperCase(), as: as === "table" ? "table" : "chart", header: q("header").checked };
      const d = await sheetRange(lk);
      if (d.error) { dlg.querySelector(".err").textContent = "가져오지 못했습니다: " + d.error; return; }
      const s = slide(); if (!s) return;
      const part = S.deck.part || "day1";
      let el;
      if (lk.as === "chart") { el = { ...chartBase(as.slice(6)), link: lk }; }
      else { const n = d.rows.length; el = { type: "table", x: 64, y: 184, w: 760, h: Math.min(480, 32 * n), rows: [], colW: [], size: 14, headFill: `${part}-container`, headColor: `on-${part}-container`, rule: "surface-container-high", link: lk }; }
      applyLink(el, d);
      snapshot(); el.id = newElId(s); s.elements.push(el); S.sel = el.id; afterChange();
      dlg.remove(); toast(`${lk.range} 를 ${lk.as === "chart" ? "차트" : "표"}로 넣었습니다 - 원본 시트와 연결됨`, 3500);
    });
  }
  /** ＋ 넣기 패널 = 공용(nexa-cmd.js NexaCmd.insert - 세 화면 같은 패널 · 같은 꼴: 검색 칸 + 묶음 타일). 타일 = 등록표에서 ins 가 있는 명령(아래 slideCommands 의 ins:<종류>) */
  function addMenu(btn) { NexaCmd.insert(btn, { hint: "기능 찾기 <kbd>Alt</kbd>+<kbd>Q</kbd> · 명령 팔레트 <kbd>Ctrl</kbd>+<kbd>K</kbd> 에서도 넣을 수 있습니다" }); }
  /** 화면 배치 초기화 - ⋯ 더보기 · 기능 찾기가 같이 쓴다(키를 지워 기본값으로) */
  function resetLayout() { ["mode", "btab", "bfold", "noright", "norail", "railW", "rightW", "bottomH", "maxi", "langTag"].forEach((k) => { try { localStorage.removeItem("nexa-" + k); } catch (err) { /* 저장소 없음 */ } }); location.reload(); }
  function toggleLangTag() { LS.set("langTag", LS.get("langTag", "1") === "1" ? "0" : "1"); renderMarks(); renderProps(); }
  // ---- 기능 찾기(Alt+Q · 🔍 · Ctrl+K · /) = 공용 창(nexa-cmd.js). 넣기 + 동작을 글자로 찾아 Enter · 최근 쓴 것이 위(nexa-cmd-recent - 전과 같은 키)
  //   열 때마다 불린다(지금 고른 요소에 따라 못 쓰는 항목이 바뀐다) - 넣기 항목(ins:<종류>)은 ＋ 넣기 패널의 타일과 같은 것
  const WHY_EL = "요소를 고른 뒤", WHY_SEL2 = "요소를 둘 이상 고른 뒤", WHY_GROUP = "묶음을 고른 뒤", WHY_CHART = "차트를 고른 뒤", WHY_EDIT = "편집 모드에서";
  function slideCommands() {
    const el = selEl(), sel = selEls().length, edit = S.mode === "edit";
    const ins = insertItems().flatMap(([g, items]) => items.map(([k, i, l, kw]) => ({ id: "ins:" + k, insKey: k, icon: i, label: `${l}`, group: `넣기 · ${g}`, ins: g, kw: (l + " " + (kw || "")).toLowerCase(), run: () => runInsert(k) })));
    const btn = (id) => { const b = $("#" + id); if (b) b.click(); else toast("지금은 쓸 수 없습니다"); };
    const cmds = [
      { id: "present", label: "발표 (처음부터)", key: "F5", kw: "발표 present play", run: () => present(false) },
      { id: "presentCur", label: "발표 (지금 슬라이드부터)", key: "Shift+F5", kw: "발표 present", run: () => present(true) },
      { id: "pptx", label: "PPTX 내보내기", kw: "export pptx 파워포인트", run: () => doExport() },
      { id: "pdf", label: "PDF 내보내기", kw: "export pdf 인쇄", run: () => doExportPdf() },
      ...(HUB_WS ? [{ id: "share", label: "공유 링크… (보기 전용)", kw: "share link 공유 링크 보기 전용", run: () => shareDlg() }] : []),
      { id: "check", label: "레이아웃 검사", kw: "check 검사 겹침 넘침", run: () => btn("chkBtn") },
      { id: "aifix", label: "레이아웃 고치기 (세션에 요청)", kw: "fix ai 세션 고치기", run: () => btn("aiFixBtn") },
      { id: "polish", label: "다듬기 (세션에 요청)", kw: "polish 다듬기 ai", run: () => btn("aiPolishBtn") },
      { id: "dupSlide", label: "슬라이드 복제", kw: "slide duplicate 복제", run: () => dupSlide(S.cur) },
      { id: "delSlide", label: "슬라이드 삭제", kw: "slide delete 삭제", run: () => delSlide(S.cur) },
      { id: "group", label: "묶기", key: "Ctrl+G", kw: "group 묶음", disabled: sel < 2, why: WHY_SEL2, run: () => groupSel() },
      { id: "ungroup", label: "묶음 풀기", key: "Ctrl+Shift+G", kw: "ungroup", disabled: !el || el.type !== "group", why: WHY_GROUP, run: () => ungroupSel() },
      { id: "dup", label: "요소 복제", key: "Ctrl+D", kw: "duplicate", disabled: !el, why: WHY_EL, run: () => dupEl() },
      { id: "del", label: "요소 삭제", key: "Delete", kw: "delete remove", disabled: !el, why: WHY_EL, run: () => delEl() },
      { id: "front", label: "맨 앞으로", kw: "z order front", disabled: !el, why: WHY_EL, run: () => zorder("front") },
      { id: "back", label: "맨 뒤로", kw: "z order back", disabled: !el, why: WHY_EL, run: () => zorder("back") },
      { id: "maxi", label: "최대화 배치 켜기/끄기", key: "Ctrl+Shift+M", kw: "maximize layout 배치", run: () => setMaxi(!document.body.classList.contains("maxi")) },
      { id: "right", label: "오른쪽 패널 보이기/숨기기", key: "Ctrl+\\", kw: "panel 패널", run: () => toggleRight() },
      { id: "rail", label: "슬라이드 미리보기 보이기/숨기기", key: "Ctrl+Shift+\\", kw: "rail thumbnail 미리보기 왼쪽", run: () => toggleRail() },
      { id: "zoomFit", label: "화면 맞춤", key: "Ctrl+0", kw: "zoom fit 확대", run: () => setZoom(null) },
      { id: "find", label: "찾기/바꾸기 (덱 전체)", key: "Ctrl+F", kw: "find replace 찾기 바꾸기 검색", run: () => openFind(undefined, true) },
      { id: "import", label: "다른 덱에서 장 가져오기", kw: "import reuse slides 가져오기 다른 덱", run: () => openImportDlg() },
      { id: "fmtcopy", label: "서식 복사", key: "Ctrl+Shift+C", kw: "format painter 서식 복사", disabled: !el, why: WHY_EL, run: () => fmtCopy(false) },
      { id: "tidy", label: "자동 정리 (검사 결과 - 안으로·상자 늘리기)", kw: "tidy auto fix 정리 자동", run: () => autoTidy() },
      { id: "charttbl", label: "차트 데이터 표로 편집", kw: "chart data table 차트 데이터", disabled: !el || el.type !== "chart", why: WHY_CHART, run: () => openChartTable(el) },
      { id: "help", label: "단축키 도움말", key: "?", kw: "help shortcuts 단축키", run: () => showHelp() },
      // 0.26.54 - 머리줄 · ⋯ 더보기 · 슬라이드 메뉴에만 있던 것(실행 = 그 메뉴가 부르던 함수 그대로)
      { id: "save", label: "저장", key: "Ctrl+S", kw: "save 저장", run: () => save() },
      { id: "undo", label: "실행 취소", key: "Ctrl+Z", kw: "undo 되돌리기", run: () => undo() },
      { id: "redo", label: "다시 실행", key: "Ctrl+Y", kw: "redo", run: () => redo() },
      { id: "newSlide", label: "아래에 새 슬라이드", kw: "new slide add 슬라이드 추가 넣기", run: () => openAddDlg() },
      { id: "slideType", label: "슬라이드 유형 바꾸기", kw: "layout change type 레이아웃 유형", run: () => openAddDlg("replace") },
      { id: "memo", label: "이 슬라이드에 요청 메모", kw: "memo request 요청 메모 ai", run: () => openMemo({ element: null }) },
      { id: "selAll", label: "모두 고르기", key: "Ctrl+A", kw: "select all 전체 선택", disabled: !edit, why: WHY_EDIT, run: () => { if (slide()) setSelection(slide().elements.filter((x) => !x.locked).map((x) => x.id)); } },
      { id: "fwd", label: "앞으로", key: "Ctrl+]", kw: "z order forward 순서", disabled: !el, why: WHY_EL, run: () => zorder("fwd") },
      ...NexaShape.alignCommands(slideAlign()),
      NexaShape.lockCommand({ n: edit ? sel : 0, on: sel > 0 && selEls().every((x) => x.locked), run: () => toggleLock() }),
      ...NexaShape.lineCommands({ nDash: edit ? selEls().filter((x) => !x.locked && (isLine(x) || hasStroke(x))).length : 0, nArrow: edit ? selEls().filter((x) => !x.locked && isLine(x)).length : 0, run: (w) => { switchTab("props"); renderProps(); NexaShape.lineFocus($("#tab-props"), w); } }),  // 선 모양… · 화살촉…(0.26.62 - 세 편집기 같은 id lineDash · arrowHeads · 속성 탭의 공용 칸으로)
      ...NexaShape.fxCommands({ nTone: edit ? selEls().filter((x) => !x.locked && x.type === "image").length : 0, nFx: edit ? selEls().filter((x) => !x.locked && (x.type === "image" || ["rect", "ellipse", "pill", "text", "shape"].includes(x.type))).length : 0, run: (w) => { switchTab("props"); renderProps(); NexaShape.fxFocus($("#tab-props"), w); } }),  // 그림 톤… · 효과…(0.26.63 - 세 편집기 같은 id picTone · objEffect)
      NexaShape.linkCommand({ n: edit && el && !el.locked && !isLine(el) && !(el.link && typeof el.link === "object") ? 1 : 0, run: () => objLinkFocus() }),  // 개체 링크…(0.26.61 - 세 편집기 같은 id objLink · 속성 탭의 링크 칸으로)
      ...NexaShape.flipCommands({ n: edit ? selEls().filter(TURNABLE).length : 0, run: (k) => mutate((x) => { if (x["flip" + k]) delete x["flip" + k]; else x["flip" + k] = true; }, TURNABLE) }),  // 뒤집기(0.26.59 - 세 편집기 같은 id flipH · flipV · 고른 것마다 제자리에서) · 잠금 / 잠금 풀기(0.26.58 - 세 편집기 같은 이름 · id lock)  // 맞춤: 왼쪽 … 세로 간격 같게(0.26.57 - 세 편집기 같은 8개 · 고른 것이 조건에 안 맞으면 흐리게 + 까닭)
      { id: "bwd", label: "뒤로", key: "Ctrl+[", kw: "z order backward 순서", disabled: !el, why: WHY_EL, run: () => zorder("bwd") },
      { id: "modeEdit", label: "편집 모드", key: "E", kw: "edit mode 편집", run: () => setMode("edit") },
      { id: "modePick", label: "선택 모드 (요청 메모)", key: "M", kw: "pick mode 선택 메모", run: () => setMode("pick") },
      { id: "modeDraw", label: "그리기 모드 (영역에 요청 메모)", key: "D", kw: "draw mode 그리기 펜", run: () => setMode("draw") },
      { id: "pptxFont", label: "PPTX 내보내기 - 글꼴 포함", kw: "export pptx embed font 글꼴 포함", run: () => doExport(true) },
      { id: "handout3", label: "유인물 PDF - 쪽당 3장 + 메모 줄", kw: "handout pdf 유인물", run: () => doExportPdf("h3") },
      { id: "render", label: "PowerPoint 렌더 미리보기", kw: "render powerpoint preview 렌더 미리보기", run: () => doRender() },
      { id: "fonts", label: "글꼴 세트 바꾸기…", kw: "font set preset 글꼴 세트 서체", run: () => moreMenu($("#moreBtn")) },
      { id: "fontsShow", label: "글꼴 설정 보기·수정", kw: "font settings 글꼴 설정", run: () => showFonts() },
      { id: "langTag", label: "코드 언어 이름표 표시", kw: "code language tag 코드 이름표", run: () => toggleLangTag() },
      ...(CMT ? [{ id: "comment", label: "새 댓글", key: "Ctrl+Alt+M", kw: "comment 댓글 메모", disabled: () => !!CMT.menuItem().disabled, why: "댓글을 달 수 있는 자리에서", run: () => CMT.menuItem().act() }] : []),
      ...(window.NexaPrefs ? [{ id: "prefs", label: "옵션…", kw: "options preferences settings 옵션 설정 성능", run: () => NexaPrefs.open() }] : []),
      { id: "resetLayout", label: "편집기 화면 배치 초기화", kw: "reset layout 배치 초기화", run: () => resetLayout() },
    ].map((c) => ({ group: "동작", ...c }));
    return [...cmds, ...ins];
  }
    // ---- 찾기/바꾸기(Ctrl+F · Ctrl+H) - 덱 전체의 글·글머리·표 셀·차트 라벨·노트. 찾기 · 바꾸기 모두 글자 그대로(Aa · ab · .* - 공용 NexaSearch.exact · DR-P37)
  function textSlots(s, withNotes) {  // → [{label, get(), set(v)}] 글을 담은 자리 전부
    const out = [];
    const slot = (label, el, get, set) => out.push({ label, el, get, set });
    for (const e of s.elements) {
      const L = `${TYPE_KO[e.type] || e.type} ${e.id}`;
      if (e.text != null && (TEXTY.has(e.type) || e.type === "code" || e.type === "plan")) slot(L, e, () => String(e.text), (v) => { e.text = v; });
      if (e.type === "bullets") { const walk = (list) => (list || []).forEach((it, i) => { if (it && typeof it === "object") { slot(L, e, () => String(it.text || ""), (v) => { it.text = v; }); walk(it.sub); } else slot(L, e, () => String(it), (v) => { list[i] = v; }); }); walk(e.items); }  // 하위의 하위(3~5단계)까지
      if (e.type === "table") (e.rows || []).forEach((r, i) => r.forEach((c, j) => slot(`${L} (${i + 1},${j + 1})`, e, () => String(c), (v) => { e.rows[i][j] = v; })));
      if (e.type === "table-obj") objRows(e).forEach((r, i) => (r.cells || []).forEach((c, j) => { if (c && typeof c === "object") slot(`${L} (${i + 1},${j + 1})`, e, () => cellVal(c), (v) => { c.v = v; }); else slot(`${L} (${i + 1},${j + 1})`, e, () => cellVal(c), (v) => { r.cells[j] = v; }); }));
      if (e.type === "plan-table") (e.rows || []).forEach((r) => { (r.cells || []).forEach((c, j) => slot(L, e, () => String(c), (v) => { r.cells[j] = v; })); if (r.note) slot(L, e, () => String(r.note), (v) => { r.note = v; }); });
      if (e.type === "chart") { if (e.title) slot(L, e, () => String(e.title), (v) => { e.title = v; }); (e.categories || []).forEach((c, i) => slot(L, e, () => String(c), (v) => { e.categories[i] = v; })); (e.series || []).forEach((sr) => slot(L, e, () => String(sr.name || ""), (v) => { sr.name = v; })); }
      if (e.type === "group") for (const c of e.children || []) { const inner = textSlots({ elements: [c] }, false); inner.forEach((x) => { x.label = `묶음 ${e.id} › ${x.label}`; x.el = e; }); out.push(...inner); }
    }
    if (withNotes && s.notes) slot("노트", null, () => String(s.notes), (v) => { s.notes = v; });
    return out;
  }
  // 창은 공용(search.js NexaSearch.box · 세 화면 같은 모양 · 같은 규칙 - DR-P34~P37). 여기는 슬라이드 어댑터: 덱 전체의 글 자리를 훑고 · 그 장의 그 요소를 고르고 · 그 자리의 글을 바꾼다
  /** 일치 목록(장 순서 → 글 자리 순서 → 자리 안 위치) - 일치 하나가 한 항목 [{si, k, from, to, ord}] */
  function findHits(fx, ex) {
    const out = [];
    S.deck.slides.forEach((s, si) => textSlots(s, ex.fbNotes).forEach((sl, k) => {
      for (const [from, to] of fx.spans(sl.get())) out.push({ si, k, from, to, el: sl.el ? sl.el.id : null, ord: [si, k, from] });
    }));
    return out;
  }
  function findShow(h) { goSlide(h.si); if (h.el) select(h.el); }
  /** 일치들을 바꾼다 → 바꾼 일치 수(실행 취소 한 번). 글 자리는 지금 덱에서 다시 찾는다(그 사이 덱이 밖에서 바뀌었어도 옛 객체에 쓰지 않게) · 일치가 그 자리에 없으면 건너뛴다 */
  function findReplace(hs, rep, fx, ex) {
    const by = new Map();
    for (const h of hs) { const key = h.si + ":" + h.k; if (!by.has(key)) by.set(key, []); by.get(key).push(h); }
    const plan = [];
    for (const list of by.values()) {
      const s = S.deck.slides[list[0].si], sl = s && textSlots(s, ex.fbNotes)[list[0].k]; if (!sl) continue;
      const t = sl.get(), sp = fx.spans(t);
      let nt = t, n = 0;
      for (const h of list.slice().sort((p, r) => r.from - p.from)) {
        if (!sp.some(([f0, t0]) => f0 === h.from && t0 === h.to)) continue;
        nt = nt.slice(0, h.from) + rep + nt.slice(h.to); n++;
      }
      if (n && nt !== t) plan.push({ sl, nt, n });
    }
    if (!plan.length) return 0;
    snapshot(); let n = 0;
    for (const x of plan) { x.sl.set(x.nt); n += x.n; }
    afterChange(true); toast(`${n}곳을 바꿨습니다 (Ctrl+Z 로 되돌리기)`);
    return n;
  }
  let findSeed = null;
  const FIND = NexaSearch.box({
    key: "find", pos: { top: 96, right: 404 },
    extras: [{ id: "fbNotes", label: "노트 포함", checked: true }],
    hits: findHits, show: findShow, replace: findReplace,
    // 지금 장의 처음부터(이전은 지금 장 앞에서)
    cursor: () => [S.cur, -1, -1],
    // 미리 채우기(DP-P57) - 열기 전에 고른 글이 한 줄 · 80자 이하면 그것으로 덮어쓴다
    seed: () => { const t = String(findSeed || "").trim(); findSeed = null; return t && t.length <= 80 && !/[\r\n]/.test(t) ? t : null; },
  });
  /** 찾기 상자를 연다 - pre = 미리 채울 글(없으면 지금 고른 글) · replace = 바꾸기 줄도(Ctrl+H · 명령 창), 아니면 찾기만(Ctrl+F) */
  function openFind(pre, replace) {
    closeMenu(); if (!S.deck) return;
    findSeed = typeof pre === "string" ? pre : String((window.getSelection && window.getSelection()) || "");
    FIND.open(!!replace);
  }
  // ---- 다른 덱에서 장 가져오기 - 썸네일 메뉴·팔레트. 고른 장을 지금 장 다음에(슬라이드 id 는 새로, 요소 id 는 그대로)
  async function openImportDlg() {
    closeMenu(); if (!S.deck) return;
    const r = await api("GET", "/api/decks"); if (!r.ok) { toast("덱 목록을 읽지 못했습니다"); return; }
    const decks = r.data.filter((d) => d.id !== S.id && d.kind !== "sheet");  // 시트 문서에는 장이 없다
    if (!decks.length) { toast("이 작업 공간에 다른 덱이 없습니다 - 덱 탭의 ＋ 로 만들 수 있습니다"); return; }
    const back = document.createElement("div"); back.id = "impDlg";
    back.innerHTML = `<div class="box"><h3 style="margin:0 0 8px">다른 덱에서 장 가져오기</h3><div class="fr"><label>덱</label><select class="ideck">${decks.map((d) => `<option value="${esc(d.id)}">${esc(d.title)} (${d.slides}장)</option>`).join("")}</select><button class="chip sm" data-ia="all">모두 선택</button><button class="chip sm" data-ia="none">선택 해제</button></div>
      <div class="list"></div><div class="acts"><span class="hint icnt"></span><button class="chip sm primary" data-ia="go">지금 장 다음에 가져오기</button><button class="chip sm" data-ia="close">닫기</button></div></div>`;
    document.body.appendChild(back);
    const sel = back.querySelector(".ideck"), list = back.querySelector(".list"), cnt = back.querySelector(".icnt");
    let deck = null;
    const load = async () => { list.innerHTML = `<div class="hint" style="padding:10px">읽는 중…</div>`; const d = await api("GET", `/api/deck/${encodeURIComponent(sel.value)}`); if (!d.ok) { list.innerHTML = `<div class="hint">읽지 못했습니다</div>`; return; } deck = d.data;
      list.innerHTML = deck.slides.map((s, i) => `<label class="it"><input type="checkbox" data-i="${i}"><span class="g">${i + 1}</span><span class="l">${esc(slideTitle(s))}${s.hidden ? " · 숨김" : ""}</span><span class="hint">${esc(s.layout || "")}</span></label>`).join(""); count(); };
    const count = () => { cnt.textContent = `${list.querySelectorAll("input:checked").length}장 선택`; };
    sel.addEventListener("change", load); list.addEventListener("change", count);
    back.addEventListener("click", (e) => {
      const b = e.target.closest("[data-ia]"); if (!b) return;
      if (b.dataset.ia === "close") back.remove();
      else if (b.dataset.ia === "all" || b.dataset.ia === "none") { list.querySelectorAll("input").forEach((c) => { c.checked = b.dataset.ia === "all"; }); count(); }
      else if (b.dataset.ia === "go" && deck) {
        const picked = [...list.querySelectorAll("input:checked")].map((c) => clone(deck.slides[+c.dataset.i])); if (!picked.length) { toast("가져올 장을 고르세요"); return; }
        snapshot(); let at = S.cur + 1;
        for (const s of picked) { s.id = newSlideId(); delete s.hidden; S.deck.slides.splice(at++, 0, s); }
        S.cur = at - 1; S.sel = null; afterChange(true); back.remove(); toast(`${picked.length}장을 가져왔습니다 (Ctrl+Z 로 되돌리기)`);
      }
    });
    back.addEventListener("mousedown", (e) => { if (e.target === back) back.remove(); });
    await load();
  }
  // ---- 발표 중 펜·레이저 - Ctrl+P 펜(그린 것은 장을 넘기면 지움) · Ctrl+L 레이저 · E 지우기
  const INK = { pen: false, laser: false, down: false };
  function inkCanvas() { let c = $("#presentInk"); if (!c) { c = document.createElement("canvas"); c.id = "presentInk"; $("#present").appendChild(c); const d = document.createElement("div"); d.id = "presentLaser"; $("#present").appendChild(d); } if (c.width !== innerWidth || c.height !== innerHeight) { c.width = innerWidth; c.height = innerHeight; } return c; }
  function inkClear() { const c = $("#presentInk"); if (c) c.getContext("2d").clearRect(0, 0, c.width, c.height); }
  function inkMode(kind) { if (kind === "pen") { INK.pen = !INK.pen; if (INK.pen) INK.laser = false; } else { INK.laser = !INK.laser; if (INK.laser) INK.pen = false; } inkCanvas(); $("#present").classList.toggle("pen", INK.pen); $("#present").classList.toggle("laser", INK.laser); if (!INK.laser) $("#presentLaser").style.display = "none"; toast(INK.pen ? "펜 - 끌어서 그리기 · E 지우기 · Ctrl+P 끄기" : INK.laser ? "레이저 포인터 - Ctrl+L 끄기" : "펜·레이저 끔", 1800); }
  function inkWire() {
    const P = $("#present");
    P.addEventListener("pointerdown", (e) => { if (!INK.pen || e.button !== 0) return; INK.down = true; const c = inkCanvas(), g = c.getContext("2d"); g.lineCap = "round"; g.lineJoin = "round"; g.strokeStyle = "#ff3b30"; g.lineWidth = 3; g.beginPath(); g.moveTo(e.clientX, e.clientY); e.stopPropagation(); e.preventDefault(); }, true);
    P.addEventListener("pointermove", (e) => { if (INK.laser) { const d = $("#presentLaser"); d.style.display = "block"; d.style.left = e.clientX + "px"; d.style.top = e.clientY + "px"; } if (!INK.pen || !INK.down) return; const g = inkCanvas().getContext("2d"); g.lineTo(e.clientX, e.clientY); g.stroke(); }, true);
    P.addEventListener("pointerup", (e) => { if (INK.pen && INK.down) { INK.down = false; e.stopPropagation(); } }, true);
    P.addEventListener("click", (e) => { if (INK.pen) { e.stopPropagation(); } }, true);  // 펜 중에는 클릭으로 장을 넘기지 않는다
  }
  // ---- 노트 탭 칩 - 세션이 노트만 채우게(본문 불변)
  function notesChips() {
    const host = $("#notesChips"); if (!host) return;
    host.innerHTML = `<button class="chip sm" data-nq="one" title="세션이 이 슬라이드의 발표자 노트를 씁니다 - 본문은 바꾸지 않음">✨ 이 장 노트 쓰기</button><button class="chip sm" data-nq="all" title="세션이 노트가 빈 모든 슬라이드의 노트를 씁니다">✨ 빈 노트 모두 쓰기</button><button class="chip sm ghost" id="notesClr" data-nq="clear" title="이 슬라이드의 노트를 비웁니다 (Ctrl+Z 로 되돌리기)">지우기</button>`;
    host.onclick = (e) => { const b = e.target.closest("[data-nq]"); if (!b) return;
      if (b.dataset.nq === "clear") { const s = slide(); if (!s || !s.notes) return; snapshot(); s.notes = ""; $("#notesTa").value = ""; S.dirty = true; setStatus("dirty", "저장 대기"); renderNotes(); scheduleSave(); toast("노트를 비웠습니다 (Ctrl+Z 로 되돌리기)"); return; }
      if (b.dataset.nq === "one") quickRequest("이 슬라이드의 발표자 노트(notes)를 써 줘 - 본문·요소는 바꾸지 말고 노트만 채울 것. 발표자가 말할 흐름(도입 → 핵심 → 근거 → 다음 장 연결)을 3~6문장으로, 원문(각주 근거)의 의미는 바꾸지 말 것.");
      else quickRequest("이 덱에서 발표자 노트(notes)가 비어 있는 모든 슬라이드의 노트를 써 줘 - 본문·요소는 바꾸지 말고 노트만 채울 것. 장마다 발표자가 말할 흐름을 3~6문장으로, 원문의 의미는 바꾸지 말 것."); };
  }
  // ---- 차트 데이터 표 - 셀 편집 격자(범주 × 계열). 확인하면 categories·series 로(데이터 모델은 그대로)
  function openChartTable(el) {
    closeMenu();
    const back = document.createElement("div"); back.id = "chartDlg";
    const { cats, series } = Render.chartData(el);
    const names = series.length ? series.map((s) => s.name) : ["계열 1"], rows = cats.length ? cats.map((c, i) => [c, ...names.map((_, j) => (series[j] && series[j].values[i] != null ? series[j].values[i] : ""))]) : [["범주 1", ...names.map(() => "")]];
    const cell = (v, head) => `<td contenteditable="true" class="${head ? "h" : ""}">${esc(String(v))}</td>`;
    const draw = () => { back.querySelector("tbody").innerHTML = `<tr><td class="h corner">범주 \\ 계열</td>${names.map((n) => cell(n, true)).join("")}</tr>` + rows.map((r) => `<tr>${r.map((v, j) => cell(v, j === 0)).join("")}</tr>`).join(""); };
    back.innerHTML = `<div class="box"><h3 style="margin:0 0 8px">차트 데이터 - 표로 편집 <span class="hint">셀을 눌러 고치고 Tab 으로 이동 · 빈 값 = 없는 값</span></h3><div class="list"><table class="ctbl"><tbody></tbody></table></div>
      <div class="acts"><button class="chip sm" data-ca="row">＋ 행(범주)</button><button class="chip sm" data-ca="col">＋ 열(계열)</button><button class="chip sm" data-ca="delrow">－ 마지막 행</button><button class="chip sm" data-ca="delcol">－ 마지막 열</button><span style="flex:1"></span><button class="chip sm primary" data-ca="ok">적용</button><button class="chip sm" data-ca="close">닫기</button></div></div>`;
    document.body.appendChild(back); draw();
    const read = () => { const trs = [...back.querySelectorAll("tbody tr")]; const hd = [...trs[0].children].slice(1).map((td) => td.textContent.trim()); const body = trs.slice(1).map((tr) => [...tr.children].map((td) => td.textContent.trim())); return { hd, body }; };
    back.addEventListener("click", (e) => {
      const b = e.target.closest("[data-ca]"); if (!b) return;
      const { hd, body } = read(); names.splice(0, names.length, ...hd); rows.splice(0, rows.length, ...body);
      if (b.dataset.ca === "row") { rows.push([`범주 ${rows.length + 1}`, ...names.map(() => "")]); draw(); }
      else if (b.dataset.ca === "col") { names.push(`계열 ${names.length + 1}`); rows.forEach((r) => r.push("")); draw(); }
      else if (b.dataset.ca === "delrow") { if (rows.length > 1) rows.pop(); draw(); }
      else if (b.dataset.ca === "delcol") { if (names.length > 1) { names.pop(); rows.forEach((r) => r.pop()); } draw(); }
      else if (b.dataset.ca === "close") back.remove();
      else if (b.dataset.ca === "ok") {
        snapshot();
        el.categories = rows.map((r) => r[0] || "");
        el.series = names.map((nm, j) => ({ name: nm || `계열 ${j + 1}`, values: rows.map((r) => (r[j + 1] === "" || r[j + 1] == null || isNaN(+r[j + 1]) ? null : +r[j + 1])) }));
        afterChange(); back.remove(); toast(`차트 데이터를 바꿨습니다 - 범주 ${el.categories.length} · 계열 ${el.series.length}`);
      }
    });
    back.addEventListener("keydown", (e) => { if (e.key === "Escape") back.remove(); e.stopPropagation(); });
    back.addEventListener("mousedown", (e) => { if (e.target === back) back.remove(); });
    const first = back.querySelector("tbody tr:nth-child(2) td:nth-child(2)"); if (first) first.focus();
  }
  // ---- 자동 정리(AI 없이) - 검사 결과 가운데 기계적으로 고칠 수 있는 것만: 슬라이드 밖 → 안으로, 글자 높이 넘침 → 상자 늘리기(자리가 있을 때), 한 줄 폭 넘침 → 폭 늘리기
  async function autoTidy() {
    const s = slide(); if (!s) return;
    if (S.dirty) await save();  // 검사는 저장된 덱 기준 - 지금 상태로 다시 검사한 뒤 고친다
    await runCheck();
    if (!S.check) { toast("검사 결과를 읽지 못했습니다"); return; }
    const its = S.check.issues.filter((x) => x.slide === s.id); let n = 0;
    const fixes = [];
    for (const x of its) {
      const el = x.elements && elById(x.elements[0], s); if (!el || el.locked) continue;
      if (x.rule === "t3.offslide" && !isLine(el)) { const nx = Math.max(0, Math.min(el.x, SW - el.w)), ny = Math.max(0, Math.min(el.y, SH - el.h)); if (nx !== el.x || ny !== el.y) fixes.push(() => { el.x = Math.round(nx); el.y = Math.round(ny); }); }
      else if (x.rule === "t2.cutoff.spill" && x.axis === "y" && x.need) { const room = SH - 16 - el.y; const nh = Math.min(room, Math.ceil(x.need) + 4); if (nh > el.h) fixes.push(() => { el.h = nh; }); }
      else if (x.rule === "t2.cutoff.spill" && x.axis === "x" && x.need) { const room = SW - 16 - el.x; const nw = Math.min(room, Math.ceil(x.need) + 8); if (nw > el.w) fixes.push(() => { el.w = nw; }); }
    }
    if (!fixes.length) { toast("자동으로 고칠 수 있는 항목이 없습니다 - 겹침·대비는 ✨ 세션에 고치기 요청으로", 3500); return; }
    snapshot(); fixes.forEach((f) => { f(); n++; }); afterChange(true);
    toast(`${n}개를 정리했습니다(슬라이드 안으로·상자 늘리기) - 다시 검사합니다 (Ctrl+Z 로 되돌리기)`, 3500);
  }
  function commandPalette() { NexaCmd.open(); }  // 명령 팔레트(Ctrl+K · /) = 기능 찾기 창(공용 nexa-cmd.js - Alt+Q · 🔍 와 같은 창)
  function goSlide(i) { if (!S.deck) return; S.cur = Math.max(0, Math.min(S.deck.slides.length - 1, i)); S.sel = null; S.cell = null; S.chkBox = S.chkBox && S.chkBox.slide === slide().id ? S.chkBox : null; closeMemo(); renderAll(); ensureThumbVisible(S.cur); }
  function dupSlide(i) { snapshot(); const c = clone(S.deck.slides[i]); c.id = newSlideId(); S.deck.slides.splice(i + 1, 0, c); S.cur = i + 1; S.sel = null; afterChange(true); }
  async function delSlide(i) {
    if (S.deck.slides.length <= 1) return toast("마지막 슬라이드는 지울 수 없습니다");
    const sl = S.deck.slides[i], did = S.id;  // 물음이 떠 있는 동안 밖의 변경으로 순서가 바뀔 수 있다 - 지울 것은 번호가 아니라 그 슬라이드
    if (!(await NexaDialog.confirm(`슬라이드 ${i + 1}을(를) 지울까요? (Ctrl+Z 로 되돌리기 가능)`, { title: "슬라이드 삭제", ok: "지우기", danger: true }))) return;
    const k = S.id === did && sl ? S.deck.slides.findIndex((x) => x.id === sl.id) : -1; if (k < 0 || S.deck.slides.length <= 1) return;
    snapshot(); S.deck.slides.splice(k, 1); S.sel = null; afterChange(true);
  }
  // ---------------------------------------------------------------- 슬라이드 추가 창 - 목적별 유형(studio/slide_types.json) 또는 레이아웃
  const AD = { tab: "type", group: "", data: null, layouts: null, mode: "add" };
  async function openAddDlg(mode) {
    AD.mode = mode === "replace" ? "replace" : mode === "end" ? "end" : "add";  // end = 맨 아래(왼쪽 레일 "+ 새 슬라이드"), add = 지금 슬라이드 다음(오른쪽 단추 메뉴)
    $("#adTitle").textContent = AD.mode === "replace" ? `유형 바꾸기 - 슬라이드 ${S.cur + 1}` : "슬라이드 추가";
    $("#adHint").textContent = AD.mode === "replace" ? "누르면 지금 슬라이드를 그 유형으로 바꿉니다 - 제목·발표자 노트·슬라이드 id(요청 메모)는 그대로 옮깁니다(Ctrl+Z 로 되돌리기)."
      : (AD.mode === "end" ? "누르면 맨 아래(마지막 슬라이드 다음)에 들어갑니다(Ctrl+Z 로 되돌리기). 특정 슬라이드 다음에 넣으려면 그 썸네일 오른쪽 단추 → 아래에 새 슬라이드." : "누르면 지금 슬라이드 다음에 들어갑니다(Ctrl+Z 로 되돌리기).") + " 유형 = 이 장이 하는 일(목적·구성) - 예시 내용이 채워져 있으니 고쳐 쓰세요.";
    $("#addDlg").classList.add("show"); $("#adQ").value = "";
    if (!AD.data) {
      $("#adBody").innerHTML = `<div class="hint">유형을 불러오는 중…</div>`;
      const r = await api("GET", `/api/slidetypes?part=${encodeURIComponent(S.deck.part || "day1")}&lang=${encodeURIComponent(window.I18N ? I18N.effective() : "ko")}`);  // 예시 글 언어
      AD.data = r.ok ? r.data : { groups: [], types: [] };
    }
    renderAddDlg(); setTimeout(() => $("#adQ").focus(), 30);
  }
  function closeAddDlg() { $("#addDlg").classList.remove("show"); }
  function fitAdd() { $$("#adBody .ad-vp").forEach((v) => { if (v.firstElementChild) v.firstElementChild.style.transform = `scale(${v.clientWidth / SW})`; }); }
  async function renderAddDlg() {
    $$("#adTab button").forEach((b) => b.classList.toggle("on", b.dataset.adtab === AD.tab));
    const q = $("#adQ").value.trim().toLowerCase();
    if (AD.tab === "layout") {
      if (!AD.layouts) { const r = await api("GET", "/api/layouts"); AD.layouts = r.ok ? r.data : []; }
      $("#adGroups").innerHTML = "";
      const ls = AD.layouts.filter((l) => !q || `${l.label} ${l.name}`.toLowerCase().includes(q));
      $("#adBody").innerHTML = `<div class="ad-grid">${ls.map((l) => `<button class="ad-card" data-adlayout="${esc(l.name)}"><b>${esc(l.label)}</b><span class="lay">${esc(l.name)}</span></button>`).join("")}</div>`;
      return;
    }
    const d = AD.data;
    $("#adGroups").innerHTML = [["", "전체"], ...d.groups.map((g) => [g.id, I18N.pick(g, "label")])].map(([id, l]) =>
      `<button data-adgroup="${id}" class="${AD.group === id ? "on" : ""}">${esc(l)} <small>${id ? d.types.filter((t) => t.group === id).length : d.types.length}</small></button>`).join("");
    const show = d.types.filter((t) => t.slide && (!AD.group || t.group === AD.group) && (!q || `${t.label} ${t.purpose} ${t.layout} ${t.layoutLabel}`.toLowerCase().includes(q)));
    const blankCard = !q || "빈 슬라이드 blank".includes(q) ? `<div class="ad-gt">빈 슬라이드<small>템플릿 기본 항목(로고·쪽번호·바닥 경로)만 - 본문은 직접 추가</small></div>
      <div class="ad-grid"><button class="ad-card" data-adlayout="blank" title="로고·쪽번호·바닥 경로만 있는 빈 장"><div class="ad-vp">${AD.blank ? Render.renderSlide(AD.blank, 1) : ""}</div><b>빈 슬라이드</b><small>로고 · 쪽번호만</small><span class="lay">blank</span></button></div>` : "";
    if (!AD.blank) api("POST", "/api/newslide", { layout: "blank", part: S.deck.part || "day1", id: "blank" }).then((r) => { if (r.ok) { AD.blank = r.data; renderAddDlg(); } });
    $("#adBody").innerHTML = blankCard + d.groups.filter((g) => show.some((t) => t.group === g.id)).map((g) => `<div class="ad-gt">${esc(I18N.pick(g, "label"))}<small>${esc(I18N.pick(g, "desc"))}</small></div>
      <div class="ad-grid">${show.filter((t) => t.group === g.id).map((t) => `<button class="ad-card" data-adtype="${esc(t.id)}" title="${esc(I18N.pick(t, "purpose"))}${t.image ? `\n이미지: ${esc(t.image)}` : ""}">
        <div class="ad-vp">${Render.renderSlide(t.slide, 1)}</div><b>${esc(I18N.pick(t, "label"))}</b><small>${esc(I18N.pick(t, "purpose"))}</small><span class="lay">${esc(t.layout)}${t.image ? " · 사진 자리" : ""}</span></button>`).join("")}</div>`).join("")
      || `<div class="hint">찾는 유형이 없습니다.</div>`;
    requestAnimationFrame(fitAdd);
  }
  const titleEl = (sl) => (sl.elements || []).find((e) => e.role === "title" && e.text != null);
  /** 유형 바꾸기 때 옛 장의 내용을 새 장의 같은 종류 자리에 옮긴다 - 역할(title·subtitle·crumb…)이 같은 글, 첫 글머리·표·차트·코드·그림(로고 제외). 옮긴 것의 요약을 돌려준다 */
  function carryContent(old, s) {
    const moved = [];
    const byRole = (sl, r) => (sl.elements || []).find((e) => e.role === r && e.text != null);
    for (const r of ["title", "subtitle", "crumb", "label", "footnotes"]) { const a = byRole(old, r), b = byRole(s, r); if (a && b && r !== "crumb") { b.text = a.text; moved.push(r === "title" ? "제목" : r === "subtitle" ? "부제" : r); } }
    const firstOf = (sl, t, f) => (sl.elements || []).find((e) => e.type === t && (!f || f(e)));
    const ob = firstOf(old, "bullets"), nb = firstOf(s, "bullets");
    if (ob && nb) { nb.items = clone(ob.items || []); moved.push(`글머리 ${nb.items.length}개`); }
    else if (ob && !nb) {  // 새 장에 글머리가 없으면 본문 글자 상자(제목 역할이 아닌 가장 큰 글 상자)에 줄로
      const tb = (s.elements || []).filter((e) => e.type === "text" && !e.role && e.text != null).sort((a, b) => (b.w * b.h) - (a.w * a.h))[0];
      if (tb) { tb.text = bulletsToText(ob.items).replace(/^  /gm, "- "); moved.push("글머리 → 글자"); }
    }
    const otA = firstOf(old, "table") || firstOf(old, "table-obj"), ntA = firstOf(s, "table") || firstOf(s, "table-obj");
    const ot = otA && otA.type === "table-obj" ? Render.objToTable(otA).el : otA, nt = ntA;
    if (ot && nt && nt.type === "table") { nt.rows = clone(ot.rows || []); if (ot.colW) nt.colW = clone(ot.colW); if (ot.merge) nt.merge = clone(ot.merge); moved.push(`표 ${nt.rows.length}행`); }
    else if (otA && nt && nt.type === "table-obj") { const src = otA.type === "table" ? Render.tableToObj(otA) : otA; nt.rows = clone(src.rows || []); nt.cols = clone(src.cols || []); moved.push(`표 ${nt.rows.length}행`); }
    else if (ot && nb && !ob) { nb.items = (ot.rows || []).slice(1).map((r) => r.join(" · ")); moved.push("표 → 글머리"); }
    const oc = firstOf(old, "chart"), nc = firstOf(s, "chart");
    if (oc && nc) { for (const k of ["categories", "series", "chart", "title", "legend", "labels", "numFmt", "lineSeries", "secondaryAxis"]) { if (oc[k] !== undefined) nc[k] = clone(oc[k]); } moved.push("차트 데이터"); }
    const ok = firstOf(old, "code"), nk = firstOf(s, "code");
    if (ok && nk) { nk.text = ok.text; if (ok.lang) nk.lang = ok.lang; if (ok.focus) nk.focus = clone(ok.focus); moved.push("코드"); }
    const isLogo = (e) => /brand\//.test(String(e.src || "")) || e.role === "logo";
    const oi = firstOf(old, "image", (e) => !isLogo(e)), ni = firstOf(s, "image", (e) => !isLogo(e));
    if (oi && ni) { ni.src = oi.src; for (const k of ["crop", "alt", "mermaid", "effect", "effectLevel"]) if (oi[k] !== undefined) ni[k] = clone(oi[k]); moved.push("그림"); }
    const otx = (old.elements || []).filter((e) => e.type === "text" && !e.role && String(e.text || "").trim()), ntx = (s.elements || []).filter((e) => e.type === "text" && !e.role && e.text != null);
    if (!ob && !ot && !oc && otx.length && ntx.length) { ntx.forEach((e, i) => { if (otx[i]) e.text = otx[i].text; }); moved.push(`글자 ${Math.min(otx.length, ntx.length)}개`); }
    return moved;
  }
  function insertSlide(s) {
    if (AD.mode === "replace") {  // 유형 바꾸기 - 제목·노트·id 와 같은 종류의 내용(글머리·표·차트·코드·그림)을 옮긴다
      const old = slide();
      const moved = carryContent(old, s);
      if (old.notes) s.notes = old.notes;
      if (old.section) s.section = old.section;
      if (old.hidden) s.hidden = old.hidden;
      s.id = old.id;
      snapshot(); S.deck.slides[S.cur] = s; S.sel = null; afterChange(true); closeAddDlg();
      toast(moved.length ? `유형을 바꿨습니다 - ${moved.join("·")}·노트를 옮겼고 나머지는 예시 내용입니다 (Ctrl+Z 로 되돌리기)` : "유형을 바꿨습니다 - 옮길 수 있는 내용이 없어 본문은 예시 내용입니다 (Ctrl+Z 로 되돌리기)", 4500);
      return;
    }
    const at = AD.mode === "end" ? S.deck.slides.length : S.cur + 1;
    snapshot(); S.deck.slides.splice(at, 0, s); S.cur = at; S.sel = null; afterChange(true); closeAddDlg();
    toast("슬라이드를 추가했습니다 - 예시 내용을 고쳐 쓰세요 (Ctrl+Z 로 되돌리기)");
  }
  async function onAddDlg(e) {
    if (e.target === $("#addDlg") || e.target.closest("[data-adclose]")) return closeAddDlg();
    const tb = e.target.closest("[data-adtab]"); if (tb) { AD.tab = tb.dataset.adtab; return renderAddDlg(); }
    const g = e.target.closest("[data-adgroup]"); if (g) { AD.group = g.dataset.adgroup; return renderAddDlg(); }
    const t = e.target.closest("[data-adtype]");
    if (t) { const ty = AD.data.types.find((x) => x.id === t.dataset.adtype); const s = clone(ty.slide); s.id = newSlideId(); return insertSlide(s); }
    const l = e.target.closest("[data-adlayout]");
    if (l) {
      const res = await api("POST", "/api/newslide", { layout: l.dataset.adlayout, part: S.deck.part || "day1", id: newSlideId() });
      if (!res.ok) return toast("새 슬라이드 실패");
      insertSlide(res.data);
    }
  }
  async function layoutMenu(btn) {
    if (!S.layouts.length) { const r = await api("GET", "/api/layouts"); S.layouts = r.ok ? r.data : []; }
    openMenu(btn, S.layouts.map((l) => ({ label: `${l.label}`, key: l.name, act: async () => {
      const res = await api("POST", "/api/newslide", { layout: l.name, part: S.deck.part || "day1", id: newSlideId() });
      if (!res.ok) return toast("새 슬라이드 실패");
      snapshot(); S.deck.slides.splice(S.cur + 1, 0, res.data); S.cur += 1; S.sel = null; afterChange(true);
    } })));
  }
  function thumbMenu(e, i) {
    e.preventDefault(); goSlide(i);
    openMenu({ x: e.clientX, y: e.clientY }, [
      { label: "슬라이드 복제", act: () => dupSlide(i) }, { label: "아래에 새 슬라이드", act: () => openAddDlg() }, { label: "유형 바꾸기", act: () => openAddDlg("replace") },
      { label: "다른 덱에서 장 가져오기", act: () => openImportDlg() },
      { label: "삭제", act: () => delSlide(i) }, "-", { label: "이 슬라이드에 요청 메모", act: () => openMemo({ element: null }) },
      { label: "여기서부터 발표", key: "Shift+F5", act: () => present(true) },
      ...slideShot(i, () => { const v = $(`#left .thumb[data-i="${i}"] .vp`); return v ? v.getBoundingClientRect() : null; }),
    ]);
  }
  /** 미리보기 '이미지로 복사' 두 항목(공용 NexaClip.shotItems) - 그 장 하나를 100%(1280 × 720) 또는 보이는 크기로. shown = 보이는 미리보기의 상자 */
  function slideShot(i, shown) {
    if (!window.NexaClip || !NexaClip.shotItems) return [];
    return NexaClip.shotItems({ make: () => slidePng(i), full: { w: SW, h: SH }, shown, say: toast });
  }
  /** 한 장 전체를 화면 그대로 찍은 100% PNG - 서버가 헤드리스 Chrome 으로 slide.html 을 찍는다(/api/clip-png whole · 1~3초 · elPng 와 같은 길). 저장한 덱을 그리므로 먼저 저장한다.
   *  못 만들면 Error(까닭) - 서버에 Chrome/Edge 가 없으면 501 의 글 */
  function slidePng(i) {  // 공용 NexaClip.shotFetch - 페이지 쪽 레일과 같은 길
    const flush = async () => { if (S.dirty) { stopSave(); await save(); } return !S.dirty; };
    return NexaClip.shotFetch({ base: BASE, body: { deck: S.id, n: i + 1, whole: true, scale: 1 }, w: SW, h: SH, flush });
  }
  /** PowerPoint 렌더 미리보기 칸의 오른쪽 클릭 - 렌더된 PNG(지금 장)를 100% 또는 보이는 크기로 */
  function pngMenu(e) {
    const u = S.pngs[S.cur], img = $("#pngWrap img"); if (!u || !img || !window.NexaClip || !NexaClip.shotItems) return;
    e.preventDefault();
    const make = async () => { const r = await fetch(BASE + u, { cache: "no-store" }); if (!r.ok) throw new Error("렌더 그림을 읽지 못했습니다 - HTTP " + r.status); return r.blob(); };
    openMenu({ x: e.clientX, y: e.clientY }, [{ h: `PowerPoint 렌더 ${S.cur + 1}` }, ...NexaClip.shotItems({ make, full: { w: SW, h: SH }, shown: () => img.getBoundingClientRect(), say: toast }, false)]);
  }
  // 썸네일 끌어서 순서 바꾸기
  let dragFrom = -1;
  function onThumbDragStart(e) { const t = e.target.closest(".thumb"); if (!t) return; dragFrom = +t.dataset.i; e.dataTransfer.effectAllowed = "move"; e.dataTransfer.setData("text/plain", String(dragFrom)); }
  function onThumbDragOver(e) {
    const t = e.target.closest(".thumb"); if (!t || dragFrom < 0) return; e.preventDefault();
    $$(".thumb").forEach((x) => x.classList.remove("drop-before", "drop-after"));
    const r = t.getBoundingClientRect(); t.classList.add(e.clientY < r.top + r.height / 2 ? "drop-before" : "drop-after");
  }
  function onThumbDrop(e) {
    const t = e.target.closest(".thumb"); if (!t || dragFrom < 0) return; e.preventDefault();
    const r = t.getBoundingClientRect(); let to = +t.dataset.i + (e.clientY < r.top + r.height / 2 ? 0 : 1);
    const from = dragFrom; dragFrom = -1;
    $$(".thumb").forEach((x) => x.classList.remove("drop-before", "drop-after"));
    if (to === from || to === from + 1) return;
    snapshot(); const [s] = S.deck.slides.splice(from, 1); if (to > from) to--; S.deck.slides.splice(to, 0, s); S.cur = to; afterChange(true);
  }

  // ---------------------------------------------------------------- 탭·키보드·도움말
  function switchTab(t) {
    document.body.classList.remove("noright");
    $$(".tabs .chip").forEach((b) => b.classList.toggle("on", b.dataset.tab === t)); $$(".panel").forEach((p) => p.classList.toggle("on", p.id === "tab-" + t));
    if (SIDE) { const was = SIDE.P.loaded; SIDE.showTab(t); if (t === "chg" && was) SIDE.loadChanges(); }  // 탭 UI 는 여기, 기록·변경 읽기는 공용 모듈 - 변경 탭은 열 때마다 새로 받는다(전과 같다)
    setTimeout(() => { fitStage(); fitThumbs(); }, 0);
  }
  // 최대화 배치 - 노트·개요·검사 탭과 패널을 오른쪽 패널 아래로 옮기고(가운데는 슬라이드만), 복원하면 제자리로
  function setMaxi(on) {
    const b = $("#bottom"), t = $("#bTabs"), foot = $("#foot"), dock = $("#rDock");
    if (on) { document.body.classList.remove("noright"); dock.append(t, b); }
    else { foot.insertBefore(t, foot.firstChild); foot.parentNode.insertBefore(b, foot); }
    document.body.classList.toggle("maxi", on); LS.set("maxi", on ? "1" : "0");
    if (S.zoom) S.zoom = null;
    setTimeout(() => { fitStage(); fitThumbs(); }, 0);
  }
  /** 왼쪽 슬라이드 미리보기 접기/펴기 - 페이지 편집기의 쪽 미리보기와 같은 동작(상태는 브라우저에 기억) */
  function toggleRail() { const n = !document.body.classList.contains("norail"); document.body.classList.toggle("norail", n); LS.set("norail", n ? "1" : ""); setTimeout(() => { fitStage(); fitThumbs(); if (!n) ensureThumbVisible(S.cur); }, 0); }
  function toggleRight() { const n = !document.body.classList.contains("noright"); if (n && document.body.classList.contains("maxi")) setMaxi(false); /* 오른쪽을 숨기면 노트가 갈 곳이 없으니 먼저 복원 */ document.body.classList.toggle("noright", n); LS.set("noright", n ? "1" : "0"); setTimeout(() => { fitStage(); fitThumbs(); }, 0); }
  const HELP = [
    NexaKeys.ROW.cmd,
    ["명령 팔레트", "<kbd>Ctrl</kbd>+<kbd>K</kbd> 또는 <kbd>/</kbd> - 넣기·발표·내보내기·검사를 글자로 찾아 <kbd>Enter</kbd>"],
    ["찾기/바꾸기", "<kbd>Ctrl</kbd>+<kbd>F</kbd> · <kbd>Ctrl</kbd>+<kbd>H</kbd> - 덱 전체의 글·글머리·표·차트 라벨·노트. 글자 그대로 찾고 바꾼다"],
    ["서식 복사", "<kbd>Ctrl</kbd>+<kbd>Shift</kbd>+<kbd>C</kbd> 복사 · 요소 클릭 또는 <kbd>Ctrl</kbd>+<kbd>Shift</kbd>+<kbd>V</kbd> 적용 · 서식 줄 🖌 두 번 클릭 = 여러 요소에 계속"],
    ["발표 중", "<kbd>N</kbd> 노트 · <kbd>P</kbd> 발표자 보기 · <kbd>Ctrl</kbd>+<kbd>P</kbd> 펜 · <kbd>Ctrl</kbd>+<kbd>L</kbd> 레이저 · <kbd>E</kbd> 지우기 · <kbd>Esc</kbd> 끝"],
    ["넣기", "＋ 넣기 패널에서 글자를 치면 바로 걸러짐 · <kbd>Enter</kbd> = 첫 항목"],
    ["묶음", "<kbd>Ctrl</kbd>+<kbd>G</kbd> 묶기 · <kbd>Ctrl</kbd>+<kbd>Shift</kbd>+<kbd>G</kbd> 풀기"],
    ["스마트 가이드", "끌 때 다른 요소의 가장자리·가운데, 슬라이드 가운데에 붙는다(빨간 안내선) · <kbd>Ctrl</kbd> = 자유"],
    ["모드", "<kbd>E</kbd> 편집 · <kbd>M</kbd> 선택(요청 메모) · <kbd>D</kbd> 그리기(영역 메모)"],
    ["링크", "<kbd>Ctrl</kbd>+클릭 = 링크로 이동(다른 장 · 웹 주소) · 링크가 걸린 요소를 선택에 더하려면 <kbd>Shift</kbd>+클릭"],
    ["여러 요소", "<kbd>Shift</kbd>/<kbd>Ctrl</kbd>+클릭 더하기·빼기 · 빈 곳을 끌어 범위 선택 · <kbd>Ctrl</kbd>+<kbd>A</kbd> 이 장 전체 · 끌기·방향키로 함께 이동 · 서식 줄·속성은 공통 적용 · ✥ = 맞춤·분배·같은 크기"],
    ["최대화 배치", "아래 ⛶ 최대화 = 노트·개요·검사를 오른쪽 아래로 옮겨 슬라이드를 크게 · 🗗 복원 · <kbd>Ctrl</kbd>+<kbd>Shift</kbd>+<kbd>M</kbd>"],
    ["패널 크기", "왼쪽·아래·오른쪽 경계를 끌어 조절 · 두 번 클릭 = 처음 크기 · 슬라이드는 새 영역에 자동 맞춤"],
    ["슬라이드 이동", "<kbd>PageUp</kbd> <kbd>PageDown</kbd> · 선택이 없을 때 방향키 · <kbd>Home</kbd> <kbd>End</kbd>"],
    ["확대", "<kbd>Ctrl</kbd>+휠 · <kbd>Ctrl</kbd>+<kbd>=</kbd>/<kbd>-</kbd> · <kbd>Ctrl</kbd>+<kbd>0</kbd> 화면 맞춤 · <kbd>Ctrl</kbd>+<kbd>1</kbd> 100%"],
    ["화면 이동", "<kbd>Space</kbd>+끌기 · 가운데 버튼 끌기 · 휠"],
    ["요소", "끌기 = 이동(8px 격자, <kbd>Ctrl</kbd> = 자유 · <kbd>Shift</kbd> = 가로·세로 한 축으로) · 크기 = 그림은 모서리에서 비율 유지(<kbd>Shift</kbd> 풀기), 도형은 <kbd>Shift</kbd> 로 비율 유지 · 방향키 1px / <kbd>Shift</kbd> 8px · <kbd>Enter</kbd>/두 번 클릭 = 글자 편집 · <kbd>Delete</kbd> 삭제"],
    ["붙여넣기", "<kbd>Ctrl</kbd>+<kbd>V</kbd> 그대로(개체 · 표) · <kbd>Ctrl</kbd>+<kbd>Shift</kbd>+<kbd>V</kbd> 글로 · <kbd>Ctrl</kbd>+<kbd>Alt</kbd>+<kbd>V</kbd> 골라 붙여넣기(개체 · 표 / 그림 / 글)"],
    ["편집", "<kbd>Ctrl</kbd>+<kbd>Z</kbd>/<kbd>Y</kbd> · <kbd>Ctrl</kbd>+<kbd>C</kbd>/<kbd>X</kbd>/<kbd>V</kbd>/<kbd>D</kbd> · <kbd>Ctrl</kbd>+<kbd>B</kbd> 굵게 · <kbd>Ctrl</kbd>+<kbd>S</kbd> 즉시 저장"],
    ["순서", "<kbd>Ctrl</kbd>+<kbd>]</kbd> 앞으로 · <kbd>Ctrl</kbd>+<kbd>[</kbd> 뒤로 · <kbd>Alt</kbd>+<kbd>Ctrl</kbd>+<kbd>]</kbd>/<kbd>[</kbd> 맨 앞/맨 뒤"],
    ["발표", "<kbd>F5</kbd> 처음부터 · <kbd>Shift</kbd>+<kbd>F5</kbd> 현재부터 · 발표 중 <kbd>N</kbd> 노트·시간 · <kbd>Esc</kbd> 끝"],
    ["패널", "<kbd>Ctrl</kbd>+<kbd>\\</kbd> 오른쪽 패널 · <kbd>Esc</kbd> 선택·메모 닫기 · <kbd>F1</kbd> 또는 <kbd>?</kbd> 이 도움말"],
    NexaKeys.ROW.req,
    NexaKeys.ROW.cmt,
  ];
  function showHelp() { NexaKeys.show(); }  // 단축키 도움말 = 공용 nexa-keys.js(세 화면 같은 창 · F1 · ?)
  let spaceDown = false;
  function onKey(e) {
    if ($("#present").classList.contains("show")) { presentKey(e); return; }
    if ($("#addDlg").classList.contains("show")) { if (e.key === "Escape") closeAddDlg(); return; }
    if (NexaKeys.isOpen()) return;
    const inField = /^(INPUT|TEXTAREA|SELECT)$/.test(document.activeElement.tagName) || S.editing;
    const k = e.key, kl = k.toLowerCase(), ctrl = e.ctrlKey || e.metaKey;
    // 끄는 중(옮기기 · 크기 · 범위 선택 · 표 경계)에는 키를 받지 않는다 - 끌던 요소가 Delete 로 지워지거나 화살표로 한 번 더 옮겨지지 않게(공용 배선과 같은 기준). Shift · Ctrl 같은 보조 키는 끌기가 읽는다
    if ((drag && drag.moved) || (OBJ && OBJ.dragging())) { if (!/^(Shift|Control|Alt|Meta)$/.test(k)) e.preventDefault(); return; }
    if (ctrl && kl === "k") { e.preventDefault(); commandPalette(); return; }
    if (ctrl && !e.shiftKey && (kl === "h" || kl === "f")) { e.preventDefault(); openFind(undefined, kl === "h"); return; }  // Ctrl+F · Ctrl+H = 찾기/바꾸기(시트·페이지와 같은 키 - 전에는 Ctrl+H 만이라 Ctrl+F 는 브라우저 찾기가 떴다)
    if (ctrl && !e.shiftKey && !e.altKey && kl === "s") { e.preventDefault(); save(); return; }  // Ctrl+Shift+S · Ctrl+Alt+S 는 건드리지 않는다(세 화면 같게)
    if (k === "F5") { e.preventDefault(); present(e.shiftKey); return; }
    if (ctrl && e.shiftKey && (k === "\\" || k === "|")) { e.preventDefault(); toggleRail(); return; }
    if (ctrl && k === "\\") { e.preventDefault(); toggleRight(); return; }
    if (ctrl && e.shiftKey && kl === "m") { e.preventDefault(); setMaxi(!document.body.classList.contains("maxi")); return; }
    // 확대 키(Ctrl+= · − · 0 · 1)와 Ctrl+휠은 공용 nexa-zoom.js(init 의 NexaZoom.bind)
    if (inField) return;
    if (e.isComposing) return;  // 한글 조합 중의 키는 받지 않는다(공용 배선과 같은 기준)
    if (k === "Escape") { if (S.fmt) { fmtEnd(); return; } if (S.memo) { closeMemo(); return; } if (S.cell) { clearCells(); return; } closeMenu(); select(null); return; }
    if (ctrl && e.shiftKey && kl === "c" && selEl()) { e.preventDefault(); fmtCopy(false); return; }
    if (ctrl && e.shiftKey && kl === "v" && S.fmt && selEl()) { e.preventDefault(); fmtPasteTo(selIds()); return; }
    if (k === " " && !e.repeat) { spaceDown = true; document.body.classList.add("panning"); e.preventDefault(); return; }
    if (k === "/" && !ctrl) { e.preventDefault(); commandPalette(); return; }
    if (!ctrl && !e.altKey) { if (kl === "e") return setMode("edit"); if (kl === "m") return setMode("pick"); if (kl === "d") return setMode("draw"); }
    // 실행 취소 · 다시 실행(Ctrl+Z · Ctrl+Y · Ctrl+Shift+Z) = 공용 NexaShell.keys(init 의 shellKeys - 세 화면 같은 조건)
    if (ctrl && kl === "a" && S.mode === "edit" && slide()) { e.preventDefault(); setSelection(slide().elements.filter((x) => !x.locked).map((x) => x.id)); return; }
    if (ctrl && kl === "d") { e.preventDefault(); dupEl(); return; }
    if (ctrl && kl === "g") { e.preventDefault(); if (e.shiftKey) ungroupSel(); else groupSel(); return; }
    // 요소 복사 · 잘라내기 · 붙여넣기 - 공용 배선이 copy · cut · paste 이벤트로 받는다(DR-P31)
    if (ctrl && kl === "b" && selEl() && TEXTY.has(selEl().type)) { e.preventDefault(); const on = !selEls().filter((x) => TEXTY.has(x.type)).every(boldOf); mutate((x) => { x.bold = on; }, (x) => TEXTY.has(x.type)); return; }  // 서식 줄 굵게와 같은 규칙(하나라도 보통이면 모두 굵게)
    { const kc = NexaObjects.keyCmd(e); if (kc && kc.cmd === "order") { e.preventDefault(); zorder(kc.how); return; } }  // 순서 키는 공용(페이지 · 시트 개체와 같은 판정 - 자판 배열과 무관)
    if (k === "PageDown") { goSlide(S.cur + 1); e.preventDefault(); return; }
    if (k === "PageUp") { goSlide(S.cur - 1); e.preventDefault(); return; }
    if (!selEl() && (k === "Home" || k === "End")) { goSlide(k === "Home" ? 0 : S.deck.slides.length - 1); e.preventDefault(); return; }
    const el = selEl();
    if (!el) { if (k === "ArrowDown" || k === "ArrowRight") { goSlide(S.cur + 1); e.preventDefault(); } else if (k === "ArrowUp" || k === "ArrowLeft") { goSlide(S.cur - 1); e.preventDefault(); } return; }
    if (S.mode !== "edit") return;
    if (S.cell && S.cell.id === el.id && isTbl(el)) {  // 셀 선택 중 - 셀 커서 이동·편집·비우기
      if (k === "Delete" || k === "Backspace") { e.preventDefault(); cellsClearText(); return; }
      if (k === "Enter" || k === "F2") { e.preventDefault(); startCellEdit(el, S.cell.cur || S.cell.anchor); return; }
      if (k === "Tab") { e.preventDefault(); moveCellCursor(el, 0, e.shiftKey ? -1 : 1); return; }
      const cm = { ArrowLeft: [0, -1], ArrowRight: [0, 1], ArrowUp: [-1, 0], ArrowDown: [1, 0] }[k];
      if (cm && !ctrl) { e.preventDefault(); moveCellCursor(el, cm[0], cm[1], e.shiftKey); return; }
    }
    if (k === "Delete" || k === "Backspace") { e.preventDefault(); delEl(); return; }
    if ((k === "Enter" || k === "F2") && !isMulti()) { e.preventDefault(); startEdit(el); return; }
    const mv = ctrl || e.altKey ? null : NexaObjects.nudge(k, e.shiftKey, 1, GRID);  // 공용 기준 - 한 걸음 1px · Shift 는 큰 걸음(격자 8) · Ctrl/Alt 가 붙으면 옮기지 않는다(DR-P32 - 세 화면 같게)
    const movable = selEls().filter((x) => !x.locked);
    if (mv && movable.length) {
      e.preventDefault(); snapshot();
      for (const x of movable) { if (isLine(x)) { x.x1 += mv[0]; x.x2 += mv[0]; x.y1 += mv[1]; x.y2 += mv[1]; Object.assign(x, Render.lineBox(x)); } else { x.x += mv[0]; x.y += mv[1]; } }
      afterChange();
    }
  }

  // ---------------------------------------------------------------- 시작
  async function loadFonts() { const r = await api("GET", "/api/fonts"); S.fonts = r.ok ? r.data : { presets: [], current: "" }; renderFontChip(); }
  async function setFonts(name) {
    const r = await api("POST", "/api/fonts", { preset: name });
    if (!r.ok) { toast("글꼴 세트를 바꾸지 못했습니다"); return; }
    await applyFonts(r.data);
    toast(`글꼴 세트: ${name} - PPTX 는 다음 내보내기부터 적용`, 4000);
  }
  async function applyFonts(info) {  // 글꼴 정보·토큰을 다시 읽어 화면에 적용
    S.fonts = info; renderFontChip();
    S.tokens = await (await fetch("tokens.json", { cache: "no-store" })).json();
    Render.setTokens(S.tokens); $("#rs-css").textContent = Render.css();
    if (document.fonts && document.fonts.ready) await document.fonts.ready;
    if (S.deck) { renderAll(); revealThumb(S.cur); }
    if ($("#fontDlg").classList.contains("show")) showFonts();
  }
  // 작업 공간이 직접 지정한 글꼴 세트(nexa-slide.json fontPresets)를 쓰면 머리줄에 칩으로 알린다 - 누르면 글꼴 창
  function renderFontChip() {
    const f = S.fonts, c = $("#fontChip"); if (!c) return;
    const on = !!(f && f.source === "workspace");
    c.style.display = on ? "" : "none";
    if (on) { c.textContent = `글꼴 · ${(f.fonts.body || {}).latin || f.current} · 작업 공간`; c.title = `작업 공간이 직접 지정한 글꼴 세트 "${f.current}" - 눌러서 확인·수정`; }
  }
  const ROLE = { body: "본문", heading: "제목", mono: "코드" };
  function showFonts() {
    const f = S.fonts || { presets: [], fonts: {}, files: [] }, cur = f.current, ws = f.source === "workspace";
    const def = ws ? f.workspacePresets[cur] : f.fonts;  // 템플릿 세트면 지금 값으로 새 작업 공간 세트를 시작
    const files = f.files || [];
    $("#fontDlg .box").innerHTML = `<div class="row" style="align-items:center;gap:8px"><h3 style="margin:0;flex:1">글꼴 - 지금 세트 <b>${esc(cur || "(템플릿 기본)")}</b>
        <span class="bd ${ws ? "chg" : ""}" style="font-size:12px">${ws ? "작업 공간 지정" : "템플릿 기본"}</span></h3><button class="chip sm" data-fd="close">닫기</button></div>
      <div class="hint">기본 세트(default·modern)는 엔진 템플릿에 있고, 회사 서체 같은 전용 글꼴은 이 작업 공간이 <code>nexa-slide.json</code> 의 <code>fontPresets</code> 와 <code>fonts/</code> 폴더로 관리합니다.
        글꼴은 되도록 무료 글꼴로 - <a href="${BASE}/studio/fonts.html" target="_blank">글꼴 받기·설치 안내 ↗</a> (쓰는 글꼴이 무료·시스템 기본·전용 중 무엇인지 확인)</div>
      <h4>역할별 글꼴</h4><table>${["body", "heading", "mono"].map((k) => { const v = (f.fonts || {})[k] || {}; const ms = v.measure || {};
        return `<tr><td><b>${ROLE[k]}</b> <code>${k}</code></td><td>${esc(v.latin || "-")} / ${esc(v.ea || "-")}<div style="font-family:${esc(v.css || "inherit")};font-size:18px;margin-top:2px">가나다 ABC 123 - 견본 글자</div>
          <div class="hint">측정 ${esc(ms.regular || "-")} · ${esc(ms.bold || "-")}</div></td></tr>`; }).join("")}</table>
      <h4>작업 공간 글꼴 파일 <span class="hint" style="margin:0">${esc(f.fontsDir || "")}</span></h4>
      ${files.length ? `<table>${files.map((x) => `<tr><td><code>${esc(x.file)}</code></td><td>${esc(x.family)} ${esc(x.style)}</td><td>${x.installed ? "설치됨" : `<b style="color:#93000A">미설치</b>`}</td></tr>`).join("")}</table>
        ${files.some((x) => !x.installed) ? `<div class="hint">PowerPoint 에서도 쓰려면 설치: <code>python3 nexa.py install_fonts</code> (편집기는 설치 없이 이 파일을 씁니다)</div>` : ""}`
        : `<div class="hint">fonts/ 에 글꼴 파일이 없습니다. 전용 글꼴은 이 폴더에 .ttf·.otf 로 둡니다.</div>`}
      <h4>${ws ? `작업 공간 세트 <code>${esc(cur)}</code> 수정` : "작업 공간 세트 만들기 (지금 값에서 시작)"}</h4>
      <div class="hint">역할마다 <code>css</code>(화면 글꼴 목록) · <code>latin</code>·<code>ea</code>(PPTX 글꼴 이름 - 영문·한글) · <code>measure</code>(검사용 파일, fonts/ 또는 설치 폴더에서 찾음). 빠진 역할은 기본값.</div>
      <div class="row" style="gap:6px;margin:6px 0"><label class="hint" style="margin:0">세트 이름</label><input id="fdName" value="${esc(ws ? cur : "custom")}" style="width:160px"></div>
      <textarea id="fdJson" spellcheck="false" style="width:100%;min-height:220px;font:12.5px Consolas,monospace">${esc(JSON.stringify(def, null, 2))}</textarea>
      <div class="row" style="gap:6px;justify-content:flex-end;margin-top:6px"><span class="hint" id="fdErr" style="margin:0 auto 0 0;color:#93000A"></span>
        <button class="chip sm primary" data-fd="save">저장하고 이 세트 쓰기</button></div>`;
    $("#fontDlg").classList.add("show");
  }
  async function onFontDlg(e) {
    if (e.target === $("#fontDlg")) { $("#fontDlg").classList.remove("show"); return; }
    const b = e.target.closest("[data-fd]"); if (!b) return;
    if (b.dataset.fd === "close") { $("#fontDlg").classList.remove("show"); return; }
    let pr;
    try { pr = JSON.parse($("#fdJson").value); } catch (err) { $("#fdErr").textContent = "JSON 형식 오류: " + err.message; return; }
    const r = await api("POST", "/api/fonts", { savePreset: $("#fdName").value.trim(), preset: pr, select: true });
    if (!r.ok) { $("#fdErr").textContent = (r.data && r.data.error) || "저장하지 못했습니다"; return; }
    await applyFonts(r.data); toast("작업 공간 글꼴 세트를 저장했습니다 - PPTX 는 다음 내보내기부터", 4000);
  }

  // ---------------------------------------------------------------- 보기 전용 공유 링크 - 허브 경유로 열었을 때만(허브 API /api/share · 주소 /s/<토큰>/, docs/auth.md)
  async function hubApi(method, url, body) {  // 허브 자신의 API - 중계 접두(BASE)를 붙이지 않는다
    const r = await fetch(url, { method, headers: body !== undefined ? { "Content-Type": "application/json" } : {}, body: body !== undefined ? JSON.stringify(body) : undefined, cache: "no-store" });
    let data = null; try { data = await r.json(); } catch (e) { /* 빈 응답 */ }
    NexaMenu.auth401(r, data);
    return { ok: r.ok, status: r.status, data };
  }
  /** 공유 링크 창 - 만료(1/7/30일·직접)·비밀번호로 만들기 → 주소 복사, 아래에 이 덱의 링크 목록·[회수]. created = 방금 만든 주소(한 번만 보인다) */
  async function shareDlg(created) {
    if (!HUB_WS) { toast("공유 링크는 허브(시작 페이지)를 거쳐 열었을 때만 만들 수 있습니다", 4000); return; }
    const r = await hubApi("GET", `/api/share?ws=${encodeURIComponent(HUB_WS)}&deck=${encodeURIComponent(S.id)}`);
    if (!r.ok) { toast("공유 링크 목록을 읽지 못했습니다: " + ((r.data && r.data.error) || r.status), 4000); return; }
    const d = r.data, links = d.links || [], fmt = (s) => (s || "").replace("T", " ").slice(0, 16);
    const ST = { ok: "유효", expired: "만료", revoked: "회수됨" };
    $("#shareDlg .box").innerHTML = `<div class="row" style="align-items:center;gap:8px"><h3 style="margin:0;flex:1">공유 링크 - <b>${esc((S.deck && S.deck.title) || S.id)}</b></h3><button class="chip sm" data-sh="close">닫기</button></div>
      <div class="hint">로그인 없이 이 덱을 보기만 하는 주소입니다 - 발표자 노트·숨김 슬라이드는 보이지 않고, 편집·내보내기는 할 수 없습니다. 주소는 만들 때 한 번만 보이니 복사해 두세요. 받은 사람은 누구나 열 수 있으니 필요하면 비밀번호를 두세요.</div>
      ${created ? `<div class="sh-new"><label>새 링크 (복사해서 보내세요)</label><div class="row" style="gap:6px;margin:0"><input id="shUrl" readonly value="${esc(created)}" style="flex:1;font:12.5px Consolas,monospace"><button class="chip sm primary" data-sh="copy">복사</button><button class="chip sm" data-sh="open">열어 보기</button></div></div>` : ""}
      ${d.canCreate ? `<h4>새 링크 만들기</h4><div class="row" style="gap:10px;align-items:flex-end;margin:0;flex-wrap:wrap">
        <div><label>만료</label><select id="shDays"><option value="1">1일</option><option value="7" selected>7일</option><option value="30">30일</option><option value="custom">직접…</option></select> <input id="shDaysN" type="number" min="1" max="${d.maxDays}" value="14" style="width:70px;display:none"> <span class="hint" style="margin:0;display:inline">최대 ${d.maxDays}일</span></div>
        <div><label>비밀번호 (선택, 4자 이상)</label><input id="shPw" type="text" autocomplete="off" placeholder="없음" style="width:170px"></div>
        <button class="chip sm primary" data-sh="create">만들기</button></div><div class="hint" id="shErr" style="color:#93000A;margin:4px 0 0"></div>`
        : `<div class="hint">공유 링크 만들기는 관리자만 할 수 있습니다(전역 설정 shareCreate).</div>`}
      <h4>이 덱의 링크 ${links.length ? `(${links.length})` : ""}</h4>
      ${links.length ? `<table><tr><th>상태</th><th>만든 사람</th><th>만든 때</th><th>만료</th><th>조회</th><th></th></tr>${links.map((l) => `<tr class="${l.status}"><td>${ST[l.status] || esc(l.status)}${l.hasPassword ? " 🔒" : ""}</td><td>${esc(l.by || "")}</td><td>${esc(fmt(l.created))}</td><td>${esc(fmt(l.expires))}</td><td>${l.views}${l.lastView ? `<div class="hint" style="margin:0">${esc(fmt(l.lastView))}</div>` : ""}</td><td style="text-align:right">${l.status === "ok" ? `<button class="chip sm" data-sh="revoke" data-id="${esc(l.id)}">회수</button>` : ""}</td></tr>`).join("")}</table>` : `<div class="hint">아직 없습니다.</div>`}
      <div class="hint" style="margin-top:8px">${d.admin ? `모든 링크는 <a href="/account" target="_blank">계정 페이지 ↗</a> 에서 봅니다.` : "내가 만든 링크만 보입니다. 회수는 만든 사람 또는 관리자가 할 수 있습니다."}</div>`;
    $("#shareDlg").classList.add("show");
    const sel = $("#shDays"); if (sel) sel.onchange = () => { $("#shDaysN").style.display = sel.value === "custom" ? "" : "none"; };
  }
  async function onShareDlg(e) {
    if (e.target === $("#shareDlg")) { $("#shareDlg").classList.remove("show"); return; }
    const b = e.target.closest("[data-sh]"); if (!b) return;
    const act = b.dataset.sh;
    if (act === "close") { $("#shareDlg").classList.remove("show"); return; }
    if (act === "copy") { const u = $("#shUrl").value; try { await navigator.clipboard.writeText(u); } catch (err) { $("#shUrl").select(); document.execCommand("copy"); } toast("공유 링크를 복사했습니다"); return; }
    if (act === "open") { window.open($("#shUrl").value, "_blank", "noopener"); return; }
    if (act === "create") {
      const sel = $("#shDays"), days = sel.value === "custom" ? +$("#shDaysN").value : +sel.value, pw = $("#shPw").value;
      if (pw && pw.length < 4) { $("#shErr").textContent = "비밀번호는 4자 이상"; return; }
      const r = await hubApi("POST", "/api/share", { action: "create", ws: HUB_WS, deck: S.id, days, password: pw || undefined });
      if (!r.ok) { $("#shErr").textContent = (r.data && r.data.error) || "만들지 못했습니다"; return; }
      toast("공유 링크를 만들었습니다 - 복사해서 보내세요", 4000);
      await shareDlg(location.origin + r.data.url); return;
    }
    if (act === "revoke") {
      if (!(await NexaDialog.confirm("이 링크를 회수할까요? 받은 사람은 더 이상 열 수 없습니다.", { title: "공유 링크 회수", ok: "회수", danger: true }))) return;
      const r = await hubApi("POST", `/api/share/${encodeURIComponent(b.dataset.id)}`, { action: "revoke" });
      if (!r.ok) { toast("회수하지 못했습니다: " + ((r.data && r.data.error) || r.status), 4000); return; }
      toast("회수했습니다"); await shareDlg();
    }
  }
  function moreMenu(btn) {
    const f = S.fonts || { presets: [] };
    openMenu(btn, [
      ...(window.NexaCmd ? [{ label: "기능 찾기…", key: "Alt+Q", act: () => NexaCmd.open(btn) }, "-"] : []),  // 기능 찾기(공용 nexa-cmd.js - 세 화면 같은 자리: ⋯ 맨 위)
      { h: "글꼴 세트 - 템플릿 기본" }, ...f.presets.filter((p) => p.source !== "workspace").map((p) => ({ label: `${p.name} - ${p.label}`, on: p.name === f.current, act: () => setFonts(p.name) })),
      ...(f.presets.some((p) => p.source === "workspace") ? [{ h: "글꼴 세트 - 작업 공간 지정(nexa-slide.json)" }, ...f.presets.filter((p) => p.source === "workspace").map((p) => ({ label: `${p.name} - ${p.label}`, on: p.name === f.current, act: () => setFonts(p.name) }))] : []),
      { label: "글꼴 설정 보기·수정", act: showFonts }, "-",
      { h: `템플릿: ${S.template ? I18N.pick(S.template, "label") : "-"}` },
      { label: "코드 언어 이름표 표시", on: LS.get("langTag", "1") === "1", act: toggleLangTag },
      ...(CMT ? [CMT.menuItem()] : []),
      { label: "단축키 보기", key: "?", act: showHelp },
      ...(window.NexaPrefs ? [{ label: "옵션…", act: () => NexaPrefs.open() }] : []),  // 옵션 창(공용 nexa-prefs.js - 성능 항목 켬/끔 · 세 화면 같은 자리: 화면 배치 초기화 바로 위)
      { label: "편집기 화면 배치 초기화", act: resetLayout },
    ], { right: true });
  }
  async function loadConfig() {
    const r = await api("GET", "/api/config"); if (!r.ok) return;
    if (r.data.mode === "hub") { location.replace("/studio/home.html"); return false; }  // 작업 공간 없음 → 시작 페이지
    S.brand = r.data.brand || {}; S.template = r.data.template || null;
    document.title = `${r.data.title} - nexa-slide`;
    $("#appTitle").textContent = r.data.title || "nexa-slide";
    $("#appTitle").title = `작업 공간 ${r.data.path} · 포트 ${r.data.port}${S.template ? ` · 템플릿 ${S.template.name}` : ""}`;
    if (S.brand.logo) { const l = $("#brandLogo"); l.src = BASE + "/" + S.brand.logo; l.alt = S.brand.name || ""; l.style.display = ""; l.onerror = () => (l.style.display = "none"); }
    if (S.brand.favicon) $("#favicon").href = BASE + "/" + S.brand.favicon;
  }
  async function switchDeck(id) { if (id === S.id) return; for (let k = 0; S.saving && k < 200; k++) await new Promise((r) => setTimeout(r, 50)); /* 가고 있는 저장이 끝난 뒤 남은 편집까지 저장하고 넘어간다 */ if (S.dirty) await save(); { const d = S.decks.find((x) => x.id === id); if (d && d.kind === "page") { location.href = NexaKinds.url(d); return; } } if (isSheet(S.decks.find((d) => d.id === id))) { location.href = sheetUrl(id); return; } await loadDeck(id); if (LIVE) LIVE.reconnect(); }
  async function init() {
    if (window.NexaMenu) NexaMenu.mount($("#menuBtn"));
    mountSide();  // 옆 패널의 기록·변경(공용) - 첫 loadDeck 전에
    mountComments();  // 옆 패널의 댓글(공용 nexa-comments.js)
    if ((await loadConfig()) === false) return;
    S.tokens = await (await fetch("tokens.json", { cache: "no-store" })).json();
    Render.setTokens(S.tokens); $("#rs-css").textContent = Render.css();
    await loadFonts();
    try { S.langs = await (await fetch("code_langs.json", { cache: "no-store" })).json(); Render.setLangs(S.langs); } catch (e) { S.langs = null; }
    try { S.fontCat = ((await (await fetch("font_catalog.json", { cache: "no-store" })).json()).fonts || []).map((x) => x.name); } catch (e) { S.fontCat = []; }  // 글꼴 고르기의 이름 목록(시트 · 페이지와 같은 파일)
    const r = await api("GET", "/api/decks"); S.decks = r.ok ? r.data : [];
    if (LS.get("noright", "0") === "1") document.body.classList.add("noright");
    if (LS.get("norail", "") === "1") document.body.classList.add("norail");
    // 기본 배치(0.17.2): 왼쪽 226 · 오른쪽 392 · 노트는 아래. 이 배치가 바뀌면 LAYOUT_VER 를 올려 저장된 크기·최대화를 한 번 비운다
    const LAYOUT_VER = "3";  // 3: 아래 패널 기본 높이 132(노트 패널 재배치)
    if (LS.get("layoutVer", "") !== LAYOUT_VER) { ["railW", "rightW", "bottomH", "maxi"].forEach((k) => LS.set(k, "")); LS.set("layoutVer", LAYOUT_VER); }
    for (const [k, v] of [["railW", "--railW"], ["rightW", "--rightW"], ["bottomH", "--bottomH"]]) { const n = +LS.get(k, 0); if (n) document.documentElement.style.setProperty(v, n + "px"); }
    setMode(["edit", "pick", "draw"].includes(S.mode) ? S.mode : "edit"); setTool("rect");
    setBtab(S.btab); if (LS.get("bfold", "0") === "1") toggleBottom();
    if (!S.decks.length) { location.replace("/studio/home.html"); return; }  // 작업할 덱이 없으면 시작 페이지
    mountDeckTabs();  // 머리줄 덱 탭(공용) - 첫 loadDeck 전에(받은 목록으로 그린다)
    const [hid, hn] = decodeURIComponent(location.hash.slice(1)).split("/");
    const slideDecks = S.decks.filter((d) => !isSheet(d));  // 주소에 덱이 없으면 슬라이드 덱 중에서 고른다(시트만 있으면 시트 화면으로)
    await loadDeck(S.decks.some((d) => d.id === hid) ? hid : (slideDecks.find((d) => d.start) || slideDecks[0] || S.decks[0]).id);  // 주소의 덱 > 시작 덱(★) > 첫 덱
    if (hn) { goSlide(+hn - 1); revealThumb(S.cur, true); }
    window.addEventListener("load", () => revealThumb(S.cur, true), { once: true });
    window.addEventListener("hashchange", async () => {
      const [h, n] = decodeURIComponent(location.hash.slice(1)).split("/");
      if (h && h !== S.id && !S.decks.some((d) => d.id === h)) {  // 목록에 아직 없는 덱(방금 밖에서 만든 것) - 목록을 한 번 다시 받는다. 그래도 없으면 조용히 남지 않고 알린다
        const r = await api("GET", "/api/decks");
        if (r.ok && Array.isArray(r.data) && r.data.some((d) => d.id === h)) setDecks(r.data); else toast(`덱 "${h}" 을 찾을 수 없습니다`);
      }
      if (h && h !== S.id && S.decks.some((d) => d.id === h)) await switchDeck(h);
      const k = +n - 1; if (n && k !== S.cur && k >= 0) goSlide(k);
      revealThumb(S.cur, true);
    });

    // 머리줄
    $("#layMax").onclick = () => setMaxi(true); $("#layRestore").onclick = () => setMaxi(false);
    if (LS.get("maxi", "0") === "1") setMaxi(true);
    // 변경 탭 설명(ⓘ) - 다른 단추·객체를 누르면 자동으로 숨긴다
    document.addEventListener("pointerdown", (e) => { if (SIDE && SIDE.P.info && !e.target.closest("#tab-chg [data-chg-info], #tab-chg .chg-info")) { SIDE.P.info = false; SIDE.renderChanges(); } }, true);
    $("#fontDlg").addEventListener("click", onFontDlg);
    $("#shareDlg").addEventListener("click", onShareDlg);
    $("#addDlg").addEventListener("click", onAddDlg); $("#adQ").addEventListener("input", renderAddDlg);
    window.addEventListener("resize", () => { if ($("#addDlg").classList.contains("show")) fitAdd(); }); $("#fontChip").onclick = showFonts;
    ENG = engineNotice({ dirty: () => !!S.dirty, save: async () => { await save(); }, config: applyConfig });
    $("#noticeClose").onclick = () => $("#notice").classList.remove("show");
    $("#noticeActs").addEventListener("click", async (e) => {
      const b = e.target.closest("[data-nact]"); if (!b) return;
      $("#notice").classList.remove("show");
      if (b.dataset.nact === "open") await switchDeck(b.dataset.arg);
      if (b.dataset.nact === "changes") switchTab("chg");
      if (b.dataset.nact === "reload") { if (S.dirty) await save(); location.reload(); }
    });
    $("#undoBtn").onclick = undo; $("#redoBtn").onclick = redo;
    $("#exportBtn").onclick = (e) => exportMenu(e.currentTarget);
    $("#moreBtn").onclick = (e) => moreMenu(e.currentTarget);
    $("#sessChip").onclick = (e) => sessMenu(e.currentTarget);  // 웹 세션 시작·끊기·모델·진행
    $("#presentBtn").onclick = (e) => present(!!e.shiftKey);  // Shift+클릭 = 현재 슬라이드부터(Shift+F5 와 같다)
    $("#rightBtn").onclick = toggleRight;
    $("#railBtn").onclick = toggleRail;
    $("#renderBtn").onclick = doRender;
    api("GET", "/api/session").then((x) => x.ok && renderSession(x.data));
    $("#bnTheirs").onclick = async () => { const mine = deckJson(); S.dirty = false; await reloadExternal("외부 버전을 불러왔습니다(내 편집은 Ctrl+Z 로 복구)"); HIST.revive(mine); };  // Ctrl+Z 한 번 = 버린 내 문서(세 편집기 같다)
    $("#bnMine").onclick = async () => { S.conflict = false; await save(true); };
    // 모드 바
    $$("#modeSeg [data-mode]").forEach((b) => (b.onclick = () => setMode(b.dataset.mode)));
    $$("#drawTools [data-tool]").forEach((b) => (b.onclick = () => setTool(b.dataset.tool)));
    $("#addBtn").onclick = (e) => addMenu(e.currentTarget);
    // 기능 찾기 · 넣기 패널 = 공용(nexa-cmd.js) - 창 · 패널은 이 화면의 메뉴 · 글. 최근 쓴 것 = 전의 팔레트 키(nexa-cmd-recent) 그대로 · 발표 · 새 슬라이드 창이 떠 있으면 열지 않는다(Ctrl+K 와 같은 기준)
    NexaCmd.app("slide", { openMenu, closeMenu, recentKey: "nexa-cmd-recent", off: () => $("#present").classList.contains("show") || $("#addDlg").classList.contains("show"),
      placeholder: "무엇을 할까요? 넣기·발표·내보내기·검사… (↑↓ 고르고 Enter)", insPlaceholder: "무엇을 넣을까요? 예: 차트, 별, 화살표  (Enter = 첫 항목)" });
    NexaCmd.add(slideCommands);
    wireImageDrop();
    $("#chkBtn").onclick = () => { S.chkOnlySlide = true; setBtab("check"); renderCheck(); };
    $("#aiFixBtn").onclick = aiFix; $("#aiPolishBtn").onclick = aiPolish;
    // 서식 줄
    $("#ftb").addEventListener("click", onFtb); $("#ftb").addEventListener("change", onFtb);
    // 글 편집 중의 글자 서식 단추 - 공용 컴포넌트(nexa-format.js)가 편집 상자의 선택에 건다
    // 속성 탭의 색 선택 옆 [색…] - 공용 색 고르기 창(서식 줄의 색 메뉴와 같은 창). 고른 값을 그 선택 상자에 넣고 change 를 일으킨다(선택 상자를 고친 것과 같은 길)
    $("#right").addEventListener("click", (e) => {
      const b = e.target.closest("[data-colorpick]"); if (!b || !window.NexaColor) return;
      const sel = b.parentNode.querySelector("select.colorSel"); if (!sel) return;
      NexaColor.open(b, {
        value: sel.value === "__mix" ? "" : sel.value, groups: (S.tokens && S.tokens.groups) || {}, color: (c) => Render.color(c), noneLabel: "없음", allowNone: [...sel.options].some((o) => o.value === "" && !o.disabled),
        onPick: (v) => {
          if (!sel.isConnected) return; const val = v || "";
          if (![...sel.options].some((o) => o.value === val)) { const o = document.createElement("option"); o.value = val; o.textContent = val + " (직접)"; sel.appendChild(o); }
          sel.value = val; sel.dispatchEvent(new Event("change", { bubbles: true }));
        },
      });
    });
    // 글 편집 중 서식 줄 - 글자색·형광은 공용 색 고르기 창(nexa-color.js)으로: 고른 글자 구간에만 건다(한 글 상자 안에서 글자마다 다른 색). 값 = 테마 색 이름 또는 #rrggbb → 표기 [[색|글]] · [[bg:색|글]]
    NexaFormat.bindSize(document);  // 공용 크기 칸(숫자 · ▲▼ · 목록 - 고르면 select[data-f=size] 의 change 로 온다)
    NexaFormat.bind($("#ftb"), () => (S.editing && S.editing.rich ? S.editing.rich.ed : null), {
      split: {}, color: (c) => Render.color(c),
      after: () => { if (S.editing && S.editing.rich) NexaFormat.sync($("#ftb"), S.editing.rich.ed.state().marks); },
      focus: () => { const h = S.editing && S.editing.rich && S.editing.rich.host; if (h && document.activeElement !== h) h.focus(); },
      pick: (k, anchor, apply, cur) => NexaColor.open(anchor, {
        value: cur || "", groups: (S.tokens && S.tokens.groups) || {}, color: (c) => Render.color(c), noneLabel: k === "c" ? "색 없음(요소의 글자색)" : "형광 없음", onPick: apply,
        onClose: () => { const h = S.editing && S.editing.rich && S.editing.rich.host; if (h && document.activeElement !== h) h.focus(); },  // 직접 고르기의 색 입력이 초점을 가져갔으면 편집 상자로 돌려놓는다
      }),
    });
    // 메모 팝오버 · 보낼 요청 바
    $("#memoTa").addEventListener("input", memoInput);
    attWire($("#memoTa"), "memo"); attWire($("#memo"), "memo");
    $("#memo").addEventListener("click", (e) => {
      const b = e.target.closest("[data-attach],[data-attx]");
      if (!b) { const v = e.target.closest("[data-attv]"); if (v) { const [w, i] = v.dataset.attv.split(":"); NexaLightbox.open(lbItems(ATT[w]), +i); } return; }
      if (b.dataset.attach) attPick("memo"); else { const [w, i] = b.dataset.attx.split(":"); ATT[w].splice(+i, 1); attRender(w); }
    });
    $("#memoTa").addEventListener("keydown", (e) => {
      e.stopPropagation();
      if (e.key === "Escape") { closeMemo(); select(null); }
      if (e.key === "Enter" && !e.shiftKey && !e.isComposing) { e.preventDefault(); memoOk(); } // Enter = 추가, Shift+Enter = 줄바꿈
    });
    $("#memoQuick").addEventListener("click", (e) => { const b = e.target.closest("[data-q]"); if (!b) return; const ta = $("#memoTa"); ta.value = (ta.value ? ta.value.trimEnd() + " " : "") + b.dataset.q; memoInput(); ta.focus(); });
    $("#memoCancel").onclick = closeMemo; $("#memoOk").onclick = memoOk;
    $("#markSend").onclick = sendDrafts; $("#markDiscard").onclick = discardDrafts;
    // 왼쪽 레일
    const left = $("#left");
    left.addEventListener("click", (e) => {
      if (e.target.id === "addSlide") return openAddDlg("end");
      const sh = e.target.closest(".sechead"); if (sh) { toggleSec(+sh.dataset.sec); return; }
      const t = e.target.closest(".thumb"); if (!t) return;
      const i = +t.dataset.i, act = e.target.dataset.act;
      if (act === "dup") dupSlide(i); else if (act === "del") delSlide(i); else goSlide(i);
    });
    left.addEventListener("contextmenu", (e) => { const t = e.target.closest(".thumb"); if (t) thumbMenu(e, +t.dataset.i); });
    left.addEventListener("dragstart", onThumbDragStart); left.addEventListener("dragover", onThumbDragOver); left.addEventListener("drop", onThumbDrop);
    left.addEventListener("dragend", () => { dragFrom = -1; $$(".thumb").forEach((x) => x.classList.remove("drop-before", "drop-after")); });
    // 스플리터 셋 - 왼쪽 레일 폭 · 아래 패널 높이 · 오른쪽 패널 폭. 끌면 바로 반영, 두 번 누르면 처음 크기, 값은 브라우저에 기억.
    // 크기가 바뀌면 슬라이드를 새 영역에 맞춰(확대를 "맞춤"으로) 다시 그리고 썸네일도 새 폭에 맞춘다.
    // 창 크기 변화로 기억한 폭을 다시 맞춘 때(by "fit")는 확대를 그대로 둔다(창 크기 변화의 fitStage 와 같게)
    const relayout = (w, a) => { if (S.zoom && !(a && a.by === "fit")) S.zoom = null; fitThumbs(); fitStage(); };
    // 띠는 공용 컴포넌트(nexa-side.js 의 NexaSide.resizer - 페이지 쪽 레일 · 옆 패널 · 시트 옆 패널과 같은 것: 끌기 · 두 번 누름 · ← → 키 · 기억 · 가운데 최소 360). 여기는 범위와 "바뀐 뒤 다시 맞추기"만
    NexaSide.resizer({ handle: $("#railSplit"), panel: left, cssVar: "--railW", key: "nexa-railW", dir: 1, min: 120, max: 480, ratio: 0.35, onResize: relayout });
    NexaSide.resizer({ handle: $("#rightSplit"), panel: $("#right"), cssVar: "--rightW", key: "nexa-rightW", onResize: relayout });  // 옆 패널의 기준 범위(240 ~ min(720, 화면 절반))
    NexaSide.resizer({ handle: $("#bottomSplit"), cssVar: "--bottomH", key: "nexa-bottomH", axis: "y", min: 72, max: () => Math.max(132, innerHeight * 0.55), onResize: relayout,
      measure: () => ($("#bottom .bpanel.on") ? $("#bottom .bpanel.on").getBoundingClientRect().height : 132) });
    // 그 밖의 크기 변화(창 크기·패널 접기·오른쪽 패널 숨기기)도 같은 방식으로 다시 맞춘다
    if (window.ResizeObserver) { let rT = 0; new ResizeObserver(() => { clearTimeout(rT); rT = setTimeout(() => { fitThumbs(); fitStage(); }, 30); }).observe($("#vpEdit")); }
    // 캔버스
    const stage = $("#stage"), vp = $("#vpEdit");
    stage.addEventListener("pointerdown", onDown);
    // 요소 고르기 · 끌어 옮기기 = 공용 배선(NexaObjects.attach - 시트 · 페이지와 같은 것 · PG-112 ⑧ 1단계 '이동만'). 위 onDown 이 먼저 돌아 슬라이드 고유 갈래
    // (팬 · 그리기 · 링크 · 서식 복사 · 손잡이 · 표 · 범위 선택)를 가르고, 요소를 누른 경우에만 e._nxMove 로 넘긴다(같은 요소의 듣개는 등록 순서대로 - 그래서 attach 를 뒤에 건다).
    // 키 · 크기 조절 · 회전은 아직 슬라이드 고유(keys 끔). 화면 갱신은 전과 같이 모델을 바로 고치고 그 요소만 다시 그린다(옛 끌기 길 · nexa-objAttach 스위치는 PG-112 ⑨ 에서 지움)
    let before = null, orig = null, add = false;
    OBJ = NexaObjects.attach({
      layers: [stage], selClass: "nx-sel", keepFocus: true, toast,
      step: [1, GRID], keepOn: () => true,
      // 개체 키(PG-112 ⑧ 3단계 · DR-P32) - 지우기 · 복제 · 순서 · 화살표는 공용 배선이 받는다(화살표 = 1px · Shift = 격자 8 · Ctrl/Alt 가 붙으면 아님).
      // Esc 는 슬라이드 onKey 에 둔다(서식 복사 → 메모 → 표 칸 → 선택 풀기 순서 · 메뉴 닫기). 공용 듣개는 document capture 라 onKey 의 가드를 여기서 같이 본다
      keys: (e, kc) => {
        if (!kc || kc.cmd === "clear") return false;
        if ($("#present").classList.contains("show") || $("#addDlg").classList.contains("show") || NexaKeys.isOpen()) return false;
        if (/^(INPUT|TEXTAREA|SELECT)$/.test(document.activeElement.tagName) || S.editing) return false;
        if (kc.cmd === "remove" || kc.cmd === "nudge") { const el = selEl(); if (S.mode !== "edit" || (el && S.cell && S.cell.id === el.id)) return false; }  // 표 칸을 고른 중이면 칸 지우기 · 칸 옮기기(onKey)
        return true;
      },
      remove: () => delEl(), duplicate: () => dupEl(), order: (how) => zorder(how),
      // 복사 · 잘라내기 · 붙여넣기(DR-P31 - 공용 개체 클립보드). 모두 고르기(Ctrl+A)는 고른 것이 없어도 되어야 해서 onKey 에 둔다
      copy: (ids) => { const list = ids.map((id) => elById(id)).filter(Boolean).map(clone); toast(`요소 ${list.length}개 복사`); return list; },  // elById(id, 장) - map 의 둘째 인자(색인)가 장으로 넘어가지 않게 감싼다
      paste: (data, n) => dupEl(data, 16 * n) || [],
      // 화면 사이 붙여넣기 · 글로 붙여넣기(nexa-clip.js) - 글 = 요소의 글 · 공용 모형 = 페이지 · 시트가 받는 꼴 · 다른 화면에서 온 것은 가운데에 놓는다
      assets: (data) => elAssets(data),  // 다른 작업 공간의 슬라이드에서 복사한 것도 원본 그대로(F5 - 그림은 옮기고 시트 연결은 끊는다)
      kind: "slide", api, text: (ids) => NexaClip.zwOff(ids.map((id) => elPlain(elById(id))).filter(Boolean).join("\n")),  // text/plain - 표기 막음 글자는 뺀다(PG-174)
      portable: (ids) => elPortable(ids.map((id) => elById(id)).filter(Boolean)),
      pasteForeign: (list, n) => addPortable(list, n), pasteText: (text) => (cellEl() ? (cellsPaste(text), []) : addTextEl(text)), png: (ids) => elPng(ids),
      // 표 칸을 고른 중이면 그 칸만 복사 · 잘라내기 · 그 칸에 붙여넣기(PowerPoint 와 같게)
      part: (cut) => cellsPart(cut), pastePart: (data) => cellsPastePart(data),
      native: (cl, alive) => elNative(cl, alive),  // 요소 → PowerPoint 고유 형식(도형 · 표 - 서버 PC 에서 편집할 때)
      pasteFace: true,  // 골라 붙여넣기에 '원본 글꼴 유지'(mode face - 밖에서 온 표의 글꼴 이름을 face 로)
      pastePpt: true,  // 골라 붙여넣기에 PowerPoint 도형 '개체로'(mode ppt - Ctrl+V 와 같은 PowerPoint 도형 길 · F17)
      // 골라 붙여넣기 - 표 칸을 고른 채 [표로](원본 글꼴 유지 포함)면 Ctrl+V 와 같이 그 칸부터 채운다(F9 - 서식째 · 칸 없이 표만 골랐으면 새 표)
      pasteAs: (mode, d) => (mode === "ppt" ? pptAs(d) : mode === "picture" ? (d.file ? addImageFiles([d.file], null) : null) : mode === "text" ? addTextEl(d.plain)
        : cellEl() && (d.table || d.grid) ? (d.table ? cellsPasteBlock(blockOfHtml(d.table), CELL_FMT_HTML) : cellsPasteBlock(d.grid.map((r) => r.map((v) => ({ v })))), [])
        : mode === "face" && d.tableFace ? addTableObj(d.tableFace, { face: true }) : d.table ? addTableObj(d.table) : d.grid ? addTableEl(d.grid) : d.file ? addImageFiles([d.file], null) : addTextEl(d.plain)),
      hit: (t, e) => (e && e._nxMove) || null,
      el: (id) => $(`#host .rs-el[data-id="${CSS.escape(id)}"]`),
      rect: (id) => { const b = boxOf(elById(id)); return { x: b.x, y: b.y, w: b.w, h: b.h }; },  // 사본 - boxOf 는 요소 자체를 돌려준다(끌기 시작 값이 함께 바뀌면 안 된다)
      scale: () => scale,
      // 규칙 - 잠금 + 크기 조절 안내선(0.26.57)이 보는 비율 · 최소 · 돌림 · 선(resizeRect 의 규칙과 같다: 그림 = 모서리에서 비율 · 도형 = Shift · 최소 4)
      rules: (id) => { const x = elById(id) || {}; return { locked: !!x.locked, ratio: x.type === "image" || x.type === "icon" ? "keep" : "shift", min: 4, line: isLine(x), rot: ROTATABLE(x) ? +x.rot || 0 : 0 }; },
      place: (v, free) => snap(v, free), snapTol: (k) => 6 / k + 2,
      guides: (ids) => slideTargets(ids),  // 슬라이드 테두리 · 가운데 · 안전 여백 + 움직이지 않는 요소(표 끌기 옛 길과 같은 함수)
      onPress: (id, e) => { OBJ.select(selIds(), true); before = deckJson(); orig = new Map(); add = !(e.target.closest && e.target.closest(".hd")) && (e.shiftKey || e.ctrlKey || e.metaKey); if (add) e.preventDefault(); },  // 손잡이 위의 Shift = 비율(고르기 아님)
      onSelect: (ids) => { if (add) setSelection(ids); else if (ids.length === 1) select(ids[0]); else if (ids.length) setSelection(ids); else select(null); },
      // 크기 계산 = 전과 같은 식(NexaObjects.resizeEdges): 끈 변을 격자에(Ctrl = 1px) · 그림 = 모서리에서 비율 유지(Shift 로 풀기) · 도형 = Shift 로 비율 유지 · 돌린 요소 = 요소의 축으로 · 최소 4
      resizeRect: (id, s, h, dx, dy, e) => {
        const x = elById(id) || {}, free = e.ctrlKey || e.metaKey, pic = x.type === "image" || x.type === "icon", rot0 = ROTATABLE(x) && (+x.rot || 0) % 360 ? +x.rot : 0;
        return NexaObjects.resizeEdges({ x: s.x, y: s.y, w: s.w, h: s.h }, h, dx, dy, { place: (v) => snap(v, free), keep: pic ? h.length === 2 && !e.shiftKey : e.shiftKey, rot: rot0, min: 4 });
      },
      // 선 끝점(p1 · p2) = 전과 같은 식: 끈 끝을 격자에(Ctrl = 1px) · 반대쪽 끝은 제자리. Shift = 반대쪽 끝을 중심으로 15° 단위(페이지 · 시트와 같은 규칙)
      endRect: (id, s, h, dx, dy, e) => {
        const x = elById(id); if (!x) return s;
        if (!orig.has(id)) orig.set(id, clone(x));
        const q = orig.get(id), free = e.ctrlKey || e.metaKey, p1 = h === "p1", bx = p1 ? q.x2 : q.x1, by = p1 ? q.y2 : q.y1;
        let ax = snap((p1 ? q.x1 : q.x2) + dx, free), ay = snap((p1 ? q.y1 : q.y2) + dy, free);
        if (e.shiftKey) { const len = Math.hypot(ax - bx, ay - by), st = Math.PI / 12, a = Math.round(Math.atan2(ay - by, ax - bx) / st) * st; ax = Math.round((bx + len * Math.cos(a)) * 1000) / 1000; ay = Math.round((by + len * Math.sin(a)) * 1000) / 1000; }
        const ends = p1 ? { x1: ax, y1: ay, x2: bx, y2: by } : { x1: bx, y1: by, x2: ax, y2: ay }, b = Render.lineBox({ ...q, ...ends });
        return { x: b.x, y: b.y, w: b.w, h: b.h, ends };
      },
      preview: (id, r, why) => {
        if (!r) return; const x = elById(id); if (!x) return;
        if (!orig.has(id)) orig.set(id, clone(x));
        if (why === "resize" && r.ends) { Object.assign(x, r.ends); Object.assign(x, Render.lineBox(x)); renderElementDom(x); return; }  // 선 끝점
        if (why === "resize") {
          const q = orig.get(id); Object.assign(x, { x: r.x, y: r.y, w: r.w, h: r.h });
          if (x.type === "group" && q.children) {  // 묶음 크기 조절 - 자식 위치·크기를 비율로(글자 크기는 그대로)
            const sx = x.w / (q.w || 1), sy = x.h / (q.h || 1);
            x.children = q.children.map((c) => { const k = clone(c); if (isLine(k)) { k.x1 *= sx; k.x2 *= sx; k.y1 *= sy; k.y2 *= sy; Object.assign(k, Render.lineBox(k)); } else { k.x = Math.round(k.x * sx); k.y = Math.round(k.y * sy); k.w = Math.max(4, Math.round(k.w * sx)); k.h = Math.max(4, Math.round(k.h * sy)); } return k; });
          }
          renderElementDom(x); return;
        }
        const q = orig.get(id), b = boxOf(q), dx = r.x - b.x, dy = r.y - b.y;
        if (isLine(x)) { x.x1 = q.x1 + dx; x.x2 = q.x2 + dx; x.y1 = q.y1 + dy; x.y2 = q.y2 + dy; Object.assign(x, Render.lineBox(x)); } else { x.x = q.x + dx; x.y = q.y + dy; }
        renderElementDom(x);
      },
      showGuides: (lines) => { drawSel(); drawGuides(lines || []); renderMarks(); },
      commit: (list, why) => {
        if (why === "nudge") {  // 화살표 - 누를 때마다 기록 하나(전과 같다)
          snapshot();
          for (const it of list) {
            const x = elById(it.id); if (!x) continue;
            const b = boxOf(x), dx = Math.round((it.rect.x - b.x) * 1000) / 1000, dy = Math.round((it.rect.y - b.y) * 1000) / 1000;
            if (isLine(x)) { x.x1 += dx; x.x2 += dx; x.y1 += dy; x.y2 += dy; Object.assign(x, Render.lineBox(x)); } else { x.x += dx; x.y += dy; }
          }
          afterChange(); return;
        }
        HIST.push("drag", before); afterChange();  // 끌기 - 모델은 preview 가 이미 고쳤다
      },
    });
    // 회전 손잡이 - 규칙은 공용(NexaObjects.rotator - 페이지·시트와 같은 것). 여기는 슬라이드 고유: 끄는 동안 요소를 다시 그리고, 놓으면 끌기와 같은 길로 기록한다
    NexaObjects.rotator({
      find: (e) => (S.mode === "edit" && !S.editing && e.target.closest ? e.target.closest("#ov .hdrot") : null),
      target: () => { const el = selEl(); if (!el || el.locked || !ROTATABLE(el) || isMulti()) return null; const node = $(`#host .rs-el[data-id="${CSS.escape(el.id)}"]`); return node ? { id: el.id, el: node, rot: +el.rot || 0, before: deckJson() } : null; },
      show: (t, a) => { const el = elById(t.id); if (!el) return; if (a) el.rot = a; else delete el.rot; renderElementDom(el); drawSel(); },
      commit: (t) => { HIST.push("drag", t.before); afterChange(); },
    });
    vp.addEventListener("pointerdown", (e) => { if (e.target === vp || e.target.id === "stageWrap") { if (spaceDown || e.button === 1) onDown(e); else { select(null); closeMemo(); } } });
    window.addEventListener("pointermove", onMove); window.addEventListener("pointerup", onUp);
    stage.addEventListener("dblclick", (e) => { if (S.mode !== "edit") return; const n = topEl(e.target); if (!n) return; const el = elById(n.dataset.id); if (isTbl(el)) { const rc = cellAt(el, toSlide(e)); if (rc) { select(el.id); startCellEdit(el, rc); return; } } select(n.dataset.id); startEdit(selEl()); });
    stage.addEventListener("contextmenu", ctxMenu);
    $("#vpPng").addEventListener("contextmenu", pngMenu);
    inkWire();
    NexaZoom.bind({ host: vp, get: () => scale, set: (z, a) => setZoom(z * 100, a || undefined), fit: () => setZoom(null) });  // Ctrl+휠 · Ctrl+= − 0 1 - 세 편집기 같은 기준(공용)
    vp.addEventListener("scroll", () => placeMemo());
    // 아래 패널 · 바닥줄
    $("#bTabs").addEventListener("click", (e) => { const b = e.target.closest("[data-b]"); if (b) { if (b.classList.contains("on") && !$("#bottom").classList.contains("fold")) toggleBottom(); else setBtab(b.dataset.b); } });
    $("#bFold").onclick = toggleBottom;
    $("#outlineList").addEventListener("click", (e) => { const d = e.target.closest("[data-i]"); if (d) { goSlide(+d.dataset.i); revealThumb(S.cur); } });
    $("#bp-check").addEventListener("click", onChkClick);
    $("#prevBtn").onclick = () => goSlide(S.cur - 1); $("#nextBtn").onclick = () => goSlide(S.cur + 1);
    $("#zoomSlider").addEventListener("input", (e) => setZoom(+e.target.value));
    $("#zoomIn").onclick = () => setZoom(NexaZoom.step(scale, 1) * 100); $("#zoomOut").onclick = () => setZoom(NexaZoom.step(scale, -1) * 100);
    $("#zoomPct").onclick = () => setZoom(100); $("#zoomFit").onclick = () => setZoom(null);
    // 오른쪽 패널
    $$(".tabs .chip").forEach((b) => (b.onclick = () => switchTab(b.dataset.tab)));
    const P = $("#tab-props"); P.addEventListener("change", onPropChange); P.addEventListener("search", (e) => { if (e.target.dataset.lang && !e.target.value) onPropChange(e); });  // ✕ 로 지우면 바로 반영
    NexaShape.bindLink(P, { open: (v) => followEdit(v), toast, check: slideLinkWhy });  // 링크 칸의 [열기](공용 칸 · 0.26.61) - 저장은 위 data-k="link"(onPropChange → setProp)
    P.addEventListener("click", onPropClick);
    NexaShape.bindSize(P);  // 크기 묶음(공용) - 🔗 비율 고정 기억(편집기 · 종류별) · 치는 동안 다른 쪽 · 배율 칸을 따라 보인다(저장은 onPropChange)
    P.addEventListener("keydown", (e) => { if (e.key === "Enter" && !e.isComposing && e.target.matches && e.target.matches("input[type=number]")) { e.preventDefault(); e.stopPropagation(); e.target.blur(); } });  // stopPropagation - blur 뒤 초점이 body 라 문서의 Enter 단축키(글자 편집 시작)가 이 Enter 를 받아 편집 상자를 열었다(다음 누름이 그 상자를 닫는 데 쓰임)  // 숫자 칸 - Enter 로 바로 반영(페이지·시트 속성 탭과 같다 · 전에는 다른 곳을 눌러야 반영돼 그 누름이 한 번 먹혔다)
    // 면·테두리의 공용 칸(data-ns) - 고른 요소 가운데 같은 종류 모두에(잠긴 것은 빼고 · 속성 패널의 다른 칸과 같은 범위). 색 창은 템플릿 색 토큰 묶음을 함께 보인다
    NexaShape.bind(P, {
      target: (t) => (t.closest("[data-nsp]") && selEl() ? selEl().id : null),
      set: (id, fn) => { const k = selEl() && selEl().type; mutate((x) => (x.type === "image" ? fromImgModel(x, fn(toImgModel(x))) : fromShape(x, fn(toShape(x)))), (x) => x.type === k && !x.locked); },  // 그림 = 자르기 · 투명도 · 대체 텍스트까지(toImgModel)
      color: (c) => Render.color(c), groups: () => (S.tokens && S.tokens.groups) || undefined,
    });  // 속성 패널의 단추·요소 목록(주석 뒤에 묻혀 있어 눌러도 안 되던 회귀)
    document.addEventListener("error", (e) => {  // 그림 읽기 실패 재시도 - 많은 그림이 한꺼번에 내려받다 끊기면(ERR_ABORTED 등) 0.5·1.5·4초 뒤 다시(캐시 우회), 3번까지
      const im = e.target; if (!(im instanceof HTMLImageElement) || !im.classList.contains("rs-img")) return;
      const n = +(im.dataset.retry || 0); if (n >= 3) return;
      im.dataset.retry = n + 1;
      const base = (im.dataset.src0 = im.dataset.src0 || im.getAttribute("src"));
      setTimeout(() => { if (im.isConnected) im.src = base + (base.includes("?") ? "&" : "?") + "r=" + (n + 1) + "_" + Date.now(); }, [500, 1500, 4000][n]);
    }, true);
    $("#notesTa").addEventListener("input", onNotes);
    // 발표 · 도움말
    $("#present").addEventListener("click", (e) => { const ln = e.target.closest("[data-link]"); if (ln && followLink(ln.dataset.link)) return; pStep(e.clientX < innerWidth / 3 ? -1 : 1); renderPresent(); });
    document.addEventListener("fullscreenchange", () => { if (!document.fullscreenElement && $("#present").classList.contains("show")) endPresent(); });
    setInterval(() => { if ($("#present").classList.contains("show")) renderPresent(); }, 1000);
    NexaKeys.set(HELP, { typing: () => !!S.editing, off: () => $("#present").classList.contains("show") || $("#addDlg").classList.contains("show") });  // F1 · ? = 단축키 도움말(공용)
    // 전역
    new ResizeObserver(() => fitStage()).observe(vp);
    document.addEventListener("keydown", onKey);
    // 링크 알림 - Ctrl 을 누르고 있는 동안 링크 위의 커서가 손 모양(body.lnk) · 링크에 머무르면 어디로 가는지 말풍선(title)
    const linkHint = (e) => document.body.classList.toggle("lnk", !!(e.ctrlKey || e.metaKey) && !S.editing);
    document.addEventListener("keydown", linkHint, true); document.addEventListener("keyup", linkHint, true);
    window.addEventListener("blur", () => document.body.classList.remove("lnk"));
    $("#stage").addEventListener("mouseover", (e) => {
      const ln = e.target.closest && e.target.closest("[data-link]"); if (!ln || ln.title || ln.dataset.link === "[object Object]") return;
      const v = ln.dataset.link; ln.title = v.startsWith("#") ? `Ctrl+클릭 = 슬라이드 ${v} 로 이동` : `Ctrl+클릭 = ${v} 열기`;
    });
    shellKeys({ save: () => save(), undo: () => undo(), redo: () => redo(),
      busy: () => S.editing || $("#present").classList.contains("show") || $("#addDlg").classList.contains("show") || NexaKeys.isOpen() });  // onKey 뒤에 건다 - onKey 가 먼저 처리한 Ctrl+S 는 거른다(발표 중 · 추가 창에서도 저장)
    document.addEventListener("keyup", (e) => { if (e.key === " ") { spaceDown = false; if (!S.pan) document.body.classList.remove("panning"); } });
    document.addEventListener("pointerdown", (e) => { if (!e.target.closest(".menu") && !e.target.closest("#ftb") && !e.target.closest("#addBtn,#exportBtn,#moreBtn,#sessChip")) closeMenu(); });
    window.addEventListener("resize", () => { fitStage(); fitThumbs(); if ($("#present").classList.contains("show")) renderPresent(); });
    window.addEventListener("beforeunload", (e) => { if (S.dirty) { save(); e.preventDefault(); e.returnValue = ""; } });
    FOLLOW.start(2000);
    // 실시간 연결(동시 편집 2단계) - 바뀌면 바로 applyVersion · 함께 보는 사람은 캔버스 테두리와 머리줄 칩. 내 위치는 1초마다 보고 바뀐 때만 보낸다
    if (window.NexaLive) { LIVE = NexaLive.create({ api, base: BASE, deckId: () => S.id, tab: TAB, onVersion: (v) => applyVersion(v), onPresence: () => renderMarks(), chip: "#sessChip" }); setInterval(livePresence, 1000); }
    document.body.dataset.ready = "1";  // 준비 끝 표지(세 편집기 · 보기 화면 같은 이름 - PG-117) - 리스너 · 첫 그리기 · 따라 읽기까지. 덱이 없어 시작 페이지로 가거나 예외면 서지 않는다
  }
  window.NexaStudioLink = { refreshLinks, sheetLinkDialog, S };  // 시트 연결 - 시험·다른 모듈용
  init().catch((e) => { console.error(e); setStatus("error", "오류"); toast("초기화 오류: " + e.message, 6000); });
})();
