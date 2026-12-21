# 시트 수식 입력줄 키보드 접근(PG-199 · 개발 e86f6fc) → studio/tests/scenarios/fxkeys_test.json
#   초점 차례 이름 칸(#nameBox) → 쉐브론(#fxTog · 마크업은 입력줄 앞 · 보이는 자리는 CSS order 1 = 오른쪽 끝) → 줄 수 띠(#fxSplit · 펼침만) → 입력줄(#fxIn)
#   쉐브론 Enter · Space = 펼치기 · 접기(단추 기본) · 띠 aria-valuenow/min/max = 줄 수(1 ~ 화면 최대) · aria-label "수식 입력줄 높이(줄 수)"(en 사전)
#   띠 ↑ ↓ 한 줄 · Home/End 최소/최대 · 띠에 초점을 둔 채 Ctrl+Shift+U 로 접으면 초점은 쉐브론 · 그림을 고른 채 입력줄에 들어오면 그 선택을 푼다
# 키 · 마우스는 모두 CDP 실제 입력(Input.dispatchKeyEvent · Input.dispatchMouseEvent) - mk_fxbar.py 와 같은 도우미.
# 덱 = zfxkeys(이 시나리오 전용 · 탭 S + 도형 g1 at D2). localStorage 의 입력줄 · 띠 · 언어 값은 처음에 맡아 두고 끝에 되돌린다 · 덱은 지운다.
# 쪽: P0 덱 만들기 → P1 1~7 → P2 영어 8 → P3 정리 9
#   python mk_fxkeys.py [--out <json>]
import json
import sys
from pathlib import Path

SC = Path(__file__).resolve().parents[4] / "studio" / "tests" / "scenarios"
out = Path(sys.argv[sys.argv.index("--out") + 1]) if "--out" in sys.argv else SC / "fxkeys_test.json"

SH = lambda i, at, **k: {"type": "shape", "id": i, "shape": "rect", "at": at, "dx": 4, "dy": 4, "w": k.pop("w", 60), "h": k.pop("h", 30), "fill": k.pop("fill", "#88CCEE"), **k}
DECK = {"id": "zfxkeys", "title": "입력줄 키보드", "kind": "sheet", "slides": [], "sheets": [
    {"id": "t01", "name": "S", "cells": {"A1": "가\n나", "A2": 1, "B2": 2, "C2": 3}, "drawings": [SH("g1", "D2")]}]}

MAKE = r"""const put=async(id,d)=>(await fetch('/api/deck/'+id+'?force=1',{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)})).status;
const a=await put('zfxkeys',%s);
const keep=(k,s)=>{ if(sessionStorage.getItem(s)==null) sessionStorage.setItem(s, localStorage.getItem(k)==null?'\u0000':localStorage.getItem(k)); };
keep('nexa-sheet-fxbar','fxk_ls0'); keep('nexa-sheet-fxbar-px','fxk_px0'); keep('nexa-lang','fxk_lang0');
for (const k of ['nexa-sheet-fxbar','nexa-sheet-fxbar-px','sheetZoom-zfxkeys']) localStorage.removeItem(k);
return a===200||'put '+a;""" % json.dumps(DECK, ensure_ascii=False)

# 공용 - 모든 시트 단계(pre · cdpJs · js) 앞에 붙인다
PRE = r"""const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s); const qa=(s)=>[...document.querySelectorAll(s)]; const J=(o)=>JSON.stringify(o);
await until(()=>window.NexaSheet&&NexaSheet.S&&NexaSheet.S.deck&&q('#fxTog')&&document.body.dataset.ready==='1',15000);
const N=NexaSheet, X=N.x, S=N.S; const KEY='nexa-sheet-fxbar', LH=17, PAD=8, HT=(n)=>n*LH+PAD;
const fx=()=>q('#fxIn'), tog=()=>q('#fxTog'), sp=()=>q('#fxSplit'), bar=()=>q('#fbar'), ED=()=>X.ED();
const R1=(v)=>Math.round(v*10)/10;
const rc=(e)=>{const b=e.getBoundingClientRect(); return {l:R1(b.left),t:R1(b.top),r:R1(b.right),b:R1(b.bottom),w:R1(b.width),h:R1(b.height)};};
const ae=()=>{const a=document.activeElement; return a?(a.id||a.tagName):null;};
const isOpen=()=>tog().getAttribute('aria-expanded')==='true';
const mr=()=>Math.max(1,Math.floor((innerHeight*0.5-PAD)/LH));
const av=()=>{const e=sp(); return {now:e.getAttribute('aria-valuenow'),min:e.getAttribute('aria-valuemin'),max:e.getAttribute('aria-valuemax'),label:e.getAttribute('aria-label'),role:e.getAttribute('role'),ti:e.tabIndex,hidden:e.hidden};};
const st=()=>({open:isOpen(), ex:tog().getAttribute('aria-expanded'), h:fx().offsetHeight, spH:sp().hidden, ls:localStorage.getItem(KEY), foc:ae(), cur:[S.cur.r,S.cur.c]});
const cellRaw=(k)=>{const c=S.deck.sheets[S.ti].cells[k]; return c===undefined?null:c;};
const pick=async(r,c)=>{ if(document.activeElement===fx()){ fx().blur(); X.focusGrid(); } X.selectCell(r,c); await w(150); };
const openBar=async()=>{ if(!isOpen()){ tog().click(); await w(300); } return isOpen(); };
const dr=(id)=>q('#draws .drw[data-did="'+id+'"]'); const dObj=(id)=>{const d=(X.sheet().drawings||[]).find(z=>z.id===id); return d?J({at:d.at,dx:d.dx,dy:d.dy,w:d.w,h:d.h}):null;};
const MS=(type,x,y,o)=>({method:'Input.dispatchMouseEvent',params:{type,x:Math.round(x),y:Math.round(y),...(o||{})}});
const CLK=(e,n)=>{const b=e.getBoundingClientRect(), x=b.left+b.width/2, y=b.top+b.height/2; window.__hit=(document.elementFromPoint(x,y)||{}).id||''; const L=[MS('mouseMoved',x,y)]; for(let i=1;i<=(n||1);i++){ L.push(MS('mousePressed',x,y,{button:'left',buttons:1,clickCount:i})); L.push(MS('mouseReleased',x,y,{button:'left',buttons:0,clickCount:i})); } L[L.length-1].wait=400; return J(L);};
const geo=()=>{const f=rc(fx()), t=rc(tog()), b=rc(bar()), wr=rc(q('#fxWrap')), n=rc(q('#nameBox')); return {f,t,b,wr,n,ok:Math.abs(t.l-6-wr.r)<=1&&Math.abs(b.r-10-t.r)<=1&&Math.abs(wr.r-f.r)<=1&&f.w>100&&Math.abs(t.t-n.t)<=0.5};};
"""


def key(k, code, vk, mod=0, text=None, wait=350):
    """CDP 실제 키 한 번(누름 + 뗌). text 가 있으면 keyDown(글자 이벤트 - 단추 Enter · Space 기본 동작), 없으면 rawKeyDown(Tab · 화살표 · Home/End)."""
    down = {"type": "keyDown" if text else "rawKeyDown", "key": k, "code": code, "windowsVirtualKeyCode": vk, "nativeVirtualKeyCode": vk, "modifiers": mod}
    if text:
        down["text"] = text
        down["unmodifiedText"] = text
    return [{"method": "Input.dispatchKeyEvent", "params": down},
            {"method": "Input.dispatchKeyEvent", "params": {"type": "keyUp", "key": k, "code": code, "windowsVirtualKeyCode": vk, "nativeVirtualKeyCode": vk, "modifiers": mod}, "wait": wait}]


TAB = key("Tab", "Tab", 9)
STAB = key("Tab", "Tab", 9, 8)
ENTER = key("Enter", "Enter", 13, text="\r", wait=400)
SPACE = key(" ", "Space", 32, text=" ", wait=400)
DOWN = key("ArrowDown", "ArrowDown", 40, wait=250)
UP = key("ArrowUp", "ArrowUp", 38, wait=250)
HOME = key("Home", "Home", 36, wait=300)
END = key("End", "End", 35, wait=300)
CSU = key("U", "KeyU", 85, 10, wait=400)  # Ctrl(2) + Shift(8)

# 1 이름 칸 → Tab → 쉐브론
S1_PRE = r"""X.switchTab(0); await w(200); if(isOpen()){ tog().click(); await w(300); } await pick(1,0); q('#nameBox').focus(); await w(120); window.__fxk={foc:ae(),st:st()}; return true;"""
S1 = r"""const p=window.__fxk, g=geo(), s=st(), fv=tog().matches(':focus-visible');
return (p.foc==='nameBox'&&s.foc==='fxTog'&&g.ok&&g.t.l>g.wr.r&&!s.open&&s.ex==='false'&&s.h===25&&s.spH&&J(s.cur)===J([1,0]))||J({p,s,g,fv});"""

# 2 쉐브론 Enter → 펼침 / Space → 접힘
S2A_PRE = r"""if(ae()!=='fxTog'){ tog().focus(); await w(80); } window.__fxk={st:st(),a2:J(cellRaw('A2'))}; return true;"""
S2A = r"""const p=window.__fxk, s=st();
return (p.st.foc==='fxTog'&&!p.st.open&&s.open&&s.ex==='true'&&s.h===HT(3)&&!s.spH&&s.ls===J({open:true,rows:3})&&s.foc==='fxTog'&&J(s.cur)===J(p.st.cur)&&J(cellRaw('A2'))===p.a2)||J({p,s});"""
S2B_PRE = r"""if(ae()!=='fxTog'){ tog().focus(); await w(80); } window.__fxk={st:st()}; return true;"""
S2B = r"""const p=window.__fxk, s=st();
return (p.st.open&&!s.open&&s.ex==='false'&&s.h===25&&s.spH&&s.ls===J({open:false,rows:3})&&s.foc==='fxTog'&&J(s.cur)===J(p.st.cur))||J({p,s});"""

# 3 펼친 채 쉐브론에서 Tab → 띠
S3_PRE = r"""await openBar(); tog().focus(); await w(120); window.__fxk={st:st()}; return true;"""
S3 = r"""const p=window.__fxk, s=st(), a=av(), m=mr();
return (p.st.foc==='fxTog'&&p.st.open&&s.foc==='fxSplit'&&a.now==='3'&&a.min==='1'&&a.max===String(m)&&!!(a.label&&a.label.trim())&&!a.hidden&&s.h===HT(3))||J({p,s,a,m});"""

# 4 띠 키 - ↓↓↑ = 4줄 / Home = 1줄 / End = 최대
S4_PRE = r"""if(ae()!=='fxSplit'){ await openBar(); sp().focus(); await w(100); } window.__fxk={st:st(),a:av()}; return true;"""
S4A = r"""const p=window.__fxk, s=st(), a=av();
return (p.st.foc==='fxSplit'&&p.a.now==='3'&&a.now==='4'&&s.h===HT(4)&&s.ls===J({open:true,rows:4})&&s.foc==='fxSplit'&&s.open)||J({p,s,a});"""
S4B = r"""const p=window.__fxk, s=st(), a=av();
return (p.st.foc==='fxSplit'&&a.now==='1'&&a.min==='1'&&s.h===HT(1)&&s.ls===J({open:true,rows:1})&&s.foc==='fxSplit'&&s.open)||J({p,s,a});"""
S4C = r"""const p=window.__fxk, s=st(), a=av(), m=mr();
return (p.st.foc==='fxSplit'&&a.now===a.max&&a.max===String(m)&&s.h===HT(m)&&s.ls===J({open:true,rows:m})&&s.foc==='fxSplit'&&s.open)||J({p,s,a,m});"""

# 5 띠 Tab → 입력줄 · 입력줄 Tab / Shift+Tab = 칸 확정 · 이동
S5A_PRE = r"""await pick(1,1); await openBar(); sp().focus(); await w(120); window.__fxk={st:st(),u:S.undo.length,b2:J(cellRaw('B2'))}; return true;"""
S5A = r"""const p=window.__fxk, s=st();
return (p.st.foc==='fxSplit'&&s.foc==='fxIn'&&J(s.cur)===J([1,1])&&fx().value==='2'&&S.undo.length===p.u)||J({p,s,v:fx().value});"""
S5B = r"""const p=window.__fxk, s=st();
return (s.foc==='editor'&&J(s.cur)===J([1,2])&&J(cellRaw('B2'))===p.b2&&S.undo.length===p.u)||J({p,s});"""
S5C_PRE = r"""fx().focus(); await w(100); window.__fxk2={st:st(),u:S.undo.length,c2:J(cellRaw('C2'))}; return true;"""
S5C = r"""const p=window.__fxk2, s=st();
return (p.st.foc==='fxIn'&&J(p.st.cur)===J([1,2])&&s.foc==='editor'&&J(s.cur)===J([1,1])&&J(cellRaw('C2'))===p.c2&&S.undo.length===p.u)||J({p,s});"""

# 6 띠 초점 + Ctrl+Shift+U → 접힘 · 초점 쉐브론
S6_PRE = r"""X.focusGrid(); await w(80); await openBar(); sp().focus(); await w(120); window.__fxk={st:st(),b2:J(cellRaw('B2')),u:S.undo.length}; return true;"""
S6 = r"""const p=window.__fxk, s=st();
return (p.st.foc==='fxSplit'&&p.st.open&&!s.open&&s.ex==='false'&&s.spH&&s.h===25&&s.foc==='fxTog'&&J(cellRaw('B2'))===p.b2&&!(N.effCell(cellRaw('B2'))||{}).u&&S.undo.length===p.u)||J({p,s});"""

# 7 그림을 고른 채 입력줄 실제 클릭 → 선택 풀림 · Enter 뒤 ↓ 는 칸 이동
S7A_PRE = r"""X.focusGrid(); await pick(5,0); await w(100);
const e=dr('g1'), b=e.getBoundingClientRect(), cx=b.left+b.width/2, cy=b.top+b.height/2;
e.dispatchEvent(new PointerEvent('pointerdown',{bubbles:true,cancelable:true,button:0,clientX:cx,clientY:cy})); window.dispatchEvent(new PointerEvent('pointerup',{bubbles:true,clientX:cx,clientY:cy})); await w(300);
window.__fxk={sel:S.drawSel?[...S.drawSel]:[], on:qa('#draws .drw.on').length, cur:[S.cur.r,S.cur.c], d:dObj('g1'), u:S.undo.length}; return true;"""
S7A_CDP = r"""return CLK(fx());"""
S7A = r"""const p=window.__fxk, hit=window.__hit, s=st(), on=qa('#draws .drw.on').length, sel=S.drawSel?[...S.drawSel]:[];
return (J(p.sel)===J(['g1'])&&p.on===1&&on===0&&!sel.length&&s.foc==='fxIn'&&J(s.cur)===J(p.cur)&&dObj('g1')===p.d)||J({p,hit,s,on,sel,d:dObj('g1')});"""
S7B = r"""const p=window.__fxk, s=st(), on=qa('#draws .drw.on').length, sel=S.drawSel?[...S.drawSel]:[];
return (s.foc==='editor'&&J(s.cur)===J([p.cur[0]+2,p.cur[1]])&&on===0&&!sel.length&&dObj('g1')===p.d&&S.undo.length===p.u&&cellRaw('A6')===null)||J({p,s,on,sel,d:dObj('g1'),u:S.undo.length,a6:cellRaw('A6')});"""

# 8 영어 - 띠 aria-label
S8 = r"""const en=window.I18N?I18N.effective():null, raw=sp().getAttribute('aria-label'), tr=window.I18N?I18N.t(raw):null, WANT='Formula bar height (lines)', HG=/[ㄱ-ㆎ가-힣]/;
const got=raw===WANT?raw:tr;
return (en==='en'&&got===WANT&&!HG.test(got))||J({en,raw,tr,scoped:window.I18N?I18N.scoped:null});"""

# 9 정리 - localStorage 되돌림(맡아 둔 것만 · 두 번 불러도 같다) · 덱 지움 · 목록에 없음
S9 = r"""const J=(o)=>JSON.stringify(o);
const back=(k,s)=>{ const v=sessionStorage.getItem(s); if(v==null) return 'skip'; if(v==='\u0000') localStorage.removeItem(k); else localStorage.setItem(k,v); sessionStorage.removeItem(s); return (localStorage.getItem(k)==null?'\u0000':localStorage.getItem(k))===v; };
const r={ls:back('nexa-sheet-fxbar','fxk_ls0'), px:back('nexa-sheet-fxbar-px','fxk_px0'), lang:back('nexa-lang','fxk_lang0')}; localStorage.removeItem('sheetZoom-zfxkeys');
r.del=!!(await (await fetch('/api/decks',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({action:'delete',id:'zfxkeys'})})).json()).ok;
const lst=await (await fetch('/api/decks',{cache:'no-store'})).text(); r.left=lst.includes('"zfxkeys"')?'listed':'gone';
return (r.ls===true&&r.px===true&&r.lang===true&&r.del&&r.left==='gone')||J(r);"""


def step(name, js, pre=None, cdp_js=None, cdp=None, dump=False):
    s = {"name": name}
    if pre:
        s["pre"] = PRE + pre
    if cdp_js:
        s["cdpJs"] = PRE + cdp_js
    if cdp:
        s["cdp"] = cdp
    s["js"] = PRE + js
    if dump:
        s["dump"] = True
    return s


SHEET = "/studio/sheet.html?deck=zfxkeys"
P1 = [
    step("1 이름 칸(#nameBox) 에서 실제 Tab → 초점 #fxTog · 쉐브론은 여전히 입력줄 오른쪽 끝(#fxWrap 오른쪽 + 6 · #fbar 오른쪽 - 10 · 위 끝 = 이름 칸) · 접힘 그대로", S1, pre=S1_PRE, cdp=TAB),
    step("2 쉐브론 실제 Enter → 펼침(aria-expanded true · 3줄 59 · 띠 보임) · 기억 {open:true,rows:3} · 초점 쉐브론 · 지금 칸 · A2 그대로", S2A, pre=S2A_PRE, cdp=ENTER),
    step("2 쉐브론 실제 Space → 접힘(false · 25 · 띠 숨김) · 기억 {open:false,rows:3} · 초점 쉐브론", S2B, pre=S2B_PRE, cdp=SPACE),
    step("3 펼친 채 쉐브론에서 실제 Tab → 초점 #fxSplit · aria-valuenow '3' · valuemin '1' · valuemax = 화면 최대 줄 · aria-label 비지 않음", S3, pre=S3_PRE, cdp=TAB),
    step("4 띠에서 실제 ↓↓↑ → 4줄(valuenow '4' · 입력줄 높이 4줄 89) · 기억 rows 4 · 초점 띠", S4A, pre=S4_PRE, cdp=DOWN + DOWN + UP),
    step("4 띠에서 실제 Home → 1줄(valuenow '1' · 25) · 기억 rows 1", S4B, pre=S4_PRE, cdp=HOME),
    step("4 띠에서 실제 End → 최대(valuenow = valuemax = 화면 최대 줄 · 높이 그만큼) · 기억 rows 최대", S4C, pre=S4_PRE, cdp=END),
    step("5 B2 고르고 띠에서 실제 Tab → 초점 #fxIn(입력줄 값 '2') · 지금 칸 B2 그대로", S5A, pre=S5A_PRE, cdp=TAB),
    step("5 입력줄에서 실제 Tab → 칸 확정 · 오른쪽 C2 · 초점 #editor · B2 값 · 실행 취소 기록 그대로", S5B, cdp=TAB),
    step("5 C2 입력줄에서 실제 Shift+Tab → 왼쪽 B2 · 초점 #editor · C2 값 · 기록 그대로", S5C, pre=S5C_PRE, cdp=STAB),
    step("6 펼치고 띠에 초점 + 실제 Ctrl+Shift+U → 접힘(띠 숨김 · 25) · 초점 #fxTog(몸으로 떨어지지 않음) · B2 밑줄 · 기록 그대로", S6, pre=S6_PRE, cdp=CSU),
    step("7 A6 에서 도형 g1(D2) 고른 채(.drw.on 1) 입력줄 실제 마우스 클릭 → .drw.on 0 · S.drawSel 비움 · 초점 #fxIn · 지금 칸 A6 · 도형 저장 값(at · dx · dy · w · h) 그대로", S7A, pre=S7A_PRE, cdp_js=S7A_CDP),
    step("7 입력줄에서 실제 Enter → ↓ → 칸 이동(A6 → A7 → A8 · 초점 #editor) · 도형 선택 없음 · 도형 저장 값 그대로 · A6 빈칸 · 기록 그대로", S7B, cdp=ENTER + DOWN),
]
P2 = [step("8 영어(?lang=en) - 띠 aria-label 이 'Formula bar height (lines)'(속성 그대로 또는 I18N.t 사전 번역) · 한글 없음", S8)]
P3 = [{"name": "9 정리 - localStorage nexa-sheet-fxbar · nexa-sheet-fxbar-px · nexa-lang 을 시작 전 값으로 · sheetZoom-zfxkeys 지움 · 덱 zfxkeys 지움 · /api/decks 목록에 zfxkeys 없음", "js": S9}]

doc = {"base": "http://127.0.0.1:5667", "timeout": 300, "pages": [
    {"url": "/studio/#tbltest/1", "wait": 2500, "steps": [{"name": "입력줄 키보드 시험 시트 만들기(zfxkeys - 탭 S · 도형 g1 at D2) · localStorage 맡아 두기", "js": MAKE}]},
    {"url": SHEET, "wait": 2500, "steps": P1},
    {"url": SHEET + "&lang=en", "wait": 2500, "steps": P2},
    {"url": "/studio/#tbltest/1", "wait": 2500, "steps": P3},
]}
out.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
print("ok", out, "steps", sum(len(p["steps"]) for p in doc["pages"]))
