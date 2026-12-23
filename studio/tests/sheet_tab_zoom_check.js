// 시트 탭마다 배율(엑셀 sheetView zoomScale) 시험 - 화면 · 서버 없이 sheet.js 원문에서 순수 함수를 떼어 node 로 확인.
// tabZoom(탭 → 배율) · zoomPut(100% = 필드 없음) · zoomFit(선택 영역에 맞춤) · applyTabZoom(탭 전환 · 밖의 변경 때만 다시 맞춤) · keepZoom(실행 취소 기록 밖) + 배선
// node studio/tests/sheet_tab_zoom_check.js
const fs = require("fs"), path = require("path"), dir = path.join(__dirname, "..");
let n = 0, bad = 0;
const J = JSON.stringify;
const eq = (name, got, want) => { n++; const ok = J(got) === J(want); if (!ok) bad++; console.log(`${ok ? "PASS" : "FAIL"} ${name}${ok ? "" : " :: " + J(got) + " ≠ " + J(want)}`); };
const read = (f) => fs.readFileSync(path.join(dir, f), "utf8");
const src = read("sheet.js");
function fnOf(name, s = src) {
  const i = s.indexOf("function " + name + "("); if (i < 0) throw new Error("없음 " + name);
  let d = 0, j = s.indexOf("{", s.indexOf(")", i));
  for (; j < s.length; j++) { if (s[j] === "{") d++; else if (s[j] === "}") { d--; if (!d) break; } }
  return s.slice(i, j + 1);
}
// applyTabZoom 은 Z · ZT · #gridIn · renderZoom 을 쓴다 - 가짜로 둘러싼다
const F = new Function(`let Z = 1, ZT = null; const box = { style: { zoom: "" } }, $ = () => box; let shown = 0; const renderZoom = () => { shown++; };
${fnOf("tabZoom")}\n${fnOf("zoomPut")}\n${fnOf("zoomFit")}\n${fnOf("applyTabZoom")}\n${fnOf("keepZoom")}
return { tabZoom, zoomPut, zoomFit, applyTabZoom, keepZoom, get Z() { return Z; }, set Z(v) { Z = v; }, get ZT() { return ZT; }, set ZT(v) { ZT = v; }, box, get shown() { return shown; } };`)();

eq("tabZoom - zoom % → 배율 · 없음 · 범위 밖(5 · 500) · 글 = 100%", [F.tabZoom({ zoom: 85 }), F.tabZoom({ zoom: 10 }), F.tabZoom({ zoom: 400 }), F.tabZoom({}), F.tabZoom({ zoom: 5 }), F.tabZoom({ zoom: 500 }), F.tabZoom({ zoom: "abc" }), F.tabZoom(null)], [0.85, 0.1, 4, 1, 1, 1, 1, 1]);
{
  const a = { zoom: 150 }, b = {}, c = {};
  eq("zoomPut - 100% 는 필드를 지운다(있을 때만 바뀜) · 같은 값은 그대로 · % 정수", [F.zoomPut(a, 1), "zoom" in a, F.zoomPut(b, 1), F.zoomPut(c, 1.15), c.zoom, F.zoomPut(c, 1.15), F.zoomPut(c, 0.1), c.zoom], [true, false, false, true, 115, false, true, 10]);
}
eq("zoomFit - 들어가는 배율 · 1% 내림 · 10~400% · 잘못된 값 = 100%", [F.zoomFit(1000, 500, 800, 600), F.zoomFit(100, 50, 800, 600), F.zoomFit(100000, 100, 800, 600), F.zoomFit(0, 10, 800, 600)], [0.8, 4, 0.1, 1]);
// 탭 전환 · 다시 그리기 - 바뀔 때만 Z 를 맞춘다
const t1 = { id: "t01", zoom: 150 }, t2 = { id: "t02" };
eq("탭 전환 - t01(150%) → Z 1.5 · #gridIn zoom", [F.applyTabZoom(t1), F.Z, F.box.style.zoom], [true, 1.5, "1.5"]);
eq("같은 탭 다시 그리기 - 그대로(false)", [F.applyTabZoom(t1), F.Z], [false, 1.5]);
eq("탭 전환 - t02(필드 없음) → 100% · zoom 스타일 비움", [F.applyTabZoom(t2), F.Z, F.box.style.zoom], [true, 1, ""]);
F.Z = 2; F.ZT = { id: "t02", z: 1 };  // 미리 보기(문서를 못 고치는 화면)에서 바꾼 배율 - 탭 값은 그대로
eq("미리 보기 - 이 화면에서 바꾼 배율은 다시 그려도 유지(탭 값이 그대로면)", [F.applyTabZoom(t2), F.Z], [false, 2]);
t2.zoom = 50;
eq("그 탭의 zoom 이 밖에서 바뀌면(다른 창 · 다시 읽기) 그 값으로", [F.applyTabZoom(t2), F.Z], [true, 0.5]);
{
  const back = { sheets: [{ id: "t01", zoom: 85 }, { id: "t02" }, { id: "t09", zoom: 70 }] }, cur = { sheets: [{ id: "t01" }, { id: "t02", zoom: 120 }] };
  F.keepZoom(back, cur);
  eq("keepZoom - 실행 취소로 돌아갈 판의 탭 배율 = 지금 값(지운 것은 지우고 · 지금 없는 탭은 그 판 그대로)", back.sheets.map((t) => t.zoom === undefined ? null : t.zoom), [null, 120, 70]);
}

// ---- 배선(정적)
const sz = fnOf("setZoom");
eq("setZoom - 10~400% · 지금 탭에 zoomPut · 미리 보기 아니면 자동 저장(debounce) · 실행 취소 기록 없음(snapshot · mutate 없음)", [/Math\.max\(0\.1, Math\.min\(4, z\)\)/.test(sz), /if \(!PREVIEW\) \{ if \(zoomPut\(sh, z\)\) \{ S\.dirty = true; setStatus\("dirty", "저장 대기"\); scheduleSave\(\); \}/.test(sz), /snapshot\(|mutate\(/.test(sz)], [true, true, false]);
eq("옛 편집기 기억(localStorage sheetZoom-<id>)은 더 쓰지 않는다", /LS\.(?:get|set)\(`sheetZoom-/.test(src), false);
eq("renderGrid - 첫머리에서 applyTabZoom(Z 를 먼저 맞추고 격자 크기 · 틀 고정 · 가상 스크롤)", /const sh = sheet\(\); applyTabZoom\(sh\);[^\n]*\n\s*const \{ rows, cols \} = P0 \|\| viewDims\(sh\)/.test(fnOf("renderGrid")), true);
eq("실행 취소 · 다시 실행 - HIST apply 가 keepZoom(배율은 기록 밖 - 계산 옵션과 같은 급)", /apply: \(deck\) => \{[^\n]*keepZoom\(deck, S\.deck\); S\.deck = deck;/.test(src), true);
eq("문서를 열 때 - ZT 를 비워 탭 값으로(옛 기억 · 첫 탭 기준 없음) · 미리 보기도", [/if \(!keepView\) ZT = null;/.test(src), /S\.ti = 0; ZT = null;/.test(src)], [true, true]);
eq("배율 표시 메뉴 - 400~25% · 선택 영역에 맞춤 · 사용자 지정(10~400)", [/\$\("#zoomPct"\)\.onclick = \(e\) => zoomMenu\(e\.currentTarget\)/.test(src), /\[400, 200, 150, 125, 100, 90, 75, 50, 25\]/.test(fnOf("zoomMenu")), /선택 영역에 맞춤", act: \(\) => zoomToSel\(\)/.test(fnOf("zoomMenu")), /p >= 10 && p <= 400/.test(fnOf("zoomMenu"))], [true, true, true, true]);
eq("탭 복제 = clone(sh)(배율도 복사) · 새 탭은 zoom 없음(100%)", [/label: "복제", act: \(\) => mutate\(\(\) => \{ const c = clone\(sh\);/.test(src), /function addTab\(\) \{ mutate\(\(\) => \{ S\.deck\.sheets\.push\(\{ id: newTabId\(\), name: newTabName\(\), cells: \{\} \}\)/.test(src)], [true, true]);
const dd = read("deckdiff.py"), tx = dd.slice(dd.indexOf("TAB_EXTRA = "), dd.indexOf("\n\n", dd.indexOf("TAB_EXTRA = ")));
eq("변경 원장 - 탭 비교 항목(TAB_EXTRA)에 zoom 없음(배율만 바꾼 저장은 변경으로 세지 않는다)", [tx.length > 0, /"zoom"/.test(tx)], [true, false]);
eq("그림 행 늘리기(drawNeed)는 문서 좌표 - 배율 Z 를 쓰지 않는다", /\bZ\b/.test(fnOf("drawNeed")), false);
eq("그림 속성 배율은 '크기 배율(%)'(화면 확대/축소와 다른 이름)", /크기 배율\(%\)<\/label>/.test(read("sheetside.js") + read("nexa-shape.js")) && /NexaShape\.sizeRows\([^\n]*picture: true/.test(read("sheetside.js")), true);
const ex = read("export_xlsx.py"), im = read("sheet_import.py");
eq("XLSX - 내보내기 set_zoom(100 이 아닐 때) · 가져오기 zoomScale(100 이 아닐 때만 필드)", [/t\.get\("zoom"\)\) and 10 <= t\["zoom"\] <= 400 and t\["zoom"\] != 100/.test(ex), /int\(zs\) != 100 and 10 <= int\(zs\) <= 400/.test(im)], [true, true]);
const en = read("i18n/en.js");
eq("i18n - 메뉴 · 창 글", ['"선택 영역에 맞춤"', '"사용자 지정…"', '"확대/축소"', '"확대/축소 비율(%) - 10~400"', '"10 ~ 400 사이의 수를 적으세요"'].map((k) => en.includes(k)), [true, true, true, true, true]);

console.log(`${bad ? "실패" : "통과"} ${n - bad}/${n}`);
if (bad) process.exit(1);
