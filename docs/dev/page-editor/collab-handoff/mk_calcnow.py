# 시트 지금 계산 · 계산 옵션(개발 2c3f548) + 조회 함수 대표(3072a7d) → studio/tests/scenarios/calcnow_test.json
#   격자 F9 = 지금 계산(모든 탭 · 휘발성 NOW/RAND/RANDBETWEEN 갱신) · Shift+F9 = 시트 계산(지금 탭만) · Ctrl+Alt+F9 = 전체 다시 계산 · 편집 중 F9 = 고른 조각을 값으로
#   도구줄 Σ 옆 '계산 ▾'(#xCalc · data-prio 1): 지금 계산 · 시트 계산 · 전체 다시 계산 · 계산 옵션 ›(자동 · 수동 ✓)
#   수동: 딸린 수식은 저장 값 그대로(새 수식만 계산) · 상태 줄 #calcNeed(노란 '계산' - 누르면 지금 계산 · Ctrl+Z 로 내용이 돌아가면 꺼짐) · 열 때 다시 계산 안 함
#   저장: 문서 최상위 calc {mode:"manual"}(자동 = 키 없음) · XLSX calcPr calcMode 왕복(내보낸 값은 다시 계산한 값) · 슬라이드 연결(/api/sheet-range)은 화면 값 그대로
#   계산 옵션 변경 · 지금 계산은 실행 취소에 들지 않음 · NexaSheet.recalc() = 바뀐 칸 수(숫자)
# 덱 = zcalcnow(이 시나리오 전용 · 탭 S · T · L). 끝에 덱을 지운다(휴지통). XLSX 가져오기는 그림이 없는 통합 문서라 Excel 을 띄우지 않는다(sheet_import.import_drawings).
# 쪽: P0 덱 만들기 → P1 ①~③ · ④(수동) → P2 새로고침 뒤 ④ · ⑦ · ⑤ · ⑥ · ⑧ → P3 ⑨ 정리
#   python mk_calcnow.py [--out <json>]
import json
import sys
from pathlib import Path

SC = Path(__file__).resolve().parents[4] / "studio" / "tests" / "scenarios"
out = Path(sys.argv[sys.argv.index("--out") + 1]) if "--out" in sys.argv else SC / "calcnow_test.json"

LCELLS = {"A1": 10, "A2": 20, "A3": 30, "A4": 40, "A5": 50, "B1": "가", "B2": "나", "B3": "다", "B4": "라", "B5": "마",
          "C1": "apple", "C2": "banana", "C3": "b*", "G1": 10, "H1": 20, "I1": 30, "J1": 40, "K1": 50, "G2": "ㄱ", "H2": "ㄴ", "I2": "ㄷ", "J2": "ㄹ", "K2": "ㅁ"}
DECK = {"id": "zcalcnow", "title": "지금 계산", "kind": "sheet", "slides": [], "sheets": [
    {"id": "t01", "name": "S", "cells": {"A1": 5, "B1": {"f": "=A1*2"}, "C1": {"f": "=RAND()"}, "C2": {"f": "=NOW()"}, "C3": {"f": "=RANDBETWEEN(5,7)"}}},
    {"id": "t02", "name": "T", "cells": {"A1": {"f": "=RAND()"}, "B1": {"f": "=S!A1*3"}}},
    {"id": "t03", "name": "L", "cells": LCELLS}]}

# 조회 함수 대표(⑧) - 기대값은 sheetcalc.js 를 node 로 돌려 확인한 값(단위 sheetcalc 463 사례가 규칙 전체를 덮는다)
LOOK = [
    ("E1", "=MATCH(25,A1:A5,1)", 2, "2"), ("E2", "=MATCH(25,A1:A5)", 2, "2"),
    ("E3", "=VLOOKUP(35,A1:B5,2,TRUE)", "다", "다"), ("E4", "=VLOOKUP(35,A1:B5,2)", "다", "다"),
    ("E5", '=XLOOKUP("b*",C1:C3,A1:A3)', 30, "30"), ("E6", '=XLOOKUP("b*",C1:C3,A1:A3,"없음",2)', 20, "20"),
    ("E7", "=SUM(INDEX(A1:B5,0,1))", 150, "150"), ("E8", "=LOOKUP(45,A1:A5,B1:B5)", "라", "라"),
    ("E9", "=ADDRESS(2,3)", "$C$2", "$C$2"), ("E10", "=ADDRESS(2,3,4)", "C2", "C2"),
    ("E12", '=MATCH("b?nana",C1:C3,0)', 2, "2"), ("E13", "=ROWS(A:A)", 1048576, "1048576"),
    ("E14", '=XLOOKUP(25,A1:A5,B1:B5,"없음",-1)', "나", "나"), ("E15", "=SUM(A1:INDEX(A1:A5,3))", 60, "60"),
    ("E16", "=HLOOKUP(25,G1:K2,2)", "ㄴ", "ㄴ"),
]

MAKE = r"""const put=async(id,d)=>(await fetch('/api/deck/'+id+'?force=1',{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)})).status;
const a=await put('zcalcnow',%s);
for (const k of ['cn_b1','cn_c1','cn_ta1','cn_imp']) sessionStorage.removeItem(k); localStorage.removeItem('sheetZoom-zcalcnow');
return a===200||'put '+a;""" % json.dumps(DECK, ensure_ascii=False)

# 공용 - 모든 단계(pre · cdpJs · js) 앞에 붙인다
PRE = r"""const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s); const qa=(s)=>[...document.querySelectorAll(s)]; const J=(o)=>JSON.stringify(o);
await until(()=>window.NexaSheet&&NexaSheet.S&&NexaSheet.S.deck&&q('#xCalc')&&document.body.dataset.ready==='1',15000);
const N=NexaSheet, X=N.x, S=N.S, ED=()=>X.ED();
const TI=(id)=>S.deck.sheets.findIndex(s=>s.id===id);
const raw=(id,k)=>{const s=S.deck.sheets[TI(id)]; const c=s&&s.cells[k]; return c===undefined?null:c;};
const V=(id,k)=>{const c=raw(id,k); return c&&typeof c==='object'?(c.v===undefined?null:c.v):c;};
const td=(r,c)=>q('#grid td[data-r="'+r+'"][data-c="'+c+'"]');
const TX=(r,c)=>{const e=td(r,c); return e?e.textContent.trim():null;};
const KD=(t,key,o)=>{const ev=new KeyboardEvent('keydown',{key,bubbles:true,cancelable:true,composed:true,...(o||{})}); (t||document.activeElement||document.body).dispatchEvent(ev); return ev;};
const TOAST=()=>{const t=q('#toast'); return t?t.textContent:null;};
const clrT=()=>{const t=q('#toast'); if(t){ t.textContent=''; t.classList.remove('show'); }};
const RX_ALL=/^지금 계산 - 모든 탭을 다시 계산했습니다\(바뀐 칸 \d+개\)$/, RX_SH=/^시트 계산 - 이 탭을 다시 계산했습니다\(바뀐 칸 \d+개\)$/;
const tab=async(id)=>{ const i=TI(id); if(S.ti!==i){ X.switchTab(i); await until(()=>X.sheet().id===id,5000); await w(300); } return X.sheet().id===id; };
const put=async(r,c,t)=>{ if(S.edit) X.endEdit(true); X.selectCell(r,c); await w(60); X.startEdit('enter',t); await w(80); KD(ED(),'Enter'); await w(350); };
const undo=async(n)=>{ X.focusGrid(); for(let i=0;i<(n||1);i++){ KD(ED(),'z',{code:'KeyZ',ctrlKey:true}); await w(350); } };
const NEED=()=>{const b=q('#calcNeed'); return !!b&&!b.hidden&&b.offsetWidth>0;};
const saved=async()=>{ await until(()=>!S.dirty,10000); await w(300); return !S.dirty; };
const srv=async(id)=>await (await fetch('/api/deck/'+(id||'zcalcnow'),{cache:'no-store'})).json();
const sv=(d,id,k)=>{const s=(d.sheets||[]).find(x=>x.id===id||x.name===id); const c=s&&s.cells&&s.cells[k]; return c&&typeof c==='object'?c.v:(c===undefined?null:c);};
const lastMenu=()=>{const ms=qa('.menu'); return ms[ms.length-1]||null;};
const MENU=()=>{const m=lastMenu(); return m?[...m.querySelectorAll('button[data-i]')].map(b=>b.textContent):null;};
const MCLICK=(t)=>{const m=lastMenu(); const b=m&&[...m.querySelectorAll('button[data-i]')].find(b=>b.textContent.replace(/^✓ /,'').startsWith(t)); if(b) b.click(); return !!b;};
const openCalc=async()=>{ q('#xCalc').click(); await w(250); return MENU(); };
const setMode=async(m)=>{ await openCalc(); MCLICK('계산 옵션'); await w(250); const sub=MENU(); MCLICK(m==='manual'?'수동':'자동'); await w(400); X.focusGrid(); return sub; };
const MS=(type,x,y,o)=>({method:'Input.dispatchMouseEvent',params:{type,x:Math.round(x),y:Math.round(y),...(o||{})}});
const CLK=(e)=>{const b=e.getBoundingClientRect(), x=b.left+b.width/2, y=b.top+b.height/2; window.__hit=(document.elementFromPoint(x,y)||{}).id||''; return J([MS('mouseMoved',x,y),MS('mousePressed',x,y,{button:'left',buttons:1,clickCount:1}),Object.assign(MS('mouseReleased',x,y,{button:'left',buttons:0,clickCount:1}),{wait:500})]);};
const KEYS=(key,code,vk,mod)=>J([{method:'Input.dispatchKeyEvent',params:{type:'rawKeyDown',key,code,windowsVirtualKeyCode:vk,nativeVirtualKeyCode:vk,modifiers:mod}},{method:'Input.dispatchKeyEvent',params:{type:'keyUp',key,code,windowsVirtualKeyCode:vk,nativeVirtualKeyCode:vk,modifiers:mod},wait:500}]);
const lum=(s)=>{const m=s.match(/[\d.]+/g).slice(0,3).map(Number).map(v=>{v/=255; return v<=0.03928?v/12.92:Math.pow((v+0.055)/1.055,2.4);}); return 0.2126*m[0]+0.7152*m[1]+0.0722*m[2];};
const ratio=(a,b)=>{const x=lum(a), y=lum(b); return Math.round((Math.max(x,y)+0.05)/(Math.min(x,y)+0.05)*100)/100;};
"""

# ---------------------------------------------------------------- P1 (자동)
S0 = r"""await tab('t01'); await saved(); const r={mode:N.calcMode(), hasCalc:'calc' in S.deck, need:N.calcNeed(), vis:NEED(), B1:V('t01','B1'), TB1:V('t02','B1'), C1:V('t01','C1'), C3:V('t01','C3'), TA1:V('t02','A1')};
const u0=S.undo.length; r.n=N.recalc('all'); r.nType=typeof r.n; N.calcNow('all',true); await w(300); r.du=S.undo.length-u0; await saved(); r.srv=(await srv()).calc===undefined;
return (r.mode==='auto'&&!r.hasCalc&&!r.need&&!r.vis&&r.B1===10&&r.TB1===15&&typeof r.C1==='number'&&r.C1>=0&&r.C1<1&&[5,6,7].includes(r.C3)&&typeof r.TA1==='number'&&r.nType==='number'&&r.n>=2&&r.du===0&&r.srv)||J(r);"""

S1_PRE = r"""await tab('t01'); if(S.edit) X.endEdit(true); X.selectCell(0,0); X.focusGrid(); await w(100); clrT(); window.__cn={C1:V('t01','C1'), C2:V('t01','C2'), TA1:V('t02','A1'), u:S.undo.length, foc:document.activeElement===ED()}; await w(1100); return true;"""
S1 = r"""const p=window.__cn, r={p, C1:V('t01','C1'), C2:V('t01','C2'), TA1:V('t02','A1'), t:TOAST(), du:S.undo.length-p.u, edit:!!S.edit, C3:V('t01','C3'), B1:V('t01','B1')};
return (p.foc&&RX_ALL.test(r.t)&&r.C1!==p.C1&&r.TA1!==p.TA1&&r.C2>p.C2&&r.du===0&&!r.edit&&[5,6,7].includes(r.C3)&&r.B1===10)||J(r);"""

S1B_PRE = r"""await tab('t01'); X.selectCell(2,0); X.startEdit('edit','=1+2*3'); await w(150); ED().focus(); ED().setSelectionRange(3,6); await w(150); clrT(); window.__cn={sel:ED().value.slice(ED().selectionStart,ED().selectionEnd), C1:V('t01','C1'), A3:J(raw('t01','A3'))}; return true;"""
S1B = r"""const p=window.__cn, r={p, v:ED().value, edit:!!S.edit, t:TOAST(), C1:V('t01','C1')}; KD(ED(),'Escape'); await w(300); r.A3=J(raw('t01','A3')); r.edit2=!!S.edit;
return (p.sel==='2*3'&&r.v==='=1+6'&&r.edit&&!/계산 -/.test(r.t||'')&&r.C1===p.C1&&r.A3===p.A3&&!r.edit2)||J(r);"""

S2_PRE = r"""await tab('t01'); if(S.edit) X.endEdit(true); X.focusGrid(); await w(100); clrT(); window.__cn={C1:V('t01','C1'), TA1:V('t02','A1'), u:S.undo.length}; return true;"""
S2 = r"""const p=window.__cn, r={p, C1:V('t01','C1'), TA1:V('t02','A1'), t:TOAST(), du:S.undo.length-p.u};
return (RX_SH.test(r.t)&&r.C1!==p.C1&&r.TA1===p.TA1&&r.du===0)||J(r);"""
S2B = r"""const p=window.__cn, r={p, C1:V('t01','C1'), TA1:V('t02','A1'), t:TOAST(), du:S.undo.length-p.u};
return (RX_ALL.test(r.t)&&r.C1!==p.C1&&r.TA1!==p.TA1&&r.du===0)||J(r);"""

TB = r"""const T=()=>q('#tools'), POP=()=>q('#tools .nx-morepop'), MORE=()=>q('#tools .nx-more'); const inPop=(e)=>!!POP()&&!!e&&POP().contains(e);
const PRIO=(n)=>n&&n.dataset&&n.dataset.prio!=null?+n.dataset.prio:null; const NM=(n)=>n.id?('#'+n.id):(n.title||n.className||n.tagName).slice(0,10);
const popEls=()=>POP()?[...POP().children].filter(n=>n.nodeType===1&&!n.hidden&&getComputedStyle(n).display!=='none'&&!n.classList.contains('vsep')&&!n.classList.contains('sep')):[];
const setW=async(px)=>{ T().style.maxWidth=px?px+'px':''; await w(180); };
"""
S3A = TB + r"""await w(500); const c=q('#xCalc'), pv=c.previousElementSibling, nx=c.nextElementSibling, xi=[...T().children].findIndex(n=>n.id==='xPaint');
const seq=[...T().children].slice(xi).filter(n=>n.nodeType===1&&!n.classList.contains('vsep')&&!n.hidden&&n!==MORE()&&n!==POP()).map(n=>[NM(n),PRIO(n)]);
const r={more:!!MORE()&&!MORE().hidden, inPop:inPop(c), pv:pv&&pv.textContent, pvT:pv&&pv.title, nx:nx&&nx.id, prio:c.dataset.prio, tx:c.textContent, ti:c.title, cls:c.className, w:Math.round(c.getBoundingClientRect().width), seq};
return (!r.more&&!r.inPop&&r.pv==='Σ'&&/^자동 합계/.test(r.pvT)&&r.nx==='xSort'&&r.prio==='1'&&r.tx==='계산 ▾'&&r.ti==='계산 - 지금 계산 (F9) · 시트 계산 (Shift+F9) · 계산 옵션(자동 · 수동)'&&r.cls==='ib'&&r.w>0
 &&J(seq.map(x=>x[1]))===J([5,4,1,3,2,1])&&seq[0][0]==='#xPaint'&&seq[2][0]==='#xCalc'&&seq[3][0]==='#xSort'&&seq[4][0]==='#xData')||J(r);"""
S3B = TB + r"""const c=()=>q('#xCalc'); const full=T().clientWidth; let lo=200, hi=full; await setW(hi); const hiOk=!inPop(c()); await setW(lo); const loOk=inPop(c());
if(!hiOk||!loOk){ await setW(0); return J({full,hiOk,loOk}); }
while(hi-lo>4){ const m=Math.round((lo+hi)/2); await setW(m); if(inPop(c())) lo=m; else hi=m; }
await setW(hi); const atHi={pop:popEls().map(n=>[NM(n),PRIO(n)]), vis:!inPop(c())&&c().getBoundingClientRect().width>0};
await setW(lo); const pop=popEls().map(n=>[NM(n),PRIO(n)]); const visP=[...T().children].filter(n=>n.nodeType===1&&n!==MORE()&&n!==POP()&&PRIO(n)!=null&&getComputedStyle(n).display!=='none'&&n.getBoundingClientRect().width>0).map(PRIO);
const maxPop=Math.max(...pop.map(x=>x[1]==null?99:x[1])), minVis=Math.min(...visP);
MORE().click(); await w(300); const popShown=!!POP()&&!POP().hidden; c().click(); await w(350); const menu=MENU(); KD(document.activeElement||document.body,'Escape'); await w(250); const closed=!lastMenu();
await setW(0); await w(200); const back=!inPop(c())&&!!MORE()&&MORE().hidden;
const r={full,lo,hi,atHi,pop,maxPop,minVis,popShown,menu,closed,back};
return (pop.some(x=>x[0]==='#xCalc')&&maxPop<=2&&minVis>=1&&atHi.vis&&atHi.pop.every(x=>x[1]<=2)&&popShown&&menu&&menu.length===4&&menu[0]==='지금 계산F9'&&closed&&back)||J(r);"""

S3C = r"""await tab('t01'); clrT(); const u0=S.undo.length, m=await openCalc(); const hr=lastMenu()?lastMenu().querySelectorAll('hr').length:-1, ks=lastMenu()?[...lastMenu().querySelectorAll('button[data-i] .k')].map(k=>k.textContent):null;
MCLICK('계산 옵션'); await w(300); const sub=MENU(); KD(document.activeElement||document.body,'Escape'); await w(250); const closed=!lastMenu();
const C1=V('t01','C1'); await openCalc(); MCLICK('지금 계산'); await w(500); const t=TOAST(), C1b=V('t01','C1'), menuGone=!lastMenu();
const r={m,hr,ks,sub,closed,t,changed:C1b!==C1,menuGone,du:S.undo.length-u0, mode:N.calcMode()};
return (J(m)===J(['지금 계산F9','시트 계산Shift+F9','전체 다시 계산Ctrl+Alt+F9','계산 옵션›'])&&hr===1&&J(ks)===J(['F9','Shift+F9','Ctrl+Alt+F9','›'])&&J(sub)===J(['‹ 계산 옵션','✓ 자동','수동'])&&closed
 &&RX_ALL.test(t)&&r.changed&&menuGone&&r.du===0&&r.mode==='auto')||J(r);"""

S4A = r"""await tab('t01'); await saved(); clrT(); const u0=S.undo.length, B1=V('t01','B1'), C1=V('t01','C1'); const sub=await setMode('manual'); const t=TOAST();
await openCalc(); MCLICK('계산 옵션'); await w(300); const sub2=MENU(); KD(document.activeElement||document.body,'Escape'); await w(250);
const r={sub,sub2,t,mode:N.calcMode(),calc:J(S.deck.calc),need:NEED(),du:S.undo.length-u0,B1:V('t01','B1'),C1same:V('t01','C1')===C1};
await saved(); r.srv=J((await srv()).calc);
return (J(sub)===J(['‹ 계산 옵션','✓ 자동','수동'])&&J(sub2)===J(['‹ 계산 옵션','자동','✓ 수동'])&&t==='계산 옵션: 수동 - 고쳐도 딸린 수식은 다시 계산하지 않습니다(F9 지금 계산 · Shift+F9 시트 계산)'
 &&r.mode==='manual'&&r.calc===J({mode:'manual'})&&!r.need&&r.du===0&&r.B1===B1&&r.C1same&&r.srv===J({mode:'manual'}))||J(r);"""

S4B = r"""await tab('t01'); const C1=V('t01','C1'), TA1=V('t02','A1'); await put(0,0,'7'); const b=q('#calcNeed'), cs=getComputedStyle(b), tr=q('#tabsRow');
const r={A1:V('t01','A1'), B1:V('t01','B1'), B1tx:TX(0,1), TB1:V('t02','B1'), C1same:V('t01','C1')===C1, TA1same:V('t02','A1')===TA1, need:NEED(), api:N.calcNeed(), tx:b.textContent, ti:b.title,
 par:b.parentNode===tr, prev:b.previousElementSibling&&b.previousElementSibling.id, next:b.nextElementSibling&&b.nextElementSibling.id, tag:b.tagName};
const br=b.getBoundingClientRect(), trr=tr.getBoundingClientRect(); r.inRow=br.top>=trr.top-0.5&&br.bottom<=trr.bottom+0.5&&br.width>20;
return (r.A1===7&&r.B1===10&&r.B1tx==='10'&&r.TB1===15&&r.C1same&&r.TA1same&&r.need&&r.api&&r.tx==='계산'&&r.ti==='계산 옵션이 수동입니다 - 고친 뒤 다시 계산하지 않은 수식이 있습니다. 누르면 지금 계산 (F9)'
 &&r.par&&r.prev==='sumBar'&&r.next==='zoomBar'&&r.tag==='BUTTON'&&r.inRow)||J(r);"""

S4C = r"""const b=q('#calcNeed'), cs=getComputedStyle(b), sb=getComputedStyle(q('#sumBar'));
const r={bg:cs.backgroundColor, fg:cs.color, bd:cs.borderTopColor, fw:cs.fontWeight, rad:cs.borderTopLeftRadius, fs:cs.fontSize, cur:cs.cursor, sumFg:sb.color, dark:matchMedia('(prefers-color-scheme: dark)').matches};
r.cr=ratio(r.fg,r.bg); r.crBd=ratio(r.bd,getComputedStyle(q('#tabsRow')).backgroundColor==='rgba(0, 0, 0, 0)'?'rgb(255, 255, 255)':getComputedStyle(q('#tabsRow')).backgroundColor);
window.__cnCol=window.__cnCol||{}; window.__cnCol[r.dark?'dark':'light']={bg:r.bg,fg:r.fg,bd:r.bd};
return (r.bg==='rgb(255, 244, 214)'&&r.fg==='rgb(122, 86, 0)'&&r.bd==='rgb(224, 161, 0)'&&r.fw==='700'&&r.rad==='10px'&&r.fs==='12px'&&r.cur==='pointer'&&r.cr>=4.5&&r.fg!==r.sumFg)||J(r);"""
S4C_D = r"""const r={dark:matchMedia('(prefers-color-scheme: dark)').matches, col:window.__cnCol}; const b=q('#calcNeed'), cs=getComputedStyle(b); r.now={bg:cs.backgroundColor, fg:cs.color, bd:cs.borderTopColor}; r.cr=ratio(r.now.fg,r.now.bg);
return (r.dark&&r.col&&r.col.light&&J(r.now)===J(r.col.light)&&r.cr>=4.5&&NEED())||J(r);"""

S4D = r"""await tab('t01'); clrT(); await put(0,3,'=A1*10'); const r={D1:V('t01','D1'), D1tx:TX(0,3), B1:V('t01','B1'), need:NEED(), f:J(raw('t01','D1'))};
return (r.D1===70&&r.D1tx==='70'&&r.B1===10&&r.need)||J(r);"""

S4E_PRE = r"""await tab('t01'); if(S.edit) X.endEdit(true); X.focusGrid(); await w(100); clrT(); window.__cn={TA1:V('t02','A1'), C1:V('t01','C1'), u:S.undo.length}; return true;"""
S4E = r"""const p=window.__cn, r={p, B1:V('t01','B1'), B1tx:TX(0,1), TB1:V('t02','B1'), TA1:V('t02','A1'), C1:V('t01','C1'), t:TOAST(), need:NEED(), du:S.undo.length-p.u};
return (RX_SH.test(r.t)&&r.B1===14&&r.B1tx==='14'&&r.TB1===15&&r.TA1===p.TA1&&r.C1!==p.C1&&r.need&&r.du===0)||J(r);"""

S4F_PRE = r"""await tab('t01'); clrT(); window.__cn={TA1:V('t02','A1'), u:S.undo.length}; return true;"""
S4F_CDP = r"""return CLK(q('#calcNeed'));"""
S4F = r"""const p=window.__cn, r={p, hit:window.__hit, TB1:V('t02','B1'), TA1:V('t02','A1'), B1:V('t01','B1'), t:TOAST(), need:NEED(), api:N.calcNeed(), du:S.undo.length-p.u, foc:document.activeElement===ED(), hid:q('#calcNeed').hidden};
return (r.hit==='calcNeed'&&RX_ALL.test(r.t)&&r.TB1===21&&r.TA1!==p.TA1&&r.B1===14&&!r.need&&!r.api&&r.hid&&r.du===0&&r.foc)||J(r);"""

S4G = r"""await tab('t01'); const u0=S.undo.length; await put(0,0,'8'); const a={A1:V('t01','A1'), B1:V('t01','B1'), need:NEED(), du:S.undo.length-u0};
await undo(1); const b={A1:V('t01','A1'), B1:V('t01','B1'), need:NEED(), api:N.calcNeed(), mode:N.calcMode(), calc:J(S.deck.calc), du:S.undo.length-u0};
await saved(); const d=await srv(); const c={calc:J(d.calc), B1:sv(d,'t01','B1'), A1:sv(d,'t01','A1'), TB1:sv(d,'t02','B1')};
sessionStorage.setItem('cn_b1', String(V('t01','B1'))); sessionStorage.setItem('cn_c1', String(V('t01','C1'))); sessionStorage.setItem('cn_ta1', String(V('t02','A1')));
return (a.A1===8&&a.B1===14&&a.need&&a.du===1&&b.A1===7&&b.B1===14&&!b.need&&!b.api&&b.mode==='manual'&&b.calc===J({mode:'manual'})&&b.du===0&&c.calc===J({mode:'manual'})&&c.B1===14&&c.A1===7&&c.TB1===21)||J({a,b,c});"""

# ---------------------------------------------------------------- P2 (새로고침 뒤 - 수동 유지)
S5A = r"""await tab('t01'); await w(300); const r={mode:N.calcMode(), calc:J(S.deck.calc), B1:V('t01','B1'), B1tx:TX(0,1), C1:String(V('t01','C1')), TA1:String(V('t02','A1')), need:NEED(), dirty:S.dirty,
 sB1:sessionStorage.getItem('cn_b1'), sC1:sessionStorage.getItem('cn_c1'), sTA1:sessionStorage.getItem('cn_ta1'), sel:J(S.deck.calc)};
return (r.mode==='manual'&&r.calc===J({mode:'manual'})&&r.B1===14&&r.B1tx==='14'&&r.C1===r.sC1&&r.TA1===r.sTA1&&r.sB1==='14'&&!r.need)||J(r);"""

S7A = r"""await tab('t01'); await put(0,0,'9'); const a={A1:V('t01','A1'), B1:V('t01','B1'), need:NEED()}; await saved();
const res=await (await fetch('/api/sheet-range?deck=zcalcnow&tab=S&range=A1:B1&header=0',{cache:'no-store'})).json(); const d=await srv();
const r={a, rows:J(res.rows), ok:res.ok, srvB1:sv(d,'t01','B1'), srvA1:sv(d,'t01','A1')};
return (a.A1===9&&a.B1===14&&a.need&&res.ok&&r.rows===J([['9','14']])&&r.srvB1===14&&r.srvA1===9)||J(r);"""

S7B = r"""const unzip1=async(buf,name)=>{ const dv=new DataView(buf), u8=new Uint8Array(buf), td=new TextDecoder(); let e=buf.byteLength-22; while(e>=0&&dv.getUint32(e,true)!==0x06054b50) e--; if(e<0) return null;
 let p=dv.getUint32(e+16,true); const n=dv.getUint16(e+10,true);
 for(let i=0;i<n;i++){ const m=dv.getUint16(p+10,true), cs=dv.getUint32(p+20,true), fl=dv.getUint16(p+28,true), xl=dv.getUint16(p+30,true), cl=dv.getUint16(p+32,true), lo=dv.getUint32(p+42,true); const nm=td.decode(u8.subarray(p+46,p+46+fl));
  if(nm===name){ const s0=lo+30+dv.getUint16(lo+26,true)+dv.getUint16(lo+28,true), data=u8.subarray(s0,s0+cs); if(m===0) return td.decode(data); return await new Response(new Blob([data]).stream().pipeThrough(new DecompressionStream('deflate-raw'))).text(); }
  p+=46+fl+xl+cl; } return null; };
const b64=(buf)=>{ const u=new Uint8Array(buf); let s=''; for(let i=0;i<u.length;i+=0x8000) s+=String.fromCharCode.apply(null,u.subarray(i,i+0x8000)); return btoa(s); };
await saved(); const ex=await (await fetch('/api/export/zcalcnow',{method:'POST',headers:{'Content-Type':'application/json'},body:'{}'})).json(); if(!ex.ok||!ex.url) return J({ex});
const buf=await (await fetch(ex.url,{cache:'no-store'})).arrayBuffer(); const wb=await unzip1(buf,'xl/workbook.xml')||''; const cp=(wb.match(/<calcPr[^>]*\/>/)||[''])[0];
const im=await (await fetch('/api/decks',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({action:'import',name:'zcalcnow.xlsx',title:'계산 왕복',data:b64(buf)})})).json();
const id=im&&im.id; if(id) sessionStorage.setItem('cn_imp',id); const d=id?await srv(id):{}; const S0=(d.sheets||[])[0]||{};
const r={url:ex.url, name:ex.name, cp, imOk:im&&im.ok, id, warn:im&&im.warnings, calc:J(d.calc), kind:d.kind, tab:S0.name, B1:sv(d,S0.id,'B1'), B1f:(S0.cells&&S0.cells.B1&&S0.cells.B1.f)||null, A1:sv(d,S0.id,'A1'), names:(d.sheets||[]).map(s=>s.name)};
if(id){ const del=await (await fetch('/api/decks',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({action:'delete',id})})).json(); r.del=!!del.ok; if(r.del) sessionStorage.removeItem('cn_imp'); }
r.screenB1=V('t01','B1'); r.need=NEED();
return (/\.xlsx(\?|$)/.test(r.url)&&/calcMode="manual"/.test(cp)&&r.imOk&&r.calc===J({mode:'manual'})&&r.kind==='sheet'&&r.tab==='S'&&r.B1===18&&r.B1f==='=A1*2'&&r.A1===9&&J(r.names)===J(['S','T','L'])&&r.del&&r.screenB1===14&&r.need)||J(r);"""

S5B = r"""await tab('t01'); clrT(); const u0=S.undo.length; const sub=await setMode('auto'); const t=TOAST();
const r={sub, t, mode:N.calcMode(), has:'calc' in S.deck, B1:V('t01','B1'), B1tx:TX(0,1), TB1:V('t02','B1'), need:NEED(), du:S.undo.length-u0};
await undo(1); r.u={A1:V('t01','A1'), B1:V('t01','B1'), TB1:V('t02','B1'), mode:N.calcMode(), has:'calc' in S.deck, need:NEED()};
await saved(); const d=await srv(); r.srv={has:'calc' in d, B1:sv(d,'t01','B1'), A1:sv(d,'t01','A1')};
return (J(sub)===J(['‹ 계산 옵션','자동','✓ 수동'])&&t==='계산 옵션: 자동 - 고칠 때마다 다시 계산합니다'&&r.mode==='auto'&&!r.has&&r.B1===18&&r.B1tx==='18'&&r.TB1===27&&!r.need&&r.du===0
 &&r.u.A1===7&&r.u.B1===14&&r.u.TB1===21&&r.u.mode==='auto'&&!r.u.has&&!r.u.need&&!r.srv.has&&r.srv.B1===14&&r.srv.A1===7)||J(r);"""

S5C = r"""await tab('t01'); const C1=V('t01','C1'); await put(0,0,'6'); const r={B1:V('t01','B1'), TB1:V('t02','B1'), C1chg:V('t01','C1')!==C1, need:NEED()}; await undo(1); r.A1=V('t01','A1'); r.B1b=V('t01','B1');
return (r.B1===12&&r.TB1===18&&r.C1chg&&!r.need&&r.A1===7&&r.B1b===14)||J(r);"""

S6_PRE = r"""await tab('t01'); if(S.edit) X.endEdit(true); X.focusGrid(); await w(150); return true;"""
S6 = r"""const h=q('#help'), open=!!h&&h.classList.contains('show'); const rows=h?[...h.querySelectorAll('tr')].map(tr=>[tr.cells[0].textContent.trim(), tr.cells[1]]):[];
const i=rows.findIndex(x=>x[0]==='계산'), row=i>=0?rows[i][1]:null, names=rows.map(x=>x[0]); const kb=row?[...row.querySelectorAll('kbd')].map(k=>k.textContent):[];
const r={open, i, names, kb, tx:row?row.textContent:null, prev:names[i-1], next:names[i+1]};
KD(document.activeElement||document.body,'Escape'); await w(250); r.closed=!h.classList.contains('show'); X.focusGrid();
return (open&&i>0&&J(kb)===J(['F9','Shift','F9','Ctrl','Alt','F9','F9'])&&r.tx==='F9 지금 계산 · Shift+F9 시트 계산 · Ctrl+Alt+F9 전체 다시 계산 · 수식 편집 중 F9 고른 조각을 값으로'&&r.prev==='수식 편집'&&r.next==='확대'&&r.closed)||J(r);"""

S8 = r"""const LOOK=%s;
await tab('t03'); const u0=S.undo.length; X.mutate(()=>{ for(const [k,f] of LOOK) N.setInput(X.sheet(),k,f); }); await w(500);
const rc=(k)=>{const m=k.match(/^([A-Z]+)(\d+)$/); return [+m[2]-1, m[1].charCodeAt(0)-65];};
const bad=[]; for(const [k,f,v,tx] of LOOK){ const got=V('t03',k), [r,c]=rc(k), t=TX(r,c); if(got!==v||t!==tx) bad.push({k,f,got,t,v,tx}); }
X.mutate(()=>N.setInput(X.sheet(),'E11','=RANDBETWEEN(5,7)')); await w(300); const rb=[]; for(let i=0;i<12;i++){ N.calcNow('all',true); await w(60); rb.push(V('t03','E11')); }
const rbOk=rb.every(x=>Number.isInteger(x)&&x>=5&&x<=7), du=S.undo.length-u0; await undo(2); const left=LOOK.map(x=>x[0]).concat(['E11']).filter(k=>raw('t03',k)!==null);
await tab('t01');
return (!bad.length&&rbOk&&new Set(rb).size>=2&&du===2&&!left.length)||J({bad,rb,du,left});""" % json.dumps([list(x) for x in LOOK], ensure_ascii=False)

S9 = r"""const del=async(id)=>(await (await fetch('/api/decks',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({action:'delete',id})})).json()).ok;
const imp=sessionStorage.getItem('cn_imp'); const a=imp?await del(imp):true; const b=await del('zcalcnow');
for (const k of ['cn_b1','cn_c1','cn_ta1','cn_imp']) sessionStorage.removeItem(k); localStorage.removeItem('sheetZoom-zcalcnow');
const lst=await (await fetch('/api/decks',{cache:'no-store'})).text(); const left=lst.includes('"zcalcnow"')?'listed':'gone';
return (a&&b&&left==='gone')||J({a,b,left,imp});"""


def step(name, js, pre=None, cdp_js=None, cdp=None, dump=False):
    s = {"name": name}
    if pre:
        s["pre"] = PRE + pre
    if cdp_js:
        s["cdpJs"] = PRE + cdp_js
    if cdp:
        s["cdp"] = cdp
    s["js"] = PRE + js
    if dump:
        s["dump"] = True
    return s


BARE = PRE.split("\n")[0] + "\n"  # w · q · qa · J 만(시트 준비를 기다리지 않는 단계)


def bare(name, js, cdp=None, dump=False):
    s = {"name": name}
    if cdp:
        s["cdp"] = cdp
    s["js"] = BARE + js
    if dump:
        s["dump"] = True
    return s


def keys(key, code, vk, mod):
    return [{"method": "Input.dispatchKeyEvent", "params": {"type": "rawKeyDown", "key": key, "code": code, "windowsVirtualKeyCode": vk, "nativeVirtualKeyCode": vk, "modifiers": mod}},
            {"method": "Input.dispatchKeyEvent", "params": {"type": "keyUp", "key": key, "code": code, "windowsVirtualKeyCode": vk, "nativeVirtualKeyCode": vk, "modifiers": mod}, "wait": 500}]


F9 = lambda mod: keys("F9", "F9", 120, mod)  # noqa: E731 - modifiers: Alt 1 · Ctrl 2 · Shift 8
SIZE = lambda wd: [{"method": "Emulation.setDeviceMetricsOverride", "params": {"width": wd, "height": 820, "deviceScaleFactor": 1, "mobile": False}, "wait": 900}]  # noqa: E731
CLEAR = [{"method": "Emulation.clearDeviceMetricsOverride", "params": {}, "wait": 900}]
DARK = [{"method": "Emulation.setEmulatedMedia", "params": {"media": "", "features": [{"name": "prefers-color-scheme", "value": "dark"}]}, "wait": 400}]
LIGHT = [{"method": "Emulation.setEmulatedMedia", "params": {"media": "", "features": []}, "wait": 300}]

SHEET = "/studio/sheet.html?deck=zcalcnow"
P1 = [
    step("(준비) 열면 자동 계산 - calcMode auto · 문서에 calc 키 없음 · #calcNeed 숨김 · B1(=A1*2) 10 · T!B1(=S!A1*3) 15 · RAND 0~1 · RANDBETWEEN 5~7 · NexaSheet.recalc('all') = 바뀐 칸 수(숫자 ≥ 2 - RAND 두 칸) · 지금 계산은 실행 취소에 안 들어감 · 서버 사본 calc 없음", S0),
    step("① 격자에서 실제 키 F9(CDP) → 알림 '지금 계산 - 모든 탭을 다시 계산했습니다(바뀐 칸 N개)' · S!C1 RAND · T!A1 RAND(다른 탭) 바뀜 · NOW 늘어남(1.1초 뒤) · 실행 취소 기록 그대로 · 편집 시작 안 함", S1, pre=S1_PRE, cdp=F9(0)),
    step("① 편집 중 실제 키 F9 - A3 에 '=1+2*3' 편집 · '2*3' 고르고 F9 → 편집 칸 '=1+6'(고른 조각을 값으로 - 기존 동작) · 편집 이어짐 · 지금 계산 알림 없음 · RAND 그대로 · Esc 로 A3 그대로", S1B, pre=S1B_PRE, cdp=F9(0)),
    step("② 실제 키 Shift+F9 → 알림 '시트 계산 - 이 탭을 다시 계산했습니다(…)' · S!C1 바뀜 · 다른 탭 T!A1(RAND)은 그대로 · 실행 취소 기록 그대로", S2, pre=S2_PRE, cdp=F9(8)),
    step("② 실제 키 Ctrl+Alt+F9 → 알림 '지금 계산 - …' · S!C1 · T!A1 둘 다 바뀜", S2B, pre=S2_PRE, cdp=F9(3)),
    step("③ 넓은 창(2600) - #xCalc '계산 ▾'(.ib) 가 Σ(자동 합계) 바로 뒤 · #xSort 앞 · data-prio 1 · title · ⋯ 없음 · 서식 복사부터 prio 5 · 4 · 1 · 3 · 2 · 1", S3A, cdp=SIZE(2600)),
    step("③ #tools 폭을 줄여 가며(max-width 이분 탐색) #xCalc 가 ⋯ 로 처음 들어가는 폭 - 그때 ⋯ 안은 prio 1 단추뿐(찾기 · 계산 · 셀 스타일 중) · 보이는 것의 최소 prio ≥ ⋯ 안 최대 · 4px 넓으면 #xCalc 가 줄에 보임 · ⋯ 열고 #xCalc 누르면 메뉴(지금 계산 F9 …) · Esc 로 닫힘 · 폭 되돌리면 ⋯ 없음", S3B),
    bare("  (정리) 창 크기 원래대로", "await w(300); return 'ok';", cdp=CLEAR, dump=True),
    step("③ '계산 ▾' 메뉴 - 지금 계산 F9 · 시트 계산 Shift+F9 · 전체 다시 계산 Ctrl+Alt+F9 · (구분선) · 계산 옵션 › / 계산 옵션 › = '‹ 계산 옵션' · '✓ 자동' · '수동' · Esc 닫힘 / 메뉴 '지금 계산' 누름 → 알림 · RAND 바뀜 · 실행 취소 기록 그대로", S3C),
    step("④ 계산 옵션 › 수동 → 알림 '계산 옵션: 수동 - …' · calcMode manual · 문서 calc {mode:'manual'} · 다시 열면 '✓ 수동' · #calcNeed 아직 숨김 · 값 그대로 · 실행 취소 기록 그대로 · 저장된 서버 사본 calc {mode:'manual'}", S4A),
    step("④ 수동 - A1 5 → 7(편집) → B1(=A1*2) 저장 값 10 그대로(화면 '10') · T!B1 15 그대로 · RAND 그대로 · 상태 줄 #calcNeed '계산'(button · title) 보임 · #sumBar 뒤 · #zoomBar 앞 · #tabsRow 안 · NexaSheet.calcNeed() true", S4B),
    step("⑥ #calcNeed 색 - 코드 값(배경 #FFF4D6 · 글자 #7A5600 · 테두리 #E0A100 · 굵게 700 · 둥근 10px · 12px · 손가락) · 글자/배경 대비 ≥ 4.5 · 합계 줄 글자색과 다름", S4C),
    step("⑥ 어두운 색 체계(prefers-color-scheme: dark 흉내 · CDP) - 편집기에 어두운 테마가 없어 #calcNeed 는 밝을 때와 같은 색(코드에 dark 규칙 없음) · 대비 ≥ 4.5 유지 · 보임", S4C_D, cdp=DARK),
    bare("  (정리) 색 체계 흉내 끄기", "await w(200); return !matchMedia('(prefers-color-scheme: dark)').matches||'still dark';", cdp=LIGHT),
    step("④ 수동 - 새 수식 D1 '=A1*10' 은 그 자리에서 계산(70 · 화면 '70') · B1 은 여전히 10 · #calcNeed 그대로 보임", S4D),
    step("④ 수동 - 실제 키 Shift+F9 → '시트 계산' 알림 · B1 14 · 다른 탭 T!B1 15 · T!A1 RAND 그대로 · 이 탭 RAND 바뀜 · 다른 탭에 수식이 있어 #calcNeed 남음 · 기록 그대로", S4E, pre=S4E_PRE, cdp=F9(8)),
    step("④ 수동 - #calcNeed 실제 마우스 누름(CDP) → '지금 계산' 알림 · T!B1 21 · T!A1 바뀜 · #calcNeed 숨김 · calcNeed() false · 초점 격자 · 기록 그대로", S4F, pre=S4F_PRE, cdp_js=S4F_CDP),
    step("④ 수동 - A1 7 → 8 → #calcNeed 보임 · B1 14 그대로 / Ctrl+Z → A1 7 · #calcNeed 꺼짐 · 계산 옵션은 수동 그대로(실행 취소가 calc 를 되돌리지 않음) · 저장된 서버 사본 calc manual · A1 7 · B1 14 · T!B1 21", S4G),
]
P2 = [
    step("④ 새로고침 뒤(수동 문서) - 열 때 다시 계산 안 함: S!C1 · T!A1(RAND) 값이 새로고침 전과 같음 · B1 14 · calcMode manual · calc {mode:'manual'} · #calcNeed 숨김", S5A),
    step("⑦ 수동에서 A1 → 9(B1 은 저장 값 14 · #calcNeed) 저장 뒤 슬라이드 연결 GET /api/sheet-range?tab=S&range=A1:B1 → [['9','14']](화면 값 그대로 - 다시 계산 안 함)", S7A),
    step("⑦ XLSX 왕복(서버 API · Office 없음) - POST /api/export/zcalcnow → .xlsx 의 xl/workbook.xml calcPr calcMode=\"manual\" · POST /api/decks import → 새 문서 calc {mode:'manual'} · 탭 S T L · B1 = 18(내보내기는 늘 다시 계산한 값) · 수식 =A1*2 · 가져온 문서는 바로 지움 · 화면 B1 은 14 그대로", S7B),
    step("⑤ 계산 옵션 › 자동(하위 메뉴 '✓ 수동' 이었음) → 알림 '계산 옵션: 자동 - …' · 곧바로 계산(B1 18 · 화면 '18' · T!B1 27) · #calcNeed 숨김 · 문서에 calc 키 없음 · 옵션 변경은 기록 안 늘림 / Ctrl+Z → A1 9 → 7 만 되돌림(B1 14 · T!B1 21) · 계산 옵션 자동 그대로(calc 키 없음) · 서버 사본 calc 없음", S5B),
    step("⑤ 자동 - A1 → 6 이면 바로 B1 12 · T!B1 18 · RAND 도 바뀜 · #calcNeed 없음 · Ctrl+Z 로 7 · 14", S5C),
    step("⑥ 실제 키 F1 → 단축키 창(#help)에 '계산' 줄 - F9 지금 계산 · Shift+F9 시트 계산 · Ctrl+Alt+F9 전체 다시 계산 · 수식 편집 중 F9 고른 조각을 값으로 · '수식 편집'(0.26.45 F4 안내) 다음 · '확대' 앞 · Esc 로 닫힘", S6, pre=S6_PRE, cdp=keys("F1", "F1", 112, 0)),
    step("⑧ 조회 함수 대표(탭 L - 칸에 넣어 값 · 화면 글) - MATCH 근사 1/생략 = 2 · VLOOKUP 근사 TRUE/생략 = 다 · XLOOKUP 기본은 와일드카드 꺼짐('b*' 글자 그대로 → 30) · 방식 2 = 와일드카드(20) · SUM(INDEX(,0,1)) = 150 · LOOKUP = 라 · ADDRESS $C$2 / C2 · MATCH 0 와일드카드 b?nana = 2 · ROWS(A:A) 1048576 · XLOOKUP -1 = 나 · A1:INDEX() 참조 꼴 60 · HLOOKUP 근사 ㄴ · RANDBETWEEN(5,7) 지금 계산 12번 모두 5~7 정수(두 값 이상) · 실행 취소 2번으로 지움", S8),
]
P3 = [bare("⑨ 정리 - zcalcnow(와 남았으면 가져온 문서) 지우기(POST /api/decks delete → 휴지통) · 덱 목록에 zcalcnow 없음(404 조회는 콘솔 오류로 잡혀 쓰지 않음)", S9)]  # 편집기 밖(시작 쪽)에서 - 시트 준비 기다림 없이

doc = {"base": "http://127.0.0.1:5667", "timeout": 600, "pages": [
    {"url": "/studio/#tbltest/1", "wait": 2500, "steps": [{"name": "지금 계산 시험 시트 만들기(zcalcnow - 탭 S · T · L)", "js": MAKE}]},
    {"url": SHEET, "wait": 2500, "steps": P1},
    {"url": SHEET, "wait": 2500, "steps": P2},
    {"url": "/studio/#tbltest/1", "wait": 2500, "steps": P3},
]}
out.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
print("ok", out)
