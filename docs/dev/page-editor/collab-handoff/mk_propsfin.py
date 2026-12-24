# 속성 통일 마무리(0.26.65 - 세 편집기) 화면 시나리오 → studio/tests/scenarios/propsfin_test.json
#   바뀐 것(개발 세션 07e2b0d · 5ce7605 · 22a4f5e):
#     ① 개체 오른쪽 메뉴 링크 항목(공용 NexaShape.linkItems · menu 의 a.link) - 고유 항목 뒤 '-' → '링크…' → (링크 있으면) '링크 열기' · '링크 지우기' → '-' → '속성…'.
#        '링크…' = 기능 찾기 objLink 와 같은 함수(슬라이드 · 페이지 objLinkFocus · 시트 drawLinkFocus → 속성 탭 링크 칸 초점) · '링크 열기' = keep(메뉴 그대로).
#        잠긴 개체 = '링크 열기' 만(링크 없으면 항목 없음). 대상 = 하나 고른 canLink 개체 - 선 · 시트 연결(link 객체) 뺌 · 페이지 · 시트는 차트도 뺌.
#        코드 확인: 슬라이드는 선만 뺀다(studio.js ctxMenu link: !isMulti() && !isLine(el)) - 슬라이드 차트에는 링크 항목이 있다(objlink ⑦ 의 링크 칸과 같은 규칙).
#     ② 그림 테두리 선 모양 9가지 - 필드 border.dash(solid = 키 삭제 · sysDot 보존) · 칸 [data-ns="bdash"][data-v] · 감싸는 .nx-dash[role=group][aria-label="테두리 모양"] · 이름표 '테두리'
#        · 단추 = 없음 + DASH_LIST 8(sysDot 은 점선 단추가 켜짐) · 화면 border-style = dot · sysDot → dotted · 그 밖 무늬 → dashed · solid → solid(저장값 그대로) · 옛 3값(실선 · dash · dot) 회귀.
#     ③ 흐림 톤 그림 DOCX(페이지) · XLSX(시트) 내보내기 - 성공 응답 warnings:['흐림 톤 그림 N개는 톤 없이 내보냈습니다'] · 없으면 warnings 키 없음 ·
#        화면 NexaExport.doneWarn → 끝 알림(#toast) 뒤 ' - 글' · 8초(전 5초) · 영어 화면 알림(i18n 패턴 whole).
#   덱 = zpf(슬라이드 1장) · zpfpg(페이지 - zzcmpage 를 본뜸) · zpfsh(시트) · zpfpg0 · zpfsh0(흐림 없는 내보내기 비교용) - 이 시나리오 전용. 끝에 지운다(휴지통).
#   개체(세 편집기 같은 id): R1 도형(링크 없음) · R2 도형(링크 바깥 주소) · R3 도형(링크 - 저장 단계에서 메뉴로 지움) · LK 잠긴 도형(링크) · LK0 잠긴 도형(링크 없음) · LN 선
#     · CH 차트(슬라이드 · 시트) · G1 그림(테두리 없음) · GB 그림(테두리 dash 키 없음) · GO('solid') · GD('dash') · GT('dot') · GS('sysDot') · GLK 잠긴 그림('lgDash')
#     · BL1 · BL2 흐림 톤 그림 · GG 흑백 톤 그림(페이지 · 시트 - 내보내기 알림 수 2)
#   링크 값은 준비 JS 에서 홑따옴표로 넣는다(덱 JSON 안 // 경고 피함 - mk_objlink.py 와 같다).
#   시작 · 끝에 localStorage nexa-sizelock:* · nexa-alignTo:* · nexa-guides 를 지운다 · ?lang=en 이 남기는 nexa-lang 은 처음 값으로 되돌린다(sessionStorage zpf-lang · 한국어 쪽 URL 에 lang=ko).
#   페이지 · 시트 속성 패널 · 오른쪽 메뉴는 번역 범위 밖(PG-172 data-i18n-scope - #toast · #cmdpal 등만)이라 영어 화면에서도 한국어 그대로 - 알림(#toast)만 영어.
#   window.open 은 단계 안에서 가로챘다가 되돌린다(새 창 없음) · 내보내기 받기(a[download].click)도 단계 안에서 가로챈다(파일을 받지 않는다).
# 판정 = 상태 · DOM(getComputedStyle) · 저장 JSON(/api/deck/<id>) · 내보내기 응답 대조(실패하면 J(판정 값)).
# 실행: 나중에(5667 · testlock 이 빌 때) clipx_run.py propsfin_test   ·   생성: python mk_propsfin.py [--out <json>]
import json
import sys
from pathlib import Path

SC = Path(__file__).resolve().parents[4] / "studio" / "tests" / "scenarios"
IMG = "assets/images/t.png"

# ---------------------------------------------------------------- 시험 덱
B_GB = {"c": "#1F4E79", "w": 2}
B_GO = {"c": "#1F4E79", "w": 2, "dash": "solid"}
B_GD = {"w": 2, "dash": "dash"}
B_GT = {"w": 2, "dash": "dot"}
B_GS = {"w": 2, "dash": "sysDot"}
B_GLK = {"w": 2, "dash": "lgDash"}


def SR(i, x, y, fill="#88CCEE", **kw):
    return {"id": i, "type": "rect", "x": x, "y": y, "w": 200, "h": 120, "fill": fill, **kw}


def SI(i, x, y, **kw):
    return {"id": i, "type": "image", "x": x, "y": y, "w": 200, "h": 120, "src": IMG, **kw}


SLIDE = {"id": "zpf", "title": "속성 마무리 시험 슬라이드", "slides": [
    {"id": "s1", "elements": [
        SR("R1", 40, 40), SR("R2", 290, 40, "#F59E0B"), SR("R3", 540, 40, "#22A06B"), SR("LK", 790, 40, "#CCCCCC", locked=True), SR("LK0", 1040, 40, "#DDDDDD", locked=True),
        {"id": "LN", "type": "line", "x1": 40, "y1": 220, "x2": 240, "y2": 220, "color": "#333333", "width": 2},
        {"id": "CH", "type": "chart", "chart": "bar", "x": 290, "y": 180, "w": 200, "h": 120, "categories": ["1분기", "2분기"], "series": [{"name": "매출", "values": [120, 150]}]},
        SI("G1", 540, 180), SI("GB", 790, 180, border=B_GB), SI("GO", 1040, 180, border=B_GO),
        SI("GD", 40, 340, border=B_GD), SI("GT", 290, 340, border=B_GT), SI("GS", 540, 340, border=B_GS), SI("GLK", 790, 340, border=B_GLK, locked=True)]}]}
SL_LINKS = {"R2": "https://ext.example.com", "R3": "https://r3.example.com", "LK": "https://locked.example.com"}


def PR(i, x, y, fill="#88CCEE", **kw):
    return {"id": i, "type": "shape", "shape": "rect", "anchor": "p01", "rel": "page", "x": x, "y": y, "w": 40, "h": 20, "fill": fill, "line": {"c": "#333333", "w": 1}, **kw}


def PI(i, x, y, **kw):
    return {"id": i, "type": "image", "anchor": "p01", "rel": "page", "x": x, "y": y, "w": 40, "h": 25, "src": IMG, **kw}


PBLOCKS = [{"id": "p01", "type": "p", "runs": [{"t": "속성 마무리 시험 첫 문단"}]}, {"id": "p02", "type": "p", "runs": [{"t": "둘째 문단"}]}]
POBJS = [PR("R1", 20, 40), PR("R2", 70, 40, "#F59E0B"), PR("R3", 120, 40, "#22A06B"), PR("LK", 20, 70, "#CCCCCC", locked=True), PR("LK0", 70, 70, "#DDDDDD", locked=True),
         {"id": "LN", "type": "shape", "shape": "line", "anchor": "p01", "rel": "page", "x": 120, "y": 80, "w": 40, "h": 0, "line": {"c": "#333333", "w": 1}},
         PI("G1", 20, 100), PI("GB", 70, 100, border=B_GB), PI("GO", 120, 100, border=B_GO),
         PI("GD", 20, 135, border=B_GD), PI("GT", 70, 135, border=B_GT), PI("GS", 120, 135, border=B_GS),
         PI("GLK", 20, 170, border=B_GLK, locked=True), PI("BL1", 70, 170, tone="blur"), PI("BL2", 120, 170, tone="blur"), PI("GG", 20, 205, tone="gray")]
POBJS0 = [PI("GG", 20, 40, tone="gray"), PR("R1", 70, 40)]
PG_LINKS = SL_LINKS


def DR(i, at, fill="#88CCEE", **kw):
    return {"type": "shape", "id": i, "shape": "rect", "at": at, "dx": 0, "dy": 0, "w": 120, "h": 60, "fill": fill, "line": {"c": "#333333", "w": 1}, **kw}


def DI(i, at, **kw):
    return {"type": "image", "id": i, "src": IMG, "at": at, "dx": 0, "dy": 0, "w": 120, "h": 80, **kw}


T0 = {"A1": "분기", "B1": "매출", "A2": "1분기", "B2": 100, "A3": "2분기", "B3": 200}
SHEETD = {"id": "zpfsh", "title": "속성 마무리 시험 시트", "kind": "sheet", "slides": [], "sheets": [
    {"id": "t1", "name": "S1", "cells": dict(T0), "drawings": [
        DR("R1", "D2"), DR("R2", "G2", "#F59E0B"), DR("R3", "J2", "#22A06B"), DR("LK", "M2", "#CCCCCC", locked=True), DR("LK0", "P2", "#DDDDDD", locked=True),
        {"type": "shape", "id": "LN", "shape": "line", "at": "D8", "dx": 0, "dy": 10, "w": 120, "h": 0, "line": {"c": "#333333", "w": 2}},
        DI("G1", "G8"), DI("GB", "J8", border=B_GB), DI("GO", "M8", border=B_GO),
        DI("GD", "D15", border=B_GD), DI("GT", "G15", border=B_GT), DI("GS", "J15", border=B_GS), DI("GLK", "M15", border=B_GLK, locked=True),
        DI("BL1", "D22", tone="blur"), DI("BL2", "G22", tone="blur"), DI("GG", "J22", tone="gray"),
        {"type": "chart", "id": "CH", "chart": "column", "range": "A1:B3", "at": "D29", "dx": 0, "dy": 0, "w": 300, "h": 180}]}]}
SHEETD0 = {"id": "zpfsh0", "title": "속성 마무리 시험 시트 - 흐림 없음", "kind": "sheet", "slides": [], "sheets": [
    {"id": "t1", "name": "S1", "cells": dict(T0), "drawings": [DI("GG", "D2", tone="gray"), DR("R1", "G2")]}]}
SH_LINKS = SL_LINKS

# ---------------------------------------------------------------- 공용 도우미(모든 단계 앞)
H = r"""const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s); const qa=(s)=>[...document.querySelectorAll(s)]; const J=(o)=>JSON.stringify(o); const lc=(x)=>String(x).toLowerCase();
const KD=(key,o,t)=>{const ev=new KeyboardEvent('keydown',{key,bubbles:true,cancelable:true,composed:true,...(o||{})});(t||document.activeElement||document.body).dispatchEvent(ev);return ev;};
const pal=()=>q('#cmdpal');
const closeAll=async()=>{ if(window.NexaCmd&&NexaCmd.isOpen()) NexaCmd.close(); if(window.NexaPrefs&&NexaPrefs.isOpen&&NexaPrefs.isOpen()) NexaPrefs.close(); if(window.NexaColor&&NexaColor.busy&&NexaColor.busy()) NexaColor.close();
  for(let i=0;i<3&&q('.menu');i++){ KD('Escape',{},document); await w(150); if(q('.menu')){ document.body.dispatchEvent(new MouseEvent('mousedown',{bubbles:true})); await w(120);} } await w(60); return !pal()&&!q('.menu'); };
const LSCLR=()=>{ const ks=Object.keys(localStorage).filter(k=>k.indexOf('nexa-sizelock:')===0||k.indexOf('nexa-alignTo:')===0||k.indexOf('nexa-guides')===0); for(const k of ks) localStorage.removeItem(k); return ks; };
const LSLEFT=()=>Object.keys(localStorage).filter(k=>k.indexOf('nexa-sizelock:')===0||k.indexOf('nexa-alignTo:')===0||k.indexOf('nexa-guides')===0);
const SRV=async(id)=>await (await fetch('/api/deck/'+id,{cache:'no-store'})).json();
const blur=()=>{ const a=document.activeElement; if(a&&a!==document.body&&a.blur) a.blur(); return document.activeElement===document.body; };
const CMDS=()=>(window.NexaCmd&&NexaCmd.list)?NexaCmd.list():[];
const CMDRUN=(id)=>{ const c=CMDS().find(x=>x.id===id); if(!c||c.disabled) return false; c.run(); return true; };
const FOC=(sel)=>{ const a=document.activeElement; return !!a&&!!a.matches&&a.matches(sel); };
const HG=(s)=>/[가-힣]/.test(s||'');
const lab=(b)=>{const s=[...b.querySelectorAll('span')].filter(x=>!x.classList.contains('k')).map(x=>x.textContent.trim()).filter(Boolean); return s.length?s[s.length-1]:b.textContent.replace('›','').replace(/^✓ /,'').trim();};
const MT=()=>{ const m=q('.menu'); return m?[...m.children].map(c=>c.tagName==='HR'?'-':c.tagName==='BUTTON'?lab(c)+(c.disabled?'(dis)':''):'?'):null; };
const MCLICK=(l)=>{ const b=qa('.menu button').find(x=>lab(x)===l&&!x.disabled); if(b) b.click(); return !!b; };
const LKS=(L)=>(L||[]).filter(x=>/^링크/.test(x)); const T4=(L)=>J((L||[]).slice(-4)); const T6=(L)=>J((L||[]).slice(-6));
const NOL=J(['-','링크…','-','속성…']), HASL=J(['-','링크…','링크 열기','링크 지우기','-','속성…']), LKL=J(['-','링크 열기','-','속성…']);
const WO=()=>{ if(!window.__wo0) window.__wo0=window.open; window.__wo=[]; window.open=function(){ window.__wo.push([...arguments].map(String)); return null; }; return true; };
const WOR=()=>{ if(window.__wo0) window.open=window.__wo0; return window.__wo||[]; };
const WOK=(L,u)=>L.length===1&&J(L[0])===J([u,'_blank','noopener']);
const LKV=(o)=>o?(('link' in o)?o.link:'-'):null;
const DV=['none','solid','dash','dot','sysDash','dashDot','lgDash','lgDashDot','lgDashDotDot'], DT=['없음','실선','파선','점선','짧은 파선','파선-점선','긴 파선','긴 파선-점선','긴 파선-점선-점선'];
const STY={none:'none',solid:'solid',dot:'dotted',sysDot:'dotted'}; const STYOF=(v)=>STY[v]||'dashed';
const BD9=DT.map(x=>'테두리 '+x);
const MB=(l)=>qa('.menu button').find(x=>lab(x)===l); const MON=()=>qa('.menu button').filter(x=>/^✓ /.test(x.textContent)).map(lab); const MBI=()=>BD9.map(l=>{ const b=MB(l); return !!b&&!!b.querySelector('svg.nx-dash-i'); });
const W2='흐림 톤 그림 2개는 톤 없이 내보냈습니다', W2E='2 picture(s) with the blur tone were exported without the tone';
"""
# 테두리 · 링크 · 내보내기 판정(편집기 도우미 HOST · REF · RAW · BEL · DL · PICK · CTX · UNDO 를 쓴다 - 편집기 머리 뒤에 붙인다)
COMMON = r"""const BB=()=>{ const h=HOST(); return h?[...h.querySelectorAll('button[data-ns="bdash"][data-v]')]:[]; };
const BV=()=>BB().map(b=>b.dataset.v); const BON=()=>BB().filter(b=>b.classList.contains('on')).map(b=>b.dataset.v); const BPR=()=>BB().filter(b=>b.getAttribute('aria-pressed')==='true').map(b=>b.dataset.v);
const BT=()=>BB().map(b=>b.title); const BA=()=>BB().map(b=>b.getAttribute('aria-label')); const BDIS=()=>BB().map(b=>b.disabled);
const BGRP=()=>{ const b=BB()[0], g=b&&b.parentElement; if(!g) return null; const p=g.previousElementSibling; return {nx:g.classList.contains('nx-dash'), role:g.getAttribute('role'), al:g.getAttribute('aria-label'), lab:(p&&p.tagName==='LABEL')?p.textContent.trim():null}; };
const BSVG=()=>BB().filter(b=>b.dataset.v!=='none').every(b=>!!b.querySelector('svg'));
const BCLK=async(v)=>{ const b=BB().find(x=>x.dataset.v===v); if(!b||b.disabled) return false; b.click(); await w(450); await REF(); return true; };
const BDV=(id)=>{ const o=RAW(id), b=o&&o.border; return !o?null:!b?'none':(('dash' in b)?b.dash:'-'); };
const BST=(id)=>{ const el=BEL(id); return el?getComputedStyle(el).borderTopStyle:'none'; };
const BACKTO=async(id,j0)=>{ let k=0; while(J(RAW(id))!==j0&&k<16){ await UNDO(); k++; } return J(RAW(id))===j0; };
const OPENM=async(id)=>{ await PICK(id); return await CTX(id); };
const DLCAP=()=>{ const L=[]; const oc=HTMLAnchorElement.prototype.click; HTMLAnchorElement.prototype.click=function(){ if(this.hasAttribute('download')&&this.style.display==='none'){ L.push(this.getAttribute('download')); return; } return oc.call(this); }; return {L, back:()=>{ HTMLAnchorElement.prototype.click=oc; }}; };
const TOAST=()=>{ const t=q('#toast'); return t?t.textContent:''; };
const EXPORT=async(re)=>{ const cap=DLCAP(); const t0=q('#toast'); if(t0){ t0.textContent=''; t0.classList.remove('show'); } const r={run:false};
  try{ r.run=CMDRUN(XCMD); await until(()=>re.test(TOAST()),90000); await w(500); r.t=TOAST(); r.dl=cap.L.slice(); await w(5600); r.show=!!q('#toast')&&q('#toast').classList.contains('show'); } finally { cap.back(); } return r; };
"""

# ---------------------------------------------------------------- 편집기별 도우미
SL = r"""await until(()=>window.NexaStudioLink&&NexaStudioLink.S&&NexaStudioLink.S.id==='zpf'&&NexaStudioLink.S.deck&&document.body.dataset.ready==='1'&&window.NexaCmd&&NexaCmd.ready(),15000);
const S=window.NexaStudioLink.S; const ID='zpf', SLD=true, HSEL='#tab-props';
const goS=async(n)=>{ if(S.cur!==n-1){ location.hash='#zpf/'+n; await until(()=>S.cur===n-1,6000); await w(500);} return S.cur===n-1; };
const E=(id)=>(S.deck.slides[S.cur].elements||[]).find(e=>e.id===id); const D=(id)=>q('#host .rs-el[data-id="'+id+'"]');
const esc=async()=>{ if(document.activeElement&&/^(INPUT|TEXTAREA|SELECT)$/.test(document.activeElement.tagName)) document.activeElement.blur(); if(S.mode!=='edit'){ KD('e',{},document); await w(150);} KD('Escape',{},document); await w(120); KD('Escape',{},document); await w(120); };
const base=async(n)=>{ await closeAll(); await goS(n); await esc(); blur(); await w(80); };
const saved=async()=>{ await until(()=>!S.dirty,10000); await w(300); return !S.dirty; };
const pickEls=async(ids)=>{ const c=(id,ctrl)=>{ const d=q('#tab-props .ellist [data-sel="'+id+'"]'); if(d) d.dispatchEvent(new MouseEvent('click',{bubbles:true,cancelable:true,ctrlKey:!!ctrl})); return !!d; }; let ok=c(ids[0]); await w(250); for(const id of ids.slice(1)){ ok=c(id,true)&&ok; await w(250);} await w(250); return ok; };
const HOST=()=>q('#tab-props'); const REF=async()=>{ await w(60); }; const RAW=(id)=>E(id);
const PICK=async(id)=>{ await base(1); const ok=await pickEls([id]); blur(); return ok&&S.sel===id; };
const MULTI=async(ids)=>{ await base(1); const ok=await pickEls(ids); blur(); return ok; };
const UNDO=async()=>{ await closeAll(); q('#undoBtn').click(); await w(450); };
const BEL=(id)=>D(id)?D(id).querySelector('.rs-fx'):null; const DL=(id)=>D(id)?(D(id).dataset.link||'-'):null;
const CTX=async(id)=>{ await closeAll(); const el=D(id); if(!el) return false; const r=el.getBoundingClientRect(); el.dispatchEvent(new MouseEvent('contextmenu',{bubbles:true,cancelable:true,button:2,clientX:r.left+r.width/2,clientY:r.top+r.height/2})); await until(()=>q('.menu'),2000); await w(300); return !!q('.menu'); };
const OTHERTAB=async()=>{ const t=q('.tabs .chip[data-tab="reqs"]'); if(t){ t.click(); await w(300);} return t?t.dataset.tab:null; };
const SRVO=async(id)=>{ const d=await SRV(ID); return ((d.slides[0]||{}).elements||[]).find(e=>e.id===id)||null; };
const PRESAVE=async()=>{ blur(); };
"""
PG = r"""await until(()=>window.NexaPageEditor&&document.body.dataset.ready==='1'&&q('.pg-obj[data-id="G1"]')&&q('.pg-obj[data-id="R2"]'),20000); await w(600);
const PE=window.NexaPageEditor, S=PE.S, ID='zpfpg', ID0='zpfpg0', XCMD='docx', SLD=false, HSEL='#sp-props';
const OB=(id)=>(S.deck.objects||[]).find(o=>o.id===id); const OE=(id)=>q('.pg-obj[data-id="'+id+'"]');
const saved=async()=>{ await until(()=>!S.dirty,10000); await w(300); return !S.dirty; };
const sideProps=async()=>{ const SD=PE.side(); if(SD&&SD.tab()!=='props'){ SD.showTab('props'); await w(300);} return !!q('#sp-props'); };
const ctxO=async(id)=>{ await closeAll(); const el=OE(id); el.scrollIntoView({block:'center'}); await w(250); const r=el.getBoundingClientRect(); el.dispatchEvent(new MouseEvent('contextmenu',{bubbles:true,cancelable:true,button:2,clientX:r.left+2,clientY:r.top+2})); await until(()=>q('.menu'),2000); return !!q('.menu'); };
const pickO=async(id)=>{ await ctxO(id); await closeAll(); await sideProps(); await w(300); blur(); return S.obj===id; };
const HOST=()=>q('#sp-props'); const REF=async()=>{ await sideProps(); await w(100); }; const RAW=(id)=>OB(id);
const PICK=async(id)=>await pickO(id);
const UNDO=async()=>{ await closeAll(); PE.undo(); await w(500); await sideProps(); };
const BEL=(id)=>OE(id)?OE(id).querySelector('img'):null; const DL=(id)=>OE(id)?(OE(id).dataset.link||'-'):null;
const CTX=async(id)=>{ const ok=await ctxO(id); await w(300); return ok; };
const OTHERTAB=async()=>{ const t=q('#sideTabs [data-stab="reqs"]'); if(t){ t.click(); await w(300);} return t?t.dataset.stab:null; };
const SRVO=async(id)=>((await SRV(ID)).objects||[]).find(o=>o.id===id)||null;
const PRESAVE=async()=>{ blur(); };
"""
SH = r"""await until(()=>window.NexaSheet&&NexaSheet.S&&NexaSheet.S.deck&&document.body.dataset.ready==='1'&&window.NexaSheetSide&&q('#draws .drw[data-did="G1"]')&&q('#draws .drw[data-did="R2"]'),15000); await w(400);
const N=NexaSheet, X=N.x, S=N.S, ID='zpfsh', ID0='zpfsh0', XCMD='xlsx', SLD=false, HSEL='#sp-props';
const dr=(id)=>q('#draws .drw[data-did="'+id+'"]'); const DW=(id)=>(X.sheet().drawings||[]).find(d=>d.id===id);
const side=async()=>{ document.body.classList.remove('noside'); NexaSheetSide.showTab('props'); await w(250); NexaSheetSide.renderProps(true); await w(250); return !!q('#sp-props'); };
const tab0=async()=>{ if(S.ti!==0){ X.switchTab(0); await w(600);} return S.ti===0; };
const pickD=async(ids)=>{ await closeAll(); await tab0(); X.drawPick(ids[0]); for(const id of ids.slice(1)) X.drawPick(id,true); await w(200); await side(); blur(); return J([...(S.drawSel||[])].sort())===J(ids.slice().sort()); };
const unsel=async()=>{ S.drawSel=null; X.markDrawings(); await w(200); };
const saved=async()=>{ await until(()=>!S.dirty,10000); await w(300); return !S.dirty; };
const HOST=()=>q('#sp-props'); const REF=async()=>{ await side(); }; const RAW=(id)=>DW(id);
const PICK=async(id)=>await pickD([id]);
const MULTI=async(ids)=>await pickD(ids);
const UNDO=async()=>{ await closeAll(); blur(); document.dispatchEvent(new KeyboardEvent('keydown',{key:'z',code:'KeyZ',ctrlKey:true,bubbles:true,cancelable:true})); await w(500); await side(); };
const BEL=(id)=>dr(id); const DL=(id)=>dr(id)?(dr(id).dataset.link||'-'):null;
const CTX=async(id)=>{ await closeAll(); await tab0(); const el=dr(id); if(!el) return false; el.scrollIntoView({block:'center',inline:'center'}); await w(250); const r=el.getBoundingClientRect(); el.dispatchEvent(new MouseEvent('contextmenu',{bubbles:true,cancelable:true,button:2,clientX:r.left+r.width/2,clientY:r.top+r.height/2})); await until(()=>q('.menu'),2000); await w(300); return !!q('.menu'); };
const OTHERTAB=async()=>{ const t=q('#sideTabs [data-stab="reqs"]'); if(t){ t.click(); await w(300);} return t?t.dataset.stab:null; };
const SRVO=async(id)=>(((await SRV(ID)).sheets[0]||{}).drawings||[]).find(d=>d.id===id)||null;
const PRESAVE=async()=>{ await unsel(); };
"""
ED_PRE = {"slide": SL + COMMON, "page": PG + COMMON, "sheet": SH + COMMON}
ED_NAME = {"slide": "슬라이드", "page": "페이지", "sheet": "시트"}
ED_ID = {"slide": "zpf", "page": "zpfpg", "sheet": "zpfsh"}


def step(app, name, js, pre=None, dump=False, timeout=None):
    base = H + ED_PRE[app]
    s = {"name": f"[{ED_NAME[app]}] {name}"}
    if pre:
        s["pre"] = base + pre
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


# ---------------------------------------------------------------- ① 오른쪽 메뉴 링크 항목(세 편집기 같은 판정)
M_NOLINK = r"""const ok=await OPENM('R1'); const L=MT(); await closeAll();
return (ok&&T4(L)===NOL&&LKS(L).length===1&&!L.includes('링크…(dis)')&&!L.includes('속성…(dis)'))||J({ok,L:L&&L.slice(-8)});"""

M_LINK = r"""const ok=await OPENM('R2'); const L=MT(); await closeAll();
return (ok&&T6(L)===HASL&&LKS(L).length===3)||J({ok,L:L&&L.slice(-8)});"""

M_FOCUS = r"""const r={}; r.p=await PICK('R2'); r.tab=await OTHERTAB(); r.o=await CTX('R2'); r.c=MCLICK('링크…'); await w(700); r.closed=!q('.menu');
r.foc=FOC(HSEL+' input[data-nx-link]'); const a=document.activeElement; r.v=a?a.value:null; blur(); r.l=LKV(RAW('R2'));
return (r.p&&r.o&&r.c&&r.closed&&r.foc&&r.v==='https://ext.example.com'&&r.l==='https://ext.example.com')||J(r);"""

M_OPEN = r"""const r={}; r.o=await OPENM('R2'); WO(); r.c=MCLICK('링크 열기'); await w(450); r.wo=WOR(); r.keep=!!q('.menu'); await closeAll(); r.l=LKV(RAW('R2'));
return (r.o&&r.c&&WOK(r.wo,'https://ext.example.com')&&r.keep&&r.l==='https://ext.example.com')||J(r);"""

M_CLEAR = r"""const r={}; r.l0=LKV(RAW('R2')); r.d0=DL('R2'); r.o=await OPENM('R2'); r.c=MCLICK('링크 지우기'); await w(550); r.closed=!q('.menu'); r.l1=LKV(RAW('R2')); r.d1=DL('R2');
r.o2=await OPENM('R2'); r.L=MT(); await closeAll();
await UNDO(); r.l2=LKV(RAW('R2')); r.d2=DL('R2');
return (r.l0==='https://ext.example.com'&&r.d0===r.l0&&r.o&&r.c&&r.closed&&r.l1==='-'&&r.d1==='-'&&r.o2&&T4(r.L)===NOL&&r.l2===r.l0&&r.d2===r.l0)||J({...r,L:r.L&&r.L.slice(-6)});"""

M_LOCK = r"""const r={}; r.o=await OPENM('LK'); r.L=MT(); WO(); r.c=MCLICK('링크 열기'); await w(450); r.wo=WOR(); await closeAll(); r.l=LKV(RAW('LK')); r.lk=RAW('LK').locked;
r.o0=await OPENM('LK0'); r.L0=MT(); await closeAll();
return (r.o&&T4(r.L)===LKL&&LKS(r.L).length===1&&r.c&&WOK(r.wo,'https://locked.example.com')&&r.l==='https://locked.example.com'&&r.lk===true
 &&r.o0&&LKS(r.L0).length===0&&J(r.L0.slice(-2))===J(['-','속성…']))||J({...r,L:r.L&&r.L.slice(-6),L0:r.L0&&r.L0.slice(-6)});"""

M_IMAGE = r"""const ok=await OPENM('G1'); const L=MT(); const on=MON().filter(x=>/^테두리/.test(x)), si=MBI(); await closeAll(); const bd=BD9.map(x=>L&&L.includes(x)); const old=!!L&&L.includes('테두리 긴 점선');
const i0=L?L.indexOf(BD9[0]):-1, seq=i0>=0&&J(L.slice(i0,i0+9))===J(BD9);
return (ok&&T4(L)===NOL&&bd.every(Boolean)&&seq&&!old&&si.every(Boolean)&&J(on)===J(['테두리 없음']))||J({ok,bd,seq,old,si,on,L:L&&L.slice(-16)});"""

M_BD9 = r"""const r={};
r.o1=await OPENM('GS'); r.gs=MON().filter(x=>/^테두리/.test(x)); await closeAll();
r.o2=await OPENM('GLK'); const L=MT()||[]; r.lk=BD9.map(x=>L.includes(x+'(dis)')); r.lkon=MON().filter(x=>/^테두리/.test(x)); await closeAll();
await PICK('G1'); const j0=J(RAW('G1'));
r.o3=await CTX('G1'); r.c=MCLICK('테두리 긴 파선'); await w(450); await REF(); r.d=BDV('G1'); r.on=BON(); r.s=BST('G1');
r.o4=await CTX('G1'); r.mon=MON().filter(x=>/^테두리/.test(x)); await closeAll();
r.back=await BACKTO('G1',j0); await closeAll();
return (r.o1&&J(r.gs)===J(['테두리 점선'])&&r.o2&&r.lk.every(Boolean)&&J(r.lkon)===J(['테두리 긴 파선'])&&r.o3&&r.c&&r.d==='lgDash'&&J(r.on)===J(['lgDash'])&&r.s==='dashed'&&r.o4&&J(r.mon)===J(['테두리 긴 파선'])&&r.back)||J(r);"""

M_NONE = {
    "slide": r"""const r={}; r.o1=await OPENM('LN'); r.ln=LKS(MT()); r.lt=J((MT()||[]).slice(-2)); await closeAll();
r.o2=await OPENM('CH'); r.ch=MT(); await closeAll();
r.m=await MULTI(['R1','R2']); r.n=S.multi?S.multi.length:null; r.o3=await CTX('R1'); r.mu=LKS(MT()); r.mt=J((MT()||[]).slice(-2)); await closeAll();
return (r.o1&&r.ln.length===0&&r.lt===J(['-','속성…'])&&r.o2&&T4(r.ch)===NOL&&r.m&&r.o3&&r.mu.length===0&&r.mt===J(['-','속성…']))||J({...r,ch:r.ch&&r.ch.slice(-6)});""",
    "page": r"""const r={}; r.o1=await OPENM('LN'); r.ln=LKS(MT()); r.lt=J((MT()||[]).slice(-2)); await closeAll();
return (r.o1&&r.ln.length===0&&r.lt===J(['-','속성…']))||J(r);""",
    "sheet": r"""const r={}; r.o1=await OPENM('LN'); r.ln=LKS(MT()); r.lt=J((MT()||[]).slice(-2)); await closeAll();
r.o2=await OPENM('CH'); r.ch=LKS(MT()); r.ct=J((MT()||[]).slice(-2)); await closeAll();
r.m=await MULTI(['R1','R2']); r.o3=await CTX('R1'); r.sel=[...(S.drawSel||[])].sort(); r.mu=LKS(MT()); r.mt=J((MT()||[]).slice(-2)); await closeAll(); await unsel();
return (r.o1&&r.ln.length===0&&r.lt===J(['-','속성…'])&&r.o2&&r.ch.length===0&&r.ct===J(['-','속성…'])&&r.m&&r.o3&&J(r.sel)===J(['R1','R2'])&&r.mu.length===0&&r.mt===J(['-','속성…']))||J(r);""",
}
M_NONE_NAME = {
    "slide": "①-6b 선 LN → 링크 항목 없음(끝 '-' · '속성…') / 차트 CH → '링크…' 있음(코드: 슬라이드는 선만 뺀다 - objlink ⑦ 링크 칸과 같은 규칙) / R1 + R2 여럿 고름 → 링크 항목 없음",
    "page": "①-6b 선 LN → 링크 항목 없음(끝 '-' · '속성…' - 페이지 개체에는 차트가 없고 메뉴는 누른 개체 하나)",
    "sheet": "①-6b 선 LN · 차트 CH → 링크 항목 없음(끝 '-' · '속성…') / R1 + R2 여럿 고름(drawSel 둘) → 링크 항목 없음",
}

# ---------------------------------------------------------------- ② 그림 테두리 선 모양 9가지
B_ALL = r"""const j0=J(RAW('G1')); const r={v:BV(), t:BT(), a:BA(), g:BGRP(), svg:BSVG(), on0:BON(), b0:BDV('G1'), s0:BST('G1'), bad:[]};
for(const v of DV.slice(1)){ const ok=await BCLK(v); const d=BDV('G1'), on=BON(), pr=BPR(), st=BST('G1'), want=v==='solid'?'-':v;
  if(!ok||d!==want||J(on)!==J([v])||J(pr)!==J([v])||st!==STYOF(v)) r.bad.push({v,ok,d,on,pr,st}); }
r.z=await BCLK('none'); r.bz=BDV('G1'); r.onz=BON(); r.sz=BST('G1'); r.back=await BACKTO('G1',j0);
return (J(r.v)===J(DV)&&J(r.t)===J(DT)&&J(r.a)===J(DT)&&!!r.g&&r.g.nx&&r.g.role==='group'&&r.g.al==='테두리 모양'&&r.g.lab==='테두리'&&r.svg&&J(r.on0)===J(['none'])&&r.b0==='none'&&r.s0==='none'
 &&!r.bad.length&&r.z&&r.bz==='none'&&J(r.onz)===J(['none'])&&r.sz==='none'&&r.back)||J(r);"""

B_OLD = r"""const one=async(id)=>{ await PICK(id); return {on:BON(), d:BDV(id), s:BST(id)}; }; const r={};
r.gb=await one('GB'); r.go=await one('GO'); r.gd=await one('GD'); r.gt=await one('GT'); r.gs=await one('GS');
const E_=(x,on,d,s)=>!!x&&J(x.on)===J([on])&&x.d===d&&x.s===s;
return (E_(r.gb,'solid','-','solid')&&E_(r.go,'solid','solid','solid')&&E_(r.gd,'dash','dash','dashed')&&E_(r.gt,'dot','dot','dotted')&&E_(r.gs,'dot','sysDot','dotted'))||J(r);"""

B_LOCK = r"""const m0=J(RAW('GLK')); const r={lk:RAW('GLK').locked, dis:BDIS(), on:BON(), d:BDV('GLK'), s:BST('GLK')};
for(const v of ['dot','none','solid']){ const b=BB().find(x=>x.dataset.v===v); if(b) b.click(); await w(350); } r.same=J(RAW('GLK'))===m0;
return (r.lk===true&&r.dis.length===9&&r.dis.every(Boolean)&&J(r.on)===J(['lgDash'])&&r.d==='lgDash'&&r.s==='dashed'&&r.same)||J(r);"""

B_UNDO = r"""const j0=J(RAW('G1')); const r={}; r.a=await BCLK('lgDash'); r.b=await BCLK('dashDot'); r.m=BDV('G1'); r.sm=BST('G1');
await UNDO(); r.u1=BDV('G1'); r.s1=BST('G1'); await PICK('G1'); r.on1=BON();
await UNDO(); r.u2=J(RAW('G1'))===j0; r.s2=BST('G1'); await PICK('G1'); r.on2=BON();
return (r.a&&r.b&&r.m==='dashDot'&&r.sm==='dashed'&&r.u1==='lgDash'&&r.s1==='dashed'&&J(r.on1)===J(['lgDash'])&&r.u2&&r.s2==='none'&&J(r.on2)===J(['none']))||J(r);"""

SAVE = r"""const r={}; r.a=await BCLK('lgDashDotDot'); r.d=BDV('G1'); r.o=await OPENM('R3'); r.c=MCLICK('링크 지우기'); await w(550); r.l3=LKV(RAW('R3'));
await PRESAVE(); await saved(); const g=await SRVO('G1'), p=await SRVO('R3'), p2=await SRVO('R2'); r.sg=g?g.border:null; r.sr=p?LKV(p):null; r.sr2=p2?LKV(p2):null; r.dirty=S.dirty;
return (r.a&&r.d==='lgDashDotDot'&&r.o&&r.c&&r.l3==='-'&&!!r.sg&&r.sg.dash==='lgDashDotDot'&&r.sr==='-'&&r.sr2==='https://ext.example.com'&&!r.dirty)||J(r);"""

RELOAD = r"""const r={on:BON(), d:BDV('G1'), s:BST('G1'), r3:LKV(RAW('R3')), r2:LKV(RAW('R2'))}; r.o=await OPENM('R3'); r.L=MT(); await closeAll();
return (J(r.on)===J(['lgDashDotDot'])&&r.d==='lgDashDotDot'&&r.s==='dashed'&&r.r3==='-'&&r.r2==='https://ext.example.com'&&r.o&&T4(r.L)===NOL)||J({...r,L:r.L&&r.L.slice(-6)});"""

# ---------------------------------------------------------------- ③ 흐림 톤 내보내기 알림(페이지 · 시트)
X_API = r"""const ex=async(id)=>{ const res=await fetch('/api/export/'+id,{method:'POST'}); let j=null; try{ j=await res.json(); }catch(e){} return {st:res.status, j}; };
const r={dw:[NexaExport.doneWarn({warnings:['가','나']}), NexaExport.doneWarn({}), NexaExport.doneWarn({warnings:[]}), NexaExport.doneWarn(null), NexaExport.doneWarn({warnings:['',3,'다']})]};
const a=await ex(ID), b=await ex(ID0); r.a={st:a.st, ok:a.j&&a.j.ok, url:!!(a.j&&a.j.url), w:a.j&&a.j.warnings}; r.b={st:b.st, ok:b.j&&b.j.ok, has:!!b.j&&('warnings' in b.j), keys:b.j?Object.keys(b.j):null};
return (J(r.dw)===J([' - 가 - 나','','','',' - 다'])&&r.a.st===200&&r.a.ok===true&&r.a.url&&J(r.a.w)===J([W2])&&r.b.st===200&&r.b.ok===true&&!r.b.has)||J(r);"""

X_UI = r"""const r=await EXPORT(/흐림 톤 그림/);
return (r.run&&typeof r.t==='string'&&r.t.indexOf('내보냈습니다: ')===0&&r.t.endsWith(' - '+W2)&&r.dl.length===1&&r.show)||J(r);"""

EN_PS = r"""const eff=await until(()=>window.I18N&&I18N.effective&&I18N.effective()==='en',5000);
const r={eff:!!eff, sc:!!I18N.scoped, d:[I18N.t('링크…'),I18N.t('링크 열기'),I18N.t('링크 지우기'),I18N.t('테두리 모양'),I18N.t(W2)]};
r.o=await OPENM('R2'); r.L=MT(); await closeAll(); r.p=await PICK('G1'); r.g=BGRP(); r.t=BT();
const x=await EXPORT(/blur tone/); r.x=x;
return (r.eff&&r.sc&&J(r.d)===J(['Link…','Open link','Remove link','Border style',W2E])&&r.o&&T6(r.L)===HASL&&r.p&&!!r.g&&r.g.al==='테두리 모양'&&J(r.t)===J(DT)
 &&x.run&&typeof x.t==='string'&&x.t.indexOf('Exported: ')===0&&x.t.endsWith(' - '+W2E)&&x.dl.length===1&&x.show)||J({...r,L:r.L&&r.L.slice(-6)});"""

EN_SL = r"""const eff=await until(()=>window.I18N&&I18N.effective&&I18N.effective()==='en',5000); const T=(s)=>I18N.t(s);
const r={eff:!!eff, d:[T('링크…'),T('링크 열기'),T('링크 지우기'),T('테두리 모양')], pr:T('속성…')};
r.o=await OPENM('R2'); await w(400); r.L=MT(); await closeAll(); r.o2=await OPENM('LK'); await w(400); r.L2=MT(); await closeAll();
r.p=await PICK('G1'); await w(500); r.g=BGRP(); r.t=BT(); r.a=BA();
const want=J(['-','Link…','Open link','Remove link','-',r.pr]), want2=J(['-','Open link','-',r.pr]);
return (r.eff&&J(r.d)===J(['Link…','Open link','Remove link','Border style'])&&r.o&&T6(r.L)===want&&r.o2&&T4(r.L2)===want2&&r.p&&!!r.g&&r.g.al==='Border style'
 &&J(r.t)===J(DT.map(T))&&!r.t.some(HG)&&!r.a.some(HG))||J({...r,L:r.L&&r.L.slice(-6),L2:r.L2&&r.L2.slice(-6)});"""


def ed_steps(a):
    hs = "#tab-props" if a == "slide" else "#sp-props"
    bel = ".rs-fx" if a == "slide" else ("img" if a == "page" else "#draws .drw")
    return [
        step(a, "①-1 R1(링크 없음) 오른쪽 클릭 → 메뉴 끝 = … '-' · '링크…' · '-' · '속성…'(속성… 바로 위 · 고유 항목 뒤) · '링크 열기' · '링크 지우기' 없음 · 켜짐", M_NOLINK, pre=P_("R1")),
        step(a, "①-2 R2(링크 https://ext.example.com) → 메뉴 끝 6 = '-' · '링크…' · '링크 열기' · '링크 지우기' · '-' · '속성…'", M_LINK, pre=P_("R2")),
        step(a, f"①-3 R2 고른 채 옆 패널을 다른 탭(요청)으로 → 메뉴 '링크…' → 메뉴 닫힘 · 속성 탭 링크 칸({hs} input[data-nx-link])에 초점 · 값 = 링크(기능 찾기 objLink 와 같은 함수)", M_FOCUS, pre=P_("R2")),
        step(a, "①-4 R2 메뉴 '링크 열기' → window.open('https://ext.example.com', '_blank', 'noopener') 한 번 · 메뉴 그대로(keep) · 링크 그대로", M_OPEN, pre=P_("R2")),
        step(a, "①-5 R2 메뉴 '링크 지우기' → 메뉴 닫힘 · link 키 없음 · 화면 data-link 없음 · 다시 메뉴 = '링크…' 만 → 실행 취소 한 번 → 링크 · data-link 되돌아옴", M_CLEAR, pre=P_("R2")),
        step(a, "①-6 잠긴 LK(링크) → 메뉴 끝 4 = '-' · '링크 열기'(켜짐) · '-' · '속성…' → 누름 → window.open(잠긴 개체 주소) · 값 그대로 / 잠긴 LK0(링크 없음) → 링크 항목 없음", M_LOCK, pre=P_("LK")),
        step(a, M_NONE_NAME[a], M_NONE[a], pre=r"""return true;"""),
        step(a, "①-7 그림 G1 메뉴 → 끝 4 = '-' · '링크…' · '-' · '속성…' · 테두리 9항목(테두리 없음 · 실선 · 파선 · 점선 · 짧은 파선 · 파선-점선 · 긴 파선 · 긴 파선-점선 · 긴 파선-점선-점선 · 차례대로 · 옛 '테두리 긴 점선' 없음) · 항목마다 svg.nx-dash-i · ✓ = 테두리 없음", M_IMAGE, pre=P_("G1")),
        step(a, "①-8 메뉴 테두리 - GS(sysDot) ✓ = '테두리 점선' · 잠긴 GLK 9항목 모두 꺼짐 · ✓ 긴 파선 / G1 메뉴 '테두리 긴 파선' → border.dash lgDash · 속성 칸 [data-ns=bdash].on = lgDash · dashed · 다시 메뉴 ✓ 긴 파선 → 실행 취소로 처음", M_BD9, pre=P_("G1")),
        step(a, f"②-1 G1(테두리 없음) 테두리 칸 = <label>테두리</label> + .nx-dash[role=group][aria-label=테두리 모양] · 단추 9(data-ns=bdash · none · solid · dash · dot · sysDash · dashDot · lgDash · lgDashDot · lgDashDotDot) · "
                f"풍선말 · aria-label 없음 · 실선 · 파선 · 점선 · 짧은 파선 · 파선-점선 · 긴 파선 · 긴 파선-점선 · 긴 파선-점선-점선 · 8개 svg · 처음 켜짐 없음 → 하나씩 → border.dash(solid = 키 없음) · 켜짐 하나(.on + aria-pressed) · "
                f"화면 {bel} border-style(solid · dashed · dotted) → 없음 → border 삭제 · none → 처음 JSON", B_ALL, pre=P_("G1")),
        step(a, "②-2 옛 값 문서 - GB(dash 키 없음) · GO('solid') = 실선 켜짐 · solid / GD('dash') = 파선 켜짐 · dashed / GT('dot') = 점선 · dotted / GS('sysDot') = 점선 단추 켜짐 · 저장값 sysDot 그대로 · dotted", B_OLD, pre=r"""return true;"""),
        step(a, "②-3 잠긴 GLK(lgDash) → 테두리 단추 9 모두 disabled · 켜짐 lgDash · dashed · 눌러도(점선 · 없음 · 실선) 그대로", B_LOCK, pre=P_("GLK")),
        step(a, "②-4 G1 긴 파선 → 파선-점선 → 실행 취소 한 번 = lgDash(dashed · 켜짐) · 두 번 = 처음 JSON(테두리 없음 · none)", B_UNDO, pre=P_("G1")),
        step(a, f"②-5 G1 긴 파선-점선-점선 · R3 메뉴 '링크 지우기' → 저장 → /api/deck/{ED_ID[a]} G1.border.dash lgDashDotDot · R3 link 없음 · R2 link 그대로 · dirty 없음", SAVE, pre=P_("G1")),
    ]


def ed_reload(a):
    s = [step(a, "②-6 다시 열기 → G1 lgDashDotDot 켜짐 · dashed · R3 링크 없음(메뉴 = '링크…' 만) · R2 링크 그대로", RELOAD, pre=P_("G1"))]
    if a in ("page", "sheet"):
        kind, cmd = ("DOCX", "docx") if a == "page" else ("XLSX", "xlsx")
        s.append(step(a, f"③-1 NexaExport.doneWarn(' - 가 - 나' · 없으면 '') · POST /api/export/{ED_ID[a]}({kind} · 흐림 톤 그림 BL1 · BL2) → ok · url · warnings ['흐림 톤 그림 2개는 톤 없이 내보냈습니다'] / "
                              f"POST /api/export/{ED_ID[a]}0(흑백 톤만) → ok · warnings 키 없음", X_API, pre=r"""return true;""", timeout=200000))
        s.append(step(a, f"③-2 화면 내보내기(기능 찾기 {cmd} · 받기 a[download].click 가로챔) → 끝 알림 #toast '내보냈습니다: … - 흐림 톤 그림 2개는 톤 없이 내보냈습니다' · 받기 한 번 · 6초 뒤에도 보임(8초 - 전 5초)",
                      X_UI, pre=r"""return true;""", timeout=150000))
    if a == "sheet":
        s.append(step(a, "  (정리) 도형 고름 풂", r"""await unsel(); await closeAll(); return true;"""))
    return s


def ed_en(a):
    if a == "slide":
        return [step(a, "④ 영어(?lang=en) - 메뉴 R2 끝 = '-' · Link… · Open link · Remove link · '-' · 속성…(I18N.t 값 그대로 - 사전에 '속성…' 낱말이 없어 한국어로 남을 수 있다) / 잠긴 LK = '-' · Open link · '-' · 속성… / 테두리 묶음 aria-label 'Border style' · 단추 풍선말 = 선 모양 이름 영어(I18N.t · 한글 없음)",
                     EN_SL, pre=r"""return true;""")]
    cmd = "docx" if a == "page" else "xlsx"
    s = [step(a, f"④ 영어(?lang=en) - 사전 Link… · Open link · Remove link · Border style · 알림 글 영어 / 메뉴 · 속성 패널은 번역 범위 밖(PG-172)이라 한국어 그대로(링크… · 테두리 모양) / "
                 f"화면 내보내기({cmd}) → #toast 'Exported: … - 2 picture(s) with the blur tone were exported without the tone' · 6초 뒤에도 보임",
              EN_PS, pre=r"""return true;""", timeout=150000)]
    if a == "sheet":
        s.append(step(a, "  (정리) 도형 고름 풂", r"""await unsel(); await closeAll(); return true;"""))
    return s


# ---------------------------------------------------------------- 준비 · 정리(허브 = 슬라이드 편집기 tbltest)
def links_js(finder, links):
    return "".join(f"{finder}('{k}').link='{v}'; " for k, v in links.items())


MKPG = r"""const mkPage=async(id,title,objs)=>{ const tp=await (await fetch('/api/deck/zzcmpage',{cache:'no-store'})).json(); delete tp.version; const pg={...(tp.page||{}),header:{blocks:[]},footer:{blocks:[]},number:{show:false,pos:'footer-center'},first:null}; delete pg.even;
 const d={...tp,id,title,blocks:__PB__,objects:objs,page:pg}; delete d.comments; return d; };
const putD=async(id,d)=>(await fetch('/api/deck/'+id+'?force=1',{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)})).status;
""".replace("__PB__", json.dumps(PBLOCKS, ensure_ascii=False))
MAKE = MKPG + r"""if(sessionStorage.getItem('zpf-lang')===null) sessionStorage.setItem('zpf-lang',J(localStorage.getItem('nexa-lang')));
const SD=__SD__; const sf=(id)=>SD.slides[0].elements.find(e=>e.id===id); __SLL__
const PO=__PO__; const pf=(id)=>PO.find(o=>o.id===id); __PGL__
const HD=__HD__; const hf=(id)=>HD.sheets[0].drawings.find(x=>x.id===id); __SHL__
const gone=LSCLR(); const r={gone, a:await putD('zpf',SD), b:await putD('zpfpg',await mkPage('zpfpg','속성 마무리 시험 페이지',PO)), c:await putD('zpfsh',HD),
  b0:await putD('zpfpg0',await mkPage('zpfpg0','속성 마무리 시험 페이지 - 흐림 없음',__PO0__)), c0:await putD('zpfsh0',__HD0__)};
const pg=await SRV('zpfpg'), sh=await SRV('zpfsh'); r.kept=[((pg.objects||[]).find(o=>o.id==='GS')||{}).border, ((((sh.sheets||[])[0]||{}).drawings||[]).find(d=>d.id==='GS')||{}).border, ((pg.objects||[]).find(o=>o.id==='R2')||{}).link];
return (r.a===200&&r.b===200&&r.c===200&&r.b0===200&&r.c0===200&&!LSLEFT().length&&sessionStorage.getItem('zpf-lang')!==null&&J(r.kept[0])===J({w:2,dash:'sysDot'})&&J(r.kept[1])===J({w:2,dash:'sysDot'})&&r.kept[2]==='https://ext.example.com')||J(r);""".replace(
    "__SD__", json.dumps(SLIDE, ensure_ascii=False)).replace("__PO__", json.dumps(POBJS, ensure_ascii=False)).replace("__HD__", json.dumps(SHEETD, ensure_ascii=False)).replace(
    "__PO0__", json.dumps(POBJS0, ensure_ascii=False)).replace("__HD0__", json.dumps(SHEETD0, ensure_ascii=False)).replace(
    "__SLL__", links_js("sf", SL_LINKS)).replace("__PGL__", links_js("pf", PG_LINKS)).replace("__SHL__", links_js("hf", SH_LINKS))
DECKS = ["zpf", "zpfpg", "zpfsh", "zpfpg0", "zpfsh0"]
CLEAN = r"""if(window.__wo0) window.open=window.__wo0;
const v=JSON.parse(sessionStorage.getItem('zpf-lang')||'null'); if(v===null) localStorage.removeItem('nexa-lang'); else localStorage.setItem('nexa-lang',v); sessionStorage.removeItem('zpf-lang');
const del=async(id)=>{ const r=await fetch('/api/decks',{method:'POST',headers:{'Content-Type':'application/json'},body:J({action:'delete',id})}); let j=null; try{ j=await r.json(); }catch(e){} return !!(j&&j.ok); };
const IDS=__IDS__; const r={del:[]}; for(const id of IDS) r.del.push(await del(id)); r.gone=LSCLR(); r.lang=localStorage.getItem('nexa-lang'); r.ss=sessionStorage.getItem('zpf-lang');
const lst=await (await fetch('/api/decks',{cache:'no-store'})).text(); r.left=IDS.filter(id=>lst.includes('"'+id+'"')); r.ls=LSLEFT();
return (r.del.every(Boolean)&&!r.left.length&&!r.ls.length&&r.ss===null&&r.lang===v)||J(r);""".replace("__IDS__", json.dumps(DECKS))

URL = {"slide": lambda qs: f"/studio/?{qs}#zpf/1", "page": lambda qs: f"/studio/page.html?deck=zpfpg&{qs}", "sheet": lambda qs: f"/studio/sheet.html?deck=zpfsh&{qs}"}


def build():
    pages = [{"url": "/studio/#tbltest/1", "wait": 2500, "steps": [bare(
        "준비 - localStorage nexa-sizelock:* · nexa-alignTo:* · nexa-guides 지우기 · nexa-lang 처음 값 sessionStorage zpf-lang 에 · 시험 덱 다섯 PUT(zpf 슬라이드 · zpfpg 페이지 · zpfsh 시트 · zpfpg0 · zpfsh0 흐림 없음) · "
        "링크 R2 · R3 · LK · 서버가 GS 테두리 sysDot 을 그대로 받음", MAKE)]}]
    for a in ("slide", "page", "sheet"):
        pages.append({"url": URL[a]("lang=ko&pf=1"), "wait": 3000, "steps": ed_steps(a)})
        pages.append({"url": URL[a]("lang=ko&pf=2"), "wait": 3000, "steps": ed_reload(a)})
        pages.append({"url": URL[a]("lang=en"), "wait": 3000, "steps": ed_en(a)})
    pages.append({"url": "/studio/?h=2#tbltest/1", "wait": 2500, "steps": [bare("정리 - nexa-lang 되돌림 · 덱 다섯 지우기(휴지통) · localStorage 세 갈래 지우기 · zpf-lang 없음 · /api/decks 목록에 없음", CLEAN)]})
    return {"base": "http://127.0.0.1:5667", "timeout": 2400, "pages": pages}


if __name__ == "__main__":
    out = Path(sys.argv[sys.argv.index("--out") + 1]) if "--out" in sys.argv else SC / "propsfin_test.json"
    doc = build()
    out.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print("ok", out.name, sum(len(p["steps"]) for p in doc["pages"]), "단계")
