// 페이지 속성 패널(오른쪽 '속성' 탭) 배선의 정적 검사 - node studio/tests/page_props_check.js (화면 · 서버 없음)
//   결함(2026-12-21 feat/page-word-fix): 목차 속성 칸이 표 속성과 같은 data-pt · data-ptn 을 써서 onPropsChange 의 목차 분기가 표의 모든 칸(너비 · 들여쓰기 · 행 높이 …)
//   변경을 먼저 먹고 표 블록에 title/levels 를 썼다 - 화면 시험(pageui)에서만 드러났다. 그래서 마크업의 칸 묶음 속성(class="pp" data-X)이 블록 종류마다 하나이고,
//   onPropsChange 의 각 분기가 제 묶음 속성으로 칸을 찾으며, 블록을 고치는 분기는 블록 종류를 확인하는지를 글자 그대로 본다.
const fs = require("fs"), path = require("path");
const src = fs.readFileSync(process.argv[2] || path.join(__dirname, "..", "page.js"), "utf8");  // 인자 = 다른 page.js(옛 판으로 이 검사가 결함을 잡는지 볼 때)
let n = 0, bad = 0;
const J = JSON.stringify;
const eq = (name, got, want) => { n++; const ok = J(got) === J(want); if (!ok) bad++; console.log(`${ok ? "PASS" : "FAIL"} ${name}${ok ? "" : " :: " + J(got) + " ≠ " + J(want)}`); };

// 1. 칸 묶음(class="pp" data-X="…")마다 그것을 만드는 곳(가장 가까운 앞의 function 이름 · 또는 블록 종류 조건)
const fnAt = (i) => { const m = [...src.slice(0, i).matchAll(/\n  (?:async )?function (\w+)\(/g)].pop(); return m ? m[1] : "?"; };
const groups = {};
for (const m of src.matchAll(/class="pp" data-([a-z-]+)=/g)) (groups[m[1]] = groups[m[1]] || new Set()).add(fnAt(m.index));
const owners = Object.fromEntries(Object.entries(groups).map(([k, s]) => [k, [...s].sort()]));
eq("칸 묶음 속성 - 표(data-pt)는 표 속성 함수(tableProps)에서만 - 목차가 data-pt 를 쓰면 renderProps 가 더해져 실패", owners.pt, ["tableProps"]);
eq("칸 묶음 속성 - 묶음마다 만드는 함수가 하나(블록 종류 사이에 겹치지 않음)", Object.entries(owners).filter(([, v]) => v.length !== 1).map(([k]) => k), []);
eq("칸 묶음 속성 - 알려진 묶음만(새 묶음은 이 표에 더한다: 표 pt · 개체 po · 그림 블록 pb · 글자처럼 그림 pr · 목차 toc)", Object.keys(owners).sort(), ["pb", "po", "pr", "pt", "toc"]);
// 목차 칸은 제 이름(data-tocn) - 표 칸 이름(data-ptn · data-ptt)을 쓰지 않는다
const tocSec = (src.match(/if \(pb\.type === "toc"\) h \+= `[\s\S]*?<\/div><\/div>`;/) || [""])[0];
eq("목차 속성 칸 - data-toc · data-tocn 만(표의 data-pt · data-ptn 을 쓰지 않음)", [/data-toc="/.test(tocSec), /data-tocn="levels"/.test(tocSec), /data-tocn="title"/.test(tocSec), /data-pt[n="t-]/.test(tocSec)], [true, true, true, false]);
// 칸 이름이 묶음 사이에 겹치지 않음 - 묶음마다 쓰는 칸 속성 접두어(표 ptn/ptt/pt-act · 개체 pn · 그림 pbn/pbt · 글자처럼 prn · 목차 tocn)
const names = (re) => [...new Set([...src.matchAll(re)].map((m) => m[1]))].sort();
const ptn = names(/data-ptn="(\w+)"/g), tocn = names(/data-tocn="(\w+)"/g);
eq("표 칸 이름(ptn)과 목차 칸 이름(tocn)이 겹치지 않음 · 목차는 levels · title", [ptn.filter((x) => tocn.includes(x)), tocn], [[], ["levels", "title"]]);

// 2. onPropsChange - 분기마다 제 묶음(closest("[data-X]"))과 제 칸 속성(d.Xn)을 짝으로 · 블록을 고치는 목차 분기는 블록 종류 확인
const body = (src.match(/\n  function onPropsChange\(e\) \{([\s\S]*?)\n  \}\n/) || ["", ""])[1];
eq("onPropsChange 를 찾음", body.length > 200, true);
const vars = Object.fromEntries([...body.matchAll(/(\w+) = t\.closest\("\[data-([a-z-]+)\]"\)/g)].map((m) => [m[1], m[2]]));
const pairs = [...body.matchAll(/if \((\w+) && d\.(\w+)/g)].map((m) => [vars[m[1]] || m[1], m[2]]);
const PFX = { pt: ["ptn", "ptt"], po: ["pn"], pb: ["pbn", "pbt"], pr: ["prn"], toc: ["tocn"] };
eq("onPropsChange - 분기의 칸 속성이 그 묶음의 것(묶음 pt 는 ptn/ptt · po 는 pn · pb 는 pbn/pbt · pr 는 prn · toc 는 tocn)", pairs.filter(([g, k]) => !(PFX[g] || []).includes(k)), []);
eq("onPropsChange - 목차 분기: data-toc 묶음 · 블록 종류 toc 확인(두 겹)", [/tc = t\.closest\("\[data-toc\]"\)/.test(body), /tb\.type !== "toc"/.test(body), /x\.type !== "toc"/.test(body)], [true, true, true]);
eq("onPropsChange - 목차 분기가 data-pt 묶음을 쓰지 않음", /closest\("\[data-pt\]"\)[^;]*\n?[^\n]*d\.ptn[^\n]*changeBlock/.test(body) || /if \(pt && d\.ptn\)/.test(body), false);
eq("onPropsChange - 표 칸은 tablePropInput 으로만", /t\.closest\("\[data-pt\]"\) && \(d\.ptn \|\| d\.ptt\)\) tablePropInput\(d, t\.value\)/.test(body), true);
// 3. 클릭 배선(onPropsClick 류) - data-pt 묶음 누름은 표 속성 클릭으로만 · 목차 칸은 거기 들지 않음
eq("속성 누름 - data-pt 묶음 = tablePropClick", /if \(t\.closest\("\[data-pt\]"\)\) \{ tablePropClick\(d\)/.test(src), true);

console.log(bad ? `\n실패 ${bad} / ${n}` : `\n전부 통과 (${n}사례)`);
process.exit(bad ? 1 : 0);
