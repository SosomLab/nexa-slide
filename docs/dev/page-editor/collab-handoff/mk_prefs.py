# 옵션 창(0.26.53 - nexa-prefs.js NexaPrefs · 세 편집기 '성능' 켬/끔 16항목) 화면 시나리오 → studio/tests/scenarios/prefs_test.json
#   덱 = zprefs(슬라이드) · zprefspg(페이지 - zzcmpage 를 본뜸) · zprefssh(시트) - 이 시나리오 전용. 끝에 지운다(휴지통).
#   시작 · 끝에 localStorage nexa-perf-* 와 기존 스위치 키(nexa-clipPng · nexa-chgOff · nexa-pageChgOff · nexa-sheetChgOff · nexa-langTag · nexaPageRail)를 지운다.
#   ?lang=en 이 남기는 nexa-lang 은 처음 값으로 되돌린다(sessionStorage zprefs-lang).
# 덮는 것(단계 이름 머리 = [편집기]):
#   1 공통 - ⋯ → '옵션…'(화면 배치 초기화 바로 위) · ☰ → 옵션 · 공통 묶음 + 그 편집기 묶음만(항목 id 를 묶음별로) · 기본 모두 켬 ·
#     실제 키(CDP Input.dispatchKeyEvent) Tab 이 창 안에서 돎 · ↑↓ · Space · Enter · Esc · 바깥 누름(실제 마우스) · 닫은 뒤 초점 · 창이 떠 있을 때 Ctrl+Z 가 편집기로 안 감 ·
#     끈 뒤 새로 고침해도 유지 · '모두 켜기'로 키가 지워짐 · 밝은/어두운(prefers-color-scheme 흉내) 글자/배경 대비 ≥ 4.5(계산된 색) · 폭 700 에서 창이 화면 안
#   2 영어 ?lang=en - 세 화면 옵션 창 안(글 · aria-label · title)에 한글 없음 · 슬라이드는 ⋯ 'Options…'
#   3 항목별 - clipPng(Ctrl+Alt+V 창 스위치 · 실제 키가 창을 못 띄우면 같은 창 NexaClip.choose) · changes(/api/changes 요청 수 · 변경 탭 [표시 끄기]) ·
#     presence(가짜 창 POST /api/presence → 표시 · 끈 동안 안 그림 · '함께' 칩은 그대로) · autoCheck · liveThumbs · overflowHint · langTag ↔ ⋯ ·
#     rail ↔ Ctrl+Shift+\ ↔ ⋯ · liveRail · liveCount · statusSum · formulaHelp(=SU · #acBox · Tab) · dvMarks(td.dvx · ▼ · 입력 경고) · liveCharts ·
#     incCalc · cfFast(이 판에 0.26.51~52 가 없으면 NexaCalc.incOff/cfOld 값만 - 값 · 색 대조는 '(0.26.52 뒤)' 단계가 SKIP 글을 덤프)
#   4 모두 끈 상태로 같은 편집 → 저장 → 문서 JSON + 내보내기(POST /api/export) 파트 해시(docProps/core.xml 제외) 를 남기고, 덱을 되돌려 모두 켠 상태로 같은 편집 → 같은가
# 실행: 나중에(5667 · testlock 이 빌 때) clipx_run.py prefs_test   ·   생성: python mk_prefs.py [--out <json>]
import json
import sys
from pathlib import Path

SC = Path(__file__).resolve().parents[4] / "studio" / "tests" / "scenarios"

# ---------------------------------------------------------------- 시험 덱
SLIDE = {"id": "zprefs", "title": "옵션 시험 슬라이드", "slides": [
    {"id": "s1", "elements": [
        {"id": "X", "type": "text", "x": 60, "y": 60, "w": 400, "h": 60, "text": "옮길 글", "size": 24},
        {"id": "O", "type": "text", "x": 60, "y": 200, "w": 300, "h": 40, "size": 24,
         "text": "넘치는 글 첫 줄\n둘째 줄\n셋째 줄\n넷째 줄\n다섯째 줄"},
        {"id": "C", "type": "code", "x": 520, "y": 60, "w": 420, "h": 160, "lang": "sql", "text": "SELECT 1\nFROM dual"},
        {"id": "Z", "type": "text", "x": 1180, "y": 600, "w": 300, "h": 60, "text": "슬라이드 밖", "size": 20}]},
    {"id": "s2", "elements": [{"id": "Y", "type": "text", "x": 60, "y": 60, "w": 400, "h": 60, "text": "둘째 장", "size": 24}]}]}


def P_(i, t, **kw):
    return {"id": i, "type": "p", "runs": [{"t": t}] if t else [], **kw}


PBLOCKS = [P_("p0", "옵션 시험 문서", style="title"), P_("p1", "첫 문단"), P_("p2", "둘째 문단 - 함께 보는 사람 표시"),
           P_("p3", "셋째 문단 - 여기 끝에 친다"), P_("p4", "끝 문단")]

SHEETD = {"id": "zprefssh", "title": "옵션 시험 시트", "kind": "sheet", "slides": [], "sheets": [
    {"id": "t1", "name": "S1",
     "cells": {"A1": "이름", "B1": "값", "A2": "가", "B2": 5, "A3": "나", "B3": 7, "A4": "다", "B4": 3, "D1": "목록", "D3": "zz"},
     "validations": [{"range": "D2:D4", "list": ["가", "나"]}],
     "drawings": [{"type": "chart", "id": "ch1", "chart": "column", "range": "A1:B4", "at": "F2", "dx": 0, "dy": 0, "w": 320, "h": 200}]},
    {"id": "t2", "name": "Calc",
     "cells": {"A1": 2, "A2": 3, "A3": 1, "A4": 4, "A5": 5, "B1": {"f": "=A1*2"}, "B2": {"f": "=A2+B1"}, "B3": {"f": "=SUM(A1:A3)"},
               "B4": {"f": "=B3*A4"}, "B5": {"f": "=MAX(B1:B4)"}, "C1": {"f": "=B5-B1"}},
     "conds": [{"range": "A1:A5", "type": "formula", "value": "=$A1>2", "style": {"fill": "#FF0000"}},
               {"range": "B1:B5", "type": "formula", "value": "=B1>=10", "style": {"color": "#0000FF"}}]}]}

STORE_KEYS = ["nexa-clipPng", "nexa-chgOff", "nexa-pageChgOff", "nexa-sheetChgOff", "nexa-langTag", "nexaPageRail", "nexa-guides"]
EDIT_ITEMS = ["guides"]  # 0.26.57 - 옵션 창 '편집' 탭(세 편집기 공통 · 키 nexa-guides · 끈 것만 "0")
ITEMS = {"slide": ["clipPng", "changes", "presence", "autoCheck", "liveThumbs", "overflowHint", "langTag"],
         "page": ["clipPng", "changes", "presence", "rail", "liveRail", "liveCount"],
         "sheet": ["clipPng", "changes", "presence", "statusSum", "formulaHelp", "dvMarks", "liveCharts", "incCalc", "cfFast"]}
SECS = {"slide": [ITEMS["slide"][:3], ITEMS["slide"][3:]], "page": [ITEMS["page"][:3], ITEMS["page"][3:]],
        "sheet": [ITEMS["sheet"][:3], ITEMS["sheet"][3:7], ITEMS["sheet"][7:]]}
# 저장 키 - 끈 상태(store 항목은 기존 키 그대로)
OFF_KEYS = {"nexa-clipPng": "0", "nexa-chgOff": "1", "nexa-pageChgOff": "1", "nexa-sheetChgOff": "1", "nexa-langTag": "0", "nexaPageRail": "0", "nexa-guides": "0"}
for app, ids in ITEMS.items():
    for i in ids:
        if i not in ("clipPng", "changes", "langTag", "rail"):
            OFF_KEYS[f"nexa-perf-{app}-{i}"] = "0"

# ---------------------------------------------------------------- CDP 입력
MODS = {"alt": 1, "ctrl": 2, "shift": 8}


def KEY(key, code, vk, mods=0, text=None, wait=120):
    p = {"key": key, "code": code, "windowsVirtualKeyCode": vk, "nativeVirtualKeyCode": vk, "modifiers": mods}
    return [{"method": "Input.dispatchKeyEvent", "params": {"type": "keyDown" if text else "rawKeyDown", **p, **({"text": text} if text else {})}, "wait": 20},
            {"method": "Input.dispatchKeyEvent", "params": {"type": "keyUp", **p}, "wait": wait}]


INS = lambda t, wait=400: [{"method": "Input.insertText", "params": {"text": t}, "wait": wait}]  # noqa: E731
TAB = KEY("Tab", "Tab", 9)
DOWN = KEY("ArrowDown", "ArrowDown", 40)
UP = KEY("ArrowUp", "ArrowUp", 38)
SPACE = KEY(" ", "Space", 32, text=" ")
ENTER = KEY("Enter", "Enter", 13, text="\r")
ESC = KEY("Escape", "Escape", 27, wait=300)
CTRL_Z = KEY("z", "KeyZ", 90, MODS["ctrl"], wait=400)
CTRL_ALT_V = KEY("v", "KeyV", 86, MODS["ctrl"] | MODS["alt"], wait=600)
CTRL_SHIFT_BSL = KEY("|", "Backslash", 220, MODS["ctrl"] | MODS["shift"], wait=500)
CLICK_OUT = [{"method": "Input.dispatchMouseEvent", "params": {"type": "mouseMoved", "x": 4, "y": 4, "button": "none", "buttons": 0}, "wait": 20},
             {"method": "Input.dispatchMouseEvent", "params": {"type": "mousePressed", "x": 4, "y": 4, "button": "left", "buttons": 1, "clickCount": 1}, "wait": 40},
             {"method": "Input.dispatchMouseEvent", "params": {"type": "mouseReleased", "x": 4, "y": 4, "button": "left", "buttons": 0, "clickCount": 1}, "wait": 300}]
DARK = [{"method": "Emulation.setEmulatedMedia", "params": {"media": "", "features": [{"name": "prefers-color-scheme", "value": "dark"}]}, "wait": 300}]
LIGHT = [{"method": "Emulation.setEmulatedMedia", "params": {"media": "", "features": []}, "wait": 300}]
NARROW = [{"method": "Emulation.setDeviceMetricsOverride", "params": {"width": 700, "height": 640, "deviceScaleFactor": 1, "mobile": False}, "wait": 600}]
WIDE = [{"method": "Emulation.clearDeviceMetricsOverride", "params": {}, "wait": 600}]

# ---------------------------------------------------------------- 공용 도우미(모든 단계 앞)
H = r"""const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s); const qa=(s)=>[...document.querySelectorAll(s)]; const J=(o)=>JSON.stringify(o);
const KD=(key,o,t)=>{const ev=new KeyboardEvent('keydown',{key,bubbles:true,cancelable:true,composed:true,...(o||{})});(t||document.activeElement||document.body).dispatchEvent(ev);return ev;};
const STORE_KEYS=__STORE__;
const clearKeys=()=>{ for(const k of Object.keys(localStorage)) if(k.indexOf('nexa-perf-')===0||STORE_KEYS.includes(k)) localStorage.removeItem(k); };
const perfKeys=()=>Object.keys(localStorage).filter(k=>k.indexOf('nexa-perf-')===0||STORE_KEYS.includes(k)).sort().map(k=>k+'='+localStorage.getItem(k));
const NP=window.NexaPrefs||null;
const back=()=>q('.nxp-back'); const dlgEl=()=>q('.nxp-back .nxp-dlg'); const box=(id)=>q('.nxp-back input[data-pref="'+id+'"]');
const openP=async()=>{ if(!NP.isOpen()) NP.open(); await until(()=>back(),2000); await w(150); return !!back(); };
const closeP=async()=>{ if(NP&&NP.isOpen()) NP.close(); await w(120); return !back(); };
const ids=()=>qa('.nxp-back input[data-pref]').map(b=>b.dataset.pref);
const secs=()=>qa('.nxp-back .nxp-page section').map(s=>[...s.querySelectorAll('input[data-pref]')].map(b=>b.dataset.pref));
const boxes=()=>{const o={}; for(const b of qa('.nxp-back input[data-pref]')) o[b.dataset.pref]=b.checked; return o;};
const gets=(L)=>{const o={}; for(const id of L) o[id]=NP.get(id); return o;};
const focusables=()=>back()?[...back().querySelectorAll('button, input')].filter(e=>!e.disabled&&e.tabIndex!==-1&&e.offsetParent!==null):[];
const inDlg=()=>{const a=document.activeElement; return !!(a&&a.closest&&a.closest('.nxp-back'));};
const menuBtn=(re)=>qa('.menu button').find(b=>re.test(b.textContent))||null;
const openMore=async()=>{ const m=q('#moreBtn'); if(!m) return false; m.click(); return !!(await until(()=>q('.menu'),2000)); };
const menuEsc=async()=>{ if(q('.menu')){ KD('Escape',{},document); await w(150);} if(q('.menu')){ document.body.dispatchEvent(new PointerEvent('pointerdown',{bubbles:true})); document.body.dispatchEvent(new MouseEvent('mousedown',{bubbles:true})); await w(150);} return !q('.menu'); };
const hookF=()=>{ if(!window.__zpf){ window.__zpf={log:[]}; const of=window.fetch; window.fetch=function(u,o){ try{ window.__zpf.log.push(String(u&&u.url||u)); }catch(e){} return of.apply(this,arguments); }; } return window.__zpf; };
const nF=(re)=>hookF().log.filter(u=>re.test(u)).length;
const pres=async(deck,where)=>(await fetch('/api/presence/'+deck,{method:'POST',headers:{'Content-Type':'application/json'},body:J({tab:'zprefsFake',where,editing:false,user:'가짜 창'})})).ok;
const presLeave=async(deck)=>{ try{ await fetch('/api/presence/'+deck,{method:'POST',headers:{'Content-Type':'application/json'},body:J({tab:'zprefsFake',leave:true})}); }catch(e){} };
const mockClip=()=>{ try{ Object.defineProperty(navigator.clipboard,'read',{configurable:true,value:async()=>[{types:['text/plain'],getType:async(t)=>new Blob(['가'],{type:t})}]}); return true; }catch(e){ return false; } };
// 대비 - 계산된 글자색 · 배경(조상까지 겹쳐 그린 색 - 반투명은 섞는다)
const RGBA=(s)=>{const m=String(s).match(/[\d.]+/g)||[0,0,0]; return [+m[0]||0,+m[1]||0,+m[2]||0,m[3]==null?1:+m[3]];};
const OVER=(f,b)=>[f[0]*f[3]+b[0]*(1-f[3]),f[1]*f[3]+b[1]*(1-f[3]),f[2]*f[3]+b[2]*(1-f[3]),1];
const BGOF=(el)=>{const ch=[]; for(let e=el;e;e=e.parentElement) ch.push(RGBA(getComputedStyle(e).backgroundColor)); let c=[255,255,255,1]; for(let i=ch.length-1;i>=0;i--) if(ch[i][3]>0) c=OVER(ch[i],c); return c;};
const LUM=(c)=>{const f=(v)=>{v/=255; return v<=0.03928?v/12.92:Math.pow((v+0.055)/1.055,2.4);}; return 0.2126*f(c[0])+0.7152*f(c[1])+0.0722*f(c[2]);};
const CR=(el)=>{const b=BGOF(el), f=OVER(RGBA(getComputedStyle(el).color),b), x=LUM(f), y=LUM(b); return Math.round((Math.max(x,y)+0.05)/(Math.min(x,y)+0.05)*100)/100;};
const CONTRAST=()=>{ const L=qa('.nxp-back h3, .nxp-back .nxp-intro, .nxp-back h4, .nxp-back .nxp-row b, .nxp-back .nxp-row small, .nxp-back .nxp-tabs button, .nxp-back .nxp-foot button');
  const r=L.map(e=>[e.tagName.toLowerCase()+(e.className?'.'+String(e.className).split(' ')[0]:''),(e.textContent||'').trim().slice(0,14),CR(e),getComputedStyle(e).color,'rgb('+BGOF(e).slice(0,3).map(Math.round).join(', ')+')']);
  return {n:r.length, min:r.length?Math.min(...r.map(x=>x[2])):0, low:r.filter(x=>x[2]<4.5).slice(0,6)}; };
// 문서 JSON 대조 - 시각 · 판 필드는 뺀다
const TKEY=/^(version|rev|ts|mtime|savedAt|updatedAt|modifiedAt|editedAt)$/;
const STRIP=(d)=>{ const o=JSON.parse(J(d)); for(const k of Object.keys(o)) if(TKEY.test(k)||/saved|updated|modified/i.test(k)) delete o[k]; return o; };
const DP=(a,b,p,out)=>{ if(out.length>=8||J(a)===J(b)) return; if(a&&b&&typeof a==='object'&&typeof b==='object'){ for(const k of new Set([...Object.keys(a),...Object.keys(b)])) if(!TKEY.test(k)) DP(a[k],b[k],p+'/'+k,out); } else out.push([p,String(J(a)).slice(0,80),String(J(b)).slice(0,80)]); };
const SHA=async(u8)=>[...new Uint8Array(await crypto.subtle.digest('SHA-256',u8))].map(x=>x.toString(16).padStart(2,'0')).join('');
const ZIPP=async(buf)=>{const u=new Uint8Array(buf),dv=new DataView(buf); let e=u.length-22; while(e>=0&&dv.getUint32(e,true)!==0x06054b50) e--; if(e<0) return null; let p=dv.getUint32(e+16,true); const n=dv.getUint16(e+10,true), out={};
  for(let i=0;i<n;i++){ const m=dv.getUint16(p+10,true),cs=dv.getUint32(p+20,true),fl=dv.getUint16(p+28,true),xl=dv.getUint16(p+30,true),cl=dv.getUint16(p+32,true),lo=dv.getUint32(p+42,true); const nm=new TextDecoder().decode(u.subarray(p+46,p+46+fl));
    const s0=lo+30+dv.getUint16(lo+26,true)+dv.getUint16(lo+28,true), data=u.subarray(s0,s0+cs); let raw=data; if(m===8) raw=new Uint8Array(await new Response(new Blob([data]).stream().pipeThrough(new DecompressionStream('deflate-raw'))).arrayBuffer());
    out[nm]=await SHA(raw); p+=46+fl+xl+cl; } return out; };
// 끈/켠 상태 왕복 - 저장 뒤 서버 덱 + 내보내기 파트 해시. off = 남김 · on = off 와 대조
const RT=async(KIND,ID,PH)=>{ await saved(); await w(900); await saved();
  const d=await (await fetch('/api/deck/'+ID,{cache:'no-store'})).json();
  const r=await (await fetch('/api/export/'+ID,{method:'POST'})).json(); if(!r||!r.url) return 'export '+J(r);
  const buf=await (await fetch(r.url,{cache:'no-store'})).arrayBuffer(); const parts=await ZIPP(buf); if(!parts) return 'zip 아님 '+buf.byteLength;
  const cur={deck:STRIP(d),parts,n:buf.byteLength,keys:perfKeys()};
  if(PH==='off'){ localStorage.setItem('zprefs-rt-'+KIND,J(cur)); return Object.keys(parts).length>3||J({n:Object.keys(parts).length}); }
  const prev=JSON.parse(localStorage.getItem('zprefs-rt-'+KIND)||'null'); if(!prev) return 'off 결과 없음(앞 단계)';
  const dd=[]; DP(prev.deck,cur.deck,'',dd);
  const pd=[...new Set([...Object.keys(prev.parts),...Object.keys(cur.parts)])].filter(k=>!/docProps\/core\.xml$/.test(k)&&prev.parts[k]!==cur.parts[k]);
  return (!dd.length&&!pd.length&&prev.keys.length>0&&cur.keys.length===0)||J({dd,pd,offKeys:prev.keys.length,onKeys:cur.keys}); };
""".replace("__STORE__", json.dumps(STORE_KEYS))

# ---------------------------------------------------------------- 편집기별 도우미
SL = r"""const S=window.NexaStudioLink.S; await until(()=>S.id==='zprefs'&&S.deck&&S.deck.slides&&document.body.dataset.ready==='1'&&window.NexaPrefs,15000);
if(S.id!=='zprefs'){ location.hash='#zprefs/1'; await until(()=>S.id==='zprefs',10000); }
const ID='zprefs', APP='slide';
const els=()=>S.deck.slides[S.cur].elements||[]; const el=(id)=>els().find(x=>x.id===id); const E=(id)=>q('#host .rs-el[data-id="'+id+'"]');
const esc=async()=>{ if(document.activeElement&&/^(INPUT|TEXTAREA|SELECT)$/.test(document.activeElement.tagName)) document.activeElement.blur(); if(S.mode!=='edit'){ KD('e',{},document); await w(150);} KD('Escape',{},document); await w(120); KD('Escape',{},document); await w(120); };
const down=async(id)=>{ const e=E(id); if(!e) return false; const r=e.getBoundingClientRect(); e.dispatchEvent(new PointerEvent('pointerdown',{bubbles:true,cancelable:true,button:0,clientX:r.left+6,clientY:r.top+6})); window.dispatchEvent(new PointerEvent('pointerup',{bubbles:true})); await w(300); return true; };
const pick=async(id)=>{ await esc(); await down(id); return S.sel===id; };
const saved=async()=>{ await until(()=>!S.dirty,10000); await w(300); return !S.dirty; };
const DOC=()=>J(S.deck.slides);
const EDIT=async()=>{ await closeP(); await pick('X'); KD('ArrowRight',{},document); await w(250); };
const PRESN=()=>qa('.pres').length; const WHERE={slide:'s1',els:['X']};
const CHK='nexa-chgOff', CHGP='#tab-chg'; const chgTab=async(on)=>{ const b=q(on?'[data-tab="chg"]':'[data-tab="props"]'); if(b){ b.click(); await w(400);} return !!b; };
"""
PG = r"""await until(()=>window.NexaPageEditor&&document.body.dataset.ready==='1'&&q('#ed [data-id="p1"]')&&window.NexaPrefs,20000); await w(200);
const E=NexaPageEditor, S=E.S, ID='zprefspg', APP='page'; const B=()=>S.deck.blocks; const blk=(id)=>B().find(b=>b.id===id);
const txt=(b)=>(b.runs||[]).map(r=>r.t||'').join('');
const sel=async(id,a)=>{ E.ed.focus(); E.ed.select({id,off:a},{id,off:a}); document.dispatchEvent(new Event('selectionchange')); await w(200); };
const selEnd=async(id)=>sel(id,txt(blk(id)).length);
const saved=async()=>{ await until(()=>!S.dirty,10000); await w(300); return !S.dirty; };
const DOC=()=>J(S.deck.blocks);
const EDIT=async()=>{ await closeP(); await selEnd('p2'); };
const PRESN=()=>qa('#ed [data-live]').length; const WHERE={block:'p2'};
const CHK='nexa-pageChgOff', CHGP='#sp-chg'; const chgTab=async(on)=>{ const b=q(on?'#sideTabs [data-stab="chg"]':'#sideTabs [data-stab="props"]'); if(b){ b.click(); await w(400);} return !!b; };
const chars=()=>{ const m=((q('#pageInfo')||{}).textContent||'').match(/([\d,]+)자/); return m?+m[1].replace(/,/g,''):null; };
const mini=()=>{ const m=q('#railMini'); return m&&m.shadowRoot?m.shadowRoot.innerHTML:''; };
"""
# (아래 acShown: #acBox 는 position:fixed - offsetParent 가 늘 null 이라 hidden · 크기로 본다)
SH = r"""await until(()=>window.NexaSheet&&NexaSheet.S&&NexaSheet.S.deck&&window.NexaSheetX&&document.body.dataset.ready==='1'&&window.NexaPrefs,15000);
const N=NexaSheet, X=N.x, S=N.S, ED=()=>X.ED(), NX=NexaSheetX, NC=window.NexaCalc||{}, ID='zprefssh', APP='sheet';
const TI=(id)=>S.deck.sheets.findIndex(s=>s.id===id);
const tab=async(id)=>{ const i=TI(id); if(S.ti!==i){ X.switchTab(i); await until(()=>X.sheet().id===id,5000); await w(250);} return X.sheet().id===id; };
const put=async(r,c,t)=>{ if(S.edit) X.endEdit(true); X.selectCell(r,c); await w(60); X.startEdit('enter',t); await w(80); KD('Enter',{},ED()); await w(350); };
const saved=async()=>{ await until(()=>!S.dirty,10000); await w(300); return !S.dirty; };
const DOC=()=>J(S.deck.sheets.map(s=>s.cells));
const EDIT=async()=>{ await closeP(); await tab('t1'); window.__ze=(window.__ze||0)+1; await put(5,0,String(100+window.__ze)); };
const PRESN=()=>qa('#marks .presBox').length; const WHERE={tab:'t1',range:'B2:C3'};
const CHK='nexa-sheetChgOff', CHGP='#sp-chg'; const chgTab=async(on)=>{ const b=q(on?'[data-stab="chg"]':'[data-stab="props"]'); if(b){ b.click(); await w(400);} return !!b; };
const acShown=()=>{ const b=q('#acBox'); if(!b||b.hidden) return false; const R=b.getBoundingClientRect(); return R.width>0&&R.height>0; };
const chartH=()=>{ const e=q('.drw.chart'); return e?e.innerHTML:null; };
"""
ED_PRE = {"slide": SL, "page": PG, "sheet": SH}
ED_NAME = {"slide": "슬라이드", "page": "페이지", "sheet": "시트"}
ED_ID = {"slide": "zprefs", "page": "zprefspg", "sheet": "zprefssh"}
# 편집 한 번 - pre 에서 부를 JS · 실제 입력(cdp). 페이지만 실제 글 입력
EDIT_PRE = {"slide": "await EDIT();", "page": "await EDIT();", "sheet": "await EDIT();"}
EDIT_CDP = {"slide": [], "page": INS("가"), "sheet": []}
LAST = {app: ids[-1] for app, ids in ITEMS.items()}  # ↑ 로 감겨 가는 마지막 체크
LAST_KEY = {"slide": ("nexa-langTag", "0"), "page": ("nexa-perf-page-liveCount", "0"), "sheet": ("nexa-perf-sheet-cfFast", "0")}
# 새로 고침 유지 - 일반 항목 하나 · store 항목 하나
KEEP = {"slide": ("liveThumbs", "langTag", "nexa-langTag", "0", "1"), "page": ("liveRail", "rail", "nexaPageRail", "0", "1"),
        "sheet": ("statusSum", "changes", "nexa-sheetChgOff", "1", None)}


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


# ---------------------------------------------------------------- 1. 공통 단계(세 편집기)
def common(app):
    J_ = lambda o: json.dumps(o, ensure_ascii=False)  # noqa: E731
    last, (lk, lv) = LAST[app], LAST_KEY[app]
    st = []
    st.append(step(app, "⋯ 더보기 → '옵션…'(화면 배치 초기화 바로 위) → 창 열림 · 첫 체크에 초점 · 기본 모두 켬",
        r"""await closeP(); const ok0=await openMore(); const labs=qa('.menu button').map(b=>b.textContent.trim());
const i=labs.findIndex(t=>/^(✓ )?(옵션…|Options…)/.test(t)), j=labs.findIndex(t=>/화면 배치 초기화|layout/i.test(t)); const b=i>=0?qa('.menu button')[i]:null; if(!b){ await menuEsc(); return J({labs}); }
b.click(); const op=await until(()=>back(),2000); await w(150); const first=q('.nxp-back input[data-pref]'); const r={ok0,i,j,op:!!op,focusFirst:document.activeElement===first,allOn:Object.values(boxes()).every(Boolean),menuGone:!q('.menu')};
await closeP(); return (ok0&&r.op&&r.focusFirst&&j===i+1&&r.allOn&&r.menuGone)||J({...r,labs});"""))
    st.append(step(app, "☰ 서랍 → '옵션' → 창 열림 · 서랍 닫힘",
        r"""await closeP(); const mb=q('#menuBtn'); if(!mb) return 'no #menuBtn'; mb.click(); const it=await until(()=>q('.nx-open')&&q('.nx-item[data-prefs]'),3000);
if(!it){ const L=qa('.nx-item').map(x=>x.textContent.trim()); if(window.NexaMenu) NexaMenu.close(); return J({noItem:L}); }
it.click(); const op=await until(()=>back(),2000); await w(350); const r={op:!!op, drawer:!!q('.nx-open')}; await closeP(); await w(250); return (r.op&&!r.drawer)||J(r);"""))
    # 0.26.57 - 탭 둘(성능 · 편집) · 편집 탭 = 공통 묶음의 guides(맞춤 안내선) 하나 · 등록 순서 = 공통 넷(clipPng · changes · presence · guides) 뒤 편집기 항목
    reg = SECS[app][0] + EDIT_ITEMS + [i for s in SECS[app][1:] for i in s]
    st.append(step(app, f"공통 묶음 + {ED_NAME[app]} 묶음만(성능 탭 묶음별 항목 {J_(SECS[app])}) · 묶음 제목 수 = 묶음 수 · 탭 둘(성능 · 편집 - 0.26.57) · 편집 탭 = {J_([EDIT_ITEMS])}(제목 1) · NexaPrefs 등록 항목 = {J_(reg)}",
        r"""await closeP(); NP.open('perf'); await until(()=>back(),2000); await w(150); const r={secs:secs(), h4:qa('.nxp-back .nxp-page h4').length, tabs:qa('.nxp-back .nxp-tabs button').map(b=>b.dataset.tab+':'+b.textContent.trim()), reg:NP.items().map(o=>o.id)};
const eb=q('.nxp-back .nxp-tabs [data-tab="edit"]'); if(eb){ eb.click(); await w(200); r.esecs=secs(); r.eh4=qa('.nxp-back .nxp-page h4').length; r.esel=(q('.nxp-back .nxp-tabs [data-tab="edit"]')||{getAttribute:()=>null}).getAttribute('aria-selected'); }
const pb=q('.nxp-back .nxp-tabs [data-tab="perf"]'); if(pb){ pb.click(); await w(150); } r.back=secs().length; await closeP(); const want=__SECS__, ewant=__ESECS__, rwant=__REG__;
return (J(r.secs)===J(want)&&r.h4===want.length&&J(r.tabs)===J(['perf:성능','edit:편집'])&&J(r.esecs)===J(ewant)&&r.eh4===1&&r.esel==='true'&&r.back===want.length&&J(r.reg)===J(rwant))||J(r);""".replace("__SECS__", J_(SECS[app])).replace("__ESECS__", J_([EDIT_ITEMS])).replace("__REG__", J_(reg))))
    st.append(step(app, "실제 Tab(창 안 초점 수만큼) → 초점이 창 밖으로 나가지 않고 한 바퀴 돌아 첫 체크 → Shift+Tab → 그 앞(탭 단추)",
        r"""const f=focusables(), k=f.indexOf(q('.nxp-back input[data-pref]')), want=f[(k-1+f.length)%f.length];
const r={n:f.length, k, seen:(window.__zfoc||[]).length, allIn:(window.__zfoc||[]).every(Boolean), atWant:document.activeElement===want, open:NP.isOpen()};
await closeP(); return (r.n>=4&&r.k>=0&&r.seen>=r.n&&r.allIn&&r.atWant&&r.open)||J(r);""",
        pre=r"""await closeP(); await openP(); q('.nxp-back input[data-pref]').focus(); window.__zfoc=[]; if(!window.__zfocOn){ window.__zfocOn=1; document.addEventListener('focusin',(e)=>{ if(window.__zfoc) window.__zfoc.push(!!(e.target.closest&&e.target.closest('.nxp-back'))); },true); } return true;""",
        cdpjs=r"""const K=(key,code,vk,mods)=>[{method:'Input.dispatchKeyEvent',params:{type:'rawKeyDown',key,code,windowsVirtualKeyCode:vk,nativeVirtualKeyCode:vk,modifiers:mods||0},wait:20},{method:'Input.dispatchKeyEvent',params:{type:'keyUp',key,code,windowsVirtualKeyCode:vk,nativeVirtualKeyCode:vk,modifiers:mods||0},wait:60}];
let out=[]; const n=focusables().length; for(let i=0;i<n;i++) out=out.concat(K('Tab','Tab',9,0)); out=out.concat(K('Tab','Tab',9,8)); return J(out);"""))
    st.append(step(app, f"실제 ↓↓ → 셋째(presence) · Space = 끔(키 nexa-perf-{app}-presence \"0\") · ↑↑↑ → 맨 위에서 감겨 마지막({last}) · Enter = 끔({lk} = \"{lv}\") · 되돌림",
        r"""const r={at:document.activeElement===box('__LAST__'), pres:NP.get('presence'), pk:localStorage.getItem('nexa-perf-'+APP+'-presence'), presBox:box('presence').checked, last:NP.get('__LAST__'), lk:localStorage.getItem('__LK__'), lastBox:box('__LAST__').checked, open:NP.isOpen()};
NP.set('presence',true); NP.set('__LAST__',true); r.back=[localStorage.getItem('nexa-perf-'+APP+'-presence'), NP.get('__LAST__')]; await closeP();
return (r.at&&r.pres===false&&r.pk==='0'&&!r.presBox&&r.last===false&&r.lk==='__LV__'&&!r.lastBox&&r.open&&r.back[0]===null&&r.back[1]===true)||J(r);""".replace("__LAST__", last).replace("__LK__", lk).replace("__LV__", lv),
        pre=r"""await closeP(); await openP(); box('clipPng').focus(); return document.activeElement===box('clipPng');""",
        cdp=DOWN + DOWN + SPACE + UP + UP + UP + ENTER))
    st.append(step(app, "실제 Esc → 닫힘 · 초점이 연 자리(⋯ 단추)로 돌아옴",
        r"""const r={open:NP.isOpen(), dom:!!back(), back:document.activeElement===q('#moreBtn'), a:(document.activeElement||{}).id||(document.activeElement||{}).tagName}; return (!r.open&&!r.dom&&r.back)||J(r);""",
        pre=r"""await closeP(); q('#moreBtn').focus(); await openP(); return inDlg();""", cdp=ESC))
    st.append(step(app, "실제 마우스로 창 바깥(4,4) 누름 → 닫힘 · 초점이 ⋯ 단추로",
        r"""const r={open:NP.isOpen(), dom:!!back(), back:document.activeElement===q('#moreBtn'), a:(document.activeElement||{}).id||(document.activeElement||{}).tagName}; return (!r.open&&!r.dom&&r.back)||J(r);""",
        pre=r"""await closeP(); q('#moreBtn').focus(); await openP(); return inDlg();""", cdp=CLICK_OUT))
    st.append(step(app, "☰ 로 열고 실제 Esc → 닫힌 뒤 초점이 보이는 요소(서랍 안의 숨은 단추 · body 가 아님)",
        r"""await w(300); const a=document.activeElement; const r={open:NP.isOpen(), tag:a&&a.tagName, id:a&&a.id, cls:a&&String(a.className).slice(0,30), vis:!!(a&&a!==document.body&&a.offsetParent!==null), inDrawer:!!(a&&a.closest&&a.closest('.nx-drawer'))};
return (!r.open&&r.vis&&!r.inDrawer)||J(r);""",
        pre=r"""await closeP(); q('#moreBtn').focus(); q('#menuBtn').click(); const it=await until(()=>q('.nx-open')&&q('.nx-item[data-prefs]'),3000); if(!it) return false; it.click(); await until(()=>back(),2000); await w(300); return inDlg();""",
        cdp=ESC))
    st.append(step(app, "창이 떠 있을 때 Ctrl+Z ① 편집 한 번(문서 바뀜) 뒤 창을 열고 초점 = 체크",
        r"""await w(400); window.__zd0=DOC(); q('#moreBtn').focus(); await openP(); box('clipPng').focus(); return (window.__zd0!==window.__zdb&&inDlg())||J({changed:window.__zd0!==window.__zdb, inDlg:inDlg()});""",
        pre=r"""await closeP(); window.__zdb=DOC(); """ + EDIT_PRE[app] + " return true;",
        cdp=EDIT_CDP[app]))
    st.append(step(app, "창이 떠 있을 때 Ctrl+Z ② 실제 Ctrl+Z → 문서 그대로(편집기로 안 감) · 창 그대로 · 초점 창 안",
        r"""const r={open:NP.isOpen(), same:DOC()===window.__zd0, inDlg:inDlg()}; await closeP(); return (r.open&&r.same&&r.inDlg)||J(r);""",
        cdp=CTRL_Z))
    a_, b_, bk, bv_off, bv_on = KEEP[app]
    st.append(step(app, f"새로 고침 유지 ① 창에서 {a_}(키 nexa-perf-{app}-{a_} \"0\") · {b_}(기존 키 {bk} = \"{bv_off}\") 끄기",
        r"""await closeP(); await openP(); if(box('__A__').checked) box('__A__').click(); await w(200); if(box('__B__').checked) box('__B__').click(); await w(400); const r={a:NP.get('__A__'), b:NP.get('__B__'), ka:localStorage.getItem('nexa-perf-'+APP+'-__A__'), kb:localStorage.getItem('__BK__')}; await closeP();
return (r.a===false&&r.b===false&&r.ka==='0'&&r.kb==='__BV__')||J(r);""".replace("__A__", a_).replace("__B__", b_).replace("__BK__", bk).replace("__BV__", bv_off)))
    return st


def reload_steps(app):
    a_, b_, bk, bv_off, bv_on = KEEP[app]
    eff = {"slide": "!q('.langtag')", "page": "document.body.classList.contains('norail')", "sheet": "true"}[app]
    return [
        step(app, f"새로 고침 유지 ② 다시 연 화면에서 {a_} · {b_} 끔 그대로(값 · 창 체크 · 화면 효과) · 나머지 켬",
             r"""await closeP(); await w(500); await openP(); const bx=boxes(); const r={a:NP.get('__A__'), b:NP.get('__B__'), ba:bx['__A__'], bb:bx['__B__'], others:Object.entries(bx).filter(([k])=>k!=='__A__'&&k!=='__B__').every(([,v])=>v), eff:__EFF__}; await closeP();
return (r.a===false&&r.b===false&&r.ba===false&&r.bb===false&&r.others&&r.eff)||J(r);""".replace("__A__", a_).replace("__B__", b_).replace("__EFF__", eff)),
        step(app, f"'모두 켜기(기본값)' → nexa-perf-{app}-* 키 없음 · {bk} = {json.dumps(bv_on)} · 모두 켬 · 창 체크 모두 켬",
             r"""await closeP(); await openP(); q('.nxp-back [data-reset]').click(); await w(500); const bx=boxes(); const r={keys:Object.keys(localStorage).filter(k=>k.indexOf('nexa-perf-'+APP+'-')===0), bk:localStorage.getItem('__BK__'), all:Object.values(gets(NP.items().map(o=>o.id))).every(Boolean), boxes:Object.values(bx).every(Boolean), open:NP.isOpen()}; await closeP();
return (!r.keys.length&&r.bk===__BV__&&r.all&&r.boxes&&r.open)||J(r);""".replace("__BK__", bk).replace("__BV__", json.dumps(bv_on))),
        step(app, "밝은 화면 - 옵션 창 글자/배경 대비 ≥ 4.5(계산된 색 · 제목 · 소개 · 묶음 · 이름 · 설명 · 탭 · 아래 단추)",
             r"""await closeP(); await openP(); const c=CONTRAST(); c.dark=matchMedia('(prefers-color-scheme: dark)').matches; await closeP(); return (c.n>=8&&c.min>=4.5&&!c.dark)||J(c);"""),
        step(app, "어두운 화면(prefers-color-scheme: dark 흉내) - 대비 ≥ 4.5",
             r"""await closeP(); await openP(); const c=CONTRAST(); c.dark=matchMedia('(prefers-color-scheme: dark)').matches; await closeP(); return (c.n>=8&&c.min>=4.5&&c.dark)||J(c);""", cdp=DARK),
        step(app, "  (밝은 화면으로 되돌림)", r"""return !matchMedia('(prefers-color-scheme: dark)').matches||'still dark';""", cdp=LIGHT),
        step(app, "좁은 창(폭 700 × 높이 640) - 옵션 창이 화면 안(좌우 · 위아래) · 안쪽이 스크롤로 다 보임",
             r"""await closeP(); await openP(); const d=dlgEl().getBoundingClientRect(), pg=q('.nxp-back .nxp-page'); const r={iw:innerWidth, ih:innerHeight, l:Math.round(d.left), r:Math.round(d.right), t:Math.round(d.top), b:Math.round(d.bottom), scroll:pg.scrollHeight>pg.clientHeight?getComputedStyle(pg).overflowY:'fits', foot:(()=>{const f=q('.nxp-back .nxp-foot').getBoundingClientRect(); return Math.round(f.bottom);})()};
await closeP(); return (r.iw<=700&&r.l>=0&&r.r<=r.iw&&r.t>=0&&r.b<=r.ih&&r.foot<=r.ih&&(r.scroll==='fits'||r.scroll==='auto'||r.scroll==='scroll'))||J(r);""", cdp=NARROW),
        step(app, "  (창 크기 되돌림)", r"""return innerWidth>1000||J({iw:innerWidth});""", cdp=WIDE),
    ]


# ---------------------------------------------------------------- 3. 항목별
def items_common(app):
    st = []
    st.append(step(app, "clipPng - 옵션 끔 → Ctrl+Alt+V 골라 붙여넣기 창 스위치 꺼짐 · 그 스위치를 켜면 옵션도 켬(nexa-clipPng \"1\") · 옵션에서 끄면 다시 연 창 스위치도 꺼짐",
        r"""let via='key'; let ok=await until(()=>q('.nxc-back [data-png]'),2500); if(!ok){ via='choose'; NexaClip.choose([['x','가','나']]); ok=await until(()=>q('.nxc-back [data-png]'),2000); } if(!ok) return 'no paste dialog';
const r={via, png0:q('.nxc-back [data-png]').checked, get0:NP.get('clipPng')}; q('.nxc-back [data-png]').click(); await w(200); r.get1=NP.get('clipPng'); r.k1=localStorage.getItem('nexa-clipPng');
KD('Escape',{},document); await until(()=>!q('.nxc-back'),2000); await w(200);
await openP(); r.box1=box('clipPng').checked; box('clipPng').click(); await w(200); r.k2=localStorage.getItem('nexa-clipPng'); await closeP();
NexaClip.choose([['x','가','나']]); await until(()=>q('.nxc-back [data-png]'),2000); r.png2=q('.nxc-back [data-png]').checked; KD('Escape',{},document); await until(()=>!q('.nxc-back'),2000);
NP.set('clipPng',true); r.k3=localStorage.getItem('nexa-clipPng');
return (r.png0===false&&r.get0===false&&r.get1===true&&r.k1==='1'&&r.box1===true&&r.k2==='0'&&r.png2===false&&r.k3==='1')||J(r);""",
        pre=r"""await closeP(); NP.set('clipPng',false); mockClip(); __FOCUS__ return localStorage.getItem('nexa-clipPng')==='0';""".replace("__FOCUS__", {
            "slide": "await esc(); document.body.focus();", "page": "await selEnd('p1');", "sheet": "await tab('t1'); X.selectCell(9,0); X.focusGrid && X.focusGrid();"}[app]),
        cdp=CTRL_ALT_V))
    st.append(step(app, "changes ① 옵션 끔 = 변경 탭 [표시 끄기] 켜짐 · 그 단추를 누르면 옵션 켬(창 체크도) · 다시 누르면 끔",
        r"""await closeP(); NP.set('changes',false); const a={key:localStorage.getItem(CHK)}; a.tab=await chgTab(true);
const b1=await until(()=>q(CHGP+' [data-chg-off]'),6000); if(!b1){ await chgTab(false); NP.set('changes',true); return J({...a,noBtn:true}); }
a.btnOn=b1.classList.contains('on'); b1.click(); await w(400); a.get1=NP.get('changes'); a.key1=localStorage.getItem(CHK); const b2=q(CHGP+' [data-chg-off]'); a.btnOn2=!!b2&&b2.classList.contains('on');
await openP(); a.box=box('changes').checked; await closeP(); const b3=q(CHGP+' [data-chg-off]'); if(b3){ b3.click(); await w(400);} a.get2=NP.get('changes');
NP.set('changes',true); await chgTab(false); a.end=localStorage.getItem(CHK);
return (a.key==='1'&&a.btnOn&&a.get1===true&&a.key1!=='1'&&!a.btnOn2&&a.box===true&&a.get2===false&&a.end!=='1')||J(a);""", timeout=60000))
    st.append(step(app, "changes ② 켬 - 편집 → 저장 뒤 /api/changes 요청 있음",
        r"""await saved(); const n=await until(()=>nF(/\/api\/changes\//)>window.__zn0,8000); return !!n||J({n0:window.__zn0, n:nF(/\/api\/changes\//)});""",
        pre=r"""await closeP(); await chgTab(false); hookF(); NP.set('changes',true); await saved(); await w(800); window.__zn0=nF(/\/api\/changes\//); __EDIT__ return true;""".replace("__EDIT__", EDIT_PRE[app]),
        cdp=EDIT_CDP[app], timeout=60000))
    st.append(step(app, "changes ③ 끔 - 편집 → 저장 뒤 4초 동안 /api/changes 요청 0",
        r"""await saved(); await w(4000); const n=nF(/\/api\/changes\//)-window.__zn0; NP.set('changes',true); await w(600); return n===0||J({n, log:hookF().log.filter(u=>/changes/.test(u)).slice(-4)});""",
        pre=r"""await closeP(); await chgTab(false); hookF(); NP.set('changes',false); await saved(); await w(800); window.__zn0=nF(/\/api\/changes\//); __EDIT__ return true;""".replace("__EDIT__", EDIT_PRE[app]),
        cdp=EDIT_CDP[app], timeout=60000))
    st.append(step(app, "presence - 가짜 창(POST /api/presence) 표시 그림 → 끄면 안 그림(받은 뒤에도) · '함께' 칩 그대로 · 켜면 다시",
        r"""await closeP(); const a={post:await pres(ID,WHERE)}; a.on=!!(await until(async()=>{ if(PRESN()>0) return true; await pres(ID,WHERE); await w(400); return PRESN()>0; },10000));
NP.set('presence',false); await w(400); a.off=PRESN(); await pres(ID,WHERE); await w(2000); a.off2=PRESN(); a.key=localStorage.getItem('nexa-perf-'+APP+'-presence');
const chip=q('#liveChip'); a.chipOff=!!chip&&chip.style.display!=='none';
NP.set('presence',true); a.back=!!(await until(async()=>{ if(PRESN()>0) return true; await pres(ID,WHERE); await w(400); return PRESN()>0; },6000));
await presLeave(ID); return (a.post&&a.on&&a.off===0&&a.off2===0&&a.key==='0'&&a.chipOff&&a.back)||J(a);""", timeout=60000))
    return st


def items_slide():
    a = "slide"
    return [
        step(a, "autoCheck - 끄고 저장 → 검사 요청 없음 · 배지 흐림(.5) · '지난 검사 결과' 안내 → [다시 검사] 로 풀림 → 다시 흐린 뒤 옵션을 켜면 바로 검사",
             r"""await closeP(); await until(()=>S.check,20000); hookF(); NP.set('autoCheck',false); await saved(); await w(1200); const n0=nF(/\/api\/check\//);
await EDIT(); await saved(); await w(1500);
const a={stale:!!(S.check&&S.check.stale), hint:/지난 검사 결과/.test((q('#bp-check')||{}).textContent||''), op:parseFloat(((q('#chkCnt')||{}).style||{}).opacity||'1'), calls:nF(/\/api\/check\//)-n0, key:localStorage.getItem('nexa-perf-slide-autoCheck')};
const run=q('#chkRun'); if(!run){ NP.set('autoCheck',true); return J({...a,noRun:true}); } run.click(); a.rerun=!!(await until(()=>S.check&&!S.check.stale,20000)); a.op2=parseFloat(q('#chkCnt').style.opacity||'1');
await EDIT(); await saved(); await w(900); a.stale2=!!(S.check&&S.check.stale);
NP.set('autoCheck',true); a.on=!!(await until(()=>S.check&&!S.check.stale,20000)); a.key2=localStorage.getItem('nexa-perf-slide-autoCheck');
return (a.stale&&a.hint&&a.op===0.5&&a.calls===0&&a.key==='0'&&a.rerun&&a.op2===1&&a.stale2&&a.on&&a.key2===null)||J(a);""", timeout=90000),
        step(a, "liveThumbs - 끄면 옮긴 직후 왼쪽 미리보기 그대로 → 멈춘 뒤 · 저장 뒤 바뀜 / 켜면 바로 바뀜",
             r"""await closeP(); const th=()=>{ const t=q('#left .thumb[data-i="'+S.cur+'"]'); return t?t.innerHTML:null; };
NP.set('liveThumbs',false); await saved(); await pick('X'); await w(300); const h0=th(); KD('ArrowRight',{shiftKey:true},document); await w(120); const h1=th(); const later=!!(await until(()=>th()!==h0,6000));
await saved(); NP.set('liveThumbs',true); await w(300); const g0=th(); KD('ArrowRight',{shiftKey:true},document); await w(120); const g1=th(); await saved();
return (!!h0&&h1===h0&&later&&g1!==g0&&localStorage.getItem('nexa-perf-slide-liveThumbs')===null)||J({h0:!!h0,same:h1===h0,later,onChanged:g1!==g0});""", timeout=60000),
        step(a, "overflowHint - 켬: 넘치는 글 상자 편집에 '넘침 예상' · 끔: 다음 편집부터 안내 없음",
             r"""await closeP(); NP.set('overflowHint',true); await pick('O'); KD('Enter',{},document); const o1=await until(()=>q('#stage .ovwarn'),3000); await w(300);
const a={on:!!o1, onText:(q('#stage .ovwarn')||{}).textContent||''}; KD('Escape',{},document.activeElement||document); await w(300); await esc();
NP.set('overflowHint',false); await pick('O'); KD('Enter',{},document); a.editing=!!(await until(()=>S.editing,3000)); await w(400); a.offEl=!!q('#stage .ovwarn');
KD('Escape',{},document.activeElement||document); await w(300); await esc(); NP.set('overflowHint',true); a.key=localStorage.getItem('nexa-perf-slide-overflowHint');
return (a.on&&/넘침 예상/.test(a.onText)&&a.editing&&!a.offEl&&a.key===null)||J(a);"""),
        step(a, "langTag - 켬: 코드 블록 이름표 · 창에서 끄면 없어짐(nexa-langTag \"0\") · ⋯ '코드 언어 이름표 표시' ✓ 없음 → 그 메뉴로 켜면 옵션 값 · 창 체크도 켬",
             r"""await closeP(); await esc(); const has=()=>!!q('.langtag'); const a={on0:has(), get0:NP.get('langTag')};
await openP(); box('langTag').click(); await w(300); a.off=!has(); a.key=localStorage.getItem('nexa-langTag'); await closeP();
await openMore(); const mi=menuBtn(/코드 언어 이름표 표시|language label/i); a.menuChecked=mi?/✓/.test(mi.textContent):'none'; if(mi) mi.click(); await w(300); await menuEsc();
a.get1=NP.get('langTag'); a.on1=has(); await openP(); a.box1=box('langTag').checked; await closeP();
return (a.on0&&a.get0&&a.off&&a.key==='0'&&a.menuChecked===false&&a.get1&&a.on1&&a.box1)||J(a);"""),
    ]


def items_page():
    a = "page"
    return [
        step(a, "rail ① 옵션 끔 → 쪽 미리보기 숨김(body.norail · nexaPageRail \"0\") · ⋯ '쪽 미리보기' ✓ 없음",
             r"""await closeP(); NP.set('rail',false); await w(300); const r={hid:document.body.classList.contains('norail'), key:localStorage.getItem('nexaPageRail')};
await openMore(); const mi=menuBtn(/쪽 미리보기/); r.menu=mi?/✓/.test(mi.textContent):'none'; await menuEsc(); return (r.hid&&r.key==='0'&&r.menu===false)||J(r);"""),
        step(a, "rail ② 실제 Ctrl+Shift+\\ → 보임 · 옵션 값 · 창 체크 켬 · ⋯ ✓ 있음",
             r"""await w(300); const r={shown:!document.body.classList.contains('norail'), get:NP.get('rail'), key:localStorage.getItem('nexaPageRail')}; await openP(); r.box=box('rail').checked; await closeP();
await openMore(); const mi=menuBtn(/쪽 미리보기/); r.menu=mi?/✓/.test(mi.textContent):'none'; await menuEsc(); return (r.shown&&r.get===true&&r.key==='1'&&r.box&&r.menu===true)||J(r);""",
             pre=r"""await closeP(); await selEnd('p1'); return document.body.classList.contains('norail');""", cdp=CTRL_SHIFT_BSL),
        step(a, "rail ③ 창이 떠 있을 때 실제 Ctrl+Shift+\\ 는 편집기로 안 감(쪽 미리보기 그대로)",
             r"""const r={shown:!document.body.classList.contains('norail'), open:NP.isOpen()}; await closeP(); return (r.shown&&r.open)||J(r);""",
             pre=r"""await closeP(); await openP(); box('rail').focus(); return !document.body.classList.contains('norail');""", cdp=CTRL_SHIFT_BSL),
        step(a, "liveRail ① 끔 - p3 끝에 실제 입력 'QZ1' → 1.5초 안에는 쪽 미리보기(#railMini)에 없음 → 멈춘 뒤(3초) 나타남",
             r"""await w(1100); const early=mini().includes('QZ1'); const late=!!(await until(()=>mini().includes('QZ1'),7000)); NP.set('liveRail',true); return (!early&&late)||J({early,late});""",
             pre=r"""await closeP(); NP.set('rail',true); NP.set('liveRail',false); await saved(); await w(1500); await selEnd('p3'); return localStorage.getItem('nexa-perf-page-liveRail')==='0';""",
             cdp=INS("QZ1"), timeout=60000),
        step(a, "liveRail ② 켬 - 실제 입력 'QZ2' → 1.5초 안에 쪽 미리보기에 나타남",
             r"""const ok=!!(await until(()=>mini().includes('QZ2'),1500)); return ok||J({has:mini().includes('QZ2')});""",
             pre=r"""await closeP(); NP.set('liveRail',true); await saved(); await w(800); await selEnd('p3'); return true;""", cdp=INS("QZ2")),
        step(a, "liveCount ① 끔 - 실제 입력 '가나다' → 바로는 글자 수 그대로 → 멈춘 뒤(1.5초) +3",
             r"""const c1=chars(); const late=!!(await until(()=>chars()===window.__zc0+3,5000)); NP.set('liveCount',true); return (c1===window.__zc0&&late)||J({c0:window.__zc0,c1,now:chars()});""",
             pre=r"""await closeP(); NP.set('liveCount',false); await saved(); await w(2000); window.__zc0=chars(); await selEnd('p3'); return window.__zc0!=null;""",
             cdp=INS("가나다", 200)),
        step(a, "liveCount ② 켬 - 실제 입력 'ab' → 0.6초 안에 +2",
             r"""const ok=!!(await until(()=>chars()===window.__zc0+2,600)); return ok||J({c0:window.__zc0,now:chars()});""",
             pre=r"""await closeP(); NP.set('liveCount',true); await w(300); window.__zc0=chars(); await selEnd('p3'); return window.__zc0!=null;""",
             cdp=INS("ab", 100)),
    ]


def items_sheet():
    a = "sheet"
    return [
        step(a, "statusSum - B2:B4 고르면 상태 줄 합계(15) · 끄면 숨김 · 켜면 다시",
             r"""await closeP(); await tab('t1'); const pickR=async()=>{ X.selectCell(1,1); X.selectCell(3,1,true); await w(300); NX.onSel(); await w(100); }; const bar=()=>q('#sumBar');
await pickR(); const a={on:!bar().hidden, txt:bar().textContent}; NP.set('statusSum',false); await w(200); await pickR(); a.off=bar().hidden; a.key=localStorage.getItem('nexa-perf-sheet-statusSum');
NP.set('statusSum',true); await w(200); a.back=!bar().hidden; X.selectCell(0,0); return (a.on&&/15/.test(a.txt)&&a.off&&a.key==='0'&&a.back)||J(a);"""),
        step(a, "formulaHelp ① 끔 - H7 편집에 실제 입력 '=SU' → #acBox 없음",
             r"""await w(300); const r={ac:acShown(), edit:!!S.edit, v:ED()&&ED().value}; return (!r.ac&&r.edit&&r.v==='=SU')||J(r);""",
             pre=r"""await closeP(); await tab('t1'); NP.set('formulaHelp',false); if(S.edit) X.endEdit(false); X.selectCell(6,7); await w(100); X.startEdit('enter',''); await w(200); ED().focus(); return !!S.edit;""",
             cdp=INS("=SU")),
        step(a, "formulaHelp ② 끔 - 실제 Tab → 편집 끝 · 칸 이동(H7 → I7) · 상자 없음",
             r"""await w(400); const r={cur:[S.cur.r,S.cur.c], edit:!!S.edit, ac:acShown(), raw:X.sheet().cells.H7};
if(S.edit) X.endEdit(false); X.mutate(()=>N.setInput(X.sheet(),'H7','')); await w(300); return (r.cur[0]===6&&r.cur[1]===8&&!r.edit&&!r.ac)||J(r);""", cdp=TAB),
        step(a, "formulaHelp ③ 켬 - 실제 입력 '=SU' → #acBox 보임(되돌림: Esc · 편집 취소)",
             r"""await w(300); const ac=acShown(), dg={edit:!!S.edit, v:ED()&&ED().value, act:(document.activeElement||{}).id, pf:NP.get('formulaHelp'), fa:!!window.NexaFnArgs, box:!!q('#acBox'), hid:q('#acBox')?q('#acBox').hidden:null}; KD('Escape',{},ED()); await w(150); if(S.edit) X.endEdit(false); await w(150); const key=localStorage.getItem('nexa-perf-sheet-formulaHelp'); return (ac&&key===null)||J({ac,key,...dg});""",
             pre=r"""await closeP(); NP.set('formulaHelp',true); if(S.edit) X.endEdit(false); X.selectCell(6,7); await w(100); X.startEdit('enter',''); await w(200); ED().focus(); return !!S.edit;""",
             cdp=INS("=SU", 600)),
        step(a, "dvMarks - 켬: 목록 밖 값(D3 'zz') 붉은 표지(td.dvx) · 끄면 표지 없음 · ▼(#dvBtn)와 입력 때 검사(D2 'qq' → 중지 · 알림)는 그대로 · 켜면 다시",
             r"""await closeP(); await tab('t1'); await w(300); const dvx=()=>qa('#grid td.dvx').length; const a={on:dvx()};
NP.set('dvMarks',false); await w(300); a.off=dvx(); X.selectCell(1,3); await w(300); NX.onSel(); a.btn=!!q('#dvBtn')&&!q('#dvBtn').hidden; a.verdict=!!NX.dvVerdict(2,3);
await put(1,3,'qq'); await w(600); const c=X.sheet().cells.D2; a.val=c&&typeof c==='object'?c.v:c; a.toast=((q('#toast')||{}).textContent||'').slice(0,80); if(S.edit) X.endEdit(false); await w(200);
NP.set('dvMarks',true); await w(300); a.back=dvx();
return (a.on>=1&&a.off===0&&a.btn&&a.verdict&&a.val!=='qq'&&/유효성|넣을 수/.test(a.toast)&&a.back>=1)||J(a);"""),
        step(a, "liveCharts - 끄면 B2 고친 직후 차트 그대로 → 멈춘 뒤(1.5초) 바뀜 / 켜면 바로 바뀜",
             r"""await closeP(); await tab('t1'); NP.set('liveCharts',false); X.renderAll(); await w(400); const h0=chartH(); await put(1,1,'50'); const h1=chartH(); const late=!!(await until(()=>chartH()!==h0,5000));
NP.set('liveCharts',true); await w(400); const g0=chartH(); await put(2,1,'1'); const g1=chartH(); await saved();
return (!!h0&&h1===h0&&late&&g1!==g0&&localStorage.getItem('nexa-perf-sheet-liveCharts')===null)||J({h0:!!h0,same:h1===h0,late,onChanged:g1!==g0});""", timeout=60000),
        step(a, "incCalc · cfFast - 옵션이 NexaCalc.incOff · cfOld 를 쓴다(끔 = true · 키 \"0\" · 켬 = false · 키 없음)",
             r"""await closeP(); const a={has52:typeof NC.incInfo==='function', has51:typeof NC.cfShifted==='function', i0:NC.incOff, c0:NC.cfOld};
NP.set('incCalc',false); a.i1=NC.incOff; a.k1=localStorage.getItem('nexa-perf-sheet-incCalc'); NP.set('incCalc',true); a.i2=NC.incOff; a.k1b=localStorage.getItem('nexa-perf-sheet-incCalc');
NP.set('cfFast',false); await w(300); a.c1=NC.cfOld; a.k2=localStorage.getItem('nexa-perf-sheet-cfFast'); NP.set('cfFast',true); await w(300); a.c2=NC.cfOld;
return (a.i0===false&&a.i1===true&&a.k1==='0'&&a.i2===false&&a.k1b===null&&a.c0===false&&a.c1===true&&a.k2==='0'&&a.c2===false)||J(a);"""),
        step(a, "(0.26.52 뒤) incCalc 끔/켬 - Calc 탭 A1 고침 뒤 화면 값 같음 · 끈 동안 NexaCalc.incStat.why = incOff (0.26.52 가 없으면 SKIP 덤프)",
             r"""if(typeof NC.incInfo!=='function') return 'SKIP - 이 판에 0.26.52(NexaCalc.incInfo · incStat) 없음 - 옵션이 incOff 를 쓰는 것만 앞 단계에서 확인';
await closeP(); await tab('t2'); const snap=()=>qa('#grid td[data-r][data-c]').map(t=>t.dataset.r+','+t.dataset.c+'='+t.textContent.trim()).join('|');
NP.set('incCalc',true); await put(0,0,'3'); await w(300); const on=snap(); NP.set('incCalc',false); await put(0,0,'4'); await put(0,0,'3'); await w(300); const off=snap(); const why=NC.incStat&&NC.incStat.why; NP.set('incCalc',true); await put(0,0,'2'); await tab('t1');
if(on!==off||why!=='incOff') throw new Error(J({same:on===off, why})); return 'OK 값 같음 · why '+why;""", dump=True, timeout=60000),
        step(a, "(0.26.52 뒤) cfFast 끔/켬 - Calc 탭 조건부 서식 화면 색(배경 · 글자) 같음 (0.26.51 cfShifted 가 없으면 SKIP 덤프)",
             r"""if(typeof NC.cfShifted!=='function') return 'SKIP - 이 판에 0.26.51(NexaCalc.cfShifted · cfOld) 없음 - 옵션이 cfOld 를 쓰는 것만 앞 단계에서 확인';
await closeP(); await tab('t2'); const snap=()=>qa('#grid td[data-r][data-c]').map(t=>{ const v=t.querySelector('.cv'); return t.dataset.r+','+t.dataset.c+'='+getComputedStyle(t).backgroundColor+'/'+(v?getComputedStyle(v).color:''); }).join('|');
NP.set('cfFast',true); await w(400); const on=snap(); NP.set('cfFast',false); await w(400); const off=snap(); NP.set('cfFast',true); await w(300); await tab('t1');
if(on!==off) throw new Error('색 다름'); return 'OK 색 같음 · '+(on.match(/rgb\(255, 0, 0\)/g)||[]).length+'칸 빨강';""", dump=True),
    ]


# ---------------------------------------------------------------- 2. 영어
EN = r"""await closeP(); const eff=await until(()=>window.I18N&&I18N.effective&&I18N.effective()==='en',5000); await openP(); await w(700);
const bk=back(), t=bk?bk.textContent:''; const hang=(s)=>/[가-힣]/.test(s||''); const attrs=qa('.nxp-back [aria-label], .nxp-back [title]').map(e=>(e.getAttribute('aria-label')||'')+' '+(e.getAttribute('title')||'')).filter(hang);
const r={eff:!!eff, n:t.length, bad:(t.match(/[가-힣][가-힣\s·()'.,0-9~]*/g)||[]).slice(0,8), attrs:attrs.slice(0,4), title:(q('.nxp-back h3')||{}).textContent}; await closeP();
__MENU__
return (r.eff&&r.n>200&&!r.bad.length&&!r.attrs.length&&r.title==='Options'__MENUOK__)||J(r);"""
EN_MENU = r"""await openMore(); r.menu=!!menuBtn(/Options…/); await menuEsc();"""


def en_step(app):
    js = EN.replace("__MENU__", EN_MENU if app == "slide" else "").replace("__MENUOK__", "&&r.menu" if app == "slide" else "")
    extra = " · ⋯ 'Options…'" if app == "slide" else " (번역 범위 = data-i18n-scope 의 .nxp-back)"
    return step(app, f"영어 ?lang=en - 옵션 창 안(글 · aria-label · title)에 한글 없음 · 제목 'Options'{extra}", js)


# ---------------------------------------------------------------- 4. 끈/켠 상태 왕복
def rt_steps(app, ph):
    want = "false" if ph == "off" else "true"
    chk = r"""await closeP(); const g=gets(NP.items().map(o=>o.id)); const bad=Object.entries(g).filter(([,v])=>v!==__W__); if(bad.length) return J({state:'__PH__', bad});
""".replace("__W__", want).replace("__PH__", ph)
    nm = f"왕복 {'① 모두 끈' if ph == 'off' else '② 모두 켠'} 상태"
    tail = "저장 → 서버 덱 + 내보내기 파트 해시를 남김" if ph == "off" else "저장 → 서버 덱 JSON(시각 · 판 필드 제외) · 내보내기 파트(docProps/core.xml 제외) 바이트 해시가 ① 과 같음"
    if app == "slide":
        js = chk + r"""await pick('X'); KD('ArrowRight',{},document); KD('ArrowRight',{},document); await w(200); KD('b',{ctrlKey:true,code:'KeyB'},document); await w(300); await esc();
return await RT('slide','zprefs','__PH__');""".replace("__PH__", ph)
        return [step(app, f"{nm} - X 를 → 두 번 · Ctrl+B → {tail}", js, timeout=180000)]
    if app == "page":
        js = chk + r"""await w(300); return await RT('page','zprefspg','__PH__');""".replace("__PH__", ph)  # 상태 확인은 js 에서(pre 의 반환값은 판정에 안 쓰인다)
        return [step(app, f"{nm} - p1 끝에 실제 입력 ' 더함' → {tail}", js, pre=r"""await closeP(); await selEnd('p1'); return true;""", cdp=INS(" 더함"), timeout=180000)]
    if ph == "off":
        chk += r"""if(!(NC.incOff===true&&NC.cfOld===true)) return J({incOff:NC.incOff,cfOld:NC.cfOld});
"""
    js = chk + r"""await tab('t1'); await put(1,1,'9'); await put(4,0,'=SUM(B2:B4)'); X.selectCell(0,0); await w(300);
return await RT('sheet','zprefssh','__PH__');""".replace("__PH__", ph)
    return [step(app, f"{nm} - B2 9 · A5 =SUM(B2:B4) → {tail}", js, timeout=180000)]


# ---------------------------------------------------------------- 5. 두 창 반영(storage 이벤트 · 0.26.53 수정 ④) · 화면 배치 초기화(수정 ②)
# 다른 창 = 같은 출처 about:blank iframe(같은 localStorage · 쓰면 이 창에 storage 이벤트). 기존 키 항목(store)과 nexa-perf 키 항목 둘 다.
TWO = {"slide": [("clipPng", "nexa-clipPng"), ("changes", "nexa-chgOff"), ("langTag", "nexa-langTag"), ("liveThumbs", "nexa-perf-slide-liveThumbs")],
       "page": [("clipPng", "nexa-clipPng"), ("changes", "nexa-pageChgOff"), ("rail", "nexaPageRail"), ("liveRail", "nexa-perf-page-liveRail")],
       "sheet": [("clipPng", "nexa-clipPng"), ("changes", "nexa-sheetChgOff"), ("statusSum", "nexa-perf-sheet-statusSum")]}


def two_steps(app):
    L = [[i, k, OFF_KEYS[k]] for i, k in TWO[app]]
    js = r"""await closeP(); await openP(); const L=__L__; const fr=document.createElement('iframe'); fr.style.display='none'; document.body.appendChild(fr); const LS2=fr.contentWindow.localStorage;
const st=()=>{ const bx=boxes(); return L.map(([i])=>[NP.get(i), bx[i]]); };
const r={b0:st()}; for(const [,k,v] of L) LS2.setItem(k,v); await w(500); r.off=st(); for(const [,k] of L) LS2.removeItem(k); await w(500); r.on=st(); r.open=NP.isOpen(); fr.remove(); await closeP();
const all=(a,v)=>a.every(([g,b])=>g===v&&b===v); return (all(r.b0,true)&&all(r.off,false)&&all(r.on,true)&&r.open)||J(r);""".replace("__L__", json.dumps(L))
    names = " · ".join(f"{i}({k})" for i, k in TWO[app])
    return [step(app, f"두 창 반영 - 다른 창(같은 출처 iframe)이 키를 끔 → 이 창 값 · 열린 옵션 창 체크 끔 → 키를 지움 → 켬: {names}", js)]


RESET = {"slide": ({"nexa-langTag": "0", "nexa-noright": "1"}, ["nexa-langTag", "nexa-noright"]),
         "page": ({"nexaPageSide": "0", "nexaPageSideW": "500", "nexaPageRail": "0"}, ["nexaPageSide", "nexaPageSideW", "nexaPageRail"]),
         "sheet": ({"nexa-sheetNoSide": "1", "nexa-sheetSideW": "500"}, ["nexa-sheetNoSide", "nexa-sheetSideW"])}
RESET_EFF = {"slide": "NP.get('langTag')===true&&!!q('.langtag')", "page": "NP.get('rail')===true&&!document.body.classList.contains('norail')",
             "sheet": "!document.body.classList.contains('noside')&&!document.documentElement.style.getPropertyValue('--sideW')&&!document.body.style.getPropertyValue('--sideW')"}


def reset_steps(app):
    keys, gone = RESET[app]
    pre = r"""await closeP(); const K=__K__; for(const [k,v] of Object.entries(K)) localStorage.setItem(k,v); const ok=await openMore(); const b=menuBtn(/화면 배치 초기화|layout/i); if(!b){ await menuEsc(); return J({ok,noBtn:true}); }
setTimeout(()=>b.click(),50); return true;""".replace("__K__", json.dumps(keys))
    chk = r"""await w(500); const G=__G__; const r={left:G.filter(k=>localStorage.getItem(k)!==null), eff:__EFF__}; return (!r.left.length&&r.eff)||J(r);""".replace("__G__", json.dumps(gone)).replace("__EFF__", RESET_EFF[app])
    return ([step(app, f"화면 배치 초기화 ① 키 {', '.join(keys)} 를 끈 값으로 쓰고 ⋯ '편집기 화면 배치 초기화' 누름(다시 읽힘)", pre)],
            [step(app, f"화면 배치 초기화 ② 다시 연 화면 - {', '.join(gone)} 키 없음 · 기본 화면({RESET_EFF[app]})", chk)])


# ---------------------------------------------------------------- 준비 · 정리(허브 = 슬라이드 편집기 tbltest)
MKPG = r"""const mkPage=async()=>{ const tp=await (await fetch('/api/deck/zzcmpage',{cache:'no-store'})).json(); delete tp.version; const pg={...(tp.page||{}),header:{blocks:[]},footer:{blocks:[]},number:{show:false,pos:'footer-center'},first:null}; delete pg.even;
 const d={...tp,id:'zprefspg',title:'옵션 시험 페이지',blocks:__PB__,objects:[],page:pg}; delete d.comments; return d; };
const putD=async(id,d)=>(await fetch('/api/deck/'+id+'?force=1',{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)})).status;
const putAll=async()=>{ const a=await putD('zprefs',__SD__), b=await putD('zprefspg',await mkPage()), c=await putD('zprefssh',__HD__); return {a,b,c}; };
""".replace("__PB__", json.dumps(PBLOCKS, ensure_ascii=False)).replace("__SD__", json.dumps(SLIDE, ensure_ascii=False)).replace("__HD__", json.dumps(SHEETD, ensure_ascii=False))

MAKE = MKPG + r"""if(sessionStorage.getItem('zprefs-lang')===null) sessionStorage.setItem('zprefs-lang',J(localStorage.getItem('nexa-lang')));
clearKeys(); for(const k of Object.keys(localStorage)) if(k.indexOf('zprefs-rt-')===0) localStorage.removeItem(k);
const r=await putAll(); r.keys=perfKeys(); return (r.a===200&&r.b===200&&r.c===200&&!r.keys.length)||J(r);"""
LANG_BACK = r"""const v=JSON.parse(sessionStorage.getItem('zprefs-lang')||'null'); if(v===null) localStorage.removeItem('nexa-lang'); else localStorage.setItem('nexa-lang',v);"""
RT_OFF_PREP = MKPG + LANG_BACK + r"""
const r=await putAll(); clearKeys(); const OFF=__OFF__; for(const [k,v] of Object.entries(OFF)) localStorage.setItem(k,v); r.keys=perfKeys().length; r.lang=localStorage.getItem('nexa-lang');
return (r.a===200&&r.b===200&&r.c===200&&r.keys===Object.keys(OFF).length)||J(r);""".replace("__OFF__", json.dumps(OFF_KEYS))
RT_ON_PREP = MKPG + r"""const r=await putAll(); clearKeys(); r.keys=perfKeys(); return (r.a===200&&r.b===200&&r.c===200&&!r.keys.length)||J(r);"""
CLEAN = LANG_BACK + r"""
const del=async(id)=>{ const r=await fetch('/api/decks',{method:'POST',headers:{'Content-Type':'application/json'},body:J({action:'delete',id})}); let j=null; try{ j=await r.json(); }catch(e){} return !!(j&&j.ok); };
for(const id of ['zprefs','zprefspg','zprefssh']) await presLeave(id);
const r={del:[await del('zprefs'), await del('zprefspg'), await del('zprefssh')]};
clearKeys(); for(const k of Object.keys(localStorage)) if(k.indexOf('zprefs-rt-')===0) localStorage.removeItem(k); sessionStorage.removeItem('zprefs-lang');
const lst=await (await fetch('/api/decks',{cache:'no-store'})).text(); r.left=['zprefs','zprefspg','zprefssh'].filter(id=>lst.includes('"'+id+'"')); r.keys=perfKeys();
return (r.del.every(Boolean)&&!r.left.length&&!r.keys.length)||J(r);"""

URL = {"slide": lambda q: f"/studio/?{q}#zprefs/1", "page": lambda q: f"/studio/page.html?deck=zprefspg&{q}", "sheet": lambda q: f"/studio/sheet.html?deck=zprefssh&{q}"}
ITEMS_FN = {"slide": items_slide, "page": items_page, "sheet": items_sheet}


def build():
    pages = [{"url": "/studio/#tbltest/1", "wait": 2500, "steps": [bare("준비 - 키 지우기(nexa-perf-* · 기존 스위치) · nexa-lang 기억 · 시험 덱 셋 PUT(zprefs 슬라이드 · zprefspg 페이지(zzcmpage 본뜸) · zprefssh 시트 - 차트 · 유효성 · Calc 탭)", MAKE)]}]
    for app in ("slide", "page", "sheet"):
        c = common(app)  # 새로 고침 유지 ①(c[-1] - 끄기)은 항목 단계 뒤로: 앞에 두면 항목 단계가 꺼진 채로 시작한다
        pages.append({"url": URL[app]("p=1"), "wait": 3000, "steps": c[:-1] + items_common(app) + ITEMS_FN[app]() + c[-1:]})
        pages.append({"url": URL[app]("p=2"), "wait": 3000, "steps": reload_steps(app)})
    for app in ("slide", "page", "sheet"):
        pages.append({"url": URL[app]("lang=en"), "wait": 3000, "steps": [en_step(app)]})
    for app in ("slide", "page", "sheet"):
        r1, r2 = reset_steps(app)
        pages.append({"url": URL[app]("x=1"), "wait": 3000, "steps": two_steps(app) + r1})
        pages.append({"url": URL[app]("x=2"), "wait": 3000, "steps": r2})
    pages.append({"url": "/studio/?h=2#tbltest/1", "wait": 2500, "steps": [bare("왕복 준비 ① nexa-lang 되돌림 · 덱 셋 처음으로(PUT) · 모든 항목 끈 키 쓰기(nexa-perf-* \"0\" + 기존 스위치)", RT_OFF_PREP)]})
    for app in ("slide", "page", "sheet"):
        pages.append({"url": URL[app]("rt=off"), "wait": 3000, "steps": rt_steps(app, "off")})
    pages.append({"url": "/studio/?h=3#tbltest/1", "wait": 2500, "steps": [bare("왕복 준비 ② 덱 셋 처음으로(PUT) · 키 모두 지움(= 모두 켬)", RT_ON_PREP)]})
    for app in ("slide", "page", "sheet"):
        pages.append({"url": URL[app]("rt=on"), "wait": 3000, "steps": rt_steps(app, "on")})
    pages.append({"url": "/studio/?h=4#tbltest/1", "wait": 2500, "steps": [bare("정리 - 가짜 창 빼기 · 덱 셋 지우기(휴지통) · 키 · 왕복 기록 지우기 · nexa-lang 되돌림 · /api/decks 목록에 없음", CLEAN)]})
    return {"base": "http://127.0.0.1:5667", "timeout": 3600, "pages": pages}


if __name__ == "__main__":
    out = Path(sys.argv[sys.argv.index("--out") + 1]) if "--out" in sys.argv else SC / "prefs_test.json"
    doc = build()
    out.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print("ok", out.name, sum(len(p["steps"]) for p in doc["pages"]), "단계")
