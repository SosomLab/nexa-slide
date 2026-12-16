# PG-101 ② 너비가 다른 단에서 표 행 나눔 시나리오 → studio/tests/scenarios/colrow101_test.json
# 덱(editor_ui_test.py 고정물): zcr12(1:2) · zcr121(1:2:1 · 가운데 단 시작) · zcr21(2:1 - 모양 info) · zcrsmall(안 넘치는 표)
import json
from pathlib import Path

OUT = Path(__file__).resolve().parents[4] / "studio" / "tests" / "scenarios" / "colrow101_test.json"
P = r"""const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s); const J=(o)=>JSON.stringify(o);
await until(()=>window.NexaPageEditor&&window.NexaPageEditor.S&&q('#ed > [data-id]'),15000); const E=window.NexaPageEditor, S=E.S, PF=window.NexaPagePerf;
const settle=async()=>{let n=-1,k=0; for(let i=0;i<60&&k<4;i++){await w(150); if(PF.runs===n)k++; else {k=0; n=PF.runs;}}};
await settle();
const el=(id)=>q('#ed > [data-id="'+id+'"]'); const ed=q('#ed'), er=ed.getBoundingClientRect(), z=er.width/(ed.offsetWidth||1);
const tb=()=>el('tb'); const rows=(t)=>[...(t||tb()).rows].filter(r=>!r.classList.contains('pg-gaprow')&&!r.classList.contains('pg-headrep'));
const sheets=()=>[...document.querySelectorAll('#sheets > .pg-sheet')].map(s=>s.getBoundingClientRect());
const pageOf=(r)=>{const y=(r.top+r.bottom)/2; return sheets().findIndex(s=>y>=s.top&&y<=s.bottom);};
const X=(t,c)=>er.left+(t._pgXs?t._pgXs[c]:0)*z, W=(t,c)=>(t._pgWs?t._pgWs[c]:0)*z;
const colOf=(t,x)=>{let b=0; for(let c=0;c<(t._pgXs||[]).length;c++) if(x>=X(t,c)-2) b=c; return b;};
const R=(e)=>{const r=e.getBoundingClientRect(); return {l:Math.round(r.left),r:Math.round(r.right),t:Math.round(r.top),b:Math.round(r.bottom),w:Math.round(r.width)};};
"""
RIGHT_OK = "rows().every(r=>{const q=r.getBoundingClientRect(), c=colOf(tb(),q.left); return q.right<=X(tb(),c)+W(tb(),c)+1;})"
pg12 = [
    {"name": "① 1:2 2단 - 첫 단을 넘치는 표가 행부터 둘째 단 머리로(tr.pg-colfirst 또는 머리글 사본 뒤 첫 행) · 조각 왼쪽 끝 = 둘째 단 x(±1px)",
     "js": P + r"""const cr=rows().filter(r=>r.classList.contains('pg-colrow')); if(!cr.length) return 'pg-colrow 없음 '+J({n:rows().length});
const l=cr[0].getBoundingClientRect().left, x1=X(tb(),1); return (Math.abs(l-x1)<=1&&pageOf(cr[0].getBoundingClientRect())===0)||J({l,x1,xs:tb()._pgXs,ws:tb()._pgWs,z});"""},
    {"name": "② 표 너비 = 좁은 단(첫 단) 너비 − 들여쓰기(±1px) · 어느 조각도 제 단 오른쪽 끝을 넘지 않음",
     "js": P + r"""const tw=tb().getBoundingClientRect().width, w0=W(tb(),0)-(tb()._pgInd||0)*z; const ok=Math.abs(tw-w0)<=1&&""" + RIGHT_OK + r"""; return ok||J({tw,w0,ind:tb()._pgInd,ws:tb()._pgWs});"""},
    {"name": "③ 머리글 행 → 둘째 단 조각 머리에 tr.pg-headrep.pg-colrow · 세로 합친 칸(rowspan 2)의 두 행이 같은 단(묶음 안 갈라짐)",
     "js": P + r"""const hr=[...tb().rows].filter(r=>r.classList.contains('pg-headrep')&&r.classList.contains('pg-colrow')); const bad=[];
for(const td of tb().querySelectorAll('td[rowspan="2"],th[rowspan="2"]')){const a=td.parentElement, rs=[...tb().rows], b=rs[rs.indexOf(a)+1]; if(!b) continue; let nb=b; while(nb&&(nb.classList.contains('pg-gaprow')||nb.classList.contains('pg-headrep'))) nb=rs[rs.indexOf(nb)+1];
 const qa=a.getBoundingClientRect(), qb=nb.getBoundingClientRect(); if(Math.abs(qa.left-qb.left)>2||pageOf(qa)!==pageOf(qb)) bad.push(a.dataset.id);}
const hx=hr.length?hr[0].getBoundingClientRect().left:null; return (hr.length>=1&&Math.abs(hx-X(tb(),1))<=1&&!bad.length)||J({hr:hr.length,hx,bad});"""},
    {"name": "⑤ 쪽 나눔이 끝난 뒤 다시 돌려 changed 0 · 처음 passes ≤ 7 · 다시 돌린 passes 1~2(왔다 갔다 안 함)",
     "js": P + r"""const p0=PF.passes; E.flow.rerun(); await settle(); return (PF.changed===0&&p0<=7&&PF.passes<=2)||J({p0,passes:PF.passes,changed:PF.changed});"""},
    {"name": "⑥ 첫 조각 마지막 행에서 ↓ → 둘째 단 조각 첫 행 칸으로 · Tab → 같은 행 다음 칸",
     "pre": P + r"""const rs=rows(), k=rs.findIndex(r=>r.classList.contains('pg-colrow')&&!r.classList.contains('pg-headrep')); window.__k=k; const c=rs[k-1].querySelectorAll('.pg-cell'); const cell=c[c.length-1]; cell.focus();
const rg=document.createRange(); rg.selectNodeContents(cell); rg.collapse(false); const s=getSelection(); s.removeAllRanges(); s.addRange(rg);""",
     "cdp": [{"method": "Input.dispatchKeyEvent", "params": {"type": "rawKeyDown", "key": "ArrowDown", "code": "ArrowDown", "windowsVirtualKeyCode": 40}}, {"method": "Input.dispatchKeyEvent", "params": {"type": "keyUp", "key": "ArrowDown", "code": "ArrowDown", "windowsVirtualKeyCode": 40}, "wait": 250}],
     "js": P + r"""const a=document.activeElement, tr=a&&a.closest&&a.closest('tr'); const want=rows()[window.__k]; return (tr===want)||J({k:window.__k,got:tr&&tr.dataset.id,want:want&&want.dataset.id});"""},
    {"name": "  (이어서) Tab → 같은 조각 행의 다음 칸",
     "cdp": [{"method": "Input.dispatchKeyEvent", "params": {"type": "rawKeyDown", "key": "Tab", "code": "Tab", "windowsVirtualKeyCode": 9}}, {"method": "Input.dispatchKeyEvent", "params": {"type": "keyUp", "key": "Tab", "code": "Tab", "windowsVirtualKeyCode": 9}, "wait": 250}],
     "js": P + r"""const a=document.activeElement, td=a&&a.closest&&a.closest('td,th'), tr=td&&td.parentElement; const want=rows()[window.__k]; return (tr===want||(tr&&rows().indexOf(tr)===window.__k+1))||J({got:tr&&tr.dataset.id,want:want.dataset.id});"""},
    {"name": "  둘째 단 조각 행 높이에서 단 사이 틈 오른쪽 절반 → 그 높이의 조각 행 고르기(S.csel 행 · gapPick → 표 가장자리 pick)",
     "cdpJs": P + r"""const r=rows().filter(r=>r.classList.contains('pg-colrow'))[3].getBoundingClientRect(); const x=(X(tb(),0)+W(tb(),0)+X(tb(),1))/2+2, y=(r.top+r.bottom)/2; window.__gy=y;
return JSON.stringify([{method:'Input.dispatchMouseEvent',params:{type:'mousePressed',x,y,button:'left',clickCount:1}},{method:'Input.dispatchMouseEvent',params:{type:'mouseReleased',x,y,button:'left',clickCount:1},wait:300}]);""",
     "js": P + r"""const L=S.csel&&S.csel.line; const t=S.deck.blocks.find(b=>b.id==='tb'); const tr=L&&L.what==='row'&&el('tb').querySelector('tr[data-id="'+t.rows[L.a].id+'"]'); const tq=tr&&tr.getBoundingClientRect();
return (!!tr&&tr.classList.contains('pg-colrow')&&tq.top<=window.__gy+1&&tq.bottom>=window.__gy-1)||J({line:L,tr:tr&&tr.dataset.id,top:tq&&tq.top,bot:tq&&tq.bottom,y:window.__gy});"""},
    {"name": "  행 추가(모형에 행 하나 넣고 다시 흐름) → 행 수 +1 · 모든 조각 제 단 안 · 겹침 없음 · 되돌림",
     "js": P + r"""const t=JSON.parse(JSON.stringify(S.deck.blocks.find(b=>b.id==='tb'))), n0=rows().length; const nr=JSON.parse(JSON.stringify(t.rows[2])); nr.id='tbrX'; nr.cells.forEach((c,i)=>{c.id='tbcX'+i; c.blocks=[{id:'tbpX'+i,type:'p',runs:[{t:'새 행'}]}]; delete c.rowspan;}); t.rows.splice(3,0,nr);
S.deck.blocks=S.deck.blocks.map(b=>b.id==='tb'?t:b); E.ed.refresh(); E.flow.rerun(); await settle();
const ok1=rows().length===n0+1&&""" + RIGHT_OK + r"""; const ov=[]; const rs=rows().map(r=>r.getBoundingClientRect()); for(let i=1;i<rs.length;i++){const a=rs[i-1],b=rs[i]; if(Math.abs(a.left-b.left)<2&&b.top<a.bottom-1&&pageOf(a)===pageOf(b)) ov.push(i);}
const t2=JSON.parse(JSON.stringify(t)); t2.rows.splice(3,1); S.deck.blocks=S.deck.blocks.map(b=>b.id==='tb'?t2:b); E.ed.refresh(); E.flow.rerun(); await settle(); return (ok1&&!ov.length&&rows().length===n0)||J({n0,n:rows().length,ov:ov.slice(0,4)});"""},
]
RERUN = {"name": "  다시 돌려 changed 0 · 처음 passes ≤ 7 · 다시 돌린 passes 1~2(두 번 돌려 둘째도 0)",
         "js": P + r"""const p0=PF.passes; E.flow.rerun(); await settle(); const c1=PF.changed; E.flow.rerun(); await settle(); return (c1===0&&PF.changed===0&&p0<=7&&PF.passes<=2)||J({p0,c1,passes:PF.passes,changed:PF.changed});"""}
WHOLE = r"""const t=tb(), rs=rows(); const ls=new Set(rs.map(r=>Math.round(r.getBoundingClientRect().left))); const cr=document.querySelectorAll('#ed tr.pg-colrow').length;"""
# 규칙(개발 6d8bea0): 가장 좁은 단에서만 행 나눔 · 넓은 단 가운데서 넘치면 표째 다음 단(거기가 가장 좁고 넘치면 거기서 나눔) · 넓은 단 머리서 넘치면 통째(넘침)
def AT(c, p, split, name):
    """표 첫 행 = p쪽 c단 · 표 너비 = c단 너비 · split 이면 옮겨 그린 행이 있고 조각 왼쪽 = 놓인 단 x(±1) · 아니면 옮겨 그린 행 0 · 모든 조각 제 단 안"""
    return {"name": name, "js": P + WHOLE + r"""const q0=rs[0].getBoundingClientRect(), tw=t.getBoundingClientRect().width, wc=W(t,""" + str(c) + r""")-(t._pgInd||0)*z;
const lf=rs.filter(r=>r.classList.contains('pg-colrow')&&!r.classList.contains('pg-headrep')).map(r=>{const x=r.getBoundingClientRect().left; return Math.round(Math.abs(x-X(t,colOf(t,x))));}).filter(d=>d>1);
const ok=colOf(t,q0.left)===""" + str(c) + r"""&&pageOf(q0)===""" + str(p) + r"""&&Math.abs(tw-wc)<=1&&""" + ("cr>0&&!lf.length" if split else "cr===0") + r"""&&""" + RIGHT_OK + r""";
return ok||J({c0:colOf(t,q0.left),p0:pageOf(q0),tw,wc,cr,lf:lf.slice(0,4),xs:t._pgXs,ws:t._pgWs});"""}


pg121 = [
    AT(2, 0, True, "④ 1:2:1 가운데(넓은) 단 가운데서 넘침 → 표째 셋째(가장 좁은) 단으로 · 거기서 행 나눔(다음 쪽 첫 단) · 표 너비 = 셋째 단 · 조각 왼쪽 = 놓인 단 x"),
    RERUN,
]
pg21 = [
    AT(1, 0, True, "⑦ 2:1 넓은 단 가운데서 넘침 → 표째 둘째(가장 좁은) 단으로 · 거기서 행 나눔(다음 쪽 첫 단 - 넓어도 좁은 너비 그대로) · 표 너비 = 둘째 단"),
    RERUN,
]
pg121a = [
    {"name": "④' 1:2:1 첫(좁은) 단 시작 - 뒤 단이 모두 시작 단 이상 → 세 단에 걸쳐 행 나눔 · 표 너비 = 첫 단 너비 · 조각 왼쪽 = 둘째 · 셋째 단 x(±1) · 넓은 단에서는 왼쪽에 붙음 · 제 단 안",
     "js": P + r"""const t=tb(), tw=t.getBoundingClientRect().width, w0=W(t,0)-(t._pgInd||0)*z; const rs=rows().filter(r=>pageOf(r.getBoundingClientRect())===0); const cols=new Set(rs.map(r=>colOf(t,r.getBoundingClientRect().left)));
const lefts=[1,2].map(c=>{const r=rs.find(r=>colOf(t,r.getBoundingClientRect().left)===c); return r?Math.abs(r.getBoundingClientRect().left-X(t,c)):99;});
return (Math.abs(tw-w0)<=1&&cols.size===3&&lefts.every(d=>d<=1)&&""" + RIGHT_OK + r""")||J({tw,w0,cols:[...cols],lefts});"""},
    RERUN,
]
pgsmall = [
    {"name": "회귀 - 너비가 다른 단에서 안 넘치는 표는 제 단 너비(왼 단 ta = 좁은 단 · 오른 단 tw = 넓은 단 ±1px) · 옮겨 그린 행 없음",
     "js": P + r"""const a=el('ta'), b=el('tw'); const wa=a.getBoundingClientRect().width, wb=b.getBoundingClientRect().width, ea=W(a,0)-(a._pgInd||0)*z, eb=W(b,1)-(b._pgInd||0)*z;
return (Math.abs(wa-ea)<=1&&Math.abs(wb-eb)<=1&&!document.querySelector('#ed tr.pg-colrow'))||J({wa,ea,wb,eb});"""},
]
pg12b = [
    AT(0, 1, True, "⑧ 1:2 둘째(넓은) 단 가운데서 넘침 → 표째 다음 쪽 첫(가장 좁은) 단으로 · 거기서 행 나눔 · 표 너비 = 첫 단"),
    RERUN,
]
FN = r"""const bad=[]; const refs=[...document.querySelectorAll('#ed [data-fn]')];
for(const r of refs){const p=pageOf(r.getBoundingClientRect()); const box=q('.pg-fnotes[data-page="'+(p+1)+'"]'); if(!box||![...box.querySelectorAll('.pg-fnote')].some(n=>n.textContent.includes(r.dataset.fn))) bad.push({fn:r.dataset.fn,p});}
const body=[...rows(),el('h0'),el('h9')].map(e=>e.getBoundingClientRect()); const ov=[];
for(const box of document.querySelectorAll('.pg-fnotes')){const k=+box.dataset.page-1, top=box.getBoundingClientRect().top; const mb=Math.max(...body.filter(b=>pageOf(b)===k).map(b=>b.bottom)); if(mb>top+1) ov.push({k,mb:Math.round(mb),top:Math.round(top)});}
return (refs.length===3&&!bad.length&&!ov.length)||J({refs:refs.length,bad,ov});"""
pgfn = [
    AT(1, 0, True, "⑨ 각주 든 2:1 - zcr21 과 같은 자리(표째 둘째 단 · 행 나눔)"),
    {"name": "  각주 3개가 모두 참조와 같은 쪽 각주 칸에 · 각주 칸이 그 쪽 본문(표 행 · 문단) 아래(겹침 없음)", "js": P + FN},
    RERUN,
]
RERUN_INFO = dict(RERUN, name="  (info) 다시 돌려 passes · changed - 통째로 넘친 표 뒤 문단 push 가 pass 마다 1.6px 기어감(전부터 · PG-188)", dump=True,
                  js=P + r"""const p0=PF.passes; E.flow.rerun(); await settle(); return J({p0,passes:PF.passes,changed:PF.changed});""")
pg21h = [
    AT(0, 0, False, "⑩ 2:1 넓은 단 머리에서 넘침 → 그 단에 통째(넘친 채 · 예전과 같음) · 옮겨 그린 행 0 · 표 너비 = 넓은 단"),
    RERUN,  # PG-188 고친 뒤(74028d8) 판정으로 올림 - 전: info p0 4 · passes 4 · changed 1 → 후: p0 3 · passes 2 · changed 0
]
pg12c = [
    AT(1, 0, False, "⑪ 1:2 좁은 단에서 첫 행(아주 긴 칸)도 안 들어가 넓은 단으로 → 통째 · 옮겨 그린 행 0 · 표 너비 = 넓은 단"),
    RERUN,
]
pglong = [
    {"name": "(dump) 긴 다단 문서 쪽 나눔 시간 - 쪽 수 · 처음 flow ms · passes · 다시 돌리기 5번 flow ms 중앙값 · passes · changed",
     "dump": True,
     "js": P + r"""const n=document.querySelectorAll('#sheets > .pg-sheet').length, f0=Math.round(PF.flow), p0=PF.passes; const ms=[], ps=[], ch=[];
for(let i=0;i<5;i++){E.flow.rerun(); await settle(); ms.push(Math.round(PF.flow)); ps.push(PF.passes); ch.push(PF.changed);}
ms.sort((a,b)=>a-b); return J({pages:n,first:{ms:f0,passes:p0},rerun:{med:ms[2],ms,passes:ps,changed:ch}});"""},
]
doc = {"base": "http://127.0.0.1:5667", "timeout": 600, "pages": [
    {"url": "/studio/page.html?deck=zcr12", "wait": 2500, "steps": pg12},
    {"url": "/studio/page.html?deck=zcr121", "wait": 2500, "steps": pg121},
    {"url": "/studio/page.html?deck=zcr21", "wait": 2500, "steps": pg21},
    {"url": "/studio/page.html?deck=zcr121a", "wait": 2500, "steps": pg121a},
    {"url": "/studio/page.html?deck=zcr12b", "wait": 2500, "steps": pg12b},
    {"url": "/studio/page.html?deck=zcrfn", "wait": 2500, "steps": pgfn},
    {"url": "/studio/page.html?deck=zcr21h", "wait": 2500, "steps": pg21h},
    {"url": "/studio/page.html?deck=zcr12c", "wait": 2500, "steps": pg12c},
    {"url": "/studio/page.html?deck=zcrsmall", "wait": 2500, "steps": pgsmall},
    {"url": "/studio/page.html?deck=zcrlong", "wait": 2500, "steps": pglong}]}
OUT.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
print("ok", OUT)
