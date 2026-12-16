# 미리보기를 이미지로 복사(개발 aea2e06 · 1e105a5 · 0.25.236 후보) → studio/tests/scenarios/shot_test.json
# 클립보드 = navigator.clipboard.write 를 가로채 ClipboardItem 의 image/png 를 받아 크기 · 점 색을 본다(실제 OS 클립보드는 건드리지 않음).
# 덱(시험이 PUT 으로 만듦): zshotsl(슬라이드 2장 - 둘째 장 바탕 #204080 · 빨간 사각형) · zshot(zcrlong 사본 + 머리말 · 꼬리말 · 쪽 번호 · 쪽 기준 개체) · zshotl(zshot 가로 방향)
# 페이지 내용 판정 = 서버가 찍는 것과 같은 주소(page.html?print=1&shot=<쪽>)를 같은 창 폭(쪽 폭 + 1px)의 iframe 으로 열어 화면의 그 쪽과
#   첫 글 · 머리말 · 꼬리말 · 쪽 번호 · 각주 · 개체 수를 견주고, 복사된 PNG 의 잉크 위치가 iframe 의 글 자리와 맞는지 본다
import json
from pathlib import Path

OUT = Path(__file__).resolve().parents[4] / "studio" / "tests" / "scenarios" / "shot_test.json"

# 공용: 토스트 기록 · 클립보드 가로채기 · 메뉴 열기/누르기 · PNG 점 색
HK = r"""const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s); const qa=(s)=>[...document.querySelectorAll(s)]; const J=(o)=>JSON.stringify(o);
if(!window.__shotHook){ window.__shotHook=1; window.__toasts=[]; window.__clips=[];
 const tb=q('#toast'); new MutationObserver(()=>{const t=(tb.textContent||'').trim(); if(t&&window.__toasts[window.__toasts.length-1]!==t) window.__toasts.push(t);}).observe(tb,{childList:true,subtree:true,characterData:true});
 navigator.clipboard.write=async(items)=>{ if(window.__clipDeny){ throw new DOMException('denied by test','NotAllowedError'); } const it=items[0]; const b=await it.getType('image/png'); const bm=await createImageBitmap(b); window.__clips.push({types:[...it.types],type:b.type,w:bm.width,h:bm.height,blob:b}); };
 const of=window.fetch; window.fetch=function(u,o){ if(window.__fake501&&String(u).includes('/api/clip-png')) return Promise.resolve(new Response(JSON.stringify({error:'Chrome/Edge 가 없어 그림을 만들 수 없다'}),{status:501,headers:{'Content-Type':'application/json'}})); return of.apply(this,arguments); }; }
const menu=async(el)=>{ document.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true})); await w(100); el.scrollIntoView({block:'center'}); await w(150); const r=el.getBoundingClientRect(); el.dispatchEvent(new MouseEvent('contextmenu',{bubbles:true,cancelable:true,clientX:r.left+r.width/2,clientY:r.top+r.height/2,button:2})); await w(400);
 const m=q('.menu'); return m?[...m.children].map(c=>c.tagName==='HR'?'-':(c.textContent||'').trim()):null; };
const pick=async(label)=>{ const b=[...qa('.menu button')].find(x=>(x.textContent||'').includes(label)); if(!b) return false; b.click(); return true; };
const copy=async(el,label)=>{ const n0=window.__clips.length, t0=window.__toasts.length; const items=await menu(el); if(!(await pick(label))) return {items,err:'항목 없음',toasts:[]};
 await until(()=>window.__toasts.slice(t0).some(t=>/복사했습니다|못했습니다|Copied|Could not/.test(t)),40000); await w(200);
 return {items, clip:window.__clips.length>n0?window.__clips[window.__clips.length-1]:null, toasts:window.__toasts.slice(t0)}; };
const pxs=async(blob,pts)=>{ const bm=await createImageBitmap(blob); const cv=document.createElement('canvas'); cv.width=bm.width; cv.height=bm.height; const g=cv.getContext('2d'); g.drawImage(bm,0,0); return pts.map(([x,y])=>[...g.getImageData(Math.round(x),Math.round(y),1,1).data].slice(0,3)); };
const near=(a,hex,t)=>{ const b=[1,3,5].map(i=>parseInt(hex.slice(i,i+2),16)); return a.every((v,i)=>Math.abs(v-b[i])<=(t||24)); };
const ink=async(blob)=>{ const bm=await createImageBitmap(blob); const cv=document.createElement('canvas'); cv.width=bm.width; cv.height=bm.height; const g=cv.getContext('2d'); g.drawImage(bm,0,0); const d=g.getImageData(0,0,bm.width,bm.height).data;
 let top=-1,bot=-1,left=1e9,right=-1,n=0,nonW=0; for(let y=0;y<bm.height;y++){ for(let x=0;x<bm.width;x++){ const i=(y*bm.width+x)*4; const dark=d[i]<140&&d[i+1]<140&&d[i+2]<140; if(d[i]<250||d[i+1]<250||d[i+2]<250) nonW++; if(dark){ n++; if(top<0) top=y; bot=y; if(x<left) left=x; if(x>right) right=x; } } } return {w:bm.width,h:bm.height,top,bot,left,right,dark:n,nonW}; };
"""

SETUP = r"""const put=async(id,d)=>(await fetch('/api/deck/'+id,{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)})).status;
const sl={title:'미리보기 복사',slides:[{id:'s1',elements:[{id:'e1',type:'text',x:80,y:80,w:600,h:80,text:'첫째 장'}]},{id:'s2',bg:'#204080',elements:[{id:'r1',type:'shape',shape:'rect',x:100,y:100,w:200,h:100,fill:'#E02020'},{id:'e2',type:'text',x:400,y:400,w:600,h:80,text:'둘째 장'}]}]};
const tp=await (await fetch('/api/deck/zcrlong')).json(); delete tp.version;
const pg={...tp,id:'zshot',title:'쪽 그림 복사'}; pg.page={...tp.page,header:{blocks:[{id:'hh1',type:'p',runs:[{t:'머리말 글 HDR'}]}]},footer:{blocks:[{id:'ff1',type:'p',runs:[{t:'꼬리말 글 FTR'}]}]},number:{show:true,pos:'footer-right'}};
pg.objects=[{id:'OB1',type:'shape',shape:'rect',anchor:'L12',rel:'page',x:150,y:200,w:30,h:20,fill:'#E02020',line:null}];
const pl={...pg,id:'zshotl',title:'쪽 그림 가로'}; pl.page={...pg.page,orient:'landscape'}; pl.objects=[];
const ps={...tp,id:'zshots',title:'짧은 쪽',blocks:tp.blocks.slice(0,3)}; ps.page={...tp.page}; delete ps.page.header; delete ps.page.footer; ps.objects=[];
const a=await put('zshotsl',sl), b=await put('zshot',pg), c=await put('zshotl',pl), e=await put('zshots',ps);
return (a===200&&b===200&&c===200&&e===200)||JSON.stringify({a,b,c,e});"""

TH = "const th=(i)=>q('#left .thumb[data-i=\"'+i+'\"]');\nawait until(()=>th(1)&&q('#left .thumb[data-i=\"1\"] .vp'),15000);\n"
SL = [
    ("① 슬라이드 썸네일 오른쪽 클릭 - 기존 항목 그대로 · 끝에 구분선 + '선명한 이미지로 복사(100%)' · '썸네일 이미지로 복사(보이는 크기)'",
     TH + "const it=await menu(th(1)); document.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true})); const n=it?it.length:0;\n"
     "return it&&it[n-3]==='-'&&it[n-2]==='선명한 이미지로 복사(100%)'&&it[n-1]==='썸네일 이미지로 복사(보이는 크기)'&&J(it.slice(0,n-3))===J(['슬라이드 복제','아래에 새 슬라이드','유형 바꾸기','다른 덱에서 장 가져오기','삭제','-','이 슬라이드에 요청 메모','여기서부터 발표Shift+F5'])||J(it);"),
    ("② 둘째 장 '선명한' → image/png 1280 × 720 · 사각형 가운데 빨강(#E02020) · 오른쪽 아래 바탕(#204080) · 토스트 만드는 중 → 복사했습니다(1280 × 720)",
     TH + "const r=await copy(th(1),'선명한 이미지로'); const c=r.clip; if(!c) return J(r);\n"
     "const p=await pxs(c.blob,[[200,150],[1200,650],[96,96],[640,40]]);\n"
     "return c.type==='image/png'&&c.w===1280&&c.h===720&&near(p[0],'#E02020')&&near(p[1],'#204080')&&near(p[3],'#204080')&&r.toasts[0]==='이미지를 만드는 중…'&&r.toasts.includes('이미지를 복사했습니다(1280 × 720)')||J({w:c.w,h:c.h,type:c.type,p,t:r.toasts});"),
    ("③ 둘째 장 '썸네일' → 크기 = 그 썸네일 .vp 의 보이는 크기(반올림) · 줄인 그림에서도 사각형 자리 빨강 · 바탕 파랑",
     TH + "const vr=q('#left .thumb[data-i=\"1\"] .vp').getBoundingClientRect(); const r=await copy(th(1),'썸네일 이미지로'); const c=r.clip; if(!c) return J(r);\n"
     "const k=c.w/1280, p=await pxs(c.blob,[[200*k,150*k],[1200*k,650*k]]);\n"
     "return c.w===Math.round(vr.width)&&c.h===Math.round(vr.height)&&near(p[0],'#E02020',40)&&near(p[1],'#204080',40)&&r.toasts.includes('이미지를 복사했습니다('+c.w+' × '+c.h+')')||J({w:c.w,h:c.h,vr:[vr.width,vr.height],p,t:r.toasts});"),
    ("④ 첫째 장 '선명한' → 그 장(바탕이 둘째 장의 파랑이 아님 · 사각형 자리 빨강 아님)",
     TH + "const r=await copy(th(0),'선명한 이미지로'); const c=r.clip; if(!c) return J(r); const p=await pxs(c.blob,[[200,150],[1200,650]]);\n"
     "return c.w===1280&&c.h===720&&!near(p[1],'#204080')&&!near(p[0],'#E02020')||J({w:c.w,p});"),
    ("⑤ 고친 직후 복사 - 둘째 장 사각형 채우기를 초록(#20C020)으로 바꾸고(저장 전) 바로 '선명한' → 저장된 뒤 찍혀 초록",
     TH + "const S=window.NexaStudioLink.S; const el=S.deck.slides[1].elements.find(e=>e.id==='r1'); el.fill='#20C020'; S.dirty=true;\n"
     "const r=await copy(th(1),'선명한 이미지로'); const c=r.clip; if(!c) return J(r); const p=await pxs(c.blob,[[200,150]]); const sv=await (await fetch('/api/deck/zshotsl')).json();\n"
     "return near(p[0],'#20C020')&&!S.dirty&&sv.slides[1].elements[0].fill==='#20C020'||J({p,dirty:S.dirty,saved:sv.slides[1].elements[0].fill,t:r.toasts});"),
    ("⑥ 실패 길: 클립보드 권한 거절 → '클립보드에 쓰지 못했습니다 - 권한이 거절되었습니다…'",
     TH + "window.__clipDeny=1; const r=await copy(th(1),'선명한 이미지로'); window.__clipDeny=0;\n"
     "return r.toasts.some(t=>t.startsWith('클립보드에 쓰지 못했습니다 - 권한이 거절되었습니다'))||J(r.toasts);"),
    ("⑦ 실패 길: 서버 Chrome 없음(501 흉내) → '이미지를 만들지 못했습니다 - Chrome/Edge 가 없어 그림을 만들 수 없다'",
     TH + "window.__fake501=1; const r=await copy(th(1),'선명한 이미지로'); window.__fake501=0;\n"
     "return r.toasts.includes('이미지를 만들지 못했습니다 - Chrome/Edge 가 없어 그림을 만들 수 없다')||J(r.toasts);"),
    ("  (info) PowerPoint 렌더 미리보기(#vpPng) 메뉴 - 렌더 PNG 가 있을 때만(시험 덱은 렌더 없음이 보통)",
     TH + "const S=window.NexaStudioLink.S, v=q('#vpPng'), img=q('#pngWrap img'); if(!(S.pngs&&S.pngs[S.cur])||!img) return J({render:false,vpPng:!!v}); const it=await menu(v); return J(it);"),
]

PG = r"""await until(()=>window.NexaPageEditor&&window.NexaPageEditor.S&&q('#ed > [data-id]')&&document.body.dataset.ready==='1',20000); const E=window.NexaPageEditor, S=E.S, PF=window.NexaPagePerf;
const settle=async()=>{let n=-1,k=0; for(let i=0;i<80&&k<4;i++){await w(150); if(PF.runs===n)k++; else {k=0; n=PF.runs;}}}; await settle();
const rt=(i)=>q('#railFrames .thumb[data-i="'+i+'"]'); await until(()=>rt(1)||rt(0),15000);
"""
# 한 쪽 영역(top~bot) 안의 글 조각 - 머리말(HDR) · 꼬리말(FTR) · 각주(각주 n) · 쪽 번호(숫자만) · 본문 첫 글(왼쪽 위) · 개체 수
FEAT = r"""const feat=(doc,root,top,bot,L,Rr)=>{ const rg=doc.createRange(); const tw=doc.createTreeWalker(root,NodeFilter.SHOW_TEXT); let t, first=null, best=1e18; const fn=new Set(); let hdr=false, ftr=false; const nums=[];
 while((t=tw.nextNode())){ const s=t.textContent; if(!s.trim()) continue; rg.selectNodeContents(t); const r=[...rg.getClientRects()].find(x=>x.width>0&&x.height>0); if(!r||r.top<top-1||r.bottom>bot+1||r.left<L-1||r.right>Rr+1) continue;
  if(s.includes('HDR')){hdr=true; continue;} if(s.includes('FTR')){ftr=true; continue;} const m=s.match(/각주 [0-9]+/g); if(m&&/^\s*각주/.test(s)){m.forEach(v=>fn.add(v)); continue;} if(/^\s*[0-9]+\s*$/.test(s)){nums.push(s.trim()); continue;}
  if(t.parentElement.closest('.pg-obj')) continue; const k=Math.round(r.top)*100000+Math.round(r.left); if(k<best){best=k; first={t:s.trim().slice(0,16),y:r.top-top,x:r.left};} }
 return {first, hdr, ftr, fn:[...fn].sort(), nums, obj:[...root.querySelectorAll('.pg-obj')].filter(e=>{const r=e.getBoundingClientRect(); return r.height>0&&r.top>=top-1&&r.bottom<=bot+1&&r.left>=L-1&&r.right<=Rr+1;}).length}; };
"""
PSTEP = PG + FEAT + r"""
const K=__K__; const sh=qa('.pg-sheet')[K]; if(!sh) return J({sheets:qa('.pg-sheet').length});
sh.scrollIntoView({block:'start'}); await w(300); const sr=sh.getBoundingClientRect(); const scr=feat(document,q('#paper')||document.body,sr.top,sr.bottom,sr.left,sr.right);
const ifr=document.createElement('iframe'); ifr.style.cssText='position:fixed;left:0;top:0;width:'+(Math.round(S.box.w*96/25.4)+1)+'px;height:'+(Math.round(S.box.h*96/25.4)+1)+'px;border:0;opacity:0.01;z-index:-1';
ifr.src='/studio/page.html?deck='+S.id+'&print=1&shot='+K; document.body.appendChild(ifr);
await until(()=>{try{return ifr.contentDocument&&ifr.contentDocument.body&&ifr.contentDocument.body.dataset.ready;}catch(e){return false;}},30000); await w(300);
const d=ifr.contentDocument, pp=d.querySelector('.pg-printpage.pg-shoton'); const pr=pp?pp.getBoundingClientRect():null; const shot=pp?feat(d,pp,pr.top,pr.bottom,pr.left,pr.right):null; const ready=d.body.dataset.ready; ifr.remove();
const same=()=>ready==='1'&&shot&&scr.first&&shot.first&&scr.first.t===shot.first.t&&shot.hdr===scr.hdr&&shot.ftr===scr.ftr&&J(shot.fn)===J(scr.fn)&&J(shot.nums)===J(scr.nums)&&shot.obj===scr.obj;
"""
PGS = [
    ("① 페이지 쪽 레일 오른쪽 클릭 - 기존 항목 그대로(머리 'n쪽 / N쪽' · 이 쪽으로 가기 · 쪽 설정… · 인쇄… · 쪽 미리보기 숨기기) + 구분선 + 두 항목",
     PG + "const it=await menu(rt(1)); document.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true})); const n=it?it.length:0;\n"
     "return it&&/^2쪽 \\/ \\d+쪽$/.test(it[0])&&it.includes('이 쪽으로 가기')&&it[n-4]==='쪽 미리보기 숨기기'&&it[n-3]==='-'&&it[n-2]==='선명한 이미지로 복사(100%)'&&it[n-1]==='썸네일 이미지로 복사(보이는 크기)'||J(it);"),
    ("② 둘째 쪽 '선명한' → image/png 794 × 1123(A4 세로 96dpi) · 흰 바탕 · 모서리 흼 · 글 잉크 있음 · 토스트 복사했습니다(794 × 1123)",
     PG + "const r=await copy(rt(1),'선명한 이미지로'); const c=r.clip; if(!c) return J(r); const k=await ink(c.blob); const p=await pxs(c.blob,[[10,10],[784,1113]]);\n"
     "window.__pg2=c.blob; return c.type==='image/png'&&c.w===794&&c.h===1123&&near(p[0],'#FFFFFF',3)&&near(p[1],'#FFFFFF',3)&&k.dark>2000&&r.toasts.includes('이미지를 복사했습니다(794 × 1123)')||J({w:c.w,h:c.h,k,p,t:r.toasts});"),
    ("③ 둘째 쪽 '썸네일' → 크기 = 레일 쪽 그림의 보이는 크기(가로 794 보다 작고 비율 210:297 ±1.5px)",
     PG + "const r=await copy(rt(1),'썸네일 이미지로'); const c=r.clip; if(!c) return J(r);\n"
     "return c.w<794&&Math.abs(c.h-c.w*297/210)<=1.5&&r.toasts.includes('이미지를 복사했습니다('+c.w+' × '+c.h+')')||J({w:c.w,h:c.h,rail:(()=>{const b=rt(1).getBoundingClientRect(); return [b.width,b.height];})(),t:r.toasts});"),
    ("④ 둘째 쪽 내용 = 화면의 둘째 쪽 - 서버가 찍는 주소(?print=1&shot=1)를 같은 창 폭(쪽 폭 + 1px) iframe 으로 열어: 본문 첫 글 · 머리말 · 꼬리말 · 쪽 번호 · 각주 목록 · 개체 수가 화면 둘째 쪽과 같음",
     PSTEP.replace("__K__", "1") + "return same()||J({ready,scr,shot});"),
    ("⑤ 복사된 둘째 쪽 PNG 의 잉크 = 쪽 안(첫 잉크 줄이 머리말 자리 근처 · 오른쪽 끝 잉크 < 794 · 왼쪽 여백 흼)",
     PSTEP.replace("__K__", "1") + "const k=await ink(window.__pg2||new Blob()); return k.top>=0&&k.top<80&&k.right<794&&k.left>20||J({k,first:shot&&shot.first});"),
    ("⑥ 열째 쪽(각주 · 다단 · 표가 섞인 뒤쪽)도 화면과 같음",
     PSTEP.replace("__K__", "9") + "return same()||J({ready,scr,shot});"),
    ("⑦ 쪽 기준 개체(OB1 · 빨간 사각형)가 든 쪽 - 복사 PNG 의 그 자리(x 150 · y 200mm 의 가운데)가 빨강 · 그 쪽 내용도 화면과 같음",
     PG + FEAT + "const o=[...qa('.pg-obj')].find(e=>e.dataset.id==='OB1'); if(!o) return J({obj:false}); o.scrollIntoView({block:'center'}); await w(300); const or=o.getBoundingClientRect(); const K=qa('.pg-sheet').findIndex(s=>{const r=s.getBoundingClientRect(); return or.top>=r.top&&or.top<r.bottom;});\n"
     "await until(()=>rt(K),5000); const r=await copy(rt(K),'선명한 이미지로'); const c=r.clip; if(!c) return J(r); const m=96/25.4; const p=await pxs(c.blob,[[(150+15)*m,(200+10)*m]]);\n"
     "return near(p[0],'#E02020',40)||J({K,p});"),
    ("⑧ 고친 직후 복사 - 둘째 쪽 본문 첫 문단 앞에 'EDITED' 를 넣고(저장 전) 바로 '선명한' → 저장되어 있음(서버 덱에 EDITED)",
     PG + FEAT + "const sh=qa('.pg-sheet')[1]; sh.scrollIntoView({block:'start'}); await w(300); const sr=sh.getBoundingClientRect(); const f0=feat(document,q('#paper')||document.body,sr.top,sr.bottom,sr.left,sr.right); const blk=S.deck.blocks.find(b=>b.type==='p'&&(b.runs||[]).some(x=>(x.t||'').includes(f0.first.t))); if(!blk) return J({f0});\n"
     "blk.runs[0].t='EDITED '+blk.runs[0].t; S.dirty=true; const r=await copy(rt(1),'선명한 이미지로'); const sv=await (await fetch('/api/deck/'+S.id)).json(); const sb=sv.blocks.find(b=>b.id===blk.id);\n"
     "return !!r.clip&&!S.dirty&&sb&&sb.runs[0].t.startsWith('EDITED ')||J({dirty:S.dirty,saved:sb&&sb.runs[0].t.slice(0,20),t:r.toasts});"),
    ("⑨ 약점 ①: 쪽 번호가 범위 밖(99) - 서버가 찍은 그림에 편집 화면 UI 가 들어가지 않음(흰 그림 + 까닭 한 줄 이하이거나 오류 응답)",
     PG + "const r=await fetch('/api/clip-png',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({deck:S.id,page:99,box:{x:0,y:0,w:794,h:1123},scale:1})});\n"
     "if(!r.ok||!/image\\/png/.test(r.headers.get('Content-Type')||'')) return true; const b=await NexaClip.cropPng(await r.blob(),794,1123); const k=await ink(b); return k.nonW<20000||J({status:r.status,k});"),
    ("⑩ 실패 길(페이지): 501 흉내 → '이미지를 만들지 못했습니다 - Chrome/Edge …' · 권한 거절 → '클립보드에 쓰지 못했습니다 - 권한이 거절되었습니다…'",
     PG + "window.__fake501=1; const a=await copy(rt(1),'선명한 이미지로'); window.__fake501=0; window.__clipDeny=1; const b=await copy(rt(1),'선명한 이미지로'); window.__clipDeny=0;\n"
     "return a.toasts.includes('이미지를 만들지 못했습니다 - Chrome/Edge 가 없어 그림을 만들 수 없다')&&b.toasts.some(t=>t.startsWith('클립보드에 쓰지 못했습니다 - 권한이 거절되었습니다'))||J({a:a.toasts,b:b.toasts});"),
]
PL = [
    ("⑪ 가로 방향 쪽 '선명한' → 1123 × 794", PG + "const r=await copy(rt(0),'선명한 이미지로'); const c=r.clip; return c&&c.w===1123&&c.h===794||J({c:c&&[c.w,c.h],t:r.toasts});"),
    ("⑫ 가로 방향 첫 쪽 · 셋째 쪽 내용 = 화면의 그 쪽", PSTEP.replace("__K__", "0") + "return same()||J({ready,scr,shot});"),
    ("⑫b 가로 방향 셋째 쪽", PSTEP.replace("__K__", "2") + "return same()||J({ready,scr,shot});"),
    ("  (영어로 바꿈 - 다음 페이지를 영어로 연다 · page.html 은 ?lang= 을 받지 않음)", "try{localStorage.setItem('nexa-lang','en');}catch(e){} return true;"),
]
EN = [
    ("⑬ 영어 화면(페이지) - 메뉴는 범위 제한(PG-172 - #help · #toast · .nxc-back 만 번역)이라 한국어 그대로 · 토스트는 영어 'Making…' → 'Copied the image (794 × 1123)'",
     PG + "const r=await copy(rt(1),'선명한 이미지로');\n"
     "return r.toasts.includes('Copied the image (794 × 1123)')&&/^Making/.test(r.toasts[0])||J({items:r.items,t:r.toasts});"),
]
ENS = [
    ("⑭ 영어 화면(슬라이드) - 썸네일 메뉴 두 항목 영어 · 토스트 'Copied the image (1280 × 720)' · 끝에 표시 언어를 되돌림",
     TH + "const r=await copy(th(1),'Copy as sharp image'); const n=r.items?r.items.length:0; try{localStorage.removeItem('nexa-lang');}catch(e){}\n"
     "return r.items&&r.items[n-2]==='Copy as sharp image (100%)'&&r.items[n-1]==='Copy as thumbnail image (shown size)'&&r.toasts.includes('Copied the image (1280 × 720)')&&/^Making/.test(r.toasts[0])||J({items:r.items,t:r.toasts});"),
]


# 쪽 그림 맨 아래 띠(개발 세션 보고 12-16 - 운영 doc 0쪽 맨 아래 약 10px 에 가는 가로선 · 글자 조각) - 서버가 찍은 그대로의 PNG(자르기 전)에서
# 쪽 높이 안 맨 아래 12줄이 모두 흰지 · 아니면 줄마다 [y, 흰 아닌 수, x0, x1] 와 같은 크기 iframe 의 그 자리 맨 위 요소(elementFromPoint)를 덤프
BOT = PG + r"""const K=__K__, hh=Math.round(S.box.h*96/25.4), ww=Math.round(S.box.w*96/25.4);
const r=await fetch('/api/clip-png',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({deck:S.id,page:K,box:{x:0,y:0,w:ww,h:hh},scale:1})});
if(!r.ok) return J({status:r.status});
const bm=await createImageBitmap(await r.blob()); const cv=document.createElement('canvas'); cv.width=bm.width; cv.height=bm.height; const g=cv.getContext('2d'); g.drawImage(bm,0,0);
const rows=[]; for(let y=Math.max(0,hh-30);y<bm.height;y++){ const d=g.getImageData(0,y,bm.width,1).data; let n=0,x0=-1,x1=-1; for(let x=0;x<bm.width;x++){ const i=x*4; if(d[i]<245||d[i+1]<245||d[i+2]<245){ n++; if(x0<0)x0=x; x1=x; } } if(n) rows.push([y,n,x0,x1]); }
const ifr=document.createElement('iframe'); ifr.style.cssText='position:fixed;left:0;top:0;width:'+(ww+1)+'px;height:'+(hh+1)+'px;border:0;opacity:0.01;z-index:-1';
ifr.src='/studio/page.html?deck='+S.id+'&print=1&shot='+K; document.body.appendChild(ifr);
await until(()=>{try{return ifr.contentDocument&&ifr.contentDocument.body&&ifr.contentDocument.body.dataset.ready;}catch(e){return false;}},30000); await w(300);
const d=ifr.contentDocument, hits={}; for(let y=hh-12;y<=hh;y+=2) for(let x=1;x<ww;x+=20){ const el=d.elementFromPoint(x,y); if(!el) continue; const k=el.tagName+(el.id?'#'+el.id:'')+'.'+String(el.className||'').trim().split(/\s+/).slice(0,2).join('.'); hits[k]=(hits[k]||0)+1; }
const pp=d.querySelector('.pg-printpage.pg-shoton'), pr=pp&&pp.getBoundingClientRect(), hp=d.querySelector('#printPages'), hr=hp&&hp.getBoundingClientRect(); ifr.remove();
const bad=rows.filter(x=>x[0]>=hh-12&&x[0]<hh);
return bad.length===0||J({img:[bm.width,bm.height],hh,bad,rows:rows.slice(0,40),hits,pp:pr&&[pr.top,pr.bottom,pr.height],hp:hr&&[hr.top,hr.bottom]});"""
PGS.append(("⑩b 쪽 그림 맨 아래 12줄이 흼(둘째 쪽 - 머리말 · 꼬리말 · 쪽 번호가 있는 긴 문서) - 서버가 찍은 그대로의 PNG", BOT.replace("__K__", "1")))
SHORT = [("⑩c 짧은 문서(본문 3블록 · 머리말 · 꼬리말 없음) 첫 쪽 그림 맨 아래 12줄이 흼", BOT.replace("__K__", "0"))]
# ⑪ 찍기 실패 = 서버 422 + 까닭(PG-189 · shotmark.py) - 흰 그림 200 이 아님 · 실제 헤드리스 Chrome 이 그린 표식을 서버가 읽음
SHORT.append(("⑩d 없는 쪽(page 99) · 없는 장(n 99)을 찍으면 서버가 422 + 까닭('100쪽이 없습니다(전체 N쪽)' · '99장이 없습니다(전체 2장)') · 이미지 복사 = '이미지를 만들지 못했습니다 - …' 알림 · 클립보드에 그림 없음 · 있는 쪽은 그대로 그림",
 r"""const C=window.NexaClip; const st=async(body)=>{const r=await fetch('/api/clip-png',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)}); let e=''; try{e=r.ok?'':(await r.json()).error;}catch(x){} return [r.status,e,r.headers.get('Content-Type')];};
const a=await st({deck:'zshots',page:99,box:{w:794,h:1123},scale:1}), b=await st({deck:'zshotsl',n:99,whole:true,scale:1}), c=await st({deck:'zshots',page:0,box:{w:794,h:1123},scale:1});
const say=[]; let r=null, err='';
try{ r=await C.shotCopy({full:{w:794,h:1123},shown:{width:200,height:283},say:(m)=>say.push(String(m)),make:()=>C.shotFetch({base:'',body:{deck:'zshots',page:99,box:{w:794,h:1123},scale:1},w:794,h:1123,flush:()=>true})},'full'); }catch(x){ err=String(x); }
await w(300); const ts=[...document.querySelectorAll('#toast, .toast')].map(x=>x.textContent).join(' | ');
const okA=a[0]===422&&/^100쪽이 없습니다\(전체 \d+쪽\)$/.test(a[1]), okB=b[0]===422&&b[1]==='99장이 없습니다(전체 2장)', okC=c[0]===200&&/image\/png/.test(c[2]||'');
const okT=/이미지를 만들지 못했습니다 - 100쪽이 없습니다/.test(ts+' '+say.join(' '))&&(!r||r.ok===false);
return okA&&okB&&okC&&okT||J({a,b,c,r,err,ts,say});"""))


def steps(lst):
    return [dict({"name": n, "js": HK + js}, **({"dump": True} if "(info)" in n else {})) for n, js in lst]


doc = {"base": "http://127.0.0.1:5667", "timeout": 600, "ignoreErrors": "status of 422 .*api/clip-png", "pages": [
    {"url": "/studio/#tbltest/1", "wait": 2500, "steps": [{"name": "덱 만들기 - zshotsl(슬라이드 2장) · zshot(zcrlong + 머리말 · 꼬리말 · 쪽 번호 · 쪽 기준 개체) · zshotl(가로)", "js": SETUP}]},
    {"url": "/studio/#zshotsl/1", "wait": 3000, "steps": steps(SL)},
    {"url": "/studio/page.html?deck=zshot", "wait": 3000, "steps": steps(PGS)},
    {"url": "/studio/page.html?deck=zshots", "wait": 3000, "steps": steps(SHORT)},
    {"url": "/studio/page.html?deck=zshotl", "wait": 3000, "steps": steps(PL)},
    {"url": "/studio/page.html?deck=zshot", "wait": 3000, "steps": steps(EN)},
    {"url": "/studio/#zshotsl/1", "wait": 3000, "steps": steps(ENS)},
]}
OUT.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
print("ok", OUT)
