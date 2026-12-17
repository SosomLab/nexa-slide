# HTML 표 span 읽기를 네 읽기가 한 규칙으로(PG-185 ③ · 개발 0563bee - NexaHtmlGrid.spanAttrs) → studio/tests/scenarios/htmlspan_test.json
# 본보기 = mk_clip220.py - clipx_test 의 준비 · 도우미(⑩a 슬라이드 · ⑩e 페이지 본문 · ⑩h 시트)를 빌려 붙여넣는 HTML 만 바꾼다.
# 바뀐 것 셋: colspan="2px" = 2칸(전에 슬라이드는 1) · 표 끝을 넘는 rowspan 은 표 끝에서 자름(전에 슬라이드 · 시트는 빈 행이 늘었다) · rowspan="0" = 표 끝까지.
# 단계 이름에 '(info)' 가 붙은 것 = 판정 없이 값을 덤프한다(dump)
import json
from pathlib import Path

SC = Path(__file__).resolve().parents[4] / "studio" / "tests" / "scenarios"
src = json.loads((SC / "clipx_test.json").read_text(encoding="utf-8"))


def step_js(prefix):
    return next(s for p in src["pages"] for s in p["steps"] if s["name"].startswith(prefix))["js"]


def pre(prefix, cut):
    js = step_js(prefix)
    return js[:js.index(cut)]


SPRE = pre("⑩a ", "await goS(2); await esc();")
PPRE = pre("⑩e ", "await esc(); await caretIn('b02',0);")
XPRE = pre("⑩h ", "await focusG(19,4);")
SETUP = src["pages"][0]

# ① ~ ④ 표: A 가 rowspan 4(표 끝 2행을 넘음) · colspan "2px" / ⑤ 표: rowspan="0"
T1 = "<table><tr><td rowspan=4 colspan=\"2px\">A</td><td>b</td></tr><tr><td>c</td></tr></table>"
T0 = "<table><tr><td rowspan=\"0\">Z</td><td>1</td></tr><tr><td>2</td></tr><tr><td>3</td></tr></table>"
CONST = "const T1=" + json.dumps(T1) + "; const T0=" + json.dumps(T0) + ";\n"

SL = [
    dict(name="  (info) 슬라이드 - T1 붙여넣기 → 새 표 객체 rows · 크기",
         js=SPRE + CONST + "await goS(2); await esc(); const ids0=ids(); const pd=await pasteEv({p:'A\\tb\\n\\tc',h:T1},document.body); const t=newEls(ids0)[0]; const o=t?{type:t.type,rows:t.rows.map(r=>r.cells),cols:t.cols&&t.cols.length}:null; await undo(); return J({pd,o});", dump=True),
    dict(name="① 슬라이드 - rowspan 4 · colspan \"2px\" → 표 객체 2행 × 3열 · A 가 2×2(span [2,2]) · b · c 는 셋째 열",
         js=SPRE + CONST + "await goS(2); await esc(); const ids0=ids(); const pd=await pasteEv({p:'A\\tb\\n\\tc',h:T1},document.body); const nw=newEls(ids0), t=nw[0];\n"
            "const V=(c)=>typeof c==='object'&&c?c.v:c; const ok=nw.length===1&&t.type==='table-obj'&&t.rows.length===2&&t.rows.every(r=>r.cells.length===3)&&J(t.rows[0].cells[0].span)===J([2,2])&&V(t.rows[0].cells[0])==='A'&&V(t.rows[0].cells[2])==='b'&&V(t.rows[1].cells[2])==='c';\n"
            "await undo(); const back=ids().length===ids0.length; return ok&&back||J({pd,rows:t&&t.rows.map(r=>r.cells),back});"),
    dict(name="⑤a 슬라이드 - rowspan=\"0\" → 표 끝까지(Z span [3,1]) · 3행",
         js=SPRE + CONST + "await goS(2); await esc(); const ids0=ids(); await pasteEv({p:'Z\\t1\\n\\t2\\n\\t3',h:T0},document.body); const t=newEls(ids0)[0];\n"
            "const ok=t&&t.rows.length===3&&J(t.rows[0].cells[0].span)===J([3,1]); await undo(); await until(()=>!S.dirty,10000); return ok||J({rows:t&&t.rows.map(r=>r.cells)});"),
]

# 페이지 본문 붙여넣기 → 새 표 블록(NexaRich tableOf) · 페이지 표 칸 범위(parseHtmlGrid) · 시트(sheet.js) - 한 단계 = 붙여넣고 값을 모아 되돌림
BODY = ("await esc(); await caretIn('b02',0); const t0=tables().map(t=>t.id); const pd=await pasteEv(CB); await w(300); const T=tables().filter(t=>!t0.includes(t.id))[0];\n"
        "const sh=T?{cols:T.cols.length,rows:T.rows.map(r=>r.cells.map(c=>[cellT(c),c.rowspan||1,c.colspan||1]))}:null;\n"
        "let k=0; while(k<3&&tables().length!==t0.length){await undo();k++;} const back=tables().length===t0.length;\n")
CELL = ("await esc(); const td=q('#ed [data-id=\"c11\"]'); const host=(td&&td.querySelector('.pg-cell'))||td; if(!host) return 'no cell host';\n"
        "host.focus(); const pp=host.querySelector('[data-id]')||host; const rg=document.createRange(); rg.selectNodeContents(pp); rg.collapse(true); getSelection().removeAllRanges(); getSelection().addRange(rg); document.dispatchEvent(new Event('selectionchange')); await w(300);\n"
        "const g0=J(grid(tables().find(t=>t.id==='tt1'))); S.csel={tid:'tt1',ids:['c11','c12','c21','c22'],a:'c11'}; const r=await pasteBody(CB); const g1=grid(tables().find(t=>t.id==='tt1')); S.csel=null;\n"
        "let k=0; while(k<3&&J(grid(tables().find(t=>t.id==='tt1')))!==g0){await undo();k++;} const back=J(grid(tables().find(t=>t.id==='tt1')))===g0;\n")
C1 = "const CB={p:'A\\tb\\n\\tc',h:T1};\n"
C0 = "const CB={p:'Z\\t1\\n\\t2\\n\\t3',h:T0};\n"

PG = [
    dict(name="③ 페이지 본문 - rowspan 4 · colspan \"2px\" → 새 표 2행 × 3열 · A rowspan 2 colspan 2 · b · c · 실행 취소",
         js=PPRE + CONST + C1 + BODY + "return sh&&sh.cols===3&&J(sh.rows)===J([[['A',2,2],['b',1,1]],[['c',1,1]]])&&back||J({pd,sh,k});"),
    dict(name="⑤b 페이지 본문 - rowspan=\"0\" → Z rowspan 3(표 끝까지) · 3행",
         js=PPRE + CONST + C0 + BODY + "return sh&&sh.rows.length===3&&J(sh.rows[0][0])===J(['Z',3,1])&&back||J({pd,sh,k});"),
    dict(name="④ 페이지 표 칸 범위(tt1 2×2 · c11) - 같은 표 → A 가 2×2 를 차지(나머지 빈칸) · 행이 늘지 않음 · 실행 취소",
         js=PPRE + CONST + C1 + CELL + "return J(g1)===J([['A',''],['','']])&&back||J({r,g0,g1,k});"),
    dict(name="⑤c 페이지 표 칸 범위 - rowspan=\"0\" → Z 아래 칸 빈칸(덮임 - 표 끝 3행까지) · 옆 열 1 · 2 · 3(붙인 격자 3행이라 표가 한 행 늘어남 - 전과 같은 동작)",
         js=PPRE + CONST + C0 + CELL + "return J(g1)===J([['Z','1'],['','2'],['','3']])&&back||J({r,g0,g1,k});"),
]

XGOT = ("await focusG(19,4); const pd=await pasteEv(CB,ED()); await w(300); const got=['E20','F20','G20','E21','F21','G21','E22','F22','G22','E23'].map(a=>cv(a)); const m=J(X.sheet().merges||null);\n"
        "let k=0; while(k<3&&cv('E20')!=null){await undo();k++;} const back=cv('E20')==null;\n")
XS = [
    dict(name="② 시트 - rowspan 4 · colspan \"2px\" (E20) → 2행만(E22 비어 있음) · 병합 E20:F21 · b = G20 · c = G21 · 실행 취소",
         js=XPRE + CONST + C1 + XGOT + "return J(got)===J(['A',null,'b',null,null,'c',null,null,null,null])&&m===J(['E20:F21'])&&back||J({pd,got,m,k});"),
    dict(name="⑤d 시트 - rowspan=\"0\" (E20) → 병합 E20:E22(표 끝까지) · F20:F22 = 1 · 2 · 3(수) · E23 비어 있음",
         js=XPRE + CONST + C0 + XGOT + "return J(got)===J(['Z',1,null,null,2,null,null,3,null,null])&&m===J(['E20:E22'])&&back||J({pd,got,m,k});"),
]

doc = {"base": src["base"], "timeout": 600, "pages": [
    SETUP,
    {"url": "/studio/#zclips/1", "wait": 3000, "steps": SL},
    {"url": "/studio/page.html?deck=zclippage", "wait": 3000, "steps": PG},
    {"url": "/studio/sheet.html?deck=zclipsheet", "wait": 3000, "steps": XS},
]}
for k in ("ignoreErrors",):
    if k in src:
        doc[k] = src[k]
(SC / "htmlspan_test.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
print("ok")
