# 붙여넣은 표의 기본 글자색 - 세 읽기 한 규칙(PG-185 ④ 실물 · 개발 a6baf88 · 203914f) → studio/tests/scenarios/wintext2_test.json
# 실물 대조(Excel 365 · Word 클립보드): Excel <style> 의 td 요소 규칙 td {color:black} = 문서 기본 글자색 · '자동' 칸 .xlNN {color:windowtext} ·
# 검정 음영 = background:black · Word '자동' 글자 = color:black + mso-color-alt:windowtext(어두운 음영 위는 color:white + mso-color-alt:windowtext).
# 규칙(공용 NexaHtmlGrid): tagRule - 요소 규칙(td · th · tr · table · body)의 color · mso-color-alt 는 뺀다(기본색) / autoText - mso-color-alt:windowtext|auto 이고
# color 가 검정일 때만 기본색 · white + mso-color-alt 는 흰색 그대로 / 시트 parseHtmlTable 이 칸 안 span · font · p 글자색을 읽음(조각 글자 수가 가장 많은 색).
# 판정 = 저장 값(S.deck · B() · sh()) + 화면 계산 색(getComputedStyle - 기본 칸과 '자동' 칸이 같은 색 · 빨강 · 흰색). 실패면 J({저장 값 · 화면 색}).
# 가짜 클립보드(DataTransfer paste) · /api/clip-paste · clip-native · clip-sheet · clip-file 은 가짜(사용자 클립보드 · Office 를 건드리지 않는다).
# clipx_test 의 준비 · 도우미를 빌려 덱 이름만 바꾼다(mk_wintext 와 같은 방식).
import json
from pathlib import Path

SC = Path(__file__).resolve().parents[4] / "studio" / "tests" / "scenarios"
src = json.loads((SC / "clipx_test.json").read_text(encoding="utf-8"))
REN = [("zclippage", "zw2page"), ("zclipsheet", "zw2sheet"), ("zclips", "zw2slide")]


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

# 세 화면 공용 - /api/clip-paste 가짜 · 서버 PC 클립보드를 읽는 다른 길(clip-native · clip-sheet · clip-file)도 막는다 + 실물 꼴 HTML + 화면 색 읽기
COMMON = r"""
const tap=()=>{if(window.__CP)return;window.__CP=[];window.__CX=[];window.__RESP={ok:false,reason:'nomatch'};const f0=window.fetch.bind(window);
  const R=(j)=>new Response(JSON.stringify(j),{status:200,headers:{'Content-Type':'application/json'}});
  window.fetch=async(u,o)=>{const s=String(u);
    if(s.includes('/api/clip-paste')){let b=null;try{b=JSON.parse((o||{}).body||'null');}catch(e){} window.__CP.push(b); return R(typeof window.__RESP==='function'?window.__RESP(b):window.__RESP);}
    if(s.includes('/api/clip-native')||s.includes('/api/clip-sheet')||s.includes('/api/clip-file')){window.__CX.push(s.replace(/^.*\/api\//,''));return R({ok:false,reason:'stub'});}
    return f0(u,o);};};
tap();
const up=(v)=>String(v||'').toUpperCase();
const leafOf=(root,txt)=>{if(!root)return null;const m=[...root.querySelectorAll('*')].filter(x=>String(x.textContent||'').trim()===txt);return m.length?m[m.length-1]:(String(root.textContent||'').trim()===txt?root:null);};
const rgbAt=(root,txt)=>{const e=leafOf(root,txt);return e?getComputedStyle(e).color:null;};
const RED='rgb(255, 0, 0)', WHITE='rgb(255, 255, 255)', DRED='rgb(192, 0, 0)';
const XL_HEAD='<html xmlns:v="urn:schemas-microsoft-com:vml" xmlns:o="urn:schemas-microsoft-com:office:office" xmlns:x="urn:schemas-microsoft-com:office:excel" xmlns="http://www.w3.org/TR/REC-html40"><head><meta http-equiv=Content-Type content="text/html; charset=utf-8"><meta name=ProgId content=Excel.Sheet><meta name=Generator content="Microsoft Excel 15">';
const XL_CSS='<style><!--table{mso-displayed-decimal-separator:"."; mso-displayed-thousand-separator:",";} td{padding-top:1px;padding-right:1px;padding-left:1px;mso-ignore:padding;color:black;font-size:11.0pt;font-weight:400;font-style:normal;text-decoration:none;font-family:"맑은 고딕", monospace;mso-font-charset:129;mso-number-format:General;text-align:general;vertical-align:middle;border:none;mso-background-source:auto;mso-pattern:auto;mso-protection:locked visible;white-space:nowrap;mso-rotate:0;} .xl65{mso-style-parent:style0;color:windowtext;} .xl66{mso-style-parent:style0;color:red;} .xl67{mso-style-parent:style0;color:white;background:black;mso-pattern:black none;}--></style>';
const XL_P='기본칸\t자동칸\r\n빨강칸\t흰글칸\r\n';
const XL_H=XL_HEAD+XL_CSS+'</head><body link="#0563C1" vlink="#954F72"><table border=0 cellpadding=0 cellspacing=0 width=144 style="border-collapse:collapse;width:108pt"><!--StartFragment--><col width=72 span=2 style="width:54pt"><tr height=22 style="height:16.5pt"><td height=22 width=72 style="height:16.5pt;width:54pt">기본칸</td><td class=xl65 width=72 style="width:54pt">자동칸</td></tr><tr height=22 style="height:16.5pt"><td height=22 class=xl66 style="height:16.5pt">빨강칸</td><td class=xl67>흰글칸</td></tr><!--EndFragment--></table></body></html>';
const WD_HEAD='<html xmlns:v="urn:schemas-microsoft-com:vml" xmlns:o="urn:schemas-microsoft-com:office:office" xmlns:w="urn:schemas-microsoft-com:office:word" xmlns:m="http://schemas.microsoft.com/office/2004/12/omml" xmlns="http://www.w3.org/TR/REC-html40"><head><meta http-equiv=Content-Type content="text/html; charset=utf-8"><meta name=ProgId content=Word.Document><meta name=Generator content="Microsoft Word 15"><style><!--p.MsoNormal{margin:0cm;text-align:justify;text-justify:inter-ideograph;font-size:10.0pt;font-family:"맑은 고딕";} table.MsoTableGrid{border:solid windowtext 1.0pt;font-size:10.0pt;font-family:"맑은 고딕";}--></style></head><body lang=KO style="tab-interval:40.0pt;word-wrap:break-word"><!--StartFragment-->';
const WTD="border:solid windowtext 1.0pt;padding:0cm 5.4pt 0cm 5.4pt";
const WHEAD=(t,more)=>"<td width=200 valign=top style='width:150.0pt;"+WTD+more+";background:black'><p class=MsoNormal><span style='color:white;mso-color-alt:windowtext'>"+t+"<o:p></o:p></span></p></td>";
const WD_P='머리가\t머리나\r\n노랑칸\t보통칸\r\n';
const WD_H=WD_HEAD+"<table class=MsoTableGrid border=1 cellspacing=0 cellpadding=0 style='border-collapse:collapse;border:none;mso-border-alt:solid windowtext .5pt;mso-yfti-tbllook:1184;mso-padding-alt:0cm 5.4pt 0cm 5.4pt'><tr style='mso-yfti-irow:0;mso-yfti-firstrow:yes'>"+WHEAD('머리가','')+WHEAD('머리나',';border-left:none')+"</tr><tr style='mso-yfti-irow:1;mso-yfti-lastrow:yes'><td width=200 valign=top style='width:150.0pt;"+WTD+";border-top:none;background:yellow'><p class=MsoNormal><span style='color:black;mso-color-alt:windowtext'>노랑칸<o:p></o:p></span></p></td><td width=200 valign=top style='width:150.0pt;"+WTD+";border-top:none;border-left:none'><p class=MsoNormal>보통칸<span lang=EN-US><o:p></o:p></span></p></td></tr></table><p class=MsoNormal><span lang=EN-US><o:p>&nbsp;</o:p></span></p><!--EndFragment--></body></html>";
const WEB_P='웹기본\t웹둘\n웹빨강\t웹넷';
const WEB_H='<meta charset="utf-8"><style>td{color:#333;padding:6px;border:1px solid #ccc}</style><table style="border-collapse:collapse"><tbody><tr><td>웹기본</td><td>웹둘</td></tr><tr><td style="color:#C00000">웹빨강</td><td>웹넷</td></tr></tbody></table>';
"""

# ---------------------------------------------------------------- 시험 덱
SLIDE = {"id": "zw2slide", "title": "기본 글자색 슬라이드", "slides": [
    {"id": "s1", "elements": [{"id": "t1", "type": "text", "x": 40, "y": 640, "w": 200, "h": 40, "text": "첫 장", "size": 16}]},
    {"id": "s2", "elements": []}]}
P = lambda i, t, **k: {"id": i, "type": "p", **k, "runs": [{"t": t}]}  # noqa: E731
BLOCKS = [P("p01", "첫 문단"), P("p02", "본문 문단 둘"), P("p03", "끝 문단")]
SHEET = {"id": "zw2sheet", "title": "기본 글자색 시트", "kind": "sheet", "slides": [], "sheets": [{"id": "t01", "name": "S", "cells": {"A1": "가"}}]}

MAKE = r"""const put=async(id,d)=>(await fetch('/api/deck/'+id,{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)})).status;
const tp=await (await fetch('/api/deck/zzcmpage')).json();
const page={...tp,id:'zw2page',title:'기본 글자색 페이지',blocks:%s,objects:[]}; delete page.version;
const a=await put('zw2slide',%s); const b=await put('zw2page',page); const c=await put('zw2sheet',%s);
sessionStorage.clear(); localStorage.removeItem('nexa-clip'); localStorage.removeItem('nexa-clipNative');
const ok=await until(async()=>document.querySelector('#deckTabs button[data-deck="zw2slide"]'),15000);
return (a===200&&b===200&&c===200&&!!ok)||JSON.stringify({a,b,c,ok:!!ok});""" % (
    json.dumps(BLOCKS, ensure_ascii=False), json.dumps(SLIDE, ensure_ascii=False), json.dumps(SHEET, ensure_ascii=False))

# ---------------------------------------------------------------- 슬라이드(NexaClip.htmlTable → 표 객체)
SL_HELP = COMMON + r"""
const undoTo=async(ids0)=>{let k=0; while(k<4&&J(ids())!==J(ids0)){await undo();k++;} return J(ids())===J(ids0);};
const pasteWait=async(c,n,ms)=>{const ids0=ids(); const pd=await pasteEv(c,document.body); await until(()=>newEls(ids0).length>=(n||1),ms||8000); await w(600); return {pd,nw:newEls(ids0),ids0};};
const cellOf=(t,r,i)=>{const x=(((t.rows||[])[r]||{}).cells||[])[i];return x&&typeof x==='object'?x:{v:x};};
const cellsOf=(t)=>(t.rows||[]).map(r=>(r.cells||[]).map(x=>x&&typeof x==='object'?x:{v:x}));
const look=(t)=>cellsOf(t).map(r=>r.map(c=>({v:c.v,fill:c.fill,color:c.color})));
const bare=(x)=>!('fill' in x)&&!('color' in x);
const elOf=(id)=>q('#stage [data-id="'+id+'"]');
const scr=(t,txts)=>{const el=elOf(t.id); return Object.fromEntries(txts.map(s=>[s,rgbAt(el,s)]));};
"""
SL = [
    ("①s Excel 365 꼴 표(td {color:black} 요소 규칙 · .xl65 windowtext · .xl66 red · .xl67 background:black + white) → 슬라이드 2 → 표 객체 하나 · 기본칸 · 자동칸 = color · fill 없음(전에는 기본칸 #000000 으로 굳음 - a6baf88 tagRule) · 빨강칸 color #FF0000 · 흰글칸 fill #000000 + color #FFFFFF · style.color 없음 · 화면: 기본칸 = 자동칸 색 · 빨강 · 흰색 · 실행 취소",
     r"""await goS(2); await esc(); localStorage.removeItem('nexa-clip'); const {pd,nw,ids0}=await pasteWait({p:XL_P,h:XL_H},1,8000); const t=nw.find(e=>e.type==='table-obj')||{};
const a=cellOf(t,0,0), b=cellOf(t,0,1), c=cellOf(t,1,0), d=cellOf(t,1,1); const s=scr(t,['기본칸','자동칸','빨강칸','흰글칸']);
const okV=pd&&nw.length===1&&!!t.type&&a.v==='기본칸'&&bare(a)&&b.v==='자동칸'&&bare(b)&&up(c.color)==='#FF0000'&&!('fill' in c)&&up(d.fill)==='#000000'&&up(d.color)==='#FFFFFF'&&!(t.style||{}).color;
const okS=!!s['기본칸']&&s['기본칸']===s['자동칸']&&s['빨강칸']===RED&&s['흰글칸']===WHITE&&s['기본칸']!==WHITE;
const back=await undoTo(ids0); return (okV&&okS&&back)||J({pd,nw:nw.map(e=>e.type),okV,okS,style:t.style,look:look(t),scr:s,back,cx:window.__CX});"""),
    ("②s Word 표(MsoTableGrid · 머리 행 background:black + span color:white;mso-color-alt:windowtext · 노랑칸 background:yellow + span color:black;mso-color-alt:windowtext · 보통칸 색 없음) → 슬라이드 → 머리가 · 머리나 fill #000000 · color #FFFFFF(흰색 그대로 - autoText 는 검정만) · 노랑칸 fill #FFFF00 · color 없음(Word '자동') · 보통칸 color · fill 없음 · 화면: 머리 흰색 · 노랑칸 = 보통칸 색 · 실행 취소",
     r"""await goS(2); await esc(); localStorage.removeItem('nexa-clip'); const {pd,nw,ids0}=await pasteWait({p:WD_P,h:WD_H},1,8000); const t=nw.find(e=>e.type==='table-obj')||{};
const h1=cellOf(t,0,0), h2=cellOf(t,0,1), y=cellOf(t,1,0), n=cellOf(t,1,1); const s=scr(t,['머리가','머리나','노랑칸','보통칸']);
const okV=pd&&nw.length===1&&!!t.type&&h1.v==='머리가'&&[h1,h2].every(x=>up(x.fill)==='#000000'&&up(x.color)==='#FFFFFF')&&y.v==='노랑칸'&&up(y.fill)==='#FFFF00'&&!('color' in y)&&n.v==='보통칸'&&bare(n)&&!(t.style||{}).color;
const okS=s['머리가']===WHITE&&s['머리나']===WHITE&&!!s['노랑칸']&&s['노랑칸']===s['보통칸']&&s['노랑칸']!==WHITE;
const back=await undoTo(ids0); return (okV&&okS&&back)||J({pd,nw:nw.map(e=>e.type),okV,okS,style:t.style,look:look(t),scr:s,back,cp:(window.__CP||[]).length});"""),
    ("③s 웹 표(<style>td{color:#333}</style> · 웹빨강만 인라인 color:#C00000) → 슬라이드 → 웹기본 · 웹둘 · 웹넷 = color 없음(전에는 #333333 - 요소 규칙 = 문서 기본색) · 웹빨강 color #C00000 · 화면: 웹기본 = 웹둘 = 웹넷 색 · 웹빨강 rgb(192,0,0) · 실행 취소",
     r"""await goS(2); await esc(); localStorage.removeItem('nexa-clip'); const {pd,nw,ids0}=await pasteWait({p:WEB_P,h:WEB_H},1,8000); const t=nw.find(e=>e.type==='table-obj')||{};
const a=cellOf(t,0,0), b=cellOf(t,0,1), c=cellOf(t,1,0), d=cellOf(t,1,1); const s=scr(t,['웹기본','웹둘','웹빨강','웹넷']);
const okV=pd&&nw.length===1&&!!t.type&&a.v==='웹기본'&&!('color' in a)&&!('color' in b)&&!('color' in d)&&up(c.color)==='#C00000'&&!(t.style||{}).color;
const okS=!!s['웹기본']&&s['웹기본']===s['웹둘']&&s['웹기본']===s['웹넷']&&s['웹빨강']===DRED;
const back=await undoTo(ids0); return (okV&&okS&&back)||J({pd,nw:nw.map(e=>e.type),okV,okS,style:t.style,look:look(t),scr:s,back});"""),
    ("(쪽 끝) 늦춰 저장이 끝날 때까지 기다림", r"""const ok=await until(()=>!S.dirty,15000); return ok?true:'dirty 가 풀리지 않음';"""),
]

# ---------------------------------------------------------------- 페이지(NexaRich → 표 블록 · runs c)
PG_HELP = COMMON + r"""
const undoB=async(b0)=>{let k=0; while(k<6&&J(B())!==b0){await undo();k++;} return J(B())===b0;};
const runsIn=(bs)=>{const o=[]; const v=(list)=>{for(const b of list||[]){ if(b.runs) for(const r of b.runs) if(!r.img) o.push(r); if(b.rows) for(const r of b.rows) for(const c of r.cells||[]) v(c.blocks); }}; v(bs); return o;};
const newT=(b0)=>{const ids0=JSON.parse(b0).map(b=>b.id); return B().filter(b=>b.type==='table'&&!ids0.includes(b.id));};
const tlook=(t)=>(t.rows||[]).map(r=>(r.cells||[]).map(c=>({t:cellT(c),fill:c.fill,cs:runsIn(c.blocks).filter(x=>String(x.t||'').trim()).map(x=>x.c==null?null:up(x.c))})));
const noC=(x)=>!!x&&x.cs.length>0&&x.cs.every(v=>v==null);
const allC=(x,col)=>!!x&&x.cs.length>0&&x.cs.every(v=>v===col);
const scrP=(t,txts)=>{const el=q('#ed [data-id="'+t.id+'"]'); return Object.fromEntries(txts.map(s=>[s,rgbAt(el,s)]));};
const pasteT=async(c)=>{await esc(); await caretIn('p02',6); const b0=J(B()); const r=await pasteBody(c); await until(()=>newT(b0).length>=1,4000); await w(400); return {r,b0,t:newT(b0)[0]||{rows:[]}};};
"""
PG = [
    ("①p Excel 365 꼴 표(td {color:black} · .xl65 windowtext · .xl66 red · .xl67 black + white) → 페이지 본문 p02 끝 → 새 표 블록 2×2 · 기본칸 · 자동칸 글 c 없음 · 빨강칸 c #FF0000 · 흰글칸 c #FFFFFF + 칸 fill #000000 · 화면: 기본칸 = 자동칸 색 · 빨강 · 흰색 · 실행 취소",
     r"""const {r,b0,t}=await pasteT({p:XL_P,h:XL_H}); const L=tlook(t); const c=(i,j)=>(L[i]||[])[j]||null; const s=scrP(t,['기본칸','자동칸','빨강칸','흰글칸']);
const okV=J(L.map(x=>x.map(y=>y.t)))===J([['기본칸','자동칸'],['빨강칸','흰글칸']])&&noC(c(0,0))&&c(0,0).fill==null&&noC(c(0,1))&&c(0,1).fill==null&&allC(c(1,0),'#FF0000')&&c(1,0).fill==null&&allC(c(1,1),'#FFFFFF')&&up(c(1,1).fill)==='#000000';
const okS=!!s['기본칸']&&s['기본칸']===s['자동칸']&&s['빨강칸']===RED&&s['흰글칸']===WHITE;
const back=await undoB(b0); return (okV&&okS&&back)||J({r,okV,okS,L,scr:s,back});"""),
    ("②p Word 표(머리 행 검정 음영 + span white;mso-color-alt:windowtext · 노랑칸 span black;mso-color-alt:windowtext · 보통칸) → 페이지 본문 p02 끝 → 머리가 · 머리나 fill #000000 · c #FFFFFF · 노랑칸 fill #FFFF00 · c 없음 · 보통칸 fill · c 없음 · 화면: 머리 흰색 · 노랑칸 = 보통칸 색 · 실행 취소",
     r"""const {r,b0,t}=await pasteT({p:WD_P,h:WD_H}); const L=tlook(t); const c=(i,j)=>(L[i]||[])[j]||null; const s=scrP(t,['머리가','머리나','노랑칸','보통칸']);
const okV=J(L.map(x=>x.map(y=>y.t)))===J([['머리가','머리나'],['노랑칸','보통칸']])&&[c(0,0),c(0,1)].every(x=>allC(x,'#FFFFFF')&&up(x.fill)==='#000000')&&noC(c(1,0))&&up(c(1,0).fill)==='#FFFF00'&&noC(c(1,1))&&c(1,1).fill==null;
const okS=s['머리가']===WHITE&&s['머리나']===WHITE&&!!s['노랑칸']&&s['노랑칸']===s['보통칸']&&s['노랑칸']!==WHITE;
const back=await undoB(b0); return (okV&&okS&&back)||J({r,okV,okS,L,scr:s,back});"""),
    ("③p 웹 표(<style>td{color:#333}</style> · 웹빨강 인라인 #C00000) → 페이지 본문 p02 끝 → 웹기본 · 웹둘 · 웹넷 c 없음(전에는 #333333) · 웹빨강 c #C00000 · 화면: 웹기본 = 웹둘 = 웹넷 색 · 웹빨강 rgb(192,0,0) · 실행 취소",
     r"""const {r,b0,t}=await pasteT({p:WEB_P,h:WEB_H}); const L=tlook(t); const c=(i,j)=>(L[i]||[])[j]||null; const s=scrP(t,['웹기본','웹둘','웹빨강','웹넷']);
const okV=J(L.map(x=>x.map(y=>y.t)))===J([['웹기본','웹둘'],['웹빨강','웹넷']])&&noC(c(0,0))&&noC(c(0,1))&&noC(c(1,1))&&allC(c(1,0),'#C00000');
const okS=!!s['웹기본']&&s['웹기본']===s['웹둘']&&s['웹기본']===s['웹넷']&&s['웹빨강']===DRED;
const back=await undoB(b0); return (okV&&okS&&back)||J({r,okV,okS,L,scr:s,back});"""),
    ("(쪽 끝) 늦춰 저장이 끝날 때까지 기다림", r"""await until(()=>!S.dirty,8000); return true;"""),
]

# ---------------------------------------------------------------- 시트(parseHtmlTable → 칸 color · fill)
SH_HELP = COMMON + r"""
const C=(k)=>{const c=sh().cells[k];return c&&typeof c==='object'?c:{v:c};};
const snap=()=>J({c:sh().cells,m:sh().merges||null,d:(sh().drawings||[]).length});
const undoTo=async(s0)=>{let k=0;while(k<4&&snap()!==s0){await undo();k++;}return k;};
const pickC=(ks)=>Object.fromEntries(ks.map(k=>[k,C(k)]));
const gtd=(r,c)=>q('#grid td[data-r="'+r+'"][data-c="'+c+'"]');
const rgbTd=(r,c,txt)=>{const td=gtd(r,c); if(!td) return null; return rgbAt(td,txt)||getComputedStyle(td).color;};
"""
SH = [
    ("①x Excel 365 꼴 표(td {color:black} · .xl65 windowtext · .xl66 red · .xl67 black + white) → 시트 B2 → B2 기본칸 · C2 자동칸 color · fill 없음 · B3 color #FF0000 · C3 fill #000000 + color #FFFFFF · 화면: B2 = C2 색 · B3 빨강 · C3 흰색 · 실행 취소",
     r"""const s0=snap(); await focusG(1,1); const pd=await pasteEv({p:XL_P,h:XL_H},ED()); await until(()=>C('B2').v==='기본칸',5000); await w(500);
const got=pickC(['B2','C2','B3','C3']); const s={B2:rgbTd(1,1,'기본칸'),C2:rgbTd(1,2,'자동칸'),B3:rgbTd(2,1,'빨강칸'),C3:rgbTd(2,2,'흰글칸')};
const okV=C('B2').v==='기본칸'&&C('C2').v==='자동칸'&&C('B3').v==='빨강칸'&&C('C3').v==='흰글칸'&&!C('B2').color&&!C('B2').fill&&!C('C2').color&&!C('C2').fill&&up(C('B3').color)==='#FF0000'&&!C('B3').fill&&up(C('C3').fill)==='#000000'&&up(C('C3').color)==='#FFFFFF';
const okS=!!s.B2&&s.B2===s.C2&&s.B3===RED&&s.C3===WHITE;
const k=await undoTo(s0); return (okV&&okS&&snap()===s0)||J({pd,okV,okS,got,scr:s,k,cx:window.__CX});"""),
    ("②x Word 표(머리 행 검정 음영 + 칸 안 span white;mso-color-alt:windowtext · 노랑칸 span black;mso-color-alt:windowtext · 보통칸) → 시트 B6 → B6 · C6 fill #000000 + color #FFFFFF(칸 안 span 색을 읽음 - 203914f innerLook · 전에는 검정 위 기본색) · B7 fill #FFFF00 · color 없음 · C7 color · fill 없음 · 화면: B6 · C6 흰색 · B7 = C7 색 · 실행 취소",
     r"""const s0=snap(); await focusG(5,1); const pd=await pasteEv({p:WD_P,h:WD_H},ED()); await until(()=>C('B6').v==='머리가',5000); await w(500);
const got=pickC(['B6','C6','B7','C7']); const s={B6:rgbTd(5,1,'머리가'),C6:rgbTd(5,2,'머리나'),B7:rgbTd(6,1,'노랑칸'),C7:rgbTd(6,2,'보통칸')};
const okV=C('B6').v==='머리가'&&C('C6').v==='머리나'&&C('B7').v==='노랑칸'&&C('C7').v==='보통칸'&&['B6','C6'].every(k=>up(C(k).fill)==='#000000'&&up(C(k).color)==='#FFFFFF')&&up(C('B7').fill)==='#FFFF00'&&!C('B7').color&&!C('C7').color&&!C('C7').fill;
const okS=s.B6===WHITE&&s.C6===WHITE&&!!s.B7&&s.B7===s.C7&&s.B7!==WHITE;
const k=await undoTo(s0); return (okV&&okS&&snap()===s0)||J({pd,okV,okS,got,scr:s,k});"""),
    ("③x 웹 표(<style>td{color:#333}</style> · 웹빨강 인라인 #C00000) → 시트 B10 → B10 · C10 · C11 color 없음(시트는 요소 규칙을 안 읽음 - 세 읽기 같은 결과) · B11 color #C00000 · 화면: B10 = C10 = C11 색 · B11 rgb(192,0,0) · 실행 취소",
     r"""const s0=snap(); await focusG(9,1); const pd=await pasteEv({p:WEB_P,h:WEB_H},ED()); await until(()=>C('B10').v==='웹기본',5000); await w(500);
const got=pickC(['B10','C10','B11','C11']); const s={B10:rgbTd(9,1,'웹기본'),C10:rgbTd(9,2,'웹둘'),B11:rgbTd(10,1,'웹빨강'),C11:rgbTd(10,2,'웹넷')};
const okV=C('B10').v==='웹기본'&&C('C10').v==='웹둘'&&C('B11').v==='웹빨강'&&C('C11').v==='웹넷'&&!C('B10').color&&!C('C10').color&&!C('C11').color&&up(C('B11').color)==='#C00000';
const okS=!!s.B10&&s.B10===s.C10&&s.B10===s.C11&&s.B11===DRED;
const k=await undoTo(s0); return (okV&&okS&&snap()===s0)||J({pd,okV,okS,got,scr:s,k});"""),
    ("(쪽 끝) 늦춰 저장이 끝날 때까지 기다림", r"""const ok=await until(()=>!S.dirty,15000); return ok?true:'dirty 가 풀리지 않음';"""),
]

doc = {"base": "http://127.0.0.1:5667", "pages": [
    {"url": "/studio/#tbltest/1", "wait": 2500, "steps": [{"name": "기본 글자색 시험 문서 만들기(슬라이드 zw2slide · 페이지 zw2page · 시트 zw2sheet)", "js": MAKE}]},
    {"url": "/studio/#zw2slide/2", "wait": 2500, "steps": [{"name": n, "js": SPRE + SL_HELP + "\n" + js} for n, js in SL]},
    {"url": "/studio/page.html?deck=zw2page", "wait": 2500, "steps": [{"name": n, "js": PPRE + PG_HELP + "\n" + js} for n, js in PG]},
    {"url": "/studio/sheet.html?deck=zw2sheet", "wait": 2500, "steps": [{"name": n, "js": XPRE + SH_HELP + "\n" + js} for n, js in SH]},
]}
out = SC / "wintext2_test.json"
out.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
print("ok", out, sum(len(p["steps"]) for p in doc["pages"]))
