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
const { fltOff, dvOff } = new Function(`${fnOf(sx, "fltOff")}\n${fnOf(sx, "dvOff")}\nreturn { fltOff, dvOff };`)();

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
const rfb = fnOf(sx, "renderFilterBtns"), rdv = fnOf(sx, "renderDv"), dvm = fnOf(sx, "dvMarks"), scroll = fnOf(sj, "onGridScroll");
eq("단추는 머리 칸 td 안에 넣는다(겹층 #gridIn 에 붙이지 않는다)", [/td\.insertAdjacentHTML\("beforeend"/.test(rfb), /gridIn/.test(rfb)], [true, false]);
eq("단추 자리는 right · bottom(칸 기준) - left · top 좌표 · data-x/y 없음", [/right:\$\{o\.right\}px;bottom:\$\{o\.bottom\}px/.test(rfb), /data-x|left:/.test(rfb)], [true, false]);
eq("병합 머리 칸 = 병합 시작 칸 td 에", /x\.mergeAt\(sh, g\.r1, c\)/.test(rfb) && /td\[data-r="\$\{a\.r1\}"\]\[data-c="\$\{a\.c1\}"\]/.test(rfb), true);
eq("tbody 에 fltLay(옛 선택자 #fltLay .flt 유지)", /body\.id = "fltLay"/.test(rfb), true);
eq("스크롤 때 좌표를 옮기는 길이 없다(placeFilterBtns 없음 · onGridScroll 에서 부르지 않음)", [/function placeFilterBtns/.test(sx), /placeFilterBtns/.test(sj), /placeFilterBtns/.test(scroll)], [false, false, false]);
eq("격자를 다시 그리면 끝에서 칸 안 표지를 다시 붙인다(가상 스크롤 · 확대)", /renderMarks\(\); renderDrawings\(\);\n    if \(window\.NexaSheetX && NexaSheetX\.onGrid\) NexaSheetX\.onGrid\(\);/.test(fnOf(sj, "renderGrid")), true);
eq("NexaSheetX.onGrid = 필터 ▼ → 유효성 ▼ → 목록 밖 값(필터가 먼저 - 유효성 ▼ 가 필터 ▼ 를 비켜 선다)", /renderFilterBtns, onGrid: \(\) => \{ renderFilterBtns\(\); renderDv\(\); dvMarks\(\);( \w+\(\);)* \},/.test(sx), true);
eq("두 번 누름 · 오른쪽 클릭이 칸으로 새지 않는다(필터 ▼ · 유효성 ▼)", /\["dblclick", "contextmenu"\]\) document\.addEventListener\(ev, \(e\) => \{ if \(e\.target\.closest && e\.target\.closest\("#fltLay \.flt, #dvBtn"\)\)/.test(sx), true);
eq("CSS - 스크롤 쪽 머리 칸은 relative(고정 칸 sticky 는 그대로) · 단추 z-index 없음(고정 칸 밑으로 들어간다)",
  [/#grid td\.fh:not\(\.fz\) \{ position: relative; \}/.test(html), /#grid td\.fh:not\(\.ovs\) \{ overflow: visible; \}/.test(html), /#fltLay \.flt \{[^}]*z-index/.test(html)], [true, true, false]);


// 유효성 ▼ · 목록 밖 값 표지(칸 안)
eq("유효성 ▼ 자리 - 채우기 손잡이 · 칸 테두리를 비켜 오른쪽 5 · 아래 2", dvOff(false), { right: 5, bottom: 2 });
eq("유효성 ▼ 자리 - 같은 칸에 필터 ▼ 가 있으면 그 왼쪽(17)", dvOff(true), { right: 17, bottom: 2 });
eq("유효성 ▼ 는 활성 칸(병합이면 시작 칸) td 안 · right/bottom · 겹층 좌표 없음", [/x\.mergeAt\(sh, S\.cur\.r, S\.cur\.c\)/.test(rdv), /td\.appendChild\(b\)/.test(rdv), /right: o\.right \+ "px", bottom: o\.bottom \+ "px"/.test(rdv), /left:|paneOf|data-x|\.x \+/.test(rdv)], [true, true, true, false]);
eq("유효성 ▼ - 감출 때(없음 · 편집 중 · 칸 없음)는 #gridIn 에 숨겨 둔다(늘 있다)", /const td = dv && !S\.edit \? /.test(rdv) && /if \(!td\) \{ b\.hidden = true; if \(b\.parentNode !== \$\("#gridIn"\)\) \$\("#gridIn"\)\.appendChild\(b\); return; \}/.test(rdv), true);
eq("Alt+↓ - 다시 그리는 사이 단추가 없어도 넘어지지 않는다", /\$\("#dvBtn"\) && !\$\("#dvBtn"\)\.hidden/.test(sx), true);
eq("목록 밖 값 = 칸 클래스 dvx(겹층 #dvLay · 절대 좌표 없음)", [/td\.classList\.add\("dvx"\)/.test(dvm), /dvLay|rectOf|style=/.test(dvm), /"#dvLay|id = "dvLay"/.test(sx)], [true, false, false]);
eq("CSS - 목록 밖 값은 왼쪽 위(메모 · 댓글 = 오른쪽 위와 안 겹침) · 유효성 ▼ z-index 없음 · 스크롤 쪽 칸 relative",
  [/#grid td\.dvx > \.cv::before \{[^}]*top: 0; left: 0;/.test(html), /#dvBtn \{[^}]*z-index/.test(html), /#grid td\.dvh:not\(\.fz\), #grid td\.dvx:not\(\.fz\) \{ position: relative; \}/.test(html), /#grid td\.nt::after \{[^}]*right: 0/.test(html)], [true, false, true, true]);

console.log(`\n${n - bad}/${n} 통과`);
process.exit(bad ? 1 : 0);
