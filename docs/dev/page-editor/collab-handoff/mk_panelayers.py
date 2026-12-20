# panelayers_test.json 만들기 - 시트 틀 고정 겹층 '사분면 sticky 층'(개발 feat/sheet-pane-layers (a)~(d))
#   → studio/tests/scenarios/panelayers_test.json
# 바뀐 것: 겹층 표지(선택 상자 · 채우기 손잡이 · 요청 · 수식 참조 · 변경 표시 · 편집 칸 · 그림 · 손잡이)를 담는 틀 .pqh 안
#   사분면 층 .pq[data-q](00 본문 absolute z1 · 10 위 띠 sticky top z3 · 01 왼 띠 sticky left z3 · 11 모서리 sticky z5)에 '층 좌표'로 한 번 놓는다.
#   가림은 clip-path 가 아니라 쌓임 순서(본문 칸 < 본문 층 1 < 띠 칸 2 < 띠 층 3 < 모서리 칸 4 < 모서리 층 5 < 머리글 6·7).
#   사분면에 걸친 범위는 조각(첫 조각 = 원래 요소 · 덧 조각 = 복제 .pq-x + q-<id>) · onGridScroll 은 가상 스크롤 다시 그리기만.
# 핵심(①~⑤): 틀 고정 탭에서 #gridWrap.scrollTop/Left 를 바꾼 '같은 동기 코드 안'(scroll 이벤트 · rAF · await 없이)에서
#   표지와 짝 칸(td)의 rect 차가 스크롤 0 때와 같아야 한다(허용 TOL px) - 전에는 scroll 이벤트로 다시 놓아 한 프레임 늦게 따라왔다.
# 덱 zpanelay 를 새로 만든다(PUT · mk_fltbtn.py 방식) - 탭 둘: 고정(freeze C4 · 도형 넷 · 200행 = 가상 스크롤 없음) / 보통(고정 없음 · 도형 하나)
# 끝에서 실행 취소로 처음(탭 JSON 이 불러온 때와 같음) · 요청은 지운다. 콘솔 오류는 실행기(smoke.js)가 쪽마다 본다.
# python mk_panelayers.py [--out <json>]
import json
import sys
from pathlib import Path

SC = Path(__file__).resolve().parents[4] / "studio" / "tests" / "scenarios"
TOL = 1  # 같은 프레임 rect 차의 허용(화면 px) - sticky 는 같은 배치에서 정해지므로 실제로는 0 이어야 한다(⑮ info 에 최대값)
COLS = "ABCDEF"


def cells():
    c = {}
    for r in range(1, 41):
        for i, L in enumerate(COLS):
            c[f"{L}{r}"] = r * 10 + i
    c["G5"] = 7
    c["H10"] = {"f": "=A2+E2+A12+F12+SUM(B2:C5)"}
    return c


SH = lambda i, at, **k: {"type": "shape", "id": i, "shape": "rect", "at": at, "dx": 4, "dy": 4, "w": k.pop("w", 60), "h": k.pop("h", 30), "fill": k.pop("fill", "#88CCEE"), **k}
DECK = {"id": "zpanelay", "title": "사분면 층", "kind": "sheet", "slides": [], "sheets": [
    {"id": "t1", "name": "고정", "freeze": "C4", "size": {"rows": 200, "cols": 60}, "cells": cells(),
     "drawings": [SH("d11", "A1"), SH("d10", "E1"), SH("d01", "A8"), SH("d00", "E12")]},
    {"id": "t2", "name": "보통", "size": {"rows": 200, "cols": 60}, "cells": cells(), "drawings": [SH("n00", "D5")]},
]}
make = r"""const put=async(id,d)=>(await fetch('/api/deck/'+id+'?force=1',{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)})).status;
const a=await put('zpanelay',%s);
return a===200||'put '+a;""" % json.dumps(DECK, ensure_ascii=False)

# 모든 단계 머리. 고정 탭 t1 = freeze C4 → FZ {r:3, c:2}(1~3행 · A~B열 고정)
PRE = r"""const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s), qa=(s)=>[...document.querySelectorAll(s)]; const J=(o)=>JSON.stringify(o); const R2=(v)=>Math.round(v*100)/100;
await until(()=>window.NexaSheet&&NexaSheet.S&&NexaSheet.S.deck&&NexaSheet.S.deck.sheets&&q('#grid tbody'),15000);
const N=window.NexaSheet, X=N.x, S=N.S, W=q('#gridWrap'), TOL=__TOL__, FZ={r:3,c:2}, Zm=()=>N.zoom();
const td=(r,c)=>q(`#grid td[data-r="${r}"][data-c="${c}"]`), dr=(id)=>q(`#draws .drw[data-did="${id}"]`), box=(e)=>e.getBoundingClientRect();
const toTab=async(id)=>{ const i=S.deck.sheets.findIndex(s=>s.id===id); if(S.ti!==i){ X.switchTab(i); await w(600); } };
const scr=async(l,t)=>{ W.scrollLeft=l; W.scrollTop=t; W.dispatchEvent(new Event('scroll')); await w(300); };
const QQ=(e)=>{ const L=e&&e.parentElement; return L&&L.classList.contains('pq')?L.dataset.q:(L?'#'+L.id:'-'); };
const dQ=(r,c,fz)=>`${r<fz.r?1:0}${c<fz.c?1:0}`;
const val=(k)=>{ const c=X.sheet().cells[k]; return c&&typeof c==='object'?c.v:c; };
const split=(g,fz)=>{ const out=[]; for(const [r1,r2] of [[g.r1,Math.min(g.r2,fz.r-1)],[Math.max(g.r1,fz.r),g.r2]]) for(const [c1,c2] of [[g.c1,Math.min(g.c2,fz.c-1)],[Math.max(g.c1,fz.c),g.c2]]) if(r1<=r2&&c1<=c2) out.push({q:dQ(r1,c1,fz),r1,c1,r2,c2}); return out; };
const vis=(els)=>els.filter(e=>!e.hidden&&getComputedStyle(e).display!=='none');
const byQ=(els)=>{ const o={}; for(const e of els) o[QQ(e)]=e; return o; };
const ltrb=(e,a,b)=>{ const x=box(e), A=box(a), B=box(b||a); return [x.left-A.left,x.top-A.top,x.right-B.right,x.bottom-B.bottom]; };
const absF=(e,qq)=>()=>{ const x=box(e); return [x.left+(qq[1]==='1'?0:W.scrollLeft), x.top+(qq[0]==='1'?0:W.scrollTop)]; };
const pieceSpecs=(els,g,fz,tag,ex)=>{ const pick=(q)=>byQ(typeof els==='string'?qa(els):els)[q]; return split(g,fz).flatMap(p=>[{k:tag+p.q, e:ex, f:()=>{ const e=pick(p.q), a=td(p.r1,p.c1), b=td(p.r2,p.c2); return e&&a&&b?ltrb(e,a,b):null; }}, {k:tag+p.q+'@abs', f:()=>{ const e=pick(p.q); return e?absF(e,p.q)():null; }}]); };
const SL=[0,37,150,300], ST=[0,53,200,420];
const sweep=async(specs,o={})=>{ await scr(0,0); const base={}, bad=[], mx={};
  for(const s of specs){ const v=s.f(); if(!v){ bad.push({k:s.k,miss:'base'}); continue; } base[s.k]=v; mx[s.k]=0; if(s.e&&s.e.some((x,i)=>Math.abs(v[i]-x*Zm())>TOL)) bad.push({k:s.k,exp:s.e,got:v.map(R2)}); }
  const seen=[];
  for(const sl of (o.sl||SL)) for(const st of (o.st||ST)){ W.scrollLeft=sl; W.scrollTop=st; const a=[W.scrollLeft,W.scrollTop]; seen.push(a);
    for(const s of specs){ if(!base[s.k]) continue; const v=s.f(); if(!v){ bad.push({k:s.k,sl:a[0],st:a[1],miss:1}); continue; } const d=v.map((x,i)=>R2(x-base[s.k][i])), m=Math.max(...d.map(Math.abs)); mx[s.k]=Math.max(mx[s.k],m); if(m>TOL) bad.push({k:s.k,sl:a[0],st:a[1],d}); } }
  await scr(0,0); const moved=seen.some(s=>s[0]>=100)&&seen.some(s=>s[1]>=150);
  window.__plMax=window.__plMax||{}; for(const k in mx) window.__plMax[(o.tag||'')+k]=Math.max(window.__plMax[(o.tag||'')+k]||0,R2(mx[k]));
  return {ok:bad.length===0&&moved&&specs.length>0, nbad:bad.length, bad:bad.slice(0,10), moved, n:specs.length, base:Object.fromEntries(Object.entries(base).map(([k,v])=>[k,v.map(R2)]))}; };
const hitAt=(x,y,self)=>{ const e=document.elementFromPoint(x,y); if(!e) return 'none'; if(self&&(e===self||self.contains(e))) return 'self'; const t=e.closest('td'); if(t) return (t.classList.contains('fz')?'fz:':'td:')+t.dataset.r+','+t.dataset.c; if(e.closest('th')) return 'th'; return (e.tagName+'.'+e.className+'#'+e.id).slice(0,40); };
const probe=(el,pts)=>{ const pe=el.style.pointerEvents; el.style.pointerEvents='auto'; const out=pts.map(p=>hitAt(p[0],p[1],el)); el.style.pointerEvents=pe; return out; };
const undoTo=async(n)=>{ for(let i=0;i<80&&S.undo.length>n;i++){ q('#undoBtn').click(); await w(150); } return S.undo.length; };
const pick=async(id)=>{ const e=dr(id), b=box(e), cx=b.left+b.width/2, cy=b.top+b.height/2; e.dispatchEvent(new PointerEvent('pointerdown',{bubbles:true,cancelable:true,button:0,clientX:cx,clientY:cy})); window.dispatchEvent(new PointerEvent('pointerup',{bubbles:true,clientX:cx,clientY:cy})); await w(300); return S.drawSel?[...S.drawSel]:[]; };
const se=()=>q('#drawHandle')||q('#drawHandles [data-nxh="se"]');
""".replace("__TOL__", str(TOL))
# 실제 마우스(CDP) - cdpJs 가 지금 자리를 재어 돌려준다
MS = r"""const M=(type,x,y,b)=>({method:'Input.dispatchMouseEvent',params:{type,x:Math.round(x),y:Math.round(y),button:type==='mouseMoved'&&!b?'none':'left',buttons:b?1:0,clickCount:1,modifiers:0},wait:type==='mouseReleased'?400:40});
const mid=(e)=>{ const b=box(e); return [b.left+b.width/2,b.top+b.height/2]; };
const drag=(a,b,n)=>{ const ev=[M('mouseMoved',a[0],a[1],0),M('mousePressed',a[0],a[1],1)]; for(let i=1;i<=(n||6);i++) ev.push(M('mouseMoved',a[0]+(b[0]-a[0])*i/(n||6),a[1]+(b[1]-a[1])*i/(n||6),1)); ev.push(M('mouseReleased',b[0],b[1],0)); return J(ev); };
"""


def key(k, code, vk, mods=0, typ="rawKeyDown", text=None):
    d = {"type": typ, "key": k, "code": code, "windowsVirtualKeyCode": vk, "modifiers": mods}
    if text:
        d["text"] = text
    up = {"type": "keyUp", "key": k, "code": code, "windowsVirtualKeyCode": vk, "modifiers": mods}
    return [{"method": "Input.dispatchKeyEvent", "params": d, "wait": 40}, {"method": "Input.dispatchKeyEvent", "params": up, "wait": 300}]


ESC = key("Escape", "Escape", 27)
F2 = key("F2", "F2", 113)

STEPS = []


def step(name, js, **k):
    if "cdpJs" in k:
        k["cdpJs"] = PRE + MS + k["cdpJs"]
    STEPS.append(dict({"name": name, "js": PRE + js}, **k))


# 0 준비
step("준비 - 덱 zpanelay 고정 탭(freeze C4) · 확대 1 · 스크롤 0 · A2 고름 → 담는 틀 6개(#draws #marks #chgMarks #selLay #refMarks #edLay = .pqh absolute · 누름 지나감) · 그림 층 4개(.drw-q 00 absolute z1 · 10/01 sticky z3 · 11 sticky z5) · #gridWrap isolation isolate · 칸 z(모서리 4 · 띠 2 · 본문 auto) · #curBox · #fillHandle 은 11 층 · #edPane data-q 11 · .pq-x 없음 · 처음 탭 JSON 기억",
     r"""await toTab('t1'); N.setZoom(1); await w(500); await scr(0,0); X.selectCell(1,0); await w(250);
window.__pl0=J(S.deck.sheets); window.__plU0=S.undo.length; window.__plMax={};
const hosts=['draws','marks','chgMarks','selLay','refMarks','edLay'].map(id=>{ const e=q('#'+id), cs=e&&getComputedStyle(e); return [id,!!e&&e.classList.contains('pqh'),cs&&cs.position,cs&&cs.pointerEvents,e&&e.parentElement&&e.parentElement.id]; });
const dl={}; for(const L of qa('#draws > .drw-q')){ const cs=getComputedStyle(L); dl[L.dataset.q]=[cs.position,cs.zIndex,L.children.length]; }
const z=(r,c)=>{ const t=td(r,c); return t?[t.classList.contains('fz'),getComputedStyle(t).position,getComputedStyle(t).zIndex]:null; };
const zs={c11:z(0,0),c10:z(0,4),c01:z(5,0),c00:z(5,5)};
const r={hosts, dl, iso:getComputedStyle(W).isolation, zs, cur:QQ(q('#curBox')), selHid:q('#selBox').hidden, fh:QQ(q('#fillHandle')), ed:q('#edPane').dataset.q, edP:q('#editor').parentElement.id, px:qa('#gridIn .pq-x').length, u:S.undo.length};
const ok=hosts.every(h=>h[1]&&h[2]==='absolute'&&h[3]==='none'&&h[4]==='gridIn')&&J(dl['00'])===J(['absolute','1',1])&&J(dl['10'])===J(['sticky','3',1])&&J(dl['01'])===J(['sticky','3',1])&&J(dl['11'])===J(['sticky','5',1])
  &&r.iso==='isolate'&&J(zs.c11)===J([true,'sticky','4'])&&J(zs.c10)===J([true,'sticky','2'])&&J(zs.c01)===J([true,'sticky','2'])&&zs.c00&&!zs.c00[0]&&r.cur==='11'&&r.selHid&&r.fh==='11'&&r.ed==='11'&&r.edP==='edPane'&&r.px===0&&r.u===0;
return ok||J(r);""")

# ① 선택 칸 #curBox
step("① (가장 중요 · 같은 프레임) #curBox ↔ 칸 - A2(11 모서리) · E2(10 위 띠) · A10(01 왼 띠) · F12(00 본문) 마다: 층 data-q 가 그 사분면 · #edPane data-q 같음 · 스크롤 0 에서 칸보다 왼쪽 위 1px(오른쪽 아래 0) · scrollLeft/Top 을 바꾼 같은 동기 코드 안에서 칸과의 rect 차 그대로(4×4 스크롤 조합 · ≤TOL) · 화면 자리 = 고정 쪽 축은 그대로 · 스크롤 쪽 축은 스크롤만큼",
     r"""await toTab('t1'); const out={}; let ok=true;
for(const [r,c,qq] of [[1,0,'11'],[1,4,'10'],[9,0,'01'],[11,5,'00']]){ X.selectCell(r,c); await w(200); const cb=q('#curBox');
  const lay=[QQ(cb), q('#edPane').dataset.q, cb.hidden];
  const s=await sweep([{k:'cur'+qq, e:[-1,-1,0,0], f:()=>td(r,c)?ltrb(cb,td(r,c)):null}, {k:'cur'+qq+'@abs', f:absF(cb,qq)}], {tag:'①'});
  const good=lay[0]===qq&&lay[1]===qq&&!lay[2]&&s.ok; ok=ok&&good; out[qq]={lay, s:good?'ok':s}; }
return ok||J(out);""")

# ② 범위 #selBox 조각
step("② 고정 + 본문에 걸친 범위 B2:F12 → #selBox(첫 조각 · 11) + 덧 조각 .q-selBox 3개(10 · 01 · 00 · class pq-x · id 없음) · 기준 칸 B2 구멍(clip-path evenodd)은 11 조각에만 · 맞닿은 변은 border none · 조각마다 첫 칸 왼쪽 위 1px · 끝 칸 오른쪽 아래 0 · 같은 프레임 스크롤 sweep 에서 각 칸과의 차 그대로 · 화면 자리 규칙",
     r"""await toTab('t1'); X.selectRange({r1:1,c1:1,r2:11,c2:5}); await w(250);
const g={r1:1,c1:1,r2:11,c2:5}, ps=vis([q('#selBox'),...qa('.q-selBox')]), o=byQ(ps);
const bs=(e)=>{ const s=getComputedStyle(e); return [s.borderTopStyle,s.borderRightStyle,s.borderBottomStyle,s.borderLeftStyle].map(x=>x==='none'?0:1).join(''); };
const info={n:ps.length, qs:Object.keys(o).sort(), first:QQ(q('#selBox')), clones:qa('.q-selBox').map(e=>[e.classList.contains('pq-x'),!!e.id,QQ(e)]), px:qa('#selLay .pq-x').length,
  cp:Object.fromEntries(Object.entries(o).map(([k,e])=>[k,/evenodd/.test(e.style.clipPath)?'hole':(e.style.clipPath||'')])), bs:Object.fromEntries(Object.entries(o).map(([k,e])=>[k,bs(e)])), cur:[S.cur.r,S.cur.c]};
const okS=info.n===4&&J(info.qs)===J(['00','01','10','11'])&&info.first==='11'&&info.clones.length===3&&info.clones.every(c=>c[0]&&!c[1])&&info.px===3
  &&J(info.cp)===J({'00':'','01':'','10':'','11':'hole'})&&info.bs['11']==='1001'&&info.bs['10']==='1100'&&info.bs['01']==='0011'&&info.bs['00']==='0110';
const s=await sweep(pieceSpecs(ps,g,FZ,'sel',[-1,-1,0,0]),{tag:'②'});
return (okS&&s.ok)||J({info,s});""")

# ③ 채우기 손잡이
step("③ #fillHandle ↔ 범위 오른쪽 아래 칸 - B2:F12(00) · A1:B3(11) · C1:E2(10) · A5:B9(01) 마다 층 = 끝 칸의 사분면 · 손잡이 가운데가 끝 칸 오른쪽 아래 모서리에서 -0.5px(±TOL) · 같은 프레임 sweep 에서 차 그대로 · 스크롤 0 에서 가운데를 누르면 손잡이 자신(elementFromPoint)",
     r"""await toTab('t1'); const out={}; let ok=true;
for(const [g,qq] of [[{r1:1,c1:1,r2:11,c2:5},'00'],[{r1:0,c1:0,r2:2,c2:1},'11'],[{r1:0,c1:2,r2:1,c2:4},'10'],[{r1:4,c1:0,r2:8,c2:1},'01']]){ X.selectRange(g); await w(200); await scr(0,0); const H=q('#fillHandle');
  const cen=()=>{ const b=box(H), T=td(g.r2,g.c2); if(!T) return null; const k=box(T); return [b.left+b.width/2-k.right, b.top+b.height/2-k.bottom]; };
  const b=box(H), hit=hitAt(b.left+b.width/2,b.top+b.height/2,H), lay=QQ(H);
  const s=await sweep([{k:'fh'+qq, e:[-0.5,-0.5], f:cen},{k:'fh'+qq+'@abs', f:absF(H,qq)}],{tag:'③'});
  const good=lay===qq&&hit==='self'&&!H.hidden&&s.ok; ok=ok&&good; out[qq]={lay,hit,s:good?'ok':s}; }
return ok||J(out);""")

# ③-2 가림 = 쌓임
step("③-2 가림(쌓임 · clip-path 없음) - 본문(00) 손잡이를 세로/가로 스크롤로 고정 행 · 고정 열 밑에 넣으면 elementFromPoint = 고정 칸(td.fz) · 바로 밖은 손잡이 / 띠(10 · 01) 손잡이가 모서리 밑이면 모서리 칸 / 모서리(11) 손잡이는 늘 자신 / #curBox(F12 · 누름 없음)는 잠깐 pointer-events 를 켜 보면 고정 행에 덮인 위쪽 = 고정 칸 · 아래쪽 = 자신 / 본문 도형 d00 · 위 띠 도형 d10 을 가로로 고정 열 · 모서리 밑에 넣으면 고정 칸",
     r"""await toTab('t1'); const H=()=>q('#fillHandle'), C=(e)=>{ const b=box(e); return [b.left+b.width/2,b.top+b.height/2]; }; const r={};
const fb=()=>box(td(2,3)).bottom, fr=()=>box(td(5,1)).right;
X.selectRange({r1:5,c1:2,r2:6,c2:3}); await w(200); await scr(0,0); let c0=C(H());
W.scrollTop=Math.round(c0[1]-(fb()-20)); r.vIn=[QQ(H()),hitAt(...C(H()),H()),W.scrollTop]; W.scrollTop=Math.max(0,Math.round(c0[1]-(fb()+20))); r.vOut=hitAt(...C(H()),H()); W.scrollTop=0;
W.scrollLeft=Math.round(c0[0]-(fr()-30)); r.hIn=hitAt(...C(H()),H()); W.scrollLeft=0;
X.selectRange({r1:0,c1:2,r2:1,c2:2}); await w(200); await scr(0,0); c0=C(H()); W.scrollLeft=Math.round(c0[0]-(fr()-30)); r.band10=[QQ(H()),hitAt(...C(H()),H())]; W.scrollLeft=0;
X.selectRange({r1:4,c1:0,r2:5,c2:0}); await w(200); await scr(0,0); c0=C(H()); W.scrollTop=Math.round(c0[1]-(fb()-20)); r.band01=[QQ(H()),hitAt(...C(H()),H())]; W.scrollTop=0;
X.selectRange({r1:0,c1:0,r2:1,c2:0}); await w(200); await scr(0,0); W.scrollLeft=200; W.scrollTop=200; r.c11=[QQ(H()),hitAt(...C(H()),H())]; W.scrollLeft=0; W.scrollTop=0;
X.selectCell(11,5); await w(200); await scr(0,0); const cb=q('#curBox'), t0=box(cb).top; W.scrollTop=Math.round(t0-(fb()-10)); { const b=box(cb); r.cur=[QQ(cb),...probe(cb,[[b.left+b.width/2,b.top+4],[b.left+b.width/2,b.bottom-4]])]; } W.scrollTop=0;
{ const d=dr('d00'); c0=C(d); W.scrollLeft=Math.round(c0[0]-(fr()-15)); r.d00=[d.closest('.drw-q').dataset.q,hitAt(...C(d),d)]; W.scrollLeft=0; }
{ const d=dr('d10'); c0=C(d); W.scrollLeft=Math.round(c0[0]-(fr()-15)); r.d10=[d.closest('.drw-q').dataset.q,hitAt(...C(d),d)]; W.scrollLeft=0; }
await scr(0,0);
const fz=(h,rmax,cmax)=>{ const m=/^fz:(\d+),(\d+)$/.exec(h||''); return !!m&&(rmax==null||+m[1]<rmax)&&(cmax==null||+m[2]<cmax); };
const ok=r.vIn[0]==='00'&&fz(r.vIn[1],3)&&r.vOut==='self'&&fz(r.hIn,null,2)&&r.band10[0]==='10'&&fz(r.band10[1],3,2)&&r.band01[0]==='01'&&fz(r.band01[1],3,2)&&r.c11[0]==='11'&&r.c11[1]==='self'
  &&r.cur[0]==='00'&&fz(r.cur[1],3)&&r.cur[2]==='self'&&r.d00[0]==='00'&&fz(r.d00[1],null,2)&&r.d10[0]==='10'&&fz(r.d10[1],3,2);
return ok||J(r);""")

# ④ 요청 범위
step("④ 요청 범위(.reqBox[data-pin]) - B3:D6(고정 + 본문 걸침)에 요청을 넣으면 #marks 의 조각 4개(첫 조각 = 11 · 덧 조각 pq-x 3) · 꼬리표(.reqTag)는 첫 조각에만 보임(덧 조각은 display none) · 조각마다 첫 칸 왼쪽 위 0 · 끝 칸 오른쪽 아래 +1px · 같은 프레임 sweep 차 그대로 · 본문 조각을 고정 행 밑에 넣으면(잠깐 pointer-events) 위 = 고정 칸 · 아래 = 자신(visibility · clip-path 로 숨기지 않음)",
     r"""await toTab('t1'); X.selectCell(30,7); await w(150);
const add=(rg)=>fetch('/api/requests/zpanelay',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({action:'add',status:'open',slide:'t1',range:rg,text:'사분면 층 시험 '+rg})});
await add('B3:D6'); const got=await until(()=>qa('.reqBox[data-pin="2,1,5,3"]').length>=4,8000); await w(300);
const g={r1:2,c1:1,r2:5,c2:3}, ps=qa('.reqBox[data-pin="2,1,5,3"]'), o=byQ(ps);
const info={got:!!got, n:ps.length, qs:Object.keys(o).sort(), main:ps.filter(e=>!e.classList.contains('pq-x')).map(QQ), tag:Object.fromEntries(Object.entries(o).map(([k,e])=>[k,getComputedStyle(e.querySelector('.reqTag')).display])), vis:ps.map(e=>getComputedStyle(e).visibility+'/'+(e.style.clipPath||''))};
const okS=info.n===4&&J(info.qs)===J(['00','01','10','11'])&&J(info.main)===J(['11'])&&info.tag['11']!=='none'&&['00','01','10'].every(k=>info.tag[k]==='none')&&info.vis.every(v=>v==='visible/');
const s=await sweep(pieceSpecs('.reqBox[data-pin="2,1,5,3"]',g,FZ,'req',[0,0,1,1]),{tag:'④'});
const p=byQ(qa('.reqBox[data-pin="2,1,5,3"]'))['00']; W.scrollTop=30; const fb=box(td(2,3)).bottom, b=p?box(p):{top:1e9}; const pr=!p?['nopiece']:b.top<fb-4?probe(p,[[b.left+b.width/2,fb-6],[b.left+b.width/2,Math.min(b.bottom-4,fb+10)]]):['nocover',b.top,fb]; await scr(0,0);
const okP=/^fz:[0-2],/.test(pr[0])&&pr[1]==='self';
return (okS&&s.ok&&okP)||J({info,s,pr});""")

# ⑤ 수식 참조
step("⑤ 실제 F2 로 H10(=A2+E2+A12+F12+SUM(B2:C5)) 수식 편집 → #refMarks .rf 5개(덧 조각 빼고) - A2 11 · E2 10 · A12 01 · F12 00 · B2:C5 는 4 조각 · #edPane data-q 00 · 참조 테두리마다 칸 왼쪽 위 0 · 오른쪽 아래 +1 · 같은 프레임 sweep 차 그대로 · 편집 칸 #editor ↔ H10 도",
     r"""const ok0=await until(()=>S.edit&&qa('#refMarks .rf:not(.pq-x)').length>=5,3000); await w(200);
const one=(pin,r,c,qq)=>{ const e=q(`#refMarks .rf[data-pin="${pin}"]:not(.pq-x)`); return {qq, lay:QQ(e), sp:[{k:'rf'+qq, e:[0,0,1,1], f:()=>e&&td(r,c)?ltrb(e,td(r,c)):null},{k:'rf'+qq+'@abs', f:()=>e?absF(e,qq)():null}]}; };
const sg=[one('1,0,1,0',1,0,'11'),one('1,4,1,4',1,4,'10'),one('11,0,11,0',11,0,'01'),one('11,5,11,5',11,5,'00')];
const g={r1:1,c1:1,r2:4,c2:2}, ps=qa('#refMarks .rf[data-pin="1,1,4,2"]'), o=byQ(ps);
const ed=q('#editor');
const info={edit:!!S.edit, n:qa('#refMarks .rf:not(.pq-x)').length, lays:sg.map(x=>x.qq+'='+x.lay), pn:ps.length, pq:Object.keys(o).sort(), dots:ps.map(e=>QQ(e)+':'+[...e.querySelectorAll('i')].filter(i=>getComputedStyle(i).display!=='none').length), edq:q('#edPane').dataset.q};
const okS=!!ok0&&info.n===5&&sg.every(x=>x.lay===x.qq)&&info.pn===4&&J(info.pq)===J(['00','01','10','11'])&&info.edq==='00';
const s=await sweep([...sg.flatMap(x=>x.sp),...pieceSpecs(ps,g,FZ,'rfB',[0,0,1,1]),{k:'ed00', e:[-1,-1], f:()=>td(9,7)?ltrb(ed,td(9,7)).slice(0,2):null}],{tag:'⑤'});
return (okS&&s.ok)||J({info,s});""",
     cdpJs=r"""await toTab('t1'); await scr(0,0); X.selectCell(9,7); await w(200); X.ED().focus(); await w(150); return '[]';""",
     cdp=F2)

step("  (info) 조각난 .rf(B2:C5) 의 모서리 점 - 알려진 한계: 점 4개가 첫 조각(11) 모서리에 찍힘 · 덧 조각에는 점 없음(.pq-x > * display none) - 조각별 보이는 점 수 · 첫 조각 상자",
     r"""const ps=qa('#refMarks .rf[data-pin="1,1,4,2"]'); return J(ps.map(e=>{ const b=box(e); return {q:QQ(e), x:e.classList.contains('pq-x'), dots:[...e.querySelectorAll('i')].filter(i=>getComputedStyle(i).display!=='none').length, b:[R2(b.left),R2(b.top),R2(b.width),R2(b.height)]}; }));""",
     dump=True)

step("  (실제 Esc → 편집 취소 · 참조 표시 · 덧 조각 사라짐(#refMarks .rf 0 · .pq-x 0) · H10 수식 그대로)",
     r"""const ok=await until(()=>!S.edit&&qa('#refMarks .rf').length===0,3000); const c=X.sheet().cells.H10;
return (!!ok&&qa('#refMarks .pq-x').length===0&&c&&c.f==='=A2+E2+A12+F12+SUM(B2:C5)')||J({edit:!!S.edit,n:qa('#refMarks .rf').length,px:qa('#refMarks .pq-x').length,c});""",
     cdp=ESC)

# ⑤-2 변경 표시
step("⑤-2 변경 표시(#chgMarks .cm) - 보통 탭에 있는 동안 고정 탭 B1(11) · C2(10) · A14(01) · G14(00)를 바꿔 저장 → 변경을 불러오고 고정 탭으로 → 칸마다 점선 상자가 그 사분면 층 · 칸 왼쪽 위 0 · 오른쪽 아래 +1 · 같은 프레임 sweep 차 그대로 (변경 원장이 표시를 만들지 못하면 실패 글에 원장 상태)",
     r"""const SD=window.NexaSheetSide; await toTab('t2'); await w(200);
X.mutate(()=>{ const t=S.deck.sheets.find(s=>s.id==='t1').cells; t.B1='바뀜1'; t.C2='바뀜2'; t.A14='바뀜3'; t.G14='바뀜4'; });
const saved=await until(()=>!S.dirty,8000);
const got=await until(async()=>{ if(S.dirty) return false; await SD.loadChanges(); return (SD.P.changes||[]).some(g=>(g.items||[]).some(it=>it.sid==='t1'&&(it.els||[]).some(e=>e.id==='G14'))); },10000);
await toTab('t1'); await scr(0,0); const shown=await until(()=>qa('#chgMarks .cm[data-i]:not(.pq-x)').length>=4,5000); await w(200);
const want={B1:[0,1],C2:[1,2],A14:[13,0],G14:[13,6]}, found={}, specs=[];
for(const e of qa('#chgMarks .cm[data-i]:not(.pq-x)')){ const g=(SD.P.marks||[])[+e.dataset.i]; if(!g) continue; for(const [k,[r,c]] of Object.entries(want)) if(g.r1===r&&g.c1===c){ const qq=dQ(r,c,FZ); found[k]=[QQ(e),qq]; specs.push({k:'cm'+k, e:[0,0,1,1], f:()=>td(r,c)?ltrb(e,td(r,c)):null},{k:'cm'+k+'@abs', f:absF(e,qq)}); } }
const okS=!!saved&&!!got&&!!shown&&Object.keys(found).length===4&&Object.values(found).every(v=>v[0]===v[1])&&qa('#chgMarks .pq-x').length===0;
const s=await sweep(specs,{tag:'⑤-2'});
return (okS&&s.ok)||J({saved:!!saved,got:!!got,shown:!!shown,n:qa('#chgMarks .cm').length,found,s});""")

# ⑥ 고정 칸 편집 중 스크롤
step("⑥ (이번에 고친 결함) 고정 칸 A2 에서 실제로 'x' 를 쳐 편집 중 → #edPane data-q 11 · #editor 는 #edPane 안 그대로 · 칸 왼쪽 위 1px · scrollLeft/Top 을 바꾼 같은 프레임 sweep 에서 #editor ↔ A2 칸 차 그대로 · 화면 자리 그대로(전에는 편집 칸이 스크롤을 안 따라갔다)",
     r"""const ok0=await until(()=>S.edit&&S.edit.r===1&&S.edit.c===0,3000); await w(150); const ed=q('#editor');
const info={edit:!!ok0, v:ed.value, q:q('#edPane').dataset.q, p:ed.parentElement.id, hl:q('#edHl').parentElement.id};
const s=await sweep([{k:'ed11', e:[-1,-1], f:()=>td(1,0)?ltrb(ed,td(1,0)).slice(0,2):null},{k:'ed11@abs', f:absF(ed,'11')}],{tag:'⑥'});
const after=[S.edit&&S.edit.r, S.edit&&S.edit.c, ed.value, document.activeElement===ed];
return (info.edit&&info.v==='x'&&info.q==='11'&&info.p==='edPane'&&info.hl==='edPane'&&s.ok&&J(after)===J([1,0,'x',true]))||J({info,s,after});""",
     cdpJs=r"""await toTab('t1'); await scr(0,0); X.selectCell(1,0); await w(200); X.ED().focus(); await w(150); return '[]';""",
     cdp=key("x", "KeyX", 88, 0, "keyDown", "x"))

step("  (실제 Esc → 편집 취소 · A2 값 20 그대로 · #edPane 은 고른 칸의 사분면 11)",
     r"""const ok=await until(()=>!S.edit,3000); return (!!ok&&val('A2')===20&&q('#edPane').dataset.q==='11')||J({edit:!!S.edit,v:val('A2'),q:q('#edPane').dataset.q});""",
     cdp=ESC)

step("⑥-2 E2(10) · A10(01) · F12(00) 를 편집 시작(startEdit)하면 #edPane data-q 가 그 사분면 · 같은 프레임 sweep 에서 #editor ↔ 칸 차 그대로 · 화면 자리 규칙 · 편집 취소",
     r"""await toTab('t1'); const out={}; let ok=true;
for(const [r,c,qq] of [[1,4,'10'],[9,0,'01'],[11,5,'00']]){ X.selectCell(r,c); await w(150); X.startEdit('edit'); await w(150); const ed=q('#editor'), lay=q('#edPane').dataset.q;
  const s=await sweep([{k:'ed'+qq, e:[-1,-1], f:()=>td(r,c)?ltrb(ed,td(r,c)).slice(0,2):null},{k:'ed'+qq+'@abs', f:absF(ed,qq)}],{tag:'⑥-2'});
  const still=!!S.edit; X.endEdit(false); await w(150); const good=lay===qq&&still&&s.ok; ok=ok&&good; out[qq]={lay,still,s:good?'ok':s}; }
return (ok&&!S.edit)||J(out);""")

# ⑦ 그림
step("⑦ 그림 · 도형 - d11(A1 · 11) · d10(E1 · 10) · d01(A8 · 01) · d00(E12 · 00)이 매인 칸의 사분면 층(.drw-q) · 매인 칸 왼쪽 위 +4px · 같은 프레임 sweep 에서 칸과의 차 그대로 · 화면 자리 = 고정 사분면은 그대로 · 본문 그림은 스크롤만큼 · 층에 clip-path 없음",
     r"""await toTab('t1'); X.selectCell(30,7); await w(150); const specs=[], lay={};
for(const [id,r,c,qq] of [['d11',0,0,'11'],['d10',0,4,'10'],['d01',7,0,'01'],['d00',11,4,'00']]){ const e=dr(id), L=e&&e.closest('.drw-q'); lay[id]=[L&&L.dataset.q, L&&getComputedStyle(L).clipPath];
  specs.push({k:id, e:[4,4], f:()=>e&&td(r,c)?ltrb(e,td(r,c)).slice(0,2):null},{k:id+'@abs', f:absF(e,qq)}); }
const s=await sweep(specs,{tag:'⑦'});
const okL=J(lay)===J({d11:['11','none'],d10:['10','none'],d01:['01','none'],d00:['00','none']});
return (okL&&s.ok)||J({lay,s});""")

step("⑦-2 손잡이 층 - 도형을 고르면 #drawUi(#drawUiH .pqh 안 .pq) data-q 가 그 도형의 사분면(style 의 z-index · clip-path 없음 · z 는 CSS: 00=1 · 11=5) · #drawHandles 안 se 손잡이(#drawHandle) ↔ 도형 차가 같은 프레임 sweep 에서 그대로 - d00 · d11 · d10 · d01 차례 · Esc 로 고르기 풀기",
     r"""await toTab('t1'); await scr(0,0); const out={}; let ok=true;
for(const [id,qq] of [['d00','00'],['d11','11'],['d10','10'],['d01','01']]){ const sel=await pick(id); const u=q('#drawUi'), h=se(), e=dr(id);
  const lay=[u&&u.dataset.q, u&&getComputedStyle(u).zIndex, u&&u.style.zIndex, u&&u.style.clipPath, u&&u.parentElement&&u.parentElement.id, u&&u.parentElement&&u.parentElement.classList.contains('pqh'), !!h&&!!h.offsetParent];
  const s=await sweep([{k:'h'+id, f:()=>h&&e?ltrb(h,e).slice(2):null},{k:'h'+id+'@abs', f:absF(h,qq)}],{tag:'⑦-2'});
  const zc={'00':'1','10':'3','01':'3','11':'5'}[qq];
  const good=J(sel)===J([id])&&lay[0]===qq&&lay[1]===zc&&!lay[2]&&!lay[3]&&lay[4]==='drawUiH'&&lay[5]&&lay[6]&&s.ok; ok=ok&&good; out[id]={sel,lay,s:good?'ok':s}; }
document.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true})); await w(250);
return ok||J(out);""")

# ⑧ 틀 고정 없는 탭
step("⑧ 틀 고정 없는 탭(보통) - #curBox(D5) · #selBox(D5:F9 · 조각 하나 · .pq-x 없음) · #fillHandle · #edPane 은 모두 00 층 · 그림 n00 은 #draws 바로 아래(.drw-q 없음) · 같은 프레임 sweep 에서 칸과의 차 그대로(curBox 왼쪽 위 1px · 그림 +4px)",
     r"""await toTab('t2'); await scr(0,0); const NF={r:0,c:0}; X.selectCell(4,3); await w(200); const cb=q('#curBox'), e=dr('n00');
const a=[QQ(cb), q('#edPane').dataset.q, e&&e.parentElement&&e.parentElement.id, qa('#draws > .drw-q').length];
const s1=await sweep([{k:'nfCur', e:[-1,-1,0,0], f:()=>td(4,3)?ltrb(cb,td(4,3)):null},{k:'nfDraw', e:[4,4], f:()=>e&&td(4,3)?ltrb(e,td(4,3)).slice(0,2):null},{k:'nfCur@abs', f:absF(cb,'00')}],{tag:'⑧'});
X.selectRange({r1:4,c1:3,r2:8,c2:5}); await w(200); const ps=vis([q('#selBox'),...qa('.q-selBox')]), H=q('#fillHandle');
const b=[ps.length, QQ(q('#selBox')), QQ(H), qa('#gridIn .pq-x').length];
const s2=await sweep([...pieceSpecs(ps,{r1:4,c1:3,r2:8,c2:5},NF,'nfSel',[-1,-1,0,0]),{k:'nfFh', e:[-0.5,-0.5], f:()=>{ const x=box(H), k=box(td(8,5)); return [x.left+x.width/2-k.right,x.top+x.height/2-k.bottom]; }}],{tag:'⑧'});
const ok=J(a)===J(['00','00','draws',0])&&J(b)===J([1,'00','00',0])&&s1.ok&&s2.ok;
X.selectCell(0,0); await w(150);
return ok||J({a,b,s1,s2});""")

# ⑨ 확대
step("⑨ 확대 50% · 200% (고정 탭) - 틀 고정이 그대로 걸려 있으면(td.fz 있음) #curBox(E2 · 10) · #selBox 조각(B2:F12) · 도형 d11 · d00 ↔ 칸 차가 같은 프레임 sweep 에서 그대로(허용 TOL 화면 px · 기대 1px/4px 는 배율만큼) · 끝에 100%",
     r"""await toTab('t1'); const out={}; let ok=true;
for(const z of [0.5,2]){ N.setZoom(z); await w(700); await scr(0,0); const fzOn=qa('#grid td.fz').length>0;
  X.selectCell(1,4); await w(200); const cb=q('#curBox'), lay=QQ(cb);
  const s1=await sweep([{k:'zCur10', e:[-1,-1,0,0], f:()=>td(1,4)?ltrb(cb,td(1,4)):null},{k:'zCur10@abs', f:absF(cb,'10')},
    {k:'zd11', e:[4,4], f:()=>td(0,0)?ltrb(dr('d11'),td(0,0)).slice(0,2):null},{k:'zd00', e:[4,4], f:()=>td(11,4)?ltrb(dr('d00'),td(11,4)).slice(0,2):null},{k:'zd00@abs', f:absF(dr('d00'),'00')}],{tag:'⑨'+z});
  X.selectRange({r1:1,c1:1,r2:11,c2:5}); await w(200); const ps=vis([q('#selBox'),...qa('.q-selBox')]);
  const s2=await sweep(pieceSpecs(ps,{r1:1,c1:1,r2:11,c2:5},FZ,'zSel',[-1,-1,0,0]),{tag:'⑨'+z});
  const good=fzOn&&lay==='10'&&ps.length===4&&s1.ok&&s2.ok; ok=ok&&good; out[z]={fzOn,lay,n:ps.length,s1:s1.ok?'ok':s1,s2:s2.ok?'ok':s2}; }
N.setZoom(1); await w(600); await scr(0,0); X.selectCell(0,0); await w(150);
return (ok&&N.zoom()===1)||J(out);""")

# ⑩ 기능 회귀 - 실제 마우스
step("⑩ 범위 끌기(실제 마우스) - A2(모서리 칸) 가운데를 눌러 F12 까지 끌어 놓으면 선택 A2:F12 · 조각 4개(11 #selBox · 10 · 01 · 00 .q-selBox) · 조각마다 칸 경계 위(왼쪽 위 1px)",
     r"""await w(200); const g={r1:1,c1:0,r2:11,c2:5}, sel=S.sel&&[S.sel.r1,S.sel.c1,S.sel.r2,S.sel.c2], ps=vis([q('#selBox'),...qa('.q-selBox')]);
const s=await sweep(pieceSpecs(ps,g,FZ,'drag',[-1,-1,0,0]),{tag:'⑩',sl:[0,150],st:[0,200]});
return (J(sel)===J([1,0,11,5])&&ps.length===4&&QQ(q('#selBox'))==='11'&&s.ok)||J({sel,n:ps.length,first:QQ(q('#selBox')),s});""",
     cdpJs=r"""await toTab('t1'); N.setZoom(1); await w(300); await scr(0,0); X.selectCell(20,7); await w(200); return drag(mid(td(1,0)),mid(td(11,5)),8);""")

step("⑩-2 채우기 끌기(실제 마우스 · 본문 00 층 손잡이) - G5(7)를 골라 손잡이를 G8 까지 끌면 G6:G8 이 채워짐(복사 7 또는 증가 8~10)",
     r"""await w(300); const v=[val('G6'),val('G7'),val('G8')];
const sel=[S.sel.r1,S.sel.c1,S.sel.r2,S.sel.c2], fh=QQ(q('#fillHandle'));
return ((J(v)===J([7,7,7])||J(v)===J([8,9,10]))&&J(sel)===J([4,6,7,6])&&fh==='00')||J({v,sel,fh});""",
     cdpJs=r"""await toTab('t1'); await scr(0,0); X.selectCell(4,6); await w(250); const H=q('#fillHandle'); return drag(mid(H),mid(td(7,6)),6);""")

step("⑩-3 채우기 끌기(실제 마우스 · 모서리 11 층 손잡이 - 모서리 칸 z4 위 z5 에서 눌림) - B2(21)를 골라 손잡이를 고정 경계 너머 B6(01 쪽)까지 끌면 B3:B6 이 채워짐(복사 21 또는 증가 22~25) · 손잡이는 새 끝 칸의 사분면(01)",
     r"""await w(300); const v=[val('B3'),val('B4'),val('B5'),val('B6')], fh=QQ(q('#fillHandle'));
const sel=[S.sel.r1,S.sel.c1,S.sel.r2,S.sel.c2];
return ((J(v)===J([21,21,21,21])||J(v)===J([22,23,24,25]))&&J(window.__plFh)===J(['11','self'])&&J(sel)===J([1,1,5,1])&&fh==='01')||J({v,sel,fh,before:window.__plFh});""",
     cdpJs=r"""await toTab('t1'); await scr(0,0); X.selectCell(1,1); await w(250); const H=q('#fillHandle'); window.__plFh=[QQ(H),hitAt(...mid(H),H)]; return drag(mid(H),mid(td(5,1)),6);""")

step("⑩-4 그림 끌기(실제 마우스) - 본문 도형 d00 을 (+40, +24) 끌면 화면에서 그만큼(격자 맞춤 ±8) 옮겨지고 층 00 그대로 · 골라짐 · #drawUi 00 · se 손잡이 ↔ 도형 차가 같은 프레임 sweep 에서 그대로",
     r"""await w(300); const e=dr('d00'), b=box(e), a=window.__plD, dx=b.left-a[0], dy=b.top-a[1];
const s=await sweep([{k:'dragH', f:()=>se()&&dr('d00')?ltrb(se(),dr('d00')).slice(2):null}],{tag:'⑩-4',sl:[0,150],st:[0,200]});
const r={dx:R2(dx),dy:R2(dy),q:e.closest('.drw-q').dataset.q,sel:S.drawSel?[...S.drawSel]:[],u:q('#drawUi').dataset.q};
return (Math.abs(dx-40)<=8&&Math.abs(dy-24)<=8&&r.q==='00'&&J(r.sel)===J(['d00'])&&r.u==='00'&&s.ok)||J({r,s});""",
     cdpJs=r"""await toTab('t1'); await scr(0,0); X.selectCell(30,7); await w(200); const e=dr('d00'), b=box(e); window.__plD=[b.left,b.top]; const m=mid(e); return drag(m,[m[0]+40,m[1]+24],6);""")

step("⑩-5 그림 끌기(실제 마우스 · 모서리 11 층 도형 - 모서리 칸 위에서 눌림) - d11 을 (+16, +8) 끌면 그만큼(±8) · 층 11 그대로 · #drawUi 11 · Esc 로 고르기 풀기",
     r"""await w(300); const e=dr('d11'), b=box(e), a=window.__plD, dx=b.left-a[0], dy=b.top-a[1];
const r={dx:R2(dx),dy:R2(dy),q:e.closest('.drw-q').dataset.q,sel:S.drawSel?[...S.drawSel]:[],u:q('#drawUi').dataset.q, at:(X.sheet().drawings.find(d=>d.id==='d11')||{}).at};
document.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true})); await w(250);
return (Math.abs(dx-16)<=8&&Math.abs(dy-8)<=8&&r.q==='11'&&J(r.sel)===J(['d11'])&&r.u==='11'&&r.at==='A1')||J(r);""",
     cdpJs=r"""await toTab('t1'); await scr(0,0); X.selectCell(30,7); await w(200); const e=dr('d11'), b=box(e); window.__plD=[b.left,b.top]; const m=mid(e); return drag(m,[m[0]+16,m[1]+8],6);""")

# ⑪ 덧 조각 정리
step("⑪ 덧 조각 정리 - B2:F12(덧 조각 3) → C5:D6(본문만 · #selLay .pq-x 0 · #selBox 00) → A1:A2(모서리만 · 0 · 11) → B2 한 칸(#selBox hidden · 0 · #curBox 11) / 요청을 지우면 #marks 의 .reqBox · .pq-x 0 / 남은 .pq-x 는 #gridIn 전체에 0",
     r"""await toTab('t1'); const r={}; const sp=async(g)=>{ X.selectRange(g); await w(200); return [qa('#selLay .pq-x').length, QQ(q('#selBox')), q('#selBox').hidden]; };
r.a=await sp({r1:1,c1:1,r2:11,c2:5}); r.b=await sp({r1:4,c1:2,r2:5,c2:3}); r.c=await sp({r1:0,c1:0,r2:1,c2:0});
X.selectCell(1,1); await w(200); r.d=[qa('#selLay .pq-x').length, q('#selBox').hidden, QQ(q('#curBox'))];
const rs=await (await fetch('/api/requests/zpanelay',{cache:'no-store'})).json();
for(const x of (Array.isArray(rs)?rs:[]).filter(x=>/^사분면 층 시험/.test(x.text||''))) await fetch('/api/requests/zpanelay',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({action:'delete',id:x.id})});
r.gone=!!(await until(()=>qa('#marks .reqBox').length===0,8000)); r.mx=qa('#marks .pq-x').length; r.all=qa('#gridIn .pq-x').map(e=>e.className);
const left=(await (await fetch('/api/requests/zpanelay',{cache:'no-store'})).json()).filter(x=>/^사분면 층 시험/.test(x.text||'')).length;
const ok=J(r.a)===J([3,'11',false])&&J(r.b)===J([0,'00',false])&&J(r.c)===J([0,'11',false])&&J(r.d)===J([0,true,'11'])&&r.gone&&r.mx===0&&r.all.length===0&&left===0;
return ok||J(Object.assign(r,{left}));""")

step("  (info) 같은 프레임 rect 차의 최대값(키 = 단계 + 표지 · 화면 px) - 0 이 아니면 sticky 층과 칸이 다른 자리 계산을 쓰는 것(허용 TOL 을 줄일 수 있는지 판단 자료)",
     r"""const m=window.__plMax||{}; const top=Object.entries(m).sort((a,b)=>b[1]-a[1]); return J({n:top.length, max:top.slice(0,12), zero:top.filter(x=>x[1]===0).length});""",
     dump=True)

# ⑫ 처음으로
step("⑫ 실행 취소(#undoBtn)를 끝까지 → 두 탭 JSON 이 불러온 때와 같음 · 확대 1 · 스크롤 0 · .pq-x 없음 (콘솔 오류는 실행기가 이 쪽 끝에서 본다)",
     r"""const u=await undoTo(window.__plU0||0); await toTab('t1'); N.setZoom(1); await w(500); await scr(0,0);
const same=J(S.deck.sheets)===window.__pl0;
const ok=u===(window.__plU0||0)&&same&&qa('#gridIn .pq-x').length===0&&!S.edit;
if(ok&&X.save){ try{ await X.save(); }catch(e){} await w(600); }
return ok||J({u,u0:window.__plU0,same,px:qa('#gridIn .pq-x').length,len:[J(S.deck.sheets).length,(window.__pl0||'').length]});""")

doc = {"base": "http://127.0.0.1:5667", "timeout": 900, "pages": [
    {"url": "/studio/#tbltest/1", "wait": 2500, "steps": [{"name": "사분면 층 시험 시트 만들기(zpanelay - 고정 C4 · 보통 · 도형)", "js": make}]},
    {"url": "/studio/sheet.html?deck=zpanelay", "wait": 2500, "steps": STEPS},
]}
out = Path(sys.argv[sys.argv.index("--out") + 1]) if "--out" in sys.argv else SC / "panelayers_test.json"
out.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
print("ok", out, len(STEPS) + 1, "단계")
