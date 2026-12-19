# 붙여넣기 HTML 의 시스템 색(windowtext · window · auto · transparent · rgba 알파) 세 화면 한 규칙(0.26.12 · PG-185 ④ · 개발 afe5478 · 937f5c0) → studio/tests/scenarios/wintext_test.json
# 공용 NexaHtmlGrid.cssColor(v, kind) - 글자: windowtext · auto · window = 기본색("" - 물려받은 색도 끊음) / 배경: windowtext = #000000 · window · auto · transparent = 채움 없음 /
# 선: windowtext · auto = #000000 · window = #FFFFFF / 알파 0.1 미만 rgba = 색 없음. 쓰는 곳 = nexa-clip htmlTable(슬라이드) · nexa-rich hex(페이지) · sheet.js toHex(시트).
# 가짜 클립보드(DataTransfer paste 이벤트) · /api/clip-paste · clip-native · clip-sheet · clip-file 은 가짜(사용자 클립보드를 건드리지 않는다). 판정 = 저장된 덱 데이터(S.deck · sh()).
# clipx_test 의 준비 · 도우미를 빌려 덱 이름만 바꾼다(mk_clipgaps 와 같은 방식).
import json
from pathlib import Path

SC = Path(__file__).resolve().parents[4] / "studio" / "tests" / "scenarios"
src = json.loads((SC / "clipx_test.json").read_text(encoding="utf-8"))
REN = [("zclippage", "zwpage"), ("zclipsheet", "zwsheet"), ("zclips", "zwslide")]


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

# 세 화면 공용 - /api/clip-paste 가짜 · 서버 PC 클립보드를 읽는 다른 길(clip-native · clip-sheet · clip-file)도 막는다 + 시험 HTML
COMMON = r"""
const tap=()=>{if(window.__CP)return;window.__CP=[];window.__CX=[];window.__RESP={ok:false,reason:'nomatch'};const f0=window.fetch.bind(window);
  const R=(j)=>new Response(JSON.stringify(j),{status:200,headers:{'Content-Type':'application/json'}});
  window.fetch=async(u,o)=>{const s=String(u);
    if(s.includes('/api/clip-paste')){let b=null;try{b=JSON.parse((o||{}).body||'null');}catch(e){} window.__CP.push(b); return R(typeof window.__RESP==='function'?window.__RESP(b):window.__RESP);}
    if(s.includes('/api/clip-native')||s.includes('/api/clip-sheet')||s.includes('/api/clip-file')){window.__CX.push(s.replace(/^.*\/api\//,''));return R({ok:false,reason:'stub'});}
    return f0(u,o);};};
tap();
const up=(v)=>String(v||'').toUpperCase();
const XL_HEAD='<html xmlns:o="urn:schemas-microsoft-com:office:office" xmlns:x="urn:schemas-microsoft-com:office:excel"><head><meta name=ProgId content=Excel.Sheet><meta name=Generator content="Microsoft Excel 15">';
const XLW_P='윈가\t윈나\r\n12\t34\r\n';
const XLW_H=XL_HEAD+'<style>td{padding-top:1px;mso-ignore:padding;color:windowtext;font-size:11.0pt;font-weight:400;font-family:"맑은 고딕", monospace;mso-number-format:General;text-align:general;vertical-align:middle;border:none;mso-background-source:auto;mso-pattern:auto;white-space:nowrap;} .xl65{mso-style-parent:style0;border:.5pt solid windowtext;}</style></head><body><table border=0 cellpadding=0 cellspacing=0 width=144><col width=72 span=2><tr height=22><td height=22 class=xl65 width=72>윈가</td><td class=xl65 width=72>윈나</td></tr><tr height=22><td height=22 class=xl65 align=right x:num>12</td><td class=xl65 align=right x:num>34</td></tr></table></body></html>';
const XLBC_H=XL_HEAD+'<style>td{color:windowtext;font-size:11.0pt;mso-number-format:General;} .xl66{border-style:solid;border-width:.5pt;border-color:windowtext;}</style></head><body><table border=0 cellpadding=0 cellspacing=0><tr><td class=xl66>색만가</td><td class=xl66>색만나</td></tr><tr><td class=xl66>색만다</td><td class=xl66>색만라</td></tr></table></body></html>';
const XLBC_P='색만가\t색만나\r\n색만다\t색만라\r\n';
const WD_HEAD='<html xmlns:v="urn:schemas-microsoft-com:vml" xmlns:o="urn:schemas-microsoft-com:office:office" xmlns:w="urn:schemas-microsoft-com:office:word"><head><meta name=ProgId content=Word.Document><meta name=Generator content="Microsoft Word 15"></head><body>';
const WDT_P='윈도글\n폰트글\n빨강오토끝\n진빨폰안';
const WDT_H=WD_HEAD+'<p class=MsoNormal><span style="color:windowtext">윈도글</span></p><p class=MsoNormal><font color=windowtext>폰트글</font></p><p class=MsoNormal><span style="color:red">빨강<span style="color:auto">오토</span>끝</span></p><p class=MsoNormal><span style="color:#C00000">진빨<font color=windowtext>폰안</font></span></p></body></html>';
const WTB_P='머리\t값\r\n아래\t창\r\n';
const WTD='border:solid windowtext 1.0pt;padding:0cm 5.4pt 0cm 5.4pt';
const WTB_H=WD_HEAD+'<table class=MsoTableGrid border=1 cellspacing=0 cellpadding=0 style="border-collapse:collapse;border:none"><tr><td width=200 valign=top style="'+WTD+';background:windowtext"><p class=MsoNormal><span style="color:white">머리</span></p></td><td width=200 valign=top style="'+WTD+';border-left:none"><p class=MsoNormal><span style="color:windowtext">값</span></p></td></tr><tr><td width=200 valign=top style="'+WTD+';border-top:none"><p class=MsoNormal>아래</p></td><td width=200 valign=top style="'+WTD+';border-top:none;border-left:none;background:window"><p class=MsoNormal><span style="color:auto">창</span></p></td></tr></table><p class=MsoNormal><o:p>&nbsp;</o:p></p></body></html>';
const WEB_P='웹가\t웹나\n웹다\t웹라';
const WEB_H='<meta charset="utf-8"><table style="border-collapse:collapse"><tbody><tr><td style="background-color:rgba(0, 0, 0, 0);padding:8px">웹가</td><td style="background-color:transparent;color:windowtext;padding:8px">웹나</td></tr><tr><td style="background-color:rgba(0,0,0,0.05);color:auto;padding:8px">웹다</td><td style="background-color:rgb(255, 238, 170);color:rgb(255, 0, 0);padding:8px">웹라</td></tr></tbody></table>';
const RGBA_P='반투명\t투명\n윈배경\t창';
const RGBA_H='<meta charset="utf-8"><table><tr><td style="background-color:rgba(255, 0, 0, 0.5)">반투명</td><td style="background-color:rgba(0, 0, 0, 0)">투명</td></tr><tr><td style="background:windowtext;color:white">윈배경</td><td style="color:windowtext;background:window">창</td></tr></table>';
"""

# ---------------------------------------------------------------- 시험 덱
SLIDE = {"id": "zwslide", "title": "시스템 색 슬라이드", "slides": [
    {"id": "s1", "elements": [{"id": "t1", "type": "text", "x": 40, "y": 640, "w": 200, "h": 40, "text": "첫 장", "size": 16}]},
    {"id": "s2", "elements": []}]}
P = lambda i, t, **k: {"id": i, "type": "p", **k, "runs": [{"t": t}]}  # noqa: E731
C = lambda i, t: {"id": i, "blocks": [P("q" + i, t)]}  # noqa: E731
BLOCKS = [P("p01", "첫 문단"), P("p02", "본문 문단 둘"),
          {"id": "tw", "type": "table", "cols": [50, 50], "rows": [{"id": "wr1", "cells": [C("c11", "갑"), C("c12", "을")]}, {"id": "wr2", "cells": [C("c21", "병"), C("c22", "정")]}]},
          P("p03", "끝 문단")]
SHEET = {"id": "zwsheet", "title": "시스템 색 시트", "kind": "sheet", "slides": [], "sheets": [{"id": "t01", "name": "S", "cells": {"A1": "가"},
    "drawings": [{"type": "shape", "id": "SH", "shape": "rect", "at": "H2", "w": 120, "h": 50, "fill": "#FFEEAA", "line": {"c": "#333333", "w": 1}, "text": "시트 도형"}]}]}

MAKE = r"""const put=async(id,d)=>(await fetch('/api/deck/'+id,{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)})).status;
const tp=await (await fetch('/api/deck/zzcmpage')).json();
const page={...tp,id:'zwpage',title:'시스템 색 페이지',blocks:%s,objects:[]}; delete page.version;
const a=await put('zwslide',%s); const b=await put('zwpage',page); const c=await put('zwsheet',%s);
sessionStorage.clear(); localStorage.removeItem('nexa-clip'); localStorage.removeItem('nexa-clipNative');
const ok=await until(async()=>document.querySelector('#deckTabs button[data-deck="zwslide"]'),15000);
return (a===200&&b===200&&c===200&&!!ok)||JSON.stringify({a,b,c,ok:!!ok});""" % (
    json.dumps(BLOCKS, ensure_ascii=False), json.dumps(SLIDE, ensure_ascii=False), json.dumps(SHEET, ensure_ascii=False))

# ---------------------------------------------------------------- 슬라이드
SL_HELP = COMMON + r"""
const undoTo=async(ids0)=>{let k=0; while(k<4&&J(ids())!==J(ids0)){await undo();k++;} return J(ids())===J(ids0);};
const pasteWait=async(c,n,ms)=>{const ids0=ids(); const pd=await pasteEv(c,document.body); await until(()=>newEls(ids0).length>=(n||1),ms||8000); await w(600); return {pd,nw:newEls(ids0),ids0};};
const cellOf=(t,r,i)=>{const x=(((t.rows||[])[r]||{}).cells||[])[i];return x&&typeof x==='object'?x:{v:x};};
const cellsOf=(t)=>(t.rows||[]).map(r=>(r.cells||[]).map(x=>x&&typeof x==='object'?x:{v:x}));
const look=(t)=>cellsOf(t).map(r=>r.map(c=>({v:c.v,fill:c.fill,color:c.color})));
const noColor=(t)=>cellsOf(t).flat().every(c=>!('color' in c)&&!('fill' in c));
"""
SL = [
    ("①s Excel 꼴 표(.xl65 = .5pt solid windowtext · td 규칙 color:windowtext · mso) → 슬라이드 2 → 표 객체 하나 · style.rule #000000(선 검정) · borders 없음(또는 모두 #000000) · 칸 color · fill 없음(기본색) · 값 윈가 … 34 · 실행 취소",
     r"""await goS(2); await esc(); localStorage.removeItem('nexa-clip'); const {pd,nw,ids0}=await pasteWait({p:XLW_P,h:XLW_H},1,8000); const t=nw.find(e=>e.type==='table-obj')||{};
const bs=t.borders||[]; const vals=cellsOf(t).map(r=>r.map(c=>c.v));
const ok=pd&&nw.length===1&&!!t.type&&up((t.style||{}).rule)==='#000000'&&bs.every(b=>up(b[3])==='#000000')&&noColor(t)&&J(vals)===J([['윈가','윈나'],['12','34']]);
const back=await undoTo(ids0); return (ok&&back)||J({pd,nw:nw.map(e=>e.type),style:t.style,borders:t.borders,look:look(t),back,cx:window.__CX});"""),
    ("①s' Excel 꼴 표 - 칸에 border-style · border-width · border-color:windowtext 만(border 줄임 없음) → 표 객체 style.rule #000000(전에는 rule 이 비어 기본 선) · 칸 color 없음 · 실행 취소",
     r"""await goS(2); await esc(); localStorage.removeItem('nexa-clip'); const {pd,nw,ids0}=await pasteWait({p:XLBC_P,h:XLBC_H},1,8000); const t=nw.find(e=>e.type==='table-obj')||{};
const ok=pd&&!!t.type&&up((t.style||{}).rule)==='#000000'&&(t.borders||[]).every(b=>up(b[3])==='#000000')&&noColor(t);
const back=await undoTo(ids0); return (ok&&back)||J({pd,nw:nw.map(e=>e.type),style:t.style,borders:t.borders,look:look(t),back});"""),
    ("③s 웹 표(웹가 background-color:rgba(0,0,0,0) · 웹나 transparent + color:windowtext · 웹다 rgba 알파 0.05 + color:auto · 웹라 대조 rgb(255,238,170) + rgb(255,0,0)) → 슬라이드 → 웹가 · 웹나 · 웹다 = fill · color 없음(검정 칸 · 검정 글 아님) · 웹라 = fill #FFEEAA · color #FF0000 · 실행 취소",
     r"""await goS(2); await esc(); localStorage.removeItem('nexa-clip'); const {pd,nw,ids0}=await pasteWait({p:WEB_P,h:WEB_H},1,8000); const t=nw.find(e=>e.type==='table-obj')||{};
const a=cellOf(t,0,0), b=cellOf(t,0,1), c=cellOf(t,1,0), d=cellOf(t,1,1); const bare=(x)=>!('fill' in x)&&!('color' in x);
const ok=pd&&nw.length===1&&!!t.type&&a.v==='웹가'&&bare(a)&&bare(b)&&bare(c)&&up(d.fill)==='#FFEEAA'&&up(d.color)==='#FF0000';
const back=await undoTo(ids0); return (ok&&back)||J({pd,nw:nw.map(e=>e.type),look:look(t),back});"""),
    ("④s Word 표(머리 = background:windowtext + 흰 글 · 값 = color:windowtext · 창 = background:window + color:auto · 선 solid windowtext 1pt) → 슬라이드 → 표 객체 · 머리 fill #000000 · color #FFFFFF · 값 · 아래 · 창 = fill · color 없음 · 선 검정(rule · borders 모두 #000000) · 실행 취소",
     r"""await goS(2); await esc(); localStorage.removeItem('nexa-clip'); const {pd,nw,ids0}=await pasteWait({p:WTB_P,h:WTB_H},1,8000); const t=nw.find(e=>e.type==='table-obj')||{};
const h=cellOf(t,0,0), v=cellOf(t,0,1), a=cellOf(t,1,0), win=cellOf(t,1,1); const bare=(x)=>!('fill' in x)&&!('color' in x);
const ok=pd&&!!t.type&&h.v==='머리'&&up(h.fill)==='#000000'&&up(h.color)==='#FFFFFF'&&bare(v)&&bare(a)&&bare(win)&&(!(t.style||{}).rule||up(t.style.rule)==='#000000')&&(t.borders||[]).every(b=>up(b[3])==='#000000');
const back=await undoTo(ids0); return (ok&&back)||J({pd,nw:nw.map(e=>e.type),style:t.style,borders:t.borders,look:look(t),back,cp:(window.__CP||[]).length});"""),
    ("(쪽 끝) 늦춰 저장이 끝날 때까지 기다림", r"""const ok=await until(()=>!S.dirty,15000); return ok?true:'dirty 가 풀리지 않음';"""),
]

# ---------------------------------------------------------------- 페이지
PG_HELP = COMMON + r"""
const undoB=async(b0)=>{let k=0; while(k<6&&J(B())!==b0){await undo();k++;} return J(B())===b0;};
const T=(id)=>B().find(b=>b.id===id); const cl=(tid,cid)=>(T(tid)||{rows:[]}).rows.flatMap(r=>r.cells).find(c=>c.id===cid)||{};
const cellCaret=async(cid,end)=>{const td=q('#ed [data-id="'+cid+'"]');const host=(td&&td.querySelector('.pg-cell'))||td;if(!host)return null;host.focus();const pp=host.querySelector('[data-id]')||host;const rg=document.createRange();rg.selectNodeContents(pp);rg.collapse(!end);getSelection().removeAllRanges();getSelection().addRange(rg);document.dispatchEvent(new Event('selectionchange'));await w(300);return host;};
const cellPaste=async(cid,c)=>{await esc(); const host=await cellCaret(cid); if(!host) return null; const r=await pasteBody(c); await w(500); return r;};
const runsIn=(bs)=>{const o=[]; const v=(list)=>{for(const b of list||[]){ if(b.runs) for(const r of b.runs) if(!r.img) o.push(r); if(b.rows) for(const r of b.rows) for(const c of r.cells||[]) v(c.blocks); }}; v(bs); return o;};
const runOf=(bs,s)=>runsIn(bs).find(r=>String(r.t||'').includes(s))||null;
const cOf=(bs,s)=>{const r=runOf(bs,s); return r?(r.c==null?'':up(r.c)):'없음';};
const wordOk=(bs)=>({win:cOf(bs,'윈도글'),font:cOf(bs,'폰트글'),red:cOf(bs,'빨강'),auto:cOf(bs,'오토'),end:cOf(bs,'끝'),dark:cOf(bs,'진빨'),fin:cOf(bs,'폰안')});
const WORD_WANT=J({win:'',font:'',red:'#FF0000',auto:'',end:'#FF0000',dark:'#C00000',fin:''});
const newT=(b0)=>{const ids0=JSON.parse(b0).map(b=>b.id); return B().filter(b=>b.type==='table'&&!ids0.includes(b.id));};
const tlook=(t)=>(t.rows||[]).map(r=>(r.cells||[]).map(c=>({t:cellT(c),fill:c.fill,border:c.border,cs:runsIn(c.blocks).map(x=>x.c||null)})));
"""
PG = [
    ("②p Word 꼴 글(span color:windowtext · <font color=windowtext> · 빨강 span 안 color:auto · #C00000 span 안 <font color=windowtext>) → 페이지 본문 p02 끝 → 저장 runs: 윈도글 · 폰트글 · 오토 · 폰안 = c 없음(기본색 · 안쪽은 바깥 색을 끊음) · 빨강 · 끝 = #FF0000 · 진빨 = #C00000 · /api/clip-paste 0번 · 실행 취소",
     r"""await esc(); await caretIn('p02',6); const b0=J(B()); window.__CP.length=0; const r=await pasteBody({p:WDT_P,h:WDT_H}); await until(()=>!!runOf(B(),'폰안'),4000); await w(300);
const got=wordOk(B()); const ok=got&&J(got)===WORD_WANT&&(window.__CP||[]).length===0; const back=await undoB(b0);
return (ok&&back)||J({r,got,want:JSON.parse(WORD_WANT),runs:runsIn(B()).filter(x=>/윈도|폰|빨강|오토|끝|진빨/.test(x.t||'')),back});"""),
    ("②c 같은 Word 꼴 글 → 페이지 표 tw 칸 c11 → 칸 c11 의 runs 가 위와 같음(윈도글 · 폰트글 · 오토 · 폰안 c 없음 · 빨강 · 끝 #FF0000 · 진빨 #C00000) · 실행 취소",
     r"""const b0=J(B()); const r=await cellPaste('c11',{p:WDT_P,h:WDT_H}); if(!r) return 'c11 칸을 못 찾음'; await until(()=>!!runOf(cl('tw','c11').blocks,'폰안'),4000); await w(300);
const got=wordOk(cl('tw','c11').blocks); const ok=J(got)===WORD_WANT; const back=await undoB(b0);
return (ok&&back)||J({r,got,want:JSON.parse(WORD_WANT),c11:cl('tw','c11'),back});"""),
    ("④p Word 표(머리 background:windowtext + 흰 글 · 값 color:windowtext · 창 background:window + color:auto) → 페이지 본문 p02 끝 → 새 표 블록 · 머리 칸 fill #000000 · 글 c #FFFFFF · 값 · 아래 · 창 = fill 없음 · 글 c 없음 · 표 선 있음(border≠none) · 실행 취소",
     r"""await esc(); await caretIn('p02',6); const b0=J(B()); const r=await pasteBody({p:WTB_P,h:WTB_H}); await until(()=>newT(b0).length>=1,4000); await w(300);
const t=newT(b0)[0]||{rows:[]}; const L=tlook(t); const c=(i,j)=>(L[i]||[])[j]||{};
const ok=L.length===2&&c(0,0).t==='머리'&&up(c(0,0).fill)==='#000000'&&J(c(0,0).cs)===J(['#FFFFFF'])&&c(0,1).fill==null&&c(0,1).cs.every(x=>x==null)&&c(1,0).fill==null&&c(1,0).cs.every(x=>x==null)&&c(1,1).t==='창'&&c(1,1).fill==null&&c(1,1).cs.every(x=>x==null)&&t.border!=='none';
const back=await undoB(b0); return (ok&&back)||J({r,L,border:t.border,back});"""),
    ("④c 같은 Word 표 → 페이지 표 tw 칸 c11 (칸 격자 붙여넣기 · 칸 서식) → c11 fill #000000 · 글 c #FFFFFF · c12 '값' c 없음 · c22 '창' fill 없음 · c 없음 · 실행 취소",
     r"""const b0=J(B()); const r=await cellPaste('c11',{p:WTB_P,h:WTB_H}); if(!r) return 'c11 칸을 못 찾음'; await until(()=>cellT(cl('tw','c11'))==='머리',4000); await w(300);
const L=tlook(T('tw')); const c=(i,j)=>(L[i]||[])[j]||{};
const ok=c(0,0).t==='머리'&&up(c(0,0).fill)==='#000000'&&J(c(0,0).cs)===J(['#FFFFFF'])&&c(0,1).t==='값'&&c(0,1).fill==null&&c(0,1).cs.every(x=>x==null)&&c(1,1).t==='창'&&c(1,1).fill==null&&c(1,1).cs.every(x=>x==null);
const back=await undoB(b0); return (ok&&back)||J({r,L,back,toast:toastT()});"""),
    ("①p Excel 꼴 표(.5pt solid windowtext · td 규칙 color:windowtext) → 페이지 본문 p02 끝 → 새 표 블록 2×2(윈가 윈나 / 12 34) · 글 c 없음(기본색) · 칸 fill 없음 · 표 선 있음(border≠none) · 실행 취소",
     r"""await esc(); await caretIn('p02',6); const b0=J(B()); const r=await pasteBody({p:XLW_P,h:XLW_H}); await until(()=>newT(b0).length>=1,4000); await w(300);
const t=newT(b0)[0]||{rows:[]}; const L=tlook(t);
const ok=J(L.map(x=>x.map(c=>c.t)))===J([['윈가','윈나'],['12','34']])&&L.flat().every(c=>c.fill==null&&c.cs.every(x=>x==null))&&t.border!=='none';
const back=await undoB(b0); return (ok&&back)||J({r,L,border:t.border,back});"""),
    ("(쪽 끝) 늦춰 저장이 끝날 때까지 기다림", r"""await until(()=>!S.dirty,8000); return true;"""),
]

# ---------------------------------------------------------------- 시트
SH_HELP = COMMON + r"""
const C=(k)=>{const c=sh().cells[k];return c&&typeof c==='object'?c:{v:c};};
const snap=()=>J({c:sh().cells,m:sh().merges||null,d:(sh().drawings||[]).length});
const undoTo=async(s0)=>{let k=0;while(k<4&&snap()!==s0){await undo();k++;}return k;};
const pick4=(ks)=>Object.fromEntries(ks.map(k=>[k,C(k)]));
"""
SH = [
    ("①x Excel 꼴 표(.5pt solid windowtext · td 규칙 color:windowtext) → 시트 B2 → B2:C3 값(윈가 윈나 12 34) · 네 칸 bd = '#000000'(가는 검정 실선 - 시트 기본 옅은 선 아님) · color 없음(기본색) · fill 없음 · 실행 취소",
     r"""const s0=snap(); await focusG(1,1); const pd=await pasteEv({p:XLW_P,h:XLW_H},ED()); await until(()=>C('B2').v==='윈가',5000); await w(400);
const ks=['B2','C2','B3','C3'], got=pick4(ks);
const ok=C('B2').v==='윈가'&&C('C2').v==='윈나'&&String(C('B3').v)==='12'&&String(C('C3').v)==='34'&&ks.every(k=>up(J(C(k).bd||null)).includes('#000000')&&!/#(?!000000)[0-9A-F]{6}/.test(up(J(C(k).bd||null)))&&!C(k).color&&!C(k).fill);
const k=await undoTo(s0); return (ok&&snap()===s0)||J({pd,got,k,cx:window.__CX});"""),
    ("③x 웹 표(반투명 = background-color:rgba(255,0,0,0.5) · 투명 = rgba(0,0,0,0) · 윈배경 = background:windowtext + 흰 글 · 창 = color:windowtext + background:window) → 시트 B6 → B6 fill #FF0000(전에는 rgba 를 못 읽음) · C6 fill 없음 · B7 fill #000000 · color #FFFFFF · C7 fill · color 없음 · 실행 취소",
     r"""const s0=snap(); await focusG(5,1); const pd=await pasteEv({p:RGBA_P,h:RGBA_H},ED()); await until(()=>C('B6').v==='반투명',5000); await w(400);
const got=pick4(['B6','C6','B7','C7']);
const ok=C('B6').v==='반투명'&&up(C('B6').fill)==='#FF0000'&&C('C6').v==='투명'&&!C('C6').fill&&C('B7').v==='윈배경'&&up(C('B7').fill)==='#000000'&&up(C('B7').color)==='#FFFFFF'&&C('C7').v==='창'&&!C('C7').fill&&!C('C7').color;
const k=await undoTo(s0); return (ok&&snap()===s0)||J({pd,got,k});"""),
    ("④x Word 표(머리 background:windowtext · 창 background:window) → 시트 B10 → B10 fill #000000 · C10 · B11 · C11 fill 없음 · color 없음(C10 은 color:windowtext) · 실행 취소",
     r"""const s0=snap(); await focusG(9,1); const pd=await pasteEv({p:WTB_P,h:WTB_H},ED()); await until(()=>C('B10').v==='머리',5000); await w(400);
const got=pick4(['B10','C10','B11','C11']);
const ok=C('B10').v==='머리'&&up(C('B10').fill)==='#000000'&&['C10','B11','C11'].every(k=>!C(k).fill&&!C(k).color)&&C('C11').v==='창';
const k=await undoTo(s0); return (ok&&snap()===s0)||J({pd,got,k});"""),
    ("(쪽 끝) 늦춰 저장이 끝날 때까지 기다림", r"""const ok=await until(()=>!S.dirty,15000); return ok?true:'dirty 가 풀리지 않음';"""),
]

doc = {"base": "http://127.0.0.1:5667", "pages": [
    {"url": "/studio/#tbltest/1", "wait": 2500, "steps": [{"name": "시스템 색 시험 문서 만들기(슬라이드 zwslide · 페이지 zwpage · 시트 zwsheet)", "js": MAKE}]},
    {"url": "/studio/#zwslide/2", "wait": 2500, "steps": [{"name": n, "js": SPRE + SL_HELP + "\n" + js} for n, js in SL]},
    {"url": "/studio/page.html?deck=zwpage", "wait": 2500, "steps": [{"name": n, "js": PPRE + PG_HELP + "\n" + js} for n, js in PG]},
    {"url": "/studio/sheet.html?deck=zwsheet", "wait": 2500, "steps": [{"name": n, "js": XPRE + SH_HELP + "\n" + js} for n, js in SH]},
]}
out = SC / "wintext_test.json"
out.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
print("ok", out, sum(len(p["steps"]) for p in doc["pages"]))
