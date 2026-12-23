# 돌린 그림 Word 규칙 2(0.26.9 · 개발 fe139dd) - wrapBox · floatX(옆으로 흐름 그림을 단 끝에서 안쪽으로) 화면 확인 → studio/tests/scenarios/rotwrap2_test.json
# 덱 zrotwrap(editor_ui_test 고정 · rotwrap_test 와 같은 덱): r0~r4 문단 · g0 0° 30×20 왼쪽(r0) · g1 45° 100×10 · g2 90° 30×20 · g3 30° 40×10 오른쪽(r3) · g4 180° 30×20(r4) - 모두 square · rel para · y 2
# 시나리오는 덱을 패널(회전 칸 · 배치 단추)과 끌기로 바꾸고 단계마다 실행 취소로 되돌린다(마지막 단계가 처음 개체 목록과 같아질 때까지 되돌리고 저장).
# 기대값 = page-render.js 식(node vm 으로 계산 - 아래 표):
#   g0 30×20 왼쪽:  45°·135°·315° wrapBox 35.36×35.36 · floatX 2.68 · floatOf.w 38.36 / 90°·270° wrapBox 20×30 · floatX -5 · floatOf.w 23 → 돌린 외곽 왼쪽 끝 = 단 왼쪽 끝(0mm)
#   g3 40×10 오른쪽: 45° wrapBox 35.36×40 · floatX -2.32 · w 38.36 · 외곽 = 단 끝(0) / 90°·270° 10×40 · floatX -15 · w 13 · 외곽 0 /
#                    135°·315° 40×35.36(레이아웃 상자 40 이 외곽 35.36 보다 넓다) · floatX 0 · w 43 · 외곽이 단 끝에서 2.32mm 안쪽(Word 와 같음)
#   topbottom 30×20 y 10: 45° reserveOf 39.2 · 외곽 위 2.32 · 아래 37.68 / 90° reserveOf 36.5 · 외곽 위 5 · 아래 35
#   0° · 180° floatX 0(자리 불변)
# 0.26.13(PG-196 ② · 개발 22c8be4 · 86ddc8c): floatY(o) = max(0, wrapBox.dy − max(0, y)) - 돌린 square · topbottom 그림을 화면에서 그만큼 내려 둘러싸기 상자 위 끝이 매인 문단 꼭대기
#   (쪽 첫 문단이면 본문 위 끝 = Word 의 위 여백 clamp) 위로 못 올라가게 · 저장 y 불변 · floatOf · reserveOf 도 내린 자리로 · DOCX posOffset = max(0, y) + floatY
#   g0 30×20 y2: 45°·135°·315° floatY 5.68 · 90°·270° 3 / g3 40×10 y2: 45°·90°·270° 13 · 135°·315° 10.68 / g1 100×10 45° 43 · g2 90° 3 · g3 30° 7.33
#   → 돌린 외곽 위 끝 - 매인 문단 위 = 0(g3 45° 만 2.32 · g1 11.11) · 위 문단 글 줄과 겹침 0(전에는 info 로만 - 이제 판정)
#   topbottom 30×20 y0: 90° floatY 5 · reserveOf 31.5 · 외곽 0~30 / 45° 7.68 · 36.9 · 0~35.36 (y 10 은 floatY 0 이라 전과 같음)
#   끌기: floatY 가 있는 그림은 저장 y 가 Δ 만큼 바뀌어도 화면은 max(0, Δ − floatY) 만큼만 내려감(Word clamp 와 같음)
# 판정: 외곽 끝 - 단 끝 ±0.5mm · 돌리기 전 상자 끝 - 단 끝 = floatX ±0.3mm · 외곽 위 끝 ±0.3mm · 어느 문단의 글 줄도 그림 외곽과 겹치지 않음(위 문단 포함 - 0.26.13)
#   오른쪽 그림 옆 줄 들여쓰기 = w − 0.6 ~ w + 8(낱말 끝이라 들쭉날쭉) · 단 문단 끝(짧은) 줄은 윗 한계를 빼고 w − 0.6 이상(그림 쪽으로 넘지 않음)만
#   (0.26.13 floatY 로 floatOf.h 가 늘어 r3 의 끝 줄까지 그림 높이 안에 들어옴 - 예 45° off 150.67 · 겹침은 hits 가 따로 0 판정)
# 금지: 실행은 clipx_run.py rotwrap2_test (5667 · testlock - 다른 검증과 겹치지 않게)
import json
from pathlib import Path

OUT = Path(__file__).resolve().parents[4] / "studio" / "tests" / "scenarios" / "rotwrap2_test.json"
H = r"""const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s); const J=(o)=>JSON.stringify(o);
await until(()=>window.NexaPageEditor&&window.NexaPageEditor.S&&q('#ed > [data-id]')&&document.body.dataset.ready==='1',20000); const E=window.NexaPageEditor, S=E.S, PF=window.NexaPagePerf, P=window.NexaPage;
const settle=async()=>{let n=-1,k=0; for(let i=0;i<60&&k<4;i++){await w(150); if(PF.runs===n)k++; else {k=0; n=PF.runs;}}}; await settle();
const mm=()=>q('.pg-sheet').getBoundingClientRect().width/S.box.w; const f2=(v)=>Math.round(v*100)/100;
const OB=(id)=>(S.deck.objects||[]).find(o=>o.id===id); const OE=(id)=>q('#scroll > #paper .pg-obj[data-id="'+id+'"]'); const PE=(id)=>q('#scroll > #paper #ed > [data-id="'+id+'"]');
const lines=(id)=>{const el=PE(id), er=el.getBoundingClientRect(), rg=document.createRange(), m=new Map(); const tw=document.createTreeWalker(el,NodeFilter.SHOW_TEXT); let t;
 while((t=tw.nextNode())){ if(t.parentElement.closest('.pg-obj')) continue; for(let i=0;i<t.length;i++){ if(/\s/.test(t.data[i])) continue; rg.setStart(t,i); rg.setEnd(t,i+1); for(const r of rg.getClientRects()){ if(r.width<0.5) continue; const k=Math.round(r.top); const v=m.get(k)||{top:r.top,bottom:r.bottom,l:1e9,r:-1e9}; v.l=Math.min(v.l,r.left); v.r=Math.max(v.r,r.right); m.set(k,v);} } }
 const M=mm(); return {er, ls:[...m.values()].sort((a,b)=>a.top-b.top).map(v=>({y:(v.top-er.top)/M, yb:(v.bottom-er.top)/M, li:(v.l-er.left)/M, ri:(er.right-v.r)/M, L:v.l, R:v.r, T:v.top, B:v.bottom}))};};
const chk=(pid,gid)=>{const f=P.floatOf(S.deck,pid), {ls}=lines(pid), e=OE(gid), b=e&&e.getBoundingClientRect(), side=f&&f.side||'left'; if(!f||!ls.length||!b) return {f,n:ls.length,b:!!b};
 const inF=ls.filter(l=>l.yb>f.y+0.3&&l.y<f.y+f.h-0.3), below=ls.filter(l=>l.y>=f.y+f.h+0.3), ind=(l)=>side==='left'?l.li:l.ri;
 const off=inF.map(ind).map(v=>+v.toFixed(2)), offB=below.slice(0,2).map(ind).map(v=>+v.toFixed(2)), last=ls[ls.length-1];
 return {f:{w:f2(f.w),h:f2(f.h),y:f2(f.y),side}, n:ls.length, inF:inF.length, off, offB, okIn:inF.length>0&&(side==='left'?off.every(v=>Math.abs(v-f.w)<=1.2):inF.every((l,i)=>off[i]>=f.w-0.6&&(l===last||off[i]<=f.w+8))), okB:side==='left'?offB.every(v=>Math.abs(v)<=0.6):true};};
const col=(pid)=>{const a=PE(pid), r=a.getBoundingClientRect(), cs=getComputedStyle(a), z=mm()/(96/25.4); return {L:r.left+(parseFloat(cs.paddingLeft)||0)*z, R:r.right-(parseFloat(cs.paddingRight)||0)*z, T:r.top};};
const edge=(id)=>{const o=OB(id), b=OE(id).getBoundingClientRect(), c=col(o.anchor), M=mm(), cx=(b.left+b.right)/2, R=o.side==='right';
 return {gap:f2((R?c.R-b.right:b.left-c.L)/M), box:f2((R?c.R-(cx+o.w*M/2):(cx-o.w*M/2)-c.L)/M), fx:P.floatX(o), w:f2(b.width/M), h:f2(b.height/M), top:f2((b.top-c.T)/M), bot:f2((b.bottom-c.T)/M)};};
const hits=(id)=>{const o=OB(id), b=OE(id).getBoundingClientRect(), at=PE(o.anchor).getBoundingClientRect().top; let own=0, up=0;
 for(const p of (S.deck.blocks||[]).filter(x=>x.type==='p'&&PE(x.id))){ for(const l of lines(p.id).ls){ if(l.R>b.left+1&&l.L<b.right-1&&l.B>b.top+1&&l.T<b.bottom-1){ if(l.T>=at-1) own++; else up++; } } } return {own,up};};
const rect=(id)=>{const b=OE(id).getBoundingClientRect(); return {l:b.left,t:b.top,w:b.width,h:b.height};}; const near=(a,b,t)=>['l','t','w','h'].every(k=>Math.abs(a[k]-b[k])<=t);
const SD=E.side(); if(SD&&SD.tab()!=='props'){ if(!window.__rw2tab) window.__rw2tab=SD.tab()||'reqs'; SD.showTab('props'); await w(200); }
const pick=async(id)=>{const el=OE(id), r=el.getBoundingClientRect(), x=r.left+r.width/2, y=r.top+r.height/2; el.dispatchEvent(new PointerEvent('pointerdown',{bubbles:true,cancelable:true,button:0,clientX:x,clientY:y})); window.dispatchEvent(new PointerEvent('pointerup',{bubbles:true,clientX:x,clientY:y})); return await until(()=>S.obj===id&&q('#sp-props [data-po="'+id+'"] input[data-pn="rot"]'),3000);};
const setNum=async(id,k,v)=>{await pick(id); const i=q('#sp-props [data-po="'+id+'"] input[data-pn="'+k+'"]'); if(!i) return false; const lk=i.closest('.nx-sz')&&i.closest('.nx-sz').querySelector('.nx-lock input'); if(lk) lk.checked=false; i.value=String(v); i.dispatchEvent(new Event('change',{bubbles:true})); const ok=await until(()=>(+(OB(id)[k])||0)===v,3000); await settle(); return !!ok;};
const setRot=(id,a)=>setNum(id,'rot',a%360);
const place=async(id,how)=>{await pick(id); const b=q('#sp-props [data-po="'+id+'"] [data-po-place="'+how+'"]'); if(!b) return false; b.click(); const ok=await until(()=>OB(id)&&OB(id).wrap===how,3000); await settle(); return !!ok;};
const undoN=async(n)=>{for(let i=0;i<n;i++){E.undo(); await w(150);} await settle();};
const BASE=()=>window.__rw2; const atBase=()=>!!BASE()&&J(S.deck.objects)===BASE().objs;
const back=async(n)=>{await undoN(n); let k=0; while(!atBase()&&k<6){E.undo(); await w(150); k++;} await settle(); return {ok:atBase(), extra:k};};
"""

# 각도별 기대값(page-render.js 식 · node 로 page-render.js 를 실어 계산): g0 왼쪽 30×20 y2 · g3 오른쪽 40×10 y2
#   → (floatX, 외곽 끝 - 단 끝, floatOf.w, floatY, 돌린 외곽 위 끝 - 매인 문단 위, floatOf.h) · floatOf.y 는 모두 0
#   floatY = max(0, wrapBox.dy − 2) · 외곽 위 = 2 + floatY + h/2 − rotBox.h/2 · floatOf.h = h + 1.5 + 2·wrapBox.dy (0.26.13)
EXP = {
    45: ((2.68, 0, 38.36, 5.68, 0, 36.86), (-2.32, 0, 38.36, 13, 2.32, 41.5)),
    90: ((-5, 0, 23, 3, 0, 31.5), (-15, 0, 13, 13, 0, 41.5)),
    135: ((2.68, 0, 38.36, 5.68, 0, 36.86), (0, 2.32, 43, 10.68, 0, 36.86)),
    270: ((-5, 0, 23, 3, 0, 31.5), (-15, 0, 13, 13, 0, 41.5)),
    315: ((2.68, 0, 38.36, 5.68, 0, 36.86), (0, 2.32, 43, 10.68, 0, 36.86)),
}


def angle_step(a):
    (x0, g0, w0, y0, t0, h0), (x3, g3, w3, y3, t3, h3) = EXP[a]
    name = (f"①-{a}° square 왼쪽 g0 30×20 · 오른쪽 g3 40×10 을 {a}° 로 - g0: floatX {x0} · 돌린 외곽 왼쪽 끝 = 단 왼쪽 끝 + {g0}mm(±0.5) · floatOf.w {w0} / "
            f"g3: floatX {x3} · 외곽 오른쪽 끝 = 단 오른쪽 끝 - {g3}mm(±0.5) · floatOf.w {w3} · 돌리기 전 상자 끝은 단 끝에서 floatX 만큼(±0.3) · "
            f"0.26.13 floatY = max(0, wrapBox.dy − y): g0 {y0} · g3 {y3} → 돌린 외곽 위 끝 = 매인 문단 위 + g0 {t0} · g3 {t3}mm(±0.3) · floatOf.y 0 · floatOf.h = h + 1.5 + 2·dy: g0 {h0} · g3 {h3} · "
            f"매인 문단 · 위 문단 어느 글 줄도 그림과 겹치지 않음 · 옆 줄 들여쓰기 = floatOf.w · 되돌리면 처음 개체 목록")
    js = H + (f"const a={a}, X0={x0}, G0={g0}, W0={w0}, X3={x3}, G3={g3}, W3={w3}, Y0={y0}, Y3={y3}, T0={t0}, T3={t3}, FH0={h0}, FH3={h3};"
              "const s1=await setRot('g0',a), s2=await setRot('g3',a); const e0=edge('g0'), e3=edge('g3'), f0=P.floatOf(S.deck,'r0'), f3=P.floatOf(S.deck,'r3'), h0=hits('g0'), h3=hits('g3'), c0=chk('r0','g0'), c3=chk('r3','g3'), fy0=P.floatY(OB('g0')), fy3=P.floatY(OB('g3'));\n"
              "const ok=s1&&s2&&Math.abs(e0.fx-X0)<0.005&&Math.abs(e3.fx-X3)<0.005&&Math.abs(e0.gap-G0)<=0.5&&Math.abs(e3.gap-G3)<=0.5&&Math.abs(e0.box-X0)<=0.3&&Math.abs(e3.box-X3)<=0.3"
              "&&f0&&Math.abs(f0.w-W0)<0.05&&f3&&Math.abs(f3.w-W3)<0.05&&h0.own===0&&h3.own===0&&h0.up===0&&h3.up===0&&c0.okIn&&c0.okB&&c3.okIn"
              "&&Math.abs(fy0-Y0)<0.005&&Math.abs(fy3-Y3)<0.005&&Math.abs(e0.top-T0)<=0.3&&Math.abs(e3.top-T3)<=0.3&&f0.y===0&&f3.y===0&&Math.abs(f0.h-FH0)<0.05&&Math.abs(f3.h-FH3)<0.05;\n"
              "const bk=await back(2); return (ok&&bk.ok)||J({s1,s2,fy0,fy3,e0,e3,f0:f0&&{w:f2(f0.w),h:f2(f0.h),y:f2(f0.y)},f3:f3&&{w:f2(f3.w),h:f2(f3.h),y:f2(f3.y)},h0,h3,c0,c3,bk});")
    return name, js


STEPS = [
    ("⑥ 처음 상태 - g0 0° · g4 180°(30×20 왼쪽) floatX 0 · 돌리기 전 상자 왼쪽 끝 = 단 왼쪽 끝(±0.2mm) · 화면 상자 30×20(±0.1) - 처음 개체 목록을 기억(뒤 단계가 되돌릴 기준)",
     H + "window.__rw2={objs:J(S.deck.objects)}; const a=edge('g0'), b=edge('g4');\n"
         "return (a.fx===0&&b.fx===0&&Math.abs(a.box)<=0.2&&Math.abs(b.box)<=0.2&&Math.abs(a.gap)<=0.2&&Math.abs(b.gap)<=0.2&&Math.abs(a.w-30)<=0.1&&Math.abs(a.h-20)<=0.1&&Math.abs(b.w-30)<=0.1&&Math.abs(b.h-20)<=0.1)||J({a,b});"),
    ("⑦ 위 문단 겹침 0(0.26.13 floatY - 전에는 마무리 info 로만 보던 h.up 을 판정으로) - 처음 덱 g0 0° · g1 45° 100×10 · g2 90° 30×20 · g3 30° 40×10 오른쪽 · g4 180° (모두 y2): "
     "floatY = max(0, wrapBox.dy − 2) = 0 · 43 · 3 · 7.33 · 0 · 둘러싸기 상자 위 끝(2 + floatY − dy) ≥ 0 · 돌린 외곽 위 끝 - 매인 문단 위 = 2 · 11.11 · 0 · 0 · 2mm(±0.3) · "
     "다섯 그림 모두 매인 문단(own) · 위 문단(up) 글 줄과 겹침 0",
     H + "const EF={g0:0,g1:43,g2:3,g3:7.33,g4:0}, ET={g0:2,g1:11.11,g2:0,g3:0,g4:2}, r={}; let ok=true;\n"
         "for(const id of Object.keys(EF)){ const o=OB(id), fy=P.floatY(o), wt=f2(Math.max(0,+o.y||0)+fy-P.wrapBox(o.w,o.h,o.rot).dy), e=edge(id), h=hits(id); r[id]={fy,wt,top:e.top,own:h.own,up:h.up};\n"
         " if(!(Math.abs(fy-EF[id])<0.005&&wt>=-0.005&&Math.abs(e.top-ET[id])<=0.3&&h.own===0&&h.up===0)) ok=false; }\n"
         "return (ok&&atBase())||J({r,base:atBase()});"),
    ("⑥ g0 0° → 180°: floatX 0 · 화면 상자(left · top · 크기)가 0° 때와 같음(±0.5px) · floatOf 33 · 21.5 · y 2 그대로 · 되돌리면 처음 개체 목록",
     H + "const r0=rect('g0'); const s=await setRot('g0',180); const r1=rect('g0'), f=P.floatOf(S.deck,'r0'), fx=P.floatX(OB('g0'));\n"
         "const ok=s&&fx===0&&near(r0,r1,0.5)&&f&&f.w===33&&f.h===21.5&&f.y===2; const bk=await back(1); return (ok&&bk.ok)||J({s,r0,r1,f,fx,bk});"),
    *[angle_step(a) for a in (45, 90, 135, 270, 315)],
    ("③ 실행 취소 - g0 를 90°(floatX -5: 상자가 단 끝에서 5mm 바깥) · g3 을 270°(floatX -15) 로 바꾼 뒤 두 번 되돌리면 두 그림의 화면 자리(left · top · 크기)가 처음과 같음(±0.5px) · 개체 목록도 같음 · 다시 하기 한 번이면 g0 가 다시 90°(상자 -5mm)",
     H + "const a0=rect('g0'), b0=rect('g3'); const s1=await setRot('g0',90), s2=await setRot('g3',270); const m0=edge('g0'), m3=edge('g3');\n"
         "await undoN(2); const a1=rect('g0'), b1=rect('g3'), base=atBase(); E.redo(); await w(150); await settle(); const rd=OB('g0').rot, e=edge('g0'); const bk=await back(1);\n"
         "return (s1&&s2&&Math.abs(m0.box+5)<=0.3&&Math.abs(m3.box+15)<=0.3&&near(a0,a1,0.5)&&near(b0,b1,0.5)&&base&&rd===90&&Math.abs(e.box+5)<=0.3&&bk.ok)||J({s1,s2,m0,m3,a0,a1,b0,b1,base,rd,e,bk});"),
    ("④ 끌기 - g0 90°(floatX -5) 를 누른 직후 0px · 1px 움직임(문턱 3px 아래)에서는 화면 자리가 그대로(±0.5px · transform 에 translate 없음) · Ctrl 끌기 +40px,+30px 중에는 정확히 그만큼만 옮겨 보임(floatX 만큼 튀지 않음 ±0.5px) · "
     "놓은 뒤 저장 값 x · y 가 40px · 30px ÷ (화면 px/mm) 만큼만 바뀜(±0.11mm · 배율 1 이면 약 10.58 · 7.94) · w · h · rot 불변 · 옆으로 흐름이라 화면 left 는 그대로(단 끝 + floatX) · "
     "0.26.13: 끌기 전 floatY 3(= wrapBox.dy 5 − y 2) · 끈 뒤 floatY = max(0, 3 − Δy) (Δy ≥ 3 이면 0) → 놓은 뒤 화면 top 이동 = (Δy + floatY뒤 − 3)mm (배율 1 이면 약 4.94mm · ±1px)",
     H + "const s=await setRot('g0',90); const o0={...OB('g0')}, b0=rect('g0'), el=OE('g0'), M=mm(), cx=b0.l+b0.w/2, cy=b0.t+b0.h/2;\n"
         "const PEv=(t,x,y,c)=>new PointerEvent(t,{bubbles:true,cancelable:true,button:0,clientX:x,clientY:y,ctrlKey:!!c});\n"
         "el.dispatchEvent(PEv('pointerdown',cx,cy)); await w(60); window.dispatchEvent(PEv('pointermove',cx,cy)); await w(60); const r0=rect('g0'), t0=el.style.transform;\n"
         "window.dispatchEvent(PEv('pointermove',cx+1,cy)); await w(60); const r1=rect('g0'), t1=el.style.transform;\n"
         "window.dispatchEvent(PEv('pointermove',cx+40,cy+30,true)); await w(120); const r2=rect('g0');\n"
         "window.dispatchEvent(PEv('pointerup',cx+40,cy+30,true)); await until(()=>OB('g0').y!==o0.y||OB('g0').x!==o0.x,3000); await settle(); const o1={...OB('g0')}, r3=rect('g0');\n"
         "const dx=f2(o1.x-o0.x), dy=f2(o1.y-o0.y), ex=f2(40/M), ey=f2(30/M), fy0=P.floatY(o0), fy1=P.floatY(o1), mv=f2((r3.t-b0.t)/M), emv=f2(o1.y+fy1-o0.y-fy0);\n"
         "const ok=s&&near(b0,r0,0.5)&&near(b0,r1,0.5)&&!/translate/.test(t0+t1)&&Math.abs(r2.l-b0.l-40)<=0.5&&Math.abs(r2.t-b0.t-30)<=0.5&&Math.abs(dx-ex)<=0.11&&Math.abs(dy-ey)<=0.11"
         "&&o1.w===o0.w&&o1.h===o0.h&&o1.rot===90&&Math.abs(r3.l-b0.l)<=0.5&&fy0===3&&(dy<3||fy1===0)&&Math.abs(fy1-Math.max(0,f2(3-dy)))<=0.02&&Math.abs(r3.t-b0.t-emv*M)<=1;\n"
         "const bk=await back(2); return (ok&&bk.ok)||J({s,M:f2(M),b0,r0,r1,t0,t1,r2,r3,o0:[o0.x,o0.y],o1:[o1.x,o1.y,o1.w,o1.h,o1.rot],dx,dy,ex,ey,fy0,fy1,mv,emv,bk});"),
    ("④-2 floatY 보다 적게 끌기(0.26.13 · Word clamp 와 같음) - g0 90°(floatY 3) 를 Ctrl 끌기로 아래로 py = max(5, round(1.5mm × 화면 px/mm))px(문턱 3px 위 · 약 1.5mm < 3mm) 만: "
     "끄는 중에는 py 만큼 내려 보이고(±0.5px) · 놓은 뒤 저장 y 는 py ÷ (px/mm) 만큼 늘지만(±0.11mm) floatY 가 3 − Δy 로 줄어 화면 자리(left · top · 크기)는 끌기 전과 같음(±0.5px) · "
     "y + floatY = 5(±0.02) · w · h · rot 불변 · 되돌리면 처음 개체 목록",
     H + "const s=await setRot('g0',90); const o0={...OB('g0')}, b0=rect('g0'), el=OE('g0'), M=mm(), cx=b0.l+b0.w/2, cy=b0.t+b0.h/2, py=Math.max(5,Math.round(1.5*M));\n"
         "const PEv=(t,x,y,c)=>new PointerEvent(t,{bubbles:true,cancelable:true,button:0,clientX:x,clientY:y,ctrlKey:!!c});\n"
         "el.dispatchEvent(PEv('pointerdown',cx,cy)); await w(60); window.dispatchEvent(PEv('pointermove',cx,cy)); await w(60);\n"
         "window.dispatchEvent(PEv('pointermove',cx,cy+py,true)); await w(120); const r2=rect('g0');\n"
         "window.dispatchEvent(PEv('pointerup',cx,cy+py,true)); await until(()=>OB('g0').y!==o0.y,3000); await settle(); const o1={...OB('g0')}, r3=rect('g0');\n"
         "const dy=f2(o1.y-o0.y), ey=f2(py/M), fy0=P.floatY(o0), fy1=P.floatY(o1);\n"
         "const ok=s&&fy0===3&&Math.abs(r2.t-b0.t-py)<=0.5&&Math.abs(dy-ey)<=0.11&&dy>0&&dy<2.9&&Math.abs(fy1-f2(3-dy))<=0.02&&Math.abs(o1.y+fy1-5)<=0.02&&near(b0,r3,0.5)"
         "&&Math.abs(o1.x-o0.x)<=0.11&&o1.w===o0.w&&o1.h===o0.h&&o1.rot===90;\n"
         "const bk=await back(2); return (ok&&bk.ok)||J({s,M:f2(M),py,b0,r2,r3,o0:[o0.x,o0.y],o1:[o1.x,o1.y,o1.w,o1.h,o1.rot],dy,ey,fy0,fy1,bk});"),
    ("⑨ 쪽 첫 문단 그림(0.26.13 · Word 실측 270° 7.5mm) - g0(r0 = 1쪽 첫 문단) 를 30×15 · y 0 · 270° 로: floatY = wrapBox.dy 7.5 − 0 = 7.5 · "
     "돌리기 전 상자 위 = 매인 문단 위 + 7.5mm(외곽 가운데 − h/2 · ±0.3) · 돌린 외곽(15×30) 위 끝 = 매인 문단 위 + 0(±0.3) ≥ 본문 위 끝(쪽 위 + 위 여백 · −0.3 까지) · "
     "외곽 왼쪽 끝 = 단 끝(floatX −7.5 · ±0.5) · floatOf 18 × 31.5 · y 0 · 글 줄 겹침 0 · 되돌리면 처음 개체 목록",
     H + "const s1=await setNum('g0','h',15), s2=await setNum('g0','y',0), s3=await setRot('g0',270); const o=OB('g0'), fy=P.floatY(o), e=edge('g0'), f=P.floatOf(S.deck,'r0'), h=hits('g0'), M=mm();\n"
         "const b=OE('g0').getBoundingClientRect(), at=PE('r0').getBoundingClientRect().top, bodyT=q('.pg-sheet').getBoundingClientRect().top+S.box.t*M;\n"
         "const pre=f2(((b.top+b.bottom)/2-at)/M-7.5), outT=f2((b.top-at)/M), vsBody=f2((b.top-bodyT)/M);\n"
         "const ok=s1&&s2&&s3&&fy===7.5&&Math.abs(pre-7.5)<=0.3&&Math.abs(outT)<=0.3&&vsBody>=-0.3&&Math.abs(e.gap)<=0.5&&f&&Math.abs(f.w-18)<0.05&&Math.abs(f.h-31.5)<0.05&&f.y===0&&h.own===0&&h.up===0;\n"
         "const bk=await back(3); return (ok&&bk.ok)||J({s1,s2,s3,fy,pre,outT,vsBody,e,f,h,bk});"),
    ("② 위아래(topbottom) - g4 를 위아래로 · y 10 · 45° 로: reserveOf 39.2 · 외곽 위 = 매인 문단 위 + 2.32mm · 아래 = + 37.68(±0.3) · 어느 문단의 글 줄도 그림과 겹치지 않음(위 문단 포함) · "
     "90° 로: reserveOf 36.5 · 외곽 5 ~ 35 · 겹침 없음(y 10 은 wrapBox.dy 7.68 · 5 보다 커 floatY 0 - 0.26.13 에도 같은 값) · "
     "0.26.13 floatY: y 0 · 90° 로: floatY 5 · reserveOf = 0 + 5 + 20 + 5 + 1.5 = 31.5 · 외곽 0 ~ 30 / 45° 로: floatY 7.68 · reserveOf = 7.68 + 20 + 7.68 + 1.5 = 36.9 · 외곽 0 ~ 35.36(±0.3) · 겹침 없음(위 문단 포함) · 되돌리면 처음 개체 목록",
     H + "const p1=await place('g4','topbottom'), s1=await setNum('g4','y',10), s2=await setRot('g4',45); const an=OB('g4').anchor, rv1=P.reserveOf(S.deck,an), e1=edge('g4'), h1=hits('g4'), fy1=P.floatY(OB('g4'));\n"
         "const s3=await setRot('g4',90); const rv2=P.reserveOf(S.deck,an), e2=edge('g4'), h2=hits('g4'), fy2=P.floatY(OB('g4'));\n"
         "const s4=await setNum('g4','y',0); const rv3=P.reserveOf(S.deck,an), e3=edge('g4'), h3=hits('g4'), fy3=P.floatY(OB('g4'));\n"
         "const s5=await setRot('g4',45); const rv4=P.reserveOf(S.deck,an), e4=edge('g4'), h4=hits('g4'), fy4=P.floatY(OB('g4'));\n"
         "const ok=p1&&s1&&s2&&s3&&rv1===39.2&&fy1===0&&Math.abs(e1.top-2.32)<=0.3&&Math.abs(e1.bot-37.68)<=0.3&&h1.own===0&&h1.up===0&&rv2===36.5&&fy2===0&&Math.abs(e2.top-5)<=0.3&&Math.abs(e2.bot-35)<=0.3&&h2.own===0&&h2.up===0\n"
         " &&s4&&s5&&fy3===5&&rv3===31.5&&Math.abs(e3.top)<=0.3&&Math.abs(e3.bot-30)<=0.3&&h3.own===0&&h3.up===0&&fy4===7.68&&rv4===36.9&&Math.abs(e4.top)<=0.3&&Math.abs(e4.bot-35.36)<=0.3&&h4.own===0&&h4.up===0;\n"
         "const bk=await back(6); return (ok&&bk.ok)||J({p1,s1,s2,s3,s4,s5,an,rv1,fy1,e1,h1,rv2,fy2,e2,h2,rv3,fy3,e3,h3,rv4,fy4,e4,h4,bk});"),
    ("⑤ 인쇄 쪽 사본(beforeprint → printSheets · ?print=1&shot 과 같은 길) - g0 45° · g3 90° 를 화면에서 잰 자리(매인 문단 기준 mm · 크기)와 쪽 사본 속 자리가 같음(±0.3mm) · 사본에서도 외곽 끝 = 단 끝(±0.5) · "
     "0.26.13 floatY(g0 5.68 · g3 13 - 사본도 내린 자리): 돌린 외곽 위 끝 = 매인 문단 위 + 0(화면 · 사본 모두 y 0 ±0.3) · afterprint 뒤 사본 걷힘 · 되돌리면 처음 개체 목록",
     H + "const s1=await setRot('g0',45), s2=await setRot('g3',90); await settle(); const M=mm();\n"
         "const scr={}; for(const id of ['g0','g3']){ const o=OB(id), b=OE(id).getBoundingClientRect(), a=PE(o.anchor).getBoundingClientRect(); scr[id]={x:f2((b.left-a.left)/M), y:f2((b.top-a.top)/M), w:f2(b.width/M), h:f2(b.height/M)}; }\n"
         "window.dispatchEvent(new Event('beforeprint')); const made=!!(await until(()=>document.querySelectorAll('#printPages > .pg-printpage').length,5000)); await w(300); document.body.classList.add('pg-shot');\n"
         "const pages=[...document.querySelectorAll('#printPages > .pg-printpage')], prn={};\n"
         "for(let k=0;k<pages.length;k++){ pages.forEach((pg,x)=>pg.classList.toggle('pg-shoton',x===k)); await w(80); const pr=pages[k].getBoundingClientRect(), Mp=pr.width/S.box.w;\n"
         " for(const id of ['g0','g3']){ if(prn[id]) continue; const o=OB(id), ce=pages[k].querySelector('.pg-obj[data-id=\"'+id+'\"]'), pe=pages[k].querySelector('[data-id=\"'+o.anchor+'\"]'); if(!ce||!pe||!ce.getClientRects().length||!pe.getClientRects().length) continue;\n"
         "  const b=ce.getBoundingClientRect(), a=pe.getBoundingClientRect(), cs=getComputedStyle(pe), z=Mp/(96/25.4), L=a.left+(parseFloat(cs.paddingLeft)||0)*z, R=a.right-(parseFloat(cs.paddingRight)||0)*z;\n"
         "  prn[id]={page:k, x:f2((b.left-a.left)/Mp), y:f2((b.top-a.top)/Mp), w:f2(b.width/Mp), h:f2(b.height/Mp), gap:f2((o.side==='right'?R-b.right:b.left-L)/Mp)}; } }\n"
         "document.body.classList.remove('pg-shot'); pages.forEach(pg=>pg.classList.remove('pg-shoton')); window.dispatchEvent(new Event('afterprint')); const gone=!!(await until(()=>!q('#printPages'),5000)); await settle();\n"
         "const same=(id)=>prn[id]&&['x','y','w','h'].every(k=>Math.abs(prn[id][k]-scr[id][k])<=0.3)&&Math.abs(prn[id].gap)<=0.5;\n"
         "const fy={g0:P.floatY(OB('g0')),g3:P.floatY(OB('g3'))};\n"
         "const ok=s1&&s2&&made&&same('g0')&&same('g3')&&gone&&fy.g0===5.68&&fy.g3===13&&Math.abs(scr.g0.y)<=0.3&&Math.abs(scr.g3.y)<=0.3&&Math.abs(prn.g0.y)<=0.3&&Math.abs(prn.g3.y)<=0.3;\n"
         "const bk=await back(2); return (ok&&bk.ok)||J({s1,s2,made,n:pages.length,fy,scr,prn,gone,bk});"),
    ("  (info) 마무리 - 처음 개체 목록으로 되돌림 확인 · 저장 · 각 그림 floatX · 외곽 끝 - 단 끝(mm) · 매인/위 문단 겹침 수(0.26.13 부터 위 문단 겹침은 ⑦ 에서 0 판정) · floatY",
     H + "const bk=await back(0); try{ await E.save(); }catch(e){} if(window.__rw2tab&&SD) SD.showTab(window.__rw2tab); return J({base:bk, g:['g0','g1','g2','g3','g4'].map(id=>{const o=OB(id); if(!o||o.wrap!=='square') return [id,o&&o.wrap]; const e=edge(id), h=hits(id); return [id,o.rot||0,o.side||'left',e.fx,P.floatY(o),e.gap,e.box,e.top,h.own,h.up];})});"),
]
doc = {"base": "http://127.0.0.1:5667", "timeout": 600, "pages": [{"url": "/studio/page.html?deck=zrotwrap", "wait": 2500, "steps": [
    dict({"name": n, "js": js}, **({"dump": True} if "(info)" in n else {})) for n, js in STEPS]}]}
OUT.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
print("ok", OUT, len(STEPS))
