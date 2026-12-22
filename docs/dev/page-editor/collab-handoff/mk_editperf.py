# 시트 편집 성능 정확성(0.26.50 - b50d848 · 5441124 · 7363ee2) → studio/tests/scenarios/editperf_test.json
#   Q1 탭별 격자 사전 결과 기억(G.preps · LRU 8 · renderGrid("tab") · switchTab 에서 prepDrop 뺌)
#   Q2 조건부 서식 · 유효성 판정이 마지막 recalc 의 계산기를 다시 씀(recalc {retain} · NexaCalc.forget/retained)
#   (Q3 자동 저장 직렬화는 기존 시나리오 · full 이 덮는다 - 여기서는 하지 않음)
# 판정 = 화면 칸(#grid td[data-r][data-c])의 계산된 배경 · 테두리 · 그림자 · colspan/rowspan · class(dvx 등) · 글을 덤프해
#   "새로 그린 화면"(NexaCalc.forget() · G.preps=null · renderAll - 남긴 계산기 · 사전 결과 없이)과 대조 + 기대 색을 직접 적은 것.
# VBA 결과 대기(pend)로 계산기를 남기지 않는 경우는 만들기 어려워 뺐다(sheetcalc 단위 시험 몫).
# 덱 = zeditperf(이 시나리오 전용 · 탭 A · B · D). 끝에 덱을 지운다(휴지통).
#   python mk_editperf.py [--out <json>]
import json
import sys
from pathlib import Path

SC = Path(__file__).resolve().parents[4] / "studio" / "tests" / "scenarios"
out = Path(sys.argv[sys.argv.index("--out") + 1]) if "--out" in sys.argv else SC / "editperf_test.json"

RED, GRN, BLU = "#FF0000", "#00FF00", "#0000FF"
DECK = {"id": "zeditperf", "title": "편집 성능 정확성", "kind": "sheet", "slides": [], "sheets": [
    {"id": "t01", "name": "A", "merges": ["E1:F2"],
     "cells": {"A1": 3, "A2": 8, "A3": {"f": "=B!A1*1"}, "A4": 10, "C1": "x", "C2": "x", "C3": "x", "C4": "x", "G1": "y",
               "E1": {"v": "병합", "bd": {"b": {"c": BLU, "w": 2}, "r": {"c": BLU, "w": 2}}}},
     "conds": [{"range": "A1:A4", "type": "gt", "value": 5, "style": {"fill": RED}},
               {"range": "C1:C4", "type": "formula", "value": "=$A1>5", "style": {"fill": GRN}},
               {"range": "G1", "type": "formula", "value": "=B!$A$1>5", "style": {"fill": BLU}}]},
    {"id": "t02", "name": "B", "cells": {"A1": 2, "B1": {"f": "=A!A2+1"}, "C1": "x"},
     "conds": [{"range": "B1", "type": "gt", "value": 5, "style": {"fill": RED}},
               {"range": "C1", "type": "formula", "value": "=$B$1>5", "style": {"fill": GRN}}]},
    {"id": "t03", "name": "D", "cells": {"A1": 3, "B1": {"f": "=SEQUENCE(A1)"}},
     "conds": [{"range": "B1:B10", "type": "gt", "value": 2, "style": {"fill": RED}}],
     "validations": [{"range": "B1:B10", "list": ["1", "2", "3"]}]}]}

MAKE = r"""const put=async(id,d)=>(await fetch('/api/deck/'+id+'?force=1',{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)})).status;
const a=await put('zeditperf',%s);
localStorage.removeItem('sheetZoom-zeditperf');
return a===200||'put '+a;""" % json.dumps(DECK, ensure_ascii=False)

# 공용 - 모든 단계(pre · js) 앞에 붙인다
PRE = r"""const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s); const qa=(s)=>[...document.querySelectorAll(s)]; const J=(o)=>JSON.stringify(o);
await until(()=>window.NexaSheet&&NexaSheet.S&&NexaSheet.S.deck&&window.NexaCalc&&document.body.dataset.ready==='1',15000);
const N=NexaSheet, X=N.x, S=N.S, ED=()=>X.ED(), NC=NexaCalc;
const TI=(id)=>S.deck.sheets.findIndex(s=>s.id===id);
const raw=(id,k)=>{const s=S.deck.sheets[TI(id)]; const c=s&&s.cells[k]; return c===undefined?null:c;};
const V=(id,k)=>{const c=raw(id,k); return c&&typeof c==='object'?(c.v===undefined?null:c.v):c;};
const td=(r,c)=>q('#grid td[data-r="'+r+'"][data-c="'+c+'"]');
const TX=(r,c)=>{const e=td(r,c); return e?e.textContent.trim():null;};
const BG=(r,c)=>{const e=td(r,c); return e?getComputedStyle(e).backgroundColor:null;};
const DVX=(r,c)=>{const e=td(r,c); return !!e&&e.classList.contains('dvx');};
const RED='rgb(255, 0, 0)', GRN='rgb(0, 255, 0)', BLU='rgb(0, 0, 255)';
const KD=(t,key,o)=>{const ev=new KeyboardEvent('keydown',{key,bubbles:true,cancelable:true,composed:true,...(o||{})}); (t||document.activeElement||document.body).dispatchEvent(ev); return ev;};
const TOAST=()=>{const t=q('#toast'); return t?t.textContent:null;};
const clrT=()=>{const t=q('#toast'); if(t){ t.textContent=''; t.classList.remove('show'); }};
const HIT=(id)=>!!(X.G.preps&&X.G.preps.has(id));
const tab=async(id)=>{ const i=TI(id); if(S.ti!==i){ X.switchTab(i); await until(()=>X.sheet().id===id,5000); await w(250); } return X.sheet().id===id; };
const put=async(r,c,t)=>{ if(S.edit) X.endEdit(true); X.selectCell(r,c); await w(60); X.startEdit('enter',t); await w(80); KD(ED(),'Enter'); await w(350); };
const saved=async()=>{ await until(()=>!S.dirty,10000); await w(300); return !S.dirty; };
const SNAP=()=>{const o={}; for(const e of qa('#grid td[data-r][data-c]')){ const r=+e.dataset.r, c=+e.dataset.c; if(r>12||c>10) continue; const cs=getComputedStyle(e);
 o[r+','+c]=[cs.backgroundColor, cs.borderBottomWidth+' '+cs.borderBottomStyle+' '+cs.borderBottomColor, cs.borderRightWidth+' '+cs.borderRightStyle+' '+cs.borderRightColor, cs.boxShadow, e.colSpan, e.rowSpan, e.className, e.textContent.trim()].join('|'); } return o;};
const FRESH=async()=>{ NC.forget(); X.G.preps=null; X.renderAll(); await w(150); return SNAP(); };
const DIFF=(a,b)=>{const out=[]; for(const k of new Set([...Object.keys(a),...Object.keys(b)])) if(a[k]!==b[k]) out.push([k,a[k]||null,b[k]||null]); return out.slice(0,6);};
const SAME=async()=>{ const a=SNAP(); const b=await FRESH(); return {n:Object.keys(a).length, d:DIFF(a,b)}; };
const RET=()=>!!NC.retained();
const lastMenu=()=>{const ms=qa('.menu'); return ms[ms.length-1]||null;};
const MCLICK=(t)=>{const m=lastMenu(); const b=m&&[...m.querySelectorAll('button[data-i]')].find(b=>b.textContent.replace(/^✓ /,'').startsWith(t)); if(b) b.click(); return !!b;};
const TABMENU=async(i,label)=>{ const b=q('#tabs [data-ti="'+i+'"]'); if(!b) return false; const rc=b.getBoundingClientRect(); b.dispatchEvent(new MouseEvent('contextmenu',{bubbles:true,cancelable:true,clientX:rc.left+5,clientY:rc.top+5})); await w(250); const ok=MCLICK(label); await w(300); return ok; };
"""

# ---------------------------------------------------------------- P1 (자동 계산)
S0 = r"""await tab('t01'); await saved(); const r={A1:BG(0,0),A2:BG(1,0),A3:BG(2,0),A4:BG(3,0),C1:BG(0,2),C2:BG(1,2),C4:BG(3,2),G1:BG(0,6),A3t:TX(2,0),
 E1span:[td(0,4)&&td(0,4).colSpan, td(0,4)&&td(0,4).rowSpan], F1:!!td(0,5), E1bd:td(0,4)&&getComputedStyle(td(0,4)).borderBottomColor, ret:RET()};
r.same=await SAME();
return (r.A1!==RED&&r.A2===RED&&r.A3!==RED&&r.A4===RED&&r.C1!==GRN&&r.C2===GRN&&r.C4===GRN&&r.G1!==BLU&&r.A3t==='2'&&J(r.E1span)==='[2,2]'&&!r.F1&&r.E1bd===BLU&&r.same.n>20&&!r.same.d.length)||J(r);"""

S1A = r"""await tab('t01'); X.G.preps=null; X.renderAll(); await w(150); const s0=SNAP(); await tab('t02'); const hit=HIT('t01'); await tab('t01'); const s1=SNAP(); const d=DIFF(s0,s1);
const r={hit,d,ret:RET()}; r.same=await SAME();
return (hit&&!d.length&&!r.same.d.length)||J(r);"""

S1B = r"""await tab('t02'); await put(0,0,'9'); const ret=RET(); const hit=HIT('t01'); await tab('t01');
const r={ret,hit,A3:V('t01','A3'),A3t:TX(2,0),A3bg:BG(2,0),C3:BG(2,2),G1:BG(0,6),E1span:[td(0,4).colSpan,td(0,4).rowSpan]}; r.same=await SAME();
return (r.ret&&!r.hit&&r.A3===9&&r.A3t==='9'&&r.A3bg===RED&&r.C3===GRN&&r.G1===BLU&&J(r.E1span)==='[2,2]'&&!r.same.d.length)||J(r);"""

S1C = r"""await tab('t02'); X.G.preps=null; await tab('t01'); await tab('t02');
X.mutate(()=>{ const a=S.deck.sheets[TI('t01')]; N.setInput(a,'A1','7'); N.setInput(a,'A4','1'); a.merges=(a.merges||[]).concat(['C6:D7']); a.cells.C6={v:'새 병합', bd:{b:{c:'#00FF00',w:2}}}; a.cells.E1={v:'병합', bd:{b:{c:'#FF0000',w:2},r:{c:'#FF0000',w:2}}}; }); await w(300);
const hit=HIT('t01'); await tab('t01'); const c6=td(5,2);
const r={hit,A1:BG(0,0),C1:BG(0,2),A4:BG(3,0),C4:BG(3,2),C6:c6&&[c6.colSpan,c6.rowSpan,c6.textContent.trim(),getComputedStyle(c6).borderBottomColor],D6:!!td(5,3),E1bd:getComputedStyle(td(0,4)).borderBottomColor}; r.same=await SAME();
return (!r.hit&&r.A1===RED&&r.C1===GRN&&r.A4!==RED&&r.C4!==GRN&&J(r.C6)===J([2,2,'새 병합',GRN])&&!r.D6&&r.E1bd===RED&&!r.same.d.length)||J(r);"""

S2F = r"""await tab('t01'); await put(1,0,'1'); const a={A2:BG(1,0),C2:BG(1,2),ret:RET()}; await put(1,0,'6'); const b={A2:BG(1,0),C2:BG(1,2),ret:RET(),B1:V('t02','B1')};
await put(0,0,'2'); const c={A1:BG(0,0),C1:BG(0,2)}; const r={a,b,c}; r.same=await SAME();
return (a.A2!==RED&&a.C2!==GRN&&a.ret&&b.A2===RED&&b.C2===GRN&&b.ret&&b.B1===7&&c.A1!==RED&&c.C1!==GRN&&!r.same.d.length)||J(r);"""

S2G_PRE = r"""await tab('t01'); await put(1,3,'z'); if(S.edit) X.endEdit(true); X.selectCell(0,7); X.startEdit('edit','=A3+A2'); await w(150); ED().focus(); ED().setSelectionRange(1,3); await w(150); clrT();
window.__ep={sel:ED().value.slice(ED().selectionStart,ED().selectionEnd), ret:RET()}; return true;"""
S2G = r"""const p=window.__ep, r={p, v:ED().value, edit:!!S.edit};
return (p.sel==='A3'&&p.ret&&r.v==='=9+A2'&&r.edit)||J(r);"""
S2G2_PRE = r"""ED().focus(); const n=ED().value.length; ED().setSelectionRange(n,n); await w(100); clrT(); return true;"""
S2G2 = r"""const r={t:TOAST(), v:ED().value}; KD(ED(),'Escape'); await w(300); r.edit=!!S.edit; r.H1=raw('t01','H1');
return (r.t==='= 15'&&r.v==='=9+A2'&&!r.edit&&r.H1===null)||J(r);"""

S2E = r"""await tab('t03'); const a={B:[0,1,2].map(i=>[TX(i,1),BG(i,1),DVX(i,1)]), B4:TX(3,1)};
await put(0,0,'5'); const b={B:[0,1,2,3,4,5].map(i=>[TX(i,1),BG(i,1),DVX(i,1)]), ret:RET()}; b.same=await SAME();
await put(0,2,'z'); const c={ret:RET(), B:[3,4].map(i=>[TX(i,1),BG(i,1),DVX(i,1)])}; c.same=await SAME();
await put(0,0,'2'); const d={B:[0,1,2,3,4].map(i=>[TX(i,1),BG(i,1),DVX(i,1)]), ret:RET(), sp:raw('t03','B3')}; d.same=await SAME();
const nr=(x)=>x[1]!==RED;
const ok=J(a.B.map(x=>x[0]))===J(['1','2','3'])&&nr(a.B[0])&&nr(a.B[1])&&a.B[2][1]===RED&&!a.B.some(x=>x[2])&&a.B4===''
 &&J(b.B.map(x=>x[0]))===J(['1','2','3','4','5',''])&&b.B[2][1]===RED&&b.B[3][1]===RED&&b.B[4][1]===RED&&nr(b.B[5])&&J(b.B.map(x=>x[2]))===J([false,false,false,true,true,false])&&!b.ret&&!b.same.d.length
 &&c.ret&&J(c.B)===J([['4',RED,true],['5',RED,true]])&&!c.same.d.length
 &&J(d.B.map(x=>x[0]))===J(['1','2','','',''])&&d.B.every(nr)&&!d.B.some(x=>x[2])&&!d.ret&&d.sp===null&&!d.same.d.length;
return ok||J({a,b,c,d});"""

# 수동 계산(d) - 고친 값 칸은 바로 새 값 · 딸린 수식 칸(B!B1 = A!A2+1)은 저장 값(옛 값) 기준 · Shift+F9 / F9 뒤 새 값 기준
S2D_A = r"""await tab('t01'); N.setCalcMode('manual'); await w(300); const r0={mode:N.calcMode(), B1:V('t02','B1')};
await put(1,0,'2'); const a={A2:BG(1,0), C2:BG(1,2), B1:V('t02','B1'), ret:RET(), need:N.calcNeed()}; a.same=await SAME();
await tab('t02'); const b={B1t:TX(0,1), B1:BG(0,1), C1:BG(0,2)}; b.same=await SAME();
return (r0.mode==='manual'&&r0.B1===7&&a.A2!==RED&&a.C2!==GRN&&a.B1===7&&!a.ret&&a.need&&!a.same.d.length&&b.B1t==='7'&&b.B1===RED&&!b.same.d.length)||J({r0,a,b});"""
# 관찰 - 수동에서 수식 규칙(=$B$1>5)이 저장 값(7 → 초록)인지 새로 계산한 값(3 → 초록 아님)인지(엑셀 = 저장 값). 판정하지 않고 덤프만
S2D_OBS = r"""await tab('t02'); return J({C1:BG(0,2), green:BG(0,2)===GRN, B1:V('t02','B1'), excelLike:BG(0,2)===GRN});"""
S2D_PRE = r"""await tab('t02'); if(S.edit) X.endEdit(true); X.focusGrid(); await w(100); clrT(); return true;"""
S2D_B = r"""const r={t:TOAST(), B1:V('t02','B1'), B1t:TX(0,1), B1bg:BG(0,1), C1:BG(0,2), ret:RET()}; r.same=await SAME();
return (/^시트 계산/.test(r.t||'')&&r.B1===3&&r.B1t==='3'&&r.B1bg!==RED&&r.C1!==GRN&&!r.ret&&!r.same.d.length)||J(r);"""
S2D_C_PRE = r"""await tab('t01'); await put(1,0,'8'); window.__ep={B1:V('t02','B1')}; await tab('t02'); window.__ep.B1bg=BG(0,1); X.focusGrid(); await w(100); clrT(); return true;"""
S2D_C = r"""const p=window.__ep, r={p, t:TOAST(), B1:V('t02','B1'), B1t:TX(0,1), B1bg:BG(0,1), C1:BG(0,2), ret:RET(), need:N.calcNeed()}; r.same=await SAME();
N.setCalcMode('auto'); await w(300); r.mode=N.calcMode();
return (p.B1===3&&p.B1bg!==RED&&/^지금 계산/.test(r.t||'')&&r.B1===9&&r.B1t==='9'&&r.B1bg===RED&&r.C1===GRN&&r.ret&&!r.need&&!r.same.d.length&&r.mode==='auto')||J(r);"""

# ---------------------------------------------------------------- Q1(b) 탭 10개 더 · LRU 8 넘게 오가기
S1D = r"""X.mutate(()=>{ for(let i=4;i<=13;i++){ const id='t'+String(i).padStart(2,'0'); S.deck.sheets.push({id, name:'T'+i, cells:{A1:i, B1:'탭'+i, C1:{f:'=A1*10'}}, conds:[{range:'A1:C1', type:'gt', value:5, style:{fill:'#FF0000'}}], ...(i%2?{merges:['D1:E2']}:{})}); } }); await w(300);
const ids=S.deck.sheets.map(s=>s.id), p1={}, p2={}, hits={}, bad=[];
for(const id of ids){ await tab(id); p1[id]=SNAP(); }
const size=X.G.preps?X.G.preps.size:-1, kept=X.G.preps?[...X.G.preps.keys()]:[];
for(const id of [...ids].reverse()){ hits[id]=HIT(id); await tab(id); p2[id]=SNAP(); }
for(const id of ids){ await tab(id); const f=await FRESH(); const d1=DIFF(p1[id],f), d2=DIFF(p2[id],f); if(d1.length||d2.length) bad.push({id,d1,d2}); }
const t4=S.deck.sheets[TI('t04')]; await tab('t04'); const e={A1:TX(0,0),B1:TX(0,1),C1:TX(0,2),bg:BG(0,0)}; await tab('t13'); const f={A1:TX(0,0),C1:TX(0,2),bg:BG(0,0),D1:td(0,3)&&[td(0,3).colSpan,td(0,3).rowSpan]};
const nHit=Object.values(hits).filter(Boolean).length;
const r={n:ids.length,size,kept,hits,nHit,bad,e,f};
return (ids.length===13&&size===8&&J(kept)===J(ids.slice(5))&&nHit===8&&J(ids.slice(5).every(id=>hits[id]))==='true'&&!hits.t01&&!bad.length&&e.A1==='4'&&e.B1==='탭4'&&e.C1==='40'&&e.bg!==RED&&J(f)===J({A1:'13',C1:'130',bg:RED,D1:[2,2]}))||J(r);"""

# ---------------------------------------------------------------- Q1(c) 이름 바꾸기 · 옮기기 · 삭제 · 추가(지운 id 다시 씀)
S1E = r"""await tab('t01'); const okR=await TABMENU(TI('t02'),'이름 바꾸기'); const inp=q('#tabs input'); let rn=false; if(inp){ inp.value='BB'; KD(inp,'Enter'); await w(400); rn=true; }
const a={okR, rn, name:S.deck.sheets[TI('t02')].name, A3f:raw('t01','A3')&&raw('t01','A3').f, G1:(S.deck.sheets[TI('t01')].conds||[])[2]};
const okM=await TABMENU(TI('t01'),'오른쪽으로 옮기기'); a.okM=okM; a.order=S.deck.sheets.slice(0,3).map(s=>s.name);
X.mutate(()=>{ S.deck.sheets.splice(TI('t07'),1); }); await w(300);
const ids0=new Set(S.deck.sheets.map(s=>s.id)); let nid=''; for(let i=1;;i++){ nid='t'+String(i).padStart(2,'0'); if(!ids0.has(nid)) break; }
X.mutate(()=>{ S.deck.sheets.push({id:nid, name:'N7', cells:{A1:100, B1:'새 탭'}, conds:[{range:'A1', type:'lt', value:5, style:{fill:'#0000FF'}}]}); }); await w(300);
const ids=S.deck.sheets.map(s=>s.id), p1={}, p2={}, bad=[];
for(const id of ids){ await tab(id); p1[id]=SNAP(); }
for(const id of [...ids].reverse()){ await tab(id); p2[id]=SNAP(); }
const look={}; for(const id of ids){ await tab(id); look[id]=[X.sheet().name, TX(0,0), TX(0,1)]; const f=await FRESH(); const d1=DIFF(p1[id],f), d2=DIFF(p2[id],f); if(d1.length||d2.length) bad.push({id,d1,d2}); }
await tab('t01'); const A={A3t:TX(2,0), A3:BG(2,0), G1:BG(0,6)};
const r={a,nid,ids,look,bad,A};
return (okR&&rn&&a.name==='BB'&&a.A3f==='=BB!A1*1'&&okM&&J(a.order)===J(['BB','A','D'])&&nid==='t07'&&ids.length===13&&J(look.t07)===J(['N7','100','새 탭'])&&J(look.t02)===J(['BB','9','9'])&&J(look.t08)===J(['T8','8','탭8'])
 &&look.t01[0]==='A'&&!bad.length&&A.A3t==='9'&&A.A3===RED)||J(r);"""
# 관찰 - 탭 이름을 바꿔도 조건부 서식 수식(=B!$A$1>5)은 옛 이름 그대로라 G1 이 파랑을 잃는다(셀 수식만 고침 - renameTab · Q1/Q2 와 무관한 전부터의 동작). 판정 없이 덤프만
S1E_OBS = r"""await tab('t01'); const cd=(S.deck.sheets[TI('t01')].conds||[])[2]; return J({cond:cd&&cd.value, G1:BG(0,6), blue:BG(0,6)===BLU});"""

S9 = r"""const del=async(id)=>(await (await fetch('/api/decks',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({action:'delete',id})})).json()).ok;
const b=await del('zeditperf'); localStorage.removeItem('sheetZoom-zeditperf');
const lst=await (await fetch('/api/decks',{cache:'no-store'})).text(); const left=lst.includes('"zeditperf"')?'listed':'gone';
return (b&&left==='gone')||J({b,left});"""


def step(name, js, pre=None, cdp=None, dump=False):
    s = {"name": name}
    if pre:
        s["pre"] = PRE + pre
    if cdp:
        s["cdp"] = cdp
    s["js"] = PRE + js
    if dump:
        s["dump"] = True
    return s


BARE = PRE.split("\n")[0] + "\n"  # w · q · qa · J 만(시트 준비를 기다리지 않는 단계)


def bare(name, js):
    return {"name": name, "js": BARE + js}


def keys(key, code, vk, mod):
    return [{"method": "Input.dispatchKeyEvent", "params": {"type": "rawKeyDown", "key": key, "code": code, "windowsVirtualKeyCode": vk, "nativeVirtualKeyCode": vk, "modifiers": mod}},
            {"method": "Input.dispatchKeyEvent", "params": {"type": "keyUp", "key": key, "code": code, "windowsVirtualKeyCode": vk, "nativeVirtualKeyCode": vk, "modifiers": mod}, "wait": 500}]


F9 = lambda mod: keys("F9", "F9", 120, mod)  # noqa: E731 - modifiers: Alt 1 · Ctrl 2 · Shift 8

SHEET = "/studio/sheet.html?deck=zeditperf"
P1 = [
    step("(준비) 탭 A - 조건부 서식 값 > 5 빨강(A2 · A4) · 수식 규칙 =$A1>5 초록(C2 · C4) · 다른 탭 규칙 =B!$A$1>5 파랑 아님(G1) · A3(=B!A1*1) '2' · E1:F2 병합 2×2 · 아래 테두리 파랑 · 새로 그린 화면과 같음", S0),
    step("Q1(a) 문서를 안 바꾸고 A → B → A - A 의 사전 결과를 다시 씀(G.preps 에 t01) · 화면이 전과 · 새로 그린 것과 같음", S1A),
    step("Q1(a)·Q2(f) 탭 B 에서 B!A1 2 → 9(A!A3 이 참조) - 남긴 계산기 있음 · A 의 사전 결과는 버려짐 · A 로 오면 A3 '9' 빨강 · C3(=$A3>5) 초록 · G1(=B!$A$1>5) 파랑 · 병합 그대로 · 새로 그린 화면과 같음", S1B),
    step("Q1(a) 탭 A 사전 결과가 있는 채로 탭 B 에서 X.mutate 로 A 를 고침(A1 7 · A4 1 · 병합 C6:D7 추가 · E1 테두리 빨강) → A 로 오면 A1 빨강 · C1 초록 · A4 · C4 꺼짐 · C6 2×2 '새 병합' 초록 밑줄 · E1 빨강 테두리 · 새로 그린 화면과 같음", S1C),
    step("Q2(f) 탭 A 에서 A2 8 → 1 → 6 → A1 7 → 2 - 고칠 때마다 값 규칙(A열) · 수식 규칙(=$A1>5 · C열)이 바로 새 값 · 남긴 계산기 있음 · B!B1(=A!A2+1) 7 · 새로 그린 화면과 같음", S2F),
    step("Q2(g) 수식 편집 중 F9(실제 키) - H1 '=A3+A2' 에서 'A3' 고르고 F9 → '=9+A2'(남긴 계산기로 계산한 값 · 편집 이어짐)", S2G, pre=S2G_PRE, cdp=F9(0)),
    step("Q2(g) 고르지 않고 F9 → 알림 '= 15'(9+6 · 수식 그대로) · Esc 로 H1 그대로(빈 칸)", S2G2, pre=S2G2_PRE, cdp=F9(0)),
    step("Q2(e) 탭 D - B1 =SEQUENCE(A1): 3칸(B3 빨강 · 목록 1·2·3 안이라 표지 없음) → A1 5 → 5칸(B3~B5 빨강 · B4 · B5 목록 밖 표지 dvx · 넘침 모양이 바뀌어 계산기를 남기지 않음) → C1 'z'(모양 그대로 - 남김 · 표지 그대로) → A1 2 → 2칸(B3~ 빈 칸 · 빨강 · 표지 없음 · 남기지 않음) · 각각 새로 그린 화면과 같음", S2E),
    step("Q2(d) 수동 계산 - A!A2 8 → 2: A2 · C2 바로 새 값 기준(꺼짐) · B!B1(=A!A2+1) 저장 값 7 그대로(남긴 계산기 없음 · '계산' 표지) / 탭 B: B1 '7' 빨강(옛 값 기준) · 새로 그린 화면과 같음", S2D_A),
    step("  (관찰) 수동에서 B!C1 수식 규칙 =$B$1>5 가 저장 값 7 기준(초록)인지 다시 계산한 3 기준(초록 아님)인지 - 판정 없음", S2D_OBS, dump=True),
    step("Q2(d) 수동 - 탭 B 에서 실제 키 Shift+F9 → '시트 계산' · B1 3 · 빨강 꺼짐 · C1 초록 아님 · 시트 계산은 계산기를 남기지 않음 · 새로 그린 화면과 같음", S2D_B, pre=S2D_PRE, cdp=F9(8)),
    step("Q2(d) 수동 - A!A2 2 → 8(B!B1 은 3 그대로 · 빨강 아님) → 탭 B 에서 실제 키 F9 → '지금 계산' · B1 9 빨강 · C1 초록 · 계산기 남김 · '계산' 표지 꺼짐 · 새로 그린 화면과 같음 · 자동으로 되돌림", S2D_C, pre=S2D_C_PRE, cdp=F9(0)),
    step("Q1(b) 탭 10개 추가(t04~t13 · 13개) - 차례로 13개 · 거꾸로 13개 오감: 사전 결과는 최근 8개(t06~t13)만 · 거꾸로 돌 때 그 8개만 다시 씀 · 처음 탭(t01)은 버려졌다 다시 만듦 · 두 바퀴 모두 탭마다 새로 그린 화면과 같음 · t04 '4' 흰 바탕 · t13 '13' 빨강 · D1:E2 병합", S1D),
    step("Q1(c) 탭 메뉴로 B → 'BB' 이름 바꾸기(A!A3 = '=BB!A1*1') · A 오른쪽으로 옮기기(BB · A · D) · t07 삭제 → 새 탭 추가가 지운 id t07 을 다시 씀(N7 · 100) → 두 바퀴 오가도 탭마다 자기 내용(옛 t07 '7' 이 아님) · 새로 그린 화면과 같음 · A3 '9' 빨강", S1E),
    step("  (관찰) 탭 이름을 바꾼 뒤 조건부 서식 수식 규칙 =B!$A$1>5 가 새 이름을 따라가는지(G1 파랑) - 판정 없음", S1E_OBS, dump=True),
]
P3 = [bare("정리 - zeditperf 지우기(POST /api/decks delete → 휴지통) · 덱 목록에 없음", S9)]

doc = {"base": "http://127.0.0.1:5667", "timeout": 600, "pages": [
    {"url": "/studio/#tbltest/1", "wait": 2500, "steps": [{"name": "편집 성능 시험 시트 만들기(zeditperf - 탭 A · B · D)", "js": MAKE}]},
    {"url": SHEET, "wait": 2500, "steps": P1},
    {"url": "/studio/#tbltest/1", "wait": 2500, "steps": P3},
]}
out.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
print("ok", out)
