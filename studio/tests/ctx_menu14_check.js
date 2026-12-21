// 표 칸 · 시트 칸 오른쪽 클릭 메뉴의 처음 화면 ≤ 14(DR-P29 · PG-195) - 화면 없이 원문에서 메뉴 항목을 만드는 함수를 떼어 가짜 상태로 돌린다.
//   슬라이드 = studio.js tableCtxItems + tableCtxMenu · 페이지 = page.js tableMenuItems · 시트 = sheet.js gridMenuItems
//   ① 처음 화면 단추 수(머리 · 구분선 제외 - ux7_test 가 '.menu button' 을 세는 것과 같다) ≤ 14 - 가장 많이 나오는 경우(범위 고름 · 메모 있음 · 댓글 켬)까지
//   ② 옛 항목(0.26.0 8ca5d43 의 메뉴 - 처음 화면이든 묶음 안이든)이 처음 화면 또는 묶음 안에 같은 문구 · 같은 단축키로 그대로 있다(빠진 것 0 · 새로 생긴 것은 묶음 이름뿐)
//   ③ 묶음 이름 · 차례 - 슬라이드와 페이지는 고르기 · 칸 · 모양 · 표 · 시트는 넣기
// 실행: node studio/tests/ctx_menu14_check.js
const fs = require("fs"), path = require("path");
const dir = path.join(__dirname, "..");
global.window = global;
for (const f of ["nexa-table.js", "nexa-shape.js"]) require(path.join(dir, f));
let fail = 0; const t = (n, c, d) => { console.log((c ? "PASS " : "FAIL ") + n + (c || d === undefined ? "" : " :: " + JSON.stringify(d))); if (!c) fail = 1; };

function cut(src, name) {  // "function name(" 부터 짝이 맞는 닫는 중괄호까지
  const i = src.indexOf("function " + name + "("); if (i < 0) throw new Error("없음 " + name);
  let d = 0; const j = src.indexOf("{", i);
  for (let k = j; k < src.length; k++) { if (src[k] === "{") d++; else if (src[k] === "}") { d--; if (!d) return src.slice(i, k + 1); } }
  throw new Error("짝 없음 " + name);
}
// 떼어 낸 함수가 쓰는 이름 - env 에 있으면 그 값, 전역(Math · Set · NexaShape …)이면 그것, 아니면 아무것도 안 하는 함수
function run(code, env) {
  const stub = () => undefined;
  const scope = new Proxy({}, { has: (o, k) => typeof k === "string", get: (o, k) => (k === Symbol.unscopables ? undefined : k in env ? env[k] : k in globalThis ? globalThis[k] : stub) });
  return new Function("__scope", `with (__scope) { ${code} }`)(scope);
}
const isBtn = (it) => it !== "-" && it && !it.h && !it.html;
const topCount = (items) => items.filter(isBtn).length;
function flat(items, out = []) { for (const it of items) if (isBtn(it)) { if (it.sub) flat(it.sub, out); else out.push(it.label + (it.key ? " [" + it.key + "]" : "")); } return out; }
const groups = (items) => items.filter((x) => isBtn(x) && x.sub).map((x) => x.label);
const CMT = { menuItem: () => ({ label: "새 댓글", key: "Ctrl+Alt+M" }) };

// ---------------------------------------------------------------- 슬라이드 표 칸
{
  const src = fs.readFileSync(path.join(dir, "studio.js"), "utf8");
  const mk = (cells, merged) => {
    const el = { id: "t1", type: "table", rows: [["a", "b", "c"], ["d", "e", "f"], ["g", "h", "i"]] };
    const S = { cell: { id: "t1", set: new Set(cells.map(([r, c]) => r + "," + c)), anchor: cells[0] } };
    const env = { S, cellList: () => [...S.cell.set].map((k) => k.split(",").map(Number)), tblDims: () => [3, 3], tblMerges: () => (merged ? [[0, 0, 0, 1]] : []), cellKey: (r, c) => r + "," + c };
    const F = run(`${cut(src, "tableCtxItems")}\n${cut(src, "tableCtxMenu")}\nreturn { tableCtxItems, tableCtxMenu };`, env);
    const obj = [{ h: "표 t1" }, { label: "복제", key: "Ctrl+D" }, { label: "지우기", key: "Delete" }, "-", { label: "이 요소에 요청 메모" }];
    return F.tableCtxMenu(F.tableCtxItems(el), obj, CMT.menuItem());
  };
  const one = mk([[1, 1]]), many = mk([[1, 1], [1, 2], [2, 1]], true);
  globalThis.__slideMenus = { one, many };
  for (const [n, m] of [["칸 하나", one], ["여러 칸 · 합친 칸", many]]) t(`슬라이드 표 칸(${n}) 처음 화면 ${topCount(m)} ≤ 14`, topCount(m) <= 14, topCount(m));
  t("슬라이드 묶음 = 고르기 · 칸 · 모양 · 표", groups(one).join() === "고르기,칸,모양,표", groups(one));
  t("슬라이드 '새 댓글'은 처음 화면", one.some((x) => x && x.label === "새 댓글"));
  t("슬라이드 '표 ›' 안에 개체 공용 항목(복제 · 요청 메모)", flat(one).includes("복제 [Ctrl+D]") && flat(one).includes("이 요소에 요청 메모"));
}

// ---------------------------------------------------------------- 페이지 표 칸
const PAGE_OLD = [  // 0.26.0(8ca5d43) page.js tableMenu - 칸 하나 · 고른 범위 있음(고른 칸의 글 지우기)
  "위에 행 넣기", "아래에 행 넣기", "왼쪽에 열 넣기", "오른쪽에 열 넣기", "행 지우기", "열 지우기", "고른 칸의 글 지우기 [Del]",
  "오른쪽 칸과 합치기", "아래 칸과 합치기", "칸 나누기…", "머리글 행",
  "행 전체 고르기", "열 전체 고르기", "표 전체 고르기",
  "행 위로 옮기기 [Alt+Shift+↑]", "행 아래로 옮기기 [Alt+Shift+↓]", "열 왼쪽으로 옮기기 [Alt+Shift+←]", "열 오른쪽으로 옮기기 [Alt+Shift+→]", "표 위로 옮기기", "표 아래로 옮기기",
  "칸 채우기(회색)", "테두리 없음(배치용 표)", "칸 사이 세로선만", "행 높이 고르게",
  "이 열로 정렬 - 오름차순", "이 열로 정렬 - 내림차순",
  "여기서 표 나누기", "위 표와 합치기", "표를 글로(칸 = 탭)", "표 지우기",
  "새 댓글 [Ctrl+Alt+M]",
];
{
  const src = fs.readFileSync(path.join(dir, "page.js"), "utf8");
  const tb = { id: "t1", type: "table", cols: [50, 50], rows: [{ id: "r0", head: true, cells: [{ id: "c00" }, { id: "c01" }] }, { id: "r1", cells: [{ id: "c10" }, { id: "c11" }] }] };
  const mk = (csel) => {
    const env = { S: { csel: csel ? { tid: "t1", ids: ["c10", "c11"] } : null }, CMT, blockAt: () => tb, blocks: () => [{ id: "p0" }, tb, { id: "p1" }],
      cellBoxes: () => [{ c: { id: "c10" }, col: 0 }], tPlain: () => true, spanFor: () => null, mergeTargets: () => ({ right: 1, below: -1 }), joinTarget: () => null };
    const F = run(`${cut(src, "tableMenuItems")}\nreturn tableMenuItems;`, env);
    return F("t1", "c10");
  };
  const base = mk(false), wide = mk(true);
  t(`페이지 표 칸 처음 화면 ${topCount(base)} ≤ 14`, topCount(base) <= 14, topCount(base));
  t(`페이지 표 칸(범위 고름 - '고른 칸의 글 지우기' 더) 처음 화면 ${topCount(wide)} ≤ 14`, topCount(wide) <= 14, topCount(wide));
  t("페이지 묶음 = 고르기 · 칸 · 모양 · 표(슬라이드와 같은 이름 · 차례)", groups(wide).join() === "고르기,칸,모양,표", groups(wide));
  // PG-134 ④ - 여러 칸을 골랐으면 '오른쪽 · 아래 칸과 합치기' 대신 '고른 칸 합치기' 하나 · 칸 › 에 '병합 풀기'(슬라이드와 같은 규칙 · 문구)
  const same = (now, want) => { const miss = want.filter((x) => !now.includes(x)), extra = now.filter((x) => !want.includes(x)); return { ok: !miss.length && !extra.length && now.length === want.length, miss, extra }; };
  const PAGE_NEW = ["행을 쪽에서 나누지 않기 (Word)", "칸 글 세로로", "칸 여백 (위 · 오른쪽 · 아래 · 왼쪽)…"];  // Word 충실도 3-4 - 모양 › 에 더한 것(처음 화면 수는 그대로)
  const WIDE = [...PAGE_OLD.filter((x) => x !== "오른쪽 칸과 합치기" && x !== "아래 칸과 합치기"), "고른 칸 합치기", "병합 풀기", ...PAGE_NEW], ONE = [...PAGE_OLD.filter((x) => x !== "고른 칸의 글 지우기 [Del]"), "병합 풀기", ...PAGE_NEW];
  const sw = same(flat(wide), WIDE), so = same(flat(base), ONE);
  t("페이지 옛 항목이 모두 그대로 - 여러 칸(합치기 둘 → '고른 칸 합치기' · '병합 풀기' 더)", sw.ok, sw);
  t("페이지 옛 항목이 모두 그대로 - 칸 하나('오른쪽 · 아래 칸과 합치기' 그대로 · '병합 풀기' 더)", so.ok, so);
  const SL = globalThis.__slideMenus, M = ["고른 칸 합치기", "오른쪽 칸과 합치기", "아래 칸과 합치기"], top = (m) => m.filter((x) => isBtn(x) && M.includes(x.label)).map((x) => x.label).join();
  t("합치기 처음 화면 문구 - 슬라이드 = 페이지(칸 하나 · 여러 칸)", top(SL.one) === top(base) && top(SL.many) === top(wide) && top(wide) === "고른 칸 합치기", [top(SL.one), top(base), top(SL.many), top(wide)]);
  const cellSub = (m) => (m.find((x) => isBtn(x) && x.label === "칸") || { sub: [] }).sub.filter(isBtn).map((x) => x.label);
  t("풀기 · 나누기 자리 - 두 화면 모두 칸 › 안에 '칸 나누기…' · '병합 풀기'", ["칸 나누기…", "병합 풀기"].every((k) => cellSub(SL.one).includes(k) && cellSub(base).includes(k)), [cellSub(SL.one), cellSub(base)]);
  t("페이지 처음 화면 = 넣기 · 지우기 · 합치기 · 새 댓글", ["위에 행 넣기", "아래에 행 넣기", "왼쪽에 열 넣기", "오른쪽에 열 넣기", "행 지우기", "열 지우기", "오른쪽 칸과 합치기", "아래 칸과 합치기", "새 댓글"].every((k) => base.some((x) => x && x.label === k)));
  t("페이지 없는 표 → null(메뉴 안 뜸)", run(`${cut(src, "tableMenuItems")}\nreturn tableMenuItems;`, { blockAt: () => null })("x", "y") === null);
}

// ---------------------------------------------------------------- 시트 칸
const SHEET_OLD = [  // 0.26.0(8ca5d43) sheet.js gridMenu - 메모 있는 칸
  "잘라내기 [Ctrl+X]", "복사 [Ctrl+C]", "붙여넣기 [Ctrl+V]", "내용 지우기 [Delete]", "셀 서식… [Ctrl+1]", "서식 지우기",
  "새 댓글 [Ctrl+Alt+M]", "메모 고치기… [Shift+F2]", "메모 지우기", "그림 넣기…",
  "도형 넣기 - 사각형", "도형 넣기 - 둥근 사각형", "도형 넣기 - 타원", "도형 넣기 - 선", "도형 넣기 - 화살표", "글 상자 넣기",
  "셀 병합", "삽입… [Ctrl++]", "삭제… [Ctrl+-]", "이 범위에 AI 요청 남기기",  // 하위 메뉴 '행·열 삽입·삭제…' → 엑셀 칸 메뉴와 같은 '삽입…' · '삭제…'(셀 삽입/삭제 창 - feat/sheet-rowcol-menu)
  "링크… [Ctrl+K]",  // 6e48cb2 칸 링크(엑셀 칸 메뉴의 링크) - 처음 화면은 여전히 ≤ 14(메모 있는 칸 = '메모 ›' 묶음으로 14)
];
{
  const src = fs.readFileSync(path.join(dir, "sheet.js"), "utf8");
  const mk = (note, g) => {
    const env = { S: { cur: { r: 0, c: 0 } }, G: { rows: 100, cols: 26 }, CMT, sheet: () => ({ name: "Sheet1" }), rangeName: () => "A1:B2", key: (r, c) => r + "," + c, cellObj: () => (note ? { note: "메모" } : {}), mergeAt: () => null };
    return run(`${cut(src, "selWhole")}\n${cut(src, "gridMenuItems")}\nreturn gridMenuItems;`, env)(g || { r1: 0, c1: 0, r2: 1, c2: 1 }, { x: 1, y: 1 });
  };
  const plain = mk(false), noted = mk(true), rowsSel = mk(true, { r1: 2, c1: 0, r2: 3, c2: 25 });
  t(`시트 칸 처음 화면 ${topCount(plain)} ≤ 14`, topCount(plain) <= 14, topCount(plain));
  t(`시트 칸(메모 있음 - '메모 ›' 묶음) 처음 화면 ${topCount(noted)} ≤ 14`, topCount(noted) <= 14, topCount(noted));
  t(`시트 칸(행 전체 고름 · 메모 있음) 처음 화면 ${topCount(rowsSel)} ≤ 14`, topCount(rowsSel) <= 14, topCount(rowsSel));
  t("시트 묶음 = 메모 없는 칸은 넣기 · 메모 있는 칸은 메모 · 넣기", groups(plain).join() === "넣기" && groups(noted).join() === "메모,넣기", [groups(plain), groups(noted)]);
  const now = flat(noted), miss = SHEET_OLD.filter((x) => !now.includes(x)), extra = now.filter((x) => !SHEET_OLD.includes(x));
  t("시트 옛 항목이 모두 그대로(문구 · 단축키 - 빠진 것 0 · 더 생긴 것 0)", !miss.length && !extra.length && now.length === SHEET_OLD.length, { miss, extra });
  t("시트 처음 화면 = 잘라내기 · 복사 · 붙여넣기 · 새 댓글 · 메모 · 병합 · 삽입… · 삭제…", ["잘라내기", "복사", "붙여넣기", "새 댓글", "메모", "셀 병합", "삽입…", "삭제…"].every((k) => noted.some((x) => x && x.label === k)) && plain.some((x) => x && x.label === "메모 넣기…"));
  t("시트 '메모 ›' 안 = 메모 고치기… [Shift+F2] · 메모 지우기", JSON.stringify(flat((noted.find((x) => isBtn(x) && x.label === "메모") || { sub: [] }).sub)) === JSON.stringify(["메모 고치기… [Shift+F2]", "메모 지우기"]));
  t("시트 '넣기 ›' 안 = 그림 · 도형 다섯 · 글 상자", (noted.find((x) => isBtn(x) && x.label === "넣기") || { sub: [] }).sub.filter(isBtn).length === 7);
  t("시트 행 전체를 골랐으면 칸 메뉴도 '삽입' · '삭제'(창 없이 바로 - 엑셀과 같다)", ["삽입", "삭제"].every((k) => rowsSel.some((x) => x && x.label === k)) && !rowsSel.some((x) => x && x.label === "삽입…"));
}
process.exit(fail);
