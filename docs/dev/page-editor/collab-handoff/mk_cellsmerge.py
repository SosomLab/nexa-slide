# 0.26.6 후보 · PG-134 ④(개발 3d1b3d6 · c5c6f3b) - 슬라이드 · 페이지 표 N×M 합치기 · 칸 범위 붙여넣기 병합 → studio/tests/scenarios/cellsmerge_test.json
# 슬라이드: 칸 하나 메뉴 = '오른쪽 칸과 합치기' · '아래 칸과 합치기'(끝 열/행이면 꺼짐) · 여러 칸 = '고른 칸 합치기'(글은 왼쪽 위 칸에 읽는 순서) ·
#   Ctrl 로 띄엄띄엄 고름 = '고른 칸 합치기' 꺼짐 + 서식 줄 ⊞ 는 알림만 · 칸 › '병합 풀기' · 병합 있는 범위 복사 → 붙인 자리에 같은 병합 · 밖 HTML 표(colspan) → 병합.
# 페이지: 2×2 범위 메뉴 = '고른 칸 합치기'(오른쪽 · 아래 칸과 합치기 없음) · 칸 › '병합 풀기'.
# 덱 = zcm(슬라이드) · zcmp(페이지) - 이 시나리오 전용. 클립보드는 가짜(navigator.clipboard 대체 · /api/clip-* 막음 - clip224 PG-160a 앞부분의 stub · tap).
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
SC = ROOT / "studio" / "tests" / "scenarios"
OUT = SC / "cellsmerge_test.json"

src = json.loads((SC / "clip224_ui_test.json").read_text(encoding="utf-8"))
def body(prefix, cut):
    for p in src["pages"]:
        for s in p["steps"]:
            if s["name"].startswith(prefix):
                js = s["js"]; i = js.find(cut); assert i > 0, (prefix, cut); return js[:i] + "\n"
    raise SystemExit("없음 " + prefix)
SLP = body("PG-160a", "\nawait goS(1);").replace("zc24slide", "zcm")

# 공용 - 메뉴 단추 이름(✓ · 단축키 · › 를 뺀 글) · 처음 화면 목록 · 묶음 열기 · 항목 누르기 · 메뉴 닫기(mk_menu14 와 같다)
MENU = r"""
const lab=(b)=>{const s=[...b.querySelectorAll('span')].filter(x=>!x.classList.contains('k')).map(x=>x.textContent.trim()).filter(Boolean); return s.length?s[s.length-1]:b.textContent.replace('›','').trim();};
const items=()=>[...document.querySelectorAll('.menu button:not([data-back])')].map(lab);
const btn=(t)=>[...document.querySelectorAll('.menu button')].find(b=>lab(b)===t)||null;
const st=(t)=>{const b=btn(t); return b?(b.disabled?'off':'on'):'none';};
const openG=async(n)=>{const g=[...document.querySelectorAll('.menu button[data-sub]')].find(b=>lab(b)===n); if(g){ g.click(); await new Promise(r=>setTimeout(r,300)); } return !!g;};
const pickI=async(t)=>{const b=btn(t); if(!b) return 'no item '+t; if(b.disabled) return 'disabled '+t; b.click(); await new Promise(r=>setTimeout(r,450)); return true;};
const closeM=async()=>{if(document.querySelector('.menu')){ document.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true,cancelable:true})); await new Promise(r=>setTimeout(r,150)); } document.querySelectorAll('.menu').forEach(m=>m.remove());};
"""

# 슬라이드 도우미 - 칸 자리(격자 계산 → 화면 좌표) · 표 고르기 · 칸 누르기(Ctrl/Shift) · 끌어 범위 · 오른쪽 클릭 · 병합 읽기(렌더 표 merge / 표 객체 span) · 알림 갈고리
SB = r"""
if(!window.__toastHook){ window.__toastHook=1; window.__toasts=[]; const tb=q('#toast'); if(tb) new MutationObserver(()=>{const t=(tb.textContent||'').trim(); if(t&&window.__toasts[window.__toasts.length-1]!==t) window.__toasts.push(t);}).observe(tb,{childList:true,subtree:true,characterData:true}); }
const T0=()=>window.__toasts.length, TS=(n)=>window.__toasts.slice(n);
const cpt=(id,r,c)=>{const el=EL(id), g=Render.tableGrid(el), b=E(id).getBoundingClientRect(), sx=b.width/el.w, sy=b.height/el.h; let x=0,y=0; for(let j=0;j<c;j++) x+=g.colW[j]; for(let i=0;i<r;i++) y+=g.rowH[i]; return [b.left+(x+g.colW[c]/2)*sx, b.top+(y+g.rowH[r]/2)*sy];};
const PD=(x,y,o)=>{const t=document.elementFromPoint(x,y)||document.body; t.dispatchEvent(new PointerEvent('pointerdown',{bubbles:true,cancelable:true,button:0,clientX:x,clientY:y,pointerId:1,isPrimary:true,...(o||{})}));};
const PU=(x,y)=>window.dispatchEvent(new PointerEvent('pointerup',{bubbles:true,clientX:x,clientY:y,pointerId:1}));
const PM=(x,y)=>window.dispatchEvent(new PointerEvent('pointermove',{bubbles:true,clientX:x,clientY:y,buttons:1,pointerId:1}));
const selT=async(id)=>{await closeM(); await esc(); const b0=E(id).getBoundingClientRect(); PD(b0.left+4,b0.top+4); PU(b0.left+4,b0.top+4); await w(250); return S.sel===id;};
const tapCell=async(id,r,c,o)=>{const [x,y]=cpt(id,r,c); PD(x,y,o); await w(40); PU(x,y); await w(250);};
const dragCells=async(id,a,b)=>{const [x1,y1]=cpt(id,a[0],a[1]), [x2,y2]=cpt(id,b[0],b[1]); PD(x1,y1); await w(60); PM((x1+x2)/2,(y1+y2)/2); await w(60); PM(x2,y2); await w(60); PU(x2,y2); await w(300);};
const keys=()=>S.cell?[...S.cell.set].sort():[];
const ctxCell=async(id,r,c)=>{await closeM(); const [x,y]=cpt(id,r,c); const t=document.elementFromPoint(x,y)||E(id); t.dispatchEvent(new MouseEvent('contextmenu',{bubbles:true,cancelable:true,clientX:x,clientY:y,button:2})); await w(350); return items();};
const MS=(el)=>{if(!el) return null; if(el.type==='table') return (el.merge||[]).map(m=>m.join(',')).sort(); const o=[]; (el.rows||[]).forEach((row,r)=>((row&&row.cells)||[]).forEach((x,c)=>{if(x&&typeof x==='object'&&Array.isArray(x.span)&&(x.span[0]>1||x.span[1]>1)) o.push([r,c,x.span[0],x.span[1]].join(','));})); return o.sort();};
const cv=(el,r,c)=>{if(el.type==='table') return (el.rows[r]||[])[c]; const x=((el.rows[r]||{}).cells||[])[c]; return x&&typeof x==='object'?x.v:x;};
const SNAP=(id)=>J(EL(id));
"""
SL0 = SLP + MENU + SB

SETUP = r"""const put=async(id,d)=>(await fetch('/api/deck/'+id,{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)})).status;
const sl={title:'표 합치기',slides:[
 {id:'s1',elements:[{id:'e1',type:'table',x:60,y:60,w:480,h:180,header:false,colW:[1,1,1],rows:[['a','b','c'],['d','e','f'],['g','h','i']]}]},
 {id:'s2',elements:[{id:'e2',type:'table',x:60,y:60,w:480,h:200,header:false,colW:[1,1,1,1],rows:[['M','','x','y'],['p','q','r','s'],['1','2','3','4'],['5','6','7','8']],merge:[[0,0,1,2]]}]},
 {id:'s3',elements:[{id:'e3',type:'table',x:60,y:60,w:480,h:180,header:false,colW:[1,1,1],rows:[['a','b','c'],['d','e','f'],['g','h','i']]}]}]};
const tp=await (await fetch('/api/deck/zzcmpage')).json(); delete tp.version; const P=(id,x)=>({id,type:'p',runs:[{t:x}]}); const C=(id,x)=>({id,blocks:[P('p'+id,x)]});
const pg={...tp,id:'zcmp',title:'표 합치기 페이지',objects:[],blocks:[P('p01','첫'),{id:'tq',type:'table',cols:[34,33,33],rows:[
 {id:'q0',cells:[C('k1','A'),C('k2','B'),C('k3','C')]},{id:'q1',cells:[C('k4','D'),C('k5','E'),C('k6','F')]},{id:'q2',cells:[C('k7','G'),C('k8','H'),C('k9','I')]}]},P('p02','끝')]};
const a=await put('zcm',sl), b=await put('zcmp',pg); return a===200&&b===200||JSON.stringify({a,b});"""

SL = [
    ("  (알림 지연 끔 - 시험 갈고리 · 칸 클립 시험과 같다)", "window.__nxNoticeMs = 0; return true;"),
    ("① 칸 하나(e1 1,1) 오른쪽 클릭 → 처음 화면 ≤14 · '오른쪽 칸과 합치기' · '아래 칸과 합치기' 켜짐 · '고른 칸 합치기' 없음 · 끝 칸(2,2) = 둘 다 꺼짐 · 끝 열(0,2) = 오른쪽만 꺼짐 · 끝 행(2,0) = 아래만 꺼짐 · '오른쪽 칸과 합치기' 실행 = merge 1,1,1,2 · 글 'e\nf' · 실행 취소 1회",
     SL0 + "await goS(1); const s0=SNAP('e1'); if(!await selT('e1')) return 'no select';\n"
     "await tapCell('e1',1,1); const top=await ctxCell('e1',1,1); const a={n:top.length,r:st('오른쪽 칸과 합치기'),b:st('아래 칸과 합치기'),g:st('고른 칸 합치기')};\n"
     "await tapCell('e1',2,2); await ctxCell('e1',2,2); const z={r:st('오른쪽 칸과 합치기'),b:st('아래 칸과 합치기')};\n"
     "await tapCell('e1',0,2); await ctxCell('e1',0,2); const lc={r:st('오른쪽 칸과 합치기'),b:st('아래 칸과 합치기')};\n"
     "await tapCell('e1',2,0); await ctxCell('e1',2,0); const lr={r:st('오른쪽 칸과 합치기'),b:st('아래 칸과 합치기')};\n"
     "await tapCell('e1',1,1); await ctxCell('e1',1,1); const r=await pickI('오른쪽 칸과 합치기'); await w(300); const el=EL('e1'); const m=MS(el), v=[cv(el,1,1),cv(el,1,2)];\n"
     "await closeM(); await undo(1); await w(300); const back=SNAP('e1')===s0;\n"
     "const ok=a.n<=14&&a.r==='on'&&a.b==='on'&&a.g==='none'&&z.r==='off'&&z.b==='off'&&lc.r==='off'&&lc.b==='on'&&lr.r==='on'&&lr.b==='off'&&r===true&&J(m)===J(['1,1,1,2'])&&v[0]==='e\\nf'&&v[1]===''&&back;\n"
     "return ok||J({top,a,z,lc,lr,r,m,v,back});"),
    ("② 2×2 범위(e1 0,0~1,1) 끌어 고름 → 메뉴 '고른 칸 합치기' 하나(켜짐 · 오른쪽 · 아래 칸과 없음) → 병합 0,0,2,2 · 왼쪽 위 칸 글 'a\nb\nd\ne'(읽는 순서) · 나머지 세 칸 빔 · 다른 칸 그대로 · 실행 취소 1회로 원래대로",
     SL0 + "await goS(1); const s0=SNAP('e1'); if(!await selT('e1')) return 'no select'; await dragCells('e1',[0,0],[1,1]); const ks=keys();\n"
     "const top=await ctxCell('e1',1,1); const a={n:top.length,g:st('고른 칸 합치기'),r:st('오른쪽 칸과 합치기'),b:st('아래 칸과 합치기')};\n"
     "const n=T0(); const r=await pickI('고른 칸 합치기'); await w(300); const el=EL('e1'), m=MS(el), g=[0,1,2].map(i=>[0,1,2].map(j=>cv(el,i,j))); const t=TS(n);\n"
     "await closeM(); await undo(1); await w(300); const back=SNAP('e1')===s0;\n"
     "const ok=J(ks)===J(['0,0','0,1','1,0','1,1'])&&a.n<=14&&a.g==='on'&&a.r==='none'&&a.b==='none'&&r===true&&J(m)===J(['0,0,2,2'])&&J(g)===J([['a\\nb\\nd\\ne','','c'],['','','f'],['g','h','i']])&&t.some(x=>/칸 4개를 합쳤습니다/.test(x))&&back;\n"
     "return ok||J({ks,top,a,r,m,g,t,back});"),
    ("③ Ctrl 로 대각선 두 칸(e1 0,0 · 1,1) 고름 → 메뉴 '고른 칸 합치기' 꺼짐 · 서식 줄 ⊞(cmerge) = 알림 '직사각형으로 고른 칸만 합칠 수 있습니다' · 문서 그대로(기록 없음)",
     SL0 + "await goS(1); const s0=SNAP('e1'); if(!await selT('e1')) return 'no select'; await tapCell('e1',0,0); await tapCell('e1',1,1,{ctrlKey:true}); const ks=keys();\n"
     "await ctxCell('e1',1,1); const g=st('고른 칸 합치기'); await closeM(); const ks2=keys();\n"
     "const n=T0(); const mb=q('[data-f=\"cmerge\"]'); if(mb) mb.click(); await w(400); const t=TS(n); const same=SNAP('e1')===s0; const ub=q('#undoBtn'), ud=ub&&ub.disabled;\n"
     "const ok=J(ks)===J(['0,0','1,1'])&&J(ks2)===J(ks)&&g==='off'&&!!mb&&t.includes('직사각형으로 고른 칸만 합칠 수 있습니다')&&same;\n"
     "return ok||J({ks,ks2,g,mb:!!mb,t,same,ud});"),
    ("④ 합친 칸(②처럼 2×2) 오른쪽 클릭 → 칸 › '병합 풀기' 켜짐 → 실행 = 병합 없음 · 글 'a\nb\nd\ne' 왼쪽 위 그대로 · 풀린 네 칸 고름 · 실행 취소 1회 = 다시 병합 0,0,2,2 · 한 번 더 = 처음",
     SL0 + "await goS(1); const s0=SNAP('e1'); if(!await selT('e1')) return 'no select'; await dragCells('e1',[0,0],[1,1]); await ctxCell('e1',1,1); const r0=await pickI('고른 칸 합치기'); await w(300); await closeM(); const s1=SNAP('e1');\n"
     "await tapCell('e1',0,0); const top=await ctxCell('e1',0,0); const top14=top.length<=14&&!top.includes('병합 풀기'); const og=await openG('칸'); const u=st('병합 풀기'); const r=await pickI('병합 풀기'); await w(300);\n"
     "const el=EL('e1'), m=MS(el), v=cv(el,0,0), ks=keys(); await closeM();\n"
     "await undo(1); await w(300); const re=SNAP('e1')===s1, m2=MS(EL('e1')); await undo(1); await w(300); const back=SNAP('e1')===s0;\n"
     "const ok=r0===true&&top14&&og&&u==='on'&&r===true&&m.length===0&&v==='a\\nb\\nd\\ne'&&J(ks)===J(['0,0','0,1','1,0','1,1'])&&re&&J(m2)===J(['0,0,2,2'])&&back;\n"
     "return ok||J({r0,top,og,u,r,m,v,ks,re,m2,back});"),
    ("④b 합치지 않은 칸 = 칸 › '병합 풀기' 꺼짐",
     SL0 + "await goS(1); if(!await selT('e1')) return 'no select'; await tapCell('e1',2,2); await ctxCell('e1',2,2); const og=await openG('칸'); const u=st('병합 풀기'); await closeM(); await esc(); return og&&u==='off'||J({og,u});"),
    ("⑤a 병합(0,0 가로 2칸)이 든 범위(e2 0,0~1,1) 복사 → 다른 자리(2,2)에 붙여넣기 → 그 자리에 같은 병합(2,2,1,2) · 옛 병합 그대로 · (2,2) M · (3,2) p · (3,3) q · 새 요소 없음 · 실행 취소 1회로 원래대로",
     SL0 + "await goS(2); const s0=SNAP('e2'); if(!await selT('e2')) return 'no select'; await dragCells('e2',[0,0],[1,1]); const ks=keys(); window.__W=[]; const c=await copyEv(); const rec=LSC()||{};\n"
     "await tapCell('e2',2,2); const ks2=keys(); const ids0=ids(); const pd=await pasteEv(c,document.body); await w(300); const el=EL('e2'); const m=MS(el), g=[[cv(el,2,2),cv(el,2,3)],[cv(el,3,2),cv(el,3,3)]], nn=newEls(ids0).length, ty=el.type;\n"
     "await undo(1); await w(300); const back=SNAP('e2')===s0;\n"
     "const ok=c.pd&&rec.part==='cells'&&J(ks2)===J(['2,2'])&&pd&&J(m)===J(['0,0,1,2','2,2,1,2'])&&J(g)===J([['M',''],['p','q']])&&nn===0&&back;\n"
     "return ok||J({ks,ks2,c:{p:c.p,pd:c.pd},part:rec.part,pd,ty,m,g,nn,back});"),
    ("⑤b 밖 HTML 표(둘째 행 colspan=2) 를 e3 (0,0) 에 붙여넣기 → 병합 1,0,1,2 · 글 가 나 다 / 합침 · (1,2) 끝 · 새 요소 없음 · 실행 취소 1회로 원래대로",
     SL0 + "await goS(3); const s0=SNAP('e3'); if(!await selT('e3')) return 'no select'; await tapCell('e3',0,0); const ks=keys(); const ids0=ids();\n"
     "const H='<html><body><table><tr><td>가</td><td>나</td><td>다</td></tr><tr><td colspan=\"2\">합침</td><td>끝</td></tr></table></body></html>';\n"
     "const pd=await pasteEv({p:'가\\t나\\t다\\n합침\\t\\t끝',h:H},document.body); await w(300); const el=EL('e3'); const m=MS(el), g=[0,1].map(i=>[0,1,2].map(j=>cv(el,i,j))), nn=newEls(ids0).length, ty=el.type;\n"
     "await undo(1); await w(300); const back=SNAP('e3')===s0;\n"
     "const ok=J(ks)===J(['0,0'])&&pd&&J(m)===J(['1,0,1,2'])&&J(g[0])===J(['가','나','다'])&&g[1][0]==='합침'&&g[1][2]==='끝'&&nn===0&&back;\n"
     "return ok||J({ks,pd,ty,m,g,nn,back});"),
]

# ---------------------------------------------------------------- 페이지 표
PH = r"""const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s); const qa=(s)=>[...document.querySelectorAll(s)]; const J=(o)=>JSON.stringify(o);
await until(()=>window.NexaPageEditor&&NexaPageEditor.S&&NexaPageEditor.S.deck&&q('#ed td[data-id="k1"]'),15000); await w(300);
const PS=NexaPageEditor.S; const TB=()=>PS.deck.blocks.find(b=>b.id==='tq');
const shape=()=>TB().rows.map(r=>r.cells.map(c=>c.id+(c.colspan>1?'c'+c.colspan:'')+(c.rowspan>1?'r'+c.rowspan:'')));
const txt=(cid)=>{for(const r of TB().rows) for(const c of r.cells) if(c.id===cid) return (c.blocks||[]).map(b=>(b.runs||[]).map(x=>x.t).join('')); return null;};
""" + MENU + r"""
const md=(cid,o)=>{const td=q('#ed td[data-id="'+cid+'"]'); if(!td) return false; td.scrollIntoView({block:'center'}); const r=td.getBoundingClientRect(); td.dispatchEvent(new MouseEvent('mousedown',{bubbles:true,cancelable:true,clientX:r.left+r.width/2,clientY:r.top+r.height/2,button:0,...(o||{})})); td.dispatchEvent(new MouseEvent('mouseup',{bubbles:true,cancelable:true,clientX:r.left+r.width/2,clientY:r.top+r.height/2,button:0,...(o||{})})); return true;};
const ctxCell=async(cid)=>{await closeM(); const td=q('#ed td[data-id="'+cid+'"]'); if(!td) return null; td.scrollIntoView({block:'center'}); await w(200); const r=td.getBoundingClientRect(), x=r.left+5, y=r.top+5;
 td.dispatchEvent(new MouseEvent('mousedown',{bubbles:true,cancelable:true,clientX:x,clientY:y,button:2})); td.dispatchEvent(new MouseEvent('contextmenu',{bubbles:true,cancelable:true,clientX:x,clientY:y,button:2})); await w(400); return items();};
"""
PG = [
    ("⑥ 페이지 표 2×2 범위(k1 → Shift k5) → 메뉴 '고른 칸 합치기' 켜짐 · '오른쪽 칸과 합치기' · '아래 칸과 합치기' 없음 · 처음 화면 ≤14 → 합침 = k1 colspan 2 rowspan 2 · 글 A B D E(읽는 순서) · 칸 › '병합 풀기' 켜짐 → 풀림(3×3 칸) · 실행 취소 1회 = 다시 합친 꼴 · 한 번 더 = 처음",
     PH + "const s0=J(shape()); md('k1'); await w(250); md('k5',{shiftKey:true}); await w(300); const ids=PS.csel?[...PS.csel.ids].sort():null;\n"
     "const top=await ctxCell('k5'); if(!top) return 'no k5'; const a={n:top.length,g:st('고른 칸 합치기'),r:st('오른쪽 칸과 합치기'),b:st('아래 칸과 합치기')}; const r=await pickI('고른 칸 합치기'); await w(400);\n"
     "const s1=J(shape()), t1=txt('k1'); await closeM();\n"
     "await ctxCell('k1'); const og=await openG('칸'); const u=st('병합 풀기'); const r2=await pickI('병합 풀기'); await w(400); const s2=shape(); await closeM();\n"
     "NexaPageEditor.undo(); await w(400); const s3=J(shape()); NexaPageEditor.undo(); await w(400); const s4=J(shape());\n"
     "const flat=s2.map(x=>x.length);\n"
     "const ok=J(ids)===J(['k1','k2','k4','k5'])&&a.n<=14&&a.g==='on'&&a.r==='none'&&a.b==='none'&&r===true&&s1===J([['k1c2r2','k3'],['k6'],['k7','k8','k9']])&&J(t1)===J(['A','B','D','E'])&&og&&u==='on'&&r2===true&&J(flat)===J([3,3,3])&&s2[0][0]==='k1'&&s3===s1&&s4===s0;\n"
     "return ok||J({ids,top,a,r,s1,t1,og,u,r2,s2,s3,s4,s0});"),
]


def steps(lst):
    return [{"name": n, "js": js} for n, js in lst]

doc = {"base": "http://127.0.0.1:5667", "timeout": 600, "pages": [
    {"url": "/studio/#tbltest/1", "wait": 2500, "steps": [{"name": "덱 만들기 - zcm(슬라이드 표 3×3 · 병합 든 4×4 · 붙여넣기용 3×3) · zcmp(페이지 표 3×3)", "js": SETUP}]},
    {"url": "/studio/#zcm/1", "wait": 3000, "steps": steps(SL)},
    {"url": "/studio/page.html?deck=zcmp", "wait": 3000, "steps": steps(PG)},
]}
OUT.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
print("ok", OUT)
