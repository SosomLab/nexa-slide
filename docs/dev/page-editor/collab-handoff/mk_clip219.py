# clip219_ui_test.json 만들기(0.25.219 클립보드 - F8 서식 있는 글 → 슬라이드 35b4a67 · F4 페이지 본문 범위 복사 7cecc56) - clipx_test 의 준비 · 도우미를 빌려 덱 이름만 바꾼다
# (본보기 = mk_clip218.py · mk_clipgaps.py). 서버 PC 클립보드를 읽는 길(/api/clip-*)은 모두 가짜 응답으로 막는다(사용자 클립보드를 건드리지 않게)
# 단계 이름에 '(info)' · '(재현)' 이 붙은 것 = 판정 없이 값을 덤프한다(dump - 늘 OK 줄에 값이 찍힌다)
# PPTX 확인 = chk_clip219_pptx.py(시나리오가 남긴 zc9slide 슬라이드 3 을 export_pptx.py 로 내보내 a:rPr · a:t 를 본다)
import json
from pathlib import Path

SC = Path(__file__).resolve().parents[4] / "studio" / "tests" / "scenarios"
src = json.loads((SC / "clipx_test.json").read_text(encoding="utf-8"))
REN = [("zclippage", "zc9page"), ("zclipsheet", "zc9sheet"), ("zclips", "zc9slide")]


def ren(s):
    for a, b in REN:
        s = s.replace(a, b)
    return s


def step_js(prefix):
    return next(s for p in src["pages"] for s in p["steps"] if s["name"].startswith(prefix))["js"]


def pre(prefix, cut):
    js = step_js(prefix)
    return ren(js[:js.index(cut)])


SPRE = pre("⑩c", "await goS(2)")
PPRE = pre("⑩g", "\n\nawait esc(); await caretIn('b02',0);").replace("q('.pg-obj[data-id=\"PR\"]')", "q('#ed [data-id=\"p01\"]')")
XPRE = pre("⑩h", "await focusG(19,4);")

# 세 화면 공용 - /api/clip-* 가짜(부른 본문 기록) · 모든 fetch 주소 기록(window.__U - /api/image 올림 확인) ·
# window.__FAKE = {k} 이면 그 글이 든 주소는 PNG 를 돌려준다(다른 작업 공간 그림 받기 흉내 - 허브 중계 /w/<다른 id> 가 없는 격리 서버라서) · 알림(#toast) 기록
COMMON = r"""
const tap=()=>{if(window.__T)return;window.__T={};window.__U=[];window.__FAKE=null;window.__R={'/api/clip-paste':{ok:false,reason:'nomatch'},'/api/clip-sheet':{ok:false,reason:'nomatch'},'/api/clip-native':{ok:false,reason:'stub'},'/api/clip-xls':{ok:false,reason:'stub'},'/api/clip-file':{ok:false,reason:'nomatch'},'/api/clip-png':{ok:false,reason:'stub'}};
  const f0=window.fetch.bind(window);
  window.fetch=async(u,o)=>{const s=String(u&&u.url||u); window.__U.push(s);
    if(window.__FAKE&&s.includes(window.__FAKE.k)) return new Response(await mkPng(48,32),{status:200,headers:{'Content-Type':'image/png'}});
    const k=Object.keys(window.__R).find(x=>s.includes(x)); if(!k) return f0(u,o);
    let b=null;try{b=JSON.parse((o||{}).body||'null');}catch(e){} (window.__T[k]=window.__T[k]||[]).push(b);
    return new Response(JSON.stringify(window.__R[k]||{}),{status:200,headers:{'Content-Type':'application/json'}});};};
tap();
const calls=(k)=>((window.__T||{})['/api/'+k]||[]).length; const bodies=(k)=>(window.__T||{})['/api/'+k]||[];
const nU=(re)=>(window.__U||[]).filter(s=>re.test(s)).length;
const ZW='​'; const zw=(s)=>(String(s==null?'':s).match(/​/g)||[]).length; const vis=(s)=>String(s==null?'':s).replace(/​/g,'⟨ZW⟩').replace(/ /g,'⟨HS⟩');
const pngFile=async()=>new File([await mkPng(40,30)],'clip.png',{type:'image/png'});
const WD_HEAD='<html xmlns:o="urn:schemas-microsoft-com:office:office" xmlns:w="urn:schemas-microsoft-com:office:word"><head><meta name=ProgId content=Word.Document><meta name=Generator content="Microsoft Word 15"></head><body>';
const W_HTML=WD_HEAD+'<h1>회의 제목</h1><p class=MsoNormal>보통 <b>굵게</b> <i>기울임</i> <u>밑줄</u> <span style="color:#FF0000">빨간 글</span> <span style="background:yellow">형광</span></p>'
  +'<ul><li>글머리 하나<ul><li>안쪽 글머리</li></ul></li><li>글머리 둘</li></ul><ol><li>번호 하나<ol><li>안쪽 번호</li></ol></li><li>번호 둘</li></ol></body></html>';
const W_TXT='회의 제목\n보통 굵게 기울임 밑줄 빨간 글 형광\n글머리 하나\n안쪽 글머리\n글머리 둘\n번호 하나\n안쪽 번호\n번호 둘';
const W_EXP=['**회의 제목**','보통 **굵게** '+ZW+'*기울임*'+ZW+' __밑줄__ [[#FF0000|빨간 글]] [[bg:#FFFF00|형광]]','• 글머리 하나','    ◦ 안쪽 글머리','• 글머리 둘','1. 번호 하나','    1. 안쪽 번호','2. 번호 둘'].join('\n');
const XL_HEAD='<html xmlns:o="urn:schemas-microsoft-com:office:office" xmlns:x="urn:schemas-microsoft-com:office:excel"><head><meta name=ProgId content=Excel.Sheet><meta name=Generator content="Microsoft Excel 15"></head><body>';
const up=(v)=>String(v||'').toUpperCase();
"""

# ---------------------------------------------------------------- 시험 문서
SLIDE = {"id": "zc9slide", "title": "클립 219 슬라이드", "slides": [{"id": "s1", "elements": []}, {"id": "s2", "elements": []}, {"id": "s3", "elements": []}]}
P = lambda i, t, **k: {"id": i, "type": "p", **k, "runs": [{"t": t}]}  # noqa: E731
C = lambda i, t: {"id": i, "blocks": [P("q" + i, t)]}  # noqa: E731
BLOCKS = [P("p01", "첫 문단"),
          {"id": "pf", "type": "p", "runs": [{"t": "서식 "}, {"t": "굵은", "b": True}, {"t": " 글"}]},
          {"id": "tq", "type": "table", "cols": [50, 50], "rows": [{"id": "qr1", "cells": [C("q11", "갑"), C("q12", "을")]}, {"id": "qr2", "cells": [C("q21", "병"), C("q22", "정")]}]},
          P("pg", "그림 앞"),
          {"id": "im1", "type": "image", "src": "assets/images/t.png", "w": 40},
          P("p02", "본문 문단 둘"),
          P("p03", "끝 문단")]
SHEET = {"id": "zc9sheet", "title": "클립 219 시트", "kind": "sheet", "slides": [], "sheets": [{"id": "t01", "name": "S", "cells": {"A1": "가"},
         "drawings": [{"type": "shape", "id": "SH", "shape": "rect", "at": "H2", "w": 120, "h": 50, "fill": "#FFEEAA", "line": {"c": "#333333", "w": 1}, "text": "시트 도형"}]}]}

MAKE = r"""const put=async(id,d)=>(await fetch('/api/deck/'+id,{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)})).status;
const tp=await (await fetch('/api/deck/zzcmpage')).json();
const page={...tp,id:'zc9page',title:'클립 219 페이지',blocks:%s,objects:[]}; delete page.version;
const a=await put('zc9slide',%s); const b=await put('zc9page',page); const c=await put('zc9sheet',%s);
sessionStorage.clear(); localStorage.removeItem('nexa-clip'); localStorage.removeItem('nexa-clipNative');
localStorage.setItem('nexa-clipPng','0');  // 복사 때 PNG 를 건너뛴다(⑤ 그림만 범위는 그 단계에서 잠깐 켠다 · 마지막 단계가 지운다)
const ok=await until(async()=>document.querySelector('#deckTabs button[data-deck="zc9slide"]'),15000);
return (a===200&&b===200&&c===200&&!!ok)||JSON.stringify({a,b,c,ok:!!ok});""" % (
    json.dumps(BLOCKS, ensure_ascii=False), json.dumps(SLIDE, ensure_ascii=False), json.dumps(SHEET, ensure_ascii=False))

WAIT_SAVE = ("(쪽 끝) 늦춰 저장이 끝날 때까지 기다림", r"""const ok=await until(()=>!S.dirty,15000); return ok?true:'dirty 가 풀리지 않음';""")

# ---------------------------------------------------------------- 페이지(첫 방문) - ⑤ 본문 범위 복사 · ④ 준비 · ⑦ 재현
PG_HELP = COMMON + r"""
const len=(id)=>runsT(B().find(b=>b.id===id)||{}).length;
const rng=async(a,ao,f,fo)=>{await esc(); E.ed.focus(); E.ed.select({id:a,off:ao},{id:f,off:fo}); await w(250);};
const imgBlocks=()=>{const out=[];const walk=(bs)=>{for(const b of bs||[]){if(b.type==='image')out.push({id:b.id,src:b.src});if(b.type==='p')for(const r of b.runs||[])if(r.img)out.push({id:b.id,src:r.img.src,inline:true});if(b.type==='table')for(const r of b.rows||[])for(const c of r.cells||[])walk(c.blocks);}};walk(B());return out;};
const undoTo=async(b0)=>{let k=0;while(k<5&&J(B())!==b0){await undo();k++;}return J(B())===b0;};
"""
PG1 = [
    ("④ (준비) 페이지 본문 범위 pf(서식 '굵은') · 표 tq · 문단 pg · 그림 im1 복사 → text/html 에 data-nexa-page · <table · <img · 보관 PG9",
     r"""await rng('pf',0,'p02',0); const c=await copyEv(); keep('PG9',c);
const base=(/data-nexa-base="([^"]*)"/.exec(c.h)||[])[1]||null; sessionStorage.setItem('zc9_base',base||'');
const ok=c.pd&&/data-nexa-page="/.test(c.h)&&/<table/i.test(c.h)&&/<img/i.test(c.h)&&/굵은/.test(c.h);
return ok||J({pd:c.pd,h:c.h.slice(0,500),p:c.p,base});"""),
    ("⑤a F4 그림만 고른 범위(pg 끝 → p02 앞 = im1) 복사 → text/html 에 <img · 표식 없음 · navigator.clipboard.write 에 image/png(PNG 서명 · NexaClip.picPng) · clip-native 0번",
     r"""localStorage.removeItem('nexa-clipPng'); window.__W.length=0; const n0=calls('clip-native');
await rng('pg',len('pg'),'p02',0); const c=await copyEv(); const png=await pngOf(8000); await w(300);
localStorage.setItem('nexa-clipPng','0');
const ok=c.pd&&/<img/i.test(c.h)&&!/<table/i.test(c.h)&&!/data-nexa-clip=/.test(c.h)&&png.sig===true&&(png.types||[]).includes('text/html')&&calls('clip-native')===n0;
return ok||J({pd:c.pd,h:c.h.slice(0,400),png,cn:calls('clip-native')-n0});"""),
    ("⑤b F4 표 하나뿐인 범위(pf 끝 → pg 앞 = tq) 복사 → html 의 <table 에 표식 data-nexa-clip · /api/clip-native 1번 이상(marker = 그 표식 · els[0] table-obj 2×2 갑 을 / 병 정)",
     r"""window.__T['/api/clip-native']=[]; await rng('pf',len('pf'),'pg',0); const c=await copyEv(); await until(()=>calls('clip-native')>=1,3000); await w(300);
const id=(/<table[^>]*data-nexa-clip="([^"]+)"/.exec(c.h)||[])[1]; const b=bodies('clip-native')[0]||{}; const t=(b.els||[])[0]||{};
const g=(t.rows||[]).map(r=>(r.cells||[]).map(x=>x&&typeof x==='object'?x.v:x));
const ok=c.pd&&!!id&&calls('clip-native')>=1&&b.marker===id&&b.deck==='zc9page'&&t.type==='table-obj'&&J(g)===J([['갑','을'],['병','정']]);
return ok||J({pd:c.pd,id,n:calls('clip-native'),marker:b.marker,deck:b.deck,t:{type:t.type,g},h:c.h.slice(0,300)});"""),
    ("⑤c F4 섞인 범위(p01 앞 → p03 앞 = 글 · 표 · 그림) 복사 → 표식 없음 · clip-native 0번 · html 은 data-nexa-page 그대로",
     r"""window.__T['/api/clip-native']=[]; await rng('p01',0,'p03',0); const c=await copyEv(); await w(800);
const ok=c.pd&&/data-nexa-page="/.test(c.h)&&!/data-nexa-clip=/.test(c.h)&&calls('clip-native')===0;
return ok||J({pd:c.pd,n:calls('clip-native'),h:c.h.slice(0,300)});"""),
    ("⑤d F4 표 하나뿐인 범위 잘라내기 → clip-native 0번(고유 형식 안 붙임) · 표 tq 가 본문에서 빠짐 · 실행 취소로 제자리",
     r"""window.__T['/api/clip-native']=[]; const b0=J(B()); await rng('pf',len('pf'),'pg',0); const c=await copyEv('cut'); await w(800);
const gone=!B().some(b=>b.id==='tq'&&b.type==='table')&&tables().length===0; const n=calls('clip-native');
const back=await undoTo(b0);
return (c.pd&&n===0&&gone&&back)||J({pd:c.pd,n,gone,tables:tables().length,back,h:c.h.slice(0,200)});"""),
    ("⑦ D2 다른 작업 공간(같은 서버 · 허브 중계 /w/zzother 흉내 - data-nexa-base 를 바꿈) 페이지에서 복사한 그림(상대 경로 assets/…)을 이 페이지에 붙임 → 그 작업 공간의 절대 주소(http://127.0.0.1:5667/w/zzother/assets/images/t.png - 이 작업 공간 자산을 가리키지 않음) · 다른 서버(포트 5999)도 절대 주소 · 실행 취소 한 번",
     r"""await rng('pg',len('pg'),'p02',0); const c=await copyEv(); const b0=J(B()); const ids0=imgBlocks().map(x=>x.id+x.src);
const paste=async(base)=>{const h=c.h.replace(/data-nexa-base="[^"]*"/,'data-nexa-base="'+base+'"'); await esc(); await caretIn('p03',len('p03')); const r=await pasteBody({p:c.p,h}); await w(500);
  const nw=imgBlocks().filter(x=>!ids0.includes(x.id+x.src)); const out={pd:r.pd,bi:r.bi,src:nw.map(x=>x.src)}; out.back=await undoTo(b0); return out;};
const same=await paste('http://127.0.0.1:5667/w/zzother'), other=await paste('http://127.0.0.1:5999/w/zzother');
const okS=same.pd&&same.src.length>0&&same.src.every(s=>s==='http://127.0.0.1:5667/w/zzother/assets/images/t.png')&&same.back, okO=other.pd&&other.src.length>0&&other.src.every(s=>s==='http://127.0.0.1:5999/w/zzother/assets/images/t.png')&&other.back;
return (okS&&okO)||J({okS,okO,from:(/data-nexa-base="([^"]*)"/.exec(c.h)||[])[1],sameOrigin:same,otherOrigin:other});"""),
    ("(쪽 끝) 늦춰 저장이 끝날 때까지 기다림", r"""await until(()=>!S.dirty,8000); return true;"""),
]

# ---------------------------------------------------------------- 슬라이드 - ① ② ③ ④ · ⑥ 복사 · 편집 중 글
SL_HELP = COMMON + r"""
const cvv=(x)=>x&&typeof x==='object'?x.v:x; const gridOf=(t)=>(t.rows||[]).map(r=>r.cells.map(cvv));
const pickF=(e)=>{const o={};for(const k of ['type','x','y','w','h','text','size','color','lineHeight','align','bold'])if(e[k]!==undefined)o[k]=e[k];return o;};
const spanOf=(id,t)=>{const h=E(id);if(!h)return null;return [...h.querySelectorAll('span')].find(x=>x.textContent.replace(/​/g,'').trim()===t&&!x.querySelector('span'))||null;};
const st=(id,t)=>{const x=spanOf(id,t);if(!x)return null;const c=getComputedStyle(x);return {fw:c.fontWeight,fs:c.fontStyle,td:c.textDecorationLine,col:c.color,bg:c.backgroundColor};};
const pasteNew=async(c,n,ms)=>{const ids0=ids();const pd=await pasteEv(c,document.body);await until(()=>newEls(ids0).length>=(n||1),ms||4000);await w(400);return {pd,nw:newEls(ids0),ids0};};
"""
SL = [
    ("① F8 Word 꼴 HTML(제목 · 굵게 · 기울임 · 밑줄 · 빨간 글 · 형광 · 글머리 / 번호 2수준) Ctrl+V → 글 상자 하나 · text = 슬라이드 표기(** · ⟨ZW⟩*…*⟨ZW⟩ · __ · [[#FF0000|…]] · [[bg:#FFFF00|…]] · • / ◦ 수준마다 빈칸 4 · 1. 2.) · 제목이 섞여 요소 bold/size 없음 · size 20 · align 없음 · color on-surface · 렌더 DOM(굵게 700 · 기울임 italic · 밑줄 underline · 빨강 rgb(255,0,0) · 형광 노랑 · 제목 줄 700) · 알림 '서식째 글로 붙였습니다' · 실행 취소 한 번에 제자리",
     r"""await goS(1); await esc(); const {pd,nw,ids0}=await pasteNew({p:W_TXT,h:W_HTML}); const e=nw[0]||{}; const tst=toastT();
const okT=nw.length===1&&e.type==='text'&&e.text===W_EXP;
const okF=e.size===20&&e.bold===undefined&&e.align===undefined&&e.color==='on-surface'&&e.w===640&&e.lineHeight===1.4;
await until(()=>spanOf(e.id,'굵게'),3000);
const dom={b:st(e.id,'굵게'),i:st(e.id,'기울임'),u:st(e.id,'밑줄'),r:st(e.id,'빨간 글'),hl:st(e.id,'형광'),hd:st(e.id,'회의 제목'),plain:st(e.id,'보통')};
const okD=!!dom.b&&dom.b.fw==='700'&&dom.i&&dom.i.fs==='italic'&&dom.i.fw!=='700'&&dom.u&&/underline/.test(dom.u.td)&&dom.r&&dom.r.col==='rgb(255, 0, 0)'&&dom.hl&&/255, 255, 0/.test(dom.hl.bg)&&dom.hd&&dom.hd.fw==='700';
await undo(); const back=J(ids())===J(ids0);
return (pd&&okT&&okF&&okD&&tst.startsWith('서식째 글로 붙였습니다')&&back)||J({pd,n:nw.length,f:pickF(e),lines:String(e.text||'').split('\n').map(vis),exp:W_EXP.split('\n').map(vis),dom,tst,back});"""),
    ("② F8 같은 HTML 을 Ctrl+Shift+V(글로 붙여넣기) · Ctrl+Alt+V [글로] → 둘 다 글 상자 하나 · text = 서식 없는 글(표기 · ⟨ZW⟩ 없음 · W_TXT 그대로) · 두 결과의 요소 필드 같음 · 알림 '글로 붙였습니다' · 각각 실행 취소",
     r"""await goS(1); await esc(); const ids0=ids();
shiftV(); const a=await pasteNew({p:W_TXT,h:W_HTML}); const ea=a.nw[0]||{}; const ta=toastT(); await undo(); const backA=J(ids())===J(ids0);
await esc(); rdSet({'text/html':W_HTML,'text/plain':W_TXT}); altV(); const op=await until(()=>dlg(),4000); const bs=dlgBtns(); const okP=await pick('text'); await until(()=>newEls(ids0).length>=1,4000); await w(400);
const nb=newEls(ids0), eb=nb[0]||{}; const tb=toastT(); await undo(); const backB=J(ids())===J(ids0);
const clean=(e)=>e.type==='text'&&e.text===W_TXT&&!/\*\*|__|\[\[|~~/.test(e.text)&&zw(e.text)===0&&e.size===20&&e.color==='on-surface'&&e.bold===undefined;
const ok=a.pd&&a.nw.length===1&&clean(ea)&&ta.startsWith('글로 붙였습니다')&&backA&&!!op&&bs.includes('text')&&okP&&nb.length===1&&clean(eb)&&J(pickF(ea))===J(pickF(eb))&&tb.startsWith('글로 붙였습니다')&&backB;
return ok||J({pdA:a.pd,ea:pickF(ea),ta,backA,op:!!op,bs,okP,eb:pickF(eb),tb,backB});"""),
    ("③ F8 회귀 - 메모장 글(text/plain 만 · a*b) · 서식 없는 HTML 문단(<p>보통 글</p>) · Excel 한 칸(ProgId Excel · 한 칸 표 · 그림 파일 포함) → 전과 같은 글 상자(필드 = x 320 · w 640 · size 20 · on-surface · lineHeight 1.4 · 높이 줄 수 × 28 + 8 의 격자 · rawText) · 알림 '글로 붙였습니다' · 각각 실행 취소",
     r"""await goS(1); await esc(); const ids0=ids(); const out={};
const one=async(name,c,exp)=>{const r=await pasteNew(c,1,5000); const e=r.nw[0]||{}; const t=toastT(); await undo(); const back=J(ids())===J(ids0);
  const want={type:'text',x:320,...exp,size:20,color:'on-surface',lineHeight:1.4}; const got=pickF(e); const ok=r.pd&&r.nw.length===1&&J(Object.keys(got).sort().map(k=>[k,got[k]]))===J(Object.keys(want).sort().map(k=>[k,want[k]]))&&t.startsWith('글로 붙였습니다')&&back;
  out[name]={ok,got,toast:t,back}; return ok;};
const r1=await one('notepad',{p:'메모장 첫 줄\r\n둘째 줄 a*b'},{y:328,w:640,h:64,text:'메모장 첫 줄\n둘째 줄 a* b'});
const r2=await one('plainHtml',{p:'보통 글',h:'<meta charset="utf-8"><p>보통 글</p>'},{y:344,w:640,h:40,text:'보통 글'});
const r3=await one('excelOne',{p:'10\r\n',h:XL_HEAD+'<table border=0 cellpadding=0 cellspacing=0><tr><td align=right>10</td></tr></table></body></html>',f:[await pngFile()]},{y:344,w:640,h:40,text:'10'});
return (r1&&r2&&r3)||J(out);"""),
    # 격리 서버는 /w/<id> 없이 직접 열린다 - 작업 공간 서버(5605)를 직접 여는 실사용 길. 전에는 data-nexa-base 가 페이지 주소 전체라 그림이 빠졌다(D1 · NexaClip.baseUrl 로 고침)
    ("④a' D1 직접 연 서버(/w/<id> 없음) 그대로 - 페이지 본문 범위를 같은 작업 공간 슬라이드에 붙이면 복사한 쪽 data-nexa-base = 서버 뿌리(…:5667/) · 그림 요소가 들어감(assets/images/t.png · 엉뚱한 주소를 받지 않음 · '넣지 않은 그림' 알림 없음) · 실행 취소 한 번",
     r"""await goS(2); await esc(); const c=load('PG9'); if(!c) return 'no PG9'; const u0=nU(/page\.html\?deck=zc9page\/assets/);
const {pd,nw,ids0}=await pasteNew(c,4,8000); const tst=toastT(); const types=newEls(ids0).map(e=>e.type), pics=J(newEls(ids0).filter(e=>e.type==='image').map(e=>e.src));
await undo(); const back=J(ids())===J(ids0);
const base=sessionStorage.getItem('zc9_base'), wrong=nU(/page\.html\?deck=zc9page\/assets/)-u0;
const ok=pd&&J(types)===J(['text','table-obj','text','image'])&&base===new URL('/',location.href).href&&wrong===0&&pics===J(['assets/images/t.png'])&&!/넣지 않았습니다/.test(tst);
return (ok&&back)||J({types,pics,base,here:new URL('/',location.href).href,fetchedWrong:wrong,tst,back});"""),
    ("④a F4 페이지 본문 범위(PG9 = 서식 글 · 표 · 글 · 그림 - 복사한 곳 base = 이 작업 공간 주소 · 허브 중계와 같은 꼴)를 같은 작업 공간 슬라이드에 Ctrl+V → 글 상자(서식째 '서식 **굵은** 글') · 표 객체 2×2 · 글 상자 · 그림 요소(assets/images/t.png · 올림 없음) 차례(y 증가) · 알림 '표 1개, 글 상자 2개, 그림 1개를 차례로 붙였습니다' · 실행 취소 한 번",
     r"""await goS(2); await esc(); const c0=load('PG9'); if(!c0) return 'no PG9'; const u0=nU(/\/api\/image/);
const c={p:c0.p,h:c0.h.replace(/data-nexa-base="[^"]*"/,'data-nexa-base="'+new URL('/',location.href).href.replace(/\/+$/,'')+'"')};
const {pd,nw,ids0}=await pasteNew(c,4,8000); const tst=toastT();
const types=nw.map(e=>e.type), ys=nw.map(e=>e.y), im=nw.find(e=>e.type==='image')||{}, tx=nw.filter(e=>e.type==='text').map(e=>e.text), tb=nw.find(e=>e.type==='table-obj');
const ok=pd&&J(types)===J(['text','table-obj','text','image'])&&ys.every((y,i)=>!i||y>ys[i-1])&&tx[0]==='서식 **굵은** 글'&&tx[1]==='그림 앞'&&!!tb&&J(gridOf(tb))===J([['갑','을'],['병','정']])&&im.src==='assets/images/t.png'&&im.w>0&&im.h>0&&nU(/\/api\/image/)===u0&&/^표 1개, 글 상자 2개, 그림 1개를 차례로 붙였습니다/.test(tst);
await undo(); const back=J(ids())===J(ids0);
return (ok&&back)||J({pd,types,ys,tx:tx.map(vis),grid:tb&&gridOf(tb),im:pickF(im),src:im.src,up:nU(/\/api\/image/)-u0,tst,back,base:sessionStorage.getItem('zc9_base'),here:new URL('/',location.href).href});"""),
    ("④b F4 다른 작업 공간(data-nexa-base = 같은 서버 /w/zzother - nexa-clip ws 흉내 · 그 주소의 그림 받기는 가짜 PNG)에서 온 같은 범위 → 그림을 받아(/w/zzother/assets/images/t.png) 이 작업 공간에 올림(/api/image 1번 · NexaImage.upload) · 그림 요소 src = 새로 올린 assets/images/…(t.png 아님) · 글 · 표는 ④a 와 같음 · 실행 취소 한 번",
     r"""await goS(2); await esc(); const c0=load('PG9'); if(!c0) return 'no PG9'; const r0=LSC(); if(r0){r0.ws='/w/zzother';localStorage.setItem('nexa-clip',J(r0));}
const c={p:c0.p,h:c0.h.replace(/data-nexa-base="[^"]*"/,'data-nexa-base="http://127.0.0.1:5667/w/zzother"')}; window.__FAKE={k:'/w/zzother/'}; const f0=nU(/\/w\/zzother\//), u0=nU(/\/api\/image/);
const {pd,nw,ids0}=await pasteNew(c,4,10000); const tst=toastT(); window.__FAKE=null;
const types=nw.map(e=>e.type), im=nw.find(e=>e.type==='image')||{};
const ok=pd&&J(types)===J(['text','table-obj','text','image'])&&nU(/\/w\/zzother\/assets\/images\/t\.png/)-f0===1&&nU(/\/api\/image/)-u0===1&&/^assets\/images\/.+\.png$/.test(im.src||'')&&im.src!=='assets/images/t.png'&&/그림 1개를 차례로/.test(tst);
await undo(); const back=J(ids())===J(ids0);
return (ok&&back)||J({pd,types,src:im.src,fetched:(window.__U||[]).filter(s=>/zzother|api\/image/.test(s)).slice(-4),tst,back});"""),
    ("①' (PPTX 준비) 슬라이드 3 에 ① 과 같은 HTML 을 붙여 남김(chk_clip219_pptx.py 가 내보냄) · id 보관",
     r"""await goS(3); await esc(); const {pd,nw}=await pasteNew({p:W_TXT,h:W_HTML}); const e=nw[0]||{}; sessionStorage.setItem('zc9_keep',e.id||'');
const ok=await until(()=>!S.dirty,15000); return (pd&&e.text===W_EXP&&!!ok)||J({pd,f:pickF(e),saved:!!ok});"""),
    ("⑥a (info) 슬라이드 글 상자(①')를 복사 → text/plain 의 ⟨ZW⟩ 수 · 기울임 줄 · 보관 SLT",
     r"""await goS(3); await esc(); const id=sessionStorage.getItem('zc9_keep'); await down(id); const c=await copyEv(); keep('SLT',c); await esc();
const line=(String(c.p).split(/\r?\n/).find(l=>l.includes('기울임'))||'');
return J({pd:c.pd,zwPlain:zw(c.p),line:vis(line),zwHtml:zw(c.h),plainHasMarks:/\*\*|__|\[\[/.test(c.p)});"""),
    ("⑥b (info) 슬라이드 글 상자 편집 모드(Enter) textContent 의 ⟨ZW⟩ 수 · 기울임 줄 · 손대지 않고 닫은 뒤 text 그대로인가",
     r"""await goS(3); await esc(); const id=sessionStorage.getItem('zc9_keep'); const t0=(EL(id)||{}).text; await down(id); KD('Enter'); const ed=await until(()=>q('#stage .editor'),3000);
if(!ed) return J({editor:false});
const tc=ed.textContent||''; const ps=[...ed.querySelectorAll('.nt-p')].map(p=>p.textContent); const line=ps.find(l=>l.includes('기울임'))||'';
ed.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true})); await until(()=>!q('#stage .editor'),3000); await w(600); await esc();
return J({editor:true,zwEdit:zw(tc),line:vis(line),same:(EL(id)||{}).text===t0});"""),
    WAIT_SAVE,
]

# ---------------------------------------------------------------- 페이지(둘째 방문) - ⑥ 슬라이드 글 상자 → 페이지
PG2 = [
    ("⑥c (info) 슬라이드 글 상자 복사(SLT)를 페이지 본문(p03 끝)에 붙임 → 생긴 글 · 개체 글의 ⟨ZW⟩ 수 · 기울임 줄 · 실행 취소로 제자리",
     r"""const c=load('SLT'); if(!c) return J({noSLT:true}); const b0=J(B()), o0=J(O()), n0=O().length; await esc(); await caretIn('p03',len('p03')); const r=await pasteBody(c); await w(800);
const body=B().map(b=>b.type==='p'?runsT(b):'').join('\n'), objs=O().slice(n0).map(o=>(o.blocks||[]).map(runsT).join('\n'));
const all=body+'\n'+objs.join('\n'); const line=all.split('\n').find(l=>l.includes('기울임'))||'';
const itRun=B().concat(O().flatMap(o=>o.blocks||[])).flatMap(b=>b.runs||[]).find(x=>String(x.t).includes('기울임'));
let k=0; while(k<5&&(J(B())!==b0||J(O())!==o0)){await undo();k++;}
return J({pd:r.pd,bi:r.bi,newObjs:objs.length,zwBody:zw(body),zwObjs:zw(objs.join('')),line:vis(line),italicRun:itRun?{t:vis(itRun.t),i:!!itRun.i}:null,back:J(B())===b0&&J(O())===o0});"""),
    ("(쪽 끝) 늦춰 저장이 끝날 때까지 기다림", r"""await until(()=>!S.dirty,8000); return true;"""),
]

# ---------------------------------------------------------------- 시트 - ⑥ 슬라이드 글 상자 → 시트
SH_HELP = COMMON + r"""
const C=(k)=>{const c=sh().cells[k];return c&&typeof c==='object'?c:{v:c};};
const snap=()=>J({c:sh().cells,d:(sh().drawings||[]).length});
const undoTo=async(s0)=>{let k=0;while(k<5&&snap()!==s0){await undo();k++;}return snap()===s0;};
"""
SH = [
    ("⑥d (info) 슬라이드 글 상자 복사(SLT)를 시트 F6 에 붙임 → 칸 값 · 새 그리기 글의 ⟨ZW⟩ 수 · 기울임 줄 · 실행 취소로 제자리",
     r"""const c=load('SLT'); if(!c) return J({noSLT:true}); const s0=snap(), d0=DR().length; await focusG(5,5); const pd=await pasteEv(c,ED()); await w(800);
const cells=Object.entries(sh().cells).filter(([k])=>k!=='A1').map(([k,v])=>[k,v&&typeof v==='object'?v.v:v]); const nd=DR().slice(d0).map(d=>String(d.text||((d.blocks||[]).map(b=>(b.runs||[]).map(r=>r.t).join('')).join('\n'))));
const all=cells.map(x=>String(x[1])).join('\n')+'\n'+nd.join('\n'); const line=all.split('\n').find(l=>l.includes('기울임'))||'';
const back=await undoTo(s0);
return J({pd,cells:cells.length,newDrawings:nd.length,zwCells:zw(cells.map(x=>x[1]).join('')),zwDrawings:zw(nd.join('')),line:vis(line),back});"""),
    ("(쪽 끝) 늦춰 저장이 끝날 때까지 기다림 · 복사 PNG 설정 되돌림", r"""await until(()=>!S.dirty,8000); localStorage.removeItem('nexa-clipPng'); return true;"""),
]


def steps(prefix, help_, lst, timeout=60000):
    # '(info)' · '(재현)' 단계 = 판정 없이 결과 글을 찍는다(smoke dump)
    return [{"name": n, "js": prefix + help_ + "\n" + js, "timeout": timeout, **({"dump": True} if "(info)" in n or "(재현)" in n else {})} for n, js in lst]


doc = {"base": "http://127.0.0.1:5667", "timeout": 600, "ignoreErrors": "127\\.0\\.0\\.1:5999|/w/zzother/assets/", "pages": [
    {"url": "/studio/#tbltest/1", "wait": 2500, "steps": [{"name": "클립 219 시험 문서 만들기(슬라이드 zc9slide · 페이지 zc9page · 시트 zc9sheet) · 복사 PNG 끔", "js": MAKE}]},
    {"url": "/studio/page.html?deck=zc9page", "wait": 2500, "steps": steps(PPRE, PG_HELP, PG1)},
    {"url": "/studio/#zc9slide/1", "wait": 2500, "steps": steps(SPRE, SL_HELP, SL)},
    {"url": "/studio/page.html?deck=zc9page&r=2", "wait": 2500, "steps": steps(PPRE, PG_HELP, PG2)},
    {"url": "/studio/sheet.html?deck=zc9sheet", "wait": 2500, "steps": steps(XPRE, SH_HELP, SH)},
]}
out = SC / "clip219_ui_test.json"
out.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
print("ok", out)
