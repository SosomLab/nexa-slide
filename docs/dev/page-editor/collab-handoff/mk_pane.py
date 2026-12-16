# 패널 크기 조절 띠 공용 컴포넌트(PG-190 · 개발 c4afd0d - NexaSide.resizer) → studio/tests/scenarios/paneresize_test.json
# 끌기(합성 pointer) · 두 번 누름 · 키(합성 keydown - window 캡처 · 개체를 고른 채는 CDP 실제 키) · 창 폭(CDP Emulation.setDeviceMetricsOverride) · 접기
import json
from pathlib import Path

OUT = Path(__file__).resolve().parents[4] / "studio" / "tests" / "scenarios" / "paneresize_test.json"

H = r"""const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s); const qa=(s)=>[...document.querySelectorAll(s)]; const J=(o)=>JSON.stringify(o);
const W=(s)=>{const e=q(s); return e?Math.round(e.getBoundingClientRect().width*10)/10:-1;}; const Hh=(s)=>{const e=q(s); return e?Math.round(e.getBoundingClientRect().height*10)/10:-1;};
const LS=(k)=>{try{return localStorage.getItem(k);}catch(e){return 'x';}};
const drag=async(h,dx,dy)=>{ const r=h.getBoundingClientRect(), x=r.left+r.width/2, y=r.top+r.height/2; const o={bubbles:true,cancelable:true,button:0,buttons:1,pointerId:7,pointerType:'mouse',isPrimary:true};
 h.dispatchEvent(new PointerEvent('pointerdown',{...o,clientX:x,clientY:y})); for(let i=1;i<=4;i++){ window.dispatchEvent(new PointerEvent('pointermove',{...o,clientX:x+dx*i/4,clientY:y+(dy||0)*i/4})); await w(30);} window.dispatchEvent(new PointerEvent('pointerup',{...o,buttons:0,clientX:x+dx,clientY:y+(dy||0)})); await w(250); };
const key=async(h,k,shift)=>{ h.focus(); h.dispatchEvent(new KeyboardEvent('keydown',{key:k,shiftKey:!!shift,bubbles:true,cancelable:true})); await w(150); };
const dbl=async(h)=>{ h.dispatchEvent(new MouseEvent('dblclick',{bubbles:true,cancelable:true})); await w(250); };
const aria=(h)=>({role:h.getAttribute('role'),tab:h.tabIndex,now:+h.getAttribute('aria-valuenow'),min:+h.getAttribute('aria-valuemin'),max:+h.getAttribute('aria-valuemax')});
"""
EMU = lambda wd: [{"method": "Emulation.setDeviceMetricsOverride", "params": {"width": wd, "height": 900, "deviceScaleFactor": 1, "mobile": False}, "wait": 600}]
CLR = [{"method": "Emulation.clearDeviceMetricsOverride", "params": {}, "wait": 600}]

SL0 = "await until(()=>q('#left .thumb .vp')&&q('#railSplit')&&q('#rightSplit'),15000); await w(300); const R=q('#railSplit'), G=q('#rightSplit');\n"
SL = [
    dict(name="  (info) 슬라이드 처음 폭 · 손잡이 aria · 창 폭", js=SL0 + "return J({left:W('#left'),right:W('#right'),bottom:Hh('#bottom'),iw:innerWidth,rail:aria(R),right_:aria(G),keys:[LS('nexa-railW'),LS('nexa-rightW')]});", dump=True),
    dict(name="① 처음 여는 프로필 = 전과 같은 폭(왼쪽 226 · 오른쪽 392) · 손잡이 role=separator · tabindex 0 · aria-valuenow = 폭",
         js=SL0 + "const a=aria(R), b=aria(G); return Math.abs(W('#left')-226)<=1&&Math.abs(W('#right')-392)<=1&&a.role==='separator'&&a.tab===0&&b.role==='separator'&&Math.abs(a.now-226)<=1&&Math.abs(b.now-392)<=1||J({l:W('#left'),r:W('#right'),a,b});"),
    dict(name="② 끌기 - 왼쪽 레일 +60 · 오른쪽 패널 왼쪽으로 60(넓힘) → 폭이 따라가고 놓으면 열쇠에 값 · 썸네일 축척 = 새 폭 · 캔버스 맞춤이 가운데 폭 안",
         js=SL0 + "const l0=W('#left'), r0=W('#right'); await drag(R,60); await drag(G,-60); await w(400); const l1=W('#left'), r1=W('#right'); const v=q('#left .thumb .vp'), k=+(v.firstElementChild.style.transform.match(/scale\\(([0-9.]+)/)||[])[1];\n"
            "const st=q('#stage')||q('.stage'); const sr=st?st.getBoundingClientRect():null;\n"
            "return Math.abs(l1-l0-60)<=1&&Math.abs(r1-r0-60)<=1&&+LS('nexa-railW')===Math.round(l1)&&+LS('nexa-rightW')===Math.round(r1)&&Math.abs(k-v.clientWidth/1280)<0.002&&(!sr||sr.right<=innerWidth-r1+2)||J({l0,l1,r0,r1,k,vw:v.clientWidth,keys:[LS('nexa-railW'),LS('nexa-rightW')],sr:sr&&[sr.left,sr.right]});"),
    dict(name="③ 두 번 누름 = 처음 폭(226 · 392) · 열쇠 지워짐",
         js=SL0 + "await dbl(R); await dbl(G); return Math.abs(W('#left')-226)<=1&&Math.abs(W('#right')-392)<=1&&LS('nexa-railW')===null&&LS('nexa-rightW')===null||J({l:W('#left'),r:W('#right'),k:[LS('nexa-railW'),LS('nexa-rightW')]});"),
    dict(name="④ 키 - 오른쪽 손잡이에 초점 ← = +8 · Shift+← = +32 · → = −8 · Home = 240 · End = 최대(aria-valuemax) · aria-valuenow 따라감 · 열쇠 저장",
         js=SL0 + "const r0=W('#right'); await key(G,'ArrowLeft'); const a=W('#right'); await key(G,'ArrowLeft',true); const b=W('#right'); await key(G,'ArrowRight'); const c=W('#right'); await key(G,'Home'); const d=W('#right'); await key(G,'End'); const e=W('#right'), mx=aria(G).max;\n"
            "const ok=Math.abs(a-r0-8)<=1&&Math.abs(b-a-32)<=1&&Math.abs(c-b+8)<=1&&Math.abs(d-240)<=1&&Math.abs(e-mx)<=1&&Math.abs(aria(G).now-e)<=1&&+LS('nexa-rightW')===Math.round(e); await dbl(G); return ok||J({r0,a,b,c,d,e,mx,now:aria(G).now,k:LS('nexa-rightW')});"),
    dict(name="④b 왼쪽 레일 손잡이 → = +8(왼쪽 레일은 → 가 넓힘) · Home = 120 · End = min(480, 창 × 0.35)",
         js=SL0 + "const l0=W('#left'); await key(R,'ArrowRight'); const a=W('#left'); await key(R,'Home'); const b=W('#left'); await key(R,'End'); const c=W('#left'); await dbl(R);\n"
            "return Math.abs(a-l0-8)<=1&&Math.abs(b-120)<=1&&Math.abs(c-Math.min(480,innerWidth*0.35))<=1||J({l0,a,b,c,iw:innerWidth});"),
    dict(name="  (준비) 표가 아닌 첫 요소를 실제 마우스로 눌러 고름(표는 칸이 골라져 ← 가 칸 이동)",
         cdpJs="const S=window.NexaStudioLink.S, dom=(id)=>document.querySelector('#stage [data-id=\"'+id+'\"]')||document.querySelector('[data-id=\"'+id+'\"]'); const el=S.deck.slides[0].elements.find(e=>e.type!=='table'&&!e.locked&&dom(e.id)); window.__id=el.id; const r=dom(el.id).getBoundingClientRect(); const x=r.left+r.width/2, y=r.top+r.height/2; return JSON.stringify([{method:'Input.dispatchMouseEvent',params:{type:'mousePressed',x,y,button:'left',clickCount:1}},{method:'Input.dispatchMouseEvent',params:{type:'mouseReleased',x,y,button:'left',clickCount:1},wait:300}]);",
         js=SL0 + "const S=window.NexaStudioLink.S; window.__x0=S.deck.slides[0].elements.find(e=>e.id===window.__id).x; return J({id:window.__id,x0:window.__x0,sel:qa('.sel,[data-sel],.selected').length,act:document.activeElement&&document.activeElement.id});", dump=True),
    dict(name="⑤ 개체를 고른 채 오른쪽 손잡이에 초점 → 실제 ← 키 = 패널만 +8 · 개체 x 그대로",
         pre="document.querySelector('#rightSplit').focus()",
         cdp=[{"method": "Input.dispatchKeyEvent", "params": {"type": "rawKeyDown", "key": "ArrowLeft", "code": "ArrowLeft", "windowsVirtualKeyCode": 37}}, {"method": "Input.dispatchKeyEvent", "params": {"type": "keyUp", "key": "ArrowLeft", "code": "ArrowLeft", "windowsVirtualKeyCode": 37}, "wait": 300}],
         js=SL0 + "const S=window.NexaStudioLink.S; const x=S.deck.slides[0].elements.find(e=>e.id===window.__id).x; const r=W('#right'); return x===window.__x0&&Math.abs(r-400)<=1||J({x,x0:window.__x0,r});"),
    dict(name="⑥ 손잡이에 초점이 없으면 실제 ← 키 = 전과 같이 개체 이동(x 가 바뀜)",
         pre="document.querySelector('#rightSplit').blur()",
         cdp=[{"method": "Input.dispatchKeyEvent", "params": {"type": "rawKeyDown", "key": "ArrowLeft", "code": "ArrowLeft", "windowsVirtualKeyCode": 37}}, {"method": "Input.dispatchKeyEvent", "params": {"type": "keyUp", "key": "ArrowLeft", "code": "ArrowLeft", "windowsVirtualKeyCode": 37}, "wait": 300}],
         js=SL0 + "const S=window.NexaStudioLink.S; const x=S.deck.slides[0].elements.find(e=>e.id===window.__id).x; const r=W('#right'); const ok=x!==window.__x0&&Math.abs(r-400)<=1; if(x!==window.__x0){S.deck.slides[0].elements.find(e=>e.id===window.__id).x=window.__x0;} await dbl(G); return ok||J({x,x0:window.__x0,r});"),
    dict(name="⑥b Tab 으로 손잡이에 초점이 간 뒤 개체를 실제 마우스로 누르고 ← = 개체가 옮겨야(패널 그대로) - 누른 뒤에도 손잡이가 초점을 쥐면 패널이 바뀜",
         pre="document.querySelector('#rightSplit').focus()",
         cdpJs="const S=window.NexaStudioLink.S, d=document.querySelector('#stage [data-id=\"'+window.__id+'\"]')||document.querySelector('[data-id=\"'+window.__id+'\"]'); window.__x0=S.deck.slides[0].elements.find(e=>e.id===window.__id).x; const r=d.getBoundingClientRect(); const x=r.left+r.width/2, y=r.top+r.height/2; return JSON.stringify([{method:'Input.dispatchMouseEvent',params:{type:'mousePressed',x,y,button:'left',clickCount:1}},{method:'Input.dispatchMouseEvent',params:{type:'mouseReleased',x,y,button:'left',clickCount:1},wait:300},{method:'Input.dispatchKeyEvent',params:{type:'rawKeyDown',key:'ArrowLeft',code:'ArrowLeft',windowsVirtualKeyCode:37}},{method:'Input.dispatchKeyEvent',params:{type:'keyUp',key:'ArrowLeft',code:'ArrowLeft',windowsVirtualKeyCode:37},wait:300}]);",
         js=SL0 + "const S=window.NexaStudioLink.S, el=S.deck.slides[0].elements.find(e=>e.id===window.__id), x=el.x, r=W('#right'), act=document.activeElement&&(document.activeElement.id||document.activeElement.tagName); const ok=x!==window.__x0&&Math.abs(r-392)<=1; if(x!==window.__x0) el.x=window.__x0; if(Math.abs(r-392)>1) await dbl(G); G.blur(); return ok||J({x,x0:window.__x0,r,act});"),
    dict(name="⑥c 손잡이를 실제 마우스로 눌렀다 떼기만 = 초점을 가져가지 않음 · 폭 그대로",
         cdpJs="const r=document.querySelector('#rightSplit').getBoundingClientRect(); const x=r.left+r.width/2, y=r.top+r.height/2; return JSON.stringify([{method:'Input.dispatchMouseEvent',params:{type:'mousePressed',x,y,button:'left',clickCount:1}},{method:'Input.dispatchMouseEvent',params:{type:'mouseReleased',x,y,button:'left',clickCount:1},wait:300}]);",
         js=SL0 + "const act=document.activeElement; return act!==G&&Math.abs(W('#right')-392)<=1||J({act:act&&(act.id||act.tagName),r:W('#right')});"),
    dict(name="⑦ 1000px 창 - 양쪽을 끝까지 넓혀도 가운데 ≥ 360",
         cdp=EMU(1000), js=SL0 + "await drag(R,2000); await drag(G,-2000); await w(300); const l=W('#left'), r=W('#right'), c=innerWidth-l-r; const ok=innerWidth===1000&&c>=359; return ok||J({iw:innerWidth,l,r,c});"),
    dict(name="⑧ 1400px 창 - 오른쪽 End = 700(창 절반) · 레일 End = 480 (가운데 = 1400 − 480 − 700 = 220 < 360 이면 늦게 누른 쪽이 줄어듦 - 둘 다 따로 잼)",
         cdp=EMU(1400), js=SL0 + "await dbl(R); await dbl(G); await key(G,'End'); const r=W('#right'); await dbl(G); await key(R,'End'); const l=W('#left'); await dbl(R); return Math.abs(r-700)<=1&&Math.abs(l-480)<=1||J({iw:innerWidth,r,l});"),
    dict(name="⑨ 창을 줄이면 기억한 폭이 줄어 보이고 다시 키우면 복원(열쇠 값 그대로) - 1400 에서 오른쪽 600 → 900 창 → 1400 창",
         cdp=EMU(1400), js=SL0 + "await key(G,'Home'); for(let i=0;i<20&&W('#right')<600;i++) await key(G,'ArrowLeft',true); for(let i=0;i<10&&W('#right')>600;i++) await key(G,'ArrowRight'); window.__r600=W('#right'); return Math.abs(window.__r600-600)<=8&&+LS('nexa-rightW')===Math.round(window.__r600)||J({r:window.__r600,k:LS('nexa-rightW')});"),
    dict(name="⑨b 900 창 - 보이는 폭 < 기억 · 열쇠 그대로", cdp=EMU(900),
         js=SL0 + "await w(300); const r=W('#right'); return r<window.__r600-1&&+LS('nexa-rightW')===Math.round(window.__r600)||J({r,k:LS('nexa-rightW'),iw:innerWidth});"),
    dict(name="⑨c 1400 창으로 다시 - 기억한 폭으로 복원", cdp=EMU(1400),
         js=SL0 + "await w(300); const r=W('#right'); const ok=Math.abs(r-window.__r600)<=1&&+LS('nexa-rightW')===Math.round(window.__r600); await dbl(G); return ok||J({r,k:LS('nexa-rightW')});"),
    dict(name="⑩ 접으면 손잡이 숨음(norail · noright) · 펴면 다시", cdp=CLR,
         js=SL0 + "document.body.classList.add('norail','noright'); await w(200); const a=[R.getBoundingClientRect().width,G.getBoundingClientRect().width]; document.body.classList.remove('norail','noright'); await w(300); const b=[R.getBoundingClientRect().width,G.getBoundingClientRect().width];\n"
            "return a[0]===0&&a[1]===0&&b[0]>0&&b[1]>0||J({a,b});"),
    dict(name="⑩b 오른쪽 손잡이에 초점인 채 패널을 접으면 초점을 쥐고 있지 않음 · 실제 ← 가 (숨은) 패널 폭을 바꾸지 않음",
         pre="(()=>{const g=document.querySelector('#rightSplit'); window.__rw=document.querySelector('#right').getBoundingClientRect().width; g.focus(); document.body.classList.add('noright'); return 1;})()",
         cdp=[{"method": "Input.dispatchKeyEvent", "params": {"type": "rawKeyDown", "key": "ArrowLeft", "code": "ArrowLeft", "windowsVirtualKeyCode": 37}}, {"method": "Input.dispatchKeyEvent", "params": {"type": "keyUp", "key": "ArrowLeft", "code": "ArrowLeft", "windowsVirtualKeyCode": 37}, "wait": 300}],
         js=SL0 + "const act=document.activeElement, held=act===G; document.body.classList.remove('noright'); await w(300); const r=W('#right'), k=LS('nexa-rightW'); if(Math.abs(r-window.__rw)>1) await dbl(G); G.blur(); return !held&&Math.abs(r-window.__rw)<=1||J({held,act:act&&(act.id||act.tagName),r,r0:window.__rw,k});"),
    dict(name="⑪ 아래 패널(#bottomSplit · 가로 띠) - ↑ = +8 높이 · 두 번 누름 = 처음 높이 · 열쇠",
         js=SL0 + "const B=q('#bottomSplit'); if(!B||!B.getBoundingClientRect().height) return J({bottom:false}); const h0=Hh('#bottom'); await key(B,'ArrowUp'); const h1=Hh('#bottom'); const k=LS('nexa-bottomH'); await dbl(B); const h2=Hh('#bottom');\n"
            "return Math.abs(h1-h0-8)<=1&&+k===Math.round(h1)&&Math.abs(h2-h0)<=1&&LS('nexa-bottomH')===null||J({h0,h1,h2,k,a:aria(B)});"),
]

PG0 = r"""await until(()=>window.NexaPageEditor&&window.NexaPageEditor.S&&q('#ed > [data-id]')&&document.body.dataset.ready==='1'&&q('#railSplit')&&q('#sideSplit'),20000); const S=window.NexaPageEditor.S, PF=window.NexaPagePerf;
const settle=async()=>{let n=-1,k=0; for(let i=0;i<60&&k<4;i++){await w(150); if(PF.runs===n)k++; else {k=0; n=PF.runs;}}}; await settle(); const R=q('#railSplit'), G=q('#sideSplit');
"""
PGS = [
    dict(name="  (info) 페이지 처음 폭 · aria", js=H + PG0 + "return J({rail:W('#rail'),side:W('#side'),a:aria(R),b:aria(G),pages:S.pages,keys:[LS('nexaPageRailW'),LS('nexaPageSideW')]});", dump=True),
    dict(name="⑫ 페이지 - 처음 폭(레일 226 · 옆 392) · 끌기 레일 +60 · 옆 +60 → 열쇠 · 쪽 수 불변 · 레일 쪽 그림 축척이 새 폭에 맞음 · 종이가 가운데 안",
         js=H + PG0 + "const l0=W('#rail'), s0=W('#side'), p0=S.pages; await drag(R,60); await drag(G,-60); await settle(); const l1=W('#rail'), s1=W('#side'); const pr=q('#paper').getBoundingClientRect(), sc=q('#scroll').getBoundingClientRect();\n"
            "const t=q('#railFrames .thumb'), tr=t&&t.getBoundingClientRect();\n"
            "return Math.abs(l0-226)<=1&&Math.abs(s0-392)<=1&&Math.abs(l1-l0-60)<=1&&Math.abs(s1-s0-60)<=1&&+LS('nexaPageRailW')===Math.round(l1)&&+LS('nexaPageSideW')===Math.round(s1)&&S.pages===p0&&sc.left>=l1-1&&tr&&tr.width<=l1&&tr.width>l0-60||J({l0,s0,l1,s1,p0,p:S.pages,sc:[sc.left,sc.right],tr:tr&&tr.width,keys:[LS('nexaPageRailW'),LS('nexaPageSideW')]});"),
    dict(name="⑬ 페이지 - 키(옆 ← +8 · Home 240) · 두 번 누름 = 처음 폭 · 열쇠 지움 · 쪽 수 불변",
         js=H + PG0 + "const p0=S.pages; await dbl(R); await dbl(G); const s0=W('#side'); await key(G,'ArrowLeft'); const a=W('#side'); await key(G,'Home'); const b=W('#side'); await dbl(G); await settle();\n"
            "return Math.abs(s0-392)<=1&&Math.abs(a-s0-8)<=1&&Math.abs(b-240)<=1&&Math.abs(W('#side')-392)<=1&&LS('nexaPageSideW')===null&&LS('nexaPageRailW')===null&&S.pages===p0||J({s0,a,b,s:W('#side'),p0,p:S.pages});"),
    dict(name="  (info) 페이지 레일 손잡이에서 ↓ - 레일의 쪽 이동으로 가는지(손잡이 = 세로 띠라 ↑ ↓ 는 안 받음)",
         js=H + PG0 + "const y0=q('#scroll').scrollTop; await key(R,'ArrowDown'); await w(400); return J({w:W('#rail'),scroll:[y0,q('#scroll').scrollTop],act:document.activeElement&&(document.activeElement.id||document.activeElement.className)});", dump=True),
    dict(name="⑭ 페이지 - 접으면 손잡이 숨음(norail · noside)",
         js=H + PG0 + "document.body.classList.add('norail','noside'); await w(200); const a=[R.getBoundingClientRect().width,G.getBoundingClientRect().width]; document.body.classList.remove('norail','noside'); await w(300); return a[0]===0&&a[1]===0||J({a});"),
]
SH0 = r"""await until(()=>q('#sideSplit')&&q('#side'),15000); await w(800); const G=q('#sideSplit');
"""
SHS = [
    dict(name="⑮ 시트 - 옆 패널 처음 392 · 끌기 +60 → 열쇠 nexa-sheetSideW · 격자 오른쪽 끝이 옆 패널 왼쪽 안 · 두 번 누름 = 처음 · 왼쪽 미리보기 손잡이는 없음(원래 없음)",
         js=H + SH0 + "const s0=W('#side'); await drag(G,-60); await w(400); const s1=W('#side'); const k=LS('nexa-sheetSideW'); const g=(q('#grid')||q('#sheetWrap')||q('table')).getBoundingClientRect(); const sd=q('#side').getBoundingClientRect(); await dbl(G); const s2=W('#side');\n"
            "return Math.abs(s0-392)<=1&&Math.abs(s1-s0-60)<=1&&+k===Math.round(s1)&&Math.abs(s2-392)<=1&&LS('nexa-sheetSideW')===null&&!q('#railSplit')||J({s0,s1,s2,k,g:[g.left,g.right],sd:sd.left,rail:!!q('#railSplit')});"),
    dict(name="⑯ 시트 - 키 ← +8 · 접으면 손잡이 숨음(noside)",
         js=H + SH0 + "const s0=W('#side'); await key(G,'ArrowLeft'); const a=W('#side'); await dbl(G); document.body.classList.add('noside'); await w(200); const z=G.getBoundingClientRect().width; document.body.classList.remove('noside'); await w(200);\n"
            "return Math.abs(a-s0-8)<=1&&z===0||J({s0,a,z});"),
]


def fix(lst, head):
    out = []
    for d in lst:
        d = dict(d)
        if not d["js"].startswith(H):
            d["js"] = head + d["js"]
        out.append(d)
    return out


doc = {"base": "http://127.0.0.1:5667", "timeout": 300, "pages": [
    {"url": "/studio/#tbltest/1", "wait": 3000, "steps": fix(SL, H)},
    {"url": "/studio/page.html?deck=zzcmpage", "wait": 3000, "steps": PGS},
    {"url": "/studio/sheet.html?deck=zzcmsheet", "wait": 3000, "steps": SHS},
]}
OUT.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
print("ok", OUT)
