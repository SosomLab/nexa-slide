# 0.26.8 슬라이드 표 맞닿은 변 해소(개발 feat/table-edges 36316e3 · e9fe694 · 1d1a965) → studio/tests/scenarios/tableedges_test.json
# 규칙(render.js resolveEdges ↔ common.resolve_edges): 명시 선(borders · 칸 bd · 굵기 0 = '없음') > 표 기본 선(본문 행 아래 rule · 격자) · 둘 다 명시면 굵은 쪽 · 같으면 위·왼쪽 칸.
# 편집기는 맞닿은 변을 위·왼쪽 칸의 B/R 로 한 번만 그리고(맞은편 T/L = 없음) · PPTX 는 두 칸(lnB↔lnT · lnR↔lnL) 모두에 같은 ln · 굵기 0 = w="0" + a:noFill.
#   ① 맞닿은 두 칸에 다른 선(0,0 R 빨강 1px · 0,1 L 파랑 3px → 파랑 3 · 같은 굵기 2 → 위·왼쪽 빨강)
#   ② 공용 테두리 창 2×2 '안쪽' 2pt → 맞닿은 변마다 한 줄(≈2.67px) · 실행 취소
#   ③ 합친 칸(1,1 가로 2칸) '바깥' → 바깥 네 변(위 = 합친 칸 T 또는 위 칸 B …) · 실행 취소
#   ④ 격자 켠 표 객체 - 칸 bd 네 변 빨강 2 가 격자 회색에 덮이지 않음(이웃 칸 B/R 포함)
#   ⑤ 굵기 0 변(덱 borders · 창 모양 '없음') → 그 변 위치에 선 없음(rule 이 있어도) · 실행 취소
#   ⑥ PPTX - ① 변이 두 칸 같은 ln · ⑤ 변 a:noFill · ④ 칸 bd 두 칸 같은 ln · 줄바꿈 칸 a:p 2개
# PPTX 대조는 ln 태그 이름(lnT/B/L/R)을 a:ln 으로 맞춘 뒤 비교한다(굵기 · 색 · 종류만 같으면 같은 선).
# 덱 = zte(이 시나리오 전용). 마지막 테두리 설정(nexa-last-colors)은 처음에 적어 두고 끝에 되돌린다.
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
SC = ROOT / "studio" / "tests" / "scenarios"
OUT = SC / "tableedges_test.json"

# 슬라이드 도우미 앞부분 = clip224 PG-160a 의 stub · goS · EL · E · undo · esc(mk_bordercommon 과 같은 길)
src = json.loads((SC / "clip224_ui_test.json").read_text(encoding="utf-8"))
def body(prefix, cut):
    for p in src["pages"]:
        for s in p["steps"]:
            if s["name"].startswith(prefix):
                js = s["js"]; i = js.find(cut); assert i > 0, (prefix, cut); return js[:i] + "\n"
    raise SystemExit("없음 " + prefix)
SLP = body("PG-160a", "\nawait goS(1);").replace("zc24slide", "zte")

SETUP = r"""const put=async(id,d)=>(await fetch('/api/deck/'+id,{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)})).status;
const T2=(id,extra)=>({id,type:'table',x:60,y:60,w:400,h:160,header:false,rows:[['a','b'],['c','d']],...(extra||{})});
const RD=['#FF0000',2];
const sl={title:'맞닿은 변',slides:[
 {id:'s1',elements:[T2('e1',{rows:[['가\n나','b'],['c','d']],borders:[[0,0,'R','#FF0000',1],[0,1,'L','#0000FF',3],[1,0,'R','#FF0000',2],[1,1,'L','#0000FF',2]]})]},
 {id:'s2',elements:[T2('e2')]},
 {id:'s3',elements:[{id:'e3',type:'table',x:60,y:60,w:480,h:180,header:false,rows:[['a','b','c'],['d','e',''],['g','h','i']],merge:[[1,1,1,2]]}]},
 {id:'s4',elements:[{id:'e4',type:'table-obj',x:60,y:60,w:400,h:160,cols:[{w:1},{w:1}],style:{gridLines:true,header:false},
   rows:[{cells:[{v:'a',bd:{T:RD,B:RD,L:RD,R:RD}},'b']},{cells:['c',{v:'d',bd:{T:RD,B:RD,L:RD,R:RD}}]}]}]},
 {id:'s5',elements:[T2('e5',{borders:[[0,0,'B','',0]]})]}]};
const a=await put('zte',sl);
localStorage.setItem('zte_last', localStorage.getItem('nexa-last-colors')==null?'\u0000':localStorage.getItem('nexa-last-colors'));
return a===200||JSON.stringify({a});"""

# 창(mk_bordercommon DC 일부) · 칸 고르기(mk_bordercommon SB 일부) · 칸 div 찾기(mk_tblborder TD) · 계산 스타일 읽기
SB = r"""
const C=()=>window.NexaColor; const dlgB=()=>document.querySelector('.menu.nx-border');
const viaDlg=async(open,v)=>{C().setBorder(v); await w(80); await open(); if(!await until(()=>dlgB(),3000)) return 'no dialog'; const d=dlgB(), ds=d.querySelector('select[data-nbd="dash"]'), ws=d.querySelector('select[data-nbd="w"]');
 const st={dash:ds&&ds.value,w:ws&&ws.value,wOff:!!(ws&&ws.disabled)}; const b=d.querySelector('[data-nbd-w="'+v.where+'"]'); if(!b) return 'no where '+v.where; b.click(); await w(500); return dlgB()?'still open':st;};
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
const TD=(id,r,c)=>{const el=EL(id); if(!el||!E(id)) return null; const rows=(el.rows||[]).map(x=>Array.isArray(x)?x:((x&&x.cells)||[])); const nr=rows.length, nc=Math.max(1,...rows.map(x=>x.length)); const ms=el.type==='table'?(el.merge||[]).map(m=>[+m[0],+m[1],+m[2]||1,+m[3]||1]):[]; rows.forEach((row,i)=>row.forEach((x,j)=>{if(x&&typeof x==='object'&&Array.isArray(x.span)) ms.push([i,j,+x.span[0]||1,+x.span[1]||1]);}));
 const skip=new Set(); ms.forEach(([a,b,rs,cs])=>{for(let p=0;p<rs;p++) for(let k=0;k<cs;k++) if(p||k) skip.add((a+p)+','+(b+k));}); const cells=[...E(id).querySelectorAll('.rs-cell')]; let n=0; for(let i=0;i<nr;i++) for(let j=0;j<nc;j++){ if(skip.has(i+','+j)) continue; if(i===r&&j===c) return cells[n]||null; n++; } return null;};
const KN={T:'Top',R:'Right',B:'Bottom',L:'Left'};
const SD=(id,r,c)=>{const td=TD(id,r,c); if(!td) return null; const s=getComputedStyle(td), o={}; for(const k of 'TRBL'){ const st=s['border'+KN[k]+'Style'], wd=st==='none'?0:(parseFloat(s['border'+KN[k]+'Width'])||0); o[k]={w:wd,c:wd?s['border'+KN[k]+'Color']:''}; } return o;};
const RED='rgb(255, 0, 0)', BLUE='rgb(0, 0, 255)';
const near=(v,x)=>!!v&&Math.abs(v.w-x)<=0.7;
const is=(v,x,col)=>near(v,x)&&v.c===col;
const none=(v)=>!!v&&v.w===0;
"""
SL0 = SLP + SB

ZIP = r"""
const ex=await (await fetch('/api/export/zte',{method:'POST'})).json(); if(!ex.url) return J({ex}); const buf=new Uint8Array(await (await fetch(ex.url)).arrayBuffer());
const dv=new DataView(buf.buffer); const files={}; let p=0; while(p+30<buf.length&&dv.getUint32(p,true)===0x04034b50){ const m=dv.getUint16(p+8,true), cs=dv.getUint32(p+18,true), nl=dv.getUint16(p+26,true), xl=dv.getUint16(p+28,true); const nm=new TextDecoder().decode(buf.slice(p+30,p+30+nl)); const st=p+30+nl+xl; files[nm]={m,d:buf.slice(st,st+cs)}; p=st+cs; }
const txt=async(n)=>{const f=files[n]; if(!f) return ''; if(f.m===0) return new TextDecoder().decode(f.d); const s=new Blob([f.d]).stream().pipeThrough(new DecompressionStream('deflate-raw')); return await new Response(s).text();};
const XS=new XMLSerializer();
const grid=(x)=>{const d=new DOMParser().parseFromString(x,'application/xml'); const t=d.getElementsByTagName('a:tbl')[0]; if(!t) return null; return [...t.getElementsByTagName('a:tr')].map(tr=>[...tr.getElementsByTagName('a:tc')].map(tc=>{const pr=tc.getElementsByTagName('a:tcPr')[0]; const o={p:tc.getElementsByTagName('a:p').length};
 for(const s of 'TBLR'){ const ln=pr&&pr.getElementsByTagName('a:ln'+s)[0]; o[s]=ln?XS.serializeToString(ln).replace(/ xmlns(:\w+)?="[^"]*"/g,'').replace(/(<\/?a:ln)[TBLR]\b/g,'$1'):null; } return o;}));};
const NOF='<a:ln w="0"><a:noFill/></a:ln>';
"""

SL = [
    ("① 렌더 표 e1 - 0,0 R 빨강 1px · 0,1 L 파랑 3px → 그 변은 한 줄(0,0 border-right 3px 파랑 · 0,1 border-left 없음) · 같은 굵기(1,0 R 빨강 2 · 1,1 L 파랑 2) → 위·왼쪽(빨강 2) 한 줄",
     SL0 + "await goS(1); await esc(); await w(200); const a=SD('e1',0,0), b=SD('e1',0,1), c=SD('e1',1,0), d=SD('e1',1,1);\n"
     "const ok=is(a.R,3,BLUE)&&none(b.L)&&is(c.R,2,RED)&&none(d.L); return ok||J({a,b,c,d});"),
    ("② 렌더 표 e2 2×2 공용 테두리 창(분리형 '테두리' ▾) '안쪽' 2pt 빨강 → 맞닿은 변마다 border ≈2.67px 하나(0,0 R·B · 0,1 B · 1,0 R 에만 · 맞은편 T/L 없음) · 실행 취소 1회로 처음",
     SL0 + "await goS(2); const s0=SNAP('e2'); if(!await selT('e2')) return 'no select'; await dragCells('e2',[0,0],[1,1]); const ks=keys();\n"
     "const st=await viaDlg(OPEN,{where:'inner',w:2,c:'#FF0000',dash:'solid'}); await w(300); const a=SD('e2',0,0), b=SD('e2',0,1), c=SD('e2',1,0), d=SD('e2',1,1), bs=EL('e2').borders;\n"
     "const ok=is(a.R,2.67,RED)&&is(a.B,2.67,RED)&&none(b.L)&&is(b.B,2.67,RED)&&none(c.T)&&is(c.R,2.67,RED)&&none(d.T)&&none(d.L);\n"
     "await undo(1); await w(200); const back=SNAP('e2')===s0;\n"
     "return (ks.length===4&&typeof st==='object'&&ok&&back)||J({ks,st,bs,a,b,c,d,back});"),
    ("③ 합친 칸(e3 1,1 가로 2칸) 하나를 골라 '바깥' 2pt 빨강 → 바깥 네 변이 보임(위 = 합친 칸 T 또는 위 칸 0,1·0,2 B · 왼쪽 = 합친 칸 L 또는 1,0 R · 오른쪽 · 아래 = 합친 칸 R·B 또는 아래 칸 T) · 실행 취소",
     SL0 + "await goS(3); const s0=SNAP('e3'); if(!await selT('e3')) return 'no select'; await tapCell('e3',1,1); const ks=keys();\n"
     "const st=await viaDlg(OPEN,{where:'box',w:2,c:'#FF0000',dash:'solid'}); await w(300); const m=SD('e3',1,1), u1=SD('e3',0,1), u2=SD('e3',0,2), lf=SD('e3',1,0), d1=SD('e3',2,1), d2=SD('e3',2,2), bs=EL('e3').borders;\n"
     "const h=(v)=>is(v,2.67,RED); const okT=h(m.T)||(h(u1.B)&&h(u2.B)), okL=h(m.L)||h(lf.R), okR=h(m.R), okB=h(m.B)||(h(d1.T)&&h(d2.T));\n"
     "const dbl=(h(m.T)&&(h(u1.B)||h(u2.B)))||(h(m.L)&&h(lf.R))||(h(m.B)&&(h(d1.T)||h(d2.T)));\n"
     "await undo(1); await w(200); const back=SNAP('e3')===s0;\n"
     "return (typeof st==='object'&&okT&&okL&&okR&&okB&&!dbl&&back)||J({ks,st,bs,okT,okL,okR,okB,dbl,m,u1,u2,lf,d1,d2,back});"),
    ("④ 격자 켠 표 객체 e4(gridLines · 0,0 · 1,1 칸 bd 네 변 빨강 2) → 칸 선 네 변이 빨강(0,0 T·L·B·R · 1,1 의 위 = 0,1 B · 왼쪽 = 1,0 R · 1,1 B·R) · 격자 회색에 덮이지 않음 · 격자는 다른 변에 그대로",
     SL0 + "await goS(4); await esc(); await w(200); const a=SD('e4',0,0), b=SD('e4',0,1), c=SD('e4',1,0), d=SD('e4',1,1);\n"
     "const ok=['T','L','B','R'].every(k=>is(a[k],2,RED))&&none(b.L)&&none(c.T)&&is(b.B,2,RED)&&is(c.R,2,RED)&&none(d.T)&&none(d.L)&&is(d.B,2,RED)&&is(d.R,2,RED);\n"
     "const grid=near(b.T,1)&&b.T.c!==RED&&near(b.R,1)&&b.R.c!==RED; return ok&&grid||J({ok,grid,a,b,c,d});"),
    ("⑤ 굵기 0 변 - 렌더 표 e5 borders [0,0,B,'',0] → 0,0 아래 · 1,0 위 선 없음(본문 행 아래 rule 이 있어도 · 0,1 아래는 rule 1px) · 창 모양 '없음' 0,1 '아래' → 0,1 아래 · 1,1 위 선 없음 · 실행 취소",
     SL0 + "await goS(5); const s0=SNAP('e5'); await esc(); await w(200); const a=SD('e5',0,0), c=SD('e5',1,0), b0=SD('e5',0,1);\n"
     "const ok1=none(a.B)&&none(c.T)&&near(b0.B,1);\n"
     "if(!await selT('e5')) return 'no select'; await tapCell('e5',0,1); const ks=keys(); const st=await viaDlg(OPEN,{where:'bottom',w:2,c:'#FF0000',dash:'none'}); await w(300);\n"
     "const b=SD('e5',0,1), d=SD('e5',1,1), bs=EL('e5').borders; const z=(bs||[]).some(x=>x[0]===0&&x[1]===1&&String(x[2]).includes('B')&&+x[4]===0);\n"
     "const ok2=none(b.B)&&none(d.T)&&z; await undo(1); await w(200); const back=SNAP('e5')===s0;\n"
     "return (ok1&&J(ks)===J(['0,1'])&&typeof st==='object'&&st.dash==='none'&&ok2&&back)||J({ok1,a,c,b0,ks,st,bs,b,d,ok2,back});"),
    ("⑥ 내보낸 PPTX - ① 변 두 칸 같은 ln(0,0 lnR = 0,1 lnL = 3px 파랑 · 1,0 lnR = 1,1 lnL = 2px 빨강) · 줄바꿈 칸(가\\n나) a:p 2개 · ⑤ 변 0,0 lnB = 1,0 lnT = noFill · ④ 칸 bd 두 칸 같은 ln(빨강)",
     SL0 + "await esc(); await until(()=>!S.dirty,10000); await w(500);\n" + ZIP +
     "const g1=grid(await txt('ppt/slides/slide1.xml')), g4=grid(await txt('ppt/slides/slide4.xml')), g5=grid(await txt('ppt/slides/slide5.xml')); if(!g1||!g4||!g5) return J({files:Object.keys(files).length,g1:!!g1,g4:!!g4,g5:!!g5});\n"
     "const r1=g1[0][0].R===g1[0][1].L&&/w=\"28575\"/.test(g1[0][0].R)&&/0000FF/i.test(g1[0][0].R), r2=g1[1][0].R===g1[1][1].L&&/w=\"19050\"/.test(g1[1][0].R)&&/FF0000/i.test(g1[1][0].R), np=g1[0][0].p===2&&g1[0][1].p===1;\n"
     "const r5=g5[0][0].B===NOF&&g5[1][0].T===NOF&&g5[0][1].B!==NOF, r4=g4[0][0].B===g4[1][0].T&&/FF0000/i.test(g4[0][0].B)&&g4[0][0].R===g4[0][1].L&&/FF0000/i.test(g4[0][0].R)&&g4[0][1].B===g4[1][1].T&&/FF0000/i.test(g4[1][1].T)&&g4[1][0].R===g4[1][1].L&&/FF0000/i.test(g4[1][1].L);\n"
     "return r1&&r2&&np&&r5&&r4||J({r1,r2,np,r5,r4,s1:[g1[0][0],g1[0][1],g1[1][0].R,g1[1][1].L],s5:[g5[0][0].B,g5[1][0].T,g5[0][1].B],s4:[g4[0][0].B,g4[1][0].T,g4[0][1].B,g4[1][1].T]});"),
    ("  (정리) 마지막 설정(nexa-last-colors) 되돌림",
     r"""const l=localStorage.getItem('zte_last'); if(l!=null){ if(l==='\u0000') localStorage.removeItem('nexa-last-colors'); else localStorage.setItem('nexa-last-colors',l); localStorage.removeItem('zte_last'); }
await until(()=>!NexaStudioLink.S.dirty,10000); return 'ok';""", True),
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
    {"url": "/studio/#tbltest/1", "wait": 2500, "steps": [{"name": "덱 만들기 - zte(① 다른 선 맞닿은 두 칸 · ② 2×2 · ③ 합친 칸 3×3 · ④ 격자 켠 표 객체 칸 bd · ⑤ 굵기 0) · 마지막 설정 적어 둠", "js": SETUP}]},
    {"url": "/studio/#zte/1", "wait": 3000, "steps": steps(SL)},
]}
OUT.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
print("ok", OUT)
