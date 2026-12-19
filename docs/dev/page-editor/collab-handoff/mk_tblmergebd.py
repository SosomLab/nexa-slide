# PG-191 · PG-192 - 슬라이드 표 합친 칸 바깥 변(PPTX 를 화면에 맞춤) · 격자 켠 표 객체의 예전 ▢▾ 항목 → studio/tests/scenarios/tblmergebd_test.json
# 도우미(selRows · openBd · TD · CS · sides 등)는 mk_tblborder.py 의 것을 그대로 쓴다(만들 때 읽어 옴)
# 0.26.7: 예전 ▢▾ 항목(모든 변 · 테두리 지우기)은 없어지고 공용 테두리 창(.menu.nx-border)의 '모두' · '지우기' 로 - 도우미 openBd · setLn · apply 는 mk_tblborder 의 것
import json, re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
SC = ROOT / "studio" / "tests" / "scenarios"
OUT = SC / "tblmergebd_test.json"

src = json.loads((SC / "tblborder_test.json").read_text(encoding="utf-8"))
def first_step(prefix):
    for p in src["pages"]:
        for s in p["steps"]:
            if s["name"].startswith(prefix): return s["js"]
    raise SystemExit("없음 " + prefix)
# ① 단계 앞부분(도우미 + goS(1)) = SL0
js1 = first_step("①"); i = js1.index("await goS(1);\n"); SL0 = js1[:i].replace("ztbd", "ztmb") + "await goS(1);\n"

# 예전 항목(라벨로 찾음) · 표 PPTX 꺼내기
SB = r"""
const cellBds=(el)=>(el.rows||[]).flatMap(x=>((x&&x.cells)||x||[])).filter(c=>c&&typeof c==='object'&&c.bd).length;
const pptx=async(id)=>{const ex=await (await fetch('/api/export/'+id,{method:'POST'})).json(); if(!ex.url) return {err:ex}; const buf=new Uint8Array(await (await fetch(ex.url)).arrayBuffer());
 const dv=new DataView(buf.buffer); const files={}; let p=0; while(p+30<buf.length&&dv.getUint32(p,true)===0x04034b50){ const m=dv.getUint16(p+8,true), cs=dv.getUint32(p+18,true), nl=dv.getUint16(p+26,true), xl=dv.getUint16(p+28,true); const nm=new TextDecoder().decode(buf.slice(p+30,p+30+nl)); const st=p+30+nl+xl; files[nm]={m,d:buf.slice(st,st+cs)}; p=st+cs; }
 const txt=async(n)=>{const f=files[n]; if(!f) return ''; if(f.m===0) return new TextDecoder().decode(f.d); const s=new Blob([f.d]).stream().pipeThrough(new DecompressionStream('deflate-raw')); return await new Response(s).text();};
 return {txt};};
const A='http://schemas.openxmlformats.org/drawingml/2006/main';
const grid=(xml)=>{const d=new DOMParser().parseFromString(xml,'application/xml'); return [...d.getElementsByTagNameNS(A,'tr')].map(tr=>[...tr.children].filter(x=>x.localName==='tc').map(tc=>{const pr=[...tc.children].find(x=>x.localName==='tcPr'); const o={h:tc.getAttribute('hMerge'),v:tc.getAttribute('vMerge')};
 for(const k of ['lnT','lnB','lnL','lnR']){const ln=pr&&[...pr.children].find(x=>x.localName===k); if(!ln) continue; const clr=ln.getElementsByTagNameNS(A,'srgbClr')[0], ds=ln.getElementsByTagNameNS(A,'prstDash')[0], nf=ln.getElementsByTagNameNS(A,'noFill')[0]; o[k]={w:ln.getAttribute('w'),c:clr&&clr.getAttribute('val'),d:ds&&ds.getAttribute('val'),nf:!!nf};}
 return o;}));};
"""
SL0 = SL0 + SB

SETUP = r"""const put=async(id,d)=>(await fetch('/api/deck/'+id,{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)})).status;
const sl={title:'합친 칸 테두리',slides:[
 {id:'s1',elements:[{id:'e1',type:'table-obj',x:60,y:60,w:400,h:120,cols:[{w:1},{w:1}],style:{gridLines:true,header:false},borders:[[0,1,'B','#0000FF',2]],rows:[{cells:[{v:'a',bd:{T:['#00AA00',2]}},'b']},{cells:['c','d']}]}]},
 {id:'s2',elements:[{id:'e2',type:'table',x:60,y:60,w:480,h:120,header:false,rows:[['a','b','c'],['1','2','3']],merge:[[0,0,1,2]],borders:[[0,0,'R','#FF0000',3],[0,1,'B','#0000FF',3]]}]},
 {id:'s3',elements:[{id:'e3',type:'table',x:60,y:60,w:480,h:180,header:false,rows:[['m','',''],['','','x'],['y','z','w']],merge:[[0,0,2,2]],borders:[[0,0,'TBLR','#C00000',2,'dash']]}]}]};
const a=await put('ztmb',sl); sessionStorage.clear(); localStorage.removeItem('nexa-lang');
return a===200||JSON.stringify({a});"""

SL = [
    ("① 격자 켠 표 객체(e1) 2×2 를 고르고 셀 테두리 ▾ 공용 창 '모두'(0.75pt = 1px 실선 · 색 기본) = 덧씌우기 borders 에 네 칸 TBLR [r, c, BLRT, '', 1] 넷만(0,1 의 옛 아래 선 항목은 대신됨) · 칸 bd 는 새로 안 생김(0,0 의 옛 bd 는 그대로 - 덧씌우기가 덮음) · 화면 0,0 오른쪽 변이 보임(1px 이상)",
     SL0 + "const n=await selRows('e1',0,1); if(!(await openBd())) return J({n,menu:false}); const sl=await setLn(0.75,'solid'); const hit=await apply('all'); const el=EL('e1'), m=sides(el.borders);\n"
     "const c0=el.rows[0].cells[0]; const ok=['0,0','0,1','1,0','1,1'].every(k=>m[k]&&m[k].s==='BLRT'&&m[k].c===''&&m[k].w===1&&m[k].d==='')&&(el.borders||[]).length===4&&cellBds(el)===1&&c0&&J(c0.bd)===J({T:['#00AA00',2]}); const a=CS(TD('e1',0,0)); const vis=!/none|0px/.test(a.R);\n"
     "await esc(); await undo(1); return n===4&&sl&&hit&&ok&&vis||J({n,sl,hit,m,bds:cellBds(el),c0,a});"),
    ("② 같은 표 첫 행을 창의 '지우기' = 칸 수준 설정 없앰 - 0,0 칸 bd(초록 위 선)와 덧씌우기 0,1 아래 선 둘 다 없어짐 · 실행 취소 한 번 = 둘 다 돌아옴",
     SL0 + "const n=await selRows('e1',0,0); await openBd(); const hit=await apply('clear'); const el=EL('e1'); const c0=el.rows[0].cells[0];\n"
     "const ok=!(c0&&typeof c0==='object'&&c0.bd)&&!(el.borders||[]).some(x=>+x[0]===0); await esc(); await undo(1); await w(300); const e2=EL('e1'), c2=e2.rows[0].cells[0];\n"
     "const back=c2&&c2.bd&&J(c2.bd.T)===J(['#00AA00',2])&&(e2.borders||[]).some(x=>+x[0]===0&&+x[1]===1&&x[2]==='B'); return n===2&&hit&&ok&&back||J({n,hit,c0,b:el.borders,c2,b2:e2.borders});"),
    ("③ PPTX - 2장 재현 표(merge [0,0,1,2] = 0행 가로 2칸 · borders 0,0 R 빨강 3 · 0,1 B 파랑 3) = 합친 영역 끝 칸(0,1 hMerge) lnR 빨강 FF0000 28575(3px) · 그 칸 lnB 는 파랑이 아닌 ECE8E8(원점의 기본 아래 선) · 0,2 lnR 빨강 없음(원점 0,0 의 안쪽 lnR 은 옛 XML 그대로 - DP) / 3장 2×2 합친 칸 네 변 긴 점선 = 바닥 칸 0,0 · 0,1 lnT · 1,0 · 1,1 lnB · 0,0 · 1,0 lnL · 0,1 · 1,1 lnR 모두 dash",
     SL0 + "await esc(); await w(800); await until(()=>!S.dirty,10000); const P=await pptx('ztmb'); if(P.err) return J(P.err); const g2=grid(await P.txt('ppt/slides/slide2.xml')), g3=grid(await P.txt('ppt/slides/slide3.xml'));\n"
     "const r0=g2[0]||[]; const end=r0[1]||{}, org=r0[0]||{}, out=r0[2]||{}; const red=(x)=>x&&x.c==='FF0000';\n"
     "const ok2=end.h==='1'&&red(end.lnR)&&end.lnR.w==='28575'&&end.lnB&&end.lnB.c==='ECE8E8'&&!red(out.lnR);\n"
     "const D=(r,c,k)=>g3[r]&&g3[r][c]&&g3[r][c][k]&&g3[r][c][k].d==='dash'; const ok3=D(0,0,'lnT')&&D(0,1,'lnT')&&D(1,0,'lnB')&&D(1,1,'lnB')&&D(0,0,'lnL')&&D(1,0,'lnL')&&D(0,1,'lnR')&&D(1,1,'lnR')&&!D(2,0,'lnB');\n"
     "return ok2&&ok3||J({r0,g3:g3.slice(0,2)});"),
    ("(info) ③ 2장 재현 표 0행 칸 변 값(덮인 칸 lnB 기본값 기록용)",
     SL0 + "const P=await pptx('ztmb'); if(P.err) return J(P.err); return J(grid(await P.txt('ppt/slides/slide2.xml'))[0]);"),
]

def steps(lst):
    return [dict({"name": n, "js": js}, **({"dump": True} if "(info)" in n else {})) for n, js in lst]

doc = {"base": "http://127.0.0.1:5667", "timeout": 600, "pages": [
    {"url": "/studio/#tbltest/1", "wait": 2500, "steps": [{"name": "덱 만들기 - ztmb(격자 켠 표 객체 2×2(0,0 bd · 0,1 borders) · 재현 표 merge 가로 3칸 · 2×2 합친 칸 점선 네 변)", "js": SETUP}]},
    {"url": "/studio/#ztmb/1", "wait": 3000, "steps": steps(SL)},
]}
OUT.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
print("ok", OUT)
