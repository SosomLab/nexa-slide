# PG-129 시트 도형 글 그 자리 편집 시나리오 → studio/tests/scenarios/shapeed_test.json
# 덱 zshapeed(editor_ui_test.py 고정물): s1 사각형 '원래 글' · s2 사각형 rot 30 · ln 선 · ar 화살표
import json
from pathlib import Path

OUT = Path(__file__).resolve().parents[4] / "studio" / "tests" / "scenarios" / "shapeed_test.json"
P = r"""const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s); const J=(o)=>JSON.stringify(o);
const N=window.NexaSheet; await until(()=>N&&N.S&&N.S.deck&&q('#draws .drw[data-did="s1"]'),15000); const S=N.S;
const el=(id)=>q('#draws .drw[data-did="'+id+'"]'); const ta=()=>q('#shapeEd textarea'); const dr=(id)=>(N.x.sheet().drawings||[]).find(d=>d.id===id);
const dbl=(id)=>{const e=el(id); const r=e.getBoundingClientRect(); e.dispatchEvent(new MouseEvent('dblclick',{bubbles:true,cancelable:true,clientX:r.left+r.width/2,clientY:r.top+r.height/2}));};
const open=async(id)=>{dbl(id); return !!(await until(()=>ta()&&document.activeElement===ta(),3000));};
const A1=()=>{const v=S.deck.sheets[0].cells.A1; return v&&typeof v==='object'?v.v:v;};
"""


def key(k, code, vk, mods=0, text=None, kind="keyDown"):
    d = {"type": kind, "key": k, "code": code, "windowsVirtualKeyCode": vk, "modifiers": mods}
    if text is not None:
        d["text"] = text
    return [{"method": "Input.dispatchKeyEvent", "params": d}, {"method": "Input.dispatchKeyEvent", "params": {"type": "keyUp", "key": k, "code": code, "windowsVirtualKeyCode": vk, "modifiers": mods}, "wait": 150}]


ENTER, CTRL_ENTER, ESC = key("Enter", "Enter", 13, 0, "\r"), key("Enter", "Enter", 13, 2), key("Escape", "Escape", 27)
INS = lambda t: [{"method": "Input.insertText", "params": {"text": t}, "wait": 100}]  # noqa: E731
CLICK_A1 = r"""const td=document.querySelector('#grid td[data-r="5"][data-c="0"]'); const r=td.getBoundingClientRect(); const x=r.left+r.width/2, y=r.top+r.height/2;
return JSON.stringify([{method:'Input.dispatchMouseEvent',params:{type:'mousePressed',x,y,button:'left',clickCount:1}},{method:'Input.dispatchMouseEvent',params:{type:'mouseReleased',x,y,button:'left',clickCount:1},wait:400}]);"""

steps = [
    {"name": "① 사각형 s1 두 번 누름 → 편집 칸(#shapeEd textarea) 초점 · 들어 있던 글 '원래 글' 전체 선택 · 그려진 글(.drw-text) 감춤",
     "js": P + r"""await until(()=>!S.dirty,8000); window.__u0=S.undo.length; const op=await open('s1'); const t=ta();
const hid=el('s1').classList.contains('sed')&&getComputedStyle(el('s1').querySelector('.drw-text')).visibility==='hidden';
return (op&&t.value==='원래 글'&&t.selectionStart===0&&t.selectionEnd===t.value.length&&hid)||J({op,v:t&&t.value,s:t&&[t.selectionStart,t.selectionEnd],hid});"""},
    {"name": "② 글 치고 Enter → 편집 칸 값에 줄바꿈('새 글\\n둘째') · 아직 넣지 않음",
     "cdp": INS("새 글") + ENTER + INS("둘째"),
     "js": P + r"""const t=ta(); return (t&&t.value==='새 글\n둘째'&&dr('s1').text==='원래 글')||J({v:t&&t.value,d:dr('s1').text});"""},
    {"name": "  Ctrl+Enter → 편집 끝 · drawings s1.text = '새 글\\n둘째' · 실행 취소 기록 +1 → 되돌리기 한 번에 '원래 글'",
     "cdp": CTRL_ENTER,
     "js": P + r"""const gone=!ta(), v1=dr('s1').text, n1=S.undo.length-window.__u0; q('#undoBtn').click(); await w(400); const v2=dr('s1').text;
return (gone&&v1==='새 글\n둘째'&&n1===1&&v2==='원래 글'&&S.undo.length===window.__u0)||J({gone,v1,n1,v2,u:S.undo.length,u0:window.__u0});"""},
    {"name": "③ 안 바꾸고 밖(A6 칸)을 누름 → 편집 끝 · S.dirty false · 실행 취소 기록 수 그대로(헛저장 없음)",
     "pre": P + r"""await until(()=>!S.dirty,8000); window.__u0=S.undo.length; await open('s1');""",
     "cdpJs": CLICK_A1,
     "js": P + r"""await w(300); return (!ta()&&!S.dirty&&S.undo.length===window.__u0&&dr('s1').text==='원래 글')||J({ta:!!ta(),dirty:S.dirty,u:S.undo.length,u0:window.__u0,t:dr('s1').text});"""},
    {"name": "④ 편집 중 화살표 · Delete · Ctrl+V → 칸 커서(S.cur) · 칸 선택(S.sel) · 그림 수 그대로 · 편집 칸 남음",
     "pre": P + r"""await until(()=>!S.dirty,8000); await open('s1'); ta().setSelectionRange(2,2); window.__s=J({cur:S.cur,sel:S.sel,n:(N.x.sheet().drawings||[]).length,a1:A1()});""",
     "cdp": key("ArrowLeft", "ArrowLeft", 37) + key("Delete", "Delete", 46) + key("v", "KeyV", 86, 2),
     "js": P + r"""await w(400); const now=J({cur:S.cur,sel:S.sel,n:(N.x.sheet().drawings||[]).length,a1:A1()}); window.__v=ta()&&ta().value;
return (!!ta()&&now===window.__s&&document.activeElement===ta())||J({was:window.__s,now,ta:!!ta()});"""},
    {"name": "  Esc → 넣고 끝(슬라이드 · 페이지 글 편집과 같은 기준) · s1.text = 편집 칸 값 → 되돌리기로 '원래 글'",
     "cdp": ESC,
     "js": P + r"""const gone=!ta(), v=dr('s1').text; q('#undoBtn').click(); await w(400); return (gone&&v===window.__v&&v!=='원래 글'&&dr('s1').text==='원래 글')||J({gone,v,want:window.__v,back:dr('s1').text});"""},
    {"name": "⑤ rot 30 · 확대 150% 에서 s2 두 번 누름 → 편집 칸 사각형 = 도형 사각형(±2px)",
     "pre": P + r"""N.setZoom(1.5); await w(500); window.__u=S.undo.length; window.__t2=dr('s2').text; await open('s2');""",
     "js": P + r"""const a=q('#shapeEd').getBoundingClientRect(), b=el('s2').getBoundingClientRect(); const d=['left','top','width','height'].map(k=>Math.abs(a[k]-b[k]));
return (!!ta()&&el('s2').dataset.rot==='30'&&N.zoom()===1.5&&d.every(x=>x<=2))||J({d,rot:el('s2').dataset.rot,z:N.zoom()});"""},
    {"name": "  Esc → 끝(바뀐 것 없음 = 실행 취소 기록 · 글 그대로) · 확대 100%(0.26.42 탭 배율 - 100% 면 탭 zoom 필드 없음 · 배율 저장으로 dirty 는 켜질 수 있음)",
     "cdp": ESC,
     "js": P + r"""const gone=!ta(); N.setZoom(1); await w(300); const sh=S.deck.sheets[S.ti]; return (gone&&S.undo.length===window.__u&&dr('s2').text===window.__t2&&sh.zoom==null)||J({gone,u:S.undo.length,u0:window.__u,t:dr('s2').text,t0:window.__t2,zoom:sh.zoom});"""},
    {"name": "⑥ 선 ln · 화살표 ar 두 번 누름 → 편집 칸 없음 · 속성 탭(전과 같음)",
     "js": P + r"""const r=[]; for(const id of ['ln','ar']){dbl(id); await w(400); const tab=q('#sideTabs [data-stab=props]'); r.push({id,ta:!!ta(),side:!document.body.classList.contains('noside'),props:!!(q('#sp-props')&&q('#sp-props').offsetParent)});}
return r.every(x=>!x.ta&&x.side&&x.props)||J(r);"""},
    {"name": "  편집 중 밖의 저장(서버 A1 = '밖')이 와도 편집 칸 유지(다시 읽기는 미룸)",
     "pre": P + r"""await until(()=>!S.dirty,8000); await open('s1');""",
     "js": P + r"""const d=await (await fetch('/api/deck/zshapeed',{cache:'no-store'})).json(); d.sheets[0].cells.A1='밖'; const pr=await fetch('/api/deck/zshapeed?force=1',{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)});
await w(3000); return (pr.ok&&!!ta()&&document.activeElement===ta()&&ta().value==='원래 글')||J({st:pr.status,ta:!!ta(),act:document.activeElement&&document.activeElement.tagName,a1:A1()});"""},
    {"name": "  Esc 로 끝낸 뒤 미뤘던 밖의 저장이 들어옴(A1 '밖') · s1 글 그대로",
     "cdp": ESC,
     "js": P + r"""const ok=await until(()=>A1()==='밖',10000); return (ok&&!ta()&&dr('s1').text==='원래 글')||J({a1:A1(),ta:!!ta(),t:dr('s1').text});"""},
    {"name": "  한글 조합 중 Enter(keyCode 229)는 편집을 끝내지 않음",
     "pre": P + r"""await until(()=>!S.dirty,8000); await open('s1');""",
     "cdp": [{"method": "Input.imeSetComposition", "params": {"text": "한", "selectionStart": 1, "selectionEnd": 1}, "wait": 150},
             {"method": "Input.dispatchKeyEvent", "params": {"type": "rawKeyDown", "key": "Enter", "code": "Enter", "windowsVirtualKeyCode": 229, "modifiers": 0}, "wait": 200}],
     "js": P + r"""const t=ta(); const ok=!!t&&document.activeElement===t; return ok||J({ta:!!t,v:t&&t.value});"""},
    {"name": "  조합 마치고 Ctrl+Enter → '한' 이 들어감 → 되돌리기로 '원래 글'",
     "cdp": [{"method": "Input.insertText", "params": {"text": "한"}, "wait": 150}] + CTRL_ENTER,
     "js": P + r"""const v=dr('s1').text; q('#undoBtn').click(); await w(400); return (!ta()&&v==='한'&&dr('s1').text==='원래 글')||J({v,ta:!!ta(),back:dr('s1').text});"""},
    {"name": "⑦ 속성 탭을 연 채 그 자리 편집 → 속성 탭 글 칸이 새 값('속성 확인') → 되돌리기",
     "pre": P + r"""await until(()=>!S.dirty,8000); await open('s1');""",
     "cdp": INS("속성 확인") + CTRL_ENTER,
     "js": P + r"""const tab=q('#sideTabs [data-stab=props]'); if(tab) tab.click(); const ok=await until(()=>{const t=q('#sp-props [data-d=text]'); return t&&t.value==='속성 확인';},4000);
const pv=q('#sp-props [data-d=text]'); const v=pv&&pv.value; q('#undoBtn').click(); await w(400); return (ok&&dr('s1').text==='원래 글')||J({v,d:dr('s1').text});"""},
    {"name": "(쪽 끝) 늦춰 저장이 끝날 때까지 기다림", "js": P + r"""return !!(await until(()=>!S.dirty,8000));"""},
]
doc = {"base": "http://127.0.0.1:5667", "timeout": 300, "pages": [{"url": "/studio/sheet.html?deck=zshapeed", "wait": 2500, "steps": steps}]}
OUT.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
print("ok", OUT)
