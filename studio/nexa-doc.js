// nexa-doc.js - 문서 뼈대(공용) - 자동 저장의 상태기계. 세 편집기에 따로 있던 save()·scheduleSave() 를 하나로(PG-109 · PG-011).
//   세 편집기가 같이 쓴다(시트·슬라이드는 작업 저장·구조 변경·action 을 send 훅으로).
//   NexaDoc.saver(o) → { schedule(), save(force), cancel() }   (그 밖: read · accept = 문서 읽기 뼈대 · readMark · stillChanged · follower · history)
//     o.state      S - deck · version · savedJson · dirty · saving · conflict 를 읽고 쓴다
//     o.api · setStatus · banner · toast            화면의 공용 도구(nexa-shell)
//     o.id()       문서 id · o.json() 지금 문서의 JSON 글
//     o.delay      자동 저장까지의 시간(ms, 기본 700) · o.onlyDirty 고친 것이 있을 때만 예약(페이지)
//     o.onMerged(r, body, now)   서버가 다른 저장과 합쳤을 때 - 화면에 반영(S.savedJson·S.deck 은 여기서 정한 뒤에 부른다). 선택·실행 취소 봉인은 화면 몫
//     o.beforeMerged(now)        합친 결과를 넣기 전(실행 취소 봉인 · 선택 기억) - 돌려준 값이 onMerged 의 넷째 인자
//     o.conflictText(r)          409 배너 글 · o.errorMs 저장 실패 알림 시간
//     o.guard()                  true 를 돌려주면 저장하지 않는다(미리 보기 등 - 상태 표시는 훅이 한다)
//     o.send(body, force)        서버에 보내는 방법을 바꾼다(작업 저장 POST /api/ops · 구조 작업 __struct · action 쿼리) → 응답. 없으면 병합 PUT
//     o.savedBody                true 면 보통 저장 뒤의 저장본 = 보낸 글 그대로(시트 - 계산값이 저장 사이에 바뀌어도 다음 저장이 잡는다)
//     o.mergedDeck(deck)         합친 문서를 화면에 넣기 전 손질(정규화) → 문서
//     o.onSaved(r)               보통 저장이 끝난 뒤(검사 예약 등)
//     o.stale(id)                저장하는 사이 다른 문서로 넘어갔는가(id = 보낼 때의 o.id()) - 그러면 응답을 버린다(슬라이드: 한 창에서 덱을 바꾼다)
//   save(force, extra) 의 extra 는 send 훅에 그대로 넘긴다(복원 등의 action 쿼리)
//   규칙(세 화면 공통): 충돌 중에는 저장하지 않는다(force 제외) · 저장 중이면 다시 예약 · 바뀐 것이 없으면 보내지 않는다 ·
//     병합 저장(PUT ?base=<내가 읽은 판>&merge=1) · 저장하는 사이 더 고친 것은 저장본에 넣지 않고 다시 예약한다
(function (root) {
  "use strict";
  /** json(= JSON.stringify(obj) 그대로인 글)의 맨 위 updated 값만 val 로 바꾼 글 - obj.updated = val 뒤의 JSON.stringify(obj) 와 같은 글(키 자리 그대로 · 없던 키는 끝에).
   *  큰 문서를 다시 직렬화하지 않는다(updated 앞의 키만 - 그 앞이 64KB 를 넘거나 글이 obj 와 맞지 않으면 null → 부르는 쪽이 전처럼 직렬화) */
  function stamped(json, obj, val) {
    if (typeof json !== "string" || !obj || typeof obj !== "object" || Array.isArray(obj)) return null;
    const v = JSON.stringify(val); if (v === undefined) return null;
    const keys = Object.keys(obj), at = keys.indexOf("updated");
    if (at < 0) return json === "{}" ? `{"updated":${v}}` : json[0] === "{" && json.endsWith("}") ? `${json.slice(0, -1)},"updated":${v}}` : null;
    let head = "{", first = true;
    for (let k = 0; k < at; k++) {
      const x = JSON.stringify(obj[keys[k]]); if (x === undefined) continue;
      head += (first ? "" : ",") + JSON.stringify(keys[k]) + ":" + x; first = false;
      if (head.length > 65536) return null;
    }
    const old = JSON.stringify(obj.updated); if (old === undefined) return null;
    head += (first ? "" : ",") + "\"updated\":";
    if (!json.startsWith(head) || !json.startsWith(old, head.length) || !",}".includes(json[head.length + old.length] || "x")) return null;
    return head + v + json.slice(head.length + old.length);
  }
  function saver(o) {
    const S = o.state, delay = o.delay || 700;
    let timer = 0;
    const cancel = () => { clearTimeout(timer); timer = 0; };
    function schedule() { cancel(); if (!o.onlyDirty || S.dirty) timer = setTimeout(save, delay); }
    async function save(force, extra) {
      force = force === true;  // 타이머가 넘기는 인자 등은 무시
      if (o.guard && o.guard()) return;
      if (!S.deck || (S.conflict && !force)) return;
      if (S.saving) { schedule(); return; }
      const body = o.json(), sid = o.id();
      if (!force && body === S.savedJson) { S.dirty = false; S.saveMeta = null; o.setStatus("saved", "저장됨"); return; }  // 보낼 것이 없다 - 미뤄 둔 저장 표시(S.saveMeta - restore 등)도 지운다(남으면 다음 보통 저장이 그 action 으로 원장에 남는다)
      S.saving = true; o.setStatus("dirty", "저장 중…");
      const r = o.send ? await o.send(body, force, extra)
        : await o.api("PUT", `/api/deck/${encodeURIComponent(o.id())}?base=${encodeURIComponent(S.version || "")}${force ? "&force=1" : "&merge=1"}`, JSON.parse(body));
      const pre = root.NexaMerge && root.NexaMerge.take ? root.NexaMerge.take(body) : null;  // 저장 방식을 고르며(planSave) 막 읽은 보낸 글의 객체 - 아래 저장본 만들기에서 다시 읽지 않게(없으면 null · 늘 꺼내 비운다)
      S.saving = false; S.savedAt = Date.now();  // 저장이 끝난 때 - 그 직전에 받은 판 정보는 낡았다(stillChanged)
      if (o.stale ? o.stale(sid) : o.id() !== sid) return;  // 저장하는 사이 다른 문서로 넘어갔다 - 이 응답(앞 문서의 판·저장본)을 지금 문서에 넣지 않는다
      if (r.ok) {
        S.version = r.data.version; S.conflict = false; o.banner(false);
        if (r.data.merged && r.data.deck) {  // 그 사이 다른 저장과 합쳐졌다 - 결과(+ 저장하는 사이 더 고친 것)를 화면에
          const now = o.json(), keep = o.beforeMerged ? o.beforeMerged(now) : undefined;
          S.savedJson = JSON.stringify(r.data.deck);
          const d = root.NexaMerge.afterSave(body, now, r.data.deck); S.deck = o.mergedDeck ? o.mergedDeck(d) : d;
          if (o.onMerged) o.onMerged(r, body, now, keep);
        } else {
          // 저장본 = (저장하는 사이 더 고치지 않았으면 지금 문서 · 아니면 보낸 글) + 서버의 저장 시각(updated). 큰 문서를 다시 직렬화 · 읽지 않게
          // 맨 위 updated 값만 바꾼 글을 만든다(stamped - 결과는 전의 JSON.stringify 와 같은 글 · 맞지 않으면 null → 전처럼)
          const up = r.data.updated, now0 = o.savedBody ? null : o.json(), same = now0 === body;  // 저장하는 사이 더 고치지 않았다 - 지금 문서가 곧 저장본(키 순서까지 같게)
          let saved = null;
          if (same) saved = up ? stamped(now0, S.deck, up) : now0;  // 지금 문서(S.deck)와 그 글 - updated 를 넣기 전
          else if (up) { const d = pre || JSON.parse(body); saved = stamped(body, d, up); if (saved === null) { d.updated = up; saved = JSON.stringify(d); } }
          else saved = JSON.stringify(JSON.parse(body));
          if (up) S.deck.updated = up;
          S.savedJson = saved === null ? o.json() : saved;
          if (o.onSaved) o.onSaved(r);
        }
        S.dirty = o.json() !== S.savedJson;
        if (!S.dirty) S.saveMeta = null;  // 저장 중에 또 되돌렸지만(같은 기록) 더 보낼 것이 없다 - 표시를 남기지 않는다
        o.setStatus(S.dirty ? "dirty" : "saved", S.dirty ? "저장 대기" : "저장됨");
        if (S.dirty) schedule();
      } else if (r.status === 409) {
        S.conflict = true; o.setStatus("conflict", "충돌");
        o.banner(true, o.conflictText ? o.conflictText(r) : "저장하려는 사이 문서가 밖에서 바뀌었고 자동으로 합칠 수 없습니다. 어느 쪽을 남길까요?");
      } else { o.setStatus("error", "저장 실패"); o.toast("저장 실패: " + ((r.data && r.data.error) || r.status), o.errorMs || 6000); }
    }
    return { schedule, save, cancel };
  }
  /** 밖에서 바뀐 문서를 다시 읽기 직전의 확인(세 편집기 공통 기준) - 받아 둔 판 정보는 낡았을 수 있다: 판을 받은 뒤 처리하기까지의 사이에 내 저장이 끝나면
   *  "판이 다르다 · 저장 중 아님"이 되어 쓸데없이 다시 읽고, 그때 문서가 지워졌으면 404 가 났다. 요청을 더 보내지 않고 판단한다:
   *  저장 중·고치는 중이 아니고, 내 저장이 끝난 지 QUIET ms 가 지났을 때만 true. 방금 저장했으면 later()(다시 확인)를 QUIET 뒤로 미룬다 - 진짜 밖의 변경이면 그때 잡힌다 */
  const QUIET = 1500;
  function stillChanged(S, later, skip) {
    if (S.saving || S.dirty || (skip && skip())) return false;
    const left = QUIET - (Date.now() - (S.savedAt || 0));
    if (left > 0) { if (later) setTimeout(later, left + 50); return false; }
    return true;
  }

  /** 다시 읽기를 시작할 때 찍어 두는 표(세 편집기 공통 기준) - 돌려주는 함수는 "읽는 사이 내 저장이 끝났는가".
   *  읽기 요청을 보낸 뒤 내가 고치고 **저장까지 끝나면** "고치는 중 · 저장 중" 검사를 모두 지나가는데, 읽어 온 것은 내 저장 전의 문서라
   *  그대로 쓰면 방금 넣은 값이 화면에서 사라진다(서버에는 있다 - 다음 다시 읽기까지 옛 내용이 보인다). 그러면 읽은 것을 버리고 again()(다시 확인)을 QUIET 뒤에 부른다 */
  function readMark(S, again) {
    const at = S.savedAt;
    return () => { if (S.savedAt === at) return false; if (again) setTimeout(again, QUIET + 50); return true; };
  }

  /** 문서 읽기(세 편집기 공통 기준 - PG-011) - 서버에서 읽어 {deck, version} 을 돌려준다. 받을 수 없으면 null(알림·이동은 여기서 끝낸다).
   *  o.base · o.id · o.keep(다시 읽기 - 그 사이 지워졌을 수 있어 404 대신 {gone:true} 로 받는다) · o.kind(이 화면의 종류 - 다르면 그 편집기로 옮긴다)
   *  o.toast · o.setStatus · o.what(알림에 쓸 말 - 조사까지: "덱을" · "시트를" · "문서를")
   *  규칙: 401 = 로그인 화면으로(NexaMenu.auth401) · 읽기 실패 = 상태 "읽기 실패" + 알림(새로 열 때만 - 다시 읽기는 조용히 다음 번에) · 지워진 문서 = null(판 확인이 '지워진 문서'로 처리한다) */
  async function read(o) {
    let r;
    try { r = await fetch(`${o.base || ""}/api/deck/${encodeURIComponent(o.id)}${o.keep ? "?gone=ok" : ""}`, { cache: "no-store" }); }
    catch (e) { if (!o.keep) { if (o.setStatus) o.setStatus("error", "읽기 실패"); if (o.toast) o.toast(`${o.what || "문서를"} 불러오지 못했습니다 (서버에 닿지 않음)`, 6000); } return null; }
    if (r.status === 401) { if (root.NexaMenu && root.NexaMenu.auth401) root.NexaMenu.auth401(r, await r.json().catch(() => null)); return null; }
    if (!r.ok) { if (!o.keep) { if (o.setStatus) o.setStatus("error", "읽기 실패"); if (o.toast) o.toast(`${o.what || "문서를"} 불러오지 못했습니다 (${r.status})`, 6000); } return null; }
    const deck = await r.json().catch(() => null);
    if (!deck || deck.gone) return null;
    const kind = deck.kind || "deck";
    if (o.kind && kind !== o.kind) {  // 다른 종류의 문서 - 그 편집기에서 연다(다시 읽기 중이면 그대로 둔다 - 종류는 바뀌지 않는다)
      if (!o.keep && root.NexaKinds && root.location) root.location.replace(root.NexaKinds.url({ id: o.id, kind }));
      return null;
    }
    return { deck, version: r.headers.get("X-Deck-Version") };
  }

  /** 읽어 온 문서를 화면에 받아도 되는가(세 편집기 공통 기준) + 실행 취소 기록 정리. **기다림 없이** 부르고 곧바로 S.deck 을 바꾼다 -
   *  이 검사와 바꾸는 사이에 기다림이 있으면 그때 들어온 편집이 알림 없이 덮여 사라진다.
   *  o.keep(다시 읽기) · o.editing(글·칸을 고치는 중) · o.savedSince(readMark 가 준 함수) · o.scheduleSave · o.hist(NexaDoc.history) · o.dump()(지금 문서의 JSON 글)
   *  다시 읽기인데 읽는 사이 내가 고쳤으면(고친 것 · 편집 중 · 저장 중 · 방금 저장) false - 읽은 것을 버린다(내 저장이 서버에서 합친다).
   *  받을 때: 다시 읽기 = 실행 취소 기록을 봉인(되돌리면 내 편집만 거꾸로) · 새로 열기 = 기록을 비운다 */
  function accept(S, o) {
    const again = !!(o.keep && S.deck);
    if (again && (S.dirty || o.editing || S.saving)) { if (S.dirty && !o.editing && o.scheduleSave) o.scheduleSave(); return false; }
    if (again && o.savedSince && o.savedSince()) return false;
    if (again) { if (o.hist) o.hist.seal(o.dump()); } else { S.undo = []; S.redo = []; }
    return true;
  }

  /** 밖의 변경 따라가기(세 편집기 공통 기준) - 판(/api/version)을 보고 "고치는 중이면 저장해 서버에서 합치고, 아니면 다시 읽는다".
   *  판은 폴링(poll)과 실시간 연결(SSE 의 onVersion → apply) 두 길로 오고 둘 다 apply 를 거친다. 처리 중에 온 것은 마지막 하나만 남겨 이어서 한다.
   *  o.state(S: version · saving · dirty · conflict · savedAt) · o.api · o.id() · o.ready()(문서를 열었는가) · o.live()(NexaLive | null - 건강하면 폴링은 15초 안전망만)
   *  o.before(v)   판을 보기 전에 하는 화면 고유의 일(세션 표시 · 요청 · 작업 공간 · 원장) - 기다린다
   *  o.gone(v)     지워진 문서로 볼 추가 조건(슬라이드: 지우는 중인 덱). 기본 = 판이 없거나 "0" · 목록(deckIds)에 없음   · o.onGone(v)
   *  o.editing()   글·셀을 치는 중인가(그러면 저장도 다시 읽기도 미룬다) · o.save() 지금 저장(예약을 거두고) · o.reload(v) 다시 읽기 · o.after(v, gone)
   *  → { poll(force), apply(v), start(ms), stop() } */
  function follower(o) {
    const S = o.state; let pollAt = 0, applying = false, pending = null, timer = 0;
    const ready = () => (o.ready ? o.ready() : !!S.deck);
    const isGone = (v) => v.deck == null || String(v.deck) === "0" || (Array.isArray(v.deckIds) && !v.deckIds.includes(o.id())) || !!(o.gone && o.gone(v));
    async function apply(v) {
      if (!v || !ready()) return;
      if (applying) { pending = v; return; }
      applying = true;
      try {
        if (o.before) await o.before(v);
        const gone = isGone(v);
        if (gone) { if (o.onGone) o.onGone(v); }
        else if (v.deck !== S.version && !S.saving) {
          const editing = !!(o.editing && o.editing());
          // 고치는 중에 밖에서 바뀌었다 - 배너로 고르게 하지 않고, 내 저장이 서버에서 합쳐지게 바로 저장한다(치는 중이면 입력이 끝난 뒤의 저장 때)
          if (S.dirty || editing) { if (S.dirty && !editing && !S.conflict) await o.save(); }
          else if (stillChanged(S, () => poll(true), () => isGone(v))) await o.reload(v);  // 받아 둔 v 는 낡았을 수 있다 - 방금 저장했으면 잠시 뒤 다시 확인
        }
        if (o.after) await o.after(v, gone);
      } finally {
        applying = false;
        if (pending) { const n = pending; pending = null; await apply(n); }
      }
    }
    async function poll(force) {
      if (!ready()) return;
      const L = o.live ? o.live() : null;
      if (force !== true && L && L.healthy() && Date.now() - pollAt < 15000) return;
      pollAt = Date.now();
      try {
        const r = await o.api("GET", `/api/version/${encodeURIComponent(o.id())}`);
        if (!r || !r.ok) return;
        await apply(r.data);
      } catch (e) { if (o.onError) o.onError(e); }
    }
    return { poll, apply, start(ms) { clearInterval(timer); timer = setInterval(() => poll(), ms || 2000); return timer; }, stop() { clearInterval(timer); timer = 0; } };
  }

  /** 실행 취소·다시 실행 기록(세 편집기 공통 기준) - 기록은 S.undo · S.redo 에 그대로 둔다(다른 모듈·시험이 길이를 본다).
   *  항목 = 바꾸기 직전의 문서 JSON 문자열, 또는 {b: 그 JSON, sel?: 그때의 선택, a?: 그 편집 뒤의 문서(봉인)}.
   *  봉인(seal) = 남의 변경(다른 창·AI·병합 저장)을 받기 직전에 항목마다 "그 편집 뒤의 문서"를 붙여 둔다 - 그러면 되돌릴 때 문서를 통째로 옛 모습으로
   *  바꾸지 않고 내 편집만 거꾸로 얹는다(Ctrl+Z 가 남의 변경을 지우지 않는다). 다시 실행 기록은 비운다.
   *  o.state(S) · o.json() · o.max(기본 150) · o.merge3(기본 NexaMerge.merge3)
   *  o.selection()     있으면 선택을 같이 적고 되돌릴 때 돌려준다(페이지) · o.join(why, last, dt) → true 면 앞 기록에 묶는다(이어 친 글)
   *  o.onKept(n)       되돌릴 때 밖에서도 고쳐 그대로 둔 곳의 수(알림용)
 *  o.beforePush(why) 기록 직전(AI 처리 중 경고 등) · o.apply(deck, sel, dir) 되돌린 문서를 화면에(dir = "undo" | "redo") · o.onChange() 단추 켜짐·꺼짐
   *  o.split()         있으면 지금 문서를 조각 [{k, v}, …] 으로(큰 문서만 - 작으면 null) · o.unsplit(values[]) 조각 값들 → 문서(0.26.75)
   *                    조각이 오면 항목 본문 = 조각 묶음 { k: [키…], p: [조각 JSON…] } - 바로 앞 묶음과 글이 같은 조각은 그 문자열을 그대로 같이 쓴다
   *                    (큰 시트에서 칸 하나를 고친 기록 150개가 문서 150벌이 되지 않게). split 이 없거나 null 이면 본문은 전처럼 문서 JSON 문자열
   *  → { push(why, before), undo(), redo(), seal(now), revive(mine), drop(), reset(), can() } */
  function history(o) {
    const S = o.state, max = o.max || 150; let last = null, prev = null;  // prev = 가장 최근에 만들었거나 되돌려 얹은 조각 묶음(조각 공유의 기준)
    const isPack = (x) => !!x && typeof x === "object" && Array.isArray(x.p);
    const jsonOf = (e) => (typeof e === "string" || isPack(e) ? e : e.b);  // 항목 → 본문(문자열 또는 조각 묶음)
    /** 지금 문서의 본문 - 조각으로 나뉘면 묶음(앞 묶음과 같은 조각은 옛 문자열 참조) · 아니면 o.json() */
    function snap() {
      const parts = o.split && o.unsplit ? o.split() : null;
      if (!parts) return o.json();
      const old = new Map();
      if (prev) for (let i = 0; i < prev.k.length; i++) old.set(prev.k[i], prev.p[i]);
      const k = [], p = [];
      for (const { k: key, v } of parts) { const s = JSON.stringify(v), q = old.get(key); k.push(key); p.push(q === s ? q : s); }
      return (prev = { k, p });
    }
    /** 본문 → 문서 객체(새로 만든 것) */
    const obj = (x) => (isPack(x) ? o.unsplit(x.p.map((s) => JSON.parse(s))) : JSON.parse(x));
    const entry = (json) => (o.selection ? { b: json, sel: o.selection() } : json);
    const changed = () => { if (o.onChange) o.onChange(); };
    /** 바꾸기 직전에 부른다. before = 미리 잡아 둔 직전 문서(끌기·글 편집 - 바뀐 것을 안 뒤에 넣는다) */
    function push(why, before) {
      const now = Date.now();
      if (before === undefined && o.beforePush) o.beforePush(why);
      const join = before === undefined && !!(o.join && last && o.join(why, last.why, now - last.at));
      last = { why, at: now };
      if (join) return false;
      S.undo.push(before === undefined ? entry(snap()) : before); if (S.undo.length > max) S.undo.shift();
      S.redo.length = 0; changed(); return true;
    }
    function step(from, to, dir) {
      if (!from.length) return false;
      const now = snap(), e = from.pop(); to.push(entry(now)); last = null;
      const m3 = o.merge3 || (root.NexaMerge && root.NexaMerge.merge3);
      // 봉인된 항목 = 내 편집만 거꾸로 얹는다. 같은 곳을 그 뒤 밖(다른 창·AI)에서도 고쳤으면 밖의 값을 남긴다(DR-P27 - Ctrl+Z 는 내 변경만 · 전에는 되돌리는 쪽이 이겨 밖의 값이 지워졌다)
      const sealed = typeof e === "object" && e.a !== undefined, r3 = sealed ? m3(obj(e.a), obj(e.b), obj(now), "theirs") : null;
      const deck = sealed ? r3.merged : obj(jsonOf(e));
      if (!sealed && isPack(jsonOf(e))) prev = jsonOf(e);  // 얹는 문서의 조각이 다음 기록의 기준(봉인 항목은 합친 문서라 방금 만든 now 그대로)
      o.apply(deck, typeof e === "object" ? e.sel : undefined, dir); changed();
      if (sealed && o.onKept && r3.conflicts && r3.conflicts.length) o.onKept(r3.conflicts.length);
      return true;
    }
    function seal(now) {
      for (let k = 0; k < S.undo.length; k++) {
        const e = S.undo[k]; if (typeof e === "object" && e.a !== undefined) continue;
        const a = k + 1 < S.undo.length ? jsonOf(S.undo[k + 1]) : now;
        S.undo[k] = typeof e === "string" || isPack(e) ? { b: e, a } : { ...e, a };  // a = 다음 항목의 본문(조각 묶음이면 그 참조) · 맨 위는 받은 now 문자열 그대로
      }
      S.redo.length = 0; last = null; changed();
    }
    /** 충돌 배너의 '밖의 것 다시 읽기' 뒤에 부른다 - mine = 버린 내 문서(JSON 글). 지금 문서와 다르면(저장 시각 updated 는 빼고 견준다) 기록에 넣어
     *  Ctrl+Z 한 번이면 내 문서로 돌아온다(그 뒤 저장이 서버에서 합친다). seal 만으로는 '내 편집 되돌리기'라 버린 편집이 돌아오지 않는다 */
    function revive(mine) {
      const bare = (j) => { try { const d = JSON.parse(j); delete d.updated; return JSON.stringify(d); } catch (e) { return j; } };
      if (!mine || bare(mine) === bare(o.json())) return false;
      S.undo.push(mine); if (S.undo.length > max) S.undo.shift();
      S.redo.length = 0; last = null; changed(); return true;
    }
    return {
      push, seal, revive, undo: () => step(S.undo, S.redo, "undo"), redo: () => step(S.redo, S.undo, "redo"),
      drop() { const e = S.undo.pop(); last = null; changed(); return e; },  // 방금 넣은 기록을 없던 일로(바뀐 것이 없었다)
      reset() { S.undo.length = 0; S.redo.length = 0; last = null; changed(); },
      can: () => ({ undo: S.undo.length > 0, redo: S.redo.length > 0 }),
    };
  }

  /** 시트 문서를 실행 취소용 조각으로 나누기 · 합치기(history 의 o.split · o.unsplit - 0.26.75).
   *  split(deck, min) → [{k, v}, …] | null - 모든 탭의 칸 수 합이 min 미만이거나 꼴이 낯설면 null(전처럼 통짜 문자열).
   *    조각 차례 = 덱 뼈대("deck" - sheets 자리에 탭 수) → 탭마다 [탭 뼈대("t:<id>" - cells 자리에 칸 조각 수 · cells 가 없으면 그대로) → 칸 조각들("c:<id>:<첫 칸 주소>")].
   *    칸 조각 = cells 를 키 차례대로 훑어 끊은 연속 구간 - 칸 주소의 해시(*31 + 섞기)의 아래 8비트가 0 이면 그 칸에서 새 조각(내용 기반 경계: 칸 하나를 지우거나 끼워도 그 조각만 바뀐다).
   *    원본은 바꾸지 않는다(얕은 사본만). 탭 id 가 없거나 겹치면 키에 순번("#<i>")을 쓴다(키는 공유를 찾는 데만 쓰이고 글이 같아야 공유하므로 겹쳐도 틀리지 않는다).
   *  unsplit(values) - split 의 v 들(차례 그대로) → 덱. JSON.stringify(unsplit(값들)) === JSON.stringify(deck) (탭 · 칸 키 차례까지) */
  const sheetPieces = {
    split(deck, min) {
      if (!deck || typeof deck !== "object" || !Array.isArray(deck.sheets)) return null;
      let total = 0;
      for (const t of deck.sheets) {
        if (!t || typeof t !== "object" || Array.isArray(t)) return null;
        if (!("cells" in t)) continue;
        const c = t.cells;
        if (!c || typeof c !== "object" || Array.isArray(c) || Object.getPrototypeOf(c) !== Object.prototype || typeof c.toJSON === "function") return null;
        total += Object.keys(c).length;
      }
      if (total < (min || 0)) return null;
      const out = [{ k: "deck", v: { ...deck, sheets: deck.sheets.length } }], seen = new Set();
      deck.sheets.forEach((t, i) => {
        const id = (typeof t.id === "string" || typeof t.id === "number") && !seen.has(String(t.id)) ? String(t.id) : "#" + i; seen.add(id);
        if (!("cells" in t)) { out.push({ k: "t:" + id, v: t }); return; }
        const at = out.length; out.push(null);  // 탭 뼈대 자리 - 칸 조각 수를 안 뒤에 채운다
        let cur = null, n = 0;
        for (const a of Object.keys(t.cells)) {
          let h = 0; for (let j = 0; j < a.length; j++) h = (h * 31 + a.charCodeAt(j)) | 0;
          h ^= h >>> 16; h = Math.imul(h, 0x45d9f3b); h ^= h >>> 16;  // 섞기 - A1 꼴 주소는 *31 해시의 아래 비트가 고르지 않아(칸 1.2만에 경계 9개) 위 비트를 내려 섞는다(약 256칸에 하나)
          if (!cur || (h & 255) === 0) { cur = {}; out.push({ k: "c:" + id + ":" + a, v: cur }); n++; }
          if (a === "__proto__") Object.defineProperty(cur, a, { value: t.cells[a], enumerable: true, writable: true, configurable: true });
          else cur[a] = t.cells[a];
        }
        out[at] = { k: "t:" + id, v: { ...t, cells: n } };
      });
      return out;
    },
    unsplit(values) {
      let i = 0; const deck = values[i++], n = deck.sheets, sheets = [];
      for (let s = 0; s < n; s++) {
        const t = values[i++];
        if (typeof t.cells === "number") {
          const m = t.cells, cells = {};
          for (let j = 0; j < m; j++) {
            const c = values[i++];
            for (const a of Object.keys(c)) {
              if (a === "__proto__") Object.defineProperty(cells, a, { value: c[a], enumerable: true, writable: true, configurable: true });
              else cells[a] = c[a];
            }
          }
          t.cells = cells;
        }
        sheets.push(t);
      }
      deck.sheets = sheets;
      return deck;
    },
  };

  root.NexaDoc = { saver, stillChanged, readMark, read, accept, follower, history, stamped, sheetPieces };
  if (typeof module !== "undefined" && module.exports) module.exports = root.NexaDoc;
})(typeof window !== "undefined" ? window : globalThis);
