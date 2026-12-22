// 탭 이름 바꾸기(sheet.js renameRefs) - 칸 수식뿐 아니라 수식을 담는 다른 자리(조건부 서식 · 유효성 · 이름 정의 · 차트 범위 · 칸 링크)의 '옛 이름!' 참조도 새 이름으로.
// 화면 · 서버 없이 sheet.js 원문에서 함수를 떼어 node 로(sheet_cells_check.js 와 같은 방식).
// node studio/tests/sheet_tab_rename_check.js
const fs = require("fs"), path = require("path"), dir = path.join(__dirname, "..");
let n = 0, bad = 0;
const J = JSON.stringify;
const eq = (name, got, want) => { n++; const ok = J(got) === J(want); if (!ok) bad++; console.log(`${ok ? "PASS" : "FAIL"} ${name}${ok ? "" : " :: " + J(got) + " ≠ " + J(want)}`); };
const src = fs.readFileSync(path.join(dir, "sheet.js"), "utf8");
function fnOf(name) {
  const i = src.indexOf("  function " + name + "("); if (i < 0) throw new Error("없음 " + name);
  let d = 0, j = src.indexOf("{", i);
  for (; j < src.length; j++) { if (src[j] === "{") d++; else if (src[j] === "}") { d--; if (!d) break; } }
  return src.slice(i, j + 1);
}
const block = (start, stop) => { const i = src.indexOf(start); const j = src.indexOf(stop, i); if (i < 0 || j < 0) throw new Error("없음 " + start); return src.slice(i, j + stop.length); };
const R = new Function(`${block("const REF_TOK = new RegExp([", '"uiy");')}\n${fnOf("renameRefs")}\nreturn renameRefs;`)();
const run = (deck, old, nw) => { const d = JSON.parse(J(deck)); R(d, old, nw); return d; };

// 칸 수식 - 옛 동작 유지 + 열 전체 · 넘친 범위 · 대소문자 무시 · 다른 탭 참조는 그대로
{
  const d = run({ sheets: [{ id: "t1", name: "A", cells: { A1: { f: "=B!$A$1+b!A2+C!A1" }, A2: { f: "=SUM(B!A:A)+B!H2#" }, A3: { f: '="B!A1"&B!A1' }, A4: 5 } }, { id: "t2", name: "B", cells: {} }, { id: "t3", name: "C", cells: {} }] }, "B", "새B");
  eq("칸 수식 - B!/b! 는 새 이름 · C! 는 그대로", d.sheets[0].cells.A1.f, "=새B!$A$1+새B!A2+C!A1");
  eq("칸 수식 - 열 전체 · 넘친 범위", d.sheets[0].cells.A2.f, "=SUM(새B!A:A)+새B!H2#");
  eq("칸 수식 - 글자 안의 B!A1 은 그대로", d.sheets[0].cells.A3.f, '="B!A1"&새B!A1');
  eq("값 칸은 그대로", d.sheets[0].cells.A4, 5);
}
// 따옴표가 필요한 이름 · 이름 안의 작은따옴표 · 따옴표로 적힌 옛 이름
{
  const deck = { sheets: [{ id: "t1", name: "A", cells: { A1: { f: "='옛 이름'!A1*2" }, A2: { f: "='옛 이름'!A1:B2" } } }, { id: "t2", name: "옛 이름", cells: {} }] };
  eq("새 이름에 빈칸 → '…'", run(deck, "옛 이름", "새 이름").sheets[0].cells.A1.f, "='새 이름'!A1*2");
  eq("새 이름에 ' → ''", run(deck, "옛 이름", "철수's").sheets[0].cells.A2.f, "='철수''s'!A1:B2");
  eq("따옴표 없어도 되는 이름 → 따옴표 없이", run(deck, "옛 이름", "Data_1").sheets[0].cells.A1.f, "=Data_1!A1*2");
  const d2 = run({ sheets: [{ id: "t1", name: "A", cells: { A1: { f: "='a''b'!C3" } } }, { id: "t2", name: "a'b", cells: {} }] }, "a'b", "X");
  eq("옛 이름에 ' (''로 적힘) → 새 이름", d2.sheets[0].cells.A1.f, "=X!C3");
}
// 수식을 담는 다른 자리
{
  const deck = {
    names: { 합계: "B!$A$1:$A$9", 표준: "=B!$C$1", 남: "C!A1" },
    sheets: [
      { id: "t1", name: "A", cells: { A1: { v: "가기", link: "#B!A1" }, A2: { v: "가기", link: "#'B'!$C$3" }, A3: { v: "밖", link: "https://example.com/B!A1" }, A4: { v: "같은 탭", link: "#A1" } },
        conds: [{ range: "A1:A9", type: "formula", value: "=B!$A$1>5", fill: "#FF0000" }, { range: "A1:A9", type: "gt", value: 3 }, { range: "B1", type: "text", value: "B!A1" }],
        validations: [{ range: "C1:C9", type: "list", source: "B!$A$1:$A$5" }, { range: "D1", type: "whole", op: "between", v1: "=B!A1", v2: 10 }, { range: "E1", type: "list", list: ["B!A1"] }, { range: "F1", type: "custom", v1: "=AND(F1>0,F1<B!$Z$1)" }],
        names: { 탭이름: "=B!A1" },
        drawings: [{ type: "chart", id: "chart1", range: "B!A1:D6" }, { type: "chart", id: "chart2", range: "A1:B3" }, { type: "pic", id: "p1", range: "B!A1" }] },
      { id: "t2", name: "B", cells: {} }, { id: "t3", name: "C", cells: {} }] };
  const d = run(deck, "B", "자료 1"), s = d.sheets[0];
  eq("이름 정의 - 문서 names (= 있음/없음 그대로)", d.names, { 합계: "'자료 1'!$A$1:$A$9", 표준: "='자료 1'!$C$1", 남: "C!A1" });
  eq("이름 정의 - 탭 names", s.names, { 탭이름: "='자료 1'!A1" });
  eq("칸 링크 - #탭!A1 · #'탭'!A1 은 새 이름 · 바깥 주소 · 같은 탭은 그대로", [s.cells.A1.link, s.cells.A2.link, s.cells.A3.link, s.cells.A4.link], ["#'자료 1'!A1", "#'자료 1'!$C$3", "https://example.com/B!A1", "#A1"]);
  eq("조건부 서식 - 수식 규칙만(값 · 글자 규칙은 그대로)", s.conds.map((c) => c.value), ["='자료 1'!$A$1>5", 3, "B!A1"]);
  eq("유효성 - 목록 원본 · 값(수식) · 사용자 수식 · 직접 적은 목록은 그대로", [s.validations[0].source, s.validations[1].v1, s.validations[1].v2, s.validations[2].list, s.validations[3].v1], ["'자료 1'!$A$1:$A$5", "='자료 1'!A1", 10, ["B!A1"], "=AND(F1>0,F1<'자료 1'!$Z$1)"]);
  eq("유효성 - 없던 필드를 만들지 않는다", Object.keys(s.validations[0]), ["range", "type", "source"]);
  eq("차트 데이터 범위만(다른 그림은 그대로)", s.drawings.map((x) => x.range), ["'자료 1'!A1:D6", "A1:B3", "B!A1"]);
  eq("다른 탭 이름이 든 것은 그대로", d.names.남, "C!A1");
}
// 읽지 못하는 수식은 그대로
eq("읽지 못하는 수식 - 그대로", run({ sheets: [{ id: "t1", name: "A", cells: { A1: { f: "=B!A1+{1;2}" } } }] }, "B", "Z").sheets[0].cells.A1.f, "=B!A1+{1;2}");
// 배선 - 이름 바꾸기가 renameRefs 를 mutate 안에서 부른다(스냅숏 = 되돌리기 한 번에)
eq("배선 - renameTab → mutate(() => { sh.name = v; renameRefs(S.deck, old, v); })", /mutate\(\(\) => \{ sh\.name = v; renameRefs\(S\.deck, old, v\); \}\)/.test(fnOf("renameTab")), true);
console.log(`${bad ? "실패" : "통과"} ${n - bad}/${n}`);
if (bad) process.exit(1);
