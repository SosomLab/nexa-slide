# 속성 통일(0.26.63 - 세 편집기 그림 톤 · 효과 공용 그림 단추 NexaShape.toneRow · effectRow) 화면 시나리오 → studio/tests/scenarios/pictone_test.json
#   덱 = zpt(슬라이드 1장) · zptpg(페이지 - zzcmpage 를 본뜸) · zptsh(시트) - 이 시나리오 전용. 끝에 지운다(휴지통).
#   시작 · 끝에 localStorage nexa-sizelock:* · nexa-alignTo:* · nexa-guides 를 지운다 · ?lang=en 이 남기는 nexa-lang 은 처음 값으로 되돌린다(sessionStorage zpt-lang).
#   색은 표준 견본(#c00000 - 페이지 · 시트) · 고르기 칸에 옵션을 넣고 change(슬라이드 - 색 창 onPick 과 같은 길)로 고른다 - '최근 쓴 색'에 남기지 않는다.
#   개체(세 편집기 같은 id): G1 그림(톤 · 효과 없음) · GB1 그림(테두리 #1F4E79 2pt) · GL 잠긴 그림(세피아 · 빛 1) · GC 그림(흑백 · 액자 3 · 액자 색 #2e8b57 · 두께 8px - 복사)
#     · R1 닫힌 도형(효과 없음) · R2 닫힌 도형(빛 1 · 빛 색 #2e8b57 - 복사)
# 덮는 것(단계 이름 머리 = [편집기] · 번호 = 요청 단계 ①~⑫):
#   ① 톤 단추 5(원본 · 흑백 · 흐리게 · 어둡게 · 세피아 - 풍선말 title · aria-pressed) → tone · 화면 CSS filter(grayscale(1) · blur(4px) · brightness(.5) · sepia(.8)) · 원본 = 키 삭제 · 도형에는 톤 칸 없음
#   ② 그림 효과 단추 6 → effect · 화면(둥근 모서리 border-radius 8/16/32 · 원 50% · 부드러운 가장자리 mask-image · 액자 border 3/6/10 흰색 + 그림자 0 2px 6px · 빛 box-shadow 0 0 8/16/24 · 반 · 60%)
#      / 닫힌 도형 효과 단추 3(없음 · 빛 · 부드러운 가장자리) → 화면(슬라이드 .rs-box box-shadow · 마스크 / 페이지 · 시트 svg drop-shadow 둘 · 마스크)
#   ③ 세기 약 · 중 · 강(1~3 · 처음 켜짐 = 중) · 원으로 바꾸면 세기 칸 없음(페이지 · 시트 effectLevel 삭제)   ④ 빛 색 effectColor(기본 #C8553D - 페이지 · 시트) · 기본 = 키 삭제
#   ⑤ 액자 색 frameColor · 굵기 칸 pt → 저장 px(3pt = 4px) · 비우면 수준 기본(키 삭제)   ⑥ 액자면 테두리 칸(bdash) · 오른쪽 클릭 메뉴 '테두리 실선' 없음 · 화면 테두리 = 액자
#   ⑦ 효과 없음 → 효과 필드 다섯 삭제(세 편집기 같음 - 공용 NexaShape.setFx · b5738a0) · 톤은 남음   ⑧ 잠긴 그림 → 단추 모두 disabled · 눌러도 그대로 · picTone · objEffect 꺼짐
#   ⑨ 복사 · 붙여넣기(합성 ClipboardEvent) → 사본에 톤 · 효과 필드 같음   ⑩ 기능 찾기 Alt+Q '그림 톤' · picTone '그림 톤…' · objEffect '효과…' · 실행 → 칸에 초점 · 도형 = objEffect 만 · 잠긴 것 = 둘 다 꺼짐
#   ⑪ 영어(?lang=en) 풍선말 · aria-label 영어   ⑫ 실행 취소 한 번 = 한 단계 · 저장 → /api/deck · 다시 열기에도 그대로
# b5738a0 보완: 슬라이드도 setFx(원 = effectLevel 삭제 · 빛 아님 = effectColor 삭제 · 액자 아님 = frameColor · frameWidth 삭제 · 빛 색 '(없음)' = 키 삭제)
#   · 효과 단추 원 풍선말 '원 모양'(영어 Circle) · 세기 단추 title '효과 세기 · 약|중|강' + aria-pressed(세 편집기) · 슬라이드 액자 칸 이름 '액자 색' · '액자 굵기(pt)'
# 판정 = 상태 · DOM(getComputedStyle) · 저장 JSON(/api/deck/<id>) 대조(실패하면 J(판정 값)). 단계마다 끝에 실행 취소로 처음 JSON 으로 되돌린다(BACKTO - 다음 단계가 남은 필드를 물려받지 않게)
# 실행: 나중에(5667 · testlock 이 빌 때) clipx_run.py pictone_test   ·   생성: python mk_pictone.py [--out <json>]
import json
import sys
from pathlib import Path

SC = Path(__file__).resolve().parents[4] / "studio" / "tests" / "scenarios"
IMG = "assets/images/t.png"

# ---------------------------------------------------------------- 시험 덱
GL_FX = {"tone": "sepia", "effect": "glow", "effectLevel": 1, "locked": True}
GC_FX = {"tone": "gray", "effect": "frame", "effectLevel": 3, "frameColor": "#2e8b57", "frameWidth": 8}
R2_FX = {"effect": "glow", "effectLevel": 1, "effectColor": "#2e8b57"}

SLIDE = {"id": "zpt", "title": "그림 톤 · 효과 시험 슬라이드", "slides": [
    {"id": "s1", "elements": [
        {"id": "G1", "type": "image", "x": 80, "y": 80, "w": 240, "h": 150, "src": IMG},
        {"id": "GB1", "type": "image", "x": 380, "y": 80, "w": 240, "h": 150, "src": IMG, "border": {"c": "#1F4E79", "w": 2, "dash": "solid"}},
        {"id": "GL", "type": "image", "x": 680, "y": 80, "w": 240, "h": 150, "src": IMG, **GL_FX},
        {"id": "GC", "type": "image", "x": 80, "y": 320, "w": 240, "h": 150, "src": IMG, **GC_FX},
        {"id": "R1", "type": "rect", "x": 380, "y": 320, "w": 200, "h": 120, "fill": "#EEEEEE"},
        {"id": "R2", "type": "rect", "x": 680, "y": 320, "w": 200, "h": 120, "fill": "#EEEEEE", **R2_FX}]}]}


def PIMG(i, x, y, **kw):
    return {"id": i, "type": "image", "anchor": "p01", "rel": "page", "x": x, "y": y, "w": 40, "h": 25, "src": IMG, **kw}


def PRECT(i, x, y, **kw):
    return {"id": i, "type": "shape", "shape": "rect", "anchor": "p01", "rel": "page", "x": x, "y": y, "w": 40, "h": 20, "fill": "#EEEEEE", "line": {"c": "#333333", "w": 1}, **kw}


PBLOCKS = [{"id": "p01", "type": "p", "runs": [{"t": "그림 톤 · 효과 시험 첫 문단"}]}, {"id": "p02", "type": "p", "runs": [{"t": "둘째 문단"}]}]
POBJS = [PIMG("G1", 20, 40), PIMG("GB1", 70, 40, border={"c": "#1F4E79", "w": 2, "dash": "solid"}), PIMG("GL", 120, 40, **GL_FX),
         PIMG("GC", 20, 80, **GC_FX), PRECT("R1", 70, 80), PRECT("R2", 120, 80, **R2_FX)]


def DIMG(i, at, **kw):
    return {"type": "image", "id": i, "src": IMG, "at": at, "dx": 0, "dy": 0, "w": 120, "h": 80, **kw}


def DRECT(i, at, **kw):
    return {"type": "shape", "id": i, "shape": "rect", "at": at, "dx": 0, "dy": 0, "w": 120, "h": 60, "fill": "#EEEEEE", "line": {"c": "#333333", "w": 1}, **kw}


SHEETD = {"id": "zptsh", "title": "그림 톤 · 효과 시험 시트", "kind": "sheet", "slides": [], "sheets": [
    {"id": "t1", "name": "S1", "cells": {"A1": "그림 톤 · 효과"}, "drawings": [
        DIMG("G1", "B3"), DIMG("GB1", "E3", border={"c": "#1F4E79", "w": 2, "dash": "solid"}), DIMG("GL", "H3", **GL_FX),
        DIMG("GC", "B12", **GC_FX), DRECT("R1", "E12"), DRECT("R2", "H12", **R2_FX)]}]}

# ---------------------------------------------------------------- CDP 키(mk_linestyle.py 와 같은 꼴)
MODS = {"alt": 1, "ctrl": 2, "shift": 8}


def KEY(key, code, vk, mods=0, text=None, wait=120):
    p = {"key": key, "code": code, "windowsVirtualKeyCode": vk, "nativeVirtualKeyCode": vk, "modifiers": mods}
    return [{"method": "Input.dispatchKeyEvent", "params": {"type": "keyDown" if text else "rawKeyDown", **p, **({"text": text} if text else {})}, "wait": 20},
            {"method": "Input.dispatchKeyEvent", "params": {"type": "keyUp", **p}, "wait": wait}]


INS = lambda t, wait=500: [{"method": "Input.insertText", "params": {"text": t}, "wait": wait}]  # noqa: E731
ALT_Q = KEY("q", "KeyQ", 81, MODS["alt"], wait=500)
PAL_TONE = ALT_Q + INS("그림 톤")

# ---------------------------------------------------------------- 공용 도우미(모든 단계 앞)
H = r"""const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s); const qa=(s)=>[...document.querySelectorAll(s)]; const J=(o)=>JSON.stringify(o); const lc=(x)=>String(x).toLowerCase();
const KD=(key,o,t)=>{const ev=new KeyboardEvent('keydown',{key,bubbles:true,cancelable:true,composed:true,...(o||{})});(t||document.activeElement||document.body).dispatchEvent(ev);return ev;};
const CE=(type,dt,t)=>{const ev=new ClipboardEvent(type,{clipboardData:dt||new DataTransfer(),bubbles:true,cancelable:true});(t||document.activeElement||document.body).dispatchEvent(ev);return ev;};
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
const FXK=['tone','effect','effectLevel','effectColor','frameColor','frameWidth'];
const FXO=(o)=>{ if(!o) return null; const r={}; for(const k of FXK) r[k]=(k in o)?o[k]:'-'; return r; };
const EPX={round:[8,16,32],softEdge:[6,12,24],frame:[3,6,10],glow:[8,16,24]}, LEV=['round','softEdge','frame','glow'];
const HEX6=/^#[0-9a-f]{6}$/i; const RGBn=(h)=>{ const n=parseInt(h.slice(1),16); return [n>>16,(n>>8)&255,n&255]; };
const RGB=(h)=>'rgb('+RGBn(h).join(', ')+')'; const RGBA=(h,a)=>'rgba('+RGBn(h).join(', ')+', '+a+')';
const TF={gray:'grayscale(1)',blur:'blur(4px)',dim:'brightness(0.5)',sepia:'sepia(0.8)'};
const CS=(el)=>{ if(!el) return null; const c=getComputedStyle(el); const m1=c.maskImage||'none', m2=c.webkitMaskImage||'none'; return {f:c.filter||'none', br:c.borderTopLeftRadius, mk:(m1+m2).indexOf('gradient')>=0, bw:c.borderTopWidth, bc:c.borderTopColor, bs:c.boxShadow||'none'}; };
const GLOWRE=/0px 0px (8px 4px|16px 8px|24px 12px)/;
"""
# 톤 · 효과 단추 · 화면 판정(편집기 도우미 HOST · REF · RAW · GB · IMGEL · FXEL · SHEL · SLD 를 쓴다 - 편집기 머리 뒤에 붙인다)
FX = r"""const GV=(k)=>GB(k).map(b=>b.dataset.v); const GON=(k)=>GB(k).filter(b=>b.classList.contains('on')).map(b=>b.dataset.v);
const GPR=(k)=>GB(k).filter(b=>b.getAttribute('aria-pressed')==='true').map(b=>b.dataset.v); const GT=(k)=>GB(k).map(b=>b.title); const GDIS=(k)=>GB(k).map(b=>b.disabled);
const GRP=(k)=>{ const b=GB(k)[0]; return b&&b.parentElement?b.parentElement.getAttribute('aria-label'):null; };
const CLK=async(k,v)=>{ const b=GB(k).find(x=>x.dataset.v===v); if(!b||b.disabled) return false; b.click(); await w(450); await REF(); return true; };
const FX=(id)=>FXO(RAW(id));
const TONEOK=(id)=>{ const o=RAW(id), c=CS(IMGEL(id)); if(!o||!c) return false; const want=TF[o.tone]; return want?c.f.indexOf(want)>=0:!Object.values(TF).some(t=>c.f.indexOf(t)>=0); };
const FXOK=(id)=>{ const o=RAW(id); if(!o) return false; const e=o.effect, c=CS(FXEL(id)); const lv=Math.max(1,Math.min(3,+o.effectLevel||2)), px=EPX[e]?EPX[e][lv-1]:0;
  if(!e) return !c||(!c.mk&&c.br==='0px'&&!GLOWRE.test(c.bs)&&c.bs.indexOf('0px 2px 6px')<0);
  if(!c) return false;
  if(e==='round') return c.br===px+'px';
  if(e==='circle') return c.br==='50%';
  if(e==='softEdge') return c.mk;
  if(e==='frame'){ const fw=typeof o.frameWidth==='number'&&o.frameWidth>0?o.frameWidth:px; const col=HEX6.test(o.frameColor||'')?RGB(o.frameColor):(o.frameColor?null:'rgb(255, 255, 255)'); return c.bw===fw+'px'&&(col===null||c.bc===col)&&c.bs.indexOf('0px 2px 6px')>=0; }
  if(e==='glow'){ if(c.bs.indexOf('0px 0px '+px+'px '+Math.round(px/2)+'px')<0) return false; if(HEX6.test(o.effectColor||'')) return c.bs.indexOf(RGBA(o.effectColor,'0.6'))>=0; return SLD||c.bs.indexOf('rgba(200, 85, 61, 0.6)')>=0; }
  return false; };
const SHOK=(id)=>{ const o=RAW(id); if(!o) return false; const e=o.effect, c=CS(SHEL(id)); if(!c) return false; const lv=Math.max(1,Math.min(3,+o.effectLevel||2)), px=EPX[e]?EPX[e][lv-1]:0;
  if(!e) return !c.mk&&c.f.indexOf('drop-shadow')<0&&!GLOWRE.test(c.bs);
  if(e==='softEdge') return c.mk;
  if(e==='glow'){ const hx=HEX6.test(o.effectColor||'')?o.effectColor:(SLD?null:'#C8553D');
    if(SLD) return c.bs.indexOf('0px 0px '+px+'px '+Math.round(px/2)+'px')>=0&&(!hx||c.bs.indexOf(RGBA(hx,'0.6'))>=0);
    return c.f.indexOf('drop-shadow')>=0&&c.f.indexOf(Math.round(px/2)+'px')>=0&&c.f.indexOf(RGB(hx))>=0; }
  return false; };
const BACKTO=async(id,j0)=>{ let k=0; while(J(RAW(id))!==j0&&k<16){ await UNDO(); k++; } return J(RAW(id))===j0; };
const BDR=()=>{ const h=HOST(); return !!h&&!!h.querySelector('[data-ns="bdash"]'); };
const SETW=async(v)=>{ const i=FWI(); if(!i) return false; i.value=v; i.dispatchEvent(new Event('change',{bubbles:true})); await w(450); await REF(); return true; };
const MTXT=()=>{ const m=q('.menu'); return m?m.textContent:''; };
const LAB=(el)=>{ const rw=el&&el.closest?el.closest('.row'):null; const l=rw?rw.querySelector('label'):null; return l?l.textContent.trim():null; };
"""
# 페이지 · 시트 공용 - 색 단추(data-ns-more) → 색 창(.menu.nx-color) 표준 견본 · '기본'(data-nc-none)
NSCOLOR = r"""const GB=(k)=>{ const h=HOST(); if(!h) return []; const s=k==='tone'?'.nx-tone button[data-ns="tone"][data-v]':k==='effect'?'.nx-fx button[data-ns="effect"][data-v]':'button[data-ns="'+k+'"][data-v]'; return [...h.querySelectorAll(s)]; };
const CBTN=(k)=>{ const h=HOST(); return h?h.querySelector('[data-ns-more="'+k+'"]'):null; };
const SETC=async(k,hex)=>{ const b=CBTN(k); if(!b||b.disabled) return 'no btn'; b.click(); await w(350); const d=q('.menu.nx-color'); if(!d) return 'no dlg';
  const c=[...d.querySelectorAll('button[data-nc]:not([data-nc-recent])')].find(x=>lc(x.dataset.nc)===lc(hex)); if(!c){ await closeAll(); return 'no color'; } c.click(); await w(500); await REF(); return true; };
const CLRC=async(k)=>{ const b=CBTN(k); if(!b||b.disabled) return 'no btn'; b.click(); await w(350); const d=q('.menu.nx-color'); const c=d&&d.querySelector('button[data-nc-none]'); if(!c){ await closeAll(); return 'no none'; } c.click(); await w(500); await REF(); return true; };
const FWI=()=>{ const h=HOST(); return h?h.querySelector('input[data-ns="frameWidth"]'):null; };
"""

# ---------------------------------------------------------------- 편집기별 도우미
SL = r"""await until(()=>window.NexaStudioLink&&NexaStudioLink.S&&NexaStudioLink.S.id==='zpt'&&NexaStudioLink.S.deck&&document.body.dataset.ready==='1'&&window.NexaCmd&&NexaCmd.ready(),15000);
const S=window.NexaStudioLink.S; const ID='zpt', SLD=true, HSEL='#tab-props';
const goS=async(n)=>{ if(S.cur!==n-1){ location.hash='#zpt/'+n; await until(()=>S.cur===n-1,6000); await w(500);} return S.cur===n-1; };
const E=(id)=>(S.deck.slides[S.cur].elements||[]).find(e=>e.id===id); const D=(id)=>q('#host .rs-el[data-id="'+id+'"]');
const esc=async()=>{ if(document.activeElement&&/^(INPUT|TEXTAREA|SELECT)$/.test(document.activeElement.tagName)) document.activeElement.blur(); if(S.mode!=='edit'){ KD('e',{},document); await w(150);} KD('Escape',{},document); await w(120); KD('Escape',{},document); await w(120); };
const base=async(n)=>{ await closeAll(); await goS(n); await esc(); blur(); await w(80); };
const saved=async()=>{ await until(()=>!S.dirty,10000); await w(300); return !S.dirty; };
const pickEls=async(ids)=>{ const c=(id,ctrl)=>{ const d=q('#tab-props .ellist [data-sel="'+id+'"]'); if(d) d.dispatchEvent(new MouseEvent('click',{bubbles:true,cancelable:true,ctrlKey:!!ctrl})); return !!d; }; let ok=c(ids[0]); await w(250); for(const id of ids.slice(1)){ ok=c(id,true)&&ok; await w(250);} await w(250); return ok; };
const HOST=()=>q('#tab-props'); const REF=async()=>{ await w(60); }; const RAW=(id)=>E(id);
const IDS=()=>(S.deck.slides[S.cur].elements||[]).map(e=>e.id);
const PICK=async(id)=>{ await base(1); const ok=await pickEls([id]); blur(); return ok&&S.sel===id; };
const UNDO=async()=>{ await closeAll(); q('#undoBtn').click(); await w(450); };
const GB=(k)=>{ const h=HOST(); return h?[...h.querySelectorAll('.seg[data-k="'+k+'"] button[data-v]')]:[]; };
const IMGEL=(id)=>D(id)?D(id).querySelector('img.rs-img'):null; const FXEL=(id)=>D(id)?D(id).querySelector('.rs-fx'):null; const SHEL=(id)=>D(id)?D(id).querySelector('.rs-box'):null;
const CSEL=(k)=>q('#tab-props select.colorSel[data-k="'+k+'"]'); const CBTN=(k)=>CSEL(k);
const SETC=async(k,hex)=>{ const s=CSEL(k); if(!s||s.disabled) return 'no select'; if(![...s.options].some(o=>o.value===hex)){ const o=document.createElement('option'); o.value=hex; o.textContent=hex+' (직접)'; s.appendChild(o); } s.value=hex; s.dispatchEvent(new Event('change',{bubbles:true})); await w(450); return true; };
const CLRC=async(k)=>{ const s=CSEL(k); if(!s||s.disabled) return 'no select'; s.value=''; s.dispatchEvent(new Event('change',{bubbles:true})); await w(450); return true; };
const FWI=()=>q('#tab-props input[data-k="frameWidth"]');
const CTX=async(id)=>{ await closeAll(); const el=D(id); if(!el) return false; const r=el.getBoundingClientRect(); el.dispatchEvent(new MouseEvent('contextmenu',{bubbles:true,cancelable:true,button:2,clientX:r.left+r.width/2,clientY:r.top+r.height/2})); await until(()=>q('.menu'),2000); await w(200); return !!q('.menu'); };
const SRVO=async(id)=>{ const d=await SRV(ID); return ((d.slides[0]||{}).elements||[]).find(e=>e.id===id)||null; };
const PRESAVE=async()=>{ blur(); };
"""
PG = r"""await until(()=>window.NexaPageEditor&&document.body.dataset.ready==='1'&&q('.pg-obj[data-id="G1"]')&&q('.pg-obj[data-id="R2"]'),20000); await w(600);
const PE=window.NexaPageEditor, S=PE.S, ID='zptpg', SLD=false, HSEL='#sp-props';
const OB=(id)=>(S.deck.objects||[]).find(o=>o.id===id); const OE=(id)=>q('.pg-obj[data-id="'+id+'"]');
const saved=async()=>{ await until(()=>!S.dirty,10000); await w(300); return !S.dirty; };
const sideProps=async()=>{ const SD=PE.side(); if(SD&&SD.tab()!=='props'){ SD.showTab('props'); await w(300);} return !!q('#sp-props'); };
const ctxO=async(id)=>{ await closeAll(); const el=OE(id); el.scrollIntoView({block:'center'}); await w(250); const r=el.getBoundingClientRect(); el.dispatchEvent(new MouseEvent('contextmenu',{bubbles:true,cancelable:true,button:2,clientX:r.left+2,clientY:r.top+2})); await until(()=>q('.menu'),2000); return !!q('.menu'); };
const pickO=async(id)=>{ await ctxO(id); await closeAll(); await sideProps(); await w(300); blur(); return S.obj===id; };
const HOST=()=>q('#sp-props'); const REF=async()=>{ await sideProps(); await w(100); }; const RAW=(id)=>OB(id);
const IDS=()=>(S.deck.objects||[]).map(o=>o.id);
const PICK=async(id)=>await pickO(id);
const UNDO=async()=>{ await closeAll(); PE.undo(); await w(500); await sideProps(); };
const IMGEL=(id)=>OE(id)?OE(id).querySelector('img'):null; const FXEL=IMGEL; const SHEL=(id)=>OE(id)?OE(id).firstElementChild:null;
const CTX=async(id)=>{ const ok=await ctxO(id); await w(200); return ok; };
const SRVO=async(id)=>((await SRV(ID)).objects||[]).find(o=>o.id===id)||null;
const PRESAVE=async()=>{ blur(); };
""" + NSCOLOR
SH = r"""await until(()=>window.NexaSheet&&NexaSheet.S&&NexaSheet.S.deck&&document.body.dataset.ready==='1'&&window.NexaSheetSide&&q('#draws .drw[data-did="G1"]')&&q('#draws .drw[data-did="R2"]'),15000); await w(400);
const N=NexaSheet, X=N.x, S=N.S, ID='zptsh', SLD=false, HSEL='#sp-props';
const dr=(id)=>q('#draws .drw[data-did="'+id+'"]'); const DW=(id)=>(X.sheet().drawings||[]).find(d=>d.id===id);
const side=async()=>{ document.body.classList.remove('noside'); NexaSheetSide.showTab('props'); await w(250); NexaSheetSide.renderProps(true); await w(250); return !!q('#sp-props'); };
const tab0=async()=>{ if(S.ti!==0){ X.switchTab(0); await w(600);} return S.ti===0; };
const pickD=async(ids)=>{ await closeAll(); await tab0(); X.drawPick(ids[0]); for(const id of ids.slice(1)) X.drawPick(id,true); await w(200); await side(); blur(); return J([...(S.drawSel||[])].sort())===J(ids.slice().sort()); };
const unsel=async()=>{ S.drawSel=null; X.markDrawings(); await w(200); };
const saved=async()=>{ await until(()=>!S.dirty,10000); await w(300); return !S.dirty; };
const HOST=()=>q('#sp-props'); const REF=async()=>{ await side(); }; const RAW=(id)=>DW(id);
const IDS=()=>(X.sheet().drawings||[]).map(d=>d.id);
const PICK=async(id)=>await pickD([id]);
const UNDO=async()=>{ await closeAll(); blur(); document.dispatchEvent(new KeyboardEvent('keydown',{key:'z',code:'KeyZ',ctrlKey:true,bubbles:true,cancelable:true})); await w(500); await side(); };
const IMGEL=(id)=>dr(id); const FXEL=IMGEL; const SHEL=(id)=>dr(id)?dr(id).querySelector('svg'):null;
const CTX=async(id)=>{ await closeAll(); await tab0(); const el=dr(id); if(!el) return false; el.scrollIntoView({block:'center',inline:'center'}); await w(250); const r=el.getBoundingClientRect(); el.dispatchEvent(new MouseEvent('contextmenu',{bubbles:true,cancelable:true,button:2,clientX:r.left+r.width/2,clientY:r.top+r.height/2})); await until(()=>q('.menu'),2000); await w(200); return !!q('.menu'); };
const SRVO=async(id)=>(((await SRV(ID)).sheets[0]||{}).drawings||[]).find(d=>d.id===id)||null;
const PRESAVE=async()=>{ await unsel(); };
""" + NSCOLOR
ED_PRE = {"slide": SL + FX, "page": PG + FX, "sheet": SH + FX}
ED_NAME = {"slide": "슬라이드", "page": "페이지", "sheet": "시트"}
ED_ID = {"slide": "zpt", "page": "zptpg", "sheet": "zptsh"}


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
TONE = r"""const j0=J(RAW('G1')); const TV=['','gray','blur','dim','sepia'], TT=['원본','흑백','흐리게','어둡게','세피아'];
const r={tv:GV('tone'), tt:GT('tone'), ta:GB('tone').map(b=>b.getAttribute('aria-label')), grp:GRP('tone'), on0:GON('tone'), pr0:GPR('tone'), t0:TONEOK('G1'), bad:[]};
for(const v of TV.slice(1)){ const ok=await CLK('tone',v); const f=FX('G1'), on=GON('tone'), pr=GPR('tone');
  if(!ok||f.tone!==v||f.effect!=='-'||J(on)!==J([v])||J(pr)!==J([v])||!TONEOK('G1')) r.bad.push({v,ok,f,on,pr,cs:CS(IMGEL('G1'))}); }
r.z=await CLK('tone',''); r.f=FX('G1'); r.on=GON('tone'); r.t1=TONEOK('G1'); r.cs=CS(IMGEL('G1')); r.back=await BACKTO('G1',j0);
await PICK('R1'); r.r1=GB('tone').length;
return (J(r.tv)===J(TV)&&J(r.tt)===J(TT)&&J(r.ta)===J(TT)&&r.grp==='그림 톤'&&J(r.on0)===J([''])&&J(r.pr0)===J([''])&&r.t0&&!r.bad.length&&r.z&&r.f.tone==='-'&&J(r.on)===J([''])&&r.t1&&r.back&&r.r1===0)||J(r);"""

EFFECT_IMG = r"""const j0=J(RAW('G1')); const EV=['','round','circle','softEdge','frame','glow'], ET=['없음','둥근 모서리','원 모양','부드러운 가장자리','액자(흰 테두리·그림자)','빛(글로우)'];
const r={ev:GV('effect'), et:GT('effect'), grp:GRP('effect'), on0:GON('effect'), l0:GB('effectLevel').length, f0:FXOK('G1'), bad:[]};
for(const e of EV.slice(1)){ const ok=await CLK('effect',e); const f=FX('G1'), on=GON('effect'), pr=GPR('effect'), ln=GB('effectLevel').length;
  if(!ok||f.effect!==e||f.tone!=='-'||J(on)!==J([e])||J(pr)!==J([e])||ln!==(LEV.includes(e)?3:0)||!FXOK('G1')) r.bad.push({e,ok,f,on,pr,ln,cs:CS(FXEL('G1'))}); }
r.z=await CLK('effect',''); r.f=FX('G1'); r.on=GON('effect'); r.f1=FXOK('G1'); r.back=await BACKTO('G1',j0);
return (J(r.ev)===J(EV)&&J(r.et)===J(ET)&&r.grp==='효과'&&J(r.on0)===J([''])&&r.l0===0&&r.f0&&!r.bad.length&&r.z&&r.f.effect==='-'&&J(r.on)===J([''])&&r.f1&&r.back)||J(r);"""

EFFECT_SHAPE = r"""const j0=J(RAW('R1')); const r={ev:GV('effect'), et:GT('effect'), on0:GON('effect'), s0:SHOK('R1'), bad:[]};
for(const e of ['glow','softEdge']){ const ok=await CLK('effect',e); const f=FX('R1'), on=GON('effect'), ln=GB('effectLevel').length;
  if(!ok||f.effect!==e||J(on)!==J([e])||ln!==3||!SHOK('R1')) r.bad.push({e,ok,f,on,ln,cs:CS(SHEL('R1'))}); }
r.l3=await CLK('effectLevel','3'); r.fl=FX('R1'); r.sl=SHOK('R1');
r.g=await CLK('effect','glow'); r.fg=FX('R1'); r.sg=SHOK('R1'); r.cg=CS(SHEL('R1')); r.cb=!!CBTN('effectColor'); r.fb=!!CBTN('frameColor'); r.fw=!!FWI();
r.z=await CLK('effect',''); r.f=FX('R1'); r.s1=SHOK('R1'); r.back=await BACKTO('R1',j0);
await PICK('R2'); r.r2=[GON('effect'),GON('effectLevel')]; r.s2=SHOK('R2');
return (J(r.ev)===J(['','glow','softEdge'])&&J(r.et)===J(['없음','빛','부드러운 가장자리'])&&J(r.on0)===J([''])&&r.s0&&!r.bad.length&&r.l3&&r.fl.effectLevel===3&&r.sl
 &&r.g&&r.fg.effect==='glow'&&r.fg.effectLevel===3&&r.sg&&r.cb&&!r.fb&&!r.fw&&r.z&&r.f.effect==='-'&&r.f.effectLevel==='-'&&r.f.effectColor==='-'&&r.s1&&r.back&&J(r.r2)===J([['glow'],['1']])&&r.s2)||J(r);"""

LEVELS = r"""const j0=J(RAW('G1')); const r={bad:[]}; r.a=await CLK('effect','round'); r.on0=GON('effectLevel'); r.lt=GB('effectLevel').map(b=>b.textContent.trim()); r.ltt=GT('effectLevel'); r.pr0=GPR('effectLevel');
for(const v of ['1','3','2']){ const ok=await CLK('effectLevel',v); const f=FX('G1'), on=GON('effectLevel'), pr=GPR('effectLevel'); if(!ok||f.effectLevel!==+v||J(on)!==J([v])||J(pr)!==J([v])||!FXOK('G1')) r.bad.push({v,ok,f,on,pr,cs:CS(FXEL('G1'))}); }
r.b=await CLK('effectLevel','3'); r.c=await CLK('effect','softEdge'); r.fs=FX('G1'); r.ons=GON('effectLevel'); r.ss=FXOK('G1');
r.d=await CLK('effect','glow'); r.fg=FX('G1'); r.sg=FXOK('G1');
r.e=await CLK('effect','circle'); r.fc=FX('G1'); r.lc=GB('effectLevel').length; r.sc=FXOK('G1');
r.back=await BACKTO('G1',j0);
return (r.a&&J(r.on0)===J(['2'])&&J(r.pr0)===J(['2'])&&J(r.lt)===J(['약','중','강'])&&J(r.ltt)===J(['효과 세기 · 약','효과 세기 · 중','효과 세기 · 강'])&&!r.bad.length&&r.b&&r.c&&r.fs.effect==='softEdge'&&r.fs.effectLevel===3&&J(r.ons)===J(['3'])&&r.ss
 &&r.d&&r.fg.effectLevel===3&&r.sg&&r.e&&r.fc.effect==='circle'&&r.fc.effectLevel==='-'&&r.lc===0&&r.sc&&r.back)||J(r);"""

GLOW = r"""const j0=J(RAW('G1')); const r={}; r.a=await CLK('effect','glow'); r.cb=!!CBTN('effectColor'); r.ct=SLD?'-':(CBTN('effectColor')||{}).title; r.fb=!!CBTN('frameColor'); r.s0=FXOK('G1'); r.cs0=CS(FXEL('G1'));
r.b=await SETC('effectColor','#C00000'); r.f1=FX('G1'); r.s1=FXOK('G1'); r.cs1=CS(FXEL('G1'));
r.l=await CLK('effectLevel','1'); r.f2=FX('G1'); r.s2=FXOK('G1');
r.c=await CLRC('effectColor'); r.f3=FX('G1'); r.s3=FXOK('G1');
r.d=await SETC('effectColor','#C00000'); r.e=await CLK('effect','round'); r.f4=FX('G1');
r.back=await BACKTO('G1',j0);
return (r.a&&r.cb&&(SLD||r.ct==='빛 색 고르기')&&!r.fb&&r.s0&&(SLD||r.cs0.bs.indexOf('rgba(200, 85, 61, 0.6) 0px 0px 16px 8px')>=0)
 &&r.b===true&&lc(r.f1.effectColor)==='#c00000'&&r.s1&&r.cs1.bs.indexOf('rgba(192, 0, 0, 0.6)')>=0&&r.l&&r.f2.effectLevel===1&&lc(r.f2.effectColor)==='#c00000'&&r.s2
 &&r.c===true&&r.f3.effectColor==='-'&&r.s3&&r.d===true&&r.e&&r.f4.effect==='round'&&r.f4.effectColor==='-'&&r.back)||J(r);"""

FRAME = r"""const j0=J(RAW('G1')); const r={}; r.a=await CLK('effect','frame'); r.cb=!!CBTN('frameColor'); r.ec=!!CBTN('effectColor'); const fi=FWI(); r.fi=fi?[fi.value,fi.placeholder,fi.min,fi.max,fi.step]:null; r.ft=SLD?'-':(CBTN('frameColor')||{}).title;
r.lab=SLD?[LAB(CSEL('frameColor')),LAB(FWI())]:'-'; r.s0=FXOK('G1'); r.cs0=CS(FXEL('G1'));
r.b=await SETC('frameColor','#C00000'); r.f1=FX('G1'); r.s1=FXOK('G1'); r.cs1=CS(FXEL('G1'));
r.c=await SETW('3'); r.f2=FX('G1'); r.s2=FXOK('G1'); r.cs2=CS(FXEL('G1')); r.fv=FWI()?FWI().value:null;
r.d=await CLK('effectLevel','3'); r.cs3=CS(FXEL('G1'));
r.e=await SETW(''); r.f4=FX('G1'); r.cs4=CS(FXEL('G1')); r.s4=FXOK('G1');
r.g=await SETW('4.5'); r.f5=FX('G1'); r.h=await CLK('effect','glow'); r.f6=FX('G1');
r.back=await BACKTO('G1',j0);
return (r.a&&r.cb&&!r.ec&&!!r.fi&&r.fi[0]===''&&r.fi[1]==='수준 기본'&&J(r.fi.slice(2))===J(['0.75','30','0.25'])&&(SLD||r.ft==='액자 색 고르기')&&(!SLD||J(r.lab)===J(['액자 색','액자 굵기(pt)']))&&r.s0&&r.cs0.bw==='6px'&&r.cs0.bc==='rgb(255, 255, 255)'
 &&r.b===true&&lc(r.f1.frameColor)==='#c00000'&&r.s1&&r.cs1.bc==='rgb(192, 0, 0)'&&r.c&&r.f2.frameWidth===4&&r.s2&&r.cs2.bw==='4px'&&r.fv==='3'&&r.d&&r.cs3.bw==='4px'
 &&r.e&&r.f4.frameWidth==='-'&&r.cs4.bw==='10px'&&r.s4&&r.g&&r.f5.frameWidth===6&&r.h&&r.f6.effect==='glow'&&r.f6.frameColor==='-'&&r.f6.frameWidth==='-'&&r.back)||J(r);"""

BORDER = r"""const j0=J(RAW('GB1')); const r={bd0:BDR(), cs0:CS(FXEL('GB1'))};
r.a=await CLK('effect','frame'); r.bd1=BDR(); r.cs1=CS(FXEL('GB1')); r.keep=!!RAW('GB1').border;
r.b=await CLK('effect','round'); r.bd2=BDR(); r.cs2=CS(FXEL('GB1'));
r.back=await BACKTO('GB1',j0); r.bd3=BDR();
return (r.bd0&&!!r.cs0&&r.cs0.bc==='rgb(31, 78, 121)'&&r.a&&!r.bd1&&r.cs1.bc==='rgb(255, 255, 255)'&&r.cs1.bw==='6px'&&r.keep&&r.b&&r.bd2&&r.cs2.bc==='rgb(31, 78, 121)'&&r.cs2.br==='16px'&&r.back&&r.bd3)||J(r);"""

BORDER_MENU = r"""const r={}; r.p0=await PICK('GB1'); r.m0=await CTX('GB1'); r.t0=MTXT(); await closeAll(); r.p=await PICK('GB1'); const j0=J(RAW('GB1'));
r.a=await CLK('effect','frame'); r.m1=await CTX('GB1'); r.t1=MTXT(); await closeAll(); r.back=await BACKTO('GB1',j0);
return (r.p0&&r.m0&&r.t0.indexOf('테두리 실선')>=0&&r.p&&r.a&&r.m1&&r.t1.indexOf('테두리 실선')<0&&r.t1.indexOf('테두리 없음')<0&&(r.t1.indexOf('복사')>=0||r.t1.indexOf('복제')>=0)&&r.back)||J({m0:r.m0,t0:r.t0.slice(0,300),p:r.p,a:r.a,m1:r.m1,t1:r.t1.slice(0,300),back:r.back});"""

NONE = r"""const j0=J(RAW('G1')); const r={}; const gone=(f)=>['effect','effectLevel','effectColor','frameColor','frameWidth'].every(k=>f[k]==='-');
r.t=await CLK('tone','dim'); r.a=await CLK('effect','frame'); r.b=await CLK('effectLevel','3'); r.c=await SETC('frameColor','#C00000'); r.d=await SETW('3'); r.f1=FX('G1');
r.e=await CLK('effect',''); r.f2=FX('G1'); r.on=GON('effect'); r.lv=GB('effectLevel').length; r.s2=[TONEOK('G1'),FXOK('G1')];
r.g=await CLK('effect','glow'); r.h=await SETC('effectColor','#C00000'); r.f3=FX('G1'); r.i=await CLK('effect',''); r.f4=FX('G1'); r.s4=[TONEOK('G1'),FXOK('G1')];
r.back=await BACKTO('G1',j0);
return (r.t&&r.a&&r.b&&r.c===true&&r.d&&r.f1.effect==='frame'&&r.f1.effectLevel===3&&lc(r.f1.frameColor)==='#c00000'&&r.f1.frameWidth===4
 &&r.e&&r.f2.effect==='-'&&gone(r.f2)&&r.f2.tone==='dim'&&J(r.on)===J([''])&&r.lv===0&&r.s2.every(Boolean)
 &&r.g&&r.h===true&&lc(r.f3.effectColor)==='#c00000'&&r.i&&r.f4.effect==='-'&&gone(r.f4)&&r.f4.tone==='dim'&&r.s4.every(Boolean)&&r.back)||J(r);"""

LOCKED_PRE = r"""const ok=await PICK('GL'); return (ok&&RAW('GL').locked===true)||J({ok, lk:RAW('GL')&&RAW('GL').locked});"""
LOCKED = r"""const m0=J(RAW('GL')); const cb=CBTN('effectColor');
const r={td:GDIS('tone'), ed:GDIS('effect'), ld:GDIS('effectLevel'), ton:GON('tone'), eon:GON('effect'), lon:GON('effectLevel'), cb:cb?cb.disabled:null, cmd:[CMDL('picTone'),CMDL('objEffect')], s:[TONEOK('GL'),FXOK('GL')]};
const b=GB('tone').find(x=>x.dataset.v==='gray'); if(b) b.click(); await w(400); const b2=GB('effect').find(x=>x.dataset.v===''); if(b2) b2.click(); await w(400); const b3=GB('effectLevel').find(x=>x.dataset.v==='3'); if(b3) b3.click(); await w(400); r.same=J(RAW('GL'))===m0;
return (r.td.length===5&&r.td.every(Boolean)&&r.ed.length===6&&r.ed.every(Boolean)&&r.ld.length===3&&r.ld.every(Boolean)&&J(r.ton)===J(['sepia'])&&J(r.eon)===J(['glow'])&&J(r.lon)===J(['1'])&&r.cb===true
 &&J(r.cmd)===J(['off','off'])&&r.s.every(Boolean)&&r.same)||J(r);"""

COPY_PRE = r"""const ok=await PICK('GC'); window.__ids0=J(IDS()); return ok||J({ok});"""
COPY = r"""const ids0=JSON.parse(window.__ids0); blur(); const f0=FX('GC'); const dt=new DataTransfer(); CE('copy',dt,document.body); await w(500); CE('paste',dt,document.body); await w(900);
const nw=IDS().filter(i=>!ids0.includes(i)); const r={nw, f:nw.length?FX(nw[0]):null, f0}; r.s=nw.length?[TONEOK(nw[0]),FXOK(nw[0])]:[false];
await UNDO(); r.back=J(IDS())===J(ids0);
await PICK('R2'); const ids1=IDS(); const g0=FX('R2'); blur(); const dt2=new DataTransfer(); CE('copy',dt2,document.body); await w(500); CE('paste',dt2,document.body); await w(900);
const nw2=IDS().filter(i=>!ids1.includes(i)); r.nw2=nw2; r.g=nw2.length?FX(nw2[0]):null; r.g0=g0; r.sg=nw2.length?SHOK(nw2[0]):false; await UNDO(); r.back2=J(IDS())===J(ids1);
return (nw.length===1&&J(r.f)===J(f0)&&f0.tone==='gray'&&f0.effect==='frame'&&f0.frameWidth===8&&r.s.every(Boolean)&&r.back&&nw2.length===1&&J(r.g)===J(g0)&&g0.effect==='glow'&&lc(g0.effectColor)==='#2e8b57'&&r.sg&&r.back2)||J(r);"""

CMDF = r"""await until(()=>pal(),2000); await w(300); const L=palLabs(); const r={L:L.slice(0,8), labs:[CMDLAB('picTone'),CMDLAB('objEffect')], l1:[CMDL('picTone'),CMDL('objEffect')]}; await closeAll();
await PICK('G1'); r.run1=CMDRUN('picTone'); await w(600); r.f1=FOC(HSEL+' .nx-tone button'); blur();
await PICK('G1'); r.run2=CMDRUN('objEffect'); await w(600); r.f2=FOC(HSEL+' .nx-fx button'); blur();
await PICK('R1'); r.r1=[CMDL('picTone'),CMDL('objEffect')]; r.run3=CMDRUN('objEffect'); await w(600); r.f3=FOC(HSEL+' .nx-fx button'); blur();
await PICK('GL'); r.gl=[CMDL('picTone'),CMDL('objEffect')];
return (L.includes('그림 톤…')&&J(r.labs)===J(['그림 톤…','효과…'])&&J(r.l1)===J(['on','on'])&&r.run1&&r.f1&&r.run2&&r.f2&&J(r.r1)===J(['off','on'])&&r.run3&&r.f3&&J(r.gl)===J(['off','off']))||J(r);"""

UNDO1 = r"""const j0=J(RAW('G1')); const r={}; r.a=await CLK('tone','blur'); r.b=await CLK('effect','softEdge'); r.c=await CLK('effectLevel','1'); r.m=FX('G1');
await UNDO(); r.u1=FX('G1'); await UNDO(); r.u2=FX('G1'); await UNDO(); r.u3=J(RAW('G1'))===j0; r.s=[TONEOK('G1'),FXOK('G1')];
return (r.a&&r.b&&r.c&&r.m.tone==='blur'&&r.m.effect==='softEdge'&&r.m.effectLevel===1&&r.u1.tone==='blur'&&r.u1.effect==='softEdge'&&r.u1.effectLevel==='-'&&r.u2.tone==='blur'&&r.u2.effect==='-'&&r.u3&&r.s.every(Boolean))||J(r);"""

SAVE = r"""const r={}; r.a=await CLK('tone','sepia'); r.b=await CLK('effect','glow'); r.c=await CLK('effectLevel','3'); r.d=await SETC('effectColor','#C00000');
r.e=await PICK('R1'); r.f=await CLK('effect','softEdge'); r.g=await CLK('effectLevel','1');
await PRESAVE(); await saved(); const o=await SRVO('G1'), p=await SRVO('R1'); r.srv=FXO(o); r.srvR=FXO(p); r.dirty=S.dirty;
return (r.a&&r.b&&r.c&&r.d===true&&r.e&&r.f&&r.g&&!!r.srv&&r.srv.tone==='sepia'&&r.srv.effect==='glow'&&r.srv.effectLevel===3&&lc(r.srv.effectColor)==='#c00000'&&r.srv.frameColor==='-'
 &&!!r.srvR&&r.srvR.effect==='softEdge'&&r.srvR.effectLevel===1&&!r.dirty)||J(r);"""

RELOAD = r"""const r={f:FX('G1'), ton:GON('tone'), eon:GON('effect'), lon:GON('effectLevel'), s:[TONEOK('G1'),FXOK('G1')], cs:CS(FXEL('G1')), fr:FX('R1'), sr:SHOK('R1'), gc:FX('GC'), gl:FX('GL'), sgc:FXOK('GC')};
return (r.f.tone==='sepia'&&r.f.effect==='glow'&&r.f.effectLevel===3&&lc(r.f.effectColor)==='#c00000'&&J(r.ton)===J(['sepia'])&&J(r.eon)===J(['glow'])&&J(r.lon)===J(['3'])&&r.s.every(Boolean)
 &&!!r.cs&&r.cs.bs.indexOf('rgba(192, 0, 0, 0.6) 0px 0px 24px 12px')>=0&&r.fr.effect==='softEdge'&&r.fr.effectLevel===1&&r.sr&&r.gc.effect==='frame'&&r.gc.tone==='gray'&&r.gc.frameWidth===8&&r.sgc&&r.gl.tone==='sepia')||J(r);"""

EN = r"""const eff=await until(()=>window.I18N&&I18N.effective&&I18N.effective()==='en',5000); const HG=(s)=>/[가-힣]/.test(s||'');
const TE=['Original','Grayscale','Blur','Darken','Sepia'], EE=['None','Rounded corners','Circle','Soft edges','Frame (white border · shadow)','Glow'];
const r={eff:!!eff, ok:await PICK('G1')}; await w(700); const j0=J(RAW('G1'));
r.tt=GT('tone'); r.ta=GB('tone').map(b=>b.getAttribute('aria-label')); r.et=GT('effect'); r.ea=GB('effect').map(b=>b.getAttribute('aria-label')); r.gr=[GRP('tone'),GRP('effect')];
r.a=await CLK('effect','glow'); await w(400); r.lt=GB('effectLevel').map(b=>b.textContent.trim()); r.ltt=GT('effectLevel'); r.ct=SLD?'-':(CBTN('effectColor')||{}).title;
r.b=await CLK('effect','frame'); await w(400); r.ft=SLD?'-':(CBTN('frameColor')||{}).title; const fi=FWI(); r.fi=fi?[fi.title,fi.placeholder]:null; r.lab=SLD?[LAB(CSEL('frameColor')),LAB(FWI())]:[];
r.back=await BACKTO('G1',j0); await PICK('R1'); await w(500); r.rt=GT('effect');
r.cmd=[I18N.t('그림 톤…'),I18N.t('효과…'),I18N.t('그림(잠기지 않은 것)을 고른 뒤 쓸 수 있습니다')];
r.hg=[...r.tt,...r.ta,...r.et,...r.ea,...r.gr,...r.lt,...r.ltt,...r.lab,...r.rt,...r.cmd,...(r.fi||[]),...(SLD?[]:[r.ct,r.ft])].filter(HG);
const FWT='Frame width (pt) - empty = by level (low 2.25 · medium 4.5 · high 7.5)';
if(!SLD){ const TK=['원본','흑백','흐리게','어둡게','세피아'], EK=['없음','둥근 모서리','원 모양','부드러운 가장자리','액자(흰 테두리·그림자)','빛(글로우)'];
 r.scoped=!!I18N.scoped; r.dict=[I18N.t('원 모양'),I18N.t('효과 세기 · 약'),I18N.t('빛 색 고르기'),I18N.t('액자 색 고르기'),I18N.t('수준 기본')];
 return (r.eff&&r.ok&&r.scoped&&J(r.tt)===J(TK)&&J(r.ta)===J(TK)&&J(r.et)===J(EK)&&J(r.ea)===J(EK)&&J(r.gr)===J(['그림 톤','효과'])&&J(r.lt)===J(['약','중','강'])&&r.back&&J(r.rt)===J(['없음','빛','부드러운 가장자리'])
  &&J(r.dict)===J(['Circle','Effect strength · Low','Choose glow color','Choose frame color','Level default'])&&J(r.cmd)===J(['Picture tone…','Effects…','Select a picture (not locked) first']))||J(r); }
return (r.eff&&r.ok&&J(r.tt)===J(TE)&&J(r.ta)===J(TE)&&J(r.et)===J(EE)&&J(r.ea)===J(EE)&&J(r.gr)===J(['Picture tone','Effect'])&&J(r.lt)===J(['Low','Mid','High'])&&J(r.ltt)===J(['Effect strength · Low','Effect strength · Mid','Effect strength · High'])&&(!SLD||J(r.lab)===J(['Frame color','Frame width (pt)']))
 &&(SLD||(r.ct==='Choose glow color'&&r.ft==='Choose frame color'))&&!!r.fi&&(SLD||r.fi[0]===FWT)&&r.fi[1]==='Level default'&&r.back&&J(r.rt)===J(['None','Glow','Soft edges'])
 &&J(r.cmd)===J(['Picture tone…','Effects…','Select a picture (not locked) first'])&&!r.hg.length)||J(r);"""

NOTE_NONE = {
    "slide": "슬라이드 = effect · effectLevel · effectColor · frameColor · frameWidth 다섯 삭제(setProp → 공용 NexaShape.setFx - b5738a0)",
    "page": "페이지 = effect · effectLevel · effectColor · frameColor · frameWidth 다섯 삭제(NexaShape.apply → setFx)",
    "sheet": "시트 = 효과 필드 다섯 삭제(NexaShape.apply → setFx)",
}


def ed_steps(a):
    sw = "슬라이드 = 고르기 칸(select.colorSel)에 #C00000 을 넣고 change" if a == "slide" else "색… 단추 [data-ns-more] → 색 창 표준 견본 #c00000 / '기본'(data-nc-none)"
    gsel = ".seg[data-k=tone|effect|effectLevel] button[data-v]" if a == "slide" else ".nx-tone button[data-ns=tone] · .nx-fx button[data-ns=effect] · button[data-ns=effectLevel]"
    fx_img = (".rs-fx" if a == "slide" else ("img(상자)" if a == "page" else "img.drw"))
    sh_el = ".rs-box(box-shadow · 마스크)" if a == "slide" else "svg(drop-shadow 둘 · 마스크)"
    fw_in = "input[data-k=frameWidth][data-lwpt]" if a == "slide" else "input[data-ns=frameWidth]"
    clean = ("빛 색 '(없음)' = effectColor 키 삭제(b5738a0)" if a == "slide" else "기본 = effectColor 키 삭제") + " · 둥근 모서리로 바꾸면 빛 색 삭제"
    return [
        step(a, f"① G1 톤 단추 5({gsel}) - 값 '' · gray · blur · dim · sepia · 풍선말 · aria-label 원본 · 흑백 · 흐리게 · 어둡게 · 세피아 · 묶음 aria-label '그림 톤' · 처음 켜짐 원본 → "
                f"하나씩 → tone · 켜짐 하나(.on + aria-pressed) · 화면 그림 CSS filter → 원본 = tone 키 삭제 · filter 없음 · 실행 취소로 처음 JSON / 닫힌 도형 R1 에는 톤 칸 없음",
             TONE, pre=P_("G1")),
        step(a, f"②-1 G1 그림 효과 단추 6 - 없음 · 둥근 모서리 · 원(풍선말 '원 모양') · 부드러운 가장자리 · 액자(흰 테두리·그림자) · 빛(글로우) · 묶음 '효과' → 하나씩 → effect · 켜짐 · 세기 칸(원 · 없음 = 없음) · "
                f"화면 {fx_img}: border-radius 16px · 50% · mask-image · border 6px 흰색 + 그림자 0 2px 6px · box-shadow 0 0 16px 8px" + ("" if a == "slide" else " #C8553D 60%") + " → 없음 → 키 삭제",
             EFFECT_IMG, pre=P_("G1")),
        step(a, f"②-2 닫힌 도형 R1 효과 단추 3(없음 · 빛 · 부드러운 가장자리) → effect · 세기 칸 · 화면 {sh_el} → 강 → effectLevel 3 · 다시 빛 → 빛 색 칸 있음(액자 칸 없음) → 없음 → effect 삭제"
                + " · effectLevel · effectColor 도 삭제" + " / R2(빛 · 약 · #2e8b57) 켜짐 · 화면",
             EFFECT_SHAPE, pre=P_("R1")),
        step(a, "③ G1 둥근 모서리 → 세기 칸 약 · 중 · 강(풍선말 '효과 세기 · 약|중|강' · 처음 켜짐 중 · .on + aria-pressed) → 약 · 강 · 중 → effectLevel 1 · 3 · 2 · border-radius 8 · 32 · 16px → 강 → 부드러운 가장자리(세기 3 남음 · 마스크 24px) → 빛(세기 3 · 24px 12px) → 원 → 세기 칸 없음 · "
                + "effectLevel 삭제" + " · 50%",
             LEVELS, pre=P_("G1")),
        step(a, f"④ G1 빛 → 빛 색 칸({'select.colorSel[data-k=effectColor]' if a == 'slide' else '[data-ns-more=effectColor] title 빛 색 고르기'}) · 액자 칸 없음 · 화면 기본 색 → {sw} → effectColor #c00000 · 화면 rgba(192, 0, 0, 0.6) → 약 → 8px 4px 그 색 → {clean}",
             GLOW, pre=P_("G1")),
        step(a, f"⑤ G1 액자 → 액자 색 칸 · 굵기 칸" + ("(이름 '액자 색' · '액자 굵기(pt)')" if a == "slide" else "") + f"({fw_in} · 비움 · placeholder 수준 기본 · 0.75~30 · 0.25) · 빛 색 칸 없음 · 화면 border 6px 흰색 → 액자 색 #c00000 → frameColor · border 색 → 굵기 3(pt) → frameWidth 4(px) · border 4px · 칸 3 → "
                "강(굵기 그대로 4px) → 비움 → frameWidth 삭제 · 수준 강 10px → 4.5pt = 6px → 빛으로 바꾸면 액자 색 · 굵기 삭제",
             FRAME, pre=P_("G1")),
        step(a, "⑥-1 GB1(테두리 #1F4E79 2pt) - 테두리 칸(bdash) 있음 · 화면 테두리 색 → 액자 → 테두리 칸 없음 · 화면 = 흰 액자 6px(border 필드는 남음) → 둥근 모서리 → 테두리 칸 · 색 돌아옴 · 16px",
             BORDER, pre=P_("GB1")),
        step(a, "⑥-2 GB1 오른쪽 클릭 메뉴 '테두리 실선' 있음 → 액자 → 메뉴에 '테두리 없음 · 실선' 항목 없음(액자가 이긴다) · 실행 취소",
             BORDER_MENU, pre=r"""return true;"""),
        step(a, f"⑦ G1 어둡게 + 액자 · 강 · 액자 색 · 굵기 3pt → 효과 없음 → {NOTE_NONE[a]} · tone dim 남음 · 켜짐 없음 · 세기 칸 없음 → 빛 + 빛 색 → 없음 → 같음 → 실행 취소로 처음 JSON",
             NONE, pre=P_("G1")),
        step(a, "⑧ 잠긴 GL(세피아 · 빛 약) → 톤 5 · 효과 6 · 세기 3 단추 · 빛 색 칸 모두 disabled · 켜짐 표시 남음 · 눌러도 GL 그대로 · 기능 찾기 picTone · objEffect 꺼짐 · 화면 톤 · 효과 그대로",
             LOCKED, pre=LOCKED_PRE),
        step(a, "⑨ GC(흑백 · 액자 강 · 액자 색 #2e8b57 · 8px) 복사 → 붙여넣기(합성 ClipboardEvent) → 새 개체 하나 · 톤 · 효과 필드 같음 · 화면 같음 → 실행 취소 / R2(빛 · 약 · #2e8b57) 도 같음",
             COPY, pre=COPY_PRE),
        step(a, "⑩ G1 고른 채 실제 Alt+Q '그림 톤' → '그림 톤…' 보임 · id picTone '그림 톤…' · objEffect '효과…' 둘 다 켜짐 → picTone 실행 → .nx-tone 단추에 초점 · objEffect → .nx-fx 단추에 초점 / "
                "닫힌 도형 R1 = objEffect 만 켜짐(실행 → 초점) · 잠긴 GL = 둘 다 꺼짐",
             CMDF, pre=P_("G1"), cdp=PAL_TONE),
        step(a, "⑫-1 G1 흐리게 → 부드러운 가장자리 → 약 → 실행 취소 한 번 = 세기만 · 두 번 = 효과 · 세 번 = 처음 JSON",
             UNDO1, pre=P_("G1")),
        step(a, f"⑫-2 G1 세피아 · 빛 · 강 · 빛 색 #c00000 · R1 부드러운 가장자리 · 약 → 저장 → /api/deck/{ED_ID[a]} 같음 · dirty 없음",
             SAVE, pre=P_("G1")),
    ]


def ed_reload(a):
    s = [step(a, "⑫-3 다시 열기 → G1 톤 · 효과 · 세기 · 빛 색 그대로 · 켜짐(세피아 · 빛 · 강) · 화면 sepia(0.8) · box-shadow 0 0 24px 12px rgba(192, 0, 0, 0.6) · R1 부드러운 가장자리 약 · GC · GL 그대로",
              RELOAD, pre=P_("G1"))]
    if a == "sheet":
        s.append(step(a, "  (정리) 도형 고름 풂", r"""await unsel(); await closeAll(); return true;"""))
    return s


def ed_en(a):
    extra = " · 액자 칸 이름 Frame color · Frame width (pt)" if a == "slide" else " · 빛 색 단추 'Choose glow color' · 액자 색 'Choose frame color' · 굵기 칸 title 'Frame width (pt) - …'"
    if a != "slide":
        s = [step(a, "⑪ 영어(?lang=en) G1 - 속성 패널은 번역 범위 밖(PG-172 data-i18n-scope)이라 톤 · 효과 · 세기 단추 글 · 풍선말 · 묶음 이름 한국어 그대로 · R1 없음 · 빛 · 부드러운 가장자리 / "
                     "사전 I18N.t 원 모양 = Circle · 효과 세기 · 약 · 빛 색 고르기 · 액자 색 고르기 · 수준 기본 영어 · 기능 찾기 그림 톤… = Picture tone… · 효과… = Effects… → 실행 취소로 처음 JSON",
                  EN, pre=r"""return true;""")]
        if a == "sheet":
            s.append(step(a, "  (정리) 도형 고름 풂", r"""await unsel(); await closeAll(); return true;"""))
        return s
    s = [step(a, "⑪ 영어(?lang=en) G1 - 톤 풍선말 · aria-label Original · Grayscale · Blur · Darken · Sepia · 효과 None · Rounded corners · Circle(풍선말 '원 모양' - 도형 이름 '원' = Ellipse 와 구별) · Soft edges · "
                 f"Frame (white border · shadow) · Glow · 묶음 Picture tone · Effect · 세기 Low · Mid · High(풍선말 Effect strength · Low|Mid|High){extra} · placeholder 'Level default' · R1 None · Glow · Soft edges · "
                 "I18N.t 그림 톤… = Picture tone… · 효과… = Effects… · 한글 없음 → 실행 취소로 처음 JSON",
              EN, pre=r"""return true;""")]
    if a == "sheet":
        s.append(step(a, "  (정리) 도형 고름 풂", r"""await unsel(); await closeAll(); return true;"""))
    return s


# ---------------------------------------------------------------- 준비 · 정리(허브 = 슬라이드 편집기 tbltest)
MKPG = r"""const mkPage=async()=>{ const tp=await (await fetch('/api/deck/zzcmpage',{cache:'no-store'})).json(); delete tp.version; const pg={...(tp.page||{}),header:{blocks:[]},footer:{blocks:[]},number:{show:false,pos:'footer-center'},first:null}; delete pg.even;
 const d={...tp,id:'zptpg',title:'그림 톤 · 효과 시험 페이지',blocks:__PB__,objects:__PO__,page:pg}; delete d.comments; return d; };
const putD=async(id,d)=>(await fetch('/api/deck/'+id+'?force=1',{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)})).status;
""".replace("__PB__", json.dumps(PBLOCKS, ensure_ascii=False)).replace("__PO__", json.dumps(POBJS, ensure_ascii=False))
MAKE = MKPG + r"""if(sessionStorage.getItem('zpt-lang')===null) sessionStorage.setItem('zpt-lang',J(localStorage.getItem('nexa-lang')));
const gone=LSCLR(); const r={gone, a:await putD('zpt',__SD__), b:await putD('zptpg',await mkPage()), c:await putD('zptsh',__HD__)};
const pg=await SRV('zptpg'), sh=await SRV('zptsh'); r.kept=[FXO(((pg.objects||[]).find(o=>o.id==='GC'))), FXO((((sh.sheets||[])[0]||{}).drawings||[]).find(d=>d.id==='GC'))];
const want=J({tone:'gray',effect:'frame',effectLevel:3,effectColor:'-',frameColor:'#2e8b57',frameWidth:8});
return (r.a===200&&r.b===200&&r.c===200&&!LSLEFT().length&&sessionStorage.getItem('zpt-lang')!==null&&r.kept.every(k=>J(k)===want))||J(r);""".replace(
    "__SD__", json.dumps(SLIDE, ensure_ascii=False)).replace("__HD__", json.dumps(SHEETD, ensure_ascii=False))
CLEAN = r"""const v=JSON.parse(sessionStorage.getItem('zpt-lang')||'null'); if(v===null) localStorage.removeItem('nexa-lang'); else localStorage.setItem('nexa-lang',v); sessionStorage.removeItem('zpt-lang');
const del=async(id)=>{ const r=await fetch('/api/decks',{method:'POST',headers:{'Content-Type':'application/json'},body:J({action:'delete',id})}); let j=null; try{ j=await r.json(); }catch(e){} return !!(j&&j.ok); };
const r={del:[await del('zpt'), await del('zptpg'), await del('zptsh')]}; r.gone=LSCLR(); r.lang=localStorage.getItem('nexa-lang'); r.ss=sessionStorage.getItem('zpt-lang');
const lst=await (await fetch('/api/decks',{cache:'no-store'})).text(); r.left=['zpt','zptpg','zptsh'].filter(id=>lst.includes('"'+id+'"')); r.ls=LSLEFT();
return (r.del.every(Boolean)&&!r.left.length&&!r.ls.length&&r.ss===null&&r.lang===v)||J(r);"""

URL = {"slide": lambda qs: f"/studio/?{qs}#zpt/1", "page": lambda qs: f"/studio/page.html?deck=zptpg&{qs}", "sheet": lambda qs: f"/studio/sheet.html?deck=zptsh&{qs}"}


def build():
    pages = [{"url": "/studio/#tbltest/1", "wait": 2500, "steps": [bare("준비 - localStorage nexa-sizelock:* · nexa-alignTo:* · nexa-guides 지우기 · nexa-lang 처음 값 sessionStorage zpt-lang 에 · 시험 덱 셋 PUT(zpt 슬라이드 · zptpg 페이지 · zptsh 시트 - G1 · GB1 · GL · GC · R1 · R2) · 서버가 GC 톤 · 효과 필드를 그대로 받음", MAKE)]}]
    for a in ("slide", "page", "sheet"):
        pages.append({"url": URL[a]("lang=ko&pt=1"), "wait": 3000, "steps": ed_steps(a)})
        pages.append({"url": URL[a]("lang=ko&pt=2"), "wait": 3000, "steps": ed_reload(a)})
        pages.append({"url": URL[a]("lang=en"), "wait": 3000, "steps": ed_en(a)})
    pages.append({"url": "/studio/?h=2#tbltest/1", "wait": 2500, "steps": [bare("정리 - nexa-lang 되돌림 · 덱 셋 지우기(휴지통) · localStorage 세 갈래 지우기 · zpt-lang 없음 · /api/decks 목록에 없음", CLEAN)]})
    return {"base": "http://127.0.0.1:5667", "timeout": 1800, "pages": pages}


if __name__ == "__main__":
    out = Path(sys.argv[sys.argv.index("--out") + 1]) if "--out" in sys.argv else SC / "pictone_test.json"
    doc = build()
    out.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print("ok", out.name, sum(len(p["steps"]) for p in doc["pages"]), "단계")
