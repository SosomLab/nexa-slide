// i18n 검사 - 언어 파일(studio/i18n/*.js) 문법 + 사전 중복 키 + 엔진(i18n.js) 로드 + 대표 문구 번역. 실패하면 종료 코드 1. (docs/dev/i18n.md)
const fs = require("fs"), vm = require("vm"), path = require("path");
const STUDIO = path.join(__dirname, "..");
const files = fs.readdirSync(path.join(STUDIO, "i18n")).filter((f) => f.endsWith(".js")).sort().map((f) => path.join(STUDIO, "i18n", f));
let bad = 0;
for (const f of [...files, path.join(STUDIO, "i18n.js")]) new vm.Script(fs.readFileSync(f, "utf8"), { filename: f });
console.log("syntax ok", files.map((f) => path.basename(f)).join(" "));
const w = { addEventListener() {}, location: { search: "?lang=en" }, navigator: { language: "ko" }, localStorage: { getItem: () => null, setItem() {} },
  document: { body: null, addEventListener() {}, documentElement: {} }, confirm() {}, prompt() {}, alert() {}, MutationObserver: class { observe() {} }, CustomEvent: class {}, WeakMap, URLSearchParams };
w.window = w; vm.createContext(w);
for (const f of files) vm.runInContext(fs.readFileSync(f, "utf8"), w);
vm.runInContext(fs.readFileSync(path.join(STUDIO, "i18n.js"), "utf8"), w);
for (const [lang, loc] of Object.entries(w.NEXA_LOCALES)) console.log("lang", lang, "keys", Object.keys(loc.dict).length, "patterns", loc.patterns.length);
// 중복 키 - 모든 언어 파일의 "키": "값" 리터럴을 세어 둘 이상이면 중복(한 파일 안이든 파일 사이든)
const cnt = new Map();
for (const f of files) for (const m of fs.readFileSync(f, "utf8").matchAll(/"((?:[^"\\]|\\.)*)": "(?:[^"\\]|\\.)*"/g)) cnt.set(m[1], (cnt.get(m[1]) || 0) + 1);
const dups = [...cnt].filter(([, n]) => n > 1).map(([k]) => k);
console.log("dups", dups);
if (dups.length) bad = 1;
for (const s of ["세션 없음 · 마지막 · claude haiku · 10/14 17:41 · 사용자 중지", "슬라이드 3 전체에 대한 요청 - 예: 이 표를 두 장으로 나눠 줘 (Enter = 남기기, Shift+Enter = 줄바꿈)", "슬라이드 1 · s01 · 레이아웃 cover",
  "덱 전체 ERROR 0 · WARNING 0 · 템플릿 lecture · 최소 default 11pt", "archive · lecture 바탕", "board-decision · 템플릿 brief", "요청 3개 보내기", "변경1", "템플릿: 강의 교재 — Material v2", "Claude Code: 설치됨 · 로그인됨 2.1.300 · Codex CLI: 미설치 (미확인)"]) {
  const v = w.I18N.t(s); console.log(" ", s, "→", v); if (v === s) bad = 1;
}
// PG-172i - 사용자 글이 든 알림은 묶음을 번역하지 않음("whole" 패턴) · 조각 번역이 필요한 알림은 그대로 조각 번역
for (const [s, want] of [["찾을 수 없는 링크 대상: #없는탭!A1 · 닫기", "Link target not found: #없는탭!A1 · 닫기"], ["열 수 없는 링크 주소: 닫기 · 저장", "Cannot open link address: 닫기 · 저장"],
  ["PowerPoint 도형을 붙였습니다 - 바꾸지 못한 것: 차트 · 그림", "Pasted the PowerPoint shapes - could not convert: Chart · Image"],
  ["개체 2개를 붙였습니다 · 그림 1개는 가져오지 못했습니다", "Pasted 2 object(s) · Could not bring in 1 picture(s)"], ["시작 페이지 · 포트 3", "Start page · Port 3"], ["차트 1개는 그림으로 붙였습니다 · 그림 1개는 가져오지 못했습니다", "Pasted 1 chart(s) as pictures · could not bring in 1 picture(s)"]]) {
  const v = w.I18N.t(s); const ok = v === want; console.log(ok ? "  ok" : "  FAIL", s, "→", v); if (!ok) bad = 1;
}
// PG-194 - 0.25.245 분리형 단추 · 크기 칸의 풍선말(이름 - 값)은 이름과 값을 따로 번역(값에 ' · ' 가 있어도 조각 번역보다 먼저)
for (const [s, want] of [["글자색 - #ff0000", "Text color - #ff0000"], ["글자색 - 마지막 설정 다시 적용", "Text color - reapply the last setting"], ["셀 테두리 - 고르기", "Cell borders - choose"],
  ["선 모양(굵기 · 모양) - 1pt · 실선", "Line style (width · dash) - 1pt · Solid"], ["셀 테두리 - 모두 · 1pt · 실선", "Cell borders - All · 1pt · Solid"],
  ["채우기 - 지금 없음 (색 고르기)", "Fill - now None (pick a color)"], ["글자 크기(pt) - 목록", "Font size (pt) - list"], ["글자 크기(pt) 목록", "Font size (pt) list"], ["최근 쓴 색", "Recent colors"]]) {
  const v = w.I18N.t(s); const ok = v === want; console.log(ok ? "  ok" : "  FAIL", s, "→", v); if (!ok) bad = 1;
}
// 0.26.61 개체 링크 풍선말 - 슬라이드 전용 '슬라이드 … 로 이동' 이 일반 개체 링크 패턴(페이지 #책갈피 · 시트 #탭!A1)에 가리지 않는다 · 열기 · 없는 대상 알림
for (const [s, want] of [["Ctrl+클릭 = 슬라이드 #3 로 이동", "Ctrl+click = go to slide #3"], ["Ctrl+클릭 = #intro 로 이동", "Ctrl+click = go to #intro"], ["Ctrl+클릭 = #Sheet2!A1 로 이동", "Ctrl+click = go to #Sheet2!A1"],
  ["Ctrl+클릭 = https://a.b 열기", "Ctrl+click = open https://a.b"], ["그런 슬라이드가 없습니다: #99", "No such slide: #99"], ["그런 탭 · 칸이 없습니다: #없는탭!A1", "No such tab or cell: #없는탭!A1"],
  ["열 수 없는 링크: javascript:x", "Cannot open link: javascript:x"], ["열 수 없는 링크 주소: x · y", "Cannot open link address: x · y"]]) {
  const v = w.I18N.t(s); const ok = v === want; console.log(ok ? "  ok" : "  FAIL", s, "→", v); if (!ok) bad = 1;
}
// 0.26.71 영어 화면에 남던 UI 문구 - 맞춤 단추 까닭 · 변경 탭 최근 수정 대상(제목은 사용자 글 그대로) · 작업 공간 행 · 모델 칸 · 메뉴 제목 · 적용 글꼴 줄
for (const [s, want] of [["가로 간격 같게 - 셋 이상 고른 뒤 쓸 수 있습니다", "Distribute horizontally - Select three or more first"], ["왼쪽 맞춤 - 맞출 개체를 고른 뒤 쓸 수 있습니다", "Align left - Select objects to align first"],
  ["(슬라이드) - 위치·크기", "(slide) - Position · size"], ["매출 · 2분기 - 위치·크기·요소 순서·부", "매출 · 2분기 - Position · size · Element order · Part"],
  ["C:\\x\\자료 · 1 - 누르면 새 탭에서 열립니다(Shift+누름 = 이 탭에서)", "C:\\x\\자료 · 1 - click to open in a new tab (Shift+click = this tab)"],
  ["(기본 opus)", "(default opus)"], ["(기본: opus)", "(default opus)"], ["(기본 opus — 작업 공간)", "(default opus — workspace)"], ["기본 모델 출처: 전역", "Default model source: global"],
  ["커밋", "Commit"], ["표 e01", "Table e01"], ["요소 3개", "3 elements"], ["적용 글꼴 · 본문 ·", "Applied font · Body ·"]]) {
  const v = w.I18N.t(s); const ok = v === want; console.log(ok ? "  ok" : "  FAIL", s, "→", v); if (!ok) bad = 1;
}
if (w.I18N.options().length < 3) bad = 1;
process.exit(bad);
