# 0.26.7 · PG-134 ⑤ 표 칸 테두리 통일 1단계(개발 b72404c · 설계 docs/dev/border-unify-design.md) → studio/tests/scenarios/bordercommon_test.json
# 세 화면(슬라이드 표 칸 · 페이지 표 칸 · 시트 칸)에서 같은 순서로:
#   ①② 분리형 '테두리' ▾ → 같은 창(NexaColor.openBorder · .menu.nx-border) - 구성 · 문구(굵기 pt 9 · 모양 실선/긴 점선/점선/없음 · 색 칸 '기본' · 어디에 8)를
#       localStorage zbc_dlg 에 쌓아 마지막에 세 화면 대조 · 모양 '없음' = 굵기 칸 꺼짐
#   ③ 2×2 '모두' 2pt 빨강 실선 → 저장 형식(슬라이드 렌더 표 borders px 2.67 · 표 객체 칸 bd · 페이지 border {w, c} · 시트 bd 소유 칸) · 실행 취소 1회
#   ④ '지우기' = 칸 수준 설정 없앰 + 이웃 맞닿은 변 · 실행 취소   ⑤ 모양 '없음' = 선 없음 명시(슬라이드 굵기 0 · 페이지 "none" · 시트 = 지우기와 같은 결과)
#   ⑥ 왼쪽 단추 = 마지막 설정(바깥 1.5pt 파랑 긴 점선) 다른 범위에 같은 결과   ⑦ 페이지: 창을 연 채로 칸 범위 선택 유지
#   ⑧ 시트 0.5pt 실선 → 저장 → 다시 읽어도 w 0.5(0.75 는 색 글)
# 페이지 옆 패널은 처음에 '요청' 탭이라 칸 절(테두리 단추)이 없다 - 도우미 앞에서 '속성' 탭으로 바꾼다.
# 덱 = zbc(슬라이드 - 렌더 표 e1 · 표 객체 e2) · zbcp(페이지 표 tq) · zbcs(시트) - 이 시나리오 전용. 마지막 설정(nexa-last-colors)은 처음에 적어 두고 끝에 되돌린다.
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
SC = ROOT / "studio" / "tests" / "scenarios"
OUT = SC / "bordercommon_test.json"

# 슬라이드 도우미 앞부분 = clip224 PG-160a 의 stub · goS · EL · E · undo · esc(mk_cellsmerge 와 같은 길)
src = json.loads((SC / "clip224_ui_test.json").read_text(encoding="utf-8"))
def body(prefix, cut):
    for p in src["pages"]:
        for s in p["steps"]:
            if s["name"].startswith(prefix):
                js = s["js"]; i = js.find(cut); assert i > 0, (prefix, cut); return js[:i] + "\n"
    raise SystemExit("없음 " + prefix)
SLP = body("PG-160a", "\nawait goS(1);").replace("zc24slide", "zbc")

SETUP = r"""const put=async(id,d)=>(await fetch('/api/deck/'+id,{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)})).status;
const sl={title:'테두리 공용',slides:[
 {id:'s1',elements:[{id:'e1',type:'table',x:60,y:60,w:480,h:180,header:false,colW:[1,1,1],rows:[['a','b','c'],['d','e','f'],['g','h','i']]}]},
 {id:'s2',elements:[{id:'e2',type:'table-obj',x:60,y:60,w:480,h:180,cols:[{w:1},{w:1},{w:1}],style:{gridLines:false,header:false},rows:[{cells:['a','b','c']},{cells:['d','e','f']},{cells:['g','h','i']}]}]}]};
const tp=await (await fetch('/api/deck/zzcmpage')).json(); delete tp.version; const P=(id,x)=>({id,type:'p',runs:[{t:x}]}); const C=(id,x)=>({id,blocks:[P('p'+id,x)]});
const pg={...tp,id:'zbcp',title:'테두리 공용 페이지',objects:[],blocks:[P('p01','첫'),{id:'tq',type:'table',cols:[34,33,33],rows:[
 {id:'q0',cells:[C('k1','A'),C('k2','B'),C('k3','C')]},{id:'q1',cells:[C('k4','D'),C('k5','E'),C('k6','F')]},{id:'q2',cells:[C('k7','G'),C('k8','H'),C('k9','I')]}]},P('p02','끝')]};
const shd={id:'zbcs',title:'테두리 공용 시트',kind:'sheet',slides:[],sheets:[{id:'t01',name:'S',cells:{A1:'가',B2:'b2',C3:'c3'}}]};
const a=await put('zbc',sl), b=await put('zbcp',pg), c=await put('zbcs',shd);
sessionStorage.setItem('zbc_last', localStorage.getItem('nexa-last-colors')==null?'\u0000':localStorage.getItem('nexa-last-colors'));
localStorage.removeItem('zbc_dlg'); sessionStorage.removeItem('zbc_h2'); localStorage.removeItem('sheetZoom-zbcs');
return (a===200&&b===200&&c===200)||JSON.stringify({a,b,c});"""

# 세 화면 공용 - 창 읽기 · 기대 구성 · 창으로 적용(setBorder 로 상태를 정한 뒤 ▾ → 어디에 한 자리) · ①② 공용 절차
DC = r"""
const C=()=>window.NexaColor; const dlgB=()=>document.querySelector('.menu.nx-border'); const lo=(v)=>String(v==null?'':v).toLowerCase();
const dinfo=()=>{const d=dlgB(); if(!d) return null; const o=(s)=>[...d.querySelectorAll('select[data-nbd="'+s+'"] option')].map(x=>x.value+'='+x.textContent.trim()); const cb=d.querySelector('[data-nbd-c]');
 return {aria:d.getAttribute('aria-label'),h:[...d.querySelectorAll('.h')].map(x=>x.textContent.trim()),w:o('w'),dash:o('dash'),cT:cb?cb.textContent.trim():null,where:[...d.querySelectorAll('[data-nbd-w]')].map(b=>b.dataset.nbdW+'='+b.textContent.trim()),sw:d.querySelectorAll('[data-nbd-w] svg').length};};
const WANT={aria:'테두리',h:['선 모양','선 적용'],w:[0.25,0.5,0.75,1,1.5,2.25,3,4.5,6].map(x=>x+'='+x+'pt'),dash:['solid=실선','dash=긴 점선','dot=점선','none=없음'],cT:'기본',where:['all=모두','box=바깥','inner=안쪽','top=위','bottom=아래','left=왼쪽','right=오른쪽','clear=지우기'],sw:8};
const okInfo=(i)=>!!i&&Object.keys(WANT).every(k=>JSON.stringify(i[k])===JSON.stringify(WANT[k]));
const viaDlg=async(open,v)=>{C().setBorder(v); await w(80); await open(); if(!await until(()=>dlgB(),3000)) return 'no dialog'; const d=dlgB(), ds=d.querySelector('select[data-nbd="dash"]'), ws=d.querySelector('select[data-nbd="w"]');
 const st={dash:ds&&ds.value,w:ws&&ws.value,wOff:!!(ws&&ws.disabled)}; const b=d.querySelector('[data-nbd-w="'+v.where+'"]'); if(!b) return 'no where '+v.where; b.click(); await w(500); return dlgB()?'still open':st;};
const S12=async(open,name)=>{C().setBorder({where:'all',w:1,c:'',dash:'solid'}); await w(80); await open(); if(!await until(()=>dlgB(),3000)) return {err:'no dialog'};
 const i=dinfo(), d=dlgB(), ws=d.querySelector('select[data-nbd="w"]'), ds=d.querySelector('select[data-nbd="dash"]'); const w0=ws.disabled;
 ds.value='none'; ds.dispatchEvent(new Event('change',{bubbles:true})); await w(120); const w1=ws.disabled;
 ds.value='solid'; ds.dispatchEvent(new Event('change',{bubbles:true})); await w(120); const w2=ws.disabled;
 C().close(); await w(200); const gone=!dlgB(); const all=JSON.parse(localStorage.getItem('zbc_dlg')||'{}'); all[name]=i; localStorage.setItem('zbc_dlg',JSON.stringify(all));
 return {ok:okInfo(i)&&!w0&&w1&&!w2&&gone,i,w0,w1,w2,gone};};
"""

# ---------------------------------------------------------------- 슬라이드(mk_cellsmerge 의 MENU · SB 에서 쓰는 것만)
SB = r"""
const closeM=async()=>{if(document.querySelector('.menu')){ document.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true,cancelable:true})); await new Promise(r=>setTimeout(r,150)); } document.querySelectorAll('.menu').forEach(m=>m.remove());};
const cpt=(id,r,c)=>{const el=EL(id), g=Render.tableGrid(el), b=E(id).getBoundingClientRect(), sx=b.width/el.w, sy=b.height/el.h; let x=0,y=0; for(let j=0;j<c;j++) x+=g.colW[j]; for(let i=0;i<r;i++) y+=g.rowH[i]; return [b.left+(x+g.colW[c]/2)*sx, b.top+(y+g.rowH[r]/2)*sy];};
const PD=(x,y,o)=>{const t=document.elementFromPoint(x,y)||document.body; t.dispatchEvent(new PointerEvent('pointerdown',{bubbles:true,cancelable:true,button:0,clientX:x,clientY:y,pointerId:1,isPrimary:true,...(o||{})}));};
const PU=(x,y)=>window.dispatchEvent(new PointerEvent('pointerup',{bubbles:true,clientX:x,clientY:y,pointerId:1}));
const PM=(x,y)=>window.dispatchEvent(new PointerEvent('pointermove',{bubbles:true,clientX:x,clientY:y,buttons:1,pointerId:1}));
const selT=async(id)=>{await closeM(); await esc(); const b0=E(id).getBoundingClientRect(); PD(b0.left+4,b0.top+4); PU(b0.left+4,b0.top+4); await w(250); return S.sel===id;};
const tapCell=async(id,r,c,o)=>{const [x,y]=cpt(id,r,c); PD(x,y,o); await w(40); PU(x,y); await w(250);};
const dragCells=async(id,a,b)=>{const [x1,y1]=cpt(id,a[0],a[1]), [x2,y2]=cpt(id,b[0],b[1]); PD(x1,y1); await w(60); PM((x1+x2)/2,(y1+y2)/2); await w(60); PM(x2,y2); await w(60); PU(x2,y2); await w(300);};
const keys=()=>S.cell?[...S.cell.set].sort():[];
const SNAP=(id)=>J(EL(id));
const OPEN=async()=>{await until(()=>q('[data-f="cbd"]'),3000); const b=q('[data-f="cbd"]'); if(b) b.click(); await w(100);};
const LAST=async()=>{await until(()=>q('[data-f="cbdlast"]'),3000); const b=q('[data-f="cbdlast"]'); if(b) b.click(); await w(500);};
const ent=(el,r,c)=>(el.borders||[]).filter(b=>b[0]===r&&b[1]===c);
const sideAt=(el,r,c)=>[...new Set(ent(el,r,c).map(b=>String(b[2])).join('').split('').filter(Boolean))].sort().join('');
const rel=(el,r0,c0)=>J((el.borders||[]).map(b=>J([b[0]-r0,b[1]-c0,b[2],lo(b[3]),...b.slice(4)])).sort());
const oc=(el,r,c)=>{const x=((el.rows[r]||{}).cells||[])[c]; return x&&typeof x==='object'?x:null;};
"""
SL0 = SLP + DC + SB

SL = [
    ("① 슬라이드 셀 테두리 ▾(서식 줄 data-f=cbd) → 공용 창 · 구성(굵기 0.25~6pt 9 · 모양 실선/긴 점선/점선/없음 · 색 '기본' · 어디에 8) · ② 모양 '없음' = 굵기 칸 꺼짐 · 실선 = 다시 켜짐 · 문서 그대로",
     SL0 + "await goS(1); const s0=SNAP('e1'); if(!await selT('e1')) return 'no select'; await tapCell('e1',0,0); const r=await S12(OPEN,'slide'); const same=SNAP('e1')===s0;\n"
     "return (r.ok&&same)||J({...r,same});"),
    ("③ 렌더 표 e1 2×2(0,0~1,1) '모두' 2pt 빨강 실선 → borders 칸마다 [r, c, TBLR, #ff0000, 2.67](px = pt/0.75) 넷 · 마지막 설정 기억 · 실행 취소 1회로 원래대로",
     SL0 + "await goS(1); const s0=SNAP('e1'); if(!await selT('e1')) return 'no select'; await dragCells('e1',[0,0],[1,1]); const ks=keys();\n"
     "const st=await viaDlg(OPEN,{where:'all',w:2,c:'#FF0000',dash:'solid'}); const el=EL('e1'), bs=el.borders||[];\n"
     "const okE=bs.length===4&&[[0,0],[0,1],[1,0],[1,1]].every(([r,c])=>{const e=ent(el,r,c); return e.length===1&&[...e[0][2]].sort().join('')==='BLRT'&&lo(e[0][3])==='#ff0000'&&+e[0][4]===2.67&&e[0].length===5;});\n"
     "const lp=C().lastPick('tborder',C().TB_DEF); await undo(1); await w(200); const back=SNAP('e1')===s0;\n"
     "return (J(ks)===J(['0,0','0,1','1,0','1,1'])&&typeof st==='object'&&okE&&lp.where==='all'&&+lp.w===2&&lo(lp.c)==='#ff0000'&&back)||J({ks,st,bs,lp,back});"),
    ("④ 렌더 표 e1 전체 '모두' 2pt 뒤 2×2(0,0~1,1) '지우기' → 그 네 칸 항목 없음 · 이웃 맞닿은 변(0,2 · 1,2 의 L · 2,0 · 2,1 의 T)도 빠짐 · 2,2 그대로 · 실행 취소 1회 = '모두' 뒤 · 한 번 더 = 처음",
     SL0 + "await goS(1); const s0=SNAP('e1'); if(!await selT('e1')) return 'no select'; await dragCells('e1',[0,0],[2,2]); const k9=keys().length;\n"
     "const st1=await viaDlg(OPEN,{where:'all',w:2,c:'#FF0000',dash:'solid'}); const s1=SNAP('e1'), n1=(EL('e1').borders||[]).length;\n"
     "await dragCells('e1',[0,0],[1,1]); const ks=keys(); const st2=await viaDlg(OPEN,{where:'clear',w:2,c:'#FF0000',dash:'solid'}); const el=EL('e1'); const got={};\n"
     "for(let r=0;r<3;r++) for(let c=0;c<3;c++) got[r+','+c]=sideAt(el,r,c);\n"
     "const want={'0,0':'','0,1':'','0,2':'BRT','1,0':'','1,1':'','1,2':'BRT','2,0':'BLR','2,1':'BLR','2,2':'BLRT'};\n"
     "await undo(1); await w(200); const b1=SNAP('e1')===s1; await undo(1); await w(200); const back=SNAP('e1')===s0;\n"
     "return (k9===9&&n1===9&&typeof st1==='object'&&ks.length===4&&typeof st2==='object'&&J(got)===J(want)&&b1&&back)||J({k9,n1,st1,ks,st2,got,b1,back});"),
    ("⑤ 렌더 표 e1 2×2 모양 '없음'(창의 굵기 칸 꺼짐) '모두' → 칸마다 [r, c, TBLR, '', 0](선 없음 명시 · 굵기 0) · 실행 취소",
     SL0 + "await goS(1); const s0=SNAP('e1'); if(!await selT('e1')) return 'no select'; await dragCells('e1',[0,0],[1,1]);\n"
     "const st=await viaDlg(OPEN,{where:'all',w:2,c:'#FF0000',dash:'none'}); const el=EL('e1'), bs=el.borders||[];\n"
     "const okE=bs.length===4&&[[0,0],[0,1],[1,0],[1,1]].every(([r,c])=>{const e=ent(el,r,c); return e.length===1&&[...e[0][2]].sort().join('')==='BLRT'&&+e[0][4]===0;});\n"
     "await undo(1); await w(200); const back=SNAP('e1')===s0;\n"
     "return (typeof st==='object'&&st.dash==='none'&&st.wOff&&okE&&back)||J({st,bs,back});"),
    ("⑥ 렌더 표 e1 2×2(0,0) 창으로 '바깥' 1.5pt 파랑 긴 점선 → [TL · TR · BL · BR, #0000ff, 2, dash] · 실행 취소 → 다른 범위(1,1~2,2) 왼쪽 단추(cbdlast) = 같은 결과(자리만 옮김) · 실행 취소",
     SL0 + "await goS(1); const s0=SNAP('e1'); if(!await selT('e1')) return 'no select'; await dragCells('e1',[0,0],[1,1]);\n"
     "const st=await viaDlg(OPEN,{where:'box',w:1.5,c:'#0000FF',dash:'dash'}); const A=rel(EL('e1'),0,0);\n"
     "const want=J([[0,0,'TL','#0000ff',2,'dash'],[0,1,'TR','#0000ff',2,'dash'],[1,0,'BL','#0000ff',2,'dash'],[1,1,'BR','#0000ff',2,'dash']].map(x=>J(x)).sort());\n"
     "await undo(1); await w(200); const b0=SNAP('e1')===s0; if(!await selT('e1')) return 'no select 2'; await dragCells('e1',[1,1],[2,2]); const ks=keys(); await LAST(); const B=rel(EL('e1'),1,1);\n"
     "await undo(1); await w(200); const back=SNAP('e1')===s0;\n"
     "return (typeof st==='object'&&A===want&&b0&&J(ks)===J(['1,1','1,2','2,1','2,2'])&&B===A&&back)||J({st,A,want,b0,ks,B,back});"),
    ("⑦ 표 객체 e2(격자 끔) 2×2 '모두' 2pt 빨강 → 칸 bd {T,B,L,R: [#ff0000, 2.67]} · borders 없음 · 실행 취소 · 모양 '없음' '모두' → 칸 bd 네 변 굵기 0 · 실행 취소",
     SL0 + "await goS(2); const s0=SNAP('e2'); if(!await selT('e2')) return 'no select'; await dragCells('e2',[0,0],[1,1]); const ks=keys();\n"
     "const st=await viaDlg(OPEN,{where:'all',w:2,c:'#FF0000',dash:'solid'}); let el=EL('e2'); const P=[[0,0],[0,1],[1,0],[1,1]];\n"
     "const bdA=P.map(([r,c])=>{const x=oc(el,r,c); return x&&x.bd;}); const okA=!el.borders&&bdA.every(b=>b&&Object.keys(b).sort().join()==='B,L,R,T'&&['T','B','L','R'].every(k=>Array.isArray(b[k])&&lo(b[k][0])==='#ff0000'&&+b[k][1]===2.67&&b[k].length===2));\n"
     "await undo(1); await w(200); const b0=SNAP('e2')===s0; if(!await selT('e2')) return 'no select 2'; await dragCells('e2',[0,0],[1,1]);\n"
     "const st2=await viaDlg(OPEN,{where:'all',w:2,c:'#FF0000',dash:'none'}); el=EL('e2'); const bdN=P.map(([r,c])=>{const x=oc(el,r,c); return x&&x.bd;});\n"
     "const okN=bdN.every(b=>b&&['T','B','L','R'].every(k=>Array.isArray(b[k])&&+b[k][1]===0));\n"
     "await undo(1); await w(200); const back=SNAP('e2')===s0;\n"
     "return (ks.length===4&&typeof st==='object'&&okA&&b0&&typeof st2==='object'&&okN&&back)||J({ks,st,bdA,borders:el.borders,b0,st2,bdN,back});"),
    ("  (정리) 슬라이드 저장 기다림", "await until(()=>!NexaStudioLink.S.dirty,10000); return !NexaStudioLink.S.dirty||'dirty';"),
]

# ---------------------------------------------------------------- 페이지 표
PH = r"""const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s); const qa=(s)=>[...document.querySelectorAll(s)]; const J=(o)=>JSON.stringify(o);
await until(()=>window.NexaPageEditor&&NexaPageEditor.S&&NexaPageEditor.S.deck&&q('#ed td[data-id="k1"]'),15000); await w(300);
const ptab=q('#sideTabs [data-stab="props"]'); if(ptab&&!ptab.classList.contains('on')){ ptab.click(); await until(()=>q('#sideTabs [data-stab="props"].on'),3000); await w(200); }
const PS=NexaPageEditor.S; const TB=()=>PS.deck.blocks.find(b=>b.id==='tq'); const SNP=()=>J(TB());
const cellOf=(id)=>{for(const r of TB().rows) for(const c of r.cells) if(c.id===id) return c; return null;}; const BD=(id)=>{const c=cellOf(id); return c?c.border:undefined;};
const md=(cid,o)=>{const td=q('#ed td[data-id="'+cid+'"]'); if(!td) return false; td.scrollIntoView({block:'center'}); const r=td.getBoundingClientRect(); td.dispatchEvent(new MouseEvent('mousedown',{bubbles:true,cancelable:true,clientX:r.left+r.width/2,clientY:r.top+r.height/2,button:0,...(o||{})})); td.dispatchEvent(new MouseEvent('mouseup',{bubbles:true,cancelable:true,clientX:r.left+r.width/2,clientY:r.top+r.height/2,button:0,...(o||{})})); return true;};
const range=async(a,b)=>{md(a); await w(300); if(b){ md(b,{shiftKey:true}); await w(350); } return PS.csel?[...PS.csel.ids].sort():[];};
const undo=async(k)=>{for(let i=0;i<(k||1);i++){ NexaPageEditor.undo(); await w(350); }};
const OPEN=async()=>{await until(()=>q('#side [data-bdmenu]'),3000); const b=q('#side [data-bdmenu]'); if(b) b.click(); await w(100);};
const LAST=async()=>{await until(()=>q('#side [data-bdlast]'),3000); const b=q('#side [data-bdlast]'); if(b) b.click(); await w(500);};
""" + DC + r"""
const isL=(v,c,wd,dash)=>!!v&&typeof v==='object'&&lo(v.c)===c&&+v.w===wd&&(dash?v.dash===dash:!v.dash);
const KS=(id)=>{const b=BD(id); return b?Object.keys(b).sort().join():'';};
const BDS=(id)=>{const b=BD(id)||{}, o={}; for(const k of Object.keys(b).sort()) o[k]=b[k]; return lo(J(o));};
const Q4=['k1','k2','k4','k5'], REST=['k3','k6','k7','k8','k9'];
"""
PG = [
    ("① 페이지 표 칸 테두리 ▾(옆 패널 칸 절 data-bdmenu) → 공용 창 · 구성 같음 · ② 모양 '없음' = 굵기 칸 꺼짐 · 문서 그대로",
     PH + "md('k1'); await w(300); const s0=SNP(); const r=await S12(OPEN,'page'); const same=SNP()===s0; return (r.ok&&same)||J({...r,same});"),
    ("③ 페이지 2×2(k1 → Shift k5) '모두' 2pt 빨강 실선 → 네 칸 border top/right/bottom/left = {w:2, c:#ff0000} · 다른 칸 없음 · 실행 취소 1회로 원래대로",
     PH + "const s0=SNP(); const ids=await range('k1','k5'); const st=await viaDlg(OPEN,{where:'all',w:2,c:'#FF0000',dash:'solid'});\n"
     "const okB=Q4.every(id=>{const b=BD(id); return KS(id)==='bottom,left,right,top'&&['top','right','bottom','left'].every(s=>isL(b[s],'#ff0000',2));})&&REST.every(id=>BD(id)===undefined);\n"
     "const got=Q4.map(BDS); await undo(1); const back=SNP()===s0;\n"
     "return (J(ids)===J(Q4)&&typeof st==='object'&&okB&&back)||J({ids,st,got,rest:REST.map(BDS),back});"),
    ("④ 페이지 표 전체(k1 → Shift k9) '모두' 2pt 뒤 2×2(k1~k5) '지우기' → 네 칸 border 키 없음 · 이웃 k3 · k6 left · k7 · k8 top 빠짐 · k9 그대로 · 실행 취소 1회 = '모두' 뒤 · 한 번 더 = 처음",
     PH + "const s0=SNP(); const i9=await range('k1','k9'); const st1=await viaDlg(OPEN,{where:'all',w:2,c:'#FF0000',dash:'solid'}); const s1=SNP();\n"
     "const ids=await range('k1','k5'); const st2=await viaDlg(OPEN,{where:'clear',w:2,c:'#FF0000',dash:'solid'}); const got={}; for(let i=1;i<=9;i++) got['k'+i]=KS('k'+i);\n"
     "const nokey=Q4.every(id=>!('border' in cellOf(id)));\n"
     "const want={k1:'',k2:'',k3:'bottom,right,top',k4:'',k5:'',k6:'bottom,right,top',k7:'bottom,left,right',k8:'bottom,left,right',k9:'bottom,left,right,top'};\n"
     "await undo(1); const b1=SNP()===s1; await undo(1); const back=SNP()===s0;\n"
     "return (i9.length===9&&typeof st1==='object'&&J(ids)===J(Q4)&&typeof st2==='object'&&J(got)===J(want)&&nokey&&b1&&back)||J({i9,st1,ids,st2,got,nokey,b1,back});"),
    ("⑤ 페이지 2×2 모양 '없음'(굵기 칸 꺼짐) '모두' → 네 칸 네 변 \"none\"(선 없음 명시) · 실행 취소",
     PH + "const s0=SNP(); const ids=await range('k1','k5'); const st=await viaDlg(OPEN,{where:'all',w:2,c:'#FF0000',dash:'none'});\n"
     "const okN=Q4.every(id=>{const b=BD(id); return KS(id)==='bottom,left,right,top'&&['top','right','bottom','left'].every(s=>b[s]==='none');}); const got=Q4.map(BDS);\n"
     "await undo(1); const back=SNP()===s0;\n"
     "return (J(ids)===J(Q4)&&typeof st==='object'&&st.dash==='none'&&st.wOff&&okN&&back)||J({ids,st,got,back});"),
    ("⑥ 페이지 2×2(k1~k5) 창으로 '바깥' 1.5pt 파랑 긴 점선 → k1 top·left · k2 top·right · k4 bottom·left · k5 bottom·right = {w:1.5, c:#0000ff, dash} · 실행 취소 → 다른 범위(k5~k9) 왼쪽 단추(data-bdlast) = 같은 결과 · 실행 취소",
     PH + "const s0=SNP(); const ids=await range('k1','k5'); const st=await viaDlg(OPEN,{where:'box',w:1.5,c:'#0000FF',dash:'dash'});\n"
     "const W2={k1:'left,top',k2:'right,top',k4:'bottom,left',k5:'bottom,right'}; const okA=Q4.every(id=>KS(id)===W2[id]&&Object.values(BD(id)).every(v=>isL(v,'#0000ff',1.5,'dash')));\n"
     "const A=J(Q4.map(BDS)); await undo(1); const b0=SNP()===s0; const ids2=await range('k5','k9'); await LAST(); const B=J(['k5','k6','k8','k9'].map(BDS)); await undo(1); const back=SNP()===s0;\n"
     "return (J(ids)===J(Q4)&&typeof st==='object'&&okA&&b0&&J(ids2)===J(['k5','k6','k8','k9'])&&A===B&&back)||J({ids,st,A,b0,ids2,B,back});"),
    ("⑦ 페이지 2×2 범위(k1~k5)를 고른 채 ▾ 창을 열면 범위 그대로(csel 4칸 · 칸 강조 4) → 창에서 '모두' 1pt 초록 = 네 칸 모두에 걸림 · 실행 취소",
     PH + "const s0=SNP(); const ids=await range('k1','k5'); C().setBorder({where:'all',w:1,c:'#00B050',dash:'solid'}); await w(80); await OPEN(); const open=await until(()=>dlgB(),3000);\n"
     "const idsD=PS.csel?[...PS.csel.ids].sort():[]; const hl=qa('#ed td.pg-csel').length, rg=document.body.classList.contains('pg-range');\n"
     "const b=dlgB()&&dlgB().querySelector('[data-nbd-w=\"all\"]'); if(b) b.click(); await w(500);\n"
     "const okB=Q4.every(id=>KS(id)==='bottom,left,right,top'&&['top','right','bottom','left'].every(s=>isL(BD(id)[s],'#00b050',1)))&&REST.every(id=>BD(id)===undefined);\n"
     "const idsA=PS.csel?[...PS.csel.ids].sort():[]; await undo(1); const back=SNP()===s0;\n"
     "return (J(ids)===J(Q4)&&!!open&&J(idsD)===J(Q4)&&hl===4&&rg&&!!b&&okB&&back)||J({ids,open:!!open,idsD,hl,rg,b:!!b,okB,got:Q4.map(BDS),idsA,back});"),
    ("  (정리) 페이지 저장 기다림", "await until(()=>!NexaPageEditor.S.dirty,10000); return !NexaPageEditor.S.dirty||'dirty';"),
]

# ---------------------------------------------------------------- 시트
SH0 = r"""const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s); const qa=(s)=>[...document.querySelectorAll(s)]; const J=(o)=>JSON.stringify(o);
const KD=(key,o,t)=>{const ev=new KeyboardEvent('keydown',{key,bubbles:true,cancelable:true,...(o||{})});(t||document).dispatchEvent(ev);return ev;};
await until(()=>window.NexaSheet&&NexaSheet.S&&NexaSheet.S.deck&&window.NexaColor&&q('#grid td[data-r]')&&q('#tools [data-t="borderlast"]'),15000); await w(300);
const N=NexaSheet,X=N.x,S=N.S; const sh=()=>X.sheet(); const ED=()=>X.ED();
const cell=(k)=>sh().cells[k]; const bd=(k)=>{const c=cell(k);return c&&typeof c==='object'?c.bd:undefined;};
const sel=async(r1,c1,r2,c2)=>{ED().focus();KD('Escape',{},ED());await w(100);X.selectRange({r1,c1,r2:r2==null?r1:r2,c2:c2==null?c1:c2});await w(150);};
const undo=async(k)=>{for(let i=0;i<(k||1);i++){const b=q('#undoBtn');if(b&&!b.disabled)b.click();await w(300);}};
const snap=()=>J(sh().cells)+J(sh().merges||null);
const undoTo=async(s0)=>{let k=0;while(k<8&&snap()!==s0){await undo();k++;}return k;};
const OPEN=async()=>{const b=q('#tools [data-t="border"]'); if(b) b.click(); await w(100);};
const LAST=async()=>{const b=q('#tools [data-t="borderlast"]'); if(b) b.click(); await w(500);};
const nm=(r,c)=>String.fromCharCode(65+c)+(r+1);
const K=(v)=>v==null?'':typeof v==='object'?Object.keys(v).sort().join(''):'s:'+String(v);
""" + DC + r"""
const isW=(x,c,wd,dash)=>!!x&&typeof x==='object'&&lo(x.c)===c&&+x.w===wd&&(dash?x.dash===dash:!x.dash);
"""
SH = [
    ("① 시트 도구줄 테두리 ▾(data-t=border) → 공용 창 · 구성 같음 · ② 모양 '없음' = 굵기 칸 꺼짐 · 문서 그대로",
     SH0 + "const s0=snap(); await sel(0,0); const r=await S12(OPEN,'sheet'); const same=snap()===s0; return (r.ok&&same)||J({...r,same});"),
    ("③ 시트 B2:C3 '모두' 2pt 빨강 실선 → B2 네 변 · C2 t r b · B3 l r b · C3 r b(소유 칸 - 위·왼쪽 칸의 b · r) = {c:#ff0000, w:2} · 실행 취소 1회로 원래대로",
     SH0 + "const s0=snap(); await sel(1,1,2,2); const st=await viaDlg(OPEN,{where:'all',w:2,c:'#FF0000',dash:'solid'});\n"
     "const B2=bd('B2'),C2=bd('C2'),B3=bd('B3'),C3=bd('C3'); const R=(v,ks)=>ks.split('').every(s=>isW(v&&v[s],'#ff0000',2));\n"
     "const okBd=K(B2)==='blrt'&&R(B2,'tlrb')&&K(C2)==='brt'&&R(C2,'trb')&&K(B3)==='blr'&&R(B3,'lrb')&&K(C3)==='br'&&R(C3,'rb');\n"
     "await undo(1); const back=snap()===s0;\n"
     "return (typeof st==='object'&&okBd&&back)||J({st,B2,C2,B3,C3,back});"),
    ("④⑤ 시트 B2:D4 '모두' 2pt 뒤 B2:C3 '지우기' → 네 칸 bd 없음 · D2 t r b · D3 · C4 · D4 r b · B4 l r b(맞닿은 변은 지운 칸이 갖고 있었음) · 실행 취소 = '모두' 뒤 · 같은 자리 모양 '없음' '모두' = 지우기와 같은 결과 · 실행 취소로 처음",
     SH0 + "const s0=snap(); await sel(1,1,3,3); const st1=await viaDlg(OPEN,{where:'all',w:2,c:'#FF0000',dash:'solid'}); const sA=snap();\n"
     "await sel(1,1,2,2); const st2=await viaDlg(OPEN,{where:'clear',w:2,c:'#FF0000',dash:'solid'}); const sC=snap(); const got={}; for(const k of ['B2','C2','D2','B3','C3','D3','B4','C4','D4']) got[k]=K(bd(k));\n"
     "const want={B2:'',C2:'',D2:'brt',B3:'',C3:'',D3:'br',B4:'blr',C4:'br',D4:'br'};\n"
     "await undo(1); const bA=snap()===sA; await sel(1,1,2,2); const st3=await viaDlg(OPEN,{where:'all',w:2,c:'#FF0000',dash:'none'}); const sN=snap(); const gotN={}; for(const k of Object.keys(want)) gotN[k]=K(bd(k));\n"
     "const k=await undoTo(s0); const back=snap()===s0;\n"
     "return (typeof st1==='object'&&typeof st2==='object'&&J(got)===J(want)&&bA&&typeof st3==='object'&&st3.wOff&&sN===sC&&back)||J({st1,st2,got,bA,st3,gotN,same:sN===sC,k,back});"),
    ("⑥ 시트 B2:C3 창으로 '바깥' 1.5pt 파랑 긴 점선 → B2 t l · C2 t r · B3 b l · C3 b r = {c:#0000ff, w:1.5, dash} · 실행 취소 → E5:F6 왼쪽 단추(borderlast) = 같은 결과 · 실행 취소",
     SH0 + "const s0=snap(); await sel(1,1,2,2); const st=await viaDlg(OPEN,{where:'box',w:1.5,c:'#0000FF',dash:'dash'});\n"
     "const rel=(r0,c0)=>lo(J([0,1].map(i=>[0,1].map(j=>bd(nm(r0+i,c0+j))??null))));\n"
     "const W2={B2:'lt',C2:'rt',B3:'bl',C3:'br'}; const okA=Object.keys(W2).every(k=>K(bd(k))===W2[k]&&Object.values(bd(k)).every(v=>isW(v,'#0000ff',1.5,'dash')));\n"
     "const A=rel(1,1); await undo(1); const b0=snap()===s0; await sel(4,4,5,5); await LAST(); const B=rel(4,4); const k=await undoTo(s0); const back=snap()===s0;\n"
     "return (typeof st==='object'&&okA&&b0&&A===B&&back)||J({st,A,b0,B,k,back});"),
    ("⑧a 시트 H2 '모두' 0.5pt 빨강 실선 → bd 네 변 {c:#ff0000, w:0.5}(전에는 색 글 = 0.75) · H4 0.75pt = 색 글 '#ff0000' · 저장(dirty 끝) → 서버 덱도 같음",
     SH0 + "await sel(1,7); const st=await viaDlg(OPEN,{where:'all',w:0.5,c:'#FF0000',dash:'solid'}); const H2=bd('H2');\n"
     "await sel(3,7); const st2=await viaDlg(OPEN,{where:'all',w:0.75,c:'#FF0000',dash:'solid'}); const H4=bd('H4');\n"
     "const ok1=K(H2)==='blrt'&&['t','r','b','l'].every(s=>isW(H2[s],'#ff0000',0.5))&&typeof H4==='string'&&lo(H4)==='#ff0000';\n"
     "const saved=await until(()=>!S.dirty,10000); const dk=await (await fetch('/api/deck/zbcs')).json(); const sc=((dk.sheets||[])[0]||{}).cells||{}; const sH2=sc.H2&&sc.H2.bd, sH4=sc.H4&&sc.H4.bd;\n"
     "sessionStorage.setItem('zbc_h2',J({H2,H4}));\n"
     "return (typeof st==='object'&&typeof st2==='object'&&ok1&&!!saved&&J(sH2)===J(H2)&&J(sH4)===J(H4))||J({st,st2,H2,H4,saved,sH2,sH4});"),
]
SH2 = [
    ("⑧b 시트 다시 읽기 → H2 bd 네 변 w 0.5 그대로 · H4 색 글 그대로",
     SH0 + "const v=JSON.parse(sessionStorage.getItem('zbc_h2')||'null'); if(!v) return 'no saved h2'; const H2=bd('H2'), H4=bd('H4');\n"
     "const ok=J(H2)===J(v.H2)&&['t','r','b','l'].every(s=>isW(H2&&H2[s],'#ff0000',0.5))&&J(H4)===J(v.H4);\n"
     "return ok||J({H2,H4,v});"),
    ("① 대조 - 세 화면(slide · page · sheet) 테두리 창 구성 · 문구가 모두 같고 기대와 같음",
     SH0 + "const all=JSON.parse(localStorage.getItem('zbc_dlg')||'{}'); const n=['slide','page','sheet'].map(k=>all[k]?J(all[k]):null);\n"
     "const ok=n.every(Boolean)&&n[0]===n[1]&&n[1]===n[2]&&okInfo(all.slide);\n"
     "return ok||J({slide:all.slide,page:all.page,sheet:all.sheet});"),
    ("  (정리) 마지막 설정(nexa-last-colors) 되돌림 · 대조 기록 지움",
     r"""const l=sessionStorage.getItem('zbc_last'); if(l==='\u0000'||l==null) localStorage.removeItem('nexa-last-colors'); else localStorage.setItem('nexa-last-colors',l);
localStorage.removeItem('zbc_dlg'); sessionStorage.removeItem('zbc_h2'); sessionStorage.removeItem('zbc_last'); localStorage.removeItem('sheetZoom-zbcs');
await until(()=>!(window.NexaSheet&&NexaSheet.S&&NexaSheet.S.dirty),8000); return 'ok';""", True),
]


def steps(lst):
    out = []
    for x in lst:
        s = {"name": x[0], "js": x[1]}
        if len(x) > 2 and x[2]:
            s["dump"] = True
        out.append(s)
    return out

doc = {"base": "http://127.0.0.1:5667", "timeout": 600, "pages": [
    {"url": "/studio/#tbltest/1", "wait": 2500, "steps": [{"name": "덱 만들기 - zbc(렌더 표 e1 3×3 · 표 객체 e2 3×3 격자 끔) · zbcp(페이지 표 3×3) · zbcs(시트) · 마지막 설정 적어 둠", "js": SETUP}]},
    {"url": "/studio/#zbc/1", "wait": 3000, "steps": steps(SL)},
    {"url": "/studio/page.html?deck=zbcp", "wait": 3000, "steps": steps(PG)},
    {"url": "/studio/sheet.html?deck=zbcs", "wait": 3000, "steps": steps(SH)},
    {"url": "/studio/sheet.html?deck=zbcs", "wait": 3000, "steps": steps(SH2)},
]}
OUT.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
print("ok", OUT)
