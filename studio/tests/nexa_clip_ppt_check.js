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
  reply = () => ({ ok: false, reason: "platform", off: true });
  C.pptPaste({ base: "", deck: "doc", png: file, plain: "", done: () => {}, fallback: () => fb++ }); await tick();
  t("붙여넣기 - off 면 그 뒤로 묻지 않음(false)", C.pptPaste({ base: "", deck: "doc", png: file, plain: "", done: () => {}, fallback: () => fb++ }) === false);
  store["nexa-clipNative"] = "0";
  t("끄기 스위치(nexa-clipNative = 0) - 덧붙이기 · 붙여넣기 모두 안 함", (() => { const n = calls.length; C.nativeSend({ deck: "d", marker: "abcdef", els: E }); return calls.length === n; })());
  console.log("RESULT " + (fail ? "FAIL" : "PASS"));
  process.exit(fail);
})();
