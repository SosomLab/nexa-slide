# 조건부 서식 수식 규칙 한 번만 구문 분석(0.26.51 - 48aee2f · sheetcalc.js cfTemplate · cfBuild · cfNode · cfTree · condEval) → studio/tests/scenarios/cfonce_test.json
#   새 길 = 규칙마다 틀 하나 → 칸마다 상대 좌표만 옮긴 트리 · 옛 길(NexaCalc.cfOld = true) = 칸마다 shiftRefs 로 옮긴 글을 parse
#   값만 보는 규칙은 보이는 글(opt.text)을 만들지 않는다
# 판정 = 같은 탭을 새 길(cfOld 끔)과 옛 길(cfOld 켬)로 "새로 그린 화면"(NexaCalc.forget() · G.preps=null · renderAll)으로 그려
#   ① 화면 칸(#grid td[data-r][data-c])의 계산된 배경 · 글자색 · 굵기 · 기울임 · 그림자(조건부 테두리) · 막대(background-image) · 아이콘 · 테두리 · 글이 같고
#   ② 탭 전체 조건부 서식 지도(NexaSheetX.condMap - 화면 밖 행까지)가 같고 + 기대 색을 직접 적은 것. 단계 끝에 cfOld 를 원래대로(false) 돌리고 다시 그린다.
# 덱 = zcfonce(이 시나리오 전용 · 탭 Big · Vals · Other · Ref · Tbl · Fn · Fall · Mix). 끝에 덱을 지운다(휴지통).
#   python mk_cfonce.py [--out <json>]
import json
import sys
from pathlib import Path

SC = Path(__file__).resolve().parents[4] / "studio" / "tests" / "scenarios"
out = Path(sys.argv[sys.argv.index("--out") + 1]) if "--out" in sys.argv else SC / "cfonce_test.json"

RED, GRN, BLU = "#FF0000", "#00FF00", "#0000FF"
NROW = 1500  # 큰 탭 행 수(2 ~ NROW 에 값)


# ---------------------------------------------------------------- (a) 큰 탭 기대값(파이썬으로 같은 규칙을 계산)
def big_cells():
    return {R: {"A": R - 1, "B": (R * 3) % 7, "C": (R * 5) % 7, "E": R % 10} for R in range(2, NROW + 1)}


def big_expect(cells, rows):
    a_last = cells[NROW]["A"]
    exp = {}
    for R in rows:
        x = cells[R]
        rules = [  # (열 목록, 참?, 서식) - 앞 규칙이 같은 속성을 이긴다
            ("A", x["B"] > x["C"], {"fill": RED}),
            ("BC", None, {"color": BLU}),
            ("D", x["A"] % 3 == 0 and x["E"] < 5, {"b": True}),
            ("E", x["E"] == max(x["B"], x["C"]), {"fill": GRN}),
            ("ABCDE", x["A"] == a_last, {"fill": BLU, "color": RED}),
        ]
        for ci, col in enumerate("ABCDE"):
            o = {}
            for cols, hit, st in rules:
                if col not in cols:
                    continue
                if hit is None:  # =B2>=4 (상대 - 칸 자기 값)
                    hit = x[col] >= 4
                if hit:
                    for k, v in st.items():
                        o.setdefault(k, v)
            exp[f"{R - 1},{ci}"] = [o.get("fill"), o.get("color"), o.get("b")]
    return exp


BIG_ROWS = list(range(2, 14)) + [1198, 1199, 1200, 1201, 1300, 1499, 1500]
c0 = big_cells()
EXP_A1 = big_expect(c0, BIG_ROWS)
c1 = big_cells()
c1[5]["B"] = 0; c1[6]["C"] = 6; c1[8]["E"] = 6; c1[1200]["A"] = 1499; c1[1300]["B"] = 6  # noqa: E702 - 고침(a2)
EXP_A2 = big_expect(c1, BIG_ROWS)

BIG_CONDS = [{"range": f"A2:A{NROW}", "type": "formula", "value": "=$B2>$C2", "style": {"fill": RED}},
             {"range": f"B2:C{NROW}", "type": "formula", "value": "=B2>=4", "style": {"color": BLU}},
             {"range": f"D2:D{NROW}", "type": "formula", "value": "=AND(MOD($A2,3)=0,$E2<5)", "style": {"b": True}},
             {"range": f"E2:E{NROW}", "type": "formula", "value": "=$E2=MAX($B2:$C2)", "style": {"fill": GRN}},
             {"range": f"A2:E{NROW}", "type": "formula", "value": f"=$A2=$A${NROW}", "style": {"fill": BLU, "color": RED}}]

# ---------------------------------------------------------------- (b) 값만 보는 규칙
VALS = {"A1": 1, "A2": 2, "A3": 2, "A4": 3, "A5": 5, "A6": 5, "A7": 7, "A8": 8,
        "B1": "a", "B2": "b", "B3": "a", "B4": "c", "B5": "c", "B6": "d",
        "C1": "apple", "C2": "grape", "C3": "banana", "C4": "APex", "C6": 5,
        "D1": "abc", "D2": "xab", "D3": "Ab", "D4": "b", "D5": "ab",
        "E1": "az", "E2": "zz", "E3": "za", "E4": "Z", "E5": "x",
        **{f"F{i}": i for i in range(1, 11)},
        "G1": 1, "G2": 2, "G3": 3, "G4": 4, "G5": 5, "G6": 9,
        "H1": 0, "H2": 25, "H3": 50, "H4": 75, "H5": 100,
        "I1": 0, "I2": 1, "I3": 2, "I4": 3, "I5": 4,
        "J1": {"v": 1.5, "fmt": "0.00"}, "J2": 2.5, "J3": {"v": 3, "fmt": "0.00"}, "J4": 150,
        "K1": {"v": 1.01, "fmt": "0.0"}, "K2": {"v": 1.04, "fmt": "0.0"}, "K3": 2,
        "L1": 1, "L2": 2, "L3": 3}
VALS_CONDS = [{"range": "A1:A8", "type": "dup", "style": {"fill": RED}},
              {"range": "B1:B6", "type": "unique", "style": {"fill": GRN}},
              {"range": "C1:C6", "type": "text", "op": "contains", "value": "ap", "style": {"fill": BLU}},
              {"range": "D1:D5", "type": "text", "op": "begins", "value": "ab", "style": {"color": RED}},
              {"range": "E1:E5", "type": "text", "op": "ends", "value": "z", "style": {"b": True}},
              {"range": "F1:F10", "type": "top", "value": 3, "style": {"fill": RED}},
              {"range": "G1:G6", "type": "above", "style": {"fill": GRN}},
              {"range": "H1:H5", "type": "scale", "colors": ["#FFFFFF", "#FF0000"]},
              {"range": "I1:I5", "type": "bar", "bar": {"color": "#638EC6"}},
              {"range": "J1:J4", "type": "text", "op": "contains", "value": "50", "style": {"fill": RED}},
              {"range": "K1:K3", "type": "dup", "style": {"fill": GRN}},
              {"range": "L1:L3", "type": "icons", "icons": {"set": "3Arrows"}}]

# ---------------------------------------------------------------- (c) 다른 탭 참조
OTHER = {"A1": 7, "A2": 1, "A3": 0, "A4": 3, "A5": 0, "A6": 5}
REF = {"A2": 1, "A3": 2, "A4": 3, "A5": 4, "A6": 5, "B1": "b", "B2": "b", "B3": "b", "C2": "c", "C3": "c", "C4": "c", "C5": "c", "C6": "c"}
REF_CONDS = [{"range": "B1:B3", "type": "formula", "value": "=Other!$A$1>5", "style": {"fill": RED}},
             {"range": "A2:A6", "type": "formula", "value": "=Other!A2=A2", "style": {"fill": GRN}},
             {"range": "C2:C6", "type": "formula", "value": "='Other'!$A$1+A2>10", "style": {"color": BLU}}]

# ---------------------------------------------------------------- (d) 표 구조적 참조
TBL = {"A1": "이름", "B1": "값", "C1": "표시", "A2": "가", "A3": "나", "A4": "다", "A5": "라", "A6": "마",
       "B2": 1, "B3": 5, "B4": 2, "B5": 4, "B6": 3, "C2": "x", "C3": "x", "C4": "x", "C5": "x", "C6": "x", "D2": "d", "D3": "d", "D6": "d"}
TBL_CONDS = [{"range": "A2:C6", "type": "formula", "value": "=[@값]>3", "style": {"fill": RED}},
             {"range": "C2:C6", "type": "formula", "value": "=표1[@값]=2", "style": {"color": BLU}},
             {"range": "D2:D6", "type": "formula", "value": "=[@값]>0", "style": {"fill": GRN}}]  # 표 밖 → #REF! → 꺼짐

# ---------------------------------------------------------------- (e) ROW · COLUMN · OFFSET · INDIRECT
FN = {f"A{i}": i for i in range(1, 9)}
FN.update({f"{c}{r}": "." for c in "BCDEFGHIJ" for r in range(1, 9)})
FN_CONDS = [{"range": "A1:A8", "type": "formula", "value": "=MOD(ROW(),2)=0", "style": {"fill": GRN}},
            {"range": "B1:D4", "type": "formula", "value": "=COLUMN()=3", "style": {"fill": BLU}},
            {"range": "E1:H4", "type": "formula", "value": "=ROW()=COLUMN()-4", "style": {"fill": RED}},
            {"range": "I1:I8", "type": "formula", "value": "=OFFSET($A1,1,0)>5", "style": {"fill": RED}},
            {"range": "J1:J8", "type": "formula", "value": "=INDIRECT(\"A\"&ROW())>6", "style": {"fill": GRN}},
            {"range": "B5:D8", "type": "formula", "value": "=MOD(ROW(A1)+COLUMN(A1),2)=0", "style": {"color": RED}}]

# ---------------------------------------------------------------- (f) 옛 길로 떨어지는 규칙
FALL = {"A1": 1, "A2": 2, "A3": 3, "B1": {"f": "=SEQUENCE(3)"}, **{f"{c}{r}": "." for c in "CDEFG" for r in range(1, 4)}}
FALL_CONDS = [{"range": "C1:C3", "type": "formula", "value": "=SUM($B$1#)>5", "style": {"fill": RED}},
              {"range": "D1:D3", "type": "formula", "value": "=A1+", "style": {"fill": RED}},
              {"range": "E1:E3", "type": "formula", "value": "=1E1+A1>11", "style": {"fill": GRN}},
              {"range": "F1:F3", "type": "formula", "value": "=B1#>1", "style": {"fill": BLU}},
              {"range": "G1:G3", "type": "formula", "value": "=$A1>=2", "style": {"color": RED}}]  # 앞 규칙이 옛 길이어도 뒤 규칙은 새 길

# ---------------------------------------------------------------- (g) 절대/혼합 참조 · 여러 조각 범위
MIX = {f"{'ABCDEF'[C - 1]}{R}": (R * C) % 5 for R in range(1, 7) for C in range(1, 7)}
MIX_CONDS = [{"range": "B2:C4 E2:F5", "type": "formula", "value": "=$A2+B$1>$A$1+3", "style": {"fill": RED, "bd": BLU}},
             {"range": "B6:D6 F1", "type": "formula", "value": "=A$1<$B1", "style": {"color": BLU}},
             {"range": "D2:D5 A6", "type": "formula", "value": "=SUM($A$1:A1)>5", "style": {"b": True}},
             {"range": "F6", "type": "formula", "value": "=$A$1=1", "style": {"fill": GRN}}]

DECK = {"id": "zcfonce", "title": "조건부 서식 한 번 분석", "kind": "sheet", "slides": [], "sheets": [
    {"id": "t01", "name": "Big", "cells": {}, "conds": BIG_CONDS},
    {"id": "t02", "name": "Vals", "cells": VALS, "conds": VALS_CONDS},
    {"id": "t03", "name": "Other", "cells": OTHER},
    {"id": "t04", "name": "Ref", "cells": REF, "conds": REF_CONDS},
    {"id": "t05", "name": "Tbl", "cells": TBL, "conds": TBL_CONDS, "tables": [{"name": "표1", "ref": "A1:C6", "cols": ["이름", "값", "표시"]}]},
    {"id": "t06", "name": "Fn", "cells": FN, "conds": FN_CONDS},
    {"id": "t07", "name": "Fall", "cells": FALL, "conds": FALL_CONDS},
    {"id": "t08", "name": "Mix", "cells": MIX, "conds": MIX_CONDS}]}

MAKE = r"""const put=async(id,d)=>(await fetch('/api/deck/'+id+'?force=1',{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)})).status;
const d=__DECK__;
const big=d.sheets[0].cells; for(let R=2;R<=__NROW__;R++){ big['A'+R]=R-1; big['B'+R]=(R*3)%7; big['C'+R]=(R*5)%7; big['D'+R]='t'+R; big['E'+R]=R%10; }
const a=await put('zcfonce',d);
localStorage.removeItem('sheetZoom-zcfonce');
return a===200||'put '+a;""".replace("__DECK__", json.dumps(DECK, ensure_ascii=False)).replace("__NROW__", str(NROW))

# 공용 - 모든 단계(pre · js) 앞에 붙인다
PRE = r"""const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s); const qa=(s)=>[...document.querySelectorAll(s)]; const J=(o)=>JSON.stringify(o);
await until(()=>window.NexaSheet&&NexaSheet.S&&NexaSheet.S.deck&&window.NexaCalc&&window.NexaSheetX&&document.body.dataset.ready==='1',15000);
const N=NexaSheet, X=N.x, S=N.S, ED=()=>X.ED(), NC=NexaCalc, NX=NexaSheetX;
const TI=(id)=>S.deck.sheets.findIndex(s=>s.id===id);
const td=(r,c)=>q('#grid td[data-r="'+r+'"][data-c="'+c+'"]');
const cv=(r,c)=>{const e=td(r,c); return e&&e.querySelector('.cv');};
const TX=(r,c)=>{const e=td(r,c); return e?e.textContent.trim():null;};
const BG=(r,c)=>{const e=td(r,c); return e?getComputedStyle(e).backgroundColor:null;};
const FC=(r,c)=>{const e=cv(r,c); return e?getComputedStyle(e).color:null;};
const FW=(r,c)=>{const e=cv(r,c); return e?getComputedStyle(e).fontWeight:null;};
const SH=(r,c)=>{const e=td(r,c); return e?getComputedStyle(e).boxShadow:null;};
const BI=(r,c)=>{const e=cv(r,c); return e?getComputedStyle(e).backgroundImage:null;};
const ICO=(r,c)=>{const e=td(r,c); const i=e&&e.querySelector('.cfi'); return i?i.textContent:null;};
const RED='rgb(255, 0, 0)', GRN='rgb(0, 255, 0)', BLU='rgb(0, 0, 255)', WHT='rgb(255, 255, 255)';
const KD=(t,key,o)=>{const ev=new KeyboardEvent('keydown',{key,bubbles:true,cancelable:true,composed:true,...(o||{})}); (t||document.activeElement||document.body).dispatchEvent(ev); return ev;};
const tab=async(id)=>{ const i=TI(id); if(S.ti!==i){ X.switchTab(i); await until(()=>X.sheet().id===id,5000); await w(250); } return X.sheet().id===id; };
const put=async(r,c,t)=>{ if(S.edit) X.endEdit(true); X.selectCell(r,c); await w(60); X.startEdit('enter',t); await w(80); KD(ED(),'Enter'); await w(350); };
const saved=async()=>{ await until(()=>!S.dirty,10000); await w(300); return !S.dirty; };
const SNAP=()=>{const o={}; for(const e of qa('#grid td[data-r][data-c]')){ const cs=getComputedStyle(e), v=e.querySelector('.cv'), vs=v?getComputedStyle(v):null, ic=e.querySelector('.cfi');
 o[e.dataset.r+','+e.dataset.c]=[cs.backgroundColor, vs&&vs.color, vs&&vs.fontWeight, vs&&vs.fontStyle, vs&&vs.textDecorationLine, cs.boxShadow, vs&&vs.backgroundImage, ic?ic.textContent+'/'+ic.style.color:'',
  cs.borderBottomWidth+' '+cs.borderBottomStyle+' '+cs.borderBottomColor, cs.borderRightWidth+' '+cs.borderRightStyle+' '+cs.borderRightColor, e.className, e.textContent.trim()].join('|'); } return o;};
const CMAP=()=>{ const m=NX.condMap(X.sheet()); const o={}; if(m) for(const [k,v] of m) o[Math.floor(k/4096)+','+(k%4096)]=J(v); return o; };
const DIFF=(a,b)=>{const out=[]; for(const k of new Set([...Object.keys(a),...Object.keys(b)])) if(a[k]!==b[k]) out.push([k,a[k]||null,b[k]||null]); return out.slice(0,6);};
const REDRAW=async()=>{ NC.forget(); X.G.preps=null; X.renderAll(); await w(150); };
// 새 길(cfOld 끔) · 옛 길(cfOld 켬)로 각각 새로 그린 화면 + 탭 전체 조건부 서식 지도 → 차이 · 끝에 cfOld 를 원래대로 돌리고 다시 그린다
const BOTH=async()=>{ const o0=NC.cfOld; let a,b,ma,mb; try{ NC.cfOld=false; await REDRAW(); a=SNAP(); ma=CMAP(); NC.cfOld=true; await REDRAW(); b=SNAP(); mb=CMAP(); } finally { NC.cfOld=o0; await REDRAW(); }
 return {n:Object.keys(a).length, mn:Object.keys(ma).length, d:DIFF(a,b), md:DIFF(ma,mb), back:NC.cfOld===false}; };
const OKB=(x)=>x.n>0&&!x.d.length&&!x.md.length&&x.back;
const PICK=(o,keys)=>{ const out={}; for(const k of keys){ const v=o[k]; out[k]=v?(()=>{const e=JSON.parse(v); return [e.fill||null,e.color||null,e.b||null];})():[null,null,null]; } return out; };
const EXPD=(got,exp)=>{ const bad=[]; for(const k of Object.keys(exp)) if(J(got[k])!==J(exp[k])) bad.push([k,got[k],exp[k]]); return bad.slice(0,6); };
"""

# ---------------------------------------------------------------- (a) 큰 탭
SA1 = r"""await tab('t01'); await saved(); const E=__EXP__; const m0=CMAP(); const g=PICK(m0,Object.keys(E)); const bad=EXPD(g,E);
const dom={A2:BG(1,0),A3:BG(2,0),A4:BG(3,0),B2:FC(1,1),B3:FC(2,1),E4:BG(3,4)};
const r={bad,dom,mn:Object.keys(m0).length}; r.both=await SAME_BIG();
return (!bad.length&&dom.A2===RED&&dom.A3===RED&&dom.A4!==RED&&dom.B2===BLU&&dom.B3!==BLU&&OKB(r.both)&&r.both.mn>1000)||J(r);""".replace("__EXP__", json.dumps(EXP_A1))
SAME_BIG = r"""const SAME_BIG=async()=>{ const x=await BOTH(); X.selectCell(1199,0); await w(400); const y=await BOTH(); X.selectCell(0,0); await w(300); return {n:x.n+y.n, mn:x.mn, d:x.d.concat(y.d), md:x.md.concat(y.md), back:x.back&&y.back, far:y.n}; };
"""
SA2 = r"""await tab('t01'); X.selectCell(0,0); await w(200);
await put(4,1,'0'); await put(5,2,'6'); await put(7,4,'6');
X.mutate(()=>{ const s=S.deck.sheets[TI('t01')]; N.setInput(s,'A1200','1499'); N.setInput(s,'B1300','6'); }); await w(400);
const E=__EXP__; const m0=CMAP(); const g=PICK(m0,Object.keys(E)); const bad=EXPD(g,E);
const dom={A5:BG(4,0),B5:FC(4,1),A6:BG(5,0),C6:FC(5,2),E8:BG(7,4)};
const r={bad,dom}; r.both=await SAME_BIG();
return (!bad.length&&OKB(r.both))||J(r);""".replace("__EXP__", json.dumps(EXP_A2))
SA_OBS = r"""await tab('t01'); const sh=X.sheet(), T=(f)=>{ const t0=performance.now(); for(let i=0;i<3;i++) f(); return Math.round((performance.now()-t0)/3); };
const o0=NC.cfOld; let neu, old, edit;
try{ NC.cfOld=false; NX.condMap(sh); neu=T(()=>{ NC.forget(); NX.condMap(sh); }); NC.cfOld=true; old=T(()=>{ NC.forget(); NX.condMap(sh); }); } finally { NC.cfOld=o0; }
const t0=performance.now(); await put(2,1,'5'); edit=Math.round(performance.now()-t0-490);
await REDRAW(); return J({condMapMs:{neu,old}, editRenderMs:edit, cells:Object.keys(sh.cells).length, rules:sh.conds.length, back:NC.cfOld===false});"""

# ---------------------------------------------------------------- (b) 값만 보는 규칙
SB = r"""await tab('t02'); const r={A:[0,1,2,3,4,5,6,7].map(i=>BG(i,0)===RED), B:[0,1,2,3,4,5].map(i=>BG(i,1)===GRN), C:[0,1,2,3,4,5].map(i=>BG(i,2)===BLU),
 D:[0,1,2,3,4].map(i=>FC(i,3)===RED), E:[0,1,2,3,4].map(i=>FW(i,4)==='700'), F:[0,6,7,8,9].map(i=>BG(i,5)===RED), G:[0,3,4,5].map(i=>BG(i,6)===GRN),
 H:[BG(0,7),BG(2,7),BG(4,7)], I:[0,4].map(i=>/linear-gradient/.test(BI(i,8)||'')), Jt:[TX(0,9),TX(2,9)], J:[0,1,2,3].map(i=>BG(i,9)===RED), Kt:[TX(0,10),TX(1,10)], K:[0,1,2].map(i=>BG(i,10)===GRN), L:[0,1,2].map(i=>!!ICO(i,11))};
const T=(a,b)=>J(a)===J(b);
const ok=T(r.A,[false,true,true,false,true,true,false,false])&&T(r.B,[false,true,false,false,false,true])&&T(r.C,[true,true,false,true,false,false])&&T(r.D,[true,false,true,false,true])
 &&T(r.E,[true,true,false,true,false])&&T(r.F,[false,false,true,true,true])&&T(r.G,[false,false,true,true])&&T(r.H,[WHT,'rgb(255, 128, 128)',RED])&&T(r.I,[true,true])
 &&T(r.Jt,['1.50','3.00'])&&T(r.J,[true,false,false,true])&&T(r.Kt,['1.0','1.0'])&&T(r.K,[true,true,false])&&T(r.L,[true,true,true]);
r.both=await BOTH(); return (ok&&OKB(r.both))||J(r);"""
# 보이는 글(opt.text)은 글로 견주는 규칙(중복 · 고유 · 텍스트 · 글 비교)만 부른다 - 값만 보는 규칙(상위 · 평균 · 색조 · 막대 · 아이콘 · 숫자 비교 · 수식)은 0번
SB2 = r"""await tab('t02'); const sh=X.sheet(); const cnt=(cd)=>{ let n=0; NC.condEval(sh,[cd],{rows:12,cols:12,doc:S.deck,text:(r,c,v)=>{ n++; return v==null?'':String(v); }}); return n; };
const by={}; for(const cd of sh.conds) by[cd.type+(cd.op?':'+cd.op:'')+'@'+cd.range]=cnt(cd);
by['gt5@F1:F10']=cnt({range:'F1:F10',type:'gt',value:5,style:{fill:'#FF0000'}}); by['eqTxt@B1:B6']=cnt({range:'B1:B6',type:'eq',value:'a',style:{fill:'#FF0000'}}); by['formula@F1:F10']=cnt({range:'F1:F10',type:'formula',value:'=F1>5',style:{fill:'#FF0000'}});
const want={'dup@A1:A8':8,'unique@B1:B6':6,'text:contains@C1:C6':6,'text:begins@D1:D5':5,'text:ends@E1:E5':5,'top@F1:F10':0,'above@G1:G6':0,'scale@H1:H5':0,'bar@I1:I5':0,'text:contains@J1:J4':4,'dup@K1:K3':3,'icons@L1:L3':0,'gt5@F1:F10':0,'eqTxt@B1:B6':6,'formula@F1:F10':0};
return J(by)===J(want)||J({by,want});"""

# ---------------------------------------------------------------- (c) 다른 탭 참조
SC1 = r"""await tab('t04'); const r={B:[0,1,2].map(i=>BG(i,1)===RED), A:[1,2,3,4,5].map(i=>BG(i,0)===GRN), C:[1,2,3,4,5].map(i=>FC(i,2)===BLU)};
const T=(a,b)=>J(a)===J(b); r.both=await BOTH();
return (T(r.B,[true,true,true])&&T(r.A,[true,false,true,false,true])&&T(r.C,[false,false,false,true,true])&&OKB(r.both))||J(r);"""
SC2 = r"""await tab('t03'); await put(0,0,'3'); await put(2,0,'2'); await tab('t04');
const r={B:[0,1,2].map(i=>BG(i,1)===RED), A:[1,2,3,4,5].map(i=>BG(i,0)===GRN), C:[1,2,3,4,5].map(i=>FC(i,2)===BLU)};
const T=(a,b)=>J(a)===J(b); r.both=await BOTH();
return (T(r.B,[false,false,false])&&T(r.A,[true,true,true,false,true])&&T(r.C,[false,false,false,false,false])&&OKB(r.both))||J(r);"""

# ---------------------------------------------------------------- (d) 표 구조적 참조
SD = r"""await tab('t05'); const r={A:[1,2,3,4,5].map(i=>[0,1,2].map(c=>BG(i,c)===RED)), C:[1,2,3,4,5].map(i=>FC(i,2)===BLU), D:[1,2,5].map(i=>BG(i,3)===GRN)};
const T=(a,b)=>J(a)===J(b); const F=[false,false,false], R3=[true,true,true]; r.both=await BOTH();
const ok1=T(r.A,[F,R3,F,R3,F])&&T(r.C,[false,false,true,false,false])&&T(r.D,[false,false,false])&&OKB(r.both);
await put(3,1,'9'); const r2={A4:[0,1,2].map(c=>BG(3,c)===RED), C4:FC(3,2)===BLU}; r2.both=await BOTH();
return (ok1&&T(r2.A4,R3)&&!r2.C4&&OKB(r2.both))||J({r,r2});"""

# ---------------------------------------------------------------- (e) ROW · COLUMN · 줄무늬 · OFFSET · INDIRECT
SE = r"""await tab('t06'); const r={A:[0,1,2,3,4,5,6,7].map(i=>BG(i,0)===GRN), BD:[0,1,2,3].map(i=>[1,2,3].map(c=>BG(i,c)===BLU)), EH:[0,1,2,3].map(i=>[4,5,6,7].map(c=>BG(i,c)===RED)),
 I:[0,1,2,3,4,5,6,7].map(i=>BG(i,8)===RED), Jc:[0,1,2,3,4,5,6,7].map(i=>BG(i,9)===GRN), chk:[4,5,6,7].map(i=>[1,2,3].map(c=>FC(i,c)===RED))};
const T=(a,b)=>J(a)===J(b); r.both=await BOTH();
const ok=T(r.A,[false,true,false,true,false,true,false,true])&&r.BD.every(x=>T(x,[false,true,false]))&&T(r.EH,[[true,false,false,false],[false,true,false,false],[false,false,true,false],[false,false,false,true]])
 &&T(r.I,[false,false,false,false,true,true,true,false])&&T(r.Jc,[false,false,false,false,false,false,true,true])&&T(r.chk,[[true,false,true],[false,true,false],[true,false,true],[false,true,false]]);
await put(7,0,'0'); const r2={I7:BG(6,8)===RED, J8:BG(7,9)===GRN, A8:BG(7,0)===GRN}; r2.both=await BOTH();
return (ok&&OKB(r.both)&&!r2.I7&&!r2.J8&&r2.A8&&OKB(r2.both))||J({r,r2});"""

# ---------------------------------------------------------------- (f) 옛 길로 떨어지는 규칙(화면) + 열이 ZZZ 를 넘는 칸(condEval 직접)
SF = r"""await tab('t07'); const r={tds:qa('#grid td[data-r][data-c]').length, B:[0,1,2].map(i=>TX(i,1)), C:[0,1,2].map(i=>BG(i,2)===RED), D:[0,1,2].map(i=>BG(i,3)===RED), E:[0,1,2].map(i=>BG(i,4)===GRN),
 F:[0,1,2].map(i=>BG(i,5)), G:[0,1,2].map(i=>FC(i,6)===RED), tpl:['SUM($B$1#)>5','A1+','B1#>1','$A1>=2','1E1+A1>11'].map(s=>NC.cfShifted(s,1,0)===undefined)};
const T=(a,b)=>J(a)===J(b); r.both=await BOTH();
return (r.tds>0&&T(r.B,['1','2','3'])&&T(r.C,[true,true,true])&&T(r.D,[false,false,false])&&T(r.E,[false,true,true])&&T(r.G,[false,true,true])&&T(r.tpl.slice(0,4),[true,true,true,false])&&OKB(r.both))||J(r);"""
SF2 = r"""const sh={id:'zzz', name:'ZZ', cells:{XFA1:1, XFB1:1, XFC1:1, XFD1:1, XFD2:5}};
const conds=[{range:'XFA1:XFD1', type:'formula', value:'=ZZX1=""', style:{fill:'#FF0000'}}, {range:'XFA1:XFD2', type:'formula', value:'=XFA$1+ZZZ1=1', style:{fill:'#00FF00'}}, {range:'XFA2:XFD2', type:'formula', value:'=$XFD$2>4', style:{b:true}}];
const run=(old)=>{ const o0=NC.cfOld; try{ NC.cfOld=old; NC.forget(); const m=NC.condEval(sh,conds,{rows:2,cols:16384,doc:{sheets:[sh]}}); return J([...m.entries()].sort((a,b)=>a[0]-b[0])); } finally { NC.cfOld=o0; } };
const neu=run(false), old=run(true), cell=[0,1,2,3].map(dc=>{ const t=NC.cfShifted('ZZX1=""',0,dc); return t===undefined?'noTpl':t===null?'old':'tpl'; });
return (neu===old&&NC.cfOld===false&&J(cell)===J(['tpl','tpl','tpl','old']))||J({neu,old,cell,back:NC.cfOld});"""

# ---------------------------------------------------------------- (g) 절대/혼합 참조 · 여러 조각
SG = r"""await tab('t08'); const at=(a)=>a.map(([r,c])=>BG(r,c)===RED);
const R1=[[1,1],[1,2],[2,1],[2,2],[3,1],[3,2],[1,4],[1,5],[2,4],[2,5],[3,4],[3,5],[4,4],[4,5]];
const r={R1:at(R1), bd:SH(1,2), R2:[[5,1],[5,2],[5,3],[0,5]].map(([r,c])=>FC(r,c)===BLU), R3:[[1,3],[2,3],[3,3],[4,3],[5,0]].map(([r,c])=>FW(r,c)==='700'), F6:BG(5,5)===GRN};
const T=(a,b)=>J(a)===J(b); r.both=await BOTH();
const ok=T(r.R1,[false,true,true,true,true,true,false,false,false,false,false,true,false,false])&&/0, 0, 255/.test(r.bd||'')&&T(r.R2,[true,false,false,false])&&T(r.R3,[false,false,true,true,false])&&r.F6&&OKB(r.both);
await put(0,0,'9'); const r2={R1:at(R1), B6:FC(5,1)===BLU, F6:BG(5,5)===GRN, D4:FW(3,3)}; r2.both=await BOTH();
return (ok&&!r2.R1.some(Boolean)&&!r2.B6&&!r2.F6&&r2.D4==='700'&&OKB(r2.both))||J({r,r2});"""

SZ = r"""return (NexaCalc.cfOld===false)||J({cfOld:NexaCalc.cfOld});"""

S9 = r"""const del=async(id)=>(await (await fetch('/api/decks',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({action:'delete',id})})).json()).ok;
const b=await del('zcfonce'); localStorage.removeItem('sheetZoom-zcfonce');
const lst=await (await fetch('/api/decks',{cache:'no-store'})).text(); const left=lst.includes('"zcfonce"')?'listed':'gone';
return (b&&left==='gone')||J({b,left});"""


def step(name, js, pre=None, dump=False, extra=""):
    s = {"name": name}
    if pre:
        s["pre"] = PRE + extra + pre
    s["js"] = PRE + extra + js
    if dump:
        s["dump"] = True
    return s


BARE = PRE.split("\n")[0] + "\n"


def bare(name, js):
    return {"name": name, "js": BARE + js}


SHEET = "/studio/sheet.html?deck=zcfonce"
P1 = [
    step(f"(a) 큰 탭 Big({NROW}행 × 5열 · 상대/혼합 수식 규칙 5개 =$B2>$C2 · =B2>=4 · =AND(MOD($A2,3)=0,$E2<5) · =$E2=MAX($B2:$C2) · =$A2=$A${NROW}) - 표본 {len(BIG_ROWS)}행 기대 서식(파이썬 계산) · 화면 A2 · A3 빨강 · B2 파랑 글자 · 새 길 = 옛 길(맨 위 · 1200행 근처 화면 + 탭 전체 지도)", SA1, extra=SAME_BIG),
    step("(a) 칸 고침(화면 B5 0 · C6 6 · E8 6 + mutate A1200 1499 · B1300 6) 뒤 표본 기대 서식 · 새 길 = 옛 길", SA2, extra=SAME_BIG),
    step("  (관찰) 큰 탭 condMap 시간 새 길 / 옛 길 · 고침 → 다시 그림 시간 - 판정 없음", SA_OBS, dump=True),
    step("(b) 값만 보는 규칙 - 중복 · 고유 · 텍스트 포함/시작/끝 · 상위 3 · 평균 이상 · 색조(흰 → 빨강 · 가운데 #FF8080) · 데이터 막대 · 아이콘 · 표시 형식 글('1.50' 에 '50' 포함 · '1.0' 중복) 기대 서식 · 새 길 = 옛 길", SB),
    step("(b) 보이는 글(opt.text)은 글로 견주는 규칙만 부름 - 중복 · 고유 · 텍스트 · 글 비교 = 칸 수 · 상위 · 평균 · 색조 · 막대 · 아이콘 · 숫자 비교 · 수식 = 0", SB2),
    step("(c) 다른 탭 참조 =Other!$A$1>5(B1:B3 빨강) · =Other!A2=A2(A2 · A4 · A6 초록) · ='Other'!$A$1+A2>10(C5 · C6 파랑 글자) · 새 길 = 옛 길", SC1),
    step("(c) Other!A1 7 → 3 · Other!A3 0 → 2 뒤 Ref - B 꺼짐 · A3 초록 · C 꺼짐 · 새 길 = 옛 길", SC2),
    step("(d) 표 구조적 참조 =[@값]>3(A3:C3 · A5:C5 빨강) · =표1[@값]=2(C4 파랑 글자) · 표 밖 [@값](#REF! - 꺼짐) → B4 9 고침 뒤 A4:C4 빨강 · C4 파랑 꺼짐 · 새 길 = 옛 길", SD),
    step("(e) MOD(ROW(),2)=0 줄무늬 · COLUMN()=3 · ROW()=COLUMN()-4 대각 · OFFSET($A1,1,0)>5 · INDIRECT(\"A\"&ROW())>6 · MOD(ROW(A1)+COLUMN(A1),2)=0 체크무늬 → A8 0 고침 뒤 I7 · J8 꺼짐 · 새 길 = 옛 길", SE),
    step("(f) 옛 길로 떨어지는 규칙 - SUM($B$1#)>5(전부 빨강) · 구문 오류 =A1+(꺼짐) · 참조 앞 숫자 1E1+A1>11(E2 · E3) · B1#>1 · 뒤 규칙 $A1>=2 는 새 길(G2 · G3) · 틀 없음 3개(1E1 은 덤프만) · 화면 깨지지 않음 · 새 길 = 옛 길", SF),
    step("(f) 열이 ZZZ 를 넘는 칸 - XFA1:XFD1 =ZZX1=\"\"(XFD1 만 칸 하나 옛 길) · =XFA$1+ZZZ1=1 · =$XFD$2>4 condEval 직접 새 길 = 옛 길 · cfOld 원래대로", SF2),
    step("(g) 절대/혼합 $A2 · B$1 · $A$1 · 여러 조각(B2:C4 E2:F5 빨강 + 조건부 테두리 파랑) · A$1<$B1(B6:D6 F1 - F1 은 시트 밖 #REF!) · SUM($A$1:A1)>5(D2:D5 A6 - A6 은 열 밖) · $A$1=1 → A1 9 고침 뒤 · 새 길 = 옛 길", SG),
    step("cfOld 가 원래대로(false)", SZ),
]
P3 = [bare("정리 - zcfonce 지우기(POST /api/decks delete → 휴지통) · 덱 목록에 없음", S9)]

doc = {"base": "http://127.0.0.1:5667", "timeout": 600, "pages": [
    {"url": "/studio/#tbltest/1", "wait": 2500, "steps": [{"name": "조건부 서식 한 번 분석 시험 시트 만들기(zcfonce - 탭 8개)", "js": MAKE}]},
    {"url": SHEET, "wait": 3000, "steps": P1},
    {"url": "/studio/#tbltest/1", "wait": 2500, "steps": P3},
]}
out.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
print("ok", out)
