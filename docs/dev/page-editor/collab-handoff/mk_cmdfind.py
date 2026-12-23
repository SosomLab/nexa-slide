# 기능 찾기 + 넣기(0.26.54 - nexa-cmd.js NexaCmd · #cmdpal · .inspanel · 세 편집기) 화면 시나리오 → studio/tests/scenarios/cmdfind_test.json
#   덱 = zcmd(슬라이드) · zcmdpg(페이지 - zzcmpage 를 본뜸 · 표 tq 3행) · zcmdsh(시트 - A1:B4 데이터) - 이 시나리오 전용. 끝에 지운다(휴지통).
#   시작 · 끝에 localStorage nexa-cmd-recent*(최근 쓴 것)를 지운다 - 첫 줄 판정이 최근 차례에 흔들리지 않게.
#   ?lang=en 이 남기는 nexa-lang 은 처음 값으로 되돌린다(sessionStorage zcmd-lang).
# 덮는 것(단계 이름 머리 = [편집기]):
#   0 세 화면 - 기능 찾기를 열고 닫기만(Alt+Q 'zz' Esc · 넣기 패널 '별' Esc) → 서버 덱 JSON(시각 · 판 필드 제외) · 화면 문서 그대로 · dirty 없음
#   1 슬라이드 - Ctrl+K · / · Alt+Q · 🔍 · ⋯ 맨 위 '기능 찾기…' · ☰ 서랍 → #cmdpal · 'pdf' 실제 입력 첫 줄 'PDF 내보내기' · 실제 Esc 뒤 초점(연 자리 - nexa-cmd backTarget 규칙)
#     ＋ 넣기 ▾ = #menu .inspanel · .insq · .insg[data-g] 11 묶음 · .tile[data-ins] · '별' 실제 입력 → Enter → 별 도형(개체 +1)
#   2 시트 - ＋ 넣기 ▾ '화살표' 입력이 격자로 안 샘 · Enter = 화살표(지금 칸 · 폭 160) = 오른쪽 클릭 '넣기 ›' 화살표와 같은 꼴 · 크기 · 자리 ·
#     차트 타일 = 고른 범위(A1:B4) · 기능 찾기 '골라 붙여넣기…'(칸 편집 중) = Ctrl+Alt+V 와 같은 창 · 편집 먼저 끝냄 ·
#     좁은 창(560)에서 테두리 ▾ · 줄바꿈 단추가 ⋯ 넘침 안일 때 '테두리…' → 테두리 창이 화면 안 · '줄바꿈' → 켬 · 넘침 창 닫힘
#   3 페이지 - 본문 커서 → Alt+Q / 🔍 / ⋯ 각각으로 '목차 넣기' · '쪽 나누기' · '각주' → 커서 블록 바로 뒤(블록 순서) · 각주 = 커서 앞 글자 ·
#     표 칸(k3) 실제 누름 → '위에 행 넣기' = 행 +1(그 행 위) · 표 밖이면 그 줄 흐림(.dis · aria-disabled) + 까닭 글 · Enter 해도 그대로 ·
#     도구줄 '넣기'(data-act=xref) 맨 위 '모두 보기 · 찾기…' → 패널 → 타일 '목차 넣기' 실제 누름 → 커서 자리 · 초점 본문 안
#   4 세 화면 - F1(단축키) 창이 떠 있을 때 Alt+Q 무시 · (슬라이드) 발표 중 Alt+Q 무시 · ⋯ 메뉴 실제 ↓ = 첫 항목(.kb · aria-activedescendant) · Esc 닫힘 ·
#     ?lang=en - #cmdpal · 넣기 패널 안(글 · aria-label · title · placeholder)에 한글 없음
# 실제 키 · 마우스 = CDP(Input.dispatchKeyEvent · insertText · dispatchMouseEvent - 요소의 지금 자리는 cdpJs 가 잰다) · 판정 = 상태 덤프 + 기대값 대조(실패하면 J(판정 값))
# 실행: 나중에(5667 · testlock 이 빌 때) clipx_run.py cmdfind_test   ·   생성: python mk_cmdfind.py [--out <json>]
import json
import sys
from pathlib import Path

SC = Path(__file__).resolve().parents[4] / "studio" / "tests" / "scenarios"


# ---------------------------------------------------------------- 시험 덱
def P_(i, t, **kw):
    return {"id": i, "type": "p", "runs": [{"t": t}] if t else [], **kw}


def CELL(i, t):
    return {"id": i, "blocks": [P_("p" + i, t)]}


SLIDE = {"id": "zcmd", "title": "기능 찾기 시험 슬라이드", "slides": [
    {"id": "s1", "elements": [{"id": "X", "type": "text", "x": 60, "y": 60, "w": 400, "h": 60, "text": "기능 찾기 시험", "size": 24}]},
    {"id": "s2", "elements": [{"id": "Y", "type": "text", "x": 60, "y": 60, "w": 400, "h": 60, "text": "둘째 장", "size": 24}]}]}
PBLOCKS = [P_("p0", "기능 찾기 시험 문서", style="title"), P_("p1", "첫 문단"), P_("p2", "둘째 문단"),
           {"id": "tq", "type": "table", "cols": [50, 50], "rows": [{"id": "q0", "cells": [CELL("k1", "가"), CELL("k2", "1")]},
                                                                  {"id": "q1", "cells": [CELL("k3", "나"), CELL("k4", "2")]},
                                                                  {"id": "q2", "cells": [CELL("k5", "다"), CELL("k6", "3")]}]},
           P_("p3", "끝 문단")]
SHEETD = {"id": "zcmdsh", "title": "기능 찾기 시험 시트", "kind": "sheet", "slides": [], "sheets": [
    {"id": "t1", "name": "S1", "cells": {"A1": "이름", "B1": "값", "A2": "가", "B2": 5, "A3": "나", "B3": 7, "A4": "다", "B4": 3}},
    {"id": "t2", "name": "S2", "cells": {"A1": 1}}]}

# ---------------------------------------------------------------- CDP 입력(mk_prefs.py 와 같은 꼴)
MODS = {"alt": 1, "ctrl": 2, "shift": 8}


def KEY(key, code, vk, mods=0, text=None, wait=120):
    p = {"key": key, "code": code, "windowsVirtualKeyCode": vk, "nativeVirtualKeyCode": vk, "modifiers": mods}
    return [{"method": "Input.dispatchKeyEvent", "params": {"type": "keyDown" if text else "rawKeyDown", **p, **({"text": text} if text else {})}, "wait": 20},
            {"method": "Input.dispatchKeyEvent", "params": {"type": "keyUp", **p}, "wait": wait}]


INS = lambda t, wait=400: [{"method": "Input.insertText", "params": {"text": t}, "wait": wait}]  # noqa: E731
DOWN = KEY("ArrowDown", "ArrowDown", 40, wait=300)
ENTER = KEY("Enter", "Enter", 13, text="\r", wait=700)
ESC = KEY("Escape", "Escape", 27, wait=400)
ALT_Q = KEY("q", "KeyQ", 81, MODS["alt"], wait=500)
CTRL_K = KEY("k", "KeyK", 75, MODS["ctrl"], wait=500)
SLASH = KEY("/", "Slash", 191, text="/", wait=500)
F1 = KEY("F1", "F1", 112, wait=500)
CTRL_ALT_V = KEY("v", "KeyV", 86, MODS["ctrl"] | MODS["alt"], wait=800)
NARROW = [{"method": "Emulation.setDeviceMetricsOverride", "params": {"width": 560, "height": 700, "deviceScaleFactor": 1, "mobile": False}, "wait": 900}]
WIDE = [{"method": "Emulation.clearDeviceMetricsOverride", "params": {}, "wait": 900}]

# ---------------------------------------------------------------- 공용 도우미(모든 단계 앞)
H = r"""const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s); const qa=(s)=>[...document.querySelectorAll(s)]; const J=(o)=>JSON.stringify(o);
const KD=(key,o,t)=>{const ev=new KeyboardEvent('keydown',{key,bubbles:true,cancelable:true,composed:true,...(o||{})});(t||document.activeElement||document.body).dispatchEvent(ev);return ev;};
const NC=window.NexaCmd||null;
const MS=(type,x,y,btn,bs,cc)=>({method:'Input.dispatchMouseEvent',params:{type,x,y,button:btn,buttons:bs,clickCount:cc||0},wait:type==='mouseReleased'?400:30});
const CLK=(el,right)=>{ if(!el) return []; if(el.scrollIntoView) el.scrollIntoView({block:'nearest'}); const R=el.getBoundingClientRect(); if(!R.width||!R.height) return []; const x=Math.round(R.left+R.width/2), y=Math.round(R.top+R.height/2), b=right?'right':'left', bs=right?2:1; return [MS('mouseMoved',x,y,'none',0),MS('mousePressed',x,y,b,bs,1),MS('mouseReleased',x,y,b,0,1)]; };
const CLKS=(s,right)=>J(CLK(q(s),right));
const lab=(b)=>{const s=[...b.querySelectorAll('span')].filter(x=>!x.classList.contains('k')).map(x=>x.textContent.trim()).filter(Boolean); return s.length?s[s.length-1]:b.textContent.replace('›','').replace(/^✓ /,'').trim();};
const firstMenu=()=>{const b=qa('.menu button[data-i]')[0]; return b?lab(b):null;};
const menuLabs=()=>qa('.menu button[data-i]').slice(0,6).map(lab);
const pal=()=>q('#cmdpal'); const palIn=()=>q('#cmdpal input');
const palFirst=()=>{const it=q('#cmdpal .it'); return it?((it.querySelector('.l')||{}).textContent||''):null;};
const palTop=()=>qa('#cmdpal .it').slice(0,4).map(it=>((it.querySelector('.l')||{}).textContent||'')+(it.classList.contains('dis')?'(dis)':''));
const AE=()=>{const a=document.activeElement; if(!a) return null; return a.id?'#'+a.id:a.tagName.toLowerCase()+(typeof a.className==='string'&&a.className?'.'+a.className.split(' ')[0]:'');};
const closeAll=async()=>{ if(NC&&NC.isOpen()) NC.close(); if(window.NexaKeys&&NexaKeys.isOpen()) NexaKeys.close();
  for(let i=0;i<3&&(q('.menu')||q('.nxc-back'));i++){ KD('Escape',{},document); await w(150); if(q('.menu')){ document.body.dispatchEvent(new MouseEvent('mousedown',{bubbles:true})); await w(120);} }
  if(q('.nx-open')&&window.NexaMenu&&NexaMenu.close) NexaMenu.close(); await w(60); return !pal()&&!q('.menu'); };
const showTool=async(s)=>{ const b=q(s); if(!b) return false; const pop=b.closest('.nx-morepop'); if(pop&&pop.hidden){ const m=pop.parentElement&&pop.parentElement.querySelector('.nx-more'); if(m){ m.click(); await w(300);} } return b.getClientRects().length>0; };
const visTiles=()=>qa('.menu .tile').filter(b=>b.style.display!=='none'&&!b.disabled).map(b=>b.dataset.ins);
const hang=(s)=>/[가-힣]/.test(s||'');
const HANG=(root)=>{ if(!root) return {none:true}; const t=root.textContent||''; const bad=(t.match(/[가-힣][가-힣\s·()'.,0-9~…-]*/g)||[]).slice(0,8);
  const attrs=[root,...root.querySelectorAll('*')].map(e=>[e.getAttribute('aria-label'),e.getAttribute('title'),e.getAttribute('placeholder')].filter(Boolean).join(' ')).filter(hang).slice(0,6); return {n:t.length,bad,attrs}; };
const mockClip=()=>{ try{ Object.defineProperty(navigator.clipboard,'read',{configurable:true,value:async()=>[{types:['text/plain'],getType:async(t)=>new Blob(['가'],{type:t})}]}); return true; }catch(e){ return false; } };
const clearRecent=()=>{ for(const k of Object.keys(localStorage)) if(k.indexOf('nexa-cmd-recent')===0) localStorage.removeItem(k); };
const TKEY=/^(version|rev|ts|mtime|savedAt|updatedAt|modifiedAt|editedAt)$/;
const STRIP=(d)=>{ const o=JSON.parse(J(d)); for(const k of Object.keys(o)) if(TKEY.test(k)||/saved|updated|modified/i.test(k)) delete o[k]; return o; };
const DP=(a,b,p,out)=>{ if(out.length>=8||J(a)===J(b)) return; if(a&&b&&typeof a==='object'&&typeof b==='object'){ for(const k of new Set([...Object.keys(a),...Object.keys(b)])) if(!TKEY.test(k)) DP(a[k],b[k],p+'/'+k,out); } else out.push([p,String(J(a)).slice(0,80),String(J(b)).slice(0,80)]); };
const SRV=async(id)=>STRIP(await (await fetch('/api/deck/'+id,{cache:'no-store'})).json());
const sigClip=()=>qa('.nxc-back button, .nxc-back input').map(e=>e.tagName+':'+Object.keys(e.dataset||{}).join('.')+':'+(e.textContent||'').trim().slice(0,12));
"""

# ---------------------------------------------------------------- 편집기별 도우미
SL = r"""const S=window.NexaStudioLink.S; await until(()=>S.id==='zcmd'&&S.deck&&S.deck.slides&&document.body.dataset.ready==='1'&&window.NexaCmd&&NexaCmd.ready(),15000);
if(S.id!=='zcmd'){ location.hash='#zcmd/1'; await until(()=>S.id==='zcmd',10000); }
const ID='zcmd', APP='slide', INSBTN='#addBtn';
const els=()=>S.deck.slides[S.cur].elements||[];
const esc=async()=>{ if(document.activeElement&&/^(INPUT|TEXTAREA|SELECT)$/.test(document.activeElement.tagName)) document.activeElement.blur(); if(S.mode!=='edit'){ KD('e',{},document); await w(150);} KD('Escape',{},document); await w(120); KD('Escape',{},document); await w(120); };
const base=async()=>{ await esc(); const a=document.activeElement; if(a&&a!==document.body&&a.blur) a.blur(); await w(80); };
const saved=async()=>{ await until(()=>!S.dirty,10000); await w(300); return !S.dirty; };
const DOC=()=>J(S.deck.slides);
const STARS=()=>((window.NexaShape&&NexaShape.KINDS)||[]).filter(k=>k.cat==='star').map(k=>k.id);
"""
PG = r"""await until(()=>window.NexaPageEditor&&document.body.dataset.ready==='1'&&q('#ed [data-id="p1"]')&&q('#ed td[data-id="k1"]')&&window.NexaCmd&&NexaCmd.ready(),20000); await w(200);
const E=NexaPageEditor, S=E.S, ID='zcmdpg', APP='page', INSBTN='#tools [data-act="xref"]';
const B=()=>S.deck.blocks; const blk=(id)=>B().find(b=>b.id===id); const idx=(id)=>B().findIndex(b=>b.id===id);
const txt=(b)=>(b.runs||[]).map(r=>r.t||'').join('');
const sel=async(id,a)=>{ E.ed.focus(); E.ed.select({id,off:a},{id,off:a}); document.dispatchEvent(new Event('selectionchange')); await w(200); };
const selEnd=async(id)=>sel(id,txt(blk(id)).length);
const base=async()=>{ await selEnd('p1'); };
const saved=async()=>{ await until(()=>!S.dirty,10000); await w(300); return !S.dirty; };
const DOC=()=>J(S.deck.blocks);
const TB=()=>blk('tq'); const ORDER=()=>B().map(b=>b.id+':'+b.type);
const inEd=()=>{const a=document.activeElement; return !!(a&&a.closest&&a.closest('#ed'));};
"""
SH = r"""await until(()=>window.NexaSheet&&NexaSheet.S&&NexaSheet.S.deck&&document.body.dataset.ready==='1'&&window.NexaCmd&&NexaCmd.ready(),15000);
const N=NexaSheet, X=N.x, S=N.S, ED=()=>X.ED(), ID='zcmdsh', APP='sheet', INSBTN='#tools [data-t="insert"]';
const TI=(id)=>S.deck.sheets.findIndex(s=>s.id===id);
const tab=async(id)=>{ const i=TI(id); if(S.ti!==i){ X.switchTab(i); await until(()=>X.sheet().id===id,5000); await w(250);} return X.sheet().id===id; };
const cellAt=async(r,c)=>{ await tab('t1'); if(S.edit) X.endEdit(false); X.selectCell(r,c); await w(60); X.focusGrid(); await w(100); };
const base=async()=>{ await cellAt(9,0); };
const saved=async()=>{ await until(()=>!S.dirty,10000); await w(300); return !S.dirty; };
const DOC=()=>J(S.deck.sheets.map(s=>({c:s.cells,d:s.drawings||[]})));
const cv=(k)=>{const c=X.sheet().cells[k]; return c&&typeof c==='object'?c.v:c;};
const draws=()=>X.sheet().drawings||[];
const FORM=(d)=>d?{type:d.type,shape:d.shape,at:d.at,dx:d.dx,dy:d.dy,w:d.w,h:d.h}:null;
const inPop=(s)=>{const b=q(s); return !!(b&&b.closest('.nx-morepop'));};
"""
ED_PRE = {"slide": SL, "page": PG, "sheet": SH}
ED_NAME = {"slide": "슬라이드", "page": "페이지", "sheet": "시트"}
ED_ID = {"slide": "zcmd", "page": "zcmdpg", "sheet": "zcmdsh"}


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


# ---------------------------------------------------------------- 여는 길 - (앞 단계 | None, 여는 단계의 pre 덧붙임, cdpJs, cdp 머리)
#   more = 두 단계: ① ⋯ 실제 누름 → 메뉴 맨 위 '기능 찾기…' ② 그 항목 실제 누름
ROUTE_NAME = {"ctrlk": "Ctrl+K", "slash": "/", "altq": "Alt+Q", "btn": "머리줄 🔍(실제 누름)", "more": "⋯ 맨 위 '기능 찾기…'(실제 누름)", "drawer": "☰ 서랍 '기능 찾기'"}
# 실제 Esc 로 닫은 뒤 초점 - nexa-cmd.js backTarget: Ctrl+K · / 는 body 에서 열었으므로(연 요소가 body) ⋯ · Alt+Q 는 🔍 · ☰ 는 menu.js NOTICE.btn(☰ 단추)
BACK = {"ctrlk": "#moreBtn", "slash": "#moreBtn", "altq": "#cmdBtn", "btn": "#cmdBtn", "more": "#moreBtn", "drawer": "#menuBtn"}
DRAWER_PRE = r""" q('#menuBtn').click(); const it=await until(()=>q('.nx-open')&&q('.nx-item[data-cmdfind]'),3000); if(it) it.click(); await until(()=>pal(),2000); await w(150);"""
MORE_CHK = r"""await until(()=>q('.menu'),2000); await w(150); const f=firstMenu(); return f==='기능 찾기…'||J({f,labs:menuLabs()});"""


def opener(app, route, pre, label):
    """→ (앞 단계 목록, 여는 단계 kw(pre · cdpjs · cdp 머리))"""
    if route == "more":
        st = step(app, f"{label} ① ⋯ 실제 누름 → 메뉴 맨 위 항목 = '기능 찾기…'", MORE_CHK, pre=pre, cdpjs="return CLKS('#moreBtn');")
        return [st], {"pre": None, "cdpjs": "return J(CLK(qa('.menu button[data-i]')[0]));", "head": []}
    if route == "btn":
        return [], {"pre": pre, "cdpjs": "return CLKS('#cmdBtn');", "head": []}
    if route == "drawer":
        # pre 끝의 'return true;' 뒤에 붙이면 서랍 여는 코드가 돌지 않는다 - 떼고 붙인 뒤 다시 return
        body = pre.rstrip()
        if body.endswith("return true;"):
            body = body[: -len("return true;")]
        return [], {"pre": body + DRAWER_PRE + " return true;", "cdpjs": None, "head": []}
    return [], {"pre": pre, "cdpjs": None, "head": {"altq": ALT_Q, "ctrlk": CTRL_K, "slash": SLASH}[route]}


# ---------------------------------------------------------------- 0. 열고 닫기만 → 저장 JSON 같음(세 화면)
def json_steps(app):
    panel_pre = {"slide": "await closeAll(); await base(); return true;",
                 "page": "await closeAll(); await base(); NexaCmd.insert(q(INSBTN)||q('#moreBtn')); await until(()=>q('.menu .inspanel'),2000); await w(200); return true;",
                 "sheet": "await closeAll(); await base(); await showTool(INSBTN); return true;"}[app]
    panel_cdpjs = None if app == "page" else "return CLKS(INSBTN);"
    return [
        step(app, "열고 닫기만 ① 기준 - 서버 덱 JSON(시각 · 판 필드 제외) · 화면 문서 기억",
             r"""await closeAll(); await saved(); window.__zj0=await SRV(ID); window.__zdoc=DOC(); return !!window.__zj0&&!S.dirty||J({dirty:S.dirty});"""),
        step(app, "열고 닫기만 ② 실제 Alt+Q → #cmdpal · 'zz' 입력 → 실제 Esc → 닫힘(실행 없음)",
             r"""await w(300); const r={open:!!pal(), doc:DOC()===window.__zdoc}; return (!r.open&&r.doc)||J(r);""",
             pre="await closeAll(); await base(); return true;", cdp=ALT_Q + INS("zz") + ESC),
        step(app, "열고 닫기만 ③ 넣기 패널 열기(실제 누름) → '별' 입력 → 실제 Esc → 닫힘(실행 없음)",
             r"""await w(300); const r={menu:!!q('.menu .inspanel'), doc:DOC()===window.__zdoc}; await closeAll(); return (!r.menu&&r.doc)||J(r);""",
             pre=panel_pre, cdpjs=panel_cdpjs, cdp=INS("별") + ESC),
        step(app, "열고 닫기만 ④ 1.5초 뒤 서버 덱 JSON 같음 · 화면 문서 같음 · dirty 없음",
             r"""await w(1500); const now=await SRV(ID), dd=[]; DP(window.__zj0,now,'',dd); const r={dd, doc:DOC()===window.__zdoc, dirty:!!S.dirty}; return (!dd.length&&r.doc&&!r.dirty)||J(r);"""),
    ]


# ---------------------------------------------------------------- 1. 슬라이드
def slide_steps():
    a = "slide"
    st = []
    for route in ("ctrlk", "slash", "altq", "btn", "more", "drawer"):
        nm = ROUTE_NAME[route]
        before, o = opener(a, route, "await closeAll(); await base(); return true;", nm)
        st += before
        st.append(step(a, f"{nm} → #cmdpal 열림 · 검색 칸 초점 · 'pdf' 실제 입력 → 첫 줄 'PDF 내보내기'",
                       r"""await until(()=>pal(),2000); await w(200); const r={open:!!pal(), focus:document.activeElement===palIn(), v:palIn()&&palIn().value, first:palFirst(), top:palTop()}; return (r.open&&r.focus&&r.v==='pdf'&&r.first==='PDF 내보내기')||J(r);""",
                       pre=o["pre"], cdpjs=o["cdpjs"], cdp=o["head"] + INS("pdf")))
        st.append(step(a, f"{nm} → 실제 Esc → 닫힘 · 초점 = {BACK[route]}(연 자리)",
                       r"""await w(200); const r={open:!!pal(), ae:AE()}; return (!r.open&&r.ae==='__B__')||J(r);""".replace("__B__", BACK[route]), cdp=ESC))
    st.append(step(a, "＋ 넣기 ▾(실제 누름) → #menu .inspanel · #menu .insq 초점 · .insg[data-g] 11 묶음 · .tile[data-ins] 있음",
                   r"""await until(()=>q('#menu .inspanel'),2000); await w(200); window.__zn0=els().length; const r={panel:!!q('#menu .inspanel'), insq:!!q('#menu .insq'), focus:document.activeElement===q('#menu .insq'), g:qa('#menu .insg[data-g]').map(g=>g.dataset.g), tiles:qa('#menu .tile[data-ins]').length};
return (r.panel&&r.insq&&r.focus&&r.g.length===11&&r.tiles>20)||J(r);""",
                   pre="await closeAll(); await base(); return true;", cdpjs="return CLKS(INSBTN);"))
    st.append(step(a, "넣기 패널 '별' 실제 입력 → Enter → 별 도형 하나(개체 +1 · shape 가 NexaShape '별 및 현수막' 갈래)",
                   r"""await w(400); const L=els(), nw=L[L.length-1]; const r={n0:window.__zn0, n:L.length, type:nw&&nw.type, shape:nw&&nw.shape, stars:STARS().slice(0,6), menu:!!q('.menu')};
return (r.n===r.n0+1&&r.type==='shape'&&STARS().includes(r.shape)&&!r.menu)||J(r);""",
                   cdp=INS("별") + ENTER))
    return st


# ---------------------------------------------------------------- 2. 시트
def sheet_steps():
    a = "sheet"
    return [
        step(a, "＋ 넣기 ▾(실제 누름) → 패널 · 검색 칸에 실제 입력 '화살표' → 격자로 안 샘(편집 안 함 · C8 그대로) · 첫 타일 = shape:arrow",
             r"""await w(300); const r={panel:!!q('.menu .inspanel'), v:(q('.menu .insq')||{}).value, focus:document.activeElement===q('.menu .insq'), edit:!!S.edit, c8:J(X.sheet().cells.C8||null), first:visTiles()[0], tiles:visTiles().slice(0,4)};
return (r.panel&&r.v==='화살표'&&r.focus&&!r.edit&&r.c8===window.__zc8&&r.first==='shape:arrow')||J(r);""",
             pre=r"""await closeAll(); await cellAt(7,2); window.__zc8=J(X.sheet().cells.C8||null); window.__zd0=draws().length; await showTool(INSBTN); return true;""",
             cdpjs="return CLKS(INSBTN);", cdp=INS("화살표", 500)),
        step(a, "Enter → 화살표 하나(지금 칸 C8 · 폭 160 · 높이 0 · 패널 닫힘)",
             r"""await w(300); const L=draws(), d=L[L.length-1]; window.__zA=FORM(d); const r={n0:window.__zd0, n:L.length, f:window.__zA, menu:!!q('.menu')};
return (r.n===r.n0+1&&r.f&&r.f.shape==='arrow'&&r.f.at==='C8'&&r.f.w===160&&r.f.h===0&&!r.menu)||J(r);""", cdp=ENTER),
        step(a, "C8 실제 오른쪽 클릭 → '넣기 ›' → '도형 넣기 - 화살표' → 넣기 패널로 넣은 것과 꼴 · 크기 · 자리 같음",
             r"""const m=await until(()=>q('.menu'),2000); if(!m) return J({noMenu:true}); const g=qa('.menu button[data-sub]').find(b=>lab(b)==='넣기'); if(!g) return J({noSub:menuLabs()}); g.click(); await w(350);
const it=qa('.menu button[data-i]').find(b=>/^도형 넣기 - .*화살표/.test(lab(b))); if(!it) return J({noItem:menuLabs()}); it.click(); await w(400);
const L=draws(), d=L[L.length-1], f=FORM(d); const r={n0:window.__zd1, n:L.length, f, panel:window.__zA}; return (r.n===r.n0+1&&J(f)===J(window.__zA))||J(r);""",
             # 앞 단계 화살표가 C8 위 가장자리에 있어 칸 가운데를 누르면 도형 메뉴가 뜬다 - 도형 고름을 풀고 칸 왼쪽 아래 가까이를 누른다(오른쪽 아래는 채우기 손잡이)
             pre=r"""await closeAll(); S.drawSel=null; await cellAt(7,2); window.__zd1=draws().length; return true;""",
             cdpjs=r"""const td=q('#grid td[data-r="7"][data-c="2"]'); if(!td) return J([]); td.scrollIntoView({block:'center'}); const R=td.getBoundingClientRect(), x=Math.round(R.left+6), y=Math.round(R.bottom-4); return J([MS('mouseMoved',x,y,'none',0),MS('mousePressed',x,y,'right',2,1),MS('mouseReleased',x,y,'right',0,1)]);"""),
        step(a, "A1:B4 고른 뒤 ＋ 넣기 ▾(실제 누름) → 패널에 차트 타일(.tile[data-ins=chart:column])",
             r"""await until(()=>q('.menu .inspanel'),2000); await w(200); const r={tile:!!q('.menu .tile[data-ins="chart:column"]'), charts:qa('.menu .tile[data-ins^="chart:"]').map(b=>b.dataset.ins).slice(0,6), sel:J(S.sel)}; return r.tile||J(r);""",
             pre=r"""await closeAll(); await cellAt(0,0); X.selectCell(3,1,true); await w(200); window.__zd2=draws().length; await showTool(INSBTN); return true;""",
             cdpjs="return CLKS(INSBTN);"),
        step(a, "차트 타일 실제 누름 → 차트 하나 · 범위 = 고른 범위 A1:B4",
             r"""await w(500); const L=draws(), d=L[L.length-1]; const r={n0:window.__zd2, n:L.length, type:d&&d.type, range:d&&d.range, chart:d&&d.chart}; return (r.n===r.n0+1&&r.type==='chart'&&r.range==='A1:B4'&&r.chart==='column')||J(r);""",
             cdpjs="""return CLKS('.menu .tile[data-ins="chart:column"]');"""),
        step(a, "골라 붙여넣기 ① 기준 - A10 에서 실제 Ctrl+Alt+V → 창(.nxc-back) 모양 기억 → 닫기",
             r"""const ok=await until(()=>q('.nxc-back'),3000); if(!ok) return J({noDlg:true, ae:AE()}); await w(200); window.__zsig=sigClip(); KD('Escape',{},document); await until(()=>!q('.nxc-back'),2000); return window.__zsig.length>0||J({sig:window.__zsig});""",
             pre=r"""await closeAll(); await cellAt(9,0); mockClip(); return true;""", cdp=CTRL_ALT_V),
        step(a, "골라 붙여넣기 ② H7 편집 중('zq' 실제 입력) Alt+Q '골라 붙여넣기' Enter → 편집 먼저 끝남(H7 = zq) · Ctrl+Alt+V 와 같은 창",
             r"""const ok=await until(()=>q('.nxc-back'),3000); await w(200); const r={dlg:!!ok, same:J(sigClip())===J(window.__zsig), edit:!!S.edit, h7:cv('H7'), pal:!!pal(), sig:sigClip().slice(0,6)}; KD('Escape',{},document); await until(()=>!q('.nxc-back'),2000);
return (r.dlg&&r.same&&!r.edit&&r.h7==='zq'&&!r.pal)||J(r);""",
             pre=r"""await closeAll(); mockClip(); await cellAt(6,7); X.startEdit('enter',''); await w(200); ED().focus(); return !!S.edit;""",
             cdp=INS("zq", 200) + ALT_Q + INS("골라 붙여넣기") + ENTER),
        step(a, "좁은 창(560 × 700) - 테두리 ▾([data-t=border]) · 줄바꿈([data-t=wrap]) 단추가 ⋯ 넘침(.nx-morepop) 안",
             r"""await closeAll(); await w(300); const r={iw:innerWidth, border:inPop('#tools [data-t="border"]'), wrap:inPop('#tools [data-t="wrap"]')}; return (r.iw<=560&&r.border&&r.wrap)||J(r);""", cdp=NARROW),
        step(a, "좁은 창 - Alt+Q '테두리…' Enter → 테두리 창(.menu.nx-border)이 화면 안(좌우 · 위아래 · 크기 > 0)",
             r"""const m=await until(()=>q('.menu.nx-border'),3000); await w(200); const R=m?m.getBoundingClientRect():null; const r={m:!!m, iw:innerWidth, ih:innerHeight, R:R&&[Math.round(R.left),Math.round(R.top),Math.round(R.right),Math.round(R.bottom)], pal:!!pal()}; await closeAll();
return (r.m&&R.width>0&&R.height>0&&R.left>=0&&R.top>=0&&R.right<=r.iw&&R.bottom<=r.ih&&!r.pal)||J(r);""",
             pre=r"""await closeAll(); await cellAt(1,1); return true;""", cdp=ALT_Q + INS("테두리…") + ENTER),
        step(a, "좁은 창 - Alt+Q '줄바꿈' Enter → B3 줄바꿈 켬 · 넘침 창 닫힘 · 화면 밖에 뜬 창 없음",
             r"""await w(400); const o=X.cellObj(X.sheet(),'B3')||{}; const st=(X.styleOf&&X.styleOf(o.s))||{}; const off=qa('.menu, .nx-morepop').filter(e=>!e.hidden&&e.getClientRects().length).map(e=>{const R=e.getBoundingClientRect(); return [e.className,Math.round(R.left),Math.round(R.top),Math.round(R.right),Math.round(R.bottom)];});
const r={wrap:o.wrap===true||st.wrap===true, open:off, pal:!!pal()}; await closeAll(); return (r.wrap&&!r.open.length&&!r.pal)||J(r);""",
             pre=r"""await closeAll(); await cellAt(2,1); return true;""", cdp=ALT_Q + INS("줄바꿈") + ENTER),
        step(a, "  (창 크기 되돌림)", r"""return innerWidth>1000||J({iw:innerWidth});""", cdp=WIDE),
    ]


# ---------------------------------------------------------------- 3. 페이지
PCMD = {"toc": ("목차 넣기", "p1"), "break": ("쪽 나누기", "p1"), "fn": ("각주", "p2")}


def page_judge(cmd, route):
    if cmd == "fn":
        return r"""await w(500); window.prompt=window.__zpr||window.prompt; const R=blk('p2').runs||[], last=R[R.length-1]||{}; const r={fn:last.fn, t:last.t, n0:window.__zn, n:B().length, pal:!!pal(), inEd:inEd(), top:palTop()};
return (r.fn==='ZFN-__R__'&&r.t==='단'&&r.n===r.n0&&!r.pal)||J(r);""".replace("__R__", route)
    typ = {"toc": "toc", "break": "break"}[cmd]
    return r"""await w(400); const i=idx('__AT__'), nx=B()[i+1]; const r={next:nx&&nx.type, kind:nx&&nx.kind, n0:window.__zn, n:B().length, pal:!!pal(), inEd:inEd(), order:ORDER().slice(0,6)};
return (r.next==='__T__'&&r.n===r.n0+2&&!r.pal&&r.inEd__K__)||J(r);""".replace("__AT__", PCMD[cmd][1]).replace("__T__", typ).replace("__K__", "&&r.kind==='page'" if cmd == "break" else "")


def page_steps():
    a = "page"
    st = []
    for cmd in ("toc", "break", "fn"):
        label, at = PCMD[cmd]
        for route in ("altq", "btn", "more"):
            nm = f"{ROUTE_NAME[route]} → '{label}'"
            pre = r"""await closeAll(); if(!window.__zpr) window.__zpr=window.prompt; window.prompt=()=>'ZFN-__R__'; window.__zn=B().length; await selEnd('__AT__'); return true;""".replace("__R__", route).replace("__AT__", at)
            before, o = opener(a, route, pre, nm)
            st += before
            where = "커서 앞 글자(p2 '단')에 각주 ZFN-" + route if cmd == "fn" else f"커서 블록 {at} 바로 뒤에 {label}"
            st.append(step(a, f"{at} 끝 커서 · {nm} 실제 입력 · Enter → {where} · 창 닫힘",
                           page_judge(cmd, route), pre=o["pre"], cdpjs=o["cdpjs"], cdp=o["head"] + INS(label) + ENTER))
    st.append(step(a, "표 칸 k3 실제 누름 → Alt+Q '위에 행 넣기' Enter → 행 +1 · 새 행이 k3 행(q1) 바로 위",
                   r"""await w(500); const rows=TB().rows.map(r=>r.id), i=rows.indexOf('q1'); const r={r0:window.__zr0, rows, i, newRow:rows[i-1], pal:!!pal()};
return (rows.length===r.r0.length+1&&i===2&&!r.r0.includes(r.newRow)&&!r.pal)||J(r);""",
                   pre=r"""await closeAll(); window.__zr0=TB().rows.map(r=>r.id); return true;""",
                   cdpjs=r"""const td=q('#ed td[data-id="k3"]'); if(td) td.scrollIntoView({block:'center'}); return J(CLK(td));""",
                   cdp=ALT_Q + INS("위에 행 넣기") + ENTER))
    st.append(step(a, "본문(표 밖) 커서 · Alt+Q '위에 행 넣기' → 그 줄 흐림(.dis · aria-disabled) + 까닭 '표 칸에 커서를 둔 뒤' · Enter 해도 행 그대로 · 창 그대로",
                   r"""await w(300); const it=q('#cmdpal .it'); const r={open:!!pal(), first:palFirst(), dis:!!(it&&it.classList.contains('dis')), aria:it&&it.getAttribute('aria-disabled'), why:it&&((it.querySelector('.why')||{}).textContent||''), rows:TB().rows.length, r0:window.__zr0n};
await closeAll(); return (r.open&&r.first==='위에 행 넣기'&&r.dis&&r.aria==='true'&&r.why==='표 칸에 커서를 둔 뒤'&&r.rows===r.r0)||J(r);""",
                   pre=r"""await closeAll(); await selEnd('p1'); window.__zr0n=TB().rows.length; return true;""",
                   cdp=ALT_Q + INS("위에 행 넣기") + ENTER))
    st.append(step(a, "p2 끝 커서 · 도구줄 '넣기'(data-act=xref) 실제 누름 → 메뉴 맨 위 항목 '모두 보기 · 찾기…'",
                   r"""await until(()=>q('.menu'),2000); await w(150); const f=firstMenu(); return f==='모두 보기 · 찾기…'||J({f,labs:menuLabs()});""",
                   pre=r"""await closeAll(); await selEnd('p2'); window.__zn=B().length; await showTool(INSBTN); return true;""",
                   cdpjs="return CLKS(INSBTN);"))
    st.append(step(a, "'모두 보기 · 찾기…' 실제 누름 → 넣기 패널(.menu .inspanel · .insg[data-g] · .tile[data-ins=toc])",
                   r"""await until(()=>q('.menu .inspanel'),2000); await w(200); const r={g:qa('.menu .insg[data-g]').map(g=>g.dataset.g), toc:!!q('.menu .tile[data-ins="toc"]')}; return (r.g.length>=4&&r.toc)||J(r);""",
                   cdpjs="return J(CLK(qa('.menu button[data-i]')[0]));"))
    st.append(step(a, "타일 '목차 넣기' 실제 누름 → 커서 자리(p2 바로 뒤)에 목차 · 패널 닫힘 · 초점 · 커서 본문 안",
                   r"""await w(500); const i=idx('p2'), nx=B()[i+1]; let s=null; try{ s=E.ed.selection(); }catch(e){} const r={next:nx&&nx.type, n0:window.__zn, n:B().length, menu:!!q('.menu'), inEd:inEd(), sel:!!s, order:ORDER().slice(0,8)};
return (r.next==='toc'&&r.n===r.n0+2&&!r.menu&&r.inEd&&r.sel)||J(r);""",
                   cdpjs="""return CLKS('.menu .tile[data-ins="toc"]');"""))
    return st


# ---------------------------------------------------------------- 4. 세 화면 - F1 · 발표 중 Alt+Q 무시 · 메뉴 키 이동
def common_tail(app):
    st = [step(app, "F1(단축키) 창이 떠 있을 때 실제 Alt+Q → #cmdpal 안 뜸 · 단축키 창 그대로",
               r"""await w(200); const r={keys:!!(window.NexaKeys&&NexaKeys.isOpen()), pal:!!pal()}; await closeAll(); return (r.keys&&!r.pal)||J(r);""",
               pre="await closeAll(); await base(); return true;", cdp=F1 + ALT_Q)]
    if app == "slide":
        st.append(step(app, "발표 중 실제 Alt+Q → #cmdpal 안 뜸 → 발표 끝(Esc)",
                       r"""await w(200); const r={show:q('#present').classList.contains('show'), pal:!!pal()}; KD('Escape',{},document); await until(()=>!q('#present').classList.contains('show'),3000); await w(300); if(document.fullscreenElement){ try{ await document.exitFullscreen(); }catch(e){} }
r.end=!q('#present').classList.contains('show'); await closeAll(); return (r.show&&!r.pal&&r.end)||J(r);""",
                       pre=r"""await closeAll(); await base(); q('#presentBtn').click(); await until(()=>q('#present').classList.contains('show'),3000); await w(400); return true;""",
                       cdp=ALT_Q))
    st.append(step(app, "⋯ 실제 누름 → 실제 ↓ → 첫 항목('기능 찾기…')에 .kb · 메뉴 aria-activedescendant = 그 id",
                   r"""await w(200); const m=q('.menu'), kb=m&&m.querySelector('button.kb'), first=qa('.menu button[data-i]').filter(b=>!b.disabled)[0]; const r={menu:!!m, kb:kb?lab(kb):null, isFirst:!!kb&&kb===first, ad:m&&m.getAttribute('aria-activedescendant'), id:kb&&kb.id};
return (r.menu&&r.isFirst&&r.kb==='기능 찾기…'&&r.ad&&r.ad===r.id)||J(r);""",
                   pre="await closeAll(); await base(); return true;", cdpjs="return CLKS('#moreBtn');", cdp=DOWN))
    st.append(step(app, "메뉴에서 실제 Esc → 메뉴 닫힘 · #cmdpal 안 뜸",
                   r"""await w(200); const r={menu:!!q('.menu'), pal:!!pal()}; await closeAll(); return (!r.menu&&!r.pal)||J(r);""", cdp=ESC))
    return st


# ---------------------------------------------------------------- 영어 ?lang=en
EN = r"""await closeAll(); const eff=await until(()=>window.I18N&&I18N.effective&&I18N.effective()==='en',5000); NexaCmd.open(); await until(()=>pal(),2000); await w(700);
const r={eff:!!eff, pal:HANG(pal())}; await closeAll();
__PANEL__ await until(()=>q('.menu .inspanel'),2000); await w(700); r.panel=HANG(q('.menu .inspanel')); await closeAll();
const okH=(h)=>h&&!h.none&&h.n>20&&!h.bad.length&&!h.attrs.length; return (r.eff&&okH(r.pal)&&okH(r.panel))||J(r);"""
EN_PANEL = {"slide": "q(INSBTN).click();", "page": "NexaCmd.insert(q(INSBTN)||q('#moreBtn'));", "sheet": "await showTool(INSBTN); q(INSBTN).click();"}


def en_step(app):
    return step(app, "영어 ?lang=en - #cmdpal · 넣기 패널(.inspanel) 안(글 · aria-label · title · placeholder)에 한글 없음",
                EN.replace("__PANEL__", EN_PANEL[app]))


# ---------------------------------------------------------------- 준비 · 정리(허브 = 슬라이드 편집기 tbltest)
MKPG = r"""const mkPage=async()=>{ const tp=await (await fetch('/api/deck/zzcmpage',{cache:'no-store'})).json(); delete tp.version; const pg={...(tp.page||{}),header:{blocks:[]},footer:{blocks:[]},number:{show:false,pos:'footer-center'},first:null}; delete pg.even;
 const d={...tp,id:'zcmdpg',title:'기능 찾기 시험 페이지',blocks:__PB__,objects:[],page:pg}; delete d.comments; return d; };
const putD=async(id,d)=>(await fetch('/api/deck/'+id+'?force=1',{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)})).status;
const putAll=async()=>{ const a=await putD('zcmd',__SD__), b=await putD('zcmdpg',await mkPage()), c=await putD('zcmdsh',__HD__); return {a,b,c}; };
""".replace("__PB__", json.dumps(PBLOCKS, ensure_ascii=False)).replace("__SD__", json.dumps(SLIDE, ensure_ascii=False)).replace("__HD__", json.dumps(SHEETD, ensure_ascii=False))
MAKE = MKPG + r"""if(sessionStorage.getItem('zcmd-lang')===null) sessionStorage.setItem('zcmd-lang',J(localStorage.getItem('nexa-lang')));
clearRecent(); const r=await putAll(); return (r.a===200&&r.b===200&&r.c===200)||J(r);"""
LANG_BACK = r"""const v=JSON.parse(sessionStorage.getItem('zcmd-lang')||'null'); if(v===null) localStorage.removeItem('nexa-lang'); else localStorage.setItem('nexa-lang',v);"""
CLEAN = LANG_BACK + r"""
const del=async(id)=>{ const r=await fetch('/api/decks',{method:'POST',headers:{'Content-Type':'application/json'},body:J({action:'delete',id})}); let j=null; try{ j=await r.json(); }catch(e){} return !!(j&&j.ok); };
const r={del:[await del('zcmd'), await del('zcmdpg'), await del('zcmdsh')]}; clearRecent(); sessionStorage.removeItem('zcmd-lang');
const lst=await (await fetch('/api/decks',{cache:'no-store'})).text(); r.left=['zcmd','zcmdpg','zcmdsh'].filter(id=>lst.includes('"'+id+'"'));
r.recent=Object.keys(localStorage).filter(k=>k.indexOf('nexa-cmd-recent')===0); return (r.del.every(Boolean)&&!r.left.length&&!r.recent.length)||J(r);"""

URL = {"slide": lambda q: f"/studio/?{q}#zcmd/1", "page": lambda q: f"/studio/page.html?deck=zcmdpg&{q}", "sheet": lambda q: f"/studio/sheet.html?deck=zcmdsh&{q}"}
MAIN = {"slide": slide_steps, "page": page_steps, "sheet": sheet_steps}


def build():
    pages = [{"url": "/studio/#tbltest/1", "wait": 2500, "steps": [bare("준비 - 최근 쓴 것(nexa-cmd-recent*) 지우기 · nexa-lang 기억 · 시험 덱 셋 PUT(zcmd 슬라이드 · zcmdpg 페이지(zzcmpage 본뜸 · 표 tq) · zcmdsh 시트)", MAKE)]}]
    for app in ("slide", "page", "sheet"):  # 편집하기 전에 - 열고 닫기만 한 저장 JSON
        pages.append({"url": URL[app]("x=json"), "wait": 3000, "steps": json_steps(app)})
    for app in ("slide", "page", "sheet"):
        pages.append({"url": URL[app]("p=1"), "wait": 3000, "steps": MAIN[app]() + common_tail(app)})
    for app in ("slide", "page", "sheet"):
        pages.append({"url": URL[app]("lang=en"), "wait": 3000, "steps": [en_step(app)]})
    pages.append({"url": "/studio/?h=2#tbltest/1", "wait": 2500, "steps": [bare("정리 - 덱 셋 지우기(휴지통) · 최근 쓴 것 지우기 · nexa-lang 되돌림 · /api/decks 목록에 없음", CLEAN)]})
    return {"base": "http://127.0.0.1:5667", "timeout": 1800, "pages": pages}


if __name__ == "__main__":
    out = Path(sys.argv[sys.argv.index("--out") + 1]) if "--out" in sys.argv else SC / "cmdfind_test.json"
    doc = build()
    out.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print("ok", out.name, sum(len(p["steps"]) for p in doc["pages"]), "단계")
