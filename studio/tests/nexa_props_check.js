// 속성 패널 공용 칸(0.26.56 · nexa-shape.js sizeRows · bindSize · orderRow · orderCan · lockOn · lockedSize) 시험 - 화면 · 서버 없이 node 로(가짜 localStorage · 가짜 DOM 조각 · 원문 배선 검사).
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
    /t\.dataset\.nxs === "psx" \|\| t\.dataset\.nxs === "psy"/.test(st), /b\.dataset\.nxs === "natural" && el\) \{ imageNatural\(el\)/.test(st), /NexaShape\.lockedSize\(\{ w: x\.w, h: x\.h \}, k, \+v/.test(st), /b\.dataset\.alg && el\) \{ alignSel\(/.test(st), /props: \(\) => switchTab\("props"\)/.test(st)],
  [true, true, true, true, true, true, true, true]);
eq("슬라이드 - 그림 자르기 · 투명도 · 대체 텍스트 = 공용 칸(옛 자르기 % · 투명도 % · 대체 글 칸 없음) · 어댑터 toImgModel/fromImgModel",
  [/only: \["crop", "opacity"\]/.test(st), /only: \["alt"\]/.test(st), /<label>자르기 %<\/label>/.test(st), /<label>투명도 %<\/label>/.test(st), /대체 글<\/label>/.test(st), /fromImgModel\(x, fn\(toImgModel\(x\)\)\)/.test(st), /<div class="zrow"><button class="pbtn" data-z=/.test(st)],
  [true, true, false, false, false, true, false]);
eq("페이지 - sizeRows(w/h = data-pn) · orderRow(data-po-ord → objOrder) · bindSize · 배율 · 비율 고정 저장 · 원래 크기 · 기울기 · 글 세로 정렬 · 글과의 관계",
  [/NexaShape\.sizeRows\(\{ w: r1\(o\.w\), h: r1\(o\.h\), crop: o\.crop \}, \{ unit: "mm", ed: "page", kind: "image"/.test(pg), /data-po-ord="\$\{how\}"/.test(pg), /else if \(d\.poOrd\) \{[^\n]*objOrder\(/.test(pg), /NexaShape\.bindSize\(pp\);/.test(pg),
    /d\.nxs === "psx" \|\| d\.nxs === "psy"/.test(pg), /NexaShape\.lockedSize\(\{ w: x\.w, h: x\.h \}, d\.pn, v/.test(pg), /d\.nxs === "natural"\) objNatural\(id\)/.test(pg), /d\.pn === "flip"\) objFlip\(/.test(pg), /d\.poVa\) objValign\(id, d\.poVa\)/.test(pg), /<label>글과의 관계<\/label>/.test(pg)],
  [true, true, true, true, true, true, true, true, true, true]);
eq("페이지 - 메뉴와 패널이 같은 함수(objFlip · objValign) · 그림 투명도 = 공용 칸(옛 data-pn=opacity 칸 없음)", [/act: \(\) => objFlip\(id\)/.test(pg), /act: \(\) => objValign\(id, "middle"\)/.test(pg), /num\("opacity"/.test(pg), /only: \["effect", "crop", "opacity"\]/.test(pg)], [true, true, false, true]);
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

console.log(`${bad ? "실패" : "통과"} ${n - bad}/${n}`);
if (bad) process.exit(1);
