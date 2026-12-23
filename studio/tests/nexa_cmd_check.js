// 기능 찾기 + 넣기 공용(nexa-cmd.js NexaCmd) 시험 - 화면 · 서버 없이 node 로(가짜 localStorage · 가짜 문서 · 원문 검사).
// 등록 · 찾기(한국어 '화살표' · 영어 'arrow' · 부분 일치 - 전의 슬라이드 팔레트 규칙) · 최근 쓴 것이 위 · 못 쓰는 항목(흐리게 + 까닭 · Enter 해도 실행 안 함) ·
// 넣기 패널 묶음 · 세 편집기 소스의 ＋ 넣기 단추 · 🔍 · Alt+Q · ⋯ 맨 위 · ☰ 서랍 · 시트 · 페이지 등록표(실제 함수 본문을 돌려 본다)에 공용 도형 목록이 모두 있는가 ·
// ENGINE_UI · 번역 범위 · 영어 사전(en.cmd.js 등)에 새 글이 모두 있는가.   node studio/tests/nexa_cmd_check.js   (--missing = 번역이 빠진 글만 JSON 으로)
const fs = require("fs"), path = require("path"), vm = require("vm"), dir = path.join(__dirname, "..");
let n = 0, bad = 0;
const J = JSON.stringify, MISSING = process.argv.includes("--missing");
const eq = (name, got, want) => { n++; const ok = J(got) === J(want); if (!ok) bad++; if (!MISSING) console.log(`${ok ? "PASS" : "FAIL"} ${name}${ok ? "" : " :: " + J(got) + " ≠ " + J(want)}`); };
const read = (f) => fs.readFileSync(path.join(dir, f), "utf8");
const SRC = read("nexa-cmd.js");

// ---------------------------------------------------------------- 가짜 문서 - 창(#cmdpal)이 쓰는 만큼만(innerHTML 은 글로 · 고르기는 미리 만든 조각)
function fakeEl(tag) {
  const L = {}, el = {
    tagName: String(tag || "div").toUpperCase(), id: "", className: "", innerHTML: "", dataset: {}, style: {}, attrs: {}, children: [], isConnected: true, parentNode: null,
    addEventListener: (t, f) => { (L[t] = L[t] || []).push(f); }, fire: (t, e) => (L[t] || []).forEach((f) => f(e)),
    setAttribute(k, v) { this.attrs[k] = String(v); }, removeAttribute(k) { delete this.attrs[k]; }, getAttribute(k) { return this.attrs[k]; },
    appendChild(c) { this.children.push(c); c.parentNode = this; c.isConnected = true; return c; },
    remove() { if (this.parentNode) this.parentNode.children = this.parentNode.children.filter((x) => x !== this); this.isConnected = false; },
    focus() { DOC.activeElement = this; }, getClientRects: () => [1], getBoundingClientRect: () => ({ left: 0, top: 0, width: 10, height: 10 }),
    querySelector(sel) { this._q = this._q || {}; if (!this._q[sel]) { this._q[sel] = fakeEl(sel === "input" ? "input" : "div"); this._q[sel].value = ""; } return this._q[sel]; },
    querySelectorAll: () => [], closest: () => null,
  };
  return el;
}
let DOC = null;
/** 새 가짜 창 + NexaCmd - store = localStorage 내용(Map) */
function fresh(init) {
  const store = new Map(Object.entries(init || {})), heard = [];
  const ls = { getItem: (k) => (store.has(k) ? store.get(k) : null), setItem: (k, v) => store.set(k, String(v)), removeItem: (k) => store.delete(k) };
  const body = fakeEl("body"), head = fakeEl("head");
  DOC = { body, head, activeElement: body, readyState: "complete", createElement: fakeEl, getElementById: () => null, querySelector: () => null, contains: (e) => !!e && e.isConnected, addEventListener: () => {} };
  const w = { localStorage: ls, console, document: DOC, addEventListener: (t, f, c) => heard.push([t, f, c]), setTimeout: (f) => f(), getSelection: () => ({ rangeCount: 0 }) };
  w.window = w; vm.createContext(w); vm.runInContext(SRC, w);
  return { C: w.NexaCmd, store, w, heard };
}
/** 함수 본문(들여쓰기 2칸의 function 이름 { … } - 같은 들여쓰기의 } 까지) */
function fnOf(src, name) {
  const L = src.split("\n"), a = L.findIndex((l) => new RegExp(`^ *(async )?function ${name}\\(`).test(l)); if (a < 0) return "";
  const ind = L[a].match(/^ */)[0];
  if (/\}\s*(\/\/.*)?$/.test(L[a]) && !/\{\s*(\/\/.*)?$/.test(L[a])) return L[a];
  const b = L.findIndex((l, i) => i > a && l === ind + "}"); return L.slice(a, b + 1).join("\n");
}
const constLine = (src, name) => { const m = new RegExp(`^ *const ${name} = [^\\n]*$`, "m").exec(src); return m ? m[0] : ""; };

// ---------------------------------------------------------------- 1. 등록 · 찾기 · 최근 · 못 쓰는 항목
{
  const { C, store, heard } = fresh();
  eq("모듈 - 내보낸 함수", ["app", "add", "list", "search", "sorted", "recent", "remember", "open", "close", "isOpen", "ready", "insert", "insGroups"].map((k) => typeof C[k]), Array(13).fill("function"));
  eq("Alt+Q - 창 캡처로 듣는다(글 입력 · 칸 편집 중에도 먼저)", heard.some(([t, , c]) => t === "keydown" && c === true), true);
  eq("등록 전 - ready() = false", C.ready(), false);
  const ran = [];
  C.app("sheet", {});
  C.add([
    { id: "ins:shape:arrow", label: "화살표", group: "넣기 · 도형", ins: "도형", kw: "도형 shape arrow 선 line", run: () => ran.push("arrow") },
    { id: "ins:shape:rect", label: "사각형", group: "넣기 · 도형", ins: "도형", kw: "도형 shape rect", run: () => ran.push("rect") },
    { id: "sortAsc", label: "오름차순 정렬", group: "데이터", kw: "sort ascending 정렬 오름차순", run: () => ran.push("sort") },
    { id: "f4", label: "참조 절대/상대 바꾸기", group: "칸 · 편집", key: "F4", kw: "absolute reference", disabled: () => true, why: "수식을 고치는 중에", run: () => ran.push("f4") },
  ]);
  C.add(() => [{ id: "dyn", label: "부를 때마다", group: "동작", run: () => ran.push("dyn") }, { id: "sortAsc", label: "같은 id 는 처음 것만", run: () => {} }]);
  eq("등록 뒤 - ready() · 목록 = 배열 + 함수(열 때마다) · 같은 id 는 처음 것", [C.ready(), C.list().map((c) => c.id)], [true, ["ins:shape:arrow", "ins:shape:rect", "sortAsc", "f4", "dyn"]]);
  eq("찾기 - 한국어 '화살표'", C.search("화살표").map((c) => c.id), ["ins:shape:arrow"]);
  eq("찾기 - 영어 'arrow'(대소문자 무시 'ARROW')", [C.search("arrow").map((c) => c.id), C.search("ARROW").map((c) => c.id)], [["ins:shape:arrow"], ["ins:shape:arrow"]]);
  eq("찾기 - 부분 일치('정렬' · '오름' · 'sort')", ["정렬", "오름", "sort"].map((q) => C.search(q).map((c) => c.id)), [["sortAsc"], ["sortAsc"], ["sortAsc"]]);
  eq("찾기 - 빈 글 = 전부 · 없는 말 = 없음", [C.search("").length, C.search("없는낱말").length], [5, 0]);
  eq("못 쓰는 항목 - disabled() → true · 까닭(why)", (({ disabled, why }) => [disabled, why])(C.list().find((c) => c.id === "f4")), [true, "수식을 고치는 중에"]);
  eq("쓸 수 있는 항목은 까닭을 보이지 않는다", C.list().find((c) => c.id === "sortAsc").why, "");
  C.remember("sortAsc"); C.remember("dyn"); C.remember("sortAsc");
  eq("최근 쓴 것 - 키 nexa-cmd-recent-<편집기> · 최근이 앞 · 겹치지 않음", [store.get("nexa-cmd-recent-sheet"), C.recent()], ["sortAsc,dyn", ["sortAsc", "dyn"]]);
  eq("최근 쓴 것이 위 - 나머지는 더한 차례 그대로", C.sorted(C.list()).map((c) => c.id), ["sortAsc", "dyn", "ins:shape:arrow", "ins:shape:rect", "f4"]);
  for (let i = 0; i < 12; i++) C.remember("x" + i);
  eq("최근 쓴 것은 8개까지", C.recent().length, 8);
  const { C: S1, store: st1 } = fresh({ "nexa-cmd-recent": "pdf,present" });
  S1.app("slide", { recentKey: "nexa-cmd-recent" });
  eq("슬라이드 - 전의 팔레트 키(nexa-cmd-recent)를 그대로 읽는다", S1.recent(), ["pdf", "present"]);
  S1.remember("check");
  eq("슬라이드 - 같은 키에 쓴다", st1.get("nexa-cmd-recent"), "check,pdf,present");
}
// ---------------------------------------------------------------- 2. 기능 찾기 창(가짜 문서) - 열기 · 그리기 · 키 · 실행 · 닫기
{
  const { C, store } = fresh({ "nexa-cmd-recent-page": "b" });
  const ran = [], menuClosed = [];
  C.app("page", { closeMenu: () => menuClosed.push(1) });
  C.add([
    { id: "a", label: "가 명령", group: "문서", key: "Ctrl+S", run: () => ran.push("a") },
    { id: "b", label: "나 명령", group: "서식", run: () => ran.push("b") },
    { id: "c", label: "다 명령", group: "서식", disabled: () => true, why: "까닭", run: () => ran.push("c") },
  ]);
  const opener = fakeEl("button"); opener.id = "cmdBtn"; DOC.body.appendChild(opener);
  C.open(opener);
  const back = DOC.body.children.find((x) => x.id === "cmdpal"), q = back && back.querySelector("input"), box = back && back.querySelector(".list");
  eq("열기 - #cmdpal(슬라이드 팔레트와 같은 id) · 열린 메뉴는 닫는다 · 검색 칸에 초점", [!!back, C.isOpen(), menuClosed.length, DOC.activeElement === q], [true, true, 1, true]);
  eq("창 - role dialog · aria-modal · 검색 칸 combobox · 목록 listbox", [/role="dialog" aria-modal="true"/.test(back.innerHTML), /role="combobox"/.test(back.innerHTML), /role="listbox"/.test(back.innerHTML)], [true, true, true]);
  const h = box.innerHTML;
  eq("그리기 - 최근 쓴 것 머리가 맨 위 · 그다음 묶음 머리(문서 · 서식)", [...h.matchAll(/class="gh"[^>]*>([^<]+)</g)].map((m) => m[1]), ["최근 쓴 것", "문서", "서식"]);
  eq("그리기 - 줄 role option · 첫 줄 on + aria-selected · 단축키 표시", [/class="it on" role="option" id="cmdpal-o0" aria-selected="true"/.test(h), /<span class="k">Ctrl\+S<\/span>/.test(h)], [true, true]);
  eq("그리기 - 못 쓰는 줄은 dis + aria-disabled + 까닭", /class="it dis"[^>]*aria-disabled="true"[^>]*>.*?<span class="why">까닭<\/span>/.test(h), true);
  eq("aria-activedescendant = 짚은 줄(초점은 검색 칸에 그대로)", q.attrs["aria-activedescendant"], "cmdpal-o0");
  const key = (k, o) => { const e = { key: k, preventDefault() {}, stopPropagation() { this.stopped = true; }, ...(o || {}) }; q.fire("keydown", e); return e; };
  const e1 = key("ArrowDown");
  eq("↓ - 다음 줄 · 키는 편집기로 새지 않는다(stopPropagation)", [q.attrs["aria-activedescendant"], !!e1.stopped], ["cmdpal-o1", true]);
  key("ArrowDown"); key("Enter");
  eq("못 쓰는 줄에서 Enter - 실행 안 함 · 창은 그대로", [ran, C.isOpen()], [[], true]);
  key("ArrowUp"); key("ArrowUp"); key("Enter");
  eq("Enter - 실행 · 창 닫힘 · 최근 쓴 것에 앞으로", [ran, C.isOpen(), store.get("nexa-cmd-recent-page")], [["b"], false, "b"]);
  C.open(opener);
  const q2 = DOC.body.children.find((x) => x.id === "cmdpal").querySelector("input");
  q2.value = "가"; q2.fire("input", {});
  eq("글을 치면 바로 걸러짐(묶음 머리는 찾을 때 최근 대신 원래 묶음)", [...DOC.body.children.find((x) => x.id === "cmdpal").querySelector(".list").innerHTML.matchAll(/class="l">([^<]+)</g)].map((m) => m[1]), ["가 명령"]);
  DOC.activeElement = DOC.body;
  q2.fire("keydown", { key: "Escape", preventDefault() {}, stopPropagation() {} });
  eq("Esc - 닫고 초점은 연 단추로(nexa-prefs backTarget 규칙)", [C.isOpen(), DOC.activeElement === opener], [false, true]);
  C.open(opener); C.open(opener);
  eq("다시 열기(Alt+Q · 🔍 두 번) = 닫기", C.isOpen(), false);
  const { C: C2 } = fresh();
  C2.app("slide", { off: () => true }); C2.add([{ id: "x", label: "x", run() {} }]); C2.open();
  eq("off() 가 참이면(발표 중 등) 열지 않는다", C2.isOpen(), false);
  const { C: C3, w: w3 } = fresh();
  C3.app("page", {}); C3.add([{ id: "x", label: "x", run() {} }]);
  const ev = (o) => ({ key: "q", code: "KeyQ", altKey: true, ctrlKey: false, metaKey: false, shiftKey: false, preventDefault() { this.pd = true; }, stopPropagation() {}, ...o });
  const a1 = ev(); C3._onKey(a1);
  eq("Alt+Q - 연다(막고) · 한글 자판(e.key 'ㅂ' · code KeyQ)도", [C3.isOpen(), !!a1.pd], [true, true]);
  C3._onKey(ev({ key: "ㅂ" }));
  eq("Alt+Q 다시 - 닫는다", C3.isOpen(), false);
  const a3 = ev({ ctrlKey: true }); C3._onKey(a3); const a4 = ev({ altKey: false }); C3._onKey(a4);
  eq("Ctrl+Alt+Q · Q 만 - 건드리지 않는다", [C3.isOpen(), !!a3.pd, !!a4.pd], [false, false, false]);
  w3.NexaKeys = { isOpen: () => true }; C3._onKey(ev());
  eq("단축키 창이 떠 있으면 Alt+Q 는 그 창에 맡긴다", C3.isOpen(), false);
}
// ---------------------------------------------------------------- 3. 넣기 패널 - 묶음 · 타일 · 화면 메뉴 안
{
  const { C } = fresh();
  let got = null;
  C.app("sheet", { openMenu: (anchor, items, o) => { got = { anchor, items, o }; return {}; }, closeMenu: () => {} });
  C.add([
    { id: "ins:shape:rect", insKey: "shape:rect", label: "사각형", ins: "도형", icon: "▭", run() {} },
    { id: "ins:shape:arrow", label: "화살표", ins: "도형", icon: "→", kw: "arrow", run() {} },
    { id: "ins:chart:pie", label: "원형", ins: "차트", run() {}, disabled: () => true, why: "범위를 고른 뒤" },
    { id: "sortAsc", label: "정렬", run() {} },
  ]);
  eq("insGroups - ins 가 있는 것만 · 처음 나온 묶음 차례", C.insGroups().map(([g, cs]) => [g, cs.map((c) => c.id)]), [["도형", ["ins:shape:rect", "ins:shape:arrow"]], ["차트", ["ins:chart:pie"]]]);
  const btn = fakeEl("button");
  C.insert(btn);
  const html = got && got.items[0].html;
  eq("패널 = 화면 메뉴 안(openMenu(단추, [{html, bind}]))", [got && got.anchor === btn, got && typeof got.items[0].bind], [true, "function"]);
  eq("패널 - .inspanel role dialog · 검색 칸 .insq · 묶음 .insg[data-g] (슬라이드 시나리오 선택자 그대로)", [/class="inspanel" role="dialog"/.test(html), /class="insq"/.test(html), [...html.matchAll(/class="insg" data-g="([^"]+)"/g)].map((m) => m[1])], [true, true, ["도형", "차트"]]);
  eq("타일 - .tile[data-ins] = insKey(기본 = id 에서 'ins:' 뺀 것) · data-kw = 이름 + 낱말(소문자)", [...html.matchAll(/class="tile" role="option" data-ins="([^"]+)" data-kw="([^"]+)"/g)].map((m) => [m[1], m[2]]), [["shape:rect", "사각형 "], ["shape:arrow", "화살표 arrow"], ["chart:pie", "원형 "]]);
  eq("못 쓰는 타일 - disabled · 풍선말에 까닭", /data-ins="chart:pie"[^>]*title="원형 - 범위를 고른 뒤"[^>]*disabled/.test(html), true);
  C.insert(btn, { only: ["차트"] });
  eq("only - 그 묶음만", [...got.items[0].html.matchAll(/data-g="([^"]+)"/g)].map((m) => m[1]), ["차트"]);
}
// ---------------------------------------------------------------- 4. 세 편집기 · 공용 진입점(원문)
const studio = read("studio.js"), page = read("page.js"), sheet = read("sheet.js"), menu = read("menu.js"), server = read("server.py"), keys = read("nexa-keys.js"), shell = read("nexa-shell.js");
const html = { slide: read("index.html"), page: read("page.html"), sheet: read("sheet.html") };
{
  eq("세 화면 - 🔍 단추(#cmdBtn · title · aria-label '기능 찾기 (Alt+Q)') 가 ⋯ 바로 앞", Object.values(html).map((h) => /<button class="ib" id="cmdBtn" type="button" title="기능 찾기 \(Alt\+Q\)" aria-label="기능 찾기 \(Alt\+Q\)">🔍<\/button><!--[^\n]*-->\n\s*<button[^>]*id="moreBtn"|<button class="ib" id="cmdBtn" type="button" title="기능 찾기 \(Alt\+Q\)" aria-label="기능 찾기 \(Alt\+Q\)">🔍<\/button><!--[^\n]*-->\n\s*<button id="moreBtn"/.test(h)), [true, true, true]);
  eq("＋ 넣기 ▾ 단추 - 슬라이드 #addBtn · 시트 data-t=insert", [/id="addBtn"[^>]*>＋ 넣기 ▾</.test(html.slide), /data-t="insert"[^>]*>＋ 넣기 ▾</.test(html.sheet)], [true, true]);
  eq("페이지 - 단추를 더하지 않고(넓은 창 예산 · toolbar_prio_check) 삽입 단추(data-act=xref)의 이름표 = 넣기 · title", [/data-act="insert"/.test(html.page), /data-act="xref" title="표 · 그림 · 도형 · 목차 · 기호 넣기">넣기<\/button>/.test(html.page)], [false, true]);
  eq("페이지 넣기 메뉴 - 맨 위(머리 다음) '모두 보기 · 찾기…' = 같은 패널 · 그 아래 구분선 · 기존 항목(기호 · 목차 …) 그대로", /\{ h: "삽입 - [^\n]*\n\s*\.\.\.\(window\.NexaCmd && NexaCmd\.ready\(\) \? \[\{ label: "모두 보기 · 찾기…", act: \(\) => NexaCmd\.insert\(anchor\) \}, "-"\] : \[\]\),[^\n]*\n\s*\{ label: "기호…"/.test(fnOf(page, "xrefMenu")), true);
  eq("시트 골라 붙여넣기 - 가짜 키 대신 공용 함수(DRW.pasteSpecial = nexa-objects openSpecial · Ctrl+Alt+V 와 같은 함수) · 세 편집기에 가짜 키 이벤트 없음", [/DRW\.pasteSpecial\(\)/.test(fnOf(sheet, "sheetCommands")), /openSpecial\(e\);/.test(read("nexa-objects.js")), /pasteSpecial: \(\) => openSpecial\(null\)/.test(read("nexa-objects.js")), [studio, page, sheet].some((s) => /new KeyboardEvent\(/.test(s))], [true, true, true, false]);
  eq("시트 ＋ 넣기 - 📊 차트 ▾ 바로 앞 · 오래 남는 차례(data-prio 9) · 풍선말", /<button class="ib" data-t="insert" data-prio="9" title="도형 · 그림 · 글 상자 · 차트 넣기"[^\n]*\n\s*<button class="ib" data-t="chart"/.test(html.sheet), true);
  eq("페이지 '삽입'(data-act=xref) 단추는 그대로(시나리오가 그 메뉴를 쓴다) · 표 · 그림 · 도형 빠른 단추도", ['data-act="xref"', 'data-act="table"', 'data-act="image"', 'data-act="shape"'].map((s) => html.page.includes(s)), [true, true, true, true]);
  eq("세 화면 - nexa-cmd.js 를 nexa-prefs.js 뒤 · 사전 en.cmd.js 를 en.prefs.js 뒤에", Object.values(html).map((h) => /nexa-prefs\.js"><\/script>[^\n]*\n<script src="nexa-cmd\.js">/.test(h) && /en\.prefs\.js"><\/script>[^\n]*\n<script src="i18n\/en\.cmd\.js">/.test(h)), [true, true, true]);
  eq("세 화면 - 편집기 js 보다 앞에 싣는다", [["slide", "studio.js"], ["page", "page.js"], ["sheet", "sheet.js"]].map(([k, f]) => html[k].indexOf('src="nexa-cmd.js"') < html[k].indexOf(`src="${f}"`)), [true, true, true]);
  eq("페이지 · 시트 번역 범위에 #cmdpal · .inspanel", [html.page, html.sheet].map((h) => /data-i18n-scope="[^"]*#cmdpal, \.inspanel"/.test(h)), [true, true]);
  eq("편집기 등록 - NexaCmd.app(이름) + add(등록표 함수)", [/NexaCmd\.app\("slide", \{ openMenu, closeMenu, recentKey: "nexa-cmd-recent"/.test(studio) && studio.includes("NexaCmd.add(slideCommands)"), /NexaCmd\.app\("page", \{ openMenu, closeMenu \}\)/.test(page) && page.includes("NexaCmd.add(pageCommands)"), /NexaCmd\.app\("sheet", \{ openMenu, closeMenu/.test(sheet) && sheet.includes("NexaCmd.add(sheetCommands)")], [true, true, true]);
  eq("⋯ 더보기 맨 위 '기능 찾기…'(Alt+Q)", [studio, page, sheet].map((s) => /\.onclick = \(e\) => (\{ const b = e\.currentTarget[^\n]*openMenu\(b, \[|openMenu\(e\.currentTarget, \[)\n\s*\.\.\.\(window\.NexaCmd \? \[\{ label: "기능 찾기…", key: "Alt\+Q"/.test(s) || /function moreMenu\(btn\) \{\n[^\n]*\n\s*openMenu\(btn, \[\n\s*\.\.\.\(window\.NexaCmd \? \[\{ label: "기능 찾기…", key: "Alt\+Q"/.test(s)), [true, true, true]);
  eq("☰ 서랍 '기능 찾기'(NexaCmd.ready() 일 때) · 누르면 NexaCmd.open(☰ 단추)", [/window\.NexaCmd && NexaCmd\.ready\(\) \? \[`<button type="button" class="nx-item" data-cmdfind>/.test(menu), /\[data-cmdfind\]"\)\) \{ close\(\); window\.NexaCmd\.open\(NOTICE\.btn\)/.test(menu)], [true, true]);
  eq("Alt+Q 는 모듈 한 곳(e.code KeyQ) · 슬라이드 Ctrl+K · / 는 같은 창", [/e\.code !== "KeyQ"/.test(SRC), /function commandPalette\(\) \{ NexaCmd\.open\(\); \}/.test(studio), /ctrl && kl === "k"\) \{ e\.preventDefault\(\); commandPalette\(\)/.test(studio), /k === "\/" && !ctrl\) \{ e\.preventDefault\(\); commandPalette\(\)/.test(studio)], [true, true, true, true]);
  eq("페이지 · 시트 Ctrl+K(링크)는 그대로", [/k === "k"\) \{ e\.preventDefault\(\); setLink\(\); \}/.test(page), /\["글자 서식", [^\n]*<kbd>Ctrl<\/kbd>\+<kbd>K<\/kbd> 링크"\]/.test(sheet)], [true, true]);
  eq("넣기 단추 · 메뉴 → NexaCmd.insert(단추)", [/NexaCmd\.insert\(anchor\)/.test(page), /t === "insert"\) \{ NexaCmd\.insert\(b\); return; \}/.test(sheet), /function addMenu\(btn\) \{ NexaCmd\.insert\(btn/.test(studio)], [true, true, true]);
  eq("슬라이드 - 옮긴 것: 옛 팔레트 · 옛 패널 본문 · 죽은 메뉴(shapeMenu · chartMenu · diagramMenu) 없음", ["function commandList(", "LS.get(\"cmd-recent\"", "function shapeMenu(", "function chartMenu(", "function diagramMenu(", "class=\"inspanel\""].map((s) => studio.includes(s)), [false, false, false, false, false, false]);
  eq("단축키 표 첫 줄 = 기능 찾기(NexaKeys.ROW.cmd) · 페이지 · 시트에 '넣기' 줄", [/const HELP = \[\n\s*NexaKeys\.ROW\.cmd,/.test(studio), /NexaKeys\.set\(\[NexaKeys\.ROW\.cmd, \["넣기", "도구 줄 표 · 그림 · 도형 · 넣기 ▸ 모두 보기 · 찾기…/.test(page), /NexaKeys\.set\(\[NexaKeys\.ROW\.cmd, \["넣기", "도구 줄 ＋ 넣기 ▾/.test(sheet), /cmd: \["기능 찾기", `\$\{K\("Alt"\)\}\+\$\{K\("Q"\)\}/.test(keys)], [true, true, true, true]);
  eq("ENGINE_UI 에 nexa-cmd.js · i18n/en.cmd.js", [/ENGINE_UI = \([^)]*"nexa-cmd\.js"/.test(server), /ENGINE_UI = \([^)]*"i18n\/en\.cmd\.js"/.test(server)], [true, true]);
  eq("메뉴 접근성 - role menu · menuitem · aria-activedescendant · ⋯ 넘침 단추 aria-expanded", [/m\.setAttribute\("role", "menu"\)/.test(shell), /role="menuitem"/.test(shell), /m\.setAttribute\("aria-activedescendant", b\.id\)/.test(shell), /more\.setAttribute\("aria-expanded", "false"\)/.test(shell)], [true, true, true, true]);
  eq("아이콘만 있는 머리줄 단추에 aria-label(⋯ · ▤ · ◧ · ↶ · ↷ · ☰)", [/id="moreBtn"[^>]*aria-label=/.test(html.slide) && /id="rightBtn"[^>]*aria-label=/.test(html.slide) && /id="railBtn"[^>]*aria-label=/.test(html.slide) && /id="undoBtn"[^>]*aria-label=/.test(html.slide) && /id="menuBtn"[^>]*aria-label=/.test(html.slide),
    /id="moreBtn"[^>]*aria-label=/.test(html.page) && /id="sideBtn"[^>]*aria-label=/.test(html.page) && /id="railBtn"[^>]*aria-label=/.test(html.page) && /data-act="undo"[^>]*aria-label=/.test(html.page) && /id="menuBtn"[^>]*aria-label=/.test(html.page),
    /id="moreBtn"[^>]*aria-label=/.test(html.sheet) && /id="sideBtn"[^>]*aria-label=/.test(html.sheet) && /id="undoBtn"[^>]*aria-label=/.test(html.sheet) && /id="menuBtn"[^>]*aria-label=/.test(html.sheet)], [true, true, true]);
  eq("시나리오 파일은 그대로 - 이 시험은 읽기만(옮긴 패널이 #menu .insq · .insg · .tile[data-ins] · #cmdpal input · .it.on .l 을 그대로 만든다)", [SRC.includes('class="insq"'), SRC.includes('class="insg" data-g='), SRC.includes('class="tile" role="option" data-ins='), SRC.includes('back.id = "cmdpal"'), SRC.includes('<span class="l">')], [true, true, true, true, true]);
}
// ---------------------------------------------------------------- 5. 등록표 - 실제 함수 본문을 돌려 본다(시트 · 페이지) · 슬라이드는 원문
const shapeW = { console }; shapeW.window = shapeW; vm.createContext(shapeW); vm.runInContext(read("nexa-shape.js"), shapeW);
const NexaShape = shapeW.NexaShape;
function evalReg(src, fn, consts, extra) {
  const body = consts.map((c) => constLine(src, c)).join("\n") + "\n" + fnOf(src, fn) + `\nreturn ${fn}();`;
  const env = Object.assign({ window: {}, NexaShape, CMT: null, $: () => null, S: { deck: { sheets: [{}] }, ti: 0 } }, extra || {});
  return new Function(...Object.keys(env), body)(...Object.values(env));
}
const sheetList = evalReg(sheet, "sheetCommands", ["WHY_FX", "WHY_FILL", "WHY_DV", "WHY_VBA", "WHY_TAB", "SHEET_SHAPE_ICON"], { sheetAlignOpt: () => ({ n: 0, frame: false, ed: "sheet" }), window: { NexaSheetChart: { insert() {} }, NexaPrefs: {}, Render: { chartKinds: [["column", "▮▮", "세로 막대"], ["pie", "◔", "원형"]] } } });
const pageList = evalReg(page, "pageCommands", ["WHY_BODY", "WHY_CELL", "PAGE_SHAPE_ICON"], { window: { NexaPrefs: {} }, CMT: { menuItem: () => ({}) }, pageAlignOpt: () => ({ n: 0, frame: true, ed: "page" }) });  // 맞춤 8개(0.26.57) - 고른 개체 수는 대역
const slideBody = fnOf(studio, "slideCommands");
{
  const sheetShapes = NexaShape.kindList("sheet").map(([k]) => "ins:shape:" + k), pageShapes = NexaShape.kindList("page").map(([k]) => "ins:shape:" + k);
  eq("시트 - kindList(\"sheet\") 의 도형이 모두 넣기 '도형' 묶음에(화살표 포함)", sheetShapes.map((id) => (sheetList.find((c) => c.id === id) || {}).ins), sheetShapes.map(() => "도형"));
  eq("시트 - 화살표가 들어 있다(사용자 요청의 계기)", sheetShapes.includes("ins:shape:arrow"), true);
  eq("시트 넣기 묶음 - 도형 · 글 상자 · 그림 · 차트 · 칸에 달기(링크 · 메모)", [...new Set(sheetList.filter((c) => c.ins).map((c) => c.ins))], ["도형", "글 상자 · 그림", "차트", "칸에 달기"]);
  eq("시트 - 차트 종류(Render.chartKinds)마다 타일", sheetList.filter((c) => /^ins:chart:/.test(c.id)).map((c) => c.id), ["ins:chart:column", "ins:chart:pie"]);
  eq("페이지 - kindList(\"page\") 의 도형이 모두 넣기 '도형' 묶음에 + 글 상자", [...pageShapes, "ins:textbox"].map((id) => (pageList.find((c) => c.id === id) || {}).ins), [...pageShapes, 0].map(() => "도형"));
  eq("페이지 넣기 묶음 - 표 · 그림 · 도형 · 쪽 · 참조 · 글 · 검토", [...new Set(pageList.filter((c) => c.ins).map((c) => c.ins))], ["표", "그림", "도형", "쪽", "참조", "글", "검토"]);
  eq("페이지 넣기 - 표 · 그림 · 쪽 나누기 · 목차 · 기호 · 책갈피 · 상호 참조 · 각주 · 미주 · 링크 · 댓글", ["ins:table", "ins:image", "ins:break", "ins:toc", "ins:symbol", "ins:bookmark", "ins:xref", "ins:fn", "ins:en", "ins:link", "ins:comment"].map((id) => pageList.some((c) => c.id === id)), Array(11).fill(true));
  const slideIds = [...slideBody.matchAll(/\{ id: "([a-zA-Z0-9]+)"/g)].map((m) => m[1]);
  eq("명령 수 - 슬라이드 · 페이지 · 시트 모두 30개 이상(넣기 타일 빼고)", [slideIds.length >= 30, pageList.filter((c) => !c.ins).length >= 30, sheetList.filter((c) => !c.ins).length >= 30], [true, true, true]);
  eq("슬라이드 - 전의 팔레트 25개 id 그대로 + ⋯ 더보기 항목(글꼴 세트 · 댓글 · 옵션 · 단축키 · 배치 초기화)", ["present", "presentCur", "pptx", "pdf", "share", "check", "aifix", "polish", "dupSlide", "delSlide", "group", "ungroup", "dup", "del", "front", "back", "maxi", "right", "rail", "zoomFit", "find", "import", "fmtcopy", "tidy", "charttbl", "help", "fonts", "comment", "prefs", "resetLayout"].filter((id) => !slideIds.includes(id)), []);
  eq("슬라이드 넣기 = insertItems 의 묶음 그대로(id ins:<종류> · insKey = data-ins · 묶음 ins = g)", /const ins = insertItems\(\)\.flatMap\(\(\[g, items\]\) => items\.map\(\(\[k, i, l, kw\]\) => \(\{ id: "ins:" \+ k, insKey: k, icon: i, label: `\$\{l\}`, group: `넣기 · \$\{g\}`, ins: g,/.test(slideBody), true);
  const { C } = fresh(); C.app("sheet", {}); C.add(sheetList);
  eq("시트 등록표로 찾기 - '화살표' · 'arrow' 모두 화살표 도형이 나온다", [C.search("화살표").some((c) => c.id === "ins:shape:arrow"), C.search("arrow").some((c) => c.id === "ins:shape:arrow")], [true, true]);
  eq("시트 등록표 - 못 쓰는 것에는 까닭(why)이 있다", sheetList.filter((c) => typeof c.disabled === "function" && !c.why).map((c) => c.id), []);
  eq("페이지 등록표 - 못 쓰는 것에는 까닭(why)이 있다", pageList.filter((c) => typeof c.disabled === "function" && !c.why).map((c) => c.id), []);
  eq("등록표 - 모든 항목에 run 함수 · id 겹침 없음", [[sheetList, pageList].every((l) => l.every((c) => typeof c.run === "function")), new Set(sheetList.map((c) => c.id)).size === sheetList.length, new Set(pageList.map((c) => c.id)).size === pageList.length], [true, true, true]);
}
// ---------------------------------------------------------------- 6. 영어 사전 - 새 글이 모두 있는가
{
  const w = { confirm() {}, prompt() {}, alert() {}, NEXA_LOCALES: undefined };
  const ctx = { window: w, navigator: { language: "en-US" }, location: { search: "?lang=en" }, localStorage: { getItem: () => null, setItem() {} }, URLSearchParams, WeakMap, Set, CustomEvent: function () {}, MutationObserver: function () { this.observe = () => {}; },
    document: { body: null, title: "", documentElement: { getAttribute: () => null }, addEventListener() {}, dispatchEvent() {} } };
  vm.createContext(ctx);
  Object.defineProperty(ctx, "NEXA_LOCALES", { get: () => w.NEXA_LOCALES, set: (v) => { w.NEXA_LOCALES = v; } });
  for (const f of ["i18n/en.js", "i18n/en.pages.js", "i18n/en.keys.js", "i18n/en.prefs.js", "i18n/en.cmd.js", "i18n.js"]) vm.runInContext(read(f), ctx, { filename: f });
  const I18N = w.I18N, ko = /[가-힣]/;
  const want = new Set();
  const addS = (s) => { if (s && ko.test(s)) want.add(String(s).trim()); };
  const { C } = fresh(); for (const v of Object.values(C.TXT)) if (!/<kbd>/.test(v)) addS(v);
  for (const piece of C.TXT.insHint.replace(/<kbd>[\s\S]*?<\/kbd>/g, "\u0000").split("\u0000")) addS(piece.replace(/<[^>]+>/g, ""));
  addS("최근 쓴 것");
  for (const l of [sheetList, pageList]) for (const c of l) { addS(c.label); addS(c.group); addS(c.why); addS(c.ins); }
  for (const m of slideBody.matchAll(/label: "([^"]+)"/g)) addS(m[1]);
  for (const m of studio.matchAll(/\bWHY_[A-Z0-9]+ = "([^"]+)"/g)) addS(m[1]);
  for (const m of slideBody.matchAll(/group: "([^"]+)"/g)) addS(m[1]);
  for (const m of studio.matchAll(/NexaCmd\.(?:app\("slide", \{[^\n]*|insert\(btn, \{ hint: )"([^"]+)"/g)) for (const p of m[1].replace(/<kbd>[\s\S]*?<\/kbd>/g, "\u0000").split("\u0000")) addS(p);
  for (const m of studio.matchAll(/placeholder: "([^"]+)", insPlaceholder: "([^"]+)"/g)) { addS(m[1]); addS(m[2]); }
  for (const h of Object.values(html)) { for (const m of h.matchAll(/(?:id="cmdBtn"|id="addBtn"|data-act="insert"|data-t="insert")[^>]*title="([^"]+)"[^>]*>([^<]*)</g)) { addS(m[1]); addS(m[2]); } }
  addS("기능 찾기…"); addS("기능 찾기");
  const miss = [...want].filter((s) => ko.test(I18N.t(s)));
  if (MISSING) { console.log(J(miss, null, 1)); process.exit(0); }
  eq(`영어 사전 - 새 글 ${want.size}개가 모두 번역된다(빠진 것)`, miss, []);
  const KW = I18N.t("기능 찾기 (Alt+Q)");
  eq("🔍 풍선말 영어", KW, "Find a feature (Alt+Q)");
}
console.log(`\n${n - bad}/${n} 통과`);
process.exit(bad ? 1 : 0);
