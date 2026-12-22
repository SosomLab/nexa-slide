# 시트 범위 찾기(Excel Range Finder - 0.26.44 · 개발 698b6e8) · F4 보완(0.26.45 · 26949b7) → studio/tests/scenarios/rangefind_test.json
#   범위 찾기: 수식 편집 중 참조 색 상자의 변 띠(data-rfe t·r·b·l)를 끌면 같은 크기로 옮기고(sheetpoint rfMove) · 모서리(data-rfc nw·ne·sw·se)를 끌면 크기(rfSize)
#     sheet.js startRangeFinder - 누른 점 아래 칸(from)에서 지금 칸까지의 이동량 · 초점 그대로(preventDefault) · point 끝 · Esc = 끌기만 취소(원래 글 · 캐럿) · 놓으면 편집 계속
#   F4: 고른 글에 걸친 참조 모두를 첫 참조의 다음 단계로 · 바뀐 구간을 다시 고름 · 캐럿이 참조 앞 · 안 · 뒤에 닿으면 그 참조 · 범위는 두 끝 함께 · 단축키 창(F1)에 '수식 편집' 줄
#   1 C5 '=MATCH(B5,J6:J19,0)' F2 → J6:J19 오른쪽 변을 한 칸 오른쪽으로 = K6:K19   2 이어 오른쪽 아래 모서리를 24행으로 = K6:K24
#   3 B5 아래 변을 한 칸 왼쪽 아래로 = A6 · 이어 모서리로 C7 까지 = A6:C7   4 끄는 중 Esc = 원래 글 · 편집 유지 · 놓아도 그대로 · Esc 한 번 더 = 편집 취소
#   5 입력줄(#fxIn)에서 1 ~ 3 같은 순서 = 두 입력칸 같은 글 · 초점 #fxIn   6 탭 Z(틀 고정 B2 · 배율 150)에서 1 · 2 → 끝에 배율 100% 로(탭 zoom 필드 지움)
#   7 캐럿을 참조 J6:J19 뒤에 두고 상자 안쪽 칸 J12 누름 = 상자 본체는 지나가 point 바꾸기(0.26.43) '=MATCH(B5,J12,0)'
#   8 F4 - E2 '=A1+B2' 전체 고름 · 4번 / 캐럿 끝 4번 / 캐럿 A1 뒤 1번 · E3 '=SUM(A1:B2)' 캐럿 B2 뒤 4번(두 끝 함께) · F1 단축키 창 '수식 편집' 줄
# 키 · 마우스 · 글자는 모두 CDP 실제 입력. 손잡이 좌표 = 그 손잡이 요소의 getBoundingClientRect 위 점 가운데 elementFromPoint 가 그 손잡이인 점(끝내 가려지면 hits 에 가린 요소)
#   옮길 칸 = 누른 점 아래 칸(앱 cellAt 과 같게 #refMarks · #editor · #acBox 를 건너뛴 elementsFromPoint 첫 요소의 td) + 이동량 · 그 칸 가운데로 끌기(hits 에 from · to · 아래 칸 판정)
# 단계 묶음마다 pre 에서 RESET(도움말 닫기 · 편집 끝 · 그 탭으로 · 칸 값 처음으로 · 스크롤 처음 · 칸 고름) - 앞 묶음에 기대지 않는다. 확정하지 않는 묶음은 끝에 Esc 정리
# 덤프 D() = 편집기 값(ed) · 입력줄 값(fx) · ss · se · activeElement(ae) · 참조 상자 수(rf · pins) · rfOn · 끄는 중(drag) · S.edit · point(pt) · 탭(ti) · 배율(z) · 틀 고정(fz) · 칸 값 바뀜(chg) · hits · fxc
# 덱 = zrangefind(이 시나리오 전용) - 탭 R: A1 1 · B2 2 · B5 5 · J6~J19 · C5 '=MATCH(B5,J6:J19,0)' · E2 '=A1+B2' · E3 '=SUM(A1:B2)' · 열 D~I 40px(J~L 이 화면 안)
#   탭 Z: 틀 고정 B2 · 배율 150 · 같은 B5 · J6~J19 · C5 · 열 A · C 40px · D~I 8px(150% 에서 K · L 이 요청 목록에 가리지 않게) · 행 6~24 16px(150% 에서도 24행 · L 열이 화면 안). 끝에 지운다.
# 알려진 한계(판정에 넣지 않음): 끄는 중 머리글 위는 무시 · 자동 스크롤 없음 · 틀 고정 경계에서 손잡이가 잘려 보일 수 있음 · 다른 탭 참조 · 이름 · 구조적 참조는 상자 없음
# 쪽: P0 덱 만들기 → P1 단계 1 ~ 8 → P2 정리
#   python mk_rangefind.py [--out <json>]
import json
import sys
from pathlib import Path

SC = Path(__file__).resolve().parents[4] / "studio" / "tests" / "scenarios"
out = Path(sys.argv[sys.argv.index("--out") + 1]) if "--out" in sys.argv else SC / "rangefind_test.json"

ID = "zrangefind"
F0 = "=MATCH(B5,J6:J19,0)"
J_CELLS = {f"J{i}": i - 5 for i in range(6, 20)}
R_CELLS = {"A1": 1, "B2": 2, "B5": 5, **J_CELLS, "C5": {"f": F0}, "E2": {"f": "=A1+B2"}, "E3": {"f": "=SUM(A1:B2)"}}
Z_CELLS = {"B5": 5, **J_CELLS, "C5": {"f": F0}}
DECK = {"id": ID, "title": "범위 찾기", "kind": "sheet", "slides": [], "sheets": [
    {"id": "t01", "name": "R", "cells": R_CELLS, "cols": {c: 40 for c in "DEFGHI"}},
    {"id": "t02", "name": "Z", "cells": Z_CELLS, "cols": {**{c: 40 for c in "AC"}, **{c: 8 for c in "DEFGHI"}}, "rows": {str(r): 16 for r in range(6, 25)}, "freeze": "B2", "zoom": 150},
]}

MAKE = r"""const put=async(id,d)=>(await fetch('/api/deck/'+id+'?force=1',{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)})).status;
const a=await put('__ID__',__DECK__);
localStorage.removeItem('sheetZoom-__ID__');
return a===200||'put '+a;""".replace("__DECK__", json.dumps(DECK, ensure_ascii=False)).replace("__ID__", ID)

# 공용 - 모든 시트 단계(pre · cdpJs · js) 앞에 붙인다. RAWS = 탭마다 덱 그대로의 칸(되돌리기용) · FLAT = 비교용(수식은 f · 값은 v)
PRE = r"""const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s); const qa=(s)=>[...document.querySelectorAll(s)]; const J=(o)=>JSON.stringify(o);
await until(()=>window.NexaSheet&&NexaSheet.S&&NexaSheet.S.deck&&q('#fxIn')&&q('#editor')&&document.body.dataset.ready==='1',15000);
const N=NexaSheet, X=N.x, S=N.S, ED=()=>X.ED(), fx=()=>q('#fxIn'), RAWS=__RAWS__, F0=__F0__;
const FLAT=(cs)=>{const o={}; for(const k of Object.keys(cs).sort()){ const v=cs[k]; o[k]=(v&&typeof v==='object')?(v.f||v.v):v; } return J(o);};
const ae=()=>{const a=document.activeElement; return a?(a.id||a.tagName):null;};
const EL=()=>document.activeElement===fx()?fx():ED();
const RF=()=>qa('#gridIn .rf:not(.pq-x)').map(e=>e.dataset.pin);
const CV=(ti,k)=>{const c=S.deck.sheets[ti].cells[k]; return c===undefined?null:(c&&typeof c==='object'?{f:c.f||null,v:c.v===undefined?null:c.v}:{f:null,v:c});};
const D=()=>{const el=EL(), p=S.edit&&S.edit.point, rm=q('#refMarks'); return {ed:ED().value, fx:fx().value, ss:el.selectionStart, se:el.selectionEnd, ae:ae(), rf:RF().length, pins:RF(), rfOn:!!rm&&rm.classList.contains('rfOn'), drag:document.body.classList.contains('rfDrag'), edit:S.edit?{r:S.edit.r,c:S.edit.c,mode:S.edit.mode}:null, pt:p?{s:p.s,e:p.e,kind:p.kind}:null, ti:S.ti, z:N.zoom(), fz:X.sheet().freeze||null, cur:[S.cur.r,S.cur.c], c5:CV(S.ti,'C5'), chg:FLAT(X.sheet().cells)!==FLAT(RAWS[S.ti]), hits:window.__hits||null, fxc:window.__fxc||null};};
const LIVE=(r,c,k,f0,v,cc,aw,pins,x)=>{const d=D(), g=CV(d.ti,k); return (!!d.edit&&d.edit.r===r&&d.edit.c===c&&d.ed===v&&d.fx===v&&d.ss===cc&&d.se===cc&&d.ae===aw&&!d.drag&&d.rfOn&&!d.pt&&pins.every(p=>d.pins.includes(p))&&!!g&&g.f===f0&&(x?!!x(d):true))||J({want:v,caret:cc,pinsWant:pins,...d});};
const td=(r,c)=>q('#grid td[data-r="'+r+'"][data-c="'+c+'"]');
const RESET=async(ti,r,c)=>{ if(window.NexaKeys&&NexaKeys.isOpen()) NexaKeys.close(); if(document.activeElement===fx()) fx().blur(); await w(60); if(S.edit) X.endEdit(false); await w(60);
 if(S.ti!==ti){ X.switchTab(ti); await until(()=>S.ti===ti,3000); await w(400); }
 const RAW=RAWS[ti]; if(FLAT(X.sheet().cells)!==FLAT(RAW)){ X.mutate(()=>{ const cs=X.sheet().cells; for(const k of Object.keys(cs)) if(!(k in RAW)) delete cs[k]; for(const [k,v] of Object.entries(RAW)) if(FLAT({[k]:cs[k]})!==FLAT({[k]:v})) cs[k]=JSON.parse(J(v)); }); await w(250); }
 const gw=q('#gridWrap'); if(gw){ gw.scrollTo(0,0); await w(150); }
 X.selectCell(r,c); X.focusGrid(); await w(150); window.__hits=[]; window.__fxc=null; window.__lastXY=null; return true; };
const MS=(type,x,y,o)=>({method:'Input.dispatchMouseEvent',params:{type,x:Math.round(x),y:Math.round(y),...(o||{})}});
const SAME=(h,e)=>{ if(!h) return false; if(h.closest&&h.closest('[data-rzc],[data-rzr]')) return false; if(h===e||e.contains(h)) return true; const t=h.closest&&h.closest('td[data-r]'); return !!t&&t.tagName===e.tagName&&t.dataset.r===e.dataset.r&&t.dataset.c===e.dataset.c; };
const PT=(e)=>{ if(!e) return {x:1,y:1,hit:'none'}; const b=e.getBoundingClientRect(); for(const [fx_,fy] of [[.5,.5],[.3,.5],[.7,.5],[.5,.3],[.5,.7],[.15,.25],[.8,.8]]){ const x=b.left+b.width*fx_, y=b.top+b.height*fy; if(SAME(document.elementFromPoint(x,y),e)) return {x,y,hit:'ok'}; } const x=b.left+b.width/2, y=b.top+b.height/2, h=document.elementFromPoint(x,y); return {x,y,hit:'covered:'+(h?(h.id||String(h.className)||h.tagName):'null')}; };
const MP=(e)=>{const p=PT(e); (window.__hits=window.__hits||[]).push(p.hit); return p;};
const CLICK=(e)=>{const p=MP(e); return [MS('mouseMoved',p.x,p.y),MS('mousePressed',p.x,p.y,{button:'left',buttons:1,clickCount:1}),{...MS('mouseReleased',p.x,p.y,{button:'left',buttons:0,clickCount:1}),wait:400}];};
const TX=(el,k)=>{const cs=getComputedStyle(el), b=el.getBoundingClientRect(), cv=document.createElement('canvas').getContext('2d'); cv.font=cs.fontStyle+' '+cs.fontWeight+' '+cs.fontSize+' '+cs.fontFamily;
 const lh=parseFloat(cs.lineHeight)||17, x0=b.left+el.clientLeft+parseFloat(cs.paddingLeft)-el.scrollLeft, y=el.tagName==='TEXTAREA'?b.top+el.clientTop+parseFloat(cs.paddingTop)+lh/2:b.top+b.height/2;
 return {x:x0+cv.measureText(el.value.slice(0,k)).width, y, x0, font:cv.font};};
const CLK=(x,y,n)=>{ const ev=[MS('mouseMoved',x,y)]; for(let i=1;i<=(n||1);i++){ ev.push(MS('mousePressed',x,y,{button:'left',buttons:1,clickCount:i})); ev.push({...MS('mouseReleased',x,y,{button:'left',buttons:0,clickCount:i}),wait:i===(n||1)?400:60}); } return ev; };
const TXHIT=(el,k,x,y)=>{const h=document.elementFromPoint(x,y); window.__fxc={k,x:Math.round(x),y:Math.round(y),hit:h?(h.id||h.tagName):null,ae:ae(),val:el.value};};
const UNDER=(x,y)=>{ for(const h of document.elementsFromPoint(x,y)){ if(h.closest('#refMarks,#editor,#acBox')) continue; const t=h.closest('td[data-r]'); return t?{r:+t.dataset.r,c:+t.dataset.c}:{none:h.id||String(h.className)||h.tagName}; } return null; };
const RFH=(pin,sel)=>{ const L=qa('#gridIn .rf[data-pin="'+pin+'"] '+sel);
 for(const e of L){ const b=e.getBoundingClientRect(), hz=b.width>=b.height; for(const f of [.5,.35,.65,.2,.8]){ const x=hz?b.left+b.width*f:b.left+b.width/2, y=hz?b.top+b.height/2:b.top+b.height*f; if(document.elementFromPoint(x,y)===e) return {x,y,hit:'ok'}; } }
 const e=L[0]; if(!e) return {x:1,y:1,hit:'none:'+pin+' '+sel}; const b=e.getBoundingClientRect(), x=b.left+b.width/2, y=b.top+b.height/2, h=document.elementFromPoint(x,y); return {x,y,hit:'covered:'+(h?(h.id||String(h.className)||h.tagName):'null')}; };
const GO=(h,r,c,hold,from)=>{ const t=td(r,c); let x=1,y=1,u=null; if(t){ const b=t.getBoundingClientRect(), g=q('#gridWrap'), gb=g?g.getBoundingClientRect():null, L=gb?Math.max(b.left,gb.left+g.clientLeft):b.left, R2=gb?Math.min(b.right,gb.left+g.clientLeft+g.clientWidth):b.right, T=gb?Math.max(b.top,gb.top+g.clientTop):b.top, B=gb?Math.min(b.bottom,gb.top+g.clientTop+g.clientHeight):b.bottom; x=(L+R2)/2; y=(T+B)/2; u=UNDER(x,y); }
 (window.__hits=window.__hits||[]).push({h:h.hit,from:from||null,to:[r,c],under:u,ok:!!u&&u.r===r&&u.c===c}); window.__lastXY={x,y};
 const ev=[MS('mouseMoved',h.x,h.y),{...MS('mousePressed',h.x,h.y,{button:'left',buttons:1,clickCount:1}),wait:200},{...MS('mouseMoved',x-1,y,{button:'left',buttons:1}),wait:120},{...MS('mouseMoved',x,y,{button:'left',buttons:1}),wait:300}];
 if(!hold) ev.push({...MS('mouseReleased',x,y,{button:'left',buttons:0,clickCount:1}),wait:400}); return ev; };
const RFMOVE=(pin,edge,dr,dc,hold)=>{ const h=RFH(pin,'b[data-rfe="'+edge+'"]'), [r1,c1]=pin.split(',').map(Number), u=UNDER(h.x,h.y), f=(u&&u.r!==undefined)?u:{r:r1,c:c1,fallback:u}; return GO(h,f.r+dr,f.c+dc,hold,f); };
const RFSIZE=(pin,corner,r,c,hold)=>GO(RFH(pin,'i[data-rfc="'+corner+'"]'),r,c,hold,null);
"""
PRE = PRE.replace("__RAWS__", json.dumps([R_CELLS, Z_CELLS], ensure_ascii=False)).replace("__F0__", json.dumps(F0))


def key(k, code, vk, mod=0, text=None, wait=350):
    """CDP 실제 키 한 번(누름 + 뗌). text 가 있으면 keyDown(글자 이벤트), 없으면 rawKeyDown(F 키 · Esc)."""
    down = {"type": "keyDown" if text else "rawKeyDown", "key": k, "code": code, "windowsVirtualKeyCode": vk, "nativeVirtualKeyCode": vk, "modifiers": mod}
    if text:
        down["text"] = text
        down["unmodifiedText"] = text
    return [{"method": "Input.dispatchKeyEvent", "params": down},
            {"method": "Input.dispatchKeyEvent", "params": {"type": "keyUp", "key": k, "code": code, "windowsVirtualKeyCode": vk, "nativeVirtualKeyCode": vk, "modifiers": mod}, "wait": wait}]


F1 = key("F1", "F1", 112, wait=500)
F2 = key("F2", "F2", 113)
F4 = key("F4", "F4", 115, wait=400)
ESC = key("Escape", "Escape", 27, wait=400)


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


def jq(v):
    return json.dumps(v, ensure_ascii=False)


def reset(ti, r, c):
    return f"return await RESET({ti},{r},{c});"


def name_of(r, c):
    return f"{'ABCDEFGHIJKLMNOPQRSTUVWXYZ'[c]}{r + 1}"


class Cell:
    """편집하는 칸 - 탭 ti · 행 r · 열 c · 처음 수식 f0 · 상자 수 rf · 추가 확인(x - 탭 Z 의 배율 · 틀 고정)"""

    def __init__(self, ti, r, c, f0, rf, x=None):
        self.ti, self.r, self.c, self.f0, self.rf, self.x = ti, r, c, f0, rf, x
        self.k = name_of(r, c)

    def live(self, v, caret, aw="editor", pins=(), x=None):
        """편집 계속 · 두 입력칸 v · 캐럿 caret(고름 없음) · 초점 aw · 끄는 중 아님 · rfOn · point 없음 · 상자 pins 포함 · 칸 값은 아직 처음 수식(확정 안 됨)"""
        xs = [e for e in (self.x, x) if e]
        xj = "(d)=>" + "&&".join(f"({e})(d)" for e in xs) if xs else "null"
        return f"return LIVE({self.r},{self.c},{jq(self.k)},{jq(self.f0)},{jq(v)},{caret},{jq(aw)},{jq(list(pins))},{xj});"


def f2_open(tag, cell):
    """RESET(칸 고름) 뒤 실제 F2 → 편집(mode edit) · 두 입력칸 처음 수식 · 캐럿 끝 · point 없음 · 초점 #editor · 상자 rf 개 · rfOn"""
    n = len(cell.f0)
    xs = f"&&({cell.x})(d)" if cell.x else ""
    js = (f"const d=D(); return (!!d.edit&&d.edit.r==={cell.r}&&d.edit.c==={cell.c}&&d.edit.mode==='edit'&&d.ed==={jq(cell.f0)}&&d.fx==={jq(cell.f0)}"
          f"&&d.ss==={n}&&d.se==={n}&&!d.pt&&d.ae==='editor'&&d.rf==={cell.rf}&&d.rfOn{xs})||J(d);")
    tab = "R" if cell.ti == 0 else "Z"
    return step(f"{tag} 탭 {tab} · {cell.k}('{cell.f0}')을 고르고 실제 F2 → 편집(mode edit) · 두 입력칸 처음 수식 · 캐럿 끝({n}) · point 없음 · 초점 #editor · 참조 상자 {cell.rf} · #refMarks.rfOn",
                js, pre=reset(cell.ti, cell.r, cell.c), cdp=F2)


def clean(tag, cell):
    """정리 - Esc 실제 입력 → 편집 끝 · 칸 값 모두 처음 그대로(확정 없음) · 끄는 중 아님"""
    js = (f"await until(()=>!S.edit,2000); await w(150); const d=D(), g=CV({cell.ti},{jq(cell.k)});"
          f" return (!d.edit&&!d.chg&&!d.drag&&!!g&&g.f==={jq(cell.f0)})||J(d);")
    return step(f"{tag} 정리 - Esc → 편집 끝 · 칸 값 모두 처음 그대로(확정 없음) · {cell.k} '{cell.f0}'", js, cdp=ESC)


def mouse(name, cdp_js, js):
    return step(name, js, cdp_js="window.__hits=[]; return J(" + cdp_js + ");")


def fx_focus(tag, cell):
    """입력줄 글 끝 + 4px 을 실제 누름 → 초점 #fxIn · 캐럿 끝 · 편집 계속(확정 아님)"""
    n = len(cell.f0)
    return step(f"{tag} 입력줄 글 끝 + 4px 을 실제 누름 → 초점 #fxIn · 캐럿 끝({n}) · 두 입력칸 처음 수식 · 편집 계속 · rfOn",
                f"const d=D(); return (!!d.edit&&d.ae==='fxIn'&&d.ed==={jq(cell.f0)}&&d.fx==={jq(cell.f0)}&&d.ss==={n}&&d.se==={n}&&!d.pt&&d.rfOn)||J(d);",
                cdp_js="window.__hits=[]; const f=fx(), t=TX(f,f.value.length), x=t.x+4; TXHIT(f,f.value.length,x,t.y); return J(CLK(x,t.y,1));")


def caret_click(tag, cell, k, why):
    """편집기 글 k 글자 뒤 자리를 실제 한 번 누름 → 캐럿 k · 값 그대로 · point 없음 · 편집 계속 · 초점 #editor"""
    return step(f"{tag} 편집기 글 {k}글자('{cell.f0[:k]}') 뒤 자리를 실제 한 번 누름 → 캐럿 {k}({why}) · 값 그대로 · point 없음 · 편집 계속 · 초점 #editor",
                f"const d=D(); return (!!d.edit&&d.ed==={jq(cell.f0)}&&d.ss==={k}&&d.se==={k}&&!d.pt&&d.ae==='editor'&&!!d.fxc&&d.fxc.hit==='editor')||J(d);",
                cdp_js=f"window.__hits=[]; const e=ED(), t=TX(e,{k}); TXHIT(e,{k},t.x,t.y); return J(CLK(t.x,t.y,1));")


def f4(tag, v, s, e, i, sel=False):
    """실제 F4 → 두 입력칸 v · 고름 s..e(캐럿이면 s = e) · 편집 계속 · 초점 #editor"""
    what = f"바뀐 구간이 골라짐(ss {s} · se {e})" if sel else f"캐럿 {e}(바뀐 참조 끝)"
    js = (f"const d=D(); return (!!d.edit&&d.ed==={jq(v)}&&d.fx==={jq(v)}&&d.ss==={s}&&d.se==={e}&&d.ae==='editor'&&!d.drag)||J({{want:{jq(v)},s:{s},e:{e},...d}});")
    return step(f"{tag} 실제 F4 {i}번째 → '{v}' · {what} · 편집 계속", js, cdp=F4)


STEPS = []
A = STEPS.append

R_C5 = Cell(0, 4, 2, F0, 2)
PJ, PK, PK24, PB5, PA6, PA6C7 = "5,9,18,9", "5,10,18,10", "5,10,23,10", "4,1,4,1", "5,0,5,0", "5,0,6,2"
V1, V2 = "=MATCH(B5,K6:K19,0)", "=MATCH(B5,K6:K24,0)"

# 1 · 2 - 칸 안 편집기: 오른쪽 변 = 한 칸 오른쪽(같은 크기) · 이어 오른쪽 아래 모서리 = 24행까지
A(f2_open("[1]", R_C5))
A(mouse("[1] J6:J19 상자 오른쪽 변 띠 가운데를 실제로 눌러 한 칸 오른쪽으로 끌고 뗌 → '=MATCH(B5,K6:K19,0)'(같은 크기) · 캐럿 16(바뀐 참조 뒤) · 편집 계속 · 초점 #editor 그대로 · point 없음 · 상자 5,10,18,10 · C5 는 아직 처음 수식",
        f"RFMOVE('{PJ}','r',0,1)", R_C5.live(V1, 16, pins=[PK, PB5])))
A(mouse("[2] 이어 K6:K19 상자 오른쪽 아래 모서리(se)를 실제로 눌러 K24 까지 끌고 뗌 → '=MATCH(B5,K6:K24,0)' · 캐럿 16 · 편집 계속 · 상자 5,10,23,10",
        f"RFSIZE('{PK}','se',23,10)", R_C5.live(V2, 16, pins=[PK24, PB5])))
A(clean("[2]", R_C5))

# 3 - B5 아래 변 = 한 칸 왼쪽 아래(A6) · 이어 모서리로 C7 까지(A6:C7)
A(f2_open("[3]", R_C5))
A(mouse("[3] B5 상자 아래 변 띠를 실제로 눌러 한 칸 왼쪽 · 한 칸 아래로 끌고 뗌 → '=MATCH(A6,J6:J19,0)' · 캐럿 9 · 편집 계속 · 상자 5,0,5,0",
        f"RFMOVE('{PB5}','b',1,-1)", R_C5.live("=MATCH(A6,J6:J19,0)", 9, pins=[PA6, PJ])))
A(mouse("[3] 이어 A6 상자 오른쪽 아래 모서리를 실제로 눌러 C7 까지 끌고 뗌 → 한 칸이 범위로 '=MATCH(A6:C7,J6:J19,0)' · 캐럿 12 · 상자 5,0,6,2",
        "RFSIZE('5,0,5,0','se',6,2)", R_C5.live("=MATCH(A6:C7,J6:J19,0)", 12, pins=[PA6C7, PJ])))
A(clean("[3]", R_C5))

# 4 - 끄는 중 Esc = 끌기만 취소(원래 글 · 캐럿 19 · 편집 유지) · 놓아도 그대로 · Esc 한 번 더 = 편집 취소
A(f2_open("[4]", R_C5))
A(mouse("[4] J6:J19 오른쪽 변을 실제로 눌러 한 칸 오른쪽으로 끄는 중(떼지 않음) → 끄는 중간 값 '=MATCH(B5,K6:K19,0)' 실시간 · body.rfDrag · 편집 계속 · 초점 #editor",
        f"RFMOVE('{PJ}','r',0,1,true)",
        f"const d=D(); return (!!d.edit&&d.ed==={jq(V1)}&&d.fx==={jq(V1)}&&d.drag&&d.ae==='editor')||J(d);"))
A(step("[4] 끄는 중(누른 채) 실제 Esc → 끌기만 취소: 두 입력칸 처음 수식 · 캐럿 19 · body.rfDrag 풀림 · 편집 계속(mode edit) · 초점 #editor",
       f"await w(150); const d=D(); return (!!d.edit&&d.edit.mode==='edit'&&d.ed==={jq(F0)}&&d.fx==={jq(F0)}&&d.ss===19&&d.se===19&&!d.drag&&d.ae==='editor'&&!!d.c5&&d.c5.f==={jq(F0)})||J(d);",
       cdp=ESC))
A(step("[4] 이어 마우스를 그 자리에서 실제로 뗌 → 끌기는 이미 끝: 값 처음 수식 그대로 · 캐럿 19 · 편집 계속 · point 없음",
       f"const d=D(); return (!!d.edit&&d.ed==={jq(F0)}&&d.fx==={jq(F0)}&&d.ss===19&&d.se===19&&!d.drag&&!d.pt&&d.ae==='editor')||J(d);",
       cdp_js="const p=window.__lastXY||{x:1,y:1}; return J([{...MS('mouseReleased',p.x,p.y,{button:'left',buttons:0,clickCount:1}),wait:400}]);"))
A(step("[4] 실제 Esc 한 번 더 → 편집 취소: 편집 끝 · C5 처음 수식 그대로 · 칸 값 바뀜 없음 · 초점 격자(#editor)",
       f"await until(()=>!S.edit,2000); await w(150); const d=D(); return (!d.edit&&!d.chg&&!!d.c5&&d.c5.f==={jq(F0)}&&d.ae==='editor')||J(d);",
       cdp=ESC))

# 5 - 입력줄(#fxIn)에서 같은 순서 - 두 입력칸 같은 글 · 초점 #fxIn 그대로
A(f2_open("[5]", R_C5))
A(fx_focus("[5]", R_C5))
A(mouse("[5] 입력줄 초점인 채 J6:J19 오른쪽 변을 실제로 끌어 한 칸 오른쪽 → 두 입력칸 '=MATCH(B5,K6:K19,0)' · 캐럿 16 · 초점 #fxIn 그대로",
        f"RFMOVE('{PJ}','r',0,1)", R_C5.live(V1, 16, aw="fxIn", pins=[PK, PB5])))
A(mouse("[5] 이어 K6:K19 오른쪽 아래 모서리를 K24 까지 → 두 입력칸 '=MATCH(B5,K6:K24,0)' · 초점 #fxIn",
        f"RFSIZE('{PK}','se',23,10)", R_C5.live(V2, 16, aw="fxIn", pins=[PK24, PB5])))
A(mouse("[5] 이어 B5 아래 변을 한 칸 왼쪽 아래로 → '=MATCH(A6,K6:K24,0)' · 캐럿 9 · 초점 #fxIn",
        f"RFMOVE('{PB5}','b',1,-1)", R_C5.live("=MATCH(A6,K6:K24,0)", 9, aw="fxIn", pins=[PA6, PK24])))
A(mouse("[5] 이어 A6 모서리를 C7 까지 → '=MATCH(A6:C7,K6:K24,0)' · 캐럿 12 · 두 입력칸 같음 · 초점 #fxIn",
        "RFSIZE('5,0,5,0','se',6,2)", R_C5.live("=MATCH(A6:C7,K6:K24,0)", 12, aw="fxIn", pins=[PA6C7, PK24])))
A(clean("[5]", R_C5))

# 6 - 탭 Z(틀 고정 B2 · 배율 150)에서 1 · 2 다시 → 배율 100% 로 되돌림
ZX = "(d)=>d.ti===1&&d.z===1.5&&d.fz==='B2'"
Z_C5 = Cell(1, 4, 2, F0, 2, x=ZX)
A(f2_open("[6]", Z_C5))
A(mouse("[6] 탭 Z(150% · 틀 고정 B2) J6:J19 오른쪽 변을 한 칸 오른쪽으로 → '=MATCH(B5,K6:K19,0)' · 캐럿 16 · 편집 계속 · 초점 #editor · 배율 1.5 · 틀 고정 그대로",
        f"RFMOVE('{PJ}','r',0,1)", Z_C5.live(V1, 16, pins=[PK, PB5])))
A(mouse("[6] 이어 K6:K19 오른쪽 아래 모서리를 K24 까지 → '=MATCH(B5,K6:K24,0)' · 캐럿 16",
        f"RFSIZE('{PK}','se',23,10)", Z_C5.live(V2, 16, pins=[PK24, PB5])))
A(clean("[6]", Z_C5))
A(step("[6] 배율 되돌림 - 탭 Z 에서 setZoom(1) → 배율 1 · 탭 Z 의 zoom 필드 없음(100% 는 지움) · 틀 고정 B2 그대로",
       "N.setZoom(1); await until(()=>N.zoom()===1,3000); await w(300); const t=X.sheet(); return (S.ti===1&&N.zoom()===1&&!('zoom' in t)&&t.freeze==='B2')||J({ti:S.ti,z:N.zoom(),zoom:t.zoom,fz:t.freeze});",
       pre=reset(1, 0, 0)))

# 7 - 상자 안쪽은 지나감: 캐럿이 참조 J6:J19 뒤인 채 상자 안 칸 J12 누름 = point 바꾸기(0.26.43)
A(f2_open("[7]", R_C5))
A(caret_click("[7]", R_C5, 16, "참조 J6:J19 바로 뒤"))
A(mouse("[7] 상자 J6:J19 안쪽 칸 J12 가운데를 실제 누름 → 상자 본체는 지나가 칸 누름(hits ok) · 참조를 바꿈 '=MATCH(B5,J12,0)' · 캐럿 13 · point 살아 있음(cell) · 편집 계속 · 초점 #editor · C5 처음 수식",
        "CLICK(td(11,9))",
        "const d=D(); return (d.hits&&d.hits[0]==='ok'&&!!d.edit&&d.ed==='=MATCH(B5,J12,0)'&&d.fx==='=MATCH(B5,J12,0)'&&d.ss===13&&d.se===13&&!!d.pt&&d.pt.kind==='cell'&&d.ae==='editor'&&d.pins.includes('11,9,11,9')&&!!d.c5&&d.c5.f===F0)||J(d);"))
A(clean("[7]", R_C5))

# 8 - F4
E2 = Cell(0, 1, 4, "=A1+B2", 2)
E3 = Cell(0, 2, 4, "=SUM(A1:B2)", 1)
# 8a 전체 고름 → 걸친 참조 모두 · 다시 고름 · 4번이면 처음으로
A(f2_open("[8a]", E2))
A(step("[8a] 편집기 글 맨 앞에서 끝까지 실제로 끌어 고름 → 글 전체가 골라짐(ss 0 · se 6) · 값 그대로 · 편집 계속 · 초점 #editor",
       "const d=D(); return (!!d.edit&&d.ed==='=A1+B2'&&d.ss===0&&d.se===6&&!d.pt&&d.ae==='editor'&&!!d.fxc&&d.fxc.hit==='editor')||J(d);",
       cdp_js=("window.__hits=[]; const e=ED(), a=TX(e,0), b=TX(e,e.value.length), x0=a.x+1, x1=b.x+1; TXHIT(e,0,x0,a.y);"
               " return J([MS('mouseMoved',x0,a.y),{...MS('mousePressed',x0,a.y,{button:'left',buttons:1,clickCount:1}),wait:120},"
               "{...MS('mouseMoved',(x0+x1)/2,a.y,{button:'left',buttons:1}),wait:80},{...MS('mouseMoved',x1,a.y,{button:'left',buttons:1}),wait:150},"
               "{...MS('mouseReleased',x1,a.y,{button:'left',buttons:0,clickCount:1}),wait:400}]);")))
for i, v in enumerate(["=$A$1+$B$2", "=A$1+B$2", "=$A1+$B2", "=A1+B2"], 1):
    A(f4("[8a]", v, 0, len(v), i, sel=True))
A(clean("[8a]", E2))
# 8b 캐럿 끝(B2 뒤) 4번 · 캐럿 A1 뒤(+ 앞) 1번
A(f2_open("[8b]", E2))
for i, v in enumerate(["=A1+$B$2", "=A1+B$2", "=A1+$B2", "=A1+B2"], 1):
    A(f4("[8b]", v, len(v), len(v), i))
A(clean("[8b]", E2))
A(f2_open("[8b]", E2))
A(caret_click("[8b]", E2, 3, "참조 A1 뒤 · + 앞"))
A(f4("[8b]", "=$A$1+B2", 5, 5, 1))
A(clean("[8b]", E2))
# 8c 범위 - 두 끝 함께
A(f2_open("[8c]", E3))
A(caret_click("[8c]", E3, 10, "범위 A1:B2 뒤 · ) 앞"))
for i, (v, c) in enumerate([("=SUM($A$1:$B$2)", 14), ("=SUM(A$1:B$2)", 12), ("=SUM($A1:$B2)", 12), ("=SUM(A1:B2)", 10)], 1):
    A(f4("[8c]", v, c, c, i))
A(clean("[8c]", E3))
# 8d 단축키 창(F1) - '수식 편집' 줄(수식 입력줄 다음 · 계산 앞) · F4 키 · 순환 글
HELP = r"""await until(()=>window.NexaKeys&&NexaKeys.isOpen(),2000); await w(150);
const trs=qa('#help tr'), rows=trs.map(t=>[...t.children].map(c=>c.textContent.trim()));
const i=rows.findIndex(r=>r[0]==='수식 편집'||r[0]==='Formula editing'), a=rows.findIndex(r=>r[0]==='수식 입력줄'), b=rows.findIndex(r=>r[0]==='계산');
const kb=i>=0?[...trs[i].querySelectorAll('kbd')].map(k=>k.textContent.trim()):[], row=rows[i]||null;
return (i>=0&&kb.includes('F4')&&/\$A\$1/.test(row[1])&&(a<0||i===a+1)&&(b<0||b===i+1))||J({i,a,b,row,kb,open:NexaKeys.isOpen(),n:rows.length,heads:rows.map(r=>r[0])});"""
A(step("[8d] 칸을 고른 채 실제 F1 → 단축키 창(#help) 열림 · '수식 편집' 줄이 '수식 입력줄' 다음 · '계산' 앞 · 그 줄에 F4 키 · 'A1 → $A$1 …' 순환 글",
       HELP, pre=reset(0, 0, 0), cdp=F1))
A(step("[8d] 실제 F1 한 번 더 → 단축키 창 닫힘 · 편집 없음 · 칸 값 그대로",
       "await until(()=>!NexaKeys.isOpen(),2000); await w(100); const d=D(); return (!NexaKeys.isOpen()&&!d.edit&&!d.chg)||J({open:NexaKeys.isOpen(),...d});",
       cdp=F1))

SHEET = f"/studio/sheet.html?deck={ID}"
CLEAN = r"""const r={}; r.del=!!(await (await fetch('/api/decks',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({action:'delete',id:'__ID__'})})).json()).ok;
localStorage.removeItem('sheetZoom-__ID__');
const lst=await (await fetch('/api/decks',{cache:'no-store'})).text(); r.left=lst.includes('"__ID__"')?'listed':'gone';
return (r.del&&r.left==='gone')||JSON.stringify(r);""".replace("__ID__", ID)

doc = {"base": "http://127.0.0.1:5667", "timeout": 600, "pages": [
    {"url": "/studio/#tbltest/1", "wait": 2500, "steps": [{"name": f"범위 찾기 시험 시트 만들기({ID} - 탭 R · 탭 Z 틀 고정 B2 + 배율 150 · C5 '{F0}')", "js": MAKE}]},
    {"url": SHEET, "wait": 2500, "steps": STEPS},
    {"url": "/studio/#tbltest/1", "wait": 2500, "steps": [{"name": f"정리 - 덱 {ID} 지움 · sheetZoom 지움 · /api/decks 목록에 없음", "js": CLEAN}]},
]}
out.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
print("ok", out, "steps", sum(len(p["steps"]) for p in doc["pages"]))
