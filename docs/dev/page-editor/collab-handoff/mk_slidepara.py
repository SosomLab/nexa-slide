# 슬라이드 문단 서식 · 배경 · 글자 단위 크기(개발 feat/slide-para 204bfb2 · 9f9dbcd · 4f439c2) → studio/tests/scenarios/slidepara_test.json
#   ① 글 상자 - 서식 줄 ☰ 양쪽 · ↕ 메뉴 문단 앞/뒤 12 · 속성 왼쪽 24 · 첫 줄 -24(내어쓰기)
#   ② 글머리 - 앞 공백 0/2/4/6/8칸 = 5단계(sub 중첩) · 기호 ● – ● – » · 글 시작 28·48·72·96·120 · 번호 1. + 시작 5 → 5. · 캔버스 두 번 눌러 편집 왕복
#   ③ 슬라이드 속성 배경 - 단색 → 그라데이션(각도 45) → 그림(올리기 · cover) · 캔버스 · 썸네일 / 미리 넣은 그라데이션 · 단색+투명도
#   ④ 글 편집 중 일부 글자 크기 32pt(목록 · 숫자+Enter · ▲) → 편집 이어짐 · 그 글자만 · 저장 [[sz:42.67|…]] · 표 칸 편집도
#   ⑤ PPTX(POST /api/export → zip 풀기) - algn=just · spcBef/spcAft · marL/indent · startAt · buChar · p:bg(blip · grad · solid+alpha) · run sz
#   ⑥ 정리 - zslidepara 지우기 · /api/decks 목록에 없음
# 기대값은 render.js(node) · export_pptx.export(python)를 서버 없이 직접 불러 실측한 값(2026-12-21 · 4f439c2 · ①b 는 d5c0fa3 첫 문단 앞 간격 0 에 맞춤).
# 요소 고르기 · 편집 시작은 합성 이벤트(pointerdown · dblclick - clip224 의 down 과 같은 방식). 발표 · 인쇄 화면은 빼었다(모두 renderSlide - slide_para_check.js 가 맡음).
import json
from pathlib import Path

OUT = Path(__file__).resolve().parents[4] / "studio" / "tests" / "scenarios" / "slidepara_test.json"
DECK = "zslidepara"

LINES = "첫째\n  둘째\n    셋째\n      넷째\n        다섯째\n여섯째"
ITEMS = [{"text": "첫째", "sub": [{"text": "둘째", "sub": [{"text": "셋째", "sub": [{"text": "넷째", "sub": ["다섯째"]}]}]}]}, "여섯째"]
ZTXT = "가나다라마"
ZWANT = "가[[sz:42.67|나다]]라마"
CWANT = "칸[[sz:42.67|글]]"

deck = {"title": "문단 서식 시험", "slides": [
    {"id": "s1", "elements": [{"id": "t1", "type": "text", "x": 60, "y": 60, "w": 600, "h": 300, "text": "첫 문단 글\n둘째 문단 글", "size": 24}]},
    {"id": "s2", "elements": [{"id": "b1", "type": "bullets", "x": 60, "y": 60, "w": 700, "h": 500, "size": 20, "items": ["처음"]}]},
    {"id": "s3", "elements": []},
    {"id": "s4", "bg": {"gradient": {"angle": 45, "stops": ["#123456", "#FF0000"]}}, "elements": []},
    {"id": "s5", "bg": {"color": "#123456", "alpha": 0.5}, "elements": []},
    {"id": "s6", "elements": [
        {"id": "z1", "type": "text", "x": 60, "y": 40, "w": 700, "h": 90, "text": ZTXT, "size": 40},
        {"id": "z2", "type": "text", "x": 60, "y": 160, "w": 700, "h": 90, "text": ZTXT, "size": 40},
        {"id": "z3", "type": "text", "x": 60, "y": 280, "w": 700, "h": 90, "text": ZTXT, "size": 40},
        {"id": "tb", "type": "table-obj", "x": 60, "y": 440, "w": 500, "h": 120, "cols": [{"w": 1}, {"w": 1}],
         "style": {"gridLines": True, "header": False}, "rows": [{"cells": ["칸글", "b"]}, {"cells": ["c", "d"]}]}]},
]}

SETUP = ("const put=async(id,d)=>(await fetch('/api/deck/'+id,{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)})).status;\n"
         "const a=await put('" + DECK + "'," + json.dumps(deck, ensure_ascii=False) + "); return a===200||JSON.stringify({a});")

H = r"""const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s); const qa=(s)=>[...document.querySelectorAll(s)]; const J=(o)=>JSON.stringify(o);
const KD=(key,o,t)=>{const ev=new KeyboardEvent('keydown',{key,bubbles:true,cancelable:true,...(o||{})});(t||document).dispatchEvent(ev);return ev;};
await until(()=>window.NexaStudioLink&&window.NexaStudioLink.S&&window.NexaStudioLink.S.deck,15000);
const S=window.NexaStudioLink.S; await until(()=>S.id==='__DECK__'&&S.deck&&S.deck.slides,10000);
if(S.id!=='__DECK__'){location.hash='#__DECK__/1';await until(()=>S.id==='__DECK__',10000);}
const goS=async(n)=>{if(S.cur!==n-1){location.hash='#__DECK__/'+n;await until(()=>S.cur===n-1,8000);await w(400);}};
const SL=()=>S.deck.slides[S.cur]; const els=()=>SL().elements||[]; const EL=(id)=>els().find(e=>e.id===id);
const E=(id)=>q('#host .rs-el[data-id="'+id+'"]');
const down=async(id)=>{const el=E(id),r=el.getBoundingClientRect();el.dispatchEvent(new PointerEvent('pointerdown',{bubbles:true,cancelable:true,button:0,clientX:r.left+6,clientY:r.top+6}));window.dispatchEvent(new PointerEvent('pointerup',{bubbles:true}));await w(300);};
const dbl=async(node)=>{const r=node.getBoundingClientRect();node.dispatchEvent(new MouseEvent('dblclick',{bubbles:true,cancelable:true,button:0,clientX:r.left+r.width/2,clientY:r.top+r.height/2}));await w(300);};
const esc=async()=>{if(S.editing&&S.editing.ed){KD('Escape',{},S.editing.ed);await w(200);} if(document.activeElement&&/^(INPUT|TEXTAREA|SELECT)$/.test(document.activeElement.tagName))document.activeElement.blur();if(S.mode!=='edit'){KD('e');await w(150);}KD('Escape');await w(150);KD('Escape');await w(150);};
const PS=(id)=>qa('#host .rs-el[data-id="'+id+'"] .rs-p');
const prop=async(k,v)=>{const i=q('#tab-props [data-k="'+k+'"]'); if(!i) return false; i.value=String(v); i.dispatchEvent(new Event('change',{bubbles:true})); await w(400); return true;};
const near=(a,b)=>a!=null&&Math.abs(a-b)<0.06;
const glyphs=(id)=>{const h=E(id).innerHTML; return [...h.matchAll(/class="rs-bu"[^>]*>([^<]*)</g)].map(m=>m[1]);};
const pads=(id)=>{const h=E(id).innerHTML; return [...h.matchAll(/class="rs-p" style="[^"]*padding-left:([\d.]+)px/g)].map(m=>+m[1]);};
const hostBg=()=>{const s=q('#host .rs-slide'); return s?s.getAttribute('style')||'':'';};
const thumbBg=(i)=>{const s=q('#left .thumb[data-i="'+i+'"] .rs-slide'); const h2=(n)=>(+n).toString(16).padStart(2,'0').toUpperCase(); return s?(s.getAttribute('style')||'').replace(/rgb\((\d+), (\d+), (\d+)\)/g,(m,r,g,b)=>'#'+h2(r)+h2(g)+h2(b)).replace(/rgba\([^)]*\)/g,m=>m.replace(/ /g,'')).replace(/background: /g,'background:'):'';};
""".replace("__DECK__", DECK)

# 글 편집(④) 도우미 - 편집 시작 · 범위 고르기(nexa-text select) · 크기 칸 · 커진 글자 · 편집 이어짐 · 끝내기
ED = r"""const startTxt=async(node)=>{await esc(); await dbl(node); await until(()=>S.editing&&S.editing.rich,3000); await w(250); return S.editing;};
const selRange=async(a,f)=>{const R=S.editing.rich, b=R.blocks[0].id; R.ed.select({id:b,off:a},{id:b,off:f}); document.dispatchEvent(new Event('selectionchange')); await w(300);};
const szBox=()=>{const s=q('select[data-f="rsize"]'); return s&&s.closest('.nx-size');};
const bigTxt=()=>S.editing?[...S.editing.ed.querySelectorAll('span')].filter(x=>near(parseFloat(getComputedStyle(x).fontSize),42.67)&&!x.querySelector('span')).map(x=>x.textContent).join(''):null;
const live=(id)=>!!S.editing&&!!S.editing.el&&S.editing.el.id===id&&document.activeElement===S.editing.ed;
const finish=async()=>{const ed=S.editing&&S.editing.ed; if(ed) KD('Escape',{},ed); await until(()=>!S.editing,3000); await w(400);};
const viewSt=(id,t)=>{const sp=[...E(id).querySelectorAll('span')].find(x=>x.textContent===t); return sp?(sp.getAttribute('style')||''):null;};
const typeIn=async(v)=>{const i=szBox().querySelector('.nx-size-in'); i.focus(); await w(150); i.value=String(v); i.dispatchEvent(new Event('input',{bubbles:true})); KD('Enter',{},i); await w(500);};
const cellV=(c)=>c&&typeof c==='object'?c.v:c;
"""

P1 = [
    ("①a 글 상자 t1 고르고 서식 줄 정렬 ☰ 양쪽([data-f=align][data-v=justify]) → 덱 align 'justify' · 화면 두 문단(.rs-p) 모두 text-align justify",
     "await goS(1); await esc(); await down('t1'); if(S.sel!=='t1') return J({sel:S.sel});\n"
     "const b=q('#ftb [data-f=\"align\"][data-v=\"justify\"]'); if(!b) return J({no:'justify',have:qa('#ftb [data-f=\"align\"]').map(x=>x.dataset.v)}); b.click(); await w(500);\n"
     "const ps=PS('t1'), ta=ps.map(p=>getComputedStyle(p).textAlign); return EL('t1').align==='justify'&&ps.length===2&&ta.every(x=>x==='justify')||J({align:EL('t1').align,ta});"),
    ("①b 서식 줄 ↕ ▾ 메뉴 - 머리 '문단 앞 간격 px (지금 0)' · '문단 뒤 간격 px (지금 0)' → 앞 12 · (다시 열어 '지금 12') 뒤 12 → 덱 spaceBefore 12 · spaceAfter 12 · 화면 margin-bottom 12px 둘 · margin-top 은 둘째 문단만 12px(첫 문단 0 - d5c0fa3 PowerPoint 는 글 상자 첫 문단의 spcBef 를 그리지 않는다 · 첫 줄 위치 그대로) · 두 문단 사이 24px(뒤 12 + 앞 12 - flex 라 겹치지 않음)",
     "await goS(1); if(S.sel!=='t1') await down('t1'); const y0=PS('t1')[0].getBoundingClientRect().top; const open=async()=>{const b=q('#ftb [data-f=\"spacing\"]'); if(!b) return null; b.click(); await w(350); return q('.menu');};\n"
     "let m=await open(); if(!m) return 'no spacing menu'; const hs=[...m.querySelectorAll('.h')].map(x=>x.textContent.trim()); const b1=[...m.querySelectorAll('[data-pg=\"12\"]')]; if(b1.length!==2){ await esc(); return J({hs,n:b1.length}); } b1[0].click(); await w(450);\n"
     "m=await open(); const hs2=m?[...m.querySelectorAll('.h')].map(x=>x.textContent.trim()):[]; const b2=m?[...m.querySelectorAll('[data-pg=\"12\"]')]:[]; if(b2.length!==2) return J({hs2,n:b2.length}); b2[1].click(); await w(500);\n"
     "const e=EL('t1'), ps=PS('t1'), cs=ps.map(p=>getComputedStyle(p)), sc=E('t1').getBoundingClientRect().width/600, r0=ps[0].getBoundingClientRect(), r1=ps[1].getBoundingClientRect(), gap=Math.round((r1.top-r0.bottom)/sc*100)/100, dy=Math.round((r0.top-y0)/sc*100)/100;\n"
     "return hs.includes('문단 앞 간격 px (지금 0)')&&hs.includes('문단 뒤 간격 px (지금 0)')&&hs2.includes('문단 앞 간격 px (지금 12)')&&e.spaceBefore===12&&e.spaceAfter===12&&J(cs.map(c=>[c.marginTop,c.marginBottom]))===J([['0px','12px'],['12px','12px']])&&Math.abs(gap-24)<0.6&&Math.abs(dy)<0.6||J({hs,hs2,sb:e.spaceBefore,sa:e.spaceAfter,m:cs.map(c=>[c.marginTop,c.marginBottom]),gap,dy});"),
    ("①c 속성 칸 왼쪽 들여쓰기 24 · 첫 줄 -24(내어쓰기) → 덱 indentLeft 24 · indentFirst -24 · 화면 padding-left 24px · text-indent -24px · 속성 정렬 '☰ 양쪽' 켜짐 · 문단 앞 간격 칸 12",
     "await goS(1); if(S.sel!=='t1') await down('t1'); const a=await prop('indentLeft',24), b=await prop('indentFirst',-24); if(!a||!b) return J({indentLeft:a,indentFirst:b});\n"
     "const e=EL('t1'), cs=PS('t1').map(p=>getComputedStyle(p)), sg=q('#tab-props .seg[data-k=\"align\"] button[data-v=\"justify\"]'), sb=q('#tab-props [data-k=\"spaceBefore\"]');\n"
     "return e.indentLeft===24&&e.indentFirst===-24&&cs.length===2&&cs.every(c=>c.paddingLeft==='24px'&&c.textIndent==='-24px')&&!!sg&&sg.classList.contains('on')&&/양쪽/.test(sg.textContent)&&!!sb&&sb.value==='12'||J({il:e.indentLeft,if:e.indentFirst,cs:cs.map(c=>[c.paddingLeft,c.textIndent]),sg:sg&&[sg.className,sg.textContent],sb:sb&&sb.value});"),
    ("②a 글머리 b1 속성 글 칸에 앞 공백 0/2/4/6/8/0칸 여섯 줄 → 덱 sub 4번 중첩(5단계) · 화면 기호 ● – ● – » ● · 글 시작 28·48·72·96·120·28px",
     "await goS(2); await esc(); await down('b1'); if(S.sel!=='b1') return J({sel:S.sel}); const ta=q('#tab-props textarea[data-bul]'); if(!ta) return 'no bul textarea';\n"
     "ta.value=__LINES__; ta.dispatchEvent(new Event('change',{bubbles:true})); await w(500); const it=J(EL('b1').items), g=glyphs('b1'), p=pads('b1');\n"
     "return it===J(__ITEMS__)&&J(g)===J(['●','–','●','–','»','●'])&&J(p)===J([28,48,72,96,120,28])||J({it,g,p});"),
    ("②b 속성 글머리 종류 항목 '1.' + 시작 번호 5 → 덱 marker '1.' · start 5 · 화면 기호 5. – ● – » 6. · 글 시작 그대로(28·48·72·96·120·28)",
     "await goS(2); if(S.sel!=='b1') await down('b1'); const mb=q('#tab-props .seg[data-k=\"marker\"] button[data-v=\"1.\"]'); if(!mb) return 'no marker seg'; mb.click(); await w(450); const ok=await prop('start',5); if(!ok) return 'no start field';\n"
     "const e=EL('b1'), g=glyphs('b1'), p=pads('b1'); return e.marker==='1.'&&e.start===5&&J(g)===J(['5.','–','●','–','»','6.'])&&J(p)===J([28,48,72,96,120,28])||J({mk:e.marker,st:e.start,g,p});"),
    ("②c 캔버스에서 b1 두 번 눌러 편집 → 편집 글 = 원래 공백(0/2/4/6/8/0칸) 그대로 · 고치지 않고 Esc → 덱 items 그대로(들여쓰기 왕복)",
     "await goS(2); await esc(); const it0=J(EL('b1').items); await dbl(E('b1')); await until(()=>S.editing,3000); if(!S.editing) return 'no edit'; const t=S.editing.ed.textContent;\n"
     "KD('Escape',{},S.editing.ed); await until(()=>!S.editing,3000); await w(300); const it1=J(EL('b1').items); return t===__LINES__&&it1===it0||J({t,it0,it1});"),
    ("③a 슬라이드 3 속성 배경 - 종류 단추(단색 켜짐) · 색 목록에 #123456 → 덱 bg '#123456' · 캔버스 · 썸네일 background:#123456",
     "await goS(3); await esc(); await until(()=>q('#tab-props [data-bgkind]'),3000); const k0=qa('#tab-props [data-bgkind]').map(b=>b.dataset.bgkind+(b.classList.contains('on')?'*':''));\n"
     "const sel=q('#tab-props select[data-slide=\"bg\"]'); if(!sel) return J({no:'bg select',k0}); if(![...sel.options].some(o=>o.value==='#123456')){const o=document.createElement('option'); o.value='#123456'; o.textContent='#123456'; sel.appendChild(o);} sel.value='#123456'; sel.dispatchEvent(new Event('change',{bubbles:true})); await w(500);\n"
     "await until(()=>thumbBg(2).includes('background:#123456'),3000); const bg=SL().bg, hb=hostBg(), tb=thumbBg(2); return J(k0)===J(['solid*','gradient','image'])&&bg==='#123456'&&hb.includes('background:#123456')&&tb.includes('background:#123456')||J({k0,bg,hb,tb});"),
    ("③b 배경 '그라데이션' 단추 → 덱 {gradient:{angle:90, stops:['#123456','primary']}} · 각도 칸 45 → angle 45 · 캔버스 · 썸네일 linear-gradient(135deg, #123456 0%, primary 100%) · 시작 색 칸 #123456",
     "await goS(3); const b=q('#tab-props [data-bgkind=\"gradient\"]'); if(!b) return 'no gradient kind'; b.click(); await w(500); const g0=J(SL().bg);\n"
     "const a=q('#tab-props input[data-slide=\"bgAng\"]'); if(!a) return J({no:'bgAng',g0}); a.value='45'; a.dispatchEvent(new Event('change',{bubbles:true})); await w(500);\n"
     "const want='linear-gradient(135deg, #123456 0%, '+Render.color('primary')+' 100%)'; await until(()=>thumbBg(2).includes(want),3000); const g1=J(SL().bg), hb=hostBg(), tb=thumbBg(2), c0=q('#tab-props select[data-slide=\"bgG0\"]'), on=q('#tab-props [data-bgkind=\"gradient\"]');\n"
     "return g0===J({gradient:{angle:90,stops:['#123456','primary']}})&&g1===J({gradient:{angle:45,stops:['#123456','primary']}})&&hb.includes(want)&&tb.includes(want)&&!!c0&&c0.value==='#123456'&&!!on&&on.classList.contains('on')||J({g0,g1,want,hb,tb,c0:c0&&c0.value});"),
    ("③c 배경 '그림' 단추 → 파일 고르기(#imgFile - 창은 막고 시험 안에서 만든 64×16 PNG 를 넣음) → POST /api/image → 덱 bg {image:'assets/images/….png'} · 캔버스 · 썸네일 url(…그 경로) center / cover · 경로 칸 = 그 경로 · 그림 단추 켜짐",
     "await goS(3); const f=q('#imgFile'); if(!f) return 'no #imgFile'; f.click=()=>{window.__fc=(window.__fc||0)+1;}; const b=q('#tab-props [data-bgkind=\"image\"]'); if(!b){ delete f.click; return 'no image kind'; } b.click(); await w(300);\n"
     "const c=document.createElement('canvas'); c.width=64; c.height=16; const g=c.getContext('2d'); g.fillStyle='#3d55cc'; g.fillRect(0,0,64,16); const blob=await new Promise(r=>c.toBlob(r,'image/png'));\n"
     "const dt=new DataTransfer(); dt.items.add(new File([blob],'zslidepara-bg.png',{type:'image/png'})); f.files=dt.files; const p=f.onchange&&f.onchange(); if(p&&p.then) await p; delete f.click;\n"
     "await until(()=>SL().bg&&SL().bg.image,8000); await w(400); const src=SL().bg&&SL().bg.image; await until(()=>thumbBg(2).includes(src),3000);\n"
     "const hb=hostBg(), tb=thumbBg(2), ip=q('#tab-props input[data-slide=\"bgImg\"]'), on=q('#tab-props [data-bgkind=\"image\"]');\n"
     "return window.__fc===1&&/^assets\\/images\\/.+\\.png$/.test(src||'')&&hb.includes(src+\"') center / cover no-repeat\")&&tb.includes(src)&&!!ip&&ip.value===src&&!!on&&on.classList.contains('on')||J({fc:window.__fc,bg:SL().bg,hb,tb,ip:ip&&ip.value});"),
    ("③d 미리 넣은 배경 - 슬라이드 4 {gradient angle 45 · #123456→#FF0000} = 캔버스 linear-gradient(135deg, #123456 0%, #FF0000 100%) · 슬라이드 5 {color #123456, alpha 0.5} = rgba(18,52,86,0.5) · 속성 단색 켜짐 · 썸네일 같음",
     "await goS(4); await esc(); const h4=hostBg(), t4=thumbBg(3), k4=qa('#tab-props [data-bgkind].on').map(b=>b.dataset.bgkind); await goS(5); await esc(); const h5=hostBg(), t5=thumbBg(4), k5=qa('#tab-props [data-bgkind].on').map(b=>b.dataset.bgkind);\n"
     "const G='linear-gradient(135deg, #123456 0%, #FF0000 100%)', A='background:rgba(18,52,86,0.5)'; return h4.includes(G)&&t4.includes(G)&&J(k4)===J(['gradient'])&&h5.includes(A)&&t5.includes(A)&&J(k5)===J(['solid'])||J({h4,t4,k4,h5,t5,k5});"),
    ("④a 글 z1(크기 40px) 두 번 눌러 편집 · '나다'(1~3) 고르고 서식 줄 크기 목록(select[data-f=rsize] - 칸 자리 글 '30' = 상자 크기 pt) 32 → 편집 이어짐(초점 = 편집 상자) · 편집 상자에서 '나다'만 42.67px · Esc 뒤 덱 글 '" + ZWANT + "' · 캔버스 그 글자 font-size:42.67px",
     "await goS(6); const E0=await startTxt(E('z1')); if(!E0) return 'no rich edit'; const bx=szBox(); if(!bx){ await finish(); return J({no:'rsize box'}); } const ph=bx.querySelector('.nx-size-in').placeholder;\n"
     "await selRange(1,3); const sel=bx.querySelector('select.nx-size-list'), o=[...sel.options].find(x=>x.value!==''&&+x.value===32); if(!o){ await finish(); return 'no 32 option'; } sel.value=o.value; sel.dispatchEvent(new Event('change',{bubbles:true})); await w(500);\n"
     "const big=bigTxt(), lv=live('z1'), iv=szBox()&&szBox().querySelector('.nx-size-in').value; await finish(); const tx=EL('z1').text, vs=viewSt('z1','나다');\n"
     "return ph==='30'&&big==='나다'&&lv&&tx===__ZWANT__&&/font-size:42.67px/.test(vs||'')||J({ph,big,lv,iv,tx,vs});"),
    ("④b 글 z2 편집 · '나다' 고르고 크기 칸(.nx-size-in)에 32 + Enter → 편집 이어짐(크기 칸으로 간 초점이 편집 상자로 돌아옴) · '나다'만 42.67px · Esc 뒤 덱 '" + ZWANT + "'",
     "await goS(6); const E0=await startTxt(E('z2')); if(!E0) return 'no rich edit'; if(!szBox()){ await finish(); return 'no rsize box'; } await selRange(1,3); await typeIn(32);\n"
     "const big=bigTxt(), lv=live('z2'), ae=document.activeElement&&(document.activeElement.className||document.activeElement.tagName); await finish(); const tx=EL('z2').text, vs=viewSt('z2','나다');\n"
     "return big==='나다'&&lv&&tx===__ZWANT__&&/font-size:42.67px/.test(vs||'')||J({big,lv,ae,tx,vs});"),
    ("④c 글 z3 편집 · '나다' 고르고 크기 ▲([data-nsz=1] - 칸 자리 30pt 다음 목록 값) → 32pt · 편집 이어짐 · '나다'만 42.67px · Esc 뒤 덱 '" + ZWANT + "'",
     "await goS(6); const E0=await startTxt(E('z3')); if(!E0) return 'no rich edit'; const bx=szBox(); if(!bx){ await finish(); return 'no rsize box'; } await selRange(1,3); const iv0=bx.querySelector('.nx-size-in').value; bx.querySelector('[data-nsz=\"1\"]').click(); await w(500);\n"
     "const big=bigTxt(), lv=live('z3'), iv=szBox()&&szBox().querySelector('.nx-size-in').value; await finish(); const tx=EL('z3').text, vs=viewSt('z3','나다');\n"
     "return iv0===''&&big==='나다'&&lv&&tx===__ZWANT__&&/font-size:42.67px/.test(vs||'')||J({iv0,iv,big,lv,tx,vs});"),
    ("④d 표 객체 tb 칸(0,0) '칸글' 두 번 눌러 칸 편집 · '글'(1~2) 고르고 크기 칸 32 + Enter → 칸 편집 이어짐 · '글'만 42.67px · Esc 뒤 칸 값 '" + CWANT + "' · 캔버스 그 글자 font-size:42.67px",
     "await goS(6); await esc(); const cell=E('tb')&&E('tb').querySelector('.rs-cell'); if(!cell) return 'no cell'; await dbl(cell); await until(()=>S.editing&&S.editing.rich&&S.editing.cell,3000); await w(250); if(!S.editing||!S.editing.cell) return J({edit:!!S.editing});\n"
     "const rc=J(S.editing.cell); if(!szBox()){ await finish(); return 'no rsize box'; } await selRange(1,2); await typeIn(32); const big=bigTxt(), lv=live('tb'); await finish();\n"
     "const v=cellV(EL('tb').rows[0].cells[0]), vs=viewSt('tb','글'); return rc==='[0,0]'&&big==='글'&&lv&&v===__CWANT__&&/font-size:42.67px/.test(vs||'')||J({rc,big,lv,v,vs});"),
    ("⑤a 저장 뒤 서버 사본(GET /api/deck) - t1 align/spaceBefore/spaceAfter/indentLeft/indentFirst · b1 items(5단계)/marker/start · s3 bg image · z1~z3 · 표 칸 표기",
     "await esc(); await until(()=>!S.dirty,10000); await w(800); const d=await (await fetch('/api/deck/__DECK__',{cache:'no-store'})).json(); const f=(i,id)=>(d.slides[i].elements||[]).find(e=>e.id===id);\n"
     "const t=f(0,'t1'), b=f(1,'b1'), z=['z1','z2','z3'].map(k=>f(5,k).text), c=cellV(f(5,'tb').rows[0].cells[0]);\n"
     "const r={t:[t.align,t.spaceBefore,t.spaceAfter,t.indentLeft,t.indentFirst],b:[J(b.items)===J(__ITEMS__),b.marker,b.start],bg:d.slides[2].bg,z,c};\n"
     "return J(r.t)===J(['justify',12,12,24,-24])&&J(r.b)===J([true,'1.',5])&&/^assets\\/images\\/.+\\.png$/.test((r.bg||{}).image||'')&&z.every(x=>x===__ZWANT__)&&c===__CWANT__||J(r);"),
    ("⑤b PPTX 내보내기(POST /api/export → zip 풀기) - 1장 t1 a:pPr algn=just marL=228600 indent=-228600 · spcBef/spcAft 900 (문단 둘) · 2장 buAutoNum startAt 5 · 6 · buChar – ● – » · marL 266700 457200 685800 914400 1143000 266700 · 3장 p:bg blipFill + srcRect · 4장 gradFill 123456→FF0000 lin ang=2700000 · 5장 solidFill 123456 + alpha 50000 · 6장 run sz '나다' 3200 ×3 · 표 칸 '글' 3200 · 둘레 글 3000",
     "await esc(); await until(()=>!S.dirty,10000); await w(500); const ex=await (await fetch('/api/export/__DECK__',{method:'POST'})).json(); if(!ex.url) return J({ex}); const buf=new Uint8Array(await (await fetch(ex.url)).arrayBuffer());\n"
     "const dv=new DataView(buf.buffer); const files={}; let p=0; while(p+30<buf.length&&dv.getUint32(p,true)===0x04034b50){ const m=dv.getUint16(p+8,true), cs=dv.getUint32(p+18,true), nl=dv.getUint16(p+26,true), xl=dv.getUint16(p+28,true); const nm=new TextDecoder().decode(buf.slice(p+30,p+30+nl)); const st=p+30+nl+xl; files[nm]={m,d:buf.slice(st,st+cs)}; p=st+cs; }\n"
     "const txt=async(n)=>{const f=files[n]; if(!f) return ''; if(f.m===0) return new TextDecoder().decode(f.d); const s=new Blob([f.d]).stream().pipeThrough(new DecompressionStream('deflate-raw')); return await new Response(s).text();};\n"
     "const X=[]; for(let k=1;k<=6;k++) X.push(await txt('ppt/slides/slide'+k+'.xml')); const bg=(x)=>(x.match(/<p:bg>[\\s\\S]*?<\\/p:bg>/)||[''])[0]; const cnt=(s,re)=>(s.match(re)||[]).length;\n"
     "const s1a=cnt(X[0],/<a:pPr (?=[^>]*algn=\"just\")(?=[^>]*marL=\"228600\")(?=[^>]*indent=\"-228600\")[^>]*>/g), s1b=cnt(X[0],/<a:spcBef><a:spcPts val=\"900\"\\/><\\/a:spcBef><a:spcAft><a:spcPts val=\"900\"\\/><\\/a:spcAft>/g);\n"
     "const st=[...X[1].matchAll(/<a:buAutoNum type=\"arabicPeriod\" startAt=\"(\\d+)\"\\/>/g)].map(m=>m[1]), bc=[...X[1].matchAll(/<a:buChar char=\"([^\"]*)\"\\/>/g)].map(m=>m[1]), ml=[...X[1].matchAll(/<a:pPr [^>]*marL=\"(\\d+)\"/g)].map(m=>+m[1]);\n"
     "const b3=bg(X[2]), b4=bg(X[3]), b5=bg(X[4]); const rs=[...X[5].matchAll(/<a:rPr [^>]*sz=\"(\\d+)\"[^>]*>(?:(?!<\\/a:r>)[\\s\\S])*?<a:t>([^<]*)<\\/a:t>/g)].map(m=>m[1]+':'+m[2]);\n"
     "const ok3=/<a:blipFill\\b/.test(b3)&&/<a:srcRect l=\"\\d+\" r=\"\\d+\"\\/>/.test(b3), ok4=b4.includes('<a:gs pos=\"0\"><a:srgbClr val=\"123456\"/></a:gs><a:gs pos=\"100000\"><a:srgbClr val=\"FF0000\"/></a:gs>')&&b4.includes('<a:lin ang=\"2700000\"'), ok5=b5.includes('<a:solidFill><a:srgbClr val=\"123456\"><a:alpha val=\"50000\"/></a:srgbClr></a:solidFill>');\n"
     "const ok6=rs.filter(x=>x==='3200:나다').length===3&&rs.filter(x=>x==='3000:가').length===3&&rs.filter(x=>x==='3000:라마').length===3&&rs.includes('3200:글');\n"
     "const r={s1a,s1b,st,bc,ml,ok3,ok4,ok5,ok6,rs,b3:b3.slice(0,300),b4:b4.slice(0,300),b5:b5.slice(0,300)};\n"
     "return s1a===2&&s1b===2&&J(st)===J(['5','6'])&&J(bc)===J(['–','●','–','»'])&&J(ml)===J([266700,457200,685800,914400,1143000,266700])&&ok3&&ok4&&ok5&&ok6||J(r);"),
]

CLEAN = r"""const w=(n)=>new Promise(r=>setTimeout(r,n)); const J=(o)=>JSON.stringify(o); await w(300);
const del=async(id)=>(await (await fetch('/api/decks',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({action:'delete',id})})).json()).ok;
const a=await del('__DECK__'); const lst=await (await fetch('/api/decks',{cache:'no-store'})).text(); const left=lst.includes('"__DECK__"')?'listed':'gone';
return (a&&left==='gone')||J({a,left});""".replace("__DECK__", DECK)


def fill(js):
    return (js.replace("__LINES__", json.dumps(LINES, ensure_ascii=False)).replace("__ITEMS__", json.dumps(ITEMS, ensure_ascii=False))
              .replace("__ZWANT__", json.dumps(ZWANT, ensure_ascii=False)).replace("__CWANT__", json.dumps(CWANT, ensure_ascii=False))
              .replace("__DECK__", DECK))


def steps(lst, pre):
    return [{"name": n, "js": pre + fill(js)} for n, js in lst]


doc = {"base": "http://127.0.0.1:5667", "timeout": 600, "pages": [
    {"url": "/studio/#tbltest/1", "wait": 2500, "steps": [{"name": "덱 만들기 - " + DECK + "(1 글 t1 · 2 글머리 b1 · 3 빈 장 · 4 배경 그라데이션 · 5 배경 단색+투명도 · 6 글 z1~z3 + 표 객체 tb)", "js": SETUP}]},
    {"url": "/studio/#" + DECK + "/1", "wait": 3000, "steps": steps(P1, H + ED)},
    {"url": "/studio/#tbltest/1", "wait": 2500, "steps": [{"name": "⑥ 정리 - " + DECK + " 지우기(POST /api/decks delete → 휴지통) · 덱 목록에 없음", "js": CLEAN}]},
]}
OUT.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
print("ok", OUT, sum(len(p["steps"]) for p in doc["pages"]))
