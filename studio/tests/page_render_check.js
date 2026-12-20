// page-render.js 의 규칙(스타일 풀기 · 목록 머리 기호 · 쪽 상자 · 문단 CSS)이 서버 page_doc.py 와 같은지 - node studio/tests/page_render_check.js
//   page_doc.py 로 같은 입력을 풀게 한 뒤(파이썬을 자식으로 실행) 결과를 비교한다. DOM 은 쓰지 않는다(그리기는 화면 시험이 본다).
const { spawnSync } = require("child_process");
const path = require("path");
require("../nexa-text.js"); require("../page-render.js");
const P = globalThis.NexaPage;
let fails = 0, n = 0;
const J = JSON.stringify;
function eq(name, got, want) { n++; if (J(got) !== J(want)) { fails++; console.log(`FAIL ${name}\n     기대 ${J(want)}\n     실제 ${J(got)}`); } }

const L = (id, kind, level = 0, extra = {}) => ({ id, type: "p", list: { kind, level, ...extra }, runs: [] });
const blocks = [L("a", "number"), L("b", "number"), L("c", "number", 1), L("d", "number", 1), L("e", "number", 2), L("f", "number"), L("g", "number", 1),
  { id: "x", type: "p", runs: [] }, L("h", "number"), L("i", "bullet"), L("j", "bullet", 1), L("k", "check"), L("l", "check", 0, { done: true }), L("m", "number", 0, { restart: true }),
  ...Array.from({ length: 30 }, (_, k) => L("z" + k, "number", k < 28 ? 1 : 2)),
  // 목록 번호 꼴(DOCX 충실도 8) - fmt · pat · start · multi · cont · bullet
  { id: "y0", type: "p", runs: [] }, L("n1", "number", 0, { fmt: "upperRoman", pat: "(%1)", start: 3 }), L("n2", "number", 0, { fmt: "upperRoman", pat: "(%1)" }),
  L("n3", "number", 1, { fmt: "ganada", pat: "%1-%2)" }), L("n4", "number", 1, { fmt: "chosung" }), L("n5", "number", 2, { fmt: "decimalEnclosedCircle", pat: "%3" }),
  { id: "y1", type: "p", runs: [] }, L("n6", "number", 0, { fmt: "upperRoman", pat: "(%1)", cont: true }), L("n7", "number", 0, { restart: true, fmt: "upperLetter", start: 26 }),
  L("n8", "number", 0, { multi: true }), L("n9", "number", 1, { multi: true }), L("n10", "number", 2, { multi: true }), L("n11", "number", 1, { multi: true }),
  L("u1", "bullet", 0, { bullet: "✓" }), L("u2", "bullet", 1, { bullet: "➢" }), L("u3", "bullet", 2), L("n12", "number", 0, { fmt: "lowerRoman", start: 0 })];
// 미주 - 본문 · 표 칸(행·칸 순서) · 머리말·글 상자 안은 세지 않는다
blocks.push({ id: "en1", type: "p", runs: [{ t: "가", en: "첫째" }, { t: "나" }, { t: "다", en: "둘째", fn: "각주" }] },
  { id: "ent", type: "table", cols: [1, 1], rows: [{ id: "r1", cells: [{ id: "c1", blocks: [{ id: "cp1", type: "p", runs: [{ t: "칸", en: "셋째" }] }] }, { id: "c2", blocks: [{ id: "cp2", type: "p", runs: [{ t: "칸2", en: "넷째" }] }] }] }] },
  { id: "endnotes", type: "endnotes" },
  // 자동 목차(DOCX 충실도 12) - 본문 맨 위 단계의 제목 문단(h1~h6 · 글이 있는 것)만 · 표 칸 안 제목 · 빈 제목 · 제목 아닌 스타일은 빼고 · 여러 칸 띄움은 하나로
  { id: "th1", type: "p", style: "h1", runs: [{ t: "1장  " }, { t: "서론", b: true }] }, { id: "th2", type: "p", style: "h2", runs: [{ t: "배경" }] },
  { id: "th0", type: "p", style: "h3", runs: [] }, { id: "th4", type: "p", style: "h4", runs: [{ t: "깊은 제목" }] }, { id: "thq", type: "p", style: "quote", runs: [{ t: "인용" }] },
  { id: "tht", type: "table", cols: [1], rows: [{ id: "tr1", cells: [{ id: "tc1", blocks: [{ id: "tcp", type: "p", style: "h1", runs: [{ t: "칸 제목" }] }] }] }] },
  { id: "toc1", type: "toc", levels: 2 });
const doc = { kind: "page", page: { size: "B5", orient: "landscape", margin: { t: 10, r: 12, b: 14, l: 16 }, header: { blocks: [{ id: "h1", type: "p", runs: [{ t: "머리", en: "머리말 미주" }] }] } },
  objects: [{ id: "o1", type: "shape", anchor: "x", blocks: [{ id: "ob", type: "p", runs: [{ t: "상자", en: "상자 미주" }] }] }],
  styles: { body: { font: "body", size: 10.5, line: 1.6, after: 6 }, h1: { name: "제목 1", based: "body", size: 20, bold: true, before: 12 }, h2: { based: "h1", size: 15 }, loop1: { based: "loop2" }, loop2: { based: "loop1", size: 9 } }, blocks };
// 책갈피 · 상호 참조 · 캡션 번호(Word 충실도 3-1) - 다른 목록 사례를 흔들지 않게 따로 둔 문서(서버에는 doc.fields 로 같이 보낸다)
const O = "\uFFFC";
const fdoc = { kind: "page", blocks: [
  { id: "f1", type: "p", style: "h1", runs: [{ t: "개요  " }, { t: "부분", b: true }] },
  { id: "f2", type: "p", style: "caption", bm: "구조도", runs: [{ t: "그림 " }, { t: O, seq: "그림" }, { t: " 전체 구조" }] },
  { id: "f3", type: "table", cols: [1], rows: [{ id: "fr", cells: [{ id: "fc", blocks: [{ id: "f3p", type: "p", bm: "칸_1", runs: [{ t: "표 " }, { t: O, seq: "표" }, { t: O, seq: "그림" }] }] }] }] },
  { id: "f4", type: "p", runs: [{ t: "보라 " }, { t: O, ref: { to: "구조도" } }, { t: " · " }, { t: O, ref: { to: "f1", show: "page" } }, { t: " · " }, { t: O, ref: { to: "없음" } }, { t: "그림 " }, { t: O, seq: "그림", b: true }] },
  { id: "f5", type: "p", bm: "f1", runs: [{ t: "책갈피가 블록 id 보다 먼저" }] },
], page: { header: { blocks: [{ id: "fh", type: "p", bm: "머리", runs: [{ t: O, seq: "그림" }] }] } } };
doc.fields = fdoc;
doc.listx = [{ id: "s0", type: "p", runs: [] }, L("s1", "number", 0, { start: 3 }), L("s2", "number", 0, { start: 3 }), L("s3", "number", 1, { start: 2 }), L("s4", "number", 1, { start: 2 }), L("s5", "number", 0, { start: 3 })];  // 목록 시작 값 정리 사례(서버 _strip_starts 와 맞춰 본다)

// 서버 규칙으로 같은 것을 계산(자식 파이썬 - 스크립트 파일로 부른다. Windows pyenv 의 python 은 .bat 래퍼라 -c 여러 줄이 깨진다)
const r = spawnSync(process.env.NEXA_PYTHON || "python", [path.join(__dirname, "page_rules_dump.py")], { input: J(doc), encoding: "utf8", shell: process.platform === "win32" && !process.env.NEXA_PYTHON });
let ref = null;
try { ref = JSON.parse(r.stdout); } catch (e) { console.log("FAIL 서버 규칙을 불러오지 못했다: " + (r.stderr || r.error || r.stdout).toString().slice(0, 300)); fails++; }
if (ref) {
  eq("목록 머리 기호 - 서버와 같다", P.markers(blocks), ref.markers);
  eq("목록 번호 꼴 - fmt · pat · start · multi · cont · bullet", ["n1", "n2", "n3", "n4", "n5", "n6", "n7", "n8", "n9", "n10", "n11", "u1", "u2", "u3", "n12"].map((k) => P.markers(blocks)[k]),
    ["(III)", "(IV)", "IV-가)", "ㄴ.", "①", "(V)", "Z.", "27.", "27.1.", "27.1.1.", "27.2.", "✓", "➢", "▪", "xxviii."]);
  eq("쪽 상자 - 서버와 같다", P.pageBox(doc), ref.box);
  eq("미주 순서·번호 - 서버(page_doc.endnotes · roman)와 같다(본문 · 표의 행·칸 · 머리말·글 상자 제외)", P.endnoteList(doc).map((x, k) => [P.roman(k + 1), x.text]), ref.endnotes);
  eq("미주 - 문서에 미주가 넷 이상(서버 비교가 빈 목록끼리가 아님)", P.endnoteList(doc).length, 4);
  eq("목차 항목 - 서버(page_doc.toc_entries)와 같다(수준 6 · 2)", [P.tocEntries(doc, 6), P.tocEntries(doc, 2)], [ref.toc, ref.toc2]);
  eq("목차 항목 - 맨 위 단계 제목만 · 빈 제목 · 인용 · 표 칸 제외", P.tocEntries(doc, 6), [["th1", 1, "1장 서론"], ["th2", 2, "배경"], ["th4", 4, "깊은 제목"]]);
  for (const k of ["body", "h1", "h2", "nope"]) eq(`스타일 풀기 ${k} - 서버와 같다`, P.styleOf(doc, k), ref.styles[k]);
  // 목록 시작 값 저장 규칙(start 는 그 단계 첫 문단에만) - 처음 정리(prev 없음)는 가져오기 _strip_starts 와 같고 · 번호는 그대로
  const SB = [...blocks, ...doc.listx];
  const fixed = P.fixStarts([], SB);
  eq("fixStarts(처음) - 가져오기 _strip_starts 와 같다(옛 꼴 · 여러 단계 포함)", fixed, ref.stripped);
  eq("fixStarts - 번호(markers)는 그대로", P.markers(fixed), P.markers(SB));
  eq("fixStarts - 단계 첫 문단에만 start", ["s1", "s2", "s3", "s4", "s5"].map((k) => fixed.find((b) => b.id === k).list.start ?? null), [3, null, 2, null, null]);
  eq("fixStarts - 바뀐 것 없으면 같은 배열 · 손대지 않은 목록은 옛 꼴 그대로", [P.fixStarts(SB, SB) === SB, P.fixStarts(fixed, fixed) === fixed], [true, true]);
  const del1 = fixed.filter((b) => b.id !== "s1"), after = P.fixStarts(fixed, del1);
  eq("fixStarts - 시작 값 가진 첫 문단을 지우면 다음 문단이 그 값을 받는다(번호 3 부터)", [after.find((b) => b.id === "s2").list.start, P.markers(after).s2], [3, "3."]);
  const ins = [...fixed.slice(0, fixed.findIndex((b) => b.id === "s1") + 1), L("sn", "number", 0, { start: 3 }), ...fixed.slice(fixed.findIndex((b) => b.id === "s1") + 1)];
  const ai = P.fixStarts(fixed, ins);
  eq("fixStarts - 목록 가운데 넣은 문단(나누기 사본)의 start 는 뺀다 · 번호는 이어서", [ai.find((b) => b.id === "sn").list.start ?? null, P.markers(ai).sn, P.markers(ai).s2], [null, "4.", "5."]);
  eq("fixStarts - 손대지 않은 다른 목록은 그대로(같은 객체)", ai.find((b) => b.id === "n1") === fixed.find((b) => b.id === "n1"), true);
  const seqs = P.seqNumbers(fdoc), tos = ["구조도", "칸_1", "f1", "f4", "없음", "머리"];
  eq("캡션 번호 - 서버(page_doc.seq_numbers)와 같다", seqs, ref.seqs);
  eq("캡션 번호 - 이름마다 문서 순서(표 칸 포함 · 머리말 제외)", seqs, { "f2|3": 1, "f3p|2": 1, "f3p|3": 2, "f4|15": 3 });
  eq("책갈피 - 서버와 같다(본문 · 표 칸 · 머리말 제외)", P.bookmarks(fdoc), ref.bms);
  eq("상호 참조 대상 · 글 - 서버(ref_target · block_text)와 같다", tos.map((t) => { const b = P.refTarget(fdoc, t); return b ? [b.id, P.blockText(fdoc, b)] : null; }), ref.refs);
  eq("상호 참조 - 책갈피가 블록 id 보다 먼저 · 캡션 번호는 번호로 · 없는 대상 null", tos.map((t) => { const b = P.refTarget(fdoc, t); return b ? P.blockText(fdoc, b) : null; }),
    ["그림 1 전체 구조", "표 12", "책갈피가 블록 id 보다 먼저", "보라 · · 그림 3", null, null]);
  eq("쪽 번호 참조 대상 · 내보내기 본문(목차 없어도)", [P.pageRefTargets(fdoc), P.tocExportBody(fdoc, { f5: "4", zz: "1" }), P.tocExportBody(fdoc, null)], [["f5"], { tocPages: { f5: "4" } }, { tocPages: {} }]);
  eq("필드 조각 첫 값 - 글 참조 · 쪽 번호(null) · 캡션(null) · 없는 대상", [P.fieldValue(fdoc, { ref: { to: "구조도" } }), P.fieldValue(fdoc, { ref: { to: "f1", show: "page" } }), P.fieldValue(fdoc, { seq: "그림" }), P.fieldValue(fdoc, { ref: { to: "x" } })],
    ["그림 1 전체 구조", null, null, "참조 없음"]);
  eq("레이블 참조(show label) - 첫 캡션 번호까지 · 서버 block_text(label) 와 같은 규칙", [P.fieldValue(fdoc, { ref: { to: "구조도", show: "label" } }), P.blockText(fdoc, P.refTarget(fdoc, "칸_1"), null, true), P.blockText(fdoc, P.refTarget(fdoc, "f1"), null, true)], ["그림 1", "표 1", "책갈피가 블록 id 보다 먼저"]);
  eq("책갈피 이름 규칙 - 서버 BM_RE 와 같다", ["구조도", "_Ref123", "a1", "1a", "a-b", "a b", "x".repeat(40), "x".repeat(41)].map((t) => P.BM_RE.test(t)), ref.bmre);
}
eq("쪽 번호 글 - pageLabel(page_doc.page_label 과 같은 값)", [undefined, "lowerRoman", "upperRoman", "lowerLetter", "upperLetter", "dash"].map((f) => P.pageLabel(4, f)), ["4", "iv", "IV", "d", "D", "- 4 -"]);
eq("번호 꼴 - 1. a. i. 돌려 쓰기", [P.numberLabel(3, 0), P.numberLabel(27, 1), P.numberLabel(4, 2), P.numberLabel(12, 3), P.numberLabel(2, 4)], ["3.", "aa.", "iv.", "12.", "b."]);
// 쪽 테두리(Word 충실도 3-3) - 쪽 가장자리에서 space pt · 본문에서(from text) · 이중선은 1.5pt 이상 · 없으면 null
{
  const pd = (border) => ({ page: { size: "A4", margin: { t: 25, r: 20, b: 25, l: 20 }, border } });
  const a = P.pageBorderCss(pd({ w: 1, c: "#112233", space: 24 })), b = P.pageBorderCss(pd({ w: 0.5, c: "#000000", space: 4, from: "text", dash: "double" }));
  eq("쪽 테두리 CSS - 가장자리 24pt · 실선", [a.top, a.left, a.border], ["8.4672mm", "8.4672mm", "1pt solid #112233"]);
  eq("쪽 테두리 CSS - 본문에서 4pt 바깥 · 이중선", [b.top, b.left, b.border], [(25 - 4 * 0.3528) + "mm", (20 - 4 * 0.3528) + "mm", "1.5pt double #000000"]);
  eq("쪽 테두리 CSS - 없음 · 틀린 색", [P.pageBorderCss(pd(undefined)), P.pageBorderCss(pd({ w: 1, c: "red" }))], [null, null]);
}
// 표 칸(Word 충실도 3-4) - 네 변 칸 여백(pads 가 pad 보다 먼저) · 세로 글
{
  const td = () => ({ style: {} }), a = td(), b = td(), c = td();
  P.cellLook(a, { pads: { t: 1, r: 2, b: 3, l: 4 }, pad: 5 }); P.cellLook(b, { pad: 2 }); P.cellLook(c, { dir: "vert" });
  eq("칸 여백 네 변 · 같은 여백 · 세로 글", [a.style.padding, b.style.padding, c.style.writingMode, b.style.writingMode], ["1mm 2mm 3mm 4mm", "2mm", "vertical-rl", undefined]);
}
// 글자 수 세기(Word 충실도 3-7) - 본문 · 표 칸(선택) · 각주/미주/글 상자(선택) · 머리말 · 목차 제외 · 그림 자리 글자 · 줄바꿈 제외
{
  const cd = { page: { header: { blocks: [{ id: "h", type: "p", runs: [{ t: "머리 말" }] }] } }, objects: [{ id: "o", type: "shape", blocks: [{ id: "ob", type: "p", runs: [{ t: "상자 글" }] }] }], blocks: [
    { id: "a", type: "p", runs: [{ t: "가나 다" }, { t: "\uFFFC", img: { src: "x.png" } }, { t: "라", fn: "각주 글", en: "미주" }] },
    { id: "b", type: "p", runs: [] }, { id: "c", type: "p", runs: [{ t: "둘째 줄\n셋" }] }, { id: "t", type: "toc" },
    { id: "tb", type: "table", cols: [1, 1], rows: [{ id: "r", cells: [{ id: "c1", blocks: [{ id: "cp", type: "p", runs: [{ t: "칸 하나" }] }] }, { id: "c2", blocks: [] }] }] }] };
  eq("글자 수 - 본문만", P.countText(cd), { chars: 10, noSpace: 8, words: 5, paras: 2, cells: 0 });
  eq("글자 수 - 표 칸 포함", P.countText(cd, { cells: true }), { chars: 14, noSpace: 11, words: 7, paras: 3, cells: 2 });
  eq("글자 수 - 각주 · 미주 · 글 상자 포함", P.countText(cd, { notes: true }), { chars: 20, noSpace: 16, words: 10, paras: 5, cells: 0 });
}
eq("스타일 풀기 - 도는 기준은 멈춘다", P.styleOf(doc, "loop1"), { size: 9 });
const ctx = { font: (f) => "F:" + f, color: (c) => "C:" + c };
eq("문단 CSS - 제목(상속·굵게·간격)", P.blockCss(doc, { style: "h2", align: "center" }, ctx), { fontFamily: "F:body", fontSize: "15pt", fontWeight: "700", lineHeight: "1.6", marginTop: "12pt", marginBottom: "6pt", textAlign: "center" });
eq("문단 CSS - 목록 들여쓰기(단계마다)", [P.blockCss(doc, L("q", "bullet", 0)).paddingLeft, P.blockCss(doc, L("q", "bullet", 2)).paddingLeft, P.blockCss(doc, { indent: 10, list: { kind: "number", level: 1 } }).paddingLeft], ["6mm", "18mm", "22mm"]);
eq("문단 CSS - 본문 기본", P.blockCss(doc, {}), { fontFamily: "body", fontSize: "10.5pt", lineHeight: "1.6", marginTop: "0pt", marginBottom: "6pt" });
// 표 격자 - 가로·세로 병합이 있을 때 칸의 시작 열
const C = (id, colspan, rowspan) => ({ id, ...(colspan ? { colspan } : {}), ...(rowspan ? { rowspan } : {}) });
const cols = (t) => P.tableGrid(t).map((row) => row.map((x) => `${x.c.id}@${x.col}`).join(" "));
eq("표 격자 - 병합 없음", cols({ rows: [{ cells: [C("a"), C("b"), C("c")] }, { cells: [C("d"), C("e"), C("f")] }] }), ["a@0 b@1 c@2", "d@0 e@1 f@2"]);
eq("표 격자 - 가로 병합", cols({ rows: [{ cells: [C("a", 2), C("b")] }, { cells: [C("c"), C("d"), C("e")] }] }), ["a@0 b@2", "c@0 d@1 e@2"]);
eq("표 격자 - 세로 병합(맨 앞 열)", cols({ rows: [{ cells: [C("a", 0, 2), C("b"), C("c")] }, { cells: [C("d"), C("e")] }, { cells: [C("f"), C("g"), C("h")] }] }), ["a@0 b@1 c@2", "d@1 e@2", "f@0 g@1 h@2"]);
eq("표 격자 - 세로 병합(가운데 열 · 3행)", cols({ rows: [{ cells: [C("a"), C("b", 0, 3), C("c")] }, { cells: [C("d"), C("e")] }, { cells: [C("f"), C("g")] }, { cells: [C("h"), C("i"), C("j")] }] }), ["a@0 b@1 c@2", "d@0 e@2", "f@0 g@2", "h@0 i@1 j@2"]);
eq("표 격자 - 가로·세로 함께(2×2 칸)", cols({ rows: [{ cells: [C("a", 2, 2), C("b")] }, { cells: [C("c")] }, { cells: [C("d"), C("e"), C("f")] }] }), ["a@0 b@2", "c@2", "d@0 e@1 f@2"]);
// 표·행·칸 모양(5c4f9b2) - 편집 화면과 인쇄가 같은 함수(tableLook · rowLook · cellLook)가 style 에 넣는 값
const el = () => ({ style: {}, dataset: {} });  // dataset - tableLook 이 data-ind(들여쓰기)를 적는다(bundle56)
const look = (f, ...a) => { const e = el(); f(e, ...a); return e.style; };
eq("tableLook - 너비 60 · 가운데 → width 60% · 좌우 margin auto", look(P.tableLook, { width: 60, align: "center" }), { width: "60%", marginLeft: "auto", marginRight: "auto" });
eq("tableLook - 너비 45 · 오른쪽 → width 45% · marginLeft auto", look(P.tableLook, { width: 45, align: "right" }), { width: "45%", marginLeft: "auto" });
eq("tableLook - 너비 60 · 왼쪽(기본) → width 만", look(P.tableLook, { width: 60 }), { width: "60%" });
eq("tableLook - 너비 100 · 없음 · 범위 밖(5) → 아무것도 안 넣음", [look(P.tableLook, { width: 100, align: "center" }), look(P.tableLook, {}), look(P.tableLook, { width: 5 })], [{}, {}, {}]);
eq("rowLook - h 12 → height 12mm · h 없음·0 → 없음", [look(P.rowLook, { h: 12 }), look(P.rowLook, {}), look(P.rowLook, { h: 0 })], [{ height: "12mm" }, {}, {}]);
eq("cellLook - 채움(ctx.color) · valign middle/bottom · top 은 기본이라 안 넣음", [look(P.cellLook, { fill: "accent", valign: "middle" }, ctx), look(P.cellLook, { valign: "bottom" }), look(P.cellLook, { valign: "top" }), look(P.cellLook, { fill: "#eee" })],
  [{ backgroundColor: "C:accent", verticalAlign: "middle" }, { verticalAlign: "bottom" }, {}, { backgroundColor: "#eee" }]);
// 칸별 테두리(PG-123) - none = hidden · thick = 1.5pt solid #333 · 적지 않은 변은 넣지 않음
eq("cellLook - border top none · bottom thick · 적지 않은 변 없음", look(P.cellLook, { border: { top: "none", bottom: "thick" } }),
  { borderTopStyle: "hidden", borderBottomStyle: "solid", borderBottomWidth: "1.5pt", borderBottomColor: "#333" });
eq("cellLook - 네 변 · 채움 · 세로 맞춤과 함께", look(P.cellLook, { fill: "#eee", valign: "bottom", border: { top: "thick", right: "none", bottom: "none", left: "thick" } }),
  { backgroundColor: "#eee", verticalAlign: "bottom", borderTopStyle: "solid", borderTopWidth: "1.5pt", borderTopColor: "#333", borderRightStyle: "hidden", borderBottomStyle: "hidden", borderLeftStyle: "solid", borderLeftWidth: "1.5pt", borderLeftColor: "#333" });
eq("cellLook - 모르는 값(thin)은 넣지 않음 · 빈 border 도 없음", [look(P.cellLook, { border: { top: "thin" } }), look(P.cellLook, { border: {} })], [{}, {}]);
// 칸마다 여백(bundle57 · 57e396d) - pad mm → padding(표의 --tb-pad 를 덮어씀) · 0 도 넣음 · 음수 · 글 · 없음은 안 넣음
eq("cellLook - pad 4 → padding 4mm · 0 → 0mm · 2.5 + 세로 가운데 / -1 · '3' · 없음 → 안 넣음",
  [look(P.cellLook, { pad: 4 }), look(P.cellLook, { pad: 0 }), look(P.cellLook, { pad: 2.5, valign: "middle" }), look(P.cellLook, { pad: -1 }), look(P.cellLook, { pad: "3" }), look(P.cellLook, {})],
  [{ padding: "4mm" }, { padding: "0mm" }, { verticalAlign: "middle", padding: "2.5mm" }, {}, {}, {}]);
// 그림 배치 '위아래'(d1dc664) - 매인 문단 위에 둘 자리(mm) = max(y + h) + 1.5 · 그림 · 문단 기준 · wrap topbottom 일 때만
const RD = { objects: [{ id: "g1", type: "image", src: "a.png", anchor: "p1", rel: "para", wrap: "topbottom", y: 5, h: 20 }, { id: "g2", type: "image", src: "a.png", anchor: "p1", rel: "para", wrap: "topbottom", y: 0, h: 30 },
  { id: "g3", type: "image", src: "a.png", anchor: "p2", rel: "page", wrap: "topbottom", y: 0, h: 30 }, { id: "g4", type: "image", src: "a.png", anchor: "p3", rel: "para", y: 0, h: 30 },
  { id: "s1", type: "shape", shape: "rect", anchor: "p4", rel: "para", wrap: "topbottom", y: 0, h: 30 }, { id: "g5", type: "image", src: "a.png", anchor: "p5", rel: "para", wrap: "topbottom", y: -8, h: 10 }] };
eq("reserveOf - 그림 둘이면 큰 쪽(30 + 1.5) · 쪽 기준 · wrap 없음 · 도형은 0 · 위로 나간 y 는 0 으로", ["p1", "p2", "p3", "p4", "p5", "none"].map((id) => P.reserveOf(RD, id)), [31.5, 0, 0, 0, 11.5, 0]);
const fakeEl = () => { const props = {}; return { dataset: {}, style: { setProperty: (k, v) => { props[k] = v; }, getPropertyValue: (k) => props[k] || "", removeProperty: (k) => { delete props[k]; } }, props }; };
{ const e = fakeEl(); const a = P.applyReserve(e, 31.5), b = P.applyReserve(e, 31.5), v = e.props["--pg-res"], r = e.dataset.res; const c = P.applyReserve(e, 0);
  eq("applyReserve - 자리를 적음(--pg-res · data-res) · 같은 값이면 안 고침(false) · 0 이면 지움", [a, b, v, r, c, e.props["--pg-res"] === undefined, e.dataset.res === undefined], [true, false, "31.5mm", "1", true, true, true]); }
// 옆으로 흐름(2cf1c00) - floatOf: 그림 · 문단 기준 · wrap square 만 · 너비 = w + 1.5×2 · 높이 = h + 1.5 · 쪽(side) 기본 left · 위로 나간 y 는 0
const FD = { objects: [{ id: "g1", type: "image", src: "a.png", anchor: "p1", rel: "para", wrap: "square", y: 4, w: 30, h: 20 }, { id: "g2", type: "image", src: "a.png", anchor: "p2", rel: "para", wrap: "square", side: "right", y: -5, w: 10, h: 10 },
  { id: "g3", type: "image", src: "a.png", anchor: "p3", rel: "page", wrap: "square", w: 30, h: 20 }, { id: "s1", type: "shape", shape: "rect", anchor: "p4", rel: "para", wrap: "square", w: 30, h: 20 }, { id: "g5", type: "image", src: "a.png", anchor: "p5", rel: "para", wrap: "topbottom", w: 30, h: 20 }] };
eq("floatOf - 왼쪽(기본) 33×21.5 y4 · 오른쪽 13×11.5 y0 · 쪽 기준·도형·위아래·없는 문단은 null", ["p1", "p2", "p3", "p4", "p5", "none"].map((id) => P.floatOf(FD, id)),
  [{ side: "left", w: 33, h: 21.5, y: 4 }, { side: "right", w: 13, h: 11.5, y: 0 }, null, null, null, null]);
{ const e = fakeEl(); const f = P.floatOf(FD, "p1"); const a = P.applyFloat(e, f), b = P.applyFloat(e, f), st = [e.dataset.fl, e.props["--pg-fw"], e.props["--pg-fh"], e.props["--pg-fy"]];
  const c = P.applyFloat(e, P.floatOf(FD, "p2")), side2 = e.dataset.fl, d = P.applyFloat(e, null), e2 = P.applyFloat(e, null);
  eq("applyFloat - data-fl · --pg-fw/fh/fy 를 적음 · 같은 값이면 false · 쪽이 바뀌면 다시 · null 이면 지움 · 다시 null 이면 false", [a, b, st, c, side2, d, e.dataset.fl === undefined, e.props["--pg-fw"] === undefined, e2],
    [true, false, ["left", "33mm", "21.5mm", "4mm"], true, "right", true, true, true, false]); }
eq("CSS - 옆으로 흐름은 문단의 ::before 를 float(left · right) · 목록 문단은 글머리를 ::after 로 옮겨 그린다", [/\.pg-p\[data-fl\]::before \{ content: ""; position: static/.test(P.CSS), /data-fl="left"\]::before \{ float: left/.test(P.CSS), /data-fl="right"\]::before \{ float: right/.test(P.CSS), /\.pg-li\[data-fl\]::after \{ content: attr\(data-marker\); position: absolute; left: var\(--pg-lx/.test(P.CSS)], [true, true, true, true]);
{ const mk = (tag) => ({ tag, style: {}, dataset: {}, children: [], appendChild(x) { this.children.push(x); } });
  const e = P.objectEl({}, { id: "g1", type: "image", src: "assets/a.png", alt: "설명", w: 40, h: 20 }, { document: { createElement: mk }, asset: (s) => "/w/" + s });
  const img = e.children[0] || {};
  eq("objectEl - 그림 개체: class 'pg-obj image' · 크기 mm · img(src = ctx.asset · alt · 끌기 막음) 하나 · SVG 없음", [e.className, e.style.width, e.style.height, e.dataset.id, e.children.length, img.tag, img.src, img.alt, img.draggable, e.innerHTML],
    ["pg-obj image", "40mm", "20mm", "g1", 1, "img", "/w/assets/a.png", "설명", false, undefined]); }
// 글자처럼 놓인 그림 - 편집·인쇄 공용 CSS(줄 안 inline-block · 기준선 · 자리 글자 숨김 · 고른 표시) · renderInto 가 ctx.asset 으로 그림 주소를 푼다
eq("CSS - .nt-img(inline-block · 기준선) · 자리 글자 숨김(폭 0 · 글자 0) · .sel 외곽선", [/\.nt-img \{[^}]*display: inline-block[^}]*vertical-align: baseline/.test(P.CSS), /\.nt-img-ch \{[^}]*width: 0[^}]*font-size: 0/.test(P.CSS), /\.nt-img\.sel \{[^}]*outline/.test(P.CSS)], [true, true, true]);
{ const d = {}, mk = (tag) => { const props = {}; return { tag, ownerDocument: d, dataset: {}, children: [], classList: { add() {} }, appendChild(x) { this.children.push(x); }, append(...x) { this.children.push(...x); }, replaceChildren() { this.children = []; },
    style: { setProperty: (k, v) => { props[k] = v; }, getPropertyValue: (k) => props[k] || "", removeProperty: (k) => { delete props[k]; } } }; };
  d.createElement = mk; const host = mk("div");
  P.renderInto(host, { styles: {} }, [{ id: "p1", type: "p", runs: [{ t: "가" }, { t: globalThis.NexaText.OBJ, img: { src: "assets/a.png", w: 12 } }] }], { document: d, asset: (s) => "/w/" + s });
  const p = host.children[0] || { children: [] }, sp = p.children[1] || { children: [] };
  eq("renderInto - 문단 안 그림 조각(.nt-img > img · 주소 = ctx.asset)", [p.children.length, sp.className, (sp.children[0] || {}).src], [2, "nt-img", "/w/assets/a.png"]); }
// 미주 묶음 - blockEl 이 div.pg-endnotes(제목 "미주" + 항목 "번호. 글") · 다시 채우기(fillEndnotes)가 바뀐 글·번호를 따른다 · 번호 i ii … · CSS(표시 · 각주와 같이)
{ const d = {}, mk = (tag) => ({ tag, ownerDocument: d, dataset: {}, children: [], style: {}, textContent: "", classList: { add() {} }, appendChild(x) { this.children.push(x); }, append(...x) { this.children.push(...x); }, replaceChildren(...x) { this.children = x; } });
  d.createElement = mk;
  const rows = (el) => el.children[0].children;  // 표(table > tbody > tr) - 첫 행 = 머리글(구분선 + 제목) · 그 뒤 행 = 미주 하나(번호 칸 · 글 칸)
  const txt = (el) => rows(el).map((r) => (/pg-en-head/.test(r.className) ? r.children[0].children[1].textContent : r.children.map((x) => x.textContent).join(" ")));
  const e = P.blockEl(doc, { id: "endnotes", type: "endnotes" }, { document: d });
  eq("미주 묶음 - table.pg-endnotes(행 = 미주 하나 - 쪽 나눔이 행 단위로 나눈다) · 머리글 행(.head) + 항목(번호. 글) · data-k · 개수", [e.tag, e.className, e.dataset.id, txt(e), rows(e)[2].dataset.k, e.dataset.count, rows(e)[0].className.split(" ").includes("head"), rows(e)[1].tag], ["table", "pg-endnotes", "endnotes", ["미주", "i. 첫째", "ii. 둘째", "iii. 셋째", "iv. 넷째"], "1", "4", true, "tr"]);
  const d2 = { ...doc, blocks: [{ id: "q", type: "p", runs: [{ t: "가", en: "바뀐 글" }] }] };
  P.fillEndnotes(e, d2, { document: d });
  eq("미주 묶음 - 다시 채우면 지금 문서의 미주로", [txt(e), e.dataset.count], [["미주", "i. 바뀐 글"], "1"]);
  eq("미주 번호 글", [1, 2, 3, 4, 5, 9, 10, 19, 40].map(P.roman), ["i", "ii", "iii", "iv", "v", "ix", "x", "xix", "xl"]); }
eq("CSS - 미주 표시(data-enn) · 각주와 같이(1,i) · 묶음(구분선·제목·항목)", [/\[data-en\]::after \{ content: attr\(data-enn\); \}/.test(P.CSS), /\[data-fn\]\[data-en\]::after \{ content: attr\(data-fnn\) "," attr\(data-enn\)/.test(P.CSS), /\.pg-en-rule \{ width: 33%/.test(P.CSS), /\.pg-en-title/.test(P.CSS), /\.pg-en-item/.test(P.CSS)], [true, true, true, true, true]);
// 개체 도형 그림(e7081d5) - 모서리 rx · 회전(그림 · 글 각각 · 상자는 안 돌림) · 그림자 · 선 굵기
{ const rx = (o) => (/<rect [^>]*rx="([^"]+)"/.exec(P.objectSvg(o, {})) || [])[1];
  eq("objectSvg - 모서리: radius 5 → rx 5 · radius 가 짧은 변의 반을 넘으면 반(10) · round 기본 = 짧은 변/6 · rect 기본 0 · radius 0", [rx({ shape: "rect", w: 40, h: 20, radius: 5 }), rx({ shape: "rect", w: 40, h: 20, radius: 50 }), rx({ shape: "round", w: 40, h: 18 }), rx({ shape: "rect", w: 40, h: 20 }), rx({ shape: "round", w: 40, h: 20, radius: 0 })],
    ["5", "10", "3", "0", "0"]);
  eq("objectSvg - 선 굵기 2.5pt → stroke-width 0.88(mm) · 선 없음 → stroke none", [(/stroke-width="([^"]+)"/.exec(P.objectSvg({ shape: "rect", w: 40, h: 20, line: { w: 2.5 } }, {})) || [])[1], (/stroke="([^"]+)"/.exec(P.objectSvg({ shape: "rect", w: 40, h: 20, line: null }, {})) || [])[1]], ["0.88", "none"]);
  const mk = (tag) => ({ tag, style: {}, dataset: {}, children: [], appendChild(x) { this.children.push(x); }, set innerHTML(v) { this._h = v; this.firstElementChild = /^<svg/.test(v) ? { style: {} } : null; }, get innerHTML() { return this._h; } });
  const D = { document: { createElement: mk }, noText: true };
  const a = P.objectEl({}, { id: "o1", type: "shape", shape: "rect", w: 40, h: 20, rot: 30, shadow: true, blocks: [{ id: "t", type: "p", runs: [] }] }, D);
  const txt = a.children.find((c) => c.className === "pg-obj-text") || { style: {} };
  eq("objectEl - 회전 30 · 그림자: 개체 상자(.pg-obj)가 rotate(30deg) · 가운데 기준(선택 테두리 · 손잡이 · 그림 · 글이 같이 돈다 - eccfa72) · 그림 · 글에는 transform 없음 · data-rot · 그림에 drop-shadow",
    [a.style.transform, a.style.transformOrigin, a.firstElementChild.style.transform, txt.style.transform, a.dataset.rot, a.firstElementChild.style.filter],
    ["rotate(30deg)", "50% 50%", undefined, undefined, "30", "drop-shadow(2px 3px 3px rgba(0,0,0,.3))"]);
  const b = P.objectEl({}, { id: "o2", type: "shape", shape: "rect", w: 40, h: 20, rot: 360 }, D), c = P.objectEl({}, { id: "o3", type: "shape", shape: "line", w: 40, h: 0, rot: 30, shadow: true }, D);
  eq("objectEl - rot 360(한 바퀴) · 선 도형은 회전·그림자 없음", [b.style.transform, b.dataset.rot, c.style.transform, c.firstElementChild.style.filter], [undefined, undefined, undefined, undefined]); }
// 그림 개체 회전 · 그림자(f93b9bc) - 상자째 rotate · img 에 drop-shadow
{ const mk = (tag) => ({ tag, style: {}, dataset: {}, children: [], appendChild(x) { this.children.push(x); } });
  const e = P.objectEl({}, { id: "g1", type: "image", src: "a.png", w: 40, h: 20, rot: 30, shadow: true }, { document: { createElement: mk } }), img = e.children[0] || { style: {} };
  const f = P.objectEl({}, { id: "g2", type: "image", src: "a.png", w: 40, h: 20 }, { document: { createElement: mk } }), img2 = f.children[0] || { style: {} };
  eq("objectEl - 그림 개체 회전 30 · 그림자: 상자 rotate(30deg) · 가운데 기준 · data-rot · img 에 drop-shadow / 없으면 둘 다 없음 (f93b9bc)", [e.style.transform, e.style.transformOrigin, e.dataset.rot, img.style.filter, f.style.transform, img2.style.filter],
    ["rotate(30deg)", "50% 50%", "30", "drop-shadow(2px 3px 3px rgba(0,0,0,.3))", undefined, undefined]); }
// 개체 투명도(ee68a60) - 도형 채움·선 #RRGGBBAA 는 그대로 svg 에 · 그림 opacity → img opacity
{ const mk = (tag) => ({ tag, style: {}, dataset: {}, children: [], appendChild(x) { this.children.push(x); } });
  const sv = P.objectSvg({ shape: "rect", w: 40, h: 20, fill: "#eeeeee80", line: { c: "#0000ff40" } }, {});
  const g = (o) => (P.objectEl({}, { id: "g", type: "image", src: "a.png", w: 40, h: 20, ...o }, { document: { createElement: mk } }).children[0] || { style: {} }).style.opacity;
  eq("objectSvg 8자리 채움·선 그대로 · objectEl 그림 opacity 0.4 → img opacity '0.4' · 1·없음·범위 밖은 없음 (ee68a60)", [(/fill="([^"]+)"/.exec(sv) || [])[1], (/stroke="([^"]+)"/.exec(sv) || [])[1], g({ opacity: 0.4 }), g({ opacity: 0 }), g({ opacity: 1 }), g({}), g({ opacity: 1.5 })],
    ["#eeeeee80", "#0000ff40", "0.4", "0", undefined, undefined, undefined]); }
// 표 5차(bundle45 · ba54b84) - tableLook 의 CSS 변수 · bandOf(머리글 뺀 짝수 번째) · cellLook 변 개체({w,c,dash}) · none → hidden · thick
{ const mk = () => { const st = { setProperty(k, v) { this[k] = v; } }; return { style: st, dataset: {} }; };
  const t = mk(); P.tableLook(t, { line: { c: "#1F4E79", w: 1.5 }, pad: 2, headFill: "#ddeeff" });
  const t0 = mk(); P.tableLook(t0, { line: { c: "red", w: 0 }, pad: -1, headFill: "#ddd" });
  eq("tableLook - --tb-w 1.5pt · --tb-c · --tb-pad 2mm · --tb-head / 잘못된 값(굵기 0 · 색 이름 · 음수 여백 · 3자리)은 변수 없음",
    [t.style["--tb-w"], t.style["--tb-c"], t.style["--tb-pad"], t.style["--tb-head"], t0.style["--tb-w"], t0.style["--tb-c"], t0.style["--tb-pad"], t0.style["--tb-head"]],
    ["1.5pt", "#1F4E79", "2mm", "#ddeeff", undefined, undefined, undefined, undefined]);
  const rows = [{ id: "h", head: true }, { id: "a" }, { id: "b" }, { id: "c" }, { id: "d" }];
  eq("bandOf - band true: 머리글 뺀 둘째·넷째 행만 · band 없으면 모두 false", [rows.map((r) => P.bandOf({ band: true, rows }, r)), rows.map((r) => P.bandOf({ rows }, r))],
    [[false, false, true, false, true], [false, false, false, false, false]]);
  const td = { style: {} };
  P.cellLook(td, { border: { top: { w: 2, c: "#ff0000", dash: "dash" }, left: "thick", bottom: "none", right: { dash: "double" } } }, null);
  const td2 = { style: {} }; P.cellLook(td2, { border: { top: { dash: "dot", c: "blue" }, right: {} } }, null);
  eq("cellLook - 변 {w2 빨강 dash} → dashed 2pt #ff0000 · thick → solid 1.5pt #333 · none → hidden · {double} → double 2.25pt #333 · {dot 색 이름} → dotted 0.5pt #333 · {} → solid 0.5pt",
    [td.style.borderTopStyle, td.style.borderTopWidth, td.style.borderTopColor, td.style.borderLeftStyle, td.style.borderLeftWidth, td.style.borderLeftColor, td.style.borderBottomStyle, td.style.borderRightStyle, td.style.borderRightWidth, td.style.borderRightColor,
      td2.style.borderTopStyle, td2.style.borderTopWidth, td2.style.borderTopColor, td2.style.borderRightStyle, td2.style.borderRightWidth],
    ["dashed", "2pt", "#ff0000", "solid", "1.5pt", "#333", "hidden", "double", "2.25pt", "#333", "dotted", "0.5pt", "#333", "solid", "0.5pt"]); }
// 표 들여쓰기(bundle56 · b48ec57) - tableLook: 왼쪽 정렬 indent → marginLeft · 본문 너비 표는 calc(100% - indent) · 가운데 · 오른쪽이면 무시
{ const mk = () => ({ style: { setProperty() {} }, dataset: {} });
  const a = mk(); P.tableLook(a, { indent: 20 });
  const c = mk(); P.tableLook(c, { indent: 20, width: 60, align: "center" });
  const r = mk(); P.tableLook(r, { indent: 20, align: "right" });
  const n = mk(); P.tableLook(n, {});
  eq("tableLook indent - 20 → marginLeft 20mm · width calc(100% - 20mm) / 가운데 · 오른쪽 정렬이면 marginLeft 없음(들여쓰기 무시) / 없으면 둘 다 없음",
    [a.style.marginLeft, a.style.width, c.style.marginLeft === "auto", r.style.marginLeft === "auto", n.style.marginLeft, n.style.width],
    ["20mm", "calc(100% - 20mm)", true, false, undefined, undefined]); }
// 목차 그리기(가짜 DOM) - 제목 행 · 항목 행(수준 들여쓰기 · data-bid) · 쪽 번호 칸(setTocPages - 바뀐 칸만) · 같은 항목이면 다시 그리지 않음
{
  const mk = (tag) => { const e = { tagName: tag.toUpperCase(), children: [], dataset: {}, style: {}, className: "", textContent: "", colSpan: 1,
    append(...x) { this.children.push(...x); }, appendChild(x) { this.children.push(x); }, replaceChildren(...x) { this.children = x; } };
    Object.defineProperty(e, "lastChild", { get() { return this.children[this.children.length - 1]; } }); return e; };
  const D = { createElement: mk }, el = mk("table"); el.ownerDocument = D;
  el.querySelectorAll = (sel) => { const out = [], walk = (x) => { for (const c of x.children || []) { if (sel === "tr.pg-toc-item" && c.className === "pg-toc-item") out.push(c); walk(c); } }; walk(el); return out; };
  const tb = { id: "toc1", type: "toc", levels: 2 }, a = P.fillToc(el, doc, tb), b = P.fillToc(el, doc, tb), rows = el.children[0].children;
  eq("fillToc - 제목 행 + 항목 2(수준 2) · 들여쓰기 · 두 번째는 그대로", [a, b, rows.map((r) => r.className), rows[0].children[0].textContent, rows.map((r) => r.dataset.bid || ""), rows[2].children[0].style.paddingLeft, rows[1].children[0].children[0].children[0].textContent],
    [true, false, ["pg-toc-head", "pg-toc-item", "pg-toc-item"], "목차", ["", "th1", "th2"], "5mm", "1장 서론"]);
  const n1 = P.setTocPages(el, { th1: "1", th2: "iv" }), n2 = P.setTocPages(el, { th1: "1", th2: "iv" });
  eq("setTocPages - 쪽 번호 칸 · 바뀐 칸만", [n1, n2, rows[1].children[1].textContent, rows[2].children[1].textContent], [2, 0, "1", "iv"]);
  const e2 = mk("table"); e2.ownerDocument = D; P.fillToc(e2, doc, { id: "t2", type: "toc", title: "", levels: 1 });
  eq("tocExportBody - 목차 있으면 가장 깊은 수준까지의 항목 중 매긴 것만 · 없으면 null", [P.tocExportBody(doc, { th1: "1", th2: "2", th4: "3", zz: "9" }), P.tocExportBody(doc, null),
    P.tocExportBody({ blocks: [{ id: "a", type: "p", style: "h1", runs: [{ t: "x" }] }] }, { a: "1" }), P.tocExportBody({ blocks: [{ id: "t", type: "toc", levels: 4 }, ...doc.blocks.filter((b) => b.type === "p")] }, { th1: "1", th4: "3", th2: "" })],
    [{ tocPages: { th1: "1", th2: "2" } }, { tocPages: {} }, null, { tocPages: { th1: "1", th4: "3" } }]);
  eq("fillToc - 제목 없음(title \"\") · 수준 1", e2.children[0].children.map((r) => r.className), ["pg-toc-item"]);
}
console.log(fails ? `\n실패 ${fails}` : `\n전부 통과 (${n}사례)`);
process.exit(fails ? 1 : 0);
