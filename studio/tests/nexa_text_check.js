// nexa-text.js 모델 연산 시험(DOM 없음) - node studio/tests/nexa_text_check.js
require("../nexa-text.js");
const T = globalThis.NexaText;
let fails = 0, n = 0;
const J = JSON.stringify;
function eq(name, got, want) { n++; if (J(got) !== J(want)) { fails++; console.log(`FAIL ${name}\n     기대 ${J(want)}\n     실제 ${J(got)}`); } }
const R = (...a) => a.map((x) => (typeof x === "string" ? { t: x } : x));

// 정규화
eq("정규화 - 빈 조각·꺼진 서식·같은 이웃", T.normalize([{ t: "가", b: false }, { t: "" }, { t: "나" }, { t: "다", b: 1 }, { t: "라", b: true, i: null }]), [{ t: "가나" }, { t: "다라", b: true }]);
eq("정규화 - 글이 없으면 []", T.normalize([{ t: "" }, null, {}]), []);
eq("길이·글", [T.length(R("ab", { t: "한글", b: 1 })), T.text(R("ab", { t: "한글", b: 1 }))], [4, "ab한글"]);
const base = [{ t: "Hello " }, { t: "big", b: true }, { t: " world", c: "accent" }];  // 0..6 · 6..9 · 9..15
// 자르기
eq("slice 가운데", T.slice(base, 4, 11), [{ t: "o " }, { t: "big", b: true }, { t: " w", c: "accent" }]);
eq("slice 범위 밖은 맞춘다", T.slice(base, -3, 99), base);
eq("split·join 왕복", T.join(...T.split(base, 7)), base);
// 넣기 - 서식 잇기
eq("넣기 - 굵은 글 안", T.insertText(base, 8, "X"), [{ t: "Hello " }, { t: "biXg", b: true }, { t: " world", c: "accent" }]);
eq("넣기 - 경계에서는 앞 글자 서식", T.insertText(base, 9, "X"), [{ t: "Hello " }, { t: "bigX", b: true }, { t: " world", c: "accent" }]);
eq("넣기 - 맨 앞은 첫 글자 서식", T.insertText([{ t: "굵", b: true }], 0, "X"), [{ t: "X굵", b: true }]);
eq("넣기 - 빈 문단", T.insertText([], 0, "가"), [{ t: "가" }]);
eq("넣기 - 서식 지정", T.insertText(base, 0, "!", { i: true }), [{ t: "!", i: true }, { t: "Hello " }, { t: "big", b: true }, { t: " world", c: "accent" }]);
eq("넣기 - 링크 끝에서는 링크를 잇지 않는다", T.insertText([{ t: "문서", link: "https://example.com", u: true }], 2, "!"), [{ t: "문서", u: true, link: "https://example.com" }, { t: "!", u: true }]);
eq("넣기 - 링크 안에서는 잇는다", T.insertText([{ t: "문서", link: "x" }], 1, "!"), [{ t: "문!서", link: "x" }]);
// 지우기·바꾸기
eq("지우기 - 조각을 넘어", T.remove(base, 5, 10), [{ t: "Hello" }, { t: "world", c: "accent" }]);
eq("지우기 - 전부", T.remove(base, 0, 15), []);
eq("지우기 - 빈 구간은 그대로", T.remove(base, 3, 3), base);
eq("바꾸기 - 고른 글의 서식으로", T.replaceText(base, 6, 9, "small"), [{ t: "Hello " }, { t: "small", b: true }, { t: " world", c: "accent" }]);
eq("바꾸기 - 빈 글이면 지우기", T.replaceText(base, 6, 9, ""), [{ t: "Hello " }, { t: " world", c: "accent" }]);
// 서식
eq("서식 걸기 - 조각을 쪼갠다", T.setMark(base, 2, 4, "i", true), [{ t: "He" }, { t: "ll", i: true }, { t: "o " }, { t: "big", b: true }, { t: " world", c: "accent" }]);
eq("서식 걸기 - 값 있는 서식", T.setMark(base, 0, 6, "c", "red"), [{ t: "Hello ", c: "red" }, { t: "big", b: true }, { t: " world", c: "accent" }]);
eq("서식 벗기기 - 이웃과 합쳐진다", T.setMark(base, 6, 9, "b", false), [{ t: "Hello big" }, { t: " world", c: "accent" }]);
eq("켜고 끄기 - 일부만 켜져 있으면 전체 켬", T.toggleMark(base, 0, 9, "b"), [{ t: "Hello big", b: true }, { t: " world", c: "accent" }]);
eq("켜고 끄기 - 전체가 켜져 있으면 끔", T.toggleMark(base, 6, 9, "b"), [{ t: "Hello big" }, { t: " world", c: "accent" }]);
eq("켜고 끄기 - 값 있는 서식(형광펜)", T.toggleMark(T.toggleMark(base, 0, 5, "hl", "yellow"), 0, 5, "hl", "yellow"), base);
eq("위 첨자를 켜면 아래 첨자가 꺼진다", T.setMark([{ t: "x2", sub: true }], 1, 2, "sup", true), [{ t: "x", sub: true }, { t: "2", sup: true }]);
eq("모르는 서식 키는 무시", T.setMark(base, 0, 3, "zz", 1), base);
eq("서식 지우기 - 링크는 남김", T.clearMarks([{ t: "가", b: true, link: "x" }, { t: "나", i: true }], 0, 2, ["link"]), [{ t: "가", link: "x" }, { t: "나" }]);
eq("공통 서식 - 구간", T.commonMarks([{ t: "ab", b: true, i: true }, { t: "cd", b: true }], 0, 4), { b: true });
eq("공통 서식 - 빈 구간은 그 자리", T.commonMarks(base, 8, 8), { b: true });
// 입력을 고치지 않는다
const frozen = J(base); T.setMark(base, 0, 15, "u", true); T.insertText(base, 3, "zz"); T.remove(base, 0, 4);
eq("입력 배열을 고치지 않는다", J(base), frozen);
// 한글·이모지(코드 단위 위치)
eq("한글 넣기", T.insertText([{ t: "가다" }], 1, "나"), [{ t: "가나다" }]);
eq("이모지 뒤 넣기(코드 단위 2)", T.text(T.insertText([{ t: "😀" }], 2, "a")), "😀a");
// 문단
const blk = { id: "b1", type: "p", style: "h1", align: "center", runs: base };
const [p1, p2] = T.splitBlock(blk, 6, "b2");
eq("문단 나누기 - 앞", p1, { id: "b1", type: "p", style: "h1", align: "center", runs: [{ t: "Hello " }] });
eq("문단 나누기 - 뒤(속성을 물려받음)", p2, { id: "b2", type: "p", style: "h1", align: "center", runs: [{ t: "big", b: true }, { t: " world", c: "accent" }] });
eq("문단 나누기 - 제목 끝에서는 다음 스타일", T.splitBlock(blk, 15, "b2", "body")[1], { id: "b2", type: "p", style: "body", align: "center", runs: [] });
eq("문단 나누기 - 제목 가운데면 스타일 유지", T.splitBlock(blk, 6, "b2", "body")[1].style, "h1");
eq("문단 잇기", T.joinBlocks(p1, p2), { block: blk, at: 6 });
eq("일반 글 → 문단들", T.plainToParagraphs("가\r\n나\n\n다"), [[{ t: "가" }], [{ t: "나" }], [], [{ t: "다" }]]);
// 성질 시험 - 무작위 연산 뒤에도 늘 정규화돼 있고 글 길이가 맞는다
let seed = 7; const rnd = (k) => { seed = (seed * 1103515245 + 12345) & 0x7fffffff; return seed % k; };
let runs = [], model = "";
for (let k = 0; k < 400; k++) {
  const len = T.length(runs), a = rnd(len + 1), b = a + rnd(len - a + 1), op = rnd(4);
  if (op === 0) { const s = ["가", "ab", " ", "한글 "][rnd(4)]; runs = T.insertText(runs, a, s); model = model.slice(0, a) + s + model.slice(a); }
  else if (op === 1) { runs = T.remove(runs, a, b); model = model.slice(0, a) + model.slice(b); }
  else if (op === 2) runs = T.toggleMark(runs, a, b, ["b", "i", "u"][rnd(3)]);
  else runs = T.setMark(runs, a, b, "c", [null, "red", "accent"][rnd(3)]);
  if (T.text(runs) !== model || J(T.normalize(runs)) !== J(runs)) { fails++; console.log(`FAIL 성질 시험 ${k}걸음: 글 또는 정규화가 어긋남`); break; }
}
// 슬라이드 글 표기 ↔ runs (PG-108) - 파서는 render.js 의 runs
const RJ = require("../render.js"), RR = (globalThis.Render || RJ);
const P2 = (m) => T.fromPairs(RR.runs(m));
eq("표기 → runs - 굵게·색·겹침·링크·형광·첨자", P2("가 **굵게** [[s1|**색 굵게**]] __밑__ ~~취~~ x^{2} H_{2}O [[link:#3|이동]] [[bg:warn|형광]] ==강조=="),
   [{ t: "가 " }, { t: "굵게", b: true }, { t: " " }, { t: "색 굵게", b: true, c: "s1" }, { t: " " }, { t: "밑", u: true }, { t: " " }, { t: "취", s: true }, { t: " x" }, { t: "2", sup: true }, { t: " H" }, { t: "2", sub: true },
    { t: "O " }, { t: "이동", link: "#3" }, { t: " " }, { t: "형광", hl: "warn" }, { t: " " }, { t: "강조", b: true, c: "primary" }]);
for (const m of ["보통 글", "**굵게** 뒤", "==강조==", "[[s1|색]] 글", "__밑줄__", "앞 *기울임* 뒤", "~~취소~~", "x^{2}", "H_{2}O", "[[link:https://a.b/c|링크]]", "[[bg:warn|형광]]", "**[[s1|굵은 색]]**", "**[[s1|*굵은 기울임 색*]]**", "{page} 쪽", ""]) {
  eq("표기 → runs → 표기 그대로(기울임 양쪽 U+200B 는 PG-183 막음 - 빼고 견줌): " + m, T.toMarkup(P2(m)).replace(/\u200b/g, ""), m);
}
for (const [name, runs] of [["굵게 + 밑줄 + 형광", [{ t: "가", b: true, u: true, hl: "#fff59d" }]], ["취소선 + 기울임(색 안)", [{ t: "앞 " }, { t: "가", s: true, i: true, c: "s1" }]]]) {
  eq("runs → 표기 → runs 그대로: " + name, P2(T.toMarkup(runs)), T.markupRuns(runs));
}
eq("굵게와 기울임만 겹침 - 기울임 양쪽 U+200B 로 이제 적힌다(PG-183)", P2(T.toMarkup([{ t: "가", b: true, i: true }])), [{ t: "가", b: true, i: true }]);
eq("표기로 못 적는 조합은 달라진다(빈칸으로 시작하는 기울임 - 빈칸은 기울임 밖으로) - 부르는 쪽이 알아낸다", P2(T.toMarkup([{ t: " 가", i: true }])), [{ t: " " }, { t: "가", i: true }]);
// PG-183 - toMarkup 은 run 글을 막고(Render.markEsc) 기울임 양쪽 · 조각 경계에 U+200B · fromPairs 는 막음 글자를 뺀다 → 왕복이 원래 runs 와 같다
for (const [name, rs] of [
  ["글 속 별", [{ t: "a *b* c" }]], ["글 속 ==", [{ t: "x ==y== z" }]], ["글 속 [[", [{ t: "[[s1|가]] [[link:#3|x]] [[bg:warn|y]]" }]],
  ["글 속 첨자 · 취소 · 밑줄 · 굵게 표기", [{ t: "H_{2} x^{2} ~~s~~ __u__ **b**" }]], ["글 속 {page} 는 쪽 번호 자리로 남는다", [{ t: "{page} 쪽" }]],
  ["막아 둔 쪽 번호 글은 글로 남는다", [{ t: "{\u200bpage} 쪽" }]], ["굵게 뒤 기울임", [{ t: "a", b: true }, { t: "b", i: true }]],
  ["한글 사이 기울임", [{ t: "가" }, { t: "x", i: true }, { t: "나" }]], ["기울임 뒤 한글 조사", [{ t: "강조", i: true }, { t: "입니다" }]],
  ["빈칸 낀 기울임(가운데)", [{ t: "앞 " }, { t: "기 울", i: true }, { t: " 뒤" }]], ["기울임 + 굵게 이웃", [{ t: "a", i: true }, { t: "b", b: true }]],
  ["밑줄 끝 _ · 이웃 =", [{ t: "a_", u: true }, { t: "b=" }, { t: "=c", b: true, c: "primary" }]], ["] 끝 색 · 형광", [{ t: "[x]", c: "s1" }, { t: "]" }, { t: "y", hl: "#FFF59D" }]],
  ["별 끝 굵게 · 별 앞 글", [{ t: "a*", b: true }, { t: "*b" }]], ["첨자 · 취소 이웃", [{ t: "x" }, { t: "2", sup: true }, { t: "_", sub: true }, { t: "~", s: true }, { t: "~" }]],
  ["링크 안 굵게 · 색 + 형광", [{ t: "문서", b: true, link: "https://a.b/c" }, { t: " " }, { t: "가", c: "#C00000", hl: "#FFF59D" }]],
]) eq("toMarkup 왕복(PG-183): " + name, P2(T.toMarkup(rs)), T.markupRuns(rs));
eq("기울임 글 속 별은 그 글자만 기울임 밖으로(PG-183)", P2(T.toMarkup([{ t: "x*y", i: true }])), [{ t: "x", i: true }, { t: "*" }, { t: "y", i: true }]);
eq("글 속 _{page} 는 아래 첨자로 읽히지 않는다 - 쪽 번호 자리는 그대로", RR.runs(T.toMarkup([{ t: "a_{page}" }]), 3).map((r) => [r[0].replace(/\u200b/g, ""), !!r[1].sub]), [["a_3", false]]);
eq("fromPairs 는 막음 글자를 뺀다(막아 둔 {\u200bpage} 는 그대로) - 편집 상자 · 복사에 보이지 않게", P2("a *\u200ab*\u200a =\u200b= \u200b*x*\u200b {\u200bpage}"), [{ t: "a *b* == " }, { t: "x", i: true }, { t: " {\u200bpage}" }]);
eq("손대지 않은 줄 판정 - 막은 글의 줄도 fromPairs 두 번이 같다(richEdit orig.key)", J(P2("a *\u200ab*\u200a [\u200b[x|y]\u200b]")) === J(P2("a *\u200ab*\u200a [\u200b[x|y]\u200b]")), true);
// 막음 규칙 사본(studio.js rawText · nexa-clip.js markEsc · zwOff · joinMarks · wrapMark · italicMark - Render 가 없을 때)이 Render 의 규칙과 같다
{
  const fs = require("fs"), path = require("path"), line = (f, k) => fs.readFileSync(path.join(__dirname, "..", f), "utf8").split("\n").find((x) => x.includes(k)).trim();
  const raw = new Function("const Render = undefined; " + line("studio.js", "const rawText = (t) =>") + " return rawText;")();
  const C = new Function("const root = {}; " + [line("nexa-clip.js", "const markEsc = (t) =>"), line("nexa-clip.js", "DELIM = /[*_~=[\\]^{}]/, ZW ="), line("nexa-clip.js", "const RM = () =>"), line("nexa-clip.js", "const joinMarks = (list) =>"), line("nexa-clip.js", "const wrapMark = (a, inner, z) =>"), line("nexa-clip.js", "const italicMark = (s) =>"), line("nexa-clip.js", "const zwOff = (t) =>")].join("\n") + " return { markEsc, joinMarks, wrapMark, italicMark, zwOff };")();
  const S = ["a*b", "==x== __u__ _{s} ~~t~~ [[c|d]] ^{e} {page}", "x_y [a] ~b", "*\u200a* \u200b끝*", ""];
  eq("사본 = Render 규칙: rawText · markEsc · zwOff", S.map((x) => [raw(x), C.markEsc(x), C.zwOff(C.markEsc(x))]), S.map((x) => [RR.markEsc(x), RR.markEsc(x), RR.markUnesc(RR.markEsc(x))]));
  const JL = [["**a**", "\u200b*b*\u200b", "c"], ["x=", "=y"], ["a_", "_b"], ["[x]", "]"]], WL = [["__", "a_", "__"], ["**", "a", "**"], ["[[s1|", "a]", "]]"]], IL = ["가", " 가 나 ", "a*\u200ab", "  "];
  eq("사본 = Render 규칙: joinMarks · wrapMark · italicMark", [JL.map(C.joinMarks), WL.map((a) => C.wrapMark(...a)), IL.map(C.italicMark)], [JL.map(RR.markJoin), WL.map((a) => RR.markWrap(...a)), IL.map(RR.markItalic)]);
}
eq("대괄호 꼴 - 링크가 있으면 링크만(깨진 글을 만들지 않고, 빠진 서식은 견줘서 알 수 있다) · 색 + 형광은 한 꼴로", [T.toMarkup([{ t: "가", link: "#2", c: "s2", hl: "warn" }]), T.toMarkup([{ t: "가", c: "s2", hl: "warn" }]), J(P2(T.toMarkup([{ t: "가", link: "#2", c: "s2" }]))) !== J([{ t: "가", c: "s2", link: "#2" }])],
   ["[[link:#2|가]]", "[[s2,bg:warn|가]]", true]);
eq("색 + 형광 왕복 - [[색,bg:색|글]] 을 풀면 둘 다 남고 다시 적으면 같은 글(토큰 · hex · 굵게와 겹침)", ["[[s2,bg:warn|가]]", "앞 [[#c00000,bg:#fff59d|빨강 형광]] 뒤", "**[[s1,bg:s2|굵은 색 형광]]**"].map((m) => [J(P2(m).filter((r) => r.c).map((r) => [r.c, r.hl])), T.toMarkup(P2(m)) === m]),
   [[J([["s2", "warn"]]), true], [J([["#c00000", "#fff59d"]]), true], [J([["s1", "s2"]]), true]]);
eq("표기에 없는 서식은 뺀다(글꼴·윗주·각주 · 밑줄 종류) - 크기는 남는다([[sz:px|글]])", T.markupRuns([{ t: "가", font: "mono", size: 12, ruby: "x", fn: "y", u: "double", b: true }]), [{ t: "가", b: true, u: true, size: 12 }]);
// 글자 단위 크기(feat/slide-para) - 편집 엔진 pt ↔ 표기 px([[sz:px|글]] · 색 · 형광 꼴 끝에 ,sz:px) · 링크와 겹치면 링크만
eq("크기 표기 - 크기만 · 색 · 색+형광 · 형광 · 강조(==) · 링크", [T.toMarkup([{ t: "가", size: 18 }]), T.toMarkup([{ t: "가", size: 18, c: "s1" }]), T.toMarkup([{ t: "가", size: 11, c: "s1", hl: "s2" }]),
  T.toMarkup([{ t: "가", size: 18, hl: "s2" }]), T.toMarkup([{ t: "가", size: 18, b: true, c: "primary" }]), T.toMarkup([{ t: "가", size: 18, link: "#2" }])],
  ["[[sz:24|가]]", "[[s1,sz:24|가]]", "[[s1,bg:s2,sz:14.67|가]]", "[[bg:s2,sz:24|가]]", "==[[sz:24|가]]==", "[[link:#2|가]]"]);
for (const rs of [[{ t: "가", size: 18 }, { t: "나" }], [{ t: "가", size: 10.5, c: "#c00000", b: true }], [{ t: "가", size: 11, hl: "s2", i: true }], [{ t: "x", size: 36, sup: true }, { t: "y", size: 36, b: true, c: "primary" }]])
  eq("크기 왕복: " + J(rs), P2(T.toMarkup(rs)), T.markupRuns(rs));
eq("크기 표기 풀기 - px → pt · 4자리 · 0 은 글자 그대로", [P2("[[sz:24|가]]"), P2("[[s1,bg:s2,sz:30|나]]"), RR.plain("[[sz:1000|다]] [[sz:|라]]")], [[{ t: "가", size: 18 }], [{ t: "나", c: "s1", hl: "s2", size: 22.5 }], "[[sz:1000|다]] [[sz:|라]]"]);
// 글자처럼 놓인 그림(img 조각) - 글은 늘 U+FFFC 한 글자 · 이웃과 합치지 않음 · 서식이 번지지 않음 · 슬라이드 표기로 새지 않음
const O = T.OBJ, IM = { src: "assets/a.png", w: 20 };
const withImg = T.insertImage([{ t: "앞뒤", b: true }], 1, IM);
eq("그림 - 넣기: 길이 1 조각 · 앞뒤 글의 서식을 잇지 않는다", withImg, [{ t: "앞", b: true }, { t: O, img: IM }, { t: "뒤", b: true }]);
eq("그림 - 길이·글(모형 길이 = 그림 한 글자)", [T.length(withImg), T.text(withImg)], [3, "앞" + O + "뒤"]);
eq("그림 - 같은 그림 둘이 이웃해도 합치지 않는다", T.normalize([{ t: O, img: IM }, { t: O, img: IM }]), [{ t: O, img: IM }, { t: O, img: IM }]);
eq("그림 - 그림 조각의 글은 U+FFFC 한 글자로 · 그림 없는 U+FFFC 는 지운다 · 객체 아닌 img 는 글", T.normalize([{ t: "xx", img: IM }, { t: "가" + O + "나" }, { t: O }, { t: "다", img: "z" }]),
   [{ t: O, img: IM }, { t: "가나다" }]);
eq("그림 - 바로 뒤에서 치면 그림이 번지지 않는다(앞 글자가 그림)", T.insertText(withImg, 2, "X"), [{ t: "앞", b: true }, { t: O, img: IM }, { t: "X뒤", b: true }]);
eq("그림 - 그 자리 서식(marksAt)·공통 서식에 img 가 없다(그림 뒤 = 그림 앞 글의 서식 · 머리의 그림 = 뒤 글)", [T.marksAt(withImg, 2), T.commonMarks(withImg, 1, 2), T.commonMarks(withImg, 0, 3), T.marksAt([{ t: O, img: IM }, { t: "가", i: true }], 1)], [{ b: true }, {}, {}, { i: true }]);
eq("그림 - 그림을 골라 치면 글이 되고 그림은 지워진다", T.replaceText(withImg, 1, 2, "Z"), [{ t: "앞Z뒤", b: true }]);
eq("그림 - 앞에서 치면 그림이 뒤로 밀린다", T.insertText(withImg, 1, "가"), [{ t: "앞가", b: true }, { t: O, img: IM }, { t: "뒤", b: true }]);
eq("그림 - setMark/toggleMark 로 img 를 걸 수 없다", [T.setMark([{ t: "가" }], 0, 1, "img", IM), T.toggleMark([{ t: "가" }], 0, 1, "img", IM)], [[{ t: "가" }], [{ t: "가" }]]);
eq("그림 - 굵게는 그림 조각에도 걸리지만 합치지 않고 · 윗주·각주는 그림에 안 붙는다", [T.setMark(withImg, 0, 3, "i", true).length, T.setMark(withImg, 1, 2, "ruby", "주"), T.setMark(withImg, 1, 2, "fn", "각주")],
   [3, withImg, withImg]);
eq("그림 - 서식 지우기로 그림이 벗겨지지 않는다", T.clearMarks(withImg, 0, 3), [{ t: "앞" }, { t: O, img: IM }, { t: "뒤" }]);
eq("그림 - 지우기 한 번(Backspace)에 그림 하나", T.remove(withImg, 1, 2), [{ t: "앞뒤", b: true }]);
eq("그림 - imageAt · setImage(바꾸기 · null 이면 지우기 · 그림 아닌 자리는 그대로)", [!!T.imageAt(withImg, 1), T.imageAt(withImg, 0), T.setImage(withImg, 1, { src: "b.png", w: 30 })[1], T.setImage(withImg, 1, null), T.setImage(withImg, 0, null)],
   [true, null, { t: O, img: { src: "b.png", w: 30 } }, [{ t: "앞뒤", b: true }], withImg]);
eq("그림 - 글에 섞인 U+FFFC 는 치기·붙여넣기에서 지운다", [T.insertText([], 0, "a" + O + "b"), T.insertAt([{ id: "p", type: "p", runs: [] }], { id: "p", off: 0 }, O + "가").pos, T.plainToParagraphs("x" + O + "\ny")],
   [[{ t: "ab" }], { id: "p", off: 1 }, [[{ t: "x" }], [{ t: "y" }]]]);
eq("그림 - 붙여넣기 서식에 img 가 실려 와도 떼어 낸다", T.plainToParagraphs("가", { b: true, img: IM }), [[{ t: "가", b: true }]]);
eq("그림 - 문단 나누기·잇기에서 그림이 그대로", T.joinBlocks(...T.splitBlock({ id: "a", type: "p", runs: withImg }, 2, "b")).block.runs, withImg);
eq("그림 - insertImageAt → 그림 바로 뒤 위치", T.insertImageAt([{ id: "p", type: "p", runs: [{ t: "ab" }] }], { id: "p", off: 1 }, IM).pos, { id: "p", off: 2 });
eq("그림 - 슬라이드 표기로 새지 않는다(markupRuns 가 버림 · toMarkup)", [T.markupRuns(withImg), T.toMarkup(withImg)], [[{ t: "앞뒤", b: true }], "**앞뒤**"]);
{ // 그림이 섞인 성질 시험 - 무작위 넣기·지우기·서식 뒤에도 정규화 유지 · 그림 조각은 늘 한 글자 · 모형 글과 같다
  let rs = [], md = "", bad = "";
  for (let k = 0; k < 400 && !bad; k++) {
    const len = T.length(rs), a = rnd(len + 1), b = a + rnd(len - a + 1), op = rnd(5);
    if (op === 0) { const s = ["가", "ab", " "][rnd(3)]; rs = T.insertText(rs, a, s); md = md.slice(0, a) + s + md.slice(a); }
    else if (op === 1) { rs = T.insertImage(rs, a, IM); md = md.slice(0, a) + O + md.slice(a); }
    else if (op === 2) { rs = T.remove(rs, a, b); md = md.slice(0, a) + md.slice(b); }
    else if (op === 3) rs = T.toggleMark(rs, a, b, ["b", "i"][rnd(2)]);
    else rs = T.clearMarks(rs, a, b);
    if (T.text(rs) !== md || J(T.normalize(rs)) !== J(rs) || rs.some((r) => r.img && r.t !== O) || rs.some((r) => !r.img && r.t.includes(O))) bad = `${k}걸음`;
  }
  eq("그림 - 섞인 성질 시험 400걸음(글·정규화·그림 한 글자)", bad, "");
}
// 그리기 - 그림 조각 DOM(가짜 문서): span.nt-img(고칠 수 없음) > img(주소 = opts.asset · 비율) + 숨긴 자리 글자(텍스트로 남는다 - 위치 셈이 모형과 같게)
{
  const mkEl = (tag) => ({ tag, style: {}, dataset: {}, children: [], textContent: "", className: "", classList: { list: [], add(c) { this.list.push(c); } },
    appendChild(x) { this.children.push(x); }, append(...xs) { this.children.push(...xs); }, replaceChildren() { this.children = []; } });
  const docF = { createElement: mkEl }, host = mkEl("div"); host.ownerDocument = docF;
  T.fillRuns(host, [{ t: "가" }, { t: O, img: { src: "assets/a.png", w: 20, h: 10, alt: "설명" } }], { asset: (s) => "/w/" + s });
  const sp = host.children[1] || { children: [] }, img = sp.children[0] || {}, ch = sp.children[1] || {};
  eq("그림 - fillRuns: span.nt-img(contenteditable false) · img(src·alt·너비·비율·끌기 막음) · 자리 글자 span", [host.children.length, sp.className, sp.contentEditable, img.tag, img.src, img.alt, img.style.width, img.style.aspectRatio, img.draggable, ch.className, ch.textContent],
     [2, "nt-img", "false", "img", "/w/assets/a.png", "설명", "20mm", "20 / 10", false, "nt-img-ch", O]);
}
// 미주(en) - 각주(fn)와 같이 이어 치는 글에 번지지 않고 · 그림에는 안 붙고 · 슬라이드 표기에서는 버려진다 · 한 조각에 각주와 함께
{ const er = [{ t: "앞" }, { t: "끝", en: "미주 글" }, { t: "뒤" }];
  eq("미주 - MARKS 에 있다(fn 다음 · img 앞)", T.MARKS.slice(T.MARKS.indexOf("fn"), T.MARKS.indexOf("fn") + 3), ["fn", "en", "img"]);
  eq("미주 - 조각 끝에서 이어 치면 미주가 번지지 않는다(각주와 같다)", T.insertText(er, 2, "X"), [{ t: "앞" }, { t: "끝", en: "미주 글" }, { t: "X뒤" }]);
  eq("미주 - 조각 끝 = 문단 끝에서 쳐도 번지지 않는다", T.insertText([{ t: "끝", en: "주" }], 1, "Y"), [{ t: "끝", en: "주" }, { t: "Y" }]);
  eq("미주 - setMark 로 걸고 떼기 · 각주와 같이 걸린다", [T.setMark(er, 0, 1, "en", "둘"), T.setMark(er, 1, 2, "en", null), T.setMark(er, 1, 2, "fn", "각")],
    [[{ t: "앞", en: "둘" }, { t: "끝", en: "미주 글" }, { t: "뒤" }], [{ t: "앞끝뒤" }], [{ t: "앞" }, { t: "끝", fn: "각", en: "미주 글" }, { t: "뒤" }]]);
  eq("미주 - 그림 조각에는 달지 않는다", T.setMark([{ t: T.OBJ, img: { src: "a.png" } }], 0, 1, "en", "미주"), [{ t: T.OBJ, img: { src: "a.png" } }]);
  eq("미주 - 슬라이드 표기(markupRuns)에서는 버려진다", T.markupRuns([{ t: "가", en: "주", b: true }, { t: "나", en: "주2" }]), [{ t: "가", b: true }, { t: "나" }]);
  eq("미주 - 글이 다른 미주끼리는 합치지 않고 같으면 합친다", [T.normalize([{ t: "a", en: "x" }, { t: "b", en: "y" }]).length, T.normalize([{ t: "a", en: "x" }, { t: "b", en: "x" }]).length], [2, 1]); }
eq("줄바꿈에서 줄을 나눈다(서식 유지 · 빈 줄)", T.splitLines([{ t: "가\n나", b: true }, { t: "다\n\n라" }]), [[{ t: "가", b: true }], [{ t: "나", b: true }, { t: "다" }], [], [{ t: "라" }]]);
// 서식 있는 복사·붙여넣기(0.25.202) - sliceBlocks · insertBlocks
{
  const D = [{ id: "a", type: "p", style: "h1", runs: [{ t: "제목글" }] }, { id: "t", type: "table", cols: [100], rows: [] }, { id: "c", type: "p", runs: [{ t: "끝문단", b: true }] }, { id: "e", type: "endnotes" }];
  eq("구간 블록 사본 - 첫·끝은 고른 만큼 · 가운데 표는 통째", T.sliceBlocks(D, { id: "a", off: 1 }, { id: "c", off: 2 }).map((b) => [b.id, b.runs ? b.runs.map((r) => r.t).join("") : b.type]), [["a", "목글"], ["t", "table"], ["c", "끝문"]]);
  eq("한 문단 안 · 미주 묶음은 뺀다", T.sliceBlocks(D, { id: "c", off: 3 }, { id: "a", off: 2 }).map((b) => b.id), ["a", "t", "c"]);
  let k = 0; const nid = () => "n" + ++k;
  const P = [{ id: "p", type: "p", runs: [{ t: "앞뒤" }] }];
  const one = T.insertBlocks(P, { id: "p", off: 1 }, [{ id: "x", type: "p", style: "h2", runs: [{ t: "끼움", i: true }] }], nid);
  eq("문단 하나 - 그 자리에 잇고 원래 문단 속성 유지", [one.blocks.length, one.blocks[0].style, T.text(one.blocks[0].runs), one.pos], [1, undefined, "앞끼움뒤", { id: "p", off: 3 }]);
  const empty = T.insertBlocks([{ id: "p", type: "p", runs: [] }], { id: "p", off: 0 }, [{ id: "x", type: "p", style: "h2", runs: [{ t: "제목" }] }], nid);
  eq("빈 문단에 문단 하나 - 붙인 문단 속성(제목)", [empty.blocks[0].id, empty.blocks[0].style], ["p", "h2"]);
  const many = T.insertBlocks(P, { id: "p", off: 1 }, [{ id: "x1", type: "p", style: "h1", runs: [{ t: "A" }] }, { id: "tb", type: "table", cols: [100], rows: [] }, { id: "x2", type: "p", list: { kind: "bullet", level: 0 }, runs: [{ t: "B" }] }], nid);
  eq("여러 블록 - 앞 글 + 첫 문단 · 표 · 끝 문단 + 뒤 글(뒤 글이 있으면 원래 속성)", many.blocks.map((b) => [b.id, b.type, b.style, !!b.list, b.runs ? T.text(b.runs) : ""]), [["p", "p", undefined, false, "앞A"], ["tb", "table", undefined, false, ""], ["x2", "p", undefined, false, "B뒤"]]);
  eq("여러 블록 - 커서는 끝 문단의 붙인 글 뒤", many.pos, { id: "x2", off: 1 });
  const endT = T.insertBlocks([{ id: "p", type: "p", runs: [] }], { id: "p", off: 0 }, [{ id: "tb", type: "table", cols: [100], rows: [] }, { id: "im", type: "image", src: "a.png" }], nid);
  eq("표·그림만 - 원래 문단 id 는 뒤 빈 문단이 잇는다", [endT.blocks.map((b) => b.id), endT.pos], [["tb", "im", "p"], { id: "p", off: 0 }]);
  const lastP = T.insertBlocks([{ id: "p", type: "p", runs: [{ t: "앞" }] }], { id: "p", off: 1 }, [{ id: "x1", type: "p", runs: [{ t: "A" }] }, { id: "x2", type: "p", style: "h3", runs: [{ t: "B" }] }], nid);
  eq("뒤 글이 없으면 끝 문단은 붙인 속성", lastP.blocks.map((b) => [b.id, b.style, T.text(b.runs)]), [["p", undefined, "앞A"], ["x2", "h3", "B"]]);
  // closed = 붙이는 내용이 문단 끝으로 끝남(0.25.209 · DP-P85 · Word 와 같다) - 끝 블록은 뒤 글과 잇지 않고 제 속성째, 뒤 글은 원래 문단 속성으로
  const AB = () => [{ id: "x1", type: "p", style: "h1", runs: [{ t: "A" }] }, { id: "x2", type: "p", list: { kind: "bullet", level: 0 }, runs: [{ t: "B" }] }];
  const row = (r) => r.blocks.map((b) => [b.id, b.style, !!b.list, T.text(b.runs)]);
  k = 0; const c0 = T.insertBlocks(P, { id: "p", off: 0 }, AB(), nid, true);
  eq("closed · 문단 첫머리 - A(제목) · B(목록) 제 속성 · 뒤 글 '앞뒤'는 원래 문단(새 id) · 커서는 그 첫머리", [row(c0), c0.pos], [[["p", "h1", false, "A"], ["x2", undefined, true, "B"], ["n1", undefined, false, "앞뒤"]], { id: "n1", off: 0 }]);
  k = 0; const c1 = T.insertBlocks(P, { id: "p", off: 1 }, AB(), nid, true);
  eq("closed · 문단 중간 - '앞A' · B(목록 그대로) · '뒤'(원래 속성)", [row(c1), c1.pos], [[["p", undefined, false, "앞A"], ["x2", undefined, true, "B"], ["n1", undefined, false, "뒤"]], { id: "n1", off: 0 }]);
  k = 0; const c2 = T.insertBlocks(P, { id: "p", off: 2 }, AB(), nid, true);
  eq("closed · 문단 끝(뒤 글 없음) - 빈 문단을 남기지 않음 · 커서는 B 끝", [row(c2), c2.pos], [[["p", undefined, false, "앞뒤A"], ["x2", undefined, true, "B"]], { id: "x2", off: 1 }]);
  k = 0; const cc = T.insertBlocks([{ id: "c", type: "p", style: "h2", runs: [{ t: "칸글" }] }], { id: "c", off: 0 }, [{ id: "y1", type: "p", runs: [{ t: "X" }] }, { id: "y2", type: "p", list: { kind: "number", level: 0 }, runs: [{ t: "Y" }] }], nid, true);
  eq("closed · 표 칸 문단(제목 속성)에 - 뒤 글은 원래 속성(h2) 그대로 · Y 는 번호 목록", row(cc), [["c", undefined, false, "X"], ["y2", undefined, true, "Y"], ["n1", "h2", false, "칸글"]]);
  const c3 = T.insertBlocks(P, { id: "p", off: 1 }, [{ id: "x", type: "p", style: "h2", runs: [{ t: "끼움" }] }], nid, true);
  eq("closed 여도 블록 하나(한 줄 복사)는 지금처럼 잇는다", [c3.blocks.length, T.text(c3.blocks[0].runs), c3.blocks[0].style], [1, "앞끼움뒤", undefined]);
}
// 댓글 표지(cm) - 공백으로 이은 정렬된 스레드 id · 전용 함수로만 단다(페이지 댓글 · DOCX 와 같은 규칙)
{
  eq("cm - MARKS 끝(img 다음 · 그 뒤 필드 ref · seq · 각주 · 미주 서식 fnr · enr)", T.MARKS.slice(-6), ["img", "cm", "ref", "seq", "fnr", "enr"]);
  const P = () => [{ id: "p1", type: "p", runs: [{ t: "가나다라마" }] }, { id: "p2", type: "p", runs: [{ t: "바사아" }] }];
  const a1 = T.cmAdd(P(), { id: "p1", off: 1 }, { id: "p1", off: 3 }, "c7");
  eq("cmAdd - 한 문단 구간", a1[0].runs, [{ t: "가" }, { t: "나다", cm: "c7" }, { t: "라마" }]);
  const a2 = T.cmAdd(a1, { id: "p1", off: 2 }, { id: "p1", off: 4 }, "c1");
  eq("cmAdd - 겹침은 정렬된 'c1 c7'", a2[0].runs, [{ t: "가" }, { t: "나", cm: "c7" }, { t: "다", cm: "c1 c7" }, { t: "라", cm: "c1" }, { t: "마" }]);
  eq("cmIds - 집합", [...T.cmIds(a2)].sort(), ["c1", "c7"]);
  eq("정규화 - cm 글은 정렬 · 중복 제거 · 빈 글은 뺀다", T.normalize([{ t: "a", cm: "c7  c1 c7" }, { t: "b", cm: " " }]), [{ t: "a", cm: "c1 c7" }, { t: "b" }]);
  eq("cmRemove - 그 id 만 떼고 합친다", T.cmRemove(a2, "c1")[0].runs, [{ t: "가" }, { t: "나다", cm: "c7" }, { t: "라마" }]);
  eq("cmRemove - 없는 id 면 같은 배열", T.cmRemove(a2, "zz") === a2, true);
  const x = T.cmAdd(P(), { id: "p1", off: 3 }, { id: "p2", off: 2 }, "c3");
  eq("cmAdd - 문단을 넘는 범위", [x[0].runs, x[1].runs], [[{ t: "가나다" }, { t: "라마", cm: "c3" }], [{ t: "바사", cm: "c3" }, { t: "아" }]]);
  eq("cmSpan - 첫 표지 ~ 끝 표지", T.cmSpan(x, "c3"), { a: { id: "p1", off: 3 }, f: { id: "p2", off: 2 } });
  eq("cmText - 걸친 글", T.cmText(x, "c3"), "라마바사");
  // 치기 - 끝에서 치면 빠지고 가운데서 치면 포함(Word 와 같다)
  const r = [{ t: "가" }, { t: "나다", cm: "c7" }, { t: "라" }];
  eq("치기 - 댓글 가운데는 범위 안", T.insertText(r, 2, "X"), [{ t: "가" }, { t: "나X다", cm: "c7" }, { t: "라" }]);
  eq("치기 - 댓글 끝에서는 빠진다", T.insertText(r, 3, "X"), [{ t: "가" }, { t: "나다", cm: "c7" }, { t: "X라" }]);
  eq("치기 - 댓글 첫머리(앞 글자 서식)는 범위 밖", T.insertText(r, 1, "X"), [{ t: "가X" }, { t: "나다", cm: "c7" }, { t: "라" }]);
  eq("치기 - 문단 맨 앞의 댓글 앞은 범위 밖", T.insertText([{ t: "나다", cm: "c7" }], 0, "X"), [{ t: "X" }, { t: "나다", cm: "c7" }]);
  const ov = [{ t: "나", cm: "c7" }, { t: "다", cm: "c1 c7" }, { t: "라", cm: "c1" }];
  eq("치기 - 겹침 경계에서는 이어지는 댓글만", T.insertText(ov, 1, "X"), [{ t: "나X", cm: "c7" }, { t: "다", cm: "c1 c7" }, { t: "라", cm: "c1" }]);
  eq("치기 - 겹침 끝 경계(c7 끝 · c1 계속)", T.insertText(ov, 2, "X"), [{ t: "나", cm: "c7" }, { t: "다", cm: "c1 c7" }, { t: "X라", cm: "c1" }]);
  eq("바꾸기 - 댓글 글을 골라 치면 그 댓글을 잇는다", T.replaceText(r, 1, 3, "새"), [{ t: "가" }, { t: "새", cm: "c7" }, { t: "라" }]);
  eq("marksAt - 끝은 cm 없음", T.marksAt(r, 3), {});
  // 문단 나누기 · 합치기
  const sb = T.splitBlock({ id: "p", type: "p", runs: [{ t: "가나다", cm: "c7" }] }, 1, "q");
  eq("문단 나누기 - 양쪽에 표지가 남는다", [sb[0].runs, sb[1].runs], [[{ t: "가", cm: "c7" }], [{ t: "나다", cm: "c7" }]]);
  eq("문단 합치기 - 같은 표지는 하나로", T.joinBlocks(sb[0], sb[1]).block.runs, [{ t: "가나다", cm: "c7" }]);
  // 서식 · 막음
  eq("서식 지우기는 cm 을 벗기지 않는다", T.clearMarks([{ t: "가", b: true, cm: "c7" }], 0, 1, ["link"]), [{ t: "가", cm: "c7" }]);
  eq("setMark('cm') 일반 경로는 막는다", T.setMark([{ t: "가" }], 0, 1, "cm", "c9"), [{ t: "가" }]);
  eq("toggleMark('cm') 도 막는다", T.toggleMark([{ t: "가" }], 0, 1, "cm", "c9"), [{ t: "가" }]);
  eq("markupRuns(슬라이드 표기)는 cm 을 버린다", T.markupRuns([{ t: "가", b: true, cm: "c7" }]), [{ t: "가", b: true }]);
  // 붙여넣기 - 문서에 이미 있는 id 는 뗀다(복사 = 복제 금지) · 스레드는 있고 표지가 없는 id(잘라 낸 것)는 남긴다 · 스레드가 없는 id(다른 문서)는 뗀다
  const clip = [{ id: "q", type: "p", runs: [{ t: "A", cm: "c1" }, { t: "B", cm: "c1 c2" }, { t: "C", cm: "c3" }] },
    { id: "t", type: "table", rows: [{ id: "r", cells: [{ id: "c", blocks: [{ id: "q2", type: "p", runs: [{ t: "D", cm: "c2 c3" }] }] }] }] }];
  const pz = T.cmPaste(clip, new Set(["c1"]), ["c1", "c2"]);
  eq("붙여넣기 - c1 은 문서에 있어 뗌 · c2 는 잘라 낸 것이라 남김 · c3 은 스레드가 없어 뗌", [pz[0].runs, pz[1].rows[0].cells[0].blocks[0].runs], [[{ t: "A" }, { t: "B", cm: "c2" }, { t: "C" }], [{ t: "D", cm: "c2" }]]);
  eq("붙여넣기 - 원본은 고치지 않는다", clip[0].runs[1].cm, "c1 c2");
  eq("cmStrip - 모두 뗀다(표 칸 안까지)", [...T.cmIds(T.cmStrip(clip))], []);
  eq("cmIds - 표 칸 안까지", [...T.cmIds(clip)].sort(), ["c1", "c2", "c3"]);
  eq("cmRemove - 표 칸 안 · 바뀐 칸만 새 객체", (() => { const o = T.cmRemove(clip, "c3"); return [o[1].rows[0].cells[0].blocks[0].runs, o[1] !== clip[1]]; })(), [[{ t: "D", cm: "c2" }], true]);
}
// 글자 서식(DOCX 충실도 7) - ds(이중 취소선 · s 와 배타) · caps · sp(자간) · uc(밑줄 색) 의 정규화 · 그리기
{
  eq("새 서식 - MARKS(sub 다음 · font 앞)", T.MARKS.slice(T.MARKS.indexOf("sub") + 1, T.MARKS.indexOf("font")), ["ds", "caps", "sp", "uc"]);
  eq("ds 는 켜짐 값 · sp 0 은 뺀다 · 같은 서식은 합친다", T.normalize([{ t: "a", ds: 1, sp: 0 }, { t: "b", ds: true }]), [{ t: "ab", ds: true }]);
  eq("이중 취소선을 켜면 한 줄 취소선은 꺼진다(배타)", T.setMark([{ t: "ab", s: true }], 0, 2, "ds", true), [{ t: "ab", ds: true }]);
  const mkEl = (tag) => ({ tag, style: {}, dataset: {}, children: [], textContent: "", className: "", classList: { list: [], add(c) { this.list.push(c); } },
    appendChild(x) { this.children.push(x); }, append(...xs) { this.children.push(...xs); }, replaceChildren() { this.children = []; } });
  const host = mkEl("div"); host.ownerDocument = { createElement: mkEl, createTextNode: (t) => ({ t }) };
  T.fillRuns(host, [{ t: "a", ds: true }, { t: "b", u: "wave", uc: "#ff0000" }, { t: "c", caps: "small", sp: 1.5 }, { t: "d", caps: "all" }]);
  const st = host.children.map((c) => c.style || {});
  eq("그리기 - 이중 취소선 · 밑줄 색 · 작은 대문자 · 자간 · 모두 대문자", [st[0].textDecoration, st[0].textDecorationStyle, st[1].textDecorationStyle, st[1].textDecorationColor, st[2].fontVariant, st[2].letterSpacing, st[3].textTransform],
    ["line-through", "double", "wavy", "#ff0000", "small-caps", "1.5pt", "uppercase"]);
}
// 필드 조각(상호 참조 ref · 캡션 번호 seq - Word 충실도 3-1) - 그림처럼 OBJ 한 글자 · 이웃과 합치지 않음 · 치는 글로 번지지 않음 · 서식 지우기로 안 벗겨짐
{
  const O = T.OBJ, F = [{ t: "보라 " }, { t: O, ref: { to: "a" } }, { t: O, ref: { to: "a" } }, { t: O, seq: "그림", b: true }, { t: "끝" }];
  eq("필드 - 정규화(합치지 않음 · 글은 OBJ 한 글자)", T.normalize([{ t: "가" }, { t: "xx", ref: { to: "a" } }, { t: "yy", ref: { to: "a" } }, { t: "z", seq: "표" }]),
    [{ t: "가" }, { t: O, ref: { to: "a" } }, { t: O, ref: { to: "a" } }, { t: O, seq: "표" }]);
  eq("필드 - 가리킬 곳 없는 ref · 글 아닌 seq 는 필드가 아니다(OBJ 글자 지움)", T.normalize([{ t: O, ref: {} }, { t: O + "가", ref: "x" }, { t: O, seq: 3 }]), [{ t: "가" }]);
  eq("필드 - 한 조각에 필드 하나(그림 > 참조 > 캡션)", T.normalize([{ t: O, img: { src: "a.png" }, ref: { to: "a" }, seq: "그림" }, { t: O, ref: { to: "a" }, seq: "그림" }]),
    [{ t: O, img: { src: "a.png" } }, { t: O, ref: { to: "a" } }]);
  eq("필드 - 뒤에서 치면 필드가 번지지 않고 앞 글 서식", T.insertText(F, 6, "!"), [{ t: "보라 " }, { t: O, ref: { to: "a" } }, { t: O, ref: { to: "a" } }, { t: O, b: true, seq: "그림" }, { t: "!끝" }]);
  eq("필드 - 굵게를 걸 수 있다 · ref 는 서식으로 걸지 않는다", [T.setMark(F, 4, 5, "b", true)[2], T.setMark(F, 0, 2, "ref", { to: "x" })], [{ t: O, b: true, ref: { to: "a" } }, T.normalize(F)]);
  eq("필드 - 서식 지우기에 남는다", T.clearMarks(F, 0, 8), [{ t: "보라 " }, { t: O, ref: { to: "a" } }, { t: O, ref: { to: "a" } }, { t: O, seq: "그림" }, { t: "끝" }]);
  eq("필드 - 슬라이드 표기에서는 뺀다", T.markupRuns(F), [{ t: "보라 끝" }]);
  // 각주 · 미주 글의 서식(Word 충실도 3-6) - fn 글과 같을 때만 · 글을 고치면(다르면) 서식은 떨어진다 · 치는 글로 번지지 않는다
  const FR = [{ t: "굵게", b: true }, { t: " 보통 " }, { t: "링크", link: "https://x.y" }];
  eq("각주 서식 - 글이 같으면 남는다", T.normalize([{ t: "가", fn: "굵게 보통 링크", fnr: FR }])[0].fnr, FR);
  eq("각주 서식 - 글이 다르면 · fn 이 없으면 뗀다", [T.normalize([{ t: "가", fn: "다른 글", fnr: FR }])[0].fnr, T.normalize([{ t: "가", fnr: FR }])[0].fnr], [undefined, undefined]);
  eq("각주 서식 - setMark 로 fn 을 바꾸면 서식이 떨어진다", T.setMark([{ t: "가", fn: "굵게 보통 링크", fnr: FR }], 0, 1, "fn", "새 글"), [{ t: "가", fn: "새 글" }]);
  eq("각주 서식 - 끝에서 친 글로 번지지 않는다", T.insertText([{ t: "가", fn: "굵게 보통 링크", fnr: FR }], 1, "나"), [{ t: "가", fn: "굵게 보통 링크", fnr: FR }, { t: "나" }]);
  eq("각주 서식 - 허용 서식만(noteRuns)", T.noteRuns([{ t: "가", b: true, font: "x", fn: "y" }, { t: "" }]), [{ t: "가", b: true }]);
  eq("문단 나누기 - 책갈피(bm)는 앞 문단에만", T.splitBlock({ id: "p", type: "p", bm: "가", runs: [{ t: "가나" }] }, 1, "q").map((b) => b.bm || null), ["가", null]);
}
n++;
console.log(fails ? `\n실패 ${fails}` : `\n전부 통과 (${n}사례)`);
process.exit(fails ? 1 : 0);
