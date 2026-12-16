// nexa-table.js 계산 시험(DOM 없음) - node studio/tests/nexa_table_check.js
const path = require("path");
const T = require(path.join(__dirname, "..", "nexa-table.js"));
let fail = 0, n = 0;
const J = JSON.stringify;
const eq = (name, got, want) => { n++; const ok = J(got) === J(want); if (!ok) fail++; console.log(`${ok ? "PASS" : "FAIL"} ${name}${ok ? "" : " :: " + J(got) + " ≠ " + J(want)}`); };

// 탭 구분 글 - 쓰기
eq("칸 - 탭·줄바꿈·따옴표가 들면 감싼다", [T.tsvField("a"), T.tsvField("a\tb"), T.tsvField("a\nb"), T.tsvField('a"b'), T.tsvField(""), T.tsvField(null)], ["a", '"a\tb"', '"a\nb"', '"a""b"', "", ""]);
eq("격자 → 탭 구분 글 - 줄 끝 기본 \\n · 시트는 \\r\\n", [T.toTsv([["a", "b"], ["c", "d\ne"]]), T.toTsv([["a"], ["b"]], "\r\n")], ['a\tb\nc\t"d\ne"', "a\r\nb"]);
// 탭 구분 글 - 읽기
eq("읽기 - 행·열 · 끝의 줄바꿈 하나는 뺀다", [T.parseTsv("a\tb\nc\td\n"), T.parseTsv("a\r\nb\r\n"), T.parseTsv("")], [[["a", "b"], ["c", "d"]], [["a"], ["b"]], [[""]]]);
eq("읽기 - 따옴표 칸 안의 탭·줄바꿈·\"\"", T.parseTsv('"a\tb"\t"c\nd"\t"e""f"'), [["a\tb", "c\nd", 'e"f']]);
eq("읽기 - 칸 가운데의 따옴표는 글자 그대로", T.parseTsv('a"b\tc'), [['a"b', "c"]]);
eq("읽기 - 닫는 따옴표 뒤에 글이 이어지면 따옴표 칸이 아니다(글자 그대로)", T.parseTsv('"a"b\tc'), [['"a"b', "c"]]);
eq("읽기 - 닫히지 않은 따옴표는 끝까지 한 칸", T.parseTsv('"a\tb'), [["a\tb"]]);
eq("읽기 - 빈 따옴표 칸 · 빈 줄도 행", [T.parseTsv('""\ta'), T.parseTsv("a\n\nb")], [[["", "a"]], [["a"], [""], ["b"]]]);
eq("읽기 - pad = 짧은 행을 빈 칸으로 채워 네모로(없으면 그대로)", [T.parseTsv("a\tb\tc\nd", { pad: true }), T.parseTsv("a\tb\tc\nd")], [[["a", "b", "c"], ["d", "", ""]], [["a", "b", "c"], ["d"]]]);
eq("왕복 - 쓰고 읽으면 같다", T.parseTsv(T.toTsv([["a\tb", 'c"d'], ["e\nf", ""]])), [["a\tb", 'c"d'], ["e\nf", ""]]);

// HTML 표 칸 배치
const tb = (rows) => ({ rows: rows.map((cells) => ({ cells: cells.map((x) => ({ id: x[0], colSpan: x[1] || 1, rowSpan: x[2] || 1, getAttribute: (k) => (k === "style" ? x[3] || null : null) })) })) });  // x[3] = style 속성(브라우저 td 처럼 getAttribute)
const lay = (t, o) => { const r = T.layout(t, o); return [r.cells.map((x) => [x.td.id, x.r, x.c, x.rs, x.cs]), r.rows, r.cols]; };
eq("배치 - 합친 칸이 없으면 줄·칸 순서대로", lay(tb([[["a"], ["b"]], [["c"], ["d"]]])), [[["a", 0, 0, 1, 1], ["b", 0, 1, 1, 1], ["c", 1, 0, 1, 1], ["d", 1, 1, 1, 1]], 2, 2]);
eq("배치 - 세로로 합친 칸 아래 행은 그 자리를 건너뛴다", lay(tb([[["a", 1, 2], ["b"]], [["c"]]])), [[["a", 0, 0, 2, 1], ["b", 0, 1, 1, 1], ["c", 1, 1, 1, 1]], 2, 2]);
eq("배치 - 가로로 합친 칸 뒤는 그만큼 밀린다", lay(tb([[["a", 2], ["b"]], [["c"], ["d"], ["e"]]])), [[["a", 0, 0, 1, 2], ["b", 0, 2, 1, 1], ["c", 1, 0, 1, 1], ["d", 1, 1, 1, 1], ["e", 1, 2, 1, 1]], 2, 3]);
eq("배치 - rowspan 이 표 끝을 넘으면: 그대로(행이 늘어난다) · clip 이면 끝까지만", [lay(tb([[["a", 1, 5], ["b"]]])), lay(tb([[["a", 1, 5], ["b"]]]), { clip: true })], [[[["a", 0, 0, 5, 1], ["b", 0, 1, 1, 1]], 5, 2], [[["a", 0, 0, 1, 1], ["b", 0, 1, 1, 1]], 1, 2]]);
eq("배치 - 상한 maxCs · maxRs", lay(tb([[["a", 999, 999]], [], []]), { maxCs: 50, maxRs: 2 }), [[["a", 0, 0, 2, 50]], 3, 50]);
eq("배치 - 빈 표", lay(tb([])), [[], 0, 0]);
eq("배치 - 엑셀이 넘쳐 보이는 글에 다는 colspan + mso-ignore:colspan = 병합 아님(cs 1 · 자리는 차지해 다음 칸은 그만큼 뒤 · E1 1285085)", lay(tb([[["a", 3, 1, "mso-ignore:colspan"], ["b"]], [["c"], ["d"], ["e"], ["f"]]])), [[["a", 0, 0, 1, 1], ["b", 0, 3, 1, 1], ["c", 1, 0, 1, 1], ["d", 1, 1, 1, 1], ["e", 1, 2, 1, 1], ["f", 1, 3, 1, 1]], 2, 4]);

// 글 격자 → HTML 표
eq("HTML - 글은 이스케이프 · 칸 안 줄바꿈은 엑셀 표기", T.toHtml([["a<b", "c\nd"]]), '<table><tr><td>a&lt;b</td><td>c<br style="mso-data-placement:same-cell">d</td></tr></table>');
const g = [["a", "", "b"], ["", "", "c"]]; g.spans = [{ r: 0, c: 0, rs: 2, cs: 2 }];
eq("HTML - 합친 칸은 왼쪽 위에 colspan·rowspan, 덮인 자리는 안 적는다", T.toHtml(g), '<table><tr><td colspan="2" rowspan="2">a</td><td>b</td></tr><tr><td>c</td></tr></table>');

// 합친 칸(병합) - 3×3 표에서 (1,1)-(2,2) 를 합친 것
const M = [{ r: 1, c: 1, rs: 2, cs: 2 }], A = (ms) => ms && ms.map((m) => [m.r, m.c, m.rs, m.cs]);
eq("넣기 - 병합 앞에 넣으면 통째로 밀린다 · 시작 자리에 넣어도 밀린다", [A(T.shiftMerges(M, "r", 0, 1)), A(T.shiftMerges(M, "r", 1, 1)), A(T.shiftMerges(M, "c", 0, 2))], [[[2, 1, 2, 2]], [[2, 1, 2, 2]], [[1, 3, 2, 2]]]);
eq("넣기 - 병합 안에 넣으면 늘어난다 · 뒤에 넣으면 그대로", [A(T.shiftMerges(M, "r", 2, 1)), A(T.shiftMerges(M, "c", 2, 1)), A(T.shiftMerges(M, "r", 3, 1))], [[[1, 1, 3, 2]], [[1, 1, 2, 3]], [[1, 1, 2, 2]]]);
eq("지우기 - 병합 앞 줄이면 당겨진다 · 뒤 줄이면 그대로", [A(T.shiftMerges(M, "r", 0, -1)), A(T.shiftMerges([{ r: 0, c: 0, rs: 2, cs: 2 }], "r", 2, -1))], [[[0, 1, 2, 2]], [[0, 0, 2, 2]]]);
eq("지우기 - 병합 안의 줄이면 줄어든다(시작 줄을 지워도 남은 줄로)", [A(T.shiftMerges(M, "r", 2, -1)), A(T.shiftMerges(M, "r", 1, -1)), A(T.shiftMerges(M, "c", 1, -1))], [[[1, 1, 1, 2]], [[1, 1, 1, 2]], [[1, 1, 2, 1]]]);
eq("지우기 - 통째로 지워지거나 1×1 이 되면 없어진다", [A(T.shiftMerges(M, "r", 1, -2)), A(T.shiftMerges([{ r: 0, c: 0, rs: 2, cs: 1 }], "r", 1, -1)), A(T.shiftMerges([{ r: 0, c: 0, rs: 3, cs: 1 }], "r", 0, -2))], [[], [], []]);
eq("넣기·지우기 - 다른 필드는 그대로 · 원본은 바꾸지 않는다", [T.shiftMerges([{ r: 1, c: 1, rs: 2, cs: 2, id: "x" }], "r", 0, 1), M], [[{ r: 2, c: 1, rs: 2, cs: 2, id: "x" }], [{ r: 1, c: 1, rs: 2, cs: 2 }]]);
eq("줄 옮기기 - 병합 밖의 줄이 병합을 넘어가면 병합이 통째로 밀린다", [A(T.moveLineMerges(M, "r", 0, 2, 3)), A(T.moveLineMerges(M, "c", 0, 2, 3)), A(T.moveLineMerges([{ r: 0, c: 0, rs: 2, cs: 1 }], "r", 3, 2, 4))], [[[0, 1, 2, 2]], [[1, 0, 2, 2]], [[0, 0, 2, 1]]]);
eq("줄 옮기기 - 병합을 가르면 null(병합 안의 줄을 빼냄 · 병합 사이에 끼움)", [T.moveLineMerges(M, "r", 1, 0, 3), T.moveLineMerges(M, "r", 2, 0, 3), T.moveLineMerges(M, "c", 2, 0, 3), T.moveLineMerges([{ r: 0, c: 0, rs: 2, cs: 1 }], "r", 2, 1, 3)], [null, null, null, null]);
eq("줄 옮기기 - 그 축으로 한 줄짜리 병합은 줄을 따라간다", A(T.moveLineMerges([{ r: 1, c: 0, rs: 1, cs: 2 }], "r", 1, 0, 3)), [[0, 0, 1, 2]]);
eq("범위와 겹치는 병합", A(T.mergesIn({ r0: 0, c0: 0, r1: 1, c1: 1 }, [...M, { r: 0, c: 2, rs: 1, cs: 2 }])), [[1, 1, 2, 2]]);
eq("범위 넓히기 - 걸친 병합까지(이어서 걸리는 것도) · 없으면 그대로", [T.expandRange({ r0: 0, c0: 0, r1: 1, c1: 1 }, [...M, { r: 2, c: 2, rs: 1, cs: 2 }]), T.expandRange({ r0: 0, c0: 0, r1: 0, c1: 0 }, M)], [{ r0: 0, c0: 0, r1: 2, c1: 3 }, { r0: 0, c0: 0, r1: 0, c1: 0 }]);

// 범위의 글 격자 · 붙여넣기
const TX = [["a", "b", "c"], ["d", "e", "f"], ["g", "h", "i"]], tx = (r, c) => TX[r][c];
const rg = (R, ms) => { const g = T.rangeGrid(R, tx, ms); return [g.map((r) => r.join("")), A(g.spans)]; };
eq("범위 격자 - 병합이 없으면 글 그대로", rg({ r0: 0, c0: 1, r1: 1, c1: 2 }, []), [["bc", "ef"], []]);
eq("범위 격자 - 합친 칸은 왼쪽 위에만 글 · spans 는 격자 기준 자리", rg({ r0: 0, c0: 0, r1: 2, c1: 2 }, M), [["abc", "de", "g"], [[1, 1, 2, 2]]]);
eq("범위 격자 - 범위 밖으로 나가는 병합은 잘라서", rg({ r0: 1, c0: 1, r1: 1, c1: 2 }, M), [["e"], [[0, 0, 1, 2]]]);
eq("범위 격자 - 병합의 덮인 자리만 고르면 빈 글 · spans 없음", rg({ r0: 2, c0: 2, r1: 2, c1: 2 }, M), [[""], []]);
eq("범위 격자 → 탭 구분 글 · HTML", [T.toTsv(T.rangeGrid({ r0: 1, c0: 0, r1: 2, c1: 2 }, tx, M)), T.toHtml(T.rangeGrid({ r0: 1, c0: 0, r1: 2, c1: 2 }, tx, M))], ["d\te\t\ng\t\t", '<table><tr><td>d</td><td colspan="2" rowspan="2">e</td></tr><tr><td>g</td></tr></table>']);
eq("붙여넣기 - 왼쪽 위부터 · 표 밖은 버리고 clipped", [T.pasteCells([["1", "2"], ["3", "4"]], { r0: 1, c0: 1, r1: 1, c1: 1 }, 3, 3), T.pasteCells([["1", "2"], ["3", "4"]], { r0: 2, c0: 2, r1: 2, c1: 2 }, 3, 3)], [{ cells: [[1, 1, "1"], [1, 2, "2"], [2, 1, "3"], [2, 2, "4"]], clipped: false }, { cells: [[2, 2, "1"]], clipped: true }]);
{ // 잘라 붙이기 수식 참조(F7) - g = A1:B2 를 4행 · 2열 아래 · 오른쪽으로(dr 4 · dc 2)
  const g = { r1: 0, c1: 0, r2: 1, c2: 1 }, P = (r, c, ra, ca) => ({ r, c, ra: !!ra, ca: !!ca }), mv = (ends) => T.cutRefs(ends, g, 4, 2);
  eq("잘라 붙이기 참조 - 칸 하나가 범위 안이면 따라감 · $ 도 따라감(Excel) · 밖이면 그대로",
    [mv([P(1, 1)]), mv([P(0, 0, true, true)]), mv([P(2, 0)])], [[P(5, 3)], [P(4, 2, true, true)], [P(2, 0)]]);
  eq("잘라 붙이기 참조 - 범위는 전체가 안일 때만 · 일부 · 열 전체 · 행 전체는 그대로",
    [mv([P(0, 0), P(1, 1)]), mv([P(0, 0), P(2, 1)]), mv([P(null, 0), P(null, 1)]), mv([P(0, null), P(1, null)])],
    [[P(4, 2), P(5, 3)], [P(0, 0), P(2, 1)], [P(null, 0), P(null, 1)], [P(0, null), P(1, null)]]);
}
eq("붙여넣기 - 한 칸짜리는 고른 범위를 다 채운다", T.pasteCells([["x"]], { r0: 0, c0: 0, r1: 1, c1: 1 }, 3, 3), { cells: [[0, 0, "x"], [0, 1, "x"], [1, 0, "x"], [1, 1, "x"]], clipped: false });


// 고르게(evenSizes - PG-134 ④ 980d34a · 원본 = 개발 세션 ev9_even.js 단위 16 + 무작위 5천(시드 12345 · 원본 5만에서 줄임))
{
  const E = T.evenSizes, sum = (a, i = 0, j = a.length - 1) => { let s = 0; for (let k = i; k <= j; k++) s += a[k]; return s; };
  eq("고르게 - 합 유지 3칸 · 나머지는 마지막 칸", E([10, 20, 70], 0, 2, { digits: 1 }), [33.3, 33.3, 33.4]);
  eq("고르게 - 구간 밖 그대로", E([5, 10, 30, 7], 1, 2, { digits: 1 }), [5, 20, 20, 7]);
  eq("고르게 - 나머지 마지막 칸(양)", E([0, 0, 1], 0, 2, { digits: 1 }), [0.3, 0.3, 0.4]);
  eq("고르게 - 나머지 끝 칸부터(음)", E([0, 0, 0, 0.2], 0, 3, { digits: 1 }), [0.1, 0.1, 0, 0]);
  eq("고르게 - 나머지 2/3", E([0, 0, 2], 0, 2, { digits: 1 }), [0.7, 0.7, 0.6]);
  eq("고르게 - 나머지 여러 단위 = 끝 칸부터", E(Array(7).fill(0).concat([100]), 0, 7, { digits: 1 }), [12.5, 12.5, 12.5, 12.5, 12.5, 12.5, 12.5, 12.5]);
  { const r = E(Array(30).fill(100 / 30), 0, 29, { digits: 1 }); eq("고르게 - 30칸 합 100 · 차 ≤ 0.1", [Math.abs(sum(r) - 100) < 1e-9, Math.max(...r) - Math.min(...r) <= 0.1 + 1e-9], [true, true]); }
  eq("고르게 - from > to = 복사", E([1, 2, 3], 2, 1, { digits: 1 }), [1, 2, 3]);
  eq("고르게 - 범위 밖 = 복사", [E([1, 2, 3], 1, 3), E([1, 2, 3], -1, 1)], [[1, 2, 3], [1, 2, 3]]);
  eq("고르게 - 한 칸(반올림만)", [E([1, 2.25, 3], 1, 1, { digits: 1 }), E([1, 2.2, 3], 1, 1, { digits: 1 })], [[1, 2.3, 3], [1, 2.2, 3]]);
  { const src = [1, 2, 3], r = E(src, 0, 2); eq("고르게 - 새 배열 · 원본 그대로", [r !== src, src, r], [true, [1, 2, 3], [2, 2, 2]]); }
  eq("고르게 - digits 없음 = 반올림 안 함", E([0, 1], 0, 1), [0.5, 0.5]);
  eq("고르게 - keepSum false = 모두 평균(페이지 %)", E([10, 20, 70], 0, 2, { digits: 1, total: 100, keepSum: false }), [33.3, 33.3, 33.3]);
  eq("고르게 - total 지정", E([1, 1, 1, 1], 0, 3, { digits: 1, total: 100 }), [25, 25, 25, 25]);
  eq("고르게 - 빈 배열 · null", [E([], 0, -1, { digits: 1 }), E(null, 0, 0)], [[], []]);
  let seed = 12345, bad = [];
  const rnd = () => (seed = (seed * 1103515245 + 12345) % 2147483648) / 2147483648;
  for (let t = 0; t < 5000 && bad.length < 3; t++) {
    const len = 1 + Math.floor(rnd() * 20), a = Array.from({ length: len }, () => Math.round(rnd() * 5000) / 10);
    const i = Math.floor(rnd() * len), j = i + Math.floor(rnd() * (len - i)), r = E(a, i, j, { digits: 1 }), seg = r.slice(i, j + 1);
    const good = r.length === len && Math.abs(sum(r) - sum(a)) < 1e-6 && r.every((v, k) => (k >= i && k <= j) || v === a[k])
      && Math.max(...seg) - Math.min(...seg) <= 0.1 + 1e-9 && seg.every((v) => Math.abs(v * 10 - Math.round(v * 10)) < 1e-9);
    if (!good) bad.push({ a, i, j, r });
  }
  eq("고르게 - 무작위 5천(0.1 격자): 길이 · 합 유지 · 구간 밖 그대로 · 구간 안 차 ≤ 0.1 · 0.1 격자", bad, []);
}

// 줄 옮기기 · 경계 끌기(PG-134 ③ 4f34b3b - 슬라이드 표 studio.js 에서 옮겨 온 계산 · 옛 식과 무작위 대조 포함)
{
  const L = T.lineOrder, R = T.reorderLines, M = T.remapLines, B = T.boundarySizes;
  eq("줄 옮기기 - 앞으로(2 → 0) order[새]=옛", L(4, 2, 0), [2, 0, 1, 3]);
  eq("줄 옮기기 - 뒤로(0 → 3)", L(4, 0, 3), [1, 2, 3, 0]);
  eq("줄 옮기기 - 이웃(1 → 2)", L(3, 1, 2), [0, 2, 1]);
  eq("줄 옮기기 - 옮길 수 없음 = null(같은 자리 · 범위 밖 · 음수 · 줄 0)", [L(3, 1, 1), L(3, 3, 0), L(3, 0, 3), L(3, -1, 0), L(3, 0, -1), L(0, 0, 0)], [null, null, null, null, null, null]);
  const o = L(4, 2, 0);
  eq("줄 배열 새 순서 - 길이 같음", R(["a", "b", "c", "d"], o), ["c", "a", "b", "d"]);
  eq("줄 배열 - 길이 다르면 그대로(짧게 적은 속성 배열 · 같은 객체)", [R(["a", "b"], o), (() => { const s = [1, 2, 3]; return R(s, o) === s; })()], [["a", "b"], true]);
  eq("줄 배열 - 배열 아님 · null 그대로", [R(null, o), R(undefined, o), R("x", o)], [null, undefined, "x"]);
  { const src = [1, 2, 3, 4], r = R(src, o); eq("줄 배열 - 새 배열 · 원본 그대로", [r !== src, src], [true, [1, 2, 3, 4]]); }
  eq("줄 번호 목록 - 행(idx 0) 새 번호", M([[2, 1, "red"], [0, 0, "blue"], [3, 2, "x"]], 0, o), [[0, 1, "red"], [1, 0, "blue"], [3, 2, "x"]]);
  eq("줄 번호 목록 - 열(idx 1) 새 번호 · 행은 그대로", M([[5, 2, "a"], [6, 0, "b"]], 1, o), [[5, 0, "a"], [6, 1, "b"]]);
  eq("줄 번호 목록 - null · '*' 그대로(모든 줄)", M([["*", 2, "a"], [null, 1, "b"], [2, "*", "c"]], 0, o), [["*", 2, "a"], [null, 1, "b"], [0, "*", "c"]]);
  eq("줄 번호 목록 - 문자열 번호는 숫자로 · 범위 밖 번호는 숫자 그대로", M([["2", 0], [9, 0]], 0, o), [[0, 0], [9, 0]]);
  eq("줄 번호 목록 - 빈 · null 목록 = []", [M([], 0, o), M(null, 0, o)], [[], []]);
  { const it = [2, 1, "red"], src = [it], r = M(src, 0, o); eq("줄 번호 목록 - 원본 항목 그대로(복사해서 바꿈)", [r[0] !== it, it], [true, [2, 1, "red"]]); }
  const ed = [0, 40, 100, 160, 200];
  eq("경계 끌기 - 이웃 두 줄만 바뀜 · 합 유지", B(ed, 2, 120), [40, 80, 40, 40]);
  eq("경계 끌기 - 최소 16(왼쪽 줄)", B(ed, 2, 0), [40, 16, 104, 40]);
  eq("경계 끌기 - 최소 16(오른쪽 줄)", B(ed, 2, 999), [40, 104, 16, 40]);
  eq("경계 끌기 - min 지정", B(ed, 1, 0, { min: 5 }), [5, 95, 60, 40]);
  eq("경계 끌기 - 양 끝 고정(첫 · 마지막 경계 idx 1 · n-1 도 이웃 두 줄만)", [B(ed, 1, 30), B(ed, 3, 170)], [[30, 70, 60, 40], [40, 60, 70, 30]]);
  eq("경계 끌기 - 반올림 digits 1(기본) · 2", [B([0, 33.33, 66.66, 100], 1, 50.04), B([0, 33.33, 66.66, 100], 1, 50.044, { digits: 2 })], [[50, 16.6, 33.3], [50.04, 16.62, 33.34]]);
  { const r = B(ed, 2, 123.4); eq("경계 끌기 - 합 = 마지막 경계 - 첫 경계", Math.round(r.reduce((a, b) => a + b, 0) * 10) / 10, 200); }
  // 옛 식(studio.js 4f34b3b 이전)과 무작위 대조
  const oldOrder = (n, from, to) => { const order = Array.from({ length: n }, (_, i) => i); order.splice(from, 1); order.splice(to, 0, from); return order; };
  const oldFix = (lst, idx, order) => { const remap = new Map(order.map((old, nw) => [old, nw])); return (lst || []).map((m) => { const v = m[idx]; if (v == null || v === "*") return m; const q = [...m]; q[idx] = remap.has(+v) ? remap.get(+v) : +v; return q; }); };
  const oldB = (arr, idx, pos) => { const lo = arr[idx - 1] + 16, hi = arr[idx + 1] - 16, np = Math.max(lo, Math.min(hi, pos)); const s = []; for (let k = 0; k < arr.length - 1; k++) s.push(k === idx - 1 ? np - arr[k] : k === idx ? arr[k + 1] - np : arr[k + 1] - arr[k]); return s.map((v) => Math.round(v * 10) / 10); };
  let seed = 4242, bad = [];
  const rnd = () => (seed = (seed * 1103515245 + 12345) % 2147483648) / 2147483648, ri = (k) => Math.floor(rnd() * k);
  for (let t = 0; t < 5000 && bad.length < 3; t++) {
    const n = 2 + ri(12), from = ri(n); let to = ri(n); if (to === from) to = (to + 1) % n;
    const ord = L(n, from, to), lst = Array.from({ length: ri(6) }, () => [rnd() < 0.15 ? "*" : rnd() < 0.1 ? null : ri(n + 2), ri(n), "v"]);
    const edges = [0]; for (let k = 0; k < n; k++) edges.push(Math.round((edges[k] + 16 + rnd() * 80) * 10) / 10);
    const idx = 1 + ri(n - 1), pos = edges[0] + rnd() * (edges[n] - edges[0]) * 1.2 - 10;
    const g = [J(ord) === J(oldOrder(n, from, to)), J(M(lst, 0, ord)) === J(oldFix(lst, 0, ord)), J(M(lst, 1, ord)) === J(oldFix(lst, 1, ord)), n < 2 || edges[idx + 1] - edges[idx - 1] < 32 || J(B(edges, idx, pos, { min: 16, digits: 1 })) === J(oldB(edges, idx, pos))];
    if (g.some((x) => !x)) bad.push({ n, from, to, idx, pos, g });
  }
  eq("줄 옮기기 · 번호 목록 · 경계 끌기 - 옛 식과 무작위 5천 같음(시드 4242)", bad, []);
}

// 테두리 적용(PG-134 ④) - 고른 칸 → 병합 인식 상자 → 칸마다 걸 변
{
  const BS = (bx, w) => T.borderSides(bx, w).map((y) => [y.r, y.c, y.sides]);
  const box = (r, c, rs, cs) => ({ r, c, rs: rs || 1, cs: cs || 1 });
  const R22 = [box(0, 0), box(0, 1), box(1, 0), box(1, 1)];
  eq("변 - 2×2 바깥", BS(R22, "box"), [[0, 0, "TL"], [0, 1, "TR"], [1, 0, "BL"], [1, 1, "BR"]]);
  eq("변 - 2×2 안쪽(바깥 테두리에 닿지 않은 변)", BS(R22, "inner"), [[0, 0, "BR"], [0, 1, "BL"], [1, 0, "TR"], [1, 1, "TL"]]);
  eq("변 - 2×2 모두", BS(R22, "all").map((x) => x[2]), ["TBLR", "TBLR", "TBLR", "TBLR"]);
  eq("변 - 2×2 위 · 아래 · 왼쪽 · 오른쪽 = 바깥 테두리의 그 변만", [BS(R22, "top"), BS(R22, "bottom"), BS(R22, "left"), BS(R22, "right")],
    [[[0, 0, "T"], [0, 1, "T"], [1, 0, ""], [1, 1, ""]], [[0, 0, ""], [0, 1, ""], [1, 0, "B"], [1, 1, "B"]], [[0, 0, "L"], [0, 1, ""], [1, 0, "L"], [1, 1, ""]], [[0, 0, ""], [0, 1, "R"], [1, 0, ""], [1, 1, "R"]]]);
  eq("변 - 한 칸: 바깥 = 네 변 · 안쪽 = 없음 · 모르는 자리 = 없음", [BS([box(2, 3)], "box"), BS([box(2, 3)], "inner"), BS([box(2, 3)], "zz"), BS([], "box")], [[[2, 3, "TBLR"]], [[2, 3, ""]], [[2, 3, ""]], []]);
  eq("변 - 합친 칸(2행 차지)은 아래 변이 범위 끝에 닿는다", BS([box(0, 0, 2, 1), box(0, 1), box(1, 1)], "box"), [[0, 0, "TBL"], [0, 1, "TR"], [1, 1, "BR"]]);
  const MS = [{ r: 1, c: 1, rs: 2, cs: 2 }];
  eq("상자 - 병합에 든 자리는 왼쪽 위 상자 하나(처음 나온 순서) · 밖은 1×1", T.cellBoxes([[0, 0], [2, 2], [1, 1], [1, 2], [0, 1]], MS).map((y) => [y.r, y.c, y.rs, y.cs]), [[0, 0, 1, 1], [1, 1, 2, 2], [0, 1, 1, 1]]);
  eq("상자 - 빈 선택 · 병합 없음", [T.cellBoxes([], MS), T.cellBoxes([[3, 4]])].map((a) => a.map((y) => [y.r, y.c, y.rs, y.cs])), [[], [[3, 4, 1, 1]]]);
  // 페이지 표 setCellBordersX(page.js · 0.25.236 까지)의 옛 식 그대로 - 공용 함수로 바꾼 뒤 같은 결과인지(무작위 상자 · 일곱 자리)
  const oldPage = (bx, where) => {
    const r0 = Math.min(...bx.map((y) => y.r)), r1x = Math.max(...bx.map((y) => y.r + y.rs)), c0 = Math.min(...bx.map((y) => y.col)), c1 = Math.max(...bx.map((y) => y.col + y.cs));
    return bx.map((y) => {
      const b = {}, T0 = y.r === r0, B0 = y.r + y.rs === r1x, L0 = y.col === c0, R0 = y.col + y.cs === c1, out = where === "box", inn = where === "inner", all = where === "all";
      if (all || ((out || where === "top") && T0) || (inn && !T0)) b.top = 1;
      if (all || ((out || where === "bottom") && B0) || (inn && !B0)) b.bottom = 1;
      if (all || ((out || where === "left") && L0) || (inn && !L0)) b.left = 1;
      if (all || ((out || where === "right") && R0) || (inn && !R0)) b.right = 1;
      return Object.keys(b).join(",");
    });
  };
  let seed = 777; const rnd = () => ((seed = (seed * 1103515245 + 12345) % 2147483648) / 2147483648), ri = (k) => Math.floor(rnd() * k);
  const NM = { T: "top", B: "bottom", L: "left", R: "right" }, bad = [];
  for (let t = 0; t < 3000; t++) {
    const bx = Array.from({ length: 1 + ri(6) }, () => box(ri(5), ri(5), 1 + ri(3), 1 + ri(3))), where = ["box", "inner", "all", "top", "bottom", "left", "right"][ri(7)];
    const got = T.borderSides(bx, where).map((y) => [...y.sides].map((k) => NM[k]).join(",")), want = oldPage(bx.map((y) => ({ r: y.r, col: y.c, rs: y.rs, cs: y.cs })), where);
    if (J(got) !== J(want)) bad.push({ bx, where, got, want });
  }
  eq("변 - 페이지 옛 식과 무작위 3천 같음(시드 777 · 변 순서 위 · 아래 · 왼쪽 · 오른쪽까지)", bad.slice(0, 2), []);
}

// 6단계 - 칸 나누기 · 행 정렬(PG-134 ④). 페이지 tSplitCell · tableSort(0.25.237 까지)의 옛 식 사본과 같은지 + 가장자리 사례
{
  const fs = require("fs"), dir = path.join(__dirname, ".."), src = fs.readFileSync(path.join(dir, "page.js"), "utf8");
  global.window = global.window || global; require(path.join(dir, "page-render.js"));
  const NP = global.NexaPage;
  const fn = (name) => { const i = src.indexOf("  function " + name + "("); if (i < 0) throw new Error("없음 " + name); let d = 0, j = src.indexOf("{", i); for (; j < src.length; j++) { if (src[j] === "{") d++; else if (src[j] === "}") { d--; if (!d) break; } } return src.slice(i, j + 1); };
  // 옛 식(page.js tSplitCell 0.25.237 그대로 - 공용 함수로 바꾸기 전)
  const OLD = `function tSplitCell(x, cid, n, m) {
    const find = () => cellBoxes(x).find((q) => q.c.id === cid); let b = find(); if (!b) return x;
    while (b.cs < n) {
      const k = b.col + b.cs - 1, w = x.cols[k];
      for (const q of cellBoxes(x)) if (q.col <= k && k < q.col + q.cs) q.c.colspan = q.cs + 1;
      x.cols.splice(k, 1, w / 2, w / 2); b = find();
    }
    while (b.rs < m) {
      const k = b.r + b.rs - 1, row = { id: rid("r"), cells: [] };
      for (const q of cellBoxes(x)) if (q.r <= k && k < q.r + q.rs) q.c.rowspan = q.rs + 1;
      if (x.rows[k].h > 0) { x.rows[k].h = r1(x.rows[k].h / 2); row.h = x.rows[k].h; }
      if (x.rows[k].head) row.head = true;
      x.rows.splice(k + 1, 0, row); b = find();
    }
    const g = tableGrid(x), at = {}; for (let r = b.r; r < b.r + b.rs; r++) at[r] = (g[r] || []).filter((y) => y.col < b.col).length;
    const src = b.c, part = (tot, k) => Array.from({ length: k }, (_, i) => Math.floor(tot / k) + (i < tot % k ? 1 : 0)), cw = part(b.cs, n), rh = part(b.rs, m);
    x.rows[b.r].cells.splice(at[b.r], 1);
    let rr = b.r;
    for (let i = 0; i < m; i++) {
      const cells = cw.map((span, j) => {
        const c = i === 0 && j === 0 ? src : { ...newCell(), ...(src.fill ? { fill: src.fill } : {}), ...(src.valign ? { valign: src.valign } : {}) };
        if (span > 1) c.colspan = span; else delete c.colspan;
        if (rh[i] > 1) c.rowspan = rh[i]; else delete c.rowspan;
        return c;
      });
      x.rows[rr].cells.splice(at[rr], 0, ...cells); rr += rh[i];
    }
    return x;
  }`;
  const mkApi = (splitSrc) => new Function("NP", "NexaTable", "ctr", `
    const P = NP, rid = (p) => p + (++ctr.n), newPara = () => ({ id: rid("p"), type: "p", runs: [] }), newCell = () => ({ id: rid("c"), blocks: [newPara()] });
    const tableGrid = (t) => P.tableGrid(t), spanOf = (c) => [c.colspan > 1 ? c.colspan : 1, c.rowspan > 1 ? c.rowspan : 1], r1 = (v) => Math.round(v * 10) / 10;
    ${fn("cellBoxes")}
    ${splitSrc}
    return { cellBoxes, tSplitCell };`);
  const ctr = { n: 0 }, OLDA = mkApi(OLD)(NP, T, ctr), NEWA = mkApi(fn("tSplitCell"))(NP, T, ctr);
  let seed = 4321; const rnd = () => ((seed = (seed * 1103515245 + 12345) % 2147483648) / 2147483648), ri = (k) => Math.floor(rnd() * k);
  // 무작위 표 - 겹치지 않는 병합 몇 개 · 페이지 꼴(행마다 칸 · colspan · rowspan)
  const randTable = () => {
    const nr = 1 + ri(5), nc = 1 + ri(5), ms = [], own = Array.from({ length: nr }, () => Array(nc).fill(false));
    for (let k = ri(4); k > 0; k--) {
      const r = ri(nr), c = ri(nc), rs = 1 + ri(Math.min(3, nr - r)), cs = 1 + ri(Math.min(3, nc - c)); if (rs * cs < 2) continue;
      let free = true; for (let i = r; i < r + rs; i++) for (let j = c; j < c + cs; j++) if (own[i][j]) free = false; if (!free) continue;
      for (let i = r; i < r + rs; i++) for (let j = c; j < c + cs; j++) own[i][j] = true; ms.push({ r, c, rs, cs });
    }
    const bx = T.gridBoxes(nr, nc, ms), t = { cols: Array.from({ length: nc }, () => 10 + ri(30)), rows: Array.from({ length: nr }, (_, r) => ({ id: "r" + r, cells: [], ...(ri(2) ? { h: 10 + ri(40) } : {}), ...(ri(4) ? {} : { head: true }) })) };
    for (const q of bx) t.rows[q.r].cells.push({ id: `k${q.r}_${q.c}`, blocks: [{ type: "p", runs: [{ t: `${q.r}${q.c}` }] }], ...(q.cs > 1 ? { colspan: q.cs } : {}), ...(q.rs > 1 ? { rowspan: q.rs } : {}), ...(ri(3) ? {} : { fill: "#eee" }), ...(ri(3) ? {} : { valign: "middle" }) });
    return { t, ms, bx, nr, nc };
  };
  const msOf = (api, t) => api.cellBoxes(t).filter((q) => q.rs > 1 || q.cs > 1).map((q) => ({ r: q.r, c: q.col, rs: q.rs, cs: q.cs })).sort((a, b) => a.r - b.r || a.c - b.c);
  const bad = [], badPlan = [];
  for (let k = 0; k < 5000; k++) {
    const R = randTable(), q = R.bx[ri(R.bx.length)], n2 = 1 + ri(4), m2 = 1 + ri(4), cid = `k${q.r}_${q.c}`;
    ctr.n = 0; const a = OLDA.tSplitCell(JSON.parse(J(R.t)), cid, n2, m2);
    ctr.n = 0; const b = NEWA.tSplitCell(JSON.parse(J(R.t)), cid, n2, m2);
    if (J(a) !== J(b)) bad.push({ t: R.t, cid, n2, m2 });
    const P = T.splitCell({ rows: R.nr, cols: R.nc, merges: R.ms }, q.r, q.c, n2, m2), pb = OLDA.cellBoxes(a).find((y) => y.c.id === cid);
    if (!P || P.rows !== a.rows.length || P.cols !== a.cols.length || J(P.merges) !== J(msOf(OLDA, a)) || !pb || pb.r !== P.parts[0].r || pb.col !== P.parts[0].c) badPlan.push({ ms: R.ms, nr: R.nr, nc: R.nc, q, n2, m2 });
  }
  eq("나누기 - 페이지 tSplitCell 옛 식 = 새 식(공용 계획을 쓰는 page.js) 무작위 5천(시드 4321 · 병합 · 머리글 · 행 높이 · 채움)", bad.slice(0, 1), []);
  eq("나누기 - 공용 splitCell 의 줄 수 · 병합 · 첫 조각 자리 = 페이지 옛 식 결과(무작위 5천)", badPlan.slice(0, 1), []);
  const S = (g, r, c, n2, m2) => { const P = T.splitCell(g, r, c, n2, m2); return P && [P.rows, P.cols, P.colSplits, P.rowSplits, P.colFrom, P.rowFrom, P.parts.map((p) => [p.r, p.c, p.rs, p.cs]), P.merges.map((p) => [p.r, p.c, p.rs, p.cs])]; };
  eq("나누기 - 1×1 표를 2×1(열 하나 가름 · 새 열 = 그 뒤)", S({ rows: 1, cols: 1 }, 0, 0, 2, 1), [1, 2, [0], [], [0, 0], [0], [[0, 0, 1, 1], [0, 1, 1, 1]], []]);
  eq("나누기 - 2×2 표 (0,1)을 3열 × 2행 - 같은 열 · 행의 다른 칸은 합친 칸이 된다", S({ rows: 2, cols: 2 }, 0, 1, 3, 2),
    [3, 4, [1, 2], [0], [0, 1, 1, 1], [0, 0, 1], [[0, 1, 1, 1], [0, 2, 1, 1], [0, 3, 1, 1], [1, 1, 1, 1], [1, 2, 1, 1], [1, 3, 1, 1]], [[0, 0, 2, 1], [2, 1, 1, 3]]]);
  eq("나누기 - 합친 칸(2×3)을 1열 × 1행 = 병합 풀기와 같지 않고 한 칸(조각 하나가 다 차지)", S({ rows: 3, cols: 3, merges: [{ r: 0, c: 0, rs: 2, cs: 3 }] }, 1, 2, 1, 1), [3, 3, [], [], [0, 1, 2], [0, 1, 2], [[0, 0, 2, 3]], [[0, 0, 2, 3]]]);
  eq("나누기 - 합친 4열을 3조각 = 2 · 1 · 1(앞 조각부터 하나씩 더) · 줄은 늘지 않는다", S({ rows: 1, cols: 4, merges: [{ r: 0, c: 0, rs: 1, cs: 4 }] }, 0, 0, 3, 1), [1, 4, [], [], [0, 1, 2, 3], [0], [[0, 0, 1, 2], [0, 2, 1, 1], [0, 3, 1, 1]], [[0, 0, 1, 2]]]);
  eq("나누기 - 표 끝 칸(오른쪽 아래)을 1열 × 3행 - 마지막 행을 두 번 가른다", S({ rows: 2, cols: 2 }, 1, 1, 1, 3), [4, 2, [], [1, 2], [0, 1], [0, 1, 1, 1], [[1, 1, 1, 1], [2, 1, 1, 1], [3, 1, 1, 1]], [[1, 0, 3, 1]]]);
  eq("나누기 - 틀린 입력(자리 밖 · 0 조각 · 소수) = null", [T.splitCell({ rows: 2, cols: 2 }, 2, 0, 2, 1), T.splitCell({ rows: 2, cols: 2 }, 0, 0, 0, 1), T.splitCell({ rows: 2, cols: 2 }, 0, 0, 1.5, 1)], [null, null, null]);
  { const P = T.splitCell({ rows: 3, cols: 3, merges: [{ r: 1, c: 0, rs: 2, cs: 1 }] }, 0, 1, 2, 2); eq("나누기 - 옛 줄 → 새 첫 줄(colAt · rowAt)", [P.colAt, P.rowAt], [[0, 1, 3], [0, 2, 3]]); }
  // 정렬 - 페이지 tableSort 옛 식(열쇠 · 머리글만 떼어 낸 사본)
  const oldSort = (keys, heads, desc) => {
    const num = (v) => (/^-?[\d,]*\.?\d+%?$/.test(v) ? parseFloat(v.replace(/[,%]/g, "")) : null), rows = keys.map((k, i) => ({ i, k: k.trim(), head: heads[i] }));
    const head = rows.filter((r) => r.head), body = rows.filter((r) => !r.head);
    body.sort((a, b) => { const p1 = a.k, p2 = b.k; if (!p1 || !p2) return p1 ? -1 : p2 ? 1 : 0; const n1 = num(p1), n2 = num(p2), c = n1 !== null && n2 !== null ? n1 - n2 : p1.localeCompare(p2, "ko", { numeric: true }); return desc ? -c : c; });
    return [...head, ...body].map((r) => r.i);
  };
  const POOL = ["", " ", "10", "9", "1,200", "-3", "2.5", "50%", "가", "나다", "a", "B", "항목 2", "항목 10", "12a", " 7 ", "0"];
  const badS = [];
  for (let k = 0; k < 4000; k++) {
    const nr = ri(9), keys = Array.from({ length: nr }, () => POOL[ri(POOL.length)]), heads = keys.map(() => ri(5) === 0), desc = !!ri(2);
    const got = T.sortRows(keys.map((v) => ["x", v]), 1, { desc, head: heads }).order;
    if (J(got) !== J(oldSort(keys, heads, desc))) badS.push({ keys, heads, desc, got });
  }
  eq("정렬 - 페이지 tableSort 옛 식과 무작위 4천 같음(시드 이어서 · 빈 칸 · 수 · 글 · 섞임 · 머리글)", badS.slice(0, 1), []);
  const SR = (rows, col, o) => T.sortRows(rows, col, o);
  eq("정렬 - 수는 수로(10 > 9) · 빈 칸은 오름 · 내림 모두 끝 · 머리글은 위", [SR([["h"], ["10"], [""], ["9"], ["1,200"]], 0, { head: [true] }).order, SR([["h"], ["10"], [""], ["9"]], 0, { head: [true], desc: true }).order], [[0, 3, 1, 4, 2], [0, 1, 3, 2]]);
  eq("정렬 - 수와 글 섞임 = 글자 순(자연스러운 순서 - 항목 2 < 항목 10)", SR([["항목 10"], ["항목 2"], ["5"]], 0).order, [2, 1, 0]);
  eq("정렬 - 같은 열쇠는 원래 차례(안정) · 없는 열 = 빈 칸", SR([["b", "x"], ["a"], ["b", "y"], ["a", "z"]], 0).order.concat(SR([["1"], ["2", "a"]], 1).order), [1, 3, 0, 2, 1, 0]);
  eq("정렬 - 합친 칸이 있으면 하지 않는다(페이지와 같다 - 까닭 merge)", [SR([["a"], ["b"]], 0, { merges: [{ r: 0, c: 0, rs: 2, cs: 1 }] }), SR([["a"]], 0, { merges: [{ r: 0, c: 0, rs: 1, cs: 1 }] }).reason], [{ order: null, reason: "merge" }, ""]);
}

console.log(`\n${n - fail}/${n} 통과`);
process.exit(fail ? 1 : 0);
