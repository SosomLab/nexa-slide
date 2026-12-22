// 자동 저장 한 주기의 중복 직렬화 줄이기 시험(nexa-doc.js saver · stamped · nexa-merge.js planSave · take) - 화면 · 서버 없이 node 로(세 편집기 공용).
// 저장 한 주기(큰 시트 · 작업 저장)의 큰 JSON 직렬화/읽기: 전 = stringify 4(보낼 글 · applyOps 사본 · 저장본 · dirty 확인) · parse 4(planSave 둘 · applyOps 사본 · 저장본)
//   → 후 = stringify 2(보낼 글 · dirty 확인) · parse 2(planSave 둘). 저장본 · 보낸 본문 · 작업 · planSave 결과는 바이트로 같아야 한다.
// node studio/tests/nexa_save_cycle_check.js
const path = require("path"), dir = path.join(__dirname, "..");
require(path.join(dir, "nexa-merge.js"));
const D = require(path.join(dir, "nexa-doc.js"));
const M = globalThis.NexaMerge;
let n = 0, bad = 0;
const oS = JSON.stringify, oP = JSON.parse, J = oS;
const eq = (name, got, want) => { n++; const ok = J(got) === J(want); if (!ok) bad++; console.log(`${ok ? "PASS" : "FAIL"} ${name}${ok ? "" : " :: " + J(got).slice(0, 300) + " ≠ " + J(want).slice(0, 300)}`); };
const tick = (ms) => new Promise((r) => setTimeout(r, ms));

// ---- stamped - JSON.stringify(obj 에 updated = val) 과 같은 글 · 맞지 않으면 null
{
  const ref = (o, v) => { const c = Object.assign({}, o); c.updated = v; return J(c); };
  const objs = [
    { id: "a", title: "t", updated: "2026-01-01T00:00:00", sheets: [{ id: "t1", cells: { A1: { v: 1, updated: "x" } } }] },
    { updated: "u0", a: 1 },
    { a: 1, b: { updated: "inner" }, c: "글 \"updated\":\"가짜\"", updated: "u1", z: [1, 2] },
    { a: 1, sheets: [] },
    {},
    { 10: "열", 2: "둘", name: "n", updated: 5, "한글 키": "값 😀" },
    { a: undefined, b: () => 1, updated: "u2", c: 3 },
    { a: 1, updated: undefined, c: 2 },
    { a: 1, updated: null },
    { big: "x".repeat(70000), updated: "u3" },
  ];
  const got = [], want = [];
  for (const o of objs) for (const v of ["2026-12-22T12:00:00", "따옴표\"와\\역슬래시", 7]) {
    const s = D.stamped(J(o), o, v); got.push(s === null ? null : s === ref(o, v)); want.push(s === null ? null : true);
  }
  eq("stamped - 얻은 글은 늘 JSON.stringify(obj + updated) 와 같다(키 자리 · 없던 키는 끝 · 안쪽 updated · 글 속 updated · 정수 키 · 유니코드 · undefined 값)", got, want);
  const nul = got.map((x, i) => (x === null ? Math.floor(i / 3) : -1)).filter((x) => x >= 0);
  eq("stamped - 못 만드는 것만 null(앞 키가 64KB 넘음 · updated 가 undefined 인 키)", [...new Set(nul)], [7, 9]);
  const o = { id: "a", updated: "u", x: 1 };
  eq("stamped - 글이 obj 와 맞지 않으면 null(들여쓴 JSON · 다른 값 · 배열 · 글 아님)", [D.stamped(JSON.stringify(o, null, 1), o, "v"), D.stamped(J({ id: "b", updated: "u", x: 1 }), o, "v"), D.stamped(J({ id: "a", updated: "w", x: 1 }), o, "v"), D.stamped("[]", [], "v"), D.stamped(null, o, "v"), D.stamped(J(o), o, undefined)], [null, null, null, null, null, null]);
}

// ---- 큰 문서 만들기(작업 저장 문턱 200KB 넘게)
function sheetDoc(order) {
  const sheets = [];
  for (let t = 0; t < 3; t++) { const cells = {}; for (let i = 0; i < 2500; i++) cells["A" + (i + 1)] = { v: "값 " + i + "-" + t, fmt: i % 3 ? "0.00" : undefined, b: i % 7 === 0 || undefined }; sheets.push({ id: "t0" + t, name: "탭" + t, cells, cols: { A: 80 } }); }
  const d = { id: "d", title: "큰 시트", kind: "sheet", version: "0.1", updated: "2026-12-01T00:00:00", slides: [], sheets };
  if (order === "late") { const { updated, ...rest } = d; return { ...rest, updated }; }  // updated 가 sheets 뒤(앞이 64KB 넘음 - 전처럼 직렬화)
  if (order === "none") { const { updated, ...rest } = d; return rest; }
  return oP(J(d));
}
function slideDoc() {
  const slides = []; for (let s = 0; s < 400; s++) slides.push({ id: "s" + s, title: "장 " + s, elements: Array.from({ length: 6 }, (_, e) => ({ id: `e${s}-${e}`, type: "text", x: e * 10, y: e * 5, w: 100, h: 40, text: "글 ".repeat(20) })) });
  return { id: "p", title: "덱", version: 1, updated: "2026-12-01T00:00:00", slides };
}

// ---- planSave - 전(applyOps 로 사본에 얹어 확인)과 결과가 같다 · take 는 지금 문서를 한 번만 · 그 객체는 JSON.parse(now) 와 같다
{
  const refPlan = (saved, now, opt = {}) => {  // 고치기 전 planSave 몸(같은 공용 함수 ops · applyOps · eq)
    const bytes = new TextEncoder().encode(now || "").length;
    if (!saved) return { mode: "put", bytes, why: "저장본 없음" };
    if (saved === now) return { mode: "none", bytes, why: "같음" };
    if (opt.struct && opt.struct.length) return { mode: "put", bytes, why: "구조 작업" };
    if (/"kind"\s*:\s*"page"/.test((now || "").slice(0, 400))) return { mode: "put", bytes, why: "페이지 문서" };
    if (bytes < (opt.minBytes ?? 200000)) return { mode: "put", bytes, why: "작은 문서" };
    let a, b; try { a = oP(saved); b = oP(now); } catch (e) { return { mode: "put", bytes, why: "읽기 실패" }; }
    const list = M.ops(a, b);
    if (!list.length) return { mode: "none", bytes, why: "같음" };
    if (list.length > (opt.maxOps ?? 200)) return { mode: "put", bytes, why: `작업 ${list.length}개` };
    if (!M.eq(M.applyOps(a, list).doc, b)) return { mode: "put", bytes, why: "작업으로 같아지지 않음" };
    return { mode: "ops", ops: list, bytes, why: `작업 ${list.length}개` };
  };
  const pairs = [];
  const s0 = sheetDoc(), s1 = oP(J(s0)); s1.sheets[1].cells.A5 = { v: 99 }; delete s1.sheets[2].cells.A7; s1.sheets[0].cols.B = 120; s1.title = "새 제목";
  pairs.push([J(s0), J(s1)]);
  const s2 = oP(J(s0)); s2.sheets.push({ id: "t09", name: "새 탭", cells: { A1: 1 } }); s2.sheets.reverse(); pairs.push([J(s0), J(s2)]);
  const s3 = oP(J(s0)); for (let i = 0; i < 300; i++) s3.sheets[0].cells["B" + i] = i; pairs.push([J(s0), J(s3)]);  // 작업 300개 → put
  const s4 = oP(J(s0)); s4.sheets.push(oP(J(s4.sheets[0]))); pairs.push([J(s0), J(s4)]);  // 같은 id 둘 → 작업으로 같아지지 않음
  const p0 = slideDoc(), p1 = oP(J(p0)); p1.slides[3].elements[2].x = 999; p1.slides[5].elements.pop(); p1.slides.splice(7, 0, { id: "new", elements: [] }); pairs.push([J(p0), J(p1)]);
  pairs.push([J(s0), J(s0)], [null, J(s0)], ["{\"a\":1}", "{\"a\":2}"], [J(s0), "{깨짐"], ["null", J(s1)], ["[1,2]", J(s1)]);
  const got = [], want = [], takes = [];
  for (const [a, b] of pairs) {
    got.push(J(M.planSave(a, b))); want.push(J(refPlan(a, b)));
    const t = M.take(b); takes.push(t === null ? null : J(t) === b);
  }
  eq("planSave - 큰 시트(칸 · 열 · 제목 · 탭 더함 · 순서) · 작업 많음 · 같은 id 둘 · 덱 · 같음 · 저장본 없음 · 작은 문서 · 깨진 글 · 객체 아님 - 결과(작업 · 이유 · 바이트) = 전", got, want);
  eq("take - 작업을 계산한 경우만 지금 문서 객체(= JSON.parse(now) · planSave 가 고치지 않음) · 아니면 null", takes, [true, true, true, true, true, null, null, null, null, true, true]);
  M.planSave(pairs[0][0], pairs[0][1]);
  eq("take - 한 번만 꺼낸다 · 다른 글이면 null(비운다)", [M.take(pairs[0][0]), M.take(pairs[0][1])], [null, null]);
  const sv = pairs[0][0]; M.planSave(sv, pairs[0][1]);
  eq("planSave - 입력 글은 그대로(저장본 글을 다시 읽어도 같다)", [sv === J(s0), J(oP(sv)) === J(s0)], [true, true]);
  M.take("");
}

// ---- 저장 한 주기 - 세 편집기 꼴(시트 savedBody + 작업 저장 · 덱 작업 저장 · 페이지 PUT · 기본 PUT) - 저장본 · 보낸 본문 · dirty 가 전과 같다
const UP = "2026-12-22T12:00:00";
function setup(deck, kind, reply, opt = {}) {
  const S = { deck, version: "v1", dirty: true, saving: false, conflict: false, struct: [] };
  S.savedJson = opt.saved || J(deck);
  const sent = [];
  const api = async (method, url, body) => { sent.push([method, url, J(body)]); if (opt.during) { await tick(5); opt.during(S); } return typeof reply === "function" ? reply(method, body) : reply; };
  const o = { state: S, api, setStatus: () => {}, banner: () => {}, toast: () => {}, id: () => "d", json: () => JSON.stringify(S.deck), delay: 1e7 };  // 다시 예약된 저장은 돌지 않게(뒤 사례의 호출 수 세기에 섞이지 않게)
  if (kind === "sheet") { o.savedBody = true; o.send = async (body, force) => { let r = force ? null : await M.trySaveOps(api, "d", S.version, S.savedJson, body, { struct: [] }); if (!r) r = await api("PUT", "/api/deck/d", oP(body)); return r; }; }
  if (kind === "slide") o.send = async (body, force) => { let r = force ? null : await M.trySaveOps(api, "d", S.version, S.savedJson, body); if (!r) r = await api("PUT", "/api/deck/d", oP(body)); return r; };
  if (kind === "page") o.send = async (body) => api("PUT", "/api/deck/d", oP(body));
  if (opt.mergedDeck) o.mergedDeck = opt.mergedDeck;
  return { S, sent, sv: D.saver(o) };
}
const okOps = (up) => (method, body) => (method === "POST" ? { ok: true, status: 200, data: { ok: true, version: "v2", ...(up ? { updated: up } : {}), applied: (body.ops || []).length, dropped: [] } } : { ok: true, status: 200, data: { version: "v2", ...(up ? { updated: up } : {}) } });
/** 고치기 전 저장기의 저장본 - 같으면(더 안 고침 · savedBody 아님) 지금 문서, 아니면 보낸 글 + updated */
const refSaved = (kind, body, deckAfter, up, same) => { if (same && kind !== "sheet") return J(deckAfter); const d = oP(body); if (up) d.updated = up; return J(d); };
(async () => {
  const rows = [];
  const scen = [
    ["sheet", "작업 저장 · 그대로", () => sheetDoc(), okOps(UP)],
    ["sheet", "작업 저장 · 저장 중 더 고침", () => sheetDoc(), okOps(UP), { during: (S) => { S.deck.sheets[0].cells.A3 = { v: "또" }; } }],
    ["sheet", "응답에 updated 없음", () => sheetDoc(), okOps(null)],
    ["sheet", "updated 키 없는 문서", () => sheetDoc("none"), okOps(UP)],
    ["sheet", "updated 가 sheets 뒤(전처럼 직렬화)", () => sheetDoc("late"), okOps(UP)],
    ["sheet", "작은 문서 PUT", () => ({ id: "s", kind: "sheet", updated: "u", sheets: [{ id: "t", cells: { A1: 1 } }] }), okOps(UP)],
    ["slide", "작업 저장 · 그대로", () => slideDoc(), okOps(UP)],
    ["slide", "작업 저장 · 저장 중 더 고침", () => slideDoc(), okOps(UP), { during: (S) => { S.deck.slides[0].title = "또"; } }],
    ["slide", "작은 덱 PUT", () => ({ id: "p", updated: "u", slides: [{ id: "s", elements: [] }] }), okOps(UP)],
    ["page", "PUT · 그대로", () => ({ id: "g", kind: "page", updated: "u", blocks: [{ t: "글" }] }), okOps(UP)],
    ["page", "PUT · 저장 중 더 고침", () => ({ id: "g", kind: "page", updated: "u", blocks: [{ t: "글" }] }), okOps(UP), { during: (S) => { S.deck.blocks.push({ t: "또" }); } }],
    ["base", "기본 PUT(send 없음)", () => ({ id: "b", updated: "u", slides: [] }), okOps(UP)],
  ];
  for (const [kind, name, mk, reply, opt] of scen) {
    const deck = mk(), saved0 = J(deck);
    if (kind === "page") deck.blocks[0].t = "고침"; else if (deck.sheets) deck.sheets[deck.sheets.length - 1].cells.A9 = { v: "고침" }; else if (deck.slides.length) deck.slides[0].title = "고침"; else deck.title = "고침";
    const { S, sent, sv } = setup(deck, kind, reply, { saved: saved0, ...(opt || {}) });
    const body = J(S.deck);
    await sv.save();
    const up = (reply("POST", {}).data || {}).updated;
    const want = refSaved(kind, body, S.deck, up, !opt || !opt.during);
    const sentOk = sent.length === 1 && (sent[0][0] === "PUT" ? sent[0][2] === body : J(oP(sent[0][2]).ops) === J(M.ops(oP(saved0), oP(body))));
    rows.push([`${kind} ${name}`, S.savedJson === want, sentOk, S.dirty === (J(S.deck) !== want), !!(opt && opt.during) === S.dirty]);
  }
  eq("저장 한 주기 - 저장본(바이트) · 보낸 본문/작업 · dirty 가 전 규칙과 같다 · 저장 중 더 고친 경우만 dirty", rows.filter((r) => !(r[1] && r[2] && r[3] && r[4])).map((r) => r[0]), []);
  {  // 합쳐진 응답(작업 저장 stale · 병합 PUT) - 저장본 = 서버 결과(그대로)
    const deck = sheetDoc(), saved0 = J(deck); deck.sheets[0].cells.A1 = { v: "내 값" };
    const theirs = oP(J(deck)); theirs.sheets[2].cells.A2 = { v: "남의 값" }; theirs.updated = UP;
    const { S, sv } = setup(deck, "sheet", (m) => (m === "POST" ? { ok: true, status: 200, data: { ok: true, version: "v3", updated: UP, deck: theirs, stale: true, applied: 1, dropped: [] } } : { ok: false, status: 500 }), { saved: saved0 });
    await sv.save();
    eq("합쳐진 응답 - 저장본 = JSON.stringify(서버 결과) · 화면 문서 = 결과", [S.savedJson === J(theirs), S.deck.sheets[2].cells.A2.v, S.dirty], [true, "남의 값", false]);
  }
  // ---- 큰 JSON 호출 수(100KB 넘는 것) - 시트 작업 저장 한 주기
  {
    const deck = sheetDoc(), saved0 = J(deck); deck.sheets[1].cells.A9 = { v: "고침" };
    const { S, sv } = setup(deck, "sheet", okOps(UP), { saved: saved0 });
    const big = { S: 0, P: 0 };
    JSON.stringify = function (...a) { const r = oS.apply(JSON, a); if (r && r.length > 100000) big.S++; return r; };
    JSON.parse = function (...a) { if (typeof a[0] === "string" && a[0].length > 100000) big.P++; return oP.apply(JSON, a); };
    try { await sv.save(); } finally { JSON.stringify = oS; JSON.parse = oP; }
    eq("큰 JSON 호출 - 시트 작업 저장 한 주기: stringify 2(보낼 글 · dirty 확인) · parse 2(planSave 저장본 · 지금 문서) - 전 4 · 4", [big, S.dirty, S.savedJson === J(S.deck)], [{ S: 2, P: 2 }, false, true]);
  }
  {
    const deck = slideDoc(), saved0 = J(deck); deck.slides[1].title = "고침";
    const { S, sv } = setup(deck, "slide", okOps(UP), { saved: saved0 });
    const big = { S: 0, P: 0 };
    JSON.stringify = function (...a) { const r = oS.apply(JSON, a); if (r && r.length > 100000) big.S++; return r; };
    JSON.parse = function (...a) { if (typeof a[0] === "string" && a[0].length > 100000) big.P++; return oP.apply(JSON, a); };
    try { await sv.save(); } finally { JSON.stringify = oS; JSON.parse = oP; }
    eq("큰 JSON 호출 - 덱 작업 저장 한 주기: stringify 3(보낼 글 · 같은가 · dirty 확인) · parse 2 - 전 5 · 3", [big, S.dirty, S.savedJson === J(S.deck)], [{ S: 3, P: 2 }, false, true]);
  }
  console.log(`${n - bad}/${n} 통과`);
  process.exit(bad ? 1 : 0);
})();
