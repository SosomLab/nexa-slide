// 요청 단계 줄(nexa-reqstage.js) 검사 - 상태 문구 전부 · 옛 항목(새 칸 없음) · A 의 history 복원 · 음수 시간 · 이스케이프 · 타이머 글 · 영어 표시
//   + 세션 상태 변화 판정(wsession.js render)과 카드 연결(nexa-requests.js cardHtml · 다시 열기 flush). 브라우저 · 서버 없음.   node studio/tests/nexa_reqstage_check.js
"use strict";
const fs = require("fs"), path = require("path"), vm = require("vm");
const STUDIO = path.join(__dirname, "..");
const read = (f) => fs.readFileSync(path.join(STUDIO, f), "utf8");
let n = 0, bad = 0;
const ok = (name, c, detail) => { n++; if (!c) bad++; console.log(`${c ? "PASS" : "FAIL"} ${name}${c ? "" : " :: " + JSON.stringify(detail)}`); };
const eq = (name, got, want) => ok(name, JSON.stringify(got) === JSON.stringify(want), { got, want });

let intervals = 0;
const docHandlers = {};
const win = { console, setTimeout, setInterval: () => ++intervals,
  addEventListener() {}, location: { search: "?lang=en" }, navigator: { language: "ko" }, localStorage: { getItem: () => null, setItem() {} }, URLSearchParams, MutationObserver: class { observe() {} }, CustomEvent: class {},
  confirm() {}, prompt() {}, alert() {},
  document: { body: null, hidden: false, documentElement: {}, querySelector: () => null, querySelectorAll: () => [], addEventListener: (t, f) => { (docHandlers[t] = docHandlers[t] || []).push(f); } } };
win.window = win; vm.createContext(win);
const load = (f) => vm.runInContext(read(f), win, { filename: f });
load("nexa-reqstage.js");
const R = win.NexaReqStage;

const T0 = "2026-12-29T10:00:00", NOW = Date.parse(T0), at = (s) => { const d = new Date(NOW + s * 1000), p = (v) => String(v).padStart(2, "0"); return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}T${p(d.getHours())}:${p(d.getMinutes())}:${p(d.getSeconds())}`; };
const WEB = { connected: true, kind: "web", state: "ready", busy: false }, BUSY = { ...WEB, state: "running", busy: true }, OFF = { connected: false };
const B = (x, session = WEB) => R.stageModel({ created: at(-100), ...x }, { now: NOW, kind: "B", session });
const A = (x, session = WEB) => R.stageModel({ created: at(-100), ...x }, { now: NOW, kind: "A", session });
const states = (m) => m.steps.map((s) => s.state).join(" "), deltas = (m) => m.steps.map((s) => (s.delta === null ? null : s.delta / 1000));

// ---- 경과 글
eq("경과 - 초 · 분 · 시간 · 일 · 음수", [0, 59e3, 60e3, 72e3, 3600e3, 7500e3, 273600e3, -5e3].map(R.dur), ["0초", "59초", "1분", "1분 12초", "1시간", "2시간 5분", "3일 4시간", "0초"]);

// ---- 상태 문구(B)
let m = B({ status: "draft" });
eq("초안", [m.stage, m.headline, m.since, states(m)], ["draft", "초안 · 아직 보내지 않음", null, "todo todo todo todo"]);
m = B({ status: "open", sentAt: at(-12) }, OFF);
eq("대기 · 세션 없음", [m.headline, m.since, states(m)], ["세션 없음 · 연결되면 전달됩니다", null, "now todo todo todo"]);
m = B({ status: "open", sentAt: at(-12) }, BUSY);
eq("대기 · 세션이 다른 일", [m.headline, m.since], ["앞 요청 처리 중 · 대기 12초", NOW - 12e3]);
m = B({ status: "open", sentAt: at(-12) });
eq("대기 · 전달 전(보낸 시각부터 - 초안을 만든 때가 아니다)", m.headline, "전달 대기 12초");
eq("대기 · 세션 상태를 아직 모름 = '세션 없음'이라고 쓰지 않는다", B({ status: "open", sentAt: at(-3) }, null).headline, "전달 대기 3초");
m = B({ status: "open", sentAt: at(-12), deliveredAt: at(-10), deliveredTo: { kind: "manual", label: "Claude Code" } });
eq("전달됨(수동)", [m.stage, m.headline, states(m), deltas(m)], ["delivered", "전달됨 · Claude Code가 읽는 중 10초", "done now todo todo", [null, 2, null, null]]);
eq("전달됨(웹) - 받침 있으면 '이'", B({ status: "open", deliveredAt: at(-1), deliveredTo: { kind: "web", label: "web:claude" } }).headline, "전달됨 · 웹 세션이 읽는 중 1초");
m = B({ status: "open", reply: "어느 표인가요?", updated: at(-5) });
eq("되물음(B) - 끝나지 않은 요청의 답", [m.stage, m.headline, m.since, states(m)], ["asked", "답을 기다리는 중", null, "done done now todo"]);
eq("되물음(B) - 전달 뒤 착수 없이 답만", B({ status: "open", reply: "?", deliveredAt: at(-9), updated: at(-5) }).stage, "asked");
eq("다시 열어 다시 전달된 것 - 옛 답이 있어도 '전달됨'", B({ status: "open", reply: "끝냈습니다", updated: at(-9), deliveredAt: at(-5) }).stage, "delivered");
eq("다시 연 요청의 대기는 다시 연 때부터", B({ status: "open", created: at(-9000), sentAt: at(-9000), updated: at(-4) }).headline, "전달 대기 4초");
m = B({ status: "working", sentAt: at(-75), deliveredAt: at(-73), startedAt: at(-72), updated: at(-72), live: { text: "검사 중", step: 2, total: 3, t: at(-7), by: "s" } });
eq("처리 중 + 진행 글", [m.headline, m.sub, m.progress, m.signal, m.warn, states(m), deltas(m)], ["처리 중 1분 12초", "검사 중", { step: 2, total: 3, pct: 67 }, NOW - 7e3, false, "done done now todo", [null, 2, 1, null]]);
m = B({ status: "working", startedAt: at(-301) });
eq("처리 중 · 신호 5분 넘음 - 색만(문구는 그대로 '마지막 신호')", [m.warn, m.signal, /멈/.test(R.stageHtml({ status: "working", startedAt: at(-301) }, { now: NOW }))], [true, NOW - 301e3, false]);
eq("처리 중 · 딱 5분은 아직", B({ status: "working", startedAt: at(-300) }).warn, false);
eq("처리 중 · 오래 걸려도 진행 글이 새로우면 괜찮다", B({ status: "working", startedAt: at(-900), live: { text: "x", t: at(-20) } }).warn, false);
m = B({ status: "done", sentAt: at(-100), deliveredAt: at(-98), startedAt: at(-72), doneAt: at(0) });
eq("완료 - 총 소요 · 구간 · 흐르지 않음", [m.headline, m.since, m.signal, states(m), deltas(m)], ["접수 → 완료 1분 40초", null, null, "done done done done", [null, 2, 26, 72]]);

// ---- 도구 신호(live.act) · 수동 세션의 활동(hook) · 엔진 요청으로 넘긴 것
const ACT = { name: "Bash", summary: "python3 nexa.py save_deck <d> · 완료", t: at(-2) };
m = B({ status: "working", startedAt: at(-900), live: { text: "", step: null, total: null, t: at(-2), act: ACT } });
eq("도구 신호 - 글이 없으면 도구 이름 · 요약, 신호는 live.t", [m.sub, m.act, m.signal, m.warn, m.progress], ["", "Bash · python3 nexa.py save_deck <d> · 완료", NOW - 2e3, false, null]);
eq("세션이 적은 글이 먼저", [B({ status: "working", startedAt: at(-9), live: { text: "검사 중", t: at(-2), act: ACT } })].map((x) => [x.sub, x.act]), [["검사 중", ""]]);
eq("도구 신호 - 아직 open(전달됨)인 요청에도", B({ status: "open", sentAt: at(-9), deliveredAt: at(-8), live: { text: "", t: at(-2), act: ACT } }).act.slice(0, 4), "Bash");
const actHtml = R.stageHtml({ status: "working", startedAt: at(-9), live: { text: "", t: at(-2), act: ACT } }, { now: NOW });
ok("도구 신호 HTML - 흐리게(act) · code(번역하지 않음) · 이스케이프", /class="nxst-sub act"><code title="Bash · [^"]*&lt;d&gt;/.test(actHtml) && !/<d>/.test(actHtml), actHtml);
const HOOK = (hook) => ({ connected: true, kind: "manual", busy: true, hook }), OLDW = { status: "working", startedAt: at(-900) };
eq("수동 세션 작업 중 - 오래된 신호여도 색을 안 바꾼다", [B(OLDW, HOOK("busy")).warn, B(OLDW, HOOK("busy")).busy], [false, true]);
eq("훅 없음 · 대기 · 모름 · 연결 끊김 - 지금 그대로 5분 색", [HOOK(undefined), HOOK("idle"), HOOK("unknown"), { ...HOOK("busy"), connected: false }].map((s) => B(OLDW, s).warn), [true, true, true, true]);
const busyHtml = R.stageHtml(OLDW, { now: NOW, kind: "B", session: HOOK("busy") });
ok("수동 세션 작업 중 HTML - '세션 작업 중' · 타이머가 색을 바꾸지 않게 data-warn 없음", /마지막 신호 15분 전 · 세션 작업 중</.test(busyHtml) && !/data-warn/.test(busyHtml), busyHtml);
const ENG = { status: "open", engineRequest: 12, reply: "엔진 요청 #12 으로 넘김", sentAt: at(-90), askedAt: at(-5), updated: at(-5) };
m = B(ENG);
eq("엔진 요청으로 넘긴 것", [m.stage, m.headline, states(m)], ["engine", "엔진 반영 대기 · 서버 작업 #12", "done done now todo"]);
eq("처리됨(적용 전)은 아직 대기", B({ ...ENG, engineNote: "엔진 요청 #12 처리됨 - 운영 서버에 적용(재시작)되면 다시 처리합니다." }).stage, "engine");
eq("거절 · 적용 뒤의 되물음은 보통 되물음 · 앞 번호의 알림은 상관없다", ["엔진 요청 #12 거절됨 - 이유", "엔진 요청 #12 적용됨 - 다시 처리합니다.", "엔진 요청 #1 적용됨 - 다시 처리합니다."].map((engineNote) => B({ ...ENG, engineNote }).stage), ["asked", "asked", "engine"]);
eq("적용되어 다시 열린 것은 전달 대기 · 전달됨", [B({ ...ENG, askedAt: undefined }).stage, B({ ...ENG, askedAt: undefined, deliveredAt: at(-1) }).stage], ["received", "delivered"]);

// ---- 다시 열기 · 되물음(새 칸)
m = B({ status: "working", created: at(-9000), sentAt: at(-9000), reopenedAt: at(-50), deliveredAt: at(-40), startedAt: at(-30) });
eq("다시 연 요청(B) - 구간은 다시 연 때부터", [m.steps[0].t, deltas(m)], [at(-50), [null, 10, 10, null]]);
eq("다시 연 요청(B) - 총 소요도", B({ status: "done", created: at(-9000), sentAt: at(-9000), reopenedAt: at(-50), doneAt: at(0) }).headline, "접수 → 완료 50초");
eq("다시 연 요청(A)", A({ status: "done", created: at(-9000), reopenedAt: at(-50), doneAt: at(0) }).headline, "접수 → 완료 50초");
eq("접수 = 가장 늦은 값(다시 연 뒤 보낸 시각이 더 늦으면 그것)", B({ status: "done", created: at(-90), sentAt: at(-20), reopenedAt: at(-50), doneAt: at(0) }).headline, "접수 → 완료 20초");
eq("다시 연 요청에 옛 답이 있어도 되물음이 아니다", B({ status: "open", reply: "끝냈습니다", reopenedAt: at(-4), updated: at(-4) }).headline, "전달 대기 4초");
eq("되물음(askedAt) - 다시 전달된 뒤에도", [B({ status: "open", reply: "?", sentAt: at(-90), askedAt: at(-5), updated: at(-5) }).stage, B({ status: "open", reply: "?", sentAt: at(-90), askedAt: at(-5), updated: at(-5), deliveredAt: at(-1) }).stage], ["asked", "asked"]);
eq("다시 연 적이 있는 요청의 되물음", B({ status: "open", reply: "?", reopenedAt: at(-50), askedAt: at(-5) }).stage, "asked");
eq("새 항목의 답은 askedAt 이 없으면 되물음이 아니다(방치 사유 · 이미 답한 질문)", B({ status: "open", reply: "세션이 처리하지 못했습니다", sentAt: at(-90), updated: at(-5) }).stage, "received");
eq("착수한 뒤에는 되물음이 아니다", B({ status: "working", askedAt: at(-5), startedAt: at(-2) }).stage, "working");

// ---- 옛 항목(새 칸 없음)
eq("옛 B 대기", B({ status: "open" }).headline, "전달 대기 1분 40초");
m = B({ status: "working", updated: at(-30) });
eq("옛 B 처리 중 - 마지막 갱신 = 착수, 전달 시각은 비움", [m.headline, states(m), deltas(m)], ["처리 중 30초", "done done now todo", [null, null, 70, null]]);
m = B({ status: "done", updated: at(-40) });
eq("옛 B 완료", [m.headline, states(m), m.steps[2].t], ["접수 → 완료 1분", "done done done done", null]);
eq("시각이 하나도 없음", [R.stageModel({}, { now: NOW, session: WEB }).headline, R.stageModel({ status: "done" }, { now: NOW }).headline, R.stageModel(null, { now: NOW, session: OFF }).stage, R.stageModel({ status: "open", created: "이상한 값" }, { now: NOW, session: WEB }).since], ["전달 대기", "완료", "received", null]);

// ---- A - history 복원
const H = (...a) => a.map(([t, status]) => ({ t: at(t), status, by: "x" }));
m = A({ status: "triage", history: H([-100, "triage"]) });
eq("A 승인 대기", [m.headline, states(m)], ["승인 대기 1분 40초", "now todo todo todo"]);
eq("A 승인 뒤 대기는 승인한 때부터", A({ status: "open", history: H([-100, "triage"], [-8, "open"]) }).headline, "전달 대기 8초");
eq("A 세션 없음", A({ status: "open", history: H([-8, "open"]) }, R.engineSession({ state: "off" }, 0)).headline, "세션 없음 · 연결되면 전달됩니다");
eq("A 앞 요청 처리 중", A({ status: "open", history: H([-8, "open"]) }, R.engineSession({ state: "manual" }, 1)).headline, "앞 요청 처리 중 · 대기 8초");
m = A({ status: "working", history: H([-100, "open"], [-60, "working"]) });
eq("A 처리 중 - history 의 착수", [m.headline, deltas(m)], ["처리 중 1분", [null, null, 40, null]]);
m = A({ status: "open", awaiting: true, reply: "?", history: H([-100, "open"], [-60, "working"], [-20, "open"]) });
eq("A 되물음(awaiting)", [m.stage, m.headline, m.steps[2].t], ["asked", "답을 기다리는 중", at(-60)]);
eq("A 는 답이 있어도 awaiting 이 아니면 되물음이 아니다", A({ status: "open", reply: "이전 답", history: H([-8, "open"]) }).stage, "received");
m = A({ status: "applied", updated: at(0), history: H([-100, "open"], [-90, "working"], [-10, "done"], [0, "applied"]) });
eq("A 적용됨 - 완료 시각은 done", [m.stage, m.headline, deltas(m)], ["done", "접수 → 완료 1분 30초", [null, null, 10, 80]]);
m = A({ status: "rejected", history: H([-100, "triage"], [-40, "rejected"]) });
eq("A 착수 없이 거절", [m.stage, m.headline, states(m), m.steps[3].label], ["rejected", "접수 → 거절 1분", "done todo todo done", "거절"]);
m = A({ status: "working", created: at(-9000), history: H([-9000, "open"], [-8900, "working"], [-8000, "done"], [-50, "open"], [-30, "working"]) });
eq("A 다시 열린 요청 - 이번 차례만", [m.steps[0].t, m.headline, deltas(m)], [at(-50), "처리 중 30초", [null, null, 20, null]]);
eq("A 새 칸이 history 보다 먼저", A({ status: "working", startedAt: at(-10), history: H([-100, "open"], [-60, "working"]) }).headline, "처리 중 10초");

// ---- 어긋난 시계
m = B({ status: "done", created: at(0), deliveredAt: at(-3), startedAt: at(-5), doneAt: at(-9) });
eq("음수 소요는 0", [m.headline, deltas(m)], ["접수 → 완료 0초", [null, 0, 0, 0]]);
eq("미래 시각", B({ status: "working", startedAt: at(30) }).headline, "처리 중 0초");

// ---- HTML
const evil = R.stageHtml({ status: "working", startedAt: at(-1), live: { text: '<img src=x onerror="a">', step: '"><b>', total: 3, t: at(-1) } }, { now: NOW });
ok("진행 글 · 단계 이스케이프", !/<img|"><b>/.test(evil) && /&lt;img/.test(evil), evil);
const evil2 = R.stageHtml({ status: "open", deliveredAt: at(-1), deliveredTo: { kind: "manual", label: '"><script>' } }, { now: NOW });
ok("세션 이름 이스케이프(글 · data-pre)", !/<script/.test(evil2), evil2);
ok("끝난 요청에는 흐르는 요소가 없다", !/data-since/.test(R.stageHtml({ status: "done", created: at(-9), doneAt: at(0) }, { now: NOW })));

// ---- 타이머
{
  const el = (d, text) => ({ dataset: d, writes: 0, _t: text, get textContent() { return this._t; }, set textContent(v) { this._t = v; this.writes++; }, cls: null, classList: { toggle(c, v) { e2.cls = v; } } });
  const e1 = el({ since: String(NOW - 5e3), pre: "처리 중", post: "" }, "처리 중 5초"), e2 = el({ since: String(NOW - 299e3), pre: "마지막 신호", post: " 전", warn: "300000" }, "");
  const doc = { querySelectorAll: () => [e1, e2] };
  R.tick(doc, NOW); R.tick(doc, NOW + 400);
  eq("같은 글이면 다시 쓰지 않는다", [e1.writes, e2.textContent, e2.cls], [0, "마지막 신호 4분 59초 전", false]);
  R.tick(doc, NOW + 2000);
  eq("흐른 뒤 - 글 · 오래된 신호의 색", [e1.textContent, e1.writes, e2.textContent, e2.cls], ["처리 중 7초", 1, "마지막 신호 5분 1초 전", true]);
  R.startTicker(); R.startTicker();
  eq("타이머는 하나", intervals, 1);
}

// ---- 영어 표시(시작 페이지 · 슬라이드 편집기) - 단계 줄에 한글이 남지 않는다
for (const f of fs.readdirSync(path.join(STUDIO, "i18n")).filter((x) => x.endsWith(".js")).sort((a, b) => a.length - b.length)) load("i18n/" + f);
load("i18n.js");
{
  const t = win.I18N.t, left = [];
  const items = [[{ status: "draft" }], [{ status: "open", sentAt: at(-72) }, WEB], [{ status: "open", sentAt: at(-72) }, BUSY], [{ status: "open" }, OFF], [{ status: "triage" }, WEB], [{ status: "open", reply: "x" }, WEB],
    [{ status: "open", deliveredAt: at(-4), deliveredTo: { kind: "web" } }, WEB], [{ status: "open", deliveredAt: at(-4), deliveredTo: { kind: "manual", label: "Claude Code" } }, WEB], [{ status: "open", deliveredAt: at(-4) }, WEB],
    [{ status: "working", startedAt: at(-7500) }, WEB], [{ status: "done", doneAt: at(0) }], [{ status: "rejected", updated: at(0) }],
    [ENG, WEB], [OLDW, HOOK("busy")]];
  for (const [x, session] of items) {
    const html = R.stageHtml({ created: at(-100), ...x }, { now: NOW, kind: "B", session });
    for (const [, a, b] of html.matchAll(/title="([^"]*)"|>([^<]+)</g)) { const s = a || b; if (s && /[가-힣]/.test(t(s))) left.push([s, t(s)]); }
  }
  if (/[가-힣]/.test(t("처리 중 2건"))) left.push(["처리 중 2건", t("처리 중 2건")]);
  eq("영어로 모두 바뀐다", left, []);
  eq("영어 표본", [t("앞 요청 처리 중 · 대기 1분 12초"), t("전달됨 · 웹 세션이 읽는 중 4초"), t("접수 → 완료 1분 40초"), t("엔진 반영 대기 · 서버 작업 #12"), t("마지막 신호 15분 전 · 세션 작업 중")], ["Working on an earlier request · Waiting 1m 12s", "Delivered · Web session is reading 4s", "Received → Done 1m 40s", "Waiting for the engine change · Server work #12", "Last signal 15m ago · session is working"]);
  eq("경과 패턴이 다른 화면의 글을 건드리지 않는다", [t("12초"), t("1분 12초"), t("2시간 5분")], ["12초", "1분 12초", "2시간 5분"]);
}

// ---- 세션 상태 변화 판정(wsession.js) · 카드 연결(nexa-requests.js)
load("wsession.js"); load("nexa-requests.js");
(async () => {
  const seen = [], posts = [];
  const esc = (s) => String(s == null ? "" : s).replace(/</g, "&lt;");
  const api = async (method, url, body) => { if (method === "POST") posts.push([url, body && body.action]); return { ok: true, data: /requests/.test(url) ? LIST : {} }; };
  const SESS = win.NexaSession.create({ api, toast() {}, openMenu() {}, esc, deckId: () => "d", onChange: (s, changed, who) => seen.push([changed, who]) });
  const st = (x) => ({ connected: true, kind: "web", agent: "claude", state: "ready", turn: 1, working: 0, open: 0, ...x }), last = () => seen[seen.length - 1];
  SESS.render(st(), null); eq("첫 상태 = 바뀜", last(), [true, true]);
  SESS.render(st({ age: 3, last_seen: "x" }), null); eq("확인 시각만 다름 = 안 바뀜", last(), [false, false]);
  SESS.render(st({ state: "running" }), null); eq("ready → running = 바뀜(연결은 그대로)", last(), [true, false]);
  SESS.render(st({ state: "running", turn: 2 }), null); eq("턴 = 바뀜", last(), [true, false]);
  SESS.render(st({ state: "running", turn: 2, working: 1 }), null); eq("처리 중 건수 = 바뀜", last(), [true, false]);
  SESS.render(st({ kind: "manual", state: undefined, turn: undefined }), { watcher: { state: "busy" } }); eq("종류 = 바뀜", last(), [true, false]);
  SESS.render(st({ kind: "manual", state: undefined, turn: undefined })); eq("활동 없이 부르면 앞의 활동을 둔다", [last(), !!SESS.activity()], [[false, false], true]);
  SESS.render({ connected: false }, null); eq("끊김 = 바뀜(연결)", last(), [true, true]);

  const LIST = [{ id: "r1", status: "done", text: "글", created: at(-100), doneAt: at(0) }, { id: "r2", status: "open", text: "글2", created: at(-5) }];
  const RQ = win.NexaRequests.create({ api, toast() {}, esc, deckId: () => "d", session: SESS, getReqs: () => LIST, setReqs() {}, target: { key: (r) => r.slide, current: () => "", label: () => "대상", num: () => 1, scope: "슬라이드", goto() {} } });
  const card = RQ.cardHtml(LIST[1], 0, true);
  ok("카드에 단계 줄 · 옛 시각 줄은 없음", /class="nxst s-received"/.test(card) && /세션 없음 · 연결되면/.test(card) && !card.includes("↻") && !card.includes(LIST[1].created.replace("T", " ") + "</span>"), card);
  {
    SESS.render(st({ kind: "manual", state: undefined, working: 1 }), { watcher: { state: "busy" } });
    const w = { id: "r3", status: "working", text: "x", created: at(-9000), startedAt: at(-9000) }, manual = RQ.cardHtml(w, 0, true);
    SESS.render(st({ kind: "manual", state: undefined, working: 1 }), null); const none = RQ.cardHtml(w, 0, true);
    SESS.render(st({ working: 1 }), { watcher: { state: "busy" } }); const web = RQ.cardHtml(w, 0, true);
    eq("카드 - 수동 세션의 훅만 '세션 작업 중'(훅 없음 · 웹 세션은 아니다)", [manual, none, web].map((h) => h.includes("세션 작업 중")), [true, false, false]);
  }
  const btn = (rs, id) => ({ dataset: { rs }, closest: (q) => (q === ".req" ? { dataset: { rid: id } } : null) });
  const press = async (rs, id) => { posts.length = 0; const b = btn(rs, id); await RQ.click({ target: { closest: (q) => (q === "button, a" ? b : null) }, preventDefault() {} }); return posts.map((p) => p[0].split("/")[2]); };
  eq("[다시 열기] = 바꾸기 + 보내기 신호", await press("open", "r1"), ["requests", "flush"]);
  eq("[완료로 표시] 는 신호 없음", await press("done", "r2"), ["requests"]);

  // ---- 진행 메모(live)만 바뀌면 목록만 다시 읽는다 · 늦게 온 옛 목록은 버린다
  {
    const calls = []; let list = [], renders = 0, ver = { requests: "1", live: "0" }, gate = null, fail = false;
    const api2 = async (method, url) => {
      const k = url.split("/")[2]; calls.push(`${method} ${k}`);
      if (k === "version") return { ok: true, data: { ...ver } };
      const data = [{ id: "r1", status: "working", text: "글", mark: calls.length }];
      if (k === "requests" && gate) await gate;
      return k === "requests" ? { ok: !fail, data } : { ok: true, data: [] };
    };
    const Q = win.NexaRequests.create({ api: api2, toast() {}, esc, deckId: () => "d", getReqs: () => list, setReqs: (l) => { list = l; }, onChange: () => renders++, target: { key: () => "", current: () => "", label: () => "", num: () => 1, scope: "탭", goto() {} } });
    const sync = async (v) => { calls.length = 0; renders = 0; await Q.sync(v); return [calls.slice(), renders]; };
    await Q.load();
    eq("판이 그대로 - 아무것도 읽지 않음", await sync({ requests: "1", live: "0" }), [[], 0]);
    eq("옛 서버(live 없음) - 읽지 않음", await sync({ requests: "1" }), [[], 0]);
    eq("live 만 바뀜 - 요청 목록만 · 카드를 다시 그리지 않음", await sync({ requests: "1", live: "a" }), [["GET requests"], 0]);
    fail = true; await sync({ requests: "1", live: "b" }); fail = false;
    eq("읽기 실패 - 다음 확인 때 다시", (await sync({ requests: "1", live: "b" }))[0], ["GET requests"]);
    ver = { requests: "2", live: "c" };
    eq("요청 파일도 바뀜 - 통째로 한 번(live 를 또 읽지 않음)", [await sync({ ...ver }), await sync({ ...ver })], [[["GET version", "GET requests", "GET proposals"], 1], [[], 0]]);
    let open; gate = new Promise((r) => { open = r; });
    const slow = Q.sync({ requests: "2", live: "d" }); gate = null;
    await Q.post({ action: "update", id: "r1", status: "done" }); const after = list; open(); await slow;
    ok("그 사이 바꾼 목록을 늦게 온 옛 목록이 덮지 않는다", list === after, list);
  }

  // ---- 후속 입력칸 - 다시 그려도 글 · 포커스 · 커서가 남는다
  {
    const doc = win.document, body = {}; doc.body = body; doc.activeElement = body;
    const area = (rid) => { const e = { id: "fuText", value: "", selectionStart: 0, selectionEnd: 0, selectionDirection: "none", scrollTop: 0, dataset: {}, addEventListener() {}, closest: (q) => (q === ".req" ? { dataset: { rid } } : null),
      focus() { doc.activeElement = e; }, setSelectionRange(a, b, d) { e.selectionStart = a; e.selectionEnd = b; e.selectionDirection = d; } }; return e; };
    let box = null, fresh = null, fails = false; doc.querySelector = (q) => (q === "#fuText" ? box : null);
    const other = {}, LIST2 = [{ id: "r1", status: "open", text: "글" }];
    const Q = win.NexaRequests.create({ api: async () => (fails ? { ok: false, status: 500 } : { ok: true, data: LIST2 }), toast() {}, esc, deckId: () => "d", getReqs: () => LIST2, setReqs() {}, onChange: () => draw(), target: { key: () => "", current: () => "", label: () => "", num: () => 1, scope: "탭", goto() {} } });
    function draw() { Q.beforeRender(); if (doc.activeElement === box) doc.activeElement = body; fresh = Q.fu() ? area(Q.fu()) : null; box = fresh; Q.afterRender(); }
    Q.setFu("r1"); ok("입력칸을 열면 포커스", doc.activeElement === box && box.value === "");
    Object.assign(box, { value: "치던 글", selectionStart: 1, selectionEnd: 3, selectionDirection: "backward", scrollTop: 7 }); const before = box; draw();
    eq("다시 그린 뒤 글 · 커서 · 스크롤 · 포커스", [box !== before, box.value, box.selectionStart, box.selectionEnd, box.selectionDirection, box.scrollTop, doc.activeElement === box], [true, "치던 글", 1, 3, "backward", 7, true]);
    doc.activeElement = other; draw();
    eq("다른 칸에서 치는 중이면 포커스를 빼앗지 않는다", [box.value, doc.activeElement === other], ["치던 글", true]);
    fails = true; await Q.fuSend("r1"); eq("보내기 실패 - 글이 남는다", [Q.fu(), box.value], ["r1", "치던 글"]);
    fails = false; await Q.fuSend("r1"); eq("보낸 뒤 닫힘", [Q.fu(), box], [null, null]);
    Q.setFu("r1"); eq("다시 열면 빈 칸", [box.value, doc.activeElement === box], ["", true]);
    box.value = "r1 글"; Q.setFu("r2"); eq("다른 요청의 칸을 열면 앞의 글을 옮기지 않는다", box.value, "");
  }

  console.log(`\n${n - bad}/${n} 통과`);
  process.exit(bad ? 1 : 0);
})().catch((e) => { console.error(e); process.exit(1); });
