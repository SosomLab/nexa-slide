// nexa-symbols.js(기호 삽입 창 - 공용) 순수 시험 - node studio/tests/nexa_symbols_check.js (DOM 없음 - 표 · 최근 목록만)
require("../nexa-symbols.js");
const Y = globalThis.NexaSymbols;
let fails = 0, n = 0;
const J = JSON.stringify;
function eq(name, got, want) { n++; if (J(got) !== J(want)) { fails++; console.log(`FAIL ${name}\n     기대 ${J(want)}\n     실제 ${J(got)}`); } }

eq("묶음 - 이름 · 차례", Y.SETS.map((s) => s[0]), ["화살표", "수학", "통화", "괄호", "단위", "원문자", "기호", "그리스"]);
eq("묶음마다 기호가 있다", Y.SETS.every((s) => s[1].length >= 10 || s[0] === "통화"), true);
eq("기호는 한 글자(코드 포인트 하나) · 빈칸 없음", Y.SETS.flatMap((s) => s[1]).filter((c) => Array.from(c).length !== 1 || /\s/.test(c)), []);
eq("한 묶음 안에 겹치는 기호 없음", Y.SETS.filter((s) => new Set(s[1]).size !== s[1].length).map((s) => s[0]), []);
eq("요청 범위 - 화살표 · 수학 · 통화 · 괄호 · 단위 · 원문자 대표", ["→", "±", "₩", "「", "㎜", "①"].map((c) => Y.SETS.some((s) => s[1].includes(c))), [true, true, true, true, true, true]);
eq("최근 - 맨 앞에 · 겹치면 옮김 · 상한", [Y.pushRecent(["a", "b"], "c"), Y.pushRecent(["a", "b", "c"], "b"), Y.pushRecent(Array.from({ length: 30 }, (_, i) => String(i)), "x").length, Y.pushRecent(["a"], "")], [["c", "a", "b"], ["b", "a", "c"], Y.MAX, ["a"]]);
eq("최근 - 저장소 없음(node) = 빈 목록", Y.recent(), []);
console.log(fails ? `\n실패 ${fails}` : `\n전부 통과 (${n}사례)`);
process.exit(fails ? 1 : 0);
