// 도구줄 넘침 우선순위 시험 - 공용 NexaShell.planOverflow(nexa-shell.js) - 화면 · 서버 없이 node 로(PG-194).
// 순수 계산(다 들어감 · 낮은 것부터 · 같으면 뒤에서부터 · 되넣기 · 구분선 정리 · 안 보이는 것) + 페이지 도구줄 정적 확인(단위마다 data-prio)
// + 시트 · 슬라이드 도구줄에는 data-prio 가 없다(끝에서부터 넘기는 지금 동작 그대로)
// node studio/tests/toolbar_prio_check.js
const fs = require("fs"), path = require("path"), vm = require("vm"), dir = path.join(__dirname, "..");
let n = 0, bad = 0;
const J = JSON.stringify;
const eq = (name, got, want) => { n++; const ok = J(got) === J(want); if (!ok) bad++; console.log(`${ok ? "PASS" : "FAIL"} ${name}${ok ? "" : " :: " + J(got) + " ≠ " + J(want)}`); };

const ctx = vm.createContext({ console });
vm.runInContext(fs.readFileSync(path.join(dir, "nexa-shell.js"), "utf8"), ctx);
const P = ctx.NexaShell.planOverflow;
eq("내보냄 - NexaShell.planOverflow 가 함수", typeof P, "function");

// ---------------------------------------------------------------- 1. 순수 계산
const it = (w, prio, sep) => ({ w, prio, sep: !!sep });
eq("다 들어가면 아무것도 숨기지 않음", J(P([it(30, 1), it(30, 9), it(30, 5)], 98, 4, 30)), J([]));
eq("딱 맞음(간격 포함) - 숨기지 않음", J(P([it(30, 1), it(30, 9), it(30, 5)], 98, 4, 30)), J([]));
// 가용 100 · ⋯ 30 · 간격 4 → 자리 66 = 30 두 개(30+4+30=64)
eq("우선순위 낮은 것부터 숨김(가운데 것도)", J(P([it(30, 9), it(30, 1), it(30, 5), it(30, 8)], 100, 4, 30)), J([1, 2]));
eq("같은 우선순위면 뒤에서부터", J(P([it(30, 5), it(30, 5), it(30, 5), it(30, 5)], 100, 4, 30)), J([2, 3]));
eq("우선순위 없음 = 0(가장 먼저)", J(P([it(30, 2), it(30), it(30, 3)], 80, 4, 30)), J([0, 1]));
// 되넣기: 낮은 것(작음)을 숨겼는데 그다음(큼)도 숨겨야 맞으면, 큰 것을 뺀 자리에 작은 것을 되넣는다
eq("되넣기 - 큰 것을 숨긴 뒤 남은 자리에 앞서 숨긴 작은 것", J(P([it(30, 1), it(100, 2), it(150, 9)], 220, 4, 30)), J([1]));
eq("되넣기 - 자리가 없으면 그대로 숨김", J(P([it(60, 1), it(100, 2), it(150, 9)], 220, 4, 30)), J([0, 1]));
// 구분선 - 양옆에 남은 것이 있을 때만
const bar = [it(30, 1), it(1, 0, 1), it(30, 9), it(1, 0, 1), it(30, 2), it(30, 2), it(1, 0, 1), it(30, 8)];
eq("구분선 - 맨 앞이 된 구분선 · 연달아 남는 구분선은 숨김", J(P(bar, 120, 4, 30)), J([0, 1, 4, 5, 6]));
eq("구분선 - 양옆이 남으면 남김", J(P(bar, 150, 4, 30)), J([0, 1, 5]));
eq("구분선 너비도 자리에 셈(구분선이 빠져 들어가는 경우)", J(P([it(40, 9), it(9, 0, 1), it(40, 1), it(9, 0, 1), it(40, 8)], 131, 4, 30)), J([2, 3]));
eq("구분선 너비 - 1px 모자라면 더 숨김", J(P([it(40, 9), it(9, 0, 1), it(40, 1), it(9, 0, 1), it(40, 8)], 130, 4, 30)), J([1, 2, 3, 4]));
eq("안 보이는 것(w 0)은 건드리지 않음", J(P([it(30, 9), it(0, 1), it(30, 1), it(30, 8)], 95, 4, 20)), J([2]));
eq("하나도 안 들어가면 모두 숨김", J(P([it(80, 9), it(80, 8)], 60, 4, 30)), J([0, 1]));
eq("간격 없음(gap 0) · ⋯ 너비 없음", J(P([it(50, 1), it(50, 2), it(50, 3)], 120)), J([0]));
eq("가운데서 빼도 결과는 오름차순 번호(같은 우선순위는 뒤의 것부터)", J(P([it(20, 3), it(20, 1), it(20, 2), it(20, 1), it(20, 9)], 80, 0, 20)), J([1, 3]));

// ---------------------------------------------------------------- 2. 페이지 도구줄 - 1384px 창(가운데 766 - 레일 226 · 옆 패널 392) 가늠
//   너비는 가늠값(글꼴에 따라 몇 px 다르다) - 서식 핵심(글꼴 · 크기 · B/I/U … 글자색 · 형광 · 정렬)이 남고 삽입류가 먼저 숨는지만 본다
{
  const units = [
    ["undo", 30, 6], ["redo", 30, 6], ["sep", 9], ["style", 96, 7], ["font", 130, 8], ["size", 82, 9], ["sep", 9], ["marks", 300, 10],
    ["link", 30, 5], ["fn", 40, 3], ["endnote", 40, 3], ["gloss", 66, 1], ["ruby", 40, 1], ["clear", 30, 5], ["sep", 9], ["shade", 30, 4],
    ["al", 30, 8], ["ac", 30, 8], ["ar", 30, 8], ["aj", 30, 7], ["line", 70, 5], ["sep", 9], ["bullet", 30, 7], ["number", 30, 7], ["check", 30, 4],
    ["outdent", 30, 6], ["indent", 30, 6], ["sep", 9], ["table", 30, 4], ["image", 40, 4], ["inImage", 0], ["shape", 40, 2], ["break", 66, 2], ["cols", 30, 2], ["setup", 56, 1], ["find", 40, 1],
  ];
  const spec = units.map(([k, w, p]) => ({ w, prio: p, sep: k === "sep" }));
  const shown = (avail) => { const h = new Set(P(spec, avail, 4, 30)); return units.filter((u, i) => u[1] > 0 && !h.has(i) && u[0] !== "sep").map((u) => u[0]); };
  const core = ["font", "size", "marks", "al", "ac", "ar", "aj"];
  const at742 = shown(742);
  eq("1384px(안쪽 742) - 서식 핵심이 모두 보임", core.every((k) => at742.includes(k)), true);
  eq("1384px - 삽입류 · 쪽 설정 · 찾기는 숨김", ["table", "image", "shape", "break", "cols", "setup", "find", "gloss", "ruby", "fn", "endnote"].some((k) => at742.includes(k)), false);
  const at358 = shown(358);
  eq("1000px(안쪽 358) - 글자 서식 묶음(10)이 남고 낮은 것만 빈자리에", at358.includes("marks"), true);
  eq("1000px - 글자 서식이 숨은 채 글꼴이 보이는 일 없음", !at358.includes("marks") && at358.includes("font"), false);
  const wide = shown(1100);
  eq("넓은 창(1100) - 스타일 · 실행 취소 · 글머리/번호도 보임", ["style", "undo", "redo", "bullet", "number"].every((k) => wide.includes(k)), true);
  eq("넓은 창 - 화면 순서 그대로", J(wide), J(units.map((u) => u[0]).filter((k) => wide.includes(k))));
  const narrow = shown(440);
  eq("좁은 창(440) - 가장 높은 우선순위(글자 서식 · 크기)는 남음", ["size", "marks"].every((k) => narrow.includes(k)), true);
}

// ---------------------------------------------------------------- 3. 정적 확인
{
  const html = fs.readFileSync(path.join(dir, "page.html"), "utf8");
  const tools = (html.match(/<div id="tools">([\s\S]*?)\n<\/div>/) || [])[1] || "";
  const lines = tools.split("\n").map((s) => s.trim()).filter((s) => /^<(button|select|span)/.test(s));
  const noPrio = lines.filter((s) => !/data-prio="\d+"/.test(s) && !/class="sep"/.test(s));
  eq("페이지 #tools - 구분선 · 나중에 바뀌는 자리표(크기 · 정렬) 말고는 모두 data-prio", J(noPrio.map((s) => (s.match(/id="(\w+)"/) || [])[1])), J(["selSize", "fmtAlign"]));
  const pjs = fs.readFileSync(path.join(dir, "page.js"), "utf8");
  eq("page.js - 정렬 단추에 data-prio 8(양쪽 맞춤 7 - 1384px 에서 먼저 숨김)", /b\.dataset\.prio = b\.dataset\.align === "justify" \? "7" : "8";/.test(pjs), true);
  eq("page.js - 자리표를 바꾸기 전에 ⋯ 창에서 제자리로(unpopMore)", /unpopMore\(fa\)/.test(pjs) && /unpopMore\(ss\)/.test(pjs), true);
  eq("page.js - 크기 칸(.nx-size)에 data-prio 9", /closest\("\.nx-size"\)\.dataset\.prio = "9"/.test(pjs), true);
  for (const f of ["sheet.html", "sheet.js", "studio.html", "studio.js", "render.js"]) {
    const p = path.join(dir, f); if (!fs.existsSync(p)) continue;
    eq(`${f} - data-prio 없음(끝에서부터 넘기는 지금 동작 그대로)`, /data-prio|dataset\.prio/.test(fs.readFileSync(p, "utf8")), false);
  }
  const sh = fs.readFileSync(path.join(dir, "nexa-shell.js"), "utf8");
  eq("nexa-shell.js - data-prio 가 없을 때의 끝에서부터 계산이 남아 있음", sh.includes("for (const n of items.slice(cut)) pop.appendChild(n);"), true);
}

// ---------------------------------------------------------------- 4. 배선 - 가짜 화면(왼쪽부터 한 줄로 놓는 배치)에서 overflowBar 의 옮기기 · 되돌리기
//   data-prio 없는 도구줄 = 끝에서부터(지금 동작) · 있는 도구줄 = 낮은 것부터 + 넓히면 원래 자리로 · 좁히고 넓혀도 순서가 그대로
function fakeBar(W, G, units) {
  class N {
    constructor(type, id) { this.nodeType = type; this.id = id; this.childNodes = []; this.parentNode = null; this.hidden = false; this.dataset = {}; this.style = {}; this.w = 0; this.cls = new Set(); const s = this.cls; this.classList = { add: (...a) => a.forEach((x) => s.add(x)), remove: (...a) => a.forEach((x) => s.delete(x)), contains: (x) => s.has(x), toggle: (x, v) => { if (v === undefined ? !s.has(x) : v) s.add(x); else s.delete(x); } }; }
    get children() { return this.childNodes.filter((c) => c.nodeType === 1); }
    get firstChild() { return this.childNodes[0] || null; }
    get nextSibling() { const p = this.parentNode; if (!p) return null; return p.childNodes[p.childNodes.indexOf(this) + 1] || null; }
    set className(v) { for (const c of String(v).split(/\s+/)) if (c) this.cls.add(c); }
    detach() { if (this.parentNode) { const a = this.parentNode.childNodes; a.splice(a.indexOf(this), 1); this.parentNode = null; } }
    insertBefore(n, ref) { n.detach(); const a = this.childNodes, i = ref ? a.indexOf(ref) : -1; if (i < 0) a.push(n); else a.splice(i, 0, n); n.parentNode = this; return n; }
    appendChild(n) { return this.insertBefore(n, null); }
    replaceChild(n, old) { this.insertBefore(n, old); old.detach(); return old; }
    replaceChildren() { for (const c of [...this.childNodes]) c.detach(); }
    contains(x) { for (let p = x; p; p = p.parentNode) if (p === this) return true; return false; }
    setAttribute() {} addEventListener() {}
    getBoundingClientRect() {
      if (this === bar) return { left: 0, right: W, width: W };
      if (this.parentNode !== bar || this.hidden) return { left: 0, right: 0, width: this.hidden ? 0 : this.w };
      let x = 0, first = true;
      for (const c of bar.children) { if (c.hidden || c.cls.has("nx-morepop")) continue; if (!first) x += G; first = false; if (c === this) return { left: x, right: x + c.w, width: c.w }; x += c.w; }
      return { left: 0, right: 0, width: 0 };
    }
  }
  let raf = null, made = 0;
  const doc = { createElement: () => { const e = new N(1); if (++made === 1) e.w = 30; return e; }, createComment: () => new N(8), addEventListener() {}, querySelectorAll: () => [bar] };  /* 처음 만드는 것 = ⋯ 단추(너비 30) */
  const bar = new N(1, "tools"); bar.clientWidth = W;
  for (const [id, w, prio, sep] of units) { const e = new N(1, id); e.w = w; if (prio !== undefined && prio !== null) e.dataset.prio = String(prio); if (sep) e.cls.add("sep"); bar.appendChild(e); }
  const win = { innerWidth: 2000, addEventListener() {}, requestAnimationFrame: (f) => { raf = f; return 1; } };
  win.getComputedStyle = (n) => (n === bar ? { columnGap: String(G), paddingLeft: "0", paddingRight: "0" } : { display: n.hidden ? "none" : "block", marginLeft: "0", marginRight: "0" });
  const c2 = vm.createContext({ window: win, document: doc, getComputedStyle: win.getComputedStyle, requestAnimationFrame: win.requestAnimationFrame, console });
  vm.runInContext(fs.readFileSync(path.join(dir, "nexa-shell.js"), "utf8"), c2);
  win.NexaShell.create({});
  raf();
  const more = bar.children.find((c) => c.cls.has("nx-more")), pop = bar.children.find((c) => c.cls.has("nx-morepop"));
  return {
    bar, more,
    vis: () => bar.children.filter((c) => c !== more && c !== pop).map((c) => c.id),
    hid: () => pop.children.map((c) => c.id),
    resize: (w) => { W = w; bar.clientWidth = w; bar._nxOvLayout(); },
  };
}
{
  const U = [["a", 30], ["b", 30], ["s1", 1, null, true], ["c", 30], ["d", 30], ["e", 30]];
  const L = fakeBar(130, 4, U);
  eq("data-prio 없음 - 끝에서부터 넘김(지금 동작)", J([L.vis(), L.hid()]), J([["a", "b", "s1"], ["c", "d", "e"]]));
  L.resize(500);
  eq("data-prio 없음 - 넓히면 모두 제자리", J([L.vis(), L.hid(), L.more.hidden]), J([["a", "b", "s1", "c", "d", "e"], [], true]));
}
{
  const U = [["undo", 30, 6], ["s1", 1, null, true], ["font", 60, 8], ["size", 40, 9], ["s2", 1, null, true], ["marks", 80, 9], ["fn", 30, 3], ["s3", 1, null, true], ["al", 30, 8], ["table", 30, 4], ["find", 30, 1]];
  const L = fakeBar(300, 4, U);
  eq("data-prio - 낮은 것부터 ⋯ 로(서식 핵심은 남음 · 남은 자리에 표를 되넣음)", J(L.vis()), J(["font", "size", "s2", "marks", "s3", "al", "table"]));
  eq("data-prio - ⋯ 창 안도 화면 순서", J(L.hid()), J(["undo", "s1", "fn", "find"]));
  eq("data-prio - ⋯ 단추가 도구줄 안쪽 끝을 넘지 않음", L.more.getBoundingClientRect().right <= 300, true);
  L.resize(1000);
  eq("data-prio - 넓히면 모두 원래 자리(표지 자리로)", J([L.vis(), L.hid(), L.more.hidden]), J([U.map((u) => u[0]), [], true]));
  eq("data-prio - 표지(주석 노드)가 남지 않음", L.bar.childNodes.filter((c) => c.nodeType === 8).length, 0);
  L.resize(250); L.resize(380); L.resize(160); L.resize(1000);
  eq("data-prio - 좁히고 넓히기를 거듭해도 전체 순서 그대로", J(L.vis()), J(U.map((u) => u[0])));
  L.resize(300);
  eq("data-prio - 같은 너비면 같은 결과", J(L.vis()), J(["font", "size", "s2", "marks", "s3", "al", "table"]));
}

console.log(`\n${n - bad}/${n} 통과`);
process.exit(bad ? 1 : 0);
