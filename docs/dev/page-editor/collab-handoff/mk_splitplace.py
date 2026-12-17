# 패널 손잡이 자리 공용 규칙(0.25.242 · 개발 5031d8f - nexa-shell.css .nx-pane · NexaSide.placeSplit) → studio/tests/scenarios/splitplace_test.json
# 워드 기준: [목록 | 스크롤바][손잡이][편집 영역] · 오른쪽 패널은 거울상. 세 화면(슬라이드 · 페이지 · 시트)에서 rect 로 판정.
# 스크롤바가 생기도록 창 높이를 줄인다(CDP Emulation 1200×520).
# 판정은 세 화면 같게(±0.5): 손잡이 폭 6 · 바깥 끝 = 패널 경계 = 편집 영역 시작 · 목록(스크롤바 포함) 끝 = 손잡이 안쪽 끝 - 패널 테두리가 있어도(--nx-pane-bw).
import json
from pathlib import Path

OUT = Path(__file__).resolve().parents[4] / "studio" / "tests" / "scenarios" / "splitplace_test.json"

H = r"""const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s); const J=(o)=>JSON.stringify(o);
const RC=(e)=>{const r=e.getBoundingClientRect(); return {l:Math.round(r.left*10)/10,r:Math.round(r.right*10)/10,t:Math.round(r.top),b:Math.round(r.bottom),w:Math.round(r.width*10)/10};};
const sbar=(e)=>e.offsetWidth-e.clientWidth-(parseFloat(getComputedStyle(e).borderLeftWidth)||0)-(parseFloat(getComputedStyle(e).borderRightWidth)||0);
const leftRule=(pane,scr,h,mid)=>{ const P=RC(pane), S=RC(scr), G=RC(h), M=RC(mid); const ok=Math.abs(G.w-6)<=0.5&&Math.abs(G.r-P.r)<=0.5&&Math.abs(G.r-M.l)<=0.5&&Math.abs(S.r-G.l)<=0.5&&getComputedStyle(pane).overflowY!=='auto'&&getComputedStyle(pane).overflowY!=='scroll'&&h.parentElement===pane; return {ok,P,S,G,M,sb:sbar(scr),par:h.parentElement&&h.parentElement.id}; };
const rightRule=(pane,h,mid)=>{ const P=RC(pane), G=RC(h), M=RC(mid); const kids=[...pane.children].filter(c=>c!==h&&c.getBoundingClientRect().width>0); const minL=Math.min(...kids.map(c=>c.getBoundingClientRect().left)); const ok=Math.abs(G.w-6)<=0.5&&Math.abs(G.l-P.l)<=0.5&&Math.abs(G.l-M.r)<=0.5&&Math.abs(minL-G.r)<=0.5&&h.parentElement===pane; return {ok,P,G,M,minL:Math.round(minL*10)/10,par:h.parentElement&&h.parentElement.id}; };
const grab=(scr)=>{ const S=scr.getBoundingClientRect(); const x=S.right-2, y=S.top+S.height/2; const el=document.elementFromPoint(x,y); return {x,y,hit:el&&(el.id||el.className),ok:el===scr}; };
"""
EMU = [{"method": "Emulation.setDeviceMetricsOverride", "params": {"width": 1200, "height": 520, "deviceScaleFactor": 1, "mobile": False}, "wait": 800}]
CLR = [{"method": "Emulation.clearDeviceMetricsOverride", "params": {}, "wait": 600}]
KEY = lambda k, vk: [{"method": "Input.dispatchKeyEvent", "params": {"type": "rawKeyDown", "key": k, "code": k, "windowsVirtualKeyCode": vk}}, {"method": "Input.dispatchKeyEvent", "params": {"type": "keyUp", "key": k, "code": k, "windowsVirtualKeyCode": vk}, "wait": 350}]

SL0 = H + "await until(()=>q('#railScroll .thumb .vp')&&q('#railSplit')&&q('#rightSplit')&&window.NexaStudioLink,15000); await w(400); const L=q('#left'), RS=q('#railScroll'), R=q('#railSplit'), G=q('#rightSplit'), C=q('#center'), S=window.NexaStudioLink.S;\n"
SL = [
    dict(name="  (info) 슬라이드 - 창 · 장 수 · 레일 rect · 스크롤바 폭", cdp=EMU,
         js=SL0 + "return J({iw:innerWidth,ih:innerHeight,n:S.deck.slides.length,left:RC(L),rs:RC(RS),sh:RS.scrollHeight,ch:RS.clientHeight,sb:sbar(RS),R:RC(R),G:RC(G),cls:[L.className,q('#right').className]});", dump=True),
    dict(name="① 슬라이드 왼쪽 레일 = [썸네일 | 스크롤바][손잡이][가운데] - 손잡이는 #left 직접 자식 · 오른쪽 경계 · 폭 6 · #railScroll 에 스크롤바 · #left 는 스크롤 안 함",
         js=SL0 + "const o=leftRule(L,RS,R,C); return o.ok&&o.sb>0&&RS.scrollHeight>RS.clientHeight||J(o);"),
    dict(name="② 슬라이드 오른쪽 패널 = 거울상 [가운데][손잡이][탭 · 내용] - 손잡이는 #right 직접 자식 · 왼쪽 경계",
         js=SL0 + "const o=rightRule(q('#right'),G,C); return o.ok||J(o);"),
    dict(name="③ 스크롤바를 잡을 수 있음 - #railScroll 오른쪽 끝 2px 안쪽 = #railScroll(손잡이 아님)",
         js=SL0 + "const o=grab(RS); return o.ok||J(o);"),
    dict(name="④ 썸네일을 끝까지 내려도 손잡이 rect 그대로 · #left.scrollTop 0 · 손잡이 높이 = 레일 높이",
         js=SL0 + "const g0=RC(R); RS.scrollTop=RS.scrollHeight; await w(300); const g1=RC(R), st=RS.scrollTop, lt=L.scrollTop, P=RC(L); RS.scrollTop=0; await w(200);\n"
            "return st>0&&lt===0&&J(g0)===J(g1)&&Math.abs((g1.b-g1.t)-(P.b-P.t))<=1||J({g0,g1,st,lt,P});"),
    dict(name="⑤ PageDown 연타(가운데에 초점) → 지금 장 썸네일이 보이게 #railScroll 이 스크롤 · #left.scrollTop 0",
         pre="(()=>{const a=document.activeElement; if(a&&a.blur) a.blur(); window.NexaStudioLink.S.cur=0; return 1;})()",
         cdp=KEY("PageDown", 34) * 6,
         js=SL0 + "const t=q('#railScroll .thumb[data-i=\"'+S.cur+'\"]'); const tr=t&&t.getBoundingClientRect(), lr=RS.getBoundingClientRect(); const vis=tr&&tr.top>=lr.top-1&&tr.bottom<=lr.bottom+1; const need=RS.scrollHeight>RS.clientHeight;\n"
            "return S.cur>=Math.min(6,S.deck.slides.length-1)&&vis&&(!need||S.cur<3||RS.scrollTop>0)&&L.scrollTop===0||J({cur:S.cur,vis,st:RS.scrollTop,lt:L.scrollTop,tr:tr&&[tr.top,tr.bottom],lr:[lr.top,lr.bottom]});"),
    dict(name="⑥ 썸네일 오른쪽 클릭 메뉴가 뜸(이미지로 복사 포함) · 닫기",
         js=SL0 + "RS.scrollTop=0; await w(200); const t=q('#railScroll .thumb[data-i=\"0\"]'); const r=t.getBoundingClientRect(); t.dispatchEvent(new MouseEvent('contextmenu',{bubbles:true,cancelable:true,clientX:r.left+20,clientY:r.top+20})); await w(400);\n"
            "const m=[...document.querySelectorAll('.menu')].filter(e=>e.getBoundingClientRect().width>0); const txt=m.map(e=>e.innerText).join('|'); document.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true})); document.body.dispatchEvent(new MouseEvent('mousedown',{bubbles:true})); await w(200);\n"
            "return m.length>0&&/이미지로 복사/.test(txt)||J({n:m.length,txt:txt.slice(0,300)});"),
    dict(name="⑦ 접으면(norail · noright) 손잡이 숨음 · 펴면 같은 자리",
         js=SL0 + "const g0=RC(R), h0=RC(G); document.body.classList.add('norail','noright'); await w(250); const a=[R.getBoundingClientRect().width,G.getBoundingClientRect().width]; document.body.classList.remove('norail','noright'); await w(400); const g1=RC(R), h1=RC(G);\n"
            "return a[0]===0&&a[1]===0&&J(g0)===J(g1)&&J(h0)===J(h1)||J({a,g0,g1,h0,h1});"),
    dict(name="⑧ 아래 패널 가로 띠(#bottomSplit)는 그대로 - 세로 띠 규칙(.nx-split-x)이 붙지 않음",
         js=SL0 + "const B=q('#bottomSplit'); if(!B) return J({bottom:false}); return !B.classList.contains('nx-split-x')&&B.parentElement!==L&&B.parentElement!==q('#right')||J({cls:B.className,par:B.parentElement&&B.parentElement.id});"),
]

PG0 = H + r"""await until(()=>window.NexaPageEditor&&window.NexaPageEditor.S&&q('#ed > [data-id]')&&document.body.dataset.ready==='1'&&q('#railSplit')&&q('#sideSplit'),20000); await w(800);
const L=q('#rail'), RS=q('#railScroll'), R=q('#railSplit'), G=q('#sideSplit'), C=q('#scroll');
"""
PGS = [
    dict(name="  (info) 페이지 - 레일 rect · 스크롤바", cdp=EMU,
         js=PG0 + "return J({iw:innerWidth,ih:innerHeight,rail:RC(L),rs:RC(RS),sh:RS.scrollHeight,ch:RS.clientHeight,sb:sbar(RS),R:RC(R),G:RC(G),side:RC(q('#side')),scroll:RC(C)});", dump=True),
    dict(name="⑨ 페이지 레일 = 같은 규칙 [쪽 그림 | 스크롤바][손잡이][본문] - 레일 오른쪽 경계 안쪽 6px · 스크롤바를 잡을 수 있음",
         js=PG0 + "const o=leftRule(L,RS,R,C), g=grab(RS); const need=RS.scrollHeight>RS.clientHeight; return o.ok&&(!need||(o.sb>0&&g.ok))||J({o,g,need});"),
    dict(name="⑩ 페이지 옆 패널 = 거울상 [본문][손잡이][내용]",
         js=PG0 + "const o=rightRule(q('#side'),G,C); return o.ok||J(o);"),
    dict(name="⑪ 페이지 - 레일을 끝까지 내려도 손잡이 rect 그대로 · 접으면 숨음",
         js=PG0 + "const g0=RC(R); RS.scrollTop=RS.scrollHeight; await w(300); const g1=RC(R); RS.scrollTop=0; document.body.classList.add('norail','noside'); await w(200); const a=[R.getBoundingClientRect().width,G.getBoundingClientRect().width]; document.body.classList.remove('norail','noside'); await w(300);\n"
            "return J(g0)===J(g1)&&L.scrollTop===0&&a[0]===0&&a[1]===0||J({g0,g1,lt:L.scrollTop,a});"),
]
SH0 = H + "await until(()=>q('#sideSplit')&&q('#side')&&q('#center'),15000); await w(800); const G=q('#sideSplit');\n"
SHS = [
    dict(name="⑫ 시트 옆 패널 = 거울상 [격자][손잡이][내용] · 왼쪽 미리보기 손잡이 없음", cdp=EMU,
         js=SH0 + "const o=rightRule(q('#side'),G,q('#center')); return o.ok&&!q('#railSplit')||J(o);"),
    dict(name="⑬ 시트 - 접으면(noside) 손잡이 숨음 · 창 크기 원래대로",
         cdp=None,
         js=SH0 + "document.body.classList.add('noside'); await w(200); const z=G.getBoundingClientRect().width; document.body.classList.remove('noside'); await w(200); return z===0||J({z});"),
]
SHS[1].pop("cdp")
SHS.append(dict(name="  (정리) 창 크기 원래대로", cdp=CLR, js="return 'ok';", dump=True))

SETUP = r"""const put=async(id,d)=>(await fetch('/api/deck/'+id,{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)})).status;
const sl={title:'손잡이 자리',slides:Array.from({length:12},(_,i)=>({id:'s'+(i+1),elements:[{id:'t'+(i+1),type:'text',x:80,y:80,w:600,h:80,text:'장 '+(i+1)}]}))};
const a=await put('zsplit',sl); return a===200||JSON.stringify({a});"""

doc = {"base": "http://127.0.0.1:5667", "timeout": 300, "pages": [
    {"url": "/studio/#tbltest/1", "wait": 2500, "steps": [{"name": "덱 만들기 - zsplit(12장 · 썸네일 목록에 스크롤바가 생기게)", "js": SETUP}]},
    {"url": "/studio/#zsplit/1", "wait": 3000, "steps": SL},
    {"url": "/studio/page.html?deck=zzcmpage", "wait": 3000, "steps": PGS},
    {"url": "/studio/sheet.html?deck=zzcmsheet", "wait": 3000, "steps": SHS},
]}
OUT.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
print("ok", OUT)
