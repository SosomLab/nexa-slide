# PG-101 ② 수렴 진단 덤프 → studio/tests/scenarios/hold/flowlog_test.json (정식 묶음 밖)
# (log 는 줄 길이 제한 약 2500자 안에 들게 pass 1 부터 · 블록마다 한 줄)
# 덱마다: 쪽 나눔이 조용해진 뒤 다시 돌리기 한 번 → passes · changed · host._pgLog(진단 커밋 2e3dba8 - pass 마다 '바뀜'으로 잡힌 블록) 덤프
import json
from pathlib import Path

OUT = Path(__file__).resolve().parents[4] / "studio" / "tests" / "scenarios" / "hold" / "flowlog_test.json"
P = r"""const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s);
await until(()=>window.NexaPageEditor&&window.NexaPageEditor.S&&q('#ed > [data-id]'),15000); const E=window.NexaPageEditor, PF=window.NexaPagePerf;
const settle=async()=>{let n=-1,k=0; for(let i=0;i<60&&k<4;i++){await w(150); if(PF.runs===n)k++; else {k=0; n=PF.runs;}}};
await settle(); const p0=PF.passes, c0=PF.changed; E.flow.rerun(); await settle(); const host=q("#ed"); const h9=q("#ed > [data-id=h9]"), pv=h9&&h9.previousElementSibling; const ex=h9?{zoom:host.getBoundingClientRect().width/(host.offsetWidth||1),pvTag:pv&&(pv.tagName+"."+pv.className),pvBottom:pv&&pv.getBoundingClientRect().bottom,h9Top:h9.getBoundingClientRect().top,h9Mt:getComputedStyle(h9).marginTop}:null;
return JSON.stringify({first:{passes:p0,changed:c0},rerun:{passes:PF.passes,changed:PF.changed},ex,log:host._pgLog===undefined?'없음(진단 커밋 아님)':host._pgLog.filter(p=>p.pass>=1||host._pgLog.length===1).map(p=>({pass:p.pass,n:p.diff.length,diff:p.diff.slice(0,8).map(d=>[d.id,d.top,d.gap,d.mt,(d.a||[]).join(';'),(d.d||[]).join(';')].join('|'))}))});"""
doc = {"base": "http://127.0.0.1:5667", "timeout": 300, "pages": [
    {"url": f"/studio/page.html?deck={d}", "wait": 2500, "steps": [{"name": f"(dump) {d} 다시 돌리기 한 번 - passes · changed · _pgLog", "dump": True, "js": P}]}
    for d in ("zcr21h", "zcrlong")]}
OUT.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
print("ok", OUT)
