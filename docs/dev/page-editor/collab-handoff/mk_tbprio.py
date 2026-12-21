# 페이지 도구줄 넘침 우선순위(0.25.247 · PG-194 · 개발 44e20f3) → studio/tests/scenarios/tbprio_test.json
# page.html #tools 의 data-prio(클수록 오래 남음) - 낮은 것부터 ⋯(.nx-more) 창으로 · 화면 순서 유지 · 넓혔다 좁혀도 같은 결과 · ⋯ 가 도구줄 오른쪽 끝을 넘지 않음.
# 0.25.248: 시트 #tools · 슬라이드 #ftb 도 data-prio(⑨~⑮). 창 크기는 Emulation.setDeviceMetricsOverride. '(info)' = 판정 없이 덤프.
import json
from pathlib import Path

OUT = Path(__file__).resolve().parents[4] / "studio" / "tests" / "scenarios" / "tbprio_test.json"

H = r"""const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s); const qa=(s)=>[...document.querySelectorAll(s)]; const J=(o)=>JSON.stringify(o);
const T=()=>q('#tools'); const POP=()=>q('#tools .nx-morepop'); const MORE=()=>q('#tools .nx-more');
const KEY=(n)=>n.nodeType!==1?'#':(/Sep$/.test(n.id)?'sep':n.id?('#'+n.id):n.dataset.act?('act:'+n.dataset.act):n.dataset.list?('list:'+n.dataset.list):n.classList.contains('sep')||n.classList.contains('vsep')||/Sep$/.test(n.id)||n.tagName==='HR'?'sep':(n.title||n.className||n.tagName).slice(0,14));
const own=(n)=>n===MORE()||n===POP();
const ITEMS=()=>[...T().children].filter(n=>!own(n)&&n.nodeType===1);
const VISK=()=>ITEMS().filter(n=>{ const cs=getComputedStyle(n); if(cs.display==='none') return false; if(cs.display==='contents') return [...n.children].some(c=>c.getBoundingClientRect().width>0); return n.getBoundingClientRect().width>0; }).map(KEY).filter(k=>k!=='sep');
const POPK=()=>POP()?[...POP().children].filter(n=>n.nodeType===1&&!n.hidden&&getComputedStyle(n).display!=='none').map(KEY).filter(k=>k!=='sep'):[];
const PR=(k)=>{ const n=ITEMS().concat(POP()?[...POP().children]:[]).find(x=>KEY(x)===k); return n&&n.dataset.prio!=null?+n.dataset.prio:null; };
const SNAP=()=>({vis:VISK(),pop:POPK()});
const inOrder=(sub,full)=>{ let j=0; for(const k of sub){ const i=full.indexOf(k,j); if(i<0) return false; j=i+1; } return true; };
"""
PG0 = H + "await until(()=>window.NexaPageEditor&&document.body.dataset.ready==='1'&&q('#tools'),20000); await w(700);\n"
SH0 = H + "await until(()=>window.NexaSheet&&q('#tools'),15000); await w(700);\n"
SIZE = lambda wd: [{"method": "Emulation.setDeviceMetricsOverride", "params": {"width": wd, "height": 820, "deviceScaleFactor": 1, "mobile": False}, "wait": 900}]
CLEAR = [{"method": "Emulation.clearDeviceMetricsOverride", "params": {}, "wait": 900}]

PG = [
    dict(name="  (준비) 아주 넓은 창(2600) - 넘침 없음 · 원래 화면 순서를 적어 둠", cdp=SIZE(2600),
         js=PG0 + "window.__full=VISK(); window.__prio=Object.fromEntries(window.__full.map(k=>[k,PR(k)])); return J({n:window.__full.length,pop:POPK().length,full:window.__full});", dump=True),
    dict(name="① 넓은 창에서는 ⋯ 숨김 · 넘침 창 비어 있음 · 모든 단위에 data-prio · 크기 칸(.nx-size)은 #selFont 바로 뒤(06b001b)",
         js=PG0 + "const m=MORE(); const noP=window.__full.filter(k=>window.__prio[k]==null).concat(POPK().filter(k=>PR(k)==null)); const F=window.__full, fi=F.indexOf('#selFont'); return (!m||m.hidden)&&POPK().length===0&&noP.length===0&&fi>=0&&F[fi+1]==='nx-size'||J({more:m&&!m.hidden,pop:POPK(),noP,afterFont:F[fi+1]});"),
    dict(name="② 1384 창 - 보이는 것: 글꼴 · 크기 · 서식 묶음(#fmtMarks: B I U S x² x₂ · 글자색/형광 분리형) · 정렬 왼쪽 · 가운데 · 오른쪽(양쪽 맞춤 prio 7 은 폭에 따라) · prio 9 · 8 은 모두 보임",
         cdp=SIZE(1384),
         js=PG0 + "const s=SNAP(); window.__s1384=s; const P=window.__prio; const hid9=s.pop.filter(k=>P[k]>=8); const fm=q('#fmtMarks'); const fmVis=fm&&!POP().contains(fm); const marks=fm?[...fm.querySelectorAll('[data-mark]')].map(b=>b.dataset.mark):[];"
            " const al=qa('#tools [data-align]').filter(b=>['left','center','right'].includes(b.dataset.align)&&!POP().contains(b)&&b.getBoundingClientRect().width>0).length; const sz=q('#tools .nx-size'), szVis=sz&&!POP().contains(sz)&&sz.getBoundingClientRect().width>0; const ft=q('#selFont'), ftVis=ft&&!POP().contains(ft);"
            " return s.pop.length>0&&hid9.length===0&&fmVis&&['b','i','u','s','sup','sub','c','hl'].every(k=>marks.includes(k))&&al===3&&szVis&&ftVis||J({s,hid9,fmVis,marks,al,szVis,ftVis,iw:innerWidth,tw:T().clientWidth});"),
    dict(name="  (info) 1384 - 도구줄 너비 · 보이는 것 · ⋯ 안(prio)", js=PG0 + "const P=window.__prio; const s=SNAP(); return J({iw:innerWidth,tw:T().clientWidth,vis:s.vis.map(k=>k+':'+P[k]),pop:s.pop.map(k=>k+':'+P[k])});", dump=True),
    dict(name="③ 1384 - 보이는 것 · ⋯ 안 모두 원래 화면 순서 · 합치면 전체(빠진 것 · 겹친 것 없음)",
         js=PG0 + "const s=SNAP(), F=window.__full; const all=[...s.vis,...s.pop]; const miss=F.filter(k=>!all.includes(k)), dup=all.filter((k,i)=>all.indexOf(k)!==i); return inOrder(s.vis,F)&&inOrder(s.pop,F)&&!miss.length&&!dup.length||J({s,miss,dup});"),
    dict(name="④ 1384 - ⋯ 가 도구줄 안쪽 오른쪽 끝을 넘지 않음 · 가로로 넘치지 않음 · 높이 48",
         js=PG0 + "const t=T(), cs=getComputedStyle(t), m=MORE().getBoundingClientRect(), edge=t.getBoundingClientRect().right-(parseFloat(cs.paddingRight)||0)+0.5; return m.width>0&&m.right<=edge&&t.scrollWidth<=t.clientWidth+1&&Math.abs(t.getBoundingClientRect().height-48)<=0.5||J({mr:m.right,edge,sw:t.scrollWidth,cw:t.clientWidth,h:t.getBoundingClientRect().height});"),
    dict(name="⑤ ⋯ 누름 → 넘침 창이 보이고 안의 단추가 원래 순서 · .ib 모양 · Esc 로 닫힘",
         js=PG0 + "MORE().click(); await w(300); const P=POP(); const shown=P&&!P.hidden&&getComputedStyle(P).display!=='none'; const k=POPK(); const ib=P?P.querySelectorAll('button.ib').length:0; document.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true})); await w(200); return shown&&inOrder(k,window.__full)&&ib>0&&P.hidden||J({shown,k,ib,hid:P&&P.hidden});"),
    dict(name="  (준비) 넓힘(1800)", cdp=SIZE(1800), js=PG0 + "return J(SNAP());", dump=True),
    dict(name="⑥ 다시 1384 → ② 와 같은 결과(보이는 것 · ⋯ 안 · 순서)", cdp=SIZE(1384),
         js=PG0 + "const s=SNAP(), a=window.__s1384; return J(s)===J(a)||J({now:s,before:a});"),
    dict(name="  (준비) 끝까지 넓혔다가(2600) 1000 으로", cdp=SIZE(2600), js=PG0 + "return J({pop:POPK().length,vis:VISK().length});", dump=True),
    dict(name="⑦ 1000 창 - 더 많이 ⋯ 로 · #fmtMarks(prio 10 · 11156f1)는 여전히 보임(가장 늦게) · 순서 유지 · ⋯ 끝 안 넘음",
         cdp=SIZE(1000),
         js=PG0 + "const s=SNAP(), F=window.__full; const fm=q('#fmtMarks'); const fmVis=fm&&!POP().contains(fm); const t=T(), cs=getComputedStyle(t), m=MORE().getBoundingClientRect(), edge=t.getBoundingClientRect().right-(parseFloat(cs.paddingRight)||0)+0.5;"
            " return s.pop.length>=window.__s1384.pop.length&&fmVis&&inOrder(s.vis,F)&&inOrder(s.pop,F)&&m.right<=edge&&t.scrollWidth<=t.clientWidth+1||J({s,fmVis,mr:m.right,edge,sw:t.scrollWidth,cw:t.clientWidth});"),
    dict(name="  (info) 1000 - 보이는 것 · ⋯ 안 수", js=PG0 + "const s=SNAP(); return J({tw:T().clientWidth,vis:s.vis,pop:s.pop.length});", dump=True),
    dict(name="⑧ 우선순위 창에서 ⋯ 안의 단추를 눌러도 동작(찾기 · 바꾸기 창 열림 → Esc)",
         js=PG0 + "MORE().click(); await w(300); const b=POP().querySelector('[data-act=\"find\"]'); if(!b) return 'find not in pop '+J(POPK()); b.click(); await w(500); const fb=q('#findBox'); const open=!!(fb&&!fb.hidden&&getComputedStyle(fb).display!=='none'); document.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true})); await w(300); return open||J({open,ae:document.activeElement&&(document.activeElement.id||document.activeElement.className)});"),
    dict(name="  (정리) 창 크기 원래대로", cdp=CLEAR, js=H + "await w(300); return 'ok';", dump=True),
]
# 0.25.248(PG-128 · 35d804b · a5c9537): 시트 #tools · 슬라이드 #ftb 에도 data-prio. 분리형 왼쪽(.nx-cb-main)과 ▾(.nx-cb-more)는 한 덩어리(tie)
COMMON = r"""const TIE=(root)=>qa(root+' .nx-cb-main').filter(m=>{ const n=m.nextElementSibling; return !(n&&n.classList.contains('nx-cb-more')); }).map(m=>m.title||m.className);
const NOOV=()=>{ const t=T(), cs=getComputedStyle(t), m=MORE(), mr=m&&!m.hidden?m.getBoundingClientRect().right:0, edge=t.getBoundingClientRect().right-(parseFloat(cs.paddingRight)||0)+0.5; return t.scrollWidth<=t.clientWidth+1&&mr<=edge; };
const PSET=(s)=>s.map(k=>k+':'+PR(k));
const UW=(n)=>{ const cs=getComputedStyle(n); const w=cs.display==='contents'?[...n.children].reduce((a,c)=>a+c.getBoundingClientRect().width,0):n.getBoundingClientRect().width; return w+(parseFloat(cs.marginLeft)||0)+(parseFloat(cs.marginRight)||0); };
const WREC=()=>{ const W={}; ITEMS().forEach(n=>{ const k=KEY(n); if(k==='sep') return; W[k]=Math.max(W[k]||0,UW(n)); }); window.__sw=W; return W; };
const FREE=()=>{ const t=T(), cs=getComputedStyle(t), edge=t.getBoundingClientRect().right-(parseFloat(cs.paddingRight)||0), m=MORE(); let used=t.getBoundingClientRect().left; if(m&&!m.hidden) used=m.getBoundingClientRect().right; else ITEMS().forEach(n=>{ const r=n.getBoundingClientRect(); if(r.width>0) used=Math.max(used,r.right); }); return {free:edge-used, gap:parseFloat(cs.columnGap)||0}; };
/* 도구줄 넘침 규칙(DP-P184 · planOverflow 설계): prio 낮은 것부터 ⋯ 로 숨기되, 남은 빈자리에는 들어가는 것 가운데 prio 가 가장 높은 좁은 단위를 되넣는다.
   그래서 '보이는 최소 ≥ ⋯ 안 최대'가 깨질 수 있다 - 보이는 단위 v 가 ⋯ 안 최대보다 낮으면, v 보다 높은 prio 의 ⋯ 안 단위 h 가 모두
   v 자리 + 빈자리에 들어가지 못할 만큼 넓을 때(W[h] > W[v] + free + gap)만 허용. 넓은 창(2600)에서 잰 폭 window.__sw 로 판정 */
const RULEX=(s)=>{ const v=s.vis.map(k=>PR(k)||0), h=s.pop.map(k=>PR(k)||0); if(!h.length||!v.length||Math.min(...v)>=Math.max(...h)) return {ok:true}; const W=window.__sw; if(!W) return {ok:false,why:'폭 기록 없음'}; const hm=Math.max(...h), F=FREE(), bad=[];
 s.vis.forEach(k=>{ const p=PR(k)||0; if(p>=hm) return; s.pop.forEach(x=>{ if((PR(x)||0)>p&&W[x]!=null&&W[k]!=null&&W[x]<=W[k]+F.free+F.gap+1) bad.push(k+'('+p+','+Math.round(W[k])+')<'+x+'('+PR(x)+','+Math.round(W[x])+')'); }); });
 return {ok:!bad.length, bad:bad.slice(0,6), free:Math.round(F.free), gap:F.gap}; };
const RULE=(s)=>RULEX(s).ok;
"""
SKEY = r"""const KEY=(n)=>n.nodeType!==1?'#':(n.classList.contains('sep')||n.classList.contains('vsep')||/Sep$/.test(n.id))?'sep':n.id?('#'+n.id):n.dataset.markLast?('last:'+n.dataset.markLast):n.dataset.t?('t:'+n.dataset.t):n.dataset.nf?('nf:'+n.dataset.nf):n.classList.contains('nx-size')?'size':(n.title||n.className||n.tagName).slice(0,14);
"""
SH1 = SH0.replace(H.split("\n")[2] + "\n", SKEY) + COMMON
assert SH1.count("const KEY=") == 1
SHW = lambda wd, cond, extra="": dict(
    name=f"⑨-{wd} 시트 창 {wd} - {extra} · 순서 유지 · 분리형 왼쪽+▾ 함께 · 가로로 넘치지 않음", cdp=SIZE(wd),
    js=SH1 + f"const s=SNAP(), F=window.__sfull; window.__ss=window.__ss||{{}}; window.__ss[{wd}]=s; const has=(k)=>s.pop.includes(k), vis=(k)=>s.vis.includes(k); const tie=TIE('#tools');"
       f" return ({cond})&&RULE(s)&&inOrder(s.vis,F)&&inOrder(s.pop,F)&&!tie.length&&NOOV()||J({{tw:T().clientWidth,vis:PSET(s.vis),pop:PSET(s.pop),tie,rule:RULEX(s)}});")
SH = [
    dict(name="  (준비) 시트 아주 넓은 창(2600) - 원래 순서 기록", cdp=SIZE(2600),
         js=SH1 + "window.__sfull=VISK(); WREC(); return J({n:window.__sfull.length,pop:POPK().length,full:PSET(window.__sfull)});", dump=True),
    dict(name="⑨ 시트 넓은 창 - ⋯ 없음 · 구분선 말고 모든 단위에 data-prio(sheetx 단추: 서식 복사 5 · 자동 합계 4 · 계산 ▾ 1(#xCalc - Σ 바로 뒤 · 2c3f548) · 정렬 3 · 데이터 2 · 찾기 1 - f8632dd) · 첫 로드 B I U S 가 #undoSep 바로 뒤(unpop)",
         js=SH1 + "const m=MORE(); const noP=ITEMS().filter(n=>KEY(n)!=='sep'&&n.dataset.prio==null&&!n.hidden).map(KEY); const xi=ITEMS().findIndex(n=>n.id==='xPaint'); const xs=ITEMS().slice(xi).filter(n=>KEY(n)!=='sep'&&!n.hidden).map(n=>+n.dataset.prio); const xc=q('#xCalc'); if(J(xs)!==J([5,4,1,3,2,1])||!xc||xc.previousElementSibling.textContent!=='Σ'||xc.nextElementSibling.id!=='xSort') return J({xs,xc:!!xc}); const u=q('#undoSep'); const after=[];let n=u&&u.nextElementSibling; for(let i=0;i<4&&n;i++,n=n.nextElementSibling) after.push(n.dataset.t);"
            " return (!m||m.hidden)&&POPK().length===0&&!noP.length&&J(after)===J(['b','i','u','s'])&&u.parentNode===T()||J({noP,after,pop:POPK()});"),
    SHW(1300, "has('t:grid')&&has('#xCalc')&&vis('t:b')", "눈금선 · 계산 ▾(prio 1) ⋯ · 낮은 prio 부터(보이는 최소 ≥ ⋯ 안 최대)"),
    SHW(1100, "['t:merge','t:rowcol','t:freeze','t:grid'].every(has)", "병합 · 행열 · 틀 고정 ⋯"),
    SHW(900, "['nf:inc','nf:dec','t:border','t:borderlast'].every(has)", "자릿수 · 테두리(왼쪽+▾) ⋯"),
    SHW(700, "['t:b','t:i','t:u','t:s','t:color','t:fill','last:c','last:hl'].every(vis)&&has('#undoBtn')&&has('#fmtSel')", "↶↷ · 표시 형식 ⋯ · 서식 핵심(B I U S 글자색 배경 - prio 10) 남음"),
    dict(name="  (info) 시트 폭별 ⋯ 안 수 · ↶↷ 보이는가", js=SH1 + "const o={}; for(const k in window.__ss) o[k]=[window.__ss[k].pop.length,window.__ss[k].vis.includes('#undoBtn')]; return J(o);", dump=True),
    dict(name="  (넓힘 2600)", cdp=SIZE(2600), js=SH1 + "return J({pop:POPK().length});", dump=True),
    dict(name="⑩ 시트 넓혔다 다시 900 → 처음 900 과 같음 · 다시 2600 → 원래 순서 그대로(⋯ 없음)", cdp=SIZE(900),
         js=SH1 + "const a=J(SNAP()), b=J(window.__ss[900]); return a===b||J({now:a,before:b});"),
    dict(name="  (2600)", cdp=SIZE(2600), js=SH1 + "return J(VISK())===J(window.__sfull)&&POPK().length===0||J({vis:VISK(),full:window.__sfull,pop:POPK()});"),
    dict(name="  (정리) 창 크기 원래대로", cdp=CLEAR, js=H + "await w(300); return 'ok';", dump=True),
]

# 슬라이드 #ftb - 덱 ftbhtest(editor_ui_test 작업 공간 · e01 글 · e02 표). 서식 줄 폭은 #ftb 에 너비를 직접 줘서(ResizeObserver) 520 · 300
LKEY = r"""const T=()=>q('#ftb'); const POP=()=>q('#ftb .nx-morepop'); const MORE=()=>q('#ftb .nx-more');
const KEY=(n)=>{ if(n.nodeType!==1) return '#'; if(n.classList.contains('vsep')) return 'sep'; const i=n.classList.contains('nx-size')?n.querySelector('[data-f]'):null; const e=i||n; const f=e.dataset.f; if(f) return (i?'size:':'')+f+(e.dataset.v?'='+e.dataset.v:''); if(n.dataset.markLast) return 'last:'+n.dataset.markLast; if(n.dataset.mark) return 'mark:'+n.dataset.mark; if(n.classList.contains('multi-n')) return 'multi'; if(n.classList.contains('pt')) return 'pt:'+n.textContent.trim().slice(0,8); return (n.title||n.className||n.tagName).slice(0,14); };
const own=(n)=>n===MORE()||n===POP();
const ITEMS=()=>[...T().children].filter(n=>!own(n)&&n.nodeType===1);
const VISK=()=>ITEMS().filter(n=>getComputedStyle(n).display!=='none'&&n.getBoundingClientRect().width>0).map(KEY).filter(k=>k!=='sep');
const POPK=()=>POP()?[...POP().children].filter(n=>n.nodeType===1&&!n.hidden&&getComputedStyle(n).display!=='none').map(KEY).filter(k=>k!=='sep'):[];
const PR=(k)=>{ const n=ITEMS().concat(POP()?[...POP().children]:[]).find(x=>KEY(x)===k); return n&&n.dataset.prio!=null?+n.dataset.prio:null; };
const SNAP=()=>({vis:VISK(),pop:POPK()});
const inOrder=(sub,full)=>{ let j=0; for(const k of sub){ const i=full.indexOf(k,j); if(i<0) return false; j=i+1; } return true; };
const FW=async(px)=>{ T().style.maxWidth=px?px+'px':''; await w(700); };
const sel=async(id)=>{ let b=null; for(let i=0;i<30&&!b;i++){ b=q('[data-sel=\"'+id+'\"]'); if(!b){ const p=q('[data-tab=\"props\"]'); if(p) p.click(); await w(250); } } if(!b) return false; b.click(); await w(700); return T().classList.contains('show'); };
"""
SL0 = "const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s); const qa=(s)=>[...document.querySelectorAll(s)]; const J=(o)=>JSON.stringify(o);\n" + LKEY + COMMON + "await until(()=>q('#host .rs-el'),15000); await w(500);\n"
SL = [
    dict(name="  (준비) 슬라이드 창 2600 · 글 요소(e01) 고름 · 서식 줄 원래 순서 기록", cdp=SIZE(2600),
         js=SL0 + "await FW(0); const ok=await sel('e01'); window.__lfull=VISK(); const src=await (await fetch('studio.js',{cache:'no-store'})).text(); return J({ok,ftbPrioSrc:src.includes('function ftbPrio'),n:window.__lfull.length,full:PSET(window.__lfull),pop:POPK()});", dump=True),
    dict(name="⑪ 슬라이드 #ftb 넓을 때 - ⋯ 없음 · 구분선 말고 모든 단위에 data-prio",
         js=SL0 + "const m=MORE(); const noP=ITEMS().filter(n=>KEY(n)!=='sep'&&n.dataset.prio==null).map(KEY); return (!m||m.hidden)&&POPK().length===0&&!noP.length&&window.__lfull.length>3||J({noP,pop:POPK(),m:m&&!m.hidden});"),
    dict(name="⑫ #ftb 520 - 메모 · 잠금 · 바꾸기(≡) 먼저 ⋯ · 크기 · 글자색 · 굵게 남음 · 순서 · 분리형 함께",
         js=SL0 + "await FW(520); const s=SNAP(), F=window.__lfull; window.__l520=s; const tie=TIE('#ftb'); const has=(k)=>s.pop.includes(k), vis=(k)=>s.vis.some(x=>x===k||x.startsWith(k));"
            " return has('memo')&&has('lock')&&s.pop.some(k=>/^conv/.test(k))&&vis('size:size')&&vis('bold')&&s.vis.some(k=>/color/.test(k))&&inOrder(s.vis,F)&&inOrder(s.pop,F)&&!tie.length&&NOOV()||J({tw:T().clientWidth,vis:PSET(s.vis),pop:PSET(s.pop),tie});"),
    dict(name="⑬ #ftb 300 - 크기 · 글자색 · 굵게만(보이는 단위 prio ≥ 9) · 분리형 함께",
         js=SL0 + "await FW(300); const s=SNAP(), F=window.__lfull; const tie=TIE('#ftb'); const low=s.vis.filter(k=>PR(k)<9);"
            " return s.vis.some(k=>k==='size:size')&&s.vis.includes('bold')&&s.vis.some(k=>/color/.test(k))&&!low.length&&inOrder(s.vis,F)&&!tie.length&&NOOV()||J({tw:T().clientWidth,vis:PSET(s.vis),pop:s.pop.length,low,tie});"),
    dict(name="⑭ 300 에서 ⋯ 연 채 다른 요소(e02 표)를 고르면 ⋯ 창 닫히고 새로 나뉨(표 단위로)",
         js=SL0 + "MORE().click(); await w(300); const open=POP()&&!POP().hidden; await sel('e02'); await w(500); const P=POP(); const closed=!P||P.hidden; const s=SNAP(); const all=[...s.vis,...s.pop]; const tbl=all.some(k=>/^(c|tblop|tconv|crowcol|cmerge)/.test(k)); const tie=TIE('#ftb');"
            " return open&&closed&&tbl&&!tie.length&&NOOV()||J({open,closed,vis:PSET(s.vis),pop:PSET(s.pop),tie});"),
    dict(name="⑮ 글 편집 중(e01 두 번 누름) #ftb 200 - 안내 글(prio 1) 먼저 ⋯ · 글자 서식 단추(prio 10) 남음 · 분리형 함께",
         js=SL0 + "await FW(0); const el=q('#host .rs-el[data-id=\"e01\"]'); const r=el.getBoundingClientRect(); const o={bubbles:true,cancelable:true,clientX:r.left+r.width/2,clientY:r.top+r.height/2,button:0,detail:2}; let tg=document.elementFromPoint(o.clientX,o.clientY)||el; for(const t of ['mousedown','mouseup','click']) tg.dispatchEvent(new MouseEvent(t,o)); await w(150); tg=document.elementFromPoint(o.clientX,o.clientY)||el; for(const t of ['mousedown','mouseup','click','dblclick']) tg.dispatchEvent(new MouseEvent(t,o)); const ed=await until(()=>q('#stage .editor:not(.cell)'),4000);"
            " await FW(300); const a=SNAP(), a3={vis:PSET(a.vis),pop:PSET(a.pop)}; await FW(200); const s=SNAP(); const tie=TIE('#ftb'); const hint=s.pop.some(k=>/^pt:/.test(k)); const marks=s.vis.filter(k=>/^(mark|last):/.test(k)); const lowVis=s.vis.filter(k=>PR(k)<10); const d={vis:PSET(s.vis),pop:PSET(s.pop),w300:a3,tw:T().clientWidth};"
            " const E=q('#stage .editor'); if(E) E.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true,cancelable:true})); await w(400); await FW(0);"
            " return !!ed&&hint&&marks.length>=3&&!lowVis.length&&!tie.length||J({ed:!!ed,tie,...d});"),
    dict(name="  (정리) 서식 줄 너비 · 창 크기 원래대로", cdp=CLEAR, js=SL0 + "await FW(0); return 'ok';", dump=True),
]

SRC = json.loads((OUT.parent / "clipx_test.json").read_text(encoding="utf-8"))
doc = {"base": "http://127.0.0.1:5667", "timeout": 600, "pages": [
    SRC["pages"][0],
    {"url": "/studio/page.html?deck=zclippage", "wait": 3000, "steps": PG},
    {"url": "/studio/sheet.html?deck=zclipsheet", "wait": 3000, "steps": SH},
    {"url": "/studio/#ftbhtest/1", "wait": 3000, "steps": SL},
]}
OUT.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
print("ok", OUT)
