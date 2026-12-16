# PG-188 확대별 쪽 나눔 같음(info) → studio/tests/scenarios/hold/zoomflow_test.json
# 덱 zcrlong(1:2 · 13쪽 · 각주 · 표) · zcrfn(2:1 · 각주) 을 배율 1 → 0.5 → 1.5 → 2 로 다시 열어(localStorage nexaPageZoom + 다시 읽기)
# 쪽 수 · 밀린 블록(margin-top 이 0 이 아닌 것) · 나뉜 문단 id 목록 · 배율(rect 너비 / offsetWidth)을 덤프하고 끝에 100% 와 견준다
import json
from pathlib import Path

OUT = Path(__file__).resolve().parents[4] / "studio" / "tests" / "scenarios" / "hold" / "zoomflow_test.json"
SIG = r"""const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s);
await until(()=>window.NexaPageEditor&&window.NexaPageEditor.S&&q('#ed > [data-id]')&&document.body.dataset.ready==='1',20000); const PF=window.NexaPagePerf;
const settle=async()=>{let n=-1,k=0; for(let i=0;i<80&&k<5;i++){await w(150); if(PF.runs===n)k++; else {k=0; n=PF.runs;}}}; await settle();
const ed=q('#ed'); const sig={zoom:localStorage.getItem('nexaPageZoom'), ratio:+(ed.getBoundingClientRect().width/(ed.offsetWidth||1)).toFixed(5), pages:document.querySelectorAll('#sheets > .pg-sheet').length,
 push:[...document.querySelectorAll('#ed > [data-id]')].filter(e=>parseFloat(getComputedStyle(e).marginTop)>0.5||parseFloat(getComputedStyle(e).marginTop)<-0.5).map(e=>e.dataset.id),
 split:[...document.querySelectorAll('#ed .pg-colpart, #ed > [data-id].pg-split')].map(e=>(e.closest('[data-id]')||e).dataset.id), passes:PF.passes, changed:PF.changed};
const k='__zf_'+location.search; const all=JSON.parse(sessionStorage.getItem(k)||'{}'); all[sig.zoom]=sig; sessionStorage.setItem(k,JSON.stringify(all)); return JSON.stringify(sig);"""


def page(deck):
    steps = []
    for z in ("1", "0.5", "1.5", "2"):
        steps.append({"name": f"{deck} 배율 {z} 로 다시 열기", "js": f"localStorage.setItem('nexaPageZoom','{z}'); setTimeout(()=>location.reload(),80); return true;"})
        steps.append({"name": f"(dump) {deck} 배율 {z} - 쪽 수 · 밀린 블록 · 나뉜 블록 · 배율", "dump": True, "js": SIG})
    steps.append({"name": f"(dump) {deck} 100% 와 견줌(같으면 same) · 배율 1 로 되돌림", "dump": True,
                  "js": r"""const k='__zf_'+location.search; const all=JSON.parse(sessionStorage.getItem(k)||'{}'); const b=all['1']; const out={};
for(const z of ['0.5','1.5','2']){const a=all[z]; if(!a||!b){out[z]='없음'; continue;} out[z]=(a.pages===b.pages&&JSON.stringify(a.push)===JSON.stringify(b.push)&&JSON.stringify(a.split)===JSON.stringify(b.split))?'same':{pages:[b.pages,a.pages],pushOnlyBase:b.push.filter(x=>!a.push.includes(x)),pushOnlyZ:a.push.filter(x=>!b.push.includes(x)),split:[b.split.length,a.split.length]};}
localStorage.setItem('nexaPageZoom','1'); sessionStorage.removeItem(k); return JSON.stringify(out);"""})
    return {"url": f"/studio/page.html?deck={deck}", "wait": 2500, "steps": steps}


#  뒤쪽 쪽의 자리(PG-188 보완 · edScale) - zcrlong 의 둘째 · 열째 쪽 블록에 쪽 기준(rel page) 개체 y 50mm 를 서버로 넣고 다시 열어
#  화면 자리(개체 위 - 그 쪽 위)/mm 가 50 에서 얼마나 벗어나는지 · 각주 칸 아래 끝 ~ 쪽 아래 끝(mm)이 쪽마다 얼마나 퍼지는지를 덤프 · 끝에 개체를 걷는다
LATE_X = r"""const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s);
await until(()=>window.NexaPageEditor&&window.NexaPageEditor.S&&q('#ed > [data-id]')&&document.body.dataset.ready==='1',20000); const PF=window.NexaPagePerf;
const settle=async()=>{let n=-1,k=0; for(let i=0;i<80&&k<5;i++){await w(150); if(PF.runs===n)k++; else {k=0; n=PF.runs;}}}; await settle();
const S=window.NexaPageEditor.S; const shs=()=>[...document.querySelectorAll('#sheets > .pg-sheet')]; const mmpx=()=>shs()[0].getBoundingClientRect().width/S.box.w;
const sheetOf=(y)=>shs().findIndex(s=>{const b=s.getBoundingClientRect();return y>=b.top-1&&y<=b.bottom+1;});
const ext=async(f)=>{const r=await fetch('/api/deck/'+S.id,{cache:'no-store'});const v=r.headers.get('X-Deck-Version');const d=await r.json();f(d);const p=await fetch('/api/deck/'+S.id+'?base='+v+'&merge=1',{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)});return p.status;};
"""


def page_late():
    put = LATE_X + r"""localStorage.setItem('nexaPageZoom','1');
const at=(k)=>[...document.querySelectorAll('#ed > [data-id]')].find(e=>e.classList.contains('pg-p')&&sheetOf(e.getBoundingClientRect().top)===k);
const a1=at(1), a9=at(9); if(!a1||!a9) return '쪽 2 · 10 의 블록 없음 '+shs().length;
const st=await ext((d)=>{d.objects=(d.objects||[]).filter(o=>!/^zq/.test(o.id)); for(const [id,a] of [['zq1',a1],['zq9',a9]]) d.objects.push({id,type:'shape',shape:'rect',anchor:a.dataset.id,rel:'page',x:20,y:50,w:10,h:10});});
setTimeout(()=>location.reload(),80); return st<300||'PUT '+st;"""
    dump = LATE_X + r"""const m=mmpx(), ed=q('#ed'), cs=getComputedStyle(ed); const out={ratioRound:+(ed.getBoundingClientRect().width/ed.offsetWidth).toFixed(5), ratioExact:+(ed.getBoundingClientRect().width/parseFloat(cs.width)).toFixed(5), pages:shs().length, obj:{}};
for(const id of ['zq1','zq9']){const e=[...document.querySelectorAll('.pg-obj')].find(x=>x.dataset.id===id); if(!e){out.obj[id]='없음';continue;} const r=e.getBoundingClientRect(), k=sheetOf(r.top), sh=shs()[k].getBoundingClientRect(); out.obj[id]={sheet:k, yMm:+((r.top-sh.top)/m).toFixed(3), errMm:+((r.top-sh.top)/m-50).toFixed(3)};}
const fb=[...document.querySelectorAll('.pg-fnotes[data-page]')].map(f=>{const r=f.getBoundingClientRect(), k=sheetOf(r.bottom-1); if(k<0) return null; const sh=shs()[k].getBoundingClientRect(); return [k, +((sh.bottom-r.bottom)/m).toFixed(3)];}).filter(Boolean);
const vs=fb.map(x=>x[1]); out.fnBottomMm={n:fb.length, first:fb[0]||null, last:fb[fb.length-1]||null, spread:vs.length?+(Math.max(...vs)-Math.min(...vs)).toFixed(3):null};
const st=await ext((d)=>{d.objects=(d.objects||[]).filter(o=>!/^zq/.test(o.id));}); out.cleanup=st; return JSON.stringify(out);"""
    return {"url": "/studio/page.html?deck=zcrlong&late=1", "wait": 2500, "steps": [
        {"name": "zcrlong 둘째 · 열째 쪽 블록에 쪽 기준 개체(y 50mm) 넣고 다시 열기", "js": put},
        {"name": "(dump) 뒤쪽 쪽 자리 - 개체 y 오차(mm) · 각주 칸 아래 여백 퍼짐(mm) · 배율 둘", "dump": True, "js": dump}]}


doc = {"base": "http://127.0.0.1:5667", "timeout": 600, "pages": [page("zcrlong"), page("zcrfn"), page_late()]}
OUT.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
print("ok", OUT)
