# 돌린 그림의 글 비켜 가기(PG-129 · 개발 3994c3b) - 화면에서 글 줄이 돌린 뒤 외접 상자를 비켜 가는지 → studio/tests/scenarios/rotwrap_test.json
# 덱 zrotwrap(editor_ui_test 고정): r0 0° 30×20 · r1 45° 100×10 · r2 90° 30×20 · r3 30° 40×10 오른쪽 · r4 180° 30×20 (모두 square · rel para · y 2)
# 판정 = 그 문단의 줄(글자 상자)을 모아 줄마다 왼쪽(오른쪽) 들여쓰기(mm)를 재고, 그림 높이 안의 줄은 NexaPage.floatOf 의 w 만큼 비켜 있고 · 그림 아래 줄은 0 ·
#        돌린 그림이 화면에 그려진 상자(getBoundingClientRect)와 글 줄이 겹치지 않는지
import json
from pathlib import Path

OUT = Path(__file__).resolve().parents[4] / "studio" / "tests" / "scenarios" / "rotwrap_test.json"
H = r"""const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s); const J=(o)=>JSON.stringify(o);
await until(()=>window.NexaPageEditor&&window.NexaPageEditor.S&&q('#ed > [data-id]')&&document.body.dataset.ready==='1',20000); const E=window.NexaPageEditor, S=E.S, PF=window.NexaPagePerf;
const settle=async()=>{let n=-1,k=0; for(let i=0;i<60&&k<4;i++){await w(150); if(PF.runs===n)k++; else {k=0; n=PF.runs;}}}; await settle();
const mm=()=>q('.pg-sheet').getBoundingClientRect().width/S.box.w;
const lines=(id)=>{const el=q('#ed > [data-id="'+id+'"]'), er=el.getBoundingClientRect(), rg=document.createRange(), m=new Map(); const tw=document.createTreeWalker(el,NodeFilter.SHOW_TEXT); let t;
 while((t=tw.nextNode())){ if(t.parentElement.closest('.pg-obj')) continue; for(let i=0;i<t.length;i++){ rg.setStart(t,i); rg.setEnd(t,i+1); for(const r of rg.getClientRects()){ if(r.width<0.5) continue; const k=Math.round(r.top); const v=m.get(k)||{top:r.top,bottom:r.bottom,l:1e9,r:-1e9}; v.l=Math.min(v.l,r.left); v.r=Math.max(v.r,r.right); m.set(k,v);} } }
 const M=mm(); return {er, ls:[...m.values()].sort((a,b)=>a.top-b.top).map(v=>({y:(v.top-er.top)/M, yb:(v.bottom-er.top)/M, li:(v.l-er.left)/M, ri:(er.right-v.r)/M, L:v.l, R:v.r, T:v.top, B:v.bottom}))};};
const img=(gid)=>{const e=[...document.querySelectorAll('.pg-obj')].find(x=>x.dataset.id===gid); return e&&e.getBoundingClientRect();};
const chk=(pid,gid)=>{const f=window.NexaPage.floatOf(S.deck,pid), {ls}=lines(pid), b=img(gid), side=f&&f.side||'left'; if(!f||!ls.length||!b) return {f,n:ls.length,b:!!b};
 const inF=ls.filter(l=>l.yb>f.y+0.3&&l.y<f.y+f.h-0.3), below=ls.filter(l=>l.y>=f.y+f.h+0.3), ind=(l)=>side==='left'?l.li:l.ri;
 const off=inF.map(ind).map(v=>+v.toFixed(2)), offB=below.slice(0,2).map(ind).map(v=>+v.toFixed(2));
 const hitImg=ls.filter(l=>l.R>b.left+1&&l.L<b.right-1&&l.B>b.top+1&&l.T<b.bottom-1).length;
 return {f:{w:+f.w.toFixed(2),h:+f.h.toFixed(2),y:+f.y.toFixed(2),side}, n:ls.length, inF:inF.length, off, offB, hitImg, okIn:inF.length>0&&(side==='left'?off.every(v=>Math.abs(v-f.w)<=1.2):off.every(v=>v>=f.w-0.6&&v<=f.w+8)), okB:side==='left'?offB.every(v=>Math.abs(v)<=0.6):offB.length>0&&offB[0]<f.w-0.6, img:[Math.round(b.width),Math.round(b.height)]};};
"""
STEPS = [
    ("① 0° 30×20 - 그림 높이 안의 줄은 왼쪽으로 floatOf.w(33mm) 만큼 비킴 · 그림 아래 줄은 0 · 글이 그림과 겹치지 않음",
     H + "const c=chk('r0','g0'); return c.okIn&&c.okB&&c.hitImg===0&&c.f.w===33||J(c);"),
    ("② 45° 100×10 - 외접 상자(77.78 · dx −11.11 · dy 33.89): 비키는 폭 = 그림 오른쪽 끝 = 100 + 3 − 11.11 = 91.89mm(원래 103 보다 좁음) · 위 = max(0, 2 − 33.89) = 0 · 높이 = 77.78 + 1.5 − 31.89 = 47.39 · 겹침 없음",
     H + "const c=chk('r1','g1'); return c.okIn&&c.okB&&c.hitImg===0&&Math.abs(c.f.w-91.89)<0.05&&c.f.y===0&&Math.abs(c.f.h-47.39)<0.05||J(c);"),
    ("③ 90° 30×20 - 가로 세로 맞바꿈(dx −5 · dy +5): 비키는 폭 = 30 + 3 − 5 = 28mm · 위 = max(0, 2 − 5) = 0 · 높이 = 30 + 1.5 − 3 = 28.5 · 아래 줄 0 · 겹침 없음",
     H + "const c=chk('r2','g2'); return c.okIn&&c.okB&&c.hitImg===0&&Math.abs(c.f.w-28)<0.05&&Math.abs(c.f.h-28.5)<0.05||J(c);"),
    ("④ 30° 40×10 오른쪽(side right) - floatOf w 42.82 · 그림 높이 안의 줄 오른쪽 끝이 42.82mm 이상 비킴(낱말 끝이라 들쭉날쭉) · 그림 아래 첫 줄은 그보다 오른쪽으로 · 겹침 없음",
     H + "const c=chk('r3','g3'); return c.f&&c.f.side==='right'&&Math.abs(c.f.w-42.82)<0.05&&c.okIn&&c.okB&&c.hitImg===0||J(c);"),
    ("⑤ 180° 30×20 - 0° 와 같은 값(33 · 21.5 · y 2) · 같은 들여쓰기",
     H + "const a=chk('r0','g0'), c=chk('r4','g4'); return J(c.f)===J(a.f)&&J(c.off)===J(a.off)||J({a,c});"),
    ("  (info) 문단마다 줄 수 · 그림 높이 안 줄 수 · 들여쓰기(mm) · 그린 그림 상자(px)",
     H + "return J(['r0','r1','r2','r3','r4'].map((p,i)=>{const c=chk(p,'g'+i); return [p,c.f,c.n,c.inF,c.off,c.offB,c.img];}));"),
]
doc = {"base": "http://127.0.0.1:5667", "timeout": 300, "pages": [{"url": "/studio/page.html?deck=zrotwrap", "wait": 2500, "steps": [
    dict({"name": n, "js": js}, **({"dump": True} if "(info)" in n else {})) for n, js in STEPS]}]}
OUT.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
print("ok", OUT)
