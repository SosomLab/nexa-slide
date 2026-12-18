// 댓글 공용 모듈(nexa-comments.js) 검사 - 순수 로직(core) + 가짜 어댑터로 공용 동작(새 댓글 · 답글 · 해결 · 삭제 · 표지 위치 호출 · reveal · 위치 없음 · 작성자 이름 · Ctrl+Alt+M).
// 브라우저 · 서버 없음. 가짜 어댑터는 시트 꼴(anchor = {cell}) - 슬라이드 아닌 화면이 같은 모듈에 붙을 자리를 본다.   node studio/tests/nexa_comments_check.js
"use strict";
const fs = require("fs"), path = require("path"), vm = require("vm");
let n = 0, bad = 0;
const ok = (name, c, detail) => { n++; if (!c) bad++; console.log(`${c ? "PASS" : "FAIL"} ${name}${c ? "" : " :: " + JSON.stringify(detail)}`); };
const tick = () => new Promise((r) => setTimeout(r, 0));

// ---- 가짜 브라우저(필요한 만큼만)
const store = new Map();
const docHandlers = [];
const win = {
  localStorage: { getItem: (k) => (store.has(k) ? store.get(k) : null), setItem: (k, v) => store.set(k, String(v)), removeItem: (k) => store.delete(k) },
  document: { activeElement: null, addEventListener: (t, f) => docHandlers.push([t, f]), querySelector: () => null },
  crypto: { getRandomValues: (a) => { for (let i = 0; i < a.length; i++) a[i] = Math.floor(Math.random() * 2 ** 32); return a; } },
  CSS: { escape: (s) => String(s) },
  NexaDialog: { prompt: async (q, d) => win._answer === undefined ? d : win._answer, confirm: async () => win._confirm !== false },
  setTimeout, console,
};
win.window = win;
vm.createContext(win);
vm.runInContext(fs.readFileSync(path.join(__dirname, "..", "nexa-comments.js"), "utf8"), win, { filename: "nexa-comments.js" });
const NC = win.NexaComments, C = NC.core;

// ---------------------------------------------------------------- 순수 로직
{
  let r = C.add([], { author: "김", text: "첫 댓글", anchor: { el: "e01", x: 10, y: 20 }, at: "2026-12-18T01:00:00.000Z", id: "c1" });
  ok("add - 스레드 하나", r.list.length === 1 && r.thread.id === "c1" && r.thread.author === "김" && r.thread.anchor.el === "e01");
  const r0 = C.add(r.list, { author: "김", text: "   ", anchor: {} });
  ok("add - 빈 글은 넣지 않는다", r0.list.length === 1 && r0.thread === null);
  r = C.add(r.list, { author: "Lee", text: "둘째", anchor: { x: 5, y: 600 }, at: "2026-12-18T00:00:00.000Z", id: "c2" });
  const rp = C.reply(r.list, "c1", { author: "Lee", text: "답", id: "r1", at: "2026-12-18T02:00:00.000Z" });
  ok("reply - 답글", rp.list[0].replies.length === 1 && rp.reply.id === "r1" && !r.list[0].replies, rp.list[0]);
  let l = C.edit(rp.list, "c1", "r1", "고친 답");
  ok("edit - 답글 고치기", l[0].replies[0].text === "고친 답");
  l = C.edit(l, "c1", null, "고친 첫 글");
  ok("edit - 첫 글 고치기 · 빈 글은 무시", l[0].text === "고친 첫 글" && C.edit(l, "c1", null, " ")[0].text === "고친 첫 글");
  l = C.resolve(l, "c1", true);
  ok("resolve - 해결", l[0].resolved === true && C.counts(l).open === 1 && C.counts(l).resolved === 1);
  ok("visible - 해결된 것 거르기", C.visible(l, false).length === 1 && C.visible(l, true).length === 2);
  ok("resolve - 다시 열기", !("resolved" in C.resolve(l, "c1", false)[0]));
  const s = C.sort(l, (a) => (a.y != null ? a.y : null));
  ok("sort - 자리 열쇠 순(y 20 → 600)", s.map((t) => t.id).join() === "c1,c2", s.map((t) => t.id));
  ok("sort - 열쇠 없으면 단 시각 순", C.sort(l, null).map((t) => t.id).join() === "c2,c1");
  ok("remove - 답글만", !C.remove(l, "c1", "r1")[0].replies && C.remove(l, "c1", "r1").length === 2);
  ok("remove - 스레드 통째", C.remove(l, "c1").map((t) => t.id).join() === "c2");
  const dirty = [{ id: "x", text: "가", author: "", at: "", junk: 1, replies: [{ text: "" }, { text: "답", foo: 2 }], anchor: { el: "e1", x: 1.23456 } }, null, { text: "" }, "문자열"];
  const cl = C.clean(dirty);
  ok("clean - 모르는 키 · 빈 글 · 잘못된 항목을 거른다", cl.length === 1 && !("junk" in cl[0]) && cl[0].replies.length === 1 && !("foo" in cl[0].replies[0]) && cl[0].author === "사용자" && cl[0].anchor.x === 1.23, cl);
  ok("clean - 입력을 고치지 않는다", dirty[0].junk === 1 && dirty[0].replies.length === 2);
  const now = Date.parse("2026-12-18T12:00:00Z");
  ok("ago", C.ago("2026-12-18T11:59:30Z", now) === "방금" && C.ago("2026-12-18T11:57:00Z", now) === "3분 전" && C.ago("2026-12-18T09:00:00Z", now) === "3시간 전" && C.ago("2026-12-16T12:00:00Z", now) === "2일 전" && C.ago("2026-11-01T12:00:00Z", now) === "11/1");
  ok("canEdit - 자기 글만", C.canEdit({ author: "김" }, "김") && !C.canEdit({ author: "김" }, "Lee") && !C.canEdit({ author: "김" }, ""));
}

// ---------------------------------------------------------------- 가짜 화면 + 가짜 어댑터(시트 꼴)
function fakeEl(name) {
  const h = { name, html: "", handlers: {}, dataset: {},
    set innerHTML(v) { this.html = v; }, get innerHTML() { return this.html; },
    addEventListener(t, f) { (this.handlers[t] = this.handlers[t] || []).push(f); },
    contains: () => false,
    querySelector(sel) { const m = /data-d="([^"]+)"/.exec(sel); if (m && this.html.includes(`data-d="${m[1]}"`)) return { value: "", focus() {}, setSelectionRange() {} }; const c = /data-t="([^"]+)"/.exec(sel); if (c && this.html.includes(`data-t="${c[1]}"`)) return { scrollIntoView() {} }; return null; },
    fire(t, e) { for (const f of this.handlers[t] || []) f(e); } };
  return h;
}
// 사건의 대상 - closest(선택자)가 [data-c] · .nx-cmt-card · .nx-cmt-item · textarea · .nx-cmt-mark 를 알아듣는다
function target({ c, t, r, d, value, mark, tag }) {
  const card = t ? { dataset: { t } } : null, item = { dataset: { r: r || "" } };
  return { tagName: tag || "BUTTON", value, checked: value, dataset: { c, d, t: mark ? t : undefined },
    closest(sel) { if (sel === "[data-c]") return c ? this : null; if (sel.startsWith(".nx-cmt-card")) return card; if (sel === ".nx-cmt-item") return item; if (sel === "textarea") return d ? this : null; if (sel === ".nx-cmt-mark") return mark ? this : null; return null; } };
}
const host = fakeEl("host"), layer = fakeEl("layer");
const DB = { threads: [], undo: 0, reveal: [], rect: 0, sel: { cell: "B3" }, open: null, panel: 0 };
const adapter = {
  list: () => DB.threads,
  save: (l) => { DB.threads = l; },
  undo: (fn) => { DB.undo++; fn(); },
  anchorFromSelection: () => DB.sel,
  anchorRect: (a) => { DB.rect++; if (a.gone) return null; return { x: (a.cell || "A1").charCodeAt(0) * 10, y: 30 }; },
  reveal: (a) => DB.reveal.push(a),
  label: (a) => (a.gone ? "?" : `Sheet1!${a.cell}`),
  scope: () => "Sheet1", layer: () => layer, scale: () => 2,
  order: (a) => a.cell || "",
  showPanel: () => { DB.panel++; }, onCount: (k) => { DB.open = k; },
};
(async () => {
  let hubUser = null;
  const api = async (m, p) => ({ ok: true, data: { user: hubUser ? { id: hubUser } : null } });
  const toasts = [];
  const CMT = NC.mount({ host, adapter, api, toast: (m) => toasts.push(m) });
  ok("mount - 빈 상태 글", host.html.includes("댓글이 없습니다") && host.html.includes("＋ 새 댓글"), host.html.slice(0, 200));

  // 새 댓글 - 지금 고른 셀 → draft → 글 → 달기(처음이면 이름을 묻고 저장)
  ok("create - 고른 것으로 draft", CMT.create() === true && host.html.includes('data-d="new"') && host.html.includes("Sheet1!B3") && DB.panel === 1);
  host.fire("input", { target: target({ d: "new", value: "셀 확인 부탁" }) });
  win._answer = "홍길동";
  host.fire("click", { target: target({ c: "post" }) });
  await tick(); await tick();
  ok("post - 저장 · 실행 취소 한 단계 · 처음 이름을 묻고 저장", DB.threads.length === 1 && DB.undo === 1 && DB.threads[0].author === "홍길동" && store.get("nexa-author") === "홍길동" && DB.threads[0].anchor.cell === "B3", DB);
  ok("onCount - 열린 댓글 수", DB.open === 1);
  const tid = DB.threads[0].id;
  ok("표지 - anchorRect 를 부르고 layer 에 1/배율로 그린다", DB.rect > 0 && layer.html.includes(`data-t="${tid}"`) && layer.html.includes("left:660px") && layer.html.includes("scale(0.5)"), layer.html);

  // 답글
  host.fire("input", { target: target({ d: "r:" + tid, value: "확인했습니다" }) });
  host.fire("click", { target: target({ c: "reply", t: tid }) });
  await tick();
  ok("reply - 답글 저장", DB.threads[0].replies && DB.threads[0].replies[0].text === "확인했습니다" && DB.undo === 2);

  // reveal
  host.fire("click", { target: target({ c: "go", t: tid }) });
  ok("go - adapter.reveal(anchor)", DB.reveal.length === 1 && DB.reveal[0].cell === "B3");

  // 해결 → 목록에서 숨김 · 표지도 숨김 → 해결된 댓글 보기
  host.fire("click", { target: target({ c: "resolve", t: tid }) });
  ok("resolve - 해결 · 목록 · 표지에서 숨김", DB.threads[0].resolved === true && !host.html.includes(`data-t="${tid}"`) && !layer.html.includes(tid) && DB.open === 0 && host.html.includes("해결되지 않은 댓글이 없습니다"));
  host.fire("change", { target: target({ c: "showres", value: true, tag: "INPUT" }) });
  ok("해결된 댓글 보기", host.html.includes(`data-t="${tid}"`) && host.html.includes("해결됨") && store.get("nexa-cmtResolved") === "1");
  host.fire("click", { target: target({ c: "reopen", t: tid }) });
  ok("reopen - 다시 열기", !DB.threads[0].resolved && DB.open === 1);

  // 표지 누르기 → 그 스레드에 초점
  layer.fire("click", { target: target({ mark: true, t: tid }), stopPropagation() {}, preventDefault() {} });
  ok("표지 클릭 - 패널의 그 스레드(on)", host.html.includes(`nx-cmt-card on" data-t="${tid}"`) || host.html.includes(`nx-cmt-card on`), host.html.slice(0, 120));

  // 카드 본문 누르기 → 그 스레드에 초점 + 그 자리로(reveal)
  const rv0 = DB.reveal.length;
  host.fire("click", { target: target({ t: tid, tag: "DIV" }) });
  ok("카드 본문 클릭 - 초점 + reveal", DB.reveal.length === rv0 + 1 && DB.reveal[rv0].cell === "B3" && host.html.includes(`nx-cmt-card on`));

  // 고치기(자기 글)
  host.fire("click", { target: target({ c: "edit", t: tid }) });
  ok("edit - 고치기 칸", host.html.includes('data-d="e"'));
  host.fire("input", { target: target({ d: "e", value: "셀 확인 부탁(고침)" }) });
  host.fire("click", { target: target({ c: "esave", t: tid }) });
  ok("edit - 저장", DB.threads[0].text === "셀 확인 부탁(고침)");

  // 위치 없음 - anchorRect 가 null 이면 맨 아래 묶음 · 표지 없음 · 지울 수 있다
  DB.threads = [...DB.threads, { id: "lost1", author: "Lee", at: "2026-12-18T00:00:00Z", text: "글이 지워진 댓글", anchor: { gone: true } }];
  CMT.refresh();
  const iLost = host.html.indexOf("nx-cmt-lost"), iCard = host.html.indexOf('data-t="lost1"');
  ok("위치 없음 - 맨 아래 묶음 · 표지 없음 · 그곳으로 막힘", iLost > 0 && iCard > iLost && host.html.indexOf(`data-t="${tid}"`) < iLost && !layer.html.includes("lost1") && /data-c="go"[^>]*disabled/.test(host.html.slice(iLost)));
  host.fire("click", { target: target({ c: "go", t: "lost1" }) });
  ok("위치 없음 - reveal 하지 않는다", DB.reveal.length === 2);
  host.fire("click", { target: target({ c: "del", t: "lost1" }) });
  await tick(); await tick();
  ok("삭제 - 확인 뒤 지운다", DB.threads.length === 1 && DB.threads[0].id === tid);

  // 남의 글 - 고치기는 없고 지우기는 있다(스레드 · 답글 모두 - MS 와 같다)
  ok("남의 글 - 고치기 없음 · 삭제는 스레드 · 답글 모두", (() => { store.set("nexa-author", "다른이"); CMT.refresh(true); const ok1 = !host.html.includes('data-c="edit"') && (host.html.match(/data-c="del"/g) || []).length === 1 + (DB.threads[0].replies || []).length; store.set("nexa-author", "홍길동"); CMT.refresh(true); return ok1; })());

  // Ctrl+Alt+M - 공용 모듈이 듣는다
  const kd = docHandlers.find(([t]) => t === "keydown");
  let prevented = false;
  DB.sel = { cell: "C7" };
  kd[1]({ ctrlKey: true, altKey: true, shiftKey: false, code: "KeyM", key: "m", preventDefault() { prevented = true; }, stopPropagation() {} });
  ok("Ctrl+Alt+M - 새 댓글 draft", prevented && host.html.includes('data-d="new"') && host.html.includes("Sheet1!C7"));
  host.fire("click", { target: target({ c: "cancel" }) });
  ok("취소 - draft 없앰 · 저장 없음", !host.html.includes('data-d="new"') && DB.threads.length === 1);
  DB.sel = null;
  ok("고른 것이 없으면 알림", CMT.create() === false && toasts.includes("댓글을 달 곳을 고르세요"));
  // anchorFromSelection 이 false = 화면이 처리함(시트: 댓글 있는 칸 → 그 스레드 · 메모 칸 → 확인) - draft · 알림 없음
  const nT = toasts.length; DB.sel = false;
  ok("anchorFromSelection false - 아무것도 하지 않는다", CMT.create() === false && toasts.length === nT && !host.html.includes('data-d="new"'));
  // markState - 표지를 화면이 직접 그릴 때(시트 칸 표지) 켬/끔을 알린다
  const ms = []; adapter.markState = (m) => ms.push(m);
  host.fire("change", { target: target({ c: "marks", value: false, tag: "INPUT" }) });
  ok("markState - 화면 표지 끔 · 해결된 댓글 보기 상태", ms.length && ms[ms.length - 1].marks === false && ms[ms.length - 1].resolved === true, ms);
  host.fire("change", { target: target({ c: "marks", value: true, tag: "INPUT" }) });
  ok("markState - 다시 켬", ms[ms.length - 1].marks === true);
  delete adapter.markState;

  // 메뉴 항목 - 세 화면 같은 이름 · 키
  const mi = CMT.menuItem({ cell: "D1" });
  ok("menuItem", mi.label === "새 댓글" && mi.key === "Ctrl+Alt+M" && mi.icon === "🗨" && typeof mi.act === "function");

  // 범위가 바뀌면(다른 장 · 탭) 쓰던 새 댓글은 닫는다 - 앞 범위의 자리를 새 범위에 달지 않게
  DB.sel = { cell: "E5" }; CMT.create(); host.fire("input", { target: target({ d: "new", value: "옮기기 전" }) });
  adapter.scope = () => "Sheet2"; CMT.refresh();
  ok("범위 바뀜 - draft 닫힘 · 알림", !host.html.includes('data-d="new"') && toasts.includes("다른 곳으로 옮겨 쓰던 새 댓글을 닫았습니다") && DB.threads.length === 1);
  adapter.scope = () => "Sheet1"; CMT.refresh();

  // 작성자 - 허브 로그인(/api/config user.id)이 먼저
  hubUser = "kim.hub";
  const host2 = fakeEl("host2"), DB2 = [];
  const C2 = NC.mount({ host: host2, api, keys: false, adapter: { list: () => DB2, save: (l) => { DB2.splice(0, DB2.length, ...l); }, undo: (fn) => fn(), anchorFromSelection: () => ({ cell: "A1" }), anchorRect: () => ({ x: 0, y: 0 }) } });
  await tick(); await tick();
  ok("작성자 - 허브 로그인 이름", C2.me() === "kim.hub");
  store.delete("nexa-author"); hubUser = null; win._answer = null;
  const host3 = fakeEl("host3"), DB3 = [];
  const C3 = NC.mount({ host: host3, keys: false, adapter: { list: () => DB3, save: (l) => { DB3.splice(0, DB3.length, ...l); }, undo: (fn) => fn(), anchorFromSelection: () => ({ cell: "A1" }), anchorRect: () => ({ x: 0, y: 0 }) } });
  C3.create(); host3.fire("input", { target: target({ d: "new", value: "이름 없음" }) }); host3.fire("click", { target: target({ c: "post" }) });
  await tick(); await tick();
  ok("작성자 - 묻는 창을 취소하면 '사용자'(저장하지 않음)", DB3.length === 1 && DB3[0].author === "사용자" && !store.has("nexa-author"), DB3);

  console.log(`\n${n - bad}/${n} 통과`);
  process.exit(bad ? 1 : 0);
})().catch((e) => { console.error(e); process.exit(1); });
