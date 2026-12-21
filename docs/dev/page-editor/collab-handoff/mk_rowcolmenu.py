# 시트 행 · 열 머리 메뉴 · 셀 삽입/삭제 창 · 단축키(개발 95168a1 0.26.40 · studio/sheet.js headMenuItems · gridMenuItems · insDel · insDelDialog · protDeny · rowColMenu)
#   → studio/tests/scenarios/rowcolmenu_test.json   (순수 시험 = studio/tests/sheet_rowcol_menu_check.js)
#   1 행 머리 메뉴 11개(한 단계 · 하위 없음) · 머리 오른쪽 클릭 = 범위 밖이면 그 행 · 2 범위 안이면 선택 유지 → '삽입'(고른 행 수만큼 위) → Ctrl+Z 한 번
#   3 열 머리 '열 너비…' 120 · 4 '숨기기 취소'(옆에 숨긴 행이 있을 때만 켜짐) · 5 칸 메뉴 '삽입…' → 창(기본 아래로) → ↑ 오른쪽 → Enter
#     + 행 전체를 고른 칸 메뉴 = '삽입' · '삭제'(창 없이 바로) · 메모가 있는 칸 = '메모 ›' 묶음
#   6 병합에 걸친 '삭제…' → 글자 L · U → Enter = 막고 알림 · 7 Ctrl+Shift+= → 창 · Esc → 초점 격자 / 행 전체 + Ctrl+- = 바로 삭제 · 브라우저 확대율 그대로
#     편집 중에는 Ctrl+- · Ctrl+Shift+= 를 가로채지 않음(합성 키 - 실제 키가 브라우저 확대로 새면 다른 시험까지 망가뜨리므로)
#   8 도구줄 '행·열 ▾' 14개 · 첫 8개가 삽입/삭제 · 9 보호된 시트(허용 = 칸 고르기만) - 머리 '삽입' · Ctrl+- · 셀 밀기 창 = 막고 알림 · 문서 그대로
# 마우스 · 키 · 글자는 CDP 실제 입력(Input.dispatchMouseEvent · dispatchKeyEvent · insertText). 좌표는 cdpJs 에서 getBoundingClientRect 로 구하고 누른 점 판정을 hit 에 남긴다.
#   메뉴 단추는 앞 단계가 연 메뉴(.menu)에서 이름으로 찾아 실제 마우스로 누른다(이름 = 단추 글에서 단축키 .k 를 뺀 것).
# 단계마다 pre 에서 RESET(창 · 메뉴 걷기 · 편집 끝 · 탭 · 칸/너비/숨김을 처음으로 · 스크롤 처음 · 선택) → 앞 단계에 기대지 않는다(같은 번호 묶음 안에서만 이어짐)
# 덤프 D() = 탭 · 선택 [r1,r2,c1,c2] · 지금 칸 · 초점(ae) · 편집 · 메뉴 이름 · 메뉴 제목 · 묶음 수 · 창(ins/del · 고른 값) · 확인 창 · 알림 · 실행 취소 수 · 누른 점 · 확대율
# 덱 = zrowcol(이 시나리오 전용) - 탭 R(A1:E10 = 제 이름 · E1 메모) · M(병합 B2:C3) · P(보호 - 허용 = 칸 고르기만 · A1:A5). 끝에 지운다.
# 쪽: P0 덱 만들기 → P1 단계 1 ~ 9 → P2 정리
#   python mk_rowcolmenu.py [--out <json>]
import json
import sys
from pathlib import Path

SC = Path(__file__).resolve().parents[4] / "studio" / "tests" / "scenarios"
out = Path(sys.argv[sys.argv.index("--out") + 1]) if "--out" in sys.argv else SC / "rowcolmenu_test.json"

R_CELLS = {f"{c}{r}": f"{c}{r}" for r in range(1, 11) for c in "ABCDE"}
R_CELLS["E1"] = {"v": "E1", "note": "메모"}
SHEETS = [
    {"id": "t01", "name": "R", "cells": R_CELLS},
    {"id": "t02", "name": "M", "cells": {"A1": "a1", "B1": "b1", "B2": "m", "D1": "d1"}, "merges": ["B2:C3"]},
    {"id": "t03", "name": "P", "cells": {f"A{i}": f"A{i}" for i in range(1, 6)}, "protect": {"allow": ["selectLockedCells", "selectUnlockedCells"]}},
]
DECK = {"id": "zrowcol", "title": "행·열 머리 메뉴", "kind": "sheet", "slides": [], "sheets": SHEETS}

MAKE = r"""const put=async(id,d)=>(await fetch('/api/deck/'+id+'?force=1',{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)})).status;
const a=await put('zrowcol',__DECK__);
localStorage.removeItem('sheetZoom-zrowcol');
return a===200||'put '+a;""".replace("__DECK__", json.dumps(DECK, ensure_ascii=False))

# 공용 - 모든 시트 단계(pre · cdpJs · js) 앞에 붙인다
PRE = r"""const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s); const qa=(s)=>[...document.querySelectorAll(s)]; const J=(o)=>JSON.stringify(o);
await until(()=>window.NexaSheet&&NexaSheet.S&&NexaSheet.S.deck&&q('#editor')&&document.body.dataset.ready==='1',15000);
const N=NexaSheet, X=N.x, S=N.S, ED=()=>X.ED(), BASE=__BASE__;
const ae=()=>{const a=document.activeElement; return a?(a.id||a.tagName):null;};
const SH=()=>X.sheet();
const CV=(k)=>{const c=SH().cells[k]; return c===undefined?null:(c&&typeof c==='object'?(c.f||c.v):c);};
const VAL=(cs)=>{const o={}; for(const k of Object.keys(cs||{}).sort()){ const v=cs[k]; o[k]=(v&&typeof v==='object')?(v.f||v.v):v; } return o;};
const VIEW=(sh)=>J({cells:VAL(sh.cells),cols:sh.cols||null,rows:sh.rows||null,hr:sh.hiddenRows||null,hc:sh.hiddenCols||null,mg:sh.merges||null});
const SAME=(ti)=>VIEW(S.deck.sheets[ti])===VIEW(BASE[ti]);
const td=(r,c)=>q('#grid td[data-r="'+r+'"][data-c="'+c+'"]');
const thr=(r)=>q('#grid th[data-row="'+r+'"]'); const thc=(c)=>q('#grid th[data-col="'+c+'"]');
const LM=()=>{const ms=qa('.menu:not(.nx-color)'); return ms[ms.length-1]||null;};
const LAB=(b)=>{const k=b.querySelector('.k'), t=b.textContent; return (k?t.slice(0,t.length-k.textContent.length):t).replace(/^✓ /,'');};
const ML=()=>{const m=LM(); return m?[...m.querySelectorAll('button[data-i]')].map(LAB):null;};
const MB=(t)=>{const m=LM(); return m?[...m.querySelectorAll('button[data-i]')].find(b=>LAB(b)===t)||null:null;};
const MH=()=>{const m=LM(), h=m&&m.querySelector('.h'); return h?h.textContent:null;};
const DLG=()=>q('.fmtDlg[data-insdel]');
const PICK=()=>{const d=DLG(), k=d&&d.querySelector('input[name="insdelPick"]:checked'); return k?k.value:null;};
const DLAB=()=>{const d=DLG(); return d?[...d.querySelectorAll('.sec label')].map(l=>l.textContent.trim()):null;};
const TOAST=()=>{const t=q('#toast'); return t?t.textContent:null;};
const clrT=()=>{const t=q('#toast'); if(t){ t.textContent=''; t.classList.remove('show'); }};
const SEL=()=>[S.sel.r1,S.sel.r2,S.sel.c1,S.sel.c2];
const ROW=(a,b)=>[a,b===undefined?a:b,0,X.G.cols-1]; const COL=(c)=>[0,X.G.rows-1,c,c];
const GR=(a,b)=>({r1:a,c1:0,r2:b===undefined?a:b,c2:X.G.cols-1}); const GC=(r1,c1,r2,c2)=>({r1,c1,r2:r2===undefined?r1:r2,c2:c2===undefined?c1:c2});
const ZM=()=>J({dpr:window.devicePixelRatio, vv:window.visualViewport?window.visualViewport.scale:null, z:N.zoom()});
const D=()=>({ti:S.ti, sel:SEL(), cur:[S.cur.r,S.cur.c], ae:ae(), edit:S.edit?{r:S.edit.r,c:S.edit.c}:null, menu:ML(), mh:MH(), sub:qa('.menu button[data-sub]').length, dlg:DLG()?DLG().dataset.insdel:null, pick:PICK(), nx:!!q('.nx-dlg-back'), toast:TOAST(), undo:S.undo.length, hit:window.__hit||null, zm:ZM()});
const OK=(c,x)=>{const d=D(); return (!!c(d))||J({...d,...(x||{})});};
const RESET=async(ti,g)=>{ const nb=q('.nx-dlg-back [data-nx="cancel"]'); if(nb){ nb.click(); await w(150); }
 qa('.menu').forEach(m=>m.remove()); qa('.fmtDlg').forEach(m=>m.remove()); if(S.edit) X.endEdit(false); await w(60);
 if(S.ti!==ti){ X.switchTab(ti); await until(()=>S.ti===ti,3000); await w(300); }
 if(!SAME(ti)){ X.mutate(()=>{ const sh=X.sheet(), b=BASE[ti]; sh.cells=JSON.parse(J(b.cells)); for(const k of ['cols','rows','hiddenRows','hiddenCols','merges']){ if(b[k]===undefined) delete sh[k]; else sh[k]=JSON.parse(J(b[k])); } }); await w(250); }
 const gw=q('#gridWrap'); if(gw){ gw.scrollTo(0,0); await w(120); }
 X.selectRange(g); X.focusGrid(); await w(150); clrT(); window.__hit=null; window.__u0=S.undo.length; window.__z0=ZM(); return SAME(ti)||('reset '+VIEW(X.sheet())); };
const MS=(type,x,y,o)=>({method:'Input.dispatchMouseEvent',params:{type,x:Math.round(x),y:Math.round(y),...(o||{})}});
const HIT=(x,y)=>{const h=document.elementFromPoint(x,y); window.__hit=h?(h.id||String(h.className)||h.tagName):'null'; return window.__hit;};
const MID=(e)=>{const b=e.getBoundingClientRect(); return {x:b.left+b.width/2,y:b.top+b.height/2};};
const CLK=(x,y,n,btn)=>{ btn=btn||'left'; const bs=btn==='right'?2:1, ev=[MS('mouseMoved',x,y)]; for(let i=1;i<=(n||1);i++){ ev.push(MS('mousePressed',x,y,{button:btn,buttons:bs,clickCount:i})); ev.push({...MS('mouseReleased',x,y,{button:btn,buttons:0,clickCount:i}),wait:i===(n||1)?450:60}); } return ev; };
const RC=(e)=>{ if(!e){ window.__hit='missing'; return []; } const p=MID(e); HIT(p.x,p.y); return CLK(p.x,p.y,1,'right'); };
const LC=(e,n)=>{ if(!e){ window.__hit='missing'; return []; } const p=MID(e); HIT(p.x,p.y); return CLK(p.x,p.y,n||1); };
"""
PRE = PRE.replace("__BASE__", json.dumps(SHEETS, ensure_ascii=False))


def key(k, code, vk, mod=0, text=None, wait=400):
    """CDP 실제 키 한 번(누름 + 뗌). text 가 있으면 keyDown(글자 이벤트), 없으면 rawKeyDown(화살표 · Esc · Ctrl 조합)."""
    down = {"type": "keyDown" if text else "rawKeyDown", "key": k, "code": code, "windowsVirtualKeyCode": vk, "nativeVirtualKeyCode": vk, "modifiers": mod}
    if text:
        down["text"] = text
        down["unmodifiedText"] = text
    return [{"method": "Input.dispatchKeyEvent", "params": down},
            {"method": "Input.dispatchKeyEvent", "params": {"type": "keyUp", "key": k, "code": code, "windowsVirtualKeyCode": vk, "nativeVirtualKeyCode": vk, "modifiers": mod}, "wait": wait}]


CTRL, SHIFT = 2, 8
ENTER = key("Enter", "Enter", 13, text="\r", wait=500)
ESC = key("Escape", "Escape", 27)
UP = key("ArrowUp", "ArrowUp", 38)
KL = key("l", "KeyL", 76, text="l")
KU = key("u", "KeyU", 85, text="u")
CZ = key("z", "KeyZ", 90, CTRL, wait=500)
PLUS = key("+", "Equal", 187, CTRL | SHIFT, wait=500)  # Ctrl+Shift+= (Ctrl++)
MINUS = key("-", "Minus", 189, CTRL, wait=500)  # Ctrl+-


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


def reset(ti, g):
    return f"return await RESET({ti},{g});"


def rclick(e):
    return f"return J(RC({e}));"


def lclick(label, n=1):
    return f"return J(LC(MB({jq(label)}),{n}));"


ROW_LABELS = ["잘라내기", "복사", "붙여넣기", "삽입", "삭제", "내용 지우기", "셀 서식…", "행 높이…", "숨기기", "숨기기 취소", "이 범위에 AI 요청 남기기"]
COL_LABELS = [x if x != "행 높이…" else "열 너비…" for x in ROW_LABELS]
INS_LABELS = ["셀을 오른쪽으로 밀기(I)", "셀을 아래로 밀기(D)", "행 전체(R)", "열 전체(C)"]
DEL_LABELS = ["셀을 왼쪽으로 밀기(L)", "셀을 위로 밀기(U)", "행 전체(R)", "열 전체(C)"]
TB_LABELS = ["위에 행 1개 삽입", "아래에 행 1개 삽입", "왼쪽에 열 1개 삽입", "오른쪽에 열 1개 삽입", "행 2 삭제", "열 B 삭제", "셀 삽입…", "셀 삭제…",
             "행 높이…", "행 높이 자동 맞춤", "열 너비…", "열 너비 자동 맞춤", "숨기기 및 숨기기 취소", "끝에 더"]
PROT_MSG = "보호된 시트에서는 할 수 없습니다 - 탭 오른쪽 메뉴 '시트 보호 해제' 뒤에 하세요"
MERGE_MSG = "병합 칸(B2:C3)에 걸쳐 있어 셀을 당길 수 없습니다 - 엑셀과 같이 막았습니다(행 · 열 전체로 하거나 범위를 바꾸세요)"
MENU_UP = "await until(()=>!!LM(),2500); await w(100); "
B2 = "GC(1,1)"

STEPS = []
A = STEPS.append

# 1 행 5 머리 오른쪽 클릭 - 범위 밖이므로 그 행을 고름 · 머리 메뉴 11개(한 단계)
A(step("[1] 탭 R · B2 를 고른 채 행 5 머리 실제 오른쪽 클릭 → 선택 = 5행 전체 · 메뉴 제목 '행 5' · 단추 11개 차례(잘라내기 · 복사 · 붙여넣기 · 삽입 · 삭제 · 내용 지우기 · 셀 서식… · 행 높이… · 숨기기 · 숨기기 취소 · AI 요청) · .menu button[data-sub] 없음 · 숨기기 취소 꺼짐",
       MENU_UP + f"return OK((d)=>J(d.sel)===J(ROW(4))&&d.mh==='행 5'&&J(d.menu)===J({jq(ROW_LABELS)})&&d.sub===0&&MB('숨기기 취소').disabled===true);",
       pre=reset(0, B2), cdp_js=rclick("thr(4)")))

# 2 3~5행을 고르고 4행 머리 오른쪽 클릭 → 선택 유지 → '삽입' = 위에 3행 → Ctrl+Z 한 번
A(step("[2] 3~5행 전체를 고르고 행 4 머리 실제 오른쪽 클릭 → 선택 유지(3~5행) · 메뉴 제목 '행 3~5 (3개)'",
       MENU_UP + "return OK((d)=>J(d.sel)===J(ROW(2,4))&&d.mh==='행 3~5 (3개)'&&!!MB('삽입'));",
       pre=reset(0, "GR(2,4)"), cdp_js=rclick("thr(3)")))
A(step("[2] 메뉴 '삽입' 실제 누름 → 창 없이 3행이 위에 들어감: A3 · A5 빔 · A6 = 'A3' · E6 = 'E3' · A13 = 'A10' · 실행 취소 +1 · 메뉴 닫힘",
       "await until(()=>CV('A6')==='A3',3000); await w(200); return OK((d)=>CV('A3')===null&&CV('A5')===null&&CV('A6')==='A3'&&CV('E6')==='E3'&&CV('A13')==='A10'&&d.undo===window.__u0+1&&d.menu===null&&d.dlg===null);",
       cdp_js=lclick("삽입")))
A(step("[2] 실제 Ctrl+Z 한 번 → 처음 칸으로 되돌아감(A3 = 'A3' · A13 없음 · 실행 취소 수 = 삽입 전) - 초점이 격자가 아니면 pre 에서 격자로 옮기고 ae0 에 남김",
       "await until(()=>SAME(0),3000); await w(150); return OK((d)=>SAME(0)&&CV('A3')==='A3'&&CV('A13')===null&&d.undo===window.__u0,{ae0:window.__ae0});",
       pre="window.__ae0=ae(); if(document.activeElement!==ED()) X.focusGrid(); await w(120); return true;", cdp=CZ))

# 3 열 C 머리 → '열 너비…' 120
A(step("[3] B2 를 고른 채 열 C 머리 실제 오른쪽 클릭 → 선택 = C 열 전체 · 메뉴 제목 '열 C' · 단추 11개(행 높이… 대신 열 너비…) · 묶음 없음",
       MENU_UP + f"return OK((d)=>J(d.sel)===J(COL(2))&&d.mh==='열 C'&&J(d.menu)===J({jq(COL_LABELS)})&&d.sub===0);",
       pre=reset(0, B2), cdp_js=rclick("thc(2)")))
A(step("[3] 메뉴 '열 너비…' 실제 누름 → 확인 창(.nx-dlg-in)이 뜨고 초점이 입력 칸",
       "await until(()=>!!q('.nx-dlg-in'),3000); await w(200); return OK((d)=>d.nx&&document.activeElement===q('.nx-dlg-in')&&d.menu===null);",
       cdp_js=lclick("열 너비…")))
A(step("[3] '120' 실제 입력 + Enter → sh.cols.C === 120(다른 열 그대로 · cols = {C:120}) · 창 닫힘",
       "await until(()=>SH().cols&&SH().cols.C===120,3000); await w(150); return OK((d)=>!d.nx&&J(SH().cols)===J({C:120}),{cols:SH().cols||null});",
       cdp=TYPE("120") + ENTER))

# 4 4행을 숨기고 3행 머리 → '숨기기 취소' 켜짐 → 풀림
HIDE4 = "const r0=await RESET(0,GC(1,1)); X.mutate(()=>{ SH().hiddenRows=['4']; }); await w(300); return r0===true&&!thr(3)||('hide '+r0);"
A(step("[4] 4행을 숨기고(행 4 머리 없음) 행 1 머리 실제 오른쪽 클릭 → 대조: 옆에 숨긴 행이 없어 '숨기기 취소' 꺼짐",
       MENU_UP + "return OK((d)=>J(d.sel)===J(ROW(0))&&!!MB('숨기기 취소')&&MB('숨기기 취소').disabled===true);",
       pre=HIDE4, cdp_js=rclick("thr(0)")))
A(step("[4] 행 3 머리 실제 오른쪽 클릭 → 선택 = 3행 · 바로 아래 4행이 숨어 있어 '숨기기 취소' 켜짐",
       MENU_UP + "return OK((d)=>J(d.sel)===J(ROW(2))&&!!MB('숨기기 취소')&&MB('숨기기 취소').disabled===false&&J(SH().hiddenRows)==='[\"4\"]');",
       pre="document.querySelectorAll('.menu').forEach(m=>m.remove()); await w(150); return !document.querySelector('.menu')||'menu left';", cdp_js=rclick("thr(2)")))
A(step("[4] '숨기기 취소' 실제 누름 → hiddenRows 없음 · 행 4 머리가 다시 보임",
       "await until(()=>!SH().hiddenRows,3000); await w(250); return OK((d)=>!SH().hiddenRows&&!!thr(3)&&d.menu===null);",
       cdp_js=lclick("숨기기 취소")))

# 5 칸 메뉴 '삽입…' → 창 → ↑ → Enter
A(step("[5] B2:C3 을 고르고 B2 실제 오른쪽 클릭 → 선택 유지 · 칸 메뉴 제목 'R!B2:C3' · '삽입…' · '삭제…' 가 '셀 병합' 바로 뒤",
       MENU_UP + "const m=ML()||[]; return OK((d)=>J(d.sel)===J([1,2,1,2])&&d.mh==='R!B2:C3'&&m.indexOf('삽입…')===m.indexOf('셀 병합')+1&&m.indexOf('삭제…')===m.indexOf('셀 병합')+2);",
       pre=reset(0, "GC(1,1,2,2)"), cdp_js=rclick("td(1,1)")))
A(step(f"[5] '삽입…' 실제 누름 → 셀 삽입 창(.fmtDlg[data-insdel=\"ins\"]) · 제목 '삽입 - B2:C3' · 고르기 넷 {' · '.join(INS_LABELS)} · 기본 checked = 아래로(down) · 초점이 그 라디오",
       f"await until(()=>!!DLG(),3000); await w(150); return OK((d)=>d.dlg==='ins'&&d.pick==='down'&&J(DLAB())===J({jq(INS_LABELS)})&&DLG().querySelector('b').textContent==='삽입 - B2:C3'&&document.activeElement&&document.activeElement.value==='down',{{dlab:DLAB()}});",
       cdp_js=lclick("삽입…")))
A(step("[5] 실제 ↑ → 오른쪽으로 밀기(right)",
       "return OK((d)=>d.dlg==='ins'&&d.pick==='right');", cdp=UP))
A(step("[5] 실제 Enter → 창 닫힘 · 2~3행의 B 열부터 두 칸 오른쪽으로: B2 · C2 · B3 · C3 빔 · D2 = 'B2' · E2 = 'C2' · F2 = 'D2' · G2 = 'E2' · D3 = 'B3' · G3 = 'E3' · A2 · B4 그대로 · 초점 격자",
       "await until(()=>!DLG()&&CV('D2')==='B2',3000); await w(200); return OK((d)=>['B2','C2','B3','C3'].every(k=>CV(k)===null)&&CV('D2')==='B2'&&CV('E2')==='C2'&&CV('F2')==='D2'&&CV('G2')==='E2'&&CV('D3')==='B3'&&CV('G3')==='E3'&&CV('A2')==='A2'&&CV('B4')==='B4'&&d.undo===window.__u0+1&&d.ae==='editor');",
       cdp=ENTER))
A(step("[5] 6행 전체를 고르고 C6 실제 오른쪽 클릭 → 선택 유지 · 칸 메뉴가 '삽입' · '삭제'(… 없음 = 창 없이 바로)",
       MENU_UP + "const m=ML()||[]; return OK((d)=>J(d.sel)===J(ROW(5))&&m.includes('삽입')&&m.includes('삭제')&&!m.includes('삽입…')&&!m.includes('삭제…'));",
       pre=reset(0, "GR(5)"), cdp_js=rclick("td(5,2)")))
A(step("[5] 칸 메뉴 '삭제' 실제 누름 → 창 없이 6행 삭제: A6 = 'A7' · A9 = 'A10' · A10 빔 · 실행 취소 +1",
       "await until(()=>CV('A6')==='A7',3000); await w(200); return OK((d)=>d.dlg===null&&CV('A6')==='A7'&&CV('A9')==='A10'&&CV('A10')===null&&d.undo===window.__u0+1);",
       cdp_js=lclick("삭제")))
A(step("[5] 메모가 있는 E1 실제 오른쪽 클릭 → 칸 메뉴에 '메모 ›' 묶음(data-sub) · '삽입…' 있음 · 처음 화면 단추 ≤ 14",
       MENU_UP + "const m=ML()||[], b=MB('메모'); return OK((d)=>!!b&&b.dataset.sub==='1'&&m.includes('삽입…')&&m.length<=14,{n:m.length});",
       pre=reset(0, "GC(0,4)"), cdp_js=rclick("td(0,4)")))

# 6 병합에 걸친 범위 '삭제…' → 위로 → 막는 알림
A(step("[6] 탭 M(병합 B2:C3) · B1 실제 오른쪽 클릭 → 칸 메뉴 'M!B1' · '삭제…' 있음",
       MENU_UP + "return OK((d)=>d.ti===1&&d.mh==='M!B1'&&!!MB('삭제…'));",
       pre=reset(1, "GC(0,1)"), cdp_js=rclick("td(0,1)")))
A(step(f"[6] '삭제…' 실제 누름 → 셀 삭제 창(data-insdel=\"del\") · 고르기 넷 {' · '.join(DEL_LABELS)} · 기본 checked = 위로(up)",
       f"await until(()=>!!DLG(),3000); await w(150); return OK((d)=>d.dlg==='del'&&d.pick==='up'&&J(DLAB())===J({jq(DEL_LABELS)}),{{dlab:DLAB()}});",
       cdp_js=lclick("삭제…")))
A(step("[6] 글자 L 실제 입력 → 왼쪽으로 밀기(left)", "return OK((d)=>d.dlg==='del'&&d.pick==='left');", cdp=KL))
A(step("[6] 글자 U 실제 입력 → 위로 밀기(up)", "return OK((d)=>d.dlg==='del'&&d.pick==='up');", cdp=KU))
A(step(f"[6] 실제 Enter → 병합에 걸쳐 막음 · 알림 '{MERGE_MSG}' · 칸 · 병합 그대로 · 실행 취소 수 그대로",
       f"await until(()=>!!TOAST(),3000); await w(150); return OK((d)=>!DLG()&&d.toast==={jq(MERGE_MSG)}&&SAME(1)&&d.undo===window.__u0);",
       pre="window.__u0=S.undo.length; clrT(); return true;", cdp=ENTER))

# 7 단축키
A(step("[7] 탭 R · B2 에서 실제 Ctrl+Shift+= → 셀 삽입 창(ins · 기본 down) · 브라우저 확대율 · 시트 배율 그대로",
       "await until(()=>!!DLG(),3000); await w(150); return OK((d)=>d.dlg==='ins'&&d.pick==='down'&&d.zm===window.__z0&&SAME(0),{z0:window.__z0});",
       pre=reset(0, B2), cdp=PLUS))
A(step("[7] 실제 Esc → 창 닫힘 · 초점 격자(#editor) · 문서 그대로",
       "await until(()=>!DLG(),2000); await w(150); return OK((d)=>!DLG()&&d.ae==='editor'&&SAME(0)&&d.undo===window.__u0);", cdp=ESC))
A(step("[7] 7행 전체를 고르고 실제 Ctrl+- → 창 없이 7행 삭제(A7 = 'A8' · A10 빔) · 실행 취소 +1 · 브라우저 확대율 · 시트 배율 그대로",
       "await until(()=>CV('A7')==='A8',3000); await w(200); return OK((d)=>!DLG()&&CV('A7')==='A8'&&CV('A10')===null&&d.undo===window.__u0+1&&d.zm===window.__z0,{z0:window.__z0});",
       pre=reset(0, "GR(6)"), cdp=MINUS))
A(step("[7] B9 를 고르고 'x' 실제 입력 → 편집 시작 · 편집기 값 'x'",
       "await until(()=>!!S.edit,2000); return OK((d)=>!!d.edit&&d.edit.r===8&&d.edit.c===1&&ED().value==='x');",
       pre=reset(0, "GC(8,1)"), cdp=TYPE("x")))
A(step("[7] 편집 중 #editor 에 Ctrl+- · Ctrl+Shift+= keydown(합성 - 실제 키는 가로채지 않으면 브라우저 확대로 샐 수 있어서) → 가로채지 않음(defaultPrevented false) · 창 없음 · 편집 이어짐 · 문서 그대로",
       "const e1=new KeyboardEvent('keydown',{key:'-',code:'Minus',ctrlKey:true,bubbles:true,cancelable:true}); ED().dispatchEvent(e1); const e2=new KeyboardEvent('keydown',{key:'+',code:'Equal',ctrlKey:true,shiftKey:true,bubbles:true,cancelable:true}); ED().dispatchEvent(e2); await w(300);"
       " return OK((d)=>!e1.defaultPrevented&&!e2.defaultPrevented&&!DLG()&&!!d.edit&&ED().value==='x'&&SAME(0),{p1:e1.defaultPrevented,p2:e2.defaultPrevented});"))
A(step("[7] 실제 Esc → 편집 취소 · B9 = 'B9' 그대로", "await until(()=>!S.edit,2000); await w(100); return OK((d)=>!d.edit&&CV('B9')==='B9'&&SAME(0));", cdp=ESC))

# 8 도구줄 '행·열 ▾'
TB_CLICK = ("const b=q('#tools button[data-t=\"rowcol\"]'); window.__tb=b?(b.getClientRects().length&&b.offsetParent?'real':'hidden'):'missing';"
            " if(window.__tb==='real') return J(LC(b)); if(b) b.click(); return J([]);")
A(step(f"[8] B2 에서 도구줄 '행·열 ▾' 실제 누름(가려져 있으면 b.click 으로 대신하고 tb 에 남김) → 메뉴 제목 '셀 B2' · 단추 14개 · 첫 8개가 삽입/삭제({' · '.join(TB_LABELS[:8])}) · 묶음 2(숨기기 · 끝에 더)",
       MENU_UP + f"const m=ML()||[]; return OK((d)=>d.mh==='셀 B2'&&J(m)===J({jq(TB_LABELS)})&&m.slice(0,8).every(t=>/삽입|삭제/.test(t))&&d.sub===2,{{tb:window.__tb}});",
       pre=reset(0, B2), cdp_js=TB_CLICK))
A(step("[8] 실제 Esc → 메뉴 닫힘 · 문서 그대로", "await w(150); return OK((d)=>d.menu===null&&SAME(0));", cdp=ESC))

# 9 보호된 시트
A(step("[9] 탭 P(보호 · 허용 = 칸 고르기만) · 행 2 머리 실제 오른쪽 클릭 → 선택 = 2행 · 머리 메뉴 '삽입' 있음",
       MENU_UP + "return OK((d)=>d.ti===2&&!!SH().protect&&J(d.sel)===J(ROW(1))&&!!MB('삽입'));",
       pre=reset(2, "GC(0,0)"), cdp_js=rclick("thr(1)")))
A(step(f"[9] 머리 메뉴 '삽입' 실제 누름 → 막고 알림 '{PROT_MSG}' · 칸 그대로 · 실행 취소 수 그대로",
       f"await until(()=>!!TOAST(),3000); await w(150); return OK((d)=>d.toast==={jq(PROT_MSG)}&&SAME(2)&&d.undo===window.__u0);",
       pre="window.__u0=S.undo.length; clrT(); return true;", cdp_js=lclick("삽입")))
A(step(f"[9] 3행 전체를 고르고 실제 Ctrl+- → 창 없이 막고 같은 알림 · 칸 그대로",
       f"await until(()=>!!TOAST(),3000); await w(150); return OK((d)=>!DLG()&&d.toast==={jq(PROT_MSG)}&&SAME(2)&&d.undo===window.__u0);",
       pre=reset(2, "GR(2)"), cdp=MINUS))
A(step("[9] A1 에서 실제 Ctrl+Shift+= → 셀 삽입 창이 뜸(행·열 전체가 아님)",
       "await until(()=>!!DLG(),3000); await w(150); return OK((d)=>d.dlg==='ins'&&d.pick==='down');",
       pre=reset(2, "GC(0,0)"), cdp=PLUS))
A(step(f"[9] 실제 Enter(아래로 밀기) → 셀 밀기는 보호 중 늘 막음 · 같은 알림 · 칸 그대로",
       f"await until(()=>!!TOAST(),3000); await w(150); return OK((d)=>!DLG()&&d.toast==={jq(PROT_MSG)}&&SAME(2)&&d.undo===window.__u0);",
       pre="window.__u0=S.undo.length; clrT(); return true;", cdp=ENTER))
A(step("[끝] 창 · 메뉴 걷기 · 탭 R 로 · 칸 처음으로", "return OK(()=>SAME(0)&&SAME(1)&&SAME(2));", pre=reset(0, B2)))

SHEET = "/studio/sheet.html?deck=zrowcol"
CLEAN = r"""const r={}; r.del=!!(await (await fetch('/api/decks',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({action:'delete',id:'zrowcol'})})).json()).ok;
localStorage.removeItem('sheetZoom-zrowcol');
const lst=await (await fetch('/api/decks',{cache:'no-store'})).text(); r.left=lst.includes('"zrowcol"')?'listed':'gone';
return (r.del&&r.left==='gone')||JSON.stringify(r);"""

doc = {"base": "http://127.0.0.1:5667", "timeout": 600, "pages": [
    {"url": "/studio/#tbltest/1", "wait": 2500, "steps": [{"name": "행·열 머리 메뉴 시험 시트 만들기(zrowcol - 탭 R · M 병합 · P 보호)", "js": MAKE}]},
    {"url": SHEET, "wait": 2500, "steps": STEPS},
    {"url": "/studio/#tbltest/1", "wait": 2500, "steps": [{"name": "정리 - 덱 zrowcol 지움 · sheetZoom 지움 · /api/decks 목록에 없음", "js": CLEAN}]},
]}
out.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
print("ok", out, "steps", sum(len(p["steps"]) for p in doc["pages"]))
