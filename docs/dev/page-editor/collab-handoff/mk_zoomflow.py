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


doc = {"base": "http://127.0.0.1:5667", "timeout": 600, "pages": [page("zcrlong"), page("zcrfn")]}
OUT.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
print("ok", OUT)
