// 시트 필터 ▼ 단추 자리 시험 - 화면 · 서버 없이 sheetx.js 원문에서 순수 함수(fltOff)를 떼어 node 로 확인 + 배선 정적 확인.
// 단추는 머리 칸(td) 안의 요소(칸과 한 몸 - 틀 고정 sticky · 스크롤 · 가상 스크롤에서 어긋나지 않는다). 스크롤 이벤트로 좌표를 다시 계산하지 않는다.
// node studio/tests/sheet_filter_btn_check.js
const fs = require("fs"), path = require("path"), dir = path.join(__dirname, "..");
let n = 0, bad = 0;
const J = JSON.stringify;
const eq = (name, got, want) => { n++; const ok = J(got) === J(want); if (!ok) bad++; console.log(`${ok ? "PASS" : "FAIL"} ${name}${ok ? "" : " :: " + J(got) + " ≠ " + J(want)}`); };
const sx = fs.readFileSync(path.join(dir, "sheetx.js"), "utf8"), sj = fs.readFileSync(path.join(dir, "sheet.js"), "utf8"), html = fs.readFileSync(path.join(dir, "sheet.html"), "utf8");
function fnOf(src, name) {  // "  function name(" 부터 짝이 맞는 닫는 중괄호까지
  const i = src.indexOf("  function " + name + "("); if (i < 0) throw new Error("없음 " + name);
  let d = 0, j = src.indexOf("{", i);
  for (; j < src.length; j++) { if (src[j] === "{") d++; else if (src[j] === "}") { d--; if (!d) break; } }
  return src.slice(i, j + 1);
}
const fltOff = new Function(`${fnOf(sx, "fltOff")}\nreturn fltOff;`)();

// 격자: 열 x = 40, 140, 240, 340 (너비 100) · 행 y = 24, 44, 64 (높이 20)
const R = (x, y, w, h) => ({ x, y, w, h });
eq("한 칸 - 칸 안쪽 오른쪽 아래에 바로 붙는다(0 · 0)", fltOff(R(140, 44, 100, 20), R(140, 44, 100, 20), false, false), { right: 0, bottom: 0 });
eq("틀 고정 경계 칸(fzr · fzc - 2px 선) - 1px 덜 띄워 칸 끝 1px 안(옛 자리와 같다)", fltOff(R(140, 44, 100, 20), R(140, 44, 100, 20), true, true), { right: -1, bottom: -1 });
eq("고정 행 경계만(fzr)", fltOff(R(140, 44, 100, 20), R(140, 44, 100, 20), false, true), { right: 0, bottom: -1 });
// 병합 B2:D3(가로 3열 · 세로 2행) - 머리 행 = 2행(위쪽), 열마다 그 열의 오른쪽 끝 · 머리 행 아래 끝에
const M = R(140, 44, 300, 40);
eq("병합 머리 칸 - 첫 열(B) 단추는 오른쪽 두 열만큼 · 아래 한 행만큼 띄운다", fltOff(M, R(140, 44, 100, 20), false, false), { right: 200, bottom: 20 });
eq("병합 머리 칸 - 가운데 열(C)", fltOff(M, R(240, 44, 100, 20), false, false), { right: 100, bottom: 20 });
eq("병합 머리 칸 - 끝 열(D) = 칸 오른쪽 끝", fltOff(M, R(340, 44, 100, 20), false, false), { right: 0, bottom: 20 });
eq("병합 + 틀 고정 경계 - 선 몫(1px)만 덜", fltOff(M, R(340, 44, 100, 20), true, true), { right: -1, bottom: 19 });
eq("숨긴 열 다음(너비 0 열을 건너 뛴 병합) - 너비 차이만", fltOff(R(140, 44, 200, 20), R(140, 44, 100, 20), false, false), { right: 100, bottom: 0 });
eq("확대와 무관 - 격자 px 그대로(#gridIn zoom 이 같이 키운다)", fltOff(R(70.5, 22, 50.25, 10), R(70.5, 22, 50.25, 10), false, false), { right: 0, bottom: 0 });

// 배선(정적)
const rfb = fnOf(sx, "renderFilterBtns"), pfb = fnOf(sx, "placeFilterBtns");
eq("단추는 머리 칸 td 안에 넣는다(겹층 #gridIn 에 붙이지 않는다)", [/td\.insertAdjacentHTML\("beforeend"/.test(rfb), /gridIn/.test(rfb)], [true, false]);
eq("단추 자리는 right · bottom(칸 기준) - left · top 좌표 · data-x/y 없음", [/right:\$\{o\.right\}px;bottom:\$\{o\.bottom\}px/.test(rfb), /data-x|left:/.test(rfb)], [true, false]);
eq("병합 머리 칸 = 병합 시작 칸 td 에", /x\.mergeAt\(sh, g\.r1, c\)/.test(rfb) && /td\[data-r="\$\{a\.r1\}"\]\[data-c="\$\{a\.c1\}"\]/.test(rfb), true);
eq("tbody 에 fltLay(옛 선택자 #fltLay .flt 유지)", /body\.id = "fltLay"/.test(rfb), true);
eq("스크롤 때 옮기는 목록에서 필터 단추가 빠졌다(유효성 표지만)", [/\.flt/.test(pfb), /#dvLay i, #dvBtn\[data-fr\]/.test(pfb)], [false, true]);
eq("격자를 다시 그리면 끝에서 단추를 다시 붙인다(가상 스크롤 · 확대)", /renderMarks\(\); renderDrawings\(\);\n    if \(window\.NexaSheetX && NexaSheetX\.renderFilterBtns\) NexaSheetX\.renderFilterBtns\(\);/.test(fnOf(sj, "renderGrid")), true);
eq("NexaSheetX 에 renderFilterBtns 공개", /placeFilterBtns, renderFilterBtns,/.test(sx), true);
eq("두 번 누름 · 오른쪽 클릭이 머리 칸으로 새지 않는다", /\["dblclick", "contextmenu"\]\) document\.addEventListener\(ev, \(e\) => \{ if \(e\.target\.closest && e\.target\.closest\("#fltLay \.flt"\)\)/.test(sx), true);
eq("CSS - 스크롤 쪽 머리 칸은 relative(고정 칸 sticky 는 그대로) · 단추 z-index 없음(고정 칸 밑으로 들어간다)",
  [/#grid td\.fh:not\(\.fz\) \{ position: relative; \}/.test(html), /#grid td\.fh:not\(\.ovs\) \{ overflow: visible; \}/.test(html), /#fltLay \.flt \{[^}]*z-index/.test(html)], [true, true, false]);

console.log(`\n${n - bad}/${n} 통과`);
process.exit(bad ? 1 : 0);
