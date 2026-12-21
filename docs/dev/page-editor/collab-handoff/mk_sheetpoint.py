# 시트 수식 편집 중 칸 · 범위 고르기(Excel point 모드 - 개발 a6ae9db · studio/sheetpoint.js · 맞물림 2003fbe) → studio/tests/scenarios/sheetpoint_test.json
#   누름 A5 · 끌기 A5:B7(끄는 중에도) · 이어 누르면 방금 참조를 바꿈 · Shift = 넓히기 · Ctrl = , + 새 참조(함수 인수 안) · 열 머리 A:A · 행 머리 5:5
#   화살표 · Shift+화살표 · F2(편집 상태 = 화살표가 커서) · F4($ 순환) · 병합 칸 = 왼쪽 위 · 칸 안 편집기(#editor)와 입력줄(#fxIn) 같게
#   + · - 로 시작한 수식(확정 때 = 붙임) · 참조를 못 받는 자리는 확정 후 이동 · 다른 탭 누름 = 확정 · 입력줄에서 치면 S.edit 시작 · blur 가 확정
#   끝쪽(17) = 칸 안 편집 중 입력줄 글 가운데를 실제 마우스로 누르면 커서가 누른 자리(끝으로 튀지 않음)
# 키 · 마우스 · 글자는 모두 CDP 실제 입력(Input.dispatchMouseEvent · dispatchKeyEvent · insertText). 칸 좌표는 cdpJs 에서 getBoundingClientRect 로 구한다
#   (가운데가 다른 요소에 가려지면 칸 안의 다른 점을 찾고, 끝내 가려지면 가린 요소 이름을 덤프 hits 에 남긴다 - 입력줄 아래 #acBox 등).
# 단계마다 덤프 = 칸 편집기 값(ed) · 입력줄 값(fx) · selectionStart/End(ss · se) · activeElement(ae) · 참조 테두리 수(rf · pins) · S.edit · point · 지금 칸 · 누른 점 판정(hits)
# 덱 = zsheetpt(이 시나리오 전용) - 탭 P(A1:E8 = 행*10+열 · 11 ~ 85) · Q(다른 탭) · M(병합 B2:C3 = 7) · Z(틀 고정 A3 · 숨긴 행 5 · A1:A8 = 1~8). 끝에 지운다.
# 편집 칸 = P!H10(칸 안 편집기가 오른쪽으로 넓어져도 참조 칸 A~E 를 가리지 않게) · M!E8 · Z!C10
# 쪽: P0 덱 만들기 → P1 [칸] 1~16 · [입력줄] 1~16 · 한쪽만(9 · 12 · 15 · 16 화살표) · 17 → P2 정리
#   python mk_sheetpoint.py [--out <json>]
import json
import sys
from pathlib import Path

SC = Path(__file__).resolve().parents[4] / "studio" / "tests" / "scenarios"
out = Path(sys.argv[sys.argv.index("--out") + 1]) if "--out" in sys.argv else SC / "sheetpoint_test.json"

COLS = "ABCDE"
P_CELLS = {f"{COLS[c]}{r + 1}": (r + 1) * 10 + (c + 1) for r in range(8) for c in range(5)}
DECK = {"id": "zsheetpt", "title": "칸 고르기(point)", "kind": "sheet", "slides": [], "sheets": [
    {"id": "t01", "name": "P", "cells": P_CELLS},
    {"id": "t02", "name": "Q", "cells": {"A1": 1}},
    {"id": "t03", "name": "M", "cells": {"A1": 1, "B2": 7}, "merges": ["B2:C3"]},
    {"id": "t04", "name": "Z", "cells": {f"A{i}": i for i in range(1, 9)}, "freeze": "A3", "hiddenRows": ["5"]},
]}

MAKE = r"""const put=async(id,d)=>(await fetch('/api/deck/'+id+'?force=1',{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)})).status;
const a=await put('zsheetpt',__DECK__);
localStorage.removeItem('sheetZoom-zsheetpt');
return a===200||'put '+a;""".replace("__DECK__", json.dumps(DECK, ensure_ascii=False))

# 공용 - 모든 시트 단계(pre · cdpJs · js) 앞에 붙인다
PRE = r"""const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s); const qa=(s)=>[...document.querySelectorAll(s)]; const J=(o)=>JSON.stringify(o);
await until(()=>window.NexaSheet&&NexaSheet.S&&NexaSheet.S.deck&&q('#fxIn')&&document.body.dataset.ready==='1',15000);
const N=NexaSheet, X=N.x, S=N.S, ED=()=>X.ED(), fx=()=>q('#fxIn');
const ae=()=>{const a=document.activeElement; return a?(a.id||a.tagName):null;};
const EL=()=>document.activeElement===fx()?fx():ED();
const RF=()=>qa('#gridIn .rf:not(.pq-x)').map(e=>e.dataset.pin);
const D=()=>{const el=EL(), p=S.edit&&S.edit.point; return {ed:ED().value, fx:fx().value, ss:el.selectionStart, se:el.selectionEnd, ae:ae(), rf:RF().length, pins:RF(), edit:S.edit?{r:S.edit.r,c:S.edit.c,mode:S.edit.mode}:null, pt:p?{s:p.s,e:p.e,kind:p.kind,a:p.a,b:p.b}:null, ti:S.ti, cur:[S.cur.r,S.cur.c], sel:X.rangeName(S.sel), hits:window.__hits||null, ac:!!(q('#acBox')&&!q('#acBox').hidden)};};
const AEW=(m)=>m==='fx'?'fxIn':'editor';
const CK=(d,m,v)=>d.ed===v&&d.fx===v&&d.ss===v.length&&d.se===v.length&&d.ae===AEW(m)&&!!d.edit;
const OK=(m,v,x)=>{const d=D(); return (CK(d,m,v)&&(x?!!x(d):true))||J({want:v,...d});};
const CV=(ti,k)=>{const c=S.deck.sheets[ti].cells[k]; return c===undefined?null:(c&&typeof c==='object'?{f:c.f||null,v:c.v===undefined?null:c.v}:{f:null,v:c});};
const td=(r,c)=>q('#grid td[data-r="'+r+'"][data-c="'+c+'"]');
const thc=(c)=>q('#grid th[data-col="'+c+'"]'); const thr=(r)=>q('#grid th[data-row="'+r+'"]');
const TXC=(r,c)=>{const e=td(r,c); return e?e.textContent.trim():null;};
const BEGIN=async(m,ti,r,c)=>{ if(S.edit) X.endEdit(false); if(document.activeElement===fx()) fx().blur(); await w(60); if(S.edit) X.endEdit(false);
 if(S.ti!==ti){ X.switchTab(ti); await until(()=>S.ti===ti,3000); await w(300); }
 const k=X.key(r,c); if(m==='fx'&&X.sheet().cells[k]!==undefined){ X.mutate(()=>{ delete X.sheet().cells[k]; }); await w(200); }
 X.selectCell(r,c); X.focusGrid(); await w(150); if(m==='fx'){ fx().focus(); await w(150); } window.__hits=[]; return ae(); };
const MS=(type,x,y,o)=>({method:'Input.dispatchMouseEvent',params:{type,x:Math.round(x),y:Math.round(y),...(o||{})}});
const SAME=(h,e)=>{ if(!h) return false; if(h.closest&&h.closest('[data-rzc],[data-rzr]')) return false; if(h===e||e.contains(h)) return true; const t=h.closest&&h.closest('td[data-r],th[data-col],th[data-row]'); return !!t&&t.tagName===e.tagName&&t.dataset.r===e.dataset.r&&t.dataset.c===e.dataset.c&&t.dataset.col===e.dataset.col&&t.dataset.row===e.dataset.row; };
const PT=(e)=>{ if(!e) return {x:1,y:1,hit:'none'}; const b=e.getBoundingClientRect(); for(const [fx_,fy] of [[.5,.5],[.3,.5],[.7,.5],[.5,.3],[.5,.7],[.15,.25],[.8,.8]]){ const x=b.left+b.width*fx_, y=b.top+b.height*fy; if(SAME(document.elementFromPoint(x,y),e)) return {x,y,hit:'ok'}; } const x=b.left+b.width/2, y=b.top+b.height/2, h=document.elementFromPoint(x,y); return {x,y,hit:'covered:'+(h?(h.id||String(h.className)||h.tagName):'null')}; };
const MP=(e)=>{const p=PT(e); (window.__hits=window.__hits||[]).push(p.hit); return p;};
const CLICK=(e,m)=>{const p=MP(e); m=m||0; return [MS('mouseMoved',p.x,p.y,{modifiers:m}),MS('mousePressed',p.x,p.y,{button:'left',buttons:1,clickCount:1,modifiers:m}),{...MS('mouseReleased',p.x,p.y,{button:'left',buttons:0,clickCount:1,modifiers:m}),wait:400}];};
const PRESS=(e)=>{const p=MP(e); return [MS('mouseMoved',p.x,p.y),{...MS('mousePressed',p.x,p.y,{button:'left',buttons:1,clickCount:1}),wait:200}];};
const MOVE=(e)=>{const p=MP(e); return [{...MS('mouseMoved',p.x-1,p.y,{button:'left',buttons:1}),wait:120},{...MS('mouseMoved',p.x,p.y,{button:'left',buttons:1}),wait:300}];};
const UP=(e)=>{const p=MP(e); return [{...MS('mouseReleased',p.x,p.y,{button:'left',buttons:0,clickCount:1}),wait:400}];};
"""


def key(k, code, vk, mod=0, text=None, wait=350):
    """CDP 실제 키 한 번(누름 + 뗌). text 가 있으면 keyDown(글자 이벤트), 없으면 rawKeyDown(화살표 · F 키 · Esc)."""
    down = {"type": "keyDown" if text else "rawKeyDown", "key": k, "code": code, "windowsVirtualKeyCode": vk, "nativeVirtualKeyCode": vk, "modifiers": mod}
    if text:
        down["text"] = text
        down["unmodifiedText"] = text
    return [{"method": "Input.dispatchKeyEvent", "params": down},
            {"method": "Input.dispatchKeyEvent", "params": {"type": "keyUp", "key": k, "code": code, "windowsVirtualKeyCode": vk, "nativeVirtualKeyCode": vk, "modifiers": mod}, "wait": wait}]


ENTER = key("Enter", "Enter", 13, text="\r", wait=500)
DOWN = key("ArrowDown", "ArrowDown", 40)
SRIGHT = key("ArrowRight", "ArrowRight", 39, 8)
LEFT = key("ArrowLeft", "ArrowLeft", 37)
F2 = key("F2", "F2", 113)
F4 = key("F4", "F4", 115)
ESC = key("Escape", "Escape", 27)
SHIFT, CTRL = 8, 2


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


def begin(m, ti, r, c):
    return f"await BEGIN('{m}',{ti},{r},{c}); return true;"


def typed(name, m, text, want, ti=0, r=9, c=7, fresh=True, extra=None):
    """글자 치기 단계 - fresh 면 pre 에서 편집을 새로 시작(BEGIN). want = 친 뒤 두 입력칸 값"""
    x = extra or "null"
    mode = "'enter'" if m == "ed" else "'edit'"
    chk = f"(d)=>d.edit.mode==={mode}&&({x}===null||({x})(d))" if fresh else (f"({x})" if extra else None)
    js = f"return OK('{m}',{jq(want)}{',' + chk if chk else ''});"
    return step(name, js, pre=begin(m, ti, r, c) if fresh else None, cdp=TYPE(text))


def mouse(name, m, cdp_js, want, extra=None):
    js = f"return OK('{m}',{jq(want)}{',' + extra if extra else ''});"
    return step(name, js, cdp_js="window.__hits=[]; return J(" + cdp_js + ");")


def keys_(name, m, cdp, want, extra=None):
    js = f"return OK('{m}',{jq(want)}{',' + extra if extra else ''});"
    return step(name, js, cdp=cdp)


def commit(name, m, ti, k, f, v, cur, cdp=None, cdp_js=None, tx=True):
    """확정 결과 - 칸 수식 · 값 · 화면 글 · 편집 끝 · 지금 칸 · 초점 격자"""
    r, c = cur if cur else (None, None)
    want = {"f": f, "v": v}
    txs = ""
    if tx:
        kr, kc = int(k[1:]) - 1, ord(k[0]) - 65
        txs = f"&&TXC({kr},{kc})==={jq(str(v))}"
    cs = f"&&J(d.cur)===J([{r},{c}])" if cur else ""
    js = (f"const want={jq(want)}; await until(()=>{{const c=CV({ti},'{k}'); return c&&c.v===want.v;}},3000); await w(150);"
          f" const g=CV({ti},'{k}'), d=D(), t=S.ti==={ti}?TXC({int(k[1:]) - 1},{ord(k[0]) - 65}):null;"
          f" return (g&&g.f===want.f&&g.v===want.v&&!d.edit&&d.ae==='editor'{cs}{txs if tx else ''})||J({{want,got:g,tx:t,...d}});")
    return step(name, js, cdp=cdp, cdp_js=("window.__hits=[]; return J(" + cdp_js + ");") if cdp_js else None)


P_ = lambda r, c: f"td({r},{c})"  # noqa: E731
LIVE = "(d)=>!!d.pt"
STEPS = []
for m, tag in (("ed", "[칸]"), ("fx", "[입력줄]")):
    W = "칸 안 편집기(#editor)" if m == "ed" else "입력줄(#fxIn)"
    S_ = STEPS.append
    # 1 ~ 5 - 한 편집으로 이어서
    S_(typed(f"{tag} 1 H10 을 고르고 {W}에 '=' 실제 입력 → 두 입력칸 '=' · S.edit 시작(칸 = enter · 입력줄 = edit) · 초점 그대로", m, "=", "="))
    S_(mouse(f"{tag} 1 B3 실제 누름 → '=B3' · 커서 끝 · 초점 {W} 그대로 · point 살아 있음 · 참조 테두리 1", m, "CLICK(td(2,1))", "=B3", "(d)=>!!d.pt&&d.pt.kind==='cell'&&d.rf===1"))
    S_(mouse(f"{tag} 2 B3 다시 눌러 C4 까지 끄는 중(떼지 않음) → 끄는 중간 값 '=B3:C4' 실시간 · 테두리 1", m, "[...PRESS(td(2,1)),...MOVE(td(3,2))]", "=B3:C4", "(d)=>!!d.pt&&d.rf===1"))
    S_(mouse(f"{tag} 2 이어 D5 까지 끌고 뗌 → '=B3:D5' · 테두리 1 · 초점 그대로", m, "[...MOVE(td(4,3)),...UP(td(4,3))]", "=B3:D5", "(d)=>!!d.pt&&d.rf===1&&d.pins[0]==='2,1,4,3'"))
    S_(mouse(f"{tag} 3 이어 C1 누름 → 방금 참조를 바꿈 '=C1'(B3:D5 대신)", m, "CLICK(td(0,2))", "=C1", LIVE))
    S_(typed(f"{tag} 4 '+' 실제 입력 → '=C1+'(point 끝남)", m, "+", "=C1+", fresh=False, extra="(d)=>!d.pt||d.pt.e!==d.ss"))
    S_(mouse(f"{tag} 4 E2 누름 → '=C1+E2' · 테두리 2", m, "CLICK(td(1,4))", "=C1+E2", "(d)=>!!d.pt&&d.rf===2"))
    S_(mouse(f"{tag} 5 Shift+E4 누름 → 넓히기 '=C1+E2:E4' · 테두리 2", m, f"CLICK(td(3,4),{SHIFT})", "=C1+E2:E4", "(d)=>!!d.pt&&d.rf===2"))
    # 6 함수 안 Ctrl
    S_(typed(f"{tag} 6 새로 '=SUM(' 실제 입력", m, "=SUM(", "=SUM("))
    S_(mouse(f"{tag} 6 A1 누름 → '=SUM(A1'", m, "CLICK(td(0,0))", "=SUM(A1", LIVE))
    S_(mouse(f"{tag} 6 Ctrl+A3 누름 → 쉼표 + 새 참조 '=SUM(A1,A3' · 테두리 2", m, f"CLICK(td(2,0),{CTRL})", "=SUM(A1,A3", "(d)=>!!d.pt&&d.rf===2"))
    S_(commit(f"{tag} 6 ')' + Enter → H10 수식 '=SUM(A1,A3)' · 값 42(11+31) · 화면 '42' · 아래 H11 로", m, 0, "H10", "=SUM(A1,A3)", 42, (10, 7), cdp=TYPE(")") + ENTER))
    # 7 열 머리 · 행 머리
    S_(typed(f"{tag} 7 새로 '=SUM(' 실제 입력", m, "=SUM(", "=SUM("))
    S_(mouse(f"{tag} 7 열 머리 B 누름(떼지 않음) → '=SUM(B:B' · point kind col", m, "PRESS(thc(1))", "=SUM(B:B", "(d)=>!!d.pt&&d.pt.kind==='col'"))
    S_(mouse(f"{tag} 7 열 머리 C 까지 끌고 뗌 → '=SUM(B:C'", m, "[...MOVE(thc(2)),...UP(thc(2))]", "=SUM(B:C", "(d)=>!!d.pt&&d.pt.kind==='col'&&d.rf===1"))
    S_(commit(f"{tag} 7 ')' + Enter → H10 '=SUM(B:C)' · 값 760(B 376 + C 384)", m, 0, "H10", "=SUM(B:C)", 760, (10, 7), cdp=TYPE(")") + ENTER))
    S_(typed(f"{tag} 7 새로 '=SUM(' 실제 입력(행 머리)", m, "=SUM(", "=SUM("))
    S_(mouse(f"{tag} 7 행 머리 3 누름 → '=SUM(3:3' · point kind row", m, "CLICK(thr(2))", "=SUM(3:3", "(d)=>!!d.pt&&d.pt.kind==='row'&&d.rf===1"))
    S_(commit(f"{tag} 7 ')' + Enter → H10 '=SUM(3:3)' · 값 165(31~35)", m, 0, "H10", "=SUM(3:3)", 165, (10, 7), cdp=TYPE(")") + ENTER))
    # 8 전체 선택 단추
    S_(typed(f"{tag} 8 새로 '=' 실제 입력", m, "=", "="))
    S_(step(f"{tag} 8 전체 선택 단추(th.corner) 실제 누름 → 무시: 값 '=' · 편집 이어짐 · 선택 H10 그대로(전체 선택 아님) · 초점 그대로",
            f"return OK('{m}','=',(d)=>d.sel==='H10'&&!d.pt);", cdp_js="window.__hits=[]; return J(CLICK(q('#grid th.corner')));"))
    # 10 F4
    S_(typed(f"{tag} 10 새로 '=A1' 실제 입력", m, "=A1", "=A1"))
    for i, v in enumerate(["=$A$1", "=A$1", "=$A1", "=A1"], 1):
        S_(keys_(f"{tag} 10 실제 F4 {i}번째 → '{v}' · 커서 참조 끝", m, F4, v))
    S_(commit(f"{tag} 10 Enter → H10 '=A1' · 값 11", m, 0, "H10", "=A1", 11, (10, 7), cdp=ENTER))
    # 11 못 받는 자리
    S_(typed(f"{tag} 11 새로 '=5' 실제 입력", m, "=5", "=5"))
    S_(commit(f"{tag} 11 B2 누름 → 참조를 못 받는 자리라 확정 · 이동: H10 '=5' 값 5 · 지금 칸 B2 · 편집 끝 · 초점 #editor", m, 0, "H10", "=5", 5, (1, 1), cdp_js="CLICK(td(1,1))", tx=False))
    # 13 - 로 시작
    S_(typed(f"{tag} 13 새로 '-' 실제 입력 → '-' 도 수식 자리", m, "-", "-"))
    S_(mouse(f"{tag} 13 A1 누름 → '-A1'", m, "CLICK(td(0,0))", "-A1", LIVE))
    S_(commit(f"{tag} 13 Enter → H10 '=-A1'(확정 때 = 붙임) · 값 -11", m, 0, "H10", "=-A1", -11, (10, 7), cdp=ENTER))
    # 14 다른 탭
    S_(typed(f"{tag} 14 새로 '=A1*2' 실제 입력", m, "=A1*2", "=A1*2"))
    S_(step(f"{tag} 14 탭 Q 실제 누름 → 확정(P!H10 '=A1*2' 값 22) · 탭 Q 로 · 편집 끝(다른 탭 참조 고르기는 보류)",
            "await until(()=>S.ti===1&&!S.edit,3000); await w(200); const g=CV(0,'H10'), d=D(); return (S.ti===1&&!d.edit&&g&&g.f==='=A1*2'&&g.v===22)||J({got:g,...d});",
            cdp_js="window.__hits=[]; return J(CLICK(q('#tabs [data-ti=\"1\"]')));"))
    # 15 병합
    S_(typed(f"{tag} 15 탭 M · E8 에서 '=' 실제 입력", m, "=", "=", ti=2, r=7, c=4))
    S_(mouse(f"{tag} 15 병합 칸(B2:C3) 누름 → 왼쪽 위 '=B2'", m, "CLICK(td(1,1))", "=B2", "(d)=>!!d.pt&&d.rf===1"))
    S_(commit(f"{tag} 15 Enter → M!E8 '=B2' · 값 7", m, 2, "E8", "=B2", 7, (8, 4), cdp=ENTER))
    S_(typed(f"{tag} 15 E8 에서 다시 '=' 실제 입력", m, "=", "=", ti=2, r=7, c=4))
    S_(mouse(f"{tag} 15 A1 에서 병합 칸까지 끌기 → 병합 전체를 덮는 '=A1:C3'", m, "[...PRESS(td(0,0)),...MOVE(td(1,1)),...UP(td(1,1))]", "=A1:C3", "(d)=>!!d.pt&&d.rf===1"))
    # 16 틀 고정 · 숨긴 행
    S_(typed(f"{tag} 16 탭 Z(틀 고정 A3 · 숨긴 행 5) · C10 에서 '=SUM(' 실제 입력", m, "=SUM(", "=SUM(", ti=3, r=9, c=2))
    S_(mouse(f"{tag} 16 고정 행 A1 눌러 A4 까지 끄는 중 → '=SUM(A1:A4'(고정 경계 넘음)", m, "[...PRESS(td(0,0)),...MOVE(td(3,0))]", "=SUM(A1:A4", LIVE))
    S_(mouse(f"{tag} 16 숨긴 행 5 를 넘어 A6 까지 끌고 뗌 → '=SUM(A1:A6'", m, "[...MOVE(td(5,0)),...UP(td(5,0))]", "=SUM(A1:A6", LIVE))
    S_(commit(f"{tag} 16 ')' + Enter → Z!C10 '=SUM(A1:A6)' · 값 21(숨긴 A5 포함)", m, 3, "C10", "=SUM(A1:A6)", 21, (10, 2), cdp=TYPE(")") + ENTER))

# 한쪽만
A = STEPS.append
A(typed("[칸] 9 새로 '=' 실제 입력(입력 상태)", "ed", "=", "="))
A(keys_("[칸] 9 실제 ↓ → 아래 칸 '=H11'", "ed", DOWN, "=H11", "(d)=>!!d.pt"))
A(keys_("[칸] 9 실제 Shift+→ → 넓히기 '=H11:I11'", "ed", SRIGHT, "=H11:I11", "(d)=>!!d.pt"))
A(step("[칸] 9 실제 F2 → ← → 편집 상태 · 화살표는 커서 이동: 값 '=H11:I11' 그대로 · 커서 7 · point 끝",
       "const d=D(); return (d.ed==='=H11:I11'&&d.fx==='=H11:I11'&&d.ss===7&&d.se===7&&d.ae==='editor'&&d.edit&&d.edit.mode==='edit'&&!d.pt)||J(d);", cdp=F2 + LEFT))
A(typed("[입력줄] 9 새로 '=' 실제 입력", "fx", "=", "="))
A(step("[입력줄] 9 실제 ↓ → 입력줄의 화살표는 커서 이동(참조 넣지 않음 - 코드: #fxIn keydown 에 화살표 point 없음) · 값 '=' 그대로 · 편집 이어짐",
       "const d=D(); return (d.ed==='='&&d.fx==='='&&d.ae==='fxIn'&&d.edit&&!d.pt)||J(d);", cdp=DOWN))
A(typed("[입력줄] 12 새로 '=1+' 실제 입력(입력줄에서 치기 시작 = S.edit 시작)", "fx", "=1+", "=1+"))
A(mouse("[입력줄] 12 C2 누름 → '=1+C2' 가 두 입력칸에 · 초점 #fxIn 그대로", "fx", "CLICK(td(1,2))", "=1+C2", LIVE))
A(commit("[입력줄] 12 Enter → H10 '=1+C2' · 값 24", "fx", 0, "H10", "=1+C2", 24, (10, 7), cdp=ENTER))
A(step("[입력줄] 12 '=A2' 치고 이름 칸(#nameBox) 으로 초점 옮김(blur) → 확정: H10 '=A2' 값 21 · 편집 끝",
       "q('#nameBox').focus(); await until(()=>!S.edit,3000); await w(200); const g=CV(0,'H10'), d=D(); return (!d.edit&&g&&g.f==='=A2'&&g.v===21)||J({got:g,...d});",
       pre=begin("fx", 0, 9, 7), cdp=TYPE("=A2")))
A(typed("[칸] 15 병합 칸 M!B2(B2:C3) 를 고치며 '=' 실제 입력", "ed", "=", "=", ti=2, r=1, c=1))
A(keys_("[칸] 15 실제 ↓ → 병합 끝(3행) 다음 '=B4'", "ed", DOWN, "=B4", "(d)=>!!d.pt"))
A(typed("[칸] 16 탭 Z · B4 에서 '=' 실제 입력", "ed", "=", "=", ti=3, r=3, c=1))
A(keys_("[칸] 16 실제 ↓ → 숨긴 행 5 를 건너 '=B6'", "ed", DOWN, "=B6", "(d)=>!!d.pt"))

# 17 칸 안 편집 중 입력줄 글 가운데 누르기(협업 요청) - 누를 x = 입력줄 왼쪽 + 테두리 + 안쪽 여백 + 앞 6글자('=SUM(A') 너비(캔버스로 잼) - scrollLeft
FXCLK = r"""window.__hits=[]; const t=ED().value, k=6, f=fx(), cs=getComputedStyle(f), b=f.getBoundingClientRect();
const cv=document.createElement('canvas').getContext('2d'); cv.font=cs.fontStyle+' '+cs.fontWeight+' '+cs.fontSize+' '+cs.fontFamily;
const x=b.left+f.clientLeft+parseFloat(cs.paddingLeft)+cv.measureText(t.slice(0,k)).width-f.scrollLeft, lh=parseFloat(cs.lineHeight)||17, y=b.top+f.clientTop+parseFloat(cs.paddingTop)+lh/2;
const h=document.elementFromPoint(x,y); window.__fxc={k,x:Math.round(x),y:Math.round(y),len:t.length,hit:h?(h.id||h.tagName):null,font:cv.font,before:{ae:ae(),fx:f.value}};
return J([MS('mouseMoved',x,y),MS('mousePressed',x,y,{button:'left',buttons:1,clickCount:1}),{...MS('mouseReleased',x,y,{button:'left',buttons:0,clickCount:1}),wait:400}]);"""
FXJS = r"""const d=D(), c=window.__fxc, n=fx().value.length;
return (c.before.ae==='editor'&&d.ae==='fxIn'&&Math.abs(d.ss-c.k)<=1&&d.ss!==n&&d.fx===d.ed&&d.ed==='=SUM(A1,B2)'&&!!d.edit)||J({...d,click:c,len:n,wantNear:c.k});"""
A(typed("[칸] 17 H10 칸 안 편집기에 '=SUM(A1,B2)' 실제 입력 → 입력줄 값도 같음", "ed", "=SUM(A1,B2)", "=SUM(A1,B2)"))
A(step("[칸] 17 입력줄 글 가운데(6글자 '=SUM(A' 뒤 자리)를 실제 마우스로 누름(두 값이 이미 같음) → 초점 #fxIn · selectionStart ≈ 6(±1 · 끝 11 이 아님) · #fxIn 값 = 칸 편집기 값 · 편집 이어짐",
       FXJS, cdp_js=FXCLK))
A(typed("[칸] 17 다시 H10 칸 안 편집기에 '=SUM(A1,B2)' 실제 입력", "ed", "=SUM(A1,B2)", "=SUM(A1,B2)"))
A(step("[칸] 17 입력줄 값을 어긋나게('' - 예전 값) 해 두고 같은 자리를 실제 마우스로 누름 → 같은 판정(초점 #fxIn · selectionStart ≈ 6 · 끝이 아님 · #fxIn 값 = 칸 편집기 값)",
       FXJS, pre="fx().value=''; await w(80); return true;", cdp_js=FXCLK))

SHEET = "/studio/sheet.html?deck=zsheetpt"
CLEAN = r"""const r={}; r.del=!!(await (await fetch('/api/decks',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({action:'delete',id:'zsheetpt'})})).json()).ok;
localStorage.removeItem('sheetZoom-zsheetpt');
const lst=await (await fetch('/api/decks',{cache:'no-store'})).text(); r.left=lst.includes('"zsheetpt"')?'listed':'gone';
return (r.del&&r.left==='gone')||JSON.stringify(r);"""

doc = {"base": "http://127.0.0.1:5667", "timeout": 600, "pages": [
    {"url": "/studio/#tbltest/1", "wait": 2500, "steps": [{"name": "칸 고르기 시험 시트 만들기(zsheetpt - 탭 P · Q · M 병합 · Z 틀 고정 + 숨긴 행)", "js": MAKE}]},
    {"url": SHEET, "wait": 2500, "steps": STEPS},
    {"url": "/studio/#tbltest/1", "wait": 2500, "steps": [{"name": "정리 - 덱 zsheetpt 지움 · sheetZoom 지움 · /api/decks 목록에 없음", "js": CLEAN}]},
]}
out.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
print("ok", out, "steps", sum(len(p["steps"]) for p in doc["pages"]))
