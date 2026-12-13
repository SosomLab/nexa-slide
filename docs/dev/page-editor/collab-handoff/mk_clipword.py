# -*- coding: utf-8 -*-
"""clipword_ui_test.json 생성기(초안) - 0.25.202 Word <-> 페이지 클립보드 화면 시나리오.
실행: <python.exe> mk_clipword.py [출력 경로]  (기본 = 이 파일 옆 clipword_ui_test.json)
본보기: clipx_test.json 페이지 단계(합성 ClipboardEvent · fetch 바꿔치기 · E.undo) · clippaste_ui_test(쪽 끝 저장 대기)."""
import json
import os
import sys

BASE = "http://127.0.0.1:5667"
DECK = "zclipword"

# ---------------------------------------------------------------- 시험 문서(zzcmpage 를 본뜸)
def P(i, t, **kw):
    b = {"id": i, "type": "p", **kw, "runs": ([{"t": t}] if t else [])}
    return b

BLOCKS = [
    P("w01", "첫 문단"),
    P("w02", "둘째 문단"),
    P("wE", ""),                       # 붙여넣기 자리(빈 문단 - 붙인 첫 문단의 속성이 그대로 남는 자리)
    P("w03", "끝 문단"),
    {"id": "tt1", "type": "table", "cols": [50, 50], "rows": [
        {"id": "r1", "cells": [{"id": "c11", "blocks": [P("q11", "갑")]}, {"id": "c12", "blocks": [P("q12", "을")]}]},
        {"id": "r2", "cells": [{"id": "c21", "blocks": [P("q21", "병")]}, {"id": "c22", "blocks": [P("q22", "정")]}]}]},
    P("w04", "표 뒤"),
    # 복사 원본(k1 ~ k5) - 제목 · 글머리 · 번호 · 병합 표 · 굵게/색 · 끝
    {"id": "k1", "type": "p", "style": "h1", "runs": [{"t": "C제목"}]},
    {"id": "k2", "type": "p", "list": {"kind": "bullet", "level": 0}, "runs": [{"t": "항목 가"}]},
    {"id": "k3", "type": "p", "list": {"kind": "number", "level": 0}, "runs": [{"t": "항목 나"}]},
    {"id": "kt", "type": "table", "cols": [50, 50], "rows": [
        {"id": "kr1", "cells": [{"id": "kc11", "colspan": 2, "fill": "#D9E2F3", "blocks": [P("kq11", "머리 병합")]}]},
        {"id": "kr2", "cells": [{"id": "kc21", "blocks": [P("kq21", "ㄱ")]}, {"id": "kc22", "blocks": [P("kq22", "ㄴ")]}]}]},
    {"id": "k4", "type": "p", "runs": [{"t": "보통 "}, {"t": "굵게", "b": True}, {"t": " "}, {"t": "빨강", "c": "#C00000"}]},
    P("k5", "복사 끝"),
    P("w05", "맨 끝"),
]
OBJECTS = [
    {"id": "PB", "type": "shape", "shape": "rect", "anchor": "w01", "rel": "page", "x": 100, "y": 100, "w": 40, "h": 15, "line": None,
     "blocks": [P("pb1", "글상자")]},
]

# ---------------------------------------------------------------- Word 꼴 HTML
WORD_HEAD = ("<html xmlns:v=\"urn:schemas-microsoft-com:vml\" xmlns:o=\"urn:schemas-microsoft-com:office:office\" xmlns:w=\"urn:schemas-microsoft-com:office:word\" "
             "xmlns:m=\"http://schemas.microsoft.com/office/2004/12/omml\" xmlns=\"http://www.w3.org/TR/REC-html40\"><head>"
             "<meta http-equiv=Content-Type content=\"text/html; charset=utf-8\"><meta name=ProgId content=Word.Document><meta name=Generator content=\"Microsoft Word 15\">"
             "<style><!--\r\n"
             "p.MsoNormal, li.MsoNormal, div.MsoNormal{margin:0cm;font-size:10.0pt;font-family:\"맑은 고딕\";}\r\n"
             "h1{margin-top:12.0pt;font-size:14.0pt;font-family:\"맑은 고딕\";}\r\n"
             "p.MsoTitle{text-align:center;font-size:16.0pt;font-family:\"맑은 고딕\";font-weight:bold;}\r\n"
             "p.MsoListParagraph{margin-left:40.0pt;font-size:10.0pt;font-family:\"맑은 고딕\";}\r\n"
             "--></style></head><body lang=KO style='tab-interval:40.0pt;word-wrap:break-word'>\r\n<!--StartFragment-->\r\n")
WORD_TAIL = "\r\n<!--EndFragment-->\r\n</body></html>"

def mso_item(level, lfo, glyph, text, glyph_font=None):
    g = f"<span style='font-family:{glyph_font};mso-fareast-font-family:{glyph_font}'>" if glyph_font else "<span lang=EN-US>"
    return (f"<p class=MsoListParagraph style='margin-left:{20 + 18 * level}.0pt;mso-para-margin-left:0gd;text-indent:-18.0pt;mso-list:l{lfo - 1} level{level} lfo{lfo}'>"
            f"<![if !supportLists]>{g}<span style='mso-list:Ignore'>{glyph}<span style='font:7.0pt \"Times New Roman\"'>&nbsp;&nbsp;&nbsp;&nbsp; </span></span></span><![endif]>"
            f"{text}<o:p></o:p></p>")

WORD_BODY = "\r\n".join([
    "<p class=MsoTitle><span lang=EN-US>워드 제목</span></p>",
    "<h1><span lang=EN-US>제목 하나</span></h1>",
    "<h2>제목 둘</h2>",
    "<h3>제목 셋</h3>",
    "<p class=MsoNormal>보통 <b>굵게</b> <span style='color:#C00000'>빨강</span> <a href=\"https://example.com/a\">링크</a><o:p></o:p></p>",
    "<p class=MsoNormal><o:p>&nbsp;</o:p></p>",
    mso_item(1, 1, "1.", "번호 하나"),
    mso_item(1, 1, "2.", "번호 둘"),
    mso_item(1, 2, "·", "글머리 하나", "Symbol"),
    mso_item(2, 2, "o", "글머리 둘", "\"Courier New\""),
    "<table class=MsoTableGrid border=1 cellspacing=0 cellpadding=0 style='border-collapse:collapse;border:none;mso-border-alt:solid windowtext .5pt'>"
    "<tr><td width=300 colspan=2 valign=top style='width:225.0pt;border:solid windowtext 1.0pt;background:#D9E2F3;padding:0cm 5.4pt 0cm 5.4pt'><p class=MsoNormal>병합 머리<o:p></o:p></p></td></tr>"
    "<tr><td width=150 valign=top style='width:112.5pt;border:solid windowtext 1.0pt;border-top:none;padding:0cm 5.4pt 0cm 5.4pt'><p class=MsoNormal>가<o:p></o:p></p></td>"
    "<td width=150 valign=top style='width:112.5pt;border-top:none;border-left:none;border-bottom:solid windowtext 1.0pt;border-right:solid windowtext 1.0pt;padding:0cm 5.4pt 0cm 5.4pt'><p class=MsoNormal>나<o:p></o:p></p></td></tr></table>",
    "<p class=MsoNormal>끝 문장<o:p></o:p></p>",
])
WORD = WORD_HEAD + WORD_BODY + WORD_TAIL
WORD_PLAIN = "워드 제목\r\n제목 하나\r\n끝 문장"

WORD_NT = WORD_HEAD + "\r\n".join([
    "<h1>칸 제목</h1>",
    "<p class=MsoNormal>칸 <b>굵게</b><o:p></o:p></p>",
    mso_item(1, 1, "1.", "칸 번호"),
]) + WORD_TAIL
WORD_NT_PLAIN = "칸 제목\r\n칸 굵게\r\n1.\t칸 번호\r\n"  # Word 번호 목록 글(탭) - 목록 HTML 이면 칸에서도 격자보다 richPaste 가 먼저(977570e)

IMG1 = "file:///C:/Users/tester/AppData/Local/Temp/msohtmlclip1/01/clip_image001.png"
IMG2 = "file:///C:/Users/tester/AppData/Local/Temp/msohtmlclip1/01/clip_image002.png"
WORD_IMG = WORD_HEAD + "\r\n".join([
    "<p class=MsoNormal>그림 위 글<o:p></o:p></p>",
    "<p class=MsoNormal><span lang=EN-US><!--[if gte vml 1]><v:shape id=\"그림_x0020_1\" o:spid=\"_x0000_i1025\" type=\"#_x0000_t75\" "
    "style='width:96pt;height:48pt;visibility:visible;mso-wrap-style:square'><v:imagedata src=\"" + IMG1 + "\" o:title=\"\"/></v:shape><![endif]-->"
    "<![if !vml]><img width=128 height=64 src=\"" + IMG2 + "\" v:shapes=\"그림_x0020_1\"><![endif]></span><o:p></o:p></p>",
]) + WORD_TAIL
WORD_IMG_PLAIN = "그림 위 글\r\n\r\n"

PLAIN_HTML = "<html><body><!--StartFragment--><p class=MsoNormal><span style='font-family:\"맑은 고딕\"'>평범한 글</span></p><!--EndFragment--></body></html>"
WEB_LIST = "<meta charset=\"utf-8\"><ol><li>웹 번호</li></ol><ul><li>웹 글머리<ul><li>안쪽</li></ul></li></ul>"

CONSTS = "const WORD=" + json.dumps(WORD, ensure_ascii=False) + ", WORD_PLAIN=" + json.dumps(WORD_PLAIN, ensure_ascii=False) \
    + ", WORD_NT=" + json.dumps(WORD_NT, ensure_ascii=False) + ", WORD_NT_PLAIN=" + json.dumps(WORD_NT_PLAIN, ensure_ascii=False) \
    + ", WORD_IMG=" + json.dumps(WORD_IMG, ensure_ascii=False) + ", WORD_IMG_PLAIN=" + json.dumps(WORD_IMG_PLAIN, ensure_ascii=False) \
    + ", IMG2=" + json.dumps(IMG2) + ", PLAIN_HTML=" + json.dumps(PLAIN_HTML, ensure_ascii=False) + ", WEB_LIST=" + json.dumps(WEB_LIST, ensure_ascii=False) + ";\n"

# ---------------------------------------------------------------- 공용 머리(단계마다 - clipx 처럼 각 단계가 혼자 돈다)
HEAD = r"""const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s); const qa=(s)=>[...document.querySelectorAll(s)]; const J=(o)=>JSON.stringify(o);
const CJ=(o)=>JSON.stringify(o,(k,v)=>v&&typeof v==='object'&&!Array.isArray(v)?Object.keys(v).sort().reduce((a,x)=>(a[x]=v[x],a),{}):v);
const SI=(o)=>JSON.parse(JSON.stringify(o,(k,v)=>k==='id'?undefined:v));
const CE=(type,dt,t)=>{const ev=new ClipboardEvent(type,{clipboardData:dt||new DataTransfer(),bubbles:true,cancelable:true});(t||document.activeElement||document.body).dispatchEvent(ev);return ev;};
const copyEv=async(type,t)=>{const dt=new DataTransfer();const ev=CE(type||'copy',dt,t);await w(250);return {p:dt.getData('text/plain'),h:dt.getData('text/html'),pd:ev.defaultPrevented};};
const pasteEv=async(c,t)=>{const dt=new DataTransfer();for(const f of (c.f||[]))dt.items.add(f);if(c.p!=null)dt.setData('text/plain',c.p);if(c.h)dt.setData('text/html',c.h);const ev=CE('paste',dt,t);await w(500);return ev.defaultPrevented;};
const KD=(key,o,t)=>{const ev=new KeyboardEvent('keydown',{key,bubbles:true,cancelable:true,...(o||{})});(t||document).dispatchEvent(ev);return ev;};
const shiftV=(t)=>KD('V',{ctrlKey:true,shiftKey:true,code:'KeyV'},t||document.activeElement||document);
const stub=()=>{if(window.__stubbed)return;window.__stubbed=1;window.__W=[];Object.defineProperty(navigator,'clipboard',{configurable:true,value:{write:async(items)=>{window.__W.push(items);},writeText:async(t)=>{window.__W.push([{types:['text/plain'],getType:async()=>new Blob([t])}]);},read:async()=>[],readText:async()=>''}});};
// 서버 클립보드 길 바꿔치기 - clip-* 는 서버(이 PC 클립보드)로 보내지 않는다(다른 시험과 겹치지 않게) · /api/image 는 실제 서버로 보내고 응답만 적는다
const tap=()=>{if(window.__T)return;window.__T={};window.__R={'/api/clip-file':{ok:false,reason:'nomatch'},'/api/clip-sheet':{ok:false,reason:'nomatch'},'/api/clip-xls':{ok:true},'/api/clip-native':{ok:true},'/api/clip-paste':{ok:false,reason:'none'},'/api/image':'pass'};
  const f0=window.fetch.bind(window);window.fetch=async(u,o)=>{const s=String(u&&u.url||u);const k=Object.keys(window.__R).find(x=>s.includes(x));if(!k)return f0(u,o);
  let b=null;try{b=JSON.parse((o||{}).body||'null');}catch(e){} const rec={b,res:null};(window.__T[k]=window.__T[k]||[]).push(rec);const r=window.__R[k];
  if(r==='pass'){const resp=await f0(u,o);try{rec.res=await resp.clone().json();}catch(e){}return resp;}
  const v=typeof r==='function'?r(b):r;rec.res=v;return new Response(JSON.stringify(v),{status:200,headers:{'Content-Type':'application/json'}});};};
const calls=(k)=>(window.__T&&window.__T[k])||[]; const reset=(k)=>{window.__T[k]=[];};
const sha=async(s)=>[...new Uint8Array(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(s)))].map(x=>x.toString(16).padStart(2,'0')).join('');
const norm=(s)=>String(s).replace(/\r\n?/g,'\n').replace(/\n+$/,'');
const toastT=()=>(q('#toast')||{}).textContent||'';
stub(); tap();
await until(()=>window.NexaPageEditor&&NexaPageEditor.S&&NexaPageEditor.S.deck&&q('#ed [data-id="w01"]'),15000);
const E=window.NexaPageEditor, S=E.S; const O=()=>S.deck.objects||[]; const B=()=>S.deck.blocks||[]; const oe=(id)=>q('.pg-obj[data-id="'+id+'"]');
const esc=async()=>{KD('Escape',{},document.body);await w(150);};
const caretIn=async(bid,off)=>{E.ed.focus();E.ed.select({id:bid,off:off||0});await w(200);};
const runsT=(b)=>(b.runs||[]).map(r=>r.t||'').join('');
const tables=()=>B().filter(b=>b.type==='table');
const undo=async(k)=>{for(let i=0;i<(k||1);i++){E.undo();await w(300);}};
const pasteBody=async(c)=>{const t=document.activeElement||document.body;const dt=new DataTransfer();if(c.p!=null)dt.setData('text/plain',c.p);if(c.h)dt.setData('text/html',c.h);const ev=CE('paste',dt,t);let bi=false;if(!ev.defaultPrevented){bi=true;t.dispatchEvent(new InputEvent('beforeinput',{inputType:'insertFromPaste',dataTransfer:dt,bubbles:true,cancelable:true}));}await w(500);return {pd:ev.defaultPrevented,bi};};
// 두 블록 사이(붙인 자리) - 붙이면 wE 는 첫 붙인 문단이 된다
const between=(a,b)=>{const bs=B(),i=bs.findIndex(x=>x.id===a),j=bs.findIndex(x=>x.id===b);return i<0||j<0?null:bs.slice(i+1,j);};
const cellOf=(tid,cid)=>{const t=B().find(b=>b.id===tid);if(!t)return null;for(const r of t.rows)for(const c of r.cells)if(c.id===cid)return c;return null;};
const cellCaret=async(cid,end)=>{const td=q('#ed [data-id="'+cid+'"]');const host=(td&&td.querySelector('.pg-cell'))||td;if(!host)return null;host.focus();const pp=host.querySelector('[data-id]')||host;const rg=document.createRange();rg.selectNodeContents(pp);rg.collapse(!end);getSelection().removeAllRanges();getSelection().addRange(rg);document.dispatchEvent(new Event('selectionchange'));await w(300);return host;};
const boxCaret=async(id)=>{const body=oe(id)&&oe(id).querySelector('.pg-obj-body');if(!body)return null;body.focus();const tgt=body.querySelector('[data-id]')||body;const rg=document.createRange();rg.selectNodeContents(tgt);rg.collapse(false);getSelection().removeAllRanges();getSelection().addRange(rg);document.dispatchEvent(new Event('selectionchange'));await w(300);return body;};
"""

def step(name, body, **kw):
    s = {"name": name, "js": HEAD + CONSTS + "\n" + body.strip()}
    s.update(kw)
    return s

# ---------------------------------------------------------------- 쪽 0 - 문서 만들기
MAKE = ("const put=async(id,d)=>(await fetch('/api/deck/'+id,{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)})).status;\n"
        "const tp=await (await fetch('/api/deck/zzcmpage')).json();\n"
        "const page={...tp,id:'" + DECK + "',title:'클립 워드',blocks:" + json.dumps(BLOCKS, ensure_ascii=False) + ",objects:" + json.dumps(OBJECTS, ensure_ascii=False) + "};\n"
        "delete page.version;\n"
        "const a=await put('" + DECK + "',page);\n"
        "sessionStorage.clear(); localStorage.removeItem('nexa-clip'); localStorage.removeItem('nexa-clipPng');\n"
        "return a===200||JSON.stringify({a,tp:Object.keys(tp)});")

# ---------------------------------------------------------------- 쪽 1 - 기대값
EXP_W1 = [
    {"type": "p", "style": "title", "align": "center", "runs": [{"t": "워드 제목"}]},
    {"type": "p", "style": "h1", "runs": [{"t": "제목 하나"}]},
    {"type": "p", "style": "h2", "runs": [{"t": "제목 둘"}]},
    {"type": "p", "style": "h3", "runs": [{"t": "제목 셋"}]},
    {"type": "p", "runs": [{"t": "보통 "}, {"t": "굵게", "b": True}, {"t": " "}, {"t": "빨강", "c": "#C00000"}, {"t": " "}, {"t": "링크", "link": "https://example.com/a"}]},
    {"type": "p", "runs": []},
    {"type": "p", "list": {"kind": "number", "level": 0}, "runs": [{"t": "번호 하나"}]},
    {"type": "p", "list": {"kind": "number", "level": 0}, "runs": [{"t": "번호 둘"}]},
    {"type": "p", "list": {"kind": "bullet", "level": 0}, "runs": [{"t": "글머리 하나"}]},
    {"type": "p", "list": {"kind": "bullet", "level": 1}, "runs": [{"t": "글머리 둘"}]},
    {"type": "table", "cols": [50, 50], "rows": [
        {"cells": [{"colspan": 2, "fill": "#D9E2F3", "blocks": [{"type": "p", "runs": [{"t": "병합 머리"}]}]}]},
        {"cells": [{"blocks": [{"type": "p", "runs": [{"t": "가"}]}]}, {"blocks": [{"type": "p", "runs": [{"t": "나"}]}]}]}]},
    {"type": "p", "runs": [{"t": "끝 문장"}]},
]
EXP_W6 = [
    {"type": "p", "list": {"kind": "number", "level": 0}, "runs": [{"t": "웹 번호"}]},
    {"type": "p", "list": {"kind": "bullet", "level": 0}, "runs": [{"t": "웹 글머리"}]},
    {"type": "p", "list": {"kind": "bullet", "level": 1}, "runs": [{"t": "안쪽"}]},
]
EXP_W4 = [{"type": "p", "runs": [{"t": t}]} for t in ("워드 제목", "제목 하나", "끝 문장")]
SRC_IDS = ["k1", "k2", "k3", "kt", "k4", "k5"]
COPY_PLAIN = "C제목\n항목 가\n항목 나\n머리 병합\nㄱ\tㄴ\n보통 굵게 빨강\n복사 끝"

S1 = [
    step("W1 Word 꼴 HTML 을 본문 빈 문단(wE)에 paste → 제목(MsoTitle=title · 가운데 · h1~h3) · 굵게 · 색 · 링크 · 빈 문단(o:p) · 번호 2(mso-list '1.') · 글머리 2(level1 · level2) · 표(가로 병합 · 채움 · 열 50:50 · 선 있음) · 끝 문장 - 원본 기본 글꼴 '맑은 고딕' · 10pt 는 빠짐 · 실행 취소 한 번에 제자리",
         "await esc(); await caretIn('wE',0); const b0=J(B()), t0=tables().length;\n"
         "const pd=await pasteEv({p:WORD_PLAIN,h:WORD}); await until(()=>(between('w02','w03')||[]).length>=12,4000); await w(200);\n"
         "const reg=between('w02','w03')||[]; const got=CJ(SI(reg)), exp=CJ(" + json.dumps(EXP_W1, ensure_ascii=False) + ");\n"
         "const fonts=J(reg).match(/맑은 고딕|\"size\":10\\b/g); const firstId=reg[0]&&reg[0].id;\n"
         "await undo(1); const back=J(B())===b0;\n"
         "return (pd&&got===exp&&!fonts&&firstId==='wE'&&tables().length===t0&&back)||J({pd,firstId,fonts,n:reg.length,got:SI(reg),back});"),
    step("W2 표 칸(c11 '갑' 앞)에 표 없는 Word 목록 HTML + 탭 든 글(1.\\t칸 번호) paste → 격자 아님(977570e) · 칸 안 문단만(h1 · 굵게 · 번호는 끝 문단이 '갑' 과 이어져 칸 문단 속성) · 표 구조 · 본문 그대로 · 실행 취소 한 번",
         "await esc(); const host=await cellCaret('c11',false); if(!host) return 'no cell host'; const b0=J(B()), body0=J(B().filter(b=>b.id!=='tt1'));\n"
         "const r=await pasteBody({p:WORD_NT_PLAIN,h:WORD_NT}); await until(()=>(cellOf('tt1','c11').blocks||[]).length>=3,4000); await w(200);\n"
         "const c=cellOf('tt1','c11'), bs=c.blocks||[], t=B().find(b=>b.id==='tt1');\n"
         "const ok=r.pd&&!r.bi&&bs.length===3&&bs.every(b=>b.type==='p')&&J(bs.map(runsT))===J(['칸 제목','칸 굵게','칸 번호갑'])&&bs[0].style==='h1'&&bs[1].runs.some(x=>x.b&&x.t==='굵게')&&!bs[2].list"
         "&&t.rows.length===2&&t.rows.every(x=>x.cells.length===2)&&J(B().filter(b=>b.id!=='tt1'))===body0;\n"
         "await undo(1); const back=J(B())===b0; await esc();\n"
         "return (ok&&back)||J({r,bs,rows:t&&t.rows.map(x=>x.cells.length),back});"),
    step("W3 글 상자(PB '글상자' 끝)에 표가 든 Word HTML paste → 상자 안 문단만(표 칸 글 '병합 머리' · '가' · '나' 도 문단) · 첫 문단 = '글상자워드 제목' · 본문 표 · 개체 수 그대로 · 실행 취소 한 번",
         "await esc(); const body=await boxCaret('PB'); if(!body) return 'no .pg-obj-body'; const b0=J(B()), o0=J(O()), n0=O().length, t0=tables().length;\n"
         "const r=await pasteBody({p:WORD_PLAIN,h:WORD}); await until(()=>((O().find(o=>o.id==='PB')||{}).blocks||[]).length>=5,4000); await w(200);\n"
         "const bs=(O().find(o=>o.id==='PB')||{}).blocks||[], tx=bs.map(runsT);\n"
         "const ok=r.pd&&!r.bi&&bs.every(b=>b.type==='p')&&tx[0]==='글상자워드 제목'&&tx[tx.length-1]==='끝 문장'&&['병합 머리','가','나','번호 하나','글머리 둘'].every(x=>tx.includes(x))&&bs.some(b=>(b.runs||[]).some(x=>x.b&&x.t==='굵게'))&&bs.some(b=>(b.runs||[]).some(x=>x.c==='#C00000'&&x.t==='빨강'))&&O().length===n0&&tables().length===t0&&J(B())===b0;\n"
         "await undo(1); const back=J(O())===o0&&J(B())===b0; await esc();\n"
         "return (ok&&back)||J({r,tx,types:bs.map(b=>b.type),n:O().length,n0,back});"),
    step("W3a (격자 회귀) 표 칸 c11 하나에 HTML 없이 탭 글 '가\\t나\\n다\\t라' paste → 격자(c11 가 · c12 나 · c21 다 · c22 라 · 행 2 그대로) · 실행 취소 한 번",
         "await esc(); S.csel=null; const host=await cellCaret('c11',false); if(!host) return 'no cell host'; const b0=J(B());\n"
         "const r=await pasteBody({p:'가\\t나\\n다\\t라'}); await w(300); const g=['c11','c12','c21','c22'].map(id=>(cellOf('tt1',id).blocks||[]).map(runsT).join('|')); const t=B().find(b=>b.id==='tt1');\n"
         "const ok=r.pd&&!r.bi&&J(g)===J(['가','나','다','라'])&&t.rows.length===2&&t.rows.every(x=>x.cells.length===2);\n"
         "await undo(1); const back=J(B())===b0; S.csel=null; await esc();\n"
         "return (ok&&back)||J({r,g,rows:t&&t.rows.length,back});"),
    step("W3b (격자 회귀) 칸 범위 c11:c22(2×2)를 고른 채 목록 HTML(ol) + 탭 글 '1.\\t가\\n2.\\t나' paste → 격자(c11 1. · c12 가 · c21 2. · c22 나 · 행 2 그대로 · 목록 문단 아님) · 실행 취소 한 번",
         "await esc(); const host=await cellCaret('c11',false); if(!host) return 'no cell host'; S.csel={tid:'tt1',ids:['c11','c12','c21','c22'],a:'c11'}; const b0=J(B());\n"
         "const r=await pasteBody({p:'1.\\t가\\n2.\\t나',h:'<meta charset=\"utf-8\"><ol><li>가</li><li>나</li></ol>'}); await w(300);\n"
         "const cs=['c11','c12','c21','c22'].map(id=>cellOf('tt1',id).blocks||[]), g=cs.map(bs=>bs.map(runsT).join('|')); const t=B().find(b=>b.id==='tt1');\n"
         "const ok=r.pd&&!r.bi&&J(g)===J(['1.','가','2.','나'])&&cs.every(bs=>bs.every(b=>!b.list))&&t.rows.length===2&&t.rows.every(x=>x.cells.length===2);\n"
         "S.csel=null; await undo(1); const back=J(B())===b0; S.csel=null; await esc();\n"
         "return (ok&&back)||J({r,g,lists:cs.map(bs=>bs.map(b=>b.list||null)),rows:t&&t.rows.length,back});"),
    step("W4 Ctrl+Shift+V 뒤 Word HTML paste → 글만(문단 셋 · 제목/목록/표/서식 없음 · 화면이 막지 않고 본문 글 붙여넣기 길) · 실행 취소 한 번",
         "await esc(); await caretIn('wE',0); const b0=J(B()), t0=tables().length; shiftV(); const r=await pasteBody({p:WORD_PLAIN,h:WORD}); await w(300);\n"
         "const reg=between('w02','w03')||[]; const got=CJ(SI(reg)), exp=CJ(" + json.dumps(EXP_W4, ensure_ascii=False) + ");\n"
         "await undo(1); const back=J(B())===b0;\n"
         "return (!r.pd&&r.bi&&got===exp&&tables().length===t0&&back)||J({r,got:SI(reg),back});"),
    step("W5 서식 없는 HTML(글꼴 하나뿐 - 기본 글꼴로 빠져 rich 아님) → 옛 글 붙여넣기(화면이 막지 않음 · beforeinput 길) · w02 앞에 '평범한 글' · 블록 수 그대로 · 실행 취소",
         "await esc(); await caretIn('w02',0); const b0=J(B()), n0=B().length; const r=await pasteBody({p:'평범한 글',h:PLAIN_HTML}); await w(300);\n"
         "const t=runsT(B().find(b=>b.id==='w02')||{}), n1=B().length; await undo(1); const back=J(B())===b0;\n"
         "return (!r.pd&&r.bi&&t==='평범한 글둘째 문단'&&n1===n0&&back)||J({r,t,n0,n1,back});"),
    step("W6 웹 HTML 목록(ol · ul · 안쪽 ul) → 번호 L0 · 글머리 L0 · 글머리 L1 · 실행 취소",
         "await esc(); await caretIn('wE',0); const b0=J(B()); const pd=await pasteEv({p:'웹 번호\\n웹 글머리\\n안쪽',h:WEB_LIST}); await until(()=>(between('w02','w03')||[]).length>=3,4000); await w(200);\n"
         "const reg=between('w02','w03')||[]; const got=CJ(SI(reg)), exp=CJ(" + json.dumps(EXP_W6, ensure_ascii=False) + ");\n"
         "await undo(1); const back=J(B())===b0;\n"
         "return (pd&&got===exp&&back)||J({pd,got:SI(reg),back});"),
    step("W7 Word 그림(file://…msohtmlclip…clip_image002 · VML 쪽 clip_image001 은 무시) → /api/clip-file 한 번 {deck, text = sha256(끝 줄바꿈 뺀 글), urls = [clip_image002]} · 응답 srcs → 그림 블록(src 바뀜 · 너비 128px = 33.9mm) + 뒤 빈 문단 · 실행 취소",
         "await esc(); await caretIn('wE',0); const b0=J(B()); reset('/api/clip-file'); window.__R['/api/clip-file']=(b)=>({ok:true,srcs:{[IMG2]:'assets/images/t.png'}});\n"
         "const pd=await pasteEv({p:WORD_IMG_PLAIN,h:WORD_IMG}); await until(()=>(between('w02','w03')||[]).some(b=>b.type==='image'),6000); await w(200);\n"
         "const cs=calls('/api/clip-file'), c0=(cs[0]||{}).b||{}, h=await sha(norm(WORD_IMG_PLAIN)); const reg=between('w02','w03')||[];\n"
         "const exp=CJ([{type:'p',runs:[{t:'그림 위 글'}]},{type:'image',src:'assets/images/t.png',w:33.9},{type:'p',runs:[]}]);\n"
         "const ok=pd&&cs.length===1&&c0.deck==='" + DECK + "'&&c0.text===h&&J(c0.urls)===J([IMG2])&&J(Object.keys(c0).sort())===J(['deck','text','urls'])&&CJ(SI(reg))===exp;\n"
         "window.__R['/api/clip-file']={ok:false,reason:'nomatch'}; await undo(1); const back=J(B())===b0;\n"
         "return (ok&&back)||J({pd,cs:cs.map(x=>x.b),h,reg:SI(reg),back});"),
    step("W7b /api/clip-file 응답 nomatch → 그림만 빠지고 글 문단 하나(wE) · 알림 '그림 1개는 가져오지 못했습니다' · 실행 취소",
         "await esc(); await caretIn('wE',0); const b0=J(B()); reset('/api/clip-file'); window.__R['/api/clip-file']={ok:false,reason:'nomatch'};\n"
         "const pd=await pasteEv({p:WORD_IMG_PLAIN,h:WORD_IMG}); await until(()=>/그림 1개는 가져오지 못했습니다/.test(toastT()),4000); await w(200);\n"
         "const reg=between('w02','w03')||[], tt=toastT(), n=calls('/api/clip-file').length;\n"
         "await undo(1); const back=J(B())===b0;\n"
         "return (pd&&n===1&&CJ(SI(reg))===CJ([{type:'p',runs:[{t:'그림 위 글'}]}])&&reg[0].id==='wE'&&/그림 1개는 가져오지 못했습니다/.test(tt)&&back)||J({pd,n,reg:SI(reg),tt,back});"),
    step("W8 data: 그림(png 40×30) → /api/image 로 올림(본문 type image/png · data = 그 base64) · 그림 블록 src = 올린 응답 src(data: 아님) · 너비 10.6mm · 앞 문단 굵게 · 실행 취소",
         "await esc(); await caretIn('wE',0); const b0=J(B()); reset('/api/image');\n"
         "const cv=document.createElement('canvas'); cv.width=40; cv.height=30; const g=cv.getContext('2d'); g.fillStyle='#3d55cc'; g.fillRect(0,0,40,30); const DU=cv.toDataURL('image/png');\n"
         "const H='<p><b>데이터 그림</b></p><p><img src=\"'+DU+'\" width=\"40\" height=\"30\"></p>';\n"
         "const pd=await pasteEv({p:'데이터 그림',h:H}); await until(()=>(between('w02','w03')||[]).some(b=>b.type==='image'),10000); await w(300);\n"
         "const cs=calls('/api/image'), c0=cs[0]||{}, up=(c0.res||{}).src, reg=between('w02','w03')||[], im=reg.find(b=>b.type==='image')||{};\n"
         "const exp=CJ([{type:'p',runs:[{t:'데이터 그림',b:true}]},{type:'image',src:up,w:10.6},{type:'p',runs:[]}]);\n"
         "const ok=pd&&cs.length===1&&(c0.b||{}).type==='image/png'&&(c0.b||{}).data===DU.split(',')[1]&&!!up&&!/^data:/.test(up)&&CJ(SI(reg))===exp;\n"
         "await undo(1); const back=J(B())===b0;\n"
         "return (ok&&back)||J({pd,n:cs.length,type:(c0.b||{}).type,up,src:String(im.src||'').slice(0,40),reg:SI(reg).map(b=>b.type),back});"),
    step("W9 본문 범위(k1 앞 ~ k5 끝) copy → 막음 · text/html 에 <h1>C제목</h1> · <ul><li>…</ul><ol><li>…</ol> · 병합 칸 colspan 2 + 채움 · <b>굵게</b> · 색 span · data-nexa-page(= 원본 블록 그대로 · id 포함) · data-nexa-base · text/plain = 줄/탭 · 문서 그대로",
         "await esc(); S.csel=null; const b0=J(B()); E.ed.focus(); E.ed.select({id:'k1',off:0},{id:'k5',off:4}); await w(250);\n"
         "const c=await copyEv(); const m=/data-nexa-page=\"([^\"]*)\"/.exec(c.h); let dec=null; try{dec=JSON.parse(decodeURIComponent(m[1]));}catch(e){}\n"
         "const src=B().filter(b=>" + json.dumps(SRC_IDS) + ".includes(b.id));\n"
         "const ok=c.pd&&/<h1>C제목<\\/h1>/.test(c.h)&&c.h.includes('<ul><li>항목 가</li></ul><ol><li>항목 나</li></ol><table')&&/<td colspan=\"2\"[^>]*background:#D9E2F3[^>]*>/.test(c.h)"
         "&&c.h.includes('<p>보통 <b>굵게</b> <span style=\"color:#C00000\">빨강</span></p>')&&/data-nexa-base=\"https?:\\/\\/[^\"]+\"/.test(c.h)&&!!dec&&CJ(dec)===CJ(src)"
         "&&c.p===" + json.dumps(COPY_PLAIN, ensure_ascii=False) + "&&J(B())===b0;\n"
         "window.__WC=c;\n"
         "return ok||J({pd:c.pd,p:c.p,h:c.h.slice(0,1500),dec:!!dec});"),
    step("W10 같은 범위 cut → text/html 에 data-nexa-page · 고른 글 · 표가 지워짐(블록 6 → 1) · 실행 취소 한 번에 제자리",
         "await esc(); S.csel=null; const b0=J(B()), n0=B().length; E.ed.focus(); E.ed.select({id:'k1',off:0},{id:'k5',off:4}); await w(250);\n"
         "const c=await copyEv('cut'); await w(200); const n1=B().length, all=J(B());\n"
         "const gone=['C제목','항목 가','항목 나','머리 병합','굵게','복사 끝'].every(t=>!all.includes(t))&&!B().some(b=>b.id==='kt');\n"
         "await undo(1); const back=J(B())===b0;\n"
         "return (c.pd&&/data-nexa-page=\"/.test(c.h)&&gone&&n1===n0-5&&back)||J({pd:c.pd,n0,n1,gone,back});"),
    step("W11 W9 의 복사를 같은 문서 빈 문단(wE)에 paste → 블록 그대로(id 만 새로 · 제목 · 목록 · 병합 표 · 굵게/색) · /api/clip-file · /api/image 안 부름 · 실행 취소 한 번",
         "const c=window.__WC; if(!c||!c.h) return 'W9 복사 없음'; await esc(); await caretIn('wE',0); const b0=J(B()); reset('/api/clip-file'); reset('/api/image');\n"
         "const src=B().filter(b=>" + json.dumps(SRC_IDS) + ".includes(b.id));\n"
         "const pd=await pasteEv({p:c.p,h:c.h}); await until(()=>(between('w02','w03')||[]).length>=6,4000); await w(200);\n"
         "const reg=between('w02','w03')||[]; const ids=JSON.stringify(reg).match(/\"id\":\"[^\"]+\"/g)||[]; const srcIds=JSON.stringify(src).match(/\"id\":\"[^\"]+\"/g)||[];\n"
         "const fresh=ids.filter(x=>srcIds.includes(x)).length===0;\n"
         "const ok=pd&&CJ(SI(reg))===CJ(SI(src))&&reg[0].id==='wE'&&fresh&&calls('/api/clip-file').length===0&&calls('/api/image').length===0;\n"
         "await undo(1); const back=J(B())===b0;\n"
         "return (ok&&back)||J({pd,fresh,got:SI(reg),back});"),
    step("W12 (80fad7c) Word 에서 그림만 복사(html = file:// img 하나 · image/png File 하나 · 글 없음) → 서식 붙여넣기가 그림 받기 길(pasteImageFiles)로 넘김: /api/clip-file 안 부름 · PowerPoint 도형 판정 /api/clip-paste 한 번 {deck, png}(응답 none) → /api/image 한 번 · 새 그림 블록 1개(src = 올린 응답 src · 너비 = 120px 의 mm 32 · 본문 너비 이하) · 알림 '그림을 넣었습니다' · 실행 취소 한 번",
         "await esc(); await caretIn('w02',2); const b0=J(B()); const ids0=B().map(b=>b.id); reset('/api/clip-file'); reset('/api/clip-paste'); reset('/api/image'); window.__R['/api/clip-paste']={ok:false,reason:'none'};\n"
         "const cv=document.createElement('canvas'); cv.width=120; cv.height=60; const g=cv.getContext('2d'); g.fillStyle='#c33'; g.fillRect(0,0,120,60); const blob=await new Promise(r=>cv.toBlob(r,'image/png')); const file=new File([blob],'image.png',{type:'image/png'});\n"
         "const H='<html><body><!--StartFragment--><img src=\"file:///C:/Users/x/AppData/Local/Temp/msohtmlclip1/01/clip_image001.png\"><!--EndFragment--></body></html>';\n"
         "const pd=await pasteEv({f:[file],p:'',h:H}); await until(()=>B().some(b=>b.type==='image'&&!ids0.includes(b.id)),10000); await w(300);\n"
         "const nw=B().filter(b=>!ids0.includes(b.id)), im=nw.find(b=>b.type==='image')||{}, up=((calls('/api/image')[0]||{}).res||{}).src, cp=calls('/api/clip-paste'), c0=(cp[0]||{}).b||{};\n"
         "const okW=im.w===Math.min(S.box.cw,32), tt=toastT();\n"
         "const ok=pd&&nw.filter(b=>b.type==='image').length===1&&!!up&&im.src===up&&okW&&calls('/api/clip-file').length===0&&calls('/api/image').length===1&&cp.length===1&&c0.deck==='" + DECK + "'&&/^[0-9a-f]{64}$/.test(c0.png||'')&&/그림을 넣었습니다/.test(tt);\n"
         "await undo(1); const back=J(B())===b0;\n"
         "return (ok&&back)||J({pd,nw:SI(nw),up,okW,cw:S.box&&S.box.cw,clipFile:calls('/api/clip-file').length,img:calls('/api/image').length,cp:cp.map(x=>x.b&&Object.keys(x.b)),tt,back});"),
    step("(쪽 끝) 늦춰 저장이 끝날 때까지 기다림(S.dirty 풀림 - beforeunload 경고 방지)",
         "const ok=await until(()=>!S.dirty&&!S.saving,15000); return ok?true:'dirty 가 풀리지 않음';"),
]

SCN = {
    "base": BASE,
    "pages": [
        {"url": "/studio/#tbltest/1", "wait": 2500, "steps": [{"name": "클립 워드 시험 문서 만들기(페이지 " + DECK + " - zzcmpage 를 본뜸)", "js": MAKE}]},
        {"url": "/studio/page.html?deck=" + DECK, "wait": 2500, "steps": S1},
    ],
}

if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "clipword_ui_test.json")
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        json.dump(SCN, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print(out, sum(len(p["steps"]) for p in SCN["pages"]), "단계")
