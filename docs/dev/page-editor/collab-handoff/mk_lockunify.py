# 속성 통일 2단계(0.26.58 - 세 편집기 개체 잠금 · 슬라이드 굵기 pt · 차트 계열 색) 화면 시나리오 → studio/tests/scenarios/lockunify_test.json
#   덱 = zlock(슬라이드 3장) · zlockpg(페이지 - zzcmpage 를 본뜸) · zlocksh(시트 - 도형 둘 + 차트) - 이 시나리오 전용. 끝에 지운다(휴지통).
#   시작 · 끝에 localStorage nexa-sizelock:* · nexa-alignTo:* · nexa-guides 를 지운다(다른 시나리오 기억을 물려받지 않게).
# 덮는 것(단계 이름 머리 = [편집기]):
#   잠금 - 패널 머리 자물쇠(button.nx-lockb[data-nx-lockb] · 자리 · aria-pressed · 머리 줄 넘침 없음) · 잠기면 손잡이 감춤 + 점선(nx-locked / .selbox.locked) · 패널 칸 꺼짐
#          · 실제 끌기 · 모서리 끌기 · Delete · Ctrl+] · 화살표 · 잘라내기(cut 이벤트) · 맞춤이 아무것도 바꾸지 않음(모형 그대로) · 복사 + 붙여넣기 = 사본은 안 잠김
#          · 오른쪽 클릭 메뉴 '잠금 풀기'(지우기 없음 · 복제 켜짐) · Alt+Q 기능 찾기 '잠금' / '잠금 풀기' · 저장 → 다시 열기에도 locked: true · 메뉴로 풀기
#   슬라이드 - 서식 줄(#ftb) 잠기면 복제 · 잠금 · 서식 복사 · 메모만 켜짐 · 풀면 지우기 다시 켜짐
#   슬라이드 굵기 pt - 1px = 0.75pt · 2px = 1.5pt 로 보임 · 열기만 해서는 저장 JSON 그대로 · 색만 바꿔도 굵기 그대로 · 같은 1.5pt 를 다시 골라도 2px · 굵게(2pt) = 2.67px
#   차트 계열 색 - 견본 색 = 그린 막대 색 · 색 창 #c00000 · '기본 색'(data-nc-none) · '기본 색으로'(data-sercolor-reset) · 실행 취소 한 번 = 한 단계 · 시트 data-d="c-color"
#   페이지 - 잠긴 글 상자의 본문을 눌러도 고른다(글 편집 아님)
# 실제 마우스 · 키 = CDP(Input.dispatchMouseEvent / dispatchKeyEvent) · 복사 · 잘라내기 · 붙여넣기 = 합성 ClipboardEvent(DataTransfer) · 판정 = 상태 · DOM · 저장 JSON(/api/deck/<id>) 대조(실패하면 J(판정 값))
# 실행: 나중에(5667 · testlock 이 빌 때) clipx_run.py lockunify_test   ·   생성: python mk_lockunify.py [--out <json>]
import json
import sys
from pathlib import Path

SC = Path(__file__).resolve().parents[4] / "studio" / "tests" / "scenarios"


# ---------------------------------------------------------------- 시험 덱
def RECT(i, x, y, w, h, fill="#88CCEE", **kw):
    return {"id": i, "type": "rect", "x": x, "y": y, "w": w, "h": h, "fill": fill, **kw}


S2_ELS = [RECT("W1", 100, 100, 240, 140, "#EEEEEE", stroke="#1F4E79", strokeWidth=1),
          RECT("W2", 420, 100, 240, 140, "#EEEEEE", stroke="#1F4E79", strokeWidth=2),
          {"id": "LN", "type": "line", "x1": 100, "y1": 400, "x2": 660, "y2": 400, "color": "#333333", "width": 2}]
CHART = {"id": "CH", "type": "chart", "chart": "bar", "x": 100, "y": 80, "w": 640, "h": 400, "categories": ["1분기", "2분기", "3분기"],
         "series": [{"name": "매출", "values": [120, 150, 110]}, {"name": "비용", "values": [80, 95, 130]}]}
SLIDE = {"id": "zlock", "title": "잠금 통일 시험 슬라이드", "slides": [
    {"id": "s1", "elements": [RECT("L", 200, 160, 240, 140, "#88CCEE", stroke="#333333", strokeWidth=2), RECT("M", 600, 300, 160, 100, "#F59E0B")]},
    {"id": "s2", "elements": S2_ELS},
    {"id": "s3", "elements": [CHART]}]}
PBLOCKS = [{"id": "p01", "type": "p", "runs": [{"t": "잠금 시험 첫 문단"}]}, {"id": "p02", "type": "p", "runs": [{"t": "둘째 문단"}]}]
POBJS = [{"id": "P1", "type": "shape", "shape": "rect", "anchor": "p01", "rel": "page", "x": 30, "y": 40, "w": 40, "h": 20, "line": None, "fill": "#88CCEE"},
         {"id": "P2", "type": "shape", "shape": "rect", "anchor": "p01", "rel": "page", "x": 100, "y": 40, "w": 30, "h": 20, "line": None, "fill": "#F59E0B"},
         {"id": "T1", "type": "shape", "shape": "rect", "anchor": "p01", "rel": "page", "x": 30, "y": 90, "w": 70, "h": 22, "fill": "#FFFFFF",
          "blocks": [{"id": "tb1", "type": "p", "runs": [{"t": "잠긴 글 상자 본문"}]}], "locked": True}]
T0 = {"A1": "분기", "B1": "매출", "C1": "비용", "A2": "1분기", "B2": 100, "C2": 50, "A3": "2분기", "B3": 200, "C3": 80, "A4": "3분기", "B4": 300, "C4": 120}
SHEETD = {"id": "zlocksh", "title": "잠금 통일 시험 시트", "kind": "sheet", "slides": [], "sheets": [
    {"id": "t1", "name": "S1", "cells": T0, "drawings": [
        {"type": "shape", "id": "d1", "shape": "rect", "at": "B8", "dx": 4, "dy": 4, "w": 120, "h": 60, "fill": "#88CCEE"},
        {"type": "shape", "id": "d2", "shape": "rect", "at": "E12", "dx": 10, "dy": 6, "w": 80, "h": 40, "fill": "#F59E0B"},
        {"type": "chart", "id": "c1", "chart": "column", "range": "A1:C4", "at": "H2", "dx": 0, "dy": 0, "w": 360, "h": 220}]}]}

# ---------------------------------------------------------------- CDP 키(mk_alignguide.py 와 같은 꼴)
MODS = {"alt": 1, "ctrl": 2, "shift": 8}


def KEY(key, code, vk, mods=0, text=None, wait=120):
    p = {"key": key, "code": code, "windowsVirtualKeyCode": vk, "nativeVirtualKeyCode": vk, "modifiers": mods}
    return [{"method": "Input.dispatchKeyEvent", "params": {"type": "keyDown" if text else "rawKeyDown", **p, **({"text": text} if text else {})}, "wait": 20},
            {"method": "Input.dispatchKeyEvent", "params": {"type": "keyUp", **p}, "wait": wait}]


INS = lambda t, wait=500: [{"method": "Input.insertText", "params": {"text": t}, "wait": wait}]  # noqa: E731
ALT_Q = KEY("q", "KeyQ", 81, MODS["alt"], wait=500)
DEL = KEY("Delete", "Delete", 46, wait=400)
CTRL_BR = KEY("]", "BracketRight", 221, MODS["ctrl"], wait=400)
RIGHT = KEY("ArrowRight", "ArrowRight", 39, wait=400)
KEYS3 = DEL + CTRL_BR + RIGHT

# ---------------------------------------------------------------- 공용 도우미(모든 단계 앞)
H = r"""const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s); const qa=(s)=>[...document.querySelectorAll(s)]; const J=(o)=>JSON.stringify(o);
const KD=(key,o,t)=>{const ev=new KeyboardEvent('keydown',{key,bubbles:true,cancelable:true,composed:true,...(o||{})});(t||document.activeElement||document.body).dispatchEvent(ev);return ev;};
const CE=(type,dt,t)=>{const ev=new ClipboardEvent(type,{clipboardData:dt||new DataTransfer(),bubbles:true,cancelable:true});(t||document.activeElement||document.body).dispatchEvent(ev);return ev;};
const MS=(type,x,y,btn,bs,cc,mods)=>({method:'Input.dispatchMouseEvent',params:{type,x,y,button:btn,buttons:bs,clickCount:cc||0,modifiers:mods||0},wait:type==='mouseReleased'?450:(type==='mousePressed'?60:35)});
const CLK=(el,right)=>{ if(!el) return []; if(el.scrollIntoView) el.scrollIntoView({block:'nearest'}); const R=el.getBoundingClientRect(); if(!R.width||!R.height) return []; const x=Math.round(R.left+R.width/2), y=Math.round(R.top+R.height/2), b=right?'right':'left', bs=right?2:1; return [MS('mouseMoved',x,y,'none',0),MS('mousePressed',x,y,b,bs,1),MS('mouseReleased',x,y,b,0,1)]; };
const DRAG=(x0,y0,x1,y1,mods,n)=>{ const L=[MS('mouseMoved',x0,y0,'none',0),MS('mousePressed',x0,y0,'left',1,1)]; const k=n||8; for(let i=1;i<=k;i++) L.push(MS('mouseMoved',Math.round(x0+(x1-x0)*i/k),Math.round(y0+(y1-y0)*i/k),'left',1,0,mods||0)); window.__agEnd={x:x1,y:y1,mods:mods||0}; return L; };
const UP=()=>{ const e=window.__agEnd||{x:0,y:0,mods:0}; return [MS('mouseMoved',e.x,e.y,'left',1,0,e.mods),MS('mouseReleased',e.x,e.y,'left',0,1,e.mods)]; };
const FULL=(x0,y0,x1,y1)=>DRAG(Math.round(x0),Math.round(y0),Math.round(x1),Math.round(y1),0,8).concat(UP());
const MOVE2=(el)=>{ if(!el) return []; if(el.scrollIntoView) el.scrollIntoView({block:'nearest'}); const R=el.getBoundingClientRect(), cx=R.left+R.width/2, cy=R.top+R.height/2; return FULL(cx,cy,cx+70,cy+50).concat(FULL(R.right-2,R.bottom-2,R.right+60,R.bottom+45)); };
const lab=(b)=>{const s=[...b.querySelectorAll('span')].filter(x=>!x.classList.contains('k')).map(x=>x.textContent.trim()).filter(Boolean); return s.length?s[s.length-1]:b.textContent.replace('›','').replace(/^✓ /,'').trim();};
const menuLabs=()=>qa('.menu button').map(lab);
const MI=(l)=>{ const b=qa('.menu button').find(x=>lab(x)===l); return b?(b.disabled?'off':'on'):'-'; };
const MCLICK=(l)=>{ const b=qa('.menu button').find(x=>lab(x)===l&&!x.disabled); if(b) b.click(); return !!b; };
const pal=()=>q('#cmdpal'); const palLabs=()=>qa('#cmdpal .it').map(it=>((it.querySelector('.l')||{}).textContent||'').trim()+(it.classList.contains('dis')?'(dis)':''));
const closeAll=async()=>{ if(window.NexaCmd&&NexaCmd.isOpen()) NexaCmd.close(); if(window.NexaPrefs&&NexaPrefs.isOpen&&NexaPrefs.isOpen()) NexaPrefs.close(); if(window.NexaColor&&NexaColor.busy&&NexaColor.busy()) NexaColor.close();
  for(let i=0;i<3&&q('.menu');i++){ KD('Escape',{},document); await w(150); if(q('.menu')){ document.body.dispatchEvent(new MouseEvent('mousedown',{bubbles:true})); await w(120);} } await w(60); return !pal()&&!q('.menu'); };
const LSCLR=()=>{ const ks=Object.keys(localStorage).filter(k=>k.indexOf('nexa-sizelock:')===0||k.indexOf('nexa-alignTo:')===0||k.indexOf('nexa-guides')===0); for(const k of ks) localStorage.removeItem(k); return ks; };
const LSLEFT=()=>Object.keys(localStorage).filter(k=>k.indexOf('nexa-sizelock:')===0||k.indexOf('nexa-alignTo:')===0||k.indexOf('nexa-guides')===0);
const SRV=async(id)=>await (await fetch('/api/deck/'+id,{cache:'no-store'})).json();
const AL=(how)=>q('.nx-al-b[data-nal-how="'+how+'"]');
const blur=()=>{ const a=document.activeElement; if(a&&a!==document.body&&a.blur) a.blur(); return document.activeElement===document.body; };
const RGB=(c)=>{ if(!c) return null; const d=document.createElement('i'); d.style.color=c; document.body.appendChild(d); const v=getComputedStyle(d).color; d.remove(); return v; };
const LKB=(row)=>{ const b=row&&row.querySelector('[data-nx-lockb]'); if(!b) return {b:false, row:!!row}; const R=row.getBoundingClientRect(), B=b.getBoundingClientRect();
  return {b:true, n:row.querySelectorAll('[data-nx-lockb]').length, cls:b.classList.contains('nx-lockb'), on:b.classList.contains('on'), pr:b.getAttribute('aria-pressed'), right:Math.round(R.right-B.right), top:Math.round(B.top-R.top), inV:B.top>=R.top-6&&B.top<=R.bottom, ovf:row.scrollWidth-row.clientWidth, dis:b.disabled, svg:!!b.querySelector('svg.nx-lock-i')}; };
const LKOK=(x,on)=>!!x&&x.b&&x.n===1&&x.cls&&x.on===on&&x.pr===String(on)&&x.right>=-1&&x.right<=16&&x.inV&&x.ovf<=0&&!x.dis&&x.svg;
const LEFT=(host)=>host?[...host.querySelectorAll('input,select,textarea,button')].filter(c=>!c.disabled).map(c=>c.matches('[data-nx-lockb]')?'lockb':c.matches('[data-copy]')?'copy':c.matches('[data-nx-keep]')?'keep':(c.dataset.f||c.dataset.ns||c.dataset.k||c.dataset.d||c.tagName)):null;
const CTLN=(host)=>host?host.querySelectorAll('input,select,textarea,button').length:0;
const LEFTOK=(L)=>!!L&&L.includes('lockb')&&L.every(x=>x==='lockb'||x==='copy'||x==='keep');
const HID=(els)=>els.every(h=>getComputedStyle(h).display==='none');
const NM=(c)=>c.matches('[data-nx-lockb]')?'lockb':c.matches('[data-copy]')?'copy':c.matches('[data-nx-keep]')?'keep':(c.dataset.f||c.dataset.ns||c.dataset.k||c.dataset.d||c.dataset.z||c.dataset.nal||c.dataset.poAl||c.dataset.poOrd||c.tagName);
const DIS=(host)=>host?[...host.querySelectorAll('input,select,textarea,button')].filter(c=>c.disabled).map(NM):null;
const DIS0SET=(k,host)=>{ const L=DIS(host); localStorage.setItem('lkTest:dis:'+k,J(L)); return L; }; const DIS0=(k)=>localStorage.getItem('lkTest:dis:'+k);
"""

# ---------------------------------------------------------------- 편집기별 도우미
SL = r"""await until(()=>window.NexaStudioLink&&NexaStudioLink.S&&NexaStudioLink.S.id==='zlock'&&NexaStudioLink.S.deck&&document.body.dataset.ready==='1'&&window.NexaCmd&&NexaCmd.ready(),15000);
const S=window.NexaStudioLink.S; const ID='zlock';
const goS=async(n)=>{ if(S.cur!==n-1){ location.hash='#zlock/'+n; await until(()=>S.cur===n-1,6000); await w(500);} return S.cur===n-1; };
const E=(id)=>(S.deck.slides[S.cur].elements||[]).find(e=>e.id===id); const D=(id)=>q('#host .rs-el[data-id="'+id+'"]');
const XY=(id)=>{ const e=E(id); return e?[e.x,e.y,e.w,e.h]:null; }; const IDS=()=>(S.deck.slides[S.cur].elements||[]).map(e=>e.id);
const esc=async()=>{ if(document.activeElement&&/^(INPUT|TEXTAREA|SELECT)$/.test(document.activeElement.tagName)) document.activeElement.blur(); if(S.mode!=='edit'){ KD('e',{},document); await w(150);} KD('Escape',{},document); await w(120); KD('Escape',{},document); await w(120); };
const base=async(n)=>{ await closeAll(); await goS(n); await esc(); blur(); await w(80); };
const saved=async()=>{ await until(()=>!S.dirty,10000); await w(300); return !S.dirty; };
const undo=async()=>{ q('#undoBtn').click(); await w(450); };
const pickEls=async(ids)=>{ const c=(id,ctrl)=>{ const d=q('#tab-props .ellist [data-sel="'+id+'"]'); if(d) d.dispatchEvent(new MouseEvent('click',{bubbles:true,cancelable:true,ctrlKey:!!ctrl})); return !!d; }; let ok=c(ids[0]); await w(250); for(const id of ids.slice(1)){ ok=c(id,true)&&ok; await w(250);} await w(250); return ok; };
const SELS=()=>{ const s=S.sel?[S.sel]:[]; const m=(S.multi||[]).filter(x=>x!==S.sel); return [...s,...m].sort(); };
const P=()=>q('#tab-props'); const HEAD=()=>q('#tab-props .elhead');
const FTB=()=>qa('#ftb button, #ftb input, #ftb select').filter(c=>!c.disabled).map(c=>c.dataset.f||(c.classList.contains('nx-more')?'more':'?')); const FTBN=()=>qa('#ftb button, #ftb input, #ftb select').length;
const FTBOK=(L)=>L.includes('lock')&&L.every(x=>x==='dup'||x==='fmtcopy'||x==='lock'||x==='memo'||x==='more');
const fb=(f)=>q('#ftb [data-f="'+f+'"]');
const LWI=()=>q('#tab-props [data-nsp] input[data-ns="lw"]'); const LW=()=>{ const i=LWI(); return i?i.value:null; };
const LWLAB=()=>qa('#tab-props [data-nsp] label').map(l=>l.textContent.trim()).filter(t=>/^굵기/.test(t));
const setLW=async(v)=>{ const i=LWI(); if(!i) return false; i.value=v; i.dispatchEvent(new Event('change',{bubbles:true})); await w(450); return true; };
const FILLS=(id)=>[...new Set(qa('#host .rs-el[data-id="'+id+'"] svg rect').map(x=>x.getAttribute('fill')).filter(f=>f&&f!=='none').map(RGB))];
const SW=(i)=>{ const b=q('#tab-props [data-sercolor="'+i+'"] i'); return b?RGB(b.style.backgroundColor||b.style.background):null; };
const serPick=async(i,v)=>{ const b=q('#tab-props [data-sercolor="'+i+'"]'); if(!b) return 'no swatch'; b.click(); await w(350); const d=q('.menu.nx-color'); if(!d) return 'no dlg';
  const c=v?[...d.querySelectorAll('button[data-nc]')].find(x=>String(x.dataset.nc).toLowerCase()===v):d.querySelector('button[data-nc-none]'); if(!c){ await closeAll(); return 'no color'; } const t=c.textContent.trim(); c.click(); await w(500); return v?'ok':'none:'+t; };
"""
PG = r"""await until(()=>window.NexaPageEditor&&document.body.dataset.ready==='1'&&q('.pg-obj[data-id="P1"]')&&q('.pg-obj[data-id="T1"]'),20000); await w(600);
const PE=window.NexaPageEditor, S=PE.S, ID='zlockpg';
const OB=(id)=>(S.deck.objects||[]).find(o=>o.id===id); const OE=(id)=>q('.pg-obj[data-id="'+id+'"]'); const OIDS=()=>(S.deck.objects||[]).map(o=>o.id);
const GEO=(id)=>{ const o=OB(id); return o?[o.x,o.y,o.w,o.h]:null; };
const saved=async()=>{ await until(()=>!S.dirty,10000); await w(300); return !S.dirty; };
const sideProps=async()=>{ const SD=PE.side(); if(SD&&SD.tab()!=='props'){ SD.showTab('props'); await w(300);} return !!q('#sp-props'); };
const ctxO=async(id)=>{ await closeAll(); const el=OE(id); el.scrollIntoView({block:'center'}); await w(250); const r=el.getBoundingClientRect(); el.dispatchEvent(new MouseEvent('contextmenu',{bubbles:true,cancelable:true,button:2,clientX:r.left+2,clientY:r.top+2})); await until(()=>q('.menu'),2000); return !!q('.menu'); };
const pickO=async(id)=>{ await ctxO(id); await closeAll(); await sideProps(); await w(300); blur(); return S.obj===id; };
const SEC=()=>q('#sp-props [data-po-sec]'); const HEAD=()=>q('#sp-props [data-po-sec] > h3');
"""
SH = r"""await until(()=>window.NexaSheet&&NexaSheet.S&&NexaSheet.S.deck&&document.body.dataset.ready==='1'&&window.NexaSheetSide&&q('#draws .drw[data-did="c1"]'),15000); await w(400);
const N=NexaSheet, X=N.x, S=N.S, ID='zlocksh';
const dr=(id)=>q('#draws .drw[data-did="'+id+'"]');
const DW=(id)=>(X.sheet().drawings||[]).find(d=>d.id===id); const DIDS=()=>(X.sheet().drawings||[]).map(d=>d.id);
const GEO=(id)=>{ const d=DW(id); return d?[d.at,d.dx,d.dy,d.w,d.h]:null; };
const side=async()=>{ document.body.classList.remove('noside'); NexaSheetSide.showTab('props'); await w(250); NexaSheetSide.renderProps(true); await w(250); return !!q('#sp-props'); };
const pickD=async(ids)=>{ await closeAll(); X.drawPick(ids[0]); for(const id of ids.slice(1)) X.drawPick(id,true); await w(200); await side(); blur(); return J([...(S.drawSel||[])].sort())===J(ids.slice().sort()); };
const unsel=async()=>{ S.drawSel=null; X.markDrawings(); await w(200); };
const saved=async()=>{ await until(()=>!S.dirty,10000); await w(300); return !S.dirty; };
const undo=async()=>{ blur(); document.dispatchEvent(new KeyboardEvent('keydown',{key:'z',code:'KeyZ',ctrlKey:true,bubbles:true,cancelable:true})); await w(500); };
const SEC=()=>q('#sp-props [data-dsec]'); const HEAD=()=>q('#sp-props [data-dsec] > h3');
const DFILLS=(id)=>[...new Set([...(dr(id)?dr(id).querySelectorAll('svg rect'):[])].map(x=>x.getAttribute('fill')).filter(f=>f&&f!=='none').map(RGB))];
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


# ---------------------------------------------------------------- 슬라이드
SL_PICK_L = r"""await base(1); const ok=await pickEls(['L']); blur(); return ok&&S.sel==='L';"""
SL_PICK_LK = r"""await base(1); const ok=await pickEls(['L']); blur(); window.__lk0=J({g:XY('L'),ids:IDS(),n:IDS().length}); return (ok&&S.sel==='L'&&E('L').locked===true)||J({ok,sel:S.sel,lk:E('L')&&E('L').locked});"""


def slide_steps():
    a = "slide"
    return [
        step(a, "① 1장 L 고름 → 패널 머리(.elhead) 오른쪽 끝에 자물쇠 단추 하나(button.nx-lockb[data-nx-lockb] · 인라인 SVG) · aria-pressed false · 머리 줄 넘침 없음(scrollWidth ≤ clientWidth) · 서식 줄 잠금 aria-pressed false · 지우기 켜짐",
             r"""const r={sel:SELS(), lk:LKB(HEAD()), fl:fb('lock')?fb('lock').getAttribute('aria-pressed'):null, del:fb('del')?!fb('del').disabled:null, old:!!q('#tab-props input[data-k="locked"]'), dis0:DIS0SET('slide',P())};
return (J(r.sel)===J(['L'])&&LKOK(r.lk,false)&&r.fl==='false'&&r.del===true&&!r.old)||J(r);""",
             pre=SL_PICK_L),
        step(a, "② 자물쇠 누름 → L.locked true · 단추 on · aria-pressed true · 패널 칸 모두 꺼짐(남은 것 = 자물쇠 · 복사 · keep) · .elhead 넘침 없음 · #ov .selbox.locked · 손잡이(.hd) 0 · 회전 손잡이(.hdrot) 없음 · 서식 줄 켜진 것 ⊆ 복제 · 서식 복사 · 잠금 · 메모",
             r"""const b=q('#tab-props .elhead [data-nx-lockb]'); if(!b) return 'no lockb'; b.click(); await w(600);
const r={lk:E('L').locked, btn:LKB(HEAD()), left:LEFT(P()), n:CTLN(P()), lp:P().classList.contains('nx-lockedp'), ftb:FTB(), ftbN:FTBN(), selbox:!!q('#ov .selbox.locked'), hd:qa('#ov .hd').length, rot:!!q('#ov .hdrot'), nxl:D('L')?D('L').classList.contains('nx-locked'):null, del:fb('del')?fb('del').disabled:null, fl:fb('lock')?fb('lock').getAttribute('aria-pressed'):null};
return (r.lk===true&&LKOK(r.btn,true)&&LEFTOK(r.left)&&r.n>r.left.length&&r.lp&&FTBOK(r.ftb)&&r.ftbN>r.ftb.length&&r.del===true&&r.fl==='true'&&r.selbox&&r.hd===0&&!r.rot)||J(r);""",
             pre=SL_PICK_L),
        step(a, "③ 잠긴 L 을 실제로 끌기(+70,+50 · 놓음) · 오른쪽 아래 모서리(손잡이 자리) 끌기(+60,+45) → x · y · w · h 그대로 · 요소 목록 그대로",
             r"""await w(400); const r0=JSON.parse(window.__lk0); const r={g:XY('L'), ids:IDS(), sel:S.sel}; return (J(r.g)===J(r0.g)&&J(r.ids)===J(r0.ids))||J({r0,r});""",
             pre=SL_PICK_LK, cdpjs="return J(MOVE2(D('L')));"),
        step(a, "④ 실제 키 Delete · Ctrl+] · → (CDP · 초점 body) → L 남음 · 순서(L 이 앞) 그대로 · 자리 그대로",
             r"""await w(300); const r0=JSON.parse(window.__lk0); const r={g:XY('L'), ids:IDS(), ae:document.activeElement===document.body}; return (J(r.g)===J(r0.g)&&J(r.ids)===J(r0.ids)&&r.ids[0]==='L')||J({r0,r});""",
             pre=SL_PICK_LK, cdp=KEYS3),
        step(a, "⑤ 잘라내기(cut 이벤트) → L 남음 / L + M 고름 → 맞춤 '왼쪽' → L 자리 그대로(M 이 움직였으면 실행 취소)",
             r"""const r0=JSON.parse(window.__lk0); CE('cut',new DataTransfer(),document.body); await w(500); const r={cut:IDS(), g1:XY('L')};
await pickEls(['L','M']); const m0=XY('M'); const b=AL('l'); r.al=b?(b.disabled?'off':'on'):'-'; if(b&&!b.disabled){ b.click(); await w(450);} r.g2=XY('L'); r.mv=J(XY('M'))!==J(m0); if(r.mv) await undo(); r.m=XY('M');
return (J(r.cut)===J(r0.ids)&&J(r.g1)===J(r0.g)&&J(r.g2)===J(r0.g)&&J(r.m)===J(m0))||J({r0,r});""",
             pre=SL_PICK_LK),
        step(a, "⑥ 잠긴 L 복사(copy 이벤트) → 붙여넣기(paste 이벤트) → 새 요소 하나 · 사본에는 locked 없음 · 원본은 그대로 잠김 · 실행 취소 → 요소 수 원래",
             r"""const r0=JSON.parse(window.__lk0); const dt=new DataTransfer(); CE('copy',dt,document.body); await w(500); r0.types=[...dt.types]; CE('paste',dt,document.body); await w(900);
const ids=IDS(), nw=ids.filter(i=>!r0.ids.includes(i)); const r={nw, lk:nw.map(i=>!!E(i).locked), orig:E('L').locked}; await undo(); r.back=IDS();
return (nw.length===1&&J(r.lk)===J([false])&&r.orig===true&&J(r.back)===J(r0.ids))||J({r0,r});""",
             pre=SL_PICK_LK),
        step(a, "⑦ L 실제 오른쪽 클릭 → 메뉴 '잠금 풀기' 켜짐 · '잠금' · '지우기' 없음 · '복제' 켜짐 · '맞춤 ›' 꺼짐",
             r"""const m=await until(()=>q('.menu'),2000); if(!m) return 'no menu'; const r={unl:MI('잠금 풀기'), lock:MI('잠금'), del:MI('지우기'), dup:MI('복제'), al:MI('맞춤'), L:menuLabs()}; await closeAll();
return (r.unl==='on'&&r.lock==='-'&&r.del==='-'&&r.dup==='on'&&r.al!=='on')||J(r);""",
             pre=SL_PICK_LK, cdpjs="return J(CLK(D('L'),true));"),
        step(a, "⑧ 실제 Alt+Q '잠금' → 기능 찾기에 '잠금 풀기'(켜짐) → Esc",
             r"""await until(()=>pal(),2000); await w(300); const L=palLabs(); const r={L:L.slice(0,10)}; await closeAll(); return (L.includes('잠금 풀기')&&!L.includes('잠금 풀기(dis)'))||J(r);""",
             pre=SL_PICK_LK, cdp=ALT_Q + INS("잠금")),
        step(a, "⑨ 저장 → /api/deck/zlock 1장 L.locked === true",
             r"""await saved(); const d=await SRV(ID); const l=(d.slides[0].elements||[]).find(e=>e.id==='L'); return (!!l&&l.locked===true&&!S.dirty)||J({l,dirty:S.dirty});""",
             pre="await base(1); return true;"),
    ]


def slide_reload_steps():
    a = "slide"
    return [
        step(a, "⑩ 다시 열기 → L.locked true · 고르면 자물쇠 aria-pressed true · 패널 칸 꺼짐 · 서식 줄 지우기 꺼짐",
             r"""const r={lk:E('L').locked, btn:LKB(HEAD()), left:LEFT(P()), del:fb('del')?fb('del').disabled:null};
return (r.lk===true&&LKOK(r.btn,true)&&LEFTOK(r.left)&&r.del===true)||J(r);""",
             pre=SL_PICK_L),
        step(a, "⑪ 실제 오른쪽 클릭 → '잠금 풀기' 누름 → locked 없음 · 자물쇠 aria-pressed false · 패널 칸 켜짐 · 서식 줄 지우기 · 맞춤 켜짐 · 저장 JSON 에 locked 없음",
             r"""const m=await until(()=>q('.menu'),2000); if(!m) return 'no menu'; const ok=MCLICK('잠금 풀기'); await w(600); await closeAll(); await pickEls(['L']);
const r={ok, lk:E('L').locked, btn:LKB(HEAD()), left:LEFT(P()).length, n:CTLN(P()), dis:DIS(P()), dis0:DIS0('slide'), lp:P().classList.contains('nx-lockedp'), del:fb('del')?fb('del').disabled:null, ftb:FTB().length};
await saved(); const d=await SRV(ID); r.srv=((d.slides[0].elements||[]).find(e=>e.id==='L')||{}).locked;
return (ok&&r.lk===undefined&&LKOK(r.btn,false)&&!!r.dis0&&J(r.dis)===r.dis0&&r.left>0&&!r.lp&&r.del===false&&r.ftb>4&&r.srv===undefined)||J(r);""",
             pre=SL_PICK_L, cdpjs="return J(CLK(D('L'),true));"),
        step(a, "⑫ 실제 Alt+Q '잠금' → 이번에는 '잠금'(켜짐) · '잠금 풀기' 없음 → Esc",
             r"""await until(()=>pal(),2000); await w(300); const L=palLabs(); const r={L:L.slice(0,10)}; await closeAll(); return (L.includes('잠금')&&!L.includes('잠금 풀기')&&!L.includes('잠금(dis)'))||J(r);""",
             pre=SL_PICK_L, cdp=ALT_Q + INS("잠금")),
        step(a, "⑬ 2장 굵기 pt - W1(1px) 고름 → 패널 '굵기(pt)' 칸 0.75 · W2(2px) → 1.5 · 선 LN(2px) → 1.5 · 서식 줄 두께 칸 1.5 · 고르기만 해서는 dirty 아님 · 저장 JSON 2장 그대로",
             r"""const d0=await SRV(ID); const r={same0:J(d0.slides[1].elements)===J(__S2__)};
await pickEls(['W1']); r.w1=LW(); r.lab=LWLAB(); await pickEls(['W2']); r.w2=LW(); await pickEls(['LN']); r.ln=LW(); r.fw=(q('#ftb input[data-f="width"]')||{}).value; r.ft=(q('#ftb input[data-f="width"]')||{}).title;
r.dirty=S.dirty; await w(1200); const d1=await SRV(ID); r.same1=J(d1.slides[1].elements)===J(d0.slides[1].elements); r.mem=S.deck.slides[1].elements.map(e=>e.strokeWidth===undefined?e.width:e.strokeWidth);
return (r.w1==='0.75'&&r.w2==='1.5'&&r.ln==='1.5'&&r.fw==='1.5'&&r.ft==='두께(pt)'&&r.lab.includes('굵기(pt)')&&!r.dirty&&r.same1&&J(r.mem)===J([1,2,2]))||J(r);""".replace("__S2__", json.dumps(S2_ELS, ensure_ascii=False)),
             pre="await base(2); return true;"),
        step(a, "⑭ W1 선 색만 '회색'(lc #999999) → W1 strokeWidth 1 그대로 · 저장 JSON 도 1 · W2 · LN 은 저장 JSON 그대로 · 실행 취소 → 원래 색",
             r"""const b=q('#tab-props [data-nsp] button[data-ns="lc"][data-v="#999999"]'); if(!b) return J({noBtn:qa('#tab-props [data-nsp] button[data-ns="lc"]').map(x=>x.dataset.v)});
const d0=await SRV(ID); const f=(d,id)=>d.slides[1].elements.find(e=>e.id===id); b.click(); await w(450); const r={w1:[String(E('W1').stroke).toLowerCase(),E('W1').strokeWidth]};
await saved(); const d1=await SRV(ID); r.srv=[String(f(d1,'W1').stroke).toLowerCase(),f(d1,'W1').strokeWidth]; r.others=J([f(d1,'W2'),f(d1,'LN')])===J([f(d0,'W2'),f(d0,'LN')]); await undo(); r.back=[E('W1').stroke,E('W1').strokeWidth]; await saved();
return (J(r.w1)===J(['#999999',1])&&J(r.srv)===J(['#999999',1])&&r.others&&J(r.back)===J(['#1F4E79',1]))||J(r);""",
             pre=r"""await base(2); return await pickEls(['W1']);"""),
        step(a, "⑮ W2 굵기 칸에 같은 1.5 다시 → 2px 그대로 · '굵게'(2pt) → 2.67px · 칸 2 · 실행 취소 → 2 / LN 0.75pt → width 1 · 실행 취소 → 2 · 저장 JSON [2, 2]",
             r"""const r={a:await setLW('1.5')}; r.w2a=E('W2').strokeWidth; const g=q('#tab-props [data-nsp] button[data-ns="lw"][data-v="2"]'); r.g=!!g; if(g){ g.click(); await w(450);} r.w2b=E('W2').strokeWidth; r.shown=LW(); await undo(); r.w2c=E('W2').strokeWidth;
await pickEls(['LN']); r.b=await setLW('0.75'); r.ln1=E('LN').width; await undo(); r.ln2=E('LN').width; await saved(); const d=await SRV(ID); const f=(id)=>d.slides[1].elements.find(e=>e.id===id); r.srv=[f('W2').strokeWidth,f('LN').width];
return (r.a&&r.w2a===2&&r.g&&r.w2b===2.67&&r.shown==='2'&&r.w2c===2&&r.b&&r.ln1===1&&r.ln2===2&&J(r.srv)===J([2,2]))||J(r);""",
             pre=r"""await base(2); return await pickEls(['W2']);"""),
        step(a, "⑯ 3장 차트 CH 고름 → '계열 색' 칸(.nx-ser 앞 이름표) · 견본 [data-sercolor] 2 · 견본 색 = 그린 막대 색 · 둘이 다름 · '기본 색으로' 없음 · 옛 안내 글(색은 `colors`) 없음",
             r"""const s=q('#tab-props .nx-ser'); const l=s&&s.previousElementSibling; const r={lab:l?l.textContent.trim():null, n:qa('#tab-props [data-sercolor]').length, sw:[SW(0),SW(1)], fills:FILLS('CH'), reset:!!q('#tab-props [data-sercolor-reset]'), old:/요소 JSON, 색 토큰/.test(P().textContent)};
return (r.lab==='계열 색'&&r.n===2&&!!r.sw[0]&&r.sw[0]!==r.sw[1]&&r.sw.every(c=>r.fills.includes(c))&&!r.reset&&!r.old)||J(r);""",
             pre=r"""await base(3); return await pickEls(['CH']);"""),
        step(a, "⑰ 계열 2 견본 → 색 창(.menu.nx-color) '#c00000' → colors ['', '#c00000'] · 막대 · 견본 색 rgb(192, 0, 0) · '기본 색으로' 생김 · 실행 취소 한 번 → colors 없음 · 막대 색 원래",
             r"""const f0=FILLS('CH'); const p=await serPick(1,'#c00000'); if(p!=='ok') return p; const r={col:E('CH').colors, fills:FILLS('CH'), sw1:SW(1), reset:!!q('#tab-props [data-sercolor-reset]')}; await undo(); r.back=E('CH').colors; r.f2=FILLS('CH');
const R='rgb(192, 0, 0)'; return (J(r.col)===J(['','#c00000'])&&r.fills.includes(R)&&r.sw1===R&&r.reset&&r.back===undefined&&!r.f2.includes(R)&&J(r.f2)===J(f0))||J(r);""",
             pre=r"""await base(3); return await pickEls(['CH']);"""),
        step(a, "⑱ 다시 #c00000 → 색 창 '기본 색'(data-nc-none) → colors 없음 / 다시 #c00000 → '기본 색으로'(data-sercolor-reset) → 없음 · 실행 취소 한 번 → ['', '#c00000'] · 한 번 더 → 없음 · 저장 JSON colors 없음",
             r"""const r={a:await serPick(1,'#c00000')}; r.c1=E('CH').colors; r.b=await serPick(1,null); r.c2=E('CH').colors; r.a2=await serPick(1,'#c00000'); const rb=q('#tab-props [data-sercolor-reset]'); r.rb=rb?rb.textContent.trim():null; if(rb){ rb.click(); await w(500);} r.c3=E('CH').colors;
await undo(); r.c4=E('CH').colors; await undo(); r.c5=E('CH').colors; await saved(); const d=await SRV(ID); r.srv=(d.slides[2].elements||[]).find(e=>e.id==='CH').colors;
return (r.a==='ok'&&J(r.c1)===J(['','#c00000'])&&/^none:.*기본 색/.test(r.b)&&r.c2===undefined&&r.a2==='ok'&&r.rb==='기본 색으로'&&r.c3===undefined&&J(r.c4)===J(['','#c00000'])&&r.c5===undefined&&r.srv===undefined)||J(r);""",
             pre=r"""await base(3); return await pickEls(['CH']);"""),
    ]


# ---------------------------------------------------------------- 페이지
PG_PICK_LK = r"""const ok=await pickO('P1'); window.__lk0=J({g:GEO('P1'),ids:OIDS(),blocks:J(S.deck.blocks)}); return (ok&&OB('P1').locked===true)||J({ok,obj:S.obj,lk:OB('P1').locked});"""


def page_steps():
    a = "page"
    return [
        step(a, "① P1 고름 → 패널 머리(h3) 오른쪽 끝 자물쇠 · aria-pressed false · 넘침 없음 → 누름 → P1.locked · aria-pressed true · 칸 꺼짐(남은 것 = 자물쇠 · keep) · .pg-obj.sel.nx-locked · 테두리 점선 · 손잡이(.nx-h · .pg-rot) 감춤",
             r"""const r={b0:LKB(HEAD()), dis0:DIS0SET('page',SEC())}; const b=q('#sp-props [data-po-sec] [data-nx-lockb]'); if(!b) return J(r); b.click(); await w(600);
const el=OE('P1'); r.lk=OB('P1').locked; r.b1=LKB(HEAD()); r.left=LEFT(SEC()); r.n=CTLN(SEC()); r.cls=[el.classList.contains('nx-sel'),el.classList.contains('nx-locked')]; r.ol=getComputedStyle(el).outlineStyle; r.hd=qa('.pg-obj[data-id="P1"] .nx-h, .pg-obj[data-id="P1"] .pg-rot').length; r.hid=HID(qa('.pg-obj[data-id="P1"] .nx-h, .pg-obj[data-id="P1"] .pg-rot'));
return (LKOK(r.b0,false)&&r.lk===true&&LKOK(r.b1,true)&&LEFTOK(r.left)&&r.n>r.left.length&&J(r.cls)===J([true,true])&&r.ol==='dashed'&&r.hid)||J(r);""",
             pre=r"""const ok=await pickO('P1'); return (ok&&!OB('P1').locked)||J({ok,obj:S.obj});"""),
        step(a, "② 잠긴 P1 을 실제로 끌기(+70,+50) · 오른쪽 아래 모서리 끌기(+60,+45) → x · y · w · h 그대로",
             r"""await w(400); const r0=JSON.parse(window.__lk0); const r={g:GEO('P1'), ids:OIDS()}; return (J(r.g)===J(r0.g)&&J(r.ids)===J(r0.ids))||J({r0,r});""",
             pre=PG_PICK_LK, cdpjs="return J(MOVE2(OE('P1')));"),
        step(a, "③ 실제 키 Delete · Ctrl+] · →(초점 body) → P1 남음 · 개체 순서 · 자리 · 본문 블록 그대로 / 잘라내기(cut) → 남음 / 맞춤 단추([data-po-al]) 모두 꺼짐",
             r"""await w(300); const r0=JSON.parse(window.__lk0); const r={g:GEO('P1'), ids:OIDS(), bl:J(S.deck.blocks)===r0.blocks}; blur(); CE('cut',new DataTransfer(),document.body); await w(500); r.cut=OIDS(); await sideProps(); const al=qa('#sp-props [data-po-al]'); r.al=[al.length, al.filter(b=>!b.disabled).length];
return (J(r.g)===J(r0.g)&&J(r.ids)===J(r0.ids)&&r.bl&&J(r.cut)===J(r0.ids)&&r.al[0]>0&&r.al[1]===0)||J({r0,r});""",
             pre=PG_PICK_LK, cdp=KEYS3),
        step(a, "④ 잠긴 P1 복사 → 붙여넣기(합성 ClipboardEvent) → 새 개체 하나 · 사본은 locked 없음 · P1 은 잠김 · 실행 취소 → 개체 원래",
             r"""const r0=JSON.parse(window.__lk0); blur(); const dt=new DataTransfer(); CE('copy',dt,document.body); await w(500); CE('paste',dt,document.body); await w(900);
const ids=OIDS(), nw=ids.filter(i=>!r0.ids.includes(i)); const r={nw, lk:nw.map(i=>!!OB(i).locked), orig:OB('P1').locked}; PE.undo(); await w(500); r.back=OIDS();
return (nw.length===1&&J(r.lk)===J([false])&&r.orig===true&&J(r.back)===J(r0.ids))||J({r0,r});""",
             pre=PG_PICK_LK),
        step(a, "⑤ 잠긴 글 상자 T1 의 본문(.pg-obj-body)을 실제로 누름 → T1 이 골라짐(S.obj) · 본문 contenteditable false · 글 편집 아님(초점이 본문 아님)",
             r"""await w(400); const b=q('.pg-obj[data-id="T1"] .pg-obj-body'); const r={obj:S.obj, ce:b?b.getAttribute('contenteditable'):null, foc:!!b&&b.contains(document.activeElement), lk:OB('T1').locked, sel:OE('T1').classList.contains('nx-sel')};
return (r.obj==='T1'&&r.ce==='false'&&!r.foc&&r.lk===true&&r.sel)||J(r);""",
             pre=r"""await closeAll(); OE('T1').scrollIntoView({block:'center'}); await w(300); blur(); return !!q('.pg-obj[data-id="T1"] .pg-obj-body');""",
             cdpjs="return J(CLK(q('.pg-obj[data-id=\"T1\"] .pg-obj-body')));"),
        step(a, "⑥ P1 오른쪽 클릭 메뉴 → '잠금 풀기' 켜짐 · '잠금' · '지우기' 없음 · '복제' 켜짐 · '맞춤 ›' 꺼짐",
             r"""const ok=await ctxO('P1'); if(!ok) return 'no menu'; const r={unl:MI('잠금 풀기'), lock:MI('잠금'), del:MI('지우기'), dup:MI('복제'), al:MI('맞춤'), L:menuLabs()}; await closeAll();
return (r.unl==='on'&&r.lock==='-'&&r.del==='-'&&r.dup==='on'&&r.al!=='on')||J(r);""",
             pre=PG_PICK_LK),
        step(a, "⑦ 실제 Alt+Q '잠금' → '잠금 풀기'(켜짐) → Esc · 저장 → /api/deck/zlockpg P1 · T1 locked true",
             r"""await until(()=>pal(),2000); await w(300); const L=palLabs(); const r={L:L.slice(0,10)}; await closeAll(); await saved(); const d=await SRV(ID); const f=(id)=>(d.objects||[]).find(o=>o.id===id)||{}; r.srv=[f('P1').locked,f('T1').locked];
return (L.includes('잠금 풀기')&&!L.includes('잠금 풀기(dis)')&&J(r.srv)===J([true,true]))||J(r);""",
             pre=PG_PICK_LK, cdp=ALT_Q + INS("잠금")),
    ]


def page_reload_steps():
    a = "page"
    return [
        step(a, "⑧ 다시 열기 → P1 · T1 locked · P1 고르면 자물쇠 aria-pressed true · 칸 꺼짐 → 메뉴 '잠금 풀기' → locked 없음 · 자물쇠 false · 칸 켜짐 · 저장 JSON P1 locked 없음 · T1 은 그대로",
             r"""const r={lk:[OB('P1').locked,OB('T1').locked], b1:LKB(HEAD()), left:LEFT(SEC())}; const ok=await ctxO('P1'); r.ok=ok&&MCLICK('잠금 풀기'); await w(600); await closeAll(); await pickO('P1');
r.lk2=OB('P1').locked; r.b2=LKB(HEAD()); r.left2=LEFT(SEC()).length; r.n2=CTLN(SEC()); r.dis=DIS(SEC()); r.dis0=DIS0('page'); r.nxl=OE('P1').classList.contains('nx-locked'); await saved(); const d=await SRV(ID); const f=(id)=>(d.objects||[]).find(o=>o.id===id)||{}; r.srv=[f('P1').locked===undefined,f('T1').locked];
return (J(r.lk)===J([true,true])&&LKOK(r.b1,true)&&LEFTOK(r.left)&&r.ok&&r.lk2===undefined&&LKOK(r.b2,false)&&!!r.dis0&&J(r.dis)===r.dis0&&r.left2>0&&!r.nxl&&J(r.srv)===J([true,true]))||J(r);""",
             pre=r"""const ok=await pickO('P1'); return ok||J({obj:S.obj});"""),
    ]


# ---------------------------------------------------------------- 시트
SH_PICK_LK = r"""const ok=await pickD(['d1']); window.__lk0=J({g:GEO('d1'),ids:DIDS()}); return (ok&&DW('d1').locked===true)||J({ok,sel:[...(S.drawSel||[])],lk:DW('d1')&&DW('d1').locked});"""


def sheet_steps():
    a = "sheet"
    return [
        step(a, "① 도형 d1 고름 → 패널 머리(h3) 오른쪽 끝 자물쇠 · aria-pressed false · 넘침 없음 → 누름 → d1.locked · aria-pressed true · 칸 꺼짐 · #drawHandles.nx-locked 감춤 · .drw.on.nx-locked 점선",
             r"""const r={b0:LKB(HEAD()), dis0:DIS0SET('sheet',SEC())}; const b=q('#sp-props [data-dsec] [data-nx-lockb]'); if(!b) return J(r); b.click(); await w(600); await side();
const el=dr('d1'), hb=q('#drawHandles'); r.lk=DW('d1').locked; r.b1=LKB(HEAD()); r.left=LEFT(SEC()); r.n=CTLN(SEC()); r.hb=hb?[hb.classList.contains('nx-locked'),getComputedStyle(hb).display]:null; r.cls=[el.classList.contains('on'),el.classList.contains('nx-locked')]; r.ol=getComputedStyle(el).outlineStyle;
return (LKOK(r.b0,false)&&r.lk===true&&LKOK(r.b1,true)&&LEFTOK(r.left)&&r.n>r.left.length&&!!r.hb&&r.hb[0]&&r.hb[1]==='none'&&J(r.cls)===J([true,true])&&r.ol==='dashed')||J(r);""",
             pre=r"""const ok=await pickD(['d1']); return (ok&&!DW('d1').locked)||J({sel:[...(S.drawSel||[])]});"""),
        step(a, "② 잠긴 d1 을 실제로 끌기(+70,+50) · 오른쪽 아래 모서리 끌기(+60,+45) → at · dx · dy · w · h 그대로",
             r"""await w(400); const r0=JSON.parse(window.__lk0); const r={g:GEO('d1'), ids:DIDS()}; return (J(r.g)===J(r0.g)&&J(r.ids)===J(r0.ids))||J({r0,r});""",
             pre=SH_PICK_LK, cdpjs="return J(MOVE2(dr('d1')));"),
        step(a, "③ 실제 키 Delete · Ctrl+] · →(초점 body) → d1 남음 · 순서 · 자리 그대로 / 잘라내기(cut) → 남음 / d1 + d2 고름 → '왼쪽' 맞춤을 눌러도 d1 그대로",
             r"""await w(300); const r0=JSON.parse(window.__lk0); const r={g:GEO('d1'), ids:DIDS()}; blur(); CE('cut',new DataTransfer(),document.body); await w(500); r.cut=DIDS();
await pickD(['d1','d2']); const b=q('#sp-props .nx-al-b[data-nal="l"]'); r.al=b?(b.disabled?'off':'on'):'-'; const g2=GEO('d2'); if(b&&!b.disabled){ b.click(); await w(450);} r.g2=GEO('d1'); r.mv=J(GEO('d2'))!==J(g2); if(r.mv) await undo(); await unsel();
return (J(r.g)===J(r0.g)&&J(r.ids)===J(r0.ids)&&J(r.cut)===J(r0.ids)&&J(r.g2)===J(r0.g))||J({r0,r});""",
             pre=SH_PICK_LK, cdp=KEYS3),
        step(a, "④ 잠긴 d1 복사 → 붙여넣기(합성 ClipboardEvent) → 새 그림 개체 하나 · 사본은 locked 없음 · d1 은 잠김 · 실행 취소(Ctrl+Z) → 원래",
             r"""const r0=JSON.parse(window.__lk0); blur(); const dt=new DataTransfer(); CE('copy',dt,document.body); await w(500); CE('paste',dt,document.body); await w(900);
const ids=DIDS(), nw=ids.filter(i=>!r0.ids.includes(i)); const r={nw, lk:nw.map(i=>!!DW(i).locked), orig:DW('d1').locked}; await undo(); r.back=DIDS(); await unsel();
return (nw.length===1&&J(r.lk)===J([false])&&r.orig===true&&J(r.back)===J(r0.ids))||J({r0,r});""",
             pre=SH_PICK_LK),
        step(a, "⑤ d1 실제 오른쪽 클릭 → 메뉴 '잠금 풀기' 켜짐 · '잠금' · '지우기' 없음 · '복제' 켜짐 · '맞춤 ›' 꺼짐",
             r"""const m=await until(()=>q('.menu'),2000); if(!m) return 'no menu'; const r={unl:MI('잠금 풀기'), lock:MI('잠금'), del:MI('지우기'), dup:MI('복제'), al:MI('맞춤'), L:menuLabs()}; await closeAll();
return (r.unl==='on'&&r.lock==='-'&&r.del==='-'&&r.dup==='on'&&r.al!=='on')||J(r);""",
             pre=SH_PICK_LK, cdpjs="return J(CLK(dr('d1'),true));"),
        step(a, "⑥ 실제 Alt+Q '잠금' → '잠금 풀기'(켜짐) → Esc",
             r"""await until(()=>pal(),2000); await w(300); const L=palLabs(); const r={L:L.slice(0,10)}; await closeAll(); return (L.includes('잠금 풀기')&&!L.includes('잠금 풀기(dis)'))||J(r);""",
             pre=SH_PICK_LK, cdp=ALT_Q + INS("잠금")),
        step(a, "⑦ 차트 c1 고름 → 머리 자물쇠 · 넘침 없음 · '계열 색' 칸(.nx-ser 안 input[data-d=c-color] 2 · 이름표) → 계열 2 = #ff0000 → colors [팔레트 0, '#ff0000'] · 막대 rgb(255, 0, 0) · 실행 취소 한 번 → colors 없음 · 저장 JSON d1 locked",
             r"""const s=q('#sp-props .nx-ser'); const l=s&&s.previousElementSibling; const r={b:LKB(HEAD()), lab:l?l.textContent.trim():null, n:s?s.querySelectorAll('input[data-d="c-color"]').length:0};
const ci=q('#sp-props .nx-ser input[data-d="c-color"][data-i="1"]'); if(!ci) return J(r); ci.value='#ff0000'; ci.dispatchEvent(new Event('change',{bubbles:true})); await w(500);
r.col=DW('c1').colors; r.fills=DFILLS('c1'); await undo(); r.back=DW('c1').colors; r.f2=DFILLS('c1'); await unsel(); await saved(); const d=await SRV(ID); r.srv=((d.sheets[0].drawings||[]).find(x=>x.id==='d1')||{}).locked;
const R='rgb(255, 0, 0)'; return (LKOK(r.b,false)&&r.lab==='계열 색'&&r.n===2&&J((r.col||[]).map(c=>String(c).toLowerCase()))===J(['#4472c4','#ff0000'])&&r.fills.includes(R)&&r.back===undefined&&!r.f2.includes(R)&&r.srv===true)||J(r);""",
             pre=r"""return await pickD(['c1']);"""),
    ]


def sheet_reload_steps():
    a = "sheet"
    return [
        step(a, "⑧ 다시 열기 → d1 locked · 고르면 자물쇠 aria-pressed true · 칸 꺼짐 → 실제 오른쪽 클릭 '잠금 풀기' → locked 없음 · 자물쇠 false · 칸 켜짐 · 손잡이 보임 · 저장 JSON d1 locked 없음",
             r"""const m=await until(()=>q('.menu'),2000); if(!m) return J({noMenu:true, lk:window.__lk1}); const ok=MCLICK('잠금 풀기'); await w(600); await closeAll(); await pickD(['d1']);
const hb=q('#drawHandles'); const r={pre:JSON.parse(window.__lk1), ok, lk:DW('d1').locked, b:LKB(HEAD()), left:LEFT(SEC()).length, n:CTLN(SEC()), dis:DIS(SEC()), dis0:DIS0('sheet'), hb:hb?[hb.classList.contains('nx-locked'),getComputedStyle(hb).display]:null}; await unsel(); await saved(); const d=await SRV(ID); r.srv=((d.sheets[0].drawings||[]).find(x=>x.id==='d1')||{}).locked;
return (r.pre.lk===true&&r.pre.ok&&r.ok&&r.lk===undefined&&LKOK(r.b,false)&&!!r.dis0&&J(r.dis)===r.dis0&&r.left>0&&!!r.hb&&!r.hb[0]&&r.hb[1]!=='none'&&r.srv===undefined)||J(r);""",
             pre=r"""const ok=await pickD(['d1']); window.__lk1=J({lk:DW('d1').locked, ok:LKOK(LKB(HEAD()),true)&&LEFTOK(LEFT(SEC()))}); return ok;""",
             cdpjs="return J(CLK(dr('d1'),true));"),
        step(a, "  (정리) 도형 고름 풂", r"""await unsel(); await closeAll(); return true;"""),
    ]


# ---------------------------------------------------------------- 준비 · 정리(허브 = 슬라이드 편집기 tbltest)
MKPG = r"""const mkPage=async()=>{ const tp=await (await fetch('/api/deck/zzcmpage',{cache:'no-store'})).json(); delete tp.version; const pg={...(tp.page||{}),header:{blocks:[]},footer:{blocks:[]},number:{show:false,pos:'footer-center'},first:null}; delete pg.even;
 const d={...tp,id:'zlockpg',title:'잠금 통일 시험 페이지',blocks:__PB__,objects:__PO__,page:pg}; delete d.comments; return d; };
const putD=async(id,d)=>(await fetch('/api/deck/'+id+'?force=1',{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)})).status;
""".replace("__PB__", json.dumps(PBLOCKS, ensure_ascii=False)).replace("__PO__", json.dumps(POBJS, ensure_ascii=False))
MAKE = MKPG + r"""const gone=LSCLR(); const r={gone, a:await putD('zlock',__SD__), b:await putD('zlockpg',await mkPage()), c:await putD('zlocksh',__HD__)};
return (r.a===200&&r.b===200&&r.c===200&&!LSLEFT().length)||J(r);""".replace("__SD__", json.dumps(SLIDE, ensure_ascii=False)).replace("__HD__", json.dumps(SHEETD, ensure_ascii=False))
CLEAN = r"""const del=async(id)=>{ const r=await fetch('/api/decks',{method:'POST',headers:{'Content-Type':'application/json'},body:J({action:'delete',id})}); let j=null; try{ j=await r.json(); }catch(e){} return !!(j&&j.ok); };
const r={del:[await del('zlock'), await del('zlockpg'), await del('zlocksh')]}; r.gone=LSCLR(); for(const k of Object.keys(localStorage).filter(k=>k.indexOf('lkTest:')===0)) localStorage.removeItem(k); r.lkt=Object.keys(localStorage).filter(k=>k.indexOf('lkTest:')===0);
const lst=await (await fetch('/api/decks',{cache:'no-store'})).text(); r.left=['zlock','zlockpg','zlocksh'].filter(id=>lst.includes('"'+id+'"')); r.ls=LSLEFT();
return (r.del.every(Boolean)&&!r.left.length&&!r.ls.length&&!r.lkt.length)||J(r);"""


def build():
    pages = [{"url": "/studio/#tbltest/1", "wait": 2500, "steps": [bare("준비 - localStorage nexa-sizelock:* · nexa-alignTo:* · nexa-guides 지우기 · 시험 덱 셋 PUT(zlock 슬라이드 3장 · zlockpg 페이지 · zlocksh 시트)", MAKE)]},
             {"url": "/studio/?lk=1#zlock/1", "wait": 3000, "steps": slide_steps()},
             {"url": "/studio/?lk=2#zlock/1", "wait": 3000, "steps": slide_reload_steps()},
             {"url": "/studio/page.html?deck=zlockpg&lk=1", "wait": 3000, "steps": page_steps()},
             {"url": "/studio/page.html?deck=zlockpg&lk=2", "wait": 3000, "steps": page_reload_steps()},
             {"url": "/studio/sheet.html?deck=zlocksh&lk=1", "wait": 3000, "steps": sheet_steps()},
             {"url": "/studio/sheet.html?deck=zlocksh&lk=2", "wait": 3000, "steps": sheet_reload_steps()},
             {"url": "/studio/?h=2#tbltest/1", "wait": 2500, "steps": [bare("정리 - 덱 셋 지우기(휴지통) · localStorage 세 갈래 지우기 · /api/decks 목록에 없음", CLEAN)]}]
    return {"base": "http://127.0.0.1:5667", "timeout": 1200, "pages": pages}


if __name__ == "__main__":
    out = Path(sys.argv[sys.argv.index("--out") + 1]) if "--out" in sys.argv else SC / "lockunify_test.json"
    doc = build()
    out.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print("ok", out.name, sum(len(p["steps"]) for p in doc["pages"]), "단계")
