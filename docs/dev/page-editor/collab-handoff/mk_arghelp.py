# 시트 수식 인수 도움말 · 값 제안(3503a21 · studio/sheetfnargs.js) + 맞물림(2003fbe · edSet → acSync) + SUBTOTAL(fbaba71 · studio/sheetcalc.js) → studio/tests/scenarios/arghelp_test.json
#   #acBox 위 = 서명 .sig(<span class=fn>이름</span>(인수…) · 지금 인수만 <b> · 인수 초과면 .sig.over · 굵게 없음) + .ad(지금 인수 설명) / 아래 = 후보 .it[data-ac](값 제안 · 함수 · 이름 · 표 · 열 · 탭) + .hint
#   값 제안 = 값 목록이 있는 인수(VLOOKUP 일치 방식 TRUE/FALSE · MATCH 1/0/-1 · SUBTOTAL 함수 번호 22개 …) - ↑↓ 고르기 · Enter/Tab 넣기 · Esc = 목록만 닫음(한 번 더 Esc = 편집 취소)
#   함수 목록(8개) 뒤에 이름 · 표 · 탭 · 표1[ 안 열 이름 · '…' 안 탭 이름 · 수식 입력줄(#fxIn)에서도 같게
#   맞물림 = point 로 참조를 넣으면(칸 누름 · ↓ - input 이벤트 없음) edSet 이 acSync 를 불러 도움말 갱신
#   SUBTOTAL = 1~11 · 101~111 · 필터로 가린 행(filter.rows)은 늘 빼고 · 101~ 는 손으로 숨긴 행(hiddenRows)도 · 범위 안 SUBTOTAL 칸은 건너뜀 · 그 밖 번호 #VALUE!
# 글 입력 · 키 · 마우스는 CDP 실제 입력(Input.insertText · Input.dispatchKeyEvent · Input.dispatchMouseEvent) - mk_fxkeys.py · mk_fnp1.py 와 같은 도우미.
# 덱 = zarghelp(이 시나리오 전용 · 탭 '시험'(표1 H1:J4) + 탭 'SUM표'(A1 '값' · A2:A6 10~50 · E1 5) · 문서 이름 SUMMARY). 끝에 덱을 지운다.
# 쪽: P0 덱 만들기 → P1 1~9 → P2 10 정리
#   python mk_arghelp.py [--out <json>]
import json
import sys
from pathlib import Path

SC = Path(__file__).resolve().parents[4] / "studio" / "tests" / "scenarios"
out = Path(sys.argv[sys.argv.index("--out") + 1]) if "--out" in sys.argv else SC / "arghelp_test.json"

T1 = {"A1": "키", "B1": "값", "A2": "가", "B2": 1, "A3": "나", "B3": 2,
      "H1": "이름", "I1": "금액", "J1": "수량", "H2": "사과", "I2": 100, "J2": 3, "H3": "배", "I3": 200, "J3": 4, "H4": "감", "I4": 300, "J4": 5}
T2 = {"A1": "값", "A2": 10, "A3": 20, "A4": 30, "A5": 40, "A6": 50, "E1": 5}
DECK = {"id": "zarghelp", "title": "인수 도움말", "kind": "sheet", "slides": [], "names": {"SUMMARY": "=시험!$B$2"}, "sheets": [
    {"id": "t01", "name": "시험", "cells": T1, "tables": [{"name": "표1", "ref": "H1:J4", "cols": ["이름", "금액", "수량"], "style": "TableStyleLight9"}]},
    {"id": "t02", "name": "SUM표", "cells": T2}]}

MAKE = r"""const put=async(id,d)=>(await fetch('/api/deck/'+id+'?force=1',{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)})).status;
const a=await put('zarghelp',__DECK__);
localStorage.removeItem('sheetZoom-zarghelp');
return a===200||'put '+a;""".replace("__DECK__", json.dumps(DECK, ensure_ascii=False))

# 공용 - 모든 시트 단계(pre · cdpJs · js) 앞에 붙인다
PRE = r"""const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s); const qa=(s)=>[...document.querySelectorAll(s)]; const J=(o)=>JSON.stringify(o);
await until(()=>window.NexaSheet&&NexaSheet.S&&NexaSheet.S.deck&&document.body.dataset.ready==='1'&&window.NexaFnArgs&&window.NexaSheetX&&q('#fxIn'),15000);
const N=NexaSheet, X=N.x, S=N.S, NX=window.NexaSheetX, ED=()=>X.ED(), fx=()=>q('#fxIn');
const TI=(id)=>S.deck.sheets.findIndex(s=>s.id===id);
const raw=(id,k)=>{const s=S.deck.sheets[TI(id)]; const c=s&&s.cells[k]; return c===undefined?null:c;};
const V=(id,k)=>{const c=raw(id,k); return c&&typeof c==='object'?(c.v===undefined?null:c.v):c;};
const F=(id,k)=>{const c=raw(id,k); return c&&typeof c==='object'&&c.f?c.f:null;};
const td=(r,c)=>q('#grid td[data-r="'+r+'"][data-c="'+c+'"]');
const rcK=(k)=>{const m=k.match(/^([A-Z])(\d+)$/); return [+m[2]-1, m[1].charCodeAt(0)-65];};
const TXK=(k)=>{const [r,c]=rcK(k), e=td(r,c); return e?e.textContent.trim():null;};
const tab=async(id)=>{ const i=TI(id); if(S.ti!==i){ X.switchTab(i); await until(()=>X.sheet().id===id,5000); await w(300); } return X.sheet().id===id; };
const ACB=()=>q('#acBox'); const ACV=()=>{const b=ACB(); return !!b&&!b.hidden;};
const ACI=()=>ACB()?[...ACB().querySelectorAll('.it[data-ac]')].map(x=>x.dataset.ac):[];
const ACT=(v)=>{const e=ACB()&&[...ACB().querySelectorAll('.it[data-ac]')].find(x=>x.dataset.ac===v); return e?e.textContent:null;};
const SIGE=()=>ACB()&&ACB().querySelector('.sig');
const ae=()=>{const a=document.activeElement; return a?(a.id||a.tagName):null;};
const st=()=>{const b=ACB(), sg=SIGE(), a=document.activeElement, ad=b&&b.querySelector('.ad'), hn=b&&b.querySelector('.hint'), on=b&&b.querySelector('.it.on');
 return {v:ED().value, fx:fx().value, ae:ae(), ss:a&&typeof a.selectionStart==='number'?a.selectionStart:null, edit:!!S.edit, er:S.edit?[S.edit.r,S.edit.c]:null, mode:S.edit?S.edit.mode:null, pt:S.edit&&S.edit.point?S.edit.point.text:null,
  vis:ACV(), items:ACI(), on:on?on.dataset.ac:null, sig:sg?sg.textContent:null, sigB:sg?[...sg.querySelectorAll('b')].map(x=>x.textContent):null, over:sg?sg.classList.contains('over'):null,
  ad:ad?ad.textContent:null, hint:hn?hn.textContent:null, first:b&&b.firstElementChild?b.firstElementChild.className:null, withSig:b?b.classList.contains('withSig'):null};};
const reset=async()=>{ if(S.edit) X.endEdit(false); await w(80); if(document.activeElement===fx()) fx().blur(); X.focusGrid(); await w(120); };
const begin=async(r,c)=>{ await tab('t01'); await reset(); X.selectCell(r,c); await w(80); X.startEdit('enter','='); await w(150); window.__ah={st:st()}; return (document.activeElement===ED()&&ED().value==='=')||J(st()); };
const beginFx=async(r,c)=>{ await tab('t01'); await reset(); X.selectCell(r,c); await w(80); fx().focus(); await w(150); window.__ah={st:st()}; return (document.activeElement===fx()&&fx().value==='')||J(st()); };
const MS=(type,x,y,o)=>({method:'Input.dispatchMouseEvent',params:{type,x:Math.round(x),y:Math.round(y),...(o||{})}});
const CLK=(e,mod)=>{const b=e.getBoundingClientRect(), x=b.left+b.width/2, y=b.top+b.height/2, m=mod||0, hit=document.elementFromPoint(x,y); window.__hit=hit?(hit.id||hit.tagName+(hit.dataset&&hit.dataset.r!=null?'['+hit.dataset.r+','+hit.dataset.c+']':'')):'';
 return J([MS('mouseMoved',x,y,{modifiers:m}), MS('mousePressed',x,y,{button:'left',buttons:1,clickCount:1,modifiers:m}), {...MS('mouseReleased',x,y,{button:'left',buttons:0,clickCount:1,modifiers:m}),wait:450}]);};
const near=(a,b)=>typeof a==='number'&&typeof b==='number'&&Math.abs(a-b)<1e-9;
"""


def key(k, code, vk, mod=0, text=None, wait=350):
    """CDP 실제 키 한 번(누름 + 뗌). text 가 있으면 keyDown(글자 이벤트), 없으면 rawKeyDown(Tab · 화살표 · Esc · F2)."""
    down = {"type": "keyDown" if text else "rawKeyDown", "key": k, "code": code, "windowsVirtualKeyCode": vk, "nativeVirtualKeyCode": vk, "modifiers": mod}
    if text:
        down["text"] = text
        down["unmodifiedText"] = text
    return [{"method": "Input.dispatchKeyEvent", "params": down},
            {"method": "Input.dispatchKeyEvent", "params": {"type": "keyUp", "key": k, "code": code, "windowsVirtualKeyCode": vk, "nativeVirtualKeyCode": vk, "modifiers": mod}, "wait": wait}]


def typ(t, wait=450):
    """실제 글 입력(CDP Input.insertText - input 이벤트 한 번)"""
    return [{"method": "Input.insertText", "params": {"text": t}, "wait": wait}]


TAB = key("Tab", "Tab", 9, wait=400)
ENTER = key("Enter", "Enter", 13, text="\r", wait=450)
ESC = key("Escape", "Escape", 27, wait=400)
DOWN = key("ArrowDown", "ArrowDown", 40, wait=350)
LEFT = key("ArrowLeft", "ArrowLeft", 37, wait=120)
F2 = key("F2", "F2", 113, wait=250)

VL_SIG = "VLOOKUP(찾을 값, 표 범위, 열 번호, [일치 방식])"

# 1 칸 안 편집 - 값 제안(VLOOKUP 일치 방식)
S1A = r"""const p=window.__ah, s=st();
return (s.v==='=VLOOKUP(A1,B:C,2,'&&s.edit&&s.ae==='editor'&&s.vis&&J(s.items)===J(['TRUE','FALSE'])&&s.on==='TRUE'&&J(s.sigB)===J(['[일치 방식]'])&&s.sig===__VL__&&!s.over
 &&/^일치 방식 - /.test(s.ad||'')&&/Enter/.test(s.hint||'')&&s.first==='sig'&&s.withSig)||J({p,s});""".replace("__VL__", json.dumps(VL_SIG, ensure_ascii=False))
S1B = r"""const s=st();
return (s.v==='=VLOOKUP(A1,B:C,2,TRUE'&&s.edit&&s.ae==='editor'&&s.ss===s.v.length&&raw('t01','K10')===null&&J(s.sigB)===J(['[일치 방식]']))||J({s,k10:raw('t01','K10')});"""
S1C = r"""const s=st(), f=F('t01','K10');
return (!s.edit&&!!f&&f.indexOf('=VLOOKUP(A1,B:C,2,TRUE')===0&&!s.vis)||J({s,k10:raw('t01','K10')});"""
S1D = r"""const s=st();
return (s.v==='=VLOOKUP(A1,B:C,2,'&&s.edit&&s.pt===null&&s.on==='FALSE'&&J(s.items)===J(['TRUE','FALSE'])&&s.ae==='editor')||J(s);"""
S1E = r"""const s=st(), f=F('t01','K11');
return (!s.edit&&f==='=VLOOKUP(A1,B:C,2,FALSE)'&&J([S.cur.r,S.cur.c])===J([11,10])&&!s.vis)||J({s,k11:raw('t01','K11'),cur:[S.cur.r,S.cur.c]});"""

# 2 반복 인수(SUM)
S2A = r"""const s=st();
return (s.v==='=SUM(1,2,3,'&&s.edit&&s.vis&&s.sig==='SUM(수1, [수2], …)'&&J(s.sigB)===J(['[수2]'])&&!s.over&&!s.items.length&&s.hint===null&&/^수2 - /.test(s.ad||''))||J(s);"""
S2B = r"""const s=st();
return (s.v==='=SUM(1,2,3,'&&s.edit&&s.mode==='edit'&&s.ss===5&&s.pt===null&&s.vis&&J(s.sigB)===J(['수1'])&&/^수1 - /.test(s.ad||''))||J(s);"""

# 3 인수 초과 · 중첩
S3A = r"""const s=st();
return (s.v==='=ROUND(1,2,3'&&s.edit&&s.vis&&s.over===true&&!!q('#acBox .sig.over')&&!s.sigB.length&&s.sig==='ROUND(수, 자릿수)'&&!s.items.length)||J(s);"""
S3B = r"""const s=st();
return (s.v==='=ROUND(SUM(1,'&&s.vis&&s.sig==='SUM(수1, [수2], …)'&&J(s.sigB)===J(['[수2]'])&&!s.over)||J(s);"""
S3C = r"""const s=st();
return (s.v==='=ROUND(SUM(1,2),'&&s.vis&&s.sig==='ROUND(수, 자릿수)'&&J(s.sigB)===J(['자릿수'])&&!s.over)||J(s);"""

# 4 수식 입력줄(#fxIn)
S4A = r"""const p=window.__ah, s=st(), b=ACB(), R=fx().getBoundingClientRect(), B=b?b.getBoundingClientRect():null, W=innerWidth;
const want=B?Math.max(4,Math.min(R.left,W-B.width-4)):null, pos=B?{bl:Math.round(B.left),bt:Math.round(B.top),fl:Math.round(R.left),fb:Math.round(R.bottom),want:Math.round(want)}:null;
return (p.st.ae==='fxIn'&&s.fx==='=VLOOKUP(A1,B:C,2,'&&s.v===s.fx&&s.ae==='fxIn'&&s.edit&&J(s.er)===J([11,10])&&s.vis&&J(s.items)===J(['TRUE','FALSE'])&&J(s.sigB)===J(['[일치 방식]'])&&s.sig===__VL__
 &&!!B&&Math.abs(B.left-want)<=2&&(B.top>=R.bottom||B.bottom<=R.top))||J({p,s,pos});""".replace("__VL__", json.dumps(VL_SIG, ensure_ascii=False))
S4B = r"""const s=st();
return (s.fx==='=VLOOKUP(A1,B:C,2,TRUE'&&s.v===s.fx&&s.ae==='fxIn'&&s.ss===s.fx.length&&s.edit&&raw('t01','K12')===null)||J({s,k12:raw('t01','K12')});"""
S4C = r"""const s=st();
return (s.fx==='=VLOOKUP('&&s.ae==='fxIn'&&s.edit&&s.vis&&J(s.sigB)===J(['찾을 값'])&&s.sig===__VL__&&raw('t01','K13')===null)||J({s,k13:raw('t01','K13')});""".replace("__VL__", json.dumps(VL_SIG, ensure_ascii=False))

# 5 Esc 두 번
S5A = r"""const s=st();
return (s.v==='=MATCH(A1,B:B,'&&s.edit&&s.vis&&J(s.items)===J(['1','0','-1'])&&J(s.sigB)===J(['[일치 방식]']))||J(s);"""
S5B = r"""const s=st();
return (s.v==='=MATCH(A1,B:B,'&&s.edit&&s.ae==='editor'&&s.vis&&!s.items.length&&s.hint===null&&J(s.sigB)===J(['[일치 방식]'])&&raw('t01','K14')===null)||J(s);"""
S5C = r"""await w(500); const s=st();
return (!s.edit&&!s.vis&&raw('t01','K14')===null&&J([S.cur.r,S.cur.c])===J([13,10]))||J({s,k14:raw('t01','K14'),cur:[S.cur.r,S.cur.c]});"""

# 6 표 열 · 이름 · 표 · 탭
S6A = r"""const s=st(), lab=ACB()?[...ACB().querySelectorAll('.it[data-ac] b')].map(x=>x.textContent):[];
return (s.v==='=SUM(표1['&&s.vis&&J(s.items)===J(['이름]','금액]','수량]'])&&J(lab)===J(['[이름]','[금액]','[수량]'])&&s.on==='이름]'&&J(s.sigB)===J(['수1'])&&/표1 열/.test(ACT('금액]')||''))||J({s,lab});"""
S6B = r"""const s=st();
return (s.v==='=SUM(표1[이름]'&&s.ss===s.v.length&&s.edit&&!s.items.length)||J(s);"""
S6C = r"""const s=st(), fns=NexaCalc.FUNCS.filter(f=>f.startsWith('SU')).sort().slice(0,8), want=[...fns,'SUMMARY','SUM표!'];
return (s.v==='=SU'&&s.vis&&J(s.items)===J(want)&&/이름/.test(ACT('SUMMARY')||'')&&/탭/.test(ACT('SUM표!')||''))||J({s,want,tS:ACT('SUMMARY'),tT:ACT('SUM표!')});"""
S6D = r"""const s=st();
return (s.v==='=SUMMARY'&&s.edit&&s.ss===s.v.length)||J(s);"""
S6E = r"""const s=st();
return (s.v==='=표1[금'&&s.vis&&J(s.items)===J(['금액]']))||J(s);"""
S6F = r"""const s=st();
return (s.v==="=SUM('SUM표'!"&&s.edit&&s.ss===s.v.length)||J(s);"""

# 7 맞물림 - 값 제안 목록이 열린 채 칸 누름 · Ctrl+누름 · 목록 없이 ↓
S7A = r"""const s=st();
return (s.v==='=SUBTOTAL('&&s.vis&&s.items.length===22&&s.items.includes('109')&&s.items.includes('7')&&s.items.includes('111')&&J(s.sigB)===J(['함수 번호']))||J({s,n:s.items.length});"""
S7B_CDP = r"""const g=q("#gridWrap"); if(g){g.scrollLeft=0; g.scrollTop=0;} return CLK(td(1,1));"""
S7B = r"""const s=st(), hit=window.__hit;
return (s.v==='=SUBTOTAL(B2'&&s.edit&&J(s.er)===J([5,5])&&s.ae==='editor'&&s.pt===s.v&&s.vis&&!s.items.length&&J(s.sigB)===J(['함수 번호']))||J({s,hit});"""
S7C_CDP = r"""const g=q("#gridWrap"); if(g){g.scrollLeft=0; g.scrollTop=0;} return CLK(td(2,2),2);"""
S7C = r"""const s=st(), hit=window.__hit;
return (s.v==='=SUBTOTAL(B2,C3'&&s.edit&&J(s.er)===J([5,5])&&s.ae==='editor'&&s.pt===s.v&&s.vis&&J(s.sigB)===J(['범위1'])&&!s.items.length)||J({s,hit});"""
S7D = r"""const s=st();
return (s.v==='=SUMIF('&&s.edit&&s.mode==='enter'&&s.vis&&!s.items.length&&J(s.sigB)===J(['범위']))||J(s);"""
S7E = r"""const s=st();
return (s.v==='=SUMIF(F7'&&s.edit&&J(s.er)===J([5,5])&&s.ae==='editor'&&s.pt===s.v&&s.vis&&J(s.sigB)===J(['범위'])&&raw('t01','F6')===null)||J(s);"""
S7F = r"""const s=st();
return (s.v==='=SUMIF(F7,'&&s.edit&&s.vis&&J(s.sigB)===J(['조건'])&&s.pt!==s.v)||J(s);"""

# 8 SUBTOTAL - 탭 SUM표(A2:A6 = 10 20 30 40 50 · E1 5)
STF = [("C8", "=SUBTOTAL(9,A2:A6)"), ("C9", "=SUBTOTAL(109,A2:A6)"), ("C10", "=SUBTOTAL(7,A2:A6)"), ("C11", "=SUBTOTAL(8,A2:A6)"),
       ("C12", "=SUBTOTAL(10,A2:A6)"), ("C13", "=SUBTOTAL(11,A2:A6)"), ("C14", "=SUBTOTAL(111,A2:A6)"), ("C15", "=SUBTOTAL(12,A2:A6)"),
       ("E2", "=SUBTOTAL(9,A2:A6)"), ("E3", "=SUBTOTAL(9,E1:E2)")]
ST_COMMON = r"""const vals=()=>{const o={}; for(const k of ['C8','C9','C10','C11','C12','C13','C14','C15','E2','E3']) o[k]=V('t02',k); return o;};
const sh=()=>X.sheet(), info=()=>({hid:sh().hiddenRows||null, frows:sh().filter&&sh().filter.rows||null, fref:sh().filter&&sh().filter.ref||null, t9:TXK('C9'), t8:TXK('C8')});
"""
S8A = ST_COMMON + r"""const L=__L__;
await reset(); await tab('t02');
for(const [k,f] of L){ const [r,c]=rcK(k); X.selectCell(r,c); await w(60); X.startEdit('enter',f); await w(60); X.endEdit(true); await w(120); }
await w(400); const v=vals(), i=info(), fs=L.filter(([k,f])=>F('t02',k)!==f).map(x=>x[0]);
return (!fs.length&&v.C8===150&&v.C9===150&&near(v.C10,Math.sqrt(250))&&near(v.C11,Math.sqrt(200))&&v.C12===250&&v.C13===200&&v.C14===200&&v.C15==='#VALUE!'&&v.E2===150&&v.E3===5&&i.t9==='150'&&!i.hid&&!i.frows)||J({v,i,fs});""".replace("__L__", json.dumps([list(x) for x in STF], ensure_ascii=False))
S8B = ST_COMMON + r"""await tab('t02'); X.selectCell(2,0); await w(80); NX.hide('r',true); await w(600); const v=vals(), i=info();
return (J(i.hid)===J(['3'])&&X.rowHidden(sh(),2)&&v.C8===150&&v.C9===130&&i.t9==='130'&&near(v.C10,Math.sqrt(250))&&v.C13===200&&near(v.C14,218.75)&&v.E3===5)||J({v,i});"""
S8C = ST_COMMON + r"""await tab('t02'); X.selectCell(2,0); await w(80); NX.hide('r',false); await w(300);
X.selectRange({r1:0,c1:0,r2:5,c2:0}); await w(80); NX.filterToggle(); await w(300); NX.setCrit(0,{vals:['10','20','30','50']}); await w(600); const v=vals(), i=info();
return (!i.hid&&i.fref==='A1:A6'&&J(i.frows)===J(['5'])&&v.C8===110&&v.C9===110&&i.t8==='110'&&i.t9==='110'&&near(v.C13,218.75)&&near(v.C14,218.75)&&v.E2===110)||J({v,i});"""
S8D = ST_COMMON + r"""await tab('t02'); X.selectCell(2,0); await w(80); NX.hide('r',true); await w(600); const v=vals(), i=info();
return (J(i.hid)===J(['3'])&&J(i.frows)===J(['5'])&&v.C8===110&&v.C9===90&&i.t9==='90'&&near(v.C13,218.75)&&near(v.C14,800/3)&&v.E3===5)||J({v,i});"""

# 9 기존 sheetx '함수 자동 완성' 꼴(sheetx_test 와 같은 합성 이벤트 그대로) + 실제 입력판
S9A = r"""await tab('t01'); await reset();
const ed=X.ED(); X.selectCell(9,0); X.startEdit('enter','=sumi'); ed.setSelectionRange(5,5); ed.dispatchEvent(new Event('input',{bubbles:true})); await new Promise(r=>setTimeout(r,60)); const box=document.querySelector('#acBox'); const items=[...box.querySelectorAll('[data-ac]')].map(x=>x.dataset.ac); ed.dispatchEvent(new KeyboardEvent('keydown',{key:'Tab',bubbles:true})); await new Promise(r=>setTimeout(r,60)); const v=ed.value, sig=box.querySelector('.sig') && box.querySelector('.sig').textContent; ed.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true}));
await w(100); const after={edit:!!S.edit, a10:raw('t01','A10')};
return (items.join()==='SUMIF,SUMIFS' && v==='=SUMIF(' && sig && sig.includes('범위, 조건') && !after.edit && after.a10===null) ? true : JSON.stringify({items,v,sig,after});"""
S9B = r"""const s=st(), t=ACT('SUMIF');
window.__ah9={items:s.items,t}; return (s.v==='=sumi'&&J(s.items)===J(['SUMIF','SUMIFS'])&&!!t&&t.indexOf('SUMIF(')===0&&s.sig===null&&/^Tab/.test(s.hint||''))||J({s,t});"""
S9C = r"""const s=st();
return (s.v==='=SUMIF('&&s.edit&&s.vis&&!!s.sig&&s.sig.includes('범위, 조건')&&J(s.sigB)===J(['범위'])&&!s.items.length)||J(s);"""

S10 = r"""const J=(o)=>JSON.stringify(o);
const del=(await (await fetch('/api/decks',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({action:'delete',id:'zarghelp'})})).json()).ok;
localStorage.removeItem('sheetZoom-zarghelp');
const lst=await (await fetch('/api/decks',{cache:'no-store'})).text(); const left=lst.includes('"zarghelp"')?'listed':'gone';
return (del&&left==='gone')||J({del,left});"""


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


B = lambda r, c: "return await begin(%d,%d);" % (r, c)  # noqa: E731
BFX = lambda r, c: "return await beginFx(%d,%d);" % (r, c)  # noqa: E731

SHEET = "/studio/sheet.html?deck=zarghelp"
P1 = [
    step("1 K10 칸 안 편집 '=' 에 실제 입력 'VLOOKUP(A1,B:C,2,' → #acBox 맨 위 .sig '" + VL_SIG + "' · 굵게(.sig b) '[일치 방식]' 하나 · .ad '일치 방식 - …' · 값 제안 [data-ac] TRUE · FALSE(첫 항목 .on) · .hint 에 Enter",
         S1A, pre=B(9, 10), cdp=typ("VLOOKUP(A1,B:C,2,")),
    step("1 실제 Enter → 값 넣기 '=VLOOKUP(A1,B:C,2,TRUE' · 편집 계속(초점 #editor · 커서 끝) · K10 아직 빈칸", S1B, cdp=ENTER),
    step("1 실제 Enter 한 번 더 → 확정(Excel - 값을 넣은 뒤의 Enter 는 수식 확정) · K10 수식 '=VLOOKUP(A1,B:C,2,TRUE…' · 상자 닫힘", S1C, cdp=ENTER),
    step("1 K11 '=VLOOKUP(A1,B:C,2,' 에서 실제 ↓ → 목록 고르기 FALSE(.on) · 참조(point)가 들어가지 않음 · 글 그대로", S1D, pre=B(10, 10), cdp=typ("VLOOKUP(A1,B:C,2,") + DOWN),
    step("1 실제 Tab(FALSE 넣기) → ')' 입력 → Enter → K11 수식 '=VLOOKUP(A1,B:C,2,FALSE)' · 확정 · 아래 칸 K12 로", S1E, cdp=TAB + typ(")") + ENTER),
    step("2 반복 인수 - '=SUM(1,2,3,' → .sig 'SUM(수1, [수2], …)' · 굵게 '[수2]'(반복 묶음 마지막 인수) · .ad '수2 - …' · 값 목록 없음(.hint 없음)", S2A, pre=B(9, 11), cdp=typ("SUM(1,2,3,")),
    step("2 실제 F2(편집 상태) → ← 6번 → 커서 '=SUM(|1,2,3,' · 굵게 '수1' · .ad '수1 - …'(화살표 keyup 으로 갱신 · 참조 안 들어감)", S2B, cdp=F2 + LEFT * 6),
    step("3 인수 초과 - '=ROUND(1,2,3' → .sig.over(흐림) · 굵게 없음 · 서명 'ROUND(수, 자릿수)' · 목록 없음", S3A, pre=B(9, 11), cdp=typ("ROUND(1,2,3")),
    step("3 중첩 - '=ROUND(SUM(1,' → 가장 안쪽 SUM 서명 · 굵게 '[수2]'", S3B, pre=B(9, 11), cdp=typ("ROUND(SUM(1,")),
    step("3 중첩 닫은 뒤 - '=ROUND(SUM(1,2),' → 바깥 ROUND 서명 · 굵게 '자릿수'", S3C, pre=B(9, 11), cdp=typ("ROUND(SUM(1,2),")),
    step("4 수식 입력줄 - K12 고르고 #fxIn 초점 · 실제 입력 '=VLOOKUP(A1,B:C,2,' → 편집 시작(S.edit K12) · 칸 안 편집기와 같은 글 · #acBox 값 제안 TRUE · FALSE · 굵게 '[일치 방식]' · 상자는 입력줄 바로 아래(또는 위) · 왼쪽 = 입력줄 왼쪽(화면 안쪽으로 맞춤)",
         S4A, pre=BFX(11, 10), cdp=typ("=VLOOKUP(A1,B:C,2,")),
    step("4 입력줄에서 실제 Tab → TRUE 넣기(입력줄 · 칸 편집기 둘 다) · 초점 #fxIn 그대로 · 칸 확정 · 이동 없음(K12 빈칸)", S4B, cdp=TAB),
    step("4 입력줄 함수 이름 자동 완성 - K13 #fxIn 에 '=VLO' 실제 입력 → 실제 Tab → '=VLOOKUP(' · 서명 굵게 '찾을 값' · 초점 #fxIn · K13 빈칸", S4C, pre=BFX(12, 10), cdp=typ("=VLO") + TAB),
    step("5 K14 '=MATCH(A1,B:B,' → 값 제안 1 · 0 · -1 · 굵게 '[일치 방식]'", S5A, pre=B(13, 10), cdp=typ("MATCH(A1,B:B,")),
    step("5 실제 Esc → 목록만 닫힘(항목 0 · .hint 없음) · .sig 남음 · 편집 계속 · K14 빈칸", S5B, cdp=ESC),
    step("5 실제 Esc 한 번 더 → 편집 취소(S.edit 없음) · 상자 닫힘 · K14 빈칸 · 지금 칸 K14", S5C, cdp=ESC),
    step("6 표 열 - K15 '=SUM(표1[' → [data-ac] 이름] · 금액] · 수량](보이는 글 [이름] …) · 설명 '표1 열' · 서명 SUM 굵게 '수1'", S6A, pre=B(14, 10), cdp=typ("SUM(표1[")),
    step("6 실제 Tab → '=SUM(표1[이름]' · 커서 끝 · 목록 없음", S6B, cdp=TAB),
    step("6 함수 뒤 이름 · 탭 - K16 '=SU' → 함수(SU… 정렬 8개까지) 다음에 이름 SUMMARY(설명 '이름…') · 탭 'SUM표!'(설명 '탭') 차례", S6C, pre=B(15, 10), cdp=typ("SU")),
    step("6 이름 넣기 - K16 '=SUMM' → 실제 Tab → '=SUMMARY'(괄호 없음)", S6D, pre=B(15, 10), cdp=typ("SUMM") + TAB),
    step("6 표 이름 → 열 - '=표' 실제 Tab('=표1') → '[금' 입력 → 목록 [금액]]", S6E, pre=B(15, 10), cdp=typ("표") + TAB + typ("[금")),
    step("6 탭 이름 - '=SUM(' 에 \"'S\" 입력 → 목록 \"'SUM표'!\" → 실제 Tab → \"=SUM('SUM표'!\"", S6F, pre=B(15, 10), cdp=typ("SUM(") + typ("'S") + TAB),
    step("7 맞물림 - F6 '=SUBTOTAL(' → 함수 번호 값 제안 22개(7 · 109 · 111 포함) · 굵게 '함수 번호'", S7A, pre=B(5, 5), cdp=typ("SUBTOTAL(")),
    step("7 목록이 열린 채 B2 실제 클릭 → 목록 닫힘(항목 0) · 참조 '=SUBTOTAL(B2'(point 살아 있음 · 편집 칸 F6 · 초점 #editor) · 상자는 서명으로 다시 보임(edSet → acSync) · 굵게 '함수 번호'", S7B, cdp_js=S7B_CDP),
    step("7 Ctrl+실제 클릭 C3 → 쉼표 + 새 참조 '=SUBTOTAL(B2,C3' · 서명이 다음 인수로(굵게 '범위1') · input 이벤트 없이 갱신", S7C, cdp_js=S7C_CDP),
    step("7 F6 '=SUMIF(' → 값 목록 없이 도움말만(항목 0 · 굵게 '범위') · '입력' 상태", S7D, pre=B(5, 5), cdp=typ("SUMIF(")),
    step("7 실제 ↓ → point 모드 - '=SUMIF(F7'(아래 칸 참조 · point 살아 있음 · F6 빈칸 · 초점 #editor) · 도움말 유지(굵게 '범위')", S7E, cdp=DOWN),
    step("7 ',' 입력 → '=SUMIF(F7,' · 서명 다음 인수(굵게 '조건') · point 끝", S7F, cdp=typ(",")),
    step("8 SUBTOTAL 준비 - 탭 SUM표 C8:C15 · E2 · E3 수식 입력 → 9 150 · 109 150 · 7 √250 · 8 √200 · 10 250 · 11 200 · 111 200 · 12 #VALUE! · E3 '=SUBTOTAL(9,E1:E2)' 5(범위 안 SUBTOTAL 칸 E2 건너뜀)", S8A),
    step("8 3행 숨기기(NexaSheetX.hide) → hiddenRows ['3'] · 9 150 그대로 · 109 130(화면 '130') · 7 √250 그대로 · 11 200 · 111 218.75", S8B),
    step("8 3행 다시 보이기 → 필터 A1:A6 · 40 가림(setCrit vals) → filter.rows ['5'] · 9 110 · 109 110(가린 행 늘 빠짐) · 11 218.75 · 111 218.75 · E2 110", S8C),
    step("8 필터(5행) + 3행 숨김 → 9 110(숨긴 행은 셈) · 109 90(둘 다 뺌) · 11 218.75 · 111 800/3", S8D),
    step("9 기존 sheetx '함수 자동 완성' 꼴 - 합성 이벤트 '=sumi' → [data-ac] SUMIF,SUMIFS · Tab → '=SUMIF(' · .sig 에 '범위, 조건' · Esc → 편집 취소(sheetx_test 와 같은 코드)", S9A),
    step("9 같은 것 실제 입력 - A10 '=' 에 'sumi' → [data-ac] SUMIF · SUMIFS(항목 글 'SUMIF(…') · 서명 없음 · .hint 'Tab = 넣기…'", S9B, pre=B(9, 0), cdp=typ("sumi")),
    step("9 실제 Tab → '=SUMIF(' · .sig 에 '범위, 조건' · 굵게 '범위' · 목록 없음", S9C, cdp=TAB),
]
P2 = [{"name": "10 정리 - 덱 zarghelp 지우기 · sheetZoom-zarghelp 지움 · /api/decks 목록에 없음", "js": S10}]

doc = {"base": "http://127.0.0.1:5667", "timeout": 600, "pages": [
    {"url": "/studio/#tbltest/1", "wait": 2500, "steps": [{"name": "인수 도움말 시험 시트 만들기(zarghelp - 탭 시험(표1 H1:J4) · SUM표(A2:A6 10~50) · 이름 SUMMARY)", "js": MAKE}]},
    {"url": SHEET, "wait": 2500, "steps": P1},
    {"url": "/studio/#tbltest/1", "wait": 2500, "steps": P2},
]}
out.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
print("ok", out, "steps", sum(len(p["steps"]) for p in doc["pages"]))
