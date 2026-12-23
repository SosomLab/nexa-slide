// 옵션 창 공용(nexa-prefs.js NexaPrefs) 시험 - 화면 · 서버 없이 node 로(가짜 localStorage · 원문 검사).
// 등록 · 읽기 · 쓰기(끈 것만 "0" · 켜면 키 삭제) · 기본값 모두 켬 · store 항목이 기존 키를 그대로 읽고 씀 · reset · 편집기별 묶음 · 설명과 영어 번역 ·
// 세 편집기와 menu.js 의 진입점 배선 · 항목마다 끄는 지점 배선(그 함수에서 항목 id 를 읽는가) · 번역 범위 선택자
// node studio/tests/nexa_prefs_check.js
const fs = require("fs"), path = require("path"), vm = require("vm"), dir = path.join(__dirname, "..");
let n = 0, bad = 0;
const J = JSON.stringify;
const eq = (name, got, want) => { n++; const ok = J(got) === J(want); if (!ok) bad++; console.log(`${ok ? "PASS" : "FAIL"} ${name}${ok ? "" : " :: " + J(got) + " ≠ " + J(want)}`); };
const read = (f) => fs.readFileSync(path.join(dir, f), "utf8");
const SRC = read("nexa-prefs.js");
/** 새 가짜 창 + NexaPrefs - store = localStorage 내용(Map) */
function fresh(init) {
  const store = new Map(Object.entries(init || {})), heard = [];
  const ls = { getItem: (k) => (store.has(k) ? store.get(k) : null), setItem: (k, v) => store.set(k, String(v)), removeItem: (k) => store.delete(k) };
  const w = { localStorage: ls, console, addEventListener: (t, f) => heard.push([t, f]) };
  w.window = w; vm.createContext(w); vm.runInContext(SRC, w);
  return { P: w.NexaPrefs, store, w, heard };
}
/** 함수 본문(들여쓰기 2칸 이상의 function 이름 { … } - 같은 들여쓰기의 } 까지) */
function fnOf(src, name) {
  const L = src.split("\n"), a = L.findIndex((l) => new RegExp(`^ *(async )?function ${name}\\(`).test(l)); if (a < 0) return "";
  const ind = L[a].match(/^ */)[0];
  if (/\}\s*(\/\/.*)?$/.test(L[a]) && !/\{\s*(\/\/.*)?$/.test(L[a])) return L[a];  // 한 줄 함수
  const b = L.findIndex((l, i) => i > a && l === ind + "}"); return L.slice(a, b + 1).join("\n");
}
/** 편집기 원문의 등록 묶음(`  if (window.NexaPrefs) {` ~ 같은 들여쓰기 `  }`) */
function regBlock(src) {
  const L = src.split("\n"), a = L.findIndex((l) => l === "  if (window.NexaPrefs) {"); if (a < 0) return "";
  const b = L.findIndex((l, i) => i > a && l === "  }"); return L.slice(a + 1, b).join("\n");
}

// ---------------------------------------------------------------- 1. 등록 · 읽기 · 쓰기
{
  const { P, store } = fresh();
  eq("모듈 - 내보낸 함수", ["app", "add", "get", "set", "reset", "common", "open", "close", "isOpen", "ready"].map((k) => typeof P[k]), Array(10).fill("function"));
  eq("등록 전 - ready() = false · 모르는 항목 = 켬", [P.ready(), P.get("nothing")], [false, true]);
  P.app("sheet");
  const seen = [];
  P.add({ id: "a", group: "시트", label: "가", help: "설명", apply: (on) => seen.push(["a", on]) });
  P.add({ id: "b", group: "시트", label: "나", help: "설명" });
  eq("등록 뒤 - ready() · 기본 켬(def 없음 = true)", [P.ready(), P.get("a"), P.get("b")], [true, true, true]);
  P.set("a", false);
  eq("끄기 - 키 nexa-perf-sheet-a = \"0\" · 읽으면 끔 · apply(false)", [store.get("nexa-perf-sheet-a"), P.get("a"), seen], ["0", false, [["a", false]]]);
  P.set("a", true);
  eq("켜기 - 키를 지운다(기본이 켬) · apply(true)", [store.has("nexa-perf-sheet-a"), P.get("a"), seen.length], [false, true, 2]);
  store.set("nexa-perf-sheet-b", "0");
  const { P: P2 } = fresh({ "nexa-perf-sheet-b": "0" }); P2.app("sheet"); P2.add({ id: "b", group: "시트", label: "나", help: "설명" });
  eq("다시 열면 - 저장한 끔을 그대로(동기 읽기)", P2.get("b"), false);
  P.set("a", false); P.set("b", false);
  P.reset("perf");
  eq("reset(perf) - 모두 기본값(켬) · 키 없음", [P.get("a"), P.get("b"), [...store.keys()].filter((k) => k.startsWith("nexa-perf-")).length], [true, true, 0]);
  eq("다른 편집기 키는 섞이지 않는다(app 이 키 가운데 말)", P.KEY("page", "a"), "nexa-perf-page-a");
}
// ---------------------------------------------------------------- 2. store 항목(기존 키 그대로)
{
  const { P, store } = fresh({ "nexa-clipPng": "0", "nexa-pageChgOff": "1", nexaPageRail: "0" });
  P.app("page");
  const side = { offs: [] }; side.setOff = (o) => side.offs.push(o);
  const live = { n: 0, redraw() { this.n++; } };
  P.common({ chgKey: "nexa-pageChgOff", side: () => side, live: () => live });
  eq("공통 세 항목 - 이름 · 설명 · 묶음 '공통'은 모듈이 채운다", ["clipPng", "changes", "presence"].map((id) => { const o = P.items().find((x) => x.id === id); return [o.group, !!o.label, !!o.help]; }), [["공통", true, true], ["공통", true, true], ["공통", true, true]]);
  eq("clipPng - 기존 키 nexa-clipPng \"0\" = 끔(nexa-clip.js pngOn 과 같은 뜻)", P.get("clipPng"), false);
  P.set("clipPng", true);
  eq("clipPng 켜기 - 기존 키에 \"1\"(골라 붙여넣기 창의 스위치와 같은 값) · 새 키 없음", [store.get("nexa-clipPng"), store.has("nexa-perf-page-clipPng")], ["1", false]);
  eq("changes - 기존 키 nexa-pageChgOff \"1\" = 끔", P.get("changes"), false);
  P.set("changes", true);
  eq("changes 켜기 - 기존 키를 지운다 · 옆 패널 setOff(false)", [store.has("nexa-pageChgOff"), side.offs], [false, [false]]);
  P.set("changes", false);
  eq("changes 끄기 - 기존 키 \"1\" · setOff(true)", [store.get("nexa-pageChgOff"), side.offs], ["1", [false, true]]);
  P.set("guides", false);
  eq("guides(맞춤 안내선) 끄기 - 세 편집기 공용 키 nexa-guides \"0\" · 켜면 키를 지운다 · 탭 edit", [store.get("nexa-guides"), (P.set("guides", true), store.has("nexa-guides")), P.items().find((o) => o.id === "guides").tab], ["0", false, "edit"]);
  P.set("presence", false);
  eq("presence 끄기 - 새 키 \"0\" · 실시간 연결 redraw", [store.get("nexa-perf-page-presence"), live.n], ["0", 1]);
  const page = read("page.js"), blk = regBlock(page);
  const S = { deck: null }, calls = [];
  new Function("NexaPrefs", "LS", "SIDE", "LIVE", "S", "toggleRail", "pageInfo", "localStorage", blk.replace(/^\s*NexaPrefs\.app\("page"\);\s*$/m, "").replace(/^\s*NexaPrefs\.common\([^\n]*$/m, ""))(P, null, null, null, S, (on) => calls.push(on), () => {}, { getItem: (k) => (store.has(k) ? store.get(k) : null), setItem: (k, v) => store.set(k, String(v)) });
  eq("rail - 기존 키 nexaPageRail \"0\" = 끔(⋯ 더보기 · Ctrl+Shift+\\ 와 같은 값)", P.get("rail"), false);
  P.set("rail", true);
  eq("rail 켜기 - nexaPageRail \"1\" · toggleRail(true) 로 바로 보임", [store.get("nexaPageRail"), calls], ["1", [true]]);
  P.reset("perf");
  eq("reset - store 항목도 기본값으로(clipPng \"1\" · changes 키 없음 · rail \"1\")", [store.get("nexa-clipPng"), store.has("nexa-pageChgOff"), store.get("nexaPageRail"), P.items().every((o) => P.get(o.id))], ["1", false, "1", true]);
}
// ---------------------------------------------------------------- 3. 편집기별 항목 - 묶음 · 기본값 · 설명 · 영어
const en = (() => { const w = { console }; w.window = w; vm.createContext(w); for (const f of fs.readdirSync(path.join(dir, "i18n")).filter((f) => f.endsWith(".js"))) vm.runInContext(fs.readFileSync(path.join(dir, "i18n", f), "utf8"), w); return w.NEXA_LOCALES.en.dict; })();
const ED = {
  slide: { file: "studio.js", groups: ["공통", "슬라이드"], ids: ["clipPng", "changes", "presence", "guides", "autoCheck", "liveThumbs", "overflowHint", "langTag"] },
  page: { file: "page.js", groups: ["공통", "페이지"], ids: ["clipPng", "changes", "presence", "guides", "rail", "liveRail", "liveCount"] },
  sheet: { file: "sheet.js", groups: ["공통", "시트", "시트 · 고급(문제가 있을 때만 끄세요)"], ids: ["clipPng", "changes", "presence", "guides", "statusSum", "formulaHelp", "dvMarks", "liveCharts", "incCalc", "cfFast"] },
};
for (const [app, e] of Object.entries(ED)) {
  const src = read(e.file), blk = regBlock(src), { P, store } = fresh();
  eq(`${app} - 등록 묶음이 있다 · 편집기 이름 ${app}`, [!!blk, new RegExp(`NexaPrefs\\.app\\("${app}"\\)`).test(blk)], [true, true]);
  const LS = { get: (k, d) => (store.has("nexa-" + k) ? store.get("nexa-" + k) : d), set: (k, v) => store.set("nexa-" + k, v) };
  new Function("NexaPrefs", "LS", "SIDE", "LIVE", "S", "calcFlags", "window", blk)(P, LS, null, null, {}, () => {}, {});
  const list = P.items();
  eq(`${app} - 항목 id(차례)`, list.map((o) => o.id), e.ids);
  eq(`${app} - 보이는 묶음 = 공통 + 이 편집기 것만(공통이 먼저)`, P.groups("perf").map(([g]) => g), e.groups);
  eq(`${app} - 기본값이 모두 켬 · 처음 읽으면 모두 켬`, [list.every((o) => o.def === true), list.every((o) => P.get(o.id) === true)], [true, true]);
  eq(`${app} - 모든 항목에 이름과 설명(끄면 …)`, list.filter((o) => !o.label || !o.help || !/^끄면 /.test(o.help)).map((o) => o.id), []);
  const words = [...new Set([...list.flatMap((o) => [o.label, o.help]), ...e.groups, "옵션", "성능", "편집", "닫기", "모두 켜기(기본값)", "끄면 그 기능을 쓰지 않아 화면이 가벼워집니다. 문서 내용 · 저장 · 내보내기 결과는 바뀌지 않습니다.", "다시 열면 적용"])];
  eq(`${app} - 창의 글이 모두 영어 사전에(i18n/en*.js dict)`, words.filter((s) => !en[s]), []);
  eq(`${app} - 탭은 '성능' · '편집'(맞춤 안내선 하나 - 0.26.57)`, [[...new Set(list.map((o) => o.tab))], list.filter((o) => o.tab === "edit").map((o) => o.id), P.groups("edit").map(([g]) => g)], [["perf", "edit"], ["guides"], ["공통"]]);
}
eq("진입점 글 '옵션…' · 서랍 '옵션' · 지난 검사 안내도 영어 사전에", ["옵션…", "옵션", "지난 검사 결과입니다 - 저장할 때마다 자동 검사를 껐습니다(옵션). [다시 검사]로 새로 봅니다", "지난 검사 결과 - 저장할 때마다 자동 검사를 껐습니다(옵션)"].filter((s) => !en[s]), []);

// ---------------------------------------------------------------- 4. 진입점 배선(원문)
const studio = read("studio.js"), page = read("page.js"), sheet = read("sheet.js"), sx = read("sheetx.js"), menu = read("menu.js"), live = read("nexa-live.js"), side = read("nexa-side.js"), sside = read("sheetside.js");
const optItem = /\.\.\.\(window\.NexaPrefs \? \[\{ label: "옵션…", act: \(\) => NexaPrefs\.open\(\) \}\] : \[\]\),[^\n]*\n\s*\{ label: "편집기 화면 배치 초기화"/;
eq("⋯ 더보기 - 세 편집기 같은 자리('편집기 화면 배치 초기화' 바로 위)에 '옵션…'", [optItem.test(fnOf(studio, "moreMenu")), optItem.test(page), optItem.test(sheet)], [true, true, true]);
eq("☰ 서랍 - NexaPrefs.ready() 일 때만 '옵션' · 누르면 닫고 NexaPrefs.open()", [/window\.NexaPrefs && NexaPrefs\.ready\(\) \? \[`<button type="button" class="nx-item" data-prefs>\$\{icon\("gear"\)\}<span>옵션<\/span><\/button>`\] : \[\]/.test(menu), /if \(e\.target\.closest\("\[data-prefs\]"\)\) \{ close\(\); window\.NexaPrefs\.open\(null, NOTICE\.btn\); return; \}/.test(menu)], [true, true]);
// 배치 초기화 본문 - 0.26.54 부터 함수 하나(⋯ 더보기 · 기능 찾기가 같이 부른다: resetLayout · resetPageLayout · resetSheetLayout)
const reset = [fnOf(studio, "resetLayout"), fnOf(page, "resetPageLayout"), fnOf(sheet, "resetSheetLayout")];
eq("⋯ 더보기 '편집기 화면 배치 초기화' = 그 함수(세 편집기)", [/label: "편집기 화면 배치 초기화", act: resetLayout \}/.test(studio), /label: "편집기 화면 배치 초기화", act: resetPageLayout \}/.test(page), /label: "편집기 화면 배치 초기화", act: resetSheetLayout \}/.test(sheet)], [true, true, true]);
eq("화면 배치 초기화는 성능 키를 지우지 않는다(배치가 아님)", reset.map((l) => /perf/.test(l)), [false, false, false]);
for (const [h, ed] of [["index.html", "studio.js"], ["page.html", "page.js"], ["sheet.html", "sheet.js"]]) {
  const s = read(h), at = (re) => s.search(re);
  eq(`${h} - 사전 en.prefs.js 는 i18n.js 앞 · nexa-prefs.js 는 nexa-keys.js 뒤 · ${ed} 앞`, [at(/<script src="i18n\/en\.prefs\.js">/) >= 0 && at(/<script src="i18n\/en\.prefs\.js">/) < at(/<script src="i18n\.js">/), at(/<script src="nexa-prefs\.js">/) > at(/<script src="nexa-keys\.js">/), at(/<script src="nexa-prefs\.js">/) < at(new RegExp(`<script src="${ed.replace(".", "\\.")}">`))], [true, true, true]);
}
eq("번역 범위 - 시트 · 페이지 html 의 data-i18n-scope 에 .nxp-back(옵션 창 바깥 상자)", ["page.html", "sheet.html"].map((h) => { const m = read(h).match(/data-i18n-scope="([^"]*)"/); return !!m && m[1].split(",").map((x) => x.trim()).includes(".nxp-back"); }), [true, true]);
eq("창 - 바깥 상자 class 'nxp-back dlg'(편집기 키 가드) · aria-modal · Esc 닫기 · Tab 가둠 · 바깥 누름 닫기 · 창의 keydown 은 창에서 멈춤", [/back\.className = "nxp-back dlg"/.test(SRC), /aria-modal="true"/.test(SRC), /e\.key === "Escape"\) \{ e\.preventDefault\(\); close\(\);/.test(SRC), /e\.key === "Tab"\) \{/.test(SRC), /if \(e\.target === back\) \{ e\.preventDefault\(\); close\(\); \}/.test(SRC), /function onKey\(e\) \{\n\s*e\.stopPropagation\(\);/.test(SRC)], [true, true, true, true, true, true]);
eq("창 - 색은 공용 변수(nexa-shell.css --card · --ink · --ink2 · --line · --p · --tone2)", ["--card", "--ink,", "--ink2", "--line", "--p,", "--tone2"].map((v) => SRC.includes("var(" + v)), [true, true, true, true, true, true]);
eq("창 - 체크를 바꾸면 바로 set(저장 + apply) · 모두 켜기 = reset(지금 탭)", [/b = e\.target\.closest && e\.target\.closest\("input\[data-pref\]"\); if \(b\) set\(b\.dataset\.pref, b\.checked\);/.test(SRC), /data-reset"\)\) reset\(tabNow\)/.test(SRC)], [true, true]);

// ---------------------------------------------------------------- 5. 항목마다 끄는 지점(원문 - 그 함수에서 항목 id 를 읽는가)
eq("slide autoCheck - 저장 뒤(onSaved) · 합친 저장 뒤(onMerged) 는 checkSoon · checkSoon 이 PREF(autoCheck) 로 건너뛰고 지난 결과로 표시",
  [/onSaved: \(\) => \{ thumbFlush\(\); checkSoon\(\); \}/.test(studio), /renderAll\(\); checkSoon\(\);/.test(studio), /if \(PREF\("autoCheck"\)\) \{ scheduleCheck\(\); return; \}\n\s*if \(S\.check && !S\.check\.stale\) \{ S\.check\.stale = true; renderCheck\(\); \}/.test(fnOf(studio, "checkSoon")), /c\.stale \?/.test(fnOf(studio, "renderCheck"))], [true, true, true, true]);
eq("slide liveThumbs - afterChange 는 thumbSoon · thumbSoon 이 PREF(liveThumbs) · renderThumbs 가 모아 둔 것을 비움", [/renderCanvas\(\); thumbSoon\(S\.cur\);/.test(fnOf(studio, "afterChange")), /PREF\("liveThumbs"\)/.test(fnOf(studio, "thumbSoon")), /thumbWait\.clear\(\);/.test(fnOf(studio, "renderThumbs"))], [true, true, true]);
eq("slide overflowHint - startEdit 의 넘침 예상이 PREF(overflowHint) 를 본다", /el\.wrap\) && PREF\("overflowHint"\)\) \{/.test(fnOf(studio, "startEdit")), true);
eq("slide langTag - store 가 기존 LS langTag(\"1\" = 켬)를 그대로 · ⋯ 더보기 항목도 그대로", [/store: \{ key: "nexa-langTag", get: \(\) => LS\.get\("langTag", "1"\) === "1", set: \(on\) => LS\.set\("langTag", on \? "1" : "0"\) \}/.test(studio), /label: "코드 언어 이름표 표시", on: LS\.get\("langTag", "1"\) === "1"/.test(studio)], [true, true]);
eq("slide changes - 판이 바뀌어도 표시를 끈 동안은 원장을 읽지 않음(SIDE.paused)", /if \(SIDE\.paused\(\)\) SIDE\.P\.loaded = false; else await SIDE\.loadChanges\(\);/.test(studio), true);
eq("page liveRail - railSoon 의 기본 지연이 PREF(liveRail) 끔이면 3초", /ms === undefined \? \(PREF\("liveRail"\) \? 500 : 3000\) : ms/.test(fnOf(page, "railSoon")), true);
eq("page liveCount - pageInfo 가 PREF(liveCount) 끔이면 멈춘 뒤 센다(쪽 수는 그대로)", [/PREF\("liveCount"\)/.test(fnOf(page, "pageInfo")), /\$\{S\.pages \|\| 1\}쪽/.test(fnOf(page, "pageInfo"))], [true, true]);
eq("sheet statusSum - onSel 이 PREF(statusSum) 끔이면 훑지 않고 합계 자리를 비움", /if \(!PREF\("statusSum"\)\) \{ bar\.hidden = true; return; \}/.test(fnOf(sx, "onSel")), true);
eq("sheet formulaHelp - acUpdate 가 PREF(formulaHelp) 끔이면 상자를 닫음(acKey 는 목록이 없으면 키를 넘김)", [/if \(!ed \|\| !F \|\| !PREF\("formulaHelp"\)\) \{ acHide\(\); return; \}/.test(fnOf(sx, "acUpdate")), /if \(!b \|\| b\.hidden \|\| !AC\.list\.length\) return false;/.test(fnOf(sx, "acKey"))], [true, true]);
eq("sheet dvMarks - 표지 그리기만 NexaPrefs dvMarks 로(지운 뒤 끔이면 돌아감) · 켬/끔이 바뀌면 같은 판이어도 다시 · 내보냄", [/NexaPrefs\.get\("dvMarks"\)/.test(fnOf(sx, "dvMarks")), /t\.classList\.remove\("dvx"\);\n\s*if \(!on\) return;/.test(fnOf(sx, "dvMarks")), /"off:" \+ x\.G\.gen/.test(fnOf(sx, "dvMarks")), /acSync: acUpdate, dvMarks \};/.test(sx)], [true, true, true, true]);
eq("sheet liveCharts - renderDrawings 의 차트는 chartHtml · 끔이면 자리만 옮겨 지난 HTML · 멈춘 뒤 chartFlush", [/out\.push\(chartHtml\(d, drawId\(d, i\), x, y, sh\)\)/.test(fnOf(sheet, "renderDrawings")), /if \(PREF\("liveCharts"\)\)/.test(fnOf(sheet, "chartHtml")), /c\.html\.replace\(`style="left:\$\{c\.x\}px;top:\$\{c\.y\}px;`, `style="left:\$\{x\}px;top:\$\{y\}px;`\)/.test(fnOf(sheet, "chartHtml")), /chartT = setTimeout\(chartFlush, 1500\)/.test(fnOf(sheet, "chartHtml"))], [true, true, true, true]);
eq("sheet incCalc · cfFast - calcFlags 가 NexaCalc.incOff · cfOld 에 대입(등록 뒤 한 번) · cfFast 는 사전 결과를 버리고 다시 그림", [/NexaCalc\.incOff = !PREF\("incCalc"\); NexaCalc\.cfOld = !PREF\("cfFast"\);/.test(sheet), /\n    calcFlags\(\);\n  \}/.test(sheet), /apply: \(\) => \{ calcFlags\(\); if \(S\.deck\) \{ prepDrop\(\); renderGrid\(\); renderSel\(\); \} \}/.test(sheet)], [true, true, true]);
eq("common presence - nexa-live 가 NexaPrefs presence 끔이면 others() = [] · onPresence 를 부르지 않음 · 칩은 그대로 · redraw", [/const shown = \(\) => !window\.NexaPrefs \|\| NexaPrefs\.get\("presence"\);/.test(live), /renderChip\(\); if \(shown\(\)\) o\.onPresence && o\.onPresence\(others\);/.test(live), /others: \(\) => \(shown\(\) \? others : \[\]\),/.test(live), /redraw\(\) \{ if \(o\.onPresence\) o\.onPresence\(shown\(\) \? others : \[\]\); \}/.test(live)], [true, true, true, true]);
eq("common changes - nexa-side setOff(탭 단추와 같은 길) · paused 면 판이 바뀌어도 읽지 않음 · 시트는 NexaSheetSide.setOff", [/if \(t\.closest\("\[data-chg-off\]"\)\) return setOff\(!P\.off\);/.test(side), /if \(paused\(\)\) P\.loaded = false; else loadChanges\(\);/.test(side), /const paused = \(\) => !!P\.off && P\.tab !== "chg";/.test(side), /setOff\(off\) \{ if \(started && SIDE\) SIDE\.setOff\(off\); \}/.test(sside)], [true, true, true, true]);
eq("common changes - 세 편집기의 끄개 키 = nexa-side 의 표시 끄기 키(chgOff · pageChgOff · sheetChgOff)", [/chgKey: "nexa-chgOff"/.test(studio) && /keys: \{ filter: "chgFilter", off: "chgOff" \}/.test(studio), /chgKey: "nexa-pageChgOff"/.test(page) && /prefix: "page"/.test(page), /chgKey: "nexa-sheetChgOff"/.test(sheet) && /prefix: "sheet"/.test(sside)], [true, true, true]);
eq("common clipPng - 모듈의 store 키 = nexa-clip.js pngOn 의 키", [/const pngOn = \(\) => \{ try \{ return root\.localStorage\.getItem\("nexa-clipPng"\) !== "0";/.test(read("nexa-clip.js")), /LSR\("nexa-clipPng"\) !== "0"/.test(SRC)], [true, true]);
eq("설정 읽기는 동기 - NexaPrefs.get 에 await · Promise 없음(init_order_check)", /async|await|Promise/.test(fnOf(SRC, "get")), false);

// ---------------------------------------------------------------- 6. 닫은 뒤 초점 · 배치 초기화 · 다른 창의 기존 키 · 엔진 화면 목록
{
  const { P, w } = fresh();
  const el = (rects, inDoc = true) => ({ rects, inDoc, focus() {}, getClientRects() { return { length: this.rects }; } });
  const body = el(1), more = el(0), menuB = el(1), drawerBtn = el(0), gone = el(1, false), btn = el(1);
  const q = { "#moreBtn": more, "#menuBtn": menuB };
  w.document = { body, contains: (x) => !!x && x.inDoc, querySelector: (s) => q[s] || null };
  eq("초점 - 보이는 요소는 그대로 돌려준다", P.backTarget(btn) === btn, true);
  eq("초점 - 숨은 서랍 안 단추(상자 없음)면 ⋯ 숨음 → ☰ 단추", P.backTarget(drawerBtn) === menuB, true);
  more.rects = 1;
  eq("초점 - 닫힌 메뉴 항목(문서에 없음)이면 보이는 ⋯ 더보기 단추", P.backTarget(gone) === more, true);
  eq("초점 - body · 없음이면 대체 단추(body 로 떨어지지 않음)", [P.backTarget(body) === more, P.backTarget(null) === more], [true, true]);
  more.rects = 0; menuB.rects = 0;
  eq("초점 - 대체도 모두 숨었으면 null(그대로 둠)", P.backTarget(drawerBtn), null);
  eq("초점 - close() 가 backTarget 으로 돌려준다 · open(tab, ret) · 서랍은 ☰ 단추(NOTICE.btn)를 넘긴다", [/const to = backTarget\(prevFocus\);/.test(fnOf(SRC, "close")), /prevFocus = ret \|\| doc\.activeElement;/.test(SRC)], [true, true]);
}
{
  const studioRe = studio.match(/function resetLayout\(\) \{ ([^\n]*) location\.reload\(\); \}/);
  const { P, store } = fresh({ "nexa-langTag": "0", "nexa-mode": "draw", "nexa-norail": "1" });
  const ls = { getItem: (k) => (store.has(k) ? store.get(k) : null), setItem: (k, v) => store.set(k, String(v)), removeItem: (k) => store.delete(k) };
  new Function("localStorage", "LS", studioRe ? studioRe[1] : "throw 0")(ls, { set: (k, v) => store.set("nexa-" + k, v) });
  const LS = { get: (k, d) => (store.has("nexa-" + k) ? store.get("nexa-" + k) : d), set: (k, v) => store.set("nexa-" + k, v) };
  new Function("NexaPrefs", "LS", "SIDE", "LIVE", "S", "renderMarks", "renderProps", regBlock(studio))(P, LS, null, null, {}, () => {}, () => {});
  eq("slide 배치 초기화 - 키를 지운다(빈 값 아님) · 뒤에 langTag 가 켬(옵션 기본과 같음)", [store.has("nexa-langTag"), store.has("nexa-mode"), store.has("nexa-norail"), P.get("langTag")], [false, false, false, true]);
  eq("배치 초기화 - 세 편집기 모두 빈 값을 써 넣지 않는다(LS.set(…, \"\") · setItem(…, \"\") 없음)", reset.map((l) => /LS\.set\([^)]*""\)|setItem\([^)]*""\)/.test(l)), [false, false, false]);
}
{
  const { P, store, heard } = fresh();
  const fire = (key) => { for (const [t, f] of heard) if (t === "storage") f({ key }); };
  const LS = { get: (k, d) => (store.has("nexa-" + k) ? store.get("nexa-" + k) : d), set: (k, v) => store.set("nexa-" + k, v) };
  const marks = [], sp = { offs: [] }; sp.setOff = (o) => sp.offs.push(o);
  new Function("NexaPrefs", "LS", "SIDE", "LIVE", "S", "renderMarks", "renderProps", regBlock(studio))(P, LS, sp, null, {}, () => marks.push(LS.get("langTag", "1")), () => {});
  store.set("nexa-langTag", "0"); fire("nexa-langTag");
  eq("다른 창 - 기존 키 nexa-langTag 가 바뀌면 apply(renderMarks) 한 번 · 읽으면 끔", [marks, P.get("langTag")], [["0"], false]);
  store.set("nexa-chgOff", "1"); fire("nexa-chgOff");
  eq("다른 창 - 변경 표시 끄개 키(nexa-chgOff)도 setOff(true)", sp.offs, [true]);
  fire("nexa-unknown"); fire("nexa-perf-page-autoCheck");
  eq("다른 창 - 모르는 키 · 다른 편집기 키는 무시", [marks.length, sp.offs.length], [1, 1]);
  const { P: Q, store: st2, heard: h2 } = fresh();
  const rail = [];
  new Function("NexaPrefs", "LS", "SIDE", "LIVE", "S", "toggleRail", "pageInfo", "localStorage", regBlock(page))(Q, null, null, null, {}, (on) => rail.push(on), () => {}, { getItem: (k) => (st2.has(k) ? st2.get(k) : null), setItem: (k, v) => st2.set(k, String(v)) });
  st2.set("nexaPageRail", "0"); for (const [t, f] of h2) if (t === "storage") f({ key: "nexaPageRail" });
  eq("다른 창 - page rail(nexaPageRail) → toggleRail(false)", rail, [false]);
  eq("store 항목은 모두 key 를 단다(다른 창 반영)", [...P.items(), ...Q.items()].filter((o) => o.store && !o.store.key).map((o) => o.id), []);
  eq("기존 키를 쓰던 코드는 storage 이벤트를 따로 받지 않는다(두 번 적용 없음)", [studio, page, sheet, read("nexa-clip.js"), side].map((s) => /addEventListener\("storage"/.test(s)), [false, false, false, false, false]);
}
{
  const srv = read("server.py"), m = srv.match(/^ENGINE_UI = \(([^)]*)\)/m), list = m ? m[1].split(",").map((s) => s.trim().replace(/^"|"$/g, "")) : [];
  eq("server.py ENGINE_UI 에 nexa-prefs.js · i18n/en.prefs.js · i18n/en.keys.js(엔진 갱신 판정)", ["nexa-prefs.js", "i18n/en.prefs.js", "i18n/en.keys.js"].map((f) => list.includes(f)), [true, true, true]);
  eq("ENGINE_UI 의 파일이 모두 있다", list.filter((f) => !fs.existsSync(path.join(dir, f))), []);
}

console.log(`\n${n - bad}/${n} 통과`);
process.exit(bad ? 1 : 0);
