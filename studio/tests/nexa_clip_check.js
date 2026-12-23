// 개체 클립보드(nexa-clip.js) + 공용 배선(nexa-objects.js attach)의 복사 · 붙여넣기 흐름 - 화면 없이(가짜 문서) 돌린다
//   ① 형식: text/plain = 실제 글 · text/html = 표식 + 내용 · 보관(localStorage) · 붙여넣기 알아보기 · 묶음 상자 · 배율
//   ② 흐름: 같은 화면 · 다른 화면(슬라이드 → 페이지) · Ctrl+Shift+V(글로) · 밖에서 복사한 것 · 옛 표식 글 · 입력칸 · 잘라내기 · 메뉴
// 실행: node studio/tests/nexa_clip_check.js
const store = {}; global.window = global;
global.localStorage = { setItem: (k, v) => { store[k] = String(v); }, getItem: (k) => (k in store ? store[k] : null) };
global.location = { pathname: "/w/ws1-abc/studio/index.html" };
require(require("path").join(__dirname, "..", "nexa-clip.js"));
const C = NexaClip; let fail = 0; const t = (n, c, d) => { console.log((c ? "PASS " : "FAIL ") + n + (c || d === undefined ? "" : " :: " + JSON.stringify(d))); if (!c) fail = 1; };
const dt = (m) => ({ getData: (k) => m[k] || "" });
const list = [
  { kind: "text", x: 0, y: 0, w: 200, h: 40, text: "제목 <b>&\n둘째 줄", size: 15, bold: true, color: "#112233" },
  { kind: "table", x: 0, y: 60, w: 400, h: 80, rows: [["가", "나\t다"], ["1", "2"]] },
  { kind: "image", x: 420, y: 0, w: 100, h: 50, src: "assets/images/a.png", url: "http://127.0.0.1:5605/assets/images/a.png", alt: "그림 a" },
  { kind: "shape", x: 10, y: 150, w: 50, h: 0, shape: "arrow", line: { c: "#000000", w: 1.5 } },
];
const id = C.newId();
t("id 꼴", /^[a-z0-9]{6,12}$/.test(id), id);
t("작업 공간 = /w/<id>", C.WS() === "/w/ws1-abc", C.WS());
const plain = C.plain(list), html = C.html(id, list);
t("글 = 글 상자 글 + 표는 탭 구분(칸 안 탭은 공백) + 그림 대체 글", plain === "제목 <b>&\n둘째 줄\n가\t나 다\n1\t2\n그림 a", plain);
t("HTML = 표식 + 문단 + 표 + 그림 · 이스케이프", html.startsWith(`<div data-nexa-clip="${id}">`) && html.includes("제목 &lt;b&gt;&amp;") && html.includes("<table") && html.includes('<td style="border:1px solid #999999;padding:3pt 6pt">나\t다</td>') && html.includes('<img src="http://127.0.0.1:5605/assets/images/a.png" width="100" height="50" alt="그림 a">') && html.includes("font-size:15pt") && html.includes("font-weight:bold"), html);
C.put({ id, kind: "slide", ws: C.WS(), data: [{ id: "e01" }], portable: list, plain, t: Date.now() });
t("붙여넣기 알아보기 - HTML 표식", (C.match(dt({ "text/html": "<html><body><!--StartFragment-->" + html + "<!--EndFragment--></body></html>", "text/plain": "아무 글" })) || {}).id === id);
t("다른 복사의 표식 = 아님", C.match(dt({ "text/html": '<div data-nexa-clip="zzzz9999">x</div>', "text/plain": plain })) === null);
t("남의 HTML(표식 없음) = 아님(글이 같아도)", C.match(dt({ "text/html": "<p>x</p>", "text/plain": plain })) === null);
t("HTML 없이 글만(서식 없이 붙여넣기) = 글이 같으면 맞음 · 줄 끝 차이 무시", (C.match(dt({ "text/plain": plain.replace(/\n/g, "\r\n") + "\r\n" })) || {}).id === id);
t("글이 다르면 아님", C.match(dt({ "text/plain": plain + "x" })) === null);
t("표식 읽기 idOf", C.idOf(dt({ "text/html": html })) === id && C.idOf(dt({ "text/html": "<p>x</p>" })) === "");
{ // 글만 같은 것은 12시간 안의 복사일 때만 · 표식이 있으면 오래돼도 맞음
  const old = { ...C.get(), t: Date.now() - 13 * 3600 * 1000 }; C.put(old);
  t("오래된 복사 - 글만 같으면 아님 · 표식이 있으면 맞음", C.match(dt({ "text/plain": plain })) === null && (C.match(dt({ "text/html": html })) || {}).id === id);
  C.put({ ...old, t: Date.now() });
}
{ // 다른 화면에 넘기기 전 다듬기
  const cl = C.clean([{ kind: "shape", fill: "primary", color: "#11223344", line: { c: "token", w: 99 }, size: 999 }, { kind: "shape", fill: "#abcdef", line: null, size: "x" }]);
  t("다듬기 - 색은 #RRGGBB 만 · 선 굵기 0~20 · 글자 크기 4~200", JSON.stringify(cl) === JSON.stringify([{ kind: "shape", color: "#112233", line: { c: "#333333", w: 20 }, size: 200 }, { kind: "shape", fill: "#ABCDEF", line: null }]), cl);
}
{ // 그림으로 그릴 때의 줄 나눔(canvas 없이 - 글자 폭 10 으로 흉내)
  const g = { measureText: (x) => ({ width: [...x].length * 10 }) };
  t("줄 나눔 - 낱말 단위 · 줄 바꿈 문자 · 한글은 글자 단위", JSON.stringify(C.wrap(g, "ab cd ef\n가나다라마", 50)) === JSON.stringify(["ab cd", "ef", "가나다라마"]) && JSON.stringify(C.wrap(g, "가나다라마바사", 30)) === JSON.stringify(["가나다", "라마바", "사"]), C.wrap(g, "ab cd ef\n가나다라마", 50));
  t("그림 같이 올리기 - 기본 켬 · nexa-clipPng = 0 이면 끔", C.pngOn() === true && (localStorage.setItem("nexa-clipPng", "0"), C.pngOn() === false) && (localStorage.setItem("nexa-clipPng", "1"), C.pngOn() === true));
}
t("탭 구분 글 → 글 격자(네모꼴) · 탭이 없으면 표 아님", JSON.stringify(C.tsvGrid("a\tb\r\nc\n")) === JSON.stringify([["a", "b"], ["c", ""]]) && C.tsvGrid("그냥 글") === null);
t("직접 읽은 클립보드(HTML 표식이 지워짐) - loose 면 글로 견줌", (C.match(dt({ "text/html": "<p>x</p>", "text/plain": plain }), true) || {}).id === id && C.match(dt({ "text/html": "<p>x</p>", "text/plain": plain })) === null);
t("글로 붙여넣기 기억 - 누른 적 없으면 아님", C.asText() === false);
const b = C.bounds(list);
t("묶음 상자", b.x === 0 && b.y === 0 && b.w === 520 && b.h === 150, b);
t("배율 - 넘치면 줄이고 키우지는 않음", C.fit(list, 260, 1000) === 0.5 && C.fit(list, 5000, 5000) === 1 && Math.abs(C.fit(list, 1000, 75) - 0.5) < 1e-9);
{ // 표 서식 오가기 - 공용 모형 표 → text/html(PowerPoint 가 올리는 꼴) → htmlTable 로 다시 읽기 · PowerPoint 꼴 HTML(가짜 글) 읽기. 브라우저 없이: 필요한 DOM 만 정규식으로 흉내 낸다
  const ent = (s) => s.replace(/&nbsp;/g, " ").replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&quot;/g, '"').replace(/&amp;/g, "&");
  const attrs = (a) => { const o = {}; const re = /([\w:-]+)\s*=\s*(?:'([^']*)'|"([^"]*)"|([^\s>]+))/g; let m; while ((m = re.exec(a))) o[m[1].toLowerCase()] = ent(m[2] !== undefined ? m[2] : m[3] !== undefined ? m[3] : m[4]); return o; };
  const BR = String.fromCharCode(1);
  const el = (tag, attrText, inner) => {
    const at = attrs(attrText || "");
    const find = (tg) => { const out = []; const re = new RegExp("<" + tg + "(\\s[^>]*)?>([\\s\\S]*?)</" + tg + ">", "gi"); let m; while ((m = re.exec(inner))) out.push(el(tg, m[1] || "", m[2])); return out; };
    const self = {
      tagName: tag.toUpperCase(), getAttribute: (k) => (k in at ? at[k] : null),
      get textContent() { return ent(inner.replace(/<[^>]+>/g, "")); },
      cloneNode: () => ({ querySelectorAll: () => [], textContent: ent(inner.replace(/<br[^>]*>/gi, BR).replace(/<[^>]+>/g, "")) }),
      querySelectorAll: (sel) => sel.split(",").map((x) => x.trim()).flatMap((tg) => (tg === "br" ? [] : find(tg))),
      querySelector: (sel) => self.querySelectorAll(sel)[0] || null,
    };
    if (tag === "table") {
      self.rows = find("tr").map((tr) => { tr.cells = tr.querySelectorAll("td, th"); return tr; });
      self.querySelectorAll = (sel) => (sel === "col" ? [...inner.matchAll(/<col(\s[^>]*)?>/gi)].map((m) => el("col", m[1] || "", "")) : find(sel));
    }
    return self;
  };
  global.DOMParser = class { parseFromString(h) {
    const tm = /<table(\s[^>]*)?>([\s\S]*?)<\/table>/i.exec(h), styles = [...h.matchAll(/<style[^>]*>([\s\S]*?)<\/style>/gi)].map((m) => ({ textContent: m[1] }));
    return { querySelector: (s) => (s === "table" && tm ? el("table", tm[1] || "", tm[2]) : null), querySelectorAll: (s) => (s === "style" ? styles : []) };
  } };
  t("CSS 색 - #rgb · rgb() · 테두리 값 안의 색 · 이름 · 색이 아닌 값", C.cssColor("#abc") === "#AABBCC" && C.cssColor("rgb(47, 66, 80)") === "#2F4250" && C.cssColor(".75pt solid #ECE8E8") === "#ECE8E8" && C.cssColor("white") === "#FFFFFF" && C.cssColor("windowtext") === null && C.cssColor("") === null);
  t("PG-185 ④ 시스템 색 한 규칙 - 글자 windowtext · auto = 기본(\"\") · 배경 window · transparent · rgba 투명 = 채움 없음(\"\") · 배경 windowtext = #000000 · 선 windowtext · auto = #000000 · window = #FFFFFF · transparent = 선 없음 · inherit = null · 보통 색은 그대로",
    C.cssColor("windowtext", "text") === "" && C.cssColor("auto", "text") === "" && C.cssColor("inherit", "text") === null && C.cssColor("currentcolor", "fill") === null
    && C.cssColor("window", "fill") === "" && C.cssColor("windowtext", "fill") === "#000000" && C.cssColor("initial", "fill") === "" && C.cssColor("transparent", "fill") === "" && C.cssColor("rgba(0, 0, 0, 0)", "fill") === "" && C.cssColor("rgba(0, 0, 0, 0)") === null
    && C.cssColor(".5pt solid windowtext", "border") === "#000000" && C.cssColor("auto", "border") === "#000000" && C.cssColor("window", "border") === "#FFFFFF" && C.cssColor("transparent", "border") === ""
    && C.cssColor("#c00000", "text") === "#C00000" && C.cssColor("white", "fill") === "#FFFFFF"
    && JSON.stringify(C.bdOfCss("1pt solid transparent")) === JSON.stringify({ w: 0 }) && C.bdOfCss(".5pt solid windowtext").c === "#000000");
  { const HG = globalThis.NexaHtmlGrid;
    t("PG-185 ④ 실물 - Word '자동'(black + mso-color-alt:windowtext) = 기본색 · white + windowtext = 흰색 그대로 · 요소 규칙(td · body) color 는 뺀다 · 클래스 · p 규칙은 그대로",
      HG.textColorOf({ color: "black", "mso-color-alt": "windowtext" }) === "" && HG.textColorOf({ color: "#000", "mso-color-alt": "auto" }) === "" && HG.textColorOf({ color: "white", "mso-color-alt": "windowtext" }) === "#FFFFFF"
      && HG.textColorOf({ color: "black" }) === "#000000" && HG.textColorOf({ color: "rgb(0, 0, 0)", "mso-color-alt": "windowtext" }) === ""
      && !("color" in HG.tagRule("td", { color: "black", border: "none" })) && HG.tagRule("td", { color: "black", border: "none" }).border === "none" && !("color" in HG.tagRule("BODY", { color: "#333" }))
      && HG.tagRule("p", { color: "red" }).color === "red"); }
  t("CSS 길이 → px - pt · 단위 없음 · in · 길이가 아닌 값", C.cssPx("18.0pt") === 24 && C.cssPx("213pt") === 284 && C.cssPx("71") === 71 && C.cssPx("1in") === 96 && C.cssPx("auto") === null);
  const hd = { bg: "#2F4250", c: "#FFFFFF", b: true, al: "left", va: "middle", size: 10 }, bd = { c: "#1F1B1B", al: "left", va: "middle", size: 10 };
  const it = { kind: "table", rows: [["머리 A", "머리 B", "머리 C"], ["가\n나", "<1>", "12"], ["합침", "", "끝"]],
    cells: [[hd, hd, hd], [bd, bd, { ...bd, al: "right", i: true }], [bd, bd, bd]], colW: [100, 200, 60], rowH: [24, 48, 24], spans: [{ r: 2, c: 0, rs: 1, cs: 2 }], rule: "#ECE8E8" };
  const h = C.tableHtml(it);
  t("표 HTML = 열 너비 · 행 높이 · 칸 채움 · 글자 서식 span · 병합 · 칸 안 줄바꿈 · 이스케이프",
    h.startsWith('<table cellspacing="0" cellpadding="0" width="360" style="border-collapse:collapse;width:270pt"><col width="100" style="width:75pt">') && h.includes('<tr height="48" style="height:36pt">') && h.includes(' colspan="2" width="300"')
    && h.includes('bgcolor="#2F4250"') && h.includes("vertical-align:middle") && h.includes('<span style="font-size:10pt;color:#FFFFFF;font-weight:bold">머리 A</span>') && h.includes("&lt;1&gt;")
    && h.includes('가<br style="mso-data-placement:same-cell">나') && h.includes("text-align:right") && h.includes("font-style:italic") && (h.match(/<td/g) || []).length === 8, h);
  // 시트 회귀 막기(F1 보완) - 서식 정보가 없는 옛 표 = richTable 거짓(받는 시트는 pasteText 길) · 선 색이 없는 표 + bare = 선을 적지 않는다(시트가 bd 를 만들지 않게)
  t("F1 richTable - 글만 있는 옛 표 · 빈 칸 서식뿐 = 거짓 / 칸 서식 · 병합 · 너비 가운데 하나 = 참", !C.richTable({ kind: "table", rows: [["가", "나"]] }) && !C.richTable({ kind: "table", rows: [["가"]], cells: [[{}]] })
    && C.richTable({ kind: "table", rows: [["가"]], cells: [[{ b: true }]] }) && C.richTable({ kind: "table", rows: [["가", ""]], spans: [{ r: 0, c: 0, rs: 1, cs: 2 }] }) && C.richTable({ kind: "table", rows: [["가"]], colW: [80] }) && !C.richTable(null));
  { const nb = C.tableHtml({ kind: "table", rows: [["가", "나"]], cells: [[{ b: true }, {}]] }, { bare: true }), wr = C.tableHtml({ ...it }, { bare: true });
    t("F1 tableHtml bare - 선 색 없는 표 = border 없음 · 선 색 있는 표 = 그 색 · bare 아니면 전처럼 #999999", !/border:1px/.test(nb) && /font-weight:bold/.test(nb) && wr.includes("border:1px solid #ECE8E8") && C.tableHtml({ kind: "table", rows: [["가"]] }).includes("border:1px solid #999999"), nb); }
  const back = C.htmlTable("<html><body><!--StartFragment-->" + h + "<!--EndFragment--></body></html>");
  const same = (a, b) => JSON.stringify(a) === JSON.stringify(b);
  t("표 HTML 을 다시 읽으면 같은 표 - 글 · 너비 · 높이 · 선 색", !!back && same(back.rows.map((r) => r.map((c) => (c ? c.t : null))), [["머리 A", "머리 B", "머리 C"], ["가\n나", "<1>", "12"], ["합침", null, "끝"]]) && same(back.colW, [100, 200, 60]) && same(back.rowH, [24, 48, 24]) && back.rule === "#ECE8E8", back);
  t("표 HTML 을 다시 읽으면 같은 서식 - 채움 · 글자색 · 굵게 · 기울임 · 맞춤 · 크기 · 병합", !!back && same(back.rows[0][0], { t: "머리 A", bg: "#2F4250", c: "#FFFFFF", b: true, va: "middle", size: 10 })
    && same(back.rows[1][2], { t: "12", c: "#1F1B1B", i: true, al: "right", va: "middle", size: 10 }) && back.rows[2][0].cs === 2 && !back.rows[2][0].rs, back && [back.rows[0][0], back.rows[1][2], back.rows[2][0]]);
  // PowerPoint 가 표를 복사할 때 올리는 꼴: 기본 글자 크기는 <style> 의 td 규칙(18pt) · 칸 서식은 클래스(.oa1) · 글자 서식은 문단 안 span · 따옴표 없는 속성
  const ppt = "<html><head><style><!--td{font-size:18.0pt;color:black}\n.oa1{border:.75pt solid #ECE8E8;background:#2F4250;vertical-align:middle;padding:3.6pt 7.2pt}\n.oa2{border:.75pt solid #ECE8E8;vertical-align:middle;padding:3.6pt 7.2pt}\n--></style></head><body><!--StartFragment-->"
    + "<table border=0 cellpadding=0 cellspacing=0 width=400 style='border-collapse:collapse;width:300pt'><col width=100 style='width:75pt'><col width=300 style='width:225pt'>"
    + "<tr height=24 style='height:18.0pt'><td height=24 class=oa1 width=100 style='height:18.0pt;width:75pt'><p style='margin-top:0pt;text-align:left'><span style='font-size:9.8pt;color:white;font-weight:bold'>구분</span></p></td>"
    + "<td class=oa1 width=300 style='width:225pt'><p style='text-align:center'><span style='font-size:9.8pt;color:white;font-weight:bold'>설명</span></p></td></tr>"
    + "<tr height=32 style='height:24.0pt'><td height=32 class=oa2 width=100 style='height:24.0pt;width:75pt'><p style='text-align:left'><span style='font-size:9.8pt;color:#1F1B1B;font-weight:normal;font-style:normal'>가 &amp; 나</span></p></td>"
    + "<td class=oa2 width=300 style='width:225pt'><p style='text-align:left'><span></span><span style='font-size:9.8pt;color:#1F1B1B'>첫 줄</span></p><p style='text-align:left'><span style='font-size:9.8pt;color:#1F1B1B'>둘째 줄</span></p></td></tr>"
    + "</table><!--EndFragment--></body></html>";
  const pt = C.htmlTable(ppt);
  t("PowerPoint 꼴 - 크기 · 선 색", !!pt && pt.rows.length === 2 && same(pt.colW, [100, 300]) && same(pt.rowH, [24, 32]) && pt.rule === "#ECE8E8", pt);
  t("PowerPoint 꼴 - 머리 칸(클래스의 채움 · span 의 글자색 · 굵게 · 문단 맞춤)", !!pt && same(pt.rows[0][0], { t: "구분", bg: "#2F4250", c: "#FFFFFF", b: true, al: "left", va: "middle", size: 9.8 }) && pt.rows[0][1].al === "center", pt && pt.rows[0]);
  t("PowerPoint 꼴 - 본문 칸(채움 없음 · 굵게 아님 · 엔티티 · 문단 둘 = 두 줄 · 빈 span 을 건너뛰고 글이 든 span 의 크기)", !!pt && same(pt.rows[1][0], { t: "가 & 나", c: "#1F1B1B", al: "left", va: "middle", size: 9.8 })
    && same(pt.rows[1][1], { t: "첫 줄\n둘째 줄", c: "#1F1B1B", al: "left", va: "middle", size: 9.8 }), pt && pt.rows[1]);
  // 글꼴 - 다른 프로그램(PowerPoint 의 '원본 서식 유지')에 붙였을 때 같은 글꼴로: 영문 = font-family · 한글 = mso-fareast-font-family
  t("글꼴 선언 - 영문 · 한글 이름 · 위험한 문자 빼기 · 없으면 빈 글", C.famCss("My Font 2.0") === "font-family:'My Font 2.0';mso-ascii-font-family:'My Font 2.0';mso-fareast-font-family:'My Font 2.0';mso-bidi-font-family:'My Font 2.0'"
    && C.famCss("Lat", "Kor").includes("mso-fareast-font-family:'Kor'") && C.famCss("a';b:c<d>") .startsWith("font-family:'abcd'") && C.famCss("") === "" && C.famCss(null) === "", C.famCss("a';b:c<d>"));
  const hf = C.tableHtml({ kind: "table", rows: [["가"]], cells: [[{ ff: "My Font", ffe: "My Font KR", size: 10 }]] });
  t("표 HTML 에 글꼴 - 칸과 span 양쪽", (hf.match(/[;"]font-family:'My Font'/g) || []).length === 2 && hf.includes("mso-fareast-font-family:'My Font KR'"), hf);
  const ht = C.html("abc123", [{ kind: "text", x: 0, y: 0, w: 10, h: 10, text: "글", ff: "My Font", size: 12 }]);
  t("글 상자 HTML 에 글꼴", ht.includes("font-family:'My Font'") && ht.includes("font-size:12pt"), ht);
  t("표가 없는 HTML = null", C.htmlTable("<p>글</p>") === null && C.htmlTable("") === null);
  // E1(1285085) - 엑셀이 옆 칸으로 넘쳐 보이는 글에 다는 colspan + mso-ignore:colspan = 병합 아님(글은 첫 칸 · 나머지 자리는 빈칸 · 다음 칸은 제자리)
  const ig = C.htmlTable("<html><body><table><tr><td colspan=3 style='mso-ignore:colspan'>넘쳐 보이는 긴 글</td><td>끝</td></tr><tr><td>가</td><td>나</td><td>다</td><td>라</td></tr></table></body></html>");
  t("엑셀 넘친 글(mso-ignore:colspan) - 병합 없음 · 첫 칸 글 · 나머지 빈칸 · 다음 칸 제자리", !!ig && ig.rows[0][0].t === "넘쳐 보이는 긴 글" && !ig.rows[0][0].cs && !!ig.rows[0][1] && ig.rows[0][1].t === "" && !!ig.rows[0][2] && ig.rows[0][2].t === ""
    && ig.rows[0][3].t === "끝" && same(ig.rows[1].map((c) => c && c.t), ["가", "나", "다", "라"]) && !(ig.spans || []).length, ig && ig.rows);
  const sp = C.htmlTable("<html><body><table><tr><td colspan=2>합침</td></tr><tr><td>가</td><td>나</td></tr></table></body></html>");
  t("mso-ignore 없는 colspan 은 그대로 병합", !!sp && sp.rows[0][0].cs === 2 && sp.rows[0][1] === null, sp && sp.rows);
  // 원본 글꼴 유지(골라 붙여넣기 - 슬라이드 글꼴 이름 2단계): htmlTable(…, { face: true }) 가 칸의 첫 글꼴 이름(span → 문단 → 칸 → 규칙)을 ff 로 · 옵션이 없으면 전과 같은 결과
  t("첫 글꼴 이름 - 따옴표 · 쉼표 목록 · CSS 일반 이름 · 금지 글자 · 길이", C.faceOf('"맑은 고딕", monospace') === "맑은 고딕" && C.faceOf("'Malgun Gothic'") === "Malgun Gothic" && C.faceOf("Calibri, sans-serif") === "Calibri"
    && C.faceOf("sans-serif") === "" && C.faceOf("System-UI, Arial") === "" && C.faceOf("") === "" && C.faceOf(null) === "" && C.faceOf("a;b") === "" && C.faceOf("x".repeat(65)) === "" && C.faceOf("  Arial  ") === "Arial");
  FACE_XL = "<html><head><style><!--td{font-family:\"맑은 고딕\", monospace;font-size:11.0pt}\n.xl65{font-family:Arial, sans-serif;font-weight:700}\n.xl66{font-family:sans-serif}\n--></style></head><body><table>"
    + "<tr><td class=xl65>머리</td><td>가</td><td>나</td></tr>"
    + "<tr><td>다</td><td><p style='font-family:\"Noto Serif KR\"'><span>라</span></p></td><td><span style='font-family:&quot;Segoe UI&quot;'>마</span></td></tr>"
    + "<tr><td class=xl66>바</td><td>사</td><td>아</td></tr></table></body></html>";
  const fx = C.htmlTable(FACE_XL, { face: true }), f0 = C.htmlTable(FACE_XL), strip = (tb) => ({ ...tb, rows: tb.rows.map((r) => r.map((c) => { if (!c) return c; const o = { ...c }; delete o.ff; return o; })) });
  t("원본 글꼴 - 칸 규칙(td) · 클래스(.xl65) · 문단 · span(엔티티 따옴표) · 일반 이름이면 없음", !!fx && same(fx.rows.map((r) => r.map((c) => c.ff || null)), [["Arial", "맑은 고딕", "맑은 고딕"], ["맑은 고딕", "Noto Serif KR", "Segoe UI"], [null, "맑은 고딕", "맑은 고딕"]]), fx && fx.rows.map((r) => r.map((c) => c.ff)));
  t("원본 글꼴 - 옵션이 없으면 ff 없음 · 나머지는 옵션이 있을 때와 같다", !!f0 && f0.rows.every((r) => r.every((c) => !("ff" in c))) && same(f0, strip(fx)), f0);
  t("원본 글꼴 - 가장 많은 글꼴(표 전체 style.face 감) · 없으면 null", C.faceMost(fx.rows.flat()) === "맑은 고딕" && C.faceMost(f0.rows.flat()) === null && C.faceMost([null, { ff: "B" }, { ff: "A" }, { ff: "A" }]) === "A");
  t("원본 글꼴 - 앞의 PowerPoint 꼴(글꼴 없음)은 옵션이 있어도 같은 결과", same(C.htmlTable(ppt, { face: true }), pt), C.htmlTable(ppt, { face: true }));
  // 페이지 표 → Word 용 HTML(nexa-rich.js toHtml - 칸 범위 · 본문 범위 복사가 같이 쓰는 변환기)을 시트 · 슬라이드가 읽는 htmlTable 로 - 값 · 병합 · 서식이 돌아온다
  require(require("path").join(__dirname, "..", "nexa-rich.js"));
  const pcell = (runs, more) => ({ id: "c", blocks: [{ id: "p", type: "p", runs }], ...(more || {}) });
  const pgT = { id: "t", type: "table", cols: [50, 30, 20], rows: [
    { id: "r1", head: true, cells: [pcell([{ t: "머리" }]), pcell([{ t: "합침" }], { colspan: 2, fill: "#DBE5F1" })] },
    { id: "r2", h: 12, cells: [pcell([{ t: "빨강", c: "#C00000", size: 12 }], { valign: "middle" }), { id: "c", blocks: [{ id: "p", type: "p", align: "right", runs: [{ t: "12" }] }] }, { id: "c", blocks: [{ id: "p1", type: "p", list: { kind: "bullet", level: 0 }, runs: [{ t: "가" }] }, { id: "p2", type: "p", list: { kind: "bullet", level: 0 }, runs: [{ t: "나" }] }] }] }] };
  const pgH = global.NexaRich.toHtml([pgT], { bodyMm: 160, text: { size: 9.75 } }), pb = C.htmlTable(pgH);
  t("페이지 표 HTML → htmlTable: 값 · 병합 · 행열 수(목록 칸 = 줄마다)", !!pb && same(pb.rows.map((r) => r.map((c) => (c ? c.t : null))), [["머리", "합침", null], ["빨강", "12", "가\n나"]]) && pb.rows[0][1].cs === 2, pb && pb.rows);
  t("페이지 표 HTML → htmlTable: 서식 - 머리글 바탕 · 굵게 · 채움 · 색 · 크기 · 맞춤 · 세로 맞춤 · 열 너비 · 행 높이 · 선 색", !!pb && pb.rows[0][0].bg === "#F0F0F0" && pb.rows[0][0].b === true && pb.rows[0][1].bg === "#DBE5F1" && pb.rows[1][0].c === "#C00000" && pb.rows[1][0].size === 12
    && pb.rows[1][0].va === "middle" && pb.rows[1][1].al === "right" && !pb.rows[1][1].b && pb.rows[1][1].size === 9.8 && same(pb.colW.map(Math.round), [302, 181, 121]) && Math.round(pb.rowH[1]) === 45 && pb.rule === "#8A8A8A", pb);
  // F2: 표와 글이 섞인 HTML → 차례대로 글 · 표 조각(htmlParts) - 슬라이드가 글 상자 · 표 객체로 쌓는다. 글 나누기 = nexa-rich · 표 = htmlTable(서식째 · <style> 규칙 포함)
  {
    const W = '<html><head><meta name=ProgId content=Word.Document><style><!-- .hd { background:#DBE5F1; font-weight:bold } --></style></head><body><p class=MsoNormal>앞 글 첫 줄</p><p class=MsoNormal>앞 글 둘째 줄</p>'
      + '<table border=1><tr><td class=hd>머리 1</td><td class=hd>머리 2</td></tr><tr><td>가</td><td>나</td></tr></table><p class=MsoNormal>사이 글</p>'
      + '<table border=1><tr><td colspan=2>합침</td></tr><tr><td>1</td><td>2</td></tr></table><p class=MsoNormal>뒤 글<img src="file:///C:/x.png"></p></body></html>';
    const r = C.htmlParts(W), k = r ? r.parts.map((p) => p.kind).join() : "";
    t("F2 htmlParts - 글 · 표 · 글 · 표 · 글 차례 · 앞 글은 줄 둘", k === "text,table,text,table,text" && r.parts[0].text === "앞 글 첫 줄\n앞 글 둘째 줄" && r.parts[2].text === "사이 글" && r.parts[4].text.startsWith("뒤 글"), r && r.parts);
    t("F2 htmlParts - 표는 서식째(<style> 규칙의 채움 · 굵게) · 둘째 표 병합", !!r && r.parts[1].tb.rows[0][0].bg === "#DBE5F1" && r.parts[1].tb.rows[0][0].b === true && r.parts[3].tb.rows[0][0].cs === 2 && r.parts[3].tb.rows[0][1] === null, r && [r.parts[1].tb.rows[0], r.parts[3].tb.rows[0]]);
    t("F2 htmlParts - 빠진 그림 수", !!r && r.images === 1, r && r.images);
    const one = C.htmlParts('<html><body><table><tr><td>가</td><td>나</td></tr></table></body></html>');
    t("F2 htmlParts - 표 하나뿐 = 조각 하나(부르는 쪽은 전처럼 표 길)", !!one && one.parts.length === 1 && one.parts[0].kind === "table", one);
    const lay = C.htmlParts('<html><body><p>위</p><table><tr><td>배치용 한 칸</td></tr></table><p>아래</p></body></html>');
    t("F2 htmlParts - 한 칸짜리 표(배치용) = 글로 합침", !!lay && lay.parts.length === 1 && lay.parts[0].kind === "text" && lay.parts[0].text === "위\n배치용 한 칸\n아래", lay);
    t("F2 htmlParts - 표가 없는 HTML · 빈 글 = null", C.htmlParts("<p>글만</p>") === null && C.htmlParts("") === null);
    t("F2 htmlTables - 맨 바깥 표만(표 안의 표는 그 안에)", (() => { const a = C.htmlTables('<table><tr><td><table><tr><td>안</td></tr></table></td></tr></table><p>x</p><table><tr><td>둘</td></tr></table>'); return a.length === 2 && a[0].includes("안") && a[1].includes("둘"); })());
    const pg = global.NexaRich.toHtml([{ id: "b1", type: "p", runs: [{ t: "페이지 앞 글" }] }, pgT, { id: "b2", type: "p", runs: [{ t: "페이지 뒤 글" }] }], { bodyMm: 160 }), rp = C.htmlParts(pg);
    t("F2 htmlParts - 페이지 본문 범위(data-nexa-page 블록) = 글 · 표 · 글 · 표는 병합째", !!rp && rp.parts.map((p) => p.kind).join() === "text,table,text" && rp.parts[0].text === "페이지 앞 글" && rp.parts[1].tb.rows[0][1].cs === 2, rp && rp.parts);
    // PG-179: Word 문단 + 표 → 시트에 놓는 차례(sheetParts) - 문단 = 한 행 한 칸 · 표는 그 아래 행부터 · 표 사이 빈 행 없음 · 표 조각엔 다시 읽을 html
    {
      const WM = '<html><head><meta name=ProgId content=Word.Document></head><body><p class=MsoNormal>머리 문단입니다</p><p class=MsoNormal><b>굵은 문단</b></p>'
        + '<table border=1><tr><td>항목</td><td>값</td></tr><tr><td>사과</td><td>3</td></tr></table><p class=MsoNormal>사이</p>'
        + '<table border=1><tr><td>가</td><td>나</td></tr><tr><td>1</td><td>2</td></tr><tr><td>3</td><td>4</td></tr></table><table border=1><tr><td>x</td><td>y</td></tr><tr><td>5</td><td>6</td></tr></table><p class=MsoNormal>꼬리 문단</p></body></html>';
      const hp = C.htmlParts(WM), plan = hp ? C.sheetParts(hp.parts, (p) => p.tb.rows.length) : [];
      const desc = plan.map((x) => (x.kind === "table" ? `T${x.r}:${x.part.tb.rows.length}` : `${x.r}:${x.text}${x.style.b ? "*" : ""}`)).join("|");
      t("PG-179 sheetParts - 차례 = 머리 · 굵은 문단(굵게) · 표(2행) · 사이 · 표(3행) · 표(2행 · 빈 행 없음) · 꼬리", desc === "0:머리 문단입니다|1:굵은 문단*|T2:2|4:사이|T5:3|T8:2|10:꼬리 문단", desc);
      t("PG-179 htmlParts - 표 조각에 다시 읽을 html(표 글)", !!hp && hp.parts.filter((p) => p.kind === "table").every((p) => /^[\s\S]*<table[\s\S]*<\/table>$/i.test(p.html)), hp && hp.parts);
      t("PG-179 sheetParts - 표 하나뿐 = 표 하나(r 0) · 빈 조각 · 앞뒤 빈 문단은 뺌", same(C.sheetParts(C.htmlParts('<table><tr><td>가</td><td>나</td></tr></table>').parts, () => 1).map((x) => [x.kind, x.r]), [["table", 0]])
        && same(C.sheetParts([{ kind: "text", text: "\n가\n\n나\n" }]).map((x) => x.text), ["가", "", "나"]) && C.sheetParts(null).length === 0);
      t("PG-179 sheetParts - hOf 가 없거나 0 이면 tb 행 수", same(C.sheetParts([{ kind: "table", tb: { rows: [[1], [2], [3]] } }, { kind: "text", text: "끝" }], () => 0).map((x) => x.r), [0, 3]));
    }
    // PG-174: 표기 막음 글자(별 뒤 U+200A · 기울임 앞뒤 · 겹친 표기 사이 U+200B)는 복사 글 · 공용 모형 글에서 뺀다 - 원본 목록은 그대로
    {
      t("PG-174 zwOff - 기울임 앞뒤 U+200B · 별 뒤 U+200A · {page} 막음", C.zwOff("앞​기울임​뒤 * 별 {​page} =​=") === "앞기울임뒤 *별 {page} ==" && C.zwOff(null) === "" && C.zwOff("그대로") === "그대로");
      const src = [{ kind: "text", text: "a​b", rich: [{ runs: [{ t: "ab" }] }] }, { kind: "table", rows: [["x​", 3], ["* ", null]] }, { kind: "other", label: "chart" }, null];
      const zp = C.zwPortable(src);
      t("PG-174 zwPortable - text · 표 rows 의 글만 · 숫자 · null 그대로 · 원본 목록은 그대로", zp[0].text === "ab" && same(zp[1].rows, [["x", 3], ["*", null]]) && zp[2].label === "chart" && zp[3] === null && src[0].text === "a​b" && src[1].rows[0][0] === "x​" && zp[0].rich === src[0].rich);
    }
    // F23 · PG-167: 슬라이드 차트 → 모형 other 에 SVG(chartSvg) → 붙일 때 그림으로 그려 올린 image(was 표식 · svgPics)
    {
      const el = '<div class="rs-el" data-id="c1" data-type="chart" style="left:0px"><svg width="320" height="200" viewBox="0 0 320 200" style="position:absolute;left:0;top:0"><rect x="1" y="2" width="3" height="4" fill="#4472C4"/><text x="5" y="6" font-family="\'Pretendard\', sans-serif">가</text></svg></div>';
      const sv = C.chartSvg(el);
      t("F23 chartSvg - SVG 만 · xmlns 붙임 · style 뺌 · 크기 남김", !!sv && sv.startsWith('<svg xmlns="http://www.w3.org/2000/svg" width="320" height="200" viewBox="0 0 320 200">') && sv.endsWith("</svg>") && !/position:absolute/.test(sv), sv);
      t("F23 chartSvg - 싣지 않음: SVG 없음 · foreignObject · 그림 · 바깥 참조 · 200KB 넘음", C.chartSvg("<div>x</div>") === null && C.chartSvg('<svg width="1" height="1"><foreignObject/></svg>') === null && C.chartSvg('<svg width="1" height="1"><image href="a.png"/></svg>') === null
        && C.chartSvg('<svg width="1" height="1"><rect fill="url(http://x/y)"/></svg>') === null && C.chartSvg('<svg width="1" height="1">' + "<g/>".repeat(60000) + "</svg>") === null && C.chartSvg('<svg viewBox="0 0 1 1"></svg>') === null);
      const cl = C.clean([{ kind: "other", x: 0, y: 0, w: 320, h: 200, label: "chart", svg: sv }, { kind: "image", x: 0, y: 0, w: 1, h: 1, src: "a.png", was: "chart" }]);
      t("F23 clean - svg · was 통과", cl[0].svg === sv && cl[1].was === "chart");
      const up = []; global.NexaImage = { upload: async (api, f) => { up.push([api, f.name, f.type]); return f.size ? { ok: true, src: "assets/images/chart-1.png" } : { ok: false }; } };
      const draw = async (s2, w, h) => (s2 === "bad" ? null : new Blob([`png ${w}x${h}`], { type: "image/png" }));
      const list = [{ kind: "other", x: 10, y: 20, w: 320, h: 200, rot: 15, label: "chart", svg: sv }, { kind: "other", x: 0, y: 0, w: 5, h: 5, label: "chart", svg: "bad" }, { kind: "other", x: 0, y: 0, w: 5, h: 5, label: "icon" }, { kind: "text", x: 0, y: 0, w: 1, h: 1, text: "글" }];
      C.svgPics(list, "API", draw).then((r) => {
        const a = r.list[0];
        t("F23 svgPics - 차트 → image(자리 · 크기 · 회전 그대로 · src = 올린 경로 · was = chart · svg 없음)", a.kind === "image" && a.x === 10 && a.y === 20 && a.w === 320 && a.h === 200 && a.rot === 15 && a.src === "assets/images/chart-1.png" && a.was === "chart" && !("svg" in a) && !("label" in a) && up.length === 1 && up[0][0] === "API" && up[0][2] === "image/png", r.list);
        t("F23 svgPics - 못 그린 차트 = other 그대로(svg 만 뺌) · svg 없는 other · 다른 종류는 그대로 · n 1 · lost 1", r.list[1].kind === "other" && r.list[1].label === "chart" && !("svg" in r.list[1]) && r.list[2] === list[2] && r.list[3] === list[3] && r.n === 1 && r.lost === 1, r);
        delete global.NexaImage;
      }, (e) => t("F23 svgPics - 던짐", false, String(e)));
    }
    // F8: 서식 있는 글 → 슬라이드 글 표기(slideText · htmlSlideText) - 서식이 없으면 전과 같은 글(회귀 없음)
    const ZW = "\u200b";
    t("F8 htmlSlideText - 서식 없는 HTML(Word 보통 문단 · 웹 p) = null(부르는 쪽은 전처럼 글 상자)", C.htmlSlideText("<p>글만</p>") === null && C.htmlSlideText('<html><head><meta name=ProgId content=Word.Document></head><body><p class=MsoNormal>첫 줄</p><p class=MsoNormal>둘째 줄</p></body></html>') === null && C.htmlSlideText("") === null);
    t("F8 htmlSlideText - 글꼴 · 크기만 다른 글(옮길 표기가 없음) = null", C.htmlSlideText('<p>보통 <span style="font-family:Gulim;font-size:20pt">큰 글</span> 끝</p><p>둘째 문단은 더 길게 써서 가장 많은 크기가 되게 합니다</p>') === null);
    t("F8 htmlSlideText - Excel HTML = null(칸 길 · F12 그대로)", C.htmlSlideText('<html><head><meta name=ProgId content=Excel.Sheet></head><body><table><tr><td><b>굵게</b></td></tr></table></body></html>') === null);
    t("F8 htmlSlideText - 여러 칸 표 = null(표 길)", C.htmlSlideText("<table><tr><td><b>가</b></td><td>나</td></tr></table>") === null);
    const W8 = '<html><head><meta name=ProgId content=Word.Document></head><body><h1>제목 하나</h1><p class=MsoNormal>보통 <b>굵게</b> <i>기울임</i> <u>밑줄</u> <span style="color:#C00000">빨강</span> <span style="background:yellow">형광</span> <s>취소</s> m<sup>2</sup> 끝_</p>'
      + '<ul><li>가<b>나</b></li><li>다<ul><li>안쪽</li></ul></li></ul><ol><li>하나</li><li>둘</li></ol><p style="text-align:center">가운데 <a href="https://x.com/a">링크</a> a*b <b><i>굵기울</i></b></p></body></html>';
    const s8 = C.htmlSlideText(W8), L8 = s8 ? s8.text.split("\n") : [];
    t("F8 줄 안 서식 - 굵게 · 기울임(앞뒤 폭 없는 빈칸) · 밑줄 · 부분 글자색 · 형광 · 취소선 · 위첨자 · 표기 글자 막기(끝_)",
      !!s8 && s8.rich && L8[1] === `보통 **굵게** ${ZW}*기울임*${ZW} __밑줄__ [[#C00000|빨강]] [[bg:#FFFF00|형광]] ~~취소~~ m^{2} 끝_`, L8);
    t("F8 제목 문단(섞임) = 그 줄 굵게 · 목록 = 글머리(수준마다 빈칸 4) · 번호", L8[0] === "**제목 하나**" && L8[2] === "• 가**나**" && L8[3] === "• 다" && L8[4] === "    ◦ 안쪽" && L8[5] === "1. 하나" && L8[6] === "2. 둘", L8);
    t("F8 링크 · 글 속 * 막기 · 굵게+기울임 겹침 · 맞춤이 섞이면 요소 맞춤 없음(버린 것에 적음)", L8[7] === `가운데 [[link:https://x.com/a|링크]] a*\u200ab **${ZW}*굵기울*${ZW}**` && !s8.align && s8.lost.includes("align-mixed"), [L8[7], s8 && s8.lost]);
    const u8 = C.htmlSlideText('<p style="text-align:center;color:#1F4E79">가 <b>나</b></p><p style="text-align:center"><span style="color:#1F4E79">다</span></p>');
    t("F8 요소 수준 - 모든 문단 맞춤 · 모든 글자색이 한 값이면 요소 align · color(줄 안 색 표기 없음)", !!u8 && u8.text === "가 **나**\n다" && u8.align === "center" && u8.color === "#1F4E79" && !u8.size, u8);
    const h8 = C.htmlSlideText("<h2>둘째 제목</h2><h2>또 <i>제목</i></h2>");
    t("F8 요소 수준 - 모든 문단이 같은 제목 = 요소 굵게 + 크기(h2 = 28px) · 줄에 ** 없음", !!h8 && h8.bold === true && h8.size === 28 && h8.text === `둘째 제목\n또 ${ZW}*제목*${ZW}`, h8);
    const e8 = C.htmlSlideText("<p><b>a**b</b> [[x|y]] ==z== {page} c<u>_</u></p>");
    t("F8 글 속 표기 글자는 막는다(rawText 와 같은 규칙) · 표기 글자로 끝나는 밑줄은 닫기 앞에 폭 없는 빈칸", !!e8 && e8.text === `**a*\u200a*\u200ab** [\u200b[x|y]\u200b] =\u200b=z=\u200b= {\u200bpage} c__${"_"}${ZW}__`, e8 && e8.text);
    t("F8 markEsc = studio.js rawText 와 같은 규칙", (() => { const src = require("fs").readFileSync(require("path").join(__dirname, "..", "studio.js"), "utf8"), l = src.split("\n").find((x) => x.includes("const rawText = (t) =>")); const raw = new Function(l.trim() + " return rawText;")(); return ["a*b", "==x== __u__ _{s} ~~t~~ [[c|d]] ^{e} {page}", "x_y [a] ~b"].every((s) => raw(s) === C.markEsc(s)); })());
    t("세 화면(index · page · sheet .html)이 nexa-rich.js 와 nexa-clip.js 를 싣는다 - fileSrcs · htmlParts · slideCopy 가 NexaRich 없이는 말없이 빈 결과(0.25.221 시트 F18 회귀 - 단위 시험은 NexaRich 를 직접 실어 놓쳤다)", ["index.html", "page.html", "sheet.html"].every((f) => { const h = require("fs").readFileSync(require("path").join(__dirname, "..", f), "utf8"); return /<script src="nexa-rich\.js[^"]*">/.test(h) && /<script src="nexa-clip\.js[^"]*">/.test(h); }));
    t("세 화면이 nexa-htmlgrid.js(HTML 표 읽기 공용 낮은 층 - PG-159)를 nexa-clip.js · nexa-rich.js 보다 먼저 싣는다 - nexa-clip 은 실을 때 NexaHtmlGrid 를 잡는다", ["index.html", "page.html", "sheet.html"].every((f) => { const h = require("fs").readFileSync(require("path").join(__dirname, "..", f), "utf8"), at = (n) => h.search(new RegExp('<script src="' + n + '\\.js[^"]*">')); return at("nexa-htmlgrid") >= 0 && at("nexa-htmlgrid") < at("nexa-clip") && at("nexa-htmlgrid") < at("nexa-rich"); })
      && /"nexa-htmlgrid\.js"/.test(require("fs").readFileSync(require("path").join(__dirname, "..", "server.py"), "utf8")));
    // htmlParts 의 글 조각에 블록이 실린다 - 섞인 HTML 의 글 상자도 서식째(slideText)
    const m8 = C.htmlParts('<p><b>굵은 앞 글</b></p><table><tr><td>가</td><td>나</td></tr></table><p>뒤 글</p>'), mt = m8 && m8.parts[0].blocks ? C.slideText(m8.parts[0].blocks) : null, mt2 = m8 && C.slideText(m8.parts[2].blocks);
    t("F8 htmlParts 글 조각 = 글 + 블록 · 서식 있는 조각 rich · 서식 없는 조각은 text 가 rawText(글)와 같다", !!mt && mt.rich && mt.text === "**굵은 앞 글**" && m8.parts[0].text === "굵은 앞 글" && !!mt2 && mt2.rich === false && mt2.text === C.markEsc(m8.parts[2].text), [mt, mt2]);
    const r0 = C.htmlParts(W), plainSame = r0.parts.filter((p) => p.kind === "text").every((p) => { const x = C.slideText(p.blocks); return x.rich === false && x.text === C.markEsc(p.text); });
    t("F8 회귀 - 서식 없는 Word 섞인 HTML(F2 사례)의 글 조각 = 전과 같은 글", plainSame);
    // F4: 페이지 본문 범위의 그림 → 그림 조각(htmlParts { pics }) · 주소 길(picPlan)
    const pgI = global.NexaRich.toHtml([{ id: "b1", type: "p", runs: [{ t: "앞 글" }] }, { id: "b2", type: "image", src: "assets/images/a.png", w: 80 }, { id: "b3", type: "p", runs: [{ t: "사이 " }, { t: "￼", img: { src: "assets/images/b.png", w: 40 } }] }, { id: "b4", type: "p", runs: [{ t: "￼", img: { src: "file:///C:/x.png" } }] }], { base: "http://h/w/ws1" });
    const ri = C.htmlParts(pgI, { pics: true });
    t("F4 htmlParts pics - 페이지 본문(data-nexa-page) 그림 블록 · 글자처럼 놓인 그림 = 그림 조각(문단 글 뒤) · file: 그림 = 개수 · 복사한 곳 base", !!ri && ri.parts.map((p) => p.kind).join() === "text,image,text,image" && ri.parts[1].src === "assets/images/a.png" && ri.parts[1].w === 80 && ri.parts[2].text === "사이" && ri.parts[3].src === "assets/images/b.png" && ri.images === 1 && ri.base === "http://h/w/ws1", ri);
    t("F4 htmlParts - pics 없이 · 표 없는 페이지 HTML = null(전과 같다) · Word HTML 의 그림은 pics 여도 개수만", C.htmlParts(pgI) === null && C.htmlParts(W, { pics: true }).parts.every((p) => p.kind !== "image") && C.htmlParts(W, { pics: true }).images === 1);
    const H = "http://h/w/ws1";
    t("F4 picPlan - 같은 작업 공간 = 경로 그대로 · 다른 작업 공간 = 받아 올림 · 절대 주소 · data: · file: = null",
      same(C.picPlan("assets/images/a.png", H, H), { src: "assets/images/a.png" }) && same(C.picPlan("assets/images/a.png", "", H), { src: "assets/images/a.png" })
      && same(C.picPlan("assets/images/a.png", "http://h/w/ws2", H), { url: "http://h/w/ws2/assets/images/a.png" }) && same(C.picPlan("http://h/w/ws1/assets/x.png", H, H), { src: "assets/x.png" })
      && same(C.picPlan("/w/ws1/assets/x.png", H, H), { src: "assets/x.png" }) && same(C.picPlan("/w/ws2/assets/x.png", "http://h/w/ws2", H), { url: "http://h/w/ws2/assets/x.png" })
      && same(C.picPlan("https://e.com/p.png", H, H), { url: "https://e.com/p.png" }) && same(C.picPlan("data:image/png;base64,AA", H, H), { url: "data:image/png;base64,AA" }) && C.picPlan("file:///C:/x.png", H, H) === null && C.picPlan("", H, H) === null);
    // F18: Word 그림(file:// 임시 파일) - 주소 모으기(fileSrcs) · 서버가 준 경로로 그림 조각(htmlParts { files }) · 받기(clipFiles - 글 해시 · 4글자 · 60개)
    const WP = '<html><head><meta name=ProgId content=Word.Document></head><body><p class=MsoNormal>글 첫 줄</p><p class=MsoNormal><img src="file:///C:/T/msohtmlclip1/01/clip_image001.png" width=96 height=48>그림 뒤</p><p>웹 <img src="https://e.com/w.png"></p></body></html>';
    const fs1 = C.fileSrcs(WP);
    t("F18 fileSrcs - file: 그림만 · 같은 것은 한 번 · 없으면 빈 목록", same(fs1, ["file:///C:/T/msohtmlclip1/01/clip_image001.png"]) && same(C.fileSrcs("<p>x</p>"), []) && same(C.fileSrcs(""), []), fs1);
    const rf = C.htmlParts(WP, { pics: true, files: { [fs1[0]]: "assets/images/w-1.png" } }), kf = rf ? rf.parts.map((p) => p.kind).join() : "";
    t("F18 htmlParts files - 받은 Word 그림 = 그림 조각(이 작업 공간 경로 · 그 문단 글 뒤) · 받지 못한 웹 그림 = 개수", kf === "text,image,text" && rf.parts[1].src === "assets/images/w-1.png" && rf.parts[0].text === "글 첫 줄\n그림 뒤" && rf.parts[2].text === "웹" && rf.images === 1, rf);
    t("F18 htmlParts - files 가 비었거나 없으면 전과 같다(표 없는 Word HTML = null)", C.htmlParts(WP, { pics: true }) === null && C.htmlParts(WP, { pics: true, files: {} }) === null, C.htmlParts(WP, { pics: true, files: {} }));
    // F18 실물(0.25.221 office_live W13 클립보드 덤프 꼴): Windows Chrome 은 Word 의 file:// 그림을 <img src="data:…"> 로 읽어 넣는다 - file:// 는 VML 조건부 주석(읽지 않음)에만.
    // 가짜 HTML(<img src="file://…">)만 보던 fileSrcs 는 빈 목록 → 슬라이드 · 시트가 그림을 버리고 글만 붙였다(페이지는 data: 를 올려서 됐다)
    const DU = "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAIAAACQd1PeAAAADElEQVR4nGP4z8AAAAMBAQDJ/pLvAAAAAElFTkSuQmCC";
    const WR = '<html xmlns:v="urn:schemas-microsoft-com:vml" xmlns:o="urn:schemas-microsoft-com:office:office" xmlns:w="urn:schemas-microsoft-com:office:word" xmlns="http://www.w3.org/TR/REC-html40">\r\n<head>\r\n<meta http-equiv=Content-Type content="text/html; charset=utf-8">\r\n<meta name=ProgId content=Word.Document>\r\n<meta name=Generator content="Microsoft Word 15">\r\n<style>\r\n<!--\r\np.MsoNormal {margin:0cm; font-size:10.0pt;}\r\n-->\r\n</style>\r\n</head>\r\n<body lang=KO style=\'tab-interval:40.0pt;word-wrap:break-word\'>\r\n<!--StartFragment-->\r\n\r\n'
      + '<p class=MsoNormal><a name="OLE_LINK8">그림 앞 글<span lang=EN-US> F18<o:p></o:p></span></a></p>\r\n\r\n'
      + '<p class=MsoNormal><span style=\'mso-bookmark:OLE_LINK8\'><span style=\'mso-ansi-language:\r\nKO;mso-no-proof:yes\'><!--[if gte vml 1]><v:shapetype id="_x0000_t75"\r\n coordsize="21600,21600" o:spt="75" o:preferrelative="t" path="m@4@5l@4@11@9@11@9@5xe"\r\n filled="f" stroked="f">\r\n <v:stroke joinstyle="miter"/>\r\n <o:lock v:ext="edit" aspectratio="t"/>\r\n</v:shapetype><v:shape id="Picture_x0020_1" o:spid="_x0000_i1025" type="#_x0000_t75"\r\n style=\'width:60pt;height:30pt;visibility:visible;mso-wrap-style:square\'>\r\n <v:imagedata src="file:///C:/Users/u/AppData/Local/Temp/msohtmlclip1/01/clip_image001.png"\r\n  o:title=""/>\r\n</v:shape><![endif]--><![if !vml]><img width=80 height=40\r\nsrc="' + DU + '"\r\nv:shapes="Picture_x0020_1"><![endif]></span>그림 자리<span lang=EN-US><o:p></o:p></span></span></p>\r\n\r\n'
      + '<span style=\'mso-bookmark:OLE_LINK8\'></span>\r\n\r\n<p class=MsoNormal><span lang=EN-US><o:p>&nbsp;</o:p></span></p>\r\n\r\n<!--EndFragment-->\r\n</body>\r\n\r\n</html>';
    t("F18 실물 꼴 - fileSrcs 는 빈 목록(원인 재현 - file:// 는 VML 주석 안에만) · pastePics = 브라우저가 넣은 data: 그림 하나", same(C.fileSrcs(WR), []) && same(C.pastePics(WR), [DU]), C.pastePics(WR).map((x) => x.slice(0, 30)));
    t("F18 실물 꼴 - 그림 없이는 전과 같다(htmlParts = null · textOverPic = 거짓 · 갈래 판정은 Word 글 + 그림 = 그림 받기 길)", C.htmlParts(WR, { pics: true }) === null && C.textOverPic({ html: WR, plain: "그림 앞 글 F18\r\n 그림 자리\r\n\r\n" }) === false);
    const rr = C.htmlParts(WR, { pics: true, files: { [DU]: "assets/images/w-9.png" } }), kr = rr ? rr.parts.map((p) => p.kind).join() : "";
    t("F18 실물 꼴 htmlParts files - 글 상자 글('그림 앞 글 F18\\n그림 자리' - 그림 자리 빈칸 · 끝 빈 문단 없음) + 그림 조각(작업 공간 경로 · 크기)", kr === "text,image" && rr.parts[0].text === "그림 앞 글 F18\n그림 자리" && rr.parts[1].src === "assets/images/w-9.png" && rr.parts[1].w > 0 && rr.images === 0, rr);
    const sp = C.sheetParts(rr ? rr.parts.filter((p) => p.kind !== "image") : []);
    t("F18 실물 꼴 sheetParts - 시트 칸 = 문단마다 한 행('그림 앞 글 F18' · '그림 자리' - 앞 빈칸 없음)", same(sp.map((x) => [x.r, x.text]), [[0, "그림 앞 글 F18"], [1, "그림 자리"]]), sp);
    const XLD = '<html xmlns:x="urn:schemas-microsoft-com:office:excel"><head><meta name=ProgId content=Excel.Sheet></head><body><table><tr><td>가<img src="' + DU + '"></td><td>나</td></tr></table></body></html>';
    const PPD = '<html><head><meta name=ProgId content=PowerPoint.Slide></head><body><p>글 하나<img src="' + DU + '"></p></body></html>';
    t("F18 pastePics - Excel(data: · file:) = 빈 목록 · 웹 · PowerPoint HTML 의 data: = 빈 목록(전과 같다) · 옛 꼴 Word(<img file://>) = file 주소 · 빈 HTML = 빈 목록",
      same(C.pastePics(XLD), []) && same(C.pastePics(XLD.replace(DU, "file:///C:/x.png")), []) && same(C.pastePics('<p>웹 <img src="' + DU + '"></p>'), []) && same(C.pastePics(PPD), [])
      && same(C.pastePics(WP), ["file:///C:/T/msohtmlclip1/01/clip_image001.png"]) && same(C.pastePics(""), []) && same(C.pastePics(null), []));
  }
  FAKE_DP = global.DOMParser;
  delete global.DOMParser;
}
/** F18 clipFiles(가짜 api) · PG-175 slideCopy */
function gaps5() {
  const calls = [];
  const api = async (m, url, body) => { calls.push({ m, url, body }); return { ok: true, data: { srcs: { [body.urls[0]]: "assets/images/w-1.png", "file:///other.png": "assets/x.png" } } }; };
  const U = ["file:///C:/a.png", "file:///C:/a.png", "https://e.com/x.png", "file:///C:/b.png"];
  return C.clipFiles({ api, deck: "d1", plain: "가나다라\r\n", urls: U }).then(async (map) => {
    const want = require("crypto").createHash("sha256").update("가나다라").digest("hex");
    t("F18 clipFiles - /api/clip-file · 글 해시(\\r\\n → \\n · 끝 줄바꿈 뗌) · file: 만 · 같은 것 한 번 · 보낸 주소의 답만", calls.length === 1 && calls[0].url === "/api/clip-file" && calls[0].body.text === want && JSON.stringify(calls[0].body.urls) === JSON.stringify(["file:///C:/a.png", "file:///C:/b.png"]) && JSON.stringify(map) === JSON.stringify({ "file:///C:/a.png": "assets/images/w-1.png" }), [calls, map]);
    calls.length = 0;
    const m2 = await C.clipFiles({ api, deck: "d1", plain: "가나", urls: U }), m3 = await C.clipFiles({ api, deck: "d1", plain: "가나다라", urls: ["https://e.com/x.png"] });
    const m4 = await C.clipFiles({ api: async () => { throw new Error("x"); }, deck: "d1", plain: "가나다라", urls: U }), m5 = await C.clipFiles({ api: async () => ({ ok: true, data: { ok: false, reason: "nomatch" } }), deck: "d1", plain: "가나다라", urls: U });
    t("F18 clipFiles - 글 4글자 미만 · file: 없음 = 묻지 않음 · 실패 · nomatch = 빈 객체", calls.length === 0 && [m2, m3, m4, m5].every((m) => JSON.stringify(m) === "{}"), [m2, m3, m4, m5]);
    // F18 clipPics - 세 화면 공용 받기: file:// = clip-file · data:image(png · jpeg · gif) = 올리기 · 그 밖 = 없음
    const keepFetch = global.fetch, ups = [];
    global.fetch = async (u) => ({ ok: true, blob: async () => new Blob([Buffer.from("x")], { type: /^data:image\/(\w+)/.exec(u) ? "image/" + /^data:image\/(\w+)/.exec(u)[1] : "text/plain" }) });
    global.NexaImage = { upload: async (a2, f) => { ups.push([f.name, f.type]); return { ok: true, src: "assets/images/up-" + ups.length + ".png", nw: 1, nh: 1 }; } };
    calls.length = 0;
    const PD = "data:image/png;base64,AAAA", SV = "data:image/svg+xml;base64,AAAA";
    const mp = await C.clipPics({ api, deck: "d1", plain: "가나다라", urls: ["file:///C:/a.png", PD, PD, SV, "https://e.com/x.png"] });
    const mq = await C.clipPics({ api, deck: "d1", plain: "가나다라", urls: [PD] }), nq = calls.length;
    // PG-163 webPics - 웹 http(s) 그림: 브라우저가 받아 올리기 · 이 작업 공간 자산 = 경로 그대로 · 그림 아님 · 받기 실패 · 시간 넘김 = failed(주소 그대로 둘 것)
    {
      const ups2 = [], seen = [];
      global.fetch = (u) => { seen.push(u); if (/cors/.test(u)) return Promise.reject(new Error("CORS")); if (/slow/.test(u)) return new Promise(() => {}); return Promise.resolve({ ok: true, blob: async () => new Blob([Buffer.from("x")], { type: /page/.test(u) ? "text/html" : "image/png" }) }); };
      global.NexaImage = { upload: async (a2, f) => { ups2.push(f.name); return { ok: true, src: "assets/images/web-" + ups2.length + ".png", nw: 1, nh: 1 }; } };
      const W = await C.webPics({ api, here: "http://h:1/w/ws1-abc/", wait: 30, urls: ["https://e.com/a/pic.png?x=1", "https://e.com/a/pic.png?x=1", "http://h:1/w/ws1-abc/assets/images/own.png", "https://cors.e.com/b.png", "https://e.com/page.html", "https://slow.e.com/c.png", "data:image/png;base64,AAAA", "file:///C:/x.png"] });
      t("PG-163 webPics - 받은 것 = 올린 경로(같은 것 한 번 · 이름 = 주소 끝) · 이 작업 공간 = 경로 그대로 · CORS · 그림 아님 · 시간 넘김 = failed · data: · file: 은 보지 않음",
        W.map["https://e.com/a/pic.png?x=1"] === "assets/images/web-1.png" && W.map["http://h:1/w/ws1-abc/assets/images/own.png"] === "assets/images/own.png" && ups2.length === 1 && ups2[0] === "pic.png"
        && JSON.stringify(W.failed.slice().sort()) === JSON.stringify(["https://cors.e.com/b.png", "https://e.com/page.html", "https://slow.e.com/c.png"]) && !seen.some((u) => /^(data|file):/.test(u)), [W, ups2, seen]);
      const W2 = await C.webPics({ api: null, here: "http://h:1/w/ws1-abc/", urls: ["https://e.com/z.png"] }), W3 = await C.webPics({ api, urls: [] });
      t("PG-163 webPics - api 없음 = failed · 빈 목록 = 빈 결과", W2.failed.length === 1 && !Object.keys(W2.map).length && !W3.failed.length && !Object.keys(W3.map).length, [W2, W3]);
      const n0 = seen.length, W4 = await C.webPics({ api, here: "http://h:1/", urls: ["http://h:1/w/other/assets/images/t.png", "http://h:1/assets/images/mine.png", "http://h:1/w/ws1-abc/assets/x.png"] });
      const W5 = await C.webPics({ api, here: "http://h:1/w/ws1-abc/", urls: ["http://h:1/w/other/assets/images/t.png"] });
      t("0.25.223 webPics - 같은 서버 다른 작업 공간(서버 뿌리 here + /w/other/… · /w/ws1 here + /w/other/…) = 절대 주소 그대로(map · failed 아님 · 받지 않음) · 서버 뿌리 자산 = 경로(D2 · clip219 ⑦)",
        !("http://h:1/w/other/assets/images/t.png" in W4.map) && !("http://h:1/w/ws1-abc/assets/x.png" in W4.map) && W4.map["http://h:1/assets/images/mine.png"] === "assets/images/mine.png" && !W4.failed.length
        && !Object.keys(W5.map).length && !W5.failed.length && seen.length === n0, [W4, W5, seen.slice(n0)]);
    }
    global.fetch = keepFetch; delete global.NexaImage;
    t("F18 clipPics - file: = /api/clip-file 한 번 · data:png = 올리기 한 번(같은 것 한 번) · svg · https = 없음 · data: 만이면 clip-file 묻지 않음",
      calls.length === 1 && calls[0].url === "/api/clip-file" && JSON.stringify(calls[0].body.urls) === JSON.stringify(["file:///C:/a.png"]) && JSON.stringify(mp) === JSON.stringify({ "file:///C:/a.png": "assets/images/w-1.png", [PD]: "assets/images/up-1.png" })
      && nq === 1 && JSON.stringify(mq) === JSON.stringify({ [PD]: "assets/images/up-2.png" }) && ups.length === 2 && ups[0][1] === "image/png", [calls, mp, mq, ups]);
    // PG-175: 슬라이드 글 편집 중 고른 글 → HTML · 글(기울임 · 굵게 · 색 · 폭 없는 글자 빼기)
    const part = [{ id: "l1", type: "p", runs: [{ t: "\u200b" }, { t: "기울임", i: true }, { t: "\u200b 보통 " }, { t: "굵게", b: true, c: "primary" }, { t: " a*\u200ab" }] }, { id: "l2", type: "p", runs: [{ t: "둘째", u: true, link: "#3", font: "title" }] }];
    const r = C.slideCopy(part, (v) => (v === "primary" ? "#1f4e79" : null)), ownM = /data-nexa-page="([^"]*)"/.exec(r ? r.html : ""), bl = ownM ? JSON.parse(decodeURIComponent(ownM[1])) : [];
    const runs = bl.flatMap((b) => b.runs), by = (x) => runs.find((q) => q.t === x) || {};
    t("PG-175 slideCopy - 글 = 폭 없는 글자 · 별 막음 없음 · 줄 = 문단", !!r && r.plain === "기울임 보통 굵게 a*b\n둘째" && !/[\u200a\u200b]/.test(r.html), r && r.plain);
    t("PG-175 slideCopy - HTML = 기울임(font-style · <i>) · 굵게 · 색 토큰 → #hex · 슬라이드 번호 링크 · 글꼴 역할은 뺌", !!r && /italic|<i>|<em>/.test(r.html) && by("기울임").i === true && by("굵게").b === true && by("굵게").c === "#1F4E79" && by("둘째").u === true && !("link" in by("둘째")) && !("font" in by("둘째")), runs);
    t("PG-175 slideCopy - 받는 쪽(nexa-rich fromHtml) 이 기울임을 읽음", (() => { const fr = global.NexaRich.fromHtml(r.html, {}); return fr.blocks.flatMap((b) => b.runs || []).some((q) => q.t === "기울임" && q.i); })());
    const plainHtml = '<p><span style="font-style:italic">기울임</span> 보통</p>', fr2 = global.NexaRich.fromHtml(plainHtml, {});
    t("PG-175 받는 쪽 - 밖의 HTML 의 font-style:italic 도 읽음(nexa-rich)", fr2.blocks.flatMap((b) => b.runs || []).some((q) => q.t === "기울임" && q.i), fr2.blocks);
    t("PG-175 slideCopy - 글이 없으면 null", C.slideCopy([{ type: "p", runs: [{ t: "\u200b" }] }]) === null && C.slideCopy(null) === null);
    // PG-182: 슬라이드 글 편집 중 붙여넣기 - studio.js richEdit 의 pasteHtml 과 같은 길(htmlSlideText → 줄마다 Render.runs → NexaText.fromPairs · 막음 글자 빼기)
    {
      require("../nexa-text.js"); const RJ = require("../render.js"), RN = (global.Render || RJ).runs, NT = global.NexaText;
      const hook = (html) => { const st = C.htmlSlideText(html); if (!st || !st.rich) return null; const zw = (s) => String(s).replace(/\* /g, "*").replace(/[ ​]/g, "");
        const l = st.text.split("\n").map((ln) => ({ type: "p", runs: NT.fromPairs(RN(ln)).map((q) => ({ ...q, t: zw(q.t), ...(st.bold ? { b: true } : {}), ...(st.color && !q.c ? { c: st.color } : {}) })).filter((q) => q.t) })); return l.some((b) => b.runs.length) ? l : null; };
      const got = hook(r.html), gr = got ? got.flatMap((b) => b.runs) : [], g = (x) => gr.find((q) => q.t === x) || {};
      t("PG-182 슬라이드 복사 HTML → 편집 중 붙여넣기 블록 - 줄 = 문단 · 기울임 · 굵게 · 막음 글자 없음 · 별 글자 그대로", !!got && got.length === 2 && g("기울임").i === true && g("굵게").b === true && gr.every((q) => !/[ ​]/.test(q.t)) && gr.some((q) => q.t.includes("a*b")), got);
      t("PG-182 서식 없는 HTML · 표만 · Excel = null(전처럼 글)", hook("<p>그냥 글</p>") === null && hook("<table><tr><td>a</td><td>b</td></tr></table>") === null && hook('<html><head><meta name=ProgId content=Excel.Sheet></head><body><p><b>굵게</b></p></body></html>') === null, [hook("<p>그냥 글</p>")]);
      const red = hook('<p><span style="color:#FF0000">전부 빨강</span></p>');
      t("PG-182 글 전체가 한 색(요소 수준 color) = run 색으로", !!red && red[0].runs[0].c === "#FF0000", red);
    }
  });
}
var FACE_XL, FAKE_DP;  // var(초기값 없음) - 위 블록에서 먼저 채운다
/** 골라 붙여넣기(special)의 '원본 글꼴 유지' 항목 - 가짜 클립보드 · 가짜 고르기 창. 화면이 face 를 켜고 · 표에 글꼴 이름이 있을 때만 항목 face · 고르면 tableFace 를 넘긴다 */
function faceSpecial() {
  const run = (html, face, pick, more) => new Promise((done) => {
    let shown = "", click = null;
    const back = { className: "", remove() {}, addEventListener: (k, f) => { if (k === "click") click = f; }, querySelector: (q) => (q === "[data-png]" ? { addEventListener() {} } : { focus() {} }) };
    Object.defineProperty(back, "innerHTML", { set: (v) => { shown = v; }, get: () => shown });
    global.document = { getElementById: () => ({}), createElement: () => back, head: { appendChild() {} }, body: { appendChild: () => setTimeout(() => click({ target: { closest: () => ({ dataset: { v: shown.includes(`data-v="${pick}"`) ? pick : "" } }) } }), 0) },
      activeElement: null, addEventListener() {}, removeEventListener() {}, contains: () => false };
    const blob = (v) => ({ text: async () => v });
    Object.defineProperty(global, "navigator", { value: { clipboard: { read: async () => [{ types: ["text/html", "text/plain"], getType: async (ty) => blob(ty === "text/html" ? html : "원본 글꼴 시험 글\t둘") }] } }, configurable: true });
    global.DOMParser = FAKE_DP;
    C.special({ face, toast: () => {}, ...(more || {}), pasteAs: (mode, d) => { done({ mode, d, shown }); return []; } }).then((r) => { if (r === null) done({ mode: null, shown }); });
  });
  const NOFONT = "<html><body><table><tr><td>가</td><td>나</td></tr></table></body></html>";
  return run(FACE_XL, true, "face").then((a) => {
    t("골라 붙여넣기 - 화면이 face 를 켜고 표에 글꼴 이름이 있으면 '원본 글꼴 유지' · 고르면 mode face + tableFace(ff)", a.mode === "face" && a.shown.includes("원본 글꼴 유지") && !!a.d.tableFace && a.d.tableFace.rows[0][0].ff === "Arial" && !("ff" in a.d.table.rows[0][0]), [a.mode, a.shown]);
    return run(FACE_XL, false, "face");
  }).then((b) => {
    t("골라 붙여넣기 - 화면이 face 를 켜지 않으면(페이지 · 시트) 항목 없음 · 전과 같은 항목", b.mode === null && !b.shown.includes('data-v="face"') && b.shown.includes('data-v="default"') && b.shown.includes('data-v="text"'), b.shown);
    return run(NOFONT, true, "face");
  }).then((c) => {
    t("골라 붙여넣기 - 표에 글꼴 이름이 없으면 항목 없음", c.mode === null && !c.shown.includes('data-v="face"') && c.shown.includes('data-v="default"'), c.shown);
    return run(NOFONT, false, "text", { off: { table: "글 상자 안에는 표를 넣을 수 없습니다" } });
  }).then((x) => {
    t("골라 붙여넣기 - 화면이 off 로 끈 항목(F9 글 상자 안 [표로]) = 눌리지 않고 설명 대신 까닭 · 다른 항목은 그대로", x.mode === "text" && x.shown.includes('data-v="default" disabled><b>표로</b><span>글 상자 안에는 표를 넣을 수 없습니다</span>') && x.shown.includes('data-v="text"><b>'), x.shown);
    // F17: PowerPoint 도형 '개체로' - 화면이 ppt 를 주고 공용 판정(pptAsk)이면 항목 ppt · 고르면 mode ppt · 고유 형식을 끄면 까닭과 함께 꺼짐
    return run(PPTH, false, "ppt", { ppt: true });
  }).then((p1) => {
    t("F17 골라 붙여넣기 - PowerPoint 글(도형) + 화면 ppt = '개체로'(mode ppt) · 표로 · 글로도 그대로", p1.mode === "ppt" && p1.shown.includes('data-v="ppt"><b>개체로</b>') && p1.shown.includes('data-v="text"'), p1.shown);
    return run(PPTH, false, "ppt");
  }).then((p2) => {
    t("F17 골라 붙여넣기 - 화면이 ppt 를 주지 않으면(페이지 · 시트) 항목 없음", p2.mode === null && !p2.shown.includes('data-v="ppt"'), p2.shown);
    return run(FACE_XL, false, "ppt", { ppt: true });
  }).then((p3) => {
    t("F17 골라 붙여넣기 - 표가 든 HTML(표 길이 먼저) = 항목 없음", p3.mode === null && !p3.shown.includes('data-v="ppt"'), p3.shown);
    localStorage.setItem("nexa-clipNative", "0");
    return run(PPTH, false, "none", { ppt: true });
  }).then((p4) => {
    localStorage.setItem("nexa-clipNative", "1");
    t("F17 골라 붙여넣기 - 고유 형식을 끄면 '개체로'는 눌리지 않고 까닭", p4.mode === null && p4.shown.includes('data-v="ppt" disabled><b>개체로</b><span>PowerPoint 고유 형식 주고받기가 꺼져 있습니다'), p4.shown);
    return run(PPTH, false, "none", { ppt: true, off: { object: "여기에는 개체를 붙일 수 없습니다" } });
  }).then((p5) => {
    t("F17 골라 붙여넣기 - 화면이 개체 자리를 끄면(off.object) 그 까닭", p5.mode === null && p5.shown.includes('data-v="ppt" disabled><b>개체로</b><span>여기에는 개체를 붙일 수 없습니다'), p5.shown);
    delete global.DOMParser; delete global.document;
  });
}
const PPTH = '<html><head><meta name=ProgId content=PowerPoint.Slide></head><body><p>도형 글</p></body></html>';
/** F5(다른 작업 공간의 같은 종류 - 원본 그대로 · 그림 옮기기 · 시트 연결 끊기) · F6(회전 rot · 묶음 회전 계산 · 서식 rich) - 가짜 fetch · NexaImage 로 */
function f5f6() {
  const near = (a, b) => Math.abs(a - b) < 1e-6, nearBox = (r, e) => ["x", "y", "w", "h", "rot"].every((k) => near(r[k], e[k]));
  // ---- F6 ① 회전 - clean 이 다듬고 보관(JSON)을 지나도 남는다
  {
    const cl = C.clean([{ kind: "shape", shape: "rect", rot: -30 }, { kind: "shape", shape: "line", rot: 10 }, { kind: "table", rows: [], rot: 5 }, { kind: "image", rot: 360 }, { kind: "text", rot: "x" }, { kind: "text", rot: 12.34, rich: "x" }, { kind: "shape", shape: "ellipse", rich: [{ type: "p", runs: [{ t: "a", b: true }] }] }]);
    t("F6 rot - clean: 음수는 0~360 · 선 · 표 · 0(360) · 숫자 아님은 뺌 · 0.1 단위 · rich 는 배열만", cl[0].rot === 330 && !("rot" in cl[1]) && !("rot" in cl[2]) && !("rot" in cl[3]) && !("rot" in cl[4]) && cl[5].rot === 12.3 && !("rich" in cl[5]) && Array.isArray(cl[6].rich), cl);
    const keep = C.get(); C.put({ id: "rot1", kind: "page", ws: "", portable: cl, plain: "", t: Date.now() });
    const back = C.clean(C.get().portable); C.put(keep);
    t("F6 rot - 보관(localStorage JSON) 왕복 뒤에도 rot · rich 그대로", back[0].rot === 330 && back[5].rot === 12.3 && back[6].rich[0].runs[0].b === true, back);
    const se = C.slideEls([{ kind: "shape", shape: "rect", x: 0, y: 0, w: 10, h: 10, rot: 45 }, { kind: "shape", shape: "line", x: 0, y: 0, w: 10, h: 0, rot: 45 }, { kind: "image", src: "a.png", x: 0, y: 0, w: 5, h: 5, rot: 10 }, { kind: "table", rows: [["a"]], x: 0, y: 0, w: 5, h: 5, rot: 10 }]);
    t("F6 rot - PowerPoint 고유 형식(slideEls) 요소에 rot(선 · 표 제외)", se[0].rot === 45 && !("rot" in se[1]) && se[2].rot === 10 && !("rot" in se[3]), se);
  }
  // ---- F6 ② 묶음의 회전 · 뒤집기 → 자식 상자(render.js transform: rotate · scaleX · scaleY · 가운데 기준)
  {
    t("F6 xfPt · xfBox - 변환 없음(null = 맨 위 요소 · 묶음 밖 선)이면 좌표 그대로(던지지 않음 - 0.25.220 clipx 회귀)", JSON.stringify(C.xfPt(null, 5, 6)) === "[5,6]" && C.xfBox(null, 10, 20, 100, 50, 0).x === 10, C.xfPt(null, 5, 6));
    const g90 = C.grpXf({ x: 100, y: 100, w: 200, h: 100, rot: 90 });
    t("F6 묶음 90° - 자식 중심을 묶음 중심 기준으로 돌림 + 회전 더함", nearBox(C.xfBox(g90, 0, 0, 20, 10, 0), { x: 235, y: 55, w: 20, h: 10, rot: 90 }) && C.xfBox(g90, 0, 0, 20, 10, 30).rot === 120, C.xfBox(g90, 0, 0, 20, 10, 0));
    const p = C.xfPt(g90, 0, 0), q = C.xfPt(g90, 200, 0);
    t("F6 묶음 90° - 선 끝점도 같은 변환", near(p[0], 250) && near(p[1], 50) && near(q[0], 250) && near(q[1], 250), [p, q]);
    const gh = C.grpXf({ x: 100, y: 100, w: 200, h: 100, flipH: true });
    t("F6 묶음 좌우 뒤집기 - 자리는 거울 · 글은 서 있게(0°) · 자식 30° → 330°", nearBox(C.xfBox(gh, 0, 0, 20, 10, 0), { x: 280, y: 100, w: 20, h: 10, rot: 0 }) && C.xfBox(gh, 0, 0, 20, 10, 30).rot === 330, C.xfBox(gh, 0, 0, 20, 10, 30));
    const gv = C.grpXf({ x: 0, y: 0, w: 100, h: 100, flipV: true });
    t("F6 묶음 상하 뒤집기 - 180°", nearBox(C.xfBox(gv, 0, 0, 10, 10, 0), { x: 0, y: 90, w: 10, h: 10, rot: 180 }), C.xfBox(gv, 0, 0, 10, 10, 0));
    const outer = C.grpXf({ x: 0, y: 0, w: 100, h: 100, rot: 180 }), inner = C.grpXf({ x: 0, y: 0, w: 50, h: 50 }, outer);
    t("F6 묶음 안 묶음 - 바깥 변환을 이어 받음", nearBox(C.xfBox(inner, 0, 0, 10, 10, 0), { x: 90, y: 90, w: 10, h: 10, rot: 180 }), C.xfBox(inner, 0, 0, 10, 10, 0));
    t("F6 변환 없음 = 그대로", nearBox(C.xfBox(null, 5, 6, 7, 8, 0), { x: 5, y: 6, w: 7, h: 8, rot: 0 }));
  }
  // ---- F6 ③ 슬라이드 글 → rich(페이지 블록) - 표기 해석은 슬라이드 화면의 Render.runs 그대로 · slideText 로 되돌리면 같은 서식(PG-175 기울임)
  {
    const R = require("../render.js"), runs = (global.Render || R).runs;
    const src = "가 **굵게** \u200b*기울임*\u200b __밑줄__ [[#FF0000|빨강]] a*\u200ab\n둘째 [[link:https://x.y/|웹]] [[link:#3|쪽]]";
    const rich = C.slideRich(src, { align: "center", size: 15, color: "#112233" }, runs, null), all = rich ? rich.flatMap((b) => b.runs) : [], by = (s) => all.find((r) => r.t === s) || {};
    t("F6 ③ slideRich - 줄 = 문단 · 맞춤은 문단 · 요소 크기 · 글자색은 run 마다", rich && rich.length === 2 && rich[0].align === "center" && by("굵게").size === 15 && by("가 ").c === "#112233", rich);
    t("F6 ③ slideRich - 굵게 · 기울임 · 밑줄 · 색 run", by("굵게").b === true && by("기울임").i === true && by("밑줄").u === true && by("빨강").c === "#FF0000", all);
    t("F6 ③ slideRich - 폭 없는 빈칸(U+200B) · 별 막음(U+200A)이 run 에 남지 않음", all.every((r) => !/[\u200a\u200b]/.test(r.t)) && all.some((r) => r.t.includes("a*b")), all.map((r) => r.t));
    t("F6 ③ slideRich - 웹 링크만 남기고 슬라이드 번호 링크(#3)는 글만", by("웹").link === "https://x.y/" && !("link" in by("쪽")), [by("웹"), by("쪽")]);
    const st = C.slideText(rich), back = runs(st.text.split("\n")[0]), it = back.find((r) => r[0].replace(/\u200b/g, "") === "기울임");
    t("F6 ③ 왕복 - slideText 로 되돌리면 기울임 · 굵게 · 맞춤이 남음(PG-175)", st.rich && st.align === "center" && it && it[1].italic === true && back.some((r) => r[0] === "굵게" && r[1].bold), [st, back]);
    t("F6 ③ slideRich - 글이 없으면 null · 서식 없으면 run 하나", C.slideRich("  ", {}, runs) === null && JSON.stringify(C.slideRich("그냥", {}, runs)) === JSON.stringify([{ type: "p", runs: [{ t: "그냥" }] }]));
    t("F6 clean - rich 통과(배열)", Array.isArray(C.clean([{ kind: "text", text: "x", rich }])[0].rich));
  }
  // ---- F5 그림 옮기기 · 시트 연결 끊기(moveIn) - 가짜 fetch · NexaImage
  const keepLoc = global.location, keepFetch = global.fetch, keepFile = global.File, fetched = [];
  global.location = { pathname: "/w/ws1-abc/studio/index.html", href: "http://h:1/w/ws1-abc/studio/index.html" };
  global.fetch = async (url) => { fetched.push(url); if (/gone/.test(url)) throw new Error("404"); if (/e404/.test(url)) return { ok: false, status: 404, blob: async () => ({ type: "application/json" }) }; return { ok: true, blob: async () => ({ type: /html/.test(url) ? "text/html" : "image/png" }) }; };
  global.File = function (parts, name, opt) { this.name = name; this.type = opt && opt.type; };
  global.NexaImage = { upload: async (api, f) => ({ ok: true, src: "assets/images/up-" + f.name, nw: 10, nh: 10 }) };
  const slideAssets = (list) => {  // studio.js elAssets 와 같은 꼴(시험용 사본)
    const pics = [], links = [];
    const walk = (x, arr, up) => {
      if (x.type === "group") { const empty = () => { if (x.children.length) return; const i = arr.indexOf(x); if (i >= 0) { arr.splice(i, 1); if (up) up(); } }; for (const c of x.children) walk(c, x.children, empty); }
      if (x.type === "image" && x.src) pics.push({ src: x.src, set: (v) => { x.src = v; }, drop: () => { const i = arr.indexOf(x); if (i >= 0) { arr.splice(i, 1); if (up) up(); } } });
      if (x.link && typeof x.link === "object") links.push({ cut: () => { delete x.link; } });
    };
    for (const x of list) walk(x, list, null);
    return { pics, links };
  };
  const src = [
    { id: "e1", type: "image", src: "assets/a.png" }, { id: "e2", type: "image", src: "assets/a.png" },
    { id: "g", type: "group", x: 0, y: 0, w: 10, h: 10, children: [{ id: "g1", type: "image", src: "assets/gone.png" }, { id: "g2", type: "rect" }] },
    { id: "c", type: "chart", link: { deck: "d1", tab: "T", range: "A1:B2", as: "chart" }, categories: ["가"], series: [{ name: "s", data: [1] }] },
    { id: "t", type: "text", text: "x", link: "#s07" }, { id: "h", type: "image", src: "http://h:1/w/ws1-abc/assets/here.png" },
    { id: "eg", type: "group", x: 0, y: 0, w: 10, h: 10, children: [{ id: "eg1", type: "image", src: "assets/gone.png" }, { id: "eg2", type: "group", children: [{ id: "eg3", type: "image", src: "assets/gone2.png" }] }] },
  ];
  const plan = C.picPlan("assets/a.png", C.baseUrl("/w/other"), C.baseUrl("/w/ws1-abc"));
  t("F5 picPlan - 다른 작업 공간 뿌리 → 그 작업 공간 주소로 받기", plan && plan.url === "http://h:1/w/other/assets/a.png", plan);
  return C.fetchPic("http://x/page.html", "p.html", null, { image: true }).then((r0) => {
    t("F5 fetchPic - opt.image 면 그림이 아닌 것은 올리지 않음(null)", r0 === null, r0);
    return Promise.all([C.fetchPic("http://x/assets/images/e404.png", "e404.png", null), C.fetchPic("http://x/page.html", "p.png", null), C.fetchPic("http://x/assets/ok.png", "ok.png", null)]);
  }).then(([e1, e2, e3]) => {
    t("0.25.222 fetchPic - 실패 응답(404 · 오류 JSON)은 opt 없이도 올리지 않음 · 그림이 아닌 응답도 · 그림은 올림(localize 길 - clip222 7a)", e1 === null && e2 === null && !!e3 && e3.src === "assets/images/up-ok.png", [e1, e2, e3]);
    return C.moveIn(src, { ws: "/w/other" }, slideAssets, null);
  }).then((r) => {
    const by = (id) => r.data.find((x) => x.id === id) || {};
    t("F5 moveIn - 다른 작업 공간 그림을 받아 올림 · 같은 주소는 한 번만 받음", by("e1").src === "assets/images/up-a.png" && by("e2").src === "assets/images/up-a.png" && fetched.filter((u) => /\/a\.png$/.test(u)).length === 1 && fetched.includes("http://h:1/w/other/assets/a.png"), [r.data, fetched]);
    t("F5 moveIn - 여기 작업 공간 주소의 그림은 경로로(받지 않음)", by("h").src === "assets/here.png" && !fetched.some((u) => /here/.test(u)), by("h"));
    t("F5 moveIn - 못 가져온 그림은 그 개체만 뺌(묶음 안 자식 - 하나 남으면 묶음 유지) · 개수", r.lost === 3 && by("g").children.length === 1 && by("g").children[0].id === "g2", [r.lost, by("g")]);
    t("F5 moveIn - 자식 그림을 모두 못 가져와 빈 묶음이 되면 묶음째 뺌(묶음 안 묶음까지)", !r.data.some((x) => x.id === "eg"), r.data.map((x) => x.id));
    const pp = C.portableOf([{ type: "rect", x: 0, y: 0, w: 10, h: 10, rot: 30 }, { type: "image", src: "a.png", x: 0, y: 0, w: 5, h: 5, rot: -90 }, { type: "line", x1: 0, y1: 0, x2: 5, y2: 5, rot: 30 }], "");
    t("F6 portableOf(PowerPoint → 페이지 · 시트) - 요소 rot 을 공용 모형에(선은 없음)", pp.list[0].rot === 30 && pp.list[1].rot === 270 && !("rot" in pp.list[2]), pp.list);
    t("F5 moveIn - 시트 연결은 끊고 값은 남김 · 글 링크(#s07)는 그대로", r.cut === 1 && !("link" in by("c")) && by("c").categories[0] === "가" && by("c").series[0].data[0] === 1 && by("t").link === "#s07", [by("c"), by("t")]);
    t("F5 moveIn - 원본(보관한 사본)은 건드리지 않음", src[0].src === "assets/a.png" && src[2].children.length === 2 && !!src[3].link, src);
    // 공용 배선(pasteRec) - 같은 종류 · 다른 작업 공간 · 원본 있음 → o.assets 로 옮긴 뒤 o.paste
    require(require("path").join(__dirname, "..", "nexa-objects.js"));
    const H = {}, doc = { addEventListener: (k, f) => { (H[k] = H[k] || []).push(f); }, removeEventListener: () => {}, activeElement: null, defaultView: { navigator: {}, addEventListener() {}, removeEventListener() {} } };
    const layer = { ownerDocument: doc, addEventListener() {}, removeEventListener() {}, querySelectorAll: () => [] }, log = [];
    const mk = (more) => NexaObjects.attach({ layers: [layer], el: () => null, rect: () => ({ x: 0, y: 0, w: 1, h: 1 }), scale: () => 1, hit: () => null, preview() {}, commit() {}, toast: (m) => log.push("toast:" + m),
      kind: "slide", copy: () => [], paste: (data, n) => { log.push(["paste", data.map((x) => x.id + ":" + (x.src || "")), n]); return ["p" + n]; }, pasteForeign: (list) => { log.push(["foreign", list.length]); return ["f"]; }, api: {}, ...(more || {}) });
    const port = [{ kind: "image", x: 0, y: 0, w: 10, h: 10, src: "assets/a.png", url: "http://h:1/w/other/assets/a.png" }];
    C.put({ id: "f5a", kind: "slide", ws: "/w/other", data: [src[0], src[3]], portable: port, plain: "", t: Date.now() });
    const o1 = mk({ assets: slideAssets }); const got1 = o1.paste();
    return new Promise((ok) => setTimeout(ok, 30)).then(() => {
      t("F5 pasteRec - 다른 작업 공간의 같은 종류 = 원본 그대로(o.paste) · 그림은 옮긴 경로 · 알림(시트 연결)", got1.length === 0 && JSON.stringify(log[0]) === JSON.stringify(["paste", ["e1:assets/images/up-a.png", "c:"], 1]) && log.includes("toast:시트 연결 1개는 끊고 값만 붙였습니다"), log);
      log.length = 0; mk({}).paste();  // 화면이 assets 를 주지 않으면 전처럼 공용 모형
      return new Promise((ok) => setTimeout(ok, 30));
    }).then(() => {
      t("F5 pasteRec - o.assets 가 없는 화면은 전처럼 공용 모형(pasteForeign)", log.some((x) => x[0] === "foreign") && !log.some((x) => x[0] === "paste"), log);
      log.length = 0; C.put({ id: "f5b", kind: "slide", ws: "/w/other", portable: port, plain: "", t: Date.now() }); mk({ assets: slideAssets }).paste();
      return new Promise((ok) => setTimeout(ok, 30));
    }).then(() => {
      t("F5 pasteRec - 원본(data)이 없으면(용량 초과 등) 공용 모형으로 폴백", log.some((x) => x[0] === "foreign") && !log.some((x) => x[0] === "paste"), log);
      log.length = 0; C.put({ id: "f5c", kind: "slide", ws: "/w/other", data: [{ id: "x1", type: "image", src: "assets/gone.png" }, { id: "x2", type: "rect" }], portable: port, plain: "", t: Date.now() }); mk({ assets: slideAssets }).paste();
      return new Promise((ok) => setTimeout(ok, 30));
    }).then(() => {
      t("F5 pasteRec - 못 가져온 그림은 빼고 붙이고 '그림 n개는 가져오지 못했습니다'", JSON.stringify(log[0]) === JSON.stringify(["paste", ["x2:"], 1]) && log.includes("toast:그림 1개는 가져오지 못했습니다"), log);
      // 칸 일부 복사(part) - 다른 작업 공간이어도 그림 · 연결이 없으면 고른 칸에 받는다 · 그림이 있으면 받지 않는다
      log.length = 0; C.put({ id: "f5d", kind: "slide", ws: "/w/other", part: "cells", data: [{ id: "tb", type: "table-obj" }], portable: port, plain: "", t: Date.now() });
      mk({ assets: slideAssets, pastePart: (d) => { log.push(["part", d[0].id]); return true; } }).paste();
      C.put({ id: "f5e", kind: "slide", ws: "/w/other", part: "cells", data: [{ id: "im", type: "image", src: "assets/a.png" }], portable: port, plain: "", t: Date.now() });
      mk({ assets: slideAssets, pastePart: (d) => { log.push(["part", d[0].id]); return true; } }).paste();
      return new Promise((ok) => setTimeout(ok, 30));
    }).then(() => {
      t("F5 칸 일부 - 다른 작업 공간이어도 그림 · 연결이 없으면 고른 칸에(pastePart) · 그림이 있으면 원본 붙이기로", JSON.stringify(log.filter((x) => x[0] === "part")) === JSON.stringify([["part", "tb"]]) && log.some((x) => x[0] === "paste"), log);
      global.location = keepLoc; global.fetch = keepFetch; global.File = keepFile; delete global.NexaImage;
    });
  });
}
C.localize(list, { ws: "/w/ws1-abc" }, null).then((r) => { t("같은 작업 공간 = 그림 그대로", r.list === list && r.lost === 0); return faceSpecial(); }).then(f5f6).then(gaps5).then(part2);

function part2() {
  // 가짜 문서로 공용 배선(nexa-objects.js attach)의 복사 → 붙여넣기 흐름을 돌려 본다: 같은 화면 · 다른 화면(슬라이드 → 페이지) · Ctrl+Shift+V · 옛 표식 · 입력칸
  global.location = { pathname: "/studio/index.html" };
  function fakeDoc() {
    const H = {};
    const doc = { addEventListener: (t, f) => { (H[t] = H[t] || []).push(f); }, removeEventListener: () => {}, activeElement: null, defaultView: { navigator: {}, addEventListener() {}, removeEventListener() {} } };
    const layer = { ownerDocument: doc, addEventListener() {}, removeEventListener() {}, querySelectorAll: () => [] };
    const fire = (t, e) => { for (const f of H[t] || []) f(e); return e; };
    return { doc, layer, fire };
  }
  const ev = (type, data, target) => {
    const m = { ...(data || {}) };
    return { type, target: target || { closest: () => null }, clipboardData: { getData: (k) => m[k] || "", setData: (k, v) => { m[k] = v; } }, _m: m, prevented: false, stopped: false, immediate: false, preventDefault() { this.prevented = true; this.defaultPrevented = true; }, stopPropagation() { this.stopped = true; }, stopImmediatePropagation() { this.immediate = true; } };
  };
  require(require("path").join(__dirname, "..", "nexa-objects.js"));

  // 화면 A = 슬라이드
  const A = fakeDoc(), logA = [];
  const a = NexaObjects.attach({ layers: [A.layer], el: () => null, rect: () => ({ x: 0, y: 0, w: 1, h: 1 }), scale: () => 1, hit: () => null, preview() {}, commit() {}, toast: (m) => logA.push("toast:" + m),
    kind: "slide", copy: (ids) => ids.map((id) => ({ id, type: "text", text: "글 " + id })), paste: (data, n) => { logA.push(["paste", data.map((x) => x.id), n]); return data.map((x) => x.id + "-" + n); },
    portable: (ids) => ids.map((id, i) => ({ kind: "text", x: 0, y: i * 50, w: 100, h: 40, text: "글 " + id })), text: (ids) => ids.map((id) => "글 " + id).join("\n"),
    pasteForeign: (list, n) => { logA.push(["foreign", list.length, n]); return ["f" + n]; }, pasteText: (txt) => { logA.push(["text", txt]); return ["t1"]; }, remove: (ids) => logA.push(["remove", ids]) });
  a.select(["e01", "e02"]);
  const c1 = A.fire("copy", ev("copy"));
  const html1 = c1._m["text/html"] || "", plain1 = c1._m["text/plain"];
  t("복사 - text/plain = 실제 글(표식 글 아님)", plain1 === "글 e01\n글 e02", plain1);
  t("복사 - text/html 에 표식 + 내용", /^<div data-nexa-clip="[a-z0-9]{6,12}">/.test(html1) && html1.includes("글 e01"), html1);
  t("복사 - 이벤트를 삼킴(화면의 셀 · 표 복사로 안 감)", c1.prevented && c1.stopped);
  const rec = NexaClip.get();
  t("보관 - 종류 · 원본 사본 · 공용 모형 · 글", rec && rec.kind === "slide" && rec.data.length === 2 && rec.portable.length === 2 && rec.plain === plain1, rec);
  const p1 = A.fire("paste", ev("paste", c1._m)); const p2 = A.fire("paste", ev("paste", c1._m));
  t("같은 화면 붙여넣기 - 원본 사본으로 · 횟수 1, 2", JSON.stringify(logA.filter((x) => x[0] === "paste")) === JSON.stringify([["paste", ["e01", "e02"], 1], ["paste", ["e01", "e02"], 2]]) && p1.prevented && p2.prevented, logA);
  t("붙여넣기를 받으면 같은 단계의 다른 듣개도 막음(두 번 붙지 않게)", p1.immediate === true);
  t("붙인 것이 고른 것", JSON.stringify(a.selection()) === JSON.stringify(["e01-2", "e02-2"]), a.selection());
  // 화면 B = 페이지(다른 문서 - 모듈 변수 CLIP 은 같은 프로세스라 남아 있으므로 종류가 다른 것으로 가른다)
  const B = fakeDoc(), logB = [];
  const b = NexaObjects.attach({ layers: [B.layer], el: () => null, rect: () => ({ x: 0, y: 0, w: 1, h: 1 }), scale: () => 1, hit: () => null, preview() {}, commit() {}, toast: (m) => logB.push("toast:" + m),
    kind: "page", copy: () => [], paste: (data, n) => { logB.push(["paste", n]); return []; }, pasteForeign: (list, n) => { logB.push(["foreign", list.map((x) => x.text), n]); return ["o" + n]; } });
  const p3 = B.fire("paste", ev("paste", c1._m));
  t("다른 화면(슬라이드 → 페이지) - 공용 모형으로 pasteForeign", JSON.stringify(logB) === JSON.stringify([["foreign", ["글 e01", "글 e02"], 3]]) || JSON.stringify(logB) === JSON.stringify([["foreign", ["글 e01", "글 e02"], 1]]), logB);
  t("  삼킴 + 붙인 개체 고름", p3.prevented && b.selection().length === 1, b.selection());
  // 글로 붙여넣기(Ctrl+Shift+V)
  B.fire("keydown", { ctrlKey: true, shiftKey: true, key: "V", target: {} });
  const p4 = B.fire("paste", ev("paste", c1._m));
  t("Ctrl+Shift+V - pasteText 가 없는 화면(페이지)은 흘려보냄(본문의 글 붙여넣기)", !p4.prevented && logB.length === 1, logB);
  A.fire("keydown", { ctrlKey: true, shiftKey: true, key: "v", target: {} });
  const p5 = A.fire("paste", ev("paste", c1._m));
  t("Ctrl+Shift+V - pasteText 가 있는 화면(슬라이드)은 글로", p5.prevented && JSON.stringify(logA[logA.length - 1]) === JSON.stringify(["text", "글 e01\n글 e02"]), logA[logA.length - 1]);
  const p6 = A.fire("paste", ev("paste", c1._m));
  t("  그다음 Ctrl+V 는 다시 개체로(Shift 기억이 남지 않음)", logA[logA.length - 1][0] === "paste", logA[logA.length - 1]);
  // 밖에서 복사한 것 · 옛 표식 · 입력칸
  const p7 = A.fire("paste", ev("paste", { "text/plain": "그냥 글", "text/html": "<p>그냥 글</p>" }));
  t("밖에서 복사한 것 - 건드리지 않음", !p7.prevented);
  const p8 = B.fire("paste", ev("paste", { "text/plain": "[nexa 개체 1개 · ab12cd]" }));
  t("옛 표식 글 - 삼키고 알림(본문에 글자로 안 들어감)", p8.prevented && logB.some((x) => typeof x === "string" && x.startsWith("toast:")), logB);
  const inInput = { closest: (s) => (s.includes("input") ? {} : null) };
  const p9 = A.fire("paste", ev("paste", c1._m, inInput)), nPaste = logA.filter((x) => x[0] === "paste").length;
  t("입력칸에서 - 개체로 붙이지 않고 글이 들어가게 둠", !p9.prevented && nPaste === 3, nPaste);
  // 잘라내기 · 메뉴
  a.select(["e09"]); const x1 = A.fire("cut", ev("cut"));
  t("잘라내기 - 지우고 글을 올림", x1._m["text/plain"] === "글 e09" && logA.some((x) => x[0] === "remove"), x1._m);
  t("메뉴 - hasClip · paste()", a.hasClip() && Array.isArray(a.paste()));
  { // PG-178 메뉴가 시스템 클립보드를 직접 읽은 얇은 객체(pasteFrom) - 개체 복사면 Ctrl+V 와 같은 pasteRec · 아니면 null(화면 붙여넣기로)
    const c9 = A.fire("copy", ev("copy")), r9 = NexaClip.get(), nB = logB.length;
    const g1 = b.pasteFrom({ getData: (k) => c9._m[k] || "" });
    t("PG-178 pasteFrom - 표식 있는 HTML = 다른 화면 개체로(pasteForeign)", Array.isArray(g1) && logB.length === nB + 1 && logB[logB.length - 1][0] === "foreign", logB.slice(nB));
    const g2 = b.pasteFrom({ getData: (k) => (k === "text/html" ? "<p>다듬어진 HTML(표식 빠짐)</p>" : k === "text/plain" ? r9.plain : "") });
    t("PG-178 pasteFrom - 표식이 빠진 HTML 이라도 글이 같으면 개체(loose)", Array.isArray(g2) && logB[logB.length - 1][0] === "foreign", logB.slice(nB));
    t("PG-178 pasteFrom - 밖에서 복사한 것 = null", b.pasteFrom({ getData: (k) => (k === "text/plain" ? "그냥 글" : k === "text/html" ? "<p>그냥 글</p>" : "") }) === null);
    t("PG-178 pasteFrom - 빈 것 = null", b.pasteFrom({ getData: () => "" }) === null && b.pasteFrom(null) === null);
  }
  // 개체 안의 일부만 복사(슬라이드 표의 고른 칸 - o.part) · 그 일부를 받는 붙여넣기(o.pastePart)
  {
    const D = fakeDoc(), logD = []; let partOn = true, take = false, blocked = false;
    const d = NexaObjects.attach({ layers: [D.layer], el: () => null, rect: () => ({ x: 0, y: 0, w: 1, h: 1 }), scale: () => 1, hit: () => null, preview() {}, commit() {}, toast: () => {},
      kind: "slide", copy: (ids) => { logD.push(["copy", ids]); return ids.map((id) => ({ id, type: "table" })); }, paste: (data, n) => { logD.push(["paste", data.map((x) => x.id), n]); return ["n" + n]; },
      portable: (ids) => ids.map(() => ({ kind: "table", x: 0, y: 0, w: 10, h: 10, rows: [["전체"]] })), text: () => "전체 글", remove: (ids) => logD.push(["remove", ids]), png: () => { logD.push(["png"]); return null; },
      part: (cut) => (!partOn ? null : blocked ? { blocked: true } : { kind: "cells", data: [{ id: "t1-cells", type: "table-obj" }], portable: [{ kind: "table", x: 0, y: 0, w: 10, h: 10, rows: [["가", "나"]] }], plain: "가\t나", cut: () => logD.push(["partcut", cut]) }),
      pastePart: (data, rec) => { logD.push(["pastePart", data[0].id, rec.part]); return take; } });
    d.select(["t1"]);
    const c = D.fire("copy", ev("copy")), r = NexaClip.get();
    t("일부 복사 - 글 · HTML 은 그 일부만 · 개체 전체 복사(o.copy)는 부르지 않음", c._m["text/plain"] === "가\t나" && /<table/.test(c._m["text/html"]) && !c._m["text/html"].includes("전체") && c.prevented && !logD.some((x) => x[0] === "copy"), [c._m, logD]);
    t("일부 복사 - 보관에 part 표시 · 사본 = 그 일부", r && r.part === "cells" && r.kind === "slide" && r.data[0].id === "t1-cells" && r.plain === "가\t나", r);
    take = true; const p = D.fire("paste", ev("paste", c._m));
    t("일부 붙여넣기 - 화면이 받으면(고른 칸) 새 개체로 붙이지 않음", p.prevented && logD.some((x) => x[0] === "pastePart" && x[1] === "t1-cells" && x[2] === "cells") && !logD.some((x) => x[0] === "paste"), logD);
    take = false; D.fire("paste", ev("paste", c._m));
    t("일부 붙여넣기 - 받을 자리가 없으면 새 개체로(o.paste)", logD.some((x) => x[0] === "paste" && x[1][0] === "t1-cells"), logD);
    logD.length = 0; const x = D.fire("cut", ev("cut"));
    t("일부 잘라내기 - 개체를 지우지 않고 part.cut 만", x._m["text/plain"] === "가\t나" && logD.some((y) => y[0] === "partcut" && y[1] === true) && !logD.some((y) => y[0] === "remove"), logD);
    blocked = true; logD.length = 0; const b = D.fire("cut", ev("cut"));
    t("일부 잘라내기 막힘(잠긴 표) - 아무것도 하지 않음", !b.prevented && !b._m["text/plain"] && !logD.length, [b._m, logD]);
    blocked = false; partOn = false; logD.length = 0; const w = D.fire("copy", ev("copy"));
    t("일부를 고른 중이 아니면 개체 전체 복사 그대로 - part 표시 없음", w._m["text/plain"] === "전체 글" && logD.some((y) => y[0] === "copy") && !NexaClip.get().part, [w._m, NexaClip.get()]);
  }
  { // F9 - Ctrl+Alt+V: 글 편집 중(o.editing)이어도 화면이 pasteCtx 를 주면 창을 띄우고 자리(ctx)를 pasteAs 셋째 인자로 · ctx.off 를 창에 · pasteCtx 가 없으면 전처럼 막힘
    const keep = NexaClip.special, got = []; NexaClip.special = (a) => { got.push(a); return Promise.resolve(null); };
    const mk = (more) => { const F = fakeDoc(), logF = []; NexaObjects.attach({ layers: [F.layer], el: () => null, rect: () => ({ x: 0, y: 0, w: 1, h: 1 }), scale: () => 1, hit: () => null, preview() {}, commit() {}, toast: () => {},
      kind: "page", copy: () => [], paste: () => [], portable: () => [], text: () => "", editing: () => true, pasteAs: (m, d, ctx) => { logF.push([m, ctx]); return []; }, ...more }); return { F, logF }; };
    const key = { ctrlKey: true, altKey: true, key: "v", target: { closest: () => null }, preventDefault() {}, stopPropagation() {} };
    const x = mk({ pasteCtx: () => ({ box: true, off: { table: "까닭" } }) }); x.F.fire("keydown", { ...key });
    t("F9 Ctrl+Alt+V - 글 편집 중 + pasteCtx = 창을 띄움 · off 를 넘김 · pasteAs 에 ctx", got.length === 1 && got[0].off && got[0].off.table === "까닭" && (got[0].pasteAs("text", {}), x.logF[0][1] && x.logF[0][1].box === true), [got.length, x.logF]);
    const y = mk({}); y.F.fire("keydown", { ...key });
    t("F9 Ctrl+Alt+V - pasteCtx 가 없으면 글 편집 중에는 전처럼 막힘", got.length === 1, got.length);
    NexaClip.special = keep;
  }
  { // 0.25.220 - 공용 모형(portable)이 던져도 text/plain 과 이 화면 사본(rec.data)은 실리고 · 콘솔에 오류를 남긴다(조용한 '빈 복사' 아님 - xfPt 회귀)
    const F = fakeDoc(), errs = [], keepErr = console.error; console.error = (...a) => errs.push(String(a[0]));
    const f = NexaObjects.attach({ layers: [F.layer], el: () => null, rect: () => ({ x: 0, y: 0, w: 1, h: 1 }), scale: () => 1, hit: () => null, preview() {}, commit() {}, toast: () => {},
      kind: "slide", copy: (ids) => ids.map((id) => ({ id, type: "line" })), paste: () => [], portable: () => { throw new TypeError("xf"); }, text: () => "선 글" });
    f.select(["l1"]); const w = ev("copy"); F.fire("copy", w); console.error = keepErr;
    const rec = NexaClip.get();
    t("portable 이 던져도 text/plain · rec.data 는 남고 · 콘솔 '[clip] 공용 모형 실패'", w._m["text/plain"] === "선 글" && rec && Array.isArray(rec.data) && rec.data[0].id === "l1" && !rec.portable && errs.some((x) => x.includes("[clip] 공용 모형 실패")), [w._m, rec && rec.data, errs]);
  }
  // 0.26.59 - 새로 생긴 사본은 잠기지 않는다: 잠긴 개체(묶음 자식 · 시트 {id, d})를 복사 · 잘라 붙이면 화면이 받는 자료에 locked 없음(공용 pasteRec 의 unlocked - 세 편집기 같은 길)
  {
    const L = fakeDoc(), got = [];
    const lk = NexaObjects.attach({ layers: [L.layer], el: () => null, rect: () => ({ x: 0, y: 0, w: 1, h: 1 }), scale: () => 1, hit: () => null, preview() {}, commit() {}, toast: () => {}, rules: (id) => ({ locked: id === "k1" }),
      kind: "lk-test", copy: (ids) => ids.map((id) => ({ id, d: { type: "shape", shape: "rect", locked: true }, children: [{ id: "c", locked: true }] })), paste: (data, n) => { got.push(JSON.parse(JSON.stringify(data))); return data.map((x) => x.id + "-" + n); },
      remove: () => {} });
    lk.select(["k1", "k2"]);
    const cc = L.fire("copy", ev("copy")); L.fire("paste", ev("paste", cc._m));
    t("0.26.59 붙여넣기 사본 - 잠긴 개체를 복사해 붙이면 받는 자료에 locked 없음(묶음 자식까지) · 보관 원본은 그대로", got.length === 1 && got[0].length === 2 && !JSON.stringify(got[0]).includes("locked") && JSON.stringify(NexaClip.get().data).includes("locked"), got);
  }
  // 브라우저가 못 올리는 형식을 화면이 더한다(o.native - 슬라이드 표 → PowerPoint 고유 형식): 복사 직후 한 번(copy 이벤트가 끝난 뒤) · 그림을 더한 쓰기가 끝난 뒤 한 번 · 그 사이 다른 것을 복사했으면 부르지 않는다
  const E = fakeDoc(), logE = [];
  const e = NexaObjects.attach({ layers: [E.layer], el: () => null, rect: () => ({ x: 0, y: 0, w: 1, h: 1 }), scale: () => 1, hit: () => null, preview() {}, commit() {}, toast: () => {},
    kind: "slide", copy: (ids) => ids.map((id) => ({ id, type: "table" })), paste: () => [], portable: (ids) => ids.map(() => ({ kind: "table", x: 0, y: 0, w: 10, h: 10, rows: [["표"]] })), text: () => "표 글",
    native: (cl, alive) => logE.push([cl.id, cl.data[0].id, alive()]) });
  e.select(["t1"]); E.fire("copy", ev("copy"));
  t("고유 형식 - copy 이벤트 안에서는 부르지 않음(글 · HTML 이 아직 클립보드에 없다)", logE.length === 0 && C.nativeOn() === true, logE);
  e.select(["t2"]); E.fire("copy", ev("copy")); const id2 = NexaClip.get().id;
  const end = () => { console.log(`RESULT ${fail ? "FAIL" : "PASS"}`); process.exit(fail); };
  setTimeout(() => {
    t("고유 형식 - 이벤트 뒤에 한 번 · 그 사이 다시 복사한 앞의 것은 부르지 않음", logE.length === 1 && logE[0][0] === id2 && logE[0][1] === "t2" && logE[0][2] === true, logE);
    t("고유 형식 끄기 - nexa-clipNative = 0", (localStorage.setItem("nexa-clipNative", "0"), C.nativeOn() === false) && (localStorage.setItem("nexa-clipNative", "1"), C.nativeOn() === true));
    const wrote = []; let after = 0, after2 = 0;
    Object.defineProperty(global, "navigator", { value: { clipboard: { write: (items) => { wrote.push(items); return Promise.resolve(); } } }, configurable: true });
    global.ClipboardItem = function (o) { this.o = o; };
    const ok = C.writeWithPng({ html: "<p>x</p>", plain: "x", make: () => ({ png: 1 }), after: () => { after++; } });
    setTimeout(() => {
      t("그림을 더한 쓰기가 끝난 뒤 after 한 번", ok === true && wrote.length === 1 && after === 1, [ok, wrote.length, after]);
      C.writeWithPng({ html: "", plain: "", make: () => null, after: () => { after2++; } });
      let after3 = 0, mid = -1;  // 쓰기가 그림을 기다리지 않고 바로 끝나도(가짜 클립보드 · 일부 브라우저) after 는 그림이 끝난 뒤
      C.writeWithPng({ html: "", plain: "", make: () => new Promise((ok) => setTimeout(() => ok({ png: 1 }), 30)), after: () => { after3++; } });
      setTimeout(() => { mid = after3; }, 10);
      setTimeout(() => { t("그림을 못 만들어도 after 한 번(앞의 글 · HTML 이 남아 있다)", after2 === 1, after2); t("after 는 그림이 끝난 뒤(그 전에는 부르지 않음)", mid === 0 && after3 === 1, [mid, after3]); end(); }, 80);
    }, 20);
  }, 20);
}
