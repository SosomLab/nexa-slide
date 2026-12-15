// 편집기 init 순서 정적 판정(DOM·서버 없음 - 파일 글만 읽는다) - node studio/tests/init_order_check.js
// PG-117 · PG-114: 문서를 읽은 뒤(loadDeck) 입력 리스너를 달기 전에 await 가 끼면, 서버가 느릴 때 "문서는 보이는데 입력이 안 먹는" 구간이 생긴다.
// 그래서 loadDeck 를 기다린 줄과 입력 리스너를 다는 줄 사이에 await 가 없어야 하고, 준비 끝 표지(body.dataset.ready)는 리스너 뒤 · init 안에 있어야 한다.
const fs = require("fs");
const path = require("path");
let fail = 0, n = 0;
const check = (name, ok, detail) => { n++; if (!ok) fail++; console.log(`${ok ? "PASS" : "FAIL"} ${name}${ok ? "" : " :: " + JSON.stringify(detail)}`); };

/** init 함수 본문(들여쓰기 2칸의 `async function init() {` 부터 같은 들여쓰기의 `}` 까지) */
function initBody(file) {
  const src = fs.readFileSync(path.join(__dirname, "..", file), "utf8").split("\n");
  const a = src.findIndex((l) => l.startsWith("  async function init() {"));
  if (a < 0) return null;
  const b = src.findIndex((l, i) => i > a && l === "  }");
  return b < 0 ? null : src.slice(a, b + 1);
}
const at = (L, re) => L.findIndex((l) => re.test(l));
/** from 줄 다음부터 to 줄 앞까지 await 가 든 줄(주석 줄 · 처리기 안 async 화살표는 들여쓰기 4칸 줄의 맨 앞 await 만 본다) */
const awaitsBetween = (L, from, to) => L.slice(from + 1, to).map((l, i) => ({ l, i: from + 2 + i })).filter((x) => /^ {4}(?:if \([^)]*\) )?(?:\{ )?(?:const [^=]+= )?await /.test(x.l) || /^ {4}if \(!\(await /.test(x.l)).map((x) => x.i);

const SCREENS = [
  { file: "sheet.js", load: /^ {4}if \(!\(await loadDeck\(false\)\)\) return;/, input: /^ {4}ed\.addEventListener\("input", onEditorInput\);/, more: [/^ {4}ed\.addEventListener\("keydown", onEditorKey\);/, /^ {4}document\.addEventListener\("selectionchange"/, /^ {4}for \(const el of \[ED\(\), fx\]\)/] },
  { file: "page.js", load: /^ {4}if \(!\(await loadDeck\(\)\)\) return;/, input: /^ {4}\$\("#ed"\)\.addEventListener\("keydown", onKey, true\);/, more: [] },
];
for (const s of SCREENS) {
  const L = initBody(s.file);
  if (!L) { check(`${s.file} init 을 찾음`, false, "init 본문 없음"); continue; }
  const iLoad = at(L, s.load), iIn = at(L, s.input), iReady = at(L, /^ {4}document\.body\.dataset\.ready = "1";/);
  check(`${s.file} loadDeck · 입력 리스너 · 준비 표지 줄을 찾음`, iLoad >= 0 && iIn >= 0 && iReady >= 0, { iLoad, iIn, iReady });
  if (iLoad < 0 || iIn < 0) continue;
  const w = awaitsBetween(L, iLoad, iIn);
  check(`${s.file} 문서를 읽은 뒤 입력 리스너를 달기 전에 await 가 없다`, iLoad < iIn && !w.length, { iLoad, iIn, awaitLines: w.map((i) => L[i - 1].trim().slice(0, 80)) });
  for (const re of s.more) { const j = at(L, re); check(`${s.file} ${re.source.slice(5, 45)} 도 첫 await 없이 달린다`, j > iLoad && !awaitsBetween(L, iLoad, j).length, { j }); }
  if (iReady >= 0) check(`${s.file} 준비 표지는 입력 리스너 뒤`, iReady > iIn, { iIn, iReady });
}
{ const L = initBody("studio.js"); const iReady = L ? at(L, /^ {4}document\.body\.dataset\.ready = "1";/) : -1, iLoad = L ? at(L, /^ {4}await loadDeck\(/) : -1;
  check("studio.js 준비 표지는 init 안 · 첫 loadDeck 뒤", iReady > iLoad && iLoad >= 0, { iLoad, iReady }); }
{ const t = fs.readFileSync(path.join(__dirname, "..", "sheet.js"), "utf8");
  check("sheet.js NexaSheet.ready() = 준비 표지", /window\.NexaSheet = \{ S, TH, VB, ready: \(\) => document\.body\.dataset\.ready === "1",/.test(t)); }
console.log(`\n${n - fail}/${n} 통과`);
process.exit(fail ? 1 : 0);
