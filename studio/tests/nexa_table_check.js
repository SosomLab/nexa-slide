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
const tb = (rows) => ({ rows: rows.map((cells) => ({ cells: cells.map((x) => ({ id: x[0], colSpan: x[1] || 1, rowSpan: x[2] || 1 })) })) });
const lay = (t, o) => { const r = T.layout(t, o); return [r.cells.map((x) => [x.td.id, x.r, x.c, x.rs, x.cs]), r.rows, r.cols]; };
eq("배치 - 합친 칸이 없으면 줄·칸 순서대로", lay(tb([[["a"], ["b"]], [["c"], ["d"]]])), [[["a", 0, 0, 1, 1], ["b", 0, 1, 1, 1], ["c", 1, 0, 1, 1], ["d", 1, 1, 1, 1]], 2, 2]);
eq("배치 - 세로로 합친 칸 아래 행은 그 자리를 건너뛴다", lay(tb([[["a", 1, 2], ["b"]], [["c"]]])), [[["a", 0, 0, 2, 1], ["b", 0, 1, 1, 1], ["c", 1, 1, 1, 1]], 2, 2]);
eq("배치 - 가로로 합친 칸 뒤는 그만큼 밀린다", lay(tb([[["a", 2], ["b"]], [["c"], ["d"], ["e"]]])), [[["a", 0, 0, 1, 2], ["b", 0, 2, 1, 1], ["c", 1, 0, 1, 1], ["d", 1, 1, 1, 1], ["e", 1, 2, 1, 1]], 2, 3]);
eq("배치 - rowspan 이 표 끝을 넘으면: 그대로(행이 늘어난다) · clip 이면 끝까지만", [lay(tb([[["a", 1, 5], ["b"]]])), lay(tb([[["a", 1, 5], ["b"]]]), { clip: true })], [[[["a", 0, 0, 5, 1], ["b", 0, 1, 1, 1]], 5, 2], [[["a", 0, 0, 1, 1], ["b", 0, 1, 1, 1]], 1, 2]]);
eq("배치 - 상한 maxCs · maxRs", lay(tb([[["a", 999, 999]], [], []]), { maxCs: 50, maxRs: 2 }), [[["a", 0, 0, 2, 50]], 3, 50]);
eq("배치 - 빈 표", lay(tb([])), [[], 0, 0]);

// 글 격자 → HTML 표
eq("HTML - 글은 이스케이프 · 칸 안 줄바꿈은 엑셀 표기", T.toHtml([["a<b", "c\nd"]]), '<table><tr><td>a&lt;b</td><td>c<br style="mso-data-placement:same-cell">d</td></tr></table>');
const g = [["a", "", "b"], ["", "", "c"]]; g.spans = [{ r: 0, c: 0, rs: 2, cs: 2 }];
eq("HTML - 합친 칸은 왼쪽 위에 colspan·rowspan, 덮인 자리는 안 적는다", T.toHtml(g), '<table><tr><td colspan="2" rowspan="2">a</td><td>b</td></tr><tr><td>c</td></tr></table>');

console.log(`\n${n - fail}/${n} 통과`);
process.exit(fail ? 1 : 0);
