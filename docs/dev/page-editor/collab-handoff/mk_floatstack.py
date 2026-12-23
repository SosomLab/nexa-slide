# 옆으로 흐름 그림 자리 겹침 - 쌓지 않고 줄마다 넓은 쪽만(PG-196 · 개발 ca47e18 floatStack) 화면 확인 → studio/tests/scenarios/floatstack_test.json
# 덱 zrotwrap(editor_ui_test 고정 · rotwrap · rotwrap2 와 같은 덱): r0~r4 문단(글 252자 · 본문 10.5pt 줄 1.6 = 5.93mm · 뒤 6pt = 2.12mm) · 단 170mm(A4 · 왼오 여백 20)
#   g0 0° 30×20 왼쪽(r0) · g1 45° 100×10(r1) · g2 90° 30×20(r2) · g3 30° 40×10 오른쪽(r3) · g4 180° 30×20(r4) - 모두 square · rel para · y 2
# 시나리오는 g0 · g1 을 패널(회전 · 너비 · 높이 칸 · 놓는 쪽 단추)로 바꿔 경우를 만들고 단계마다 실행 취소로 처음 개체 목록까지 되돌린다(rotwrap2 와 같은 틀).
#
# 기대값 근거(page-render.js 를 node 로 실어 계산 - floatOf · floatStack · 아래 '배치 모형' 은 줄 5.93mm · 글 길이 819mm 로 셈한 대략 값):
#   floatOf(돌리지 않은 w×h · y 2) = (w + 3) × (h + 1.5) · y 2 → 그림 자리 = 문단 내용 위 끝 + 2 ~ + h + 3.5
#   floatOf: g0 처음 33 × 21.5 · g1 45° 100×10 = 80.78 × 101.5 · y 0 · g2 90° 30×20 = 23 × 31.5 · y 0(floatY 3 · floatX −5) · g3 오른쪽 43 × 30.16 · y 0
#   배치 모형(처음 덱): 문단 위 끝 r0 25 · r1 62.68 · r2 124.06 · r3 179.52 · r4 223.12(mm · 1쪽 안) - rotwrap ③ 실측 r1 62.66 · r2 124.02 와 맞음
#   ① 처음(rotwrap ③): g1 자리 끝 62.68 + 101.5 = 164.16 → r2 위 끝에서 40.1mm 아래까지 · g2 자리(0 ~ 31.5) 가 다 덮임 → floatStack w 0 · h 0 · y 0
#      → r2 줄 1~7 = 80.78(줄 위 0 ~ 35.6 < 40.1) · 8째 줄부터 0 · 전에는 80.78 + 23 = 103.78(23mm 빈 띠)
#   ② 오른쪽끼리: g0 오른쪽 0° 60×80 (63 × 81.5) · g1 오른쪽 0° 20×15 (23 × 16.5) - r0 높이 ≈ 47.4 → r1 위 끝 72.5 · g0 자리 끝 = r1 위에서 ≈ 34mm 아래
#      ≥ g1 자리 끝 18.5 → 다 덮임 → floatStack w 0 · r1 줄 오른쪽 비킴: 앞 자리 안(줄 1~6) 63(쌓였다면 86) · 그 아래 0
#   ③ 뒤 자리가 넓음: g0 0° 20×80 (23 × 81.5) · g1 0° 50×15 (53 × 16.5) - A = 23 < 53 → 쌓는 자리 너비 53 − 23 = 30 · h 16.5 · y 2 · clear 없음
#      → r1 줄: g1 자리 안(줄 1~4) 53(합 76 아님) · 그 아래 g0 자리 안 23 · 끝나면 0 / r2 의 g2(23)는 g0 자리 끝(≈ r2 위 + 2.2)에 걸려 clear 쪽(w ≤ A)
#   ④ 왼+오 섞임: g0 왼쪽 0° 60×80 (63 × 81.5) · g1 오른쪽 0° 30×20 (33 × 21.5) - 반대쪽이라 floatStack = floatOf 그대로(33 · 21.5 · 2 · clear 없음)
#      → r1 줄: 왼쪽 63 · 오른쪽 33(줄 1~4) 함께 · 그 아래 왼쪽 63 만
#   ⑤ 돌리지 않은 큰 그림: g0 0° 60×80 (63 × 81.5) · g1 왼쪽 0° 20×15 (23 × 16.5) - 다 덮임 → w 0 → r1 줄: 앞 자리 안(줄 1~6) 63(쌓였다면 86) · 그 아래 0
#   ⑤-2 앞이 넓고 뒤 자리가 더 내려감: g0 0° 60×60 (63 × 61.5 · 끝 = r0 위 + 63.5) · g1 0° 20×30 (23 × 31.5 · 끝 = r1 위 + 33.5)
#      - e = g0 자리 끝 − r1 위 ≈ 14 · w 23 ≤ A 63 · e < 33.5 → clear left · h = 33.5 − e(≈ 19.53) · y = max(0, 2 − e) = 0
#      → r1 줄: 줄 위 < e 는 63 · 그 뒤 33.5 까지 23 · 그 아래 0(쌓였다면 86 · 빈 띠)
#   겹침 없음: 처음 덱의 r0(33 × 21.5 · y 2) · r1(80.78 × 101.5) · r3(오른쪽 43 × 30.16) · r4(33 × 21.5 · y 2) = floatOf 그대로 · clear 없음
#
# 판정(느슨하게 하지 않는다 - 바르게 된 값과 결함 값(두 너비의 합)이 20mm 넘게 벌어지게 크기를 골랐다):
#   - 줄 모형(Word): 줄마다 기대 들여쓰기 = 그 줄을 덮는 같은 쪽 원래 자리(floatOf · 배치 뒤 잰 문단 위 끝) 가운데 가장 넓은 것.
#     자리 끝이 줄 위아래 반 줄 간격 안에 걸리는 줄은 글자 상자(줄 상자보다 작다)로 덮임을 가르기 어려워 '줄을 0.3mm 줄여 본 값' 과 '1mm 늘려 본 값' 둘 중 하나와 맞으면 통과.
#     왼쪽 ±1.2mm(rotwrap 과 같음) · 오른쪽 = 기대 − 0.6 이상 · 기대 + 8 이하(낱말 끝 들쭉날쭉 - 문단 끝 줄은 윗 한계 제외 · rotwrap 과 같음)
#   - 그 문단의 --pg-fw · --pg-fh · --pg-fy · --pg-fc = 설계값(위) ±0.02 · 그리고 배치 뒤 잰 값으로 P.floatStack 을 다시 돌린 값과 같음(stackOk)
#   - 앞 그림 자리가 실제로 그 문단에 내려왔는지(e) 전제도 판정 - 전제가 깨지면 그 경우를 시험하지 못한 것이므로 FAIL(값을 내보냄)
#   - 그림(화면에 그린 상자)과 r0~r4 글 줄 겹침 0
# 실패하면 J({...}) 로 줄 들여쓰기 배열(li · ri · mm) · 틀린 줄 [차례, li, ri, 왼쪽 기대(줄임 · 늘림), 오른쪽 기대] · floatOf · 문단 변수 · 다시 셈한 floatStack · 겹침 수를 내보낸다.
# 금지: 실행은 clipx_run.py floatstack_test (5667 · testlock - 다른 검증과 겹치지 않게)
import json
from pathlib import Path

OUT = Path(__file__).resolve().parents[4] / "studio" / "tests" / "scenarios" / "floatstack_test.json"

# 경우별 패널 조작 [개체, 칸, 값] - 하나가 실행 취소 한 번
C2 = [["g0", "side", "right"], ["g0", "w", 60], ["g0", "h", 80], ["g1", "rot", 0], ["g1", "side", "right"], ["g1", "w", 20], ["g1", "h", 15]]
C3 = [["g0", "w", 20], ["g0", "h", 80], ["g1", "rot", 0], ["g1", "w", 50], ["g1", "h", 15]]
C4 = [["g0", "w", 60], ["g0", "h", 80], ["g1", "rot", 0], ["g1", "side", "right"], ["g1", "w", 30], ["g1", "h", 20]]
C5 = [["g0", "w", 60], ["g0", "h", 80], ["g1", "rot", 0], ["g1", "w", 20], ["g1", "h", 15]]
C5B = [["g0", "w", 60], ["g0", "h", 60], ["g1", "rot", 0], ["g1", "w", 20], ["g1", "h", 30]]

H = r"""const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s); const J=(o)=>JSON.stringify(o);
await until(()=>window.NexaPageEditor&&window.NexaPageEditor.S&&q('#ed > [data-id]')&&document.body.dataset.ready==='1',20000); const E=window.NexaPageEditor, S=E.S, PF=window.NexaPagePerf, P=window.NexaPage;
const settle=async()=>{let n=-1,k=0; for(let i=0;i<60&&k<4;i++){await w(150); if(PF.runs===n)k++; else {k=0; n=PF.runs;}} return k>=4;}; await settle();
const mm=()=>q('.pg-sheet').getBoundingClientRect().width/S.box.w; const f1=(v)=>Math.round(v*10)/10; const f2=(v)=>Math.round(v*100)/100;
const OB=(id)=>(S.deck.objects||[]).find(o=>o.id===id); const OE=(id)=>q('#scroll > #paper .pg-obj[data-id="'+id+'"]'); const PE=(id)=>q('#scroll > #paper #ed > [data-id="'+id+'"]');
const PIDS=['r0','r1','r2','r3','r4'];
const cbox=(el,M)=>{const r=el.getBoundingClientRect(), cs=getComputedStyle(el), z=M/(96/25.4), px=(v)=>(parseFloat(v)||0)*z; return {T:r.top+px(cs.borderTopWidth)+px(cs.paddingTop), L:r.left+px(cs.paddingLeft), R:r.right-px(cs.paddingRight)};};
const lines=(el,M)=>{const c=cbox(el,M), rg=document.createRange(), m=new Map(); const tw=document.createTreeWalker(el,NodeFilter.SHOW_TEXT); let t;
 while((t=tw.nextNode())){ if(t.parentElement.closest('.pg-obj')) continue; for(let i=0;i<t.length;i++){ if(/\s/.test(t.data[i])) continue; rg.setStart(t,i); rg.setEnd(t,i+1); for(const r of rg.getClientRects()){ if(r.width<0.5) continue; const k=Math.round(r.top); const v=m.get(k)||{top:r.top,bottom:r.bottom,l:1e9,r:-1e9}; v.l=Math.min(v.l,r.left); v.r=Math.max(v.r,r.right); m.set(k,v);} } }
 return [...m.values()].sort((a,b)=>a.top-b.top).map(v=>({T:v.top,B:v.bottom,L:v.l,R:v.r,y:(v.top-c.T)/M,li:(v.l-c.L)/M,ri:(c.R-v.r)/M}));};
const boxes=(pid,M,get)=>{const out=[]; for(const id of PIDS){ const f=P.floatOf(S.deck,id), el=get(id); if(f&&el){ const c=cbox(el,M); out.push({id,side:f.side,w:f.w,T:c.T+f.y*M,B:c.T+(f.y+f.h)*M}); } if(id===pid) break; } return out;};
const model=(pid,get,M)=>{const el=get(pid); if(!el) return {pid,miss:1,ok:false,n:0,li:[],ri:[],bad:[]}; const ls=lines(el,M), bx=boxes(pid,M,get), last=ls.length-1;
 const ex=(l,s,g)=>bx.filter(b=>b.side===s&&l.B+g*M>b.T&&l.T-g*M<b.B).reduce((a,b)=>Math.max(a,b.w),0);
 const rows=ls.map((l,i)=>{const lo=ex(l,'left',-0.3), hi=ex(l,'left',1), rlo=ex(l,'right',-0.3), rhi=ex(l,'right',1);
  const okL=Math.abs(l.li-lo)<=1.2||Math.abs(l.li-hi)<=1.2, okR=l.ri>=Math.min(rlo,rhi)-0.6&&(i===last||l.ri<=Math.max(rlo,rhi)+8);
  return {li:l.li,ri:l.ri,ex:[f2(lo),f2(hi)],rx:[f2(rlo),f2(rhi)],ok:okL&&okR};});
 return {pid,n:ls.length,ok:ls.length>0&&rows.every(r=>r.ok),bad:rows.map((r,i)=>r.ok?null:[i,f2(r.li),f2(r.ri),r.ex,r.rx]).filter(Boolean),li:rows.map(r=>f1(r.li)),ri:rows.map(r=>f1(r.ri))};};
const V=(id,get)=>{const el=(get||PE)(id), s=el&&el.style; if(!s) return null; const g=(k)=>s.getPropertyValue(k).trim(); return {fl:el.dataset.fl||'',fw:parseFloat(g('--pg-fw')),fh:parseFloat(g('--pg-fh')),fy:parseFloat(g('--pg-fy')),fc:g('--pg-fc')};};
const expStack=()=>{const M=mm(), er=q('#scroll > #paper #ed').getBoundingClientRect(), its=[]; for(const id of PIDS){ const el=PE(id), f=P.floatOf(S.deck,id); if(!f||!el||!el.dataset.fl) continue; const c=cbox(el,M); its.push({id,side:f.side,w:f.w,h:f.h,y:f.y,top:(c.T-er.top)/M,L:(c.L-er.left)/M,R:(c.R-er.left)/M}); }
 const out=P.floatStack(its); return its.map((it,k)=>({id:it.id,top:f2(it.top),o:out[k],v:V(it.id)}));};
const stackOk=(xs)=>xs.length>0&&xs.every(x=>x.v&&Math.abs(x.v.fw-x.o.w)<0.02&&Math.abs(x.v.fh-x.o.h)<0.02&&Math.abs(x.v.fy-x.o.y)<0.02&&x.v.fc===x.o.clear);
const xsOut=(xs)=>xs.map(x=>[x.id,x.top,f2(x.o.w),f2(x.o.h),f2(x.o.y),x.o.clear,x.v&&[f2(x.v.fw),f2(x.v.fh),f2(x.v.fy),x.v.fc]]);
const FO=(f,s,fw,fh,fy)=>!!f&&f.side===s&&Math.abs(f.w-fw)<0.005&&Math.abs(f.h-fh)<0.005&&Math.abs(f.y-fy)<0.005;
const VV=(v,fw,fh,fy,fc)=>!!v&&Math.abs(v.fw-fw)<0.02&&Math.abs(v.fh-fh)<0.02&&Math.abs(v.fy-fy)<0.02&&v.fc===fc;
const cnt=(a,lo,hi)=>a.filter(x=>x>=lo&&x<=hi).length;
const slim=(m)=>Object.fromEntries(Object.entries(m).map(([k,v])=>[k,{ok:v.ok,n:v.n,li:v.li,ri:v.ri,bad:v.bad.slice(0,4)}]));
const hits=(ids)=>{const M=mm(), r={}; for(const id of ids){ const e=OE(id); if(!e){ r[id]=-1; continue; } const b=e.getBoundingClientRect(); let n=0; for(const p of PIDS){ const el=PE(p); if(!el) continue; for(const l of lines(el,M)) if(l.R>b.left+1&&l.L<b.right-1&&l.B>b.top+1&&l.T<b.bottom-1) n++; } r[id]=n; } return r;};
const col=(pid)=>{const a=PE(pid), r=a.getBoundingClientRect(), cs=getComputedStyle(a), z=mm()/(96/25.4); return {L:r.left+(parseFloat(cs.paddingLeft)||0)*z, R:r.right-(parseFloat(cs.paddingRight)||0)*z, T:r.top};};
const edge=(id)=>{const o=OB(id), b=OE(id).getBoundingClientRect(), c=col(o.anchor), M=mm(), cx=(b.left+b.right)/2, R=o.side==='right';
 return {gap:f2((R?c.R-b.right:b.left-c.L)/M), box:f2((R?c.R-(cx+o.w*M/2):(cx-o.w*M/2)-c.L)/M), fx:P.floatX(o), w:f2(b.width/M), h:f2(b.height/M), top:f2((b.top-c.T)/M)};};
const SD=E.side(); if(SD&&SD.tab()!=='props'){ if(!window.__fstab) window.__fstab=SD.tab()||'reqs'; SD.showTab('props'); await w(200); }
const pick=async(id)=>{const el=OE(id), r=el.getBoundingClientRect(), x=r.left+r.width/2, y=r.top+r.height/2; el.dispatchEvent(new PointerEvent('pointerdown',{bubbles:true,cancelable:true,button:0,clientX:x,clientY:y})); window.dispatchEvent(new PointerEvent('pointerup',{bubbles:true,clientX:x,clientY:y})); return await until(()=>S.obj===id&&q('#sp-props [data-po="'+id+'"] input[data-pn="rot"]'),3000);};
const setNum=async(id,k,v)=>{await pick(id); const i=q('#sp-props [data-po="'+id+'"] input[data-pn="'+k+'"]'); if(!i) return false; const lk=i.closest('.nx-sz')&&i.closest('.nx-sz').querySelector('.nx-lock input'); if(lk) lk.checked=false; i.value=String(v); i.dispatchEvent(new Event('change',{bubbles:true})); const ok=await until(()=>(+(OB(id)[k])||0)===v,3000); await settle(); return !!ok;};
const setRot=(id,a)=>setNum(id,'rot',a%360);
const setSide=async(id,s)=>{await pick(id); const b=q('#sp-props [data-po="'+id+'"] [data-po-side="'+s+'"]'); if(!b) return false; b.click(); const ok=await until(()=>OB(id)&&(OB(id).side==='right'?'right':'left')===s,3000); await settle(); return !!ok;};
const apply=async(cfg)=>{let ok=true; for(const [id,k,v] of cfg){ const r=k==='side'?await setSide(id,v):k==='rot'?await setRot(id,v):await setNum(id,k,v); if(!r) ok=false; } await settle(); return ok;};
const undoN=async(n)=>{for(let i=0;i<n;i++){E.undo(); await w(150);} await settle();};
const BASE=()=>window.__fs; const atBase=()=>!!BASE()&&J(S.deck.objects)===BASE().objs;
const back=async(n)=>{await undoN(n); let k=0; while(!atBase()&&k<6){E.undo(); await w(150); k++;} await settle(); return {ok:atBase(), extra:k};};
const meas=()=>{const M=mm(), xs=expStack(), m={}; for(const p of ['r0','r1','r2']) m[p]=model(p,PE,M); const c0=cbox(PE('r0'),M), c1=cbox(PE('r1'),M), f0=P.floatOf(S.deck,'r0');
 return {xs, m, e:f0?f2((c0.T+(f0.y+f0.h)*M-c1.T)/M):null, v1:V('r1'), f0, f1:P.floatOf(S.deck,'r1'), h:hits(['g0','g1']), pages:S.pages};};
"""
H += "const C2=" + json.dumps(C2) + ", C3=" + json.dumps(C3) + ", C4=" + json.dumps(C4) + ", C5=" + json.dumps(C5) + ", C5B=" + json.dumps(C5B) + ";\n"

# 경우 단계 - 조작 → 재기(meas) → 판정(check) → 되돌리기. 실패 때 내보내는 값은 모두 같은 꼴
CASE_TAIL = ("const bk=await back(CFG.length); return (ok&&bk.ok)||J({ap,e:R.e,f0:R.f0,f1:R.f1,v1:R.v1,xs:xsOut(R.xs),m:slim(R.m),h:R.h,pages:R.pages,bk});")


def case_step(name, cfg, check):
    return name, (H + "const CFG=" + cfg + "; const ap=await apply(CFG); const R=meas(); const L1=R.m.r1.li, R1=R.m.r1.ri, mOK=['r0','r1','r2'].every(p=>R.m[p].ok);\n"
                  "const ok=ap&&" + check + ";\n" + CASE_TAIL)


STEPS = [
    ("⓪ 처음 상태 - 개체 목록을 기억(뒤 단계가 되돌릴 기준) · 오류 수집 설치 · 덱이 zrotwrap 처음 꼴(g0 0° 30×20 · g1 45° 100×10 · g2 90° 30×20 · g3 30° 40×10 오른쪽 · g4 180° 30×20 · 모두 square y 2)",
     H + "window.__fs={objs:J(S.deck.objects)}; if(!window.__fsErr){ window.__fsErr=[]; window.addEventListener('error',(e)=>window.__fsErr.push(String(e.message||e))); window.addEventListener('unhandledrejection',(e)=>window.__fsErr.push('rej: '+String(e.reason))); }\n"
         "const g=['g0','g1','g2','g3','g4'].map(id=>{const o=OB(id); return o&&[o.w,o.h,o.rot||0,o.side||'left',o.wrap,o.y];});\n"
         "return J(g)===J([[30,20,0,'left','square',2],[100,10,45,'left','square',2],[30,20,90,'left','square',2],[40,10,30,'right','square',2],[30,20,180,'left','square',2]])||J(g);"),
    ("① rotwrap ③ 상황(처음 덱) - r1 의 g1(45° 100×10) 자리 80.78 × 101.5 가 r2 위 끝에서 31.5mm 넘게 내려옴(전제 · 모형 40.1) → r2 의 g2(90° 30×20) 자리 23 × 31.5 는 다 덮여 "
     "--pg-fw 0 · fh 0 · fy 0 · clear 없음 · r2 줄 1~7째 들여쓰기 80.78(±1.2) · 8째 줄부터 0(±1.2 · 줄 8 개 이상) · 어느 줄도 81.98 을 넘지 않음(빈 띠 없음 · 전에는 103.78) · "
     "줄 모형(줄마다 덮는 자리의 max) 통과 · g1 · g2 와 글 줄 겹침 0 · g2 그려지는 자리 = 단 왼쪽 끝(외곽 gap 0 ±0.5 · 돌리기 전 상자 floatX −5 ±0.3 · 외곽 위 = r2 위 + 0 ±0.3) · 다시 셈한 floatStack 과 변수 같음",
     H + "const M=mm(), c1=cbox(PE('r1'),M), c2=cbox(PE('r2'),M), fg1=P.floatOf(S.deck,'r1'), e=f2((c1.T+(fg1.y+fg1.h)*M-c2.T)/M), v=V('r2'), m=model('r2',PE,M), xs=expStack(), h=hits(['g1','g2']), g2=edge('g2'), li=m.li;\n"
         "const ok=atBase()&&FO(fg1,'left',80.78,101.5,0)&&e>=31.5+0.5&&VV(v,0,0,0,'')&&m.ok&&li.length>=8&&li.slice(0,7).every(x=>Math.abs(x-80.78)<=1.2)&&li.slice(7).every(x=>Math.abs(x)<=1.2)&&li.every(x=>x<=81.98)"
         "&&h.g1===0&&h.g2===0&&Math.abs(g2.gap)<=0.5&&Math.abs(g2.box+5)<=0.3&&Math.abs(g2.top)<=0.3&&stackOk(xs);\n"
         "return ok||J({base:atBase(),f1:fg1,e,v,m:slim({r2:m}),h,g2,xs:xsOut(xs)});"),
    ("①-2 겹침 없는 문단은 floatOf 값 그대로(처음 덱) - r0 33 × 21.5 · y 2 / r1 80.78 × 101.5 · y 0 / r3 오른쪽 43 × 30.16 · y 0 / r4 33 × 21.5 · y 2: --pg-fw · fh · fy = floatOf(±0.005) · clear 없음 · "
     "r0 · r1 · r3 · r4 줄 모형 통과 · 다시 셈한 floatStack 과 변수 같음 · 다섯 그림 글 겹침 0",
     H + "const M=mm(), r={}; let ok=atBase(); for(const id of ['r0','r1','r3','r4']){ const f=P.floatOf(S.deck,id), v=V(id), m=model(id,PE,M); const same=!!f&&!!v&&v.fl===f.side&&Math.abs(v.fw-f.w)<0.005&&Math.abs(v.fh-f.h)<0.005&&Math.abs(v.fy-f.y)<0.005&&v.fc===''; r[id]={f:f&&[f.side,f2(f.w),f2(f.h),f2(f.y)],v,same,m:slim({m}).m}; if(!(same&&m.ok)) ok=false; }\n"
         "const xs=expStack(), h=hits(['g0','g1','g2','g3','g4']); ok=ok&&stackOk(xs)&&Object.values(h).every(n=>n===0); return ok||J({r,xs:xsOut(xs),h});"),
    case_step("② 오른쪽 그림끼리 - g0 오른쪽 0° 60×80(floatOf 63 × 81.5 · y 2) · g1 오른쪽 0° 20×15(23 × 16.5 · y 2): g0 자리 끝이 r1 위에서 19mm 넘게 아래(전제 · 모형 34) → g1 자리 다 덮임 → r1 --pg-fw 0 · fh 0 · fy 0 · clear 없음 · "
              "r1 줄 오른쪽 비킴 62.4~71 인 줄 4 개 이상(넓은 쪽 63 · 쌓였다면 86) · 문단 끝 줄 말고 71 을 넘는 줄 없음 · r0~r2 줄 모형 통과 · 다시 셈한 floatStack 과 같음 · g0 · g1 글 겹침 0 · 되돌리면 처음 개체 목록",
              "C2", "FO(R.f0,'right',63,81.5,2)&&FO(R.f1,'right',23,16.5,2)&&R.e>=19&&VV(R.v1,0,0,0,'')&&cnt(R1,62.4,71)>=4&&!R1.slice(0,-1).some(x=>x>71)&&mOK&&stackOk(R.xs)&&R.h.g0===0&&R.h.g1===0"),
    case_step("③ 뒤 자리가 더 넓음 - g0 0° 20×80(23 × 81.5) · g1 0° 50×15(53 × 16.5): g0 자리가 r1 위에서 19mm 넘게 내려옴(전제 · 모형 45.8) · A 23 < 53 → r1 --pg-fw 53 − 23 = 30 · fh 16.5 · fy 2 · clear 없음 · "
              "r1 줄: 53(±1.2) 인 줄 2 개 이상(g1 자리 안 · 합 76 아님) · 23(±1.2) 인 줄 2 개 이상(g1 아래 g0 자리 안) · 54.2 를 넘는 줄 없음 · r0~r2 줄 모형 통과(r2 의 g2 는 g0 끝에 걸려 clear 쪽) · 다시 셈한 floatStack 과 같음 · 겹침 0 · 되돌리면 처음",
              "C3", "FO(R.f0,'left',23,81.5,2)&&FO(R.f1,'left',53,16.5,2)&&R.e>=19&&VV(R.v1,30,16.5,2,'')&&cnt(L1,51.8,54.2)>=2&&cnt(L1,21.8,24.2)>=2&&!L1.some(x=>x>54.2)&&mOK&&stackOk(R.xs)&&R.h.g0===0&&R.h.g1===0"),
    case_step("④ 왼+오 섞임 - g0 왼쪽 0° 60×80(63 × 81.5) · g1 오른쪽 0° 30×20(33 × 21.5 · y 2): g0 자리가 r1 위에서 24mm 넘게 내려옴(전제 · 모형 34 - g1 자리 끝 23.5 아래까지) · 반대쪽이라 서로 영향 없음 → "
              "r1 변수 = floatOf(33 · 21.5 · 2 · clear 없음) · 왼쪽 63(±1.2) 이면서 오른쪽 32.4~41 인 줄 3 개 이상 · 왼쪽 64.2 를 넘는 줄 없음 · r0~r2 줄 모형 통과(양쪽 따로) · 다시 셈한 floatStack 과 같음 · 겹침 0 · 되돌리면 처음",
              "C4", "FO(R.f0,'left',63,81.5,2)&&FO(R.f1,'right',33,21.5,2)&&R.e>=24&&VV(R.v1,33,21.5,2,'')&&L1.filter((x,i)=>Math.abs(x-63)<=1.2&&R1[i]>=32.4&&R1[i]<=41).length>=3&&!L1.some(x=>x>64.2)&&mOK&&stackOk(R.xs)&&R.h.g0===0&&R.h.g1===0"),
    case_step("⑤ 돌리지 않은 큰 그림이 다음 문단으로 - g0 0° 60×80(63 × 81.5) · g1 왼쪽 0° 20×15(23 × 16.5): g0 자리 끝이 r1 위에서 19mm 넘게 아래(전제 · 모형 34) → g1 자리 다 덮임 → r1 --pg-fw 0 · fh 0 · fy 0 · clear 없음 · "
              "r1 줄 63(±1.2) 인 줄 4 개 이상(쌓였다면 86) · 64.2 를 넘는 줄 없음 · 0(±1.2) 인 줄 1 개 이상(g0 아래) · r0~r2 줄 모형 통과 · 다시 셈한 floatStack 과 같음 · 겹침 0 · 되돌리면 처음",
              "C5", "FO(R.f0,'left',63,81.5,2)&&FO(R.f1,'left',23,16.5,2)&&R.e>=19&&VV(R.v1,0,0,0,'')&&cnt(L1,61.8,64.2)>=4&&!L1.some(x=>x>64.2)&&cnt(L1,-1.2,1.2)>=1&&mOK&&stackOk(R.xs)&&R.h.g0===0&&R.h.g1===0"),
    case_step("⑤-2 앞 자리가 넓고 뒤 자리가 더 내려감(clear 쪽) - g0 0° 60×60(63 × 61.5) · g1 0° 20×30(23 × 31.5 · 자리 2 ~ 33.5): e = g0 자리 끝 − r1 위 가 2.5 ~ 33(전제 · 모형 13.97) · w 23 ≤ A 63 → "
              "r1 --pg-fw 23 · clear left · fy 0(= max(0, 2 − e)) · fh = 33.5 − e(±0.05 · 모형 19.53) · r1 줄: 63(±1.2) 1 개 이상 · 23(±1.2) 1 개 이상(앞 자리 아래 빈 띠 없음 · 쌓였다면 86) · 64.2 넘는 줄 없음 · "
              "r0~r2 줄 모형 통과 · 다시 셈한 floatStack 과 같음 · 겹침 0 · 되돌리면 처음",
              "C5B", "FO(R.f0,'left',63,61.5,2)&&FO(R.f1,'left',23,31.5,2)&&R.e>=2.5&&R.e<=33&&!!R.v1&&Math.abs(R.v1.fw-23)<0.02&&R.v1.fc==='left'&&Math.abs(R.v1.fy)<0.02&&Math.abs(R.v1.fh-(33.5-R.e))<=0.05"
              "&&cnt(L1,61.8,64.2)>=1&&cnt(L1,21.8,24.2)>=1&&!L1.some(x=>x>64.2)&&mOK&&stackOk(R.xs)&&R.h.g0===0&&R.h.g1===0"),
    ("⑥ 쪽 나눔 안정(진동 없음) - 처음 덱(① w 0) · ③(w − A) · ⑤-2(clear) 상태마다 배치가 가라앉은 뒤(150ms × 4 번 쪽 나눔 횟수 그대로 - 9초 안에) 2초 동안 200ms 마다 11 번 재어 "
     "쪽 나눔 횟수(NexaPagePerf.runs) · 쪽 수 · 다섯 문단의 --pg-fw/fh/fy/fc 가 한 번도 바뀌지 않음 · 다시 셈한 floatStack 과 같음 · 되돌리면 처음",
     H + "const snap=()=>J({r:PF.runs,p:S.pages,v:PIDS.map(id=>V(id))});\n"
         "const watch=async()=>{const a=[]; for(let i=0;i<11;i++){ a.push(snap()); await w(200);} const A=JSON.parse(a[0]), Z=JSON.parse(a[a.length-1]); return {same:a.every(x=>x===a[0]), runs:[A.r,Z.r], pages:[A.p,Z.p], diff:a.findIndex(x=>x!==a[0])};};\n"
         "const out={}; let ok=true; for(const [k,cfg] of [['base',[]],['c3',C3],['c5b',C5B]]){ const r0=PF.runs, ap=cfg.length?await apply(cfg):true; const st=await settle(); const used=PF.runs-r0, wt=await watch(), xs=expStack(), sk=stackOk(xs); const bk=await back(cfg.length);\n"
         " out[k]={ap,st,used,wt,sk,xs:sk?undefined:xsOut(xs),bk:bk.ok}; if(!(ap&&st&&wt.same&&sk&&bk.ok)) ok=false; }\n"
         "return ok||J(out);"),
    ("⑦ 인쇄 쪽 사본(beforeprint → printSheets · rotwrap2 ⑤ 와 같은 길) - 처음 덱(r2 = ① 다 덮임 w 0)과 ③ 상태(r1 = w − A 30 · r2 = clear) 에서 r0 · r1 · r2 의 줄 수 · 줄마다 왼쪽 · 오른쪽 들여쓰기가 화면과 같음(±0.3mm) · "
     "사본 문단의 --pg-fw/fh/fy/fc 가 화면과 같음 · 사본에서도 줄 모형 통과 · afterprint 뒤 사본 걷힘 · 되돌리면 처음 개체 목록",
     H + "const prn=async(pids)=>{const M=mm(), scr={}; for(const p of pids) scr[p]={m:model(p,PE,M),v:V(p)};\n"
         " window.dispatchEvent(new Event('beforeprint')); const made=!!(await until(()=>document.querySelectorAll('#printPages > .pg-printpage').length,5000)); await w(300); document.body.classList.add('pg-shot');\n"
         " const pages=[...document.querySelectorAll('#printPages > .pg-printpage')], pr={}; let pg=-1;\n"
         " for(let k=0;k<pages.length&&pg<0;k++){ pages.forEach((x,i)=>x.classList.toggle('pg-shoton',i===k)); await w(80); const g=(id)=>{const e=pages[k].querySelector('#ed > [data-id=\"'+id+'\"]'); return e&&e.getClientRects().length?e:null;};\n"
         "  if(pids.every(p=>g(p))){ pg=k; const Mp=pages[k].getBoundingClientRect().width/S.box.w; for(const p of pids) pr[p]={m:model(p,g,Mp),v:V(p,g)}; } }\n"
         " document.body.classList.remove('pg-shot'); pages.forEach(x=>x.classList.remove('pg-shoton')); window.dispatchEvent(new Event('afterprint')); const gone=!!(await until(()=>!q('#printPages'),5000)); await settle();\n"
         " const cmp={}; let ok=made&&gone&&pg>=0; for(const p of pids){ const a=scr[p], b=pr[p]; const same=!!b&&a.m.n===b.m.n&&a.m.li.every((x,i)=>Math.abs(x-b.m.li[i])<=0.3)&&a.m.ri.every((x,i)=>Math.abs(x-b.m.ri[i])<=0.3)&&J(a.v)===J(b.v)&&a.m.ok&&b.m.ok;\n"
         "  cmp[p]={same,s:[a.m.n,a.m.li,a.m.ri,a.v],p:b&&[b.m.n,b.m.li,b.m.ri,b.m.ok,b.v,b.m.bad.slice(0,3)]}; if(!same) ok=false; } return {ok,made,gone,pg,n:pages.length,cmp};};\n"
         "const P0=await prn(['r0','r1','r2']); const ap=await apply(C3); const P3=await prn(['r0','r1','r2']); const v1=V('r1'); const bk=await back(C3.length);\n"
         "return (P0.ok&&ap&&P3.ok&&VV(v1,30,16.5,2,'')&&bk.ok)||J({P0:P0.ok?'ok':P0,ap,P3:P3.ok?'ok':P3,v1,bk});"),
    ("  (info) 처음 덱 - 문단마다 잰 위 끝(mm) · floatStack 결과(w · h · y · clear) · 문단 변수 · 쪽 수 · 줄 들여쓰기(왼쪽)",
     H + "const M=mm(); return J({base:atBase(), pages:S.pages, xs:xsOut(expStack()), li:PIDS.map(p=>[p,model(p,PE,M).li])});"),
    ("⑧ 마무리 - 실행 취소로 처음 개체 목록(되돌린 뒤 덱 = ⓪ 에서 기억한 것) · 페이지 오류(window error · unhandledrejection) 없음 · 저장 · 탭 되돌림 (콘솔 오류는 실행기가 따로 판정)",
     H + "const bk=await back(0); const errs=(window.__fsErr||[]).slice(0,8); try{ await E.save(); }catch(e){ errs.push('save: '+String(e)); } if(window.__fstab&&SD) SD.showTab(window.__fstab);\n"
         "return (bk.ok&&errs.length===0&&Array.isArray(window.__fsErr))||J({bk,errs});"),
]
doc = {"base": "http://127.0.0.1:5667", "timeout": 600, "pages": [{"url": "/studio/page.html?deck=zrotwrap", "wait": 2500, "steps": [
    dict({"name": n, "js": js}, **({"dump": True} if "(info)" in n else {})) for n, js in STEPS]}]}
OUT.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
print("ok", OUT, len(STEPS))
