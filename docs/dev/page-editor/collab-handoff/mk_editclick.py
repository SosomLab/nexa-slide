# 시트 칸 편집 중 편집기 다시 누르기(개발 a6ae9db 0.26.37 · 보완 89fd44e) → studio/tests/scenarios/editclick_test.json
#   사용자 보고: 칸을 두 번 눌러 편집을 연 뒤 다시 누르면 캐럿이 옮겨지거나 글이 골라지는 대신 편집이 닫혔다(onGridDown 이 편집기 누름을 칸 누름으로 처리)
#   1 글 30% 자리 누름 = 캐럿 이동 · 2 글 안에서 아래 두 칸까지 끌기 = 글 고르기 · 3 두 번 = 낱말 · 세 번 = 줄 전체
#   4 옆 칸 위로 넘친 편집기 오른쪽 끝 누름 · 5 칸 오른쪽 아래 모서리(채우기 핸들 자리) 누름 · 두 번(89fd44e) · 6 '=A1+' 뒤 편집기 누름 = 참조 아님 · ← = 캐럿
#   7 편집기 오른쪽 클릭 = 칸 메뉴 없음(대조: 편집 밖 칸 오른쪽 클릭은 메뉴) · 8 입력줄(#fxIn) ↔ 칸 안 편집기(#editor) 오가기
# 키 · 마우스 · 글자는 모두 CDP 실제 입력. 편집기 안 좌표는 #editor 의 getBoundingClientRect + 테두리 + 안쪽 여백 + 캔버스로 잰 글 너비 - scrollLeft
# 단계마다: 앞 단계 상태에 기대지 않게 pre 에서 RESET(편집 끝 · 메뉴 걷기 · 칸 값 되돌림 · 스크롤 처음 · 칸 고름) → 두 번 눌러 열기 → 동작 → Esc 정리(편집 끝 · 칸 값 그대로)
# 덤프 D() = 편집기 값(ed) · 입력줄 값(fx) · selectionStart/End(ss · se) · 길이(len) · activeElement(ae) · S.edit · point(pt) · 선택(sel) · 누른 점 판정(hit) · 채우기 핸들 숨김(fh) · 메뉴(menu) · 칸 값 바뀜(chg)
# 덱 = zeditclk(이 시나리오 전용) - 탭 E: A1 = 5 · B2 = 긴 글 · B3 · B4 = 짧은 글(채우기 · 끌기 확인용) · B10 = 'abc'. 끝에 지운다.
# 쪽: P0 덱 만들기 → P1 단계 1 ~ 8 → P2 정리
#   python mk_editclick.py [--out <json>]
import json
import sys
from pathlib import Path

SC = Path(__file__).resolve().parents[4] / "studio" / "tests" / "scenarios"
out = Path(sys.argv[sys.argv.index("--out") + 1]) if "--out" in sys.argv else SC / "editclick_test.json"

LONG = "alpha beta gamma delta epsilon zeta eta theta"
CELLS = {"A1": 5, "B2": LONG, "B3": "b3", "B4": "b4", "B10": "abc"}
DECK = {"id": "zeditclk", "title": "편집기 다시 누르기", "kind": "sheet", "slides": [], "sheets": [
    {"id": "t01", "name": "E", "cells": CELLS},
]}

MAKE = r"""const put=async(id,d)=>(await fetch('/api/deck/'+id+'?force=1',{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)})).status;
const a=await put('zeditclk',__DECK__);
localStorage.removeItem('sheetZoom-zeditclk');
return a===200||'put '+a;""".replace("__DECK__", json.dumps(DECK, ensure_ascii=False))

# 공용 - 모든 시트 단계(pre · cdpJs · js) 앞에 붙인다
PRE = r"""const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s); const qa=(s)=>[...document.querySelectorAll(s)]; const J=(o)=>JSON.stringify(o);
await until(()=>window.NexaSheet&&NexaSheet.S&&NexaSheet.S.deck&&q('#fxIn')&&q('#editor')&&document.body.dataset.ready==='1',15000);
const N=NexaSheet, X=N.x, S=N.S, ED=()=>X.ED(), fx=()=>q('#fxIn'), BASE=__BASE__;
const ae=()=>{const a=document.activeElement; return a?(a.id||a.tagName):null;};
const EL=()=>document.activeElement===fx()?fx():ED();
const CV=(k)=>{const c=S.deck.sheets[0].cells[k]; return c===undefined?null:(c&&typeof c==='object'?(c.f||c.v):c);};
const CELLS=()=>{const o={}; for(const [k,v] of Object.entries(S.deck.sheets[0].cells)) o[k]=(v&&typeof v==='object')?(v.f||v.v):v; return J(o);};
const td=(r,c)=>q('#grid td[data-r="'+r+'"][data-c="'+c+'"]');
const FH=()=>{const h=q('#fillHandle'); return !h||h.hidden||getComputedStyle(h).display==='none';};
const D=()=>{const el=EL(), p=S.edit&&S.edit.point; return {ed:ED().value, fx:fx().value, ss:el.selectionStart, se:el.selectionEnd, len:el.value.length, ae:ae(), edit:S.edit?{r:S.edit.r,c:S.edit.c,mode:S.edit.mode}:null, pt:p?{s:p.s,e:p.e,kind:p.kind}:null, sel:X.rangeName(S.sel), cur:[S.cur.r,S.cur.c], hit:window.__hit||null, at:window.__at||null, fh:FH(), menu:qa('.menu').length, chg:CELLS()!==J(BASE)};};
const OK=(c)=>{const d=D(); return (!!c(d))||J(d);};
const KEEP=(d,r,c,v)=>!!d.edit&&d.edit.r===r&&d.edit.c===c&&d.ae==='editor'&&d.ed===v&&!d.chg;
const RESET=async(r,c)=>{ qa('.menu').forEach(m=>m.remove()); if(document.activeElement===fx()) fx().blur(); await w(60); if(S.edit) X.endEdit(false); await w(60);
 if(S.ti!==0){ X.switchTab(0); await until(()=>S.ti===0,3000); await w(300); }
 if(CELLS()!==J(BASE)){ X.mutate(()=>{ const cs=X.sheet().cells; for(const k of Object.keys(cs)) if(!(k in BASE)) delete cs[k]; for(const [k,v] of Object.entries(BASE)) cs[k]=v; }); await w(200); }
 const gw=q('#gridWrap'); if(gw){ gw.scrollTo(0,0); await w(120); }
 X.selectCell(r,c); X.focusGrid(); await w(150); window.__hit=null; window.__at=null; return true; };
const MS=(type,x,y,o)=>({method:'Input.dispatchMouseEvent',params:{type,x:Math.round(x),y:Math.round(y),...(o||{})}});
const HIT=(x,y)=>{const h=document.elementFromPoint(x,y); window.__hit=h?(h.id||String(h.className)||h.tagName):'null'; window.__at={x:Math.round(x),y:Math.round(y)}; return window.__hit;};
const MID=(e)=>{const b=e.getBoundingClientRect(); return {x:b.left+b.width/2,y:b.top+b.height/2};};
const TX=(el,k)=>{const cs=getComputedStyle(el), b=el.getBoundingClientRect(), cv=document.createElement('canvas').getContext('2d'); cv.font=cs.fontStyle+' '+cs.fontWeight+' '+cs.fontSize+' '+cs.fontFamily;
 const x0=b.left+el.clientLeft+parseFloat(cs.paddingLeft)-el.scrollLeft; return {x:x0+cv.measureText(el.value.slice(0,k)).width, y:b.top+b.height/2, x0, tw:cv.measureText(el.value).width};};
const CLK=(x,y,n,btn)=>{ btn=btn||'left'; const bs=btn==='right'?2:1, ev=[MS('mouseMoved',x,y)]; for(let i=1;i<=(n||1);i++){ ev.push(MS('mousePressed',x,y,{button:btn,buttons:bs,clickCount:i})); ev.push({...MS('mouseReleased',x,y,{button:btn,buttons:0,clickCount:i}),wait:i===(n||1)?400:60}); } return ev; };
"""

PRE = PRE.replace("__BASE__", json.dumps(CELLS, ensure_ascii=False))


def key(k, code, vk, mod=0, text=None, wait=350):
    """CDP 실제 키 한 번(누름 + 뗌). text 가 있으면 keyDown(글자 이벤트), 없으면 rawKeyDown(화살표 · Esc)."""
    down = {"type": "keyDown" if text else "rawKeyDown", "key": k, "code": code, "windowsVirtualKeyCode": vk, "nativeVirtualKeyCode": vk, "modifiers": mod}
    if text:
        down["text"] = text
        down["unmodifiedText"] = text
    return [{"method": "Input.dispatchKeyEvent", "params": down},
            {"method": "Input.dispatchKeyEvent", "params": {"type": "keyUp", "key": k, "code": code, "windowsVirtualKeyCode": vk, "nativeVirtualKeyCode": vk, "modifiers": mod}, "wait": wait}]


LEFT = key("ArrowLeft", "ArrowLeft", 37)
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


def opened(tag, r, c, v):
    """두 번 눌러 열기 - RESET 뒤 칸 가운데를 실제 마우스로 두 번(clickCount 1 · 2) → S.edit · mode 'edit' · 값 = 칸 값 · 초점 #editor. 끝에 600ms 쉼"""
    js = (f"await until(()=>S.edit&&S.edit.r==={r}&&S.edit.c==={c}&&ED().classList.contains('on'),3000); await w(600);"
          f" return OK((d)=>KEEP(d,{r},{c},{jq(v)})&&d.edit.mode==='edit'&&d.ss===d.len);")
    return step(f"{tag} 열기 - 칸 {chr(65 + c)}{r + 1} 실제 두 번 누름 → 편집(mode edit) · 값 그대로 · 캐럿 끝 · 초점 #editor(600ms 쉼)", js,
                pre=f"return await RESET({r},{c});",
                cdp_js=f"const p=MID(td({r},{c})); HIT(p.x,p.y); return J(CLK(p.x,p.y,2));")


def clean(tag):
    """정리 - Esc 실제 입력 → 편집 끝 · 칸 값 모두 그대로 · 메뉴 없음"""
    js = "await until(()=>!S.edit,2000); await w(100); const d=D(); qa('.menu').forEach(m=>m.remove()); return (!d.edit&&!d.chg&&!d.menu)||J(d);"
    return step(f"{tag} 정리 - Esc → 편집 끝 · 칸 값 모두 그대로(확정 없음) · 메뉴 없음", js, cdp=ESC)


B2 = (1, 1)
STEPS = []
A = STEPS.append

# 1 글 30% 자리 한 번 누름 = 캐럿 이동
A(opened("[1]", *B2, LONG))
A(step("[1] 글 왼쪽 30% 자리 실제 한 번 누름 → 편집 유지 · mode edit · 0 < selectionStart = selectionEnd < 글 길이 · 초점 #editor · 칸 값 그대로",
       f"return OK((d)=>KEEP(d,1,1,{jq(LONG)})&&d.edit.mode==='edit'&&d.ss>0&&d.ss<d.len&&d.ss===d.se&&d.hit==='editor');",
       cdp_js="const e=ED(), t=TX(e,0), x=t.x0+t.tw*0.3; HIT(x,t.y); return J(CLK(x,t.y,1));"))
A(clean("[1]"))

# 2 글 안 왼쪽 +5px 에서 아래 두 칸(B4) 위까지 끌기 = 글 고르기
A(opened("[2]", *B2, LONG))
A(step("[2] 글 안 왼쪽 +5px 에서 눌러 아래 두 칸(B4) 위까지 끌고 놓음 → selectionStart < selectionEnd · 편집 유지 · 선택(S.sel) B2 그대로",
       f"return OK((d)=>KEEP(d,1,1,{jq(LONG)})&&d.ss<d.se&&d.sel==='B2'&&d.hit==='editor');",
       cdp_js=("const e=ED(), t=TX(e,0), x=t.x0+5, y=t.y; HIT(x,y); const p=MID(td(3,1));"
               " const ev=[MS('mouseMoved',x,y),{...MS('mousePressed',x,y,{button:'left',buttons:1,clickCount:1}),wait:150}];"
               " for(let i=1;i<=6;i++){ ev.push({...MS('mouseMoved',x+(p.x-x)*i/6,y+(p.y-y)*i/6,{button:'left',buttons:1}),wait:60}); }"
               " ev.push({...MS('mouseReleased',p.x,p.y,{button:'left',buttons:0,clickCount:1}),wait:400}); return J(ev);")))
A(clean("[2]"))

# 3 두 번 = 낱말 · 세 번 = 줄 전체
GI = LONG.index("gamma")
A(opened("[3a]", *B2, LONG))
A(step(f"[3a] 글 위 낱말 'gamma'(글자 {GI} ~ {GI + 5}) 가운데를 실제 두 번 누름 → 낱말이 골라짐(selectionStart < selectionEnd · 0 ~ 끝 전체가 아님) · 편집 유지",
       f"return OK((d)=>KEEP(d,1,1,{jq(LONG)})&&d.ss<d.se&&!(d.ss===0&&d.se===d.len)&&d.hit==='editor');",
       cdp_js=f"const t=TX(ED(),{GI + 2}); HIT(t.x,t.y); return J(CLK(t.x,t.y,2));"))
A(clean("[3a]"))
A(opened("[3b]", *B2, LONG))
A(step("[3b] 같은 자리를 실제 세 번 누름 → 줄 전체가 골라짐(selectionStart 0 · selectionEnd = 글 길이) · 편집 유지",
       f"return OK((d)=>KEEP(d,1,1,{jq(LONG)})&&d.ss===0&&d.se===d.len&&d.hit==='editor');",
       cdp_js=f"const t=TX(ED(),{GI + 2}); HIT(t.x,t.y); return J(CLK(t.x,t.y,3));"))
A(clean("[3b]"))

# 4 옆 칸 위로 넘친 편집기의 오른쪽 끝 -10px
A(opened("[4]", *B2, LONG))
A(step("[4] 옆 칸 위로 넘친 편집기 오른쪽 끝 -10px(칸 B2 오른쪽 밖) 실제 누름 → 누른 점 판정 = editor · 편집 유지 · 초점 #editor · 칸 값 그대로",
       f"return OK((d)=>KEEP(d,1,1,{jq(LONG)})&&d.hit==='editor'&&window.__over===true);",
       cdp_js=("const b=ED().getBoundingClientRect(), x=b.right-10, y=b.top+b.height/2; window.__over=x>td(1,1).getBoundingClientRect().right;"
               " HIT(x,y); return J(CLK(x,y,1));")))
A(clean("[4]"))

# 5 칸 오른쪽 아래 모서리(채우기 핸들 자리) - 89fd44e 가 있어야 통과
CORNER = ("const c=td(1,1).getBoundingClientRect(), b=ED().getBoundingClientRect();"
          " const x=Math.min(c.right+2,b.right-3), y=Math.min(c.bottom+2,b.bottom-3); window.__fh0=FH(); HIT(x,y);")
FIVE = f"return OK((d)=>KEEP(d,1,1,{jq(LONG)})&&d.hit==='editor'&&d.fh&&window.__fh0===true&&!d.chg);"
A(opened("[5a](89fd44e)", *B2, LONG))
A(step("[5a](89fd44e) 칸 B2 오른쪽 아래 모서리 +2px(편집기 안으로 맞춤) 실제 한 번 누름 → 편집 유지 · 채우기 없음(칸 값 모두 그대로) · #fillHandle hidden(누르기 전 · 뒤) · 누른 점 = editor",
       FIVE, cdp_js=CORNER + " return J(CLK(x,y,1));"))
A(clean("[5a](89fd44e)"))
A(opened("[5b](89fd44e)", *B2, LONG))
A(step("[5b](89fd44e) 같은 모서리를 실제 두 번 누름 → 편집 유지 · 아래로 자동 채우기 없음(B3 · B4 그대로) · #fillHandle hidden · 누른 점 = editor",
       FIVE, cdp_js=CORNER + " return J(CLK(x,y,2));"))
A(clean("[5b](89fd44e)"))

# 6 '=A1+' 친 뒤 편집기 글 가운데 누름 = 참조 아님 · ← = 캐럿 이동
A(step("[6] 빈 칸 D8 을 고르고 '=A1+' 실제 입력 → 편집 시작(mode enter) · 값 '=A1+'",
       "return OK((d)=>!!d.edit&&d.edit.r===7&&d.edit.c===3&&d.edit.mode==='enter'&&d.ed==='=A1+'&&d.ae==='editor');",
       pre="return await RESET(7,3);", cdp=TYPE("=A1+")))
A(step("[6] 편집기 글 가운데(2글자 '=A' 뒤)를 실제 누름 → 참조가 들어가지 않음(값 '=A1+' 그대로) · S.edit.point null · mode edit · 캐럿이 글 가운데(끝 아님)",
       "const d=D(); window.__ss6=d.ss; return (d.ed==='=A1+'&&d.fx==='=A1+'&&!d.pt&&!!d.edit&&d.edit.mode==='edit'&&d.ss===d.se&&d.ss>0&&d.ss<4&&d.ae==='editor'&&d.hit==='editor')||J(d);",
       cdp_js="const t=TX(ED(),2); HIT(t.x,t.y); return J(CLK(t.x,t.y,1));"))
A(step("[6] 실제 ← → 캐럿 한 칸 왼쪽(참조 넣기 아님) · 값 '=A1+' 그대로 · point null",
       "const d=D(); return (d.ed==='=A1+'&&!d.pt&&!!d.edit&&d.ss===window.__ss6-1&&d.ss===d.se&&d.ae==='editor')||J({...d,ss6:window.__ss6});",
       cdp=LEFT))
A(clean("[6]"))

# 7 편집기 위 오른쪽 클릭 = 칸 메뉴 없음(메뉴 = NexaShell openMenu 의 body > .menu · sheet.js gridMenu 는 td · th 위에서만)
A(opened("[7]", *B2, LONG))
A(step("[7] 편집기 글 위에서 실제 오른쪽 클릭 → 편집 유지 · 초점 #editor · 칸 메뉴(.menu) 뜨지 않음 · 칸 값 그대로",
       f"await w(200); return OK((d)=>KEEP(d,1,1,{jq(LONG)})&&d.menu===0&&d.hit==='editor');",
       cdp_js="const e=ED(), t=TX(e,0), x=t.x0+t.tw*0.5; HIT(x,t.y); return J(CLK(x,t.y,1,'right'));"))
A(clean("[7]"))
A(step("[7] 대조 - 편집 밖에서 칸 F6 실제 오른쪽 클릭 → 칸 메뉴(.menu)가 뜸(선택자 확인) · 편집 없음",
       "await until(()=>qa('.menu').length>0,2000); const d=D(); qa('.menu').forEach(m=>m.remove()); return (d.menu>0&&!d.edit)||J(d);",
       pre="return await RESET(5,5);", cdp_js="const p=MID(td(5,5)); HIT(p.x,p.y); return J(CLK(p.x,p.y,1,'right'));"))
A(clean("[7] 대조"))

# 8 입력줄(#fxIn) ↔ 칸 안 편집기(#editor)
A(step("[8a] B10 을 고르고 입력줄 글 끝을 실제 누름 → 'X' 실제 입력 → 편집 시작 · 초점 #fxIn · 두 글 'abcX'",
       "return OK((d)=>!!d.edit&&d.edit.r===9&&d.edit.c===1&&d.ae==='fxIn'&&d.fx==='abcX'&&d.ed==='abcX'&&d.hit==='fxIn');",
       pre="return await RESET(9,1);",
       cdp_js="const t=TX(fx(),fx().value.length), x=t.x+4; HIT(x,t.y); return J([...CLK(x,t.y,1),{method:'Input.insertText',params:{text:'X'},wait:350}]);"))
A(step("[8a] 칸 안 편집기 글 가운데를 실제 누름 → 편집 유지 · 초점 #editor · 두 글 같음 'abcX'",
       "return OK((d)=>!!d.edit&&d.edit.r===9&&d.edit.c===1&&d.ae==='editor'&&d.ed==='abcX'&&d.fx==='abcX'&&d.hit==='editor');",
       cdp_js="const t=TX(ED(),2); HIT(t.x,t.y); return J(CLK(t.x,t.y,1));"))
A(clean("[8a]"))
A(opened("[8b]", 9, 1, "abc"))
A(step("[8b] 칸 안 편집기에 'Y' 실제 입력 → 두 글 'abcY'",
       "return OK((d)=>!!d.edit&&d.ae==='editor'&&d.ed==='abcY'&&d.fx==='abcY');", cdp=TYPE("Y")))
A(step("[8b] 입력줄 글 가운데를 실제 누름 → 편집 유지 · 초점 #fxIn · 두 글 같음 'abcY'",
       "return OK((d)=>!!d.edit&&d.edit.r===9&&d.edit.c===1&&d.ae==='fxIn'&&d.fx==='abcY'&&d.ed==='abcY'&&d.hit==='fxIn');",
       cdp_js="const t=TX(fx(),2); HIT(t.x,t.y); return J(CLK(t.x,t.y,1));"))
A(clean("[8b]"))

SHEET = "/studio/sheet.html?deck=zeditclk"
CLEAN = r"""const r={}; r.del=!!(await (await fetch('/api/decks',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({action:'delete',id:'zeditclk'})})).json()).ok;
localStorage.removeItem('sheetZoom-zeditclk');
const lst=await (await fetch('/api/decks',{cache:'no-store'})).text(); r.left=lst.includes('"zeditclk"')?'listed':'gone';
return (r.del&&r.left==='gone')||JSON.stringify(r);"""

doc = {"base": "http://127.0.0.1:5667", "timeout": 600, "pages": [
    {"url": "/studio/#tbltest/1", "wait": 2500, "steps": [{"name": "편집기 다시 누르기 시험 시트 만들기(zeditclk - 탭 E · B2 긴 글)", "js": MAKE}]},
    {"url": SHEET, "wait": 2500, "steps": STEPS},
    {"url": "/studio/#tbltest/1", "wait": 2500, "steps": [{"name": "정리 - 덱 zeditclk 지움 · sheetZoom 지움 · /api/decks 목록에 없음", "js": CLEAN}]},
]}
out.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
print("ok", out, "steps", sum(len(p["steps"]) for p in doc["pages"]))
