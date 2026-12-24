// 큰 시트의 실행 취소 기록 조각 공유(0.26.75) - NexaDoc.history 의 split · unsplit + NexaDoc.sheetPieces 계산 시험(DOM 없음)
// node studio/tests/nexa_history_share_check.js
const path = require("path");
const v8 = require("v8"), vm = require("vm");
const D = require(path.join(__dirname, "..", "nexa-doc.js"));
const M = require(path.join(__dirname, "..", "nexa-merge.js"));
const P = D.sheetPieces;
let fail = 0, n = 0;
const J = JSON.stringify;
const eq = (name, got, want) => { n++; const ok = J(got) === J(want); if (!ok) fail++; console.log(`${ok ? "PASS" : "FAIL"} ${name}${ok ? "" : " :: " + J(got).slice(0, 300) + " ≠ " + J(want).slice(0, 300)}`); };
const ok = (name, cond, info) => { n++; if (!cond) fail++; console.log(`${cond ? "PASS" : "FAIL"} ${name}${info ? " · " + info : ""}`); };
const merge3 = M.merge3 || (globalThis.NexaMerge && globalThis.NexaMerge.merge3);
const MIN = 20000;  // sheet.js UNDO_SPLIT_CELLS 와 같은 값

// 결정적 난수(시험이 매번 같게)
let seed = 12345;
const rnd = () => { seed = (seed * 1103515245 + 12345) & 0x7fffffff; return seed / 0x7fffffff; };
const ri = (k) => Math.floor(rnd() * k);
const col = (c) => { let s = ""; c++; while (c > 0) { const m = (c - 1) % 26; s = String.fromCharCode(65 + m) + s; c = Math.floor((c - 1) / 26); } return s; };
const key = (r, c) => col(c) + (r + 1);
function cell(r, c) {
  const x = ri(4);
  if (x === 0) return { v: r * 100 + c };
  if (x === 1) return { v: "작업 " + r + "-" + c + " 설명 글", s: { b: true } };
  if (x === 2) return { f: "=SUM(" + key(r, 0) + ":" + key(r, c) + ")", v: ri(1000) };
  return { v: "항목" + ri(50), s: { fill: "#eef", al: "c" } };
}
/** 큰 덱 - 탭 tabs 개 · 탭마다 rows × cols 칸(칸 키 = 시트와 같은 A1 꼴) */
function bigDeck(tabs, rows, cols) {
  const sheets = [];
  for (let t = 0; t < tabs; t++) {
    const cells = {};
    for (let r = 0; r < rows; r++) for (let c = 0; c < cols; c++) cells[key(r, c)] = cell(r, c);
    sheets.push({ id: "t" + t, name: "탭" + t, rows: rows + 10, cols: cols + 2, cells, colW: { A: 120 }, merges: [] });
  }
  return { title: "큰 WBS", kind: "sheet", theme: "default", sheets, updated: "2026-12-25" };
}
const ident = (d) => J(P.unsplit(P.split(d, 0).map((x) => JSON.parse(J(x.v))))) === J(d);

// ① split / unsplit 동일성
{
  let all = true, untouched = true;
  for (let i = 0; i < 25; i++) {
    const d = bigDeck(1 + ri(3), 5 + ri(40), 1 + ri(12));
    if (i % 3 === 0) d.sheets[0].cells["7"] = { v: 1 };  // 숫자처럼 보이는 키(객체 키 차례 규칙 - 정수 키가 앞으로)
    if (i % 4 === 0) d.sheets.push({ id: "nc", name: "칸 없음" });  // cells 없는 탭
    if (i % 5 === 0) d.sheets.push({ id: "e", cells: {}, name: "빈 탭" });
    if (i % 6 === 0) { delete d.sheets[0].id; }
    if (i % 7 === 0 && d.sheets.length > 1) d.sheets[1].id = d.sheets[d.sheets.length - 1].id || "t0";  // 겹친 id
    const before = J(d), cref = d.sheets[0].cells;
    if (!ident(d)) all = false;
    if (J(d) !== before || d.sheets[0].cells !== cref) untouched = false;
  }
  ok("① 무작위 덱 25개 - unsplit(split) 의 JSON 이 원본과 같다(탭 · 칸 키 차례 · cells 없는 탭 · 빈 cells · id 없음 · 겹친 id · 숫자 키)", all);
  ok("① split 은 원본을 바꾸지 않는다", untouched);
  const odd = { a: 1, sheets: [{ cells: { "10": { v: 1 }, B2: { v: 2 }, "2": { v: 3 }, ["__proto__"]: { v: 4 } }, z: 1 }], b: 2 };
  const q = JSON.parse(J({ x: 1 }).replace("}", ',"__proto__":{"v":5}}'));  // JSON.parse 가 만든 자기 키 __proto__
  odd.sheets[0].cells = JSON.parse('{"10":{"v":1},"B2":{"v":2},"2":{"v":3},"__proto__":{"v":4}}');
  ok("① __proto__ · 정수 키가 섞인 칸 · 탭 키 차례(cells 가 가운데)", ident(odd) && ident({ ...q, sheets: [] }), J(P.unsplit(P.split(odd, 0).map((x) => JSON.parse(J(x.v))))));
  eq("① 작은 덱(칸 합 < 20000) · 꼴이 낯선 덱은 null", [P.split(bigDeck(2, 50, 10), MIN), P.split({ sheets: [{ cells: [] }] }, 0), P.split({ slides: [] }, 0), P.split(null, 0)], [null, null, null, null]);
  const pc = P.split(bigDeck(1, 100, 10), 0), ks = pc.map((x) => x.k);
  ok("① 조각 키 - deck · t:<id> · c:<id>:<첫 칸> · 겹치지 않음", ks[0] === "deck" && ks[1] === "t:t0" && ks[2] === "c:t0:A1" && new Set(ks).size === ks.length, `조각 ${ks.length}개`);
}

/** 시험용 편집기 - 시트와 같은 꼴(split · unsplit) */
function make(deck, over = {}) {
  const S = { undo: [], redo: [], deck };
  const H = D.history({
    state: S, json: () => J(S.deck), max: over.max || 150, merge3,
    split: over.nosplit ? undefined : () => P.split(S.deck, MIN), unsplit: (vs) => P.unsplit(vs),
    apply: (d) => { S.deck = d; },
  });
  return { S, H };
}
/** 이웃 항목 사이 키가 같고 글이 같은 조각 비율(같은 참조 - 만들 때 같은 글이면 옛 문자열을 넣는다) */
function shareStats(list) {
  let same = 0, tot = 0;
  for (let i = 1; i < list.length; i++) {
    const a = list[i - 1], b = list[i], m = new Map(a.k.map((k, j) => [k, a.p[j]]));
    for (let j = 0; j < b.k.length; j++) { tot++; if (m.get(b.k[j]) === b.p[j]) same++; }
  }
  return same / tot;
}
const gc = (() => { v8.setFlagsFromString("--expose-gc"); return vm.runInNewContext("gc"); })();
const heap = () => { gc(); gc(); return process.memoryUsage().heapUsed; };

// ② ③ 큰 덱 - 칸 하나 값 바꾸기 50번
{
  const t = make(bigDeck(3, 1000, 12));  // 칸 36,000
  const first = J(t.S.deck), sz = first.length;
  const t0 = Date.now(); const p1 = P.split(t.S.deck, MIN).map((x) => J(x.v)); const tSplit = Date.now() - t0;
  const t1 = Date.now(); J(t.S.deck); const tJson = Date.now() - t1;
  const h0 = heap();
  for (let i = 0; i < 50; i++) { t.H.push(); t.S.deck.sheets[i % 3].cells[key(ri(1000), ri(12))].v = "고침" + i; }
  const h1 = heap();
  const last = J(t.S.deck);
  const packs = t.S.undo.every((e) => e && typeof e === "object" && Array.isArray(e.p) && Array.isArray(e.k));
  const ratio = shareStats(t.S.undo);
  const uniq = new Set(); for (const e of t.S.undo) for (const s of e.p) uniq.add(s);
  let chars = 0; for (const s of uniq) chars += s.length;
  const charRatio = chars / (sz * 50);
  ok("② 칸 3.6만 덱 · 50번 고침 - 기록 50개 · 모두 조각 묶음", t.S.undo.length === 50 && packs, `조각 ${p1.length}개 · 덱 ${sz.toLocaleString()}자`);
  ok("② 이웃 항목 사이 같은 조각 비율 ≥ 95%", ratio >= 0.95, `${(ratio * 100).toFixed(2)}%`);
  ok("② 서로 다른 조각 글자 수 합 < 문자열 50개의 5%", charRatio < 0.05, `${(charRatio * 100).toFixed(2)}% (${chars.toLocaleString()} / ${(sz * 50).toLocaleString()})`);
  console.log(`INFO split+조각 stringify ${tSplit}ms · 통짜 stringify ${tJson}ms · 50단계 힙 증가 ${((h1 - h0) / 1048576).toFixed(1)}MB`);
  // 비교 - 조각 없이(전 방식)
  const u = make(bigDeck(3, 1000, 12), { nosplit: true }); const g0 = heap();
  for (let i = 0; i < 50; i++) { u.H.push(); u.S.deck.sheets[i % 3].cells[key(ri(1000), ri(12))].v = "고침" + i; }
  const g1 = heap();
  console.log(`INFO 전 방식(통짜 문자열) 50단계 힙 증가 ${((g1 - g0) / 1048576).toFixed(1)}MB`);
  ok("② 힙 증가가 전 방식의 20% 미만", (h1 - h0) < (g1 - g0) * 0.2, `${((h1 - h0) / 1048576).toFixed(1)}MB vs ${((g1 - g0) / 1048576).toFixed(1)}MB`);
  for (let i = 0; i < 50; i++) t.H.undo();
  ok("③ 되돌리기 50번 → 처음 덱과 같다", J(t.S.deck) === first && t.S.undo.length === 0 && t.S.redo.length === 50);
  for (let i = 0; i < 50; i++) t.H.redo();
  ok("③ 다시 실행 50번 → 마지막 덱과 같다", J(t.S.deck) === last && t.S.undo.length === 50 && t.S.redo.length === 0);
}

// ④ 지우기 · 새 칸 · 탭 추가/삭제 · 행 삽입(모든 주소가 바뀜) 섞기
{
  const t = make(bigDeck(3, 1000, 12));  // 탭 하나를 지워도 칸 2.4만(조각 묶음 그대로)
  const snaps = [J(t.S.deck)];
  const ops = [
    (d) => { delete d.sheets[0].cells["C10"]; },
    (d) => { d.sheets[1].cells["Z5000"] = { v: "새 칸" }; },
    (d) => { d.sheets.push({ id: "t9", name: "새 탭", cells: { A1: { v: 1 } } }); },
    (d) => { d.sheets[0].cells["B7"] = { f: "=A1*2", v: 3 }; },
    (d) => { const c = d.sheets[0].cells, o = {}; for (const k of Object.keys(c)) { const m = /^([A-Z]+)(\d+)$/.exec(k); o[m[1] + (+m[2] + 1)] = c[k]; } d.sheets[0].cells = o; },  // 행 삽입
    (d) => { d.sheets.splice(1, 1); },
    (d) => { delete d.sheets[0].cells["A2"]; d.sheets[0].cells["A2"] = { v: "다시" }; },  // 지웠다 다시 - 키가 끝으로
    (d) => { d.sheets[0].name = "이름 바꿈"; },
  ];
  for (const f of ops) { t.H.push(); f(t.S.deck); snaps.push(J(t.S.deck)); }
  let good = t.S.undo.every((e) => Array.isArray(e.p));
  for (let i = ops.length - 1; i >= 0; i--) { t.H.undo(); if (J(t.S.deck) !== snaps[i]) good = false; }
  for (let i = 1; i <= ops.length; i++) { t.H.redo(); if (J(t.S.deck) !== snaps[i]) good = false; }
  t.H.undo(); t.H.undo(); t.H.push(); t.S.deck.sheets[0].cells["A1"] = { v: "갈래" }; const br = J(t.S.deck); t.H.undo();
  const back = J(t.S.deck) === snaps[ops.length - 2]; t.H.redo();
  ok("④ 섞은 편집 8번 - 되돌리기 · 다시 실행 단계마다 그때의 덱과 같다 · 갈래 편집도 왕복", good && back && J(t.S.deck) === br);
}

// ⑤ 작은 덱 - 항목은 전처럼 문자열
{
  const t = make(bigDeck(2, 50, 10)); const b0 = J(t.S.deck);
  t.H.push(); t.S.deck.sheets[0].cells.A1.v = "x"; t.H.undo();
  eq("⑤ 작은 덱(칸 1,000) - 항목 = 문서 JSON 문자열(전과 같다)", [typeof t.S.undo[0], typeof t.S.redo[0], t.S.redo[0] !== undefined && J(t.S.deck) === b0], ["undefined", "string", true]);
  const u = make(bigDeck(2, 50, 10)); const c0 = J(u.S.deck); u.H.push(); eq("⑤ 작은 덱 push - 문자열 그대로", [typeof u.S.undo[0], u.S.undo[0] === c0], ["string", true]);
}

// ⑥ 봉인 · revive · drop · reset
{
  /** 내 편집 둘 → 봉인 → 밖의 변경 → 되돌리기 두 번 · 다시 실행 하나. 조각 묶음 쪽과 전 방식(통짜 문자열) 쪽의 결과가 같아야 한다 */
  const run = (nosplit) => {
    seed = 777; const d0 = bigDeck(2, 1000, 12); d0.kind = "sheet";
    const t = make(d0, { nosplit }); const c = () => t.S.deck.sheets[0].cells;
    t.H.push(); c().A1 = { v: "내 것" }; t.H.push(); c().B1 = { v: "내 것 2" };
    t.H.seal(J(t.S.deck));
    const sealed = nosplit || (t.S.undo.every((e) => e.a !== undefined && Array.isArray(e.b.p)) && t.S.undo[0].a === t.S.undo[1].b);
    c().C1 = { v: "남" };  // 밖의 변경
    t.H.undo(); const s1 = J(t.S.deck); t.H.undo(); const s2 = J(t.S.deck); t.H.redo(); const s3 = J(t.S.deck);
    return { sealed, s: [s1, s2, s3], c1: JSON.parse(s2).sheets[0].cells.C1 };
  };
  const a = run(false), b = run(true);
  ok("⑥ 봉인 - 조각 묶음 항목도 봉인(a = 다음 항목 본문 참조) · 되돌리기 · 다시 실행 결과가 전 방식과 같다 · 남의 변경은 남는다", a.sealed && J(a.s) === J(b.s) && a.c1 !== undefined && J(a.c1) === J(b.c1), `C1 = ${J(a.c1)} (시트 병합은 값만 있는 칸을 값으로 줄인다)`);
  const u = make(bigDeck(2, 1000, 12)); const mine = J(u.S.deck); u.S.deck = JSON.parse(mine); u.S.deck.sheets[1].cells.A1 = { v: "밖" };
  const r = u.H.revive(mine); const ty = typeof u.S.undo[0]; u.H.undo();
  ok("⑥ revive - 버린 내 문서(문자열 항목)로 Ctrl+Z 한 번 · 섞인 스택", r && ty === "string" && J(u.S.deck) === mine && Array.isArray(u.S.redo[0].p));
  u.H.redo(); u.H.push(); const dl = u.H.drop(); u.H.reset();
  eq("⑥ drop · reset", [Array.isArray(dl.p), u.S.undo.length, u.S.redo.length], [true, 0, 0]);
}

// ⑦ 한도
{
  const t = make(bigDeck(2, 1000, 12));
  for (let i = 0; i < 160; i++) { t.H.push(); t.S.deck.sheets[0].cells.A1 = { v: i }; }
  eq("⑦ 한도 150 - 넘으면 오래된 것부터 버린다", [t.S.undo.length, JSON.parse(t.S.undo[0].p[t.S.undo[0].k.indexOf("c:t0:A1")]).A1.v], [150, 9]);
}

console.log(`RESULT ${fail ? "FAIL" : "PASS"} ${n - fail}/${n}`);
process.exit(fail ? 1 : 0);
