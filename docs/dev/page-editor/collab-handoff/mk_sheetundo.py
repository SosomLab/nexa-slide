# sheetundo_ui_test.json 만들기(0.25.212 시트 실행 취소 · 다시 실행 단추를 도구줄 맨 앞으로 · 177454d)
# python mk_sheetundo.py [--shot <png>]  - --shot 이면 좁은 창 단계 뒤 갈무리를 남긴 사본(sheetundo_shot.json)을 scratch 에 만든다
import json
import sys
from pathlib import Path

SC = Path(__file__).resolve().parents[4] / "studio" / "tests" / "scenarios"
shot = sys.argv[sys.argv.index("--shot") + 1] if "--shot" in sys.argv else None
DECK = {"id": "zshundo", "title": "실행 취소 단추", "kind": "sheet", "slides": [], "sheets": [{"id": "t01", "name": "S", "cells": {"A1": "머리", "A2": 1}}]}
make = r"""const put=async(id,d)=>(await fetch('/api/deck/'+id+'?force=1',{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)})).status;
const a=await put('zshundo',%s);
return a===200||'put '+a;""" % json.dumps(DECK, ensure_ascii=False)
PRE = r"""const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s); const J=(o)=>JSON.stringify(o);
await until(()=>window.NexaSheet&&NexaSheet.S&&NexaSheet.S.deck&&NexaSheet.S.deck.sheets&&q('#tools'),15000);
const N=window.NexaSheet, X=N.x, S=N.S; const cell=(k)=>{const c=S.deck.sheets[0].cells[k];return c&&typeof c==='object'?c.v:c;};
const U=()=>q('#undoBtn'), R=()=>q('#redoBtn');
const vis=(e)=>{if(!e)return false;const b=e.getBoundingClientRect(),cs=getComputedStyle(e);return b.width>0&&b.height>0&&cs.visibility!=='hidden'&&cs.display!=='none'&&b.left>=0&&b.right<=innerWidth&&b.top>=0&&b.bottom<=innerHeight;};
"""
STEPS = [
    ("① 도구줄 맨 앞 = #undoBtn → #redoBtn → #undoSep(구분선) → 그 뒤에 굵게 등 · 머리줄(header)에는 없음 · 처음 둘 다 꺼짐(disabled) · 화면 안에 보임",
     r"""const T=q('#tools'), f=T.firstElementChild, n1=f&&f.nextElementSibling, n2=n1&&n1.nextElementSibling, n3=n2&&n2.nextElementSibling;
const ok=f&&f.id==='undoBtn'&&n1&&n1.id==='redoBtn'&&n2&&n2.id==='undoSep'&&n3&&n3.dataset.t==='b'&&!q('header #undoBtn')&&!q('header #redoBtn')&&U().disabled&&R().disabled&&vis(U())&&vis(R());
return ok||J({f:f&&f.id,n1:n1&&n1.id,n2:n2&&n2.id,n3:n3&&(n3.dataset.t||n3.id),inHead:!!q('header #undoBtn'),dis:[U().disabled,R().disabled],vis:[vis(U()),vis(R())]});"""),
    ("② B2 에 값 입력 → #undoBtn 켜짐 · 누르면 값 되돌아가고 #redoBtn 켜짐 · #redoBtn 누르면 값 다시 · 다시 실행 뒤 #redoBtn 꺼짐",
     r"""const ed=X.ED(); X.selectCell(1,1); X.startEdit('enter','되돌릴 값'); ed.dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',bubbles:true})); await w(250);
const v1=cell('B2'), on1=!U().disabled; U().click(); await w(300); const v2=cell('B2'), on2=!R().disabled; R().click(); await w(300); const v3=cell('B2'), off3=R().disabled;
U().click(); await w(300); const clean=cell('B2')==null;
return (v1==='되돌릴 값'&&on1&&v2==null&&on2&&v3==='되돌릴 값'&&off3&&clean)||J({v1,on1,v2,on2,v3,off3,clean});"""),
]
# 0.25.248(PG-128 · f8632dd): 시트 도구줄 넘침 우선순위 - ↶↷ 는 prio 6(페이지와 같은 차례 · Ctrl+Z/Y)이라 좁은 창에서는 ⋯ 안일 수 있다 → '보이거나 ⋯ 안 · 누르면 동작'
NARROW = {"name": "③ 좁은 창(900px) - #undoBtn · #redoBtn 이 보이거나 ⋯ 창 안에 있고, 그 자리에서 누르면 되돌리기 · 다시 실행이 동작",
          "cdp": [{"method": "Emulation.setDeviceMetricsOverride", "params": {"width": 900, "height": 700, "deviceScaleFactor": 1, "mobile": False}, "wait": 600}],
          "js": PRE + r"""await w(500); const P=()=>q('#tools .nx-morepop'), M=()=>q('#tools .nx-more');
const where=(e)=>P()&&P().contains(e)?'pop':vis(e)?'bar':'none'; const wu=where(U()), wr=where(R());
const press=async(e)=>{ if(P()&&P().contains(e)){ M().click(); await w(300); } e.click(); await w(300); if(P()&&!P().hidden) document.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true})); await w(200); };
const ed=X.ED(); X.selectCell(1,1); X.startEdit('enter','좁은 창 값'); ed.dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',bubbles:true})); await w(250);
const v1=cell('B2'); await press(U()); const v2=cell('B2'); await press(R()); const v3=cell('B2'); await press(U()); const clean=cell('B2')==null;
return (innerWidth<=900&&wu!=='none'&&wr!=='none'&&v1==='좁은 창 값'&&v2==null&&v3==='좁은 창 값'&&clean)||J({iw:innerWidth,wu,wr,v1,v2,v3,clean});"""}
if shot:
    NARROW["shot"] = shot
BACK = {"name": "  창 크기 되돌림", "cdp": [{"method": "Emulation.clearDeviceMetricsOverride", "params": {}, "wait": 300}], "js": "return true;"}
doc = {"base": "http://127.0.0.1:5667", "pages": [
    {"url": "/studio/#tbltest/1", "wait": 2500, "steps": [{"name": "실행 취소 단추 시험 시트 만들기(zshundo)", "js": make}]},
    {"url": "/studio/sheet.html?deck=zshundo", "wait": 2500, "steps": [{"name": n, "js": PRE + js} for n, js in STEPS] + [NARROW, BACK]},
]}
out = Path(sys.argv[sys.argv.index("--out") + 1]) if "--out" in sys.argv else SC / "sheetundo_ui_test.json"
out.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
print("ok", out)
