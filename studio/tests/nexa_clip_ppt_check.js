// PowerPoint 고유 형식 공용 길(nexa-clip.js) - 세 화면(슬라이드 · 페이지 · 시트)이 같이 쓰는 변환 · 서버 호출을 화면 없이(가짜 fetch) 확인한다
//   slideEls(공용 모형 → 슬라이드 요소 - 덧붙이기에 보냄) · tableObj · portableOf(서버가 바꾼 PowerPoint 도형 → 공용 모형 - 페이지 · 시트가 넣음) · unmark · markHtml
//   nativeSend(본문 · 끄기 규칙) · pptPaste(그림 해시 · 글 해시 · 성공 · 대체 · nomatch 세 번 뒤 끄기)
// 실행: node studio/tests/nexa_clip_ppt_check.js
const store = {}; global.window = global;
global.localStorage = { setItem: (k, v) => { store[k] = String(v); }, getItem: (k) => (k in store ? store[k] : null) };
global.location = { pathname: "/w/ws1-abc/page.html", href: "http://127.0.0.1:5599/w/ws1-abc/page.html" };
const nodeCrypto = require("crypto");
if (!global.crypto) global.crypto = nodeCrypto.webcrypto;
require(require("path").join(__dirname, "..", "nexa-clip.js"));
const C = NexaClip; let fail = 0; const t = (n, c, d) => { console.log((c ? "PASS " : "FAIL ") + n + (c || d === undefined ? "" : " :: " + JSON.stringify(d).slice(0, 700))); if (!c) fail = 1; };
const near = (a, b, d = 0.6) => typeof a === "number" && Math.abs(a - b) <= d;

// ---- 공용 모형 → 슬라이드 요소(덧붙이기에 보내는 꼴)
const P = [
  { kind: "shape", x: 0, y: 0, w: 200, h: 80, shape: "round", fill: "#1F4E79", line: { c: "#C00000", w: 1.5, dash: "dash" }, text: "상자", size: 12, bold: true, color: "#FFFFFF" },
  { kind: "shape", x: 0, y: 100, w: 150, h: 60, shape: "arrow", flip: true, head: "both", line: { c: "#333333", w: 2.25 } },
  { kind: "text", x: 220, y: 0, w: 300, h: 40, text: "글 상자", size: 10.5 },
  { kind: "image", x: 220, y: 60, w: 100, h: 50, src: "assets/images/a.png", url: "http://x/a.png", crop: [0.1, 0, 0, 0] },
  { kind: "table", x: 0, y: 200, w: 300, h: 56, rows: [["가", "나"], ["다", "라"]], colW: [100, 200], rowH: [28, 28], cells: [[{ b: true, bg: "#FFFF00", al: "center", size: 9 }, {}], [{}, { c: "#FF0000", va: "top" }]], spans: [{ r: 1, c: 0, rs: 1, cs: 2 }] },
  { kind: "other", x: 0, y: 0, w: 10, h: 10, label: "chart" },
];
const E = C.slideEls(P);
t("other 는 뺀다 · id 를 붙인다", E.length === 5 && E.every((e) => /^n\d+$/.test(e.id)), E.map((e) => e.type));
const r0 = E[0];
t("둥근 상자 → rect(반경) · 채움 · 테두리(pt → px) · 파선 · 글(pt → px) · 가운데", r0.type === "rect" && r0.radius > 0 && r0.fill === "#1F4E79" && r0.stroke === "#C00000" && near(r0.strokeWidth, 2) && r0.strokeDash === "dash"
  && r0.text === "상자" && near(r0.size, 16) && r0.bold && r0.color === "#FFFFFF" && r0.align === "center" && r0.valign === "middle", r0);
const a0 = E[1];
t("뒤집힌 화살표 → arrow 끝점(왼쪽 아래 → 오른쪽 위) · 머리 · 두께 3px", a0.type === "arrow" && a0.x1 === 0 && a0.y1 === 160 && a0.x2 === 150 && a0.y2 === 100 && a0.head === "both" && near(a0.width, 3) && a0.x === 0 && a0.y === 100 && a0.w === 150 && a0.h === 60, a0);
t("글 상자 → text(10.5pt = 14px · 위 정렬)", E[2].type === "text" && near(E[2].size, 14) && E[2].valign === "top", E[2]);
t("그림 → image(src · crop)", E[3].type === "image" && E[3].src === "assets/images/a.png" && E[3].crop[0] === 0.1, E[3]);
const tb = E[4], c00 = tb.rows[0].cells[0], c10 = tb.rows[1].cells[0], c11 = tb.rows[1].cells[1];
t("표 → table-obj(열 너비 · 행 높이 · 칸 서식 · 병합)", tb.type === "table-obj" && tb.cols.map((c) => c.w).join() === "100,200" && tb.rows.map((r) => r.h).join() === "28,28"
  && c00.bold && c00.fill === "#FFFF00" && c00.align === "center" && near(c00.size, 12) && c10.span && c10.span.join() === "1,2" && c11.color === "#FF0000" && c11.valign === "top", tb);
const t2 = C.tableObj({ kind: "table", x: 0, y: 0, rows: [["a"], ["b", "c"]] });
{ // 시트 칸 범위(F26) - 기울임 · 밑줄(줄마다 __…__) · 칸 선(borders · 3자리 색 펼침 · 격자선 그대로) · 병합
  const t3 = C.tableObj({ kind: "table", x: 0, y: 0, w: 200, h: 56, rows: [["가\n나", ""], ["다", "라"]], spans: [{ r: 0, c: 0, rs: 1, cs: 2 }],
    cells: [[{ i: true, u: true, bd: { t: "#000", b: { c: "#FF0000", w: 2 } } }, {}], [{ u: true }, { bd: { l: "#123456", x: "#000000" } }]] });
  const a = t3.rows[0].cells[0];
  t("공용 표 → table-obj - 기울임 · 밑줄 표기 · 칸 선 = 칸 bd(PG-134 ⑤ ⑥ - 전에는 borders) · 병합 · 격자선 유지(F26)", a.italic === true && a.v === "__가__\n__나__" && a.span.join() === "1,2" && t3.rows[1].cells[0] === "__다__"
    && JSON.stringify(a.bd) === JSON.stringify({ T: ["#000000", 1], B: ["#FF0000", 2] }) && JSON.stringify(t3.rows[1].cells[1]) === JSON.stringify({ v: "라", bd: { L: ["#123456", 1] } }) && !("borders" in t3) && t3.style.gridLines === true, t3);
  const t4 = C.tableObj({ kind: "table", x: 0, y: 0, rows: [["a"]], cells: [[{ b: true }]] });
  t("공용 표 → table-obj - 칸 선이 없으면 borders · 칸 bd 없음", !("borders" in t4) && !("bd" in t4.rows[0].cells[0]), t4);
  t("밑줄 표기는 portableOf 가 벗긴다(되돌리면 글 그대로)", C.portableOf([t3]).list[0].rows[0][0] === "가\n나");
}
t("너비 정보 없는 표 = 고른 열 · 모자란 칸은 빈 글", t2.cols.length === 2 && t2.rows[0].cells.join("|") === "a|" && t2.rows[1].cells.join("|") === "b|c", t2);

// ---- 서버가 바꾼 PowerPoint 도형(슬라이드 요소) → 공용 모형(페이지 · 시트)
const S = [
  { type: "rect", x: 10, y: 20, w: 200, h: 40, fill: "#BFBFBF", radius: 6, stroke: "#000000", strokeWidth: 1.33, text: "굵은 **강조** [[#FF0000|빨강]] *기울임* 별* 표", size: 13, bold: true, color: "#1A1A1A", align: "center" },
  { type: "text", x: 0, y: 70, w: 300, h: 30, text: "글 __밑줄__ ~~취소~~", size: 16 },
  { type: "arrow", x1: 300, y1: 100, x2: 100, y2: 50, color: "#ED7D31", width: 3, head: "end" },
  { type: "curve", x: 400, y: 0, w: 100, h: 200, points: [[0, 200], [50, 200], [50, 0], [100, 0]], color: "#ED7D31", width: 3, head: "end" },
  { type: "group", x: 500, y: 300, w: 100, h: 100, children: [{ type: "ellipse", x: 10, y: 10, w: 50, h: 50, fill: { gradient: { stops: [[0, "#00FF00"], [1, "#0000FF"]] } } }, { type: "shape", shape: "triangle", x: 60, y: 60, w: 40, h: 40, fill: "#123456" }] },
  { type: "image", x: 0, y: 400, w: 80, h: 40, src: "assets/images/20261213-clip-1.png" },
  { type: "table-obj", x: 0, y: 500, w: 200, h: 60, cols: [{ w: 80 }, { w: 120 }], rows: [{ h: 30, cells: [{ v: "**가**", bold: true, fill: "#FFFF00" }, "나"] }, { h: 30, cells: ["다", { v: "라", size: 16 }] }] },
];
const R = C.portableOf(S, "/w/ws1-abc"), L = R.list;
t("요소 수 = 상자 · 글 · 화살표 · 꺾은선 3조각 · 묶음 2 · 그림 · 표 = 10", L.length === 10, L.map((x) => x.kind + ":" + (x.shape || "")));
t("상자 - 둥근 · 채움 · 테두리(px → pt) · 글은 표기를 벗김 · 크기 pt · 가운데", L[0].shape === "round" && L[0].fill === "#BFBFBF" && near(L[0].line.w, 1, 0.01) && L[0].text === "굵은 강조 빨강 기울임 별*표" && near(L[0].size, 9.75, 0.3) && L[0].align === "center" && L[0].bold, L[0]);
t("글 상자 - 밑줄 · 취소선 표기 벗김", L[1].kind === "text" && L[1].text === "글 밑줄 취소" && near(L[1].size, 12), L[1]);
t("거꾸로 그린 화살표(오른쪽 아래 → 왼쪽 위) - 왼쪽 끝 기준 · 머리 start · 뒤집힘 없음", L[2].shape === "arrow" && L[2].x === 100 && L[2].y === 50 && L[2].w === 200 && L[2].h === 50 && L[2].head === "start" && !L[2].flip && near(L[2].line.w, 2.25, 0.3), L[2]);
const cv = L.slice(3, 6);
t("꺾은선 → 선 조각 3개(마지막만 화살 머리) · 절대 좌표", cv.length === 3 && cv[0].shape === "line" && cv[2].shape === "arrow" && cv[0].x === 400 && cv[0].y === 200 && cv[1].x === 450 && cv[1].h === 200 && cv[2].x === 450 && cv[2].y === 0, cv);
t("묶음 - 자식을 묶음 자리만큼 옮김 · 그라데이션 = 첫 색 · 기본 도형 = 사각형", L[6].shape === "ellipse" && L[6].x === 510 && L[6].y === 310 && L[6].fill === "#00FF00" && L[7].shape === "rect" && L[7].x === 560 && L[7].fill === "#123456", [L[6], L[7]]);
t("바꾸지 못한 것 알림 = 꺾은선 · 도형 모양", R.approx.includes("꺾은선 → 선 조각") && R.approx.includes("도형 모양 → 사각형"), R.approx);
t("그림 - src 그대로 · url = 작업 공간 기준 절대 주소", L[8].kind === "image" && L[8].src === "assets/images/20261213-clip-1.png" && L[8].url === "http://127.0.0.1:5599/w/ws1-abc/assets/images/20261213-clip-1.png", L[8]);
const T = L[9];
t("표 - 글(표기 벗김) · 칸 서식 · 열 너비 · 행 높이", T.kind === "table" && T.rows[0].join() === "가,나" && T.cells[0][0].b && T.cells[0][0].bg === "#FFFF00" && near(T.cells[1][1].size, 12) && T.colW.join() === "80,120" && T.rowH.join() === "30,30", T);
t("왕복(공용 모형 → 슬라이드 → 공용 모형) - 상자 자리 · 채움 · 글", (() => { const b = C.portableOf(C.slideEls([P[0]])).list[0]; return b.shape === "round" && b.x === 0 && b.w === 200 && b.fill === "#1F4E79" && b.text === "상자" && near(b.size, 12) && near(b.line.w, 1.5); })());
// ---- F1: PowerPoint 표의 병합 · 세로 맞춤 · 선 색도 공용 모형에(받는 페이지 · 시트가 되살린다) · 왕복(공용 모형 → 표 객체 → 공용 모형)에서 병합이 남는다
{
  const tp = C.portableOf([{ type: "table-obj", x: 0, y: 0, w: 300, h: 60, cols: [{ w: 100 }, { w: 200 }], style: { rule: "#8A8A8A" }, rows: [{ h: 30, cells: [{ v: "합침", span: [1, 2], valign: "top" }, ""] }, { h: 30, cells: ["가", { v: "나", valign: "middle" }] }] }]).list[0];
  t("F1 portableOf 표 - 병합(spans) · 세로 맞춤(위 · 가운데는 기본이라 뺌) · 선 색(rule)", JSON.stringify(tp.spans) === JSON.stringify([{ r: 0, c: 0, rs: 1, cs: 2 }]) && tp.cells[0][0].va === "top" && !("va" in tp.cells[1][1]) && tp.rule === "#8A8A8A", tp);
  const back = C.portableOf([C.tableObj(P[4])]).list[0];
  t("F1 왕복 - 공용 모형 표 → 표 객체 → 공용 모형: 병합 · 칸 서식 · 열 너비가 남는다", JSON.stringify(back.spans) === JSON.stringify(P[4].spans) && back.cells[0][0].b && back.cells[0][0].bg === "#FFFF00" && back.cells[1][1].va === "top" && back.colW.join() === "100,200", back);
  t("F1 옛 표(병합 없음)는 spans · rule 이 없다", !("spans" in L[9]) && !("rule" in L[9]), L[9]);
}
// ---- F1: 페이지 받는 길 - 공용 모형 표 → 공용 표 HTML(tableHtml) → 서식 있는 HTML 변환기(nexa-rich fromHtml)로 페이지 표 블록. 채움 · 굵게 · 맞춤 · 글자색 · 병합 · 열 너비 비율 · 선
{
  require(require("path").join(__dirname, "..", "nexa-rich.js"));
  const r = global.NexaRich.fromHtml(C.tableHtml(P[4])), tb = r && r.blocks.find((b) => b.type === "table");
  const c00 = tb && tb.rows[0].cells[0], c10 = tb && tb.rows[1].cells[0], c11 = tb && tb.rows[1].cells[1];
  t("F1 페이지 - 표 블록 하나 · 2행 · 열 너비 비율 1:2 · 선 있음", !!tb && tb.rows.length === 2 && tb.cols.join() === "33,67" && tb.border !== "none", tb);
  t("F1 페이지 - 칸 채움 · 굵게 · 가운데 맞춤", !!c00 && c00.fill === "#FFFF00" && c00.blocks[0].runs[0].b === true && c00.blocks[0].align === "center", c00);
  t("F1 페이지 - 병합(둘째 행 첫 칸 colspan 2 · 가려진 칸 없음)", !!c10 && c10.colspan === 2 && tb.rows[1].cells.length === 1 && !c11, tb && tb.rows[1]);
}
// ---- F3: PowerPoint 도형 길을 먼저 물을지(세 화면 공용 판정 pptAsk) · 만든 프로그램(appOf)
{
  const png = { type: "image/png" }, meta = (app) => `<html><head><meta name=ProgId content=${app}.Document><meta name=Generator content="Microsoft ${app} 15"></head><body>`;
  const PPTH = '<html><head><meta name=ProgId content=PowerPoint.Slide><meta name=Generator content="Microsoft PowerPoint 15"></head><body><p>상자 글</p></body></html>';
  t("F3 appOf - PowerPoint · Word · Excel · 모름", C.appOf(PPTH) === "powerpoint" && C.appOf(meta("Word") + "<p>x</p>") === "word" && C.appOf('<meta name=ProgId content=Excel.Sheet>') === "excel" && C.appOf("<p>x</p>") === "" && C.appOf("") === "");
  t("F3 pptAsk - PowerPoint 그림 + 글(글 있는 도형) = 묻는다", C.pptAsk({ html: PPTH, plain: "상자 글입니다", png }) === true);
  t("F3 pptAsk - PowerPoint 글만(그림 없음 · 4글자 이상) = 묻는다 · 3글자 이하 = 안 묻는다", C.pptAsk({ html: PPTH, plain: "상자 글입니다", png: null }) === true && C.pptAsk({ html: PPTH, plain: "상자", png: null }) === false);
  t("F3 pptAsk - 그림만(어느 프로그램이든) = 묻는다(전과 같다 - Word 그림 · 도형 DP-P86)", C.pptAsk({ html: "", plain: "", png }) === true && C.pptAsk({ html: meta("Word") + "<p></p>", plain: "", png }) === true);
  t("F12 textOverPic - Excel 칸(한 칸 · 범위) = 글 먼저 · 한 칸 표 HTML(출처 모름) = 글 먼저", C.textOverPic({ html: '<meta name=ProgId content=Excel.Sheet><table><tr><td>10</td></tr></table>', plain: "10\r\n" }) === true
    && C.textOverPic({ html: "<table><tr><td>가</td></tr></table>", plain: "가" }) === true);
  t("F12 textOverPic - Word 글 + 그림 · PowerPoint 도형(글 없음) · 갈무리 그림(글 · HTML 없음) · 두 칸 웹 표 = 거짓(그림 길 그대로)", C.textOverPic({ html: meta("Word") + "<p>글</p><img src=x>", plain: "글" }) === false
    && C.textOverPic({ html: "", plain: "" }) === false && C.textOverPic({ html: PPTH, plain: "" }) === false && C.textOverPic({ html: "<table><tr><td>가</td><td>나</td></tr></table>", plain: "가\t나" }) === false
    && C.textOverPic({ html: '<meta name=ProgId content=Excel.Sheet><table><tr><td></td></tr></table>', plain: "  " }) === false);
  t("F3 pptAsk - Word 의 보통 글(그림이 같이 와도) = 안 묻는다", C.pptAsk({ html: meta("Word") + "<p class=MsoNormal>보통 글입니다</p>", plain: "보통 글입니다", png }) === false);
  t("F3 pptAsk - Excel 칸 · 표가 든 HTML = 안 묻는다(표 길이 먼저)", C.pptAsk({ html: '<meta name=ProgId content=Excel.Sheet><table><tr><td>1</td></tr></table>', plain: "1234", png }) === false && C.pptAsk({ html: PPTH.replace("<p>상자 글</p>", "<table><tr><td>가</td><td>나</td></tr></table>"), plain: "가\t나 다", png }) === false);
  t("F3 pptAsk - Word 글 상자(VML 도형 · 그림이 아닌 것) = 묻는다 · Word 그림(_x0000_t75)과 도형 틀 선언(v:shapetype)만 = 안 묻는다",
    C.pptAsk({ html: meta("Word") + '<v:shapetype id="_x0000_t202"></v:shapetype><v:shape id="Text Box 1" type="#_x0000_t202"><v:textbox><p>상자 글</p></v:textbox></v:shape>', plain: "상자 글입니다", png }) === true
    && C.pptAsk({ html: meta("Word") + '<v:shapetype id="_x0000_t75"></v:shapetype><v:shape id="Picture 1" type="#_x0000_t75"><v:imagedata src="x.png"/></v:shape><p>그림 설명 글</p>', plain: "그림 설명 글", png }) === false);
  t("F3 pptAsk - nexa 개체 복사(표식) = 안 묻는다 · 출처 모를 글만 = 안 묻는다 · 출처 모를 그림 + 글 = 묻는다(슬라이드 전과 같다)",
    C.pptAsk({ html: '<div data-nexa-clip="abc123"></div><p>x</p>', plain: "글입니다", png }) === false && C.pptAsk({ html: "<p>웹 글입니다</p>", plain: "웹 글입니다", png: null }) === false && C.pptAsk({ html: "", plain: "그림과 글입니다", png }) === true);
}
t("unmark - 서식 표기 · 폭 없는 공백 제거", C.unmark("a**b**[[#123456|c]]​==d") === "abc==d", C.unmark("a**b**[[#123456|c]]​==d"));
const mk = C.markHtml("<html><body><table border=1><tr><td>x</td></tr></table></body></html>");
t("markHtml - 표에 표식 · id", /^[a-z0-9]{6,12}$/.test(mk.id) && mk.html.includes(`<table data-nexa-clip="${mk.id}" border=1>`), mk);
t("markHtml - 표가 없으면 앞에 표식 div", C.markHtml("<p>x</p>").html.startsWith('<div data-nexa-clip="'));

// ---- 서버 호출(가짜 fetch)
const calls = []; let reply = () => ({ ok: true });
global.fetch = (url, opt) => { calls.push({ url, body: JSON.parse(opt.body) }); return Promise.resolve({ ok: true, status: 200, json: () => Promise.resolve(reply(url)) }); };
const tick = () => new Promise((r) => setTimeout(r, 30));
(async () => {
  C.nativeSend({ base: "/w/ws1-abc", deck: "doc", marker: "abc123xyz", els: [{ type: "chart" }] });
  await tick();
  t("덧붙이기 - 차트도 보낸다(서버가 차트 부품을 싣는다)", calls.length === 1 && calls[0].body.els.length === 1 && calls[0].body.els[0].type === "chart", calls);
  C.nativeSend({ base: "/w/ws1-abc", deck: "doc", marker: "abc123xyz", els: [null, {}] });
  await tick();
  t("덧붙이기 - 요소가 없으면(type 없는 것뿐) 부르지 않음", calls.length === 1, calls);
  calls.length = 0;
  C.nativeSend({ base: "/w/ws1-abc", deck: "doc", marker: "abc123xyz", els: E, alive: () => true });
  await tick();
  t("덧붙이기 - /api/clip-native · 문서 · 표식 · 요소", calls.length === 1 && calls[0].url === "/w/ws1-abc/api/clip-native" && calls[0].body.deck === "doc" && calls[0].body.marker === "abc123xyz" && calls[0].body.els.length === 5, calls[0]);
  C.nativeSend({ base: "", deck: "doc", marker: "m2", els: E, alive: () => false });
  await tick();
  t("덧붙이기 - 그 사이 다른 것을 복사했으면(alive false) 부르지 않음", calls.length === 1);

  // 붙여넣기
  const png = Buffer.concat([Buffer.from("89504e470d0a1a0a", "hex"), Buffer.from("0000000049454e44ae426082", "hex")]);
  const file = { type: "image/png", arrayBuffer: () => Promise.resolve(new Uint8Array(Buffer.concat([png, Buffer.alloc(7)])).buffer) };
  const want = nodeCrypto.createHash("sha256").update(png).digest("hex");
  calls.length = 0; let got = null, fb = 0;
  reply = () => ({ ok: true, els: [{ type: "rect", x: 0, y: 0, w: 10, h: 10 }], skipped: ["차트"] });
  const r1 = C.pptPaste({ base: "/w/ws1-abc", deck: "doc", png: file, plain: "", done: (els, sk) => { got = [els, sk]; }, fallback: () => fb++ });
  await tick();
  t("붙여넣기 - 받음(true) · 그림 해시는 IEND 까지 · 성공이면 done(요소 · 바꾸지 못한 것)", r1 === true && calls.length === 1 && calls[0].url === "/w/ws1-abc/api/clip-paste" && calls[0].body.png === want && !calls[0].body.text && got && got[0].length === 1 && got[1][0] === "차트" && fb === 0, [calls[0], got, fb]);
  calls.length = 0;
  const r2 = C.pptPaste({ base: "", deck: "doc", png: null, plain: "가나", done: () => {}, fallback: () => fb++ });
  t("붙여넣기 - 그림 없고 글이 4글자 미만이면 묻지 않음(false)", r2 === false && calls.length === 0);
  reply = () => ({ ok: false, reason: "none" });
  C.pptPaste({ base: "", deck: "doc", png: null, plain: "가나다라\r\n", done: () => {}, fallback: () => fb++ });
  await tick();
  t("붙여넣기 - 글 해시(\\r\\n → \\n · 끝 줄바꿈 뗌) · none 이면 대체", calls[0].body.text === nodeCrypto.createHash("sha256").update("가나다라").digest("hex") && fb === 1, [calls[0], fb]);
  t("붙여넣기 - 차트를 받겠다는 표시(chart)는 준 화면만(기본은 없음 - 페이지 · 시트)", !("chart" in calls[0].body), calls[0]);
  { const n0 = calls.length, fb0 = fb; C.pptPaste({ base: "", deck: "doc", png: null, plain: "가나다라", chart: true, done: () => {}, fallback: () => fb++ }); await tick();
    t("붙여넣기 - chart: true 를 주면 본문에 싣는다(슬라이드)", calls.length === n0 + 1 && calls[n0].body.chart === true, calls[n0]); calls.splice(n0); fb = fb0; }
  reply = () => ({ ok: false, reason: "nomatch" });
  for (let i = 0; i < 2; i++) { C.pptPaste({ base: "", deck: "doc", png: file, plain: "", done: () => {}, fallback: () => fb++ }); await tick(); }
  t("붙여넣기 - 한 번이라도 됐으면 nomatch 로 끄지 않는다", C.pptPaste({ base: "", deck: "doc", png: file, plain: "", done: () => {}, fallback: () => fb++ }) === true);
  await tick();
  // Excel 수식(0.25.202) - R1C1 → A1 · 서버에서 받기(/api/clip-sheet)
  const RC = [["=R[-2]C+R[-1]C", 4, 1, "=B3+B4"], ["=SUM(R[-3]C:R[-1]C)", 3, 2, "=SUM(C1:C3)"], ["=R1C1*RC[-1]", 5, 3, "=$A$1*C6"], ["=ROUND(RC[1],2)", 0, 0, "=ROUND(B1,2)"],
    ["=\"R1C1\"&RC", 1, 1, "=\"R1C1\"&B2"], ["='My RC'!R2C3", 0, 0, "='My RC'!$C$2"], ["=SUM(R[-1]:R[1])", 4, 0, "=SUM(4:6)"], ["=SUM(C[1]:C[2])", 0, 0, "=SUM(B:C)"], ["=R[-1]C", 0, 0, null], ["=IF(R[-1]C>0,R[-1]C,0)", 9, 26, "=IF(AA9>0,AA9,0)"]];
  const rcBad = RC.filter(([f, r, c, w]) => C.r1c1ToA1(f, r, c) !== w).map(([f, r, c]) => [f, C.r1c1ToA1(f, r, c)]);
  t(`R1C1 → A1 - 상대 · 절대 · 범위 · 행/열 전체 · 글 · 시트 이름 · 함수 이름 · 밖으로 나감(${RC.length}사례)`, !rcBad.length, rcBad);
  calls.length = 0; reply = () => ({ ok: true, formulas: [[1, 0, "=R[-1]C*2"]], rows: 2, cols: 1 });
  const xf = await C.xlFormulas({ base: "/w/ws1-abc", deck: "doc", plain: "10\r\n20\r\n" });
  t("Excel 수식 받기 - 글 해시 · 결과", calls.length === 1 && calls[0].url === "/w/ws1-abc/api/clip-sheet" && calls[0].body.text === nodeCrypto.createHash("sha256").update("10\n20").digest("hex") && xf && xf.formulas[0][2] === "=R[-1]C*2", [calls[0], xf]);
  calls.length = 0;
  t("Excel 수식 받기 - 글이 짧으면 묻지 않음", (await C.xlFormulas({ base: "", deck: "doc", plain: "1\t2" })) === null && calls.length === 0);
  reply = () => ({ ok: false, reason: "none" });
  t("Excel 수식 받기 - 형식 없으면 null", (await C.xlFormulas({ base: "", deck: "doc", plain: "가나다라" })) === null);
  // 시트 → Excel(0.25.202) - A1 → R1C1 · XML Spreadsheet · 서버에 덧붙이기
  const AR = [["=B3+B4", 4, 1, "=R[-2]C+R[-1]C"], ["=SUM(C1:C3)", 3, 2, "=SUM(R[-3]C:R[-1]C)"], ["=$A$1*C6", 5, 3, "=R1C1*RC[-1]"], ["=ROUND(B1,2)", 0, 0, "=ROUND(RC[1],2)"], ["=\"B2\"&B2", 1, 1, "=\"B2\"&RC"],
    ["='My B2'!$C$2", 0, 0, "='My B2'!R2C3"], ["=SUM(4:6)", 4, 0, "=SUM(R[-1]:R[1])"], ["=SUM(B:C)", 0, 0, "=SUM(C[1]:C[2])"], ["=LOG10(A1)", 0, 1, "=LOG10(RC[-1])"], ["=SUM(표1[금액])", 0, 0, null], ["=H2#", 0, 0, null], ["=Sheet2!A$1", 2, 2, "=Sheet2!R1C[-2]"]];
  const arBad = AR.filter(([f, r, c, w]) => C.a1ToR1C1(f, r, c) !== w || (w && C.r1c1ToA1(w, r, c) !== f)).map(([f, r, c]) => [f, C.a1ToR1C1(f, r, c)]);
  t(`A1 → R1C1 · 되돌리기 같음 - 구조적 참조 · 넘친 범위는 null(${AR.length}사례)`, !arBad.length, arBad);
  const xx = C.xlsXml({ rows: [[{ v: 10, b: true, fill: "#FFFF00", bd: { t: "#000000" } }, { v: "합침 & <x>" }, null], [{ v: 20, f: "=A1*2", fmt: "#,##0\"원\"" }, { v: true }, { v: "a\nb", wrap: true, font: "궁서", size: 12 }]],
    r0: 3, c0: 2, merges: [{ r: 0, c: 1, rs: 1, cs: 2 }], colW: [96, 64, 64], rowH: [24, 30], sheet: "시트<1>" });
  t("XML Spreadsheet - 병합 · 수식 R1C1(원래 자리 기준) · 형식 · 서식 · 줄바꿈 · 이스케이프 · 열 너비 · 행 높이",
    /ss:MergeAcross="1"/.test(xx) && /ss:Formula="=R\[-4\]C\[-2\]\*2"/.test(xx) && /<NumberFormat ss:Format="#,##0&quot;원&quot;"\/>/.test(xx) && /ss:Bold="1"/.test(xx) && /<Interior ss:Color="#FFFF00" ss:Pattern="Solid"\/>/.test(xx)
    && /<Border ss:Position="Top"/.test(xx) && /a&#10;b/.test(xx) && /합침 &amp; &lt;x&gt;/.test(xx) && /ss:Width="72"/.test(xx) && /ss:Height="22.5"/.test(xx) && /ss:Name="시트&lt;1&gt;"/.test(xx) && /<Data ss:Type="Boolean">1<\/Data>/.test(xx), xx.slice(0, 1600));
  t("XML Spreadsheet - 5만 칸 넘으면 null", C.xlsXml({ rows: Array.from({ length: 300 }, () => new Array(200).fill(null)) }) === null);
  calls.length = 0; reply = () => ({ ok: true });
  C.xlsSend({ base: "/w/ws1-abc", deck: "doc", marker: "abcdef12", xml: xx }); await tick();
  t("Excel 형식 덧붙이기 - 표식 · XML 을 서버에", calls.length === 1 && calls[0].url === "/w/ws1-abc/api/clip-xls" && calls[0].body.marker === "abcdef12" && calls[0].body.xml === xx, calls[0]);
  t("Excel 형식 덧붙이기 - excel 플래그를 안 주면 본문에 excel 키 없음(= XML Spreadsheet)", !("excel" in calls[0].body), calls[0].body);
  calls.length = 0; C.xlsSend({ base: "", deck: "doc", marker: "abcdef12", xml: xx, excel: false }); await tick();
  t("Excel 형식 덧붙이기 - excel: false 면 본문에 excel: false(서버가 NexaSlide XML Spreadsheet 로 · PG-136 E6)", calls.length === 1 && calls[0].body.excel === false, calls[0] && calls[0].body);
  calls.length = 0; C.xlsSend({ base: "", deck: "doc", marker: "abcdef12", xml: xx, excel: true }); await tick();
  t("Excel 형식 덧붙이기 - excel: true 는 키를 싣지 않음", calls.length === 1 && !("excel" in calls[0].body), calls[0] && calls[0].body);
  // xlsFontKeeps - XML Spreadsheet 글자색이 그대로 가는가(Excel 기본 56색 팔레트 · 색 없음 = 참)
  const FK = [[[[{ color: "#FF0000" }, { color: "#fff" }], [null, {}]], true], [[[{ color: "#C00000" }]], false], [[[{ color: "#c00000" }]], false], [[[{ color: "#003366" }, { v: 1 }]], true], [[], true], [[[{ color: "#1F4E79" }], [{ color: "#FFFFFF" }]], false]];
  const fkBad = FK.filter(([rows, w]) => C.xlsFontKeeps(rows) !== w).map(([rows]) => [JSON.stringify(rows), C.xlsFontKeeps(rows)]);
  t("xlsFontKeeps - 팔레트 색(대소문자 · 3자리) · 색 없음 = 참 / #C00000 · #1F4E79 = 거짓", fkBad.length === 0, fkBad);
  // xlHtmlFormula(f, r, c, i, j) - 원래 자리 (r, c) 의 수식 → 표 왼쪽 위 = A1 기준 A1(표 안 자리 i, j). 절대 참조 · 표 왼쪽 · 위 밖 참조면 null
  const HF = [["=SUM(B2:B3)", 3, 1, 3, 1, "=SUM(B2:B3)"], ["=C3+C4", 4, 2, 3, 1, "=B2+B3"], ["=$A$1+A2", 2, 0, 2, 0, null], ["=A$1", 1, 0, 1, 0, null], ["=A2", 1, 1, 1, 0, null], ["=B1", 2, 1, 0, 0, null],
    ['="R1C1"&A1', 1, 0, 1, 0, '="R1C1"&A1'], ["=D5*2", 4, 2, 0, 0, "=B1*2"], ["12", 0, 0, 0, 0, null], ["", 0, 0, 0, 0, null]];
  const hfBad = HF.filter(([f, r, c, i, j, w]) => C.xlHtmlFormula(f, r, c, i, j) !== w).map(([f, r, c, i, j, w]) => [f, [r, c, i, j], C.xlHtmlFormula(f, r, c, i, j), w]);
  t("xlHtmlFormula - 표 기준 A1 로 옮김 · $ 절대 참조 → null · 표 왼쪽 · 위 밖 → null · 글 안 \"R1C1\" 무시 · 수식 아님 → null", hfBad.length === 0, hfBad);
  // PG-181 xlHtmlBack(x:fmla, i, j, fns) - xlHtmlFormula 의 반대: 표 기준 A1 → R1C1(받는 쪽이 붙인 자리에서 r1c1ToA1) · 절대 참조 · 모르는 함수 · 수식 아님 → null
  const FNS = ["SUM", "IF", "TEXTJOIN"];
  const HB = [["=SUM(B2:B3)", 3, 1, FNS, "=SUM(R[-2]C:R[-1]C)"], ["=$A$1+A2", 2, 0, FNS, null], ["=MYFN(A1)", 1, 0, FNS, null], ["=MYFN(A1)", 1, 0, null, "=MYFN(R[-1]C)"], ["=_xlfn.TEXTJOIN(\",\",1,A1:A2)", 2, 0, FNS, "=_xlfn.TEXTJOIN(\",\",1,R[-2]C:R[-1]C)"],
    ['="SUM(x)"&A1', 1, 0, [], '="SUM(x)"&R[-1]C'], ["12", 0, 0, FNS, null], ["", 0, 0, FNS, null], [null, 0, 0, FNS, null]];
  const hbBad = HB.filter(([f, i, j, fns, w]) => C.xlHtmlBack(f, i, j, fns) !== w).map(([f, i, j, fns, w]) => [f, [i, j], C.xlHtmlBack(f, i, j, fns), w]);
  t("PG-181 xlHtmlBack - R1C1 · $ 절대 참조 → null · 모르는 함수 → null(fns 없으면 보지 않음) · _xlfn. 접두사 떼고 · 글 안 함수 이름 무시 · 수식 아님 → null", hbBad.length === 0, hbBad);
  const rt = C.xlHtmlBack(C.xlHtmlFormula("=C3+C4", 4, 2, 3, 1), 3, 1, null), rtA1 = rt && C.r1c1ToA1(rt, 10, 5);
  t("PG-181 왕복 - 복사(C5 =C3+C4 · 표 B2:C5) → x:fmla → 붙인 자리 F11 = F9+F10", rtA1 === "=F9+F10", [rt, rtA1]);
  reply = () => ({ ok: false, reason: "platform", off: true });
  C.pptPaste({ base: "", deck: "doc", png: file, plain: "", done: () => {}, fallback: () => fb++ }); await tick();
  t("붙여넣기 - off 면 그 뒤로 묻지 않음(false)", C.pptPaste({ base: "", deck: "doc", png: file, plain: "", done: () => {}, fallback: () => fb++ }) === false);
  { // F10 · F11 - 낮춰 붙일 때의 까닭 알림(onNotice · 열쇠마다 한 번) · Excel 수식 상태(XL)가 PowerPoint 붙여넣기(PPT.pOff)와 따로 - 새로 읽은 모듈(상태 처음부터)
    const P = require("path").join(__dirname, "..", "nexa-clip.js"); delete require.cache[require.resolve(P)]; require(P);
    const D = global.NexaClip, notes = []; D.onNotice((m) => notes.push(m));
    global.__nxNoticeMs = 60;  // 한 번뿐인 까닭 알림은 늦게 뜬다(PG-173) - 시험에서는 60ms
    const late = () => new Promise((r) => setTimeout(r, 120));
    reply = (url) => (url.endsWith("/api/clip-paste") ? { ok: false, reason: "platform", off: true } : { ok: false, reason: "none" });
    D.pptPaste({ base: "", deck: "doc", png: file, plain: "", done: () => {}, fallback: () => {} }); await tick();
    t("PG-173 까닭 알림(한 번뿐)은 바로 뜨지 않고 늦게 - 대체 길의 결과 알림이 먼저 보이게", notes.length === 0, notes); await late();
    t("F10 받기 - 서버가 못 함(platform) = 끄고 까닭 한 번", notes.length === 1 && /서버 PC 에서 편집할 때만 읽힙니다/.test(notes[0]) && D.pptPaste({ base: "", deck: "doc", png: file, plain: "", done: () => {}, fallback: () => {} }) === false, notes);
    calls.length = 0; const x0 = await D.xlFormulas({ base: "", deck: "doc", plain: "가나다라" });
    t("F11 - PowerPoint 붙여넣기를 꺼도 Excel 수식은 따로 묻는다(XL)", x0 === null && calls.length === 1 && calls[0].url === "/api/clip-sheet", calls);
    reply = () => ({ ok: false, reason: "nomatch" });
    for (let i = 0; i < 3; i++) await D.xlFormulas({ base: "", deck: "doc", plain: "가나다라" });
    calls.length = 0; await late();
    t("F11 - nomatch = 값으로 붙였다는 까닭 한 번(세 번 와도 한 번) · 세 번 뒤 묻지 않음", notes.filter((m) => /수식 대신 값으로/.test(m)).length === 1 && (await D.xlFormulas({ base: "", deck: "doc", plain: "가나다라" })) === null && calls.length === 0, notes);
    const keep = global.fetch; global.fetch = () => new Promise(() => {});
    const P2 = require.resolve(P); delete require.cache[P2]; require(P); const E2 = global.NexaClip, n2 = []; E2.onNotice((m) => n2.push(m));
    t("F11 - 시간을 넘기면 null · 그때마다 짧게 알림", (await E2.xlFormulas({ base: "", deck: "doc", plain: "가나다라", wait: 20 })) === null && (await E2.xlFormulas({ base: "", deck: "doc", plain: "가나다라", wait: 20 })) === null && n2.filter((m) => /제때 받지 못해/.test(m)).length === 2, n2);
    { const k0 = n2.length; t("PG-181 quiet - x:fmla 로 수식을 되살리면 시간을 넘겨도 값으로 붙였다는 알림을 내지 않음", (await E2.xlFormulas({ base: "", deck: "doc", plain: "가나다라", wait: 20, quiet: true })) === null && n2.length === k0, n2.slice(k0)); }
    global.fetch = keep; reply = () => ({ ok: false, reason: "gone" });
    for (let i = 0; i < 3; i++) { E2.nativeSend({ base: "", deck: "doc", marker: "abcdef12", els: E }); await tick(); }
    await late();
    t("F10 보내기 - gone 세 번 = 끄고 까닭 한 번(PowerPoint 에 그림 · HTML 로)", n2.filter((m) => /서버 PC 에서 복사할 때만 실립니다/.test(m)).length === 1, n2);
    reply = () => ({ ok: false, reason: "nomatch" }); const n3 = n2.length;
    E2.pptPaste({ base: "", deck: "doc", png: null, plain: "가나다라", html: '<meta name=Generator content="Microsoft PowerPoint 15">x', done: () => {}, fallback: () => {} }); await tick(); await late();
    { // PG-173 후속 - 까닭 알림 대기 중 짧은 알림 → 짧은 것 먼저 · 까닭은 그 시각부터 다시 한 간격 뒤 · 까닭 둘은 차례로(이어 붙이지 않음)
      const P3 = require.resolve(P); delete require.cache[P3]; require(P); const Q = global.NexaClip, q = [], at = []; const t0 = Date.now();
      Q.onNotice((m) => { q.push(m); at.push(Date.now() - t0); });
      Q.notice("r1", "까닭1"); Q.notice("r2", "까닭2"); await new Promise((r) => setTimeout(r, 40)); Q.notice("s", "짧은", false);
      t("PG-173 후속 - 대기 중 짧은 알림은 바로 · 까닭은 아직", q.join("|") === "짧은", q);
      await new Promise((r) => setTimeout(r, 40));
      t("PG-173 후속 - 처음 잰 시각(60ms)이 지나도 까닭은 미뤄짐(짧은 알림 뒤 60ms)", q.join("|") === "짧은", [q, at]);
      await late(); await late();
      t("PG-173 후속 - 순서 = 짧은 → 까닭1 → 까닭2 · 까닭끼리도 한 간격", q.join("|") === "짧은|까닭1|까닭2" && at[1] - at[0] >= 50 && at[2] - at[1] >= 50, [q, at]);
    }
    { // bump - 편집기 토스트(nexa-shell)가 부른다: 대기 중이면 다시 잼 · 까닭이 그 토스트로 떠서 bump 가 되돌아와도 다음 까닭은 한 간격 뒤(끝없이 밀리지 않음)
      const P4 = require.resolve(P); delete require.cache[P4]; require(P); const Q = global.NexaClip, q = [], at = []; const t0 = Date.now();
      Q.onNotice((m) => { q.push(m); at.push(Date.now() - t0); Q.bump(); });  // 까닭이 토스트로 뜨면 토스트가 bump
      t("bump - 대기 없으면 아무것도 안 함", (Q.bump(), q.length === 0), q);
      Q.notice("a", "까닭A"); Q.notice("b", "까닭B"); await new Promise((r) => setTimeout(r, 40)); Q.bump();  // 편집기 결과 알림
      await new Promise((r) => setTimeout(r, 40));
      t("bump - 편집기 알림 뒤 다시 잼(처음 잰 60ms 가 지나도 아직)", q.length === 0, [q, at]);
      await late(); await late();
      t("bump - 까닭 토스트의 bump 가 되돌아와도 A → B 차례 · 한 간격씩 · 둘 다 뜸", q.join("|") === "까닭A|까닭B" && at[0] >= 90 && at[1] - at[0] >= 50, [q, at]);
      t("baseUrl - 작업 공간 뿌리 절대 주소(끝 /) · 빈 base = 서버 뿌리(D1)", ((o) => Q.baseUrl("/w/ws1") === o + "/w/ws1/" && Q.baseUrl("") === o + "/" && Q.baseUrl("/w/ws1/") === o + "/w/ws1/")(new URL(global.location ? global.location.href : "http://localhost/").origin), [Q.baseUrl("/w/ws1"), Q.baseUrl("")]);
    }
    delete global.__nxNoticeMs;
    t("F10 받기 - PowerPoint 가 올린 HTML 인데 nomatch = 첫 번에 까닭 알림", n2.length === n3 + 1 && /그림\(또는 글\)으로 붙습니다/.test(n2[n3]), n2);
  }
  { // F13 · F25 (클립보드 누락 P3 1차) - 새 모듈 상태로
    const PP = require("path").join(__dirname, "..", "nexa-clip.js"); delete require.cache[require.resolve(PP)]; require(PP);
    const Q = global.NexaClip, q = [], waitN = () => new Promise((r) => setTimeout(r, 60));
    global.__nxNoticeMs = 10; Q.onNotice((m) => q.push(m));
    let fb2 = 0; reply = () => ({ ok: false, reason: "empty", skipped: ["차트"] });
    Q.pptPaste({ base: "", deck: "doc", png: file, plain: "", done: () => {}, fallback: () => fb2++ }); await tick(); await waitN();
    t("F13 차트만(서버가 차트를 빼 남은 것 없음 · empty) = 그림 대체 + '차트는 그림으로' 알림(결과 알림 뒤)", fb2 === 1 && q.length === 1 && /^차트는 그림으로 넣었습니다/.test(q[0]), [fb2, q]);
    Q.pptPaste({ base: "", deck: "doc", png: file, plain: "", done: () => {}, fallback: () => fb2++ }); await tick(); await waitN();
    t("F13 차트 알림은 붙일 때마다(한 번뿐이 아님)", fb2 === 2 && q.length === 2, q);
    reply = () => ({ ok: false, reason: "empty", skipped: [] });
    Q.pptPaste({ base: "", deck: "doc", png: file, plain: "", done: () => {}, fallback: () => fb2++ }); await tick(); await waitN();
    reply = () => ({ ok: false, reason: "empty", skipped: ["차트"] });
    Q.pptPaste({ base: "", deck: "doc", png: null, plain: "가나다라마", done: () => {}, fallback: () => fb2++ }); await tick(); await waitN();
    t("F13 - 빠진 것이 차트가 아니거나 그림이 없으면(글로 대체) 알리지 않음", fb2 === 4 && q.length === 2, q);
    q.length = 0;
    t("F25 bigNote - 그림 · PowerPoint 표 상한(pic) = 한 번만", Q.bigNote("pic") === true && Q.bigNote("pic") === false, q);
    await waitN();
    t("F25 bigNote - 알림 글", q.length === 1 && /^범위가 커서 그림 · PowerPoint 표 형식은 싣지 않았습니다/.test(q[0]), q);
    store["nexa-clipNative"] = "0";
    t("F25 bigNote - 고유 형식을 끈 때 xls · native 는 알리지 않음(그림은 그림이 켜져 있으면 알림)", Q.bigNote("xls") === false && Q.bigNote("native") === false, q);
    store["nexa-clipNative"] = "1";
    const n0 = calls.length; Q.nativeSend({ base: "", deck: "doc", marker: "big123", els: [{ type: "text", text: "x".repeat(3600000) }] }); await waitN();
    t("F25 nativeSend 본문 상한(3.5MB) - 보내지 않고 한 번 알림", calls.length === n0 && q.some((m) => /^복사한 것이 커서 PowerPoint 고유 형식은/.test(m)), q);
    Q.xlsSend({ base: "", deck: "doc", marker: "big123", xml: "x".repeat(3600000) }); await waitN();
    t("F25 xlsSend 본문 상한 - 보내지 않고 한 번 알림", calls.length === n0 && q.some((m) => /^범위가 커서 Excel 형식은/.test(m)), q);
    delete global.__nxNoticeMs;
  }
  store["nexa-clipNative"] = "0";
  t("끄기 스위치(nexa-clipNative = 0) - 덧붙이기 · 붙여넣기 모두 안 함", (() => { const n = calls.length; C.nativeSend({ deck: "d", marker: "abcdef", els: E }); return calls.length === n; })());
  console.log("RESULT " + (fail ? "FAIL" : "PASS"));
  process.exit(fail);
})();
