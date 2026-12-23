# 속성 통일 2단계(0.26.61 - 세 편집기 개체 링크) 화면 시나리오 → studio/tests/scenarios/objlink_test.json
#   덱 = zol(슬라이드 2장) · zolpg(페이지 - zzcmpage 를 본뜸 · 긴 본문 끝에 제목 hd1 · 책갈피 bm1) · zolsh(시트 - 탭 S1 · S2) - 이 시나리오 전용. 끝에 지운다(휴지통).
#   시작 · 끝에 localStorage nexa-sizelock:* · nexa-alignTo:* · nexa-guides 를 지운다(다른 시나리오 기억을 물려받지 않게).
# 덮는 것(단계 이름 머리 = [편집기] · 번호 = 요청 단계 ①~⑩):
#   ① 링크 칸(input[data-nx-link] · .nx-linkrow · [열기] button[data-nx-linkopen][data-nx-keep]) 입력 → 저장 필드 link · www. → https:// · data-link 속성 · 빈 값 = 키 삭제
#   ② javascript: · data: · file: 거절 → link 없음 · 칸 되돌림(NexaShape.linkSafe 도 "")
#   ③ 문서 안 #대상 - 세 편집기 모두 없는 대상 거절(공용 linkWhy + bindLink check · 3931576) · 칸은 원래 값으로
#   ④ [열기] 꺼짐(링크 없음) / 켜짐 · Ctrl+누르기(CDP modifiers 2) = 바깥 주소 window.open(주소, '_blank', 'noopener')(가로채 인자 확인) · 문서 안 = 이동 · 그냥 누르기 = 고르기만
#   ⑤ 잠긴 개체 → 칸 disabled · [열기] 켜짐(열림) · 다른 길로 온 change 도 고치지 않음(페이지 · 시트) · 기능 찾기 objLink 꺼짐
#   ⑥ 기능 찾기 objLink('개체 링크…') → 속성 탭 링크 칸에 초점 · 잠긴 것 · 선 · 여럿(시트)은 꺼짐
#   ⑦ 선 · 차트에는 링크 칸 없음(슬라이드 차트는 기존대로 칸이 있다 - 코드 studio.js 는 선만 뺀다)
#   ⑧ 슬라이드 기존 링크 회귀(data-k="link" 저장 · .rs-el[data-link] · 서식 줄 🔗 메뉴도 같은 거르기)
#   ⑨ 실행 취소 한 번 = 한 단계 ⑩ 저장 → 다시 열기에도 link 그대로
#   ⑨-2(시트) 탭 이름 바꾸기(탭 두 번 누르기 → 이름 칸 → Enter) → 모든 탭의 개체 link · 칸 link 가 새 이름(따옴표 규칙) · Ctrl+Z 한 번에 함께 복귀(PG-234 · 7e67190)
# 판정 = 상태 · DOM · 저장 JSON(/api/deck/<id>) 대조(실패하면 J(판정 값)) - window.open 은 단계 안에서 가로챘다가 되돌린다(새 창을 띄우지 않는다)
# 실행: 나중에(5667 · testlock 이 빌 때) clipx_run.py objlink_test   ·   생성: python mk_objlink.py [--out <json>]
import json
import sys
from pathlib import Path

SC = Path(__file__).resolve().parents[4] / "studio" / "tests" / "scenarios"
IMG = "assets/images/t.png"


# ---------------------------------------------------------------- 시험 덱(링크 값은 MAKE 의 JS 에서 홑따옴표로 넣는다 - JSON 안 // 경고 피함)
def RECT(i, x, y, w, h, fill="#88CCEE", **kw):
    return {"id": i, "type": "rect", "x": x, "y": y, "w": w, "h": h, "fill": fill, **kw}


CHART = {"id": "CH", "type": "chart", "chart": "bar", "x": 760, "y": 300, "w": 360, "h": 240, "categories": ["1분기", "2분기"],
         "series": [{"name": "매출", "values": [120, 150]}]}
SLIDE = {"id": "zol", "title": "개체 링크 시험 슬라이드", "slides": [
    {"id": "s1", "elements": [RECT("R1", 100, 80, 200, 120), RECT("R2", 360, 80, 200, 120, "#F59E0B"), RECT("R3", 620, 80, 200, 120, "#22A06B"),
                              RECT("LK", 100, 320, 200, 120, "#CCCCCC", locked=True),
                              {"id": "LN", "type": "line", "x1": 380, "y1": 400, "x2": 700, "y2": 400, "color": "#333333", "width": 2}, CHART]},
    {"id": "s2", "elements": [RECT("R9", 100, 80, 200, 120)]}]}
SL_LINKS = {"R2": "https://ext.example.com", "R3": "#2", "LK": "https://locked.example.com"}

LONG = "개체 링크 시험 - 문서 안 대상으로 이동하는지 보려고 본문을 길게 채운다. " * 5
PBLOCKS = ([{"id": "p01", "type": "p", "runs": [{"t": "개체 링크 시험 첫 문단"}]}]
           + [{"id": f"f{i:02d}", "type": "p", "runs": [{"t": f"채움 {i} - " + LONG}]} for i in range(1, 41)]
           + [{"id": "hd1", "type": "p", "style": "h1", "runs": [{"t": "목표 제목"}]},
              {"id": "f41", "type": "p", "runs": [{"t": "채움 41 - " + LONG}]},
              {"id": "pbm", "type": "p", "bm": "bm1", "runs": [{"t": "책갈피 문단"}]},
              {"id": "f42", "type": "p", "runs": [{"t": "채움 42 - " + LONG}]}])
POBJS = [{"id": "P1", "type": "shape", "shape": "rect", "anchor": "p01", "rel": "page", "x": 30, "y": 40, "w": 30, "h": 18, "line": None, "fill": "#88CCEE"},
         {"id": "Q1", "type": "shape", "shape": "rect", "anchor": "p01", "rel": "page", "x": 75, "y": 40, "w": 30, "h": 18, "line": None, "fill": "#F59E0B"},
         {"id": "Q2", "type": "shape", "shape": "rect", "anchor": "p01", "rel": "page", "x": 120, "y": 40, "w": 30, "h": 18, "line": None, "fill": "#22A06B"},
         {"id": "LK", "type": "shape", "shape": "rect", "anchor": "p01", "rel": "page", "x": 30, "y": 75, "w": 30, "h": 18, "fill": "#CCCCCC", "locked": True},
         {"id": "G1", "type": "image", "src": IMG, "anchor": "p01", "rel": "page", "x": 75, "y": 75, "w": 30, "h": 18},
         {"id": "LN", "type": "shape", "shape": "line", "anchor": "p01", "rel": "page", "x": 120, "y": 85, "w": 40, "h": 0, "line": {"c": "#333333", "w": 1}}]
PG_LINKS = {"Q1": "https://ext.example.com", "Q2": "#bm1", "LK": "https://locked.example.com"}
T0 = {"A1": "분기", "B1": "매출", "A2": "1분기", "B2": 100, "A3": "2분기", "B3": 200}
SHEETD = {"id": "zolsh", "title": "개체 링크 시험 시트", "kind": "sheet", "slides": [], "sheets": [
    {"id": "t1", "name": "S1", "cells": {**T0, "A5": {"v": "S2로", "link": "#S2!B3"}}, "drawings": [
        {"type": "image", "id": "g1", "src": IMG, "at": "B6", "dx": 0, "dy": 0, "w": 120, "h": 70},
        {"type": "shape", "id": "d1", "shape": "rect", "at": "E6", "dx": 0, "dy": 0, "w": 100, "h": 50, "fill": "#88CCEE"},
        {"type": "shape", "id": "d2", "shape": "rect", "at": "H6", "dx": 0, "dy": 0, "w": 100, "h": 50, "fill": "#F59E0B"},
        {"type": "shape", "id": "d3", "shape": "rect", "at": "K6", "dx": 0, "dy": 0, "w": 100, "h": 50, "fill": "#22A06B"},
        {"type": "shape", "id": "lk", "shape": "rect", "at": "B14", "dx": 0, "dy": 0, "w": 100, "h": 50, "fill": "#CCCCCC", "locked": True},
        {"type": "shape", "id": "ln1", "shape": "line", "at": "E15", "dx": 0, "dy": 10, "w": 120, "h": 0, "line": {"c": "#333333", "w": 2}},
        {"type": "chart", "id": "c1", "chart": "column", "range": "A1:B3", "at": "H14", "dx": 0, "dy": 0, "w": 300, "h": 180}]},
    {"id": "t2", "name": "S2", "cells": {"B3": "링크 대상 칸"}, "drawings": [
        {"type": "shape", "id": "e1", "shape": "rect", "at": "E8", "dx": 0, "dy": 0, "w": 100, "h": 50, "fill": "#88CCEE", "link": "#S2!B3"},
        {"type": "shape", "id": "e2", "shape": "rect", "at": "H8", "dx": 0, "dy": 0, "w": 100, "h": 50, "fill": "#F59E0B", "link": "#S1!A1"}]}]}
SH_LINKS = {"d2": "https://ext.example.com", "d3": "#S2!B3", "lk": "https://locked.example.com"}

# ---------------------------------------------------------------- CDP 키(mk_lockunify.py 와 같은 꼴)
MODS = {"alt": 1, "ctrl": 2, "shift": 8}


def KEY(key, code, vk, mods=0, text=None, wait=120):
    p = {"key": key, "code": code, "windowsVirtualKeyCode": vk, "nativeVirtualKeyCode": vk, "modifiers": mods}
    return [{"method": "Input.dispatchKeyEvent", "params": {"type": "keyDown" if text else "rawKeyDown", **p, **({"text": text} if text else {})}, "wait": 20},
            {"method": "Input.dispatchKeyEvent", "params": {"type": "keyUp", **p}, "wait": wait}]


INS = lambda t, wait=500: [{"method": "Input.insertText", "params": {"text": t}, "wait": wait}]  # noqa: E731
ALT_Q = KEY("q", "KeyQ", 81, MODS["alt"], wait=500)
PAL_LINK = ALT_Q + INS("개체 링크")

# ---------------------------------------------------------------- 공용 도우미(모든 단계 앞)
H = r"""const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s); const qa=(s)=>[...document.querySelectorAll(s)]; const J=(o)=>JSON.stringify(o);
const KD=(key,o,t)=>{const ev=new KeyboardEvent('keydown',{key,bubbles:true,cancelable:true,composed:true,...(o||{})});(t||document.activeElement||document.body).dispatchEvent(ev);return ev;};
const MS=(type,x,y,btn,bs,cc,mods)=>({method:'Input.dispatchMouseEvent',params:{type,x,y,button:btn,buttons:bs,clickCount:cc||0,modifiers:mods||0},wait:type==='mouseReleased'?450:(type==='mousePressed'?60:35)});
const CLK=(el,right,mods)=>{ if(!el) return []; if(el.scrollIntoView) el.scrollIntoView({block:'nearest'}); const R=el.getBoundingClientRect(); if(!R.width||!R.height) return []; const x=Math.round(R.left+R.width/2), y=Math.round(R.top+R.height/2), b=right?'right':'left', bs=right?2:1; return [MS('mouseMoved',x,y,'none',0,0,mods||0),MS('mousePressed',x,y,b,bs,1,mods||0),MS('mouseReleased',x,y,b,0,1,mods||0)]; };
const pal=()=>q('#cmdpal'); const palLabs=()=>qa('#cmdpal .it').map(it=>((it.querySelector('.l')||{}).textContent||'').trim()+(it.classList.contains('dis')?'(dis)':''));
const closeAll=async()=>{ if(window.NexaCmd&&NexaCmd.isOpen()) NexaCmd.close(); if(window.NexaPrefs&&NexaPrefs.isOpen&&NexaPrefs.isOpen()) NexaPrefs.close(); if(window.NexaColor&&NexaColor.busy&&NexaColor.busy()) NexaColor.close();
  for(let i=0;i<3&&q('.menu');i++){ KD('Escape',{},document); await w(150); if(q('.menu')){ document.body.dispatchEvent(new MouseEvent('mousedown',{bubbles:true})); await w(120);} } await w(60); return !pal()&&!q('.menu'); };
const LSCLR=()=>{ const ks=Object.keys(localStorage).filter(k=>k.indexOf('nexa-sizelock:')===0||k.indexOf('nexa-alignTo:')===0||k.indexOf('nexa-guides')===0); for(const k of ks) localStorage.removeItem(k); return ks; };
const LSLEFT=()=>Object.keys(localStorage).filter(k=>k.indexOf('nexa-sizelock:')===0||k.indexOf('nexa-alignTo:')===0||k.indexOf('nexa-guides')===0);
const SRV=async(id)=>await (await fetch('/api/deck/'+id,{cache:'no-store'})).json();
const blur=()=>{ const a=document.activeElement; if(a&&a!==document.body&&a.blur) a.blur(); return document.activeElement===document.body; };
const WO=()=>{ if(!window.__wo0) window.__wo0=window.open; window.__wo=[]; window.open=function(){ window.__wo.push([...arguments].map(String)); return null; }; return true; };
const WOR=()=>{ if(window.__wo0) window.open=window.__wo0; return window.__wo||[]; };
const WOK=(L,u)=>L.length===1&&J(L[0])===J([u,'_blank','noopener']);
const LI=(host)=>host?host.querySelector('input[data-nx-link]'):null; const LB=(host)=>host?host.querySelector('button[data-nx-linkopen]'):null;
const LST=(host)=>{ const i=LI(host), b=LB(host); return {i:!!i, v:i?i.value:null, idis:i?i.disabled:null, b:!!b, bdis:b?b.disabled:null, row:!!(i&&i.closest('.nx-linkrow')), keep:!!(b&&b.matches('[data-nx-keep]'))}; };
const LKV=(o)=>o?(('link' in o)?o.link:'-'):null;
const CMDS=()=>(window.NexaCmd&&NexaCmd.list)?NexaCmd.list():[];
const CMDL=(id)=>{ const c=CMDS().find(x=>x.id===id); return c?(c.disabled?'off':'on'):'-'; };
const CMDLAB=()=>{ const c=CMDS().find(x=>x.id==='objLink'); return c?c.label:null; };
const CMDRUN=(id)=>{ const c=CMDS().find(x=>x.id===id); if(!c||c.disabled) return false; c.run(); return true; };
const BADS=['javascript:alert(1)','data:text/html,<b>x</b>','file:///C:/x.txt'];
const OKS=['https://a.b','http://a.b','mailto:a@b.c','#x','www.a.b']; const OKW=['https://a.b','http://a.b','mailto:a@b.c','#x','https://www.a.b'];
const INV=(el)=>{ if(!el) return null; const R=el.getBoundingClientRect(); return R.bottom>0&&R.top<innerHeight; };
const FOC=(sel)=>{ const a=document.activeElement; return !!a&&!!a.matches&&a.matches(sel); };
"""

# ---------------------------------------------------------------- 편집기별 도우미
SL = r"""await until(()=>window.NexaStudioLink&&NexaStudioLink.S&&NexaStudioLink.S.id==='zol'&&NexaStudioLink.S.deck&&document.body.dataset.ready==='1'&&window.NexaCmd&&NexaCmd.ready(),15000);
const S=window.NexaStudioLink.S; const ID='zol';
const goS=async(n)=>{ if(S.cur!==n-1){ location.hash='#zol/'+n; await until(()=>S.cur===n-1,6000); await w(500);} return S.cur===n-1; };
const E=(id)=>(S.deck.slides[S.cur].elements||[]).find(e=>e.id===id); const D=(id)=>q('#host .rs-el[data-id="'+id+'"]');
const esc=async()=>{ if(document.activeElement&&/^(INPUT|TEXTAREA|SELECT)$/.test(document.activeElement.tagName)) document.activeElement.blur(); if(S.mode!=='edit'){ KD('e',{},document); await w(150);} KD('Escape',{},document); await w(120); KD('Escape',{},document); await w(120); };
const base=async(n)=>{ await closeAll(); await goS(n); await esc(); blur(); await w(80); };
const saved=async()=>{ await until(()=>!S.dirty,10000); await w(300); return !S.dirty; };
const undo=async()=>{ q('#undoBtn').click(); await w(450); };
const pickEls=async(ids)=>{ const c=(id,ctrl)=>{ const d=q('#tab-props .ellist [data-sel="'+id+'"]'); if(d) d.dispatchEvent(new MouseEvent('click',{bubbles:true,cancelable:true,ctrlKey:!!ctrl})); return !!d; }; let ok=c(ids[0]); await w(250); for(const id of ids.slice(1)){ ok=c(id,true)&&ok; await w(250);} await w(250); return ok; };
const pick1=async(id)=>{ await base(1); const ok=await pickEls([id]); blur(); return ok&&S.sel===id; };
const P=()=>q('#tab-props'); const fb=(f)=>q('#ftb [data-f="'+f+'"]'); const DL=(id)=>D(id)?(D(id).dataset.link||'-'):null;
const SETL=async(v)=>{ const i=LI(P()); if(!i) return false; i.value=v; i.dispatchEvent(new Event('change',{bubbles:true})); await w(450); blur(); return true; };
const OPENB=async()=>{ const b=LB(P()); if(!b||b.disabled) return false; b.click(); await w(450); return true; };
"""
PG = r"""await until(()=>window.NexaPageEditor&&document.body.dataset.ready==='1'&&q('.pg-obj[data-id="P1"]')&&q('.pg-obj[data-id="Q2"]'),20000); await w(600);
const PE=window.NexaPageEditor, S=PE.S, ID='zolpg';
const OB=(id)=>(S.deck.objects||[]).find(o=>o.id===id); const OE=(id)=>q('.pg-obj[data-id="'+id+'"]'); const DL=(id)=>OE(id)?(OE(id).dataset.link||'-'):null;
const saved=async()=>{ await until(()=>!S.dirty,10000); await w(300); return !S.dirty; };
const undo=async()=>{ PE.undo(); await w(500); };
const sideProps=async()=>{ const SD=PE.side(); if(SD&&SD.tab()!=='props'){ SD.showTab('props'); await w(300);} return !!q('#sp-props'); };
const ctxO=async(id)=>{ await closeAll(); const el=OE(id); el.scrollIntoView({block:'center'}); await w(250); const r=el.getBoundingClientRect(); el.dispatchEvent(new MouseEvent('contextmenu',{bubbles:true,cancelable:true,button:2,clientX:r.left+2,clientY:r.top+2})); await until(()=>q('.menu'),2000); return !!q('.menu'); };
const pickO=async(id)=>{ await ctxO(id); await closeAll(); await sideProps(); await w(300); blur(); return S.obj===id; };
const SP=()=>q('#sp-props'); const PBM=()=>q('#ed > [data-id="pbm"]');
const SELB=()=>{ const s=getSelection(), n=s&&s.anchorNode, e=n?(n.nodeType===1?n:n.parentElement):null, b=e&&e.closest?e.closest('#ed > [data-id]'):null; return b?b.dataset.id:null; };
const SETL=async(v)=>{ const i=LI(SP()); if(!i) return false; i.value=v; i.dispatchEvent(new Event('change',{bubbles:true})); await w(500); blur(); await sideProps(); return true; };
const OPENB=async()=>{ const b=LB(SP()); if(!b||b.disabled) return false; b.click(); await w(600); return true; };
"""
SH = r"""await until(()=>window.NexaSheet&&NexaSheet.S&&NexaSheet.S.deck&&document.body.dataset.ready==='1'&&window.NexaSheetSide&&q('#draws .drw[data-did="d1"]')&&q('#draws .drw[data-did="d3"]'),15000); await w(400);
const N=NexaSheet, X=N.x, S=N.S, ID='zolsh';
const dr=(id)=>q('#draws .drw[data-did="'+id+'"]'); const DL=(id)=>dr(id)?(dr(id).dataset.link||'-'):null;
const DW=(id)=>(X.sheet().drawings||[]).find(d=>d.id===id);
const side=async()=>{ document.body.classList.remove('noside'); NexaSheetSide.showTab('props'); await w(250); NexaSheetSide.renderProps(true); await w(250); return !!q('#sp-props'); };
const tab0=async()=>{ if(S.ti!==0){ X.switchTab(0); await w(600);} return S.ti===0; };
const pickD=async(ids)=>{ await closeAll(); await tab0(); X.drawPick(ids[0]); for(const id of ids.slice(1)) X.drawPick(id,true); await w(200); await side(); blur(); return J([...(S.drawSel||[])].sort())===J(ids.slice().sort()); };
const unsel=async()=>{ S.drawSel=null; X.markDrawings(); await w(200); };
const saved=async()=>{ await until(()=>!S.dirty,10000); await w(300); return !S.dirty; };
const undo=async()=>{ blur(); document.dispatchEvent(new KeyboardEvent('keydown',{key:'z',code:'KeyZ',ctrlKey:true,bubbles:true,cancelable:true})); await w(500); };
const SP=()=>q('#sp-props'); const SELR=()=>S.sel?[S.sel.r1,S.sel.c1]:null; const DSEL=()=>[...(S.drawSel||[])].sort();
const SETL=async(v)=>{ const i=LI(SP()); if(!i) return false; i.value=v; i.dispatchEvent(new Event('change',{bubbles:true})); await w(500); blur(); await side(); return true; };
const OPENB=async()=>{ const b=LB(SP()); if(!b||b.disabled) return false; b.click(); await w(600); return true; };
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


# ---------------------------------------------------------------- 세 편집기 같은 판정 조각(편집기별 X_ · XL_ · XD_ 로 바꿔 쓴다)
#   X_ = 개체 상태 읽기(E · OB · DW) · XD_ = 화면 data-link(DL) · XH_ = 패널(P() · SP())
ENTRY = r"""const r={st0:LST(XH_), lk0:LKV(X_('XI_'))}; r.a=await SETL('https://example.com/a'); r.l1=LKV(X_('XI_')); r.d1=DL('XI_'); r.st1=LST(XH_);
r.b=await SETL('www.x.com'); r.l2=LKV(X_('XI_')); r.d2=DL('XI_'); r.v2=LST(XH_).v; r.c=await SETL(''); r.l3=LKV(X_('XI_')); r.d3=DL('XI_');
const ok1=r.st0.i&&r.st0.row&&r.st0.b&&r.st0.bdis===true&&r.st0.keep&&r.lk0==='-'&&r.a&&r.l1==='https://example.com/a'&&r.d1==='https://example.com/a'&&r.st1.bdis===false
  &&r.b&&r.l2==='https://www.x.com'&&r.d2==='https://www.x.com'&&r.v2==='https://www.x.com'&&r.c&&r.l3==='-'&&r.d3==='-';
"""
REJECT = r"""const r={u:BADS.map(v=>NexaShape.linkSafe(v)), ok:OKS.map(v=>NexaShape.linkSafe(v)), e:[]};
for(const v of BADS){ const a=await SETL(v); r.e.push([a, LKV(X_('XI_')), LST(XH_).v, DL('XI_')]); }
return (r.u.every(x=>x==='')&&J(r.ok)===J(OKW)&&r.e.every(x=>x[0]&&x[1]==='-'&&x[2]===''&&x[3]==='-'))||J(r);"""
UNDO = r"""const r={l0:LKV(X_('XI_'))}; await SETL('https://a.example.com'); r.l1=LKV(X_('XI_')); await SETL('https://b.example.com'); r.l2=LKV(X_('XI_'));
await undo(); r.u1=LKV(X_('XI_')); r.d1=DL('XI_'); await undo(); r.u2=LKV(X_('XI_'));
return (r.l1==='https://a.example.com'&&r.l2==='https://b.example.com'&&r.u1==='https://a.example.com'&&r.d1==='https://a.example.com'&&r.u2===r.l0)||J(r);"""
LOCKED = r"""const r={st:LST(XH_), lk:X_('XI_').locked, cmd:CMDL('objLink')}; WO(); r.o=await OPENB(); r.wo=WOR();
const ok1=r.lk===true&&r.st.i&&r.st.idis===true&&r.st.b&&r.st.bdis===false&&r.st.v==='https://locked.example.com'&&r.o&&WOK(r.wo,'https://locked.example.com')&&r.cmd==='off';
"""


def sub(js, x, xi, xh):
    return js.replace("XH_", xh).replace("XI_", xi).replace("X_", x)


# ---------------------------------------------------------------- 슬라이드
def slide_steps():
    a = "slide"
    E, H_ = "E", "P()"
    return [
        step(a, "① R1 고름 → 동작 칸에 링크 칸(input[data-nx-link][data-k=link] · .nx-linkrow · [열기] button[data-nx-linkopen][data-nx-keep] 꺼짐) → 'https://example.com/a' → link · .rs-el data-link · [열기] 켜짐 → 'www.x.com' → https://www.x.com → 빈 값 → link 키 없음 · data-link 없음",
             sub(ENTRY, E, "R1", H_) + r"""r.dk=!!q('#tab-props input[data-nx-link][data-k="link"]'); return (ok1&&r.dk)||J(r);""",
             pre=r"""return (await pick1('R1'))||J({sel:S.sel});"""),
        step(a, "② R1 칸에 javascript:alert(1) · data:text/html · file:/// → 저장하지 않음(link 없음 · 칸 빈 값으로 되돌림 · data-link 없음) · NexaShape.linkSafe 거르기(http(s) · mailto · #x 통과 · www. → https://)",
             sub(REJECT, E, "R1", H_), pre=r"""return (await pick1('R1'))||J({sel:S.sel});"""),
        step(a, "③ 문서 안 대상 - #99(없는 슬라이드) 거절(3931576 · '그런 슬라이드가 없습니다' · link 없음 · [열기] 꺼짐 · S.cur 0) / #s2(슬라이드 id) → [열기] → 2장 · 빈 값으로 지움",
             r"""const r={}; r.a=await SETL('#99'); r.l1=LKV(E('R1')); r.o1=await OPENB(); await w(300); r.cur1=S.cur;
r.b=await SETL('#s2'); r.l2=LKV(E('R1')); r.o2=await OPENB(); await w(600); r.cur2=S.cur;
await base(1); await pickEls(['R1']); blur(); r.c=await SETL(''); r.l3=LKV(E('R1'));
return (r.a&&r.l1==='-'&&!r.o1&&r.cur1===0&&r.b&&r.l2==='#s2'&&r.o2&&r.cur2===1&&r.c&&r.l3==='-')||J(r);""",
             pre=r"""return (await pick1('R1'))||J({sel:S.sel});"""),
        step(a, "④-1 [열기] - 링크 없는 R1 = 꺼짐 · R2(https://ext.example.com) = 켜짐 → 누름 → window.open(주소, '_blank', 'noopener') 한 번",
             r"""const r={d0:LST(P()).bdis}; await pickEls(['R2']); blur(); r.st=LST(P()); WO(); r.o=await OPENB(); r.wo=WOR();
return (r.d0===true&&r.st.v==='https://ext.example.com'&&r.st.bdis===false&&r.o&&WOK(r.wo,'https://ext.example.com'))||J(r);""",
             pre=r"""return (await pick1('R1'))||J({sel:S.sel});"""),
        step(a, "④-2 R2 실제 Ctrl+누르기(CDP) → window.open('https://ext.example.com', '_blank', 'noopener') 한 번 · 장 그대로",
             r"""await w(300); const r={wo:WOR(), sel:S.sel, cur:S.cur}; return (WOK(r.wo,'https://ext.example.com')&&r.cur===0)||J(r);""",
             pre=r"""const ok=await pick1('R1'); WO(); return (ok&&!!D('R2'))||J({sel:S.sel});""", cdpjs=r"""return J(CLK(D('R2'),false,2));"""),
        step(a, "④-3 R3(#2) 실제 Ctrl+누르기 → 2장으로 이동(S.cur 1) · window.open 없음",
             r"""await w(500); const r={wo:WOR(), cur:S.cur}; return (r.wo.length===0&&r.cur===1)||J(r);""",
             pre=r"""const ok=await pick1('R1'); WO(); return (ok&&!!D('R3'))||J({sel:S.sel});""", cdpjs=r"""return J(CLK(D('R3'),false,2));"""),
        step(a, "④-4 R2 그냥 누르기 → 고르기만(S.sel R2) · window.open 없음 · 장 그대로",
             r"""await w(300); const r={wo:WOR(), sel:S.sel, cur:S.cur}; return (r.wo.length===0&&r.sel==='R2'&&r.cur===0)||J(r);""",
             pre=r"""const ok=await pick1('R1'); WO(); return ok||J({sel:S.sel});""", cdpjs=r"""return J(CLK(D('R2')));"""),
        step(a, "⑤ 잠긴 LK(링크 있음) 고름 → 링크 칸 disabled · [열기] 켜짐 → 누름 → window.open(잠긴 개체 주소) · 기능 찾기 objLink 꺼짐",
             sub(LOCKED, E, "LK", H_) + r"""return ok1||J(r);""",
             pre=r"""const ok=await pick1('LK'); return (ok&&E('LK').locked===true)||J({sel:S.sel});"""),
        step(a, "⑥ R1 고른 채 실제 Alt+Q '개체 링크' → '개체 링크…' 보임 → Esc · 다른 탭으로 옮긴 뒤 NexaCmd objLink 실행 → 속성 탭 링크 칸(#tab-props input[data-nx-link])에 초점 · 잠긴 LK · 선 LN 고르면 objLink 꺼짐",
             r"""await until(()=>pal(),2000); await w(300); const L=palLabs(); const r={L:L.slice(0,8), lab:CMDLAB(), on:CMDL('objLink')}; await closeAll(); await pickEls(['R1']); blur();
const t=qa('.tabs .chip').find(b=>b.dataset.tab&&b.dataset.tab!=='props'); r.tab=t?t.dataset.tab:null; if(t){ t.click(); await w(300);}
r.run=CMDRUN('objLink'); await w(500); r.foc=FOC('#tab-props input[data-nx-link]'); blur();
await pickEls(['LK']); r.lk=CMDL('objLink'); await pickEls(['LN']); r.ln=CMDL('objLink');
return (L.includes('개체 링크…')&&r.lab==='개체 링크…'&&r.on==='on'&&r.run&&r.foc&&r.lk==='off'&&r.ln==='off')||J(r);""",
             pre=r"""return (await pick1('R1'))||J({sel:S.sel});""", cdp=PAL_LINK),
        step(a, "⑦ 선 LN → 링크 칸 없음 · objLink 꺼짐 / 차트 CH → 링크 칸 있음 · objLink 켜짐(코드: 슬라이드는 기존대로 선만 뺀다 - 페이지 · 시트 차트와 다름)",
             r"""await pickEls(['LN']); const r={ln:LST(P()).i, lnc:CMDL('objLink')}; await pickEls(['CH']); r.ch=LST(P()).i; r.chc=CMDL('objLink');
return (r.ln===false&&r.lnc==='off'&&r.ch===true&&r.chc==='on')||J(r);""",
             pre=r"""await base(1); return true;"""),
        step(a, "⑧ 기존 링크 회귀 - data-k=link 칸에 '#2' → link '#2' · .rs-el data-link '#2' / 서식 줄 🔗(#ftb [data-f=link]) 메뉴 '적용' - javascript:alert(1) 은 그대로 '#2' · 'https://menu.example.com' 은 바뀜 · 저장 JSON 1장 R1.link",
             r"""const r={a:await SETL('#2')}; r.l1=LKV(E('R1')); r.d1=DL('R1'); r.dk=(q('#tab-props input[data-k="link"]')||{}).value; const f0=fb('link'); r.fb=!!f0;
if(f0){ r.fon=f0.classList.contains('on'); f0.click(); await until(()=>q('.menu [data-lk]'),2000); const i=q('.menu [data-lk]'); r.mi=!!i;
  if(i){ i.value='javascript:alert(1)'; q('.menu [data-lapply]').click(); await w(450); r.m1=LKV(E('R1')); r.mopen=!!q('.menu [data-lk]'); await closeAll();
    fb('link').click(); await until(()=>q('.menu [data-lk]'),2000); const i2=q('.menu [data-lk]'); if(i2){ i2.value='https://menu.example.com'; q('.menu [data-lapply]').click(); await w(450);} r.m2=LKV(E('R1')); r.d2=DL('R1'); await closeAll(); } }
await saved(); const d=await SRV(ID); r.srv=LKV((d.slides[0].elements||[]).find(e=>e.id==='R1')); const want=r.fb?'https://menu.example.com':'#2';
return (r.a&&r.l1==='#2'&&r.d1==='#2'&&r.dk==='#2'&&(!r.fb||(r.mi&&r.m1==='#2'&&r.m2===want&&r.d2===want))&&r.srv===want)||J(r);""",
             pre=r"""return (await pick1('R1'))||J({sel:S.sel});"""),
        step(a, "⑨ R1 링크 a → b → 실행 취소 한 번 → a(data-link 도) · 한 번 더 → 처음 값",
             sub(UNDO, E, "R1", H_), pre=r"""return (await pick1('R1'))||J({sel:S.sel});"""),
        step(a, "⑩-1 R1 'https://keep.example.com' → 저장 → /api/deck/zol 1장 R1.link 같음",
             r"""const r={a:await SETL('https://keep.example.com')}; await saved(); const d=await SRV(ID); r.srv=LKV((d.slides[0].elements||[]).find(e=>e.id==='R1')); r.dirty=S.dirty;
return (r.a&&r.srv==='https://keep.example.com'&&!r.dirty)||J(r);""",
             pre=r"""return (await pick1('R1'))||J({sel:S.sel});"""),
    ]


def slide_reload_steps():
    a = "slide"
    return [
        step(a, "⑩-2 다시 열기 → R1.link 'https://keep.example.com' · .rs-el data-link 같음 · 링크 칸 값 같음 · [열기] 켜짐 · R2 · R3 · LK 링크 그대로",
             r"""const st=LST(P()); const r={l:LKV(E('R1')), d:DL('R1'), v:st.v, bdis:st.bdis, others:['R2','R3','LK'].map(id=>LKV(E(id)))};
return (r.l==='https://keep.example.com'&&r.d==='https://keep.example.com'&&r.v==='https://keep.example.com'&&r.bdis===false&&J(r.others)===J(['https://ext.example.com','#2','https://locked.example.com']))||J(r);""",
             pre=r"""return (await pick1('R1'))||J({sel:S.sel});"""),
    ]


# ---------------------------------------------------------------- 페이지
def page_steps():
    a = "page"
    O, H_ = "OB", "SP()"
    return [
        step(a, "① P1 고름 → 링크 칸(.nx-linkrow · [열기] 꺼짐 · data-nx-keep) → 'https://example.com/a' → link · .pg-obj data-link · 풍선말 'Ctrl+클릭 = … 열기' → www.x.com → https:// · 빈 값 → 없음 / 그림 G1 도 링크 칸 → 저장 · data-link → 지움",
             sub(ENTRY, O, "P1", H_) + r"""r.t1=null; await SETL('https://example.com/a'); r.t1=OE('P1').title; await SETL('');
await pickO('G1'); r.gi=LST(SP()); r.g=await SETL('https://img.example.com'); r.gl=LKV(OB('G1')); r.gd=DL('G1'); await SETL(''); r.gl2=LKV(OB('G1'));
return (ok1&&r.t1==='Ctrl+클릭 = https://example.com/a 열기'&&r.gi.i&&r.gi.bdis===true&&r.g&&r.gl==='https://img.example.com'&&r.gd==='https://img.example.com'&&r.gl2==='-')||J(r);""",
             pre=r"""const ok=await pickO('P1'); return (ok&&!OB('P1').link)||J({obj:S.obj});"""),
        step(a, "② P1 칸에 javascript: · data: · file: → 저장하지 않음 · 칸 되돌림 · linkSafe 거르기",
             sub(REJECT, O, "P1", H_), pre=r"""const ok=await pickO('P1'); return ok||J({obj:S.obj});"""),
        step(a, "③ 문서 안 대상 - #nobm(없음) 거절 · #bm1(책갈피) · #hd1(제목 문단 id) 통과 · #p01(제목 아닌 문단 id)도 통과(코드: P.refTarget 은 블록 id 를 다 받는다) · 빈 값으로 지움",
             r"""const r={}; r.a=await SETL('#nobm'); r.l1=LKV(OB('P1')); r.v1=LST(SP()).v; r.b=await SETL('#bm1'); r.l2=LKV(OB('P1')); r.c=await SETL('#hd1'); r.l3=LKV(OB('P1'));
r.d=await SETL('#p01'); r.l4=LKV(OB('P1')); r.e=await SETL(''); r.l5=LKV(OB('P1'));
return (r.a&&r.l1==='-'&&r.v1===''&&r.l2==='#bm1'&&r.l3==='#hd1'&&r.l4==='#p01'&&r.l5==='-')||J(r);""",
             pre=r"""const ok=await pickO('P1'); return ok||J({obj:S.obj});"""),
        step(a, "④-1 [열기] - 링크 없는 P1 = 꺼짐 · Q1(바깥 주소) → window.open(주소, '_blank', 'noopener') · Q2(#bm1) → 책갈피 문단(pbm)이 화면에 들어옴(또는 커서가 그 문단)",
             r"""const r={d0:LST(SP()).bdis}; await pickO('Q1'); r.st=LST(SP()); WO(); r.o=await OPENB(); r.wo=WOR();
await pickO('Q2'); OE('Q2').scrollIntoView({block:'center'}); await w(300); r.in0=INV(PBM()); r.o2=await OPENB(); await w(400); r.in1=INV(PBM()); r.sel=SELB();
return (r.d0===true&&r.st.bdis===false&&r.o&&WOK(r.wo,'https://ext.example.com')&&r.in0===false&&r.o2&&(r.in1===true||r.sel==='pbm'))||J(r);""",
             pre=r"""const ok=await pickO('P1'); return ok||J({obj:S.obj});"""),
        step(a, "④-2 Q1 실제 Ctrl+누르기 → window.open('https://ext.example.com', '_blank', 'noopener') 한 번",
             r"""await w(300); const r={wo:WOR(), obj:S.obj}; return WOK(r.wo,'https://ext.example.com')||J(r);""",
             pre=r"""const ok=await pickO('P1'); OE('Q1').scrollIntoView({block:'center'}); await w(300); WO(); return ok||J({obj:S.obj});""",
             cdpjs=r"""return J(CLK(OE('Q1'),false,2));"""),
        step(a, "④-3 Q2(#bm1) 실제 Ctrl+누르기 → 책갈피 문단으로 이동(화면에 들어옴 또는 커서) · window.open 없음",
             r"""await w(600); const r={wo:WOR(), in0:window.__in0, in1:INV(PBM()), sel:SELB()}; return (r.wo.length===0&&r.in0===false&&(r.in1===true||r.sel==='pbm'))||J(r);""",
             pre=r"""const ok=await pickO('P1'); OE('Q2').scrollIntoView({block:'center'}); await w(300); window.__in0=INV(PBM()); WO(); return ok||J({obj:S.obj});""",
             cdpjs=r"""return J(CLK(OE('Q2'),false,2));"""),
        step(a, "④-4 Q1 그냥 누르기 → 고르기만(S.obj Q1) · window.open 없음",
             r"""await w(300); const r={wo:WOR(), obj:S.obj}; return (r.wo.length===0&&r.obj==='Q1')||J(r);""",
             pre=r"""const ok=await pickO('P1'); OE('Q1').scrollIntoView({block:'center'}); await w(300); WO(); return ok||J({obj:S.obj});""",
             cdpjs=r"""return J(CLK(OE('Q1')));"""),
        step(a, "⑤ 잠긴 LK(링크 있음) → 칸 disabled · [열기] 켜짐 → window.open · 꺼진 칸에 change 를 직접 보내도 link 그대로 · objLink 꺼짐",
             sub(LOCKED, O, "LK", H_) + r"""const i=LI(SP()); if(i){ i.value='https://evil.example.com'; i.dispatchEvent(new Event('change',{bubbles:true})); await w(500);} r.after=LKV(OB('LK'));
return (ok1&&r.after==='https://locked.example.com')||J(r);""",
             pre=r"""const ok=await pickO('LK'); return (ok&&OB('LK').locked===true)||J({obj:S.obj});"""),
        step(a, "⑥ P1 고른 채 실제 Alt+Q '개체 링크' → '개체 링크…' → Esc · objLink 실행 → #sp-props 링크 칸에 초점 · 잠긴 LK · 선 LN 은 꺼짐",
             r"""await until(()=>pal(),2000); await w(300); const L=palLabs(); const r={L:L.slice(0,8), lab:CMDLAB(), on:CMDL('objLink')}; await closeAll(); await pickO('P1');
r.run=CMDRUN('objLink'); await w(600); r.foc=FOC('#sp-props input[data-nx-link]'); blur();
await pickO('LK'); r.lk=CMDL('objLink'); await pickO('LN'); r.ln=CMDL('objLink');
return (L.includes('개체 링크…')&&r.lab==='개체 링크…'&&r.on==='on'&&r.run&&r.foc&&r.lk==='off'&&r.ln==='off')||J(r);""",
             pre=r"""const ok=await pickO('P1'); return ok||J({obj:S.obj});""", cdp=PAL_LINK),
        step(a, "⑦ 선 LN 고름 → 링크 칸 없음 · objLink 꺼짐(페이지 개체에는 차트가 없다)",
             r"""const r={i:LST(SP()).i, sec:!!q('#sp-props [data-po-sec]'), c:CMDL('objLink')}; return (r.sec&&r.i===false&&r.c==='off')||J(r);""",
             pre=r"""const ok=await pickO('LN'); return ok||J({obj:S.obj});"""),
        step(a, "⑨ P1 링크 a → b → 실행 취소 한 번 → a(data-link 도) · 한 번 더 → 없음",
             sub(UNDO, O, "P1", H_), pre=r"""const ok=await pickO('P1'); return ok||J({obj:S.obj});"""),
        step(a, "⑩-1 P1 'https://keep.example.com' → 저장 → /api/deck/zolpg P1.link 같음",
             r"""const r={a:await SETL('https://keep.example.com')}; await saved(); const d=await SRV(ID); r.srv=LKV((d.objects||[]).find(o=>o.id==='P1')); r.dirty=S.dirty;
return (r.a&&r.srv==='https://keep.example.com'&&!r.dirty)||J(r);""",
             pre=r"""const ok=await pickO('P1'); return ok||J({obj:S.obj});"""),
    ]


def page_reload_steps():
    a = "page"
    return [
        step(a, "⑩-2 다시 열기 → P1.link 같음 · .pg-obj data-link · 칸 값 · [열기] 켜짐 · Q1 · Q2 · LK 링크 그대로",
             r"""const st=LST(SP()); const r={l:LKV(OB('P1')), d:DL('P1'), v:st.v, bdis:st.bdis, others:['Q1','Q2','LK'].map(id=>LKV(OB(id)))};
return (r.l==='https://keep.example.com'&&r.d==='https://keep.example.com'&&r.v==='https://keep.example.com'&&r.bdis===false&&J(r.others)===J(['https://ext.example.com','#bm1','https://locked.example.com']))||J(r);""",
             pre=r"""const ok=await pickO('P1'); return ok||J({obj:S.obj});"""),
    ]


# ---------------------------------------------------------------- 시트
# ⑨-2 탭 이름 바꾸기 - 화면 길 = #tabs [data-ti] 두 번 누르기(dblclick → renameTab) → 탭 자리에 뜬 input 에 새 이름 → Enter(fin(true) → mutate 한 단계)
RENAME = r"""const RN=async(i,v)=>{ const b=q('#tabs [data-ti="'+i+'"]'); if(!b) return 'notab'; b.dispatchEvent(new MouseEvent('dblclick',{bubbles:true,cancelable:true,detail:2})); await w(250); const inp=q('#tabs input'); if(!inp) return 'noinput';
  inp.value=v; inp.dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',code:'Enter',bubbles:true,cancelable:true})); await w(600); return !q('#tabs input'); };
const T=(i,id)=>(S.deck.sheets[i].drawings||[]).find(x=>x.id===id);
const SN=()=>({n:S.deck.sheets[1].name, tab:((q('#tabs [data-ti="1"]')||{}).textContent||'').trim(), d1:LKV(T(0,'d1')), d3:LKV(T(0,'d3')), e1:LKV(T(1,'e1')), e2:LKV(T(1,'e2')), d2:LKV(T(0,'d2')), a5:(S.deck.sheets[0].cells.A5||{}).link, dd1:DL('d1'), dd3:DL('d3')});
const WANT=(n,u)=>({n, tab:n, d1:u, d3:u, e1:u, e2:'#S1!A1', d2:'https://ext.example.com', a5:u, dd1:u, dd3:u});
const U0='#S2!B3', U1='#S2새!B3', U2="#'자료 2'!B3";
const r={a:await SETL(U0)}; await unsel(); r.s0=SN();
r.rn1=await RN(1,'S2새'); r.s1=SN(); await undo(); r.u1=SN();
r.rn2=await RN(1,'자료 2'); r.s2=SN(); await undo(); r.u2=SN();
await undo(); r.d1z=LKV(T(0,'d1')); r.fin=SN().n; r.ti=S.ti;
const ok=r.a&&J(r.s0)===J(WANT('S2',U0))&&r.rn1===true&&J(r.s1)===J(WANT('S2새',U1))&&J(r.u1)===J(WANT('S2',U0))
  &&r.rn2===true&&J(r.s2)===J(WANT('자료 2',U2))&&J(r.u2)===J(WANT('S2',U0))&&r.d1z==='-'&&r.fin==='S2'&&r.ti===0;
return ok||J(r);"""


def sheet_steps():
    a = "sheet"
    O, H_ = "DW", "SP()"
    return [
        step(a, "① 도형 d1 고름 → 링크 칸(.nx-linkrow · [열기] 꺼짐) → 'https://example.com/a' → link · #draws .drw data-link → www.x.com → https:// · 빈 값 → 없음 / 그림 g1 도 링크 칸 → 저장 · data-link → 지움",
             sub(ENTRY, O, "d1", H_) + r"""await pickD(['g1']); r.gi=LST(SP()); r.g=await SETL('https://img.example.com'); r.gl=LKV(DW('g1')); r.gd=DL('g1'); await SETL(''); r.gl2=LKV(DW('g1')); await unsel();
return (ok1&&r.gi.i&&r.gi.bdis===true&&r.g&&r.gl==='https://img.example.com'&&r.gd==='https://img.example.com'&&r.gl2==='-')||J(r);""",
             pre=r"""const ok=await pickD(['d1']); return (ok&&!DW('d1').link)||J({sel:DSEL()});"""),
        step(a, "② d1 칸에 javascript: · data: · file: → 저장하지 않음 · 칸 되돌림 · linkSafe 거르기",
             sub(REJECT, O, "d1", H_), pre=r"""const ok=await pickD(['d1']); return ok||J({sel:DSEL()});"""),
        step(a, "③ 문서 안 칸 - #S2!B3 · #A1 저장 · #없는탭!A1 거절(3931576 · '그런 탭 · 칸이 없습니다' · link 는 #A1 그대로) · [열기] → #A1 = 탭 그대로 · window.open 없음 · 빈 값으로 지움",
             r"""const r={}; r.a=await SETL('#S2!B3'); r.l1=LKV(DW('d1')); r.b=await SETL('#A1'); r.l2=LKV(DW('d1')); r.c=await SETL('#없는탭!A1'); r.l3=LKV(DW('d1'));
WO(); r.o=await OPENB(); r.wo=WOR(); r.ti=S.ti; await tab0(); await pickD(['d1']); r.e=await SETL(''); r.l4=LKV(DW('d1')); await unsel();
return (r.a&&r.l1==='#S2!B3'&&r.b&&r.l2==='#A1'&&r.c&&r.l3==='#A1'&&r.o&&r.wo.length===0&&r.ti===0&&r.e&&r.l4==='-')||J(r);""",
             pre=r"""const ok=await pickD(['d1']); return ok||J({sel:DSEL()});"""),
        step(a, "④-1 [열기] - 링크 없는 d1 = 꺼짐 · d2(바깥 주소) → window.open(주소, '_blank', 'noopener') · d3(#S2!B3) → 탭 S2(S.ti 1) · 칸 B3(r 2 · c 1)",
             r"""const r={d0:LST(SP()).bdis}; await pickD(['d2']); r.st=LST(SP()); WO(); r.o=await OPENB(); r.wo=WOR();
await pickD(['d3']); r.o2=await OPENB(); await w(300); r.ti=S.ti; r.sel=SELR(); await tab0(); await unsel();
return (r.d0===true&&r.st.bdis===false&&r.o&&WOK(r.wo,'https://ext.example.com')&&r.o2&&r.ti===1&&J(r.sel)===J([2,1]))||J(r);""",
             pre=r"""const ok=await pickD(['d1']); return ok||J({sel:DSEL()});"""),
        step(a, "④-2 d2 실제 Ctrl+누르기 → window.open('https://ext.example.com', '_blank', 'noopener') 한 번",
             r"""await w(300); const r={wo:WOR(), sel:DSEL()}; await unsel(); return WOK(r.wo,'https://ext.example.com')||J(r);""",
             pre=r"""const ok=await pickD(['d1']); dr('d2').scrollIntoView({block:'center',inline:'center'}); await w(300); WO(); return ok||J({sel:DSEL()});""",
             cdpjs=r"""return J(CLK(dr('d2'),false,2));"""),
        step(a, "④-3 d3(#S2!B3) 실제 Ctrl+누르기 → 탭 S2 · 칸 B3 · window.open 없음",
             r"""await w(600); const r={wo:WOR(), ti:S.ti, sel:SELR()}; await tab0(); return (r.wo.length===0&&r.ti===1&&J(r.sel)===J([2,1]))||J(r);""",
             pre=r"""const ok=await pickD(['d1']); dr('d3').scrollIntoView({block:'center',inline:'center'}); await w(300); WO(); return ok||J({sel:DSEL()});""",
             cdpjs=r"""return J(CLK(dr('d3'),false,2));"""),
        step(a, "④-4 d2 그냥 누르기 → 고르기만(drawSel [d2]) · window.open 없음 · 탭 그대로",
             r"""await w(300); const r={wo:WOR(), sel:DSEL(), ti:S.ti}; await unsel(); return (r.wo.length===0&&J(r.sel)===J(['d2'])&&r.ti===0)||J(r);""",
             pre=r"""const ok=await pickD(['d1']); dr('d2').scrollIntoView({block:'center',inline:'center'}); await w(300); WO(); return ok||J({sel:DSEL()});""",
             cdpjs=r"""return J(CLK(dr('d2')));"""),
        step(a, "⑤ 잠긴 lk(링크 있음) → 칸 disabled · [열기] 켜짐 → window.open · 꺼진 칸에 change 를 직접 보내도 link 그대로 · objLink 꺼짐",
             sub(LOCKED, O, "lk", H_) + r"""const i=LI(SP()); if(i){ i.value='https://evil.example.com'; i.dispatchEvent(new Event('change',{bubbles:true})); await w(500);} r.after=LKV(DW('lk')); await unsel();
return (ok1&&r.after==='https://locked.example.com')||J(r);""",
             pre=r"""const ok=await pickD(['lk']); return (ok&&DW('lk').locked===true)||J({sel:DSEL()});"""),
        step(a, "⑥ d1 고른 채 실제 Alt+Q '개체 링크' → '개체 링크…' → Esc · objLink 실행 → #sp-props 링크 칸에 초점 · 잠긴 lk · 여럿(d1 + d2)은 꺼짐",
             r"""await until(()=>pal(),2000); await w(300); const L=palLabs(); const r={L:L.slice(0,8), lab:CMDLAB(), on:CMDL('objLink')}; await closeAll(); await pickD(['d1']);
r.run=CMDRUN('objLink'); await w(600); r.foc=FOC('#sp-props input[data-nx-link]'); blur();
await pickD(['lk']); r.lk=CMDL('objLink'); await pickD(['d1','d2']); r.two=CMDL('objLink'); r.twoI=LST(SP()).i; await unsel();
return (L.includes('개체 링크…')&&r.lab==='개체 링크…'&&r.on==='on'&&r.run&&r.foc&&r.lk==='off'&&r.two==='off')||J(r);""",
             pre=r"""const ok=await pickD(['d1']); return ok||J({sel:DSEL()});""", cdp=PAL_LINK),
        step(a, "⑦ 선 ln1 · 차트 c1 → 링크 칸 없음 · objLink 꺼짐",
             r"""const r={ln:LST(SP()).i, lnc:CMDL('objLink')}; await pickD(['c1']); r.ch=LST(SP()).i; r.chs=!!q('#sp-props [data-dsec]'); r.chc=CMDL('objLink'); await unsel();
return (r.ln===false&&r.lnc==='off'&&r.chs&&r.ch===false&&r.chc==='off')||J(r);""",
             pre=r"""const ok=await pickD(['ln1']); return ok||J({sel:DSEL()});"""),
        step(a, "⑨ d1 링크 a → b → 실행 취소(Ctrl+Z) 한 번 → a(data-link 도) · 한 번 더 → 없음",
             sub(UNDO, O, "d1", H_), pre=r"""const ok=await pickD(['d1']); return ok||J({sel:DSEL()});"""),
        step(a, "⑨-2 탭 이름 바꾸기(PG-234 · 7e67190) - d1 링크 '#S2!B3' · d3 · S2 탭의 e1(#S2!B3) · 칸 A5 링크도 → 탭 S2 두 번 누르기 → 이름 칸 'S2새' Enter → 모두 '#S2새!B3'(data-link 도) · e2 '#S1!A1' · d2 바깥 주소 그대로 → Ctrl+Z 한 번 = 탭 이름 · 링크 함께 처음 → '자료 2'(공백) → \"#'자료 2'!B3\"(따옴표) → Ctrl+Z → 처음 → 한 번 더 = d1 링크 없음(되돌림)",
             RENAME, pre=r"""const ok=await pickD(['d1']); return (ok&&!DW('d1').link&&S.deck.sheets[1].name==='S2')||J({sel:DSEL(), n:S.deck.sheets[1].name});"""),
        step(a, "⑩-1 d1 'https://keep.example.com' → 저장 → /api/deck/zolsh S1 d1.link 같음",
             r"""const r={a:await SETL('https://keep.example.com')}; await unsel(); await saved(); const d=await SRV(ID); r.srv=LKV((d.sheets[0].drawings||[]).find(x=>x.id==='d1')); r.dirty=S.dirty;
return (r.a&&r.srv==='https://keep.example.com'&&!r.dirty)||J(r);""",
             pre=r"""const ok=await pickD(['d1']); return ok||J({sel:DSEL()});"""),
    ]


def sheet_reload_steps():
    a = "sheet"
    return [
        step(a, "⑩-2 다시 열기 → d1.link 같음 · #draws .drw data-link · 칸 값 · [열기] 켜짐 · d2 · d3 · lk 링크 그대로",
             r"""const st=LST(SP()); const r={l:LKV(DW('d1')), d:DL('d1'), v:st.v, bdis:st.bdis, others:['d2','d3','lk'].map(id=>LKV(DW(id)))}; await unsel();
return (r.l==='https://keep.example.com'&&r.d==='https://keep.example.com'&&r.v==='https://keep.example.com'&&r.bdis===false&&J(r.others)===J(['https://ext.example.com','#S2!B3','https://locked.example.com']))||J(r);""",
             pre=r"""const ok=await pickD(['d1']); return ok||J({sel:DSEL()});"""),
        step(a, "  (정리) 도형 고름 풂", r"""await unsel(); await closeAll(); return true;"""),
    ]


# ---------------------------------------------------------------- 준비 · 정리(허브 = 슬라이드 편집기 tbltest)
def links_js(var, finder, links):
    return "".join(f"{finder}('{k}').link='{v}'; " for k, v in links.items())


MKPG = r"""const mkPage=async()=>{ const tp=await (await fetch('/api/deck/zzcmpage',{cache:'no-store'})).json(); delete tp.version; const pg={...(tp.page||{}),header:{blocks:[]},footer:{blocks:[]},number:{show:false,pos:'footer-center'},first:null}; delete pg.even;
 const d={...tp,id:'zolpg',title:'개체 링크 시험 페이지',blocks:__PB__,objects:__PO__,page:pg}; delete d.comments; const pf=(id)=>d.objects.find(o=>o.id===id); __PL__return d; };
const putD=async(id,d)=>(await fetch('/api/deck/'+id+'?force=1',{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)})).status;
""".replace("__PB__", json.dumps(PBLOCKS, ensure_ascii=False)).replace("__PO__", json.dumps(POBJS, ensure_ascii=False)).replace("__PL__", links_js("d", "pf", PG_LINKS))
MAKE = MKPG + r"""const SD=__SD__; const sf=(id)=>SD.slides[0].elements.find(e=>e.id===id); __SLL__
const HD=__HD__; const hf=(id)=>HD.sheets[0].drawings.find(x=>x.id===id); __SHL__
const gone=LSCLR(); const r={gone, a:await putD('zol',SD), b:await putD('zolpg',await mkPage()), c:await putD('zolsh',HD)};
return (r.a===200&&r.b===200&&r.c===200&&!LSLEFT().length)||J(r);""".replace("__SD__", json.dumps(SLIDE, ensure_ascii=False)).replace("__HD__", json.dumps(SHEETD, ensure_ascii=False)).replace(
    "__SLL__", links_js("SD", "sf", SL_LINKS)).replace("__SHL__", links_js("HD", "hf", SH_LINKS))
CLEAN = r"""if(window.__wo0) window.open=window.__wo0;
const del=async(id)=>{ const r=await fetch('/api/decks',{method:'POST',headers:{'Content-Type':'application/json'},body:J({action:'delete',id})}); let j=null; try{ j=await r.json(); }catch(e){} return !!(j&&j.ok); };
const r={del:[await del('zol'), await del('zolpg'), await del('zolsh')]}; r.gone=LSCLR();
const lst=await (await fetch('/api/decks',{cache:'no-store'})).text(); r.left=['zol','zolpg','zolsh'].filter(id=>lst.includes('"'+id+'"')); r.ls=LSLEFT();
return (r.del.every(Boolean)&&!r.left.length&&!r.ls.length)||J(r);"""


def build():
    pages = [{"url": "/studio/#tbltest/1", "wait": 2500, "steps": [bare("준비 - localStorage nexa-sizelock:* · nexa-alignTo:* · nexa-guides 지우기 · 시험 덱 셋 PUT(zol 슬라이드 2장 · zolpg 페이지 · zolsh 시트 탭 둘 - 링크 R2 · R3 · LK / Q1 · Q2 · LK / d2 · d3 · lk)", MAKE)]},
             {"url": "/studio/?ol=1#zol/1", "wait": 3000, "steps": slide_steps()},
             {"url": "/studio/?ol=2#zol/1", "wait": 3000, "steps": slide_reload_steps()},
             {"url": "/studio/page.html?deck=zolpg&ol=1", "wait": 3000, "steps": page_steps()},
             {"url": "/studio/page.html?deck=zolpg&ol=2", "wait": 3000, "steps": page_reload_steps()},
             {"url": "/studio/sheet.html?deck=zolsh&ol=1", "wait": 3000, "steps": sheet_steps()},
             {"url": "/studio/sheet.html?deck=zolsh&ol=2", "wait": 3000, "steps": sheet_reload_steps()},
             {"url": "/studio/?h=2#tbltest/1", "wait": 2500, "steps": [bare("정리 - 덱 셋 지우기(휴지통) · localStorage 세 갈래 지우기 · /api/decks 목록에 없음", CLEAN)]}]
    return {"base": "http://127.0.0.1:5667", "timeout": 1200, "pages": pages}


if __name__ == "__main__":
    out = Path(sys.argv[sys.argv.index("--out") + 1]) if "--out" in sys.argv else SC / "objlink_test.json"
    doc = build()
    out.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print("ok", out.name, sum(len(p["steps"]) for p in doc["pages"]), "단계")
