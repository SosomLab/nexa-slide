# 시트 수식 편집 중 참조 바꾸기(Excel - 0.26.43 · 개발 ecfdca6 · studio/sheetpoint.js refAt · sheet.js refHit · canPointClick) → studio/tests/scenarios/pointrep_test.json
#   캐럿이 참조 바로 뒤 · 안이거나(=E4+E5| · =E4+E|5) 참조 글을 골라 둔 채 다른 칸을 실제로 누르면 그 참조를 누른 칸 주소로 바꾼다(범위 · $ · 탭 앞머리 포함 토큰 전체)
#   그 뒤는 기존 point 규칙(끌기 = 범위). 숫자 · ) 뒤 · 화살표(마우스만)는 전처럼 확정. 칸 안 편집기(#editor)와 입력줄(#fxIn) 둘 다
#   1 E7 '=E4+E5' 확정 → F2(캐럿 끝) → E6 누름 = '=E4+E6' · 편집 계속 · E7 은 아직 원래 수식 · 참조 테두리 2
#   2 이어서 E6 → E8 끌기 = '=E4+E6:E8'   3 F2 · 캐럿을 '=E4+E|5' 로 실제 클릭 → F6 = '=E4+F6'
#   4 F2 · 'E5' 두 번 눌러 고른 채 G6 = '=E4+G6'   5 F2 · 입력줄 글 끝 실제 누름 → E6 = 두 입력칸 '=E4+E6' · 초점 #fxIn
#   6 대조 E9 '=5' 친 채 A1 = 확정 · 이동   7 대조 '=SUM(A1)' 의 ) 뒤에서 B1 = 확정 · 이동   8 대조 참조 뒤 캐럿에서 ↓(입력 상태) = 확정 · 아래로 · 참조 그대로
# 키 · 마우스 · 글자는 모두 CDP 실제 입력. 칸 좌표 = getBoundingClientRect(가려지면 다른 점 · 끝내 가려지면 hits 에 가린 요소) · 편집기 · 입력줄 글 자리 = 캔버스로 잰 글 너비
# 단계 묶음마다 pre 에서 RESET(편집 끝 · 칸 값을 처음 값으로 되돌림 · 스크롤 처음 · 칸 고름) - 앞 묶음에 기대지 않는다. 확정하지 않는 묶음은 끝에 Esc 정리(편집 끝 · 칸 값 그대로)
# 덤프 D() = 편집기 값(ed) · 입력줄 값(fx) · selectionStart/End(ss · se) · activeElement(ae) · 참조 테두리 수(rf · pins) · S.edit · point(pt) · 지금 칸(cur) · E7 칸(e7) · 칸 값 바뀜(chg) · 누른 점 판정(hits · fxc)
# 덱 = zpointrep(이 시나리오 전용) - 탭 R: A1 = 1 · B1 = 2 · E4 = 4 · E5 = 5 · E6 = 6 · E8 = 8 · F6 = 60 · G6 = 600 · E7 = '=E4+E5'(단계 1 은 지우고 친다). 끝에 지운다.
# 쪽: P0 덱 만들기 → P1 단계 1 ~ 8 → P2 정리
#   python mk_pointrep.py [--out <json>]
import json
import sys
from pathlib import Path

SC = Path(__file__).resolve().parents[4] / "studio" / "tests" / "scenarios"
out = Path(sys.argv[sys.argv.index("--out") + 1]) if "--out" in sys.argv else SC / "pointrep_test.json"

CELLS = {"A1": 1, "B1": 2, "E4": 4, "E5": 5, "E6": 6, "E8": 8, "F6": 60, "G6": 600, "E7": {"f": "=E4+E5"}}
DECK = {"id": "zpointrep", "title": "참조 바꾸기", "kind": "sheet", "slides": [], "sheets": [
    {"id": "t01", "name": "R", "cells": CELLS},
]}

MAKE = r"""const put=async(id,d)=>(await fetch('/api/deck/'+id+'?force=1',{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)})).status;
const a=await put('zpointrep',__DECK__);
localStorage.removeItem('sheetZoom-zpointrep');
return a===200||'put '+a;""".replace("__DECK__", json.dumps(DECK, ensure_ascii=False))

# 공용 - 모든 시트 단계(pre · cdpJs · js) 앞에 붙인다. RAW = 덱 그대로의 칸(되돌리기용) · FLAT = 비교용(수식은 f · 값은 v)
PRE = r"""const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s); const qa=(s)=>[...document.querySelectorAll(s)]; const J=(o)=>JSON.stringify(o);
await until(()=>window.NexaSheet&&NexaSheet.S&&NexaSheet.S.deck&&q('#fxIn')&&q('#editor')&&document.body.dataset.ready==='1',15000);
const N=NexaSheet, X=N.x, S=N.S, ED=()=>X.ED(), fx=()=>q('#fxIn'), RAW=__RAW__;
const FLAT=(cs)=>{const o={}; for(const k of Object.keys(cs).sort()){ const v=cs[k]; o[k]=(v&&typeof v==='object')?(v.f||v.v):v; } return J(o);};
const BASE=FLAT(RAW);
const ae=()=>{const a=document.activeElement; return a?(a.id||a.tagName):null;};
const EL=()=>document.activeElement===fx()?fx():ED();
const RF=()=>qa('#gridIn .rf:not(.pq-x)').map(e=>e.dataset.pin);
const CV=(k)=>{const c=S.deck.sheets[0].cells[k]; return c===undefined?null:(c&&typeof c==='object'?{f:c.f||null,v:c.v===undefined?null:c.v}:{f:null,v:c});};
const D=()=>{const el=EL(), p=S.edit&&S.edit.point; return {ed:ED().value, fx:fx().value, ss:el.selectionStart, se:el.selectionEnd, len:el.value.length, ae:ae(), rf:RF().length, pins:RF(), edit:S.edit?{r:S.edit.r,c:S.edit.c,mode:S.edit.mode}:null, pt:p?{s:p.s,e:p.e,kind:p.kind,a:p.a,b:p.b}:null, cur:[S.cur.r,S.cur.c], sel:X.rangeName(S.sel), e7:CV('E7'), chg:FLAT(S.deck.sheets[0].cells)!==BASE, hits:window.__hits||null, fxc:window.__fxc||null};};
const td=(r,c)=>q('#grid td[data-r="'+r+'"][data-c="'+c+'"]');
const RESET=async(r,c,drop)=>{ if(document.activeElement===fx()) fx().blur(); await w(60); if(S.edit) X.endEdit(false); await w(60);
 if(S.ti!==0){ X.switchTab(0); await until(()=>S.ti===0,3000); await w(300); }
 drop=drop||[]; if(FLAT(X.sheet().cells)!==BASE||drop.length){ X.mutate(()=>{ const cs=X.sheet().cells; for(const k of Object.keys(cs)) if(!(k in RAW)) delete cs[k]; for(const [k,v] of Object.entries(RAW)) if(FLAT({[k]:cs[k]})!==FLAT({[k]:v})) cs[k]=JSON.parse(J(v)); for(const k of drop) delete cs[k]; }); await w(250); }
 const gw=q('#gridWrap'); if(gw){ gw.scrollTo(0,0); await w(120); }
 X.selectCell(r,c); X.focusGrid(); await w(150); window.__hits=[]; window.__fxc=null; return true; };
const MS=(type,x,y,o)=>({method:'Input.dispatchMouseEvent',params:{type,x:Math.round(x),y:Math.round(y),...(o||{})}});
const SAME=(h,e)=>{ if(!h) return false; if(h.closest&&h.closest('[data-rzc],[data-rzr]')) return false; if(h===e||e.contains(h)) return true; const t=h.closest&&h.closest('td[data-r]'); return !!t&&t.tagName===e.tagName&&t.dataset.r===e.dataset.r&&t.dataset.c===e.dataset.c; };
const PT=(e)=>{ if(!e) return {x:1,y:1,hit:'none'}; const b=e.getBoundingClientRect(); for(const [fx_,fy] of [[.5,.5],[.3,.5],[.7,.5],[.5,.3],[.5,.7],[.15,.25],[.8,.8]]){ const x=b.left+b.width*fx_, y=b.top+b.height*fy; if(SAME(document.elementFromPoint(x,y),e)) return {x,y,hit:'ok'}; } const x=b.left+b.width/2, y=b.top+b.height/2, h=document.elementFromPoint(x,y); return {x,y,hit:'covered:'+(h?(h.id||String(h.className)||h.tagName):'null')}; };
const MP=(e)=>{const p=PT(e); (window.__hits=window.__hits||[]).push(p.hit); return p;};
const CLICK=(e,m)=>{const p=MP(e); m=m||0; return [MS('mouseMoved',p.x,p.y,{modifiers:m}),MS('mousePressed',p.x,p.y,{button:'left',buttons:1,clickCount:1,modifiers:m}),{...MS('mouseReleased',p.x,p.y,{button:'left',buttons:0,clickCount:1,modifiers:m}),wait:400}];};
const PRESS=(e)=>{const p=MP(e); return [MS('mouseMoved',p.x,p.y),{...MS('mousePressed',p.x,p.y,{button:'left',buttons:1,clickCount:1}),wait:200}];};
const MOVE=(e)=>{const p=MP(e); return [{...MS('mouseMoved',p.x-1,p.y,{button:'left',buttons:1}),wait:120},{...MS('mouseMoved',p.x,p.y,{button:'left',buttons:1}),wait:300}];};
const UP=(e)=>{const p=MP(e); return [{...MS('mouseReleased',p.x,p.y,{button:'left',buttons:0,clickCount:1}),wait:400}];};
const TX=(el,k)=>{const cs=getComputedStyle(el), b=el.getBoundingClientRect(), cv=document.createElement('canvas').getContext('2d'); cv.font=cs.fontStyle+' '+cs.fontWeight+' '+cs.fontSize+' '+cs.fontFamily;
 const lh=parseFloat(cs.lineHeight)||17, x0=b.left+el.clientLeft+parseFloat(cs.paddingLeft)-el.scrollLeft, y=el.tagName==='TEXTAREA'?b.top+el.clientTop+parseFloat(cs.paddingTop)+lh/2:b.top+b.height/2;
 return {x:x0+cv.measureText(el.value.slice(0,k)).width, y, x0, font:cv.font};};
const CLK=(x,y,n)=>{ const ev=[MS('mouseMoved',x,y)]; for(let i=1;i<=(n||1);i++){ ev.push(MS('mousePressed',x,y,{button:'left',buttons:1,clickCount:i})); ev.push({...MS('mouseReleased',x,y,{button:'left',buttons:0,clickCount:i}),wait:i===(n||1)?400:60}); } return ev; };
const TXHIT=(el,k,x,y)=>{const h=document.elementFromPoint(x,y); window.__fxc={k,x:Math.round(x),y:Math.round(y),hit:h?(h.id||h.tagName):null,ae:ae(),val:el.value};};
"""
PRE = PRE.replace("__RAW__", json.dumps(CELLS, ensure_ascii=False))


def key(k, code, vk, mod=0, text=None, wait=350):
    """CDP 실제 키 한 번(누름 + 뗌). text 가 있으면 keyDown(글자 이벤트), 없으면 rawKeyDown(화살표 · F 키 · Esc)."""
    down = {"type": "keyDown" if text else "rawKeyDown", "key": k, "code": code, "windowsVirtualKeyCode": vk, "nativeVirtualKeyCode": vk, "modifiers": mod}
    if text:
        down["text"] = text
        down["unmodifiedText"] = text
    return [{"method": "Input.dispatchKeyEvent", "params": down},
            {"method": "Input.dispatchKeyEvent", "params": {"type": "keyUp", "key": k, "code": code, "windowsVirtualKeyCode": vk, "nativeVirtualKeyCode": vk, "modifiers": mod}, "wait": wait}]


ENTER = key("Enter", "Enter", 13, text="\r", wait=500)
DOWN = key("ArrowDown", "ArrowDown", 40, wait=500)
F2 = key("F2", "F2", 113)
ESC = key("Escape", "Escape", 27, wait=400)


def TYPE(t, wait=350):
    return [{"method": "Input.insertText", "params": {"text": t}, "wait": wait}]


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


def reset(r, c, drop=None):
    return f"return await RESET({r},{c},{jq(drop or [])});"


def live(v, ae="editor", rf=2, x=None):
    """편집 계속 · 두 입력칸 v · 캐럿 끝(ss = se = 길이) · 초점 · point 살아 있음(cell) · 참조 테두리 rf · E7 칸은 원래 수식(확정 안 됨)"""
    extra = f"&&({x})(d)" if x else ""
    return (f"const d=D(); return (!!d.edit&&d.edit.r===6&&d.edit.c===4&&d.ed==={jq(v)}&&d.fx==={jq(v)}&&d.ss==={len(v)}&&d.se==={len(v)}&&d.ae==='{ae}'"
            f"&&!!d.pt&&d.pt.kind==='cell'&&d.rf==={rf}&&!!d.e7&&d.e7.f==='=E4+E5'{extra})||J(d);")


def f2_open(tag):
    """RESET(E7 고름) 뒤 실제 F2 → 편집 상태(mode edit) · 두 입력칸 '=E4+E5' · 캐럿 끝 6 · point 없음 · 초점 #editor"""
    return step(f"{tag} E7('=E4+E5')을 고르고 실제 F2 → 편집(mode edit) · 두 입력칸 '=E4+E5' · 캐럿 끝(6) · point 없음 · 초점 #editor",
                "const d=D(); return (!!d.edit&&d.edit.r===6&&d.edit.c===4&&d.edit.mode==='edit'&&d.ed==='=E4+E5'&&d.fx==='=E4+E5'&&d.ss===6&&d.se===6&&!d.pt&&d.ae==='editor')||J(d);",
                pre=reset(6, 4), cdp=F2)


def clean(tag):
    """정리 - Esc 실제 입력 → 편집 끝 · 칸 값 모두 처음 그대로(확정 없음) · E7 은 '=E4+E5'"""
    js = "await until(()=>!S.edit,2000); await w(150); const d=D(); return (!d.edit&&!d.chg&&!!d.e7&&d.e7.f==='=E4+E5')||J(d);"
    return step(f"{tag} 정리 - Esc → 편집 끝 · 칸 값 모두 처음 그대로(확정 없음) · E7 '=E4+E5'", js, cdp=ESC)


def committed(name, k, f, v, cur, cdp=None, cdp_js=None, pre=None):
    """확정 결과 - 칸 수식 · 값 · 편집 끝 · 지금 칸 · 초점 격자(#editor)"""
    want = {"f": f, "v": v}
    js = (f"const want={jq(want)}; await until(()=>{{const c=CV('{k}'); return !S.edit&&c&&c.f===want.f&&c.v===want.v;}},3000); await w(150);"
          f" const g=CV('{k}'), d=D(); return (g&&g.f===want.f&&g.v===want.v&&!d.edit&&d.ae==='editor'&&J(d.cur)===J({jq(list(cur))}))||J({{want,got:g,...d}});")
    return step(name, js, pre=pre, cdp=cdp, cdp_js=("window.__hits=[]; return J(" + cdp_js + ");") if cdp_js else None)


def typed(name, r, c, text):
    """RESET(칸 고름) 뒤 글자 실제 입력 → 편집 시작(mode enter) · 두 입력칸 text · 캐럿 끝 · point 없음"""
    js = (f"const d=D(); return (!!d.edit&&d.edit.r==={r}&&d.edit.c==={c}&&d.edit.mode==='enter'&&d.ed==={jq(text)}&&d.fx==={jq(text)}"
          f"&&d.ss==={len(text)}&&d.se==={len(text)}&&!d.pt&&d.ae==='editor')||J(d);")
    return step(name, js, pre=reset(r, c), cdp=TYPE(text))


def mouse(name, cdp_js, js):
    return step(name, js, cdp_js="window.__hits=[]; return J(" + cdp_js + ");")


E6, E8, E9 = (5, 4), (7, 4), (8, 4)
STEPS = []
A = STEPS.append

# 1 · 2 - E7 에 수식을 실제로 쳐서 확정 → F2 → E6 누름 → 이어서 E6 ~ E8 끌기
A(committed("[1] E7 을 비우고 고른 뒤 '=E4+E5' 실제 입력 + Enter → E7 수식 '=E4+E5' · 값 9 · 편집 끝 · 아래 E8 로",
            "E7", "=E4+E5", 9, (7, 4), cdp=TYPE("=E4+E5") + ENTER, pre=reset(6, 4, ["E7"])))
A(step("[1] E7 을 다시 고르고 실제 F2 → 편집(mode edit) · 두 입력칸 '=E4+E5' · 캐럿 끝(6) · point 없음",
       "const d=D(); return (!!d.edit&&d.edit.r===6&&d.edit.c===4&&d.edit.mode==='edit'&&d.ed==='=E4+E5'&&d.fx==='=E4+E5'&&d.ss===6&&d.se===6&&!d.pt&&d.ae==='editor')||J(d);",
       pre="X.selectCell(6,4); X.focusGrid(); await w(150); return true;", cdp=F2))
A(mouse("[1] 캐럿이 참조 E5 바로 뒤인 채 E6 실제 누름 → 참조를 바꿈 '=E4+E6' · 캐럿 끝 · 편집 계속 · 초점 #editor · point 살아 있음 · 참조 테두리 2 · E7 칸은 아직 '=E4+E5'(확정 안 됨)",
        f"CLICK(td({E6[0]},{E6[1]}))", live("=E4+E6", x="(d)=>{const c=CV('E7'); return !!c&&c.f==='=E4+E5'&&c.v===9;}")))
A(mouse("[2] 이어서 E6 을 다시 눌러 E8 까지 끌고 뗌(기존 point 규칙) → '=E4+E6:E8' · 테두리 2 · 범위 핀 5,4,7,4",
        f"[...PRESS(td({E6[0]},{E6[1]})),...MOVE(td({E8[0]},{E8[1]})),...UP(td({E8[0]},{E8[1]}))]", live("=E4+E6:E8", x="(d)=>d.pins.includes('5,4,7,4')")))
A(clean("[2]"))

# 3 - 캐럿을 참조 안(=E4+E|5)으로 실제 클릭으로 옮긴 뒤 F6
A(f2_open("[3]"))
A(step("[3] 편집기 글 5글자('=E4+E') 뒤 자리를 실제 한 번 누름 → 캐럿 5(참조 E5 안) · 값 그대로 · point 없음 · 편집 계속 · 초점 #editor",
       "const d=D(); return (!!d.edit&&d.ed==='=E4+E5'&&d.ss===5&&d.se===5&&!d.pt&&d.ae==='editor'&&!!d.fxc&&d.fxc.hit==='editor')||J(d);",
       cdp_js="window.__hits=[]; const e=ED(), t=TX(e,5); TXHIT(e,5,t.x,t.y); return J(CLK(t.x,t.y,1));"))
A(mouse("[3] 캐럿이 참조 E5 안인 채 F6 실제 누름 → 그 참조 전체를 바꿈 '=E4+F6' · 캐럿 끝 · 테두리 2 · E7 은 아직 '=E4+E5'",
        "CLICK(td(5,5))", live("=E4+F6")))
A(clean("[3]"))

# 4 - 참조 글 'E5' 를 두 번 눌러 고른 채 G6
A(f2_open("[4]"))
A(step("[4] 편집기 글 'E5'(글자 4 ~ 6) 가운데를 실제 두 번 누름 → 'E5' 가 골라짐(ss 4 · se 6) · 값 그대로 · 편집 계속 · 초점 #editor",
       "const d=D(); return (!!d.edit&&d.ed==='=E4+E5'&&d.ss===4&&d.se===6&&!d.pt&&d.ae==='editor'&&!!d.fxc&&d.fxc.hit==='editor')||J(d);",
       cdp_js="window.__hits=[]; const e=ED(), a=TX(e,4), b=TX(e,6), x=(a.x+b.x)/2; TXHIT(e,5,x,a.y); return J(CLK(x,a.y,2));"))
A(mouse("[4] 'E5' 를 골라 둔 채 G6 실제 누름 → 고른 참조를 바꿈 '=E4+G6' · 캐럿 끝(고름 풀림) · 테두리 2 · E7 은 아직 '=E4+E5'",
        "CLICK(td(5,6))", live("=E4+G6")))
A(clean("[4]"))

# 5 - 입력줄(#fxIn) 글 끝을 실제로 눌러 초점을 옮긴 뒤 E6
A(f2_open("[5]"))
A(step("[5] 입력줄 글 끝 + 4px 을 실제 누름 → 초점 #fxIn · 캐럿 끝(6) · 두 입력칸 '=E4+E5' · 편집 계속(입력줄로 옮겨도 확정 아님)",
       "const d=D(); return (!!d.edit&&d.edit.r===6&&d.edit.c===4&&d.ae==='fxIn'&&d.ed==='=E4+E5'&&d.fx==='=E4+E5'&&d.ss===6&&d.se===6&&!d.pt)||J(d);",
       cdp_js="window.__hits=[]; const f=fx(), t=TX(f,f.value.length), x=t.x+4; TXHIT(f,f.value.length,x,t.y); return J(CLK(x,t.y,1));"))
A(mouse("[5] 입력줄 캐럿이 참조 E5 뒤인 채 E6 실제 누름 → 두 입력칸 모두 '=E4+E6' · 캐럿 끝 · 초점 #fxIn 그대로 · 테두리 2 · E7 은 아직 '=E4+E5'",
        f"CLICK(td({E6[0]},{E6[1]}))", live("=E4+E6", ae="fxIn")))
A(clean("[5]"))

# 6 · 7 · 8 - 대조(바꾸지 않고 전처럼 확정)
A(typed("[6] 대조 - E9 를 고르고 '=5' 실제 입력 → 편집 시작(mode enter) · 두 입력칸 '=5'", *E9, "=5"))
A(committed("[6] 대조 - 숫자 뒤 캐럿에서 A1 실제 누름 → 참조를 못 받는 자리라 확정 · 이동: E9 '=5' 값 5 · 편집 끝 · 지금 칸 A1",
            "E9", "=5", 5, (0, 0), cdp_js="CLICK(td(0,0))"))
A(typed("[7] 대조 - E9 를 고르고 '=SUM(A1)' 실제 입력 → 편집 시작(mode enter) · 캐럿 ) 뒤", *E9, "=SUM(A1)"))
A(committed("[7] 대조 - ')' 뒤 캐럿에서 B1 실제 누름 → 확정 · 이동: E9 '=SUM(A1)' 값 1 · 편집 끝 · 지금 칸 B1",
            "E9", "=SUM(A1)", 1, (0, 1), cdp_js="CLICK(td(0,1))"))
A(typed("[8] 대조 - E9 를 고르고 '=E4+E5' 실제 입력 → 편집 시작(mode enter) · 캐럿 참조 E5 뒤", *E9, "=E4+E5"))
A(committed("[8] 대조 - 참조 뒤 캐럿에서 실제 ↓(입력 상태) → 화살표는 참조를 바꾸지 않음: 확정 · 아래로 · E9 '=E4+E5' 그대로 값 9 · 지금 칸 E10",
            "E9", "=E4+E5", 9, (9, 4), cdp=DOWN))

SHEET = "/studio/sheet.html?deck=zpointrep"
CLEAN = r"""const r={}; r.del=!!(await (await fetch('/api/decks',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({action:'delete',id:'zpointrep'})})).json()).ok;
localStorage.removeItem('sheetZoom-zpointrep');
const lst=await (await fetch('/api/decks',{cache:'no-store'})).text(); r.left=lst.includes('"zpointrep"')?'listed':'gone';
return (r.del&&r.left==='gone')||JSON.stringify(r);"""

doc = {"base": "http://127.0.0.1:5667", "timeout": 600, "pages": [
    {"url": "/studio/#tbltest/1", "wait": 2500, "steps": [{"name": "참조 바꾸기 시험 시트 만들기(zpointrep - 탭 R · E4 ~ E8 · F6 · G6 · E7 '=E4+E5')", "js": MAKE}]},
    {"url": SHEET, "wait": 2500, "steps": STEPS},
    {"url": "/studio/#tbltest/1", "wait": 2500, "steps": [{"name": "정리 - 덱 zpointrep 지움 · sheetZoom 지움 · /api/decks 목록에 없음", "js": CLEAN}]},
]}
out.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
print("ok", out, "steps", sum(len(p["steps"]) for p in doc["pages"]))
