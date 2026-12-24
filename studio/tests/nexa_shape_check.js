// nexa-shape.js 공용 모양 칸 · 계산(DOM 없음) - node studio/tests/nexa_shape_check.js
// ① 그라데이션 채움(PG-133 ① 5e4987f - 원본 = 개발 세션 s1_check.js 22사례 그대로)
// ② 그림 테두리(PG-133 ② d908d13 - 원본 = s2_check.js 의 기대값 고정 사례 · 고치기 전(HEAD) 출력과의 대조는 뺌 ·
//    그 뒤 그림 칸에 그림자 · 효과 칸이 붙어(0b727c0 · 3e21226) 낡은 3사례('그림 rows 없으면 색 칸 없음' · 'no border' · 'only 다른 칸')도 뺌)
// ③ 슬라이드 어댑터 toShape · fromShape 그림 테두리 왕복 · 칸 · 메뉴(09751b7 - 원본 = b3_adapter.js 의 고정 사례 · HEAD 대조와 지금 낡은 1사례(그림 toShape 의 shadow === true - 0b727c0 뒤 값 객체 그대로) 뺌)
const path = require("path");
const dir = path.join(__dirname, "..");
require(path.join(dir, "nexa-shape.js")); const S = globalThis.NexaShape;
require(path.join(dir, "page-render.js")); const P = globalThis.NexaPage; const objectSvg = P.objectSvg;
let pass = 0, fail = 0; const J = JSON.stringify;
const ok = (c, m) => { if (c) pass++; else { fail++; console.log("FAIL", m); } };
// s1 은 eq(이름, 값, 기대) · s2 는 eq(값, 기대, 이름) - 원본 그대로 두 꼴을 쓴다
const eq1 = (name, got, want) => ok(J(got) === J(want), name + " => " + J(got) + " ≠ " + J(want));
const eq2 = (a, b, m) => ok(J(a) === J(b), m + " => " + J(a) + " != " + J(b));

// ---------- ① 그라데이션 ----------
{
const rect = { shape: "rect", w: 40, h: 20, fill: "#ff0000" };
const g = S.apply(rect, "ftype", "grad");
eq1("단색 → 그라데이션(지금 색에서 시작)", g.fill, { gradient: { angle: 90, stops: ["#ff0000", "#9e9e9e"] } });
eq1("채움 없음 → 그라데이션(흰색에서)", S.apply({ shape: "rect", w: 1, h: 1 }, "ftype", "grad").fill, { gradient: { angle: 90, stops: ["#ffffff", "#9e9e9e"] } });
eq1("이미 그라데이션이면 그대로", S.apply(g, "ftype", "grad") === g, true);
eq1("끝 색", S.apply(g, "g2", "#0000ff").fill.gradient.stops, ["#ff0000", "#0000ff"]);
eq1("시작 색", S.apply(g, "g1", "#00ff00").fill.gradient.stops, ["#00ff00", "#9e9e9e"]);
eq1("방향", S.apply(g, "gangle", "405").fill.gradient.angle, 45);
eq1("위치가 있는 정지점은 위치를 지킨다", S.apply({ ...rect, fill: { gradient: { angle: 0, stops: [[0, "#111111"], [0.3, "#222222"], [1, "#333333", 0.5]] } } }, "g2", "#abcdef").fill.gradient.stops, [[0, "#111111"], [0.3, "#222222"], [1, "#abcdef", 0.5]]);
eq1("색을 고르면 단색", S.apply(g, "fill", "#123456").fill, "#123456");
eq1("없음", "fill" in S.apply(g, "fill", ""), false);
eq1("solid = 시작 색", S.apply(g, "ftype", "solid").fill, "#ff0000");
eq1("선에는 없다", S.apply({ shape: "line", w: 10, h: 0 }, "ftype", "grad").fill, undefined);
eq1("괄호 도형에는 없다", S.apply({ shape: "brace-l", w: 10, h: 30 }, "ftype", "grad").fill, undefined);
eq1("fillOther(슬라이드의 못 옮긴 채움)는 그대로", S.apply({ shape: "rect", w: 1, h: 1, fill: "\u0001other", fillOther: true }, "ftype", "grad").fill, "\u0001other");
eq1("투명도 칸은 그라데이션을 건드리지 않는다", S.apply(g, "falpha", 50) === g, true);
const rows = S.rows(g, {}), rows0 = S.rows(rect, {});
eq1("그라데이션 단추 켜짐", /data-ns="ftype" data-v="grad" class="on"/.test(rows), true);
eq1("단색이면 꺼짐 · 색 단추는 그대로", [/data-ns="ftype" data-v="grad" class=""/.test(rows0), /지금 색/.test(rows0), /그라데이션 색/.test(rows0)], [true, true, false]);
eq1("그라데이션이면 시작 · 끝 · 방향 칸", [/data-ns-more="g1" data-now="#ff0000"/.test(rows), /data-ns-more="g2" data-now="#9e9e9e"/.test(rows), /data-ns="gangle" data-v="90" class="on"/.test(rows), /지금 색/.test(rows), /채움 투명도/.test(rows)], [true, true, true, false, false]);
const svg = objectSvg({ shape: "rect", w: 40, h: 20, fill: { gradient: { angle: 0, stops: ["#ff0000", "#0000ff80"] } } });
eq1("SVG 그라데이션(0 = 왼 → 오)", [/<linearGradient id="nxg\d+" x1="0" y1="0.5" x2="1" y2="0.5">/.test(svg), /<stop offset="0%" stop-color="#ff0000"\/><stop offset="100%" stop-color="#0000ff80"\/>/.test(svg), /fill="url\(#nxg\d+\)"/.test(svg)], [true, true, true]);
const svg90 = objectSvg({ shape: "ellipse", w: 40, h: 20, fill: { gradient: { angle: 90, stops: [[0, "#fff"], [0.25, "#000"], [1, "#fff"]] } } });
eq1("90 = 위 → 아래 · 위치", [/x1="0.5" y1="0" x2="0.5" y2="1"/.test(svg90), /offset="25%"/.test(svg90)], [true, true]);
const plain = objectSvg({ shape: "rect", w: 40, h: 20, fill: "#eeeeee" });
eq1("단색은 전과 같다", [/fill="#eeeeee"/.test(plain), /<defs>/.test(plain)], [true, false]);
eq1("틀린 그라데이션은 채움 없음", /fill="none"/.test(objectSvg({ shape: "rect", w: 4, h: 2, fill: { gradient: { stops: ["#fff"] } } })), true);
eq1("선은 채움 없음", /<defs>/.test(objectSvg({ shape: "line", w: 4, h: 2, fill: { gradient: { angle: 0, stops: ["#fff", "#000"] } } })), false);
}

// ---------- ② 그림 테두리 ----------
{
const A = S.apply;

// apply - 켜기 · 끄기
const img = { id: "i1", type: "image", src: "a.png", w: 40, h: 30 };
eq2(A(img, "bdash", "solid").border, { w: 1 }, "없음→실선 = {w:1}");
eq2(A(img, "bdash", "dash").border, { w: 1, dash: "dash" }, "없음→긴 점선");
eq2(A(img, "bdash", "dot").border, { w: 1, dash: "dot" }, "없음→점선");
ok(A(img, "bdash", "none") === img, "없음→없음 그대로");
ok(A(img, "bdash", "zzz") === img, "모르는 값 그대로");
const b1 = { ...img, border: { c: "#ff000080", w: 2, dash: "dot" } };
ok(!("border" in A(b1, "bdash", "none")), "끄기 = border 삭제");
eq2(A(b1, "bdash", "solid").border, { c: "#ff000080", w: 2 }, "점선→실선 = dash 삭제 · 나머지 그대로");
// 없을 때 bc · bw · balpha 는 그대로
for (const k of ["bc", "bw", "balpha"]) ok(A(img, k, k === "bc" ? "#ff0000" : 3) === img, k + " - border 없으면 그대로");
// 색
eq2(A(b1, "bc", "#00ff00").border.c, "#00ff0080", "색 바꿔도 투명도 남김");
eq2(A(b1, "bc", "").border.c, "#33333380", "기본 검정 + 투명도");
const b2 = { ...img, border: { c: "#ff0000", w: 1 } };
ok(!("c" in A(b2, "bc", "").border), "\"\" = c 삭제");
eq2(A(b2, "bc", "accent").border.c, "accent", "토큰 색");
eq2(A({ ...img, border: { c: "#123456" } }, "bc", "").border, { w: 1 }, "c 를 지워도 빈 객체 아님(w 적음)");
// 굵기
eq2(A(b2, "bw", 0.1).border.w, 0.25, "굵기 하한 0.25");
eq2(A(b2, "bw", 99).border.w, 20, "굵기 상한 20");
eq2(A(b2, "bw", 1.234).border.w, 1.23, "굵기 반올림");
ok(A(b2, "bw", "x") === b2, "굵기 숫자 아님 그대로");
// 투명도
eq2(A(b2, "balpha", 50).border.c, "#ff000080", "투명도 50%");
eq2(A({ ...img, border: { w: 1 } }, "balpha", 50).border.c, "#33333380", "기본 검정 투명도");
eq2(A({ ...img, border: { c: "#33333380", w: 1 } }, "balpha", 0).border, { w: 1 }, "검정 불투명 = c 삭제");
ok(A({ ...img, border: { c: "accent", w: 1 } }, "balpha", 50).border === undefined || A({ ...img, border: { c: "accent", w: 1 } }, "balpha", 50).border.c === "accent", "토큰 투명도 그대로");
// 도형에는 없다
const shp = { shape: "rect", w: 10, h: 10 };
for (const k of ["bdash", "bc", "bw", "balpha"]) ok(A(shp, k, k === "bdash" ? "solid" : 1) === shp, k + " 도형 그대로");
ok(A({ type: "shape", shape: "rect" }, "bdash", "solid").border === undefined, "시트 도형 그대로");
// 도형 apply 는 고치기 전과 같다
const shapes = [{ shape: "rect", w: 20, h: 10, fill: "#ff000080", line: { c: "#00ff00", w: 2, dash: "dot" }, rot: 15, radius: 2, shadow: true }, { shape: "line", w: 20, h: 0 }, { shape: "ellipse", w: 5, h: 5, line: null, fill: { gradient: { angle: 90, stops: ["#fff", "#000"] } } }];
const keys = [["fill", "#00ff00"], ["fill", ""], ["falpha", 40], ["ftype", "grad"], ["ftype", "solid"], ["g1", "#123456"], ["gangle", 45], ["lc", "#abcdef"], ["lc", ""], ["lalpha", 30], ["dash", "none"], ["dash", "dash"], ["lw", 3], ["rot", 30], ["radius", 4], ["shadow", ""]];

// rows - 도형 출력은 한 글자도 같다
const opts = [{}, { unit: "mm", tokens: [["accent", "강조"]] }, { unit: "px" }, { unit: "px", lwUnit: "px", no: ["shadow"] }, { unit: "px", only: ["shadow"] }, { unit: "px", lwUnit: "px", lw0: 2, no: ["lalpha"] }];
// rows - 그림 칸
const r0 = S.rows(img, { kind: "image", tokens: [["accent", "강조"]] });
ok(r0.includes("<label>테두리</label>") && r0.includes('data-ns="bdash" data-v="none" class="on"'), "그림 rows - 테두리 없음 켜짐");
const r1 = S.rows(b1, { kind: "image", tokens: [["accent", "강조"]] });
for (const s of ["테두리 색", 'data-ns-more="bc"', "강조", "테두리 굵기", 'data-ns="bw" data-v="2" class="on"', "굵기(pt)", "테두리 투명도(%)", 'data-ns="balpha"', 'data-ns="bdash" data-v="dot" class="on"']) ok(r1.includes(s), "그림 rows 있음: " + s);
ok(S.rows(b1, { kind: "image", lwUnit: "px" }).includes("굵기(px)"), "lwUnit");
ok(!S.rows({ ...img, border: { c: "accent", w: 1 } }, { kind: "image" }).includes("balpha"), "토큰 색이면 투명도 칸 없음");

// menu
const la = (it) => it.filter((x) => x && x.label).map((x) => x.label + (x.on ? "✓" : ""));
const base = { title: "t", set: () => {}, dup: () => {}, del: () => {}, order: () => {} };
const m0 = la(S.menu(img, { ...base, kind: "image" }));
for (const s of ["테두리 없음✓", "테두리 실선", "테두리 파선", "테두리 점선", "테두리 긴 파선-점선-점선"]) ok(m0.includes(s), "메뉴 " + s);
const mi = S.menu(img, { ...base, kind: "image" }), ix = mi.findIndex((x) => x && x.label === "테두리 없음"), rx = mi.findIndex((x) => x && x.h && /^회전/.test(x.h));
ok(ix > 0 && rx > ix, "테두리 항목이 회전 묶음 앞");
ok(la(S.menu(b1, { ...base, kind: "image" })).includes("테두리 점선✓"), "메뉴 on 점선");
let got = null; S.menu(img, { ...base, kind: "image", set: (fn) => { got = fn(img); } }).find((x) => x && x.label === "테두리 실선").act(); eq2(got && got.border, { w: 1 }, "메뉴 act");
ok(S.menu(img, { ...base, kind: "image", locked: true }).find((x) => x && x.label === "테두리 실선").disabled, "잠금이면 끔");
// 도형 메뉴 · 슬라이드(toShape = shape 있음 + kind image)는 그대로
const strip = (it) => JSON.stringify(it.map((x) => (x && typeof x === "object" ? { ...x, act: !!x.act } : x)));

// borderCss(공용 CSS)
eq2(P.borderCss(undefined), "", "없음");
eq2(P.borderCss({ w: 1 }, {}, "mm"), "box-sizing:border-box;border:0.35mm solid #333333", "mm 기본");
eq2(P.borderCss({ w: 2, dash: "dash", c: "#ff000080" }, {}, "px"), "box-sizing:border-box;border:2.67px dashed #ff000080", "px 긴 점선 반투명");
eq2(P.borderCss({ w: 1, dash: "dot", c: "accent" }, { color: (c) => (c === "accent" ? "#c8553d" : c) }, "mm"), "box-sizing:border-box;border:0.35mm dotted #c8553d", "토큰");
eq2(P.borderCss({ w: 1, c: "red;x:y" }, {}, "mm"), "box-sizing:border-box;border:0.35mm solid #333333", "이상한 색은 기본");

}

// ---------- ③ 슬라이드 어댑터(toShape · fromShape) 그림 테두리 왕복 · 칸 · 메뉴(09751b7 · 원본 = b3_adapter.js 의 기대값 고정 사례 · HEAD 대조는 뺌) ----------
{
  const fs = require("fs"), vm = require("vm");
  const grab = (src, name) => {  // "function name(" 부터 짝이 맞는 } 까지
    const i = src.indexOf(`function ${name}(`); if (i < 0) return "";
    let d = 0; const j = src.indexOf("{", i);
    for (let k = j; k < src.length; k++) { if (src[k] === "{") d++; else if (src[k] === "}") { d--; if (!d) return src.slice(i, k + 1); } }
    return "";
  };
  const src = fs.readFileSync(path.join(dir, "studio.js"), "utf8");
  const ctx = { console }; ctx.window = ctx; vm.createContext(ctx);
  vm.runInContext(fs.readFileSync(path.join(dir, "nexa-shape.js"), "utf8"), ctx);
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
  const T = ctx.T, SS = ctx.NexaShape;
  const check = (name, c, extra) => ok(c, name + (c ? "" : " " + J(extra)));
  const img = { type: "image", x: 0, y: 0, w: 100, h: 50, src: "a.png", rot: 15, shadow: { blur: 3 } };
  let x = J(img) && JSON.parse(J(img));
  const step = (k, v) => { x = T.fromShape(x, SS.apply(T.toShape(x), k, v)); return x; };
  step("bc", "#ff0000"); check("어댑터 - 테두리 없을 때 bc 는 무시", !x.border, x);
  step("bdash", "solid"); check("어댑터 - bdash solid → border {w:1}", J(x.border) === '{"w":1}', x.border);
  step("bdash", "dot"); step("bw", 2.5); step("bc", "#ff0000"); step("balpha", 50);
  check("어댑터 - dot · 2.5pt · #ff0000 · 50% → border {w:2.5,dash:dot,c:#ff000080}", x.border && x.border.dash === "dot" && x.border.w === 2.5 && x.border.c === "#ff000080", x.border);
  check("어댑터 - 테두리를 고쳐도 그림자 객체 · 회전 보존", J(x.shadow) === '{"blur":3}' && x.rot === 15, x);
  step("bdash", "none"); check("어댑터 - bdash none → border 삭제", !("border" in x), x);
  const fr = { type: "image", w: 10, h: 10, effect: "frame", border: { w: 3 } };
  const fr2 = T.fromShape(JSON.parse(J(fr)), SS.apply(T.toShape(fr), "bdash", "none"));
  check("어댑터 - 액자 그림: bdash none 이 border 를 건드리지 않음(액자가 이긴다)", J(fr2) === J(fr), fr2);
  const rowsH = SS.rows(T.toShape({ ...img, border: { w: 1, c: "#11223380", dash: "dash" } }), { kind: "image" });
  check("어댑터 - 속성 칸: 테두리 · 테두리 색 · 테두리 굵기 · 굵기(pt) · 테두리 투명도(%)", ["테두리</label>", "테두리 색", "테두리 굵기", "굵기(pt)", "테두리 투명도(%)"].every((s) => rowsH.includes(s)) && /data-ns="bdash" data-v="dash" class="on"/.test(rowsH), rowsH.slice(0, 200));
  const menuOf = (el, kind) => SS.menu(T.toShape(el), { title: "t", kind, set: () => {}, dup: () => {} }).filter((i) => i && i.label).map((i) => i.label);
  const m1 = menuOf(img, "image"), m2 = menuOf(fr, "image"), m3 = menuOf({ type: "rect", w: 10, h: 10 }, "shape");
  check("어댑터 - 메뉴: 그림 = 테두리 9항목(없음 + 선 모양 8 · 0.26.67)", ["테두리 없음", "테두리 실선", "테두리 파선", "테두리 점선", "테두리 짧은 파선", "테두리 파선-점선", "테두리 긴 파선", "테두리 긴 파선-점선", "테두리 긴 파선-점선-점선"].every((s) => m1.includes(s)) && m1.filter((s) => s.startsWith("테두리")).length === 9, m1);
  check("어댑터 - 메뉴: 액자 그림 = 테두리 항목 없음", !m2.some((s) => s.startsWith("테두리")), m2);
  check("어댑터 - 메뉴: 상자 = 테두리 항목 없음", !m3.some((s) => s.startsWith("테두리")), m3);
  const lk = SS.menu(T.toShape(img), { title: "t", kind: "image", set: () => {}, dup: () => {}, locked: true }).filter((i) => i && i.label && i.label.startsWith("테두리"));
  check("어댑터 - 메뉴: 잠긴 그림 = 테두리 항목 꺼짐", lk.length === 9 && lk.every((i) => i.disabled), lk);
}

// ---------- ⑤ 섞임 표시 opt.mixed(1f14ca3 · DP-P72) ----------
{
  const o = { shape: "rect", w: 100, h: 50, fill: "#ffffff", line: { c: "#c00000", w: 2, dash: "dash" }, shadow: true };
  const mixOn = (h, k) => (h.match(new RegExp(`data-ns="${k}"[^>]*class="on"`, "g")) || []).length;
  ok(S.rows(o, {}) === S.rows(o, { mixed: [] }) && S.rows(o, { unit: "px" }) === S.rows(o, { unit: "px", mixed: [] }), "섞임 - mixed 가 비면 글이 전과 같다(페이지 · 시트 영향 없음)");
  const all = S.rows(o, { unit: "px", lwUnit: "px", mixed: ["fill", "dash", "lc", "lw", "shadow"] });
  ok(["fill", "dash", "lc", "lw"].every((k) => all.includes(`data-mixed="${k}"`)), "섞임 - 채움 · 선 · 선 색 · 굵기 라벨 옆 data-mixed");
  ok(["fill", "dash", "lc", "lw"].every((k) => mixOn(all, k) === 0), "섞임 - 섞인 칸의 단추는 켜짐 0 => " + ["fill", "dash", "lc", "lw"].map((k) => k + ":" + mixOn(all, k)));
  ok(/<input placeholder="섞임" data-mixed="lw" [^>]*data-ns="lw"[^>]*value=""/.test(all), "섞임 - 굵기 입력 빈 값 · placeholder 섞임 · data-mixed=lw");
  const one = S.rows(o, { unit: "px", mixed: ["fill"] });
  ok(one.includes('data-mixed="fill"') && !one.includes('data-mixed="dash"') && mixOn(one, "fill") === 0 && mixOn(one, "dash") === 1, "섞임 - 채움만 섞이면 선 단추(긴 점선)는 그대로 켜짐");
  const sh = S.rows(o, { unit: "px", only: ["shadow"], mixed: ["shadow"] });
  ok(sh.includes('data-mixed="shadow"'), "섞임 - 그림자 data-mixed");
}

// ---------- ⑥ 섞인 칸 이름 mixedOf(2077c40 · DP-P73) ----------
{
  const a = { shape: "rect", w: 10, h: 10, fill: "#ffffff", line: { c: "#333333", w: 1 } };
  ok(J(S.mixedOf([])) === "[]" && J(S.mixedOf([a])) === "[]" && J(S.mixedOf([a, null])) === "[]", "mixedOf - 하나 이하(빈 값 빼고)면 []");
  ok(J(S.mixedOf([a, { ...a }])) === "[]", "mixedOf - 같은 두 도형 = []");
  ok(J(S.mixedOf([a, { ...a, fill: "#fff59d" }])) === J(["fill"]), "mixedOf - 채움만 다름 = [fill] => " + J(S.mixedOf([a, { ...a, fill: "#fff59d" }])));
  const b = { shape: "rect", w: 10, h: 10, fill: "#eeeeee", line: null, shadow: true };
  ok(J(S.mixedOf([a, b])) === J(["fill", "dash", "lc", "lw", "shadow"]), "mixedOf - 선 없음 · 그림자 · 채움 다름 = 다섯 칸 => " + J(S.mixedOf([a, b])));
  ok(J(S.mixedOf([a, { ...a, line: { c: "#333333", w: 1, dash: "solid" } }])) === "[]", "mixedOf - dash 없음 = solid(기본값으로 견줌)");
  ok(J(S.mixedOf([a, { ...a, line: { c: "#333333" } }])) === "[]", "mixedOf - 굵기 없음 = 1(기본값으로 견줌)");
}

// ---------- ⑦ 도형 종류 목록 · 바꾸기(PG-133 ⑤ 1단계 f0f7484 - KINDS · kindList · kindGroups · kindName · swapShape) ----------
{
  const fs = require("fs");
  const PAGE = [["rect", "사각형"], ["round", "둥근 사각형"], ["ellipse", "타원"], ["line", "선"], ["arrow", "화살표"], ["bracket-l", "대괄호 ["], ["bracket-r", "대괄호 ]"], ["brace-l", "중괄호 {"], ["brace-r", "중괄호 }"]];
  eq2(S.kindList("page"), PAGE, "kindList('page') - 9종 값 · 이름 · 순서(옛 page.js SHAPES 와 같음)");
  eq2(S.kindList("sheet"), PAGE.slice(0, 5), "kindList('sheet') - 5종(괄호 없음 · 옛 sheet.js SHAPE_KINDS)");
  eq2(S.kindList("sheet", "line"), [["line", "선"], ["arrow", "화살표"]], "kindList('sheet','line') - 모양 select(선 쪽)");
  eq2(S.kindList("sheet", "closed"), PAGE.slice(0, 3), "kindList('sheet','closed') - 모양 select(닫힌 도형 쪽)");
  eq2(S.kindList("sheet", "bracket"), [], "kindList('sheet','bracket') - 시트에는 괄호 없음");
  eq2(S.kindList("page", "bracket").map((x) => x[0]), ["bracket-l", "bracket-r", "brace-l", "brace-r"], "kindList('page','bracket')");
  eq2(S.kindList("chart"), [], "kindList - 모르는 화면 = []");
  // 슬라이드(PG-133 ⑤ 3단계) - 기본 다섯은 세 화면 같은 이름 · 차례 · 도형 25종(preset)은 render.js shapeNames 와 값 · 이름 · 차례가 같다(렌더 원본은 render.js)
  eq2(S.kindList("slide", "closed").concat(S.kindList("slide", "line")), PAGE.slice(0, 5), "kindList('slide') 기본 다섯 = 페이지 · 시트와 같은 값 · 이름 · 차례");
  require(path.join(dir, "render.js"));
  eq2(S.kindList("slide", "preset"), globalThis.Render.shapeNames(), "kindList('slide','preset') = render.js shapeNames(25종 값 · 이름 · 차례)");
  ok(S.kindList("slide", "preset").length === 68, "슬라이드 도형 68종(25 + 프리셋 기하 43)");
  eq2(S.presetCats().flatMap(([, ks]) => ks).map(([k]) => k).sort(), S.kindList("slide", "preset").map(([k]) => k).sort(), "presetCats - 모든 도형이 갈래 하나에(빠짐 · 겹침 없음)");
  eq2(S.presetCats().map(([c, ks]) => [c, ks.length]), [["기본 도형", 21], ["블록 화살표", 13], ["순서도", 16], ["설명선", 5], ["별 및 현수막", 8], ["수식 도형", 5]], "presetCats - 갈래 이름 · 차례 · 개수");
  eq2(S.kindGroups("slide").map((g) => g.length), [3, 2, 68], "kindGroups('slide') - 닫힌 / 선 / 도형 68종");
  eq2([S.kindList("page", "preset"), S.kindList("sheet", "preset")], [[], []], "도형 25종은 슬라이드만(페이지 · 시트 렌더는 못 그린다)");
  eq2(S.kindGroups("page"), [["rect", "round", "ellipse"], ["line", "arrow"], ["bracket-l", "bracket-r", "brace-l", "brace-r"]], "kindGroups('page') - 닫힌 / 선 / 괄호(넣기 메뉴 구분선 3개)");
  eq2(S.kindGroups("sheet"), [["rect", "round", "ellipse"], ["line", "arrow"]], "kindGroups('sheet')");
  eq2(S.kindName("brace-r"), "중괄호 }", "kindName");
  eq2(S.kindName("nope"), "", "kindName - 모르는 값 = 빈 글");
  eq2([S.LINES, S.CLOSED], [["line", "arrow"], ["rect", "round", "ellipse"]], "LINES · CLOSED = 목록에서 만든 것");
  eq2(S.SWAP_GROUPS, [S.LINES, S.CLOSED], "SWAP_GROUPS = [LINES, CLOSED]");
  ok(new Set(S.KINDS.map((k) => k.id)).size === S.KINDS.length, "KINDS - 값이 겹치지 않음");
  // swapShape - 무리 안 바꾸기 · 무리 밖 거절 · radius/head 지움 · 그림 그대로
  const r = { shape: "rect", w: 10, h: 10, radius: 3, fill: "#ffffff" }, ar = { shape: "arrow", w: 10, h: 0, head: "end" };
  eq2(S.swapShape(r, "round"), { ...r, shape: "round" }, "swap 사각형 → 둥근 사각형(모서리 그대로)");
  eq2(S.swapShape(r, "ellipse"), { shape: "ellipse", w: 10, h: 10, fill: "#ffffff" }, "swap 사각형 → 타원(radius 지움)");
  eq2(S.swapShape(ar, "line"), { shape: "line", w: 10, h: 0 }, "swap 화살표 → 선(head 지움)");
  eq2(S.swapShape({ shape: "line", w: 10, h: 0 }, "arrow"), { shape: "arrow", w: 10, h: 0 }, "swap 선 → 화살표");
  ok(S.swapShape(r, "line") === r, "swap 닫힌 → 선 거절(그대로 같은 객체)");
  ok(S.swapShape(ar, "rect") === ar, "swap 선 → 닫힌 거절");
  ok(S.swapShape(r, "bracket-l") === r, "swap 기본 무리에서 괄호 거절");
  ok(S.swapShape(r, "rect") === r, "swap 같은 값 = 그대로");
  ok(S.swapShape(r, "nope") === r && S.swapShape(r, 3) === r, "swap 모르는 값 · 글이 아닌 값 = 그대로");
  const pic = { type: "image", src: "a.png", w: 10, h: 10 };
  ok(S.swapShape(pic, "ellipse") === pic, "swap 그림 = 그대로");
  ok(S.swapShape(null, "rect") === null, "swap null = 그대로");
  const PG = S.kindGroups("page"), br = { shape: "bracket-l", w: 4, h: 20, radius: 1, head: "end" };
  eq2(S.swapShape(br, "brace-r", PG), { shape: "brace-r", w: 4, h: 20 }, "swap 페이지 무리 - 괄호 안 바꾸기(radius · head 지움)");
  ok(S.swapShape(br, "rect", PG) === br, "swap 페이지 무리 - 괄호 → 사각형 거절");
  ok(S.swapShape(br, "brace-r") === br, "swap 기본 무리 - 괄호는 무리 없음 = 그대로");
  eq2(S.swapShape({ w: 1, h: 1, type: "shape" }, "round"), { w: 1, h: 1, type: "shape", shape: "round" }, "swap shape 없는 도형(type=shape) = rect 로 보고 바꿈");
  eq2(S.apply(r, "shape", "ellipse"), S.swapShape(r, "ellipse"), "apply('shape') = swapShape(기본 무리)");
  // 검사 · 내보내기 쪽 목록(Python shape_style.SHAPE_KINDS - 2f65020 PG-133 ⑤ 2단계)과 값 · 순서 · 무리 · 화면까지 같은지 - 파일 글에서 튜플만 읽는다
  const src = fs.readFileSync(path.join(dir, "shape_style.py"), "utf-8"), sk = src.match(/^SHAPE_KINDS\s*=\s*\(([\s\S]*?)\n\)/m);
  const PY = sk ? [...sk[1].matchAll(/\(\s*"([^"]+)"\s*,\s*"([^"]+)"\s*,\s*\(([^)]*)\)\s*\)/g)].map((m) => [m[1], m[2], [...m[3].matchAll(/"([^"]+)"/g)].map((x) => x[1])]) : null;
  const PS = S.KINDS.map((k) => [k.id, k.group, k.on.filter((x) => x === "page" || x === "sheet")]).filter((k) => k[2].length);  // 슬라이드 화면은 검사 · 내보내기 쪽 목록에 없다(슬라이드는 render.js · common.py 가 본다)
  eq2(PY, PS, "shape_style.SHAPE_KINDS = NexaShape.KINDS 의 페이지 · 시트 몫(값 · 무리 · 화면 · 순서)");
  ok(PY && PY.length === PS.length && PY.length === 9, "SHAPE_KINDS 9종을 다 읽음 => " + (PY && PY.length));
  for (const f of ["page_doc.py", "sheet_doc.py"]) ok(/shape_kinds\("(page|sheet)"\)/.test(fs.readFileSync(path.join(dir, f), "utf-8")), f + " 가 shape_style.shape_kinds 로 목록을 받음(따로 적은 튜플 없음)");
}

// ---------- ⑧ 순서 · 회전 · 효과 항목 공용(PG-133 ⑤ · PG-109 - 개체 메뉴 · 슬라이드 서식 줄 ↻ ▾ · 위치 조정 메뉴 · 그림 효과 고르기가 같은 문구 · 차례) ----------
{
  const fs = require("fs");
  const calls = []; const ord = S.orderItems((h) => calls.push(h));
  eq2(ord.map((x) => [x.label, x.key]), [["맨 앞으로", "Alt+Ctrl+]"], ["앞으로 가져오기", "Ctrl+]"], ["뒤로 보내기", "Ctrl+["], ["맨 뒤로", "Alt+Ctrl+["]], "orderItems - 문구 · 차례 · 단축키(NexaObjects.keyCmd 와 같은 키)");
  ord.forEach((x) => x.act()); eq2(calls, ["front", "fwd", "bwd", "back"], "orderItems - act → order(how)");
  const ab = [], rl = []; const ri = S.rotItems(90, (v) => ab.push(v), (d) => rl.push(d));
  eq2(ri.map((x) => x.h || x.label + (x.on ? "✓" : "")), ["회전 90°", "회전 0°", "회전 90°✓", "회전 180°", "회전 270°", "오른쪽으로 15°", "왼쪽으로 15°"], "rotItems - 머리 · 문구 · 차례 · 지금 각도 ✓");
  ri.filter((x) => x.act).forEach((x) => x.act()); eq2([ab, rl], [[0, 90, 180, 270], [15, -15]], "rotItems - abs(도) · rel(±15)");
  // 개체 메뉴(NexaShape.menu)가 같은 항목을 쓴다 - 순서 넷 · 회전 머리부터 왼쪽으로 15° 까지
  let got = null; const o = { shape: "rect", w: 10, h: 10, rot: 30 };
  const m = S.menu(o, { title: "t", kind: "shape", set: (fn) => { got = fn(o); }, order: () => {} });
  const lab = m.filter((x) => x && (x.label || x.h)).map((x) => x.h || x.label);
  ok(lab.join("|").includes("맨 앞으로|앞으로 가져오기|뒤로 보내기|맨 뒤로"), "menu - 순서 = orderItems 차례");
  ok(lab.join("|").includes("회전 30°|회전 0°|회전 90°|회전 180°|회전 270°|오른쪽으로 15°|왼쪽으로 15°"), "menu - 회전 = rotItems 차례");
  m.find((x) => x && x.label === "오른쪽으로 15°").act(); eq2(got && got.rot, 45, "menu - 오른쪽으로 15° = 지금 + 15(전과 같음)");
  m.find((x) => x && x.label === "회전 0°").act(); ok(got && !("rot" in got), "menu - 회전 0° = 키 삭제(전과 같음)");
  ok(m.find((x) => x && x.label === "맨 앞으로").key === "Alt+Ctrl+]", "menu - 순서 항목에 단축키 표시(세 화면 같은 키)");
  eq2(S.EFFECT_LIST, [["", "없음"], ["round", "둥근 모서리"], ["circle", "원"], ["softEdge", "부드러운 가장자리"]], "EFFECT_LIST - 그림 효과 이름 · 차례");
  ok(/data-ns="effect" data-v="circle"[^>]*title="원 모양"/.test(S.rows({ w: 10, h: 10 }, { kind: "image", only: ["effect"] })) && S.EFFECT_ALL.slice(0, 4).every(([v, l], i) => J([v, l]) === J(S.EFFECT_LIST[i])), "그림 칸 효과 = EFFECT_LIST 넷 + 액자 · 빛(0.26.63 그림 단추 · 풍선말 = 이름)");
  // 슬라이드(studio.js)가 공용을 부른다 - 옛 고유 문구가 남지 않았다
  const st = fs.readFileSync(path.join(dir, "studio.js"), "utf-8");
  ok(/NexaShape\.rotItems\(/.test(st) && !/label: "\+15°"/.test(st) && !/label: "−15°"/.test(st), "슬라이드 서식 줄 ↻ ▾ = NexaShape.rotItems(옛 +15° · −15° 없음)");
  ok((st.match(/NexaShape\.orderItems\(zorder\)/g) || []).length === 2 && !/맨 앞으로 가져오기/.test(st) && !/맨 뒤로 보내기/.test(st), "슬라이드 위치 조정(한 개 · 여럿) = NexaShape.orderItems(옛 '맨 앞으로 가져오기' 없음)");
  ok(/const EFFECTS = \[\.\.\.NexaShape\.EFFECT_LIST, \["frame"/.test(st) && !/"원형"\], \["frame"/.test(st), "슬라이드 그림 효과 = 공용 넷 + 액자 · 빛");
  ok(!/Render\.shapeNames\(\)/.test(st) && (st.match(/SHAPE_PRESETS\(\)/g) || []).length === 2 && (st.match(/NexaShape\.presetCats\(\)/g) || []).length === 1, "슬라이드 도형 68종 목록 = 공용(속성 모양 두 곳 kindList · 넣기 패널 도형 갈래 presetCats 한 곳 - 0.26.54 옛 ＋ 추가 도형 메뉴는 넣기 패널로 합침)");
}

console.log(`nexa_shape_check: 통과 ${pass} · 실패 ${fail}`);
process.exit(fail ? 1 : 0);
