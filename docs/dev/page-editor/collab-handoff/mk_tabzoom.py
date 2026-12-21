# 시트 배율을 탭마다(0.26.42 · 개발 bb3fb48 · studio/sheet.js setZoom · applyTabZoom · zoomFit · keepZoom) → studio/tests/scenarios/tabzoom_test.json
#   setZoom = 지금 탭 zoom(% 정수 · 100% 는 필드 지움) + S.dirty + 자동 저장 · 탭을 바꾸면 renderGrid 첫머리 applyTabZoom 이 그 탭 배율(없으면 100%)
#   탭 복제 = 배율 복사 · 새 탭 = 100% · Ctrl+Z 는 배율을 되돌리지 않음(HIST apply keepZoom) · deckdiff TAB_EXTRA 에 zoom 없음(변경 원장 건수 그대로)
#   localStorage sheetZoom-<id> 기억 없음 · 배율 표시(#zoomPct) 메뉴 400~25% · '선택 영역에 맞춤' · '사용자 지정…'(10~400 밖 = 알림) · ?preview= 는 탭 값을 처음 값으로만(문서 · dirty 그대로)
#   XLSX 는 탭마다 zoomScale 로 왕복(서버 API · Office 없음)
# 키 · 마우스 · 글자는 CDP 실제 입력(Input.dispatchMouseEvent · dispatchKeyEvent · insertText). 좌표는 cdpJs 에서 getBoundingClientRect(가려지면 hits 에 가린 요소)
#   준비(탭 옮기기 · 범위 고르기 · 다른 탭 배율 맞추기)만 pre 에서 API 로 한다. 메뉴 항목은 열린 .menu 의 button 글(✓ 뺀 것)로 찾아 실제로 누른다
# 단계 = [1] 탭 둘 150 ↔ 100 · 저장본 [2] 셀 고침 → 75% → Ctrl+Z(셀만 되돌고 배율 그대로 · 원장 latest 그대로) [3] 선택 영역에 맞춤 B2:H40 · 사용자 지정 5(알림) · 10 · 10% 에서 그린 tr 수 상한
#   [4] 탭 복제 = 같은 배율 · 새 탭 = 100% [7] 150% 에서 칸 누름 · 채우기 핸들 자리 · 끌어 채우기 · #acBox 자리 [5] 탭마다 다른 배율 XLSX 왕복 [8] 배율 100 으로 되돌림
#   [6] 미리 보기(?preview=engine:basic - sheetpv · fxbar 시나리오와 같은 주소) 배율 바꿔도 dirty · 탭 zoom · 저장 요청 없음 → 정리(덱 · 가져온 문서 지움)
# 덱 = zsheetzoom(이 시나리오 전용) - 탭 A(t01: A1 · B2 'x' · H40 = 범위 끝) · B(t02). 끝에 지운다.
#   python mk_tabzoom.py [--out <json>]
import json
import sys
from pathlib import Path

SC = Path(__file__).resolve().parents[4] / "studio" / "tests" / "scenarios"
out = Path(sys.argv[sys.argv.index("--out") + 1]) if "--out" in sys.argv else SC / "tabzoom_test.json"

ID = "zsheetzoom"
DECK = {"id": ID, "title": "탭마다 배율", "kind": "sheet", "slides": [], "sheets": [
    {"id": "t01", "name": "A", "cells": {"A1": "zoom", "B2": "x", "H40": 1}},
    {"id": "t02", "name": "B", "cells": {"A1": 2}},
]}

MAKE = r"""const put=async(id,d)=>(await fetch('/api/deck/'+id+'?force=1',{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)})).status;
const a=await put('__ID__',__DECK__);
sessionStorage.removeItem('tz_imp');
return a===200||'put '+a;""".replace("__DECK__", json.dumps(DECK, ensure_ascii=False)).replace("__ID__", ID)

# 공용 - 모든 시트 단계(pre · cdpJs · js) 앞에 붙인다
PRE = r"""const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s); const qa=(s)=>[...document.querySelectorAll(s)]; const J=(o)=>JSON.stringify(o);
await until(()=>window.NexaSheet&&NexaSheet.S&&NexaSheet.S.deck&&q('#fxIn')&&q('#zoomPct')&&document.body.dataset.ready==='1',15000);
const N=NexaSheet, X=N.x, S=N.S, ED=()=>X.ED(), G=X.G, ID='__ID__';
const ae=()=>{const a=document.activeElement; return a?(a.id||a.tagName):null;};
const td=(r,c)=>q('#grid td[data-r="'+r+'"][data-c="'+c+'"]');
const tabB=(i)=>q('#tabs [data-ti="'+i+'"]');
const PCT=()=>q('#zoomPct').textContent.trim();
const ZF=()=>{const z=q('#gridIn').style.zoom; return z||'';};
const ZOOMS=(d)=>((d||S.deck).sheets||[]).map(t=>('zoom' in t)?t.zoom:null);
const LSZ=()=>Object.keys(localStorage).filter(k=>/sheetZoom/.test(k));
const TOAST=()=>{const t=q('#toast'); return t&&t.classList.contains('show')?t.textContent:null;};
const clrT=()=>{const t=q('#toast'); if(t){ t.textContent=''; t.classList.remove('show'); }};
const closeM=()=>qa('.menu').forEach(m=>m.remove());
const lastMenu=()=>{const ms=qa('.menu:not(.nx-color)'); return ms[ms.length-1]||null;};
const MENU=()=>{const m=lastMenu(); return m?[...m.querySelectorAll('button[data-i]')].map(b=>b.textContent):null;};
const MBTN=(t)=>{const m=lastMenu(); return m?[...m.querySelectorAll('button[data-i]')].find(b=>b.textContent.replace(/^✓ /,'').replace(/›$/,'')===t)||null:null;};
const CELL=(ti,k)=>{const c=S.deck.sheets[ti].cells[k]; return c===undefined?null:(c&&typeof c==='object'?(c.f||c.v):c);};
const saved=async()=>{ await until(()=>!S.dirty,10000); await w(400); return !S.dirty; };
const srv=async(id)=>await (await fetch('/api/deck/'+(id||ID),{cache:'no-store'})).json();
const LED=async()=>{const r=await (await fetch('/api/changes/'+ID+'?limit=5',{cache:'no-store'})).json(); return r&&r.latest;};
const TAB=async(i)=>{ closeM(); if(S.edit) X.endEdit(true); if(S.ti!==i){ X.switchTab(i); await until(()=>S.ti===i,3000); await w(300); } return S.ti===i; };
const MS=(type,x,y,o)=>({method:'Input.dispatchMouseEvent',params:{type,x:Math.round(x),y:Math.round(y),...(o||{})}});
const SAME=(h,e)=>{ if(!h) return false; if(h===e||e.contains(h)) return true; const t=h.closest&&h.closest('td[data-r]'); return !!t&&t.tagName===e.tagName&&t.dataset.r===e.dataset.r&&t.dataset.c===e.dataset.c; };
const PT=(e)=>{ if(!e) return {x:1,y:1,hit:'none'}; const b=e.getBoundingClientRect(); for(const [fx_,fy] of [[.5,.5],[.3,.5],[.7,.5],[.5,.3],[.5,.7]]){ const x=b.left+b.width*fx_, y=b.top+b.height*fy; if(SAME(document.elementFromPoint(x,y),e)) return {x,y,hit:'ok'}; } const x=b.left+b.width/2, y=b.top+b.height/2, h=document.elementFromPoint(x,y); return {x,y,hit:'covered:'+(h?(h.id||String(h.className)||h.tagName):'null')}; };
const MP=(e)=>{const p=PT(e); (window.__hits=window.__hits||[]).push(p.hit); return p;};
const CLICK=(e,btn)=>{const p=MP(e); btn=btn||'left'; const bs=btn==='right'?2:1; return [MS('mouseMoved',p.x,p.y),MS('mousePressed',p.x,p.y,{button:btn,buttons:bs,clickCount:1}),{...MS('mouseReleased',p.x,p.y,{button:btn,buttons:0,clickCount:1}),wait:450}];};
const PRESS=(e)=>{const p=MP(e); return [MS('mouseMoved',p.x,p.y),{...MS('mousePressed',p.x,p.y,{button:'left',buttons:1,clickCount:1}),wait:200}];};
const MOVE=(e)=>{const p=MP(e); return [{...MS('mouseMoved',p.x-1,p.y-1,{button:'left',buttons:1}),wait:120},{...MS('mouseMoved',p.x,p.y,{button:'left',buttons:1}),wait:300}];};
const UP=(e)=>{const p=MP(e); return [{...MS('mouseReleased',p.x,p.y,{button:'left',buttons:0,clickCount:1}),wait:500}];};
const MPICK=(t)=>{const b=MBTN(t); window.__miss=b?null:t; return b?CLICK(b):[MS('mouseMoved',1,1)];};
const NEAR=(a,b,d)=>Math.abs(a-b)<=(d||2);
""".replace("__ID__", ID)


def key(k, code, vk, mod=0, text=None, wait=450):
    """CDP 실제 키 한 번(누름 + 뗌). text 가 있으면 keyDown(글자 이벤트), 없으면 rawKeyDown(Ctrl 조합 · Esc)."""
    down = {"type": "keyDown" if text else "rawKeyDown", "key": k, "code": code, "windowsVirtualKeyCode": vk, "nativeVirtualKeyCode": vk, "modifiers": mod}
    if text:
        down["text"] = text
        down["unmodifiedText"] = text
    return [{"method": "Input.dispatchKeyEvent", "params": down},
            {"method": "Input.dispatchKeyEvent", "params": {"type": "keyUp", "key": k, "code": code, "windowsVirtualKeyCode": vk, "nativeVirtualKeyCode": vk, "modifiers": mod}, "wait": wait}]


ENTER = key("Enter", "Enter", 13, text="\r", wait=500)
ESC = key("Escape", "Escape", 27, wait=400)
CTRLZ = key("z", "KeyZ", 90, 2, wait=600)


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


MENU_ITEMS = ["400%", "200%", "150%", "125%", "100%", "90%", "75%", "50%", "25%", "선택 영역에 맞춤", "사용자 지정…"]


def zoom_open(tag, pre=None):
    """배율 표시(#zoomPct) 실제 누름 → 메뉴 11항목(400~25% · 선택 영역에 맞춤 · 사용자 지정…) · 지금 배율에 ✓"""
    js = (f"await w(150); const m=MENU(), want={jq(MENU_ITEMS)}, now=PCT();"
          " const plain=m?m.map(t=>t.replace(/^✓ /,'')):null, on=m?m.filter(t=>/^✓ /.test(t)).map(t=>t.slice(2)):null;"
          " const onOk=want.includes(now)?(J(on)===J([now])):(J(on)==='[]');"
          " return (J(plain)===J(want)&&onOk)||J({m,now,hits:window.__hits});")
    return step(f"{tag} 배율 표시(#zoomPct) 실제 누름 → 메뉴 400·200·150·125·100·90·75·50·25% · 선택 영역에 맞춤 · 사용자 지정… · 지금 배율에만 ✓", js,
                pre=pre, cdp_js="window.__hits=[]; closeM(); return J(CLICK(q('#zoomPct')));")


def zoom_pick(tag, label, js, pre=None, name=None):
    """열린 배율 메뉴에서 label 항목을 실제로 누름"""
    return step(name or f"{tag} 메뉴 '{label}' 실제 누름", js, pre=pre, cdp_js=f"window.__hits=[]; return J(MPICK({jq(label)}));")


STEPS = []
A = STEPS.append

# ---- [1] 탭 둘에서 t1 150% → t2 100% → t1 150% · 저장본
A(zoom_open("[1]", pre="await TAB(0); await saved(); window.__ls0=LSZ(); return J({z:N.zoom(),zs:ZOOMS()});"))
A(zoom_pick("[1]", "150%",
            "await until(()=>N.zoom()===1.5,3000); const dirty=S.dirty; await saved(); const d=await srv();"
            " const r={Z:N.zoom(),pct:PCT(),zf:ZF(),zs:ZOOMS(),srv:ZOOMS(d),dirty,ls:LSZ(),ls0:window.__ls0,miss:window.__miss,menu:qa('.menu').length};"
            " return (r.Z===1.5&&r.pct==='150%'&&r.zf==='1.5'&&J(r.zs)==='[150,null]'&&J(r.srv)==='[150,null]'&&J(r.ls)===J(r.ls0)&&!r.menu)||J(r);",
            name="[1] 메뉴 '150%' 실제 누름 → Z 1.5 · #zoomPct '150%' · #gridIn zoom 1.5 · S.deck t01 zoom 150 · t02 필드 없음 · 자동 저장(dirty → 저장) · 서버 GET 같음 · localStorage sheetZoom 새 키 없음"))
A(step("[1] 탭 B 실제 누름 → applyTabZoom: Z 1 · '100%' · #gridIn zoom 비움 · t02 zoom 필드 없음 · t01 150 그대로",
       "await until(()=>S.ti===1,3000); await w(300); const r={ti:S.ti,Z:N.zoom(),pct:PCT(),zf:ZF(),zs:ZOOMS(),dirty:S.dirty,hits:window.__hits};"
       " return (r.ti===1&&r.Z===1&&r.pct==='100%'&&r.zf===''&&J(r.zs)==='[150,null]'&&!r.dirty)||J(r);",
       cdp_js="window.__hits=[]; return J(CLICK(tabB(1)));"))
A(step("[1] 탭 A 실제 누름 → 다시 Z 1.5 · '150%' · #gridIn zoom 1.5 · 탭만 바꿨으니 dirty 없음 · 서버 t01 150 · t02 필드 없음",
       "await until(()=>S.ti===0,3000); await w(300); const d=await srv(); const r={ti:S.ti,Z:N.zoom(),pct:PCT(),zf:ZF(),zs:ZOOMS(),srv:ZOOMS(d),t2has:'zoom' in d.sheets[1],dirty:S.dirty,hits:window.__hits};"
       " return (r.ti===0&&r.Z===1.5&&r.pct==='150%'&&r.zf==='1.5'&&J(r.srv)==='[150,null]'&&!r.t2has&&!r.dirty)||J(r);",
       cdp_js="window.__hits=[]; return J(CLICK(tabB(0)));"))

# ---- [2] 셀 고침 → 75% → Ctrl+Z = 셀만 되돌고 배율은 그대로 · 원장 latest 그대로
A(step("[2] 탭 A · C3 고르고 'abc' 실제 입력 + Enter → C3 'abc' · 저장 뒤 원장 latest(L1) · 실행 취소 기록 수(U1)를 기억",
       "await until(()=>CELL(0,'C3')==='abc',3000); await saved(); await w(600); window.__L1=await LED(); window.__U1=S.undo.length;"
       " const r={c3:CELL(0,'C3'),L1:window.__L1,U1:window.__U1,Z:N.zoom()}; return (r.c3==='abc'&&r.U1>0&&r.Z===1.5)||J(r);",
       pre="await TAB(0); X.selectCell(2,2); X.focusGrid(); await w(200); return ae();", cdp=TYPE("abc") + ENTER))
A(zoom_open("[2]"))
A(zoom_pick("[2]", "75%",
            "await until(()=>N.zoom()===0.75,3000); await saved(); await w(800); const L=await LED(), d=await srv();"
            " const r={Z:N.zoom(),pct:PCT(),zs:ZOOMS(),srv:ZOOMS(d),L,L1:window.__L1,U:S.undo.length,U1:window.__U1,c3:CELL(0,'C3')};"
            " return (r.Z===0.75&&r.pct==='75%'&&J(r.srv)==='[75,null]'&&r.L===r.L1&&r.U===r.U1&&r.c3==='abc')||J(r);",
            name="[2] 메뉴 '75%' 실제 누름 → Z 0.75 · 저장본 t01 zoom 75 · 변경 원장 latest = L1(배율만 바꾼 저장은 변경으로 세지 않음 - TAB_EXTRA) · 실행 취소 기록 수 = U1(배율은 기록 밖)"))
A(step("[2] 실제 Ctrl+Z → C3 만 되돌아감(없음) · 배율 75% 그대로(Z 0.75 · '75%' · t01 zoom 75 - keepZoom) · 저장본도 C3 없음 · zoom 75",
       "await until(()=>CELL(0,'C3')===null,3000); await saved(); const d=await srv();"
       " const r={c3:CELL(0,'C3'),Z:N.zoom(),pct:PCT(),zf:ZF(),zs:ZOOMS(),srv:ZOOMS(d),srvC3:d.sheets[0].cells.C3===undefined?null:d.sheets[0].cells.C3,U:S.undo.length,U1:window.__U1};"
       " return (r.c3===null&&r.Z===0.75&&r.pct==='75%'&&r.zf==='0.75'&&J(r.zs)==='[75,null]'&&J(r.srv)==='[75,null]'&&r.srvC3===null&&r.U===r.U1-1)||J(r);",
       pre="X.selectCell(0,0); X.focusGrid(); await w(200); return ae();", cdp=CTRLZ))

# ---- [3] 선택 영역에 맞춤(B2:H40) · 사용자 지정 5 → 알림 · 10 → 10% · 10% 에서 그린 tr 수
FIT_PRE = "await TAB(0); const gw=q('#gridWrap'); gw.scrollTo(0,0); await w(150); X.selectRange({r1:1,c1:1,r2:39,c2:7}); X.renderSel(); await w(200); return X.rangeName(S.sel);"
FIT_JS = r"""await w(500); const gw=q('#gridWrap'), g={r1:1,c1:1,r2:39,c2:7}, R=X.rectOf(g), HW=G.colX[0], HH=G.rowY[0];
const want=Math.max(0.1,Math.min(4,Math.floor(Math.min(gw.clientWidth/(R.w+HW),gw.clientHeight/(R.h+HH))*100)/100));
const wb=gw.getBoundingClientRect(), vb={l:wb.left+gw.clientLeft, t:wb.top+gw.clientTop}; vb.r=vb.l+gw.clientWidth; vb.b=vb.t+gw.clientHeight;
const b2=td(1,1).getBoundingClientRect(), h40=td(39,7).getBoundingClientRect(), hb=document.elementFromPoint(b2.left+3,b2.top+3), ht=hb&&hb.closest&&hb.closest('td[data-r]');
window.__zf=N.zoom();
const r={Z:N.zoom(),want,pct:PCT(),zs:ZOOMS(),sl:Math.round(gw.scrollLeft),st:Math.round(gw.scrollTop),wantSl:Math.round(Math.max(0,(G.colX[1]-HW)*N.zoom())),wantSt:Math.round(Math.max(0,(G.rowY[1]-HH)*N.zoom())),
 b2:{l:Math.round(b2.left),t:Math.round(b2.top)},h40:{r:Math.round(h40.right),b:Math.round(h40.bottom)},vb:{l:Math.round(vb.l),t:Math.round(vb.t),r:Math.round(vb.r),b:Math.round(vb.b)},hitB2:ht?ht.dataset.r+','+ht.dataset.c:(hb?(hb.id||hb.tagName):null),miss:window.__miss};
const inView=r.b2.l>=r.vb.l-1&&r.b2.t>=r.vb.t-1&&h40.right<=vb.r+1&&h40.bottom<=vb.b+1;
await saved(); const d=await srv(); r.srv=ZOOMS(d);
return (NEAR(r.Z,r.want,0.011)&&r.pct===Math.round(r.Z*100)+'%'&&NEAR(r.sl,r.wantSl,2)&&NEAR(r.st,r.wantSt,2)&&inView&&r.hitB2==='1,1'&&J(r.srv)===J([Math.round(r.Z*100)===100?null:Math.round(r.Z*100),null]))||J(r);"""
A(zoom_open("[3]", pre=FIT_PRE))
A(zoom_pick("[3]", "선택 영역에 맞춤", FIT_JS,
            name="[3] 메뉴 '선택 영역에 맞춤' 실제 누름(B2:H40 고른 상태) → Z = zoomFit(범위+머리글 ÷ 보이는 자리 · 1% 내림 · ±0.01) · B2 ~ H40 이 #gridWrap 보이는 자리 안 · 스크롤 = B2 왼쪽 위(±2px) · B2 왼쪽 위 점을 누르면 B2 · 저장본 zoom 같음"))
PROMPT_PRE = "window.__np=window.__np||window.prompt; window.__pq=[]; window.prompt=(t,v)=>{ window.__pq.push([t,v]); return '__V__'; }; clrT(); return true;"
A(zoom_open("[3] 사용자 지정 5 -"))
A(zoom_pick("[3]", "사용자 지정…",
            "await until(()=>TOAST()!==null,3000); await w(200); const r={toast:TOAST(),pq:window.__pq,Z:N.zoom(),zf:window.__zf,zs:ZOOMS(),pct:PCT(),miss:window.__miss};"
            " return (r.toast==='10 ~ 400 사이의 수를 적으세요'&&r.pq.length===1&&r.pq[0][0]==='확대/축소 비율(%) - 10~400'&&r.pq[0][1]===String(Math.round(r.zf*100))&&r.Z===r.zf&&r.pct===Math.round(r.zf*100)+'%')||J(r);",
            pre=PROMPT_PRE.replace("__V__", "5"),
            name="[3] 메뉴 '사용자 지정…' 실제 누름 · 물음(window.prompt 대역)에 5 → 물음 글 '확대/축소 비율(%) - 10~400' · 처음 값 = 지금 % · 알림 '10 ~ 400 사이의 수를 적으세요' · 배율 그대로"))
A(zoom_open("[3] 사용자 지정 10 -"))
A(zoom_pick("[3]", "사용자 지정…",
            "await until(()=>N.zoom()===0.1,3000); window.prompt=window.__np; await saved(); const d=await srv(); const r={Z:N.zoom(),pct:PCT(),zf:ZF(),zs:ZOOMS(),srv:ZOOMS(d),pq:window.__pq,miss:window.__miss};"
            " return (r.Z===0.1&&r.pct==='10%'&&r.zf==='0.1'&&J(r.zs)==='[10,null]'&&J(r.srv)==='[10,null]'&&r.pq.length===1)||J(r);",
            pre=PROMPT_PRE.replace("__V__", "10"),
            name="[3] 메뉴 '사용자 지정…' 실제 누름 · 물음에 10 → Z 0.1 · '10%' · #gridIn zoom 0.1 · t01 zoom 10(저장본 같음) · window.prompt 되돌림"))
A(step("[3] 10% 에서 그린 행 수(가상 스크롤 · #grid tr) 상한 덤프 → tr ≤ G.rows + 4 이고 ≤ 1200(VIRT 300 을 넘는 시트면 보이는 행 ± 40) · 덤프 {trs, rows, win, vh}",
       "await w(300); const trs=qa('#grid tr').length, vh=q('#gridWrap').clientHeight; const r={trs,rows:G.rows,cols:G.cols,win:G.win||null,vh,Z:N.zoom()}; console.log('tabzoom 10% tr', J(r));"
       " return (r.Z===0.1&&trs>0&&trs<=G.rows+4&&trs<=1200)||J(r);"))

# ---- [4] 탭 복제 = 같은 배율 · 새 탭 = 100%
A(step("[4] 탭 A 를 150% 로 맞춘 뒤 탭 A 실제 오른쪽 클릭 → 탭 메뉴에 '복제'",
       "await w(200); const m=MENU(); return (!!m&&m.includes('복제'))||J({m,hits:window.__hits});",
       pre="await TAB(0); N.setZoom(1.5); await saved(); return J({Z:N.zoom(),zs:ZOOMS()});",
       cdp_js="window.__hits=[]; closeM(); return J(CLICK(tabB(0),'right'));"))
A(step("[4] 메뉴 '복제' 실제 누름 → 탭 3개 · 새 탭(1번 · 'A (2)' · 새 id)으로 · zoom 150 복사 · Z 1.5 · '150%' · 저장본 [150,150,null]",
       "await until(()=>S.deck.sheets.length===3,3000); await w(300); await saved(); const d=await srv(), c=S.deck.sheets[1];"
       " const r={n:S.deck.sheets.length,ti:S.ti,id:c.id,name:c.name,Z:N.zoom(),pct:PCT(),zs:ZOOMS(),srv:ZOOMS(d),miss:window.__miss};"
       " return (r.n===3&&r.ti===1&&r.id!=='t01'&&r.name==='A (2)'&&r.Z===1.5&&r.pct==='150%'&&J(r.zs)==='[150,150,null]'&&J(r.srv)==='[150,150,null]')||J(r);",
       cdp_js="window.__hits=[]; return J(MPICK('복제'));"))
A(step("[4] 탭 줄 '＋'(새 탭) 실제 누름 → 바로 빈 탭이 생기거나(테마 페이지 없음) '빈 탭' 메뉴가 뜸",
       "await w(300); const m=MENU(); window.__addm=!!(m&&m.includes('빈 탭')); return (window.__addm||S.deck.sheets.length===4)||J({m,n:S.deck.sheets.length,hits:window.__hits});",
       pre="await TAB(1); return J({Z:N.zoom()});", cdp_js="window.__hits=[]; closeM(); return J(CLICK(q('#tabs [data-addtab]')));"))
A(step("[4] (메뉴가 떴으면 '빈 탭' 실제 누름) → 탭 4개 · 지금 탭 = 새 탭 · zoom 필드 없음 · Z 1 · '100%' · #gridIn zoom 비움",
       "await until(()=>S.deck.sheets.length===4,3000); await w(300); await saved(); const d=await srv();"
       " const r={n:S.deck.sheets.length,ti:S.ti,Z:N.zoom(),pct:PCT(),zf:ZF(),zs:ZOOMS(),srv:ZOOMS(d),addm:window.__addm,miss:window.__miss};"
       " return (r.n===4&&r.ti===3&&r.Z===1&&r.pct==='100%'&&r.zf===''&&J(r.zs)==='[150,150,null,null]'&&J(r.srv)==='[150,150,null,null]')||J(r);",
       cdp_js="window.__hits=[]; return J(window.__addm?MPICK('빈 탭'):[MS('mouseMoved',2,2)]);"))

# ---- [7] 150% 에서 칸 누름 · 채우기 핸들 · #acBox 자리
P7 = "await TAB(0); N.setZoom(1.5); q('#gridWrap').scrollTo(0,0); await w(200); X.selectCell(0,0); X.focusGrid(); await w(200); window.__hits=[]; return J({Z:N.zoom()});"
A(step("[7] 150% · 칸 D5 실제 누름 → 지금 칸 D5 · 누른 점 = 그 칸(가려지지 않음)",
       "const r={cur:[S.cur.r,S.cur.c],sel:X.rangeName(S.sel),Z:N.zoom(),hits:window.__hits}; return (J(r.cur)==='[4,3]'&&r.sel==='D5'&&r.Z===1.5&&J(r.hits)==='[\"ok\"]')||J(r);",
       pre=P7, cdp_js="window.__hits=[]; return J(CLICK(td(4,3)));"))
A(step("[7] 150% · 칸 F12 실제 누름 → 지금 칸 F12",
       "const r={cur:[S.cur.r,S.cur.c],sel:X.rangeName(S.sel),hits:window.__hits}; return (J(r.cur)==='[11,5]'&&r.sel==='F12'&&J(r.hits)==='[\"ok\"]')||J(r);",
       cdp_js="window.__hits=[]; return J(CLICK(td(11,5)));"))
FILL_CDP = r"""window.__hits=[]; const H=q('#fillHandle'), hb=H.getBoundingClientRect(), cb=td(1,1).getBoundingClientRect();
window.__fh={hidden:H.hidden,cx:Math.round(hb.left+hb.width/2),cy:Math.round(hb.top+hb.height/2),cr:Math.round(cb.right),cbm:Math.round(cb.bottom),hit:(()=>{const h=document.elementFromPoint(hb.left+hb.width/2,hb.top+hb.height/2); return h?(h.id||h.tagName):null;})()};
return J([...PRESS(H),...MOVE(td(3,1)),...MOVE(td(4,1)),...UP(td(4,1))]);"""
A(step("[7] 150% · B2('x') 고름 → 채우기 핸들 가운데 = B2 오른쪽 아래 모서리(±3px · 누른 점 = #fillHandle) · 핸들을 실제로 B5 까지 끌기 → B3 · B4 · B5 = 'x'",
       "await until(()=>CELL(0,'B5')!==null,3000); await w(300); const f=window.__fh;"
       " const r={fh:f,b:[CELL(0,'B3'),CELL(0,'B4'),CELL(0,'B5'),CELL(0,'B6')],hits:window.__hits};"
       " return (!f.hidden&&NEAR(f.cx,f.cr,3)&&NEAR(f.cy,f.cbm,3)&&f.hit==='fillHandle'&&J(r.b)==='[\"x\",\"x\",\"x\",null]')||J(r);",
       pre="X.selectCell(1,1); X.focusGrid(); await w(250); return X.rangeName(S.sel);", cdp_js=FILL_CDP))
A(step("[7] 실제 Ctrl+Z → 채우기만 되돌림(B3 · B4 · B5 없음 · B2 'x') · 배율 150% 그대로",
       "await until(()=>CELL(0,'B5')===null,3000); await w(200); const r={b:[CELL(0,'B2'),CELL(0,'B3'),CELL(0,'B4'),CELL(0,'B5')],Z:N.zoom(),zs:ZOOMS()};"
       " return (J(r.b)==='[\"x\",null,null,null]'&&r.Z===1.5&&r.zs[0]===150)||J(r);",
       pre="X.focusGrid(); await w(150); return ae();", cdp=CTRLZ))
A(step("[7] 150% · 빈 칸 D8 에서 '=SU' 실제 입력 → 칸 안 편집기 왼쪽 위 = 칸 왼쪽 위(±2px) · #acBox 보임 · 자리 = 편집기 바로 아래(+2 · 아래가 모자라면 위) · 왼쪽 = 편집기 왼쪽(화면 안으로 맞춤 · ±2px)",
       r"""await until(()=>q('#acBox')&&!q('#acBox').hidden,3000); await w(200); const e=ED().getBoundingClientRect(), c=td(7,3).getBoundingClientRect(), b=q('#acBox'), bb=b.getBoundingClientRect();
const W=innerWidth, H=innerHeight, bw=b.offsetWidth, bh=b.offsetHeight, wl=Math.max(4,Math.min(e.left,W-bw-4)), wt=(e.bottom+2+bh>H&&e.top-bh-2>=0)?e.top-bh-2:e.bottom+2;
const r={ed:{l:Math.round(e.left),t:Math.round(e.top),b:Math.round(e.bottom)},td:{l:Math.round(c.left),t:Math.round(c.top)},ac:{l:Math.round(bb.left),t:Math.round(bb.top)},want:{l:Math.round(wl),t:Math.round(wt)},v:ED().value,edit:S.edit?[S.edit.r,S.edit.c]:null,Z:N.zoom()};
return (r.v==='=SU'&&J(r.edit)==='[7,3]'&&NEAR(e.left,c.left,2)&&NEAR(e.top,c.top,2)&&NEAR(bb.left,wl,2)&&NEAR(bb.top,wt,2)&&r.Z===1.5)||J(r);""",
       pre="if(S.edit) X.endEdit(false); X.selectCell(7,3); X.focusGrid(); await w(250); return ae();", cdp=TYPE("=SU")))
A(step("[7] 실제 Esc 두 번 → 목록 닫고 편집 취소 · D8 비어 있음 · #acBox 숨김",
       "await until(()=>!S.edit,3000); await w(200); const b=q('#acBox'); const r={edit:!!S.edit,d8:CELL(0,'D8'),ac:!!(b&&!b.hidden)}; return (!r.edit&&r.d8===null&&!r.ac)||J(r);",
       cdp=ESC + ESC))

# ---- [5] 탭마다 다른 배율 → XLSX 내보내기 → 가져오기(서버 API · Office 없음) → 탭 zoom 같음
S5_PRE = r"""const want=[150,200,75,null]; for(let i=0;i<4;i++){ await TAB(i); N.setZoom(want[i]===null?1:want[i]/100); await w(150); } await TAB(0); await saved(); return J(ZOOMS());"""
S5 = r"""const b64=(buf)=>{ const u=new Uint8Array(buf); let s=''; for(let i=0;i<u.length;i+=0x8000) s+=String.fromCharCode.apply(null,u.subarray(i,i+0x8000)); return btoa(s); };
const r={}; const want=[150,200,75,null]; const d0=await srv(); r.loc=ZOOMS(); r.srv=ZOOMS(d0);
const ex=await (await fetch('/api/export/'+ID,{method:'POST',headers:{'Content-Type':'application/json'},body:'{}'})).json(); if(!ex.ok||!ex.url) return J({ex,r});
r.url=ex.url; const buf=await (await fetch(ex.url,{cache:'no-store'})).arrayBuffer();
const im=await (await fetch('/api/decks',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({action:'import',name:ID+'.xlsx',title:'탭 배율 왕복',data:b64(buf)})})).json();
const id=im&&im.id; if(id) sessionStorage.setItem('tz_imp',id); const d=id?await srv(id):{}; r.imOk=im&&im.ok; r.warn=im&&im.warnings; r.kind=d.kind; r.imp=ZOOMS(d); r.names=(d.sheets||[]).map(t=>t.name);
if(id){ const del=await (await fetch('/api/decks',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({action:'delete',id})})).json(); r.del=!!del.ok; if(r.del) sessionStorage.removeItem('tz_imp'); }
return (J(r.loc)===J(want)&&J(r.srv)===J(want)&&/\.xlsx(\?|$)/.test(r.url)&&r.imOk&&r.kind==='sheet'&&J(r.imp)===J(want)&&r.del)||J(r);"""
A(step("[5] 탭마다 다른 배율(A 150 · A (2) 200 · B 75 · 새 탭 100 = 필드 없음) → POST /api/export → POST /api/decks import(Office 없음) → 가져온 문서 탭 zoom [150,200,75,없음] 같음 · 가져온 문서는 바로 지움",
       S5, pre=S5_PRE))

# ---- [8] 배율을 100 으로 되돌림(덱은 정리 쪽에서 지움)
A(step("[8] 모든 탭 배율 100 으로 되돌림 → S.deck · 저장본 모두 zoom 필드 없음 · Z 1",
       "await saved(); const d=await srv(); const r={zs:ZOOMS(),srv:ZOOMS(d),Z:N.zoom(),pct:PCT()}; return (r.zs.every(v=>v===null)&&r.srv.every(v=>v===null)&&r.Z===1&&r.pct==='100%')||J(r);",
       pre="for(let i=0;i<S.deck.sheets.length;i++){ await TAB(i); N.setZoom(1); await w(150); } await TAB(0); return J(ZOOMS());"))

# ---- [6] 미리 보기(?preview=engine:basic) - 탭 값은 처음 값으로만 · 바꿔도 문서 · dirty · 저장 요청 없음
PV_PRE = r"""if(!window.__wr){ window.__wr=[]; const f0=window.fetch; window.fetch=function(u,o){ const m=((o&&o.method)||'GET').toUpperCase(); if(m!=='GET') window.__wr.push(m+' '+String(u)); return f0.apply(this,arguments); }; }
window.__pv0={zs:ZOOMS(),Z:N.zoom(),dirty:S.dirty,id:S.id}; return J(window.__pv0);"""
PV_STEPS = [
    zoom_open("[6] 미리 보기 -", pre=PV_PRE),
    zoom_pick("[6]", "200%",
              "await until(()=>N.zoom()===2,3000); await w(1500); const p=window.__pv0; const r={pv:document.body.classList.contains('preview'),id:S.id,Z:N.zoom(),pct:PCT(),zs:ZOOMS(),zs0:p.zs,dirty:S.dirty,wr:window.__wr,st:q('#status')?q('#status').textContent:null,miss:window.__miss};"
              " return (r.pv&&r.id==='preview'&&r.Z===2&&r.pct==='200%'&&J(r.zs)===J(r.zs0)&&!r.dirty&&r.wr.length===0)||J(r);",
              name="[6] 미리 보기에서 메뉴 '200%' 실제 누름 → Z 2 · '200%' · 탭 zoom 처음 값 그대로(S.deck) · S.dirty 없음 · GET 아닌 요청 0건(저장 없음)"),
    step("[6] 미리 보기에서 다시 그리기(renderAll) → 이 화면에서 바꾼 배율 2 유지(탭 값이 그대로라 applyTabZoom 이 덮지 않음) · dirty 없음",
         "X.renderAll(); await w(400); const r={Z:N.zoom(),pct:PCT(),dirty:S.dirty,wr:window.__wr}; return (r.Z===2&&r.pct==='200%'&&!r.dirty&&r.wr.length===0)||J(r);"),
]

SHEET = f"/studio/sheet.html?deck={ID}"
PREVIEW = "/studio/sheet.html?preview=engine%3Abasic&title=%ED%83%AD%20%EB%B0%B0%EC%9C%A8"
CLEAN = r"""const del=async(id)=>(await (await fetch('/api/decks',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({action:'delete',id})})).json()).ok;
const imp=sessionStorage.getItem('tz_imp'); const a=imp?await del(imp):true; const b=await del('__ID__'); sessionStorage.removeItem('tz_imp');
const lst=await (await fetch('/api/decks',{cache:'no-store'})).text(); const left=lst.includes('"__ID__"')?'listed':'gone';
return (a&&b&&left==='gone')||JSON.stringify({a,b,left,imp});""".replace("__ID__", ID)

doc = {"base": "http://127.0.0.1:5667", "timeout": 600, "pages": [
    {"url": "/studio/#tbltest/1", "wait": 2500, "steps": [{"name": f"탭 배율 시험 시트 만들기({ID} - 탭 A · B)", "js": MAKE}]},
    {"url": SHEET, "wait": 2500, "steps": STEPS},
    {"url": PREVIEW, "wait": 2500, "steps": PV_STEPS},
    {"url": "/studio/#tbltest/1", "wait": 2500, "steps": [{"name": f"[8] 정리 - 덱 {ID}(와 남았으면 가져온 문서) 지움 · /api/decks 목록에 없음", "js": CLEAN}]},
]}
out.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
print("ok", out, "steps", sum(len(p["steps"]) for p in doc["pages"]))
