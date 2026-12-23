// 맞춤 · 간격 같게 · 맞춤 안내선 배선(0.26.57 · nexa-shape.js alignRow · alignItems · alignMenu · alignCommands · alignTo / nexa-prefs.js guides / 세 편집기 원문) 시험
//   화면 · 서버 없이 node 로(가짜 localStorage · 원문 정규식). 계산(alignPlan · resizeSnap · gapSnap …)은 nexa_objects_check.js 가 본다.
// node studio/tests/nexa_align_check.js
const fs = require("fs"), path = require("path"), vm = require("vm"), dir = path.join(__dirname, "..");
const store = new Map();
globalThis.localStorage = { getItem: (k) => (store.has(k) ? store.get(k) : null), setItem: (k, v) => store.set(k, String(v)), removeItem: (k) => store.delete(k) };
require(path.join(dir, "nexa-objects.js"));
require(path.join(dir, "nexa-format.js"));
require(path.join(dir, "nexa-shape.js"));
const S = globalThis.NexaShape, O = globalThis.NexaObjects;
let n = 0, bad = 0;
const J = JSON.stringify;
const eq = (name, got, want) => { n++; const ok = J(got) === J(want); if (!ok) bad++; console.log(`${ok ? "PASS" : "FAIL"} ${name}${ok ? "" : " :: " + J(got) + " ≠ " + J(want)}`); };
const read = (f) => fs.readFileSync(path.join(dir, f), "utf8");
const btns = (h) => [...h.matchAll(/<button type="button" class="nx-ord-b nx-al-b" ([^>]*)>/g)].map((m) => ({ how: (/data-nal-how="([^"]+)"/.exec(m[1]) || [])[1], title: (/title="([^"]*)"/.exec(m[1]) || [])[1], aria: (/aria-label="([^"]*)"/.exec(m[1]) || [])[1], off: / disabled/.test(m[1]), attr: m[1] }));
const offs = (h) => btns(h).map((b) => (b.off ? 0 : 1)).join("");

// ---- 1. 맞춤 줄 마크업 - 8단추(맞춤 6 + 간격 2) · title · aria-label · 그림 · disabled 규칙
const r2 = S.alignRow({ n: 2, frame: true, ed: "t", toLabel: "슬라이드에 맞춤" }), b2 = btns(r2);
eq("8단추 - 차례(l c r t m b dx dy) · aria-label = 이름 · 그림 SVG 8개 · 이름표 '맞춤' · role group", [b2.map((b) => b.how), b2.map((b) => b.aria), (r2.match(/<svg class="nx-al-i"/g) || []).length, r2.startsWith("<label>맞춤</label>"), /class="nx-al" role="group" aria-label="맞춤"/.test(r2)],
  [["l", "c", "r", "t", "m", "b", "dx", "dy"], ["왼쪽 맞춤", "가로 가운데 맞춤", "오른쪽 맞춤", "위쪽 맞춤", "세로 가운데 맞춤", "아래쪽 맞춤", "가로 간격 같게", "세로 간격 같게"], 8, true, true]);
eq("둘 고름(틀 있음 · 토글 끔) - 맞춤 6 켬 · 간격 2 끔(title 에 까닭 '셋 이상') · 토글 보임(끔)", [offs(r2), b2[6].title, /<input type="checkbox" data-nal-to="t">/.test(r2), /슬라이드에 맞춤<\/label>/.test(r2)],
  ["11111100", "가로 간격 같게 - 셋 이상 고른 뒤 쓸 수 있습니다", true, true]);
eq("둘 고름 + 토글 켬 - 간격도 켬 · 체크됨", [offs(S.alignRow({ n: 2, frame: true, toFrame: true, ed: "t" })), / checked>/.test(S.alignRow({ n: 2, frame: true, toFrame: true, ed: "t" }))], ["11111111", true]);
eq("셋 고름 - 모두 켬 · title = 이름만", [offs(S.alignRow({ n: 3, frame: true })), btns(S.alignRow({ n: 3, frame: true }))[0].title], ["11111111", "왼쪽 맞춤"]);
const r1 = S.alignRow({ n: 1, frame: true, toFrame: true });
eq("하나 고름(슬라이드 · 페이지) - 맞춤 6 켬(틀 기준) · 간격 끔 · 토글 없음(하나는 늘 틀 기준)", [offs(r1), /data-nal-to/.test(r1)], ["11111100", false]);
const s1 = S.alignRow({ n: 1, frame: false });
eq("시트 하나 고름 - 6단추 끔(title 까닭 '둘 이상 고른 뒤') · 간격 끔 · 토글 없음", [offs(s1), btns(s1)[0].title, /data-nal-to/.test(S.alignRow({ n: 3, frame: false }))], ["00000000", "왼쪽 맞춤 - 둘 이상 고른 뒤 쓸 수 있습니다", false]);
eq("0개(잠긴 것 · 선만) - 모두 끔 · 까닭", [offs(S.alignRow({ n: 0, frame: true })), btns(S.alignRow({ n: 0, frame: true }))[0].title], ["00000000", "왼쪽 맞춤 - 맞출 개체를 고른 뒤 쓸 수 있습니다"]);
eq("화면 속성 - 기본 data-nal · 슬라이드 data-alg · 페이지 data-po-al · bare = 이름표 없음", [/data-nal="l"/.test(r2), /data-alg="dx"/.test(S.alignRow({ n: 3, attr: (k) => `data-alg="${k}"` })), /data-po-al="m"/.test(S.alignRow({ n: 3, attr: (k) => `data-po-al="${k}"` })), S.alignRow({ n: 3, bare: true }).startsWith("<div")], [true, true, true, true]);
eq("그림 - 16px · currentColor · 기준선(path) + 막대 둘(rect) · 간격은 선 둘", [/width="16" height="16"/.test(S.alignIcon("l")), (S.alignIcon("l").match(/<path/g) || []).length, (S.alignIcon("l").match(/<rect/g) || []).length, (S.alignIcon("dx").match(/<path/g) || []).length, /currentColor/.test(S.alignIcon("m"))], [true, 1, 2, 2, true]);

// ---- 2. 메뉴 '맞춤 ›' · 기능 찾기 8개
{
  const ran = [], items = S.alignItems({ n: 2, frame: true, ed: "t", toLabel: "쪽에 맞춤", run: (h) => ran.push(h) }), real = items.filter((x) => x !== "-");
  eq("메뉴 항목 - 8개 + 구분선 · 같은 그림 · 간격 끔(둘) · 끝에 토글 '쪽에 맞춤' · act = run(how)", [real.length, items[6], real[0].svg === S.alignIcon("l"), real.slice(0, 8).map((x) => (x.disabled ? 0 : 1)).join(""), real[8].label, (real[2].act(), ran)], [9, "-", true, "11111100", "쪽에 맞춤", ["r"]]);
  real[8].act();
  eq("메뉴 토글 - 누르면 기억(nexa-alignTo:t = 1) · alignTo 읽기 · 다시 누르면 지움", [store.get("nexa-alignTo:t"), S.alignTo("t"), (S.alignItems({ n: 2, frame: true, ed: "t", toFrame: true }).filter((x) => x !== "-")[8].act(), store.has("nexa-alignTo:t"))], ["1", true, false]);
  const m = S.alignMenu({ n: 3, frame: false });
  eq("alignMenu = { label: 맞춤, sub } · 시트(틀 없음)는 토글 없음", [m.label, m.sub.filter((x) => x !== "-").length], ["맞춤", 8]);
  const cmds = S.alignCommands({ n: 1, frame: false, group: "개체", run: (h) => ran.push("c" + h) });
  eq("기능 찾기 8개 - id align:<how> · '맞춤: 왼쪽' 식 · 묶음 · kw(영어 포함) · 시트 하나 = 모두 disabled + why", [cmds.map((c) => c.id), cmds[0].label, cmds[7].label, cmds[0].group, /align .*distribute/.test(cmds[0].kw), cmds.every((c) => c.disabled && c.why)],
    [["align:l", "align:c", "align:r", "align:t", "align:m", "align:b", "align:dx", "align:dy"], "맞춤: 왼쪽", "맞춤: 세로 간격 같게", "개체", true, true]);
  eq("기능 찾기 - 셋이면 모두 쓸 수 있음 · run", [S.alignCommands({ n: 3, frame: true }).every((c) => !c.disabled && !c.why), (S.alignCommands({ n: 3, run: (h) => ran.push("c" + h) })[6].run(), ran.slice(-1)[0])], [true, "cdx"]);
  const menuSrc = read("nexa-shape.js");
  eq("NexaShape.menu - a.align 을 순서 항목 바로 뒤에", /if \(a\.order\) it\.push\("-", \.\.\.orderItems\(a\.order\)\);\n\s*if \(a\.align\) it\.push\(a\.align\);/.test(menuSrc), true);
  const it = S.menu({ shape: "rect", w: 1, h: 1 }, { title: "t", set: () => {}, order: () => {}, align: S.alignMenu({ n: 2, frame: true }) });
  eq("NexaShape.menu 결과 - 맨 뒤로 다음이 '맞춤 ›'", it[it.findIndex((x) => x && x.label === "맨 뒤로") + 1].label, "맞춤");
}

// ---- 3. 세 편집기 배선(원문)
const st = read("studio.js"), pg = read("page.js"), sh = read("sheet.js"), ss = read("sheetside.js"), ob = read("nexa-objects.js");
eq("슬라이드 - 속성 패널 맞춤 줄 = 공용(data-alg 그대로 · 하나 · 여럿) · 클릭 = alignDo · 위치 조정 메뉴 둘 · 개체 메뉴 · 기능 찾기",
  [/const alRow = NexaShape\.alignRow\(\{ \.\.\.slideAlign\(\), attr: \(k\) => `data-alg="\$\{k\}"` \}\);/.test(st), /\$\{NexaShape\.orderRow\(\{ attr: \(how\) => `data-z="\$\{how\}"`, can: zCan \}\)\}\$\{alRow\}/.test(st),
    /if \(b\.dataset\.alg && el\) \{ alignDo\(b\.dataset\.alg\); return; \}/.test(st), (st.match(/NexaShape\.alignMenu\(slideAlign\(\)\), "-",/g) || []).length, /order: zorder, align: NexaShape\.alignMenu\(slideAlign\(\)\)/.test(st), /\.\.\.NexaShape\.alignCommands\(slideAlign\(\)\),/.test(st)],
  [true, true, true, 2, true, true]);
eq("슬라이드 - 옛 항목 글 그대로(왼쪽 정렬 · 가로 중앙 · 왼쪽 맞춤 · 가로 같은 간격 · 같은 너비) · alignSel 그대로", ["\"왼쪽 정렬\"", "\"가로 중앙\"", "label: \"왼쪽 맞춤\"", "\"가로 같은 간격\"", "\"같은 너비\"", "function alignSel(k)"].map((s) => st.includes(s)), [true, true, true, true, true, true]);
eq("슬라이드 alignDo - 잠긴 것 · 선 제외 · 틀 1280×720 · 토글 · 공용 alignPlan · 한 단계", [/const alignEls = \(\) => selEls\(\)\.filter\(\(x\) => !x\.locked && !isLine\(x\)\);/.test(st), /NexaObjects\.alignPlan\(els\.map\(boxOf\), how, \{ frame: fr, toFrame: to \}\)/.test(st), /snapshot\(\); els\.forEach\(\(e, i\) => \{ e\.x = ps\[i\]\.x; e\.y = ps\[i\]\.y; \}\); afterChange\(\);/.test(st)], [true, true, true]);
eq("페이지 - 맞춤 줄(data-po-al · 순서 줄 바로 뒤 · 그림 · 도형 둘 다) · 클릭 · 메뉴 · 기능 찾기 · 실행 = OBJ.apply(commit → movedObj)",
  [(pg.match(/\$\{ordRow\(o\.id\)\}\$\{NexaShape\.alignRow\(\{ \.\.\.pageAlignOpt\(o\.id\), attr: \(how\) => `data-po-al="\$\{how\}"` \}\)\}/g) || []).length, /else if \(d\.poAl\) alignObjs\(d\.poAl, id\);/.test(pg), /order: \(how\) => objOrder\(id, how\), align: NexaShape\.alignMenu\(pageAlignOpt\(id\)\),/.test(pg),
    /\.\.\.NexaShape\.alignCommands\(\{ \.\.\.pageAlignOpt\(S\.obj\), group: "개체" \}\)/.test(pg), /return OBJ\.apply\(ids\.map\(/.test(pg), /return o && !o\.locked && !lined\(o\) && o\.rel !== "para";/.test(pg)],
  [2, true, true, true, true, true]);
eq("페이지 목표 - 같은 쪽 개체만 · 본문 왼 · 가운데 · 오른 + 쪽 가운데 세로선 · 본문 위 · 가운데 · 아래 가로선 · targetsOf", [/pageOf\(x\.id\) === pg\)/.test(pg), /x: \[b\.l, b\.l \+ b\.cw \/ 2, b\.l \+ b\.cw, b\.w \/ 2\], y: \[top \+ b\.t, top \+ b\.t \+ b\.ch \/ 2, top \+ b\.t \+ b\.ch\]/.test(pg), /guides: \(ids\) => objGuides\(ids\),/.test(pg)], [true, true, true]);
eq("시트 - 맞춤 줄(순서 줄 ord 뒤 · data-nal) · 클릭 = x.drawAlign · 메뉴 · 기능 찾기 · 선 제외 · 실행 = DRW.apply · 내보냄",
  [/\}\) \+ NexaShape\.alignRow\(x\.sheetAlignOpt\(\)\);/.test(ss), /if \(b\.dataset\.nal\) return x\.drawAlign\(b\.dataset\.nal\);/.test(ss), /order: drawOrder, align: NexaShape\.alignMenu\(x\.sheetAlignOpt\(\)\),/.test(ss),
    /\.\.\.NexaShape\.alignCommands\(\{ \.\.\.sheetAlignOpt\(\), group: "개체" \}\)/.test(sh), /!\(d\.type === "shape" && SHAPE_LINES\.includes\(d\.shape\)\)/.test(sh), /DRW\.apply\(ids\.map/.test(sh), /drawDelete, drawAlign, sheetAlignOpt,/.test(sh)],
  [true, true, true, true, true, true, true]);
eq("안내선 그리기 = 공용 guideHtml(슬라이드 #ov .guide · 페이지 mm · 시트 gShift) · 표시 묶음도 지운다", [/NexaObjects\.guideHtml\(gs, \{ cls: "guide", unit: "px", fullW: SW \+ "px", fullH: SH \+ "px" \}\)/.test(st), /NexaObjects\.guideHtml\(lines, \{ unit: "mm" \}\)/.test(pg), /#paper > \.nx-guide, #paper > \.nx-gmarks/.test(pg),
  /NexaObjects\.guideHtml\(lines, \{ unit: "px", dx: gShift\[0\], dy: gShift\[1\] \}\)/.test(sh), /#gridIn > \.nx-guide, #gridIn > \.nx-gmarks/.test(sh)], [true, true, true, true, true]);
eq("슬라이드 목표 = 한 함수(공용 배선 guides · 표 끌기 옛 길) · 안전 여백 · 묶음 자식 · 돌린 요소 감싸는 상자", [/guides: \(ids\) => slideTargets\(ids\),/.test(st), /drag\.gt = NexaObjects\.nearTargets\(slideTargets\(drag\.els\.map\(\(x\) => x\.id\)\), box, 40\)/.test(st), /S\.tokens && S\.tokens\.slide/.test(st), /x\.type === "group" && !rot/.test(st), /NexaObjects\.rotBox\(/.test(st),
  !/const tx = \[\[0, "edge"\]/.test(st)], [true, true, true, true, true, true]);
eq("슬라이드 규칙 - 크기 조절 안내선이 보는 비율 · 최소 4 · 선 · 돌림(resizeRect 와 같은 그림 규칙)", /ratio: x\.type === "image" \|\| x\.type === "icon" \? "keep" : "shift", min: 4, line: isLine\(x\), rot: ROTATABLE\(x\) \? \+x\.rot \|\| 0 : 0/.test(st), true);
eq("공용 attach - 크기 조절 뒤 resizeSnap(Ctrl · 선 · 돌림 · 옵션 끔 제외) · 옮기기 가까운 40개 · 옵션 끔이면 격자만 · 표 끌기 옛 길도 옵션",
  [/drag\.gon = !!o\.guides && guidesOn\(\);[^\n]*\n\s*if \(drag\.gon && !fr && !r\.line && !\(rot % 360\)\) \{/.test(ob), /resizeSnap\(\{ x: rect\.x \+ f\.x/.test(ob), /nearTargets\(o\.guides\(drag\.ids\), drag\.gb, 40\)/.test(ob), /free: free \|\| !gon,/.test(ob), /const gfree = free \|\| !NexaObjects\.guidesOn\(\);/.test(st)], [true, true, true, true, true]);

// ---- 4. 옵션 '편집' 탭 · 맞춤 안내선
{
  const P = (() => { const w = { console, localStorage: globalThis.localStorage, addEventListener() {} }; w.window = w; vm.createContext(w); vm.runInContext(read("nexa-prefs.js"), w); return w.NexaPrefs; })();
  P.app("slide"); P.common({ chgKey: "nexa-chgOff", side: () => null, live: () => null });
  const g = P.items().find((o) => o.id === "guides");
  eq("guides - 공통 항목 · 탭 edit · 묶음 공통 · 기본 켬 · 끄면 nexa-guides \"0\" · 켜면 키 지움", [!!g, g.tab, g.group, P.get("guides"), (P.set("guides", false), store.get("nexa-guides")), P.get("guides"), (P.set("guides", true), store.has("nexa-guides"))], [true, "edit", "공통", true, "0", false, false]);
  eq("탭 이름 '편집'(성능 뒤) · common 이 guides 를 더한다", [/const TABS = \{ perf: "성능", edit: "편집" \};/.test(read("nexa-prefs.js")), /add\(\{ id: "guides" \}\);/.test(read("nexa-prefs.js"))], [true, true]);
}

// ---- 5. 영어 사전
{
  const w = { console }; w.window = w; vm.createContext(w);
  for (const f of fs.readdirSync(path.join(dir, "i18n")).filter((f) => f.endsWith(".js"))) vm.runInContext(fs.readFileSync(path.join(dir, "i18n", f), "utf8"), w);
  const en = w.NEXA_LOCALES.en.dict;
  const words = [...S.ALIGNS.map((a) => a[1]), ...S.alignCommands({}).map((c) => c.label), "맞춤", "슬라이드에 맞춤", "쪽에 맞춤", "개체", "편집", "맞춤 안내선",
    O.alignWhy(0, "l"), O.alignWhy(1, "l"), O.alignWhy(2, "dx"), O.alignWhy(1, "dx", { frame: true, toFrame: true }), "켜면 둘 이상 고른 것도 슬라이드(쪽 본문)를 기준으로 맞추고, 간격은 양 끝까지 고르게 놓습니다",
    "개체 자리를 아직 재지 못했습니다 - 잠시 뒤 다시 하세요", "끄면 개체를 옮기거나 크기를 바꿀 때 이웃 개체 · 같은 간격 · 같은 크기에 달라붙지 않고 안내선도 뜨지 않습니다. 격자 맞춤은 그대로입니다(Ctrl 을 누른 채 끌면 늘 자유)"];
  eq("영어 사전 - 단추 · 메뉴 · 기능 찾기 · 까닭 · 토글 · 옵션 글 모두", words.filter((s) => !en[s]), []);
  const src = read("nexa-shape.js");
  eq("풍선말 팁 글 = 사전의 글(ALIGN_TO_TIP)", src.includes('ALIGN_TO_TIP = "켜면 둘 이상 고른 것도 슬라이드(쪽 본문)를 기준으로 맞추고, 간격은 양 끝까지 고르게 놓습니다"'), true);
}
// ---- 5b. 토글 순서(화면 검증 결함 - 편집기 패널의 change 처리기가 먼저 돌아 다시 그리면 그때 alignTo 가 아직 false 라 간격 단추가 흐린 채였다)
//   가짜 DOM: change 를 document capture → 패널(host) bubble → document bubble 차례로 돌린다. 패널 처리기는 받는 즉시 맞춤 줄을 다시 그린다(가장 나쁜 차례)
{
  const ls = new Map(), docL = [];
  const fakeLS = { getItem: (k) => (ls.has(k) ? ls.get(k) : null), setItem: (k, v) => ls.set(k, String(v)), removeItem: (k) => ls.delete(k) };
  const doc = { addEventListener: (type, fn, cap) => docL.push({ type, fn, cap: !!cap }) };
  const w = { console, localStorage: fakeLS, document: doc }; w.window = w; vm.createContext(w);
  vm.runInContext(read("nexa-objects.js"), w); vm.runInContext(read("nexa-shape.js"), w);
  const NS = w.NexaShape, render = () => NS.alignRow({ n: 2, frame: true, toFrame: NS.alignTo("slide"), ed: "slide", attr: (k) => `data-alg="${k}"` });
  const mkBtn = (how) => ({ dataset: { nalHow: how }, disabled: how === "dx" || how === "dy", title: "" });
  const run = (redraw) => {
    ls.clear();
    const host = { html: render(), btns: ["l", "c", "r", "t", "m", "b", "dx", "dy"].map(mkBtn), attached: true };
    const box = { dataset: { nalN: "2", nalFrame: "1" }, querySelectorAll: () => (host.attached ? host.btns : []) };
    const t = { dataset: { nalTo: "slide" }, checked: true, matches: (s) => s === "input[data-nal-to]", closest: (s) => (s === ".nx-al" && host.attached ? box : null) };
    let stopped = false; const e = { target: t, stopPropagation: () => { stopped = true; } };
    const hostL = () => { if (redraw) { host.html = render(); host.attached = false; } };  // 편집기 패널 처리기 - 다시 그리면 옛 상자는 떨어져 나간다
    for (const l of docL) if (l.type === "change" && l.cap && !stopped) l.fn(e);
    if (!stopped) hostL();
    for (const l of docL) if (l.type === "change" && !l.cap && !stopped) l.fn(e);
    return { ls: ls.get("nexa-alignTo:slide"), html: btns(host.html).filter((b) => b.how === "dx" || b.how === "dy").map((b) => b.off), inplace: host.btns.filter((b) => /^d[xy]$/.test(b.dataset.nalHow)).map((b) => b.disabled) };
  };
  const a = run(true), b = run(false);
  eq("토글 순서 - 패널이 먼저 다시 그려도 다시 그린 마크업에서 dx · dy 켬(저장이 capture 에서 먼저) · 기억 '1'", [a.ls, a.html], ["1", [false, false]]);
  eq("토글 순서 - 패널이 다시 그리지 않으면 그 자리의 dx · dy 단추를 바로 켠다", [b.ls, b.inplace], ["1", [false, false]]);
  eq("슬라이드 onPropChange - 토글 입력은 요소 속성 변경으로 받지 않는다(snapshot 앞에서 나감)", /if \(t\.dataset\.nalTo !== undefined\) return;/.test(st) && st.indexOf("if (t.dataset.nalTo !== undefined) return;") < st.indexOf("    snapshot();\n    if (t.dataset.k) {"), true);
}
// ---- 6. CSS 한 곳(nexa-shell.css) - 슬라이드 .guide 도 같은 규칙 · 표시 묶음 · 맞춤 줄
{
  const css = read("nexa-shell.css"), idx = read("index.html");
  eq("CSS - .nx-guide, #ov .guide 한 규칙 · .nx-gmarks 눈금 · .nx-al 줄바꿈 · index.html 의 옛 #ov .guide 규칙 없음", [/\.nx-guide, #ov \.guide \{ position: absolute;/.test(css), /\.nx-gmarks > \.gx::before/.test(css), /\.nx-al \{ display: flex; flex-wrap: wrap;/.test(css), !/#ov \.guide \{ position/.test(idx)], [true, true, true, true]);
}
console.log(`${bad ? "실패" : "통과"} ${n - bad}/${n}`);
process.exit(bad ? 1 : 0);
