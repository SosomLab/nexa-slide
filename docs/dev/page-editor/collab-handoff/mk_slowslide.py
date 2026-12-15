# PG-186 슬라이드 init 의 같은 틈 재현 → studio/tests/scenarios/slowapi_slide_test.json
# /api/changes 를 3000ms 늦추고(smoke.js slowApi) 준비 표지를 기다리지 않은 채(noReady) 덱이 보이자마자 진짜 입력(눌러 고르기 · Delete)
# 새 문서로 열어야 init 길을 탄다(해시만 바꾸면 같은 문서 - 덱 바꾸기 길 · 앞 쪽의 /api/changes 가 이미 받혀 있음)
# 고치기 전(loadDeck 이 그린 뒤 SIDE.loadChanges 를 기다리고 나서 리스너) = 입력이 안 먹음 · 고친 뒤 = 먹음
import json
from pathlib import Path

OUT = Path(__file__).resolve().parents[4] / "studio" / "tests" / "scenarios" / "hold" / "slowapi_slide_test.json"


def deck(i, n):
    return {"id": i, "title": "느린 변경 목록 " + i, "slides": [{"id": f"s{k}", "elements": [{"id": "e01", "type": "text", "x": 64, "y": 64, "w": 400, "h": 64, "text": f"{i} {k}", "size": 20},
                                                                                             {"id": "e02", "type": "rect", "x": 64, "y": 200, "w": 320, "h": 96, "fill": "surface-container"}]} for k in range(1, n + 1)]}


H = r"""const w=(n)=>new Promise(r=>setTimeout(r,n)); const J=(o)=>JSON.stringify(o); const L=()=>window.NexaStudioLink&&window.NexaStudioLink.S;
const E=(id)=>document.querySelector('#host .rs-el[data-id="'+id+'"]'); const D=(id)=>{const S=L(); if(!S||!S.deck) return null; const sl=S.deck.slides[S.cur||0]; for(const e of (sl&&sl.elements)||[]) if(e.id===id) return e; return null;}; const D2=(id)=>{const S=L(); const sl=S&&S.deck&&S.deck.slides[1]; return !!(sl&&(sl.elements||[]).some(e=>e.id===id));};
const toasts=()=>[...document.querySelectorAll('.toast, #toast')].map(e=>e.textContent).join('|');
const chg=()=>performance.getEntriesByType('resource').filter(e=>e.name.includes('/api/changes')).length;
"""
PUT = "".join(f"await fetch('/api/deck/{d['id']}',{{method:'PUT',headers:{{'Content-Type':'application/json'}},body:JSON.stringify({json.dumps(d, ensure_ascii=False)})}});" for d in (deck("zslowa", 2), deck("zslowb", 3)))
SLOW = {"pattern": "/api/changes", "ms": 3000}
doc = {"base": "http://127.0.0.1:5667", "timeout": 300, "pages": [
    {"url": "/studio/#tbltest/1", "wait": 2500, "steps": [
        {"name": "시험 덱 zslowa(2장) · zslowb(3장) 만들기 - 글 e01 · 사각형 e02", "js": PUT + "return true;"}]},
    {"url": "/studio/?fresh=slow#zslowa/1", "wait": 300, "noReady": True, "slowApi": SLOW, "steps": [
        {"name": "(dump) 덱이 보인 순간 - 준비 표지 · /api/changes 응답 받음 수 · 이때부터 준비 표지 · 변경 목록 도착 · #host 다시 그리기 시각을 기록",
         "dump": True,
         "js": H + r"""await until(()=>E('e02'),8000); const t0=performance.now(); window.__t={ready:null,chg:null,mut:0,muts:[]};
const tick=()=>{const t=Math.round(performance.now()-t0); if(window.__t.ready===null&&document.body.dataset.ready==='1') window.__t.ready=t; if(window.__t.chg===null&&chg()>0) window.__t.chg=t;}; tick(); window.__tk=setInterval(tick,20);
new MutationObserver(ms=>{for(const m of ms) if([...m.removedNodes].some(n=>n.nodeType===1&&(n.matches('.rs-el, .rs-slide')||n.querySelector&&n.querySelector('.rs-el')))){window.__t.mut++; window.__t.muts.push(Math.round(performance.now()-t0));}}).observe(document.querySelector('#host'),{childList:true,subtree:true});
return J({ready:document.body.dataset.ready||null, changes:chg(), deck:!!(L()&&L().deck)});"""},
        {"name": "② 응답 전에 사각형을 누르기만(준비 표지를 기다리지 않음) → 고름(S.sel = e02) · 그때 /api/changes 아직 안 옴",
         "cdpJs": H + r"""const r=E('e02').getBoundingClientRect(), x=r.left+r.width/2, y=r.top+r.height/2; window.__pt=[x,y]; const h=document.elementFromPoint(x,y); window.__hit=h?(h.tagName+"."+String(h.className).slice(0,30)+"@"+((h.closest("[data-id]")||{}).dataset||{}).id):null;
return J([{method:'Input.dispatchMouseEvent',params:{type:'mousePressed',x,y,button:'left',clickCount:1}},{method:'Input.dispatchMouseEvent',params:{type:'mouseReleased',x,y,button:'left',clickCount:1},wait:200}]);""",
         "js": H + r"""const S=L(); const ok=await until(()=>S.sel==='e02'||(S.sels||[]).includes('e02'),600); return (!!ok&&chg()===0)||J({sel:S.sel,sels:S.sels,changes:chg(),hit:window.__hit,els:[...document.querySelectorAll('#host .rs-el')].map(e=>e.dataset.id),t:window.__t});"""},
        {"name": "  이어서 Delete → 덱에서 지워짐 · 그때 /api/changes 아직 안 옴",
         "cdp": [{"method": "Input.dispatchKeyEvent", "params": {"type": "rawKeyDown", "key": "Delete", "code": "Delete", "windowsVirtualKeyCode": 46}}, {"method": "Input.dispatchKeyEvent", "params": {"type": "keyUp", "key": "Delete", "code": "Delete", "windowsVirtualKeyCode": 46}, "wait": 200}],
         "js": H + r"""const gone=await until(()=>!D('e02'),800); return (!!gone&&chg()===0)||J({gone:!D('e02'),el:!!E('e02'),changes:chg(),sel:L().sel,act:document.activeElement&&document.activeElement.tagName,els:[...document.querySelectorAll('#host .rs-el')].map(e=>e.dataset.id),t:window.__t});"""},
        {"name": "① 준비 표지가 /api/changes 응답보다 먼저 섰음(기록한 시각) · ③ 늦게 온 응답 뒤에도 지운 것 유지(지금 장 덱 · 화면 = [e01] · 2장 e02 그대로 · 1.2초 뒤 서버 1장에 e02 없음 · '합쳐 저장' 알림 없음)",
         "js": H + r"""await until(()=>chg()>0,6000); await w(400); clearInterval(window.__tk); const T=window.__t;
await w(1200); const sv=await (await fetch('/api/deck/zslowa',{cache:'no-store'})).json(); const sd=sv.deck||sv.data||sv; const s0=((sd.slides||[])[0]||{}).elements||[]; const els=[...document.querySelectorAll('#host .rs-el')].map(e=>e.dataset.id);
const ok=T.ready!==null&&T.chg!==null&&T.ready<T.chg&&!D('e02')&&!E('e02')&&!!D('e01')&&D2('e02')&&JSON.stringify(els)==='["e01"]'&&!s0.some(e=>e.id==='e02')&&!/합쳐 저장/.test(toasts());
return ok||J({t:T,D_e02:!!D('e02'),E_e02:!!E('e02'),e01:!!D('e01'),slide2_e02:D2('e02'),els,server0:s0.map(e=>e.id),toasts:toasts().slice(0,200)});"""},
        {"name": "④ 실행 취소 한 번 → 사각형 돌아옴",
         "cdp": [{"method": "Input.dispatchKeyEvent", "params": {"type": "rawKeyDown", "key": "z", "code": "KeyZ", "windowsVirtualKeyCode": 90, "modifiers": 2}}, {"method": "Input.dispatchKeyEvent", "params": {"type": "keyUp", "key": "z", "code": "KeyZ", "windowsVirtualKeyCode": 90, "modifiers": 2}, "wait": 300}],
         "js": H + r"""const ok=await until(()=>D('e02')&&E('e02'),1500); return !!ok||J({e02:!!D('e02')});"""},
        {"name": "⑤ 덱 A → B 를 빨리 바꿈(/api/changes 늦은 채) - 4초 뒤 B(3장)만 · 첫 장 글 = 'zslowb 1' · A 의 것이 안 섞임",
         "js": H + r"""location.hash='#zslowb/1'; await w(4000); const S=L(); const t=E('e01')&&E('e01').textContent;
return (S.deck.id==='zslowb'&&S.deck.slides.length===3&&/zslowb 1/.test(t||''))||J({id:S.deck.id,n:S.deck.slides.length,t});"""},
    ]},
    {"url": "/studio/#tbltest/1", "wait": 1500, "steps": [
        {"name": "시험 덱 지우기", "js": "for(const id of ['zslowa','zslowb']) await fetch('/api/decks',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({action:'delete',id})}); return true;"}]},
]}
OUT.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
print("ok", OUT)
