# clipgaps_ui_test.json 만들기(0.25.216 클립보드 F1 · F2 · F3 - bb60992 · 0784813 · 13f2a37 · a229e77) - clipx_test 의 준비 · 도우미를 빌려 덱 이름만 바꾼다
import json
from pathlib import Path

SC = Path(__file__).resolve().parents[4] / "studio" / "tests" / "scenarios"
src = json.loads((SC / "clipx_test.json").read_text(encoding="utf-8"))
REN = [("zclippage", "zgpage"), ("zclipsheet", "zgsheet"), ("zclips", "zgslide")]


def ren(s):
    for a, b in REN:
        s = s.replace(a, b)
    return s


def step(prefix):
    return next(s for p in src["pages"] for s in p["steps"] if s["name"].startswith(prefix))["js"]


def pre(prefix, cut):
    js = step(prefix)
    return ren(js[:js.index(cut)])


SPRE = pre("⑩c", "await goS(2)")
PPRE = pre("⑩g", "\n\nawait esc(); await caretIn('b02',0);").replace("q('.pg-obj[data-id=\"PR\"]')", "q('#ed [data-id=\"p01\"]')")
XPRE = pre("⑩h", "await focusG(19,4);")

# 세 화면 공용 - /api/clip-paste 가짜(부른 본문 기록 · __RESP 로 답) · 서버 PC 클립보드를 읽는 다른 길(clip-native · clip-sheet · clip-file)도 막는다(사용자 클립보드를 건드리지 않게)
COMMON = r"""
const tap=()=>{if(window.__CP)return;window.__CP=[];window.__CX=[];window.__RESP={ok:false,reason:'nomatch'};const f0=window.fetch.bind(window);
  const R=(j)=>new Response(JSON.stringify(j),{status:200,headers:{'Content-Type':'application/json'}});
  window.fetch=async(u,o)=>{const s=String(u);
    if(s.includes('/api/clip-paste')){let b=null;try{b=JSON.parse((o||{}).body||'null');}catch(e){} window.__CP.push(b); return R(typeof window.__RESP==='function'?window.__RESP(b):window.__RESP);}
    if(s.includes('/api/clip-native')||s.includes('/api/clip-sheet')||s.includes('/api/clip-file')){window.__CX.push(s.replace(/^.*\/api\//,''));return R({ok:false,reason:'stub'});}
    return f0(u,o);};};
tap();
const calls=()=>(window.__CP||[]).length;
const pngFile=async()=>new File([await mkPng(40,30)],'clip.png',{type:'image/png'});
const PPT_TXT='가나다라 도형 글', PPT_HTML='<html><head><meta name=ProgId content=PowerPoint.Slide><meta name=Generator content="Microsoft PowerPoint 15"></head><body><p>가나다라 도형 글</p></body></html>';
const PPT_ELS=[{type:'rect',x:100,y:100,w:240,h:90,fill:'#336699',text:'가나다라 도형 글',size:18}];
const WD_HEAD='<html xmlns:v="urn:schemas-microsoft-com:vml" xmlns:o="urn:schemas-microsoft-com:office:office" xmlns:w="urn:schemas-microsoft-com:office:word"><head><meta name=ProgId content=Word.Document><meta name=Generator content="Microsoft Word 15"></head><body>';
const WORD_TXT={p:'워드 보통 글입니다',h:WD_HEAD+'<p class=MsoNormal>워드 보통 글입니다</p></body></html>'};
const WORD_PIC={p:'워드 그림 옆 글입니다',h:WD_HEAD+'<p class=MsoNormal><!--[if gte vml 1]><v:shape id="_x0000_i1025" type="#_x0000_t75" style="width:30pt;height:22pt"><v:imagedata src="file:///C:/Users/x/AppData/Local/Temp/msohtmlclip1/01/clip_image001.png" o:title=""/></v:shape><![endif]-->워드 그림 옆 글입니다</p></body></html>'};
const XL_HEAD='<html xmlns:o="urn:schemas-microsoft-com:office:office" xmlns:x="urn:schemas-microsoft-com:office:excel"><head><meta name=ProgId content=Excel.Sheet><meta name=Generator content="Microsoft Excel 15"></head><body>';
const XL_RANGE={p:'엑셀가\t엑셀나\r\n12\t34\r\n',h:XL_HEAD+'<table border=0 cellpadding=0 cellspacing=0><tr><td>엑셀가</td><td>엑셀나</td></tr><tr><td align=right>12</td><td align=right>34</td></tr></table></body></html>'};
const XL_ONE={p:'한 셀 값입니다\r\n',h:XL_HEAD+'<table border=0 cellpadding=0 cellspacing=0><tr><td>한 셀 값입니다</td></tr></table></body></html>'};
const up=(v)=>String(v||'').toUpperCase();
"""

# ---------------------------------------------------------------- 시험 덱
SLIDE = {"id": "zgslide", "title": "클립 F 슬라이드", "slides": [
    {"id": "s1", "elements": [
        {"id": "rt1", "type": "table", "x": 40, "y": 40, "w": 400, "h": 100, "rows": [["R머리1", "R머리2"], ["R값1", "R값2"]], "colW": [1, 1], "size": 16},
        {"id": "to1", "type": "table-obj", "x": 500, "y": 40, "w": 400, "h": 120, "cols": [{"w": 100}, {"w": 300}],
         "rows": [{"cells": [{"v": "머리A", "fill": "#FFEEAA", "bold": True}, {"v": "머리B", "bold": True}]},
                  {"cells": [{"v": "합침칸", "span": [1, 2]}, ""]},
                  {"cells": ["값1", "값2"]}]}]},
    {"id": "s2", "elements": [
        {"id": "ta", "type": "table-obj", "x": 40, "y": 40, "w": 300, "h": 80, "cols": [{"w": 1}, {"w": 1}],
         "rows": [{"cells": [{"v": "T1가", "bold": True}, "T1나"]}, {"cells": ["T1다", "T1라"]}]},
        {"id": "tb", "type": "table", "x": 40, "y": 300, "w": 300, "h": 80, "rows": [["T2가", "T2나"], ["T2다", "T2라"]], "colW": [1, 1], "size": 16},
        {"id": "sh1", "type": "rect", "x": 600, "y": 300, "w": 200, "h": 100, "fill": "#88CCEE", "text": "MIX도형", "size": 16}]},
    {"id": "s3", "elements": []},
    {"id": "s4", "elements": []}]}
P = lambda i, t, **k: {"id": i, "type": "p", **k, "runs": [{"t": t}]}  # noqa: E731
C = lambda i, t: {"id": i, "blocks": [P("q" + i, t)]}  # noqa: E731
BLOCKS = [P("p01", "첫 문단"), P("h01", "제목 하나", style="h1"), P("p02", "본문 문단 둘"),
          {"id": "tq", "type": "table", "cols": [50, 50], "rows": [{"id": "qr1", "cells": [C("q11", "갑"), C("q12", "을")]}, {"id": "qr2", "cells": [C("q21", "병"), C("q22", "정")]}]},
          P("p03", "끝 문단")]
SHEET = {"id": "zgsheet", "title": "클립 F 시트", "kind": "sheet", "slides": [], "sheets": [{"id": "t01", "name": "S", "cells": {
    "A1": "가", "H2": {"v": "old", "fill": "#DDEEFF", "b": True}, "I2": {"fill": "#DDEEFF", "b": True}, "H3": {"fill": "#DDEEFF"}, "I3": {"fill": "#DDEEFF"}},
    "drawings": [{"type": "shape", "id": "SH", "shape": "rect", "at": "E2", "w": 120, "h": 50, "fill": "#FFEEAA", "line": {"c": "#333333", "w": 1}, "text": "시트 도형"}]}]}

MAKE = r"""const put=async(id,d)=>(await fetch('/api/deck/'+id,{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)})).status;
const tp=await (await fetch('/api/deck/zzcmpage')).json();
const page={...tp,id:'zgpage',title:'클립 F 페이지',blocks:%s,objects:[]}; delete page.version;
const a=await put('zgslide',%s); const b=await put('zgpage',page); const c=await put('zgsheet',%s);
sessionStorage.clear(); localStorage.removeItem('nexa-clip'); localStorage.removeItem('nexa-clipNative');
localStorage.setItem('nexa-clipPng','0');  // 복사 때 서버 PNG(1~3초)를 건너뛴다 - 이 시나리오는 붙여넣기만 본다(마지막 단계가 지운다)
sessionStorage.setItem('zg_lang', localStorage.getItem('nexa-lang')==null?'\u0000':localStorage.getItem('nexa-lang'));
const ok=await until(async()=>document.querySelector('#deckTabs button[data-deck="zgslide"]'),15000);
return (a===200&&b===200&&c===200&&!!ok)||JSON.stringify({a,b,c,ok:!!ok});""" % (
    json.dumps(BLOCKS, ensure_ascii=False), json.dumps(SLIDE, ensure_ascii=False), json.dumps(SHEET, ensure_ascii=False))

# ---------------------------------------------------------------- 슬라이드(첫 방문)
SL_HELP = COMMON + r"""
const ty=(e)=>e.type; const txt=(e)=>String(e.text||'');
const cellOf=(t,r,i)=>{const x=(((t.rows||[])[r]||{}).cells||[])[i];return x&&typeof x==='object'?x:{v:x};};
const foreign=async(name,fid)=>{const c=load(name); if(!c) return null; const r=LSC(); r.id=fid; r.ws='/w/zzother'; localStorage.setItem('nexa-clip',J(r)); return {p:c.p,h:c.h.replace(/data-nexa-clip="[a-z0-9]+"/,'data-nexa-clip="'+fid+'"')};};
"""
SL1 = [
    ("①0 (준비) 슬라이드 렌더 표 rt1 · 표 객체 to1 을 하나씩 복사 → 공용 모형 표에 cells · colW (to1 은 spans r1c0 cs2 · 칸 bg #FFEEAA) · 보관 RT · TO",
     r"""await goS(1); await esc(); await down('rt1'); const a=await copyEv(); const ra=LSC()||{}; keep('RT',a); await esc();
await down('to1'); const b=await copyEv(); const rb=LSC()||{}; keep('TO',b); await esc();
const ta=(ra.portable||[])[0]||{}, tb=(rb.portable||[])[0]||{};
const ok=a.pd&&b.pd&&ta.kind==='table'&&Array.isArray(ta.cells)&&Array.isArray(ta.colW)&&tb.kind==='table'&&J(tb.spans||[])===J([{r:1,c:0,rs:1,cs:2}])&&up(((tb.cells||[])[0]||[])[0]&&tb.cells[0][0].bg)==='#FFEEAA'&&(tb.cells[0][0]||{}).b===true&&tb.colW[1]/tb.colW[0]>2.9&&tb.colW[1]/tb.colW[0]<3.1;
return ok||J({a:a.pd,b:b.pd,ta:{k:ta.kind,colW:ta.colW,c0:ta.cells&&ta.cells[0]},tb:{spans:tb.spans,colW:tb.colW,c0:tb.cells&&tb.cells[0],rule:tb.rule}});"""),
    # 0.25.220 F5(030d992) - 다른 작업 공간이라도 같은 종류(슬라이드 → 슬라이드)면 원본 그대로(NexaClip.moveIn → dupEl · 자리 +16) - 전에는 공용 모형(addPortable · 가운데 · 렌더 표도 표 객체)
    ("①c 다른 작업 공간에서 온 복사(nexa-clip 기록의 ws='/w/zzother' · id 를 바꿔 here=false 길 - F5 원본 그대로 = moveIn → o.paste) → to1 은 표 객체 서식째(머리A 채움 #FFEEAA · 굵게 · 합침칸 span [1,2] · 열 비율 1:3 · 자리 x 516 = 원본 +16) · rt1 은 원본 종류(렌더 표 table) 2×2 · 자리 x 56 · 각각 실행 취소 한 번",
     r"""await goS(3); await esc(); const ids0=ids();
const c=await foreign('TO','zgfor01'); if(!c) return 'no TO'; const pd=await pasteEv(c,document.body); await until(()=>newEls(ids0).length>=1,6000); await w(300);
const nw=newEls(ids0), t=nw[0]||{}; const cw=(t.cols||[]).map(x=>x.w);
const okT=nw.length===1&&t.type==='table-obj'&&(t.rows||[]).length===3&&up(cellOf(t,0,0).fill)==='#FFEEAA'&&cellOf(t,0,0).bold===true&&cellOf(t,0,1).bold===true&&J(cellOf(t,1,0).span)===J([1,2])&&cellOf(t,1,0).v==='합침칸'&&cellOf(t,2,1).v==='값2'&&cw.length===2&&cw[1]/cw[0]>2.8&&cw[1]/cw[0]<3.2&&t.x===516&&t.y===56;
await undo(); const back1=J(ids())===J(ids0);
const c2=await foreign('RT','zgfor02'); const pd2=await pasteEv(c2,document.body); await until(()=>newEls(ids0).length>=1,6000); await w(300);
const n2=newEls(ids0), t2=n2[0]||{}; const okR=n2.length===1&&t2.type==='table'&&t2.x===56&&t2.y===56&&J((t2.rows||[]).map(r=>(Array.isArray(r)?r:r.cells||[]).map(x=>x&&typeof x==='object'?x.v:x)))===J([['R머리1','R머리2'],['R값1','R값2']]);
await undo(); const back2=J(ids())===J(ids0);
return (pd&&okT&&back1&&pd2&&okR&&back2)||J({pd,okT,back1,t:{type:t.type,cols:t.cols,rows:(t.rows||[]).map(r=>r.cells)},pd2,okR,back2,t2:{type:t2.type,rows:(t2.rows||[]).map(r=>r.cells)}});"""),
    ("② (준비) 슬라이드 2 의 표 2개(표 객체 ta · 렌더 표 tb) + 도형 sh1 을 같이 골라 복사 → 공용 모형 table · table · shape · 보관 MIX",
     r"""await goS(2); await esc(); const sa=await selAll(); const c=await copyEv(); const r=LSC()||{}; keep('MIX',c); await esc();
const kinds=(r.portable||[]).map(x=>x.kind);
return (sa.length===3&&c.pd&&J(kinds.slice().sort())===J(['shape','table','table']))||J({sa,kinds,pd:c.pd});"""),
    ("③a F2 글 · 표 · 글 · 표 · 글 HTML 붙여넣기 → 요소 5개(text · table-obj · text · table-obj · text)가 위→아래 차례(y 증가 · 사이 ≥ 16px) · 표는 2×2 · 알림 '표 2개와 글 상자 3개를 차례로 붙였습니다' · 실행 취소 한 번에 모두 사라짐",
     r"""await goS(3); await esc(); const ids0=ids();
const T=(a,b,c,d)=>'<table><tr><td>'+a+'</td><td>'+b+'</td></tr><tr><td>'+c+'</td><td>'+d+'</td></tr></table>';
const h='<p>글 하나</p>'+T('가','나','다','라')+'<p>글 둘</p>'+T('마','바','사','아')+'<p>글 셋</p>';
const pd=await pasteEv({p:'글 하나\n가\t나\n다\t라\n글 둘\n마\t바\n사\t아\n글 셋',h},document.body); await w(300);
const nw=newEls(ids0); const types=nw.map(ty); const ys=nw.map(e=>e.y); const gaps=nw.slice(1).map((e,i)=>e.y-(nw[i].y+nw[i].h));
const texts=nw.filter(e=>e.type==='text').map(txt); const g=(t)=>(t.rows||[]).map(r=>r.cells.map(x=>x&&typeof x==='object'?x.v:x));
const tbs=nw.filter(e=>e.type==='table-obj').map(g); const toast=toastT();
const ok=pd&&J(types)===J(['text','table-obj','text','table-obj','text'])&&gaps.every(v=>v>=15)&&J(texts)===J(['글 하나','글 둘','글 셋'])&&J(tbs)===J([[['가','나'],['다','라']],[['마','바'],['사','아']]])&&/^표 2개와 글 상자 3개를 차례로 붙였습니다$/.test(toast);
await undo(); const back=J(ids())===J(ids0);
return (ok&&back)||J({pd,types,ys,gaps,texts,tbs,toast,back});"""),
    ("③b F2 회귀 - 표 하나뿐인 HTML(2×2 · 앞뒤 빈 글) → 전과 같이 표 객체 하나(가운데 · 알림 '표를 붙였습니다(2행 × 2열)') · 실행 취소",
     r"""await goS(3); await esc(); const ids0=ids();
const pd=await pasteEv({p:'가\t나\n다\t라',h:'<meta charset="utf-8"><table><tr><td>가</td><td>나</td></tr><tr><td>다</td><td>라</td></tr></table>'},document.body); await w(300);
const nw=newEls(ids0), t=nw[0]||{}; const toast=toastT();
const ok=pd&&nw.length===1&&t.type==='table-obj'&&J(t.rows.map(r=>r.cells.map(x=>x&&typeof x==='object'?x.v:x)))===J([['가','나'],['다','라']])&&/^표를 붙였습니다\(2행 × 2열\)/.test(toast);
await undo(); const back=J(ids())===J(ids0);
return (ok&&back)||J({pd,nw:nw.map(e=>e.type),toast,back});"""),
    ("③c F2 한 칸 표 = 글 - 한 칸 표만인 HTML → 글 상자 하나('한칸글') · 글 + 한 칸 표 + 글 HTML → 글 상자 하나(표 객체 없음) · 각각 실행 취소",
     r"""await goS(3); await esc(); const ids0=ids();
const pd=await pasteEv({p:'한칸글',h:'<table><tr><td>한칸글</td></tr></table>'},document.body); await w(300);
const n1=newEls(ids0).map(e=>e.type+':'+txt(e)); await undo(); const b1=J(ids())===J(ids0);
const pd2=await pasteEv({p:'앞 글\n배치칸\n뒤 글',h:'<p>앞 글</p><table><tr><td>배치칸</td></tr></table><p>뒤 글</p>'},document.body); await w(300);
const n2=newEls(ids0).map(e=>e.type); await undo(); const b2=J(ids())===J(ids0);
return (pd&&J(n1)===J(['text:한칸글'])&&b1&&pd2&&J(n2)===J(['text'])&&b2)||J({pd,n1,b1,pd2,n2,b2});"""),
    ("④s F3 슬라이드 - Word 보통 글 · Word 그림(VML _x0000_t75)+글 · Excel 범위 · Excel 한 칸(6자) → /api/clip-paste 0번 · 결과 = 글 상자 / 그림 요소 / 표 객체 2×2 / 글 상자 · 각각 실행 취소",
     r"""await goS(4); await esc(); const ids0=ids(); window.__CP.length=0; const out={};
const one=async(name,c,want,ms)=>{const pd=await pasteEv(c,document.body); await until(()=>newEls(ids0).length>=1,ms||3000); await w(600); const nw=newEls(ids0); out[name]={pd,got:nw.map(e=>e.type+(e.type==='text'?':'+txt(e).trim():'')),calls:calls()}; const ok=calls()===0&&J(out[name].got)===J(want); await undo(); await w(200); if(J(ids())!==J(ids0)) out[name].back=false; return ok&&J(ids())===J(ids0);};
const f=await pngFile();
const r1=await one('wordTxt',WORD_TXT,['text:워드 보통 글입니다']);
const r2=await one('wordPic',{...WORD_PIC,f:[f]},['image'],8000);
const r3=await one('xlRange',XL_RANGE,['table-obj']);
const r4=await one('xlOne',XL_ONE,['text:한 셀 값입니다']);
return (r1&&r2&&r3&&r4)||J(out);"""),
    ("(쪽 끝) 늦춰 저장이 끝날 때까지 기다림", r"""const ok=await until(()=>!S.dirty,15000); return ok?true:'dirty 가 풀리지 않음';"""),
]

# ---------------------------------------------------------------- 페이지
PG_HELP = COMMON + r"""
const pasteBodyF=async(c)=>{const t=document.activeElement||document.body;const dt=new DataTransfer();for(const f of (c.f||[]))dt.items.add(f);if(c.p!=null)dt.setData('text/plain',c.p);if(c.h)dt.setData('text/html',c.h);const ev=CE('paste',dt,t);let bi=false;if(!ev.defaultPrevented){bi=true;t.dispatchEvent(new InputEvent('beforeinput',{inputType:'insertFromPaste',dataTransfer:dt,bubbles:true,cancelable:true}));}await w(600);return {pd:ev.defaultPrevented,bi};};
const newT=()=>tables().filter(t=>t.id!=='tq');
const allText=()=>J(B());
"""
PG = [
    ("①a F1 슬라이드 표 객체 to1 → 페이지 본문(p02 끝) → 표 블록 하나 · 머리A 칸 채움 #FFEEAA · 굵게 · 합침칸 colspan 2 · 열 비율 cols 1:3 · 실행 취소 한 번에 사라짐 / 렌더 표 rt1 → 표 블록 2×2(R머리1 …) · 실행 취소",
     r"""const c=load('TO'); if(!c) return 'no TO'; await esc(); await caretIn('p02',6); const n0=tables().length, b0=J(B());
const pd=await pasteEv(c); await until(()=>tables().length>n0,4000); await w(300);
const nt=newT(), t=nt[0]||{rows:[]}; const cell=(r,i)=>(((t.rows[r]||{}).cells)||[])[i]||{};
const bold=(cell(0,0).blocks||[]).some(b=>(b.runs||[]).some(x=>x.b)); const cols=t.cols||[]; const ratio=cols.length===2?cols[1]/cols[0]:0;
const okA=pd&&nt.length===1&&up(cell(0,0).fill)==='#FFEEAA'&&bold&&cell(1,0).colspan===2&&cellT(cell(1,0))==='합침칸'&&ratio>2.7&&ratio<3.3;
await undo(); const back=J(B())===b0;
const c2=load('RT'); await esc(); await caretIn('p02',6); const pd2=await pasteEv(c2); await until(()=>tables().length>n0,4000); await w(300);
const t2=newT()[0]; const g2=t2?grid(t2):null; await undo(); const back2=J(B())===b0;
return (okA&&back&&pd2&&J(g2)===J([['R머리1','R머리2'],['R값1','R값2']])&&back2)||J({pd,n:nt.length,t:{cols,rows:(t.rows||[]).map(r=>r.cells.map(x=>({fill:x.fill,colspan:x.colspan,t:cellT(x),b:(x.blocks||[]).some(b=>(b.runs||[]).some(y=>y.b))})))},back,pd2,g2,back2});"""),
    ("③ (준비) 페이지 본문 범위(제목 h01 · 문단 p02 · 표 tq) 복사 → text/html 에 표 · 제목 글 · 보관 PB",
     r"""await esc(); E.ed.focus(); E.ed.select({id:'h01',off:0},{id:'p03',off:0}); await w(250); const c=await copyEv(); keep('PB',c);
return (c.pd&&/<table/i.test(c.h)&&/제목 하나/.test(c.h)&&/본문 문단 둘/.test(c.h))||J({pd:c.pd,h:c.h.slice(0,600),p:c.p});"""),
    ("④p F3 PowerPoint 꼴 클립보드(그림 png + 4자 이상 글 + meta ProgId PowerPoint.Slide) → 페이지 본문 → /api/clip-paste 1번(png · text 해시) · 가짜 응답 els(사각형 1) → 떠 있는 개체 1개(도형 · 글 '가나다라 도형 글') · 본문 글은 그대로 · 실행 취소",
     r"""await esc(); await caretIn('p02',0); window.__CP.length=0; window.__RESP={ok:true,els:PPT_ELS}; const n0=O().length, bt0=btext();
const f=await pngFile(); const r=await pasteBodyF({p:PPT_TXT,h:PPT_HTML,f:[f]}); await until(()=>O().length>n0,5000); await w(300);
const nw=O().slice(n0), o=nw[0]||{}; const body=(o.blocks||[]).map(runsT).join('\n'); const cp=(window.__CP[0]||{});
const ok=r.pd&&calls()===1&&!!cp.png&&!!cp.text&&nw.length===1&&o.type==='shape'&&/가나다라 도형 글/.test(body)&&btext()===bt0;
window.__RESP={ok:false,reason:'nomatch'}; let k=0; while(k<3&&O().length!==n0){await undo();k++;}
return (ok&&O().length===n0)||J({r,calls:calls(),cp:Object.keys(cp),nw:nw.map(x=>({type:x.type,shape:x.shape,body:(x.blocks||[]).map(runsT).join('|')})),bt:btext(),bt0,k});"""),
    ("④p' F3 페이지 본문 - Word 보통 글 · Word 그림+글 · Excel 범위 · Excel 한 칸 → /api/clip-paste 0번 · 결과 = 문단 글 / 문단 글 / 표 블록 2×2 / 글 '한 셀 값입니다' · 각각 실행 취소로 제자리",
     r"""window.__CP.length=0; const out={}; const b0=J(B());
const one=async(name,c,chk)=>{await esc(); await caretIn('p02',6); const r=await pasteBodyF(c); await w(300); const nt=newT(); const got={pd:r.pd,bi:r.bi,calls:calls(),bt:btext(),tables:nt.map(grid),imgs:B().filter(b=>b.type==='image').length,objs:O().length};
  const ok=calls()===0&&chk(got); out[name]={ok,...got}; let k=0; while(k<4&&J(B())!==b0){await undo();k++;} out[name].back=J(B())===b0; return ok&&out[name].back;};
const f=await pngFile();
const r1=await one('wordTxt',WORD_TXT,(g)=>/워드 보통 글입니다/.test(g.bt)&&g.tables.length===0);
const r2=await one('wordPic',{...WORD_PIC,f:[f]},(g)=>/워드 그림 옆 글입니다/.test(g.bt)&&g.tables.length===0);
const r3=await one('xlRange',XL_RANGE,(g)=>J(g.tables)===J([[['엑셀가','엑셀나'],['12','34']]]));
const r4=await one('xlOne',XL_ONE,(g)=>/한 셀 값입니다/.test(g.bt)||J(g.tables).includes('한 셀 값입니다'));
return (r1&&r2&&r3&&r4)||J(out);"""),
    ("(쪽 끝) 늦춰 저장이 끝날 때까지 기다림", r"""await until(()=>!S.dirty,8000); return true;"""),
]

# ---------------------------------------------------------------- 시트
SH_HELP = COMMON + r"""
const C=(k)=>{const c=sh().cells[k];return c&&typeof c==='object'?c:{v:c};};
const mg=()=>J(sh().merges||[]);
const fake=(id,portable)=>{const rec={id,kind:'slide',ws:NexaClip.WS(),data:[],portable,plain:NexaClip.plain(portable),t:Date.now()};localStorage.setItem('nexa-clip',J(rec));return {p:rec.plain,h:'<div data-nexa-clip="'+id+'"></div>'};};
const snap=()=>J({c:sh().cells,m:sh().merges||null,d:(sh().drawings||[]).length});
const undoTo=async(s0)=>{let k=0;while(k<4&&snap()!==s0){await undo();k++;}return k;};
"""
SH = [
    ("①b F1 슬라이드 표 객체 to1 → 시트 B2 → 값(B2 머리A · C2 머리B · B3 합침칸 · C4 값2) · 채움(B2 #FFEEAA) · 굵게(B2 · C2) · 병합 B3:C3 · 실행 취소 한 번에 제자리",
     r"""const c=load('TO'); if(!c) return 'no TO'; const s0=snap(); await focusG(1,1); const pd=await pasteEv(c,ED()); await until(()=>C('B2').v!=null,4000); await w(300);
const got={B2:C('B2'),C2:C('C2'),B3:C('B3'),C4:C('C4'),mg:mg()};
const ok=C('B2').v==='머리A'&&up(C('B2').fill)==='#FFEEAA'&&C('B2').b===true&&C('C2').v==='머리B'&&C('C2').b===true&&C('B3').v==='합침칸'&&C('C4').v==='값2'&&/B3:C3/.test(mg());
await undo(); const back=snap()===s0;
return (ok&&back)||J({pd,got,back});"""),
    ("②a 서식 없는 표(옛 복사 - cells · colW · spans 없음 · 공용 모형을 직접 만든 기록)를 서식 있는 칸 H2(채움 #DDEEFF · 굵게) 자리에 → 값 P1..P4 · H2 · I2 · H3 의 채움 · 굵게가 남음 · 실행 취소",
     r"""const s0=snap(); const c=fake('zgplain01',[{kind:'table',x:0,y:0,w:200,h:60,rows:[['P1','P2'],['P3','P4']]}]); await focusG(1,7); const pd=await pasteEv(c,ED()); await until(()=>C('H2').v==='P1',4000); await w(300);
const got={H2:C('H2'),I2:C('I2'),H3:C('H3'),I3:C('I3')};
const ok=C('H2').v==='P1'&&C('I3').v==='P4'&&up(C('H2').fill)==='#DDEEFF'&&C('H2').b===true&&up(C('I2').fill)==='#DDEEFF'&&C('I2').b===true&&up(C('H3').fill)==='#DDEEFF';
const k=await undoTo(s0); return (ok&&snap()===s0)||J({pd,got,k});"""),
    ("②d Word 표 HTML(굵게 = 칸 안쪽 <b style='mso-bidi-font-weight:normal'> · span font-weight:bold) → parseHtmlTable 굵게 [[참,참],[거짓(일부만 굵게),참]] · B40 에 붙이면 B40 · C40 · C41 굵게 · B40 채움 #FFEEAA · B41 굵게 아님 · 실행 취소 (0.25.217)",
     r"""const H="<html><head><meta name=ProgId content=Word.Document></head><body><table border=1><tr><td style='background:#FFEEAA'><p class=MsoNormal><b style='mso-bidi-font-weight:normal'><span style='color:black'>머리 가</span><span lang=EN-US><o:p></o:p></span></b></p></td><td style='background:#FFEEAA'><p class=MsoNormal><b style='mso-bidi-font-weight:normal'>머리 나</b></p></td></tr><tr><td><p class=MsoNormal>값 <b>1</b></p></td><td><p class=MsoNormal><span style='font-weight:bold'>값 2</span></p></td></tr></table></body></html>";
const g=window.NexaSheet.parseHtmlTable(H); const st=g.map(r=>r.map(c=>!!c.style.b));
const s0=snap(); await focusG(39,1); const pd=await pasteEv({p:'머리 가\t머리 나\n값 1\t값 2',h:H},ED()); await until(()=>C('B40').v==='머리 가',4000); await w(300);
const ok=J(st)===J([[true,true],[false,true]])&&C('B40').b===true&&up(C('B40').fill)==='#FFEEAA'&&C('C40').b===true&&!C('B41').b&&C('C41').b===true;
const k=await undoTo(s0); return (ok&&snap()===s0)||J({st,pd,B40:C('B40'),C40:C('C40'),B41:C('B41'),C41:C('C41'),k});"""),
    ("②b 선 색(rule) 없는 서식 표(굵게만) → B30:C31 어디에도 bd 없음 · N1 굵게 / 대조: 같은 표에 rule #FF0000 → B35 에 bd 있음 · 각각 실행 취소",
     r"""const s0=snap(); const T=(rows,rule)=>[{kind:'table',x:0,y:0,w:200,h:60,rows,cells:[[{b:true},{}],[{},{}]],...(rule?{rule}:{})}];
await focusG(29,1); const pd=await pasteEv(fake('zgbare01',T([['N1','N2'],['N3','N4']])),ED()); await until(()=>C('B30').v==='N1',4000); await w(300);
const ks=['B30','C30','B31','C31'], bd=ks.map(k=>C(k).bd||null); const okA=C('B30').b===true&&C('C31').v==='N4'&&bd.every(v=>v==null);
const k1=await undoTo(s0);
await focusG(34,1); const pd2=await pasteEv(fake('zgrule01',T([['L1','L2'],['L3','L4']],'#FF0000')),ED()); await until(()=>C('B35').v==='L1',4000); await w(300);
const bd2=C('B35').bd||null; const okB=!!bd2; const k2=await undoTo(s0);
return (okA&&okB&&snap()===s0)||J({pd,bd,b30:C('B30'),pd2,bd2,k1,k2});"""),
    ("②c 표 2개 + 도형 1개(MIX) → 시트 B20 → 첫 표 B20:C21(T1가 굵게) · 한 행(22) 띄고 둘째 표 B23:C24(T2가 …) · 도형은 떠 있는 개체 1개(글 MIX도형) · 실행 취소 한 번에 모두 사라짐",
     r"""const c=load('MIX'); if(!c) return 'no MIX'; const s0=snap(); const d0=DR().length; await focusG(19,1); const pd=await pasteEv(c,ED()); await until(()=>C('B23').v!=null&&DR().length>d0,5000); await w(300);
const got={B20:C('B20'),C21:C('C21'),B22:C('B22'),C22:C('C22'),B23:C('B23'),C24:C('C24'),nd:DR().length-d0,dt:(DR()[DR().length-1]||{}).text};
const ok=C('B20').v==='T1가'&&C('B20').b===true&&C('C21').v==='T1라'&&C('B22').v==null&&C('C22').v==null&&C('B23').v==='T2가'&&C('C24').v==='T2라'&&DR().length===d0+1&&(DR()[DR().length-1]||{}).text==='MIX도형';
await undo(); const back=snap()===s0;
return (ok&&back)||J({pd,got,back});"""),
    ("④x F3 PowerPoint 꼴 클립보드(그림 png + 글 + meta PowerPoint.Slide) → 시트 → /api/clip-paste 1번 · 가짜 응답 els → 떠 있는 도형 1개(글 '가나다라 도형 글') · 칸 값 없음 · 실행 취소",
     r"""const s0=snap(); const d0=DR().length; await focusG(9,9); window.__CP.length=0; window.__RESP={ok:true,els:PPT_ELS};
const f=await pngFile(); const pd=await pasteEv({p:PPT_TXT,h:PPT_HTML,f:[f]},ED()); await until(()=>DR().length>d0,5000); await w(300);
const nd=DR().slice(d0); const ok=calls()===1&&nd.length===1&&nd[0].type==='shape'&&/가나다라 도형 글/.test(nd[0].text||'')&&C('J10').v==null;
window.__RESP={ok:false,reason:'nomatch'}; const k=await undoTo(s0);
return (ok&&snap()===s0)||J({pd,calls:calls(),nd,J10:C('J10'),k});"""),
    ("④x' F3 시트 - Word 보통 글 · Word 그림+글 · Excel 범위 · Excel 한 칸 → /api/clip-paste 0번 · 결과 = 칸 글 / 칸 글(그림 안 생김) / 2×2 값 / 칸 값 · 각각 실행 취소",
     r"""window.__CP.length=0; const out={}; const s0=snap(); const d0=DR().length;
const one=async(name,c,chk)=>{await focusG(39,1); const pd=await pasteEv(c,ED()); await w(1800); const got={pd,calls:calls(),B40:C('B40').v,C40:C('C40').v,B41:C('B41').v,C41:C('C41').v,nd:DR().length-d0};
  const ok=calls()===0&&chk(got); out[name]={ok,...got}; out[name].k=await undoTo(s0); out[name].back=snap()===s0; return ok&&out[name].back;};
const f=await pngFile();
const r1=await one('wordTxt',WORD_TXT,(g)=>g.B40==='워드 보통 글입니다'&&g.nd===0);
const r2=await one('wordPic',{...WORD_PIC,f:[f]},(g)=>g.B40==='워드 그림 옆 글입니다'&&g.nd===0);
const r3=await one('xlRange',XL_RANGE,(g)=>g.B40==='엑셀가'&&g.C40==='엑셀나'&&String(g.B41)==='12'&&String(g.C41)==='34');
const r4=await one('xlOne',XL_ONE,(g)=>g.B40==='한 셀 값입니다'&&g.C40==null);
return (r1&&r2&&r3&&r4)||J(out);"""),
    ("(쪽 끝) 늦춰 저장이 끝날 때까지 기다림", r"""const ok=await until(()=>!S.dirty,15000); return ok?true:'dirty 가 풀리지 않음';"""),
]

# ---------------------------------------------------------------- 슬라이드(다시) · 영어 화면
SL2 = [
    ("③d F2 페이지 본문 범위 복사(제목 · 문단 · 표 2×2) → 슬라이드 → 글 상자(제목 하나 · 본문 문단 둘) 위 · 표 객체(갑 을 / 병 정) 아래 · 실행 취소 한 번",
     r"""const c=load('PB'); if(!c) return 'no PB'; await goS(3); await esc(); const ids0=ids(); const pd=await pasteEv(c,document.body); await w(300);
const nw=newEls(ids0); const types=nw.map(ty); const t=nw.find(e=>e.type==='text')||{}, tb=nw.find(e=>e.type==='table-obj')||{};
const g=(tb.rows||[]).map(r=>r.cells.map(x=>x&&typeof x==='object'?x.v:x));
const ok=pd&&J(types)===J(['text','table-obj'])&&/제목 하나/.test(txt(t))&&/본문 문단 둘/.test(txt(t))&&J(g)===J([['갑','을'],['병','정']])&&t.y<tb.y;
await undo(); const back=J(ids())===J(ids0);
return (ok&&back)||J({pd,types,t:txt(t),g,y:[t.y,tb.y],toast:toastT(),back});"""),
    ("(쪽 끝) 늦춰 저장이 끝날 때까지 기다림", r"""const ok=await until(()=>!S.dirty,15000); return ok?true:'dirty 가 풀리지 않음';"""),
]
EN = [
    ("③e F2 영어 화면(?lang=en) - 글(30줄) · 표 · 글 · 표 · 그림 1 HTML → 알림이 영어 조각(Pasted 2 table(s) and 2 text box(es) in order · Left out 1 picture(s) … · Overflowed below the slide) · 위 32px 부터 · 실행 취소 · 표시 언어 되돌림",
     r"""await goS(3); await esc(); const ids0=ids(); const lang=document.documentElement.lang;
const T=(a)=>'<table><tr><td>'+a+'1</td><td>'+a+'2</td></tr><tr><td>'+a+'3</td><td>'+a+'4</td></tr></table>';
const many=Array.from({length:30},(_,i)=>'<p>긴 글 '+(i+1)+'</p>').join('');
const IMG='<p><img src="data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==" width=10 height=10></p>';
const pd=await pasteEv({p:'x',h:many+T('A')+'<p>중간 글</p>'+IMG+T('B')},document.body);
const okT=await until(()=>/Pasted 2 table\(s\) and 2 text box\(es\) in order/.test(toastT()),3000); const toast=toastT();
const nw=newEls(ids0); const types=nw.map(ty);
const ok=pd&&lang==='en'&&!!okT&&/Left out 1 picture\(s\)/.test(toast)&&/Overflowed below the slide/.test(toast)&&!/[가-힣]/.test(toast)&&J(types)===J(['text','table-obj','text','table-obj'])&&nw[0].y===32;
await undo(); const back=J(ids())===J(ids0);
const pv=sessionStorage.getItem('zg_lang'); if(pv==null||pv==='\u0000') localStorage.removeItem('nexa-lang'); else localStorage.setItem('nexa-lang',pv);
localStorage.removeItem('nexa-clipPng');
return (ok&&back)||J({pd,lang,toast,types,y0:nw[0]&&nw[0].y,back});"""),
    ("(쪽 끝) 늦춰 저장이 끝날 때까지 기다림", r"""const ok=await until(()=>!S.dirty,15000); return ok?true:'dirty 가 풀리지 않음';"""),
]

doc = {"base": "http://127.0.0.1:5667", "pages": [
    {"url": "/studio/#tbltest/1", "wait": 2500, "steps": [{"name": "클립 F 시험 문서 만들기(슬라이드 zgslide · 페이지 zgpage · 시트 zgsheet) · 복사 PNG 끔", "js": MAKE}]},
    {"url": "/studio/#zgslide/1", "wait": 2500, "steps": [{"name": n, "js": SPRE + SL_HELP + "\n" + js} for n, js in SL1]},
    {"url": "/studio/page.html?deck=zgpage", "wait": 2500, "steps": [{"name": n, "js": PPRE + PG_HELP + "\n" + js} for n, js in PG]},
    {"url": "/studio/sheet.html?deck=zgsheet", "wait": 2500, "steps": [{"name": n, "js": XPRE + SH_HELP + "\n" + js} for n, js in SH]},
    {"url": "/studio/#zgslide/3", "wait": 2500, "steps": [{"name": n, "js": SPRE + SL_HELP + "\n" + js} for n, js in SL2]},
    {"url": "/studio/?lang=en#zgslide/3", "wait": 2500, "steps": [{"name": n, "js": SPRE + SL_HELP + "\n" + js} for n, js in EN]},
]}
out = SC / "clipgaps_ui_test.json"
out.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
print("ok", out)
