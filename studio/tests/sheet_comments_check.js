// 시트 댓글(셀 키 cm) 검사 - sheetcmt.js 순수 규칙(셀 ↔ 스레드 · 저장 · 메모 → 댓글 · 복사 때 복제 안 함 · 탭 복제 id) +
// sheet.js 원문에서 뗀 붙여넣기(pasteText - 복사 · 잘라 붙이기 · 채우기) · 골라 붙여넣기(spCell)의 댓글 규칙. 화면 · 서버 없음.   node studio/tests/sheet_comments_check.js
"use strict";
const fs = require("fs"), path = require("path"), dir = path.join(__dirname, "..");
let n = 0, bad = 0;
const ok = (name, c, info) => { n++; if (!c) bad++; console.log(`${c ? "PASS" : "FAIL"} ${name}${c ? "" : " :: " + JSON.stringify(info === undefined ? "" : info).slice(0, 400)}`); };
require(path.join(dir, "sheetcmt.js"));
const SC = globalThis.NexaSheetCmt;
const J = (o) => JSON.stringify(o);

// ---------------------------------------------------------------- 순수 규칙
const T1 = { id: "c1", author: "김", at: "2026-12-18T01:00:00.000Z", text: "첫 글", replies: [{ id: "r1", author: "Lee", at: "2026-12-18T02:00:00.000Z", text: "답" }] };
{
  const sh = { id: "t01", cells: { A1: 5, B3: { v: 1, cm: T1 }, C10: { cm: { id: "c2", author: "Lee", at: "x", text: "둘", resolved: true } }, B2: { v: 2, note: "메모" } } };
  const l = SC.threads(sh);
  ok("threads - cm 있는 칸만 · anchor {sheet, ref} · 위→아래 순", l.length === 2 && l[0].anchor.ref === "B3" && l[0].anchor.sheet === "t01" && l[1].anchor.ref === "C10" && l[0].replies.length === 1, l);
  ok("threads - 셀을 고치지 않는다", !("anchor" in sh.cells.B3.cm));
  // 저장 - 새 스레드 · 지운 스레드 · 바뀐 글
  const next = [{ ...l[0], text: "고친 첫 글", anchor: { sheet: "t01", ref: "B3" } }, { id: "c3", author: "박", at: "y", text: "새", anchor: { sheet: "t01", ref: "A1" } }];
  SC.save(sh, next);
  ok("save - 고친 글 · anchor 는 셀에 넣지 않는다", sh.cells.B3.cm.text === "고친 첫 글" && !("anchor" in sh.cells.B3.cm) && sh.cells.B3.v === 1);
  ok("save - 값만 있던 칸에 새 스레드 → 객체", J(sh.cells.A1) === J({ v: 5, cm: { id: "c3", author: "박", at: "y", text: "새" } }), sh.cells.A1);
  ok("save - 없어진 스레드의 칸은 cm 만 지운다(빈 칸이면 칸째)", !("C10" in sh.cells));
  ok("save - 메모 칸은 그대로", sh.cells.B2.note === "메모");
  SC.save(sh, []);
  ok("save - 다 지우면 값만 남은 칸은 값 그대로", sh.cells.A1 === 5 && J(sh.cells.B3) === J({ v: 1 }) || sh.cells.B3 === 1, [sh.cells.A1, sh.cells.B3]);
  SC.save(sh, [{ id: "x", author: "a", at: "", text: "다른 탭", anchor: { sheet: "t99", ref: "A1" } }, { id: "y", author: "a", at: "", text: "틀린 주소", anchor: { sheet: "t01", ref: "1A" } }]);
  ok("save - 다른 탭 · 잘못된 주소는 버린다", !SC.cmOf(sh.cells.A1) && !Object.values(sh.cells).some((c) => SC.cmOf(c)));
  SC.save(sh, [{ id: "p", author: "a", at: "1", text: "앞", anchor: { sheet: "t01", ref: "D1" } }, { id: "q", author: "b", at: "2", text: "뒤", anchor: { sheet: "t01", ref: "D1" } }]);
  ok("save - 한 칸에 둘이면 뒤의 것은 답글로(글을 잃지 않는다)", sh.cells.D1.cm.id === "p" && sh.cells.D1.cm.replies.length === 1 && sh.cells.D1.cm.replies[0].text === "뒤");
}
{
  ok("strip - 복사한 칸의 cm 을 뺀다", J(SC.strip({ v: 1, b: true, cm: T1 })) === J({ v: 1, b: true }) && SC.strip({ v: 3, cm: T1 }) === 3 && SC.strip({ cm: T1 }) === null && SC.strip(7) === 7 && SC.strip(null) === null);
  ok("carry - 복사: 원본 cm 은 빼고 자리의 cm 은 남긴다", J(SC.carry({ v: 1, cm: { id: "src" } }, { v: 9, cm: T1 }, false)) === J({ v: 1, cm: T1 }));
  ok("carry - 복사: 자리에 cm 이 없으면 원본 것을 빼기만", SC.carry({ v: 1, cm: T1 }, { v: 9 }, false) === 1);
  ok("carry - 잘라 붙이기: 원본 cm 을 옮긴다", J(SC.carry({ v: 1, cm: T1 }, { v: 9, cm: { id: "old" } }, true)) === J({ v: 1, cm: T1 }));
  ok("carry - 빈 원본을 붙여도 자리의 cm 은 남는다", J(SC.carry(null, { v: 9, cm: T1 }, false)) === J({ cm: T1 }) && SC.carry(null, 5, false) === null);
  ok("carry - 자리 cm 을 남기면 붙는 메모는 뺀다(한 칸에 함께 두지 않는다)", J(SC.carry({ v: 1, note: "n" }, { cm: T1 }, false)) === J({ v: 1, cm: T1 }));
  const r = SC.fromNote({ v: 2, b: true, note: "  옛 메모  " }, { id: "cN", author: "김", at: "2026-12-18T00:00:00Z" });
  ok("fromNote - 메모 → 첫 글 · 메모 지움 · 서식 그대로", J(r.cell) === J({ v: 2, b: true, cm: { id: "cN", author: "김", at: "2026-12-18T00:00:00Z", text: "옛 메모" } }) && r.thread.id === "cN", r);
  ok("fromNote - 메모 없는 칸은 null", SC.fromNote({ v: 1 }, { id: "x" }) === null && SC.fromNote(null, { id: "x" }) === null);
  const dup = { id: "t02", cells: { A1: { cm: JSON.parse(J(T1)) } } }; let k = 0;
  SC.reid(dup, () => "n" + (++k));
  ok("reid - 탭 복제의 스레드 · 답글 id 새로", dup.cells.A1.cm.id === "n1" && dup.cells.A1.cm.replies[0].id === "n2" && T1.id === "c1");
  ok("order - 위→아래 · 왼→오른", SC.order("B3") < SC.order("A4") && SC.order("A4") < SC.order("C4") && SC.order("x") === null);
  ok("tip - 한 줄 요약", SC.tip(T1) === "김: 첫 글 (+1)");
  const R = { left: 100, top: 50, right: 180, bottom: 70 };
  ok("markHit - 오른쪽 위 12px 안(모서리 · 경계 포함)", SC.markHit(R, 179, 51, 12) && SC.markHit(R, 168, 62, 12) && SC.markHit(R, 180, 50, 12));
  ok("markHit - 밖은 보통 칸 선택(왼쪽 · 아래 · 칸 밖)", !SC.markHit(R, 167, 51, 12) && !SC.markHit(R, 179, 63, 12) && !SC.markHit(R, 181, 51, 12) && !SC.markHit(R, 179, 49, 12) && !SC.markHit(null, 1, 1, 12));
  ok("markHit - 배율 2 면 24px", SC.markHit(R, 157, 73 - 4, 24) && !SC.markHit(R, 155, 51, 24));
}

// ---------------------------------------------------------------- sheet.js 원문에서 뗀 붙여넣기 · 골라 붙여넣기
function fnOf(src, name) {
  const i = src.indexOf("  function " + name + "("); if (i < 0) throw new Error("없음 " + name);
  let d = 0, j = src.indexOf("{", i);
  for (; j < src.length; j++) { if (src[j] === "{") d++; else if (src[j] === "}") { d--; if (!d) break; } }
  return src.slice(i, j + 1);
}
{
  const src = fs.readFileSync(path.join(dir, "sheet.js"), "utf8");
  const a = src.indexOf("  const colName = "), b = src.indexOf("\n", src.indexOf("  const inRange = "));
  const lineOf = (name) => { const i = src.indexOf("  const " + name + " = "); return src.slice(i, src.indexOf("\n", i)); };
  const code = `
    ${src.slice(a, b)}
    ${lineOf("cellObj")}
    ${fnOf(src, "putCell")}
    ${lineOf("merges")}
    const SC = NexaSheetCmt, clone = (o) => JSON.parse(JSON.stringify(o));
    function eachCell(g, fn) { for (let r = g.r1; r <= g.r2; r++) for (let c = g.c1; c <= g.c2; c++) fn(r, c, key(r, c)); }
    const shiftFormula = (f) => f, growSize = () => {}, cutFollow = () => {}, setInput = (sh, k, t) => { sh.cells[k] = t; }, lockedIn = () => false;  // 시트 보호(잠긴 칸)는 이 검사 밖
    const parseTsv = (t) => t.split("\\n").map((l) => l.split("\\t"));
    const sh = { id: "t01", cells: {} }, S = { deck: { sheets: [sh] }, clip: null, sel: { r1: 0, c1: 0, r2: 0, c2: 0 }, cur: null, anchor: null };
    const sheet = () => sh, mutate = (fn) => fn();
    ${src.slice(src.indexOf("  const SP_MODES = "), src.indexOf("\n", src.indexOf("  const SP_MODES = ")))}
    ${fnOf(src, "pasteText")}
    ${fnOf(src, "spCell")}
    return { sh, S, pasteText, spCell };`;
  const mk = () => new Function("NexaSheetCmt", code)(SC);
  const clipOf = (A, g, cut) => {  // copyRange 와 같은 꼴(셀째 복제)
    const cells = [], rows = [];
    for (let r = g.r1; r <= g.r2; r++) { const cl = [], ln = []; for (let c = g.c1; c <= g.c2; c++) { const k = String.fromCharCode(65 + c) + (r + 1); cl.push(A.sh.cells[k] == null ? null : JSON.parse(J(A.sh.cells[k]))); ln.push("x"); } cells.push(cl); rows.push(ln.join("\t")); }
    A.S.clip = { tsv: rows.join("\r\n"), cells, g: { ...g }, ti: "t01", show: true, cut: !!cut, merges: [] };
    return A.S.clip.tsv;
  };
  let A = mk();
  A.sh.cells = { A1: { v: 1, cm: T1 }, C1: { v: 3, cm: { id: "keep", author: "k", at: "", text: "자리" } } };
  let t = clipOf(A, { r1: 0, c1: 0, r2: 0, c2: 0 }, false);
  A.S.sel = { r1: 1, c1: 0, r2: 1, c2: 0 }; A.pasteText(t);
  ok("복사 붙여넣기 - 값은 오고 댓글은 복제하지 않는다", A.sh.cells.A2 === 1 && SC.cmOf(A.sh.cells.A1).id === "c1", A.sh.cells);
  A.S.clip = { ...A.S.clip }; A.S.sel = { r1: 0, c1: 2, r2: 0, c2: 2 }; A.pasteText(t);
  ok("복사 붙여넣기 - 붙일 자리의 댓글은 남는다", J(A.sh.cells.C1) === J({ v: 1, cm: { id: "keep", author: "k", at: "", text: "자리" } }), A.sh.cells.C1);
  A.S.clip = { ...A.S.clip }; A.S.sel = { r1: 3, c1: 0, r2: 5, c2: 0 }; A.pasteText(t);
  ok("채우기(한 칸 → 여러 칸) - 댓글 복제 없음", A.sh.cells.A4 === 1 && A.sh.cells.A6 === 1);
  A = mk();
  A.sh.cells = { A1: { v: 1, cm: T1 }, A2: 2 };
  t = clipOf(A, { r1: 0, c1: 0, r2: 1, c2: 0 }, true);
  A.S.sel = { r1: 0, c1: 1, r2: 0, c2: 1 }; A.pasteText(t);
  ok("잘라 붙이기 - 댓글이 칸과 함께 옮겨 간다", SC.cmOf(A.sh.cells.B1) && SC.cmOf(A.sh.cells.B1).id === "c1" && !("A1" in A.sh.cells) && A.sh.cells.B2 === 2, A.sh.cells);
  A = mk();
  A.sh.cells = { A2: { v: 1, cm: T1 }, A3: 3 };
  t = clipOf(A, { r1: 1, c1: 0, r2: 2, c2: 0 }, true);
  A.S.sel = { r1: 0, c1: 0, r2: 0, c2: 0 }; A.pasteText(t);
  ok("잘라 붙이기(겹친 자리) - 옮긴 댓글이 옛 자리에 남지 않는다", SC.cmOf(A.sh.cells.A1) && !SC.cmOf(A.sh.cells.A2) && A.sh.cells.A2 === 3 && !("A3" in A.sh.cells), A.sh.cells);
  const cmT = { cm: { id: "t" } }, s = { v: 5, b: true, cm: { id: "src" } }, fx = (f) => f;
  ok("골라 붙여넣기 - 서식만: 원본 댓글 안 옴 · 자리 댓글 남음", J(A.spCell("fmt", { v: 1, ...cmT }, s, fx)) === J({ b: true, v: 1, cm: { id: "t" } }), A.spCell("fmt", { v: 1, ...cmT }, s, fx));
  ok("골라 붙여넣기 - 수식만 · 빈 칸 건너뛰기 · 행/열 바꿈", !("cm" in A.spCell("formula", { v: 1 }, s, fx)) && A.spCell("skip", { v: 1, ...cmT }, s, fx).cm.id === "t" && !("cm" in A.spCell("transpose", {}, s, fx)));
}
console.log(`\n${n - bad}/${n} 통과`);
process.exit(bad ? 1 : 0);
