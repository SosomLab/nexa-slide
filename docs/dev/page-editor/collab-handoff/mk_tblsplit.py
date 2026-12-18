# PG-134 ④ 둘째 · 셋째 조각 - 슬라이드 표 칸 나누기(N×M) · 열 기준 행 정렬 → studio/tests/scenarios/tblsplit_test.json
# 슬라이드 쪽 도우미는 clip224_ui_test 의 PG-160a 앞부분을 그대로 쓴다(만들 때 읽어 옴)
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
SC = ROOT / "studio" / "tests" / "scenarios"
OUT = SC / "tblsplit_test.json"

src = json.loads((SC / "clip224_ui_test.json").read_text(encoding="utf-8"))
def body(prefix, cut):
    for p in src["pages"]:
        for s in p["steps"]:
            if s["name"].startswith(prefix):
                js = s["js"]; i = js.find(cut); assert i > 0, (prefix, cut); return js[:i] + "\n"
    raise SystemExit("없음 " + prefix)
SLP = body("PG-160a", "\nawait goS(1);").replace("zc24slide", "ztsp")

SB = r"""
if(!window.__toastHook){ window.__toastHook=1; window.__toasts=[]; const tb=q('#toast'); if(tb) new MutationObserver(()=>{const t=(tb.textContent||'').trim(); if(t&&window.__toasts[window.__toasts.length-1]!==t) window.__toasts.push(t);}).observe(tb,{childList:true,subtree:true,characterData:true}); }
const T0=()=>window.__toasts.length, TS=(n)=>window.__toasts.slice(n);
const TD=(id,r,c)=>{const t=E(id)&&E(id).querySelector('table'); return t&&t.rows[r]&&t.rows[r].cells[c]||null;};
const pd=(el,o)=>{const r=el.getBoundingClientRect(); el.dispatchEvent(new PointerEvent('pointerdown',{bubbles:true,cancelable:true,clientX:r.left+r.width/2,clientY:r.top+r.height/2,button:0,pointerId:1,isPrimary:true,...(o||{})})); window.dispatchEvent(new PointerEvent('pointerup',{bubbles:true,pointerId:1}));};
const selRows=async(id,a,b)=>{await esc(); await down(id); await w(250); const g=(r)=>q('#ov .tgut.row[data-r="'+r+'"]'); if(!g(a)) return 'no gutter'; pd(g(a)); await w(250); if(b!=null&&b!==a){pd(g(b),{shiftKey:true}); await w(250);} return S.cell&&S.cell.id===id?S.cell.set.size:0;};
// 칸 하나 - 행 띠로 셀 모드(서식 줄)를 띄운 뒤 고른 칸을 그 칸 하나로(서식 줄 단추 · 오른쪽 메뉴는 누를 때 S.cell 을 읽는다)
const selCell=async(id,r,c)=>{const n=await selRows(id,r,r); S.cell={id,set:new Set([r+','+c]),anchor:[r,c]}; return n;};
const cellMenu=async(id,r,c)=>{const td=TD(id,r,c)||E(id); const rr=td.getBoundingClientRect(); td.dispatchEvent(new MouseEvent('contextmenu',{bubbles:true,cancelable:true,clientX:rr.left+rr.width/2,clientY:rr.top+rr.height/2,button:2})); await w(300); return [...qa('.menu button')].map(b=>({t:b.textContent.trim(),d:b.disabled}));};
const ask=async(ans)=>{const ok=await until(()=>q('.nx-dlg-in'),4000); if(!ok) return 'no dialog'; const i=q('.nx-dlg-in'), v0=i.value; if(ans!=null){i.value=ans; i.dispatchEvent(new Event('input',{bubbles:true}));} q('.nx-dlg [data-nx=ok]').click(); await w(500); return v0;};
const splitBtn=async(ans)=>{const b=q('[data-f="csplit"]'); if(!b) return 'no csplit'; b.click(); return await ask(ans);};
const mg=(el)=>J((el.merge||[]).map(m=>J(m)).sort());
const XS=(el)=>[el.x,el.y,el.w,el.h].join(',');
"""
SL0 = SLP + SB + "await goS(1);\n"

SETUP = r"""const put=async(id,d)=>(await fetch('/api/deck/'+id,{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)})).status;
const col19=Array.from({length:19},(_,j)=>'c'+j), rows59=Array.from({length:59},(_,i)=>['r'+i]);
const sl={title:'표 칸 나누기',slides:[
 {id:'s1',elements:[{id:'e1',type:'table',x:60,y:60,w:480,h:180,rows:[['H1','H2','H3'],['a','b','c'],['d','e','f']]}]},
 {id:'s2',elements:[{id:'e2',type:'table-obj',x:60,y:60,w:400,h:120,cols:[{w:1},{w:1}],style:{gridLines:false,header:false},rows:[{cells:[{v:'X',fill:'#FFEECC',bold:true,bd:{T:['#C00000',2],B:['#C00000',2],L:['#C00000',2],R:['#C00000',2]}},'y']},{cells:['z','w']}]}]},
 {id:'s3',elements:[{id:'e3',type:'table',x:60,y:60,w:480,h:120,header:false,rows:[['m','',''],['a','b','c']],merge:[[0,0,1,3]]}]},
 {id:'s4',elements:[{id:'e4',type:'table',x:20,y:20,w:900,h:80,header:false,rows:[col19,col19.map(x=>x+'b')]},{id:'e4b',type:'table',x:20,y:120,w:200,h:500,header:false,rows:rows59}]},
 {id:'s5',elements:[{id:'e5',type:'table',x:60,y:60,w:400,h:250,rows:[['N','T'],['10','x'],['9','y'],['','z'],['2','w']],rowH:[1,2,1,1,1],cellFill:[[1,1,'#FFEECC']],borders:[[3,0,'B','#C00000',2]]}]}]};
const tp=await (await fetch('/api/deck/zzcmpage')).json(); delete tp.version; const P=(id,x)=>({id,type:'p',runs:[{t:x}]});
const pg={...tp,id:'ztsppg',title:'정렬 영어',objects:[],blocks:[P('p01','첫'),{id:'tq',type:'table',cols:[50,50],rows:[{id:'q0',cells:[{id:'k1',blocks:[P('qk1','3')]},{id:'k2',blocks:[P('qk2','a')]}]},{id:'q1',cells:[{id:'k3',blocks:[P('qk3','1')]},{id:'k4',blocks:[P('qk4','b')]}]}]}]};
const a=await put('ztsp',sl), b=await put('ztsppg',pg); return a===200&&b===200||JSON.stringify({a,b});"""

SL = [
    ("① 렌더 표 본문 칸(1,1 'b') 오른쪽 클릭 → '칸 ›' 묶음 '칸 나누기…'(DR-P29 - 처음 화면 ≤14) → 3×2 = 표 바깥 크기 그대로 · 4행 × 5열 · 그 칸만 6조각 · 같은 행의 다른 칸은 2행 합침 · 같은 열의 다른 칸은 3열 합침 · 글 'b' 는 왼쪽 위 조각",
     SL0 + "const el0=EL('e1'), xs0=XS(el0); await selCell('e1',1,1); const openG=async(n)=>{const g=qa('.menu button[data-sub]').find(b=>b.textContent.replace('›','').trim()===n); if(g){ g.click(); await w(300); } return !!g;}; const it=await cellMenu('e1',1,1); await openG('칸'); const b=mi('칸 나누기…'); if(!b) return J({it}); b.click(); const v0=await ask('3×2'); await w(300);\n"
     "const el=EL('e1'), ms=(el.merge||[]).map(m=>m.join(',')); const want=['0,1,1,3','1,0,2,1','1,4,2,1','3,1,1,3'];\n"
     "const ok=el.type==='table'&&XS(el)===xs0&&el.rows.length===4&&el.rows[0].length===5&&el.rows[1][1]==='b'&&want.every(k=>ms.includes(k))&&ms.length===4;\n"
     "return ok||J({type:el.type,xs:[xs0,XS(el)],rows:el.rows,merge:el.merge,v0});"),
    ("② 실행 취소 뒤 머리 행 칸(0,0 'H1')을 1×2 = 표 객체로 바뀜 · 알림 한 문장('머리 행을 나누려고 표 객체로 바꾸고 칸을 1열 × 2행으로 나눴습니다') · 새 행(둘째 행)도 머리 · 칸 글 그대로",
     SL0 + "await esc(); await undo(1); await w(300); if(EL('e1').rows.length!==3) return J({undo:EL('e1').rows}); await selCell('e1',0,0); const n=T0(); await splitBtn('1×2'); await w(300);\n"
     "const el=EL('e1'), r0=el.rows&&el.rows[0], r1=el.rows&&el.rows[1]; const t=TS(n);\n"
     "const ok=el.type==='table-obj'&&t.some(x=>/머리 행을 나누려고 표 객체로 바꾸고 칸을 1열 × 2행으로 나눴습니다/.test(x))&&el.rows.length===4&&r1&&r1.header===true&&J(r0.cells.map(c=>c&&typeof c==='object'?c.v:c))===J(['H1','H2','H3']);\n"
     "await esc(); await undo(1); return ok||J({type:el.type,t,rows:el.rows});"),
    ("③ 채움 · 굵게 · 테두리가 있는 표 객체 칸(0,0 'X')을 2×1 = 오른쪽 새 조각도 채움 #FFEECC · 굵게 · bd 같음 · 글은 왼쪽 위만('X' · 새 조각 '')",
     SL0 + "await goS(2); await selCell('e2',0,0); await splitBtn('2×1'); await w(300); const el=EL('e2'), a=el.rows[0].cells[0], b=el.rows[0].cells[1];\n"
     "const ok=el.rows[0].cells.length===3&&a.v==='X'&&b&&b.v===''&&b.fill==='#FFEECC'&&b.bold===true&&J(b.bd)===J(a.bd)&&el.rows[0].cells[2]==='y';\n"
     "await esc(); await undo(1); return ok||J({cells:el.rows[0].cells});"),
    ("④ 합친 칸(0,0 가로 3칸)을 기본값(3×1)으로 = 병합만 풀림 · 2행 × 3열 그대로 · 글 'm' 은 왼쪽",
     SL0 + "await goS(3); await selCell('e3',0,0); const v0=await splitBtn(null); await w(300); const el=EL('e3');\n"
     "const ok=v0==='3×1'&&!el.merge&&el.rows.length===2&&el.rows[0].length===3&&el.rows[0][0]==='m'; await esc(); await undo(1); return ok||J({v0,merge:el.merge,rows:el.rows});"),
    ("⑤ 19열 표 칸을 3열로 = '열이 너무 많아집니다(20열까지)' 알림만(표 그대로) · 59행 표 칸을 1×3 = '행이 너무 많아집니다(60행까지)'",
     SL0 + "await goS(4); const n=T0(); await selCell('e4',0,0); await splitBtn('3×1'); await w(300); const c1=EL('e4').rows[0].length; await selCell('e4b',0,0); await splitBtn('1×3'); await w(300); const r1=EL('e4b').rows.length; const t=TS(n);\n"
     "return c1===19&&r1===59&&t.includes('열이 너무 많아집니다(20열까지)')&&t.includes('행이 너무 많아집니다(60행까지)')||J({c1,r1,t});"),
    ("⑥ 숫자 열 ▲ = 머리 그대로 · 2 < 9 < 10 · 빈 칸 끝 · 행 높이(10 행의 2) · 칸 채움(10 행) · 행 번호로 적힌 테두리(빈 칸 행)가 행을 따라감 · 다시 ▲ = '이미 그 차례입니다'(기록 없음) · Ctrl+Z 한 번 = 처음",
     SL0 + "await goS(5); const R0=J(EL('e5').rows); await selCell('e5',1,0); q('[data-f=\"csort\"][data-v=\"asc\"]').click(); await w(400); const el=EL('e5');\n"
     "const col=el.rows.map(r=>r[0]), ok1=J(col)===J(['N','2','9','10',''])&&el.rowH[3]===2&&J(el.cellFill)===J([[3,1,'#FFEECC']])&&J(el.borders)===J([[4,0,'B','#C00000',2]]);\n"
     "const n=T0(); await selCell('e5',1,0); q('[data-f=\"csort\"][data-v=\"asc\"]').click(); await w(400); const t=TS(n); await esc(); await undo(1); await w(300); const back=J(EL('e5').rows)===R0;\n"
     "return ok1&&t.includes('이미 그 차례입니다')&&back||J({col,rowH:el.rowH,cellFill:el.cellFill,borders:el.borders,t,back,now:EL('e5').rows});"),
    ("⑦ 합친 칸이 있는 표 = 오른쪽 메뉴 '칸 ›' 안 정렬 항목 꺼짐 · 서식 줄 ▲ 는 알림만 · 여러 칸 범위(한 행 3칸)면 '칸 나누기…' 꺼짐",
     SL0 + "await goS(3); await selCell('e3',1,0); const openG=async(n)=>{const g=qa('.menu button[data-sub]').find(b=>b.textContent.replace('›','').trim()===n); if(g){ g.click(); await w(300); } return !!g;}; await cellMenu('e3',1,0); await openG('칸'); const sp0=mi('칸 나누기…'); const so=[...qa('.menu button')].filter(b=>/이 열로 정렬/.test(b.textContent)); await esc();\n"
     "const n=T0(); await selCell('e3',1,0); q('[data-f=\"csort\"][data-v=\"asc\"]').click(); await w(400); const t=TS(n); const R=J(EL('e3').rows);\n"
     "await goS(1); await selRows('e1',1,1); await cellMenu('e1',1,1); await openG('칸'); const sp=mi('칸 나누기…'); const spd=sp&&sp.disabled; await esc();\n"
     "return so.length===2&&so.every(b=>b.disabled)&&t.includes('합친 칸이 있는 표는 정렬할 수 없습니다(먼저 칸을 나눕니다)')&&R===J([['m','',''],['a','b','c']])&&spd===true||J({so:so.map(b=>[b.textContent,b.disabled]),sp0:sp0&&sp0.disabled,t,spd,n:S.cell&&S.cell.set.size});"),
    ("⑨ 나눈 표(①과 같게 3×2) · 정렬한 표(⑥ ▼)를 PPTX 로 - 1장 표 = gridCol 5 · a:tr 4 · gridSpan 3 둘 · rowSpan 2 둘 · 'b' 칸 · 5장 표 첫 열 글 = N 10 9 2 (빈 칸 끝)",
     SL0 + "await selCell('e1',1,1); await splitBtn('3×2'); await w(300); await goS(5); await selCell('e5',1,0); q('[data-f=\"csort\"][data-v=\"desc\"]').click(); await w(400); await esc(); await w(1500); await until(()=>!S.dirty,10000); await w(500);\n"
     "const ex=await (await fetch('/api/export/ztsp',{method:'POST'})).json(); if(!ex.url) return J({ex}); const buf=new Uint8Array(await (await fetch(ex.url)).arrayBuffer());\n"
     "const dv=new DataView(buf.buffer); const files={}; let p=0; while(p+30<buf.length&&dv.getUint32(p,true)===0x04034b50){ const m=dv.getUint16(p+8,true), cs=dv.getUint32(p+18,true), nl=dv.getUint16(p+26,true), xl=dv.getUint16(p+28,true); const nm=new TextDecoder().decode(buf.slice(p+30,p+30+nl)); const st=p+30+nl+xl; files[nm]={m,d:buf.slice(st,st+cs)}; p=st+cs; }\n"
     "const txt=async(n)=>{const f=files[n]; if(!f) return ''; if(f.m===0) return new TextDecoder().decode(f.d); const s=new Blob([f.d]).stream().pipeThrough(new DecompressionStream('deflate-raw')); return await new Response(s).text();};\n"
     "const s1=await txt('ppt/slides/slide1.xml'), s5=await txt('ppt/slides/slide5.xml'); const c=(s,re)=>(s.match(re)||[]).length;\n"
     "const d=new DOMParser().parseFromString(s5,'application/xml'); const A='http://schemas.openxmlformats.org/drawingml/2006/main'; const col0=[...d.getElementsByTagNameNS(A,'tr')].map(tr=>{const tc=tr.getElementsByTagNameNS(A,'tc')[0]; return [...tc.getElementsByTagNameNS(A,'t')].map(x=>x.textContent).join('');});\n"
     "const r={gc:c(s1,/<a:gridCol /g),tr:c(s1,/<a:tr /g),gs3:c(s1,/gridSpan=\"3\"/g),rs2:c(s1,/rowSpan=\"2\"/g),b:/<a:t>b<\\/a:t>/.test(s1),col0};\n"
     "await goS(1); await esc(); await undo(2); return r.gc===5&&r.tr===4&&r.gs3===2&&r.rs2===2&&r.b&&J(col0)===J(['N','10','9','2',''])||J(r);"),
]

PGEN = [
    ("  (영어로 바꿈)", "try{localStorage.setItem('nexa-lang','en');}catch(e){} return true;"),
]
PGEN2 = [
    ("⑩ 영어 설정 - 페이지 표 칸 오른쪽 클릭 메뉴는 번역 범위 밖(PG-172)이라 한국어 그대로 - 묶음 '칸'(0.26.1 - 정렬이 칸 › 안) · 하위 '이 열로 정렬 - 오름차순 / 내림차순' · 영어 낱말(Sort · Align)이 섞이지 않음 · 끝나면 한국어로",
     r"""const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s); const qa=(s)=>[...document.querySelectorAll(s)]; const J=(o)=>JSON.stringify(o);
await until(()=>window.NexaPageEditor&&NexaPageEditor.S&&q('#ed td[data-id="k1"]'),15000); await w(500);
const td=q('#ed td[data-id="k1"]'); const r=td.getBoundingClientRect(); td.dispatchEvent(new MouseEvent('mousedown',{bubbles:true,cancelable:true,clientX:r.left+5,clientY:r.top+5,button:2})); td.dispatchEvent(new MouseEvent('contextmenu',{bubbles:true,cancelable:true,clientX:r.left+5,clientY:r.top+5,button:2})); await w(400);
const top=qa('.menu button').map(b=>b.textContent.trim()); const sb=qa('.menu button[data-sub]').find(b=>b.textContent.replace('›','').trim()==='칸'); if(sb) sb.click(); await w(300);
const sub=qa('.menu button').map(b=>b.textContent.trim()); document.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true})); try{localStorage.removeItem('nexa-lang');}catch(e){}
const en=[...top,...sub].map(x=>x.replace(/(Ctrl|Alt|Shift)\+\S*/g,'')).filter(x=>/[A-Za-z]{3}/.test(x));
return !!sb&&!en.length&&sub.includes('이 열로 정렬 - 오름차순')&&sub.includes('이 열로 정렬 - 내림차순')||J({top,sub,en});"""),
]


def steps(lst):
    return [dict({"name": n, "js": js}, **({"dump": True} if "(info)" in n else {})) for n, js in lst]

doc = {"base": "http://127.0.0.1:5667", "timeout": 600, "pages": [
    {"url": "/studio/#tbltest/1", "wait": 2500, "steps": [{"name": "덱 만들기 - ztsp(렌더 표 머리 3×3 · 서식 칸 표 객체 · 합친 칸 표 · 19열 · 59행 · 숫자 열 정렬 표)", "js": SETUP}]},
    {"url": "/studio/#ztsp/1", "wait": 3000, "steps": steps(SL)},
    {"url": "/studio/#ztsp/1", "wait": 2000, "steps": steps(PGEN)},
    {"url": "/studio/page.html?deck=ztsppg", "wait": 3000, "steps": steps(PGEN2)},
]}
OUT.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
print("ok", OUT)
