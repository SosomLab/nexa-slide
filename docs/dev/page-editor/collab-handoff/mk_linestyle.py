# 속성 통일(0.26.62 - 세 편집기 선 모양 · 화살촉 공용 그림 단추 NexaShape.dashRow · arrowRow) 화면 시나리오 → studio/tests/scenarios/linestyle_test.json
#   덱 = zls(슬라이드 1장) · zlspg(페이지 - zzcmpage 를 본뜸) · zlssh(시트) - 이 시나리오 전용. 끝에 지운다(휴지통).
#   시작 · 끝에 localStorage nexa-sizelock:* · nexa-alignTo:* · nexa-guides 를 지운다 · '마지막 선 모양'(nexa-last-colors - 실선 · 파선 · 점선 단추가 lineMerge 로 고친다)은 처음 값을 lsTest:last 에 두었다가 끝에 되돌린다.
#   개체(세 편집기 같은 id): L1 선 · A1 · A2 화살표(head 없음 = 끝) · R1 닫힌 도형(선 있음) · D1 선(sysDot) · LK 잠긴 선(dash · 끝 stealth lg) · C1 선(끝 oval lg - 끝점 끌기) · P1 선(lgDash · 시작 diamond sm · 끝 arrow lg - 복사)
# 덮는 것(단계 이름 머리 = [편집기] · 번호 = 요청 단계 ①~⑪):
#   ① 선 모양 단추(.nx-dash > button[data-ns=dash][data-v] · 켜짐 .on + aria-pressed) - 선 8칸 · 닫힌 도형 9칸(없음 + 8) → 저장(슬라이드 dash · strokeDash / 페이지 · 시트 line.dash) · 화면 stroke-dasharray(굵기 배수)
#      · 실선 = 키 삭제 · sysDot 은 '점선' 단추가 켜짐(코드: DASH_LIST 에 sysDot 없음 - 무늬가 dot 과 같다) · 없음 = 선 없음
#   ② 화살촉(.nx-arrow .nx-arw-end[data-end] button[data-ns=arrowStart.type|size · arrowEnd.type|size]) 종류 6 · 크기 3 → 저장 {type, size} · 화면 촉(polygon 3 · 4점 / polyline / ellipse rx = 굵기 × 1 · 1.5 · 2.5)
#   ③ 종류 없음 → 크기 단추 disabled · 켜진 크기 없음 / 화살표(head 없음)는 끝 = 삼각 · 크게(옛 꼴)로 켜짐
#   ④ 머리 seg(슬라이드 .seg[data-k=head] · 페이지 · 시트 button[data-ns=head]) - 머리를 바꾸면 어긋난 끝의 화살촉을 지운다 · 화살촉을 고르면 head 를 맞춘다
#   ⑤ 끝점 손잡이([data-nxh=p2])를 실제로 끌어 시작 왼쪽으로 → 페이지 · 시트는 두 끝이 바뀌어(lineRect swap) 화살촉이 끈 끝을 따라 arrowStart 로 · 슬라이드는 x1 · x2 그대로라 arrowEnd 그대로
#   ⑥ 잠긴 선 → 단추 모두 disabled(켜짐 표시는 남음) · 눌러도 그대로 · 기능 찾기 lineDash · arrowHeads 꺼짐
#   ⑦ 복사 · 붙여넣기(합성 ClipboardEvent) → 사본에 선 모양 · 화살촉 그대로
#   ⑧ 기능 찾기 Alt+Q '선 모양' → '선 모양…' · id lineDash '선 모양…' · arrowHeads '화살촉…' · 실행 → 속성 탭 단추에 초점 · 닫힌 도형 = lineDash 만 켜짐 · 잠긴 것 = 둘 다 꺼짐
#   ⑨ 실선 · 옛 꼴(화살표 끝 삼각 · 크게 / 양쪽 head)로 되돌리면 키 삭제(개체 JSON 이 처음과 같다)
#   ⑩ 실행 취소 한 번 = 한 단계   ⑪ 저장 → /api/deck · 다시 열기에도 그대로(켜짐 · 무늬 · 촉)
# 판정 = 상태 · DOM · 저장 JSON(/api/deck/<id>) 대조(실패하면 J(판정 값)). 실제 마우스 · 키 = CDP · 복사 · 붙여넣기 = 합성 ClipboardEvent(DataTransfer)
# 무늬 기대: 슬라이드 = NexaShape.DASH_PAT(render.js LINE_DASHES - dot 1 1) · 페이지 · 시트 = page-render.js OBJ_DASH(dot · sysDot 1 2 - 전부터의 무늬)
# 실행: 나중에(5667 · testlock 이 빌 때) clipx_run.py linestyle_test   ·   생성: python mk_linestyle.py [--out <json>]
import json
import sys
from pathlib import Path

SC = Path(__file__).resolve().parents[4] / "studio" / "tests" / "scenarios"


# ---------------------------------------------------------------- 시험 덱
def AR(t, s):
    return {"type": t, "size": s}


def SLN(i, x1, y1, x2, y2, typ="line", **kw):
    return {"id": i, "type": typ, "x1": x1, "y1": y1, "x2": x2, "y2": y2, "width": 3, "color": "#1F4E79", **kw}


SLIDE = {"id": "zls", "title": "선 모양 · 화살촉 시험 슬라이드", "slides": [
    {"id": "s1", "elements": [
        SLN("L1", 100, 100, 500, 100), SLN("A1", 100, 200, 500, 200, "arrow"), SLN("A2", 100, 280, 500, 280, "arrow"),
        {"id": "R1", "type": "rect", "x": 640, "y": 80, "w": 200, "h": 120, "fill": "#EEEEEE", "stroke": "#333333", "strokeWidth": 3},
        SLN("D1", 100, 360, 500, 360, dash="sysDot"),
        SLN("LK", 640, 360, 1000, 360, dash="dash", arrowEnd=AR("stealth", "lg"), locked=True),
        SLN("C1", 300, 460, 600, 460, arrowEnd=AR("oval", "lg")),
        SLN("P1", 700, 560, 1000, 560, dash="lgDash", arrowStart=AR("diamond", "sm"), arrowEnd=AR("arrow", "lg"))]}]}


def PLN(i, x, y, w, shape="line", **kw):
    ln = {"c": "#1F4E79", "w": 4}
    if "dash" in kw:
        ln["dash"] = kw.pop("dash")
    return {"id": i, "type": "shape", "shape": shape, "anchor": "p01", "rel": "page", "x": x, "y": y, "w": w, "h": 0, "line": ln, **kw}


PBLOCKS = [{"id": "p01", "type": "p", "runs": [{"t": "선 모양 · 화살촉 시험 첫 문단"}]}, {"id": "p02", "type": "p", "runs": [{"t": "둘째 문단"}]}]
POBJS = [PLN("L1", 40, 40, 60), PLN("A1", 40, 60, 60, "arrow"), PLN("A2", 40, 80, 60, "arrow"),
         {"id": "R1", "type": "shape", "shape": "rect", "anchor": "p01", "rel": "page", "x": 120, "y": 40, "w": 40, "h": 20, "fill": "#EEEEEE", "line": {"c": "#333333", "w": 3}},
         PLN("D1", 40, 100, 60, dash="sysDot"),
         PLN("LK", 120, 100, 50, dash="dash", arrowEnd=AR("stealth", "lg"), locked=True),
         PLN("C1", 60, 120, 50, arrowEnd=AR("oval", "lg")),
         PLN("P1", 120, 140, 50, dash="lgDash", arrowStart=AR("diamond", "sm"), arrowEnd=AR("arrow", "lg"))]


def DLN(i, at, w=200, shape="line", **kw):
    ln = {"c": "#1F4E79", "w": 4}
    if "dash" in kw:
        ln["dash"] = kw.pop("dash")
    return {"type": "shape", "id": i, "shape": shape, "at": at, "dx": 0, "dy": 10, "w": w, "h": 0, "line": ln, **kw}


SHEETD = {"id": "zlssh", "title": "선 모양 · 화살촉 시험 시트", "kind": "sheet", "slides": [], "sheets": [
    {"id": "t1", "name": "S1", "cells": {"A1": "선 모양 · 화살촉"}, "drawings": [
        DLN("L1", "D3"), DLN("A1", "D6", shape="arrow"), DLN("A2", "D9", shape="arrow"),
        {"type": "shape", "id": "R1", "shape": "rect", "at": "I3", "dx": 0, "dy": 0, "w": 120, "h": 60, "fill": "#EEEEEE", "line": {"c": "#333333", "w": 3}},
        DLN("D1", "D12", dash="sysDot"),
        DLN("LK", "I12", 160, dash="dash", arrowEnd=AR("stealth", "lg"), locked=True),
        DLN("C1", "F15", 160, arrowEnd=AR("oval", "lg")),
        DLN("P1", "I15", 160, dash="lgDash", arrowStart=AR("diamond", "sm"), arrowEnd=AR("arrow", "lg"))]}]}

# ---------------------------------------------------------------- CDP 키(mk_objlink.py 와 같은 꼴)
MODS = {"alt": 1, "ctrl": 2, "shift": 8}


def KEY(key, code, vk, mods=0, text=None, wait=120):
    p = {"key": key, "code": code, "windowsVirtualKeyCode": vk, "nativeVirtualKeyCode": vk, "modifiers": mods}
    return [{"method": "Input.dispatchKeyEvent", "params": {"type": "keyDown" if text else "rawKeyDown", **p, **({"text": text} if text else {})}, "wait": 20},
            {"method": "Input.dispatchKeyEvent", "params": {"type": "keyUp", **p}, "wait": wait}]


INS = lambda t, wait=500: [{"method": "Input.insertText", "params": {"text": t}, "wait": wait}]  # noqa: E731
ALT_Q = KEY("q", "KeyQ", 81, MODS["alt"], wait=500)
PAL_DASH = ALT_Q + INS("선 모양")

# ---------------------------------------------------------------- 공용 도우미(모든 단계 앞)
H = r"""const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s); const qa=(s)=>[...document.querySelectorAll(s)]; const J=(o)=>JSON.stringify(o);
const KD=(key,o,t)=>{const ev=new KeyboardEvent('keydown',{key,bubbles:true,cancelable:true,composed:true,...(o||{})});(t||document.activeElement||document.body).dispatchEvent(ev);return ev;};
const CE=(type,dt,t)=>{const ev=new ClipboardEvent(type,{clipboardData:dt||new DataTransfer(),bubbles:true,cancelable:true});(t||document.activeElement||document.body).dispatchEvent(ev);return ev;};
const MS=(type,x,y,btn,bs,cc,mods)=>({method:'Input.dispatchMouseEvent',params:{type,x,y,button:btn,buttons:bs,clickCount:cc||0,modifiers:mods||0},wait:type==='mouseReleased'?450:(type==='mousePressed'?60:35)});
const DRAG=(x0,y0,x1,y1,mods,n)=>{ const L=[MS('mouseMoved',x0,y0,'none',0),MS('mousePressed',x0,y0,'left',1,1)]; const k=n||8; for(let i=1;i<=k;i++) L.push(MS('mouseMoved',Math.round(x0+(x1-x0)*i/k),Math.round(y0+(y1-y0)*i/k),'left',1,0,mods||0)); window.__agEnd={x:x1,y:y1,mods:mods||0}; return L; };
const UP=()=>{ const e=window.__agEnd||{x:0,y:0,mods:0}; return [MS('mouseMoved',e.x,e.y,'left',1,0,e.mods),MS('mouseReleased',e.x,e.y,'left',0,1,e.mods)]; };
const FULL=(x0,y0,x1,y1)=>DRAG(Math.round(x0),Math.round(y0),Math.round(x1),Math.round(y1),0,8).concat(UP());
const pal=()=>q('#cmdpal'); const palLabs=()=>qa('#cmdpal .it').map(it=>((it.querySelector('.l')||{}).textContent||'').trim()+(it.classList.contains('dis')?'(dis)':''));
const closeAll=async()=>{ if(window.NexaCmd&&NexaCmd.isOpen()) NexaCmd.close(); if(window.NexaPrefs&&NexaPrefs.isOpen&&NexaPrefs.isOpen()) NexaPrefs.close(); if(window.NexaColor&&NexaColor.busy&&NexaColor.busy()) NexaColor.close();
  for(let i=0;i<3&&q('.menu');i++){ KD('Escape',{},document); await w(150); if(q('.menu')){ document.body.dispatchEvent(new MouseEvent('mousedown',{bubbles:true})); await w(120);} } await w(60); return !pal()&&!q('.menu'); };
const LSCLR=()=>{ const ks=Object.keys(localStorage).filter(k=>k.indexOf('nexa-sizelock:')===0||k.indexOf('nexa-alignTo:')===0||k.indexOf('nexa-guides')===0); for(const k of ks) localStorage.removeItem(k); return ks; };
const LSLEFT=()=>Object.keys(localStorage).filter(k=>k.indexOf('nexa-sizelock:')===0||k.indexOf('nexa-alignTo:')===0||k.indexOf('nexa-guides')===0);
const SRV=async(id)=>await (await fetch('/api/deck/'+id,{cache:'no-store'})).json();
const blur=()=>{ const a=document.activeElement; if(a&&a!==document.body&&a.blur) a.blur(); return document.activeElement===document.body; };
const CMDS=()=>(window.NexaCmd&&NexaCmd.list)?NexaCmd.list():[];
const CMDL=(id)=>{ const c=CMDS().find(x=>x.id===id); return c?(c.disabled?'off':'on'):'-'; };
const CMDLAB=(id)=>{ const c=CMDS().find(x=>x.id===id); return c?c.label:null; };
const CMDRUN=(id)=>{ const c=CMDS().find(x=>x.id===id); if(!c||c.disabled) return false; c.run(); return true; };
const FOC=(sel)=>{ const a=document.activeElement; return !!a&&!!a.matches&&a.matches(sel); };
const DUI=['solid','dash','dot','sysDash','dashDot','lgDash','lgDashDot','lgDashDotDot'];
const AT=['none','triangle','arrow','stealth','diamond','oval'], AS=['sm','med','lg'], SIZEK={sm:1,med:1.5,lg:2.5};
const A=(t,s)=>({type:t,size:s}); const T3=[true,true,true], F3=[false,false,false];
"""
# 선 모양 · 화살촉 단추 · 화면 판정(편집기 도우미 HOST · REF · SVG 를 쓴다 - 편집기 머리 뒤에 붙인다)
LS = r"""const DB=()=>{ const h=HOST(); return h?[...h.querySelectorAll('.nx-dash > button[data-ns="dash"]')]:[]; };
const DV=()=>DB().map(b=>b.dataset.v); const DON=()=>DB().filter(b=>b.classList.contains('on')).map(b=>b.dataset.v+(b.getAttribute('aria-pressed')==='true'?'':'!aria'));
const AB=(k)=>{ const h=HOST(), end=k.indexOf('arrowStart')===0?'start':'end'; return h?[...h.querySelectorAll('.nx-arrow .nx-arw-end[data-end="'+end+'"] button[data-ns="'+k+'"]')]:[]; };
const AV=(k)=>AB(k).map(b=>b.dataset.v); const AON=(k)=>AB(k).filter(b=>b.classList.contains('on')).map(b=>b.dataset.v+(b.getAttribute('aria-pressed')==='true'?'':'!aria')); const ADIS=(k)=>AB(k).map(b=>b.disabled);
const ALLB=()=>[...AB('arrowStart.type'),...AB('arrowStart.size'),...AB('arrowEnd.type'),...AB('arrowEnd.size')];
const BTN=(k,v)=>{ const h=HOST(); return h?h.querySelector((k==='dash'?'.nx-dash > ':'.nx-arrow ')+'button[data-ns="'+k+'"][data-v="'+v+'"]'):null; };
const NS=async(k,v)=>{ const b=BTN(k,v); if(!b||b.disabled) return false; b.click(); await w(450); await REF(); return true; };
const DA=(id)=>{ const sv=SVG(id); if(!sv) return null; const e=sv.querySelector('[stroke-dasharray]'); if(!e) return []; const sw=parseFloat(e.getAttribute('stroke-width'))||1; return e.getAttribute('stroke-dasharray').trim().split(/[\s,]+/).map(Number).map(n=>Math.round(n/sw*100)/100); };
const PATOK=(got,want)=>!!got&&!!want&&got.length===want.length&&got.every((v,i)=>Math.abs(v-want[i])<=Math.max(0.12,want[i]*0.04));
const MK=(id)=>{ const sv=SVG(id); if(!sv) return null; const l=sv.querySelector('line,path'); const sw=l?(parseFloat(l.getAttribute('stroke-width'))||1):1;
  return {poly:[...sv.querySelectorAll('polygon')].map(p=>p.getAttribute('points').trim().split(/\s+/).length).sort(), pl:sv.querySelectorAll('polyline').length, ov:[...sv.querySelectorAll('ellipse')].map(e=>Math.round(parseFloat(e.getAttribute('rx'))/sw*100)/100).sort()}; };
const SIG=(L)=>{ const s={poly:[],pl:0,ov:[]}; for(const a of L){ if(!a||a.type==='none') continue; if(a.type==='triangle') s.poly.push(3); else if(a.type==='stealth'||a.type==='diamond') s.poly.push(4); else if(a.type==='arrow') s.pl++; else if(a.type==='oval') s.ov.push(SIZEK[a.size||'med']); } s.poly.sort(); s.ov.sort(); return s; };
const MKOK=(id,L)=>{ const m=MK(id), s=SIG(L); return !!m&&J(m.poly)===J(s.poly)&&m.pl===s.pl&&m.ov.length===s.ov.length&&m.ov.every((v,i)=>Math.abs(v-s.ov[i])<=0.12); };
const M=(id)=>{ const o=RAW(id); return o?MO(o):null; };
"""

# ---------------------------------------------------------------- 편집기별 도우미(HOST · REF · SVG · RAW · MO · IDS · PICK · UNDO · HEADB · HEAD · HND · PAT · SRVO · PRESAVE · HSEL · SLD)
SL = r"""await until(()=>window.NexaStudioLink&&NexaStudioLink.S&&NexaStudioLink.S.id==='zls'&&NexaStudioLink.S.deck&&document.body.dataset.ready==='1'&&window.NexaCmd&&NexaCmd.ready(),15000);
const S=window.NexaStudioLink.S; const ID='zls', SLD=true, HSEL='#tab-props';
const goS=async(n)=>{ if(S.cur!==n-1){ location.hash='#zls/'+n; await until(()=>S.cur===n-1,6000); await w(500);} return S.cur===n-1; };
const E=(id)=>(S.deck.slides[S.cur].elements||[]).find(e=>e.id===id); const D=(id)=>q('#host .rs-el[data-id="'+id+'"]');
const esc=async()=>{ if(document.activeElement&&/^(INPUT|TEXTAREA|SELECT)$/.test(document.activeElement.tagName)) document.activeElement.blur(); if(S.mode!=='edit'){ KD('e',{},document); await w(150);} KD('Escape',{},document); await w(120); KD('Escape',{},document); await w(120); };
const base=async(n)=>{ await closeAll(); await goS(n); await esc(); blur(); await w(80); };
const saved=async()=>{ await until(()=>!S.dirty,10000); await w(300); return !S.dirty; };
const pickEls=async(ids)=>{ const c=(id,ctrl)=>{ const d=q('#tab-props .ellist [data-sel="'+id+'"]'); if(d) d.dispatchEvent(new MouseEvent('click',{bubbles:true,cancelable:true,ctrlKey:!!ctrl})); return !!d; }; let ok=c(ids[0]); await w(250); for(const id of ids.slice(1)){ ok=c(id,true)&&ok; await w(250);} await w(250); return ok; };
const HOST=()=>q('#tab-props'); const REF=async()=>{ await w(60); }; const SVG=(id)=>D(id); const RAW=(id)=>E(id);
const MO=(e)=>{ const ln=e.type==='line'||e.type==='arrow'; return {dash:(ln?e.dash:e.strokeDash)||'-', s:e.arrowStart||null, e:e.arrowEnd||null, head:('head' in e)?e.head:'-', line:ln?true:(e.stroke?true:null)}; };
const IDS=()=>(S.deck.slides[S.cur].elements||[]).map(e=>e.id);
const PICK=async(id)=>{ await base(1); const ok=await pickEls([id]); blur(); return ok&&S.sel===id; };
const UNDO=async()=>{ q('#undoBtn').click(); await w(450); };
const HEADB=(v)=>q('#tab-props .seg[data-k="head"] button[data-v="'+v+'"]');
const HEAD=async(v)=>{ const b=HEADB(v); if(!b||b.disabled) return false; b.click(); await w(450); return true; };
const HND=(k)=>q('.hd[data-nxh="'+k+'"]');
const PAT=NexaShape.DASH_PAT;
const SRVO=async(id)=>{ const d=await SRV(ID); return ((d.slides[0]||{}).elements||[]).find(e=>e.id===id)||null; };
const PRESAVE=async()=>{ blur(); };
"""
PG = r"""await until(()=>window.NexaPageEditor&&document.body.dataset.ready==='1'&&q('.pg-obj[data-id="L1"]')&&q('.pg-obj[data-id="P1"]'),20000); await w(600);
const PE=window.NexaPageEditor, S=PE.S, ID='zlspg', SLD=false, HSEL='#sp-props';
const OB=(id)=>(S.deck.objects||[]).find(o=>o.id===id); const OE=(id)=>q('.pg-obj[data-id="'+id+'"]');
const saved=async()=>{ await until(()=>!S.dirty,10000); await w(300); return !S.dirty; };
const sideProps=async()=>{ const SD=PE.side(); if(SD&&SD.tab()!=='props'){ SD.showTab('props'); await w(300);} return !!q('#sp-props'); };
const ctxO=async(id)=>{ await closeAll(); const el=OE(id); el.scrollIntoView({block:'center'}); await w(250); const r=el.getBoundingClientRect(); el.dispatchEvent(new MouseEvent('contextmenu',{bubbles:true,cancelable:true,button:2,clientX:r.left+2,clientY:r.top+2})); await until(()=>q('.menu'),2000); return !!q('.menu'); };
const pickO=async(id)=>{ await ctxO(id); await closeAll(); await sideProps(); await w(300); blur(); return S.obj===id; };
const HOST=()=>q('#sp-props'); const REF=async()=>{ await sideProps(); await w(100); }; const SVG=(id)=>OE(id); const RAW=(id)=>OB(id);
const MO=(o)=>({dash:(o.line&&o.line.dash)||'-', s:o.arrowStart||null, e:o.arrowEnd||null, head:('head' in o)?o.head:'-', line:o.line===null?null:true});
const IDS=()=>(S.deck.objects||[]).map(o=>o.id);
const PICK=async(id)=>await pickO(id);
const UNDO=async()=>{ PE.undo(); await w(500); await sideProps(); };
const HEADB=(v)=>q('#sp-props button[data-ns="head"][data-v="'+v+'"]');
const HEAD=async(v)=>{ const b=HEADB(v); if(!b||b.disabled) return false; b.click(); await w(450); await REF(); return true; };
const HND=(k)=>{ const e=OE(S.obj); return e?e.querySelector('[data-nxh="'+k+'"]'):null; };
const PAT={solid:[],dash:[4,3],dot:[1,2],sysDot:[1,2],sysDash:[3,1],dashDot:[4,3,1,3],lgDash:[8,3],lgDashDot:[8,3,1,3],lgDashDotDot:[8,3,1,3,1,3]};
const SRVO=async(id)=>((await SRV(ID)).objects||[]).find(o=>o.id===id)||null;
const PRESAVE=async()=>{ blur(); };
"""
SH = r"""await until(()=>window.NexaSheet&&NexaSheet.S&&NexaSheet.S.deck&&document.body.dataset.ready==='1'&&window.NexaSheetSide&&q('#draws .drw[data-did="L1"]')&&q('#draws .drw[data-did="P1"]'),15000); await w(400);
const N=NexaSheet, X=N.x, S=N.S, ID='zlssh', SLD=false, HSEL='#sp-props';
const dr=(id)=>q('#draws .drw[data-did="'+id+'"]'); const DW=(id)=>(X.sheet().drawings||[]).find(d=>d.id===id);
const side=async()=>{ document.body.classList.remove('noside'); NexaSheetSide.showTab('props'); await w(250); NexaSheetSide.renderProps(true); await w(250); return !!q('#sp-props'); };
const tab0=async()=>{ if(S.ti!==0){ X.switchTab(0); await w(600);} return S.ti===0; };
const pickD=async(ids)=>{ await closeAll(); await tab0(); X.drawPick(ids[0]); for(const id of ids.slice(1)) X.drawPick(id,true); await w(200); await side(); blur(); return J([...(S.drawSel||[])].sort())===J(ids.slice().sort()); };
const unsel=async()=>{ S.drawSel=null; X.markDrawings(); await w(200); };
const saved=async()=>{ await until(()=>!S.dirty,10000); await w(300); return !S.dirty; };
const HOST=()=>q('#sp-props'); const REF=async()=>{ await side(); }; const SVG=(id)=>dr(id); const RAW=(id)=>DW(id);
const MO=(o)=>({dash:(o.line&&o.line.dash)||'-', s:o.arrowStart||null, e:o.arrowEnd||null, head:('head' in o)?o.head:'-', line:o.line===null?null:true});
const IDS=()=>(X.sheet().drawings||[]).map(d=>d.id);
const PICK=async(id)=>await pickD([id]);
const UNDO=async()=>{ blur(); document.dispatchEvent(new KeyboardEvent('keydown',{key:'z',code:'KeyZ',ctrlKey:true,bubbles:true,cancelable:true})); await w(500); await side(); };
const HEADB=(v)=>q('#sp-props button[data-ns="head"][data-v="'+v+'"]');
const HEAD=async(v)=>{ const b=HEADB(v); if(!b||b.disabled) return false; b.click(); await w(450); await REF(); return true; };
const HND=(k)=>q('#drawHandles [data-nxh="'+k+'"]');
const PAT={solid:[],dash:[4,3],dot:[1,2],sysDot:[1,2],sysDash:[3,1],dashDot:[4,3,1,3],lgDash:[8,3],lgDashDot:[8,3,1,3],lgDashDotDot:[8,3,1,3,1,3]};
const SRVO=async(id)=>(((await SRV(ID)).sheets[0]||{}).drawings||[]).find(d=>d.id===id)||null;
const PRESAVE=async()=>{ await unsel(); };
"""
ED_PRE = {"slide": SL + LS, "page": PG + LS, "sheet": SH + LS}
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


def P_(i):
    return f"""const ok=await PICK('{i}'); return ok||J({{pick:'{i}', ok}});"""


# ---------------------------------------------------------------- 세 편집기 같은 단계(편집기 도우미만 다르다)
DASH_LINE = r"""const r={dv:DV(), on0:DON(), bad:[]};
for(const d of DUI){ const ok=await NS('dash',d); const m=M('L1'), da=DA('L1'), on=DON(), want=d==='solid'?'-':d;
  if(!ok||m.dash!==want||J(on)!==J([d])||!PATOK(da,PAT[d])) r.bad.push({d,ok,dash:m.dash,on,da}); }
r.z=await NS('dash','solid'); r.end=M('L1').dash; r.da=DA('L1');
return (J(r.dv)===J(DUI)&&J(r.on0)===J(['solid'])&&!r.bad.length&&r.z&&r.end==='-'&&PATOK(r.da,[]))||J(r);"""

DASH_CLOSED = r"""const r={}; await PICK('D1'); r.d1on=DON(); r.d1=M('D1').dash; r.d1da=DA('D1');
await PICK('R1'); r.dv=DV(); r.on0=DON(); r.a=await NS('dash','lgDash'); r.m1=M('R1'); r.on1=DON(); r.da1=DA('R1');
r.b=await NS('dash','solid'); r.m2=M('R1'); r.da2=DA('R1');
r.c=await NS('dash','none'); r.m3=M('R1'); r.on3=DON(); await UNDO(); r.m4=M('R1'); r.on4=DON();
return (J(r.d1on)===J(['dot'])&&r.d1==='sysDot'&&PATOK(r.d1da,PAT.sysDot)&&J(r.dv)===J(['none',...DUI])&&J(r.on0)===J(['solid'])
 &&r.a&&r.m1.dash==='lgDash'&&J(r.on1)===J(['lgDash'])&&!!r.da1&&r.da1.length===2&&r.b&&r.m2.dash==='-'&&(r.da2===null||r.da2.length===0)
 &&r.c&&r.m3.line===null&&J(r.on3)===J(['none'])&&r.m4.line===true&&r.m4.dash==='-'&&J(r.on4)===J(['solid']))||J(r);"""

ARROWS = r"""const r={tv:AV('arrowEnd.type'), sv:AV('arrowEnd.size'), tvs:AV('arrowStart.type'), svs:AV('arrowStart.size'), bad:[]};
for(const t of ['triangle','arrow','stealth','diamond','oval']){ const ok=await NS('arrowEnd.type',t); const m=M('L1'), on=AON('arrowEnd.type');
  if(!ok||J(m.e)!==J(A(t,'med'))||m.s!==null||m.head!=='-'||J(on)!==J([t])||!MKOK('L1',[A(t,'med')])) r.bad.push({t,ok,m,on,mk:MK('L1')}); }
for(const s of ['sm','lg','med']){ const ok=await NS('arrowEnd.size',s); const m=M('L1'), on=AON('arrowEnd.size');
  if(!ok||J(m.e)!==J(A('oval',s))||J(on)!==J([s])||!MKOK('L1',[A('oval',s)])) r.bad.push({s,ok,m,on,mk:MK('L1')}); }
r.a=await NS('arrowStart.type','diamond'); r.b=await NS('arrowStart.size','sm'); r.m=M('L1'); r.mk=MK('L1'); r.son=AON('arrowStart.type'); r.ssz=AON('arrowStart.size');
const ok2=r.a&&r.b&&J(r.m.s)===J(A('diamond','sm'))&&J(r.m.e)===J(A('oval','med'))&&MKOK('L1',[A('diamond','sm'),A('oval','med')])&&J(r.son)===J(['diamond'])&&J(r.ssz)===J(['sm']);
r.c=await NS('arrowStart.type','none'); r.d=await NS('arrowEnd.type','none'); r.f=M('L1'); r.mk2=MK('L1');
return (J(r.tv)===J(AT)&&J(r.sv)===J(AS)&&J(r.tvs)===J(AT)&&J(r.svs)===J(AS)&&!r.bad.length&&ok2&&r.c&&r.d&&r.f.s===null&&r.f.e===null&&r.f.head==='-'&&MKOK('L1',[]))||J(r);"""

NONE_SIZE = r"""const r={sd0:ADIS('arrowStart.size'), ed0:ADIS('arrowEnd.size'), st0:ADIS('arrowStart.type'), son0:AON('arrowStart.type'), szon0:AON('arrowEnd.size')};
r.a=await NS('arrowEnd.size','lg'); r.m0=M('L1'); const bz=BTN('arrowEnd.size','lg'); if(bz) bz.click(); await w(300); r.m0b=M('L1');
r.b=await NS('arrowEnd.type','triangle'); r.ed1=ADIS('arrowEnd.size'); r.sd1=ADIS('arrowStart.size'); r.szon1=AON('arrowEnd.size');
r.c=await NS('arrowEnd.type','none'); r.ed2=ADIS('arrowEnd.size'); r.m2=M('L1');
await PICK('A1'); r.aon=[AON('arrowStart.type'),AON('arrowEnd.type'),AON('arrowEnd.size')]; r.ad=[ADIS('arrowStart.size'),ADIS('arrowEnd.size')];
return (J(r.sd0)===J(T3)&&J(r.ed0)===J(T3)&&J(r.st0)===J([false,false,false,false,false,false])&&J(r.son0)===J(['none'])&&J(r.szon0)===J([])&&r.a===false&&r.m0.e===null&&r.m0b.e===null
 &&r.b&&J(r.ed1)===J(F3)&&J(r.sd1)===J(T3)&&J(r.szon1)===J(['med'])&&r.c&&J(r.ed2)===J(T3)&&r.m2.e===null
 &&J(r.aon)===J([['none'],['triangle'],['lg']])&&J(r.ad)===J([T3,F3]))||J(r);"""

HEADMIX = r"""const HE=SLD?'end':'-'; const r={st:[]}; const rec=(k)=>{ const m=M('A1'); r.st.push([k,m.head,m.s,m.e]); return m; };
r.a=await NS('arrowStart.type','oval'); const m1=rec('s:oval'); r.mk1=MKOK('A1',[A('oval','med'),A('triangle','lg')]);
r.b=await HEAD('end'); const m2=rec('h:end');
r.c=await NS('arrowEnd.type','stealth'); const m3=rec('e:stealth'); r.mk3=MKOK('A1',[A('stealth','lg')]);
r.d=await HEAD('start'); const m4=rec('h:start'); r.mk4=MKOK('A1',[A('triangle','lg')]); r.on4=[AON('arrowStart.type'),AON('arrowEnd.type')];
r.f=await HEAD('end'); const m5=rec('h:end2');
await PICK('L1'); r.lnHead=!!HEADB('end');
const ok=r.a&&m1.head==='both'&&J(m1.s)===J(A('oval','med'))&&m1.e===null&&r.mk1&&r.b&&m2.head===HE&&m2.s===null&&m2.e===null
 &&r.c&&m3.head==='-'&&J(m3.e)===J(A('stealth','lg'))&&m3.s===null&&r.mk3&&r.d&&m4.head==='start'&&m4.e===null&&m4.s===null&&r.mk4&&J(r.on4)===J([['triangle'],['none']])
 &&r.f&&m5.head===HE&&m5.s===null&&m5.e===null&&r.lnHead===SLD;
return ok||J(r);"""

DRAG_PRE = r"""const ok=await PICK('C1'); window.__c0=J(RAW('C1')); return (ok&&!!HND('p1')&&!!HND('p2'))||J({ok,p1:!!HND('p1'),p2:!!HND('p2')});"""
DRAG_CDP = r"""const a=HND('p1'), b=HND('p2'); if(!a||!b) return '[]'; const A0=a.getBoundingClientRect(), B0=b.getBoundingClientRect();
return J(FULL(B0.left+B0.width/2,B0.top+B0.height/2,A0.left+A0.width/2-90,A0.top+A0.height/2));"""
DRAG_JS = r"""await w(500); const c0=JSON.parse(window.__c0||'null'); const x=RAW('C1'), m=M('C1'); const sv=SVG('C1'), ov=sv?sv.querySelector('ellipse'):null;
const R=sv?sv.getBoundingClientRect():null, O=ov?ov.getBoundingClientRect():null;
const r={m, left:!!R&&!!O&&(O.left+O.width/2)<(R.left+R.width/2), geo:SLD?[x.x1,x.x2]:[x.x,x.w,!!x.flip], moved:J(x)!==J(c0), n:MK('C1')};
await UNDO(); r.back=J(RAW('C1'))===J(c0);
const want=SLD?(m.s===null&&J(m.e)===J(A('oval','lg'))&&x.x2<x.x1):(J(m.s)===J(A('oval','lg'))&&m.e===null);
return (r.moved&&want&&r.left&&MKOK('C1',[A('oval','lg')])&&r.back)||J(r);"""

LOCKED = r"""const m0=J(RAW('LK')); const r={dd:DB().map(b=>b.disabled), ad:ALLB().map(b=>b.disabled), on:DON(), aon:[AON('arrowEnd.type'),AON('arrowEnd.size')], cmd:[CMDL('lineDash'),CMDL('arrowHeads')]};
const b=BTN('dash','solid'); if(b) b.click(); await w(400); const b2=BTN('arrowEnd.type','none'); if(b2) b2.click(); await w(400); r.same=J(RAW('LK'))===m0;
return (r.dd.length===8&&r.dd.every(Boolean)&&r.ad.length===18&&r.ad.every(Boolean)&&J(r.on)===J(['dash'])&&J(r.aon)===J([['stealth'],['lg']])&&J(r.cmd)===J(['off','off'])&&r.same)||J(r);"""
LOCKED_PRE = r"""const ok=await PICK('LK'); return (ok&&RAW('LK').locked===true)||J({ok, lk:RAW('LK')&&RAW('LK').locked});"""

COPY_PRE = r"""const ok=await PICK('P1'); window.__ids0=J(IDS()); return ok||J({ok});"""
COPY = r"""const ids0=JSON.parse(window.__ids0); blur(); const dt=new DataTransfer(); CE('copy',dt,document.body); await w(500); CE('paste',dt,document.body); await w(900);
const nw=IDS().filter(i=>!ids0.includes(i)); const r={nw, m:nw.length?M(nw[0]):null, o:M('P1')}; r.mk=nw.length?MKOK(nw[0],[A('diamond','sm'),A('arrow','lg')]):false; r.da=nw.length?DA(nw[0]):null;
await UNDO(); r.back=J(IDS())===J(ids0);
return (nw.length===1&&!!r.m&&r.m.dash==='lgDash'&&J(r.m.s)===J(A('diamond','sm'))&&J(r.m.e)===J(A('arrow','lg'))&&r.mk&&PATOK(r.da,PAT.lgDash)&&J(r.o)===J(r.m)&&r.back)||J(r);"""

CMDF = r"""await until(()=>pal(),2000); await w(300); const L=palLabs(); const r={L:L.slice(0,8), labs:[CMDLAB('lineDash'),CMDLAB('arrowHeads')], l1:[CMDL('lineDash'),CMDL('arrowHeads')]}; await closeAll();
await PICK('L1'); r.run1=CMDRUN('lineDash'); await w(600); r.f1=FOC(HSEL+' .nx-dash button'); blur();
await PICK('L1'); r.run2=CMDRUN('arrowHeads'); await w(600); r.f2=FOC(HSEL+' .nx-arrow button'); blur();
await PICK('R1'); r.r1=[CMDL('lineDash'),CMDL('arrowHeads')]; await PICK('LK'); r.lk=[CMDL('lineDash'),CMDL('arrowHeads')];
return (L.includes('선 모양…')&&J(r.labs)===J(['선 모양…','화살촉…'])&&J(r.l1)===J(['on','on'])&&r.run1&&r.f1&&r.run2&&r.f2&&J(r.r1)===J(['on','off'])&&J(r.lk)===J(['off','off']))||J(r);"""

BACK = r"""const NB=(s)=>{const o=JSON.parse(s); for(const k of ['x','y','w','h']) delete o[k]; return J(o);}; const r={}; await PICK('L1'); const l0=J(RAW('L1')); r.a=await NS('dash','lgDash'); r.b=await NS('arrowEnd.type','triangle'); r.c=await NS('arrowEnd.size','lg'); r.m1=M('L1');
r.d=await NS('arrowEnd.type','none'); r.e=await NS('dash','solid'); r.l1=J(RAW('L1'))===l0;
await PICK('A2'); const a0=J(RAW('A2')); r.f=await NS('arrowEnd.size','med'); r.m2=M('A2'); r.g=await NS('arrowEnd.size','lg'); r.ra1=J(RAW('A2')); r.a0=a0; r.a1=NB(r.ra1)===NB(a0);
r.h=await NS('arrowStart.type','triangle'); r.m3=M('A2'); r.i=await NS('arrowStart.size','lg'); r.m4=M('A2'); r.on4=AON('arrowStart.type'); r.j=await NS('arrowStart.type','none'); r.ra2=J(RAW('A2')); r.a2=NB(r.ra2)===NB(a0);
return (r.a&&r.b&&r.c&&r.m1.dash==='lgDash'&&J(r.m1.e)===J(A('triangle','lg'))&&r.d&&r.e&&r.l1
 &&r.f&&J(r.m2.e)===J(A('triangle','med'))&&r.m2.head==='-'&&r.g&&r.a1&&r.h&&J(r.m3.s)===J(A('triangle','med'))&&r.m3.head==='both'&&r.i&&r.m4.s===null&&r.m4.head==='both'&&J(r.on4)===J(['triangle'])&&r.j&&r.a2)||J(r);"""

UNDO1 = r"""const l0=J(RAW('L1')); const r={}; r.a=await NS('dash','dashDot'); r.b=await NS('arrowEnd.type','stealth'); r.m=M('L1');
await UNDO(); r.u1=M('L1'); await UNDO(); r.u2=J(RAW('L1'))===l0; r.u2m=M('L1');
return (r.a&&r.b&&r.m.dash==='dashDot'&&J(r.m.e)===J(A('stealth','med'))&&r.u1.dash==='dashDot'&&r.u1.e===null&&r.u2)||J(r);"""

SAVE = r"""const r={}; r.a=await NS('dash','lgDashDotDot'); r.b=await NS('arrowStart.type','stealth'); r.c=await NS('arrowEnd.type','diamond'); r.d=await NS('arrowEnd.size','lg');
await PRESAVE(); await saved(); const o=await SRVO('L1'); r.srv=o?MO(o):null; r.dirty=S.dirty;
return (r.a&&r.b&&r.c&&r.d&&!!r.srv&&r.srv.dash==='lgDashDotDot'&&J(r.srv.s)===J(A('stealth','med'))&&J(r.srv.e)===J(A('diamond','lg'))&&!r.dirty)||J(r);"""

RELOAD = r"""const W2=[A('stealth','med'),A('diamond','lg')]; const r={m:M('L1'), on:DON(), aon:[AON('arrowStart.type'),AON('arrowStart.size'),AON('arrowEnd.type'),AON('arrowEnd.size')], da:DA('L1'), mk:MKOK('L1',W2), p1:M('P1'), lk:M('LK')};
return (r.m.dash==='lgDashDotDot'&&J(r.m.s)===J(W2[0])&&J(r.m.e)===J(W2[1])&&J(r.on)===J(['lgDashDotDot'])&&J(r.aon)===J([['stealth'],['med'],['diamond'],['lg']])&&PATOK(r.da,PAT.lgDashDotDot)&&r.mk
 &&r.p1.dash==='lgDash'&&J(r.p1.s)===J(A('diamond','sm'))&&J(r.p1.e)===J(A('arrow','lg'))&&r.lk.dash==='dash'&&J(r.lk.e)===J(A('stealth','lg')))||J(r);"""

DRAG_NOTE = {
    "slide": "슬라이드 = 끝점 좌표(x1 · y1 · x2 · y2)를 따로 가져 두 끝이 바뀌지 않는다 → arrowEnd {oval, lg} 그대로 · x2 < x1 · 원 촉이 왼쪽(끈 끝)",
    "page": "페이지 = lineRect swap → lineAfter · NexaShape.swapEnds → arrowStart {oval, lg} · arrowEnd 없음 · 원 촉이 왼쪽(끈 끝)",
    "sheet": "시트 = lineRect swap → arrowStart {oval, lg} · arrowEnd 없음 · 원 촉이 왼쪽(끈 끝) "
             "[주의: 지금 코드 sheet.js commit(끝점 끌기)은 lineAfter 결과에서 flip · head 만 옮겨 화살촉이 따라가지 않는다 - 이 단계는 그 결함을 잡는다]",
}


def ed_steps(a):
    nm = ED_NAME[a]
    dn = "dash" if a == "slide" else "line.dash"
    cd = "strokeDash" if a == "slide" else "line.dash"
    none_ = "stroke 없음" if a == "slide" else "line null"
    none_on = "'없음' 켜짐(세 편집기 같음)"
    head = ".seg[data-k=head](슬라이드 고유 칸)" if a == "slide" else "button[data-ns=head](공용 칸)"
    hend = "head 'end'(슬라이드 setHead 는 키를 적는다)" if a == "slide" else "head 키 없음(공용 apply head - end = 기본)"
    return [
        step(a, f"①-1 선 L1 고름 → 선 모양 단추 8칸(.nx-dash > button[data-ns=dash] - 실선 · 파선 · 점선 · 짧은 파선 · 파선-점선 · 긴 파선 · 긴 파선-점선 · 긴 파선-점선-점선 · sysDot 칸 없음) · 처음 켜짐 실선 → "
                f"하나씩 누름 → {dn} · 켜짐 그 단추 하나(.on + aria-pressed) · 화면 stroke-dasharray = 굵기 × 무늬 → 실선 = {dn} 키 삭제 · 무늬 없음",
             DASH_LINE, pre=P_("L1")),
        step(a, f"①-2 D1(sysDot) → '점선' 단추가 켜짐(코드) · 무늬 sysDot / 닫힌 도형 R1 → 9칸(없음 + 8) · 긴 파선 → {cd} lgDash · 무늬 둘 → 실선 → 키 삭제 → 없음 → {none_} · {none_on} → 실행 취소 → 선 있음 · 실선 켜짐",
             DASH_CLOSED, pre=r"""return true;"""),
        step(a, "② L1 화살촉 칸(.nx-arrow - 끝마다 종류 6 · 크기 3) → 끝 종류 삼각형 · 열린 화살표 · 스텔스 · 마름모 · 원 → arrowEnd {type, med} · 켜짐 · 화면 촉(polygon 3점 / polyline / polygon 4점 / polygon 4점 / ellipse) · head 키 없음 → "
                "크기 작게 · 크게 · 보통 → ellipse rx = 굵기 × 1 · 2.5 · 1.5 → 시작 마름모 · 작게 → arrowStart {diamond, sm} · 촉 둘 → 시작 · 끝 없음 → 키 삭제 · 촉 없음",
             ARROWS, pre=P_("L1")),
        step(a, "③ 종류 없음이면 크기 단추 꺼짐 - L1(화살촉 없음) 시작 · 끝 크기 3개 모두 disabled · 켜진 크기 없음 · 꺼진 크기 단추를 눌러도 그대로 → 끝 삼각형 → 끝 크기 켜짐(보통 켜짐) · 시작 크기는 꺼진 채 → 없음 → 다시 꺼짐 / "
                "화살표 A1(head 없음) = 시작 없음 · 끝 삼각형 · 크게(옛 꼴) 켜짐 · 시작 크기만 꺼짐",
             NONE_SIZE, pre=P_("L1")),
        step(a, f"④ 머리 칸 {head} 과 화살촉 - A1 시작 원 → arrowStart {{oval, med}} · head both · 촉 원 + 삼각 / 머리 '끝' → 어긋난 시작 원 지움 · {hend} / 끝 스텔스 → arrowEnd {{stealth, lg}}(크기는 옛 꼴 lg 를 이음) · head 키 없음 / "
                f"머리 '시작' → 어긋난 끝 스텔스 지움 · head start · 촉 = 시작 삼각 / 머리 '끝' → 처음 꼴 · " + ("선 L1 에도 슬라이드 머리 칸이 있다" if a == "slide" else "선 L1 에는 머리 칸이 없다"),
             HEADMIX, pre=P_("A1")),
        step(a, f"⑤ C1(끝 원 · 크게) 끝점 손잡이 p2 를 실제로 끌어 시작(p1) 왼쪽 90px 로 → {DRAG_NOTE[a]} → 실행 취소 → 처음 그대로",
             DRAG_JS, pre=DRAG_PRE, cdpjs=DRAG_CDP),
        step(a, "⑥ 잠긴 LK(파선 · 끝 스텔스 크게) → 선 모양 8 · 화살촉 18 단추 모두 disabled · 켜짐 표시 남음(파선 · 스텔스 · 크게) · 눌러도 LK 그대로 · 기능 찾기 lineDash · arrowHeads 꺼짐",
             LOCKED, pre=LOCKED_PRE),
        step(a, "⑦ P1(긴 파선 · 시작 마름모 작게 · 끝 열린 화살표 크게) 복사 → 붙여넣기(합성 ClipboardEvent) → 새 개체 하나 · 선 모양 · arrowStart · arrowEnd 같음 · 화면 무늬 · 촉 같음 → 실행 취소 → 개체 수 원래",
             COPY, pre=COPY_PRE),
        step(a, "⑧ L1 고른 채 실제 Alt+Q '선 모양' → '선 모양…' 보임 · id lineDash '선 모양…' · arrowHeads '화살촉…' 둘 다 켜짐 → Esc · lineDash 실행 → 속성 탭 .nx-dash 단추에 초점 · arrowHeads 실행 → .nx-arrow 단추에 초점 / "
                "닫힌 도형 R1 = lineDash 만 켜짐 · 잠긴 LK = 둘 다 꺼짐",
             CMDF, pre=P_("L1"), cdp=PAL_DASH),
        step(a, "⑨ 되돌리면 키 삭제 - L1 긴 파선 + 끝 삼각 크게 → 끝 없음 · 실선 → L1 JSON 처음과 같음 / 화살표 A2 끝 크기 보통 → arrowEnd {triangle, med} · 다시 크게(옛 꼴) → 키 삭제 · JSON 처음과 같음 / "
                "시작 삼각형 → arrowStart {triangle, med} · head both → 크게 → 옛 꼴(head both)이라 arrowStart 키 삭제 · 시작 삼각형 켜짐 → 시작 없음 → head 도 지워져 JSON 처음과 같음(슬라이드 선 상자 x · y · w · h 는 고칠 때 붙는 기존 꼴이라 빼고 비교)",
             BACK, pre=r"""return true;"""),
        step(a, "⑩ L1 파선-점선 → 끝 스텔스 → 실행 취소 한 번 = 화살촉만 되돌림(선 모양 남음) · 한 번 더 = 처음 JSON",
             UNDO1, pre=P_("L1")),
        step(a, f"⑪-1 L1 긴 파선-점선-점선 · 시작 스텔스 · 끝 마름모 크게 → 저장 → /api/deck/{{id}} L1 {dn} · arrowStart · arrowEnd 같음 · dirty 없음".replace("{id}", {"slide": "zls", "page": "zlspg", "sheet": "zlssh"}[a]),
             SAVE, pre=P_("L1")),
    ]


def ed_reload(a):
    s = [step(a, "⑪-2 다시 열기 → L1 선 모양 · 화살촉 그대로 · 켜짐(긴 파선-점선-점선 · 시작 스텔스 · 보통 · 끝 마름모 · 크게) · 화면 무늬 · 촉 · P1 · LK 도 그대로",
              RELOAD, pre=P_("L1"))]
    if a == "sheet":
        s.append(step(a, "  (정리) 도형 고름 풂", r"""await unsel(); await closeAll(); return true;"""))
    return s


# ---------------------------------------------------------------- 준비 · 정리(허브 = 슬라이드 편집기 tbltest)
MKPG = r"""const mkPage=async()=>{ const tp=await (await fetch('/api/deck/zzcmpage',{cache:'no-store'})).json(); delete tp.version; const pg={...(tp.page||{}),header:{blocks:[]},footer:{blocks:[]},number:{show:false,pos:'footer-center'},first:null}; delete pg.even;
 const d={...tp,id:'zlspg',title:'선 모양 · 화살촉 시험 페이지',blocks:__PB__,objects:__PO__,page:pg}; delete d.comments; return d; };
const putD=async(id,d)=>(await fetch('/api/deck/'+id+'?force=1',{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)})).status;
""".replace("__PB__", json.dumps(PBLOCKS, ensure_ascii=False)).replace("__PO__", json.dumps(POBJS, ensure_ascii=False))
MAKE = MKPG + r"""if(localStorage.getItem('lsTest:last')===null){ const v=localStorage.getItem('nexa-last-colors'); localStorage.setItem('lsTest:last', v===null?'-none-':v); }
const gone=LSCLR(); const r={gone, a:await putD('zls',__SD__), b:await putD('zlspg',await mkPage()), c:await putD('zlssh',__HD__)};
return (r.a===200&&r.b===200&&r.c===200&&!LSLEFT().length&&localStorage.getItem('lsTest:last')!==null)||J(r);""".replace(
    "__SD__", json.dumps(SLIDE, ensure_ascii=False)).replace("__HD__", json.dumps(SHEETD, ensure_ascii=False))
CLEAN = r"""const del=async(id)=>{ const r=await fetch('/api/decks',{method:'POST',headers:{'Content-Type':'application/json'},body:J({action:'delete',id})}); let j=null; try{ j=await r.json(); }catch(e){} return !!(j&&j.ok); };
const r={del:[await del('zls'), await del('zlspg'), await del('zlssh')]}; r.gone=LSCLR();
const v=localStorage.getItem('lsTest:last'); if(v!==null){ if(v==='-none-') localStorage.removeItem('nexa-last-colors'); else localStorage.setItem('nexa-last-colors',v); } r.restored=v!==null;
for(const k of Object.keys(localStorage).filter(k=>k.indexOf('lsTest:')===0)) localStorage.removeItem(k); r.lst=Object.keys(localStorage).filter(k=>k.indexOf('lsTest:')===0);
const lst=await (await fetch('/api/decks',{cache:'no-store'})).text(); r.left=['zls','zlspg','zlssh'].filter(id=>lst.includes('"'+id+'"')); r.ls=LSLEFT();
return (r.del.every(Boolean)&&r.restored&&!r.left.length&&!r.ls.length&&!r.lst.length)||J(r);"""


def build():
    pages = [{"url": "/studio/#tbltest/1", "wait": 2500, "steps": [bare("준비 - localStorage nexa-sizelock:* · nexa-alignTo:* · nexa-guides 지우기 · '마지막 선 모양'(nexa-last-colors) 처음 값 lsTest:last 에 · 시험 덱 셋 PUT(zls 슬라이드 · zlspg 페이지 · zlssh 시트 - L1 · A1 · A2 · R1 · D1 · LK · C1 · P1)", MAKE)]},
             {"url": "/studio/?ls=1#zls/1", "wait": 3000, "steps": ed_steps("slide")},
             {"url": "/studio/?ls=2#zls/1", "wait": 3000, "steps": ed_reload("slide")},
             {"url": "/studio/page.html?deck=zlspg&ls=1", "wait": 3000, "steps": ed_steps("page")},
             {"url": "/studio/page.html?deck=zlspg&ls=2", "wait": 3000, "steps": ed_reload("page")},
             {"url": "/studio/sheet.html?deck=zlssh&ls=1", "wait": 3000, "steps": ed_steps("sheet")},
             {"url": "/studio/sheet.html?deck=zlssh&ls=2", "wait": 3000, "steps": ed_reload("sheet")},
             {"url": "/studio/?h=2#tbltest/1", "wait": 2500, "steps": [bare("정리 - 덱 셋 지우기(휴지통) · localStorage 세 갈래 지우기 · nexa-last-colors 되돌림 · lsTest:* 없음 · /api/decks 목록에 없음", CLEAN)]}]
    return {"base": "http://127.0.0.1:5667", "timeout": 1500, "pages": pages}


if __name__ == "__main__":
    out = Path(sys.argv[sys.argv.index("--out") + 1]) if "--out" in sys.argv else SC / "linestyle_test.json"
    doc = build()
    out.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print("ok", out.name, sum(len(p["steps"]) for p in doc["pages"]), "단계")
