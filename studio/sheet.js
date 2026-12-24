/* nexa-slide 시트 편집 화면(/studio/sheet.html?deck=<id>) - kind:"sheet" 문서(docs/sheets.md)의 격자 편집·서식·수식 계산·요청·xlsx 내보내기.
   저장·충돌·폴링·요청은 슬라이드 편집기(studio.js)와 같은 서버 API 를 쓴다.
     GET/PUT /api/deck/<id>(?base=버전·force=1)   GET /api/version/<id>(2초)   GET·POST /api/requests/<id>   POST /api/export/<id>
   구성
     머리줄     ← 편집기 · 목록 · 제목 · 저장 상태 · 세션 · 실행 취소 · 엑셀로 내보내기 · 요청 패널
     서식 줄    굵게·기울임·밑줄 · 크기 · 글자색·배경 · 정렬 · 줄바꿈 · 표시 형식 · 병합 · 행·열 · 틀 고정
     수식 줄    셀 주소(이동) · 값/수식
     격자       선택(클릭·끌기·Shift) · 입력(바로 치기·F2·두 번 클릭) · 복사/붙여넣기(탭 구분 - 엑셀과 주고받기) · 열 너비·행 높이 끌기
     아래       시트 탭(전환·추가·이름 바꾸기·삭제)
     오른쪽     AI 요청 - 고른 범위(range)와 글을 남기면 세션이 sheets[].cells 를 고치고 done + reply
   셀 입력 규칙: 숫자로 읽히면 숫자, '=' 로 시작하면 수식(f, 계산값은 v 에 캐시), ' 로 시작하면 글자 그대로. */
(function () {
  "use strict";
  // 허브 중계(/w/<id>/studio/)로 열렸으면 그 접두를 서버 경로 앞에 붙인다(studio.js 와 같다)
  const BASE = (location.pathname.match(/^\/w\/[^/]+/) || [""])[0];
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const esc = (s) => String(s == null ? "" : s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
  const clone = (o) => JSON.parse(JSON.stringify(o));
  const NS = BASE ? BASE.slice(3) + ":" : "";
  const LS = { get(k, d) { try { const v = localStorage.getItem("nexa-" + k); return v == null ? d : v; } catch (e) { return d; } },
               set(k, v) { try { if (v === "" || v == null) localStorage.removeItem("nexa-" + k); else localStorage.setItem("nexa-" + k, v); } catch (e) { /* 저장소 없음 */ } } };
  /** 옵션 창(공용 nexa-prefs.js)의 켬/끔 - 기본 켬 · 모듈이 없으면 늘 켬. 동기(localStorage 를 바로 읽는다) · sheetx.js 는 같은 꼴의 PREF */
  const PREF = (id) => !window.NexaPrefs || NexaPrefs.get(id);
  /** 계산기 끄개(옵션 '시트 · 고급') - 속성 대입만(그 속성이 없는 판의 sheetcalc.js 에서도 해가 없다). 등록 뒤 한 번 + 바꿀 때 */
  const calcFlags = () => { if (window.NexaCalc) { NexaCalc.incOff = !PREF("incCalc"); NexaCalc.cfOld = !PREF("cfFast"); } };
  // 옵션 창 '성능' 항목 - 끄면 그 기능을 쓰지 않을 뿐 문서 내용 · 저장 · 내보내기는 같다. 문서를 읽기 전에 등록한다(store 항목의 값을 처음부터 그 키로 읽게)
  if (window.NexaPrefs) {
    const SX = () => window.NexaSheetX, GQ = "시트 · 고급(문제가 있을 때만 끄세요)";
    NexaPrefs.app("sheet");
    NexaPrefs.common({ chgKey: "nexa-sheetChgOff", side: () => window.NexaSheetSide, live: () => LIVE });  // 변경 표시 끄개 = 변경 탭 [표시 끄기]와 같은 키(nexa-side 앞말 sheet + ChgOff)
    NexaPrefs.add({ id: "statusSum", group: "시트", label: "선택 범위 합계 · 평균 · 개수 표시", help: "끄면 큰 범위를 고를 때 빨라집니다. 상태 줄에 합계가 나오지 않습니다",
      apply: () => { if (SX()) SX().onSel(); } });
    NexaPrefs.add({ id: "formulaHelp", group: "시트", label: "함수 자동 완성 · 인수 도움말", help: "끄면 수식을 칠 때 후보 목록과 인수 도움말 상자를 띄우지 않아 입력이 가벼워집니다. 수식 입력 · 칸 고르기 · F4 는 그대로입니다",
      apply: () => { if (SX() && SX().acSync) SX().acSync(); } });
    NexaPrefs.add({ id: "dvMarks", group: "시트", label: "유효성 검사에 어긋난 칸 표시", help: "끄면 다시 그릴 때마다 칸 값을 검사해 붉은 삼각형을 다는 일을 건너뜁니다. 입력할 때의 검사 · 경고와 ▼ 목록은 그대로입니다",
      apply: () => { if (SX() && SX().dvMarks) SX().dvMarks(); } });
    NexaPrefs.add({ id: "liveCharts", group: "시트", label: "차트 바로 갱신", help: "끄면 칸을 고칠 때마다 차트를 다시 그리지 않고 편집이 멈춘 뒤(1.5초) 한 번에 그립니다. 차트를 옮기거나 크기를 바꾸면 바로 따라갑니다",
      apply: (on) => { if (on) chartFlush(); } });
    NexaPrefs.add({ id: "incCalc", group: GQ, label: "바뀐 칸만 다시 계산", help: "끄면 고칠 때마다 모든 수식을 처음부터 다시 계산합니다(느려짐). 계산 결과가 이상할 때 비교용으로만 끄세요",
      apply: () => { calcFlags(); if (window.NexaCalc && NexaCalc.forget) NexaCalc.forget(); } });
    NexaPrefs.add({ id: "cfFast", group: GQ, label: "조건부 서식 빠른 판정", help: "끄면 조건부 서식 규칙을 칸마다 새로 읽어 판정합니다(느려짐). 서식 결과가 이상할 때 비교용으로만 끄세요",
      apply: () => { calcFlags(); if (S.deck) { prepDrop(); renderGrid(); renderSel(); } } });
    calcFlags();
  }
  const TAB = (() => { try { let t = sessionStorage.getItem("nexaTab"); if (!t) { t = (crypto.randomUUID ? crypto.randomUUID() : Math.random().toString(36).slice(2)).slice(0, 8); sessionStorage.setItem("nexaTab", t); } return t; } catch (e) { return Math.random().toString(36).slice(2, 10); } })();

  // 테마 미리 보기(시작 페이지 → sheet.html?preview=<테마 키>&title=) - 새 시트와 같은 탭을 서버가 파일 없이 만들어 준다(/api/sheet-preview).
  // 고쳐 볼 수는 있지만 저장·요청·세션·실시간 연결은 없다(그 밖의 API 는 부르지 않는다)
  const PREVIEW = new URLSearchParams(location.search).get("preview") || "";
  const DEF_W = 96, DEF_H = 24, HW = 46, HH = 24, DEF_ROWS = 100, DEF_COLS = 26;
  const S = {
    id: PREVIEW ? "preview" : new URLSearchParams(location.search).get("deck") || "", deck: null, version: null, savedJson: null, reqVersion: null,
    dirty: false, saving: false, conflict: false, undo: [], redo: [], decks: [],
    ti: 0, cur: { r: 0, c: 0 }, anchor: { r: 0, c: 0 }, sel: { r1: 0, c1: 0, r2: 0, c2: 0 },
    edit: null,  // {r, c, mode:"enter"|"edit", orig}
    shapeEd: null,  // 도형 글을 그 자리에서 고치는 중 {id, tab, box, ta}(startShapeEdit - PG-129)
    clip: null, reqs: [], reqTab: LS.get("sheetReqTab", "1") !== "0", reqDone: false, fu: null, reqCur: null, session: null,
  };
  const sheet = () => S.deck.sheets[S.ti];

  // ---------------------------------------------------------------- 공통
  // api · toast · setStatus · banner · openMenu · closeMenu = 공용 뼈대(nexa-shell.js) - 슬라이드·페이지와 같은 것
  const SC = window.NexaSheetCmt;  // 댓글의 셀 쪽 규칙(sheetcmt.js) - 화면은 공용 nexa-comments.js
  const SB = window.NexaSheetBd;  // 칸 테두리(셀 키 bd)의 규칙(sheetborder.js) - 읽기 · 쓰기 · 겹침 · 복사 꼴
  let CMT = null;  // 댓글 패널 · 명령(NexaComments.mount - mountComments)
  let ENG = null;  // 엔진·설정 변경 안내(공용 NexaShell.engineNotice - bind 에서 만든다)
  let FOPT = null;  // 자동 채우기 옵션 단추(#fillOptBtn)가 가리키는 방금 한 채우기 - { deck, tab, g, t, ctrl, mode, before(칸 → 채우기 전 값), top(실행 취소 기록 끝) } · 채우기 핸들 절(fillOpt*)
  const { api, toast, setStatus, banner, closeMenu, openMenu: shellMenu, engineNotice, keys: shellKeys } = NexaShell.create({
    base: BASE, tab: TAB, esc, toastMs: 2400, cache: "no-store", menuKeepFocus: true,  // menuKeepFocus - 격자 입력칸의 초점을 뺏지 않게
    menuAfterEsc: () => { if (document.activeElement === document.body && !S.edit && typeof focusGrid === "function") focusGrid(); },  // Esc 로 메뉴를 닫은 뒤에도 화살표가 셀을 옮기게(오른쪽 클릭이 초점을 body 로 떨어뜨린다)
    guard: (method, url) => (PREVIEW && !url.startsWith("/api/sheet-preview") ? { ok: false, status: 0, data: null, headers: new Headers() } : null),  // 미리 보기 - 저장·요청 없음
  });
  if (window.NexaClip && NexaClip.onNotice) NexaClip.onNotice((m, ms) => toast(m, ms));  // 클립보드가 낮춰 붙일 때의 까닭 알림(F10 · F11 - nexa-clip.js notice)
  /** 메뉴 - 항목을 실행한 뒤 초점이 아무 데도 없으면(메뉴 단추가 사라져 body) 격자로 돌려준다: 행 삽입 같은 항목 뒤 바로 Ctrl+Z · 화살표가 먹게. 창·입력 칸을 연 항목은 그대로 둔다 */
  const openMenu = (anchor, items, o) => shellMenu(anchor, items.map((it) => (it && typeof it === "object" && it.act ? { ...it, act: () => { const r = it.act(); setTimeout(() => { if (document.activeElement === document.body && !S.edit && typeof focusGrid === "function") focusGrid(); }, 0); return r; } } : it)), o);
  document.addEventListener("mousedown", (e) => { if (!e.target.closest(".menu")) closeMenu(); });

  // ---------------------------------------------------------------- 주소
  const colName = (c) => { let s = ""; c += 1; while (c > 0) { const m = (c - 1) % 26; s = String.fromCharCode(65 + m) + s; c = Math.floor((c - 1) / 26); } return s; };
  const colIndex = (s) => { let n = 0; for (const ch of s.toUpperCase()) n = n * 26 + (ch.charCodeAt(0) - 64); return n - 1; };
  const key = (r, c) => colName(c) + (r + 1);
  const parseRef = (s) => { const m = /^\$?([A-Za-z]{1,3})\$?(\d+)$/.exec(String(s).trim()); return m ? { r: +m[2] - 1, c: colIndex(m[1]) } : null; };
  function parseRange(s) {
    const [a, b] = String(s || "").split(":"); const p = parseRef(a), q = b ? parseRef(b) : p; if (!p || !q) return null;
    return { r1: Math.min(p.r, q.r), c1: Math.min(p.c, q.c), r2: Math.max(p.r, q.r), c2: Math.max(p.c, q.c) };
  }
  const rangeName = (g) => (g.r1 === g.r2 && g.c1 === g.c2 ? key(g.r1, g.c1) : `${key(g.r1, g.c1)}:${key(g.r2, g.c2)}`);
  const inRange = (g, r, c) => r >= g.r1 && r <= g.r2 && c >= g.c1 && c <= g.c2;

  // ---------------------------------------------------------------- 셀 읽기·쓰기 - 값만 있는 셀은 값 그대로(문자열·숫자·불), 서식·수식이 있으면 객체
  const cellObj = (sh, k) => { const v = sh.cells[k]; return v == null ? {} : typeof v === "object" ? v : { v }; };
  function putCell(sh, k, o) {
    const x = {}; for (const [kk, vv] of Object.entries(o)) if (vv !== undefined && vv !== null && vv !== "" && (vv !== false || kk === "v" || o.s)) x[kk] = vv;  // 서식 끔(false)은 키를 지운다 - 값 FALSE·스타일(s)을 덮는 false 는 남긴다
    if (x.farRef !== undefined && x.farRef !== x.f) delete x.farRef;  // 한도 밖 참조 표지(PG-232)는 가져온 수식 글 그대로일 때만 - 글이 바뀌었으면 지운다
    const ks = Object.keys(x);
    if (!ks.length) delete sh.cells[k]; else if (ks.length === 1 && ks[0] === "v") sh.cells[k] = x.v; else sh.cells[k] = x;
  }
  const farAt = (sh, k) => !!(window.NexaCalc && NexaCalc.farKept && NexaCalc.farKept(sh.cells[k]));  // 한도 밖 참조 표지(PG-232) 칸 - 같은 글을 다시 넣어도 넣기를 태워 표지를 푼다(endEdit · 입력줄)
  const cellVal = (sh, k) => { const v = sh.cells[k]; return v == null ? null : typeof v === "object" ? (v.v === undefined ? null : v.v) : v; };

  function normSheet(sh, i) {
    if (!sh.id) sh.id = "t" + String(i + 1).padStart(2, "0");
    if (!sh.name) sh.name = "Sheet" + (i + 1);
    if (!sh.cells || typeof sh.cells !== "object") sh.cells = {};
    return sh;
  }
  /** 화면 격자 크기 - size(없으면 100×26), 데이터가 더 크면 데이터에 맞춘다 */
  function dims(sh) {
    let rows = (sh.size && +sh.size.rows) || DEF_ROWS, cols = (sh.size && +sh.size.cols) || DEF_COLS;
    for (const k of Object.keys(sh.cells)) { const p = parseRef(k); if (p) { rows = Math.max(rows, p.r + 1); cols = Math.max(cols, p.c + 1); } }
    for (const m of merges(sh)) { rows = Math.max(rows, m.r2 + 1); cols = Math.max(cols, m.c2 + 1); }
    return { rows, cols };
  }
  // 숨긴 행·열 - 탭 hiddenRows(["5", …] 행 번호)·hiddenCols(["C", …]) 와 필터로 가린 행(filter.rows, sheetx.js) - 모두 저장
  const ROWSET = new WeakMap(), rowSet = (a) => { let s = ROWSET.get(a); if (!s) ROWSET.set(a, (s = new Set(a))); return s; };  // 행 번호 · 열 이름 목록 → Set(목록이 바뀌면 새 배열이라 다시 만든다)
  const colHidden = (sh, c) => (Array.isArray(sh.hiddenCols) ? rowSet(sh.hiddenCols).has(colName(c)) : !!(sh.hiddenCols && sh.hiddenCols.includes(colName(c))));  // 칸마다 불린다 - 목록 Set(rowSet)
  const rowHidden = (sh, r) => !!((Array.isArray(sh.hiddenRows) && rowSet(sh.hiddenRows).has(String(r + 1))) || (sh.filter && Array.isArray(sh.filter.rows) && rowSet(sh.filter.rows).has(String(r + 1))));
  const colW = (sh, c) => (colHidden(sh, c) ? 0 : (sh.cols && +sh.cols[colName(c)]) || DEF_W);
  const rowH = (sh, r) => (rowHidden(sh, r) ? 0 : (sh.rows && +sh.rows[String(r + 1)]) || DEF_H);
  // 병합 목록(["A1:B2", …]) → 범위 - 같은 배열이고 내용도 같으면 전에 읽은 것을 다시 쓴다(칸마다 · 그릴 때마다 불린다). 배열은 사본으로 돌려준다(범위 객체는 함께 쓴다 - 고치지 않는다)
  // (한 줄 - 시험이 이 줄만 떼어 쓴다 · 기억 WeakMap 은 감싼 함수 인수 M)
  const merges = ((M) => (sh) => { const a = sh.merges; if (!Array.isArray(a)) return (a || []).map(parseRange).filter(Boolean); let e = M.get(a); if (!e || e.src.length !== a.length || e.src.some((x, i) => x !== a[i])) M.set(a, (e = { src: a.slice(), out: a.map(parseRange).filter(Boolean) })); return e.out.slice(); })(new WeakMap());
  const mergeAt = (sh, r, c) => merges(sh).find((m) => inRange(m, r, c)) || null;
  function expandForMerges(sh, g) {  // 범위가 병합 셀에 걸치면 병합 전체가 들어가게 넓힌다
    const R = NexaTable.expandRange({ r0: g.r1, c0: g.c1, r1: g.r2, c1: g.c2 }, merges(sh).map(toMerge));  // 공용 계산(nexa-table.js · 슬라이드·페이지와 같은 뜻)
    return R.r0 === g.r1 && R.c0 === g.c1 && R.r1 === g.r2 && R.c1 === g.c2 ? { ...g } : { r1: R.r0, c1: R.c0, r2: R.r1, c2: R.c1 };
  }
  // 병합 범위 {r1, c1, r2, c2}(끝 포함) ↔ 공용 꼴 {r, c, rs, cs}(nexa-table.js)
  const toMerge = (g) => ({ r: g.r1, c: g.c1, rs: g.r2 - g.r1 + 1, cs: g.c2 - g.c1 + 1 }), fromMerge = (m) => ({ r1: m.r, c1: m.c, r2: m.r + m.rs - 1, c2: m.c + m.cs - 1 });

  // ---------------------------------------------------------------- 수식 - 토큰 → 구문 트리 → 계산. 사칙연산·^·&·비교·%, 셀·범위 참조(다른 탭: 이름!A1), 함수
  const ERR = ["#DIV/0!", "#VALUE!", "#REF!", "#NAME?", "#NUM!", "#N/A", "#NULL!", "#SPILL!", "#CALC!"];
  // 오류 칸 뜻 - 칸에 마우스를 올리면 한 줄로(메모가 있으면 메모)
  const FAR_TIP = () => { const s = "한도 밖 칸을 참조 - 가져온 값 표시 중 · 제한 없이 다시 가져오면 풀림"; return window.I18N ? I18N.t(s) : s; };  // 표지 farRef 칸의 풍선말(PG-232 - 격자는 번역 범위 밖이라 직접)
  const ERR_WHY = { "#DIV/0!": "0 으로 나눴습니다", "#VALUE!": "값의 종류가 맞지 않습니다(글을 숫자로 계산하는 등)", "#REF!": "가리키는 칸이 없어졌거나 순환 참조입니다",
    "#NAME?": "모르는 함수나 이름입니다", "#NUM!": "숫자가 계산할 수 있는 범위를 벗어났습니다", "#N/A": "찾는 값이 없습니다", "#NULL!": "두 범위가 겹치지 않습니다",
    "#SPILL!": "넘칠 자리에 다른 값이 있습니다", "#CALC!": "결과가 비었거나 계산할 수 없는 배열입니다" };
  class FErr { constructor(code) { this.code = code; } }
  const isErrStr = (v) => typeof v === "string" && ERR.includes(v);
  const TOK = new RegExp([
    "(\\s+)",                                                                     // 1 공백
    '("(?:[^"]|"")*")',                                                          // 2 글자
    "((?:'(?:[^']|'')+'|[\\p{L}_][\\p{L}\\p{N}_.]*)!)?(\\$?[A-Za-z]{1,3}\\$?\\d+(?::\\$?[A-Za-z]{1,3}\\$?\\d+)?)(?![\\p{L}\\p{N}_(])", // 3 탭 이름! 4 참조·범위
    "([\\p{L}_][\\p{L}\\p{N}_.]*)(?=\\s*\\()",                                   // 5 함수
    "(TRUE|FALSE)(?![\\p{L}\\p{N}_])",                                           // 6 불
    "(\\d+(?:\\.\\d*)?(?:[eE][+-]?\\d+)?|\\.\\d+(?:[eE][+-]?\\d+)?)",           // 7 숫자
    "(<=|>=|<>|[-+*/^&=<>(),%])",                                                // 8 연산자
    "(#N/A|#[A-Z/0]+[!?])",                                                           // 9 오류 값
    "([\\p{L}_][\\p{L}\\p{N}_.]*)",                                              // 10 이름(정의 안 됨 → #NAME?)
  ].join("|"), "uiy");
  function tokenize(src) {
    const out = []; TOK.lastIndex = 0; let i = 0;
    while (i < src.length) {
      TOK.lastIndex = i; const m = TOK.exec(src);
      if (!m) throw new FErr("#NAME?");
      const s = i, e = TOK.lastIndex; i = e;
      if (m[1]) continue;
      if (m[2]) out.push({ t: "str", v: m[2].slice(1, -1).replace(/""/g, '"'), s, e });
      else if (m[4]) out.push({ t: "ref", sheet: m[3] ? m[3].slice(0, -1).replace(/^'|'$/g, "").replace(/''/g, "'") : null, v: m[4], s, e, ss: s + (m[3] ? m[3].length : 0) });
      else if (m[5]) out.push({ t: "fn", v: m[5].toUpperCase(), s, e });
      else if (m[6]) out.push({ t: "bool", v: m[6].toUpperCase() === "TRUE", s, e });
      else if (m[7]) out.push({ t: "num", v: parseFloat(m[7]), s, e });
      else if (m[8]) out.push({ t: "op", v: m[8], s, e });
      else if (m[9]) out.push({ t: "err", v: m[9], s, e });
      else out.push({ t: "name", v: m[10], s, e });
    }
    return out;
  }
  function parseFormula(src) {
    const T = tokenize(src); let p = 0;
    const peek = () => T[p], isOp = (v) => T[p] && T[p].t === "op" && T[p].v === v;
    const eat = (v) => { if (!isOp(v)) throw new FErr("#NAME?"); p++; };
    function cmp() { let a = cat(); while (T[p] && T[p].t === "op" && ["=", "<>", "<", ">", "<=", ">="].includes(T[p].v)) { const op = T[p++].v; a = { k: "bin", op, a, b: cat() }; } return a; }
    function cat() { let a = add(); while (isOp("&")) { p++; a = { k: "bin", op: "&", a, b: add() }; } return a; }
    function add() { let a = mul(); while (isOp("+") || isOp("-")) { const op = T[p++].v; a = { k: "bin", op, a, b: mul() }; } return a; }
    function mul() { let a = pow(); while (isOp("*") || isOp("/")) { const op = T[p++].v; a = { k: "bin", op, a, b: pow() }; } return a; }
    function pow() { let a = unary(); while (isOp("^")) { p++; a = { k: "bin", op: "^", a, b: unary() }; } return a; }
    function unary() { if (isOp("-")) { p++; return { k: "neg", a: unary() }; } if (isOp("+")) { p++; return unary(); } return postfix(); }
    function postfix() { let a = prim(); while (isOp("%")) { p++; a = { k: "pct", a }; } return a; }
    function prim() {
      const t = peek(); if (!t) throw new FErr("#NAME?");
      p++;
      if (t.t === "num") return { k: "lit", v: t.v };
      if (t.t === "str") return { k: "lit", v: t.v };
      if (t.t === "bool") return { k: "lit", v: t.v };
      if (t.t === "err") return { k: "err", v: t.v };
      if (t.t === "name") return { k: "err", v: "#NAME?" };
      if (t.t === "ref") { const g = parseRange(t.v); return t.v.includes(":") ? { k: "range", sheet: t.sheet, g } : { k: "ref", sheet: t.sheet, r: g.r1, c: g.c1 }; }
      if (t.t === "fn") {
        eat("("); const args = [];
        if (!isOp(")")) { for (;;) { args.push(isOp(",") || isOp(")") ? { k: "lit", v: null } : cmp()); if (isOp(",")) { p++; continue; } break; } }
        eat(")"); return { k: "fn", name: t.v, args };
      }
      if (t.t === "op" && t.v === "(") { const a = cmp(); eat(")"); return a; }
      throw new FErr("#NAME?");
    }
    const ast = cmp(); if (p < T.length) throw new FErr("#NAME?");
    return ast;
  }
  const ASTC = new Map();
  function astOf(f) { let a = ASTC.get(f); if (!a) { try { a = parseFormula(f.replace(/^=/, "")); } catch (e) { a = { k: "err", v: e instanceof FErr ? e.code : "#NAME?" }; } ASTC.set(f, a); } return a; }

  const fix = (x) => (typeof x === "number" && !Number.isInteger(x) ? Number(x.toPrecision(15)) : x);
  function toNum(v) {
    if (v instanceof FErr) throw v;
    if (v == null || v === "") return 0;
    if (typeof v === "boolean") return v ? 1 : 0;
    if (typeof v === "number") return v;
    if (isErrStr(v)) throw new FErr(v);
    const n = parseNumberText(String(v)); if (n === null) throw new FErr("#VALUE!"); return n.v;
  }
  const toStr = (v) => { if (v instanceof FErr) throw v; if (v == null) return ""; if (typeof v === "boolean") return v ? "TRUE" : "FALSE"; if (typeof v === "number") return generalNum(v); return String(v); };
  const toBool = (v) => { if (v instanceof FErr) throw v; if (typeof v === "string") { if (/^true$/i.test(v)) return true; if (/^false$/i.test(v)) return false; throw new FErr("#VALUE!"); } return !!toNum(v); };

  const CALC = { memo: null, busy: null };
  function sheetByName(name, from) { if (name == null) return from; return S.deck.sheets.find((s) => s.name.toLowerCase() === name.toLowerCase()) || null; }
  function valueAt(sh, r, c) {
    const k = key(r, c), raw = sh.cells[k];
    if (raw && typeof raw === "object" && raw.f) return evalCell(sh, k);
    const v = raw == null ? null : typeof raw === "object" ? (raw.v === undefined ? null : raw.v) : raw;
    if (isErrStr(v)) return new FErr(v);
    return v;
  }
  function evalCell(sh, k) {
    const id = sh.id + "!" + k;
    if (CALC.memo.has(id)) return CALC.memo.get(id);
    if (CALC.busy.has(id)) return new FErr("#REF!");  // 순환 참조
    CALC.busy.add(id);
    let v;
    try { v = ev(astOf(sh.cells[k].f), sh); if (v && v.range) v = v.vals.length === 1 ? v.vals[0] : new FErr("#VALUE!"); if (v == null) v = 0; v = fix(v); }
    catch (e) { v = e instanceof FErr ? e : new FErr("#VALUE!"); }
    CALC.busy.delete(id); CALC.memo.set(id, v);
    return v;
  }
  function rangeVals(sh, g) { const out = []; for (let r = g.r1; r <= g.r2; r++) for (let c = g.c1; c <= g.c2; c++) out.push(valueAt(sh, r, c)); return out; }
  function ev(n, sh) {
    switch (n.k) {
      case "lit": return n.v;
      case "err": throw new FErr(n.v);
      case "ref": { const s = sheetByName(n.sheet, sh); if (!s) throw new FErr("#REF!"); const v = valueAt(s, n.r, n.c); if (v instanceof FErr) throw v; return v; }
      case "range": { const s = sheetByName(n.sheet, sh); if (!s) throw new FErr("#REF!"); return { range: true, vals: rangeVals(s, n.g) }; }
      case "neg": return -toNum(sc(ev(n.a, sh)));
      case "pct": return toNum(sc(ev(n.a, sh))) / 100;
      case "bin": {
        const a = sc(ev(n.a, sh)), b = sc(ev(n.b, sh));
        switch (n.op) {
          case "+": return toNum(a) + toNum(b);
          case "-": return toNum(a) - toNum(b);
          case "*": return toNum(a) * toNum(b);
          case "/": { const d = toNum(b), x = toNum(a); if (d === 0) throw new FErr("#DIV/0!"); return x / d; }
          case "^": { const r = Math.pow(toNum(a), toNum(b)); if (!isFinite(r)) throw new FErr("#NUM!"); return r; }
          case "&": return toStr(a) + toStr(b);
          default: return compare(a, b, n.op);
        }
      }
      case "fn": return callFn(n, sh);
    }
    throw new FErr("#VALUE!");
  }
  const sc = (v) => { if (v instanceof FErr) throw v; if (v && v.range) { if (v.vals.length !== 1) throw new FErr("#VALUE!"); const x = v.vals[0]; if (x instanceof FErr) throw x; return x; } return v; };
  function compare(a, b, op) {
    if (a instanceof FErr) throw a; if (b instanceof FErr) throw b;
    const rank = (v) => (v == null ? 0 : typeof v === "number" ? 1 : typeof v === "string" ? 2 : 3);
    if (a == null) a = typeof b === "string" ? "" : typeof b === "boolean" ? false : 0;
    if (b == null) b = typeof a === "string" ? "" : typeof a === "boolean" ? false : 0;
    let d;
    if (rank(a) !== rank(b)) d = rank(a) - rank(b);
    else if (typeof a === "string") { const x = a.toLowerCase(), y = b.toLowerCase(); d = x < y ? -1 : x > y ? 1 : 0; }
    else d = (a > b) - (a < b);
    return { "=": d === 0, "<>": d !== 0, "<": d < 0, ">": d > 0, "<=": d <= 0, ">=": d >= 0 }[op];
  }
  /** 집계 함수의 인수 - 참조·범위 안은 숫자만(글·빈 칸 무시, 오류는 그대로), 직접 쓴 값은 숫자로 바꾼다 */
  function nums(args, sh, opt = {}) {
    const out = [];
    for (const a of args) {
      const isRef = a.k === "ref" || a.k === "range";
      const v = ev(a, sh);
      const list = v && v.range ? v.vals : [v];
      for (const x of list) {
        if (x instanceof FErr) { if (opt.count) continue; throw x; }
        if (isRef) { if (typeof x === "number") out.push(x); else if (opt.counta && x != null && x !== "") out.push(x); }
        else if (opt.counta) { if (x != null) out.push(x); }
        else if (opt.count) { if (typeof x === "number" || (typeof x === "string" && parseNumberText(x)) || typeof x === "boolean") out.push(x); }
        else out.push(toNum(x));
      }
    }
    return out;
  }
  function roundX(x, n, how) {
    const f = Math.pow(10, n), y = Number((Math.abs(x) * f).toPrecision(15));
    const z = how === "up" ? Math.ceil(y) : how === "down" ? Math.floor(y) : Math.round(y);
    return Math.sign(x) * z / f;
  }
  function callFn(n, sh) {
    const A = n.args, one = (i) => sc(ev(A[i], sh));
    switch (n.name) {
      case "SUM": return nums(A, sh).reduce((s, x) => s + x, 0);
      case "AVERAGE": { const l = nums(A, sh); if (!l.length) throw new FErr("#DIV/0!"); return l.reduce((s, x) => s + x, 0) / l.length; }
      case "MIN": { const l = nums(A, sh); return l.length ? Math.min(...l) : 0; }
      case "MAX": { const l = nums(A, sh); return l.length ? Math.max(...l) : 0; }
      case "COUNT": return nums(A, sh, { count: true }).length;
      case "COUNTA": return nums(A, sh, { counta: true }).length;
      case "ROUND": case "ROUNDUP": case "ROUNDDOWN": {
        if (!A.length) throw new FErr("#VALUE!");
        return roundX(toNum(one(0)), A[1] ? Math.trunc(toNum(one(1))) : 0, n.name === "ROUNDUP" ? "up" : n.name === "ROUNDDOWN" ? "down" : "");
      }
      case "ABS": return Math.abs(toNum(one(0)));
      case "IF": { if (!A.length) throw new FErr("#VALUE!"); return toBool(one(0)) ? (A[1] ? one(1) : true) : (A[2] ? one(2) : false); }
      case "IFERROR": { try { return one(0); } catch (e) { if (e instanceof FErr) return A[1] ? one(1) : ""; throw e; } }
      case "AND": { const l = A.map((_, i) => toBool(one(i))); return l.every(Boolean); }
      case "OR": { const l = A.map((_, i) => toBool(one(i))); return l.some(Boolean); }
      case "NOT": return !toBool(one(0));
      case "CONCAT": case "CONCATENATE": return A.map((a) => { const v = ev(a, sh); return v && v.range ? v.vals.map(toStr).join("") : toStr(v); }).join("");
    }
    throw new FErr("#NAME?");
  }
  // ---------------------------------------------------------------- 계산 옵션 · 지금 계산(엑셀 수식 → 계산 그룹) - 문서 calc {mode: "manual"|"autoNoTable"}(없으면 자동, 저장 · XLSX calcPr)
  // 자동: 고칠 때마다 모두 다시(휘발성 NOW·RAND 도). 수동: 고친(새로 넣은) 수식만 계산하고 딸린 수식은 저장값 그대로 - 상태 줄 '계산' 표지 · F9 로 모두
  // seen = 마지막 계산 때의 칸 → 수식(그 뒤 수식이 바뀐 칸 = 새로 넣은 칸) · sig = 마지막 '모두 계산' 때의 내용 지문(값·수식 - 같으면 '계산' 표지를 끈다)
  const CALCM = { need: false, seen: new Map(), sig: "" };
  const calcManual = () => !!(S.deck && S.deck.calc && S.deck.calc.mode === "manual");
  function calcSeen() { CALCM.seen = new Map(); for (const sh of S.deck.sheets) for (const [k, raw] of Object.entries(sh.cells)) if (raw && typeof raw === "object" && raw.f) CALCM.seen.set(sh.id + "!" + k, raw.f); }
  function calcSig() {
    const out = [];
    for (const sh of S.deck.sheets) { out.push("\u0002" + sh.id); for (const [k, raw] of Object.entries(sh.cells)) { const o = raw && typeof raw === "object" ? raw : { v: raw }; if (o.sp) continue; out.push(k + "\u0001" + (o.f ? "=" + o.f : JSON.stringify(o.v === undefined ? null : o.v))); } }
    return out.join("\u0003");
  }
  /** 모든 탭의 수식을 다시 계산해 v 에 넣는다 - 바뀐 칸 수(0 = 그대로). scope: 없음 = 계산 옵션대로(수동이면 고친 수식만) · "all" = 모두(F9 · Ctrl+Alt+F9) · "sheet" = 지금 탭만(Shift+F9) */
  function recalc(scope) {
    prepDrop();  // 계산값이 바뀌면 조건부 서식 · 넘침이 달라진다 - 격자 사전 결과를 버린다
    // 계산은 sheetcalc.js(NexaCalc - Python sheet_calc 와 같은 규칙, 엑셀 함수 237개·배열 수식). 모르는 함수(매크로 사용자 함수)는 마지막 엑셀 값을 그대로 둔다
    // - 아래 옛 계산기(16개 함수)는 모르는 함수를 #NAME? 로 덮어 가져온 엑셀의 계산값을 잃었다. NexaCalc 가 없을 때만 쓴다
    if (window.NexaCalc) {
      let keep = null;
      if (scope === "sheet") { const id = sheet().id; keep = (sh) => sh.id !== id; }
      else if (scope !== "all" && calcManual()) keep = (sh, k, raw) => raw.v !== undefined && CALCM.seen.get(sh.id + "!" + k) === raw.f;
      const n = NexaCalc.recalc(S.deck, keep ? { keep } : { retain: true });  // 저장값을 쓰지 않는 계산이면 끝난 계산기를 남긴다(조건부 서식 · 유효성 판정이 참조 칸을 다시 계산하지 않게 - 다음 prepDrop 에서 버린다)
      if (calcManual()) calcSeen();  // 수동 계산이면 이번에 계산(또는 그대로 둔) 수식을 적어 둔다 - 다음 편집에서 바뀐 수식만 계산
      return n;
    }
    CALC.memo = new Map(); CALC.busy = new Set(); let changed = false;
    for (const sh of S.deck.sheets) for (const [k, raw] of Object.entries(sh.cells)) {
      if (!raw || typeof raw !== "object" || !raw.f) continue;
      let v = evalCell(sh, k); v = v instanceof FErr ? v.code : v;
      if (raw.v !== v) { raw.v = v; changed = true; }
    }
    CALC.memo = null; CALC.busy = null;
    return changed;
  }

  // ---------------------------------------------------------------- 수식 안 참조 고쳐 쓰기 - 복사·붙여넣기(상대 이동), 행·열 삽입·삭제
  // 참조 끝점 - 칸 A1 · 열 전체의 끝 A(r = null) · 행 전체의 끝 3(c = null)
  function refParts(s) { const m = /^(\$?)([A-Za-z]{1,3})?(\$?)(\d+)?$/.exec(s); return { ca: !!m[1], c: m[2] ? colIndex(m[2]) : null, ra: !!m[3], r: m[4] ? +m[4] - 1 : null }; }
  const refText = (p) => (p.c != null ? `${p.ca ? "$" : ""}${colName(p.c)}` : "") + (p.r != null ? `${p.ra ? "$" : ""}${p.r + 1}` : "");
  // 참조 고쳐 쓰기용 토큰 - 계산기(sheetcalc.js TOK)와 같은 모양: 칸·범위·열 전체 A:C·행 전체 3:5·넘친 범위 H2#·표 구조적 참조(그대로 둔다)
  const REF_TOK = new RegExp([
    "(\\s+)", '("(?:[^"]|"")*")',
    "((?:'(?:[^']|'')+'|[\\p{L}_][\\p{L}\\p{N}_.]*)!)?(\\$?[A-Za-z]{1,3}\\$?\\d+(?::\\$?[A-Za-z]{1,3}\\$?\\d+)?|\\$?[A-Za-z]{1,3}:\\$?[A-Za-z]{1,3}|\\$?\\d+:\\$?\\d+)(?![\\p{L}\\p{N}_(])",
    "([\\p{L}_][\\p{L}\\p{N}_.]*)(?=\\s*\\()", "(TRUE|FALSE)(?![\\p{L}\\p{N}_])", "(\\d+(?:\\.\\d*)?(?:[eE][+-]?\\d+)?|\\.\\d+(?:[eE][+-]?\\d+)?)",
    "(<=|>=|<>|[-+*/^&=<>(),%])", "(#N/A|#[A-Z/0]+[!?])", "((?:[\\p{L}_][\\p{L}\\p{N}_.]*)?\\[(?:[^\\[\\]]|\\[[^\\[\\]]*\\])*\\])", "([\\p{L}_][\\p{L}\\p{N}_.]*)",
  ].join("|"), "uiy");
  /** fn(끝점들[], 탭 이름|null) → 새 끝점들 또는 null(#REF!) */
  function rewriteFormula(f, fn) {
    const src = f.replace(/^=/, ""); let out = "", last = 0, i = 0;
    while (i < src.length) {
      REF_TOK.lastIndex = i; const m = REF_TOK.exec(src);
      if (!m || REF_TOK.lastIndex === i) return f;  // 읽지 못하는 수식은 그대로
      i = REF_TOK.lastIndex;
      if (!m[4]) continue;
      const sheetName = m[3] ? m[3].slice(0, -1).replace(/^'|'$/g, "").replace(/''/g, "'") : null;
      const at = m.index + (m[3] ? m[3].length : 0), ends = m[4].split(":").map(refParts), nw = fn(ends, sheetName);
      out += src.slice(last, at) + (nw ? nw.map(refText).join(":") : "#REF!"); last = at + m[4].length;
      if (src[i] === "#" && !m[4].includes(":")) i++;  // 넘친 범위 참조 H2# - '#' 는 그대로 뒤에 남는다
    }
    return "=" + out + src.slice(last);
  }
  const shiftFormula = (f, dr, dc) => rewriteFormula(f, (ends) => {
    const n = ends.map((p) => ({ ...p, r: p.r == null || p.ra ? p.r : p.r + dr, c: p.c == null || p.ca ? p.c : p.c + dc }));  // 열 전체·행 전체는 없는 쪽을 두고
    return n.some((p) => (p.r != null && p.r < 0) || (p.c != null && p.c < 0)) ? null : n;
  });
  /** "탭!범위" 글 → { sheet: 탭 이름 | null(접두 없음), ref: 나머지 } | null(못 읽음) - 공용(유효성 목록 원본 · 이름 상자 등).
   *  '…' 로 싼 이름은 양끝 따옴표를 벗기고 '' → ' (안에 ! 가 있어도 됨 'A!B'!A1) · 싸지 않은 이름에는 ' · ! 가 없다 */
  function splitTab(s) {
    const t = String(s == null ? "" : s).trim();
    if (t[0] === "'") { const m = /^'((?:[^']|'')+)'!(.+)$/.exec(t); return m ? { sheet: m[1].replace(/''/g, "'"), ref: m[2] } : null; }
    const m = /^([^'!]+)!(.+)$/.exec(t); return m ? { sheet: m[1], ref: m[2] } : t.includes("!") || t.includes("'") || !t ? null : { sheet: null, ref: t };
  }
  /** 탭 이름 바꾸기 - 문서 deck 안의 '옛 이름!' 참조를 새 이름으로 · 순수(deck 만 고친다).
   *  자리 = 칸 수식(f) · 칸 링크(link #탭!A1) · 그림 · 도형의 개체 링크(drawings[].link #탭!A1 - 0.26.61) · 조건부 서식 수식(type formula 의 value) · 유효성(source · v1 · v2) · 이름 정의(문서 names · 탭 names) · 차트 데이터 범위(range).
   *  새 이름이 글자·숫자·_·. 만이면 그대로, 아니면 '…'(안의 ' 는 '') - 읽지 못하는 수식은 그대로(rewriteFormula 와 같다) */
  function renameRefs(deck, old, nw) {
    const lo = String(old).toLowerCase(), q = /^[\p{L}_][\p{L}\p{N}_.]*$/u.test(nw) ? nw : `'${nw.replace(/'/g, "''")}'`;
    const rf = (f) => {
      const src = f.replace(/^=/, ""); let out = "", last = 0, i = 0;
      while (i < src.length) {
        REF_TOK.lastIndex = i; const m = REF_TOK.exec(src);
        if (!m || REF_TOK.lastIndex === i) return f;
        i = REF_TOK.lastIndex;
        if (!m[4]) continue;
        if (src[i] === "#" && !m[4].includes(":")) i++;
        if (!m[3] || m[3].slice(0, -1).replace(/^'|'$/g, "").replace(/''/g, "'").toLowerCase() !== lo) continue;
        out += src.slice(last, m.index) + q + "!"; last = m.index + m[3].length;
      }
      return "=" + out + src.slice(last);
    };
    const rv = (v) => { if (typeof v !== "string" || !v) return v; const out = rf(v[0] === "=" ? v : "=" + v); return v[0] === "=" ? out : out.slice(1); };
    const rl = (u) => { const p = u[0] === "#" ? splitTab(u.slice(1)) : null; if (!p || p.sheet == null || p.sheet.toLowerCase() !== lo) return u; return "#" + q + "!" + p.ref; };
    const rnames = (o) => { if (o && typeof o === "object") for (const k of Object.keys(o)) o[k] = rv(o[k]); };
    rnames(deck.names);
    for (const s2 of deck.sheets || []) {
      for (const raw of Object.values(s2.cells || {})) {
        if (!raw || typeof raw !== "object") continue;
        if (typeof raw.f === "string" && raw.f) raw.f = rf(raw.f);
        if (typeof raw.link === "string" && raw.link) raw.link = rl(raw.link);
      }
      for (const cd of Array.isArray(s2.conds) ? s2.conds : []) if (cd && typeof cd === "object" && cd.type === "formula") cd.value = rv(cd.value);
      for (const dv of Array.isArray(s2.validations) ? s2.validations : []) if (dv && typeof dv === "object") for (const k of ["source", "v1", "v2"]) if (typeof dv[k] === "string") dv[k] = rv(dv[k]);
      rnames(s2.names);
      for (const d of s2.drawings || []) if (d && d.type === "chart" && typeof d.range === "string" && d.range) d.range = rv(d.range);
      for (const d of s2.drawings || []) if (d && typeof d.link === "string" && d.link) d.link = rl(d.link);  // 그림 · 도형의 개체 링크(#탭!A1 - 0.26.61) - 칸 링크와 같은 규칙(rl)
    }
  }

  // ---------------------------------------------------------------- 표시 형식 - 엑셀 형식 문자열의 흔한 것(#,##0 · 0.0% · 날짜 yyyy-mm-dd · 앞뒤 글)
  function generalNum(v) {
    if (!isFinite(v)) return String(v);
    if (Number.isInteger(v) && Math.abs(v) < 1e15) return String(v);
    const a = Math.abs(v);
    if (a !== 0 && (a < 1e-9 || a >= 1e15)) return v.toExponential(5).replace(/\.?0+e/, "E").replace("E+", "E+");
    return String(Number(v.toPrecision(11)));
  }
  const DAY0 = Date.UTC(1899, 11, 30);
  const serialOf = (y, m, d) => (Date.UTC(y, m - 1, d) - DAY0) / 864e5;
  // 형식 해석은 공용 엔진 nexa-numfmt.js(NexaNumFmt - TEXT 함수 · 파이썬 numfmt.py 와 같은 규칙 · 형식 코드마다 캐시)
  function fmtDate(v, f) { return NexaNumFmt.text(v, f); }
  function fmtNumber(v, fmt) { return NexaNumFmt.text(v, fmt); }
  /** 칸 → { text, color } - color = 형식 색([Red] · [파랑] · [Color5]) | null. 오류 값은 그대로 */
  function fmtShow(raw) {
    const o = raw == null ? {} : typeof raw === "object" ? raw : { v: raw };
    const v = o.v;
    if (v == null) return { text: "", color: null };
    if (isErrStr(v)) return { text: v, color: null };
    try { return NexaNumFmt.format(v, o.fmt); } catch (e) { return { text: typeof v === "number" ? generalNum(v) : String(v), color: null }; }
  }
  function display(raw) { return fmtShow(raw).text; }
  /** 칸 안 일부 글자 서식(runs - 가져온 엑셀 rich text · 페이지 · 슬라이드 글 조각과 같은 키 b i u s c size(pt) font sup sub) → 칸 글 HTML.
   *  쓰는 때 = 수식이 아닌 글 칸이고 보이는 글이 값 그대로 · 조각 글을 이으면 값과 같을 때만(고친 칸 · 형식이 바꾼 글 · 넘침 조각은 예전처럼 한 덩어리). 편집 UI 는 아직 없다(왕복 보존) */
  function runsHtml(o, txt, piece) {
    const runs = o && o.runs;
    if (piece || !Array.isArray(runs) || o.f || typeof o.v !== "string" || txt !== o.v || runs.map((x) => (x && x.t) || "").join("") !== o.v) return esc(txt);
    return runs.map((x) => {
      const st = [x.b ? "font-weight:700" : x.b === false ? "font-weight:400" : "", x.i ? "font-style:italic" : x.i === false ? "font-style:normal" : "",
        x.u || x.s ? `text-decoration:${[x.u ? "underline" : "", x.s ? "line-through" : ""].filter(Boolean).join(" ")}` : x.u === false || x.s === false ? "text-decoration:none" : "",  // false = 칸 글꼴이 켠 것을 이 조각만 끔
        typeof x.c === "string" && /^#[0-9a-fA-F]{6}$/.test(x.c) ? `color:${x.c}` : "", +x.size > 0 ? `font-size:${+x.size}pt` : "", typeof x.font === "string" && x.font && !/[;"'<>{}\\]/.test(x.font) ? `font-family:'${x.font}'` : "",
        x.sup || x.sub ? `vertical-align:${x.sup ? "super" : "sub"};font-size:smaller` : ""].filter(Boolean).join(";");
      return st ? `<span style="${st}">${esc(x.t)}</span>` : esc(x.t);
    }).join("");
  }
  /** 입력 글이 숫자로 읽히면 {v, fmt?}. 1,234 · -3.5 · 15% · 1e3 · 2026-10-28(날짜 일련번호 + yyyy-mm-dd) */
  function parseNumberText(t) {
    const s = t.trim(); if (!s) return null;
    let m = /^([+-]?)((?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d*)?|\.\d+)(?:[eE]([+-]?\d+))?(%?)$/.exec(s);
    if (m) {
      let v = parseFloat(m[2].replace(/,/g, "")) * (m[3] ? Math.pow(10, +m[3]) : 1); if (m[1] === "-") v = -v;
      if (m[4]) return { v: fix(v / 100), fmt: "0%" };
      return { v: fix(v), fmt: m[2].includes(",") ? "#,##0" : undefined };
    }
    m = /^(\d{4})[-./](\d{1,2})[-./](\d{1,2})$/.exec(s);
    if (m && +m[2] >= 1 && +m[2] <= 12 && +m[3] >= 1 && +m[3] <= 31) return { v: serialOf(+m[1], +m[2], +m[3]), fmt: "yyyy-mm-dd" };
    return null;
  }
  /** 셀에 글을 넣는다(서식은 남긴다) */
  function setInput(sh, k, text) {
    const o = { ...cellObj(sh, k) }; delete o.f; delete o.v; delete o.sp; delete o.farRef;  // 넘친 칸(sp)에 쓰면 내 값 - 동적 배열은 #SPILL! 이 된다 · 직접 고치면 한도 밖 참조 표지(PG-232)도 푼다(같은 글을 다시 넣어도)
    if (text === "" || text == null) { /* 값 지움 */ }
    else if (text[0] === "=" && text.length > 1) o.f = text;
    else if (text[0] === "'") o.v = text.slice(1);
    else if (/^(true|false)$/i.test(text.trim())) o.v = /^true$/i.test(text.trim());
    else { const n = parseNumberText(text); if (n) { o.v = n.v; if (n.fmt && !o.fmt) o.fmt = n.fmt; } else o.v = text; }
    if (o.runs && (o.f || o.v !== cellObj(sh, k).v)) delete o.runs;  // 글을 바꾸면 일부 글자 서식(runs)은 버린다(같은 글을 다시 넣으면 그대로)
    putCell(sh, k, o);
  }
  /** 입력칸에 보일 원문 - 수식은 f, 날짜 형식이면 날짜 글 */
  function rawText(sh, k) {
    const o = cellObj(sh, k);
    if (o.f) return o.f;
    if (o.v == null) return "";
    if (typeof o.v === "boolean") return o.v ? "TRUE" : "FALSE";
    if (typeof o.v === "number") { if (o.fmt && /y|d/i.test(o.fmt) && !/[#0]/.test(o.fmt)) return fmtDate(o.v, "yyyy-mm-dd"); if (o.fmt && o.fmt.includes("%")) return generalNum(fix(o.v * 100)) + "%"; return generalNum(o.v); }
    if (typeof o.v === "string" && (o.v[0] === "=" || parseNumberText(o.v) || /^(true|false)$/i.test(o.v))) return "'" + o.v;
    return String(o.v);
  }

  // ---------------------------------------------------------------- 실행 취소·저장
  const deckJson = () => JSON.stringify(S.deck);
  function snapshot() { prepDrop(); HIST.push(); }  // 기록·되돌리기·봉인은 공용(nexa-doc.js 의 history · 세 편집기가 같은 기준)
  // AI 가 처리 중인 범위를 고치기 시작하면 한 번 알린다(잠그지 않음 - 저장은 병합되고 같은 셀은 사람 값이 남는다). 편집기와 같다 - docs/collab.md 2단계
  const aiWarned = new Set();
  function aiBusyWarn() {
    if (!S.deck || !S.reqs) return;
    const sh = sheet(), g = S.sel;
    for (const r of S.reqs) {
      if (r.status !== "working" || reqSlide(r) !== sh.id) continue;
      const q = parseRange(r.range);
      if (q && (q.r2 < g.r1 || q.r1 > g.r2 || q.c2 < g.c1 || q.c1 > g.c2)) continue;  // 고르는 범위와 겹치지 않음
      const k = `${r.id}`;
      if (aiWarned.has(k)) continue;
      aiWarned.add(k);
      toast(`${RQ ? RQ.agentName() : "AI"} 가 ${q ? `${r.range} 범위를` : "이 탭을"} 처리하는 중입니다 - 지금 고치면 AI 의 변경과 합쳐지고, 같은 셀은 내 값이 남습니다`, 5000);
      return;
    }
  }
  function updUndo() { $("#undoBtn").disabled = !S.undo.length; $("#redoBtn").disabled = !S.redo.length; }
  // 남의 변경(다른 창·AI·병합 저장)을 받은 뒤의 실행 취소는 내 편집만 되돌린다 - NexaMerge.seal/undoTarget(nexa-merge.js, 편집기와 같다 - docs/collab.md 1단계)
  const UNDO_SPLIT_CELLS = 20000;  // 모든 탭의 칸 수 합이 이만큼 넘는 큰 시트만 실행 취소 기록을 조각으로 나눠 안 바뀐 조각을 같이 쓴다(0.26.75 - 작은 문서는 전처럼 통짜 문자열)
  const HIST = NexaDoc.history({ state: S, json: () => deckJson(), split: () => NexaDoc.sheetPieces.split(S.deck, UNDO_SPLIT_CELLS), unsplit: (vs) => NexaDoc.sheetPieces.unsplit(vs), max: 150, beforePush: () => aiBusyWarn(), onChange: () => updUndo(), onKept: (n) => toast(`그 뒤 다른 창·AI 가 고친 ${n}곳은 되돌리지 않았습니다(밖의 변경은 변경 탭에서 되돌립니다)`, 4000),
    apply: (deck) => { if (S.deck.calc) deck.calc = S.deck.calc; else delete deck.calc; keepZoom(deck, S.deck); S.deck = deck; S.struct = []; afterChange(); } });  // 탭 배율도 실행 취소에 들지 않는다(엑셀 - 보기 설정)
  /** 실행 취소 · 다시 실행으로 돌아갈 문서(deck)의 탭 배율을 지금 문서(cur)의 같은 id 탭 값으로 - 배율은 실행 취소 기록 밖(지금 없는 탭은 그 판의 값 그대로) */
  function keepZoom(deck, cur) {
    const now = new Map(((cur && cur.sheets) || []).map((t) => [t.id, t]));
    for (const t of (deck && deck.sheets) || []) { const c = now.get(t.id); if (!c) continue; if ("zoom" in c) t.zoom = c.zoom; else delete t.zoom; }
    return deck;
  }  // 구조 작업은 실행 취소와 짝을 맞출 수 없어 비운다(그 저장은 예전처럼 셀 병합만) · 계산 옵션은 실행 취소에 들지 않는다(엑셀과 같다)
  const undo = () => HIST.undo(), redo = () => HIST.redo();
  /** 바꾼 뒤: 다시 계산 · 그리기 · 자동 저장 예약 */
  function afterChange() {
    prepDrop();  // 격자 사전 결과를 버린다(바뀐 문서 - 실행 취소 · 밖의 변경 포함)
    if (S.ti >= S.deck.sheets.length) S.ti = S.deck.sheets.length - 1;
    if (FOPT && !FOPT.busy) fillOptHide();  // 다음 편집(실행 취소 · 밖의 변경 포함) - 자동 채우기 옵션 단추는 사라진다(엑셀과 같다)
    recalc(); S.dirty = true; setStatus("dirty", "저장 대기"); updUndo();
    if (calcManual()) calcMark(calcSig() !== CALCM.sig);  // 수동 계산 - 마지막으로 모두 계산한 뒤 내용이 바뀌었으면 '계산'
    renderAll(); scheduleSave();
    if (window.NexaSheetX) NexaSheetX.onChange();
    if ((S.deck.theme || null) !== TH.name) loadTheme(S.deck.theme).then(() => { renderThemeChip(); renderAll(); });  // 실행 취소로 테마가 바뀌었으면
  }
  /** 고치기 - snapshot → fn → afterChange */
  function mutate(fn) { snapshot(); const r = fn(); afterChange(); return r; }
  /** 상태 줄 '계산' 표지(엑셀 상태 표시줄의 Calculate) - 수동 계산에서 계산할 것이 남았을 때. 누르면 지금 계산 */
  function calcMark(on) {
    CALCM.need = !!on && calcManual();
    const b = $("#calcNeed"); if (b) b.hidden = !CALCM.need;
  }
  /** 지금 계산(F9 · Ctrl+Alt+F9 = "all") · 시트 계산(Shift+F9 = "sheet") - 실행 취소에 넣지 않는다(엑셀과 같다). 바뀐 값은 저장 */
  function calcNow(scope, quiet) {
    if (!S.deck || !window.NexaCalc) return;
    if (S.edit) endEdit(true);
    const n = recalc(scope === "sheet" ? "sheet" : "all");
    if (scope === "sheet") { if (!S.deck.sheets.some((s, i) => i !== S.ti && Object.values(s.cells).some((x) => x && typeof x === "object" && x.f))) { CALCM.sig = calcSig(); calcMark(false); } }  // 다른 탭에 수식이 있으면 '계산' 은 남는다
    else { if (calcManual()) CALCM.sig = calcSig(); calcMark(false); }
    if (n && !PREVIEW) { S.dirty = true; setStatus("dirty", "저장 대기"); scheduleSave(); }
    renderAll(); if (window.NexaSheetX) NexaSheetX.onChange();
    if (!quiet) toast(scope === "sheet" ? `시트 계산 - 이 탭을 다시 계산했습니다(바뀐 칸 ${n}개)` : `지금 계산 - 모든 탭을 다시 계산했습니다(바뀐 칸 ${n}개)`, 1800);
  }
  /** 계산 옵션 - "auto"(기본 · 키 없음) | "manual". 문서에 저장되지만 실행 취소에는 들지 않는다. 자동으로 돌리면 곧바로 모두 계산(엑셀과 같다) */
  function setCalcMode(mode) {
    if (!S.deck) return;
    const cur = calcManual() ? "manual" : "auto"; if (mode === cur) return;
    if (mode === "manual") S.deck.calc = { ...(S.deck.calc || {}), mode: "manual" }; else delete S.deck.calc;
    S.dirty = true; setStatus("dirty", "저장 대기"); scheduleSave();
    if (mode === "manual") { CALCM.sig = calcSig(); calcSeen(); calcMark(false); toast("계산 옵션: 수동 - 고쳐도 딸린 수식은 다시 계산하지 않습니다(F9 지금 계산 · Shift+F9 시트 계산)", 4000); }
    else { calcMark(false); calcNow("all", true); toast("계산 옵션: 자동 - 고칠 때마다 다시 계산합니다", 3000); }
  }
  // 자동 저장 - 상태기계는 공용(nexa-doc.js · 페이지 편집기와 같이 쓴다). 여기는 시트 고유: 보내는 방법(작업 저장·구조 작업·action) · 합친 뒤 계산·그리기
  const SAVER = NexaDoc.saver({
    state: S, api, setStatus, banner, toast, id: () => S.id, json: () => deckJson(), delay: 700, errorMs: 5000, savedBody: true,
    guard: () => { if (!PREVIEW) return false; S.dirty = false; setStatus("saved", "미리 보기 · 저장 안 됨"); return true; },
    send: async (body, force) => {
      // 병합 저장(merge=1) - 그 사이 다른 창·AI 가 저장했어도 서버가 탭·셀 단위로 합친다(같은 셀은 나중 저장인 내 값). 409 는 기준본을 모를 때뿐
      // 행·열 삽입·삭제(동시 편집 3-2) - 기준판 이후의 구조 작업을 함께 보내면 서버가 기준본·지금 파일도 같이 옮긴 뒤 셀을 합친다
      const sentStruct = force ? [] : (S.struct || []).slice();
      const meta = S.saveMeta ? `&action=${encodeURIComponent(S.saveMeta.action)}${S.saveMeta.note ? "&note=" + encodeURIComponent(S.saveMeta.note) : ""}` : ""; S.saveMeta = null;  // 되돌리기 등 - 변경 원장에 action 으로 남는다
      // 작업 저장(동시 편집 3-4 다) - 큰 시트에서 조금 고쳤으면 바뀐 셀만 POST /api/ops 로. 구조 작업·되돌리기(action)·강제 저장과 작업으로 보낼 수 없는 경우는 PUT
      let r = force || meta ? null : await NexaMerge.trySaveOps(api, S.id, S.version, S.savedJson, body, { struct: sentStruct });
      if (!r) r = await api("PUT", `/api/deck/${encodeURIComponent(S.id)}?base=${encodeURIComponent(S.version || "")}${force ? "&force=1" : "&merge=1"}${meta}`, sentStruct.length ? { ...JSON.parse(body), __struct: sentStruct } : JSON.parse(body));
      if (r.ok) S.struct = (S.struct || []).slice(sentStruct.length);  // 저장된 판이 새 기준 - 보낸 구조 작업은 그 안에 들어 있다
      return r;
    },
    beforeMerged: (now) => { HIST.seal(now); },  // 남의 변경은 내 실행 취소에 섞지 않는다
    mergedDeck: (d) => { if (!Array.isArray(d.slides)) d.slides = []; (d.sheets || []).forEach(normSheet); return d; },
    onMerged: (r) => {
      prepDrop();
      if (S.ti >= S.deck.sheets.length) S.ti = Math.max(0, S.deck.sheets.length - 1);
      recalc();  // 합쳐진 셀의 계산값을 다시
      renderAll();
      if (window.NexaSheetX) NexaSheetX.onChange();
      const nt = NexaMerge.notice(r.data.conflicts), n = (r.data.conflicts || []).length;
      const dn = r.viaOps ? NexaMerge.droppedNotice(r.data) : "";
      toast(nt.text + (n ? "\n" + nt.detail : "") + (dn ? "\n" + dn : ""), n || dn ? 7000 : 3500);
    },
    conflictText: (r) => (r.data && r.data.reason === "struct-both"
      ? "저장하려는 사이 다른 창도 행·열을 넣거나 지웠습니다. 양쪽의 행·열 변경은 자동으로 합칠 수 없습니다. 어느 쪽을 남길까요?"
      : "저장하려는 사이 시트 파일이 밖에서(Claude 등) 바뀌었고, 자동으로 합칠 수 없습니다(서버가 다시 시작됨 등). 어느 쪽을 남길까요?"),
  });
  const scheduleSave = SAVER.schedule, save = SAVER.save, stopSave = SAVER.cancel;

  // ---------------------------------------------------------------- 불러오기·외부 변경 감지
  async function loadDeck(keepView) {
    if (PREVIEW) return loadPreview();
    const savedSince = NexaDoc.readMark(S, () => poll(true));
    // 읽기·받을지 판정·실행 취소 정리는 공용 뼈대(nexa-doc.js 의 read · accept - 세 편집기가 같은 기준). 다른 종류면 그 편집기로 옮긴다
    const got = await NexaDoc.read({ base: BASE, id: S.id, keep: keepView, kind: "sheet", toast, setStatus, what: "시트를" });
    if (!got) return false;
    const deck = got.deck;
    if (!Array.isArray(deck.sheets) || !deck.sheets.length) deck.sheets = [{ id: "t01", name: "Sheet1", cells: {} }];
    if (!Array.isArray(deck.slides)) deck.slides = [];
    deck.sheets.forEach(normSheet);
    await loadTheme(deck.theme);
    await setupVba(deck);  // VBA 사용자 함수 - recalc 전에
    // 여기부터 끝까지는 기다림 없이 한 번에 - 아래 검사와 S.deck 을 바꾸는 사이에 기다림이 있으면 그때 들어온 편집이 알림 없이 덮여 사라진다(테마·VBA 를 검사 앞으로 옮긴 이유)
    if (!NexaDoc.accept(S, { keep: keepView, editing: S.edit || S.shapeEd, savedSince, scheduleSave, hist: HIST, dump: deckJson })) return false;  // 다시 읽는 사이 내가 고쳤다 - 읽은 것을 버린다. 내 저장이 서버에서 합친다
    if (!keepView) S.struct = [];
    S.version = got.version;
    // 배율 = 탭마다(탭 zoom % · 없으면 100% - 엑셀). 화면에 맞추기는 renderGrid 첫머리(applyTabZoom) · 옛 편집기 기억(localStorage sheetZoom-<id>)은 더 쓰지 않는다
    if (!keepView) ZT = null;
    S.deck = deck; S.savedJson = deckJson();
    S.dirty = false; S.conflict = false; banner(false);
    if (!keepView) {
      const [tid, ref] = decodeURIComponent(location.hash.slice(1)).split("!");
      S.ti = Math.max(0, deck.sheets.findIndex((s) => s.id === tid));
      const g = parseRange(ref); if (g) selectRange(g, true); else selectRange({ r1: 0, c1: 0, r2: 0, c2: 0 }, true);
    } else if (S.ti >= deck.sheets.length) S.ti = 0;
    document.title = `${deck.title || S.id} - 시트 - nexa-slide`;
    $("#titleText").textContent = deck.title || S.id; $("#title").title = `${deck.title || ""} · id ${S.id}`;
    setStatus("saved", "저장됨"); updUndo(); renderThemeChip();
    // 세션이 값만 넣고 계산값(v)을 비웠으면 여기서 계산해 저장(엑셀 내보내기에 계산값이 들어가게)
    // 수동 계산 문서는 엑셀처럼 열 때 다시 계산하지 않는다 - 계산값이 없는 수식만(읽은 수식을 '계산한 것' 으로 먼저 적어 둔다)
    if (calcManual()) calcSeen();
    if (recalc() && !reqBusy()) { S.dirty = true; setStatus("dirty", "저장 대기"); scheduleSave(); }
    if (!calcManual()) calcMark(false); else if (!keepView) { CALCM.sig = calcSig(); calcMark(false); } else calcMark(calcSig() !== CALCM.sig);  // 다시 읽기(밖의 변경)면 '계산' 을 그 뒤 내용으로 다시 판단
    renderAll();
    return true;
  }
  /** 테마 미리 보기 - 서버가 만든 탭과 테마를 그대로(loadDeck 의 미리 보기 판) */
  async function loadPreview() {
    const q = new URLSearchParams(location.search);
    const r = await api("GET", `/api/sheet-preview?key=${encodeURIComponent(PREVIEW)}&title=${encodeURIComponent(q.get("title") || "")}`);
    if (!r.ok || !r.data || !r.data.deck) { setStatus("error", "미리 보기 실패"); toast("미리 보기를 만들지 못했습니다: " + ((r.data && r.data.error) || r.status), 6000); return false; }
    const deck = r.data.deck;
    deck.sheets.forEach(normSheet);
    TH.name = deck.theme || null; TH.theme = r.data.theme || null;
    S.deck = deck; S.savedJson = deckJson(); S.undo = []; S.redo = []; S.struct = []; S.dirty = false; S.ti = 0; ZT = null;  // 탭 배율은 renderGrid 가 맞춘다
    selectRange({ r1: 0, c1: 0, r2: 0, c2: 0 }, true);
    document.title = `${r.data.label || deck.title} - 시트 테마 미리 보기`;
    $("#titleText").textContent = deck.title; $("#title").title = `시트 테마 ${r.data.label || ""} 미리 보기 - 고쳐 볼 수 있지만 저장되지 않습니다`;
    setStatus("saved", "미리 보기 · 저장 안 됨"); updUndo(); renderThemeChip();
    if (calcManual()) calcSeen();
    recalc(); if (calcManual()) CALCM.sig = calcSig(); calcMark(false); renderAll();
    return true;
  }
  // ---------------------------------------------------------------- VBA(사용자 함수 실행기 vba.js · 코드 창)
  // 모듈 소스 = 문서 macros.modules(가져올 때 넣는다). 없으면(0.25.3 전에 가져온 문서) 서버가 vbaProject.bin 에서 읽어 준다(/api/vba) - 고치기 전에는 문서에 넣지 않는다
  // 계산은 Worker(vbaworker.js - NexaVBA.client): 문서의 코드가 화면을 멈추지 못하게. 처음 보는 부르기는 그 칸의 저장값을 두고, 결과가 오면 vbaReady 가 다시 계산
  const VB = { mods: null, compiled: null, client: null, sel: 0, draft: null };
  async function setupVba(deck) {
    const mc = deck.macros || {};
    let mods = Array.isArray(mc.modules) ? mc.modules : null;
    if (!mods && mc.vba) { try { const r = await api("GET", `/api/vba/${encodeURIComponent(S.id)}`); mods = r.ok ? r.data.modules || [] : []; } catch (e) { mods = []; } }
    VB.mods = mods; compileVba();
    const b = $("#vbaBtn"); if (b) b.hidden = !mc.vba;
  }
  function compileVba() {
    if (!window.NexaVBA || !window.NexaCalc) return;
    if (VB.client) { VB.client.close(); VB.client = null; }
    VB.compiled = VB.mods && VB.mods.length ? NexaVBA.compile(VB.mods) : null;
    if (VB.compiled && window.Worker) VB.client = NexaVBA.client(VB.mods, VB.compiled, { onReady: vbaReady });
    NexaCalc.setVba(VB.client || VB.compiled, NexaVBA);
  }
  function vbaReady() {
    if (!S.deck || (VB.client && VB.client.busy())) return;
    prepDrop();
    if (recalc() && !reqBusy()) { S.dirty = true; setStatus("dirty", "저장 대기"); scheduleSave(); }
    renderAll();
  }
  function vbaOpen() {
    if (!VB.mods) return toast("이 문서에는 VBA 프로젝트가 없습니다(엑셀 매크로 통합 문서 .xlsm 을 가져오면 생긴다)");
    VB.draft = VB.mods.map((m) => ({ ...m })); VB.sel = Math.max(0, VB.draft.findIndex((m) => m.kind === "std"));
    vbaRender(); $("#vbaDlg").classList.add("show"); $("#vbaCode").focus();
  }
  function vbaErrors(list) { const c = NexaVBA.compile(list); return c.errors; }
  function vbaRender() {
    const errs = vbaErrors(VB.draft), risks = NexaVBA.risks(VB.draft), kind = { std: "표준", cls: "클래스", doc: "문서" };
    $("#vbaMods").innerHTML = VB.draft.map((m, i) => { const n = errs.filter((e) => e.module === m.name).length, k = risks.filter((e) => e.module === m.name).length; return `<button data-vm="${i}" class="${i === VB.sel ? "on" : ""}${n ? " err" : ""}${k ? " risk" : ""}" title="${esc(kind[m.kind] || m.kind)} 모듈${k ? ` · 엑셀에서 위험할 수 있는 줄 ${k}개` : ""}">${esc(m.name)}<small>${k ? `<i class="rk">⛨${k}</i>` : ""}${n ? "⚠" + n : esc(kind[m.kind] || "")}</small></button>`; }).join("");
    const m = VB.draft[VB.sel], ta = $("#vbaCode");
    if (m) { if (ta.dataset.i !== String(VB.sel) || ta.value !== m.code) { ta.value = m.code || ""; ta.dataset.i = String(VB.sel); } }
    const fns = m ? [...(m.code || "").matchAll(/^\s*(?:Public\s+|Private\s+)?Function\s+([\p{L}_][\p{L}\p{N}_]*)/gimu)].map((x) => x[1]) : [];
    const mine = errs.filter((e) => m && e.module === m.name), danger = risks.filter((e) => m && e.module === m.name);
    $("#vbaMsgs").innerHTML = danger.map((e) => `<div class="r" data-ln="${e.line}">⛨ ${e.line}행 <code>${esc(e.word)}</code> - ${esc(e.msg)}(엑셀에서 매크로를 켜면 실행된다 · 이 화면은 실행하지 않는다)</div>`).join("")
      + (mine.length ? mine.map((e) => `<div class="e" data-ln="${e.line}">⚠ ${esc(e.line ? e.line + "행" : "")} ${esc(e.name ? e.name + ": " : "")}${esc(e.msg.replace(/^\d+행: /, ""))} - 이 함수는 계산하지 않고 엑셀이 저장한 값을 그대로 둔다</div>`).join("") : "")
      + (m && m.kind === "std" ? `<div>칸에서 부를 수 있는 함수: ${fns.length ? fns.map((f) => `<code>=${esc(f)}(…)</code>`).join(" ") : "없음"}</div>` : m ? "<div>문서·클래스 모듈 - 칸에서 부를 수 없다(이벤트·매크로는 엑셀에서 돈다). 코드는 고쳐서 내보낼 수 있다</div>" : "");
    $("#vbaDel").disabled = !m || m.kind !== "std";
    $("#vbaSub").textContent = `모듈 ${VB.draft.length}개 · 함수 ${VB.compiled ? [...VB.compiled.runtime.procs.values()].filter((p) => p.kind === "FUNCTION").length : 0}개`;
  }
  function vbaApply() {
    const cur = VB.draft[VB.sel]; if (cur) cur.code = $("#vbaCode").value;
    const before = JSON.stringify(VB.mods), after = JSON.stringify(VB.draft);
    if (before === after) { toast("바뀐 코드가 없습니다"); return; }
    VB.mods = VB.draft.map((m) => ({ ...m }));
    mutate(() => {
      S.deck.macros = { ...(S.deck.macros || {}), modules: VB.mods.map((m) => ({ ...m })) }; compileVba();
      // 계산할 수 있게 된 VBA 함수를 쓰는 칸만 저장값을 지우고 다시 계산(못 쓰는 문법 함수 칸은 엑셀 값을 지키게 그대로)
      const fns = VB.compiled ? [...VB.compiled.runtime.procs.values()].filter((p) => p.kind === "FUNCTION" && !p.unsupported && VB.compiled.has(p.name)).map((p) => p.name) : [];
      const re = fns.length ? new RegExp(`(^|[^\\p{L}\\p{N}_.])(${fns.map((f) => f.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")).join("|")})\\s*\\(`, "iu") : null;
      if (re) for (const t of S.deck.sheets) for (const c of Object.values(t.cells)) if (c && typeof c === "object" && c.f && re.test(c.f)) delete c.v;
      recalc();
    });
    const n = VB.compiled ? VB.compiled.errors.length : 0;
    toast(n ? `적용했습니다 - 계산하지 못하는 곳 ${n}개(코드 창 아래)` : "적용하고 다시 계산했습니다", 3500);
    vbaRender();
  }
  async function reloadExternal(msg) {
    const was = { ti: S.deck && sheet().id, idx: S.ti, sel: { ...S.sel }, cur: { ...S.cur }, anchor: { ...S.anchor } };
    if (!(await loadDeck(true))) return;
    // 읽는 사이(큰 시트는 수백 ms) 내가 다른 칸·탭으로 갔으면 그 자리를 지킨다 - 옛 자리로 되돌리면 다음 입력이 옛 칸에 들어간다
    const moved = S.ti !== was.idx || S.cur.r !== was.cur.r || S.cur.c !== was.cur.c;
    if (!moved) { const i = S.deck.sheets.findIndex((s) => s.id === was.ti); S.ti = i >= 0 ? i : 0; S.sel = was.sel; S.cur = was.cur; S.anchor = was.anchor; }
    else if (S.ti >= S.deck.sheets.length) S.ti = 0;
    renderAll(); if (msg && !(AI.at && Date.now() - AI.at < 5000) && !(S.selfChange && Date.now() - S.selfChange < 5000)) toast(msg);  // 방금 AI 변경 알림을 띄웠으면 그것을 덮지 않는다
  }
  // 갱신 - 실시간 연결(nexa-live.js SSE, 동시 편집 2단계)이 살아 있으면 바뀔 때마다 applyVersion 이 바로 불리고, 2초 폴링은 15초 안전망만(편집기와 같다)
  // 판을 보고 "고치는 중이면 저장, 아니면 다시 읽기"는 공용(nexa-doc.js 의 follower · 세 편집기가 같은 기준). 여기는 시트 고유의 일만
  let LIVE = null;
  const FOLLOW = NexaDoc.follower({
    state: S, api, id: () => S.id, ready: () => !!S.deck, live: () => LIVE, onError: () => setStatus("error", "서버 끊김"),
    before: async (v) => {
      if (v.session) renderSession(v.session, v.activity);
      if (ENG) await ENG.check(v);  // 엔진·설정 변경 안내 - 세 화면 같은 띠(NexaShell.engineNotice)
      if (RQ) await RQ.sync(v);  // 요청 파일이 바뀌었으면 다시 읽기(편집기와 같다)
      if (window.NexaSheetSide) NexaSheetSide.onVersion(v);  // 변경 원장이 바뀌었으면 변경 탭·표시 갱신
      if (TABS) TABS.onVersion(v);  // 덱 목록이 바뀌었으면 덱 탭
    },
    editing: () => !!(S.edit || S.shapeEd), save: async () => { stopSave(); await save(); },  // 도형 글 편집 중도 칸 편집 중과 같이 미룬다(다시 그리면 편집 칸이 날아간다)
    reload: () => reloadExternal("밖에서 바뀐 시트를 다시 불러왔습니다"),
  });
  const poll = FOLLOW.poll, applyVersion = FOLLOW.apply;
  /** 함께 보는 사람에게 내 위치 - 탭·고른 범위·셀 입력 중(바뀔 때만 보낸다) */
  function livePresence() { if (LIVE && S.deck) LIVE.where({ tab: sheet().id, range: rangeName(clampRange(S.sel)) }, !!S.edit); }
  // 세션 칩·웹 AI 세션 - wsession.js(NexaSession, 슬라이드 편집기와 같다)
  let SESS = null;
  function renderSession(st, act) { if (SESS) SESS.render(st, act); else S.session = st; }
  /** 세션이 요청을 처리하는 중 - 세션이 시트 파일을 고칠 수 있으므로 화면의 자동 저장(계산값 채우기)을 미룬다 */
  const reqBusy = () => S.reqs.some((q) => q.status === "working") || !!(SESS && SESS.busy());

  // ---------------------------------------------------------------- 테마(docs/sheets.md 5절) - 셀 s(스타일 이름)를 테마 styles 에서 찾아 셀 키 아래에 깔고(셀 키가 이긴다),
  // 색 값이 팔레트 이름이면 #RRGGBB 로 바꾼다. 내보내기(export_xlsx.py)와 같은 규칙
  const TH = { name: null, theme: null, brandLogo: null };
  const theme = () => TH.theme;
  async function loadTheme(name) {
    if ((name || null) === TH.name) return;
    TH.name = name || null; TH.theme = null;
    if (!name) return;
    const r = await api("GET", `/api/sheet-themes/${encodeURIComponent(name)}`);
    if (r.ok && r.data && typeof r.data === "object" && !Array.isArray(r.data)) TH.theme = r.data;
    else toast(`시트 테마 "${name}" 를 읽지 못했습니다 - 테마 없이 보입니다`, 5000);
  }
  const styleOf = (s) => (s && theme() && theme().styles && theme().styles[s]) || null;
  const palColor = (c) => { if (typeof c !== "string") return c; const p = theme() && theme().palette; return p && p[c] ? p[c] : c; };
  /** 색 창의 테마 색 묶음(어댑터) - 시트 테마 팔레트의 색을 #hex 로(셀 · 도형에는 색 값이 적힌다 - 테마 이름은 남지 않는다). 테마가 없으면 묶음 없음 */
  function colorGroups() {
    const p = theme() && theme().palette; if (!p || typeof p !== "object") return {};
    const hs = [...new Set(Object.values(p).filter((v) => typeof v === "string" && /^#[0-9a-f]{6}$/i.test(v)).map((v) => v.toLowerCase()))];
    return hs.length ? { "테마 색": hs } : {};
  }
  const LINE_DEF = "#BFBFBF";  // 팔레트에 line 이 없을 때 테두리 색
  function bdColor(v) { if (v === true) v = "line"; if (typeof v !== "string" || !v) return null; const c = palColor(v); return /^#[0-9a-f]{3,8}$/i.test(c) ? c : LINE_DEF; }
  /** 테두리 값 → {t, r, b, l: {c(풀린 색), w(pt), dash?}}. "line"·"#hex" = 네 변 가는 실선(0.75pt), {t,r,b,l} = 변마다(없는 변은 선 없음 · 변 = 색 | {c, w, dash}) - sheetborder.js */
  function bdSides(bd) {
    const o = SB.sides(bd, bdColor);
    if (bd && typeof bd === "object") for (const s of ["t", "r", "b", "l"]) if (o[s] && bd[s] && bd[s].dbl) o[s].dbl = true;  // 이중선(가져온 double) - 그리기만 두 줄(edgeCss)
    return o;
  }
  /** 칸(td)의 테두리 CSS - b · r = 그 칸 아래·오른쪽 자리에 그릴 변 · t · l = 1행 위 · A열 왼쪽(td 에 border 가 없는 자리) · 변 = {c, w(pt), dash?} | null.
   *  격자 폭은 1px 고정(칸 폭 계산 · 선택 상자 · 틀 고정이 이 전제에 기댄다 - border-width 를 바꾸지 않는다):
   *  1px = border 색(+ 대시 · 점선은 border-style) · 굵은 실선 = border 1px + 나머지를 안쪽 그림자(inset) ·
   *  굵은 대시 · 점선 = border 를 투명으로 두고 border 자리부터 안쪽으로 배경 그림 띠(repeating-linear-gradient - 칸 채움 background-color 와 함께 쓰게 background-image 로만) */
  function edgeCss(b, r, t, l) {
    const out = [], shd = [], img = [];
    const one = (x, edge, own) => {
      if (!x) return;
      const n = SB.px(x.w), sty = x.dash === "dot" ? "dotted" : "dashed";
      if (x.dbl) {  // 이중선 - 선 1px · 틈 1px · 선 1px 띠(배경 그림 - 대시 띠와 같은 자리)
        const hz = edge === "top" || edge === "bottom";
        if (own) out.push(`border-${edge}-color:transparent`);
        img.push({ img: `linear-gradient(${hz ? 180 : 90}deg,${x.c} 0 1px,transparent 1px 2px,${x.c} 2px 3px)`, size: hz ? "100% 3px" : "3px 100%", pos: edge === "bottom" ? "left bottom" : edge === "right" ? "right top" : "left top" });
        return;
      }
      if (x.dash && n >= 2) { if (own) out.push(`border-${edge}-color:transparent`); img.push(SB.strip(edge, n, x.c, x.dash)); return; }
      if (!own) { if (x.dash) img.push(SB.strip(edge, n, x.c, x.dash)); else shd.push(edge === "top" ? `inset 0 ${n}px 0 ${x.c}` : `inset ${n}px 0 0 ${x.c}`); return; }
      out.push(`border-${edge}-color:${x.c}`); if (x.dash) out.push(`border-${edge}-style:${sty}`);
      if (n >= 2) shd.push(edge === "bottom" ? `inset 0 -${n - 1}px 0 ${x.c}` : `inset -${n - 1}px 0 0 ${x.c}`);
    };
    one(b, "bottom", true); one(r, "right", true); one(t, "top", false); one(l, "left", false);
    if (shd.length) out.push(`box-shadow:${shd.join(",")}`);
    if (img.length) out.push(`background-image:${img.map((s) => s.img).join(",")}`, `background-size:${img.map((s) => s.size).join(",")}`, `background-position:${img.map((s) => s.pos).join(",")}`, "background-repeat:no-repeat", "background-origin:border-box");
    return out;
  }
  /** 화면에 그릴 셀 - 스타일(s) 위에 셀 키, 글자색·배경의 팔레트 이름 → 색 */
  function effCell(raw) {
    const o = raw == null ? {} : typeof raw === "object" ? raw : { v: raw };
    const st = styleOf(o.s), e = st ? { ...st, ...o } : { ...o };
    if (e.color) e.color = palColor(e.color);
    if (e.fill) e.fill = palColor(e.fill);
    return e;
  }
  function renderThemeChip() {
    const c = $("#themeChip"); if (!c) return;
    c.textContent = TH.name ? `테마 ${(theme() && theme().label) || TH.name}` : "테마 없음";
    c.title = TH.name ? `시트 테마 ${TH.name}${theme() ? "" : " (읽지 못함)"} - 눌러서 바꾸기` : "시트 테마 고르기 - 셀 스타일·색·글꼴·페이지 틀";
  }
  async function themeMenu(btn) {
    const r = await api("GET", "/api/sheet-themes"), list = r.ok && Array.isArray(r.data) ? r.data : [];
    openMenu(btn, [{ h: "시트 테마 - 셀 스타일(s)·색·글꼴" }, { label: "테마 없음", on: !TH.name, act: () => setTheme(null) },
      ...list.map((t) => ({ label: `${t.label || t.name}${t.source === "workspace" ? " · 작업 공간" : ""}`, on: t.name === TH.name, act: () => setTheme(t.name) })),
      ...(list.length ? [] : [{ label: "(테마 목록을 읽지 못했습니다)", disabled: true }])]);
  }
  async function setTheme(name) {
    if (S.edit) endEdit(true);
    if ((name || null) === TH.name) return;
    snapshot(); await loadTheme(name);
    if (name) S.deck.theme = name; else delete S.deck.theme;
    renderThemeChip(); afterChange();
  }

  // ---------------------------------------------------------------- 글꼴(슬라이드와 같은 글꼴 세트 - docs/fonts.md) - 작업 공간 fonts/ 웹 글꼴(../api/fontcss)·세트(tokens.json fontPresets)
  // 문서 기본 글꼴 = 문서 fontPreset 세트의 본문 > 테마 font > 작업 공간 세트 본문. 엑셀에서 가져온 문서의 font.name(통합 문서 '표준' 글꼴)은 쓰지 않는다 -
  // 칸들은 대개 다른 글꼴(맑은 고딕)을 따로 지정하고 0.25.18 전에 가져온 문서에는 칸 글꼴이 없어, 표준 글꼴(굴림체 등)로 그리면 엑셀과 달라진다.
  // 셀 font = 역할(body·heading·mono - 그 세트의 글꼴) 또는 글꼴 이름. 내보내기(export_xlsx.py font_name)와 같은 규칙
  const FT = { tokens: null, catalog: [] };
  async function loadFonts() {
    try { FT.tokens = await (await fetch("tokens.json", { cache: "no-store" })).json(); } catch (e) { FT.tokens = null; }
    try { FT.catalog = ((await (await fetch("font_catalog.json", { cache: "no-store" })).json()).fonts || []).map((f) => f.name); } catch (e) { FT.catalog = []; }
  }
  /** 세트 이름 → 역할별 글꼴(render.js presetFonts 와 같다: 빠진 body·mono 는 지금 값, 덮어쓰기는 뒤에, heading 은 body) */
  function presetFonts(name) {
    const T = FT.tokens, p = name && T && T.fontPresets && T.fontPresets[name]; if (!p) return null;
    const f = JSON.parse(JSON.stringify(p));
    for (const k of ["body", "mono"]) if (!f[k]) f[k] = T.fonts[k];
    for (const [k, v] of Object.entries(T.fontOverrides || {})) f[k] = { ...(f[k] || {}), ...v };
    if (!f.heading) f.heading = f.body;
    return f;
  }
  const fontSet = () => (S.deck && S.deck.fontPreset && presetFonts(S.deck.fontPreset)) || (FT.tokens && FT.tokens.fonts) || null;
  const famOf = (name) => `'${String(name).replace(/["']/g, "")}', var(--font)`;
  /** 문서 기본 글꼴(CSS) - 빈 글이면 화면 기본(--font) */
  function baseFamily() {
    const pf = S.deck && S.deck.fontPreset && presetFonts(S.deck.fontPreset), T = theme();
    if (pf && pf.body) return String(pf.body.css).replace(/"/g, "'");
    if (T && T.font) return famOf(T.font);
    const fs = FT.tokens && FT.tokens.fonts; return fs && fs.body ? String(fs.body.css).replace(/"/g, "'") : "";
  }
  const FONT_ROLES = { body: "본문 글꼴", heading: "제목 글꼴", mono: "고정폭 글꼴" };
  /** 셀 글꼴(CSS) - 역할은 지금 세트의 글꼴, 이름은 그 글꼴(없으면 문서 기본으로) */
  function cellFamily(o) {
    if (!o || !o.font) return "";
    const fs = fontSet();
    if (FONT_ROLES[o.font]) return fs && (fs[o.font] || fs.body) ? String((fs[o.font] || fs.body).css).replace(/"/g, "'") : "";
    return `'${String(o.font).replace(/["']/g, "")}', ${baseFamily() || "var(--font)"}`;
  }
  /** 글꼴 고르기 목록 - 역할 · 세트에 든 글꼴 · 무료/시스템 글꼴 목록(font_catalog.json) */
  function fillFontSel(cur) {
    const base = fontSet() && fontSet().body ? fontSet().body.ea || fontSet().body.latin : "";
    // 목록은 공용(NexaFormat.fontHtml - 슬라이드 · 페이지와 같은 역할 · 순서): 기본(문서 기본) · 역할(본문 · 제목 · 고정폭) · 세트에 든 글꼴 · 글꼴 목록 파일
    $("#fontSel").innerHTML = NexaFormat.fontHtml({ inner: true, first: `기본${base ? ` (${base})` : ""}`, names: NexaFormat.fontNames(FT.tokens, FT.catalog, cur, NexaFormat.FONT_ROLES), base: "var(--font)" });
    $("#fontSel").value = cur || "";
  }
  function renderFontChip() {
    const c = $("#fontChip"); if (!c || !S.deck) return;
    const fs = fontSet(), nm = fs && fs.body ? fs.body.ea || fs.body.latin : "";
    c.textContent = `글꼴 ${S.deck.fontPreset ? S.deck.fontPreset : "기본"}${nm ? ` · ${nm}` : ""}`;
    c.title = S.deck.fontPreset ? `문서 글꼴 세트 ${S.deck.fontPreset} - 눌러서 바꾸기` : "작업 공간 글꼴 세트를 따른다(테마·엑셀 글꼴이 있으면 그것) - 눌러서 문서 글꼴 세트 고르기";
  }
  /** 문서 글꼴 세트 고르기 - 슬라이드의 덱 글꼴 세트와 같다(덱 JSON fontPreset). 작업 공간 세트 정의·글꼴 파일은 편집기 글꼴 창에서 */
  async function fontMenu(btn) {
    const r = await api("GET", "/api/fonts"), info = r.ok && r.data && r.data.presets ? r.data : null;
    const ps = info ? info.presets : Object.keys((FT.tokens && FT.tokens.fontPresets) || {}).map((n) => ({ name: n, source: "template", label: "" }));
    const set = (name) => { if ((name || null) === (S.deck.fontPreset || null)) return; mutate(() => { if (name) S.deck.fontPreset = name; else delete S.deck.fontPreset; }); renderFontChip(); };
    const item = (p) => ({ label: `${p.name}${p.label ? ` - ${p.label}` : ""}`, on: S.deck.fontPreset === p.name, act: () => set(p.name) });
    openMenu(btn, [{ h: "문서 글꼴 세트 - 슬라이드와 같은 세트" }, { label: `작업 공간 기본${info && info.current ? ` (${info.current})` : ""}`, on: !S.deck.fontPreset, act: () => set(null) },
      ...(ps.some((p) => p.source === "template") ? [{ h: "템플릿 기본" }, ...ps.filter((p) => p.source === "template").map(item)] : []),
      ...(ps.some((p) => p.source === "workspace") ? [{ h: "작업 공간 지정" }, ...ps.filter((p) => p.source === "workspace").map(item)] : []),
      "-", { label: "글꼴 받기·설치 안내 ↗", act: () => window.open(`${BASE}/studio/fonts.html`, "_blank") },
      { label: "작업 공간 글꼴 세트 고치기 ↗ (편집기 글꼴 창)", act: () => window.open(`${BASE}/studio/index.html`, "_blank") }]);
  }
  const defSize = () => (theme() && +theme().size) || 11;
  /** 눈금선 - 탭 grid 가 있으면 그것, 없으면 테마 grid(기본 보임) */
  const gridOn = (sh) => (sh.grid !== undefined ? sh.grid !== false : !(theme() && theme().grid === false));
  /** 그림 주소 - "@brand/logo" = 작업 공간 brand 로고, "assets/…" = 작업 공간, 그 밖의 상대 경로 = 테마 폴더(base) */
  function assetUrl(src) {
    const pre = (u) => (u && u[0] === "/" ? BASE + u : u || "");
    if (!src) return "";
    if (src === "@brand/logo") return pre((theme() && theme().brandLogo) || TH.brandLogo);
    if (/^(https?:|data:)/.test(src)) return src;
    if (src[0] === "/") return BASE + src;
    if (src.startsWith("assets/")) return BASE + "/" + src;
    const b = theme() && theme().base; return b ? pre(b) + src : BASE + "/" + src;
  }
  /** 문서 정보 - 테마 페이지의 {{자리}} 를 채우는 값(문서 vars > 테마 vars, title·date 는 문서 제목·오늘) */
  function docVars() {
    const d = new Date(), today = `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
    return { ...((theme() && theme().vars) || {}), ...(S.deck.vars || {}), title: (S.deck.vars && S.deck.vars.title) || S.deck.title || "", date: (S.deck.vars && S.deck.vars.date) || today };
  }
  function fillVars(x, vars) {
    if (typeof x === "string") return x.replace(/\{\{\s*([\w.-]+)\s*\}\}/g, (m, k) => (vars[k] != null ? String(vars[k]) : m));
    if (Array.isArray(x)) return x.map((y) => fillVars(y, vars));
    if (x && typeof x === "object") { const o = {}; for (const [k, v] of Object.entries(x)) o[k] = fillVars(v, vars); return o; }
    return x;
  }

  // ---------------------------------------------------------------- 그리기
  const G = { colX: [], rowY: [], rows: 0, cols: 0 };
  function renderAll() { renderFontChip(); renderGrid(); renderTabs(); renderSel(); renderReqs(); if (window.NexaSheetSide) NexaSheetSide.onRender(); if (CMT) CMT.refresh(); }
  const LINK_COLOR = "#0563C1";
  function cellStyle(o, isNum) {
    const st = [];
    if (o.fill) st.push(`background:${o.fill}`);
    const cv = [];
    if (o.link && !o.color && !o.u) o = { ...o, color: LINK_COLOR, u: true };  // 칸 링크 - 글자색 · 밑줄을 따로 주지 않았으면 엑셀 하이퍼링크 모양(파랑 밑줄 - export_xlsx 와 같다)
    if (o.color) cv.push(`color:${o.color}`);
    if (o.b) cv.push("font-weight:700");
    if (o.i) cv.push("font-style:italic");
    if (o.u || o.strike) cv.push(`text-decoration:${[o.u ? "underline" : "", o.strike ? "line-through" : ""].filter(Boolean).join(" ")}`);
    if (o.u === "double" || o.u === "doubleAccounting") cv.push("text-decoration-style:double");  // 이중 밑줄
    const fx = fillFx(o);  // 채움 무늬 · 그라데이션 · 대각선 - 바탕 색은 칸(td), 그림은 글 상자(.cv) 배경(칸 테두리 띠와 겹치지 않게)
    if (fx.bg && !o.fill) st.push(`background:${fx.bg}`);
    if (fx.img) cv.push(`background-image:${fx.img}`);
    if (o.size) cv.push(`font-size:${+o.size}pt`);
    if (o.font) { const ff = cellFamily(o); if (ff) cv.push(`font-family:${ff}`); }
    const al = o.align || (isNum === "num" ? "right" : isNum === "mid" ? "center" : "left"), jt = al === "justify" || al === "distributed";
    cv.push(`justify-content:${al === "right" ? "flex-end" : al === "center" ? "center" : "flex-start"}`, `text-align:${jt ? "justify" : al === "fill" ? "left" : al}`);
    if (al === "distributed") cv.push("text-align-last:justify");  // 균등 분할 - 마지막 줄까지 양쪽에 맞춘다
    cv.push(`align-items:${o.valign === "top" ? "flex-start" : o.valign === "middle" || o.valign === "distributed" || o.valign === "justify" ? "center" : "flex-end"}`);
    const ind = Math.max(0, Math.min(15, +o.indent || 0));  // 들여쓰기 - 엑셀 한 단계 ≈ 9px(오른쪽 정렬은 오른쪽에서)
    if (ind) cv.push(`padding-${al === "right" ? "right" : "left"}:${4 + ind * 9}px`);
    const sp = [];  // 글 조각(span) - 회전 · 세로 쌓기 · 양쪽 맞춤 폭
    if (o.vert) sp.push("writing-mode:vertical-rl", "text-orientation:upright", "white-space:pre");
    else if (+o.rot) sp.push(`transform:rotate(${-Math.max(-90, Math.min(90, +o.rot))}deg)`, "transform-origin:center", "display:inline-block", "overflow:visible");
    if (jt) sp.push("width:100%");
    if (o.va === "super" || o.va === "sub") sp.push("font-size:.7em", "position:relative", `top:${o.va === "super" ? "-.45em" : ".2em"}`);  // 위 · 아래 첨자
    return [st.join(";"), cv.join(";"), sp.join(";")];
  }
  const HEXC = (v, d) => (/^#[0-9a-f]{6}/i.test(v || "") ? String(v).slice(0, 7) : d);
  const mixHex = (a, b, t) => "#" + [1, 3, 5].map((i) => Math.round(parseInt(a.slice(i, i + 2), 16) * (1 - t) + parseInt(b.slice(i, i + 2), 16) * t).toString(16).padStart(2, "0")).join("").toUpperCase();
  const PAT_MIX = { gray0625: 0.0625, gray125: 0.125, lightGray: 0.25, mediumGray: 0.5, darkGray: 0.75 };
  /** 셀 키 pat(채움 무늬) · grad(그라데이션) · diag(대각선) → {bg 칸 바탕 색, img 글 상자 배경 그림} - 회색 무늬는 섞은 단색(대표 색) · 줄 무늬는 반복 그림 */
  function fillFx(o) {
    const imgs = []; let bg = "";
    if (o.pat && typeof o.pat === "object" && o.pat.t) {
      const fg = HEXC(o.pat.fg, "#000000"), b0 = HEXC(o.pat.bg, "#FFFFFF");
      if (PAT_MIX[o.pat.t]) bg = mixHex(b0, fg, PAT_MIX[o.pat.t]);
      else {
        bg = b0; const w = /^dark/.test(o.pat.t) ? 2 : 1, line = (deg) => `repeating-linear-gradient(${deg}deg,${fg} 0 ${w}px,transparent ${w}px 4px)`;
        imgs.push(...({ Horizontal: [line(0)], Vertical: [line(90)], Down: [line(45)], Up: [line(135)], Grid: [line(0), line(90)], Trellis: [line(45), line(135)] }[o.pat.t.replace(/^(dark|light)/, "")] || []));
      }
    }
    if (o.grad && typeof o.grad === "object" && Array.isArray(o.grad.stops) && o.grad.stops.length >= 2) {
      const stops = o.grad.stops.map((s) => `${HEXC(s[1], "#FFFFFF")} ${Math.round((+s[0] || 0) * 1000) / 10}%`).join(",");
      const p = o.grad.path;
      imgs.unshift(p ? `radial-gradient(circle at ${Math.round((+p.l || 0) * 100)}% ${Math.round((+p.t || 0) * 100)}%,${stops})` : `linear-gradient(${(+o.grad.deg || 0) + 90}deg,${stops})`);  // 엑셀 0° = 왼쪽 → 오른쪽(CSS 90deg)
      bg = bg || HEXC(o.grad.stops[0][1], "");
    }
    const d = o.diag;
    if (d && typeof d === "object" && (d.up || d.down)) {
      const c = HEXC(d.c, "#000000"), h = Math.max(0.5, (SB.px(d.w) || 1) / 2), ln = (to) => `linear-gradient(to ${to},transparent calc(50% - ${h}px),${c} calc(50% - ${h}px) calc(50% + ${h}px),transparent calc(50% + ${h}px))`;
      if (d.up) imgs.unshift(ln("top right"));
      if (d.down) imgs.unshift(ln("bottom right"));
    }
    return { bg, img: imgs.join(",") };
  }
  /** 칸 정렬 확장 - 넘치지 않는 칸(채우기 · 양쪽 · 균등 · 회전 · 세로 쌓기 · 셀에 맞춤) */
  const noSpill = (o) => o.wrap || o.shrink || o.vert || +o.rot || o.align === "fill" || o.align === "justify" || o.align === "distributed";
  // 가상 스크롤 - 행이 VIRT 개를 넘으면 보이는 행 ± VBUF 만 그린다(5,000행에서 고칠 때마다 13만 칸을 다시 그리던 것). 범위에 걸친 병합은 끝까지 넓힌다
  const VIRT = 300, VBUF = 40;
  // 확대·축소(엑셀 아래 확대 막대 · Ctrl+휠) - #gridIn 에 CSS zoom. 격자 좌표(G.colX·rowY·offsetLeft)는 확대 전 px, 스크롤·마우스 이동은 화면 px 라 Z 로 나눈다
  let Z = 1;
  const sx = () => $("#gridWrap").scrollLeft / Z, sy = () => $("#gridWrap").scrollTop / Z;
  // 배율은 탭마다(엑셀 sheetView zoomScale) - 탭 zoom(% 정수 · 10~400 · 100% 는 필드 없음). 보기 설정이라 문서에 저장하되 실행 취소에는 넣지 않는다(HIST apply 가 지금 값을 지킨다) ·
  // 변경 원장(deckdiff TAB_EXTRA)에도 잡히지 않는다. 미리 보기(PREVIEW - 문서를 못 고치는 화면)는 탭 값을 처음 값으로만 쓰고 바꾼 값은 그 화면에서만
  let ZT = null;  // 지금 Z 를 맞춘 탭 { id, z } - 탭이 바뀌었거나 그 탭의 zoom 이 밖에서(다른 창 · 다시 읽기) 바뀌었을 때만 다시 맞춘다(renderGrid 첫머리)
  /** 탭의 화면 배율(1 = 100%) - zoom 이 10~400 의 수가 아니면 100% */
  function tabZoom(sh) { const p = +(sh && sh.zoom); return isFinite(p) && p >= 10 && p <= 400 ? Math.round(p) / 100 : 1; }
  /** 탭에 배율을 적는다 - % 정수 · 100% 는 필드를 지운다 → 바뀌었으면 true */
  function zoomPut(sh, z) {
    const p = Math.round(z * 100);
    if (p === 100) { if (!("zoom" in sh)) return false; delete sh.zoom; return true; }
    if (sh.zoom === p) return false;
    sh.zoom = p; return true;
  }
  /** 고른 범위(머리글 포함 w × h px - 확대 전)가 보이는 자리(vw × vh 화면 px)에 들어가는 배율 - 10~400% · 1% 단위 내림(엑셀 '선택 영역에 맞춤') */
  function zoomFit(w, h, vw, vh) {
    if (!(w > 0) || !(h > 0) || !(vw > 0) || !(vh > 0)) return 1;
    return Math.max(0.1, Math.min(4, Math.floor(Math.min(vw / w, vh / h) * 100) / 100));
  }
  /** 지금 탭의 배율을 화면에 - 탭이 바뀌었거나 그 탭의 zoom 이 바뀌었을 때만(renderGrid 첫머리 · 다시 그리기는 부르는 쪽이). 배율이 바뀌면 true */
  function applyTabZoom(sh) {
    const z = tabZoom(sh);
    if (ZT && ZT.id === sh.id && ZT.z === z) return false;
    ZT = { id: sh.id, z };
    if (z === Z) return false;
    Z = z; $("#gridIn").style.zoom = z === 1 ? "" : String(z); renderZoom();
    return true;
  }
  function setZoom(z, keepAt) {
    z = Math.round(Math.max(0.1, Math.min(4, z)) * 100) / 100; if (z === Z) return;  // 10~400%(엑셀 · XLSX zoomScale 과 같은 범위)
    const W = $("#gridWrap"), cx = keepAt ? keepAt[0] : W.clientWidth / 2, cy = keepAt ? keepAt[1] : W.clientHeight / 2;
    const gx = (W.scrollLeft + cx) / Z, gy = (W.scrollTop + cy) / Z;  // 이 격자 점을 같은 자리에
    Z = z; $("#gridIn").style.zoom = String(z); prepDrop();
    W.scrollLeft = gx * Z - cx; W.scrollTop = gy * Z - cy;
    renderZoom();
    const sh = sheet();
    if (!PREVIEW) { if (zoomPut(sh, z)) { S.dirty = true; setStatus("dirty", "저장 대기"); scheduleSave(); } ZT = { id: sh.id, z: tabZoom(sh) }; }  // 지금 탭에 저장(실행 취소 없이 · 자동 저장 debounce)
    else ZT = { id: sh.id, z: tabZoom(sh) };  // 미리 보기 - 탭 값은 그대로 · 이 화면에서만 바뀐 배율(탭 값이 밖에서 바뀌기 전까지 유지)
    if (G.rows > VIRT || sh.freeze) renderGrid(); else { measureGrid(); renderMarks(); renderDrawings(); }  // 틀 고정은 확대에 따라 풀리거나 다시 걸린다(effFz) · 확대가 바뀌면 칸의 실제 크기가 달라진다
    renderSel();
  }
  /** '선택 영역에 맞춤' - 고른 범위(머리글 포함)가 보이는 자리에 들어가게 · 범위 왼쪽 위로 스크롤 */
  function zoomToSel() {
    const W = $("#gridWrap"), g = clampRange(S.sel), R = rectOf(g);
    setZoom(zoomFit(R.w + HW, R.h + HH, W.clientWidth, W.clientHeight));
    W.scrollLeft = Math.max(0, (G.colX[g.c1] - HW) * Z); W.scrollTop = Math.max(0, (G.rowY[g.r1] - HH) * Z);
  }
  /** 배율 고르기(오른쪽 아래 배율 표시 - 엑셀 '확대/축소' 창의 항목) */
  function zoomMenu(at) {
    const now = Math.round(Z * 100);
    openMenu(at, [...[400, 200, 150, 125, 100, 90, 75, 50, 25].map((n) => ({ label: n + "%", on: now === n, act: () => setZoom(n / 100) })), "-",
      { label: "선택 영역에 맞춤", act: () => zoomToSel() },
      { label: "사용자 지정…", act: async () => { const v = await NexaDialog.prompt("확대/축소 비율(%) - 10~400", String(now), { title: "확대/축소" }); const p = Math.round(+String(v == null ? "" : v).replace(/%/g, "").trim()); if (v == null) return; if (!(p >= 10 && p <= 400)) { toast("10 ~ 400 사이의 수를 적으세요"); return; } setZoom(p / 100); } }]);
  }
  function renderZoom() { const b = $("#zoomPct"); if (b) b.textContent = Math.round(Z * 100) + "%"; }
  function rowAt(y) { let lo = 0, hi = G.rows - 1; while (lo < hi) { const m = (lo + hi + 1) >> 1; if (G.rowY[m] <= y) lo = m; else hi = m - 1; } return lo; }
  function rowWindow(sh, rows, fz, ms) {
    if (rows <= VIRT) return [0, rows - 1];
    const W = $("#gridWrap"), top = W ? W.scrollTop / Z : 0, hgt = ((W && W.clientHeight) || 800) / Z;
    let r0 = Math.max(fz.r, rowAt(top) - VBUF), r1 = Math.min(rows - 1, rowAt(top + hgt) + VBUF);
    for (let changed = true; changed;) {
      changed = false;
      for (const m of ms) { if (m.r1 < r0 && m.r2 >= r0 && m.r1 >= fz.r) { r0 = m.r1; changed = true; } if (m.r1 <= r1 && m.r2 > r1) { r1 = m.r2; changed = true; } }
    }
    return [r0, r1];
  }
  let vRaf = 0, vTim = 0;
  function onGridScroll() {  // 그린 범위 끝에 가까워지면 다시 그린다
    // 틀 고정 - 겹층 표지(선택 상자 · 채우기 손잡이 · 표시 · 변경 표시 · 편집 칸 · 그림 · 손잡이)는 사분면 층(sticky)이라 브라우저가 고정 칸과 같은 프레임에 붙인다 - 여기서 좌표를 다시 놓지 않는다(필터 ▼ · 유효성 ▼ · 목록 밖 값 표지는 칸 안)
    if (G.rows <= VIRT || vRaf) return;
    // 다음 화면 그리기 때 한 번 - 창이 가려져 있거나 바쁘면 rAF 가 오지 않아 그린 범위가 그대로 남는다(멀리 간 칸이 안 그려짐) → 150ms 안에 안 오면 타이머로
    const redraw = () => {
      if (!vRaf) return; cancelAnimationFrame(vRaf); clearTimeout(vTim); vRaf = 0;
      const W = $("#gridWrap"), a = rowAt(W.scrollTop / Z), b = rowAt((W.scrollTop + W.clientHeight) / Z), [r0, r1] = G.win || [0, 0];
      if ((a < r0 + 10 && r0 > (G.winLo || 0)) || (b > r1 - 10 && r1 < G.rows - 1)) { renderGrid(true); renderSel(); }  // 위쪽 끝 = 틀 고정 아래 첫 행(G.winLo) - 거기까지 그렸으면 더 올릴 것이 없다(전에는 고정 행이 있으면 맨 위에서 스크롤마다 다시 그렸다)
    };
    vRaf = requestAnimationFrame(redraw); vTim = setTimeout(redraw, 150);
  }
  /** 이 화면에서 실제로 쓰는 틀 고정 - 고정 영역(행 높이 합·열 너비 합)이 보이는 자리의 70% 를 넘으면 풀어 돌려준다(off).
   *  고정 칸은 sticky 라 화면보다 크면 스크롤되는 칸을 다 덮어 아래 행을 볼 수 없다(engine-request #28). 문서의 freeze 값은 바꾸지 않고, 확대·창 크기가 바뀌면 다시 본다 */
  function effFz(sh) {
    const fz = parseRef(sh.freeze || "") || { r: 0, c: 0 };
    if (!fz.r && !fz.c) return fz;
    const W = $("#gridWrap"), vh = ((W && W.clientHeight) || 800) / Z, vw = ((W && W.clientWidth) || 1200) / Z;
    const big = (fz.r && (G.rowY[fz.r] || 0) > vh * 0.7) || (fz.c && (G.colX[fz.c] || 0) > vw * 0.7);
    if (!big) { S.fzOff = null; return fz; }
    const k = `${sh.id}|${sh.freeze}`;
    if (S.fzOff !== k) { S.fzOff = k; toast("고정한 행·열이 화면의 대부분을 차지해 이 화면에서는 틀 고정을 잠시 풀었습니다 - 화면을 키우거나 축소하면 다시 고정됩니다(문서의 설정은 그대로)", 6000); }
    return { r: 0, c: 0, off: true };
  }
  // ---- 격자 사전 결과(G.preps - 탭 id → 사전 결과) - 탭 전체를 훑어 만드는 것(격자 크기 · 병합 덮개 · 테두리 맵 · 조건부 서식 · 표 스타일 · 행별 칸 목록).
  // 스크롤로 다시 그릴 때(renderGrid(true) - onGridScroll · scrollIntoView 의 창 밖)와 탭 전환(renderGrid("tab"))만 그 탭의 마지막 것을 다시 쓴다(둘 다 문서를 바꾸지 않는다).
  // 그 밖의 renderGrid() 는 늘 새로 만든다. 문서를 바꾸는 길(snapshot · afterChange · recalc · 실행 취소 · 합친 저장 · 확대)은 prepDrop 으로 모든 탭 것을 버린다
  // (다른 탭의 칸이 바뀌어도 이 탭의 조건부 서식 - 다른 탭을 읽는 수식 규칙 - 이 달라질 수 있어 탭별로 골라 버리지 않는다).
  // - 문서를 바꾸고도 renderGrid 를 부르지 않는 길이 있어도 낡은 것을 쓰지 않게. 창 크기에 기대는 것(틀 고정 풀기 effFz · 그릴 행 범위)은 담지 않는다(늘 새로).
  // 탭이 많은 문서 - 최근에 그린 PREP_MAX 개 탭만 둔다(가장 오래 안 쓴 것부터 버림)
  // G.gen = 격자 판 - 칸을 새로 그렸거나(renderGrid) 문서가 바뀌었을 수 있으면(prepDrop) 1 늘린다. sheetx.js dvMarks 가 같은 판이면 건너뛴다
  // 남긴 계산기(recalc retain - sheetcalc.js)도 여기서 버린다: 문서를 바꾸기 직전이므로 "recalc → 그리기 여러 번 → 다음 변경 직전"만 그것을 쓴다
  const PREP_MAX = 8;
  function prepDrop() { G.preps = null; G.gen = (G.gen || 0) + 1; if (window.NexaCalc && NexaCalc.forget) NexaCalc.forget(); }
  /** 그 탭의 사전 결과(다시 써도 될 때만 - prepOk) - 쓴 것은 최근 것으로 */
  function prepGet(sh) {
    const P = G.preps && G.preps.get(sh.id);
    if (!prepOk(P, sh)) return null;
    G.preps.delete(sh.id); G.preps.set(sh.id, P);
    return P;
  }
  /** 사전 결과를 그 탭 자리에 둔다 - PREP_MAX 개를 넘으면 가장 오래 안 쓴 탭 것부터 버린다 */
  function prepPut(P) {
    if (!G.preps) G.preps = new Map();
    G.preps.delete(P.id); G.preps.set(P.id, P);
    while (G.preps.size > PREP_MAX) G.preps.delete(G.preps.keys().next().value);
    return P;
  }
  /** 사전 결과를 다시 써도 되나 - 같은 문서 객체 · 같은 탭 객체(id) · 같은 칸 묶음 · 같은 병합 목록 · 같은 테마 */
  const prepOk = (P, sh) => !!P && P.deck === S.deck && P.sh === sh && P.id === sh.id && P.cells === sh.cells && P.mg === sh.merges && P.th === TH.theme;
  /** 탭 전체를 훑어 만드는 것 - rows · cols = viewDims(G.rows · G.cols 를 먼저 맞춘 뒤 - 조건부 서식이 clampRange 를 쓴다) */
  function gridPrep(sh, rows, cols) {
    const ms = merges(sh), cover = new Map();
    for (const m of ms) for (let r = m.r1; r <= m.r2; r++) for (let c = m.c1; c <= m.c2; c++) cover.set(r * 4096 + c, r === m.r1 && c === m.c1 ? m : "x");
    // 테두리(bd) - 칸 사이 선은 한 줄만: 아래·오른쪽 변은 그 칸의 border, 위·왼쪽 변은 위·왼쪽 칸의 아래·오른쪽 border 자리에. 1행·A열의 위·왼쪽만 안쪽 그림자.
    // 한 변에 두 값(옛 문서 · 붙여넣기)이면 굵은 쪽 · 같으면 그 칸의 아래·오른쪽 변(SB.win). 값 = {s: 변 {c, w(pt), dash?}, p}
    const eB = new Map(), eR = new Map(), eT = new Map(), eL = new Map();
    const putE = (M, k2, s, p) => M.set(k2, SB.win(M.get(k2), { s, p }));
    for (const [k, raw] of Object.entries(sh.cells)) {
      const p = parseRef(k); if (!p) continue;
      const cm0 = cover.get(p.r * 4096 + p.c); if (cm0 === "x") continue;
      const e = effCell(raw); if (!e.bd) continue;
      const sd = bdSides(e.bd), g = cm0 || { r1: p.r, c1: p.c, r2: p.r, c2: p.c };
      for (let c = g.c1; c <= g.c2; c++) { if (sd.b) putE(eB, g.r2 * 4096 + c, sd.b, 1); if (sd.t) { if (g.r1 > 0) putE(eB, (g.r1 - 1) * 4096 + c, sd.t, 0); else putE(eT, c, sd.t, 0); } }
      for (let r = g.r1; r <= g.r2; r++) { if (sd.r) putE(eR, r * 4096 + g.c2, sd.r, 1); if (sd.l) { if (g.c1 > 0) putE(eR, r * 4096 + g.c1 - 1, sd.l, 0); else putE(eL, r, sd.l, 0); } }
    }
    const CF = window.NexaSheetX && NexaSheetX.condMap ? NexaSheetX.condMap(sh) : null;  // 조건부 서식(sheetx.js) - 칸 → 덧씌울 서식
    const TB = window.NexaSheetX && NexaSheetX.tableMap ? NexaSheetX.tableMap(sh) : null;  // 표 스타일(sheetx.js) - 칸에 직접 준 서식이 없는 속성만
    const rowCells = new Map();  // 행 → 그 행에 있는 칸의 열(넘침 overflowRow)
    for (const k of Object.keys(sh.cells)) { const p = parseRef(k); if (p) (rowCells.get(p.r) || rowCells.set(p.r, []).get(p.r)).push(p.c); }
    return { deck: S.deck, sh, id: sh.id, cells: sh.cells, mg: sh.merges, th: TH.theme, rows, cols, ms, cover, eB, eR, eT, eL, CF, TB, rowCells };
  }
  /** 격자 그리기 - fromScroll = true(스크롤로 다시 그리기) · "tab"(탭 전환) 이면 그 탭의 사전 결과를 다시 쓸 수 있다(위 G.preps) */
  function renderGrid(fromScroll) {
    const sh = sheet(); applyTabZoom(sh); const P0 = fromScroll === true || fromScroll === "tab" ? prepGet(sh) : null;  // 탭마다 배율 - 탭이 바뀌었거나 그 탭의 zoom 이 바뀌었으면 Z 를 먼저 맞춘다(effFz · rowWindow 가 Z 를 쓴다)
    const { rows, cols } = P0 || viewDims(sh); G.rows = rows; G.cols = cols;  // 개체 끝까지(viewDims - 문서는 그대로)
    G.colX = [HW]; for (let c = 0; c < cols; c++) G.colX.push(G.colX[c] + colW(sh, c));
    G.rowY = [HH]; for (let r = 0; r < rows; r++) G.rowY.push(G.rowY[r] + rowH(sh, r));
    const fz = effFz(sh);
    const fg = sh.filter && sh.filter.cols && Object.keys(sh.filter.cols).length ? parseRange(sh.filter.ref) : null;
    const { ms, cover, eB, eR, eT, eL, CF, TB, rowCells } = P0 || prepPut(gridPrep(sh, rows, cols));
    const T = theme(), grid = $("#grid");
    grid.classList.toggle("nogrid", !gridOn(sh));
    grid.style.width = G.colX[cols] + "px";  // 표 너비가 auto 면 table-layout: fixed 가 무시돼 긴 글이 열을 넓힌다 - 선택 상자(G.colX)와 칸이 어긋남
    grid.style.fontFamily = baseFamily();  // 문서 글꼴 세트 > 테마 > 엑셀 글꼴 > 작업 공간 세트
    grid.style.fontSize = T && T.size ? `${+T.size}pt` : "";
    const colOl = (c) => (sh.outline && sh.outline.cols ? Math.min(7, +sh.outline.cols[colName(c)] || 0) : 0);  // 열 그룹 수준 - 머리 위 띠
    const h = [`<colgroup><col style="width:${HW}px">`];
    for (let c = 0; c < cols; c++) if (!colHidden(sh, c)) h.push(`<col style="width:${colW(sh, c)}px">`);
    h.push(`</colgroup><thead><tr><th class="corner" title="모두 선택 (Ctrl+A)"></th>`);
    for (let c = 0; c < cols; c++) if (!colHidden(sh, c)) h.push(`<th data-col="${c}"${colHidden(sh, c + 1) || (c > 0 && colHidden(sh, c - 1)) ? ' class="hidN" title="옆에 숨긴 열이 있습니다 - 오른쪽 클릭 → 숨기기 취소"' : ""}${c < fz.c || colOl(c) ? ` style="${[c < fz.c ? `left:${G.colX[c]}px;z-index:7` : "", colOl(c) ? `box-shadow:inset 0 ${colOl(c) * 2}px 0 #9AA7B8` : ""].filter(Boolean).join(";")}"` : ""}${colOl(c) ? ` title="그룹 수준 ${colOl(c)}"` : ""}>${colName(c)}<span class="rz" data-rzc="${c}"></span></th>`);  // 고정 열의 열 머리 - 가로로 스크롤해도 제 칸 위에 남는다(전에는 머리만 밀려 A 열 위에 D 가 보였다)
    h.push("</tr></thead><tbody>");
    const visN = (a, b, hid) => { let n = 0; for (let i = a; i <= b; i++) if (!hid(sh, i)) n++; return n; };
    const tbFill = (o, t) => { if (!t) return o; const y = { ...o }; for (const k of ["fill", "color", "b"]) if (y[k] == null || y[k] === "") y[k] = t[k]; return y; };
    const [r0, r1] = G.win = rowWindow(sh, rows, fz, ms), nVis = visN(0, cols - 1, colHidden) + 1; G.winLo = fz.r;  // 그린 범위가 올라갈 수 있는 끝(틀 고정 아래 첫 행 - onGridScroll)
    // 넘침(엑셀과 같다) - 줄바꿈 없는 글(숫자·오류 아님)이 칸보다 길면 빈 옆 칸으로 이어 보인다. 왼쪽 정렬은 오른쪽, 오른쪽 정렬은 왼쪽, 가운데는 양쪽.
    // 값·수식이 있는 칸·병합·숨긴 열에서 멈춘다. 이어진 칸 사이 눈금선은 감춘다(직접 준 테두리는 그대로)
    // 틀 고정 칸(sticky)은 글을 칸 밖으로 내보낼 수 없어(뒤 칸이 덮는다) '조각'으로 그린다 - 이어지는 칸마다 같은 글 상자를 제 자리만큼 밀어 넣고 칸이 잘라 보인다(sl).
    // 고정 열에서 시작한 글은 고정 경계를 넘어 이어지고(가로로 스크롤하면 스크롤 쪽 조각은 같이 밀려 나간다), 스크롤 쪽 글은 고정 열로 들어가지 않는다
    const filled = (r, c) => { const v = sh.cells[key(r, c)]; if (v == null) return false; if (typeof v !== "object") return v !== ""; return !!v.f || (v.v != null && v.v !== ""); };
    function overflowRow(r) {
      const ov = new Map(), hideR = new Set(), sl = new Map();
      for (const c of rowCells.get(r) || []) {
        if (c >= cols || colHidden(sh, c) || cover.has(r * 4096 + c)) continue;
        let o = effCell(sh.cells[key(r, c)]); if (TB && TB.has(r * 4096 + c)) o = tbFill(o, TB.get(r * 4096 + c)); if (CF && CF.has(r * 4096 + c)) o = { ...o, ...CF.get(r * 4096 + c) };
        if (noSpill(o) || typeof o.v === "number" || typeof o.v === "boolean" || (o.f && isErrStr(o.v))) continue;
        const txt = display(o); if (!txt || /\n/.test(txt)) continue;
        const w0 = G.colX[c + 1] - G.colX[c]; const em = (+o.size || (T && +T.size) || 11) * 4 / 3;  // 글자 크기(px)
        if ([...String(txt)].reduce((n, ch) => n + (ch.charCodeAt(0) > 0x2e7f ? em * 1.15 : em * 0.8), 0) < w0 - 8) continue;  // 분명히 들어가는 짧은 글은 재지 않는다 - 폭의 **위쪽** 어림(전에는 아래쪽 어림(한글 9px)이라 '보통 글 gy 프로' 같은 글이 넘치는데도 건너뛰었다)
        let need = textPx(o, txt) + 9 - w0; if (need <= 0) continue;
        const free = (cc) => cc >= (c < fz.c ? 0 : fz.c) && cc < cols && !colHidden(sh, cc) && !cover.has(r * 4096 + cc) && !filled(r, cc) && !sl.has(cc);
        const al = o.align || "left"; let L = c, R = c;
        if (al === "center") { let half = need / 2, h2 = need / 2; while (half > 0 && free(R + 1)) { R++; half -= G.colX[R + 1] - G.colX[R]; } while (h2 > 0 && free(L - 1)) { L--; h2 -= G.colX[L + 1] - G.colX[L]; } }
        else if (al === "right") while (need > 0 && free(L - 1)) { L--; need -= G.colX[L + 1] - G.colX[L]; }
        else while (need > 0 && free(R + 1)) { R++; need -= G.colX[R + 1] - G.colX[R]; }
        if (L === c && R === c) continue;
        ov.set(c, { L, R, o, txt });
        for (let cc = L; cc < R; cc++) if (cc !== fz.c - 1) hideR.add(cc);  // 고정 경계선은 그대로 둔다
        if (r < fz.r || c < fz.c) for (let cc = L; cc <= R; cc++) sl.set(cc, c);  // 조각 방식
      }
      return { ov, hideR, sl };
    }
    const spacer = (a, b) => (G.rowY[b] > G.rowY[a] ? `<tr class="vsp" aria-hidden="true"><td colspan="${nVis}" style="height:${G.rowY[b] - G.rowY[a]}px"></td></tr>` : "");
    for (let r = 0; r < rows; r++) {
      if (r >= fz.r && (r < r0 || r > r1)) {  // 가상 스크롤 - 보이는 범위 밖은 높이만(틀 고정 행은 늘 그린다)
        if (r === Math.max(fz.r, 0) && r < r0) { h.push(spacer(r, r0)); r = r0 - 1; continue; }
        if (r === r1 + 1) { h.push(spacer(r, rows)); break; }
        continue;
      }
      if (rowHidden(sh, r)) continue;
      const rh = rowH(sh, r);
      const thc = [rowHidden(sh, r + 1) || (r > 0 && rowHidden(sh, r - 1)) ? "hidN" : "", fg && r > fg.r1 && r <= fg.r2 ? "flr" : ""].filter(Boolean).join(" ");  // flr - 조건이 걸린 필터의 데이터 행(엑셀은 행 번호가 파랗다)
      const thz = r < fz.r;  // 고정 행 - 행 번호 칸도 셀과 같은 자리에 붙인다(없으면 번호만 스크롤돼 고정 행 옆에 다른 행 번호가 보인다)
      const olv = sh.outline && sh.outline.rows ? Math.min(7, +sh.outline.rows[r + 1] || 0) : 0;  // 행 그룹 수준 - 머리 왼쪽 띠(수준마다 2px · 데이터 ▾ 그룹 ›)
      const ths = [thz ? `top:${G.rowY[r]}px` : "", olv ? `box-shadow:inset ${olv * 2}px 0 0 #9AA7B8` : ""].filter(Boolean).join(";");
      h.push(`<tr style="height:${rh}px"><th data-row="${r}"${thc || thz ? ` class="${[thc, thz ? "fz" : ""].filter(Boolean).join(" ")}"` : ""}${ths ? ` style="${ths}"` : ""}${olv ? ` title="그룹 수준 ${olv}"` : ""}>${r + 1}<span class="rz" data-rzr="${r}"></span></th>`);
      const OV = overflowRow(r);
      for (let c = 0; c < cols; c++) {
        if (colHidden(sh, c)) continue;
        const cm = cover.get(r * 4096 + c); if (cm === "x") continue;
        const k = key(r, c), raw = sh.cells[k];
        let o = effCell(raw);
        const tbs = TB && TB.has(r * 4096 + c) ? TB.get(r * 4096 + c) : null;
        if (tbs) o = tbFill(o, tbs);
        const cf = CF && CF.has(r * 4096 + c) ? CF.get(r * 4096 + c) : null;
        if (cf) o = { ...o, ...cf };
        const fx = fmtShow(o), txt = fx.text, err = o.f && isErrStr(o.v);
        if (fx.color && !(cf && cf.color)) o = { ...o, color: fx.color };  // 형식 색([Red] 등)이 칸 글자색보다 앞선다 - 조건부 서식 글자색이 있으면 그것
        const kind = typeof o.v === "number" ? "num" : typeof o.v === "boolean" || err ? "mid" : "txt";
        let [tdS, cvS, spS] = cellStyle(o, kind), txtX = txt;
        let span = "", hh = rh;
        if (cm) { span = ` rowspan="${visN(cm.r1, cm.r2, rowHidden)}" colspan="${visN(cm.c1, cm.c2, colHidden)}"`; hh = G.rowY[cm.r2 + 1] - G.rowY[cm.r1]; }
        if (txt !== "" && (o.shrink || o.align === "fill") && !o.wrap && !o.vert && !+o.rot) {  // 셀에 맞춤(글자를 줄여 칸에) · 채우기(글을 칸 폭만큼 되풀이) - 칸 폭을 재서
          const w0 = (cm ? G.colX[cm.c2 + 1] - G.colX[cm.c1] : G.colX[c + 1] - G.colX[c]) - 9 - Math.max(0, Math.min(15, +o.indent || 0)) * 9, tw = textPx(o, txt);
          if (o.align === "fill" && tw > 0) txtX = String(txt).repeat(Math.max(1, Math.floor(w0 / tw)));
          else if (o.shrink && tw > w0 && w0 > 0) cvS += `;font-size:${Math.max(1, Math.floor((+o.size || defSize()) * (w0 / tw) * 10) / 10)}pt`;
        }
        const cls = [], extra = [];
        if (r < fz.r || c < fz.c) { cls.push("fz"); extra.push(r < fz.r ? `top:${G.rowY[r]}px` : "", c < fz.c ? `left:${G.colX[c]}px` : ""); if (r < fz.r && c < fz.c) extra.push("z-index:4"); }  // 모서리 칸 - 띠 칸(2) · 띠 겹층(3) 위(sheet.html td.fz 쌓임)
        if (fz.r && r === fz.r - 1) cls.push("fzr"); if (fz.c && c === fz.c - 1) cls.push("fzc");
        if (err) cls.push("err");
        if (o.note) cls.push("nt");  // 메모 - 오른쪽 위 빨간 삼각형(엑셀과 같다)
        const far = window.NexaCalc && NexaCalc.farKept && NexaCalc.farKept(raw);  // 가져오기 한도 밖 칸을 참조 - 가져온 값 그대로(PG-232) · 왼쪽 위 주황 삼각형
        if (far) cls.push("far");
        const cmt = SC.cmOf(raw);  // 댓글(스레드 - 공용 nexa-comments.js) - 오른쪽 위 보라 표지(메모와 구분 · 해결된 것은 '해결된 댓글 보기' 때만)
        if (cmt) cls.push(cmt.resolved ? "cm cmd" : "cm");
        const hl = o.link || (o.f && !err && HL_RE.test(o.f));
        const slc = OV.sl.get(c), ovg = OV.ov.get(slc != null ? slc : c), ovS = ovg ? `;width:${G.colX[ovg.R + 1] - G.colX[ovg.L] - 1}px;margin-left:${G.colX[ovg.L] - G.colX[c]}px` : "";
        if (ovg) cls.push(slc != null ? "ovs" : "ovf");
        const so = slc != null && slc !== c ? ovg.o : o, fpx = (+so.size || (T && +T.size) || 11) * 4 / 3;
        const lhS = !so.wrap && fpx * 1.5 > hh - 1 ? `;line-height:${hh - 1}px` : "";  // 큰 글자 - 줄 상자가 칸보다 크면 위가 잘린다 → 줄 높이를 칸에 맞춘다(엑셀처럼 글자만 들어가면 보인다)
        const cvS2 = slc != null && slc !== c ? cellStyle(ovg.o, "txt")[1] : cvS, txt2 = slc != null && slc !== c ? ovg.txt : txtX;  // 조각 - 시작 칸의 글·글꼴을 그대로
        {  // 테두리
          const r2 = cm ? cm.r2 : r, c2 = cm ? cm.c2 : c, bb = eB.get(r2 * 4096 + c), br = eR.get(r * 4096 + c2);
          extra.push(...edgeCss(bb && bb.s, br && br.s, r === 0 && eT.get(c) ? eT.get(c).s : null, c === 0 && eL.get(r) ? eL.get(r).s : null));
          if (!br && OV.hideR.has(c)) extra.push(slc != null ? "border-right-width:0" : "border-right-color:transparent");  // 조각은 선 자리(1px)에도 글이 이어지게 선을 없앤다
        }
        let cfBar = "", cfIco = "", txt3 = txt2;  // 조건부 서식 - 테두리(안쪽 1px) · 데이터 막대(글 상자 배경) · 아이콘(칸 왼쪽 - 숫자는 오른쪽에 그대로)
        { const shs = [cf && cf.cfBd ? `inset 0 0 0 1px ${cf.cfBd}` : "", tbs && tbs.tbB ? `inset 0 -1px 0 ${tbs.tbB}` : "", tbs && tbs.tbT ? `inset 0 1px 0 ${tbs.tbT}` : ""].filter(Boolean); if (shs.length) extra.push(`box-shadow:${shs.join(",")}`); }  // 조건부 서식 테두리 · 표 머리 아래 선 · 요약 위 선
        if (cf && cf.cfBar) { const B = cf.cfBar, a = (B.a * 100).toFixed(2), b = (B.b * 100).toFixed(2), end = B.solid ? B.c : `${B.c}22`; cfBar = `;background-image:linear-gradient(90deg,transparent ${a}%,${B.c} ${a}%,${end} ${b}%,transparent ${b}%);background-repeat:no-repeat;background-size:100% 76%;background-position:center`; }
        if (cf && cf.cfIcon && window.NexaSheetX && NexaSheetX.cfIcon) { const [gl, gc] = NexaSheetX.cfIcon(cf.cfIcon); cfIco = `<i class="cfi" style="color:${gc};margin-right:${kind === "num" || o.align === "right" ? "auto" : "3px"}">${gl}</i>`; if (cf.cfIcon.only) txt3 = ""; }
        h.push(`<td data-r="${r}" data-c="${c}"${span}${cls.length ? ` class="${cls.join(" ")}"` : ""} style="${[tdS, ...extra.filter(Boolean)].filter(Boolean).join(";")}"${o.note ? ` title="${esc(o.note)}"` : cmt ? ` title="${esc("댓글 · " + SC.tip(cmt))}"` : far ? ` title="${esc(FAR_TIP())}"` : err && ERR_WHY[o.v] ? ` title="${esc(o.v + " - " + ERR_WHY[o.v])}"` : hl ? ` title="${esc(o.link ? (o.linkTip || o.link) + " - Ctrl+클릭 = 링크로 이동" : "Ctrl+클릭 = 링크로 이동")}"` : ""}>`
          + `<div class="cv${o.wrap || o.align === "justify" || o.align === "distributed" ? " wrap" : ""}" style="height:${hh - 1}px;${cvS2}${ovS}${lhS}${cfBar}">${cfIco}<span${spS && !(slc != null && slc !== c) ? ` style="${spS}"` : ""}>${runsHtml(o, txt3, slc != null)}</span></div></td>`);
      }
      h.push("</tr>");
    }
    h.push("</tbody>");
    $("#grid").innerHTML = h.join(""); G.gen = (G.gen || 0) + 1;  // 새 칸 - 칸 안 표지(유효성 dvMarks)를 다시 붙인다
    measureGrid();
    renderMarks(); renderDrawings();
    if (window.NexaSheetX && NexaSheetX.onGrid) NexaSheetX.onGrid();  // 필터 ▼ · 유효성 ▼ · 목록 밖 값 표지는 칸(td) 안 - 칸을 새로 만들었으니 다시 붙인다(가상 스크롤로 돌아온 행 포함)
  }
  /** 그린 격자를 재서 G.colX·G.rowY 를 실제 자리에 맞춘다 - 선택 상자·편집 칸·표시(marks)·그림이 이 좌표로 놓인다.
   *  축소(50%·60% 등)하면 브라우저가 칸 너비·테두리·줄 높이를 화면 픽셀에 맞춰 조금씩 다르게 잡아(열·행이 많을수록 쌓인다) 계산한 좌표와 그린 칸이 어긋났다.
   *  크기(너비·높이)만 재서 쌓는다 - 위치는 틀 고정(sticky)·스크롤에 따라 달라져 믿을 수 없다. 그리지 않은 행(가상 스크롤)은 계산값 그대로 */
  function measureGrid() {
    const g = $("#grid"), In = $("#gridIn"); if (!g || !In || !In.offsetWidth) return;
    const k = In.getBoundingClientRect().width / In.offsetWidth || 1;  // 화면 px ÷ 격자 px(확대)
    const w = (el) => el.getBoundingClientRect().width / k, hgt = (el) => el.getBoundingClientRect().height / k;
    const corner = g.querySelector("thead th.corner"), head = g.querySelector("thead tr");
    const cw = new Map(), rh = new Map();
    for (const th of g.querySelectorAll("thead th[data-col]")) cw.set(+th.dataset.col, w(th));
    for (const th of g.querySelectorAll("tbody th[data-row]")) rh.set(+th.dataset.row, hgt(th.parentNode));
    const X = [corner ? w(corner) : G.colX[0]], Y = [head ? hgt(head) : G.rowY[0]];
    for (let c = 0; c < G.cols; c++) X.push(X[c] + (cw.has(c) ? cw.get(c) : G.colX[c + 1] - G.colX[c]));
    for (let r = 0; r < G.rows; r++) Y.push(Y[r] + (rh.has(r) ? rh.get(r) : G.rowY[r + 1] - G.rowY[r]));
    const moved = Math.abs(X[G.cols] - G.colX[G.cols]) > 0.5 || Math.abs(Y[G.rows] - G.rowY[G.rows]) > 0.5 || X.some((v, i) => Math.abs(v - G.colX[i]) > 0.5) || Y.some((v, i) => Math.abs(v - G.rowY[i]) > 0.5);
    if (!moved) return;
    G.colX = X; G.rowY = Y;
    // 틀 고정 칸이 붙는 자리(top·left)도 잰 좌표로
    for (const el of g.querySelectorAll("tbody .fz")) {
      const tr = el.parentNode, th = tr.firstElementChild, r = th && th.dataset.row !== undefined ? +th.dataset.row : null;
      if (el.style.top && r !== null) el.style.top = Y[r] + "px";
      if (el.style.left && el.dataset.c !== undefined) el.style.left = X[+el.dataset.c] + "px";
    }
  }
  /** 그림 id - drawings[].id, 없으면 파일 이름(가져온 그림 d02-01.png → d02-01), 그것도 없으면 순번(img3). 요청 대상(elements)에 쓴다 */
  const drawId = (d, i) => String(d.id || (String(d.src || "").split("/").pop() || "").replace(/\.[^.]+$/, "") || "img" + (i + 1));
  /** 고른 그림(이 탭) - 누르면 하나, Ctrl·Shift 로 더하기·빼기. 칸을 누르면 풀린다 */
  function drawPick(id, add) {
    const cur = S.drawSel || new Set();
    if (add) { if (cur.has(id)) cur.delete(id); else cur.add(id); S.drawSel = cur; } else S.drawSel = new Set([id]);
    if (!S.drawSel.size) S.drawSel = null;
    markDrawings(); renderReqTarget();
  }
  /** 그림 조작(고르기·끌기·크기·화살표·지우기·복제·Esc)은 공용 모듈(nexa-objects.js - 세 편집기가 같은 기준)이 맡는다. 여기는 시트 고유: 칸에 매인 자리(at + dx·dy) ↔ 격자 px */
  let DRW = null;
  const drawEl = (id) => $(`#draws .drw[data-did="${CSS.escape(String(id))}"]`);
  function drawHandles(one) {
    let box = $("#drawHandles");
    if (!box) {
      box = document.createElement("div"); box.id = "drawHandles"; drawUi().appendChild(box);
      for (const k of NexaObjects.HANDLES) { const h = document.createElement("i"); h.className = "nx-h"; h.dataset.nxh = k; h.title = "끌어서 크기(모서리 = 비율 그대로 · Shift = 풀기)"; if (k === "se") h.id = "drawHandle"; box.appendChild(h); }
      { const h = document.createElement("i"); h.className = "nx-h"; h.dataset.nxh = "p1"; h.dataset.end = "1"; h.title = "끌어서 끝점 옮기기(Shift = 15° 단위)"; h.hidden = true; box.appendChild(h); }  // 선 · 화살표의 시작 끝점(끝 쪽은 #drawHandle 이 p2 로)
      const rt = document.createElement("i"); rt.className = "drw-rot"; rt.title = "끌어서 회전(Shift = 15° 단위)"; box.appendChild(rt);  // 닫힌 도형 · 그림(0.26.59) - 선 · 차트는 숨긴다
    }
    box.hidden = !one; if (!one) return;
    box.classList.toggle("nx-locked", drawLocked(one.dataset.did));  // 잠긴 개체 - 손잡이를 감춘다(nexa-shell.css · 슬라이드와 같은 표시)
    const l = one.offsetLeft, t = one.offsetTop, w = one.offsetWidth, h = one.offsetHeight, rot = +one.dataset.rot || 0;
    box.style.transformOrigin = `${l + w / 2}px ${t + h / 2}px`; box.style.transform = rot ? `rotate(${rot}deg)` : "";  // 돌린 도형 · 그림 - 손잡이도 같이 돈다(뒤집기는 손잡이 상자와 무관 - 상자가 좌우 · 상하 대칭)
    const lined = one.classList.contains("lined"), flip = lined && one.classList.contains("nx-flip");  // 선·화살표 - 손잡이는 양 끝(p1 = 시작 · p2 = 끝 = #drawHandle) · 회전 손잡이 없음
    { const se = box.querySelector("#drawHandle"); if (se) se.dataset.nxh = lined ? "p2" : "se"; }
    const rt = box.querySelector(".drw-rot"); if (rt) { rt.hidden = one.classList.contains("chart") || lined; rt.style.left = l + w / 2 + "px"; rt.style.top = t - 22 + "px"; }
    for (const hd of box.children) {
      const k = hd.dataset.nxh; if (!k) continue;
      if (k === "p1" || k === "p2") { hd.hidden = !lined; hd.style.left = l + (k === "p1" ? 0 : w) + "px"; hd.style.top = t + ((k === "p1") === flip ? h : 0) + "px"; continue; }  // 시작 = 왼쪽 끝(뒤집힌 선은 아래) · 끝 = 오른쪽 끝
      hd.hidden = lined; hd.style.left = l + (k.includes("w") ? 0 : k.includes("e") ? w : w / 2) + "px"; hd.style.top = t + (k.includes("n") ? 0 : k.includes("s") ? h : h / 2) + "px";
    }
  }
  function markDrawings() {
    if (DRW) DRW.select([...(S.drawSel || [])], true);  // 고른 것은 S.drawSel 이 기준(속성 탭·요청·메뉴가 직접 쓴다) - 공용 모듈에 알린다
    $$("#draws .drw").forEach((im) => im.classList.toggle("on", !!(S.drawSel && S.drawSel.has(im.dataset.did))));
    drawHandles(S.drawSel && S.drawSel.size === 1 ? drawEl([...S.drawSel][0]) : null);
    placeDraws();
    chartRange();
    if (window.NexaSheetSide) NexaSheetSide.onSel();
  }
  /** 고른 차트(하나)의 데이터 범위에 테두리(엑셀처럼) - 선택 층(#selLay)의 표지 #chartRng · 틀 고정 사분면은 placeParts. 다른 탭 범위 · 범위 없음이면 감춘다 */
  function chartRange() {
    const one = S.drawSel && S.drawSel.size === 1 ? drawOf([...S.drawSel][0]) : null, g = one && window.NexaSheetChart ? NexaSheetChart.ownRange(one, sheet()) : null;
    let el = $("#chartRng");
    if (!el && !g) return;
    if (!el) { el = document.createElement("div"); el.id = "chartRng"; el.className = "ov"; const L = $("#selLay .pq"); if (!L) return; L.appendChild(el); }
    el.hidden = !g; placeParts(el, g ? clampRange(g) : { r1: 0, c1: 0, r2: 0, c2: 0 }, { off: 1 });
  }
  /** 손잡이 상자(#drawHandles) · 도형 글 편집 칸(#shapeEd)을 담는 층 - 담는 틀 #drawUiH(.pqh) 안의 사분면 층 하나(.pq). 틀 고정 때 고른 그림의 사분면으로 data-q 만 바꾼다(placeDraws) */
  function drawUi() {
    let u = $("#drawUi");
    if (!u) { const h = document.createElement("div"); h.id = "drawUiH"; h.className = "pqh"; u = document.createElement("div"); u.id = "drawUi"; u.className = "pq"; u.dataset.q = "00"; h.appendChild(u); $("#gridIn").appendChild(h); }
    return u;
  }
  // ---- 틀 고정과 그림 · 도형(엑셀과 같게 - 매인 칸 at 의 사분면 · data-pin 과 같은 규칙). 계산은 순수 함수(sheet_draw_pane_check.js 가 떼어 시험)
  /** 매인 칸(r, c)의 사분면 열쇠 - 두 글자 "행열"(1 = 고정 쪽): "00" 스크롤 · "10" 고정 행 띠 · "01" 고정 열 띠 · "11" 모서리 */
  function drawQ(r, c, fz) { return `${r < fz.r ? 1 : 0}${c < fz.c ? 1 : 0}`; }
  /** 사분면 q 층의 지금 이동량 - 고정 쪽은 sticky 층이 스크롤만큼 붙어 있다(dx = sx · dy = sy), 스크롤 쪽은 0. 층 좌표 ↔ 내용 좌표(끌어 놓기 · 안내선)에만 쓴다 -
   *  층의 자리는 브라우저(sticky)가 정한다(전에는 스크롤마다 transform 으로 옮기고 clip-path 로 잘랐다) */
  function drawPane(q, sx, sy) { return { dx: q[1] === "1" ? sx : 0, dy: q[0] === "1" ? sy : 0 }; }
  /** 끌어 놓은 왼쪽 위(층 좌표 x·y, 그 층의 이동량 dx·dy) → 내용 좌표. 화면에서 고정 칸 자리에 놓았으면 고정 사분면 좌표로(매인 칸이 고정 쪽으로 바뀜), 아니면 스크롤 쪽 좌표로 */
  function drawDrop(x, y, dx, dy, fz, sx, sy, colX, rowY) {
    const xd = x + dx, yd = y + dy;
    return [fz.c && xd < sx + colX[fz.c] ? xd - sx : xd, fz.r && yd < sy + rowY[fz.r] ? yd - sy : yd];
  }
  /** 손잡이 층(#drawUi)을 고른 그림(도형 글 편집 중이면 그 도형)의 사분면 층으로 - data-q 만 바꾼다(요소를 옮기지 않아 도형 글 편집 칸의 초점 유지).
   *  그림 층(.drw-q)은 sticky 사분면 층이라 스크롤 때 할 일이 없다 - 고르기 · 다시 그리기 때만 부른다. 틀 고정이 없거나 고른 것이 없으면 "00" */
  function placeDraws() {
    const ui = $("#drawUi"); if (!ui) return;
    const id = S.shapeEd ? S.shapeEd.id : S.drawSel && S.drawSel.size === 1 ? [...S.drawSel][0] : null, el = id ? drawEl(id) : null, L = el && el.closest(".drw-q");
    ui.dataset.q = L ? L.dataset.q : "00";  // 손잡이 = 제 그림과 같은 층(같은 쌓임 · 뒤에 있어 위) · 머리글 · 더 높은 고정 칸이 덮는다
  }
  /** 그림 요소가 든 사분면 층의 지금 이동량 [dx, dy](틀 고정이 없거나 스크롤 쪽이면 [0, 0]) */
  const drawShift = (el) => { const L = el && el.closest(".drw-q"), p = L ? drawPane(L.dataset.q, sx(), sy()) : null; return p ? [p.dx, p.dy] : [0, 0]; };
  const drawOf = (id) => (sheet().drawings || []).find((d, i) => drawId(d, i) === String(id));
  /** 고른 것의 이름 - 모두 도형이면 "도형", 모두 그림이면 "그림", 섞였으면 "그림·도형" */
  const drawWord = (ids) => { const ks = new Set(ids.map((id) => ({ shape: "도형", chart: "차트" }[(drawOf(id) || {}).type] || "그림"))); return ks.size > 1 ? "그림·도형" : [...ks][0] || "그림"; };
  const drawIdx = (sh) => (sh.drawings || []).map((d, i) => [drawId(d, i), i]);
  // ---- 개체 클립보드의 공용 모형(nexa-clip.js) - 시트 그림 · 도형 ↔ 다른 화면(슬라이드 · 페이지)
  /** 다른 작업 공간에서 복사한 그림 · 도형(사본 [{ id, d }])의 그림 주소 자리(NexaClip.moveIn 꼴 - F5) - 그림의 src(못 가져오면 그 그림만 뺀다) */
  function drawAssets(list) {
    const pics = [];
    for (const it of list || []) { const d = it && it.d; if (d && d.type !== "shape" && d.src) pics.push({ src: d.src, set: (v) => { d.src = v; }, drop: () => { const i = list.indexOf(it); if (i >= 0) list.splice(i, 1); } }); }
    return { pics, links: [] };
  }
  /** 그림 · 도형 → 공용 모형(px · 자리는 묶음 상자 기준) */
  function drawPortable(ids) {
    const out = [], absUrl = (src) => { try { return new URL(assetUrl(src), location.href).href; } catch (e) { return ""; } };
    for (const id of ids) {
      const d = drawOf(id), im = drawEl(id); if (!d || !im) continue;
      const base = { x: im.offsetLeft, y: im.offsetTop, w: im.offsetWidth, h: im.offsetHeight };
      if (d.type === "chart") {  // 차트 = 화면의 SVG 를 실어 받는 화면이 붙일 때 그림으로(슬라이드 차트 복사와 같은 길 - NexaClip.chartSvg · svgPics)
        let svg = null; try { svg = NexaClip.chartSvg ? NexaClip.chartSvg(im.innerHTML) : null; } catch (e) { svg = null; }
        out.push({ kind: "other", ...base, label: "chart", ...(svg ? { svg } : {}) });
      } else if (d.type !== "shape") out.push({ kind: "image", ...base, ...(NexaClip.rotNorm(d.rot) ? { rot: NexaClip.rotNorm(d.rot) } : {}), src: d.src, url: absUrl(d.src), ...(d.crop ? { crop: d.crop } : {}), ...(typeof d.opacity === "number" ? { opacity: d.opacity } : {}), ...(d.alt ? { alt: d.alt } : {}), ...NexaShape.fxPortable(d, "image") });  // 톤 · 효과(0.26.63)
      else if (["rect", "round", "ellipse", "line", "arrow"].includes(d.shape)) {
        const rot = SHAPE_LINES.includes(d.shape) ? 0 : NexaClip.rotNorm(d.rot);  // 회전(F6 - 선 · 화살표는 끝점으로 · 그림도 0.26.59 부터 위에서 싣는다)
        out.push({ kind: "shape", ...base, ...(rot ? { rot } : {}), shape: d.shape, ...(typeof d.fill === "string" && d.fill ? { fill: d.fill } : {}), line: d.line === null ? null : { c: (d.line && d.line.c) || "#333333", w: d.line && typeof d.line.w === "number" ? d.line.w : 1, ...(d.line && d.line.dash ? { dash: d.line.dash } : {}) },
          ...(d.flip ? { flip: true } : {}), ...(d.head ? { head: d.head } : {}), ...NexaShape.endsOf(d), ...(d.text ? { text: String(d.text) } : {}), ...NexaShape.fxPortable(d, "shape") });  // 도형 효과(0.26.63 - 선은 fxPortable 이 거른다)
      } else out.push({ kind: "other", ...base, label: d.shape || d.type });
    }
    const b = NexaClip.bounds(out); return out.map((it) => ({ ...it, x: it.x - b.x, y: it.y - b.y }));
  }
  /** 다른 화면(슬라이드 · 페이지)에서 복사한 개체(공용 모형)를 이 탭에 - 그림 · 도형 · 글은 지금 칸에 떠 있는 것으로(크면 줄여서 · 거듭 붙이면 16px 씩 어긋나게) · 표는 지금 칸부터 셀로 → 새 id 들 */
  function pastePortable(list, n) {
    if (!list || !list.length) return [];
    if (S.edit) endEdit(true);
    const sh = sheet(), tables = list.filter((it) => it.kind === "table"), use = list.filter((it) => it.kind !== "table" && it.kind !== "other"), skipped = list.length - tables.length - use.length, out = [];
    // 표 - 칸 서식 · 병합 · 너비가 실린 표 = 공용 표 HTML(NexaClip.tableHtml) → 시트의 HTML 표 읽기(parseHtmlTable - 엑셀 · 웹 표와 같은 길)로 값 + 서식 + 병합 + 열 너비(F1 - 전에는 값만).
    // 여러 표면 앞 표 아래에 한 행 띄어 차례로 · 그림 · 도형과 함께 실행 취소 한 번에
    // 서식 정보가 하나도 없는 표(옛 복사 - NexaClip.richTable)는 전처럼 글 붙여넣기(pasteText - 붙인 자리의 칸 서식을 남긴다). 모형에 선 색이 없으면 선(bd)을 만들지 않는다(tableHtml bare)
    // F22 · PG-166: 서식 없는 표도 서식 표와 같은 차례(모형 순서 · 앞 표 아래 한 행 띄어) · 같은 실행 취소 안에 - 전에는 표마다 pasteText 라 지금 칸에 겹쳐 덮고 실행 취소도 따로였다.
    // 서식 없는 표가 하나뿐이어도 같은 길(칸마다 setInput · 한 mutate) - 공용 모형의 칸 값은 이미 칸 단위라 TSV 따옴표 해석(pasteText)을 거치면 값이 바뀐다(0.25.222 clip222 3c)
    const plainT = [], grids = [], seq = [];
    for (const tb of tables) { const g = NexaClip.richTable(tb) ? parseHtmlTable(NexaClip.tableHtml(tb, { bare: true })) : null; if (g && g.length && g[0].length) { grids.push(g); seq.push({ g }); } else if ((tb.rows || []).length) { plainT.push(tb); seq.push({ rows: tb.rows }); } }
    if (!use.length && !grids.length && !plainT.length) { if (skipped) toast(`개체 0개를 붙였습니다 - ${skipped}개는 시트에 없는 종류라 뺐습니다`, 4000); return []; }
    const b = NexaClip.bounds(use), k = use.length ? NexaClip.fit(use, 960, 640) : 1, at = key(S.cur.r, S.cur.c), d0 = 16 * Math.max(0, n - 1), have = new Set((sh.drawings || []).map(drawId)), stamp = Date.now().toString(36);
    const t0 = { r: S.sel.r1, c: S.sel.c1 };
    mutate(() => {
      if (use.length) sh.drawings = sh.drawings || [];
      use.forEach((it, i) => {
        let id = (it.kind === "image" ? "pic" : "shape") + stamp + i; while (have.has(id)) id += "x"; have.add(id);
        const g = { id, at, dx: Math.round(4 + (it.x - b.x) * k + d0), dy: Math.round(4 + (it.y - b.y) * k + d0), w: Math.round(it.w * k), h: Math.round(it.h * k) };
        let d;
        if (it.kind === "image") d = { type: "image", ...g, ...(NexaClip.rotNorm(it.rot) ? { rot: NexaClip.rotNorm(it.rot) } : {}), src: it.src, ...(it.crop ? { crop: it.crop } : {}), ...(typeof it.opacity === "number" ? { opacity: it.opacity } : {}), ...(it.alt ? { alt: it.alt } : {}), ...NexaShape.fxPortable(it, "image") };  // 톤 · 효과(0.26.63)
        else if (it.kind === "shape") {
          const ln = SHAPE_LINES.includes(it.shape);
          d = { type: "shape", ...g, shape: SHAPE_KINDS.includes(it.shape) ? it.shape : "rect", ...(it.fill && !ln ? { fill: it.fill } : {}), ...(it.line === null ? { line: null } : it.line ? { line: it.line } : {}), ...(ln && it.flip ? { flip: true } : {}), ...(ln && it.head ? { head: it.head } : {}), ...(ln ? NexaShape.endsOf(it) : {}),
            ...(it.text && !ln ? { text: it.text } : {}), ...(it.rot && !ln ? { rot: it.rot } : {}), ...(ln ? {} : NexaShape.fxPortable(it, "shape")) };  // 회전(F6 - 도형 · 글 상자 · 그림(0.26.59 - 전에는 시트가 그림 회전을 못 그려 버렸다) · 선은 끝점으로)
          if (ln && !d.w && !d.h) d.w = 1;
        } else d = { type: "shape", ...g, shape: "rect", line: null, text: it.text || "", ...(it.rot ? { rot: it.rot } : {}) };  // 글 상자 - 테두리 · 채움 없는 사각형에 글
        sh.drawings.push(d); out.push(id);
      });
      if (out.length) growDraws(sh, out);  // 개체 끝이 격자 밖이면 행 · 열을 늘린다(같은 실행 취소)
      if (!seq.length) return;
      let r0 = t0.r, c2 = t0.c;
      for (const s of seq) {
        if (s.g) { pasteHtml(s.g, null, { r: r0, c: t0.c }, true); r0 = S.sel.r2 + 2; c2 = Math.max(c2, S.sel.c2); continue; }
        const w = Math.max(1, ...s.rows.map((r) => (Array.isArray(r) ? r.length : 0)));
        s.rows.forEach((r, i) => { for (let j = 0; j < w; j++) { const v = Array.isArray(r) ? r[j] : null; setInput(sh, key(r0 + i, t0.c + j), String(v == null ? "" : v).replace(/[\t\n]/g, " ")); } });
        growSize(sh, r0 + s.rows.length - 1, t0.c + w - 1); c2 = Math.max(c2, t0.c + w - 1); r0 += s.rows.length + 1;
      }
      S.sel = { r1: t0.r, c1: t0.c, r2: Math.max(t0.r, r0 - 2), c2 }; S.cur = { ...t0 }; S.anchor = { ...t0 };
    });
    if (use.length) { S.drawSel = new Set(out); markDrawings(); renderReqTarget(); }
    const done = out.length + grids.length + plainT.length;
    if (done || skipped) toast(skipped ? `개체 ${done}개를 붙였습니다 - ${skipped}개는 시트에 없는 종류라 뺐습니다` : `개체 ${done}개를 붙였습니다`, skipped ? 4000 : 2000);
    return out;
  }
  /** 서버가 바꾼 PowerPoint 도형(슬라이드 요소) → 공용 모형 → 이 탭의 떠 있는 그림 · 도형(표는 셀로 - pastePortable 과 같은 규칙) - 바꾸지 못한 것은 알린다 */
  function pastePpt(els, skipped) {
    const r = NexaClip.portableOf(els, BASE), made = pastePortable(r.list, 1), why = [...new Set([...(skipped || []), ...r.approx])];
    if (why.length) toast(`PowerPoint 도형을 붙였습니다 - 바꾸지 못한 것: ${why.join(" · ")}`, 5000);
    return made;
  }
  /** 맞춤 · 간격 같게(0.26.57 - 속성 패널 맞춤 줄 · 메뉴 '맞춤 ›' · 기능 찾기). 대상 = 고른 그림 · 도형 · 차트(선은 뺀다) · 시트는 틀이 없어 하나는 못 한다 ·
   *  둘 이상 = 둘레 상자 기준 · 간격 = 셋 이상. 자리 = 격자 px(o.rect 와 같은 offsetLeft · Top) → 끌어 옮긴 뒤와 같은 commit(고정 칸 at + 칸 안 dx · dy · 실행 취소 한 단계) */
  const alignDrawIds = () => [...(S.drawSel || [])].filter((id) => { const d = drawOf(id); return !!d && !d.locked && !(d.type === "shape" && SHAPE_LINES.includes(d.shape)) && !!drawEl(id); });  // 잠긴 개체는 빼고(슬라이드 · 페이지와 같다)
  /** 잠긴 그림 · 도형 · 차트(locked: true - 슬라이드 el.locked 와 같은 필드 · 시트 칸 보호의 unlock 과는 다른 것 · 0.26.58) */
  const drawLocked = (id) => !!(drawOf(id) || {}).locked, LOCK_SAY = "잠긴 개체입니다 - 잠금을 풀어야 고칠 수 있습니다";
  /** 뒤집을 수 있는 고른 개체 id(닫힌 도형 · 글 상자 · 그림 - 잠긴 것 · 선 · 화살표 · 차트는 뺀다 · 0.26.59) */
  const flipIds = () => [...(S.drawSel || [])].filter((id) => NexaShape.canTurn(drawOf(id)));  // 판정 = 공용 canTurn(패널 · 메뉴 apply · 회전 손잡이와 같은 것)
  /** 좌우(H) · 상하(V) 뒤집기 - 고른 것마다 제자리에서 켜고 끈다(슬라이드와 같다 · 실행 취소 한 단계) - 기능 찾기가 부른다(메뉴 · 패널은 공용 NexaShape.apply) */
  function drawFlip(k) {
    const ids = flipIds(); if (!ids.length) { toast(S.drawSel && S.drawSel.size ? LOCK_SAY : "개체를 고른 뒤 쓸 수 있습니다"); return; }
    mutate(() => { for (const id of ids) { const d = drawOf(id); if (d["flip" + k]) delete d["flip" + k]; else d["flip" + k] = true; } });
  }
  /** 잠금 켜고 끄기 - 고른 것 모두 · on 이 없으면 첫 개체의 반대 · 실행 취소 한 단계(mutate 한 번) */
  function drawLock(on) {
    const ids = [...(S.drawSel || [])]; if (!ids.length) return;
    const v = on === undefined ? !ids.every(drawLocked) : !!on, sh = sheet();  // 모두 잠겼으면 풀고 아니면 잠근다
    mutate(() => { (sh.drawings || []).forEach((d, i) => { const id = drawId(d, i); if (!ids.includes(id)) return; if (!d.id) d.id = id; if (v) d.locked = true; else delete d.locked; }); });
    markDrawings(); toast(v ? "잠갔습니다 - 옮기기·크기·지우기를 막습니다" : "잠금을 풀었습니다");
  }
  const sheetAlignOpt = () => ({ n: alignDrawIds().length, frame: false, ed: "sheet", run: (how) => drawAlign(how) });
  function drawAlign(how) {
    const ids = alignDrawIds(), rs = ids.map((id) => { const im = drawEl(id); return { x: im.offsetLeft, y: im.offsetTop, w: im.offsetWidth, h: im.offsetHeight }; });
    const ps = NexaObjects.alignPlan(rs, how, {});
    if (!ps) { toast(NexaObjects.alignWhy(ids.length, how, {})); return false; }
    return !!DRW && DRW.apply(ids.map((id, i) => ({ id, rect: { x: ps[i].x, y: ps[i].y, w: rs[i].w, h: rs[i].h } })));
  }
  /** 그림 · 도형의 개체 링크(0.26.61 - link 글 · 거른 값 · 선 · 화살표 · 차트는 없음) | "" */
  const drawLink = (d) => (d && typeof d.link === "string" && NexaShape.canLink(d) ? NexaShape.linkSafe(d.link) : "");
  /** 개체 링크 열기 - 칸 링크와 같은 길(followHref - 주소는 새 창 · #탭!A1 · #A1 · #이름은 그 칸으로) · 거르기는 공용(NexaShape.linkSafe) */
  function openDrawLink(v) { const t = NexaShape.linkSafe(v); if (t) followHref(t); else toast(`열 수 없는 링크 주소: ${v}`); }
  /** 속성 탭을 열고 링크 칸에 초점(기능 찾기 objLink · 그림 오른쪽 메뉴 '링크…'가 같이 쓴다 - 0.26.65) */
  function drawLinkFocus() { document.body.classList.remove("noside"); if (window.NexaSheetSide) { NexaSheetSide.showTab("props"); NexaSheetSide.renderProps(true); } NexaShape.linkFocus($("#sp-props")); }
  function attachDrawings() {
    NexaShape.linkClick($("#gridIn"), {  // Ctrl+누르기 = 개체 링크 열기(고르기 · 끌기보다 먼저 · Shift+누르기는 전처럼 여럿 고르기 · 링크 없는 개체는 전과 같다)
      find: (e) => { const im = e.target.closest && e.target.closest("#draws .drw"); return im ? drawLink(drawOf(im.dataset.did)) : ""; },
      open: (v) => openDrawLink(v),
    });
    const at = (px, axis) => { const A = axis === "c" ? G.colX : G.rowY; let i = 0; while (i + 1 < A.length - 1 && A[i + 1] <= px) i++; return [i, px - A[i]]; };
    let gShift = [0, 0];  // 안내선을 그리는 층의 이동량(틀 고정 - guides 가 정한다)
    DRW = NexaObjects.attach({
      layers: [$("#gridIn")], selClass: "on", keepFocus: true, step: [1, 8], toast,
      place: (v, free) => (free ? v : Math.round(v / 8) * 8),  // 격자 8px - 떠 있는 개체(그림 · 도형)에만: 옮기기 · 크기 조절의 끈 변 · Ctrl = 풀기(슬라이드와 같다)
      hit: (t) => { if (!t.closest) return null; const im = t.closest("#draws .drw"); if (im) return im.dataset.did; return t.closest("#drawHandles .nx-h") && S.drawSel && S.drawSel.size === 1 ? [...S.drawSel][0] : null; },
      el: drawEl, rect: (id) => { const im = drawEl(id); return im ? { x: im.offsetLeft, y: im.offsetTop, w: im.offsetWidth, h: im.offsetHeight } : { x: HW, y: HH, w: 8, h: 8 }; },
      scale: () => Z, rules: (id) => { const d = drawOf(id), lk = !!(d && d.locked); if (d && d.type === "chart") return { ratio: "shift", min: 40, locked: lk }; return d && d.type === "shape" ? (SHAPE_LINES.includes(d.shape) ? { ratio: "shift", min: 0, line: true, flip: !!d.flip, locked: lk } : { ratio: "shift", min: 8, rot: +d.rot || 0, locked: lk }) : { ratio: "keep", min: 8, rot: (d && +d.rot) || 0, locked: lk }; },  // 그림 rot(0.26.59) = 돌린 그림도 도형처럼 resizeRot · locked = 끌기 · 크기 · 키 · 잘라내기를 공용 모듈이 막는다  // 도형 = Shift 로 비율 · 그림 = 늘 비율(Shift 로 풀기) - 페이지와 같은 기준
      onPress: () => { if (S.edit) endEdit(true); focusGrid(); },
      // 안내선·붙음(공용) - 목표선 = 다른 그림·도형의 왼쪽·가운데·오른쪽(위·가운데·아래) · 좌표는 격자 px(rect 와 같다)
      guides: (ids) => {
        gShift = drawShift(drawEl(ids[0]));  // 틀 고정 - 목표선 · 안내선은 끄는 그림의 층 좌표로(다른 사분면의 그림은 화면에 보이는 자리로 바꿔 넣는다 · 틀 고정이 없으면 0)
        const others = [...document.querySelectorAll("#draws .drw")].filter((im) => !ids.includes(im.dataset.did)).map((im) => { const [ox, oy] = drawShift(im); return { x: im.offsetLeft + ox - gShift[0], y: im.offsetTop + oy - gShift[1], w: im.offsetWidth, h: im.offsetHeight }; });
        return NexaObjects.targetsOf(others);  // 칸 경계는 넣지 않는다(격자 8px 가 맡는다) · 같은 간격 · 같은 크기 후보도 이 상자들(0.26.57)
      },
      showGuides: (lines) => {
        for (const x of document.querySelectorAll("#gridIn > .nx-guide, #gridIn > .nx-gmarks")) x.remove();
        const host = $("#gridIn"); if (!lines || !host) return;
        host.insertAdjacentHTML("beforeend", NexaObjects.guideHtml(lines, { unit: "px", dx: gShift[0], dy: gShift[1] }));  // 그리기 = 공용(선은 #gridIn > .nx-guide 그대로 · 간격 · 크기 표시는 .nx-gmarks)
      },
      keys: (e) => !S.edit && !S.shapeEd && !e.isComposing && (document.activeElement === $("#editor") || document.activeElement === document.body),
      keepOn: () => true,  // 칸·머리를 누르면 풀린다(onGridDown) - 속성 탭·메뉴를 누를 때는 그대로 둔다
      preview: (id, r) => {
        const im = drawEl(id); if (!im || !r) return;
        im.style.left = Math.max(HW, r.x) + "px"; im.style.top = Math.max(HH, r.y) + "px"; im.style.width = Math.round(r.w) + "px"; im.style.height = Math.round(r.h) + "px";
        if ("flip" in r) {  // 선 끝점을 끄는 중 - 기울기 · 방향이 바뀌므로 선을 다시 그린다
          const d = drawOf(id), tmp = document.createElement("div");
          if (d) { tmp.innerHTML = shapeHtml(lineAfter(d, r), id, 0, 0); if (tmp.firstElementChild) { im.innerHTML = tmp.firstElementChild.innerHTML; im.classList.toggle("nx-flip", !!r.flip); } }
        }
        drawHandles(S.drawSel && S.drawSel.size === 1 ? drawEl([...S.drawSel][0]) : null);
      },
      commit: (list, why) => {
        const sh = sheet();
        mutate(() => {
          const idx = new Map(drawIdx(sh));
          for (const { id, rect: r } of list) {
            const d = sh.drawings[idx.get(id)]; if (!d) continue;
            if (!d.id) d.id = id;  // 고친 그림은 id 를 남긴다(요청 대상이 그대로이게)
            let rx = r.x, ry = r.y;
            if (why === "move") { const fz = frz(); if (fz.r || fz.c) { const [sdx, sdy] = drawShift(drawEl(id)); [rx, ry] = drawDrop(rx, ry, sdx, sdy, fz, sx(), sy(), G.colX, G.rowY); } }  // 틀 고정 - 끌어 놓은 자리(화면)의 사분면으로 매인 칸을 정한다(놓은 뒤 새 사분면 규칙)
            const [c, dx] = at(Math.max(HW, rx), "c"), [rr, dy] = at(Math.max(HH, ry), "r"); d.at = key(rr, c); d.dx = Math.round(dx); d.dy = Math.round(dy);
            if (why === "resize" && "flip" in r && d.type === "shape" && SHAPE_LINES.includes(d.shape)) { const n = lineAfter(d, r); for (const k2 of ["flip", "head", "arrowStart", "arrowEnd"]) { if (k2 in n) d[k2] = n[k2]; else delete d[k2]; } }  // 끝점 끌기 - 기울기 뒤집힘 · 두 끝이 바뀌면 화살 머리도
            if (why === "resize" && "flip" in r) { d.w = Math.round(r.x + r.w) - Math.round(r.x); d.h = Math.round(r.y + r.h) - Math.round(r.y); if (!d.w && !d.h) d.w = 1; }  // 선 끝점 - 두 끝을 따로 반올림(끌지 않은 끝이 1px 움직이지 않게)
            else if (why === "resize") { d.w = Math.round(r.w); d.h = Math.round(r.h); if (d.type === "shape" && SHAPE_LINES.includes(d.shape) && !d.w && !d.h) d.w = 1; }  // 선 - 한쪽은 0 이어도 되지만 둘 다 0 은 안 된다
          }
          growDraws(sh, list.map((x) => x.id));  // 옮기기 · 크기 · 화살표 - 끝이 격자 밖이면 행 · 열을 늘린다(같은 실행 취소)
        });
      },
      remove: (ids) => { S.drawSel = new Set(ids); drawDelete(); },
      order: (how) => { if (window.NexaSheetSide) NexaSheetSide.drawOrder(how); },  // Ctrl+] [ (공용 키) - 고른 그림 전체(S.drawSel)
      duplicate: (ids) => {
        const sh = sheet(), have = new Set((sh.drawings || []).map(drawId)), want = new Set(ids), out = [];
        mutate(() => {
          for (const [i, d] of [...(sh.drawings || []).entries()]) {
            const id = drawId(d, i); if (!want.has(id)) continue;
            let n = 2, nid = `${id}-${n}`; while (have.has(nid)) nid = `${id}-${++n}`; have.add(nid);
            sh.drawings.push({ ...NexaObjects.unlocked(d), id: nid, dx: (+d.dx || 0) + 16, dy: (+d.dy || 0) + 16 }); out.push(nid);  // 복제 거리 = 격자(8px) 두 칸(DR-P30 - 세 화면 같은 규칙)
          }
          growDraws(sh, out);
        });
        S.drawSel = new Set(out); markDrawings(); renderReqTarget(); return out;
      },
      // 복사 · 잘라내기 · 붙여넣기 · 모두 고르기(DR-P31 - 공용 개체 클립보드). 그림 · 도형을 고른 동안에는 셀 복사 · 셀 전체 선택으로 가지 않는다
      copy: (ids) => { const want = new Set(ids); return [...(sheet().drawings || []).entries()].filter(([i, d]) => want.has(drawId(d, i))).map(([i, d]) => ({ id: drawId(d, i), d: clone(d) })); },
      paste: (data, n) => {
        const sh = sheet(), have = new Set((sh.drawings || []).map(drawId)), out = [];
        mutate(() => {
          sh.drawings = sh.drawings || [];
          for (const { id, d } of data) { let k = 2, nid = `${id}-${k}`; while (have.has(nid)) nid = `${id}-${++k}`; have.add(nid); sh.drawings.push({ ...NexaObjects.unlocked(d), id: nid, dx: (+d.dx || 0) + 16 * n, dy: (+d.dy || 0) + 16 * n }); out.push(nid); }  // 사본은 잠기지 않는다(공용 pasteRec 이 이미 떼지만 이 화면 길도 같은 함수)
          growDraws(sh, out);  // 이 화면 · 다른 탭에서 복사 · 잘라 붙인 개체
        });
        S.drawSel = new Set(out); markDrawings(); renderReqTarget(); return out;
      },
      // 화면 사이 붙여넣기(nexa-clip.js) - 글 = 도형 안의 글 · 공용 모형 = 슬라이드 · 페이지가 받는 꼴 · 다른 화면에서 온 것은 지금 칸에(표는 셀로)
      kind: "sheet", api, text: (ids) => ids.map((id) => { const d = drawOf(id) || {}; return d.type === "shape" ? d.text || "" : d.alt || ""; }).filter(Boolean).join("\n"),
      portable: (ids) => drawPortable(ids), pasteForeign: (list, n) => pastePortable(list, n),
      assets: (data) => drawAssets(data),  // 다른 작업 공간의 시트에서 복사한 그림 · 도형도 원본 그대로(F5 - 그림은 이 작업 공간으로 옮긴다)
      native: (cl, alive) => { if (window.NexaClip && NexaClip.nativeSend && cl && cl.portable) NexaClip.nativeSend({ base: BASE, deck: S.id, els: NexaClip.slideEls(cl.portable), marker: cl.id, alive }); },  // PowerPoint 형식 덧붙이기(슬라이드와 같은 공용 길 - nexa-clip.js)
      // 골라 붙여넣기(Ctrl+Alt+V) - 그림 = 지금 칸에 그림 · 글 = 값만 · 표 = 셀(값 + 서식) · 서식만 · 수식만 · 행/열 바꿈 · 빈 칸 건너뛰기(pasteMore - PG-165)
      pasteMore: (d) => pasteMore(d),
      pasteAs: (mode, d) => {
        if (S.edit) endEdit(true);
        if (SP_MODES.includes(mode)) return pasteSpecial(mode, d);  // 서식만 · 수식만 · 행/열 바꿈 · 빈 칸 건너뛰기(PG-165)
        if (mode === "picture") return d.file ? insertImages([d.file]) : null;
        if (mode === "text") return d.plain ? pasteText(d.plain) : null;
        const g = d.html ? parseHtmlTable(d.html) : null;
        if (g && g.length && g[0].length) return pasteHtml(g);
        return d.plain ? pasteText(d.plain) : d.file ? insertImages([d.file]) : null;
      },
      all: () => (sheet().drawings || []).map(drawId),
      onSelect: (ids) => { S.drawSel = ids.length ? new Set(ids) : null; markDrawings(); renderReqTarget(); },
    });
  }
  /** 도형 회전 손잡이(.drw-rot) 끌기 - 규칙은 공용(NexaObjects.rotator - 페이지와 같은 것). 여기는 시트 고유: 손잡이가 개체 밖(#drawHandles)에 있어 미리 보기에서 손잡이 상자도 같이 돌린다 */
  function bindDrawRotate() {
    NexaObjects.rotator({
      find: (e) => (e.target.closest ? e.target.closest("#drawHandles .drw-rot") : null),
      target: () => { if (!S.drawSel || S.drawSel.size !== 1) return null; const id = [...S.drawSel][0], el = drawEl(id), o = drawOf(id); return el && NexaShape.canTurn(o) && !o.locked ? { id, el, rot: +o.rot || 0 } : null; },  // 닫힌 도형 · 그림(0.26.59 - 공용 canTurn) · 잠긴 개체는 돌리지 않는다
      show: (t, a) => { t.el.style.transform = drwXf(a, drawOf(t.id)); const box = $("#drawHandles"); if (box) box.style.transform = a ? `rotate(${a}deg)` : ""; },
      commit: (t, a) => mutate(() => { const o = drawOf(t.id); if (!o) return; if (!o.id) o.id = t.id; if (a) o.rot = a; else delete o.rot; }),
      cancel: (t) => { S.drawSel = new Set([t.id]); markDrawings(); renderReqTarget(); },  // Esc - 회전만 그만두고 고르기는 남긴다
    });
    // 도형을 두 번 누르면 그 자리에서 글 고치기(PG-129 - startShapeEdit) · 글이 없는 선 · 화살표는 전처럼 속성 탭으로
    $("#gridIn").addEventListener("dblclick", (e) => {
      if (e.target.closest && e.target.closest("#shapeEd")) return;  // 편집 칸 안의 두 번 누름 = 낱말 고르기(브라우저 기본)
      const el = e.target.closest && e.target.closest("#draws .drw.shape"); if (!el) return;
      e.preventDefault(); e.stopPropagation();
      if (startShapeEdit(el.dataset.did)) return;
      document.body.classList.remove("noside");
      const tab = $("#sideTabs [data-stab=props]"); if (tab) tab.click();
      setTimeout(() => { const ta = $("#sp-props [data-d=text]"); if (ta) { ta.focus(); ta.select(); } }, 60);
    }, true);
  }
  /** 도형 글을 그 자리에서 고치기(PG-129). 시트 도형의 글은 서식 없는 한 덩어리(text)라 nexa-text(runs · 문단) 대신 textarea 하나를 도형 상자 위에 띄운다.
   *  상자 · 회전 · 글꼴 크기 · 줄 간격 · 가운데 맞춤은 그려진 글(.drw-text)과 같게 - 페이지 개체 글처럼 상자와 같이 돈다.
   *  편집 칸은 #draws 밖(#gridIn 의 손잡이 층 #drawUi)이라 그림을 다시 그려도(renderDrawings) 날아가지 않고, 확대는 #gridIn 의 zoom 이 같이 먹는다.
   *  열쇠 · 넣을지 판정은 공용(NexaObjects.textKey · textResult): Enter = 줄바꿈 · Ctrl+Enter · Esc · 밖을 누르기 = 넣기(슬라이드 · 페이지 글 편집과 같다) · 한글 조합 중에는 조합만.
   *  편집 중에는 S.shapeEd 가 있어 따라가기(follower) · 다시 읽기(accept)가 칸 편집 중과 같이 미뤄진다. 글이 들어갈 수 없는 도형(선 · 화살표)이면 false */
  function startShapeEdit(id) {
    if (S.shapeEd) endShapeEdit(true);
    const d = drawOf(id), el = drawEl(id);
    if (!d || d.type !== "shape" || SHAPE_LINES.includes(d.shape) || !el || d.locked) return false;  // 잠긴 도형 - 글을 고치지 않는다(슬라이드 startEdit 과 같다)
    if (S.edit) endEdit(true);
    S.drawSel = new Set([String(id)]); markDrawings(); renderReqTarget();
    const box = document.createElement("div"), ta = document.createElement("textarea"), shown = el.querySelector(".drw-text"), cs = getComputedStyle(shown || el);
    box.id = "shapeEd";
    Object.assign(box.style, { left: el.style.left, top: el.style.top, width: el.offsetWidth + "px", height: el.offsetHeight + "px", transform: +el.dataset.rot ? `rotate(${+el.dataset.rot}deg)` : "" });  // 회전만(뒤집힌 도형도 글 칸은 읽히게 - 그려진 글과 같다)
    ta.value = d.text || ""; ta.rows = 1; ta.spellcheck = false; ta.setAttribute("aria-label", "도형 글"); ta.style.fontFamily = cs.fontFamily;
    box.appendChild(ta); drawUi().appendChild(box);  // 손잡이 층(#drawUi) 안 - 틀 고정 때 도형과 같은 사분면 이동 · 자르기(placeDraws)
    el.classList.add("sed");  // 그려진 글은 편집 동안 감춘다(겹쳐 보이지 않게)
    S.shapeEd = { id: String(id), tab: sheet().id, box, ta };
    const fit = () => { ta.style.height = "auto"; ta.style.height = Math.min(ta.scrollHeight, Math.max(16, box.clientHeight - 8)) + "px"; };  // 글 높이만큼 - 상자 안 세로 가운데(그려진 글과 같은 자리)
    ta.addEventListener("input", fit);
    ta.addEventListener("keydown", (e) => {
      const k = NexaObjects.textKey(e, true);
      if (k === "commit" || k === "cancel") { e.preventDefault(); e.stopPropagation(); endShapeEdit(k === "commit", true); return; }
      if ((e.ctrlKey || e.metaKey) && !e.altKey && !e.shiftKey && (e.key || "").toLowerCase() === "s") { endShapeEdit(true, true); return; }  // Ctrl+S - 글을 넣고 문서 단축키(저장)로 그대로 보낸다
      e.stopPropagation();  // 그 밖의 키(화살표 · Delete · Ctrl+Z · Ctrl+A …)는 이 칸 몫 - 칸 이동 · 개체 키 · 문서 실행 취소로 새지 않게
    });
    ta.addEventListener("blur", () => { if (!document.hasFocus()) return; endShapeEdit(true, false); });  // 밖을 누르면 넣기(창을 잠시 떠난 것은 편집을 이어 간다)
    ta.focus({ preventScroll: true }); ta.select(); fit();  // 들어 있던 글을 모두 고른다(전의 속성 탭 글 칸 · 슬라이드 글 편집과 같다)
    return true;
  }
  /** 도형 글 편집을 끝낸다 - commit 이면 바뀐 경우만 mutate 한 번(실행 취소 한 단계) · refocus 면 격자로 초점(열쇠로 끝냈을 때) */
  function endShapeEdit(commit, refocus) {
    const E = S.shapeEd; if (!E) return;
    S.shapeEd = null;
    const v = E.ta.value; E.box.remove();
    const el0 = drawEl(E.id); if (el0) el0.classList.remove("sed");
    if (commit) {
      // 고치는 사이 병합 저장으로 S.deck 이 새 객체가 될 수 있다 - 지금 문서에서 같은 탭 · 같은 id 를 다시 찾는다(슬라이드 endEdit 과 같은 까닭)
      const sh = (S.deck.sheets || []).find((t) => t.id === E.tab), d = sh && (sh.drawings || []).find((x, i) => drawId(x, i) === E.id);
      if (!d) toast("고치는 사이 이 도형이 없어져 글을 넣지 못했습니다", 5000);
      else { const r = NexaObjects.textResult(d.text, v); if (!r.same) mutate(() => { if (!d.id) d.id = E.id; if (r.value === null) delete d.text; else d.text = r.value; }); }
    }
    if (window.NexaSheetSide) NexaSheetSide.renderProps();  // 속성 탭 글 칸도 새 값으로(그 탭의 칸을 고치는 중이면 칸을 떠날 때)
    if (refocus) focusGrid();
  }
  function drawDelete() {
    const all = [...(S.drawSel || [])], ids = new Set(all.filter((id) => !drawLocked(id))); if (!ids.size) { if (all.length) toast(LOCK_SAY); return; }  // 잠긴 것은 지우지 않는다(패널 · 메뉴 · 키 어느 길로 와도)
    const kindWord = drawWord([...ids]);
    mutate(() => { const sh = sheet(); sh.drawings = (sh.drawings || []).filter((d, i) => !ids.has(drawId(d, i))); if (!sh.drawings.length) delete sh.drawings; });
    S.drawSel = null; markDrawings(); renderReqTarget(); toast(`${kindWord} ${ids.size}개를 지웠습니다 (Ctrl+Z 로 되돌리기)`);
  }
  /** 도형(type shape)의 요소 - 모양은 페이지 도형과 같은 함수(NexaPage.objectSvg · mm 기준이라 px → mm 로 바꿔 넘긴다). 회전은 상자째(rot 도 · 시계 방향), 글은 가운데 */
  const SHAPE_KINDS = NexaShape.kindList("sheet").map((x) => x[0]), SHAPE_LINES = NexaShape.LINES, PX_MM = 25.4 / 96;  // 도형 종류 - 목록은 공용(nexa-shape.js KINDS · 페이지와 같은 이름 · 순서)
  /** 끝점을 끈 결과(rect {w, h, flip, swap})를 선 도형에 - 기울기 뒤집힘과, 두 끝이 바뀌었으면 화살 머리도 따라 옮긴다(페이지 lineAfter 와 같은 규칙) */
  function lineAfter(d, r) {
    const n = { ...d, w: Math.round(r.w), h: Math.round(r.h) }; if (r.flip) n.flip = true; else delete n.flip;
    if (r.swap && d.shape === "arrow") { const hd = NexaObjects.headSwap(d.head); if (hd === "end") delete n.head; else n.head = hd; }
    return r.swap ? NexaShape.swapEnds(n) : n;  // 화살촉 종류 · 크기도 끝을 따라(0.26.62)
  }
  /** 떠 있는 개체(닫힌 도형 · 글 상자 · 그림)의 CSS 변환 - 슬라이드 render.js 와 같은 차례(rotate → scaleX(-1) → scaleY(-1) · 가운데 기준) · 없으면 "".
   *  좌우 뒤집기의 글은 data-fliph 로 되돌린다(sheet.html · 슬라이드 [data-fliph] .rs-box 와 같은 방식 - 엑셀처럼 글은 읽히게) */
  const drwXf = (rot, d) => [rot ? `rotate(${rot}deg)` : "", d && d.flipH ? "scaleX(-1)" : "", d && d.flipV ? "scaleY(-1)" : ""].filter(Boolean).join(" ");
  function shapeHtml(d, id, x, y) {
    const lined = SHAPE_LINES.includes(d.shape);
    const w = lined ? Math.max(0, +d.w || 0) : +d.w || 120, h = lined ? Math.max(0, +d.h || 0) : +d.h || 60, rot = !lined && typeof d.rot === "number" && d.rot % 360 ? d.rot : 0;
    const o = { shape: SHAPE_KINDS.includes(d.shape) ? d.shape : "rect", w: w * PX_MM, h: h * PX_MM, fill: d.fill, line: d.line };
    if (lined && d.flip) o.flip = true;
    if (d.shape === "arrow" && typeof d.head === "string") o.head = d.head;  // 화살 머리 방향(none | start | end | both · 없으면 end - 페이지 화살표와 같은 objectSvg 규칙)
    if (lined) for (const k of ["arrowStart", "arrowEnd"]) if (d[k] && typeof d[k] === "object") o[k] = d[k];  // 화살촉 종류 · 크기(0.26.62 - 페이지 · 슬라이드와 같은 필드)
    if (typeof d.radius === "number") o.radius = d.radius * PX_MM;
    let svg = window.NexaPage ? NexaPage.objectSvg(o, {}) : "";
    const sfx = !lined && d.effect && window.NexaPage && NexaPage.shapeFx ? NexaPage.shapeFx(d) : { filter: "", css: "" };  // 도형 효과(빛 · 부드러운 가장자리 - 0.26.63 · 페이지 도형과 같은 공용 규칙)
    const shf = [d.shadow && window.NexaPage ? NexaPage.shadowCss(d.shadow) : "", sfx.filter].filter(Boolean).join(" ");  // 그림자 - 페이지 개체와 같은 공용 규칙(true = 전과 같은 고정 값 · 객체 = {blur, dx, dy, color, alpha} px)
    svg = svg.replace(/^<svg /, '<svg preserveAspectRatio="none" ' + (shf || sfx.css ? `style="${shf ? "filter:" + esc(shf) : ""}${shf && sfx.css ? ";" : ""}${esc(sfx.css)}" ` : ""));
    if (lined) {  // 선·화살표 - SVG 를 사방으로 여유(선 굵기의 4배 · 적어도 12px)를 둔 상자로 그린다: 높이·폭이 0 이어도 뷰포트가 0 이 아니게(0 이면 Chrome 이 안 그린다). 좌표는 그대로
      const lw = d.line && typeof d.line.w === "number" ? d.line.w : 1, pp = Math.max(12, Math.ceil(lw * 96 / 72 * 4)), pm = pp * PX_MM, r3 = (v) => Math.round(v * 1000) / 1000;
      svg = svg.replace(/^<svg [^>]*>/, `<svg xmlns="http://www.w3.org/2000/svg" viewBox="${r3(-pm)} ${r3(-pm)} ${r3(w * PX_MM + 2 * pm)} ${r3(h * PX_MM + 2 * pm)}" aria-hidden="true" style="left:${-pp}px;top:${-pp}px;width:${w + 2 * pp}px;height:${h + 2 * pp}px">`);
    }
    if (lined) return `<div class="drw shape lined${d.flip ? " nx-flip" : ""}" data-did="${esc(id)}" title="${d.shape === "arrow" ? "화살표" : "선"} ${esc(id)} - 누르면 고르기 · 끌어서 옮기기 · 끝 손잡이로 길이·기울기" style="left:${x}px;top:${y}px;width:${w}px;height:${h}px">${svg}</div>`;
    const xf = drwXf(rot, d);
    const lk = drawLink(d);  // 개체 링크(0.26.61) - Ctrl+클릭으로 연다(그냥 누르면 고르기 · 여럿 고르기는 Shift)
    return `<div class="drw shape" data-did="${esc(id)}"${rot ? ` data-rot="${rot}"` : ""}${d.flipH ? ' data-fliph="1"' : ""}${lk ? ` data-link="${esc(lk)}"` : ""} title="도형 ${esc(id)} - ${lk ? esc(NexaShape.linkTip(lk)) + " · 누르면 고르기(Shift = 여럿)" : "누르면 고르기(Ctrl·Shift = 여럿)"} · 끌어서 옮기기" style="left:${x}px;top:${y}px;width:${w}px;height:${h}px${xf ? `;transform:${xf}` : ""}">${svg}${d.text ? `<div class="drw-text">${esc(d.text)}</div>` : ""}</div>`;
  }
  /** 도형·글 상자 넣기 - 지금 칸에(그림 넣기와 같은 자리 기준). text 면 글 상자(흰 바탕 사각형 + 글) */
  function insertShape(shape, text) {
    if (S.edit) endEdit(true);
    const sh = sheet(), have = new Set((sh.drawings || []).map(drawId)); let n = 1; while (have.has("shape" + n)) n++;
    const d = { type: "shape", id: "shape" + n, shape: SHAPE_KINDS.includes(shape) ? shape : "rect", at: key(S.cur.r, S.cur.c), dx: 4, dy: 4, w: 160, h: 80 };
    if (SHAPE_LINES.includes(d.shape)) { d.h = 0; d.dy = 12; }  // 선·화살표 - 가로로 160px
    else if (text) { d.text = "글 상자"; d.fill = "#FFFFFF"; }
    mutate(() => { (sh.drawings = sh.drawings || []).push(d); growDraws(sh, [d.id]); });
    S.drawSel = new Set([d.id]); markDrawings(); renderReqTarget();
  }
  // 차트 다시 만들기 미루기 - 옵션 '차트 바로 갱신'(liveCharts)을 끄면 격자를 그릴 때마다 차트 SVG(범위 값 읽기 · 그리기)를 다시 만들지 않고
  //   지난 HTML 을 자리만 옮겨 쓴다(위치 = 매인 칸 + dx/dy 는 늘 지금 값). 차트 객체(종류 · 범위 · 크기 · 모양)가 바뀌었으면 바로 새로 만든다.
  //   편집이 멈춘 뒤(1.5초 - 다시 그릴 때마다 미룸) 모두 새로 만든다(chartFlush). 켜 있으면 담지 않는다(전과 같다)
  const CHC = new Map();
  let chartT = 0;
  function chartHtml(d, id, x, y, sh) {
    if (PREF("liveCharts")) { if (CHC.size) CHC.clear(); return NexaSheetChart.html(d, id, x, y, sh); }
    const { at, dx, dy, ...body } = d, k = sh.id + "\u0000" + id, sig = JSON.stringify(body), c = CHC.get(k);  // 자리(at · dx · dy)만 빼고 차트 객체 전부 - 바뀌면 바로 새로
    if (c && c.sig === sig && c.sh === sh) {
      clearTimeout(chartT); chartT = setTimeout(chartFlush, 1500);
      return c.html.replace(`style="left:${c.x}px;top:${c.y}px;`, `style="left:${x}px;top:${y}px;`);
    }
    const h = NexaSheetChart.html(d, id, x, y, sh);
    CHC.set(k, { sig, sh, html: h, x, y });
    return h;
  }
  /** 미뤄 둔 차트를 지금 값으로 다시 만든다 - 옵션을 켤 때 · 멈춘 뒤 */
  function chartFlush() { clearTimeout(chartT); chartT = 0; if (!CHC.size) return; CHC.clear(); if (S.deck) renderDrawings(); }
  /** 탭 그림(drawings) - 셀 at 의 왼쪽 위 + (dx, dy)px 에 w×h. 격자와 같이 움직이고, 누르면 그림 고르기(onGridDown) */
  function renderDrawings() {
    const sh = sheet(), out = [], fz = frz(), fzOn = !!(fz.r || fz.c), qs = [];  // 틀 고정이면 그림마다 매인 칸의 사분면(drawQ) - 층으로 묶는다(placeDraws)
    for (const [i, d] of (sh.drawings || []).entries()) {
      if (d.type && d.type !== "image" && d.type !== "shape" && d.type !== "chart") continue;
      const p = parseRef(d.at || "A1"); if (!p) continue;
      qs[out.length] = drawQ(p.r, p.c, fz);
      const x = (G.colX[Math.min(p.c, G.colX.length - 1)] || HW) + (+d.dx || 0), y = (G.rowY[Math.min(p.r, G.rowY.length - 1)] || HH) + (+d.dy || 0);
      if (d.type === "chart") { if (window.NexaSheetChart) out.push(chartHtml(d, drawId(d, i), x, y, sh)); else qs.length = out.length; continue; }  // 차트 - 그리기는 슬라이드 차트와 같은 함수(render.js elChart · sheetchart.js) · 값은 범위에서 그릴 때마다(옵션 liveCharts 를 끄면 chartHtml 이 멈춘 뒤에)
      if (d.type === "shape") { out.push(shapeHtml(d, drawId(d, i), x, y)); continue; }
      const src = assetUrl(d.src); if (!src) continue;
      const id = drawId(d, i);
      const ishf = d.shadow && window.NexaPage ? NexaPage.shadowCss(d.shadow) : "";  // 그림 그림자 - 도형·페이지 그림 개체와 같은 공용 규칙
      const itone = d.tone && window.NexaPage && NexaPage.toneCss ? NexaPage.toneCss(d) : "";  // 그림 톤(0.26.63 - 페이지 그림 개체와 같은 공용 규칙 · 그림에만: 잘린 그림은 안쪽 img · 아니면 상자 filter 의 그림자 앞)
      const ifx = d.effect && window.NexaPage && NexaPage.effectCss ? NexaPage.effectCss(d) : "";  // 그림 효과(둥근 모서리 · 원 · 부드러운 가장자리) - 페이지 그림 개체와 같은 공용 규칙
      const icrop = d.crop && window.NexaPage && NexaPage.cropImgCss ? NexaPage.cropImgCss(d) : "";  // 그림 자르기 - 페이지 그림 개체와 같은 공용 규칙(안쪽 img 를 키워 상자 밖은 감춘다)
      const irot = typeof d.rot === "number" && d.rot % 360 ? d.rot : 0;  // 그림 회전(도 · 시계 방향 · 0.26.59) - 도형 shapeHtml 과 같은 규칙
      const iop = typeof d.opacity === "number" && d.opacity >= 0 && d.opacity < 1 ? Math.round(d.opacity * 100) / 100 : null;  // 그림 투명도 - 페이지 그림 개체와 같은 뜻(1 · 없음 = 불투명 · 상자에 붙여 잘린 결과 · 테두리 · 그림자까지 같이)
      const ifl = [icrop ? "" : itone, ishf].filter(Boolean).join(" ");
      const ibox = `left:${x}px;top:${y}px;width:${+d.w || 120}px;height:${+d.h || 60}px${d.border && d.effect !== "frame" && window.NexaPage ? ";" + esc(NexaPage.borderCss(d.border, {}, "px")) : ""}${ifx ? ";" + esc(ifx) : ""}${ifl ? ";filter:" + esc(ifl) : ""}${iop !== null ? ";opacity:" + iop : ""}${drwXf(irot, d) ? `;transform:${drwXf(irot, d)}` : ""}`;  // 회전 · 뒤집기 - 도형과 같은 차례(drwXf)
      const ilk = drawLink(d), ititle = `그림 ${esc(id)} - ${ilk ? esc(NexaShape.linkTip(ilk)) + " · 누르면 고르기(Shift = 여럿)" : "누르면 고르기(Ctrl·Shift = 여럿)"} · 요청 대상`, irs = (irot ? ` data-rot="${irot}"` : "") + (ilk ? ` data-link="${esc(ilk)}"` : "");  // 개체 링크(0.26.61 - 도형과 같은 data-link · 풍선말)  // 회전 = 상자째(도형과 같은 data-rot · 손잡이 상자도 drawHandles 가 같이 돌린다)
      if (icrop) out.push(`<div class="drw crop" data-did="${esc(id)}"${irs} title="${ititle}" style="${ibox};overflow:hidden"><img src="${esc(src)}" alt="${esc(d.alt || id)}" draggable="false" style="${esc(icrop)}${itone ? ";filter:" + esc(itone) : ""};pointer-events:none"></div>`);  // 잘린 그림 - 상자(div.drw)에 테두리 · 효과 · 그림자 · 안쪽 img 만 fill
      else out.push(`<img class="drw" data-did="${esc(id)}"${irs} src="${esc(src)}" alt="${esc(d.alt || id)}" title="${ititle}" draggable="false" style="${ibox}">`);  // 그림 테두리 - 페이지 그림 개체와 같은 공용 규칙(상자 안쪽 · 1pt = 96/72px)
    }
    const box = $("#draws");
    if (!fzOn) box.innerHTML = out.join("");  // 틀 고정이 없으면 전과 같다(층 없음)
    else box.innerHTML = ["00", "10", "01", "11"].map((q) => { const h = out.filter((x, i) => qs[i] === q).join(""); return h ? `<div class="drw-q pq" data-q="${q}">${h}</div>` : ""; }).join("");  // 사분면 층(.pq - 고정 쪽은 sticky · 쌓임 1 · 3 · 5) 스크롤 → 고정 행 띠 → 고정 열 띠 → 모서리
    if (S.drawSel) { const have = new Set((sh.drawings || []).map(drawId)); for (const id of [...S.drawSel]) if (!have.has(id)) S.drawSel.delete(id); if (!S.drawSel.size) S.drawSel = null; }
    markDrawings();
    if (S.shapeEd) { const x = sh.id === S.shapeEd.tab ? drawEl(S.shapeEd.id) : null; if (x) { x.classList.add("sed"); Object.assign(S.shapeEd.box.style, { left: x.style.left, top: x.style.top }); } }  // 도형 글 편집 중에 다시 그렸다 - 그려진 글은 계속 감추고 편집 칸을 도형 자리에 맞춘다
    $$("img", box).forEach((i) => { i.onerror = () => { (i.closest(".drw") || i).style.visibility = "hidden"; }; });  // 잘린 그림은 상자(div.drw)째 감춘다(테두리만 남지 않게)
  }
  function rectOf(g) { return { x: G.colX[g.c1], y: G.rowY[g.r1], w: G.colX[g.c2 + 1] - G.colX[g.c1], h: G.rowY[g.r2 + 1] - G.rowY[g.r1] }; }
  // 표시 상자의 자리 - 칸의 격자선은 "왼쪽 칸의 오른쪽 끝 1px · 그 칸의 오른쪽 끝 1px"(칸마다 오른쪽·아래 테두리)이라, 상자는 [x-1, x+w) 에 놓아야 네 변이 모두 선 위에 온다.
  //   (전에는 [x-inset, x+w+inset+1) 이라 오른쪽·아래 변이 선보다 1~2px 바깥으로 나가 있었다 - 굵은 테두리의 칸에서 눈에 띄었다)
  function place(el, g) { const R = rectOf(g); Object.assign(el.style, { left: R.x - 1 + "px", top: R.y - 1 + "px", width: R.w + 1 + "px", height: R.h + 1 + "px" }); }
  // 틀 고정 - 겹층 표지(선택 상자 · 채우기 손잡이 · 표시 · 그림 · 편집 칸)는 칸이 든 사분면의 층(sheet.html .pqh > .pq[data-q])에 '그 층 좌표'(= 스크롤 0 의 내용 좌표 = rectOf)로 한 번 놓는다.
  //   고정 쪽 층은 sticky 라 브라우저가 고정 칸(td.fz sticky)과 같은 프레임에 붙이고, 스크롤 쪽이 고정 칸 밑으로 들어가는 것은 쌓임(z)이 덮는다(엑셀과 같다).
  //   전에는 scroll 이벤트에서 스크롤 값만큼 좌표를 다시 놓았는데, 브라우저가 스크롤을 먼저 합성해 고정 쪽 표지가 한 프레임 이상 내용과 함께 밀렸다 돌아왔다(흔들림)
  const frz = () => effFz(sheet());
  /** 범위 g 를 틀 고정 사분면 조각으로 - [{ q, r1, c1, r2, c2 }] · 모서리 → 고정 행 띠 → 고정 열 띠 → 스크롤 차례(첫 조각에 범위의 왼쪽 위) · 틀 고정이 없으면 g 하나("00") */
  function paneParts(g, fz) {
    const out = [];
    for (const [r1, r2] of [[g.r1, Math.min(g.r2, fz.r - 1)], [Math.max(g.r1, fz.r), g.r2]]) for (const [c1, c2] of [[g.c1, Math.min(g.c2, fz.c - 1)], [Math.max(g.c1, fz.c), g.c2]]) if (r1 <= r2 && c1 <= c2) out.push({ q: drawQ(r1, c1, fz), r1, c1, r2, c2 });
    return out;
  }
  /** 조각 q(사분면 조각)의 층 안 상자와 구멍 - off = 왼쪽 위를 당길 px(선택 상자 1 = 네 변이 격자선 위 · place 와 같다), hole = 색을 비울 칸(층 좌표의 상자 기준 상대) ·
   *  조각 사이 변(edges)은 그리지 않는다. rect = rectOf(같은 G 좌표) - 순수 계산(sheet_pane_layers_check.js 가 떼어 시험) */
  function partBox(q, g, off, hole, rect) {
    const R = rect(q), x = R.x - off, y = R.y - off, w = R.w + 1, h = R.h + 1;
    let clip = "";
    const hq = hole && { r1: Math.max(hole.r1, q.r1), c1: Math.max(hole.c1, q.c1), r2: Math.min(hole.r2, q.r2), c2: Math.min(hole.c2, q.c2) };
    if (hq && hq.r1 <= hq.r2 && hq.c1 <= hq.c2) {  // 기준 칸 자리를 뚫는다 - 칸 안쪽(그 칸의 오른쪽·아래 선은 뺀다)만, 범위 테두리(2px)는 건드리지 않는다
      const H = rect(hq), B = 2, x1 = Math.max(B, H.x - x), y1 = Math.max(B, H.y - y), x2 = Math.min(w - B, H.x - x + H.w - 1), y2 = Math.min(h - B, H.y - y + H.h - 1);
      if (x2 > x1 && y2 > y1) clip = `path(evenodd, "M0 0H${w}V${h}H0Z M${x1} ${y1}H${x2}V${y2}H${x1}Z")`;
    }
    return { x, y, w, h, clip, edges: [q.r1 > g.r1, q.c2 < g.c2, q.r2 < g.r2, q.c1 > g.c1] };  // 위 · 오른쪽 · 아래 · 왼쪽 - true = 다른 조각과 맞닿은 변(안 그림)
  }
  /** host(.pqh) 안의 사분면 층 q - 없으면 만든다 */
  function paneLayer(host, q) {
    for (const L of host.children) if (L.classList.contains("pq") && L.dataset.q === q) return L;
    const L = document.createElement("div"); L.className = "pq"; L.dataset.q = q; host.appendChild(L); return L;
  }
  const PARTS = new WeakMap();  // 표지 → 덧 조각들(사분면에 걸친 범위의 둘째 조각부터 · 복제 .pq-x)
  /** 겹층 표지 el 을 범위 g 에 놓는다 - 사분면 조각마다(첫 조각 = el · 나머지 = 복제 .pq-x) 그 사분면 층에 층 좌표로. 스크롤 때 다시 부르지 않는다.
   *  o.off · o.hole = partBox. el.hidden 이면 덧 조각만 치운다(el 은 그 자리) */
  function placeParts(el, g, o = {}) {
    const host = el.closest(".pqh"); if (!host) return;
    const parts = el.hidden ? [] : paneParts(g, frz()), ex = PARTS.get(el) || [];
    parts.forEach((q, i) => {
      let e = el;
      if (i) { e = ex[i - 1]; if (!e) { e = el.cloneNode(true); e.removeAttribute("id"); e.classList.add("pq-x"); if (el.id) e.classList.add(`q-${el.id}`); ex.push(e); } e.hidden = false; }
      const L = paneLayer(host, q.q); if (e.parentNode !== L) L.appendChild(e);
      const b = partBox(q, g, o.off || 0, o.hole, rectOf), [et, er, eb, el2] = b.edges;
      Object.assign(e.style, { left: b.x + "px", top: b.y + "px", width: b.w + "px", height: b.h + "px", clipPath: b.clip, visibility: "",
        borderTopStyle: et ? "none" : "", borderRightStyle: er ? "none" : "", borderBottomStyle: eb ? "none" : "", borderLeftStyle: el2 ? "none" : "" });
    });
    ex.splice(Math.max(0, parts.length - 1)).forEach((e) => e.remove());
    PARTS.set(el, ex);
  }
  function placeSel() {
    const sh = sheet(), g = clampRange(S.sel), cm = mergeAt(sh, S.cur.r, S.cur.c) || { r1: S.cur.r, c1: S.cur.c, r2: S.cur.r, c2: S.cur.c };
    // 칸 하나(합친 칸 하나)면 그 칸에 굵은 테두리(#curBox). 범위면 범위 전체에 굵은 테두리 + 옅은 색(#selBox), 기준 칸은 색만 비운다 - 엑셀과 같다
    const one = (g.r1 === g.r2 && g.c1 === g.c2) || rangeName(g) === rangeName(cm);
    $("#selBox").hidden = one; placeParts($("#selBox"), g, { off: 1, hole: cm });
    $("#curBox").hidden = !one; placeParts($("#curBox"), cm, { off: 1 });
    {  // 채우기 핸들 - 선택 범위 오른쪽 아래 모서리(선 위)에 가운데 · 그 칸의 사분면 층(고정 칸 밑으로 들어가면 고정 칸이 덮는다)
      const R = rectOf(g), H = $("#fillHandle"), L = paneLayer($("#selLay"), drawQ(g.r2, g.c2, frz()));
      if (H.parentNode !== L) L.appendChild(H);
      H.style.left = R.x + R.w - 5 + "px"; H.style.top = R.y + R.h - 5 + "px"; H.hidden = !!S.edit;
    }
    const cb = $("#clipBox"); cb.hidden = !(S.clip && S.clip.ti === sh.id && S.clip.show); placeParts(cb, cb.hidden ? g : S.clip.g, { off: 1 });
    placeFillOpt();  // 자동 채우기 옵션 단추 - 채운 범위 밖을 고르면 사라진다
    if (window.NexaSheetSide) NexaSheetSide.onPlace();  // 변경 표시(sheetside.js) - 선택 표시와 같은 층 규칙(placeParts)
  }
  function renderSel() {
    const sh = sheet(), g = clampRange(S.sel);
    placeSel();
    $$("#grid th.on").forEach((t) => t.classList.remove("on"));
    for (let c = g.c1; c <= g.c2; c++) { const t = $(`#grid th[data-col="${c}"]`); if (t) t.classList.add("on"); }
    for (let r = g.r1; r <= g.r2; r++) { const t = $(`#grid th[data-row="${r}"]`); if (t) t.classList.add("on"); }
    $("#nameBox").value = rangeName(g);
    if (document.activeElement !== $("#fxIn")) { const fx = $("#fxIn"); fx.value = rawText(sh, key(S.cur.r, S.cur.c)); fx.scrollTop = 0; }  // 칸을 바꿔 고르면 입력줄 스크롤은 맨 위로(엑셀과 같다)
    if (!S.edit) placeEditor();
    renderToolState(); renderReqTarget();
    if (window.NexaSheetX) NexaSheetX.onSel();  // 엑셀 기능(sheetx.js) - 상태 표시줄 합계 등
    if (window.NexaSheetSide) NexaSheetSide.onSel();  // 패널 속성 탭(sheetside.js)
    cmSel();  // 댓글 탭이 열려 있으면 고른 칸의 스레드
    clearTimeout(renderSel.t); renderSel.t = setTimeout(() => history.replaceState(null, "", `#${encodeURIComponent(sh.id)}!${rangeName(g)}`), 300);  // 새로 고쳐도 같은 탭·범위
  }
  function clampRange(g) { return { r1: Math.max(0, Math.min(g.r1, G.rows - 1)), c1: Math.max(0, Math.min(g.c1, G.cols - 1)), r2: Math.max(0, Math.min(g.r2, G.rows - 1)), c2: Math.max(0, Math.min(g.c2, G.cols - 1)) }; }
  function renderTabs() {
    const cnt = (sid) => activeReqs().filter((q) => reqSlide(q) === sid).length;
    const tcS = (s) => (/^#[0-9a-f]{6}$/i.test(s.tabColor || "") ? ` style="box-shadow:inset 0 -3px 0 ${s.tabColor}"` : "");  // 탭 색 - 엑셀처럼 탭 아래 띠
    $("#tabs").innerHTML = S.deck.sheets.map((s, i) => `<button class="t${i === S.ti ? " on" : ""}${s.hidden ? " hid" : ""}" data-ti="${i}"${tcS(s)} title="${esc(s.name)} · id ${esc(s.id)}${s.hidden ? " · 숨긴 시트" : ""} - 두 번 클릭: 이름 바꾸기 · 오른쪽 클릭: 메뉴">${esc(s.name)}${cnt(s.id) ? `<span class="n">${cnt(s.id)}</span>` : ""}</button>`).join("")
      + `<button class="ib add" data-addtab="1" title="${theme() && (theme().pages || []).length ? "새 탭 · 테마 페이지 추가" : "새 탭"}">＋</button>`;
  }
  function renderToolState() {
    const sh = sheet(), own = cellObj(sh, key(S.cur.r, S.cur.c)), o = effCell(own), mx = selMix();  // 범위의 값이 서로 다르면(섞임) 켜짐·값을 보이지 않는다 - 속성 패널과 같은 판정
    NexaFormat.sync($("#tools"), { b: o.b && !mx("b"), i: o.i && !mx("i"), u: o.u && !mx("u"), s: o.strike && !mx("strike") });  // 공용 글자 서식 단추의 켜짐 표시
    $$('#tools [data-t="al"]').forEach((b) => b.classList.toggle("on", o.align === b.dataset.v && !mx("align")));
    $('#tools [data-t="wrap"]').classList.toggle("on", !!o.wrap && !mx("wrap"));
    $('#tools [data-t="merge"]').classList.toggle("on", !!mergeAt(sh, S.cur.r, S.cur.c));
    $('#tools [data-t="freeze"]').classList.toggle("on", !!sh.freeze);
    // #colorBar · #fillBar = 분리형 단추의 '마지막 색'(왼쪽 단추가 걸 색 - 워드 방식) · 지금 칸의 색은 ▾ 의 색 창에 표시된다
    fillFmtSel(o.fmt || "");
    { const ss = $("#sizeSel"), sv = String(o.size || defSize()); if (![...ss.options].some((x) => +x.value === +sv)) ss.innerHTML = NexaFormat.options(NexaFormat.SIZES, "", +sv); ss.value = sv; }  // 목록에 없는 크기도 보이게
    if ([...$("#fontSel").options].some((x) => x.value === (o.font || ""))) $("#fontSel").value = o.font || ""; else fillFontSel(o.font || "");
    for (const [sel, a] of [["#fmtSel", "fmt"], ["#sizeSel", "size"], ["#fontSel", "font"]]) {  // 섞인 목록은 고른 것 없이(빈 칸) - 고르면 범위 전부에 들어간다
      const el = $(sel), m = mx(a);
      if (m) el.selectedIndex = -1;
      el.toggleAttribute("data-mixed", m);
    }
    NexaFormat.syncSize($("#sizeSel"));  // 공용 크기 칸의 숫자 칸 맞춤(섞임이면 빈 칸)
    $('#tools [data-t="grid"]').classList.toggle("on", gridOn(sh));
    $('#tools [data-t="border"]').classList.toggle("on", !!o.bd && Object.keys(bdSides(o.bd)).length > 0);
    const ss = $("#styleSel"), names = Object.keys((theme() && theme().styles) || {});
    ss.hidden = !names.length; $("#styleSep").hidden = !names.length;
    if (names.length) {
      const opts = ["", ...names, ...(own.s && !names.includes(own.s) ? [own.s] : [])];
      const html = opts.map((n) => `<option value="${esc(n)}">${n ? esc(n) : "스타일 없음"}</option>`).join("");
      if (ss.dataset.h !== html) { ss.innerHTML = html; ss.dataset.h = html; }
      ss.value = own.s || "";
    }
  }
  const FMTS = [["", "일반"], ["0", "숫자 0"], ["#,##0", "#,##0 (천 단위)"], ["#,##0.00", "#,##0.00"], ["0.0", "0.0"], ["#,##0;[Red]-#,##0", "음수 빨강 #,##0"],
    ["0%", "0%"], ["0.0%", "0.0%"], ["₩#,##0", "통화 ₩#,##0"], ["₩#,##0;[Red]-₩#,##0", "통화 ₩ (음수 빨강)"], ['_-"₩"* #,##0_-;-"₩"* #,##0_-;_-"₩"* "-"_-;_-@_-', "회계 ₩"],
    ['_-* #,##0_-;-* #,##0_-;_-* "-"_-;_-@_-', "회계"], ["yyyy-mm-dd", "날짜 yyyy-mm-dd"], ["m/d", "짧은 날짜 m/d"], ['yyyy"년" m"월" d"일"', "긴 날짜 yyyy년 m월 d일"],
    ['yyyy"년" m"월" d"일" aaaa', "긴 날짜 + 요일"], ["yyyy-mm-dd h:mm", "날짜 시간"], ["h:mm", "시간 h:mm"], ["h:mm:ss", "시간 h:mm:ss"], ["[$-412]AM/PM h:mm", "시간 오전/오후 h:mm"],
    ["[h]:mm:ss", "경과 시간 [h]:mm:ss"], ["# ?/?", "분수 한 자리 # ?/?"], ["# ??/??", "분수 두 자리 # ??/??"], ["0.00E+00", "지수 0.00E+00"], ["@", "텍스트"]];  // 목록 데이터만 - 해석은 NexaNumFmt
  /** 표시 형식 빠른 단추 - pct·comma·inc(자릿수 늘림)·dec(줄임). 날짜·글 형식 칸은 건너뛴다(엑셀과 같다) */
  function bumpFmt(f, how) {
    if (/[ymdhs]/i.test(f.replace(/"[^"]*"/g, "")) || f === "@") return f;
    if (how === "pct") return "0%";
    if (how === "comma") return "#,##0" + ((/\.(0+)/.exec(f) || [])[0] || "");
    const base = f || "0", m = /^([^.;%]*)(\.(0+))?(%?)(.*)$/.exec(base.split(";")[0]);
    if (!m) return f;
    const dec = (m[3] || "").length, n = Math.max(0, dec + (how === "inc" ? 1 : -1));
    return (m[1] || "0") + (n ? "." + "0".repeat(n) : "") + m[4] + m[5];
  }
  function numFmt(how) {
    const sh = sheet(), first = effCell(sh.cells[key(S.cur.r, S.cur.c)]);
    let start = first.fmt || "";
    if (!start && (how === "inc" || how === "dec")) {  // 일반 - 지금 값의 소수 자릿수부터(엑셀과 같다)
      const v = first.v; const d = typeof v === "number" && !Number.isInteger(v) ? Math.min(10, (String(Number(v.toPrecision(15))).split(".")[1] || "").length) : 0;
      start = d ? "0." + "0".repeat(d) : "0";
    }
    const nf = bumpFmt(start, how);
    mutate(() => eachCell(S.sel, (r, c, k) => { const o = { ...cellObj(sh, k) }; const f2 = how === "pct" || how === "comma" ? nf : o.fmt ? bumpFmt(o.fmt, how) : nf; if (f2) o.fmt = f2; else delete o.fmt; putCell(sh, k, o); }));
  }
  /** 셀 서식(Ctrl+1) - 표시 형식·맞춤·글꼴·채우기를 한 창에서. 바꾼 칸만 고른 범위 모두에 */
  function formatDialog() {
    if (S.edit) endEdit(true);
    if (lockedIn(S.sel, "formatCells")) return;
    const o = effCell(sheet().cells[key(S.cur.r, S.cur.c)]);
    document.querySelectorAll(".fmtDlg").forEach((x) => x.remove());
    const dlg = document.createElement("div"); dlg.className = "fmtDlg";
    const opt = (v, cur, label) => `<option value="${esc(v)}"${v === (cur || "") ? " selected" : ""}>${esc(label)}</option>`;
    const sizes = NexaFormat.SIZES;
    dlg.innerHTML = `<b>셀 서식 - ${esc(sheet().name)}!${esc(rangeName(clampRange(S.sel)))}</b>
      <div class="sec"><h4>표시 형식</h4><div class="row"><select data-k="fmtp">${FMTS.map(([f, l]) => opt(f, FMTS.some(([x]) => x === (o.fmt || "")) ? o.fmt : "__", l)).join("")}<option value="__"${FMTS.some(([x]) => x === (o.fmt || "")) ? "" : " selected"}>직접 입력</option></select><input data-k="fmt" value="${esc(o.fmt || "")}" placeholder="예: #,##0.00 · 0.0% · yyyy-mm-dd · @"></div><div class="hint" data-k="prev"></div></div>
      <div class="sec"><h4>맞춤</h4><div class="row">가로 <select data-k="align">${opt("", o.align, "일반")}${opt("left", o.align, "왼쪽")}${opt("center", o.align, "가운데")}${opt("right", o.align, "오른쪽")}${opt("fill", o.align, "채우기")}${opt("justify", o.align, "양쪽 맞춤")}${opt("distributed", o.align, "균등 분할")}</select> 세로 <select data-k="valign">${opt("", o.valign, "아래")}${opt("middle", o.valign, "가운데")}${opt("top", o.valign, "위")}${opt("justify", o.valign, "양쪽 맞춤")}${opt("distributed", o.valign, "균등 분할")}</select><label><input type="checkbox" data-k="wrap"${o.wrap ? " checked" : ""}> 줄바꿈</label></div>
        <div class="row">들여쓰기 <input type="number" data-k="indent" min="0" max="15" step="1" value="${+o.indent || 0}" style="width:52px"> 글 회전 <input type="number" data-k="rot" min="-90" max="90" step="1" value="${+o.rot || 0}" style="width:58px" title="도 - 위로 + · 아래로 −">°<label><input type="checkbox" data-k="vert"${o.vert ? " checked" : ""}> 세로 쌓기</label><label><input type="checkbox" data-k="shrink"${o.shrink ? " checked" : ""}> 셀에 맞춤</label></div></div>
      <div class="sec"><h4>글꼴</h4><div class="row"><label><input type="checkbox" data-k="b"${o.b ? " checked" : ""}> <b>굵게</b></label><label><input type="checkbox" data-k="i"${o.i ? " checked" : ""}> <i>기울임</i></label><label><input type="checkbox" data-k="u"${o.u ? " checked" : ""}> <u>밑줄</u></label><label><input type="checkbox" data-k="strike"${o.strike ? " checked" : ""}> <s>취소선</s></label> 첨자 <select data-k="va">${opt("", o.va, "없음")}${opt("super", o.va, "위 첨자")}${opt("sub", o.va, "아래 첨자")}</select> 크기 ${NexaFormat.sizeHtml({ attr: 'data-k="size"', list: sizes, value: +(o.size || defSize()), title: "글자 크기(pt)", unit: "pt" })}</div>
        <div class="row">글자색 <input type="color" data-k="color" value="${esc(/^#[0-9a-f]{6}$/i.test(o.color || "") ? o.color : "#000000")}"><label><input type="checkbox" data-k="colorOn"${o.color ? " checked" : ""}> 지정</label> 채우기 <input type="color" data-k="fill" value="${esc(/^#[0-9a-f]{6}$/i.test(o.fill || "") ? o.fill : "#FFFFFF")}"><label><input type="checkbox" data-k="fillOn"${o.fill ? " checked" : ""}> 지정</label></div></div>
      <div class="sec"><h4>보호</h4><div class="row"><label><input type="checkbox" data-k="lock"${o.unlock ? "" : " checked"}> 잠금</label><label><input type="checkbox" data-k="hideF"${o.hideF ? " checked" : ""}> 수식 숨김</label><span class="hint">시트를 보호해야 효과가 있습니다(탭 오른쪽 메뉴 '시트 보호…')</span></div></div>
      <div class="acts"><span class="hint">Enter = 확인 · Esc = 닫기</span><span style="flex:1"></span><button class="chip sm" data-d="no">취소</button><button class="chip sm primary" data-d="ok">확인</button></div>`;
    document.body.appendChild(dlg);
    const g = (k) => dlg.querySelector(`[data-k="${k}"]`);
    const prev = () => { const f = g("fmt").value, v = typeof o.v === "number" ? o.v : 1234.5; g("prev").textContent = "보기: " + (f ? fmtNumber(v, f) : display({ v })); };
    g("fmtp").onchange = () => { if (g("fmtp").value !== "__") g("fmt").value = g("fmtp").value; prev(); };
    g("fmt").oninput = prev; prev();
    g("color").oninput = () => (g("colorOn").checked = true); g("fill").oninput = () => (g("fillOn").checked = true);
    // 글자색 · 채우기 - 브라우저 색 입력 대신 공용 색 창(표준 색 · 최근 쓴 색 · 직접 고르기 · 없음 = '지정' 끔). 대화 상자 위에 뜨게 z 를 준다
    for (const k of ["color", "fill"]) g(k).addEventListener("click", (e) => {
      if (!window.NexaColor) return;
      e.preventDefault();
      NexaColor.open(g(k), { value: g(k + "On").checked ? g(k).value.toLowerCase() : "", z: 120, groups: colorGroups(), lastKey: k === "fill" ? "cell" : "text", noneLabel: k === "fill" ? "채우기 없음" : "자동(지정 안 함)",
        onPick: (v) => { if (!dlg.isConnected) return; if (!v) { g(k + "On").checked = false; return; } if (/^#[0-9a-f]{6}$/i.test(v)) { g(k).value = v; g(k + "On").checked = true; } } });
    });
    const close = () => { if (window.NexaColor) NexaColor.close(); dlg.remove(); focusGrid(); };
    const ok = () => {
      const want = { fmt: g("fmt").value.trim() || undefined, align: g("align").value || undefined, valign: g("valign").value || undefined, wrap: g("wrap").checked || undefined,
        b: g("b").checked || undefined, i: g("i").checked || undefined, u: g("u").checked || undefined, strike: g("strike").checked || undefined,
        size: +g("size").value === defSize() ? undefined : +g("size").value, color: g("colorOn").checked ? g("color").value.toUpperCase() : undefined, fill: g("fillOn").checked ? g("fill").value.toUpperCase() : undefined,
        indent: Math.max(0, Math.min(15, Math.round(+g("indent").value || 0))) || undefined, rot: g("vert").checked ? undefined : Math.max(-90, Math.min(90, Math.round(+g("rot").value || 0))) || undefined, vert: g("vert").checked || undefined, shrink: g("shrink").checked || undefined, va: g("va").value || undefined, unlock: !g("lock").checked || undefined, hideF: g("hideF").checked || undefined };
      const have = { fmt: o.fmt || undefined, align: o.align || undefined, valign: o.valign || undefined, wrap: o.wrap || undefined, b: o.b || undefined, i: o.i || undefined, u: o.u ? true : undefined, strike: o.strike || undefined,
        size: o.size && +o.size !== defSize() ? +o.size : undefined, color: o.color ? String(o.color).toUpperCase() : undefined, fill: o.fill ? String(o.fill).toUpperCase() : undefined,
        indent: +o.indent || undefined, rot: +o.rot || undefined, vert: o.vert || undefined, shrink: o.shrink || undefined, va: o.va || undefined, unlock: o.unlock || undefined, hideF: o.hideF || undefined };
      const patch = {}; for (const k of Object.keys(want)) if (want[k] !== have[k]) patch[k] = want[k];
      if ("fill" in patch && (o.pat || o.grad)) Object.assign(patch, { pat: undefined, grad: undefined });  // 채우기를 바꾸면 가져온 무늬 · 그라데이션은 지운다(엑셀과 같다)
      close();
      if (Object.keys(patch).length) mutate(() => { const sh = sheet(); eachCell(S.sel, (r, c, k) => { const x = { ...cellObj(sh, k), ...patch }; for (const kk of Object.keys(patch)) if (patch[kk] === undefined) { const st = styleOf(x.s); if (st && st[kk]) x[kk] = kk === "size" ? defSize() : false; else delete x[kk]; } putCell(sh, k, x); }); });
    };
    dlg.addEventListener("click", (e) => { const b = e.target.closest("[data-d]"); if (b) (b.dataset.d === "ok" ? ok : close)(); });
    dlg.addEventListener("keydown", (e) => { e.stopPropagation(); if (e.key === "Escape") close(); if (e.key === "Enter" && e.target.tagName !== "SELECT") { e.preventDefault(); ok(); } });
    g("fmt").focus();
  }
  /** 하이퍼링크 넣기(Ctrl+K) - 칸에 =HYPERLINK(주소, 보일 글) 수식(Ctrl+클릭으로 이동) */
  // 확인·입력은 공용 대화 상자(nexa-dialog.js - 세 편집기 같은 모양). 물음이 떠 있는 사이 문서가 밖에서 바뀌었으면(다시 읽기) 그만둔다 - 낡은 문서에 쓰지 않게
  const ask = (t, v, o) => NexaDialog.prompt(t, v, o), sure = (t, o) => NexaDialog.confirm(t, o);
  const sameDoc = (d0) => S.deck === d0 || (toast("그 사이 문서가 밖에서 바뀌어 그만두었습니다 - 다시 해 주세요", 4000), false);
  async function insertLink() {
    if (S.edit) endEdit(true);
    const d0 = S.deck;
    const sh = sheet(), k = key(S.cur.r, S.cur.c), o = cellObj(sh, k);
    const m = o.f && /^=HYPERLINK\(\s*"((?:[^"]|"")*)"\s*(?:,\s*"((?:[^"]|"")*)")?\s*\)$/i.exec(o.f);
    if (!m) { cellLink(); return; }  // HYPERLINK() 수식 칸이 아니면 칸 링크(셀 키 link - 엑셀 <hyperlink>와 오간다)
    const addr = await ask("링크 주소 - https://… · #탭!A1 · #A1 · mailto:…", m ? m[1].replace(/""/g, '"') : "", { title: "링크" }); if (addr == null || !sameDoc(d0)) return;
    if (!addr.trim()) { if (m) mutate(() => { const x = { ...cellObj(sh, k) }; delete x.f; x.v = m[2] ? m[2].replace(/""/g, '"') : ""; putCell(sh, k, x); }); return; }
    const cur = m ? (m[2] || "").replace(/""/g, '"') : String(display(effCell(sh.cells[k])) || "");
    const text = await ask("보일 글", cur || addr.trim(), { title: "링크" }); if (text == null || !sameDoc(d0)) return;
    const q = (t) => '"' + t.replace(/"/g, '""') + '"';
    mutate(() => { const x = { ...cellObj(sh, k) }; delete x.v; x.f = `=HYPERLINK(${q(addr.trim())}${text && text !== addr.trim() ? ", " + q(text) : ""})`; putCell(sh, k, x); recalc(); });
  }
  /** 칸 링크 넣기 · 고치기 · 지우기(Ctrl+K · 오른쪽 메뉴 '링크…') - 셀 키 link(https://… · mailto:… · #탭!A1 · #A1 · #이름). 주소를 비우면 고른 범위의 링크를 지운다.
   *  빈 칸이면 보일 글도 묻는다. 고른 범위 모두에 같은 링크(엑셀과 같다) */
  async function cellLink() {
    const d0 = S.deck, sh = sheet(), g = clampRange(S.sel), o = cellObj(sh, key(S.cur.r, S.cur.c));
    const addr = await ask("링크 주소 - https://… · mailto:… · #탭!A1 · #A1 · #이름 (비우면 링크를 지웁니다)", o.link || "", { title: "링크" }); if (addr == null || !sameDoc(d0)) return;
    const u = addr.trim();
    if (!u) { mutate(() => eachCell(g, (r, c, k) => { const x = { ...cellObj(sh, k) }; if (x.link) { delete x.link; delete x.linkTip; putCell(sh, k, x); } })); return; }
    const empty = o.v == null || o.v === "", text = empty && !o.f ? await ask("보일 글", u, { title: "링크" }) : null; if (empty && !o.f && (text == null || !sameDoc(d0))) return;
    mutate(() => eachCell(g, (r, c, k) => { const x = { ...cellObj(sh, k), link: u }; if (r === S.cur.r && c === S.cur.c && text) x.v = text; putCell(sh, k, x); }));
  }
  function fillFmtSel(cur) {
    const list = FMTS.some(([f]) => f === cur) ? FMTS : [...FMTS, [cur, cur]];
    $("#fmtSel").innerHTML = list.map(([f, l]) => `<option value="${esc(f)}">${esc(l)}</option>`).join("") + `<option value="__custom">직접 입력…</option>`;
    $("#fmtSel").value = cur;
  }
  /** 요청 표시 - 끝나지 않은 요청의 범위를 점선 상자 + 번호로 */
  function renderMarks() {
    const sh = sheet(); const html = [];
    activeReqs().filter((q) => q.slide === sh.id && q.range).forEach((q) => {
      const g = parseRange(q.range); if (!g) return;
      const gc = clampRange(g), R = rectOf(gc);
      const tag = q.status === "working" ? `${RQ ? RQ.agentName() : "AI"} 처리 중` : ST[q.status] || "요청";  // AI 가 처리 중인 범위 - 사람이 같은 곳을 고치기 전에 알 수 있게
      html.push(`<div class="ov reqBox ${esc(q.status)}" data-pin="${gc.r1},${gc.c1},${gc.r2},${gc.c2}" style="left:${R.x}px;top:${R.y}px;width:${R.w + 1}px;height:${R.h + 1}px"><span class="reqTag">${esc(tag)}</span></div>`);
    });
    if (AI.hl) AI.hl.cells.filter((c) => c.tab === sh.id).forEach((c, k) => {  // AI 가 바꾼 셀 - 초록 테두리
      const p = parseRef(c.key); if (!p) return;
      const m = clampRange(mergeAt(sh, p.r, p.c) || { r1: p.r, c1: p.c, r2: p.r, c2: p.c }), R = rectOf(m);
      html.push(`<div class="ov aiCell" data-pin="${m.r1},${m.c1},${m.r2},${m.c2}" style="left:${R.x}px;top:${R.y}px;width:${R.w + 1}px;height:${R.h + 1}px">${k ? "" : '<span class="aiTag">AI 변경</span>'}</div>`);
    });
    renderRefBoxes();  // 수식 편집 중 참조 테두리 - 격자를 다시 그려도 그대로
    if (LIVE) for (const x of LIVE.others()) {  // 함께 보는 사람(동시 편집 2단계) - 다른 창이 고른 범위에 그 창 색 테두리·이름
      if (!x.where || x.where.tab !== sh.id) continue;
      const g = parseRange(x.where.range); if (!g) continue;
      const gc = clampRange(g), R = rectOf(gc);
      html.push(`<div class="ov presBox" data-pin="${gc.r1},${gc.c1},${gc.r2},${gc.c2}" style="left:${R.x}px;top:${R.y}px;width:${R.w + 1}px;height:${R.h + 1}px;border-color:${esc(x.color)}"><span class="presTag" style="background:${esc(x.color)}">${esc(x.user || "다른 창")}${x.editing ? " · 입력 중" : ""}</span></div>`);
    }
    $("#marks").innerHTML = html.join("");
    placePins();
  }
  function scrollIntoView(r, c) {
    const W = $("#gridWrap"), sh = sheet(), fz = effFz(sh);
    const topFix = G.rowY[fz.r] || HH, leftFix = G.colX[fz.c] || HW;
    const x1 = G.colX[c], x2 = G.colX[c + 1], y1 = G.rowY[r], y2 = G.rowY[r + 1];
    const vw = W.clientWidth / Z, vh = W.clientHeight / Z, L = sx(), T = sy();  // 격자 좌표로
    if (c >= fz.c) { if (x1 - L < leftFix) W.scrollLeft = (x1 - leftFix) * Z; else if (x2 - L > vw) W.scrollLeft = (x2 - vw + 2) * Z; }
    if (r >= fz.r) { if (y1 - T < topFix) W.scrollTop = (y1 - topFix) * Z; else if (y2 - T > vh) W.scrollTop = (y2 - vh + 2) * Z; }
    // 가상 스크롤 - 그 행이 그린 범위 밖이면 바로 다시 그린다. scroll 이벤트는 다음 화면 그리기 때 오는데, 창이 가려졌거나 바쁘면 오지 않아 간 자리가 빈 채로 남았다
    if (G.rows > VIRT && G.win && (r < G.win[0] || r > G.win[1])) { renderGrid(true); renderSel(); }  // 스크롤로 다시 그리기 - 사전 결과(G.preps)를 다시 쓴다
  }

  // ---------------------------------------------------------------- 선택·이동
  function selectRange(g, quiet) {
    const sh = S.deck ? sheet() : null;
    S.sel = sh ? expandForMerges(sh, g) : g; S.anchor = { r: g.r1, c: g.c1 }; S.cur = { r: g.r1, c: g.c1 };
    if (!quiet) { renderSel(); scrollIntoView(S.cur.r, S.cur.c); }
  }
  function selectCell(r, c, extend) {
    r = Math.max(0, Math.min(r, G.rows - 1)); c = Math.max(0, Math.min(c, G.cols - 1));
    const sh = sheet();
    if (extend) {
      S.sel = expandForMerges(sh, { r1: Math.min(S.anchor.r, r), c1: Math.min(S.anchor.c, c), r2: Math.max(S.anchor.r, r), c2: Math.max(S.anchor.c, c) });
      S.ext = { r, c };
    } else {
      const m = mergeAt(sh, r, c); if (m) { r = m.r1; c = m.c1; }
      S.cur = { r, c }; S.anchor = { r, c }; S.ext = null;
      S.sel = m ? { ...m } : { r1: r, c1: c, r2: r, c2: c };
    }
    renderSel(); scrollIntoView(extend ? r : S.cur.r, extend ? c : S.cur.c);
  }
  /** 값·수식이 있는 마지막 행·마지막 열(엑셀 Ctrl+End) */
  function lastCell(sh) { let r = 0, c = 0; for (const [k, raw] of Object.entries(sh.cells)) { const v = cellVal(sh, k); if (v == null || v === "") continue; const p = parseRef(k); if (p) { r = Math.max(r, p.r); c = Math.max(c, p.c); } } return { r: Math.min(r, G.rows - 1), c: Math.min(c, G.cols - 1) }; }
  function move(dr, dc, extend, jump) {
    const sh = sheet();
    let { r, c } = extend && S.ext ? S.ext : S.cur;
    if (!extend) { const m = mergeAt(sh, r, c); if (m) { if (dr > 0) r = m.r2; if (dc > 0) c = m.c2; } }
    if (jump) {  // Ctrl+화살표 - 데이터 덩어리의 끝으로
      const filled = (rr, cc) => cellVal(sh, key(rr, cc)) != null && cellVal(sh, key(rr, cc)) !== "";
      const inb = (rr, cc) => rr >= 0 && cc >= 0 && rr < G.rows && cc < G.cols;
      if (!inb(r + dr, c + dc)) { /* 끝 */ }
      else if (filled(r, c) && filled(r + dr, c + dc)) { while (inb(r + dr, c + dc) && filled(r + dr, c + dc)) { r += dr; c += dc; } }
      else { r += dr; c += dc; while (inb(r + dr, c + dc) && !filled(r, c)) { r += dr; c += dc; } }
    } else { r += dr; c += dc; }
    while (dr && r > 0 && r < G.rows - 1 && rowHidden(sh, r)) r += dr > 0 ? 1 : -1;  // 숨긴 행·열은 건너뛴다
    while (dc && c > 0 && c < G.cols - 1 && colHidden(sh, c)) c += dc > 0 ? 1 : -1;
    selectCell(r, c, extend);
  }
  /** Enter·Tab 이동 - 범위가 골라져 있으면 그 안에서 돈다 */
  function advance(dr, dc) {
    const g = S.sel;
    if (g.r1 === g.r2 && g.c1 === g.c2 || rangeName(g) === rangeName(mergeAt(sheet(), S.cur.r, S.cur.c) || { r1: -1, c1: 0, r2: -1, c2: 0 })) { move(dr, dc); return; }
    let { r, c } = S.cur;
    if (dc) { c += dc; if (c > g.c2) { c = g.c1; r = r + 1 > g.r2 ? g.r1 : r + 1; } if (c < g.c1) { c = g.c2; r = r - 1 < g.r1 ? g.r2 : r - 1; } }
    else { r += dr; if (r > g.r2) { r = g.r1; c = c + 1 > g.c2 ? g.c1 : c + 1; } if (r < g.r1) { r = g.r2; c = c - 1 < g.c1 ? g.c2 : c - 1; } }
    S.cur = { r, c }; renderSel(); scrollIntoView(r, c);
  }

  // ---------------------------------------------------------------- 셀 입력칸 - 늘 초점을 갖는 textarea(한글 입력기 조합이 첫 글자부터 들어가게). 편집 중이 아니면 보이지 않는다
  const ED = () => $("#editor");
  function placeEditor() {
    const sh = sheet(), m = mergeAt(sh, S.cur.r, S.cur.c) || { r1: S.cur.r, c1: S.cur.c, r2: S.cur.r, c2: S.cur.c };
    const R = rectOf(m), e = ED(), P = $("#edPane");
    if (P) P.dataset.q = drawQ(m.r1, m.c1, frz());  // 틀 고정 - 칸이 든 사분면 층(sticky)으로: 고정 칸을 고치다 스크롤해도 제자리. 칸은 옮기지 않는다(초점 · 한글 조합 유지)
    Object.assign(e.style, { left: R.x - 1 + "px", top: R.y - 1 + "px", minWidth: R.w + 3 + "px", width: R.w + 3 + "px", height: Math.max(R.h + 3, 26) + "px" });
    if (S.edit) {
      const o = effCell(sh.cells[key(S.cur.r, S.cur.c)]);
      e.style.fontWeight = o.b ? "700" : ""; e.style.fontStyle = o.i ? "italic" : ""; e.style.fontSize = (o.size || defSize()) + "pt";
      e.style.fontFamily = cellFamily(o) || $("#grid").style.fontFamily;
      e.style.width = "1px"; e.style.width = Math.max(R.w + 3, Math.min(e.scrollWidth + 8, 640)) + "px";
      e.style.height = "1px"; e.style.height = Math.max(R.h + 3, e.scrollHeight + 2) + "px";
    }
    fmlHl();
  }
  function focusGrid() { const e = ED(); if (document.activeElement !== e) e.focus({ preventScroll: true }); }
  function startEdit(mode, text) {
    if (lockedIn({ r1: S.cur.r, c1: S.cur.c, r2: S.cur.r, c2: S.cur.c })) { ED().value = ""; return; }  // 보호된 시트의 잠긴 칸
    const sh = sheet(), k = key(S.cur.r, S.cur.c);
    S.edit = { r: S.cur.r, c: S.cur.c, mode, orig: rawText(sh, k) };
    if (FOPT) fillOptHide();  // 무엇인가 입력하면 자동 채우기 옵션 단추는 사라진다(엑셀과 같다)
    const e = ED(); e.classList.add("on"); { const H = $("#fillHandle"); if (H) H.hidden = true; }  // 편집 중에는 채우기 핸들을 감춘다(renderSel 의 H.hidden = !!S.edit 와 같게 - 다시 그리기 전에도)
    if (text !== undefined) e.value = text; else e.value = S.edit.orig;
    focusGrid(); const n = e.value.length; e.setSelectionRange(n, n);
    placeEditor(); $("#fxIn").value = e.value;
  }
  function endEdit(commit, sure) {  // sure = Enter · Tab 으로 확정 - 글이 같아도 한도 밖 참조 표지(PG-232) 칸이면 넣어 표지를 푼다(다른 칸 누르기 · 초점 잃음 · 화살표 · 탭 전환 · 저장은 표지 유지)
    if (!S.edit) return;
    const e = ED(), { r, c, orig } = S.edit, text = commit && e.value !== orig ? typedText(e.value) : e.value;  // 고친 글만(그대로 Enter 한 옛 글 칸은 건드리지 않는다)
    S.edit = null; e.classList.remove("on"); e.value = ""; fmlHl();
    if (commit && (text !== orig || (sure && farAt(sheet(), key(r, c))))) { mutate(() => { const sh = sheet(); setInput(sh, key(r, c), text); growSize(sh, r, c); if (window.NexaSheetX && NexaSheetX.tableGrow) NexaSheetX.tableGrow(sh, r, c, text); }); dvAfter(r, c, text); }
    else renderSel();
  }
  /** 넣은 값이 데이터 유효성에 맞지 않으면(sheetx.js dvVerdict) - 중지 = 되돌리고 그 칸을 다시 고치게 · 경고 = 계속할지 묻고 아니면 되돌림 · 정보 = 알리기만 */
  function dvAfter(r, c, text) {
    const v = window.NexaSheetX && NexaSheetX.dvVerdict ? NexaSheetX.dvVerdict(r, c) : null; if (!v) return;
    const id0 = S.id, ti = S.ti;  // 같은 문서인지는 id 로 - undo() 가 S.deck 을 새 객체로 바꾸므로(NexaDoc.history apply) 객체로 견주면 '중지' 의 다시 고치기가 늘 건너뛰어졌다
    if (v.style === "stop") { undo(); toast(`${v.title} - ${v.text}`, 4000); setTimeout(() => { if (S.id !== id0 || S.ti !== ti || S.edit) return; selectCell(r, c); startEdit("edit", text); }, 0); return; }
    if (v.style === "warning") { sure(`${v.text}\n\n계속할까요?`, { title: v.title, ok: "예", cancel: "아니요" }).then((yes) => { if (!yes && S.id === id0 && S.ti === ti) { undo(); selectCell(r, c); } }); return; }
    toast(`${v.title} - ${v.text}`, 4000);
  }
  function growSize(sh, r, c) {
    const d = dims(sh); if (r < d.rows && c < d.cols) return;
    sh.size = { rows: Math.max(d.rows, r + 1), cols: Math.max(d.cols, c + 1) };
  }
  // ---- 개체(그림 · 도형 · 글 상자 · 차트)가 격자 밖으로 나가면 행 · 열을 늘린다 - 순수 계산은 drawNeed(sheet_pic_ux_check.js 가 떼어 시험)
  const SHEET_MAX = { rows: 1048576, cols: 16384 };  // 엑셀 한 장의 최대 행 · 열
  /** 개체 끝이 든 칸 + 여유(아래 2행 · 오른쪽 1열)까지 덮는 격자 크기 → { rows, cols, over }(over = 한도 max 에 걸려 다 덮지 못함).
   *  p = 매인 칸 {r, c} · d = 개체(dx · dy · w · h - 선 · 화살표는 0 도 그대로 · 나머지는 그리기와 같은 기본 120 × 60 · 차트 480 × 288) · colW(c) · rowH(r) = 열 너비 · 행 높이(px · 숨김 0) */
  function drawNeed(p, d, colW, rowH, max) {
    const ln = d.type === "shape" && (d.shape === "line" || d.shape === "arrow"), ch = d.type === "chart";
    const w = ln ? Math.max(0, +d.w || 0) : Math.max(ch ? 40 : 1, +d.w || (ch ? 480 : 120)), h = ln ? Math.max(0, +d.h || 0) : Math.max(ch ? 40 : 1, +d.h || (ch ? 288 : 60));
    const walk = (i, px, size, n) => { while (px > size(i) && i < n - 1) { px -= size(i); i++; } return i; };  // 칸 i 의 왼쪽(위)에서 px 떨어진 끝이 든 칸 - 경계에 딱 닿으면 그 칸
    const r = walk(p.r, Math.max(0, (+d.dy || 0) + h), rowH, max.rows), c = walk(p.c, Math.max(0, (+d.dx || 0) + w), colW, max.cols);
    const R = r + 1 + 2, C = c + 1 + 1;
    return { rows: Math.min(max.rows, R), cols: Math.min(max.cols, C), over: R > max.rows || C > max.cols };
  }
  /** 개체 ids(없으면 모두)의 끝 + 여유까지 문서 격자(size)를 늘린다 - 개체를 넣기 · 옮기기 · 크기 바꾸기 하는 mutate 안에서 불러 실행 취소 한 단계로. 한도에 걸리면 알림 */
  function growDraws(sh, ids) {
    const want = ids ? new Set([...ids].map(String)) : null; let over = false;
    for (const [i, d] of (sh.drawings || []).entries()) {
      if (!d || (want && !want.has(drawId(d, i)))) continue;
      const p = parseRef(d.at || "A1"); if (!p) continue;
      const n = drawNeed(p, d, (c) => colW(sh, c), (r) => rowH(sh, r), SHEET_MAX);
      growSize(sh, n.rows - 1, n.cols - 1); if (n.over) over = true;
    }
    if (over) toast(`개체가 시트 한도(행 ${SHEET_MAX.rows.toLocaleString()} · 열 ${SHEET_MAX.cols.toLocaleString()})를 넘어 끝까지 행 · 열을 늘리지 못했습니다`, 4000);
  }
  /** 화면에 그릴 격자 크기 - dims 에 개체 끝 + 여유를 더한다(문서를 고치지 않는다: 이미 격자 밖으로 나간 그림 · 가져온 XLSX 그림이 가려지지 않게) */
  function viewDims(sh) {
    let { rows, cols } = dims(sh);
    for (const d of sh.drawings || []) {
      const p = d && parseRef(d.at || "A1"); if (!p) continue;
      const n = drawNeed(p, d, (c) => colW(sh, c), (r) => rowH(sh, r), SHEET_MAX); rows = Math.max(rows, n.rows); cols = Math.max(cols, n.cols);
    }
    return { rows, cols };
  }
  // ---------------------------------------------------------------- 수식 편집 중 칸 · 범위 고르기(Excel point 모드 - 순수 규칙은 sheetpoint.js NexaSheetPoint)
  // 편집 글을 받는 입력칸 = 수식 입력줄에 초점이 있으면 입력줄, 아니면 칸 안 편집기. 넣은 참조는 S.edit.point {s, e, text, a, b, kind} 로 기억한다
  // (글이 그대로이고 커서가 그 참조 바로 뒤일 때만 살아 있다 - 연산자를 치거나 커서를 옮기면 저절로 끝난다)
  const PT = () => window.NexaSheetPoint;
  const edIn = () => document.activeElement === $("#fxIn") ? $("#fxIn") : ED();
  function ptLive() { const el = edIn(), p = S.edit && S.edit.point; return !!(p && PT() && PT().pointLive(p, el.value, el.selectionStart, el.selectionEnd)); }
  /** 지금 칸 · 머리를 누르면(화살표를 누르면) 참조를 넣는가 */
  function canPoint() { if (!S.edit || !PT()) return false; const el = edIn(); return ptLive() || PT().canRef(el.value, el.selectionStart, el.selectionEnd); }
  /** 칸을 누르면 바꿀 참조(Excel - 캐럿이 참조 바로 뒤 · 안 · 참조를 골라 둔 채) - sheetpoint refAt. point 가 살아 있으면 그쪽 규칙이라 null */
  function refHit() { if (!S.edit || !PT() || !PT().refAt || ptLive()) return null; const el = edIn(); return PT().refAt(el.value, el.selectionStart, el.selectionEnd); }
  /** 마우스로 칸 · 머리를 누르면 참조를 넣거나 바꾸는가 - 화살표(pointKey)는 canPoint 만(참조 뒤의 화살표는 전과 같이 확정 이동 · 캐럿 이동) */
  function canPointClick() { return canPoint() || !!refHit(); }
  /** 편집 글을 바꾸고 커서를 놓는다 - 입력칸 둘(칸 안 · 입력줄)을 같은 글로 */
  function edSet(text, pos) {
    const el = edIn(), e = ED(), fx = $("#fxIn");
    e.value = text; fx.value = text; el.setSelectionRange(pos, pos);
    placeEditor();
    if (window.NexaSheetX && NexaSheetX.acSync) NexaSheetX.acSync();  // input 이벤트가 나지 않는 길(참조 넣기 · F4) - 인수 도움말 · 후보를 지금 글에 맞춘다(sheetx.js)
  }
  /** 참조 넣기 · 바꾸기 - a · b = 누른 점과 끄는 끝({r, c}) · kind cell | col | row · how insert | replace | extend | comma(sheetpoint clickHow) */
  function pointRef(a, b, kind, how) {
    const el = edIn(), sh = sheet(), p = S.edit.point;
    if (how === "extend") a = p.a;
    let g = PT().span(a, b);
    if (kind === "cell") { const m = mergeAt(sh, g.r1, g.c1); if (m && m.r1 <= g.r1 && m.c1 <= g.c1 && m.r2 >= g.r2 && m.c2 >= g.c2) g = { r1: m.r1, c1: m.c1, r2: m.r1, c2: m.c1 }; else if (g.r1 !== g.r2 || g.c1 !== g.c2) g = expandForMerges(sh, g); }  // 병합 칸 하나 = 왼쪽 위 칸 · 범위가 병합에 걸치면 병합 전체(선택과 같다)
    const ref = PT().refName(g, kind), r = PT().place(el.value, el.selectionStart, el.selectionEnd, ref, p, how === "extend" ? "replace" : how);
    S.edit.point = { s: r.s, e: r.e, text: r.text, a, b, kind };
    edSet(r.text, r.e);
  }
  /** 범위 찾기(Excel Range Finder) - 편집 중 색 상자의 변(옮기기)이나 모서리(크기)를 누르면 끄는 동안 그 상자의 참조 한 곳(fmlRefs 의 s..e)을 실시간으로 바꾼다.
   *  옮기기 = 누른 칸에서 지금 칸까지의 이동량(sheetpoint rfMove) · 크기 = 잡은 모서리를 지금 칸으로(rfSize). 초점 · 편집은 그대로 · Esc = 끌기만 취소(원래 글) · 놓으면 그 글로(편집 계속) */
  function startRangeFinder(e, hdl) {
    const box = hdl.closest(".rf"), el = fmlEl(); if (!S.edit || !PT() || !box || !el) return false;
    const refs = fmlRefs(el.value), ref = refs[+box.dataset.ri]; if (!ref) return false;
    e.preventDefault(); e.stopPropagation();
    const text0 = el.value, c0 = [el.selectionStart, el.selectionEnd], tok = text0.slice(ref.s, ref.e), corner = hdl.dataset.rfc || "";
    if (!PT().rfParse(tok)) return true;
    const cur = corner ? (corner === "nw" || corner === "se" ? "nwse-resize" : "nesw-resize") : "move";
    document.body.classList.add("rfDrag"); document.body.style.cursor = cur;
    const cellAt = (x, y) => { const t = document.elementFromPoint(x, y), d = t && t.closest("td[data-r]"); return d ? { r: +d.dataset.r, c: +d.dataset.c } : null; };  // 칸 위만(머리 위는 건너뜀) - 틀 고정 · 확대율은 elementFromPoint 가 실제 자리로
    const from = cellAt(e.clientX, e.clientY) || { r: ref.g.r1, c: ref.g.c1 };
    S.edit.point = null; let last = tok;
    const onMove = (ev) => {
      if (ev.buttons === 0) { onUp(); return; }
      const at = cellAt(ev.clientX, ev.clientY); if (!at || !S.edit) return;
      const nt = corner ? PT().rfSize(tok, corner, at.r, at.c, G.rows, G.cols) : PT().rfMove(tok, at.r - from.r, at.c - from.c, G.rows, G.cols);
      if (!nt || nt === last) return; last = nt;
      const r = PT().rfApply(text0, ref.s, ref.e, nt); edSet(r.text, r.caret);
    };
    const end = () => { removeEventListener("mousemove", onMove, true); removeEventListener("mouseup", onUp, true); removeEventListener("keydown", onKey, true); document.body.classList.remove("rfDrag"); document.body.style.cursor = ""; };
    const onUp = () => { end(); fmlHl(); };
    const onKey = (ev) => { if (ev.key !== "Escape") return; ev.preventDefault(); ev.stopImmediatePropagation(); end(); if (S.edit) { edSet(text0, c0[1]); edIn().setSelectionRange(c0[0], c0[1]); } fmlHl(); };  // 끌기만 취소(편집 취소는 아님)
    addEventListener("mousemove", onMove, true); addEventListener("mouseup", onUp, true); addEventListener("keydown", onKey, true);
    return true;
  }
  /** 수식 편집 중 화살표(Excel point) - 칸 안 편집기의 '입력' 상태에서 참조를 받을 수 있는 자리이거나 point 가 살아 있을 때. 처리했으면 true */
  function pointKey(e) {
    const dr = e.key === "ArrowDown" ? 1 : e.key === "ArrowUp" ? -1 : 0, dc = e.key === "ArrowRight" ? 1 : e.key === "ArrowLeft" ? -1 : 0;
    if (!dr && !dc || e.altKey || !canPoint()) return false;
    const live = ptLive(); if (!live && S.edit.mode !== "enter") return false;  // F2 '편집' 상태의 화살표는 커서 이동(Excel 과 같다)
    const sh = sheet(), p = S.edit.point, hid = (ax, i) => ax === "r" ? rowHidden(sh, i) : colHidden(sh, i);
    const m = live ? null : mergeAt(sh, S.edit.r, S.edit.c);  // 병합 칸을 고치는 중 - 아래 · 오른쪽은 병합 끝에서 한 걸음(move 와 같다)
    const from = live ? p.b : { r: m && dr > 0 ? m.r2 : S.edit.r, c: m && dc > 0 ? m.c2 : S.edit.c };
    const to = PT().step(from, dr, dc, G.rows, G.cols, hid);  // 열 · 행 전체 참조(b = 0행 · 0열)에서 움직이면 칸 참조가 된다
    e.preventDefault();
    if (live && e.shiftKey) pointRef(p.a, to, "cell", "replace");
    else pointRef(to, to, "cell", live ? "replace" : "insert");
    scrollIntoView(to.r, to.c);
    return true;
  }
  /** F4 - 커서가 닿은 참조(앞 · 안 · 뒤) 또는 고른 글에 걸친 참조 모두의 절대/상대 순환(A1 → $A$1 → A$1 → $A1). point 가 살아 있으면 바뀐 참조로 이어 간다 */
  function pointF4(el) {
    const live = ptLive(), r = PT() && PT().cycleAbs(el.value, el.selectionStart, el.selectionEnd); if (!r) return;
    if (live && !r.sel) S.edit.point = { ...S.edit.point, s: r.s, e: r.e, text: r.text };
    edSet(r.text, r.e);
    if (r.sel) { edIn().setSelectionRange(r.s, r.e); fmlHl(); }  // 골라 둔 글이면 바뀐 구간을 다시 고른다(Excel - 선택 안의 참조 모두)
  }
  /** 입력한 글 → 넣을 글: + · - 로 시작한 수식(참조 · 함수가 든)은 = 를 붙인다(Excel 과 같다 - -A1 → =-A1) */
  const typedText = (t) => (PT() ? PT().asTyped(t, !!parseNumberText(String(t || "").trim())) : t);
  function insertRef(text) { const e = ED(), s = e.selectionStart, t = e.selectionEnd; e.value = e.value.slice(0, s) + text + e.value.slice(t); const n = s + text.length; e.setSelectionRange(n, n); S.edit.mode = "edit"; placeEditor(); $("#fxIn").value = e.value; }

  // ---------------------------------------------------------------- 수식 참조 표시(엑셀처럼) · 고른 조각 계산(F9)
  // 편집 중인 수식의 참조마다 색을 정해(같은 참조는 같은 색) 격자에는 그 범위에 색 테두리(#refMarks), 편집 칸·수식 줄에는 같은 색 글자를 입힌다.
  // 글자 색은 입력 칸 글자를 투명하게 하고 바로 아래 같은 글꼴·여백의 거울(#edHl·#fxHl)이 색 글자를 그린다.
  const REF_COLORS = ["#2F6FDB", "#D93025", "#8E44AD", "#188038", "#C26401", "#00838F", "#C2185B", "#6D4C41"];
  const REF_RE = /(?<![\w.$ㄱ-힝])(?:('(?:[^']|'')+'|[A-Za-z_ㄱ-힝][\w.ㄱ-힝]*)!)?(\$?[A-Za-z]{1,3}\$?\d+(?::\$?[A-Za-z]{1,3}\$?\d+)?|\$?[A-Za-z]{1,3}:\$?[A-Za-z]{1,3}|\$?\d+:\$?\d+)(?![\w(!ㄱ-힝])/g;
  const fx$ = () => $("#fxIn");
  /** 지금 편집 중인 수식 입력 칸(셀 편집 칸 · 수식 줄) - 없으면 null */
  function fmlEl() { if (S.edit) return document.activeElement === fx$() ? fx$() : ED(); return document.activeElement === fx$() ? fx$() : null; }
  /** 수식 글 → 참조 [{s, e, tab(탭 id), g, color}] - 글 상수("…") 안은 건너뛴다. 없는 탭 이름은 뺀다 */
  function fmlRefs(text) {
    if (!text || !(text[0] === "=" || (S.edit && /^[+\-]/.test(text))) || !S.deck) return [];  // + · - 로 시작한 입력도 편집 중에는 수식(Excel - 확정 때 = 가 붙는다 typedText)
    const masked = text.replace(/"(?:[^"]|"")*"?/g, (m) => " ".repeat(m.length));
    const out = [], colors = new Map(); let m; REF_RE.lastIndex = 0;
    while ((m = REF_RE.exec(masked))) {
      const [all, sn, body] = m; let tab = sheet().id;
      if (sn) { const nm = sn.replace(/^'|'$/g, "").replace(/''/g, "'").toLowerCase(); const t = S.deck.sheets.find((x) => String(x.name).toLowerCase() === nm); if (!t) continue; tab = t.id; }
      const b = body.replace(/\$/g, "").toUpperCase(); let g;
      if (/^[A-Z]+:[A-Z]+$/.test(b)) { const [x, y] = b.split(":").map(colIndex); g = { r1: 0, r2: G.rows - 1, c1: Math.min(x, y), c2: Math.max(x, y) }; }
      else if (/^\d+:\d+$/.test(b)) { const [x, y] = b.split(":").map((n) => +n - 1); g = { r1: Math.min(x, y), r2: Math.max(x, y), c1: 0, c2: G.cols - 1 }; }
      else g = parseRange(b);
      if (!g) continue;
      const id = tab + "!" + rangeName(g); if (!colors.has(id)) colors.set(id, REF_COLORS[colors.size % REF_COLORS.length]);
      out.push({ s: m.index, e: m.index + all.length, tab, g, color: colors.get(id) });
    }
    return out;
  }
  function renderRefBoxes(refs) {
    const box = $("#refMarks"); if (!box || !S.deck) return;
    if (!refs) { const el = fmlEl(); refs = el ? fmlRefs(el.value) : []; }
    const sh = sheet(), seen = new Set();
    // 범위 찾기(Excel Range Finder) - 편집 중(S.edit)이면 상자의 변(data-rfe · 끌면 옮기기)과 네 모서리(data-rfc · 끌면 크기)만 마우스를 받는다(#refMarks.rfOn). 안쪽은 지나가 아래 칸(point)이 눌린다
    // data-ri = fmlRefs 차례(그 수식 글 구간 s..e) - 같은 참조가 두 번이면 상자는 먼저 나온 것 하나(아래 seen)
    box.classList.toggle("rfOn", !!S.edit);
    box.innerHTML = refs.map((r, i) => [r, i]).filter(([r]) => r.tab === sh.id).map(([r, i]) => {
      const g = clampRange(r.g), id = rangeName(g) + r.color; if (seen.has(id)) return ""; seen.add(id);
      const R = rectOf(g);
      return `<div class="rf" data-ri="${i}" data-pin="${g.r1},${g.c1},${g.r2},${g.c2}" style="left:${R.x}px;top:${R.y}px;width:${R.w + 1}px;height:${R.h + 1}px;color:${r.color};border-color:${r.color};background:${r.color}14">`
        + `<b data-rfe="t"></b><b data-rfe="r"></b><b data-rfe="b"></b><b data-rfe="l"></b>`
        + `<i data-rfc="nw" style="left:-3px;top:-3px"></i><i data-rfc="ne" style="right:-3px;top:-3px"></i><i data-rfc="sw" style="left:-3px;bottom:-3px"></i><i data-rfc="se" style="right:-3px;bottom:-3px"></i></div>`;
    }).join("");
    placePins();
  }
  /** 격자 위 표시(data-pin="r1,c1,r2,c2" - 요청 범위 · AI 변경 칸 · 함께 보는 사람 · 수식 참조 테두리)를 칸이 든 사분면 층에 놓는다(placeParts - 선택 상자 · 변경 표시와 같은 층 규칙).
   *  고정 칸의 표시는 sticky 층이라 스크롤을 스스로 따라가고, 스크롤 쪽 표시는 고정 칸 밑으로 들어간다(쌓임). 사분면에 걸친 범위는 조각으로(꼬리표는 첫 조각에만).
   *  그린 뒤 · 격자가 바뀐 뒤에만 부른다 - 스크롤 이벤트에서 부르지 않는다(전에는 스크롤마다 좌표를 다시 놓아 한 프레임 늦게 따라왔다) */
  function placePins() {
    if (!S.deck) return;
    for (const el of document.querySelectorAll("#gridIn [data-pin]:not(.pq-x)")) { const [r1, c1, r2, c2] = el.dataset.pin.split(",").map(Number); placeParts(el, { r1, c1, r2, c2 }); }
  }
  const MIRROR = ["fontFamily", "fontSize", "fontWeight", "fontStyle", "letterSpacing", "paddingTop", "paddingRight", "paddingBottom", "paddingLeft", "borderTopWidth", "borderRightWidth", "borderBottomWidth", "borderLeftWidth", "textAlign"];
  /** box = 거울 자리 {left, top, width, height, …} 를 돌려주는 함수 - 참조가 있을 때만 부른다(크기 읽기가 강제 레이아웃이라 편집 중이 아니면 읽지 않는다) */
  function mirror(el, hl, refs, box) {
    const on = refs.length > 0; el.classList.toggle("hl", on); hl.classList.toggle("on", on); if (!on) { hl.innerHTML = ""; return; }
    const cs = getComputedStyle(el); for (const p of MIRROR) hl.style[p] = cs[p];
    Object.assign(hl.style, { borderStyle: "solid", borderColor: "transparent", lineHeight: cs.lineHeight, ...box() });
    let h = "", i = 0; const t = el.value;
    for (const r of refs) { h += esc(t.slice(i, r.s)) + `<span style="color:${r.color}">${esc(t.slice(r.s, r.e))}</span>`; i = r.e; }
    hl.innerHTML = h + esc(t.slice(i)) + " "; hl.scrollLeft = el.scrollLeft; hl.scrollTop = el.scrollTop;
  }
  /** 편집 칸·수식 줄·격자 참조 표시를 지금 글에 맞춘다 */
  function fmlHl() {
    if (!S.deck) return;
    const el = fmlEl(), e = ED(), fx = fx$(), refs = el ? fmlRefs(el.value) : [];
    renderRefBoxes(refs);
    mirror(e, $("#edHl"), S.edit ? fmlRefs(e.value) : [], () => ({ left: e.style.left, top: e.style.top, width: e.offsetWidth + "px", height: e.offsetHeight + "px", zIndex: 1 }));
    // 수식 줄(여러 줄 textarea) - 거울은 같은 줄 높이 · 같은 줄바꿈. 세로 스크롤 막대가 생기면 그 폭만큼 오른쪽 여백을 더해 같은 자리에서 줄을 바꾼다
    mirror(fx, $("#fxHl"), el ? fmlRefs(fx.value) : [], () => {
      const fcs = getComputedStyle(fx), sbw = Math.max(0, fx.offsetWidth - fx.clientWidth - parseFloat(fcs.borderLeftWidth) - parseFloat(fcs.borderRightWidth));
      return { left: fx.offsetLeft + "px", top: fx.offsetTop + "px", width: fx.offsetWidth + "px", height: fx.offsetHeight + "px", paddingRight: parseFloat(fcs.paddingRight) + sbw + "px" };
    });
    evalTip();
  }
  /** 고른 수식 조각의 값(엑셀 F9) - 고르지 않았으면 수식 전체. {text, whole, s, t, src} · 완전한 식이 아니면 {bad} */
  function evalPart(el) {
    const v = el.value; if (v[0] !== "=" || !window.NexaCalc || !NexaCalc.evalText) return null;
    const s = el.selectionStart, t = el.selectionEnd, whole = s === t, src = (whole ? v.slice(1) : v.slice(s, t)).replace(/^=/, "");
    if (!src.trim()) return null;
    try { NexaCalc.parse(src); } catch (e) { return { bad: true, whole }; }
    return { text: evalStr(NexaCalc.evalText(S.deck, sheet().id, key(S.cur.r, S.cur.c), src)), whole, s, t, src };
  }
  function evalStr(v) {
    if (v instanceof NexaCalc.FErr) return v.code;
    if (v && Array.isArray(v.rows)) return "{" + v.rows.slice(0, 50).map((r) => r.slice(0, 50).map(evalStr).join(",")).join(";") + "}";
    if (v && v.params) return "#CALC!";
    if (v == null) return "0";
    if (typeof v === "boolean") return v ? "TRUE" : "FALSE";
    if (typeof v === "number") return String(+v.toPrecision(15));
    return '"' + String(v).replace(/"/g, '""') + '"';
  }
  /** 수식 조각을 고르면 그 값을 입력 칸 아래에 미리 보인다 - F9 로 그 값으로 바꾼다 */
  function evalTip() {
    const tip = $("#evalTip"), el = fmlEl();
    const r = el && el.selectionStart !== el.selectionEnd ? evalPart(el) : null;
    if (!r || r.bad) { tip.hidden = true; return; }
    const R = el.getBoundingClientRect();
    tip.textContent = `${r.src.length > 40 ? r.src.slice(0, 40) + "…" : r.src} = ${r.text}   · F9 로 바꾸기`;
    tip.hidden = false; tip.style.left = Math.max(4, R.left) + "px"; tip.style.top = R.bottom + 4 + "px";
  }
  /** F9 - 고른 조각을 그 값으로 바꾼다(Ctrl+Z 로 되돌림, Esc 는 편집 전체 취소). 고르지 않았으면 수식 전체 값을 알린다 */
  function evalF9(el) {
    const r = evalPart(el); if (!r) return;
    if (r.bad) { toast("고른 부분이 완전한 식이 아닙니다 - 괄호·인자를 함께 고르세요"); return; }
    if (r.whole) { toast(`= ${r.text}`, 4000); return; }
    el.focus(); el.setSelectionRange(r.s, r.t);
    if (!document.execCommand("insertText", false, r.text)) { el.setRangeText(r.text, r.s, r.t, "end"); el.dispatchEvent(new Event("input", { bubbles: true })); }
    fmlHl();
  }

  function onEditorKey(e) {
    if (e.isComposing || e.keyCode === 229) return;  // 한글 조합 중 - 입력기에 맡긴다
    const ctrl = e.ctrlKey || e.metaKey;
    if (S.edit) {
      if (e.key === "Escape") { e.preventDefault(); endEdit(false); return; }
      if (e.key === "Enter" && e.altKey) { e.preventDefault(); insertRef("\n"); return; }
      if (e.key === "Enter") { e.preventDefault(); endEdit(true, true); advance(e.shiftKey ? -1 : 1, 0); return; }
      if (e.key === "Tab") { e.preventDefault(); endEdit(true, true); advance(0, e.shiftKey ? -1 : 1); return; }
      if (e.key.startsWith("Arrow") && !ctrl && pointKey(e)) return;  // 수식의 참조 자리 - 화살표로 칸을 골라 참조(Excel point)
      if (e.key === "F4" && !ctrl && !e.altKey) { e.preventDefault(); pointF4(ED()); return; }  // 참조 절대/상대 순환
      if (S.edit.mode === "enter" && e.key.startsWith("Arrow")) {
        e.preventDefault(); endEdit(true);
        move(e.key === "ArrowDown" ? 1 : e.key === "ArrowUp" ? -1 : 0, e.key === "ArrowRight" ? 1 : e.key === "ArrowLeft" ? -1 : 0); return;
      }
      if (e.key === "F2") { e.preventDefault(); if (ptLive()) { S.edit.point = null; S.edit.mode = "edit"; } else S.edit.mode = S.edit.mode === "enter" ? "edit" : "enter"; return; }  // 고르기(point) 중이면 '편집'으로 - 화살표가 커서를 옮긴다(Excel)
      if (e.key === "F9") { e.preventDefault(); evalF9(ED()); return; }  // 고른 수식 조각 계산(엑셀과 같다)
      return;
    }
    const k = e.key;
    if (k === "F9") { e.preventDefault(); calcNow(e.shiftKey && !(ctrl && e.altKey) ? "sheet" : "all"); return; }  // 엑셀 지금 계산 F9 · 시트 계산 Shift+F9 · 전체 다시 계산 Ctrl+Alt+F9(+Shift) - 편집 중의 F9 는 위(고른 수식 조각 값)
    if (ctrl && !e.altKey) {
      const lk = k.toLowerCase();
      if (lk === "z") { e.preventDefault(); e.shiftKey ? redo() : undo(); return; }
      if (lk === "y") { e.preventDefault(); redo(); return; }
      if (lk === "b" || lk === "i" || lk === "u") { e.preventDefault(); toggleStyle(lk); return; }
      if (lk === "a") { e.preventDefault(); S.anchor = { r: 0, c: 0 }; S.sel = { r1: 0, c1: 0, r2: G.rows - 1, c2: G.cols - 1 }; renderSel(); return; }
      if (lk === "s" && !e.shiftKey) { e.preventDefault(); save(); return; }  // Ctrl+Shift+S 는 건드리지 않는다(세 화면 같게)
      if (k === "Home") { e.preventDefault(); selectCell(0, 0); return; }
      if (k === "End") { e.preventDefault(); const L = lastCell(sheet()); selectCell(L.r, L.c, e.shiftKey); return; }  // 데이터가 있는 마지막 행·열
      if (k === " " || e.code === "Space") { e.preventDefault(); if (e.shiftKey) { S.anchor = { r: 0, c: 0 }; S.sel = { r1: 0, c1: 0, r2: G.rows - 1, c2: G.cols - 1 }; } else { S.sel = { r1: 0, r2: G.rows - 1, c1: S.sel.c1, c2: S.sel.c2 }; S.anchor = { r: 0, c: S.sel.c1 }; } renderSel(); return; }  // 열 전체 · Ctrl+Shift+Space = 모두
      if (k === ";" && !e.shiftKey) { e.preventDefault(); const d = new Date(), v = Math.round((Date.UTC(d.getFullYear(), d.getMonth(), d.getDate()) - Date.UTC(1899, 11, 30)) / 864e5); mutate(() => { const sh = sheet(), kk = key(S.cur.r, S.cur.c), o = cellObj(sh, kk); delete o.f; putCell(sh, kk, { ...o, v, fmt: o.fmt || "yyyy-mm-dd" }); }); return; }  // 오늘 날짜
      if (k === "PageDown" || k === "PageUp") { e.preventDefault(); const n = S.deck.sheets.length, i = (S.ti + (k === "PageDown" ? 1 : -1) + n) % n; switchTab(i); return; }  // 다음·이전 탭
      if (lk === "5") { e.preventDefault(); toggleStyle("strike"); return; }  // 취소선
      if (lk === "k") { e.preventDefault(); insertLink(); return; }  // 하이퍼링크
      if (lk === "e" && !e.shiftKey) { e.preventDefault(); flashFillKey(); return; }  // 빠른 채우기(엑셀 Ctrl+E)
      if (lk === "1" && !e.shiftKey) { e.preventDefault(); formatDialog(); return; }  // 셀 서식
      if (e.shiftKey && (k === "%" || e.code === "Digit5")) { e.preventDefault(); numFmt("pct"); return; }
      if (e.shiftKey && (k === "!" || e.code === "Digit1")) { e.preventDefault(); numFmt("comma"); return; }
      if (e.shiftKey && (k === "$" || e.code === "Digit4")) { e.preventDefault(); numFmt("comma"); return; }  // 통화 - 원화는 천 단위 구분과 같게
      if ((lk === "9" || lk === "0") && !e.shiftKey && window.NexaSheetX) { e.preventDefault(); NexaSheetX.hide(lk === "9" ? "r" : "c", true); return; }  // 행·열 숨기기
      if (insDelKey(e)) { e.preventDefault(); insDel(insDelKey(e) === "del"); return; }  // 삽입 Ctrl++(Ctrl+Shift+= · 숫자패드 +) · 삭제 Ctrl+-(숫자패드 −) - 행(열) 전체면 바로 · 아니면 셀 삽입/삭제 창(엑셀과 같다 · 브라우저 확대/축소보다 먼저)
      if (k.startsWith("Arrow")) { e.preventDefault(); move(k === "ArrowDown" ? 1 : k === "ArrowUp" ? -1 : 0, k === "ArrowRight" ? 1 : k === "ArrowLeft" ? -1 : 0, e.shiftKey, true); return; }
      return;  // Ctrl+C·V·X 는 copy/paste/cut 이벤트로
    }
    if (k.startsWith("Arrow")) { e.preventDefault(); move(k === "ArrowDown" ? 1 : k === "ArrowUp" ? -1 : 0, k === "ArrowRight" ? 1 : k === "ArrowLeft" ? -1 : 0, e.shiftKey); return; }
    if (k === "Enter") { e.preventDefault(); advance(e.shiftKey ? -1 : 1, 0); return; }
    if (k === "Tab") { e.preventDefault(); advance(0, e.shiftKey ? -1 : 1); return; }
    if (e.altKey && e.shiftKey && !ctrl && (e.code === "Digit5" || k === "%")) { e.preventDefault(); toggleStyle("strike"); return; }  // 취소선(구글 시트와 같다 - 브라우저가 Ctrl+5 를 탭 바꾸기로 가져갈 때)
    if (k === "F2" && e.shiftKey) { e.preventDefault(); noteEdit(); return; }  // 메모
    if (k === "F2") { e.preventDefault(); startEdit("edit"); return; }
    if ((k === "Delete" || k === "Backspace") && S.drawSel) { e.preventDefault(); drawDelete(); return; }  // 고른 그림 지우기
    if (k === " " && e.shiftKey) { e.preventDefault(); S.sel = { r1: S.sel.r1, r2: S.sel.r2, c1: 0, c2: G.cols - 1 }; S.anchor = { r: S.sel.r1, c: 0 }; renderSel(); return; }  // 행 전체
    if (k === "Delete") { e.preventDefault(); clearRange(S.sel); return; }
    if (k === "Backspace") { e.preventDefault(); startEdit("enter", ""); return; }
    if (k === "Escape") { if (FOPT) fillOptHide(); if (S.clip) { S.clip.show = false; renderSel(); } return; }
    if (k === "F10" && e.altKey && e.shiftKey && !ctrl && FOPT && $("#fillOptBtn") && !$("#fillOptBtn").hidden) { e.preventDefault(); fillOptMenu(); return; }  // 엑셀의 스마트 태그 키 - 자동 채우기 옵션 메뉴
    if (k === "Home") { e.preventDefault(); selectCell(S.cur.r, 0, e.shiftKey); return; }
    if (k === "PageDown" || k === "PageUp") { e.preventDefault(); move(k === "PageDown" ? 20 : -20, 0, e.shiftKey); return; }
    // 글자 키는 막지 않는다 → input 이벤트에서 편집 시작(바로 치기)
  }
  function onEditorInput() {
    const e = ED();
    if (!S.edit) { const v = e.value; startEdit("enter", v); return; }
    placeEditor(); $("#fxIn").value = e.value;
  }

  // ---------------------------------------------------------------- 고치기(서식·지우기·병합·행열)
  function eachCell(g, fn) { for (let r = g.r1; r <= g.r2; r++) for (let c = g.c1; c <= g.c2; c++) fn(r, c, key(r, c)); }
  function clearRange(g) { if (lockedIn(g)) return; mutate(() => { const sh = sheet(); eachCell(g, (r, c, k) => { const o = { ...cellObj(sh, k) }; delete o.v; delete o.f; putCell(sh, k, o); }); }); }
  function applyStyle(patch) {
    if (lockedIn(S.sel, "formatCells")) return;
    mutate(() => { const sh = sheet(); eachCell(S.sel, (r, c, k) => { putCell(sh, k, { ...cellObj(sh, k), ...patch }); }); });
  }
  /** 켜고 끄기의 다음 값 - 엑셀과 같게: 고른 범위에 하나라도 꺼진 칸이 있으면 켠다, 전부 켜져 있을 때만 끈다(사용자 결정 2026-12-08).
   *  합친 칸에 가려진 칸은 세지 않는다. 범위가 아주 크면(TOGGLE_SCAN_MAX 칸 초과) 전처럼 지금 셀 기준 */
  const TOGGLE_SCAN_MAX = 20000;
  /** 고른 범위의 '섞임' 판정 - (속성 키) => 칸마다 값이 다른가. 속성 패널과 위 도구줄이 같이 쓴다(DP-P69 · DP-P70).
   *  한 칸이거나 MIX_MAX 칸을 넘으면 늘 false(전처럼 지금 셀 값) · 합친 칸에 가려진 칸은 세지 않는다 · 크기는 기본 크기로 채워 견준다(안 적은 칸 = 기본) */
  function selMix() {
    const MIX_MAX = 2000;  // 판정하는 범위의 칸 수 상한(끄는 동안 움직일 때마다 다시 그린다)
    const sh = sheet(), g = clampRange(S.sel), n = (g.r2 - g.r1 + 1) * (g.c2 - g.c1 + 1);
    if (n <= 1 || n > MIX_MAX) return () => false;
    const ms = merges(sh), effs = [], ds = defSize(), memo = {};
    for (let r = g.r1; r <= g.r2; r++) for (let c = g.c1; c <= g.c2; c++) {
      if (ms.some((m) => inRange(m, r, c) && !(r === m.r1 && c === m.c1))) continue;
      effs.push(effCell(sh.cells[key(r, c)]));
    }
    const val = (e, a) => (a === "size" ? +(e.size || ds) : e[a] || "");
    return (a) => (a in memo ? memo[a] : (memo[a] = effs.some((e) => val(e, a) !== val(effs[0], a))));
  }
  function toggleOn(t) {
    const sh = sheet(), g = clampRange(S.sel), n = (g.r2 - g.r1 + 1) * (g.c2 - g.c1 + 1);
    if (n <= 1 || n > TOGGLE_SCAN_MAX) return !effCell(sh.cells[key(S.cur.r, S.cur.c)])[t];
    const ms = merges(sh);
    for (let r = g.r1; r <= g.r2; r++) for (let c = g.c1; c <= g.c2; c++) {
      if (ms.some((m) => inRange(m, r, c) && !(r === m.r1 && c === m.c1))) continue;
      if (!effCell(sh.cells[key(r, c)])[t]) return true;
    }
    return false;
  }
  /** 켜고 끄기(굵게·줄바꿈 등) - 스타일까지 푼 값 기준(toggleOn). 스타일이 켠 것을 끌 때는 false 로 덮는다 */
  function toggleStyle(t) {
    if (lockedIn(S.sel, "formatCells")) return;
    const on = toggleOn(t);
    mutate(() => { const sh = sheet(); eachCell(S.sel, (r, c, k) => { const o = cellObj(sh, k), st = styleOf(o.s); putCell(sh, k, { ...o, [t]: on ? true : st && st[t] ? false : undefined }); }); });
  }
  /** 테두리 - ln = {where, w(pt), c("" = 테마 선 색), dash}(공용 '마지막 테두리' 꼴 - NexaColor.setBorder) · where = all 모두 · box 바깥 · inner 안쪽 · top · bottom · left · right · clear 지우기.
   *  변 고르기 = 공용 NexaTable.borderSides · 한 변은 소유 칸 한 곳에만(이웃 칸의 맞닿은 반대쪽 변은 지운다 - Excel 과 같다) = sheetborder.js plan.
   *  모양 '없음'(dash none - PG-134 ⑤) = 고른 변을 지운다(시트에는 '선 없음' 값이 없다 - 지우기와 같은 결과 · 이웃의 맞닿은 변도 plan 이 지운다).
   *  스타일(s)이 준 테두리를 지우면 {} 로 덮는다(전과 같다) */
  function applyBorder(ln) {
    const o0 = ln && typeof ln === "object" ? ln : { where: ln }, where = window.NexaColor ? NexaColor.tbWhere(o0.where) : o0.where || "all";
    const val = where === "clear" || o0.dash === "none" ? null : SB.enc({ c: o0.c || "line", w: o0.w, dash: o0.dash });
    mutate(() => {
      const sh = sheet(), by = new Map();
      for (const e of SB.plan(S.sel, merges(sh), where)) { const k = key(e.r, e.c); (by.get(k) || by.set(k, []).get(k)).push(e); }
      for (const [k, list] of by) {
        const o = cellObj(sh, k), st = styleOf(o.s), cur = o.bd == null ? (st && st.bd) || null : o.bd;
        let bd = cur; for (const e of list) bd = SB.setSide(bd, e.s, e.on ? val : null);
        if (JSON.stringify(bd) === JSON.stringify(SB.norm(cur))) continue;  // 바뀐 것이 없는 칸(이웃 칸에 지울 변이 없을 때 · 같은 선을 다시 그을 때)은 건드리지 않는다
        putCell(sh, k, { ...o, bd: bd == null ? (st && st.bd ? {} : undefined) : bd });
      }
    });
  }
  function toggleGrid() {
    mutate(() => { const sh = sheet(), def = !(theme() && theme().grid === false), nv = !gridOn(sh); if (nv === def) delete sh.grid; else sh.grid = nv; });
  }
  async function toggleMerge() {
    const sh = sheet(), m = mergeAt(sh, S.cur.r, S.cur.c), g = S.sel, d0 = S.deck;
    if (m && rangeName(g) === rangeName(m)) { mutate(() => { sh.merges = (sh.merges || []).filter((x) => rangeName(parseRange(x)) !== rangeName(m)); if (!sh.merges.length) delete sh.merges; }); return; }
    if (g.r1 === g.r2 && g.c1 === g.c2) { toast("병합할 범위를 먼저 고르세요"); return; }
    let lost = 0; eachCell(g, (r, c, k) => { if ((r !== g.r1 || c !== g.c1) && cellVal(sh, k) != null) lost++; });
    if (lost && !((await sure(`병합하면 왼쪽 위 셀의 값만 남고 다른 셀 ${lost}개의 값은 지워집니다. 병합할까요?`, { title: "셀 병합", ok: "병합" })) && sameDoc(d0))) return;
    mutate(() => {
      sh.merges = (sh.merges || []).filter((x) => { const q = parseRange(x); return q && (q.r2 < g.r1 || q.r1 > g.r2 || q.c2 < g.c1 || q.c1 > g.c2); });
      sh.merges.push(rangeName(g));
      eachCell(g, (r, c, k) => { if (r !== g.r1 || c !== g.c1) { const o = { ...cellObj(sh, k) }; delete o.v; delete o.f; putCell(sh, k, o); } });
      S.cur = { r: g.r1, c: g.c1 };
    });
  }
  /** 행(axis "r")·열("c") 삽입(n>0)·삭제(n<0) - 셀·병합·너비·높이·틀 고정·모든 탭 수식의 참조를 같이 옮긴다 */
  /** 행·열 삽입·삭제 때 함께 옮길 것 - 숨긴 행·열 · 그룹(outline) · 페이지 설정(인쇄 영역 · 제목 행/열 · 쪽 나누기) · 조건부 서식 · 유효성 · 표(sheet_struct.py _shift_more 와 같은 규칙).
   *  범위가 통째로 지워지면 그 항목을 뺀다 · 조건부 서식 수식 · 유효성 수식/원본은 이 탭 참조를 수식처럼(rw) */
  function shiftMore(sh, axis, at, cnt, del, mv, mvRange, rw) {
    const isR = axis === "r";
    const idxOf = (k) => (isR ? (/^\d+$/.test(String(k)) ? +k - 1 : null) : /^[A-Za-z]{1,3}$/.test(String(k)) ? colIndex(String(k)) : null), nameOf = (i) => (isR ? String(i + 1) : colName(i));
    const mvI = (i) => mv(isR ? { r: i, c: 0 } : { r: 0, c: i });
    const mvKey = (k) => { const i = idxOf(k); if (i === null) return k; const v = mvI(i); return v === null ? null : nameOf(v); };
    const mvG = (s) => { const g = parseRange(String(s).replace(/\$/g, "")); if (!g) return s; const h = mvRange(g); return h ? rangeName(h) : null; };
    const mvParts = (s) => { const out = String(s || "").split(/\s+/).filter(Boolean).map(mvG).filter(Boolean); return out.length ? out.join(" ") : null; };
    const rwv = (v) => { if (typeof v !== "string" || !v) return v; const out = rw(v[0] === "=" ? v : "=" + v); return v[0] === "=" ? out : out.slice(1); };
    const hk = isR ? "hiddenRows" : "hiddenCols";
    if (Array.isArray(sh[hk])) { sh[hk] = sh[hk].map(mvKey).filter((y) => y !== null); if (!sh[hk].length) delete sh[hk]; }
    const ol = sh.outline;
    if (ol && typeof ol === "object") {
      const lk = isR ? "rows" : "cols", ck = isR ? "closedRows" : "closedCols";
      if (ol[lk] && typeof ol[lk] === "object") { const o = {}; for (const [k, v] of Object.entries(ol[lk])) { const y = mvKey(k); if (y !== null) o[y] = v; } ol[lk] = o; }
      if (Array.isArray(ol[ck])) ol[ck] = ol[ck].map(mvKey).filter((y) => y !== null);
      for (const k of [lk, ck]) if (k in ol && !(Array.isArray(ol[k]) ? ol[k].length : Object.keys(ol[k] || {}).length)) delete ol[k];
      if (!Object.keys(ol).length) delete sh.outline;
    }
    const pr = sh.print;
    if (pr && typeof pr === "object") {
      if (pr.area) { const a = mvParts(pr.area); if (a) pr.area = a; else delete pr.area; }
      const tk = isR ? "titleRows" : "titleCols", m = (isR ? /^\$?(\d+):\$?(\d+)$/ : /^\$?([A-Za-z]{1,3}):\$?([A-Za-z]{1,3})$/).exec(String(pr[tk] || ""));
      if (m) {
        const a = idxOf(m[1]), b = idxOf(m[2]), g = mvRange(isR ? { r1: Math.min(a, b), r2: Math.max(a, b), c1: 0, c2: 0 } : { c1: Math.min(a, b), c2: Math.max(a, b), r1: 0, r2: 0 });
        if (!g) delete pr[tk]; else pr[tk] = isR ? `${g.r1 + 1}:${g.r2 + 1}` : `${colName(g.c1)}:${colName(g.c2)}`;
      }
      const bk = isR ? "rows" : "cols";  // 쪽 나누기 = 이 줄 뒤(1부터) = 다음 쪽 첫 줄(0부터)
      if (pr.breaks && Array.isArray(pr.breaks[bk])) { pr.breaks[bk] = pr.breaks[bk].map((b) => (typeof b === "number" ? mvI(b) : b)).filter((v) => v !== null); if (!pr.breaks[bk].length) delete pr.breaks[bk]; if (!Object.keys(pr.breaks).length) delete pr.breaks; }
    }
    if (Array.isArray(sh.conds)) {
      sh.conds = sh.conds.filter((cd) => cd && typeof cd === "object").map((cd) => { const rg = mvParts(cd.range); if (!rg) return null; cd.range = rg; if (cd.type === "formula") cd.value = rwv(cd.value); return cd; }).filter(Boolean);
      if (!sh.conds.length) delete sh.conds;
    }
    if (Array.isArray(sh.validations)) {
      sh.validations = sh.validations.filter((dv) => dv && typeof dv === "object").map((dv) => { const rg = mvParts(dv.range); if (!rg) return null; dv.range = rg; for (const k of ["source", "v1", "v2"]) if (typeof dv[k] === "string") dv[k] = rwv(dv[k]); return dv; }).filter(Boolean);
      if (!sh.validations.length) delete sh.validations;
    }
    if (Array.isArray(sh.tables)) {
      sh.tables = sh.tables.map((tb) => {
        const g = tb && typeof tb === "object" ? parseRange(String(tb.ref || "")) : null; if (!g) return tb && typeof tb === "object" ? tb : null;
        const h = mvRange(g); if (!h) return null;
        tb.ref = rangeName(h);
        if (!isR && Array.isArray(tb.cols)) {  // 열 이름 - 지운 열은 빼고 표 안에 넣은 열은 '열n'
          let cols = tb.cols.filter((_, j) => mvI(g.c1 + j) !== null);
          if (!del && g.c1 < at && at <= g.c2) {
            const seen = new Set(cols.map((y) => String(y).toLowerCase())), add = []; let k = 1;
            while (add.length < cnt) { const nm = `열${cols.length + k}`; k++; if (!seen.has(nm.toLowerCase())) { seen.add(nm.toLowerCase()); add.push(nm); } }
            const p = at - g.c1; cols = cols.slice(0, p).concat(add, cols.slice(p));
          }
          tb.cols = cols;
        }
        return tb;
      }).filter(Boolean);
      if (!sh.tables.length) delete sh.tables;
    }
  }
  function shiftAxis(axis, at, n) {
    (S.struct = S.struct || []).push({ op: (n < 0 ? "delete" : "insert") + (axis === "r" ? "Rows" : "Cols"), tab: sheet().id, at, n: Math.abs(n) });  // 다음 저장에 함께(서버 sheet_struct.py - 같은 규칙)
    mutate(() => {
      const sh = sheet(), del = n < 0, cnt = Math.abs(n), end = at + cnt - 1;
      const mv = (p) => {  // 끝점 하나 → 새 위치(지워지면 null)
        const v = axis === "r" ? p.r : p.c;
        if (!del) return v >= at ? v + cnt : v;
        if (v > end) return v - cnt; if (v >= at) return null; return v;
      };
      const cells = {};
      for (const [k, raw] of Object.entries(sh.cells)) {
        const p = parseRef(k); if (!p) { cells[k] = raw; continue; }
        const v = mv(p); if (v === null) continue;
        cells[axis === "r" ? key(v, p.c) : key(p.r, v)] = raw;
      }
      sh.cells = cells;
      const mvRange = (g) => {  // 범위 → 새 범위(통째로 지워지면 null). 삭제가 범위 안이면 줄어든다
        let a = axis === "r" ? g.r1 : g.c1, b = axis === "r" ? g.r2 : g.c2;
        if (del) { if (a >= at && b <= end) return null; const na = a > end ? a - cnt : a >= at ? at : a, nb = b > end ? b - cnt : b >= at ? at - 1 : b; a = na; b = nb; }
        else { if (a >= at) a += cnt; if (b >= at) b += cnt; }
        return axis === "r" ? { ...g, r1: a, r2: b } : { ...g, c1: a, c2: b };
      };
      if (sh.merges) { sh.merges = NexaTable.shiftMerges(merges(sh).map(toMerge), axis, at, n).map(fromMerge).map(rangeName); if (!sh.merges.length) delete sh.merges; }  // 병합 - 공용 규칙(nexa-table.js · 슬라이드 표와 같다 · 서버 sheet_struct.py 도 같은 규칙)
      for (const d of sh.drawings || []) {  // 그림·도형의 고정 칸 - 칸과 같이 옮긴다. 고정 칸이 지워지면 지운 자리에 붙인다(그 방향의 칸 안 위치는 0)
        const p = parseRef(d.at || "A1"); if (!p) continue;
        const v = mv(p);
        if (v === null) { d.at = axis === "r" ? key(at, p.c) : key(p.r, at); delete d[axis === "r" ? "dy" : "dx"]; }
        else d.at = axis === "r" ? key(v, p.c) : key(p.r, v);
      }
      const remap = (obj, toIdx, toKey) => { if (!obj) return obj; const o = {}; for (const [k, v] of Object.entries(obj)) { const nv = mv(axis === "r" ? { r: toIdx(k), c: 0 } : { r: 0, c: toIdx(k) }); if (nv !== null) o[toKey(nv)] = v; } return o; };
      if (axis === "r" && sh.rows) sh.rows = remap(sh.rows, (k) => +k - 1, (i) => String(i + 1));
      if (axis === "c" && sh.cols) sh.cols = remap(sh.cols, colIndex, colName);
      if (sh.freeze) { const f = parseRef(sh.freeze); const v = axis === "r" ? f.r : f.c; if (v > at) { const nv = del ? Math.max(at, v - cnt) : v + cnt; sh.freeze = axis === "r" ? key(nv, f.c) : key(f.r, nv); } }
      if (sh.filter) {  // 필터(엑셀 자동 필터) - 범위·가린 행·열 조건 - sheet_struct.py 와 같다
        const fg = parseRange(sh.filter.ref || ""), ng = fg && mvRange(fg);
        if (!ng) delete sh.filter;
        else {
          const f = sh.filter; f.ref = rangeName(ng);
          if (axis === "r" && Array.isArray(f.rows)) { f.rows = f.rows.filter((k) => /^\d+$/.test(k)).map((k) => mv({ r: +k - 1, c: 0 })).filter((v) => v !== null).map((v) => String(v + 1)); if (!f.rows.length) delete f.rows; }
          if (axis === "c" && f.cols) { f.cols = remap(f.cols, colIndex, colName); if (!Object.keys(f.cols).length) delete f.cols; }
        }
      }
      const d = dims(sh); if (sh.size) sh.size = axis === "r" ? { ...sh.size, rows: Math.max(1, (+sh.size.rows || d.rows) + n) } : { ...sh.size, cols: Math.max(1, (+sh.size.cols || d.cols) + n) };
      // 수식 참조 - 이 탭을 가리키는 참조(같은 탭의 이름 없는 참조 · 다른 탭의 '이름!' 참조)
      // own = 이름 없는 참조가 가리키는 탭(문서 이름 정의는 없음 - 그때는 '이름!' 참조만 옮긴다)
      const moveRefs = (own) => (ends, nm) => {
        const target = nm == null ? own : sheetByName(nm, own || sh); if (!target || target !== sh) return ends;
        if (ends.some((e) => (axis === "r" ? e.r : e.c) == null)) return ends;  // 열 전체(A:C)를 행 작업이 · 행 전체(3:5)를 열 작업이 - 그대로(서버 sheet_struct.py 와 같다)
        if (ends.length === 1) { const v = mv(ends[0]); return v === null ? null : [axis === "r" ? { ...ends[0], r: v } : { ...ends[0], c: v }]; }
        const g = mvRange({ r1: ends[0].r, c1: ends[0].c, r2: ends[1].r, c2: ends[1].c }); if (!g) return null;
        return [{ ...ends[0], r: g.r1, c: g.c1 }, { ...ends[1], r: g.r2, c: g.c2 }];
      };
      for (const s2 of S.deck.sheets) for (const [k, raw] of Object.entries(s2.cells)) {
        if (!raw || typeof raw !== "object" || !raw.f) continue;
        raw.f = rewriteFormula(raw.f, moveRefs(s2));
      }
      shiftMore(sh, axis, at, cnt, del, mv, mvRange, (f) => rewriteFormula(f, moveRefs(sh)));
      // 이름 정의(엑셀 이름 관리자) - 문서 names·탭 names 의 값도 같은 규칙으로(범위 안에 넣으면 늘고, 지운 칸만 가리키면 #REF!)
      const nameDef = (v, own) => { if (typeof v !== "string" || !v) return v; const f = v[0] === "=" ? v : "=" + v, out = rewriteFormula(f, moveRefs(own)); return v[0] === "=" ? out : out.slice(1); };
      if (S.deck.names && typeof S.deck.names === "object") for (const k of Object.keys(S.deck.names)) S.deck.names[k] = nameDef(S.deck.names[k], null);
      for (const s2 of S.deck.sheets) if (s2.names && typeof s2.names === "object") for (const k of Object.keys(s2.names)) s2.names[k] = nameDef(s2.names[k], s2);
      for (const s2 of S.deck.sheets) for (const d of s2.drawings || []) if (d && d.type === "chart" && typeof d.range === "string" && d.range) d.range = nameDef(d.range, s2);  // 차트 데이터 범위 - 이름 정의와 같은 규칙(범위 안에 넣으면 늘고 · 지운 칸만 가리키면 #REF! · sheet_struct.py 와 같다)
    });
  }
  // ---- 셀 단위 삽입 · 삭제(엑셀 '삽입…' · '삭제…'의 셀 밀기 · 당기기) - 행·열 작업의 규칙을 고른 범위의 열(행) 안으로 한정. 서버 sheet_struct.shift_cells 와 같은 규칙(골든 sheet_struct_cases '셀 단위' · sheet_cells_check.js)
  /** 막는 까닭 | null - 병합 칸 · 표 · 조건부 서식 · 필터 범위가 움직이는 칸(직각 lo..hi · 축 at 이후)과 안 움직이는 칸에 걸치면(엑셀과 같다) */
  function cellBlock(sh, axis, at, lo, hi) {
    const straddle = (g) => { const a2 = axis === "r" ? g.r2 : g.c2, p1 = axis === "r" ? g.c1 : g.r1, p2 = axis === "r" ? g.c2 : g.r2; return a2 >= at && p2 >= lo && p1 <= hi && (p1 < lo || p2 > hi); };
    for (const m of sh.merges || []) { const g = parseRange(m); if (g && straddle(g)) return `병합 칸(${m})`; }
    for (const tb of sh.tables || []) { const g = tb && parseRange(String(tb.ref || "")); if (g && straddle(g)) return `표(${tb.name || tb.ref})`; }
    for (const cd of sh.conds || []) for (const part of String((cd && cd.range) || "").split(/\s+/).filter(Boolean)) { const g = parseRange(part.replace(/\$/g, "")); if (g && straddle(g)) return `조건부 서식(${part})`; }
    { const g = sh.filter && parseRange(String(sh.filter.ref || "")); if (g && straddle(g)) return `필터(${sh.filter.ref})`; }
    return null;
  }
  /** 문서 deck 의 탭 sh 에서 직각 lo..hi 안의 칸만 축 at 부터 n 칸 옮긴다(n < 0 = 삭제 · 당기기) - 막히면 까닭(아무것도 고치지 않음) · 순수(deck 만 고친다) */
  function cellShift(deck, sh, axis, at, n, lo, hi) {
    const why = cellBlock(sh, axis, at, lo, hi); if (why) return why;
    const del = n < 0, cnt = Math.abs(n), end = at + cnt - 1, pk = axis === "r" ? "c" : "r";
    const mv = (v) => (!del ? (v >= at ? v + cnt : v) : v > end ? v - cnt : v >= at ? null : v);
    const mvRange = (a, b) => { if (del) { if (a >= at && b <= end) return null; return [a > end ? a - cnt : a >= at ? at : a, b > end ? b - cnt : b >= at ? at - 1 : b]; } return [a >= at ? a + cnt : a, b >= at ? b + cnt : b]; };
    const inside = (g) => lo <= (axis === "r" ? g.c1 : g.r1) && (axis === "r" ? g.c2 : g.r2) <= hi;
    const mvG = (text) => { const g = parseRange(String(text).replace(/\$/g, "")); if (!g || !inside(g)) return text; const nr = mvRange(axis === "r" ? g.r1 : g.c1, axis === "r" ? g.r2 : g.c2); return nr ? rangeName(axis === "r" ? { ...g, r1: nr[0], r2: nr[1] } : { ...g, c1: nr[0], c2: nr[1] }) : null; };
    const cells = {};
    for (const [k, raw] of Object.entries(sh.cells)) {
      const p = parseRef(k); if (!p || p[pk] < lo || p[pk] > hi) { cells[k] = raw; continue; }
      const v = mv(axis === "r" ? p.r : p.c); if (v !== null) cells[axis === "r" ? key(v, p.c) : key(p.r, v)] = raw;
    }
    sh.cells = cells;
    if (sh.merges) { sh.merges = sh.merges.map(mvG).filter((m) => { const g = m && parseRange(m); return g && (g.r1 !== g.r2 || g.c1 !== g.c2); }); if (!sh.merges.length) delete sh.merges; }
    const byName = (nm, from) => (nm == null ? from : (deck.sheets || []).find((s) => String(s.name).toLowerCase() === String(nm).toLowerCase()) || null);
    const moveRefs = (own) => (ends, nm) => {  // 참조가 이 탭이고 직각 방향이 lo..hi 안에 통째로 들면 옮긴다(넓은 범위 · 열 전체 · 행 전체는 그대로 - 엑셀과 같다)
      if (byName(nm, own) !== sh) return ends;
      if (ends.some((e) => e[axis] == null || e[pk] == null || e[pk] < lo || e[pk] > hi)) return ends;
      if (ends.length === 1) { const v = mv(ends[0][axis]); return v === null ? null : [{ ...ends[0], [axis]: v }]; }
      const nr = mvRange(ends[0][axis], ends[1][axis]); return nr ? [{ ...ends[0], [axis]: nr[0] }, { ...ends[1], [axis]: nr[1] }] : null;
    };
    const rwOwn = (v) => { if (typeof v !== "string" || !v) return v; const out = rewriteFormula(v[0] === "=" ? v : "=" + v, moveRefs(sh)); return v[0] === "=" ? out : out.slice(1); };
    for (const k of ["conds", "validations"]) {
      if (!Array.isArray(sh[k])) continue;
      sh[k] = sh[k].filter((it) => it && typeof it === "object").map((it) => { const parts = String(it.range || "").split(/\s+/).filter(Boolean).map(mvG).filter(Boolean); if (!parts.length) return null; it.range = parts.join(" "); for (const f of k === "conds" ? (it.type === "formula" ? ["value"] : []) : ["source", "v1", "v2"]) if (typeof it[f] === "string" && it[f]) it[f] = rwOwn(it[f]); return it; }).filter(Boolean);
      if (!sh[k].length) delete sh[k];
    }
    if (Array.isArray(sh.tables)) { sh.tables = sh.tables.filter((tb) => { if (!tb || typeof tb !== "object" || !tb.ref) return true; const nr = mvG(tb.ref); if (nr === null) return false; tb.ref = nr; return true; }); if (!sh.tables.length) delete sh.tables; }
    if (sh.filter && sh.filter.ref) { const nr = mvG(sh.filter.ref); if (nr === null) delete sh.filter; else sh.filter.ref = nr; }
    for (const s2 of deck.sheets) for (const raw of Object.values(s2.cells || {})) if (raw && typeof raw === "object" && typeof raw.f === "string" && raw.f[0] === "=") raw.f = rewriteFormula(raw.f, moveRefs(s2));
    const nameDef = (v, own) => { if (typeof v !== "string" || !v) return v; const out = rewriteFormula(v[0] === "=" ? v : "=" + v, moveRefs(own)); return v[0] === "=" ? out : out.slice(1); };
    if (deck.names && typeof deck.names === "object") for (const k of Object.keys(deck.names)) deck.names[k] = nameDef(deck.names[k], null);
    for (const s2 of deck.sheets) {
      if (s2.names && typeof s2.names === "object") for (const k of Object.keys(s2.names)) s2.names[k] = nameDef(s2.names[k], s2);
      for (const d of s2.drawings || []) if (d && d.type === "chart" && typeof d.range === "string" && d.range) d.range = nameDef(d.range, s2);
    }
    return null;
  }
  /** 고른 범위 g 를 셀 단위로 넣기 · 지우기 - how = right(오른쪽으로 밀기) · down(아래로 밀기) · left(왼쪽으로 당기기) · up(위로 당기기) */
  function shiftCells(g, how) {
    if (S.edit) endEdit(true);
    const axis = how === "down" || how === "up" ? "r" : "c", del = how === "left" || how === "up";
    const at = axis === "r" ? g.r1 : g.c1, n = axis === "r" ? g.r2 - g.r1 + 1 : g.c2 - g.c1 + 1, lo = axis === "r" ? g.c1 : g.r1, hi = axis === "r" ? g.c2 : g.r2;
    const why = cellBlock(sheet(), axis, at, lo, hi);
    if (why) { toast(`${why}에 걸쳐 있어 셀을 ${del ? "당길" : "밀"} 수 없습니다 - 엑셀과 같이 막았습니다(행 · 열 전체로 하거나 범위를 바꾸세요)`, 4500); return; }
    (S.struct = S.struct || []).push({ op: { right: "insertCellsRight", down: "insertCellsDown", left: "deleteCellsLeft", up: "deleteCellsUp" }[how], tab: sheet().id, at, n, lo, hi });  // 다음 저장에 함께(서버 sheet_struct.shift_cells - 같은 규칙)
    mutate(() => { cellShift(S.deck, sheet(), axis, at, del ? -n : n, lo, hi); });
  }
  // ---- 행·열 · 셀 삽입/삭제 들머리(엑셀과 같다) - 머리 메뉴 '삽입' · '삭제' = 바로 · 칸 메뉴 '삽입…' · '삭제…' · Ctrl++ · Ctrl+- = 행·열 전체가 골라져 있으면 바로, 아니면 셀 삽입/삭제 창.
  //      실제 옮기기는 그대로 shiftAxis(행·열) · shiftCells(셀 밀기 - 병합 · 표 · 조건부 서식 · 필터에 걸치면 막고 알림) - 실행 취소 한 단위 · 서버 구조 작업(S.struct)도 그 둘이 한다
  /** 키 → "ins"(Ctrl++ · Ctrl+Shift+= · Ctrl+숫자패드 +) · "del"(Ctrl+- · Ctrl+숫자패드 −) · ""(순수 - Ctrl 은 부르는 쪽이 본다 · Ctrl+= 만은 브라우저 확대로 둔다) */
  function insDelKey(e) {
    const k = e.key, c = e.code || "";
    if (c === "NumpadAdd" || k === "+" || (k === "=" && e.shiftKey) || (c === "Equal" && e.shiftKey)) return "ins";
    if (c === "NumpadSubtract" || k === "-" || (c === "Minus" && !e.shiftKey)) return "del";
    return "";
  }
  /** 고른 범위가 행 전체("r") · 열 전체("c") · 시트 전체("all") · 그 밖("") 인가 - nr · nc = 격자 행 · 열 수(순수) */
  function selWhole(g, nr, nc) { const rows = g.c1 === 0 && g.c2 === nc - 1, cols = g.r1 === 0 && g.r2 === nr - 1; return rows && cols ? "all" : rows ? "r" : cols ? "c" : ""; }
  /** 머리(axis "r" 행 · "c" 열의 i 번째)를 오른쪽 클릭했을 때 선택을 그대로 둘까 - 그 축 전체를 고른 범위 안이면(엑셀과 같다 · 시트 전체 선택은 그 행 · 열 하나로 바꾼다)(순수) */
  function headKeep(g, axis, i, nr, nc) { return selWhole(g, nr, nc) === axis && (axis === "r" ? g.r1 <= i && i <= g.r2 : g.c1 <= i && i <= g.c2); }
  /** 셀 삽입/삭제 창의 고르기 - [값, 문구, 글자 단축키](엑셀 '삽입' · '삭제' 창과 같은 넷 · 기본 = 아래로 밀기 · 위로 밀기) */
  const INS_OPTS = [["right", "셀을 오른쪽으로 밀기", "i"], ["down", "셀을 아래로 밀기", "d"], ["row", "행 전체", "r"], ["col", "열 전체", "c"]];
  const DEL_OPTS = [["left", "셀을 왼쪽으로 밀기", "l"], ["up", "셀을 위로 밀기", "u"], ["row", "행 전체", "r"], ["col", "열 전체", "c"]];
  const INSDEL_DEF = { ins: "down", del: "up" };
  /** 고르기 → 할 일(순수) - row · col = {axis, at, n}(범위의 행 · 열 수만큼 · 삭제는 n < 0) · 그 밖(right · down · left · up) = {cells: how} */
  function insDelPlan(g, del, how) {
    if (how === "row" || how === "col") { const axis = how === "row" ? "r" : "c", n = (axis === "r" ? g.r2 - g.r1 : g.c2 - g.c1) + 1; return { axis, at: axis === "r" ? g.r1 : g.c1, n: del ? -n : n }; }
    return { cells: how };
  }
  /** 보호된 탭에서 허용하지 않은 구조 작업이면 알리고 true - what = insertRows · deleteRows · insertColumns · deleteColumns · formatRows · formatColumns(시트 보호 창의 허용 항목) · "cells" = 셀 밀기(보호 중에는 늘 막는다 - 엑셀과 같다) */
  function protDeny(what) {
    const p = sheet().protect; if (!p || typeof p !== "object") return false;
    if (what !== "cells" && (Array.isArray(p.allow) ? p.allow : PROT_DEF).includes(what)) return false;
    toast("보호된 시트에서는 할 수 없습니다 - 탭 오른쪽 메뉴 '시트 보호 해제' 뒤에 하세요", 3500); return true;
  }
  /** 행 · 열 삽입(n > 0) · 삭제(n < 0) - 보호 확인 뒤 shiftAxis */
  function axisOp(axis, at, n) {
    if (!n || protDeny((n < 0 ? "delete" : "insert") + (axis === "r" ? "Rows" : "Columns"))) return;
    if (S.edit) endEdit(true);
    shiftAxis(axis, at, n);
  }
  function cellsOp(g, how) { if (protDeny("cells")) return; shiftCells(g, how); }
  /** 삽입(del false) · 삭제(true) 들머리 - 칸 메뉴 '삽입…' · '삭제…' · Ctrl++ · Ctrl+- */
  function insDel(del) {
    const g = S.sel, w = selWhole(g, G.rows, G.cols);
    if (w === "r" || w === "c") { const p = insDelPlan(g, del, w === "r" ? "row" : "col"); axisOp(p.axis, p.at, p.n); return; }
    if (w === "all") { toast(`시트 전체를 고른 채로는 ${del ? "삭제" : "삽입"}할 수 없습니다 - 행이나 열을 고르세요`); return; }
    insDelDialog(del);
  }
  /** 셀 삽입/삭제 창(엑셀 '삽입' · '삭제' 창) - 라디오 넷 · ↑↓(←→) 로 고르기 · 글자 단축키(I · D · R · C / L · U · R · C) · Enter 확인 · Esc 취소 */
  function insDelDialog(del) {
    if (S.edit) endEdit(true);
    const g = { ...S.sel }, d0 = S.deck, opts = del ? DEL_OPTS : INS_OPTS, def = INSDEL_DEF[del ? "del" : "ins"];
    document.querySelectorAll(".fmtDlg").forEach((x) => x.remove());
    const dlg = document.createElement("div"); dlg.className = "fmtDlg"; dlg.dataset.insdel = del ? "del" : "ins";
    dlg.innerHTML = `<b>${del ? "삭제" : "삽입"} - ${esc(rangeName(g))}</b>
      <div class="sec">${opts.map(([v, l, k]) => `<div class="row"><label><input type="radio" name="insdelPick" value="${v}"${v === def ? " checked" : ""}> ${esc(l)}(<u>${k.toUpperCase()}</u>)</label></div>`).join("")}</div>
      <div class="acts"><span style="flex:1"></span><button class="chip sm" data-d="no">취소</button><button class="chip sm primary" data-d="ok">확인</button></div>`;
    document.body.appendChild(dlg);
    const radios = [...dlg.querySelectorAll('input[name="insdelPick"]')], cur = () => Math.max(0, radios.findIndex((x) => x.checked));
    const pick = (i) => { radios[i].checked = true; radios[i].focus(); };
    const close = () => { dlg.remove(); focusGrid(); };
    const ok = () => { const how = radios[cur()].value; close(); if (S.deck !== d0) return; const p = insDelPlan(g, del, how); if (p.cells) cellsOp(g, p.cells); else axisOp(p.axis, p.at, p.n); };
    dlg.addEventListener("click", (e) => { const b = e.target.closest("[data-d]"); if (b) (b.dataset.d === "ok" ? ok : close)(); });
    dlg.addEventListener("dblclick", (e) => { if (e.target.closest("label")) ok(); });
    dlg.addEventListener("keydown", (e) => {
      e.stopPropagation(); const k = e.key;
      if (k === "Escape") { e.preventDefault(); close(); return; }
      if (k === "Enter") { e.preventDefault(); if (e.target.closest && e.target.closest('[data-d="no"]')) close(); else ok(); return; }
      if (k === "ArrowDown" || k === "ArrowRight" || k === "ArrowUp" || k === "ArrowLeft") { e.preventDefault(); pick((cur() + (k === "ArrowDown" || k === "ArrowRight" ? 1 : radios.length - 1)) % radios.length); return; }
      if (e.ctrlKey || e.metaKey) return;
      const j = opts.findIndex((o) => e.code === "Key" + o[2].toUpperCase() || k.toLowerCase() === o[2]);
      if (j >= 0) { e.preventDefault(); pick(j); }
    });
    pick(opts.findIndex((o) => o[0] === def));
  }
  /** 행 높이… · 열 너비…(px - 이 편집기의 크기 단위 · 머리 경계 끌기와 같다) - 고른 행(열) 모두에. 값이 다 같으면 그 값을 먼저 보인다 · 기본 크기면 적은 값을 지운다 */
  async function sizeDialog(axis) {
    const isR = axis === "r", g = clampRange(S.sel), a = isR ? g.r1 : g.c1, b = isR ? g.r2 : g.c2, d0 = S.deck, sh = sheet();
    if (protDeny(isR ? "formatRows" : "formatColumns")) return;
    if (S.edit) endEdit(true);
    const lo = isR ? 16 : 24, hi = isR ? 800 : 2000, def = isR ? DEF_H : DEF_W, nm = (i) => (isR ? String(i + 1) : colName(i));
    const vals = new Set(); for (let i = a; i <= b && vals.size < 2; i++) vals.add((isR ? sh.rows : sh.cols) && +(isR ? sh.rows : sh.cols)[nm(i)] || def);
    const what = isR ? "행 높이" : "열 너비";
    const ans = await ask(`${what}(px · ${lo}~${hi} · 기본 ${def}) - 고른 ${isR ? "행" : "열"} ${b - a + 1}개에`, vals.size === 1 ? String([...vals][0]) : "", { title: what, ok: "확인" });
    if (ans == null || !sameDoc(d0)) return;
    const v = Math.round(+String(ans).trim());
    if (!String(ans).trim() || !isFinite(v) || v < lo || v > hi) { toast(`${what}는 ${lo}~${hi} 사이의 숫자(px)로 적으세요`); return; }
    mutate(() => {
      const box = isR ? (sh.rows = sh.rows || {}) : (sh.cols = sh.cols || {});
      for (let i = a; i <= b; i++) { if (v === def) delete box[nm(i)]; else box[nm(i)] = v; }
      if (!Object.keys(box).length) delete sh[isR ? "rows" : "cols"];
    });
  }
  const rangeIdx = (a, b) => [...Array(Math.max(0, b - a + 1))].map((_, k) => a + k);  // a..b 번호 목록(자동 맞춤 대상)
  /** 도구줄 '행·열 ▾'(한 단계 - 자주 쓰는 삽입 · 삭제가 처음 화면 · 덜 쓰는 숨기기 · 끝에 더만 묶음 ›) */
  function rowColMenu(anchor) {
    const g = S.sel, nr = g.r2 - g.r1 + 1, nc = g.c2 - g.c1 + 1, SX = window.NexaSheetX;
    openMenu(anchor, [
      { h: `셀 ${rangeName(g)}` },
      { label: `위에 행 ${nr}개 삽입`, act: () => axisOp("r", g.r1, nr) },
      { label: `아래에 행 ${nr}개 삽입`, act: () => axisOp("r", g.r2 + 1, nr) },
      { label: `왼쪽에 열 ${nc}개 삽입`, act: () => axisOp("c", g.c1, nc) },
      { label: `오른쪽에 열 ${nc}개 삽입`, act: () => axisOp("c", g.c2 + 1, nc) },
      { label: `행 ${g.r1 + 1}${nr > 1 ? "~" + (g.r2 + 1) : ""} 삭제`, act: () => axisOp("r", g.r1, -nr) },
      { label: `열 ${colName(g.c1)}${nc > 1 ? "~" + colName(g.c2) : ""} 삭제`, act: () => axisOp("c", g.c1, -nc) },
      { label: "셀 삽입…", key: "Ctrl++", act: () => insDelDialog(false) },
      { label: "셀 삭제…", key: "Ctrl+-", act: () => insDelDialog(true) },
      "-",
      { label: "행 높이…", act: () => sizeDialog("r") },
      { label: "행 높이 자동 맞춤", act: () => autoFitRows(g.r1, rangeIdx(g.r1, g.r2)) },
      { label: "열 너비…", act: () => sizeDialog("c") },
      { label: "열 너비 자동 맞춤", act: () => autoFitCols(g.c1, rangeIdx(g.c1, g.c2)) },
      "-",
      { label: "숨기기 및 숨기기 취소", sub: [{ label: "행 숨기기", key: "Ctrl+9", act: () => { if (SX) SX.hide("r", true); } }, { label: "열 숨기기", key: "Ctrl+0", act: () => { if (SX) SX.hide("c", true); } },
        { label: "행 숨기기 취소(고른 범위와 그 옆)", act: () => { if (SX) SX.hide("r", false); } }, { label: "열 숨기기 취소(고른 범위와 그 옆)", act: () => { if (SX) SX.hide("c", false); } }] },
      { label: "끝에 더", sub: [{ label: "끝에 행 20개 더", act: () => addRows(20) }, { label: "끝에 열 5개 더", act: () => mutate(() => { const sh = sheet(), d = viewDims(sh); sh.size = { rows: d.rows, cols: d.cols + 5 }; }) }] },
    ]);
  }
  function addRows(n) { mutate(() => { const sh = sheet(), d = viewDims(sh); sh.size = { rows: d.rows + n, cols: d.cols }; }); }  // 보이는 끝(개체 끝까지 그린 격자) 아래에 n 행
  function toggleFreeze() {
    mutate(() => { const sh = sheet(); if (sh.freeze) delete sh.freeze; else if (S.cur.r || S.cur.c) sh.freeze = key(S.cur.r, S.cur.c); else toast("고정할 경계의 오른쪽 아래 셀(예: A2 = 1행 고정)을 고른 뒤 누르세요"); });
  }

  // ---------------------------------------------------------------- 복사·붙여넣기 - 탭 구분 글(엑셀과 주고받기) + 이 화면 안에서는 서식·수식까지(상대 참조 이동)
  const tsvField = NexaTable.tsvField;  // 공용(nexa-table.js)
  function copyRange(cut) {
    const sh = sheet(), g = S.sel, rows = [], cells = [];
    for (let r = g.r1; r <= g.r2; r++) { const line = [], cl = []; for (let c = g.c1; c <= g.c2; c++) { const k = key(r, c); line.push(tsvField(display(effCell(sh.cells[k])))); cl.push(sh.cells[k] == null ? null : clone(sh.cells[k])); } rows.push(line.join("\t")); cells.push(cl); }
    const inG = (m) => m.r1 >= g.r1 && m.r2 <= g.r2 && m.c1 >= g.c1 && m.c2 <= g.c2;  // 범위에 다 들어온 병합만(붙일 때 같은 자리에 다시 합친다)
    S.clip = { tsv: rows.join("\r\n"), cells, g: { ...g }, ti: sh.id, show: true, cut: !!cut, merges: merges(sh).filter(inG).map((m) => ({ r1: m.r1 - g.r1, c1: m.c1 - g.c1, r2: m.r2 - g.r1, c2: m.c2 - g.c1 })) };
    renderSel();
    return S.clip.tsv;
  }
  /** 고른 범위 → HTML 표(엑셀·워드에 붙이면 서식이 따라간다) - 굵게·기울임·밑줄·취소선·글자색·채우기·맞춤·크기·병합 */
  /** 고른 범위 → 그림으로 그릴 표(nexa-clip.js 공용 모형의 table - 열 너비 · 행 높이 · 칸 서식 그대로). 너무 크면(3000칸 · 4000px 넘음) null */
  function rangeItem() {
    const sh = sheet(), g = S.sel, nr = g.r2 - g.r1 + 1, nc = g.c2 - g.c1 + 1; if (nr * nc > 3000 || !G.colX.length) return null;
    const colW = [], rowH = [], rows = [], cells = [];
    for (let c = g.c1; c <= g.c2; c++) colW.push(Math.max(0, (G.colX[c + 1] || 0) - (G.colX[c] || 0)));
    for (let r = g.r1; r <= g.r2; r++) rowH.push(Math.max(0, (G.rowY[r + 1] || 0) - (G.rowY[r] || 0)));
    const w = colW.reduce((a, v) => a + v, 0), h = rowH.reduce((a, v) => a + v, 0); if (w < 1 || h < 1 || w > 4000 || h > 4000) return null;
    // 병합 = 페이지 rangeTable 과 같은 spans(범위 안에서 시작하는 것 · 범위 밖으로 나가는 부분은 자른다 - copyHtml 과 같다) · 덮인 칸은 빈 글
    const spans = merges(sh).filter((m) => m.r1 >= g.r1 && m.r1 <= g.r2 && m.c1 >= g.c1 && m.c1 <= g.c2)
      .map((m) => ({ r: m.r1 - g.r1, c: m.c1 - g.c1, rs: Math.min(m.r2, g.r2) - m.r1 + 1, cs: Math.min(m.c2, g.c2) - m.c1 + 1 })).filter((s) => s.rs > 1 || s.cs > 1);
    const hid = new Set(); for (const s of spans) for (let a = 0; a < s.rs; a++) for (let b = 0; b < s.cs; b++) if (a || b) hid.add((s.r + a) * 4096 + s.c + b);
    for (let r = g.r1; r <= g.r2; r++) {
      const row = [], sts = [];
      for (let c = g.c1; c <= g.c2; c++) {
        const o = effCell(sh.cells[key(r, c)]), bd = bdSides(o.bd);
        row.push(hid.has((r - g.r1) * 4096 + c - g.c1) ? "" : String(display(o)));
        sts.push({ ...(o.b ? { b: true } : {}), ...(o.i ? { i: true } : {}), ...(o.u ? { u: true } : {}), ...(o.color ? { c: o.color } : {}), ...(o.fill ? { bg: o.fill } : {}), al: o.align || (typeof o.v === "number" ? "right" : "left"), ...(o.size ? { size: +o.size } : {}), ...(Object.keys(bd).length ? { bd: Object.fromEntries(Object.entries(bd).map(([s2, x]) => [s2, SB.clipSide(x)])) } : {}) });  // 칸 선 = 변마다(가는 실선 = 색 글 - 전과 같다 · 굵기 · 모양이 있으면 {c, w(px), dash})
      }
      rows.push(row); cells.push(sts);
    }
    return { kind: "table", x: 0, y: 0, w, h, rows, colW, rowH, cells, ...(spans.length ? { spans } : {}) };
  }
  /** 셀 글꼴 → 바깥(엑셀·워드)에 줄 글꼴 이름 목록(CSS 변수는 뺀다) - 없으면 "" */
  const outFamily = (o) => cellFamily(o).split(",").map((x) => x.trim()).filter((x) => x && !/^var\(/.test(x)).join(", ");
  /** 표시 형식 → 엑셀 HTML 의 mso-number-format 값(따옴표는 \0022) */
  const msoFmt = (f) => `"${String(f).replace(/\\/g, "\\\\").replace(/"/g, "\\0022")}"`;
  /** info(선택) - 수식 칸 중 x:fmla 로 못 보낸 것(절대 참조 · 표 밖 왼쪽 · 위 참조)이 있으면 info.fxLost = true */
  function copyHtml(info) {
    const sh = sheet(), g = S.sel, ms = merges(sh), skip = new Set(), out = ["<table style=\"border-collapse:collapse\">"]; let fxLost = false;
    for (let c = g.c1; c <= g.c2; c++) { const w = colW(sh, c); out.push(`<col width="${w}" style="width:${+(w * 0.75).toFixed(2)}pt">`); }  // 열 너비(엑셀은 px 와 pt 를 같이 읽는다)
    for (let r = g.r1; r <= g.r2; r++) {
      const h = rowH(sh, r); out.push(`<tr height="${h}" style="height:${+(h * 0.75).toFixed(2)}pt">`);
      for (let c = g.c1; c <= g.c2; c++) {
        if (skip.has(r * 4096 + c)) continue;
        const o = effCell(sh.cells[key(r, c)]), m = ms.find((x) => x.r1 === r && x.c1 === c);
        if (m) for (let rr = m.r1; rr <= Math.min(m.r2, g.r2); rr++) for (let cc = m.c1; cc <= Math.min(m.c2, g.c2); cc++) skip.add(rr * 4096 + cc);
        const bd = bdSides(o.bd), fam = outFamily(o);
        const textLike = typeof o.v === "string" && !o.f && (parseNumberText(o.v) || /^(true|false)$/i.test(o.v.trim()) || o.v[0] === "=");  // 숫자처럼 보이는 글은 글로(엑셀이 숫자로 바꾸지 않게)
        const st = [o.b ? "font-weight:700" : "", o.i ? "font-style:italic" : "", o.u || o.strike ? `text-decoration:${[o.u ? "underline" : "", o.strike ? "line-through" : ""].filter(Boolean).join(" ")}` : "",
          o.color ? `color:${o.color}` : "", o.fill ? `background:${o.fill}` : "", o.align ? `text-align:${o.align}` : "", o.valign ? `vertical-align:${o.valign}` : "", o.size ? `font-size:${+o.size}pt` : "", o.wrap ? "white-space:normal" : "",
          fam ? `font-family:${fam}` : "", ...["t", "r", "b", "l"].map((s) => (bd[s] ? `border-${{ t: "top", r: "right", b: "bottom", l: "left" }[s]}:${SB.cssSide(bd[s])}` : "")),
          typeof o.v === "number" && o.fmt && o.fmt !== "General" ? `mso-number-format:${msoFmt(o.fmt)}` : textLike ? "mso-number-format:\"\\@\"" : ""].filter(Boolean).join(";");
        const span = m ? ` rowspan="${Math.min(m.r2, g.r2) - r + 1}" colspan="${Math.min(m.c2, g.c2) - c + 1}"` : "";
        const num = typeof o.v === "number" && isFinite(o.v) ? ` x:num="${o.v}"` : "";  // 수식 칸도 계산값(v)을 숫자로
        // 수식 = x:fmla(표 왼쪽 위 기준 A1 - Excel 이 XML Spreadsheet 없이 HTML 을 읽을 때 수식째 · PG-136 E6)
        const xf = o.f && window.NexaClip && NexaClip.xlHtmlFormula ? NexaClip.xlHtmlFormula(o.f, r, c, r - g.r1, c - g.c1) : null;
        if (o.f && !xf) { fxLost = true; if (info) info.fxLost = true; }
        out.push(`<td${span}${num}${xf ? ` x:fmla="${esc(xf)}"` : ""}${st ? ` style="${esc(st)}"` : ""}>${esc(String(display(o))).replace(/\n/g, "<br style=\"mso-data-placement:same-cell\">")}</td>`);
      }
      out.push("</tr>");
    }
    out.push("</table>");
    if (!fxLost) out[0] = "<table data-nexa-fx=\"all\" style=\"border-collapse:collapse\">";  // 수식이 모두 x:fmla 로 실렸다(수식이 없어도) - 받는 쪽이 값으로 붙는다는 알림을 내지 않는다(PG-181)
    return `<html xmlns:x="urn:schemas-microsoft-com:office:excel"><head><meta charset="utf-8"></head><body>${out.join("")}</body></html>`;
  }
  /** 고른 범위 → { xml: Excel XML Spreadsheet(NexaClip.xlsXml - 수식은 R1C1 로 · 칸 서식 · 병합 · 열 너비 · 행 높이), fontKeeps: 글자색이 그 형식으로 그대로 가는가 }.
   *  5만 칸 넘거나 공용 모듈이 없으면 null */
  function rangeXls() {
    if (!window.NexaClip || !NexaClip.xlsXml) return null;
    const sh = sheet(), g = S.sel; if ((g.r2 - g.r1 + 1) * (g.c2 - g.c1 + 1) > 50000) return null;
    const rows = [], colWs = [], rowHs = [];
    for (let r = g.r1; r <= g.r2; r++) {
      const row = []; rowHs.push(rowH(sh, r));
      for (let c = g.c1; c <= g.c2; c++) {
        const raw = sh.cells[key(r, c)]; if (raw == null) { row.push(null); continue; }
        const o = effCell(raw), fam = outFamily(o).split(",")[0].replace(/["']/g, "").trim();
        row.push({ v: o.v, f: o.f, fmt: o.fmt, b: o.b, i: o.i, u: o.u, strike: o.strike, color: o.color, fill: o.fill, align: o.align, valign: o.valign, wrap: o.wrap, size: o.size, font: fam || undefined, bd: bdSides(o.bd) });
      }
      rows.push(row);
    }
    for (let c = g.c1; c <= g.c2; c++) colWs.push(colW(sh, c));
    const ms = merges(sh).filter((m) => m.r1 >= g.r1 && m.r1 <= g.r2 && m.c1 >= g.c1 && m.c1 <= g.c2)
      .map((m) => ({ r: m.r1 - g.r1, c: m.c1 - g.c1, rs: Math.min(m.r2, g.r2) - m.r1 + 1, cs: Math.min(m.c2, g.c2) - m.c1 + 1 }));
    let xml = null;
    try { xml = NexaClip.xlsXml({ rows, r0: g.r1, c0: g.c1, merges: ms, colW: colWs, rowH: rowHs, sheet: sh.name }); } catch (e) { return null; }
    return xml ? { xml, fontKeeps: !NexaClip.xlsFontKeeps || NexaClip.xlsFontKeeps(rows) } : null;
  }
  /** mso-number-format 값 → 표시 형식(없음·일반 = null · 글 = "@") - 엑셀은 형식 글자마다 \ 를 붙이고 따옴표는 \0022 로 쓴다 */
  function fmtOfMso(v) {
    let s = String(v || "").trim(); if (!s) return null;
    if (/^(["']).*\1$/.test(s)) s = s.slice(1, -1);
    s = s.replace(/\\0022/gi, "\"").replace(/\\(.)/g, "$1").trim();
    const named = { general: null, standard: "#,##0.00", "general number": null, fixed: "0.00", percent: "0.00%", scientific: "0.00E+00", "short date": "yyyy-mm-dd", "medium date": "dd-mmm-yy", "long date": "yyyy-mm-dd", "short time": "h:mm", "medium time": "h:mm AM/PM", "long time": "h:mm:ss" };  // Standard = 엑셀 기본 제공 형식 4(천 단위 쉼표 · 소수 둘째 자리)
    if (Object.prototype.hasOwnProperty.call(named, s.toLowerCase())) return named[s.toLowerCase()];
    return s;
  }
  /** 엑셀 등에서 복사한 HTML 표 → [[{text, style}]] (서식은 인라인 style 과 <style> 의 .xlNN 규칙에서) - 표가 없으면 null.
   *  표 찾기 · 칸 자리 · 칸 style 글 · 칸 글 · Excel 판정 = 공용 낮은 층(NexaHtmlGrid.htmlGrid - 남긴 차이: "loose"(<table/> 도 표) · "sheet" 규칙(.클래스만 - 쉼표 목록은 선택자마다 · 태그 규칙(td {…})은 넣지 않음 · 대소문자 그대로) · "cell" 글(&nbsp; 남김)).
   *  여기는 시트 칸 모형(값 · 서식 · 병합 · 숫자 원값 · 수식)으로 옮기기만 */
  function parseHtmlTable(html) {
    const g = NexaHtmlGrid.htmlGrid(html, { find: "loose", css: "sheet", text: "cell" }); if (!g) return null;
    const xl = NexaHtmlGrid.appOf(html) === "excel";  // Excel 이 만든 HTML - 테두리 굵기를 실제보다 얇게 적는다(.5 · 1.0 · 2.0pt → 가는 · 중간 · 굵은 - SB.fromCss)
    const toHex = (v, kind) => NexaHtmlGrid.cssColor(v, kind) || null;  // 색 읽기 = 공용 한 규칙(#hex · rgb() · 이름(엑셀은 기본 색을 이름으로 적는다) · windowtext · auto = 기본색 · window · transparent = 채움 없음 - PG-185 ④)
    const styleOf2 = (css) => {  // css = 칸의 .클래스 규칙 글 + 인라인 style(낮은 층 "sheet" - 선언 차례 그대로)
      const get = (k) => { let v = null; for (const m of css.matchAll(new RegExp(`(?:^|;)\\s*${k}\\s*:\\s*([^;]+)`, "gi"))) v = m[1].trim(); return v; };
      const o = {};
      const fw = get("font-weight"); if (fw && (fw === "bold" || +fw >= 600)) o.b = true;
      if (/italic/i.test(get("font-style") || "")) o.i = true;
      const td2 = get("text-decoration") || ""; if (/underline/i.test(td2)) o.u = true; if (/line-through/i.test(td2)) o.strike = true;
      const col = NexaHtmlGrid.autoText({ "mso-color-alt": get("mso-color-alt") }, toHex(get("color"), "text")); if (col && col !== "#000000" && col !== "#000") o.color = col;
      const bg = toHex(get("background") || get("background-color"), "fill"); if (bg && bg !== "#FFFFFF") o.fill = bg;
      const al = (get("text-align") || "").toLowerCase(); if (["left", "center", "right"].includes(al)) o.align = al;
      const va = (get("vertical-align") || "").toLowerCase(); if (va === "top") o.valign = "top"; else if (va === "middle") o.valign = "middle";
      const fs2 = /([\d.]+)pt/.exec(get("font-size") || ""); if (fs2 && +fs2[1] !== defSize()) o.size = +fs2[1];
      if (/normal/i.test(get("white-space") || "")) o.wrap = true;
      // 엑셀 HTML 의 숫자 형식 · 테두리 · 글꼴(0.25.202) - 선언 순서대로 겹쳐 쓴다(.xl 규칙의 border 뒤에 칸의 border-top:none)
      const mf = get("mso-number-format"); if (mf != null) { const f = fmtOfMso(mf); if (f === "@") o._text = true; else if (f) o.fmt = f; }
      const sides = {};
      for (const d of css.split(";")) {
        const i = d.indexOf(":"); if (i < 0) continue;
        const k = d.slice(0, i).trim().toLowerCase(), v = d.slice(i + 1).trim();
        if (k === "border") { const c2 = SB.fromCss(v, xl); for (const s of ["t", "r", "b", "l"]) sides[s] = c2; }
        else { const m2 = /^border-(top|right|bottom|left)$/.exec(k); if (m2) sides[m2[1][0]] = SB.fromCss(v, xl); }
      }
      const bd2 = SB.pack(sides); if (bd2) o.bd = bd2;  // 변 = 색(가는 실선) | {c, w(pt), dash} - 네 변이 같은 색 글이면 글 하나(공용 bdOfCss · sheetborder.js)
      const ff = (get("font-family") || "").split(",")[0].replace(/["']/g, "").trim(); if (ff && !/^(inherit|initial|serif|sans-serif|monospace)$/i.test(ff)) o._fam = ff;
      return o;
    };
    // 칸 안의 글이 모두 굵은가 - <b> · <strong> · style font-weight(bold · 600 이상)인 조상 아래(mso-bidi-font-weight 는 오른쪽에서 왼쪽 글자용이라 보지 않는다)
    const boldAt = (n, td) => { for (let x = n.parentNode; x && x !== td; x = x.parentNode) { if (/^(b|strong)$/i.test(x.nodeName)) return true; const m = /(?:^|;)\s*font-weight\s*:\s*([^;]+)/i.exec((x.getAttribute && x.getAttribute("style")) || ""); if (m) { const v = m[1].trim().toLowerCase(); return v === "bold" || +v >= 600; } } return false; };
    // 칸 안 글 조각의 글자색 - 가까운 조상(<span> · <font> · <p> …)부터 칸 앞까지 처음 색을 정한 것(.클래스 규칙 + 인라인 style · <font color>) · 없으면 칸의 색(base).
    // 색 읽기 = 공용 한 규칙(textColorOf - windowtext · auto · Word '자동' black + mso-color-alt = 기본색 ""). 검정은 시트에서 기본색과 같다(칸 color 에 검정을 두지 않는다 - 위 styleOf2)
    const declOf = (x) => { const css = [...(x.classList || [])].map((k) => g.rules[k] || "").join(";") + ";" + ((x.getAttribute && x.getAttribute("style")) || ""), d = {}; for (const m of css.matchAll(/(?:^|;)\s*(color|mso-color-alt)\s*:\s*([^;]+)/gi)) d[m[1].toLowerCase()] = m[2].trim(); return d; };
    const colorAt = (n, td, base) => {
      for (let x = n.parentNode; x && x !== td; x = x.parentNode) {
        if (x.nodeType !== 1) continue;
        const d = declOf(x); if (d.color == null && /^font$/i.test(x.nodeName) && x.getAttribute("color")) d.color = x.getAttribute("color");
        if (d.color == null) continue;
        const v = NexaHtmlGrid.textColorOf(d); if (v == null) continue;  // inherit · currentcolor · 못 읽음 = 위로
        return v === "#000000" ? "" : v;
      }
      return base;
    };
    // 칸 안 글 - 굵게(모든 조각이 굵은가)와 글자색(조각 글자 수가 가장 많은 색 · 기본색 "" 포함)을 한 번의 순회로. Word 는 굵게 · 색을 칸이 아니라 안쪽 <b> · <span> 에 싣는다(Excel 은 칸 style)
    const innerLook = (td, base) => {
      const tw = td.ownerDocument.createTreeWalker(td, 4), cnt = new Map(); let n, any = false, bold = true;
      while ((n = tw.nextNode())) { const t = n.nodeValue.replace(/\s+/g, ""); if (!t) continue; any = true; if (bold && !boldAt(n, td)) bold = false; const k = colorAt(n, td, base); cnt.set(k, (cnt.get(k) || 0) + t.length); }
      let color = base, best = -1; for (const [k, v] of cnt) if (v > best) { best = v; color = k; }
      return { bold: any && bold, color: any ? color : base };
    };
    const grid = Array.from({ length: g.rows }, () => []), fmlas = [];  // 칸 자리 = 공용 낮은 층(nexa-htmlgrid.js · span 규칙 spanAttrs - colspan 1000 · rowspan 은 표 끝까지 · 그 밖의 상한 없음) · fmlas = 칸의 x:fmla [행, 열, 수식]
    // 칸의 글(낮은 층 "cell") - 줄바꿈은 <br>(칸 안 Alt+Enter) 과 문단 경계에서만. HTML 원문의 줄바꿈 · 들여쓰기는 빈칸 하나다(엑셀은 긴 글과 <br> 뒤를 원문에서 줄을 나눠 들여 적는다 -
    // 그대로 읽으면 Enter 를 친 것처럼 줄이 갈리고 둘째 줄부터 앞에 빈칸이 붙는다). 줄 앞뒤의 빈칸은 떼고, 띄어쓰기를 지키는 &nbsp;(mso-spacerun)는 남긴다
    for (const { td, r, c, rs, cs, css, text: raw, xl } of g.cells) {  // 엑셀 넘친 글(mso-ignore:colspan)은 cs = 1(자리만 차지 - 병합 아님)
      for (let i = 0; i < rs; i++) for (let j = 0; j < cs; j++) if (i || j) grid[r + i][c + j] = { text: "", style: {} };
      const text = raw.replace(/ /g, " ").replace(/\n$/, "");
      const st = styleOf2(css), xn = xl.num, xf = xl.fmla;
      const lk = innerLook(td, st.color || "");  // Word 는 굵게 · 글자색을 칸이 아니라 안쪽 <b> · <span> 에 싣는다(Excel 은 칸 style) - 시트 글자색은 칸 단위라 가장 많은 색 하나(PG-185 ④)
      if (!st.b && lk.bold) st.b = true;
      if (lk.color) st.color = lk.color; else delete st.color;
      const num = xn != null && xn.trim() !== "" && isFinite(+xn) ? +xn : null;  // 엑셀이 준 숫자 원값(표시 글 1,234 · 12% · 날짜 대신)
      if (xl.str != null && !(xf && xf.trim())) st._text = true;  // x:str = 엑셀이 글이라고 적은 칸(일반 서식에 ' 로 친 '0012 · 옛 형식) - 글 서식(@)처럼 글 그대로(앞의 0 유지). 수식 칸의 x:str 은 글 결과값이라 수식을 살린다(PG-185)
      grid[r][c] = { text: text.trim() === "" ? "" : text, style: st, span: rs > 1 || cs > 1 ? [rs, cs] : null, ...(num != null && !st._text ? { num } : {}), ...(st._text ? { asText: true } : {}) };
      if (xf && xf.trim()) fmlas.push([r, c, xf.trim()]);
      delete st._text;
    }
    const w = Math.max(...grid.map((x) => x.length)), out = grid.map((row) => Array.from({ length: w }, (_, j) => row[j] || { text: "", style: {} }));
    // 글꼴 - 가장 많은 글꼴(원본 문서의 기본 글꼴)은 빼고 그와 다른 칸만 칸 글꼴로
    const cnt = {}; for (const row of out) for (const cell of row) if (cell.style._fam) cnt[cell.style._fam] = (cnt[cell.style._fam] || 0) + 1;
    const base = Object.keys(cnt).sort((a, b) => cnt[b] - cnt[a])[0];
    for (const row of out) for (const cell of row) { const f = cell.style._fam; delete cell.style._fam; if (f && f !== base) cell.style.font = f; }
    {  // 겹친 테두리 접기 - Excel 은 '모든 테두리'를 칸마다 네 변에 써 맞닿은 변이 두 칸에 온다 → 소유 칸(위·왼쪽 칸의 b · r) 하나로 · 값이 다르면 굵은 쪽(SB.fold - XLSX 가져오기와 같다)
      const cov = new Set(), bx = [];
      out.forEach((row, r) => row.forEach((cell, c) => { if (cell.span) for (let a = 0; a < cell.span[0]; a++) for (let b = 0; b < cell.span[1]; b++) if (a || b) cov.add((r + a) * 16384 + c + b); }));
      out.forEach((row, r) => row.forEach((cell, c) => { if (!cov.has(r * 16384 + c) && cell.style.bd) bx.push({ r, c, rs: cell.span ? cell.span[0] : 1, cs: cell.span ? cell.span[1] : 1, bd: cell.style.bd, cell }); }));
      SB.fold(bx); for (const b of bx) { if (b.bd) b.cell.style.bd = b.bd; else delete b.cell.style.bd; }
    }
    // 열 너비(<col width> · span) · 행 높이(<tr height> · style height pt) - px
    const pxOf = (el, attr) => { let px = +(el.getAttribute(attr) || 0); const m3 = new RegExp(`${attr}\\s*:\\s*([\\d.]+)\\s*(pt|px)`, "i").exec(el.getAttribute("style") || ""); if (m3) px = m3[2].toLowerCase() === "pt" ? +m3[1] / 0.75 : +m3[1]; return px > 0 ? Math.round(px) : 0; };
    const cols = []; for (const col of g.colEls) { const n = Math.max(1, Math.min(256, +(col.getAttribute("span") || 1) || 1)), px = pxOf(col, "width"); for (let i = 0; i < n; i++) cols.push(px); }
    const rows = g.trs.map((tr) => pxOf(tr, "height"));
    // Word 문서는 엑셀이 아니다 - 실물 Word HTML 머리에도 xmlns:x(…office:excel)가 있어 엑셀 꼴로 읽혀 표 + 문단(PG-179)이 표만 붙었다(0.25.225 · W14) - 판정 = 낮은 층 isExcel
    out.excel = NexaHtmlGrid.isExcel(html);
    if (cols.some(Boolean)) out.cols = cols.slice(0, w);
    if (rows.some(Boolean)) out.rows = rows;
    // 이 앱 시트가 복사한 HTML 의 x:fmla(표 왼쪽 위 = A1 기준 - copyHtml)를 수식으로(PG-181) - 같은 기기의 원본(Excel 형식 · 서버)이 없을 때 pasteHtml 이 쓴다.
    // out.fx = { formulas: [[행, 열, R1C1]](Excel 수식 받기와 같은 꼴) · lost: 되살리지 못한 x:fmla 수(절대 참조 · 이 엔진이 모르는 함수) } · out.fxAll = 보낸 쪽이 수식을 모두 x:fmla 로 실었다(data-nexa-fx="all").
    // Excel 이 준 HTML 의 x:fmla 는 받지 않는다(기준 자리가 같은 꼴인지 실물로 확인하지 못했다 - 전처럼 값 · 서버 PC 면 Excel 형식에서 수식)
    const ownHtml = /data-nexa-clip=/.test(html) && !/content=["']?Excel\.Sheet/i.test(html) && !(window.NexaClip && NexaClip.appOf && NexaClip.appOf(html) === "excel");
    if (ownHtml && fmlas.length && window.NexaClip && NexaClip.xlHtmlBack) {
      const fns = window.NexaCalc && Array.isArray(NexaCalc.FUNCS) ? NexaCalc.FUNCS : null, formulas = []; let lost = 0;
      for (const [r, c, xf] of fmlas) { const rc = NexaClip.xlHtmlBack(xf, r, c, fns); if (rc) formulas.push([r, c, rc]); else lost++; }
      out.fx = { formulas, lost };
    }
    if (ownHtml && /data-nexa-fx="all"/.test(html)) out.fxAll = true;
    return out;
  }
  /** HTML 표 붙여넣기 - 값은 입력처럼(숫자·날짜 알아봄), 서식은 칸에 · 병합은 병합으로. fx = 엑셀 수식({formulas: [[행, 열, R1C1]]} - NexaClip.xlFormulas) · at0 = 붙일 자리(기다리는 사이 선택이 바뀌어도) */
  function pasteHtml(grid, fx, at0, quiet) {  // quiet - 부르는 쪽이 이미 mutate 안이다(여러 표를 실행 취소 한 번에 - 다른 화면에서 온 표)
    const sh = sheet(), at = at0 || { r: S.sel.r1, c: S.sel.c1 }, h = grid.length, w = grid[0].length, target = { r1: at.r, c1: at.c, r2: at.r + h - 1, c2: at.c + w - 1 };
    if (!(fx && Array.isArray(fx.formulas) && fx.formulas.length) && grid.fx && grid.fx.formulas.length) fx = { formulas: grid.fx.formulas };  // 같은 기기의 원본(서버 Excel 형식)이 없으면 HTML 의 x:fmla 로(PG-181) - 같은 R1C1 길
    // 엑셀이 글로 가진 칸(XML Spreadsheet 의 ss:Type="String") - 글이 같을 때만 글로 넣는다('2026-03-27' · '1' 이 날짜 · 숫자로 바뀌지 않게)
    const xlText = new Map(); if (fx && Array.isArray(fx.texts)) for (const [tr, tc, t] of fx.texts) if (typeof t === "string") xlText.set(tr + "," + tc, t.replace(/\r\n?/g, "\n"));
    (quiet ? (fn) => fn() : mutate)(() => {
      const newMerges = [];
      for (let i = 0; i < h; i++) for (let j = 0; j < w; j++) {
        const cell = grid[i][j], k = key(at.r + i, at.c + j);
        if (grid.excel) { const o0 = { ...cellObj(sh, k) }; delete o0.fmt; putCell(sh, k, o0); }  // 엑셀에서 온 표 = 표시 형식도 원본으로(없으면 일반)
        const xs = xlText.get(i + "," + j), sq = (x) => x.replace(/\s+/g, " ").trim(), xl = xs != null && cell.num == null && cell.text !== "" && sq(cell.text) === sq(xs);  // 엑셀 원래 글(줄 끝 빈칸 · 줄바꿈 그대로)
        if ((cell.asText || xl) && cell.text !== "") { const o0 = { ...cellObj(sh, k) }; delete o0.f; delete o0.v; delete o0.sp; o0.v = xl ? xs : cell.text; putCell(sh, k, o0); }
        else if (cell.num != null) { const o0 = { ...cellObj(sh, k) }; delete o0.f; delete o0.sp; o0.v = cell.num; putCell(sh, k, o0); }
        else setInput(sh, k, cell.text);
        const o = { ...cellObj(sh, k) };
        for (const kk of ["b", "i", "u", "strike", "color", "fill", "align", "valign", "size", "wrap", ...(grid.excel ? ["bd", "font"] : [])]) delete o[kk];
        putCell(sh, k, { ...o, ...cell.style });
        if (cell.span) newMerges.push(rangeName({ r1: at.r + i, c1: at.c + j, r2: at.r + i + cell.span[0] - 1, c2: at.c + j + cell.span[1] - 1 }));
      }
      // 엑셀 수식 - R1C1 을 붙인 자리의 A1 로(계산값 v 는 엑셀 것을 그대로 두고 다시 계산한다). 시트 밖으로 나가는 참조면 값만
      let fN = 0;
      if (fx && Array.isArray(fx.formulas)) for (const [fr, fc, f] of fx.formulas) {
        if (!(fr >= 0 && fr < h && fc >= 0 && fc < w) || typeof f !== "string") continue;
        const a1 = NexaClip.r1c1ToA1(f, at.r + fr, at.c + fc); if (!a1) continue;
        const k = key(at.r + fr, at.c + fc), o = { ...cellObj(sh, k) }; delete o.sp; o.f = a1; putCell(sh, k, o); fN++;
      }
      if (fN) toast(`엑셀 수식 ${fN}개를 같이 붙였습니다`);
      // 열 너비 · 행 높이 - 아직 정하지 않은(기본) 열·행에만, 기본과 눈에 띄게 다를 때(엑셀 기본 행 20px 은 우리 기본 24px 보다 작아 건너뛴다)
      if (grid.cols) grid.cols.forEach((px, j) => { const name = colName(at.c + j); if (px > 8 && px < 2000 && Math.abs(px - DEF_W) > 4 && !(sh.cols && sh.cols[name])) (sh.cols = sh.cols || {})[name] = px; });
      if (grid.rows) grid.rows.forEach((px, i) => { const name = String(at.r + i + 1); if (px > DEF_H + 2 && px < 2000 && !(sh.rows && sh.rows[name])) (sh.rows = sh.rows || {})[name] = px; });
      const outside = (m) => m.r2 < target.r1 || m.r1 > target.r2 || m.c2 < target.c1 || m.c1 > target.c2;  // 붙인 자리에 걸친 옛 병합은 지우고 붙인 표의 병합으로
      const keep = merges(sh).filter(outside).map(rangeName);
      if (keep.length + newMerges.length) sh.merges = [...keep, ...newMerges]; else delete sh.merges;
      growSize(sh, target.r2, target.c2);
      S.sel = target; S.cur = { r: target.r1, c: target.c1 }; S.anchor = { ...S.cur };
    });
  }
  /** 표와 문단이 섞인 HTML 조각(NexaClip.htmlParts) → 지금 칸부터 위에서 아래로(PG-179) - 문단 = 한 행 한 칸(첫 열) · 표 = 표 하나만 붙일 때와 같은 pasteHtml · 실행 취소 한 번.
   *  놓는 차례는 공용 순수 함수(NexaClip.sheetParts) · 표 행 수 = 이 시트의 표 읽기(parseHtmlTable) 결과 */
  function pasteHtmlParts(parts) {
    const grids = new Map();
    for (const p of parts) if (p.kind === "table") { const g = p.html ? parseHtmlTable(p.html) : null; if (g && g.length && g[0].length) grids.set(p, g); }
    const plan = NexaClip.sheetParts(parts.filter((p) => p.kind !== "table" || grids.has(p)), (p) => grids.get(p).length);
    if (!plan.length) return;
    const sh = sheet(), t0 = { r: S.sel.r1, c: S.sel.c1 }; let r2 = t0.r, c2 = t0.c;
    mutate(() => {
      for (const it of plan) {
        if (it.kind === "table") { pasteHtml(grids.get(it.part), null, { r: t0.r + it.r, c: t0.c }, true); r2 = Math.max(r2, S.sel.r2); c2 = Math.max(c2, S.sel.c2); continue; }
        const k = key(t0.r + it.r, t0.c);
        setInput(sh, k, it.text);
        const o = { ...cellObj(sh, k) };
        for (const kk of ["b", "i", "u", "strike", "color"]) delete o[kk];
        putCell(sh, k, { ...o, ...it.style });
        r2 = Math.max(r2, t0.r + it.r);
      }
      growSize(sh, r2, c2);
      S.sel = { r1: t0.r, c1: t0.c, r2, c2 }; S.cur = { ...t0 }; S.anchor = { ...t0 };
    });
  }
  const parseTsv = NexaTable.parseTsv;  // 탭 구분 글 → 격자 - 공용(nexa-table.js · 페이지와 같은 규칙)
  /** 잘라 붙이기(같은 탭 안 - F7)의 수식 참조 - 잘라낸 범위 g 를 가리키던 참조(모든 탭의 수식 · 이름 정의 · 옮긴 칸 자신의 수식 포함)를 dr · dc 만큼 따라가게(Excel 과 같다).
   *  옮긴 칸의 다른 참조는 그대로(복사와 달리 상대 이동 없음). 범위 참조는 범위 전체가 g 안일 때만(NexaTable.cutRefs). mutate 안에서 부른다(실행 취소 한 번) */
  function cutFollow(sh, g, dr, dc) {
    if (!dr && !dc) return;
    const follow = (own) => (ends, nm) => ((nm == null ? own : sheetByName(nm, own || sh)) === sh ? NexaTable.cutRefs(ends, g, dr, dc) : ends);
    for (const s2 of S.deck.sheets) for (const raw of Object.values(s2.cells)) if (raw && typeof raw === "object" && raw.f) raw.f = rewriteFormula(raw.f, follow(s2));
    const nameDef = (v, own) => { if (typeof v !== "string" || !v) return v; const f = v[0] === "=" ? v : "=" + v, out = rewriteFormula(f, follow(own)); return v[0] === "=" ? out : out.slice(1); };  // shiftAxis 와 같은 규칙(문서 이름 = '이름!' 참조만)
    if (S.deck.names && typeof S.deck.names === "object") for (const k of Object.keys(S.deck.names)) S.deck.names[k] = nameDef(S.deck.names[k], null);
    for (const s2 of S.deck.sheets) if (s2.names && typeof s2.names === "object") for (const k of Object.keys(s2.names)) s2.names[k] = nameDef(s2.names[k], s2);
  }
  function pasteText(text) {
    if (lockedIn(S.sel)) return;
    const sh = sheet(), at = { r: S.sel.r1, c: S.sel.c1 }, clip = S.clip && text.replace(/\r\n?/g, "\n").replace(/\n$/, "") === S.clip.tsv.replace(/\r\n?/g, "\n") ? S.clip : null;
    const grid = clip ? clip.cells : parseTsv(text);
    const h = grid.length, w = Math.max(...grid.map((r) => r.length));
    const one = h === 1 && w === 1, sel = S.sel, fill = one && (sel.r1 !== sel.r2 || sel.c1 !== sel.c2);
    const target = fill ? { ...sel } : { r1: at.r, c1: at.c, r2: at.r + h - 1, c2: at.c + w - 1 };
    mutate(() => {
      if (clip && clip.cut) {  // 잘라내기 - 원래 자리를 비운다(같은 탭 안)
        const src = S.deck.sheets.find((s) => s.id === clip.ti);
        if (src) eachCell(clip.g, (r, c, k) => { if (!(src === sh && inRange(target, r, c))) delete src.cells[k]; });
      }
      eachCell(target, (r, c, k) => {
        const sr = (r - target.r1) % h, scc = (c - target.c1) % w;
        if (clip) {
          const prev = clip.cut && clip.ti === sh.id && inRange(clip.g, r, c) ? null : sh.cells[k];  // 잘라낸 자리의 옛 칸은 옮겨 가는 중 - 그 댓글을 남기지 않는다
          let v = grid[sr][scc];
          if (v != null) { v = clone(v); if (typeof v === "object" && v.f && !clip.cut) v.f = shiftFormula(v.f, r - (clip.g.r1 + sr), c - (clip.g.c1 + scc)); }
          v = SC.carry(v, prev, clip.cut && !fill);  // 댓글(cm) - 복사 · 채우기는 복제하지 않고(자리의 댓글은 남긴다) 잘라 붙이기는 옮긴다(sheetcmt.js)
          if (v == null) delete sh.cells[k]; else sh.cells[k] = v;
        } else {
          const t = (grid[sr] || [])[scc]; setInput(sh, k, t == null ? "" : t);
        }
      });
      if (clip && !fill && clip.merges && clip.merges.length) {  // 복사한 범위의 병합을 붙인 자리에 다시(붙인 자리에 걸친 옛 병합은 지운다 - 밖에서 온 표와 같다). 잘라내기면 원래 자리의 병합은 없앤다
        const hit = (g2) => (m) => !(m.r2 < g2.r1 || m.r1 > g2.r2 || m.c2 < g2.c1 || m.c1 > g2.c2), src = clip.cut ? S.deck.sheets.find((s) => s.id === clip.ti) : null;
        if (src && src !== sh) { const left = merges(src).filter((m) => !hit(clip.g)(m)).map(rangeName); if (left.length) src.merges = left; else delete src.merges; }
        const keep = merges(sh).filter((m) => !hit(target)(m) && !(src === sh && hit(clip.g)(m))).map(rangeName);
        sh.merges = [...keep, ...clip.merges.map((m) => rangeName({ r1: at.r + m.r1, c1: at.c + m.c1, r2: at.r + m.r2, c2: at.c + m.c2 }))];
      }
      if (clip && clip.cut && !fill && S.deck.sheets.find((s) => s.id === clip.ti) === sh) cutFollow(sh, clip.g, at.r - clip.g.r1, at.c - clip.g.c1);
      growSize(sh, target.r2, target.c2);
      if (clip && clip.cut) S.clip = null;
      S.sel = target; S.cur = { r: target.r1, c: target.c1 }; S.anchor = { ...S.cur };
    });
  }

  // ---------------------------------------------------------------- 골라 붙여넣기 - 서식만 · 수식만 · 행/열 바꿈 · 빈 칸 건너뛰기(PG-165 · F21 - Excel 의 '선택하여 붙여넣기')
  // 원본 = 이 화면에서 복사한 범위(S.clip - 수식 · 서식 · 병합 그대로) 또는 밖에서 온 HTML 표(parseHtmlTable → pasteHtml 을 돌린 뒤 붙이기 전 칸과 섞는다).
  // 잘라낸 것은 고를 수 없다(Excel 과 같다 - 항목을 끄고 까닭). 한 mutate(실행 취소 한 번)
  const SP_MODES = ["fmt", "formula", "transpose", "skip", "add", "sub", "mul", "div"], SP_BODY = ["v", "f", "sp"], SP_OPS = { add: "+", sub: "-", mul: "*", div: "/" };  // 연산(엑셀 '선택하여 붙여넣기 - 연산') - 붙일 자리 값 ○ 원본 값
  /** 붙이려는 글이 이 화면에서 복사한 범위인가(pasteText 와 같은 판정) → S.clip | null */
  const clipOf = (text) => (S.clip && text && text.replace(/\r\n?/g, "\n").replace(/\n$/, "") === S.clip.tsv.replace(/\r\n?/g, "\n") ? S.clip : null);
  /** 골라 붙여넣기 창에 더할 항목 - [값, 이름, 설명, 끈 까닭?] (nexa-clip special 의 more) */
  function pasteMore(d) {
    const clip = clipOf(d.plain), tbl = !clip && !d.rec && /<table[\s>]/i.test(d.html || "");
    if (!clip && !tbl) return [];
    const no = clip && clip.cut ? "잘라낸 것은 골라 붙일 수 없습니다 - 복사(Ctrl+C)한 뒤 고르세요" : "";
    return [
      ["fmt", "서식만", "값은 그대로 두고 글자 · 색 · 채움 · 테두리 · 표시 형식 · 병합만", no],
      ["formula", "수식만", "서식 없이 수식 · 값만(붙일 자리의 서식은 그대로)", no],
      ["transpose", "행/열 바꿈", "행과 열을 바꿔서 - 수식은 값으로", no],
      ["skip", "빈 칸 건너뛰기", "원본의 빈 칸은 붙일 자리의 값을 지우지 않습니다", no],
      ...[["add", "더하기"], ["sub", "빼기"], ["mul", "곱하기"], ["div", "나누기"]].map(([k, l]) => [k, `연산 - ${l}`, `붙일 자리의 값 ${SP_OPS[k]} 복사한 값(서식은 그대로 · 수식 칸은 =(수식)${SP_OPS[k]}값 · 글 칸과 원본의 빈 칸은 그대로)`, no || (clip ? "" : "이 화면에서 복사한 범위만 연산으로 붙일 수 있습니다")]),
    ];
  }
  /** 칸 하나의 결과(순수 - 단위 검사가 뗀다). t = 붙일 자리의 원래 칸 객체 · s = 원본 칸 객체(빈 칸 = {}) · fx(f) = 옮긴 자리로 고친 수식 → 새 칸 객체 | null(그대로 둔다).
   *  서식만 = 원본의 서식(값 v · 수식 f · 넘침 sp · 메모 note 빼고 모두) + 자리의 값 · 메모 / 수식만 = 자리의 서식 · 메모 + 원본의 값 · 수식 /
   *  빈 칸 건너뛰기 = 원본이 빈 칸(값 · 수식 없음)이면 null, 아니면 원본 그대로(보통 붙이기와 같다) / 행/열 바꿈 = 원본 그대로이되 수식은 계산된 값으로(보수적 - 참조를 뒤집어 옮기지 않는다) */
  function spCell(mode, t, s, fx) {
    const body = (o) => { const x = {}; for (const k of SP_BODY) if (o[k] !== undefined) x[k] = o[k]; return x; };
    const look = (o) => { const x = {}; for (const k of Object.keys(o)) if (!SP_BODY.includes(k) && k !== "note" && k !== "cm") x[k] = o[k]; return x; };
    const note = (o) => (o.note ? { note: o.note } : {});
    const moved = (o) => { const x = body(o); delete x.sp; if (x.f) x.f = fx(x.f); return x; };
    const cmt = (x) => { delete x.cm; if (t.cm) { x.cm = t.cm; delete x.note; } return x; };  // 댓글(cm) - 원본 것은 복제하지 않고 자리의 것은 남긴다(sheetcmt.js carry 와 같은 규칙)
    if (mode === "fmt") return cmt({ ...look(s), ...body(t), ...note(t) });
    if (mode === "formula") return cmt({ ...look(t), ...note(t), ...moved(s) });
    if (mode === "skip") { if ((s.v == null || s.v === "") && !s.f) return null; const x = { ...s }; if (x.f) x.f = fx(x.f); return cmt(x); }
    if (mode === "transpose") { const x = { ...s }; delete x.f; delete x.sp; return cmt(x); }
    if (SP_OPS[mode]) {  // 연산 - 원본 값(수식이면 계산값) · 빈 칸은 그대로 · 글은 그대로 · 자리의 빈 칸 = 0
      const sv = s.v, tv = t.v;
      if (sv == null || sv === "" || typeof sv !== "number" || (tv != null && tv !== "" && typeof tv !== "number")) return null;
      if (t.f) { const x = { ...t, f: `=(${String(t.f).replace(/^=/, "")})${SP_OPS[mode]}${sv}` }; delete x.v; return x; }
      const a = typeof tv === "number" ? tv : 0, r = mode === "add" ? a + sv : mode === "sub" ? a - sv : mode === "mul" ? a * sv : sv === 0 ? "#DIV/0!" : a / sv;
      return { ...t, v: typeof r === "number" ? Number(r.toPrecision(15)) : r };
    }
    return null;
  }
  /** 골라 붙여넣기의 네 항목 - 이 화면 복사면 pasteClipAs · 밖의 HTML 표면 pasteHtmlAs */
  function pasteSpecial(mode, d) {
    const clip = clipOf(d.plain);
    if (clip) { if (clip.cut) { toast("잘라낸 것은 골라 붙일 수 없습니다 - 복사(Ctrl+C)한 뒤 고르세요", 4000); return null; } return pasteClipAs(mode, clip); }
    const g = d.html ? parseHtmlTable(d.html) : null;
    if (SP_OPS[mode]) { toast("이 화면에서 복사한 범위만 연산으로 붙일 수 있습니다", 3000); return null; }
    if (g && g.length && g[0].length) return pasteHtmlAs(mode, g);
    toast("이 항목으로 붙일 표가 없습니다", 3000); return null;
  }
  /** 행/열 바꿈에서 값으로 바꾼 수식 - 매번 알린다 */
  function spLost(n) { if (!n) return; const m = `행/열을 바꿔 붙이며 수식 ${n}개는 값으로 붙였습니다`; if (!(window.NexaClip && NexaClip.notice && NexaClip.notice("spT", m, false))) toast(m, 4000); }
  /** 이 화면에서 복사한 범위를 골라 붙인다 - pasteText 의 이 화면 길과 같은 자리 · 채우기(값 하나면 고른 범위 전체) · 병합(행/열 바꿈이면 뒤집어서 · 수식만은 병합을 건드리지 않는다) */
  function pasteClipAs(mode, clip) {
    const sh = sheet(), src = clip.cells, h0 = src.length, w0 = Math.max(...src.map((r) => r.length)), tr = mode === "transpose";
    const h = tr ? w0 : h0, w = tr ? h0 : w0, sel = S.sel, fill = h === 1 && w === 1 && (sel.r1 !== sel.r2 || sel.c1 !== sel.c2);
    const target = fill ? { ...sel } : { r1: sel.r1, c1: sel.c1, r2: sel.r1 + h - 1, c2: sel.c1 + w - 1 };
    let lost = 0;
    // 빈 칸 건너뛰기: 원본 병합이 덮은 자리(왼쪽 위 칸 말고)는 빈 칸이 아니다 - 붙일 자리를 비운다(병합 밑에 옛 값이 숨어 남지 않게 · 밖 HTML 길 pasteHtmlAs 와 같다 · 0.25.224 PG-165)
    const covered = new Set(); if (mode === "skip") for (const m of clip.merges || []) for (let rr = m.r1; rr <= m.r2; rr++) for (let cc = m.c1; cc <= m.c2; cc++) if (rr !== m.r1 || cc !== m.c1) covered.add(rr + ":" + cc);
    mutate(() => {
      eachCell(target, (r, c, k) => {
        const i = (r - target.r1) % h, j = (c - target.c1) % w, si = tr ? j : i, sj = tr ? i : j, raw = (src[si] || [])[sj];
        if (covered.has(si + ":" + sj)) { delete sh.cells[k]; return; }
        const s = raw == null ? {} : typeof raw === "object" ? clone(raw) : { v: raw };
        if (tr && s.f) lost++;
        const out = spCell(mode, { ...cellObj(sh, k) }, s, (f) => shiftFormula(f, r - (clip.g.r1 + si), c - (clip.g.c1 + sj)));
        if (out) putCell(sh, k, out);
      });
      if (!fill && mode !== "formula" && !SP_OPS[mode] && clip.merges && clip.merges.length) {  // 복사한 범위의 병합(붙인 자리에 걸친 옛 병합은 지운다 - pasteText 와 같다)
        const hit = (m) => !(m.r2 < target.r1 || m.r1 > target.r2 || m.c2 < target.c1 || m.c1 > target.c2);
        const ms = clip.merges.map((m) => (tr ? { r1: m.c1, c1: m.r1, r2: m.c2, c2: m.r2 } : m));
        const all = [...merges(sh).filter((m) => !hit(m)).map(rangeName), ...ms.map((m) => rangeName({ r1: target.r1 + m.r1, c1: target.c1 + m.c1, r2: target.r1 + m.r2, c2: target.c1 + m.c2 }))];
        if (all.length) sh.merges = all; else delete sh.merges;
      }
      growSize(sh, target.r2, target.c2);
      S.sel = target; S.cur = { r: target.r1, c: target.c1 }; S.anchor = { ...S.cur };
    });
    spLost(lost);
  }
  /** 밖에서 온 HTML 표를 골라 붙인다 - 행/열 바꿈은 격자를 뒤집어(병합도 · 열 너비 · 행 높이 · 수식(x:fmla)은 버린다) pasteHtml, 나머지는 pasteHtml 을 돌린 뒤 붙이기 전 칸과 섞는다(spCell).
   *  수식만 = 서식 · 병합 · 열 너비 없이 · 붙이기 전 병합 그대로 / 서식만 = 수식(x:fmla) 없이 / 빈 칸 건너뛰기 = 원본의 빈 칸(합친 칸이 덮은 자리는 빼고)은 붙이기 전 그대로 */
  function pasteHtmlAs(mode, g0) {
    const sh = sheet(), at = { r: S.sel.r1, c: S.sel.c1 }, tr = mode === "transpose", h0 = g0.length, w0 = Math.max(...g0.map((r) => r.length));
    let g, lost = 0;
    if (tr) {
      g = Array.from({ length: w0 }, (_, i) => Array.from({ length: h0 }, (_, j) => { const c = (g0[j] || [])[i] || { text: "", style: {} }; return c.span ? { ...c, span: [c.span[1], c.span[0]] } : c; }));
      lost = g0.fx && Array.isArray(g0.fx.formulas) ? g0.fx.formulas.length : 0;
    } else {
      g = g0.map((r) => r.map((c) => (mode === "formula" ? { ...c, style: {}, span: null } : c)));
      if (mode !== "fmt" && g0.fx) g.fx = g0.fx;
      if (mode !== "formula") { if (g0.cols) g.cols = g0.cols; if (g0.rows) g.rows = g0.rows; }
    }
    if (g0.excel && mode !== "formula") g.excel = true;
    const h = g.length, w = g[0].length, area = { r1: at.r, c1: at.c, r2: at.r + h - 1, c2: at.c + w - 1 }, before = new Map(), ms0 = sh.merges ? clone(sh.merges) : null;
    eachCell(area, (r, c, k) => before.set(k, sh.cells[k] == null ? null : clone(sh.cells[k])));
    const covered = new Set(); g.forEach((row, i) => row.forEach((c, j) => { if (c && c.span) for (let a = 0; a < c.span[0]; a++) for (let b = 0; b < c.span[1]; b++) if (a || b) covered.add((i + a) + ":" + (j + b)); }));
    mutate(() => {
      pasteHtml(g, null, at, true);
      if (tr) return;
      eachCell(area, (r, c, k) => {
        const t = before.get(k), tO = t == null ? {} : typeof t === "object" ? t : { v: t }, i = r - at.r, j = c - at.c;
        if (mode === "skip") { const s = (g[i] || [])[j]; if (s && s.text === "" && s.num == null && !covered.has(i + ":" + j)) { if (t == null) delete sh.cells[k]; else sh.cells[k] = t; } return; }
        putCell(sh, k, spCell(mode, tO, { ...cellObj(sh, k) }, (f) => f));
      });
      if (mode === "formula") { if (ms0) sh.merges = ms0; else delete sh.merges; }
    });
    spLost(lost);
  }

  // ---------------------------------------------------------------- 탭
  // ---------------------------------------------------------------- 채우기 핸들 - 선택 오른쪽 아래 사각을 끌어 엑셀처럼 채운다
  // 숫자 2개 이상은 직선 추세(최소제곱), 숫자 1개는 복사(Ctrl = 1씩 증가 - 날짜는 반대로 기본이 1일씩), 글+숫자(항목1)·요일·월 목록은 이어서,
  // 수식은 상대 참조 이동($ 고정), 서식은 원본 칸을 돌아가며 복사. 범위 안으로 되끌면 빠지는 칸의 값을 지운다. 두 번 누르면 옆 열 데이터 끝까지 아래로.
  const FILL_LISTS = [
    ["일", "월", "화", "수", "목", "금", "토"], ["일요일", "월요일", "화요일", "수요일", "목요일", "금요일", "토요일"],
    ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"], ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"],
    ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
    ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"],
    ["1월", "2월", "3월", "4월", "5월", "6월", "7월", "8월", "9월", "10월", "11월", "12월"], ["1분기", "2분기", "3분기", "4분기"],
  ];
  const mod = (a, n) => ((a % n) + n) % n;
  const isDateFmt = (f) => !!f && /[yd]/i.test(f.replace(/"[^"]*"/g, "")) && !/[#0]/.test(f.replace(/"[^"]*"/g, ""));
  function fillKind(o) {
    if (o.f) return { k: "f" };
    const v = o.v;
    if (typeof v === "number") return { k: "n", v, date: isDateFmt(o.fmt) };
    if (typeof v === "string" && v !== "") {
      for (const L of FILL_LISTS) { const i = L.findIndex((x) => x.toLowerCase() === v.toLowerCase()); if (i >= 0) return { k: "l", L, i, up: v.length > 1 && v === v.toUpperCase() && v !== v.toLowerCase() }; }
      const m = /^(.*?)(\d+)(\D*)$/.exec(v);  // 마지막 숫자를 늘린다(엑셀과 같이) - 앞자리 0 은 자릿수 유지
      if (m) return { k: "t", pre: m[1], num: +m[2], post: m[3], w: m[2][0] === "0" ? m[2].length : 0 };
    }
    return { k: "s" };
  }
  function trend(ys) {  // 최소제곱 직선 a + b·x (x = 0..n-1)
    const n = ys.length, mx = (n - 1) / 2, my = ys.reduce((a, b) => a + b, 0) / n;
    let sxy = 0, sxx = 0; ys.forEach((y, x) => { sxy += (x - mx) * (y - my); sxx += (x - mx) ** 2; });
    const b = sxx ? sxy / sxx : 0; return { a: my - b * mx, b };
  }
  /** 한 줄(원본 src[0..n-1])을 위치 ks(원본 첫 칸 기준, 앞으로는 n…, 뒤로는 -1…)로 늘린 셀 객체들 */
  function fillSeries(src, ks, ctrl, vert) {
    const n = src.length, K = src.map(fillKind);
    const base = (j) => { const o = { ...src[j] }; delete o.v; delete o.f; return o; };
    const all = (k) => K.every((x) => x.k === k);
    const line = (vals) => { if (n === 1) return (k) => fix(vals[0] + k); const { a, b } = trend(vals); return (k) => fix(a + b * k); };
    if (all("n") && (n === 1 ? K[0].date !== ctrl : !ctrl)) {
      const f = line(K.map((x) => x.v)); return ks.map((k) => ({ ...base(mod(k, n)), v: f(k) }));
    }
    if (!ctrl && all("l") && K.every((x) => x.L === K[0].L)) {
      const L = K[0].L, st = n === 1 ? 1 : mod(K[1].i - K[0].i, L.length);
      if (K.every((x, j) => !j || mod(x.i - K[j - 1].i, L.length) === st)) return ks.map((k) => { const w = L[mod(K[0].i + st * k, L.length)]; return { ...base(mod(k, n)), v: K[0].up ? w.toUpperCase() : w }; });
    }
    const tnum = (x, v) => x.pre + String(Math.abs(v)).padStart(x.w, "0") + x.post;
    if (!ctrl && all("t") && K.every((x) => x.pre === K[0].pre && x.post === K[0].post)) {
      const f = line(K.map((x) => x.num)); return ks.map((k) => ({ ...base(mod(k, n)), v: tnum(K[0], Math.round(f(k))) }));
    }
    return ks.map((k) => {  // 돌아가며 복사 - 수식은 상대 이동, 글+숫자는 한 바퀴마다 +1(Ctrl 이면 그대로)
      const j = mod(k, n), x = K[j], o = { ...src[j] };
      if (x.k === "f") { o.f = shiftFormula(src[j].f, vert ? k - j : 0, vert ? 0 : k - j); delete o.v; }
      else if (x.k === "t" && !ctrl) o.v = tnum(x, x.num + Math.floor(k / n));
      return o;
    });
  }
  /** 끌어 놓은 셀 → {axis r|c, dir ±1, area 채울(또는 지울) 범위, shrink} - 범위 밖으로 더 멀리 나간 축으로 */
  function fillTarget(g, r, c) {
    const outR = r > g.r2 ? r - g.r2 : r < g.r1 ? g.r1 - r : 0, outC = c > g.c2 ? c - g.c2 : c < g.c1 ? g.c1 - c : 0;
    if (!outR && !outC) {  // 범위 안 - 줄여서 빠지는 칸을 지운다
      if (g.r2 - r >= g.c2 - c && r < g.r2) return { axis: "r", shrink: true, area: { r1: r + 1, r2: g.r2, c1: g.c1, c2: g.c2 }, keep: { ...g, r2: r } };
      if (c < g.c2) return { axis: "c", shrink: true, area: { r1: g.r1, r2: g.r2, c1: c + 1, c2: g.c2 }, keep: { ...g, c2: c } };
      return null;
    }
    if (outR >= outC) return r > g.r2 ? { axis: "r", dir: 1, area: { r1: g.r2 + 1, r2: r, c1: g.c1, c2: g.c2 } } : { axis: "r", dir: -1, area: { r1: r, r2: g.r1 - 1, c1: g.c1, c2: g.c2 } };
    return c > g.c2 ? { axis: "c", dir: 1, area: { r1: g.r1, r2: g.r2, c1: g.c2 + 1, c2: c } } : { axis: "c", dir: -1, area: { r1: g.r1, r2: g.r2, c1: c, c2: g.c1 - 1 } };
  }
  const unionRange = (a, b) => ({ r1: Math.min(a.r1, b.r1), c1: Math.min(a.c1, b.c1), r2: Math.max(a.r2, b.r2), c2: Math.max(a.c2, b.c2) });
  /** 채울 값 계산 - [{k: 셀 주소, o: 셀 객체}] (줄마다 fillSeries) */
  /** mode(자동 채우기 옵션 - NexaFill.plan)를 주면 그 방식으로 · before = 칸 → 채우기 전 값(서식만 · 서식 없이가 남길 것). mode 가 없으면 끌어 놓은 그대로(fillSeries) */
  function fillPlan(sh, g, t, ctrl, mode, before) {
    const vert = t.axis === "r", n = vert ? g.r2 - g.r1 + 1 : g.c2 - g.c1 + 1, m = vert ? t.area.r2 - t.area.r1 + 1 : t.area.c2 - t.area.c1 + 1;
    const ks = Array.from({ length: m }, (_, i) => (t.dir > 0 ? n + i : -1 - i));
    const out = [];
    for (let L = vert ? g.c1 : g.r1; L <= (vert ? g.c2 : g.r2); L++) {
      const at = (j) => (vert ? key(g.r1 + j, L) : key(L, g.c1 + j));
      const src = Array.from({ length: n }, (_, j) => cellObj(sh, at(j)));
      const objs = mode ? NexaFill.plan(src, ks, mode, { series: (s, kk, c) => fillSeries(s, kk, c, vert), shift: (f, k, j) => shiftFormula(f, vert ? k - j : 0, vert ? 0 : k - j), kind: fillKind, ctrl,
        before: ks.map((k) => { const v = before && before.get(at(k)); return v == null ? {} : typeof v === "object" ? v : { v }; }) }) : fillSeries(src, ks, ctrl, vert);
      objs.forEach((o, i) => out.push({ k: at(ks[i]), o }));
    }
    return out;
  }
  /** 채울 칸들에 쓴다 - 댓글은 복제하지 않는다(자리의 것은 남긴다) */
  function fillWrite(sh, plan) { for (const { k, o } of plan) { const n = SC.carry(o, sh.cells[k], false); putCell(sh, k, n == null ? {} : typeof n === "object" ? n : { v: n }); } }
  function doFill(g, t, ctrl) {
    if (lockedIn(t.area || g)) return;
    if (t.shrink) { clearRange(t.area); S.sel = t.keep; renderSel(); return; }
    const before = new Map();
    mutate(() => {
      const sh = sheet();
      eachCell(t.area, (r, c, k) => before.set(k, sh.cells[k] === undefined ? undefined : clone(sh.cells[k])));
      fillWrite(sh, fillPlan(sh, g, t, ctrl));
      growSize(sh, Math.max(g.r2, t.area.r2), Math.max(g.c2, t.area.c2));
    });
    FOPT = { deck: S.deck, tab: sheet().id, g, t, ctrl: !!ctrl, mode: "auto", before, top: S.undo[S.undo.length - 1] };  // 자동 채우기 옵션 단추 - 다음 편집 · 범위 밖 선택 · Esc · 탭 전환 때 사라진다
    S.sel = unionRange(g, t.area); renderSel();
  }
  let fillDblAt = -1e9;  // 핸들을 두 번 눌러(mousedown detail 2) 채운 때 - 뒤따르는 dblclick 이 한 번 더 채우지 않게
  function startFill(e) {
    e.preventDefault(); e.stopPropagation();
    closeMenu(); if (FOPT) fillOptHide();  // 열린 채우기 옵션 메뉴 · 단추 - 이 mousedown 은 document 의 메뉴 닫기에 가지 않는다(stopPropagation)
    if (S.edit) endEdit(true);
    if (e.detail >= 2) { fillDblAt = performance.now(); fillDownAuto(); return; }  // 두 번 누르기 = 아래로 자동 채우기(실제 마우스의 dblclick 은 핸들에 오지 않을 수 있어 두 번째 누름에서 바로)
    const g = clampRange(S.sel), box = $("#fillBox"), tip = $("#fillTip"), H = $("#fillHandle"), x0 = e.clientX, y0 = e.clientY;
    let tgt = null, moved = false;
    const onMove = (ev) => {
      if (ev.buttons === 0) { onUp(ev); return; }  // 마우스를 뗀 것을 놓쳤다 - 여기서 끝낸다
      if (!moved) { if (Math.abs(ev.clientX - x0) + Math.abs(ev.clientY - y0) < 4) return; moved = true; H.style.pointerEvents = "none"; }  // 실제로 끌기 시작한 뒤에만 핸들을 뚫는다(그 전에 뚫으면 두 번 누르기의 대상이 핸들이 아니게 된다)
      const el = document.elementFromPoint(ev.clientX, ev.clientY), d = el && el.closest("td[data-r]"); if (!d) return;
      tgt = fillTarget(g, +d.dataset.r, +d.dataset.c);
      if (!tgt) { box.hidden = tip.hidden = true; return; }
      place(box, tgt.shrink ? tgt.area : unionRange(g, tgt.area)); box.classList.toggle("shrink", !!tgt.shrink); box.hidden = false;
      if (tgt.shrink) { tip.hidden = true; return; }
      const a = tgt.area, lastK = tgt.axis === "r" ? key(tgt.dir > 0 ? a.r2 : a.r1, g.c1) : key(g.r1, tgt.dir > 0 ? a.c2 : a.c1);  // 미리보기 글 - 첫 줄의 마지막 칸 값
      const p = fillPlan(sheet(), g, tgt, ev.ctrlKey || ev.metaKey).find((x) => x.k === lastK), R = $("#gridIn").getBoundingClientRect();
      tip.textContent = p ? p.o.f || display(p.o) : "";
      tip.hidden = !tip.textContent; tip.style.left = (ev.clientX - R.left) / Z + 14 + "px"; tip.style.top = (ev.clientY - R.top) / Z + 16 + "px";
    };
    const onUp = (ev) => {
      removeEventListener("mousemove", onMove); removeEventListener("mouseup", onUp);
      box.hidden = tip.hidden = true; H.style.pointerEvents = "";
      if (tgt) doFill(g, tgt, ev.ctrlKey || ev.metaKey);
      focusGrid();
    };
    addEventListener("mousemove", onMove); addEventListener("mouseup", onUp);
  }
  /** 핸들 두 번 누르기 - 왼쪽(없으면 오른쪽) 이웃 열의 이어진 데이터 끝까지 아래로 채운다 */
  function fillDownAuto() {
    if (S.edit) endEdit(true);
    const sh = sheet(), g = clampRange(S.sel);
    const has = (r, c) => { if (c < 0) return false; const o = cellObj(sh, key(r, c)); return !!o.f || (o.v != null && o.v !== ""); };
    const col = has(g.r2 + 1, g.c1 - 1) ? g.c1 - 1 : has(g.r2 + 1, g.c2 + 1) ? g.c2 + 1 : -1;
    if (col < 0) return;
    let end = g.r2; while (has(end + 1, col)) end++;
    doFill(g, { axis: "r", dir: 1, area: { r1: g.r2 + 1, r2: end, c1: g.c1, c2: g.c2 } }, false);
  }

  // ---------------------------------------------------------------- 자동 채우기 옵션(엑셀의 채우기 뒤 범위 오른쪽 아래 단추) - 셀 복사 · 연속 데이터 · 서식만 · 서식 없이 · 날짜 단위 · 빠른 채우기
  // 다른 방식을 고르면 채우기 전 칸으로 되돌린 뒤 그 방식으로 다시 채운다 - 기록은 넣지 않는다(채우기 때 넣은 하나 · Ctrl+Z 한 번에 채우기 전으로). 계산은 sheetfill.js(NexaFill - 순수)
  const FILL_MODES = [["copy", "셀 복사"], ["series", "연속 데이터 채우기"], ["fmt", "서식만 채우기"], ["nofmt", "서식 없이 채우기"],
    ["day", "일 단위 채우기"], ["weekday", "평일 단위 채우기"], ["month", "월 단위 채우기"], ["year", "연 단위 채우기"], ["flash", "빠른 채우기"]];
  /** 단추가 아직 방금 한 채우기를 가리키는가 - 같은 문서 · 같은 탭 · 그 뒤 기록이 늘거나 봉인(밖의 변경)되지 않았다 · 편집 중이 아니다 */
  const fillOptLive = () => !!FOPT && S.deck === FOPT.deck && sheet() && sheet().id === FOPT.tab && S.undo[S.undo.length - 1] === FOPT.top && !S.redo.length && !S.edit;
  function fillOptHide() { FOPT = null; const b = $("#fillOptBtn"); if (b) b.hidden = true; }
  /** 원본 줄마다의 종류(fillKind) - 메뉴 항목이 뜨는 조건 · 지금 표시 */
  function fillOptKinds() {
    const F = FOPT, sh = sheet(), g = F.g, vert = F.t.axis === "r", out = [];
    for (let L = vert ? g.c1 : g.r1; L <= (vert ? g.c2 : g.r2); L++) { const K = []; for (let j = 0; j <= (vert ? g.r2 - g.r1 : g.c2 - g.c1); j++) K.push(fillKind(cellObj(sh, vert ? key(g.r1 + j, L) : key(L, g.c1 + j)))); out.push(K); }
    return out;
  }
  /** 단추 자리 - 채운 범위(원본 + 채운 칸) 오른쪽 아래 칸의 바깥 모서리 바로 아래 · 그 칸의 사분면 층(틀 고정이면 스크롤해도 칸을 따라간다) · 격자 끝이면 안쪽으로 */
  function placeFillOpt() {
    let b = $("#fillOptBtn");
    if (!FOPT) { if (b) b.hidden = true; return; }
    const U = unionRange(FOPT.g, FOPT.t.area), sel = clampRange(S.sel);
    if (!fillOptLive() || sel.r1 < U.r1 || sel.c1 < U.c1 || sel.r2 > U.r2 || sel.c2 > U.c2) { fillOptHide(); return; }  // 채운 범위 밖을 골랐다 · 편집 · 탭 전환 · 다른 편집
    if (!b) { b = document.createElement("button"); b.id = "fillOptBtn"; b.type = "button"; b.tabIndex = -1; b.title = "자동 채우기 옵션 (Alt+Shift+F10)"; b.innerHTML = '<span class="fo-i"></span>▾'; }
    const R = rectOf(U), L = paneLayer($("#selLay"), drawQ(U.r2, U.c2, frz()));
    if (b.parentNode !== L) L.appendChild(b);
    const BW = 26, BH = 18, maxX = G.colX[G.cols] || 0, maxY = G.rowY[G.rows] || 0;
    let x = R.x + R.w + 1, y = R.y + R.h + 1;
    if (x + BW > maxX) x = R.x + R.w - BW - 1;  // 격자 오른쪽 끝 - 칸 안쪽으로 접는다
    if (y + BH > maxY) y = R.y + R.h - BH - 1;
    Object.assign(b.style, { left: x + "px", top: y + "px" }); b.hidden = false;
  }
  /** 스크롤로 단추(채운 범위 끝)가 보이는 곳 밖으로 나가면 없앤다(엑셀과 같다) */
  function fillOptScroll() {
    const b = $("#fillOptBtn"); if (!FOPT || !b || b.hidden) return;
    const r = b.getBoundingClientRect(), w = $("#gridWrap").getBoundingClientRect();
    if (r.right < w.left || r.left > w.right || r.bottom < w.top || r.top > w.bottom) fillOptHide();
  }
  /** 지금 적용된 방식 - auto(끌어 놓은 그대로)면 원본 줄마다 셀 복사 · 연속 중 무엇이었는지(줄마다 다르면 표시 없음) */
  function fillOptCur(KS) {
    if (FOPT.mode !== "auto") return FOPT.mode;
    const ms = new Set(KS.map((K) => NexaFill.autoMode(K, FOPT.ctrl)));
    return ms.size === 1 ? [...ms][0] : "";
  }
  function fillOptMenu() {
    if (!fillOptLive()) { fillOptHide(); return; }
    const KS = fillOptKinds(), cur = fillOptCur(KS), ser = KS.some((K) => NexaFill.canSeries(K)), date = KS.every((K) => NexaFill.allDate(K));
    const show = (m) => (m === "series" ? ser : /^(day|weekday|month|year)$/.test(m) ? date : true);
    openMenu($("#fillOptBtn"), FILL_MODES.filter(([m]) => show(m)).map(([m, label]) => ({ label, on: m === cur, act: () => fillOptApply(m) })));
  }
  /** 고른 방식으로 다시 채운다 - 채우기 전 칸으로 되돌린 뒤. 기록은 넣지 않는다(채우기 때의 하나 = Ctrl+Z 한 번에 채우기 전으로) */
  function fillOptApply(mode) {
    if (!fillOptLive()) { fillOptHide(); return; }
    const F = FOPT, sh = sheet();
    for (const [k, v] of F.before) { if (v === undefined) delete sh.cells[k]; else sh.cells[k] = clone(v); }
    let miss = false;
    if (mode === "flash") { const p = flashPlan(sh, F.g, F.t, F.before); if (p) fillWrite(sh, p); else miss = true; }
    else fillWrite(sh, fillPlan(sh, F.g, F.t, F.ctrl, mode, F.before));
    F.mode = mode; F.busy = true;
    try { afterChange(); } finally { F.busy = false; }
    F.top = S.undo[S.undo.length - 1];
    S.sel = unionRange(F.g, F.t.area); renderSel();
    if (miss) toast("빠른 채우기 패턴을 찾지 못했습니다");
  }
  /** 칸 글(빠른 채우기의 이웃 · 예시) - 보이는 글 */
  const flashText = (sh, k) => { const o = cellObj(sh, k); return o.v == null && !o.f ? "" : display(effCell(sh.cells[k])); };
  /** 빠른 채우기의 이웃 - 채우는 줄(세로 채우기 = 열)의 왼쪽으로 이어진 열들(없으면 오른쪽) · 가로 채우기는 위(없으면 아래) 행들. lo..hi = 볼 칸 범위 */
  function flashNeighbors(sh, vert, a1, a2, lo, hi) {
    const has = (i) => { if (i < 0) return false; for (let j = lo; j <= hi; j++) if (flashText(sh, vert ? key(j, i) : key(i, j)) !== "") return true; return false; };
    const out = [];
    for (let i = a1 - 1; i >= 0 && has(i) && out.length < 8; i--) out.unshift(i);
    if (!out.length) for (let i = a2 + 1; has(i) && out.length < 8; i++) out.push(i);
    return out;
  }
  /** 빠른 채우기 계획 - 예시 = 원본 칸(g) 줄들 · 채울 칸 = t.area. 줄마다 규칙을 찾고 하나라도 못 찾으면 null */
  function flashPlan(sh, g, t, before) {
    const vert = t.axis === "r", U = unionRange(g, t.area), lo = vert ? U.r1 : U.c1, hi = vert ? U.r2 : U.c2;
    const nb = flashNeighbors(sh, vert, vert ? g.c1 : g.r1, vert ? g.c2 : g.r2, lo, hi);
    if (!nb.length) return null;
    const out = [];
    for (let L = vert ? g.c1 : g.r1; L <= (vert ? g.c2 : g.r2); L++) {
      const at = (j) => (vert ? key(j, L) : key(L, j)), rows = [];
      let num = true;
      for (let j = lo; j <= hi; j++) {
        const ex = vert ? j >= g.r1 && j <= g.r2 : j >= g.c1 && j <= g.c2, s = ex ? flashText(sh, at(j)) : null;
        if (ex && s !== "" && typeof cellObj(sh, at(j)).v !== "number") num = false;
        rows.push({ k: at(j), ex, ins: nb.map((i) => flashText(sh, vert ? key(j, i) : key(i, j))), out: s });
      }
      const r = NexaFill.flashFill(rows); if (!r.ok) return null;
      rows.forEach((x, i) => {
        if (x.ex) return;
        const b0 = before && before.get(x.k), b = b0 == null ? {} : typeof b0 === "object" ? { ...b0 } : { v: b0 }, s = r.outs[i];
        if (s == null) return;
        delete b.f; b.v = num && s !== "" && isFinite(+s) ? +s : s;
        out.push({ k: x.k, o: b });
      });
    }
    return out;
  }
  /** Ctrl+E 빠른 채우기 - 지금 열에서 위아래로 이웃 열 데이터가 이어진 범위(여러 행을 골랐으면 그 범위)의 빈 칸을 위쪽 예시로 채운다 */
  function flashFillKey() {
    if (S.edit) endEdit(true);
    const sh = sheet(), g = clampRange(S.sel), c = S.cur.c;
    const any = (r, cols) => cols.some((i) => flashText(sh, key(r, i)) !== "");
    let r1 = g.r1, r2 = g.r2;
    const probe = flashNeighbors(sh, true, c, c, Math.max(0, S.cur.r - 1), S.cur.r + 1);
    if (!probe.length) { toast("빠른 채우기 패턴을 찾지 못했습니다"); return; }
    if (r1 === r2) { while (r1 > 0 && any(r1 - 1, probe)) r1--; while (r2 + 1 < G.rows && any(r2 + 1, probe)) r2++; }
    const area = { r1, c1: c, r2, c2: c };
    if (lockedIn(area)) return;
    const rows = [];
    for (let r = r1; r <= r2; r++) { const s = flashText(sh, key(r, c)); rows.push({ k: key(r, c), ins: probe.map((i) => flashText(sh, key(r, i))), out: s === "" ? null : s }); }
    const r = rows.some((x) => x.out != null) ? NexaFill.flashFill(rows, { head: true }) : { ok: false };  // 이어진 데이터의 첫 행은 머리글일 수 있다
    const todo = r.ok ? rows.map((x, i) => ({ x, s: r.outs[i] })).filter(({ x, s }) => x.out == null && s != null) : [];
    if (!todo.length) { toast("빠른 채우기 패턴을 찾지 못했습니다"); return; }
    const num = rows.filter((x) => x.out != null).every((x) => typeof cellObj(sh, x.k).v === "number");
    mutate(() => { for (const { x, s } of todo) { const o = { ...cellObj(sh, x.k) }; delete o.f; o.v = num && isFinite(+s) ? +s : s; putCell(sh, x.k, o); } });
    S.sel = area; renderSel();
  }

  function newTabId() { const ids = new Set(S.deck.sheets.map((s) => s.id)); for (let i = 1; ; i++) { const id = "t" + String(i).padStart(2, "0"); if (!ids.has(id)) return id; } }
  function newTabName() { const ns = new Set(S.deck.sheets.map((s) => s.name.toLowerCase())); for (let i = S.deck.sheets.length + 1; ; i++) if (!ns.has("sheet" + i)) return "Sheet" + i; }
  function switchTab(i) { if (S.edit) endEdit(true); if (i === S.ti) return; S.ti = i; S.drawSel = null; $("#gridWrap").scrollTo(0, 0); renderGrid("tab"); renderTabs(); selectRange({ r1: 0, c1: 0, r2: 0, c2: 0 }); renderReqs(); if (CMT) CMT.refresh(); focusGrid(); }  // 문서는 그대로 - 그 탭의 사전 결과를 다시 쓴다(G.preps · prepDrop 하지 않음) · 스크롤을 먼저 맨 위로 - 그다음 한 번만 그린다(전에는 앞 탭의 스크롤 자리로 그리고 · A1 로 가며 또 · scroll 이벤트로 또)
  /** 테마 페이지(표지·이력·…)를 새 탭으로 - {{자리}} 는 문서 정보(vars)로 채운다 */
  function addThemePage(pg) {
    mutate(() => {
      const t = fillVars(clone(pg), docVars()); delete t.id;
      const ns = new Set(S.deck.sheets.map((s) => s.name.toLowerCase()));
      let name = String(t.name || pg.kind || "Sheet").slice(0, 31); for (let i = 2; ns.has(name.toLowerCase()); i++) name = `${String(t.name || "Sheet").slice(0, 26)} (${i})`;
      const tab = normSheet({ ...t, id: newTabId(), name }, S.deck.sheets.length);
      S.deck.sheets.push(tab); S.ti = S.deck.sheets.length - 1;
      S.sel = { r1: 0, c1: 0, r2: 0, c2: 0 }; S.cur = { r: 0, c: 0 }; S.anchor = { r: 0, c: 0 };
    });
  }
  function addTabMenu(btn) {
    const pages = (theme() && theme().pages) || [];
    if (!pages.length) { addTab(); return; }
    openMenu(btn, [{ label: "빈 탭", act: addTab }, { h: `테마 페이지 - ${theme().label || TH.name}` }, ...pages.map((pg) => ({ label: `${pg.name || pg.kind}${pg.kind && pg.kind !== pg.name ? ` (${pg.kind})` : ""}`, act: () => addThemePage(pg) }))]);
  }
  function addTab() { mutate(() => { S.deck.sheets.push({ id: newTabId(), name: newTabName(), cells: {} }); S.ti = S.deck.sheets.length - 1; S.sel = { r1: 0, c1: 0, r2: 0, c2: 0 }; S.cur = { r: 0, c: 0 }; S.anchor = { r: 0, c: 0 }; }); }
  function renameTab(i) {
    const b = $(`#tabs [data-ti="${i}"]`); if (!b) return;
    const sh = S.deck.sheets[i], inp = document.createElement("input"); inp.value = sh.name; b.replaceWith(inp); inp.focus(); inp.select();
    let done = false;
    const fin = (ok) => {
      if (done) return; done = true;
      const v = inp.value.trim();
      if (ok && v && v !== sh.name) {
        if (/[\\/?*[\]:]/.test(v) || v.length > 31) { toast("탭 이름에는 \\ / ? * [ ] : 를 쓸 수 없고 31자까지입니다(엑셀 규칙)", 4000); renderTabs(); return; }
        if (S.deck.sheets.some((s, j) => j !== i && s.name.toLowerCase() === v.toLowerCase())) { toast("같은 이름의 탭이 있습니다"); renderTabs(); return; }
        const old = sh.name;
        mutate(() => { sh.name = v; renameRefs(S.deck, old, v); });  // 수식 · 조건부 서식 · 유효성 · 이름 정의 · 차트 범위 · 칸 링크의 '옛이름!' 참조도 새 이름으로(스냅숏 - Ctrl+Z 로 함께 되돌아간다)
      } else renderTabs();
    };
    inp.addEventListener("keydown", (e) => { if (e.isComposing) return; if (e.key === "Enter") fin(true); if (e.key === "Escape") fin(false); });
    inp.addEventListener("blur", () => fin(true));
  }
  /** 페이지 설정(엑셀 페이지 레이아웃) - 탭 print {landscape, paper, scale | fitWidth · fitHeight, margins{l,r,t,b,h,f}(인치), area, titleRows, titleCols, breaks{rows, cols}, header, footer, gridlines, headings, centerH, centerV}.
   *  여백은 cm 로 보이고 인치로 저장한다. 화면 인쇄 미리 보기는 없다 - 엑셀로 내보낼 때 쓰인다 */
  function pageSetup(i) {
    if (S.edit) endEdit(true);
    const sh = S.deck.sheets[i], p = sh.print || {}, d0 = S.deck, mg = p.margins || {};
    const MG = [["t", "위", 0.75], ["b", "아래", 0.75], ["l", "왼쪽", 0.7], ["r", "오른쪽", 0.7], ["h", "머리글", 0.3], ["f", "바닥글", 0.3]];
    const PAPERS = [[9, "A4"], [8, "A3"], [11, "A5"], [12, "B4 (JIS)"], [13, "B5 (JIS)"], [1, "Letter"], [5, "Legal"]];
    const cm = (inch) => Math.round(inch * 2.54 * 100) / 100, fit = p.fitWidth != null || p.fitHeight != null;
    document.querySelectorAll(".fmtDlg").forEach((x) => x.remove());
    const dlg = document.createElement("div"); dlg.className = "fmtDlg";
    const chk = (k, l) => `<label><input type="checkbox" data-k="${k}"${p[k] ? " checked" : ""}> ${esc(l)}</label>`;
    dlg.innerHTML = `<b>페이지 설정 - ${esc(sh.name)}</b>
      <div class="sec"><h4>페이지</h4><div class="row">방향 <select data-k="or"><option value="">세로</option><option value="l"${p.landscape ? " selected" : ""}>가로</option></select> 용지 <select data-k="paper"><option value="">기본</option>${PAPERS.map(([n, l]) => `<option value="${n}"${+p.paper === n ? " selected" : ""}>${l}</option>`).join("")}${p.paper && !PAPERS.some(([n]) => n === +p.paper) ? `<option value="${+p.paper}" selected>용지 ${+p.paper}</option>` : ""}</select></div>
        <div class="row"><label><input type="radio" name="pgfit" data-k="byScale"${fit ? "" : " checked"}> 배율</label> <input type="number" data-k="scale" min="10" max="400" value="${+p.scale || 100}" style="width:60px">% <label><input type="radio" name="pgfit" data-k="byFit"${fit ? " checked" : ""}> 한 쪽에 맞춤 - 가로</label> <input type="number" data-k="fw" min="0" value="${p.fitWidth != null ? +p.fitWidth : 1}" style="width:48px"> × 세로 <input type="number" data-k="fh" min="0" value="${p.fitHeight != null ? +p.fitHeight : 0}" style="width:48px" title="0 = 자동"> 쪽</div></div>
      <div class="sec"><h4>여백 (cm)</h4><div class="row">${MG.map(([k, l, dft]) => `${l} <input type="number" step="0.1" min="0" data-k="m${k}" value="${cm(mg[k] != null ? +mg[k] : dft)}" style="width:56px">`).join(" ")}</div>
        <div class="row">${chk("centerH", "가로 가운데")}${chk("centerV", "세로 가운데")}</div></div>
      <div class="sec"><h4>머리글 / 바닥글</h4><div class="row">머리글 <input data-k="header" value="${esc(p.header || "")}" placeholder="&C&P / &N" style="flex:1"></div><div class="row">바닥글 <input data-k="footer" value="${esc(p.footer || "")}" placeholder="&L&D &R&F" style="flex:1"></div>
        <div class="hint">엑셀 코드 - &L 왼쪽 · &C 가운데 · &R 오른쪽 · &P 쪽 번호 · &N 전체 쪽 · &D 날짜 · &F 파일 이름 · &A 탭 이름</div></div>
      <div class="sec"><h4>시트</h4><div class="row">인쇄 영역 <input data-k="area" value="${esc(p.area || "")}" placeholder="A1:F30" style="width:110px"> 반복할 행 <input data-k="titleRows" value="${esc(p.titleRows || "")}" placeholder="1:2" style="width:64px"> 반복할 열 <input data-k="titleCols" value="${esc(p.titleCols || "")}" placeholder="A:B" style="width:64px"></div>
        <div class="row">쪽 나누기 - 이 행 뒤 <input data-k="bRows" value="${esc(((p.breaks || {}).rows || []).join(","))}" placeholder="20,40" style="width:100px"> 이 열 뒤 <input data-k="bCols" value="${esc(((p.breaks || {}).cols || []).join(","))}" placeholder="6" style="width:70px" title="열 번호(A = 1)"></div>
        <div class="row">${chk("gridlines", "눈금선 인쇄")}${chk("headings", "행/열 머리글 인쇄")}</div></div>
      <div class="acts"><span class="hint">엑셀로 내보낼 때 쓰입니다 · Enter = 확인 · Esc = 닫기</span><span style="flex:1"></span><button class="chip sm" data-d="no">취소</button><button class="chip sm primary" data-d="ok">확인</button></div>`;
    document.body.appendChild(dlg);
    const g = (k) => dlg.querySelector(`[data-k="${k}"]`);
    const close = () => { dlg.remove(); focusGrid(); };
    const nums = (s) => [...new Set(String(s || "").split(/[,\s]+/).map((x) => Math.round(+x)).filter((x) => x > 0))].sort((a, b) => a - b);
    const ok = () => {
      const n = {};
      if (g("or").value === "l") n.landscape = true;
      if (g("paper").value) n.paper = +g("paper").value;
      if (g("byFit").checked) { const w = Math.max(0, Math.round(+g("fw").value || 0)), h = Math.max(0, Math.round(+g("fh").value || 0)); if (w) n.fitWidth = w; if (h) n.fitHeight = h; else if (!w) n.fitWidth = 1; }
      else { const s = Math.round(+g("scale").value || 100); if (s !== 100) n.scale = Math.max(10, Math.min(400, s)); }
      const m = {}; for (const [k, , dft] of MG) { const v = Math.round((+g("m" + k).value || 0) / 2.54 * 1000) / 1000; if (Math.abs(v - dft) > 0.005) m[k] = v; }
      if (Object.keys(m).length) n.margins = m;
      for (const k of ["centerH", "centerV", "gridlines", "headings"]) if (g(k).checked) n[k] = true;
      for (const k of ["header", "footer"]) if (g(k).value) n[k] = g(k).value;
      const area = g("area").value.trim().toUpperCase().replace(/\$/g, ""), tr = g("titleRows").value.trim().replace(/\$/g, ""), tc = g("titleCols").value.trim().toUpperCase().replace(/\$/g, "");
      if (area && !parseRange(area)) { toast("인쇄 영역은 A1:F30 꼴로 적으세요"); return; } if (area) n.area = area;
      if (tr && !/^\d+:\d+$/.test(tr)) { toast("반복할 행은 1:2 꼴로 적으세요"); return; } if (tr) n.titleRows = tr;
      if (tc && !/^[A-Z]{1,3}:[A-Z]{1,3}$/.test(tc)) { toast("반복할 열은 A:B 꼴로 적으세요"); return; } if (tc) n.titleCols = tc;
      const br = nums(g("bRows").value), bc = nums(g("bCols").value); if (br.length || bc.length) n.breaks = { ...(br.length ? { rows: br } : {}), ...(bc.length ? { cols: bc } : {}) };
      close(); if (S.deck !== d0) return;
      if (JSON.stringify(n) === JSON.stringify(sh.print || {})) return;
      mutate(() => { if (Object.keys(n).length) sh.print = n; else delete sh.print; });
    };
    dlg.addEventListener("click", (e) => { const b = e.target.closest("[data-d]"); if (b) (b.dataset.d === "ok" ? ok : close)(); });
    dlg.addEventListener("keydown", (e) => { e.stopPropagation(); if (e.key === "Escape") close(); if (e.key === "Enter" && e.target.tagName !== "SELECT") { e.preventDefault(); ok(); } });
    g("or").focus();
  }
  // ---------------------------------------------------------------- 시트 보호 - 탭 protect {allow[엑셀 속성 이름], pw?(가져온 해시 - 보존만)} · 칸 unlock(잠금 풀림) · hideF(수식 숨김)
  const PROT = [["selectLockedCells", "잠긴 셀 선택"], ["selectUnlockedCells", "잠기지 않은 셀 선택"], ["formatCells", "셀 서식"], ["formatColumns", "열 서식"], ["formatRows", "행 서식"],
    ["insertColumns", "열 삽입"], ["insertRows", "행 삽입"], ["insertHyperlinks", "하이퍼링크 삽입"], ["deleteColumns", "열 삭제"], ["deleteRows", "행 삭제"], ["sort", "정렬"],
    ["autoFilter", "자동 필터 사용"], ["pivotTables", "피벗 테이블"], ["objects", "개체 편집"], ["scenarios", "시나리오 편집"]];
  const PROT_DEF = ["selectLockedCells", "selectUnlockedCells"];
  /** 보호된 탭에서 범위에 잠긴 칸(unlock 이 없는 칸)이 있으면 알리고 true - what = 허용 항목(formatCells 등)이 켜져 있으면 막지 않는다. 잠기지 않은 칸은 늘 고칠 수 있다(엑셀과 같다) */
  function lockedIn(g, what) {
    const sh = sheet(), p = sh && sh.protect; if (!p || typeof p !== "object") return false;
    if (what && (Array.isArray(p.allow) ? p.allow : PROT_DEF).includes(what)) return false;
    const gg = clampRange(g); let n = 0;
    for (let r = gg.r1; r <= gg.r2; r++) for (let c = gg.c1; c <= gg.c2; c++) {
      if (++n > 50000) break;
      if (!effCell(sh.cells[key(r, c)]).unlock) { toast("보호된 시트의 잠긴 칸입니다 - 탭 오른쪽 메뉴 '시트 보호 해제' 뒤에 고치세요", 3500); return true; }
    }
    return false;
  }
  /** 시트 보호 창 - 허용할 것 고르기(엑셀 '시트 보호' 목록). 암호는 만들지 않는다(암호 없는 보호) */
  function protectDialog(i) {
    const sh = S.deck.sheets[i], d0 = S.deck;
    document.querySelectorAll(".fmtDlg").forEach((x) => x.remove());
    const dlg = document.createElement("div"); dlg.className = "fmtDlg";
    dlg.innerHTML = `<b>시트 보호 - ${esc(sh.name)}</b>
      <div class="sec"><h4>이 시트의 모든 사용자에게 허용할 내용</h4>${PROT.map(([k, l]) => `<div class="row"><label><input type="checkbox" data-k="${k}"${PROT_DEF.includes(k) ? " checked" : ""}> ${esc(l)}</label></div>`).join("")}
        <div class="hint">잠긴 칸(셀 서식 → 보호 → 잠금 - 기본)은 고칠 수 없습니다. 암호는 걸지 않습니다(엑셀에서 연 사람도 바로 해제할 수 있습니다)</div></div>
      <div class="acts"><span style="flex:1"></span><button class="chip sm" data-d="no">취소</button><button class="chip sm primary" data-d="ok">보호</button></div>`;
    document.body.appendChild(dlg);
    const close = () => { dlg.remove(); focusGrid(); };
    const ok = () => { const allow = PROT.map(([k]) => k).filter((k) => dlg.querySelector(`[data-k="${k}"]`).checked); close(); if (S.deck !== d0) return; mutate(() => { sh.protect = { allow }; }); toast(`"${sh.name}" 을 보호했습니다 - 잠긴 칸은 고칠 수 없습니다`); };
    dlg.addEventListener("click", (e) => { const b = e.target.closest("[data-d]"); if (b) (b.dataset.d === "ok" ? ok : close)(); });
    dlg.addEventListener("keydown", (e) => { e.stopPropagation(); if (e.key === "Escape") close(); if (e.key === "Enter") { e.preventDefault(); ok(); } });
    dlg.querySelector("input").focus();
  }
  function unprotect(i) {
    const sh = S.deck.sheets[i], p = sh.protect || {};
    if (p.pw && (p.pw.legacy || p.pw.hash)) { toast("암호가 있어 해제할 수 없습니다 - 엑셀에서 암호로 해제하세요(보호는 그대로 둡니다)", 4500); return; }
    mutate(() => { delete sh.protect; }); toast(`"${sh.name}" 의 보호를 풀었습니다`);
  }
  /** 탭 색(엑셀 탭 색) - 공용 색 창 · 없음 = 지움 */
  function tabColor(i) {
    const sh = S.deck.sheets[i], b = $(`#tabs [data-ti="${i}"]`);
    const put = (v) => { if (S.deck.sheets[i] !== sh) return; mutate(() => { if (/^#[0-9a-f]{6}$/i.test(v || "")) sh.tabColor = v.toUpperCase(); else delete sh.tabColor; }); };
    if (window.NexaColor && b) NexaColor.open(b, { value: sh.tabColor || "", groups: colorGroups(), lastKey: "tab", noneLabel: "색 없음", onPick: put });
    else ask("탭 색 - #RRGGBB (비우면 지움)", sh.tabColor || "", { title: "탭 색" }).then((v) => { if (v != null) put(v.trim()); });
  }
  function tabMenu(e, i) {
    e.preventDefault();
    const sh = S.deck.sheets[i], n = S.deck.sheets.length;
    openMenu({ x: e.clientX, y: e.clientY }, [
      { h: `${sh.name} · id ${sh.id}` },
      { label: "이름 바꾸기", act: () => renameTab(i) },
      { label: "왼쪽으로 옮기기", disabled: i === 0, act: () => mutate(() => { const a = S.deck.sheets; [a[i - 1], a[i]] = [a[i], a[i - 1]]; S.ti = i - 1; }) },
      { label: "오른쪽으로 옮기기", disabled: i === n - 1, act: () => mutate(() => { const a = S.deck.sheets; [a[i + 1], a[i]] = [a[i], a[i + 1]]; S.ti = i + 1; }) },
      { label: "복제", act: () => mutate(() => { const c = clone(sh); c.id = newTabId(); c.name = (sh.name + " (2)").slice(0, 31); SC.reid(c, cmNewId); S.deck.sheets.splice(i + 1, 0, c); S.ti = i + 1; }) },
      "-",
      { label: "탭 색…", act: () => tabColor(i) },
      { label: "페이지 설정…", act: () => pageSetup(i) },
      sh.protect ? { label: "시트 보호 해제", act: () => unprotect(i) } : { label: "시트 보호…", act: () => protectDialog(i) },
      { label: sh.hidden ? "숨기기 취소" : "숨기기", disabled: !tabHideOk(i), act: () => tabHide(i) },  // 숨긴 탭은 흐리게 남는다(고칠 수 있게) · 보이는 탭이 하나면 숨기지 않는다(엑셀과 같다)
      ...(S.deck.sheets.some((t) => t.hidden) ? [{ label: "숨긴 시트", sub: S.deck.sheets.map((t, j) => (t.hidden ? { label: `${t.name} 숨기기 취소`, act: () => mutate(() => { delete S.deck.sheets[j].hidden; }) } : null)).filter(Boolean) }] : []),
      { label: "행·열 머리글 표시(엑셀)", on: sh.headers !== false, act: () => mutate(() => { if (sh.headers === false) delete sh.headers; else sh.headers = false; }) },  // 엑셀 보기 → 머리글 - 이 편집기는 늘 머리글을 보인다(편집에 필요) · 내보낼 때 그대로
      "-",
      { label: "탭 삭제", disabled: n <= 1, act: () => tabDelete(i) },
    ]);
  }
  /** 탭 숨기기 · 숨기기 취소 - 숨긴 탭은 흐리게 남는다(고칠 수 있게) · 보이는 탭이 하나면 숨기지 않는다(엑셀과 같다) */
  const tabHideOk = (i) => { const sh = S.deck.sheets[i]; return !!sh && (!!sh.hidden || S.deck.sheets.filter((t) => !t.hidden).length > 1); };
  function tabHide(i) { const sh = S.deck.sheets[i]; if (!sh || !tabHideOk(i)) return; mutate(() => { if (sh.hidden) delete sh.hidden; else sh.hidden = true; }); }
  /** 탭 삭제(묻고 - Ctrl+Z 로 되돌린다) · 마지막 탭은 지우지 않는다 */
  async function tabDelete(i) { const sh = S.deck.sheets[i]; if (!sh || S.deck.sheets.length <= 1) return; const d0 = S.deck; if (!((await sure(`탭 "${sh.name}" 을 지울까요? (Ctrl+Z 로 되돌릴 수 있습니다)`, { title: "탭 삭제", ok: "지우기", danger: true })) && sameDoc(d0)) || S.deck.sheets.length <= 1) return; mutate(() => { S.deck.sheets.splice(i, 1); S.ti = Math.max(0, Math.min(S.ti, S.deck.sheets.length - 1)); }); }

  // ---------------------------------------------------------------- 기능 찾기 · 넣기 패널(공용 nexa-cmd.js) - 실행은 도구줄 · 칸 메뉴 · 탭 메뉴가 부르던 함수 그대로(새 동작 없음)
  //   넣기(ins) = 도구줄 '＋ 넣기 ▾' 패널의 묶음(칸 오른쪽 클릭 '넣기 ›'와 같은 함수 · 같은 자리 = 지금 칸) · 나머지는 기능 찾기(Alt+Q · 🔍 · ⋯ 맨 위)에서만
  const WHY_FX = "수식을 고치는 중에", WHY_FILL = "방금 채우기를 한 뒤", WHY_DV = "목록이 있는 칸에서", WHY_VBA = "VBA 가 든 문서에서", WHY_TAB = "탭이 둘 이상일 때";
  const SHEET_SHAPE_ICON = { rect: "▭", round: "▢", ellipse: "◯", line: "╱", arrow: "→" };
  // ---------------------------------------------------------------- 엑셀 가져오기가 한도(5000행·200열)로 잘린 시트 - '제한 없이 다시 가져오기'(0.26.60)
  //   새 문서 창(nexa-newdoc.js) · '자세히' 창(sheetnew.js)이 잘린 문서 id 를 sessionStorage nexaImportCut 에 남긴다 → 열린 시트가 띠(#importNotice - 엔진 알림 띠 #engNotice 와 같은 모양)를 띄운다.
  //   다시 가져오기 = POST /api/decks {action:"reimport", id, noLimit:true} - 서버가 가져온 뒤 고치지 않았을 때만 같은 id 로 다시 만든다(아니면 409 까닭) · 끝나면 문서를 다시 읽는다(새로 고침)
  //   S.importCut = 이 창에서 연 문서가 잘린 가져오기인가(띠를 띄울 때 참 · 409 면 거짓) - 문서에 저장하지 않는다
  const WHY_REIMP = "엑셀에서 가져올 때 5,000행 · 200열 한도로 잘린 시트를, 고치기 전에";
  function importCutNotice() {
    let id = ""; try { id = sessionStorage.getItem("nexaImportCut") || ""; } catch (e) { /* 저장소 없음 */ }
    if (!id || id !== S.id) return;
    S.importCut = true;
    let el = $("#importNotice");
    if (!el) { el = document.createElement("div"); el.id = "importNotice"; el.setAttribute("role", "status"); const h = $("#engNotice") || $("header"); if (h) h.after(el); else document.body.prepend(el); }
    el.style.cssText = "margin:8px 12px 0;padding:8px 10px 8px 14px;border-radius:12px;background:#FFF1D6;color:#5A3B00;display:flex;align-items:center;gap:8px;flex-wrap:wrap";
    el.innerHTML = `<span id="importNoticeMsg">큰 파일이라 5,000행 · 200열까지만 가져왔습니다</span><span style="flex:1"></span><button type="button" class="chip sm primary" id="importNoticeGo">제한 없이 다시 가져오기</button><button type="button" class="chip sm" id="importNoticeClose" title="닫기">✕</button>`;
    el.querySelector("#importNoticeGo").addEventListener("click", () => reimportFull(false));
    el.querySelector("#importNoticeClose").addEventListener("click", () => { el.remove(); window.dispatchEvent(new Event("resize")); });
    window.dispatchEvent(new Event("resize"));
  }
  const REIMPORT_ASK = "가져온 뒤 문서가 바뀌었습니다. 다시 가져오면 그 뒤에 고친 내용은 사라집니다(이전 판은 기록에 남습니다). 계속할까요?";
  async function reimportFull(force) {
    if (!S.importCut) { toast(WHY_REIMP + " 다시 가져올 수 있습니다", 4000); return; }
    if (S.dirty || S.edit) { toast("고친 것이 있어 다시 가져오지 않습니다 - 고친 것을 잃지 않도록(새 문서 창에서 '큰 파일도 전부 가져오기'를 켜고 새로 가져오세요)", 6000); return; }
    const el = $("#importNotice"), msg = el && el.querySelector("#importNoticeMsg"), go = el && el.querySelector("#importNoticeGo");
    if (go) go.disabled = true;
    if (msg) msg.textContent = "다시 가져오는 중… 큰 파일은 몇 분 걸릴 수 있습니다"; else toast("다시 가져오는 중… 큰 파일은 몇 분 걸릴 수 있습니다", 4000);
    const r = await api("POST", "/api/decks", force ? { action: "reimport", id: S.id, noLimit: true, force: true } : { action: "reimport", id: S.id, noLimit: true });
    if (!force && r.status === 409 && r.data && r.data.code === "changed") {  // 가져온 뒤 바뀜(다시 계산 말고 다른 것) - 물어보고 예면 force 로 다시 · 띠 단추는 남긴다
      if (msg) msg.textContent = "큰 파일이라 5,000행 · 200열까지만 가져왔습니다";
      if (go) go.disabled = false;
      if (await NexaDialog.confirm(REIMPORT_ASK, { title: "제한 없이 다시 가져오기", ok: "다시 가져오기" })) await reimportFull(true);
      return;
    }
    if (!r.ok || !r.data || !r.data.id) {
      const why = "다시 가져오지 못했습니다: " + ((r.data && r.data.error) || r.status);
      if (msg) msg.textContent = why; else toast(why, 6000);
      if (go) go.disabled = false;
      if (r.status === 409 && !(r.data && r.data.code === "changed")) { S.importCut = false; if (go) go.hidden = true; try { sessionStorage.removeItem("nexaImportCut"); } catch (e) { /* 저장소 없음 */ } }
      return;
    }
    try {
      sessionStorage.removeItem("nexaImportCut");
      const w = r.data.warnings || [];
      if (w.length) sessionStorage.setItem("nexaImportWarn", w.slice(0, 6).join("\n")); else sessionStorage.removeItem("nexaImportWarn");
    } catch (e) { /* 안내만 */ }
    location.reload();  // 다시 만든 문서를 처음부터 읽는다(실행 취소 · 기준본도 새 판으로)
  }
  /** 도구줄 단추를 누른 것과 같은 길(⋯ 넘침 창 안에 있어도 - 도구줄의 click 위임이 받는다) */
  const tool = (sel) => { const b = $(`#tools ${sel}`); if (b) b.click(); };
  function sheetCommands() {
    const SX = window.NexaSheetX, CH = window.NexaSheetChart, x = (f) => () => { if (S.edit) endEdit(true); return f(); };
    const chartKinds = (window.Render && window.Render.chartKinds) || [["column", "▮▮", "세로 막대"]];
    const ins = [
      ...NexaShape.kindList("sheet").map(([k, l]) => ({ id: "ins:shape:" + k, ins: "도형", icon: SHEET_SHAPE_ICON[k] || "▭", label: l, kw: `도형 shape ${k}${k === "arrow" ? " 화살표 arrow 선 line" : k === "line" ? " 선 line" : ""}`, run: x(() => insertShape(k)) })),
      { id: "ins:textbox", ins: "글 상자 · 그림", icon: "▤", label: "글 상자", kw: "text box textbox 글상자 글 상자", run: x(() => insertShape("rect", true)) },
      { id: "ins:image", ins: "글 상자 · 그림", icon: "🖼", label: "그림…", kw: "image picture photo 그림 사진 파일", run: x(() => pickImages()) },
      ...(CH ? chartKinds.map(([k, i, l]) => ({ id: "ins:chart:" + k, ins: "차트", icon: i, label: l, kw: `차트 chart graph 그래프 ${k}`, run: x(() => CH.insert(k)) })) : []),
      { id: "ins:link", ins: "칸에 달기", icon: "🔗", label: "링크…", key: "Ctrl+K", kw: "link hyperlink 링크 주소", run: x(() => insertLink()) },
      { id: "ins:note", ins: "칸에 달기", icon: "🗒", label: "메모", key: "Shift+F2", kw: "note memo 메모", run: x(() => noteEdit()) },
      ...(CMT ? [{ id: "ins:comment", ins: "칸에 달기", icon: "💬", label: "새 댓글", key: "Ctrl+Alt+M", kw: "comment 댓글", disabled: () => !!CMT.menuItem().disabled, why: "댓글을 달 수 있는 자리에서", run: () => CMT.menuItem().act() }] : []),
    ].map((c) => ({ group: "넣기 · " + c.ins, ...c }));
    const sx = (f) => () => { if (SX) { if (S.edit) endEdit(true); f(SX); } };
    const cmds = [
      // 칸 · 편집
      { id: "save", group: "칸 · 편집", label: "저장", key: "Ctrl+S", kw: "save 저장", run: () => save() },
      { id: "undo", group: "칸 · 편집", label: "실행 취소", key: "Ctrl+Z", kw: "undo 되돌리기", run: () => { undo(); focusGrid(); } },
      { id: "redo", group: "칸 · 편집", label: "다시 실행", key: "Ctrl+Y", kw: "redo", run: () => { redo(); focusGrid(); } },
      { id: "flash", group: "칸 · 편집", label: "빠른 채우기", key: "Ctrl+E", kw: "flash fill 빠른 채우기 패턴", run: () => flashFillKey() },
      { id: "fillDown", group: "칸 · 편집", label: "아래로 채우기", key: "Ctrl+D", kw: "fill down 채우기 아래", run: sx((X) => X.fillDir(true)) },
      { id: "fillRight", group: "칸 · 편집", label: "오른쪽으로 채우기", key: "Ctrl+R", kw: "fill right 채우기 오른쪽", run: sx((X) => X.fillDir(false)) },
      { id: "fillOpt", group: "칸 · 편집", label: "자동 채우기 옵션", key: "Alt+Shift+F10", kw: "auto fill options 자동 채우기 옵션 연속 복사", disabled: () => !fillOptLive(), why: WHY_FILL, run: () => fillOptMenu() },
      { id: "paste", group: "칸 · 편집", label: "붙여넣기", key: "Ctrl+V", kw: "paste 붙여넣기", run: () => menuPaste() },
      { id: "pasteSpecial", group: "칸 · 편집", label: "골라 붙여넣기…", key: "Ctrl+Alt+V", kw: "paste special 골라 붙여넣기 값만 서식만 수식만 행 열 바꿈", run: () => { if (S.edit) endEdit(true); if (DRW && DRW.pasteSpecial) DRW.pasteSpecial(); } },  // Ctrl+Alt+V 와 같은 창(공용 nexa-objects openSpecial - 키 처리와 같은 함수)
      { id: "dvPick", group: "칸 · 편집", label: "유효성 목록 열기", key: "Alt+↓", kw: "dropdown list validation 유효성 목록 드롭다운", disabled: () => !SX || !$("#dvBtn") || $("#dvBtn").hidden, why: WHY_DV, run: sx((X) => X.dvPick()) },
      { id: "f4", group: "칸 · 편집", label: "참조 절대/상대 바꾸기", key: "F4", kw: "absolute relative reference f4 참조 절대 상대 $", disabled: () => !S.edit, why: WHY_FX, run: () => pointF4(ED()) },
      { id: "fxBar", group: "칸 · 편집", label: "수식 입력줄 넓히기/접기", key: "Ctrl+Shift+U", kw: "formula bar expand 수식 입력줄 넓히기 펼치기", run: () => { const b = $("#fxTog"); if (b) b.click(); } },
      { id: "clear", group: "칸 · 편집", label: "내용 지우기", key: "Delete", kw: "clear contents 내용 지우기", run: () => clearRange(S.sel) },
      { id: "findBox", group: "칸 · 편집", label: "찾기", key: "Ctrl+F", kw: "find search 찾기 검색", run: sx((X) => X.findBox(false)) },
      { id: "replace", group: "칸 · 편집", label: "찾기·바꾸기", key: "Ctrl+H", kw: "find replace 찾기 바꾸기", run: sx((X) => X.findBox(true)) },
      { id: "gotoSpecial", group: "칸 · 편집", label: "이동 옵션…", kw: "go to special 이동 옵션 빈 셀 수식 상수", run: sx((X) => X.gotoSpecial()) },
      // 서식
      { id: "format", group: "서식", label: "셀 서식…", key: "Ctrl+1", kw: "format cells 셀 서식 표시 형식 맞춤 글꼴", run: x(() => formatDialog()) },
      { id: "merge", group: "서식", label: "셀 병합 / 병합 해제", kw: "merge cells 병합 합치기", run: x(() => { toggleMerge(); focusGrid(); }) },
      { id: "border", group: "서식", label: "테두리…", kw: "border 테두리 선", run: () => tool('[data-t="border"]') },
      { id: "borderLast", group: "서식", label: "테두리 - 마지막 설정 다시 적용", kw: "border repeat 테두리 다시", run: () => tool('[data-t="borderlast"]') },
      { id: "pct", group: "서식", label: "백분율 형식", key: "Ctrl+Shift+%", kw: "percent 백분율 % 표시 형식", run: () => { numFmt("pct"); focusGrid(); } },
      { id: "comma", group: "서식", label: "쉼표 스타일(천 단위 구분)", key: "Ctrl+Shift+!", kw: "comma thousands 쉼표 천 단위 표시 형식", run: () => { numFmt("comma"); focusGrid(); } },
      { id: "wrap", group: "서식", label: "줄바꿈", kw: "wrap text 줄바꿈 자동 줄 바꿈", run: () => tool('[data-t="wrap"]') },
      { id: "paintFmt", group: "서식", label: "서식 복사", kw: "format painter 서식 복사 붓", run: sx((X) => X.paintArm(false)) },
      { id: "cfNew", group: "서식", label: "조건부 서식 - 새 규칙…", kw: "conditional formatting 조건부 서식 규칙", run: sx((X) => X.condDialog()) },
      { id: "cfManage", group: "서식", label: "조건부 서식 - 규칙 관리…", kw: "conditional formatting manage 조건부 서식 규칙 관리", run: sx((X) => X.condManage()) },
      { id: "theme", group: "서식", label: "시트 테마…", kw: "theme 테마 색", run: () => themeMenu($("#themeChip")) },
      { id: "fontSet", group: "서식", label: "글꼴 세트…", kw: "font set 글꼴 세트 서체", run: () => fontMenu($("#fontChip")) },
      // 행 · 열
      { id: "insCells", group: "행 · 열", label: "삽입(행 · 열 · 셀)", key: "Ctrl++", kw: "insert row column cells 삽입 행 열 셀 넣기", run: x(() => insDel(false)) },
      { id: "delCells", group: "행 · 열", label: "삭제(행 · 열 · 셀)", key: "Ctrl+-", kw: "delete row column cells 삭제 행 열 셀 지우기", run: x(() => insDel(true)) },
      { id: "hideRows", group: "행 · 열", label: "고른 행 숨기기", key: "Ctrl+9", kw: "hide rows 행 숨기기", run: sx((X) => X.hide("r", true)) },
      { id: "hideCols", group: "행 · 열", label: "고른 열 숨기기", key: "Ctrl+0", kw: "hide columns 열 숨기기", run: sx((X) => X.hide("c", true)) },
      { id: "showRows", group: "행 · 열", label: "행 숨기기 취소", kw: "unhide show rows 행 숨기기 취소 보이기", run: sx((X) => X.hide("r", false)) },
      { id: "showCols", group: "행 · 열", label: "열 숨기기 취소", kw: "unhide show columns 열 숨기기 취소 보이기", run: sx((X) => X.hide("c", false)) },
      { id: "freeze", group: "행 · 열", label: "틀 고정 / 해제", kw: "freeze panes 틀 고정", run: x(() => { toggleFreeze(); focusGrid(); }) },
      // 데이터
      { id: "sortAsc", group: "데이터", label: "오름차순 정렬", kw: "sort ascending 정렬 오름차순", run: sx((X) => X.sortRange(false)) },
      { id: "sortDesc", group: "데이터", label: "내림차순 정렬", kw: "sort descending 정렬 내림차순", run: sx((X) => X.sortRange(true)) },
      { id: "sortDlg", group: "데이터", label: "사용자 지정 정렬…", kw: "custom sort 정렬 여러 기준", run: sx((X) => X.sortDialog()) },
      { id: "filter", group: "데이터", label: "필터 켜기/끄기", key: "Ctrl+Shift+L", kw: "filter autofilter 필터", run: sx((X) => X.filterToggle()) },
      { id: "filterClear", group: "데이터", label: "필터 지우기(모든 조건)", kw: "clear filter 필터 지우기", disabled: () => !(sheet().filter && sheet().filter.cols), why: "필터 조건이 있을 때", run: sx((X) => X.filterClear()) },
      { id: "table", group: "데이터", label: "표로 만들기…", key: "Ctrl+L", kw: "format as table 표 만들기", run: sx((X) => X.tableCreate()) },
      { id: "autoSum", group: "데이터", label: "자동 합계", key: "Alt+=", kw: "autosum sum 합계 자동 합계 σ", run: sx((X) => X.autoSum()) },
      { id: "dedupe", group: "데이터", label: "중복된 항목 제거…", kw: "remove duplicates 중복 제거", run: sx((X) => X.removeDuplicates()) },
      { id: "split", group: "데이터", label: "텍스트 나누기…", kw: "text to columns 텍스트 나누기 열 분리", run: sx((X) => X.textToColumns()) },
      { id: "dv", group: "데이터", label: "데이터 유효성 검사…", kw: "data validation 유효성 검사", run: sx((X) => X.dvDialog()) },
      { id: "dvList", group: "데이터", label: "드롭다운 목록 만들기·고치기…", kw: "dropdown list 드롭다운 목록 유효성", run: sx((X) => X.dvCreate()) },
      // 계산
      { id: "calcNow", group: "계산", label: "지금 계산", key: "F9", kw: "calculate now 계산 지금", run: () => calcNow("all") },
      { id: "calcSheet", group: "계산", label: "시트 계산", key: "Shift+F9", kw: "calculate sheet 시트 계산", run: () => calcNow("sheet") },
      { id: "calcAuto", group: "계산", label: "자동 계산", kw: "automatic calculation 자동 계산 계산 옵션", run: () => setCalcMode("auto") },
      { id: "calcManual", group: "계산", label: "수동 계산", kw: "manual calculation 수동 계산 계산 옵션", run: () => setCalcMode("manual") },
      // 탭
      { id: "tabRename", group: "탭", label: "탭 이름 바꾸기", kw: "rename sheet tab 탭 이름 바꾸기", run: () => renameTab(S.ti) },
      { id: "tabAdd", group: "탭", label: "새 탭", kw: "add new sheet tab 탭 추가 새 시트", run: () => addTab() },
      { id: "tabHide", group: "탭", label: "지금 탭 숨기기", kw: "hide sheet tab 탭 숨기기", disabled: () => !tabHideOk(S.ti) || !!sheet().hidden, why: WHY_TAB, run: () => tabHide(S.ti) },
      { id: "tabDelete", group: "탭", label: "지금 탭 삭제", kw: "delete sheet tab 탭 삭제 지우기", disabled: () => S.deck.sheets.length <= 1, why: WHY_TAB, run: () => tabDelete(S.ti) },
      { id: "tabNext", group: "탭", label: "다음 탭", key: "Ctrl+PageDown", kw: "next sheet tab 다음 탭", disabled: () => S.ti >= S.deck.sheets.length - 1, why: "마지막 탭이 아닐 때", run: () => { switchTab(S.ti + 1); focusGrid(); } },
      { id: "tabPrev", group: "탭", label: "이전 탭", key: "Ctrl+PageUp", kw: "previous sheet tab 이전 탭", disabled: () => S.ti <= 0, why: "첫 탭이 아닐 때", run: () => { switchTab(S.ti - 1); focusGrid(); } },
      { id: "pageSetup", group: "탭", label: "페이지 설정…", kw: "page setup print 페이지 설정 인쇄 용지", run: () => pageSetup(S.ti) },
      // 문서
      { id: "xlsx", group: "문서", label: "엑셀 내보내기 (.xlsx)", kw: "export excel xlsx 내보내기 엑셀", run: () => exportXlsx() },
      { id: "csv", group: "문서", label: "CSV 내보내기 - 지금 탭(보이는 값)", kw: "export csv 내보내기", run: () => exportCsv("shown") },
      { id: "csvImport", group: "문서", label: "CSV · TSV 파일을 새 탭으로 가져오기…", kw: "import csv tsv 가져오기", run: () => importCsv() },
      { id: "reimportFull", group: "문서", label: "제한 없이 다시 가져오기", kw: "reimport import excel xlsx no limit 엑셀 가져오기 다시 제한 한도 전부 큰 파일", disabled: () => !S.importCut || !!S.dirty, why: S.importCut ? "고친 것이 없을 때(저장 대기 중이면 못 한다)" : "엑셀에서 가져올 때 5,000행 · 200열 한도로 잘린 시트를, 고치기 전에", run: () => reimportFull(false) },
      { id: "vba", group: "문서", label: "VBA 코드 보기·고치기", kw: "vba macro 매크로 코드", disabled: () => !$("#vbaBtn") || $("#vbaBtn").hidden, why: WHY_VBA, run: () => vbaOpen() },
      // 보기
      { id: "grid", group: "보기", label: "눈금선 보이기/숨기기", kw: "gridlines 눈금선", run: x(() => { toggleGrid(); focusGrid(); }) },
      { id: "zoom", group: "보기", label: "확대/축소…", kw: "zoom 확대 축소 배율", run: () => zoomMenu($("#zoomPct")) },
      { id: "side", group: "보기", label: "오른쪽 패널 보이기/숨기기", key: "Ctrl+\\", kw: "panel side 오른쪽 패널", run: () => $("#sideBtn").click() },
      ...(window.NexaPrefs ? [{ id: "prefs", group: "보기", label: "옵션…", kw: "options preferences settings 옵션 설정 성능", run: () => NexaPrefs.open() }] : []),
      { id: "resetLayout", group: "보기", label: "편집기 화면 배치 초기화", kw: "reset layout 배치 초기화", run: () => resetSheetLayout() },
      { id: "help", group: "도움말", label: "단축키 도움말", key: "F1", kw: "help shortcuts 단축키", run: () => NexaKeys.show() },
    ];
    const lkIds = [...(S.drawSel || [])];
    return [...ins, ...cmds, ...NexaShape.alignCommands({ ...sheetAlignOpt(), group: "개체" }),
      NexaShape.lockCommand({ n: lkIds.length, on: lkIds.length > 0 && lkIds.every(drawLocked), run: () => drawLock() }),
      ...NexaShape.lineCommands({ nDash: lkIds.filter((x) => { const d = drawOf(x); return d && d.type === "shape" && !drawLocked(x); }).length, nArrow: lkIds.filter((x) => { const d = drawOf(x); return d && d.type === "shape" && NexaShape.isLine(d) && !drawLocked(x); }).length, run: (w) => { document.body.classList.remove("noside"); if (window.NexaSheetSide) { NexaSheetSide.showTab("props"); NexaSheetSide.renderProps(true); } NexaShape.lineFocus($("#sp-props"), w); } }),  // 선 모양… · 화살촉…(0.26.62 - 세 편집기 같은 id lineDash · arrowHeads)
      ...NexaShape.fxCommands({ nTone: lkIds.filter((x) => { const d = drawOf(x); return d && (d.type || "image") === "image" && !drawLocked(x); }).length, nFx: lkIds.filter((x) => { const d = drawOf(x); return d && ((d.type || "image") === "image" || (d.type === "shape" && NexaShape.canFx(d))) && !drawLocked(x); }).length, run: (w) => { document.body.classList.remove("noside"); if (window.NexaSheetSide) { NexaSheetSide.showTab("props"); NexaSheetSide.renderProps(true); } NexaShape.fxFocus($("#sp-props"), w); } }),  // 그림 톤… · 효과…(0.26.63 - 세 편집기 같은 id picTone · objEffect)
      NexaShape.linkCommand({ n: lkIds.length === 1 && NexaShape.canLink(drawOf(lkIds[0])) && !drawLocked(lkIds[0]) ? 1 : 0, run: () => drawLinkFocus() }),  // 개체 링크…(0.26.61 - 세 편집기 같은 id objLink · 하나 고른 그림 · 도형 · 속성 탭의 링크 칸으로)
      ...NexaShape.flipCommands({ n: lkIds.length && flipIds().length, run: (k) => drawFlip(k) })];  // 뒤집기(0.26.59 - 세 편집기 같은 id flipH · flipV) · 잠금 / 잠금 풀기(0.26.58 - 세 편집기 같은 이름 · id lock)  // 맞춤: 왼쪽 … 세로 간격 같게(0.26.57 - 세 편집기 같은 8개 · 하나만 고르면 흐리게)
  }
  /** 화면 배치 초기화 - ⋯ 더보기 · 기능 찾기가 같이 쓴다(키를 지워 기본값으로 - 빈 값은 기본이 아니라 그 값으로 읽힌다) */
  function resetSheetLayout() { try { ["nexa-sheetNoSide", "nexa-sheetSideW"].forEach((k) => localStorage.removeItem(k)); } catch (err) { /* 저장소 없음 */ } location.reload(); }

  // ---------------------------------------------------------------- 요청 - 범위(range)와 글. 세션이 sheets[].cells 를 고치고 done + reply(docs/sheets.md 3절)
  // 목록·카드·후속·첨부·기록 창·동기화는 nexa-requests.js(RQ, 편집기와 같은 뿌리 - docs/collab.md 0단계). 여기는 시트 쪽 대상(탭·범위)과 머리(대상 표시·보내기)만
  let RQ = null, PANEL = null;
  const ST = { draft: "초안", open: "대기", working: "처리 중", done: "완료" };
  const activeReqs = () => S.reqs.filter((q) => q.status !== "done");
  /** 요청의 탭 id - 후속 요청(parent)에 slide 가 없으면 뿌리 요청(thread)의 것 */
  const reqSlide = (q) => (RQ ? RQ.rootOf(q) : q).slide || null;
  async function loadReqs() { if (RQ) await RQ.load(); }
  function reqTargetRange() { return $("#reqWhole").checked || S.drawSel ? null : rangeName(clampRange(S.sel)); }
  const reqDraws = () => (S.drawSel && !$("#reqWhole").checked ? [...S.drawSel] : null);
  const drawLabel = (ids) => (ids.length > 1 ? `${drawWord(ids)} ${ids[0]} 외 ${ids.length - 1}` : `${drawWord(ids)} ${ids[0]}`);
  function renderReqTarget() {
    const t = reqTargetRange(), ds = reqDraws(); $("#reqTarget").textContent = `${sheet().name}${ds ? " · " + drawLabel(ds) : t ? "!" + t : " (탭 전체)"}`;
  }
  const typedKey = () => `typed-${NS}${S.id}/sheet`;
  const tabName = (sid) => { const s = S.deck && S.deck.sheets.find((x) => x.id === sid); return s ? s.name : sid || "?"; };
  /** 시트 대상 어댑터(RQ) - 탭 · 범위 */
  const SHEET_TARGET = {
    scope: "탭", key: (r) => r.slide, current: () => sheet().id, num: (r) => S.deck.sheets.findIndex((s) => s.id === r.slide) + 1,
    label: (r) => `${tabName(r.slide)}${r.elements && r.elements.length ? " · " + drawLabel(r.elements) : r.range ? "!" + r.range : " (탭 전체)"}`,
    goto: (r) => gotoReq(r),
    extra: (r) => aiDiffHtml(r),  // 완료된 요청 - AI 가 바꾼 셀 n개 · 보기 · 되돌리기
  };
  /** 요청의 탭·범위로 - 카드를 누르거나 카드의 대상 링크 */
  function gotoReq(q) {
    const root = RQ.rootOf(q); S.reqCur = q.id;
    const i = S.deck.sheets.findIndex((s) => s.id === root.slide); if (i >= 0 && i !== S.ti) switchTab(i);
    const g = parseRange(root.range); if (g) selectRange(clampRange(g)); else renderSel();
    S.drawSel = root.elements && root.elements.length ? new Set(root.elements) : null; markDrawings(); renderReqTarget();
    if (S.drawSel) { const im = $(`#draws .drw[data-did="${CSS.escape(root.elements[0])}"]`); if (im) im.scrollIntoView({ block: "nearest", inline: "nearest" }); }
    renderReqs(); focusGrid();
  }
  /** 요청 목록 - 그리기·보내기·배선은 공용 패널(nexa-reqpanel.js - 페이지 편집기와 같이 쓴다). 시트 쪽 차이(이 탭 필터 · 범위·그림 대상 · AI 가 바꾼 셀)는 init 의 어댑터 */
  function renderReqs() { if (PANEL) PANEL.render(); }
  // ---- AI 가 바꾼 셀 - 요청 하나로 AI 가 저장한 변경(/api/reqdiff, 원장 백업 비교). 카드에 "바뀐 셀 n개 · 보기 · 되돌리기",
  //      이 화면을 연 동안 요청이 완료되면 그 셀을 초록 테두리로 강조한다. 되돌리기는 그 뒤 아무도 고치지 않은 셀만(지금 값 = AI 가 넣은 값)
  const AI = { diff: {}, hl: null, prev: null };
  async function loadAiDiff(rid) {
    if (AI.diff[rid] && AI.diff[rid] !== "loading") return AI.diff[rid];
    AI.diff[rid] = "loading";
    const r = await api("GET", `/api/reqdiff/${encodeURIComponent(S.id)}?request=${encodeURIComponent(rid)}`);
    AI.diff[rid] = r.ok ? r.data : { found: false };
    renderReqs();
    return AI.diff[rid];
  }
  function aiDiffHtml(r) {
    if (r.status !== "done") return "";
    const D = AI.diff[r.id];
    if (D === undefined) { loadAiDiff(r.id); return ""; }
    if (D === "loading" || !D.found || !D.count) return "";
    const on = AI.hl && AI.hl.rid === r.id;
    return `<div class="aichg"><span>AI 가 바꾼 셀 <b>${D.count}</b>개</span><span style="flex:1"></span><button class="chip sm" data-aishow="${esc(r.id)}">${on ? "강조 끄기" : "보기"}</button><button class="chip sm" data-aiundo="${esc(r.id)}" title="그 뒤 아무도 고치지 않은 셀만 AI 전 값으로 (Ctrl+Z 로 다시)">되돌리기</button></div>`;
  }
  /** 바뀐 셀 강조 - 지금 탭에 없으면 바뀐 셀이 있는 첫 탭으로 */
  function showAi(rid, on) {
    const D = AI.diff[rid];
    if (!on || !D || !D.cells || !D.cells.length) { AI.hl = null; renderMarks(); renderReqs(); aiSide(); return; }
    AI.hl = { rid, cells: D.cells };
    if (!D.cells.some((c) => c.tab === sheet().id)) { const i = S.deck.sheets.findIndex((s) => s.id === D.cells[0].tab); if (i >= 0) switchTab(i); }
    const first = D.cells.find((c) => c.tab === sheet().id), p = first && parseRef(first.key);
    if (p) scrollIntoView(p.r, p.c);
    renderMarks(); renderReqs(); aiSide();
  }
  function aiSide() { if (window.NexaSheetSide) NexaSheetSide.onAi(); }  // 변경 탭의 AI 강조 줄도 같이
  function aiUndo(rid) {
    const D = AI.diff[rid]; if (!D || !D.cells) return;
    const norm = (x) => (x == null ? null : typeof x === "object" ? x : { v: x });
    let done = 0, kept = 0;
    mutate(() => {
      for (const c of D.cells) {
        const sh = S.deck.sheets.find((t) => t.id === c.tab); if (!sh) { kept++; continue; }
        if (!NexaMerge.eq(norm(sh.cells[c.key]), norm(c.after))) { kept++; continue; }  // 그 뒤 누가 고쳤다 - 두기
        if (c.before == null) delete sh.cells[c.key]; else sh.cells[c.key] = JSON.parse(JSON.stringify(c.before));
        done++;
      }
    });
    AI.hl = null; renderMarks(); renderReqs(); aiSide();
    toast(`AI 가 바꾼 셀 ${done}개를 되돌렸습니다${kept ? ` · 그 뒤 고친 ${kept}개는 그대로` : ""} (Ctrl+Z 로 다시)`, 4500);
  }
  /** 요청 목록이 바뀔 때 - 이 화면을 연 동안 완료로 바뀐 요청이면 바뀐 셀을 강조하고 알린다 */
  async function aiWatch() {
    const now = Object.fromEntries(S.reqs.map((q) => [q.id, q.status]));
    const prev = AI.prev; AI.prev = now;
    if (!prev) return;  // 처음 열 때는 강조하지 않는다
    for (const q of S.reqs) {
      if (q.status !== "done" || !prev[q.id] || prev[q.id] === "done") continue;
      delete AI.diff[q.id];
      const D = await loadAiDiff(q.id);
      if (D && D.count) { showAi(q.id, true); AI.at = Date.now(); toast(`${RQ.agentName()} 가 셀 ${D.count}개를 바꿨습니다 - 초록 테두리 · 요청 카드에서 되돌리기`, 4500); }
    }
  }
  /** 요청 카드의 [AI 가 바꾼 셀 보기]·[되돌리기] - 공용 처리보다 먼저 본다 */
  function reqPreClick(e) {
    const ab = e.target.closest("[data-aishow],[data-aiundo]"); if (!ab) return false;
    if (ab.dataset.aishow) showAi(ab.dataset.aishow, !(AI.hl && AI.hl.rid === ab.dataset.aishow)); else aiUndo(ab.dataset.aiundo);
    return true;
  }

  // ---------------------------------------------------------------- 내보내기·목록
  async function exportXlsx() {
    if (S.edit) endEdit(true);
    if (S.dirty) await save();
    let macros = true;
    if (S.deck.macros && S.deck.macros.vba) {  // 매크로 통합 문서 - 엑셀에서 실제로 돌 위험한 코드가 있으면 넣을지 고른다
      const risks = window.NexaVBA ? NexaVBA.risks(VB.mods || []) : [];
      if (risks.length) { const pick = await macroAsk(risks); if (!pick) return; macros = pick === "keep"; }
    }
    await exporter().run({ query: macros ? "" : "?macros=0", busy: "내보내는 중", ext: ".xlsx" });  // 흐름은 공용 nexa-export.js(슬라이드·페이지와 같다)
  }
  /** 지금 탭 → CSV · TSV(서버 sheet_csv.py) - values shown(보이는 값 · 표시 형식) | raw(원 값 · 수식은 계산값) · UTF-8 BOM(엑셀이 한글을 바로 읽는다) */
  async function exportCsv(values, delim, enc) {
    if (S.edit) endEdit(true);
    if (S.dirty) await save();
    await exporter().run({ query: `?fmt=csv&tab=${encodeURIComponent(sheet().id)}&values=${values}&delim=${delim || "comma"}${enc === "cp949" ? "&enc=cp949" : ""}`, busy: "내보내는 중", ext: delim === "tab" ? ".tsv" : ".csv",
      done: (d, name) => (d && d.lost ? `내보냈습니다: ${name} - CP949 로 쓸 수 없는 글자 ${d.lost}개는 ? 로 바꿨습니다(UTF-8 로 내보내면 그대로)` : null) });  // CP949(한국어 ANSI) - 못 쓰는 글자 알림
  }
  /** CSV · TSV 파일 → 새 탭(인코딩 UTF-8/CP949 · 구분자 자동 · 값은 입력과 같은 규칙 - 서버 sheet_csv.py) */
  function importCsv() {
    const inp = document.createElement("input"); inp.type = "file"; inp.accept = ".csv,.tsv,.txt";
    inp.onchange = async () => {
      const f = inp.files && inp.files[0]; if (!f) return;
      if (f.size > 30 * 1024 * 1024) { toast("30MB 보다 큰 파일은 가져오지 않습니다"); return; }
      const data = await new Promise((ok) => { const rd = new FileReader(); rd.onload = () => ok(String(rd.result).split(",")[1] || ""); rd.onerror = () => ok(""); rd.readAsDataURL(f); });
      const d0 = S.deck, r = await api("POST", "/api/decks", { action: "csvCells", name: f.name, data });
      if (!r.ok || !r.data || !r.data.cells) { toast("CSV 를 읽지 못했습니다: " + ((r.data && r.data.error) || r.status), 4000); return; }
      if (S.deck !== d0) { toast("그 사이 문서가 밖에서 바뀌어 그만두었습니다 - 다시 해 주세요", 4000); return; }
      const n = Object.keys(r.data.cells).length;
      mutate(() => {
        const ns = new Set(S.deck.sheets.map((s) => s.name.toLowerCase())), base = String(f.name).replace(/\.(csv|tsv|txt)$/i, "").replace(/[[\]:*?/\\]/g, "_").slice(0, 26) || "CSV";
        let name = base; for (let i = 2; ns.has(name.toLowerCase()); i++) name = `${base} (${i})`;
        S.deck.sheets.push(normSheet({ id: newTabId(), name, cells: r.data.cells }, S.deck.sheets.length)); S.ti = S.deck.sheets.length - 1;
        S.sel = { r1: 0, c1: 0, r2: 0, c2: 0 }; S.cur = { r: 0, c: 0 }; S.anchor = { r: 0, c: 0 };
      });
      toast(`${f.name} 를 새 탭으로 가져왔습니다 - 칸 ${n}개 · ${{ ",": "쉼표", "\t": "탭", ";": "세미콜론", "|": "세로줄" }[r.data.delim] || r.data.delim} · ${r.data.encoding}${(r.data.warnings || []).length ? "\n" + r.data.warnings.join("\n") : ""}`, 4500);
    };
    inp.click();
  }
  let EXP = null;
  const exporter = () => EXP || (EXP = NexaExport.create({ button: $("#exportBtn"), link: $("#dl"), api, base: BASE, toast, id: () => S.id, title: () => S.deck && S.deck.title }));
  /** 위험 코드 목록을 보여 주고 고르기 → "keep"(매크로 포함 .xlsm) | "drop"(매크로 빼고 .xlsx) | null(취소) */
  function macroAsk(risks) {
    const d = $("#macroDlg");
    $("#macroList").innerHTML = risks.slice(0, 200).map((e) => `<li><b>${esc(e.module)}</b> ${e.line}행 <code>${esc(e.word)}</code> - ${esc(e.msg)}</li>`).join("") + (risks.length > 200 ? `<li>… 그 밖에 ${risks.length - 200}줄</li>` : "");
    $("#macroCnt").textContent = String(risks.length);
    d.classList.add("show"); $("#macroDrop").focus();
    return new Promise((done) => {
      const end = (v) => { d.classList.remove("show"); d.onclick = null; d.onkeydown = null; done(v); };
      d.onclick = (e) => { const b = e.target.closest("[data-mk]"); if (b) end(b.dataset.mk || null); else if (e.target === d) end(null); };
      d.onkeydown = (e) => { if (e.key === "Escape") { e.stopPropagation(); end(null); } };
    });
  }
  // 덱 탭 막대(머리줄 - ☰ · 덱 탭들 · ＋) - 공용 nexa-decktabs.js(슬라이드와 같은 모양·동작). 다른 덱으로 갈 때는 편집을 끝내고 저장한 뒤(leave)
  let TABS = null;
  const goDeck = (d) => leave(() => { location.href = NexaKinds.url(d); });
  const newDeck = async () => { const r = await NexaNewDoc.open({ api, kind: "sheet" }); if (r) goDeck(r); };
  function bindDeckTabs() {
    if (!window.NexaDeckTabs || PREVIEW) return;
    TABS = NexaDeckTabs.mount({ host: "#deckBar", listId: "deckList", api, toast, openMenu, id: () => S.id, go: goDeck, make: newDeck,
      retitled: (t) => { S.deck.title = t; S.savedJson = deckJson(); $("#titleText").textContent = t; S.selfChange = Date.now(); },  // 곧 판이 바뀌어 다시 읽는다 - 내가 한 일이니 '밖에서 바뀐' 알림은 띄우지 않는다
      beforeGone: () => { stopSave(); S.dirty = false; },  // 지금 덱을 지운다 - 더 저장하지 않는다
      gone: (next) => { location.href = next ? NexaKinds.url(next) : BASE + "/studio/home.html"; } });
  }
  async function leave(fn) { if (S.edit) endEdit(true); if (S.dirty && !S.conflict) await save(); fn(); }

  // ---------------------------------------------------------------- HYPERLINK 따라가기 - "#탭!A1"·"#'탭 이름'!A1:B2"·"#A1"(이 탭)·"#이름"(이름 정의) · 웹 주소는 새 탭
  const HL_RE = /\bHYPERLINK\s*\(/i;
  function followCell(r, c) {
    const raw = sheet().cells[key(r, c)];
    if (raw && typeof raw === "object" && raw.link) { followHref(raw.link); return true; }  // 칸 링크(셀 키 link - 엑셀 <hyperlink>)가 HYPERLINK() 수식보다 먼저(엑셀과 같다)
    if (!raw || typeof raw !== "object" || !raw.f || !HL_RE.test(raw.f) || !window.NexaCalc) return false;
    const u = NexaCalc.link(S.deck, sheet().id, key(r, c));
    if (u) followHref(u); else toast("링크 주소를 계산하지 못했습니다");
    return true;
  }
  const tabIndex = (name) => S.deck.sheets.findIndex((s) => s.id === name || String(s.name).toLowerCase() === name.toLowerCase());  // name = splitTab 이 '' 를 이미 푼 이름
  /** 문서 안 위치 "탭!A1" · "'탭 이름'!A1:B2" · "A1"(이 탭) · "이름"(이름 정의) → { ti, g } | null(없는 탭 · 칸 주소가 아님) - 따라가기 · 개체 링크 검사가 같이 쓴다 */
  function hrefCell(ref) {
    const m = splitTab(String(ref)); if (!m) return null;
    let name = m.sheet, g = parseRange(m.ref.replace(/\$/g, ""));
    if (!g && name == null) {  // 이름 정의 - 탭 것이 먼저(계산기 named 와 같다)
      const nm = m.ref.toUpperCase(), def = [sheet().names, S.deck.names].map((b) => b || {}).map((b) => b[Object.keys(b).find((x) => x.toUpperCase() === nm)]).find((x) => x != null);
      const d = def != null ? splitTab(String(def).trim().replace(/^=/, "")) : null;
      if (d && /^\$?[A-Za-z]{1,3}\$?\d+(?::\$?[A-Za-z]{1,3}\$?\d+)?$/.test(d.ref)) { name = d.sheet; g = parseRange(d.ref.replace(/\$/g, "")); }
    }
    const ti = name != null ? tabIndex(name) : S.ti;
    return ti < 0 || !g ? null : { ti, g };
  }
  /** 개체 링크 칸에 넣는 값 검사(NexaShape.bindLink 의 check - 0.26.61) - 문서 안 위치가 없는 탭 · 칸 주소가 아니면 까닭 · 주소는 "" */
  const drawLinkWhy = (v) => (v[0] === "#" && !hrefCell(v.slice(1)) ? `그런 탭 · 칸이 없습니다: ${v}` : "");
  function followHref(u) {
    u = String(u).trim();
    if (u.startsWith("#")) {
      const at = hrefCell(u.slice(1));
      if (!at) { toast(`찾을 수 없는 링크 대상: ${u}`); return; }
      switchTab(at.ti); selectRange(at.g); focusGrid(); return;
    }
    if (/^(https?:|mailto:|ftp:)/i.test(u)) { window.open(u, "_blank", "noopener"); return; }
    if (/^www\./i.test(u)) { window.open("https://" + u, "_blank", "noopener"); return; }
    toast(`열 수 없는 링크 주소: ${u}`);
  }

  // ---------------------------------------------------------------- 끌기(범위 선택·열 너비·행 높이·패널 폭)
  function onGridDown(e) {
    if (e.button !== 0 && e.button !== 2) return;
    if (e.target.closest("#shapeEd")) return;  // 도형 글 편집 칸 안 - 글 고르기 · 커서 옮기기는 그 칸 몫(칸 고르기 · 격자 초점으로 가지 않게)
    if (S.edit && e.target === ED()) { if (e.button === 0) { S.edit.mode = "edit"; S.edit.point = null; } return; }  // 기본 동작(캐럿 · 끌어 고르기 · 두 번 = 낱말)은 살린다(preventDefault 없음) · 넣던 참조(point)는 끝  // 편집 중인 칸 안을 눌렀다 - 커서 옮기기(편집 확정이 아니다 · Excel 처럼 '편집' 상태가 되어 화살표가 커서를 옮긴다)
    { const rh = e.button === 0 && S.edit && e.target.closest("#refMarks [data-rfe], #refMarks [data-rfc]"); if (rh && startRangeFinder(e, rh)) return; }  // 범위 찾기 - 참조 색 상자의 변 · 모서리를 끌기(편집기 다음 · point 보다 먼저)
    if (e.target.closest("#fillOptBtn")) { e.preventDefault(); e.stopPropagation(); if (e.button === 0) fillOptMenu(); return; }  // 자동 채우기 옵션 - 칸 고르기로 가지 않게
    if (e.button === 0 && e.target.closest("#fillHandle")) { if (S.edit) { e.preventDefault(); return; } startFill(e); return; }  // 편집 중에는 채우기 핸들이 없다(Excel) - 편집기 모서리 옆에 남은 핸들을 눌러도 확정하지 않는다
    const rzc = e.target.closest("[data-rzc]"), rzr = e.target.closest("[data-rzr]");
    if (rzc || rzr) { e.preventDefault(); startResize(e, rzc ? "c" : "r", +(rzc || rzr).dataset[rzc ? "rzc" : "rzr"]); return; }
    const td = e.target.closest("td[data-r]"), thc = e.target.closest("th[data-col]"), thr = e.target.closest("th[data-row]");
    if (e.target.closest("th.corner")) { e.preventDefault(); if (e.button === 0 && canPointClick()) return; S.anchor = { r: 0, c: 0 }; S.sel = { r1: 0, c1: 0, r2: G.rows - 1, c2: G.cols - 1 }; renderSel(); focusGrid(); return; }
    const im2 = e.button === 2 && e.target.closest("#draws .drw");
    if (im2) { if (S.edit) endEdit(true); if (!(S.drawSel && S.drawSel.has(im2.dataset.did))) drawPick(im2.dataset.did, false); return; }  // 그림 오른쪽 클릭 - 고르고 그림 메뉴(gridMenu)
    if (e.button === 2) {  // 오른쪽 클릭 - 선택 밖이면 그 셀로 옮기고 메뉴
      if (td && !inRange(S.sel, +td.dataset.r, +td.dataset.c)) { if (S.edit) endEdit(true); selectCell(+td.dataset.r, +td.dataset.c); }
      if (thr || thc) {  // 행 · 열 머리 - 그 축 전체를 고른 범위 안이면 그대로, 밖이면 그 행(열) 하나를 고른 뒤 머리 메뉴(엑셀과 같다 - gridMenu)
        const axis = thr ? "r" : "c", i = +(thr ? thr.dataset.row : thc.dataset.col);
        if (!headKeep(S.sel, axis, i, G.rows, G.cols)) {
          if (S.edit) endEdit(true);
          if (S.drawSel) { S.drawSel = null; markDrawings(); }
          if (axis === "r") { S.anchor = { r: i, c: 0 }; S.cur = { r: i, c: 0 }; S.sel = { r1: i, r2: i, c1: 0, c2: G.cols - 1 }; } else { S.anchor = { r: 0, c: i }; S.cur = { r: 0, c: i }; S.sel = { r1: 0, r2: G.rows - 1, c1: i, c2: i }; }
          renderSel();
        }
      }
      return;
    }
    if (td && td.classList.contains("cm") && !canPointClick() && cmMarkHit(td, e)) {  // 댓글 표지(칸 오른쪽 위)를 눌렀다 - 그 칸을 고르고 패널의 그 스레드로(슬라이드 · 페이지의 표지와 같다)
      const t = SC.cmOf(sheet().cells[key(+td.dataset.r, +td.dataset.c)]);
      if (t && CMT) { e.preventDefault(); if (S.edit) endEdit(true); selectCell(+td.dataset.r, +td.dataset.c); focusGrid(); cmSel.last = t.id; CMT.focus(t.id); return; }
    }
    if ((td || thc || thr) && e.button === 0 && canPointClick()) {  // 수식 편집 중 참조 자리 - 누른 칸(열 · 행 머리)의 주소를 넣고 끄는 동안 범위로(Excel point). 초점은 편집하던 입력칸(칸 안 · 입력줄)에 그대로
      e.preventDefault();
      const kind = td ? "cell" : thc ? "col" : "row";
      const at = (el) => kind === "cell" ? { r: +el.dataset.r, c: +el.dataset.c } : kind === "col" ? { r: 0, c: +(el.dataset.col ?? el.dataset.c) } : { r: +(el.dataset.row ?? el.dataset.r), c: 0 };
      const a = at(td || thc || thr), el = edIn(), hit = refHit(), args = PT().inArgs(el.value, el.selectionStart);
      if (hit) S.edit.point = { s: hit.s, e: hit.e, text: el.value, a, b: a, kind };  // 캐럿 뒤 · 안 · 고른 참조를 바꿀 자리로(Excel) - 그 뒤는 point 규칙 그대로(이어 누름 · 끌기 · Shift · Ctrl)
      const p = S.edit.point;
      const how0 = hit ? ((e.ctrlKey || e.metaKey) && args ? "comma" : "replace") : PT().clickHow(ptLive(), e.shiftKey, e.ctrlKey || e.metaKey, args);
      const how = how0 === "extend" && p.kind !== kind ? "replace" : how0;  // 넓히기는 같은 꼴(칸 · 열 · 행)끼리만
      pointRef(a, a, kind, how);
      const pick = kind === "cell" ? "td[data-r]" : kind === "col" ? "th[data-col], td[data-c]" : "th[data-row], td[data-r]";
      const onMove = (ev) => {
        if (ev.buttons === 0) { onUp(ev); return; }  // 마우스를 뗀 것을 놓쳤다 - 여기서 끝낸다
        if (!S.edit || !ptLive()) { onUp(ev); return; }
        const t = document.elementFromPoint(ev.clientX, ev.clientY), d = t && t.closest(pick); if (!d) return;
        const b = at(d), q = S.edit.point; if (q.b.r === b.r && q.b.c === b.c) return;
        pointRef(q.a, b, kind, "replace");
      };
      const onUp = () => { removeEventListener("mousemove", onMove); removeEventListener("mouseup", onUp); };
      addEventListener("mousemove", onMove); addEventListener("mouseup", onUp);
      return;
    }
    const im = e.button === 0 && e.target.closest("#draws .drw");
    if (im || (e.button === 0 && e.target.closest("#drawHandles"))) { e.preventDefault(); return; }  // 그림 고르기·끌기·크기는 공용 모듈(attachDrawings) - 칸 선택은 그대로
    if (S.drawSel && !e.ctrlKey && !e.metaKey) { S.drawSel = null; markDrawings(); }  // 칸·머리를 누르면 그림 선택이 풀린다
    if (td && (e.ctrlKey || e.metaKey) && followCell(+td.dataset.r, +td.dataset.c)) { e.preventDefault(); return; }  // HYPERLINK 칸 - 엑셀은 그냥 클릭이지만 여기는 고르기·고치기가 먼저라 Ctrl
    if (S.edit) endEdit(true);
    e.preventDefault(); focusGrid();
    let mode;
    if (td) { mode = "cell"; selectCell(+td.dataset.r, +td.dataset.c, e.shiftKey); }
    else if (thc) { mode = "col"; const c = +thc.dataset.col; if (!e.shiftKey) S.anchor = { r: 0, c }; S.cur = { r: 0, c: e.shiftKey ? S.cur.c : c }; S.sel = { r1: 0, r2: G.rows - 1, c1: Math.min(S.anchor.c, c), c2: Math.max(S.anchor.c, c) }; renderSel(); }
    else if (thr) { mode = "row"; const r = +thr.dataset.row; if (!e.shiftKey) S.anchor = { r, c: 0 }; S.cur = { r: e.shiftKey ? S.cur.r : r, c: 0 }; S.sel = { c1: 0, c2: G.cols - 1, r1: Math.min(S.anchor.r, r), r2: Math.max(S.anchor.r, r) }; renderSel(); }
    else return;
    const onMove = (ev) => {
      if (ev.buttons === 0) { onUp(ev); return; }  // 마우스를 뗀 것을 놓쳤다 - 여기서 끝낸다
      const t = document.elementFromPoint(ev.clientX, ev.clientY); if (!t) return;
      if (mode === "cell") { const d = t.closest("td[data-r]"); if (d) { const r = +d.dataset.r, c = +d.dataset.c; if (!S.ext || S.ext.r !== r || S.ext.c !== c) selectCell(r, c, true); } }
      if (mode === "col") { const d = t.closest("th[data-col], td[data-c]"); if (d) { const c = +(d.dataset.col ?? d.dataset.c); S.sel = { r1: 0, r2: G.rows - 1, c1: Math.min(S.anchor.c, c), c2: Math.max(S.anchor.c, c) }; renderSel(); } }
      if (mode === "row") { const d = t.closest("th[data-row], td[data-r]"); if (d) { const r = +(d.dataset.row ?? d.dataset.r); S.sel = { c1: 0, c2: G.cols - 1, r1: Math.min(S.anchor.r, r), r2: Math.max(S.anchor.r, r) }; renderSel(); } }
    };
    const onUp = () => { removeEventListener("mousemove", onMove); removeEventListener("mouseup", onUp); S.ext = null; };
    addEventListener("mousemove", onMove); addEventListener("mouseup", onUp);
  }
  // ---------------------------------------------------------------- 열 너비·행 높이 자동 맞춤(엑셀 경계 두 번 누르기)
  let measureCtx = null, measureFam = "";
  function textPx(o, txt) {
    measureCtx = measureCtx || document.createElement("canvas").getContext("2d");
    const root = measureFam || (measureFam = getComputedStyle(document.body).getPropertyValue("--font").trim() || "sans-serif");
    const fam = (cellFamily(o) || baseFamily() || root).replace(/var\(--font\)/g, root);  // 캔버스 글꼴에는 CSS 변수를 쓸 수 없다(쓰면 글꼴 지정이 무시돼 폭이 틀린다)  // 글꼴 이름은 한 번만 읽는다(격자 넘침이 칸마다 잰다)
    measureCtx.font = `${o.i ? "italic " : ""}${o.b ? "700 " : ""}${+o.size || defSize()}pt ${fam}`;
    return Math.max(...String(txt).split("\n").map((t) => measureCtx.measureText(t).width));
  }
  const fitTargets = (axis, i) => { const g = S.sel, full = axis === "c" ? g.r1 === 0 && g.r2 === G.rows - 1 : g.c1 === 0 && g.c2 === G.cols - 1; const a = axis === "c" ? g.c1 : g.r1, b = axis === "c" ? g.c2 : g.r2; return full && i >= a && i <= b ? [...Array(b - a + 1)].map((_, k) => a + k) : [i]; };
  function autoFitCols(i, list) {  // list = 맞출 열 번호(도구줄 '열 너비 자동 맞춤' - 고른 범위의 열) · 없으면 경계 두 번 누르기 규칙(fitTargets)
    const sh = sheet(), cover = new Set(merges(sh).flatMap((m) => (m.c1 === m.c2 ? [] : [...Array((m.r2 - m.r1 + 1) * (m.c2 - m.c1 + 1))].map((_, k) => key(m.r1 + Math.floor(k / (m.c2 - m.c1 + 1)), m.c1 + (k % (m.c2 - m.c1 + 1)))))));
    mutate(() => {
      for (const c of list || fitTargets("c", i)) {
        let w = 0;
        for (const [k, raw] of Object.entries(sh.cells)) { const p = parseRef(k); if (!p || p.c !== c || rowHidden(sh, p.r) || cover.has(k)) continue; const o = effCell(raw), t = display(o); if (t === "" || o.wrap) continue; w = Math.max(w, textPx(o, t)); }
        const px = Math.max(24, Math.ceil(w + 10)); sh.cols = sh.cols || {};
        if (!w || px === DEF_W) delete sh.cols[colName(c)]; else sh.cols[colName(c)] = px;
      }
      if (sh.cols && !Object.keys(sh.cols).length) delete sh.cols;
    });
  }
  function autoFitRows(i, list) {  // list = 맞출 행 번호(도구줄 '행 높이 자동 맞춤') · 없으면 fitTargets
    const sh = sheet();
    mutate(() => {
      for (const r of list || fitTargets("r", i)) {
        let h = 0;
        for (const [k, raw] of Object.entries(sh.cells)) { const p = parseRef(k); if (!p || p.r !== r) continue; const o = effCell(raw), t = display(o); if (t === "") continue; const lines = o.wrap ? Math.max(1, Math.ceil(textPx(o, t) / Math.max(10, colW(sh, p.c) - 8))) : String(t).split("\n").length; h = Math.max(h, Math.ceil(lines * (+o.size || defSize()) * 1.333 * 1.25 + 6)); }
        sh.rows = sh.rows || {};
        if (!h || h <= DEF_H) delete sh.rows[String(r + 1)]; else sh.rows[String(r + 1)] = h;
      }
      if (sh.rows && !Object.keys(sh.rows).length) delete sh.rows;
    });
  }
  function startResize(e, axis, i) {
    const sh = sheet(), x0 = axis === "c" ? e.clientX : e.clientY, w0 = axis === "c" ? colW(sh, i) : rowH(sh, i);
    // 여러 열(행)이 골라져 있고 그 안의 경계를 끌면 고른 것 모두 같은 크기로
    const g = S.sel, all = axis === "c" ? (g.r1 === 0 && g.r2 === G.rows - 1 && i >= g.c1 && i <= g.c2 ? [...Array(g.c2 - g.c1 + 1)].map((_, k) => g.c1 + k) : [i])
      : (g.c1 === 0 && g.c2 === G.cols - 1 && i >= g.r1 && i <= g.r2 ? [...Array(g.r2 - g.r1 + 1)].map((_, k) => g.r1 + k) : [i]);
    let snap = false, last = w0;
    const onMove = (ev) => {
      if (ev.buttons === 0) { onUp(ev); return; }  // 마우스를 뗀 것을 놓쳤다 - 여기서 끝낸다
      const v = Math.max(axis === "c" ? 24 : 16, Math.round(w0 + ((axis === "c" ? ev.clientX : ev.clientY) - x0) / Z)); if (v === last) return; last = v;
      if (!snap) { snapshot(); snap = true; }
      for (const j of all) { if (axis === "c") { sh.cols = sh.cols || {}; if (v === DEF_W) delete sh.cols[colName(j)]; else sh.cols[colName(j)] = v; } else { sh.rows = sh.rows || {}; if (v === DEF_H) delete sh.rows[String(j + 1)]; else sh.rows[String(j + 1)] = v; } }
      renderGrid(); renderSel();
    };
    const onUp = () => {
      removeEventListener("mousemove", onMove); removeEventListener("mouseup", onUp);
      if (sh.cols && !Object.keys(sh.cols).length) delete sh.cols; if (sh.rows && !Object.keys(sh.rows).length) delete sh.rows;
      if (snap) { S.dirty = true; setStatus("dirty", "저장 대기"); scheduleSave(); }
    };
    addEventListener("mousemove", onMove); addEventListener("mouseup", onUp);
  }
  // ---------------------------------------------------------------- 댓글(스레드) - 공용 nexa-comments.js(세 화면 같은 패널 · 문구 · 명령 · Ctrl+Alt+M · 오른쪽 클릭 '새 댓글'). 메모(note)와 별개.
  // 여기는 시트 어댑터만: 저장 = 셀 키 cm(칸마다 스레드 하나 · sheetcmt.js) · anchor = {sheet, ref}(읽을 때 붙인다) ·
  // 표지 = 칸 오른쪽 위 보라 표지(td.cm - renderGrid 가 그린다: 틀 고정 · 스크롤 · 숨긴 행열을 격자가 그대로 따르므로 공용 표지 층(layer)은 쓰지 않는다)
  const cmNewId = () => "c" + Math.random().toString(16).slice(2, 12).padEnd(10, "0");
  /** 지금 칸(합친 칸이면 왼쪽 위)의 주소 */
  function cmRef() { const m = mergeAt(sheet(), S.cur.r, S.cur.c); return m ? key(m.r1, m.c1) : key(S.cur.r, S.cur.c); }
  /** 그 스레드를 패널에서 고르고 답글 칸으로 */
  function cmReply(tid) { CMT.focus(tid); const f = document.querySelector(`#sp-cmts [data-d="r:${CSS.escape(tid)}"]`); if (f) f.focus(); }
  /** 새 댓글을 달 곳 = 지금 칸. 댓글이 있는 칸 = 그 스레드의 답글 칸으로(엑셀처럼 칸마다 스레드 하나) · 메모 칸 = 확인 뒤 메모를 첫 글로 옮긴 스레드로 → false(처리함) */
  function cmAnchor() {
    if (!S.deck) return null;
    if (S.edit) endEdit(true);
    const sh = sheet(), k = cmRef(), t = SC.cmOf(sh.cells[k]);
    if (t) { cmReply(t.id); return false; }
    if (cellObj(sh, k).note) { cmFromNote(sh.id, k); return false; }
    return { sheet: sh.id, ref: k };
  }
  async function cmFromNote(sid, k) {
    const d0 = S.deck;
    if (!((await sure("이 칸의 메모를 댓글로 바꿉니다 - 메모 글이 댓글의 첫 글이 되고 메모는 없어집니다(한 칸에 메모와 댓글을 함께 둘 수 없습니다)", { title: "댓글", ok: "댓글로 바꾸기" })) && sameDoc(d0))) return;
    const sh = S.deck.sheets.find((x) => x.id === sid); if (!sh) return;
    const r = SC.fromNote(sh.cells[k], { id: cmNewId(), author: CMT.me() || "사용자" }); if (!r) return;
    mutate(() => { sh.cells[k] = r.cell; });
    cmReply(r.thread.id);
  }
  /** 누른 자리가 그 칸의 댓글 표지인가 - 보이는 표지(화면 표지 켬 · 해결된 것은 '해결된 댓글 보기' 때)의 오른쪽 위 12px(배율 따라) 안 */
  function cmMarkHit(td, e) {
    const b = document.body; if (b.classList.contains("cmtOff") || (td.classList.contains("cmd") && !b.classList.contains("cmtRes"))) return false;
    return SC.markHit(td.getBoundingClientRect(), e.clientX, e.clientY, 12 * Z);
  }
  /** 댓글 탭이 열려 있을 때 댓글 있는 칸을 고르면 그 스레드를 패널에서 고른다(엑셀의 댓글 창과 같다) */
  function cmSel() {
    if (!CMT || !window.NexaSheetSide || NexaSheetSide.P.tab !== "cmts") return;
    const t = SC.cmOf(sheet().cells[cmRef()]), id = t ? t.id : null;
    if (id !== cmSel.last) { cmSel.last = id; if (id) CMT.focus(id); }
  }
  function mountComments() {
    if (!window.NexaComments || !SC || PREVIEW) return;
    const refOf = (a) => (a && S.deck && (!a.sheet || a.sheet === sheet().id) ? parseRef(a.ref) : null);
    CMT = NexaComments.mount({ host: "#sp-cmts", toast, api, adapter: {
      list: () => (S.deck ? SC.threads(sheet()) : []),
      save: (l) => { SC.save(sheet(), l); },
      undo: (fn) => mutate(fn),
      anchorFromSelection: cmAnchor,
      anchorRect: (a) => { const p = refOf(a); return p ? { x: G.colX[p.c + 1] || 0, y: G.rowY[p.r] || 0 } : null; },  // 칸 오른쪽 위(격자 내용 좌표). 셀에 저장되니 지금 탭의 스레드는 늘 자리가 있다('위치 없음' 이 생기지 않는다)
      reveal: (a) => {
        if (!a || !S.deck) return;
        if (a.sheet && a.sheet !== sheet().id) { const i = S.deck.sheets.findIndex((x) => x.id === a.sheet); if (i < 0) return; switchTab(i); }
        const p = parseRef(a.ref); if (p) { S.drawSel = null; markDrawings(); selectCell(p.r, p.c); focusGrid(); }
      },
      label: (a) => { const sh = (a && S.deck && S.deck.sheets.find((x) => x.id === a.sheet)) || sheet(); return `${sh.name}!${a.ref}`; },
      scope: () => (S.deck ? sheet().id : ""),
      scopeLabel: () => (S.deck ? sheet().name : ""),
      layer: () => null,
      order: (a) => SC.order(a && a.ref),
      showPanel: () => { document.body.classList.remove("noside"); if (window.NexaSheetSide) NexaSheetSide.showTab("cmts"); },
      onCount: (n) => { const c = $("#cmtCnt"); if (c) { c.textContent = n; c.hidden = !n; } },
      canComment: () => !!S.deck && !PREVIEW,
      markState: (m) => { document.body.classList.toggle("cmtOff", !m.marks); document.body.classList.toggle("cmtRes", !!m.resolved); },
    } });
  }
  // ---------------------------------------------------------------- 메모(엑셀 메모 · Shift+F2)
  function noteEdit() {
    if (S.edit) endEdit(true);
    if (SC.cmOf(sheet().cells[cmRef()])) { toast("이 칸에는 댓글이 있습니다 - 메모와 댓글은 한 칸에 함께 둘 수 없습니다(댓글 탭에서 답글을 다세요)", 4000); return; }
    const sh = sheet(), k = key(S.cur.r, S.cur.c), cur = cellObj(sh, k).note || "";
    document.querySelectorAll(".notePop").forEach((x) => x.remove());
    const td = $(`#grid td[data-r="${S.cur.r}"][data-c="${S.cur.c}"]`), R = td ? td.getBoundingClientRect() : { right: 200, top: 200 };
    const pop = document.createElement("div"); pop.className = "notePop";
    pop.innerHTML = `<b>${esc(sheet().name)}!${k} 메모</b><textarea rows="5" placeholder="메모 - 칸에 마우스를 올리면 보인다(엑셀 메모로 내보낸다)">${esc(cur)}</textarea><div class="acts">${cur ? '<button class="chip sm" data-n="del">지우기</button>' : ""}<span style="flex:1"></span><button class="chip sm" data-n="no">취소</button><button class="chip sm primary" data-n="ok">저장</button></div>`;
    Object.assign(pop.style, { left: Math.min(R.right + 6, innerWidth - 300) + "px", top: Math.min(R.top, innerHeight - 220) + "px" });
    document.body.appendChild(pop);
    const ta = $("textarea", pop); ta.focus(); ta.setSelectionRange(ta.value.length, ta.value.length);
    const done = (v) => {
      pop.remove();
      if (v !== null && v !== cur) mutate(() => { const o = { ...cellObj(sheet(), k) }; if (v) o.note = v; else delete o.note; putCell(sheet(), k, o); });
      focusGrid();
    };
    pop.addEventListener("click", (e2) => { const b = e2.target.closest("[data-n]"); if (!b) return; done(b.dataset.n === "ok" ? ta.value.trim() : b.dataset.n === "del" ? "" : null); });
    pop.addEventListener("keydown", (e2) => { e2.stopPropagation(); if (e2.key === "Escape") done(null); if (e2.key === "Enter" && (e2.ctrlKey || e2.metaKey)) done(ta.value.trim()); });
  }
  // ---------------------------------------------------------------- 그림 넣기(붙여넣기·파일) - 작업 공간 그림 폴더에 올리고 지금 칸에 고정한 drawings
  /** 그림의 원래 크기 필드 { nw, nh }(px 정수 · 둘 다 양수일 때만 - 못 읽었으면 빈 객체). 넣을 때 남긴다 - 속성 패널이 원본 크기 · 배율을 보인다(없는 옛 그림은 패널이 그림 파일을 읽어 보이기만) */
  function natWH(nw, nh) { nw = Math.round(+nw); nh = Math.round(+nh); return nw > 0 && nh > 0 ? { nw, nh } : {}; }
  async function insertImages(files) {
    const list = [...files].filter((f) => /^image\//.test(f.type)); if (!list.length) return false;
    if (S.edit) endEdit(true);
    const at = key(S.cur.r, S.cur.c), added = [];
    for (const f of list) {
      const r = await NexaImage.upload(api, f);  // 읽기 · 크기 재기 · 올리기 = 공용(nexa-image.js - 슬라이드·페이지와 같은 함수)
      if (!r.ok) { toast(`그림을 넣지 못했습니다: ${r.error}`); continue; }
      const [w, h] = NexaImage.fit(r.nw || 240, r.nh || 160, 600, 400);
      added.push({ type: "image", id: "pic" + Date.now().toString(36) + added.length, src: r.src, at, dx: added.length * 16, dy: added.length * 16, w, h, ...natWH(r.nw, r.nh) });  // nw · nh = 그림 파일의 원래 px(속성 패널의 원본 크기 · 배율)
    }
    if (!added.length) return true;
    mutate(() => { const sh = sheet(); sh.drawings = [...(sh.drawings || []), ...added]; growDraws(sh, added.map((d) => d.id)); });  // 그림 아래에 행이 모자라면 늘린다(같은 실행 취소)
    S.drawSel = new Set(added.map((d) => d.id)); markDrawings(); renderReqTarget();
    toast(`그림 ${added.length}개를 ${at} 에 넣었습니다 - 끌어 옮기기 · 모서리로 크기 · Delete 로 지우기`);
    return true;
  }
  /** 이 작업 공간에 이미 있는 그림 경로들 → 지금 칸에 떠 있는 그림(insertImages 와 같은 자리 · 크기 규칙 - 서버가 저장한 Word 그림 · F18) */
  async function insertImageSrcs(srcs) {
    const size = (src) => new Promise((res) => { const im = new Image(); im.onload = () => res([im.naturalWidth || 0, im.naturalHeight || 0]); im.onerror = () => res([0, 0]); im.src = assetUrl(src); });  // 못 읽으면 0 - 크기는 아래에서 240 × 160 · 원본 크기는 남기지 않는다
    const at = key(S.cur.r, S.cur.c), added = [];
    for (const src of srcs || []) {
      const [nw, nh] = await size(src), [w, h] = NexaImage.fit(nw || 240, nh || 160, 600, 400);
      added.push({ type: "image", id: "pic" + Date.now().toString(36) + added.length, src, at, dx: added.length * 16, dy: added.length * 16, w, h, ...natWH(nw, nh) });
    }
    if (!added.length) return false;
    mutate(() => { const sh = sheet(); sh.drawings = [...(sh.drawings || []), ...added]; growDraws(sh, added.map((d) => d.id)); });  // 그림 아래에 행이 모자라면 늘린다(같은 실행 취소)
    S.drawSel = new Set(added.map((d) => d.id)); markDrawings(); renderReqTarget();
    toast(`그림 ${added.length}개를 ${at} 에 넣었습니다 - 끌어 옮기기 · 모서리로 크기 · Delete 로 지우기`);
    return true;
  }
  function pickImages() { const inp = document.createElement("input"); inp.type = "file"; inp.accept = "image/*"; inp.multiple = true; inp.onchange = () => insertImages(inp.files); inp.click(); }
  /** 붙여넣기 본체 - Ctrl+V(paste 이벤트의 clipboardData)와 오른쪽 클릭 '붙여넣기'(menuPaste - navigator.clipboard.read() 로 만든 얇은 객체)가 같이 탄다(PG-178).
   *  dt = { getData(형식) → 글, files: [File] } - 그림 · Excel 표 · Word 글 + 그림 · PowerPoint 도형 · 이 화면 복사(S.clip) 판정이 모두 여기. 글로 붙여넣기(Ctrl+Shift+V)는 부르는 쪽이 먼저 가른다 */
  function pasteData(dt) {
    const t = dt.getData("text/plain"), imgs = [...(dt.files || [])].filter((f) => /^image\//.test(f.type));
    if (t && lockedIn(S.sel)) return;  // 보호된 시트의 잠긴 칸에는 붙이지 않는다
    if (imgs.length && !t) {  // 그림만 있으면 지금 칸에 그림(엑셀과 같다) - PowerPoint 도형(서버 PC 클립보드의 고유 형식)이면 떠 있는 도형으로
      const png = imgs.find((f) => f.type === "image/png");
      if (png && window.NexaClip && NexaClip.pptPaste && NexaClip.pptPaste({ base: BASE, deck: S.id, png, plain: "", done: pastePpt, fallback: () => insertImages(imgs) })) return;
      insertImages(imgs); return;
    }
    const mine = S.clip && t && t.replace(/\r\n?/g, "\n").replace(/\n$/, "") === S.clip.tsv.replace(/\r\n?/g, "\n");  // 이 화면에서 복사한 것 - 수식·서식 그대로(pasteText)
    const html = !mine && dt.getData("text/html"), grid = html ? parseHtmlTable(html) : null;
    if (grid && grid.length && grid[0].length) {  // 엑셀·웹 표 - 값 + 서식
      if (grid.excel && (/content=["']?Excel\.Sheet/i.test(html) || /data-nexa-clip=/.test(html)) && window.NexaClip && NexaClip.xlFormulas) {  // 엑셀 - 수식은 서버가 이 PC 클립보드(XML Spreadsheet)에서(서버 PC 에서만 · 안 되면 값만)
        const at = { r: S.sel.r1, c: S.sel.c1 };
        const quiet = !!grid.fxAll && !(grid.fx && grid.fx.lost);  // 이 앱이 수식을 모두 x:fmla 로 실었고 모두 되살릴 수 있다(PG-181) - 서버가 없어도 값으로 붙지 않는다
        NexaClip.xlFormulas({ base: BASE, deck: S.id, plain: t, quiet }).then((fx) => pasteHtml(grid, fx, at), () => pasteHtml(grid, null, at));
        return;
      }
      // Word · 웹의 표 + 표 밖 문단(PG-179 - 전에는 첫 표만 들어가고 문단은 알림 없이 사라졌다) - 슬라이드 F2 와 같은 공용 조각(NexaClip.htmlParts)으로 위에서 아래로.
      // Excel(엑셀 꼴 표) · 이 앱 복사(data-nexa-clip)는 타지 않는다 · 표 하나뿐이고 앞뒤 글이 없으면 전과 같은 pasteHtml
      const own = grid.excel || /content=["']?Excel\.Sheet/i.test(html) || /data-nexa-clip=/.test(html);
      const hp = !own && window.NexaClip && NexaClip.htmlParts && NexaClip.sheetParts ? NexaClip.htmlParts(html) : null;
      if (hp && hp.parts.length > 1 && hp.parts.some((p) => p.kind === "table")) { pasteHtmlParts(hp.parts); wordPics(t); return; }
      pasteHtml(grid); return;
    }
    // 글 있는 PowerPoint 도형(그림 + 글) - 슬라이드와 같은 공용 판정(NexaClip.pptAsk)이면 먼저 도형 길로 · 아니면(안 되면) 글로(F3 - 전에는 그림 + 글이면 늘 칸 글)
    const png = imgs.find((f) => f.type === "image/png") || null;
    if (!mine && t && window.NexaClip && NexaClip.pptAsk && NexaClip.pptAsk({ html: dt.getData("text/html"), plain: t, png })
      && NexaClip.pptPaste({ base: BASE, deck: S.id, png, plain: t, html: dt.getData("text/html"), done: pastePpt, fallback: () => pasteText(t) })) return;
    // Word 의 글 + 그림 - 글은 칸에 · 그림(HTML 의 file:// 임시 파일 · 브라우저가 읽어 넣은 data:)은 이 작업 공간에 두면 지금 칸에 떠 있는 그림으로(F18 - 공용 NexaClip.pastePics · clipPics · 페이지 · 슬라이드와 같은 기준)
    // 그림이 있으면 글은 HTML 문단에서(PG-179 와 같은 한 행 한 칸) - 서식 없는 글(text/plain)은 본문 안 그림 자리를 빈칸으로 적어 칸 글 앞에 샌다(' 그림 자리')
    const pics = picSrcs(t);
    const tp = pics.length && NexaClip.htmlParts ? (NexaClip.htmlParts(dt.getData("text/html"), { pics: true, files: Object.fromEntries(pics.map((x) => [x, x])) }) || { parts: [] }).parts.filter((p) => p.kind !== "image") : [];
    if (tp.length) pasteHtmlParts(tp); else if (t) pasteText(t);
    if (!mine) wordPics(t);
    function picSrcs(t2) { return !mine && t2 && t2.trim().length >= 4 && window.NexaClip && NexaClip.pastePics && NexaClip.clipPics ? NexaClip.pastePics(dt.getData("text/html")) : []; }
    function wordPics(t2) {  // PG-179 의 표 + 문단 길도 같은 그림 처리
      const fsrc = picSrcs(t2);
      if (fsrc.length) NexaClip.clipPics({ api, deck: S.id, plain: t2, urls: fsrc }).then((map) => {
        const srcs = fsrc.map((u) => map[u]).filter(Boolean), lost = fsrc.length - srcs.length;
        if (srcs.length) insertImageSrcs(srcs);
        if (lost) toast(`그림 ${lost}개는 가져오지 못했습니다(다른 기기의 클립보드 · 지원하지 않는 형식) - 그림만 따로 복사해 붙이세요`, 5000);
      }, () => {});
    }
  }
  /** 오른쪽 클릭 '붙여넣기'(PG-178) - 시스템 클립보드를 navigator.clipboard.read() 로 읽어(text/html · text/plain · image/*) Ctrl+V 와 같은 pasteData 로.
   *  HTML 은 다듬지 않은 원문을 청한다(unsanitized - 크롬 122+ · 모르는 브라우저는 그 인자를 무시하고 다듬은 HTML 을 준다 → 표식 · x:fmla · <style> 이 빠질 수 있다 = Ctrl+V 와의 차이).
   *  화면 사이 개체(공용 모형 - HTML 표식 data-nexa-clip + 보관한 복사)는 Ctrl+V 처럼 공용 개체 붙여넣기(DRW.pasteFrom)가 먼저 받는다.
   *  read() 가 없거나 거절되면 전처럼 readText → 글로 · 그것도 막히면 Ctrl+V 를 쓰라고 알린다 */
  async function menuPaste() {
    const nc = navigator.clipboard; let dt = null;
    if (nc && nc.read) {
      try {
        let items; try { items = await nc.read({ unsanitized: ["text/html"] }); } catch (er) { if (er && er.name === "NotAllowedError") throw er; items = await nc.read(); }  // 인자를 못 받는 브라우저(TypeError 등)는 인자 없이 한 번 더
        const got = { "text/html": "", "text/plain": "" }, files = [];
        for (const it of items || []) for (const ty of it.types || []) {
          if ((ty === "text/html" || ty === "text/plain") && !got[ty]) got[ty] = await (await it.getType(ty)).text();
          else if (/^image\//.test(ty) && !files.length) { const b = await it.getType(ty); files.push(new File([b], `clip.${(ty.split("/")[1] || "png").replace(/[^a-z0-9]/gi, "") || "png"}`, { type: ty })); }
        }
        dt = { getData: (k) => got[k] || "", files };
      } catch (er) { dt = null; }
    }
    if (dt) {
      if (S.edit) endEdit(true);
      if (DRW && DRW.pasteFrom && DRW.pasteFrom(dt)) return;  // 다른 화면 · 이 화면에서 복사한 개체(그림 · 도형) - Ctrl+V 와 같은 길
      if (dt.getData("text/plain") || dt.files.length) pasteData(dt);
      return;
    }
    try { pasteText(await navigator.clipboard.readText()); } catch (er) { toast("Ctrl+V 로 붙여넣으세요(브라우저가 클립보드 읽기를 막았습니다)", 4000); }
  }
  /** 'AI 요청 남기기' - 칸 메뉴 · 행/열 머리 메뉴가 같이 쓴다 */
  function reqHere() { $("#reqWhole").checked = false; document.body.classList.remove("noside"); if (window.NexaSheetSide) NexaSheetSide.showTab("reqs"); renderReqTarget(); $("#reqText").focus(); }
  /** 행(axis "r") · 열("c") 머리 오른쪽 클릭 메뉴(엑셀과 같은 한 단계 - 하위 메뉴 없음): 잘라내기 · 복사 · 붙여넣기 | 삽입 · 삭제 · 내용 지우기 | 셀 서식… · 행 높이…(열 너비…) · 숨기기 · 숨기기 취소 | AI 요청.
   *  삽입 = 고른 행 수만큼 위에(열은 왼쪽에) · 삭제 = 고른 행(열) - 창 없이 바로. 숨기기 취소 = 고른 범위와 그 옆에 숨긴 행(열)이 있을 때만 켜짐(NexaSheetX.hide 가 푸는 범위와 같다) */
  function headMenuItems(axis, g) {
    const isR = axis === "r", a = isR ? g.r1 : g.c1, b = isR ? g.r2 : g.c2, n = b - a + 1, nm = (i) => (isR ? String(i + 1) : colName(i));
    const hid = new Set(sheet()[isR ? "hiddenRows" : "hiddenCols"] || []);
    let anyHid = false; for (let i = Math.max(0, a - 1); i <= b + 1 && !anyHid; i++) if (hid.has(nm(i))) anyHid = true;
    const SX = window.NexaSheetX, p = insDelPlan(g, false, isR ? "row" : "col");
    return [
      { h: `${isR ? "행" : "열"} ${nm(a)}${n > 1 ? "~" + nm(b) + ` (${n}개)` : ""}` },
      { label: "잘라내기", key: "Ctrl+X", act: () => { document.execCommand("cut") || copyRange(true); } },
      { label: "복사", key: "Ctrl+C", act: () => { document.execCommand("copy") || copyRange(); } },
      { label: "붙여넣기", key: "Ctrl+V", act: menuPaste },
      "-",
      { label: "삽입", key: "Ctrl++", act: () => axisOp(axis, p.at, p.n) },
      { label: "삭제", key: "Ctrl+-", act: () => axisOp(axis, p.at, -p.n) },
      { label: "내용 지우기", key: "Delete", act: () => clearRange(g) },
      "-",
      { label: "셀 서식…", key: "Ctrl+1", act: formatDialog },
      { label: isR ? "행 높이…" : "열 너비…", act: () => sizeDialog(axis) },
      { label: "숨기기", key: isR ? "Ctrl+9" : "Ctrl+0", act: () => { if (SX) SX.hide(axis, true); } },
      { label: "숨기기 취소", disabled: !anyHid, act: () => { if (SX) SX.hide(axis, false); } },
      "-",
      { label: "이 범위에 AI 요청 남기기", act: reqHere },
    ];
  }
  /** 칸 오른쪽 클릭 메뉴 항목(PG-195 · DR-P29 - 슬라이드 · 페이지 표 칸 메뉴와 같은 기준: 처음 화면 ≤ 14 · 덜 쓰는 것은 묶음 ›).
   *  처음 화면 = 잘라내기 · 복사 · 붙여넣기 · 지우기 · 서식 · 새 댓글 · 메모 · 병합 · 삽입… · 삭제… + '넣기 ›'(그림 · 도형 · 글 상자 - 전에는 도형 다섯 줄이 펼쳐져 있었다) + AI 요청. 문구 · 단축키는 그대로(자리만).
   *  삽입… · 삭제… = 엑셀 칸 메뉴와 같다(셀 삽입/삭제 창 - 행·열 전체가 골라져 있으면 창 없이 바로 '삽입' · '삭제'). 메모가 있는 칸은 '메모 ›'(고치기 · 지우기)로 묶는다 - 처음 화면 14 상한 */
  function gridMenuItems(g, at) {
    const whole = selWhole(g, G.rows, G.cols), direct = whole === "r" || whole === "c", noted = !!cellObj(sheet(), key(S.cur.r, S.cur.c)).note;
    const noteEditItem = { label: noted ? "메모 고치기…" : "메모 넣기…", key: "Shift+F2", act: noteEdit };
    return [
      { h: `${sheet().name}!${rangeName(g)}` },
      { label: "잘라내기", key: "Ctrl+X", act: () => { document.execCommand("cut") || copyRange(true); } },
      { label: "복사", key: "Ctrl+C", act: () => { document.execCommand("copy") || copyRange(); } },
      { label: "붙여넣기", key: "Ctrl+V", act: menuPaste },  // Ctrl+V 와 같은 길(PG-178 - 전에는 readText 로 글만)
      { label: "내용 지우기", key: "Delete", act: () => clearRange(g) },
      { label: "셀 서식…", key: "Ctrl+1", act: formatDialog },
      { label: "서식 지우기", act: () => mutate(() => { const sh = sheet(); eachCell(g, (r, c, k) => { const o = cellObj(sh, k); putCell(sh, k, { v: o.v, f: o.f, farRef: o.farRef, cm: o.cm, link: o.link, linkTip: o.linkTip }); }); }) },  // 댓글 · 링크 · 한도 밖 참조 표지는 남긴다(엑셀과 같다)
      { label: cellObj(sheet(), key(S.cur.r, S.cur.c)).link ? "링크 고치기…" : "링크…", key: "Ctrl+K", act: insertLink },
      "-",
      ...(CMT ? [CMT.menuItem()] : []),  // 새 댓글(공용 nexa-comments.js - 세 화면 같은 항목 · 댓글이 있는 칸이면 그 스레드로)
      noted ? { label: "메모", sub: [noteEditItem, { label: "메모 지우기", act: () => mutate(() => { const sh = sheet(); eachCell(g, (r, c, k) => { const o = { ...cellObj(sh, k) }; if (o.note) { delete o.note; putCell(sh, k, o); } }); }) }] } : noteEditItem,
      "-",
      { label: mergeAt(sheet(), S.cur.r, S.cur.c) ? "병합 해제" : "셀 병합", act: toggleMerge },
      { label: direct ? "삽입" : "삽입…", key: "Ctrl++", act: () => insDel(false) },
      { label: direct ? "삭제" : "삭제…", key: "Ctrl+-", act: () => insDel(true) },
      // 묶음 '넣기 ›'(슬라이드 '요소 추가' · 명령 팔레트의 '넣기'와 같은 낱말) - 그림 · 도형 · 글 상자
      { label: "넣기", sub: [
        { label: "그림 넣기…", act: pickImages }, "-",
        ...NexaShape.kindList("sheet").map(([k, t]) => ({ label: "도형 넣기 - " + t, act: () => insertShape(k) })),  // 사각형 · 둥근 사각형 · 타원 · 선 · 화살표(공용 목록)
        { label: "글 상자 넣기", act: () => insertShape("rect", true) },
        ...(window.NexaSheetChart ? ["-", { label: "차트 넣기…", act: () => NexaSheetChart.menu(at) }] : [])] },  // 차트 - 고른 범위(한 칸이면 이어진 데이터)로 · 종류 목록은 슬라이드와 같은 것(render.js chartKinds)
      "-",
      { label: "이 범위에 AI 요청 남기기", act: reqHere },
    ];
  }
  function gridMenu(e) {
    const im = e.target.closest("#draws .drw");
    if (im && window.NexaSheetSide) { e.preventDefault(); NexaSheetSide.drawMenu(e); return; }  // 그림 - 슬라이드 요소 메뉴처럼(sheetside.js)
    if (!e.target.closest("td, th")) return;
    e.preventDefault();
    const at = { x: e.clientX, y: e.clientY }, thr = e.target.closest("th[data-row]"), thc = e.target.closest("th[data-col]");
    if (thr || thc) { openMenu(at, headMenuItems(thr ? "r" : "c", S.sel)); return; }  // 행 · 열 머리 - 엑셀 머리 메뉴(선택은 onGridDown 이 먼저 맞춘다 - 고른 범위 밖 머리면 그 행 · 열)
    openMenu(at, gridMenuItems(S.sel, at));
  }

  // ---------------------------------------------------------------- 시작
  async function init() {
    if (PREVIEW) document.body.classList.add("preview", "noside");
    if (window.NexaMenu && NexaMenu.mount && !PREVIEW) NexaMenu.mount($("#menuBtn")); else $("#menuBtn").remove();
    if (!S.id) { location.replace("index.html"); return; }
    { const ss = $("#sizeSel"); NexaShell.unpop(ss); ss.outerHTML = NexaFormat.sizeHtml({ id: "sizeSel", title: ss.title || "글자 크기(pt)" }); $("#sizeSel").closest(".nx-size").dataset.prio = "9"; NexaFormat.bindSize(document); }  // 크기 칸 = 공용(숫자 · ▲▼ · 목록 - 세 화면 같은 모양 · 값은 전처럼 #sizeSel 의 change)
    { const ab = $("#alBtns"); NexaShell.unpop(ab); if (ab) ab.outerHTML = NexaFormat.alignHtml(["left", "center", "right"], { cls: "ib", attr: (k) => `data-t="al" data-v="${k}" data-prio="8"` }); }  // 정렬 단추 = 공용 그림(선택자 data-t="al" 은 그대로)
    // 글자색 · 배경 단추 = 공용 c · hl(아래 NexaFormat.bind 가 배선) - 문서를 읽기 전에 넣는다(renderToolState 가 #colorBar · #fillBar 를 칠한다)
    //   분리형(왼쪽 = 마지막 색 바로 · 오른쪽 ▾ = 색 창 - 세 화면 같은 모양): data-mark · data-t 는 ▾ 쪽 · 막대(#colorBar · #fillBar)는 왼쪽 단추 안 = 마지막 색
    { const bb = $('#tools [data-t="border"]'); NexaShell.unpop(bb); if (bb && window.NexaColor && NexaColor.borderButton) bb.outerHTML = NexaColor.borderButton({ cls: "ib", attr: `data-t="border" data-prio="5"`, mainAttr: `data-t="borderlast" data-prio="5"`, title: "테두리", more: "테두리 ▾", moreTitle: bb.title }); }  // 테두리 = 분리형(왼쪽 = 마지막 테두리 · ▾ = 전의 메뉴)
    { const lc = NexaColor.last("text"), lh = NexaColor.last("cell");  // 공용 색 종류(글자색 text · 칸 배경 = 표 칸 채움 cell - 세 화면 같은 기억)
      NexaShell.unpop($('#tools [data-t="clearClr"]'));
      $('#tools [data-t="clearClr"]').insertAdjacentHTML("beforebegin", NexaFormat.html(["c", "hl"], { cls: "clr", attr: (k) => `data-t="${k === "c" ? "color" : "fill"}" data-prio="10"`, title: (k) => (k === "c" ? "글자색" : "배경(채우기)"), split: { hl: "cell", ownBar: true },
        label: (k) => (k === "c" ? `<span>A</span><span class="bar nx-cb-bar" id="colorBar" style="background:${esc(lc)}"></span>` : `<span>▧</span><span class="bar nx-cb-bar" id="fillBar" style="background:${esc(lh)}"></span>`) }));
      for (const b of $$("#tools [data-mark-last]")) b.dataset.prio = "10"; }  /* 분리형의 왼쪽(마지막 색 바로)도 ▾ 와 같은 차례 - opts.attr 는 ▾ 쪽에만 붙는다 */
    fillFmtSel("");
    if (LS.get("sheetNoSide", "0") === "1" && !PREVIEW) document.body.classList.add("noside");
    // 옆 패널 폭(기억한 값)은 아래 NexaSide.resizer 가 넣는다
    if (!PREVIEW) { const c = await api("GET", "/api/config"); if (c.ok && c.data && c.data.brand && c.data.brand.logo) TH.brandLogo = "/" + String(c.data.brand.logo).replace(/^[/]+/, ""); }
    // 요청 패널(공용 nexa-reqpanel.js) - 세션 표시·요청 모듈·보내기·목록·이벤트 배선. 시트 쪽 차이만 어댑터로 준다
    PANEL = NexaReqPanel.mount({
      api, toast, openMenu, esc, base: BASE, deckId: () => S.id, state: S, target: SHEET_TARGET, ready: () => !!S.deck,
      buildBody: () => { const body = { slide: sheet().id }, rg = reqTargetRange(), ds = reqDraws(); if (rg) body.range = rg; if (ds) { body.elements = ds; body.element = ds[0]; } return body; },  // 고른 그림 = 슬라이드 요청의 element·elements 와 같은 칸
      beforeSend: async () => { if (S.edit) endEdit(true); if (S.dirty) await save(); },  // 세션이 지금 화면 내용을 보고 고치게 먼저 저장
      filter: { test: (q) => !S.reqTab || reqSlide(q) === sheet().id,
        html: (recent) => `<span class="seg"><button data-v="1" class="${S.reqTab ? "on" : ""}">이 탭</button><button data-v="0" class="${S.reqTab ? "" : "on"}">최근 (${recent.length})</button></span>`,
        click: (b) => { if (!b.dataset.v) return false; S.reqTab = b.dataset.v === "1"; LS.set("sheetReqTab", S.reqTab ? "" : "0"); return true; } },
      olderNote: `<div class="hint" style="font-size:11.5px;margin:2px 4px 6px">최근 24시간에 진행된 요청과 아직 끝나지 않은 요청만 보입니다 - 이전 것은 [더보기]</div>`,
      emptyText: () => `${S.reqTab ? "이 탭에 최근 요청이 없습니다" : "최근 요청이 없습니다"}<br>셀 범위를 고르고 위에 적어 보내세요.`,
      typed: { get: () => LS.get(typedKey(), ""), set: (v) => LS.set(typedKey(), v) },
      preClick: reqPreClick,
      onRender: () => { if (S.reqCur) { const c = $(`#reqList .req[data-rid="${CSS.escape(S.reqCur)}"]`); if (c) c.classList.add("cur"); } },
      onChange: () => { renderMarks(); renderTabs(); aiWatch(); },
      onDeckChanged: () => poll(true),
    });
    SESS = PANEL.SESS; RQ = PANEL.RQ;
    mountComments();  // 댓글 탭(공용 nexa-comments.js)
    if (!PREVIEW) { const [q, ss] = await Promise.all([api("GET", `/api/requests/${encodeURIComponent(S.id)}`), api("GET", "/api/session")]);
      if (q.ok && Array.isArray(q.data)) S.reqs = q.data; if (ss.ok && ss.data) renderSession(ss.data); }
    await loadFonts(); fillFontSel("");  // 글꼴 세트·목록(슬라이드와 같은 tokens.json) - 격자를 그리기 전에
    if (!(await loadDeck(false))) return;
    {  // 엑셀 가져오기 경고(그림·조건부 서식·배열 수식 등 - sheetnew.js 가 남김) - 한 번 보이고 지운다
      let w = ""; try { w = sessionStorage.getItem("nexaImportWarn") || ""; sessionStorage.removeItem("nexaImportWarn"); } catch (e) { /* 저장소 없음 */ }
      if (w) toast(`엑셀에서 가져오며 바뀐 것\n${w}`, 12000);
      importCutNotice();  // 한도로 잘렸으면 '제한 없이 다시 가져오기' 띠(토스트는 12초에 사라진다 - 띠는 닫을 때까지 · 기능 찾기에도 같은 명령)
    }
    { const t = LS.get(typedKey(), ""); if (t) $("#reqText").value = t; }

    const W = $("#gridWrap");
    W.addEventListener("scroll", onGridScroll, { passive: true });
    W.addEventListener("scroll", fillOptScroll, { passive: true });  // 채운 범위가 화면 밖으로 나가면 자동 채우기 옵션 단추를 없앤다
    // 창 크기 · 옆 패널 폭이 바뀌면(격자 보이는 너비가 바뀜) 틀 고정을 풀지 다시 본다 - 옆 패널 폭은 아래 NexaSide.resizer 의 onResize(놓을 때)가 부른다
    let fzT = 0; const fzRecheck = () => { if (!S.deck || !sheet().freeze) return; clearTimeout(fzT); fzT = setTimeout(() => { const was = !!S.fzOff; if (!!effFz(sheet()).off !== was) { renderGrid(); renderSel(); } }, 150); };
    window.addEventListener("resize", fzRecheck);
    bindDrawRotate();  // 도형 회전 손잡이 · 두 번 눌러 글 칸으로
    attachDrawings();  // 그림 조작 - onGridDown 보다 먼저 건다(같은 누르기에서 고르기가 먼저)
    W.addEventListener("mousedown", onGridDown);
    W.addEventListener("contextmenu", (e) => { if (e.target.closest("#fillOptBtn")) { e.preventDefault(); return; } gridMenu(e); });
    W.addEventListener("dblclick", (e) => {
      if (e.target.closest("#fillOptBtn")) { e.preventDefault(); return; }
      if (e.target.closest("#fillHandle")) { e.preventDefault(); if (!S.edit && performance.now() - fillDblAt > 800) fillDownAuto(); return; }  // 두 번째 누름에서 이미 채웠으면 건너뛴다(합성 dblclick 만 온 경우는 여기서 채운다)
      const rz = e.target.closest("[data-rzc]"); if (rz) { e.preventDefault(); autoFitCols(+rz.dataset.rzc); return; }  // 열 경계 두 번 = 내용에 맞춤(고른 열 모두)
      const rr = e.target.closest("[data-rzr]"); if (rr) { e.preventDefault(); autoFitRows(+rr.dataset.rzr); return; }  // 행 경계 두 번 = 기본 높이(줄바꿈 칸은 줄 수만큼)
      const td = e.target.closest("td[data-r]"); if (td) { e.preventDefault(); startEdit("edit"); }
    });
    W.addEventListener("click", (e) => { if (!S.edit && !S.shapeEd && !e.target.closest("button")) focusGrid(); });
    const ed = ED();
    ed.addEventListener("keydown", onEditorKey);
    ed.addEventListener("input", onEditorInput);
    ed.addEventListener("blur", (e) => { if (S.edit && e.relatedTarget !== $("#fxIn")) endEdit(true); });  // 다른 곳을 누르면 입력을 넣는다(수식 줄로 옮길 때만 이어서)
    ed.addEventListener("compositionstart", () => { if (!S.edit) { S.edit = { r: S.cur.r, c: S.cur.c, mode: "enter", orig: rawText(sheet(), key(S.cur.r, S.cur.c)) }; ed.classList.add("on"); placeEditor(); } });
    $("#addRows").onclick = () => addRows(20);
    // 셀 복사 - 글(탭 구분) + HTML(엑셀에 붙이면 서식도) + 그림(엑셀처럼 범위의 모양을 그림으로도 - 다른 프로그램에 그림으로 붙일 수 있다 · nexa-clip.js)
    const copyCells = (cut) => (e) => {
      if (document.activeElement !== ed || S.edit) return; e.preventDefault();
      const hi = {}, h0 = copyHtml(hi), item = cut ? null : rangeItem(), mk = window.NexaClip && NexaClip.markHtml ? NexaClip.markHtml(h0) : { html: h0 }, html = mk.html, plain = copyRange(cut);  // 잘라내면 범위가 비므로 그림은 올리지 않는다
      e.clipboardData.setData("text/plain", plain); e.clipboardData.setData("text/html", html);
      // PowerPoint 표 형식도 덧붙인다(서버 PC 에서 편집할 때 - 슬라이드 표와 같은 길 · 칸 서식 · 열 너비 · 행 높이) - 쓰기가 끝날 때마다(복사 직후 · 그림을 더한 뒤)
      // + Excel 형식(XML Spreadsheet - 수식 · 숫자 형식 · 서식 · 병합 · 열 너비 · 행 높이)도 같은 때에(엑셀에 그냥 붙이면 수식째)
      // 단 팔레트 밖 글자색이 있고 수식이 모두 HTML(x:fmla)로 가면 Excel 이 HTML 을 고르게 이 앱 이름의 형식으로만 싣는다(XML 이면 글자색이 56색으로 바뀐다 - PG-136 E6)
      const xls = mk.id ? rangeXls() : null, excel = !xls || xls.fontKeeps || !!hi.fxLost;
      const native = () => { if (item && mk.id && NexaClip.nativeSend) NexaClip.nativeSend({ base: BASE, deck: S.id, marker: mk.id, els: [NexaClip.tableObj(item)] }); if (xls && NexaClip.xlsSend) NexaClip.xlsSend({ base: BASE, deck: S.id, marker: mk.id, xml: xls.xml, excel }); };
      if (item || xls) setTimeout(native, 0);
      // 상한 때문에 빠진 형식은 한 번 알린다(F25 - 3000칸 · 4000px = 그림 · PowerPoint 표 / 5만 칸 = Excel 형식)
      const nCell = (S.sel.r2 - S.sel.r1 + 1) * (S.sel.c2 - S.sel.c1 + 1);
      if (window.NexaClip && NexaClip.bigNote) { if (!cut && !item && G.colX.length) NexaClip.bigNote("pic"); if (mk.id && !xls && nCell > 50000) NexaClip.bigNote("xls"); }
      if (item && window.NexaClip && NexaClip.writeWithPng) NexaClip.writeWithPng({ html, plain, after: native, make: () => NexaClip.draw([item]) });
    };
    document.addEventListener("copy", copyCells(false)); document.addEventListener("cut", copyCells(true));
    document.addEventListener("paste", (e) => {
      if (document.activeElement !== ed || S.edit) return; e.preventDefault();
      // 글로 붙여넣기(Ctrl+Shift+V 뒤에 온 paste - 보통은 sheetx 의 값만 붙여넣기가 키에서 받지만, 이벤트로 온 경우도 같은 결과여야 한다): 표 서식 · 그림 없이 글(값)만
      if (window.NexaClip && NexaClip.asText(true)) { const t = e.clipboardData.getData("text/plain"); if (t) { const keep = S.clip; S.clip = null; pasteText(t); if (keep && !keep.cut) S.clip = { ...keep, show: false }; } return; }
      pasteData(e.clipboardData);  // 오른쪽 클릭 '붙여넣기'(menuPaste)와 같은 함수(PG-178)
    });
    W.addEventListener("dragover", (e) => { if ([...(e.dataTransfer.items || [])].some((i) => i.kind === "file")) e.preventDefault(); });
    W.addEventListener("drop", (e) => { const fs2 = [...(e.dataTransfer.files || [])]; if (!fs2.some((f) => /^image\//.test(f.type))) return; e.preventDefault(); const td = document.elementFromPoint(e.clientX, e.clientY); const c = td && td.closest("td[data-r]"); if (c) selectCell(+c.dataset.r, +c.dataset.c); insertImages(fs2); });
    // 수식 줄
    const fx = $("#fxIn");
    // 입력줄은 칸의 값을 고친다 - 그림 · 도형을 고른 채 들어오면 그 선택을 푼다(PG-199 ③): 입력줄의 화살표는 늘 글자 · 줄 이동(textarea 기본)이고, Enter · Tab 으로 격자에 돌아온 뒤의 화살표도 개체가 아니라 칸을 옮긴다
    fx.addEventListener("focus", () => { if (S.drawSel) { S.drawSel = null; markDrawings(); renderReqTarget(); } if (S.edit) { fx.value = ED().value; } fmlHl(); });
    // 입력줄에서 치기 시작하면 그 칸의 편집이 시작된다(S.edit - 칸 안 편집과 같은 상태: 칸에도 같은 글이 보이고 · 칸을 누르면 참조(point)나 확정 · Esc 취소).
    // 전에는 입력줄만 바뀌고 S.edit 이 없어 다른 칸을 누르면 친 글이 사라졌다. 보호된 잠긴 칸이면 전처럼 시작하지 않는다
    fx.addEventListener("input", () => {
      if (!S.edit && S.deck && !lockedIn({ r1: S.cur.r, c1: S.cur.c, r2: S.cur.r, c2: S.cur.c })) { S.edit = { r: S.cur.r, c: S.cur.c, mode: "edit", orig: rawText(sheet(), key(S.cur.r, S.cur.c)) }; ED().classList.add("on"); const H = $("#fillHandle"); if (H) H.hidden = true; }
      if (S.edit) { ED().value = fx.value; placeEditor(); } else fmlHl();
    });
    fx.addEventListener("blur", (e) => { if (S.edit && e.relatedTarget !== ED() && !(e.relatedTarget && e.relatedTarget.closest && e.relatedTarget.closest("#fxSplit, #fxTog"))) endEdit(true); setTimeout(fmlHl, 0); });  // 다른 곳으로 초점이 가면 넣는다(칸 안 편집기의 blur 와 같다 - 칸 안으로 옮길 때만 이어서)
    fx.addEventListener("scroll", () => { const h = $("#fxHl"); h.scrollLeft = fx.scrollLeft; h.scrollTop = fx.scrollTop; });
    document.addEventListener("selectionchange", () => { if (fmlEl()) { const h = $("#fxHl"); h.scrollLeft = fx.scrollLeft; h.scrollTop = fx.scrollTop; evalTip(); } else $("#evalTip").hidden = true; });
    // selectionchange 하나에만 기대지 않는다 - 브라우저가 그 이벤트를 그리기 주기에 실어 보내 늦거나 빠질 수 있다(가려진 창 등). 입력칸의 select · 키·마우스를 뗄 때도 같이 본다
    for (const el of [ED(), fx]) for (const t of ["select", "keyup", "mouseup"]) el.addEventListener(t, () => { if (fmlEl() === el) evalTip(); });
    fx.addEventListener("keydown", (e) => {
      if (e.isComposing) return;
      if (e.key === "F9") { e.preventDefault(); evalF9(fx); return; }
      if (e.key === "F4" && !e.ctrlKey && !e.metaKey && !e.altKey && S.edit) { e.preventDefault(); pointF4(fx); return; }  // 참조 절대/상대 순환(칸 안 편집과 같다)
      if (e.key === "Enter" && e.altKey) { e.preventDefault(); if (!document.execCommand("insertText", false, "\n")) { fx.setRangeText("\n", fx.selectionStart, fx.selectionEnd, "end"); fx.dispatchEvent(new Event("input")); } return; }  // 줄바꿈 넣기(칸 안 편집과 같다 - 엑셀) · 방향키는 입력줄 안에서 줄 · 글자 이동(textarea 기본)
      if (e.key === "Enter" || e.key === "Tab") {
        e.preventDefault(); const v = fx.value, k = key(S.cur.r, S.cur.c), tv = v !== rawText(sheet(), k) ? typedText(v) : v;
        if (S.edit) { S.edit = null; ED().classList.remove("on"); ED().value = ""; }
        if (tv !== rawText(sheet(), k) || farAt(sheet(), k)) { const r0 = S.cur.r, c0 = S.cur.c; mutate(() => setInput(sheet(), k, tv)); dvAfter(r0, c0, tv); }  // 입력줄에서 넣어도 데이터 유효성(칸 안 편집의 endEdit 와 같다 - 전에는 입력줄 경로만 검사가 빠졌다)
        focusGrid(); if (e.key === "Enter") advance(e.shiftKey ? -1 : 1, 0); else advance(0, e.shiftKey ? -1 : 1);
      }
      if (e.key === "Escape") { e.preventDefault(); if (S.edit) endEdit(false); fx.value = rawText(sheet(), key(S.cur.r, S.cur.c)); fx.blur(); focusGrid(); fmlHl(); }  // 참조 표시도 바로 걷는다(초점이 이미 격자에 있으면 blur 가 오지 않는다)
    });
    // 수식 입력줄 펼치기 · 접기 · 높이(sheetfxbar.js - 쉐브론 · Ctrl+Shift+U · 아래 가장자리 끌기 · 기억). 높이가 바뀌면 격자 영역이 그만큼 줄고(flex) 거울 · 가상 스크롤 · 틀 고정을 다시 맞춘다
    if (window.NexaFxBar) NexaFxBar.bind({ input: fx, bar: $("#fbar"), toggle: $("#fxTog"), split: $("#fxSplit"), onLayout: () => { fmlHl(); onGridScroll(); fzRecheck(); }, onBox: fmlHl });
    $("#nameBox").addEventListener("keydown", (e) => {
      if (e.key !== "Enter") return; e.preventDefault();
      let v = $("#nameBox").value.trim(), ti = S.ti;
      const p = splitTab(v); if (p && p.sheet != null) { const i = S.deck.sheets.findIndex((s) => s.name.toLowerCase() === p.sheet.toLowerCase()); if (i >= 0) ti = i; v = p.ref; }
      const g = parseRange(v.toUpperCase()); if (!g) { toast("셀 주소를 읽지 못했습니다 - 예: B3 · B2:D5 · Sheet2!A1"); return; }
      if (ti !== S.ti) switchTab(ti);
      const d = dims(sheet()); if (g.r2 >= d.rows || g.c2 >= d.cols) mutate(() => growSize(sheet(), g.r2, g.c2));
      selectRange(g); focusGrid();
    });
    // 서식 줄
    // 굵게 · 기울임 · 밑줄 · 취소선 - 공용 단추(nexa-format.js). 시트는 글 편집기가 아니라 고른 칸들의 서식을 켜고 끈다(취소선의 칸 속성 이름은 strike)
    NexaShell.unpop($("#undoSep"));  /* 문서를 읽는 동안 첫 배치가 구분선을 ⋯ 창으로 옮겼으면 제자리로 - 아니면 단추가 창 안에 생긴다 */
    $("#undoSep").insertAdjacentHTML("afterend", NexaFormat.html(["b", "i", "u", "s"], { cls: "ib", attr: (k) => `data-t="${k}" data-prio="10"`, title: (k) => (k === "s" ? "취소선 (Ctrl+5)" : "") }));
    // 글자색 · 배경 - 공용 색 단추(c · hl - 페이지 · 슬라이드와 같은 배선). 시트 고유: 단추 안은 지금 칸 색 막대(#colorBar · #fillBar - 전과 같은 그림) · hl = 칸 배경(fill)
    //   ▾ 를 누르면 공용 색 고르기 창(지금 값 = 지금 칸의 색) · 고른 값은 #RRGGBB 대문자로 고른 칸 전체에(applyStyle - 실행 취소 한 단계) · 없음 = 그 색만 지운다 · 키보드 click 도 같은 길
    NexaFormat.bind($("#tools"), () => ({
      toggle: (k) => { if (S.edit) endEdit(true); toggleStyle(k === "s" ? "strike" : k); },
      state: () => { if (S.edit) endEdit(true); const o = effCell(cellObj(sheet(), key(S.cur.r, S.cur.c))), hx = (v) => { const c = palColor(v); return typeof c === "string" && /^#[0-9a-f]{6}$/i.test(c) ? c.toLowerCase() : ""; }; return { marks: { c: hx(o.color), hl: hx(o.fill) } }; },  // 색 창을 열기 전 - 칸 편집을 넣고 지금 칸 색을 값으로
      setMark: (k, v) => { if (S.edit) endEdit(true); applyStyle({ [k === "c" ? "color" : "fill"]: v ? String(v).toUpperCase() : undefined }); },
    }), {
      split: { hl: "cell" },  // 분리형 단추의 왼쪽(마지막 색) - 고른 칸 전체에 바로(setMark) · 창에서 고른 색이 다음 마지막 색(막대도 그 색)
      pick: (k, anchor, apply, now) => NexaColor.open(anchor, { value: now || "", groups: colorGroups(), noneLabel: k === "c" ? "색 없음(기본 글자색)" : "배경 없음", onPick: apply }),
      after: (k) => { if (k === "c" || k === "hl") focusGrid(); },  // 색을 고른 뒤 격자로 초점(전과 같다) - 굵게 등은 전처럼 그대로
    });
    $("#tools").addEventListener("mousedown", (e) => { if (e.target.closest("button")) e.preventDefault(); });
    $("#tools").addEventListener("click", (e) => {
      const b = e.target.closest("button[data-t]"); if (!b) return;
      if (S.edit) endEdit(true);
      const t = b.dataset.t;
      if (b.dataset.mark) return;  // 공용 글자 서식 단추 - NexaFormat.bind 가 처리했다
      if (t === "al") { const cur = cellObj(sheet(), key(S.cur.r, S.cur.c)).align; applyStyle({ align: cur === b.dataset.v ? undefined : b.dataset.v }); }
      else if (t === "wrap") toggleStyle("wrap");
      else if (t === "indInc" || t === "indDec") mutate(() => { const sh = sheet(), d = t === "indInc" ? 1 : -1; eachCell(S.sel, (r, c, k) => { const o = cellObj(sh, k), n = Math.max(0, Math.min(15, (+o.indent || 0) + d)); putCell(sh, k, { ...o, indent: n || undefined }); }); });  // 들여쓰기 한 단계(엑셀 0~15)
      else if (t === "clearClr") applyStyle({ color: undefined, fill: undefined });
      else if (t === "merge") toggleMerge();
      else if (t === "rowcol") { rowColMenu(b); return; }
      else if (t === "insert") { NexaCmd.insert(b); return; }  // ＋ 넣기 ▾ - 도형(화살표 등) · 글 상자 · 그림 · 차트 · 링크 · 메모 · 댓글(공용 nexa-cmd.js 패널)
      else if (t === "chart") { if (window.NexaSheetChart) NexaSheetChart.menu(b); return; }  // 차트 넣기 ▾ - 종류 목록(슬라이드와 같은 것)
      else if (t === "freeze") toggleFreeze();
      else if (t === "grid") toggleGrid();
      else if (t === "border") { const go = (v) => { const o = window.NexaColor ? NexaColor.setBorder(v) : v; applyBorder(o); }; if (window.NexaColor && NexaColor.openBorder) NexaColor.openBorder(b, { groups: colorGroups(), onPick: go }); else openMenu(b, [["all", "모든 테두리"], ["box", "바깥 테두리"], ["bottom", "아래 테두리"], ["clear", "테두리 없음"]].map(([w, l]) => ({ label: l, act: () => go({ where: w }) }))); return; }  // ▾ = 공용 테두리 창(어디에 · 굵기 · 모양 · 색 - 페이지 '선 적용'과 같은 구성) · 고른 것 = 마지막 테두리(공용 tborder)
      else if (t === "borderlast" && window.NexaColor) applyBorder(NexaColor.lastPick("tborder", NexaColor.TB_DEF));  // 분리형 왼쪽 - 마지막 테두리(변 · 굵기 · 모양 · 색 전부)
      focusGrid();
    });
    $("#fontSel").addEventListener("change", (e) => { applyStyle({ font: e.target.value || undefined }); focusGrid(); });  // 셀 글꼴 - 역할 또는 이름(빈 값 = 문서 기본)
    $("#fontChip").onclick = (e) => fontMenu(e.currentTarget);
    $("#sizeSel").addEventListener("change", (e) => { const n = +e.target.value; applyStyle({ size: n === defSize() ? undefined : n }); focusGrid(); });
    $("#styleSel").addEventListener("change", (e) => { applyStyle({ s: e.target.value || undefined }); focusGrid(); });
    $("#themeChip").onclick = (e) => themeMenu(e.currentTarget);
    $$("#tools [data-nf]").forEach((b) => b.addEventListener("click", () => { numFmt(b.dataset.nf); focusGrid(); }));
    $("#fmtSel").addEventListener("change", async (e) => {
      let f = e.target.value;
      if (f === "__custom") { const d0 = S.deck; f = await ask("엑셀 표시 형식 - 예: #,##0\"원\" · 0.00% · yyyy.mm.dd", cellObj(sheet(), key(S.cur.r, S.cur.c)).fmt || "", { title: "표시 형식" }); if (f == null || !sameDoc(d0)) { renderToolState(); return; } f = f.trim(); }
      applyStyle({ fmt: f || undefined }); focusGrid();
    });
    // 탭
    $("#calcNeed").addEventListener("click", () => { calcNow("all"); focusGrid(); });  // 상태 줄 '계산' - 수동 계산에서 남은 계산(엑셀 상태 표시줄 Calculate)
    // 편집 중에 탭을 누르면 mousedown 에서 바로 확정 + 전환 - 전에는 편집기 blur → endEdit → renderTabs 가 누른 단추를 새로 만들어 click 이 사라졌다(한 번 더 눌러야 넘어감)
    let tabDownAt = -1e9;
    $("#tabs").addEventListener("mousedown", (e) => { const b = e.target.closest("[data-ti]"); if (!b || e.button !== 0 || !S.edit) return; e.preventDefault(); tabDownAt = performance.now(); const i = +b.dataset.ti; endEdit(true); switchTab(i); focusGrid(); });
    $("#tabs").addEventListener("click", (e) => { if (e.target.closest("[data-addtab]")) { addTabMenu(e.target.closest("[data-addtab]")); return; } const b = e.target.closest("[data-ti]"); if (b && performance.now() - tabDownAt > 600) switchTab(+b.dataset.ti); });
    $("#tabs").addEventListener("dblclick", (e) => { const b = e.target.closest("[data-ti]"); if (b) renameTab(+b.dataset.ti); });
    $("#tabs").addEventListener("contextmenu", (e) => { const b = e.target.closest("[data-ti]"); if (b) tabMenu(e, +b.dataset.ti); });
    // 머리줄
    $("#undoBtn").onclick = () => { undo(); focusGrid(); }; $("#redoBtn").onclick = () => { redo(); focusGrid(); };
    // 머리줄 = 슬라이드와 같은 구성: [내보내기 ▾](메뉴) [⋯ 더보기] [▤]
    $("#exportBtn").onclick = (e) => openMenu(e.currentTarget, [{ icon: "📊", label: "엑셀 내보내기 (.xlsx)", act: () => exportXlsx() },
      { icon: "🧾", label: "CSV 내보내기 - 지금 탭", sub: [{ label: "보이는 값 (.csv)", act: () => exportCsv("shown") }, { label: "원 값 (.csv)", act: () => exportCsv("raw") }, { label: "보이는 값 - 세미콜론 (.csv)", act: () => exportCsv("shown", "semicolon") }, { label: "보이는 값 - 탭 (.tsv)", act: () => exportCsv("shown", "tab") }, "-", { label: "보이는 값 - CP949 (한국어 ANSI .csv)", act: () => exportCsv("shown", "comma", "cp949") }] },
      "-", { icon: "📥", label: "가져오기", sub: [{ label: "CSV · TSV 파일을 새 탭으로…", act: importCsv }] }], { right: true });  // 내보내기 › CSV · 가져오기 › CSV(서버 sheet_csv.py)
    $("#moreBtn").onclick = (e) => { const b = e.currentTarget, vba = $("#vbaBtn"); openMenu(b, [
      ...(window.NexaCmd ? [{ label: "기능 찾기…", key: "Alt+Q", act: () => NexaCmd.open(b) }, "-"] : []),  // 기능 찾기(공용 nexa-cmd.js - 세 화면 같은 자리: ⋯ 맨 위)
      { h: "문서" },
      { label: "시트 테마…", act: () => themeMenu(b) },
      { label: "글꼴 세트…", act: () => fontMenu(b) },
      ...(CMT ? [CMT.menuItem()] : []),  // 새 댓글(공용 - 슬라이드 · 페이지 더보기 메뉴와 같은 항목)
      ...(vba && !vba.hidden ? [{ label: "VBA 코드 보기·고치기", act: () => vba.click() }] : []), "-",
      ...(window.NexaPrefs ? [{ label: "옵션…", act: () => NexaPrefs.open() }] : []),  // 옵션 창(공용 nexa-prefs.js - 세 화면 같은 자리: 화면 배치 초기화 바로 위)
      { label: "편집기 화면 배치 초기화", act: resetSheetLayout },  // 키를 지워 기본값으로(빈 값은 기본이 아니라 그 값으로 읽힌다)
    ], { right: true }); };
    bindDeckTabs();
    // '← 편집기' 링크는 뺐다(0.25.130 - 머리줄 배치를 세 화면 같게) - 다른 문서로 가는 길은 덱 탭 줄 · ☰ 덱 목록 · 앱 메뉴(세 화면 같다)
    const toggleSide = () => { const off = document.body.classList.toggle("noside"); LS.set("sheetNoSide", off ? "1" : ""); };  // 슬라이드(#rightBtn · Ctrl+\)와 같은 단추·같은 단축키
    $("#sideBtn").onclick = toggleSide;
    shellKeys({ save: () => save(), undo: () => { undo(); focusGrid(); }, redo: () => { redo(); focusGrid(); }, busy: () => !!S.edit });  // 격자 밖(패널 · 창 · 칸 편집 중)에서도 Ctrl+S 가 저장
    // 기능 찾기 · 넣기 패널(공용 nexa-cmd.js) - 창은 이 화면의 메뉴 · 실행 뒤 초점이 없으면 격자로(메뉴 항목과 같다) · 최근 쓴 것 = nexa-cmd-recent-sheet
    if (!PREVIEW) { NexaCmd.app("sheet", { openMenu, closeMenu, refocus: () => { if (!S.edit) focusGrid(); } }); NexaCmd.add(sheetCommands); }
    if (window.NexaKeys) NexaKeys.set([NexaKeys.ROW.cmd, ["넣기", "도구 줄 ＋ 넣기 ▾ - 도형(사각형 · 타원 · 선 · 화살표) · 글 상자 · 그림 · 차트 · 링크 · 메모 · 댓글(검색 칸에 글자를 치면 바로 걸러짐 · <kbd>Enter</kbd> = 첫 항목)"], NexaKeys.ROW.save, ["붙여넣기", "<kbd>Ctrl</kbd>+<kbd>V</kbd> 그대로(개체 · 표) · <kbd>Ctrl</kbd>+<kbd>Shift</kbd>+<kbd>V</kbd> 글로 · <kbd>Ctrl</kbd>+<kbd>Alt</kbd>+<kbd>V</kbd> 골라 붙여넣기(개체 · 표 / 그림 / 글)"], ["찾기/바꾸기", "<kbd>Ctrl</kbd>+<kbd>F</kbd> 찾기 · <kbd>Ctrl</kbd>+<kbd>H</kbd> 바꾸기 · <kbd>Enter</kbd> 다음 · Aa/ab/.* 토글 · <kbd>Esc</kbd> 닫기"], ["글자 서식", "<kbd>Ctrl</kbd>+<kbd>B</kbd> 굵게 · <kbd>Ctrl</kbd>+<kbd>I</kbd> 기울임 · <kbd>Ctrl</kbd>+<kbd>U</kbd> 밑줄 · <kbd>Ctrl</kbd>+<kbd>5</kbd> 취소선 · <kbd>Ctrl</kbd>+<kbd>1</kbd> 셀 서식 · <kbd>Ctrl</kbd>+<kbd>K</kbd> 링크"], ["고르기", "<kbd>Ctrl</kbd>+<kbd>A</kbd> 전체 · <kbd>Ctrl</kbd>+<kbd>Space</kbd> 열 전체 · <kbd>Ctrl</kbd>+<kbd>Home</kbd> 첫 칸 · <kbd>Ctrl</kbd>+<kbd>End</kbd> 마지막 칸"], ["채우기", "<kbd>Ctrl</kbd>+<kbd>D</kbd> 아래로 · <kbd>Ctrl</kbd>+<kbd>R</kbd> 오른쪽으로 · 편집 중 <kbd>Ctrl</kbd>+<kbd>Enter</kbd> 고른 범위에 채우기 · <kbd>Ctrl</kbd>+<kbd>;</kbd> 오늘 날짜 · <kbd>Ctrl</kbd>+<kbd>E</kbd> 빠른 채우기 · 채운 뒤 <kbd>Alt</kbd>+<kbd>Shift</kbd>+<kbd>F10</kbd> 자동 채우기 옵션"], ["행 · 열", "<kbd>Ctrl</kbd>+<kbd>+</kbd> 삽입 · <kbd>Ctrl</kbd>+<kbd>-</kbd> 삭제 - 행·열 전체를 골랐으면 바로, 아니면 셀 삽입/삭제 창(↑↓ 로 고르고 Enter) · <kbd>Ctrl</kbd>+<kbd>9</kbd> 행 숨기기 · <kbd>Ctrl</kbd>+<kbd>0</kbd> 열 숨기기"], ["그림 · 도형", "고른 뒤 <kbd>Ctrl</kbd>+<kbd>D</kbd> 복제 · <kbd>Ctrl</kbd>+<kbd>C</kbd>/<kbd>X</kbd>/<kbd>V</kbd> 복사 · 잘라내기 · 붙여넣기 · <kbd>Ctrl</kbd>+<kbd>A</kbd> 모두 고르기 · <kbd>Ctrl</kbd>+<kbd>]</kbd> 앞으로 · <kbd>Ctrl</kbd>+<kbd>[</kbd> 뒤로(<kbd>Alt</kbd> 를 더하면 맨 앞/맨 뒤) · <kbd>Delete</kbd> 지우기 · <kbd>Esc</kbd> 선택 풀기 · 도형을 두 번 누르면 그 자리에서 글 고치기(<kbd>Enter</kbd> 줄바꿈 · <kbd>Ctrl</kbd>+<kbd>Enter</kbd> 또는 밖을 누르기 = 넣기 · <kbd>Esc</kbd> 도 넣기)"], ["시트 탭", "<kbd>Ctrl</kbd>+<kbd>PageDown</kbd> 다음 · <kbd>Ctrl</kbd>+<kbd>PageUp</kbd> 이전"], ["수식 입력줄", "<kbd>Ctrl</kbd>+<kbd>Shift</kbd>+<kbd>U</kbd> 펼치기/접기 · 입력줄에서 <kbd>Alt</kbd>+<kbd>Enter</kbd> 줄바꿈 · <kbd>Enter</kbd> 넣기 · <kbd>Esc</kbd> 취소"], ["수식 편집", "<kbd>F4</kbd> 참조 절대/상대 바꾸기(A1 → $A$1 → A$1 → $A1 → A1 · 고른 글이면 걸친 참조 모두) · 칸을 누르면 참조 넣기(참조 뒤에서 누르면 바꾸기) · 색 상자의 변을 끌면 옮기기 · 모서리 = 크기"], ["계산", "<kbd>F9</kbd> 지금 계산 · <kbd>Shift</kbd>+<kbd>F9</kbd> 시트 계산 · <kbd>Ctrl</kbd>+<kbd>Alt</kbd>+<kbd>F9</kbd> 전체 다시 계산 · 수식 편집 중 <kbd>F9</kbd> 고른 조각을 값으로"], ["확대", "<kbd>Ctrl</kbd>+휠"], NexaKeys.ROW.req, NexaKeys.ROW.cmt, ["패널", "<kbd>Ctrl</kbd>+<kbd>\\</kbd> 오른쪽 패널"], NexaKeys.ROW.help], { typing: () => true });  // F1 = 단축키 도움말(공용 - 격자는 늘 글을 치는 자리라 ? 는 글자)
    document.addEventListener("keydown", (e) => { if ((e.ctrlKey || e.metaKey) && !e.altKey && e.key === "\\") { e.preventDefault(); toggleSide(); } });
    $("#bnTheirs").onclick = async () => { const mine = deckJson(); S.dirty = false; S.conflict = false; if (S.edit) endEdit(false); await reloadExternal("밖의 버전을 불러왔습니다(내 편집은 Ctrl+Z 로 복구)"); HIST.revive(mine); };  // Ctrl+Z 한 번 = 버린 내 문서(세 편집기 같다)
    $("#bnMine").onclick = async () => { S.conflict = false; if (S.edit) endEdit(true); await save(true); };
    // 요청 패널
    // 예시 칩 - 누르면 요청 칸에 문장을 넣는다(보내지는 않는다 - 고쳐 쓰고 Enter). 칸에 글이 있으면 다음 줄에 덧붙인다
    const CHIPS = ["합계 행 추가", "이 열은 % 형식으로", "빈칸은 0 으로", "머리글 굵게·채우기", "상위 3개 강조", "오류 칸 원인 설명"];
    $("#reqChips").innerHTML = CHIPS.map((t) => `<button type="button" data-chip="${esc(t)}">${esc(t)}</button>`).join("");
    $("#reqChips").addEventListener("click", (e) => {
      const b = e.target.closest("[data-chip]"); if (!b) return;
      const ta = $("#reqText"), cur = ta.value.trimEnd(), k = key(S.cur.r, S.cur.c), v = S.deck ? effCell(sheet().cells[k]).v : null;
      const line = b.dataset.chip === "오류 칸 원인 설명" && isErrStr(v) ? `${k} 의 ${v} 원인을 설명하고 고쳐 주세요` : b.dataset.chip;  // 지금 칸이 오류면 그 칸·오류로
      ta.value = cur ? `${cur}\n${line}` : line; ta.dispatchEvent(new Event("input")); ta.focus(); ta.setSelectionRange(ta.value.length, ta.value.length);
    });
    // Enter = 보내기, Shift+Enter = 줄바꿈(편집기 요청 칸과 같다 - 한글 조합 중 Enter 는 조합 확정만)
    $("#reqWhole").addEventListener("change", renderReqTarget);
    // 옆 패널 폭 = 공용 크기 띠(슬라이드 · 페이지와 같은 컴포넌트 - 끌기 · 두 번 누름 · 키 · 기억 · 가운데 최소). 시트에는 왼쪽 미리보기가 없다.
    // 격자 · 도구줄 넘침(⋯ - ResizeObserver) · 틀 고정 그림 층은 CSS 배치를 따라온다 - 놓을 때 틀 고정을 풀지만 다시 본다
    NexaSide.resizer({ handle: $("#sideSplit"), panel: $("#side"), cssVar: "--sideW", key: "nexa-sheetSideW", onResize: (w, a) => { if (!a.live) fzRecheck(); } });
    $("#vbaClose").addEventListener("click", async () => { const cur = VB.draft && VB.draft[VB.sel]; if (cur && cur.code !== $("#vbaCode").value) cur.code = $("#vbaCode").value; if (VB.draft && JSON.stringify(VB.draft) !== JSON.stringify(VB.mods) && !(await sure("적용하지 않은 코드 변경이 있습니다. 버리고 닫을까요?", { title: "VBA", ok: "버리고 닫기", danger: true }))) return; $("#vbaDlg").classList.remove("show"); focusGrid(); });
    $("#vbaApply").addEventListener("click", vbaApply);
    $("#vbaRevert").addEventListener("click", () => { VB.draft = VB.mods.map((m) => ({ ...m })); $("#vbaCode").dataset.i = ""; vbaRender(); });
    $("#vbaMods").addEventListener("click", (e) => { const b = e.target.closest("[data-vm]"); if (!b) return; const cur = VB.draft[VB.sel]; if (cur) cur.code = $("#vbaCode").value; VB.sel = +b.dataset.vm; vbaRender(); });
    $("#vbaCode").addEventListener("keydown", (e) => {
      e.stopPropagation();  // 격자 단축키가 먹지 않게
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "s") { e.preventDefault(); vbaApply(); return; }
      if (e.key === "Tab") { e.preventDefault(); const t = e.target, a = t.selectionStart; t.setRangeText("    ", a, t.selectionEnd, "end"); }
      if (e.key === "Escape") $("#vbaClose").click();
    });
    $("#vbaCode").addEventListener("input", () => { clearTimeout(VB.t); VB.t = setTimeout(() => { const cur = VB.draft[VB.sel]; if (cur) { cur.code = $("#vbaCode").value; vbaRender(); } }, 500); });
    $("#vbaMsgs").addEventListener("click", (e) => { const d = e.target.closest("[data-ln]"); if (!d) return; const ta = $("#vbaCode"), ln = +d.dataset.ln, lines = ta.value.split("\n"); const at = lines.slice(0, ln - 1).join("\n").length + (ln > 1 ? 1 : 0); ta.focus(); ta.setSelectionRange(at, at + (lines[ln - 1] || "").length); });
    $("#vbaAdd").addEventListener("click", async () => { const cur = VB.draft[VB.sel]; if (cur) cur.code = $("#vbaCode").value; let n = 1; while (VB.draft.some((m) => m.name.toLowerCase() === "module" + n)) n++; const nm = ((await ask("새 모듈 이름(함수 이름과 같으면 칸에서 못 부른다)", "Module" + n, { title: "새 모듈", ok: "만들기" })) || "").trim(); if (!nm) return; if (!/^[\p{L}][\p{L}\p{N}_]{0,30}$/u.test(nm) || VB.draft.some((m) => m.name.toLowerCase() === nm.toLowerCase())) return toast("쓸 수 없는 이름입니다(글자로 시작, 31자 안, 겹치지 않게)"); VB.draft.push({ name: nm, kind: "std", code: "Option Explicit\r\n\r\nFunction 새함수(x)\r\n    새함수 = x\r\nEnd Function\r\n" }); VB.sel = VB.draft.length - 1; vbaRender(); });
    $("#vbaDel").addEventListener("click", async () => { const m = VB.draft[VB.sel]; if (!m || m.kind !== "std" || !(await sure(`모듈 ${m.name} 를 지울까요? (적용해야 반영)`, { title: "모듈 삭제", ok: "지우기", danger: true })) || VB.draft[VB.sel] !== m) return; VB.draft.splice(VB.sel, 1); VB.sel = Math.max(0, VB.sel - 1); $("#vbaCode").dataset.i = ""; vbaRender(); });
    ENG = engineNotice({ dirty: () => !!S.dirty || !!S.edit, save: async () => { if (S.edit) endEdit(true); if (S.dirty) { stopSave(); await save(); } } });
    $("#vbaBtn").addEventListener("click", vbaOpen);
    $("#zoomOut").onclick = () => setZoom(NexaZoom.step(Z, -1)); $("#zoomIn").onclick = () => setZoom(NexaZoom.step(Z, 1));  // 한 걸음 = 1.15배(세 편집기 같은 기준 - 전에는 10%p 씩)
    $("#zoomPct").onclick = (e) => zoomMenu(e.currentTarget);  // 배율 고르기(엑셀 확대/축소 창의 항목 - 선택 영역에 맞춤 · 사용자 지정) · 지금 탭에
    NexaZoom.bind({ host: W, get: () => Z, set: (z, a) => setZoom(z, a ? [a.x, a.y] : undefined), keys: false });  // Ctrl+휠(공용). 키는 받지 않는다 - 시트의 Ctrl+− · Ctrl++ 는 행·열 지우기·넣기(엑셀과 같다)
    window.addEventListener("beforeunload", (e) => { if (S.dirty) { save(); e.preventDefault(); e.returnValue = ""; } });
    // 여기까지 입력 리스너를 다 단 뒤에 기다린다(PG-117 · PG-114) - 문서(loadDeck)를 그린 뒤 요청 목록 · 판을 기다리는 동안에는 리스너가 없어,
    //   서버가 느리면 문서는 보이는데 친 글자 · Enter 가 편집을 시작하지 않았다. 문서를 읽은 뒤에는 이 아래까지 기다림 없이 리스너를 단다
    scrollIntoView(S.cur.r, S.cur.c); focusGrid();
    if (!PREVIEW) await loadReqs();
    if (!PREVIEW) { const v = await api("GET", `/api/version/${encodeURIComponent(S.id)}`); if (v.ok && v.data.session) renderSession(v.data.session, v.data.activity); }
    if (!PREVIEW) FOLLOW.start(2000);
    // 실시간 연결(동시 편집 2단계) - 바뀌면 바로 applyVersion · 함께 보는 사람은 격자 테두리와 머리줄 칩. 내 위치는 1초마다 보고 바뀐 때만 보낸다
    if (window.NexaLive && !PREVIEW) { LIVE = NexaLive.create({ api, base: BASE, deckId: () => S.id, tab: TAB, onVersion: (v) => applyVersion(v), onPresence: () => renderMarks(), chip: "#sessChip" }); setInterval(livePresence, 1000); }
    document.body.dataset.ready = "1";  // 준비 끝 표지(세 편집기 · 보기 화면 같은 이름) - 리스너 · 첫 그리기 · 따라 읽기까지. 중간에 끝나거나(문서 없음) 예외면 서지 않는다
  }
  // 시험용(브라우저 콘솔·스모크) - 수식 계산·표시 형식을 따로 불러 볼 수 있게
  window.NexaSheet = { S, TH, VB, ready: () => document.body.dataset.ready === "1", copyHtml, parseHtmlTable, pasteHtml, setZoom, zoom: () => Z, numFmt, bumpFmt, insertLink, formatDialog, drawDelete, autoFitCols, lastCell, noteEdit, insertImages, vbaOpen, vbaApply, macroAsk, exportXlsx, colorGroups, effCell, bdSides, fillVars, comments: () => CMT, reload: reloadExternal, applyVersion, recalc, calcNow, setCalcMode, calcMode: () => (calcManual() ? "manual" : "auto"), calcNeed: () => CALCM.need, parseFormula, display, fmtShow, fmtNumber, parseNumberText, shiftFormula, setInput, parseTsv, fillSeries, fillTarget,
    // 엑셀 기능 모듈(sheetx.js)이 쓰는 안쪽 함수 - 격자·선택·고치기(실행 취소·저장 포함)
    x: { selMix, shiftAxis, G, sheet, key, parseRef, colHidden, rowHidden, rectOf, colIndex, parseRange, splitTab, rangeName, colName, cellObj, putCell, mutate, renderAll, renderSel, selectRange, selectCell, clampRange, eachCell, toggleOn, toast, openMenu,
      endEdit, startEdit, focusGrid, pasteText, scrollIntoView, growSize, growDraws, viewDims, drawNeed, clone, ED, esc,
      // 패널 속성·기록·변경 탭(sheetside.js)
      api, TAB, LS, FMTS, ai: { hl: () => AI.hl, diff: (rid) => AI.diff[rid], load: loadAiDiff, show: showAi, undo: aiUndo }, placeParts, mergeAt, styleOf, defSize, rawText, normSheet, setupVba, place, drawId, drawPick, markDrawings, drawDelete, drawAlign, sheetAlignOpt, drawLock, drawLocked, drawLinkFocus, openDrawLink, drawLinkWhy, assetUrl, inRange, switchTab, save, snapshot, afterChange, setZoomRef: () => Z } };
  // 뒤에 실리는 모듈(sheetx.js · sheetside.js)까지 다 실린 뒤에 시작한다 - 응답이 스크립트보다 먼저 오면 초기화가 중간에 죽었다
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init); else init();
})();
