// nexa-doc.js 자동 저장 상태기계 시험(DOM·서버 없음) - node studio/tests/nexa_doc_check.js
const path = require("path");
globalThis.NexaMerge = { afterSave: (body, now, merged) => ({ ...merged, _now: now !== body }) };
const D = require(path.join(__dirname, "..", "nexa-doc.js"));
let fail = 0, n = 0;
const check = (name, ok, detail) => { n++; if (!ok) fail++; console.log(`${ok ? "PASS" : "FAIL"} ${name}${ok ? "" : " :: " + JSON.stringify(detail)}`); };
const tick = (ms) => new Promise((r) => setTimeout(r, ms));

function setup(reply, opts = {}) {
  const S = { deck: { a: 1 }, version: "v1", savedJson: JSON.stringify({ a: 1 }), dirty: false, saving: false, conflict: false };
  const log = { calls: [], status: [], banner: [], toast: [], merged: 0 };
  const api = async (m, url, body) => { log.calls.push({ m, url, body }); if (opts.wait) await tick(opts.wait); return typeof reply === "function" ? reply(log.calls.length, body) : reply; };
  const sv = D.saver({ state: S, api, setStatus: (k, t) => log.status.push(k + ":" + t), banner: (on, t) => log.banner.push(on ? t : false), toast: (t) => log.toast.push(t), id: () => "d 1", json: () => JSON.stringify(S.deck),
    delay: opts.delay || 20, onlyDirty: opts.onlyDirty !== false, beforeMerged: () => "keep", onMerged: (r, b, now, keep) => { log.merged++; log.keep = keep; }, ...(opts.extra || {}) });
  return { S, log, sv };
}

(async () => {
  { const { S, log, sv } = setup({ ok: true, data: { version: "v2" } }); await sv.save();
    check("1 바뀐 것이 없으면 보내지 않는다 · 저장됨", log.calls.length === 0 && log.status.pop() === "saved:저장됨" && S.dirty === false, log); }
  { const { S, log, sv } = setup({ ok: true, data: { version: "v2", updated: "t" } }); S.deck.a = 2; S.dirty = true; await sv.save();
    const c = log.calls[0];
    check("2 병합 저장 - PUT ?base=<읽은 판>&merge=1 · 판·저장본 갱신 · dirty 풀림", c.m === "PUT" && c.url === "/api/deck/d%201?base=v1&merge=1" && c.body.a === 2 && S.version === "v2" && S.dirty === false && S.deck.updated === "t" && S.savedJson === JSON.stringify(S.deck) && log.banner[0] === false, { c, S }); }
  { const { S, log, sv } = setup({ ok: true, data: { version: "v2" } }, { wait: 30 }); S.deck.a = 2; S.dirty = true; const p = sv.save(); S.deck.a = 3; await p; await tick(120);
    check("3 저장하는 사이 더 고치면 - 저장본은 보낸 것 · dirty 남음 · 다시 예약되어 두 번째 저장", log.calls.length === 2 && log.calls[1].body.a === 3 && S.dirty === false, { n: log.calls.length, S }); }
  { const { S, log, sv } = setup({ ok: true, data: { version: "v2" } }, { wait: 40 }); S.deck.a = 2; S.dirty = true; const p = sv.save(); await sv.save(); const during = log.calls.length; await p;
    check("4 저장 중에 또 부르면 보내지 않고 다시 예약만", during === 1, during); }
  { const { S, log, sv } = setup({ ok: true, data: { version: "v3", merged: true, deck: { a: 2, b: 9 }, conflicts: [] } }); S.deck.a = 2; S.dirty = true; await sv.save();
    check("5 합쳐진 응답 - 저장본 = 서버 결과 · 화면 반영 훅(beforeMerged 의 값 전달) · 판", log.merged === 1 && log.keep === "keep" && S.version === "v3" && S.savedJson === JSON.stringify({ a: 2, b: 9 }) && S.deck.b === 9, { S, log }); }
  { const { S, log, sv } = setup({ ok: false, status: 409, data: {} }); S.deck.a = 2; S.dirty = true; await sv.save(); await sv.save();
    check("6 409 - 충돌 상태·배너 · 충돌 중에는 다시 보내지 않는다", S.conflict === true && log.calls.length === 1 && typeof log.banner[0] === "string" && log.status.pop() === "conflict:충돌" && S.saving === false, { S, log }); }
  { const { S, log, sv } = setup({ ok: true, data: { version: "v5" } }); S.deck.a = 2; S.dirty = true; S.conflict = true; await sv.save(true);
    check("7 force - 충돌 중에도 보낸다(&force=1) · 충돌 풀림", log.calls.length === 1 && /&force=1$/.test(log.calls[0].url) && S.conflict === false, { S, log }); }
  { const { S, log, sv } = setup({ ok: false, status: 500, data: { error: "boom" } }); S.deck.a = 2; S.dirty = true; await sv.save();
    check("8 그 밖의 실패 - 상태 '저장 실패' · 알림 · dirty 유지", log.status.pop() === "error:저장 실패" && /boom/.test(log.toast[0]) && S.dirty === true && S.saving === false, { S, log }); }
  { const { S, log, sv } = setup({ ok: true, data: { version: "v2" } }); sv.schedule(); await tick(60); const a = log.calls.length; S.deck.a = 2; S.dirty = true; sv.schedule(); sv.schedule(); await tick(80);
    check("9 예약 - 고친 것이 없으면 예약하지 않는다(onlyDirty) · 여러 번 예약해도 한 번 저장", a === 0 && log.calls.length === 1, { a, n: log.calls.length }); }
  { const { S, log, sv } = setup({ ok: true, data: { version: "v2" } }); S.deck.a = 2; S.dirty = true; sv.schedule(); sv.cancel(); await tick(60);
    check("10 cancel - 예약한 저장을 멈춘다", log.calls.length === 0, log.calls.length); }
  { const { S, log, sv } = setup({ ok: true, data: { version: "v2" } }); S.deck = null; await sv.save(true);
    check("11 문서를 읽기 전에는 저장하지 않는다", log.calls.length === 0, log.calls.length); }
  { const S = { savedAt: 100 }; let again = 0; const m = D.readMark(S, () => { again++; }); const a = m(); S.savedAt = 200; const b = m(); const c0 = again; await tick(1700);
    check("12 readMark - 읽는 사이 저장이 끝났으면 true(읽은 것을 버린다) · 다시 확인을 잠시 뒤에 한 번", a === false && b === true && c0 === 0 && again === 1, { a, b, c0, again }); }
  { const S = {}; const m = D.readMark(S, null); const a = m(); S.savedAt = Date.now(); const b = m();
    check("13 readMark - 아직 저장한 적이 없던 문서의 첫 저장도 잡는다 · again 없이도 된다", a === false && b === true, { a, b }); }
  // ---------- 문서 읽기 뼈대 NexaDoc.read · accept(세 편집기 공통 - PG-011 · 0.25.136)
  const R = (status, body, ver) => ({ status, ok: status >= 200 && status < 300, headers: { get: (k) => (k === "X-Deck-Version" ? ver : null) }, json: async () => { if (body === undefined) throw new Error("no body"); return body; } });
  const env = (resp) => {
    const log = { urls: [], opts: [], toast: [], status: [], auth: [], replace: [] };
    globalThis.fetch = async (u, o) => { log.urls.push(u); log.opts.push(o); if (resp instanceof Error) throw resp; return typeof resp === "function" ? resp(u) : resp; };
    globalThis.NexaMenu = { auth401: (r, d) => log.auth.push([r.status, d]) };
    globalThis.NexaKinds = { url: (d) => `${d.kind}.html?deck=${d.id}` };
    globalThis.location = { replace: (u) => log.replace.push(u) };
    const o = (extra) => ({ base: "/w/ws", id: "d 1", toast: (t, ms) => log.toast.push([t, ms]), setStatus: (k, t) => log.status.push(k + ":" + t), what: "시트를", ...extra });
    return { log, o };
  };
  { const { log, o } = env(R(200, { id: "d 1", kind: "sheet", sheets: [] }, "v7")); const got = await D.read(o({ kind: "sheet" }));
    check("14 read 200 - base + /api/deck/<id 인코딩> · no-store · {deck, version(X-Deck-Version)} · 알림 없음",
      got && got.deck.kind === "sheet" && got.version === "v7" && log.urls[0] === "/w/ws/api/deck/d%201" && log.opts[0].cache === "no-store" && !log.toast.length && !log.status.length, { got, log }); }
  { const { log, o } = env(R(200, { gone: true })); const got = await D.read(o({ kind: "sheet", keep: true }));
    check("15 read 다시 읽기(keep) - ?gone=ok 로 묻고 지워졌으면({gone:true}) null · 조용히", got === null && log.urls[0] === "/w/ws/api/deck/d%201?gone=ok" && !log.toast.length && !log.status.length, log); }
  { const body = { error: "login", login: "/login" }; const { log, o } = env(R(401, body)); const got = await D.read(o({ kind: "page" }));
    check("16 read 401 - NexaMenu.auth401(응답, 본문) · null · 읽기 실패 알림은 없다(로그인 화면으로 간다)", got === null && log.auth.length === 1 && log.auth[0][0] === 401 && log.auth[0][1].error === "login" && !log.toast.length && !log.status.length, log); }
  { const { log, o } = env(R(404, { error: "덱 없음" })); const got = await D.read(o({ kind: "sheet" }));
    check("17 read 404(새로 열기) - 상태 '읽기 실패' + 알림 '<what> 불러오지 못했습니다 (404)' 6초 · null",
      got === null && log.status[0] === "error:읽기 실패" && log.toast[0][0] === "시트를 불러오지 못했습니다 (404)" && log.toast[0][1] === 6000, log); }
  { const { log, o } = env(R(500, {})); const got = await D.read(o({ kind: "sheet", keep: true }));
    check("18 read 실패(다시 읽기) - 조용히 null(다음 판 확인에서 다시)", got === null && !log.toast.length && !log.status.length, log); }
  { const { log, o } = env(new Error("net")); const got = await D.read(o({ kind: "sheet", what: "문서를" }));
    check("19 read 서버에 닿지 않음(fetch 예외 · 새로 열기) - 상태 '읽기 실패' + '문서를 불러오지 못했습니다 (서버에 닿지 않음)' · null",
      got === null && log.status[0] === "error:읽기 실패" && log.toast[0][0] === "문서를 불러오지 못했습니다 (서버에 닿지 않음)", log); }
  { const { log, o } = env(new Error("net")); const got = await D.read(o({ kind: "sheet", keep: true }));
    check("20 read 서버에 닿지 않음(다시 읽기) - 조용히 null", got === null && !log.toast.length && !log.status.length, log); }
  { const { log, o } = env(R(200, { id: "d 1", kind: "page", blocks: [] }, "v1")); const got = await D.read(o({ kind: "sheet" }));
    check("21 read 다른 종류(새로 열기) - location.replace(그 편집기 주소) · null(history 에 남기지 않음)", got === null && log.replace.length === 1 && log.replace[0] === "page.html?deck=d 1", log); }
  { const { log, o } = env(R(200, { id: "d 1", kind: "page", blocks: [] }, "v1")); const got = await D.read(o({ kind: "sheet", keep: true }));
    check("22 read 다른 종류(다시 읽기) - 옮기지 않고 null", got === null && log.replace.length === 0, log); }
  { const { log, o } = env(R(200, { id: "d 1", slides: [] }, "v2")); const got = await D.read(o({ kind: "deck", what: "덱을" }));
    check("23 read kind 없는 문서 = 슬라이드 덱('deck') - 받는다", got && got.version === "v2" && log.replace.length === 0, { got, log }); }
  { const { log, o } = env(R(200, undefined, "v3")); const got = await D.read(o({ kind: "sheet" }));
    check("24 read 200 인데 본문이 JSON 이 아님 - null(알림 없음 · 예외 없음)", got === null && log.replace.length === 0, log); }
  { const mk = () => ({ deck: { a: 1 }, undo: [1, 2], redo: [3], dirty: false, saving: false });
    let sched = 0, seal = [];
    const base = { savedSince: () => false, scheduleSave: () => sched++, hist: { seal: (j) => seal.push(j) }, dump: () => "J" };
    const a1 = (() => { const S = mk(); const r = D.accept(S, { keep: false }); return [r, S.undo.length, S.redo.length]; })();
    const a2 = (() => { const S = mk(); S.deck = null; const r = D.accept(S, { ...base, keep: true }); return [r, S.undo.length, seal.length]; })();
    const a3 = (() => { const S = mk(); S.dirty = true; const r = D.accept(S, { ...base, keep: true }); return [r, sched, S.undo.length]; })();
    const a4 = (() => { const S = mk(); S.dirty = true; const r = D.accept(S, { ...base, keep: true, editing: true }); return [r, sched]; })();
    const a5 = (() => { const S = mk(); S.saving = true; const r = D.accept(S, { ...base, keep: true }); return [r, sched]; })();
    const a6 = (() => { const S = mk(); const r = D.accept(S, { ...base, keep: true, savedSince: () => true }); return [r, seal.length]; })();
    const a7 = (() => { const S = mk(); const r = D.accept(S, { ...base, keep: true }); return [r, S.undo.length, S.redo.length, seal.slice()]; })();
    check("25 accept - 새로 열기: 받음 · 실행 취소 기록 비움 / 다시 읽기인데 아직 문서가 없으면 새로 열기처럼(봉인 없음)",
      a1[0] === true && a1[1] === 0 && a1[2] === 0 && a2[0] === true && a2[1] === 0 && a2[2] === 0, { a1, a2 });
    check("26 accept 다시 읽기 - 고친 것(dirty)이면 버림 + 저장 예약 · 편집 중이면 버림(예약 없음) · 저장 중이면 버림 · 읽는 사이 저장 끝(savedSince)이면 버림 · 깨끗하면 받음 + 기록 봉인(seal(dump())) · 기록은 남김",
      a3[0] === false && a3[1] === 1 && a3[2] === 2 && a4[0] === false && a4[1] === 1 && a5[0] === false && a5[1] === 1 && a6[0] === false && a6[1] === 0 && a7[0] === true && a7[1] === 2 && a7[2] === 1 && a7[3].length === 1 && a7[3][0] === "J",
      { a3, a4, a5, a6, a7 }); }
  console.log(`RESULT ${fail ? "FAIL" : "PASS"} ${n - fail}/${n}`);
  process.exit(fail ? 1 : 0);
})();
