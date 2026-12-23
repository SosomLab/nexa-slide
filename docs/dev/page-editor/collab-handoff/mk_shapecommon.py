# 슬라이드 도형 UI 공용화(0.26.14 · PG-133 ⑤ 3단계 · PG-109 · 개발 68cd26a · b46a1a6) → studio/tests/scenarios/shapecommon_test.json
# ① 넣기 패널 '기본' 도형 다섯 = 공용 NexaShape.kindList("slide") - 사각형(rect = 각진 · radius 없음) · 둥근 사각형(round = radius r-m) · 타원 · 선(새로) · 화살표
# ② 서식 줄 ↻ ▾ = NexaShape.rotItems - 머리 '회전 N°' · '회전 0/90/180/270°' · '오른쪽으로 15°' · '왼쪽으로 15°'(옛 '90°' · '+15°' · '−15°' 없음) · 여럿 고르면 요소마다 ±15
# ③ 위치 조정 ✥ ▾(한 개 · 여럿) = NexaShape.orderItems 네 항목(맨 앞으로 · 앞으로 가져오기 · 뒤로 보내기 · 맨 뒤로 + 단축키) · 실제 순서 변화 · 실행 취소
# ④ 그림 효과 고르기 = 공용 EFFECT_LIST 차례(없음 · 둥근 모서리 · 원 · 부드러운 가장자리) + 액자 · 빛 · 세기 칸 이름 '효과 세기'(옛 '원형' · '수준' 없음)
#   - 서식 줄은 select[data-f=effect] 그대로 · 속성 탭은 0.26.63 부터 그림 단추(.seg[data-k=effect] button[data-v] · 이름 = title · 값 여섯 같음)
#   - b5738a0: 속성 단추 풍선말 원 = '원 모양'(서식 줄 select 는 '원' 그대로) · 세기 단추 title '효과 세기 · 약|중|강' · aria-pressed
# ⑤ 도형 속성 · 서식 줄 칸 이름 '모양'(옛 '종류' · '도형 종류') · 목록 = kindList("slide","preset") 68종(갈래 6 - NexaShape.PRESET_CATS)
# ⑥ 페이지 개체 · 시트 도형 오른쪽 클릭 순서 항목에 단축키(span.k) · 실제 순서 변화 · 실행 취소
# ⑦ 영어(?lang=en) - ↻ ▾ 회전 항목 · 위치 조정 순서 항목 번역 · 끝에 ?lang=ko 로 되돌린다(언어는 localStorage 에 남는다)
# 덱 zshc(슬라이드) · zshcpg(페이지 - 틀은 zzcmpage) · zshcsh(시트) - 이 시나리오 전용(첫 쪽에서 PUT 으로 만든다)
import json
from pathlib import Path

OUT = Path(__file__).resolve().parents[4] / "studio" / "tests" / "scenarios" / "shapecommon_test.json"

H = r"""const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s); const qa=(s)=>[...document.querySelectorAll(s)]; const J=(o)=>JSON.stringify(o);
"""
# 메뉴 단추 이름(✓ · 아이콘 · 단축키 빼고 - 마지막 일반 span) · 단축키 · 머리 · 닫기 · 항목 누르기 (M = 메뉴 선택자)
MENU = r"""const lab=(b)=>{const s=[...b.querySelectorAll('span')].filter(x=>!x.classList.contains('k')).map(x=>x.textContent.trim()).filter(Boolean); return s.length?s[s.length-1]:b.textContent.replace(/^✓\s*/,'').trim();};
const kOf=(b)=>{const k=b.querySelector('.k'); return k?k.textContent.trim():'';};
const mBtns=()=>qa(M+' button'); const labs=()=>mBtns().map(lab); const heads=()=>qa(M+' .h').map(h=>h.textContent.trim());
const byLab=(t)=>mBtns().find(b=>lab(b)===t);
const closeM=async()=>{ if(q('.menu')){ document.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true,cancelable:true})); await w(200); qa('.menu').forEach(m=>m.remove()); } };
const ORD=[['맨 앞으로','Alt+Ctrl+]'],['앞으로 가져오기','Ctrl+]'],['뒤로 보내기','Ctrl+['],['맨 뒤로','Alt+Ctrl+[']];
const ordGot=()=>ORD.map(([t])=>{const b=byLab(t); return b?[t,kOf(b)]:null;});
const ordIdx=()=>ORD.map(([t])=>labs().indexOf(t));
const inOrder=(a)=>a.every(i=>i>=0)&&a.every((v,i)=>!i||v>a[i-1]);
"""

SETUP = r"""const put=async(id,d)=>(await fetch('/api/deck/'+id,{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)})).status;
const sl={title:'도형 UI 공용',slides:[{id:'s1',elements:[
 {id:'r1',type:'rect',x:60,y:60,w:200,h:100,fill:'surface-container'},
 {id:'r2',type:'rect',x:300,y:60,w:200,h:100,fill:'surface-container',rot:30},
 {id:'e1',type:'ellipse',x:560,y:60,w:100,h:100,fill:'surface-container'},
 {id:'sh1',type:'shape',shape:'star5',x:720,y:60,w:120,h:120,fill:'surface-container'},
 {id:'im1',type:'image',x:60,y:300,w:240,h:140,src:'assets/images/t.png'}]}]};
const tp=await (await fetch('/api/deck/zzcmpage')).json(); delete tp.version; const P=(id,x)=>({id,type:'p',runs:[{t:x}]});
const pg={...tp,id:'zshcpg',title:'도형 UI 공용 페이지',blocks:[P('p01','첫 문단'),P('p02','둘째 문단')],objects:[
 {id:'O1',type:'shape',shape:'rect',anchor:'p01',rel:'page',x:40,y:60,w:40,h:20,fill:'#ffeeaa'},
 {id:'O2',type:'shape',shape:'ellipse',anchor:'p01',rel:'page',x:100,y:60,w:30,h:20,fill:'#aaddff'}]};
const sh={title:'도형 UI 공용 시트',kind:'sheet',slides:[],sheets:[{id:'t01',name:'도형',cells:{A1:'a'},drawings:[
 {type:'shape',id:'d1',shape:'rect',at:'B3',w:120,h:60},{type:'shape',id:'d2',shape:'ellipse',at:'E3',w:80,h:60}]}]};
const a=await put('zshc',sl), b=await put('zshcpg',pg), c=await put('zshcsh',sh); return a===200&&b===200&&c===200||J({a,b,c});"""

# ---------------------------------------------------------------- 슬라이드
SL0 = H + r"""const M='#menu';
""" + MENU + r"""await until(()=>window.NexaStudioLink&&NexaStudioLink.S&&NexaStudioLink.S.deck&&NexaStudioLink.S.id==='zshc'&&q('#tab-props [data-sel="r1"]'),15000); await w(200); const S=NexaStudioLink.S;
const els=()=>S.deck.slides[S.cur].elements; const E=(id)=>els().find(e=>e.id===id); const ids=()=>els().map(e=>e.id);
const SEL=async(...xs)=>{ await closeM(); if(document.activeElement&&document.activeElement.blur) document.activeElement.blur(); q('#tab-props [data-sel="'+xs[0]+'"]').click(); await w(250); for(const id of xs.slice(1)){ q('#tab-props [data-sel="'+id+'"]').dispatchEvent(new MouseEvent('click',{bubbles:true,ctrlKey:true})); await w(250);} return S.sel===xs[0]; };
const undo=async()=>{ await closeM(); q('#undoBtn').click(); await w(400); };
const ftbOpen=async(f)=>{ await closeM(); const b=q('#ftb [data-f="'+f+'"]'); if(!b) return false; b.click(); return !!(await until(()=>q(M+' button'),3000)); };
const ROT=(id)=>+(E(id).rot||0);
"""
INS = r"""const openIns=async()=>{ await closeM(); q('#addBtn').click(); return !!(await until(()=>q(M+' .insg[data-g="기본"] .tile'),3000)); };
const insAdd=async(k)=>{ const n0=ids(); if(!await openIns()) return {err:'no panel'}; const t=q(M+' .tile[data-ins="'+k+'"]'); if(!t) return {err:'no tile '+k}; t.click(); await w(500); const nw=els().filter(e=>!n0.includes(e.id)); return {n:nw.length,e:nw[0]?JSON.parse(J(nw[0])):null}; };
"""
SL = [
    dict(name="① 넣기 패널 '기본' = 글자 · 글머리 목록 · 칩 + 도형 다섯(사각형 · 둥근 사각형 · 타원 · 선 · 화살표 - 공용 kindList 차례 · 옛 '상자' · '원' 없음)",
         js=SL0 + INS + r"""const op=await openIns(); const ts=qa(M+' .insg[data-g="기본"] .tile'); const k=ts.map(t=>t.dataset.ins), l=ts.map(t=>(t.querySelector('.lb')||t).textContent.trim()); await closeM();
const want=['text','bullets','pill','rect','round','ellipse','line','arrow'], wl=['글자','글머리 목록','칩','사각형','둥근 사각형','타원','선','화살표'];
const pre=NexaShape.kindList('slide','closed').concat(NexaShape.kindList('slide','line'));
return op&&J(k)===J(want)&&J(l)===J(wl)&&J(pre.map(x=>x[0]))===J(want.slice(3))&&!l.includes('상자')&&!l.includes('원')||J({op,k,l,pre});"""),
    dict(name="  찾기 '상자' → 기본의 사각형 · 둥근 사각형 타일이 보임(찾기 말 유지)",
         js=SL0 + INS + r"""await openIns(); const i=q(M+' .insq'); i.value='상자'; i.dispatchEvent(new Event('input',{bubbles:true})); await w(200); const vis=qa(M+' .insg[data-g="기본"] .tile').filter(t=>t.style.display!=='none').map(t=>t.dataset.ins); await closeM();
return vis.includes('rect')&&vis.includes('round')||J({vis});"""),
    dict(name="② 사각형(rect) 타일 → type rect · radius 없음(각진 - 전에는 r-m 둥근 상자) · 실행 취소",
         js=SL0 + INS + r"""const r=await insAdd('rect'); const n1=ids().length; await undo(); const n2=ids().length;
return r.n===1&&r.e&&r.e.type==='rect'&&!('radius' in r.e)&&n2===n1-1||J({r,n1,n2});"""),
    dict(name="  둥근 사각형(round) 타일 → type rect · radius r-m · 실행 취소",
         js=SL0 + INS + r"""const r=await insAdd('round'); const n1=ids().length; await undo(); const n2=ids().length;
return r.n===1&&r.e&&r.e.type==='rect'&&r.e.radius==='r-m'&&n2===n1-1||J({r,n1,n2});"""),
    dict(name="  선(line) 타일(새로) → type line · 머리 없음 · 타원 → ellipse · 화살표 → arrow head end · 실행 취소 세 번",
         js=SL0 + INS + r"""const a=await insAdd('line'); const b=await insAdd('ellipse'); const c=await insAdd('arrow'); const n1=ids().length; for(let k=0;k<3;k++) await undo(); const n2=ids().length;
return a.n===1&&a.e.type==='line'&&!a.e.head&&b.e&&b.e.type==='ellipse'&&c.e&&c.e.type==='arrow'&&c.e.head==='end'&&n2===n1-3||J({a:a.e,b:b.e&&b.e.type,c:c.e,n1,n2});"""),
    dict(name="③ r1(0°) + r2(30°) 고름 → ↻ ▾ = 머리 '회전 0°' · 회전 0/90/180/270° · 오른쪽으로 15° · 왼쪽으로 15° 차례 · 0° 에 ✓ · 옛 '90°' · '+15°' · '−15°' 없음 · 뒤집기 둘",
         js=SL0 + r"""await SEL('r1','r2'); const op=await ftbOpen('rot'); const L=labs(), hd=heads(); const on=mBtns().filter(b=>/^✓/.test(b.textContent.trim())).map(lab); await closeM();
const want=['회전 0°','회전 90°','회전 180°','회전 270°','오른쪽으로 15°','왼쪽으로 15°','좌우 뒤집기','상하 뒤집기'];
const idx=want.map(t=>L.indexOf(t)); const okOrd=idx.every(i=>i>=0)&&idx.every((v,i)=>!i||v>idx[i-1]);
return op&&hd.includes('회전 0°')&&okOrd&&J(on)===J(['회전 0°'])&&!['90°','+15°','−15°','0°'].some(t=>L.includes(t))||J({op,L,hd,on});"""),
    dict(name="  오른쪽으로 15° → 요소마다 +15(r1 0→15 · r2 30→45) · 실행 취소 한 번 → 0 · 30",
         js=SL0 + r"""await SEL('r1','r2'); await ftbOpen('rot'); const b=byLab('오른쪽으로 15°'); if(!b) return J({L:labs()}); b.click(); await w(450); const a=[ROT('r1'),ROT('r2')]; await undo();
return a[0]===15&&a[1]===45&&ROT('r1')===0&&ROT('r2')===30||J({a,end:[ROT('r1'),ROT('r2')]});"""),
    dict(name="  왼쪽으로 15° → r1 0→345 · r2 30→15(0~359 로 감음) · 실행 취소 → 0 · 30",
         js=SL0 + r"""await SEL('r1','r2'); await ftbOpen('rot'); const b=byLab('왼쪽으로 15°'); if(!b) return J({L:labs()}); b.click(); await w(450); const a=[ROT('r1'),ROT('r2')]; await undo();
return a[0]===345&&a[1]===15&&ROT('r1')===0&&ROT('r2')===30||J({a,end:[ROT('r1'),ROT('r2')]});"""),
    dict(name="  회전 90° → 둘 다 90 · 실행 취소",
         js=SL0 + r"""await SEL('r1','r2'); await ftbOpen('rot'); const b=byLab('회전 90°'); if(!b) return J({L:labs()}); b.click(); await w(450); const a=[ROT('r1'),ROT('r2')]; await undo();
return a[0]===90&&a[1]===90&&ROT('r1')===0&&ROT('r2')===30||J({a,end:[ROT('r1'),ROT('r2')]});"""),
    dict(name="④ e1 하나 → 위치 조정 ✥ ▾ = 맨 앞으로(Alt+Ctrl+]) · 앞으로 가져오기(Ctrl+]) · 뒤로 보내기(Ctrl+[) · 맨 뒤로(Alt+Ctrl+[) 차례 · 옛 '맨 앞으로 가져오기' · '맨 뒤로 보내기' 없음",
         js=SL0 + r"""await SEL('e1'); const op=await ftbOpen('pos'); const g=ordGot(), ix=ordIdx(), L=labs(); await closeM();
return op&&J(g)===J(ORD)&&inOrder(ix)&&!L.includes('맨 앞으로 가져오기')&&!L.includes('맨 뒤로 보내기')||J({op,g,ix,L});"""),
    dict(name="  e1 '맨 뒤로' → 요소 차례 맨 처음 · 실행 취소 → 원래 차례",
         js=SL0 + r"""await SEL('e1'); const i0=ids(); await ftbOpen('pos'); const b=byLab('맨 뒤로'); if(!b) return J({L:labs()}); b.click(); await w(450); const a=ids(); await undo();
return a[0]==='e1'&&J(a.filter(x=>x!=='e1'))===J(i0.filter(x=>x!=='e1'))&&J(ids())===J(i0)||J({i0,a,end:ids()});"""),
    dict(name="  e1 '앞으로 가져오기' → 한 칸 뒤(sh1 다음) · 실행 취소",
         js=SL0 + r"""await SEL('e1'); const i0=ids(); const p=i0.indexOf('e1'); await ftbOpen('pos'); const b=byLab('앞으로 가져오기'); if(!b) return J({L:labs()}); b.click(); await w(450); const a=ids(); await undo();
return a.indexOf('e1')===p+1&&J(ids())===J(i0)||J({i0,a,end:ids()});"""),
    dict(name="⑤ r1 + r2 여럿 → 위치 조정 ✥ ▾ 에도 같은 네 항목 · 단축키 · 차례(전에는 맨 앞 · 맨 뒤 둘뿐) · '맨 앞으로' → 끝 둘 = r1 · r2(서로 차례 유지) · 실행 취소",
         js=SL0 + r"""await SEL('r1','r2'); const i0=ids(); const op=await ftbOpen('pos'); const g=ordGot(), ix=ordIdx(), L=labs(); const b=byLab('맨 앞으로'); if(!b) return J({op,L}); b.click(); await w(450); const a=ids(); await undo();
return op&&J(g)===J(ORD)&&inOrder(ix)&&!L.includes('맨 앞으로 가져오기')&&J(a.slice(-2))===J(['r1','r2'])&&J(ids())===J(i0)||J({op,g,ix,L,a,end:ids()});"""),
    dict(name="⑥ 그림 im1 → 서식 줄 효과 고르기 · 속성 효과 그림 단추(.seg[data-k=effect] button[data-v] · 이름 = title - 0.26.63 공용 effectRow) = 없음 · 둥근 모서리 · 원(속성 단추 풍선말은 '원 모양' - b5738a0) · 부드러운 가장자리 · 액자 · 빛 차례(공용 EFFECT_LIST 앞 넷 · 옛 '원형' 없음)",
         js=SL0 + r"""await SEL('im1'); const f=await until(()=>q('#ftb select[data-f="effect"]'),4000), p=await until(()=>q('#tab-props .seg[data-k="effect"] button[data-v]'),4000);
const o=(s)=>s?[...s.options].map(x=>[x.value,x.textContent.trim()]):null; const fo=o(f), po=p?qa('#tab-props .seg[data-k="effect"] button[data-v]').map(b=>[b.dataset.v,b.title]):null;
const want=[['','없음'],['round','둥근 모서리'],['circle','원'],['softEdge','부드러운 가장자리'],['frame','액자(흰 테두리·그림자)'],['glow','빛(글로우)']];
const pre=NexaShape.EFFECT_LIST.map(x=>[x[0],x[1]]);
const wantP=want.map(([v,l])=>[v,v==='circle'?'원 모양':l]);
return J(fo)===J(want)&&J(po)===J(wantP)&&J(pre)===J(want.slice(0,4))&&!J(fo).includes('원형')||J({fo,po,pre});"""),
    dict(name="  서식 줄 효과 '둥근 모서리' → 속성에 세기 칸 = 이름 '효과 세기'(옛 '수준' 없음) · 약 · 중 · 강 · 풍선말 '효과 세기 · 약|중|강' · 켜짐 중(.on + aria-pressed) · 실행 취소 → 효과 없음",
         js=SL0 + r"""await SEL('im1'); const s=await until(()=>q('#ftb select[data-f="effect"]'),4000); s.value='round'; s.dispatchEvent(new Event('change',{bubbles:true}));
const g=await until(()=>q('#tab-props .seg[data-k="effectLevel"]'),4000); const lb=g&&g.previousElementSibling&&g.previousElementSibling.textContent.trim(); const bs=g?[...g.querySelectorAll('button')].map(b=>b.textContent.trim()):null;
const bt=g?[...g.querySelectorAll('button')].map(b=>b.title):null, bp=g?[...g.querySelectorAll('button')].map(b=>b.getAttribute('aria-pressed')+(b.classList.contains('on')?'+on':'')):null;
const old=qa('#tab-props label').some(l=>l.textContent.trim()==='수준'); const ef=E('im1').effect; await undo();
return ef==='round'&&lb==='효과 세기'&&J(bs)===J(['약','중','강'])&&J(bt)===J(['효과 세기 · 약','효과 세기 · 중','효과 세기 · 강'])&&J(bp)===J(['false','true+on','false'])&&!old&&!E('im1').effect||J({ef,lb,bs,bt,bp,old,end:E('im1').effect});"""),
    dict(name="⑦ 도형 sh1 → 속성 '도형' 절 칸 이름 '모양'(옛 '종류') · 서식 줄 고르기 title '모양'(옛 '도형 종류') · 목록 = kindList('slide','preset') 68종(갈래 6) 값 · 이름 · 차례",
         js=SL0 + r"""await SEL('sh1'); const p=await until(()=>q('#tab-props select[data-k="shape"]'),4000), f=await until(()=>q('#ftb select[data-f="shape"]'),4000);
const lb=p&&p.previousElementSibling&&p.previousElementSibling.textContent.trim(); const ft=f&&f.title; const o=(s)=>s?[...s.options].map(x=>[x.value,x.textContent.trim()]):null;
const want=NexaShape.kindList('slide','preset'); const po=o(p), fo=o(f);
return lb==='모양'&&ft==='모양'&&want.length===68&&NexaShape.PRESET_CATS.length===6&&J(po)===J(want)&&J(fo)===J(want)&&p.value==='star5'||J({lb,ft,n:want.length,cats:NexaShape.PRESET_CATS.length,po:po&&po.slice(0,3),fo:fo&&fo.slice(0,3),v:p&&p.value});"""),
    dict(name="  (정리) 슬라이드 덱 저장 끝 · 메뉴 닫힘",
         js=SL0 + r"""await closeM(); const ok=await until(()=>!S.dirty&&!S.saving,10000); return !!ok||J({dirty:S.dirty,saving:S.saving});"""),
]

# ---------------------------------------------------------------- 페이지 개체 오른쪽 클릭
PG0 = H + r"""const M='.menu';
""" + MENU + r"""await until(()=>window.NexaPageEditor&&NexaPageEditor.S&&NexaPageEditor.S.deck&&q('.pg-obj[data-id="O1"]'),20000); await w(400); const S=NexaPageEditor.S;
const oids=()=>(S.deck.objects||[]).map(o=>o.id);
const rmenu=async(id)=>{ await closeM(); const el=q('.pg-obj[data-id="'+id+'"]'); el.scrollIntoView({block:'center'}); await w(200); const r=el.getBoundingClientRect(); el.dispatchEvent(new MouseEvent('contextmenu',{bubbles:true,cancelable:true,button:2,clientX:r.left+r.width/2,clientY:r.top+r.height/2})); return !!(await until(()=>q(M+' button'),3000)); };
"""
PG = [
    dict(name="⑧ 페이지 개체 O1 오른쪽 클릭 → 순서 네 항목에 단축키(Alt+Ctrl+] · Ctrl+] · Ctrl+[ · Alt+Ctrl+[) · 차례",
         js=PG0 + r"""const op=await rmenu('O1'); const g=ordGot(), ix=ordIdx(), L=labs(); await closeM();
return op&&J(g)===J(ORD)&&inOrder(ix)||J({op,g,ix,L});"""),
    dict(name="  O1 '맨 앞으로' → objects 차례 O2 · O1 · 실행 취소 → O1 · O2",
         js=PG0 + r"""const i0=oids(); await rmenu('O1'); const b=byLab('맨 앞으로'); if(!b) return J({L:labs()}); b.click(); await w(500); const a=oids(); NexaPageEditor.undo(); await w(500);
return J(i0)===J(['O1','O2'])&&J(a)===J(['O2','O1'])&&J(oids())===J(i0)||J({i0,a,end:oids()});"""),
    dict(name="  (정리) 페이지 저장 끝", js=PG0 + r"""await closeM(); const ok=await until(()=>!S.dirty,10000); return !!ok||J({dirty:S.dirty});"""),
]

# ---------------------------------------------------------------- 시트 도형 오른쪽 클릭
SH0 = H + r"""const M='.menu';
""" + MENU + r"""const N=window.NexaSheet; await until(()=>window.NexaSheet&&NexaSheet.S&&NexaSheet.S.deck&&q('#draws .drw[data-did="d1"]'),15000); await w(300); const S=NexaSheet.S;
const dids=()=>(NexaSheet.x.sheet().drawings||[]).map(d=>d.id);
const rmenu=async(id)=>{ await closeM(); const el=q('#draws .drw[data-did="'+id+'"]'); const r=el.getBoundingClientRect(); const o={bubbles:true,cancelable:true,button:2,clientX:r.left+r.width/2,clientY:r.top+r.height/2};
 el.dispatchEvent(new MouseEvent('mousedown',o)); el.dispatchEvent(new MouseEvent('contextmenu',o)); return !!(await until(()=>q(M+' button'),3000)); };
"""
SH = [
    dict(name="⑨ 시트 도형 d1 오른쪽 클릭 → d1 고름 · 순서 네 항목에 단축키 · 차례",
         js=SH0 + r"""const op=await rmenu('d1'); const sel=S.drawSel?[...S.drawSel]:[]; const g=ordGot(), ix=ordIdx(), L=labs(); await closeM();
return op&&J(sel)===J(['d1'])&&J(g)===J(ORD)&&inOrder(ix)||J({op,sel,g,ix,L});"""),
    dict(name="  d1 '맨 앞으로' → drawings 차례 d2 · d1 · 실행 취소 → d1 · d2",
         js=SH0 + r"""const i0=dids(); await rmenu('d1'); const b=byLab('맨 앞으로'); if(!b) return J({L:labs()}); b.click(); await w(500); const a=dids(); await closeM(); q('#undoBtn').click(); await w(500);
return J(i0)===J(['d1','d2'])&&J(a)===J(['d2','d1'])&&J(dids())===J(i0)||J({i0,a,end:dids()});"""),
    dict(name="  (정리) 시트 저장 끝", js=SH0 + r"""await closeM(); const ok=await until(()=>!S.dirty,10000); return !!ok||J({dirty:S.dirty});"""),
]

# ---------------------------------------------------------------- 영어 화면 - 회전 · 순서 항목 번역
HG = r"""const hg=(s)=>/[가-힣]/.test(s||'');
"""
EN = [
    dict(name="⑩ 영어 - r1 ↻ ▾ = 머리 'Rotate 0°' · Rotate 90° · Rotate right 15° · Rotate left 15° · 메뉴 글에 한글 없음",
         js=SL0 + HG + r"""await SEL('r1'); const op=await ftbOpen('rot'); await w(400); const L=labs(), hd=heads(); await closeM();
return op&&hd.includes('Rotate 0°')&&['Rotate 0°','Rotate 90°','Rotate 180°','Rotate 270°','Rotate right 15°','Rotate left 15°'].every(t=>L.includes(t))&&!L.concat(hd).some(hg)||J({op,L,hd});"""),
    dict(name="  영어 - r1 위치 조정 ✥ ▾ 순서 = Bring to front · Bring forward · Send backward · Send to back(단축키 그대로)",
         js=SL0 + HG + r"""await SEL('r1'); const op=await ftbOpen('pos'); await w(400); const want=[['Bring to front','Alt+Ctrl+]'],['Bring forward','Ctrl+]'],['Send backward','Ctrl+['],['Send to back','Alt+Ctrl+[']];
const g=want.map(([t])=>{const b=byLab(t); return b?[t,kOf(b)]:null;}); const L=labs(); await closeM();
return op&&J(g)===J(want)&&!L.some(t=>/맨 앞|맨 뒤|가져오기|보내기/.test(t))||J({op,g,L});"""),
]
BACK = [dict(name="  (정리) 언어 되돌림 ?lang=ko → 한글 화면", js=H + "await w(1500); return document.documentElement.lang!=='en'&&/[가-힣]/.test(document.body.innerText.slice(0,4000))||J({lang:document.documentElement.lang});")]

doc = {"base": "http://127.0.0.1:5667", "timeout": 600, "pages": [
    {"url": "/studio/#tbltest/1", "wait": 2500, "steps": [{"name": "덱 만들기 - zshc(r1 · r2 rot 30 · e1 · sh1 별 · im1 그림) · zshcpg(개체 O1 · O2) · zshcsh(도형 d1 · d2)", "js": SETUP}]},
    {"url": "/studio/#zshc/1", "wait": 3000, "steps": SL},
    {"url": "/studio/page.html?deck=zshcpg", "wait": 3000, "steps": PG},
    {"url": "/studio/sheet.html?deck=zshcsh", "wait": 3000, "steps": SH},
    {"url": "/studio/?lang=en#zshc/1", "wait": 3000, "steps": EN},
    {"url": "/studio/?lang=ko#zshc/1", "wait": 3000, "steps": BACK},
]}
OUT.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
print("ok", OUT, sum(len(p["steps"]) for p in doc["pages"]))
