# 돌린 그림 Word 규칙 2(0.26.9 · 개발 fe139dd) - wrapBox · floatX(옆으로 흐름 그림을 단 끝에서 안쪽으로) 화면 확인 → studio/tests/scenarios/rotwrap2_test.json
# 덱 zrotwrap(editor_ui_test 고정 · rotwrap_test 와 같은 덱): r0~r4 문단 · g0 0° 30×20 왼쪽(r0) · g1 45° 100×10 · g2 90° 30×20 · g3 30° 40×10 오른쪽(r3) · g4 180° 30×20(r4) - 모두 square · rel para · y 2
# 시나리오는 덱을 패널(회전 칸 · 배치 단추)과 끌기로 바꾸고 단계마다 실행 취소로 되돌린다(마지막 단계가 처음 개체 목록과 같아질 때까지 되돌리고 저장).
# 기대값 = page-render.js 식(node vm 으로 계산 - 아래 표):
#   g0 30×20 왼쪽:  45°·135°·315° wrapBox 35.36×35.36 · floatX 2.68 · floatOf.w 38.36 / 90°·270° wrapBox 20×30 · floatX -5 · floatOf.w 23 → 돌린 외곽 왼쪽 끝 = 단 왼쪽 끝(0mm)
#   g3 40×10 오른쪽: 45° wrapBox 35.36×40 · floatX -2.32 · w 38.36 · 외곽 = 단 끝(0) / 90°·270° 10×40 · floatX -15 · w 13 · 외곽 0 /
#                    135°·315° 40×35.36(레이아웃 상자 40 이 외곽 35.36 보다 넓다) · floatX 0 · w 43 · 외곽이 단 끝에서 2.32mm 안쪽(Word 와 같음)
#   topbottom 30×20 y 10: 45° reserveOf 39.2 · 외곽 위 2.32 · 아래 37.68 / 90° reserveOf 36.5 · 외곽 위 5 · 아래 35
#   0° · 180° floatX 0(자리 불변)
# 판정: 외곽 끝 - 단 끝 ±0.5mm · 돌리기 전 상자 끝 - 단 끝 = floatX ±0.3mm · 매인 문단부터 아래 글 줄이 그림 외곽과 겹치지 않음(위 문단으로 넘친 몫은 알려진 한계라 정보로만)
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
 const off=inF.map(ind).map(v=>+v.toFixed(2)), offB=below.slice(0,2).map(ind).map(v=>+v.toFixed(2));
 return {f:{w:f2(f.w),h:f2(f.h),y:f2(f.y),side}, n:ls.length, inF:inF.length, off, offB, okIn:inF.length>0&&(side==='left'?off.every(v=>Math.abs(v-f.w)<=1.2):off.every(v=>v>=f.w-0.6&&v<=f.w+8)), okB:side==='left'?offB.every(v=>Math.abs(v)<=0.6):true};};
const col=(pid)=>{const a=PE(pid), r=a.getBoundingClientRect(), cs=getComputedStyle(a), z=mm()/(96/25.4); return {L:r.left+(parseFloat(cs.paddingLeft)||0)*z, R:r.right-(parseFloat(cs.paddingRight)||0)*z, T:r.top};};
const edge=(id)=>{const o=OB(id), b=OE(id).getBoundingClientRect(), c=col(o.anchor), M=mm(), cx=(b.left+b.right)/2, R=o.side==='right';
 return {gap:f2((R?c.R-b.right:b.left-c.L)/M), box:f2((R?c.R-(cx+o.w*M/2):(cx-o.w*M/2)-c.L)/M), fx:P.floatX(o), w:f2(b.width/M), h:f2(b.height/M), top:f2((b.top-c.T)/M), bot:f2((b.bottom-c.T)/M)};};
const hits=(id)=>{const o=OB(id), b=OE(id).getBoundingClientRect(), at=PE(o.anchor).getBoundingClientRect().top; let own=0, up=0;
 for(const p of (S.deck.blocks||[]).filter(x=>x.type==='p'&&PE(x.id))){ for(const l of lines(p.id).ls){ if(l.R>b.left+1&&l.L<b.right-1&&l.B>b.top+1&&l.T<b.bottom-1){ if(l.T>=at-1) own++; else up++; } } } return {own,up};};
const rect=(id)=>{const b=OE(id).getBoundingClientRect(); return {l:b.left,t:b.top,w:b.width,h:b.height};}; const near=(a,b,t)=>['l','t','w','h'].every(k=>Math.abs(a[k]-b[k])<=t);
const SD=E.side(); if(SD&&SD.tab()!=='props'){ if(!window.__rw2tab) window.__rw2tab=SD.tab()||'reqs'; SD.showTab('props'); await w(200); }
const pick=async(id)=>{const el=OE(id), r=el.getBoundingClientRect(), x=r.left+r.width/2, y=r.top+r.height/2; el.dispatchEvent(new PointerEvent('pointerdown',{bubbles:true,cancelable:true,button:0,clientX:x,clientY:y})); window.dispatchEvent(new PointerEvent('pointerup',{bubbles:true,clientX:x,clientY:y})); return await until(()=>S.obj===id&&q('#sp-props [data-po="'+id+'"] input[data-pn="rot"]'),3000);};
const setNum=async(id,k,v)=>{await pick(id); const i=q('#sp-props [data-po="'+id+'"] input[data-pn="'+k+'"]'); if(!i) return false; i.value=String(v); i.dispatchEvent(new Event('change',{bubbles:true})); const ok=await until(()=>(+(OB(id)[k])||0)===v,3000); await settle(); return !!ok;};
const setRot=(id,a)=>setNum(id,'rot',a%360);
const place=async(id,how)=>{await pick(id); const b=q('#sp-props [data-po="'+id+'"] [data-po-place="'+how+'"]'); if(!b) return false; b.click(); const ok=await until(()=>OB(id)&&OB(id).wrap===how,3000); await settle(); return !!ok;};
const undoN=async(n)=>{for(let i=0;i<n;i++){E.undo(); await w(150);} await settle();};
const BASE=()=>window.__rw2; const atBase=()=>!!BASE()&&J(S.deck.objects)===BASE().objs;
const back=async(n)=>{await undoN(n); let k=0; while(!atBase()&&k<6){E.undo(); await w(150); k++;} await settle(); return {ok:atBase(), extra:k};};
"""

# 각도별 기대값(page-render.js 식 · node vm 계산): g0 왼쪽 30×20 · g3 오른쪽 40×10 → (floatX, 외곽 끝 - 단 끝, floatOf.w)
EXP = {
    45: ((2.68, 0, 38.36), (-2.32, 0, 38.36)),
    90: ((-5, 0, 23), (-15, 0, 13)),
    135: ((2.68, 0, 38.36), (0, 2.32, 43)),
    270: ((-5, 0, 23), (-15, 0, 13)),
    315: ((2.68, 0, 38.36), (0, 2.32, 43)),
}


def angle_step(a):
    (x0, g0, w0), (x3, g3, w3) = EXP[a]
    name = (f"①-{a}° square 왼쪽 g0 30×20 · 오른쪽 g3 40×10 을 {a}° 로 - g0: floatX {x0} · 돌린 외곽 왼쪽 끝 = 단 왼쪽 끝 + {g0}mm(±0.5) · floatOf.w {w0} / "
            f"g3: floatX {x3} · 외곽 오른쪽 끝 = 단 오른쪽 끝 - {g3}mm(±0.5) · floatOf.w {w3} · 돌리기 전 상자 끝은 단 끝에서 floatX 만큼(±0.3) · "
            f"매인 문단부터 글 줄이 그림과 겹치지 않음 · 옆 줄 들여쓰기 = floatOf.w · 되돌리면 처음 개체 목록")
    js = H + (f"const a={a}, X0={x0}, G0={g0}, W0={w0}, X3={x3}, G3={g3}, W3={w3};"
              "const s1=await setRot('g0',a), s2=await setRot('g3',a); const e0=edge('g0'), e3=edge('g3'), f0=P.floatOf(S.deck,'r0'), f3=P.floatOf(S.deck,'r3'), h0=hits('g0'), h3=hits('g3'), c0=chk('r0','g0'), c3=chk('r3','g3');\n"
              "const ok=s1&&s2&&Math.abs(e0.fx-X0)<0.005&&Math.abs(e3.fx-X3)<0.005&&Math.abs(e0.gap-G0)<=0.5&&Math.abs(e3.gap-G3)<=0.5&&Math.abs(e0.box-X0)<=0.3&&Math.abs(e3.box-X3)<=0.3"
              "&&f0&&Math.abs(f0.w-W0)<0.05&&f3&&Math.abs(f3.w-W3)<0.05&&h0.own===0&&h3.own===0&&c0.okIn&&c0.okB&&c3.okIn;\n"
              "const bk=await back(2); return (ok&&bk.ok)||J({s1,s2,e0,e3,f0w:f0&&f2(f0.w),f3w:f3&&f2(f3.w),h0,h3,c0,c3,bk});")
    return name, js


STEPS = [
    ("⑥ 처음 상태 - g0 0° · g4 180°(30×20 왼쪽) floatX 0 · 돌리기 전 상자 왼쪽 끝 = 단 왼쪽 끝(±0.2mm) · 화면 상자 30×20(±0.1) - 처음 개체 목록을 기억(뒤 단계가 되돌릴 기준)",
     H + "window.__rw2={objs:J(S.deck.objects)}; const a=edge('g0'), b=edge('g4');\n"
         "return (a.fx===0&&b.fx===0&&Math.abs(a.box)<=0.2&&Math.abs(b.box)<=0.2&&Math.abs(a.gap)<=0.2&&Math.abs(b.gap)<=0.2&&Math.abs(a.w-30)<=0.1&&Math.abs(a.h-20)<=0.1&&Math.abs(b.w-30)<=0.1&&Math.abs(b.h-20)<=0.1)||J({a,b});"),
    ("⑥ g0 0° → 180°: floatX 0 · 화면 상자(left · top · 크기)가 0° 때와 같음(±0.5px) · floatOf 33 · 21.5 · y 2 그대로 · 되돌리면 처음 개체 목록",
     H + "const r0=rect('g0'); const s=await setRot('g0',180); const r1=rect('g0'), f=P.floatOf(S.deck,'r0'), fx=P.floatX(OB('g0'));\n"
         "const ok=s&&fx===0&&near(r0,r1,0.5)&&f&&f.w===33&&f.h===21.5&&f.y===2; const bk=await back(1); return (ok&&bk.ok)||J({s,r0,r1,f,fx,bk});"),
    *[angle_step(a) for a in (45, 90, 135, 270, 315)],
    ("③ 실행 취소 - g0 를 90°(floatX -5: 상자가 단 끝에서 5mm 바깥) · g3 을 270°(floatX -15) 로 바꾼 뒤 두 번 되돌리면 두 그림의 화면 자리(left · top · 크기)가 처음과 같음(±0.5px) · 개체 목록도 같음 · 다시 하기 한 번이면 g0 가 다시 90°(상자 -5mm)",
     H + "const a0=rect('g0'), b0=rect('g3'); const s1=await setRot('g0',90), s2=await setRot('g3',270); const m0=edge('g0'), m3=edge('g3');\n"
         "await undoN(2); const a1=rect('g0'), b1=rect('g3'), base=atBase(); E.redo(); await w(150); await settle(); const rd=OB('g0').rot, e=edge('g0'); const bk=await back(1);\n"
         "return (s1&&s2&&Math.abs(m0.box+5)<=0.3&&Math.abs(m3.box+15)<=0.3&&near(a0,a1,0.5)&&near(b0,b1,0.5)&&base&&rd===90&&Math.abs(e.box+5)<=0.3&&bk.ok)||J({s1,s2,m0,m3,a0,a1,b0,b1,base,rd,e,bk});"),
    ("④ 끌기 - g0 90°(floatX -5) 를 누른 직후 0px · 1px 움직임(문턱 3px 아래)에서는 화면 자리가 그대로(±0.5px · transform 에 translate 없음) · Ctrl 끌기 +40px,+30px 중에는 정확히 그만큼만 옮겨 보임(floatX 만큼 튀지 않음 ±0.5px) · "
     "놓은 뒤 저장 값 x · y 가 40px · 30px ÷ (화면 px/mm) 만큼만 바뀜(±0.11mm · 배율 1 이면 약 10.58 · 7.94) · w · h · rot 불변 · 옆으로 흐름이라 화면 left 는 그대로(단 끝 + floatX) · top 은 y 바뀐 만큼",
     H + "const s=await setRot('g0',90); const o0={...OB('g0')}, b0=rect('g0'), el=OE('g0'), M=mm(), cx=b0.l+b0.w/2, cy=b0.t+b0.h/2;\n"
         "const PEv=(t,x,y,c)=>new PointerEvent(t,{bubbles:true,cancelable:true,button:0,clientX:x,clientY:y,ctrlKey:!!c});\n"
         "el.dispatchEvent(PEv('pointerdown',cx,cy)); await w(60); window.dispatchEvent(PEv('pointermove',cx,cy)); await w(60); const r0=rect('g0'), t0=el.style.transform;\n"
         "window.dispatchEvent(PEv('pointermove',cx+1,cy)); await w(60); const r1=rect('g0'), t1=el.style.transform;\n"
         "window.dispatchEvent(PEv('pointermove',cx+40,cy+30,true)); await w(120); const r2=rect('g0');\n"
         "window.dispatchEvent(PEv('pointerup',cx+40,cy+30,true)); await until(()=>OB('g0').y!==o0.y||OB('g0').x!==o0.x,3000); await settle(); const o1={...OB('g0')}, r3=rect('g0');\n"
         "const dx=f2(o1.x-o0.x), dy=f2(o1.y-o0.y), ex=f2(40/M), ey=f2(30/M);\n"
         "const ok=s&&near(b0,r0,0.5)&&near(b0,r1,0.5)&&!/translate/.test(t0+t1)&&Math.abs(r2.l-b0.l-40)<=0.5&&Math.abs(r2.t-b0.t-30)<=0.5&&Math.abs(dx-ex)<=0.11&&Math.abs(dy-ey)<=0.11"
         "&&o1.w===o0.w&&o1.h===o0.h&&o1.rot===90&&Math.abs(r3.l-b0.l)<=0.5&&Math.abs(r3.t-b0.t-(o1.y-o0.y)*M)<=1;\n"
         "const bk=await back(2); return (ok&&bk.ok)||J({s,M:f2(M),b0,r0,r1,t0,t1,r2,r3,o0:[o0.x,o0.y],o1:[o1.x,o1.y,o1.w,o1.h,o1.rot],dx,dy,ex,ey,bk});"),
    ("② 위아래(topbottom) - g4 를 위아래로 · y 10 · 45° 로: reserveOf 39.2 · 외곽 위 = 매인 문단 위 + 2.32mm · 아래 = + 37.68(±0.3) · 어느 문단의 글 줄도 그림과 겹치지 않음(위 문단 포함) · "
     "90° 로: reserveOf 36.5 · 외곽 5 ~ 35 · 겹침 없음 · 되돌리면 처음 개체 목록",
     H + "const p1=await place('g4','topbottom'), s1=await setNum('g4','y',10), s2=await setRot('g4',45); const an=OB('g4').anchor, rv1=P.reserveOf(S.deck,an), e1=edge('g4'), h1=hits('g4');\n"
         "const s3=await setRot('g4',90); const rv2=P.reserveOf(S.deck,an), e2=edge('g4'), h2=hits('g4');\n"
         "const ok=p1&&s1&&s2&&s3&&rv1===39.2&&Math.abs(e1.top-2.32)<=0.3&&Math.abs(e1.bot-37.68)<=0.3&&h1.own===0&&h1.up===0&&rv2===36.5&&Math.abs(e2.top-5)<=0.3&&Math.abs(e2.bot-35)<=0.3&&h2.own===0&&h2.up===0;\n"
         "const bk=await back(4); return (ok&&bk.ok)||J({p1,s1,s2,s3,an,rv1,e1,h1,rv2,e2,h2,bk});"),
    ("⑤ 인쇄 쪽 사본(beforeprint → printSheets · ?print=1&shot 과 같은 길) - g0 45° · g3 90° 를 화면에서 잰 자리(매인 문단 기준 mm · 크기)와 쪽 사본 속 자리가 같음(±0.3mm) · 사본에서도 외곽 끝 = 단 끝(±0.5) · afterprint 뒤 사본 걷힘 · 되돌리면 처음 개체 목록",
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
         "const ok=s1&&s2&&made&&same('g0')&&same('g3')&&gone; const bk=await back(2); return (ok&&bk.ok)||J({s1,s2,made,n:pages.length,scr,prn,gone,bk});"),
    ("  (info) 마무리 - 처음 개체 목록으로 되돌림 확인 · 저장 · 각 그림 floatX · 외곽 끝 - 단 끝(mm) · 위 문단으로 넘친 겹침 수(알려진 한계)",
     H + "const bk=await back(0); try{ await E.save(); }catch(e){} if(window.__rw2tab&&SD) SD.showTab(window.__rw2tab); return J({base:bk, g:['g0','g1','g2','g3','g4'].map(id=>{const o=OB(id); if(!o||o.wrap!=='square') return [id,o&&o.wrap]; const e=edge(id), h=hits(id); return [id,o.rot||0,o.side||'left',e.fx,e.gap,e.box,h.own,h.up];})});"),
]
doc = {"base": "http://127.0.0.1:5667", "timeout": 600, "pages": [{"url": "/studio/page.html?deck=zrotwrap", "wait": 2500, "steps": [
    dict({"name": n, "js": js}, **({"dump": True} if "(info)" in n else {})) for n, js in STEPS]}]}
OUT.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
print("ok", OUT, len(STEPS))
