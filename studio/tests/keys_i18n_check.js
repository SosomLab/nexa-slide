// 단축키 도움말 표(공용 ROW · 시트 · 페이지 · 슬라이드)의 글 조각이 영어 사전(en.js + en.keys.js)으로 모두 바뀌는지 - PG-132 · bundle114(개발 세션 검사 스크립트를 시험으로 옮김).  node keys_i18n_check.js
// i18n.js 가 DOM 에서 보는 단위(= <kbd> 사이에서 잘린 텍스트 노드)로 I18N.t 를 돌려, 한글이 남는 조각을 적는다.
const fs = require("fs"), path = require("path"), vm = require("vm");
const dir = path.join(__dirname, "..");
const win = { confirm: () => true, prompt: () => "", alert: () => {}, NEXA_LOCALES: undefined };
const ctx = {
  window: win, navigator: { language: "en-US" }, location: { search: "?lang=en" }, localStorage: { getItem: () => null, setItem: () => {} },
  URLSearchParams, WeakMap, Set, CustomEvent: function () {}, MutationObserver: function () { this.observe = () => {}; },
  document: { body: null, title: "", documentElement: { getAttribute: () => null }, addEventListener: () => {}, dispatchEvent: () => {} },
};
vm.createContext(ctx);
const run = (f) => vm.runInContext(fs.readFileSync(path.join(dir, f), "utf8"), ctx, { filename: f });
// 사전은 window.NEXA_LOCALES 에 - 브라우저에서는 window 가 전역이라 같은 이름으로 보이게 한다
Object.defineProperty(ctx, "NEXA_LOCALES", { get: () => win.NEXA_LOCALES, set: (v) => { win.NEXA_LOCALES = v; } });
for (const f of ["i18n/en.js", "i18n/en.pages.js", "i18n/en.keys.js", "i18n/en.cmd.js", "i18n.js", "nexa-keys.js"]) run(f);  // en.cmd.js - 기능 찾기 줄(NexaKeys.ROW.cmd) · 넣기 줄의 글
Object.assign(win.NEXA_LOCALES.en.dict, win.NEXA_LOCALES.en.keys);  // 단축키 창 안 = 전용 사전을 먼저 본다
const I18N = win.I18N, ROW = win.NexaKeys.ROW;
const rowsOf = (file) => {  // 화면 js 의 NexaKeys.set([...], { typing … 에서 표만 꺼낸다
  const src = fs.readFileSync(path.join(dir, file), "utf8"), a = src.indexOf("NexaKeys.set([") + "NexaKeys.set(".length, b = src.indexOf(", { typing: () => true });", a);
  if (a < 20 || b < 0) throw new Error("표를 못 찾음 " + file);
  return vm.runInNewContext(src.slice(a, b), { NexaKeys: { ROW } });
};
const pieces = (html) => html.replace(/<kbd>[\s\S]*?<\/kbd>/g, "\u0000").split("\u0000").map((s) => s.replace(/<[^>]+>/g, ""));
let n = 0, bad = 0; const miss = new Set();
const slideRows = () => { const src = fs.readFileSync(path.join(dir, "studio.js"), "utf8"), a = src.indexOf("const HELP = [") + "const HELP = ".length, e = src.indexOf("\n  ];", a); return vm.runInNewContext(src.slice(a, e + 4), { NexaKeys: { ROW } }); };
for (const [name, rows] of [["공용", Object.values(ROW)], ["시트", rowsOf("sheet.js")], ["페이지", rowsOf("page.js")], ["슬라이드", slideRows()]]) {
  for (const [a, b] of rows) for (const s of [a, ...pieces(b)]) {
    if (!/[가-힣]/.test(s)) continue;
    n++; const out = I18N.t(s);
    if (/[가-힣]/.test(out)) { bad++; miss.add(`${name}: ${JSON.stringify(s.trim())} → ${JSON.stringify(out.trim())}`); }
  }
}
for (const s of ["단축키", "아무 곳이나 누르거나 Esc 로 닫기"]) { n++; if (/[가-힣]/.test(I18N.t(s))) { bad++; miss.add("창: " + s); } }
console.log(`조각 ${n}개 · 한글이 남는 것 ${bad}개`);
[...miss].forEach((s) => console.log("  " + s));
process.exit(bad ? 1 : 0);
