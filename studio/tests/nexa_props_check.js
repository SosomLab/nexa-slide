// 속성 패널 공용 칸(0.26.56 · nexa-shape.js sizeRows · bindSize · orderRow · orderCan · lockOn · lockedSize · 0.26.58 잠금 lockBtn · lockPanel · 굵기 lwPt/lwPx · 계열 색 seriesRow) 시험 - 화면 · 서버 없이 node 로(가짜 localStorage · 가짜 DOM 조각 · 원문 배선 검사).
// node studio/tests/nexa_props_check.js
const fs = require("fs"), path = require("path"), dir = path.join(__dirname, "..");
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
const has = (s, re) => (typeof re === "string" ? s.includes(re) : re.test(s));

// ---- 1. 크기 묶음 마크업 - 그림 · 도형 · 단위 · 고정 기본값
const pic = S.sizeRows({ w: 960, h: 578 }, { unit: "px", ed: "t1", kind: "image", picture: true, nat: { nw: 1920, nh: 1156 } });
eq("그림 - 이름표 크기(px) · 가로/세로 칸 · 🔗 토글(기본 켬 · title · aria-label) · 배율 · 원본 크기 · 원래 크기",
  [has(pic, "<label>크기(px)</label>"), has(pic, /class="nx-sz-w" data-nxs="w"/), has(pic, /class="nx-sz-h" data-nxs="h"/), has(pic, /<label class="nx-lock" title="가로세로 비율 고정"><input type="checkbox" data-nxs="lock" data-nx-lock="t1:image" aria-label="가로세로 비율 고정" checked>/),
    has(pic, "크기 배율(%)</label>"), has(pic, /data-pic-nat="1"[^>]*>1920 × 1156 px</), has(pic, /data-nxs="natural"[^>]*>원래 크기</), has(pic, /<option value="50" selected>/)],
  [true, true, true, true, true, true, true, true]);
eq("그림 - 차례: 크기 → 배율 → 원본 크기", [pic.indexOf("크기(px)") < pic.indexOf("크기 배율(%)"), pic.indexOf("크기 배율(%)") < pic.indexOf("<label>원본 크기</label>")], [true, true]);
const shp = S.sizeRows({ w: 40, h: 20 }, { unit: "mm", ed: "t1", kind: "shape" });
eq("도형 - mm · 고정 기본 끔 · 그림 줄 없음 · 칸 step 0.5", [has(shp, "<label>크기(mm)</label>"), has(shp, /data-nxs="lock"[^>]*aria-label="가로세로 비율 고정">/), / checked>/.test(shp), has(shp, "배율"), has(shp, 'step="0.5"'), has(shp, 'data-dg="1"')], [true, true, false, false, true, true]);
eq("선(lock null) - 토글 없음 · 이름표 바꾸기 · 최소 0", [has(S.sizeRows({ w: 30, h: 0 }, { lock: null, label: "가로 × 세로", min: 0 }), "nx-lock"), has(S.sizeRows({ w: 30, h: 0 }, { lock: null, label: "가로 × 세로", min: 0 }), "<label>가로 × 세로(px)</label>"), has(S.sizeRows({ w: 30, h: 0 }, { lock: null, min: 0 }), 'min="0"')], [false, true, true]);
eq("화면 속성 이름(attr) - 시트 data-d · 슬라이드 w/h 는 data-k", [has(S.sizeRows({ w: 1, h: 1 }, { attr: (k) => `data-d="${k}"`, picture: true, nat: { nw: 2, nh: 2 } }), /select class="nx-size-list" data-d="psx"/), has(S.sizeRows({ w: 1, h: 1 }, { attr: (k) => (k === "w" ? 'data-k="w"' : `data-nxs="${k}"`) }), /class="nx-sz-w" data-k="w"/)], [true, true]);
eq("섞임 - 빈 값 + placeholder 섞임 + data-mixed", has(S.sizeRows({ w: "", h: 5 }, { mixed: ["w"] }), /value="" placeholder="섞임" data-mixed="w"/), true);
// 원본 미확인 - 배율 칸 끔 · '원본 크기 확인 중' · 원래 크기 단추 끔 / 못 읽음
const wait = S.sizeRows({ w: 10, h: 10 }, { picture: true, nat: null, naturalAttr: 'data-da="natural"' });
eq("원본 미확인 - 배율 칸 disabled · 확인 중 글 · 원래 크기 끔(화면 속성 그대로)", [/<input disabled type="number" class="nx-size-in"/.test(wait), /<select disabled class="nx-size-list"/.test(wait), has(wait, ">원본 크기 확인 중<"), /data-da="natural"[^>]* disabled>원래 크기/.test(wait)], [true, true, true, true]);
eq("못 읽음 - 알림 글", has(S.sizeRows({ w: 1, h: 1 }, { picture: true, nat: null, natFail: true }), "그림 파일을 읽지 못했습니다"), true);
eq("자르기 - 원본 글에 자른 뒤 크기 · 배율 기준 = 자른 뒤", [has(S.sizeRows({ w: 400, h: 400, crop: [0.1, 0, 0.1, 0] }, { picture: true, nat: { nw: 1000, nh: 800 } }), "1000 × 800 px · 자른 뒤 800 × 800 px"), has(S.sizeRows({ w: 400, h: 400, crop: [0.1, 0, 0.1, 0] }, { picture: true, nat: { nw: 1000, nh: 800 } }), 'data-bw="800" data-bh="800"')], [true, true]);
eq("mm(페이지) - 기준도 mm(25.4/96)", has(S.sizeRows({ w: 50.8, h: 25.4 }, { unit: "mm", picture: true, nat: { nw: 192, nh: 96 } }), 'data-bw="50.8" data-bh="25.4"'), true);

// ---- 2. 비율 고정 기억(편집기 · 종류별 · 문서 밖)
store.clear();
eq("기본 - 그림 켬 · 도형 · 글 상자 · 차트 끔", [S.lockOn("slide", "image"), S.lockOn("slide", "shape"), S.lockOn("page", "text"), S.lockOn("sheet", "chart")], [true, false, false, false]);
S.setLock("slide", "image", false); S.setLock("sheet", "shape", true);
eq("기억 - 편집기 · 종류마다 따로(열쇠 nexa-sizelock:편집기:종류)", [S.lockOn("slide", "image"), S.lockOn("page", "image"), S.lockOn("sheet", "shape"), S.lockOn("slide", "shape"), store.get("nexa-sizelock:slide:image")], [false, true, true, false, "0"]);
eq("마크업이 기억을 따른다(lock 을 주지 않으면)", [/ checked>/.test(S.sizeRows({ w: 1, h: 1 }, { ed: "slide", kind: "image" })), / checked>/.test(S.sizeRows({ w: 1, h: 1 }, { ed: "sheet", kind: "shape" }))], [false, true]);

// ---- 3. 비율 고정 계산(가로 → 세로 · 자르기 반영 = 지금 상자 비율)
eq("lockedSize - 가로 → 세로(px 반올림)", S.lockedSize({ w: 960, h: 578 }, "w", 480), { w: 480, h: 289 });
eq("lockedSize - 세로 → 가로 · mm 소수 1자리", S.lockedSize({ w: 50, h: 30 }, "h", 10, { digits: 1 }), { w: 16.7, h: 10 });
eq("lockedSize - 자른 그림(지금 상자 400×400) = 1:1", S.lockedSize({ w: 400, h: 400 }, "w", 250), { w: 250, h: 250 });
eq("lockedSize - 최소 · 잘못된 값 · 비율 모름(한쪽 0)", [S.lockedSize({ w: 100, h: 10 }, "w", 20, { min: 8 }), S.lockedSize({ w: 1, h: 1 }, "w", 0), S.lockedSize({ w: 1, h: 1 }, "w", "x"), S.lockedSize({ w: 30, h: 0 }, "w", 60)], [{ w: 20, h: 8 }, null, null, { w: 60, h: 0 }]);
// 배율 ↔ 크기(공용 NexaObjects - 시트와 같은 계산) · 원래 크기 = 배율 100%
const B = O.naturalSize(1920, 1156, null);
eq("배율 → 크기(고정 = 두 쪽 같은 %) · 크기 → 배율 · 100% = 원래 크기", [O.sizeAtScale({ w: 960, h: 578 }, B, "x", 25, true), O.scaleOf(480, 289, B), O.sizeAtScale({ w: 1, h: 1 }, B, "x", 100, true)], [{ w: 480, h: 289 }, { x: 25, y: 25 }, { w: 1920, h: 1156 }]);

// ---- 4. bindSize - 치는 동안 다른 쪽 · 배율 칸을 따라 보인다 · 토글 기억(가짜 DOM 조각)
function fakeBox(lockOn, bw, bh) {
  const mk = (cls) => ({ classList: { contains: (c) => c === cls }, value: "", dataset: {} });
  const w = mk("nx-sz-w"), h = mk("nx-sz-h"), lk = { checked: lockOn, dataset: { nxLock: "slide:image" }, classList: { contains: () => false } };
  const sx = { value: "" }, sy = { value: "" }, scale = { querySelectorAll: () => [sx, sy] };
  const pp = { querySelector: (s) => (s === ".nx-scale" ? scale : null) };
  const box = { dataset: { w0: "960", h0: "578", dg: "0", mn: "1", ...(bw ? { bw: String(bw), bh: String(bh) } : {}) }, parentNode: pp,
    querySelector: (s) => ({ ".nx-lock input": lk, ".nx-sz-h": h, ".nx-sz-w": w }[s] || null) };
  for (const e of [w, h, lk]) e.closest = (s) => (s === ".nx-sz" ? box : null);
  return { w, h, lk, sx, sy, box };
}
function fakeHost() { const ls = {}; return { ls, contains: () => true, addEventListener: (t, f) => { (ls[t] = ls[t] || []).push(f); } }; }
{
  const host = fakeHost(); S.bindSize(host); const f = fakeBox(true, 1920, 1156);
  f.w.value = "480"; for (const fn of host.ls.input) fn({ target: f.w });
  eq("bindSize - 고정이면 가로를 치는 동안 세로 · 배율 칸이 따라온다", [f.h.value, f.sx.value, f.sy.value], ["289", "25", "25"]);
  const g = fakeBox(false, 1920, 1156); g.w.value = "480"; for (const fn of host.ls.input) fn({ target: g.w });
  eq("bindSize - 고정 끔이면 세로는 그대로(배율 칸만)", [g.h.value, g.sx.value, g.sy.value], ["", "25", "50"]);
  let stopped = false; store.clear(); f.lk.checked = false;
  for (const fn of host.ls.change) fn({ target: f.lk, stopPropagation: () => { stopped = true; } });
  eq("bindSize - 토글 change = 기억 · 화면 처리기로 넘기지 않는다", [store.get("nexa-sizelock:slide:image"), stopped], ["0", true]);
  const h2 = fakeHost(); S.bindSize(h2, { lockOnly: true }); let st2 = false; f.lk.checked = true;
  for (const fn of h2.ls.change) fn({ target: f.lk, stopPropagation: () => { st2 = true; } });
  eq("bindSize lockOnly(시트) - 기억만 · 처리기로 넘긴다 · input 은 듣지 않는다", [store.get("nexa-sizelock:slide:image"), st2, !!h2.ls.input], ["1", false, false]);
}

// ---- 5. 순서 단추 4개 - 그림 · title(이름 + 실제 단축키) · aria-label · disabled
const ord = S.orderRow({ attr: (h) => `data-z="${h}"`, can: { front: false, fwd: false } });
const btn = [...ord.matchAll(/<button[^>]*>/g)].map((m) => m[0]);
eq("orderRow - 이름표 순서 + 단추 4개(맨 앞 · 앞 · 뒤 · 맨 뒤) · 그림 SVG", [ord.startsWith("<label>순서</label>"), btn.length, btn.map((b) => /data-z="(\w+)"/.exec(b)[1]).join(","), (ord.match(/<svg class="nx-ord-i"/g) || []).length], [true, 4, "front,fwd,bwd,back", 4]);
eq("orderRow - title = 이름 (단축키) · aria-label = 이름", btn.map((b) => [/title="([^"]+)"/.exec(b)[1], /aria-label="([^"]+)"/.exec(b)[1]]),
  [["맨 앞으로 (Alt+Ctrl+])", "맨 앞으로"], ["앞으로 가져오기 (Ctrl+])", "앞으로 가져오기"], ["뒤로 보내기 (Ctrl+[)", "뒤로 보내기"], ["맨 뒤로 (Alt+Ctrl+[)", "맨 뒤로"]]);
eq("orderRow - 못 쓰는 단추만 disabled", btn.map((b) => / disabled/.test(b)), [true, true, false, false]);
eq("orderRow - bare = 단추 묶음만 · 기본 속성 data-nso", [S.orderRow({ bare: true }).startsWith('<div class="nx-ord"'), /data-nso="front"/.test(S.orderRow())], [true, true]);
eq("orderRow 단축키 = NexaObjects.keyCmd 의 키(Ctrl+] · Ctrl+[ · Alt 더하면 끝까지)", [O.keyCmd({ key: "]", ctrlKey: true, altKey: true }), O.keyCmd({ key: "]", ctrlKey: true }), O.keyCmd({ key: "[", ctrlKey: true }), O.keyCmd({ key: "[", ctrlKey: true, altKey: true })].map((c) => c && c.how), ["front", "fwd", "bwd", "back"]);
eq("orderCan - 맨 위 · 맨 아래 · 가운데 · 고른 것 없음", [S.orderCan([false, false, true]), S.orderCan([true, false]), S.orderCan([false, true, false]), S.orderCan([false, false])],
  [{ front: false, fwd: false, bwd: true, back: true }, { front: true, fwd: true, bwd: false, back: false }, { front: true, fwd: true, bwd: true, back: true }, { front: false, fwd: false, bwd: false, back: false }]);
eq("orderItems(메뉴) - 같은 그림을 이름 칸 안 앞에(svg) · 문구 · 단축키 그대로", S.orderItems(() => {}).map((x) => [x.label, x.key, /nx-ord-i/.test(x.svg || ""), "icon" in x]),
  [["맨 앞으로", "Alt+Ctrl+]", true, false], ["앞으로 가져오기", "Ctrl+]", true, false], ["뒤로 보내기", "Ctrl+[", true, false], ["맨 뒤로", "Alt+Ctrl+[", true, false]]);
eq("공용 메뉴(nexa-shell.js) - svg 는 이름 span 안 앞(이름 글은 그대로)", /<span>\$\{it\.svg \|\| ""\}\$\{esc\(lab\(it\)\)\}<\/span>/.test(read("nexa-shell.js")), true);
eq("그림 - 외부 파일 · 글꼴 없이 인라인 SVG(16px · currentColor)", [/<svg class="nx-ord-i" viewBox="0 0 17 17" width="16" height="16"/.test(S.orderIcon("front")), /stroke:currentColor/.test(S.orderIcon("bwd")), /url\(|<image|href=/.test(S.orderIcon("back"))], [true, true, false]);

// ---- 6. 배선 - 세 편집기가 공용 함수를 부른다
const st = read("studio.js"), pg = read("page.js"), sh = read("sheetside.js"), ch = read("sheetchart.js"), css = read("nexa-shell.css");
eq("슬라이드 - sizeRows · orderRow(data-z) · bindSize · 배율(psx/psy) · 원래 크기 · 비율 고정 저장 · 맞춤(여럿) · 속성…",
  [/NexaShape\.sizeRows\(\{ w: el\.w, h: el\.h, crop: el\.crop \}, \{ unit: "px", ed: "slide"/.test(st), /NexaShape\.orderRow\(\{ attr: \(how\) => `data-z="\$\{how\}"`, can: zCan \}\)/.test(st), /NexaShape\.bindSize\(P\);/.test(st),
    /t\.dataset\.nxs === "psx" \|\| t\.dataset\.nxs === "psy"/.test(st), /b\.dataset\.nxs === "natural" && el\) \{ imageNatural\(el\)/.test(st), /NexaShape\.lockedSize\(\{ w: x\.w, h: x\.h \}, k, \+v/.test(st), /b\.dataset\.alg && el\) \{ alignDo\(/.test(st), /props: \(\) => switchTab\("props"\)/.test(st)],
  [true, true, true, true, true, true, true, true]);
eq("슬라이드 - 그림 자르기 · 투명도 · 대체 텍스트 = 공용 칸(옛 자르기 % · 투명도 % · 대체 글 칸 없음) · 어댑터 toImgModel/fromImgModel",
  [/only: \["crop", "opacity"\]/.test(st), /only: \["alt"\]/.test(st), /<label>자르기 %<\/label>/.test(st), /<label>투명도 %<\/label>/.test(st), /대체 글<\/label>/.test(st), /fromImgModel\(x, fn\(toImgModel\(x\)\)\)/.test(st), /<div class="zrow"><button class="pbtn" data-z=/.test(st)],
  [true, true, false, false, false, true, false]);
eq("페이지 - sizeRows(w/h = data-pn) · orderRow(data-po-ord → objOrder) · bindSize · 배율 · 비율 고정 저장 · 원래 크기 · 기울기 · 글 세로 정렬 · 글과의 관계",
  [/NexaShape\.sizeRows\(\{ w: r1\(o\.w\), h: r1\(o\.h\), crop: o\.crop \}, \{ unit: "mm", ed: "page", kind: "image"/.test(pg), /data-po-ord="\$\{how\}"/.test(pg), /else if \(d\.poOrd\) \{[^\n]*objOrder\(/.test(pg), /NexaShape\.bindSize\(pp\);/.test(pg),
    /d\.nxs === "psx" \|\| d\.nxs === "psy"/.test(pg), /NexaShape\.lockedSize\(\{ w: x\.w, h: x\.h \}, d\.pn, v/.test(pg), /d\.nxs === "natural"\) objNatural\(id\)/.test(pg), /d\.pn === "flip"\) objFlip\(/.test(pg), /d\.poVa\) objValign\(id, d\.poVa\)/.test(pg), /<label>글과의 관계<\/label>/.test(pg)],
  [true, true, true, true, true, true, true, true, true, true]);
eq("페이지 - 메뉴와 패널이 같은 함수(objFlip · objValign) · 그림 투명도 = 공용 칸(옛 data-pn=opacity 칸 없음)", [/act: \(\) => objFlip\(id\)/.test(pg), /act: \(\) => objValign\(id, "middle"\)/.test(pg), /num\("opacity"/.test(pg), /only: \["effect", "tone", "crop", "opacity"\]/.test(pg)], [true, true, false, true]);
eq("시트 - 그림 · 도형 · 여럿 · 차트 = sizeRows(data-d) · 순서 = orderRow(data-z) · 비율 고정 = 공용 기억(lockOnly)",
  [(sh.match(/NexaShape\.sizeRows\(/g) || []).length, /NexaShape\.orderRow\(\{ bare: true, attr: \(h\) => `data-z="\$\{h\}"`/.test(sh), /NexaShape\.bindSize\(pp, \{ lockOnly: true \}\)/.test(sh), /NexaShape\.lockOn\("sheet", lockKind\(d\)\)/.test(sh), /NexaShape\.sizeRows\(\{ w: \+d\.w \|\| 480, h: \+d\.h \|\| 288 \}, \{ unit: "px", ed: "sheet", kind: "chart"/.test(ch), /⇊ 맨 뒤/.test(sh)],
  [3, true, true, true, true, false]);
eq("공용 스타일(nexa-shell.css) - 크기 묶음 · 🔗 · 순서 단추 한 번", [(css.match(/^\.nx-sz \{/gm) || []).length, (css.match(/^\.nx-lock \{/gm) || []).length, (css.match(/^\.nx-ord \{/gm) || []).length, /\.nx-ord \{[^}]*flex-wrap: nowrap/.test(css)], [1, 1, 1, true]);

// ---- 7. 영어 사전 - 새 글 전부
const en = ["en.js", "en.pages.js", "en.keys.js", "en.prefs.js", "en.cmd.js"].filter((f) => fs.existsSync(path.join(dir, "i18n", f))).map((f) => read("i18n/" + f)).join("\n");
const NEW = ["가로세로 비율 고정", "원본 크기 확인 중", "배치 순서", "그림 파일의 원래 픽셀 크기로(배율 100%)", "크기(px)", "크기(mm)", "가로 × 세로(px)", "가로 × 세로(mm)", "가로 (px)", "세로 (px)", "가로 (mm)", "세로 (mm)",
  "맨 앞으로 (Alt+Ctrl+])", "앞으로 가져오기 (Ctrl+])", "뒤로 보내기 (Ctrl+[)", "맨 뒤로 (Alt+Ctrl+[)", "맞춤", "왼쪽 맞춤", "가로 가운데", "오른쪽 맞춤", "위쪽 맞춤", "세로 가운데", "아래쪽 맞춤",
  "글과의 관계", "글 세로 정렬", "기울기", "뒤집기(↗)", "그림 파일의 픽셀 크기 - 자르기가 있으면 남은 부분이 배율 100%", "그림 파일의 픽셀 크기 - 문단처럼 놓인 그림은 너비만 고치고 높이는 비율대로",
  "그림을 설명하는 한 문장(접근성 · PPTX 대체 텍스트)", "원본 크기", "크기 배율(%)", "원래 크기", "자르기(%)", "투명도(%)", "대체 텍스트"];
const miss = NEW.filter((k) => !en.includes(JSON.stringify(k) + ":"));
eq("i18n - 새 글이 영어 사전에(빠진 것 없음)", miss, []);

// ---- 8. 0.26.58 - 개체 잠금(세 편집기 공용 lockBtn · lockPanel · menu lock · lockExtra · lockCommand) · 슬라이드 굵기 pt(lwPt · lwPx) · 차트 계열 색(seriesRow · seriesColors)
{
  const b0 = S.lockBtn(false), b1 = S.lockBtn(true, { attr: 'data-x="1"' });
  eq("lockBtn - 단추 · 선택자 · 눌림(aria-pressed) · title · 인라인 SVG · 덧붙인 속성",
    [/^<button type="button" class="nx-lockb" data-nx-lockb="1"/.test(b0), /class="nx-lockb on"/.test(b1), /aria-pressed="false"/.test(b0), /aria-pressed="true"/.test(b1), b0.includes('title="잠금 - 옮기기·크기·지우기를 막음"'), /<svg class="nx-lock-i"[^>]*aria-hidden="true"/.test(b0), b1.includes('data-x="1"')],
    [true, true, true, true, true, true, true]);
  eq("lockIcon - 잠김은 몸통이 찬다 · 풀림은 비어 있다", [/fill:currentColor/.test(S.lockIcon(true)), /fill:none;stroke/.test(S.lockIcon(false))], [true, true]);
  // 메뉴 - 지우기 뒤 '잠금' / '잠금 풀기' · 잠기면 순서 · 맞춤 · 채움 꺼짐 · 복제 · 잠금 풀기는 켜짐
  const fn = () => {}, lockAct = () => {}, al = S.alignMenu({ n: 2 });
  const mu = S.menu({ shape: "rect", w: 10, h: 10 }, { title: "t", kind: "shape", set: fn, dup: fn, del: null, order: fn, align: al, locked: true, lock: lockAct });
  const lab = mu.filter((x) => x && x.label), byL = (l) => lab.find((x) => x.label === l) || {};
  eq("menu(잠김) - 잠금 풀기 켜짐 · 지우기 없음 · 복제 켜짐 · 순서 · 맞춤 › · 채움 꺼짐",
    [!!byL("잠금 풀기").act && !byL("잠금 풀기").disabled, !lab.some((x) => x.label === "지우기"), !byL("복제").disabled, !!byL("맨 앞으로").disabled, !!byL("맞춤").disabled, !!byL("채움 - 흰색").disabled, lab.findIndex((x) => x.label === "잠금 풀기") === lab.findIndex((x) => x.label === "복제") + 1],
    [true, true, true, true, true, true, true]);
  const mu2 = S.menu({ shape: "rect", w: 10, h: 10 }, { title: "t", kind: "shape", set: fn, dup: fn, del: fn, order: fn, lock: lockAct });
  eq("menu(풀림) - 지우기 바로 뒤 '잠금' · 다른 항목 켜짐 · lock 이 없으면 항목 없음",
    [mu2.filter((x) => x && x.label).map((x) => x.label).slice(0, 3), mu2.filter((x) => x && x.disabled).length, S.menu({ shape: "rect", w: 1, h: 1 }, { title: "t", set: fn }).some((x) => x && /^잠금/.test(x.label || ""))],
    [["복제", "지우기", "잠금"], 0, false]);
  eq("lockExtra - 잠기면 바꾸는 항목 끔 · keep · 머리 · 구분선 그대로 · 풀리면 그대로",
    S.lockExtra([{ label: "a", act: fn }, { label: "b", keep: true, act: fn }, "-", { h: "머리" }, { label: "c", sub: [] }], true).map((x) => (typeof x === "string" ? x : !!x.disabled)).concat(S.lockExtra([{ label: "a", act: fn }], false).map((x) => !!x.disabled)),
    [true, false, "-", false, true, false]);
  const fake = (attrs) => ({ disabled: false, matches: (sel) => sel.split(",").some((s) => attrs.includes(s.trim().slice(1, -1))) });
  const ctl = [fake([]), fake(["data-nx-lockb"]), fake(["data-copy"]), fake(["data-nx-keep"]), fake([])], cls = new Set();
  const host = { querySelectorAll: () => ctl, classList: { toggle: (c, on) => (on ? cls.add(c) : cls.delete(c)) } };
  eq("lockPanel - 칸을 끄되 자물쇠 · 복사 · keep 은 남긴다 · 표시 클래스 · 풀리면 아무것도 끄지 않는다",
    [S.lockPanel(host, true), ctl.map((c) => c.disabled), cls.has("nx-lockedp"), S.lockPanel(host, false), cls.has("nx-lockedp"), S.lockPanel(null, true)],
    [2, [true, false, false, false, true], true, 0, false, 0]);
  const c0 = S.lockCommand({ n: 0 }), c1 = S.lockCommand({ n: 2, on: true, run: fn });
  eq("lockCommand - id lock · 이름 = 지금 상태 · 고른 것이 없으면 disabled + 까닭", [c0.id, c0.label, c0.disabled, !!c0.why, c1.label, c1.disabled, c1.group], ["lock", "잠금", true, true, "잠금 풀기", false, "개체"]);

  // 굵기 px ↔ pt
  eq("lwPt - 1 · 1.5 · 2 · 3 · 4px → pt(소수 둘째 자리)", [1, 1.5, 2, 3, 4].map(S.lwPt), [0.75, 1.13, 1.5, 2.25, 3]);
  eq("lwPx(옛 값 없음) - 0.5 · 0.75 · 1 · 1.5 · 2.25 · 3pt → px", [0.5, 0.75, 1, 1.5, 2.25, 3].map((p) => S.lwPx(p)), [0.67, 1, 1.33, 2, 3, 4]);
  eq("왕복 - 기존 px 를 그대로 보이고 같은 pt 를 다시 고르면 옛 px 그대로(1 · 1.5 · 2 · 3 · 4px)", [1, 1.5, 2, 3, 4].map((px) => S.lwPx(S.lwPt(px), px)), [1, 1.5, 2, 3, 4]);
  eq("왕복 - 다른 pt 를 고르면 새 px · 잘못된 값은 옛 값", [S.lwPx(1.5, 1), S.lwPx(0.75, 3), S.lwPx("x", 2)], [2, 1, 2]);

  // 계열 색
  const sr = S.seriesRow(["<i>a</i>", "<i>b</i>"], { reset: "<b>r</b>" });
  eq("seriesRow - 이름표 '계열 색' · 공용 묶음 .nx-ser · 단추 · 되돌리기 · 비면 없음", [sr, S.seriesRow([])], ['<label>계열 색</label><div class="nx-ser"><i>a</i><i>b</i><b>r</b></div>', ""]);
  eq("seriesColors - 그 자리만 · 앞자리는 빈 값(기본 색) · 끝 빈 자리 줄임 · 모두 비면 null · 시트는 pad(팔레트)",
    [S.seriesColors(null, 2, "#FF0000"), S.seriesColors(["a", "b"], 1, ""), S.seriesColors(["a"], 0, ""), S.seriesColors(["a", "", "c"], 2, ""), S.seriesColors([], 1, "#111111", (j) => "P" + j)],
    [["", "", "#FF0000"], ["a"], null, ["a"], ["P0", "#111111"]]);
}
// ---- 9. 0.26.58 배선 - 세 편집기 잠금 · 슬라이드 굵기 pt · 계열 색(원문 검사)
{
  const st2 = read("studio.js"), pg2 = read("page.js"), sj = read("sheet.js"), sd = read("sheetside.js"), sc = read("sheetchart.js"), ob = read("nexa-objects.js"), cs2 = read("nexa-shell.css"), rj = read("render.js");
  eq("rules() 에 locked - 슬라이드 · 페이지 · 시트(그림 · 도형 · 선 · 차트 네 갈래)",
    [/rules: \(id\) => \{ const x = elById\(id\) \|\| \{\}; return \{ locked: !!x\.locked/.test(st2), /rot: lined\(o\) \? 0 : \+o\.rot \|\| 0, locked: !!o\.locked \}/.test(pg2), (sj.match(/locked: lk \}/g) || []).length],
    [true, true, 4]);
  eq("회전 손잡이 - 잠긴 개체는 대상이 아니다(세 편집기)",
    [/if \(!el \|\| el\.locked \|\| !ROTATABLE\(el\)/.test(st2), /return NexaShape\.canTurn\(o\) && !o\.locked \? \{ id: o\.id, el, rot/.test(pg2), /NexaShape\.canTurn\(o\) && !o\.locked \? \{ id, el, rot/.test(sj)], [true, true, true]);
  eq("지우기 - 시트 drawDelete 가 잠긴 것을 뺀다 · 페이지 changeObj/changeObjs 가 막는다 · 메뉴 지우기 없음(세 편집기)",
    [/ids = new Set\(all\.filter\(\(id\) => !drawLocked\(id\)\)\)/.test(sj), /if \(why !== "lock" && objLocked\(id\)\) \{ toast\(LOCK_SAY\); return; \}/.test(pg2), /ids = ids\.filter\(\(id\) => !objLocked\(id\)\)/.test(pg2),
      /del: lk \? null : \(\) => delEl\(\)/.test(st2), /del: o\.locked \? null :/.test(pg2), /del: locked \? null : \(\) => drawAct\("del"\)/.test(sd)], [true, true, true, true, true, true]);
  eq("패널 입력 - 공용 bind 의 locked · 시트 drawEdit 가 잠긴 것을 건너뛴다 · 페이지 onPropsChange · 시트 drawChange 가 막는다",
    [/locked: \(id\) => objLocked\(id\)/.test(pg2), /locked: \(id\) => X\(\)\.drawLocked\(id\)/.test(sd), /if \(!ids\.has\(id\) \|\| d\.locked\) return;/.test(sd), /if \(po && objLocked\(po\.dataset\.po\)\)/.test(pg2), /every\(\(\[, d\]\) => d\.locked\)\) \{ x\.toast/.test(sd)],
    [true, true, true, true, true]);
  eq("맞춤 · 순서 - 잠긴 것은 빼고(세 편집기)",
    [/const alignEls = \(\) => selEls\(\)\.filter\(\(x\) => !x\.locked && !isLine\(x\)\);/.test(st2), /return o && !o\.locked && !lined\(o\) && o\.rel !== "para"/.test(pg2), /return !!d && !d\.locked && !\(d\.type === "shape"/.test(sj),
      /\.filter\(\(x\) => !objLocked\(x\)\)\), on = \(x\) => ids\.has\(x\.id\)/.test(pg2), /\.filter\(\(id\) => !x\.drawLocked\(id\)\)\); if \(!ids\.size\) return;/.test(sd)], [true, true, true, true, true]);
  eq("패널 머리 자물쇠 + 칸 끄기 - 슬라이드(옛 스위치 없음) · 페이지 그림 · 도형 · 시트 그림 · 도형 · 여럿 · 차트",
    [/<span class="id">\$\{esc\(el\.id\)\}<\/span>\$\{NexaShape\.lockBtn\(!!el\.locked\)\}/.test(st2), /<label class="switch" title="잠금 - 끌기·삭제 막기">/.test(st2), (pg2.match(/NexaShape\.lockBtn\(!!o\.locked\)/g) || []).length, (sd.match(/NexaShape\.lockBtn\(/g) || []).length, /root\.NexaShape\.lockBtn\(!!d\.locked\)/.test(sc),
      /NexaShape\.lockPanel\(P, selEls\(\)\.every\(\(x\) => x\.locked\)\)/.test(st2), /NexaShape\.lockPanel\(box\.querySelector\("\[data-po-sec\]"\), true\)/.test(pg2), /NexaShape\.lockPanel\(box\.querySelector\("\[data-dsec\]"\), true\)/.test(sd)],
    [true, false, 2, 3, true, true, true, true]);
  eq("자물쇠 단추 · 메뉴 · 기능 찾기 → 한 함수(슬라이드 toggleLock · 페이지 objLock · 시트 drawLock)",
    [/b\.dataset\.nxLockb && el\) \{ toggleLock\(\)/.test(st2), /if \(f === "lock"\) toggleLock\(\);/.test(st2), /locked: lk, lock: \(\) => toggleLock\(\)/.test(st2), /NexaShape\.lockCommand\(\{ n: edit \? sel : 0/.test(st2),
      /if \(pp\) objLock\(pp\.dataset\.po\)/.test(pg2), /lock: \(\) => objLock\(id\)/.test(pg2), /NexaShape\.lockCommand\(\{ n: lkIds\.length, on: !!S\.obj && objLocked\(S\.obj\), run: \(\) => objLock\(S\.obj\)/.test(pg2),
      /if \(b\.dataset\.nxLockb\) return x\.drawLock\(\);/.test(sd), /locked, lock: \(\) => x\.drawLock\(\)/.test(sd), /run: \(\) => drawLock\(\) \}\)/.test(sj), /drawLock, drawLocked,/.test(sj)],
    [true, true, true, true, true, true, true, true, true, true, true]);
  eq("손잡이 흐리게 - 공용 attach 가 nx-locked · 시트 손잡이 상자 · 공용 CSS(손잡이 감춤 · 점선)",
    [/if \(rules\(id\)\.locked\) el\.classList\.add\("nx-locked"\)/.test(ob), /box\.classList\.toggle\("nx-locked", drawLocked\(one\.dataset\.did\)\)/.test(sj), /\.nx-sel\.nx-locked \.nx-h, \.nx-sel\.nx-locked \.pg-rot, #drawHandles\.nx-locked \{ display: none !important; \}/.test(cs2), /\.pg-obj\.sel\.nx-locked, #draws \.drw\.on\.nx-locked \{ outline-style: dashed; \}/.test(cs2)],
    [true, true, true, true]);
  eq("글 고치기 - 잠긴 글 상자(페이지) · 도형(시트)은 막는다(슬라이드 startEdit 과 같다)",
    [/if \(o\.locked\) body\.setAttribute\("contenteditable", "false"\)/.test(pg2), /SHAPE_LINES\.includes\(d\.shape\) \|\| !el \|\| d\.locked\) return false;/.test(sj), /function startEdit\(el\) \{\n    if \(!el \|\| el\.locked/.test(st2)], [true, true, true]);
  // F - 슬라이드 굵기 pt
  eq("슬라이드 굵기 - 어댑터 lwPt/lwPx · 패널 '굵기(pt)'(lwUnit px 없음) · 메뉴 단위 pt · 서식 줄 두께(pt) · 선 모양 lwPx · 액자 굵기(pt - 0.26.63 이름을 페이지 · 시트와 같게)",
    [(st2.match(/NexaShape\.lwPt\(x\.(width|strokeWidth)\)/g) || []).length, (st2.match(/NexaShape\.lwPx\(l\.w, x\.(width|strokeWidth)\)/g) || []).length, /lwUnit: "px"/.test(st2), /rotate: selEls\(\)\.every\(ROTATABLE\), unit: "px"/.test(st2),
      /data-f="width" value="\$\{NexaShape\.lwPt\(el\.width \|\| 2\)\}" title="두께\(pt\)"/.test(st2), /NexaShape\.lwPx\(\+t\.value, x\.width\)/.test(st2), /NexaShape\.lwPx\(\+v\.w, old\)/.test(st2), /<label>액자 굵기\(pt\)<\/label>[^\n]*data-lwpt="1"/.test(st2), /title="두께\(px\)"/.test(st2)],
    [2, 2, false, false, true, true, true, true, false]);
  // H - 계열 색
  const pal = (s, re) => { const m = re.exec(s); return m ? m[1] : null; };
  eq("슬라이드 계열 색 - 공용 seriesRow · 단추 data-sercolor · 공용 색 창 · seriesColors · 기본 색으로 · 팔레트 = render.js 와 같다 · 옛 안내 글 없음",
    [/NexaShape\.seriesRow\(items, \{ reset:/.test(st2), /data-sercolor="\$\{i\}"/.test(st2), /noneLabel: "기본 색"/.test(st2), /NexaShape\.seriesColors\(x\.colors, i, v \|\| ""\)/.test(st2), /data-sercolor-reset="1"/.test(st2),
      pal(st2, /const CHART_PAL = (\[[^\]]*\]);/) === pal(rj, /const CHART_PALETTE = (\[[^\]]*\]);/), /색은 \\`colors\\` \(요소 JSON/.test(st2)],
    [true, true, true, true, true, true, false]);
  eq("시트 계열 색 - 공용 seriesRow · seriesColors(pad = 팔레트 - 전과 같은 값) · data-d=c-color 그대로",
    [/root\.NexaShape\.seriesRow\(colors\)/.test(sc), /root\.NexaShape\.seriesColors\(d\.colors, i, v, \(j\) => PALETTE\[j % PALETTE\.length\]\)/.test(sc), /data-d="c-color" data-i="\$\{i\}"/.test(sc)], [true, true, true]);
  const NEW2 = ["잠금", "잠금 풀기", "잠금 - 옮기기·크기·지우기를 막음", "잠금을 풀었습니다", "잠갔습니다 - 옮기기·크기·지우기를 막습니다", "잠긴 개체입니다 - 잠금을 풀어야 고칠 수 있습니다", "개체를 고른 뒤 쓸 수 있습니다",
    "두께(pt)", "테두리(pt)", "액자 두께(pt) - 비우면 수준(약 2.25·중 4.5·강 7.5)", "계열 색", "기본 색", "기본 색으로", "계열 색을 모두 기본 색(팔레트)으로", "빈 값·글자는 없는 값. 데이터는 종류가 바뀌어도 그대로.", "굵기(pt)"];
  eq("i18n - 0.26.58 새 글이 영어 사전에", NEW2.filter((k) => !en.includes(JSON.stringify(k) + ":")), []);
}
// ---- 10. 슬라이드 어댑터 굵기 왕복(toShape · fromShape 를 떼어 돌린다 - 저장 px 그대로 · 패널 pt)
{
  const vm = require("vm"), src = read("studio.js");
  const grab = (s, name) => { const i = s.indexOf(`function ${name}(`); if (i < 0) return ""; let d = 0; const j = s.indexOf("{", i); for (let k = j; k < s.length; k++) { if (s[k] === "{") d++; else if (s[k] === "}") { d--; if (!d) return s.slice(i, k + 1); } } return ""; };
  const ctx = { console }; ctx.window = ctx; vm.createContext(ctx);
  vm.runInContext(read("nexa-shape.js"), ctx);
  vm.runInContext(`const Render = { lineBox: (e) => e };
    const isLine = (e) => e && (e.type === "line" || e.type === "arrow");
    function boxOf(el) { return isLine(el) ? Render.lineBox(el) : el; }
    const hasFill = (x) => ["rect", "ellipse", "pill", "text", "plan", "shape"].includes(x.type);
    const hasStroke = (x) => ["rect", "ellipse", "pill", "text", "shape"].includes(x.type);
    const ROTATABLE = (x) => !isLine(x) && !["table", "plan-table", "table-obj", "bullets", "code", "plan"].includes(x.type);
    const hasShadow = (x) => hasFill(x) || x.type === "image";
    const NexaShape = window.NexaShape;
    ${grab(src, "toShape")}
    ${grab(src, "fromShape")}
    ${grab(src, "imgBorderable")}
    window.T = { toShape, fromShape };`, ctx);
  const T = ctx.T, SS = ctx.NexaShape, cl = (o) => JSON.parse(J(o));
  const rect = { type: "rect", x: 0, y: 0, w: 100, h: 50, stroke: "#333333", strokeWidth: 1.5 }, ln = { type: "line", x1: 0, y1: 0, x2: 10, y2: 0, width: 3 };
  eq("toShape - 패널에는 pt(1.5px = 1.13pt · 3px = 2.25pt)", [T.toShape(rect).line.w, T.toShape(ln).line.w], [1.13, 2.25]);
  const put = (el, k, v) => T.fromShape(cl(el), SS.apply(T.toShape(el), k, v));
  eq("fromShape - 손대지 않으면 그대로 · 같은 pt 를 다시 고르면 옛 px · 색만 바꿔도 굵기 그대로",
    [J(T.fromShape(cl(rect), T.toShape(rect))) === J(rect), put(rect, "lw", 1.13).strokeWidth, put(ln, "lw", 2.25).width, put(rect, "lc", "#ff0000").strokeWidth, put(ln, "lc", "#ff0000").width], [true, 1.5, 3, 1.5, 3]);
  eq("fromShape - 다른 pt 를 고르면 px = pt ÷ 0.75(1.5pt = 2px · 0.5pt = 0.67px)", [put(rect, "lw", 1.5).strokeWidth, put(ln, "lw", 0.5).width], [2, 0.67]);
  // 0.26.59 - 공용 메뉴 회전 묶음의 뒤집기가 슬라이드 요소에 돌아온다(toShape 에 flipH · flipV · fromShape 가 바뀐 것만)
  const img = { type: "image", src: "a.png", x: 0, y: 0, w: 10, h: 10, flipV: true };
  eq("슬라이드 어댑터 뒤집기 - toShape 에 flipH · flipV · 공용 apply toggle 이 요소에(켬 · 끔) · 선은 그대로",
    [T.toShape(img).flipV, put(rect, "flipH", "toggle").flipH, "flipV" in put(img, "flipV", "toggle"), "flipH" in put(ln, "flipH", "toggle"), J(T.fromShape(cl(img), T.toShape(img))) === J(img)], [true, true, false, false, true]);
}
// ---- 11. 0.26.59 회전 · 뒤집기 한 줄(rotRow) · 공용 apply · 메뉴 · 기능 찾기 · 세 편집기 배선 · 그리기 차례(원문 대조)
{
  const r = S.rotRow({ rot: 30, flipH: true });
  eq("rotRow - 이름표 회전(°) · 숫자 칸 data-ns=rot 값 30 · 좌우(눌림 · aria-pressed true) · 상하(안 눌림) 단추 · 인라인 SVG · title",
    [has(r, "<label>회전(°)</label>"), has(r, /<input type="number" data-ns="rot" step="1" value="30"/), has(r, /class="nx-ord-b nx-flip-b on" data-ns="flipH" data-v="toggle" title="좌우 뒤집기" aria-label="좌우 뒤집기" aria-pressed="true"><svg class="nx-fl-i"/),
      has(r, /class="nx-ord-b nx-flip-b" data-ns="flipV" data-v="toggle" title="상하 뒤집기" aria-label="상하 뒤집기" aria-pressed="false"><svg/), has(r, 'role="group" aria-label="회전 · 뒤집기"')], [true, true, true, true, true]);
  const rs = S.rotRow({ rot: 0 }, { bare: true, rot: 'data-k="rot"', flip: (k) => `data-flip="${k}"`, mixed: true, title: "T" });
  eq("rotRow - 슬라이드 꼴(bare · data-k=rot · data-flip=H|V · 섞임 · title) · 이름표 없음 · noFlip", [has(rs, "<label>"), has(rs, /data-k="rot" step="1" value="" placeholder="섞임" data-mixed="rot" title="T"/), has(rs, 'data-flip="H"'), has(rs, 'data-flip="V"'), has(S.rotRow({}, { noFlip: true }), "nx-flip-b")], [false, true, true, true, false]);
  const box = { shape: "rect", w: 10, h: 10 }, line = { shape: "line", w: 10, h: 0 };
  eq("apply flipH · flipV - toggle 켬 → 끔(키 삭제) · '1' 켬 · '' 끔 · 선 · 차트 · 그림(모양 없음)",
    [S.apply(box, "flipH", "toggle").flipH, "flipH" in S.apply({ ...box, flipH: true }, "flipH", "toggle"), S.apply(box, "flipV", "1").flipV, "flipV" in S.apply({ ...box, flipV: true }, "flipV", ""), S.apply(line, "flipH", "toggle") === line, S.apply({ type: "chart" }, "flipV", "toggle").flipV, S.apply({ src: "a.png" }, "flipV", "toggle").flipV],
    [true, false, true, false, true, undefined, true]);
  const it = S.rotItems(0, () => {}, () => {}, { h: true, v: false, act: () => {} }).map((x) => (typeof x === "string" ? x : x.h || x.label));
  eq("rotItems 4번째 인자 - 회전 항목 뒤 구분선 + 좌우 · 상하 뒤집기(그림 · 켬 표시) · 없으면 전과 같다", [it.slice(-3), S.rotItems(0, () => {}, () => {}).length, S.rotItems(0, () => {}, () => {}, { h: true, act: () => {} }).slice(-2).map((x) => [!!x.svg, !!x.on])], [["-", "좌우 뒤집기", "상하 뒤집기"], 7, [[true, true], [true, false]]]);
  const got = []; const mi = S.menu({ shape: "rect", w: 1, h: 1, flipV: true }, { title: "t", set: (fn) => got.push(fn({ shape: "rect", flipV: true })) });
  const fv = mi.find((x) => x && x.label === "상하 뒤집기"); if (fv) fv.act();
  eq("공용 메뉴 - 닫힌 도형 · 그림에 뒤집기 항목(지금 켜짐 표시 · 누르면 toggle) · 선은 없음 · a.flip false 면 없음 · 잠기면 끔",
    [!!fv && fv.on, got.length === 1 && !("flipV" in got[0]), S.menu({ shape: "line", w: 1, h: 0 }, { title: "t", set() {} }).some((x) => x && x.label === "좌우 뒤집기"), S.menu({ src: "a" }, { kind: "image", title: "t", set() {} }).some((x) => x && x.label === "좌우 뒤집기"),
      S.menu({ shape: "rect" }, { title: "t", set() {}, flip: false }).some((x) => x && x.label === "좌우 뒤집기"), S.menu({ shape: "rect" }, { title: "t", set() {}, locked: true, lock() {} }).find((x) => x && x.label === "좌우 뒤집기").disabled], [true, true, false, true, false, true]);
  const fc = S.flipCommands({ n: 0 }), fc2 = S.flipCommands({ n: 2, group: "g", run: (k) => got.push(k) }); fc2[1].run();
  eq("flipCommands - id flipH · flipV · 이름 · 고른 것이 없으면 끔 + 까닭 · 실행은 축(H | V)", [fc.map((c) => [c.id, c.label, c.disabled, !!c.why]), fc2.map((c) => [c.group, c.disabled]), got[got.length - 1]], [[["flipH", "좌우 뒤집기", true, true], ["flipV", "상하 뒤집기", true, true]], [["g", false], ["g", false]], "V"]);
  const st = read("studio.js"), pg = read("page.js"), pr = read("page-render.js"), sj = read("sheet.js"), sd = read("sheetside.js"), sh = read("sheet.html"), rj = read("render.js");
  eq("세 편집기 패널 - 공용 rotRow(슬라이드 data-k · data-flip 그대로 · 페이지 그림 data-pn=rot · 도형 data-ns) · 도형 칸에서 회전은 빼고 순서 · 맞춤 아래로 · 시트 그림 · 도형",
    [/NexaShape\.rotRow\(el, \{ bare: true, rot: 'data-k="rot"', flip: \(k\) => `data-flip="\$\{k\}"`/.test(st), /NexaShape\.rotRow\(o, \{ rot: 'data-pn="rot"', disabled: !NexaShape\.canTurn\(o\) \}\)/.test(pg), /\$\{isLn \? "" : NexaShape\.rotRow\(o, \{ disabled: !shapePeers\(o\.id\)\.some\(NexaShape\.canTurn\) \}\)\}\$\{NexaShape\.rows\(o, \{[^}]*no: \["rot"\] \}\)/.test(pg),
      /<label>순서<\/label>\$\{ord\}\n\s*\$\{NexaShape\.rotRow\(d, \{ disabled: !NexaShape\.canTurn\(d\) \}\)\}/.test(sd), /\$\{lined \? "" : NexaShape\.rotRow\(d, \{ disabled: !NexaShape\.canTurn\(d\) \}\)\}\$\{NexaShape\.rows\(d, \{ unit: "px", no: \["rot"\] \}\)\}/.test(sd), /b\.dataset\.flip && el\) \{ const k = "flip" \+ b\.dataset\.flip; mutate\(\(x\) => \{ if \(x\[k\]\) delete x\[k\]; else x\[k\] = true; \}, TURNABLE\)/.test(st)], [true, true, true, true, true, true]);
  // 0.26.59 보완 - 잠긴 것 + 선 + 도형을 함께 골라 뒤집기 · 회전 → 도형만 바뀐다(세 편집기 각각 실제 판정 · 실행 줄을 떼어 돌린다)
  {
    const vm = require("vm"), mk = () => { const c = { console }; c.window = c; vm.createContext(c); vm.runInContext(read("nexa-shape.js"), c); return c; }, ctx = mk(), cs = mk(), cp = mk();
    const grab = (s, name) => { const i = s.indexOf(`function ${name}(`); if (i < 0) return ""; let d = 0; const j = s.indexOf("{", i); for (let k = j; k < s.length; k++) { if (s[k] === "{") d++; else if (s[k] === "}") { d--; if (!d) return s.slice(i, k + 1); } } return ""; };
    const line = (src, re) => { const m = src.match(re); return m ? m[0] : ""; };
    // 슬라이드 - ROTATABLE · TURNABLE · 패널 ⇋⇅ 처리 줄 · 기능 찾기 실행 · 서식 줄 메뉴의 대상 판정
    const sl = [{ id: "a", type: "rect", x: 0, y: 0, w: 10, h: 10 }, { id: "b", type: "rect", locked: true }, { id: "c", type: "line", x1: 0, y1: 0, x2: 5, y2: 0 }, { id: "d", type: "table" }];
    vm.runInContext(`const isLine = (e) => e && (e.type === "line" || e.type === "arrow");
      ${line(st, /const ROTATABLE = [^\n]*/)}
      ${line(st, /const TURNABLE = [^\n]*/)}
      ${line(st, /const editEls = [^\n]*/)}
      let SEL = []; const selEls = () => SEL, snapshot = () => {}, afterChange = () => {}, Render = { lineBox: (e) => e };
      ${grab(st, "mutate")}
      window.slideFlip = (els, f) => { SEL = els; const b = { dataset: { flip: f } }, el = els[0]; (() => { ${line(st, /if \(b\.dataset\.flip && el\) \{[^\n]*?return; \}/)} })(); return els; };
      window.slideRun = (els, k) => { SEL = els; mutate((x) => { if (x["flip" + k]) delete x["flip" + k]; else x["flip" + k] = true; }, TURNABLE); return els; };
      window.TURN = TURNABLE;`, ctx);
    const s1 = ctx.slideFlip(JSON.parse(J(sl)), "H"), s2 = ctx.slideFlip(JSON.parse(J(sl)).slice(1), "V");
    eq("슬라이드 - 잠긴 것 + 선 + 표 + 도형을 함께 골라 ⇋ → 도형만 flipH · 선 · 잠긴 것 · 표 그대로 · 대상이 없으면(첫 요소가 잠김 · 선 · 표뿐) 아무것도 안 바뀜 · 기능 찾기 판정 같음",
      [s1.map((x) => !!x.flipH), s2.map((x) => !!x.flipV), ctx.slideRun(JSON.parse(J(sl)), "V").map((x) => !!x.flipV), sl.map(ctx.TURN)], [[true, false, false, false], [false, false, false], [true, false, false, false], [true, false, false, false]]);
    eq("슬라이드 - 회전 칸(여럿)도 TURNABLE 로 거른다 · 서식 줄 ↻ ▾ 메뉴 · 오른쪽 메뉴(some(TURNABLE))", [/\.filter\(\(x\) => \(k === "rot" \? TURNABLE\(x\) :/.test(st), (st.match(/, TURNABLE\)/g) || []).length >= 5, /rotate: selEls\(\)\.some\(TURNABLE\)/.test(st)], [true, true, true]);
    // 시트 - flipIds · drawFlip(기능 찾기) · 메뉴 / 패널(공용 apply - 잠긴 것은 drawEdit 이 빼고 선 · 차트는 canTurn)
    const dr = { a: { type: "shape", shape: "rect" }, b: { type: "shape", shape: "rect", locked: true }, c: { type: "shape", shape: "line", w: 10, h: 0 }, d: { type: "chart" }, e: { type: "image", src: "p.png" } };
    vm.runInContext(`const S = { drawSel: new Set(["a", "b", "c", "d", "e"]) }, D = ${J(dr)}, drawOf = (id) => D[id], toast = () => {}, LOCK_SAY = "", mutate = (fn) => fn();
      ${line(sj, /const flipIds = [^\n]*/)}
      ${grab(sj, "drawFlip")}
      drawFlip("H"); window.sheetD = D;`, cs);
    const Sx = ctx.NexaShape, viaApply = Object.fromEntries(Object.entries(dr).map(([k, d]) => [k, d.locked ? d : Sx.apply(d, "flipV", "toggle")]));
    eq("시트 - 잠긴 것 + 선 + 차트 + 도형 + 그림을 함께 골라 뒤집기 → 도형 · 그림만(기능 찾기 drawFlip · 메뉴 · 패널의 공용 apply) · 선에 flipH/V 없음",
      [Object.values(cs.sheetD).map((d) => !!d.flipH), Object.values(viaApply).map((d) => !!d.flipV), Sx.apply(dr.c, "rot", 30).rot, Sx.apply(dr.b, "rot", 30).rot, Sx.apply(dr.d, "rot", 30).rot], [[true, false, false, false, true], [true, false, false, false, true], undefined, undefined, undefined]);
    // 페이지 - 기능 찾기 flIds · 패널 · 메뉴(changeObjs 가 잠긴 것을 빼고 공용 apply 가 선을 뺀다)
    const po = { a: { shape: "rect" }, b: { shape: "rect", locked: true }, c: { shape: "arrow", flip: true }, e: { type: "image" } };
    vm.runInContext(`const lkIds = ["a", "b", "c", "e"], P = ${J(po)}, objAt = (id) => P[id];
      ${line(pg, /const flIds = [^\n]*/)}
      window.pageIds = flIds;`, cp);
    eq("페이지 - 잠긴 것 + 선 + 도형 + 그림을 함께 골라 뒤집기 → 대상 = 도형 · 그림(기능 찾기 flIds = canTurn) · 선의 기울기 flip 은 그대로 · flipH 생기지 않음",
      [Array.from(cp.pageIds), J(Sx.apply(po.c, "flipH", "toggle")) === J(po.c), Sx.canTurn(po.b), Sx.canTurn(null)], [["a", "e"], true, false, false]);
  }
  eq("기능 찾기 - 세 편집기에 flipCommands(시트 drawFlip · 페이지 changeObjs · 슬라이드 mutate ROTATABLE · 잠긴 것 뺌)",
    [/NexaShape\.flipCommands\(\{ n: lkIds\.length && flipIds\(\)\.length, run: \(k\) => drawFlip\(k\) \}\)/.test(sj), /NexaShape\.flipCommands\(\{ n: flIds\.length, run: \(k\) => changeObjs\(flIds/.test(pg), /NexaShape\.flipCommands\(\{ n: edit \? selEls\(\)\.filter\(TURNABLE\)\.length/.test(st)], [true, true, true]);
  // 그리기 차례 - 슬라이드(기준): rotate → scaleX(-1) → scaleY(-1) · 시트: drwXf 같은 차례 · 페이지: 바깥 상자 rotate + 안쪽 그림 scale(합치면 같은 변환 - 손잡이가 상자 안)
  const sx = /const drwXf = \(rot, d\) => \[rot \? `rotate\(\$\{rot\}deg\)` : "", d && d\.flipH \? "scaleX\(-1\)" : "", d && d\.flipV \? "scaleY\(-1\)" : ""\]/.test(sj);
  eq("그리기 차례 rotate → scale - 슬라이드 render.js(기준) · 시트 drwXf(도형 · 그림 두 갈래 · 회전 손잡이 미리 보기) · 페이지 flipInto(도형 SVG · 그림 래퍼)",
    [/\$\{el\.rot \? `rotate\(\$\{\+el\.rot\}deg\) ` : ""\}\$\{el\.flipH \? "scaleX\(-1\) " : ""\}\$\{el\.flipV \? "scaleY\(-1\)" : ""\}/.test(rj), sx, (sj.match(/drwXf\((rot|irot), d\)/g) || []).length, /show: \(t, a\) => \{ t\.el\.style\.transform = drwXf\(a, drawOf\(t\.id\)\)/.test(sj),
      /const fx = \[o\.flipH \? "scaleX\(-1\)" : "", o\.flipV \? "scaleY\(-1\)" : ""\]/.test(pr), /flipInto\(box, o\)/.test(pr), /if \(svg && !OBJ_LINES\.includes\(o\.shape\)\) flipInto\(svg, o\)/.test(pr)], [true, true, 3, true, true, true, true]);
  eq("좌우 뒤집기의 글 되돌리기 - 슬라이드 [data-fliph] .rs-box · 시트 data-fliph + .drw-text scaleX(-1) · 페이지는 글을 뒤집지 않고 그림만(상하는 슬라이드처럼 글도 scaleY)",
    [rj.includes(".rs-el[data-fliph] .rs-box{transform:scaleX(-1)}"), /\$\{d\.flipH \? ' data-fliph="1"' : ""\}/.test(sj), sh.includes("#draws .drw.shape[data-fliph] > .drw-text { transform: scaleX(-1); }"), /if \(o\.flipV\) \{ t\.style\.transform = "scaleY\(-1\)"/.test(pr)], [true, true, true, true]);
  const en = read("i18n/en.js");
  eq("i18n - 0.26.59 새 글이 영어 사전에", ["시계 방향, 가운데 기준", "회전 · 뒤집기", "좌우 뒤집기", "상하 뒤집기", "뒤집을 수 있는 개체(도형 · 글 상자 · 그림 - 잠기지 않은 것)를 고른 뒤 쓸 수 있습니다"].filter((k) => !en.includes(JSON.stringify(k) + ":")), []);
}
// ---- 12. 0.26.59 보완 - 슬라이드 '여럿 중 일부만 잠김': 바꿀 대상 = editEls(고른 것 중 안 잠긴 것) - 서식 줄 · 메뉴(mutate) · 속성 칸(data-k) · 묶음 단추(.seg) · 잠금 토글은 예외(실제 줄을 떼어 돌린다)
{
  const vm = require("vm"), st = read("studio.js"), line = (re) => { const m = st.match(re); return m ? m[0] : ""; };
  const grab = (name) => { const i = st.indexOf(`function ${name}(`); if (i < 0) return ""; let d = 0; const j = st.indexOf("{", i); for (let k = j; k < st.length; k++) { if (st[k] === "{") d++; else if (st[k] === "}") { d--; if (!d) return st.slice(i, k + 1); } } return ""; };
  const ctx = { console }; ctx.window = ctx; vm.createContext(ctx);
  vm.runInContext(`const isLine = (e) => e && (e.type === "line" || e.type === "arrow"), Render = { lineBox: (e) => e }, toast = () => {};
    ${line(/const ROTATABLE = [^\n]*/)}
    ${line(/const TURNABLE = [^\n]*/)}
    let SEL = [], EL = null, UNDO = 0; const selEls = () => SEL, selEl = () => EL, snapshot = () => { UNDO++; }, afterChange = () => {};
    const setProp = (x, k, v) => { x[k] = v; };
    ${line(/const editEls = [^\n]*/)}
    ${grab("mutate")}
    ${grab("toggleLock")}
    const pick = () => { const a = [{ type: "rect", fill: "#000000" }, { type: "rect", fill: "#000000", locked: true }, { type: "text", fill: "#000000" }]; SEL = a; EL = a[0]; UNDO = 0; return a; };
    window.R = {
      ftb: () => { const a = pick(); mutate((x) => { x.fill = "#ffffff"; }); return a.map((x) => x.fill); },
      datak: (k, v) => { const a = pick(), el = EL, all = k === "locked", geo = ["x", "y", "w", "h"].includes(k); ${line(/const targets = \(k === "text"[^\n]*?;/)} targets.forEach((x) => setProp(x, k, v)); return a.map((x) => x[k]); },
      seg: () => { const a = pick(), el = EL, sg = { dataset: { k: "align" } }, b = { dataset: { v: "center" } }; (() => { ${line(/if \(sg && el\) \{ const ts = [^\n]*?return; \}/)} })(); return a.map((x) => x.align || ""); },
      segNone: () => { const a = pick(); EL = a[1]; SEL = [a[1]]; const el = EL, sg = { dataset: { k: "align" } }, b = { dataset: { v: "center" } }; (() => { ${line(/if \(sg && el\) \{ const ts = [^\n]*?return; \}/)} })(); return [a[1].align || "", UNDO]; },
      lock: () => { const a = pick(); toggleLock(); return a.map((x) => !!x.locked); },
      rot: () => { const a = [{ type: "rect" }, { type: "image", src: "a.png" }, { type: "rect", locked: true }, { type: "line" }, { type: "table" }]; SEL = a; EL = a[0]; const el = EL, k = "rot", all = false, geo = false; ${line(/const targets = \(k === "text"[^\n]*?;/)} targets.forEach((x) => setProp(x, k, 30)); return a.map((x) => x.rot); },
    };`, ctx);
  const R = ctx.R;
  eq("슬라이드 서식 줄 · 메뉴(mutate → editEls) - 잠긴 것 + 같은 종류 + 다른 종류를 함께 골라 채움 흰색 → 잠긴 것만 그대로", R.ftb(), ["#ffffff", "#000000", "#ffffff"]);
  eq("슬라이드 속성 칸(data-k) - 위치 x · 같은 종류 공통 칸(채움)이 잠긴 것을 건너뛴다 · 잠금 칸(locked)은 예외", [R.datak("x", 30), R.datak("fill", "#ff0000"), R.datak("locked", true)], [[30, undefined, 30], ["#ff0000", "#000000", "#000000"], [true, true, true]]);
  eq("슬라이드 묶음 단추(.seg) - 잠긴 것은 건너뛴다 · 대상이 없으면 실행 취소 단계도 없음", [R.seg(), R.segNone()], [["center", "", ""], ["", 0]]);
  eq("슬라이드 잠금 토글 - 잠긴 것도 대상(첫 요소가 안 잠겼으면 모두 잠금)", R.lock(), [true, true, true]);
  eq("슬라이드 회전 칸(data-k=rot · 여럿) - 종류와 무관하게 TURNABLE 전부(도형 + 그림)에 같은 각도 · 잠긴 것 · 선 · 표는 그대로", R.rot(), [30, 30, undefined, undefined, undefined]);
}
// ---- 13. 0.26.59 보완 - 새로 생긴 사본은 잠기지 않는다(공용 NexaObjects.unlocked · 세 편집기 붙여넣기 · 복제) · 시트 여럿 고름 회전 · 뒤집기 줄
{
  const st = read("studio.js"), pg = read("page.js"), sj = read("sheet.js"), sd = read("sheetside.js"), ob = read("nexa-objects.js");
  const src = [{ id: "g", type: "group", locked: true, children: [{ id: "c", type: "rect", locked: true }] }, { id: "s1", d: { type: "image", src: "a.png", locked: true, crop: [0, 0, 0, 0] } }];
  const u = O.unlocked(src);
  eq("unlocked - 깊은 사본에서 locked 를 모두 뗀다(묶음 자식 · 시트 {id, d}) · 원본은 그대로 · 다른 값은 그대로", [J(u), src[0].locked, src[1].d.locked, O.unlocked(null), O.unlocked(3)],
    [J([{ id: "g", type: "group", children: [{ id: "c", type: "rect" }] }, { id: "s1", d: { type: "image", src: "a.png", crop: [0, 0, 0, 0] } }]), true, true, null, 3]);
  eq("세 편집기 붙여넣기 · 복제 길 - pasteRec 의 unlocked · 페이지 objPaste · 시트 paste · duplicate · 슬라이드 dupEl(붙여넣기도 dupEl)",
    [/data = unlocked\(mine \? CLIP\.data : rec\.data\)/.test(ob), (ob.match(/pasteForeign\(unlocked\(/g) || []).length, /const c = JSON\.parse\(JSON\.stringify\(o\)\), y0 = c\._top; delete c\._top; delete c\.locked;/.test(pg), (sj.match(/\.\.\.NexaObjects\.unlocked\(d\), id: nid/g) || []).length,
      /const c = clone\(el\); c\.id = newElId\(s\); delete c\.locked;/.test(st), /paste: \(data, n\) => dupEl\(data, 16 \* n\)/.test(st), /c\.id = rid\("o"\); delete c\.locked;/.test(pg)], [true, 2, true, 2, true, true, true]);
  // 시트 여럿 고름 - 순서 아래 rotRow(대상 = canTurn · 섞임 · 대상 없으면 끔) · 패널 단추가 고른 것 모두에(bind target)
  const ex = (sd.match(/\$\{\(\(t\) => NexaShape\.rotRow\([^\n]*\)\)\(list\.map\(\(\[, d\]\) => d\)\.filter\(NexaShape\.canTurn\)\)\}/) || [""])[0].slice(2, -1);
  const mk = (list) => new Function("NexaShape", "list", `return ${ex};`)(S, list);
  const m1 = mk([["a", { type: "shape", shape: "rect", rot: 30 }], ["b", { type: "image", rot: 0 }], ["c", { type: "shape", shape: "line" }], ["d", { type: "shape", shape: "rect", locked: true, rot: 90 }]]);
  const m2 = mk([["c", { type: "shape", shape: "line" }], ["d", { type: "shape", shape: "rect", locked: true }]]);
  const m3 = mk([["a", { type: "shape", shape: "rect", rot: 45, flipH: true }], ["b", { type: "image", rot: 45 }]]);
  eq("시트 여럿 고름 rotRow - 순서 아래 · 대상(잠기지 않은 도형 · 그림) 회전이 다르면 섞임 · 대상 없으면 칸 · 단추 끔 · 같으면 그 값",
    [/<label>순서<\/label>\$\{ord\}\n\s*\$\{\(\(t\) => NexaShape\.rotRow/.test(sd), /placeholder="섞임" data-mixed="rot"/.test(m1), /data-ns="rot" disabled/.test(m2) && /data-ns="flipH" data-v="toggle" disabled/.test(m2), /value="45"/.test(m3) && /nx-flip-b on" data-ns="flipH"/.test(m3), /disabled/.test(m1)],
    [true, true, true, true, false]);
  const tg = (sd.match(/target: \(el\) => \{ const l = selDraws\(\); if \(l\.length > 1 && el && el\.closest && el\.closest\("\.nx-rotrow"\)\) \{ const t = l\.find\(\(\[, d\]\) => NexaShape\.canTurn\(d\)\); return t \? t\[0\] : null; \}/) || [""])[0];
  const pick = new Function("NexaShape", "selDraws", "el", `const f = { ${tg} return "old"; } }; return f.target(el);`);
  const inRow = { closest: (s) => (s === ".nx-rotrow" ? {} : null) };
  eq("시트 여럿 고름 - 회전 · 뒤집기 줄의 칸 · 단추는 대상 하나를 넘겨 set(drawEdit)이 고른 것 모두에 · 대상이 없으면 아무것도 안 함 · 다른 칸은 전과 같은 판정",
    [pick(S, () => [["c", { type: "shape", shape: "line" }], ["a", { type: "shape", shape: "rect" }]], inRow), pick(S, () => [["c", { type: "shape", shape: "line" }], ["d", { shape: "rect", locked: true }]], inRow), pick(S, () => [["a", {}], ["b", {}]], { closest: () => null })],
    ["a", null, "old"]);
  // 적용 결과(drawEdit 과 같은 규칙: 잠긴 것 빼고 공용 apply) - 잠긴 것 · 선 · 차트는 그대로
  const all = [{ type: "shape", shape: "rect" }, { type: "image" }, { type: "shape", shape: "line" }, { type: "chart" }, { type: "shape", shape: "rect", locked: true }];
  eq("시트 여럿 고름 뒤집기 · 회전 적용 - 도형 · 그림만 flipH · rot 30", [all.map((d) => (d.locked ? d : S.apply(d, "flipH", "toggle")).flipH || false), all.map((d) => (d.locked ? d : S.apply(d, "rot", 30)).rot || 0)], [[true, true, false, false, false], [30, 30, 0, 0, 0]]);
}
// ---- 14. 0.26.61 개체 링크 - 공용 linkSafe · setLink · linkRow · bindLink · linkOpen · linkClick · linkCommand(id objLink) · 세 편집기 배선
{
  const cases = [["https://a.example/x?y=1", "https://a.example/x?y=1"], [" http://a.b ", "http://a.b"], ["mailto:a@b.c", "mailto:a@b.c"], ["#intro", "#intro"], ["#'My Tab'!A1", "#'My Tab'!A1"],
    ["www.a.com", "https://www.a.com"], ["javascript:alert(1)", ""], ["JaVaScRiPt:x", ""], [" javascript:x", ""], ["data:text/html,x", ""], ["vbscript:x", ""], ["file:///c:/x", ""], ["C:\\x.txt", ""],
    ["#", ""], ["", ""], ["https:", ""], ["http://a\nb", ""], ["x".repeat(2001), ""], [5, ""], [null, ""], [{ deck: "d" }, ""]];
  eq("linkSafe - 주소(http(s) · mailto) · #대상만 · www. 에 https:// · javascript: · data: · vbscript: · file: · 경로 · 제어 문자 · 2000자 넘음 · 글 아님 = ''",
    cases.map(([v]) => S.linkSafe(v)), cases.map(([, w]) => w));
  eq("linkKind · canLink - 선 · 화살표(shape · 슬라이드 type) · 차트 · 없음은 못 건다",
    [S.linkKind("#a"), S.linkKind("https://a.b"), S.linkKind("javascript:x"), S.canLink({ type: "image" }), S.canLink({ shape: "rect" }), S.canLink({ shape: "line" }), S.canLink({ type: "shape", shape: "arrow" }), S.canLink({ type: "arrow" }), S.canLink({ type: "chart" }), S.canLink(null)],
    ["inner", "url", "", true, true, false, false, false, false, false]);
  const o = { id: "a", w: 1 }, o2 = S.setLink(o, " https://a.b ");
  eq("setLink - 거른 값 저장 · 빈 값 = 키 삭제 · 못 쓰는 값 = null · 같은 값 = 그대로 · 시트 연결(객체)은 그대로 · 원본 불변",
    [o2, S.setLink(o2, ""), S.setLink(o, "javascript:x"), S.setLink(o2, "https://a.b") === o2, S.setLink({ link: { deck: "d" } }, "https://x.y").link.deck, o],
    [{ id: "a", w: 1, link: "https://a.b" }, { id: "a", w: 1 }, null, true, "d", { id: "a", w: 1 }]);
  const r1 = S.linkRow({ link: "https://a.b/?q=1&r=\"2\"" }), r0 = S.linkRow({}), rs = S.linkRow({ link: "#3" }, { attr: 'data-k="link"', placeholder: "P", bare: true });
  eq("linkRow - 이름표 · 글 칸 input[data-nx-link](값 이스케이프) · [열기] data-nx-linkopen + data-nx-keep(잠겨도 켬) · 링크 없으면 [열기] 끔 · 화면 속성(slide data-k) · bare · 시트 연결은 알림 글",
    [r1.startsWith("<label>링크</label>"), /<input type="text" data-nx-link="1" value="https:\/\/a\.b\/\?q=1&amp;r=&quot;2&quot;"/.test(r1), /data-nx-linkopen="1" data-nx-keep="1" title=/.test(r1),
      /data-nx-linkopen="1" data-nx-keep="1" disabled/.test(r0), /data-nx-link="1" data-k="link" value="#3" placeholder="P"/.test(rs), rs.startsWith("<div"), /시트 연결/.test(S.linkRow({ link: { deck: "d" } })), /data-nx-link=/.test(S.linkRow({ link: { deck: "d" } }))],
    [true, true, true, true, true, true, true, false]);
  eq("linkTip - 문서 안은 '로 이동' · 주소는 '열기'(슬라이드 편집 화면과 같은 글)", [S.linkTip("#3"), S.linkTip("https://a.b")], ["Ctrl+클릭 = #3 로 이동", "Ctrl+클릭 = https://a.b 열기"]);
  const opened = [], went = []; globalThis.open = (u, t, f) => { opened.push([u, t, f]); return null; };
  const lo = [S.linkOpen("https://a.b", null), S.linkOpen("#Sheet2!A1", (to, v) => went.push([to, v])), S.linkOpen("#x", null), S.linkOpen("javascript:alert(1)", () => went.push("bad"))];
  delete globalThis.open;
  eq("linkOpen - 주소는 새 창 noopener · #… 는 go(# 뺀 대상, 원래 값) · go 없는 #… · javascript: 는 false(열지 않음)", [lo, opened, went], [[true, true, false, false], [["https://a.b", "_blank", "noopener"]], [["Sheet2!A1", "#Sheet2!A1"]]]);
  const lc = S.linkCommand({ n: 1, run: () => went.push("run") }), lc0 = S.linkCommand({});
  lc.run();
  eq("linkCommand - id objLink · 이름 · 무리 개체 · 고른 것 없으면 끔 + 까닭", [lc.id, lc.label, lc.group, lc.disabled, lc0.disabled, !!lc0.why, went[went.length - 1]], ["objLink", "개체 링크…", "개체", false, true, true, "run"]);
  // bindLink - 가짜 host(capture 처리기 둘) · 거르기 · 되돌리기 · 잠금 · check · [열기]
  const mkHost = () => { const L = {}; return { L, contains: () => true, addEventListener: (t, f, cap) => { L[t] = f; } }; };
  const h = mkHost(), saved = [], toasts = [], opens = [], db = { a: { id: "a", link: "https://old.x" }, k: { id: "k", locked: true } };
  S.bindLink(h, { target: (el) => el.id, get: (id) => db[id], set: (id, v) => saved.push([id, v]), locked: (id) => !!db[id].locked, check: (v) => (v === "#none" ? "없음" : ""), toast: (m) => toasts.push(m), open: (v) => opens.push(v) });
  const ch = (id, value) => { const i = { id, value, dataset: { nxLink: "1" } }; let st = 0; h.L.change({ target: i, stopPropagation: () => { st++; } }); return [i.value, st]; };
  const c1 = ch("a", " https://new.x "), c2 = ch("a", "javascript:alert(1)"), c3 = ch("a", ""), c4 = ch("k", "https://x.y"), c5 = ch("a", "#none");
  const inp = { value: " mailto:a@b.c " }, row = { querySelector: () => inp }, btn = { disabled: false, closest: (s) => (s === ".nx-linkrow" ? row : null) };
  let pv = 0; h.L.click({ target: { closest: (s) => (s === "button[data-nx-linkopen]" ? btn : null) }, stopPropagation: () => {}, preventDefault: () => { pv++; } });
  eq("bindLink - 거른 값 저장(공백 제거) · javascript: = 알림 + 칸 되돌림(저장 없음) · 빈 값 = '' 저장(지움) · 잠긴 개체 = 저장 없음 · check 까닭 = 알림 + 되돌림 · 먼저 받는다(stopPropagation) · [열기] = 칸의 거른 값으로",
    [saved, toasts.length, c2[0], c4[0], c5[0], [c1[1], c2[1]], opens, pv], [[["a", "https://new.x"], ["a", ""]], 2, "https://old.x", "", "https://old.x", [1, 1], ["mailto:a@b.c"], 1]);
  // linkClick - Ctrl+누르기만 · Shift/Alt 와 같이면 전과 같다 · pointerdown 과 mousedown 한 번만 열기 · 링크 없는 개체는 그대로
  const lay = mkHost(), op2 = []; S.linkClick(lay, { find: (e) => e.lk, open: (v) => op2.push(v) });
  const ev = (k, x) => { const e = { button: 0, ctrlKey: true, shiftKey: false, altKey: false, metaKey: false, lk: "https://a.b", ...x, st: 0, preventDefault() {}, stopPropagation() { this.st++; }, stopImmediatePropagation() {} }; lay.L[k](e); return e.st; };
  const s1 = [ev("pointerdown", {}), ev("mousedown", {}), ev("click", {})], s2 = ev("pointerdown", { shiftKey: true }), s3 = ev("pointerdown", { ctrlKey: false }), s4 = ev("pointerdown", { lk: "javascript:x" }), s5 = ev("mousedown", { lk: "#t" });
  eq("linkClick - Ctrl+누르기 = 열기 한 번(pointerdown · 뒤따른 mousedown · click 은 막기만) · Shift · Ctrl 없음 · 못 쓰는 링크는 그냥 두고 · mousedown 만 온 누르기도 연다", [s1, s2, s3, s4, s5, op2], [[1, 1, 1], 0, 0, 0, 1, ["https://a.b", "#t"]]);
  // 세 편집기 배선(원문 검사) - 공용 칸 · 같은 id · Ctrl+누르기 · 내보내기 · 거르기
  const st = read("studio.js"), pg = read("page.js"), sj = read("sheet.js"), sd = read("sheetside.js"), pr = read("page-render.js");
  eq("슬라이드 - 속성 칸을 공용 linkRow 로(data-k=\"link\" 그대로 - 저장 · PPTX 불변) · [열기] = followEdit · 저장 · 메뉴 · 발표 화면 열기 모두 linkSafe · 기능 찾기 objLink",
    [/NexaShape\.linkRow\(el, \{ attr: 'data-k="link"'/.test(st), /NexaShape\.bindLink\(P, \{ open: \(v\) => followEdit\(v\), toast, check: slideLinkWhy \}\)/.test(st), /else if \(k === "link"\) \{ const t = NexaShape\.linkSafe\(/.test(st),
      /if \(t\.dataset\.k === "link" && t\.value\.trim\(\) && !NexaShape\.linkSafe\(t\.value\)\)/.test(st), /const u = NexaShape\.linkSafe\(v\); if \(u\) window\.open\(u, "_blank", "noopener"\)/.test(st), (st.match(/NexaShape\.linkSafe\(v\)/g) || []).length >= 2 && /NexaShape\.linkWhy\(v, slideLinkWhy\)/.test(st), /NexaShape\.linkCommand\(\{ n: edit && el && !el\.locked/.test(st)],
    [true, true, true, true, true, true, true]);
  eq("페이지 - 그림 · 도형(선 뺌) 칸 · bindLink(set changeObj · 책갈피 · 제목 check · 잠금) · 두 개체 층 linkClick · 열기 goRef · 풍선말 · page-render data-link · 기능 찾기 objLink",
    [(pg.match(/NexaShape\.linkRow\(o, \{ placeholder: "https:\/\/… · #책갈피 · #제목 문단 id"/g) || []).length, /NexaShape\.canLink\(o\) \? NexaShape\.linkRow\(o/.test(pg), /NexaShape\.bindLink\(pp, \{/.test(pg) && /set: \(id, v\) => changeObj\(id, \(x\) => NexaShape\.setLink\(x, v\) \|\| x\)/.test(pg),
      /check: \(v\) => \(v\[0\] === "#" && !P\.refTarget\(S\.deck, v\.slice\(1\)\)/.test(pg), /NexaShape\.linkClick\(layer, \{/.test(pg), /function openObjLink\(v\) \{ if \(!NexaShape\.linkOpen\(v, \(to\) => goRef\(to\)\)\)/.test(pg),
      /if \(el\.dataset\.link\) el\.title = NexaShape\.linkTip\(el\.dataset\.link\)/.test(pg), /if \(typeof o\.link === "string" && o\.link && !OBJ_LINES\.includes\(o\.shape\)\) el\.dataset\.link = o\.link;/.test(pr), /NexaShape\.linkCommand\(\{ n: S\.obj && NexaShape\.canLink\(objAt\(S\.obj\)\) && !objLocked\(S\.obj\)/.test(pg)],
    [2, true, true, true, true, true, true, true, true]);
  eq("시트 - 그림 · 닫힌 도형 칸(선 뺌) · bindLink(drawEdit · 하나 고름 · 잠금) · #gridIn linkClick · 열기 = 칸 링크 followHref · data-link · 풍선말 · 기능 찾기 objLink",
    [(sd.match(/NexaShape\.linkRow\(d, \{ placeholder: "https:\/\/… · #탭!A1 · #A1"/g) || []).length, /\$\{lined \? "" : NexaShape\.linkRow\(d/.test(sd), /NexaShape\.bindLink\(pp, \{/.test(sd) && /set: \(id, v\) => drawEdit\(\(d\) => \{ const n = NexaShape\.setLink\(d, v\)/.test(sd),
      /NexaShape\.linkClick\(\$\("#gridIn"\), \{/.test(sj), /function openDrawLink\(v\) \{ const t = NexaShape\.linkSafe\(v\); if \(t\) followHref\(t\)/.test(sj), (sj.match(/data-link="\$\{esc\((lk|ilk)\)\}"/g) || []).length,
      /NexaShape\.linkCommand\(\{ n: lkIds\.length === 1 && NexaShape\.canLink\(drawOf\(lkIds\[0\]\)\) && !drawLocked\(lkIds\[0\]\)/.test(sj), /openDrawLink, drawLinkWhy, assetUrl/.test(sj)],
    [2, true, true, true, true, 2, true, true]);
  const en = read("i18n/en.js");
  eq("i18n - 0.26.61 새 글이 영어 사전에", [S.LINK_TIP, S.LINK_BAD, "시트 연결(표 · 차트 값) - 링크가 아닙니다", "https://… · mailto:… · #대상", "링크 열기 - Ctrl+클릭과 같다", "링크가 없습니다", "개체 링크…", lc0.why,
    "https://… · #책갈피 · #제목 문단 id", "https://… · #탭!A1 · #A1"].filter((k) => !en.includes(JSON.stringify(k))), []);
}
// ---- 15. 0.26.61 보완 - 없는 #대상 거절을 세 편집기 같은 길로(공용 linkWhy · bindLink 의 check · 슬라이드 slideLinkWhy · 페이지 refTarget · 시트 drawLinkWhy)
{
  const ck = (v) => (v === "#none" ? "그런 것이 없습니다: " + v : "");
  eq("linkWhy - 빈 값 '' · 못 쓰는 꼴 LINK_BAD · check 는 거른 값으로(앞뒤 공백 뗀 뒤) · check 없으면 ''",
    [S.linkWhy("", ck), S.linkWhy("javascript:x", ck), S.linkWhy(" #none ", ck), S.linkWhy("#ok", ck), S.linkWhy("#none"), S.linkWhy(null, ck)], ["", S.LINK_BAD, "그런 것이 없습니다: #none", "", "", ""]);
  // 저장을 화면이 하는 길(set 없음 - 슬라이드 data-k): 막을 때만 먼저 받고 칸을 처음 값으로 · 받을 값은 화면 처리기로 그대로
  const L = {}, host = { contains: () => true, addEventListener: (t, f) => { L[t] = f; } }, says = [];
  S.bindLink(host, { check: ck, toast: (m) => says.push(m) });
  const go = (value) => { const i = { value, defaultValue: "#3", dataset: { nxLink: "1" } }; let st = 0; L.change({ target: i, stopPropagation: () => { st++; } }); return [i.value, st]; };
  eq("bindLink(set 없음) - 없는 대상 · 못 쓰는 꼴은 막고(stopPropagation) 알림 + 칸 되돌림 · 맞는 값 · 빈 값은 화면 처리기로(막지 않음)",
    [go("#none"), go("javascript:x"), go("#ok"), go(""), says], [["#3", 1], ["#3", 1], ["#ok", 0], ["", 0], ["그런 것이 없습니다: #none", S.LINK_BAD]]);
  // 슬라이드 - followLink 가 이해하는 표기(#번호 · #슬라이드 id) 그대로 해석
  const st = read("studio.js"), line = (re) => { const m = st.match(re); return m ? m[0] : ""; };
  const fn = new Function("S", `${line(/const slideLinkN = [^\n]*/)}\n${line(/const slideLinkWhy = [^\n]*/)}\nreturn slideLinkWhy;`)({ deck: { slides: [{ id: "s01" }, { id: "s07" }, { id: "s09" }] } });
  eq("슬라이드 slideLinkWhy - #1~#3 · #s07 받음 · #0 · #4 · #99 · #없는id 거절(같은 문구 꼴) · 주소는 검사하지 않음",
    ["#1", "#3", "#s07", "#0", "#4", "#99", "#zz", "https://a.b"].map((v) => fn(v)), ["", "", "", "그런 슬라이드가 없습니다: #0", "그런 슬라이드가 없습니다: #4", "그런 슬라이드가 없습니다: #99", "그런 슬라이드가 없습니다: #zz", ""]);
  const sj = read("sheet.js"), sd = read("sheetside.js"), pg = read("page.js"), en = read("i18n/en.js");
  eq("세 편집기 배선 - 슬라이드 bindLink check: slideLinkWhy · 서식 줄 메뉴 linkWhy(v, slideLinkWhy) · 시트 drawLinkWhy(hrefCell - 따라가기와 같은 해석) · 페이지 refTarget check · i18n 문구",
    [/NexaShape\.bindLink\(P, \{ open: \(v\) => followEdit\(v\), toast, check: slideLinkWhy \}\)/.test(st), /const why = NexaShape\.linkWhy\(v, slideLinkWhy\); if \(why\) \{ toast\(why, 4000\); return; \}/.test(st),
      /const drawLinkWhy = \(v\) => \(v\[0\] === "#" && !hrefCell\(v\.slice\(1\)\) \? `그런 탭 · 칸이 없습니다: \$\{v\}` : ""\)/.test(sj), /const at = hrefCell\(u\.slice\(1\)\);/.test(sj), /check: \(v\) => X\(\)\.drawLinkWhy\(v\)/.test(sd),
      /check: \(v\) => \(v\[0\] === "#" && !P\.refTarget\(S\.deck, v\.slice\(1\)\) \? "그런 책갈피 · 제목이 없습니다: " \+ v : ""\)/.test(pg), en.includes("^그런 슬라이드가 없습니다: (.+)$") && en.includes("^그런 탭 · 칸이 없습니다: (.+)$")],
    [true, true, true, true, true, true, true]);
}
// ---- 16. 0.26.62 선 모양 · 화살촉(공용 dashRow · arrowRow · setArrow · 슬라이드와 같은 필드 arrowStart · arrowEnd {type, size} · 기능 찾기 lineDash · arrowHeads)
{
  const P = (() => { require(path.join(dir, "page-render.js")); return globalThis.NexaPage; })();
  const rect = { shape: "rect", w: 20, h: 10 }, line = { shape: "line", w: 20, h: 0 }, arrow = { shape: "arrow", w: 20, h: 0 };
  const btns = (h, ns) => [...h.matchAll(new RegExp(`data-ns="${ns.replace(".", "\\.")}" data-v="([^"]+)"`, "g"))].map((m) => m[1]);
  const onOf = (h, ns) => [...h.matchAll(new RegExp(`data-ns="${ns.replace(".", "\\.")}" data-v="([^"]+)" class="on"|class="[^"]*\\bon" data-ns="${ns.replace(".", "\\.")}" data-v="([^"]+)"`, "g"))].map((m) => m[1] || m[2]);
  const dr = S.dashRow(rect), dl = S.dashRow(line);
  eq("dashRow - 닫힌 도형 = 없음 + 8가지(슬라이드 LINE_DASH_KO 와 같은 차례) · 선 = 8가지(없음 없음) · 지금 실선 켜짐 · 그림 단추(svg) · 풍선말 = 이름",
    [btns(dr, "dash"), btns(dl, "dash"), onOf(dr, "dash"), (dr.match(/<svg class="nx-dash-i"/g) || []).length, has(dr, 'title="긴 파선-점선"'), has(dr, '<div class="nx-dash" role="group" aria-label="선 모양">'), has(S.dashRow(rect, { label: "선" }), "<label>선</label>")],
    [["none", "solid", "dash", "dot", "sysDash", "dashDot", "lgDash", "lgDashDot", "lgDashDotDot"], ["solid", "dash", "dot", "sysDash", "dashDot", "lgDash", "lgDashDot", "lgDashDotDot"], ["solid"], 9, true, true, true]);
  eq("dashRow - 켜짐: 선 없음(null) = none · lgDash · sysDot = 점선(같은 무늬) · 섞임 = 켜짐 없음 · disabled",
    [onOf(S.dashRow({ ...rect, line: null }), "dash"), onOf(S.dashRow({ ...rect, line: { dash: "lgDash" } }), "dash"), onOf(S.dashRow({ ...line, line: { dash: "sysDot" } }), "dash"), onOf(S.dashRow(rect, { mixed: true }), "dash"), (S.dashRow(rect, { disabled: true }).match(/ disabled>/g) || []).length],
    [["none"], ["lgDash"], ["dot"], [], 9]);
  eq("dashIcon - 무늬 = 굵기 2 × DASH_PAT(슬라이드 render.js LINE_DASHES 와 같다) · 실선은 무늬 없음",
    [/stroke-dasharray="16 6 2 6"/.test(S.dashIcon("lgDashDot")), /stroke-dasharray="8 6"/.test(S.dashIcon("dash")), /dasharray/.test(S.dashIcon("solid")), J(Object.keys(S.DASH_PAT))],
    [true, true, false, J(["solid", "dash", "dot", "sysDash", "sysDot", "dashDot", "lgDash", "lgDashDot", "lgDashDotDot"])]);
  const rj = read("render.js"), cm = read("common.py"), lit = (src, re) => { const m = src.match(re); return m ? J(new Function("return " + m[1])()) : "없음"; };
  eq("같은 이름 · 무늬 · 종류 · 크기 - render.js LINE_DASHES · ARROW_TYPES · ARROW_SIZES · common.py 원문과 같다",
    [lit(rj, /const LINE_DASHES = (\{[^;]*\});/), lit(rj, /const ARROW_TYPES = (\[[^\]]*\])/), lit(rj, /ARROW_SIZES = (\{[^}]*\})/), lit(cm, /\nARROW_TYPES = (\[[^\]]*\])/), lit(cm, /\nLINE_DASHES = (\{[^}]*\})/)],
    [J(S.DASH_PAT), J(S.ARROW_TYPES), J(S.ARROW_SIZES), J(S.ARROW_TYPES), J(S.DASH_PAT)]);
  eq("apply dash - 9가지 이름을 그대로 · solid = 키 삭제 · 모르는 값 그대로 · 선은 '없음' 거절",
    [J(S.apply(rect, "dash", "lgDashDotDot").line), J(S.apply({ ...rect, line: { dash: "dash", w: 2 } }, "dash", "solid").line), S.apply(rect, "dash", "zigzag") === rect, S.apply(line, "dash", "none") === line, J(S.apply(line, "dash", "sysDash").line)],
    [J({ dash: "lgDashDotDot" }), J({ w: 2 }), true, true, J({ dash: "sysDash" })]);
  // 화살촉 칸
  const ar = S.arrowRow(arrow);
  eq("arrowRow - 선 · 화살표만(닫힌 도형 · 그림 '') · 끝마다 종류 6 + 크기 3 · 기본 화살표 = 시작 없음 · 끝 삼각 크게(옛 head) · 시작 크기 단추 끔",
    [S.arrowRow(rect), S.arrowRow({ w: 1, h: 1 }), btns(ar, "arrowStart.type"), btns(ar, "arrowEnd.size"), onOf(ar, "arrowStart.type"), onOf(ar, "arrowEnd.type"), onOf(ar, "arrowEnd.size"), onOf(ar, "arrowStart.size"),
      (ar.match(/data-ns="arrowStart\.size"[^>]* disabled>/g) || []).length, (ar.match(/data-ns="arrowEnd\.size"[^>]* disabled>/g) || []).length, has(ar, 'title="끝 화살촉 · 스텔스"'), has(ar, 'title="시작 화살촉 · 크기 · 작게"'), has(ar, "<label>화살촉</label>")],
    ["", "", ["none", "triangle", "arrow", "stealth", "diamond", "oval"], ["sm", "med", "lg"], ["none"], ["triangle"], ["lg"], [], 3, 0, true, true, true]);
  eq("arrowRow - 선(기본 머리 없음) · 따로 고른 끝(arrowStart stealth sm) · 잠긴 칸 disabled",
    [onOf(S.arrowRow(line), "arrowEnd.type"), onOf(S.arrowRow({ ...line, arrowStart: { type: "stealth", size: "sm" } }), "arrowStart.type"), onOf(S.arrowRow({ ...line, arrowStart: { type: "stealth", size: "sm" } }), "arrowStart.size"), (S.arrowRow(line, { disabled: true }).match(/ disabled>/g) || []).length],
    [["none"], ["stealth"], ["sm"], 18]);
  eq("rows - 선 · 화살표는 '선' 줄이 nx-dash + 화살촉 칸 · 닫힌 도형은 화살촉 없음 · no/only arrow · data-ns 그대로(옛 선택자 [data-ns=dash][data-v=solid])",
    [has(S.rows(line, {}), 'class="nx-arrow"'), has(S.rows(rect, {}), 'class="nx-arrow"'), has(S.rows(arrow, { no: ["arrow"] }), "nx-arrow"), S.rows(arrow, { only: ["arrow"] }) === S.arrowRow(arrow), has(S.rows(rect, {}), 'data-ns="dash" data-v="solid" class="on"'), has(S.rows(rect, {}), "<label>선</label><div class=\"nx-dash\"")],
    [true, false, false, true, true, true]);
  // setArrow(apply "arrowStart.type" 등) - 슬라이드 setProp 와 같은 규칙 + 옛 꼴이면 키 삭제
  const A = (o, k, v) => S.apply(o, k, v);
  eq("setArrow - 화살표 끝 stealth → arrowEnd {stealth, lg}(지금 크기 그대로) · head 키 없음 · 다시 삼각형 → 키 삭제(전과 같은 저장 꼴)",
    [J(A(arrow, "arrowEnd.type", "stealth")), J(A(A(arrow, "arrowEnd.type", "stealth"), "arrowEnd.type", "triangle"))], [J({ ...arrow, arrowEnd: { type: "stealth", size: "lg" } }), J(arrow)]);
  eq("setArrow - 화살표 시작 삼각형 → arrowStart {triangle, med} + head both · 크기 lg 로 → 옛 꼴(head both)이라 키 삭제 · 끝 없음 → head none(키 없음)",
    [J(A(arrow, "arrowStart.type", "triangle")), J(A(A(arrow, "arrowStart.type", "triangle"), "arrowStart.size", "lg")), J(A(arrow, "arrowEnd.type", "none"))],
    [J({ ...arrow, arrowStart: { type: "triangle", size: "med" }, head: "both" }), J({ ...arrow, head: "both" }), J({ ...arrow, head: "none" })]);
  eq("setArrow - 페이지 · 시트 선(head 없음)은 head 를 적지 않는다 · 끝 oval → {oval, med} · 없음 → 키 삭제 · 크기만(없음 끝) 그대로 · 닫힌 도형 · 모르는 값 · 같은 값 그대로",
    [J(A(line, "arrowEnd.type", "oval")), J(A(A(line, "arrowEnd.type", "oval"), "arrowEnd.type", "none")), A(line, "arrowEnd.size", "sm") === line, A(rect, "arrowEnd.type", "oval") === rect, A(line, "arrowEnd.type", "zz") === line, A(line, "arrowEnd.size", "xl") === line, A(arrow, "arrowEnd.size", "lg") === arrow],
    [J({ ...line, arrowEnd: { type: "oval", size: "med" } }), J(line), true, true, true, true, true]);
  const sl = { shape: "line", w: 10, h: 0, head: "end" };
  eq("setArrow - 슬라이드 선(head 가 있는 선 - toShape)은 head 도 맞춘다(선 기본 none 이라 지우지 않는다)",
    [J(A(sl, "arrowEnd.size", "sm")), J(A(sl, "arrowEnd.type", "none")), J(A(sl, "arrowStart.type", "diamond"))],
    [J({ ...sl, arrowEnd: { type: "triangle", size: "sm" } }), J({ ...sl, head: "none" }), J({ ...sl, arrowStart: { type: "diamond", size: "med" }, head: "both" })]);
  eq("head - 새 방향과 어긋나는 따로 고른 끝은 지운다(슬라이드 setHead 와 같다) · 맞는 끝은 남긴다 · end(기본) = 키 삭제",
    [J(A({ ...arrow, arrowEnd: { type: "oval", size: "sm" } }, "head", "start")), J(A({ ...arrow, arrowEnd: { type: "oval", size: "sm" } }, "head", "both")), J(A({ ...arrow, head: "both", arrowStart: { type: "oval", size: "sm" } }, "head", "end")), A(arrow, "head", "end") === arrow],
    [J({ ...arrow, head: "start" }), J({ ...arrow, arrowEnd: { type: "oval", size: "sm" }, head: "both" }), J(arrow), true]);
  eq("arrowOf · swapEnds · endsOf - 옛 head · 모르는 종류 = 없음 · 크기 없으면 med · 끝 바꾸기 · 복사 꼴(swap)",
    [J(S.arrowOf(arrow, "end")), S.arrowOf(arrow, "start"), S.arrowOf(line, "end"), J(S.arrowOf({ ...line, arrowEnd: { type: "arrow" } }, "end")), S.arrowOf({ ...line, arrowEnd: { type: "zz" } }, "end"),
      J(S.swapEnds({ ...line, arrowStart: { type: "oval", size: "sm" } })), S.swapEnds(line) === line, J(S.endsOf({ arrowStart: { type: "oval" }, arrowEnd: 3 })), J(S.endsOf({ arrowStart: { type: "oval" } }, true))],
    [J({ type: "triangle", size: "lg" }), null, null, J({ type: "arrow", size: "med" }), null, J({ ...line, arrowEnd: { type: "oval", size: "sm" } }), true, J({ arrowStart: { type: "oval" } }), J({ arrowEnd: { type: "oval" } })]);
  // 화면 그림(페이지 · 시트 공용 objectSvg)
  const old = P.objectSvg({ ...arrow, w: 30, h: 10, head: "both" }), nu = P.objectSvg({ ...arrow, w: 30, h: 10, arrowStart: { type: "stealth", size: "sm" }, arrowEnd: { type: "oval", size: "lg" }, head: "both" });
  eq("objectSvg - 화살촉을 고른 선 = 종류별 꼴(stealth 다각형 · oval 타원) · 선은 촉 안쪽까지 · 없는 선 = 전과 같은 삼각 머리 둘 · 새 선 모양 무늬",
    [(old.match(/<polygon /g) || []).length, (nu.match(/<polygon /g) || []).length, (nu.match(/<ellipse /g) || []).length, /<line x1="0" y1="0"/.test(nu), /stroke-linecap="butt"/.test(nu),
      /stroke-dasharray="2.82 1.06 0.35 1.06"/.test(P.objectSvg({ ...rect, line: { dash: "lgDashDot" } })), /stroke-dasharray="1.41 1.06"/.test(P.objectSvg({ ...rect, line: { dash: "dash" } })), /stroke-dasharray="0.35 0.71"/.test(P.objectSvg({ ...rect, line: { dash: "dot" } }))],
    [2, 1, 1, false, true, true, true, true]);
  // 기능 찾기 · 배선 · 사전
  const lc = S.lineCommands({ nDash: 2, nArrow: 0, run: (w) => (lc.ran = w) });
  lc[0].run();
  eq("lineCommands - id lineDash · arrowHeads · 이름 · 못 쓰면 disabled + why · run(which)",
    [lc.map((c) => c.id), lc.map((c) => c.label), lc.map((c) => c.disabled), !!lc[1].why, lc.ran], [["lineDash", "arrowHeads"], ["선 모양…", "화살촉…"], [false, true], true, "dash"]);
  const st = read("studio.js"), pg = read("page.js"), sj = read("sheet.js"), css = read("nexa-shell.css"), en = read("i18n/en.js");
  eq("세 편집기 배선 - lineCommands · lineFocus · 선 끝 바꾸기 swapEnds(페이지 · 시트) · 시트 shapeHtml 이 화살촉을 넘김 · 슬라이드 선 칸 = 공용 arrow(옛 고르기 칸 없음) · 슬라이드 어댑터 head · arrowStart · arrowEnd · 복사 꼴 endsOf · CSS",
    [[st, pg, sj].every((s) => /\.\.\.NexaShape\.lineCommands\(\{ nDash: /.test(s) && /NexaShape\.lineFocus\(\$\("#(tab|sp)-props"\), w\)/.test(s)), /return r\.swap \? NexaShape\.swapEnds\(n\) : n;/.test(pg) && /return r\.swap \? NexaShape\.swapEnds\(n\) : n;/.test(sj),
      /if \(lined\) for \(const k of \["arrowStart", "arrowEnd"\]\) if \(d\[k\] && typeof d\[k\] === "object"\) o\[k\] = d\[k\];/.test(sj), /NexaShape\.rows\(toShape\(el\), \{ only: \["arrow"\] \}\)/.test(st) && !/data-k="\$\{key\}\.type"/.test(st) && !/<select data-k="dash">/.test(st),
      /for \(const k of \["head", "arrowStart", "arrowEnd"\]\) if \(!same\(o\[k\], y\[k\]\)\)/.test(st), [st, pg, sj].every((s) => s.includes("NexaShape.endsOf(")), css.includes(".nx-dash > button.on, .nx-ord-b.nx-arw-b.on")],
    [true, true, true, true, true, true, true]);
  eq("i18n - 0.26.62 새 글이 영어 사전에(단추 풍선말은 ' · ' 조각 - 시작 화살촉 · 끝 화살촉 · 크기 · 종류 이름 · 선 모양 이름)",
    ["화살촉", "선 모양…", "화살촉…", lc[0].why || "선이나 도형(잠기지 않은 것)을 고른 뒤 쓸 수 있습니다", lc[1].why, "시작 화살촉", "끝 화살촉", "크기", "선 모양", ...S.DASH_LIST.map((x) => x[1]), ...S.ARROW_LIST.map((x) => x[1]), ...S.ARROW_SIZE_LIST.map((x) => x[1])].filter((k) => !en.includes(JSON.stringify(k) + ":")), []);
  // 슬라이드 어댑터(toShape · fromShape) - 공용 화살촉 칸이 슬라이드 선 요소를 고친다(필드 이름 · 값 그대로)
  const vm = require("vm"), grab = (src, name) => { const i = src.indexOf(`function ${name}(`); if (i < 0) return ""; let d = 0; const j = src.indexOf("{", i); for (let k = j; k < src.length; k++) { if (src[k] === "{") d++; else if (src[k] === "}") { d--; if (!d) return src.slice(i, k + 1); } } return ""; };
  const ctx = { console }; ctx.window = ctx; vm.createContext(ctx);
  vm.runInContext(read("nexa-shape.js"), ctx);
  vm.runInContext(`const Render = { lineBox: (e) => e }; const isLine = (e) => e && (e.type === "line" || e.type === "arrow"); function boxOf(el) { return isLine(el) ? Render.lineBox(el) : el; }
    const hasFill = (x) => ["rect", "ellipse", "pill", "text", "plan", "shape"].includes(x.type); const hasStroke = (x) => ["rect", "ellipse", "pill", "text", "shape"].includes(x.type);
    const ROTATABLE = (x) => !isLine(x); const hasShadow = (x) => hasFill(x) || x.type === "image"; const NexaShape = window.NexaShape;
    ${grab(st, "toShape")}
    ${grab(st, "fromShape")}
    ${grab(st, "imgBorderable")}
    window.T = { toShape, fromShape };`, ctx);
  const T = ctx.T, SS = ctx.NexaShape, step = (x, k, v) => T.fromShape(JSON.parse(J(x)), SS.apply(T.toShape(x), k, v));
  const sa = { type: "arrow", x1: 0, y1: 0, x2: 100, y2: 0, width: 2 }, sline = { type: "line", x1: 0, y1: 0, x2: 100, y2: 0, head: "end" };
  eq("슬라이드 어댑터 - 화살표 끝 stealth → arrowEnd {stealth, lg} · 시작 oval sm → head both · 되돌리면 전과 같은 요소 · 선 모양 lgDash → dash · 도형 테두리 → strokeDash",
    [J(step(sa, "arrowEnd.type", "stealth")), J(step(step(sa, "arrowStart.type", "oval"), "arrowStart.size", "sm")), J(step(step(sa, "arrowEnd.type", "stealth"), "arrowEnd.type", "triangle")),
      J(step(sline, "arrowEnd.type", "none")), J(step(sa, "dash", "lgDash")), J(step({ type: "rect", x: 0, y: 0, w: 10, h: 10, stroke: "#ff0000" }, "dash", "dashDot"))],
    [J({ ...sa, arrowEnd: { type: "stealth", size: "lg" } }), J({ ...sa, head: "both", arrowStart: { type: "oval", size: "sm" } }), J(sa), J({ ...sline, head: "none" }), J({ ...sa, dash: "lgDash" }), J({ type: "rect", x: 0, y: 0, w: 10, h: 10, stroke: "#ff0000", strokeDash: "dashDot" })]);
}
// ---- 17. 0.26.62 보완 - 슬라이드 선의 화살촉: 공용 칸(head 없이 끝 값만 적을 수 있다)과 옛 고르기 칸(head 를 늘 적었다)의 그림이 render.js 에서 같다 · sysDot 보존
{
  const R = require(path.join(dir, "render.js")), st = read("studio.js"), vm = require("vm");
  const grab = (src, name) => { const i = src.indexOf(`function ${name}(`); if (i < 0) return ""; let d = 0; const j = src.indexOf("{", i); for (let k = j; k < src.length; k++) { if (src[k] === "{") d++; else if (src[k] === "}") { d--; if (!d) return src.slice(i, k + 1); } } return ""; };
  const ctx = { console }; ctx.window = ctx; vm.createContext(ctx);
  vm.runInContext(read("nexa-shape.js"), ctx);
  vm.runInContext(`const Render = { lineBox: (e) => e }; const isLine = (e) => e && (e.type === "line" || e.type === "arrow"); function boxOf(el) { return el; }
    const hasFill = (x) => ["rect", "ellipse", "pill", "text", "plan", "shape"].includes(x.type); const hasStroke = (x) => ["rect", "ellipse", "pill", "text", "shape"].includes(x.type);
    const ROTATABLE = (x) => !isLine(x); const hasShadow = (x) => hasFill(x); const NexaShape = window.NexaShape;
    ${grab(st, "toShape")} ${grab(st, "fromShape")} ${grab(st, "imgBorderable")} window.T = { toShape, fromShape };`, ctx);
  const T = ctx.T, SS = ctx.NexaShape, step = (x, k, v) => T.fromShape(JSON.parse(J(x)), SS.apply(T.toShape(x), k, v));
  const oldSet = (el, k, v) => { const [key, part] = k.split("."), end = key === "arrowStart" ? "start" : "end", cur = R.arrowOf(el, end) || { type: "none", size: "med" }; const e = JSON.parse(J(el)); e[key] = { ...cur, [part]: v };
    const hs = !!R.arrowOf(e, "start"), he = !!R.arrowOf(e, "end"); e.head = hs && he ? "both" : hs ? "start" : he ? "end" : "none"; return e; };  // 0.26.61 까지의 setProp(옛 고르기 칸)
  const bases = [{ id: "a", type: "line", x1: 10, y1: 10, x2: 200, y2: 80, width: 2 }, { id: "b", type: "arrow", x1: 10, y1: 10, x2: 200, y2: 80, width: 3 }, { id: "c", type: "line", x1: 0, y1: 0, x2: 100, y2: 0, head: "end" }, { id: "d", type: "arrow", x1: 0, y1: 0, x2: 100, y2: 50, head: "none", route: "elbow" }];
  const seqs = [[["arrowStart.type", "stealth"]], [["arrowEnd.type", "oval"]], [["arrowStart.type", "diamond"], ["arrowEnd.size", "sm"]], [["arrowEnd.type", "none"]], [["arrowStart.type", "arrow"], ["arrowStart.size", "lg"], ["arrowEnd.type", "stealth"]]];
  const res = [];
  for (const b of bases) for (const sq of seqs) { let nw = b, od = b; for (const [k, v] of sq) { nw = step(nw, k, v); od = oldSet(od, k, v); } res.push([nw, od]); }
  const marks = (h) => (h.match(/<(polygon|ellipse|polyline) /g) || []).length;
  const headless = res.filter(([nw]) => (nw.arrowStart || nw.arrowEnd) && !("head" in nw));
  eq("슬라이드 화살촉 20사례 - 끝 값(render.js arrowOf)이 옛 고르기 칸과 같다 · head 없이 끝 값만 있는 선 포함(" + headless.length + "개)",
    [res.every(([nw, od]) => ["start", "end"].every((e) => J(R.arrowOf(nw, e)) === J(R.arrowOf(od, e)))), headless.length > 0], [true, true]);
  eq("슬라이드 화살촉 - 화살촉이 남은 선은 renderElement 글이 옛 꼴과 바이트까지 같다 · 둘 다 없음으로 돌아간 선은 둘 다 촉 없음(새 쪽은 화살촉 키가 없어 손대지 않은 선과 같은 글)",
    [res.filter(([nw]) => nw.arrowStart || nw.arrowEnd).every(([nw, od]) => R.renderElement(nw, {}) === R.renderElement(od, {})),
      res.filter(([nw]) => !nw.arrowStart && !nw.arrowEnd && !R.arrowOf(nw, "start") && !R.arrowOf(nw, "end")).every(([nw, od]) => marks(R.renderElement(nw, {})) === 0 && marks(R.renderElement(od, {})) === 0 && R.renderElement(nw, {}) === R.renderElement({ ...nw, head: nw.head }, {}))],
    [true, true]);
  // sysDot(점선 단추가 켜짐 · 저장값 보존) - 다른 칸을 고쳐도 dash 가 dot 으로 바뀌지 않는다
  const pl = { shape: "line", w: 20, h: 0, line: { dash: "sysDot", w: 1 } }, pr = { shape: "rect", w: 20, h: 10, line: { dash: "sysDot" } };
  const sdl = { type: "line", x1: 0, y1: 0, x2: 100, y2: 0, dash: "sysDot" }, sdr = { type: "rect", x: 0, y: 0, w: 10, h: 10, stroke: "#ff0000", strokeDash: "sysDot" };
  eq("sysDot 보존 - 굵기 · 선 색 · 투명도 · 화살촉 · 그림자를 고쳐도 sysDot 그대로(페이지 · 시트 모형 · 슬라이드 선 dash · 도형 strokeDash) · 점선 단추가 켜짐",
    [S.apply(pl, "lw", 3).line.dash, S.apply(pl, "lc", "#ff0000").line.dash, S.apply(pl, "lalpha", 40).line.dash, S.apply(pl, "arrowEnd.type", "oval").line.dash, S.apply(pr, "shadow", "1").line.dash, S.apply(pr, "lw", 2).line.dash,
      step(sdl, "lw", 3).dash, step(sdl, "arrowEnd.type", "stealth").dash, step(sdl, "lc", "#00ff00").dash, step(sdr, "lw", 2).strokeDash, step(sdr, "lc", "#00ff00").strokeDash,
      /data-ns="dash" data-v="dot" class="on"/.test(S.rows(pl, {}))],
    ["sysDot", "sysDot", "sysDot", "sysDot", "sysDot", "sysDot", "sysDot", "sysDot", "sysDot", "sysDot", "sysDot", true]);
  eq("시트 끝점 끌기 commit - lineAfter 결과의 flip · head · arrowStart · arrowEnd 를 저장(한 mutate = 실행 취소 한 단계) · 페이지는 lineAfter 결과 그대로",
    [/const n = lineAfter\(d, r\); for \(const k2 of \["flip", "head", "arrowStart", "arrowEnd"\]\) \{ if \(k2 in n\) d\[k2\] = n\[k2\]; else delete d\[k2\]; \}/.test(read("sheet.js"))], [true]);
}
// ---- 18. 0.26.61 보완 - 링크 풍선말 영어(공용 linkTip → i18n.js 패턴 차례: whole 먼저 · 그다음 파일 차례) - 슬라이드 전용이 일반 패턴에 가리지 않는다
{
  const vm = require("vm"), w = { addEventListener() {}, location: { search: "?lang=en" }, navigator: { language: "ko" }, localStorage: { getItem: () => null, setItem() {} },
    document: { body: null, addEventListener() {}, documentElement: {} }, confirm() {}, prompt() {}, alert() {}, MutationObserver: class { observe() {} }, CustomEvent: class {}, WeakMap, URLSearchParams };  // i18n_check 와 같은 가짜 창(?lang=en)
  w.window = w; vm.createContext(w);
  for (const f of fs.readdirSync(path.join(dir, "i18n")).filter((x) => x.endsWith(".js")).sort()) vm.runInContext(read("i18n/" + f), w);
  vm.runInContext(read("i18n.js"), w);
  const T = (x) => (w.I18N ? w.I18N.t(x) : x);
  eq("linkTip 영어 - 슬라이드 #3 · 페이지 #책갈피 · 시트 #탭!A1 · 주소 열기",
    [T("Ctrl+클릭 = 슬라이드 #3 로 이동"), T(S.linkTip("#intro")), T(S.linkTip("#Sheet2!A1")), T(S.linkTip("https://a.b"))],
    ["Ctrl+click = go to slide #3", "Ctrl+click = go to #intro", "Ctrl+click = go to #Sheet2!A1", "Ctrl+click = open https://a.b"]);
}
// ---- 19. 0.26.63 그림 톤 · 효과(공용 toneRow · effectRow · 슬라이드와 같은 필드 tone · effect · effectLevel · effectColor · frameColor · frameWidth · 기능 찾기 picTone · objEffect)
{
  const P = (() => { require(path.join(dir, "page-render.js")); return globalThis.NexaPage; })();
  const img = { w: 10, h: 10 }, rect = { shape: "rect", w: 20, h: 10 }, line = { shape: "line", w: 20, h: 0 };
  const vs = (h, ns) => [...h.matchAll(new RegExp(`data-ns="${ns}" data-v="([^"]*)"`, "g"))].map((m) => m[1]);
  eq("apply tone - 그림만 · 넷 · '' = 키 삭제 · 모르는 값 · 도형은 그대로",
    [S.apply(img, "tone", "sepia").tone, "tone" in S.apply({ ...img, tone: "gray" }, "tone", ""), S.apply(img, "tone", "neon") === img, S.apply(rect, "tone", "gray") === rect], ["sepia", false, true, true]);
  eq("apply effect - 그림 여섯(frame · glow 새로) · 도형 glow · softEdge 만 · 선 거절 · '' = 효과 필드 모두 삭제 · 빛이 아니면 빛 색 · 액자가 아니면 액자 색 · 두께 삭제",
    [S.apply(img, "effect", "frame").effect, S.apply(img, "effect", "glow").effect, S.apply(rect, "effect", "glow").effect, S.apply(rect, "effect", "round") === rect, S.apply(line, "effect", "glow") === line,
      Object.keys(S.apply({ ...img, effect: "glow", effectLevel: 3, effectColor: "#00ff00" }, "effect", "")).sort(), S.apply({ ...img, effect: "glow", effectColor: "#00ff00", effectLevel: 3 }, "effect", "frame"),
      S.apply({ ...img, effect: "frame", frameColor: "#000000", frameWidth: 6, effectLevel: 1 }, "effect", "circle")],
    ["frame", "glow", "glow", true, true, ["h", "w"], { w: 10, h: 10, effect: "frame", effectLevel: 3 }, { w: 10, h: 10, effect: "circle" }]);
  eq("apply effectLevel · effectColor · frameColor · frameWidth(pt → px · lwPx) - 맞는 효과일 때만 · '' = 키 삭제",
    [S.apply({ ...rect, effect: "softEdge" }, "effectLevel", "3").effectLevel, S.apply({ ...img, effect: "circle" }, "effectLevel", "3").effectLevel, S.apply({ ...rect, effect: "glow" }, "effectColor", "#11223380").effectColor,
      S.apply({ ...img, effect: "frame" }, "effectColor", "#112233").effectColor, S.apply({ ...img, effect: "frame" }, "frameColor", "#ABCDEF").frameColor, S.apply({ ...img, effect: "frame" }, "frameWidth", "4.5").frameWidth,
      S.apply({ ...img, effect: "frame", frameWidth: 6 }, "frameWidth", "4.5").frameWidth, "frameWidth" in S.apply({ ...img, effect: "frame", frameWidth: 6 }, "frameWidth", ""), S.apply({ ...img, effect: "glow" }, "frameWidth", "3").frameWidth],
    [3, undefined, "#112233", undefined, "#ABCDEF", 6, 6, false, undefined]);
  const ri = S.rows({ ...img, effect: "glow", tone: "dim" }, { kind: "image" }), rf = S.rows({ ...img, effect: "frame", frameWidth: 6 }, { kind: "image", only: ["effect"] }), rs = S.rows({ ...rect, effect: "softEdge" }, {});
  eq("그림 칸 - 효과 단추 여섯(그림 · 풍선말) · 지금 켜짐 · 세기 · 빛 색(data-ns-more=effectColor) · 톤 단추 다섯(원본 · 흑백 · 흐리게 · 어둡게 · 세피아 · dim 켜짐)",
    [vs(ri, "effect"), /data-ns="effect" data-v="glow" class="on" title="빛\(글로우\)"/.test(ri), (ri.match(/<svg class="nx-fx-i"/g) || []).length, has(ri, '<label>효과 세기</label>'), has(ri, 'data-ns-more="effectColor"'),
      vs(ri, "tone"), /data-ns="tone" data-v="dim" class="on" title="어둡게"/.test(ri), (ri.match(/<svg class="nx-tone-i"/g) || []).length, has(ri, '<div class="nx-tone" role="group" aria-label="그림 톤">')],
    [["", "round", "circle", "softEdge", "frame", "glow"], true, 6, true, true, ["", "gray", "blur", "dim", "sepia"], true, 5, true]);
  eq("그림 칸 - 액자 = 액자 색 · 액자 굵기(pt · 6px = 4.5) · 톤은 only 에 없으면 안 나온다 · 도형 칸 = 효과 셋(그림자 뒤) + 세기 · 선 = 효과 없음 · no effect",
    [has(rf, 'data-ns-more="frameColor"'), has(rf, 'data-ns="frameWidth" step="0.25" min="0.75" max="30" value="4.5"'), has(rf, "nx-tone"), vs(rs, "effect"), rs.indexOf("그림자") < rs.indexOf("nx-fx"), has(rs, '<label>효과 세기</label>'),
      has(S.rows(line, {}), "nx-fx"), has(S.rows(rect, { no: ["effect"] }), "nx-fx")],
    [true, true, false, ["", "glow", "softEdge"], true, true, false, false]);
  const kImg = S.effectRow({ type: "image", effect: "softEdge", effectLevel: 3 }, { kind: "image", attr: "k" }), kShp = S.effectRow({ type: "rect", effect: "glow" }, { kind: "shape", attr: "k" }), kTone = S.toneRow({ tone: "gray" }, { attr: "k" });
  eq("슬라이드 꼴(attr k) - .seg[data-k=effect] button[data-v] · 세기 줄 <label>효과 세기</label><span class=\"seg\" data-k=\"effectLevel\"> 약 · 중 · 강 · .seg[data-k=tone] button[data-v=gray] · data-ns 없음 · 색 칸은 슬라이드 몫",
    [/<span class="seg nx-fx" data-k="effect"[^>]*>(<button type="button" data-v="[^"]*"[^>]*>.*?<\/button>){6}<\/span>/.test(kImg), has(kImg, '<label>효과 세기</label><span class="seg" data-k="effectLevel"><button data-v="1" class="" title="효과 세기 · 약" aria-pressed="false">약</button><button data-v="2" class="" title="효과 세기 · 중" aria-pressed="false">중</button><button data-v="3" class="on" title="효과 세기 · 강" aria-pressed="true">강</button></span>'),
      /<span class="seg nx-fx" data-k="effect"[^>]*>(<button[^>]*>.*?<\/button>){3}<\/span>/.test(kShp), /data-v="glow" class="on"/.test(kShp), /<span class="seg nx-tone" data-k="tone"[^>]*>.*<button type="button" data-v="gray" class="on"/.test(kTone),
      has(kImg + kShp + kTone, "data-ns="), has(kImg + kShp, "data-ns-more")],
    [true, true, true, true, true, false, false]);
  const cmds = S.fxCommands({ nTone: 1, nFx: 0, run: () => {} });
  eq("기능 찾기 - id picTone · objEffect · 이름 · 대상이 없으면 끔 + 까닭", cmds.map((c) => [c.id, c.label, c.disabled]), [["picTone", "그림 톤…", false], ["objEffect", "효과…", true]]);
  eq("fxPortable - 그림 = 톤 · 효과 · 수준 · 색(#RRGGBB 만) · 액자 색 · 두께 / 도형 = glow · softEdge 만(round · 톤 버림) · 없으면 {}",
    [S.fxPortable({ tone: "sepia", effect: "frame", effectLevel: 3, frameColor: "#112233", frameWidth: 6, effectColor: "#00ff00" }, "image"), S.fxPortable({ effect: "glow", effectColor: "primary" }, "image"),
      S.fxPortable({ tone: "gray", effect: "round" }, "shape"), S.fxPortable({ effect: "softEdge", effectLevel: 1 }, "shape"), S.fxPortable(null, "image")],
    [{ tone: "sepia", effect: "frame", effectLevel: 3, frameColor: "#112233", frameWidth: 6 }, { effect: "glow" }, {}, { effect: "softEdge", effectLevel: 1 }, {}]);
  eq("화면(page-render.js) - 액자 · 빛 CSS = 슬라이드 render.js effectCss 와 같은 값 · 톤 filter · 도형 빛 drop-shadow 둘 · 부드러운 가장자리 마스크 · 옛 효과 글 그대로",
    [P.effectCss({ effect: "frame" }), P.effectCss({ effect: "frame", frameWidth: 4, frameColor: "#112233" }), P.effectCss({ effect: "glow", effectLevel: 1, effectColor: "#00ff00" }), P.toneCss({ tone: "gray" }), P.toneCss({}),
      P.shapeFx({ effect: "glow" }).filter, /^-webkit-mask-image:linear-gradient\(to right,transparent,#000 24px/.test(P.shapeFx({ effect: "softEdge", effectLevel: 3 }).css), P.effectCss({ effect: "round", effectLevel: 1 }), P.shapeFx({}).filter + P.shapeFx({ effect: "round" }).css],
    ["box-sizing:border-box;border:6px solid #fff;box-shadow:0 2px 6px rgba(0,0,0,.3)", "box-sizing:border-box;border:4px solid #112233;box-shadow:0 2px 6px rgba(0,0,0,.3)", "box-shadow:0 0 8px 4px #00ff0099", "grayscale(1)", "",
      `drop-shadow(0 0 8px ${P.GLOW_DEF}) drop-shadow(0 0 8px ${P.GLOW_DEF}99)`, true, "border-radius:8px", ""]);
  const rj = read("render.js");
  eq("render.js 와 같은 수식 - 액자 border(frameWidth || px) · 그림자 상자 · 빛 상자 그림자 · 도형 빛 drop-shadow 둘",
    [rj.includes("box-sizing:border-box;box-shadow:0 2px 6px rgba(0,0,0,.3)"), rj.includes("return `box-shadow:0 0 ${px}px ${Math.round(px / 2)}px ${c}99;`;"), rj.includes("drop-shadow(0 0 ${Math.round(px / 2)}px ${c}) drop-shadow(0 0 ${Math.round(px / 2)}px ${c}99)")], [true, true, true]);
  const st = read("studio.js"), pg = read("page.js"), sj = read("sheet.js"), sd = read("sheetside.js"), pr = read("page-render.js"), en = read("i18n/en.js");
  eq("세 편집기 배선 - 슬라이드 effectRow(그림 · 도형 attr k) · toneRow(attr k) · 옛 select[data-k=effect] · seg(\"톤\") 없음 · 공용 rows 에 effect 빼기 · 페이지 · 시트 only effect · tone · 기능 찾기 셋 · 화면 톤 · 액자면 테두리 없음 · i18n",
    [/NexaShape\.effectRow\(el, \{ kind: "image", attr: "k" \}\)/.test(st), /NexaShape\.effectRow\(el, \{ kind: "shape", attr: "k" \}\)/.test(st), /NexaShape\.toneRow\(el, \{ attr: "k"/.test(st), !/<select data-k="effect"/.test(st), !/seg\("톤", "tone"/.test(st),
      /no: \[\.\.\.nsNo, "shadow", "effect"\]/.test(st), /only: \["effect", "tone", "crop", "opacity"\]/.test(pg) && /only: \["effect", "tone", "crop", "opacity"\]/.test(sd),
      [st, pg, sj].every((s) => /\.\.\.NexaShape\.fxCommands\(\{ nTone: /.test(s) && s.includes("NexaShape.fxFocus(")), /o\.effect === "frame" \? "" : borderCss\(o\.border, ctx, "mm"\)/.test(pr), /d\.border && d\.effect !== "frame" && window\.NexaPage/.test(sj),
      /NexaPage\.toneCss/.test(sj) && /NexaPage\.shapeFx/.test(sj), ["그림 톤…", "효과…", "액자 색", "액자 굵기(pt)"].every((k) => en.includes(`"${k}": `))],
    [true, true, true, true, true, true, true, true, true, true, true, true]);
  eq("복사 공용 모형 - 세 편집기 · nexa-clip 이 fxPortable 로 싣고 받는다", [[st, pg, sj].every((s) => (s.match(/NexaShape\.fxPortable\(/g) || []).length === 4), (read("nexa-clip.js").match(/root\.NexaShape\.fxPortable\(/g) || []).length === 3], [true, true]);
}
// ---- 20. 0.26.63 보완 - 효과 필드 정리 한 함수(setFx · 세 편집기) · 슬라이드 빛 색 없음 = 키 삭제 · 효과 '원 모양' 풍선말 = Circle · 세기 단추 풍선말 · 눌림 · 액자 이름
{
  const R = require(path.join(dir, "render.js")), st = read("studio.js");
  const fx = (o, v) => S.setFx(JSON.parse(J(o)), v);
  eq("setFx - 없음 = 다섯 삭제 · 원 = 세기 삭제 · 빛 아님 = 빛 색 삭제 · 액자 아님 = 액자 색 · 두께 삭제 · 맞는 것은 남김",
    [fx({ type: "image", effect: "frame", effectLevel: 3, effectColor: "#ff0000", frameColor: "#000000", frameWidth: 6, x: 1 }, ""), fx({ effect: "glow", effectLevel: 3, effectColor: "#ff0000" }, "circle"),
      fx({ effect: "frame", effectLevel: 1, frameColor: "#000000", frameWidth: 6, effectColor: "#ff0000" }, "glow"), fx({ effect: "glow", effectLevel: 2, effectColor: "#ff0000", frameWidth: 6 }, "frame")],
    [{ type: "image", x: 1 }, { effect: "circle" }, { effect: "glow", effectLevel: 1, effectColor: "#ff0000" }, { effect: "frame", effectLevel: 2, frameWidth: 6 }]);
  eq("슬라이드 setProp - 효과는 공용 setFx · 빛 색 '' = 키 삭제(액자 색과 같은 줄) · 공용 apply 도 setFx",
    [/else if \(k === "effect"\) NexaShape\.setFx\(el, v \|\| ""\);/.test(st), /\["fill", "stroke", "radius", "frameColor", "effectColor", "tone"\]\.includes\(k\)\) delete el\[k\];/.test(st), /return setFx\(y, value\);/.test(read("nexa-shape.js"))], [true, true, true]);
  // 낡은 필드(효과에 안 맞는 빛 색 · 액자 색 · 두께 · 효과 없는 세기)는 render.js 결과를 바꾸지 않는다 - 정리 전후 그림이 같다
  const base = [{ id: "e", type: "image", x: 0, y: 0, w: 200, h: 100, src: "a.png" }, { id: "e", type: "rect", x: 0, y: 0, w: 200, h: 100, fill: "#eeeeee", stroke: "#333333" }, { id: "e", type: "shape", shape: "star5", x: 0, y: 0, w: 100, h: 100, fill: "#eeeeee" }];
  const stale = { effectColor: "#00ff00", frameColor: "#112233", frameWidth: 9, effectLevel: 3 }, effs = ["", "round", "circle", "softEdge", "frame", "glow"];
  const same = [];
  for (const b of base) for (const e of effs) {
    const el = { ...b, ...(e ? { effect: e } : {}), ...stale, border: { w: 2, c: "#ff0000" } }, clean = S.setFx(JSON.parse(J(el)), e);
    if (e && e !== "circle" && clean.effectLevel === undefined) clean.effectLevel = 3;
    same.push(R.renderElement(el, {}) === R.renderElement(clean, {}));
  }
  eq("render.js - 낡은 필드가 남은 요소 = 정리한 요소와 같은 HTML(그림 · 상자 · 도형 × 효과 여섯 · 세기는 원 · 없음에서만 지운다)", same.every(Boolean), true);
  // 영어 - 효과 '원 모양' = Circle(도형 이름 '원' = Ellipse 는 그대로) · 세기 풍선말 조각 번역
  const vm = require("vm"), w = { addEventListener() {}, location: { search: "?lang=en" }, navigator: { language: "ko" }, localStorage: { getItem: () => null, setItem() {} },
    document: { body: null, addEventListener() {}, documentElement: {} }, confirm() {}, prompt() {}, alert() {}, MutationObserver: class { observe() {} }, CustomEvent: class {}, WeakMap, URLSearchParams };
  w.window = w; vm.createContext(w);
  for (const f of fs.readdirSync(path.join(dir, "i18n")).filter((x) => x.endsWith(".js")).sort()) vm.runInContext(read("i18n/" + f), w);
  vm.runInContext(read("i18n.js"), w);
  const T = (x) => (w.I18N ? w.I18N.t(x) : x), er = S.effectRow({ effect: "round" }, { kind: "image" });
  const titles = [...er.matchAll(/data-ns="effect" data-v="[^"]*" class="[^"]*" title="([^"]*)"/g)].map((m) => T(m[1]));
  eq("영어 - 효과 단추 풍선말(원 모양 = Circle · 도형 '원' = Ellipse 그대로) · 세기 '효과 세기 · 약' · 액자 이름",
    [titles, T("원"), T("효과 세기 · 약"), T("액자 색"), T("액자 굵기(pt)")],
    [["None", "Rounded corners", "Circle", "Soft edges", "Frame (white border · shadow)", "Glow"], "Ellipse", "Effect strength · Low", "Frame color", "Frame width (pt)"]);
  eq("세기 단추 - 페이지 · 시트(data-ns) · 슬라이드(data-k) 같은 title · aria-pressed · 슬라이드 액자 칸 이름 = 액자 색 · 액자 굵기(pt)(data-k 그대로)",
    [/<button type="button" data-ns="effectLevel" data-v="2" class="on" title="효과 세기 · 중" aria-pressed="true">중<\/button>/.test(er), /<button data-v="2" class="on" title="효과 세기 · 중" aria-pressed="true">중<\/button>/.test(S.effectRow({ effect: "round" }, { kind: "image", attr: "k" })),
      /colorRow\("액자 색", "frameColor", el, true\)\}<div class="row"><label>액자 굵기\(pt\)<\/label><input type="number"[^\n]*data-k="frameWidth"/.test(st), !/colorRow\("테두리 색", "frameColor"/.test(st)],
    [true, true, true, true]);
}
// ---- 21. 0.26.65 개체 오른쪽 메뉴 '링크…' · '링크 열기' · '링크 지우기'(공용 linkItems · menu 의 a.link · 세 편집기 같은 문구 · 차례 · 잠기면 열기만)
{
  const log = [], L = (v) => ({ v, focus: () => log.push("focus"), open: (x) => log.push("open:" + x), clear: () => log.push("clear") });
  const lab = (it) => it.map((x) => x.label);
  eq("linkItems - 링크 있음 = 링크… · 링크 열기 · 링크 지우기 / 없음 · 못 쓰는 값 · 시트 연결 객체 = 링크… 만 / 잠김 = 링크 열기 만(없으면 없음) / l 없음 = []",
    [lab(S.linkItems(L("https://a.b"), false)), lab(S.linkItems(L(""), false)), lab(S.linkItems(L("javascript:x"), false)), lab(S.linkItems(L({ deck: "d" }), false)), lab(S.linkItems(L("#t"), true)), lab(S.linkItems(L(""), true)), S.linkItems(null, false)],
    [["링크…", "링크 열기", "링크 지우기"], ["링크…"], ["링크…"], ["링크…"], ["링크 열기"], [], []]);
  const it = S.linkItems(L(" www.a.b "), false); for (const x of it) x.act();
  eq("linkItems - 누르면 focus · open(거른 값 - www 는 https:// 붙임) · clear", log, ["focus", "open:https://www.a.b", "clear"]);
  const tail = (m, k) => m.filter((x) => x === "-" || (x && x.label)).map((x) => (x === "-" ? "-" : x.label + (x.disabled ? "(끔)" : ""))).slice(-k);
  const m1 = S.menu({ type: "image", w: 10, h: 10, link: "#t" }, { title: "그림", kind: "image", dup: () => 0, lock: () => 0, extra: [{ label: "원래 크기", act: () => 0 }], props: () => 0, link: L("#t") });
  const m2 = S.menu({ type: "image", w: 10, h: 10, link: "#t" }, { title: "그림", kind: "image", dup: () => 0, lock: () => 0, locked: true, extra: S.lockExtra([{ label: "원래 크기", act: () => 0 }], true), props: () => 0, link: L("#t") });
  const m3 = S.menu({ type: "image", w: 10, h: 10 }, { title: "그림", kind: "image", props: () => 0 });
  eq("menu - 링크 묶음 = 고유 항목(extra) 뒤 · 속성… 바로 위 · 잠기면 '링크 열기' 만(켜진 채) · a.link 없으면 전과 같다(링크 항목 없음)",
    [tail(m1, 7), tail(m2, 6), lab(m3.filter((x) => x && x.label)).filter((x) => /링크/.test(x))],
    [["원래 크기", "-", "링크…", "링크 열기", "링크 지우기", "-", "속성…"], ["-", "원래 크기(끔)", "-", "링크 열기", "-", "속성…"], []]);
  const st = read("studio.js"), pg = read("page.js"), sj = read("sheet.js"), sd = read("sheetside.js");
  eq("세 편집기 배선 - 오른쪽 메뉴 link(슬라이드 하나 · 선 · 시트 연결 뺌 / 페이지 canLink / 시트 하나 · canLink) · 초점 함수 = 기능 찾기 objLink 와 같은 함수",
    [/link: !isMulti\(\) && !isLine\(el\) && !\(el\.link && typeof el\.link === "object"\) \? \{ v: el\.link, focus: \(\) => objLinkFocus\(\), open: \(v\) => followEdit\(v\)/.test(st), /linkCommand\(\{[^\n]*run: \(\) => objLinkFocus\(\) \}\)/.test(st),
      /link: NexaShape\.canLink\(o\) && !\(o\.link && typeof o\.link === "object"\) \? \{ v: o\.link, focus: \(\) => objLinkFocus\(\), open: \(v\) => openObjLink\(v\)/.test(pg), /linkCommand\(\{[^\n]*run: \(\) => objLinkFocus\(\) \}\)/.test(pg),
      /link: one && NexaShape\.canLink\(d0\) && !\(d0\.link && typeof d0\.link === "object"\) \? \{ v: d0\.link, focus: \(\) => x\.drawLinkFocus\(\), open: \(v\) => x\.openDrawLink\(v\)/.test(sd), /linkCommand\(\{[^\n]*run: \(\) => drawLinkFocus\(\) \}\)/.test(sj), /drawLocked, drawLinkFocus, openDrawLink/.test(sj)],
    [true, true, true, true, true, true, true]);
  const vm = require("vm"), w = { addEventListener() {}, location: { search: "?lang=en" }, navigator: { language: "ko" }, localStorage: { getItem: () => null, setItem() {} },
    document: { body: null, addEventListener() {}, documentElement: {} }, confirm() {}, prompt() {}, alert() {}, MutationObserver: class { observe() {} }, CustomEvent: class {}, WeakMap, URLSearchParams };
  w.window = w; vm.createContext(w);
  for (const f of fs.readdirSync(path.join(dir, "i18n")).filter((x) => x.endsWith(".js")).sort()) vm.runInContext(read("i18n/" + f), w);
  vm.runInContext(read("i18n.js"), w);
  const T = (x) => (w.I18N ? w.I18N.t(x) : x);
  eq("영어 - 링크… · 링크 열기 · 링크 지우기", ["링크…", "링크 열기", "링크 지우기"].map(T), ["Link…", "Open link", "Remove link"]);
}
// ---- 22. 0.26.65 그림 테두리 선 모양 9가지(bdash = 도형 선 dash 와 같은 DASH_PAT 이름 · 속성 칸 = 공용 dashRow(key bdash) · 메뉴 네 항목은 그대로)
{
  const img = { type: "image", w: 10, h: 10 }, names = Object.keys(S.DASH_PAT);
  eq("apply bdash - 9가지 저장(solid = dash 키 삭제 · sysDot 보존) · 없음 · 모르는 값 그대로 · 도형 그대로",
    [names.map((v) => (S.apply(img, "bdash", v).border || {}).dash || "solid"), S.apply(img, "bdash", "zzz") === img, S.apply({ ...img, border: { w: 2, dash: "lgDash" } }, "bdash", "none").border, S.apply({ type: "shape", shape: "rect" }, "bdash", "lgDash").border],
    [names, true, undefined, undefined]);
  const r = S.rows({ type: "image", border: { w: 1, dash: "lgDashDot" } }, { kind: "image", only: ["border"] }), r0 = S.rows(img, { kind: "image", only: ["border"] }), rs = S.rows({ type: "image", border: { w: 1, dash: "sysDot" } }, { kind: "image", only: ["border"] });
  const vals = (h) => [...h.matchAll(/data-ns="bdash" data-v="([^"]+)"/g)].map((m) => m[1]), on = (h) => [...h.matchAll(/data-ns="bdash" data-v="([^"]+)" class="on"/g)].map((m) => m[1]);
  eq("속성 칸 - <label>테두리</label> + .nx-dash(aria 테두리 모양) · 단추 = 없음 + 선 모양 8 · 켜짐 lgDashDot / 없음 / sysDot → 점선 단추 · 액자는 칸 없음",
    [/<label>테두리<\/label><div class="nx-dash" role="group" aria-label="테두리 모양">/.test(r), vals(r), on(r), on(r0), on(rs), /data-ns="bdash"/.test(S.rows({ type: "image", effect: "frame", border: { w: 1 } }, { kind: "image", only: ["border"] }))],
    [true, ["none", ...S.DASH_LIST.map((x) => x[0])], ["lgDashDot"], ["none"], ["dot"], false]);
  eq("dashRow - key · group 없이는 전과 같은 글(data-ns=\"dash\" · aria 선 모양)", [/data-ns="dash"/.test(S.dashRow({ shape: "rect" })), /aria-label="선 모양"/.test(S.dashRow({ shape: "rect" })), /bdash/.test(S.dashRow({ shape: "rect" }))], [true, true, false]);
  const m = S.menu({ type: "image", w: 10, h: 10, border: { w: 1, dash: "lgDash" } }, { title: "그림", kind: "image" }).filter((x) => x && /^테두리/.test(x.label || ""));
  eq("메뉴 - 테두리 9항목(0.26.67 - 속성 칸 단추와 같은 값 · 낱말 = '테두리 ' + 풍선말) · 켜짐 lgDash 하나", [m.map((x) => x.label), m.filter((x) => x.on).map((x) => x.label)], [["테두리 없음", "테두리 실선", "테두리 파선", "테두리 점선", "테두리 짧은 파선", "테두리 파선-점선", "테두리 긴 파선", "테두리 긴 파선-점선", "테두리 긴 파선-점선-점선"], ["테두리 긴 파선"]]);
  const mv = []; for (const x of m) S.menu({ type: "image", w: 10, h: 10 }, { title: "그림", kind: "image", set: (fn) => { mv.push(fn({ type: "image", w: 10, h: 10 })); } }).find((y) => y && y.label === x.label).act();
  eq("메뉴 - 항목 act = 속성 칸과 같은 bdash 값(없음 → border 없음 · 실선 → dash 키 없음 · 나머지 = DASH_LIST 이름)", mv.map((y) => (y.border ? y.border.dash || "solid" : "none")), ["none", ...S.DASH_LIST.map((x) => x[0])]);
  const ms = S.menu({ type: "image", w: 10, h: 10, border: { w: 1, dash: "sysDot" } }, { title: "그림", kind: "image" }).filter((x) => x && /^테두리/.test(x.label || ""));
  eq("메뉴 - sysDot 은 점선이 켜진다(dashRow 와 같다) · 항목 앞 그림 = dashIcon", [ms.filter((x) => x.on).map((x) => x.label), m.every((x, i) => x.svg === S.dashIcon(["none", ...S.DASH_LIST.map((y) => y[0])][i]))], [["테두리 점선"], true]);
  const titles = [...S.rows({ type: "image", border: { w: 1 } }, { kind: "image", only: ["border"] }).matchAll(/data-ns="bdash" data-v="[^"]+" class="[^"]*" title="([^"]+)"/g)].map((x) => "테두리 " + x[1]);
  eq("메뉴 낱말 = 속성 칸 단추 title 앞에 '테두리 '(새 낱말 없음)", titles, m.map((x) => x.label));
  const en0 = read("i18n/en.js");
  eq("i18n - 메뉴 9항목 모두 사전에(영어) · 쓰지 않는 '테두리 긴 점선' 없음", [m.filter((x) => !en0.includes(`"${x.label}": "`)).map((x) => x.label), en0.includes('"테두리 긴 점선"')], [[], false]);
  const en = read("i18n/en.js");
  eq("i18n - 테두리 모양 사전", en.includes('"테두리 모양": "Border style"'), true);
}
console.log(`${bad ? "실패" : "통과"} ${n - bad}/${n}`);
if (bad) process.exit(1);
