// 페이지 쪽 나눔 계산(page-flow.js 의 plan) 시험 - PG-102. 화면(빈 자리 끼우기)은 page_ui_test.py 가 본다.
//   node page_flow_check.js
const path = require("path");
const F = require(path.join(__dirname, "..", "page-flow.js"));
let fail = 0, n = 0;
function check(name, ok, detail) { n++; if (!ok) fail++; console.log(`${ok ? "PASS" : "FAIL"} ${name}${ok ? "" : " :: " + detail}`); }
const J = (x) => JSON.stringify(x);
const H = 1000, G = 200;  // 쪽 본문 1000, 본문 사이 200 → 쪽 시작 0 · 1200 · 2400
/** 높이 목록 → 이어 붙인 블록들 */
function stack(list) { let y = 0; return list.map((x, i) => { const h = typeof x === "number" ? x : x.h; const it = { id: "b" + i, kind: "obj", ...(typeof x === "number" ? {} : x), top: y, bottom: y + h }; delete it.h; y += h; return it; }); }
const lines = (it, count, lh) => Array.from({ length: count }, (_, i) => ({ top: it.top + i * lh + 2, bottom: it.top + (i + 1) * lh - 2 }));
const brief = (r) => r.breaks.map((b) => `${b.id}:${b.type}${b.line !== undefined ? "@" + b.line : ""}${b.row !== undefined ? "@" + b.row : ""}:${Math.round(b.h)}`).join(" ");

{ const r = F.plan(stack([300, 300, 300]), H, G); check("1 한 쪽에 다 들어간다 - 빈 자리 없음 · 1쪽", r.breaks.length === 0 && r.pages === 1, J(r)); }
{ const r = F.plan([], H, G); check("2 빈 문서 - 1쪽", r.breaks.length === 0 && r.pages === 1, J(r)); }
{ const r = F.plan(stack([600, 600, 300]), H, G);  // 둘째가 넘친다 → 통째 다음 쪽(600 → 1200)
  check("3 넘치는 블록은 다음 쪽 머리로 - push 600 · 2쪽", brief(r) === "b1:push:600" && r.pages === 2, brief(r) + " p" + r.pages); }
{ const r = F.plan(stack([600, 600, 600, 600]), H, G);  // 600 | 600 | 600 | 600 → 쪽마다 하나
  check("4 연달아 넘친다 - 쪽마다 밀기(앞의 밀림을 반영)", brief(r) === "b1:push:600 b2:push:600 b3:push:600" && r.pages === 4, brief(r) + " p" + r.pages); }
{ const r = F.plan(stack([400, 400, 200]), H, G); check("5 쪽을 꼭 채운다(1000) - 넘침 아님", r.breaks.length === 0 && r.pages === 1, brief(r)); }
{ const items = stack([300, { h: 0, kind: "break" }, 300]); const r = F.plan(items, H, G);
  check("6 쪽 나누기 블록 - 다음 블록이 다음 쪽 머리(300 → 1200)", brief(r) === "b2:push:900" && r.pages === 2, brief(r) + " p" + r.pages); }
{ const items = stack([{ h: 0, kind: "break" }, 300]); const r = F.plan(items, H, G);
  check("7 맨 앞의 쪽 나누기 - 빈 첫 쪽", brief(r) === "b1:push:1200" && r.pages === 2, brief(r)); }
{ // 문단 나누기: 800 뒤에 줄 10개(줄 50) 문단 → 4줄(800~1000)까지 이 쪽, 5번째 줄부터 다음 쪽
  const items = stack([800, { h: 500, kind: "p" }]); const r = F.plan(items, H, G, (it) => lines(it, 10, 50));
  check("8 문단을 줄 사이에서 나눈다 - 4줄 뒤(줄 경계 1000 → 1200)", brief(r) === "b1:split@4:200" && r.pages === 2, brief(r)); }
{ // 외톨이 첫 줄: 940 뒤 문단 → 첫 줄 하나만 들어간다 → 문단째 다음 쪽
  const items = stack([940, { h: 500, kind: "p" }]); const r = F.plan(items, H, G, (it) => lines(it, 10, 50));
  check("9 첫 줄만 남으면 문단째 다음 쪽으로", brief(r) === "b1:push:260" && r.pages === 2, brief(r)); }
{ // 외톨이 끝 줄: 600 뒤 줄 9개 문단(450) → 8줄 들어가고 끝 줄만 넘어간다 → 7줄 뒤에서 나눈다
  const items = stack([600, { h: 450, kind: "p" }]); const r = F.plan(items, H, G, (it) => lines(it, 9, 50));
  check("10 끝 줄만 넘어가면 한 줄 더 데려간다 - 7줄 뒤", brief(r) === "b1:split@7:250" && r.pages === 2, brief(r)); }
{ // 쪽보다 긴 문단: 줄 50개(2500) → 20줄마다
  const items = stack([{ h: 2500, kind: "p" }]); const r = F.plan(items, H, G, (it) => lines(it, 50, 50));
  check("11 쪽보다 긴 문단 - 20줄마다 나눈다 · 3쪽", brief(r) === "b0:split@20:200 b0:split@40:200" && r.pages === 3, brief(r) + " p" + r.pages); }
{ const items = stack([900, { h: 300, kind: "p" }, 100]); const r = F.plan(items, H, G, () => []);
  check("12 줄을 잴 수 없는 문단(빈 문단 등) - 통째로 민다", brief(r) === "b1:push:300", brief(r)); }
{ // 표: 700 뒤에 행 6개(행 100) → 3행까지, 4번째 행 앞에 빈 행
  const items = stack([700, { h: 600, kind: "table" }]); const t = items[1]; t.rows = Array.from({ length: 6 }, (_, i) => ({ top: t.top + i * 100, bottom: t.top + (i + 1) * 100, ok: true }));
  const r = F.plan(items, H, G); check("13 표를 행 사이에서 나눈다 - 3행 뒤", brief(r) === "b1:row@3:200" && r.pages === 2, brief(r)); }
{ // 합친 칸이 걸친 행(3번 행 앞은 못 나눔) → 2행 뒤에서
  const items = stack([700, { h: 600, kind: "table" }]); const t = items[1]; t.rows = Array.from({ length: 6 }, (_, i) => ({ top: t.top + i * 100, bottom: t.top + (i + 1) * 100, ok: i !== 3 }));
  const r = F.plan(items, H, G); check("14 합친 칸이 걸친 행 앞에서는 나누지 않는다 - 한 행 앞에서(빈 자리 300)", brief(r) === "b1:row@2:300", brief(r)); }
{ // 첫 행도 안 들어간다 → 표째 다음 쪽
  const items = stack([950, { h: 300, kind: "table" }]); const t = items[1]; t.rows = Array.from({ length: 3 }, (_, i) => ({ top: t.top + i * 100, bottom: t.top + (i + 1) * 100, ok: true }));
  const r = F.plan(items, H, G); check("15 첫 행이 안 들어가면 표째 다음 쪽", brief(r) === "b1:push:250" && r.pages === 2, brief(r)); }
{ // 쪽보다 큰 그림: 쪽 머리에 있으면 그대로 두고(넘침), 다음 블록은 놓인 자리의 쪽에서 이어 간다
  const r = F.plan(stack([1500, 100]), H, G); check("16 쪽보다 큰 블록 - 밀지 않고, 뒤 블록은 끝나지 않는다", r.breaks.length === 0 && r.pages === 2, brief(r) + " p" + r.pages); }
{ // 밀기의 gap = 앞 블록과의 자연 간격(여백 겹침 보정용)
  const items = [{ id: "a", kind: "obj", top: 0, bottom: 600 }, { id: "b", kind: "obj", top: 620, bottom: 1100 }]; const r = F.plan(items, H, G);
  check("17 밀기는 앞 블록과의 간격을 같이 알려 준다(gap 20 · h 580)", r.breaks.length === 1 && r.breaks[0].gap === 20 && r.breaks[0].h === 580, J(r.breaks)); }
{ // 나눈 뒤의 블록들 - 밀림이 쌓인다: 800 + 문단 500(4줄 뒤 나눔 → 뒤 6줄 300 이 1200~1500) + 800 → 1500+800 = 2300 > 2200 → 다음 쪽
  const items = stack([800, { h: 500, kind: "p" }, 800]); const r = F.plan(items, H, G, (it) => lines(it, 10, 50));
  check("18 나눈 문단 뒤의 블록 - 쌓인 밀림으로 다시 계산", brief(r) === "b1:split@4:200 b2:push:900" && r.pages === 3, brief(r) + " p" + r.pages); }
{ // 머리글 행 되풀이: 머리글 30 + 행 100짜리 표 - 다음 쪽은 머리글 자리(30)만큼 덜 들어간다
  const items = stack([700, { h: 1330, kind: "table", headH: 30 }]); const t = items[1];
  t.rows = [{ top: t.top, bottom: t.top + 30, ok: true }, ...Array.from({ length: 13 }, (_, i) => ({ top: t.top + 30 + i * 100, bottom: t.top + 130 + i * 100, ok: i > 0 }))];
  const r = F.plan(items, H, G);  // 첫 쪽: 머리글 + 2행(700+30+200=930) → 3번째 행(색인 3) 앞에서. 둘째 쪽: 머리글 30 + 9행(900) = 930 → 색인 12 앞에서
  check("19 머리글 행 되풀이 - 다음 쪽은 머리글만큼 덜 들어가고 빈 행에 head 를 싣는다", brief(r) === "b1:row@3:270 b1:row@12:270" && r.breaks.every((b) => b.head === 30) && r.pages === 3, brief(r) + " " + J(r.breaks.map((b) => b.head)) + " p" + r.pages); }

{ // 각주: 쪽 1000 중 블록 3개(300) - 둘째에 각주 100(구분선 20) → 본문이 쓸 수 있는 끝 = 880, 셋째(600~900)는 다음 쪽
  const items = stack([300, { h: 300, fn: 100 }, 300]); const r = F.plan(items, H, G, null, { sep: 20 });
  check("20 각주 자리만큼 본문이 덜 들어간다 - 셋째 블록이 다음 쪽 · 1쪽에 120 내줌", brief(r) === "b2:push:600" && r.pages === 2 && r.notes[0] === 120 && !r.notes[1], brief(r) + " " + J(r.notes)); }
{ // 각주가 달린 블록 자신이 각주까지는 못 들어가면 블록째 다음 쪽(각주는 참조와 같은 쪽)
  const items = stack([700, { h: 250, fn: 100 }]); const r = F.plan(items, H, G, null, { sep: 20 });
  check("21 각주가 달린 블록 - 각주까지 안 들어가면 다음 쪽으로 · 각주는 그 쪽에", brief(r) === "b1:push:500" && r.notes[1] === 120 && !r.notes[0], brief(r) + " " + J(r.notes)); }
{ // 문단 줄 단위: 800 뒤 줄 10개(50) 문단 - 2번째 줄에 각주 60(+20) → 쓸 수 있는 끝 920 → 2줄만(900), 3번째 줄부터 다음 쪽
  const items = stack([800, { h: 500, kind: "p", fn: 60 }]); const r = F.plan(items, H, G, (it) => lines(it, 10, 50).map((l, i) => (i === 1 ? { ...l, fn: 60 } : l)), { sep: 20 });
  check("22 문단 - 각주가 달린 줄까지 놓고 남는 자리만큼만 줄을 둔다(2줄 뒤)", brief(r) === "b1:split@2:300" && r.notes[0] === 80, brief(r) + " " + J(r.notes)); }
{ // 각주 줄이 이 쪽에 못 들어가면 그 줄부터 다음 쪽 - 각주도 다음 쪽
  const items = stack([800, { h: 500, kind: "p", fn: 150 }]); const r = F.plan(items, H, G, (it) => lines(it, 10, 50).map((l, i) => (i === 2 ? { ...l, fn: 150 } : l)), { sep: 20 });
  check("23 문단 - 각주가 안 들어가는 줄은 다음 쪽으로(각주도 그 쪽)", brief(r) === "b1:split@2:300" && !r.notes[0] && r.notes[1] === 170, brief(r) + " " + J(r.notes)); }
{ // 표 행의 각주
  const items = stack([700, { h: 600, kind: "table", fn: 90 }]); const t = items[1]; t.rows = Array.from({ length: 6 }, (_, i) => ({ top: t.top + i * 100, bottom: t.top + (i + 1) * 100, ok: true, fn: i === 0 ? 90 : 0 }));
  const r = F.plan(items, H, G, null, { sep: 10 });  // 1행(700~800)에 각주 100 → 끝 900 → 2행까지, 3번째 행 앞에서
  check("24 표 - 행의 각주 자리만큼 행이 덜 들어간다(2행 뒤)", brief(r) === "b1:row@2:300" && r.notes[0] === 100, brief(r) + " " + J(r.notes)); }
{ const r = F.plan(stack([300, 300, 300]), H, G, null, { sep: 20 }); check("25 각주가 없으면 전과 같다 · notes 비어 있음", r.breaks.length === 0 && Object.keys(r.notes).length === 0, J(r)); }

{ // 다단: 2단 구역에 400짜리 블록 5개(단 높이 1000) - 단마다 2개: [0,1] 1단 · [2,3] 2단(위로 끌어올림 -800) · [4] 다음 쪽 1단
  const items = stack([400, 400, 400, 400, 400]).map((x) => ({ ...x, cols: 2 })); const r = F.plan(items, H, G);
  check("26 2단 - 넘치는 블록은 다음 단 머리로(음수 밀기) · 마지막 단이 차면 다음 쪽 첫 단", brief(r) === "b2:push:-800 b4:push:400" && J(r.place) === J({ b0: 0, b1: 0, b2: 1, b3: 1, b4: 0 }) && r.pages === 2, brief(r) + " " + J(r.place) + " p" + r.pages); }
{ // 1단 머리(200) 뒤에 2단 본문: 2단 구역은 머리 아래(200)에서 시작 - 단 높이 800
  const items = stack([200, { h: 500, cols: 2 }, { h: 500, cols: 2 }, { h: 500, cols: 2 }]); const r = F.plan(items, H, G);
  // b1 200~700(1단) · b2 700~1200 넘침 → 2단 머리 200 으로(-500) · b3 자연 1200 → 2단에서 700~1200 넘침 → 다음 쪽 1단 머리(1200)
  check("27 1단 → 2단 - 새 구역은 앞 구역 끝에서 시작하고 다음 쪽부터는 쪽 머리에서", brief(r) === "b2:push:-500 b3:push:500" && J(r.place) === J({ b1: 0, b2: 1, b3: 0 }) && r.pages === 2, brief(r) + " " + J(r.place) + " p" + r.pages); }
{ // 2단 → 1단: 1단 구역은 가장 아래까지 내려간 단의 끝에서 시작
  const items = stack([{ h: 600, cols: 2 }, { h: 600, cols: 2 }, { h: 300, cols: 2 }, 100]); const r = F.plan(items, H, G);
  // b0 0~600(1단) · b1 → 2단 0~600 · b2 → 2단 600~900 · b3(1단 구역) 는 max(600, 900) = 900 에서 시작: 자연 1500 + (-600) = 900 → 밀기 없음
  check("28 2단 → 1단 - 가장 긴 단의 끝에서 이어진다", brief(r) === "b1:push:-600" && J(r.place) === J({ b0: 0, b1: 1, b2: 1 }) && r.pages === 1, brief(r) + " " + J(r.place)); }
{ // 2단 → 1단인데 뒤 단이 더 짧다: 1단 구역은 앞 단의 끝(800)으로 내려가야 한다
  const items = stack([{ h: 800, cols: 2 }, { h: 300, cols: 2 }, 100]); const r = F.plan(items, H, G);
  check("29 2단 → 1단 - 뒤 단이 짧으면 앞 단 끝까지 내린다", brief(r) === "b1:push:-800 b2:push:500" && r.pages === 1, brief(r)); }
{ // 단 나누기
  const items = stack([{ h: 100, cols: 2 }, { h: 0, kind: "colbreak", cols: 2 }, { h: 100, cols: 2 }, { h: 0, kind: "colbreak", cols: 2 }, { h: 100, cols: 2 }]); const r = F.plan(items, H, G);
  check("30 단 나누기 - 다음 블록이 다음 단 머리(마지막 단이면 다음 쪽)", brief(r) === "b2:push:-100 b4:push:1100" && r.place.b2 === 1 && r.place.b4 === 0 && r.pages === 2, brief(r) + " " + J(r.place) + " p" + r.pages); }
{ // 다단 구역 안의 쪽 나누기 - 다음 쪽 첫 단
  const items = stack([{ h: 100, cols: 2 }, { h: 0, kind: "break", cols: 2 }, { h: 100, cols: 2 }]); const r = F.plan(items, H, G);
  check("31 다단 구역의 쪽 나누기 - 다음 쪽 첫 단 머리", brief(r) === "b2:push:1100" && r.place.b2 === 0 && r.pages === 2, brief(r) + " " + J(r.place)); }
{ const r = F.plan(stack([600, 600, 300]), H, G); check("32 1단 문서는 전과 같다 · place 비어 있음", brief(r) === "b1:push:600" && Object.keys(r.place).length === 0, brief(r) + J(r.place)); }

// 다단 구역의 문단을 단 경계에서 나눈다(opt.colSplit - PG-101 2차). colsplit = 그 줄부터의 꼬리를 보이는 곳만 옮긴다(dcol 단 · dy 세로), 뒤 블록이 그 이동을 위 여백으로 받는다
const CS = { colSplit: true };
const cbrief = (r) => r.breaks.map((b) => b.type === "colsplit" ? `${b.id}:colsplit@${b.line}:${b.dcol}:${Math.round(b.dy)}${b.page ? ":p" : ""}` : `${b.id}:${b.type}:${Math.round(b.h)}${b.page ? ":p" : ""}`).join(" ");
const two = (list) => stack(list).map((x) => ({ ...x, cols: 2 }));
{ // 800 뒤 줄 10개 문단 - 4줄은 이 단(800~1000), 5번째 줄부터 다음 단 머리(0). 줄 4 의 자연 위치 1002 → dy -1002. 뒤 블록은 그 이동(-1002)을 받아 꼬리 아래(298)에 놓인다
  const r = F.plan(two([800, { h: 500, kind: "p" }, 300]), H, G, (it) => lines(it, 10, 50), CS);
  check("33 다단 문단 나눔 - 넘치는 줄부터 다음 단 머리로(colsplit) · 뒤 블록이 이동을 받는다", cbrief(r) === "b1:colsplit@4:1:-1000 b2:push:-1000" && J(r.place) === J({ b0: 0, b1: 0, b2: 1 }) && r.pages === 1, cbrief(r) + " " + J(r.place) + " p" + r.pages); }
{ // 마지막 단에서 넘치면 꼬리는 다음 쪽 첫 단: 900 | 800(2단으로 -900) | 문단(2단 800~1000 에 4줄, 나머지는 다음 쪽 1200)
  const r = F.plan(two([900, 800, { h: 500, kind: "p" }, 100]), H, G, (it) => lines(it, 10, 50), CS);
  check("34 마지막 단의 문단 - 꼬리는 다음 쪽 첫 단(dcol -1 · 쪽 넘김) · 2쪽", cbrief(r) === "b1:push:-900 b2:colsplit@4:-1:200:p b3:push:200" && r.place.b2 === 1 && r.place.b3 === 0 && r.pages === 2, cbrief(r) + " " + J(r.place) + " p" + r.pages); }
{ // 외톨이 첫 줄: 940 뒤 문단 → 한 줄만 들어간다 → 나누지 않고 문단째 다음 단으로
  const r = F.plan(two([940, { h: 500, kind: "p" }]), H, G, (it) => lines(it, 10, 50), CS);
  check("35 첫 줄만 남으면 나누지 않고 문단째 다음 단", cbrief(r) === "b1:push:-940" && r.place.b1 === 1, cbrief(r) + " " + J(r.place)); }
{ // 끝 줄만 넘어가면 한 줄 더 데려간다: 550 뒤 줄 10개 → 9줄이 들어가고 끝 줄만 넘침 → 8줄에서 나눔
  const r = F.plan(two([550, { h: 500, kind: "p" }]), H, G, (it) => lines(it, 10, 50), CS);
  check("36 끝 줄만 넘어가면 한 줄 더 데려간다(@8)", cbrief(r) === "b1:colsplit@8:1:-950", cbrief(r)); }
{ // 단보다 긴 문단: 900 뒤 줄 40개(2000) → 1단 2줄 · 2단 20줄 · 다음 쪽 1단 18줄. 둘째 조각의 dy 는 문단 안에서 쌓인 값(-1002 + 200)
  const r = F.plan(two([900, { h: 2000, kind: "p" }, 100]), H, G, (it) => lines(it, 40, 50), CS);
  check("37 단보다 긴 문단 - 세 자리에 걸친다(colsplit 둘 · dy 는 쌓인 값) · 뒤 블록은 모두 합친 이동", cbrief(r) === "b1:colsplit@2:1:-1000 b1:colsplit@22:0:-800:p b2:push:-800" && r.pages === 2 && r.place.b2 === 0, cbrief(r) + " " + J(r.place) + " p" + r.pages); }
{ // 끄면 전과 같다 - 통째로 다음 단
  const r = F.plan(two([800, { h: 500, kind: "p" }, 300]), H, G, (it) => lines(it, 10, 50));
  check("38 colSplit 을 끄면 전과 같다(문단째 다음 단)", cbrief(r) === "b1:push:-800" && r.place.b1 === 1, cbrief(r)); }
{ // nosplit · 줄을 잴 수 없는 문단은 나누지 않는다
  const b = F.plan(two([800, { h: 500, kind: "p", nosplit: true }]), H, G, (it) => lines(it, 10, 50), CS);
  const c = F.plan(two([800, { h: 500, kind: "p" }]), H, G, () => [], CS);
  check("39 nosplit · 줄을 못 재는 문단은 통째로", [b, c].every((r) => cbrief(r) === "b1:push:-800"), [b, c].map(cbrief).join(" | ")); }
{ // 각주가 달린 문단도 나눈다 - 줄의 각주(둘째 줄에 60)는 그 줄이 놓인 쪽 아래에 자리를 잡는다: 800 뒤 줄 10개, 2번째 줄에 각주 60 →
  //   본문이 쓸 수 있는 아래 끝이 1000 → 940 으로 줄어 3줄(800~950 은 넘침 → 2줄 800~900 + 셋째 줄 950 > 940)만 남고 3번째 줄부터 다음 단
  const withFn = (it) => lines(it, 10, 50).map((l, i) => (i === 1 ? { ...l, fn: 60 } : l));
  const r = F.plan(two([800, { h: 500, kind: "p", fn: 60 }, 100]), H, G, withFn, CS);
  check("43 각주가 달린 문단도 단 경계에서 나눈다 - 각주 자리만큼 덜 들어간다 · notes 에 그 쪽의 자리", cbrief(r) === "b1:colsplit@2:1:-900 b2:push:-900" && J(r.notes) === J({ 0: 60 }) && r.pages === 1, cbrief(r) + " " + J(r.notes) + " p" + r.pages); }
{ // 각주가 꼬리 쪽 줄에 달렸고 꼬리가 다음 쪽으로 가면 각주 자리도 다음 쪽에 잡힌다: 마지막 단(2단)에서 넘침 → 꼬리는 2쪽 1단
  const tailFn = (it) => lines(it, 10, 50).map((l, i) => (i === 7 ? { ...l, fn: 60 } : l));
  const r = F.plan(two([900, 800, { h: 500, kind: "p", fn: 60 }]), H, G, tailFn, CS);
  check("44 꼬리 줄의 각주 - 꼬리가 놓인 쪽(다음 쪽)에 자리를 잡는다", cbrief(r) === "b1:push:-900 b2:colsplit@4:-1:200:p" && J(r.notes) === J({ 1: 60 }) && r.pages === 2, cbrief(r) + " " + J(r.notes) + " p" + r.pages); }
{ // 나눈 문단 뒤에 구역이 1단으로 바뀐다 - 가장 아래까지 내려간 단(1단 1000)의 끝에서 시작. 뒤 블록은 이월분과 구역 이동을 한 번의 밀기로 받는다
  const items = two([800, { h: 500, kind: "p" }]).concat([{ id: "z", kind: "obj", top: 1300, bottom: 1400 }]);
  const r = F.plan(items, H, G, (it) => lines(it, 10, 50), CS);
  // 1단 구역은 가장 아래까지 내려간 단(첫 단에 남긴 4번째 줄의 끝 998)에서 시작한다 - z(높이 100)는 998 에 놓으면 쪽을 넘쳐 다음 쪽 머리(1200)로.
  //   z 의 자연 위치 1300 → 1200: 이월 -1002 + 구역 이동 +700 + 쪽 넘김 +202 = -100 을 밀기 하나로
  check("40 나눈 문단 뒤 1단 구역 - 나눈 문단이 남긴 단의 끝 아래에서 시작(넘치면 다음 쪽) · 밀기는 하나로 합쳐진다", r.breaks.filter((x) => x.id === "z").length === 1 && cbrief(r) === "b1:colsplit@4:1:-1000 z:push:-100:p" && r.pages === 2, cbrief(r) + " p" + r.pages); }
{ // 같은 상황에서 뒤 블록이 작으면(높이 2) 그 단의 끝 바로 아래(998)에 놓인다 - 이월 -1002 + 구역 이동 +700 = -302
  const items = two([800, { h: 500, kind: "p" }]).concat([{ id: "z", kind: "obj", top: 1300, bottom: 1302 }]);
  const r = F.plan(items, H, G, (it) => lines(it, 10, 50), CS);
  check("42 나눈 문단 뒤 1단 구역 - 작은 블록은 남긴 단의 끝 바로 아래", cbrief(r) === "b1:colsplit@4:1:-1000 z:push:-302" && r.pages === 1, cbrief(r) + " p" + r.pages); }
// 다단 구역의 표를 단 경계에서 행 단위로 나눈다(colrow - 그 행부터를 보이는 곳만 옮긴다)
const rbrief = (r) => r.breaks.map((b) => b.type === "colrow" ? `${b.id}:colrow@${b.row}:${b.dcol}:${Math.round(b.dy)}${b.page ? ":p" : ""}` : `${b.id}:${b.type}:${Math.round(b.h)}${b.page ? ":p" : ""}`).join(" ");
const withRows = (items, cnt, bad) => items.map((it) => it.kind !== "table" ? it : { ...it, rows: Array.from({ length: cnt }, (_, i) => ({ top: it.top + i * (it.bottom - it.top) / cnt, bottom: it.top + (i + 1) * (it.bottom - it.top) / cnt, ok: !(bad || []).includes(i) })) });
{ // 800 뒤 행 10개(50씩) 표 - 4행은 이 단(800~1000), 5번째 행부터 다음 단 머리. 뒤 블록이 그 이동을 받는다
  const r = F.plan(withRows(two([800, { h: 500, kind: "table" }, 300]), 10), H, G, null, CS);
  check("45 다단 표 나눔 - 넘치는 행부터 다음 단 머리로(colrow) · 뒤 블록이 이동을 받는다", rbrief(r) === "b1:colrow@4:1:-1000 b2:push:-1000" && J(r.place) === J({ b0: 0, b1: 0, b2: 1 }) && r.pages === 1, rbrief(r) + " " + J(r.place) + " p" + r.pages); }
{ // 마지막 단에서 넘치면 나머지 행은 다음 쪽 첫 단
  const r = F.plan(withRows(two([900, 800, { h: 500, kind: "table" }, 100]), 10), H, G, null, CS);
  check("46 마지막 단의 표 - 나머지 행은 다음 쪽 첫 단(dcol -1 · 쪽 넘김) · 2쪽", rbrief(r) === "b1:push:-900 b2:colrow@4:-1:200:p b3:push:200" && r.place.b2 === 1 && r.place.b3 === 0 && r.pages === 2, rbrief(r) + " " + J(r.place) + " p" + r.pages); }
{ // 나눌 수 없는 행(합친 칸) 앞에서는 나누지 않는다 - 한 행 덜 남긴다
  const r = F.plan(withRows(two([800, { h: 500, kind: "table" }]), 10, [4]), H, G, null, CS);
  check("47 나눌 수 없는 행 앞에서는 한 행 앞에서 나눈다(@3)", rbrief(r) === "b1:colrow@3:1:-950", rbrief(r)); }
{ // 첫 행도 안 들어가면 표째 다음 단으로
  const r = F.plan(withRows(two([960, { h: 500, kind: "table" }]), 10), H, G, null, CS);
  check("48 첫 행도 안 들어가면 표째 다음 단으로(나누지 않음)", rbrief(r) === "b1:push:-960" && r.place.b1 === 1, rbrief(r) + " " + J(r.place)); }
{ // 세 단에 걸치는 긴 표 - 조각마다 dcol · 쌓인 dy
  const r = F.plan(withRows(stack([{ h: 2500, kind: "table" }]).map((x) => ({ ...x, cols: 3 })), 25), H, G, null, CS);
  check("49 세 단에 걸치는 표 - 10행씩(@10 dcol 1 · @20 dcol 2)", rbrief(r) === "b0:colrow@10:1:-1000 b0:colrow@20:2:-2000" && r.pages === 1, rbrief(r) + " p" + r.pages); }
{ // 머리글 행(50)이 있는 표 - 옮긴 조각의 머리에 되풀이할 자리: 표 안에 끼우는 행이라 뒤 블록이 받는 이동(-1000)에는 들어가지 않고, 뒤 행들은 그만큼 아래에 놓인다
  const a = withRows(two([800, { h: 500, kind: "table", headH: 50 }, 300]), 10);
  const r = F.plan(a, H, G, null, CS), b = r.breaks.find((x) => x.type === "colrow");
  check("57 다단 표의 머리글 되풀이 - colrow 에 head 50 · 뒤 블록의 이동은 그대로(-1000) · 2쪽으로 넘치지 않음", rbrief(r) === "b1:colrow@4:1:-1000 b2:push:-1000" && b.head === 50 && r.pages === 1, rbrief(r) + " head " + (b && b.head) + " p" + r.pages); }
{ // 머리글 자리 때문에 한 단에 들어가는 행 수가 준다: 단 높이 1000 · 머리글 50 · 행 50 → 첫 단 20행, 다음 단은 머리글 + 19행
  const a = withRows(stack([{ h: 2500, kind: "table", headH: 50 }]).map((x) => ({ ...x, cols: 3 })), 50);
  const r = F.plan(a, H, G, null, CS);
  // 둘째 조각의 dy 는 -2000: 39행의 실제 자리 = 자연 위치 1950 + 앞 조각에 끼운 머리글 50 = 2000 → 단 머리(0)로. 그 앞에 끼운 머리글 사본이 0 에, 39행은 50 에 놓인다
  check("58 머리글 자리만큼 다음 단에는 한 행 덜 들어간다(@20 · @39 - 첫 단 20행 · 다음 단 머리글 + 19행)", rbrief(r) === "b0:colrow@20:1:-1000 b0:colrow@39:2:-2000", rbrief(r)); }
{ // colSplit 을 끄면 전과 같이 표째 넘긴다
  const r = F.plan(withRows(two([800, { h: 500, kind: "table" }]), 10), H, G, null);
  check("50 colSplit 이 꺼져 있으면 표째 다음 단으로(전과 같다)", rbrief(r) === "b1:push:-800" && r.place.b1 === 1, rbrief(r) + " " + J(r.place)); }
// 구역 끝 단 균형(opt.balance) - 구역 나누기로 끝나는 다단 구역의 마지막 쪽에서 단 높이를 고르게
const BAL = { colSplit: true, balance: true };
const sect = (list, tail) => { const a = stack([...list, ...tail]); return a.map((x, i) => ({ ...x, cols: i < list.length ? 2 : 1 })); };
{ // 100 짜리 블록 6개(2단) + 1단 블록 - 균형 전: 왼쪽 단에 6개(600), 뒤 블록은 600 아래. 균형 뒤: 3개씩(300) · 뒤 블록은 300 아래
  const r0 = F.plan(sect([100, 100, 100, 100, 100, 100], [100]), H, G, null, CS);
  const r = F.plan(sect([100, 100, 100, 100, 100, 100], [100]), H, G, null, BAL);
  check("51 구역 끝 단 균형 - 블록 6개가 3개씩 · 뒤 구역은 균형 잡힌 높이 아래에서 시작", brief(r0) === "" && J(r.place) === J({ b0: 0, b1: 0, b2: 0, b3: 1, b4: 1, b5: 1 }) && brief(r) === "b3:push:-300", brief(r0) + " / " + brief(r) + " " + J(r.place)); }
{ // 문단 하나(10줄 × 50)를 반으로 - 5줄씩
  const r = F.plan(sect([{ h: 500, kind: "p" }], [100]), H, G, (it) => lines(it, 10, 50), BAL);
  check("52 단 균형 - 긴 문단 하나를 줄 수로 반씩(@5) · 뒤 구역이 그 아래", cbrief(r) === "b0:colsplit@5:1:-250 b1:push:-250", cbrief(r)); }
{ // 문서 끝에서 끝나는 구역은 균형을 잡지 않는다(Word 와 같다)
  const r = F.plan(two([100, 100, 100, 100, 100, 100]), H, G, null, BAL);
  check("53 문서 끝의 다단 구역은 그대로(균형 없음)", brief(r) === "", brief(r)); }
{ // 단 나누기가 든 구역은 그대로
  const a = sect([100, { h: 10, kind: "colbreak" }, 100, 100, 100], [100]);
  const r = F.plan(a, H, G, null, BAL), r0 = F.plan(a, H, G, null, CS);
  check("54 단 나누기가 든 구역은 균형을 잡지 않는다(끈 것과 같다)", brief(r) === brief(r0), brief(r) + " / " + brief(r0)); }
{ // 여러 쪽에 걸친 구역 - 마지막 쪽만 균형(앞 쪽은 꽉 채운다)
  const a = sect([900, 900, 300, 300], [100]);
  const r = F.plan(a, H, G, null, BAL);
  check("55 두 쪽에 걸친 구역 - 앞 쪽은 그대로 채우고 마지막 쪽만 고르게(300 · 300)", r.pages === 2 && r.place.b2 === 0 && r.place.b3 === 1 && J(r.place) === J({ b0: 0, b1: 1, b2: 0, b3: 1 }), brief(r) + " " + J(r.place) + " p" + r.pages); }
{ // balance 를 끄면 전과 같다
  const a = sect([100, 100, 100, 100, 100, 100], [100]);
  check("56 balance 가 꺼져 있으면 전과 같다", brief(F.plan(a, H, G, null, CS)) === "", brief(F.plan(a, H, G, null, CS))); }
{ // 1단 문서에는 영향 없음
  const r = F.plan(stack([800, { h: 500, kind: "p" }]), H, G, (it) => lines(it, 10, 50), CS);
  check("41 1단 문서는 colSplit 을 켜도 전과 같다(줄 사이 빈 자리)", brief(r) === "b1:split@4:200", brief(r)); }
// 너비가 다른 단(columns.widths - PG-101) - 단 모양(colGeom)과 놓기. hs[c] = 단 c 의 너비로 잰 높이(화면은 그 너비로 잠깐 바꿔 잰다)
{ const g0 = F.colGeom(170, { count: 2, gap: 8 }), g1 = F.colGeom(170, { count: 2, gap: 8, widths: [1, 1] }), w = Math.max(15, (170 - 8) / 2);
  check("59 같은 너비 - widths 가 없거나 모두 같으면 전의 단 너비·걸음과 같다(81 · x 0, 89)", g0.equal && g1.equal && J(g0.ws) === J([w, w]) && J(g0.xs) === J([0, w + 8]) && J(g1) === J(g0), J(g0) + " / " + J(g1)); }
{ const g = F.colGeom(170, { count: 2, gap: 8, widths: [2, 1] }), g3 = F.colGeom(170, { count: 3, gap: 10, widths: [2, 1, 1] }), g4 = F.colGeom(170, { count: 4, gap: 8 });
  check("60 2:1 - 단 너비 108 · 54 · 왼쪽 x 0 · 116 / 3단 2:1:1(간격 10) - 75 · 37.5 · 37.5 · x 0 · 85 · 132.5 / 4단 같게 - x 0 · 44.5 · 89 · 133.5",
    !g.equal && J(g.ws) === J([108, 54]) && J(g.xs) === J([0, 116]) && J(g3.ws) === J([75, 37.5, 37.5]) && J(g3.xs) === J([0, 85, 132.5]) && J(g4.xs) === J([0, 44.5, 89, 133.5]), J(g) + " / " + J(g3) + " / " + J(g4)); }
const uneq = (list) => stack(list.map((x) => (typeof x === "number" ? { h: x, hs: [x, x * 2] } : x))).map((x) => ({ ...x, cols: 2, xs: [0, 400] }));
{ // 2:1 - 둘째 단은 좁아 높이가 2배. b1(400)은 첫 단에 안 들어가 둘째 단으로(높이 800) · b2 는 둘째 단의 b1 아래(200 → 1000 꼭 맞음)
  const r = F.plan(uneq([800, 400, 100]), H, G, null, BAL);
  check("61 너비가 다른 단 - 다음 단에서는 그 단 너비의 높이로 놓는다(b1 -800 · b2 는 밀기 없이 둘째 단) · 1쪽", brief(r) === "b1:push:-800" && J(r.place) === J({ b0: 0, b1: 1, b2: 1 }) && r.pages === 1, brief(r) + " " + J(r.place) + " p" + r.pages); }
{ // b2(150 · 둘째 단 300)가 둘째 단에 안 들어간다 → 다음 쪽 첫 단(넓은 단의 높이 150)
  const r = F.plan(uneq([800, 400, 150]), H, G, null, BAL);
  check("62 너비가 다른 단 - 마지막 단을 넘치면 다음 쪽 첫 단으로(b2 +400) · 2쪽", brief(r) === "b1:push:-800 b2:push:400" && J(r.place) === J({ b0: 0, b1: 1, b2: 0 }) && r.pages === 2, brief(r) + " " + J(r.place) + " p" + r.pages); }
{ // 글 문단도 나누지 않고 통째로(꼬리 줄은 다른 너비로 다시 줄바꿈되어야 한다) - colSplit 이 켜져 있어도 colsplit 이 없다
  const r = F.plan(uneq([800, { h: 500, kind: "p", hs: [500, 1000] }]), H, G, (it) => lines(it, 10, 50), CS);
  check("63 너비가 다른 단의 문단은 단 경계에서 나누지 않고 통째로 다음 단으로", cbrief(r) === "b1:push:-800" && r.place.b1 === 1, cbrief(r) + " " + J(r.place)); }
{ // 구역 끝 단 균형 - 100(둘째 단 200) 6개 + 1단 블록: 첫 단 4개(400) · 둘째 단 2개(400) 로 높이가 맞는다 · 뒤 구역은 400 아래
  const a = uneq([100, 100, 100, 100, 100, 100]).concat([{ id: "b6", kind: "obj", top: 600, bottom: 700, cols: 1 }]);
  const r = F.plan(a, H, G, null, BAL);
  check("64 너비가 다른 단의 균형 - 높이로 맞춘다(4개 · 2개) · 뒤 구역은 그 아래(밀기 없이 400)", J(r.place) === J({ b0: 0, b1: 0, b2: 0, b3: 0, b4: 1, b5: 1 }) && brief(r) === "b4:push:-400", brief(r) + " " + J(r.place)); }
{ // 구분선 자리 - 구역에 단 왼쪽 x(xs)가 실려 화면이 그 사이에 선을 긋는다
  const r = F.plan(uneq([800, 400]).map((x) => ({ ...x, colLine: true, step: 1, gapPx: 30 })), H, G, null, CS);
  check("65 너비가 다른 단의 구역은 단 왼쪽 x 를 싣는다(구분선 = xs[1] - 간격/2)", r.regions[0] && J(r.regions[0].xs) === J([0, 400]) && r.regions[0].line, J(r.regions)); }
{ // hs 는 함수여도 된다(화면) - 단마다 한 번 부른다
  let calls = 0; const a = uneq([800, 400, 100]).map((x) => { const hs = x.hs; return { ...x, hs: (c) => { calls++; return hs[c]; } }; });
  const r = F.plan(a, H, G, null, CS);
  check("66 hs 함수 - 배열과 같은 결과", brief(r) === "b1:push:-800" && J(r.place) === J({ b0: 0, b1: 1, b2: 1 }) && calls > 0, brief(r) + " " + J(r.place)); }
// 너비가 다른 단의 문단 나눔(uPara · f68a81c) - it.seg(off, c) 대역: 글자 N 개 · 단 c 의 한 줄 글자 수 cpl[c] · 줄 높이 50(줄 상자 위아래 2 안쪽) · fnAt = {줄 번호(글자 위치로): 각주 높이}
const segStub = (N, cpl, fnAt) => (off, c) => { const per = cpl[c], m = Math.ceil(Math.max(0, N - off) / per), lines = [], offs = [];
  for (let k = 0; k < m; k++) { const at = off + k * per; lines.push({ top: k * 50 + 2, bottom: (k + 1) * 50 - 2, fn: (fnAt && fnAt[at]) || 0 }); offs.push(at); } return { lines, offs, h: m * 50 }; };
const upara = (id, top, N, cpl, fnAt) => { const seg = segStub(N, cpl || [40, 20], fnAt), h0 = seg(0, 0).h; return { id, kind: "p", top, bottom: top + h0, hs: [h0, seg(0, 1).h], seg, cols: 2, xs: [0, 400] }; };
const ub = (id, top, h) => ({ id, kind: "obj", top, bottom: top + h, hs: [h, h * 2], cols: 2, xs: [0, 400] });
const ubrief = (r) => r.breaks.map((b) => b.type === "colsplit" ? `${b.id}:colsplit:o${b.off}:u${b.ucol}:d${b.dcol}:${Math.round(b.dy)}${b.page ? ":p" : ""}` : `${b.id}:${b.type}:${Math.round(b.h)}`).join(" ");
{ // ① 넓은 단(줄 40자) → 좁은 단(20자): 800 뒤 400자 문단(10줄) → 넓은 단에 4줄(800~1000) · 나머지 240자는 좁은 단 12줄(0~600) · 뒤 블록은 좁은 단에서 그 아래
  const r = F.plan([ub("b0", 0, 800), upara("b1", 800, 400), ub("b2", 1300, 100)], H, G, null, CS), c = r.breaks.find((b) => b.type === "colsplit") || {};
  check("67 너비가 다른 단의 문단 - 한 번 나눔: off 160(4줄) · 놓이는 단 1 · dcol 1 · dy -1000(1000 → 다음 단 머리 0) · 문단은 머리 단(0)에 · 뒤 블록은 둘째 단 · 1쪽",
    c.off === 160 && c.ucol === 1 && c.dcol === 1 && Math.round(c.dy) === -1000 && !c.page && r.place.b1 === 0 && r.place.b2 === 1 && r.pages === 1, ubrief(r) + " " + J(r.place) + " p" + r.pages); }
{ // ② 세 조각 - 1200자: 넓은 단 4줄(160자) · 좁은 단 20줄(400자 · 0~1000) · 다음 쪽 넓은 단 16줄(640자)
  const r = F.plan([ub("b0", 0, 800), upara("b1", 800, 1200)], H, G, null, CS), cs = r.breaks.filter((b) => b.type === "colsplit");
  check("68 너비가 다른 단의 문단 - 세 조각(쪽 넘김 포함): off 160 → 단 1 · off 560 → 다음 쪽 단 0(page) · 2쪽",
    cs.length === 2 && cs[0].off === 160 && cs[0].ucol === 1 && !cs[0].page && cs[1].off === 560 && cs[1].ucol === 0 && cs[1].dcol === 0 && cs[1].page === true && r.pages === 2, ubrief(r) + " p" + r.pages); }
{ // ③ 첫 줄만 남는다 - 940 뒤: 넓은 단에 한 줄만 → 문단째 다음 단으로, 좁은 단의 너비로 다시 잰 20줄(1000)이 그 단에 꼭 맞아 나누지 않는다
  const r = F.plan([ub("b0", 0, 940), upara("b1", 940, 400)], H, G, null, CS);
  check("69 너비가 다른 단의 문단 - 첫 줄만 남으면 문단째 다음 단(그 단 너비로 다시 잼 · colsplit 없음 · 머리 단 1)",
    !r.breaks.some((b) => b.type === "colsplit") && r.place.b1 === 1 && r.pages === 1, ubrief(r) + " " + J(r.place)); }
{ // ④ 끝 줄만 넘어간다 - 600 뒤 360자(9줄): 넓은 단에 8줄이 들어가지만 끝 줄 하나만 넘어가면 한 줄 더 데려간다 → 7줄(280자)
  const r = F.plan([ub("b0", 0, 600), upara("b1", 600, 360)], H, G, null, CS), c = r.breaks.find((b) => b.type === "colsplit") || {};
  check("70 너비가 다른 단의 문단 - 끝 줄만 넘어가면 한 줄 더 데려간다(off 280 = 7줄 뒤)", c.off === 280 && c.ucol === 1, ubrief(r)); }
{ // ⑤ 각주 자리 - 셋째 줄(글자 80)에 각주 높이 100: 그 줄을 넣으면 각주 자리만큼 본문이 줄어 셋째 줄이 들어가지 않는다 → 2줄(80자) 뒤에서 나눔
  const r = F.plan([ub("b0", 0, 800), upara("b1", 800, 400, null, { 80: 100 })], H, G, null, CS), c = r.breaks.find((b) => b.type === "colsplit") || {};
  check("71 너비가 다른 단의 문단 - 줄의 각주 높이(fn)만큼 그 단의 본문이 줄어 그 앞에서 나눈다(off 80)", c.off === 80 && c.ucol === 1, ubrief(r)); }
{ // ⑥ 한 줄짜리 문단(seg 줄 1개) · seg 없음 → 전처럼 통째로 다음 단
  const one = upara("b1", 980, 30), noseg = { ...upara("b1", 800, 400) }; delete noseg.seg;
  const r1 = F.plan([ub("b0", 0, 980), one], H, G, null, CS), r2 = F.plan([ub("b0", 0, 800), noseg], H, G, null, CS);
  check("72 너비가 다른 단 - 한 줄짜리 문단 · seg 없는 문단은 나누지 않고 통째로 다음 단", !r1.breaks.some((b) => b.type === "colsplit") && r1.place.b1 === 1 && !r2.breaks.some((b) => b.type === "colsplit") && r2.place.b1 === 1, ubrief(r1) + " / " + ubrief(r2)); }
{ // ⑦ 구역 끝 단 균형(balance)과 함께 - 나뉘는 문단이 든 구역 뒤에 1단 블록: 끝나고(무한 반복 없음) 조각 자리가 정해진다
  const t0 = Date.now(), items = [ub("b0", 0, 700), upara("b1", 700, 600), { id: "b2", kind: "obj", top: 1450, bottom: 1550, cols: 1 }];
  const r = F.plan(items, H, G, null, BAL), cs = r.breaks.filter((b) => b.type === "colsplit");
  check("73 너비가 다른 단의 문단 나눔 + 구역 끝 균형 - 끝나고(1초 안) 나눔이 있으며 뒤 1단 블록은 그 아래", Date.now() - t0 < 1000 && cs.length >= 1 && r.pages >= 1 && !("b2" in r.place && r.place.b2 > 0), ubrief(r) + " " + J(r.place) + " " + (Date.now() - t0) + "ms"); }
// ── 종이의 빈 자리를 눌렀을 때 고를 조각(pickNear - PG-101 단 사이 틈을 누르면 옆 단으로 가던 것)
{ const P = (sec, pg, l, r, t, b) => ({ sec, pg, left: l, right: r, top: t, bottom: b });
  // 2단 같은 너비: 단 0 = 100~300 · 틈 300~320 · 단 1 = 320~520. 단 0 = a(0~100) b(100~200) · 단 1 = c(0~150) d(150~300)
  const S2 = { 0: { n: 2, L: [100, 320], R: [300, 520] } }, two = [P(0, 0, 100, 300, 0, 100), P(0, 0, 100, 300, 100, 200), P(0, 0, 320, 520, 0, 150), P(0, 0, 320, 520, 150, 300)];
  const q = (x, y, ps, ss) => { const r = F.pickNear(ps || two, x, y, ss || S2); return r ? `${r.k}/${r.col}/${r.side}/${r.multi ? "m" : "1"}@${r.x},${r.y}` : "null"; };
  check("74 틈의 왼쪽 절반 - 왼쪽 단의 같은 높이 조각 · 줄 끝(오른쪽 가장자리 안 1px)", q(305, 50) === "0/0/end/m@299,50", q(305, 50));
  check("75 틈의 오른쪽 절반 - 오른쪽 단의 같은 높이 조각 · 줄 처음", q(315, 50) === "2/1/start/m@321,50", q(315, 50));
  check("76 틈 - 세로 거리가 같아도(예전 = 뒤의 것 = 옆 단) 왼쪽 절반이면 왼쪽 단(b)", q(305, 120) === "1/0/end/m@299,120", q(305, 120));
  check("77 틈 - 왼쪽 단의 글이 끝난 아래(200 밑)여도 왼쪽 절반이면 왼쪽 단의 마지막 조각 끝 줄", q(305, 250) === "1/0/end/m@299,199", q(305, 250));
  check("78 왼쪽 여백 = 첫 단(줄 처음) · 오른쪽 여백 = 마지막 단(줄 끝) · 단 안 = 그 단", q(50, 120) === "1/0/start/m@101,120" && q(600, 120) === "2/1/end/m@519,120" && q(400, 120) === "2/1/in/m@400,120", [q(50, 120), q(600, 120), q(400, 120)].join(" "));
  // 1단 구역 - 예전 규칙 그대로(세로로 가장 가까운 것 · 같으면 뒤의 것 · multi 아님)
  const one = [P(0, 0, 100, 520, 0, 100), P(0, 0, 100, 520, 100, 200)];
  check("79 1단 구역 - 세로로만 고르고 같은 거리면 뒤의 것(예전과 같음 · multi 아님)", q(50, 100, one, {}) === "1/0/start/1@101,101" && q(600, 300, one, {}) === "1/0/end/1@519,199", q(50, 100, one, {}) + " " + q(600, 300, one, {}));
  // 3단 너비가 다른 단: 단 0 = 100~240 · 틈 240~260 · 단 1 = 260~340 · 틈 340~360 · 단 2 = 360~520
  const S3 = { 0: { n: 3, L: [100, 260, 360], R: [240, 340, 520] } }, three = [P(0, 0, 100, 240, 0, 300), P(0, 0, 260, 340, 0, 300), P(0, 0, 360, 520, 0, 300)];
  const c3 = (x) => { const r = F.pickNear(three, x, 50, S3); return r.k + "/" + r.col + "/" + r.side; };
  check("80 3단 · 너비가 다른 단 - 틈마다 가운데로 나눠 가까운 쪽 단(245 → 0 끝 · 250 → 1 처음 · 348 → 1 끝 · 350 → 2 처음)", c3(245) === "0/0/end" && c3(250) === "1/1/start" && c3(348) === "1/1/end" && c3(350) === "2/2/start", [245, 250, 348, 350].map(c3).join(" "));
  // 그 쪽에서 고른 단이 비었다 - 둘째 쪽에는 단 0 만 있다 → 오른쪽 단 자리를 눌러도 같은 쪽 단 0(앞 쪽의 단 1 로 가지 않는다)
  const pg2 = [P(0, 0, 100, 300, 0, 900), P(0, 0, 320, 520, 0, 900), P(0, 1, 100, 300, 1100, 1200)];
  check("81 그 쪽에 고른 단의 글이 없으면 같은 쪽의 앞 단(줄 끝)", q(400, 1300, pg2) === "2/0/end/m@299,1199", q(400, 1300, pg2));
  // 2단 구역(sec 0) 아래 구역 나누기(sec 1 · 한 단) · 1단 구역(sec 2): 아래 1단 구역 쪽을 누르면 예전 규칙
  const mix = [...two, P(1, 0, 100, 520, 300, 320), P(2, 0, 100, 520, 320, 400)];
  check("82 다단 구역 아래 1단 구역을 누르면 multi 아님(예전 길) · 다단 구역 높이의 틈은 단 규칙", q(305, 380, mix) === "5/0/in/1@305,380" && q(305, 50, mix) === "0/0/end/m@299,50", q(305, 380, mix) + " " + q(305, 50, mix));
  check("83 조각이 없으면 null", F.pickNear([], 10, 10, {}) === null, "not null");
}
// 너비가 다른 단의 표 행 나눔(PG-101 ② · uTable) - 표가 놓인 단이 가장 좁은 단일 때만 나눈다(표 너비 = 그 단 너비). 아니면 예전처럼 통째
{
  // rh(c) = 단 c 의 너비로 잰 행 높이. 행 N 개 · fnAt = 각주가 달린 행 → 높이
  const utab = (id, top, N, ws, rh, extra) => {
    const at = (c) => ({ rows: Array.from({ length: N }, (_, i) => ({ top: i * rh[c], bottom: (i + 1) * rh[c], ok: !(extra && extra.block && extra.block.includes(i)), fn: (extra && extra.fn && extra.fn[i]) || 0 })), h: N * rh[c], headH: (extra && extra.headH) || 0 });
    const wc = (extra && extra.wc) || 0, xs = ws.map((_, i) => ws.slice(0, i).reduce((a, x) => a + x + 20, 0));
    return { id, kind: "table", top, bottom: top + N * rh[wc], hs: ws.map((_, c) => N * rh[c]), ws, rowsAt: at, cols: ws.length, xs, fn: extra && extra.fn ? Object.values(extra.fn).reduce((a, x) => a + x, 0) : 0 };
  };
  const ublk = (id, top, h, ws) => ({ id, kind: "obj", top, bottom: top + h, hs: ws.map(() => h), cols: ws.length, xs: ws.map((_, i) => ws.slice(0, i).reduce((a, x) => a + x + 20, 0)) });
  const same = (ws) => ws.map(() => 50);
  { const ws = [200, 400], r = F.plan([utab("t", 0, 30, ws, same(ws))], H, G, null, CS);  // 1:2 첫(좁은) 단 시작 - 20행 뒤부터 둘째 단
    check("84 너비가 다른 단 표 - 가장 좁은 단에서 시작하면 행부터 다음 단으로(ucol 1)", rbrief(r) === "t:colrow@20:1:-1000" && r.breaks[0].ucol === 1 && r.place.t === 0 && r.pages === 1, rbrief(r) + J(r.place)); }
  { const ws = [400, 200], r = F.plan([utab("t", 0, 30, ws, same(ws))], H, G, null, CS);  // 2:1 넓은 단 머리에서 시작 - 줄이지 않는다(통째 · 예전과 같다)
    check("85 넓은 단 머리에서 넘치는 표 - 나누지 않는다(통째 · 그 단에)", rbrief(r) === "" && r.place.t === 0, rbrief(r) + J(r.place)); }
  { const ws = [400, 200], r = F.plan([ublk("a", 0, 300, ws), utab("t", 300, 30, ws, [25, 50])], H, G, null, CS);
    // 2:1 넓은 단 가운데에서 넘친다(넓은 너비로 750 → 1050) - 표째 좁은 단으로(예전과 같다), 거기서도 넘치면(1500) 그 단부터 행 단위로 다음 쪽 첫 단에(표 너비 = 좁은 단)
    check("86 넓은 단에서 넘쳐 좁은 단으로 간 표 - 거기서 행 단위로 다음 쪽 첫 단에(dcol -1 · ucol 0 · 쪽 넘김)", rbrief(r) === "t:push:-300 t:colrow@20:-1:200:p" && r.breaks[1].ucol === 0 && r.place.t === 1 && r.pages === 2, rbrief(r) + J(r.place) + " p" + r.pages); }
  { const ws = [200, 400, 200], r = F.plan([ublk("a", 0, 1000, ws), utab("t", 1000, 30, ws, same(ws))], H, G, null, CS);  // 1:2:1 - 첫 단이 차서 가운데(넓은) 단으로 간 표
    check("87 가운데(넓은) 단으로 넘어간 표 - 줄이지 않는다(통째 · colrow 없음)", rbrief(r) === "t:push:-1000" && r.place.t === 1, rbrief(r) + J(r.place)); }
  { const ws = [200, 400, 200], r = F.plan([utab("t", 0, 50, ws, same(ws))], H, G, null, CS);  // 1:2:1 첫 단 시작 - 세 단에 걸쳐
    check("88 1:2:1 첫 단 시작 - 둘째 · 셋째 단에 걸쳐 나눔(표 너비는 첫 단 그대로)", rbrief(r) === "t:colrow@20:1:-1000 t:colrow@40:2:-2000" && r.breaks.map((b) => b.ucol).join() === "1,2" && r.pages === 1, rbrief(r)); }
  { const ws = [200, 400], r = F.plan([utab("t", 0, 30, ws, same(ws), { headH: 50 })], H, G, null, CS);  // 머리글 되풀이 - 조각 머리에 50
    check("89 머리글 행 되풀이 - 다음 단 조각 머리에 자리(head 50)", r.breaks.length === 1 && r.breaks[0].head === 50 && r.breaks[0].row === 20, J(r.breaks)); }
  { const ws = [200, 400], r = F.plan([utab("t", 0, 30, ws, same(ws), { block: [20] })], H, G, null, CS);  // 20행 앞에서는 못 나눈다(합친 칸) → 19행 앞에서
    check("90 합친 칸이 걸친 행 앞에서는 나누지 않는다 - 한 행 앞에서", r.breaks.length === 1 && r.breaks[0].row === 19, J(r.breaks)); }
  { const ws = [200, 400], t = utab("t", 0, 30, ws, same(ws)), b = ublk("z", 1500, 100, ws), r = F.plan([t, b], H, G, null, CS);  // 뒤 블록 - 둘째 단의 조각(10행 = 500) 바로 아래
    check("91 나뉜 표 뒤의 블록은 마지막 조각 아래(둘째 단 500)에", rbrief(r) === "t:colrow@20:1:-1000 z:push:-1000" && r.place.z === 1, rbrief(r) + J(r.place)); }
  { const ws = [200, 400], r = F.plan([utab("t", 0, 30, ws, same(ws), { fn: { 25: 120 } })], H, G, null, CS);  // 25행의 각주 120 - 둘째 단 조각이 놓인 쪽 아래에 자리
    check("92 행의 각주 자리는 그 행이 놓인 쪽에", J(r.notes) === J({ 0: 120 }) && rbrief(r).startsWith("t:colrow@"), J(r.notes) + " " + rbrief(r)); }
  { const ws = [200, 400], r = F.plan([utab("t", 0, 10, ws, same(ws))], H, G, null, CS);  // 안 넘친다 - 그대로
    check("93 안 넘치는 표는 그대로", rbrief(r) === "" && r.place.t === 0, rbrief(r)); }
  { const ws = [200, 400], t = utab("t", 0, 30, ws, same(ws)); delete t.rowsAt; const r = F.plan([t], H, G, null, CS);  // 행을 잴 수 없다(옛 꼴) - 통째
    check("94 행을 잴 수 없는 표(rowsAt 없음)는 예전처럼 통째", rbrief(r) === "" && r.place.t === 0, rbrief(r)); }
  { const ws = [200, 400], a = F.plan([utab("t", 0, 30, ws, same(ws))], H, G, null, CS), b = F.plan([utab("t", 0, 30, ws, same(ws))], H, G, null, CS);
    check("95 같은 입력이면 같은 결과(되돌림 없이 미리 따져 본다)", J(a.breaks) === J(b.breaks) && J(a.place) === J(b.place), J(a.breaks)); }
  { const ws = [200, 400], r = F.plan([ublk("a", 0, 950, ws), utab("t", 950, 15, ws, same(ws))], H, G, null, CS);
    // 좁은 단 끝에 걸린 표 - 첫 행(50)은 들어간다(950+50 = 1000) → 1행 뒤에서 나눔. 표 너비는 첫 단 그대로
    check("96 좁은 단 끝에 걸린 표 - 들어가는 행만 남기고 나눔", rbrief(r) === "t:colrow@1:1:-1000" && r.place.t === 0, rbrief(r)); }
  { const ws = [200, 400], r = F.plan([ublk("a", 0, 980, ws), utab("t", 980, 30, ws, same(ws))], H, G, null, CS);
    // 첫 행도 안 들어간다 → 표째 둘째(넓은) 단으로 - 줄이지 않고 통째(30행 1500 은 넘치지만 예전 동작 그대로)
    check("97 첫 행도 안 들어가 넓은 단으로 넘어간 표 - 통째", rbrief(r) === "t:push:-980" && r.place.t === 1, rbrief(r) + J(r.place)); }
}
// 문단 쪽 나눔 규칙(DOCX 충실도 6) - keepNext(다음 문단과 함께) · keepLines(줄 나눔 금지)
{ // 제목(50) 이 쪽 끝(900~950)에 들어가도 다음 문단의 첫 줄(950~1010)이 못 들어가면 제목째 다음 쪽으로
  const items = stack([900, { h: 50, kind: "p", keepNext: true }, { h: 300, kind: "p" }]); const r = F.plan(items, H, G, (it) => lines(it, it.bottom - it.top >= 300 ? 5 : 1, 60));
  check("98 keepNext - 다음 문단 첫 줄이 안 들어가면 제목째 다음 쪽", brief(r).startsWith("b1:push:300") && r.pages === 2, brief(r)); }
{ const items = stack([900, { h: 50, kind: "p" }, { h: 300, kind: "p" }]); const r = F.plan(items, H, G, (it) => lines(it, it.bottom - it.top >= 300 ? 5 : 1, 60));
  check("99 keepNext 없으면 전처럼 제목은 이 쪽에 남는다", !brief(r).includes("b1:push"), brief(r)); }
{ const items = stack([800, { h: 400, kind: "p", keepLines: true }]); const r = F.plan(items, H, G, (it) => lines(it, 8, 50));
  check("100 keepLines - 나누지 않고 문단째 다음 쪽", brief(r) === "b1:push:400" && r.pages === 2, brief(r)); }
{ const items = stack([{ h: 2500, kind: "p", keepLines: true }]); const r = F.plan(items, H, G, (it) => lines(it, 50, 50));
  check("101 keepLines 라도 쪽보다 긴 문단은 나눈다", brief(r) === "b0:split@20:200 b0:split@40:200", brief(r)); }
{ // 자동 목차(DOCX 충실도 12) - 표(행 = 항목 · 머리글 행 없음)로 그려 항목 단위로 다음 쪽에 이어진다 · 제목 행은 되풀이하지 않는다(headH 0)
  const items = stack([850, { h: 400, kind: "table" }]); const t = items[1];
  t.rows = Array.from({ length: 16 }, (_, i) => ({ top: t.top + i * 25, bottom: t.top + (i + 1) * 25, ok: true })); t.headH = 0;
  const r = F.plan(items, H, G);
  check("102 목차 - 항목(행) 사이에서 나뉜다 · 머리글 되풀이 없음", brief(r) === "b1:row@6:200" && r.breaks[0].head === 0 && r.pages === 2, brief(r) + J(r.breaks)); }
console.log(`RESULT ${fail ? "FAIL" : "PASS"} ${n - fail}/${n}`);
process.exit(fail ? 1 : 0);
