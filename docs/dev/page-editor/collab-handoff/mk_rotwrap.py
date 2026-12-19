# 돌린 그림의 글 비켜 가기(PG-129 · 개발 3994c3b) - 화면에서 글 줄이 돌린 뒤 외접 상자를 비켜 가는지 → studio/tests/scenarios/rotwrap_test.json
# 덱 zrotwrap(editor_ui_test 고정): r0 0° 30×20 · r1 45° 100×10 · r2 90° 30×20 · r3 30° 40×10 오른쪽 · r4 180° 30×20 (모두 square · rel para · y 2)
# 판정 = 그 문단의 줄(글자 상자)을 모아 줄마다 왼쪽(오른쪽) 들여쓰기(mm)를 재고, 그림 높이 안의 줄은 NexaPage.floatOf 의 w 만큼 비켜 있고 · 그림 아래 줄은 0 ·
#        돌린 그림이 화면에 그려진 상자(getBoundingClientRect)와 글 줄이 겹치지 않는지
# 0.26.13(PG-196 floatY) 판정 보정: ① 앞 문단의 같은 쪽 둘러싸기 상자(floatOf)가 이 문단 줄까지 내려오면 그 줄의 기대 들여쓰기 = max(이 그림 w, 앞 상자 w)
#        (Word 는 겹친 두 상자 중 넓은 쪽을 비켜 간다 - 두 너비를 더하지 않는다) · 그림 아래 줄도 앞 상자 안이면 기대 = 앞 상자 w(0 이 아니라)
#        ② 오른쪽 그림: 문단 끝(짧은) 줄은 오른쪽 들여쓰기가 클 수밖에 없어 윗 한계(w + 8)와 '그림 아래 줄은 w 보다 오른쪽으로' 판정에서 빼고
#        아래 한계(w − 0.6 · 그림 쪽으로 넘지 않음)와 겹침 0(hitImg)만 본다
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
const pvOf=(pid,side)=>{const M=mm(), bs=(S.deck.blocks||[]).map(x=>x.id), out=[]; for(const id of bs.slice(0,bs.indexOf(pid))){ const g=window.NexaPage.floatOf(S.deck,id), el=q('#ed > [data-id="'+id+'"]'); if(!g||g.side!==side||!el) continue; const t=el.getBoundingClientRect().top+g.y*M; out.push({w:g.w,T:t,B:t+g.h*M}); } return out;};
const chk=(pid,gid)=>{const f=window.NexaPage.floatOf(S.deck,pid), {ls}=lines(pid), b=img(gid), side=f&&f.side||'left'; if(!f||!ls.length||!b) return {f,n:ls.length,b:!!b};
 const pv=pvOf(pid,side), pw=(l)=>pv.filter(p=>l.B>p.T+1&&l.T<p.B-1).reduce((a,p)=>Math.max(a,p.w),0), last=ls[ls.length-1];
 const inF=ls.filter(l=>l.yb>f.y+0.3&&l.y<f.y+f.h-0.3), below=ls.filter(l=>l.y>=f.y+f.h+0.3), ind=(l)=>side==='left'?l.li:l.ri;
 const off=inF.map(ind).map(v=>+v.toFixed(2)), offB=below.slice(0,2).map(ind).map(v=>+v.toFixed(2)), ex=inF.map(l=>+Math.max(f.w,pw(l)).toFixed(2)), exB=below.slice(0,2).map(l=>+pw(l).toFixed(2));
 const hitImg=ls.filter(l=>l.R>b.left+1&&l.L<b.right-1&&l.B>b.top+1&&l.T<b.bottom-1).length;
 const okIn=inF.length>0&&inF.every((l,i)=>side==='left'?Math.abs(off[i]-ex[i])<=1.2:off[i]>=ex[i]-0.6&&(l===last||off[i]<=ex[i]+8));
 const nl=below.slice(0,2).map((l,i)=>[l,offB[i],exB[i]]).filter(a=>a[0]!==last);
 const okB=side==='left'?offB.every((v,i)=>Math.abs(v-exB[i])<=0.6):nl.every(a=>a[1]<f.w-0.6&&a[1]>=a[2]-0.6);
 return {f:{w:+f.w.toFixed(2),h:+f.h.toFixed(2),y:+f.y.toFixed(2),side}, n:ls.length, inF:inF.length, off, ex, offB, exB, hitImg, okIn, okB, img:[Math.round(b.width),Math.round(b.height)]};};
"""
STEPS = [
    ("① 0° 30×20 - 그림 높이 안의 줄은 왼쪽으로 floatOf.w(33mm) 만큼 비킴 · 그림 아래 줄은 0 · 글이 그림과 겹치지 않음",
     H + "const c=chk('r0','g0'); return c.okIn&&c.okB&&c.hitImg===0&&c.f.w===33||J(c);"),
    ("② 45° 100×10 - 둘러싸기 상자 = max(Word 레이아웃 상자(45°=가로 세로 맞바꿈 10×100), 외접 77.78) → 비키는 폭 80.78 · 위 0 · 높이 101.5(0.26.13 floatY - 둘러싸기 상자를 문단 꼭대기 아래로 내린 자리 · 0.26.9 는 58.5 · 0.26.9 Word 실측 규칙 · 전에는 외접만 91.89 · 47.39) · 겹침 없음",
     H + "const c=chk('r1','g1'); return c.okIn&&c.okB&&c.hitImg===0&&Math.abs(c.f.w-80.78)<0.05&&c.f.y===0&&Math.abs(c.f.h-101.5)<0.05||J(c);"),
    ("③ 90° 30×20 - 가로 세로 맞바꿈(20×30) · 둘러싸기 상자를 단 끝에 맞춤(0.26.9 floatX): 비키는 폭 = 20 + 3 = 23mm(전에는 28) · 위 = max(0, 2 − 5) = 0 · 높이 = 31.5(0.26.13 floatY 3 - 상자를 문단 꼭대기 아래로 내림 · 전에는 28.5) · 아래 줄 0 · 겹침 없음 · "
     "0.26.13: 앞 문단 r1 의 g1(45° 100×10) 둘러싸기 상자(80.78 × 101.5)가 r2 위쪽 줄까지 내려오므로 그 줄들의 기대 들여쓰기 = max(23, 80.78) = 80.78(두 너비 합 103.78 이 아님) · 그 아래는 0",
     H + "const c=chk('r2','g2'); return c.okIn&&c.okB&&c.hitImg===0&&Math.abs(c.f.w-23)<0.05&&Math.abs(c.f.h-31.5)<0.05||J(c);"),
    ("④ 30° 40×10 오른쪽(side right) - floatOf w 43(0.26.9 · 둘러싸기 상자 단 끝 맞춤 · 전에는 42.82) · 그림 높이 안의 줄 오른쪽 끝이 43mm 이상 비킴(낱말 끝이라 들쭉날쭉) · 그림 아래 첫 줄은 그보다 오른쪽으로 · 겹침 없음 · "
     "0.26.13: floatY 7.33 으로 높이 30.16 이 되어 그림 아래 줄이 문단 끝(짧은) 줄뿐이면 그 줄은 너비 판정에서 빼고 겹침 0 만",
     H + "const c=chk('r3','g3'); return c.f&&c.f.side==='right'&&Math.abs(c.f.w-43)<0.05&&c.okIn&&c.okB&&c.hitImg===0||J(c);"),
    ("⑤ 180° 30×20 - 0° 와 같은 값(33 · 21.5 · y 2) · 같은 들여쓰기",
     H + "const a=chk('r0','g0'), c=chk('r4','g4'); return J(c.f)===J(a.f)&&J(c.off)===J(a.off)||J({a,c});"),
    ("  (info) 문단마다 줄 수 · 그림 높이 안 줄 수 · 들여쓰기(mm) · 그린 그림 상자(px)",
     H + "return J(['r0','r1','r2','r3','r4'].map((p,i)=>{const c=chk(p,'g'+i); return [p,c.f,c.n,c.inF,c.off,c.offB,c.img];}));"),
]
doc = {"base": "http://127.0.0.1:5667", "timeout": 300, "pages": [{"url": "/studio/page.html?deck=zrotwrap", "wait": 2500, "steps": [
    dict({"name": n, "js": js}, **({"dump": True} if "(info)" in n else {})) for n, js in STEPS]}]}
OUT.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
print("ok", OUT)
