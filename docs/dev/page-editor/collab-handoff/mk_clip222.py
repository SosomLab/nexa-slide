# clip222_ui_test.json 만들기(0.25.222 클립보드 누락 2차 - PG-179 a978de3 · F22 7b2722f · PG-180 40e5a47 · PG-174 82e3a4e · F23 2092c56 · afterSay acfa57f)
# 본보기 = mk_clip221.py · mk_clip220.py · mk_t2gaps.py - clipx_test 의 준비 · 도우미를 빌려 덱 이름만 바꾼다. 서버 PC 클립보드를 읽는 길(/api/clip-*)은 모두 가짜 응답.
# 판정(번호 = 단계 이름 앞):
#   1  PG-179 Word 문단 + 2×2 표 + 문단 → 시트 B10 = 머리 문단 · B11:C12 표(서식 전과 같음) · B13 꼬리 · 고른 범위 B10:C13 · 실행 취소 한 번
#   2  표만 든 Word HTML(빈 문단 붙은 것도) → 1 의 표와 같은 칸 · 서식 / Excel HTML(값 · 수식 길)은 전과 같음
#   3  F22 슬라이드 표 2개 + 그림 → 시트 = 표1 · 빈 행 하나 · 표2 · 실행 취소 한 번 / 서식 없는 표 모형도 같은 자리 · 따옴표 · 탭 · 줄바꿈 값은 옛 pasteText 결과와 같음
#   4  PG-180 슬라이드 글 편집 중 그림만 → 알림 · 글 그대로 / 글 + 그림 → 글이 붙음
#   5  PG-174 기울임 글 상자 복사 → text/plain · 모형 글에 U+200B/U+200A 없음 · 같은 슬라이드 사본은 원래 글 그대로(rec.data 는 표기 유지)
#   6  F23 슬라이드 차트 → 페이지 · 시트 = 같은 자리 · 크기의 그림 하나 · 작업 공간에 chart*.png 하나 · 결과 알림 뒤 '차트 1개는 그림으로 붙였습니다'(~1.2초) ·
#      붙이지 않으면 새 파일 없음 · 다른 작업 공간에서도 · 그림이 비지 않음 · 막대 · 선 · 원 · (info) 한글 글자 그려짐
#   7  차트 + 가져올 수 없는 그림(다른 작업 공간) → '차트 1개는 그림으로 붙였습니다 · 그림 1개는 가져오지 못했습니다' / F5 시트 연결 끊음 알림도 따로
#   8  영어 화면(?lang=en) - 4 · 6 · 7 알림 번역
# 단계 이름에 '(info)' · '(재현)' 이 붙은 것 = 판정 없이 값을 덤프한다(dump)
import json
from pathlib import Path

SC = Path(__file__).resolve().parents[4] / "studio" / "tests" / "scenarios"
src = json.loads((SC / "clipx_test.json").read_text(encoding="utf-8"))
REN = [("zclippage", "zc22page"), ("zclipsheet", "zc22sheet"), ("zclips", "zc22slide")]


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
    "res1": "개체 1개를 붙였습니다",
    "chart1": "차트 1개는 그림으로 붙였습니다",
    "chartLost": "차트 1개는 그림으로 붙였습니다 · 그림 1개는 가져오지 못했습니다",
    "cut": "시트 연결 1개는 끊고 값만 붙였습니다",
    "edPic": "글 편집 중에는 그림을 넣을 수 없습니다 - 편집을 끝낸 뒤(Esc) 붙이세요",
}
EN = {
    "chart1": "Pasted 1 chart(s) as pictures",
    "chartLost": "Pasted 1 chart(s) as pictures · could not bring in 1 picture(s)",
    "edPic": "Pictures cannot be inserted while editing text - finish editing (Esc), then paste",
}
# F22 서식 없는 표 모형의 값(따옴표 · 탭 · 줄바꿈)
R1 = [["따옴 \"표\" 글", "\"전체\""], ["탭\t안", "줄\n바꿈"]]
R2 = [["일", "\"이"], ["삼\"", "사"], ["오", "육"]]
Q1 = [["가 글", "나"], ["탭\t안", "줄\n바꿈"]]  # 3b - 따옴표 없는 값(차례 · 실행 취소만 본다)
Q2 = [["일", "이"], ["삼", "사"], ["오", "육"]]
CHW, CHH = 400, 260

# 세 화면 공용 - /api/clip-* 가짜(부른 본문 window.__T · 응답 window.__R) · 모든 fetch 주소 window.__U · /api/image 올린 이름 window.__IMG ·
# window.__FAKE = {k} 이면 그 글이 든 주소는 PNG(다른 작업 공간 그림 받기 흉내 - 걸리지 않으면 실제 서버로 가서 404 = 못 가져온 그림)
COMMON = r"""
const tap=()=>{if(window.__T)return;window.__T={};window.__U=[];window.__IMG=[];window.__FAKE=null;window.__R={'/api/clip-paste':{ok:false,reason:'none'},'/api/clip-sheet':{ok:false,reason:'nomatch'},'/api/clip-native':{ok:true},'/api/clip-xls':{ok:true},'/api/clip-file':{ok:false,reason:'nomatch'},'/api/clip-png':{ok:false,reason:'stub'}};
  const f0=window.fetch.bind(window);
  window.fetch=async(u,o)=>{const s=String(u&&u.url||u); window.__U.push(s);
    if(s.includes('/api/image')&&o&&String(o.method||'').toUpperCase()==='POST'){let nm=null;try{nm=JSON.parse(o.body).name;}catch(e){} window.__IMG.push(nm);}
    if(window.__FAKE&&s.includes(window.__FAKE.k)) return new Response(await mkPng(48,32),{status:200,headers:{'Content-Type':'image/png'}});
    const k=Object.keys(window.__R).find(x=>s.includes(x)); if(!k) return f0(u,o);
    let b=null;try{b=JSON.parse((o||{}).body||'null');}catch(e){} (window.__T[k]=window.__T[k]||[]).push(b); const r=window.__R[k]; const v=typeof r==='function'?r(b):r;
    return new Response(JSON.stringify(v||{}),{status:200,headers:{'Content-Type':'application/json'}});};};
tap();
const nT=(k)=>(window.__T[k]||[]).length; const nImg=()=>window.__IMG.length;
const up=(v)=>String(v||'').toUpperCase(); const zw=(s)=>(String(s==null?'':s).match(/[ ​]/g)||[]).length; const strip=(s)=>String(s==null?'':s).replace(/[ ​]/g,'');
const pngFile=async()=>new File([await mkPng(40,30)],'clip.png',{type:'image/png'});
const clrT=()=>{const t=q('#toast'); if(t) t.textContent='';};
const toastWait=async(re,ms)=>{await until(()=>re.test(toastT()),ms||4000); return toastT();};
const hasKo=(s)=>/[가-힣]/.test(String(s||''));
const NEWPIC=/^assets\/images\/.+\.png$/, CHARTPIC=/^assets\/images\/[^/]*-chart(-\d+)?\.png$/;
// 알림 차례 기록 - 글이 바뀔 때마다 {t, ms(기록 시작부터)}
const watchT=()=>{const seen=[],t0=performance.now(); let last=toastT(); const mo=new MutationObserver(()=>{const t=toastT(); if(t&&t!==last) seen.push({t,ms:Math.round(performance.now()-t0)}); last=t;}); const el=q('#toast'); if(el) mo.observe(el,{childList:true,characterData:true,subtree:true,attributes:true}); return {seen,stop:()=>mo.disconnect()};};
// 그림 요소의 픽셀 - 크기 · 불투명 비율 · 색 가짓수(비었는지) · 읽기 실패(오염) 글
const picStat=async(img)=>{if(!img) return null; await until(()=>img.complete&&img.naturalWidth>0,6000); const c=document.createElement('canvas'); c.width=img.naturalWidth||1; c.height=img.naturalHeight||1; const g=c.getContext('2d'); g.drawImage(img,0,0); let d; try{d=g.getImageData(0,0,c.width,c.height).data;}catch(e){return {taint:String(e)};}
  let op=0; const cols=new Set(); for(let i=0;i<d.length;i+=4){if(d[i+3]>16){op++; if(cols.size<64) cols.add((d[i]>>4)+','+(d[i+1]>>4)+','+(d[i+2]>>4));}} return {nw:c.width,nh:c.height,op,ratio:Math.round(op/(c.width*c.height)*1000)/1000,cols:cols.size};};
const blobStat=async(bl)=>{if(!bl) return null; try{const bm=await createImageBitmap(bl); const c=document.createElement('canvas'); c.width=bm.width; c.height=bm.height; const g=c.getContext('2d'); g.drawImage(bm,0,0); const d=g.getImageData(0,0,c.width,c.height).data; let op=0; for(let i=3;i<d.length;i+=4) if(d[i]>16) op++; return {w:c.width,h:c.height,op};}catch(e){return {err:String(e)};}};
// 작업 공간의 chart*.png(어느 덱도 쓰지 않는 그림 = /api/tidy?only=image 의 image 항목(0.25.228 - 그림 갈래만 · 쌓인 작업 공간에서도 1~2초) · 백업이 가리키는 것 포함) - 붙인 뒤 실행 취소 · 저장하면 새로 만든 것이 여기 보인다
const tidyCharts=async()=>{try{const r=await (await fetch('/api/tidy?only=image')).json(); return (r.items||[]).filter(i=>i.category==='image'&&/-chart(-\d+)?\.png$/.test(i.path)).map(i=>i.path).sort();}catch(e){return ['ERR '+e];}};
const foreign=(c)=>{const r=LSC(); if(!r||!c) return null; const fid='zf'+Math.random().toString(36).slice(2,9); r.id=fid; r.ws='/w/zzother'; localStorage.setItem('nexa-clip',J(r));
  const h=/data-nexa-clip="[a-z0-9]+"/.test(c.h||'')?c.h.replace(/data-nexa-clip="[a-z0-9]+"/,'data-nexa-clip="'+fid+'"'):'<div data-nexa-clip="'+fid+'"></div>'+(c.h||''); return {p:c.p,h};};
// 같은 작업 공간 그대로 기록만 바꾼다(새 id · mut(rec))
const reid=(c,mut)=>{const r=LSC(); if(!r||!c) return null; const fid='zr'+Math.random().toString(36).slice(2,9); r.id=fid; mut(r); localStorage.setItem('nexa-clip',J(r));
  const h=/data-nexa-clip="[a-z0-9]+"/.test(c.h||'')?c.h.replace(/data-nexa-clip="[a-z0-9]+"/,'data-nexa-clip="'+fid+'"'):'<div data-nexa-clip="'+fid+'"></div>'+(c.h||''); return {p:c.p,h};};
const ordered=(seen,a,b)=>{const ia=seen.findIndex(s=>s.t===a), ib=seen.findIndex(s=>s.t===b); return {ia,ib,ok:ia>=0&&ib>ia,gap:ia>=0&&ib>=0?seen[ib].ms-seen[ia].ms:null};};
""" + "const KO=" + json.dumps(KO, ensure_ascii=False) + ", EN=" + json.dumps(EN, ensure_ascii=False) + ", R1=" + json.dumps(R1, ensure_ascii=False) + ", R2=" + json.dumps(R2, ensure_ascii=False) + ", Q1=" + json.dumps(Q1, ensure_ascii=False) + ", Q2=" + json.dumps(Q2, ensure_ascii=False) + f", CHW={CHW}, CHH={CHH};\n"

# ---------------------------------------------------------------- 시험 문서
IMG = "assets/images/t.png"
TC = lambda v, **k: {"v": v, **k}  # noqa: E731
CH = lambda i, kind, x, y, cats: {"id": i, "type": "chart", "chart": kind, "x": x, "y": y, "w": CHW, "h": CHH, "size": 14, "title": "한글 제목",  # noqa: E731
                                  "categories": cats, "series": [{"name": "매출", "values": [3, 5, 4]}, {"name": "비용", "values": [2, 1, 3]}]}
SLIDE = {"id": "zc22slide", "title": "클립 222 슬라이드", "slides": [
    {"id": "s1", "elements": [  # 3 표 2개 + 그림
        {"id": "tA", "type": "table-obj", "x": 60, "y": 40, "w": 400, "h": 100, "cols": [{"w": 1}, {"w": 1}],
         "rows": [{"cells": [TC("가", bold=True, fill="#FFEEAA"), "나"]}, {"cells": ["다", "라"]}], "style": {"header": False, "size": 16}},
        {"id": "tB", "type": "table-obj", "x": 60, "y": 300, "w": 400, "h": 150, "cols": [{"w": 1}, {"w": 1}],
         "rows": [{"cells": ["일", "이"]}, {"cells": ["삼", "사"]}, {"cells": ["오", "육"]}], "style": {"header": False, "size": 16}},
        {"id": "imA", "type": "image", "x": 600, "y": 40, "w": 160, "h": 100, "src": IMG}]},
    {"id": "s2", "elements": [  # 4 · 5
        {"id": "tz", "type": "text", "x": 40, "y": 40, "w": 900, "h": 60, "text": "별* 표 가​*기울*​나", "size": 20},
        {"id": "tx", "type": "text", "x": 40, "y": 200, "w": 900, "h": 60, "text": "편집할 글", "size": 20}]},
    {"id": "s3", "elements": [  # 6 차트 세 종류
        CH("chB", "bar", 40, 40, ["가나", "다라", "마바"]), CH("chL", "line", 480, 40, ["첫째", "둘째", "셋째"]), CH("chP", "pie", 40, 380, ["사과", "배", "감"])]},
    {"id": "s4", "elements": [{"id": "rf", "type": "rect", "x": 40, "y": 40, "w": CHW, "h": CHH, "fill": "#DDEEFF"}]},  # 6 자리 · 크기 견줌(chB 와 같은 상자)
    {"id": "s5", "elements": [  # 7 차트 + 없는 그림
        CH("chC", "column", 100, 100, ["갑", "을", "병"]),
        {"id": "imN", "type": "image", "x": 600, "y": 100, "w": 160, "h": 100, "src": "assets/images/none.png"}]},
    {"id": "s6", "elements": [  # 7 F5 시트 연결 차트
        {"id": "lc1", "type": "chart", "chart": "column", "x": 100, "y": 100, "w": 400, "h": 260, "size": 14, "categories": ["갑", "을", "병"], "series": [{"name": "값", "values": [3, 5, 7]}],
         "link": {"deck": "zc22nolink", "tab": "S", "range": "A1:B4", "as": "chart"}}]},
    {"id": "s7", "elements": [{"id": "z7", "type": "text", "x": 40, "y": 640, "w": 200, "h": 40, "text": "붙일 곳", "size": 16}]},
]}
P = lambda i, t: {"id": i, "type": "p", "runs": [{"t": t}]}  # noqa: E731
BLOCKS = [P("p01", "첫 문단"), P("p02", "둘째 문단"), P("p03", "셋째 문단"), P("p04", "넷째 문단"), P("p05", "끝 문단")]
SHEET = {"id": "zc22sheet", "title": "클립 222 시트", "kind": "sheet", "slides": [], "sheets": [{"id": "t01", "name": "S", "cells": {"A1": "가"},
         "drawings": [{"type": "shape", "id": "SH", "shape": "rect", "at": "M2", "w": 120, "h": 50, "fill": "#FFEEAA", "line": {"c": "#333333", "w": 1}, "text": "시트 도형"}]}]}

MAKE = r"""const put=async(id,d)=>(await fetch('/api/deck/'+id,{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)})).status;
const tp=await (await fetch('/api/deck/zzcmpage')).json();
const page={...tp,id:'zc22page',title:'클립 222 페이지',blocks:%s,objects:[]}; delete page.version;
const a=await put('zc22slide',%s); const b=await put('zc22page',page); const c=await put('zc22sheet',%s);
sessionStorage.clear(); localStorage.removeItem('nexa-clip'); localStorage.removeItem('nexa-clipNative');
sessionStorage.setItem('zc22_lang', localStorage.getItem('nexa-lang')==null?'\u0000':localStorage.getItem('nexa-lang'));
localStorage.setItem('nexa-clipPng','0');  // 복사 때 PNG 를 건너뛴다(마지막 단계가 지운다)
const ok=await until(async()=>document.querySelector('#deckTabs button[data-deck="zc22slide"]'),15000);
return (a===200&&b===200&&c===200&&!!ok)||JSON.stringify({a,b,c,ok:!!ok});""" % (
    json.dumps(BLOCKS, ensure_ascii=False), json.dumps(SLIDE, ensure_ascii=False), json.dumps(SHEET, ensure_ascii=False))

# ---------------------------------------------------------------- 슬라이드
SL_HELP = COMMON + r"""
const downC=async(id)=>{const el=E(id); if(!el) return false; const r=el.getBoundingClientRect(); await down(id,{clientX:r.left+r.width/2,clientY:r.top+r.height/2}); return true;};
const pasteWait=async(c,n,ms)=>{const ids0=ids(); const pd=await pasteEv(c,document.body); await until(()=>newEls(ids0).length>=(n||1),ms||8000); await w(600); return {pd,nw:newEls(ids0),ids0};};
const undoTo=async(ids0)=>{let k=0; while(k<4&&J(ids())!==J(ids0)){await undo();k++;} return J(ids())===J(ids0);};
const edStart=async(id)=>{await esc(); await down(id); KD('Enter'); await until(()=>S.editing&&S.editing.rich,3000); await w(300); return S.editing&&S.editing.rich?S.editing:null;};
const edLine=()=>{const R=S.editing.rich, b=R.blocks[0]; return {id:b.id,t:(b.runs||[]).map(r=>r.t||'').join('')};};
const edSel=async(a,f)=>{const R=S.editing.rich, L=edLine(); R.ed.select({id:L.id,off:a},{id:L.id,off:f==null?L.t.length:f}); document.dispatchEvent(new Event('selectionchange')); await w(200);};
const edEnd=async()=>{if(S.editing){KD('Escape',{},S.editing.ed); await w(500);} return !S.editing;};
// 글 편집 중 붙여넣기(paste → 막히지 않으면 브라우저 기본 동작 흉내 beforeinput insertFromPaste)
const edPaste=async(dt)=>{const ed=S.editing.ed, tg=ed.querySelector('[data-id]')||ed; const ev=CE('paste',dt,tg); let bi=null;
  if(!ev.defaultPrevented){const b=new InputEvent('beforeinput',{inputType:'insertFromPaste',dataTransfer:dt,bubbles:true,cancelable:true}); tg.dispatchEvent(b); bi=b.defaultPrevented;} return {pd:ev.defaultPrevented,bi};};
"""


def ed_pic_only(lang):
    msg = "EN.edPic" if lang == "en" else "KO.edPic"
    return r"""await goS(2); await esc(); const t0=EL('tx').text, ids0=ids(), cp0=nT('/api/clip-paste'), i0=nImg(); const st=await edStart('tx'); if(!st) return 'no edit'; await edSel(edLine().t.length,edLine().t.length); const ed=S.editing.ed; clrT();
const dt=new DataTransfer(); dt.items.add(await pngFile()); const r=await edPaste(dt);
const tst=await toastWait(/편집 중에는|while editing/,3000); await w(800); const inEd=ed.querySelectorAll('img').length, still=!!S.editing; await edEnd(); await w(300);
const t1=(EL('tx')||{}).text, nw=newEls(ids0);
const ok=tst===%s&&inEd===0&&t1===t0&&nw.length===0&&still&&nImg()===i0;
return ok||J({r,tst,inEd,still,t1,nw:nw.map(e=>e.type),ups:nImg()-i0,cp:nT('/api/clip-paste')-cp0,eff:window.I18N&&I18N.effective()});""" % msg


SL1 = [
    ("(준비) 슬라이드 복사 - s1 전체(표 tA · 표 tB · 그림 imA → TT) · s4 사각형 rf(RF) · s5 전체(차트 chC + 없는 그림 imN → CHX) · s6 시트 연결 차트 lc1(LC)",
     r"""const out={};
await goS(1); await esc(); const a=await selAll(); const c1=await copyEv(); keep('TT',c1); out.TT={n:a.length,pd:c1.pd,kinds:((LSC()||{}).portable||[]).map(x=>x.kind)}; await esc();
await goS(4); await esc(); await downC('rf'); const c2=await copyEv(); keep('RF',c2); out.RF=((LSC()||{}).portable||[]).map(x=>x.kind); await esc();
await goS(5); await esc(); const b=await selAll(); const c3=await copyEv(); keep('CHX',c3); out.CHX=((LSC()||{}).portable||[]).map(x=>x.kind+(typeof x.svg==='string'?':svg':'')); await esc();
await goS(6); await esc(); await downC('lc1'); const c4=await copyEv(); keep('LC',c4); out.LC=((LSC()||{}).data||[]).map(x=>x.type+(x.link?':link':'')); await esc();
const ok=out.TT.n===3&&J(out.TT.kinds)===J(['table','table','image'])&&J(out.RF)===J(['shape'])&&J(out.CHX)===J(['other:svg','image'])&&J(out.LC)===J(['chart:link']);
return ok||J(out);"""),
    ("6a F23 슬라이드 차트 복사(막대 chB · 선 chL · 원 chP 따로) → 공용 모형 other(label chart) 에 svg(xmlns · 200KB 안) · 그 svg 를 그림으로(NexaClip.svgPng) = PNG 2배 크기(800×520) · 비지 않음(불투명 1% 넘게) · 오염 없음 / 복사만 하면(붙이지 않음) /api/image 0번 · 작업 공간 chart*.png 그대로",
     r"""await goS(3); await esc(); const t0=await tidyCharts(), i0=nImg(); const res={};
for(const id of ['chB','chL','chP']){await esc(); await downC(id); const c=await copyEv(); keep('CH_'+id,c); const r=LSC()||{}; const it=(r.portable||[])[0]||{};
  let bl=null, err=null; try{bl=it.svg?await NexaClip.svgPng(it.svg,it.w,it.h):null;}catch(e){err=String(e);} const st=await blobStat(bl);
  res[id]={pd:c.pd,n:(r.portable||[]).length,kind:it.kind,label:it.label,svgLen:(it.svg||'').length,xmlns:/^<svg xmlns="http:\/\/www\.w3\.org\/2000\/svg"/.test(it.svg||''),w:it.w,h:it.h,st,err};}
await esc(); await w(1500); const t1=await tidyCharts(), i1=nImg();
const ok=Object.values(res).every(x=>x.pd&&x.n===1&&x.kind==='other'&&x.label==='chart'&&x.svgLen>200&&x.svgLen<=200*1024&&x.xmlns&&x.w===CHW&&x.h===CHH&&x.st&&x.st.w===CHW*2&&x.st.h===CHH*2&&x.st.op>x.st.w*x.st.h*0.01)&&J(t1)===J(t0)&&i1===i0;
return ok||J({res,t0,t1,ups:i1-i0});"""),
    ("(info) 6 차트 SVG 의 한글 글자 - 글꼴(font-family) · document.fonts.check · <text> 를 뺀 그림과의 불투명 픽셀 차(0 이면 글자가 안 그려짐 · SVG 그림은 문서 웹 글꼴을 못 써 시스템 글꼴로 대체될 수 있다)",
     r"""const out={}; for(const id of ['chB','chL','chP']){const c=load('CH_'+id); const r=LSC()||{}; const it=(r.portable||[])[0]||{}; const svg=it.svg||''; const fam=(/font-family="([^"]*)"/.exec(svg)||[])[1]||null;
  let fc=null; try{fc=fam?document.fonts.check('14px '+fam.replace(/&quot;/g,'"'),'가나'):null;}catch(e){fc='err '+e;}
  const a=await blobStat(await NexaClip.svgPng(svg,it.w,it.h)), b=await blobStat(await NexaClip.svgPng(svg.replace(/<text\b[^>]*>[\s\S]*?<\/text>/g,''),it.w,it.h));
  out[id]={fam,hasKo:/[가-힣]/.test(svg),texts:(svg.match(/<text\b/g)||[]).length,fontsCheck:fc,opWithText:a&&a.op,opNoText:b&&b.op,textPixels:a&&b?a.op-b.op:null};}
return J(out);"""),
    ("5 PG-174 기울임 글 상자 tz(별*U+200A표 가U+200B*기울*U+200B나) 개체 복사 → text/plain · 공용 모형 text 에 U+200B/U+200A 0개 · rec.data 글 = 원래 글(표기 유지) · 같은 슬라이드에 Ctrl+V → 사본 글 = 원래 글 · 실행 취소",
     r"""await goS(2); await esc(); const t0=EL('tz').text; await downC('tz'); const c=await copyEv(); const r=LSC()||{}; await esc();
const pt=((r.portable||[])[0]||{}).text, dt=((r.data||[])[0]||{}).text;
const {pd,nw,ids0}=await pasteWait(c,1); const e=nw[0]||{};
const ok=c.pd&&zw(t0)>0&&zw(c.p)===0&&typeof pt==='string'&&zw(pt)===0&&dt===t0&&pd&&nw.length===1&&e.type==='text'&&e.text===t0;
const back=await undoTo(ids0); return (ok&&back)||J({cpd:c.pd,t0,p:c.p,zwP:zw(c.p),pt,zwPt:zw(pt),dt,zwAll:zw(J(r.portable)),pd,nw:nw.map(e=>({type:e.type,text:e.text})),back});"""),
    ("(info) 5 PG-174 공용 모형 전체(rich run 포함)의 U+200B/U+200A 수 · text/plain 글",
     r"""await goS(2); await esc(); await downC('tz'); const c=await copyEv(); const r=LSC()||{}; await esc(); return J({p:c.p,zwPortable:zw(J(r.portable)),portable:r.portable});"""),
    ("4a PG-180 슬라이드 글 상자 tx 글 편집 중 그림 파일만 든 클립보드 Ctrl+V → 알림 '글 편집 중에는 그림을 넣을 수 없습니다 - 편집을 끝낸 뒤(Esc) 붙이세요' · 편집 상자 안 그림 없음 · 글 그대로 · 새 요소 없음 · 올리기 없음 · 편집 계속",
     ed_pic_only("ko")),
    ("4b PG-180 글 편집 중 글 '붙임' + 그림 파일이 함께 든 클립보드 Ctrl+V → 글이 붙음(편집을 마치면 tx 글에 '붙임') · 그 알림 없음 · 새 요소 없음 · 실행 취소",
     r"""await goS(2); await esc(); const t0=EL('tx').text, ids0=ids(); const st=await edStart('tx'); if(!st) return 'no edit'; await edSel(edLine().t.length,edLine().t.length); clrT();
const dt=new DataTransfer(); dt.setData('text/plain','붙임'); dt.items.add(await pngFile()); const r=await edPaste(dt); await w(1200); const tst=toastT(); await edEnd(); await w(300);
const t1=(EL('tx')||{}).text, nw=newEls(ids0);
const ok=strip(t1).includes('붙임')&&strip(t1).startsWith('편집할 글')&&!/편집 중에는/.test(tst)&&nw.length===0;
let k=0; while(k<3&&(EL('tx')||{}).text!==t0){await undo();k++;} const back=(EL('tx')||{}).text===t0;
return (ok&&back)||J({r,tst,t1,nw:nw.map(e=>e.type),back});"""),
    ("7c F5 다른 작업 공간의 시트 연결 차트(LC) → 슬라이드 7 = 차트(link 없음) · 알림 '시트 연결 1개는 끊고 값만 붙였습니다' 가 따로(결과 알림과 합치지 않음 · 결과 알림이 있으면 그 뒤) · 실행 취소",
     r"""const c=load('LC'); if(!c) return 'no LC'; await goS(7); await esc(); clrT(); const W=watchT();
const {pd,nw,ids0}=await pasteWait(foreign(c),1,8000); await toastWait(/시트 연결 1개는/,6000); await w(300); W.stop(); const e=nw[0]||{};
const iC=W.seen.findIndex(s=>s.t===KO.cut); const before=W.seen.slice(0,Math.max(0,iC));
const ok=pd&&nw.length===1&&e.type==='chart'&&!('link' in e)&&iC>=0&&!before.some(s=>/시트 연결/.test(s.t));
const back=await undoTo(ids0); return (ok&&back)||J({pd,nw:nw.map(e=>({type:e.type,link:e.link})),seen:W.seen,back});"""),
    ("(info) 7c 슬라이드 F5 붙여넣기의 알림 차례(글 · 기록 시작부터 ms)",
     r"""const c=load('LC'); if(!c) return 'no LC'; await goS(7); await esc(); clrT(); const W=watchT(); const {nw,ids0}=await pasteWait(foreign(c),1,8000); await toastWait(/시트 연결 1개는/,6000); await w(300); W.stop(); await undoTo(ids0); return J(W.seen);"""),
    ("(쪽 끝) 늦춰 저장이 끝날 때까지 기다림", r"""const ok=await until(()=>!S.dirty,15000); return ok?true:'dirty 가 풀리지 않음';"""),
]
SL_EN = [
    ("8a 영어 슬라이드(?lang=en) 4a → 알림 'Pictures cannot be inserted while editing text - finish editing (Esc), then paste' · 글 그대로", ed_pic_only("en")),
    ("(쪽 끝) 늦춰 저장이 끝날 때까지 기다림", r"""const ok=await until(()=>!S.dirty,15000); return ok?true:'dirty 가 풀리지 않음';"""),
]

# ---------------------------------------------------------------- 페이지
PG_HELP = COMMON + r"""
const newObjs=(ids0)=>O().filter(o=>!ids0.includes(o.id));
const pasteObj=async(c,n,ms,bid)=>{await esc(); await caretIn(bid||'p02',0); const ids0=O().map(o=>o.id); const pd=await pasteEv(c); await until(()=>newObjs(ids0).length>=(n||1),ms||8000); await w(500); return {pd,nw:newObjs(ids0),ids0};};
const undoObjs=async(ids0)=>{let k=0; while(k<4&&O().length!==ids0.length){await undo();k++;} return J(O().map(o=>o.id))===J(ids0);};
const objImg=(id)=>{const e=oe(id); return e?(e.tagName==='IMG'?e:e.querySelector('img')):null;};
const GEO=['anchor','rel','x','y','w','h'];
"""


def pg_chart(lang):
    ch1 = "EN.chart1" if lang == "en" else "KO.chart1"
    return r"""const rf=load('RF'); if(!rf) return 'no RF'; const r0=await pasteObj(rf,1); const g0=r0.nw[0]||{}; await undoObjs(r0.ids0);
const c=load('CH_chB'); if(!c) return 'no CH_chB'; await until(()=>!S.dirty,8000); const t0=await tidyCharts(), i0=nImg(); clrT(); const W=watchT();
const {pd,nw,ids0}=await pasteObj(c,1,10000); await until(()=>W.seen.some(s=>s.t===%s),6000); await w(300); W.stop(); const o=nw[0]||{}; const ps=await picStat(objImg(o.id));
const od=ordered(W.seen,%s?KO.res1:(W.seen.length?W.seen[0].t:''),%s); const ups=nImg()-i0, names=window.__IMG.slice(i0);
const geo=GEO.every(k=>o[k]===g0[k]);
const back=await undoObjs(ids0); await until(()=>!S.dirty,8000); await w(500); const t1=await tidyCharts(); const added=t1.filter(p=>!t0.includes(p)); const base=String(o.src||'').split('/').pop();
const ok=pd&&nw.length===1&&o.type==='image'&&CHARTPIC.test(o.src||'')&&geo&&ps&&!ps.taint&&ps.nw===CHW*2&&ps.nh===CHH*2&&ps.ratio>0.01&&ps.cols>=3
  &&od.ia===0&&od.ok&&od.gap>=800&&W.seen.filter(s=>s.t===%s).length===1&&ups===1&&(added.length===1&&added[0].endsWith(base)||added.length===0&&!!base&&t1.some(p=>p.endsWith(base)))&&(%s||!W.seen.some(s=>hasKo(s.t)));
return (ok&&back)||J({pd,o:{type:o.type,src:o.src,alt:o.alt,geo:GEO.map(k=>[k,o[k],g0[k]])},ps,seen:W.seen,od,ups,names,t0n:t0.length,added,back});""" % (ch1, "true" if lang == "ko" else "false", ch1, ch1, "true" if lang == "ko" else "false")


def pg_chart_lost(lang, dead=False):
    cl = "EN.chartLost" if lang == "en" else "KO.chartLost"
    fc = "foreign(c)" if not dead else "(()=>{const f=foreign(c); const r=LSC(); r.portable=r.portable.map(it=>it.kind==='image'?{...it,url:'http://127.0.0.1:5999/assets/images/none.png'}:it); localStorage.setItem('nexa-clip',J(r)); return f;})()"
    return r"""const c=load('CHX'); if(!c) return 'no CHX'; clrT(); const W=watchT(); const i0=nImg();
const {pd,nw,ids0}=await pasteObj(""" + fc + r""",1,12000); await until(()=>W.seen.some(s=>s.t===%s),6000); await w(300); W.stop(); const o=nw[0]||{}; const ps=await picStat(objImg(o.id));
const od=ordered(W.seen,W.seen.length?W.seen[0].t:'',%s);
const ok=pd&&nw.length===1&&o.type==='image'&&CHARTPIC.test(o.src||'')&&ps&&ps.ratio>0.01&&od.ia===0&&od.ok&&nImg()-i0===1&&(%s||!W.seen.some(s=>hasKo(s.t)));
const back=await undoObjs(ids0); return (ok&&back)||J({pd,nw:nw.map(o=>({type:o.type,src:o.src})),ps,seen:W.seen,od,ups:nImg()-i0,back});""".replace("%s", cl, 2).replace("%s", "true" if lang == "ko" else "false", 1)


PG = [
    ("6b F23 차트 chB → 페이지(p02 캐럿) Ctrl+V → 그림 개체 하나(src assets/images/…-chart.png · 자리 · 크기 = 같은 상자의 사각형 rf 를 붙였을 때와 같음) · 그림 800×520 · 비지 않음 · 오염 없음 · /api/image 1번 · 결과 알림 '개체 1개를 붙였습니다' 가 먼저 · '차트 1개는 그림으로 붙였습니다' 가 따로 0.8초 넘게 뒤 · 실행 취소 · 저장 뒤 작업 공간에 새 chart*.png 정확히 하나(그 그림)",
     pg_chart("ko")),
    ("6c F23 선 chL · 원 chP → 페이지 = 각각 그림 하나(chart.png) · 비지 않음(불투명 1% 넘게 · 색 3가지 넘게) · 오염 없음 · 실행 취소",
     r"""const out={}; let ok=true; for(const id of ['chL','chP']){const c=load('CH_'+id); if(!c) return 'no CH_'+id; const i0=nImg(); const {pd,nw,ids0}=await pasteObj(c,1,10000); await toastWait(/차트 1개는 그림으로/,6000); const o=nw[0]||{}; const ps=await picStat(objImg(o.id));
  const k=pd&&nw.length===1&&o.type==='image'&&CHARTPIC.test(o.src||'')&&ps&&!ps.taint&&ps.nw===CHW*2&&ps.ratio>0.01&&ps.cols>=3&&nImg()-i0===1; const back=await undoObjs(ids0); out[id]={k,back,src:o.src,ps,ups:nImg()-i0}; ok=ok&&k&&back;}
return ok||J(out);"""),
    ("6d F23 다른 작업 공간(ws /w/zzother)의 차트 chB → 페이지 = 그림 하나(chart.png) · '차트 1개는 그림으로 붙였습니다' · 실행 취소",
     r"""const c=load('CH_chB'); if(!c) return 'no CH_chB'; clrT(); const i0=nImg(); const {pd,nw,ids0}=await pasteObj(foreign(c),1,10000); const t=await toastWait(/차트 1개는 그림으로/,6000); const o=nw[0]||{}; const ps=await picStat(objImg(o.id));
const ok=pd&&nw.length===1&&o.type==='image'&&CHARTPIC.test(o.src||'')&&ps&&ps.ratio>0.01&&nImg()-i0===1&&t===KO.chart1;
const back=await undoObjs(ids0); return (ok&&back)||J({pd,nw:nw.map(o=>({type:o.type,src:o.src})),ps,t,ups:nImg()-i0,back});"""),
    ("7a 다른 작업 공간의 차트 chC + 가져올 수 없는 그림 imN(CHX) → 페이지 = 차트 그림 하나 · 결과 알림 먼저 · 뒤에 '차트 1개는 그림으로 붙였습니다 · 그림 1개는 가져오지 못했습니다' · 실행 취소",
     pg_chart_lost("ko")),
    ("7a' 같은 차트 + 그림 · 그림 주소가 닿지 않는 곳(127.0.0.1:5999 - 받기가 실패) → 페이지 = 차트 그림 하나 · 결과 알림 먼저 · 뒤에 '차트 1개는 그림으로 붙였습니다 · 그림 1개는 가져오지 못했습니다' · 실행 취소",
     pg_chart_lost("ko", True)),
    ("(쪽 끝) 늦춰 저장이 끝날 때까지 기다림", r"""await until(()=>!S.dirty,8000); return true;"""),
]
PG_EN = [
    ("8b 영어 페이지(?lang=en) 6b → 'Pasted 1 chart(s) as pictures' 가 결과 알림 뒤 따로 · 알림에 한글 없음 · 그림 · 파일 판정은 6b 와 같음", pg_chart("en")),
    ("8c 영어 페이지 7a → 'Pasted 1 chart(s) as pictures · could not bring in 1 picture(s)' · 알림에 한글 없음", pg_chart_lost("en")),
    ("8c' 영어 페이지 7a'(닿지 않는 그림 주소) → 'Pasted 1 chart(s) as pictures · could not bring in 1 picture(s)' · 알림에 한글 없음", pg_chart_lost("en", True)),
    ("(끝) 늦춰 저장 · 복사 PNG · 표시 언어 되돌림",
     r"""await until(()=>!S.dirty,8000); localStorage.removeItem('nexa-clipPng'); localStorage.removeItem('nexa-clipNative'); const pv=sessionStorage.getItem('zc22_lang'); if(pv==null||pv==='\u0000') localStorage.removeItem('nexa-lang'); else localStorage.setItem('nexa-lang',pv); return true;"""),
]

# ---------------------------------------------------------------- 시트
SH_HELP = COMMON + r"""
const snap=()=>J({c:sh().cells,d:DR()});
const undoTo=async(s0)=>{let k=0;while(k<6&&snap()!==s0){await undo();k++;}return snap()===s0;};
const co=(k)=>{const c=sh().cells[k];return c&&typeof c==='object'?c:(c==null?null:{v:c});};
const A=(r,c)=>String.fromCharCode(65+c)+(r+1);
const cellVF=(k)=>{const x=sh().cells[k]; if(x==null) return null; return x&&typeof x==='object'?{v:x.v,f:x.f}:{v:x};};
const blk=(r0,c0,h,wd)=>Array.from({length:h},(_,i)=>Array.from({length:wd},(_,j)=>cellVF(A(r0+i,c0+j))));
const blkO=(r0,c0,h,wd)=>Array.from({length:h},(_,i)=>Array.from({length:wd},(_,j)=>co(A(r0+i,c0+j))));
const selIs=(r1,c1,r2,c2)=>{const g=S.sel; return g.r1===r1&&g.c1===c1&&g.r2===r2&&g.c2===c2;};
const pasteDr=async(c,n,ms)=>{await focusG(14,1); const ids0=DID(); const pd=await pasteEv(c,ED()); await until(()=>newDr(ids0).length>=(n||1),ms||8000); await w(500); return {pd,nw:newDr(ids0),ids0};};
const undoDr=async(ids0)=>{let k=0; while(k<4&&DR().length!==ids0.length){await undo();k++;} return J(DID())===J(ids0);};
const drImg=(id)=>{const e=de(id); return e?(e.tagName==='IMG'?e:e.querySelector('img')):null;};
const WD_HEAD='<html xmlns:v="urn:schemas-microsoft-com:vml" xmlns:o="urn:schemas-microsoft-com:office:office" xmlns:w="urn:schemas-microsoft-com:office:word" xmlns:x="urn:schemas-microsoft-com:office:excel" xmlns:m="http://schemas.microsoft.com/office/2004/12/omml" xmlns="http://www.w3.org/TR/REC-html40"><head><meta http-equiv=Content-Type content="text/html; charset=utf-8"><meta name=ProgId content=Word.Document><meta name=Generator content="Microsoft Word 15"><!--[if gte mso 9]><xml><w:WordDocument><w:View>Normal</w:View></w:WordDocument></xml><![endif]--></head><body lang=KO style=\'tab-interval:40.0pt;word-wrap:break-word\'><!--StartFragment-->';  // 실물 Word 머리(xmlns:x 가 있다 - 0.25.225 W14 · 전에는 없어 엑셀 꼴 판정을 놓쳤다)
const WTD=(inner,o)=>`<td width=${(o&&o.w)||200} ${o&&o.cs?'colspan='+o.cs+' ':''}valign=top style='width:${((o&&o.w)||200)*0.75}pt;border:solid windowtext 1.0pt;${o&&o.bg?'background:'+o.bg+';':''}padding:0cm 5.4pt 0cm 5.4pt'><p class=MsoNormal>${inner}</p></td>`;
const WB=(t)=>`<b style='mso-bidi-font-weight:normal'><span lang=EN-US>${t}</span></b>`;
const WTABLE=(rows)=>`<table class=MsoTableGrid border=1 cellspacing=0 cellpadding=0 style='border-collapse:collapse;border:none;mso-border-alt:solid windowtext .5pt'>${rows.map(r=>'<tr>'+r.join('')+'</tr>').join('')}</table>`;
const WT=WTABLE([[WTD(WB('항목'),{bg:'#FFEEAA'}),WTD(WB('값'))],[WTD('사과'),WTD('3')]]);
const WMIX={p:'머리 문단입니다\r\n항목\t값\r\n사과\t3\r\n꼬리 문단\r\n',h:WD_HEAD+'<p class=MsoNormal>머리 문단입니다</p>'+WT+'<p class=MsoNormal>꼬리 문단</p></body></html>'};
const WONLY={p:'항목\t값\r\n사과\t3\r\n',h:WD_HEAD+WT+'</body></html>'};
const WEMPTY={p:'항목\t값\r\n사과\t3\r\n\r\n',h:WD_HEAD+WT+'<p class=MsoNormal><o:p>&nbsp;</o:p></p></body></html>'};
const XLH='<html xmlns:o="urn:schemas-microsoft-com:office:office" xmlns:x="urn:schemas-microsoft-com:office:excel"><head><meta name=ProgId content=Excel.Sheet><meta name=Generator content="Microsoft Excel 15"></head><body><!--StartFragment--><table border=0 cellpadding=0 cellspacing=0><tr><td style="font-weight:700">이름</td><td>값</td></tr><tr><td>가</td><td align=right>1</td></tr><tr><td>나</td><td align=right>2</td></tr><tr><td>합</td><td align=right>3</td></tr></table><!--EndFragment--></body></html>';
const XLP='이름\t값\r\n가\t1\r\n나\t2\r\n합\t3\r\n';
const others=(s0j,keys)=>{const a=JSON.parse(s0j).c, b=sh().cells, out=[]; for(const k of new Set([...Object.keys(a),...Object.keys(b)])){if(keys.includes(k)) continue; if(J(a[k])!==J(b[k])) out.push(k);} return out;};
"""


def sh_chart():
    return r"""const rf=load('RF'); if(!rf) return 'no RF'; const r0=await pasteDr(rf,1); const g0=r0.nw[0]||{}; await undoDr(r0.ids0);
const c=load('CH_chB'); if(!c) return 'no CH_chB'; await until(()=>!S.dirty,8000); const t0=await tidyCharts(), i0=nImg(); clrT(); const W=watchT();
const {pd,nw,ids0}=await pasteDr(c,1,10000); await until(()=>W.seen.some(s=>s.t===KO.chart1),6000); await w(300); W.stop(); const d=nw[0]||{}; const ps=await picStat(drImg(d.id));
const od=ordered(W.seen,KO.res1,KO.chart1); const ups=nImg()-i0; const G=['at','dx','dy','w','h']; const geo=G.every(k=>d[k]===g0[k]);
const back=await undoDr(ids0); await until(()=>!S.dirty,8000); await w(500); const t1=await tidyCharts(); const added=t1.filter(p=>!t0.includes(p)); const base=String(d.src||'').split('/').pop();
const ok=pd&&nw.length===1&&d.type==='image'&&CHARTPIC.test(d.src||'')&&geo&&ps&&!ps.taint&&ps.nw===CHW*2&&ps.nh===CHH*2&&ps.ratio>0.01&&ps.cols>=3&&od.ia===0&&od.ok&&od.gap>=800&&ups===1&&(added.length===1&&added[0].endsWith(base)||added.length===0&&!!base&&t1.some(p=>p.endsWith(base)));
return (ok&&back)||J({pd,d:{type:d.type,src:d.src,geo:G.map(k=>[k,d[k],g0[k]])},ps,seen:W.seen,od,ups,added,back});"""


SH = [
    ("1 PG-179 Word 문단 + 2×2 표(머리 굵게 · 첫 칸 채움 #FFEEAA) + 문단 → 시트 B10 Ctrl+V → B10 '머리 문단입니다'(굵게 아님) · B11 '항목' 굵게 · 채움 #FFEEAA · C11 '값' 굵게 · B12 '사과' 굵게 아님 · C12 = 3(숫자) · B13 '꼬리 문단' · 그 밖의 칸 그대로 · 고른 범위 B10:C13 · /api/clip-paste 0번 · 실행 취소 한 번에 제자리",
     r"""await focusG(9,1); const s0=snap(), cp0=nT('/api/clip-paste'); const pd=await pasteEv(WMIX,ED()); await w(500);
const b10=co('B10')||{},b11=co('B11')||{},c11=co('C11')||{},b12=co('B12')||{},c12=co('C12')||{},b13=co('B13')||{}; const sel=S.sel, oth=others(s0,['B10','C10','B11','C11','B12','C12','B13','C13']);
sessionStorage.setItem('zc22_t1',J(blkO(10,1,2,2)));
const ok=pd&&b10.v==='머리 문단입니다'&&!b10.b&&b11.v==='항목'&&b11.b===true&&up(b11.fill)==='#FFEEAA'&&c11.v==='값'&&c11.b===true&&b12.v==='사과'&&!b12.b&&c12.v===3&&b13.v==='꼬리 문단'&&co('C10')==null&&co('C13')==null&&oth.length===0&&selIs(9,1,12,2)&&nT('/api/clip-paste')===cp0;
await undo(); const back=snap()===s0;
return (ok&&back)||J({pd,cells:blkO(9,1,5,3),oth,sel,cp:nT('/api/clip-paste')-cp0,back,tst:toastT()});"""),
    ("2a 표만 든 Word HTML → B10:C11 = 1 의 표 칸(B11:C12)과 칸 값 · 서식이 똑같음 · B12 비어 있음 · 고른 범위 B10:C11 · 실행 취소 한 번",
     r"""const t1=sessionStorage.getItem('zc22_t1'); if(!t1) return 'no 1'; await focusG(9,1); const s0=snap(); const pd=await pasteEv(WONLY,ED()); await w(500); const got=J(blkO(9,1,2,2)), sel=S.sel;
const ok=pd&&got===t1&&co('B12')==null&&selIs(9,1,10,2); await undo(); const back=snap()===s0; return (ok&&back)||J({pd,got,want:t1,b12:co('B12'),sel,back});"""),
    ("2b 표 + 빈 문단(Word 가 표 뒤에 붙이는 <o:p>&nbsp;</o:p>) → 2a 와 같음(빈 문단은 행을 만들지 않음 · B12 비어 있음) · 실행 취소 한 번",
     r"""const t1=sessionStorage.getItem('zc22_t1'); if(!t1) return 'no 1'; await focusG(9,1); const s0=snap(); const pd=await pasteEv(WEMPTY,ED()); await w(500); const got=J(blkO(9,1,2,2)), sel=S.sel;
const ok=pd&&got===t1&&co('B12')==null&&co('B13')==null&&selIs(9,1,10,2); await undo(); const back=snap()===s0; return (ok&&back)||J({pd,got,want:t1,b12:co('B12'),sel,back});"""),
    ("2c Excel HTML(ProgId Excel.Sheet · 4×2) · /api/clip-sheet {ok, formulas:[]} → 값 길 그대로: B10 '이름' · C11 1 · C12 2 · C13 3(수식 없음) · /api/clip-sheet 1번 · 문단 길 안 탐 · 실행 취소",
     r"""await focusG(9,1); const s0=snap(), n0=nT('/api/clip-sheet'); window.__R['/api/clip-sheet']={ok:true,formulas:[],rows:4,cols:2};
const pd=await pasteEv({p:XLP,h:XLH},ED()); await until(()=>co('C13')!=null,4000); await w(400); const g=blkO(9,1,4,2);
const ok=pd&&cv('B10')==='이름'&&cv('B13')==='합'&&cv('C11')===1&&cv('C12')===2&&cv('C13')===3&&!(co('C13')||{}).f&&co('B14')==null&&nT('/api/clip-sheet')-n0===1;
window.__R['/api/clip-sheet']={ok:false,reason:'nomatch'}; const back=await undoTo(s0); return (ok&&back)||J({pd,g,calls:nT('/api/clip-sheet')-n0,back});"""),
    ("2d Excel HTML 수식 길 · /api/clip-sheet {formulas:[[3,1,'=SUM(R[-2]C:R[-1]C)']]} → C13 수식 =SUM(C11:C12) · 값 3 · 실행 취소",
     r"""await focusG(9,1); const s0=snap(), n0=nT('/api/clip-sheet'); window.__R['/api/clip-sheet']={ok:true,formulas:[[3,1,'=SUM(R[-2]C:R[-1]C)']],rows:4,cols:2};
const pd=await pasteEv({p:XLP,h:XLH},ED()); await until(()=>co('C13')!=null,4000); await w(500); const c13=co('C13')||{};
const ok=pd&&c13.f==='=SUM(C11:C12)'&&cv('B10')==='이름'&&nT('/api/clip-sheet')-n0===1;
window.__R['/api/clip-sheet']={ok:false,reason:'nomatch'}; const back=await undoTo(s0); return (ok&&back)||J({pd,c13,g:blkO(9,1,4,2),calls:nT('/api/clip-sheet')-n0,back});"""),
    ("3a F22 슬라이드 표 2개 + 그림(TT) → 시트 B5 Ctrl+V → B5:C6 표1(B5 '가' 굵게 · 채움 #FFEEAA) · 7행 빈 행 · B8:C10 표2('일'…'육') · 떠 있는 그림 하나 · 고른 범위 B5:C10 · 실행 취소 한 번에 제자리",
     r"""const c=load('TT'); if(!c) return 'no TT'; await focusG(4,1); const s0=snap(), d0=DID(); const pd=await pasteEv(c,ED()); await until(()=>newDr(d0).length>=1,8000); await w(600);
const v=blk(4,1,6,2).map(r=>r.map(x=>x&&x.v)), b5=co('B5')||{}, nd=newDr(d0), sel=S.sel;
const ok=pd&&J(v)===J([['가','나'],['다','라'],[null,null],['일','이'],['삼','사'],['오','육']])&&b5.b===true&&up(b5.fill)==='#FFEEAA'&&nd.length===1&&nd[0].type==='image'&&(sel.r1===4&&sel.c1===1&&sel.r2===9&&sel.c2===2);
await undo(); const back=snap()===s0; return (ok&&back)||J({pd,v,b5,nd,sel,back,tst:toastT()});"""),
    ("3b F22 서식 없는 표 모형(colW · cells 없는 rows 만 - 옛 복사) 2개 + 그림 · 따옴표 없는 값(탭 · 줄바꿈) → 표1 · 빈 행 · 표2 차례(B5:C6 · 7행 빈 · B8:C10) · 떠 있는 그림 하나 · 실행 취소 한 번 · 칸 값이 표 하나만 붙였을 때(옛 pasteText 길)와 같음",
     r"""const c=load('TT'); if(!c) return 'no TT';
const T=(it,rows)=>({kind:'table',x:it.x,y:it.y,w:it.w,h:it.h,rows}); const mk=(sel)=>{load('TT'); return reid(c,(r)=>{const tb=r.portable.filter(it=>it.kind==='table'), im=r.portable.filter(it=>it.kind==='image'); r.portable=sel(tb,im);});};
await focusG(4,1); const s0=snap(), d0=DID(); const pd=await pasteEv(mk((tb,im)=>[T(tb[0],Q1),T(tb[1],Q2),...im]),ED()); await until(()=>newDr(d0).length>=1,8000); await w(600);
const B1=blk(4,1,2,2), gap=blk(6,1,1,2), B2=blk(7,1,3,2), sel=S.sel, nd=newDr(d0).length; await undo(); const back=snap()===s0;
await focusG(4,5); let s1=snap(); await pasteEv(mk((tb)=>[T(tb[0],Q1)]),ED()); await w(900); const L1=blk(4,5,2,2); const b1=await undoTo(s1);
await focusG(4,5); s1=snap(); await pasteEv(mk((tb)=>[T(tb[1],Q2)]),ED()); await w(900); const L2=blk(4,5,3,2); const b2=await undoTo(s1);
const ok=pd&&nd===1&&J(B1)===J(L1)&&J(B2)===J(L2)&&gap[0].every(x=>x===null)&&(sel.r1===4&&sel.c1===1&&sel.r2===9&&sel.c2===2)&&L1[0][0]!==null&&L2[2][1]!==null;
return (ok&&back&&b1&&b2)||J({pd,nd,B1,L1,B2,L2,gap,sel,back,b1,b2});"""),
    ("3c F22 같은 모형 · 따옴표가 든 값(따옴 \"표\" 글 · \"전체\" · \"이 · 삼\") → 칸 값이 표 하나만 붙였을 때(옛 pasteText 길)와 같음(요청 판정 - 다르면 두 길 중 어느 쪽이 바른지 개발 판단)",
     r"""const c=load('TT'); if(!c) return 'no TT';
const T=(it,rows)=>({kind:'table',x:it.x,y:it.y,w:it.w,h:it.h,rows}); const mk=(sel)=>{load('TT'); return reid(c,(r)=>{const tb=r.portable.filter(it=>it.kind==='table'), im=r.portable.filter(it=>it.kind==='image'); r.portable=sel(tb,im);});};
await focusG(4,1); const s0=snap(), d0=DID(); const pd=await pasteEv(mk((tb,im)=>[T(tb[0],R1),T(tb[1],R2),...im]),ED()); await until(()=>newDr(d0).length>=1,8000); await w(600);
const B1=blk(4,1,2,2), gap=blk(6,1,1,2), B2=blk(7,1,3,2), sel=S.sel, nd=newDr(d0).length; await undo(); const back=snap()===s0;
await focusG(4,5); let s1=snap(); await pasteEv(mk((tb)=>[T(tb[0],R1)]),ED()); await w(900); const L1=blk(4,5,2,2); const b1=await undoTo(s1);
await focusG(4,5); s1=snap(); await pasteEv(mk((tb)=>[T(tb[1],R2)]),ED()); await w(900); const L2=blk(4,5,3,2); const b2=await undoTo(s1);
const ok=pd&&nd===1&&J(B1)===J(L1)&&J(B2)===J(L2)&&gap[0].every(x=>x===null)&&(sel.r1===4&&sel.c1===1&&sel.r2===9&&sel.c2===2)&&L1[0][0]!==null&&L2[2][1]!==null;
return (ok&&back&&b1&&b2)||J({pd,nd,B1,L1,B2,L2,gap,sel,back,b1,b2});"""),
    ("6e F23 차트 chB → 시트 B15 Ctrl+V → 떠 있는 그림 하나(chart.png · at · dx · dy · w · h = 같은 상자의 사각형 rf 와 같음) · 800×520 · 비지 않음 · /api/image 1번 · '개체 1개를 붙였습니다' 먼저 · '차트 1개는 그림으로 붙였습니다' 따로 0.8초 넘게 뒤 · 실행 취소 · 저장 뒤 새 chart*.png 정확히 하나",
     sh_chart()),
    ("7b 다른 작업 공간의 차트 + 가져올 수 없는 그림(CHX) → 시트 = 차트 그림 하나 · '개체 1개를 붙였습니다' 먼저 · '차트 1개는 그림으로 붙였습니다 · 그림 1개는 가져오지 못했습니다' 뒤 · 실행 취소",
     r"""const c=load('CHX'); if(!c) return 'no CHX'; clrT(); const W=watchT(); const i0=nImg();
const {pd,nw,ids0}=await pasteDr(foreign(c),1,12000); await until(()=>W.seen.some(s=>s.t===KO.chartLost),6000); await w(300); W.stop(); const d=nw[0]||{}; const ps=await picStat(drImg(d.id));
const od=ordered(W.seen,KO.res1,KO.chartLost);
const ok=pd&&nw.length===1&&d.type==='image'&&CHARTPIC.test(d.src||'')&&ps&&ps.ratio>0.01&&od.ia===0&&od.ok&&nImg()-i0===1;
const back=await undoDr(ids0); return (ok&&back)||J({pd,nw,ps,seen:W.seen,od,ups:nImg()-i0,back});"""),
    ("7b' 같은 것 · 그림 주소가 닿지 않는 곳(127.0.0.1:5999 - 받기가 실패) → 시트 = 차트 그림 하나 · '개체 1개를 붙였습니다' 먼저 · '차트 1개는 그림으로 붙였습니다 · 그림 1개는 가져오지 못했습니다' 뒤 · 실행 취소",
     r"""const c=load('CHX'); if(!c) return 'no CHX'; clrT(); const W=watchT(); const i0=nImg();
const {pd,nw,ids0}=await pasteDr((()=>{const f=foreign(c); const r=LSC(); r.portable=r.portable.map(it=>it.kind==='image'?{...it,url:'http://127.0.0.1:5999/assets/images/none.png'}:it); localStorage.setItem('nexa-clip',J(r)); return f;})(),1,12000); await until(()=>W.seen.some(s=>s.t===KO.chartLost),6000); await w(300); W.stop(); const d=nw[0]||{}; const ps=await picStat(drImg(d.id));
const od=ordered(W.seen,KO.res1,KO.chartLost);
const ok=pd&&nw.length===1&&d.type==='image'&&CHARTPIC.test(d.src||'')&&ps&&ps.ratio>0.01&&od.ia===0&&od.ok&&nImg()-i0===1;
const back=await undoDr(ids0); return (ok&&back)||J({pd,nw,ps,seen:W.seen,od,ups:nImg()-i0,back});"""),
    ("(쪽 끝) 늦춰 저장이 끝날 때까지 기다림", r"""await until(()=>!S.dirty,8000); return true;"""),
]


def steps(prefix, help_, lst, timeout=60000):
    # '(info)' · '(재현)' 단계 = 판정 없이 결과 글을 찍는다(smoke dump)
    return [{"name": n, "js": prefix + help_ + "\n" + js, "timeout": timeout, **({"dump": True} if ("(info)" in n or "(재현)" in n) else {})} for n, js in lst]


doc = {"base": "http://127.0.0.1:5667", "timeout": 900, "ignoreErrors": "127\\.0\\.0\\.1:5999|/w/zzother/|none2?\\.png|sheet-range|zc22nolink", "pages": [
    {"url": "/studio/#tbltest/1", "wait": 2500, "steps": [{"name": "클립 222 시험 문서 만들기(슬라이드 zc22slide · 페이지 zc22page · 시트 zc22sheet) · 복사 PNG 끔 · 표시 언어 기억", "js": MAKE}]},
    {"url": "/studio/#zc22slide/1", "wait": 2500, "steps": steps(SPRE, SL_HELP, SL1, 150000)},
    {"url": "/studio/page.html?deck=zc22page", "wait": 2500, "steps": steps(PPRE, PG_HELP, PG, 150000)},
    {"url": "/studio/sheet.html?deck=zc22sheet", "wait": 2500, "steps": steps(XPRE, SH_HELP, SH, 150000)},
    {"url": "/studio/?lang=en#zc22slide/2", "wait": 2500, "steps": steps(SPRE, SL_HELP, SL_EN)},
    {"url": "/studio/page.html?deck=zc22page&lang=en", "wait": 2500, "steps": steps(PPRE, PG_HELP, PG_EN, 150000)},
]}
out = SC / "clip222_ui_test.json"
out.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
print("ok", out)
