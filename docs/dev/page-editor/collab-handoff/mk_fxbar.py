# 시트 수식 입력줄을 Excel 처럼(개발 e0229b1 · 새 sheetfxbar.js) → studio/tests/scenarios/fxbar_test.json
#   #fxIn = textarea(rows 1 · 한 줄 25px) · 값의 \n 을 줄로 · 쉐브론 #fxTog(▾/▴ · aria-expanded · 초점 안 옮김) · 접힘 1줄 / 펼침 기본 3줄 ·
#   아래 띠 #fxSplit(NexaSide.resizer axis y - 줄 단위 · 1줄 ~ 화면 절반 · 두 번 누름 3줄 · ↑↓ 한 줄) · 접힘 휠 한 줄 · 칸 바꾸면 맨 위 ·
#   localStorage "nexa-sheet-fxbar" {open, rows} · Ctrl+Shift+U(창 캡처 · #center 안) · 입력줄 Alt+Enter 줄바꿈 · Enter/Tab 확정 · Esc 취소
# 덱 = zfxbar(이 시나리오 전용 · 탭 S + 틀 고정 400행 탭 '고정'). localStorage 의 입력줄 · 띠 · 언어 값은 처음에 맡아 두고 끝에 되돌린다.
# 쪽: P0 덱 만들기 → P1 ①~⑦ · ⑪ 실행 취소 · ⑧a → P2 ⑧b(새로고침 뒤 펼침 유지) → P3 ⑧c · ⑨b → P4 미리보기 ⑨a → P5 영어 ⑩ · 되돌림
#   python mk_fxbar.py [--out <json>]
import json
import sys
from pathlib import Path

SC = Path(__file__).resolve().parents[4] / "studio" / "tests" / "scenarios"
out = Path(sys.argv[sys.argv.index("--out") + 1]) if "--out" in sys.argv else SC / "fxbar_test.json"

FZ = {f"A{i}": f"r{i}" for i in range(1, 401)}
FZ.update({"B1": "머리", "C1": "고정 행", "C2": "둘째", "D8": "d8"})
DECK = {"id": "zfxbar", "title": "수식 입력줄", "kind": "sheet", "slides": [], "sheets": [
    {"id": "t01", "name": "S", "cells": {"A1": "가\n나\n다\n라", "A2": 1, "B2": 2, "A3": "하나\n둘\n셋\n넷\n다섯"}},
    {"id": "tfz", "name": "고정", "freeze": "B3", "cells": FZ}]}

MAKE = r"""const put=async(id,d)=>(await fetch('/api/deck/'+id+'?force=1',{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)})).status;
const a=await put('zfxbar',%s);
const keep=(k,s)=>{ if(sessionStorage.getItem(s)==null) sessionStorage.setItem(s, localStorage.getItem(k)==null?'\u0000':localStorage.getItem(k)); };
keep('nexa-sheet-fxbar','fxb_ls0'); keep('nexa-sheet-fxbar-px','fxb_px0'); keep('nexa-lang','fxb_lang0');
for (const k of ['nexa-sheet-fxbar','nexa-sheet-fxbar-px','sheetZoom-zfxbar']) localStorage.removeItem(k);
return a===200||'put '+a;""" % json.dumps(DECK, ensure_ascii=False)

# 공용 - 모든 단계(pre · cdpJs · js) 앞에 붙인다
PRE = r"""const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s); const qa=(s)=>[...document.querySelectorAll(s)]; const J=(o)=>JSON.stringify(o);
await until(()=>window.NexaSheet&&NexaSheet.S&&NexaSheet.S.deck&&q('#fxTog')&&document.body.dataset.ready==='1',15000);
const N=NexaSheet, X=N.x, S=N.S; const KEY='nexa-sheet-fxbar', LH=17, PAD=8, HT=(n)=>n*LH+PAD;
const fx=()=>q('#fxIn'), tog=()=>q('#fxTog'), sp=()=>q('#fxSplit'), bar=()=>q('#fbar'), hl=()=>q('#fxHl'), W=()=>q('#gridWrap'), ED=()=>X.ED();
const R1=(v)=>Math.round(v*10)/10;
const rc=(e)=>{const b=e.getBoundingClientRect(); return {l:R1(b.left),t:R1(b.top),r:R1(b.right),b:R1(b.bottom),w:R1(b.width),h:R1(b.height)};};
const ae=()=>{const a=document.activeElement; return a?(a.id||a.tagName):null;};
const st=()=>{const f=fx(), t=tog(); return {h:f.offsetHeight, ch:f.clientHeight, sh:f.scrollHeight, top:f.scrollTop, oy:getComputedStyle(f).overflowY, open:bar().classList.contains('fxOpen'), ae:t.getAttribute('aria-expanded'), tx:t.textContent, ti:t.title, al:t.getAttribute('aria-label'), spH:sp().hidden, ls:localStorage.getItem(KEY), wh:W().offsetHeight, foc:ae()};};
const isOpen=()=>tog().getAttribute('aria-expanded')==='true';
const setOpen=async(v)=>{ if(isOpen()!==v){ tog().click(); await w(300); } return isOpen()===v; };
const KD=(t,key,o)=>{const ev=new KeyboardEvent('keydown',{key,bubbles:true,cancelable:true,composed:true,...(o||{})}); (t||document.activeElement||document.body).dispatchEvent(ev); return ev;};
const CSU=(t)=>KD(t,'U',{code:'KeyU',ctrlKey:true,shiftKey:true});
const cellRaw=(k,ti)=>{const c=S.deck.sheets[ti==null?S.ti:ti].cells[k]; return c===undefined?null:c;};
const cellV=(k,ti)=>{const c=cellRaw(k,ti); return c&&typeof c==='object'?(c.f!=null?c.f:c.v):c;};
const pick=async(r,c)=>{ if(document.activeElement===fx()){ fx().blur(); X.focusGrid(); } X.selectCell(r,c); await w(150); };
const typeIn=(s)=>{const f=fx(); if(!document.execCommand('insertText',false,s)){ f.setRangeText(s,f.selectionStart,f.selectionEnd,'end'); f.dispatchEvent(new Event('input')); }};
const caretEnd=()=>{const f=fx(), n=f.value.length; f.setSelectionRange(n,n);};
const wheel=async(dy)=>{const ev=new WheelEvent('wheel',{deltaY:dy,bubbles:true,cancelable:true}); fx().dispatchEvent(ev); await w(120); return ev.defaultPrevented;};
const canonOf=(shs)=>J(shs.map(s=>[s.id,Object.keys(s.cells||{}).sort().map(k=>[k,s.cells[k]])])); const canon=()=>canonOf(S.deck.sheets);
const MS=(type,x,y,o)=>({method:'Input.dispatchMouseEvent',params:{type,x:Math.round(x),y:Math.round(y),...(o||{})}});
const CLK=(e,n)=>{const b=e.getBoundingClientRect(), x=b.left+b.width/2, y=b.top+b.height/2; window.__hit=(document.elementFromPoint(x,y)||{}).id||''; const L=[MS('mouseMoved',x,y)]; for(let i=1;i<=(n||1);i++){ L.push(MS('mousePressed',x,y,{button:'left',buttons:1,clickCount:i})); L.push(MS('mouseReleased',x,y,{button:'left',buttons:0,clickCount:i})); } L[L.length-1].wait=400; return J(L);};
const KEYS=(key,code,vk,mod)=>J([{method:'Input.dispatchKeyEvent',params:{type:'rawKeyDown',key,code,windowsVirtualKeyCode:vk,nativeVirtualKeyCode:vk,modifiers:mod}},{method:'Input.dispatchKeyEvent',params:{type:'keyUp',key,code,windowsVirtualKeyCode:vk,nativeVirtualKeyCode:vk,modifiers:mod},wait:350}]);
const geo=()=>{const f=rc(fx()), t=rc(tog()), b=rc(bar()), c=rc(q('#center')), wr=rc(q('#fxWrap')), n=rc(q('#nameBox')); return {f,t,b,c,wr,n,ok:Math.abs(t.l-6-f.r)<=1&&Math.abs(b.r-10-t.r)<=1&&Math.abs(b.r-c.r)<=1&&Math.abs(b.l-c.l)<=1&&Math.abs(wr.w-f.w)<=1&&Math.abs(wr.r-f.r)<=1&&f.w>100&&Math.abs(f.t-n.t)<=0.5&&Math.abs(t.t-n.t)<=0.5};};
const mcheck=()=>{const f=fx(), h=hl(); if(!h.classList.contains('on')||!f.classList.contains('hl')) return {ok:false,why:'hl off',hc:h.className,fc:f.className};
 const txt=f.value, refs=[]; let pos=0; for(const nd of h.childNodes){ const t=nd.textContent; if(nd.nodeType===1) refs.push({s:pos,t,node:nd.firstChild}); pos+=t.length; }
 const textOk=h.textContent===txt+' '; const cs=getComputedStyle(f), fr=f.getBoundingClientRect(), hr=h.getBoundingClientRect();
 const cl=document.createElement('div'); for(let i=0;i<cs.length;i++){ const p=cs[i]; cl.style.setProperty(p,cs.getPropertyValue(p)); }
 Object.assign(cl.style,{position:'fixed',left:fr.left+'px',top:fr.top+'px',margin:'0',visibility:'hidden',pointerEvents:'none',zIndex:'-1',transform:'none'});
 cl.textContent=txt+' '; document.body.appendChild(cl); cl.scrollTop=f.scrollTop; cl.scrollLeft=f.scrollLeft;
 const tn=cl.firstChild, rg=document.createRange(), bad=[]; let n=0;
 const rr=(nd,i)=>{rg.setStart(nd,i); rg.setEnd(nd,i+1); const b=rg.getBoundingClientRect(); return {l:R1(b.left),t:R1(b.top),b:R1(b.bottom)};};
 for(const r of refs){ if(txt.slice(r.s,r.s+r.t.length)!==r.t){ if(bad.length<6) bad.push({t:r.t,at:r.s,why:'text'}); continue; }
  for(let i=0;i<r.t.length;i++){ const a=rr(r.node,i), c=rr(tn,r.s+i); n++; if(Math.abs(a.l-c.l)>1||Math.abs(a.t-c.t)>1||Math.abs(a.b-c.b)>1){ if(bad.length<6) bad.push({ch:r.t[i],at:r.s+i,hl:a,fx:c}); } } }
 const ct=fr.top+f.clientTop, cb=ct+f.clientHeight, cp={ok:0,bad:[],na:0};
 if(document.caretPositionFromPoint){ for(const r of refs){ if(!r.node) continue; rg.setStart(r.node,0); rg.setEnd(r.node,1); const b=rg.getBoundingClientRect(); if(b.top<ct-0.5||b.bottom>cb+0.5) continue;
  const p=document.caretPositionFromPoint(b.left+1,(b.top+b.bottom)/2); if(!p||p.offsetNode!==f){ cp.na++; continue; } if(p.offset===r.s) cp.ok++; else if(cp.bad.length<6) cp.bad.push({t:r.t,s:r.s,got:p.offset}); } } else cp.na=-1;
 cl.remove();
 const sbw=Math.max(0,f.offsetWidth-f.clientWidth-parseFloat(cs.borderLeftWidth)-parseFloat(cs.borderRightWidth));
 const box={dl:R1(hr.left-fr.left),dt:R1(hr.top-fr.top),dw:R1(hr.width-fr.width),dh:R1(hr.height-fr.height)};
 const boxOk=Math.abs(box.dl)<=1&&Math.abs(box.dt)<=1&&Math.abs(box.dw)<=1&&Math.abs(box.dh)<=1;
 const sync=h.scrollTop===f.scrollTop&&h.scrollLeft===f.scrollLeft; const prOk=Math.abs(parseFloat(h.style.paddingRight)-(parseFloat(cs.paddingRight)+sbw))<=0.5;
 return {ok:textOk&&n>0&&!bad.length&&boxOk&&sync&&prOk&&!cp.bad.length, refs:refs.length, n, bad, box, sync:[h.scrollTop,f.scrollTop], sbw, pr:h.style.paddingRight, prOk, cp, textOk, h:f.offsetHeight};};
"""

S1 = r"""X.switchTab(0); await pick(1,0); const f=fx(), s=st(), nb=rc(q('#nameBox')), F=rc(f), T=rc(tog()), B=rc(bar()), L=rc(q('#fbar .fx')), cs=getComputedStyle(f);
sessionStorage.setItem('fxb_s0', canon()); sessionStorage.setItem('fxb_u0', String(S.undo.length));
const r={tag:f.tagName, rows:f.rows, lh:cs.lineHeight, v:f.value, nbH:q('#nameBox').offsetHeight, tH:tog().offsetHeight, bH:bar().offsetHeight, s, nb, F, T, B, L};
return (r.tag==='TEXTAREA'&&r.rows===1&&r.lh==='17px'&&r.v==='1'&&s.h===25&&r.nbH===25&&r.tH===25&&r.bH===35&&Math.abs(F.t-nb.t)<=0.5&&Math.abs(F.h-nb.h)<=0.5&&Math.abs(T.t-nb.t)<=0.5&&Math.abs(L.t-nb.t)<=0.5&&Math.abs(L.h-nb.h)<=0.5&&Math.abs(nb.t-B.t-5)<=0.5&&Math.abs(B.b-F.b-5)<=0.5
 &&!s.open&&s.ae==='false'&&s.tx==='▾'&&s.spH&&s.oy==='hidden'&&s.ls===null&&s.sh<=s.ch&&s.ti==='수식 입력줄 펼치기 (Ctrl+Shift+U)'&&s.al==='수식 입력줄 펼치기'&&tog().getAttribute('aria-controls')==='fxIn')||J(r);"""

S2A = r"""await pick(1,0); await pick(0,0); const v=fx().value, s0=st(), end=fx().scrollHeight-fx().clientHeight;
const p1=await wheel(100), t1=fx().scrollTop, p2=await wheel(100), t2=fx().scrollTop, p3=await wheel(100), t3=fx().scrollTop, p4=await wheel(100), t4=fx().scrollTop, p5=await wheel(-100), t5=fx().scrollTop;
await pick(2,0); const v6=fx().value, t6=fx().scrollTop; await wheel(100); await wheel(100); const t7a=fx().scrollTop; await pick(0,0); const t7=fx().scrollTop;
const r={v,s0,end,p:[p1,p2,p3,p4,p5],t:[t1,t2,t3,t4,t5],v6,t6,t7a,t7,h:fx().offsetHeight};
return (v==='가\n나\n다\n라'&&s0.h===25&&!s0.open&&s0.oy==='hidden'&&s0.sh>s0.ch&&end===51&&J(r.p)===J([true,true,true,false,true])&&J(r.t)===J([17,34,51,51,34])&&v6==='하나\n둘\n셋\n넷\n다섯'&&t6===0&&t7a===34&&t7===0&&r.h===25)||J(r);"""

S2B_PRE = r"""await pick(0,0); X.focusGrid(); await w(120); window.__fxb={st:st()}; return true;"""
S2B_CDP = r"""return CLK(tog());"""
S2B = r"""const p=window.__fxb.st, s=st(), hit=window.__hit;
return (!p.open&&p.foc==='editor'&&hit==='fxTog'&&s.open&&s.ae==='true'&&s.tx==='▴'&&s.h===HT(3)&&s.oy==='auto'&&s.sh>s.ch&&!s.spH&&s.foc===p.foc&&s.ti==='수식 입력줄 접기 (Ctrl+Shift+U)'&&s.al==='수식 입력줄 접기'&&p.wh-s.wh===HT(3)-25&&s.ls===J({open:true,rows:3})&&fx().value==='가\n나\n다\n라')||J({p,s,hit});"""

S2C_PRE = r"""X.focusGrid(); await w(80); window.__fxb={st:st()}; return true;"""
S2C = r"""const p=window.__fxb.st, s=st(), hit=window.__hit;
return (p.open&&hit==='fxTog'&&!s.open&&s.ae==='false'&&s.tx==='▾'&&s.h===25&&s.oy==='hidden'&&s.spH&&s.foc===p.foc&&s.foc==='editor'&&s.ti==='수식 입력줄 펼치기 (Ctrl+Shift+U)'&&s.al==='수식 입력줄 펼치기'&&s.wh-p.wh===HT(3)-25&&s.ls===J({open:false,rows:3}))||J({p,s,hit});"""

S3 = r"""await pick(2,2); fx().focus(); await w(80);
const F='=A2+\nB2*2+\nSUM(A2:B2)+\n'+Array.from({length:40},(_,i)=>'A'+(i+2)).join(' + ')+'\n+B2';
fx().value=F; caretEnd(); fx().dispatchEvent(new Event('input')); await until(()=>hl().classList.contains('on')&&hl().querySelectorAll('span').length>=44,3000); await w(100);
const sy=async()=>{ await until(()=>hl().scrollTop===fx().scrollTop,1500); await w(60); };
fx().scrollTop=0; await sy(); const m1=mcheck();
await wheel(100); await wheel(100); const t2=fx().scrollTop; await sy(); const m2=mcheck();
tog().click(); await w(350); const o3=st(); fx().scrollTop=99999; await sy(); const m3=mcheck();
fx().scrollTop=34; await sy(); const m4=mcheck();
tog().click(); await w(350); await sy(); const m5=mcheck(); const foc=ae();
const envSb=W().offsetWidth-W().clientWidth;
KD(fx(),'Escape'); await w(300); const after={v:cellV('C3'),hl:hl().classList.contains('on'),marks:qa('#refMarks .rf').length,foc:ae(),open:isOpen()};
const r={m1,m2,m3,m4,m5,t2,o3:{h:o3.h,oy:o3.oy,open:o3.open},foc,envSb,after};
return (m1.ok&&m2.ok&&m3.ok&&m4.ok&&m5.ok&&m1.refs===44&&t2===34&&m2.sync[0]===34&&o3.open&&o3.h===HT(3)&&o3.oy==='auto'&&(envSb>0?m3.sbw>0:true)&&m5.sbw===0&&m5.h===25&&foc==='fxIn'&&after.v==null&&!after.hl&&after.marks===0&&after.foc==='editor'&&!after.open)||J(r);"""

S4A = r"""await pick(0,0); await setOpen(true); X.focusGrid(); await w(100); const s0=st(), S0=sp(), b=S0.getBoundingClientRect(), x=b.left+b.width/2, y0=b.top+b.height/2;
const PE=(t,tg,y,btns)=>tg.dispatchEvent(new PointerEvent(t,{bubbles:true,cancelable:true,composed:true,pointerId:1,pointerType:'mouse',isPrimary:true,button:0,buttons:btns,clientX:x,clientY:y}));
const mr=Math.max(1,Math.floor((innerHeight*0.5-PAD)/LH)), sum=()=>W().offsetHeight+fx().offsetHeight, sums=[sum()];
PE('pointerdown',S0,y0,1); await w(60); const mv=async(dy)=>{ PE('pointermove',window,y0+dy,1); await w(150); sums.push(sum()); return fx().offsetHeight; };
const h8=await mv(8), h9=await mv(9), h40=await mv(40), lsMid=localStorage.getItem(KEY), hm=await mv(-50), hx=await mv(2000);
PE('pointerup',window,y0+2000,0); await w(300); const up={h:fx().offsetHeight, ls:localStorage.getItem(KEY)}; sums.push(sum());
S0.dispatchEvent(new MouseEvent('dblclick',{bubbles:true,cancelable:true})); await w(300); const dbl={h:fx().offsetHeight, ls:localStorage.getItem(KEY)};
S0.focus(); await w(50); const kd=[]; for(const k of ['ArrowDown','ArrowDown','ArrowUp','Home','End','ArrowUp']){ const ev=KD(S0,k); await w(200); kd.push([k,fx().offsetHeight,ev.defaultPrevented]); sums.push(sum()); }
const focK=ae(); S0.dispatchEvent(new MouseEvent('dblclick',{bubbles:true,cancelable:true})); await w(300); const fin={h:fx().offsetHeight, ls:localStorage.getItem(KEY)}; X.focusGrid();
const sumOk=sums.every(v=>Math.abs(v-sums[0])<=1);
const r={s0:{h:s0.h,ls:s0.ls,spH:s0.spH},mr,iH:innerHeight,h8,h9,h40,lsMid,hm,hx,up,dbl,kd,focK,fin,sums};
const kWant=[['ArrowDown',HT(4),true],['ArrowDown',HT(5),true],['ArrowUp',HT(4),true],['Home',HT(1),true],['End',HT(mr),true],['ArrowUp',HT(mr-1),true]];
return (s0.h===HT(3)&&!s0.spH&&s0.ls===J({open:true,rows:3})&&h8===HT(3)&&h9===HT(4)&&h40===HT(5)&&lsMid===s0.ls&&hm===HT(1)&&hx===HT(mr)&&HT(mr)<=innerHeight*0.5&&up.h===HT(mr)&&up.ls===J({open:true,rows:mr})
 &&dbl.h===HT(3)&&dbl.ls===J({open:true,rows:3})&&J(kd)===J(kWant)&&focK==='fxSplit'&&fin.h===HT(3)&&fin.ls===J({open:true,rows:3})&&sumOk)||J(r);"""

S4B_PRE = r"""await pick(0,0); await setOpen(true); X.focusGrid(); await w(100); window.__fxb={st:st()}; return true;"""
S4B_CDP = r"""const b=sp().getBoundingClientRect(), x=b.left+b.width/2, y=b.top+b.height/2; window.__hit=(document.elementFromPoint(x,y)||{}).id||'';
return J([MS('mouseMoved',x,y),MS('mousePressed',x,y,{button:'left',buttons:1,clickCount:1}),MS('mouseMoved',x,y+10,{button:'left',buttons:1}),MS('mouseMoved',x,y+25,{button:'left',buttons:1}),MS('mouseMoved',x,y+40,{button:'left',buttons:1}),Object.assign(MS('mouseReleased',x,y+40,{button:'left',buttons:0,clickCount:1}),{wait:450})]);"""
S4B = r"""const p=window.__fxb.st, s=st(), hit=window.__hit;
return (p.h===HT(3)&&hit==='fxSplit'&&s.h===HT(5)&&s.ls===J({open:true,rows:5})&&s.open)||J({p,s,hit});"""

S4C_CDP = r"""return CLK(sp(),2);"""
S4C = r"""const s=st(), hit=window.__hit; const r={s,hit}; await setOpen(false); X.focusGrid();
return (hit==='fxSplit'&&s.h===HT(3)&&s.ls===J({open:true,rows:3})&&s.open&&!isOpen()&&fx().offsetHeight===25)||J(r);"""

S5 = r"""const ti=S.deck.sheets.findIndex(s=>s.id==='tfz'); X.switchTab(ti); await until(()=>X.sheet().id==='tfz'&&!!q('#grid td.fzr'),5000); await w(400);
const Z=N.zoom(), G=X.G, Wr=W(), mr=Math.max(1,Math.floor((innerHeight*0.5-PAD)/LH));
const wt=()=>{const b=Wr.getBoundingClientRect(); return {t:b.top+Wr.clientTop,l:b.left+Wr.clientLeft,b:b.top+Wr.clientTop+Wr.clientHeight,r:b.left+Wr.clientLeft+Wr.clientWidth};};
const td=(r,c)=>q('#grid td[data-r="'+r+'"][data-c="'+c+'"]');
const scr=async(t)=>{Wr.scrollTop=t; Wr.dispatchEvent(new Event('scroll')); await w(450);};
const dlt=(a,b)=>{ if(!a||!b) return null; const x=a.getBoundingClientRect(), y=b.getBoundingClientRect(); return [R1(x.left-y.left),R1(x.top-y.top),R1(x.right-y.right),R1(x.bottom-y.bottom)]; };
const blank=()=>{const o=wt(), x=o.l+(G.colX[2]+G.colX[3])/2*Z, last=td(G.rows-1,2), lim=Math.min(o.b-3, last?last.getBoundingClientRect().bottom-2:o.b-3), bad=[];
 for(let y=o.t+G.rowY[2]*Z+3; y<=lim; y+=23){ const e=document.elementsFromPoint(x,y).find(z=>z.tagName==='TD'); if(!e||e.dataset.r==null||e.closest('tr.vsp')) bad.push([Math.round(y-o.t), e?(e.closest('tr.vsp')?'vsp':'td?'):'none']); } return bad;};
const chk=async()=>{ const now=blank(), at=Math.round(Wr.scrollTop);
 await scr(0); X.selectCell(7,3); await w(250); const dCur=dlt(q('#curBox'),td(7,3));
 X.selectCell(0,2); await w(200); await scr(600); const f1=td(1,2), fzTop=f1?R1(f1.getBoundingClientRect().top-wt().t):null, dFz=dlt(q('#curBox'),td(0,2)), fzr=!!(f1&&f1.classList.contains('fzr'));
 await scr(Wr.scrollHeight); const end=blank(), last=td(G.rows-1,2), lastB=last?R1(wt().b-last.getBoundingClientRect().bottom):null;
 return {h:fx().offsetHeight, sum:Wr.offsetHeight+fx().offsetHeight, at, now, dCur, fzTop, dFz, fzr, end, lastB, st:Math.round(Wr.scrollTop), rows:G.rows};};
await setOpen(false); X.focusGrid(); const base=await chk();
await setOpen(true); const o3=await chk();
sp().focus(); KD(sp(),'End'); await w(500); X.focusGrid(); const om=await chk();
await scr(Wr.scrollHeight); await setOpen(false); await w(500); const back=await chk();
const near=(a,b)=>!!a&&!!b&&a.length===b.length&&a.every((v,i)=>Math.abs(v-b[i])<=1);
const cmp=(s,h)=>s.h===h&&!s.now.length&&!s.end.length&&near(s.dCur,base.dCur)&&near(s.dFz,base.dFz)&&s.fzTop!=null&&Math.abs(s.fzTop-base.fzTop)<=1&&s.fzr&&s.lastB!=null&&Math.abs(s.lastB-base.lastB)<=1&&Math.abs(s.sum-base.sum)<=1;
const fz0=base.fzTop!=null&&Math.abs(base.fzTop-G.rowY[1]*Z)<=1, virt=G.rows>300, c=[cmp(base,25),cmp(o3,HT(3)),cmp(om,HT(mr)),cmp(back,25)];
await setOpen(true); sp().dispatchEvent(new MouseEvent('dblclick',{bubbles:true,cancelable:true})); await w(300); await setOpen(false); await scr(0); X.switchTab(0); await w(400); X.focusGrid();
const tail={tab:X.sheet().id, open:isOpen(), ls:localStorage.getItem(KEY)};
return (fz0&&virt&&c.every(Boolean)&&tail.tab==='t01'&&!tail.open&&tail.ls===J({open:false,rows:3}))||J({Z,mr,fz0,virt,rowY1:G.rowY[1],c,base,o3,om,back,tail});"""

S6A = r"""await pick(1,0); X.focusGrid(); await w(100); const k='A2', c0=J(cellRaw(k)), o0=isOpen();
const e1=CSU(ED()); await w(300); const g1={open:isOpen(),pd:e1.defaultPrevented,foc:ae(),h:fx().offsetHeight}; CSU(ED()); await w(300); const g2={open:isOpen(),h:fx().offsetHeight};
fx().focus(); await w(100); const e3=CSU(fx()); await w(300); const f1={open:isOpen(),pd:e3.defaultPrevented,foc:ae()}; CSU(fx()); await w(300); const f2={open:isOpen(),foc:ae()};
KD(fx(),'Escape'); await w(250);
X.selectCell(1,0); X.startEdit('edit'); await w(150); const v0=ED().value; const e5=CSU(ED()); await w(300); const d1={open:isOpen(),pd:e5.defaultPrevented,edit:!!S.edit,v:ED().value,foc:ae()}; CSU(ED()); await w(300); const d2={open:isOpen(),edit:!!S.edit};
KD(ED(),'Escape'); await w(250);
const c1=J(cellRaw(k)), u1=!!N.effCell(cellRaw(k)).u, r={o0,g1,g2,f1,f2,v0,d1,d2,c0,c1,u1,edit:!!S.edit};
return (!o0&&g1.open&&g1.pd&&g1.foc==='editor'&&g1.h===HT(3)&&!g2.open&&g2.h===25&&f1.open&&f1.pd&&f1.foc==='fxIn'&&!f2.open&&f2.foc==='fxIn'&&d1.open&&d1.pd&&d1.edit&&d1.v===v0&&d1.foc==='editor'&&!d2.open&&d2.edit&&c1===c0&&!u1&&!S.edit)||J(r);"""

S6B_PRE = r"""await pick(1,0); X.focusGrid(); await w(120); window.__fxb={o:isOpen(),c:J(cellRaw('A2')),foc:ae(),u:S.undo.length}; return true;"""
S6B_CDP = r"""return KEYS('U','KeyU',85,10);"""
S6B = r"""const p=window.__fxb, o1=isOpen(), h1=fx().offsetHeight, c1=J(cellRaw('A2')), foc=ae(), u=S.undo.length; await setOpen(false);
return (!p.o&&p.foc==='editor'&&o1&&h1===HT(3)&&c1===p.c&&!N.effCell(cellRaw('A2')).u&&foc==='editor'&&u===p.u&&!isOpen())||J({p,o1,h1,c1,foc,u});"""

S6C_PRE = r"""await pick(1,0); X.startEdit('edit'); await w(150); window.__fxb={o:isOpen(),v:ED().value,c:J(cellRaw('A2'))}; return true;"""
S6C = r"""const p=window.__fxb, r={p,o1:isOpen(),edit:!!S.edit,v:ED().value,foc:ae()}; await setOpen(false); KD(ED(),'Escape'); await w(250); r.c1=J(cellRaw('A2')); r.edit2=!!S.edit;
return (!p.o&&r.o1&&r.edit&&r.v===p.v&&r.foc==='editor'&&r.c1===p.c&&!r.edit2&&!isOpen())||J(r);"""

S6D_PRE = r"""await pick(1,0); X.focusGrid(); await w(120); window.__fxb={o:isOpen(),c:J(cellRaw('A2')),u:!!N.effCell(cellRaw('A2')).u}; return true;"""
S6D_CDP = r"""return KEYS('u','KeyU',85,2);"""
S6D = r"""const p=window.__fxb, u1=!!N.effCell(cellRaw('A2')).u, o1=isOpen(), h1=fx().offsetHeight;
const e=KD(ED(),'U',{code:'KeyU',ctrlKey:true}); await w(300); const u2=!!N.effCell(cellRaw('A2')).u, o2=isOpen();
KD(ED(),'z',{code:'KeyZ',ctrlKey:true}); await w(350); KD(ED(),'z',{code:'KeyZ',ctrlKey:true}); await w(350); const c3=J(cellRaw('A2')), u3=!!N.effCell(cellRaw('A2')).u;
return (!p.u&&u1&&!o1&&h1===25&&e.defaultPrevented&&!u2&&!o2&&c3===p.c&&!u3)||J({p,u1,o1,h1,pd:e.defaultPrevented,u2,o2,c3,u3});"""

S6E_PRE = r"""await pick(1,0); X.startEdit('edit','편집 중 글'); await w(150); window.__fxb={o:isOpen(),c:J(cellRaw('A2'))}; return true;"""
S6E_CDP = r"""return CLK(tog());"""
S6E = r"""const p=window.__fxb, hit=window.__hit, r={p,hit,o1:isOpen(),edit:!!S.edit,v:ED().value,foc:ae(),h:fx().offsetHeight};
const f2=fx().value; tog().click(); await w(300); r.o2=isOpen(); KD(ED(),'Escape'); await w(250); r.c1=J(cellRaw('A2')); r.f2=f2;
return (!p.o&&hit==='fxTog'&&r.o1&&r.edit&&r.v==='편집 중 글'&&r.foc==='editor'&&r.h===HT(3)&&f2==='편집 중 글'&&!r.o2&&r.c1===p.c&&!S.edit)||J(r);"""

S7A = r"""const r={}, u0=S.undo.length;
await pick(4,1); fx().focus(); await w(80); caretEnd(); typeIn('첫 줄'); const a1=KD(fx(),'Enter',{altKey:true}); await w(80); typeIn('둘째 줄'); r.v1=fx().value; r.pdA=a1.defaultPrevented; r.hA=fx().offsetHeight;
const e1=KD(fx(),'Enter'); await w(400); r.pdE=e1.defaultPrevented; r.B5=cellV('B5'); r.cur1=[S.cur.r,S.cur.c]; r.foc1=ae();
await pick(4,1); r.fxB5=fx().value;
await pick(0,0); r.fx0=fx().value; fx().focus(); await w(80); caretEnd(); typeIn('마'); KD(fx(),'Enter'); await w(400); r.A1=cellV('A1'); await pick(0,0); r.fxA1=fx().value;
fx().focus(); await w(80); caretEnd(); typeIn('X'); r.mid=fx().value; const e3=KD(fx(),'Escape'); await w(300); r.pdEsc=e3.defaultPrevented; r.esc=fx().value; r.A1b=cellV('A1'); r.foc2=ae();
await pick(8,1); fx().focus(); await w(80); caretEnd(); typeIn('탭1'); KD(fx(),'Enter',{altKey:true}); await w(80); typeIn('탭2'); const e4=KD(fx(),'Tab'); await w(400); r.pdT=e4.defaultPrevented; r.B9=cellV('B9'); r.cur2=[S.cur.r,S.cur.c]; r.foc3=ae(); r.du=S.undo.length-u0;
return (r.v1==='첫 줄\n둘째 줄'&&r.pdA&&r.hA===25&&r.pdE&&r.B5==='첫 줄\n둘째 줄'&&J(r.cur1)===J([5,1])&&r.foc1==='editor'&&r.fxB5==='첫 줄\n둘째 줄'
 &&r.fx0==='가\n나\n다\n라'&&r.A1==='가\n나\n다\n라마'&&r.fxA1==='가\n나\n다\n라마'&&r.mid==='가\n나\n다\n라마X'&&r.pdEsc&&r.esc==='가\n나\n다\n라마'&&r.A1b==='가\n나\n다\n라마'&&r.foc2==='editor'
 &&r.pdT&&r.B9==='탭1\n탭2'&&J(r.cur2)===J([8,2])&&r.foc3==='editor'&&r.du===3)||J(r);"""

S7B_PRE = r"""await pick(6,1); fx().focus(); await w(100); caretEnd(); window.__fxb={u:S.undo.length,foc:ae()}; return true;"""
S7B_CDP = r"""return J([{method:'Input.insertText',params:{text:'가'}},{method:'Input.dispatchKeyEvent',params:{type:'rawKeyDown',key:'Enter',code:'Enter',windowsVirtualKeyCode:13,nativeVirtualKeyCode:13,modifiers:1}},{method:'Input.dispatchKeyEvent',params:{type:'keyUp',key:'Enter',code:'Enter',windowsVirtualKeyCode:13,nativeVirtualKeyCode:13,modifiers:1},wait:100},
{method:'Input.insertText',params:{text:'나'}},{method:'Input.dispatchKeyEvent',params:{type:'keyDown',key:'Enter',code:'Enter',windowsVirtualKeyCode:13,nativeVirtualKeyCode:13,text:'\r',unmodifiedText:'\r',modifiers:0}},{method:'Input.dispatchKeyEvent',params:{type:'keyUp',key:'Enter',code:'Enter',windowsVirtualKeyCode:13,nativeVirtualKeyCode:13,modifiers:0},wait:400}]);"""
S7B = r"""const p=window.__fxb, r={p,B7:cellV('B7'),cur:[S.cur.r,S.cur.c],foc:ae(),du:S.undo.length-p.u}; await pick(6,1); r.fx=fx().value;
return (p.foc==='fxIn'&&r.B7==='가\n나'&&J(r.cur)===J([7,1])&&r.foc==='editor'&&r.du===1&&r.fx==='가\n나')||J(r);"""

S11 = r"""const u0=+sessionStorage.getItem('fxb_u0'), s0=sessionStorage.getItem('fxb_s0'); X.focusGrid(); let k=0;
while(S.undo.length>u0&&k<40){ const b=q('#undoBtn'); if(!b||b.disabled) break; b.click(); await w(250); k++; }
const now=canon(); await until(()=>!S.dirty,10000); await w(400); const srv=await (await fetch('/api/deck/zfxbar',{cache:'no-store'})).json(); const sv=canonOf(srv.sheets||[]);
return (k===4&&S.undo.length===u0&&now===s0&&sv===s0&&!S.dirty&&cellV('A1')==='가\n나\n다\n라')||J({k,u:S.undo.length,u0,same:now===s0,srvSame:sv===s0,dirty:S.dirty,now:now.slice(0,500),s0:(s0||'').slice(0,500),sv:sv.slice(0,500)});"""

S8A = r"""await pick(0,0); X.focusGrid(); await setOpen(true); sp().dispatchEvent(new MouseEvent('dblclick',{bubbles:true,cancelable:true})); await w(300);
sp().focus(); KD(sp(),'ArrowDown'); await w(200); KD(sp(),'ArrowDown'); await w(250); X.focusGrid(); const s=st();
return (s.open&&s.h===HT(5)&&s.ls===J({open:true,rows:5}))||J(s);"""

S8B = r"""const s=st(); const r={s}; tog().click(); await w(300); r.c=st();
return (s.open&&s.ae==='true'&&s.tx==='▴'&&s.h===HT(5)&&!s.spH&&s.oy==='auto'&&s.ls===J({open:true,rows:5})&&!r.c.open&&r.c.h===25&&r.c.ls===J({open:false,rows:5}))||J(r);"""

S8C = r"""const s=st(); const r={s}; tog().click(); await w(300); r.o=st(); tog().click(); await w(300); r.c=st();
return (!s.open&&s.ae==='false'&&s.tx==='▾'&&s.h===25&&s.spH&&s.ls===J({open:false,rows:5})&&r.o.open&&r.o.h===HT(5)&&r.o.ls===J({open:true,rows:5})&&!r.c.open&&r.c.h===25)||J(r);"""

S9B = r"""await pick(2,2); fx().focus(); await w(80); const F='=A2+B2*'+Array.from({length:30},(_,i)=>'A'+(i+2)).join(' + ');
fx().value=F; caretEnd(); fx().dispatchEvent(new Event('input')); await until(()=>hl().classList.contains('on'),3000); fx().scrollTop=0; await w(250);
const side=()=>!document.body.classList.contains('noside'); const s0=side(), m0=mcheck(), g0=geo();
KD(fx(),'\\',{ctrlKey:true,code:'Backslash'}); await w(500); const s1=side(), m1=mcheck(), g1=geo(), foc1=ae();
KD(fx(),'\\',{ctrlKey:true,code:'Backslash'}); await w(500); const s2=side(), m2=mcheck(), g2=geo();
KD(fx(),'Escape'); await w(300); const v=cellV('C3');
const r={s0,s1,s2,m0,m1,m2,g0,g1,g2,foc1,v};
return (s0&&!s1&&s2&&m0.ok&&m1.ok&&m2.ok&&g0.ok&&g1.ok&&g2.ok&&g1.f.w>g0.f.w+100&&Math.abs(g2.f.w-g0.f.w)<=1&&foc1==='fxIn'&&v==null)||J(r);"""

S9A = r"""const s=st(), g0=geo(), nb=rc(q('#nameBox')), F=rc(fx()), B=rc(bar());
const r={pv:document.body.classList.contains('preview'), tag:fx().tagName, s, bH:bar().offsetHeight, g0};
r.o=await setOpen(true); r.so=st(); await setOpen(false); r.sc=st();
const ns=()=>document.body.classList.contains('noside'); r.nb0=ns(); KD(document.activeElement||document.body,'\\',{ctrlKey:true,code:'Backslash'}); await w(500); r.nb1=ns(); r.g1=geo();
KD(document.activeElement||document.body,'\\',{ctrlKey:true,code:'Backslash'}); await w(500); r.nb2=ns(); r.g2=geo();
return (r.pv&&r.tag==='TEXTAREA'&&s.h===25&&!s.open&&r.bH===35&&g0.ok&&Math.abs(nb.t-B.t-5)<=0.5&&Math.abs(B.b-F.b-5)<=0.5&&r.o&&r.so.h===HT(5)&&r.so.ae==='true'&&r.so.tx==='▴'&&r.sc.h===25
 &&r.nb0&&!r.nb1&&r.g1.ok&&Math.abs(r.g1.f.w-g0.f.w)>100&&r.nb2&&r.g2.ok&&Math.abs(r.g2.f.w-g0.f.w)<=1)||J(r);"""

S10 = r"""const en=window.I18N?I18N.effective():null, HG=/[ㄱ-ㆎ가-힣]/, tr=(s)=>window.I18N?I18N.t(s):null;
const a={t:tog().title,l:tog().getAttribute('aria-label')}; await setOpen(true); const b={t:tog().title,l:tog().getAttribute('aria-label')}; await setOpen(false);
const ta={t:tr(a.t),l:tr(a.l)}, tb={t:tr(b.t),l:tr(b.l)}, sp1=tr(sp().title);
const r={en,a,b,ta,tb,sp1};
return (en==='en'&&ta.t==='Expand formula bar (Ctrl+Shift+U)'&&ta.l==='Expand formula bar'&&tb.t==='Collapse formula bar (Ctrl+Shift+U)'&&tb.l==='Collapse formula bar'&&!!sp1&&!HG.test(ta.t+ta.l+tb.t+tb.l+sp1))||J(r);"""

S10I = r"""const t=(s)=>window.I18N?I18N.t(s):null;
return J({split:sp().title, ph:fx().placeholder, al:fx().getAttribute('aria-label'), scoped:window.I18N?I18N.scoped:null, tExpand:t('수식 입력줄 펼치기 (Ctrl+Shift+U)'), tSplit:t('끌어서 입력줄 높이 조절(줄 단위) · 두 번 눌러 3줄 · ↑ ↓ 키로도')});"""

BACK = r"""const r=(k,s)=>{ const v=sessionStorage.getItem(s); if(v==null||v==='\u0000') localStorage.removeItem(k); else localStorage.setItem(k,v); return (localStorage.getItem(k)==null?'\u0000':localStorage.getItem(k))===(v==null?'\u0000':v); };
const ok=[r('nexa-sheet-fxbar','fxb_ls0'),r('nexa-sheet-fxbar-px','fxb_px0'),r('nexa-lang','fxb_lang0')];
for(const s of ['fxb_ls0','fxb_px0','fxb_lang0','fxb_s0','fxb_u0']) sessionStorage.removeItem(s);
return ok.every(Boolean)||J(ok);"""


def step(name, js, pre=None, cdp_js=None, dump=False):
    s = {"name": name}
    if pre:
        s["pre"] = PRE + pre
    if cdp_js:
        s["cdpJs"] = PRE + cdp_js
    s["js"] = PRE + js
    if dump:
        s["dump"] = True
    return s


SHEET = "/studio/sheet.html?deck=zfxbar"
P1 = [
    step("① 한 줄 - #fxIn = textarea rows 1 · line-height 17px · 높이 25 = #nameBox 25 = #fxTog 25 · #fbar 35 · 위 끝 맞음(nameBox · fxIn · fx 글자 · 쉐브론 ±0.5) · 처음 접힘(aria-expanded false · ▾ · 띠 숨김 · overflow-y hidden · 기억 없음)", S1),
    step("② 접힘 - A1 '가\\n나\\n다\\n라' 고르면 fxIn.value 에 \\n 그대로 · 높이 25 · 휠 한 번 = 한 줄(17 · 34 · 51 · 끝에서 막지 않음 · 위로 34) · 다른 여러 줄 칸(A3)을 고르면 scrollTop 0 · 돌아와도 0", S2A),
    step("② 쉐브론 실제 누름(CDP 마우스) → 펼침 3줄(59) · aria-expanded true · ▴ · 풍선말 '접기' · overflow-y auto · 스크롤 막대 생김(scrollHeight > clientHeight) · 띠 보임 · 초점 그대로(#editor) · 격자 영역 34px 줄어듦 · 기억 {open:true,rows:3}",
         S2B, pre=S2B_PRE, cdp_js=S2B_CDP),
    step("② 쉐브론 다시 누름 → 접힘 25 · aria false · ▾ · 띠 숨김 · 초점 그대로 · 격자 34px 되돌아옴 · 기억 {open:false,rows:3}", S2C, pre=S2C_PRE, cdp_js=S2B_CDP),
    step("③ 여러 줄 수식(=A2+\\nB2*2+\\nSUM(A2:B2)+\\n긴 줄(참조 40개) \\n+B2) - #fxHl 의 참조 span 글자마다 #fxIn(같은 계산 스타일 복제) 의 같은 글자 위치와 ±1px · 거울 상자 = 입력줄 상자 · scrollTop 같음 · 보이는 참조 첫 글자에서 caretPositionFromPoint = 그 글자 자리 · 접힘 0/휠 34 · 펼침 맨 아래/34(스크롤 막대 폭만큼 거울 오른쪽 여백) · 다시 접힘 · Esc 로 C3 그대로",
         S3),
    step("④ #fxSplit 끌기(PointerEvent) - +8 = 3줄(59 그대로) · +9 = 4줄 · +40 = 5줄 · 끄는 동안 기억 안 바뀜 · -50 = 1줄 · +2000 = 화면 절반 최대 줄 · 놓으면 기억 · 두 번 누르기 3줄 · 초점 띠에 ↓↓↑ 한 줄씩 · Home 1줄 · End 최대 · ↑ 최대-1 · 격자+입력줄 높이 합 그대로", S4A),
    step("④ 실제 마우스로 띠 끌기(CDP · 3줄에서 +40px) → 5줄(93) · 기억 rows 5", S4B, pre=S4B_PRE, cdp_js=S4B_CDP),
    step("④ 실제 마우스 두 번 누름(띠) → 3줄 · 기억 rows 3 · 접기", S4C, cdp_js=S4C_CDP),
    step("⑤ 틀 고정(B3) 400행 탭 - 접힘 · 펼침 3줄 · 최대(End) · 맨 아래에서 접기 각각: 칸 D8 선택 상자 · 고정 칸 C1 선택 상자(세로 600 스크롤) 위치가 칸과 같음(기준 대비 ±1) · 고정 행 2행 위치 = rowY · fzr 선 · 지금 자리와 맨 아래로 스크롤했을 때 빈 영역(가상 스크롤 빈 줄) 없음 · 마지막 행 위치 같음 · 격자+입력줄 높이 합 같음", S5),
    step("⑥ Ctrl+Shift+U(합성 키) - 격자(#editor) · 입력줄(#fxIn) · 칸 편집 중 각각 펼침/접힘 · preventDefault · 초점 · 편집 글 그대로 · A2 밑줄(u) 안 바뀜", S6A),
    step("⑥ 실제 키 Ctrl+Shift+U(CDP) 격자에서 → 펼침 · A2 그대로 · 실행 취소 기록 안 늘어남", S6B, pre=S6B_PRE, cdp_js=S6B_CDP),
    step("⑥ 실제 키 Ctrl+Shift+U 칸 편집 중 → 펼침 · 편집 이어짐(글 그대로 · 초점 #editor) · Esc 뒤 A2 그대로", S6C, pre=S6C_PRE, cdp_js=S6B_CDP),
    step("⑥ 실제 키 Ctrl+U(Shift 없이) → A2 밑줄 켜짐 · 입력줄 그대로 / 합성 Ctrl+U 한 번 더 → 꺼짐 · Ctrl+Z 두 번 → A2 처음 그대로", S6D, pre=S6D_PRE, cdp_js=S6D_CDP),
    step("⑥ 칸 편집 중 쉐브론 실제 누름 → 펼침 · 편집 이어짐(초점 #editor · 글 그대로 · 입력줄에도 같은 글) · 접고 Esc 뒤 A2 그대로", S6E, pre=S6E_PRE, cdp_js=S6E_CDP),
    step("⑦ 입력줄(합성 키) - B5 '첫 줄' Alt+Enter '둘째 줄' Enter → 칸 값에 \\n · 아래 칸으로 · 다시 고르면 입력줄에 \\n / A1 끝에 '마' Enter → \\n 유지 / 'X' 뒤 Esc → 취소(값 · 칸 그대로 · 초점 격자) / B9 Alt+Enter 뒤 Tab → 확정 · 오른쪽 칸 · 실행 취소 기록 3", S7A),
    step("⑦ 실제 키(CDP) - B7 입력줄 '가' Alt+Enter '나' Enter → B7 = '가\\n나' · 아래 칸 · 기록 1", S7B, pre=S7B_PRE, cdp_js=S7B_CDP),
    step("⑪ 실행 취소(#undoBtn)로 처음 - 4번(⑦ 네 칸) · 덱 칸 = 처음과 같음 · 저장된 서버 사본도 같음", S11),
    step("⑧ 펼치고 3줄 → ↓↓ = 5줄 · 기억 {open:true,rows:5}", S8A),
]
P2 = [step("⑧ 새로고침 뒤 - 펼침 5줄(93) · ▴ · 띠 보임 · overflow-y auto 유지 / 접으면 기억 {open:false,rows:5}", S8B)]
P3 = [
    step("⑧ 새로고침 뒤 - 접힘 25 · ▾ · 띠 숨김 / 펼치면 기억한 5줄 · 다시 접기", S8C),
    step("⑨ 옆 패널 여닫기(Ctrl+\\) - 입력줄에 긴 수식 편집 중 패널 닫으면 입력줄 넓어짐(+100 이상) · 거울(#fxHl) 상자 · 참조 글자 위치가 새 폭에 맞음 · 입력줄 오른쪽 끝 = 쉐브론 왼쪽 - 6 · 쉐브론 = #fbar 오른쪽 - 10 · #fbar = #center 폭 · 다시 열면 처음 폭 · Esc 로 C3 그대로", S9B),
]
P4 = [step("⑨ 미리보기(?preview=engine:basic) - 입력줄 textarea · 25 · #fbar 35 · 정렬 · 펼치면 기억한 5줄 · 접기 · 옆 패널 열기/닫기(Ctrl+\\) 뒤 입력줄 · 쉐브론 · #fbar 폭이 #center 에 맞음", S9A)]
P5 = [
    step("⑩ 영어(?lang=en) - 쉐브론 title/aria-label · 띠 title 의 사전 번역(I18N.t) = 'Expand formula bar (Ctrl+Shift+U)' / 'Expand formula bar' · 펼치면 'Collapse …' · 한글 없음(도구줄 문구는 data-i18n-scope 밖 - 개발 판단 · 화면 글자는 보지 않음)", S10),
    step("  (info) 영어 - 띠 title · 입력줄 placeholder/aria-label · I18N.scoped · I18N.t 결과", S10I, dump=True),
    step("  되돌림 - localStorage nexa-sheet-fxbar · nexa-sheet-fxbar-px · nexa-lang 을 처음 값으로", BACK),
]
doc = {"base": "http://127.0.0.1:5667", "timeout": 600, "pages": [
    {"url": "/studio/#tbltest/1", "wait": 2500, "steps": [{"name": "수식 입력줄 시험 시트 만들기(zfxbar) · localStorage 맡아 두기", "js": MAKE}]},
    {"url": SHEET, "wait": 2500, "steps": P1},
    {"url": SHEET, "wait": 2500, "steps": P2},
    {"url": SHEET, "wait": 2500, "steps": P3},
    {"url": "/studio/sheet.html?preview=engine%3Abasic&title=%EC%9E%85%EB%A0%A5%EC%A4%84", "wait": 2500, "steps": P4},
    {"url": SHEET + "&lang=en", "wait": 2500, "steps": P5},
]}
out.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
print("ok", out)
