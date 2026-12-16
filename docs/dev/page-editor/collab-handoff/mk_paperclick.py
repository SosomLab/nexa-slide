# -*- coding: utf-8 -*-
"""paperclick_pg_test.json 생성기(초안) - 4967a8c 페이지 종이 빈 자리(#ed 밖 #paper) 누름 → 가장 가까운 글 문단에 커서.
실행: <python.exe> mk_paperclick.py [출력 경로]  (기본 = 이 파일 옆 paperclick_pg_test.json)
공용 머리(HEAD · tap · caretIn · undo · pasteBody)는 mk_clipword.py 의 것을 쓴다(같은 폴더).
누름 = elementFromPoint 로 그 자리가 #paper 자체인지 먼저 확인 → pointerdown · mousedown · pointerup · mouseup · click 을 그 요소에 dispatch
(코드는 mousedown 만 본다 - 나머지는 실제 브라우저 순서를 흉내 낼 뿐). 합성 이벤트는 브라우저 기본 동작(초점 이동)을 하지 않으므로
누르기 전에 초점을 빼 두고(blur) 처리기가 한 일만 본다."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mk_clipword import HEAD, BASE  # noqa: E402

DECK = "zpaperclk"     # 문단 3 + 가운데 표 + 글 상자 · 도형 (마지막 블록 = 문단)
DECK2 = "zpaperclk2"   # 마지막 블록 = 표

def P(i, t, **kw):
    return {"id": i, "type": "p", **kw, "runs": ([{"t": t}] if t else [])}

def C(i, t):
    return {"id": i, "blocks": [P("q" + i, t)]}

LONG = "긴 문단 " + " ".join(["줄바꿈이 되는 글자"] * 18) + " 끝"   # 100% 에서도 두 줄 이상(본문 너비 ≈ 160mm)
BLOCKS = [
    P("w01", "첫 문단 글"),
    P("w02", LONG),
    {"id": "t1", "type": "table", "cols": [50, 50], "rows": [
        {"id": "r1", "cells": [C("c11", "갑"), C("c12", "을")]},
        {"id": "r2", "cells": [C("c21", "병"), C("c22", "정")]}]},
    P("w03", "끝 문단 글"),
]
# 개체는 오른쪽 아래(본문 #ed 의 min-height 60mm 아래 · 단계 a 의 누름 자리 x = 본문 왼쪽 + 40px 와 겹치지 않게)
OBJECTS = [
    {"id": "PB", "type": "shape", "shape": "rect", "anchor": "w01", "rel": "page", "x": 130, "y": 110, "w": 40, "h": 15, "line": None,
     "blocks": [P("pb1", "글상자")]},
    {"id": "PS", "type": "shape", "shape": "rect", "anchor": "w01", "rel": "page", "x": 130, "y": 140, "w": 30, "h": 20,
     "fill": "#cccccc", "line": {"c": "#333333", "w": 1}},
]
BLOCKS2 = [
    P("v01", "표 앞 문단"),
    {"id": "t2", "type": "table", "cols": [50, 50], "rows": [
        {"id": "s1", "cells": [C("d11", "ㄱ"), C("d12", "ㄴ")]},
        {"id": "s2", "cells": [C("d21", "ㄷ"), C("d22", "ㄹ")]}]},
]

MAKE = ("const put=async(id,d)=>(await fetch('/api/deck/'+id,{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)})).status;\n"
        "const tp=await (await fetch('/api/deck/zzcmpage')).json();\n"
        "const p1={...tp,id:'" + DECK + "',title:'종이 누름',blocks:" + json.dumps(BLOCKS, ensure_ascii=False) + ",objects:" + json.dumps(OBJECTS, ensure_ascii=False) + "};\n"
        "const p2={...tp,id:'" + DECK2 + "',title:'종이 누름 표 끝',blocks:" + json.dumps(BLOCKS2, ensure_ascii=False) + ",objects:[]};\n"
        "delete p1.version; delete p2.version;\n"
        "const a=await put('" + DECK + "',p1), b=await put('" + DECK2 + "',p2);\n"
        "sessionStorage.clear();\n"
        "return (a===200&&b===200)||JSON.stringify({a,b,tp:Object.keys(tp)});")

# 이 시나리오에만 쓰는 도구 - 실제 좌표 누름 · 문단 줄 · 본문 선택 · 확대
TOOLS = r"""
const paper=()=>q('#paper'), edEl=()=>q('#ed'), pel=(id)=>q('#ed [data-id="'+id+'"]'), R=(el)=>el.getBoundingClientRect();
const tagOf=(el)=>!el?'null':(el.id?'#'+el.id:el.tagName.toLowerCase()+(el.className&&typeof el.className==='string'?'.'+el.className.trim().replace(/\s+/g,'.'):''))+(el.dataset&&el.dataset.id?'['+el.dataset.id+']':'');
const fire=(el,type,x,y,o)=>{const K=type.startsWith('pointer')?PointerEvent:MouseEvent;const ev=new K(type,{bubbles:true,cancelable:true,composed:true,view:window,button:0,buttons:/up|click/.test(type)?0:1,clientX:x,clientY:y,isPrimary:true,...(o||{})});el.dispatchEvent(ev);return ev;};
// (x,y) 를 실제로 누른다 - want 가 주어지면 그 자리의 맨 위 요소가 want 인지 먼저 본다(아니면 누르지 않고 miss)
const press=async(x,y,o,want)=>{const el=document.elementFromPoint(x,y);if(!el||(want&&el!==want))return {miss:true,tag:tagOf(el),x,y};
  fire(el,'pointerdown',x,y,o);const md=fire(el,'mousedown',x,y,o);fire(el,'pointerup',x,y,o);fire(el,'mouseup',x,y,o);fire(el,'click',x,y,o);await w(250);return {tag:tagOf(el),pd:md.defaultPrevented,x,y,el};};
// 화면 안으로 - y 가 창 밖이면 #scroll 을 굴려 가운데로(굴린 뒤 좌표를 다시 잰다)
const bring=async(fy)=>{let y=fy();if(y<40||y>innerHeight-40){q('#scroll').scrollTop+=y-innerHeight/2;await w(250);y=fy();}return y;};
const sel=()=>{const s=E.ed.selection();return s?{id:s.a.id,off:s.a.off,c:s.a.id===s.f.id&&s.a.off===s.f.off}:null;};
const len=(id)=>runsT(B().find(b=>b.id===id)||{}).length;
const blurAll=()=>{const a=document.activeElement;if(a&&a.blur)a.blur();getSelection().removeAllRanges();};
// 문단의 글자별 화면 상자 → 첫 줄 위치 · 둘째 줄 시작 오프셋(L1)
const lines=(bid)=>{const el=pel(bid);const tw=document.createTreeWalker(el,NodeFilter.SHOW_TEXT);const cs=[];let off=0,n;while((n=tw.nextNode())){for(let i=0;i<n.length;i++){const r=document.createRange();r.setStart(n,i);r.setEnd(n,i+1);const rc=r.getClientRects()[0];if(rc&&rc.height)cs.push({off:off+i,top:rc.top,bottom:rc.bottom});}off+=n.length;}
  if(!cs.length)return null;const t0=cs[0].top, c2=cs.find(c=>c.top>t0+3);return {y1:(cs[0].top+cs[0].bottom)/2,L1:c2?c2.off:-1,y2:c2?(c2.top+c2.bottom)/2:null};};
const zoomTo=async(v)=>{const s=q('#selZoom');if(s.value!==v){s.value=v;s.dispatchEvent(new Event('change',{bubbles:true}));}await until(()=>Math.abs((+paper().style.zoom||1)-(+v))<1e-3,3000);await w(900);};
// 단계 a(마지막 문단 아래 빈 자리 → 끝 문단 끝에 커서 → paste '붙임' → 실행 취소) - 단계 e(확대)에서 다시 쓴다
const stepA=async()=>{await esc(); S.csel=null; const b0=J(B());
  pel('w03').scrollIntoView({block:'center'}); await w(250);
  const x=R(edEl()).left+40, y=await bring(()=>Math.min(R(edEl()).bottom+30,R(paper()).bottom-10));
  blurAll(); const p=await press(x,y,{},paper()); if(p.miss) return {ok:false,why:'not #paper',p};
  const ae=document.activeElement===edEl(), s=sel(), L=len('w03'), atEnd=!!s&&s.id==='w03'&&s.off===L&&s.c;
  const r=await pasteBody({p:'붙임'}); await w(300); const t=runsT(B().find(b=>b.id==='w03')||{});
  await undo(1); const back=J(B())===b0;
  return {ok:p.pd&&ae&&atEnd&&t==='끝 문단 글붙임'&&back,pd:p.pd,tag:p.tag,ae,act:tagOf(document.activeElement),s,L,r,t,back,x,y};};
"""

def step(name, body, head=HEAD, **kw):
    s = {"name": name, "js": head + TOOLS + "\n" + body.strip()}
    s.update(kw)
    return s

HEAD2 = HEAD.replace('[data-id="w01"]', '[data-id="v01"]')
assert HEAD2 != HEAD

S1 = [
    step("0 배율 100% 로 맞춤(앞 시험이 남긴 nexaPageZoom 대비 - 원래 값은 sessionStorage pcZ0 에 둔다) · 개체 PB · PS 와 표 t1 이 그려짐",
         "sessionStorage.setItem('pcZ0',q('#selZoom').value); await zoomTo('1');\n"
         "return (!!oe('PB')&&!!oe('PS')&&!!pel('t1')&&+paper().style.zoom===1)||J({PB:!!oe('PB'),PS:!!oe('PS'),t1:!!pel('t1'),z:paper().style.zoom});"),
    step("a 마지막 문단(w03) 아래 종이 빈 자리(#ed 아래 · elementFromPoint = #paper) mousedown → 막음(preventDefault) · activeElement = #ed · 선택 = w03 끝(offset = 글 길이 · 접힘) → paste '붙임'(text/plain) → w03 = '끝 문단 글붙임' · 실행 취소 한 번에 제자리",
         "const r=await stepA(); return r.ok||J(r);"),
    step("b1 첫 문단(w01) 위 여백(종이 위 여백 · 같은 x) 누름 → w01 offset 0",
         "await esc(); pel('w01').scrollIntoView({block:'center'}); await w(250);\n"
         "const pr=R(paper()), r1=R(pel('w01')); const x=r1.left+30, y=Math.max(pr.top+4,r1.top-20);\n"
         "blurAll(); const p=await press(x,y,{},paper()); if(p.miss) return J({why:'not #paper',p,pr:pr.top,r1:r1.top});\n"
         "const s=sel(); return (p.pd&&document.activeElement===edEl()&&s&&s.id==='w01'&&s.off===0&&s.c)||J({pd:p.pd,act:tagOf(document.activeElement),s,x,y});"),
    step("b2 긴 문단(w02) 첫 줄 높이의 오른쪽 여백 누름 → w02 첫 줄 끝(둘째 줄 시작 L1 의 ±1 · 문단 끝 아님)",
         "await esc(); pel('w02').scrollIntoView({block:'center'}); await w(250);\n"
         "const ln=lines('w02'); if(!ln||ln.L1<0) return J({why:'w02 가 한 줄뿐',ln});\n"
         "const pr=R(paper()), er=R(edEl()); const sc=q('#scroll'), vr=Math.min(pr.right,R(sc).left+sc.clientWidth); const x=Math.min(vr-8,er.right+30), y=ln.y1;\n"
         "blurAll(); const p=await press(x,y,{},paper()); if(p.miss) return J({why:'not #paper',p,pr:pr.right,er:er.right});\n"
         "const s=sel(); return (p.pd&&document.activeElement===edEl()&&s&&s.id==='w02'&&s.c&&Math.abs(s.off-ln.L1)<=1&&s.off<len('w02'))||J({pd:p.pd,s,L1:ln.L1,len:len('w02'),x,y});"),
    step("b3 긴 문단(w02) 왼쪽 여백(본문 왼쪽 - 40px · 표 행 고르기 22px 구역 밖) 첫 줄 → offset 0 / 둘째 줄 → 둘째 줄 처음(L1 ±1)",
         "await esc(); pel('w02').scrollIntoView({block:'center'}); await w(250);\n"
         "const ln=lines('w02'); if(!ln||ln.L1<0) return J({why:'w02 가 한 줄뿐',ln});\n"
         "const pr=R(paper()), er=R(edEl()); const x=Math.max(pr.left+4,er.left-40);\n"
         "blurAll(); const p1=await press(x,ln.y1,{},paper()); if(p1.miss) return J({why:'not #paper(1)',p1}); const s1=sel();\n"
         "blurAll(); const p2=await press(x,ln.y2,{},paper()); if(p2.miss) return J({why:'not #paper(2)',p2}); const s2=sel();\n"
         "const ok=p1.pd&&p2.pd&&s1&&s1.id==='w02'&&s1.off===0&&s1.c&&s2&&s2.id==='w02'&&s2.c&&Math.abs(s2.off-ln.L1)<=1;\n"
         "return ok||J({s1,s2,L1:ln.L1,x,y1:ln.y1,y2:ln.y2});"),
    step("b4 한 줄 문단(w01) 오른쪽 여백 누름 → w01 끝(offset = 글 길이)",
         "await esc(); pel('w01').scrollIntoView({block:'center'}); await w(250);\n"
         "const ln=lines('w01'), pr=R(paper()), er=R(edEl()); const sc=q('#scroll'), vr=Math.min(pr.right,R(sc).left+sc.clientWidth); const x=Math.min(vr-8,er.right+30);\n"
         "blurAll(); const p=await press(x,ln.y1,{},paper()); if(p.miss) return J({why:'not #paper',p});\n"
         "const s=sel(); return (p.pd&&s&&s.id==='w01'&&s.off===len('w01')&&s.c)||J({pd:p.pd,s,len:len('w01')});"),
    step("c1 표 t1 왼쪽 22px 구역(표 왼쪽 - 10px · 둘째 행 가운데) 누름 → 행 고르기 그대로(S.csel.line.what = row · 칸 c21 · c22) · 본문 커서(w01 2) 안 옮김 · Esc 로 풀림",
         "await esc(); S.csel=null; await caretIn('w01',2); pel('t1').scrollIntoView({block:'center'}); await w(250);\n"
         "const tr=q('#ed tr[data-id=\"r2\"]'), tb=R(pel('t1')), rr=R(tr); const x=tb.left-10, y=(rr.top+rr.bottom)/2;\n"
         "const p=await press(x,y,{}); if(p.miss) return J({why:'miss',p});\n"
         "const cs=S.csel, s=sel(), act=document.activeElement, inCell=!!(act&&act.closest&&act.closest('.pg-cell'));\n"
         "const ok=p.pd&&!!cs&&cs.tid==='t1'&&cs.line&&cs.line.what==='row'&&J([...cs.ids].sort())===J(['c21','c22'])&&qa('#ed .pg-csel').length===2&&(!s||(s.id==='w01'&&s.off===2));\n"
         "KD('Escape',{},document.activeElement||document.body); await w(200); const off=!S.csel&&!qa('#ed .pg-csel').length;\n"  # 범위 Esc 는 칸(.pg-cell)의 keydown(tableKey)이 받는다
         "return (ok&&off)||J({pd:p.pd,tag:p.tag,cs,s,inCell,act:tagOf(act),off,x,y});"),
    step("d1 칸 범위(행 고르기 r1)를 고른 채 마지막 문단 아래 빈 자리 누름 → 범위 풀림(S.csel 없음 · .pg-csel 없음) · 커서 = w03 끝",
         "await esc(); S.csel=null; pel('t1').scrollIntoView({block:'center'}); await w(250);\n"
         "const tb=R(pel('t1')), rr=R(q('#ed tr[data-id=\"r1\"]')); const p0=await press(tb.left-10,(rr.top+rr.bottom)/2,{}); const had=!!S.csel&&qa('#ed .pg-csel').length>0;\n"
         "pel('w03').scrollIntoView({block:'center'}); await w(250);\n"
         "const x=R(edEl()).left+40, y=await bring(()=>Math.min(R(edEl()).bottom+30,R(paper()).bottom-10));\n"
         "const p=await press(x,y,{},paper()); if(p.miss) return J({why:'not #paper',p});\n"
         "const s=sel(), gone=!S.csel&&!qa('#ed .pg-csel').length;\n"
         "return (had&&p.pd&&gone&&s&&s.id==='w03'&&s.off===len('w03'))||J({had,p0:p0.tag,pd:p.pd,gone,csel:S.csel,s});"),
    step("d2 Alt 를 누른 채 마지막 문단 아래 빈 자리 누름 → 처리 안 함(막지 않음) · 본문 커서(w01 2) 그대로 · Ctrl · Shift 도 같음",
         "await esc(); S.csel=null; const out={};\n"
         "for(const k of ['altKey','ctrlKey','shiftKey']){await caretIn('w01',2); pel('w03').scrollIntoView({block:'center'}); await w(200);\n"
         "  const x=R(edEl()).left+40, y=await bring(()=>Math.min(R(edEl()).bottom+30,R(paper()).bottom-10));\n"
         "  const p=await press(x,y,{[k]:true},paper()); if(p.miss){out[k]={miss:p.tag};continue;} const s=sel(); out[k]={pd:p.pd,s,ok:!p.pd&&!!s&&s.id==='w01'&&s.off===2};}\n"
         "return Object.values(out).every(v=>v.ok)||J(out);"),
    step("d3 도형 PS(글 없음) 가운데 누름 → 그 자리 맨 위 = 개체(#paper 아님) · 개체 선택(S.obj = PS) · 본문 커서(w01 2) 안 옮김 · Esc",
         "await esc(); S.csel=null; await caretIn('w01',2); oe('PS').scrollIntoView({block:'center'}); await w(250);\n"
         "const r=R(oe('PS')); const p=await press(r.left+r.width/2,r.top+r.height/2,{}); if(p.miss) return J({why:'miss',p});\n"
         "const onObj=!!(p.el&&p.el.closest&&p.el.closest('.pg-obj[data-id=\"PS\"]')), s=sel(), o=S.obj;\n"
         "await esc(); return (onObj&&o==='PS'&&(!s||(s.id==='w01'&&s.off===2)))||J({tag:p.tag,onObj,obj:o,s});"),
    step("d4 글 상자 PB 테두리 쪽(왼쪽 + 3px · 세로 가운데) 누름 → 그 자리 맨 위 = 개체 PB(#paper 아님) · 개체 선택(S.obj = PB) 또는 상자 글 편집(초점이 PB 본문) · 본문 커서가 w03 등으로 옮겨지지 않음 · Esc",
         "await esc(); S.csel=null; await caretIn('w01',2); oe('PB').scrollIntoView({block:'center'}); await w(250);\n"
         "const r=R(oe('PB')); const p=await press(r.left+3,r.top+r.height/2,{}); if(p.miss) return J({why:'miss',p});\n"
         "const onObj=!!(p.el&&p.el.closest&&p.el.closest('.pg-obj[data-id=\"PB\"]')), o=S.obj, act=document.activeElement, inBox=!!(act&&act.closest&&act.closest('.pg-obj[data-id=\"PB\"]'));\n"
         "const s=E.ed.selection(); const moved=!!s&&!(s.a.id==='w01'&&s.a.off===2);\n"
         "await esc(); return (onObj&&(o==='PB'||inBox)&&!moved)||J({tag:p.tag,onObj,obj:o,inBox,act:tagOf(act),s,moved});"),
    step("e 확대 150%(#selZoom = 1.5 · change) 에서 a 와 같음(마지막 문단 아래 → w03 끝 → paste '붙임' → 실행 취소) · 원래 배율(pcZ0)로 되돌림",
         "await zoomTo('1.5'); const r=await stepA(); const z0=sessionStorage.getItem('pcZ0')||'1'; await zoomTo(z0);\n"
         "return (r.ok&&q('#selZoom').value===z0)||J({r,z0,z:paper().style.zoom});"),
    step("(쪽 끝) 늦춰 저장이 끝날 때까지 기다림(S.dirty 풀림 - beforeunload 경고 방지)",
         "const ok=await until(()=>!S.dirty&&!S.saving,15000); return ok?true:'dirty 가 풀리지 않음';"),
]

S2 = [
    step("c2 마지막 블록이 표(t2)인 문서 - 표 아래 종이 빈 자리 누름 → 아무 일 없음(막지 않음 · 초점 · 본문 선택 그대로 · 칸 범위 안 생김 · 문서 그대로)",
         "await esc(); S.csel=null; await caretIn('v01',1); const b0=J(B()), act0=document.activeElement;\n"
         "pel('t2').scrollIntoView({block:'center'}); await w(250);\n"
         "const x=R(edEl()).left+40, y=await bring(()=>Math.min(R(edEl()).bottom+30,R(paper()).bottom-10));\n"
         "const p=await press(x,y,{},paper()); if(p.miss) return J({why:'not #paper',p});\n"
         "const s=sel(); const ok=!p.pd&&document.activeElement===act0&&!!s&&s.id==='v01'&&s.off===1&&s.c&&!S.csel&&J(B())===b0;\n"
         "return ok||J({pd:p.pd,act:tagOf(document.activeElement),act0:tagOf(act0),s,csel:S.csel,same:J(B())===b0});",
         head=HEAD2),
    step("(쪽 끝) 늦춰 저장이 끝날 때까지 기다림(S.dirty 풀림 - beforeunload 경고 방지)",
         "const ok=await until(()=>!S.dirty&&!S.saving,15000); return ok?true:'dirty 가 풀리지 않음';", head=HEAD2),
]

SCN = {
    "base": BASE,
    "pages": [
        {"url": "/studio/#tbltest/1", "wait": 2500, "steps": [{"name": "종이 누름 시험 문서 만들기(페이지 " + DECK + " · " + DECK2 + " - zzcmpage 를 본뜸)", "js": MAKE}]},
        {"url": "/studio/page.html?deck=" + DECK, "wait": 2500, "steps": S1},
        {"url": "/studio/page.html?deck=" + DECK2, "wait": 2500, "steps": S2},
    ],
}

if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "paperclick_pg_test.json")
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        json.dump(SCN, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print(out, sum(len(p["steps"]) for p in SCN["pages"]), "단계")
