# 속성 통일 2단계 묶음 2(0.26.59 - 시트 그림 회전 · 세 편집기 좌우 · 상하 뒤집기) 화면 시나리오 → studio/tests/scenarios/rotflip_test.json
#   덱 = zrf(슬라이드 1장) · zrfpg(페이지 - zzcmpage 를 본뜸 · 옆으로 흐름 그림 G1) · zrfsh(시트 - 그림 g1 · 글 상자 d1 · 도형 d2 · 잠긴 d3 · 선 ln1) - 이 시나리오 전용. 끝에 지운다(휴지통).
#   시작 · 끝에 localStorage nexa-sizelock:* · nexa-alignTo:* · nexa-guides 를 지운다(다른 시나리오 기억을 물려받지 않게).
# 덮는 것(단계 이름 머리 = [편집기]):
#   시트 그림 회전 - 패널 회전 칸(input[data-ns=rot]) · 회전 손잡이(#drawHandles .drw-rot)를 실제로 끌기(Shift = 15° 단위 → 90°) · 돌린 그림 모서리 끌기(rot 그대로)
#                    · 복사 + 붙여넣기(rot 그대로) · 저장 → 다시 열기(rot 그대로 · data-rot)
#   뒤집기(세 편집기) - 공용 rotRow 단추(슬라이드 button.nx-ord-b.nx-flip-b[data-flip=H|V] · 페이지 · 시트 .nx-flip-b[data-ns=flipH|flipV][data-v=toggle])
#                    · aria-pressed / .on · 글 상자 · 도형의 글은 좌우로 거울 되지 않음(바깥 상자 × 글 요소의 계산 변환 a > 0 · 상자는 det < 0)
#                    · 여럿 고름 = 저마다 제자리(x · y · w · h 그대로) · 잠긴 개체 = 단추 꺼짐 · 기능 찾기 꺼짐 · 실행 취소 한 번 = 한 단계
#                    · 두 번 누르면 키가 없어짐(NexaShape.apply / studio.js 모두 delete - false 를 남기지 않는다)
#   페이지 - 옆으로 흐름(square) 그림을 뒤집어도 문단의 글 줄 자리 · 높이 그대로(쪽 기준 상대 좌표)
#   슬라이드 섞어 고름(⑤-1~5 · 잠긴 도형 · 선 · 도형 · 그림) - ⇋ · 회전 칸 · 서식 줄 ↻ · 폭 칸 · 글자색 → 잠긴 것은 그대로 · 선은 뒤집기 · 회전 없음 · 실행 취소 한 번 = 한 단계
#   선 - 뒤집기 단추 없음(.nx-flip-b 0 · .nx-rotrow 없음) · 저장 JSON 에 flipH · flipV 없음
#   메뉴 - 오른쪽 클릭 메뉴 '좌우 뒤집기' · '상하 뒤집기'(회전 묶음 · svg.nx-fl-i) · Alt+Q '뒤집기' → 두 항목(id flipH · flipV)
#   저장 JSON(/api/deck/<id>) - flipH · flipV · rot 가 기대 그대로(없어야 할 키는 아예 없음)
# XLSX · DOCX 내보내기는 다루지 않는다(파이썬 시험이 본다). 판정 = 상태 · DOM · 계산 변환 · 저장 JSON(실패하면 J(판정 값)) - 화면 갈무리 없음
# 실제 마우스 · 키 = CDP(Input.dispatchMouseEvent / dispatchKeyEvent) · 복사 · 붙여넣기 = 합성 ClipboardEvent(DataTransfer)
# 실행: 나중에(5667 · testlock 이 빌 때) clipx_run.py rotflip_test   ·   생성: python mk_rotflip.py [--out <json>]
import json
import sys
from pathlib import Path

SC = Path(__file__).resolve().parents[4] / "studio" / "tests" / "scenarios"
IMG = "assets/images/t.png"

# ---------------------------------------------------------------- 시험 덱
SLIDE = {"id": "zrf", "title": "뒤집기 시험 슬라이드", "slides": [
    {"id": "s1", "elements": [
        {"id": "TX", "type": "text", "x": 100, "y": 80, "w": 320, "h": 90, "text": "좌우 글 상자", "size": 28},
        {"id": "R1", "type": "rect", "x": 520, "y": 80, "w": 200, "h": 120, "fill": "#88CCEE", "text": "도형 글", "size": 20},
        {"id": "IM", "type": "image", "x": 820, "y": 80, "w": 240, "h": 150, "src": IMG},
        {"id": "LK", "type": "rect", "x": 100, "y": 320, "w": 200, "h": 120, "fill": "#F59E0B", "locked": True},
        {"id": "LN", "type": "line", "x1": 520, "y1": 400, "x2": 900, "y2": 480, "color": "#333333", "width": 2}]}]}

LONG = "옆으로 흐름 그림을 뒤집어도 글 줄은 그대로여야 한다. " * 6
PBLOCKS = [{"id": "p01", "type": "p", "runs": [{"t": "첫 문단 - " + LONG}]},
           {"id": "p02", "type": "p", "runs": [{"t": "둘째 문단(그림이 매인 문단) - " + LONG + LONG}]},
           {"id": "p03", "type": "p", "runs": [{"t": "셋째 문단 - " + LONG}]},
           {"id": "p04", "type": "p", "runs": [{"t": "넷째 문단"}]}]
POBJS = [{"id": "G1", "type": "image", "src": IMG, "anchor": "p02", "rel": "para", "wrap": "square", "x": 0, "y": 2, "w": 40, "h": 25},
         {"id": "T1", "type": "shape", "shape": "rect", "anchor": "p01", "rel": "page", "x": 120, "y": 150, "w": 50, "h": 18, "fill": "#FFFFFF",
          "blocks": [{"id": "tb1", "type": "p", "runs": [{"t": "좌우 글 상자"}]}]},
         {"id": "P1", "type": "shape", "shape": "rect", "anchor": "p01", "rel": "page", "x": 20, "y": 180, "w": 30, "h": 20, "line": None, "fill": "#88CCEE"},
         {"id": "P2", "type": "shape", "shape": "rect", "anchor": "p01", "rel": "page", "x": 70, "y": 180, "w": 30, "h": 20, "line": None, "fill": "#F59E0B"},
         {"id": "LK", "type": "shape", "shape": "rect", "anchor": "p01", "rel": "page", "x": 120, "y": 180, "w": 30, "h": 20, "fill": "#CCCCCC", "locked": True},
         {"id": "LN", "type": "shape", "shape": "line", "anchor": "p01", "rel": "page", "x": 20, "y": 215, "w": 60, "h": 0, "line": {"c": "#333333", "w": 1}}]
SHEETD = {"id": "zrfsh", "title": "뒤집기 시험 시트", "kind": "sheet", "slides": [], "sheets": [
    {"id": "t1", "name": "S1", "cells": {"A1": "회전 · 뒤집기"}, "drawings": [
        {"type": "image", "id": "g1", "src": IMG, "at": "B5", "dx": 0, "dy": 0, "w": 160, "h": 100},
        {"type": "shape", "id": "d1", "shape": "rect", "at": "H4", "dx": 0, "dy": 0, "w": 140, "h": 60, "fill": "#FFFFFF", "text": "좌우 글"},
        {"type": "shape", "id": "d2", "shape": "rect", "at": "H10", "dx": 0, "dy": 0, "w": 100, "h": 50, "fill": "#88CCEE"},
        {"type": "shape", "id": "d3", "shape": "rect", "at": "B16", "dx": 0, "dy": 0, "w": 100, "h": 50, "fill": "#F59E0B", "locked": True},
        {"type": "shape", "id": "ln1", "shape": "line", "at": "H16", "dx": 0, "dy": 10, "w": 120, "h": 0, "line": {"c": "#333333", "w": 2}}]}]}

# ---------------------------------------------------------------- CDP 키(mk_lockunify.py 와 같은 꼴)
MODS = {"alt": 1, "ctrl": 2, "shift": 8}


def KEY(key, code, vk, mods=0, text=None, wait=120):
    p = {"key": key, "code": code, "windowsVirtualKeyCode": vk, "nativeVirtualKeyCode": vk, "modifiers": mods}
    return [{"method": "Input.dispatchKeyEvent", "params": {"type": "keyDown" if text else "rawKeyDown", **p, **({"text": text} if text else {})}, "wait": 20},
            {"method": "Input.dispatchKeyEvent", "params": {"type": "keyUp", **p}, "wait": wait}]


INS = lambda t, wait=500: [{"method": "Input.insertText", "params": {"text": t}, "wait": wait}]  # noqa: E731
ALT_Q = KEY("q", "KeyQ", 81, MODS["alt"], wait=500)

# ---------------------------------------------------------------- 공용 도우미(모든 단계 앞)
H = r"""const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s); const qa=(s)=>[...document.querySelectorAll(s)]; const J=(o)=>JSON.stringify(o);
const KD=(key,o,t)=>{const ev=new KeyboardEvent('keydown',{key,bubbles:true,cancelable:true,composed:true,...(o||{})});(t||document.activeElement||document.body).dispatchEvent(ev);return ev;};
const CE=(type,dt,t)=>{const ev=new ClipboardEvent(type,{clipboardData:dt||new DataTransfer(),bubbles:true,cancelable:true});(t||document.activeElement||document.body).dispatchEvent(ev);return ev;};
const MS=(type,x,y,btn,bs,cc,mods)=>({method:'Input.dispatchMouseEvent',params:{type,x,y,button:btn,buttons:bs,clickCount:cc||0,modifiers:mods||0},wait:type==='mouseReleased'?450:(type==='mousePressed'?60:35)});
const CLK=(el,right,mods)=>{ if(!el) return []; if(el.scrollIntoView) el.scrollIntoView({block:'nearest'}); const R=el.getBoundingClientRect(); if(!R.width||!R.height) return []; const x=Math.round(R.left+R.width/2), y=Math.round(R.top+R.height/2), b=right?'right':'left', bs=right?2:1; return [MS('mouseMoved',x,y,'none',0,0,mods||0),MS('mousePressed',x,y,b,bs,1,mods||0),MS('mouseReleased',x,y,b,0,1,mods||0)]; };
const DRAG=(x0,y0,x1,y1,mods,n)=>{ const L=[MS('mouseMoved',x0,y0,'none',0),MS('mousePressed',x0,y0,'left',1,1)]; const k=n||8; for(let i=1;i<=k;i++) L.push(MS('mouseMoved',Math.round(x0+(x1-x0)*i/k),Math.round(y0+(y1-y0)*i/k),'left',1,0,mods||0)); window.__agEnd={x:x1,y:y1,mods:mods||0}; return L; };
const UP=()=>{ const e=window.__agEnd||{x:0,y:0,mods:0}; return [MS('mouseMoved',e.x,e.y,'left',1,0,e.mods),MS('mouseReleased',e.x,e.y,'left',0,1,e.mods)]; };
const FULL=(x0,y0,x1,y1,mods)=>DRAG(Math.round(x0),Math.round(y0),Math.round(x1),Math.round(y1),mods||0,10).concat(UP());
const CTR=(el)=>{ const R=el.getBoundingClientRect(); return [R.left+R.width/2, R.top+R.height/2]; };
const lab=(b)=>{const s=[...b.querySelectorAll('span')].filter(x=>!x.classList.contains('k')).map(x=>x.textContent.trim()).filter(Boolean); return s.length?s[s.length-1]:b.textContent.replace('›','').replace(/^✓ /,'').trim();};
const menuLabs=()=>qa('.menu button').map(lab);
const MB=(l)=>qa('.menu button').find(x=>lab(x)===l);
const MI=(l)=>{ const b=MB(l); return b?(b.disabled?'off':'on'):'-'; };
const MCLICK=(l)=>{ const b=qa('.menu button').find(x=>lab(x)===l&&!x.disabled); if(b) b.click(); return !!b; };
const pal=()=>q('#cmdpal'); const palLabs=()=>qa('#cmdpal .it').map(it=>((it.querySelector('.l')||{}).textContent||'').trim()+(it.classList.contains('dis')?'(dis)':''));
const closeAll=async()=>{ if(window.NexaCmd&&NexaCmd.isOpen()) NexaCmd.close(); if(window.NexaPrefs&&NexaPrefs.isOpen&&NexaPrefs.isOpen()) NexaPrefs.close(); if(window.NexaColor&&NexaColor.busy&&NexaColor.busy()) NexaColor.close();
  for(let i=0;i<3&&q('.menu');i++){ KD('Escape',{},document); await w(150); if(q('.menu')){ document.body.dispatchEvent(new MouseEvent('mousedown',{bubbles:true})); await w(120);} } await w(60); return !pal()&&!q('.menu'); };
const LSCLR=()=>{ const ks=Object.keys(localStorage).filter(k=>k.indexOf('nexa-sizelock:')===0||k.indexOf('nexa-alignTo:')===0||k.indexOf('nexa-guides')===0); for(const k of ks) localStorage.removeItem(k); return ks; };
const LSLEFT=()=>Object.keys(localStorage).filter(k=>k.indexOf('nexa-sizelock:')===0||k.indexOf('nexa-alignTo:')===0||k.indexOf('nexa-guides')===0);
const SRV=async(id)=>await (await fetch('/api/deck/'+id,{cache:'no-store'})).json();
const blur=()=>{ const a=document.activeElement; if(a&&a!==document.body&&a.blur) a.blur(); return document.activeElement===document.body; };
const MX=(el)=>{ const t=el?getComputedStyle(el).transform:'none'; return (!t||t==='none')?new DOMMatrix():new DOMMatrix(t); };
const XF=(...els)=>{ const m=els.reduce((a,e)=>a.multiply(MX(e)),new DOMMatrix()); const r2=(v)=>Math.round(v*100)/100; return {a:r2(m.a), d:r2(m.d), det:r2(m.a*m.d-m.b*m.c)}; };
const FLB=(host,k)=>host?host.querySelector('.nx-flip-b[data-flip="'+k+'"], .nx-flip-b[data-ns="flip'+k+'"][data-v="toggle"]'):null;
const FST=(host)=>['H','V'].map(k=>{ const b=FLB(host,k); return b?[b.getAttribute('aria-pressed'),b.classList.contains('on'),b.disabled]:null; });
const FLN=(host)=>host?host.querySelectorAll('.nx-flip-b').length:-1;
const OFF2=J([['false',false,false],['false',false,false]]);
const HASF=(o)=>o?[('flipH' in o)?o.flipH:'-',('flipV' in o)?o.flipV:'-']:null;
const CMDF=()=>{ const L=(window.NexaCmd&&NexaCmd.list)?NexaCmd.list():[]; return ['flipH','flipV'].map(id=>{ const c=L.find(x=>x.id===id); return c?(c.disabled?'off':'on'):'-'; }); };
const CMDRUN=(id)=>{ const c=((window.NexaCmd&&NexaCmd.list)?NexaCmd.list():[]).find(x=>x.id===id); if(!c||c.disabled) return false; c.run(); return true; };
const FLIPMENU=()=>{ const h=MB('좌우 뒤집기'), v=MB('상하 뒤집기'); return {h:MI('좌우 뒤집기'), v:MI('상하 뒤집기'), svg:!!(h&&h.querySelector('svg.nx-fl-i'))&&!!(v&&v.querySelector('svg.nx-fl-i'))}; };
"""

# ---------------------------------------------------------------- 편집기별 도우미
SL = r"""await until(()=>window.NexaStudioLink&&NexaStudioLink.S&&NexaStudioLink.S.id==='zrf'&&NexaStudioLink.S.deck&&document.body.dataset.ready==='1'&&window.NexaCmd&&NexaCmd.ready(),15000);
const S=window.NexaStudioLink.S; const ID='zrf';
const goS=async(n)=>{ if(S.cur!==n-1){ location.hash='#zrf/'+n; await until(()=>S.cur===n-1,6000); await w(500);} return S.cur===n-1; };
const E=(id)=>(S.deck.slides[S.cur].elements||[]).find(e=>e.id===id); const D=(id)=>q('#host .rs-el[data-id="'+id+'"]');
const XY=(id)=>{ const e=E(id); return e?[e.x,e.y,e.w,e.h]:null; };
const esc=async()=>{ if(document.activeElement&&/^(INPUT|TEXTAREA|SELECT)$/.test(document.activeElement.tagName)) document.activeElement.blur(); if(S.mode!=='edit'){ KD('e',{},document); await w(150);} KD('Escape',{},document); await w(120); KD('Escape',{},document); await w(120); };
const base=async(n)=>{ await closeAll(); await goS(n); await esc(); blur(); await w(80); };
const saved=async()=>{ await until(()=>!S.dirty,10000); await w(300); return !S.dirty; };
const undo=async()=>{ q('#undoBtn').click(); await w(450); };
const pickEls=async(ids)=>{ const c=(id,ctrl)=>{ const d=q('#tab-props .ellist [data-sel="'+id+'"]'); if(d) d.dispatchEvent(new MouseEvent('click',{bubbles:true,cancelable:true,ctrlKey:!!ctrl})); return !!d; }; let ok=c(ids[0]); await w(250); for(const id of ids.slice(1)){ ok=c(id,true)&&ok; await w(250);} await w(250); return ok; };
const SELS=()=>{ const s=S.sel?[S.sel]:[]; const m=(S.multi||[]).filter(x=>x!==S.sel); return [...s,...m].sort(); };
const P=()=>q('#tab-props');
const fl=async(k)=>{ const b=FLB(P(),k); if(!b||b.disabled) return false; b.click(); await w(450); blur(); return true; };
"""
PG = r"""await until(()=>window.NexaPageEditor&&document.body.dataset.ready==='1'&&q('.pg-obj[data-id="G1"]')&&q('.pg-obj[data-id="T1"]'),20000); await w(600);
const PE=window.NexaPageEditor, S=PE.S, ID='zrfpg', PF=window.NexaPagePerf;
const settle=async()=>{ if(!PF){ await w(800); return; } let n=-1,k=0; for(let i=0;i<60&&k<4;i++){ await w(150); if(PF.runs===n) k++; else { k=0; n=PF.runs; } } };
const OB=(id)=>(S.deck.objects||[]).find(o=>o.id===id); const OE=(id)=>q('.pg-obj[data-id="'+id+'"]');
const GEO=(id)=>{ const o=OB(id); return o?[o.x,o.y,o.w,o.h]:null; };
const saved=async()=>{ await until(()=>!S.dirty,10000); await w(300); return !S.dirty; };
const undo=async()=>{ PE.undo(); await w(500); };
const sideProps=async()=>{ const SD=PE.side(); if(SD&&SD.tab()!=='props'){ SD.showTab('props'); await w(300);} return !!q('#sp-props'); };
const ctxO=async(id)=>{ await closeAll(); const el=OE(id); el.scrollIntoView({block:'center'}); await w(250); const r=el.getBoundingClientRect(); el.dispatchEvent(new MouseEvent('contextmenu',{bubbles:true,cancelable:true,button:2,clientX:r.left+2,clientY:r.top+2})); await until(()=>q('.menu'),2000); return !!q('.menu'); };
const pickO=async(id)=>{ await ctxO(id); await closeAll(); await sideProps(); await w(300); blur(); return S.obj===id; };
const SEC=()=>q('#sp-props [data-po-sec]');
const fl=async(k)=>{ const b=FLB(SEC(),k); if(!b||b.disabled) return false; b.click(); await w(500); blur(); return true; };
const LNS=(id)=>{ const el=q('#ed > [data-id="'+id+'"]'), sh=q('.pg-sheet'); if(!el||!sh) return null; const B=sh.getBoundingClientRect(), rg=document.createRange(), out=[]; const tw=document.createTreeWalker(el,NodeFilter.SHOW_TEXT); let t;
  while((t=tw.nextNode())){ if(t.parentElement.closest('.pg-obj')) continue; rg.selectNodeContents(t); for(const r of rg.getClientRects()){ if(r.width<0.5) continue; out.push([Math.round(r.top-B.top),Math.round(r.left-B.left),Math.round(r.right-B.left)]); } }
  const R=el.getBoundingClientRect(); return {h:Math.round(R.height), top:Math.round(R.top-B.top), ls:out}; };
const FLOW=()=>['p01','p02','p03','p04'].map(LNS);
const ORECT=(id)=>{ const e=OE(id), sh=q('.pg-sheet'); if(!e||!sh) return null; const R=e.getBoundingClientRect(), B=sh.getBoundingClientRect(); return [Math.round(R.left-B.left),Math.round(R.top-B.top),Math.round(R.width),Math.round(R.height)]; };
"""
SH = r"""await until(()=>window.NexaSheet&&NexaSheet.S&&NexaSheet.S.deck&&document.body.dataset.ready==='1'&&window.NexaSheetSide&&q('#draws .drw[data-did="g1"]')&&q('#draws .drw[data-did="d1"]'),15000); await w(400);
const N=NexaSheet, X=N.x, S=N.S, ID='zrfsh';
const dr=(id)=>q('#draws .drw[data-did="'+id+'"]');
const DW=(id)=>(X.sheet().drawings||[]).find(d=>d.id===id); const DIDS=()=>(X.sheet().drawings||[]).map(d=>d.id);
const GEO=(id)=>{ const d=DW(id); return d?[d.at,d.dx,d.dy,d.w,d.h]:null; };
const side=async()=>{ document.body.classList.remove('noside'); NexaSheetSide.showTab('props'); await w(250); NexaSheetSide.renderProps(true); await w(250); return !!q('#sp-props'); };
const pickD=async(ids)=>{ await closeAll(); X.drawPick(ids[0]); for(const id of ids.slice(1)) X.drawPick(id,true); await w(200); await side(); blur(); return J([...(S.drawSel||[])].sort())===J(ids.slice().sort()); };
const unsel=async()=>{ S.drawSel=null; X.markDrawings(); await w(200); };
const saved=async()=>{ await until(()=>!S.dirty,10000); await w(300); return !S.dirty; };
const undo=async()=>{ blur(); document.dispatchEvent(new KeyboardEvent('keydown',{key:'z',code:'KeyZ',ctrlKey:true,bubbles:true,cancelable:true})); await w(500); };
const SEC=()=>q('#sp-props [data-dsec]');
const ROTI=()=>q('#sp-props input[data-ns="rot"]');
const RH=()=>q('#drawHandles .drw-rot');
const fl=async(k)=>{ const b=FLB(SEC(),k); if(!b||b.disabled) return false; b.click(); await w(500); blur(); await side(); return true; };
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


# 켬 → 상하 → 좌우 다시(키 삭제) → 실행 취소 세 번 = 한 단계씩 되돌아감(세 편집기 같은 판정)
SEQ = r"""const r={g0:G()}; r.a=await fl('H'); r.s1=HASF(O()); r.st1=FST(HOST()); r.b=await fl('V'); r.s2=HASF(O()); r.st2=FST(HOST()); r.c=await fl('H'); r.s3=HASF(O()); r.st3=FST(HOST());
await undo(); r.u1=HASF(O()); await undo(); r.u2=HASF(O()); await undo(); r.u3=HASF(O()); r.g1=G();
const T='true', F='false';
return (r.a&&r.b&&r.c&&J(r.s1)===J([true,'-'])&&J(r.s2)===J([true,true])&&J(r.s3)===J(['-',true])&&r.st2[0][0]===T&&r.st2[1][0]===T&&r.st3[0][0]===F&&r.st3[0][1]===false&&r.st3[1][0]===T
  &&J(r.u1)===J([true,true])&&J(r.u2)===J([true,'-'])&&J(r.u3)===J(['-','-'])&&J(r.g1)===J(r.g0))||J(r);"""


# ---------------------------------------------------------------- 슬라이드 - 섞어 고름(잠긴 LK · 선 LN · 도형 R1(주 선택) · 그림 IM) - 0.26.59 보완(TURNABLE · editEls)
#   기대는 studio.js 그대로: 뒤집기 · 서식 줄 ↻ = mutate(TURNABLE) → R1 · IM / 패널 회전 칸(data-k=rot) = 안 잠긴 것 중 주 선택과 같은 종류 + TURNABLE → R1 만(IM 은 image)
#   패널 폭(data-k=w · geo) = 안 잠긴 것 중 선이 아닌 것 → R1 · IM / 서식 줄 글자색 = mutate(hasColor) → R1 · LN(선 색) - IM 은 색 없음 / LK 는 어느 것에도 그대로
MIXPRE = r"""await base(1); const ok=await pickEls(['R1','LK','LN','IM']); blur(); return (ok&&S.sel==='R1'&&J(SELS())===J(['IM','LK','LN','R1'])&&E('LK').locked===true)||J({ok,sel:S.sel,s:SELS()});"""
MIXH = r"""const IDS=['R1','IM','LK','LN']; const SNAP=()=>IDS.map(id=>J(E(id))); const s0=SNAP(); const PK=(id,k)=>{ const e=E(id)||{}; return (k in e)?e[k]:'-'; };
const same=(id)=>J(E(id))===s0[IDS.indexOf(id)]; const r={};
"""
MIXEND = r"""await undo(); r.back=J(SNAP())===J(s0);
"""


def mixed_steps(a):
    return [
        step(a, "⑤-1 섞어 고름(R1 주 · LK 잠김 · LN 선 · IM 그림) → 패널 ⇋ → R1 · IM 만 flipH · LK 통째로 그대로 · LN 통째로 그대로(flipH · flipV 없음) · 실행 취소 한 번 → 넷 다 처음",
             MIXH + r"""r.dis=FST(P()); r.ok=await fl('H'); r.f=IDS.map(id=>HASF(E(id))); r.lk=same('LK'); r.ln=same('LN');
""" + MIXEND + r"""return (r.ok&&J(r.f)===J([[true,'-'],[true,'-'],['-','-'],['-','-']])&&r.lk&&r.ln&&r.back)||J(r);""",
             pre=MIXPRE),
        step(a, "⑤-2 섞어 고름 → 패널 회전 칸(input[data-k=rot]) 30 → R1 · IM rot 30(돌릴 수 있는 것 전부 - 개발 답 0.26.59) · LK · LN 통째로 그대로 · 실행 취소 한 번 → 처음",
             MIXH + r"""const i=q('#tab-props .nx-rotrow input[data-k="rot"]'); if(!i) return 'no rot input'; r.dis=i.disabled; i.value='30'; i.dispatchEvent(new Event('change',{bubbles:true})); await w(450); blur();
r.rot=IDS.map(id=>PK(id,'rot')); r.lk=same('LK'); r.ln=same('LN');
""" + MIXEND + r"""return (!r.dis&&J(r.rot)===J([30,30,'-','-'])&&r.lk&&r.ln&&r.back)||J(r);""",
             pre=MIXPRE),
        step(a, "⑤-3 섞어 고름 → 서식 줄 ↻ ▾(#ftb [data-f=rot]) → '오른쪽으로 15°' → R1 · IM rot 15 · LK · LN 통째로 그대로 · 실행 취소 한 번 → 처음",
             MIXH + r"""const b=q('#ftb [data-f="rot"]'); if(!b) return 'no rot btn'; b.click(); await until(()=>q('.menu'),2000); r.m=!!q('.menu'); r.ok=MCLICK('오른쪽으로 15°'); await w(500); await closeAll();
r.rot=IDS.map(id=>PK(id,'rot')); r.f=IDS.map(id=>HASF(E(id))); r.lk=same('LK'); r.ln=same('LN');
""" + MIXEND + r"""return (r.m&&r.ok&&J(r.rot)===J([15,15,'-','-'])&&J(r.f)===J([['-','-'],['-','-'],['-','-'],['-','-']])&&r.lk&&r.ln&&r.back)||J(r);""",
             pre=MIXPRE),
        step(a, "⑤-4 섞어 고름 → 패널 폭 칸(input[data-k=w]) 260 → R1 · IM w 260(선 · 잠긴 것은 건너뜀 · 높이는 🔗 에 따라 - 보지 않음) · LK · LN 통째로 그대로 · 실행 취소 한 번 → 처음",
             MIXH + r"""const i=q('#tab-props .nx-sz input[data-k="w"]')||q('#tab-props input[data-k="w"]'); if(!i) return 'no w input'; r.lock=!!q('#tab-props .nx-sz .nx-lock input:checked'); i.value='260'; i.dispatchEvent(new Event('change',{bubbles:true})); await w(450); blur();
r.w=IDS.map(id=>PK(id,'w')); r.lk=same('LK'); r.ln=same('LN'); r.f=IDS.map(id=>HASF(E(id)));
""" + MIXEND + r"""return (J(r.w.slice(0,3))===J([260,260,200])&&r.lk&&r.ln&&J(r.f)===J([['-','-'],['-','-'],['-','-'],['-','-']])&&r.back)||J(r);""",
             pre=MIXPRE),
        step(a, "⑤-5 섞어 고름 → 서식 줄 글자색 분리 단추 왼쪽(#ftb .nx-cb-main[data-f=color] · 마지막 색 #22a06b 를 미리 기억) → R1.color · LN.color(선 색 - hasColor) #22a06b · IM 통째로 그대로 · LK 통째로 그대로 · LN 에 flipH · flipV · rot 없음 · 실행 취소 한 번 → 처음 · 마지막 색 기억 되돌림",
             MIXH + r"""const LSK='nexa-last-colors', old=localStorage.getItem(LSK); const rest=()=>{ if(old===null) localStorage.removeItem(LSK); else localStorage.setItem(LSK,old); };
NexaColor.setLast('text','#22a06b'); const b=q('#ftb .nx-cb-main[data-f="color"]'); if(!b){ rest(); return 'no color main'; } b.click(); await w(500); await closeAll();
r.c=IDS.map(id=>{ const v=PK(id,'color'); return typeof v==='string'?v.toLowerCase():v; }); r.im=same('IM'); r.lk=same('LK'); r.lnk=[HASF(E('LN')),PK('LN','rot')];
""" + MIXEND + r"""rest(); return (J(r.c)===J(['#22a06b','-','-','#22a06b'])&&r.im&&r.lk&&J(r.lnk)===J([['-','-'],'-'])&&r.back)||J(r);""",
             pre=MIXPRE),
    ]


def slide_steps():
    a = "slide"
    seq = r"""const O=()=>E('TX'), G=()=>XY('TX'), HOST=()=>P();
""" + SEQ
    return [
        step(a, "① 글 상자 TX 고름 → 회전 줄(.nx-rotrow · input[data-k=rot]) + 단추 button.nx-ord-b.nx-flip-b[data-flip=H|V] 둘(svg.nx-fl-i · 옛 button.chip[data-flip] 없음 · aria-pressed false) → ⇋ 누름 → flipH true · aria-pressed true · .on · data-fliph · 상자 det < 0 · 글(.rs-box) 은 거울 아님(a > 0) · 실행 취소 → 없음",
             r"""const b=FLB(P(),'H'); const r={n:FLN(P()), cls:!!b&&b.matches('button.nx-ord-b.nx-flip-b[data-flip="H"]'), svg:!!b&&!!b.querySelector('svg.nx-fl-i'), old:!!q('#tab-props button.chip[data-flip]'), rot:!!q('#tab-props .nx-rotrow input[data-k="rot"]'), st0:FST(P()), g0:XY('TX')};
r.ok=await fl('H'); r.f=HASF(E('TX')); r.st1=FST(P()); const el=D('TX'); r.fh=el?el.dataset.fliph:null; r.box=XF(el); r.txt=XF(el,el&&el.querySelector('.rs-box')); r.g1=XY('TX');
await undo(); r.back=HASF(E('TX')); r.fh2=D('TX')?D('TX').dataset.fliph:null; r.box2=XF(D('TX'));
return (r.n===2&&r.cls&&r.svg&&!r.old&&r.rot&&J(r.st0)===OFF2&&r.ok&&J(r.f)===J([true,'-'])&&J(r.st1[0])===J(['true',true,false])&&r.st1[1][0]==='false'&&r.fh==='1'&&r.box.det<0&&r.txt.a>0&&r.txt.det>0&&J(r.g1)===J(r.g0)
  &&J(r.back)===J(['-','-'])&&r.fh2===undefined&&r.box2.det>0)||J(r);""",
             pre=r"""await base(1); const ok=await pickEls(['TX']); blur(); return (ok&&S.sel==='TX')||J({ok,sel:S.sel});"""),
        step(a, "② TX ⇋ → ⇅ → ⇋ 다시 = {flipH} → {flipH, flipV} → {flipV}(flipH 키 없음 · false 아님) · 단추 상태 따라감 · 실행 취소 한 번씩 = 한 단계씩 → 처음 · 자리 그대로",
             seq, pre=r"""await base(1); const ok=await pickEls(['TX']); blur(); return ok&&S.sel==='TX';"""),
        step(a, "③ R1 + IM 여럿 고름 → ⇋ 한 번 → 둘 다 flipH · 저마다 제자리(x · y · w · h 그대로 · 묶음 가운데로 옮기지 않음) · 둘 다 화면 det < 0 · 실행 취소 한 번 → 둘 다 없음",
             r"""const g0=[XY('R1'),XY('IM')]; const r={sel:SELS()}; r.ok=await fl('H'); r.f=[HASF(E('R1')),HASF(E('IM'))]; r.g1=[XY('R1'),XY('IM')]; r.det=[XF(D('R1')).det,XF(D('IM')).det];
await undo(); r.back=[HASF(E('R1')),HASF(E('IM'))];
return (J(r.sel)===J(['IM','R1'])&&r.ok&&J(r.f)===J([[true,'-'],[true,'-']])&&J(r.g1)===J(g0)&&r.det[0]<0&&r.det[1]<0&&J(r.back)===J([['-','-'],['-','-']]))||J({g0,r});""",
             pre=r"""await base(1); const ok=await pickEls(['R1','IM']); blur(); return ok;"""),
        step(a, "④ 잠긴 LK 고름 → ⇋ ⇅ 단추 꺼짐(disabled) · 눌러도 flipH 없음 · 기능 찾기 flipH · flipV 꺼짐",
             r"""const r={st:FST(P())}; const b=FLB(P(),'H'); if(b) b.click(); await w(400); r.f=HASF(E('LK')); r.cmd=CMDF();
return (!!r.st[0]&&r.st[0][2]===true&&!!r.st[1]&&r.st[1][2]===true&&J(r.f)===J(['-','-'])&&J(r.cmd)===J(['off','off']))||J(r);""",
             pre=r"""await base(1); const ok=await pickEls(['LK']); blur(); return (ok&&E('LK').locked===true)||J({ok,sel:S.sel});"""),
        step(a, "⑤ 선 LN 고름 → 뒤집기 단추 없음(.nx-flip-b 0 · .nx-rotrow 없음) · 기능 찾기 flipH · flipV 꺼짐",
             r"""const r={n:FLN(P()), row:!!q('#tab-props .nx-rotrow'), cmd:CMDF(), f:HASF(E('LN'))}; return (r.n===0&&!r.row&&J(r.cmd)===J(['off','off'])&&J(r.f)===J(['-','-']))||J(r);""",
             pre=r"""await base(1); const ok=await pickEls(['LN']); blur(); return ok;"""),
        *mixed_steps(a),
        step(a, "⑥ R1 실제 오른쪽 클릭 → 메뉴 '좌우 뒤집기' · '상하 뒤집기' 켜짐(svg.nx-fl-i) → '상하 뒤집기' 누름 → R1.flipV · 실행 취소 → 없음",
             r"""const m=await until(()=>q('.menu'),2000); if(!m) return 'no menu'; const r={m:FLIPMENU()}; r.ok=MCLICK('상하 뒤집기'); await w(500); await closeAll(); r.f=HASF(E('R1')); await undo(); r.back=HASF(E('R1'));
return (r.m.h==='on'&&r.m.v==='on'&&r.m.svg&&r.ok&&J(r.f)===J(['-',true])&&J(r.back)===J(['-','-']))||J(r);""",
             pre=r"""await base(1); await pickEls(['R1']); blur(); return true;""", cdpjs="return J(CLK(D('R1'),true));"),
        step(a, "⑦ R1 고른 채 실제 Alt+Q '뒤집기' → '좌우 뒤집기' · '상하 뒤집기'(켜짐) → Esc · NexaCmd 목록 id flipH · flipV 켜짐",
             r"""await until(()=>pal(),2000); await w(300); const L=palLabs(); const r={L:L.slice(0,10)}; await closeAll(); r.cmd=CMDF();
return (L.includes('좌우 뒤집기')&&L.includes('상하 뒤집기')&&J(r.cmd)===J(['on','on']))||J(r);""",
             pre=r"""await base(1); await pickEls(['R1']); blur(); return true;""", cdp=ALT_Q + INS("뒤집기")),
        step(a, "⑧ TX ⇋ · IM ⇅ 그리고 IM ⇋ 두 번 → 저장 → /api/deck/zrf: TX {flipH: true} · IM {flipV: true}(flipH 키 없음) · R1 · LK · LN 에 flipH · flipV 없음",
             r"""const r={a:await pickEls(['TX'])}; r.b=await fl('H'); await pickEls(['IM']); r.c=await fl('V'); r.d=await fl('H'); r.e=await fl('H'); r.mem=[HASF(E('TX')),HASF(E('IM'))];
await saved(); const d=await SRV(ID); const f=(id)=>(d.slides[0].elements||[]).find(e=>e.id===id); r.srv=['TX','IM','R1','LK','LN'].map(id=>HASF(f(id)));
return (r.b&&r.c&&r.d&&r.e&&J(r.srv)===J([[true,'-'],['-',true],['-','-'],['-','-'],['-','-']])&&!S.dirty)||J(r);""",
             pre=r"""await base(1); return true;"""),
    ]


# ---------------------------------------------------------------- 페이지
def page_steps():
    a = "page"
    seq = r"""const O=()=>OB('T1'), G=()=>GEO('T1'), HOST=()=>SEC();
""" + SEQ
    return [
        step(a, "① 글 상자 T1 고름 → 회전 줄(input[data-ns=rot]) + .nx-flip-b[data-ns=flipH|flipV][data-v=toggle] 둘(aria-pressed false) → ⇋ → flipH · aria-pressed true · 도형 그림(svg) det < 0 · 바깥 .pg-obj 는 뒤집지 않음 · 글(.pg-obj-text) 거울 아님 · 실행 취소 → 없음",
             r"""const r={n:FLN(SEC()), rot:!!q('#sp-props .nx-rotrow input[data-ns="rot"]'), st0:FST(SEC())}; r.ok=await fl('H'); r.f=HASF(OB('T1')); r.st1=FST(SEC());
const el=OE('T1'), svg=el&&el.querySelector(':scope > svg'), tx=el&&el.querySelector('.pg-obj-text'); r.box=XF(el); r.svg=XF(el,svg); r.txt=XF(el,tx); r.has=[!!svg,!!tx];
await undo(); r.back=HASF(OB('T1')); r.svg2=XF(OE('T1'),OE('T1').querySelector(':scope > svg'));
return (r.n===2&&r.rot&&J(r.st0)===OFF2&&r.ok&&J(r.f)===J([true,'-'])&&J(r.st1[0])===J(['true',true,false])&&J(r.has)===J([true,true])&&r.box.det>0&&r.svg.det<0&&r.txt.a>0&&r.txt.det>0&&J(r.back)===J(['-','-'])&&r.svg2.det>0)||J(r);""",
             pre=r"""const ok=await pickO('T1'); return ok||J({obj:S.obj});"""),
        step(a, "② T1 ⇋ → ⇅ → ⇋ 다시 = {flipH} → {flipH, flipV} → {flipV}(flipH 키 없음) · 실행 취소 한 번씩 = 한 단계씩 → 처음 · 자리 그대로",
             seq, pre=r"""const ok=await pickO('T1'); return ok||J({obj:S.obj});"""),
        step(a, "③ P1 고름 + P2 실제 Ctrl+클릭(여럿) → ⇋ 한 번 → 둘 다 flipH · 저마다 제자리(x · y · w · h) · 실행 취소 한 번 → 둘 다 없음",
             r"""await w(300); await sideProps(); const g0=[GEO('P1'),GEO('P2')]; const r={n:qa('.pg-obj.nx-sel').length, obj:S.obj}; r.ok=await fl('H'); r.f=[HASF(OB('P1')),HASF(OB('P2'))]; r.g1=[GEO('P1'),GEO('P2')];
await undo(); r.back=[HASF(OB('P1')),HASF(OB('P2'))];
return (r.n===2&&r.ok&&J(r.f)===J([[true,'-'],[true,'-']])&&J(r.g1)===J(g0)&&J(r.back)===J([['-','-'],['-','-']]))||J({g0,r});""",
             pre=r"""const ok=await pickO('P1'); OE('P2').scrollIntoView({block:'center'}); await w(250); return ok||J({obj:S.obj});""",
             cdpjs="return J(CLK(OE('P2'),false,2));"),
        step(a, "④ 옆으로 흐름 그림 G1 ⇋ → ⇅ → 문단 p01~p04 의 글 줄 자리 · 높이 그대로(쪽 기준) · 그림 상자 자리 그대로 · 안쪽 img 만 det(⇋ < 0) · 실행 취소 두 번 → 없음",
             r"""await settle(); const f0=FLOW(), b0=ORECT('G1'); const imgR=b0?b0[0]+b0[2]:0; const r={wrap:!!f0[1]&&f0[1].ls.some(l=>l[1]>=imgR-2), n:f0.map(x=>x?x.ls.length:-1)};
r.a=await fl('H'); await settle(); const f1=FLOW(); r.same1=J(f1)===J(f0); r.b1=J(ORECT('G1'))===J(b0); const im=OE('G1').querySelector('img'); r.img=XF(OE('G1'),im); r.box=XF(OE('G1')); r.f=HASF(OB('G1'));
r.b=await fl('V'); await settle(); r.same2=J(FLOW())===J(f0); r.b2=J(ORECT('G1'))===J(b0); r.f2=HASF(OB('G1'));
await undo(); await undo(); await settle(); r.back=HASF(OB('G1')); r.same3=J(FLOW())===J(f0);
if(!r.same1) r.diff=[J(f0).slice(0,300),J(f1).slice(0,300)];
return (r.wrap&&r.a&&r.same1&&r.b1&&r.img.det<0&&r.box.det>0&&J(r.f)===J([true,'-'])&&r.b&&r.same2&&r.b2&&J(r.f2)===J([true,true])&&J(r.back)===J(['-','-'])&&r.same3)||J(r);""",
             pre=r"""const ok=await pickO('G1'); return (ok&&OB('G1').wrap==='square')||J({obj:S.obj});"""),
        step(a, "⑤ 잠긴 LK 고름 → ⇋ ⇅ 단추 꺼짐 · 눌러도 flipH 없음 · 기능 찾기 flipH · flipV 꺼짐 · 메뉴 '좌우 뒤집기' 꺼짐",
             r"""const r={st:FST(SEC())}; const b=FLB(SEC(),'H'); if(b) b.click(); await w(400); r.f=HASF(OB('LK')); r.cmd=CMDF(); await ctxO('LK'); r.m=FLIPMENU(); await closeAll();
return (!!r.st[0]&&r.st[0][2]===true&&!!r.st[1]&&r.st[1][2]===true&&J(r.f)===J(['-','-'])&&J(r.cmd)===J(['off','off'])&&r.m.h==='off'&&r.m.v==='off')||J(r);""",
             pre=r"""const ok=await pickO('LK'); return (ok&&OB('LK').locked===true)||J({obj:S.obj});"""),
        step(a, "⑥ 선 LN 고름 → 뒤집기 단추 없음(.nx-flip-b 0 · .nx-rotrow 없음 · 기울기 체크 data-pn=flip 은 있음) · 기능 찾기 꺼짐 · 메뉴에 '좌우 뒤집기' 없음",
             r"""const r={n:FLN(SEC()), row:!!q('#sp-props .nx-rotrow'), tilt:!!q('#sp-props input[data-pn="flip"]'), cmd:CMDF()}; await ctxO('LN'); r.m=FLIPMENU(); await closeAll();
return (r.n===0&&!r.row&&r.tilt&&J(r.cmd)===J(['off','off'])&&r.m.h==='-'&&r.m.v==='-')||J(r);""",
             pre=r"""const ok=await pickO('LN'); return ok||J({obj:S.obj});"""),
        step(a, "⑦ T1 오른쪽 클릭 메뉴 → '좌우 뒤집기' · '상하 뒤집기' 켜짐(svg) → '상하 뒤집기' → T1.flipV · 실행 취소 → 없음",
             r"""const ok=await ctxO('T1'); if(!ok) return 'no menu'; const r={m:FLIPMENU()}; r.ok=MCLICK('상하 뒤집기'); await w(500); await closeAll(); r.f=HASF(OB('T1')); await undo(); r.back=HASF(OB('T1'));
return (r.m.h==='on'&&r.m.v==='on'&&r.m.svg&&r.ok&&J(r.f)===J(['-',true])&&J(r.back)===J(['-','-']))||J(r);""",
             pre=r"""const ok=await pickO('T1'); return ok||J({obj:S.obj});"""),
        step(a, "⑧ T1 고른 채 실제 Alt+Q '뒤집기' → '좌우 뒤집기' · '상하 뒤집기'(켜짐) → Esc",
             r"""await until(()=>pal(),2000); await w(300); const L=palLabs(); const r={L:L.slice(0,10)}; await closeAll(); r.cmd=CMDF();
return (L.includes('좌우 뒤집기')&&L.includes('상하 뒤집기')&&J(r.cmd)===J(['on','on']))||J(r);""",
             pre=r"""const ok=await pickO('T1'); return ok||J({obj:S.obj});""", cdp=ALT_Q + INS("뒤집기")),
        step(a, "⑨ T1 ⇋ · P1 ⇋ 두 번 → 저장 → /api/deck/zrfpg: T1 {flipH: true} · P1 · P2 · G1 · LK · LN 에 flipH · flipV 없음",
             r"""const r={a:await pickO('T1')}; r.b=await fl('H'); await pickO('P1'); r.c=await fl('H'); r.d=await fl('H'); r.mem=[HASF(OB('T1')),HASF(OB('P1'))];
await saved(); const d=await SRV(ID); const f=(id)=>(d.objects||[]).find(o=>o.id===id); r.srv=['T1','P1','P2','G1','LK','LN'].map(id=>HASF(f(id)));
return (r.b&&r.c&&r.d&&J(r.srv)===J([[true,'-'],['-','-'],['-','-'],['-','-'],['-','-'],['-','-']])&&!S.dirty)||J(r);""",
             pre=r"""await closeAll(); return true;"""),
    ]


# ---------------------------------------------------------------- 시트
def sheet_steps():
    a = "sheet"
    return [
        step(a, "① 그림 g1 고름 → 회전 줄(input[data-ns=rot] = 0) · 뒤집기 단추 둘 · 회전 손잡이(#drawHandles .drw-rot) 보임 → 회전 칸 30 → g1.rot 30 · 그림 style rotate(30deg) · data-rot 30 · 손잡이 상자도 rotate(30deg) · 실행 취소 → rot 없음",
             r"""const i=ROTI(), rh=RH(); const r={v:i?i.value:null, n:FLN(SEC()), st0:FST(SEC()), rh:!!rh&&!rh.hidden}; if(!i) return J(r);
i.value='30'; i.dispatchEvent(new Event('change',{bubbles:true})); await w(500); const el=dr('g1'), hb=q('#drawHandles'); r.rot=DW('g1').rot; r.xf=el.style.transform; r.dr=el.dataset.rot; r.hb=hb?hb.style.transform:null;
await undo(); r.back=('rot' in DW('g1')); r.xf2=dr('g1').style.transform;
return (r.v==='0'&&r.n===2&&J(r.st0)===OFF2&&r.rh&&r.rot===30&&/rotate\(30deg\)/.test(r.xf)&&r.dr==='30'&&/rotate\(30deg\)/.test(r.hb||'')&&!r.back&&!/rotate/.test(r.xf2||''))||J(r);""",
             pre=r"""const ok=await pickD(['g1']); return (ok&&!('rot' in DW('g1')))||J({sel:[...(S.drawSel||[])]});"""),
        step(a, "② g1 회전 손잡이를 실제로 끌기(Shift · 그림 가운데의 오른쪽으로) → rot 90 · 패널 회전 칸 90 · 손잡이 상자 rotate(90deg)",
             r"""await w(400); await side(); const hb=q('#drawHandles'); const r={rot:DW('g1').rot, v:ROTI()?ROTI().value:null, hb:hb?hb.style.transform:null, dr:dr('g1').dataset.rot};
return (r.rot===90&&r.v==='90'&&/rotate\(90deg\)/.test(r.hb||'')&&r.dr==='90')||J(r);""",
             pre=r"""const ok=await pickD(['g1']); dr('g1').scrollIntoView({block:'center',inline:'center'}); await w(300); return (ok&&!!RH()&&!RH().hidden)||J({ok,rh:!!RH()});""",
             cdpjs=r"""const h=RH(), c=CTR(dr('g1')), p=CTR(h); return J(FULL(p[0],p[1],c[0]+140,c[1],8));"""),
        step(a, "③ 돌린(90°) g1 의 모서리 손잡이(#drawHandle)를 실제로 바깥으로 끌기 → w · h 커짐(비율 그대로 ±0.05) · rot 90 그대로",
             r"""await w(400); const r0=JSON.parse(window.__rf0); const g=DW('g1'); const r={rot:g.rot, w:g.w, h:g.h, hb:(q('#drawHandles')||{style:{}}).style.transform};
return (r.rot===90&&r.w>r0.w&&r.h>r0.h&&Math.abs(r.w/r.h-r0.w/r0.h)<0.05&&/rotate\(90deg\)/.test(r.hb||''))||J({r0,r});""",
             pre=r"""const ok=await pickD(['g1']); const g=DW('g1'); window.__rf0=J({w:g.w,h:g.h}); return (ok&&g.rot===90&&!!q('#drawHandle'))||J({ok,rot:g.rot});""",
             cdpjs=r"""const p=CTR(q('#drawHandle')), c=CTR(dr('g1')); return J(FULL(p[0],p[1],p[0]+(p[0]-c[0])*0.3,p[1]+(p[1]-c[1])*0.3));"""),
        step(a, "④ g1 복사 → 붙여넣기(합성 ClipboardEvent) → 새 그림 하나(type image · rot 90 · flipH · flipV 없음) · 실행 취소 → 원래",
             r"""const ids0=DIDS(); blur(); const dt=new DataTransfer(); CE('copy',dt,document.body); await w(500); CE('paste',dt,document.body); await w(900);
const nw=DIDS().filter(i=>!ids0.includes(i)); const r={nw, d:nw.map(i=>{ const d=DW(i); return [d.type||'image', d.rot, HASF(d)]; }), dr:nw.map(i=>dr(i)?dr(i).dataset.rot:null)}; await undo(); r.back=DIDS(); await unsel();
return (nw.length===1&&r.d[0][0]==='image'&&r.d[0][1]===90&&J(r.d[0][2])===J(['-','-'])&&r.dr[0]==='90'&&J(r.back)===J(ids0))||J(r);""",
             pre=r"""const ok=await pickD(['g1']); return ok&&DW('g1').rot===90;"""),
        step(a, "⑤ 저장 → /api/deck/zrfsh g1.rot === 90 · w · h = 화면 값",
             r"""await unsel(); await saved(); const d=await SRV(ID); const g=(d.sheets[0].drawings||[]).find(x=>x.id==='g1')||{}; const m=DW('g1'); const r={srv:[g.rot,g.w,g.h], mem:[m.rot,m.w,m.h], f:HASF(g)};
return (J(r.srv)===J(r.mem)&&g.rot===90&&J(r.f)===J(['-','-']))||J(r);""",
             pre=r"""return true;"""),
    ]


def sheet_reload_steps():
    a = "sheet"
    seq = r"""const O=()=>DW('d1'), G=()=>GEO('d1'), HOST=()=>SEC();
""" + SEQ
    return [
        step(a, "⑥ 다시 열기 → g1.rot 90 · data-rot 90 · style rotate(90deg) · 고르면 회전 칸 90 · 거울 아님(det > 0)",
             r"""const el=dr('g1'); const r={rot:DW('g1').rot, dr:el.dataset.rot, xf:el.style.transform, v:ROTI()?ROTI().value:null, det:XF(el).det}; await unsel();
return (r.rot===90&&r.dr==='90'&&/rotate\(90deg\)/.test(r.xf)&&r.v==='90'&&r.det>0)||J(r);""",
             pre=r"""const ok=await pickD(['g1']); return ok;"""),
        step(a, "⑦ 글 상자 d1 고름 → ⇋ → flipH · aria-pressed true · .drw data-fliph · 상자 det < 0 · 글(.drw-text)은 거울 아님(a > 0) · 실행 취소 → 없음",
             r"""const r={st0:FST(SEC())}; r.ok=await fl('H'); r.f=HASF(DW('d1')); r.st1=FST(SEC()); const el=dr('d1'), tx=el&&el.querySelector('.drw-text'); r.fh=el?el.dataset.fliph:null; r.box=XF(el); r.txt=XF(el,tx); r.has=!!tx;
await undo(); r.back=HASF(DW('d1')); r.fh2=dr('d1').dataset.fliph; await unsel();
return (J(r.st0)===OFF2&&r.ok&&J(r.f)===J([true,'-'])&&J(r.st1[0])===J(['true',true,false])&&r.fh==='1'&&r.has&&r.box.det<0&&r.txt.a>0&&r.txt.det>0&&J(r.back)===J(['-','-'])&&r.fh2===undefined)||J(r);""",
             pre=r"""const ok=await pickD(['d1']); return ok;"""),
        step(a, "⑧ d1 ⇋ → ⇅ → ⇋ 다시 = {flipH} → {flipH, flipV} → {flipV}(flipH 키 없음) · 실행 취소(Ctrl+Z) 한 번씩 = 한 단계씩 → 처음 · 자리 그대로",
             seq + "", pre=r"""const ok=await pickD(['d1']); return ok;"""),
        step(a, "⑨ d1 + d2 여럿 고름 → 기능 찾기 flipH(켜짐 · 패널 ⇋ 와 같은 drawFlip) 한 번 → 둘 다 flipH · 저마다 제자리(at · dx · dy · w · h) · 실행 취소 한 번 → 둘 다 없음",
             r"""const g0=[GEO('d1'),GEO('d2')]; const r={cmd:CMDF()}; r.ok=CMDRUN('flipH'); await w(500); r.f=[HASF(DW('d1')),HASF(DW('d2'))]; r.g1=[GEO('d1'),GEO('d2')]; await undo(); r.back=[HASF(DW('d1')),HASF(DW('d2'))]; await unsel();
return (r.ok&&J(r.f)===J([[true,'-'],[true,'-']])&&J(r.g1)===J(g0)&&J(r.back)===J([['-','-'],['-','-']]))||J({g0,r});""",
             pre=r"""const ok=await pickD(['d1','d2']); return ok;"""),
        step(a, "⑨-2 d1 + d2 여럿 고름 → 패널에도 ⇋ · ⇅ 단추(켜짐 · 꺼짐 표시) - 슬라이드 · 페이지 여럿 고름 패널과 같은 꼴(세 편집기 같은 꼴) · 누르면 둘 다 flipH · 실행 취소",
             r"""const r={n:FLN(SEC()), st:FST(SEC())}; r.ok=await fl('H'); r.f=[HASF(DW('d1')),HASF(DW('d2'))]; if(r.ok) await undo(); r.back=[HASF(DW('d1')),HASF(DW('d2'))]; await unsel();
return (r.n===2&&J(r.st)===OFF2&&r.ok&&J(r.f)===J([[true,'-'],[true,'-']])&&J(r.back)===J([['-','-'],['-','-']]))||J(r);""",
             pre=r"""const ok=await pickD(['d1','d2']); return ok;"""),
        step(a, "⑩ 돌린 그림 g1 ⇅ → flipV · rot 90 그대로 · style 'rotate(90deg) scaleY(-1)'(차례 = 회전 → 뒤집기) · 단추 aria-pressed true (그대로 둔다 - ⑮ 저장 판정)",
             r"""const r={}; r.ok=await fl('V'); const g=DW('g1'); r.f=HASF(g); r.rot=g.rot; r.xf=dr('g1').style.transform; r.st=FST(SEC()); await unsel();
return (r.ok&&J(r.f)===J(['-',true])&&r.rot===90&&/rotate\(90deg\)\s*scaleY\(-1\)/.test(r.xf)&&r.st[1][0]==='true'&&r.st[0][0]==='false')||J(r);""",
             pre=r"""const ok=await pickD(['g1']); return ok;"""),
        step(a, "⑪ 잠긴 d3 고름 → ⇋ ⇅ 단추 꺼짐 · 눌러도 flipH 없음 · 기능 찾기 flipH · flipV 꺼짐 · 실제 오른쪽 클릭 메뉴 '좌우 뒤집기' · '상하 뒤집기' 꺼짐",
             r"""const m=await until(()=>q('.menu'),2000); const r={m:m?FLIPMENU():null}; await closeAll(); await pickD(['d3']); r.st=FST(SEC()); const b=FLB(SEC(),'H'); if(b) b.click(); await w(400); r.f=HASF(DW('d3')); r.cmd=CMDF(); await unsel();
return (!!r.m&&r.m.h==='off'&&r.m.v==='off'&&!!r.st[0]&&r.st[0][2]===true&&!!r.st[1]&&r.st[1][2]===true&&J(r.f)===J(['-','-'])&&J(r.cmd)===J(['off','off']))||J(r);""",
             pre=r"""const ok=await pickD(['d3']); dr('d3').scrollIntoView({block:'center'}); await w(250); return (ok&&DW('d3').locked===true)||J({ok});""",
             cdpjs="return J(CLK(dr('d3'),true));"),
        step(a, "⑫ 선 ln1 고름 → 뒤집기 단추 없음(.nx-flip-b 0 · .nx-rotrow 없음 · 회전 손잡이 숨김) · 기능 찾기 꺼짐",
             r"""const rh=RH(); const r={n:FLN(SEC()), row:!!q('#sp-props .nx-rotrow'), rh:!rh||rh.hidden, cmd:CMDF(), f:HASF(DW('ln1'))}; await unsel();
return (r.n===0&&!r.row&&r.rh&&J(r.cmd)===J(['off','off'])&&J(r.f)===J(['-','-']))||J(r);""",
             pre=r"""const ok=await pickD(['ln1']); return ok;"""),
        step(a, "⑬ d2 실제 오른쪽 클릭 → 메뉴 '좌우 뒤집기' · '상하 뒤집기' 켜짐(svg) → '좌우 뒤집기' → d2.flipH (그대로 둔다)",
             r"""const m=await until(()=>q('.menu'),2000); if(!m) return 'no menu'; const r={m:FLIPMENU()}; r.ok=MCLICK('좌우 뒤집기'); await w(500); await closeAll(); r.f=HASF(DW('d2'));
return (r.m.h==='on'&&r.m.v==='on'&&r.m.svg&&r.ok&&J(r.f)===J([true,'-']))||J(r);""",
             pre=r"""const ok=await pickD(['d2']); dr('d2').scrollIntoView({block:'center'}); await w(250); return ok;""", cdpjs="return J(CLK(dr('d2'),true));"),
        step(a, "⑭ d2 고른 채 실제 Alt+Q '뒤집기' → '좌우 뒤집기' · '상하 뒤집기'(켜짐) → Esc → 기능 찾기 flipH 실행 → d2 flipH 키 없음(두 번 = 없앰)",
             r"""await until(()=>pal(),2000); await w(300); const L=palLabs(); const r={L:L.slice(0,10)}; await closeAll(); await pickD(['d2']); r.cmd=CMDF(); r.run=CMDRUN('flipH'); await w(500); r.f=HASF(DW('d2')); await unsel();
return (L.includes('좌우 뒤집기')&&L.includes('상하 뒤집기')&&J(r.cmd)===J(['on','on'])&&r.run&&J(r.f)===J(['-','-']))||J(r);""",
             pre=r"""const ok=await pickD(['d2']); return ok&&DW('d2').flipH===true;""", cdp=ALT_Q + INS("뒤집기")),
        step(a, "⑮ 저장 → /api/deck/zrfsh: g1 {rot: 90, flipV: true}(flipH 없음) · d1 · d2 · d3 · ln1 에 flipH · flipV 없음 · d3 locked 그대로",
             r"""await unsel(); await saved(); const d=await SRV(ID); const f=(id)=>(d.sheets[0].drawings||[]).find(x=>x.id===id); const r={g:[f('g1').rot,HASF(f('g1'))], o:['d1','d2','d3','ln1'].map(id=>HASF(f(id))), lk:f('d3').locked};
return (J(r.g)===J([90,['-',true]])&&J(r.o)===J([['-','-'],['-','-'],['-','-'],['-','-']])&&r.lk===true&&!S.dirty)||J(r);""",
             pre=r"""return true;"""),
        step(a, "  (정리) 개체 고름 풂", r"""await unsel(); await closeAll(); return true;"""),
    ]


# ---------------------------------------------------------------- 준비 · 정리(허브 = 슬라이드 편집기 tbltest)
MKPG = r"""const mkPage=async()=>{ const tp=await (await fetch('/api/deck/zzcmpage',{cache:'no-store'})).json(); delete tp.version; const pg={...(tp.page||{}),header:{blocks:[]},footer:{blocks:[]},number:{show:false,pos:'footer-center'},first:null}; delete pg.even;
 const d={...tp,id:'zrfpg',title:'뒤집기 시험 페이지',blocks:__PB__,objects:__PO__,page:pg}; delete d.comments; return d; };
const putD=async(id,d)=>(await fetch('/api/deck/'+id+'?force=1',{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)})).status;
""".replace("__PB__", json.dumps(PBLOCKS, ensure_ascii=False)).replace("__PO__", json.dumps(POBJS, ensure_ascii=False))
MAKE = MKPG + r"""const gone=LSCLR(); const r={gone, a:await putD('zrf',__SD__), b:await putD('zrfpg',await mkPage()), c:await putD('zrfsh',__HD__)};
return (r.a===200&&r.b===200&&r.c===200&&!LSLEFT().length)||J(r);""".replace("__SD__", json.dumps(SLIDE, ensure_ascii=False)).replace("__HD__", json.dumps(SHEETD, ensure_ascii=False))
CLEAN = r"""const del=async(id)=>{ const r=await fetch('/api/decks',{method:'POST',headers:{'Content-Type':'application/json'},body:J({action:'delete',id})}); let j=null; try{ j=await r.json(); }catch(e){} return !!(j&&j.ok); };
const r={del:[await del('zrf'), await del('zrfpg'), await del('zrfsh')]}; r.gone=LSCLR();
const lst=await (await fetch('/api/decks',{cache:'no-store'})).text(); r.left=['zrf','zrfpg','zrfsh'].filter(id=>lst.includes('"'+id+'"')); r.ls=LSLEFT();
return (r.del.every(Boolean)&&!r.left.length&&!r.ls.length)||J(r);"""


def build():
    pages = [{"url": "/studio/#tbltest/1", "wait": 2500, "steps": [bare("준비 - localStorage nexa-sizelock:* · nexa-alignTo:* · nexa-guides 지우기 · 시험 덱 셋 PUT(zrf 슬라이드 · zrfpg 페이지 · zrfsh 시트)", MAKE)]},
             {"url": "/studio/?rf=1#zrf/1", "wait": 3000, "steps": slide_steps()},
             {"url": "/studio/page.html?deck=zrfpg&rf=1", "wait": 3000, "steps": page_steps()},
             {"url": "/studio/sheet.html?deck=zrfsh&rf=1", "wait": 3000, "steps": sheet_steps()},
             {"url": "/studio/sheet.html?deck=zrfsh&rf=2", "wait": 3000, "steps": sheet_reload_steps()},
             {"url": "/studio/?h=2#tbltest/1", "wait": 2500, "steps": [bare("정리 - 덱 셋 지우기(휴지통) · localStorage 세 갈래 지우기 · /api/decks 목록에 없음", CLEAN)]}]
    return {"base": "http://127.0.0.1:5667", "timeout": 1200, "pages": pages}


if __name__ == "__main__":
    out = Path(sys.argv[sys.argv.index("--out") + 1]) if "--out" in sys.argv else SC / "rotflip_test.json"
    doc = build()
    out.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print("ok", out.name, sum(len(p["steps"]) for p in doc["pages"]), "단계")
