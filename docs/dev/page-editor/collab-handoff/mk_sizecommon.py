# 남은 크기 칸 공용화(0.25.246 · PG-194 · 개발 cb8cbad) → studio/tests/scenarios/sizecommon_test.json
# 슬라이드 속성 탭 크기 칸 = 공용 pt 칸(NexaFormat.sizeHtml - 숫자 · ▲▼ · 목록 · 단위 pt) · 저장은 px = pt ÷ 0.75 그대로 · 섞임 = 빈 값 + data-mixed(그냥 나가면 안 지움)
# 글머리 하위 크기 '자동' · 코드 · 표 객체(style.size) · 시트 Ctrl+1 크기(숫자 + Enter 는 값만 · 창 안 닫음) · 시트 속성 칸 섞임 · ?lang=en 풍선말.
# 단계 이름에 '(info)' = 판정 없이 덤프. 끝에 ?lang=ko 로 되돌린다(언어는 localStorage 에 남는다).
import json
from pathlib import Path

OUT = Path(__file__).resolve().parents[4] / "studio" / "tests" / "scenarios" / "sizecommon_test.json"

H = r"""const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s); const qa=(s)=>[...document.querySelectorAll(s)]; const J=(o)=>JSON.stringify(o);
"""
SETUP = r"""const put=async(id,d)=>(await fetch('/api/deck/'+id,{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)})).status;
const sl={title:'크기 칸 공용',slides:[{id:'s1',elements:[
 {id:'t1',type:'text',x:60,y:40,w:400,h:60,text:'글자 하나',size:20},
 {id:'t2',type:'text',x:60,y:120,w:400,h:60,text:'글자 둘',size:30},
 {id:'b1',type:'bullets',x:520,y:40,w:400,h:200,size:20,items:['1. 첫째','  하위','2. 둘째']},
 {id:'c1',type:'code',x:60,y:220,w:400,h:160,size:14,lang:'python',text:'a = 1\nprint(a)'},
 {id:'tb1',type:'table-obj',x:520,y:280,w:360,h:120,cols:[{w:1},{w:1}],style:{gridLines:true,header:false,size:16},rows:[{cells:['a','b']},{cells:['c','d']}]}]}]};
const a=await put('zsize',sl); return a===200||J({a});"""

SL0 = H + r"""await until(()=>window.NexaStudioLink&&NexaStudioLink.S&&NexaStudioLink.S.deck&&q('#tab-props [data-sel]'),15000); await w(200); const S=NexaStudioLink.S; const E=(id)=>S.deck.slides[0].elements.find(e=>e.id===id);
const SEL=async(...ids)=>{ if(document.activeElement&&document.activeElement.blur) document.activeElement.blur(); q('#tab-props [data-sel="'+ids[0]+'"]').click(); await w(250); for(const id of ids.slice(1)){ q('#tab-props [data-sel="'+id+'"]').dispatchEvent(new MouseEvent('click',{bubbles:true,ctrlKey:true})); await w(250);} return S.sel===ids[0]; };
const P=(s)=>q('#tab-props '+s); const BOX=(k)=>{ const s=P('.nx-size select[data-k="'+k+'"]'); const b=s&&s.closest('.nx-size'); return b&&{s, i:b.querySelector('.nx-size-in'), up:b.querySelector('[data-nsz="1"]'), dn:b.querySelector('[data-nsz="-1"]'), u:(b.querySelector('.nx-size-u')||{}).textContent}; };
const NUM=async(k,v)=>{ const b=BOX(k); b.i.focus(); b.i.value=v; b.i.dispatchEvent(new Event('input',{bubbles:true})); b.i.dispatchEvent(new Event('change',{bubbles:true})); await w(400); };
const undo=async()=>{ q('#undoBtn').click(); await w(400); }; const near=(a,b)=>Math.abs(a-b)<0.01;
"""
# 실제 마우스 · 키(CDP) - 크기 숫자 칸을 누르고 Ctrl+A · 글 넣기 · Enter
TYPE_IN = lambda sel, text: (
    "const i=document.querySelector('" + sel + "'); i.scrollIntoView({block:'center'}); const r=i.getBoundingClientRect(); const x=r.left+r.width/2, y=r.top+r.height/2;"
    " const K=(t,key,code,vk,mods)=>({method:'Input.dispatchKeyEvent',params:{type:t,key,code,windowsVirtualKeyCode:vk,modifiers:mods||0}});"
    " return JSON.stringify([{method:'Input.dispatchMouseEvent',params:{type:'mousePressed',x,y,button:'left',clickCount:1}},{method:'Input.dispatchMouseEvent',params:{type:'mouseReleased',x,y,button:'left',clickCount:1},wait:200},"
    "K('rawKeyDown','a','KeyA',65,2),K('keyUp','a','KeyA',65,2),{method:'Input.insertText',params:{text:'" + text + "'},wait:100},K('rawKeyDown','Enter','Enter',13),K('char','\\r','Enter',13),K('keyUp','Enter','Enter',13),{method:'Input.dispatchMouseEvent',params:{type:'mouseMoved',x:5,y:5},wait:500}]);")
CLICK = lambda expr: ("const d=" + expr + "; d.scrollIntoView({block:'center'}); const r=d.getBoundingClientRect(); const x=r.left+r.width/2, y=r.top+r.height/2;"
                      " return JSON.stringify([{method:'Input.dispatchMouseEvent',params:{type:'mousePressed',x,y,button:'left',clickCount:1}},{method:'Input.dispatchMouseEvent',params:{type:'mouseReleased',x,y,button:'left',clickCount:1},wait:400}]);")

SL = [
    dict(name="① t1(size 20px) 고름 → 속성 탭 크기 = 공용 칸(.nx-size · select[data-k=size] · 숫자 칸 · ▲▼ · 단위 pt) · 값 15(pt) · data-mixed 없음",
         js=SL0 + "await SEL('t1'); const b=BOX('size'); return b&&+b.s.value===15&&b.i.value==='15'&&b.up&&b.dn&&b.u==='pt'&&!b.s.dataset.mixed||J(b&&{s:b.s.value,i:b.i.value,u:b.u,m:b.s.dataset.mixed,up:!!b.up});"),
    dict(name="  (준비) t1 고름", js=SL0 + "await SEL('t1'); return J({sel:S.sel});", dump=True),
    dict(name="② 숫자 칸을 실제 마우스로 누르고 Ctrl+A · 20 · Enter(실제 키) → t1 size 26.67(px = 20 ÷ 0.75) · 칸 20 · 실행 취소 한 번 → 20",
         cdpJs=TYPE_IN("#tab-props .nx-size input.nx-size-in", "20"),
         js=SL0 + "const s1=E('t1').size; const b=BOX('size'); const v=b&&[b.s.value,b.i.value]; const ae=document.activeElement&&document.activeElement.className; let k=0; while(k<4&&E('t1').size!==20){await undo();k++;} return near(s1,20/0.75)&&v&&+v[0]===20&&k===1||J({s1,v,ae,undoTimes:k,end:E('t1').size});"),
    dict(name="③ ▲ = 목록의 다음 크기(15 → 16pt = 21.33px) · ▼ 두 번 = 14 → 12pt(16px) · 실행 취소로 20",
         js=SL0 + "await SEL('t1'); BOX('size').up.click(); await w(400); const a=E('t1').size; BOX('size').dn.click(); await w(400); BOX('size').dn.click(); await w(400); const b=E('t1').size; let k=0; while(k<5&&E('t1').size!==20){await undo();k++;} return near(a,16/0.75)&&near(b,12/0.75)&&E('t1').size===20||J({a,b,k,end:E('t1').size});"),
    dict(name="④ 목록에서 18 고름 → size 24 · 실행 취소",
         js=SL0 + "await SEL('t1'); const s=BOX('size').s; s.value='18'; s.dispatchEvent(new Event('change',{bubbles:true})); await w(400); const a=E('t1').size; await undo(); return a===24&&E('t1').size===20||J({a,end:E('t1').size});"),
    dict(name="⑤ t1 + t2(20 · 30) → 크기 섞임 = 빈 값 · data-mixed=size · 숫자 칸 placeholder '섞임' · 빈 값 change 해도 둘 다 그대로",
         js=SL0 + "await SEL('t1','t2'); const b=BOX('size'); const v=b&&{s:b.s.value,i:b.i.value,ph:b.i.placeholder,m:b.s.dataset.mixed}; await NUM('size',''); return v&&v.s===''&&v.i===''&&v.ph==='섞임'&&v.m==='size'&&E('t1').size===20&&E('t2').size===30||J({v,s:[E('t1').size,E('t2').size]});"),
    dict(name="  (준비) 섞인 채로 다른 곳 누르고 나감(blur) → 둘 다 그대로", js=SL0 + "await SEL('t1','t2'); const b=BOX('size'); b.i.focus(); await w(100); b.i.blur(); await w(400); return E('t1').size===20&&E('t2').size===30||J([E('t1').size,E('t2').size]);"),
    dict(name="⑥ 섞임에서 12pt 넣음 → 둘 다 16px · 섞임 풀림 · 실행 취소 → 20 · 30",
         js=SL0 + "await SEL('t1','t2'); await NUM('size','12'); const a=[E('t1').size,E('t2').size]; const b=BOX('size'); const m=b&&b.s.dataset.mixed; let k=0; while(k<4&&E('t1').size!==20){await undo();k++;} return a[0]===16&&a[1]===16&&!m&&E('t1').size===20&&E('t2').size===30||J({a,m,k,end:[E('t1').size,E('t2').size]});"),
    dict(name="⑦ 글머리 b1 → 크기 15pt · 하위 크기 = 공용 칸 빈 값 · placeholder/첫 항목 '자동' · 하위 크기 12pt → subSize 16 · 실행 취소",
         js=SL0 + "await SEL('b1'); const a=BOX('size'), s=BOX('subSize'); const v={a:a&&a.i.value,s:s&&s.i.value,ph:s&&s.i.placeholder,o0:s&&s.s.options[0].textContent}; await NUM('subSize','12'); const sub=E('b1').subSize; await undo(); return v.a==='15'&&v.s===''&&v.ph==='자동'&&v.o0==='자동'&&sub===16&&E('b1').subSize==null||J({v,sub,end:E('b1').subSize});"),
    dict(name="⑧ 코드 c1(14px → 10.5pt) · 숫자 칸 비우면 키 지움(기본) · 실행 취소",
         js=SL0 + "await SEL('c1'); const b=BOX('size'); const v=b&&b.i.value; await NUM('size',''); const gone=!('size' in E('c1')); await undo(); return v==='10.5'&&gone&&E('c1').size===14||J({v,gone,end:E('c1').size});"),
    dict(name="⑨ 표 객체 tb1 style.size 16 → 12pt · 9pt 넣음 → style.size 12 · 실행 취소",
         js=SL0 + "await SEL('tb1'); const b=BOX('style.size'); const v=b&&b.i.value; await NUM('style.size','9'); const a=E('tb1').style.size; await undo(); return v==='12'&&a===12&&E('tb1').style.size===16||J({v,a,end:E('tb1').style.size});"),
    dict(name="  (info) 크기 칸이 공용 칸이 된 줄 · 아직 숫자 칸인 크기", js=SL0 + "const out={}; for(const id of ['t1','b1','c1','tb1']){ await SEL(id); out[id]={nsz:qa('#tab-props .nx-size select').map(s=>s.dataset.k), num:qa('#tab-props input[type=number][data-k]').map(i=>i.dataset.k)}; } return J(out);", dump=True),
]

# ---------------------------------------------------------------- 시트 (clipx_test 의 준비 · 도우미를 빌림 - zclipsheet)
SRC = json.loads((OUT.parent / "clipx_test.json").read_text(encoding="utf-8"))
def _pre(prefix, cut):
    js = next(s for p in SRC["pages"] for s in p["steps"] if s["name"].startswith(prefix))["js"]
    return js[:js.index(cut)]
XPRE = _pre("⑩h ", "await focusG(19,4);")
XH = r"""const qa=(s)=>[...document.querySelectorAll(s)]; const J=(o)=>JSON.stringify(o); const c=(k)=>J(sh().cells[k]||null); const DS=()=>{ const s=q('.fmtDlg .nx-size select[data-k="size"]'); const b=s&&s.closest('.nx-size'); return b&&{s,i:b.querySelector('.nx-size-in'),u:(b.querySelector('.nx-size-u')||{}).textContent}; };
const PS=()=>{ const s=q('#side .nx-size select[data-p="size"]'); const b=s&&s.closest('.nx-size'); return b&&{s,i:b.querySelector('.nx-size-in')}; };
"""
KEY = lambda key, code, vk, mods=0: [{"method": "Input.dispatchKeyEvent", "params": {"type": "rawKeyDown", "key": key, "code": code, "windowsVirtualKeyCode": vk, "modifiers": mods}},
                                     {"method": "Input.dispatchKeyEvent", "params": {"type": "keyUp", "key": key, "code": code, "windowsVirtualKeyCode": vk, "modifiers": mods}, "wait": 600}]
XS = [
    dict(name="  (준비) 시트 E20 고름 · 원래 값", js=XPRE + XH + "await focusG(19,4); window.__e20=c('E20'); window.__f20=c('F20'); return J({e20:window.__e20,f20:window.__f20});", dump=True),
    dict(name="⑩ Ctrl+1 → 셀 서식 창 크기 = 공용 칸(.nx-size · 숫자 칸 · 단위 pt) · 값 = 기본 크기",
         cdp=KEY("1", "Digit1", 49, 2),
         js=XPRE + XH + "const d=DS(); return !!q('.fmtDlg')&&d&&d.u==='pt'&&d.i.value!==''&&d.i.value===String(+d.s.value)||J({dlg:!!q('.fmtDlg'),d:d&&{s:d.s.value,i:d.i.value,u:d.u}});"),
    dict(name="⑪ 크기 숫자 칸 실제 마우스 · Ctrl+A · 13 · Enter → 창은 열린 채 · 목록 값 13 · 셀은 아직 그대로(확인 전)",
         cdpJs=TYPE_IN(".fmtDlg .nx-size input.nx-size-in", "13"),
         js=XPRE + XH + "const d=DS(); return !!q('.fmtDlg')&&d&&d.s.value==='13'&&c('E20')===window.__e20||J({dlg:!!q('.fmtDlg'),s:d&&d.s.value,e20:c('E20')});"),
    dict(name="⑫ [확인] → 창 닫힘 · E20 size 13",
         cdpJs=CLICK("[...document.querySelectorAll('.fmtDlg button')].find(x=>x.textContent.trim()==='확인')"),
         js=XPRE + XH + "return !q('.fmtDlg')&&/\"size\":13\\b/.test(c('E20'))||J({dlg:!!q('.fmtDlg'),e20:c('E20')});"),
    dict(name="⑬ 속성 탭 · E20:F20(13 · 기본) → 크기 섞임 = 빈 값 · data-mixed=size · placeholder 섞임 · 빈 값 change 해도 그대로",
         js=XPRE + XH + "const tb=q('#sideTabs [data-stab=\"props\"]'); tb&&tb.click(); await w(500); X.selectRange({r1:19,c1:4,r2:19,c2:5}); await w(500); const p=PS(); const v=p&&{s:p.s.value,i:p.i.value,ph:p.i.placeholder,m:p.s.dataset.mixed}; if(p){ p.i.focus(); p.i.value=''; p.i.dispatchEvent(new Event('change',{bubbles:true})); await w(400); }"
            " return v&&v.s===''&&v.i===''&&v.ph==='섞임'&&v.m==='size'&&/\"size\":13\\b/.test(c('E20'))&&c('F20')===window.__f20||J({v,e20:c('E20'),f20:c('F20')});"),
    dict(name="⑭ 섞임에서 16 넣음 → E20 · F20 size 16 · 실행 취소로 원래대로 · [요청] 탭으로",
         js=XPRE + XH + "X.selectRange({r1:19,c1:4,r2:19,c2:5}); await w(400); const p=PS(); p.i.focus(); p.i.value='16'; p.i.dispatchEvent(new Event('change',{bubbles:true})); await w(500); const a=[c('E20'),c('F20')]; let k=0; while(k<6&&(c('E20')!==window.__e20||c('F20')!==window.__f20)){await undo();k++;}"
            " const back=c('E20')===window.__e20&&c('F20')===window.__f20; const rq=q('#sideTabs [data-stab=\"reqs\"]'); rq&&rq.click(); await w(300); return /\"size\":16\\b/.test(a[0])&&/\"size\":16\\b/.test(a[1])&&back||J({a,k,back});"),
]

for st in XS:  # 빌린 준비(XPRE)와 이름이 겹치지 않게 블록으로 감싼다(블록 안 const 가 바깥 것을 가림)
    st["js"] = XPRE + "{ " + st["js"][len(XPRE):] + "\n}"

# ---------------------------------------------------------------- ?lang=en 풍선말(분리형 단추 · 색 창 · 크기 칸)
HG = r"""const hg=(s)=>/[가-힣]/.test(s||''); const bad=(els,f)=>els.map(f).filter(hg);
"""
EN = [
    dict(name="⑮ 영어 - 슬라이드 서식 줄 분리형 단추 · 속성 탭 크기 칸 풍선말에 한글 없음",
         js=SL0 + HG + "await SEL('t1'); await w(400); const a=bad(qa('#ftb .nx-cb-main, #ftb .nx-cb-more'),e=>e.title); const b=bad(qa('#tab-props .nx-size [title], #ftb .nx-size [title]'),e=>e.title); return qa('#ftb .nx-cb-more').length>0&&a.length===0&&b.length===0||J({n:qa('#ftb .nx-cb-more').length,a:a.slice(0,6),b:b.slice(0,6)});"),
    dict(name="⑯ 영어 - 색 창(▾) 머리(테마 묶음 이름 = 작업 공간 테마 정의 글이라 뺌 - 00a94c8) · #hex · 투명도 · [이 색 쓰기] 글에 한글 없음",
         js=SL0 + HG + "await SEL('t1'); const m=q('#ftb .nx-cb-more[data-f=\"color\"]'); m.click(); await w(400); const d=q('.menu.nx-color'); const hs=d?bad(qa('.menu.nx-color .h, .menu.nx-color label, .menu.nx-color input[title], .menu.nx-color [data-nc-apply], .menu.nx-color [data-nc-alphaok]').filter(e=>!(e.classList.contains('h')&&e.nextElementSibling&&e.nextElementSibling.classList.contains('pal'))),e=>e.title||e.textContent):['no dlg']; const all=d?bad(qa('.menu.nx-color [title]'),e=>e.title).slice(0,8):[]; window.NexaColor&&window.NexaColor.close(); await w(200); return d&&hs.length===0||J({hs,all});"),
    dict(name="  (info) 영어 - 색 창 견본 풍선말 중 한글이 남은 것", js=SL0 + HG + "await SEL('t1'); q('#ftb .nx-cb-more[data-f=\"color\"]').click(); await w(400); const r=bad(qa('.menu.nx-color [title]'),e=>e.title); window.NexaColor&&window.NexaColor.close(); await w(200); return J({n:r.length,s:r.slice(0,10)});", dump=True),
]
PGEN = [
    dict(name="  (info) 영어 - 페이지 도구줄 풍선말 처음 12개 · 언어", js=H + "await until(()=>window.NexaPageEditor&&document.body.dataset.ready==='1',20000); await w(800); return J({lang:document.documentElement.lang,i18n:!!window.I18N,t:qa('#tools [title]').slice(0,12).map(e=>e.title)});", dump=True),
    dict(name="⑰ 영어 사전 - 페이지 도구줄 분리형 단추 · 크기 칸 풍선말을 I18N.t 로 옮기면 한글 없음(페이지 화면 번역 범위는 #help · #toast 뿐 - data-i18n-scope)",
         js=H + HG + "await until(()=>window.NexaPageEditor&&document.body.dataset.ready==='1',20000); await w(800); const a=bad(qa('#tools .nx-cb-main, #tools .nx-cb-more, #tools .nx-size [title]'),e=>I18N.t(e.title)); return qa('#tools .nx-cb-more').length>0&&a.length===0||J({n:qa('#tools .nx-cb-more').length,a:a.slice(0,8)});"),
]
SHEN = [
    dict(name="  (info) 영어 - 시트 도구줄 풍선말 처음 12개 · 언어", js=H + "await until(()=>window.NexaSheet&&q('#tools'),15000); await w(800); return J({lang:document.documentElement.lang,i18n:!!window.I18N,t:qa('#tools [title]').slice(0,12).map(e=>e.title)});", dump=True),
    dict(name="⑱ 영어 사전 - 시트 도구줄 분리형 단추 · 크기 칸 풍선말을 I18N.t 로 옮기면 한글 없음(시트도 화면 번역 범위는 #help · #toast 뿐)",
         js=H + HG + "await until(()=>window.NexaSheet&&q('#tools'),15000); await w(800); const a=bad(qa('#tools .nx-cb-main, #tools .nx-cb-more, #tools .nx-size [title]'),e=>I18N.t(e.title)); return qa('#tools .nx-cb-more, #tools [data-mark]').length>0&&a.length===0||J({a:a.slice(0,8)});"),
]
BACK = [dict(name="  (정리) 언어 되돌림 ?lang=ko → 한글 화면", js=H + "await w(1500); return document.documentElement.lang!=='en'&&/[가-힣]/.test(document.body.innerText.slice(0,4000))||J({lang:document.documentElement.lang});")]

doc = {"base": "http://127.0.0.1:5667", "timeout": 600, "pages": [
    {"url": "/studio/#tbltest/1", "wait": 2500, "steps": [{"name": "덱 만들기 - zsize(글 t1 20 · t2 30 · 글머리 b1 · 코드 c1 14 · 표 객체 tb1 style.size 16)", "js": SETUP}]},
    {"url": "/studio/#zsize/1", "wait": 3000, "steps": SL},
    SRC["pages"][0],
    {"url": "/studio/sheet.html?deck=zclipsheet", "wait": 3000, "steps": XS},
    {"url": "/studio/?lang=en#zsize/1", "wait": 3000, "steps": EN},
    {"url": "/studio/page.html?deck=zclippage&lang=en", "wait": 3000, "steps": PGEN},
    {"url": "/studio/sheet.html?deck=zclipsheet&lang=en", "wait": 3000, "steps": SHEN},
    {"url": "/studio/?lang=ko#zsize/1", "wait": 3000, "steps": BACK},
]}
OUT.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
print("ok", OUT)
