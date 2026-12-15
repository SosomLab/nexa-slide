# clip223_ui_test.json 만들기(0.25.223 클립보드 - PG-178 f2c9acb · PG-182 42e16b9 · PG-181 a61f40d · PG-163 848f393 · PG-170 앞 절반 e9d2342)
# 본보기 = mk_clip222.py · mk_clip221.py · mk_t2gaps.py - clipx_test 의 준비 · 도우미를 빌려 덱 이름만 바꾼다. 서버 PC 클립보드를 읽는 길(/api/clip-*)은 모두 가짜 응답.
# 판정:
#   PG-178 시트 오른쪽 클릭 '붙여넣기'(navigator.clipboard.read 가짜) = Ctrl+V 와 같은 결과 - Excel 꼴 HTML 표(서식 · 병합) · 그림만 → 칸에 그림 · 슬라이드 도형(개체 기록) → 떠 있는 도형 ·
#          read 거절(NotAllowedError) + readText 거절 → 'Ctrl+V 로 붙여넣으세요…' 알림 · read 거절 + readText 허용 → 글 · read() 없음 → 글만 / 개체 복사 뒤 같은 글만 든 클립보드 = 글(0.25.224 PG-170 뒤 절반부터 판정 - 전에는 info)
#   PG-182 페이지 굵게 · 기울임 글 → 슬라이드 글 편집 중 Ctrl+V = 표기(** *) · 폭 없는 글자는 표기 막음 자리에만 / Ctrl+Shift+V = 글 / 표 · Excel HTML = 글 / 여러 줄 = 문단 / 표 칸 편집도 같음
#   PG-181 같은 기기 원본 없음(nomatch · S.clip · 기록 지움) - B2:B4(B4 =SUM(B2:B3)) → D10 = D12 =SUM(D10:D11) · '수식 대신 값' 알림 없음 / 절대 참조 · 모르는 함수 = 값 + 알림 / Excel HTML 의 x:fmla = 전처럼 값
#   PG-163 페이지 본문에 웹 HTML(받을 수 있는 그림 + 글) → img src = 작업 공간 경로 / 못 받음 · 404 JSON · 그림 아닌 응답 → 외부 주소 그대로 + 알림 '외부 주소 그대로 둔 그림 1개(…)' / 영어 / 슬라이드 · 시트는 그 알림 없음
#   PG-170 페이지 표 칸 문단 둘 → 본문 범위 복사 text/plain = 칸 범위 복사와 같은 TSV(따옴표 칸) → 시트에 글만 붙이면 한 칸 안 줄바꿈 / 한 칸 표 · htmlParts 길은 전과 같음(빈칸으로 이음)
# 단계 이름에 '(info)' · '(재현)' 이 붙은 것 = 판정 없이 값을 덤프한다(dump)
import json
from pathlib import Path

SC = Path(__file__).resolve().parents[4] / "studio" / "tests" / "scenarios"
src = json.loads((SC / "clipx_test.json").read_text(encoding="utf-8"))
REN = [("zclippage", "zc23page"), ("zclipsheet", "zc23sheet"), ("zclips", "zc23slide")]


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

# ---------------------------------------------------------------- 알림 문구(제품 · en.js 와 같은 글)
KO = {
    "web1": "외부 주소 그대로 둔 그림 1개(오프라인에서는 보이지 않습니다)",
    "xl": "수식은 서버 PC 에서 편집할 때만 따라옵니다 - 이 기기에서는 수식 대신 값으로 붙였습니다",
    "deny": "Ctrl+V 로 붙여넣으세요(브라우저가 클립보드 읽기를 막았습니다)",
}
EN = {"web1": "Kept 1 picture(s) at their web address (they will not show offline)"}
FAILURL = "http://127.0.0.1:5999/web2.png"

# 세 화면 공용 - /api/clip-* 가짜(부른 본문 window.__T · 응답 window.__R) · 모든 fetch 주소 window.__U · /api/image 올린 이름 window.__IMG ·
# window.__FAKE = {k} 이면 그 글이 든 주소는 PNG · __F404 = 그 글이 든 주소는 404 JSON · __FJSON = 200 JSON(그림 아님) · 까닭 알림 간격 짧게(__nxNoticeMs)
COMMON = r"""
const tap=()=>{if(window.__T)return;window.__T={};window.__U=[];window.__IMG=[];window.__FAKE=null;window.__F404=null;window.__FJSON=null;window.__R={'/api/clip-paste':{ok:false,reason:'none'},'/api/clip-sheet':{ok:false,reason:'nomatch'},'/api/clip-native':{ok:true},'/api/clip-xls':{ok:true},'/api/clip-file':{ok:false,reason:'nomatch'},'/api/clip-png':{ok:false,reason:'stub'}};
  const f0=window.fetch.bind(window);
  window.fetch=async(u,o)=>{const s=String(u&&u.url||u); window.__U.push(s);
    if(s.includes('/api/image')&&o&&String(o.method||'').toUpperCase()==='POST'){let nm=null;try{nm=JSON.parse(o.body).name;}catch(e){} window.__IMG.push(nm);}
    if(window.__FAKE&&s.includes(window.__FAKE.k)) return new Response(await mkPng(48,32),{status:200,headers:{'Content-Type':'image/png'}});
    if(window.__F404&&s.includes(window.__F404)) return new Response(JSON.stringify({ok:false,error:'not found'}),{status:404,headers:{'Content-Type':'application/json'}});
    if(window.__FJSON&&s.includes(window.__FJSON)) return new Response(JSON.stringify({ok:true,note:'not an image'}),{status:200,headers:{'Content-Type':'application/json'}});
    const k=Object.keys(window.__R).find(x=>s.includes(x)); if(!k) return f0(u,o);
    let b=null;try{b=JSON.parse((o||{}).body||'null');}catch(e){} (window.__T[k]=window.__T[k]||[]).push(b); const r=window.__R[k]; const v=typeof r==='function'?r(b):r;
    return new Response(JSON.stringify(v||{}),{status:200,headers:{'Content-Type':'application/json'}});};};
tap(); window.__nxNoticeMs=80;
const nT=(k)=>(window.__T[k]||[]).length; const nImg=()=>window.__IMG.length;
const up=(v)=>String(v||'').toUpperCase(); const zw=(s)=>(String(s==null?'':s).match(/[ ​]/g)||[]).length; const strip=(s)=>String(s==null?'':s).replace(/[ ​]/g,'');
// 폭 없는 글자(U+200A · U+200B)가 모두 표기 글자(* _ ~ = [ ] ^ { }) 곁에만 있는가 - 표기 막음 자리
const zwOk=(t)=>{const s=String(t==null?'':t); for(let i=0;i<s.length;i++){if(/[ ​]/.test(s[i])){const a=s[i-1]||'', b=s[i+1]||''; if(!(/[*_~=\[\]^{}]/.test(a)||/[*_~=\[\]^{}]/.test(b))) return false;}} return true;};
const pngFile=async()=>new File([await mkPng(40,30)],'clip.png',{type:'image/png'});
const clrT=()=>{const t=q('#toast'); if(t) t.textContent='';};
const hasKo=(s)=>/[가-힣]/.test(String(s||''));
const NEWPIC=/^assets\/images\/.+\.png$/;
const watchT=()=>{const seen=[],t0=performance.now(); let last=toastT(); const mo=new MutationObserver(()=>{const t=toastT(); if(t&&t!==last) seen.push({t,ms:Math.round(performance.now()-t0)}); last=t;}); const el=q('#toast'); if(el) mo.observe(el,{childList:true,characterData:true,subtree:true,attributes:true}); return {seen,stop:()=>mo.disconnect()};};
""" + "const KO=" + json.dumps(KO, ensure_ascii=False) + ", EN=" + json.dumps(EN, ensure_ascii=False) + ", FAILURL=" + json.dumps(FAILURL) + ";\n" + r"""
const H_OK='<p>웹 글 앞</p><p><img src="http://zzok.test/web1.png" width="40" height="30"></p><p>웹 글 뒤</p>';
const H_FAIL='<p>웹 글 앞</p><p><img src="'+FAILURL+'" width="40" height="30"></p><p>웹 글 뒤</p>';
const H_404='<p>웹 글 앞</p><p><img src="http://zz404.test/web3.png" width="40" height="30"></p><p>웹 글 뒤</p>';
const H_JSON='<p>웹 글 앞</p><p><img src="http://zzjson.test/web4.png" width="40" height="30"></p><p>웹 글 뒤</p>';
const P_WEB='웹 글 앞\n\n웹 글 뒤';
"""

# ---------------------------------------------------------------- 시험 문서
P = lambda i, t: {"id": i, "type": "p", "runs": [{"t": t}]}  # noqa: E731
CELL = lambda i, *ps: {"id": i, "blocks": [P(i + "p" + str(k), t) for k, t in enumerate(ps)]}  # noqa: E731
TQ2 = {"id": "tq2", "type": "table", "cols": [50, 50], "rows": [
    {"id": "kr1", "cells": [CELL("k11", "머리"), CELL("k12", "첫 줄", "둘째 줄")]},
    {"id": "kr2", "cells": [CELL("k21", "가"), CELL("k22", "말 \"인용\"")]}]}
T1C = {"id": "t1c", "type": "table", "cols": [100], "rows": [{"id": "jr1", "cells": [CELL("j11", "한 칸 첫", "한 칸 둘")]}]}
BLOCKS = [{"id": "p01", "type": "p", "runs": [{"t": "보통 "}, {"t": "굵게", "b": True}, {"t": " 그리고 "}, {"t": "기울", "i": True}]},
          P("p02", "둘째 문단"), P("p05", "표 앞 문단"), TQ2, P("p06", "표 뒤 문단"), P("p07", "한 칸 앞"), T1C, P("p08", "한 칸 뒤"), P("p09", "끝 문단")]
SLIDE = {"id": "zc23slide", "title": "클립 223 슬라이드", "slides": [
    {"id": "s1", "elements": [
        {"id": "tx", "type": "text", "x": 40, "y": 200, "w": 900, "h": 60, "text": "편집할 글", "size": 20},
        {"id": "rf", "type": "rect", "x": 40, "y": 40, "w": 240, "h": 100, "fill": "#DDEEFF"},
        {"id": "tb", "type": "table-obj", "x": 40, "y": 400, "w": 600, "h": 120, "cols": [{"w": 1}, {"w": 1}],
         "rows": [{"cells": ["칸", "둘"]}, {"cells": ["셋", "넷"]}], "style": {"header": False, "size": 16}}]},
    {"id": "s2", "elements": [{"id": "z2", "type": "text", "x": 40, "y": 640, "w": 200, "h": 40, "text": "붙일 곳", "size": 16}]},
]}
SHEET = {"id": "zc23sheet", "title": "클립 223 시트", "kind": "sheet", "slides": [], "sheets": [{"id": "t01", "name": "S", "cells": {
    "A1": "가", "B2": 1, "B3": 2, "B4": {"f": "=SUM(B2:B3)", "v": 3}, "F2": 1, "F3": 2, "F4": {"f": "=SUM($F$2:$F$3)", "v": 3},
    "H2": 1, "H3": 2, "H4": {"f": "=FOOBAR(H2:H3)"}},
    "drawings": [{"type": "shape", "id": "SH", "shape": "rect", "at": "M2", "w": 120, "h": 50, "fill": "#FFEEAA", "line": {"c": "#333333", "w": 1}, "text": "시트 도형"}]}]}

MAKE = r"""const put=async(id,d)=>(await fetch('/api/deck/'+id,{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)})).status;
const tp=await (await fetch('/api/deck/zzcmpage')).json();
const page={...tp,id:'zc23page',title:'클립 223 페이지',blocks:%s,objects:[]}; delete page.version;
const a=await put('zc23slide',%s); const b=await put('zc23page',page); const c=await put('zc23sheet',%s);
sessionStorage.clear(); localStorage.removeItem('nexa-clip'); localStorage.removeItem('nexa-clipNative');
sessionStorage.setItem('zc23_lang', localStorage.getItem('nexa-lang')==null?'\u0000':localStorage.getItem('nexa-lang'));
localStorage.setItem('nexa-clipPng','0');  // 복사 때 PNG 를 건너뛴다(마지막 단계가 지운다)
const ok=await until(async()=>document.querySelector('#deckTabs button[data-deck="zc23slide"]'),15000);
return (a===200&&b===200&&c===200&&!!ok)||JSON.stringify({a,b,c,ok:!!ok});""" % (
    json.dumps(BLOCKS, ensure_ascii=False), json.dumps(SLIDE, ensure_ascii=False), json.dumps(SHEET, ensure_ascii=False))

# ---------------------------------------------------------------- 페이지(복사 준비 · PG-170 · PG-163)
PG_HELP = COMMON + r"""
const rng=async(a,ao,f,fo)=>{await esc(); S.csel=null; E.ed.focus(); E.ed.select({id:a,off:ao},{id:f,off:fo}); await w(250);};
const lenOf=(id)=>runsT(B().find(b=>b.id===id)||{});
const nl=(s)=>String(s==null?'':s).replace(/\r\n?/g,'\n');
const srcs=()=>NexaRich.imageSrcs(B());
const undoB=async(b0)=>{let k=0; while(k<5&&J(B())!==b0){await undo();k++;} return J(B())===b0;};
const webPaste=async(h,p)=>{await esc(); await caretIn('p02',0); const b0=J(B()), i0=nImg(), u0=window.__U.length; clrT(); const W=watchT(); const r=await pasteBody({p:p||P_WEB,h}); return {b0,i0,u0,W,r};};
const webBad=async(h,url,kind,want)=>{if(kind) window[kind]=url.split('/')[2]; const {b0,i0,u0,W,r}=await webPaste(h); await until(()=>W.seen.some(s=>s.t===want),10000); await w(400); W.stop(); if(kind) window[kind]=null;
  const ss=srcs(), bt=btext(), tried=window.__U.slice(u0).some(u=>u.includes(url));
  const ok=ss.includes(url)&&W.seen.filter(s=>s.t===want).length===1&&nImg()===i0&&bt.includes('웹 글 앞')&&bt.includes('웹 글 뒤')&&!ss.some(s=>NEWPIC.test(s))&&tried;
  const back=await undoB(b0); return (ok&&back)||J({r,ss,bt,seen:W.seen,ups:nImg()-i0,tried,back});};
"""
PG = [
    ("(준비) 페이지 p01('보통 ' + 굵게 '굵게' + ' 그리고 ' + 기울임 '기울') 본문 범위 복사 → 보관 PGB · HTML 에 <b>|<strong> 굵게 · <i>|<em> 기울 · 글 '보통 굵게 그리고 기울'",
     r"""await rng('p01',0,'p01',lenOf('p01')); const c=await copyEv(); keep('PGB',c); await esc();
const ok=c.pd&&/<(b|strong)\b[^>]*>[^<]*굵게|font-weight:\s*(bold|700)[^>]*>[^<]*굵게/i.test(c.h)&&/<(i|em)\b[^>]*>[^<]*기울|font-style:\s*italic[^>]*>[^<]*기울/i.test(c.h)&&nl(c.p).replace(/\n+$/,'')==='보통 굵게 그리고 기울';
return ok||J({pd:c.pd,p:c.p,h:c.h.slice(0,800)});"""),
    ("PG-170a 표 tq2(머리 · [첫 줄 / 둘째 줄] / 가 · 말 \"인용\") 칸 범위 복사 text/plain 과 본문 범위(표만 - p05 끝 ~ p06 앞) 복사 text/plain 이 같음 = '머리\\t\"첫 줄\\n둘째 줄\"\\n가\\t\"말 \"\"인용\"\"\"' · 보관 TQB(본문) · TQC(칸)",
     r"""await esc(); await caretIn('p01',0); S.csel={tid:'tq2',ids:['k11','k12','k21','k22'],a:'k11'}; const cc=await copyEv(); S.csel=null; await esc(); keep('TQC',cc);
await rng('p05',lenOf('p05'),'p06',0); const cb=await copyEv(); keep('TQB',cb); await esc();
const want='머리\t"첫 줄\n둘째 줄"\n가\t"말 ""인용""'+'"';const pc=nl(cc.p).replace(/\n$/,''), pb=nl(cb.p);
const ok=cc.pd&&cb.pd&&pc===want&&pb===pc;
return ok||J({cell:cc.p,body:cb.p,want,eq:pb===pc,bodyTrim:pb.replace(/^\n+|\n+$/g,'')===pc});"""),
    ("PG-170b 섞인 본문 범위(p05 처음 ~ p06 끝 - 문단 + 표 + 문단) text/plain = '표 앞 문단\\n' + 칸 범위 TSV + '\\n표 뒤 문단' · 보관 TQM",
     r"""const cc=load('TQC'); if(!cc) return 'no TQC'; await rng('p05',0,'p06',lenOf('p06')); const c=await copyEv(); keep('TQM',c); await esc();
const want='표 앞 문단\n'+nl(cc.p).replace(/\n$/,'')+'\n표 뒤 문단'; const got=nl(c.p).replace(/\n$/,'');
return (c.pd&&got===want)||J({got,want});"""),
    ("PG-170c 한 칸 표(칸 안 문단 둘) - 본문 범위(p07 ~ p08) 복사 HTML 을 공용 조각(NexaClip.htmlParts)으로 읽으면 전과 같음: 글 조각 하나 '한 칸 앞\\n한 칸 첫 한 칸 둘\\n한 칸 뒤'(칸 문단은 빈칸으로 · 따옴표 없음)",
     r"""await rng('p07',0,'p08',lenOf('p08')); const c=await copyEv(); keep('T1C',c); await esc(); const hp=NexaClip.htmlParts(c.h)||{parts:[]};
const ps=hp.parts.map(p=>({kind:p.kind,text:p.text}));
const ok=c.pd&&ps.length===1&&ps[0].kind==='text'&&ps[0].text==='한 칸 앞\n한 칸 첫 한 칸 둘\n한 칸 뒤';
return ok||J({ps,p:c.p});"""),
    ("(info) PG-170c 한 칸 표 본문 범위 복사의 text/plain(TSV 규칙이 한 칸 표에도 걸리는가)",
     r"""const c=load('T1C'); return J({p:c&&c.p});"""),
    ("PG-163a 웹 HTML(글 + 받을 수 있는 그림 http://zzok.test/web1.png - 가짜 fetch PNG) → 페이지 본문(p02 앞) Ctrl+V → 그림 src = 작업 공간 경로(assets/images/…png) · 외부 주소 남지 않음 · 글 앞 · 뒤 그대로 · /api/image 1번 · '외부 주소…' 알림 없음 · 실행 취소",
     r"""window.__FAKE={k:'zzok.test'}; const {b0,i0,W,r}=await webPaste(H_OK); await until(()=>srcs().some(s=>NEWPIC.test(s)),8000); await w(800); W.stop(); window.__FAKE=null;
const ss=srcs(), bt=btext(); const ok=ss.filter(s=>NEWPIC.test(s)).length===1&&ss.length===1&&!J(B()).includes('zzok.test')&&bt.includes('웹 글 앞')&&bt.includes('웹 글 뒤')&&nImg()-i0===1&&!W.seen.some(s=>/외부 주소/.test(s.t));
const back=await undoB(b0); return (ok&&back)||J({r,ss,bt,seen:W.seen,ups:nImg()-i0,back});"""),
    ("PG-163b 받을 수 없는 그림(127.0.0.1:5999 - 연결 거절) → 그림 주소 그대로(빼지 않음) · 알림 '외부 주소 그대로 둔 그림 1개(오프라인에서는 보이지 않습니다)' 한 번 · 올리기 없음 · 글 그대로 · 실행 취소",
     r"""return await webBad(H_FAIL,FAILURL,null,KO.web1);"""),
    ("PG-163c 그림 주소가 404 JSON 을 줌(가짜 fetch) → 그림으로 올리지 않음 · 주소 그대로 · 같은 알림 · 실행 취소",
     r"""return await webBad(H_404,'http://zz404.test/web3.png','__F404',KO.web1);"""),
    ("PG-163d 그림 주소가 200 JSON(그림 아님)을 줌 → 올리지 않음 · 주소 그대로 · 같은 알림 · 실행 취소",
     r"""return await webBad(H_JSON,'http://zzjson.test/web4.png','__FJSON',KO.web1);"""),
    ("(쪽 끝) 늦춰 저장이 끝날 때까지 기다림", r"""await until(()=>!S.dirty,8000); return true;"""),
]
PG_EN = [
    ("PG-163e 영어 페이지(?lang=en) PG-163b → 알림 'Kept 1 picture(s) at their web address (they will not show offline)' · 알림에 한글 없음 · 주소 그대로",
     r"""const res=await webBad(H_FAIL,FAILURL,null,EN.web1); const t=toastT(); return (res===true&&!hasKo(t))||J({res,t});"""),
    ("(끝) 늦춰 저장 · 복사 PNG · 표시 언어 되돌림",
     r"""await until(()=>!S.dirty,8000); localStorage.removeItem('nexa-clipPng'); localStorage.removeItem('nexa-clipNative'); const pv=sessionStorage.getItem('zc23_lang'); if(pv==null||pv==='\u0000') localStorage.removeItem('nexa-lang'); else localStorage.setItem('nexa-lang',pv); return true;"""),
]

# ---------------------------------------------------------------- 슬라이드(PG-182 · 도형 복사 준비 · PG-163 슬라이드)
SL_HELP = COMMON + r"""
const downC=async(id)=>{const el=E(id); if(!el) return false; const r=el.getBoundingClientRect(); await down(id,{clientX:r.left+r.width/2,clientY:r.top+r.height/2}); return true;};
const undoTo=async(ids0)=>{let k=0; while(k<4&&J(ids())!==J(ids0)){await undo();k++;} return J(ids())===J(ids0);};
const edStart=async(id)=>{await esc(); await down(id); KD('Enter'); await until(()=>S.editing&&S.editing.rich,3000); await w(300); return S.editing&&S.editing.rich?S.editing:null;};
const cellStart=async(id,r,c)=>{await esc(); await downC(id); S.cell={id,set:new Set([r+','+c]),anchor:[r,c]}; KD('Enter'); await until(()=>S.editing&&S.editing.rich&&S.editing.cell,3000); await w(300); return S.editing&&S.editing.cell?S.editing:null;};
const edLine=()=>{const R=S.editing.rich, b=R.blocks[R.blocks.length-1]; return {id:b.id,t:(b.runs||[]).map(r=>r.t||'').join('')};};
const edSel=async(a,f)=>{const R=S.editing.rich, L=edLine(); R.ed.select({id:L.id,off:a},{id:L.id,off:f==null?L.t.length:f}); document.dispatchEvent(new Event('selectionchange')); await w(200);};
const edEnd=async()=>{if(S.editing){KD('Escape',{},S.editing.ed); await w(500);} return !S.editing;};
const edPaste=async(dt)=>{const ed=S.editing.ed, tg=ed.querySelector('[data-id]')||ed; const ev=CE('paste',dt,tg); let bi=null;
  if(!ev.defaultPrevented){const b=new InputEvent('beforeinput',{inputType:'insertFromPaste',dataTransfer:dt,bubbles:true,cancelable:true}); tg.dispatchEvent(b); bi=b.defaultPrevented;} return {pd:ev.defaultPrevented,bi};};
const DT=(p,h)=>{const d=new DataTransfer(); if(p!=null) d.setData('text/plain',p); if(h) d.setData('text/html',h); return d;};
// tx 글 편집 끝에 붙이고(pre = 붙이기 전에 할 일) 편집을 마친 글 → 실행 취소로 제자리
const txPaste=async(dt,pre)=>{await goS(1); const t0=EL('tx').text; const st=await edStart('tx'); if(!st) return {err:'no edit'}; await edSel(edLine().t.length,edLine().t.length); if(pre) await pre(S.editing.ed);
  const r=await edPaste(dt); await w(600); await edEnd(); const t1=(EL('tx')||{}).text||''; let k=0; while(k<3&&(EL('tx')||{}).text!==t0){await undo();k++;} return {r,t1,back:(EL('tx')||{}).text===t0};};
const XLH='<html xmlns:o="urn:schemas-microsoft-com:office:office" xmlns:x="urn:schemas-microsoft-com:office:excel"><head><meta name=ProgId content=Excel.Sheet><meta name=Generator content="Microsoft Excel 15"></head><body><table><tr><td style="font-weight:700">엑셀</td><td style="font-style:italic">칸</td></tr></table></body></html>';
"""
SL = [
    ("(준비) 슬라이드 사각형 rf 개체 복사 → 보관 RF(시트 메뉴 붙여넣기용)",
     r"""await goS(1); await esc(); await downC('rf'); const c=await copyEv(); keep('RF',c); const r=LSC()||{}; await esc();
return (c.pd&&J((r.portable||[]).map(x=>x.kind))===J(['shape']))||J({pd:c.pd,portable:r.portable});"""),
    ("PG-182a 페이지 복사(PGB - '보통 ' · **굵게** · ' 그리고 ' · *기울*) → 슬라이드 글 상자 tx 글 편집 중 끝에 Ctrl+V → 편집을 마친 tx 글 = '편집할 글보통 **굵게** 그리고 *기울*'(폭 없는 글자 빼고) · 한 줄 · 폭 없는 글자는 표기 글자 곁에만 · 실행 취소",
     r"""const c=load('PGB'); if(!c) return 'no PGB'; const {r,t1,back,err}=await txPaste(DT(c.p,c.h)); if(err) return err; const s1=strip(t1);
const ok=s1==='편집할 글보통 **굵게** 그리고 *기울*'&&zwOk(t1)&&!t1.includes('\n');
return (ok&&back)||J({r,t1,zw:zw(t1),s1,back});"""),
    ("PG-182b 같은 클립보드를 Ctrl+Shift+V(글로) → tx 글 = '편집할 글보통 굵게 그리고 기울'(표기 없음) · 실행 취소",
     r"""const c=load('PGB'); if(!c) return 'no PGB'; const {r,t1,back,err}=await txPaste(DT(c.p,c.h),async(ed)=>{shiftV(ed); await w(50);}); if(err) return err; await w(1600);
const ok=strip(t1)==='편집할 글보통 굵게 그리고 기울'&&!t1.includes('*');
return (ok&&back)||J({r,t1,back});"""),
    ("PG-182c 표 HTML(2×2 · 굵게 칸) · Excel HTML(굵게 · 기울임 칸) → 글로(표기 없음) · 표는 줄마다 문단(2줄) · 실행 취소",
     r"""const T='<table><tr><td><b>가</b></td><td>나</td></tr><tr><td>다</td><td><i>라</i></td></tr></table>';
const a=await txPaste(DT('가\t나\n다\t라',T)); const b=await txPaste(DT('엑셀\t칸',XLH));
const oa=!/[*\[]/.test(a.t1)&&a.t1.split('\n').length===2&&strip(a.t1).replace(/\s/g,'')==='편집할글가나다라';
const ob=!/[*\[]/.test(b.t1)&&!b.t1.includes('\n')&&strip(b.t1).replace(/\s/g,'')==='편집할글엑셀칸';
return (oa&&ob&&a.back&&b.back)||J({a,b});"""),
    ("PG-182d 여러 줄 서식 HTML(<p><b>첫</b> 줄</p><p><i>둘째</i> 줄</p>) → 문단 둘: 1줄 '편집할 글**첫** 줄' · 2줄 '*둘째* 줄' · 실행 취소",
     r"""const {r,t1,back,err}=await txPaste(DT('첫 줄\n둘째 줄','<p><b>첫</b> 줄</p><p><i>둘째</i> 줄</p>')); if(err) return err; const L=strip(t1).split('\n');
const ok=L.length===2&&L[0]==='편집할 글**첫** 줄'&&L[1]==='*둘째* 줄'&&zwOk(t1);
return (ok&&back)||J({r,t1,L,back});"""),
    ("PG-182e 슬라이드 표 tb 칸(0,0 '칸') 편집 중 끝에 PGB Ctrl+V → 칸 글 = '칸보통 **굵게** 그리고 *기울*'(폭 없는 글자 빼고) · 폭 없는 글자는 표기 곁에만 · 다른 칸 그대로 · 실행 취소",
     r"""const c=load('PGB'); if(!c) return 'no PGB'; await goS(1); const cell=(r,k)=>{const x=((EL('tb').rows[r]||{}).cells||[])[k]; return x&&typeof x==='object'?String(x.v==null?(x.text==null?'':x.text):x.v):String(x==null?'':x);};
const r0=J(EL('tb').rows); const st=await cellStart('tb',0,0); if(!st) return J({err:'no cell edit',editing:!!S.editing,cell:S.cell&&{id:S.cell.id,anchor:S.cell.anchor}});
await edSel(edLine().t.length,edLine().t.length); const r=await edPaste(DT(c.p,c.h)); await w(600); await edEnd(); const v=cell(0,0), s=strip(v);
const ok=s==='칸보통 **굵게** 그리고 *기울*'&&zwOk(v)&&cell(0,1)==='둘'&&cell(1,0)==='셋';
let k=0; while(k<3&&J(EL('tb').rows)!==r0){await undo();k++;} const back=J(EL('tb').rows)===r0;
return (ok&&back)||J({r,v,s,rows:EL('tb').rows,back});"""),
    ("PG-163s 슬라이드 캔버스에 웹 HTML(글 + 받을 수 없는 그림) Ctrl+V → 페이지 전용 알림('외부 주소 그대로 둔 그림…') 없음 · 붙여넣기는 됨(새 요소) · 실행 취소",
     r"""await goS(2); await esc(); const ids0=ids(); clrT(); const W=watchT(); const pd=await pasteEv({p:P_WEB,h:H_FAIL},document.body); await until(()=>newEls(ids0).length>=1,6000); await w(2500); W.stop(); const nw=newEls(ids0);
const ok=nw.length>=1&&!W.seen.some(s=>/외부 주소|web address/.test(s.t)); const back=await undoTo(ids0);
return (ok&&back)||J({pd,nw:nw.map(e=>({type:e.type,text:e.text,src:e.src})),seen:W.seen,back});"""),
    ("(쪽 끝) 늦춰 저장이 끝날 때까지 기다림", r"""const ok=await until(()=>!S.dirty,15000); return ok?true:'dirty 가 풀리지 않음';"""),
]

# ---------------------------------------------------------------- 시트
SH_HELP = COMMON + r"""
const snap=()=>J({c:sh().cells,d:DR()});
const snapM=()=>J({c:sh().cells,m:sh().merges||[],d:DR().map(d=>({type:d.type,at:d.at,w:d.w,h:d.h,shape:d.shape,fill:d.fill,text:d.text}))});
const undoTo=async(s0)=>{let k=0;while(k<6&&snap()!==s0){await undo();k++;}return snap()===s0;};
const co=(k)=>{const c=sh().cells[k];return c&&typeof c==='object'?c:(c==null?null:{v:c});};
const A=(r,c)=>String.fromCharCode(65+c)+(r+1);
const cellVF=(k)=>{const x=sh().cells[k]; if(x==null) return null; return x&&typeof x==='object'?{v:x.v,f:x.f}:{v:x};};
const blk=(r0,c0,h,wd)=>Array.from({length:h},(_,i)=>Array.from({length:wd},(_,j)=>cellVF(A(r0+i,c0+j))));
const pasteDr=async(c,n,ms)=>{await focusG(14,1); const ids0=DID(); const pd=await pasteEv(c,ED()); await until(()=>newDr(ids0).length>=(n||1),ms||8000); await w(500); return {pd,nw:newDr(ids0),ids0};};
const undoDr=async(ids0)=>{let k=0; while(k<4&&DR().length!==ids0.length){await undo();k++;} return J(DID())===J(ids0);};
const downD=async(id)=>{const el=de(id); if(!el) return false; const r=el.getBoundingClientRect(); await down(el,{clientX:r.left+r.width/2,clientY:r.top+r.height/2}); return true;};
const copyRange=async(g)=>{await focusG(g.r1,g.c1); X.selectRange(g); ED().focus(); await w(150); return await copyEv('copy',ED());};
// 다른 창 · 다른 기기처럼 - 이 화면 복사(S.clip) · 개체 기록 지움 · 서버 원본 없음(nomatch)
const forget=()=>{S.clip=null; localStorage.removeItem('nexa-clip'); window.__R['/api/clip-sheet']={ok:false,reason:'nomatch'};};
// 오른쪽 클릭 메뉴의 '붙여넣기'(칸 r, c 에서)
const cellTd=(r,c)=>q('#grid td[data-r="'+r+'"][data-c="'+c+'"]')||q('td[data-r="'+r+'"][data-c="'+c+'"]');
const mi=(t)=>[...document.querySelectorAll('.menu button')].find(b=>[...b.querySelectorAll('span')].filter(s=>!s.classList.contains('k')).some(s=>s.textContent.trim()===t));
const menuPaste=async(r,c)=>{await focusG(r,c); const td=cellTd(r,c); if(!td) return 'no td'; const rc=td.getBoundingClientRect(); td.dispatchEvent(new MouseEvent('contextmenu',{bubbles:true,cancelable:true,button:2,clientX:rc.left+5,clientY:rc.top+5})); await w(300);
  const b=mi('붙여넣기'); if(!b) return 'no menu item'; b.click(); await w(900); return true;};
const NC=navigator.clipboard;
const XLM='<html xmlns:o="urn:schemas-microsoft-com:office:office" xmlns:x="urn:schemas-microsoft-com:office:excel"><head><meta name=ProgId content=Excel.Sheet><meta name=Generator content="Microsoft Excel 15"></head><body><!--StartFragment--><table border=0 cellpadding=0 cellspacing=0><tr><td colspan=2 style="font-weight:700;background:#FFEEAA">머리 칸</td></tr><tr><td>가</td><td align=right x:num="12">12</td></tr><tr><td>나</td><td align=right x:num="34">34</td></tr></table><!--EndFragment--></body></html>';
const XLMP='머리 칸\t\r\n가\t12\r\n나\t34\r\n';
const XLF='<html xmlns:o="urn:schemas-microsoft-com:office:office" xmlns:x="urn:schemas-microsoft-com:office:excel"><head><meta name=ProgId content=Excel.Sheet><meta name=Generator content="Microsoft Excel 15"></head><body><!--StartFragment--><table border=0 cellpadding=0 cellspacing=0><tr><td align=right x:num="1">1</td></tr><tr><td align=right x:num="2">2</td></tr><tr><td align=right x:num="3" x:fmla="=SUM(A1:A2)">3</td></tr></table><!--EndFragment--></body></html>';
const XLFP='1\r\n2\r\n3\r\n';
"""


def fx_bad(rng, want_h):
    # 원본 없이 붙였을 때 값 + 알림(PG-181 - 절대 참조 · 모르는 함수)
    return r"""const c=await copyRange(%s); forget(); await focusG(9,3); const s0=snap(), n0=nT('/api/clip-sheet'); clrT(); const W=watchT();
const pd=await pasteEv(c,ED()); await until(()=>co('D12')!=null,5000); await until(()=>W.seen.some(s=>s.t===KO.xl),4000); await w(300); W.stop();
const d=['D10','D11','D12'].map(cellVF), g=N.parseHtmlTable(c.h)||[]; const fm=[...(c.h.matchAll(/x:fmla="([^"]*)"/g))].map(m=>m[1]);
const ok=pd&&(%s)&&d[0].v===1&&d[1].v===2&&!d[2].f&&W.seen.filter(s=>s.t===KO.xl).length===1&&nT('/api/clip-sheet')-n0===1;
const back=await undoTo(s0); return (ok&&back)||J({pd,fm,fxAll:g.fxAll,fx:g.fx,d,seen:W.seen,calls:nT('/api/clip-sheet')-n0,back});""" % (rng, want_h)


SH = [
    ("PG-181a 원본 없음(S.clip · 개체 기록 지움 · /api/clip-sheet nomatch) - B2:B4(1 · 2 · B4 =SUM(B2:B3)) 복사 → D10 Ctrl+V → D10 1 · D11 2 · D12 =SUM(D10:D11) 값 3 · 복사 HTML 에 data-nexa-fx=\"all\" · '수식 대신 값' 알림 없음(1.5초) · /api/clip-sheet 1번 · 실행 취소",
     r"""const c=await copyRange({r1:1,c1:1,r2:3,c2:1}); forget(); await focusG(9,3); const s0=snap(), n0=nT('/api/clip-sheet'); clrT(); const W=watchT();
const pd=await pasteEv(c,ED()); await until(()=>co('D12')!=null,5000); await w(1500); W.stop(); const d=['D10','D11','D12'].map(cellVF);
const ok=pd&&/data-nexa-fx="all"/.test(c.h)&&/x:fmla=/.test(c.h)&&d[0].v===1&&d[1].v===2&&d[2].f==='=SUM(D10:D11)'&&d[2].v===3&&nT('/api/clip-sheet')-n0===1&&!W.seen.some(s=>/수식은 서버 PC|수식을 제때/.test(s.t));
const back=await undoTo(s0); return (ok&&back)||J({pd,h:c.h.slice(0,900),d,seen:W.seen,calls:nT('/api/clip-sheet')-n0,back});"""),
    ("PG-181b 절대 참조 F2:F4(F4 =SUM($F$2:$F$3)) 같은 길 → D12 = 값 3(수식 없음) · 복사 HTML 에 data-nexa-fx 없음 · 알림 '수식은 서버 PC 에서 편집할 때만 따라옵니다 - …' 한 번 · 실행 취소",
     fx_bad("{r1:1,c1:5,r2:3,c2:5}", "!/data-nexa-fx/.test(c.h)")),
    ("PG-178a Excel 꼴 HTML 표(머리 칸 colspan 2 · 굵게 · 채움 #FFEEAA · 숫자 12 · 34) - 시트 B10 오른쪽 클릭 '붙여넣기'(clipboard.read 가짜) = Ctrl+V 결과와 똑같음(칸 · 서식 · 병합 B10:C10) · 실행 취소",
     r"""forget(); localStorage.removeItem('nexa-clip'); window.__R['/api/clip-sheet']={ok:true,formulas:[],rows:3,cols:2};
await focusG(9,1); const s0=snap(), m0=snapM(); const pd=await pasteEv({p:XLMP,h:XLM},ED()); await until(()=>co('C12')!=null,4000); await w(600); const A1=snapM(), b10=co('B10')||{}, mg=J(sh().merges||[]), c11=cv('C11'), c12=cv('C12'); const b1=await undoTo(s0);
rdSet({'text/html':XLM,'text/plain':XLMP}); const mp=await menuPaste(9,1); await until(()=>co('C12')!=null,4000); await w(600); const B1=snapM(); const b2=await undoTo(s0); window.__rd=null;
window.__R['/api/clip-sheet']={ok:false,reason:'nomatch'};
const ok=pd&&mp===true&&A1!==m0&&A1===B1&&b10.v==='머리 칸'&&b10.b===true&&up(b10.fill)==='#FFEEAA'&&mg.includes('B10:C10')&&c11===12&&c12===34;
return (ok&&b1&&b2)||J({pd,mp,same:A1===B1,b10,mg,ctrlV:JSON.parse(A1),menu:JSON.parse(B1),b1,b2});"""),
    ("PG-178b 그림만 든 클립보드(image/png) - B15 오른쪽 클릭 '붙여넣기' → 칸에 그림(떠 있는 그림 하나 · type image · at · w · h = Ctrl+V 때와 같음) · 실행 취소",
     r"""forget(); const r1=await pasteDr({f:[await pngFile()]},1); const g0=r1.nw[0]||{}; const u1=await undoDr(r1.ids0);
const ids0=DID(); rdSet({'image/png':await mkPng(40,30)}); const mp=await menuPaste(14,1); await until(()=>newDr(ids0).length>=1,8000); await w(500); window.__rd=null; const nw=newDr(ids0), d=nw[0]||{};
const ok=r1.pd&&g0.type==='image'&&mp===true&&nw.length===1&&d.type==='image'&&d.at===g0.at&&d.w===g0.w&&d.h===g0.h&&NEWPIC.test(d.src||'');
const back=await undoDr(ids0); return (ok&&u1&&back)||J({ctrlV:g0,mp,nw,u1,back});"""),
    ("PG-178c 슬라이드 도형(RF - 공용 개체 기록 + HTML 표식) - B15 오른쪽 클릭 '붙여넣기' → 떠 있는 도형 하나(type · shape · at · w · h = Ctrl+V 때와 같음) · 실행 취소",
     r"""const c=load('RF'); if(!c) return 'no RF'; const r1=await pasteDr(c,1); const g0=r1.nw[0]||{}; const u1=await undoDr(r1.ids0);
load('RF'); const ids0=DID(); rdSet({'text/html':c.h,'text/plain':c.p||''}); const mp=await menuPaste(14,1); await until(()=>newDr(ids0).length>=1,8000); await w(500); window.__rd=null; const nw=newDr(ids0), d=nw[0]||{};
const G=['type','shape','at','w','h']; const ok=r1.pd&&g0.type==='shape'&&mp===true&&nw.length===1&&G.every(k=>d[k]===g0[k]);
const back=await undoDr(ids0); localStorage.removeItem('nexa-clip'); return (ok&&u1&&back)||J({ctrlV:g0,mp,nw,u1,back});"""),
    ("PG-178d 권한 거절 - clipboard.read · readText 모두 NotAllowedError → 알림 'Ctrl+V 로 붙여넣으세요(브라우저가 클립보드 읽기를 막았습니다)' · 칸 · 그림 그대로",
     r"""forget(); const r0=NC.read, t0=NC.readText; const deny=async()=>{throw new DOMException('denied','NotAllowedError');}; NC.read=deny; NC.readText=deny;
await focusG(9,1); const s0=snap(); clrT(); const W=watchT(); let mp; try{mp=await menuPaste(9,1); await until(()=>W.seen.some(s=>s.t===KO.deny),3000); await w(300);}finally{NC.read=r0; NC.readText=t0; W.stop();}
const ok=mp===true&&W.seen.some(s=>s.t===KO.deny)&&snap()===s0; return ok||J({mp,seen:W.seen,same:snap()===s0});"""),
    ("PG-178d' read 만 NotAllowedError · readText 는 허용('거절 뒤 글') → 글로 B10 = '거절 뒤 글' · 실행 취소",
     r"""forget(); const r0=NC.read, t0=NC.readText; NC.read=async()=>{throw new DOMException('denied','NotAllowedError');}; NC.readText=async()=>'거절 뒤 글';
await focusG(9,1); const s0=snap(); let mp; try{mp=await menuPaste(9,1); await until(()=>co('B10')!=null,3000); await w(300);}finally{NC.read=r0; NC.readText=t0;}
const b10=cellVF('B10'); const ok=mp===true&&b10&&b10.v==='거절 뒤 글'; const back=await undoTo(s0); return (ok&&back)||J({mp,b10,back,t:toastT()});"""),
    ("PG-178e read() 없는 브라우저(readText 만 '가나다\\t라라') → 글만: B10 '가나다' · C10 '라라' · 서식 없음 · 실행 취소",
     r"""forget(); const r0=NC.read, t0=NC.readText; NC.read=undefined; NC.readText=async()=>'가나다\t라라'; rdSet({'text/html':XLM,'text/plain':XLMP});
await focusG(9,1); const s0=snap(); let mp; try{mp=await menuPaste(9,1); await until(()=>co('C10')!=null,3000); await w(300);}finally{NC.read=r0; NC.readText=t0; window.__rd=null;}
const b10=co('B10')||{}, c10=co('C10')||{}; const ok=mp===true&&b10.v==='가나다'&&c10.v==='라라'&&!b10.b&&!b10.fill&&co('B11')==null; const back=await undoTo(s0); return (ok&&back)||J({mp,b10,c10,b11:co('B11'),back});"""),
    ("PG-170d 페이지 섞인 본문 범위 복사의 글만(TQM text/plain - 메모장처럼) → 시트 F10 Ctrl+V → F10 '표 앞 문단' · F11 '머리' · G11 '첫 줄\\n둘째 줄'(한 칸 안 줄바꿈) · F12 '가' · G12 '말 \"인용\"' · F13 '표 뒤 문단' · 9 · 14행 비어 있음 · 실행 취소",
     r"""const c=load('TQM'); if(!c) return 'no TQM'; forget(); await focusG(9,5); const s0=snap(); const pd=await pasteEv({p:c.p},ED()); await w(700); const g=blk(8,5,6,2).map(r=>r.map(x=>x&&x.v));
const ok=pd&&J(g)===J([[null,null],['표 앞 문단',null],['머리','첫 줄\n둘째 줄'],['가','말 "인용"'],['표 뒤 문단',null],[null,null]]); const back=await undoTo(s0); return (ok&&back)||J({pd,p:c.p,g,back});"""),
    ("(재현) PG-170a 결함 - 표만 고른 본문 범위(TQB · 앞뒤 빈 줄 붙음) 글만 시트 F10 Ctrl+V 한 결과(F9:G13 - 첫 행이 비고 한 행 밀림)",
     r"""const c=load('TQB'); if(!c) return 'no TQB'; forget(); await focusG(9,5); const s0=snap(); await pasteEv({p:c.p},ED()); await w(700); const g=blk(8,5,5,2).map(r=>r.map(x=>x&&x.v)); await undoTo(s0); return J({p:c.p,g});"""),
    ("(info) PG-170d 같은 복사를 HTML 째(text/html + text/plain) 시트 F10 Ctrl+V 한 결과(F9:G13)",
     r"""const c=load('TQB'); if(!c) return 'no TQB'; forget(); await focusG(9,5); const s0=snap(); await pasteEv(c,ED()); await w(900); const g=blk(8,5,5,3).map(r=>r.map(x=>x&&x.v)); await undoTo(s0); return J({g,t:toastT()});"""),
    ("PG-163t 시트 J10 에 웹 HTML(글 + 받을 수 없는 그림) Ctrl+V → 페이지 전용 알림('외부 주소 그대로 둔 그림…') 없음 · 글은 붙음 · 실행 취소",
     r"""forget(); await focusG(9,9); const s0=snap(); clrT(); const W=watchT(); const pd=await pasteEv({p:P_WEB,h:H_FAIL},ED()); await w(2500); W.stop(); const g=blk(9,9,3,1).map(r=>r[0]&&r[0].v);
const ok=pd&&J(g).includes('웹 글 앞')&&!W.seen.some(s=>/외부 주소|web address/.test(s.t)); const back=await undoTo(s0); return (ok&&back)||J({pd,g,seen:W.seen,back});"""),
    # 0.25.224 PG-170 뒤 절반(466a034 - rec.html) 부터 판정: 전에는 (info) 로 '개체로 붙음'을 덤프했다(의도한 변화)
    ("PG-178f(PG-170 뒤 절반) 개체(시트 도형 SH) 복사 뒤 같은 글만 든 클립보드(메모장 꼴 - HTML 없음) → B15 오른쪽 클릭 '붙여넣기' · Ctrl+V 모두 글(B15 '시트 도형' · 새 도형 없음) · 기록 html true · 실행 취소",
     r"""await focusG(0,0); await downD('SH'); const c=await copyEv('copy',ED()); const rec=LSC()||{}; await focusG(0,0);
const ids0=DID(); const s0=snap(); rdSet({'text/plain':c.p}); const mp=await menuPaste(14,1); await w(1500); window.__rd=null; const m=newDr(ids0).map(d=>d.type+':'+(d.text||'')); const mc=blk(14,1,1,1)[0][0]; const b1=await undoTo(s0);
const ids1=DID(); await focusG(14,1); await pasteEv({p:c.p},ED()); await w(1500); const v=newDr(ids1).map(d=>d.type+':'+(d.text||'')); const vc=blk(14,1,1,1)[0][0]; const b2=await undoTo(s0); localStorage.removeItem('nexa-clip');
const ok=rec.html===true&&String(c.p).trim()==='시트 도형'&&mp===true&&m.length===0&&mc&&mc.v==='시트 도형'&&v.length===0&&vc&&vc.v==='시트 도형';
return (ok&&b1&&b2)||J({copyText:c.p,recKind:rec.kind,html:rec.html,menu:{mp,newDr:m,cell:mc},ctrlV:{newDr:v,cell:vc},b1,b2});"""),
    ("(쪽 끝) 늦춰 저장이 끝날 때까지 기다림", r"""await until(()=>!S.dirty,8000); return true;"""),
]
# 새로 연 시트 창(까닭 알림 · XL 상태 처음) - 모르는 함수 · Excel HTML 의 x:fmla
SHB = [
    ("PG-181c 모르는 함수 H2:H4(H4 =FOOBAR(H2:H3)) 원본 없이 → D10 붙임 = D12 값(수식 없음) · 보낸 x:fmla 에 FOOBAR · 받는 쪽 fx.lost 1 · 알림 '수식은 서버 PC …' 한 번 · 실행 취소",
     fx_bad("{r1:1,c1:7,r2:3,c2:7}", "fm.some(f=>/FOOBAR/.test(f))&&g.fx&&g.fx.lost===1")),
    ("PG-181d Excel HTML(ProgId Excel.Sheet)의 x:fmla(=SUM(A1:A2)) · /api/clip-sheet nomatch → 전처럼 값: D10 1 · D11 2 · D12 3(수식 없음) · parseHtmlTable 의 fx 없음 · 실행 취소",
     r"""forget(); await focusG(9,3); const s0=snap(), n0=nT('/api/clip-sheet'); const pd=await pasteEv({p:XLFP,h:XLF},ED()); await until(()=>co('D12')!=null,5000); await w(800);
const d=['D10','D11','D12'].map(cellVF), g=N.parseHtmlTable(XLF)||[]; const ok=pd&&d[0].v===1&&d[1].v===2&&d[2].v===3&&!d[2].f&&g.fx===undefined&&nT('/api/clip-sheet')-n0===1;
const back=await undoTo(s0); return (ok&&back)||J({pd,d,fx:g.fx,fxAll:g.fxAll,calls:nT('/api/clip-sheet')-n0,back});"""),
    ("(쪽 끝) 늦춰 저장이 끝날 때까지 기다림", r"""await until(()=>!S.dirty,8000); return true;"""),
]


def steps(prefix, help_, lst, timeout=60000):
    # '(info)' · '(재현)' 단계 = 판정 없이 결과 글을 찍는다(smoke dump)
    return [{"name": n, "js": prefix + help_ + "\n" + js, "timeout": timeout, **({"dump": True} if ("(info)" in n or "(재현)" in n) else {})} for n, js in lst]


doc = {"base": "http://127.0.0.1:5667", "timeout": 900, "ignoreErrors": "127\\.0\\.0\\.1:5999|zzok\\.test|zz404\\.test|zzjson\\.test|/w/zzother/|none2?\\.png", "pages": [
    {"url": "/studio/#tbltest/1", "wait": 2500, "steps": [{"name": "클립 223 시험 문서 만들기(슬라이드 zc23slide · 페이지 zc23page · 시트 zc23sheet) · 복사 PNG 끔 · 표시 언어 기억", "js": MAKE}]},
    {"url": "/studio/page.html?deck=zc23page", "wait": 2500, "steps": steps(PPRE, PG_HELP, PG, 150000)},
    {"url": "/studio/#zc23slide/1", "wait": 2500, "steps": steps(SPRE, SL_HELP, SL, 150000)},
    {"url": "/studio/sheet.html?deck=zc23sheet", "wait": 2500, "steps": steps(XPRE, SH_HELP, SH, 150000)},
    {"url": "/studio/sheet.html?deck=zc23sheet&r=2", "wait": 2500, "steps": steps(XPRE, SH_HELP, SHB, 150000)},
    {"url": "/studio/page.html?deck=zc23page&lang=en", "wait": 2500, "steps": steps(PPRE, PG_HELP, PG_EN, 150000)},
]}
out = SC / "clip223_ui_test.json"
out.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
print("ok", out)
