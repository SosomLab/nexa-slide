// 공용 메뉴 키 이동 시험 - NexaShell.menuStep(nexa-shell.js openMenu 의 ↓ ↑ Home End) - 화면 · 서버 없이 node 로.
// 짚은 것 없음 + End/Home/↑/↓ · 짚은 뒤 이동(끝에서 돌기) · 첫/마지막이 꺼진 항목 · 구분선 · 머리 사이 · 하위 묶음(‹ 돌아가기 포함) · 맡지 않는 키 · 배선 정적
// node studio/tests/menu_keys_check.js
const fs = require("fs"), path = require("path"), vm = require("vm"), dir = path.join(__dirname, "..");
let n = 0, bad = 0;
const J = JSON.stringify;
const eq = (name, got, want) => { n++; const ok = J(got) === J(want); if (!ok) bad++; console.log(`${ok ? "PASS" : "FAIL"} ${name}${ok ? "" : " :: " + J(got) + " ≠ " + J(want)}`); };

const src = fs.readFileSync(path.join(dir, "nexa-shell.js"), "utf8");
const ctx = vm.createContext({ console });
vm.runInContext(src, ctx);
const step = ctx.NexaShell.menuStep;
eq("내보냄 - NexaShell.menuStep 이 함수", typeof step, "function");

// ---------------------------------------------------------------- 1. 순수 계산(고를 수 있는 항목 수 n · 짚은 번호 at)
eq("짚은 것 없음 + End → 마지막", step(5, -1, "End"), 4);
eq("짚은 것 없음 + Home → 첫 항목", step(5, -1, "Home"), 0);
eq("짚은 것 없음 + ↓ → 첫 항목", step(5, -1, "ArrowDown"), 0);
eq("짚은 것 없음 + ↑ → 마지막", step(5, -1, "ArrowUp"), 4);
eq("짚은 뒤 End → 마지막", step(5, 1, "End"), 4);
eq("짚은 뒤 Home → 첫 항목", step(5, 3, "Home"), 0);
eq("↓ - 다음", step(5, 1, "ArrowDown"), 2);
eq("↓ - 마지막에서 처음으로 돈다", step(5, 4, "ArrowDown"), 0);
eq("↑ - 이전", step(5, 2, "ArrowUp"), 1);
eq("↑ - 처음에서 마지막으로 돈다", step(5, 0, "ArrowUp"), 4);
eq("항목 하나 - End · Home · ↓ · ↑ 모두 0", [step(1, -1, "End"), step(1, -1, "Home"), step(1, 0, "ArrowDown"), step(1, 0, "ArrowUp")], [0, 0, 0, 0]);
eq("항목 없음 → -1(받지 않음)", [step(0, -1, "End"), step(0, -1, "Home"), step(0, -1, "ArrowDown"), step(0, -1, "ArrowUp")], [-1, -1, -1, -1]);
eq("맡지 않는 키(Enter · → · ← · Esc · 글자 · Tab · PageDown) → -1", ["Enter", "ArrowRight", "ArrowLeft", "Escape", "a", "Tab", "PageDown"].map((k) => step(5, -1, k)), [-1, -1, -1, -1, -1, -1, -1]);
eq("맡지 않는 키 - 짚은 뒤에도 -1(Enter · → · ← 는 openMenu 가 따로)", ["Enter", "ArrowRight", "ArrowLeft"].map((k) => step(5, 2, k)), [-1, -1, -1]);

// ---------------------------------------------------------------- 2. 메뉴 항목 → 고를 수 있는 것(openMenu 의 "button[data-i]:not(:disabled)" 와 같게) → 짚는 항목
//   "-" = 구분선(<hr>) · {h} = 머리(<div class="h">) · {html} = 자유 꼴(<div data-i>) - 셋 다 단추가 아니다. disabled = 꺼진 단추
const keyable = (items) => items.map((it, i) => ({ it, i })).filter(({ it }) => it !== "-" && !it.h && !it.html && !it.disabled);
const pick = (items, atLabel, key) => { const bs = keyable(items), at = bs.findIndex((x) => x.it.label === atLabel), to = step(bs.length, at, key); return to < 0 ? null : bs[to].it.label; };
const A = [{ h: "머리" }, { label: "가", disabled: true }, { label: "나" }, "-", { label: "다" }, { html: "<b>자유</b>" }, "-", { label: "라" }, { label: "마", disabled: true }];
eq("첫/마지막이 꺼짐 + 머리 · 짚은 것 없음 + End → 마지막 켜진 '라'", pick(A, null, "End"), "라");
eq("첫/마지막이 꺼짐 + 머리 · 짚은 것 없음 + Home → 첫 켜진 '나'", pick(A, null, "Home"), "나");
eq("첫/마지막이 꺼짐 · 짚은 것 없음 + ↓ → '나'", pick(A, null, "ArrowDown"), "나");
eq("첫/마지막이 꺼짐 · 짚은 것 없음 + ↑ → '라'", pick(A, null, "ArrowUp"), "라");
eq("구분선 사이 - '나' 에서 ↓ → 구분선 건너 '다'", pick(A, "나", "ArrowDown"), "다");
eq("구분선 · 자유 꼴 사이 - '다' 에서 ↓ → '라'", pick(A, "다", "ArrowDown"), "라");
eq("구분선 사이 - '라' 에서 ↑ → '다'", pick(A, "라", "ArrowUp"), "다");
eq("'라' 에서 ↓ → 꺼진 '마' 건너 처음 '나'", pick(A, "라", "ArrowDown"), "나");
eq("모두 꺼짐 → 받지 않음", pick([{ label: "가", disabled: true }, "-", { label: "나", disabled: true }], null, "End"), null);
// 하위 묶음 - openMenu 가 만드는 꼴 그대로: [‹ 이름(back) · 구분선 · 하위 항목…]
const SUB = [{ label: "‹ 표", back: true }, "-", { label: "행 넣기", disabled: true }, { label: "열 넣기" }, { h: "지우기" }, { label: "행 지우기" }, { label: "표 지우기", disabled: true }];
eq("하위 묶음 · 짚은 것 없음 + End → 마지막 켜진 '행 지우기'", pick(SUB, null, "End"), "행 지우기");
eq("하위 묶음 · 짚은 것 없음 + Home → 첫 단추 '‹ 표'(↓ 와 같은 첫 항목)", pick(SUB, null, "Home"), "‹ 표");
eq("하위 묶음 · 짚은 것 없음 + ↓ → '‹ 표'(전과 같음)", pick(SUB, null, "ArrowDown"), "‹ 표");
eq("하위 묶음 · 짚은 것 없음 + ↑ → '행 지우기'", pick(SUB, null, "ArrowUp"), "행 지우기");
eq("하위 묶음 · '열 넣기' 에서 ↓ → 머리 건너 '행 지우기'", pick(SUB, "열 넣기", "ArrowDown"), "행 지우기");

// ---------------------------------------------------------------- 3. 배선(정적) - openMenu 의 키 처리가 menuStep 을 쓰고, Home/End 에 '짚은 뒤에만' 조건이 남지 않았다
const body = src.slice(src.indexOf("const onKey = (e) =>"), src.indexOf("window.addEventListener(\"keydown\", onKey, true)"));
eq("배선 - onKey 가 menuStep(bs.length, at, e.key) 를 부른다", /menuStep\(bs\.length, at, e\.key\)/.test(body), true);
eq("배선 - Home/End 에 at >= 0 조건 없음", /e\.key === "(Home|End)" && at >= 0/.test(body), false);
eq("배선 - 고를 수 있는 단추 = button[data-i]:not(:disabled)", body.includes('button[data-i]:not(:disabled)'), true);
eq("배선 - Enter · → · ← 는 그대로 짚은 뒤에만(at >= 0)", /at >= 0 && \(e\.key === "Enter"/.test(body) && /e\.key === "ArrowLeft" && at >= 0/.test(body), true);

console.log(`\n${n - bad}/${n} 통과`);
process.exit(bad ? 1 : 0);
