# PG-101 ② 수렴 진단 덤프 → studio/tests/scenarios/hold/flowlog_test.json (정식 묶음 밖)
# (log 는 줄 길이 제한 약 2500자 안에 들게 pass 1 부터 · 블록마다 한 줄)
# 덱마다: 쪽 나눔이 조용해진 뒤 다시 돌리기 한 번 → passes · changed · host._pgLog(진단 커밋 2e3dba8 - pass 마다 '바뀜'으로 잡힌 블록) 덤프
import json
from pathlib import Path

OUT = Path(__file__).resolve().parents[4] / "studio" / "tests" / "scenarios" / "hold" / "flowlog_test.json"
P = r"""const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s);
await until(()=>window.NexaPageEditor&&window.NexaPageEditor.S&&q('#ed > [data-id]'),15000); const E=window.NexaPageEditor, PF=window.NexaPagePerf;
const settle=async()=>{let n=-1,k=0; for(let i=0;i<60&&k<4;i++){await w(150); if(PF.runs===n)k++; else {k=0; n=PF.runs;}}};
await settle(); const p0=PF.passes, c0=PF.changed, f0=Math.round(PF.flow); E.flow.rerun(); await settle(); const host=q("#ed"); const h9=q("#ed > [data-id=h9]"), pv=h9&&h9.previousElementSibling; const ex=h9?{zoom:host.getBoundingClientRect().width/(host.offsetWidth||1),pvTag:pv&&(pv.tagName+"."+pv.className),pvBottom:pv&&pv.getBoundingClientRect().bottom,h9Top:h9.getBoundingClientRect().top,h9Mt:getComputedStyle(h9).marginTop}:null;
const l4e=q("#ed > [data-id=L4]"), shs=[...document.querySelectorAll("#sheets > .pg-sheet")], l4=l4e?(()=>{const r=l4e.getBoundingClientRect(), hr=host.getBoundingClientRect(), k=shs.findIndex(s=>{const b=s.getBoundingClientRect();return r.top>=b.top-1&&r.top<=b.bottom+1;}), kb=shs.findIndex(s=>{const b=s.getBoundingClientRect();return r.bottom-1>=b.top-1&&r.bottom-1<=b.bottom+1;}); return {sheetTop:k, sheetBottom:kb, left:Math.round(r.left-hr.left), w:Math.round(r.width), edW:Math.round(hr.width), parts:l4e.querySelectorAll(".pg-colpart").length, partLefts:[...l4e.querySelectorAll(".pg-colpart")].map(p=>Math.round(p.getBoundingClientRect().left-hr.left))};})():null;
return JSON.stringify({l4,first:{passes:p0,changed:c0,ms:f0},rerun:{passes:PF.passes,changed:PF.changed,ms:Math.round(PF.flow)},ex,log:host._pgLog===undefined?'없음(진단 커밋 아님)':host._pgLog.filter(p=>p.pass>=1||host._pgLog.length===1).map(p=>({pass:p.pass,n:p.diff.length,diff:p.diff.filter(d=>p.diff.length<=4||['L4','L5','T9','h9'].includes(d.id)).slice(0,8).map(d=>[d.id,d.top,d.gap,d.mt,(d.a||[]).join(';'),(d.d||[]).join(';'),...(d.parts===undefined?[]:['parts='+d.parts,'seg='+d.seg,'wc='+d.wc,'place='+d.place,'hm='+d.hm,'hs='+JSON.stringify(d.hs),'pages='+d.pages])].join('|'))}))});"""
doc = {"base": "http://127.0.0.1:5667", "timeout": 300, "pages": [
    {"url": f"/studio/page.html?deck={d}", "wait": 2500, "steps": [{"name": f"(dump) {d} 다시 돌리기 한 번 - passes · changed · _pgLog", "dump": True, "js": P}]}
    for d in ("zcr21h", "zcrlong")]}
OUT.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
print("ok", OUT)
