# 시트 SUBTOTAL 숨긴 행 규칙 · VALUE(빈 칸) · SUBTOTAL(OFFSET(배열)) 원소마다 계산(0.26.46 · 개발 699f18b · d709546) → studio/tests/scenarios/subtotal_test.json
#   VALUE(빈 칸 참조) = 0 · VALUE("") = #VALUE!(빈 글은 그대로 오류)
#   SUBTOTAL 1~11 = 필터로 가린 행(filter.rows)만 뺌 · 101~111 = 손으로 숨긴 행(hiddenRows)까지 뺌(Excel 규칙 - sheetcalc.js subtotal)
#   SUBTOTAL(103, OFFSET(범위, ROW(범위)-MIN(ROW(범위)), 0, 1)) = 행마다 한 칸 참조로 따로 계산한 배열(subtotalEach) → SUMPRODUCT 로 더함
# 단계: ① 열었을 때 값 → ② 손으로 행 3 · 4 숨김 → ③ 숨김 풂(처음 값으로) → ④ 필터로 행 5 · 6 가림 → ⑤ 필터 지움(처음 값으로) → 정리(덱 지움)
#   숨김 · 필터는 X.mutate 로 탭 모형(hiddenRows · filter.rows)을 직접 바꾼다(mk_rowcolmenu HIDE4 · mk_sheetchart ⑧ 과 같은 방식) - mutate 가 다시 계산한다
#   값은 until 로 기대값이 될 때까지 기다린 뒤 대조한다
# 덱 = zsubtot(이 시나리오 전용) - 탭 S: A1:A8 = 1 ~ 8 에서 A2 · A7 을 비움(값 1 · 3 · 4 · 5 · 6 · 8 → 비지 않은 칸 6 · 합 27) · A10 은 빈 칸
# 쪽: P0 덱 만들기 → P1 ① ~ ⑤ → P2 정리
#   python mk_subtotal.py [--out <json>]
import json
import sys
from pathlib import Path

SC = Path(__file__).resolve().parents[4] / "studio" / "tests" / "scenarios"
out = Path(sys.argv[sys.argv.index("--out") + 1]) if "--out" in sys.argv else SC / "subtotal_test.json"

OFS = "OFFSET(A1:A8,ROW(A1:A8)-MIN(ROW(A1:A8)),0,1)"
CELLS = {"A1": 1, "A3": 3, "A4": 4, "A5": 5, "A6": 6, "A8": 8,
         "B1": {"f": "=SUBTOTAL(3,A1:A8)"}, "B2": {"f": "=SUBTOTAL(103,A1:A8)"},
         "B3": {"f": "=SUBTOTAL(9,A1:A8)"}, "B4": {"f": "=SUBTOTAL(109,A1:A8)"},
         "C1": {"f": "=VALUE(A10)"}, "C2": {"f": '=VALUE("")'},
         "C3": {"f": f"=SUMPRODUCT(SUBTOTAL(103,{OFS}))"},
         "C4": {"f": f"=SUMPRODUCT(SUBTOTAL(103,{OFS}),--(A1:A8>4))"},
         "C5": {"f": f"=SUMPRODUCT(SUBTOTAL(3,{OFS}))"}}
DECK = {"id": "zsubtot", "title": "SUBTOTAL 숨긴 행", "kind": "sheet", "slides": [], "sheets": [
    {"id": "t01", "name": "S", "cells": CELLS},
]}

# 기대값(Excel 규칙으로 직접 셈) - 값 있는 행 = 1 · 3 · 4 · 5 · 6 · 8(A2 · A7 빈 칸)
#   B1 COUNTA · B2 COUNTA(숨김 뺌) · B3 SUM · B4 SUM(숨김 뺌) · C1 VALUE(빈 칸) = 0 · C2 VALUE("") = #VALUE!
#   C3 = 행마다 SUBTOTAL(103, 한 칸) 의 합 = 보이는(숨김 · 필터 모두 뺌) 비지 않은 칸 수
#   C4 = C3 가운데 값 > 4 인 칸(5 · 6 · 8 - 빈 칸은 0 이라 > 4 아님) · C5 = 행마다 SUBTOTAL(3, 한 칸) 합 = 필터만 뺀 비지 않은 칸 수
# 처음: 비지 않은 6 · 합 1+3+4+5+6+8 = 27 · > 4 = 5 · 6 · 8 → 3
BASE = {"B1": 6, "B2": 6, "B3": 27, "B4": 27, "C1": 0, "C2": "#VALUE!", "C3": 6, "C4": 3, "C5": 6}
# 손으로 3 · 4 행 숨김: 1~11(B1 · B3 · C5)은 그대로 · 101~111 은 3 · 4 를 뺌 → B2 6-2 = 4 · B4 27-(3+4) = 20 · C3 4 · C4 3(5 · 6 · 8 은 보임)
HIDE = {"B1": 6, "B2": 4, "B3": 27, "B4": 20, "C1": 0, "C2": "#VALUE!", "C3": 4, "C4": 3, "C5": 6}
# 필터로 5 · 6 행 가림: 모두 뺌 → B1 · B2 6-2 = 4 · B3 · B4 27-(5+6) = 16 · C3 4 · C4 1(8 만) · C5 4
FILT = {"B1": 4, "B2": 4, "B3": 16, "B4": 16, "C1": 0, "C2": "#VALUE!", "C3": 4, "C4": 1, "C5": 4}

MAKE = r"""const put=async(id,d)=>(await fetch('/api/deck/'+id+'?force=1',{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)})).status;
const a=await put('zsubtot',__DECK__);
localStorage.removeItem('sheetZoom-zsubtot');
return a===200||'put '+a;""".replace("__DECK__", json.dumps(DECK, ensure_ascii=False))

# 공용 - 모든 시트 단계 앞에 붙인다. V(k) = 칸 계산값 · GOT(want) = want 의 칸만 지금 값 · HID = 행 1 ~ 8 이 가려졌는지(X.rowHidden - 숨김 · 필터 모두)
PRE = r"""const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s); const J=(o)=>JSON.stringify(o);
await until(()=>window.NexaSheet&&NexaSheet.S&&NexaSheet.S.deck&&document.body.dataset.ready==='1',15000);
const N=NexaSheet, X=N.x, S=N.S, SH=()=>S.deck.sheets[0];
const V=(k)=>{const c=SH().cells[k]; return c===undefined?null:(c&&typeof c==='object'?(c.v===undefined?null:c.v):c);};
const GOT=(want)=>{const o={}; for(const k of Object.keys(want)) o[k]=V(k); return o;};
const HID=()=>[0,1,2,3,4,5,6,7].filter(r=>X.rowHidden(SH(),r)).map(r=>r+1);
const MODEL=()=>({hr:SH().hiddenRows||null,flt:SH().filter||null});
"""


def jq(v):
    return json.dumps(v, ensure_ascii=False)


def check(act, want, hid, model):
    """act(모형 바꾸기 - 없으면 '') 뒤 칸 값이 want 가 될 때까지 기다리고 · 가려진 행 번호 hid · 탭 모형(hiddenRows · filter) 대조"""
    return (PRE + act + f"\nconst want={jq(want)}, hid={jq(hid)}, model={jq(model)};"
            " await until(()=>J(GOT(want))===J(want),6000); await w(200);"
            " const got=GOT(want), h=HID(), m=MODEL();"
            " return (J(got)===J(want)&&J(h)===J(hid)&&J(m)===J(model))||J({want,got,hid:h,model:m});")


STEPS = [
    {"name": "① 열었을 때 - B1 SUBTOTAL(3) 6 · B2 SUBTOTAL(103) 6 · B3 SUBTOTAL(9) 27 · B4 SUBTOTAL(109) 27 · C1 VALUE(빈 칸 A10) 0 · C2 VALUE(\"\") #VALUE! · C3 SUMPRODUCT(SUBTOTAL(103,OFFSET(배열))) 6 · C4 (값 > 4) 3 · C5 SUBTOTAL(3,OFFSET(배열)) 6 · 가린 행 없음",
     "js": check("", BASE, [], {"hr": None, "flt": None})},
    {"name": "② 손으로 행 3 · 4 숨김(hiddenRows) → 1~11 은 그대로(B1 6 · B3 27 · C5 6) · 101~111 은 숨긴 행을 뺌(B2 4 · B4 20 · C3 4 · C4 3)",
     "js": check("X.mutate(()=>{ SH().hiddenRows=['3','4']; }); await w(300);", HIDE, [3, 4], {"hr": ["3", "4"], "flt": None})},
    {"name": "③ 숨김 풂(hiddenRows 지움) → 처음 값으로(B2 6 · B4 27 · C3 6) · 가린 행 없음",
     "js": check("X.mutate(()=>{ delete SH().hiddenRows; }); await w(300);", BASE, [], {"hr": None, "flt": None})},
    {"name": "④ 필터로 행 5 · 6 가림(filter A1:A8 · rows 5 · 6) → 1~11 · 101~111 모두 뺌(B1 4 · B2 4 · B3 16 · B4 16 · C3 4 · C4 1 · C5 4) · C1 0 · C2 #VALUE! 그대로",
     "js": check("X.mutate(()=>{ SH().filter={ref:'A1:A8',rows:['5','6']}; }); await w(300);", FILT, [5, 6], {"hr": None, "flt": {"ref": "A1:A8", "rows": ["5", "6"]}})},
    {"name": "⑤ 필터 지움 → 처음 값으로 · 가린 행 없음",
     "js": check("X.mutate(()=>{ delete SH().filter; }); await w(300);", BASE, [], {"hr": None, "flt": None})},
]

SHEET = "/studio/sheet.html?deck=zsubtot"
CLEAN = r"""const r={}; r.del=!!(await (await fetch('/api/decks',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({action:'delete',id:'zsubtot'})})).json()).ok;
localStorage.removeItem('sheetZoom-zsubtot');
const lst=await (await fetch('/api/decks',{cache:'no-store'})).text(); r.left=lst.includes('"zsubtot"')?'listed':'gone';
return (r.del&&r.left==='gone')||JSON.stringify(r);"""

doc = {"base": "http://127.0.0.1:5667", "timeout": 300, "pages": [
    {"url": "/studio/#tbltest/1", "wait": 2500, "steps": [{"name": "SUBTOTAL 시험 시트 만들기(zsubtot - 탭 S · A1:A8 에 A2 · A7 빈 칸 · B1 ~ B4 SUBTOTAL · C1 ~ C5)", "js": MAKE}]},
    {"url": SHEET, "wait": 2500, "steps": STEPS},
    {"url": "/studio/#tbltest/1", "wait": 2500, "steps": [{"name": "정리 - 덱 zsubtot 지움 · sheetZoom 지움 · /api/decks 목록에 없음", "js": CLEAN}]},
]}
out.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
print("ok", out, "steps", sum(len(p["steps"]) for p in doc["pages"]))
