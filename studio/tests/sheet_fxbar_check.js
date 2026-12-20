// 시트 수식 입력줄 펼치기 · 접기 · 높이(sheetfxbar.js - 화면 미연결 · 가짜 DOM).  node sheet_fxbar_check.js
// 순수 계산(줄 수 ↔ 높이 · 끌기 맞춤 · 키 한 줄 · 저장 값 읽기/쓰기 · 접힘 1줄 · 휠 한 줄) + 연결(쉐브론 · Ctrl+Shift+U · 기억) + 마크업 · 배선 정적 판정
const fs = require("fs"), path = require("path"), vm = require("vm");
const dir = path.join(__dirname, "..");
let n = 0, bad = 0;
const eq = (name, got, want) => { n++; const ok = JSON.stringify(got) === JSON.stringify(want); if (!ok) bad++; console.log(`${ok ? "PASS" : "FAIL"} ${name}${ok ? "" : " :: " + JSON.stringify(got) + " != " + JSON.stringify(want)}`); };
const src = fs.readFileSync(path.join(dir, "sheetfxbar.js"), "utf8");

// ---------------------------------------------------------------- 1. 순수 계산
{
  const ctx = { globalThis: null }; ctx.globalThis = ctx; vm.createContext(ctx); vm.runInContext(src, ctx);
  const M = ctx.NexaFxBar.math, LH = 17, PAD = 8;
  eq("높이 - 1줄 = 25px(전의 input 과 같다) · 3줄 · 0 이하는 1줄", [M.height(1, LH, PAD), M.height(3, LH, PAD), M.height(0, LH, PAD)], [25, 59, 25]);
  eq("최대 줄 수 - 화면 절반 · 아주 작은 화면도 1줄", [M.maxRows(1000, LH, PAD), M.maxRows(20, LH, PAD), M.maxRows(0, LH, PAD)], [28, 1, 1]);
  eq("끌기 맞춤 - 가까운 줄 · 최소 1 · 최대", [M.snap(59, LH, PAD, 10), M.snap(67, LH, PAD, 10), M.snap(68, LH, PAD, 10), M.snap(5, LH, PAD, 10), M.snap(999, LH, PAD, 10)], [3, 3, 4, 1, 10]);
  eq("키 - ↑ 한 줄 줄임 · ↓ 늘림 · 1/최대에서 멈춤 · Home/End · 다른 키 null", [M.key("ArrowUp", 3, 10), M.key("ArrowDown", 3, 10), M.key("ArrowUp", 1, 10), M.key("ArrowDown", 10, 10), M.key("Home", 5, 10), M.key("End", 5, 10), M.key("ArrowLeft", 3, 10)], [2, 4, 1, 10, 1, 10, null]);
  eq("저장 읽기 - 없음 · 깨짐 · 숫자 아님 = 기본(접힘 3줄)", [M.read(null), M.read("{bad"), M.read("7"), M.read('{"open":"yes","rows":"x"}')].map((o) => [o.open, o.rows]), [[false, 3], [false, 3], [false, 3], [false, 3]]);
  eq("저장 읽기 - 값 · 반올림 · 0 은 기본 · 너무 크면 99", [M.read('{"open":true,"rows":5}'), M.read('{"open":true,"rows":4.6}'), M.read('{"open":false,"rows":0}'), M.read('{"open":true,"rows":500}')].map((o) => [o.open, o.rows]), [[true, 5], [true, 5], [false, 3], [true, 99]]);
  eq("저장 쓰기 → 읽기 왕복", [M.read(M.write({ open: true, rows: 6 })), M.read(M.write({ open: false, rows: -2 }))].map((o) => [o.open, o.rows]), [[true, 6], [false, 3]]);
  eq("보일 줄 - 접힘 1 · 펼침 = 줄 수 · 화면 최대로 자름", [M.shown({ open: false, rows: 5 }, 10), M.shown({ open: true, rows: 5 }, 10), M.shown({ open: true, rows: 50 }, 7)], [1, 5, 7]);
  eq("폭이 줄어 줄 수가 바뀐 뒤 scrollTop 범위 맞춤", [M.clampTop(80, 76, 25), M.clampTop(20, 76, 25), M.clampTop(30, 25, 25), M.clampTop(-5, 76, 25)], [51, 20, 0, 0]);
  eq("접힌 1줄 휠 - 한 줄씩 · 줄 경계 · 0 ~ 내용 끝", [M.wheel(0, 100, LH, 76, 25), M.wheel(17, 100, LH, 76, 25), M.wheel(51, 100, LH, 76, 25), M.wheel(17, -3, LH, 76, 25), M.wheel(0, -100, LH, 76, 25), M.wheel(0, 100, LH, 25, 25), M.wheel(10, 0, LH, 76, 25)], [17, 34, 51, 0, 0, 0, 17]);
}

// ---------------------------------------------------------------- 2. 연결(가짜 DOM) - 쉐브론 · 단축키 · 기억 · 끌기 띠
{
  const store = {}, wl = {}, layouts = [];
  const el = (id) => {
    const ls = {}, cls = new Set(), attrs = {};
    return { id, style: {}, hidden: false, textContent: "", title: "", scrollTop: 0, scrollHeight: 25, clientHeight: 25, offsetHeight: 25,
      classList: { toggle: (c, v) => (v ? cls.add(c) : cls.delete(c)), contains: (c) => cls.has(c), add: (c) => cls.add(c) },
      setAttribute: (k, v) => { attrs[k] = String(v); }, getAttribute: (k) => attrs[k], attrs,
      addEventListener: (t, f) => { (ls[t] = ls[t] || []).push(f); }, fire: (t, e) => (ls[t] || []).forEach((f) => f(e)),
      closest: () => null, focus() { win.document.activeElement = this; } };
  };
  const inp = el("fxIn"), bar = el("fbar"), tog = el("fxTog"), sp = el("fxSplit"), center = el("center");
  inp.closest = (s) => (s === "#center" ? center : null);
  const win = {
    innerHeight: 1000, localStorage: { getItem: (k) => (k in store ? store[k] : null), setItem: (k, v) => { store[k] = String(v); } },
    getComputedStyle: () => ({ lineHeight: "17px", paddingTop: "3px", paddingBottom: "3px", borderTopWidth: "1px", borderBottomWidth: "1px" }),
    addEventListener: (t, f) => { (wl[t] = wl[t] || []).push(f); }, document: { activeElement: null, body: {}, documentElement: {} },
    NexaSide: { resizer: (o) => { win.rz = o; return {}; } },  // 공용 크기 띠 - 받은 설정만 본다(끌기 자체는 pane_resize_check)
  };
  win.globalThis = win; win.window = win;
  store["nexa-sheet-fxbar"] = '{"open":true,"rows":4}';
  vm.createContext(win); vm.runInContext(src.replace(/typeof window !== "undefined" \? window : globalThis/, "window"), win);
  const api = win.NexaFxBar.bind({ input: inp, bar, toggle: tog, split: sp, onLayout: (live) => layouts.push(live) });
  eq("기억한 펼침 4줄로 시작 - 높이 · 표지 · ▴ · aria-expanded · 띠 보임", [inp.style.height, bar.classList.contains("fxOpen"), tog.textContent, tog.attrs["aria-expanded"], sp.hidden, api.rows()], ["76px", true, "▴", "true", false, 4]);
  tog.fire("click", {});
  eq("쉐브론 누름 = 접기 - 1줄 · ▾ · 띠 숨김 · 기억(줄 수 그대로)", [inp.style.height, tog.textContent, tog.attrs["aria-expanded"], sp.hidden, JSON.parse(store["nexa-sheet-fxbar"])], ["25px", "▾", "false", true, { open: false, rows: 4 }]);
  let prevented = 0;
  const key = (o) => (wl.keydown || []).forEach((f) => f(Object.assign({ isComposing: false, ctrlKey: false, metaKey: false, shiftKey: false, altKey: false, key: "", code: "", target: inp, preventDefault: () => prevented++, stopPropagation: () => {}, stopImmediatePropagation: () => {} }, o)));
  key({ ctrlKey: true, shiftKey: true, key: "U", code: "KeyU" });
  eq("Ctrl+Shift+U = 펼치기(입력줄에서)", [inp.style.height, api.open(), prevented], ["76px", true, 1]);
  key({ ctrlKey: true, shiftKey: false, key: "u", code: "KeyU" });
  eq("Ctrl+U(밑줄)는 건드리지 않는다", [api.open(), prevented], [true, 1]);
  key({ ctrlKey: true, shiftKey: true, key: "U", code: "KeyU", target: { closest: () => null } });
  eq("시트 가운데 밖(옆 패널 등)의 Ctrl+Shift+U 는 그대로", [api.open(), prevented], [true, 1]);
  key({ key: "ArrowDown", target: sp });
  eq("띠에 초점 · ↓ = 한 줄 늘림 · 기억", [inp.style.height, JSON.parse(store["nexa-sheet-fxbar"]).rows], ["93px", 5]);
  eq("공용 크기 띠 - 가로 띠 · 아래로 끌면 커짐 · 최소 1줄 높이 · 줄 수 기억 키와 다른 px 키", [win.rz.axis, win.rz.dir, win.rz.handle === sp, win.rz.min, win.rz.key], ["y", 1, true, 25, "nexa-sheet-fxbar-px"]);
  win.rz.onResize(130, { live: true, by: "drag" });
  eq("끄는 중 - 가까운 줄로 맞춤(130px → 7줄) · 기억은 놓을 때", [inp.style.height, JSON.parse(store["nexa-sheet-fxbar"]).rows], ["127px", 5]);
  win.rz.onResize(130, { live: false, by: "drag" });
  eq("놓음 - 기억", JSON.parse(store["nexa-sheet-fxbar"]), { open: true, rows: 7 });
  win.rz.onResize(0, { live: false, by: "reset" });
  eq("두 번 누름 = 3줄", [inp.style.height, JSON.parse(store["nexa-sheet-fxbar"]).rows], ["59px", 3]);
  key({ key: "Home", target: sp });
  eq("띠 Home = 1줄(펼친 채)", [inp.style.height, api.open()], ["25px", true]);
  win.innerHeight = 100; api.setOpen(true); api.setOpen(true);
  key({ key: "End", target: sp });
  eq("작은 화면 - End = 최대(화면 절반) · 보일 줄도 최대로 자름", [api.rows(), inp.style.height], [2, "42px"]);
  api.setOpen(false);
  inp.scrollHeight = 76; let pd = 0;
  inp.fire("wheel", { deltaY: 120, preventDefault: () => pd++ });
  eq("접힌 1줄에서 휠 = 한 줄 아래로", [inp.scrollTop, pd], [17, 1]);
  api.setOpen(true); inp.scrollTop = 0; inp.fire("wheel", { deltaY: 120, preventDefault: () => pd++ });
  eq("펼침에서는 휠을 막지 않는다(스크롤 막대 · 기본 스크롤)", [inp.scrollTop, pd], [0, 1]);
  eq("높이가 바뀔 때마다 격자 다시 맞춤(onLayout) 부름", layouts.length >= 5, true);
  // PG-199 - 줄 수 띠의 aria 값 = 줄 수(공용 띠의 px 를 덮는다) · 띠에 초점을 둔 채 접으면 초점은 쉐브론으로
  eq("띠 aria - role 은 공용 띠가 · 값 = 지금 줄 수 · 최소 1 · 최대 = 화면 최대 줄", [sp.attrs["aria-valuenow"], sp.attrs["aria-valuemin"], sp.attrs["aria-valuemax"]], ["2", "1", "2"]);
  win.innerHeight = 1000; api.apply(false);
  eq("화면이 커지면 최대 줄도 다시(값은 기억한 줄 수)", [sp.attrs["aria-valuenow"], sp.attrs["aria-valuemax"]], ["2", "28"]);
  key({ key: "ArrowDown", target: sp });
  eq("띠 ↓ 뒤 aria-valuenow = 3(줄)", sp.attrs["aria-valuenow"], "3");
  sp.setAttribute("aria-valuenow", "59"); sp.fire("focus", {});
  eq("초점을 받을 때 공용 띠가 적은 px 를 줄 수로 다시 덮음", sp.attrs["aria-valuenow"], "3");
  sp.closest = (s) => (s === "#center" ? center : null); win.document.activeElement = sp;
  key({ ctrlKey: true, shiftKey: true, key: "U", code: "KeyU", target: sp });
  eq("띠에 초점을 둔 채 Ctrl+Shift+U 로 접음 - 띠 숨김 · 초점은 쉐브론으로", [api.open(), sp.hidden, win.document.activeElement === tog], [false, true, true]);
  tog.closest = sp.closest; key({ ctrlKey: true, shiftKey: true, key: "U", code: "KeyU", target: tog });
  eq("쉐브론에 초점 · Ctrl+Shift+U = 다시 펼침(초점은 쉐브론 그대로)", [api.open(), sp.hidden, win.document.activeElement === tog, tog.attrs["aria-expanded"]], [true, false, true, "true"]);
}

// ---------------------------------------------------------------- 3. 마크업 · 배선(정적)
{
  const html = fs.readFileSync(path.join(dir, "sheet.html"), "utf8"), js = fs.readFileSync(path.join(dir, "sheet.js"), "utf8");
  eq("입력줄 = textarea#fxIn(여러 줄) · 쉐브론 #fxTog(.ib · aria-expanded · aria-controls) · 띠 #fxSplit(처음 숨김)", [
    /<textarea id="fxIn" rows="1"/.test(html), /<input id="fxIn"/.test(html), /<button type="button" class="ib" id="fxTog" aria-controls="fxIn" aria-expanded="false"/.test(html), /<div id="fxSplit"[^>]* hidden><\/div>/.test(html)], [true, false, true, true]);
  eq("CSS - 한 줄 25px · 줄 17px · 손으로 크기 바꾸기 없음 · 펼침만 스크롤 막대 · 거울도 같은 줄바꿈", [
    /#fxIn \{[^}]*height: 25px;[^}]*resize: none;[^}]*white-space: pre-wrap;[^}]*font: 13px\/17px/.test(html), /#fbar\.fxOpen #fxIn \{ overflow-y: auto; \}/.test(html), /#fxHl \{ white-space: pre-wrap;/.test(html)], [true, true, true]);
  eq("불러오는 순서 - nexa-side.js → sheetfxbar.js → sheet.js", (() => { const a = html.indexOf('src="nexa-side.js"'), b = html.indexOf('src="sheetfxbar.js"'), c = html.indexOf('src="sheet.js"'); return a > 0 && a < b && b < c; })(), true);
  eq("sheet.js - init 에서 연결 · 높이가 바뀌면 거울 · 가상 스크롤 · 틀 고정 다시", /NexaFxBar\.bind\(\{ input: fx, bar: \$\("#fbar"\), toggle: \$\("#fxTog"\), split: \$\("#fxSplit"\), onLayout: \(\) => \{ fmlHl\(\); onGridScroll\(\); fzRecheck\(\); \}, onBox: fmlHl \}\)/.test(js), true);
  eq("sheetfxbar.js - 입력줄 ResizeObserver → onBox(한 프레임에 한 번) · 콜백에서 높이 안 바꿈", (() => { const a = src.indexOf("new root.ResizeObserver("), b = src.indexOf("}).observe(inp);", a), body = src.slice(a, b); return a > 0 && b > a && /requestAnimationFrame/.test(body) && /o\.onBox\(\)/.test(body) && !/style\.height|apply\(/.test(body); })(), true);
  eq("sheet.js - 입력줄 Alt+Enter = 줄바꿈 넣기(Enter 확정보다 먼저)", (() => { const a = js.indexOf('if (e.key === "Enter" && e.altKey) { e.preventDefault(); if (!document.execCommand("insertText", false, "\\n"))'), b = js.indexOf('if (e.key === "Enter" || e.key === "Tab") {\n        e.preventDefault(); const v = fx.value'); return a > 0 && a < b; })(), true);
  eq("sheet.js - 칸을 바꿔 고르면 입력줄 스크롤 맨 위 · 거울 세로 스크롤 따라감", [/fx\.value = rawText\(sh, key\(S\.cur\.r, S\.cur\.c\)\); fx\.scrollTop = 0;/.test(js), /h\.scrollTop = fx\.scrollTop/.test(js)], [true, true]);
  // PG-199 - Tab 으로 쉐브론 · 줄 수 띠에 닿게: 마크업 차례 이름 칸 → 쉐브론 → 띠 → 입력줄(입력줄의 Tab 은 칸 확정 · 이동) · 보이는 자리는 order 로 오른쪽 끝 · 키보드 초점 테두리
  eq("초점 차례 - nameBox < fxTog < fxSplit < fxWrap(fxIn) · 쉐브론 order 1 · focus-visible 테두리 · 띠 aria-label", [
    (() => { const a = html.indexOf('<input id="nameBox"'), b = html.indexOf('id="fxTog"'), c = html.indexOf('<div id="fxSplit"'), d = html.indexOf('<span id="fxWrap">'); return a > 0 && a < b && b < c && c < d; })(),
    /#fxTog \{[^}]*order: 1;/.test(html), /#fxTog:focus-visible \{ outline: 2px solid var\(--p\);/.test(html), /<div id="fxSplit"[^>]* aria-label="수식 입력줄 높이\(줄 수\)"/.test(html), /tabindex="-1"[^>]*id="fxTog"|id="fxTog"[^>]*tabindex="-1"/.test(html)], [true, true, true, true, false]);
  eq("입력줄 Tab · Shift+Tab = 칸 확정 · 이동 그대로(preventDefault)", /if \(e\.key === "Enter" \|\| e\.key === "Tab"\) \{\s*e\.preventDefault\(\);/.test(js), true);
  eq("PG-199 ③ - 그림 · 도형을 고른 채 입력줄에 들어오면 선택을 푼다(입력줄 화살표 = 글자 이동 · 돌아온 뒤 화살표 = 칸)", /fx\.addEventListener\("focus", \(\) => \{ if \(S\.drawSel\) \{ S\.drawSel = null; markDrawings\(\); renderReqTarget\(\); \}/.test(js), true);
  eq("en 사전 - 띠 이름", /"수식 입력줄 높이\(줄 수\)": "Formula bar height \(lines\)"/.test(fs.readFileSync(path.join(dir, "i18n", "en.js"), "utf8")), true);
  eq("단축키 도움말 - 수식 입력줄 줄(Ctrl+Shift+U · Alt+Enter)", /\["수식 입력줄", "<kbd>Ctrl<\/kbd>\+<kbd>Shift<\/kbd>\+<kbd>U<\/kbd> 펼치기\/접기/.test(js), true);
}

console.log(`\n${n - bad}/${n} 통과`);
process.exit(bad ? 1 : 0);
