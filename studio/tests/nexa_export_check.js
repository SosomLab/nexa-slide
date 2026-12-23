// nexa-export.js 내보내기 흐름 시험(DOM·서버 없음 - 흉내 낸 단추·링크·api) - node studio/tests/nexa_export_check.js
// 세 편집기(슬라이드 · 시트 · 페이지)가 같은 run 을 쓴다(PG-013 · 0.25.136). 여기는 한 번의 내보내기가 흐르는 상태기계만 본다.
const path = require("path");
globalThis.window = globalThis;
const made = [];  // 바로 받기로 만든 숨은 <a>
globalThis.document = {
  body: { appendChild: (a) => { a.inBody = true; }, },
  createElement: (tag) => { const a = { tag, style: {}, attrs: {}, clicked: 0, removed: false, click() { this.clicked++; this.clickedInBody = !!this.inBody; }, remove() { this.removed = true; }, setAttribute(k, v) { this.attrs[k] = v; } }; made.push(a); return a; },
};
require(path.join(__dirname, "..", "nexa-export.js"));
const X = globalThis.NexaExport;
let fail = 0, n = 0;
const check = (name, ok, detail) => { n++; if (!ok) fail++; console.log(`${ok ? "PASS" : "FAIL"} ${name}${ok ? "" : " :: " + JSON.stringify(detail)}`); };
const tick = (ms) => new Promise((r) => setTimeout(r, ms));

function btnEl() {
  return { disabled: false, textContent: "내보내기 ▾", _html: "", seen: [],
    get innerHTML() { return this._html; }, set innerHTML(v) { this._html = v; this.seen.push(["html", this.disabled, v]); } };
}
function linkEl() { return { style: { display: "none" }, href: "", attrs: {}, textContent: "⬇ 받기", title: "", setAttribute(k, v) { this.attrs[k] = v; } }; }

function setup(reply, o = {}) {
  const log = { calls: [], toast: [], during: [] };
  const button = btnEl(), link = o.noLink ? null : linkEl();
  const api = async (m, url) => {
    log.calls.push({ m, url }); log.during.push({ disabled: button.disabled, spin: /class="spin"/.test(button.innerHTML) });
    if (o.wait) await tick(o.wait);
    if (o.throws) throw new Error("network");
    return typeof reply === "function" ? reply(log.calls.length) : reply;
  };
  const EX = X.create({ button, link, api, base: "/w/ws", toast: (t, ms) => log.toast.push([t, ms]), id: () => "d 1", title: () => (o.title === undefined ? "보고서" : o.title), before: o.before });
  return { EX, log, button, link };
}
const OK = { ok: true, status: 200, data: { ok: true, url: "/out/d 1.pptx?v=3", name: "보고서.pptx" } };

(async () => {
  { made.length = 0; const { EX, log, button, link } = setup(OK); const d = await EX.run({ query: "?pdf=1", busy: "PDF 만드는 중", ext: ".pdf" });
    const a = made[made.length - 1];
    check("1 성공 - POST /api/export/<id 인코딩><query> · 도는 동안 disabled + 돌림 표시(busy 글) · 끝나면 처음 글로",
      log.calls.length === 1 && log.calls[0].m === "POST" && log.calls[0].url === "/api/export/d%201?pdf=1" && log.during[0].disabled === true && log.during[0].spin === true
      && /PDF 만드는 중/.test(button.seen[0][2]) && button.disabled === false && button.textContent === "내보내기 ▾" && d === OK.data, { log, button });
    check("2 성공 - ⬇ 링크: href = base + url · download = 서버 이름 · 보임 · 글은 '⬇' 한 글자(이름은 풍선말 '다시 받기: 이름' - 좁은 창에서 덱 탭 줄을 누르지 않게) · flex none",
      link.href === "/w/ws/out/d 1.pptx?v=3" && link.attrs.download === "보고서.pptx" && link.style.display === "" && link.textContent === "⬇" && link.title === "다시 받기: 보고서.pptx" && link.style.flex === "none", link);
    check("3 성공 - 바로 받기: 숨은 <a> 를 body 에 붙여 누르고 지운다(같은 href · 같은 이름)",
      a && a.tag === "a" && a.href === "/w/ws/out/d 1.pptx?v=3" && a.download === "보고서.pptx" && a.clicked === 1 && a.clickedInBody && a.removed && a.style.display === "none", a);
    check("4 성공 - 알림 = '내보냈습니다: <이름>'(done 없을 때) 5초", log.toast.length === 1 && log.toast[0][0] === "내보냈습니다: 보고서.pptx" && log.toast[0][1] === 5000, log.toast); }
  { const { EX, log } = setup(OK); const d = await EX.run({ done: (dd, name) => `끝 ${name} ${dd.ok}` });
    check("5 done(data, name) 의 글이 알림 · busy 없으면 '만드는 중'", log.toast[0][0] === "끝 보고서.pptx true", log.toast); }
  { const { EX, log, button } = setup(OK, { wait: 40 }); const p1 = EX.run({}); const busyMid = EX.busy(); const r2 = await EX.run({}); await p1;
    check("6 두 번 누름 - 도는 동안 두 번째 run 은 바로 null · 요청 한 번 · busy() 는 도는 동안 true, 끝나면 false",
      r2 === null && log.calls.length === 1 && busyMid === true && EX.busy() === false && button.disabled === false, { n: log.calls.length, busyMid }); }
  { let asked = 0; const { EX, log, button } = setup(OK, { before: async () => { asked++; return false; } }); const d = await EX.run({});
    check("7 before 가 false - 요청 없이 그만둠 · 단추 복귀 · 알림 없음(알림은 편집기가)", d === null && asked === 1 && log.calls.length === 0 && button.disabled === false && button.textContent === "내보내기 ▾" && log.toast.length === 0, { asked, log }); }
  { const order = []; const { EX, log } = setup(OK, { before: async () => { order.push("before"); return true; } }); await EX.run({});
    check("8 before 가 true - before 다음에 요청", log.calls.length === 1 && order.length === 1, { calls: log.calls, order }); }
  { made.length = 0; const R = { ok: false, status: 409, data: { needInstall: ["a.ttf"] } }; let seen = null; const { EX, log, button, link } = setup(R);
    const d = await EX.run({ onStatus: (r) => { seen = r; return true; } });
    check("9 onStatus 가 true - 편집기가 처리(알림 · 받기 · 링크 갱신 없음) · 단추 복귀", d === null && seen === R && log.toast.length === 0 && made.length === 0 && link.style.display === "none" && button.disabled === false, { log, made: made.length }); }
  { const { EX, log } = setup(OK); let seen = 0; await EX.run({ onStatus: () => { seen++; return false; } });
    check("10 onStatus 가 false - 늘 하던 대로 받기 · 알림", seen === 1 && log.toast[0][0] === "내보냈습니다: 보고서.pptx", log.toast); }
  { made.length = 0; const { EX, log, link, button } = setup({ ok: false, status: 500, data: { ok: false, error: "변환 실패", log: "stderr 한 줄" } }); const d = await EX.run({ fail: "PDF 내보내기 실패" });
    check("11 실패 - '<fail>: <error> <log>' 8초 · 링크 그대로(숨김) · 받기 없음 · 단추 복귀",
      d === null && log.toast[0][0] === "PDF 내보내기 실패: 변환 실패 stderr 한 줄" && log.toast[0][1] === 8000 && link.style.display === "none" && made.length === 0 && button.disabled === false, { log, made: made.length }); }
  { const { EX, log } = setup({ ok: false, status: 502, data: null }); await EX.run({});
    check("12 실패 - 응답 본문이 없으면 '내보내기 실패: <상태 코드>'", log.toast[0][0] === "내보내기 실패: 502", log.toast); }
  { const { EX, log } = setup({ ok: true, status: 200, data: { ok: true } }); await EX.run({});
    check("13 200 인데 url 이 없으면 실패로(받을 것이 없다)", /^내보내기 실패: /.test(log.toast[0][0]), log.toast); }
  { made.length = 0; const { EX, link } = setup({ ok: true, status: 200, data: { ok: true, url: "/out/x.xlsx" } }, { title: "분기: 매출/원가?" }); await EX.run({ ext: ".xlsx" });
    check("14 서버 이름이 없으면 fileName(제목, id, ext) - 파일 이름에 못 쓰는 글자는 공백", link.attrs.download === "분기 매출 원가.xlsx", link.attrs); }
  { const { EX, link } = setup({ ok: true, status: 200, data: { ok: true, url: "https://cdn.example/x.pdf", name: "x.pdf" } }); await EX.run({});
    check("15 url 이 '/' 로 시작하지 않으면 base 를 붙이지 않는다", link.href === "https://cdn.example/x.pdf", link.href); }
  { made.length = 0; const { EX, log } = setup(OK, { noLink: true }); await EX.run({});
    check("16 링크 없이(link 없음) - 바로 받기 · 알림만", made.length === 1 && made[0].clicked === 1 && log.toast.length === 1, { made: made.length }); }
  { const { EX, button } = setup(OK, { throws: true }); let err = null; try { await EX.run({}); } catch (e) { err = e.message; }
    let again = null; try { again = await EX.run({}); } catch (e) { again = "threw"; }
    check("17 api 가 예외(서버에 닿지 않음) - 단추 복귀 · 도는 표시 풀림(다음 run 이 막히지 않는다)", err === "network" && button.disabled === false && button.textContent === "내보내기 ▾" && EX.busy() === false && again === "threw", { err, again }); }
  { const f = X.fileName;
    check("18 fileName - 못 쓰는 글자(\\ / : * ? \" < > | 제어 문자)는 공백 · 공백 묶기 · 앞뒤 공백 · 120자 · 제목 없으면 id",
      f('a/b:c*d?e"f<g>h|i', "x", ".pptx") === "a b c d e f g h i.pptx" && f("  두  칸\t탭  ", "x", ".pdf") === "두 칸 탭.pdf" && f("가".repeat(200), "x", "").length === 120 && f("", "deck1", "-fonts.pptx") === "deck1-fonts.pptx" && f(null, null, ".x") === ".x",
      [f('a/b:c*d?e"f<g>h|i', "x", ".pptx"), f("  두  칸\t탭  ", "x", ".pdf"), f("", "deck1", "-fonts.pptx")]); }
  // 0.26.65 응답 warnings(그대로 옮기지 못한 것 - 흐림 톤 그림) - 끝 알림 뒤에 ' - 글' · 8초 / 없으면 전과 같은 글 · 5초 · done 글 뒤에도
  { const W = "흐림 톤 그림 2개는 톤 없이 내보냈습니다", wr = { ok: true, status: 200, data: { ok: true, url: "/out/p.docx?v=1", name: "문서.docx", warnings: [W] } };
    const a = setup(wr); await a.EX.run({ busy: "내보내는 중", ext: ".docx" });
    const b = setup(wr); await b.EX.run({ busy: "내보내는 중", ext: ".docx", done: (d, name) => `내보냈습니다: ${name} (3쪽)` });
    const c = setup(OK); await c.EX.run({ busy: "내보내는 중", ext: ".pptx" });
    check("W1 응답 warnings - 끝 알림 뒤 ' - 글' · 8초 · done 글 뒤에도 · warnings 없으면 전과 같은 글 · 5초 · doneWarn 순수(빈 · 글 아님은 뺀다)",
      JSON.stringify([a.log.toast[0], b.log.toast[0], c.log.toast[0], X.doneWarn({ warnings: ["가", "", 3, "나"] }), X.doneWarn({}), X.doneWarn(null), X.doneWarn({ warnings: "가" })])
        === JSON.stringify([[`내보냈습니다: 문서.docx - ${W}`, 8000], [`내보냈습니다: 문서.docx (3쪽) - ${W}`, 8000], ["내보냈습니다: 보고서.pptx", 5000], " - 가 - 나", "", "", ""]),
      [a.log.toast, b.log.toast, c.log.toast]); }
  // 영어 화면 - 끝 알림 전체(파일 이름 든 whole 패턴) · 알림 글만 · 일반 패턴이 가리지 않는다
  { const fs = require("fs"), vm = require("vm"), dir = path.join(__dirname, ".."), read = (f) => fs.readFileSync(path.join(dir, f), "utf8");
    const w = { addEventListener() {}, location: { search: "?lang=en" }, navigator: { language: "ko" }, localStorage: { getItem: () => null, setItem() {} },
      document: { body: null, addEventListener() {}, documentElement: {} }, confirm() {}, prompt() {}, alert() {}, MutationObserver: class { observe() {} }, CustomEvent: class {}, WeakMap, URLSearchParams };
    w.window = w; vm.createContext(w);
    for (const f of fs.readdirSync(path.join(dir, "i18n")).filter((x) => x.endsWith(".js")).sort()) vm.runInContext(read("i18n/" + f), w);
    vm.runInContext(read("i18n.js"), w);
    const T = (s) => w.I18N.t(s);
    check("W2 영어 - '내보냈습니다: 이름 · 파일.docx - 흐림 톤 그림 2개는 …' 통째(이름의 ' · ' 그대로) · 알림 글만",
      T("내보냈습니다: 보고서 · 초안.docx - 흐림 톤 그림 2개는 톤 없이 내보냈습니다") === "Exported: 보고서 · 초안.docx - 2 picture(s) with the blur tone were exported without the tone"
        && T("흐림 톤 그림 1개는 톤 없이 내보냈습니다") === "1 picture(s) with the blur tone were exported without the tone",
      [T("내보냈습니다: 보고서 · 초안.docx - 흐림 톤 그림 2개는 톤 없이 내보냈습니다"), T("흐림 톤 그림 1개는 톤 없이 내보냈습니다")]); }
  console.log(`RESULT ${fail ? "FAIL" : "PASS"} ${n - fail}/${n}`);
  process.exit(fail ? 1 : 0);
})();
