# -*- coding: utf-8 -*-
# 0.25.201 - 페이지 · 시트도 PowerPoint 형식 주고받기(19c510a · 공용 nexa-clip.js pptPaste · nativeSend · slideEls · tableObj · portableOf · markHtml) 화면 시나리오
# → <출력 경로>(기본 = 이 폴더의 clippaste_ps_test.json).
# /api/clip-paste · /api/clip-native 둘 다 fetch 바꿔치기(서버에 가지 않음 · 본문 기록). clip-native 응답 = {ok:true} - 헤드리스의 gone 이 쌓여 PPT.off 로 뒤 단계가 막히지 않게.
# 코드 사실(19c510a):
#  - 페이지 붙여넣기: bindImageIntake(capture) - #paper 안 · 글(text/plain · html) 없음 · 그림 있음 · Ctrl+Shift+V 아님 → pptPaste({png, plain:""}) → pastePpt = portableOf → pastePortable(떠 있는 개체 + 본문 표(값만)) · OBJ.select(개체)
#  - 시트 붙여넣기: 격자 초점 · 편집 아님 · 그림만(글 없음) → pptPaste → pastePpt = portableOf → pastePortable(떠 있는 그림 · 도형 + 표는 지금 칸에 값(pasteText)) · S.drawSel
#  - 개체 복사(페이지 개체 · 시트 도형): attach native → nativeSend({els: slideEls(cl.portable), marker: cl.id}) - 복사 직후 · 그림 쓰기 뒤 = 1~2번
#  - 칸 범위 복사: markHtml → <table data-nexa-clip="id"> · nativeSend els=[tableObj(...)] - 시트 = rangeItem(칸 서식 b · c · bg · al · size · 열 너비 · 행 높이) ·
#    페이지 = 값만(rows0 · 칸 120 × 28 - 칸 서식 없음). 잘라내기 = 부르지 않음
import json
import sys
from pathlib import Path

HERE = Path(__file__).parent
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "clippaste_ps_test.json"

PAGE_BLOCKS = [
    {"id": "b01", "type": "p", "runs": [{"t": "첫 문단"}]},
    {"id": "b02", "type": "p", "runs": [{"t": "둘째 문단"}]},
    {"id": "tt1", "type": "table", "cols": [50, 50], "rows": [
        {"id": "r1", "cells": [{"id": "c11", "blocks": [{"id": "q11", "type": "p", "runs": [{"t": "갑"}]}]}, {"id": "c12", "blocks": [{"id": "q12", "type": "p", "runs": [{"t": "을"}]}]}]},
        {"id": "r2", "cells": [{"id": "c21", "blocks": [{"id": "q21", "type": "p", "runs": [{"t": "병"}]}]}, {"id": "c22", "blocks": [{"id": "q22", "type": "p", "runs": [{"t": "정"}]}]}]}]},
    {"id": "b03", "type": "p", "runs": [{"t": "끝 문단"}]}]
PAGE_OBJS = [{"id": "PR", "type": "shape", "shape": "rect", "anchor": "b01", "rel": "page", "x": 30, "y": 60, "w": 50, "h": 20, "fill": "#ffeeaa",
              "line": {"c": "#333333", "w": 1}, "blocks": [{"id": "pq1", "type": "p", "runs": [{"t": "페이지 도형"}]}]},
             {"id": "PA", "type": "shape", "shape": "arrow", "anchor": "b01", "rel": "page", "x": 100, "y": 60, "w": 40, "h": 20, "line": {"c": "#C00000", "w": 2}}]
SHEET = {"id": "zcpsheet", "title": "PPT 시트", "kind": "sheet", "slides": [], "sheets": [{"id": "t01", "name": "S", "cells": {
    "A1": {"v": "머리", "b": True, "fill": "#FFFF00", "color": "#C00000"}, "B1": "둘", "A2": 1, "B2": 2},
    "drawings": [{"type": "shape", "id": "SH", "shape": "rect", "at": "E2", "w": 120, "h": 50, "fill": "#FFEEAA", "line": {"c": "#333333", "w": 1}, "text": "시트 도형"}]}]}

PPT_ELS = [
    {"type": "rect", "x": 100, "y": 120, "w": 200, "h": 80, "fill": "#336699", "text": "상자 글", "size": 18},
    {"type": "arrow", "x1": 400, "y1": 300, "x2": 600, "y2": 300, "x": 400, "y": 300, "w": 200, "h": 0, "color": "#000000", "width": 2},
    {"type": "table-obj", "x": 100, "y": 400, "w": 300, "h": 80, "cols": [{"w": 150}, {"w": 150}],
     "rows": [{"h": 40, "cells": [{"v": "가", "fill": "#C00000", "color": "#FFFFFF", "bold": True}, "나"]}, {"h": 40, "cells": ["다", "라"]}]}]
APPROX_ELS = [
    {"type": "curve", "x": 100, "y": 100, "w": 200, "h": 100, "points": [[0, 0], [100, 100], [200, 0]], "head": "end", "color": "#FF0000", "width": 2},
    {"type": "shape", "shape": "star", "x": 400, "y": 100, "w": 100, "h": 100, "fill": "#00FF00", "text": "**굵게** [[#C00000|빨강]] *기울*"}]

CM = r"""const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s); const qa=(s)=>[...document.querySelectorAll(s)]; const J=(o)=>JSON.stringify(o);
const KD=(key,o,t)=>{const ev=new KeyboardEvent('keydown',{key,bubbles:true,cancelable:true,...(o||{})});(t||document).dispatchEvent(ev);return ev;};
const CE=(type,dt,t)=>{const ev=new ClipboardEvent(type,{clipboardData:dt||new DataTransfer(),bubbles:true,cancelable:true});(t||document.activeElement||document.body).dispatchEvent(ev);return ev;};
const copyEv=async(type,t)=>{const dt=new DataTransfer();const ev=CE(type||'copy',dt,t);await w(300);return {p:dt.getData('text/plain'),h:dt.getData('text/html'),pd:ev.defaultPrevented};};
const paste=async(c,t)=>{const dt=new DataTransfer();if(c.file)dt.items.add(c.file);if(c.p!=null)dt.setData('text/plain',c.p);if(c.h)dt.setData('text/html',c.h);const ev=CE('paste',dt,t);return ev.defaultPrevented;};
const LSC=()=>JSON.parse(localStorage.getItem('nexa-clip')||'null');
const stub=()=>{if(window.__stubbed)return;window.__stubbed=1;Object.defineProperty(navigator,'clipboard',{configurable:true,value:{write:async()=>{},writeText:async()=>{},read:async()=>[],readText:async()=>''}});};
// 두 길 모두 바꿔치기 - __CP(clip-paste 본문) · __CN(clip-native 기록 {t, b}) · __RESP(clip-paste 응답)
const tap=()=>{if(window.__CP)return;window.__CP=[];window.__CN=[];window.__RESP={ok:false,reason:'none'};const f0=window.fetch.bind(window);window.fetch=async(u,o)=>{const s=String(u);
  const body=()=>{try{return JSON.parse((o||{}).body||'null');}catch(e){return null;}};
  if(s.includes('/api/clip-paste')){const b=body();window.__CP.push(b);const r=typeof window.__RESP==='function'?window.__RESP(b):window.__RESP;return new Response(JSON.stringify(r),{status:200,headers:{'Content-Type':'application/json'}});}
  if(s.includes('/api/clip-native')){window.__CN.push({t:Date.now(),b:body()});return new Response(JSON.stringify({ok:true,bytes:1,format:'x'}),{status:200,headers:{'Content-Type':'application/json'}});}
  return f0(u,o);};};
const CN=()=>window.__CN||[];
const hex=async(u8)=>[...new Uint8Array(await crypto.subtle.digest('SHA-256',u8))].map(x=>x.toString(16).padStart(2,'0')).join('');
const pngBytes=async(color,tail)=>{const c=document.createElement('canvas');c.width=40;c.height=30;const g=c.getContext('2d');g.fillStyle=color||'#c33';g.fillRect(0,0,40,30);
  const b=await new Promise(r=>c.toBlob(r,'image/png')); let u=new Uint8Array(await b.arrayBuffer()); if(tail){const t=new Uint8Array(u.length+tail);t.set(u);for(let i=0;i<tail;i++)t[u.length+i]=i&255;u=t;} return u;};
const fileOf=(u8)=>new File([u8],'clip.png',{type:'image/png'});
const toastT=()=>(q('#toast')||q('.toast')||{}).textContent||'';
// 한 복사의 clip-native 호출 = 1~2번 · 같은 marker · 같은 els
const oneCopy=(cs)=>cs.length>=1&&cs.length<=2&&cs.every(c=>c.b&&c.b.marker===cs[0].b.marker&&J(c.b.els)===J(cs[0].b.els));
const settleCN=async(ms)=>{await w(ms||4000);};
const srcN=(o)=>(J(o).match(/"src"/g)||[]).length;
stub(); tap();
const PPT=""" + json.dumps(PPT_ELS, ensure_ascii=False) + ", APX=" + json.dumps(APPROX_ELS, ensure_ascii=False) + r""";
"""

PG = CM + r"""const E=window.NexaPageEditor; await until(()=>window.NexaPageEditor&&NexaPageEditor.S&&NexaPageEditor.S.deck&&q('.pg-obj[data-id="PR"]'),15000);
const S=E.S; const O=()=>S.deck.objects||[]; const B=()=>S.deck.blocks||[]; const oe=(id)=>q('.pg-obj[data-id="'+id+'"]');
const down=async(el,o)=>{const r=el.getBoundingClientRect();el.dispatchEvent(new PointerEvent('pointerdown',{bubbles:true,cancelable:true,button:0,clientX:r.left+Math.min(6,r.width/2),clientY:r.top+r.height/2,...(o||{})}));window.dispatchEvent(new PointerEvent('pointerup',{}));await w(200);};
const esc=async()=>{KD('Escape',{},document.body);await w(150);};
const caretIn=async(bid,off)=>{E.ed.focus();E.ed.select({id:bid,off:off||0});await w(200);};
const runsT=(b)=>(b.runs||[]).map(r=>r.t||'').join(''); const tables=()=>B().filter(b=>b.type==='table'); const cellT=(c)=>(c.blocks||[]).map(runsT).join('\n'); const grid=(t)=>t.rows.map(r=>r.cells.map(cellT));
const undo=async(k)=>{for(let i=0;i<(k||1);i++){E.undo();await w(300);}};
const selN=()=>qa('.pg-obj.nx-sel').length; const objT=(o)=>(o.blocks||[]).map(runsT).join('\n');
"""

SH = CM + r"""await until(()=>window.NexaSheet&&NexaSheet.S&&NexaSheet.S.deck&&q('#draws .drw[data-did="SH"]'),15000);
const N=NexaSheet,X=N.x,S=N.S; const sh=()=>X.sheet(); const DR=()=>sh().drawings||[]; const DID=()=>DR().map((d,i)=>X.drawId(d,i)); const de=(id)=>q('#draws .drw[data-did="'+id+'"]');
const cv=(k)=>{const c=sh().cells[k];return c&&typeof c==='object'?c.v:c;}; const ED=()=>X.ED();
const focusG=async(r,c)=>{ED().focus();KD('Escape',{},ED());await w(100);X.selectCell(r,c);ED().focus();await w(150);};
const down=async(el,o)=>{const r=el.getBoundingClientRect();el.dispatchEvent(new PointerEvent('pointerdown',{bubbles:true,cancelable:true,button:0,clientX:r.left+Math.min(6,r.width/2),clientY:r.top+r.height/2,...(o||{})}));window.dispatchEvent(new PointerEvent('pointerup',{}));await w(250);};
const undo=async(k)=>{for(let i=0;i<(k||1);i++){const b=q('#undoBtn');if(b&&!b.disabled)b.click();await w(300);}};
const newDr=(before)=>DR().filter((d,i)=>!before.includes(X.drawId(d,i)));
"""

setup = r"""const put=async(id,d)=>(await fetch('/api/deck/'+id,{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)})).status;
const tp=await (await fetch('/api/deck/zzcmpage')).json(); const page={...tp,id:'zcppage',title:'PPT 페이지',blocks:""" + json.dumps(PAGE_BLOCKS, ensure_ascii=False) + r""",objects:""" + json.dumps(PAGE_OBJS, ensure_ascii=False) + r"""}; delete page.version;
const a=await put('zcppage',page); const b=await put('zcpsheet',""" + json.dumps(SHEET, ensure_ascii=False) + r""");
sessionStorage.clear(); localStorage.removeItem('nexa-clip'); localStorage.removeItem('nexa-clipNative');
return (a===200&&b===200)||JSON.stringify({a,b});"""


def st(name, js, pre="", **kw):
    return {"name": name, "js": pre + js, "timeout": 60000, **kw}


page = [
    st("a① 페이지 본문 커서(b02)에서 image/png File paste → /api/clip-paste 한 번 · png = IEND 까지의 sha256(끝에 덧붙인 바이트 무시) · text 없음 / 응답 {ok:true, els:[rect(글) · arrow · table-obj]} → 떠 있는 개체 2(사각형 + 글 '상자 글' · 화살표) + 본문 표 1(값 가 · 나 / 다 · 라) · 개체 2개 선택 · 실행 취소 한 번에 모두 사라짐", r"""
await esc(); await caretIn('b02',0); const core=await pngBytes('#c33'), full=await pngBytes('#c33',21); const h=await hex(core); window.__CP.length=0; window.__RESP={ok:true,els:PPT,skipped:[]};
const o0=O().map(o=>o.id), t0=tables().map(t=>t.id); const pd=await paste({file:fileOf(full)},document.activeElement); await until(()=>O().length>=o0.length+2&&tables().length>t0.length,8000); await w(400);
const no=O().filter(o=>!o0.includes(o.id)), nt=tables().filter(t=>!t0.includes(t.id)); const c0=window.__CP[0]||{}; const sl=selN();
const r=no.find(o=>o.shape==='rect'), a=no.find(o=>o.shape==='arrow'); const g=nt[0]?grid(nt[0]):null;
const ok=pd&&window.__CP.length===1&&c0.png===h&&!('text' in c0)&&c0.deck==='zcppage'&&no.length===2&&!!r&&objT(r)==='상자 글'&&r.fill==='#336699'&&!!a&&nt.length===1&&J(g)===J([['가','나'],['다','라']])&&sl===2;
sessionStorage.setItem('ps_a1',J({no,g}));
await undo(1); const back=O().length===o0.length&&tables().length===t0.length;
return (ok&&back)||J({pd,n:window.__CP.length,png:c0.png===h,no:no.map(o=>({shape:o.shape,t:objT(o),fill:o.fill,line:o.line})),g,sl,back});"""),
    st("a①' 덤프 - 페이지에 들어간 개체 · 표(mm 좌표 · 선 · 칸 서식 버려짐 여부)", r"""return 'a1='+sessionStorage.getItem('ps_a1');""", PG, dump=True),
    st("a② 응답 {ok:false, reason:'none'} → 그림(전과 같음 - 본문 그림 하나) · 개체 · 표 늘지 않음 · 실행 취소", r"""
await esc(); await caretIn('b02',0); window.__CP.length=0; window.__RESP={ok:false,reason:'none'}; const s0=srcN(S.deck), o0=O().length, t0=tables().length;
await paste({file:fileOf(await pngBytes('#3c3'))},document.activeElement); await until(()=>srcN(S.deck)>s0,8000); await w(300); const s1=srcN(S.deck), n=window.__CP.length;
const ok=n===1&&s1===s0+1&&O().length===o0&&tables().length===t0; await undo(1);
return ok||J({n,s0,s1,o:O().length-o0,t:tables().length-t0});"""),
    st("a③ 근사 규칙 - 응답 [꺾은선(점 3 · 끝 화살) · 도형 star(글 '**굵게** [[#C00000|빨강]] *기울*')] → 선 조각 2(line · arrow) + 사각형 1(글 표기 벗김 '굵게 빨강 기울') · 알림 '꺾은선 → 선 조각 · 도형 모양 → 사각형' · 실행 취소", r"""
await esc(); await caretIn('b02',0); window.__CP.length=0; window.__RESP={ok:true,els:APX,skipped:[]}; const o0=O().map(o=>o.id);
await paste({file:fileOf(await pngBytes('#33c'))},document.activeElement); await until(()=>O().length>=o0.length+3,8000); await w(300); const t=toastT();
const no=O().filter(o=>!o0.includes(o.id)); sessionStorage.setItem('ps_apx_page',J({toast:t,objs:no.map(o=>({shape:o.shape,x:o.x,y:o.y,w:o.w,h:o.h,flip:o.flip,head:o.head,line:o.line,fill:o.fill,text:objT(o)}))}));
const shapes=no.map(o=>o.shape).sort(); const rc=no.find(o=>o.shape==='rect');
const ok=J(shapes)===J(['arrow','line','rect'])&&rc&&objT(rc)==='굵게 빨강 기울'&&rc.fill==='#00FF00'&&/꺾은선 → 선 조각/.test(t)&&/도형 모양 → 사각형/.test(t); await undo(1);
return ok||sessionStorage.getItem('ps_apx_page');"""),
    st("c① 페이지 개체 PR(사각형 + 글) + PA(화살표) 함께 복사 → /api/clip-native 1~2번(같은 marker · 같은 els) · marker = localStorage nexa-clip 의 id · els = 슬라이드 요소 꼴 [rect(x,y,w,h · fill · stroke · text) · arrow(x1..y2 · color · width · head)]", r"""
await esc(); await down(oe('PR')); await down(oe('PA'),{shiftKey:true}); window.__CN.length=0; const c=await copyEv(); const rec=LSC()||{}; await settleCN(4000); const cs=CN(); const els=(cs[0]&&cs[0].b&&cs[0].b.els)||[];
const r=els.find(e=>e.type==='rect'), a=els.find(e=>e.type==='arrow');
const okR=r&&['x','y','w','h'].every(k=>typeof r[k]==='number')&&/^#ffeeaa$/i.test(r.fill||'')&&!!r.stroke&&r.text==='페이지 도형';
const okA=a&&['x1','y1','x2','y2'].every(k=>typeof a[k]==='number')&&a.head==='end'&&/^#C00000$/i.test(a.color||'');
sessionStorage.setItem('ps_c1',J(els)); await esc();
return (c.pd&&oneCopy(cs)&&cs[0].b.marker===rec.id&&cs[0].b.deck==='zcppage'&&els.length===2&&okR&&okA)||J({pd:c.pd,n:cs.length,mk:cs[0]&&cs[0].b.marker,rid:rec.id,els});"""),
    st("c①' 덤프 - 페이지 개체 → 슬라이드 요소(mm → px 바꿈 확인용)", r"""return 'els='+sessionStorage.getItem('ps_c1');""", PG, dump=True),
    st("d① 페이지 본문 표(tt1) 칸 2×2 복사 → HTML 에 <table data-nexa-clip=\"id\"> · clip-native 1~2번 · marker = 그 id · els=[table-obj 2×2 값 갑 · 을 / 병 · 정](페이지는 칸 서식 없이 값만) / 잘라내기 → clip-native 안 부름 · 실행 취소", r"""
await esc(); await caretIn('b01',0); window.__CN.length=0; S.csel={tid:'tt1',ids:['c11','c12','c21','c22'],a:'c11'}; const c=await copyEv(); S.csel=null; await settleCN(4000); const cs=CN();
const m=(c.h.match(/<table[^>]*data-nexa-clip="([a-z0-9]+)"/)||[])[1]; const e0=(cs[0]&&cs[0].b&&cs[0].b.els||[])[0]||{}; const vals=(e0.rows||[]).map(r=>(r.cells||[]).map(x=>x&&typeof x==='object'?x.v:x));
const ok1=c.pd&&!!m&&oneCopy(cs)&&cs[0].b.marker===m&&e0.type==='table-obj'&&J(vals)===J([['갑','을'],['병','정']]);
window.__CN.length=0; await caretIn('b01',0); S.csel={tid:'tt1',ids:['c11'],a:'c11'}; const x=await copyEv('cut'); S.csel=null; await settleCN(3000); const n2=CN().length; await undo(1);
return (ok1&&x.pd&&n2===0)||J({pd:c.pd,h:c.h.slice(0,120),m,n:cs.length,mk:cs[0]&&cs[0].b.marker,e0,cutPd:x.pd,n2});"""),
]

sheet = [
    st("b① 시트 셀 B5 초점에서 image/png paste → /api/clip-paste 한 번(png 해시) / 응답 [rect(글) · arrow · table-obj] → 떠 있는 도형 2(사각형 + 글 · 화살표) · 선택 2 · 표는 셀 값 B5:C6(가 · 나 / 다 · 라) · 실행 취소로 돌아감", r"""
await focusG(4,1); const u=await pngBytes('#c33'); const h=await hex(u); window.__CP.length=0; window.__RESP={ok:true,els:PPT,skipped:[]}; const d0=DID();
const pd=await paste({file:fileOf(u)},ED()); await until(()=>newDr(d0).length>=2&&cv('B5')!=null,8000); await w(400);
const nd=newDr(d0); const c0=window.__CP[0]||{}; const got=[cv('B5'),cv('C5'),cv('B6'),cv('C6')]; const sel=[...(S.drawSel||[])];
const r=nd.find(d=>d.shape==='rect'), a=nd.find(d=>d.shape==='arrow'); sessionStorage.setItem('ps_b1',J({nd,got}));
const ok=pd&&window.__CP.length===1&&c0.png===h&&c0.deck==='zcpsheet'&&nd.length===2&&r&&r.text==='상자 글'&&r.fill==='#336699'&&!!a&&J(got)===J(['가','나','다','라'])&&sel.length===2;
let k=0; while(k<4&&(newDr(d0).length||cv('B5')!=null)){await undo(1);k++;} const back=!newDr(d0).length&&cv('B5')==null;
return (ok&&back)||J({pd,n:window.__CP.length,png:c0.png===h,nd:nd.map(d=>({shape:d.shape,text:d.text,fill:d.fill})),got,sel,k,back});"""),
    st("b①' 덤프 - 시트에 들어간 도형(at · dx · dy · w · h)", r"""return 'b1='+sessionStorage.getItem('ps_b1');""", SH, dump=True),
    st("b② 응답 none → 그림 하나(전과 같음) · 실행 취소", r"""
await focusG(4,1); window.__CP.length=0; window.__RESP={ok:false,reason:'none'}; const d0=DID(); await paste({file:fileOf(await pngBytes('#3c3'))},ED()); await until(()=>newDr(d0).length>=1,8000); await w(300);
const nd=newDr(d0); const ok=window.__CP.length===1&&nd.length===1&&nd[0].type==='image'; let k=0; while(k<3&&newDr(d0).length){await undo(1);k++;}
return ok||J({n:window.__CP.length,nd:nd.map(d=>d.type)});"""),
    st("b③ 근사 규칙 - 꺾은선 + star → 선 조각 2 + 사각형(글 표기 벗김) · 알림 · 실행 취소", r"""
await focusG(9,1); window.__CP.length=0; window.__RESP={ok:true,els:APX,skipped:[]}; const d0=DID(); await paste({file:fileOf(await pngBytes('#33c'))},ED()); await until(()=>newDr(d0).length>=3,8000); await w(300);
const t=toastT(); const nd=newDr(d0); sessionStorage.setItem('ps_apx_sheet',J({toast:t,drawings:nd.map(d=>({shape:d.shape,at:d.at,dx:d.dx,dy:d.dy,w:d.w,h:d.h,flip:d.flip,head:d.head,line:d.line,fill:d.fill,text:d.text}))}));
const rc=nd.find(d=>d.shape==='rect'); const ok=J(nd.map(d=>d.shape).sort())===J(['arrow','line','rect'])&&rc&&rc.text==='굵게 빨강 기울'&&/꺾은선 → 선 조각/.test(t)&&/도형 모양 → 사각형/.test(t);
let k=0; while(k<3&&newDr(d0).length){await undo(1);k++;}
return ok||sessionStorage.getItem('ps_apx_sheet');"""),
    st("a③' · b③' 덤프 - 근사 규칙이 페이지 · 시트에서 보이는 꼴", r"""return 'page='+sessionStorage.getItem('ps_apx_page')+' sheet='+sessionStorage.getItem('ps_apx_sheet');""", SH, dump=True),
    st("c② 시트 도형 SH 복사 → clip-native 1~2번 · marker = nexa-clip id · els=[rect(x,y,w,h · fill #FFEEAA · stroke · text '시트 도형')]", r"""
await focusG(0,0); await down(de('SH')); window.__CN.length=0; const c=await copyEv('copy',ED()); const rec=LSC()||{}; await settleCN(4000); const cs=CN(); const els=(cs[0]&&cs[0].b&&cs[0].b.els)||[]; const r=els[0]||{};
sessionStorage.setItem('ps_c2',J(els)); await focusG(0,0);
return (oneCopy(cs)&&cs[0].b.marker===rec.id&&cs[0].b.deck==='zcpsheet'&&els.length===1&&r.type==='rect'&&['x','y','w','h'].every(k=>typeof r[k]==='number')&&/^#FFEEAA$/i.test(r.fill||'')&&!!r.stroke&&r.text==='시트 도형')||J({n:cs.length,mk:cs[0]&&cs[0].b.marker,rid:rec.id,els});"""),
    st("d② 시트 셀 범위 A1:B2 복사 → HTML <table data-nexa-clip=\"id\"> · clip-native 1~2번 · marker = 그 id · els=[table-obj 2×2] · A1 칸 서식(fill #FFFF00 · color #C00000 · bold) · 열 너비 · 행 높이 / 잘라내기 → 안 부름 · 실행 취소", r"""
await focusG(0,0); X.selectRange({r1:0,c1:0,r2:1,c2:1}); ED().focus(); await w(150); window.__CN.length=0; const c=await copyEv('copy',ED()); await settleCN(4000); const cs=CN();
const m=(c.h.match(/<table[^>]*data-nexa-clip="([a-z0-9]+)"/)||[])[1]; const e0=(cs[0]&&cs[0].b&&cs[0].b.els||[])[0]||{}; const a1=((e0.rows||[])[0]||{}).cells?.[0];
const vals=(e0.rows||[]).map(r=>(r.cells||[]).map(x=>x&&typeof x==='object'?x.v:x)); sessionStorage.setItem('ps_d2',J(e0));
const ok1=!!m&&oneCopy(cs)&&cs[0].b.marker===m&&e0.type==='table-obj'&&J(vals)===J([['머리','둘'],['1','2']])&&a1&&/^#FFFF00$/i.test(a1.fill||'')&&/^#C00000$/i.test(a1.color||'')&&a1.bold===true&&(e0.cols||[]).length===2&&(e0.rows||[]).every(r=>r.h>0);
window.__CN.length=0; await focusG(1,1); const x=await copyEv('cut',ED()); await settleCN(3000); const n2=CN().length; await undo(1); const back=cv('B2')===2;
return (ok1&&n2===0&&back)||J({h:c.h.slice(0,120),m,n:cs.length,mk:cs[0]&&cs[0].b.marker,e0,n2,back});"""),
    st("d②' 덤프 - 시트 범위 → table-obj", r"""return 'tbl='+sessionStorage.getItem('ps_d2');""", SH, dump=True),
]

saved = lambda pre: st("(쪽 끝) 늦춰 저장이 끝날 때까지 기다림(S.dirty 풀림 - beforeunload 경고 방지)", r"""const ok=await until(()=>!S.dirty,15000); return ok?true:'dirty 가 풀리지 않음';""", pre)  # noqa: E731

for s in page:
    if not s["js"].startswith(PG):
        s["js"] = PG + s["js"]
for s in sheet:
    if not s["js"].startswith(SH):
        s["js"] = SH + s["js"]
page.append(saved(PG))
sheet.append(saved(SH))

sc = {"base": "http://127.0.0.1:5667", "pages": [
    {"url": "/studio/#tbltest/1", "wait": 2500, "steps": [{"name": "PPT 페이지 · 시트 시험 문서 만들기(zcppage · zcpsheet)", "js": setup}]},
    {"url": "/studio/page.html?deck=zcppage", "wait": 2500, "steps": page},
    {"url": "/studio/sheet.html?deck=zcpsheet", "wait": 2500, "steps": sheet},
]}
OUT.write_text(json.dumps(sc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
print("ok", OUT)
