// nexa_rich_check.js - nexa-rich.js(서식 있는 HTML ↔ 페이지 블록) 단위 시험. node 만으로(브라우저 없이) 돈다.
//   node studio/tests/nexa_rich_check.js  → 마지막 줄 PASS n/n | FAIL
"use strict";
const path = require("path");
require(path.join(__dirname, "..", "nexa-rich.js"));
const R = globalThis.NexaRich;
let ok = 0, bad = 0;
const t = (name, cond, info) => { if (cond) ok++; else { bad++; console.log("FAIL", name, info === undefined ? "" : JSON.stringify(info).slice(0, 600)); } };
const strip = (bs) => JSON.parse(JSON.stringify(bs, (k, v) => (k === "id" ? undefined : v)));

// 1. Word 꼴 - 제목 · 목록(mso-list · 기호 글로 번호/글머리) · 서식 · 기본 글꼴/크기 빼기 · 빈 문단(o:p)
const word = `<html xmlns:o="urn:schemas-microsoft-com:office:office"><head><style><!--
p.MsoNormal, li.MsoNormal {margin:0cm; font-size:10.0pt; font-family:"맑은 고딕";}
h1 {font-size:16.0pt; font-family:"맑은 고딕"; font-weight:bold;}
p.MsoListParagraph {margin-left:40.0pt;}
--></style></head><body lang=KO><!--StartFragment-->
<h1>가짜 제목<o:p></o:p></h1>
<p class=MsoNormal>보통 <b>굵게</b> <span style='color:#C00000'>빨강</span> <span style='font-family:"궁서"'>궁서</span> <span style='font-size:14.0pt'>크게</span><o:p></o:p></p>
<p class=MsoNormal><o:p>&nbsp;</o:p></p>
<p class=MsoListParagraph style='margin-left:40.0pt;text-indent:-20.0pt;mso-list:l0 level1 lfo1'><![if !supportLists]><span style='mso-list:Ignore'>1.<span style='font:7.0pt "Times New Roman"'>&nbsp;&nbsp; </span></span><![endif]>첫 번호</p>
<p class=MsoListParagraph style='margin-left:60.0pt;text-indent:-20.0pt;mso-list:l0 level2 lfo1'><![if !supportLists]><span style='font-family:Wingdings;mso-list:Ignore'>§<span>&nbsp; </span></span><![endif]>안쪽 글머리</p>
<p class=MsoNormal align=center style='text-align:center;background:#D9D9D9'>가운데 음영 <span style='background:yellow;mso-highlight:yellow'>형광</span> <a href="https://example.com/x">링크</a> H<sub>2</sub>O</p>
<!--EndFragment--></body></html>`;
const a = R.fromHtml(word);
t("word: 결과", a && a.blocks.length === 6 && a.rich, a && strip(a.blocks));
const [h, p1, empty, l1, l2, c1] = (a && a.blocks) || [];
t("word: 제목 h1 · 크기·굵게는 스타일에", h && h.style === "h1" && h.runs.length === 1 && h.runs[0].t === "가짜 제목" && !h.runs[0].size && !h.runs[0].b, h);
t("word: 굵게", p1 && p1.runs.some((r) => r.t === "굵게" && r.b), p1 && p1.runs);
t("word: 색", p1 && p1.runs.some((r) => r.t === "빨강" && r.c === "#C00000"), p1 && p1.runs);
t("word: 다른 글꼴만 남김", p1 && p1.runs.some((r) => r.t === "궁서" && r.font === "궁서") && !p1.runs.some((r) => r.font === "맑은 고딕"), p1 && p1.runs);
t("word: 다른 크기만 남김", p1 && p1.runs.some((r) => r.t === "크게" && r.size === 14) && !p1.runs.some((r) => r.size === 10), p1 && p1.runs);
t("word: 빈 문단(o:p &nbsp;)", empty && empty.type === "p" && empty.runs.length === 0, empty);
t("word: 번호 목록 수준 0 · 기호 글 빠짐", l1 && l1.list && l1.list.kind === "number" && l1.list.level === 0 && l1.runs.map((r) => r.t).join("") === "첫 번호" && !l1.indent, l1);
t("word: 글머리 수준 1", l2 && l2.list && l2.list.kind === "bullet" && l2.list.level === 1 && l2.runs.map((r) => r.t).join("") === "안쪽 글머리", l2);
t("word: 가운데 · 문단 음영", c1 && c1.align === "center" && c1.fill === "#D9D9D9", c1);
t("word: 형광 · 링크 · 아래 첨자", c1 && c1.runs.some((r) => r.t === "형광" && r.hl === "#FFFF00") && c1.runs.some((r) => r.t === "링크" && r.link === "https://example.com/x") && c1.runs.some((r) => r.t === "2" && r.sub), c1 && c1.runs);

// 2. 표 - 병합 · 열 너비 · 칸 채움 · 세로 맞춤 · 머리글(th) · 칸 안 문단 두 개
const tbl = `<table border=1 style='border-collapse:collapse'><thead><tr><th width=200>머리 A</th><th width=100>머리 B</th></tr></thead>
<tr><td colspan=2 style='background:#FFF2CC;vertical-align:middle'><p>합친 칸</p><p><i>둘째 줄</i></p></td></tr>
<tr><td rowspan=2>세로</td><td>x</td></tr><tr><td>y</td></tr></table>`;
const b = R.fromHtml(tbl), tb = b && b.blocks[0];
t("표: 블록", tb && tb.type === "table" && tb.rows.length === 4, b && strip(b.blocks));
t("표: 열 너비 비율 2:1", tb && tb.cols.length === 2 && Math.abs(tb.cols[0] / tb.cols[1] - 2) < 0.1, tb && tb.cols);
t("표: 머리글 행 · th 굵게", tb && tb.rows[0].head && tb.rows[0].cells[0].blocks[0].runs[0].b, tb && tb.rows[0]);
t("표: 가로 병합 · 채움 · 가운데", tb && tb.rows[1].cells.length === 1 && tb.rows[1].cells[0].colspan === 2 && tb.rows[1].cells[0].fill === "#FFF2CC" && tb.rows[1].cells[0].valign === "middle", tb && tb.rows[1]);
t("표: 칸 안 문단 둘 · 기울임", tb && tb.rows[1].cells[0].blocks.length === 2 && tb.rows[1].cells[0].blocks[1].runs[0].i, tb && tb.rows[1].cells[0].blocks);
t("표: 세로 병합", tb && tb.rows[2].cells[0].rowspan === 2 && tb.rows[3].cells.length === 1, tb && tb.rows.slice(2));
t("표: 테두리 있음(기본)", tb && tb.border === undefined, tb && tb.border);

// 3. 그림 - 그림만 있는 문단 = 그림 블록(크기 mm) · 글 사이 그림 = 글자처럼
const img = `<p align=center style='text-align:center'><img width=192 height=96 src="file:///C:/Users/x/AppData/Local/Temp/msohtmlclip1/01/clip_image001.png" alt="가짜"></p><p>앞 <img src="data:image/png;base64,AAAA" width=48> 뒤</p>`;
const c = R.fromHtml(img);
t("그림: 블록", c && c.blocks[0].type === "image" && /clip_image001/.test(c.blocks[0].src) && Math.abs(c.blocks[0].w - 50.8) < 0.2 && c.blocks[0].align === "center" && c.blocks[0].alt === "가짜", c && strip(c.blocks));
t("그림: 글자처럼", c && c.blocks[1].runs.length === 3 && c.blocks[1].runs[1].img && c.blocks[1].runs[1].t === "\uFFFC", c && c.blocks[1]);
t("그림: 목록", c && R.imageSrcs(c.blocks).length === 2, c && R.imageSrcs(c.blocks));
const dropped = c ? R.mapImages(c.blocks, (s) => (/^file:/.test(s) ? "assets/images/a.png" : null)) : -1;
t("그림: 바꾸기 · 못 올린 것 빼기", dropped === 1 && c.blocks[0].src === "assets/images/a.png" && c.blocks[1].runs.length === 2, c && strip(c.blocks));

// 4. 웹 목록(ul/ol 겹침 · li 안 p)
const web = `<ul><li>하나</li><li><p>둘</p><ol><li>둘-가</li></ol></li></ul><p>끝</p>`;
const d = R.fromHtml(web);
t("웹 목록", d && d.blocks.length === 4 && d.blocks[0].list.kind === "bullet" && d.blocks[1].list.level === 0 && d.blocks[2].list.kind === "number" && d.blocks[2].list.level === 1 && !d.blocks[3].list, d && strip(d.blocks));

// 5. 서식 없는 HTML → rich false(글 붙여넣기로 가도 된다)
const e = R.fromHtml("<html><body><!--StartFragment--><span>그냥 글</span><br>둘째 줄<!--EndFragment--></body></html>");
t("서식 없음 → rich false", e && !e.rich && e.blocks.length === 1 && e.blocks[0].runs[0].t === "그냥 글\n둘째 줄", e);

// 6. Excel 꼴 표(.xl 규칙 · col 너비 · 굵게 · 채움) · 테두리 없음
const xl = `<html><head><style>.xl65{font-weight:700;background:#DDEBF7;}</style></head><body><table border=0><col width=128><col width=64><tr><td class=xl65>항목</td><td x:num>12</td></tr></table></body></html>`;
const f = R.fromHtml(xl), ft = f && f.blocks[0];
t("엑셀 표", ft && ft.type === "table" && ft.border === "none" && ft.rows[0].cells[0].fill === "#DDEBF7" && ft.rows[0].cells[0].blocks[0].runs[0].b && Math.abs(ft.cols[0] / ft.cols[1] - 2) < 0.1, f && strip(f.blocks));

// 7. flat(표 칸 · 글 상자 안) - 표는 문단으로
const g = R.fromHtml(tbl, { flat: true });
t("flat: 표 → 문단", g && g.blocks.every((x) => x.type === "p") && g.blocks.some((x) => x.runs.some((r) => r.t === "합친 칸")), g && strip(g.blocks));

// 8. 페이지 → HTML → 페이지(이 편집기끼리는 블록 그대로 · id 만 새로)
const doc = [
  { id: "b1", type: "p", style: "h1", runs: [{ t: "제목" }] },
  { id: "b2", type: "p", runs: [{ t: "굵은", b: true }, { t: " 색", c: "#2E75B6" }, { t: " 링크", link: "https://example.com" }] },
  { id: "b3", type: "p", list: { kind: "bullet", level: 0 }, runs: [{ t: "가" }] },
  { id: "b4", type: "p", list: { kind: "number", level: 1 }, runs: [{ t: "나" }] },
  { id: "t1", type: "table", cols: [60, 40], rows: [{ id: "r1", head: true, cells: [{ id: "c1", colspan: 2, fill: "#EEEEEE", blocks: [{ id: "p1", type: "p", runs: [{ t: "머리" }] }] }] },
    { id: "r2", cells: [{ id: "c2", blocks: [{ id: "p2", type: "p", runs: [{ t: "a" }] }] }, { id: "c3", valign: "middle", blocks: [{ id: "p3", type: "p", runs: [{ t: "b" }] }] }] }] },
  { id: "i1", type: "image", src: "assets/images/x.png", w: 40, align: "center" },
];
const html = R.toHtml(doc, { asset: (s) => "http://localhost:5605/d/" + s, base: "http://localhost:5605/d" });
t("HTML: 제목 · 목록 · 표 · 서식 · 그림", /<h1>제목<\/h1>/.test(html) && /<ul><li>가<ol><li>나<\/li><\/ol>|<ul><li>가<\/li><ol><li>나/.test(html) && /colspan="2"/.test(html) && /<b>굵은<\/b>/.test(html) && /color:#2E75B6/.test(html) && /<a href="https:\/\/example.com">/.test(html) && /src="http:\/\/localhost:5605\/d\/assets\/images\/x.png"/.test(html), html.slice(0, 900));
const back = R.fromHtml(html, { base: "http://localhost:5605/d" });
t("왕복: 블록 그대로", back && back.own && JSON.stringify(strip(back.blocks)) === JSON.stringify(strip(doc)), back && strip(back.blocks));
t("왕복: id 새로", back && back.blocks.every((x, k) => x.id !== doc[k].id), back && back.blocks.map((x) => x.id));
const other = R.fromHtml(html, { base: "http://localhost:5611/d" });
const sameSrv = R.fromHtml(html, { base: "http://localhost:5605/other" });
t("왕복: 같은 서버의 다른 작업 공간이면 그림 절대 주소(D2 - 이 작업 공간 자산을 가리키지 않게)", sameSrv && sameSrv.blocks[5].src === "http://localhost:5605/d/assets/images/x.png", sameSrv && sameSrv.blocks[5]);
const sameWs = R.fromHtml(html, { base: "http://LOCALHOST:5605/d/" });
t("왕복: 같은 작업 공간(뿌리 주소 같음 · 끝 / · 대소문자 무시)이면 상대 주소 그대로", sameWs && sameWs.blocks[5].src === "assets/images/x.png", sameWs && sameWs.blocks[5]);
t("왕복: 다른 서버면 그림 절대 주소", other && other.blocks[5].src === "http://localhost:5605/d/assets/images/x.png", other && other.blocks[5]);
const flatBack = R.fromHtml(html, { flat: true });
t("왕복 flat: 표 · 그림 블록 풀기", flatBack && flatBack.blocks.every((x) => x.type === "p") && flatBack.blocks.some((x) => x.runs.some((r) => r.img)), flatBack && strip(flatBack.blocks));
t("글: 문단 줄 · 표 탭", R.toPlain(doc) === "제목\n굵은 색 링크\n가\n나\n머리\na\tb", R.toPlain(doc));
{ // PG-170(F27) 본문 범위 글의 표 = 칸 범위 복사와 같은 TSV(opt.tsv) - 칸 안 문단 = 줄바꿈 · 탭 · 줄바꿈 · 따옴표 칸은 따옴표로 감쌈 · 글이 아닌 블록은 뺌 · opt 없음 = 전과 같다
  const tb = [{ type: "table", rows: [{ cells: [{ blocks: [{ type: "p", runs: [{ t: "가" }] }, { type: "p", runs: [{ t: "나" }] }] }, { blocks: [{ type: "p", runs: [{ t: "말 \"인용\"" }] }] }] }, { cells: [{ blocks: [{ type: "p", runs: [{ t: "a\tb" }] }, { type: "image", src: "x.png" }] }, { blocks: [{ type: "p", runs: [{ t: "보통" }] }] }] }] }];
  t("PG-170 toPlain tsv - 칸 범위 TSV 와 같은 꼴", R.toPlain(tb, { tsv: true }) === "\"가\n나\"\t\"말 \"\"인용\"\"\"\n\"a\tb\"\t보통", R.toPlain(tb, { tsv: true }));
  t("PG-170 toPlain - opt 없으면 전과 같다(빈칸)", R.toPlain(tb) === "가 나\t말 \"인용\"\na b \t보통", R.toPlain(tb));
  const E = () => ({ type: "p", runs: [{ t: "" }] }), P = (s) => ({ type: "p", runs: [{ t: s }] });
  t("0.25.223 PG-170a toPlain tsv - 범위 양 끝 빈 문단은 적지 않음(표만 고른 범위 = 칸 범위 TSV 그대로) · 가운데 빈 문단은 그대로 · opt 없음은 전과 같다",
    R.toPlain([E(), ...tb, E()], { tsv: true }) === R.toPlain(tb, { tsv: true }) && R.toPlain([P("앞"), E(), ...tb, E(), P("뒤")], { tsv: true }) === "앞\n\n" + R.toPlain(tb, { tsv: true }) + "\n\n뒤"
    && R.toPlain([E(), ...tb, E()]) === "\n" + R.toPlain(tb) + "\n", [R.toPlain([E(), ...tb, E()], { tsv: true })]);
}

// 9. 해석기 - 조건부 주석 · 숨김 · 스크립트 · 엔티티
const k = R.fromHtml(`<p>A&amp;B&nbsp;&#xAC00;<!--[if gte vml 1]><v:shape>숨김</v:shape><![endif]--><span style="display:none">숨김</span><script>x()</script><![if !supportLineBreakNewLine]><br><![endif]></p>`);
t("해석기: 숨김 빼기 · 엔티티", k && k.blocks.length === 1 && k.blocks[0].runs.map((r) => r.t).join("") === "A&B 가", k && strip(k.blocks));
const pg = R.fromHtml(`<p>앞</p><br clear=all style='page-break-before:always'><p>뒤</p>`);
t("쪽 나누기", pg && pg.blocks.length === 3 && pg.blocks[1].type === "break", pg && strip(pg.blocks));

// Word 사용자 지정 제목 스타일(0.25.209 · DP-P84) - <p class=1> + p.1{mso-style-name:"제목 1"; mso-outline-level:1} (h 태그 · Mso 클래스 없음)
const ws = R.fromHtml(`<html><head><style><!--
p.1, li.1 {mso-style-name:"제목 1"; mso-outline-level:1; font-size:16.0pt;}
p.2 {mso-style-name:"\\C81C\\BAA9 2"; mso-outline-level:2;}
p.5 {mso-style-name:"내 수준 5"; mso-outline-level:5;}
p.a {mso-style-name:"문서 제목";}
p.b {mso-style-name:Title;}
p.c {mso-style-name:"본문 스타일";}
p.d {mso-style-name:"목록 제목"; mso-outline-level:1;}
--></style></head><body>
<p class=1>큰 제목</p><p class=2>둘째 제목</p><p class=5>다섯째 수준</p><p class=a>문서 제목 글</p><p class=b>Title 글</p><p class=c>본문 글</p>
<p class=d style='mso-list:l0 level1 lfo1'><![if !supportLists]><span style='mso-list:Ignore'>1.</span><![endif]>목록 안 제목</p><h2>h 태그는 그대로</h2>
</body></html>`);
const wst = ws && ws.blocks.map((b) => [(b.runs || []).map((r) => r.t).join(""), b.style || null]);
t("Word 사용자 지정 스타일 - 개요 수준 1 → h1 · CSS 이스케이프 이름(\\C81C\\BAA9 2 = 제목 2) 수준 2 → h2 · 수준 5 → h3(최대 3) · '문서 제목' · Title → title · 수준 없는 본문 스타일 = 스타일 없음 · 목록 문단은 제목 아님 · h 태그 그대로",
  !!wst && JSON.stringify(wst) === JSON.stringify([["큰 제목", "h1"], ["둘째 제목", "h2"], ["다섯째 수준", "h3"], ["문서 제목 글", "title"], ["Title 글", "title"], ["본문 글", null], ["목록 안 제목", null], ["h 태그는 그대로", "h2"]]), wst);

// 10. 페이지 표 → Word 용 HTML(0.25.213) - 칸 범위 복사 · 본문 범위 복사가 같은 변환기(toHtml 의 표)로. 화면 CSS 로만 그리던 선 · 머리글 바탕 · 굵게도 인라인으로
{ const ft = { id: "t9", type: "table", cols: [50, 30, 20], line: { c: "#336699" }, rows: [
  { id: "r1", head: true, h: 10, cells: [{ id: "a", blocks: [{ id: "p", type: "p", align: "center", runs: [{ t: "머리" }] }] }, { id: "b", colspan: 2, fill: "accent", blocks: [{ id: "p", type: "p", runs: [{ t: "합친 머리" }] }] }] },
  { id: "r2", cells: [{ id: "c", valign: "middle", blocks: [{ id: "p", type: "p", runs: [{ t: "굵게", b: true }, { t: " 빨강", c: "#C00000", size: 12, font: "궁서" }] }] }, { id: "d", border: { bottom: "thick" }, blocks: [{ id: "p", type: "p", align: "right", runs: [{ t: "12" }] }] }, { id: "e", blocks: [{ id: "p", type: "p", runs: [] }] }] }] };
const fh = R.toHtml([ft], { color: (c) => ({ accent: "#C8553D" })[c] || c, font: (f) => (f === "body" ? '"Pretendard", "Malgun Gothic", sans-serif' : f), bodyMm: 160, text: { font: "body", size: 9.75 } });
const td = (fh.match(/<td[^>]*>/g) || []);
t("Word 표: 칸 5개 · 합친 칸 colspan · 표 너비 pt · 열 너비 pt", td.length === 5 && /colspan="2"/.test(fh) && /width:453\.5pt/.test(fh) && /<col width="302" style="width:226\.8pt">/.test(fh) && /width:136\.1pt/.test(td[3] || "") && /width:226\.8pt/.test(td[1] || ""), fh.slice(0, 1200));
t("Word 표: 선 = 표 선 색 .5pt 인라인(화면 CSS 기본 선) · 칸별 굵은 아래선", td.every((x) => /border-top:[^;]*solid/.test(x)) && /border-top:0\.5pt solid #336699/.test(td[0]) && /border-bottom:1\.5pt solid #333333/.test(td[3] || ""), td);
t("Word 표: 머리글 바탕(#f0f0f0 기본) · 칸 채움(테마 색 → hex) · bgcolor · 머리글 굵게", /background:#f0f0f0/.test(td[0]) && /bgcolor="#f0f0f0"/.test(td[0]) && /background:#C8553D/.test(td[1]) && /bgcolor="#C8553D"/.test(td[1]) && /font-weight:bold/.test(td[0]) && /<b>머리<\/b>/.test(fh), td.slice(0, 2));
t("Word 표: 행 높이 pt · 세로 맞춤 · 맞춤 · 칸 문단 margin:0 + 본문 글꼴 · 크기 · 글자 서식", /<tr style="height:28\.3pt">/.test(fh) && /vertical-align:middle/.test(td[2] || "") && /valign="middle"/.test(td[2] || "") && /<p style="margin:0;[^"]*font-size:9\.75pt;text-align:right">12<\/p>/.test(fh)
  && /mso-fareast-font-family:'Pretendard'/.test(td[0]) && /<b>굵게<\/b>/.test(fh) && /color:#C00000;font-family:궁서;mso-fareast-font-family:'궁서';font-size:12pt/.test(fh), fh);
const fh2 = R.toHtml([{ ...ft, border: "inner-v" }], {}), td2 = fh2.match(/<td[^>]*>/g) || [];
t("Word 표: 세로선만 - 위아래 · 바깥 선 없음 · 칸 사이 세로선 · 본문 너비 모르면 %", /border-top:none/.test(td2[0]) && /border-left:none/.test(td2[0]) && /border-right:0\.5pt solid #336699/.test(td2[0]) && /border-right:none/.test(td2[1]) && /width:100%/.test(fh2) && /<col width="50%">/.test(fh2), td2);
const fh3 = R.toHtml([{ ...ft, border: "none", band: true }], { color: (c) => ({ accent: "#C8553D" })[c] || c }), td3 = fh3.match(/<td[^>]*>/g) || [];
t("Word 표: 테두리 없음 - 선 없음 · 머리글 바탕 없음(칸 채움은 남김) · 칸별 굵은 선은 남김", /border-top:none;border-right:none/.test(td3[0]) && !/background/.test(td3[0]) && /background:#C8553D/.test(td3[1]) && /border-bottom:1\.5pt solid #333333/.test(td3[3] || ""), td3);
const cell = (t) => ({ id: "x", blocks: [{ id: "p", type: "p", runs: [{ t }] }] });
const fb = R.toHtml([{ id: "tb", type: "table", cols: [1], band: true, pad: 2, rows: [{ id: "h", head: true, cells: [cell("H")] }, { id: "1", cells: [cell("1")] }, { id: "2", cells: [cell("2")] }, { id: "3", cells: [{ ...cell("3"), pad: 0 }] }] }], {}), tb = fb.match(/<td[^>]*>/g) || [];
t("Word 표: 줄무늬(머리글 뺀 둘째 행 #f5f5f5) · 칸 여백 mm → pt · 칸만의 여백", !/f5f5f5/.test(tb[1]) && /background:#f5f5f5/.test(tb[2]) && !/f5f5f5/.test(tb[3]) && /padding:5\.7pt/.test(tb[1]) && /padding:0pt/.test(tb[3]), tb);
const foreign = R.fromHtml(fh.replace(/ data-nexa-page="[^"]*"/, ""));  // Word 가 다시 내보낸 꼴(자기 블록 없음)로 읽기
const ftb = foreign && foreign.blocks.find((b) => b.type === "table");
t("Word 표 → 다시 읽기(블록 없이): 합친 칸 · 채움 · 굵게 · 맞춤 · 세로 맞춤 · 열 비율 · 선", !!ftb && ftb.rows[0].cells[1].colspan === 2 && ftb.rows[0].cells[1].fill === "#C8553D" && ftb.rows[1].cells[0].valign === "middle"
  && ftb.rows[1].cells[0].blocks[0].runs.some((r) => r.b && r.t === "굵게") && ftb.rows[1].cells[1].blocks[0].align === "right" && JSON.stringify(ftb.cols) === "[50,30,20]" && ftb.border === undefined, ftb);
const own = R.fromHtml(fh);
t("Word 표 → 페이지끼리(자기 블록): 표 그대로", !!own && own.own && JSON.stringify(strip(own.blocks)) === JSON.stringify(strip([ft])), own && strip(own.blocks)); }

{  // PG-185 ④ 시스템 색 - 글자 windowtext · auto · <font color=windowtext> = 기본색(물려받은 빨강도 끊는다 · 검정으로 굳히지 않음) · inherit = 물려받음 · 배경 window · auto · transparent = 채움 없음 · 배경 windowtext = 검정 음영
  const runs = (h) => { const r = R.fromHtml(h, { id: (p) => p }); return r.blocks[0] ? r.blocks[0].runs.map((x) => x.t + ":" + (x.c || "-")).join(" ") : ""; };
  const sys = runs("<p><span style='color:red'>a<span style='color:windowtext'>b</span><span style='color:auto'>c</span><span style='color:inherit'>d</span><font color=windowtext>e</font></span></p>");
  const cellFill = (bg) => { const r = R.fromHtml(`<table border=1><tr><td style='background:${bg}'>x</td></tr></table>`, { id: (p) => p }); const tb = r.blocks.find((b) => b.type === "table"); return tb ? tb.rows[0].cells[0].fill : "?"; };
  t("PG-185 ④ windowtext · auto = 기본색 · inherit = 물려받음 · 배경 시스템 색 = 채움 없음", sys === "a:#FF0000 bc:- d:#FF0000 e:-" && ["window", "auto", "initial", "transparent", "rgba(0, 0, 0, 0)"].every((v) => cellFill(v) === undefined) && cellFill("windowtext") === "#000000" && cellFill("#C00000") === "#C00000",
    { sys, fills: ["window", "windowtext", "auto", "transparent"].map(cellFill) });
}

console.log(bad ? `FAIL ${bad} (PASS ${ok})` : `PASS ${ok}/${ok}`);
process.exit(bad ? 1 : 0);
