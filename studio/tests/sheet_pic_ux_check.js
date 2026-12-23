// 시트 그림 UX 시험 - 화면 · 서버 없이 sheet.js 원문에서 순수 함수를 떼어 node 로 확인.
// 1) 개체(그림 · 도형 · 글 상자 · 차트)가 격자 밖으로 나가면 행 · 열을 늘린다 - drawNeed(개체 끝 → 필요한 격자 크기) + 배선(넣기 · 옮기기 · 크기 · 복제 · 붙여넣기가 같은 mutate 안에서 growDraws)
// node studio/tests/sheet_pic_ux_check.js
const fs = require("fs"), path = require("path"), dir = path.join(__dirname, "..");
let n = 0, bad = 0;
const J = JSON.stringify;
const eq = (name, got, want) => { n++; const ok = J(got) === J(want); if (!ok) bad++; console.log(`${ok ? "PASS" : "FAIL"} ${name}${ok ? "" : " :: " + J(got) + " ≠ " + J(want)}`); };
const read = (f) => fs.readFileSync(path.join(dir, f), "utf8");
const src = read("sheet.js"), side = read("sheetside.js"), chart = read("sheetchart.js");
/** "function name(" 부터 짝이 맞는 닫는 중괄호까지(async 포함) */
function fnOf(name, s = src) {
  const i = s.indexOf("function " + name + "("); if (i < 0) throw new Error("없음 " + name);
  let d = 0, j = s.indexOf("{", s.indexOf(")", i));
  for (; j < s.length; j++) { if (s[j] === "{") d++; else if (s[j] === "}") { d--; if (!d) break; } }
  return s.slice(i, j + 1);
}
/** 글 s 에서 start 부터 처음 나오는 end 앞까지 */
const between = (s, start, end) => { const i = s.indexOf(start); if (i < 0) return ""; const j = s.indexOf(end, i + start.length); return s.slice(i, j < 0 ? undefined : j); };
const F = new Function(`${fnOf("drawNeed")}\nreturn { drawNeed };`)();

// ---- 1. 개체 끝 → 필요한 격자 크기(여유 아래 2행 · 오른쪽 1열)
const W96 = () => 96, H24 = () => 24, MAX = { rows: 1048576, cols: 16384 };
// 사용자 사진: A117 에 960 × 578 그림(dx 4 · dy 4) - 아래 끝 582px = 116행 위에서 24행 + 6px → 141번째 행(0 기준 140) · 오른쪽 끝 964px = A 에서 10열 + 4px → K(10)
eq("사진 1 - A117 의 960×578 그림 = 143행 · 12열(끝 칸 141행 · K열 + 여유)", F.drawNeed({ r: 116, c: 0 }, { type: "image", dx: 4, dy: 4, w: 960, h: 578 }, W96, H24, MAX), { rows: 143, cols: 12, over: false });
eq("경계 - 끝이 칸 경계에 딱 닿으면 그 칸(다음 칸으로 넘기지 않는다)", F.drawNeed({ r: 0, c: 0 }, { type: "image", dx: 0, dy: 0, w: 96, h: 48 }, W96, H24, MAX), { rows: 4, cols: 2, over: false });
eq("작은 그림 - 매인 칸 안이면 그 칸 + 여유", F.drawNeed({ r: 4, c: 2 }, { type: "image", dx: 4, dy: 4, w: 20, h: 10 }, W96, H24, MAX), { rows: 7, cols: 4, over: false });
eq("선 - 높이 0 · 폭 0 도 그대로(기본 크기로 키우지 않는다)", F.drawNeed({ r: 9, c: 1 }, { type: "shape", shape: "line", dx: 0, dy: 0, w: 0, h: 0 }, W96, H24, MAX), { rows: 12, cols: 3, over: false });
eq("기본 크기 - w · h 가 없으면 그리기와 같은 120 × 60(그림 · 도형)", F.drawNeed({ r: 0, c: 0 }, { type: "shape", shape: "rect" }, W96, H24, MAX), { rows: 5, cols: 3, over: false });
eq("차트 기본 480 × 288", F.drawNeed({ r: 0, c: 0 }, { type: "chart" }, W96, H24, MAX), { rows: 14, cols: 6, over: false });
eq("숨긴 행(높이 0)은 건너뛰어 다음 보이는 행으로", F.drawNeed({ r: 0, c: 0 }, { type: "image", dx: 0, dy: 0, w: 10, h: 30 }, W96, (r) => (r === 1 ? 0 : 24), MAX), { rows: 5, cols: 2, over: false });
eq("한도 - 최대 행 · 열을 넘지 않고 over 표시", F.drawNeed({ r: 5, c: 5 }, { type: "image", dx: 0, dy: 0, w: 960, h: 960 }, W96, H24, { rows: 10, cols: 8 }), { rows: 10, cols: 8, over: true });
eq("음수 칸 안 위치 - 0 으로 묶는다(매인 칸 위로는 가지 않는다)", F.drawNeed({ r: 3, c: 3 }, { type: "image", dx: -500, dy: -500, w: 100, h: 100 }, W96, H24, MAX), { rows: 6, cols: 5, over: false });

// ---- 배선(정적) - 늘리기는 개체를 바꾸는 그 mutate 안(실행 취소 한 번에 개체와 늘어난 행이 함께)
const inMutate = (body) => /mutate\(\(\) => \{[\s\S]*growDraws\(/.test(body) && (body.match(/mutate\(/g) || []).length === 1;
eq("growDraws = drawNeed → growSize(문서 size) · 한도 알림", [/drawNeed\(p, d,/.test(fnOf("growDraws")), /growSize\(sh, n\.rows - 1, n\.cols - 1\)/.test(fnOf("growDraws")), /toast\(/.test(fnOf("growDraws"))], [true, true, true]);
eq("그림 넣기(붙여넣기 · 파일 · 끌어다 놓기 = insertImages) · 서버 그림(insertImageSrcs)", [inMutate(fnOf("insertImages")), inMutate(fnOf("insertImageSrcs"))], [true, true]);
eq("다른 화면에서 붙인 개체(pastePortable) · 도형 · 글 상자(insertShape)", [inMutate(fnOf("pastePortable")), inMutate(fnOf("insertShape"))], [true, true]);
const att = fnOf("attachDrawings");
eq("끌어 옮기기 · 크기 · 화살표(commit) · 복제(duplicate) · 붙여넣기(paste - 다른 탭에서 옮겨 붙이기)", [inMutate(between(att, "commit: (list, why) =>", "remove:")), inMutate(between(att, "duplicate: (ids) =>", "// 복사")), inMutate(between(att, "paste: (data, n) =>", "// 화면 사이"))], [true, true, true]);
eq("속성 패널(drawEdit - 크기 · 배율 · 고정 칸 · 칸 안 위치 · 원래 크기 · 자르기) · 패널 복제 · 차트 넣기", [inMutate(fnOf("drawEdit", side)), /growDraws\(sh, out\)/.test(between(side, 'if (a === "dup")', 'if (a === "alt")')), inMutate(fnOf("insert", chart))], [true, true, true]);
eq("NexaSheet.x 로 내보냄(growDraws · viewDims · drawNeed)", /growSize, growDraws, viewDims, drawNeed,/.test(src), true);
// 열 때 - 문서를 고치지 않고 그리기만(viewDims) · '+ 행' · '끝에 열 더' 는 보이는 끝에서
eq("격자 그리기 = viewDims(dims + 개체 끝) · viewDims 는 문서를 고치지 않는다(size 를 쓰지 않음)", [/\{ rows, cols \} = P0 \|\| viewDims\(sh\)/.test(fnOf("renderGrid")), /sh\.size\s*=/.test(fnOf("viewDims")), /drawNeed\(/.test(fnOf("viewDims"))], [true, false, true]);
eq("'+ 행 20개 더' · '끝에 열 5개 더' = 보이는 끝(viewDims)에서", [/viewDims\(sh\)/.test(fnOf("addRows")), /끝에 열 5개 더", act: \(\) => mutate\(\(\) => \{ const sh = sheet\(\), d = viewDims\(sh\)/.test(src)], [true, true]);
eq("growSize 는 그대로(dims 기준 - 문서 size 만 늘린다)", /const d = dims\(sh\); if \(r < d\.rows && c < d\.cols\) return;/.test(fnOf("growSize")), true);

// ---- 2. 그림 원본 크기 · 배율(%) - 공용 계산(NexaObjects.scaleOf · sizeAtScale) · 공용 칸(NexaFormat.scaleHtml) · 시트 배선
const O = require(path.join(dir, "nexa-objects.js"));
require(path.join(dir, "nexa-format.js")); const NF = globalThis.NexaFormat;
const B = O.naturalSize(1920, 1157, null);
eq("배율 - 960 × 578 = 원본 1920 × 1157 의 50%(소수 1자리)", O.scaleOf(960, 578, B), { x: 50, y: 50 });
eq("배율 - 넣을 때 600 × 400 안으로 줄인 그림(600 × 362) = 31.3%", O.scaleOf(600, 362, B), { x: 31.3, y: 31.3 });
eq("배율 - 원본을 모르면 null", [O.scaleOf(100, 100, null), O.scaleOf(100, 100, { w: 0, h: 10 })], [null, null]);
eq("배율 → 크기 - 비율 고정 = 두 쪽 같은 %(원본 비율로) · 반올림", O.sizeAtScale({ w: 600, h: 362 }, B, "x", 50, true), { w: 960, h: 579 });
eq("배율 → 크기 - 비율 고정 해제 = 바꾼 쪽만(가로 50% · 세로 그대로)", O.sizeAtScale({ w: 600, h: 362 }, B, "x", 50, false), { w: 960, h: 362 });
eq("배율 → 크기 - 비율 고정 해제 · 세로 200%", O.sizeAtScale({ w: 600, h: 362 }, B, "y", 200, false), { w: 600, h: 2314 });
const BC = O.naturalSize(1000, 800, [0.1, 0, 0.1, 0]);
eq("자르기 - 기준 = 자른 뒤 원래 크기(1000 × (1 - 0.2) = 800) · 50% = 400 × 400", [BC, O.sizeAtScale({ w: 10, h: 10 }, BC, "x", 50, true), O.scaleOf(400, 400, BC)], [{ w: 800, h: 800 }, { w: 400, h: 400 }, { x: 50, y: 50 }]);
eq("최소 크기 · 잘못된 % = null", [O.sizeAtScale({ w: 50, h: 50 }, { w: 100, h: 100 }, "x", 0.1, true, { min: 8 }), O.sizeAtScale({}, B, "x", 0, true), O.sizeAtScale({}, B, "x", "abc", true), O.sizeAtScale({}, null, "x", 50, true)], [{ w: 8, h: 8 }, null, null, null]);
eq("단위 mm(페이지) - digits 1 로 반올림", O.sizeAtScale({ w: 10, h: 10 }, { w: 50.8, h: 25.4 }, "y", 33, true, { digits: 1 }), { w: 16.8, h: 8.4 });
const SH = NF.scaleHtml({ x: 31.3, y: 31.3, attrX: 'data-d="psx"', attrY: 'data-d="psy"' });
eq("공용 칸 scaleHtml - 크기 칸 둘(가로 · 세로) · 목록 select 에 화면의 data-* · % · 빠른 고르기 목록 · 지금 값을 끼워 고른다",
  [(SH.match(/class="nx-size"/g) || []).length, /<select class="nx-size-list" data-d="psx"/.test(SH), /<select class="nx-size-list" data-d="psy"/.test(SH), /nx-size-u">%</.test(SH), NF.SCALES.join(","), /<option value="31.3" selected>/.test(SH), /max="1000"/.test(SH)],
  [2, true, true, true, "10,25,50,75,100,150,200,300", true, true]);
const NW = new Function(`${fnOf("natWH")}\nreturn natWH;`)();
eq("넣을 때 원본 크기 필드 nw · nh(둘 다 양수일 때만 · 정수)", [NW(1920, 1157), NW(0, 0), NW(100.4, 50.6), NW(undefined, 5)], [{ nw: 1920, nh: 1157 }, {}, { nw: 100, nh: 51 }, {}]);
eq("배선 - 그림 넣기 · 서버 그림이 nw · nh 를 남긴다 · 못 읽은 서버 그림은 크기만 240 × 160", [/\.\.\.natWH\(r\.nw, r\.nh\)/.test(fnOf("insertImages")), /\.\.\.natWH\(nw, nh\)/.test(fnOf("insertImageSrcs")), /NexaImage\.fit\(nw \|\| 240, nh \|\| 160/.test(fnOf("insertImageSrcs"))], [true, true, true]);
const dp = fnOf("drawPropsHtml", side), dc = fnOf("drawChange", side);
// 0.26.56 - 크기 · 배율 · 원본 크기 칸은 공용 크기 묶음(NexaShape.sizeRows - 세 편집기 같은 꼴)으로 옮겼다: 시트는 화면 속성(data-d)과 원본(natOf)만 넘긴다 · 🔗 비율 고정은 공용 기억(NexaShape.lockOn - 그림 기본 켬)
const shp = read("nexa-shape.js"), sr = fnOf("sizeRows", shp);
eq("패널 - 공용 크기 묶음(그림 줄 둘 · data-d 속성 · 원본 natOf · 원래 크기 = data-da natural) · 차례 크기 → 배율 → 원본 크기 · 비율 고정(공용 기억 LOCK(d) · 그림 기본 켬)", [/NexaShape\.sizeRows\(\{ w: \+d\.w \|\| 120, h: \+d\.h \|\| 60, crop: d\.crop \}, \{ unit: "px", ed: "sheet", kind: "image", lock: LOCK\(d\), min: 8, attr: \(k\) => `data-d="\$\{k\}"`, picture: true, nat, natFail: failed, naturalAttr: 'data-da="natural"' \}\)/.test(dp), sr.indexOf("크기 배율(%)</label>") < sr.indexOf("<label>원본 크기</label>"), /NF\.scaleHtml\(\{ x: sc \? sc\.x : "", y: sc \? sc\.y : "", attrX: attr\("psx"\), attrY: attr\("psy"\)/.test(sr), /const lockKind = [^\n]*LOCK = \(d\) => NexaShape\.lockOn\("sheet", lockKind\(d\)\);/.test(side), /return kind === "image";/.test(fnOf("lockOn", shp))], [true, true, true, true, true]);
eq("패널 - 기준 = 자른 뒤 원래 크기(naturalSize(nat, crop)) · 원본을 모르면 '원본 크기 확인 중'(배율 칸 끔) · 못 읽으면 알림 글", [/NO\.naturalSize\(nat\.nw, nat\.nh, o\.crop/.test(sr), /"원본 크기 확인 중"/.test(sr), /자른 뒤 \$\{pxBase\.w\} × \$\{pxBase\.h\} px/.test(sr), /if \(!sc\) scH = scH\.replace/.test(sr)], [true, true, true, true]);
eq("change - psx · psy 는 차트 · 도형 분기보다 먼저 · sizeAtScale(비율 고정 칸) → drawEdit 한 번(늘리기 · 실행 취소 한 단계) · 처음 안 원본은 nw · nh 로", [dc.indexOf('k === "psx" || k === "psy"') > 0 && dc.indexOf('k === "psx" || k === "psy"') < dc.indexOf("NexaSheetChart.change(k"), /NexaObjects\.sizeAtScale\(\{ w: \+d\.w \|\| 120, h: \+d\.h \|\| 60 \}, base, k === "psx" \? "x" : "y", \+t\.value, lk \? lk\.checked : LOCK\(d\), \{ min: 8 \}\)/.test(dc), (between(dc, 'k === "psx"', 'if (k === "id")').match(/drawEdit\(/g) || []).length, /o\.nw = nat\.nw; o\.nh = nat\.nh;/.test(dc), /if \(k === "lock"\) return;/.test(dc), /NexaShape\.bindSize\(pp, \{ lockOnly: true \}\)/.test(fnOf("init", side))], [true, true, 1, true, true, true]);
eq("'원래 크기' = 배율 100%(같은 원본 natOf · 자르기 반영)", /const nat = natOf\(list\[0\]\[0\], list\[0\]\[1\]\);[\s\S]*NexaObjects\.naturalSize\(nat\.nw, nat\.nh,/.test(fnOf("drawAct", side)), true);
eq("크기 칸을 치면 배율 칸도 따라 보인다(scaleSync - 저장은 change)", /scaleSync\(\$\("#sp-props"\), d\[1\], base\)/.test(fnOf("onPropsInput", side)), true);
// data-* 이름 - 배율 칸(psx · psy)은 시트 속성 패널의 다른 묶음(셀 data-p · 차트 data-d="c-…" · 공용 모양 칸 data-ns)과 겹치지 않는다
const others = ["sheet.js", "sheetx.js", "sheetchart.js", "nexa-format.js", "sheetcmt.js", "sheetborder.js"].map(read).join("\n");  // nexa-shape.js 는 뺀다 - 공용 크기 묶음(sizeRows)이 화면이 준 속성 글(attr("psx"))로 칸을 만든다(이름은 sheetside 가 정한다)
eq("data-* 이름 psx · psy 는 sheetside 만 · 다른 칸 이름과 겹치지 않음", [/["=]psx\b|["=]psy\b/.test(others), (side.match(/psx/g) || []).length >= 3, /data-(?:p|ns)="ps[xy]"/.test(side + others)], [false, true, false]);
// 패널 다시 그리기 - 글 칸에 초점이 있을 때만 미룬다(sheetpic [6] - '원래 크기' 단추에 초점이 남아 배율 칸이 옛 값으로 남던 결함) · 단추 뒤 초점 복귀
global.CSS = global.CSS || { escape: (s) => String(s).replace(/["\\]/g, "\\$&") };
const PF = new Function(`${fnOf("typingIn", side)}\n${fnOf("focusKey", side)}\nreturn { typingIn, focusKey };`)();
const el = (tagName, o = {}) => ({ tagName, type: o.type || "", isContentEditable: !!o.ce, dataset: o.ds || {} });
eq("typingIn - 글 입력 · 숫자 · 색 · 글 상자 · 목록 · contenteditable = 미룸 / 단추 · 체크 · 라디오 = 바로",
  [el("INPUT", { type: "text" }), el("INPUT", { type: "number" }), el("INPUT", { type: "color" }), el("TEXTAREA"), el("SELECT"), el("DIV", { ce: true }), el("BUTTON"), el("INPUT", { type: "checkbox" }), el("INPUT", { type: "radio" }), null].map(PF.typingIn),
  [true, true, true, true, true, true, false, false, false, false]);
eq("focusKey - 태그 + data-* 모두(data-da · data-a + data-v · camelCase → data-ns-more) · data-* 없으면 null",
  [PF.focusKey(el("BUTTON", { ds: { da: "natural" } })), PF.focusKey(el("BUTTON", { ds: { a: "align", v: "center" } })), PF.focusKey(el("BUTTON", { ds: { nsMore: "fill" } })), PF.focusKey(el("INPUT", { type: "checkbox", ds: { d: "lock" } })), PF.focusKey(el("BUTTON"))],
  ['button[data-da="natural"]', 'button[data-a="align"][data-v="center"]', 'button[data-ns-more="fill"]', 'input[data-d="lock"]', null]);
const rp = fnOf("renderProps", side), ini = fnOf("init", side);
eq("renderProps - 미루는 조건 = 패널 안 글 칸(typingIn)일 때만 · 단추 · 체크였으면 다시 그린 뒤 같은 것으로 초점(focusKey)",
  [/if \(!force && inBox && typingIn\(a\)\) \{ P\.pend = true; return; \}/.test(rp), /box\.contains\(document\.activeElement\)\) \{ P\.pend = true/.test(rp), /const fk = inBox && !typingIn\(a\) \? focusKey\(a\) : null;/.test(rp), /if \(fk\) \{ const b = \$\(fk, box\); if \(b\) b\.focus\(\{ preventScroll: true \}\); \}/.test(rp)],
  [true, false, true, true]);
eq("focusout - 미뤄 둔 다시 그리기: 패널 밖 = 바로 · 패널 단추 · 체크로 = click · keyup 뒤(누르는 사이에 단추를 바꾸지 않게)",
  [/if \(!pp\.contains\(a\)\) return renderProps\(\);/.test(ini), /document\.addEventListener\("click", go, true\); document\.addEventListener\("keyup", go, true\);/.test(ini), /removeEventListener\("click", go, true\)/.test(ini)], [true, true, true]);
eq("'원래 크기' · 차트 단추 · 셀 단추는 모두 drawEdit/setPatch → mutate → onRender → renderProps(단추 초점이면 바로) - 따로 미루는 곳 없음",
  [/activeElement/.test(chart), /onRender\(\) \{[\s\S]*?renderProps\(\);/.test(side)], [false, true]);
const en = read("i18n/en.js");
eq("i18n - 새 글이 영어 사전에", ['"원본 크기"', '"크기 배율(%)"', '"비율 고정"', '"가로 배율(원본 대비 %)"', '"세로 배율(원본 대비 %)"', '"그림 파일을 읽지 못했습니다"', "자른 뒤 (\\d+)", "개체가 시트 한도"].map((k) => en.includes(k)), [true, true, true, true, true, true, true, true]);

console.log(`${bad ? "실패" : "통과"} ${n - bad}/${n}`);
if (bad) process.exit(1);
