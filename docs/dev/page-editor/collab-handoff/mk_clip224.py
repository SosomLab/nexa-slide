# clip224_ui_test.json 만들기(0.25.224 클립보드 - PG-158 aa32f1b · PG-165 6d07007 · PG-177 0dfa960 · PG-160 c2d9075 · PG-170 뒤 절반 466a034)
# 본보기 = mk_clip223.py · mk_clip220.py - clipx_test 의 준비 · 도우미를 빌려 덱 이름만 바꾼다. 서버 PC 클립보드를 읽는 길(/api/clip-*)은 모두 가짜 응답.
# 판정:
#   PG-158 페이지 표 칸에 HTML 표 Ctrl+V = 칸 서식(굵게 · 색 · 채움 · 가운데)도 · 열 너비 그대로 / colspan 표 = 병합 없이 왼쪽 위 칸에만 + 1.2초쯤 뒤 알림 '… 바꾸지 못한 것: 병합' 한 번(두 번째는 없음) · 영어 /
#          같은 문서 칸 범위 복사 → 다른 칸 = 채움 · 칸 선 · 밑줄도(의도한 변화 - 전에는 글만) / Ctrl+Alt+V [표로] · Ctrl+Shift+V = 글만 / 값 하나 → 여러 칸 = 글 + 채움 모두 / 원본 행 수 ≠ 격자(201행) = 글만 + '칸 서식' 알림
#   PG-165 시트 범위 복사 → Ctrl+Alt+V 에 서식만 · 수식만 · 행/열 바꿈 · 빈 칸 건너뛰기(켬) · 잘라내기 뒤 넷 다 끔 + 까닭 / A1:C2(B1 수식 · A2:B2 병합) → E5 행/열 바꿈 = 3행 × 2열 · 병합 F5:F6 · 수식은 값 + 알림 · 실행 취소 한 번 /
#          서식만 = 값 그대로 · 병합 옮김 · 메모 유지 / 수식만 = 채움 그대로 · 수식 상대 이동 / 빈 칸 건너뛰기 = 원본 빈 칸 자리 값 남음 · (HTML) 병합이 덮은 칸은 빈 칸 아님 / Excel 꼴 HTML 표도 넷 / 탭 글 = 없음 / 슬라이드 · 페이지 창 = 없음 / 영어
#   PG-177 문단 기준 개체를 다른 문서에 = 본문 위끝에서 같은 높이 · 매는 블록 = 위끝이 그 높이 이하인 마지막 블록 / 짧은 문서 = 마지막 블록 안 / 같은 문서 = 전과 같음 / 저장 JSON 에 _top 없음 / 다른 작업 공간 그림 개체 같은 규칙 / 쪽 기준 = 전과 같음
#   PG-160 슬라이드 표 borders [[1, null, "T", "#C00000", 2]] 복사 → HTML 그 행 칸 border-top:1.5pt solid #C00000 · 다른 칸 전과 같음 / 페이지 = 칸 border.top {w:1.5, c:#C00000} / 시트 = 칸 bd t #C00000 /
#          Excel 꼴 HTML(합계 행 위 굵은 선만) → 슬라이드 표 객체 칸 bd 에 그 변(0.26.11 PG-134 ⑤ ⑥ - 전에는 borders) · 모두 같은 선 = rule 하나(전과 같음) / 페이지 표 한 칸 '바깥 굵게' → 슬라이드 · 시트 그 칸만
#   PG-170 뒤 절반 개체 Ctrl+C → 같은 글만 든 클립보드(text/plain) Ctrl+V = 글(슬라이드 · 페이지 · 시트 · 시트 메뉴 붙여넣기) / 바로 Ctrl+V = 개체 / HTML 쓰기 실패(writeText 폴백) 뒤 = 글 일치로 개체 / 표식 없는 HTML 에도 Ctrl+Alt+V '복사한 개체 그대로'
# 단계 이름에 '(info)' · '(재현)' 이 붙은 것 = 판정 없이 값을 덤프한다(dump)
import json
from pathlib import Path

SC = Path(__file__).resolve().parents[4] / "studio" / "tests" / "scenarios"
src = json.loads((SC / "clipx_test.json").read_text(encoding="utf-8"))
REN = [("zclippage", "zc24page"), ("zclipsheet", "zc24sheet"), ("zclips", "zc24slide")]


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
    "merge": "표 칸에 붙였습니다 - 바꾸지 못한 것: 병합",
    "look": "표 칸에 붙였습니다 - 바꾸지 못한 것: 칸 서식",
    "tr": "행/열을 바꿔 붙이며 수식 1개는 값으로 붙였습니다",
    "cut": "잘라낸 것은 골라 붙일 수 없습니다 - 복사(Ctrl+C)한 뒤 고르세요",
}
EN = {
    "merge": "Pasted into the table cells - could not keep: merged cells",
    "tr": "Transposed - pasted 1 formula(s) as values",
    "cut": "Cut cells cannot be pasted this way - copy them (Ctrl+C) first",
    "items": ["Formats only", "Formulas only", "Transpose", "Skip blanks"],
}
SPV = ["fmt", "formula", "transpose", "skip"]

# 세 화면 공용 - /api/clip-* 가짜(부른 본문 window.__T) · 모든 fetch 주소 window.__U · window.__FAKE = {k} 이면 그 글이 든 주소는 PNG(다른 작업 공간 그림 받기 흉내) ·
# foreign(c) = 지금 nexa-clip 기록을 다른 작업 공간(/w/zzother)에서 온 것으로 · 까닭 알림 간격(__nxNoticeMs)은 건드리지 않는다(PG-158 1.2초 판정)
COMMON = r"""
const tap=()=>{if(window.__T)return;window.__T={};window.__U=[];window.__FAKE=null;window.__R={'/api/clip-paste':{ok:false,reason:'none'},'/api/clip-sheet':{ok:false,reason:'nomatch'},'/api/clip-native':{ok:true},'/api/clip-xls':{ok:true},'/api/clip-file':{ok:false,reason:'nomatch'},'/api/clip-png':{ok:false,reason:'stub'}};
  const f0=window.fetch.bind(window);
  window.fetch=async(u,o)=>{const s=String(u&&u.url||u); window.__U.push(s);
    if(window.__FAKE&&s.includes(window.__FAKE.k)) return new Response(await mkPng(48,32),{status:200,headers:{'Content-Type':'image/png'}});
    const k=Object.keys(window.__R).find(x=>s.includes(x)); if(!k) return f0(u,o);
    let b=null;try{b=JSON.parse((o||{}).body||'null');}catch(e){} (window.__T[k]=window.__T[k]||[]).push(b); const r=window.__R[k]; const v=typeof r==='function'?r(b):r;
    return new Response(JSON.stringify(v||{}),{status:200,headers:{'Content-Type':'application/json'}});};};
tap();
const up=(v)=>String(v||'').toUpperCase();
const clrT=()=>{const t=q('#toast'); if(t) t.textContent='';};
const hasKo=(s)=>/[가-힣]/.test(String(s||''));
const NEWPIC=/^assets\/images\/.+\.png$/;
const watchT=()=>{const seen=[],t0=performance.now(); let last=toastT(); const mo=new MutationObserver(()=>{const t=toastT(); if(t&&t!==last) seen.push({t,ms:Math.round(performance.now()-t0)}); last=t;}); const el=q('#toast'); if(el) mo.observe(el,{childList:true,characterData:true,subtree:true,attributes:true}); return {seen,stop:()=>mo.disconnect()};};
const foreign=(c)=>{const r=LSC(); if(!r||!c) return null; const fid='zf'+Math.random().toString(36).slice(2,9); r.id=fid; r.ws='/w/zzother'; localStorage.setItem('nexa-clip',J(r));
  const h=/data-nexa-clip="[a-z0-9]+"/.test(c.h||'')?c.h.replace(/data-nexa-clip="[a-z0-9]+"/,'data-nexa-clip="'+fid+'"'):'<div data-nexa-clip="'+fid+'"></div>'+(c.h||''); return {p:c.p,h};};
const dlgInfo=()=>qa('.nxc-back .nxc-list button').map(b=>({v:b.dataset.v,dis:b.disabled,t:b.textContent.trim()}));
const dlgClose=async()=>{KD('Escape'); await w(400); return !dlg();};
const NC=navigator.clipboard;
""" + "const KO=" + json.dumps(KO, ensure_ascii=False) + ", EN=" + json.dumps(EN, ensure_ascii=False) + ", SPV=" + json.dumps(SPV) + ";\n" + r"""
const XLHEAD='<html xmlns:o="urn:schemas-microsoft-com:office:office" xmlns:x="urn:schemas-microsoft-com:office:excel"><head><meta name=ProgId content=Excel.Sheet><meta name=Generator content="Microsoft Excel 15"></head><body><!--StartFragment-->';
const XLTAIL='<!--EndFragment--></body></html>';
"""

# ---------------------------------------------------------------- 시험 문서
IMG = "assets/images/t.png"
P = lambda i, t: {"id": i, "type": "p", "runs": [{"t": t}]}  # noqa: E731
CELL = lambda i, t, **k: {"id": i, "blocks": [{"id": i + "p", "type": "p", "runs": [{"t": t}]}], **k}  # noqa: E731
TG = {"id": "tg", "type": "table", "cols": [40, 30, 30], "rows": [
    {"id": "gr1", "cells": [CELL("g11", "갑"), CELL("g12", "을"), CELL("g13", "병")]},
    {"id": "gr2", "cells": [CELL("g21", "정"), CELL("g22", "무"), CELL("g23", "기")]},
    {"id": "gr3", "cells": [CELL("g31", "경"), CELL("g32", "신"), CELL("g33", "임")]}]}
TF = {"id": "tf", "type": "table", "cols": [50, 50], "rows": [
    {"id": "fr1", "cells": [{"id": "f11", "fill": "#DDEEFF", "border": {"top": "thick", "bottom": {"w": 1.5, "c": "#C00000"}},
                             "blocks": [{"id": "f11p", "type": "p", "runs": [{"t": "밑줄 글", "u": True}]}]}, CELL("f12", "보통")]}]}
TK = {"id": "tk", "type": "table", "cols": [50, 50], "rows": [
    {"id": "kr1", "cells": [CELL("k11", "굵은 칸", border={"top": "thick", "right": "thick", "bottom": "thick", "left": "thick"}), CELL("k12", "옆")]},
    {"id": "kr2", "cells": [CELL("k21", "아래"), CELL("k22", "끝")]}]}
BLOCKS = [P("p01", "첫 문단"), P("a01", "기준 첫째"), P("a02", "기준 둘째"), P("a03", "기준 셋째"), P("a04", "기준 넷째 - 문단 기준 개체 PA 가 매인 곳"),
          P("a05", "기준 다섯째 - 그림 개체 PAI 가 매인 곳"), P("a06", "기준 여섯째"), P("p02", "둘째 문단"), TG, P("p03", "셋째 문단"), TF, P("p04", "넷째 문단"), TK, P("p05", "끝 문단")]
OBJS = [
    {"id": "PA", "type": "shape", "shape": "rect", "anchor": "a04", "rel": "para", "x": 100, "y": 4, "w": 40, "h": 12, "fill": "#EEDDCC", "line": {"c": "#333333", "w": 1},
     "blocks": [{"id": "pa1", "type": "p", "runs": [{"t": "문단 기준"}]}]},
    {"id": "PAI", "type": "image", "anchor": "a05", "rel": "para", "x": 150, "y": 2, "w": 20, "h": 12, "src": IMG},
    {"id": "PP", "type": "shape", "shape": "rect", "anchor": "a04", "rel": "page", "x": 20, "y": 200, "w": 30, "h": 10, "fill": "#CCEEDD", "line": {"c": "#333333", "w": 1}},
    {"id": "PS", "type": "shape", "shape": "rect", "anchor": "p01", "rel": "page", "x": 120, "y": 240, "w": 50, "h": 14, "fill": "#DDEEFF", "line": {"c": "#333333", "w": 1},
     "blocks": [{"id": "ps1", "type": "p", "runs": [{"t": "페이지 도형 글"}]}]},
]
LONG = "긴 문단 " + "가나다라마바사 아자차카타파하 " * 12
BLOCKS_B = [P("b01", "다른 문서 첫 문단"), P("b02", "다른 문서 둘째"), P("b03", LONG), P("b04", "넷째"), P("b05", "다섯째"), P("b06", LONG), P("b07", "일곱째"),
            P("b08", "여덟째"), P("b09", "아홉째"), P("b10", LONG), P("b11", "열한째"), P("b12", "열두째"), P("b13", "열셋째"), P("b14", "끝")]
BLOCKS_C = [P("c01", "짧은 문서 첫 문단"), P("c02", "짧은 문서 끝")]
SLIDE = {"id": "zc24slide", "title": "클립 224 슬라이드", "slides": [
    {"id": "s1", "elements": [
        {"id": "tb160", "type": "table-obj", "x": 40, "y": 40, "w": 600, "h": 150, "cols": [{"w": 1}, {"w": 1}],
         "rows": [{"cells": ["머리", "값"]}, {"cells": ["합", "10"]}, {"cells": ["x", "y"]}], "style": {"header": False, "size": 16}, "borders": [[1, None, "T", "#C00000", 2]]},
        {"id": "rt", "type": "rect", "x": 700, "y": 40, "w": 240, "h": 100, "fill": "#DDEEFF", "text": "도형 글", "size": 20}]},
    {"id": "s2", "elements": [{"id": "z2", "type": "text", "x": 40, "y": 640, "w": 200, "h": 40, "text": "붙일 곳", "size": 16}]},
]}
SCELLS = {"A1": 1, "B1": {"f": "=A1*2"}, "C1": 3, "A2": {"v": "합", "fill": "#FFEEAA", "b": True}, "C2": {"v": 5, "note": "원본 메모"},
          "A4": "x", "C4": "z",
          "H1": "가", "I1": "나", "J1": "다", "H2": "라", "I2": "마", "J2": {"v": "바", "note": "자리 메모"},
          "P1": "p1", "Q1": "q1", "R1": "r1", "P2": "p2", "Q2": "q2", "R2": "r2", "P4": "p4", "Q4": "q4", "R4": "r4",
          "T1": "t1", "U1": "u1", "V1": "v1", "T2": "t2", "U2": "u2", "V2": "v2"}
for k in ["L1", "M1", "N1", "L2", "M2", "N2"]:
    SCELLS[k] = {"v": 0, "fill": "#CCFFCC"}
SHEET = {"id": "zc24sheet", "title": "클립 224 시트", "kind": "sheet", "slides": [], "sheets": [{"id": "t01", "name": "S", "cells": SCELLS, "merges": ["A2:B2"],
         "drawings": [{"type": "shape", "id": "SH", "shape": "rect", "at": "Y2", "w": 120, "h": 50, "fill": "#FFEEAA", "line": {"c": "#333333", "w": 1}, "text": "시트 도형"}]}]}

MAKE = r"""const put=async(id,d)=>(await fetch('/api/deck/'+id,{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)})).status;
const tp=await (await fetch('/api/deck/zzcmpage')).json();
const mk=(id,title,blocks,objects)=>{const d={...tp,id,title,blocks,objects}; delete d.version; return d;};
const a=await put('zc24slide',%s); const b=await put('zc24page',mk('zc24page','클립 224 페이지',%s,%s)); const b2=await put('zc24pageb',mk('zc24pageb','클립 224 다른 페이지',%s,[]));
const b3=await put('zc24pagec',mk('zc24pagec','클립 224 짧은 페이지',%s,[])); const c=await put('zc24sheet',%s);
sessionStorage.clear(); localStorage.removeItem('nexa-clip'); localStorage.removeItem('nexa-clipNative');
sessionStorage.setItem('zc24_lang', localStorage.getItem('nexa-lang')==null?'\u0000':localStorage.getItem('nexa-lang'));
localStorage.setItem('nexa-clipPng','0');  // 복사 때 PNG 를 건너뛴다(마지막 단계가 지운다)
const ok=await until(async()=>document.querySelector('#deckTabs button[data-deck="zc24slide"]'),15000);
return (a===200&&b===200&&b2===200&&b3===200&&c===200&&!!ok)||JSON.stringify({a,b,b2,b3,c,ok:!!ok});""" % (
    json.dumps(SLIDE, ensure_ascii=False), json.dumps(BLOCKS, ensure_ascii=False), json.dumps(OBJS, ensure_ascii=False),
    json.dumps(BLOCKS_B, ensure_ascii=False), json.dumps(BLOCKS_C, ensure_ascii=False), json.dumps(SHEET, ensure_ascii=False))

# ---------------------------------------------------------------- 슬라이드
SL_HELP = COMMON + r"""
const downC=async(id)=>{const el=E(id); if(!el) return false; const r=el.getBoundingClientRect(); await down(id,{clientX:r.left+r.width/2,clientY:r.top+r.height/2}); return true;};
const undoTo=async(ids0)=>{let k=0; while(k<4&&J(ids())!==J(ids0)){await undo();k++;} return J(ids())===J(ids0);};
const pasteWait=async(c,n,ms)=>{const ids0=ids(); const pd=await pasteEv(c,document.body); await until(()=>newEls(ids0).length>=(n||1),ms||8000); await w(600); return {pd,nw:newEls(ids0),ids0};};
const ctx=async(id)=>{const n=E(id),r=n.getBoundingClientRect();n.dispatchEvent(new MouseEvent('contextmenu',{bubbles:true,cancelable:true,clientX:r.left+r.width/2,clientY:r.top+r.height/2}));await w(300);};
const mi=(t)=>[...document.querySelectorAll('.menu button')].find(b=>b.offsetParent!==null&&[...b.querySelectorAll('span')].filter(s=>!s.classList.contains('k')).map(s=>s.textContent.trim()).concat([b.textContent.trim()]).some(x=>x===t));
const tds=(h)=>{const d=new DOMParser().parseFromString(h||'','text/html'); const t=d.querySelector('table'); return t?[...t.rows].map(r=>[...r.cells].map(c=>c.getAttribute('style')||'')):[];};
const srt=(a)=>J((a||[]).map(x=>J(x)).sort());
"""
XL160 = ("XLHEAD+'<table border=0 cellpadding=0 cellspacing=0><tr><td style=\"border:.5pt solid windowtext\">항목</td><td style=\"border:.5pt solid windowtext\">값</td></tr>"
         "<tr><td style=\"border:.5pt solid windowtext\">가</td><td style=\"border:.5pt solid windowtext\" align=right x:num=\"1\">1</td></tr>"
         "<tr><td style=\"border-top:1.5pt solid #C00000;border-right:.5pt solid windowtext;border-bottom:.5pt solid windowtext;border-left:.5pt solid windowtext\">합계</td>"
         "<td style=\"border-top:1.5pt solid #C00000;border-right:.5pt solid windowtext;border-bottom:.5pt solid windowtext;border-left:.5pt solid windowtext\" align=right x:num=\"1\">1</td></tr></table>'+XLTAIL")
XLSAME = ("XLHEAD+'<table border=0 cellpadding=0 cellspacing=0><tr><td style=\"border:.5pt solid #4472C4\">항목</td><td style=\"border:.5pt solid #4472C4\">값</td></tr>"
          "<tr><td style=\"border:.5pt solid #4472C4\">합계</td><td style=\"border:.5pt solid #4472C4\" align=right x:num=\"2\">2</td></tr></table>'+XLTAIL")
SL = [
    ("PG-160a 슬라이드 표 tb160(borders [[1, null, \"T\", \"#C00000\", 2]]) 개체 복사 → 클립보드 HTML: 둘째 행 두 칸 style 에 border-top:1.5pt solid #C00000 · 첫 행 · 셋째 행 칸은 전과 같은 border:1px solid … 이고 #C00000 없음 · 공용 모형 칸 bd(1행 t = {c:#C00000, w:2}) · 보관 TB160",
     r"""await goS(1); await esc(); await downC('tb160'); const c=await copyEv(); keep('TB160',c); const r=LSC()||{}; await esc(); const st=tds(c.h);
const it=(r.portable||[])[0]||{}; const bd=(it.cells||[]).map(row=>(row||[]).map(x=>x&&x.bd||null));
const row1=(st[1]||[]).length===2&&st[1].every(s=>/border-top:\s*1\.5pt solid #C00000/i.test(s));
const others=[0,2].every(i=>(st[i]||[]).length===2&&st[i].every(s=>/^border:1px solid /.test(s)&&!/#C00000/i.test(s)));
const ok=c.pd&&it.kind==='table'&&row1&&others&&J(bd[1]&&bd[1][0]&&bd[1][0].t)===J({c:'#C00000',w:2});
return ok||J({pd:c.pd,kind:it.kind,rule:it.rule,bd,st});"""),
    ("(준비) 슬라이드 사각형 rt(글 '도형 글') 개체 복사 → 보관 RT · 기록 html true(copy 이벤트가 text/html 을 씀)",
     r"""await goS(1); await esc(); await downC('rt'); const c=await copyEv(); keep('RT',c); const r=LSC()||{}; await esc();
return (c.pd&&r.html===true&&String(c.p).trim()==='도형 글'&&/data-nexa-clip/.test(c.h))||J({pd:c.pd,p:c.p,html:r.html});"""),
    ("PG-170a 슬라이드 rt 개체 Ctrl+C 뒤 같은 글만 든 클립보드(text/plain '도형 글' - 메모장 꼴) → 슬라이드 2 Ctrl+V = 글(새 요소에 사각형 없음 · 글 '도형 글' 인 글 요소) · 실행 취소",
     r"""const c=load('RT'); if(!c) return 'no RT'; await goS(2); await esc(); const {pd,nw,ids0}=await pasteWait({p:c.p},1,6000);
const ok=nw.length>=1&&!nw.some(e=>e.type==='rect')&&nw.some(e=>String(e.text||'').includes('도형 글')); const back=await undoTo(ids0);
return (ok&&back)||J({pd,nw:nw.map(e=>({type:e.type,text:e.text})),back});"""),
    ("PG-170b 같은 복사를 그대로(HTML 표식 + 글) Ctrl+V = 개체(사각형 rect · 글 '도형 글' · 채움 #DDEEFF) · 실행 취소",
     r"""const c=load('RT'); if(!c) return 'no RT'; await goS(2); await esc(); const {pd,nw,ids0}=await pasteWait(c,1,6000); const e=nw[0]||{};
const ok=pd&&nw.length===1&&e.type==='rect'&&up(e.fill)==='#DDEEFF'&&String(e.text).includes('도형 글'); const back=await undoTo(ids0);
return (ok&&back)||J({pd,nw:nw.map(e=>({type:e.type,text:e.text,fill:e.fill})),back});"""),
    ("PG-170c 메뉴 [복사] 의 HTML 쓰기 실패(clipboard.write 거절 → writeText 글만 폴백) → 기록 html false · 글만 든 클립보드 Ctrl+V = 글 일치로 개체(사각형) · 실행 취소",
     r"""await goS(1); await esc(); await downC('rt'); const w0=NC.write; NC.write=async()=>{throw new DOMException('denied','NotAllowedError');}; const n0=(window.__W||[]).length; let rec=null, wrote=null;
try{await ctx('rt'); const cp=mi('복사'); if(!cp) return 'no 복사 '+qa('.menu button').map(b=>b.textContent.trim()).join('|'); cp.click(); await w(600); rec=LSC()||{}; wrote=(window.__W||[]).slice(n0).map(a=>a&&a[0]&&a[0].types);}finally{NC.write=w0;}
await esc(); await goS(2); await esc(); const {pd,nw,ids0}=await pasteWait({p:rec.plain},1,6000);
const ok=rec.html===false&&J(wrote)===J([['text/plain']])&&nw.length===1&&nw[0].type==='rect'; const back=await undoTo(ids0);
return (ok&&back)||J({html:rec.html,plain:rec.plain,wrote,pd,nw:nw.map(e=>({type:e.type,text:e.text})),back});"""),
    ("PG-170d 개체 복사(html true) 뒤 표식 없는 HTML('<p>도형 글</p>') + 같은 글 → Ctrl+Alt+V 창에 '개체로'(default) 항목 · 설명 '복사한 개체 그대로 - 편집할 수 있습니다' · 켬 · Esc 닫힘",
     r"""await goS(1); await esc(); await downC('rt'); const c=await copyEv(); await esc(); await goS(2); await esc(); rdSet({'text/html':'<p>도형 글</p>','text/plain':c.p}); altV(); const op=await until(()=>dlg(),4000); await w(300);
const info=dlgInfo(); const d=info.find(x=>x.v==='default')||{}; const closed=await dlgClose(); window.__rd=null;
return (!!op&&!d.dis&&/복사한 개체 그대로/.test(d.t||'')&&closed)||J({op:!!op,info,closed});"""),
    ("PG-165s 슬라이드 Ctrl+Alt+V(HTML 표 + 탭 글) → 창에 서식만 · 수식만 · 행/열 바꿈 · 빈 칸 건너뛰기 없음 · 표로(default) 있음 · Esc",
     r"""await goS(2); await esc(); localStorage.removeItem('nexa-clip'); rdSet({'text/html':TBL,'text/plain':TSV}); altV(); const op=await until(()=>dlg(),4000); await w(300); const bs=dlgBtns(); const closed=await dlgClose(); window.__rd=null;
return (!!op&&bs.includes('default')&&!SPV.some(v=>bs.includes(v))&&closed)||J({op:!!op,bs,closed});"""),
    ("PG-160d Excel 꼴 HTML(얇은 선 .5pt windowtext · 합계 행 위만 1.5pt #C00000) → 슬라이드 2 Ctrl+V → 새 표 객체 · style.rule #000000 · 칸 bd = (2,0) · (2,1) {T: [#C00000, 2]} 만 · borders 키 없음(0.26.11 PG-134 ⑤ ⑥ - 전에는 borders [[2,0,T,…],[2,1,T,…]]) · 실행 취소",
     r"""await goS(2); await esc(); localStorage.removeItem('nexa-clip'); const H=""" + XL160 + r"""; const {pd,nw,ids0}=await pasteWait({p:'항목\t값\r\n가\t1\r\n합계\t1\r\n',h:H},1,8000); const t=nw.find(e=>e.type==='table-obj')||{};
const cbd=(t)=>{const o=[];(t.rows||[]).forEach((r,i)=>((r&&r.cells)||[]).forEach((x,j)=>{if(x&&typeof x==='object'&&x.bd) for(const k of Object.keys(x.bd)) o.push([i,j,k,up(x.bd[k][0]),...x.bd[k].slice(1)]);}));return o;};
const ok=pd&&!!t.type&&up((t.style||{}).rule)==='#000000'&&srt(cbd(t))===srt([[2,0,'T','#C00000',2],[2,1,'T','#C00000',2]])&&!('borders' in t); const back=await undoTo(ids0);
return (ok&&back)||J({pd,nw:nw.map(e=>e.type),style:t.style,cbd:cbd(t),borders:t.borders,back});"""),
    ("PG-160e Excel 꼴 HTML(모든 칸 .5pt solid #4472C4 - 같은 선) → 새 표 객체 borders 없음 · 칸 bd 없음 · style.rule #4472C4(전과 같은 모형) · 실행 취소",
     r"""await goS(2); await esc(); localStorage.removeItem('nexa-clip'); const H=""" + XLSAME + r"""; const {pd,nw,ids0}=await pasteWait({p:'항목\t값\r\n합계\t2\r\n',h:H},1,8000); const t=nw.find(e=>e.type==='table-obj')||{};
const cbd=(t)=>{const o=[];(t.rows||[]).forEach((r,i)=>((r&&r.cells)||[]).forEach((x,j)=>{if(x&&typeof x==='object'&&x.bd) for(const k of Object.keys(x.bd)) o.push([i,j,k,up(x.bd[k][0]),...x.bd[k].slice(1)]);}));return o;};
const ok=pd&&!!t.type&&up((t.style||{}).rule)==='#4472C4'&&!('borders' in t)&&cbd(t).length===0; const back=await undoTo(ids0);
return (ok&&back)||J({pd,nw:nw.map(e=>e.type),style:t.style,cbd:cbd(t),borders:t.borders,back});"""),
    ("(쪽 끝) 늦춰 저장이 끝날 때까지 기다림", r"""const ok=await until(()=>!S.dirty,15000); return ok?true:'dirty 가 풀리지 않음';"""),
]
SL2 = [
    ("PG-160f 페이지 표 tk 한 칸(k11 네 변 thick) 칸 범위 복사(TK) → 슬라이드 2 Ctrl+V → 새 표 객체 칸 bd 의 굵은 선(#333333 · 2px)은 k11 테두리 위에만(k11 네 변 + 맞닿은 이웃 변 (0,1)L · (1,0)T 는 같은 선이라 허용) · 다른 선 없음 · borders 키 없음(0.26.11 PG-134 ⑤ ⑥ - 전에는 borders) · 실행 취소",
     r"""const c=load('TK'); if(!c) return 'no TK'; await goS(2); await esc(); const {pd,nw,ids0}=await pasteWait(c,1,8000); const t=nw.find(e=>e.type==='table-obj')||{}; const cbd=(t)=>{const o=[];(t.rows||[]).forEach((r,i)=>((r&&r.cells)||[]).forEach((x,j)=>{if(x&&typeof x==='object'&&x.bd) for(const k of Object.keys(x.bd)) o.push([i,j,k,up(x.bd[k][0]),...x.bd[k].slice(1)]);}));return o;}; const bs=cbd(t);
const ok=pd&&!!t.type&&!('borders' in t)&&['T','R','B','L'].every(k=>bs.some(b=>b[0]===0&&b[1]===0&&b[2]===k))&&bs.every(b=>up(b[3])==='#333333'&&b[4]===2&&((b[0]===0&&b[1]===0)||(b[0]===0&&b[1]===1&&b[2]==='L')||(b[0]===1&&b[1]===0&&b[2]==='T'))); const back=await undoTo(ids0);
return (ok&&back)||J({pd,nw:nw.map(e=>e.type),style:t.style,cbd:bs,borders:t.borders,back});"""),
    ("(쪽 끝) 늦춰 저장이 끝날 때까지 기다림", r"""const ok=await until(()=>!S.dirty,15000); return ok?true:'dirty 가 풀리지 않음';"""),
]

# ---------------------------------------------------------------- 페이지(첫 방문)
PG_HELP = COMMON + r"""
const downC=async(id)=>{const el=oe(id); if(!el) return false; const r=el.getBoundingClientRect(); await down(el,{clientX:r.left+r.width/2,clientY:r.top+r.height/2}); return true;};
const newObjs=(ids0)=>O().filter(o=>!ids0.includes(o.id));
const pasteObj=async(c,n,ms,bid)=>{await esc(); await caretIn(bid||'p02',0); const ids0=O().map(o=>o.id); const pd=await pasteEv(c); await until(()=>newObjs(ids0).length>=(n||1),ms||8000); await w(500); return {pd,nw:newObjs(ids0),ids0};};
const undoObjs=async(ids0)=>{let k=0; while(k<4&&O().length!==ids0.length){await undo();k++;} return J(O().map(o=>o.id))===J(ids0);};
const undoB=async(b0)=>{let k=0; while(k<6&&J(B())!==b0){await undo();k++;} return J(B())===b0;};
const T=(id)=>B().find(b=>b.id===id); const cl=(tid,cid)=>(T(tid)||{rows:[]}).rows.flatMap(r=>r.cells).find(c=>c.id===cid)||{};
const run0=(c)=>(((c.blocks||[])[0]||{}).runs||[])[0]||{};
const cellCaret=async(cid,end)=>{const td=q('#ed [data-id="'+cid+'"]');const host=(td&&td.querySelector('.pg-cell'))||td;if(!host)return null;host.focus();const pp=host.querySelector('[data-id]')||host;const rg=document.createRange();rg.selectNodeContents(pp);rg.collapse(!end);getSelection().removeAllRanges();getSelection().addRange(rg);document.dispatchEvent(new Event('selectionchange'));await w(300);return host;};
const cellPaste=async(cid,c,pre)=>{await esc(); const host=await cellCaret(cid); if(!host) return null; if(pre) await pre(host); const r=await pasteBody(c); await w(500); return r;};
const rngCopy=async(tid,ids)=>{await esc(); await caretIn('p01',0); S.csel={tid,ids,a:ids[0]}; const c=await copyEv(); S.csel=null; await esc(); return c;};
const edTop=()=>q('#ed').getBoundingClientRect().top;
const geoOf=(id)=>{const o=O().find(x=>x.id===id), el=oe(id); if(!o||!el) return null; const r=el.getBoundingClientRect(); return {o:JSON.parse(J(o)),top:r.top-edTop(),ppm:r.height/o.h};};
// 본문 위끝 기준 y(mm)에 매일 블록(제품 anchorAtY 와 같은 규칙을 화면에서 잰다) → {id, top, h, dy, end}
const expAt=(y,ppm)=>{const e0=edTop(); const L=B().map(b=>{const el=q('#ed [data-id="'+b.id+'"]'); if(!el) return null; const r=el.getBoundingClientRect(); return {id:b.id,top:(r.top-e0)/ppm,h:r.height/ppm};}).filter(Boolean);
  let best=null,last=null; for(const x of L){ if(!last||x.top+x.h>=last.top+last.h) last=x; if(x.top<=y+0.05&&(!best||x.top>=best.top)) best=x; }
  if(y>last.top+last.h) return {...last,dy:Math.max(0,Math.min(y-last.top,last.h)),end:true}; if(!best) return {...L[0],dy:y-L[0].top,first:true}; return {...best,dy:y-best.top,end:false};};
const XLH='<table><tr><td style="font-weight:700;color:#FF0000;background:#FFFF00;text-align:center">가</td><td>나</td></tr><tr><td>다</td><td>라</td></tr></table>';
const XLP='가\t나\r\n다\t라\r\n';
const MGH='<table><tr><td colspan="2" style="background:#00B050">합침</td></tr><tr><td>x</td><td>y</td></tr></table>', MGP='합침\t\r\nx\ty\r\n';
"""
PG = [
    ("PG-158a Excel 꼴 HTML 표(가 = 굵게 · 빨강 #FF0000 · 채움 #FFFF00 · 가운데) → 페이지 표 tg 칸 g11 Ctrl+V → g11 '가' 굵게 · 색 #FF0000 · 채움 #FFFF00 · 문단 가운데 · g12 '나' · g21 '다' · g22 '라' · 열 너비 그대로 · 알림 없음(2초) · 실행 취소",
     r"""const b0=J(B()), cols0=J(T('tg').cols); clrT(); const W=watchT(); const r=await cellPaste('g11',{p:XLP,h:XEAD_FIX}); await w(2000); W.stop();
const g=cl('tg','g11'), r0=run0(g); const ok=r&&r.pd&&cellT(g)==='가'&&r0.b===true&&up(r0.c)==='#FF0000'&&up(g.fill)==='#FFFF00'&&(g.blocks[0]||{}).align==='center'&&cellT(cl('tg','g12'))==='나'&&cellT(cl('tg','g21'))==='다'&&cellT(cl('tg','g22'))==='라'&&J(T('tg').cols)===cols0&&!W.seen.some(s=>/표 칸에 붙였습니다/.test(s.t));
const back=await undoB(b0); return (ok&&back)||J({r,g,cols:T('tg').cols,seen:W.seen,back});""".replace("XEAD_FIX", "XLHEAD+XLH+XLTAIL")),
    ("PG-158b colspan 표(합침 colspan 2 · 채움 #00B050) → g11 Ctrl+V → 병합 없음(tg 칸에 colspan 없음 · 칸 셋씩) · g11 '합침' 채움 #00B050 · g12 빈 글 · g21 'x' · 알림 '표 칸에 붙였습니다 - 바꾸지 못한 것: 병합' 한 번(0.9초 이상 뒤) · 실행 취소",
     r"""const b0=J(B()); clrT(); const W=watchT(); const r=await cellPaste('g11',{p:MGP,h:MGH}); await until(()=>W.seen.some(s=>s.t===KO.merge),5000); await w(500); W.stop();
const t=T('tg'), g=cl('tg','g11'), hits=W.seen.filter(s=>s.t===KO.merge);
const ok=r&&r.pd&&t.rows.every(x=>x.cells.length===3&&x.cells.every(c=>!c.colspan&&!c.rowspan))&&cellT(g)==='합침'&&up(g.fill)==='#00B050'&&cellT(cl('tg','g12'))===''&&cellT(cl('tg','g21'))==='x'&&hits.length===1&&hits[0].ms>=900;
const back=await undoB(b0); return (ok&&back)||J({r,g11:g,g12:cl('tg','g12'),seen:W.seen,back});"""),
    ("PG-158c 같은 colspan 표를 다시 Ctrl+V → 붙음(g11 '합침') · '병합' 알림 다시 없음(2.5초) · 실행 취소",
     r"""const b0=J(B()); clrT(); const W=watchT(); const r=await cellPaste('g11',{p:MGP,h:MGH}); await w(2500); W.stop();
const ok=r&&r.pd&&cellT(cl('tg','g11'))==='합침'&&!W.seen.some(s=>/표 칸에 붙였습니다/.test(s.t)); const back=await undoB(b0); return (ok&&back)||J({r,seen:W.seen,back});"""),
    ("PG-158d 같은 문서 칸 범위 복사(tf: f11 = 채움 #DDEEFF · 선 위 thick · 아래 1.5pt #C00000 · 밑줄 글 / f12 '보통') → tg 칸 g21 Ctrl+V → g21 채움 · 칸 선 · 밑줄 따라옴 · g22 '보통' · 표 수 그대로(표 안에 표 없음) · 실행 취소 [의도한 변화 - 전에는 글만]",
     r"""const c=await rngCopy('tf',['f11','f12']); const b0=J(B()), n0=tables().length; const r=await cellPaste('g21',c);
const g=cl('tg','g21'), r0=run0(g), bd=g.border||{}; const ok=r&&r.pd&&cellT(g)==='밑줄 글'&&up(g.fill)==='#DDEEFF'&&bd.top==='thick'&&J(bd.bottom)===J({w:1.5,c:'#C00000'})&&r0.u===true&&cellT(cl('tg','g22'))==='보통'&&tables().length===n0&&!J(T('tg').rows).includes('"type":"table"');
const back=await undoB(b0); return (ok&&back)||J({r,h:(c.h||'').slice(0,300),g21:g,g22:cl('tg','g22'),back});"""),
    ("PG-158e Ctrl+Alt+V [표로](default) - Excel 꼴 HTML 표 → g11 = 글만('가' · 굵게 · 색 · 채움 · 가운데 없음) · 실행 취소",
     r"""const b0=J(B()); await esc(); const host=await cellCaret('g11'); if(!host) return 'no cell'; rdSet({'text/html':XLHEAD+XLH+XLTAIL,'text/plain':XLP}); altV(host); const pk=await pick('default'); await w(600); window.__rd=null;
const g=cl('tg','g11'), r0=run0(g); const ok=pk&&cellT(g)==='가'&&!r0.b&&!r0.c&&!g.fill&&(g.blocks[0]||{}).align!=='center'&&cellT(cl('tg','g12'))==='나';
const back=await undoB(b0); return (ok&&back)||J({pk,g,bs:dlg()?dlgBtns():null,back});"""),
    ("PG-158f Ctrl+Shift+V - 같은 Excel 꼴 HTML 표 → g11 = 글만(서식 없음) · g12 '나' · 실행 취소",
     r"""const b0=J(B()); const r=await cellPaste('g11',{p:XLP,h:XLHEAD+XLH+XLTAIL},async(h)=>{shiftV(h); await w(50);}); await w(300);
const g=cl('tg','g11'), r0=run0(g); const ok=r&&cellT(g)==='가'&&!r0.b&&!r0.c&&!g.fill&&cellT(cl('tg','g12'))==='나';
const back=await undoB(b0); return (ok&&back)||J({r,g,back});"""),
    ("PG-158g 값 하나(채움 #FF0000 '값') → 칸 g11 · g12 · g21 을 고른 채 Ctrl+V → 세 칸 모두 '값' + 채움 #FF0000 · g22 그대로('무') · 실행 취소",
     r"""const b0=J(B()); await esc(); const host=await cellCaret('g11'); if(!host) return 'no cell'; S.csel={tid:'tg',ids:['g11','g12','g21'],a:'g11'}; const r=await pasteBody({p:'값',h:'<table><tr><td style="background:#FF0000">값</td></tr></table>'}); await w(500); S.csel=null;
const ok=r.pd&&['g11','g12','g21'].every(id=>cellT(cl('tg',id))==='값'&&up(cl('tg',id).fill)==='#FF0000')&&cellT(cl('tg','g22'))==='무'&&!cl('tg','g22').fill;
const back=await undoB(b0); return (ok&&back)||J({r,c:['g11','g12','g21','g22'].map(id=>({id,t:cellT(cl('tg',id)),fill:cl('tg',id).fill})),back});"""),
    ("PG-158h 원본 행 수 ≠ 격자(201행 HTML 표 - 변환기는 200행까지) → g11 Ctrl+V = 글만(g11 'r1' · 굵게 · 채움 없음 · 행 201) + 알림 '표 칸에 붙였습니다 - 바꾸지 못한 것: 칸 서식' · 실행 취소",
     r"""const b0=J(B()); const H='<table>'+Array.from({length:201},(_,i)=>'<tr><td'+(i?'':' style="font-weight:700;background:#FFFF00"')+'>r'+(i+1)+'</td><td>s'+(i+1)+'</td></tr>').join('')+'</table>';
const Pt=Array.from({length:201},(_,i)=>'r'+(i+1)+'\ts'+(i+1)).join('\r\n')+'\r\n'; clrT(); const W=watchT(); const r=await cellPaste('g11',{p:Pt,h:H}); await until(()=>W.seen.some(s=>s.t===KO.look),5000); await w(300); W.stop();
const g=cl('tg','g11'), r0=run0(g); const ok=r&&r.pd&&cellT(g)==='r1'&&!r0.b&&!g.fill&&T('tg').rows.length===201&&cellT(cl('tg','g12'))==='s1'&&W.seen.filter(s=>s.t===KO.look).length===1;
const back=await undoB(b0); return (ok&&back)||J({r,g,rows:T('tg').rows.length,seen:W.seen,back});"""),
    ("PG-160b 슬라이드 표(TB160 - 둘째 행 위 굵은 빨강) → 페이지 본문 p03 Ctrl+V → 새 표 블록 · 둘째 행 칸 border.top = {w:1.5, c:'#C00000'} · 첫 행 칸 위 선 없음 · 실행 취소",
     r"""const c=load('TB160'); if(!c) return 'no TB160'; await esc(); await caretIn('p03',0); const b0=J(B()), t0=tables().map(t=>t.id); const pd=await pasteEv(c); await until(()=>tables().length>t0.length,8000); await w(500);
const t=tables().find(x=>!t0.includes(x.id)); const r1=t&&t.rows[1]&&t.rows[1].cells||[], r0=t&&t.rows[0]&&t.rows[0].cells||[];
const ok=pd&&!!t&&r1.length===2&&r1.every(x=>J(x.border&&x.border.top)===J({w:1.5,c:'#C00000'}))&&r0.every(x=>!(x.border&&x.border.top));
const back=await undoB(b0); return (ok&&back)||J({pd,t:t&&t.rows.map(r=>r.cells.map(x=>x.border||null)),back});"""),
    ("(준비) 페이지 표 tk 칸 범위(k11 네 변 thick · k12 · k21 · k22) 복사 → 보관 TK · HTML 에 1.5pt solid #333333",
     r"""const c=await rngCopy('tk',['k11','k12','k21','k22']); keep('TK',c); return (c.pd&&/1\.5pt solid #333333/i.test(c.h))||J({pd:c.pd,h:(c.h||'').slice(0,600)});"""),
    ("PG-170e 페이지 글 상자 PS('페이지 도형 글') 개체 Ctrl+C 뒤 같은 글만(text/plain) 본문 p02 앞 Ctrl+V = 글(새 개체 없음 · 본문에 '페이지 도형 글') · 실행 취소",
     r"""await esc(); await downC('PS'); const c=await copyEv(); keep('PS',c); const rec=LSC()||{}; await esc(); await caretIn('p02',0); const b0=J(B()), ids0=O().map(o=>o.id);
const r=await pasteBody({p:c.p}); await w(800); const nobj=O().length-ids0.length, bt=btext();
const ok=rec.html===true&&nobj===0&&bt.includes('페이지 도형 글'); let k=0; while(k<4&&(J(B())!==b0||O().length!==ids0.length)){await undo();k++;} const back=J(B())===b0&&O().length===ids0.length;
return (ok&&back)||J({html:rec.html,p:c.p,r,nobj,bt,back});"""),
    ("PG-170f 같은 복사를 그대로(HTML 표식 + 글) Ctrl+V = 개체(새 글 상자 하나 · 글 '페이지 도형 글') · 실행 취소",
     r"""const c=load('PS'); if(!c) return 'no PS'; const {pd,nw,ids0}=await pasteObj(c,1,8000,'p02'); const o=nw[0]||{}; const tx=(o.blocks||[]).map(runsT).join('\n');
const ok=pd&&nw.length===1&&o.type==='shape'&&tx==='페이지 도형 글'; const back=await undoObjs(ids0); return (ok&&back)||J({pd,nw,back});"""),
    ("PG-165p 페이지 본문 Ctrl+Alt+V(HTML 표 + 탭 글) → 창에 서식만 · 수식만 · 행/열 바꿈 · 빈 칸 건너뛰기 없음 · Esc",
     r"""await esc(); localStorage.removeItem('nexa-clip'); await caretIn('p02',0); rdSet({'text/html':TBL,'text/plain':TSV}); altV(); const op=await until(()=>dlg(),4000); await w(300); const bs=dlgBtns(); const closed=await dlgClose(); window.__rd=null;
return (!!op&&bs.length>0&&!SPV.some(v=>bs.includes(v))&&closed)||J({op:!!op,bs,closed});"""),
    ("(준비) PG-177 원본 - 문단 기준 PA(a04 + 4mm) · 그림 PAI(a05 + 2mm) · 쪽 기준 PP 복사 → 보관 PA · PAI · PP · 화면 자리(본문 위끝 기준 px · mm 당 px) 기록 · 원본 개체에 _top 없음",
     r"""await until(()=>oe('PA')&&oe('PAI')&&oe('PP'),8000); const g={}; for(const id of ['PAI','PP','PA']){await esc(); await downC(id); const c=await copyEv(); keep(id,c); g[id]=geoOf(id);} await esc();
sessionStorage.setItem('zc24_geo',J(g)); const ok=['PA','PAI','PP'].every(k=>g[k]&&g[k].ppm>0)&&!J(O()).includes('_top')&&!!(LSC()||{}).data&&J((LSC()||{}).data).includes('_top');
return ok||J({g,rec:LSC()});"""),
    ("PG-177a 같은 문서에 PA Ctrl+V → 전과 같음(anchor a04 · rel para · y = 4 + 2mm · _top 없음) · 실행 취소",
     r"""const c=load('PA'); if(!c) return 'no PA'; const {pd,nw,ids0}=await pasteObj(c,1,8000,'p01'); const o=nw[0]||{};
const ok=pd&&nw.length===1&&o.anchor==='a04'&&o.rel==='para'&&Math.abs(o.y-6)<0.01&&!('_top' in o); const back=await undoObjs(ids0); return (ok&&back)||J({pd,o,back});"""),
    ("(쪽 끝) 늦춰 저장이 끝날 때까지 기다림 · 저장한 문서에 _top 없음", r"""await until(()=>!S.dirty,8000); const d=await (await fetch('/api/deck/zc24page')).json(); return !J(d.objects||[]).includes('_top')||'saved _top';"""),
]

# ---------------------------------------------------------------- 다른 페이지 문서 B(긴 문서) · C(짧은 문서) - PG-177
PGB = [
    ("PG-177b 문단 기준 PA 를 다른 문서 B(긴 문서 · a04 없음)에 Ctrl+V → 본문 위끝에서 같은 높이(+2mm 어긋남 · ±2px) · 매인 블록 = 위끝이 그 높이 이하인 마지막 블록(첫 블록 아님) · rel para · y = 그 블록 기준 · 저장한 JSON · 상태에 _top 없음 · 실행 취소",
     r"""const c=load('PA'); if(!c) return 'no PA'; const G=JSON.parse(sessionStorage.getItem('zc24_geo')||'null'); if(!G) return 'no geo'; const s=G.PA, ySrc=s.top/s.ppm;
const {pd,nw,ids0}=await pasteObj(c,1,8000,'b02'); const o=nw[0]||{}; await w(300); const el=oe(o.id); const ppm=el?el.getBoundingClientRect().height/o.h:0; const vis=el?el.getBoundingClientRect().top-edTop():null;
const ex=expAt(ySrc,ppm); await until(()=>!S.dirty,8000); const d=await (await fetch('/api/deck/zc24pageb')).json(); const saved=(d.objects||[]).find(x=>x.id===o.id);
const ok=pd&&nw.length===1&&!ex.end&&!ex.first&&ex.id!==B()[0].id&&o.anchor===ex.id&&o.rel==='para'&&Math.abs(o.y-(ex.dy+2))<=0.3&&Math.abs(vis-(ySrc+2)*ppm)<=2&&!!saved&&!J(d.objects).includes('_top')&&!J(O()).includes('_top');
const back=await undoObjs(ids0); return (ok&&back)||J({pd,ySrc,src:s,got:{anchor:o.anchor,rel:o.rel,x:o.x,y:o.y,vis,ppm},ex,saved:!!saved,savedTop:J(d.objects||[]).includes('_top'),back});"""),
    ("PG-177c 다른 작업 공간(/w/zzother)의 문단 기준 그림 PAI → 문서 B Ctrl+V → 같은 규칙(매인 블록 · 높이 · rel para) · 그림 src = 새로 올린 assets/images/… · 실행 취소",
     r"""const c=load('PAI'); if(!c) return 'no PAI'; const G=JSON.parse(sessionStorage.getItem('zc24_geo')||'null'); const s=G.PAI, ySrc=s.top/s.ppm;
window.__FAKE={k:'/w/zzother/'}; const {pd,nw,ids0}=await pasteObj(foreign(c),1,10000,'b02'); window.__FAKE=null; const o=nw[0]||{}; await w(300); const el=oe(o.id); const ppm=el?el.getBoundingClientRect().height/o.h:0; const vis=el?el.getBoundingClientRect().top-edTop():null;
const ex=expAt(ySrc,ppm); const ok=pd&&nw.length===1&&o.type==='image'&&NEWPIC.test(o.src||'')&&o.src!=='assets/images/t.png'&&!ex.end&&o.anchor===ex.id&&o.rel==='para'&&Math.abs(o.y-(ex.dy+2))<=0.3&&Math.abs(vis-(ySrc+2)*ppm)<=2&&!('_top' in o);
const back=await undoObjs(ids0); return (ok&&back)||J({pd,ySrc,got:{type:o.type,src:o.src,anchor:o.anchor,rel:o.rel,y:o.y,vis,ppm},ex,back,tst:toastT()});"""),
    ("PG-177d 쪽 기준 PP → 문서 B Ctrl+V → 전과 같음(첫 블록 b01 · rel page · x · y = 원본 + 2mm) · 실행 취소",
     r"""const c=load('PP'); if(!c) return 'no PP'; const G=JSON.parse(sessionStorage.getItem('zc24_geo')||'null'); const s=G.PP.o; const {pd,nw,ids0}=await pasteObj(c,1,8000,'b02'); const o=nw[0]||{};
const ok=pd&&nw.length===1&&o.anchor==='b01'&&o.rel==='page'&&Math.abs(o.x-s.x-2)<0.01&&Math.abs(o.y-s.y-2)<0.01; const back=await undoObjs(ids0); return (ok&&back)||J({pd,o,s,back});"""),
    ("(쪽 끝) 늦춰 저장이 끝날 때까지 기다림", r"""await until(()=>!S.dirty,8000); return true;"""),
]
PGC = [
    ("PG-177e 문단 기준 PA 를 짧은 문서 C(문서 끝 < 원본 높이)에 Ctrl+V → 마지막 블록 c02 에 매임 · dy 는 그 블록 높이 안(y - 2 ≤ 블록 높이) · 개체 위끝이 c02 안 · 실행 취소",
     r"""const c=load('PA'); if(!c) return 'no PA'; const G=JSON.parse(sessionStorage.getItem('zc24_geo')||'null'); const s=G.PA, ySrc=s.top/s.ppm;
const {pd,nw,ids0}=await pasteObj(c,1,8000,'c01'); const o=nw[0]||{}; await w(300); const el=oe(o.id); const ppm=el?el.getBoundingClientRect().height/o.h:0; const vis=el?el.getBoundingClientRect().top-edTop():null;
const ex=expAt(ySrc,ppm); const ok=pd&&nw.length===1&&ex.end&&o.anchor==='c02'&&ex.id==='c02'&&o.rel==='para'&&o.y-2<=ex.h+0.1&&o.y>=2&&Math.abs(o.y-(ex.dy+2))<=0.3&&Math.abs(vis-(ex.top+ex.dy+2)*ppm)<=2;
const back=await undoObjs(ids0); return (ok&&back)||J({pd,ySrc,got:{anchor:o.anchor,rel:o.rel,y:o.y,vis,ppm},ex,back});"""),
    ("(쪽 끝) 늦춰 저장이 끝날 때까지 기다림", r"""await until(()=>!S.dirty,8000); return true;"""),
]
PG_EN = [
    ("PG-158i 영어 페이지(?lang=en) colspan 표 → g11 Ctrl+V → 알림 'Pasted into the table cells - could not keep: merged cells' 한 번 · 한글 없음 · 실행 취소",
     r"""const b0=J(B()); clrT(); const W=watchT(); const r=await cellPaste('g11',{p:MGP,h:MGH}); await until(()=>W.seen.some(s=>s.t===EN.merge),5000); await w(400); W.stop();
const ok=r&&r.pd&&cellT(cl('tg','g11'))==='합침'&&W.seen.filter(s=>s.t===EN.merge).length===1&&!W.seen.some(s=>hasKo(s.t)); const back=await undoB(b0); return (ok&&back)||J({r,seen:W.seen,back});"""),
    ("(끝) 늦춰 저장 · 복사 PNG · 표시 언어 되돌림",
     r"""await until(()=>!S.dirty,8000); localStorage.removeItem('nexa-clipPng'); localStorage.removeItem('nexa-clipNative'); localStorage.removeItem('nexa-clip'); const pv=sessionStorage.getItem('zc24_lang'); if(pv==null||pv==='\u0000') localStorage.removeItem('nexa-lang'); else localStorage.setItem('nexa-lang',pv); return true;"""),
]

# ---------------------------------------------------------------- 시트
SH_HELP = COMMON + r"""
const snap=()=>J({c:sh().cells,d:DR()});
const snapM=()=>J({c:sh().cells,m:sh().merges||[],d:DR().map(d=>({type:d.type,at:d.at}))});
const undoTo=async(s0)=>{let k=0;while(k<6&&snapM()!==s0){await undo();k++;}return snapM()===s0;};
const co=(k)=>{const c=sh().cells[k];return c&&typeof c==='object'?c:(c==null?null:{v:c});};
const ms=()=>(sh().merges||[]).slice();
const selAt=async(r,c)=>{X.selectCell(r,c); ED().focus(); await w(200);};
const copyRange=async(g,cut)=>{await focusG(g.r1,g.c1); X.selectRange(g); ED().focus(); await w(150); return await copyEv(cut?'cut':'copy',ED());};
const forget=()=>{S.clip=null; localStorage.removeItem('nexa-clip'); window.__R['/api/clip-sheet']={ok:false,reason:'nomatch'};};
const spOpen=async(r,c,clip)=>{await selAt(r,c); rdSet(clip); altV(ED()); const op=await until(()=>dlg(),4000); await w(300); return !!op;};
const spPick=async(r,c,clip,v)=>{const op=await spOpen(r,c,clip); if(!op) return false; const b=q('.nxc-back .nxc-list button[data-v="'+v+'"]'); if(!b||b.disabled){await dlgClose(); window.__rd=null; return false;} b.click(); await w(700); window.__rd=null; return true;};
const bdC=(x)=>x&&typeof x==='object'?(x.c||'line'):x;  // 0.26.2 변 = 색 글 | {c, w, dash}
const bdW=(o,k)=>{const x=o&&o.bd&&typeof o.bd==='object'?o.bd[k]:null; return x&&typeof x==='object'?x.w:null;};
const bdT=(o)=>{if(!o||!o.bd) return null; return typeof o.bd==='string'?o.bd:bdC(o.bd.t)||null;};
const bdAll=(o)=>{if(!o||!o.bd) return []; return typeof o.bd==='string'?[o.bd,o.bd,o.bd,o.bd]:['t','r','b','l'].map(k=>bdC(o.bd[k])||null);};
const cellTd=(r,c)=>q('#grid td[data-r="'+r+'"][data-c="'+c+'"]')||q('td[data-r="'+r+'"][data-c="'+c+'"]');
const mi=(t)=>[...document.querySelectorAll('.menu button')].find(b=>[...b.querySelectorAll('span')].filter(s=>!s.classList.contains('k')).some(s=>s.textContent.trim()===t));
const menuPaste=async(r,c)=>{await focusG(r,c); const td=cellTd(r,c); if(!td) return 'no td'; const rc=td.getBoundingClientRect(); td.dispatchEvent(new MouseEvent('contextmenu',{bubbles:true,cancelable:true,button:2,clientX:rc.left+5,clientY:rc.top+5})); await w(300);
  const b=mi('붙여넣기'); if(!b) return 'no menu item'; b.click(); await w(900); return true;};
const downD=async(id)=>{const el=de(id); if(!el) return false; const r=el.getBoundingClientRect(); await down(el,{clientX:r.left+r.width/2,clientY:r.top+r.height/2}); return true;};
const XLM=XLHEAD+'<table border=0 cellpadding=0 cellspacing=0><tr><td colspan=2 style="font-weight:700;background:#FFEEAA">머리 칸</td></tr><tr><td>가</td><td align=right x:num="12">12</td></tr></table>'+XLTAIL;
const XLMP='머리 칸\t\r\n가\t12\r\n';
"""
G12 = "{r1:0,c1:0,r2:1,c2:2}"
SH = [
    ("PG-165a 시트 A1:C2 범위 복사 → E5 에서 Ctrl+Alt+V → 창에 서식만 · 수식만 · 행/열 바꿈 · 빈 칸 건너뛰기 넷(켬 · 차례대로) · Esc",
     r"""const c=await copyRange(""" + G12 + r"""); keep('R12',c); const op=await spOpen(4,4,{'text/html':c.h,'text/plain':c.p}); const info=dlgInfo(); const closed=await dlgClose(); window.__rd=null;
const sp=info.filter(x=>SPV.includes(x.v)); const ok=op&&J(sp.map(x=>x.v))===J(SPV)&&sp.every(x=>!x.dis)&&['서식만','수식만','행/열 바꿈','빈 칸 건너뛰기'].every((t,i)=>sp[i].t.startsWith(t))&&closed&&!!S.clip;
return ok||J({op,info,closed,clip:!!S.clip,b1:co('B1')});"""),
    ("PG-165b [행/열 바꿈] A1:C2(B1 =A1*2 · A2:B2 병합 '합' 채움 · C2 5 메모) → E5 = 3행 × 2열: E5 1 · F5 '합'(채움 · 굵게) · E6 2(수식 없음) · E7 3 · F7 5 · 병합 F5:F6 · A2:B2 그대로 · 고른 범위 E5:F7 · 알림 '행/열을 바꿔 붙이며 수식 1개는 값으로 붙였습니다' · 실행 취소 한 번에 제자리",
     r"""const c=load('R12'); if(!c||!S.clip) return 'no clip'; const m0=snapM(); clrT(); const W=watchT(); const pk=await spPick(4,4,{'text/html':c.h,'text/plain':c.p},'transpose'); await until(()=>W.seen.some(s=>s.t===KO.tr),3000); await w(300); W.stop();
const g={E5:co('E5'),F5:co('F5'),E6:co('E6'),F6:co('F6'),E7:co('E7'),F7:co('F7')}, mg=ms(), sel=J(S.sel);
const ok=pk&&g.E5&&g.E5.v===1&&g.F5&&g.F5.v==='합'&&up(g.F5.fill)==='#FFEEAA'&&g.F5.b===true&&g.E6&&g.E6.v===2&&!g.E6.f&&g.E7&&g.E7.v===3&&g.F7&&g.F7.v===5&&mg.includes('F5:F6')&&mg.includes('A2:B2')&&sel===J({r1:4,c1:4,r2:6,c2:5})&&W.seen.some(s=>s.t===KO.tr);
await undo(); const one=snapM()===m0; const back=one||await undoTo(m0); return (ok&&one)||J({pk,g,mg,sel,seen:W.seen,one,back});"""),
    ("PG-165c [서식만] A1:C2 → H1(H1:J2 = 가 나 다 / 라 마 바(메모 '자리 메모')) → 값 그대로 · H2 채움 #FFEEAA · 굵게 · 병합 H2:I2 · J2 메모 '자리 메모' 그대로 · I1 수식 없음 · 실행 취소 한 번",
     r"""const c=load('R12'); if(!c||!S.clip) return 'no clip'; const m0=snapM(); const pk=await spPick(0,7,{'text/html':c.h,'text/plain':c.p},'fmt');
const g={H1:co('H1'),I1:co('I1'),J1:co('J1'),H2:co('H2'),I2:co('I2'),J2:co('J2')}, mg=ms();
const ok=pk&&g.H1.v==='가'&&g.I1.v==='나'&&!g.I1.f&&g.J1.v==='다'&&g.H2.v==='라'&&up(g.H2.fill)==='#FFEEAA'&&g.H2.b===true&&g.I2.v==='마'&&g.J2.v==='바'&&g.J2.note==='자리 메모'&&mg.includes('H2:I2');
await undo(); const one=snapM()===m0; const back=one||await undoTo(m0); return (ok&&one)||J({pk,g,mg,one,back});"""),
    ("PG-165d [수식만] A1:C2 → L1(L1:N2 채움 #CCFFCC · 값 0) → 채움 여섯 칸 그대로 · M1 수식 =L1*2(상대 이동) · L1 1 · N1 3 · L2 '합'(굵게 없음) · 병합 L2:M2 없음 · 실행 취소 한 번",
     r"""const c=load('R12'); if(!c||!S.clip) return 'no clip'; const m0=snapM(); const pk=await spPick(0,11,{'text/html':c.h,'text/plain':c.p},'formula'); await w(300);
const K=['L1','M1','N1','L2','M2','N2'], g={}; for(const k of K) g[k]=co(k); const mg=ms();
const ok=pk&&K.every(k=>g[k]&&up(g[k].fill)==='#CCFFCC')&&g.M1.f==='=L1*2'&&g.L1.v===1&&g.N1.v===3&&g.L2.v==='합'&&!g.L2.b&&!mg.includes('L2:M2')&&J(mg)===J(['A2:B2']);
await undo(); const one=snapM()===m0; const back=one||await undoTo(m0); return (ok&&one)||J({pk,g,mg,one,back});"""),
    ("PG-165e [빈 칸 건너뛰기] A4:C4('x' · 빈 칸 · 'z') → P4(p4 q4 r4) → P4 'x' · Q4 'q4' 남음 · R4 'z' · 실행 취소 한 번",
     r"""const c=await copyRange({r1:3,c1:0,r2:3,c2:2}); const m0=snapM(); const pk=await spPick(3,15,{'text/html':c.h,'text/plain':c.p},'skip');
const g={P4:co('P4'),Q4:co('Q4'),R4:co('R4')}; const ok=pk&&g.P4.v==='x'&&g.Q4.v==='q4'&&g.R4.v==='z';
await undo(); const one=snapM()===m0; const back=one||await undoTo(m0); return (ok&&one)||J({pk,g,one,back});"""),
    ("PG-165g [빈 칸 건너뛰기] 이 화면 복사 A1:C2(병합 A2:B2 - 덮인 B2 는 원본 칸 없음) → P1(p1 q1 r1 / p2 q2 r2) → 병합이 덮은 Q2 는 빈 칸이 아님 = 비워짐(옛 q2 가 병합 밑에 남지 않음 · 밖 HTML 길 PG-165f 와 같음 · 개발 판단 2026-12-15) · 병합 P2:Q2 · 실행 취소",
     r"""const c=await copyRange(""" + G12 + r"""); const m0=snapM(); const pk=await spPick(0,15,{'text/html':c.h,'text/plain':c.p},'skip');
const g={P1:co('P1'),Q1:co('Q1'),R1:co('R1'),P2:co('P2'),Q2:co('Q2'),R2:co('R2')}, mg=ms(); const q2=g.Q2, ok=pk&&(q2==null||q2.v==null||q2.v==='')&&mg.includes('P2:Q2'); const back=await undoTo(m0); return (ok&&back)||J({pk,g,mg,back});"""),
    ("PG-165f [빈 칸 건너뛰기] 밖의 HTML 표(합 colspan 2 · 빈 칸 / a · 빈 칸 · c) → T1(t1 u1 v1 / t2 u2 v2) → T1 '합' · U1(병합이 덮은 자리 = 빈 칸 아님) 'u1' 아님 · V1 'v1' 남음 · T2 'a' · U2 'u2' 남음 · V2 'c' · 병합 T1:U1 · 실행 취소",
     r"""forget(); const H='<table><tr><td colspan=2>합</td><td></td></tr><tr><td>a</td><td></td><td>c</td></tr></table>'; const m0=snapM(); const pk=await spPick(0,19,{'text/html':H,'text/plain':'합\t\t\r\na\t\tc\r\n'},'skip');
const v=(k)=>{const x=co(k); return x?x.v:null;}; const g={T1:v('T1'),U1:v('U1'),V1:v('V1'),T2:v('T2'),U2:v('U2'),V2:v('V2')}, mg=ms();
const ok=pk&&g.T1==='합'&&g.U1!=='u1'&&g.V1==='v1'&&g.T2==='a'&&g.U2==='u2'&&g.V2==='c'&&mg.includes('T1:U1'); const back=await undoTo(m0); return (ok&&back)||J({pk,g,mg,back});"""),
    ("PG-165g Excel 꼴 HTML 표(이 화면 복사 아님) → Ctrl+Alt+V 창에도 넷(켬) · Esc",
     r"""forget(); const op=await spOpen(9,1,{'text/html':XLM,'text/plain':XLMP}); const info=dlgInfo(); const closed=await dlgClose(); window.__rd=null; const sp=info.filter(x=>SPV.includes(x.v));
return (op&&J(sp.map(x=>x.v))===J(SPV)&&sp.every(x=>!x.dis)&&closed)||J({op,info,closed});"""),
    ("PG-165h 탭 구분 글만(text/plain '가\\t나') → Ctrl+Alt+V 창에 넷 없음 · Esc",
     r"""forget(); const op=await spOpen(9,1,{'text/plain':'가\t나\r\n'}); const bs=dlgBtns(); const closed=await dlgClose(); window.__rd=null;
return (op&&!SPV.some(v=>bs.includes(v))&&closed)||J({op,bs,closed});"""),
    ("PG-165i 잘라내기(Ctrl+X) A1:C2 → Ctrl+Alt+V 창의 넷 모두 끔 · 까닭 '잘라낸 것은 골라 붙일 수 없습니다 - 복사(Ctrl+C)한 뒤 고르세요' · Esc · 칸 그대로",
     r"""const m0=snapM(); const c=await copyRange(""" + G12 + r""",true); const op=await spOpen(4,4,{'text/html':c.h,'text/plain':c.p}); const info=dlgInfo(); const closed=await dlgClose(); window.__rd=null; const sp=info.filter(x=>SPV.includes(x.v));
const ok=op&&!!(S.clip&&S.clip.cut)&&J(sp.map(x=>x.v))===J(SPV)&&sp.every(x=>x.dis&&x.t.includes(KO.cut))&&closed; S.clip=null; const back=await undoTo(m0); return (ok&&back)||J({op,cut:!!(S.clip&&S.clip.cut),info,closed,back});"""),
    ("PG-160c 슬라이드 표(TB160) → 시트 B20 Ctrl+V → 둘째 행 칸(B21 · C21) bd 위 = #C00000 · 굵기 1.5pt 유지(0.26.2 · PG-194) · 첫 행(B20 · C20) 위 선은 #C00000 아님 · 실행 취소",
     r"""const c=load('TB160'); if(!c) return 'no TB160'; S.clip=null; await focusG(19,1); const m0=snapM(); const pd=await pasteEv(c,ED()); await until(()=>co('C22')!=null,6000); await w(500);
const g={B20:co('B20'),C20:co('C20'),B21:co('B21'),C21:co('C21')}; const ok=pd&&up(bdT(g.B21))==='#C00000'&&up(bdT(g.C21))==='#C00000'&&bdW(g.B21,'t')===1.5&&up(bdT(g.B20))!=='#C00000'&&up(bdT(g.C20))!=='#C00000'&&g.B21.v==='합';
const back=await undoTo(m0); return (ok&&back)||J({pd,g,back});"""),
    ("PG-160g 페이지 표(TK - k11 네 변 thick) → 시트 B25 Ctrl+V → B25 네 변 #333333 · 이웃 칸의 #333333 은 B25 와 맞닿은 변(C25 l · B26 t)뿐 · C26 없음 · 실행 취소",
     r"""const c=load('TK'); if(!c) return 'no TK'; S.clip=null; await focusG(24,1); const m0=snapM(); const pd=await pasteEv(c,ED()); await until(()=>co('C26')!=null,6000); await w(500);
const g={B25:co('B25'),C25:co('C25'),B26:co('B26'),C26:co('C26')}; const k3=(o)=>bdAll(o).some(x=>up(x)==='#333333');
const ok=pd&&bdAll(g.B25).every(x=>up(x)==='#333333')&&bdAll(g.C25).every((x,i)=>i===3||up(x)!=='#333333')&&bdAll(g.B26).every((x,i)=>i===0||up(x)!=='#333333')&&!k3(g.C26)&&g.B25.v==='굵은 칸'; const back=await undoTo(m0); return (ok&&back)||J({pd,g,back});"""),
    ("PG-170g 시트 도형 SH 개체 Ctrl+C 뒤 같은 글만(text/plain '시트 도형') → B30 Ctrl+V = 글(B30 '시트 도형' · 새 도형 없음) · 오른쪽 클릭 '붙여넣기'도 글 · 실행 취소",
     r"""await focusG(0,0); await downD('SH'); const c=await copyEv('copy',ED()); keep('SH',c); const rec=LSC()||{}; await focusG(0,0); const m0=snapM();
const ids0=DID(); await focusG(29,1); const pd=await pasteEv({p:c.p},ED()); await w(1200); const vN=newDr(ids0).map(d=>d.type), vC=co('B30'); const b1=await undoTo(m0);
const ids1=DID(); rdSet({'text/plain':c.p}); const mp=await menuPaste(29,1); await w(800); window.__rd=null; const mN=newDr(ids1).map(d=>d.type), mC=co('B30'); const b2=await undoTo(m0);
const ok=rec.html===true&&String(c.p).trim()==='시트 도형'&&vN.length===0&&vC&&vC.v==='시트 도형'&&mp===true&&mN.length===0&&mC&&mC.v==='시트 도형';
return (ok&&b1&&b2)||J({html:rec.html,p:c.p,ctrlV:{newDr:vN,cell:vC},menu:{mp,newDr:mN,cell:mC},b1,b2});"""),
    ("PG-170h 같은 복사를 그대로(HTML 표식 + 글) B30 Ctrl+V = 개체(떠 있는 도형 하나) · 칸 B30 빈 채 · 실행 취소",
     r"""const c=load('SH'); if(!c) return 'no SH'; await focusG(29,1); const m0=snapM(), ids0=DID(); const pd=await pasteEv(c,ED()); await until(()=>newDr(ids0).length>=1,6000); await w(500); const nw=newDr(ids0).map(d=>d.type);
const ok=pd&&nw.length===1&&nw[0]==='shape'&&co('B30')==null; const back=await undoTo(m0); localStorage.removeItem('nexa-clip'); return (ok&&back)||J({pd,nw,b30:co('B30'),back});"""),
    ("PG-185 x:str 엑셀 HTML(일반 서식 칸 '0012 · x:num 7 · 수식 칸 x:str) → 시트 B35 Ctrl+V → B35 글 '0012'(앞의 0 유지) · C35 숫자 7 · D35 값 0012b · 수식 없음(Excel HTML 의 x:fmla 는 전처럼 받지 않음 - 수식 칸의 x:str 은 글 칸 판정에 안 씀) · 실행 취소",
     r"""S.clip=null; localStorage.removeItem('nexa-clip'); const H=XLHEAD+'<table><tr><td x:str="\'0012">0012</td><td align=right x:num="7">7</td><td x:str="0012b" x:fmla="=B35&amp;&quot;b&quot;">0012b</td></tr></table>'+XLTAIL;
await focusG(34,1); const m0=snapM(); const pd=await pasteEv({h:H,p:'0012\t7\t0012b\r\n'},ED()); await until(()=>co('D35')!=null,6000); await w(500);
const g={B35:co('B35'),C35:co('C35'),D35:co('D35')}; const ok=pd&&g.B35&&g.B35.v==='0012'&&g.C35&&g.C35.v===7&&g.D35&&g.D35.v==='0012b'&&!g.D35.f;
const back=await undoTo(m0); return (ok&&back)||J({pd,g,back});"""),
    ("(쪽 끝) 늦춰 저장이 끝날 때까지 기다림", r"""await until(()=>!S.dirty,8000); return true;"""),
]
SH_EN = [
    ("PG-165j 영어 시트(?lang=en) A1:C2 복사 → Ctrl+Alt+V 창 항목 'Formats only' · 'Formulas only' · 'Transpose' · 'Skip blanks' · 창에 한글 없음 · [Transpose] 알림 'Transposed - pasted 1 formula(s) as values' · 실행 취소 · 잘라내기 까닭 영어",
     r"""const c=await copyRange(""" + G12 + r"""); const op=await spOpen(4,4,{'text/html':c.h,'text/plain':c.p}); const info=dlgInfo(); const dt=(q('.nxc-back .nxc-dlg')||{}).textContent||''; await dlgClose(); window.__rd=null; const sp=info.filter(x=>SPV.includes(x.v));
const m0=snapM(); clrT(); const W=watchT(); const pk=await spPick(4,4,{'text/html':c.h,'text/plain':c.p},'transpose'); await until(()=>W.seen.some(s=>s.t===EN.tr),3000); await w(300); W.stop(); const b1=await undoTo(m0);
const cx=await copyRange(""" + G12 + r""",true); await spOpen(4,4,{'text/html':cx.h,'text/plain':cx.p}); const ci=dlgInfo().filter(x=>SPV.includes(x.v)); await dlgClose(); window.__rd=null; S.clip=null; const b2=await undoTo(m0);
const ok=op&&J(sp.map(x=>x.v))===J(SPV)&&EN.items.every((t,i)=>sp[i].t.startsWith(t))&&!hasKo(dt)&&pk&&W.seen.some(s=>s.t===EN.tr)&&!W.seen.some(s=>hasKo(s.t))&&ci.length===4&&ci.every(x=>x.dis&&x.t.includes(EN.cut));
return (ok&&b1&&b2)||J({op,info,dt:dt.slice(0,500),pk,seen:W.seen,ci,b1,b2});"""),
    ("(쪽 끝) 늦춰 저장이 끝날 때까지 기다림", r"""await until(()=>!S.dirty,8000); return true;"""),
]


def steps(prefix, help_, lst, timeout=150000):
    # '(info)' · '(재현)' 단계 = 판정 없이 결과 글을 찍는다(smoke dump)
    return [{"name": n, "js": prefix + help_ + "\n" + js, "timeout": timeout, **({"dump": True} if ("(info)" in n or "(재현)" in n) else {})} for n, js in lst]


PPRE_B = PPRE.replace('[data-id="p01"]', '[data-id="b01"]')
PPRE_C = PPRE.replace('[data-id="p01"]', '[data-id="c01"]')
doc = {"base": "http://127.0.0.1:5667", "timeout": 1200, "ignoreErrors": "127\\.0\\.0\\.1:5999|/w/zzother/|none2?\\.png", "pages": [
    {"url": "/studio/#tbltest/1", "wait": 2500, "steps": [{"name": "클립 224 시험 문서 만들기(슬라이드 zc24slide · 페이지 zc24page · zc24pageb · zc24pagec · 시트 zc24sheet) · 복사 PNG 끔 · 표시 언어 기억", "js": MAKE}]},
    {"url": "/studio/#zc24slide/1", "wait": 2500, "steps": steps(SPRE, SL_HELP, SL)},
    {"url": "/studio/page.html?deck=zc24page", "wait": 2500, "steps": steps(PPRE, PG_HELP, PG)},
    {"url": "/studio/#zc24slide/2", "wait": 2500, "steps": steps(SPRE, SL_HELP, SL2)},
    {"url": "/studio/sheet.html?deck=zc24sheet", "wait": 2500, "steps": steps(XPRE, SH_HELP, SH)},
    {"url": "/studio/sheet.html?deck=zc24sheet&lang=en", "wait": 2500, "steps": steps(XPRE, SH_HELP, SH_EN)},
    {"url": "/studio/page.html?deck=zc24pageb", "wait": 2500, "steps": steps(PPRE_B, PG_HELP, PGB)},
    {"url": "/studio/page.html?deck=zc24pagec", "wait": 2500, "steps": steps(PPRE_C, PG_HELP, PGC)},
    {"url": "/studio/page.html?deck=zc24page&lang=en", "wait": 2500, "steps": steps(PPRE, PG_HELP, PG_EN)},
]}
out = SC / "clip224_ui_test.json"
out.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
print("ok", out)
