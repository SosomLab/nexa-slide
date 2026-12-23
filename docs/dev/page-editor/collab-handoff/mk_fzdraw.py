# 시트 틀 고정 칸과 그림 · 도형의 앞뒤(개발 9ea8ca4 · placeDraws) + 글자색 · 배경 단추 공용(46f3dba · PG-043 조각)
#   → studio/tests/scenarios/sheetfzdraw_test.json
# zsheetx 에 임시 탭 둘(틀 고정 C4 + 도형 다섯 · 틀 고정 없음 + 도형 하나)을 붙여 본다 · 끝에 지운다(다른 시나리오가 zsheetx 를 그대로 쓰게)
import json
from pathlib import Path

OUT = Path(__file__).resolve().parents[4] / "studio" / "tests" / "scenarios" / "sheetfzdraw_test.json"

H = r"""const N=window.NexaSheet, S=N.S, x=N.x, w=(n)=>new Promise(r=>setTimeout(r,n)), q=(s)=>document.querySelector(s), qa=(s)=>[...document.querySelectorAll(s)], W=q('#gridWrap'), J=(o)=>JSON.stringify(o);
await until(()=>S&&S.deck,8000);
const dr=(id)=>q('#draws .drw[data-did="'+id+'"]'); const qOf=(id)=>{const e=dr(id), L=e&&e.closest('.drw-q'); return L?L.dataset.q:(e?'-':null);};
const R=(id)=>{const b=dr(id).getBoundingClientRect(); return [Math.round(b.left),Math.round(b.top)];};
const scr=async(l,t)=>{W.scrollLeft=l; W.scrollTop=t; W.dispatchEvent(new Event('scroll')); await w(350);};
const topAt=(id,fx,fy)=>{const b=dr(id).getBoundingClientRect(), e=document.elementFromPoint(b.left+b.width*fx,b.top+b.height*fy); return e&&(e===dr(id)||dr(id).contains(e))?'self':(e?(e.tagName+'.'+(e.className||'')).slice(0,40):'none');};
"""
SH = lambda i, at, **k: {"type": "shape", "id": i, "shape": k.pop("shape", "rect"), "at": at, "dx": 4, "dy": 4, "w": k.pop("w", 60), "h": k.pop("h", 30), "fill": k.pop("fill", "#88CCEE"), **k}
TABS = [
    {"id": "tfzd", "name": "틀고정그림", "freeze": "C4", "cells": {"A1": "모서리", "D1": "고정 행", "A6": "고정 열", "E8": "스크롤"},
     "drawings": [SH("d11", "A1"), SH("d10", "D1"), SH("d01", "A6"), SH("d00", "E8"), SH("drot", "E12", rot=30, w=80, h=40), SH("dbig", "B2", w=200, h=120, fill="#F59E0B")]},
    {"id": "tnfz", "name": "고정없음그림", "cells": {"A1": "x"}, "drawings": [SH("n00", "B2")]},
]
SETUP = H + "const tabs=" + json.dumps(TABS, ensure_ascii=False) + r""";
x.mutate(()=>{ S.deck.sheets=S.deck.sheets.filter(s=>!['tfzd','tnfz'].includes(s.id)); S.deck.sheets.push(...tabs); });
x.mutate(()=>{ S.ti=S.deck.sheets.findIndex(s=>s.id==='tfzd'); S.sel={r1:7,c1:6,r2:7,c2:6}; S.cur={r:7,c:6}; S.anchor={r:7,c:6}; }); N.setZoom(1); await w(700); await scr(0,0);
return (x.sheet().id==='tfzd'&&!!dr('d11')&&!!dr('d00'))||J({id:x.sheet().id,n:qa('#draws .drw').length});"""

STEPS = [
    ("준비 - zsheetx 에 임시 탭 둘(틀고정그림 freeze C4 · 도형 여섯 / 고정없음그림 · 도형 하나)을 붙이고 틀고정그림으로", SETUP),
    ("① 매인 칸의 사분면 층 - A1 = 모서리(11) · D1 = 고정 행 띠(10) · A6 = 고정 열 띠(01) · E8 · E12 = 스크롤(00) · 경계를 걸친 B2(200×120) 는 매인 칸 B2 의 모서리 층에 통째로",
     H + "const g={d11:qOf('d11'),d10:qOf('d10'),d01:qOf('d01'),d00:qOf('d00'),drot:qOf('drot'),dbig:qOf('dbig')}; return J(g)===J({d11:'11',d10:'10',d01:'01',d00:'00',drot:'00',dbig:'11'})||J(g);"),
    # 사분면 sticky 층(feat/sheet-pane-layers) - 스크롤 층을 clip-path 로 자르지 않고 쌓임(본문 층 z1 < 띠 칸 2 < 띠 층 3 < 모서리 칸 4 < 모서리 층 5)으로 덮는다
    ("② 세로 스크롤 200 → 모서리 · 고정 행 띠 도형은 화면 제자리 · 고정 열 띠 · 스크롤 쪽은 200 만큼 위로 · 층은 자르지 않음(clip-path none) · 층 꼴 = 00 absolute z1 · 10/01 sticky z3 · 11 sticky z5",
     H + "await scr(0,0); const a={d11:R('d11'),d10:R('d10'),d01:R('d01'),d00:R('d00')}; await scr(0,200); const b={d11:R('d11'),d10:R('d10'),d01:R('d01'),d00:R('d00')};"
         "const ly=(id)=>{const L=dr(id).closest('.drw-q'), s=L&&getComputedStyle(L); return s?[s.position,s.zIndex,s.clipPath]:null;}, lay={d11:ly('d11'),d10:ly('d10'),d01:ly('d01'),d00:ly('d00')};"
         "const dy=(k)=>a[k][1]-b[k][1], dxx=(k)=>a[k][0]-b[k][0]; await scr(0,0);"
         "return dy('d11')===0&&dy('d10')===0&&Math.abs(dy('d01')-200)<=1&&Math.abs(dy('d00')-200)<=1&&[0,1,2,3].every(i=>dxx(['d11','d10','d01','d00'][i])===0)"
         "&&J(lay)===J({d11:['sticky','5','none'],d10:['sticky','3','none'],d01:['sticky','3','none'],d00:['absolute','1','none']})||J({a,b,lay});"),
    ("③ 가로 스크롤 150 → 모서리 · 고정 열 띠 도형은 제자리 · 고정 행 띠 · 스크롤 쪽은 150 만큼 왼쪽으로",
     H + "await scr(0,0); const a={d11:R('d11'),d10:R('d10'),d01:R('d01'),d00:R('d00')}; await scr(150,0); const b={d11:R('d11'),d10:R('d10'),d01:R('d01'),d00:R('d00')}; await scr(0,0); const dx=(k)=>a[k][0]-b[k][0];"
         "return dx('d11')===0&&dx('d01')===0&&Math.abs(dx('d10')-150)<=1&&Math.abs(dx('d00')-150)<=1||J({a,b});"),
    ("④ 앞뒤 - 모서리 도형은 고정 칸 위(가운데를 누르면 자기) · 스크롤 쪽 도형을 고정 행 밑으로 반쯤 밀면 고정 칸에 덮인 위쪽은 자기가 아님 · 보이는 아래쪽은 자기",
     H + "await scr(0,0); const c=topAt('d11',0.5,0.5); const b0=dr('d00').getBoundingClientRect(), hdrB=(()=>{const t=q('#grid td[data-r=\"3\"][data-c=\"6\"]'); return t?t.getBoundingClientRect().top:0;})();"
         "const need=Math.max(0,Math.round(b0.top+b0.height/2-hdrB)); await scr(0,need); const up=topAt('d00',0.5,0.15), dn=topAt('d00',0.5,0.9); await scr(0,0);"
         "return c==='self'&&up!=='self'&&dn==='self'||J({c,up,dn,need});"),
    ("⑤ 돌린 도형(E12 · 30°)도 스크롤 층(00)에 들고 세로 스크롤만큼 옮겨짐 · 층은 자르지 않음(clip-path none · 고정 칸이 쌓임으로 덮는다) · 고정 행 밑으로 들어간 자리의 elementFromPoint = 고정 칸",
     H + "await scr(0,0); const a=R('drot'); await scr(0,120); const b=R('drot'), L=dr('drot').closest('.drw-q'), cp=L?getComputedStyle(L).clipPath:''; await scr(0,0);"
         "const t=q('#grid td[data-r=\"2\"][data-c=\"4\"]').getBoundingClientRect(), bx=dr('drot').getBoundingClientRect(), need=Math.max(0,Math.round(bx.top+bx.height/2-(t.bottom-8))); await scr(0,need); const c=dr('drot').getBoundingClientRect(), e=document.elementFromPoint(c.left+c.width/2,c.top+c.height/2), td=e&&e.closest('td'), hit=td?(td.classList.contains('fz')?'fz':'td'):(e===dr('drot')||dr('drot').contains(e)?'self':(e?e.tagName:'none')); await scr(0,0);"
         "return qOf('drot')==='00'&&Math.abs(a[1]-b[1]-120)<=1&&cp==='none'&&hit==='fz'||J({a,b,cp,need,hit});"),
    ("⑥ 도형을 누르면 손잡이 층(#drawUi)이 그 도형의 사분면 층으로(data-q · 요소의 style z-index · clip-path 없음 · z 는 CSS = 00 1 · 11 5) · 담는 틀 #drawUiH(.pqh)",
     H + "await scr(0,0); const pk=async(id)=>{const b=dr(id).getBoundingClientRect(), cx=b.left+b.width/2, cy=b.top+b.height/2; dr(id).dispatchEvent(new PointerEvent('pointerdown',{bubbles:true,cancelable:true,button:0,clientX:cx,clientY:cy})); window.dispatchEvent(new PointerEvent('pointerup',{bubbles:true,clientX:cx,clientY:cy})); await w(300); const u=q('#drawUi'); return {sel:S.drawSel?[...S.drawSel]:[], q:u?u.dataset.q:'', z:u?getComputedStyle(u).zIndex:'', sz:u?u.style.zIndex:'', cp:u?u.style.clipPath:'', h:u&&u.parentElement?u.parentElement.id+(u.parentElement.classList.contains('pqh')?'.pqh':''):''};};"
         "const s0=await pk('d00'), s1=await pk('d11'); document.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true})); await w(200);"
         "return J(s0)===J({sel:['d00'],q:'00',z:'1',sz:'',cp:'',h:'drawUiH.pqh'})&&J(s1)===J({sel:['d11'],q:'11',z:'5',sz:'',cp:'',h:'drawUiH.pqh'})||J({s0,s1});"),
    ("⑦ 끌어 놓기 - 스크롤 쪽 도형 d00 을 고정 행 띠 자리(화면 D2 근처)로 끌면 매인 칸이 고정 행 쪽(1~3행)으로 바뀌고 층이 10 · 실행 취소로 E8 · 00",
     H + "await scr(0,0); const b=dr('d00').getBoundingClientRect(), t=q('#grid td[data-r=\"1\"][data-c=\"4\"]').getBoundingClientRect(); const x0=b.left+5, y0=b.top+5, x1=t.left+5, y1=t.top+5;"
         "dr('d00').dispatchEvent(new PointerEvent('pointerdown',{bubbles:true,cancelable:true,button:0,clientX:x0,clientY:y0})); for(let i=1;i<=6;i++){window.dispatchEvent(new PointerEvent('pointermove',{bubbles:true,clientX:x0+(x1-x0)*i/6,clientY:y0+(y1-y0)*i/6,buttons:1})); await w(40);} window.dispatchEvent(new PointerEvent('pointerup',{bubbles:true,clientX:x1,clientY:y1})); await w(400);"
         "const d=x.sheet().drawings.find(z=>z.id==='d00'), at1=d&&d.at, q1=qOf('d00'); document.dispatchEvent(new KeyboardEvent('keydown',{key:'z',ctrlKey:true,bubbles:true,cancelable:true})); await w(400); const at2=(x.sheet().drawings.find(z=>z.id==='d00')||{}).at, q2=qOf('d00');"
         "return /^[A-Z]+[1-3]$/.test(at1||'')&&q1==='10'&&at2==='E8'&&q2==='00'||J({at1,q1,at2,q2});"),
    ("⑧ 틀 고정 없는 탭 - 사분면 층을 만들지 않음(#draws 바로 아래 .drw) · 손잡이 층은 본문 층(data-q 00 · style z-index 없음)",
     H + "x.mutate(()=>{ S.ti=S.deck.sheets.findIndex(s=>s.id==='tnfz'); }); await w(600); const L=qa('#draws > .drw-q').length, e=dr('n00'), u=q('#drawUi'); const r={L, direct:!!(e&&e.parentElement&&e.parentElement.id==='draws'), q:u?u.dataset.q:'00', z:u?u.style.zIndex:''};"
         "x.mutate(()=>{ S.ti=S.deck.sheets.findIndex(s=>s.id==='tfzd'); }); await w(600); return (r.L===0&&r.direct&&r.q==='00'&&!r.z)||J(r);"),
    ("  (info) 확대 150% 에서 세로 200 → 고정 행 띠 도형 제자리 · 스크롤 쪽은 200 만큼(화면 px)",
     H + "N.setZoom(1.5); await w(600); await scr(0,0); const a={d10:R('d10'),d00:R('d00')}; await scr(0,200); const b={d10:R('d10'),d00:R('d00')}; await scr(0,0); N.setZoom(1); await w(500); return J({d10:a.d10[1]-b.d10[1], d00:a.d00[1]-b.d00[1]});"),
    # 글자색 · 배경 단추(46f3dba) - 공용 c · hl 단추로 바뀐 뒤에도 모양 · 동작 그대로
    ("색 ① 도구줄 글자색 · 배경 단추 = 공용 서식 단추(data-mark c · hl) · class clr · data-t color/fill · 풍선말 글자색/배경(채우기) · #colorBar · #fillBar 는 분리형 단추의 왼쪽(data-mark-last c · hl - 0.25.245 · ▾ 가 data-mark) · '색 지우기' 바로 앞",
    # ⌫색(prio 5)은 좁은 창에서 넘침 메뉴로 빠지고 그 자리에 자리표(_nxMark)가 남는다(0.26.54 ＋ 넣기 prio 9 로 더 일찍 빠짐) - 자리표를 그 단추 자리로 본다
     H + "const c=q('#tools [data-mark=\"c\"]'), h=q('#tools [data-mark=\"hl\"]'), cl0=q('[data-t=\"clearClr\"]'), cl=(cl0&&cl0._nxMark&&cl0._nxMark.parentNode)?cl0._nxMark:cl0; const nx=(e)=>{ let n=e&&e.nextSibling; while(n&&n.nodeType===3) n=n.nextSibling; return n; }; const r=c&&h&&{c:[c.classList.contains('clr'),c.dataset.t,c.title,!!(q('#tools [data-mark-last=\"c\"]')||c).querySelector('#colorBar')],h:[h.classList.contains('clr'),h.dataset.t,h.title,!!(q('#tools [data-mark-last=\"hl\"]')||h).querySelector('#fillBar')],next:nx(h)===cl||(nx(c)===h&&nx(h)===cl), dbg:[nx(h)&&(nx(h).nodeType===8?'#comment':(nx(h).dataset.t||nx(h).className)), cl0&&cl0.parentNode.className]};"
         "return !!r&&J(r.c)===J([true,'color','글자색',true])&&J(r.h)===J([true,'fill','배경(채우기)',true])&&r.next||J(r||{c:!!c,h:!!h});"),
    ("색 ② E8 을 고르고 글자색 단추 누름(mousedown) → 공용 색 창(.nx-color) · 빨강(#c00000) 고르면 E8 color = '#C00000'(대문자) · 막대 색 · 창 닫힘 · 초점 격자",
     H + "x.mutate(()=>{ S.sel={r1:7,c1:4,r2:7,c2:4}; S.cur={r:7,c:4}; S.anchor={r:7,c:4}; }); await w(200); const b=q('#tools [data-mark=\"c\"]'); b.dispatchEvent(new MouseEvent('mousedown',{bubbles:true,cancelable:true,button:0,detail:1})); await w(250);"
         "const m=q('.nx-color'), sw=m&&m.querySelector('button[data-nc=\"#c00000\"]'); if(!sw) return 'no menu/swatch '+!!m; sw.click(); await w(300); const cell=x.sheet().cells.E8; const v=cell&&typeof cell==='object'?cell.color:null;"
         "const bar=getComputedStyle(q('#colorBar')).backgroundColor; return v==='#C00000'&&!q('.nx-color')&&/192, 0, 0/.test(bar)||J({v,cell,bar,open:!!q('.nx-color')});"),
    ("색 ③ 배경 단추 → 색 창 지금 값 = 막대 색 · 노랑(#f59e0b) → E8 fill = '#F59E0B' · ④ 실행 취소 한 번 → fill 만 사라지고 color 남음",
     H + "const b=q('#tools [data-mark=\"hl\"]'); b.dispatchEvent(new MouseEvent('mousedown',{bubbles:true,cancelable:true,button:0,detail:1})); await w(250); const m=q('.nx-color'), sw=m&&m.querySelector('button[data-nc=\"#f59e0b\"]'); if(!sw) return 'no menu/swatch '+!!m; sw.click(); await w(300);"
         "const c1=JSON.parse(J(x.sheet().cells.E8||null)); document.dispatchEvent(new KeyboardEvent('keydown',{key:'z',ctrlKey:true,bubbles:true,cancelable:true})); await w(400); const c2=JSON.parse(J(x.sheet().cells.E8||null));"
         "return c1&&c1.fill==='#F59E0B'&&c1.color==='#C00000'&&c2&&!c2.fill&&c2.color==='#C00000'||J({c1,c2});"),
    ("색 ⑤ 글자색 창의 '색 없음' → color 만 지움(글은 그대로) · 키보드 click(detail 0)으로도 창이 열림",
     H + "const b=q('#tools [data-mark=\"c\"]'); b.click(); await w(250); const m=q('.nx-color'), no=m&&m.querySelector('button[data-nc-none]'); if(!no) return 'no menu/none '+!!m; no.click(); await w(300); const c=x.sheet().cells.E8;"
         "return (!c||typeof c!=='object'||!c.color)&&String(c&&typeof c==='object'?c.v:c)==='스크롤'||J({c});"),
    ("정리 - 임시 탭 둘을 지우고 첫 탭으로 · 확대 1",
     H + "x.mutate(()=>{ S.deck.sheets=S.deck.sheets.filter(s=>!['tfzd','tnfz'].includes(s.id)); S.ti=0; S.sel={r1:0,c1:0,r2:0,c2:0}; S.cur={r:0,c:0}; S.anchor={r:0,c:0}; }); N.setZoom(1); await w(600); return !S.deck.sheets.some(s=>['tfzd','tnfz'].includes(s.id))||'남음';"),
]
doc = {"base": "http://127.0.0.1:5667", "timeout": 600, "pages": [{"url": "/studio/sheet.html?deck=zsheetx", "wait": 2500, "steps": [
    dict({"name": n, "js": js}, **({"dump": True} if "(info)" in n else {})) for n, js in STEPS]}]}
OUT.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
print("ok", OUT)
