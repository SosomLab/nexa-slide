// 패널 크기 조절 띠 시험 - 세 편집기 공용 컴포넌트 NexaSide.resizer · NexaSide.paneMath(nexa-side.js) - 화면 · 서버 없이 node 로(가짜 DOM).
// 순수 계산(범위 · 가운데 최소 · 키 이동 · 기억 읽기) + 배선(끌기 · 놓을 때 기억 · 두 번 누름 · 키 · 창이 줄 때 보이는 폭만 줄임 · 옛 키 옮기기 · 좁은 창 끔 · aria)
// + 세 화면 정적 확인(손잡이 · 공용 class 표시 · 화면별 띠 옵션)
// node studio/tests/pane_resize_check.js
const fs = require("fs"), path = require("path"), vm = require("vm"), dir = path.join(__dirname, "..");
let n = 0, bad = 0;
const J = JSON.stringify;
const eq = (name, got, want) => { n++; const ok = J(got) === J(want); if (!ok) bad++; console.log(`${ok ? "PASS" : "FAIL"} ${name}${ok ? "" : " :: " + J(got) + " ≠ " + J(want)}`); };

// ---------------------------------------------------------------- 가짜 화면
function makeWin(iw, ih) {
  const L = {}, store = new Map(), vars = {};
  const on = (o) => { o.ls = {}; o.addEventListener = (t, f) => { (o.ls[t] = o.ls[t] || []).push(f); }; o.removeEventListener = (t, f) => { o.ls[t] = (o.ls[t] || []).filter((x) => x !== f); }; o.fire = (t, e) => { for (const f of (o.ls[t] || []).slice()) f(e); }; return o; };
  const cls = () => { const s = new Set(); return { add: (...a) => a.forEach((x) => s.add(x)), remove: (...a) => a.forEach((x) => s.delete(x)), contains: (x) => s.has(x), toggle: (x, v) => { if (v === undefined ? !s.has(x) : v) s.add(x); else s.delete(x); return s.has(x); }, has: (x) => s.has(x) }; };
  const win = on({ innerWidth: iw, innerHeight: ih });
  win.localStorage = { getItem: (k) => (store.has(k) ? store.get(k) : null), setItem: (k, v) => store.set(k, String(v)), removeItem: (k) => store.delete(k) };
  win.document = { documentElement: { style: { setProperty: (k, v) => { vars[k] = v; }, removeProperty: (k) => { delete vars[k]; } } }, body: { classList: cls() } };
  win.vars = vars; win.store = store; win.L = L;
  win.handle = () => { const h = on({ attrs: {}, classList: cls(), tabIndex: -1 }); h.setAttribute = (k, v) => { h.attrs[k] = String(v); }; return h; };
  // 패널 = CSS 변수 값(없으면 기본 폭) · 접히면 0
  win.panel = (cssVar, def) => { const p = { hidden: false }; p.getBoundingClientRect = () => { const w = p.hidden ? 0 : (vars[cssVar] ? parseFloat(vars[cssVar]) : def); return { width: w, height: w }; }; return p; };
  const ctx = vm.createContext({ window: win, console });
  vm.runInContext(fs.readFileSync(path.join(dir, "nexa-side.js"), "utf8"), ctx);
  win.NexaSide = ctx.window.NexaSide;
  return win;
}
const ev = (x, o) => Object.assign({ type: "mousedown", button: 0, clientX: x, clientY: x, timeStamp: 0, preventDefault() {}, stopPropagation() {} }, o || {});
const key = (h, k, shift) => { let stopped = false; const e = { target: h, key: k, shiftKey: !!shift, preventDefault() {}, stopPropagation() { stopped = true; } }; return { e, stopped: () => stopped }; };

// ---------------------------------------------------------------- 1. 순수 계산
{
  const M = makeWin(1400, 900).NexaSide.paneMath;
  eq("범위 - 옆 패널 기본 240 ~ min(720, 화면 절반)", [M.limits({ view: 1400 }), M.limits({ view: 2000 })], [{ lo: 240, hi: 700 }, { lo: 240, hi: 720 }]);
  eq("범위 - 레일 120 ~ min(480, 35%)", M.limits({ min: 120, max: 480, ratio: 0.35, view: 1000 }), { lo: 120, hi: 350 });
  eq("범위 - 가운데 최소 360 + 다른 패널 폭이 최대를 줄임", M.limits({ view: 1000, center: 360, others: 226 }), { lo: 240, hi: 414 });
  eq("범위 - 가운데가 너무 좁으면 최대 = 최소(패널 최소가 먼저)", M.limits({ view: 700, center: 360, others: 226 }), { lo: 240, hi: 240 });
  eq("범위 - 함수 최대(fixed) 그대로 · center 0", M.limits({ min: 72, fixed: 495, view: 900, center: 0 }), { lo: 72, hi: 495 });
  eq("자르기 - 반올림 · 양끝", [M.clamp(100, { lo: 240, hi: 700 }), M.clamp(333.6, { lo: 240, hi: 700 }), M.clamp(900, { lo: 240, hi: 700 })], [240, 334, 700]);
  const r = { lo: 240, hi: 700 };
  eq("키 - 오른쪽 패널(dir -1): ← 넓힘 · → 좁힘 · Shift 32", [M.key("ArrowLeft", false, 400, r, -1), M.key("ArrowRight", false, 400, r, -1), M.key("ArrowLeft", true, 400, r, -1)], [408, 392, 432]);
  eq("키 - 왼쪽 레일(dir 1): → 넓힘 · ← 좁힘", [M.key("ArrowRight", false, 226, { lo: 120, hi: 480 }, 1), M.key("ArrowLeft", true, 226, { lo: 120, hi: 480 }, 1)], [234, 194]);
  eq("키 - Home 최소 · End 최대 · 범위 밖으로 안 감", [M.key("Home", false, 400, r, -1), M.key("End", false, 400, r, -1), M.key("ArrowLeft", true, 690, r, -1)], [240, 700, 700]);
  eq("키 - 아래 패널(y · dir -1): ↑ 키움 · ↓ 줄임 · ← → 는 아님", [M.key("ArrowUp", false, 132, { lo: 72, hi: 400 }, -1, true), M.key("ArrowDown", false, 132, { lo: 72, hi: 400 }, -1, true), M.key("ArrowLeft", false, 132, { lo: 72, hi: 400 }, -1, true)], [140, 124, null]);
  eq("키 - 세로 띠에서 ↑ ↓ · 다른 키는 null", [M.key("ArrowUp", false, 400, r, -1), M.key("a", false, 400, r, -1)], [null, null]);
  const st = { a: null, b: "300", c: "x" };
  eq("기억 읽기 - 새 키 먼저 · 없으면 옛 키 · 숫자 아님 = 없음", [M.read((k) => st[k], "a", ["c", "b"]), M.read((k) => st[k], "b", ["a"]), M.read((k) => st[k], "c")], [{ w: 300, from: "b" }, { w: 300, from: "b" }, { w: 0, from: null }]);
}

// ---------------------------------------------------------------- 2. 배선(오른쪽 패널 하나)
{
  const W = makeWin(1400, 900), h = W.handle(), side = W.panel("--sideW", 392);
  let calls = [];
  const R = W.NexaSide.resizer({ handle: h, panel: side, cssVar: "--sideW", key: "kSide", onResize: (w, a) => calls.push([w, a.live, a.by]) });
  eq("처음 - 기억 없음 = CSS 기본(변수 없음) · 손잡이 class · role · 초점 · aria", [W.vars["--sideW"], h.classList.has("nx-split"), h.classList.has("nx-split-x"), h.attrs.role, h.attrs["aria-orientation"], h.tabIndex, h.attrs["aria-valuenow"], h.attrs["aria-valuemin"], h.attrs["aria-valuemax"]],
    [undefined, true, true, "separator", "vertical", 0, "392", "240", "700"]);
  // 끌기: 왼쪽으로 100 → 492(끄는 중 live) · 놓으면 기억 + live false 한 번
  h.fire("mousedown", ev(1000));
  W.fire("mousemove", ev(950)); W.fire("mousemove", ev(900)); W.fire("mousemove", ev(900));
  const during = W.store.get("kSide"), splitting = W.document.body.classList.has("splitting");
  W.fire("mouseup", ev(900));
  eq("끌기 - 끄는 중 live · 같은 값은 한 번 · 놓을 때 기억 · live false", [calls, during, splitting, W.store.get("kSide"), W.vars["--sideW"], W.document.body.classList.has("splitting")],
    [[[442, true, "drag"], [492, true, "drag"], [492, false, "drag"]], undefined, true, "492", "492px", false]);
  // 끝까지 끌면 최대 = min(720, 1400 × 0.5, 1400 - 360 - 0) = 700
  calls = []; h.fire("mousedown", ev(1000)); W.fire("mousemove", ev(-3000)); W.fire("mouseup", ev(-3000));
  eq("끌기 - 최대 = min(720, 화면 절반)", [W.vars["--sideW"], W.store.get("kSide")], ["700px", "700"]);
  h.fire("mousedown", ev(1000)); W.fire("mousemove", ev(5000)); W.fire("mouseup", ev(5000));
  eq("끌기 - 최소 240", W.vars["--sideW"], "240px");
  // pointerdown 뒤 같은 누르기의 mousedown 은 무시
  calls = []; h.fire("pointerdown", ev(1000, { type: "pointerdown", timeStamp: 10, pointerId: 1 })); h.fire("mousedown", ev(1000, { timeStamp: 12 }));
  W.fire("pointermove", ev(990)); W.fire("pointerup", ev(990));
  eq("pointer + mouse 같은 누르기 - 한 번만", calls, [[250, true, "drag"], [250, false, "drag"]]);
  // 키
  calls = []; let k = key(h, "ArrowLeft"); W.fire("keydown", k.e);
  const a1 = [W.vars["--sideW"], W.store.get("kSide"), k.stopped(), h.attrs["aria-valuenow"]];
  k = key(h, "ArrowLeft", true); W.fire("keydown", k.e); const a2 = W.vars["--sideW"];
  k = key(h, "End"); W.fire("keydown", k.e); const a3 = W.vars["--sideW"];
  k = key(h, "Home"); W.fire("keydown", k.e); const a4 = W.vars["--sideW"];
  k = key({}, "ArrowLeft"); W.fire("keydown", k.e); const a5 = [W.vars["--sideW"], k.stopped()];
  k = key(h, "ArrowUp"); W.fire("keydown", k.e); const a6 = k.stopped();
  eq("키 - ← 8 · 기억 · 다른 듣개로 안 감 · aria · Shift 32 · End · Home · 다른 요소 키 무시 · ↑ 무시", [a1, a2, a3, a4, a5, a6],
    [["258px", "258", true, "258"], "290px", "700px", "240px", ["240px", false], false]);
  eq("키 - 콜백 live false · by key", calls.every((c) => c[1] === false && c[2] === "key"), true);
  // 두 번 누름 = 처음 폭(변수 지움 · 기억 지움)
  calls = []; h.fire("dblclick", {});
  eq("두 번 누름 - 처음 폭 · 기억 지움 · 콜백 = 기본 폭", [W.vars["--sideW"], W.store.has("kSide"), calls], [undefined, false, [[392, false, "reset"]]]);
  // 창이 줄면 보이는 폭만 줄이고(기억 그대로) 커지면 되돌림
  R.set(600); calls = [];
  W.innerWidth = 900; W.fire("resize", {});
  const s1 = [W.vars["--sideW"], W.store.get("kSide")];
  W.innerWidth = 1400; W.fire("resize", {});
  eq("창 크기 - 줄면 450(절반)으로 보이고 기억 600 유지 · 커지면 600", [s1, W.vars["--sideW"], calls], [["450px", "600"], "600px", [[450, false, "fit"], [600, false, "fit"]]]);
  eq("API - size · limits", [R.size(), R.limits()], [600, { lo: 240, hi: 700 }]);
}

// ---------------------------------------------------------------- 3. 양쪽 패널 함께(가운데 최소) · 접힘
{
  const W = makeWin(1200, 800), hl = W.handle(), hr = W.handle(), rail = W.panel("--railW", 226), side = W.panel("--sideW", 392);
  W.NexaSide.resizer({ handle: hl, panel: rail, cssVar: "--railW", key: "kRail", dir: 1, min: 120, max: 480, ratio: 0.35 });
  W.NexaSide.resizer({ handle: hr, panel: side, cssVar: "--sideW", key: "kSide" });
  // 오른쪽 최대 = min(720, 600, 1200 - 360 - 226) = 600 / 그 뒤 레일 최대 = min(480, 420, 1200 - 360 - 600) = 240
  hr.fire("mousedown", ev(800)); W.fire("mousemove", ev(-2000)); W.fire("mouseup", ev(-2000));
  eq("양쪽 - 오른쪽을 끝까지: 600(절반)", W.vars["--sideW"], "600px");
  hl.fire("mousedown", ev(226)); W.fire("mousemove", ev(2000)); W.fire("mouseup", ev(2000));
  eq("양쪽 - 그다음 레일을 끝까지: 1200 - 360 - 600 = 240(가운데 360 유지)", W.vars["--railW"], "240px");
  eq("양쪽 - 가운데 = 1200 - 240 - 600 = 360", 1200 - parseFloat(W.vars["--railW"]) - parseFloat(W.vars["--sideW"]), 360);
  rail.hidden = true;  // 레일을 접으면(display none) 그 폭은 세지 않는다
  hr.fire("mousedown", ev(600)); W.fire("mousemove", ev(-2000)); W.fire("mouseup", ev(-2000));
  eq("접힘 - 레일이 접혀 있으면 오른쪽 최대 = min(720, 600, 840) = 600", W.vars["--sideW"], "600px");
}

// ---------------------------------------------------------------- 4. 기억 복원 · 옛 키 · 좁은 창 끔 · 손잡이 없음
{
  const W = makeWin(1400, 900); W.store.set("kOld", "500");
  const h = W.handle(), p = W.panel("--sideW", 392);
  W.NexaSide.resizer({ handle: h, panel: p, cssVar: "--sideW", key: "kNew", oldKeys: ["kOld"] });
  eq("복원 - 옛 키 값을 새 키로 옮겨 씀 · 변수에 넣음(콜백 없음)", [W.store.get("kNew"), W.vars["--sideW"]], ["500", "500px"]);
  const W2 = makeWin(1400, 900); W2.store.set("kS", "900");
  W2.NexaSide.resizer({ handle: W2.handle(), panel: W2.panel("--sideW", 392), cssVar: "--sideW", key: "kS" });
  eq("복원 - 기억이 범위를 넘으면 보이는 폭만 줄임(기억 그대로)", [W2.vars["--sideW"], W2.store.get("kS")], ["700px", "900"]);
  const W3 = makeWin(700, 900), h3 = W3.handle();
  W3.NexaSide.resizer({ handle: h3, panel: W3.panel("--sideW", 392), cssVar: "--sideW", key: "kN", narrow: 800 });
  W3.fire("resize", {}); h3.fire("mousedown", ev(500)); W3.fire("mousemove", ev(300)); W3.fire("mouseup", ev(300));
  const k = key(h3, "ArrowLeft"); W3.fire("keydown", k.e);
  eq("좁은 창(narrow 800 > 700) - 손잡이 끔(class · tabIndex -1) · 끌기 · 키 무시", [h3.classList.has("nx-split-off"), h3.tabIndex, W3.vars["--sideW"], k.stopped()], [true, -1, undefined, false]);
  W3.innerWidth = 1000; W3.fire("resize", {});
  eq("좁은 창 - 넓어지면 다시 켬", [h3.classList.has("nx-split-off"), h3.tabIndex], [false, 0]);
  const W4 = makeWin(1400, 900); W4.store.set("kB", "200");
  const R4 = W4.NexaSide.resizer({ cssVar: "--bottomH", key: "kB", axis: "y", min: 72, max: () => 495 });
  eq("손잡이 없음 - 복원만 · API 돌려줌", [W4.vars["--bottomH"], typeof R4.reset], ["200px", "function"]);
}

// ---------------------------------------------------------------- 5. 세 화면 정적 확인
{
  const rd = (f) => fs.readFileSync(path.join(dir, f), "utf8");
  const idx = rd("index.html"), pg = rd("page.html"), sh = rd("sheet.html"), sjs = rd("studio.js"), pjs = rd("page.js"), shjs = rd("sheet.js"), shell = rd("nexa-shell.css");
  const handles = (html, ids) => ids.every((id) => new RegExp(`id="${id}"[^>]*title="[^"]*키로도`).test(html));
  eq("손잡이 - 슬라이드 #railSplit · #rightSplit · #bottomSplit / 페이지 #railSplit · #sideSplit / 시트 #sideSplit (풍선말에 키)", [handles(idx, ["railSplit", "rightSplit", "bottomSplit"]), handles(pg, ["railSplit", "sideSplit"]), handles(sh, ["sideSplit"])], [true, true, true]);
  eq("세 화면 모두 nexa-side.js · nexa-shell.css 를 싣는다", [idx, pg, sh].map((h) => /src="nexa-side\.js"/.test(h) && /href="nexa-shell\.css"/.test(h)), [true, true, true]);
  eq("겉모습 한 곳 - nexa-shell.css .nx-split 표시 · 화면별 :hover 규칙 없음", [/\.nx-split:hover/.test(shell), /body\.splitting \{ user-select: none/.test(shell), /#(railSplit|rightSplit|sideSplit|bottomSplit):hover/.test(idx + pg + sh + rd("nexa-side.css"))], [true, true, false]);
  const calls = (src) => (src.match(/NexaSide\.resizer\(\{ handle: \$\("#(\w+)"\)/g) || []).map((s) => s.match(/#(\w+)/)[1]);
  eq("화면별 띠 - 슬라이드 레일 · 오른쪽 · 아래 / 페이지 레일 · 옆 / 시트 옆", [calls(sjs), calls(pjs), calls(shjs)], [["railSplit", "rightSplit", "bottomSplit"], ["railSplit", "sideSplit"], ["sideSplit"]]);
  eq("기억 키 그대로(전과 같은 값 복원)", ["key: \"nexa-railW\"", "key: \"nexa-rightW\"", "key: \"nexa-bottomH\""].every((k) => sjs.includes(k)) && ["key: \"nexaPageRailW\"", "key: \"nexaPageSideW\""].every((k) => pjs.includes(k)) && shjs.includes("key: \"nexa-sheetSideW\""), true);
  eq("시트 - 옆 패널 폭을 놓으면 틀 고정 다시 보기(fzRecheck)", /key: "nexa-sheetSideW", onResize: \(w, a\) => \{ if \(!a\.live\) fzRecheck\(\); \}/.test(shjs) && /window\.addEventListener\("resize", fzRecheck\)/.test(shjs), true);
}

// ---------------------------------------------------------------- 6. 손잡이 자리 규칙(워드 기준 [목록 | 스크롤바][손잡이][편집 영역] · 오른쪽은 거울상)
{
  const W = makeWin(1400, 900), M = W.NexaSide.paneMath;
  eq("경계 - 왼쪽 레일 r · 오른쪽 패널 l · 가로 띠 t", [M.edge(1, false), M.edge(-1, false), M.edge(-1, true)], ["r", "l", "t"]);
  const warns = [];
  W.console = { warn: (...a) => warns.push(a.join(" ")) };
  const mk = (ov) => { const p = W.panel("--railW", 226); p.kids = []; p.classList = (() => { const s = new Set(); return { add: (...a) => a.forEach((x) => s.add(x)), has: (x) => s.has(x) }; })(); p.appendChild = (c) => { if (c.parentNode && c.parentNode.kids) c.parentNode.kids = c.parentNode.kids.filter((x) => x !== c); p.kids.push(c); c.parentNode = p; }; p.ov = ov; return p; };
  W.getComputedStyle = (p) => ({ overflowY: p.ov || "visible" });
  const inner = { kids: [] }, rail = mk("hidden"), h = W.handle(); h.parentNode = inner; inner.kids.push(h);
  W.NexaSide.resizer({ handle: h, panel: rail, cssVar: "--railW", key: "kR6", dir: 1, min: 120, max: 480, ratio: 0.35 });
  eq("레일 - 손잡이를 패널의 직접 자식으로 옮김(안쪽 스크롤 목록 밖) · .nx-pane-r · 경고 없음", [h.parentNode === rail, inner.kids.length, rail.classList.has("nx-pane"), rail.classList.has("nx-pane-r"), warns.length], [true, 0, true, true, 0]);
  const side = mk("visible"), h2 = W.handle(); side.appendChild(h2);
  W.NexaSide.resizer({ handle: h2, panel: side, cssVar: "--sideW", key: "kS6" });
  eq("오른쪽 패널 - 이미 직접 자식이면 그대로 · .nx-pane-l", [side.kids.length, h2.parentNode === side, side.classList.has("nx-pane-l"), side.classList.has("nx-pane-r")], [1, true, true, false]);
  const bad6 = mk("auto"), h3 = W.handle(); bad6.appendChild(h3);
  W.NexaSide.resizer({ handle: h3, panel: bad6, cssVar: "--x6", key: "kX6", dir: 1 });
  eq("패널이 스스로 스크롤하면 경고(스크롤바가 손잡이 바깥에 그려진다)", warns.length === 1 && /스스로 스크롤/.test(warns[0]), true);
  const hb = W.handle();
  W.NexaSide.resizer({ handle: hb, cssVar: "--bottomH", key: "kB6", axis: "y", min: 72, max: () => 495 });
  eq("가로 띠(패널 없음) - 자리는 화면 CSS · class 만", [hb.classList.has("nx-split-y"), hb.parentNode], [true, undefined]);

  const rd = (f) => fs.readFileSync(path.join(dir, f), "utf8");
  const idx = rd("index.html"), pg = rd("page.html"), sh = rd("sheet.html"), sjs = rd("studio.js"), shell = rd("nexa-shell.css"), scss = rd("nexa-side.css");
  eq("마크업 - 손잡이는 바깥 상자(.nx-pane)의 직접 자식 · 목록은 안쪽 스크롤 요소(슬라이드 · 페이지 같은 구조)", [
    /<nav id="left" class="nx-pane nx-pane-r"><div id="railScroll"><\/div><div id="railSplit"/.test(idx),
    /<aside id="right" class="nx-pane nx-pane-l"><div id="rightSplit"/.test(idx),
    /<nav id="rail" class="nx-pane nx-pane-r"[^>]*><div id="railScroll">.*<\/div><div id="railSplit"[^>]*><\/div><\/nav>/.test(pg),
    /<aside id="side" class="nx-pane nx-pane-l"><div id="sideSplit"/.test(pg),
    /<aside id="side" class="nx-pane nx-pane-l">\s*<div id="sideSplit"/.test(sh)], [true, true, true, true, true]);
  const rule = (css, sel) => { const m = css.match(new RegExp("\\n\\s*" + sel + " \\{([^}]*)\\}")); return m ? m[1] : ""; };
  eq("스크롤 요소 - 슬라이드 #left 는 스크롤 안 함 · #railScroll 이 함 / 페이지 #railScroll", [/overflow-y: auto/.test(rule(idx, "#left")), /overflow: hidden/.test(rule(idx, "#left")), /overflow-y: auto/.test(rule(idx, "#railScroll")), /overflow-y: auto/.test(rule(pg, "#railScroll")), /overflow/.test(rule(pg, "#rail"))], [false, true, true, true, false]);
  eq("슬라이드 썸네일 - 그리기 · 보이게 스크롤이 #railScroll 을 본다", [/const L = \$\("#railScroll"\), top = L\.scrollTop/.test(sjs), (sjs.match(/const L = \$\("#railScroll"\), t = /g) || []).length, /\$\("#left"\)\.scroll|L = \$\("#left"\)/.test(sjs)], [true, 2, false]);
  eq("자리 · 폭 한 곳 - nexa-shell.css .nx-pane-r/-l · 화면별 세로 손잡이 position 규칙 없음", [
    /\.nx-pane > \.nx-split-x \{ position: absolute;[^}]*width: var\(--nx-split-w\)/.test(shell), /\.nx-pane-r \{ padding-right: calc\(var\(--nx-split-w\) - var\(--nx-pane-bw, 0px\)\); \} \.nx-pane-r > \.nx-split-x \{ right: calc\(-1 \* var\(--nx-pane-bw, 0px\)\); \}/.test(shell), /\.nx-pane-l \{ padding-left: calc\(var\(--nx-split-w\) - var\(--nx-pane-bw, 0px\)\); \} \.nx-pane-l > \.nx-split-x \{ left: calc\(-1 \* var\(--nx-pane-bw, 0px\)\); \}/.test(shell),
    /#(railSplit|rightSplit|sideSplit) \{/.test(idx + pg + sh + scss)], [true, true, true, false]);
  // 편집 영역 쪽 테두리가 있는 패널은 두께만 변수로(손잡이가 테두리를 덮어 바깥 끝 = 편집 영역 시작 · 슬라이드와 같은 자리) - 화면별 숫자 자리 규칙 없음
  eq("테두리 있는 패널 = --nx-pane-bw 선언(페이지 #rail · #side · 시트 #side)", [
    /#rail \{[^}]*border-right: 1px[^}]*--nx-pane-bw: 1px/.test(pg), /#side \{[^}]*border-left: 1px[^}]*--nx-pane-bw: 1px/.test(pg), /#side \{[^}]*border-left: 1px[^}]*--nx-pane-bw: 1px/.test(sh)], [true, true, true]);
}

// 공용 스타일 한 곳(PG-012 나머지) - 같은 꼴이어야 할 옆 패널 폼 · 탭 규칙은 nexa-shell.css 에만 있고 세 화면 html · nexa-side.css 에는 같은 선택자 규칙이 없다
{
  const rd = (f) => fs.readFileSync(path.join(dir, f), "utf8");
  const idx = rd("index.html"), pg = rd("page.html"), sh = rd("sheet.html"), shell = rd("nexa-shell.css"), scss = rd("nexa-side.css");
  const screens = idx + pg + sh;
  eq("속성 폼 - 이름 칸 76px · 입력 칸(메모 칸 포함) · .two · 색 칸은 nexa-shell.css 한 곳 · 화면에 .pp 뼈대 · 색 칸 규칙 없음", [
    /\n\.pp \{[^}]*grid-template-columns: 76px minmax\(0, 1fr\)/.test(shell), /\.pp textarea \{ min-height: 54px/.test(shell), /\.pp \.two \{/.test(shell),
    /\n\s*\.pp \{/.test(screens + scss), /\.pp input\[type=(text|number|color)\][^{]*\{/.test(screens + scss), /\.pp textarea \{|\.pp \.two \{|\.pclr input\[type=color\]/.test(screens + scss)], [true, true, true, false, false, false]);
  eq("단추 묶음(.pseg) - 테두리 없음 · tone2 · 고른 것 ink 는 nexa-shell.css 한 곳 · 화면에 .pseg 규칙 없음", [
    /\.pp \.pseg button \{ border: 0;[^}]*background: var\(--tone2\)/.test(shell), /\.pp \.pseg button\.on \{ background: var\(--ink\)/.test(shell),
    /\n\s*[^\n{}]*\.pseg[^\n{}]*\{/.test(screens + scss)], [true, true, false]);
  eq("옆 패널 탭 줄 - 세 화면이 class nx-tabs · 규칙은 nexa-shell.css .nx-tabs 한 곳 · 화면 · nexa-side.css 에 #sideTabs · .tabs 규칙 없음", [
    /<div id="sideTabs" class="nx-tabs">/.test(pg), /<div id="sideTabs" class="nx-tabs">/.test(sh), /<div class="tabs nx-tabs">/.test(idx),
    /\n\.nx-tabs > button \{[^}]*height: 30px; padding: 1px 4px; background: var\(--tone2\)/.test(shell), /\n\.nx-tabs > button\.on \{ background: var\(--ink\)/.test(shell), /\n\.nx-tabs \.cnt \{/.test(shell),
    /\n\s*[^\n{}]*(#sideTabs|\.tabs\b)[^\n{}]*\{/.test(screens + scss)], [true, true, true, true, true, true, false]);
  const at = (h, f) => h.indexOf(`href="${f}"`);
  eq("불러오는 순서 - 페이지 · 시트 모두 nexa-shell.css → nexa-side.css(공용 → 개별) · 옆 패널 작은 칩 여백은 공용 .chip.sm 하나", [
    at(pg, "nexa-shell.css") > 0 && at(pg, "nexa-shell.css") < at(pg, "nexa-side.css"), at(sh, "nexa-shell.css") > 0 && at(sh, "nexa-shell.css") < at(sh, "nexa-side.css"),
    /\.chg-h \.chg-tg \{[^}]*padding|\.chg-fold \.chip \{[^}]*padding/.test(scss)], [true, true, false]);
  const pjs = rd("page.js"), ptools = pg.slice(pg.indexOf('<div id="tools">'), pg.indexOf("</div>", pg.indexOf('<div id="tools">')));
  eq("페이지 도구줄 단추 = 공용 .ib(시트 · 슬라이드와 같은 단추) - 마크업 · 서식 단추(NexaFormat cls) · 화면에 #tools .btn 규칙 없음", [
    (ptools.match(/<button class="ib" /g) || []).length > 15, /class="btn"/.test(ptools), /alignHtml\(null, \{ cls: "ib" \}\)/.test(pjs), /NexaFormat\.html\(\[[^\]]*\], \{ cls: "ib"/.test(pjs),
    /#tools \.btn/.test(pg)], [true, false, true, true, false]);
}

console.log(`\n${n - bad}/${n} 통과`);
process.exit(bad ? 1 : 0);
