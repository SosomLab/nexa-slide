# 맞춤 안내선 보강 + 맞춤 줄(0.26.57 - 개발 2cddf1c · 750ed8d · 4653942) 화면 시나리오 → studio/tests/scenarios/alignguide_test.json
#   덱 = zalg(슬라이드 4장) · zalgpg(페이지 - zzcmpage 를 본뜸 · 쪽 나누기로 2쪽) · zalgsh(시트 - 도형 둘) - 이 시나리오 전용. 끝에 지운다(휴지통).
#   시작 · 끝에 localStorage nexa-sizelock:* · nexa-alignTo:* · nexa-guides 를 지운다(다른 시나리오가 끈 안내선 · 켠 토글을 물려받지 않게).
# 덮는 것(단계 이름 머리 = [편집기]):
#   1 슬라이드 1장 - 큰 상자 A(96,80 613×250 · 오른쪽 709) · 오른쪽 아래 그림 P1(760,403 160×101) · 그림 P2(520,520 150×93)
#     P2 를 실제로 (39,-120) 끌면 격자(8)로 (560,400) → 안내선이 A 오른쪽 709 · P1 위 403 에 붙여 (559,403).
#     선은 #ov .guide 둘 - 세로 709 = A 위(80)~P2 아래(496) · 가로 403 = P2 왼쪽(559)~P1 오른쪽(920)(전체 길이 아님)
#   2 슬라이드 2장 - 그림 Q1(700,100 160×101) · Q2(400,520 150×93) - Q2 아래 손잡이(s)를 +8 끌면 격자 624(h 104) → 같은 높이 101 에 붙음 · .nx-gmarks .nx-guide.eq 둘
#     (1장 배치에서는 P2 위가 P1 위에 붙어 있어 같은 높이 = 같은 아래 변이라 변 달라붙기가 먼저 이긴다 - 그래서 장을 나눴다)
#   3 슬라이드 3장 - 한 줄 R1(100,300 120×80) · R2(300,300) 간격 80 · R3(520,440 100×80)을 (503,301) 근처로 끌면 같은 간격(x 500) · .nx-guide.gap 둘
#   4 슬라이드 1장 - Ctrl 끌기 = 자유(격자 · 안내선 없음 · 555,410) / 옵션 '편집' 탭 '맞춤 안내선' 끔 → 격자만(552,408) · 안내선 없음 → 다시 켬
#   5 슬라이드 4장 - 맞춤 줄(#tab-props .nx-al-b[data-alg]) 하나 · 둘 · 셋 고름 · 토글 '슬라이드에 맞춤'(input[data-nal-to=slide] · nexa-alignTo:slide) · 실행 취소 한 번 · 저장 JSON
#   6 슬라이드 - 오른쪽 클릭 메뉴 '맞춤 ›' 8 항목 · Alt+Q '맞춤:' 8 줄
#   7 페이지 - 2쪽 개체 O2 하나 고름 → 맞춤 왼쪽 = 쪽 본문 왼쪽(S.box.l) · 위쪽 = 2쪽 본문 위(화면) · 간격 같게 흐림
#   8 시트 - 도형 하나 고름 = 맞춤 단추 8개 모두 흐림 + 까닭(둘 이상 · 셋 이상) · 둘 고름 = 맞춤 켬 · 왼쪽 맞춤 → 두 도형 왼쪽 같음 · 실행 취소
# 실제 마우스 · 키 = CDP(Input.dispatchMouseEvent - 끌기는 누름 + 움직임을 한 단계 · 놓기를 다음 단계로 나눠 끄는 중 안내선을 잰다) · 판정 = 상태 · DOM · 저장 JSON 대조(실패하면 J(판정 값))
# 실행: 나중에(5667 · testlock 이 빌 때) clipx_run.py alignguide_test   ·   생성: python mk_alignguide.py [--out <json>]
import json
import sys
from pathlib import Path

SC = Path(__file__).resolve().parents[4] / "studio" / "tests" / "scenarios"
IMG = "assets/images/t.png"


# ---------------------------------------------------------------- 시험 덱
def RECT(i, x, y, w, h, fill="#88CCEE"):
    return {"id": i, "type": "rect", "x": x, "y": y, "w": w, "h": h, "fill": fill}


def PIC(i, x, y, w, h):
    return {"id": i, "type": "image", "x": x, "y": y, "w": w, "h": h, "src": IMG}


SLIDE = {"id": "zalg", "title": "맞춤 안내선 시험 슬라이드", "slides": [
    {"id": "s1", "elements": [RECT("A", 96, 80, 613, 250, "#DDDDDD"), PIC("P1", 760, 403, 160, 101), PIC("P2", 520, 520, 150, 93)]},
    {"id": "s2", "elements": [PIC("Q1", 700, 100, 160, 101), PIC("Q2", 400, 520, 150, 93)]},
    {"id": "s3", "elements": [RECT("R1", 100, 300, 120, 80), RECT("R2", 300, 300, 120, 80), RECT("R3", 520, 440, 100, 80, "#F59E0B")]},
    {"id": "s4", "elements": [RECT("a1", 100, 100, 200, 100), RECT("a2", 400, 180, 120, 80), RECT("a3", 700, 260, 160, 60)]}]}
PBLOCKS = [{"id": "p01", "type": "p", "runs": [{"t": "첫 쪽 문단"}]}, {"id": "pbr", "type": "break", "kind": "page"},
           {"id": "p02", "type": "p", "runs": [{"t": "둘째 쪽 문단"}]}, {"id": "p03", "type": "p", "runs": [{"t": "끝 문단"}]}]
POBJS = [{"id": "O2", "type": "shape", "shape": "rect", "anchor": "p02", "rel": "page", "x": 100, "y": 150, "w": 40, "h": 20, "line": None, "fill": "#88CCEE"}]
SHEETD = {"id": "zalgsh", "title": "맞춤 안내선 시험 시트", "kind": "sheet", "slides": [], "sheets": [
    {"id": "t1", "name": "S1", "cells": {"A1": "맞춤"}, "drawings": [
        {"type": "shape", "id": "d1", "shape": "rect", "at": "B2", "dx": 4, "dy": 4, "w": 80, "h": 40, "fill": "#88CCEE"},
        {"type": "shape", "id": "d2", "shape": "rect", "at": "E6", "dx": 10, "dy": 6, "w": 60, "h": 30, "fill": "#F59E0B"}]}]}

# ---------------------------------------------------------------- CDP 키(mk_cmdfind.py 와 같은 꼴)
MODS = {"alt": 1, "ctrl": 2, "shift": 8}


def KEY(key, code, vk, mods=0, text=None, wait=120):
    p = {"key": key, "code": code, "windowsVirtualKeyCode": vk, "nativeVirtualKeyCode": vk, "modifiers": mods}
    return [{"method": "Input.dispatchKeyEvent", "params": {"type": "keyDown" if text else "rawKeyDown", **p, **({"text": text} if text else {})}, "wait": 20},
            {"method": "Input.dispatchKeyEvent", "params": {"type": "keyUp", **p}, "wait": wait}]


INS = lambda t, wait=500: [{"method": "Input.insertText", "params": {"text": t}, "wait": wait}]  # noqa: E731
ESC = KEY("Escape", "Escape", 27, wait=400)
ALT_Q = KEY("q", "KeyQ", 81, MODS["alt"], wait=500)

# ---------------------------------------------------------------- 공용 도우미(모든 단계 앞)
H = r"""const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s); const qa=(s)=>[...document.querySelectorAll(s)]; const J=(o)=>JSON.stringify(o);
const KD=(key,o,t)=>{const ev=new KeyboardEvent('keydown',{key,bubbles:true,cancelable:true,composed:true,...(o||{})});(t||document.activeElement||document.body).dispatchEvent(ev);return ev;};
const MS=(type,x,y,btn,bs,cc,mods)=>({method:'Input.dispatchMouseEvent',params:{type,x,y,button:btn,buttons:bs,clickCount:cc||0,modifiers:mods||0},wait:type==='mouseReleased'?450:(type==='mousePressed'?60:35)});
const CLK=(el,right)=>{ if(!el) return []; if(el.scrollIntoView) el.scrollIntoView({block:'nearest'}); const R=el.getBoundingClientRect(); if(!R.width||!R.height) return []; const x=Math.round(R.left+R.width/2), y=Math.round(R.top+R.height/2), b=right?'right':'left', bs=right?2:1; return [MS('mouseMoved',x,y,'none',0),MS('mousePressed',x,y,b,bs,1),MS('mouseReleased',x,y,b,0,1)]; };
const DRAG=(x0,y0,x1,y1,mods,n)=>{ const L=[MS('mouseMoved',x0,y0,'none',0),MS('mousePressed',x0,y0,'left',1,1)]; const k=n||8; for(let i=1;i<=k;i++) L.push(MS('mouseMoved',Math.round(x0+(x1-x0)*i/k),Math.round(y0+(y1-y0)*i/k),'left',1,0,mods||0)); window.__agEnd={x:x1,y:y1,mods:mods||0}; return L; };
const UP=()=>{ const e=window.__agEnd||{x:0,y:0,mods:0}; return [MS('mouseMoved',e.x,e.y,'left',1,0,e.mods),MS('mouseReleased',e.x,e.y,'left',0,1,e.mods)]; };
const lab=(b)=>{const s=[...b.querySelectorAll('span')].filter(x=>!x.classList.contains('k')).map(x=>x.textContent.trim()).filter(Boolean); return s.length?s[s.length-1]:b.textContent.replace('›','').replace(/^✓ /,'').trim();};
const menuLabs=()=>qa('.menu button[data-i]').map(lab);
const pal=()=>q('#cmdpal'); const palLabs=()=>qa('#cmdpal .it').map(it=>((it.querySelector('.l')||{}).textContent||'').trim()+(it.classList.contains('dis')?'(dis)':''));
const closeAll=async()=>{ if(window.NexaCmd&&NexaCmd.isOpen()) NexaCmd.close(); if(window.NexaPrefs&&NexaPrefs.isOpen&&NexaPrefs.isOpen()) NexaPrefs.close();
  for(let i=0;i<3&&q('.menu');i++){ KD('Escape',{},document); await w(150); if(q('.menu')){ document.body.dispatchEvent(new MouseEvent('mousedown',{bubbles:true})); await w(120);} } await w(60); return !pal()&&!q('.menu'); };
const LSCLR=()=>{ const ks=Object.keys(localStorage).filter(k=>k.indexOf('nexa-sizelock:')===0||k.indexOf('nexa-alignTo:')===0||k.indexOf('nexa-guides')===0); for(const k of ks) localStorage.removeItem(k); return ks; };
const LSLEFT=()=>Object.keys(localStorage).filter(k=>k.indexOf('nexa-sizelock:')===0||k.indexOf('nexa-alignTo:')===0||k.indexOf('nexa-guides')===0);
const SRV=async(id)=>await (await fetch('/api/deck/'+id,{cache:'no-store'})).json();
const AL=(how)=>q('.nx-al-b[data-nal-how="'+how+'"]');
const ALDIS=()=>qa('.nx-al-b[data-nal-how]').map(b=>b.dataset.nalHow+(b.disabled?':off':':on'));
const near=(a,b,t)=>typeof a==='number'&&Math.abs(a-b)<=(t===undefined?0.6:t);
"""

# ---------------------------------------------------------------- 편집기별 도우미
SL = r"""await until(()=>window.NexaStudioLink&&NexaStudioLink.S&&NexaStudioLink.S.id==='zalg'&&NexaStudioLink.S.deck&&document.body.dataset.ready==='1'&&window.NexaCmd&&NexaCmd.ready(),15000);
const S=window.NexaStudioLink.S; const ID='zalg';
const goS=async(n)=>{ if(S.cur!==n-1){ location.hash='#zalg/'+n; await until(()=>S.cur===n-1,6000); await w(500);} return S.cur===n-1; };
const E=(id)=>(S.deck.slides[S.cur].elements||[]).find(e=>e.id===id); const D=(id)=>q('#host .rs-el[data-id="'+id+'"]');
const K=(id)=>{ const d=D(id), e=E(id); return d&&e?d.getBoundingClientRect().width/e.w:1; };
const XY=(id)=>{ const e=E(id); return e?[e.x,e.y,e.w,e.h]:null; };
const GL=()=>qa('#ov .guide').map(g=>({l:parseFloat(g.style.left),t:parseFloat(g.style.top),w:parseFloat(g.style.width),h:parseFloat(g.style.height)}));
const GM=(k)=>qa('#ov .nx-gmarks .nx-guide.'+k).length;
const esc=async()=>{ if(document.activeElement&&/^(INPUT|TEXTAREA|SELECT)$/.test(document.activeElement.tagName)) document.activeElement.blur(); if(S.mode!=='edit'){ KD('e',{},document); await w(150);} KD('Escape',{},document); await w(120); KD('Escape',{},document); await w(120); };
const base=async(n)=>{ await closeAll(); await goS(n); await esc(); const a=document.activeElement; if(a&&a!==document.body&&a.blur) a.blur(); await w(80); };
const saved=async()=>{ await until(()=>!S.dirty,10000); await w(300); return !S.dirty; };
const undo=async()=>{ q('#undoBtn').click(); await w(450); };
const pickEls=async(ids)=>{ const c=(id,ctrl)=>{ const d=q('#tab-props .ellist [data-sel="'+id+'"]'); if(d) d.dispatchEvent(new MouseEvent('click',{bubbles:true,cancelable:true,ctrlKey:!!ctrl})); return !!d; }; let ok=c(ids[0]); await w(200); for(const id of ids.slice(1)){ ok=c(id,true)&&ok; await w(200);} await w(200); return ok; };
const SELS=()=>{ const s=S.sel?[S.sel]:[]; const m=(S.multi||[]).filter(x=>x!==S.sel); return [...s,...m].sort(); };
const prefTo=async(on)=>{ NexaPrefs.open(); await until(()=>q('.nxp-back'),3000); const t=q('.nxp-back .nxp-tabs [data-tab="edit"]'); if(t){ t.click(); await w(250);} const i=q('.nxp-back input[data-pref="guides"]'); const was=i?i.checked:null; if(i&&i.checked!==on){ i.click(); await w(250);} const now=i?i.checked:null; const c=q('.nxp-back [data-close]'); if(c) c.click(); await w(250); return {tab:!!t, inp:!!i, was, now, ls:localStorage.getItem('nexa-guides'), on:NexaObjects.guidesOn(), open:!!q('.nxp-back')}; };
"""
PG = r"""await until(()=>window.NexaPageEditor&&document.body.dataset.ready==='1'&&q('.pg-obj[data-id="O2"]')&&q('.pg-sheet[data-n="2"]'),20000); await w(600);
const PE=window.NexaPageEditor, S=PE.S, ID='zalgpg';
const OB=(id)=>(S.deck.objects||[]).find(o=>o.id===id); const OE=(id)=>q('.pg-obj[data-id="'+id+'"]');
const sheet2=()=>q('.pg-sheet[data-n="2"]'); const mmPx=()=>sheet2().getBoundingClientRect().height/S.box.h;
const saved=async()=>{ await until(()=>!S.dirty,10000); await w(300); return !S.dirty; };
const sideProps=async()=>{ const SD=PE.side(); if(SD&&SD.tab()!=='props'){ SD.showTab('props'); await w(300);} return !!q('#sp-props'); };
const pickO=async(id)=>{ await closeAll(); const el=OE(id); el.scrollIntoView({block:'center'}); await w(250); const r=el.getBoundingClientRect(); el.dispatchEvent(new MouseEvent('contextmenu',{bubbles:true,cancelable:true,button:2,clientX:r.left+2,clientY:r.top+2})); await until(()=>q('.menu'),2000); await closeAll(); await sideProps(); await w(300); return !!q('#sp-props .nx-al-b'); };
"""
SH = r"""await until(()=>window.NexaSheet&&NexaSheet.S&&NexaSheet.S.deck&&document.body.dataset.ready==='1'&&window.NexaSheetSide&&q('#draws .drw[data-did="d2"]'),15000); await w(400);
const N=NexaSheet, X=N.x, S=N.S, ID='zalgsh';
const dr=(id)=>q('#draws .drw[data-did="'+id+'"]'); const LT=(id)=>Math.round(dr(id).getBoundingClientRect().left);
const DW=(id)=>(X.sheet().drawings||[]).find(d=>d.id===id);
const side=async()=>{ document.body.classList.remove('noside'); NexaSheetSide.showTab('props'); await w(250); NexaSheetSide.renderProps(true); await w(250); return !!q('#sp-props'); };
const saved=async()=>{ await until(()=>!S.dirty,10000); await w(300); return !S.dirty; };
"""
ED_PRE = {"slide": SL, "page": PG, "sheet": SH}
ED_NAME = {"slide": "슬라이드", "page": "페이지", "sheet": "시트"}


def step(app, name, js, pre=None, cdp=None, cdpjs=None, dump=False, timeout=None):
    base = H + ED_PRE[app]
    s = {"name": f"[{ED_NAME[app]}] {name}"}
    if pre:
        s["pre"] = base + pre
    if cdpjs:
        s["cdpJs"] = base + cdpjs
    if cdp:
        s["cdp"] = cdp
    s["js"] = base + js
    if dump:
        s["dump"] = True
    if timeout:
        s["timeout"] = timeout
    return s


def bare(name, js, timeout=None):
    s = {"name": name, "js": H + js}
    if timeout:
        s["timeout"] = timeout
    return s


# 요소 id 를 (dx, dy) 슬라이드 px 만큼 끄는 누름 + 움직임(놓지 않음) - 가운데를 누르고 화면 px 은 정수로
def drag_js(eid, dx, dy, mods=0):
    return ("const d=D('__ID__'); if(!d) return J([]); const k=K('__ID__'), R=d.getBoundingClientRect(), x0=Math.round(R.left+R.width/2), y0=Math.round(R.top+R.height/2);"
            " return J(DRAG(x0,y0,Math.round(x0+(__DX__)*k),Math.round(y0+(__DY__)*k),__M__,10));"
            ).replace("__ID__", eid).replace("__DX__", str(dx)).replace("__DY__", str(dy)).replace("__M__", str(mods))


# ---------------------------------------------------------------- 1~6. 슬라이드
def slide_steps():
    a = "slide"
    return [
        step(a, "① 1장 P2 를 실제로 눌러 (39,-120) 끄는 중 - 격자 (560,400) 에서 안내선이 A 오른쪽 709 · P1 위 403 에 붙임 → 미리 보기 P2 = (559,403) · #ov .guide 둘 · 세로 709 = 80~496 · 가로 403 = 559~920(전체 길이 아님) · 간격 · 크기 표시 없음",
             r"""await w(250); const g=GL(), v=g.find(x=>near(x.l,709)&&x.w===0), h=g.find(x=>near(x.t,403)&&x.h===0); const r={xy:XY('P2'), n:g.length, g, gap:GM('gap'), eq:GM('eq')};
return (near(r.xy[0],559)&&near(r.xy[1],403)&&r.n===2&&!!v&&near(v.t,80)&&near(v.h,416)&&!!h&&near(h.l,559)&&near(h.w,361)&&!r.gap&&!r.eq)||J(r);""",
             pre=r"""await base(1); window.__ag0=XY('P2'); return J(window.__ag0)===J([520,520,150,93]);""", cdpjs=drag_js("P2", 39, -120)),
        step(a, "② 놓기 → P2 = (559,403) · 안내선 지워짐 · 실행 취소 한 번 → (520,520)",
             r"""await w(300); const r={xy:XY('P2'), g:GL().length+GM('gap')+GM('eq')}; await undo(); r.back=XY('P2'); return (near(r.xy[0],559)&&near(r.xy[1],403)&&r.g===0&&J(r.back)===J([520,520,150,93]))||J(r);""",
             cdpjs="return J(UP());"),
        step(a, "③ Ctrl 을 누른 채 (35,-110) 끄는 중 = 자유(격자 · 안내선 없음) → 미리 보기 ≈ (555,410) · #ov .guide 0",
             r"""await w(250); const r={xy:XY('P2'), n:GL().length, m:GM('gap')+GM('eq')}; return (near(r.xy[0],555,1.01)&&near(r.xy[1],410,1.01)&&r.n===0&&r.m===0)||J(r);""",
             pre=r"""await base(1); return J(XY('P2'))===J([520,520,150,93])||J(XY('P2'));""", cdpjs=drag_js("P2", 35, -110, 2)),
        step(a, "④ Ctrl 놓기 → P2 ≈ (555,410)(격자 아님) · 실행 취소 → (520,520)",
             r"""await w(300); const r={xy:XY('P2')}; await undo(); r.back=XY('P2'); return (near(r.xy[0],555,1.01)&&near(r.xy[1],410,1.01)&&r.xy[1]%8!==0&&J(r.back)===J([520,520,150,93]))||J(r);""",
             cdpjs="return J(UP());"),
        step(a, "⑤ 옵션 창(NexaPrefs) '편집' 탭 '맞춤 안내선' 끔 → localStorage nexa-guides = '0' · NexaObjects.guidesOn() false · 창 닫힘",
             r"""const r=await prefTo(false); return (r.tab&&r.inp&&r.was===true&&r.now===false&&r.ls==='0'&&r.on===false&&!r.open)||J(r);""",
             pre="await base(1); return true;"),
        step(a, "⑥ 안내선 끈 채 같은 (35,-110) 끄는 중 → 격자만 = (552,408) · #ov .guide 0",
             r"""await w(250); const r={xy:XY('P2'), n:GL().length, m:GM('gap')+GM('eq')}; return (J(r.xy.slice(0,2))===J([552,408])&&r.n===0&&r.m===0)||J(r);""",
             pre=r"""await base(1); return true;""", cdpjs=drag_js("P2", 35, -110)),
        step(a, "⑦ 놓기 → (552,408) · 실행 취소 → (520,520) · 옵션 다시 켬(nexa-guides 키 없음 · guidesOn true)",
             r"""await w(300); const r={xy:XY('P2')}; await undo(); r.back=XY('P2'); r.pref=await prefTo(true); return (J(r.xy.slice(0,2))===J([552,408])&&J(r.back)===J([520,520,150,93])&&r.pref.now===true&&r.pref.ls===null&&r.pref.on===true)||J(r);""",
             cdpjs="return J(UP());"),
        step(a, "⑧ 2장 Q2 를 실제로 눌러 고름(크기 손잡이 #ov .hd[data-h=s])",
             r"""await w(300); return (S.sel==='Q2'&&!!q('#ov .hd[data-h="s"]'))||J({sel:S.sel, hd:qa('#ov .hd').map(h=>h.dataset.h)});""",
             pre="await base(2); return true;", cdpjs="return J(CLK(D('Q2')));"),
        step(a, "⑨ Q2 아래 손잡이(s)를 +8 끄는 중 - 격자 624(h 104) → 이웃 Q1 높이 101 에 붙음 · .nx-gmarks .nx-guide.eq 둘 · 변 안내선(#ov .guide) 없음",
             r"""await w(250); const r={xy:XY('Q2'), eq:GM('eq'), gy:qa('#ov .nx-gmarks .nx-guide.eq.gy').length, n:GL().length}; return (J(r.xy)===J([400,520,150,101])&&r.eq===2&&r.gy===2&&r.n===0)||J(r);""",
             cdpjs=r"""const h=q('#ov .hd[data-h="s"]'); if(!h) return J([]); const k=K('Q2'), R=h.getBoundingClientRect(), x0=Math.round(R.left+R.width/2), y0=Math.round(R.top+R.height/2); const y1=Math.round(y0+8*k), L=DRAG(x0,y0,x0,Math.round(y0+30*k),0,4); L.push(MS('mouseMoved',x0,Math.round(y0+16*k),'left',1,0,0),MS('mouseMoved',x0,y1,'left',1,0,0)); window.__agEnd={x:x0,y:y1,mods:0}; return J(L);"""),
        step(a, "⑩ 놓기 → Q2 h = 101(y 520 그대로) · 표시 지워짐 · 실행 취소 → h 93",
             r"""await w(300); const r={xy:XY('Q2'), m:GM('eq')}; await undo(); r.back=XY('Q2'); return (J(r.xy)===J([400,520,150,101])&&r.m===0&&J(r.back)===J([400,520,150,93]))||J(r);""",
             cdpjs="return J(UP());"),
        step(a, "⑪ 3장 한 줄(R1 · R2 간격 80) 옆으로 R3 을 (503,301) 근처로 끄는 중 → 같은 간격 x 500 · 위 300 · .nx-guide.gap 둘",
             r"""await w(250); const r={xy:XY('R3'), gap:GM('gap'), gx:qa('#ov .nx-gmarks .nx-guide.gap.gx').length, n:GL().length}; return (J(r.xy)===J([500,300,100,80])&&r.gap===2&&r.gx===2)||J(r);""",
             pre=r"""await base(3); return J(XY('R3'))===J([520,440,100,80])||J(XY('R3'));""", cdpjs=drag_js("R3", -17, -139)),
        step(a, "⑫ 놓기 → R3 = (500,300) · R2–R3 간격 80 = R1–R2 간격 · 실행 취소 → (520,440)",
             r"""await w(300); const r={xy:XY('R3'), g1:E('R2').x-(E('R1').x+E('R1').w), g2:E('R3').x-(E('R2').x+E('R2').w)}; await undo(); r.back=XY('R3'); return (J(r.xy.slice(0,2))===J([500,300])&&r.g1===80&&r.g2===80&&J(r.back)===J([520,440,100,80]))||J(r);""",
             cdpjs="return J(UP());"),
        step(a, "⑬ 4장 a1 하나 고름 → 맞춤 줄 8 단추(.nx-al-b[data-alg]) · 간격 같게 둘은 흐림(풍선말 '셋 이상') · 토글 없음 · '가로 가운데' → a1 x 540(슬라이드 기준) · 실행 취소 한 번 → 100",
             r"""const r={n:qa('#tab-props .nx-al-b[data-alg]').length, dis:ALDIS(), tip:(AL('dx')||{}).title, to:!!q('#tab-props input[data-nal-to]')}; AL('c').click(); await w(400); r.x=E('a1').x; await undo(); r.back=E('a1').x;
return (r.n===8&&J(r.dis)===J(['l:on','c:on','r:on','t:on','m:on','b:on','dx:off','dy:off'])&&/셋 이상/.test(r.tip||'')&&!r.to&&r.x===540&&r.back===100)||J(r);""",
             pre=r"""await base(4); return await pickEls(['a1']);"""),
        step(a, "⑭ a1 · a2 고름 → 간격 같게 흐림 · 토글 '슬라이드에 맞춤'(input[data-nal-to=slide]) 꺼짐 · '왼쪽' → 둘 다 x 100(묶음 기준) · 실행 취소 한 번 → a2 x 400",
             r"""const t=q('#tab-props input[data-nal-to="slide"]'); const r={sel:SELS(), dis:ALDIS(), to:t?t.checked:null}; AL('l').click(); await w(400); r.x=[E('a1').x,E('a2').x]; await undo(); r.back=[E('a1').x,E('a2').x];
return (J(r.sel)===J(['a1','a2'])&&J(r.dis.slice(6))===J(['dx:off','dy:off'])&&r.to===false&&J(r.x)===J([100,100])&&J(r.back)===J([100,400]))||J(r);""",
             pre=r"""await base(4); return await pickEls(['a1','a2']);"""),
        step(a, "⑮ 토글 켬 → nexa-alignTo:slide = '1' · 간격 같게 켜짐(둘이라도 - ff5efd9) · 토글은 실행 취소 단계를 만들지 않음(S.undo 길이 그대로) · '오른쪽' → a1 x 1080 · a2 x 1160(슬라이드 오른쪽 끝 · 단계 +1) · 실행 취소 한 번 → 100 · 400(단계 처음 길이)",
             r"""const t=q('#tab-props input[data-nal-to="slide"]'); if(!t) return 'no toggle'; const U=()=>window.NexaStudioLink.S.undo.length, u0=U(); t.click(); await w(300); const r={ls:localStorage.getItem('nexa-alignTo:slide'), dis:ALDIS().slice(6), du:U()-u0}; AL('r').click(); await w(400); r.du2=U()-u0; r.x=[E('a1').x,E('a2').x]; await undo(); r.back=[E('a1').x,E('a2').x]; r.du3=U()-u0;
return (r.ls==='1'&&J(r.dis)===J(['dx:on','dy:on'])&&r.du===0&&r.du2===1&&J(r.x)===J([1080,1160])&&J(r.back)===J([100,400])&&r.du3===0)||J(r);""",
             pre=r"""await base(4); return await pickEls(['a1','a2']);"""),
        step(a, "⑯ 토글 끔(키 지워짐 · 실행 취소 단계 없음) · a1 · a2 · a3 고름 → '가로 간격 같게' → a2 x 440(양 끝 그대로) · 저장 JSON 도 440 · 실행 취소 한 번 → 400 · 저장 JSON 400",
             r"""const t=q('#tab-props input[data-nal-to="slide"]'); const U=()=>window.NexaStudioLink.S.undo.length, u0=U(); const was=!!(t&&t.checked); if(t&&t.checked){ t.click(); await w(300);} const r={ls:localStorage.getItem('nexa-alignTo:slide'), dis:ALDIS(), was, du:U()-u0}; if(r.du!==0) return J(r); AL('dx').click(); await w(400); r.x=[E('a1').x,E('a2').x,E('a3').x]; await saved();
const sx=(d)=>((d.slides||[])[3].elements||[]).map(e=>e.x); r.srv=sx(await SRV(ID)); await undo(); r.back=[E('a1').x,E('a2').x,E('a3').x]; await saved(); r.srv2=sx(await SRV(ID));
return (r.ls===null&&!r.dis.some(x=>/off/.test(x))&&J(r.x)===J([100,440,700])&&J(r.srv)===J([100,440,700])&&J(r.back)===J([100,400,700])&&J(r.srv2)===J([100,400,700]))||J(r);""",
             pre=r"""await base(4); return await pickEls(['a1','a2','a3']);"""),
        step(a, "⑰ a1 실제 오른쪽 클릭 → 메뉴 '맞춤 ›' → 8 항목(왼쪽 맞춤 … 세로 간격 같게) · 하나 고름이라 간격 같게 둘 흐림 · 토글 항목 없음",
             r"""const m=await until(()=>q('.menu'),2000); if(!m) return 'no menu'; const g=qa('.menu button[data-sub]').find(b=>lab(b)==='맞춤'); if(!g) return J({noSub:menuLabs()}); g.click(); await w(350);
const want=['왼쪽 맞춤','가로 가운데 맞춤','오른쪽 맞춤','위쪽 맞춤','세로 가운데 맞춤','아래쪽 맞춤','가로 간격 같게','세로 간격 같게']; const bs=qa('.menu button[data-i]'); const got=want.map(l=>{const b=bs.find(x=>lab(x)===l); return b?(b.disabled?'off':'on'):'-';}); const r={got, labs:menuLabs(), to:menuLabs().includes('슬라이드에 맞춤')}; await closeAll();
return (J(r.got)===J(['on','on','on','on','on','on','off','off'])&&!r.to)||J(r);""",
             pre=r"""await base(4); await pickEls(['a1']); return true;""", cdpjs="return J(CLK(D('a1'),true));"),
        step(a, "⑱ 실제 Alt+Q '맞춤:' 입력 → 기능 찾기에 '맞춤: …' 8 줄 → Esc",
             r"""await until(()=>pal(),2000); await w(300); const L=palLabs(), al=L.filter(x=>/^맞춤:/.test(x)); const r={n:al.length, al}; await closeAll(); return r.n===8||J({...r, L:L.slice(0,12)});""",
             pre=r"""await base(4); await pickEls(['a1']); return true;""", cdp=ALT_Q + INS("맞춤:")),
    ]


# ---------------------------------------------------------------- 7. 페이지
def page_steps():
    a = "page"
    return [
        step(a, "① 2쪽 개체 O2(p02 에 매임 · rel page) 실제 쪽 = 2(_page 1) · 고르면 맞춤 줄(#sp-props [data-po-al]) · 하나라 간격 같게 흐림 · 토글 없음",
             r"""const el=OE('O2'); const r={pg:el&&el._page, n:qa('#sp-props .nx-al-b[data-po-al]').length, dis:ALDIS(), to:!!q('#sp-props input[data-nal-to]')};
return (r.pg===1&&r.n===8&&J(r.dis.slice(6))===J(['dx:off','dy:off'])&&!r.to)||J(r);""",
             pre=r"""return await pickO('O2');"""),
        step(a, "② '왼쪽' → O2 x = 쪽 본문 왼쪽(S.box.l) · '위쪽' → O2 화면 위 = 2쪽 종이 위 + 위 여백(±1.5px) · 2쪽 그대로 · 실행 취소 두 번 → x 100",
             r"""const b=S.box; q('#sp-props [data-po-al="l"]').click(); await w(500); const r={x:OB('O2').x, l:b.l};
await pickO('O2'); q('#sp-props [data-po-al="t"]').click(); await w(700); const s2=sheet2().getBoundingClientRect(), o=OE('O2').getBoundingClientRect(); r.top=o.top-s2.top; r.want=b.t*mmPx(); r.pg=OE('O2')._page;
PE.undo(); await w(400); PE.undo(); await w(500); r.back=OB('O2').x; await saved();
return (near(r.x,b.l,0.05)&&near(r.top,r.want,1.5)&&r.pg===1&&r.back===100)||J(r);""",
             pre=r"""return await pickO('O2');"""),
    ]


# ---------------------------------------------------------------- 8. 시트
def sheet_steps():
    a = "sheet"
    return [
        step(a, "① 도형 d1 하나 고름 → 속성 패널 맞춤 단추(#sp-props .nx-al-b[data-nal]) 8개 모두 흐림 · 풍선말 까닭 '둘 이상'(맞춤) · '셋 이상'(간격) · 토글 없음(시트는 틀 없음)",
             r"""const bs=qa('#sp-props .nx-al-b[data-nal]'); const r={n:bs.length, dis:bs.filter(b=>b.disabled).length, tl:(q('#sp-props .nx-al-b[data-nal="l"]')||{}).title, tdx:(q('#sp-props .nx-al-b[data-nal="dx"]')||{}).title, to:!!q('#sp-props input[data-nal-to]')};
return (r.n===8&&r.dis===8&&/둘 이상/.test(r.tl||'')&&/셋 이상/.test(r.tdx||'')&&!r.to)||J(r);""",
             pre=r"""X.drawPick('d1'); await w(200); await side(); return true;"""),
        step(a, "② d1 · d2 고름 → 맞춤 6 켜짐 · 간격 같게 흐림 · '왼쪽' → 두 도형 화면 왼쪽 같음(±1) · 실행 취소(Ctrl+Z) → d2 at E6 · dx 10 그대로",
             r"""const r={dis:ALDIS(), l0:[LT('d1'),LT('d2')]}; const b=q('#sp-props .nx-al-b[data-nal="l"]'); if(!b) return J(r); b.click(); await w(500); r.l1=[LT('d1'),LT('d2')];
document.dispatchEvent(new KeyboardEvent('keydown',{key:'z',ctrlKey:true,bubbles:true,cancelable:true})); await w(500); const d=DW('d2'); r.back=d&&[d.at,d.dx]; await saved();
return (J(r.dis)===J(['l:on','c:on','r:on','t:on','m:on','b:on','dx:off','dy:off'])&&Math.abs(r.l1[0]-r.l1[1])<=1&&r.l0[0]!==r.l0[1]&&J(r.back)===J(['E6',10]))||J(r);""",
             pre=r"""X.drawPick('d1'); X.drawPick('d2',true); await w(200); await side(); return true;"""),
        step(a, "  (정리) 도형 고름 풂", r"""S.drawSel=null; X.markDrawings(); await w(200); return true;"""),
    ]


# ---------------------------------------------------------------- 준비 · 정리(허브 = 슬라이드 편집기 tbltest)
MKPG = r"""const mkPage=async()=>{ const tp=await (await fetch('/api/deck/zzcmpage',{cache:'no-store'})).json(); delete tp.version; const pg={...(tp.page||{}),header:{blocks:[]},footer:{blocks:[]},number:{show:false,pos:'footer-center'},first:null}; delete pg.even;
 const d={...tp,id:'zalgpg',title:'맞춤 안내선 시험 페이지',blocks:__PB__,objects:__PO__,page:pg}; delete d.comments; return d; };
const putD=async(id,d)=>(await fetch('/api/deck/'+id+'?force=1',{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)})).status;
""".replace("__PB__", json.dumps(PBLOCKS, ensure_ascii=False)).replace("__PO__", json.dumps(POBJS, ensure_ascii=False))
MAKE = MKPG + r"""const gone=LSCLR(); const r={gone, a:await putD('zalg',__SD__), b:await putD('zalgpg',await mkPage()), c:await putD('zalgsh',__HD__)};
return (r.a===200&&r.b===200&&r.c===200&&!LSLEFT().length)||J(r);""".replace("__SD__", json.dumps(SLIDE, ensure_ascii=False)).replace("__HD__", json.dumps(SHEETD, ensure_ascii=False))
CLEAN = r"""const del=async(id)=>{ const r=await fetch('/api/decks',{method:'POST',headers:{'Content-Type':'application/json'},body:J({action:'delete',id})}); let j=null; try{ j=await r.json(); }catch(e){} return !!(j&&j.ok); };
const r={del:[await del('zalg'), await del('zalgpg'), await del('zalgsh')]}; r.gone=LSCLR();
const lst=await (await fetch('/api/decks',{cache:'no-store'})).text(); r.left=['zalg','zalgpg','zalgsh'].filter(id=>lst.includes('"'+id+'"')); r.ls=LSLEFT();
return (r.del.every(Boolean)&&!r.left.length&&!r.ls.length)||J(r);"""


def build():
    pages = [{"url": "/studio/#tbltest/1", "wait": 2500, "steps": [bare("준비 - localStorage nexa-sizelock:* · nexa-alignTo:* · nexa-guides 지우기 · 시험 덱 셋 PUT(zalg 슬라이드 4장 · zalgpg 페이지 2쪽 · zalgsh 시트)", MAKE)]},
             {"url": "/studio/?ag=1#zalg/1", "wait": 3000, "steps": slide_steps()},
             {"url": "/studio/page.html?deck=zalgpg&ag=1", "wait": 3000, "steps": page_steps()},
             {"url": "/studio/sheet.html?deck=zalgsh&ag=1", "wait": 3000, "steps": sheet_steps()},
             {"url": "/studio/?h=2#tbltest/1", "wait": 2500, "steps": [bare("정리 - 덱 셋 지우기(휴지통) · localStorage 세 갈래 지우기 · /api/decks 목록에 없음", CLEAN)]}]
    return {"base": "http://127.0.0.1:5667", "timeout": 1200, "pages": pages}


if __name__ == "__main__":
    out = Path(sys.argv[sys.argv.index("--out") + 1]) if "--out" in sys.argv else SC / "alignguide_test.json"
    doc = build()
    out.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print("ok", out.name, sum(len(p["steps"]) for p in doc["pages"]), "단계")
