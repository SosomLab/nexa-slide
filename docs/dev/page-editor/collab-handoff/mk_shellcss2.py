# PG-012 공용 스타일 남은 차이(0.26.5 후보 · 개발 1647560 + 457590f) → studio/tests/scenarios/shellcss2_test.json
# 세 화면(페이지 · 시트 · 슬라이드)의 계산 스타일을 localStorage 'zsc2' 에 모아 마지막 화면(슬라이드)에서 대조한다.
# ① 서식 도구줄(#tools · #ftb) 한 줄 · gap 2px · 자식 flex none · select 3px 4px · 모서리 6 ② 구분선(.sep · .vsep) 같은 모양 ·
# ③ 슬라이드 nexa-side.css · 변경 칩 .chip.sm 여백 · 추가/삭제 배지 색 ④ 슬라이드 패널 spanel scroll · 4px 12px 30px ⑤ 페이지 #side 칩 색 = 공용 규칙.
# 화면에 없는 꼴(변경 묶음 · 배지 · 동작 단추)은 옆 패널 안에 nexa-side.js 와 같은 구조로 잠깐 만들어 재고 지운다.
# 덱 = zsc2(슬라이드) · zsc2p(페이지 - zzcmpage 꼴 복사) · zsc2s(시트) - 이 시나리오 전용. 단계 이름에 '(info)' = 판정 없이 덤프.
import json
from pathlib import Path

OUT = Path(__file__).resolve().parents[4] / "studio" / "tests" / "scenarios" / "shellcss2_test.json"

SLIDE = {"title": "공용 스타일 2", "slides": [{"id": "s1", "elements": [
    {"id": "t1", "type": "text", "x": 60, "y": 40, "w": 400, "h": 60, "text": "글 상자", "size": 24}]}]}
SHEET = {"id": "zsc2s", "title": "공용 스타일 2 시트", "kind": "sheet", "slides": [], "sheets": [{"id": "t01", "name": "S", "cells": {"A1": "가", "B2": "나"}}]}

MAKE = r"""const put=async(id,d)=>(await fetch('/api/deck/'+id,{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)})).status;
const tp=await (await fetch('/api/deck/zzcmpage')).json(); delete tp.version;
const page={...tp,id:'zsc2p',title:'공용 스타일 2 페이지',blocks:[{id:'b01',type:'p',runs:[{t:'첫 문단'}]},{id:'b02',type:'p',runs:[{t:'둘째 문단'}]}],objects:[]}; delete page.comments;
const st=[await put('zsc2',%s), await put('zsc2p',page), await put('zsc2s',%s)]; localStorage.removeItem('zsc2');
return st.every(x=>x===200)||JSON.stringify(st);""" % (json.dumps(SLIDE, ensure_ascii=False), json.dumps(SHEET, ensure_ascii=False))

H = r"""const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s); const qa=(s)=>[...document.querySelectorAll(s)]; const J=(o)=>JSON.stringify(o);
const ST=(e,ps)=>{ if(!e) return null; const c=getComputedStyle(e); const o={}; for(const p of ps) o[p]=c.getPropertyValue(p); return o; };
const SAVE=(k,v)=>{ const a=JSON.parse(localStorage.getItem('zsc2')||'{}'); a[k]=v; localStorage.setItem('zsc2',J(a)); };
const LOAD=()=>JSON.parse(localStorage.getItem('zsc2')||'{}');
const DIFF=(a,b,tag)=>{ if(!a||!b) return [(tag||'')+'없음']; return Object.keys(a).filter(k=>a[k]!==b[k]).map(k=>(tag||'')+k+':'+a[k]+'≠'+b[k]); };
const PAD=['padding-top','padding-right','padding-bottom','padding-left'];
const TOOLS=(sel)=>{ const T=q(sel); if(!T) return null; const c=getComputedStyle(T); const kids=[...T.children]; const badK=kids.filter(e=>{const s=getComputedStyle(e); return s.flexGrow!=='0'||s.flexShrink!=='0';}).map(e=>e.tagName+'#'+e.id+'.'+e.className+':'+getComputedStyle(e).flexGrow+'/'+getComputedStyle(e).flexShrink).slice(0,6);
  const sels=[...T.querySelectorAll('select')].filter(s=>!s.classList.contains('nx-size-list')); const selSt=sels.map(s=>{const k=getComputedStyle(s); return [s.id||s.dataset.f||s.className||s.title, k.paddingTop+' '+k.paddingRight+' '+k.paddingBottom+' '+k.paddingLeft, k.borderTopLeftRadius+' '+k.borderBottomRightRadius];});
  return {display:c.display, wrap:c.flexWrap, rowGap:c.rowGap, colGap:c.columnGap, nKids:kids.length, badK, nSel:sels.length, sel0:selSt[0]||null, badSel:selSt.filter(x=>x[1]!=='3px 4px 3px 4px'||x[2]!=='6px 6px')}; };
const TOOLS_OK=(t)=>t&&t.display==='flex'&&t.wrap==='nowrap'&&t.rowGap==='2px'&&t.colGap==='2px'&&t.nKids>3&&t.badK.length===0&&t.nSel>0&&t.badSel.length===0;
const SEP=(sel)=>{ const e=qa(sel).find(x=>x.getBoundingClientRect().height>0); if(!e) return null; const p=e.parentElement, pc=getComputedStyle(p); const ph=p.clientHeight-parseFloat(pc.paddingTop)-parseFloat(pc.paddingBottom);
  return {st:ST(e,['width','background-color','margin-top','margin-right','margin-bottom','margin-left','align-self','flex-grow','flex-shrink']), h:Math.round(e.getBoundingClientRect().height*10)/10, ph:Math.round(ph*10)/10, n:qa(sel).length}; };
const tmp=(html,host)=>{ const d=document.createElement('div'); d.style.cssText='position:fixed;left:0;top:0;width:360px;visibility:hidden;z-index:-1'; d.innerHTML=html; (host||document.body).appendChild(d); return d; };
const SIDE=(host)=>{ const d=tmp('<div class="sec"><div class="chg-acts"><button class="chip sm" data-x="a0">a</button><button class="chip sm on" data-x="a1">b</button></div><button class="chip sm" data-x="p0">c</button><button class="chip sm primary" data-x="p1">d</button></div>'
  +'<div class="chg-rec on"><div class="chg-h"><b>t</b><button class="chip sm chg-tg" data-x="tg">숨기기</button></div><div class="chg-it"><span class="k k-add 추가" data-x="add">추가</span> <span class="k k-del 삭제" data-x="del">삭제</span> <span class="k  수정" data-x="mod">수정</span></div></div>'
  +'<div class="chg-rec"><div class="chg-h"><b>t</b><button class="chip sm chg-tg" data-x="tg0">표시</button></div></div>',host);
  const X=(k)=>d.querySelector('[data-x="'+k+'"]'); const C=['background-color','color']; const B=['background-color','color','font-size','padding-top','padding-left','border-top-left-radius'];
  const o={tg:ST(X('tg'),[...PAD,'font-size',...C]), tg0:ST(X('tg0'),[...PAD,'font-size']), add:ST(X('add'),B), del:ST(X('del'),B), mod:ST(X('mod'),B), act0:ST(X('a0'),C), act1:ST(X('a1'),C), plain:ST(X('p0'),C), prim:ST(X('p1'),C)}; d.remove(); return o; };
const RGB=(v)=>{ v=String(v).trim(); const m=v.match(/^#([0-9a-f]{2})([0-9a-f]{2})([0-9a-f]{2})$/i); return m?'rgb('+parseInt(m[1],16)+', '+parseInt(m[2],16)+', '+parseInt(m[3],16)+')':v; };
const VAR=(n)=>RGB(getComputedStyle(document.documentElement).getPropertyValue(n));
const SPAN=()=>{ const e=q('#side .spanel.scroll')||q('.spanel.scroll'); return e?ST(e,PAD):null; };
"""

PG0 = H + "await until(()=>window.NexaPageEditor&&document.body.dataset.ready==='1'&&q('#sideTabs > button')&&q('#tools'),20000); await w(600);\n"
PG = [
    dict(name="  (info) 페이지 도구줄 · 구분선 · 옆 패널 칩 · 배지 · 패널 여백", js=PG0 +
         "const v={tools:TOOLS('#tools'), sep:SEP('#tools > .sep'), side:SIDE(q('#side')), span:SPAN(), vars:{ink:VAR('--ink'),p:VAR('--p'),tone:VAR('--tone'),tone2:VAR('--tone2'),ok:VAR('--ok'),okc:VAR('--okc')}}; SAVE('page',v); return J(v);", dump=True),
    dict(name="① 페이지 #tools - display flex · nowrap · gap 2px · 자식 flex 0 0 · select 패딩 3px 4px · 모서리 6px",
         js=PG0 + "const t=LOAD().page.tools; return TOOLS_OK(t)||J(t);"),
    dict(name="⑨ 페이지 #side 칩 색 = 공용 규칙(nexa-shell .chip/.primary · nexa-side .chg-acts/.chg-tg) - 지운 #side button.chip 이 덮지 않음",
         js=PG0 + "const a=LOAD().page, s=a.side, v=a.vars; const want={act0:{'background-color':v.tone2,color:v.ink},act1:{'background-color':v.ink,color:'rgb(255, 255, 255)'},plain:{'background-color':v.tone,color:v.ink},prim:{'background-color':v.p,color:'rgb(255, 255, 255)'}};\n"
            "const d=[...DIFF(want.act0,s.act0,'act0.'),...DIFF(want.act1,s.act1,'act1.'),...DIFF(want.plain,s.plain,'plain.'),...DIFF(want.prim,s.prim,'prim.')]; const tgOn=s.tg['background-color']==='rgb(214, 227, 255)'&&s.tg.color==='rgb(11, 46, 107)';\n"
            "return d.length===0&&tgOn&&v.tone!==v.tone2||J({d,tg:s.tg,vars:v});"),
]

SH0 = H + "await until(()=>q('#sideTabs > button')&&q('#side')&&q('#tools select'),15000); await w(800);\n"
SH = [
    dict(name="  (info) 시트 도구줄 · 구분선 · 옆 패널 칩 · 배지 · 패널 여백", js=SH0 +
         "const v={tools:TOOLS('#tools'), sep:SEP('#tools .vsep, #tools .sep'), side:SIDE(q('#side')), span:SPAN()}; SAVE('sheet',v); return J(v);", dump=True),
    dict(name="② 시트 #tools - display flex · nowrap · gap 2px · 자식 flex 0 0 · select 패딩 3px 4px · 모서리 6px(전 3px 6px · 8px)",
         js=SH0 + "const t=LOAD().sheet.tools; return TOOLS_OK(t)||J(t);"),
]

# 슬라이드 - 요소 가운데 실제 클릭(CDP) - mk_colorunify.py 와 같은 꼴
CLICK = lambda sel: ("const d=document.querySelector('" + sel + "'); const r=d.getBoundingClientRect(); const x=r.left+r.width/2, y=r.top+r.height/2;"
                     " return JSON.stringify([{method:'Input.dispatchMouseEvent',params:{type:'mousePressed',x,y,button:'left',clickCount:1}},{method:'Input.dispatchMouseEvent',params:{type:'mouseReleased',x,y,button:'left',clickCount:1},wait:400}]);")
EL = lambda i: "#stage [data-id=\\\"" + i + "\\\"]"
SL0 = H + "await until(()=>window.NexaStudioLink&&q('#stage [data-id=\"t1\"]')&&q('#right .tabs > button'),15000); await w(300); const S=window.NexaStudioLink.S;\n"
SL = [
    dict(name="  (준비) 글 상자 t1 고르기 - 서식 줄(#ftb) 보임", cdpJs=CLICK(EL("t1")),
         js=SL0 + "await until(()=>q('#ftb.show'),3000); return S.sel==='t1'&&!!q('#ftb.show')||J({sel:S.sel,show:!!q('#ftb.show')});"),
    dict(name="  (info) 슬라이드 서식 줄 · 구분선 · 변경 패널 칩 · 배지 · 패널", js=SL0 +
         "const links=qa('link[rel=stylesheet]').map(l=>l.getAttribute('href')); const P=['tab-props','tab-cmts','tab-hist','tab-chg'].map(id=>{const e=q('#'+id); return e?{id,cls:e.className,pad:ST(e,PAD)}:{id,none:1};});\n"
         "const v={tools:TOOLS('#ftb'), sep:SEP('#ftb .vsep'), side:SIDE(q('#tab-chg')), links, panels:P, propsDisp:getComputedStyle(q('#tab-props')).display}; SAVE('slide',v); return J(v);", dump=True),
    dict(name="③ 슬라이드 #ftb - display flex · nowrap · gap 2px(전 1px) · 자식 flex 0 0 · select 패딩 3px 4px · 모서리 6px(전 7px)",
         js=SL0 + "const t=LOAD().slide.tools; return TOOLS_OK(t)||J(t);"),
    dict(name="④ 구분선 - 페이지 .sep · 시트 .vsep · 슬라이드 .vsep 계산 스타일 같음(폭 1 · 색 · 여백 4 · stretch) · 높이 = 각 도구줄 안쪽 높이 - 8",
         js=SL0 + "const a=LOAD(); const s=[a.page.sep,a.sheet.sep,a.slide.sep]; if(s.some(x=>!x)) return J({miss:s.map(x=>!!x)}); const d=[...DIFF(s[2].st,s[0].st,'page.'),...DIFF(s[2].st,s[1].st,'sheet.')];\n"
            "const hOk=s.every(x=>Math.abs(x.h-(x.ph-8))<=1); return d.length===0&&s[2].st.width==='1px'&&s[2].st['margin-left']==='4px'&&s[2].st['margin-top']==='4px'&&s[2].st['align-self']==='stretch'&&hOk||J({d,h:s.map(x=>[x.h,x.ph]),st:s[2].st});"),
    dict(name="⑤ 슬라이드가 nexa-side.css 를 실음 - nexa-shell.css 다음",
         js=SL0 + "const l=LOAD().slide.links; const i=l.findIndex(h=>/nexa-shell\\.css/.test(h)), j=l.findIndex(h=>/nexa-side\\.css/.test(h)); return i>=0&&j>i||J(l);"),
    dict(name="⑥ 변경 칩 .chip.sm.chg-tg 여백 · 글자 크기 = 페이지 · 시트와 같음(3px 10px · 전 슬라이드 2px) · 켠 묶음 색도 같음",
         js=SL0 + "const a=LOAD(); const P=(k)=>a[k].side; const d=[...DIFF(P('page').tg,P('slide').tg,'page.'),...DIFF(P('sheet').tg,P('slide').tg,'sheet.'),...DIFF(P('page').tg0,P('slide').tg0,'page0.')]; const t=P('slide').tg;\n"
            "return d.length===0&&t['padding-top']==='3px'&&t['padding-left']==='10px'&&t['padding-right']==='10px'||J({d,slide:t});"),
    dict(name="⑦ 추가/삭제 배지(.k.k-add · .k.k-del) · 수정 배지 - 슬라이드 = 페이지 = 시트(색 · 크기 · 여백) · 추가 ≠ 삭제 ≠ 수정",
         js=SL0 + "const a=LOAD(); const d=[]; for(const k of ['add','del','mod']){ d.push(...DIFF(a.page.side[k],a.slide.side[k],'page.'+k+'.'),...DIFF(a.sheet.side[k],a.slide.side[k],'sheet.'+k+'.')); } const s=a.slide.side;\n"
            "const bg=[s.add,s.del,s.mod].map(x=>x['background-color']); return d.length===0&&new Set(bg).size===3&&s.del.color==='rgb(147, 0, 10)'&&s.del['background-color']==='rgb(255, 218, 214)'||J({d,bg,del:s.del,add:s.add});"),
    dict(name="⑧ 슬라이드 속성 · 댓글 · 기록 · 변경 패널 = class spanel scroll · padding 4px 12px 30px(= 페이지 · 시트 .spanel.scroll) · 속성 패널 보임",
         js=SL0 + "const a=LOAD(); const P=a.slide.panels; const bad=P.filter(p=>p.none||!/\\bpanel\\b/.test(p.cls)||!/\\bspanel\\b/.test(p.cls)||!/\\bscroll\\b/.test(p.cls)||p.pad['padding-top']!=='4px'||p.pad['padding-right']!=='12px'||p.pad['padding-bottom']!=='30px'||p.pad['padding-left']!=='12px');\n"
            "const d=[...DIFF(P[0].pad,a.page.span,'page.'),...DIFF(P[0].pad,a.sheet.span,'sheet.')]; return bad.length===0&&d.length===0&&a.slide.propsDisp==='block'||J({bad,d,disp:a.slide.propsDisp});"),
    dict(name="  (정리) 비교 값 지움", js=H + "localStorage.removeItem('zsc2'); return 'ok';", dump=True),
]

doc = {"base": "http://127.0.0.1:5667", "timeout": 300, "pages": [
    {"url": "/studio/#tbltest/1", "wait": 2500, "steps": [{"name": "덱 만들기 - zsc2(슬라이드 · 글 상자 t1) · zsc2p(페이지) · zsc2s(시트)", "js": MAKE}]},
    {"url": "/studio/page.html?deck=zsc2p", "wait": 3000, "steps": PG},
    {"url": "/studio/sheet.html?deck=zsc2s", "wait": 3000, "steps": SH},
    {"url": "/studio/#zsc2/1", "wait": 3000, "steps": SL},
]}
OUT.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
print("ok", OUT)
