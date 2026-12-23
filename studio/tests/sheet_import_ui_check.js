// 엑셀 가져오기 한도 옵션(0.26.60) 화면 배선 시험 - 서버 · 브라우저 없이 node 로(원문 대조 + 가짜 문서로 공용 새 문서 창을 실제로 돌린다).
//   '큰 파일도 전부 가져오기' 체크(nexa-newdoc.js · sheetnew.js · home.html - 같은 localStorage 키) → 요청 본문 noLimit:true ·
//   응답 cut:true 면 '제한 없이 다시 가져오기'(POST /api/decks {action:"reimport", id, noLimit:true}) · 큰 문서 한 줄(bigLine) ·
//   열린 시트의 띠(sheet.js #importNotice · sessionStorage nexaImportCut) · 기능 찾기 등록(reimportFull) · 서버 · CLI 인자 · 영어 사전.
//   node studio/tests/sheet_import_ui_check.js
const fs = require("fs"), path = require("path"), vm = require("vm"), dir = path.join(__dirname, "..");
let n = 0, bad = 0;
const J = JSON.stringify;
const eq = (name, got, want) => { n++; const ok = J(got) === J(want); if (!ok) bad++; console.log(`${ok ? "PASS" : "FAIL"} ${name}${ok ? "" : " :: " + J(got) + " ≠ " + J(want)}`); };
const read = (f) => fs.readFileSync(path.join(dir, f), "utf8");
const ND = read("nexa-newdoc.js"), SN = read("sheetnew.js"), SH = read("sheet.js"), HOME = read("home.html"), SRV = read("server.py"), SI = read("sheet_import.py");
const HUB = read("hub.py"), INIT = read("init_workspace.py"), SHTML = read("sheet.html");

// ---------------------------------------------------------------- 1. 원문 배선
eq("새 문서 창 - 체크 · 기억 키 · noLimit 본문 · 다시 가져오기 요청", [/id="ndNoLimit"/.test(ND), /NOLIMIT_KEY = "nexa-import-nolimit"/.test(ND), /body\.noLimit = true/.test(ND),
  /action: "reimport", id: imported\.id, noLimit: true/.test(ND), /rb\.id = "ndReimport"/.test(ND)], [true, true, true, true, true]);
eq("자세히 창(sheetnew.js) - 같은 키 · 체크 · noLimit · 잘림 표시(nexaImportCut)", [/NOLIMIT_KEY = "nexa-import-nolimit"/.test(SN), /id="snNoLimit"/.test(SN), /body\.noLimit = true/.test(SN),
  /sessionStorage\.setItem\(CUT_KEY, r\.data\.id\)/.test(SN), /CUT_KEY = "nexaImportCut"/.test(SN)], [true, true, true, true, true]);
eq("열린 시트 - 띠 · 다시 가져오기 요청 · 다시 읽기 · 불러온 뒤 띄움", [/el\.id = "importNotice"/.test(SH), /action: "reimport", id: S\.id, noLimit: true/.test(SH), /location\.reload\(\)/.test(SH),
  /importCutNotice\(\);/.test(SH), /sessionStorage\.getItem\("nexaImportCut"\)/.test(SH)], [true, true, true, true, true]);
eq("열린 시트 - changed 면 NexaDialog 로 묻고 force · 다른 409 만 단추 숨김", [/r\.data\.code === "changed"\) \{/.test(SH), /NexaDialog\.confirm\(REIMPORT_ASK/.test(SH), /await reimportFull\(true\)/.test(SH),
  /noLimit: true, force: true \}/.test(SH), /r\.status === 409 && !\(r\.data && r\.data\.code === "changed"\)/.test(SH)], [true, true, true, true, true]);
eq("서버 - code changed · force 는 해시 조건만 건너뜀 · 옛 표(ver 없음)는 모름", [/"code": "changed"/.test(SRV), /b\.get\("force"\) is not True and \(mark\.get\("ver"\) != IMPORT_MARK_VER/.test(SRV), /"code": out\.get\("code"\)/.test(SRV)], [true, true, true]);
eq("열린 시트 - 띠가 번역 범위에(data-i18n-scope · #cmdpal, .inspanel 이 끝에 그대로)", /data-i18n-scope="[^"]*#importNotice[^"]*#cmdpal, \.inspanel"/.test(SHTML), true);
eq("시작 페이지 - 체크 · 같은 키 · sheetFrom.noLimit", [/id="xlNoLimit"/.test(HOME), /"nexa-import-nolimit"/.test(HOME), /noLimit: true/.test(HOME), (HOME.match(/sheetFromBody\(\)/g) || []).length], [true, true, true, 2]);
eq("허브 · init_workspace · sheet_import CLI 인자", [/"--sheet-import-no-limit"/.test(HUB), /"--sheet-import-no-limit"/.test(INIT), /\["--no-limit"\] if a\.sheet_import_no_limit/.test(INIT),
  /add_argument\("--no-limit"/.test(SI), /FULL_LIMITS if a\.no_limit else None/.test(SI)], [true, true, true, true, true]);
eq("서버 - import 의 noLimit · reimport 동작 · 409 · 응답 cut/stats", [/no_limit = b\.get\("noLimit"\) is True/.test(SRV), /act == "reimport"/.test(SRV), /"error": out\["refused"\], "code": out\.get\("code"\) or "refused"\}, 409\)/.test(SRV),
  /"cut": any\(t\.get\("cut"\) for t in stats\)/.test(SRV), /"stats": \{"tabs": tabs\}/.test(SRV), /src\.parent != d/.test(SRV)], [true, true, true, true, true, true]);
eq("sheet_import - 기본 한도 그대로 · 전체 한도 · 상수 대신 인자", [/^MAX_ROWS, MAX_COLS = 5000, 200/m.test(SI), /^FULL_LIMITS = \(1048576, 16384\)/m.test(SI),
  (SI.match(/MAX_ROWS - 1|MAX_COLS - 1|\), MAX_COLS\)\)/g) || []).length], [true, true, 0]);
eq("경고 앞부분이 옛 문구 그대로(\"{이름}: 5000행·200열을 넘는 칸\")", /f"\{tab\['name'\]\}: \{max_rows\}행·\{max_cols\}열을 넘는 칸 /.test(SI), true);

// ---------------------------------------------------------------- 2. 가짜 문서로 공용 새 문서 창(NexaNewDoc.open)을 돌린다
function world(ls0, responses, answer) {
  const asked = [];
  const store = new Map(Object.entries(ls0 || {})), ss = new Map(), reg = new Map(), calls = [];
  const mk = (tag, id) => {
    const L = {};
    const el = {
      tagName: String(tag || "div").toUpperCase(), id: id || "", className: "", dataset: {}, style: {}, hidden: false, disabled: false, checked: false, value: "", textContent: "", files: [],
      _html: "", children: [], parentNode: null,
      get innerHTML() { return this._html; },
      set innerHTML(h) { this._html = String(h); for (const m of this._html.matchAll(/<(\w+)[^>]*\bid="([^"]+)"([^>]*)>/g)) { if (!reg.has(m[2])) reg.set(m[2], mk(m[1], m[2])); const e = reg.get(m[2]); if (/\schecked\b/.test(m[0])) e.checked = true; } },
      addEventListener: (t, f) => { (L[t] = L[t] || []).push(f); }, fire: async (t, e) => { for (const f of L[t] || []) await f(e); },
      appendChild(c) { this.children.push(c); c.parentNode = this; if (c.id) reg.set(c.id, c); return c; },
      before(c) { if (c.id) reg.set(c.id, c); }, after(c) { if (c.id) reg.set(c.id, c); },
      remove() {}, focus() {}, click() {}, setAttribute() {}, closest: () => null,
      querySelector: (sel) => (sel[0] === "#" ? reg.get(sel.slice(1)) || null : mk("div")), querySelectorAll: () => [],
      classList: { add() {}, remove() {}, toggle() {}, contains: () => false },
    };
    return el;
  };
  const document = { head: mk("head"), body: mk("body"), createElement: (t) => mk(t), getElementById: (i) => reg.get(i) || null, addEventListener() {}, removeEventListener() {} };
  const w = {
    document, console, localStorage: { getItem: (k) => (store.has(k) ? store.get(k) : null), setItem: (k, v) => store.set(k, String(v)) },
    sessionStorage: { getItem: (k) => (ss.has(k) ? ss.get(k) : null), setItem: (k, v) => ss.set(k, String(v)), removeItem: (k) => ss.delete(k) },
    FileReader: class { readAsDataURL() { setTimeout(() => { this.result = "data:x;base64,QUJD"; this.onload(); }, 0); } },
    confirm: (t) => { asked.push(t); return !!answer; },
    NexaKinds: { list: () => [{ kind: "deck", icon: "▭", label: "슬라이드" }, { kind: "sheet", icon: "▦", label: "시트" }] }, setTimeout, Promise,
  };
  w.window = w; vm.createContext(w); vm.runInContext(ND, w, { filename: "nexa-newdoc.js" });
  const api = async (m, u, b) => {
    calls.push([m, u, b === undefined ? null : JSON.parse(J(b))]);
    if (u === "/api/config") return { ok: true, status: 200, data: { experimental: [] } };
    if (m === "GET") return { ok: true, status: 200, data: [] };
    const r = responses.shift(); return r || { ok: false, status: 500, data: { error: "응답 없음" } };
  };
  return { w, reg, store, ss, calls, api, asked, $: (i) => reg.get(i) };
}
const tick = () => new Promise((r) => setTimeout(r, 5));
const CUT_RES = { ok: true, status: 200, data: { id: "abc", kind: "sheet", title: "큰", warnings: ["Sheet1: 5000행·200열을 넘는 칸 1,000개는 옮기지 않았다(원본 6,000행 × 250열)"], cut: true, noLimit: false,
  stats: { tabs: [{ name: "Sheet1", rows: 5000, cols: 200, cells: 250000, dropped: 1000, srcRows: 6000, srcCols: 250 }] } } };
const FULL_RES = { ok: true, status: 200, data: { id: "abc", kind: "sheet", title: "큰", warnings: [], cut: false, noLimit: true, reimported: true, stats: { tabs: [{ name: "Sheet1", rows: 6000, cols: 250, cells: 251000 }] } } };

(async () => {
  {  // 체크를 켜고 가져오기 → 잘림 → 다시 가져오기 성공
    const W = world({ "nexa-import-nolimit": "0" }, [CUT_RES, FULL_RES]);
    const done = W.w.NexaNewDoc.open({ api: W.api, kind: "sheet" });
    await tick(); await tick();
    const nl = W.$("ndNoLimit");
    eq("시트 종류에 체크가 보인다(기억 값 0 = 꺼짐)", [!!nl, nl && nl.checked], [true, false]);
    nl.checked = true;
    const back = W.w.document.body.children[0];
    await back.fire("change", { target: nl });
    eq("체크를 켜면 localStorage 에 기억(nexa-import-nolimit = 1)", W.store.get("nexa-import-nolimit"), "1");
    const file = W.$("ndFile"); file.files = [{ name: "big.xlsx", size: 100 }];
    await back.fire("change", { target: file });
    const imp = W.calls.find((c) => c[2] && c[2].action === "import");
    eq("가져오기 요청 본문 - noLimit:true · 파일 이름 · 데이터", imp && [imp[2].noLimit, imp[2].name, imp[2].data], [true, "big.xlsx", "QUJD"]);
    const rb = W.$("ndReimport");
    eq("잘렸으면 '제한 없이 다시 가져오기' 단추(보임) · 열기", [!!rb, rb && rb.hidden, rb && rb.textContent, W.$("ndOk").textContent], [true, false, "제한 없이 다시 가져오기", "열기"]);
    eq("경고 목록 + 큰 문서 한 줄(칸 25만 개)", [/그대로 옮기지 못한 것/.test(W.$("ndErr").innerHTML), /칸 250,000개 · 5,000행 × 200열 - 큰 문서라 느릴 수 있습니다/.test(W.$("ndErr").innerHTML)], [true, true]);
    eq("잘린 문서 id 를 sessionStorage nexaImportCut 에(열린 시트의 띠)", W.ss.get("nexaImportCut"), "abc");
    await back.fire("click", { target: rb }); await tick();
    const re = W.calls.find((c) => c[2] && c[2].action === "reimport");
    eq("다시 가져오기 요청 본문", re && re[2], { action: "reimport", id: "abc", noLimit: true });
    eq("다시 가져온 뒤 - 단추 숨김 · 경고 없음 · 전체 크기 한 줄 · nexaImportCut 지움", [rb.hidden, /그대로 옮기지 못한 것/.test(W.$("ndErr").innerHTML), /칸 251,000개 · 6,000행 × 250열/.test(W.$("ndErr").innerHTML), W.ss.has("nexaImportCut")],
      [true, false, true, false]);
    await back.fire("click", { target: W.$("ndOk") });
    const got = await done;
    eq("열기 - 만든 문서로(id · 새 경고)", [got.id, got.warnings.length, got.cut], ["abc", 0, false]);
  }
  {  // 체크 기억 값 1 · 다시 가져오기 거절(409)
    const W = world({ "nexa-import-nolimit": "1" }, [CUT_RES, { ok: false, status: 409, data: { error: "가져온 뒤 문서를 고쳤다" } }]);
    W.w.NexaNewDoc.open({ api: W.api, kind: "sheet" });
    await tick(); await tick();
    eq("기억 값 1 이면 처음부터 켜짐", W.$("ndNoLimit").checked, true);
    const back = W.w.document.body.children[0];
    W.$("ndNoLimit").checked = false;
    const file = W.$("ndFile"); file.files = [{ name: "big.xlsx", size: 100 }];
    await back.fire("change", { target: file });
    eq("끄고 가져오면 noLimit 을 보내지 않는다", W.calls.find((c) => c[2] && c[2].action === "import")[2].noLimit, undefined);
    await back.fire("click", { target: W.$("ndReimport") }); await tick();
    eq("code 없는 409 는 묻지 않는다", W.asked.length, 0);
    eq("거절되면 까닭을 보이고 단추는 남는다", [/다시 가져오지 못했습니다: 가져온 뒤 문서를 고쳤다/.test(W.$("ndErr").innerHTML), W.$("ndReimport").hidden, W.$("ndReimport").disabled], [true, false, false]);
  }
  for (const yes of [true, false]) {  // 가져온 뒤 바뀜(409 code changed) → 확인 창 → 예면 force:true 로 다시 · 아니오면 그대로
    const CH = { ok: false, status: 409, data: { error: "가져온 뒤 문서가 바뀌었다", code: "changed" } };
    const W = world({}, [CUT_RES, CH, FULL_RES], yes);
    W.w.NexaNewDoc.open({ api: W.api, kind: "sheet" });
    await tick(); await tick();
    const back = W.w.document.body.children[0];
    const file = W.$("ndFile"); file.files = [{ name: "big.xlsx", size: 100 }];
    await back.fire("change", { target: file });
    await back.fire("click", { target: W.$("ndReimport") }); await tick(); await tick();
    const re = W.calls.filter((c) => c[2] && c[2].action === "reimport").map((c) => c[2]);
    eq(`changed → 확인 창(${yes ? "예" : "아니오"}) → ${yes ? "force:true 로 다시 · 단추 숨김" : "다시 보내지 않음 · 단추 남음"}`,
      [W.asked.length, /가져온 뒤 문서가 바뀌었습니다/.test(W.asked[0] || ""), re, W.$("ndReimport").hidden],
      [1, true, yes ? [{ action: "reimport", id: "abc", noLimit: true }, { action: "reimport", id: "abc", noLimit: true, force: true }] : [{ action: "reimport", id: "abc", noLimit: true }], yes]);
  }
  {  // 잘리지 않고 경고도 없고 작은 문서 → 바로 연다 · 슬라이드 종류에는 체크가 없다
    const W = world({}, [{ ok: true, status: 200, data: { id: "s1", kind: "sheet", warnings: [], cut: false, noLimit: false, stats: { tabs: [{ name: "A", rows: 10, cols: 3, cells: 30 }] } } }]);
    const done = W.w.NexaNewDoc.open({ api: W.api, kind: "sheet" });
    await tick(); await tick();
    const back = W.w.document.body.children[0];
    const file = W.$("ndFile"); file.files = [{ name: "a.xlsx", size: 1 }];
    await back.fire("change", { target: file });
    const got = await done;
    eq("작은 문서 · 경고 없음 → 바로 연다(다시 가져오기 단추 없음)", [got.id, !!W.$("ndReimport")], ["s1", false]);
    const W2 = world({}, []);
    W2.w.NexaNewDoc.open({ api: W2.api, kind: "deck" });
    await tick(); await tick();
    eq("슬라이드 종류에는 체크가 없다", !!W2.$("ndNoLimit"), false);
  }
  {  // bigLine 기준 - 전체로 가져왔거나 칸 20만 개 이상 · 열 500 이상
    const W = world({}, []), B = W.w.NexaNewDoc.bigLine;
    const st = (cells, rows, cols) => ({ tabs: [{ name: "A", rows, cols, cells }] });
    eq("bigLine - 작다 · 칸 20만 · 열 500 · 전체(noLimit)", [B({ stats: st(199999, 4000, 499) }), !!B({ stats: st(200000, 4000, 10) }), !!B({ stats: st(10, 2, 500) }), !!B({ noLimit: true, stats: st(10, 2, 3) }), B({})],
      ["", true, true, true, ""]);
  }
  // ---------------------------------------------------------------- 3. 영어 사전 - 새 글이 모두 번역된다
  {
    const w = { confirm() {}, prompt() {}, alert() {}, NEXA_LOCALES: undefined };
    const ctx = { window: w, navigator: { language: "en-US" }, location: { search: "?lang=en" }, localStorage: { getItem: () => null, setItem() {} }, URLSearchParams, WeakMap, Set, CustomEvent: function () {}, MutationObserver: function () { this.observe = () => {}; },
      document: { body: null, title: "", documentElement: { getAttribute: () => null }, addEventListener() {}, dispatchEvent() {} } };
    vm.createContext(ctx);
    Object.defineProperty(ctx, "NEXA_LOCALES", { get: () => w.NEXA_LOCALES, set: (v) => { w.NEXA_LOCALES = v; } });
    for (const f of ["i18n/en.js", "i18n/en.pages.js", "i18n/en.keys.js", "i18n/en.prefs.js", "i18n/en.cmd.js", "i18n.js"]) vm.runInContext(read(f), ctx, { filename: f });
    const T = w.I18N.t, ko = /[가-힣]/;
    const S = ["큰 파일도 전부 가져오기", "5,000행 · 200열을 넘는 칸까지 읽습니다. 가져오기와 편집이 느려질 수 있습니다", "제한 없이 다시 가져오기", "5,000행 · 200열을 넘는 칸까지 같은 문서로 다시 가져옵니다(가져온 뒤 고치지 않았을 때만)",
      "다시 가져오는 중… 큰 파일은 몇 분 걸릴 수 있습니다", "큰 파일이라 5,000행 · 200열까지만 가져왔습니다", "고친 것이 없을 때(저장 대기 중이면 못 한다)", "엑셀에서 가져올 때 5,000행 · 200열 한도로 잘린 시트를, 고치기 전에",
      "엑셀에서 가져올 때 5,000행 · 200열 한도로 잘린 시트를, 고치기 전에 다시 가져올 수 있습니다", "고친 것이 있어 다시 가져오지 않습니다 - 고친 것을 잃지 않도록(새 문서 창에서 '큰 파일도 전부 가져오기'를 켜고 새로 가져오세요)",
      "칸 250,000개 · 5,000행 × 200열 - 큰 문서라 느릴 수 있습니다", "다시 가져오지 못했습니다: 409",
      "가져온 뒤 문서가 바뀌었습니다. 다시 가져오면 그 뒤에 고친 내용은 사라집니다(이전 판은 기록에 남습니다). 계속할까요?", "다시 가져오기"];
    eq("영어 사전 - 새 글이 모두 번역된다(빠진 것)", S.filter((s) => ko.test(T(s))), []);
    eq("큰 문서 한 줄 영어", T("칸 250,000개 · 5,000행 × 200열 - 큰 문서라 느릴 수 있습니다"), "250,000 cells · 5,000 rows × 200 columns - large document, may be slow");
    // 원문의 글이 사전 키와 글자 그대로 같은가(원문을 고치면 여기서 잡힌다)
    eq("원문 글 = 사전 키(새 문서 창 · 자세히 · 시작 페이지 · 시트)", [ND.includes(S[0]) && ND.includes(S[1]) && ND.includes(S[2]) && ND.includes(S[3]) && ND.includes(S[4]), SN.includes(S[0]) && SN.includes(S[1]), HOME.includes(S[0]) && HOME.includes(S[1]),
      SH.includes(S[2]) && SH.includes(S[5]) && SH.includes(S[6]) && SH.includes(S[7]) && SH.includes(S[9])], [true, true, true, true]);
  }
  console.log(`\n${n - bad}/${n} 통과`);
  process.exit(bad ? 1 : 0);
})();
