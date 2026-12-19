# PG-134 ④ 첫 조각 - 슬라이드 표 테두리 종류 · 굵기 · 색(셀 모드 ▢▾ '선 모양' · '선 적용') → studio/tests/scenarios/tblborder_test.json
# 0.26.7(PG-134 ⑤ · docs/dev/border-unify-design.md): 셀 테두리 ▾ = 세 화면 공용 창(NexaColor.openBorder · .menu.nx-border) - 조작은 mk_bordercommon 과 같은 길.
#   굵기는 창에서 pt(저장은 px = pt/0.75) - line(…, wd) 의 wd 는 예전대로 px 로 적고 창에는 wd*0.75 pt 를 고른다. 창을 열 때 마지막 테두리를 기본(실선 1pt 색 '기본')으로 맞추고 ⑩ 끝에 되돌린다.
# 슬라이드 · 페이지 쪽 도우미(복사 · 붙여넣기 · 되돌리기 · 기다리기)는 clip224_ui_test 의 PG-160a · PG-160b 앞부분을 그대로 쓴다(만들 때 읽어 옴)
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
SC = ROOT / "studio" / "tests" / "scenarios"
OUT = SC / "tblborder_test.json"

src = json.loads((SC / "clip224_ui_test.json").read_text(encoding="utf-8"))
def body(prefix, cut):
    for p in src["pages"]:
        for s in p["steps"]:
            if s["name"].startswith(prefix):
                js = s["js"]; i = js.find(cut); assert i > 0, (prefix, cut); return js[:i] + "\n"
    raise SystemExit("없음 " + prefix)
SLP = body("PG-160a", "\nawait goS(1);").replace("zc24slide", "ztbd")
PGP = body("PG-160b", "\nconst c=load('TB160')")

SB = r"""
const TD=(id,r,c)=>{const el=EL(id); if(!el||!E(id)) return null; const rows=(el.rows||[]).map(x=>Array.isArray(x)?x:((x&&x.cells)||[])); const nr=rows.length, nc=Math.max(1,...rows.map(x=>x.length)); const ms=el.type==='table'?(el.merge||[]).map(m=>[+m[0],+m[1],+m[2]||1,+m[3]||1]):[]; rows.forEach((row,i)=>row.forEach((x,j)=>{if(x&&typeof x==='object'&&Array.isArray(x.span)) ms.push([i,j,+x.span[0]||1,+x.span[1]||1]);}));
 const skip=new Set(); ms.forEach(([a,b,rs,cs])=>{for(let p=0;p<rs;p++) for(let k=0;k<cs;k++) if(p||k) skip.add((a+p)+','+(b+k));}); const cells=[...E(id).querySelectorAll('.rs-cell')]; let n=0; for(let i=0;i<nr;i++) for(let j=0;j<nc;j++){ if(skip.has(i+','+j)) continue; if(i===r&&j===c) return cells[n]||null; n++; } return null;};
const CS=(td)=>{if(!td) return null; const s=getComputedStyle(td); const f=(k)=>s['border'+k+'Style']+' '+s['border'+k+'Width']; return {T:f('Top'),R:f('Right'),B:f('Bottom'),L:f('Left')};};
const pd=(el,o)=>{const r=el.getBoundingClientRect(); el.dispatchEvent(new PointerEvent('pointerdown',{bubbles:true,cancelable:true,clientX:r.left+r.width/2,clientY:r.top+r.height/2,button:0,pointerId:1,isPrimary:true,...(o||{})})); window.dispatchEvent(new PointerEvent('pointerup',{bubbles:true,pointerId:1}));};
const selRows=async(id,a,b)=>{await esc(); await down(id); await w(250); const g=(r)=>q('#ov .tgut.row[data-r="'+r+'"]'); if(!g(a)) return 'no gutter'; pd(g(a)); await w(250); if(b!=null&&b!==a){pd(g(b),{shiftKey:true}); await w(250);} return S.cell&&S.cell.id===id?S.cell.set.size:0;};
const dlgB=()=>document.querySelector('.menu.nx-border');
const openBd=async()=>{const b=q('[data-f="cbd"]'); if(!b) return false; if(window.NexaColor) NexaColor.setBorder({where:'all',w:1,c:'',dash:'solid'}); b.click(); await until(()=>dlgB(),3000); await w(150); return !!dlgB();};
const setLn=async(wd,ds)=>{const d0=dlgB(); const s=d0&&d0.querySelector('select[data-nbd="w"]'), d=d0&&d0.querySelector('select[data-nbd="dash"]'); if(!s||!d) return false; s.value=String(wd); s.dispatchEvent(new Event('change',{bubbles:true})); d.value=ds; d.dispatchEvent(new Event('change',{bubbles:true})); await w(100); return s.value===String(wd)&&d.value===ds;};
const pickCol=async(c)=>{const cb=dlgB()&&dlgB().querySelector('[data-nbd-c]'); if(!cb) return 'no color btn'; cb.click(); const ok=await until(()=>!dlgB()&&q('.nx-color [data-c="'+c+'"]'),3000); if(!ok) return 'no swatch'; await w(100); q('.nx-color [data-c="'+c+'"]').click(); const re=await until(()=>dlgB(),3000); await w(200); return !!re;};
const apply=async(wh)=>{const b=dlgB()&&dlgB().querySelector('[data-nbd-w="'+wh+'"]'); if(!b) return false; b.click(); await w(400); return !dlgB();};
const line=async(id,a,b,wd,ds,wh)=>{const n=await selRows(id,a,b); if(!(await openBd())) return {n,err:'menu'}; const sl=await setLn(+(wd*0.75).toFixed(2),ds); const ap=await apply(wh); return {n,sl,ap};};
const sides=(bs)=>{const m={}; for(const x of bs||[]) if(typeof x[0]==='number'&&typeof x[1]==='number'){const k=x[0]+','+x[1]; m[k]={s:[...String(x[2])].sort().join(''),c:x[3],w:x[4],d:x[5]||''};} return m;};
"""
SL0 = SLP + SB + "await goS(1);\n"

SETUP = r"""const put=async(id,d)=>(await fetch('/api/deck/'+id,{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)})).status;
const T2=(id,x,y,extra)=>({id,type:'table',x,y,w:400,h:120,header:false,rows:[['a','b'],['c','d']],...(extra||{})});
const sl={title:'표 테두리',slides:[
 {id:'s1',elements:[T2('e1',60,60)]},
 {id:'s2',elements:[{id:'e2',type:'table',x:60,y:60,w:480,h:180,header:false,rows:[['a','b','c'],['d','e',''],['g','h','i']],merge:[[1,1,1,2]]}]},
 {id:'s3',elements:[{id:'e3',type:'table-obj',x:60,y:60,w:400,h:120,cols:[{w:1},{w:1}],style:{gridLines:true,header:false},rows:[{cells:['a','b']},{cells:['c','d']}]},
                    {id:'e4',type:'table-obj',x:60,y:300,w:400,h:120,cols:[{w:1},{w:1}],style:{gridLines:false,header:false},rows:[{cells:[{v:'a',fill:'#FFEECC'},'b']},{cells:['c','d']}]}]},
 {id:'s4',elements:[T2('e5',60,60,{borders:[[0,0,'TBLR','#C00000',2,'dash']]})]}]};
const tp=await (await fetch('/api/deck/zzcmpage')).json(); delete tp.version;
const P=(id,t)=>({id,type:'p',runs:[{t}]});
const pg={...tp,id:'ztbdpg',title:'표 테두리 페이지',objects:[],blocks:[P('p01','첫'),P('p02','둘'),P('p03','셋'),
 {id:'tpd',type:'table',cols:[50,50],rows:[{id:'r0',cells:[{id:'c11',border:{top:{w:1.5,c:'#0000FF',dash:'dot'},bottom:{w:1.5,c:'#0000FF',dash:'dot'},left:{w:1.5,c:'#0000FF',dash:'dot'},right:{w:1.5,c:'#0000FF',dash:'dot'}},blocks:[P('qc11','점')]},{id:'c12',blocks:[P('qc12','선')]}]}]}]};
const a=await put('ztbd',sl), b=await put('ztbdpg',pg);
sessionStorage.clear(); localStorage.removeItem('nexa-clip'); localStorage.removeItem('nexa-lang');
if(localStorage.getItem('ztbd_last')==null) localStorage.setItem('ztbd_last', localStorage.getItem('nexa-last-colors')==null?'-':localStorage.getItem('nexa-last-colors'));
return a===200&&b===200||JSON.stringify({a,b});"""

SL = [
    ("① 렌더 표 2×2 를 고르고 셀 테두리 ▾(공용 창 .nx-border) → 긴 점선 · 1.5pt(= 2px) · 색 primary(창의 색 단추 → 색 창에서 고르면 테두리 창이 다시 열림) → 바깥 = 네 칸의 바깥 변만 borders [r, c, 변, primary, 2, dash] · 화면 td 바깥 변 2px dashed · 안쪽 변은 dashed 아님",
     SL0 + "const n=await selRows('e1',0,1); if(!(await openBd())) return J({n,menu:false}); const sl=await setLn(1.5,'dash'); const re=await pickCol('primary'); const ap=await apply('box');\n"
     "const m=sides(EL('e1').borders), exp={'0,0':'LT','0,1':'RT','1,0':'BL','1,1':'BR'}; const okB=Object.keys(exp).every(k=>m[k]&&m[k].s===exp[k]&&m[k].c==='primary'&&m[k].w===2&&m[k].d==='dash')&&Object.keys(m).length===4;\n"
     "const a=CS(TD('e1',0,0)), d=CS(TD('e1',1,1)); const okD=a.T==='dashed 2px'&&a.L==='dashed 2px'&&!/dashed/.test(a.R)&&!/dashed/.test(a.B)&&d.B==='dashed 2px'&&d.R==='dashed 2px'&&!/dashed/.test(d.T);\n"
     "return n===4&&sl&&re===true&&ap&&okB&&okD||J({n,sl,re,ap,m,a,d});"),
    ("② Ctrl+Z(실행 취소) 한 번 = 선 적용 전으로(borders 없음 · td 위 변 dashed 아님)",
     SL0 + "await esc(); await undo(1); await w(300); const b=EL('e1').borders, a=CS(TD('e1',0,0)); return b===undefined&&!/dashed/.test(a.T)||J({b,a});"),
    ("③ 안쪽 · 점선 · 1px = 맞닿은 변만(0,0 = R B · 0,1 = L B · 1,0 = R T · 1,1 = L T) dot · 화면 0,0 오른쪽 dotted · 위 dotted 아님",
     SL0 + "const r=await line('e1',0,1,1,'dot','inner'); const m=sides(EL('e1').borders), exp={'0,0':'BR','0,1':'BL','1,0':'RT','1,1':'LT'};\n"
     "const ok=Object.keys(exp).every(k=>m[k]&&m[k].s===exp[k]&&m[k].w===1&&m[k].d==='dot')&&Object.keys(m).length===4; const a=CS(TD('e1',0,0));\n"
     "const okD=/^dotted/.test(a.R)&&/^dotted/.test(a.B)&&!/dotted/.test(a.T); await esc(); await undo(1); return r.n===4&&ok&&okD||J({r,m,a});"),
    ("④ 합친 칸(1,1 이 가로 2칸)이 든 둘째 행을 바깥 · 긴 점선 2px = 합친 칸의 오른쪽 변(R)은 합친 칸 상자 끝 · 덮인 칸(1,2)에는 항목 없음 · 화면 합친 칸 오른쪽 dashed · 위 변은 합친 칸 T 또는 위 칸 B(0.26.8 맞닿은 변 한 줄)",
     SL0 + "await goS(2); const r=await line('e2',1,1,2,'dash','box'); const m=sides(EL('e2').borders);\n"
     "const ok=m['1,0']&&m['1,0'].s==='BLT'&&m['1,1']&&m['1,1'].s==='BRT'&&!m['1,2']&&m['1,1'].d==='dash'; const td=TD('e2',1,1), cs=CS(td), upc=CS(TD('e2',0,1))||{};\n"
     "const w2=td&&td.getBoundingClientRect().width, w0=TD('e2',1,0)&&TD('e2',1,0).getBoundingClientRect().width; const okD=td&&w2>w0*1.5&&cs.R==='dashed 2px'&&(cs.T==='dashed 2px'||upc.B==='dashed 2px'); await esc(); await undo(1); return ok&&okD||J({r,m,cs,upc,w2,w0});"),
    ("⑤ 격자를 켠 표 객체(e3)에 안쪽 · 점선 = el.borders 에 들어감(칸 bd 아님) · 화면 0,0 오른쪽 dotted",
     SL0 + "await goS(3); const r=await line('e3',0,1,1,'dot','inner'); const el=EL('e3'), m=sides(el.borders), cellBd=(el.rows||[]).some(x=>((x&&x.cells)||x||[]).some(c=>c&&typeof c==='object'&&c.bd));\n"
     "const a=CS(TD('e3',0,0)); const ok=m['0,0']&&m['0,0'].s==='BR'&&m['0,0'].d==='dot'&&!cellBd&&/^dotted/.test(a.R); await esc(); await undo(1); return ok||J({r,m,cellBd,a});"),
    ("⑥ 격자를 끈 표 객체(e4)에 모두 · 점선 1px = 칸 bd 네 변 [색, 1, dot] · 0,0 칸 채움 #FFEECC 그대로 · 화면 네 변 dotted",
     SL0 + "await goS(3); const r=await line('e4',0,1,1,'dot','all'); const el=EL('e4'), c00=el.rows[0].cells[0], c11=el.rows[1].cells[1];\n"
     "const four=(c)=>c&&c.bd&&['T','B','L','R'].every(k=>Array.isArray(c.bd[k])&&c.bd[k][1]===1&&c.bd[k][2]==='dot'); const a=CS(TD('e4',0,0));\n"
     "const ok=four(c00)&&four(c11)&&c00.fill==='#FFEECC'&&!el.borders&&['T','R','B','L'].every(k=>/^dotted/.test(a[k])); await esc(); await undo(1); return ok||J({r,c00,c11,b:el.borders,a});"),
    ("⑦ 창의 '지우기'(어디에) = 고른 칸의 칸 수준 설정(borders 항목)이 없어짐 - 표 기본 선으로 · 실행 취소 2회로 처음",
     SL0 + "await line('e1',0,1,2,'dash','box'); const b0=(EL('e1').borders||[]).length; await selRows('e1',0,1); const o1=await openBd(); const ap=await apply('clear'); const b1=EL('e1').borders;\n"
     "await esc(); await undo(2); await w(200); const b2=EL('e1').borders; return b0===4&&o1&&ap&&b1===undefined&&b2===undefined||J({b0,o1,ap,b1,b2});"),
    ("⑨ 내보낸 PPTX - 1장(렌더 표 바깥 긴 점선 2px) 칸 선 a:prstDash = dash · 3장(표 객체 모두 점선) = sysDot · 실선 칸은 solid",
     SL0 + "await line('e1',0,1,2,'dash','box'); await goS(3); await line('e4',0,1,1,'dot','all'); await esc(); await w(1500); await until(()=>!S.dirty,10000); await w(500);\n"
     "const ex=await (await fetch('/api/export/ztbd',{method:'POST'})).json(); if(!ex.url) return J({ex}); const buf=new Uint8Array(await (await fetch(ex.url)).arrayBuffer());\n"
     "const dv=new DataView(buf.buffer); const files={}; let p=0; while(p+30<buf.length&&dv.getUint32(p,true)===0x04034b50){ const m=dv.getUint16(p+8,true), cs=dv.getUint32(p+18,true), nl=dv.getUint16(p+26,true), xl=dv.getUint16(p+28,true); const nm=new TextDecoder().decode(buf.slice(p+30,p+30+nl)); const st=p+30+nl+xl; files[nm]={m,d:buf.slice(st,st+cs)}; p=st+cs; }\n"
     "const txt=async(n)=>{const f=files[n]; if(!f) return ''; if(f.m===0) return new TextDecoder().decode(f.d); const s=new Blob([f.d]).stream().pipeThrough(new DecompressionStream('deflate-raw')); return await new Response(s).text();};\n"
     "const s1=await txt('ppt/slides/slide1.xml'), s3=await txt('ppt/slides/slide3.xml'); const n=(s,v)=>(s.match(new RegExp('<a:prstDash val=\"'+v+'\"','g'))||[]).length;\n"
     "const r={d1:n(s1,'dash'),o1:n(s1,'sysDot'),s1:n(s1,'solid'),d3:n(s3,'dash'),o3:n(s3,'sysDot'),files:Object.keys(files).length};\n"
     "await goS(1); await esc(); await undo(2); return r.d1===8&&r.o1===0&&r.o3>=16&&r.d3===0||J(r);"),
    ("⑧a 슬라이드 넷째 장 렌더 표(0,0 칸 네 변 긴 점선 #C00000 2px) 개체 복사 → 공용 모형 칸 bd 의 dash = dash",
     SL0 + "await goS(4); await esc(); await downC('e5'); const c=await copyEv(); keep('TBD',c); const r=LSC()||{}; await esc(); const it=(r.portable||[])[0]||{}; const bd=(it.cells||[])[0]&&it.cells[0][0]&&it.cells[0][0].bd;\n"
     "return c.pd&&it.kind==='table'&&bd&&['t','r','b','l'].every(k=>bd[k]&&bd[k].dash==='dash')||J({pd:c.pd,kind:it.kind,bd});"),
]
PG = [
    ("⑧b 그 표를 페이지 p03 에 Ctrl+V → 새 표 블록 0,0 칸 border 네 변 dash = dash · 실행 취소",
     PGP + "const c=load('TBD'); if(!c) return 'no TBD'; await esc(); await caretIn('p03',0); const b0=J(B()), t0=tables().map(t=>t.id); const pd=await pasteEv(c); await until(()=>tables().length>t0.length,8000); await w(500);\n"
     "const t=tables().find(x=>!t0.includes(x.id)); const bo=t&&t.rows[0].cells[0].border; const ok=pd&&bo&&['top','right','bottom','left'].every(k=>bo[k]&&bo[k].dash==='dash');\n"
     "const back=await undoB(b0); return ok&&back||J({pd,bo,back});"),
    ("⑧c 페이지 표 칸 c11(네 변 점선 #0000FF 1.5pt) · c12 범위 복사(한 칸짜리는 슬라이드에서 글 상자가 되는 규칙이라 두 칸) → 클립보드 HTML 칸 선이 dotted(점선) · 보관 PGD",
     PGP + "const c=await rngCopy('tpd',['c11','c12']); keep('PGD',c); return c.pd&&/1\\.5pt dotted #0000FF/i.test(c.h)||J({pd:c.pd,h:(c.h||'').slice(-700)});"),
]
SL2 = [
    ("⑧d 그 칸을 슬라이드 첫 장에 Ctrl+V → 새 표 객체 - 0,0 칸 선 종류 dot 이 남음(borders 여섯째 자리 또는 칸 bd 셋째 자리) · 실행 취소",
     SL0 + "const c=load('PGD'); if(!c) return 'no PGD'; await esc(); const r=await pasteWait(c,1); const e=r.nw[0]; if(!e) return J({pd:r.pd,none:true});\n"
     "const bs=(e.borders||[]).filter(x=>+x[0]===0&&+x[1]===0); const c0=e.rows&&e.rows[0]&&((e.rows[0].cells||e.rows[0])[0]); const cb=c0&&typeof c0==='object'&&c0.bd;\n"
     "const ok=bs.some(x=>x[5]==='dot')||(cb&&Object.values(cb).some(v=>Array.isArray(v)&&v[2]==='dot')); await esc(); await undo(1); return ok&&ids().length===r.ids0.length||J({type:e.type,borders:e.borders,cb,after:ids().length,before:r.ids0.length});"),
    ("  (영어로 바꿈 - 다음 화면을 영어로)", "try{localStorage.setItem('nexa-lang','en');}catch(e){} return true;"),
]
EN = [
    ("⑩ 영어 - 셀 테두리 ▾ 창 머리 'Line style' · 'Apply lines' · 모양 선택지 4(없음 포함) · 굵기 9 · 어디에 8 · 색 단추에 한글 없음 · 끝나면 한국어 · 마지막 테두리 되돌림",
     SL0 + "await selRows('e1',0,1); const ok0=await openBd(); await w(300); const m=dlgB(); const tx=m?m.textContent:''; const hs=m?[...m.querySelectorAll('.h')].map(x=>x.textContent.trim()):[];\n"
     "const opts=m?[...m.querySelectorAll('select[data-nbd=\"dash\"] option')].map(o=>o.textContent):[], ws=m?[...m.querySelectorAll('select[data-nbd=\"w\"] option')].map(o=>o.textContent):[], bx=m?[...m.querySelectorAll('[data-nbd-w]')].map(b=>b.textContent.trim()):[], cb=m&&m.querySelector('[data-nbd-c]'), ct=cb?cb.textContent.trim():'';\n"
     "await esc(); if(window.NexaColor) NexaColor.close(); try{localStorage.removeItem('nexa-lang');}catch(e){} const l=localStorage.getItem('ztbd_last'); if(l!=null){ if(l==='-') localStorage.removeItem('nexa-last-colors'); else localStorage.setItem('nexa-last-colors',l); localStorage.removeItem('ztbd_last'); }\n"
     "const han=(a)=>a.some(s=>/[가-힣]/.test(s));\n"
     "return ok0&&J(hs)===J(['Line style','Apply lines'])&&opts.length===4&&ws.length===9&&bx.length===8&&!han(opts)&&!han(ws)&&!han(bx)&&!han([ct])||J({ok0,hs,opts,ws,bx,ct,head:tx.slice(0,160)});"),
]

def steps(lst):
    return [dict({"name": n, "js": js}, **({"dump": True} if "(info)" in n else {})) for n, js in lst]

doc = {"base": "http://127.0.0.1:5667", "timeout": 600, "pages": [
    {"url": "/studio/#tbltest/1", "wait": 2500, "steps": [{"name": "덱 만들기 - ztbd(슬라이드 4장: 렌더 표 2×2 · 합친 칸 3×3 · 표 객체 격자 켬/끔 · 점선 칸 표) · ztbdpg(페이지 p01~p03 + 점선 칸 표)", "js": SETUP}]},
    {"url": "/studio/#ztbd/1", "wait": 3000, "steps": steps(SL)},
    {"url": "/studio/page.html?deck=ztbdpg", "wait": 3000, "steps": steps(PG)},
    {"url": "/studio/#ztbd/1", "wait": 3000, "steps": steps(SL2)},
    {"url": "/studio/?lang=en#ztbd/1", "wait": 3000, "steps": steps(EN)},
]}
OUT.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
print("ok", OUT)
