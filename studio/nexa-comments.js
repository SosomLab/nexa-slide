/* nexa-comments.js - 댓글(스레드) 공용 모듈 - 슬라이드 · 페이지 · 시트가 같은 패널 · 표지 · 명령 · 문구를 쓴다(MS Office 365 의 '댓글'(Comments)과 같은 것).
   이름은 세 화면 모두 '댓글'(영어 Comments) - 이 제품의 '요청 메모'(Claude 요청 · 💬 · requests.json · 요청 탭)와 시트 '메모'(셀 note = Excel 의 메모/노트)와
   섞이지 않게(한국어 Excel 365 도 스레드 = 댓글 · 노트 = 메모). 사람끼리 남기는 글이고 문서 JSON 에 같이 저장된다. 아이콘 = 🗨. 모듈 · 저장 키 이름은 comments.

   저장 형식(세 화면 같음) - 스레드 = { id, author, at, text, resolved?: true, replies?: [{ id, author, at, text }], anchor }
     at = ISO 시각(UTC) · author = 표시 이름 · anchor = 어댑터가 정한 불투명 값(공용 모듈은 해석하지 않는다)
       슬라이드  slide.comments  anchor = { el, x, y }(요소에 단 것 - x,y 는 그 요소가 사라졌을 때 남길 자리) | { x, y }(슬라이드 좌표 px)
       페이지    doc.comments(문서 최상위)  anchor = { cm: 스레드 id, block: 달 때 문단, quote: 달 때 글 앞 40자 } - 범위 = 글 조각의 cm 표지(nexa-text.js cmAdd · cmRemove)
       시트      셀 키 cm = 스레드 하나(Excel 과 같이 칸마다 하나 · anchor 는 저장하지 않고 읽을 때 {sheet, ref}) - sheetcmt.js. 셀 note(엑셀 '메모(노트)')와 별개 · 한 칸에 둘을 함께 두지 않는다

   순수 로직(DOM 없음 - tests/nexa_comments_check.js) = NexaComments.core
     add(list, {author, text, anchor, at?, id?}) → {list, thread} · reply(list, tid, {author, text, at?, id?}) → {list, reply}
     edit(list, tid, rid|null, text) → list · remove(list, tid, rid|null) → list · resolve(list, tid, on) → list
     find(list, tid) · visible(list, showResolved) · sort(list, keyOf(anchor)) · counts(list) → {all, open, resolved}
     canEdit(item, me) = 고치기 권한(자기 글만 - 지우기는 누구나 · MS 와 같다) · clean(list) → 저장해도 되는 꼴(모르는 키 · 빈 글 · 잘못된 항목을 거른다) · ago(at, now) → "방금" · "3분 전" …

   화면 연결 - CMT = NexaComments.mount({ host, adapter, toast, api?, keys?: true })
     host = 옆 패널의 댓글 칸(요소 또는 선택자) · keys = Ctrl+Alt+M 을 이 모듈이 듣는다(기본 켬) · api = 화면의 api(method, path) → {ok, data}(작성자 이름용 /api/config)
     → { refresh(force?), create(anchor?), focus(tid), menuItem(anchor?), me(), setMe(name?), count(), current() = 고른 스레드 id(화면이 그 범위를 진하게 - 페이지), core }
   adapter(화면마다 다른 것만 - 패널 · 표지 · 명령 · 문구 · 아이콘 · 정렬 · 해결 거르기 · 위치 없음 묶음 · 작성자 이름은 공용):
     list()                  지금 범위(슬라이드 = 지금 장)의 스레드 배열 - 고치지 않는다
     save(threads)           저장 위치에 넣는다(빈 배열이면 필드를 지운다). 늘 undo(fn) 안에서 불린다
     undo(fn)                fn 을 실행 취소 한 단계로 묶는다(스냅숏 → fn → 화면 갱신 · 자동 저장)
     anchorFromSelection()   지금 고른 것 → anchor(없으면 null - "댓글을 달 곳을 고르세요" · false = 화면이 이미 처리했다(시트: 댓글이 있는 칸은 그 스레드로 · 메모 칸은 확인 뒤 바꾸기) - 아무것도 하지 않는다)
     anchorRect(anchor)      표지 자리 {x, y}(layer 좌표 - 표지의 왼쪽 아래가 이 점) | null = 앵커 대상이 사라짐 → 패널 맨 아래 '위치 없음' 묶음(지울 수 있다)
     reveal(anchor)          그곳으로 이동 · 선택
     label(anchor)           패널에 보일 '어디' 문구('3번 슬라이드 · 제목' · '쪽 · 문단 앞글' · 'Sheet1!B3')
     -- 고르는 것
     scope()                 범위가 바뀌었는지 볼 열쇠(슬라이드 id 등) · scopeLabel() 패널 머리의 범위 글
     layer()                 표지를 그릴 요소(position 기준 - 없으면 표지 없음) · scale() 화면 배율(표지를 같은 크기로 보이게 1/배율)
     order(anchor)           정렬 열쇠(위→아래, 왼→오른 - 숫자 또는 글. 없으면 단 시각 순)
     showPanel()             옆 패널의 댓글 탭을 연다 · onCount(open) 탭의 숫자 · canComment() 지금 댓글을 달 수 있는가(발표 중 false)
     markState({marks, resolved})  표지를 화면이 직접 그릴 때(시트 = 칸 오른쪽 위 표지 · layer 없음) 패널의 '화면 표지' · '해결된 댓글 보기' 켬/끔을 알린다(갱신마다)
   작성자 이름(공용 - 세 화면 같은 규칙) = /api/config 의 user.id(허브 로그인) → localStorage "nexa-author"(처음 댓글을 달 때 한 번 묻고 저장 · 패널의 이름 단추로 바꾼다) → "사용자" */
(function (root) {
  "use strict";
  const esc = (s) => String(s == null ? "" : s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
  const clone = (o) => JSON.parse(JSON.stringify(o));
  const rid = () => { try { if (root.crypto && root.crypto.getRandomValues) { const a = new Uint32Array(2); root.crypto.getRandomValues(a); return (a[0].toString(16).padStart(8, "0") + a[1].toString(16).padStart(8, "0")).slice(0, 10); } } catch (e) { /* 난수 없음 */ } return Math.random().toString(16).slice(2, 12).padEnd(10, "0"); };
  const nowIso = () => new Date().toISOString();
  const str = (v) => (v == null ? "" : String(v));

  // ---------------------------------------------------------------- 순수 로직
  function cleanAnchor(a) {
    if (!a || typeof a !== "object") return null;
    const o = {};
    for (const [k, v] of Object.entries(a)) {
      if (v == null || v === "") continue;
      o[k] = typeof v === "number" ? Math.round(v * 100) / 100 : v;
    }
    return Object.keys(o).length ? o : null;
  }
  function cleanItem(x, isThread) {
    if (!x || typeof x !== "object") return null;
    const text = str(x.text).replace(/\r\n?/g, "\n");
    if (!text.trim()) return null;
    const o = { id: str(x.id) || "c" + rid(), author: str(x.author) || "사용자", at: str(x.at) || nowIso(), text };
    if (!isThread) return o;
    if (x.resolved) o.resolved = true;
    const reps = Array.isArray(x.replies) ? x.replies.map((r) => cleanItem(r, false)).filter(Boolean) : [];
    if (reps.length) o.replies = reps;
    const an = cleanAnchor(x.anchor);
    if (an) o.anchor = an;
    return o;
  }
  /** 저장해도 되는 꼴 - 모르는 키 · 빈 글 · 잘못된 항목을 거른다(새 배열) */
  function clean(list) { return (Array.isArray(list) ? list : []).map((t) => cleanItem(t, true)).filter(Boolean); }
  const find = (list, tid) => (Array.isArray(list) ? list.find((t) => t && t.id === tid) : null) || null;
  function add(list, o) {
    const t = cleanItem({ id: o.id || "c" + rid(), author: o.author, at: o.at || nowIso(), text: o.text, anchor: o.anchor }, true);
    if (!t) return { list: clean(list), thread: null };
    return { list: [...clean(list), t], thread: t };
  }
  function reply(list, tid, o) {
    const out = clean(list), t = find(out, tid);
    const r = t ? cleanItem({ id: o.id || "r" + rid(), author: o.author, at: o.at || nowIso(), text: o.text }, false) : null;
    if (!r) return { list: out, reply: null };
    t.replies = [...(t.replies || []), r];
    return { list: out, reply: r };
  }
  /** 글 고치기 - rid 가 없으면 스레드 첫 글 */
  function edit(list, tid, rid2, text) {
    const out = clean(list), t = find(out, tid); if (!t || !str(text).trim()) return out;
    const it = rid2 ? (t.replies || []).find((r) => r.id === rid2) : t;
    if (it) { it.text = str(text).replace(/\r\n?/g, "\n"); it.edited = undefined; }
    return clean(out);
  }
  /** 지우기 - rid 가 없으면 스레드 통째 */
  function remove(list, tid, rid2) {
    const out = clean(list);
    if (!rid2) return out.filter((t) => t.id !== tid);
    const t = find(out, tid); if (!t) return out;
    t.replies = (t.replies || []).filter((r) => r.id !== rid2);
    if (!t.replies.length) delete t.replies;
    return out;
  }
  function resolve(list, tid, on) {
    const out = clean(list), t = find(out, tid); if (!t) return out;
    if (on) t.resolved = true; else delete t.resolved;
    return out;
  }
  const visible = (list, showResolved) => (Array.isArray(list) ? list : []).filter((t) => t && (showResolved || !t.resolved));
  /** 자리 순(keyOf(anchor) - 숫자나 글) · 같으면 단 시각 순 · 자리 열쇠가 없으면 단 시각 순 */
  function sort(list, keyOf) {
    const k = (t) => { const v = keyOf && t.anchor ? keyOf(t.anchor) : null; return v == null ? null : v; };
    return (Array.isArray(list) ? list : []).map((t, i) => ({ t, i, k: k(t) })).sort((a, b) => {
      if (a.k != null && b.k != null && a.k !== b.k) return typeof a.k === "number" && typeof b.k === "number" ? a.k - b.k : String(a.k).localeCompare(String(b.k));
      if (a.k == null && b.k != null) return 1;
      if (b.k == null && a.k != null) return -1;
      return str(a.t.at).localeCompare(str(b.t.at)) || a.i - b.i;
    }).map((x) => x.t);
  }
  function counts(list) { const l = Array.isArray(list) ? list : []; const r = l.filter((t) => t && t.resolved).length; return { all: l.length, open: l.length - r, resolved: r }; }
  const canEdit = (item, me) => !!item && !!me && str(item.author) === str(me);
  function ago(at, now) {
    const t = Date.parse(at || ""); if (!t) return "";
    const d = ((now == null ? Date.now() : now) - t) / 1000;
    if (d < 60) return "방금";
    if (d < 3600) return `${Math.floor(d / 60)}분 전`;
    if (d < 86400) return `${Math.floor(d / 3600)}시간 전`;
    if (d < 86400 * 7) return `${Math.floor(d / 86400)}일 전`;
    const x = new Date(t), y = new Date(now == null ? Date.now() : now);
    return x.getFullYear() === y.getFullYear() ? `${x.getMonth() + 1}/${x.getDate()}` : `${x.getFullYear()}/${x.getMonth() + 1}/${x.getDate()}`;
  }
  const core = { add, reply, edit, remove, resolve, find, visible, sort, counts, canEdit, clean, ago };

  // ---------------------------------------------------------------- 화면(패널 · 표지 · 명령)
  const ICON = "🗨";
  const LSK = { me: "nexa-author", resolved: "nexa-cmtResolved", marks: "nexa-cmtMarks" };
  const lsGet = (k, d) => { try { const v = root.localStorage.getItem(k); return v == null ? d : v; } catch (e) { return d; } };
  const lsSet = (k, v) => { try { if (v == null || v === "") root.localStorage.removeItem(k); else root.localStorage.setItem(k, v); } catch (e) { /* 저장소 없음 */ } };
  const T = (s) => (root.I18N && root.I18N.t ? root.I18N.t(s) : s);

  function mount(o) {
    const doc = root.document, A = o.adapter || {};
    const hostEl = () => (typeof o.host === "string" ? doc.querySelector(o.host) : o.host);
    const toast = o.toast || (() => {});
    const call = (fn, ...a) => (typeof A[fn] === "function" ? A[fn](...a) : undefined);
    const st = { scope: undefined, resolved: lsGet(LSK.resolved, "") === "1", marks: lsGet(LSK.marks, "1") !== "0", draft: null, editing: null, replies: {}, focus: null, sig: "", busy: false };

    // 작성자 이름 - 허브 로그인(/api/config 의 user.id) → localStorage "nexa-author" → "사용자"(세 화면 같은 규칙 · 화면 어댑터는 관여하지 않는다)
    let hubUser = "";
    const DEF = "사용자";
    if (o.api) Promise.resolve().then(() => o.api("GET", "/api/config")).then((r) => { const u = r && r.ok && r.data && r.data.user; if (u && u.id) { hubUser = str(u.id); refresh(true); } }).catch(() => {});
    const me = () => hubUser || lsGet(LSK.me, "") || "";
    const ask = (q, d) => (root.NexaDialog && root.NexaDialog.prompt ? root.NexaDialog.prompt(q, d, { title: "댓글", ok: "확인" }) : Promise.resolve(root.prompt ? root.prompt(q, d) : d));
    /** 글을 달 때의 이름 - 정한 이름이 없으면 처음 한 번 묻고 저장(취소하면 이번만 "사용자") */
    async function ensureMe() {
      const m = me(); if (m) return m;
      const v = await ask("댓글에 보일 이름 - 처음 한 번만 묻습니다(댓글 패널의 이름 단추로 바꿀 수 있습니다)", DEF);
      if (v == null) return DEF;
      const n = str(v).trim().slice(0, 60) || DEF;
      lsSet(LSK.me, n);
      return n;
    }
    async function setMe(name) {
      if (hubUser) { toast(`허브 로그인 이름(${hubUser})으로 답니다`); return me(); }
      let n = name;
      if (n == null) { n = await ask("댓글에 보일 이름", me() || DEF); if (n == null) return me(); }
      lsSet(LSK.me, str(n).trim().slice(0, 60));
      refresh(true);
      return me();
    }
    const list = () => clean(call("list") || []);
    const canComment = () => (typeof A.canComment === "function" ? !!A.canComment() : true);
    /** 한 단계 실행 취소로 묶어 저장 */
    function commit(next) {
      const run = () => call("save", clean(next));
      if (typeof A.undo === "function") A.undo(run); else run();
      refresh(true);
    }
    function labelOf(an) { const l = an ? call("label", an) : ""; return l ? str(l) : ""; }

    // ---- 명령
    function create(anchor) {
      if (!canComment()) return false;
      const an = anchor || call("anchorFromSelection");
      if (an === false) return false;  // 화면이 처리했다(있는 스레드로 옮김 · 확인 창)
      if (!an) { toast("댓글을 달 곳을 고르세요"); return false; }
      st.draft = { anchor: an, text: (st.draft && st.draft.text) || "" };
      call("showPanel");
      refresh(true);
      focusField("new");
      return true;
    }
    async function post() {
      const d = st.draft; if (!d || !str(d.text).trim()) { focusField("new"); return; }
      const who = await ensureMe(); if (!who) return;
      const r = add(list(), { author: who, text: d.text.trim(), anchor: d.anchor });
      st.draft = null;
      if (r.thread) { st.focus = r.thread.id; commit(r.list); }
    }
    async function postReply(tid) {
      const txt = str(st.replies[tid]).trim(); if (!txt) { focusField("r:" + tid); return; }
      const who = await ensureMe(); if (!who) return;
      const r = reply(list(), tid, { author: who, text: txt });
      delete st.replies[tid];
      if (r.reply) { st.focus = tid; commit(r.list); }
    }
    function saveEdit() {
      const e = st.editing; if (!e) return;
      st.editing = null;
      if (!str(e.text).trim()) { refresh(true); return; }
      commit(edit(list(), e.tid, e.rid, e.text.trim()));
    }
    async function del(tid, rid2) {
      const t = find(list(), tid); if (!t) return;
      const it = rid2 ? (t.replies || []).find((r) => r.id === rid2) : t;
      if (!it) return;
      const q = rid2 ? "이 답글을 지울까요?" : (t.replies && t.replies.length ? `이 댓글과 답글 ${t.replies.length}개를 지울까요?` : "이 댓글을 지울까요?");
      const ok = root.NexaDialog && root.NexaDialog.confirm ? await root.NexaDialog.confirm(q, { ok: "지우기", danger: true, title: "댓글" }) : root.confirm(q);
      if (!ok) return;
      commit(remove(list(), tid, rid2));
    }
    function focus(tid) {
      if (!find(list(), tid)) return;
      st.focus = tid;
      call("showPanel");
      if (find(list(), tid).resolved && !st.resolved) { st.resolved = true; lsSet(LSK.resolved, "1"); }
      refresh(true);
      const h = hostEl(); const card = h && h.querySelector(`.nx-cmt-card[data-t="${cssEsc(tid)}"]`);
      if (card && card.scrollIntoView) card.scrollIntoView({ block: "nearest" });
    }
    const cssEsc = (s) => (root.CSS && root.CSS.escape ? root.CSS.escape(s) : String(s).replace(/["\\]/g, "\\$&"));
    function menuItem(anchor) { return { label: "새 댓글", icon: ICON, key: "Ctrl+Alt+M", disabled: !canComment(), act: () => create(anchor) }; }

    // ---- 패널
    function itemHtml(t, it, isReply, m) {
      const ed = st.editing && st.editing.tid === t.id && (st.editing.rid || null) === (isReply ? it.id : null);
      const mine = canEdit(it, m);
      const acts = ed ? "" : `<span class="nx-cmt-acts">${mine ? `<button class="nx-cmt-a" data-c="edit" title="내 글 고치기">고치기</button>` : ""}<button class="nx-cmt-a" data-c="del" title="${isReply ? "이 답글 지우기" : "이 댓글과 답글 지우기"}">삭제</button></span>`;  // 고치기는 자기 글만 · 지우기는 누구나(MS 와 같다)
      const body = ed ? `<textarea class="nx-cmt-ta" data-d="e" rows="2">${esc(st.editing.text)}</textarea><div class="nx-cmt-row"><span class="nx-cmt-sp"></span><button class="chip sm" data-c="ecancel">취소</button><button class="chip sm primary" data-c="esave">저장</button></div>`
        : `<div class="nx-cmt-text">${esc(it.text)}</div>`;
      return `<div class="nx-cmt-item${isReply ? " reply" : ""}" data-r="${isReply ? esc(it.id) : ""}"><div class="nx-cmt-meta"><b class="nx-cmt-who">${esc(it.author)}</b><span class="nx-cmt-ago" title="${esc(it.at)}">${esc(ago(it.at))}</span><span class="nx-cmt-sp"></span>${acts}</div>${body}</div>`;
    }
    /** 앵커 대상이 사라졌는가(adapter.anchorRect 가 null) - 패널 맨 아래 '위치 없음' 묶음으로 */
    const lost = (t) => !t.anchor || call("anchorRect", t.anchor) == null;
    function cardHtml(t, m, gone) {
      const where = gone ? "위치 없음" : labelOf(t.anchor), reps = t.replies || [];
      return `<div class="nx-cmt-card${t.resolved ? " done" : ""}${st.focus === t.id ? " on" : ""}" data-t="${esc(t.id)}">`
        + `<div class="nx-cmt-where"><button class="nx-cmt-go" data-c="go" title="${gone ? "달린 곳이 사라졌습니다 - 필요 없으면 지우세요" : "그곳으로"}"${gone ? " disabled" : ""}>${ICON} <span>${esc(where || "댓글")}</span></button>${t.resolved ? `<span class="nx-cmt-badge">해결됨</span>` : ""}<span class="nx-cmt-sp"></span>`
        + `<button class="nx-cmt-a" data-c="${t.resolved ? "reopen" : "resolve"}" title="${t.resolved ? "다시 열어 목록에 보이게" : "해결 - 목록에서 숨긴다(해결된 댓글 보기로 다시 본다)"}">${t.resolved ? "다시 열기" : "✓ 해결"}</button></div>`
        + itemHtml(t, t, false, m) + reps.map((r) => itemHtml(t, r, true, m)).join("")
        + (t.resolved ? "" : `<div class="nx-cmt-reply"><textarea class="nx-cmt-ta" data-d="r:${esc(t.id)}" rows="1" placeholder="답글 (Ctrl+Enter = 달기)">${esc(st.replies[t.id] || "")}</textarea><button class="chip sm" data-c="reply">답글</button></div>`)
        + `</div>`;
    }
    function render() {
      const h = hostEl(); if (!h) return;
      const act = doc.activeElement, fk = act && h.contains(act) && act.dataset ? act.dataset.d : null, sel = fk && act.selectionStart != null ? [act.selectionStart, act.selectionEnd] : null;
      const all = list(), m = me(), c = counts(all);
      const vis = visible(all, st.resolved), gone = vis.filter(lost), shown = sort(vis.filter((t) => !gone.includes(t)), A.order ? (a) => A.order(a) : null);
      const draft = st.draft ? `<div class="nx-cmt-card new"><div class="nx-cmt-where"><span>${ICON} <span>${esc(labelOf(st.draft.anchor) || "새 댓글")}</span></span></div>`
        + `<textarea class="nx-cmt-ta" data-d="new" rows="3" placeholder="댓글 (Ctrl+Enter = 달기 · Esc = 취소)">${esc(st.draft.text)}</textarea>`
        + `<div class="nx-cmt-row"><span class="nx-cmt-sp"></span><button class="chip sm" data-c="cancel">취소</button><button class="chip sm primary" data-c="post">댓글 달기</button></div></div>` : "";
      const scopeL = str(call("scopeLabel"));
      h.innerHTML = `<div class="nx-cmt">`
        + `<div class="nx-cmt-head"><b>${ICON} <span>댓글</span></b>${scopeL ? `<span class="hint">${esc(scopeL)}</span>` : ""}<span class="nx-cmt-sp"></span><button class="chip sm primary" data-c="new" title="고른 요소나 자리에 댓글 (Ctrl+Alt+M)"${canComment() ? "" : " disabled"}>＋ 새 댓글</button></div>`
        + `<div class="nx-cmt-bar"><label title="해결한 댓글도 목록 · 화면에 보인다"><input type="checkbox" data-c="showres"${st.resolved ? " checked" : ""}> 해결된 댓글 보기${c.resolved ? ` <span class="nx-cmt-n">${c.resolved}</span>` : ""}</label>`
        + `<label title="댓글이 달린 곳에 말풍선 표지를 보인다(발표 · 인쇄 · 내보내기에는 나오지 않는다)"><input type="checkbox" data-c="marks"${st.marks ? " checked" : ""}> 화면 표지</label><span class="nx-cmt-sp"></span>`
        + `<button class="nx-cmt-a nx-cmt-me" data-c="me" title="댓글에 보일 내 이름 바꾸기">${esc(m || "이름 정하기")}</button></div>`
        + draft
        + (shown.length || gone.length ? shown.map((t) => cardHtml(t, m, false)).join("") : (st.draft ? "" : `<div class="nx-cmt-empty hint">${c.all ? "해결되지 않은 댓글이 없습니다" : "댓글이 없습니다"}<br>고른 곳에 ＋ 새 댓글 (Ctrl+Alt+M · 오른쪽 클릭 메뉴)</div>`))
        + (gone.length ? `<div class="nx-cmt-lost"><div class="nx-cmt-lost-h hint" title="달린 요소 · 글 · 셀이 지워져 자리를 알 수 없는 댓글 - 읽고 지울 수 있다">위치 없음 <span class="nx-cmt-n">${gone.length}</span></div>${gone.map((t) => cardHtml(t, m, true)).join("")}</div>` : "")
        + `</div>`;
      if (fk) {
        const f = h.querySelector(`[data-d="${cssEsc(fk)}"]`);
        if (f) { f.focus(); if (sel && f.setSelectionRange) try { f.setSelectionRange(sel[0], sel[1]); } catch (e) { /* 범위 밖 */ } }
      }
    }
    function focusField(k) {
      const h = hostEl(); const f = h && h.querySelector(`[data-d="${cssEsc(k)}"]`);
      if (f) { f.focus(); const n = f.value.length; if (f.setSelectionRange) f.setSelectionRange(n, n); }
    }

    // ---- 표지(화면 위 말풍선)
    let boundLayer = null;
    function drawMarks() {
      call("markState", { marks: st.marks, resolved: st.resolved });
      const L = call("layer");
      if (boundLayer && boundLayer !== L) boundLayer.innerHTML = "";
      if (!L) return;
      if (L !== boundLayer) bindLayer(L);
      if (!st.marks) { L.innerHTML = ""; return; }
      const sc = +call("scale") || 1, k = 1 / sc, groups = new Map();
      for (const t of visible(list(), st.resolved)) {
        const p = t.anchor ? call("anchorRect", t.anchor) : null;
        if (!p || !isFinite(p.x) || !isFinite(p.y)) continue;
        const key = Math.round(p.x) + "," + Math.round(p.y);
        if (!groups.has(key)) groups.set(key, { p, ts: [] });
        groups.get(key).ts.push(t);
      }
      L.innerHTML = [...groups.values()].map(({ p, ts }) => {
        const t = ts[0], n = ts.length, done = ts.every((x) => x.resolved), on = ts.some((x) => x.id === st.focus);
        const tip = ts.map((x) => `${x.author}: ${x.text.split("\n")[0].slice(0, 60)}${x.replies ? ` (+${x.replies.length})` : ""}`).join("\n");
        return `<button class="nx-cmt-mark${done ? " done" : ""}${on ? " on" : ""}" data-t="${esc(t.id)}" style="left:${p.x}px;top:${p.y}px;transform:translateY(-100%) scale(${k})" title="${esc(tip)}">${ICON}${n > 1 ? `<span>${n}</span>` : ""}</button>`;
      }).join("");
    }
    function bindLayer(L) {
      boundLayer = L;
      if (L.dataset.nxCmt) return;
      L.dataset.nxCmt = "1";
      const stop = (e) => { if (e.target.closest && e.target.closest(".nx-cmt-mark")) e.stopPropagation(); };
      L.addEventListener("pointerdown", stop); L.addEventListener("mousedown", stop); L.addEventListener("dblclick", stop); L.addEventListener("contextmenu", stop);
      L.addEventListener("click", (e) => { const b = e.target.closest && e.target.closest(".nx-cmt-mark"); if (!b) return; e.stopPropagation(); e.preventDefault(); focus(b.dataset.t); });
    }

    // ---- 갱신
    function refresh(force) {
      const sc = str(call("scope"));
      if (sc !== st.scope) {  // 범위가 바뀌었다(다른 장 · 문서) - 쓰던 새 댓글 · 고치기는 앞 범위의 자리라 버린다(답글 초안은 스레드 id 로 남는다)
        if (st.scope !== undefined && st.draft && st.draft.text.trim()) toast("다른 곳으로 옮겨 쓰던 새 댓글을 닫았습니다");
        st.scope = sc; st.draft = null; st.editing = null; st.focus = null;
      }
      drawMarks();
      const all = list(), m = me();
      const sig = JSON.stringify([str(call("scope")), all, all.map((t) => [labelOf(t.anchor), lost(t)]), st.resolved, st.marks, m, !!st.draft, st.editing && [st.editing.tid, st.editing.rid], st.focus, canComment()]);
      if (force || sig !== st.sig) { st.sig = sig; render(); }
      call("onCount", counts(all).open);
    }

    // ---- 패널 사건
    function bindHost() {
      const h = hostEl(); if (!h || h.dataset.nxCmt) return;
      h.dataset.nxCmt = "1";
      h.addEventListener("input", (e) => {
        const k = e.target.dataset && e.target.dataset.d; if (!k) return;
        if (k === "new" && st.draft) st.draft.text = e.target.value;
        else if (k === "e" && st.editing) st.editing.text = e.target.value;
        else if (k.startsWith("r:")) st.replies[k.slice(2)] = e.target.value;
      });
      h.addEventListener("keydown", (e) => {
        const k = e.target.dataset && e.target.dataset.d; if (!k) return;
        e.stopPropagation();  // 편집기의 단축키(E · M · D · Delete …)가 글 칸의 키를 가로채지 않게
        if (e.isComposing) return;
        if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) { e.preventDefault(); if (k === "new") post(); else if (k === "e") saveEdit(); else postReply(k.slice(2)); return; }
        if (e.key === "Escape") { e.preventDefault(); if (k === "new") { st.draft = null; refresh(true); } else if (k === "e") { st.editing = null; refresh(true); } else { delete st.replies[k.slice(2)]; e.target.value = ""; e.target.blur(); } }
      });
      h.addEventListener("change", (e) => {
        const c = e.target.dataset && e.target.dataset.c;
        if (c === "showres") { st.resolved = !!e.target.checked; lsSet(LSK.resolved, st.resolved ? "1" : ""); refresh(true); }
        if (c === "marks") { st.marks = !!e.target.checked; lsSet(LSK.marks, st.marks ? "" : "0"); refresh(true); }
      });
      h.addEventListener("click", (e) => {
        const b = e.target.closest && e.target.closest("[data-c]"); if (!b || b.tagName === "INPUT") return;
        const c = b.dataset.c, card = b.closest(".nx-cmt-card"), tid = card && card.dataset.t, item = b.closest(".nx-cmt-item"), r = item && item.dataset.r ? item.dataset.r : null;
        if (c === "new") { create(); return; }
        if (c === "post") { post(); return; }
        if (c === "cancel") { st.draft = null; refresh(true); return; }
        if (c === "me") { setMe(); return; }
        if (!tid) return;
        const t = find(list(), tid);
        if (c === "go") { st.focus = tid; refresh(true); if (t && !lost(t)) call("reveal", t.anchor); return; }
        if (c === "resolve" || c === "reopen") { commit(resolve(list(), tid, c === "resolve")); return; }
        if (c === "reply") { postReply(tid); return; }
        if (c === "edit") { const it = t && (r ? (t.replies || []).find((x) => x.id === r) : t); if (it) { st.editing = { tid, rid: r, text: it.text }; refresh(true); focusField("e"); } return; }
        if (c === "esave") { saveEdit(); return; }
        if (c === "ecancel") { st.editing = null; refresh(true); return; }
        if (c === "del") { del(tid, r); return; }
      });
      h.addEventListener("click", (e) => {  // 카드 본문을 누르면 그 스레드를 고르고(표지 강조) 그 자리로 간다(MS 와 같다) - 단추 · 입력 칸 · 링크는 제외(위에서 처리)
        if (!e.target.closest || ["[data-c]", "textarea", "input", "button", "a", "label", "select"].some((s) => e.target.closest(s))) return;
        const card = e.target.closest(".nx-cmt-card[data-t]"); if (!card) return;
        const tid = card.dataset.t, t = find(list(), tid);
        if (st.focus !== tid) { st.focus = tid; refresh(true); }
        if (t && !lost(t)) call("reveal", t.anchor);
      });
    }
    function onKey(e) {
      if (!(e.ctrlKey || e.metaKey) || !e.altKey || e.shiftKey) return;
      if (e.code !== "KeyM" && String(e.key).toLowerCase() !== "m") return;
      if (!canComment()) return;
      e.preventDefault(); e.stopPropagation();
      create();
    }
    bindHost();
    if (o.keys !== false) doc.addEventListener("keydown", onKey, true);
    refresh(true);
    return { refresh, create, focus, menuItem, me, setMe, count: () => counts(list()).open, current: () => st.focus, core, T };
  }

  root.NexaComments = { core, mount, ICON };
})(typeof window !== "undefined" ? window : globalThis);
