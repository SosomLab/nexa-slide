# t2gaps_ui_test.json 만들기 - 클립보드 점검 문서(clipboard-coverage.md) T2 '구현은 있는데 시험 없음' 길을 헤드리스로 판정한다.
# 본보기 = mk_clip220.py · mk_clipgaps.py - clipx_test 의 준비 · 도우미를 빌려 덱 이름만 바꾼다. 서버 PC 클립보드를 읽는 길(/api/clip-*)은 모두 가짜 응답(nomatch · stub).
# 대상(번호 = 단계 이름 앞 T2-n):
#   1 시트 칸 범위(굵게 · 채움 · 병합 · 숫자 형식 2×3) → 슬라이드 = 표 객체 · 실행 취소
#   2 시트 칸 범위 → 페이지 본문 = 표 블록(칸 글 · colspan · 굵게 · 채움)
#   3 시트 개체(도형 · 그림) → 페이지 = 개체(종류 · 크기 비 · 글 · 채움)
#   4 Word HTML(문단 + 표 + 문단 · mso 꼴 · 머리 굵게) → 시트 = 문단 · 표 · 문단 위에서 아래로(0.25.222 PG-179 - 전에는 표 밖 문단이 사라짐 ⚠)
#   5 Word 표 HTML(병합 · 채움) → 슬라이드 = 표 객체 서식째
#   6 페이지 표 칸 범위 복사 → 같은 본문 다른 자리 = 새 표 블록(칸 글 · 서식)
#   7 다른 창 시트 → 시트(수식 범위 · 새로 연 창이라 S.clip 없음 · /api/clip-sheet nomatch = 다른 기기 흉내) = 값 + 알림
#   8 그림 → 글 상자 안(슬라이드 글 편집 중 = 알림 한 줄(0.25.222 PG-180) · 페이지 글 상자 안 = 글자처럼 놓인 그림)
# 단계 이름에 '(info)' 가 붙은 것 = 판정 없이 값을 덤프한다(dump)
import json
from pathlib import Path

SC = Path(__file__).resolve().parents[4] / "studio" / "tests" / "scenarios"
src = json.loads((SC / "clipx_test.json").read_text(encoding="utf-8"))
REN = [("zclippage", "zt2page"), ("zclipsheet", "zt2sheet"), ("zclips", "zt2slide")]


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

# 세 화면 공용 - /api/clip-* 가짜(부른 본문 기록 window.__T) · Word 꼴 HTML
COMMON = r"""
const tap=()=>{if(window.__T)return;window.__T={};window.__R={'/api/clip-paste':{ok:false,reason:'nomatch'},'/api/clip-sheet':{ok:false,reason:'nomatch'},'/api/clip-native':{ok:false,reason:'stub'},'/api/clip-xls':{ok:false,reason:'stub'},'/api/clip-file':{ok:false,reason:'nomatch'},'/api/clip-png':{ok:false,reason:'stub'}};
  const f0=window.fetch.bind(window);
  window.fetch=async(u,o)=>{const s=String(u&&u.url||u); const k=Object.keys(window.__R).find(x=>s.includes(x)); if(!k) return f0(u,o);
    let b=null;try{b=JSON.parse((o||{}).body||'null');}catch(e){} (window.__T[k]=window.__T[k]||[]).push(b);
    return new Response(JSON.stringify(window.__R[k]||{}),{status:200,headers:{'Content-Type':'application/json'}});};};
tap();
const nT=(k)=>(window.__T[k]||[]).length;
const up=(v)=>String(v||'').toUpperCase();
const pngFile=async()=>new File([await mkPng(40,30)],'clip.png',{type:'image/png'});
const NEWPIC=/^assets\/images\/.+\.png$/;
const WD_HEAD='<html xmlns:v="urn:schemas-microsoft-com:vml" xmlns:o="urn:schemas-microsoft-com:office:office" xmlns:w="urn:schemas-microsoft-com:office:word"><head><meta name=ProgId content=Word.Document><meta name=Generator content="Microsoft Word 15"></head><body lang=KO>';
const WTD=(inner,o)=>`<td width=${(o&&o.w)||200} ${o&&o.cs?'colspan='+o.cs+' ':''}valign=top style='width:${((o&&o.w)||200)*0.75}pt;border:solid windowtext 1.0pt;${o&&o.bg?'background:'+o.bg+';':''}padding:0cm 5.4pt 0cm 5.4pt'><p class=MsoNormal>${inner}</p></td>`;
const WB=(t)=>`<b style='mso-bidi-font-weight:normal'><span lang=EN-US>${t}</span></b>`;
const WTABLE=(rows)=>`<table class=MsoTableGrid border=1 cellspacing=0 cellpadding=0 style='border-collapse:collapse;border:none;mso-border-alt:solid windowtext .5pt'>${rows.map(r=>'<tr>'+r.join('')+'</tr>').join('')}</table>`;
"""

# ---------------------------------------------------------------- 시험 문서
IMG = "assets/images/t.png"
SLIDE = {"id": "zt2slide", "title": "T2 슬라이드", "slides": [
    {"id": "s1", "elements": [{"id": "tx1", "type": "text", "x": 100, "y": 600, "w": 400, "h": 60, "text": "편집할 글", "size": 20}]}]}
P = lambda i, t: {"id": i, "type": "p", "runs": [{"t": t}]}  # noqa: E731
TQ = {"id": "tq", "type": "table", "cols": [50, 50], "rows": [
    {"id": "qr1", "cells": [{"id": "c11", "colspan": 2, "fill": "#FFEEAA", "blocks": [{"id": "qc11", "type": "p", "runs": [{"t": "표머리", "b": True}]}]}]},
    {"id": "qr2", "cells": [{"id": "c21", "blocks": [P("qc21", "갑")]}, {"id": "c22", "blocks": [P("qc22", "을")]}]}]}
BLOCKS = [P("p01", "첫 문단"), P("p02", "둘째 문단"), TQ, P("p03", "셋째 문단 - 칸 범위를 붙일 곳"), P("p04", "끝 문단")]
OBJS = [{"id": "PB", "type": "shape", "shape": "rect", "anchor": "p01", "rel": "page", "x": 30, "y": 150, "w": 60, "h": 20, "line": None,
         "blocks": [{"id": "pb1", "type": "p", "runs": [{"t": "글상자"}]}]}]
DRAW = [{"type": "shape", "id": "SH", "shape": "rect", "at": "H2", "w": 120, "h": 50, "fill": "#FFEEAA", "line": {"c": "#333333", "w": 1}, "text": "시트 도형"},
        {"type": "image", "id": "img", "src": IMG, "at": "H8", "w": 80, "h": 40}]
SHEET = {"id": "zt2sheet", "title": "T2 시트", "kind": "sheet", "slides": [], "sheets": [{"id": "t01", "name": "S", "cells": {
    "A1": {"v": "제목", "b": True, "fill": "#FFEEAA"}, "B1": {"v": "합침", "b": True}, "A2": "값", "B2": {"v": 1234.5, "fmt": "#,##0.00"}, "C2": {"v": 0.25, "fmt": "0%"},
    "E1": 10, "E2": 20, "E3": {"f": "=E1+E2"}, "E4": {"f": "=SUM(E1:E3)"}},
    "merges": ["B1:C1"], "drawings": DRAW}]}
SHEETB = {"id": "zt2sheetb", "title": "T2 다른 창 시트", "kind": "sheet", "slides": [], "sheets": [{"id": "t01", "name": "S", "cells": {"A1": "가"},
          "drawings": [{"type": "shape", "id": "SH", "shape": "rect", "at": "M2", "w": 80, "h": 40, "fill": "#DDEEFF", "text": "B"}]}]}

MAKE = r"""const put=async(id,d)=>(await fetch('/api/deck/'+id,{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)})).status;
const tp=await (await fetch('/api/deck/zzcmpage')).json();
const page={...tp,id:'zt2page',title:'T2 페이지',blocks:%s,objects:%s}; delete page.version;
const a=await put('zt2slide',%s); const b=await put('zt2page',page); const c=await put('zt2sheet',%s); const d=await put('zt2sheetb',%s);
sessionStorage.clear(); localStorage.removeItem('nexa-clip'); localStorage.removeItem('nexa-clipNative');
localStorage.setItem('nexa-clipPng','0');  // 복사 때 PNG 를 건너뛴다(마지막 단계가 지운다)
const ok=await until(async()=>document.querySelector('#deckTabs button[data-deck="zt2slide"]'),15000);
return (a===200&&b===200&&c===200&&d===200&&!!ok)||JSON.stringify({a,b,c,d,ok:!!ok});""" % (
    json.dumps(BLOCKS, ensure_ascii=False), json.dumps(OBJS, ensure_ascii=False),
    json.dumps(SLIDE, ensure_ascii=False), json.dumps(SHEET, ensure_ascii=False), json.dumps(SHEETB, ensure_ascii=False))

# ---------------------------------------------------------------- 시트(원본) - 복사 준비 · T2-4 Word → 시트
SH_HELP = COMMON + r"""
const downD=async(id)=>{const el=de(id); if(!el) return false; const r=el.getBoundingClientRect(); await down(el,{clientX:r.left+r.width/2,clientY:r.top+r.height/2}); return true;};
const co=(k)=>{const c=sh().cells[k];return c&&typeof c==='object'?c:{v:c};};
const copyRange=async(g)=>{await focusG(g.r1,g.c1); X.selectRange(g); ED().focus(); await w(150); return await copyEv('copy',ED());};
const WMIX={p:'머리 문단입니다\r\n항목\t값\r\n사과\t3\r\n꼬리 문단\r\n',h:WD_HEAD+'<p class=MsoNormal>머리 문단입니다</p>'+WTABLE([[WTD(WB('항목'),{bg:'#FFEEAA'}),WTD(WB('값'))],[WTD('사과'),WTD('3')]])+'<p class=MsoNormal>꼬리 문단</p></body></html>'};
const colB=(r0,r1,cols)=>{const o={};for(let r=r0;r<=r1;r++)for(const c of cols){const k=c+r,v=sh().cells[k];if(v!=null)o[k]=v;}return o;};
"""
SH1 = [
    ("(준비) 시트 원본 복사 - 칸 범위 A1:C2(굵게 · 채움 · 병합 B1:C1 · 숫자 형식 #,##0.00 · 0%) → 보관 RNG / 수식 범위 E1:E4(E3 =E1+E2 · E4 =SUM) → 보관 FX / 도형 SH → DSH / 그림 img → DIMG",
     r"""const a=await copyRange({r1:0,c1:0,r2:1,c2:2}); keep('RNG',a);
const b=await copyRange({r1:0,c1:4,r2:3,c2:4}); keep('FX',b);
await focusG(0,0); await downD('SH'); const c=await copyEv('copy',ED()); keep('DSH',c); const rs=LSC()||{}; await focusG(0,0);
await downD('img'); const d=await copyEv('copy',ED()); keep('DIMG',d); const ri=LSC()||{}; await focusG(0,0);
const pl=(x)=>x.p.replace(/\r\n/g,'\n').replace(/\n$/,'');
const ok=a.pd&&pl(a)==='제목\t합침\t\n값\t1,234.50\t25%'&&/<table[^>]*data-nexa-clip=/.test(a.h)&&/colspan="2"/.test(a.h)&&b.pd&&pl(b)==='10\n20\n30\n60'&&/x:fmla/.test(b.h)
  &&rs.kind==='sheet'&&J((rs.portable||[]).map(x=>x.kind))===J(['shape'])&&ri.kind==='sheet'&&J((ri.portable||[]).map(x=>x.kind))===J(['image']);
return ok||J({a:{pd:a.pd,p:a.p,h:a.h.slice(0,600)},b:{pd:b.pd,p:b.p,fmla:/x:fmla/.test(b.h)},rs:{kind:rs.kind,portable:rs.portable},ri:{kind:ri.kind,portable:ri.portable}});"""),
    ("T2-4 Word 꼴 HTML(머리 문단 + 2×2 표 · MsoTableGrid · 머리 칸 <b style=mso-bidi-font-weight:normal> · 머리 첫 칸 채움 #FFEEAA + 꼬리 문단)을 B10 에 Ctrl+V(0.25.222 PG-179 - 표 밖 문단도 위에서 아래로) → B10 '머리 문단입니다' · B11 '항목' 굵게 · 채움 #FFEEAA · C11 '값' 굵게 · B12 '사과' 굵게 아님 · C12 = 3(숫자) · B13 '꼬리 문단' · 고른 범위 B10:C13 · /api/clip-paste 0번 · 실행 취소 한 번에 제자리",
     r"""await focusG(9,1); const before=J(sh().cells); const cp0=nT('/api/clip-paste'); const pd=await pasteEv(WMIX,ED()); await w(400);
const b10=co('B10'),b11=co('B11'),c11=co('C11'),b12=co('B12'),c12=co('C12'),b13=co('B13'); const g=S.sel;
const ok=pd&&b10.v==='머리 문단입니다'&&!b10.b&&b11.v==='항목'&&b11.b===true&&up(b11.fill)==='#FFEEAA'&&c11.v==='값'&&c11.b===true&&b12.v==='사과'&&!b12.b&&c12.v===3&&b13.v==='꼬리 문단'
  &&g.r1===9&&g.c1===1&&g.r2===12&&g.c2===2&&nT('/api/clip-paste')===cp0;
await undo(); const back=J(sh().cells)===before;
return (ok&&back)||J({pd,b10,b11,c11,b12,c12,b13,sel:g,cp:nT('/api/clip-paste')-cp0,back,all:colB(8,14,['A','B','C','D'])});"""),
    ("(쪽 끝) 늦춰 저장이 끝날 때까지 기다림", r"""await until(()=>!S.dirty,8000); return true;"""),
]

# ---------------------------------------------------------------- 슬라이드 - T2-1 · T2-5 · T2-8a
SL_HELP = COMMON + r"""
const pasteWait=async(c,n,ms)=>{const ids0=ids(); const pd=await pasteEv(c,document.body); await until(()=>newEls(ids0).length>=(n||1),ms||8000); await w(600); return {pd,nw:newEls(ids0),ids0};};
const cvv=(x)=>x&&typeof x==='object'?x.v:x; const gridOf=(t)=>(t.rows||[]).map(r=>(r.cells||r).map(cvv));
const cellOf=(t,r,i)=>{const x=(((t.rows||[])[r]||{}).cells||[])[i];return x&&typeof x==='object'?x:{v:x};};
"""
SL = [
    ("T2-1 시트 칸 범위(RNG) → 슬라이드 Ctrl+V → 표 객체 하나 · 칸 글 [[제목,합침,''],[값,1,234.50,25%]](숫자 형식 = 보이는 글) · (0,0) 굵게 · 채움 #FFEEAA · (0,1) span [1,2] 굵게 · 알림 '표를 붙였습니다(2행 × 3열)' · /api/clip-paste 0번 · 실행 취소 한 번에 제자리",
     r"""await goS(1); await esc(); const c=load('RNG'); if(!c) return 'no RNG'; const cp0=nT('/api/clip-paste');
const {pd,nw,ids0}=await pasteWait(c,1); const t=nw[0]||{}; const tst=toastT(); const g=gridOf(t), a=cellOf(t,0,0), b=cellOf(t,0,1);
const ok=pd&&nw.length===1&&t.type==='table-obj'&&J(g)===J([['제목','합침',''],['값','1,234.50','25%']])&&a.bold===true&&up(a.fill)==='#FFEEAA'&&J(b.span)===J([1,2])&&b.bold===true&&/^표를 붙였습니다\(2행 × 3열\)/.test(tst)&&nT('/api/clip-paste')===cp0;
await undo(); const back=J(ids())===J(ids0);
return (ok&&back)||J({pd,n:nw.length,type:t.type,rows:(t.rows||[]).map(r=>r.cells),cols:t.cols,tst,cp:nT('/api/clip-paste')-cp0,back});"""),
    ("T2-5 Word 표 HTML(2×2 · 첫 행 colspan 2 · 채움 #FFEEAA · 굵게 / 둘째 행 (1,1) 채움 #C6E0B4 · 표 뒤 빈 문단 <o:p>&nbsp;</o:p>) → 슬라이드 = 표 객체 하나(글 상자 없음) · (0,0) '워드 머리' span [1,2] 굵게 채움 #FFEEAA · (1,0) '가' · (1,1) '나' 채움 #C6E0B4 · 실행 취소",
     r"""await goS(1); await esc(); const cp0=nT('/api/clip-paste');
const h=WD_HEAD+WTABLE([[WTD(WB('워드 머리'),{cs:2,w:400,bg:'#FFEEAA'})],[WTD('가'),WTD('나',{bg:'#C6E0B4'})]])+'<p class=MsoNormal><o:p>&nbsp;</o:p></p></body></html>';
const {pd,nw,ids0}=await pasteWait({p:'워드 머리\r\n가\t나\r\n',h},1); const t=nw[0]||{}; const tst=toastT(); const a=cellOf(t,0,0), d=cellOf(t,1,1);
const ok=pd&&nw.length===1&&t.type==='table-obj'&&J(gridOf(t))===J([['워드 머리',''],['가','나']])&&J(a.span)===J([1,2])&&a.bold===true&&up(a.fill)==='#FFEEAA'&&up(d.fill)==='#C6E0B4'&&!cellOf(t,1,0).bold&&nT('/api/clip-paste')===cp0;
await undo(); const back=J(ids())===J(ids0);
return (ok&&back)||J({pd,nw:nw.map(e=>e.type),rows:(t.rows||[]).map(r=>r.cells),tst,cp:nT('/api/clip-paste')-cp0,back});"""),
    ("T2-8a 슬라이드 글 상자 tx1 글 편집 중(Enter) 그림 파일만 든 클립보드 Ctrl+V(paste → beforeinput insertFromPaste · 0.25.222 PG-180) → 알림 '글 편집 중에는 그림을 넣을 수 없습니다 - 편집을 끝낸 뒤(Esc) 붙이세요' · 편집 상자 안 그림 없음 · 새 요소 없음 · 글 그대로 · /api/image 올리기 없음",
     r"""await goS(1); await esc(); await down('tx1'); KD('Enter'); await until(()=>S.editing,3000); const ed=S.editing&&S.editing.ed; if(!ed) return J({edit:false});
const ids0=ids(), t0=EL('tx1').text, cp0=nT('/api/clip-paste'), u0=performance.getEntriesByType('resource').filter(x=>/\/api\/image/.test(x.name)).length;
const tb=q('#toast'); if(tb) tb.textContent='';  // 앞 단계 알림이 남아 있으면 이 단계 알림으로 오인한다
const dt=new DataTransfer(); dt.items.add(await pngFile()); const ev=CE('paste',dt,ed); let bi=null;
if(!ev.defaultPrevented){const b=new InputEvent('beforeinput',{inputType:'insertFromPaste',dataTransfer:dt,bubbles:true,cancelable:true}); ed.dispatchEvent(b); bi=b.defaultPrevented;}
await until(()=>/편집 중에는/.test(toastT()),3000); await w(800); const inEd=ed.querySelectorAll('img').length, tst=toastT(); KD('Escape',{},ed); await w(500);
const nw=newEls(ids0), t1=(EL('tx1')||{}).text, ups=performance.getEntriesByType('resource').filter(x=>/\/api\/image/.test(x.name)).length-u0;
if(nw.length) await undo();
const ok=tst==='글 편집 중에는 그림을 넣을 수 없습니다 - 편집을 끝낸 뒤(Esc) 붙이세요'&&inEd===0&&nw.length===0&&t1===t0&&ups===0;
return ok||J({pasteDefaultPrevented:ev.defaultPrevented,beforeinputPrevented:bi,imgInEditor:inEd,newEls:nw.map(e=>e.type),textSame:t1===t0,t1,uploads:ups,clipPaste:nT('/api/clip-paste')-cp0,tst});"""),
    ("(쪽 끝) 늦춰 저장이 끝날 때까지 기다림", r"""const ok=await until(()=>!S.dirty,15000); return ok?true:'dirty 가 풀리지 않음';"""),
]

# ---------------------------------------------------------------- 페이지 - T2-2 · T2-3 · T2-6 · T2-8b
PG_HELP = COMMON + r"""
const downC=async(id)=>{const el=oe(id); if(!el) return false; const r=el.getBoundingClientRect(); await down(el,{clientX:r.left+r.width/2,clientY:r.top+r.height/2}); return true;};
const newObjs=(ids0)=>O().filter(o=>!ids0.includes(o.id));
const pasteObj=async(c,n,ms,bid)=>{await esc(); await caretIn(bid||'p02',0); const ids0=O().map(o=>o.id); const pd=await pasteEv(c); await until(()=>newObjs(ids0).length>=(n||1),ms||8000); await w(500); return {pd,nw:newObjs(ids0),ids0};};
const undoObjs=async(ids0)=>{let k=0; while(k<4&&O().length!==ids0.length){await undo();k++;} return J(O().map(o=>o.id))===J(ids0);};
const runsOf=(o)=>(o.blocks||[]).flatMap(b=>b.runs||[]); const txt=(o)=>(o.blocks||[]).map(runsT).join('\n');
const tOf=(t)=>t.rows.map(r=>r.cells.map(c=>({t:cellT(c),...(c.colspan?{cs:c.colspan}:{}),...(c.fill?{bg:up(c.fill)}:{}),...((c.blocks||[]).some(b=>(b.runs||[]).some(x=>x.b&&String(x.t).trim()))?{b:true}:{})})));
const newTables=(n0)=>tables().filter(t=>!n0.includes(t.id));
const undoTables=async(n0)=>{let k=0; while(k<4&&tables().length!==n0.length){await undo();k++;} return J(tables().map(t=>t.id))===J(n0);};
"""
PG = [
    ("T2-2 시트 칸 범위(RNG) → 페이지 본문(p02 앞 캐럿) Ctrl+V → 새 표 블록 하나 · 칸 [[제목(굵게 · 채움 #FFEEAA), 합침(colspan 2 · 굵게)],[값, 1,234.50, 25%]] · 개체 안 생김 · 실행 취소",
     r"""const c=load('RNG'); if(!c) return 'no RNG'; await esc(); await caretIn('p02',0); const n0=tables().map(t=>t.id), o0=O().length; const r=await pasteBody(c); await w(500);
const nt=newTables(n0), t=nt[0]; const got=t?tOf(t):null;
const want=[[{t:'제목',bg:'#FFEEAA',b:true},{t:'합침',cs:2,b:true}],[{t:'값'},{t:'1,234.50'},{t:'25%'}]];
const ok=r.pd&&nt.length===1&&J(got)===J(want)&&O().length===o0; const back=await undoTables(n0);
return (ok&&back)||J({r,n:nt.length,got,objs:O().length-o0,back});"""),
    ("T2-3a 시트 도형(DSH · 사각형 120×50 · 채움 #FFEEAA · 선 #333333 · 글 '시트 도형') → 페이지 개체 shape rect · 채움 #FFEEAA · 글 '시트 도형' · 너비:높이 = 2.4 · 실행 취소",
     r"""const c=load('DSH'); if(!c) return 'no DSH'; const {pd,nw,ids0}=await pasteObj(c,1); const o=nw[0]||{};
const ok=pd&&nw.length===1&&o.type==='shape'&&o.shape==='rect'&&up(o.fill)==='#FFEEAA'&&txt(o)==='시트 도형'&&Math.abs(o.w/o.h-2.4)<0.05;
const back=await undoObjs(ids0); return (ok&&back)||J({pd,nw,back,tst:toastT()});"""),
    ("T2-3b 시트 그림(DIMG · 80×40 · 같은 작업 공간 t.png) → 페이지 그림 개체 · src = assets/images/t.png(같은 작업 공간 = 경로 그대로) · 너비:높이 = 2 · 실행 취소",
     r"""const c=load('DIMG'); if(!c) return 'no DIMG'; const {pd,nw,ids0}=await pasteObj(c,1); const o=nw[0]||{};
const ok=pd&&nw.length===1&&o.type==='image'&&o.src==='assets/images/t.png'&&Math.abs(o.w/o.h-2)<0.05;
const back=await undoObjs(ids0); return (ok&&back)||J({pd,nw,back,tst:toastT()});"""),
    ("T2-6 페이지 표 tq 칸 범위(c11 colspan 2 · 채움 · 굵게 / c21 · c22) 복사 → 같은 본문 p03 끝 캐럿 Ctrl+V → 새 표 블록 하나 · 칸 [[표머리(colspan 2 · 채움 #FFEEAA · 굵게)],[갑, 을]] · 원래 표 그대로 · 실행 취소",
     r"""await esc(); await caretIn('p01',0); S.csel={tid:'tq',ids:['c11','c21','c22'],a:'c11'}; const c=await copyEv(); S.csel=null; await esc();
const t0=J(tables().find(t=>t.id==='tq')); const n0=tables().map(t=>t.id); const p3=(B().find(b=>b.id==='p03')||{}); await caretIn('p03',runsT(p3).length);
const r=await pasteBody(c); await w(500); const nt=newTables(n0), t=nt[0]; const got=t?tOf(t):null;
const ok=c.pd&&/<table/i.test(c.h)&&r.pd&&nt.length===1&&J(got)===J([[{t:'표머리',cs:2,bg:'#FFEEAA',b:true}],[{t:'갑'},{t:'을'}]])&&J(tables().find(t=>t.id==='tq'))===t0;
const pos=t?B().findIndex(b=>b.id===t.id)-B().findIndex(b=>b.id==='p03'):null; const back=await undoTables(n0);
return (ok&&back)||J({cpd:c.pd,cp:c.p,r,n:nt.length,got,pos,back});"""),
    ("T2-8b 페이지 글 상자 PB 안 글 편집 중(.pg-obj-body 끝 캐럿) 그림 파일만 든 클립보드 Ctrl+V → 상자 안 글자처럼 놓인 그림(run img · src = 새로 올린 assets/images/…) · 새 개체 · 본문 그림 블록 없음 · 실행 취소로 제자리",
     r"""await esc(); const body=oe('PB')&&oe('PB').querySelector('.pg-obj-body'); if(!body) return 'no .pg-obj-body';
body.focus(); const tgt=body.querySelector('[data-id]')||body; const rg=document.createRange(); rg.selectNodeContents(tgt); rg.collapse(false); getSelection().removeAllRanges(); getSelection().addRange(rg); document.dispatchEvent(new Event('selectionchange')); await w(300);
const PB=()=>O().find(o=>o.id==='PB')||{}; const b0=J(PB().blocks), o0=O().length, bl0=B().length, cp0=nT('/api/clip-paste');
const pd=await pasteEv({f:[await pngFile()]},body); await until(()=>runsOf(PB()).some(r=>r.img),8000); await w(400);
const im=runsOf(PB()).filter(r=>r.img).map(r=>r.img); const imgBlocks=B().filter(b=>b.type==='image').length; const tst=toastT();
const ok=pd&&im.length===1&&NEWPIC.test(im[0].src||'')&&O().length===o0&&B().length===bl0&&imgBlocks===0&&txt(PB()).startsWith('글상자');
let k=0; while(k<4&&J(PB().blocks)!==b0){await undo();k++;} const back=J(PB().blocks)===b0;
return (ok&&back)||J({pd,im,objs:O().length-o0,blocks:B().length-bl0,imgBlocks,txt:txt(PB()),cp:nT('/api/clip-paste')-cp0,tst,back,k});"""),
    ("(쪽 끝) 늦춰 저장이 끝날 때까지 기다림", r"""await until(()=>!S.dirty,8000); return true;"""),
]

# ---------------------------------------------------------------- 다른 창 시트 - T2-7
SHB = [
    ("T2-7 다른 창 시트(새로 연 화면 = S.clip 없음)에 수식 범위 FX(E1:E4 · E3 =E1+E2 · E4 =SUM(E1:E3)) 를 G1 에 Ctrl+V · /api/clip-sheet nomatch(다른 기기 흉내) → 0.25.223 PG-181: HTML 의 x:fmla 로 수식을 되살림 - G1:G4 = 10 · 20 · 30 · 60 · G3 =G1+G2 · G4 =SUM(G1:G3) · /api/clip-sheet 1번 · '수식은 서버 PC …' 알림 없음(2초 기다림) · 실행 취소",
     r"""const c=load('FX'); if(!c) return 'no FX'; await focusG(0,6); const before=J(sh().cells), s0=nT('/api/clip-sheet'); const clip0=!!S.clip;
const pd=await pasteEv(c,ED()); await until(()=>sh().cells.G4!=null,5000); await w(2000); const tst=toastT();
const g=['G1','G2','G3','G4'].map(k=>{const v=sh().cells[k];return v&&typeof v==='object'?{v:v.v,f:v.f}:{v};});
const ok=!clip0&&pd&&J(g.map(x=>x.v))===J([10,20,30,60])&&!g[0].f&&!g[1].f&&g[2].f==='=G1+G2'&&g[3].f==='=SUM(G1:G3)'&&nT('/api/clip-sheet')-s0===1&&!/수식은 서버 PC/.test(tst);
await undo(); const back=J(sh().cells)===before;
return (ok&&back)||J({clip0,pd,g,calls:nT('/api/clip-sheet')-s0,tst,back});"""),
    ("T2-7b 다른 창 시트 수식 범위 HTML 의 x:fmla(0.25.223 PG-181) - 보낸 x:fmla 2개 · <table data-nexa-fx=\"all\"> · 받는 쪽 parseHtmlTable 의 fx.formulas 2개(E3 · E4 자리) · lost 0 · fxAll",
     r"""const c=load('FX'); if(!c) return 'no FX'; const g=N.parseHtmlTable(c.h)||[]; const fm=[...(c.h.matchAll(/x:fmla="([^"]*)"/g))].map(m=>m[1]);
const fx=g.fx||{}; const ok=fm.length===2&&/data-nexa-fx="all"/.test(c.h)&&Array.isArray(fx.formulas)&&J(fx.formulas.map(x=>[x[0],x[1]]))===J([[2,0],[3,0]])&&fx.lost===0&&g.fxAll===true;
return ok||J({sent:fm,fxAll:g.fxAll,fx:g.fx,parsed:g.map(r=>r.map(x=>x.text+(x.num!=null?'#'+x.num:'')))});"""),
    ("(쪽 끝) 늦춰 저장이 끝날 때까지 기다림 · 복사 PNG 설정 되돌림", r"""await until(()=>!S.dirty,8000); localStorage.removeItem('nexa-clipPng'); return true;"""),
]


def steps(prefix, help_, lst, timeout=60000):
    # '(info)' 단계 = 판정 없이 결과 글을 찍는다(smoke dump)
    return [{"name": n, "js": prefix + help_ + "\n" + js, "timeout": timeout, **({"dump": True} if "(info)" in n else {})} for n, js in lst]


doc = {"base": "http://127.0.0.1:5667", "timeout": 600, "ignoreErrors": "127\\.0\\.0\\.1:5999", "pages": [
    {"url": "/studio/#tbltest/1", "wait": 2500, "steps": [{"name": "T2 시험 문서 만들기(슬라이드 zt2slide · 페이지 zt2page · 시트 zt2sheet · 다른 창 시트 zt2sheetb) · 복사 PNG 끔", "js": MAKE}]},
    {"url": "/studio/sheet.html?deck=zt2sheet", "wait": 2500, "steps": steps(XPRE, SH_HELP, SH1)},
    {"url": "/studio/#zt2slide/1", "wait": 2500, "steps": steps(SPRE, SL_HELP, SL)},
    {"url": "/studio/page.html?deck=zt2page", "wait": 2500, "steps": steps(PPRE, PG_HELP, PG)},
    {"url": "/studio/sheet.html?deck=zt2sheetb", "wait": 2500, "steps": steps(XPRE.replace("zt2sheet", "zt2sheetb"), SH_HELP, SHB)},
]}
out = SC / "t2gaps_ui_test.json"
out.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
print("ok", out)
