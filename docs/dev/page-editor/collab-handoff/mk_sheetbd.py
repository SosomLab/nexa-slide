# 시트 칸 테두리 굵기 · 색 · 선 모양(PG-194 · 개발 44f3192) → studio/tests/scenarios/sheetbd_test.json
# 공용 NexaColor.openBorder(시트 도구줄 테두리 ▾) · 왼쪽 단추(borderlast = 마지막 설정 재적용) · 저장 꼴 bd(색 글 | {t,r,b,l: 색 | {c, w, dash}}) ·
# 한 변은 소유 칸 한 곳(범위 안 칸 사이 = 위·왼쪽 칸의 b · r · 이웃 맞닿은 변 지움) · 그리기(격자 1px 고정 - 굵은 실선 inset 그림자 · 굵은 대시/점선 배경 띠 · 가는 대시 border-style) ·
# 채움 · 병합 · 틀 고정 · 눈금선 끔 · 확대 50/200% · 시트 범위 복사 → 슬라이드 표 객체 붙여넣기(굵기 · 모양 유지).
# 덱 = zsbd(시트) · zsbds(빈 슬라이드) - 이 시나리오 전용. 클립보드는 가짜(navigator.clipboard · /api/clip-* 막음 - 사용자 클립보드를 건드리지 않는다).
import json
from pathlib import Path

OUT = Path(__file__).resolve().parents[4] / "studio" / "tests" / "scenarios" / "sheetbd_test.json"

SHEET = {"id": "zsbd", "title": "시트 테두리", "kind": "sheet", "slides": [], "sheets": [{"id": "t01", "name": "S", "cells": {
    "A1": "가", "B2": "b2", "C3": "c3", "J10": {"v": "채움", "fill": "#FFFF00"}, "J11": "아래", "J12": "병합"},
    "merges": ["J12:K13"]}]}
SLIDE = {"id": "zsbds", "title": "시트 테두리 붙여넣기", "slides": [{"id": "s1", "elements": []}]}

MAKE = r"""const put=async(id,d)=>(await fetch('/api/deck/'+id,{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)})).status;
const a=await put('zsbd',%s); const b=await put('zsbds',%s);
sessionStorage.removeItem('sbd_clip'); localStorage.removeItem('nexa-clip'); localStorage.removeItem('nexa-clipNative'); localStorage.removeItem('sheetZoom-zsbd');
sessionStorage.setItem('sbd_png', localStorage.getItem('nexa-clipPng')==null?'\u0000':localStorage.getItem('nexa-clipPng')); localStorage.setItem('nexa-clipPng','0');
sessionStorage.setItem('sbd_last', localStorage.getItem('nexa-last-colors')==null?'\u0000':localStorage.getItem('nexa-last-colors'));
return (a===200&&b===200)||JSON.stringify({a,b});""" % (json.dumps(SHEET, ensure_ascii=False), json.dumps(SLIDE, ensure_ascii=False))

# 세 화면 공용 - 가짜 클립보드 · 서버 클립 길 막기
COMMON = r"""const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s); const qa=(s)=>[...document.querySelectorAll(s)]; const J=(o)=>JSON.stringify(o);
const lo=(v)=>String(v==null?'':v).toLowerCase();
const stub=()=>{if(window.__stubbed)return;window.__stubbed=1;window.__W=[];Object.defineProperty(navigator,'clipboard',{configurable:true,value:{write:async(items)=>{window.__W.push(items);},writeText:async(t)=>{window.__W.push(t);},read:async()=>[],readText:async()=>''}});
  const f0=window.fetch.bind(window); const R=(j)=>new Response(JSON.stringify(j),{status:200,headers:{'Content-Type':'application/json'}});
  window.fetch=async(u,o)=>{const s=String(u); if(/\/api\/clip-(native|sheet|file|xls|paste|png)/.test(s)){ if(/clip-native/.test(s)){ try{ (window.__CN=window.__CN||[]).push(JSON.parse((o||{}).body||'null')); }catch(e){} } return R({ok:false,reason:'stub'});} return f0(u,o);};};
stub();
const CE=(type,dt,t)=>{const ev=new ClipboardEvent(type,{clipboardData:dt||new DataTransfer(),bubbles:true,cancelable:true});(t||document.activeElement||document.body).dispatchEvent(ev);return ev;};
const copyEv=async(t)=>{const dt=new DataTransfer();const ev=CE('copy',dt,t);await w(400);return {p:dt.getData('text/plain'),h:dt.getData('text/html'),pd:ev.defaultPrevented};};
const pasteEv=async(c,t)=>{const dt=new DataTransfer();if(c.p!=null)dt.setData('text/plain',c.p);if(c.h)dt.setData('text/html',c.h);const ev=CE('paste',dt,t);await w(600);return ev.defaultPrevented;};
const KD=(key,o,t)=>{const ev=new KeyboardEvent('keydown',{key,bubbles:true,cancelable:true,...(o||{})});(t||document).dispatchEvent(ev);return ev;};
const C=()=>window.NexaColor;
"""

SH0 = COMMON + r"""await until(()=>window.NexaSheet&&NexaSheet.S&&NexaSheet.S.deck&&window.NexaColor&&window.NexaSheetBd&&q('#grid td[data-r]')&&q('#tools [data-t="borderlast"]'),15000); await w(300);
const N=NexaSheet,X=N.x,S=N.S; const sh=()=>X.sheet(); const ED=()=>X.ED();
const cell=(k)=>sh().cells[k]; const bd=(k)=>{const c=cell(k);return c&&typeof c==='object'?c.bd:undefined;};
const td=(r,c)=>q('#grid td[data-r="'+r+'"][data-c="'+c+'"]'); const cs=(r,c)=>{const t=td(r,c);return t?getComputedStyle(t):null;};
const dims=(list)=>list.map(([r,c])=>{const t=td(r,c);return t?t.offsetWidth+'x'+t.offsetHeight:null;}).join(',');
const sel=async(r1,c1,r2,c2)=>{ED().focus();KD('Escape',{},ED());await w(100);X.selectRange({r1,c1,r2:r2==null?r1:r2,c2:c2==null?c1:c2});await w(150);};
const undo=async(k)=>{for(let i=0;i<(k||1);i++){const b=q('#undoBtn');if(b&&!b.disabled)b.click();await w(300);}};
const snap=()=>J(sh().cells)+J(sh().merges||null)+J(sh().grid)+J(sh().freeze||null);
const undoTo=async(s0)=>{let k=0;while(k<8&&snap()!==s0){await undo();k++;}return k;};
const last=async(v)=>{C().setBorder(v);await w(80);q('#tools [data-t="borderlast"]').click();await w(400);};
const dlgB=()=>q('.menu.nx-border'); const dlgC=()=>q('.menu.nx-color:not(.nx-border)');
const side=(v,s)=>{if(v==null)return null;if(typeof v==='string')return v;return v[s]==null?null:v[s];};
const isW=(x,c,wd,dash)=>x&&typeof x==='object'&&lo(x.c)===lo(c)&&+x.w===wd&&(dash?x.dash===dash:!x.dash);
"""

S1 = r"""const s0=snap(); await sel(1,1);
const M=q('#tools [data-t="border"]'); if(!M) return 'no border more'; M.click(); await until(()=>dlgB(),3000); const d=dlgB(); if(!d) return 'no border dialog';
const ws=d.querySelector('select[data-nbd="w"]'), ds=d.querySelector('select[data-nbd="dash"]'), cb=d.querySelector('[data-nbd-c]'), wh=[...d.querySelectorAll('[data-nbd-w]')].map(b=>b.dataset.nbdW), sw=d.querySelectorAll('[data-nbd-w] svg').length;
const wOpts=ws?[...ws.options].map(o=>o.value):null, dOpts=ds?[...ds.options].map(o=>o.value):null;
const ok1=ws&&ds&&cb&&J(wh)===J(['all','box','inner','top','bottom','left','right','clear'])&&sw===8&&wOpts.length>=5&&J(dOpts)===J(['solid','dash','dot','none']);
ws.value='3'; ws.dispatchEvent(new Event('change',{bubbles:true})); await w(100);
cb.click(); const cOpen=await until(()=>dlgC(),3000); const nc=dlgC()&&[...dlgC().querySelectorAll('button[data-nc]')].find(b=>/^#[0-9a-f]{6}$/i.test(b.dataset.nc)); const pickV=nc&&nc.dataset.nc; if(nc){nc.click();}
const back=await until(()=>dlgB()&&!dlgC(),3000); const d2=dlgB(); const cb2=d2&&d2.querySelector('[data-nbd-c]'); const bg=cb2&&getComputedStyle(cb2).backgroundColor; const w2=d2&&d2.querySelector('select[data-nbd="w"]').value;
const hx=(c)=>{const m=String(c).match(/\d+/g);return m?'#'+m.slice(0,3).map(x=>(+x).toString(16).padStart(2,'0')).join(''):c;};
if(C().busy&&C().busy()) C().close(); await w(150); const gone=!dlgB(); const same=snap()===s0;
return (ok1&&!!cOpen&&!!pickV&&!!back&&lo(hx(bg))===lo(pickV)&&w2==='3'&&gone&&same)||J({ok1,wh,sw,wOpts,dOpts,cOpen:!!cOpen,pickV,back:!!back,bg,w2,gone,same});"""

S2 = r"""const s0=snap(); await sel(1,1,2,2); const P=[[1,1],[1,2],[2,1],[2,2]], d0=dims(P);
C().setBorder({where:'all',w:2,c:'#FF0000',dash:'solid'}); await w(80); q('#tools [data-t="border"]').click(); await until(()=>dlgB(),3000); const b=dlgB()&&dlgB().querySelector('[data-nbd-w="all"]'); if(!b) return 'no all button'; b.click(); await w(500);
const B2=bd('B2'),C2=bd('C2'),B3=bd('B3'),C3=bd('C3'), d1=dims(P), K=(v)=>v&&typeof v==='object'?Object.keys(v).sort().join(''):String(v);
const R=(v,ks)=>ks.split('').every(s=>isW(v&&v[s],'#ff0000',2));
const okBd=K(B2)==='blrt'&&R(B2,'tlrb')&&K(C2)==='brt'&&R(C2,'trb')&&K(B3)==='blr'&&R(B3,'lrb')&&K(C3)==='br'&&R(C3,'rb');
const sB2=cs(1,1).boxShadow, sC3=cs(2,2).boxShadow; const okDraw=/inset/.test(sB2)&&/inset/.test(sC3)&&d1===d0;
await undo(); const back=snap()===s0;
return (okBd&&okDraw&&back)||J({B2,C2,B3,C3,d0,d1,sB2,sC3,back});"""

S3 = r"""const s0=snap(); await sel(4,4,5,5); const P=[[4,4],[5,5]], d0=dims(P);
q('#tools [data-t="borderlast"]').click(); await w(400); const E5=bd('E5'),F6=bd('F6'),F5=bd('F5'),E6=bd('E6'), d1=dims(P);
const ok=isW(E5&&E5.t,'#ff0000',2)&&isW(E5&&E5.r,'#ff0000',2)&&isW(E5&&E5.b,'#ff0000',2)&&isW(E5&&E5.l,'#ff0000',2)&&F6&&!F6.t&&!F6.l&&isW(F6.r,'#ff0000',2)&&isW(F6.b,'#ff0000',2)&&F5&&!F5.l&&E6&&!E6.t&&/inset/.test(cs(4,4).boxShadow)&&d1===d0;
await undo(); const back=snap()===s0;
return (ok&&back)||J({E5,F5,E6,F6,d0,d1,back,last:C().lastPick('tborder')});"""

S4 = r"""const s0=snap(); const P=[[1,7],[3,7],[5,7],[0,0]], d0=dims(P);
await sel(1,7); await last({where:'all',w:2,c:'#0000FF',dash:'dash'}); const H2=bd('H2');
await sel(3,7); await last({where:'all',w:0.75,c:'#0000FF',dash:'dash'}); const H4=bd('H4');
await sel(5,7); await last({where:'all',w:0.75,c:'#0000FF',dash:'dot'}); const H6=bd('H6');
await sel(0,0); await last({where:'all',w:1.5,c:'#00B050',dash:'dot'}); const A1=bd('A1'); const d1=dims(P);
const okBd=['t','r','b','l'].every(s=>isW(H2&&H2[s],'#0000ff',2,'dash')&&isW(H4&&H4[s],'#0000ff',0.75,'dash')&&isW(H6&&H6[s],'#0000ff',0.75,'dot')&&isW(A1&&A1[s],'#00b050',1.5,'dot'));
const h2=cs(1,7), h4=cs(3,7), h6=cs(5,7), a1=cs(0,0);
const v={h2:{img:h2.backgroundImage.slice(0,80),bb:h2.borderBottomColor,bw:h2.borderBottomWidth},h4:{bs:h4.borderBottomStyle,rs:h4.borderRightStyle,bw:h4.borderBottomWidth},h6:{bs:h6.borderBottomStyle,rs:h6.borderRightStyle},a1:{img:a1.backgroundImage.slice(0,80),bb:a1.borderBottomColor,n:(a1.backgroundImage.match(/repeating-linear-gradient/g)||[]).length}};
const okDraw=/repeating-linear-gradient/.test(v.h2.img)&&/rgba\(0, 0, 0, 0\)|transparent/.test(v.h2.bb)&&v.h2.bw==='1px'&&v.h4.bs==='dashed'&&v.h4.rs==='dashed'&&v.h4.bw==='1px'&&v.h6.bs==='dotted'&&v.h6.rs==='dotted'&&v.a1.n===4&&d1===d0;
const k=await undoTo(s0); const back=snap()===s0;
return (okBd&&okDraw&&k===4&&back)||J({H2,H4,H6,A1,v,d0,d1,k,back});"""

S5 = r"""const s0=snap(); await sel(4,1); await last({where:'bottom',w:0.75,c:'#FF0000',dash:'solid'}); const b5a=J(bd('B5'));
await sel(5,1); await last({where:'top',w:0.75,c:'#00B050',dash:'solid'}); const B5=bd('B5'), B6=bd('B6'); const bc=cs(4,1).borderBottomColor;
const ok=lo(b5a)===lo(J({b:'#ff0000'}))&&B5==null&&B6&&typeof B6==='object'&&J(Object.keys(B6))==='["t"]'&&lo(B6.t)==='#00b050'&&bc==='rgb(0, 176, 80)';
const k=await undoTo(s0); const back=snap()===s0;
return (ok&&k===2&&back)||J({b5a,B5,B6,bc,k,back});"""

S6 = r"""const s0=snap(); await sel(7,3); await last({where:'all',w:1,c:'#00B050',dash:'solid'}); const D8=bd('D8');
await sel(7,5); await last({where:'all',w:0.5,c:'',dash:'solid'}); const F8=bd('F8');
await sel(7,7); await last({where:'all',w:0.75,c:'#00B050',dash:'solid'}); const H8=bd('H8');
const four=(v,f)=>v&&typeof v==='object'&&['t','r','b','l'].every(s=>f(v[s]));
const ok=four(D8,x=>isW(x,'#00b050',1))&&four(F8,x=>x&&typeof x==='object'&&+x.w===0.5&&!x.dash)&&typeof H8==='string'&&lo(H8)==='#00b050';
const k=await undoTo(s0); const back=snap()===s0;
return (ok&&back)||J({D8,F8,H8,k,back});"""

# 7 - 채움 칸(J10) · 병합 칸(J12:K13) 위에 굵은 테두리 → 같은 열 이웃 칸(J11 · 테두리 없음)과 폭이 같고 inset 그림자가 있다 · 눈금선 끔 · 틀 고정 · 확대 50 · 200%
S7A = r"""const s0=snap(); const wJ=()=>[td(9,9).offsetWidth,td(10,9).offsetWidth,td(9,9).offsetHeight,td(8,9)?td(8,9).offsetHeight:null];
const d0=J(wJ()), m0=td(11,9)&&td(11,9).offsetWidth+'x'+td(11,9).offsetHeight;
await sel(9,9); await last({where:'all',w:3,c:'#000000',dash:'solid'}); const J10=bd('J10'); const f0=cs(9,9), f={boxShadow:f0.boxShadow,backgroundColor:f0.backgroundColor};
await sel(11,9,12,10); await last({where:'all',w:2.25,c:'#C00000',dash:'solid'}); const J12=bd('J12'), K12=bd('K12'), K13=bd('K13'); const m1=td(11,9)&&td(11,9).offsetWidth+'x'+td(11,9).offsetHeight, ms=cs(11,9)&&cs(11,9).boxShadow;
const okFill=isW(J10&&J10.b,'#000000',3)&&/inset/.test(f.boxShadow)&&f.backgroundColor==='rgb(255, 255, 0)'&&J(wJ())===d0;
const okMerge=['t','r','b','l'].every(s=>isW(J12&&J12[s],'#c00000',2.25))&&K12==null&&K13==null&&m1===m0&&/inset/.test(ms);
window.__s7=s0; return (okFill&&okMerge)||J({J10,bs:f.boxShadow,bg:f.backgroundColor,d0,d1:J(wJ()),J12,K12,K13,m0,m1,ms});"""

S7B = r"""const s0=window.__s7; const wJ=()=>J([td(9,9).offsetWidth,td(10,9).offsetWidth,td(9,9).offsetHeight,td(8,9)?td(8,9).offsetHeight:null]); const out={};
X.mutate(()=>{sh().grid=false;}); await w(400); out.grid={nogrid:q('#grid').classList.contains('nogrid'),bs:/inset/.test(cs(9,9).boxShadow),eq:td(9,9).offsetWidth===td(10,9).offsetWidth};
await undo(); X.mutate(()=>{sh().freeze='L12';}); await w(500); out.fz={bs:/inset/.test(cs(9,9).boxShadow),eq:td(9,9).offsetWidth===td(10,9).offsetWidth,sticky:cs(9,9).position,mbs:/inset/.test((cs(11,9)||{}).boxShadow||'')};
await undo(); await w(200);
for(const z of [0.5,2]){N.setZoom(z); await w(500); out['z'+z]={z:N.zoom(),bs:/inset/.test(cs(9,9).boxShadow),eq:td(9,9).offsetWidth===td(10,9).offsetWidth,eh:td(9,9).offsetHeight===td(10,9).offsetHeight};}
N.setZoom(1); await w(400); localStorage.removeItem('sheetZoom-zsbd');
const ok=out.grid.nogrid&&out.grid.bs&&out.grid.eq&&out.fz.bs&&out.fz.eq&&out.fz.mbs&&out['z0.5'].z===0.5&&out['z0.5'].bs&&out['z0.5'].eq&&out.z2.z===2&&out.z2.bs&&out.z2.eq;
const k=await undoTo(s0); const back=snap()===s0;
return (ok&&back)||J({out,k,back});"""

# 8 - 시트 범위 복사 → 공용 모형 칸 bd({c, w(px), dash}) · HTML 'Wpt dashed' → 슬라이드에 붙여넣기 → 표 객체 칸 bd 에 굵기(px) · dash(0.26.11 PG-134 ⑤ ⑥ - 전에는 borders [r, c, 변, 색, px, dash] · 칸 bd = { 변: [색, px, dash] })
S8 = r"""const s0=snap(); await sel(1,1,2,2); await last({where:'all',w:2.25,c:'#FF0000',dash:'dash'}); const B2=bd('B2');
window.__CN=[]; await sel(1,1,2,2); ED().focus(); await w(100); const c=await copyEv(ED()); await until(()=>(window.__CN||[]).length,4000);
const nb=(window.__CN||[])[0], el=nb&&(nb.els||[])[0]; const cbd=(t)=>{const o=[];((t&&t.rows)||[]).forEach((r,i)=>((r&&r.cells)||[]).forEach((x,j)=>{if(x&&typeof x==='object'&&x.bd) for(const k of Object.keys(x.bd)) o.push([i,j,k,...x.bd[k]]);}));return o;}; const bs=cbd(el);
sessionStorage.setItem('sbd_clip',J({c:{p:c.p,h:c.h}}));
const okPort=el&&el.type==='table-obj'&&!('borders' in el)&&bs.length>=12&&bs.every(b=>lo(b[3])==='#ff0000'&&+b[4]===3&&b[5]==='dash');
const tds=(c.h.match(/<td[^>]*>/g)||[]).length, okHtml=tds===4&&(c.h.match(/2\.25pt dashed #ff0000/gi)||[]).length===12;
const k=await undoTo(s0); const back=snap()===s0;
return (c.pd&&okPort&&okHtml&&back)||J({pd:c.pd,B2,okPort,okHtml,tds,native:el?{type:el.type,cbd:bs.slice(0,16),borders:el.borders}:nb,h:c.h.slice(0,600),k,back});"""

# 9 - 0.26.4 겹친 변 접기(d85c0df) - Excel 꼴 HTML(칸마다 네 변) 붙여넣기 → 위·왼쪽 칸의 b · r 만 · dot-dash = 대시
S9 = r"""const s0=snap(); const TD='border:.5pt solid #000000'; const H='<table><tr><td style="'+TD+'">1</td><td style="'+TD+'">2</td></tr><tr><td style="'+TD+'">3</td><td style="'+TD+'">4</td></tr></table>';
await sel(1,12); ED().focus(); await w(100); const pd=await pasteEv({p:'1\t2\n3\t4',h:H},ED()); await w(400);
const M2=bd('M2'),N2=bd('N2'),M3=bd('M3'),N3=bd('N3'); const has=(v,s)=>side(v,s)!=null;
const okFold=typeof M2==='string'&&has(N2,'t')&&has(N2,'r')&&has(N2,'b')&&!has(N2,'l')&&has(M3,'l')&&has(M3,'r')&&has(M3,'b')&&!has(M3,'t')&&has(N3,'r')&&has(N3,'b')&&!has(N3,'t')&&!has(N3,'l');
const k1=await undoTo(s0);
const H2='<table><tr><td style="border:1.0pt dot-dash #FF0000">x</td></tr></table>'; await sel(5,12); ED().focus(); await w(100); const pd2=await pasteEv({p:'x',h:H2},ED()); await w(400);
const M6=bd('M6'); const okDash=['t','r','b','l'].every(s=>{const x=side(M6,s);return x&&typeof x==='object'&&x.dash==='dash'&&lo(x.c)==='#ff0000';});
const k=await undoTo(s0); const back=snap()===s0;
return (pd&&okFold&&pd2&&okDash&&back)||J({pd,M2,N2,M3,N3,pd2,M6,k1,k,back});"""

SL0 = COMMON + r"""await until(()=>window.NexaStudioLink&&NexaStudioLink.S&&NexaStudioLink.S.deck&&q('#stage'),15000); await w(500); const S=NexaStudioLink.S; const els=()=>S.deck.slides[0].elements; const undo=async()=>{q('#undoBtn').click(); await w(400);};
"""
S8B = r"""const v=JSON.parse(sessionStorage.getItem('sbd_clip')||'null'); if(!v) return 'no copied clip';
KD('Escape',{},document.body); await w(100); const n0=els().length; const pd=await pasteEv(v.c,document.body); await until(()=>els().length>n0,6000); await w(300);
const t=els().find(e=>e.type==='table-obj')||{}; const cbd=(t)=>{const o=[];((t&&t.rows)||[]).forEach((r,i)=>((r&&r.cells)||[]).forEach((x,j)=>{if(x&&typeof x==='object'&&x.bd) for(const k of Object.keys(x.bd)) o.push([i,j,k,...x.bd[k]]);}));return o;}; const bs=cbd(t);
const thick=bs.filter(b=>lo(b[3])==='#ff0000'&&+b[4]===3&&b[5]==='dash');
const ok=pd&&t.type==='table-obj'&&!('borders' in t)&&bs.length>=12&&thick.length===bs.length;
const rows=(t.rows||[]).map(r=>(r.cells||[]).map(x=>x&&typeof x==='object'?x.v:x));
await undo(); const back=els().length===n0;
return (ok&&back)||J({pd,n:els().length,type:t.type,rows,cbd:bs.slice(0,16),borders:t.borders,back});"""

CLEAN = r"""const p=sessionStorage.getItem('sbd_png'); if(p==='\u0000'||p==null) localStorage.removeItem('nexa-clipPng'); else localStorage.setItem('nexa-clipPng',p);
const l=sessionStorage.getItem('sbd_last'); if(l==='\u0000'||l==null) localStorage.removeItem('nexa-last-colors'); else localStorage.setItem('nexa-last-colors',l);
localStorage.removeItem('nexa-clip'); sessionStorage.removeItem('sbd_clip'); await until(()=>!(window.NexaStudioLink&&NexaStudioLink.S&&NexaStudioLink.S.dirty),8000); return 'ok';"""

SH = [
    ("① 테두리 ▾ 창 - 굵기 · 색 · 모양 칸 · 견본 8 · 어디에 8(지우기 포함) · 굵기 3 으로 바꾼 뒤 색 칸 → 색 창 → 색 고르면 ▾ 창으로 돌아옴(색 칸 = 고른 색 · 굵기 3 유지) · 문서는 그대로", S1),
    ("② B2:C3 모든 변 2pt 빨강 실선(▾ 창 '모두') → B2 네 변 · C2 t r b · B3 l r b · C3 r b 만(칸 사이 = 위·왼쪽 칸의 b · r) · 칸 크기 그대로 · inset 그림자 · 실행 취소 1회", S2),
    ("③ 왼쪽 단추(borderlast) = 마지막 설정(2pt 빨강 모두) 재적용 E5:F6 · 칸 크기 그대로 · 실행 취소", S3),
    ("④ 모양 - H2 굵은 대시 2pt(배경 띠 · 테두리 투명 · 1px 유지) · H4 가는 대시 0.75(border-style dashed) · H6 점선 0.75(dotted) · A1 1.5pt 점선(1행 · A열 - 네 변 띠) · 칸 크기 그대로 · 실행 취소", S4),
    ("⑤ 이웃 변 지움 - B5 아래(빨강) 뒤 B6 위(초록) → B5.b 지워지고 B6.t 만 · 화면 B5 아래 선 = 초록 · 실행 취소 2회", S5),
    ("⑥ 얇은 실선 보존(0.26.7) - 1pt #00B050 · 0.5pt 기본 색 = 변 객체(굵기 그대로) · 0.75pt 만 색 글 하나로 접힘('#00b050') · 실행 취소", S6),
    ("⑦a 채움 칸 J10 굵은 3pt(채움 노랑 그대로 · inset) · 병합 J12:K13 2.25pt(J12 에만 · K12 · K13 없음) · 칸 폭 · 높이 그대로", S7A),
    ("⑦b 굵은 테두리 - 눈금선 끔 · 틀 고정(L12 - 고정 칸 안) · 확대 50% · 200% 에서 inset 그대로 · 같은 열 칸과 폭 같음 · 실행 취소로 원래대로", S7B),
    ("⑧a 시트 B2:C3 2.25pt 빨강 대시 → 복사 → HTML 칸 4 · 변 12 '2.25pt dashed #ff0000' · PowerPoint 표 형식(clip-native 본문 · 가짜) 표 객체 칸 bd 변 12 이상 모두 [#ff0000, 3px, dash] · borders 키 없음(0.26.11) · 실행 취소", S8),
    ("⑨ 겹친 변 접기(0.26.4) - Excel 꼴 HTML 2×2(칸마다 네 변 .5pt) 붙여넣기 M2 → M2 색 글 · N2 t r b · M3 l r b · N3 r b · 1.0pt dot-dash(Excel 쇄선) 붙여넣기 M6 → 네 변 대시 · 실행 취소", S9),
    ("  (정리) 시트 저장 기다림", "await until(()=>!S.dirty,10000); return !S.dirty||'dirty';"),
]

doc = {"base": "http://127.0.0.1:5667", "timeout": 600, "pages": [
    {"url": "/studio/#tbltest/1", "wait": 2500, "steps": [{"name": "덱 만들기 - zsbd(시트 · 채움 J10 · 병합 J12:K13) · zsbds(빈 슬라이드) · 복사 PNG 끔", "js": MAKE}]},
    {"url": "/studio/sheet.html?deck=zsbd", "wait": 3000, "steps": [{"name": n, "js": SH0 + js} for n, js in SH]},
    {"url": "/studio/#zsbds/1", "wait": 3000, "steps": [
        {"name": "⑧b 슬라이드에 붙여넣기 → 표 객체 칸 bd 변 12 이상 모두 [#FF0000, 3px, dash](굵기 · 모양 유지) · borders 키 없음(0.26.11 PG-134 ⑤ ⑥) · 실행 취소", "js": SL0 + S8B},
        {"name": "  (정리) 복사 PNG · 마지막 색 · 클립 기록 되돌림", "js": CLEAN, "dump": True}]},
]}
OUT.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
print("ok", OUT)
