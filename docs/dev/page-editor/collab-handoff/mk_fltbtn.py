# fltbtn_test.json 만들기 - 시트 필터 ▼ · 유효성 ▼ · 목록 밖 값 표지를 칸(td) 안으로(개발 7d061c5 · dc70c4e)
#   → studio/tests/scenarios/fltbtn_test.json
# 사용자 보고(2026-12-20): 틀 고정 시트에서 스크롤할 때 필터 ▼ 가 딸려 움직였다가 머리 행으로 돌아옴.
#   원인 = 단추가 격자 위 겹층(#gridIn > #fltLay · 절대 좌표)이고 scroll 이벤트로 좌표를 되돌려 한 프레임 밀려 보임.
#   고친 뒤 = 단추가 머리 행 td 안(right · bottom) - sticky 칸과 한 몸이라 scrollTop 을 바꾼 **같은 동기 코드 안에서** 칸과의 rect 차가 그대로여야 한다(①).
# 덱 zfltbtn 을 새로 만든다(PUT · mk_sheetundo.py 방식) - 탭 둘: 고정(freeze C6 · 필터 A5:G79 · 유효성 셋 · 1200행 = 가상 스크롤) / 보통(고정 없음 · 같은 필터)
# 끝에서 실행 취소로 처음(탭 JSON 이 불러온 때와 같음). 콘솔 오류는 실행기(smoke.js)가 쪽마다 본다.
# python mk_fltbtn.py [--out <json>]
import json
import sys
from pathlib import Path

SC = Path(__file__).resolve().parents[4] / "studio" / "tests" / "scenarios"
COLS = "ABCDEFG"


def tab(tid, name, freeze=None, extra=None, dv=None):
    cells = {"A1": "제목"}
    for i, L in enumerate(COLS):
        cells[L + "5"] = "머리" + L
        for r in range(6, 80):
            cells[f"{L}{r}"] = r * 10 + i
    cells.update(extra or {})
    t = {"id": tid, "name": name, "size": {"rows": 1200, "cols": 30}, "cells": cells, "filter": {"ref": "A5:G79"}}
    if freeze:
        t["freeze"] = freeze
    if dv:
        t["validations"] = dv
    return t


DECK = {"id": "zfltbtn", "title": "필터 단추 칸 안", "kind": "sheet", "slides": [], "sheets": [
    tab("t1", "고정", "C6",
        {"H6": "대기", "H7": {"v": "없는값", "note": "메모 표지"}, "H8": "진행", "B3": "예", "F3": "모름"},
        [{"range": "D5", "list": ["머리D", "기타"]}, {"range": "H6:H20", "list": ["대기", "진행", "완료"]}, {"range": "B3 F3", "list": ["예", "아니오"]}]),
    tab("t2", "보통"),
]}
make = r"""const put=async(id,d)=>(await fetch('/api/deck/'+id+'?force=1',{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)})).status;
const a=await put('zfltbtn',%s);
return a===200||'put '+a;""" % json.dumps(DECK, ensure_ascii=False)

# 모든 단계 머리 - 잰 값은 실패 때 J({...}) 로 모두 내보낸다
PRE = r"""const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s), qa=(s)=>[...document.querySelectorAll(s)]; const J=(o)=>JSON.stringify(o); const R2=(v)=>Math.round(v*100)/100;
await until(()=>window.NexaSheet&&NexaSheet.S&&NexaSheet.S.deck&&NexaSheet.S.deck.sheets&&q('#grid tbody')&&window.NexaSheetX,15000);
const N=window.NexaSheet, X=N.x, S=N.S, XX=window.NexaSheetX, W=q('#gridWrap');
const td=(r,c)=>q(`#grid td[data-r="${r}"][data-c="${c}"]`), fl=(c)=>q(`#fltLay .flt[data-fc="${c}"]`), DV=()=>q('#dvBtn');
const rc=(e)=>{ const b=e.getBoundingClientRect(); return {l:R2(b.left),t:R2(b.top),r:R2(b.right),b:R2(b.bottom),w:R2(b.width),h:R2(b.height)}; };
const off=(b,t)=>{ const a=b.getBoundingClientRect(), k=t.getBoundingClientRect(); return [k.right-a.right, k.bottom-a.bottom]; };
const inside=(b,t)=>{ const a=b.getBoundingClientRect(), k=t.getBoundingClientRect(); return a.left>=k.left-0.01&&a.top>=k.top-0.01&&a.right<=k.right+0.01&&a.bottom<=k.bottom+0.01; };
const lab=(b)=>{ const a=b.getBoundingClientRect(), cx=a.left+a.width/2, cy=a.top+a.height/2, g=W.getBoundingClientRect(); if(cx<g.left||cy<g.top||cx>g.left+W.clientWidth||cy>g.top+W.clientHeight) return 'out'; const e=document.elementFromPoint(cx,cy); if(!e) return 'none'; if(e===b||b.contains(e)) return 'self'; if(e===q('#editor')) return 'editor'; const t=e.closest('td'); if(t&&t.classList.contains('fz')) return 'fz:'+t.dataset.r+','+t.dataset.c; if(e.closest('th')) return 'th'; return (e.tagName+'.'+e.className+'#'+e.id).slice(0,40); };
const toTab=async(id)=>{ const i=S.deck.sheets.findIndex(s=>s.id===id); if(S.ti!==i){ X.switchTab(i); await w(600); } };
const scr=async(l,t)=>{ W.scrollLeft=l; W.scrollTop=t; W.dispatchEvent(new Event('scroll')); await w(400); };
const btns=()=>qa('#fltLay .flt').map(b=>{ const t=b.parentElement, o=off(b,t); return {fc:b.dataset.fc, p:t.tagName+(t.dataset.r!=null?'@'+t.dataset.r+','+t.dataset.c:''), fh:t.classList.contains('fh'), o:[R2(o[0]),R2(o[1])], hit:lab(b)}; });
const undoTo=async(n)=>{ for(let i=0;i<60&&S.undo.length>n;i++){ q('#undoBtn').click(); await w(150); } return S.undo.length; };
"""
P = r"""const P=(type,x,y,o)=>({method:'Input.dispatchMouseEvent',params:Object.assign({type,x:Math.round(x),y:Math.round(y),button:type==='mouseMoved'?'none':'left',buttons:0,clickCount:1,modifiers:0},o||{}),wait:40});
const mid=(e)=>{ const b=e.getBoundingClientRect(); return [b.left+b.width/2,b.top+b.height/2]; };
"""


def key(k, code, vk, mods=0, typ="rawKeyDown", text=None):
    d = {"type": typ, "key": k, "code": code, "windowsVirtualKeyCode": vk, "modifiers": mods}
    if text:
        d["text"] = text
    up = {"type": "keyUp", "key": k, "code": code, "windowsVirtualKeyCode": vk, "modifiers": mods}
    return [{"method": "Input.dispatchKeyEvent", "params": d, "wait": 40}, {"method": "Input.dispatchKeyEvent", "params": up, "wait": 250}]


ESC = key("Escape", "Escape", 27)

STEPS = []


def step(name, js, **k):
    STEPS.append(dict({"name": name, "js": PRE + js}, **k))


# 0 준비
step("준비 - 덱 zfltbtn 고정 탭(freeze C6 · 필터 A5:G79) · 확대 1 · 스크롤 0 → 단추 7개가 모두 머리 행(5행 · r4) td.fh 안 · tbody id fltLay · 칸 오른쪽 아래 1px 안(fzc 경계 B 포함) · 가운데를 누르면 단추 · 처음 탭 JSON 을 기억",
     r"""await toTab('t1'); N.setZoom(1); await w(500); await scr(0,0);
window.__fb0=J(S.deck.sheets); window.__fbU0=S.undo.length;
const f=btns(), tb=q('#grid tbody');
const ok=f.length===7&&f.every((b,i)=>b.fc===String(i)&&b.p==='TD@4,'+i&&b.fh&&Math.round(b.o[0])===1&&Math.round(b.o[1])===1&&(b.hit==='self'||b.hit==='out'))&&f.slice(0,3).every(b=>b.hit==='self')&&tb&&tb.id==='fltLay'&&td(4,1).classList.contains('fzc')&&td(4,0).classList.contains('fzr')&&!q('#gridIn > #fltLay')&&S.undo.length===0;
return ok||J({f,tb:tb&&tb.id,u:S.undo.length,fzc:td(4,1)&&td(4,1).className,oldLay:!!q('#gridIn > #fltLay')});""")

# ① 같은 프레임 0px
step("① (가장 중요 · 0px) 고정 탭에서 #gridWrap.scrollTop 을 바꾼 직후 같은 동기 코드 안(scroll 이벤트 · rAF · await 없이)에서 열 A~G 마다 td[r4] 와 .flt 의 rect 차(right · bottom)가 스크롤 전과 같음(|Δ|<0.01) · 머리 칸 top 도 그대로(sticky) - 세로 7값 × 가로 3값",
     r"""await toTab('t1'); await scr(0,0);
const base={}; for(let c=0;c<7;c++){ const o=off(fl(c),td(4,c)); base[c]={o, t:td(4,c).getBoundingClientRect().top}; }
const bad=[], seen=[];
for(const sl of [0,90,250]){ for(const v of [37,120,400,1000,3,777,0]){ W.scrollLeft=sl; W.scrollTop=v; const st=W.scrollTop, sx=W.scrollLeft;
  for(let c=0;c<7;c++){ const b=fl(c), t=td(4,c); if(!b||!t){ bad.push({sl,v,c,miss:[!!b,!!t]}); continue; } const o=off(b,t), kt=t.getBoundingClientRect().top; const d=[R2(o[0]-base[c].o[0]),R2(o[1]-base[c].o[1])], dt=R2(kt-base[c].t);
    if(Math.abs(d[0])>=0.01||Math.abs(d[1])>=0.01||Math.abs(dt)>=0.01||b.parentElement!==t) bad.push({sl,v,st,sx,c,d,dt,a:rc(b),k:rc(t)}); }
  seen.push([sx,st]); } }
W.scrollLeft=0; W.scrollTop=0; W.dispatchEvent(new Event('scroll')); await w(400);
const moved=seen.some(s=>s[1]>=300)&&seen.some(s=>s[0]>=200);
return (bad.length===0&&moved)||J({n:bad.length,bad:bad.slice(0,12),seen,moved,base:Object.values(base).map(b=>[R2(b.o[0]),R2(b.o[1]),R2(b.t)])});""")

# ② 가로 스크롤
step("② 가로 스크롤 250(같은 프레임 · 그리고 scroll 이벤트 뒤) → 고정 열 A·B 단추 x 그대로 · C~G 단추는 열과 함께 정확히 스크롤만큼 왼쪽 · 가운데가 고정 열 경계(B 오른쪽) 왼쪽이면 elementFromPoint = 고정 칸(A·B 머리 td) · 오른쪽이면 단추 자신",
     r"""await toTab('t1'); await scr(0,0);
const a0={}; for(let c=0;c<7;c++) a0[c]=fl(c).getBoundingClientRect().left;
const judge=(dl,when)=>{ const bx=td(4,1).getBoundingClientRect().right, g=W.getBoundingClientRect(), out=[]; let cov=0, self=0;
  for(let c=0;c<7;c++){ const b=fl(c), a=b.getBoundingClientRect(), cx=a.left+a.width/2, L=lab(b), dx=R2(a.left-a0[c]);
    let ok=c<2 ? Math.abs(dx)<0.01&&L==='self' : Math.abs(dx+dl)<0.01;
    if(c>=2){ if(cx<bx){ ok=ok&&/^fz:4,[01]$/.test(L); cov++; } else if(cx<g.left+W.clientWidth){ ok=ok&&L==='self'; self++; } }
    out.push({c,dx,cx:R2(cx),bx:R2(bx),L,ok}); }
  return {when,dl,ok:out.every(o=>o.ok)&&cov>=1&&self>=1,cov,self,out}; };
W.scrollLeft=250; const dl=W.scrollLeft; const s1=judge(dl,'sync');
W.dispatchEvent(new Event('scroll')); await w(500); const s2=judge(W.scrollLeft,'after');
await scr(0,0);
return (dl>=200&&s1.ok&&s2.ok)||J({dl,s1,s2});""")

# ③ 머리 행이 고정 아닌 탭
step("③ 고정 없는 탭(보통) - 세로 스크롤(같은 프레임)하면 머리 칸과 단추가 함께 정확히 스크롤만큼 올라감(rect 차 그대로) · 300 이면 단추가 행과 함께 화면 밖/열 머리 밑(elementFromPoint 가 단추 아님)",
     r"""await toTab('t2'); await scr(0,0);
const k0={}, o0={}; for(let c=0;c<7;c++){ k0[c]=td(4,c).getBoundingClientRect().top; o0[c]=off(fl(c),td(4,c)); }
const bad=[];
for(const v of [10,40,80]){ W.scrollTop=v; const st=W.scrollTop; for(let c=0;c<7;c++){ const t=td(4,c), b=fl(c), o=off(b,t), dk=R2(t.getBoundingClientRect().top-k0[c]+st); if(Math.abs(dk)>=0.01||Math.abs(o[0]-o0[c][0])>=0.01||Math.abs(o[1]-o0[c][1])>=0.01) bad.push({v,st,c,dk,o:[R2(o[0]),R2(o[1])],o0:[R2(o0[c][0]),R2(o0[c][1])]}); } }
W.scrollTop=300; const syncL=[...Array(7).keys()].map(c=>fl(c)?lab(fl(c)):'gone');
W.dispatchEvent(new Event('scroll')); await w(500); const afterL=[...Array(7).keys()].map(c=>fl(c)?lab(fl(c)):'gone');
const st=W.scrollTop; await scr(0,0); const back=btns();
const hid=(L)=>L.every(x=>x==='out'||x==='th'||x==='gone');
return (bad.length===0&&st>=250&&hid(syncL)&&hid(afterL)&&back.length===7&&back.every(b=>b.hit==='self'))||J({bad,st,syncL,afterL,back});""")

# ④ 가상 스크롤
step("④ 가상 스크롤(1200행) - 보통 탭: 멀리(20000) 가면 머리 행이 빠져 .flt 0 · 돌아오면 7(겹치지 않음 · 칸 안 · 1px) / 고정 탭: 멀리 가서 격자를 다시 그려도(G.win 바뀜) 7 그대로 · 칸 안 · 목록 밖 값 표지(td.dvx)도 다시 붙음",
     r"""await toTab('t2'); await scr(0,0);
await scr(0,20000); const farOk=await until(()=>!td(4,0),3000); const far=qa('#fltLay .flt').length, win1=X.G.win&&X.G.win.slice();
await scr(0,0); await until(()=>qa('#fltLay .flt').length>=7,3000); await w(200); const b2=btns();
const okA=!!farOk&&far===0&&b2.length===7&&b2.every((b,i)=>b.p==='TD@4,'+i&&Math.round(b.o[0])===1&&Math.round(b.o[1])===1&&b.hit==='self');
await toTab('t1'); await scr(0,0);
await scr(0,20000); await w(300); const win2=X.G.win&&X.G.win.slice(), f2=btns(), dvFar=qa('#grid td.dvx').map(t=>t.dataset.r+','+t.dataset.c);
await scr(0,0); await w(300); const f3=btns(), dvBack=qa('#grid td.dvx').map(t=>t.dataset.r+','+t.dataset.c).sort();
const good=(f)=>f.length===7&&f.every((b,i)=>b.p==='TD@4,'+i&&Math.round(b.o[0])===1&&Math.round(b.o[1])===1);
const okB=win2&&win2[0]>100&&good(f2)&&good(f3)&&f3.every(b=>b.hit==='self')&&J(dvBack)===J(['2,5','6,7']);
return (okA&&okB)||J({far,farOk:!!farOk,win1,b2,win2,f2,f3,dvFar,dvBack});""")

# ⑤ 열 폭 · 열 숨김 · 확대
step("⑤-1 열 폭 바꿈(D 160 · F 50) · 열 숨김(E) → 남은 단추가 모두 제 칸 안 오른쪽 아래(1px) · 숨긴 E 는 단추 없음 · 실행 취소로 이 단계 처음(탭 JSON 같음)",
     r"""await toTab('t1'); await scr(0,0); const u0=S.undo.length, j0=J(X.sheet());
X.mutate(()=>{ const sh=X.sheet(); sh.cols=Object.assign({},sh.cols||{},{D:160,F:50}); }); await w(500);
const wD=R2(td(4,3).getBoundingClientRect().width), wF=R2(td(4,5).getBoundingClientRect().width), f1=btns();
X.selectRange({r1:4,c1:4,r2:4,c2:4}); await w(150); XX.hide('c',true); await w(500);
const f2=btns(), hc=J(X.sheet().hiddenCols||null);
const good=(f,n)=>f.length===n&&f.every(b=>b.p==='TD@4,'+b.fc&&b.fh&&Math.round(b.o[0])===1&&Math.round(b.o[1])===1&&(b.hit==='self'||b.hit==='out'));
const u=await undoTo(u0); await w(300); const j1=J(X.sheet()), f3=btns();
return (Math.abs(wD-160)<=2&&Math.abs(wF-50)<=2&&good(f1,7)&&good(f2,6)&&!f2.some(b=>b.fc==='4')&&hc==='["E"]'&&u===u0&&j1===j0&&good(f3,7))||J({wD,wF,f1,f2,hc,u,u0,same:j1===j0,f3});""")

step("⑤-2 확대 50 · 100 · 200% → 단추마다 칸 안(rect 포함) · 오른쪽/아래 띄움이 0 ~ (배율+1)px · 열마다 같음(최대-최소 ≤1) · 그 배율에서도 세로 스크롤 같은 프레임 0px",
     r"""await toTab('t1'); const res={};
for(const z of [0.5,1,2]){ N.setZoom(z); await w(700); await scr(0,0);
  const o=[], ins=[]; for(let c=0;c<7;c++){ const b=fl(c), t=td(4,c); if(!b||!t){ o.push(null); continue; } const v=off(b,t); o.push([R2(v[0]),R2(v[1])]); ins.push(inside(b,t)); }
  const base=[...Array(7).keys()].map(c=>fl(c)&&td(4,c)?off(fl(c),td(4,c)):null); W.scrollTop=300; const st=W.scrollTop; const d=[...Array(7).keys()].map(c=>{ if(!base[c]) return null; const v=off(fl(c),td(4,c)); return [R2(v[0]-base[c][0]),R2(v[1]-base[c][1])]; });
  await scr(0,0);
  const xs=o.filter(Boolean).map(v=>v[0]), ys=o.filter(Boolean).map(v=>v[1]);
  const ok=o.every(Boolean)&&ins.every(Boolean)&&xs.every(v=>v>=-0.01&&v<=z+1)&&ys.every(v=>v>=-0.01&&v<=z+1)&&Math.max(...xs)-Math.min(...xs)<=1&&Math.max(...ys)-Math.min(...ys)<=1&&st>0&&d.every(v=>v&&Math.abs(v[0])<0.01&&Math.abs(v[1])<0.01);
  res[z]={ok,o,ins,st,d,fzOff:S.fzOff||null}; }
N.setZoom(1); await w(600); await scr(0,0);
return Object.values(res).every(r=>r.ok)||J(res);""")

# ⑥ 누르면 필터 창 · 걸린 상태
step("⑥-1 A 단추를 실제 마우스로 누름(세로 400 뒤) → 필터 창(.fltPop)이 단추 바로 아래(top = 단추 bottom+2 · left = 단추 left - sheetx.js filterMenu 규칙, 화면 끝 보정이 걸리지 않는 자리)",
     r"""const R0=window.__fbR; await w(400); const p=q('.fltPop'); const pr=p&&rc(p), b=fl(0), br=b&&rc(b);
const exL=R0?Math.min(R0.l,innerWidth-260):null, exT=R0?Math.min(R0.b+2,innerHeight-420):null;
const ok=!!p&&!!R0&&Math.abs(pr.l-exL)<1&&Math.abs(pr.t-exT)<1&&Math.abs(exT-(R0.b+2))<0.01&&pr.t>=R0.b&&br&&Math.abs(br.b-R0.b)<0.01;
if(p) p.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true})); await w(300);
return (ok&&!q('.fltPop'))||J({R0,br,pr,exL,exT,iw:innerWidth,ih:innerHeight,open:!!p,closed:!q('.fltPop')});""",
     cdpJs=PRE + P + r"""await toTab('t1'); await scr(0,0); W.scrollTop=400; W.dispatchEvent(new Event('scroll')); await w(500); const b=fl(0); window.__fbR=rc(b); const [x,y]=mid(b);
return J([P('mouseMoved',x,y),P('mousePressed',x,y,{buttons:1}),P('mouseReleased',x,y)]);""")

step("⑥-2 B 열에 조건(≥ 400)을 걸면 B 단추만 걸린 꼴(.on · ⏷ · 풍선말 '필터 걸림' · 배경색이 다른 단추와 다름) · 행 번호 파랑(th.flr) · 단추는 여전히 칸 안 1px · 실행 취소로 이 단계 처음",
     r"""await toTab('t1'); await scr(0,0); const u0=S.undo.length;
XX.setCrit(1,{cond:[{op:'ge',v:400}]}); await w(500);
const b=fl(1), o=fl(2), f=btns(), bg=[getComputedStyle(b).backgroundColor,getComputedStyle(o).backgroundColor];
const r={on:b.classList.contains('on'),txt:b.textContent,title:b.title,others:qa('#fltLay .flt.on').map(x=>x.dataset.fc),otxt:[0,2,3,4,5,6].map(c=>fl(c).textContent),bg,flr:qa('#grid th.flr').length,rows:(X.sheet().filter.rows||[]).length};
const ok=r.on&&r.txt==='⏷'&&/^필터 걸림/.test(r.title)&&J(r.others)==='["1"]'&&r.otxt.every(t=>t==='▼')&&bg[0]!==bg[1]&&r.flr>0&&r.rows>0&&f.length===7&&f.every(x=>Math.round(x.o[0])===1&&Math.round(x.o[1])===1);
const u=await undoTo(u0); await w(300); const back=!q('#fltLay .flt.on')&&fl(1).textContent==='▼'&&!X.sheet().filter.cols;
return (ok&&u===u0&&back)||J({r,f,u,u0,back});""")

# ⑦ 두 번 누름 · 오른쪽 클릭
step("⑦-1 D 단추를 실제로 두 번 누름 → 칸 편집 안 됨(S.edit 없음 · #editor.on 없음) · 활성 칸(H10) 그대로 · 칸 메뉴(.menu) 없음 · 실행 취소 목록 그대로(필터 창은 떠도 됨 - 닫음)",
     r"""await w(400); const v=window.__fb7||{}; const r={edit:!!S.edit,edOn:q('#editor').classList.contains('on'),cur:[S.cur.r,S.cur.c],menu:!!q('.menu'),u:S.undo.length,pop:!!q('.fltPop')};
document.querySelectorAll('.fltPop').forEach(p=>p.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true}))); await w(300); document.querySelectorAll('.fltPop').forEach(p=>p.remove());
return (!r.edit&&!r.edOn&&J(r.cur)===J(v.cur)&&!r.menu&&r.u===v.u)||J({r,v});""",
     cdpJs=PRE + P + r"""await toTab('t1'); await scr(0,0); X.selectCell(9,7); await w(200); await scr(0,0); window.__fb7={cur:[S.cur.r,S.cur.c],u:S.undo.length}; const [x,y]=mid(fl(3));
return J([P('mouseMoved',x,y),P('mousePressed',x,y,{buttons:1,clickCount:1}),P('mouseReleased',x,y,{clickCount:1}),P('mousePressed',x,y,{buttons:1,clickCount:2}),P('mouseReleased',x,y,{clickCount:2})]);""")

step("⑦-2 D 단추를 실제로 오른쪽 클릭 → 칸 메뉴(.menu) 안 뜸 · 활성 칸 그대로 · 편집 아님",
     r"""await w(400); const v=window.__fb7||{}; const r={menu:!!q('.menu'),cur:[S.cur.r,S.cur.c],edit:!!S.edit,u:S.undo.length};
document.querySelectorAll('.fltPop').forEach(p=>p.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true}))); await w(300); document.querySelectorAll('.fltPop').forEach(p=>p.remove());
return (!r.menu&&J(r.cur)===J(v.cur)&&!r.edit&&r.u===v.u)||J({r,v});""",
     cdpJs=PRE + P + r"""await toTab('t1'); await scr(0,0); X.selectCell(9,7); await w(200); await scr(0,0); window.__fb7={cur:[S.cur.r,S.cur.c],u:S.undo.length}; const [x,y]=mid(fl(3));
return J([P('mouseMoved',x,y,{button:'none'}),P('mousePressed',x,y,{button:'right',buttons:2}),P('mouseReleased',x,y,{button:'right'})]);""")

# ⑧ 유효성 ▼
step("⑧-1 유효성 ▼ - H6 고르면 #dvBtn 이 td H6 안(td.dvh) · CSS right 5px · bottom 2px · 16px · rect 차 = 5·2 + 칸 선(보통 머리 칸 C 의 필터 ▼ 차) · 가운데를 누르면 단추 / H8 로 옮기면 따라감 / A1(유효성 없음)이면 hidden · #gridIn 으로",
     r"""await toTab('t1'); await scr(0,0); const bR=off(fl(2),td(4,2))[0];
const at=async(r,c)=>{ X.selectCell(r,c); await w(250); await scr(0,0); const b=DV(), p=b&&b.parentElement, t=td(r,c), cs=b&&getComputedStyle(b), o=b&&t?off(b,t):[NaN,NaN];
  return {hid:b?b.hidden:null, p:p?(p.id||p.tagName+'@'+p.dataset.r+','+p.dataset.c):null, dvh:!!(t&&t.classList.contains('dvh')), css:cs?[b.style.right,b.style.bottom,cs.width,cs.height]:null, o:[R2(o[0]),R2(o[1])], L:b&&!b.hidden?lab(b):null}; };
const h6=await at(5,7), h8=await at(7,7), a1=await at(0,0);
const okC=(v,r,c)=>v.hid===false&&v.p==='TD@'+r+','+c&&v.dvh&&J(v.css)===J(['5px','2px','16px','16px'])&&Math.abs(v.o[0]-(5+bR))<0.5&&Math.abs(v.o[1]-(2+bR))<0.5&&v.L==='self';
const ok=okC(h6,5,7)&&okC(h8,7,7)&&a1.hid===true&&a1.p==='gridIn'&&qa('#grid td.dvh').length===0&&qa('#dvBtn').length===1;
return ok||J({bR:R2(bR),h6,h8,a1,dvh:qa('#grid td.dvh').length,n:qa('#dvBtn').length});""")

step("⑧-2 같은 칸에 필터 ▼ 가 있으면(D5 - 머리 칸 · 유효성) #dvBtn 이 그 왼쪽 - CSS right 17px · 두 단추 사이 1 - 필터 ▼ right(px) · 아래 끝 차 = 2 - 필터 ▼ bottom(px)(= sheetx.js dvOff · fltOff) · 둘 다 같은 td 안",
     r"""await toTab('t1'); X.selectCell(4,3); await w(250); await scr(0,0);
const b=DV(), f=fl(3), t=td(4,3); const br=rc(b), fr=rc(f), fR=parseFloat(f.style.right), fB=parseFloat(f.style.bottom);
const gap=R2(fr.l-br.r), db=R2(fr.b-br.b);
const ok=!b.hidden&&b.parentElement===t&&f.parentElement===t&&b.style.right==='17px'&&b.style.bottom==='2px'&&Math.abs(gap-(1-fR))<0.01&&Math.abs(db-(2+fB))<0.01&&inside(b,t)&&inside(f,t)&&lab(b)==='self'&&lab(f)==='self';
return ok||J({hid:b.hidden,same:[b.parentElement===t,f.parentElement===t],st:[b.style.right,b.style.bottom,f.style.right,f.style.bottom],br,fr,gap,db,L:[lab(b),lab(f)]});""")

step("⑧-3 고정 칸의 유효성 ▼ - B3(모서리 고정)을 고르고 scrollTop · scrollLeft 를 바꾼 같은 동기 코드 안에서 칸과의 rect 차 그대로 · 칸 rect 도 그대로 / F3(고정 행 · 스크롤 열)도 rect 차 그대로(세로는 칸 그대로 · 가로는 칸과 함께) - 0px",
     r"""await toTab('t1'); const bad=[];
const run=(r,c,fixX)=>{ const t=td(r,c), b=DV(); if(!b||b.hidden||b.parentElement!==t){ bad.push({r,c,setup:[!!b,b&&b.hidden,b&&b.parentElement&&b.parentElement.tagName]}); return; } const o0=off(b,t), k0=t.getBoundingClientRect();
  for(const sl of [0,120,300]) for(const v of [50,400,1000,0]){ W.scrollLeft=sl; W.scrollTop=v; const o=off(b,t), k=t.getBoundingClientRect(), d=[R2(o[0]-o0[0]),R2(o[1]-o0[1])], dk=[R2(k.left-k0.left+(fixX?0:W.scrollLeft)),R2(k.top-k0.top)];
    if(Math.abs(d[0])>=0.01||Math.abs(d[1])>=0.01||Math.abs(dk[0])>=0.01||Math.abs(dk[1])>=0.01) bad.push({r,c,sl,v,sx:W.scrollLeft,st:W.scrollTop,d,dk}); } };
X.selectCell(2,1); await w(250); await scr(0,0); run(2,1,true);
X.selectCell(2,5); await w(250); await scr(0,0); run(2,5,false);
await scr(0,0);
return bad.length===0||J({n:bad.length,bad:bad.slice(0,12)});""")

step("⑧-4 H6 에서 실제 키 Alt+↓ → 목록(.menu)에 대기 · 진행 · 완료",
     r"""await w(300); const m=q('.menu'), items=m?[...m.querySelectorAll('button')].map(b=>b.textContent.trim()).filter(Boolean):[];
return (!!m&&['대기','진행','완료'].every(t=>items.includes(t)))||J({menu:!!m,items,cur:[S.cur.r,S.cur.c],dv:DV()&&DV().hidden});""",
     cdpJs=PRE + r"""await toTab('t1'); await scr(0,0); X.selectCell(5,7); X.ED().focus(); await w(250); return '[]';""",
     cdp=key("ArrowDown", "ArrowDown", 40, 1))

step("  (실제 Esc → 목록 닫힘 · H6 값 그대로 '대기')",
     r"""await w(300); const c=X.sheet().cells.H6; const v=c&&typeof c==='object'?c.v:c; return (!q('.menu')&&v==='대기')||J({menu:!!q('.menu'),v});""",
     cdp=ESC)

step("⑧-5 H6 에서 실제로 'x' 를 쳐 편집 중 → #dvBtn 이 안 보임(hidden 이거나 편집칸 #editor 가 그 자리를 덮음 - elementFromPoint) · 기록: hidden 값",
     r"""await w(300); const b=DV(), c0=window.__dvC; const e=c0?document.elementFromPoint(c0[0],c0[1]):null;
const r={edit:!!S.edit,hid:b?b.hidden:null,p:b&&b.parentElement&&(b.parentElement.id||b.parentElement.tagName),at:e?(e===b?'dvBtn':(e.id||e.tagName)):null,c0};
return (r.edit&&(r.hid===true||r.at==='editor'))||J(r);""",
     cdpJs=PRE + r"""await toTab('t1'); await scr(0,0); X.selectCell(5,7); X.ED().focus(); await w(250); const b=DV(), a=b.getBoundingClientRect(); window.__dvC=[a.left+a.width/2,a.top+a.height/2]; return '[]';""",
     cdp=key("x", "KeyX", 88, 0, "keyDown", "x"))

step("  (실제 Esc → 편집 취소 · H6 '대기' · #dvBtn 다시 td H6 안에 보임)",
     r"""await w(300); const c=X.sheet().cells.H6, v=c&&typeof c==='object'?c.v:c, b=DV();
return (!S.edit&&v==='대기'&&b&&!b.hidden&&b.parentElement===td(5,7))||J({edit:!!S.edit,v,hid:b&&b.hidden,p:b&&b.parentElement&&b.parentElement.tagName});""",
     cdp=ESC)

# ⑨ 목록 밖 값 표지
step("⑨ 목록 밖 값 표지 = td.dvx(H7 '없는값' · F3 '모름' 고정 칸) 의 .cv::before - 왼쪽 위(top 0 · left 0 · 6px 빨강 #E5484D 삼각형) · .cv 는 static(기준 = 칸) · 옛 겹층 #dvLay 없음 · 메모(td.nt ::after)는 오른쪽 위(right 0) · 댓글 표지(td.cm ::before - 잠깐 class 를 붙여 계산 스타일만 봄)도 오른쪽 위 → 칸 폭 안에서 안 겹침",
     r"""await toTab('t1'); await scr(0,0);
const list=qa('#grid td.dvx').map(t=>t.dataset.r+','+t.dataset.c).sort();
const mk=(t)=>{ const cv=t.querySelector('.cv'), s=getComputedStyle(cv,'::before'); return {content:s.content,pos:s.position,top:s.top,left:s.left,bt:s.borderTopWidth,bc:s.borderTopColor,br:s.borderRightWidth,brc:s.borderRightColor,cvPos:getComputedStyle(cv).position,tdPos:getComputedStyle(t).position,w:R2(t.getBoundingClientRect().width)}; };
const h7=td(6,7), f3=td(2,5), m7=mk(h7), m3=mk(f3);
const na=getComputedStyle(h7,'::after'), note={top:na.top,right:na.right,bt:na.borderTopWidth,nt:h7.classList.contains('nt')};
const hadCm=h7.classList.contains('cm'); h7.classList.add('cm'); const cb=getComputedStyle(h7,'::before'), cm={top:cb.top,right:cb.right,bt:cb.borderTopWidth}; if(!hadCm) h7.classList.remove('cm');
const okM=(m,pos)=>m.content==='""'&&m.pos==='absolute'&&m.top==='0px'&&m.left==='0px'&&m.bt==='6px'&&m.bc==='rgb(229, 72, 77)'&&m.br==='6px'&&/rgba\(0, 0, 0, 0\)|transparent/.test(m.brc)&&m.cvPos==='static'&&m.tdPos===pos;
const ok=J(list)===J(['2,5','6,7'])&&!q('#dvLay')&&okM(m7,'relative')&&okM(m3,'sticky')&&note.nt&&note.top==='0px'&&note.right==='0px'&&note.bt==='6px'&&cm.top==='0px'&&cm.right==='0px'&&cm.bt==='8px'&&m7.w>=6+8+1&&!hadCm&&!td(5,7).classList.contains('dvx')&&!td(7,7).classList.contains('dvx');
return ok||J({list,dvLay:!!q('#dvLay'),m7,m3,note,cm,hadCm});""")

# ⑩ 실행 취소로 처음
step("⑩ 실행 취소(#undoBtn)를 끝까지 → 두 탭 JSON 이 불러온 때와 같음 · 단추 7개 · 걸린 꼴 없음 · 확대 1 · 스크롤 0 (콘솔 오류는 실행기가 이 쪽 끝에서 본다)",
     r"""const u=await undoTo(window.__fbU0||0); await toTab('t1'); N.setZoom(1); await w(500); await scr(0,0);
const same=J(S.deck.sheets)===window.__fb0, f=btns();
const ok=u===(window.__fbU0||0)&&same&&f.length===7&&!q('#fltLay .flt.on')&&f.every(b=>Math.round(b.o[0])===1&&Math.round(b.o[1])===1&&b.hit==='self');
if(ok&&X.save) { try{ await X.save(); }catch(e){} await w(600); }
return ok||J({u,u0:window.__fbU0,same,f,diff:same?null:[J(S.deck.sheets).length,(window.__fb0||'').length]});""")

doc = {"base": "http://127.0.0.1:5667", "timeout": 600, "pages": [
    {"url": "/studio/#tbltest/1", "wait": 2500, "steps": [{"name": "필터 단추 시험 시트 만들기(zfltbtn - 고정 C6 · 보통 · 1200행)", "js": make}]},
    {"url": "/studio/sheet.html?deck=zfltbtn", "wait": 2500, "steps": STEPS},
]}
out = Path(sys.argv[sys.argv.index("--out") + 1]) if "--out" in sys.argv else SC / "fltbtn_test.json"
out.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
print("ok", out, len(STEPS) + 1, "단계")
