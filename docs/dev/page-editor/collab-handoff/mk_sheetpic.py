# 시트 그림 · 도형이 격자 밖으로 나가면 행 · 열 늘리기 + 그림 원본 크기 · 크기 배율(0.26.41 · 개발 9ad3683 + e7c1580 · 문구 0.26.42) → studio/tests/scenarios/sheetpic_test.json
#   ① 순서 drawNeed(끝 칸 + 아래 2행 · 오른쪽 1열) → growDraws → growSize - 넣기 · 옮기기 · 크기 바꾸기가 같은 mutate(Ctrl+Z 한 번에 그림과 늘어난 행이 함께)
#      이미 밖에 나간 개체는 문서를 고치지 않고 viewDims 로 화면만 · '+ 행 20개 더'(#addRows) 는 보이는 끝에서 더한다
#   ② 모형에 nw · nh(넣을 때) · 패널 '원본 크기 W × H px'(자르기가 있으면 '· 자른 뒤 W × H px') · '크기 배율(%)' 가로 · 세로(select data-d="psx"/"psy" + 숫자 칸 .nx-size-in)
#      비율 고정(input[data-d=lock] - 켜면 두 칸 같은 값 · 끄면 바꾼 쪽만 · 패널을 다시 그려도 유지) · '원래 크기'(button[data-da=natural]) = 배율 100%
# 그림은 코드로 만든 PNG - 붙여넣기는 canvas(800 × 400) → toBlob → File → DataTransfer → #editor 에 ClipboardEvent('paste')(sheetx 요청 탭 그림 붙여넣기와 같은 방식 · 서버 /api/image 로 올라간다)
#   격자 밖 그림이 든 문서(탭 O)는 base64 상수 PNG(200 × 100 - 아래 png_b64)를 data: 주소로 덱 JSON 에 미리 둔다
#   붙여넣기가 서버 PC 클립보드(PowerPoint 도형 길 /api/clip-paste)를 묻지 않게 localStorage nexa-clipNative = '0'(clip218 등과 같은 끄기 · 정리에서 지움)
# 마우스 · 키 · 글자는 CDP 실제 입력(누름 · 끌기 · Ctrl+Z · insertText · Enter). 패널 숫자 칸은 cdpJs 에서 focus + select() 로 값을 고른 뒤 실제 insertText + Enter
# 배율은 건드리지 않는다(0.26.42 탭별 배율 - setZoom 이 문서를 고친다 · 새 덱 = 100%)
# 덱 = zsheetpic(이 시나리오 전용) - 탭 G(size 20 × 6) · O(size 10 × 5 + 격자 밖 그림 over1) · P(패널) · F(틀 고정 B3 · size 12 × 8) · B(size 2000 × 8). 끝에 지운다
#   (붙여넣기로 올린 그림 파일은 작업 공간 그림 폴더에 남는다 - 다른 그림 시나리오와 같다)
# 쪽: P0 덱 만들기 → P1 단계 1 ~ 8 → P2 정리
#   python mk_sheetpic.py [--out <json>]
import base64
import json
import struct
import sys
import zlib
from pathlib import Path

SC = Path(__file__).resolve().parents[4] / "studio" / "tests" / "scenarios"
out = Path(sys.argv[sys.argv.index("--out") + 1]) if "--out" in sys.argv else SC / "sheetpic_test.json"


def png_b64(w, h, rgb):
    """한 색 PNG(RGB 8비트)를 base64 로 - 파일 없이 메모리에서"""
    def chunk(t, data):
        return struct.pack(">I", len(data)) + t + data + struct.pack(">I", zlib.crc32(t + data) & 0xFFFFFFFF)
    row = b"\x00" + bytes(rgb) * w
    raw = zlib.compress(row * h, 9)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + chunk(b"IDAT", raw) + chunk(b"IEND", b"")
    return base64.b64encode(png).decode("ascii")


OVER_SRC = "data:image/png;base64," + png_b64(200, 100, (16, 185, 129))
OVER = {"type": "image", "id": "over1", "src": OVER_SRC, "at": "A8", "dx": 0, "dy": 0, "w": 400, "h": 200, "nw": 200, "nh": 100}
DECK = {"id": "zsheetpic", "title": "그림 격자 늘리기 · 배율", "kind": "sheet", "slides": [], "sheets": [
    {"id": "t01", "name": "G", "cells": {"A1": "그림 붙여넣기"}, "size": {"rows": 20, "cols": 6}},
    {"id": "t02", "name": "O", "cells": {"A1": "격자 밖 그림"}, "size": {"rows": 10, "cols": 5}, "drawings": [OVER]},
    {"id": "t03", "name": "P", "cells": {"A1": "패널"}, "size": {"rows": 30, "cols": 12}},
    {"id": "t04", "name": "F", "cells": {"A1": "고정"}, "size": {"rows": 12, "cols": 8}, "freeze": "B3"},
    {"id": "t05", "name": "B", "cells": {"A1": "큰 시트"}, "size": {"rows": 2000, "cols": 8}},
]}

MAKE = r"""const put=async(id,d)=>(await fetch('/api/deck/'+id+'?force=1',{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)})).status;
const a=await put('zsheetpic',__DECK__);
localStorage.removeItem('sheetZoom-zsheetpic'); localStorage.removeItem('nexa-clip'); localStorage.setItem('nexa-clipNative','0');
return a===200||'put '+a;""".replace("__DECK__", json.dumps(DECK, ensure_ascii=False))

# 공용 - 모든 시트 단계(pre · cdpJs · js) 앞에 붙인다
PRE = r"""const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s); const qa=(s)=>[...document.querySelectorAll(s)]; const J=(o)=>JSON.stringify(o);
await until(()=>window.NexaSheet&&NexaSheet.S&&NexaSheet.S.deck&&q('#editor')&&document.body.dataset.ready==='1',15000);
const N=NexaSheet, X=N.x, S=N.S, ED=()=>X.ED(), GW=()=>q('#gridWrap');
const ae=()=>{const a=document.activeElement; return a?(a.id||a.tagName):null;};
const td=(r,c)=>q('#grid td[data-r="'+r+'"][data-c="'+c+'"]');
const dr=(id)=>id==null?null:q('#draws .drw[data-did="'+CSS.escape(String(id))+'"]');
const DS=()=>X.sheet().drawings||[];
const LAST=()=>{const a=DS(); return a.length?X.drawId(a[a.length-1],a.length-1):null;};
const DOF=(id)=>DS().find((d,i)=>X.drawId(d,i)===id)||null;
const DR=(d)=>d?{id:d.id||null,type:d.type,at:d.at,dx:+d.dx||0,dy:+d.dy||0,w:d.w,h:d.h,nw:d.nw||null,nh:d.nh||null,crop:d.crop||null}:null;
const MAXS={rows:1048576,cols:16384};
const NEED=(d)=>X.drawNeed(X.parseRef(d.at||'A1'),d,()=>96,()=>24,MAXS);
const SIZE=(r,c)=>{const s=X.sheet().size; return !!s&&+s.rows===r&&+s.cols===c;};
const SZ=(x)=>{const sh=X.sheet(); return {ti:S.ti,size:sh.size||null,view:X.viewDims(sh),G:[X.G.rows,X.G.cols],draws:DS().map(DR),sel:S.drawSel?[...S.drawSel]:[],hit:window.__hit||null,ae:ae(),...(x||{})};};
const SI=(k)=>{const s=q('#sp-props select[data-d="'+k+'"]'), b=s&&s.closest('.nx-size'); return b?b.querySelector('.nx-size-in'):null;};
const LOCK=()=>q('#sp-props input[data-d="lock"]');
const NAT=()=>{const e=q('#sp-props [data-pic-nat]'); return e?e.textContent.trim():null;};
const PANEL=()=>({nat:NAT(),psx:SI('psx')?SI('psx').value:null,psy:SI('psy')?SI('psy').value:null,lock:LOCK()?LOCK().checked:null,labels:qa('#sp-props label').map(l=>l.textContent.trim()).filter(Boolean),pw:SZ().draws});
const SIDE=async()=>{document.body.classList.remove('noside'); if(window.NexaSheetSide) NexaSheetSide.showTab('props'); await w(300);};
const MS=(type,x,y,o)=>({method:'Input.dispatchMouseEvent',params:{type,x:Math.round(x),y:Math.round(y),...(o||{})}});
const HIT=(x,y)=>{const h=document.elementFromPoint(x,y); window.__hit=h?(h.id||String(h.className)||h.tagName):'null'; return window.__hit;};
const CLKAT=(x,y)=>[MS('mouseMoved',x,y),MS('mousePressed',x,y,{button:'left',buttons:1,clickCount:1}),{...MS('mouseReleased',x,y,{button:'left',buttons:0,clickCount:1}),wait:500}];
const CLKEL=(e,scroll)=>{ if(!e){ window.__hit='none'; return [{...MS('mouseMoved',1,1),wait:100}]; } if(scroll) e.scrollIntoView({block:'center',inline:'nearest'}); const b=e.getBoundingClientRect(), x=b.left+b.width/2, y=b.top+b.height/2; HIT(x,y); return CLKAT(x,y); };
const CLKPIC=(id)=>{ const e=dr(id); if(!e){ window.__hit='none'; return [{...MS('mouseMoved',1,1),wait:100}]; } const b=e.getBoundingClientRect(), x=b.left+Math.min(20,b.width/3), y=b.top+Math.min(20,b.height/3); HIT(x,y); return CLKAT(x,y); };
const DRAG=(x0,y0,x1,y1)=>{ const ev=[MS('mouseMoved',x0,y0),{...MS('mousePressed',x0,y0,{button:'left',buttons:1,clickCount:1}),wait:150}]; for(let i=1;i<=8;i++) ev.push({...MS('mouseMoved',x0+(x1-x0)*i/8,y0+(y1-y0)*i/8,{button:'left',buttons:1}),wait:50}); ev.push({...MS('mouseReleased',x1,y1,{button:'left',buttons:0,clickCount:1}),wait:700}); return ev; };
const PNG=async(pw,ph)=>{ const c=document.createElement('canvas'); c.width=pw; c.height=ph; const g=c.getContext('2d'); g.fillStyle='#2563eb'; g.fillRect(0,0,pw,ph); g.fillStyle='#f59e0b'; g.fillRect(0,0,pw/2,ph/2); const b=await new Promise(r=>c.toBlob(r,'image/png')); return new File([b],'pic'+pw+'x'+ph+'.png',{type:'image/png'}); };
const PASTE=async(r,c)=>{ if(S.edit) X.endEdit(false); S.drawSel=null; X.markDrawings(); X.selectCell(r,c); X.focusGrid(); await w(250); const n0=DS().length, dt=new DataTransfer(); dt.items.add(await PNG(800,400)); window.__pae=ae(); ED().dispatchEvent(new ClipboardEvent('paste',{clipboardData:dt,bubbles:true,cancelable:true})); await until(()=>DS().length>n0,10000); await w(600); return DS().length>n0; };
const ONTAB=async(i)=>{ await until(()=>S.ti===i,4000); await w(600); return S.ti===i; };
"""


def key(k, code, vk, mod=0, text=None, wait=500):
    """CDP 실제 키 한 번(누름 + 뗌). text 가 있으면 keyDown(글자 이벤트), 없으면 rawKeyDown"""
    down = {"type": "keyDown" if text else "rawKeyDown", "key": k, "code": code, "windowsVirtualKeyCode": vk, "nativeVirtualKeyCode": vk, "modifiers": mod}
    if text:
        down["text"] = text
        down["unmodifiedText"] = text
    return [{"method": "Input.dispatchKeyEvent", "params": down},
            {"method": "Input.dispatchKeyEvent", "params": {"type": "keyUp", "key": k, "code": code, "windowsVirtualKeyCode": vk, "nativeVirtualKeyCode": vk, "modifiers": mod}, "wait": wait}]


ENTER = key("Enter", "Enter", 13, text="\r", wait=700)
CTRLZ = key("z", "KeyZ", 90, 2, wait=700)


def step(name, js, pre=None, cdp_js=None, cdp=None):
    s = {"name": name}
    if pre:
        s["pre"] = PRE + pre
    if cdp_js:
        s["cdpJs"] = PRE + cdp_js
    if cdp:
        s["cdp"] = cdp
    s["js"] = PRE + js
    return s


def type_in(sel_js, text):
    """패널 숫자 칸 - 화면에 보이게 굴리고 focus + select() → 실제 insertText + Enter"""
    ev = [{"method": "Input.insertText", "params": {"text": text}, "wait": 300}] + ENTER
    return (f"const i={sel_js}; if(!i){{ window.__hit='none'; return J([{{...MS('mouseMoved',1,1),wait:100}}]); }}"
            f" i.scrollIntoView({{block:'center'}}); await w(150); i.focus(); i.select(); await w(120); window.__hit=ae(); return J({json.dumps(ev)});")


def tab(name, i):
    return step(name, f"const ok=await ONTAB({i}); return ok||J(SZ());", cdp_js=f"window.__hit=null; return J(CLKEL(q('#tabs [data-ti=\"{i}\"]')));")


UNDO_PRE = "if(S.edit) X.endEdit(false); X.focusGrid(); await w(200); return ae()==='editor'||'focus '+ae();"

STEPS = []
A = STEPS.append

# ---- 1 행 20개 탭 G 의 A18 에 큰 PNG(800 × 400 → 넣을 때 600 × 300) 붙여넣기
A(step("[1] 탭 G(size 20 × 6) A18 에 코드로 만든 800 × 400 PNG 붙여넣기(paste 이벤트) → 그림 600 × 300 · nw 800 · nh 400 · size 32 × 8(drawNeed = 끝 칸 30행 · G열 + 아래 2행 · 오른쪽 1열)",
       "const ok=await PASTE(17,0), d=DOF(LAST()), n=d&&NEED(d);"
       " return (ok&&window.__pae==='editor'&&d.type==='image'&&d.at==='A18'&&d.w===600&&d.h===300&&d.nw===800&&d.nh===400&&n.rows===32&&n.cols===8&&SIZE(32,8))||J(SZ({pae:window.__pae,need:n}));"))
A(step("[1] '＋ 행 20개 더'(#addRows) 단추가 그림 아래에 있음(단추 위 ≥ 그림 아래) · 격자 32 행까지 그림(G.rows 32)",
       "const e=dr(LAST()), b=q('#addRows'); if(!e||!b) return J({e:!!e,b:!!b}); const eb=e.getBoundingClientRect().bottom, bt=b.getBoundingClientRect().top;"
       " return (X.G.rows===32&&!b.hidden&&bt>=eb-1)||J(SZ({eb,bt}));"))
A(step("[1] 실제 Ctrl+Z 한 번 → 그림과 늘어난 size 가 함께 되돌아감(그림 0 · size 20 × 6)",
       "await until(()=>DS().length===0,4000); await w(300); return (DS().length===0&&SIZE(20,6))||J(SZ());", pre=UNDO_PRE, cdp=CTRLZ))

# ---- 2 끌어 옮기기 · 손잡이로 키우기(실제 마우스)
A(step("[2] 다시 A18 에 붙여넣기 → size 32 × 8",
       "const ok=await PASTE(17,0), d=DOF(LAST()); return (ok&&d.w===600&&d.h===300&&SIZE(32,8))||J(SZ());"))
A(step("[2] 그림을 실제 마우스로 120px(5행) 아래로 끌어 놓음 → 그림 끝이 원래 마지막 행(32) 아래로 · size 행이 새 끝 + 2 로 늘어남(= drawNeed) · 크기 그대로",
       "await until(()=>{const d=DOF(window.__id0); return d&&d.at!=='A18';},4000); await w(300); const d=DOF(window.__id0), n=d&&NEED(d), p=d&&X.parseRef(d.at);"
       " return (!!d&&String(window.__hit).includes('drw')&&Math.abs(p.r*24+d.dy-(17*24+120))<=8&&d.w===600&&d.h===300&&n.rows>32&&SIZE(n.rows,n.cols))||J(SZ({need:n,id0:window.__id0}));",
       cdp_js=("window.__hit=null; const id=LAST(); window.__id0=id; const g=GW(); g.scrollTop+=dr(id).getBoundingClientRect().top-g.getBoundingClientRect().top-60; await w(350);"
               " const b=dr(id).getBoundingClientRect(), x0=b.left+40, y0=b.top+40; HIT(x0,y0); return J(DRAG(x0,y0,x0,y0+120));")))
A(step("[2] 오른쪽 아래 손잡이(#drawHandle · data-nxh se)를 실제 마우스로 오른쪽 아래로 끌어 키움 → 너비 > 600 · 비율 2:1 그대로 · 열이 9 이상으로 늘어남 · size = drawNeed",
       "await until(()=>{const d=DOF(window.__id0); return d&&d.w>600;},4000); await w(300); const d=DOF(window.__id0), n=d&&NEED(d);"
       " return (!!d&&/nx-h|drawHandle/.test(String(window.__hit))&&d.h>300&&Math.abs(d.w/d.h-2)<0.05&&n.cols>=9&&SIZE(n.rows,n.cols))||J(SZ({need:n}));",
       cdp_js=("window.__hit=null; const id=window.__id0; if(!S.drawSel||!S.drawSel.has(id)){ S.drawSel=new Set([id]); X.markDrawings(); await w(300); }"
               " const h=q('#drawHandle'); if(!h) return J([{...MS('mouseMoved',1,1),wait:100}]); const g=GW(), gb=g.getBoundingClientRect(); let hb=h.getBoundingClientRect();"
               " g.scrollTop+=hb.top-(gb.bottom-160); g.scrollLeft+=Math.max(0,hb.left-(gb.right-160)); await w(350); hb=h.getBoundingClientRect();"
               " const x0=hb.left+hb.width/2, y0=hb.top+hb.height/2; HIT(x0,y0); return J(DRAG(x0,y0,x0+96,y0+48));")))
A(step("[2] 실제 Ctrl+Z 한 번 → 크기 바꾸기와 늘어난 열이 함께 되돌아감(600 × 300 · size = 옮긴 자리의 drawNeed · 열 8)",
       "await until(()=>{const d=DOF(window.__id0); return d&&d.w===600;},4000); await w(300); const d=DOF(window.__id0), n=d&&NEED(d);"
       " return (!!d&&d.w===600&&d.h===300&&n.cols===8&&SIZE(n.rows,8))||J(SZ({need:n}));", pre=UNDO_PRE, cdp=CTRLZ))

# ---- 3 격자 밖으로 나간 그림이 든 문서(탭 O - 덱 JSON 에 미리 둠: A8 의 400 × 200 · size 10 × 5)
A(step("[3] 탭 O 실제 누름 → 격자가 그림 끝까지 그려짐(G 18 × 6 = viewDims · 행 머리 18 · 열 머리 F 있음 · 18행 아래 ≥ 그림 아래) · 문서 size 10 × 5 그대로",
       "const ok=await ONTAB(1), sh=X.sheet(), v=X.viewDims(sh), e=dr('over1'), th=q('#grid th[data-row=\"17\"]'), tc=q('#grid th[data-col=\"5\"]');"
       " const eb=e?e.getBoundingClientRect().bottom:null, tb=th?th.getBoundingClientRect().bottom:null;"
       " return (ok&&X.G.rows===18&&X.G.cols===6&&v.rows===18&&v.cols===6&&!!th&&!!tc&&tb>=eb-1&&SIZE(10,5))||J(SZ({eb,tb,th:!!th,tc:!!tc}));",
       cdp_js="window.__hit=null; return J(CLKEL(q('#tabs [data-ti=\"1\"]')));"))
A(step("[3] 저장본(서버 /api/deck/zsheetpic)의 탭 O size 10 × 5 · 그림 400 × 200 그대로(화면만 늘려 그림 - 문서를 고치지 않음)",
       "await until(()=>!S.dirty,10000); await w(800); const sv=await (await fetch('/api/deck/zsheetpic',{cache:'no-store'})).json(), o=(sv.sheets||[]).find(s=>s.id==='t02'), d=o&&(o.drawings||[])[0];"
       " return (!!o&&J(o.size)===J({rows:10,cols:5})&&!!d&&d.w===400&&d.h===200&&SIZE(10,5))||J({srv:o?{size:o.size,d:DR(d)}:null,...SZ()});"))
A(step("[3] '＋ 행 20개 더'(#addRows) 실제 누름 → 보이는 끝(18)에서 20 더해 size 38 × 6(문서 size 10 이 아니라 viewDims 기준)",
       "await until(()=>SIZE(38,6),4000); await w(300); return SIZE(38,6)||J(SZ());",
       cdp_js="window.__hit=null; return J(CLKEL(q('#addRows'),true));"))
A(step("[3] 실제 Ctrl+Z 한 번 → size 10 × 5 로 되돌아감",
       "await until(()=>SIZE(10,5),4000); await w(300); return SIZE(10,5)||J(SZ());", pre=UNDO_PRE, cdp=CTRLZ))

# ---- 4 원본 크기 · 크기 배율(탭 P)
A(tab("[4] 탭 P 실제 누름", 2))
A(step("[4] B2 에 800 × 400 PNG 붙여넣기 → 600 × 300 · nw 800 · nh 400",
       "const ok=await PASTE(1,1), d=DOF(LAST()); return (ok&&d.at==='B2'&&d.w===600&&d.h===300&&d.nw===800&&d.nh===400)||J(SZ());"))
A(step("[4] 그림 실제 누름 → 속성 패널: '원본 크기' 800 × 400 px · '크기 배율(%)' 가로 75 · 세로 75(넣을 때 줄인 비율) · 비율 고정 켬",
       "await until(()=>NAT(),4000); await w(300); const p=PANEL(), id=LAST();"
       " return (S.drawSel&&S.drawSel.has(id)&&p.nat==='800 × 400 px'&&p.labels.includes('원본 크기')&&p.labels.some(t=>t.includes('크기 배율'))&&p.psx==='75'&&p.psy==='75'&&p.lock===true)||J({...p,hit:window.__hit});",
       pre="await SIDE(); S.drawSel=null; X.markDrawings(); if(window.NexaSheetSide) NexaSheetSide.renderProps(true); await w(200); return !!q('#sp-props');",
       cdp_js="window.__hit=null; window.__pid=LAST(); return J(CLKPIC(window.__pid));"))
# 5 비율 고정
A(step("[5] 비율 고정 켠 채 가로 칸에 50 + 실제 Enter → 400 × 200(원본의 절반) · 세로 칸도 50",
       "await until(()=>{const d=DOF(window.__pid); return d&&d.w===400;},4000); await w(300); const d=DOF(window.__pid), p=PANEL();"
       " return (d.w===400&&d.h===200&&p.psx==='50'&&p.psy==='50'&&p.lock===true)||J({...p,hit:window.__hit});",
       cdp_js=type_in("SI('psx')", "50")))
A(step("[5] 비율 고정 칸 실제 누름 → 끔",
       "await w(200); const p=PANEL(); return p.lock===false||J({...p,hit:window.__hit});",
       cdp_js="window.__hit=null; return J(CLKEL(LOCK(),true));"))
A(step("[5] 비율 고정 끈 채 세로 칸에 200 + 실제 Enter → 세로만 800(너비 400 그대로) · 가로 칸 50 · 세로 칸 200",
       "await until(()=>{const d=DOF(window.__pid); return d&&d.h===800;},4000); await w(300); const d=DOF(window.__pid), p=PANEL();"
       " return (d.w===400&&d.h===800&&p.psx==='50'&&p.psy==='200'&&p.lock===false)||J({...p,hit:window.__hit});",
       cdp_js=type_in("SI('psy')", "200")))
A(step("[5] A1 실제 누름(그림 풀림) → 그림 실제 다시 누름 → 패널을 새로 그렸는데도(표시 붙인 옛 칸이 아님) 비율 고정은 꺼진 채 · 배율 50 · 200",
       "await until(()=>S.drawSel&&S.drawSel.has(window.__pid)&&NAT()&&LOCK()&&!LOCK().dataset.zold,4000); await w(300); const p=PANEL();"
       " return (!!LOCK()&&!LOCK().dataset.zold&&p.lock===false&&p.psx==='50'&&p.psy==='200')||J({...p,old:LOCK()?LOCK().dataset.zold||null:'none',hit:window.__hit});",
       cdp_js=("window.__hit=null; GW().scrollTo(0,0); await w(300); if(LOCK()) LOCK().dataset.zold='1';"
               " return J([...CLKEL(td(0,0)),{...MS('mouseMoved',2,2),wait:300},...CLKPIC(window.__pid)]);")))
# 6 자르기 · 원래 크기
A(step("[6] 자르기 왼 10 + 실제 Enter → crop[0] 0.1 · '원본 크기' 글 = '800 × 400 px · 자른 뒤 720 × 400 px'",
       "await until(()=>{const d=DOF(window.__pid); return d&&Array.isArray(d.crop)&&d.crop[0]===0.1&&/자른 뒤/.test(NAT()||'');},4000); await w(300); const p=PANEL();"
       " return (p.nat==='800 × 400 px · 자른 뒤 720 × 400 px')||J({...p,hit:window.__hit});",
       cdp_js=type_in("q('#sp-props input[data-ns=\"cropL\"]')", "10")))
A(step("[6] 자르기 오른 10 + 실제 Enter → '자른 뒤 640 × 400 px' · 배율 = 자른 뒤 기준(가로 400/640 = 62.5 · 세로 800/400 = 200)",
       "await until(()=>{const d=DOF(window.__pid); return d&&Array.isArray(d.crop)&&d.crop[2]===0.1&&/640/.test(NAT()||'');},4000); await w(300); const p=PANEL();"
       " return (p.nat==='800 × 400 px · 자른 뒤 640 × 400 px'&&p.psx==='62.5'&&p.psy==='200')||J({...p,hit:window.__hit});",
       cdp_js=type_in("q('#sp-props input[data-ns=\"cropR\"]')", "10")))
A(step("[6] '원래 크기'(button[data-da=natural]) 실제 누름 → 640 × 400(자른 뒤 원래 크기) · 배율 가로 100 · 세로 100",
       "await until(()=>{const d=DOF(window.__pid); return d&&d.w===640&&d.h===400;},4000); await w(400); const p=PANEL();"
       " return (p.psx==='100'&&p.psy==='100')||J({...p,hit:window.__hit});",
       cdp_js="window.__hit=null; return J(CLKEL(q('#sp-props button[data-da=\"natural\"]'),true));"))
A(step("[6] 비율 고정 칸 다시 실제 누름 → 켬(크기 640 × 400 그대로)",
       "await w(200); const d=DOF(window.__pid), p=PANEL(); return (p.lock===true&&d.w===640&&d.h===400)||J({...p,hit:window.__hit});",
       cdp_js="window.__hit=null; return J(CLKEL(LOCK(),true));"))
A(step("[6] 비율 고정 켠 채 가로 칸 50 + 실제 Enter → 320 × 200(자른 뒤 640 × 400 의 절반) · 두 칸 50",
       "await until(()=>{const d=DOF(window.__pid); return d&&d.w===320;},4000); await w(300); const d=DOF(window.__pid), p=PANEL();"
       " return (d.w===320&&d.h===200&&p.psx==='50'&&p.psy==='50'&&p.lock===true)||J({...p,hit:window.__hit});",
       cdp_js=type_in("SI('psx')", "50")))
A(step("[6] 가로 칸 100 + 실제 Enter(비율 고정) → 640 × 400 = '원래 크기' 와 같은 크기 · 두 칸 100",
       "await until(()=>{const d=DOF(window.__pid); return d&&d.w===640;},4000); await w(300); const d=DOF(window.__pid), p=PANEL();"
       " return (d.w===640&&d.h===400&&p.psx==='100'&&p.psy==='100')||J({...p,hit:window.__hit});",
       cdp_js=type_in("SI('psx')", "100")))

# ---- 7 틀 고정 · 큰 시트
A(tab("[7] 탭 F(틀 고정 B3 · size 12 × 8) 실제 누름", 3))
A(step("[7] 틀 고정 탭의 C10(스크롤 쪽)에 붙여넣기 → 그림 층 00 · size 24 × 10(= drawNeed)",
       "const ok=await PASTE(9,2), id=LAST(), d=DOF(id), n=d&&NEED(d), L=dr(id)&&dr(id).closest('.drw-q');"
       " return (ok&&d.at==='C10'&&n.rows===24&&n.cols===10&&SIZE(24,10)&&!!L&&L.dataset.q==='00')||J(SZ({need:n,q:L?L.dataset.q:null}));"))
A(step("[7] 실제 Ctrl+Z 한 번 → 그림 0 · size 12 × 8",
       "await until(()=>DS().length===0,4000); await w(300); return (DS().length===0&&SIZE(12,8))||J(SZ());", pre=UNDO_PRE, cdp=CTRLZ))
A(tab("[7] 탭 B(size 2000 × 8) 실제 누름", 4))
A(step("[7] 큰 시트 끝 A1999 에 붙여넣기 → size 2013 × 8(1999행 + 12행 + 여유 2) · 그림 요소가 격자에 그려짐",
       "const ok=await PASTE(1998,0), id=LAST(), d=DOF(id), n=d&&NEED(d); await w(300);"
       " return (ok&&d.at==='A1999'&&n.rows===2013&&n.cols===8&&SIZE(2013,8)&&X.G.rows===2013&&!!dr(id))||J(SZ({need:n,el:!!dr(id)}));"))
A(step("[7] 실제 Ctrl+Z 한 번 → 그림 0 · size 2000 × 8",
       "await until(()=>DS().length===0,4000); await w(300); return (DS().length===0&&SIZE(2000,8))||J(SZ());", pre=UNDO_PRE, cdp=CTRLZ))

# ---- 8 덤프 - 탭별 size · drawings[].nw/nh(화면 모형 · 서버 저장본)
A(step("[8] 덤프 - 탭별 size · viewDims · drawings[](at · w · h · nw · nh · crop) 를 화면 모형과 서버 저장본에서 · 기대: G 그림 nw 800 · P 그림 640 × 400 · nw 800 · crop · O size 10 × 5 · F 12 × 8 · B 2000 × 8 · 두 쪽 같음",
       ("await until(()=>!S.dirty,10000); await w(800); const sv=await (await fetch('/api/deck/zsheetpic',{cache:'no-store'})).json();"
        " const one=(s)=>({id:s.id,size:s.size||null,draws:(s.drawings||[]).map(DR)});"
        " const loc=S.deck.sheets.map(one), srv=(sv.sheets||[]).map(one), by=(a,id)=>a.find(s=>s.id===id)||{draws:[]};"
        " const g=by(loc,'t01').draws[0], p=by(loc,'t03').draws[0];"
        " const ok=J(loc)===J(srv)&&!!g&&g.nw===800&&g.nh===400&&!!p&&p.w===640&&p.h===400&&p.nw===800&&p.nh===400&&J(p.crop)===J([0.1,0,0.1,0])"
        "&&J(by(loc,'t02').size)===J({rows:10,cols:5})&&J(by(loc,'t04').size)===J({rows:12,cols:8})&&by(loc,'t04').draws.length===0&&J(by(loc,'t05').size)===J({rows:2000,cols:8})&&by(loc,'t05').draws.length===0;"
        " window.__dump={loc,srv}; return ok||J({loc,srv});")))

SHEET = "/studio/sheet.html?deck=zsheetpic"
CLEAN = r"""const r={}; r.del=!!(await (await fetch('/api/decks',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({action:'delete',id:'zsheetpic'})})).json()).ok;
localStorage.removeItem('sheetZoom-zsheetpic'); localStorage.removeItem('nexa-clipNative');
const lst=await (await fetch('/api/decks',{cache:'no-store'})).text(); r.left=lst.includes('"zsheetpic"')?'listed':'gone';
return (r.del&&r.left==='gone')||JSON.stringify(r);"""

doc = {"base": "http://127.0.0.1:5667", "timeout": 600, "pages": [
    {"url": "/studio/#tbltest/1", "wait": 2500, "steps": [{"name": "그림 격자 늘리기 · 배율 시험 시트 만들기(zsheetpic - 탭 G · O 격자 밖 그림 · P · F 틀 고정 · B 2000행 · 서버 PC 클립보드 길 끔)", "js": MAKE}]},
    {"url": SHEET, "wait": 2500, "steps": STEPS},
    {"url": "/studio/#tbltest/1", "wait": 2500, "steps": [{"name": "정리 - 덱 zsheetpic 지움 · nexa-clipNative 지움 · /api/decks 목록에 없음", "js": CLEAN}]},
]}
out.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
print("ok", out, "steps", sum(len(p["steps"]) for p in doc["pages"]))
