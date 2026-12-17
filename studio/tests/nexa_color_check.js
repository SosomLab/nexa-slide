// nexa_color_check - 공용 색 · 글자 서식 도우미(nexa-color.js · nexa-format.js)의 순수 함수 시험(브라우저 없이 node 로).
//   투명도 계산(alphaPct · withAlpha - 0 = 불투명 · 테마 색은 투명도가 있을 때만 색 값으로 풀림) · #hex 읽기 · 분리형 단추의 마지막 색 기억 · 단추 HTML ·
//   크기 칸(sizeHtml) · 글꼴 고르기(fontHtml · roleIn - 역할 키 heading 으로 통일) · 글자색 분리형(html split - [data-mark] 는 ▾ 쪽)
//   node studio/tests/nexa_color_check.js → "nexa_color_check: 통과 n · 실패 m" · 실패가 있으면 종료 코드 1
const fs = require("fs"), path = require("path"), vm = require("vm");
const STUDIO = path.join(__dirname, "..");
const store = {};
const ctx = { localStorage: { getItem: (k) => (k in store ? store[k] : null), setItem: (k, v) => { store[k] = String(v); } }, setTimeout, console };
ctx.globalThis = ctx; ctx.window = ctx;
vm.createContext(ctx);
for (const f of ["nexa-color.js", "nexa-format.js", "nexa-shape.js"]) vm.runInContext(fs.readFileSync(path.join(STUDIO, f), "utf8"), ctx, { filename: f });
const C = ctx.NexaColor, F = ctx.NexaFormat;
let pass = 0, fail = 0;
const ok = (c, name) => { if (c) pass++; else { fail++; console.log("  FAIL", name); } };
const eq = (a, b, name) => { const x = JSON.stringify(a), y = JSON.stringify(b); ok(x === y, name + " - " + x + " / " + y); };

// 투명도
eq(C.alphaPct("#ff000080"), 50, "alphaPct 80 → 50%");
eq(C.alphaPct("#ff0000"), 0, "alphaPct 6자리 = 0");
eq(C.alphaPct("primary"), 0, "alphaPct 토큰 = 0");
eq(C.base6("#AbCdEf80"), "#AbCdEf", "base6 8자리");
eq(C.base6("primary"), "primary", "base6 토큰 그대로");
const css = (v) => ({ primary: "#1A73E8" }[v] || v);
eq(C.withAlpha("primary", 0, css), "primary", "투명도 0 = 테마 색 그대로(연결 유지)");
eq(C.withAlpha("primary", 50, css), "#1a73e880", "투명도 50 = 테마 색을 색 값으로 풀어 #rrggbbaa");
eq(C.withAlpha("#ff0000", 100, css), "#ff000000", "투명도 100 = 끝 00");
eq(C.withAlpha("#ff000080", 0, css), "#ff0000", "8자리 + 투명도 0 = 6자리");
eq(C.withAlpha("#ff0000", 20, css), "#ff0000cc", "투명도 20 = cc(NexaShape.alphaHex 와 같은 계산)");
eq(C.withAlpha("모름", 30, () => "x"), "모름", "풀 수 없는 색은 그대로");
eq(C.withAlpha("", 30, css), "", "빈 값 그대로");
// #hex 입력
eq(C.parseHex("#ABCDEF"), "#abcdef", "parseHex 6자리");
eq(C.parseHex("abc"), "#aabbcc", "parseHex 3자리 · # 없음");
eq(C.parseHex(" #12345 "), null, "parseHex 틀린 값");
eq(C.parseHex("#12345678"), null, "parseHex 8자리는 받지 않음(투명도는 슬라이더)");
// 마지막 색 - 종류별(세 화면 같은 기억) · 처음 값 = PPT 기본
eq(C.LAST_DEF, { text: "#ff0000", hl: "#ffff00", fill: "#4472c4", line: "#000000", cell: "#4472c4", border: "#000000" }, "LAST_DEF");
eq(C.last("text"), "#ff0000", "기억 없음 = PPT 기본(글자 빨강)");
eq(C.last("cell"), "#4472c4", "표 칸 채움 기본 = 강조 1");
C.setLast("fill", "#1A73E880");
eq(C.last("fill"), "#1a73e880", "setLast 뒤 = 그 값(소문자 · 투명도 그대로)");
eq(JSON.parse(store["nexa-last-colors"]).fill, "#1a73e880", "localStorage nexa-last-colors = {종류: 값}");
C.setLast("text", "primary", css); eq(C.last("text"), "#1a73e8", "토큰은 색 값으로 풀어 기억(화면마다 토큰이 달라서)");
C.setLast("text", "모름", () => "모름"); eq(C.last("text"), "#1a73e8", "풀 수 없는 색은 기억하지 않음");
C.setLast("fill", ""); eq(C.last("fill"), "#1a73e880", "빈 값은 기억하지 않음");
eq(C.last("cell"), "#4472c4", "종류마다 따로(fill 을 바꿔도 cell 은 그대로)");
eq(C.toHex("#ABCDEF"), "#abcdef", "toHex 6자리");
// 최근 쓴 색 - 직접 고른 색만 · 8자리(투명도) 받음 · 10개
for (let i = 0; i < 12; i++) C.remember("#0000" + (i + 16).toString(16).padStart(2, "0"));
C.remember("#11223380"); C.remember("primary"); C.remember("#12345");
const rc = C.recent();
eq(rc.length, 10, "최근 = 10개까지");
eq(rc[0], "#11223380", "8자리(투명도 포함)도 최근에 · 맨 앞");
ok(!rc.includes("primary"), "토큰 · 틀린 값은 넣지 않음");
C.remember("#0000_1b".replace("_", "")); eq(C.recent()[0], "#00001b", "다시 고르면 맨 앞으로(겹치지 않게)");
eq(C.recent().filter((x) => x === "#00001b").length, 1, "같은 값 하나");
// 색이 아닌 마지막 설정(선 모양 · 표 테두리)
eq(C.lastPick("lstyle", { w: 1, dash: "solid" }), { w: 1, dash: "solid" }, "lstyle 기억 없음 = def");
eq(C.lineMerge({ w: 2.25 }), { w: 2.25, dash: "solid" }, "lineMerge 굵기");
eq(C.lineMerge({ dash: "dot" }), { w: 2.25, dash: "dot" }, "lineMerge 모양(굵기는 남는다)");
eq(C.lastPick("lstyle"), { w: 2.25, dash: "dot" }, "lstyle 저장 · 읽기");
eq(JSON.parse(store["nexa-last-colors"]).lstyle, { w: 2.25, dash: "dot" }, "같은 저장소 키 아래 종류별");
eq(C.lastPick("tborder", C.TB_DEF), { where: "all", w: 1, c: "", dash: "solid" }, "tborder 기억 없음 = TB_DEF");
eq(C.setBorder({ where: "box", w: 1.5, c: "primary", dash: "dash" }, css), { where: "box", w: 1.5, c: "#1a73e8", dash: "dash" }, "setBorder - 변 · 굵기 · 모양 · 색(토큰 풀기)");
eq(C.lastPick("tborder"), { where: "box", w: 1.5, c: "#1a73e8", dash: "dash" }, "tborder 저장 · 읽기");
eq(C.setBorder({ where: "each:T" }).where, "top", "슬라이드 each:T → top");
eq(C.tbWhere("each:TB"), "all", "여러 변 each → all");
eq(C.tbWhere("모름"), "all", "모르는 변 → all");
ok(/stroke-dasharray/.test(C.borderSwatch({ where: "box", dash: "dash" })) && /M1 1h12M1 13h12M1 1v12M13 1v12/.test(C.borderSwatch({ where: "box" })), "테두리 견본 - 바깥 네 변 · 모양");
ok(/M3 3l8 8/.test(C.borderSwatch({ where: "clear" })), "지우기 견본 = X");
ok(/stroke-dasharray="1.5 2.5"/.test(C.lineSwatch({ w: 1, dash: "dot" })), "선 견본 점선");
eq(C.lineLabel({ w: 3, dash: "dash" }), "3pt · 긴 점선", "선 풍선말");
const sb = C.splitButton({ kind: "lstyle", swatch: C.lineSwatch, label: C.lineLabel, title: "선 모양", attr: 'data-f="lstyle"', mainAttr: 'data-f="lstyle"' });
ok(/data-ncb-last="lstyle"/.test(sb) && /class="nx-cb-sw"><svg/.test(sb) && /title="선 모양 - 2.25pt · 점선"/.test(sb), "splitButton - 견본 · 풍선말 = 마지막 설정");
const bb = C.borderButton({ cls: "ib", attr: 'data-t="border"', mainAttr: 'data-t="borderlast"' });
ok(/data-ncb-last="tborder"/.test(bb) && /data-t="borderlast"/.test(bb) && /nx-cb-more" data-t="border"/.test(bb), "borderButton");
// 분리형 단추 HTML
C.setLast("t.c", "#1a73e880");
const b = C.button({ key: "t.c", def: "#000000", icon: "<b>A</b>", title: "글자색", cls: "ib", attr: 'data-f="color"', mainAttr: 'data-f="color"' });
ok(/^<button type="button" class="ib nx-cb-main" data-ncb-last="t.c"/.test(b), "왼쪽 단추 먼저 · 기억 이름");
ok(/nx-cb-bar" style="background:#1a73e880"/.test(b), "막대 = 마지막 색(#RRGGBBAA 그대로)");
ok(/class="ib nx-cb-more" data-f="color"[^>]*aria-haspopup="dialog">▾<\/button>$/.test(b), "오른쪽 ▾ = 창 · 화면 속성");
ok((b.match(/<button/g) || []).length === 2, "단추 두 개");
ok(!/nx-cb-bar/.test(C.button({ key: "t.x", bar: false })), "bar false = 막대 없음");
ok(C.isMain({ closest: (s) => (s === "[data-ncb-last]" ? {} : null) }) && !C.isMain({ closest: () => null }), "isMain");

// 글자색 · 형광 분리형(NexaFormat.html split)
const h = F.html(["b", "c", "hl"], { cls: "ib", split: {} });
ok(/data-mark="b"/.test(h), "굵게는 그대로");
ok(/data-ncb-last="text"[^>]*data-mark-last="c"/.test(h) && /data-ncb-last="hl"[^>]*data-mark-last="hl"/.test(h), "왼쪽 = data-mark-last · 종류 text · hl");
ok(/nx-cb-more" data-mark="c"/.test(h) && /nx-cb-more" data-mark="hl"/.test(h), "▾ 쪽이 data-mark(전과 같은 선택자로 창)");
ok(h.indexOf('data-mark-last="c"') < h.indexOf('data-mark="c"'), "왼쪽(마지막 색)이 ▾ 앞");
ok(/background:#1a73e8"/.test(h) && /background:#ffff00/.test(h), "막대 = 종류의 마지막 색(글자 = 위에서 기억한 값 · 형광 = PPT 기본 노랑)");
ok(!/nx-cb/.test(F.html(["c"], { cls: "ib" })), "split 없으면 전의 단추 하나");
ok(/data-ncb-last="cell"/.test(F.html(["hl"], { split: { hl: "cell" } })), "시트 배경 = 표 칸 채움(cell) 종류");
const own = F.html(["c"], { cls: "clr", split: { ownBar: true }, label: () => '<span class="bar nx-cb-bar" id="colorBar"></span>', attr: () => 'data-t="color"' });
ok((own.match(/nx-cb-bar/g) || []).length === 1 && /id="colorBar"/.test(own) && /nx-cb-more" data-mark="c" data-t="color"/.test(own), "ownBar - 화면 막대 하나 · ▾ 에 화면 속성");

// 크기 칸
const sz = F.sizeHtml({ id: "selSize", first: "크기", value: 13 });
ok(/<input type="number" class="nx-size-in"[^>]*value="13"[^>]*placeholder="크기"/.test(sz), "숫자 칸 = 지금 값 · 빈 값 글");
ok(/data-nsz="1"/.test(sz) && /data-nsz="-1"/.test(sz), "▲▼");
ok(/<select class="nx-size-list" id="selSize"/.test(sz), "목록 select 가 화면 id 를 가진다");
ok(/<option value="13" selected>13<\/option>/.test(sz) && /<option value="">크기<\/option>/.test(sz), "목록에 없는 값도 끼워 넣고 고름 · 빈 값");
const sz2 = F.sizeHtml({ attr: 'data-f="size"', list: [10, 20], value: 15.0025, unit: "pt" });
ok(/value="15"/.test(sz2) && /data-f="size"/.test(sz2) && /nx-size-u">pt</.test(sz2), "소수 둘째 자리 · 속성 · 단위");
ok(/data-nsz-list="\[10,20\]"/.test(sz2), "목록을 단추가 안다(▲▼ 다음 값)");

// 글꼴
eq(F.FONT_ROLES.map(([k]) => k), ["body", "heading", "mono"], "역할 키 = body · heading · mono");
eq(F.roleIn("title"), "heading", "페이지 title → heading");
eq(F.roleIn("mono"), "mono", "다른 값 그대로");
const fh = F.fontHtml({ id: "f", first: "글꼴", value: "title", names: ["나눔고딕"] });
ok(/^<select id="f">/.test(fh) && /<option value="">글꼴<\/option>/.test(fh), "첫 줄 = first");
ok(/<option value="heading" selected>제목 글꼴<\/option>/.test(fh), "title 값은 제목 글꼴(heading)로 고름");
ok(/value="나눔고딕"/.test(fh), "글꼴 이름");
const f2 = F.fontHtml({ first: false, value: "body", attr: 'data-f="font"' });
ok(!/<option value="">/.test(f2) && /data-f="font"/.test(f2) && /<option value="body" selected>/.test(f2), "first false = 빈 줄 없음(슬라이드)");
ok(/<option value="" disabled selected>섞임<\/option>/.test(F.fontHtml({ mixed: true, value: "body" })), "섞임");
ok(!/^<select/.test(F.fontHtml({ inner: true })), "inner = option 만");

// 도형 칸(NexaShape.rows) - NexaColor 가 있으면 채움 · 선 색 = 분리형(종류 fill · line) · 선 굵기 끝 = 선 모양 분리형(lstyle · 단위)
const Sh = ctx.NexaShape, rr = Sh.rows({ shape: "rect", w: 10, h: 10, fill: "#ff0000", line: { c: "#00ff00", w: 2 } }, { unit: "px", lwUnit: "px" });
ok(/data-ncb-last="fill"[^>]*data-ns-last="fill"/.test(rr) && /nx-cb-more" data-ns-more="fill" data-now="#ff0000"/.test(rr), "채움 분리형(fill) · ▾ = data-ns-more(전과 같은 선택자)");
ok(/data-ncb-last="line"[^>]*data-ns-last="lc"/.test(rr), "선 색 분리형(line)");
ok(/data-ncb-last="lstyle"[^>]*data-ns-lstyle="1" data-lwu="px"/.test(rr) && /data-ns-lsmenu="1" data-lwu="px" data-now="\{&quot;w&quot;:1.5,&quot;dash&quot;:&quot;solid&quot;\}"/.test(rr), "선 모양 분리형 - 지금 값 pt(2px = 1.5pt)");
ok(/<div class="pseg" data-lwu="px">/.test(rr) && /data-ns="lw"[^>]*data-lwu="px">/.test(rr), "굵기 칸에 단위(마지막 선 모양은 pt 로 적는다)");
const ir = Sh.rows({ border: { c: "#333333", w: 1 } }, { kind: "image" });
ok(/data-ncb-last="line"[^>]*data-ns-last="bc"/.test(ir), "그림 테두리 색 = 선 종류");
console.log(`nexa_color_check: 통과 ${pass} · 실패 ${fail}`);
process.exitCode = fail ? 1 : 0;
