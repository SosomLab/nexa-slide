# 시트 함수 1순위(106 → 141개 · 5b37a5a) + INDEX·XLOOKUP 배열 넘침 · 시각 글 읽기(aca623a) → studio/tests/scenarios/fnp1_test.json
#   새 함수: TRUNC CEILING FLOOR CEILING.MATH FLOOR.MATH MROUND SQRT POWER LARGE SMALL RANK.EQ RANK MAXIFS MINIFS STDEV.S STDEV REPT PROPER REPLACE EXACT
#            TEXTBEFORE TEXTAFTER TIME HOUR MINUTE SECOND DAYS WEEKNUM ISERR ISLOGICAL NA N XOR DATEVALUE TIMEVALUE
#   INDEX·XLOOKUP 결과가 배열이면 넘친다(=INDEX(A1:C3,0,2) → 3칸 · 자리가 막히면 #SPILL!) · 글 → 수 변환이 "6:45 PM" 같은 시각 글을 읽는다
#   자동 완성(#acBox · sheetx.js acUpdate - 이름 앞부분으로 .it[data-ac] 최대 8개 · 괄호 안이면 .sig 인수 안내) 에 FN_HELP 새 항목
#   3503a21 뒤 꼴: 항목 글 = 'F(인수) 설명'(FN_HELP 그대로) · .sig = 서명만(studio/sheetfnargs.js sigText - 지금 인수만 <b>) · 그 아래 .ad = 지금 인수 '이름 - 설명'
#   (인수가 없으면 FN_HELP 설명). 서명 기대 문구는 node 로 sheetfnargs.js 를 불러 확인(2026-12-21) · 화면 안에서도 NexaFnArgs 와 대조한다.
#   Esc 는 목록만 닫고 그 글 · 커서 자리에서는 다시 열지 않는다(AC.shut) - 다시 열려면 글이 바뀌어야 한다.
# 덱 = zfnp1(이 시나리오 전용 · 탭 F - A1:C3 = 1~9). 끝에 덱을 지운다(휴지통). XLSX 가져오기는 그림이 없는 통합 문서라 Excel 을 띄우지 않는다.
# 기대값은 studio/sheetcalc.js 를 node 로 돌려 확인한 값(수식 칸 결과에는 fmt 가 붙지 않아 화면 글 = generalNum).
# 쪽: P0 덱 만들기 → P1 ⓐ~ⓔ · ⓕ → P2 ⓖ 정리
#   python mk_fnp1.py [--out <json>]
import json
import sys
from pathlib import Path

SC = Path(__file__).resolve().parents[4] / "studio" / "tests" / "scenarios"
out = Path(sys.argv[sys.argv.index("--out") + 1]) if "--out" in sys.argv else SC / "fnp1_test.json"

BASE = {"A1": 1, "B1": 2, "C1": 3, "A2": 4, "B2": 5, "C2": 6, "A3": 7, "B3": 8, "C3": 9}
DECK = {"id": "zfnp1", "title": "함수 1순위", "kind": "sheet", "slides": [], "sheets": [{"id": "t01", "name": "F", "cells": BASE}]}
SS = ["fn_imp"]

# ⓐ 새 함수 대표 - (칸, 수식, 값, 화면 글). G9 는 ⓔ(수동 계산)에서 C3 를 바꿔 볼 칸
NEWF = [
    ("G1", "=TRUNC(-3.789,1)", -3.7, "-3.7"),
    ("G2", "=MROUND(10,3)", 9, "9"),
    ("G3", "=LARGE(A1:C3,2)", 8, "8"),
    ("G4", '=MAXIFS(C1:C3,A1:A3,">1")', 9, "9"),
    ("G5", '=TEXTBEFORE("apple-banana-cherry","-",2)', "apple-banana", "apple-banana"),
    ("G6", '=PROPER("hello wORLD")', "Hello World", "Hello World"),
    ("G7", '=DAYS("2026-12-25","2026-12-20")', 5, "5"),
    ("G8", "=XOR(TRUE,FALSE,TRUE)", False, "FALSE"),
    ("G9", "=LARGE(A1:C3,1)", 9, "9"),
]
# ⓒ 시각 글
TIMEF = [
    ("H1", '="6:45 PM"+0', 0.78125, "0.78125"),
    ("H2", '=HOUR("6:45 PM")', 18, "18"),
    ("H3", '=MINUTE("6:45 PM")', 45, "45"),
]

MAKE = r"""const put=async(id,d)=>(await fetch('/api/deck/'+id+'?force=1',{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)})).status;
const a=await put('zfnp1',%s);
for (const k of %s) sessionStorage.removeItem(k); localStorage.removeItem('sheetZoom-zfnp1');
return a===200||'put '+a;""" % (json.dumps(DECK, ensure_ascii=False), json.dumps(SS))

# 공용 - 모든 단계(pre · cdpJs · js) 앞에 붙인다(mk_calcnow 와 같은 도우미)
PRE = r"""const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s); const qa=(s)=>[...document.querySelectorAll(s)]; const J=(o)=>JSON.stringify(o);
await until(()=>window.NexaSheet&&NexaSheet.S&&NexaSheet.S.deck&&q('#xCalc')&&document.body.dataset.ready==='1',15000);
const N=NexaSheet, X=N.x, S=N.S, ED=()=>X.ED();
const TI=(id)=>S.deck.sheets.findIndex(s=>s.id===id);
const raw=(id,k)=>{const s=S.deck.sheets[TI(id)]; const c=s&&s.cells[k]; return c===undefined?null:c;};
const V=(id,k)=>{const c=raw(id,k); return c&&typeof c==='object'?(c.v===undefined?null:c.v):c;};
const td=(r,c)=>q('#grid td[data-r="'+r+'"][data-c="'+c+'"]');
const TX=(r,c)=>{const e=td(r,c); return e?e.textContent.trim():null;};
const rc=(k)=>{const m=k.match(/^([A-Z])(\d+)$/); return [+m[2]-1, m[1].charCodeAt(0)-65];};
const TXK=(k)=>{const [r,c]=rc(k); return TX(r,c);};
const KD=(t,key,o)=>{const ev=new KeyboardEvent('keydown',{key,bubbles:true,cancelable:true,composed:true,...(o||{})}); (t||document.activeElement||document.body).dispatchEvent(ev); return ev;};
const TOAST=()=>{const t=q('#toast'); return t?t.textContent:null;};
const clrT=()=>{const t=q('#toast'); if(t){ t.textContent=''; t.classList.remove('show'); }};
const RX_ALL=/^지금 계산 - 모든 탭을 다시 계산했습니다\(바뀐 칸 \d+개\)$/;
const tab=async(id)=>{ const i=TI(id); if(S.ti!==i){ X.switchTab(i); await until(()=>X.sheet().id===id,5000); await w(300); } return X.sheet().id===id; };
const put=async(r,c,t)=>{ if(S.edit) X.endEdit(true); X.selectCell(r,c); await w(60); X.startEdit('enter',t); await w(80); KD(ED(),'Enter'); await w(350); };
const putK=async(k,t)=>{ const [r,c]=rc(k); await put(r,c,t); };
const NEED=()=>{const b=q('#calcNeed'); return !!b&&!b.hidden&&b.offsetWidth>0;};
const saved=async()=>{ await until(()=>!S.dirty,10000); await w(300); return !S.dirty; };
const srv=async(id)=>await (await fetch('/api/deck/'+(id||'zfnp1'),{cache:'no-store'})).json();
const sv=(d,id,k)=>{const s=(d.sheets||[]).find(x=>x.id===id||x.name===id); const c=s&&s.cells&&s.cells[k]; return c&&typeof c==='object'?(c.v===undefined?null:c.v):(c===undefined?null:c);};
const sf=(d,id,k)=>{const s=(d.sheets||[]).find(x=>x.id===id||x.name===id); const c=s&&s.cells&&s.cells[k]; return c&&typeof c==='object'&&c.f?c.f:null;};
const lastMenu=()=>{const ms=qa('.menu'); return ms[ms.length-1]||null;};
const MENU=()=>{const m=lastMenu(); return m?[...m.querySelectorAll('button[data-i]')].map(b=>b.textContent):null;};
const MCLICK=(t)=>{const m=lastMenu(); const b=m&&[...m.querySelectorAll('button[data-i]')].find(b=>b.textContent.replace(/^✓ /,'').startsWith(t)); if(b) b.click(); return !!b;};
const openCalc=async()=>{ q('#xCalc').click(); await w(250); return MENU(); };
const setMode=async(m)=>{ await openCalc(); MCLICK('계산 옵션'); await w(250); const sub=MENU(); MCLICK(m==='manual'?'수동':'자동'); await w(400); X.focusGrid(); return sub; };
const ACB=()=>q('#acBox');
const ACV=()=>{const b=ACB(); return !!b&&!b.hidden;};
const ACI=()=>ACB()?[...ACB().querySelectorAll('.it[data-ac]')].map(x=>x.dataset.ac):[];
const ACT=(f)=>{const e=ACB()&&[...ACB().querySelectorAll('.it[data-ac]')].find(x=>x.dataset.ac===f); return e?e.textContent:null;};
const SIG=()=>{const e=ACB()&&ACB().querySelector('.sig'); return e?e.textContent:null;};
const SIGB=()=>{const e=ACB()&&ACB().querySelector('.sig'); return e?[...e.querySelectorAll('b')].map(b=>b.textContent):null;};
const AD=()=>{const e=ACB()&&ACB().querySelector('.ad'); return e?e.textContent:null;};
const HLP=()=>({sig:SIG(), b:SIGB(), ad:AD()});
const XP=(t)=>{const F=window.NexaFnArgs; if(!F) return null; const r=F.complete(t,t.length,{}), a=r.arg, I=a&&F.info(a.fn); if(!I) return null; const cur=r.slot>=0?I.args[r.slot]:null; return {sig:F.sigText(a.fn,r.slot), b:F.sigParts(a.fn,r.slot).filter(p=>p.on).map(p=>p.t), ad:cur&&cur.d?cur.n+' - '+cur.d:null};};
const acType=async(t)=>{ if(S.edit) X.endEdit(false); X.selectCell(10,0); await w(60); X.startEdit('enter',t); ED().dispatchEvent(new Event('input',{bubbles:true})); await w(200); return {vis:ACV(), items:ACI()}; };
"""

# ---------------------------------------------------------------- P1
S0 = r"""await tab('t01'); await saved(); const r={mode:N.calcMode(), A1:V('t01','A1'), C3:V('t01','C3'), B2tx:TX(1,1), n:NexaCalc.FUNCS.length,
 miss:['TRUNC','MROUND','LARGE','MAXIFS','TEXTBEFORE','TEXTAFTER','PROPER','DAYS','XOR','HOUR','CEILING.MATH','DATEVALUE','TIMEVALUE'].filter(f=>!NexaCalc.FUNCS.includes(f))};
return (r.mode==='auto'&&r.A1===1&&r.C3===9&&r.B2tx==='5'&&r.n>=141&&!r.miss.length)||J(r);"""

SA = r"""const L=%s;
await tab('t01'); const u0=S.undo.length; for(const [k,f] of L) await putK(k,f); await w(300);
const bad=[]; for(const [k,f,v,tx] of L){ const got=V('t01',k), t=TXK(k), ff=(raw('t01',k)||{}).f; if(got!==v||t!==tx||ff!==f) bad.push({k,f,ff,got,t,v,tx}); }
const du=S.undo.length-u0; await saved(); const d=await srv(); const sbad=L.filter(([k,f,v])=>sv(d,'t01',k)!==v||sf(d,'t01',k)!==f).map(x=>x[0]);
return (!bad.length&&du===L.length&&!sbad.length)||J({bad,du,sbad});""" % json.dumps([list(x) for x in NEWF], ensure_ascii=False)

SB1 = r"""await tab('t01'); await putK('E1','=INDEX(A1:C3,0,2)'); await putK('E6','=XLOOKUP(4,A1:A3,B1:C3)');
const g=(k)=>({v:V('t01',k), t:TXK(k), sp:(raw('t01',k)||{}).sp||null});
const r={E1:g('E1'), E2:g('E2'), E3:g('E3'), E4:g('E4'), E6:g('E6'), F6:g('F6'), G6:g('G6')};
return (r.E1.v===2&&r.E1.t==='2'&&r.E2.v===5&&r.E2.t==='5'&&r.E2.sp==='E1'&&r.E3.v===8&&r.E3.t==='8'&&r.E3.sp==='E1'&&r.E4.v===null&&r.E4.t===''
 &&r.E6.v===5&&r.E6.t==='5'&&r.F6.v===6&&r.F6.t==='6'&&r.F6.sp==='E6'&&r.G6.v==='Hello World')||J(r);"""

SB2 = r"""await tab('t01'); await putK('E2','x'); const g=(k)=>({v:V('t01',k), t:TXK(k), sp:(raw('t01',k)||{}).sp||null});
const a={E1:g('E1'), E2:g('E2'), E3:g('E3')};
await putK('E2',''); const b={E1:g('E1'), E2:g('E2'), E3:g('E3')};
return (a.E1.v==='#SPILL!'&&a.E1.t==='#SPILL!'&&a.E2.v==='x'&&a.E2.t==='x'&&a.E3.v===null&&a.E3.t===''
 &&b.E1.v===2&&b.E1.t==='2'&&b.E2.v===5&&b.E2.t==='5'&&b.E2.sp==='E1'&&b.E3.v===8&&b.E3.t==='8')||J({a,b});"""

SC_ = r"""const L=%s;
await tab('t01'); for(const [k,f] of L) await putK(k,f); await w(200);
const bad=[]; for(const [k,f,v,tx] of L){ const got=V('t01',k), t=TXK(k); if((typeof v==='number'?Math.abs(got-v)>1e-9:got!==v)||t!==tx) bad.push({k,f,got,t,v,tx,fmt:(raw('t01',k)||{}).fmt||null}); }
return (!bad.length)||J({bad});""" % json.dumps([list(x) for x in TIMEF], ensure_ascii=False)

# ⓓ 실제 입력(CDP Input.insertText) - 편집 칸에 '=' 만 넣어 두고 'TEXTB' 를 친다 → input 이벤트로 자동 완성
SD1_PRE = r"""await tab('t01'); if(S.edit) X.endEdit(false); X.selectCell(10,0); await w(80); X.startEdit('enter','='); await w(150); return document.activeElement===ED()||'focus '+(document.activeElement&&document.activeElement.id);"""
SD1_CDP = [{"method": "Input.insertText", "params": {"text": "TEXTB"}, "wait": 500}]
SD1 = r"""const r={v:ED().value, edit:!!S.edit, vis:ACV(), items:ACI(), tx:ACT('TEXTBEFORE')};
KD(ED(),'Escape'); await w(250); r.vis1=ACV(); r.edit1=!!S.edit; r.v1=ED().value;
ED().dispatchEvent(new Event('input',{bubbles:true})); await w(200); r.shut=!ACV();
ED().value='=TEXTBE'; ED().setSelectionRange(7,7); ED().dispatchEvent(new Event('input',{bubbles:true})); await w(200); r.vis3=ACV(); r.back=ACI();
KD(ED(),'Tab'); await w(250); r.v2=ED().value; r.h=HLP(); r.x=XP(r.v2); r.vis2=ACV(); r.items2=ACI();
X.endEdit(false); await w(200); r.A11=raw('t01','A11'); X.focusGrid();
return (r.v==='=TEXTB'&&r.edit&&r.vis&&J(r.items)===J(['TEXTBEFORE'])&&r.tx==='TEXTBEFORE(글, 구분자, [몇 번째], [대소문자 무시 1], [끝도 구분자 1], [없을 때]) 구분자 앞'
 &&!r.vis1&&r.edit1&&r.v1==='=TEXTB'&&r.shut&&r.vis3&&J(r.back)===J(['TEXTBEFORE'])
 &&r.v2==='=TEXTBEFORE('&&r.vis2&&!r.items2.length&&r.h.sig==='TEXTBEFORE(글, 구분자, [몇 번째], [대소문자], [끝도 구분자], [없을 때])'&&J(r.h.b)===J(['글'])&&r.h.ad==='글 - 찾을 글'
 &&r.x&&r.h.sig===r.x.sig&&J(r.h.b)===J(r.x.b)&&r.h.ad===r.x.ad&&r.A11===null)||J(r);"""

SD2 = r"""await tab('t01'); const r={};
r.maxi=await acType('=MAXI'); r.maxiT=ACT('MAXIFS');
r.xo=await acType('=XO'); r.xoT=ACT('XOR');
r.text=await acType('=TEXT'); r.textT=ACT('TEXTAFTER');
r.ceil=await acType('=CEILING.'); r.ceilT=ACT('CEILING.MATH');
r.sum=await acType('=SUM(A1,MAXI');
r.sig=await acType('=XOR(TRUE,'); r.sigT=HLP(); r.sigX=XP('=XOR(TRUE,'); r.sigI=ACI();
r.sig2=await acType('=DAYS('); r.sig2T=HLP(); r.sig2X=XP('=DAYS(');
X.endEdit(false); await w(200); for(let i=0;i<15&&ACV();i++) await w(100); r.A11=raw('t01','A11'); r.gone=!ACV(); X.focusGrid();
return (r.maxi.vis&&J(r.maxi.items)===J(['MAXIFS'])&&r.maxiT==='MAXIFS(최대 범위, 조건 범위1, 조건1, …) 조건에 맞는 최댓값'
 &&r.xo.vis&&J(r.xo.items)===J(['XOR'])&&r.xoT==='XOR(조건1, …) 참이 홀수 개'
 &&r.text.vis&&J(r.text.items)===J(['TEXT','TEXTAFTER','TEXTBEFORE','TEXTJOIN','TEXTSPLIT'])&&r.textT==='TEXTAFTER(글, 구분자, [몇 번째], [대소문자 무시 1], [끝도 구분자 1], [없을 때]) 구분자 뒤'
 &&r.ceil.vis&&J(r.ceil.items)===J(['CEILING.MATH'])&&r.ceilT==='CEILING.MATH(수, [배수], [음수 방식]) 배수로 올림(새)'
 &&r.sum.vis&&J(r.sum.items)===J(['MAXIFS'])
 &&r.sig.vis&&!r.sigI.length&&r.sigT.sig==='XOR(조건1, [조건2], …)'&&J(r.sigT.b)===J(['[조건2]'])&&r.sigT.ad==='조건2 - 더 볼 조건 - 참이 홀수 개면 TRUE'
 &&r.sigX&&J(r.sigT)===J(r.sigX)
 &&r.sig2.vis&&r.sig2T.sig==='DAYS(끝 날짜, 시작 날짜)'&&J(r.sig2T.b)===J(['끝 날짜'])&&r.sig2T.ad==='끝 날짜 - 뒤 날짜'&&r.sig2X&&J(r.sig2T)===J(r.sig2X)
 &&r.A11===null&&r.gone)||J(r);"""

SE1 = r"""await tab('t01'); await saved(); clrT(); const sub=await setMode('manual');
await putK('C3','20'); await w(200);
const r={sub, mode:N.calcMode(), C3:V('t01','C3'), G4:V('t01','G4'), G4t:TXK('G4'), G9:V('t01','G9'), G9t:TXK('G9'), G3:V('t01','G3'), E1:V('t01','E1'), need:NEED(), api:N.calcNeed()};
return (J(sub)===J(['‹ 계산 옵션','✓ 자동','수동'])&&r.mode==='manual'&&r.C3===20&&r.G4===9&&r.G4t==='9'&&r.G9===9&&r.G9t==='9'&&r.G3===8&&r.E1===2&&r.need&&r.api)||J(r);"""

SE2_PRE = r"""await tab('t01'); if(S.edit) X.endEdit(true); X.selectCell(0,0); X.focusGrid(); await w(150); clrT(); window.__fn={u:S.undo.length, foc:document.activeElement===ED()}; return true;"""
SE2 = r"""const p=window.__fn, r={p, t:TOAST(), G4:V('t01','G4'), G4t:TXK('G4'), G9:V('t01','G9'), G9t:TXK('G9'), G3:V('t01','G3'), G3t:TXK('G3'), need:NEED(), api:N.calcNeed(), du:S.undo.length-p.u, edit:!!S.edit};
const sub=await setMode('auto'); r.sub=sub; r.mode=N.calcMode(); r.has='calc' in S.deck; r.G9b=V('t01','G9');
await saved(); const d=await srv(); r.srv={has:'calc' in d, G4:sv(d,'t01','G4'), G9:sv(d,'t01','G9'), C3:sv(d,'t01','C3')};
return (p.foc&&RX_ALL.test(r.t)&&r.G4===20&&r.G4t==='20'&&r.G9===20&&r.G9t==='20'&&r.G3===8&&r.G3t==='8'&&!r.need&&!r.api&&r.du===0&&!r.edit
 &&J(sub)===J(['‹ 계산 옵션','자동','✓ 수동'])&&r.mode==='auto'&&!r.has&&r.G9b===20&&!r.srv.has&&r.srv.G4===20&&r.srv.G9===20&&r.srv.C3===20)||J(r);"""

# ⓕ XLSX 왕복(서버 API · Office 없음 - mk_calcnow ⑦ 와 같은 길): 내보내기 → 가져오기 → 칸 값·수식이 화면과 같음 → 가져온 문서 지움
KEYS = [x[0] for x in NEWF] + [x[0] for x in TIMEF] + ["E1", "E2", "E3", "E6", "F6"]
SF = r"""const KS=%s;
const b64=(buf)=>{ const u=new Uint8Array(buf); let s=''; for(let i=0;i<u.length;i+=0x8000) s+=String.fromCharCode.apply(null,u.subarray(i,i+0x8000)); return btoa(s); };
await tab('t01'); await saved(); const ex=await (await fetch('/api/export/zfnp1',{method:'POST',headers:{'Content-Type':'application/json'},body:'{}'})).json(); if(!ex.ok||!ex.url) return J({ex});
const buf=await (await fetch(ex.url,{cache:'no-store'})).arrayBuffer();
const im=await (await fetch('/api/decks',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({action:'import',name:'zfnp1.xlsx',title:'함수 왕복',data:b64(buf)})})).json();
const id=im&&im.id; if(id) sessionStorage.setItem('fn_imp',id); const d=id?await srv(id):{}; const S0=(d.sheets||[])[0]||{};
const near=(a,b)=>typeof a==='number'&&typeof b==='number'?Math.abs(a-b)<1e-9:a===b;
const bad=[]; for(const k of KS){ const a=V('t01',k), b=sv(d,S0.id,k), fa=(raw('t01',k)||{}).f||null, fb=sf(d,S0.id,k); if(!near(a,b)||fa!==fb) bad.push({k,a,b,fa,fb}); }
const r={url:ex.url, imOk:im&&im.ok, id, warn:im&&im.warnings, kind:d.kind, tab:S0.name, bad};
if(id){ const del=await (await fetch('/api/decks',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({action:'delete',id})})).json(); r.del=!!del.ok; if(r.del) sessionStorage.removeItem('fn_imp'); }
return (/\.xlsx(\?|$)/.test(r.url)&&r.imOk&&r.kind==='sheet'&&r.tab==='F'&&!bad.length&&r.del)||J(r);""" % json.dumps(KEYS)

SG = r"""const del=async(id)=>(await (await fetch('/api/decks',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({action:'delete',id})})).json()).ok;
const imp=sessionStorage.getItem('fn_imp'); const a=imp?await del(imp):true; const b=await del('zfnp1');
for (const k of %s) sessionStorage.removeItem(k); localStorage.removeItem('sheetZoom-zfnp1');
const lst=await (await fetch('/api/decks',{cache:'no-store'})).text(); const left=lst.includes('"zfnp1"')?'listed':'gone';
return (a&&b&&left==='gone')||J({a,b,left,imp});""" % json.dumps(SS)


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


SHEET = "/studio/sheet.html?deck=zfnp1"
P1 = [
    step("(준비) 열면 자동 계산 · 탭 F A1:C3 = 1~9(화면 B2 '5') · NexaCalc.FUNCS 141개 이상 · 새 함수 이름(TRUNC · MROUND · LARGE · MAXIFS · TEXTBEFORE · TEXTAFTER · PROPER · DAYS · XOR · HOUR · CEILING.MATH · DATEVALUE · TIMEVALUE) 모두 있음", S0),
    step("ⓐ 새 함수 대표(편집 칸 입력 → Enter) - TRUNC(-3.789,1) -3.7 · MROUND(10,3) 9 · LARGE(A1:C3,2) 8 · MAXIFS(C,A,\">1\") 9 · TEXTBEFORE(…,\"-\",2) apple-banana · PROPER Hello World · DAYS(글 날짜) 5 · XOR(T,F,T) FALSE · LARGE(,1) 9 - 값 · 화면 글 · 수식 원문 · 실행 취소 9번 · 저장된 서버 사본 값·수식 같음", SA),
    step("ⓑ 배열 넘침 - E1 '=INDEX(A1:C3,0,2)' → E1:E3 2 · 5 · 8(E2·E3 sp=E1 · E4 빈칸) / E6 '=XLOOKUP(4,A1:A3,B1:C3)' → 가로로 E6 5 · F6 6(sp=E6)", SB1),
    step("ⓑ 넘칠 자리 E2 에 'x' → 기준 칸 E1 '#SPILL!' · E2 'x' · E3 빈칸 / E2 지움 → 다시 넘침 E1:E3 2 · 5 · 8(E2 sp=E1)", SB2),
    step("ⓒ 시각 글 → 수 - '=\"6:45 PM\"+0' 0.78125(형식 없음 → 화면 '0.78125') · '=HOUR(\"6:45 PM\")' 18 · '=MINUTE(\"6:45 PM\")' 45", SC_),
    step("ⓓ 자동 완성 - A11 편집 칸 '=' 에 실제 글 입력(CDP insertText 'TEXTB') → #acBox 보임 · 목록 [TEXTBEFORE] · 항목 글 'TEXTBEFORE(인수…) 구분자 앞' / Esc → 상자만 닫힘 · 편집 이어짐('=TEXTB') · 같은 글로 input 이 와도 닫힌 채 / 글을 더 침('=TEXTBE') → 다시 목록 / Tab → '=TEXTBEFORE(' · .sig 서명 'TEXTBEFORE(글, 구분자, …)'(굵게 '글') · .ad '글 - 찾을 글' · NexaFnArgs 와 같음 / 편집 취소 → A11 빈칸",
         SD1, pre=SD1_PRE, cdp=SD1_CDP),
    step("ⓓ 자동 완성 - '=MAXI' [MAXIFS] · '=XO' [XOR] · '=TEXT' [TEXT · TEXTAFTER · TEXTBEFORE · TEXTJOIN · TEXTSPLIT] · '=CEILING.' [CEILING.MATH](점 이름) · 인수 안에서 '=SUM(A1,MAXI' [MAXIFS] / 인수 안내 '=XOR(TRUE,' → .sig 'XOR(조건1, [조건2], …)'(굵게 '[조건2]' · .ad '조건2 - …' · 목록 없음) · '=DAYS(' → 'DAYS(끝 날짜, 시작 날짜)'(굵게 '끝 날짜' · .ad '끝 날짜 - 뒤 날짜') · NexaFnArgs 와 같음 · 취소 뒤 A11 빈칸 · 상자 닫힘", SD2),
    step("ⓔ 계산 옵션 › 수동 → C3 9 → 20 · 새 함수 칸 MAXIFS G4 9 · LARGE(,1) G9 9 그대로(화면 '9') · LARGE(,2) G3 8 · #calcNeed 보임", SE1),
    step("ⓔ 실제 키 F9(CDP) → '지금 계산' 알림 · G4 20 · G9 20(화면 '20') · G3 8 · #calcNeed 꺼짐 · 실행 취소 기록 그대로 / 계산 옵션 › 자동으로 되돌림(문서 calc 키 없음) · 서버 사본 G4 · G9 · C3 20", SE2, pre=SE2_PRE, cdp=keys("F9", "F9", 120, 0)),
    step("ⓕ XLSX 왕복(서버 API · Office 없음) - POST /api/export/zfnp1 → POST /api/decks import → 새 문서 탭 F · 새 함수 칸 G1:G9 · 시각 H1:H3 · 넘침 E1:E3 · E6 · F6 값과 수식(기준 칸)이 화면과 같음 · 가져온 문서는 바로 지움", SF),
]
P2 = [bare("ⓖ 정리 - zfnp1(와 남았으면 가져온 문서) 지우기(POST /api/decks delete → 휴지통) · 덱 목록에 zfnp1 없음(404 조회는 콘솔 오류로 잡혀 쓰지 않음)", SG)]

doc = {"base": "http://127.0.0.1:5667", "timeout": 600, "pages": [
    {"url": "/studio/#tbltest/1", "wait": 2500, "steps": [{"name": "함수 1순위 시험 시트 만들기(zfnp1 - 탭 F · A1:C3 = 1~9)", "js": MAKE}]},
    {"url": SHEET, "wait": 2500, "steps": P1},
    {"url": "/studio/#tbltest/1", "wait": 2500, "steps": P2},
]}
out.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
print("ok", out)
