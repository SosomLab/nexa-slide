# pgword_ui_test.json 만들기(0.25.214 페이지 표 → Word 서식 · 61d9af8) - clipx_test 의 준비 · 도우미를 빌려 덱 이름만 바꾼다
import json
from pathlib import Path

SC = Path(__file__).resolve().parents[4] / "studio" / "tests" / "scenarios"
src = json.loads((SC / "clipx_test.json").read_text(encoding="utf-8"))
REN = [("zclippage", "zpgwpage"), ("zclipsheet", "zpgwsheet"), ("zclips", "zpgwslide")]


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
PPRE = pre("⑩g", "\n\nawait esc(); await caretIn('b02',0);")
XPRE = pre("⑩h", "await focusG(19,4);")

P = lambda i, t, **k: {"id": i, "type": "p", **k, "runs": t}  # noqa: E731
C = lambda i, runs, **k: {"id": i, **k, "blocks": [P("q" + i, runs)]}  # noqa: E731
TW = {"id": "tw", "type": "table", "cols": [30, 70], "rows": [
    {"id": "r0", "head": True, "cells": [C("h1", [{"t": "머리 1"}]), C("h2", [{"t": "머리 2"}])]},
    {"id": "r1", "h": 12, "cells": [C("m11", [{"t": "굵빨", "b": True, "c": "#C00000"}], fill="#FFEEAA"),
                                    {"id": "m12", "border": {"bottom": "thick"}, "blocks": [P("qm12", [{"t": "오른쪽"}], align="right")]}]},
    {"id": "r2", "cells": [C("m21", [{"t": "합친 칸"}], colspan=2)]}]}
BLOCKS = [P("w01", [{"t": "표 앞"}]), TW, P("w02", [{"t": "표 뒤"}])]
make = ren(step("클립 시험 문서 만들기"))
cut = make.rindex("return ")
make = make[:cut] + "const tp2=await (await fetch('/api/deck/zzcmpage')).json(); const pw={...tp2,id:'zpgword',title:'표 → Word',blocks:%s,objects:[]}; delete pw.version; const d2=await put('zpgword',pw);\n" % json.dumps(BLOCKS, ensure_ascii=False) + make[cut:].replace("return (a===200", "return (d2===200&&a===200")

HELP = r"""
const SI=(o)=>JSON.parse(JSON.stringify(o,(k,v)=>k==='id'?undefined:v));
const cellCaret=async(cid,end)=>{const td=q('#ed [data-id="'+cid+'"]');const host=(td&&td.querySelector('.pg-cell'))||td;if(!host)return null;host.focus();const pp=host.querySelector('[data-id]')||host;const rg=document.createRange();rg.selectNodeContents(pp);rg.collapse(!end);getSelection().removeAllRanges();getSelection().addRange(rg);document.dispatchEvent(new Event('selectionchange'));await w(300);return host;};
const tblOf=(h)=>{const m=/<table[\s\S]*<\/table>/i.exec(h||'');return m?m[0]:'';};
const wHtml=async()=>{const ok=await until(()=>(window.__W||[]).some(a=>a&&a[0]&&a[0].types&&a[0].types.includes('text/html')),6000);if(!ok)return '';const it=window.__W.filter(a=>a&&a[0]&&a[0].types.includes('text/html')).pop()[0];return await (await it.getType('text/html')).text();};
const need=(h)=>({border:/border-(top|bottom|left|right):[\d.]+pt solid/.test(h),bg:/background:#f0f0f0/i.test(h),bgcolor:/bgcolor="#?f0f0f0"/i.test(h)&&/bgcolor="#?ffeeaa"/i.test(h),pt:/width:[\d.]+pt/.test(h),bold:/font-weight:bold/.test(h),colspan:/colspan="2"/.test(h),thick:/border-bottom:1\.5pt solid/.test(h),right:/text-align:right/.test(h),red:/color:#c00000/i.test(h),rowh:/<tr style="height:[\d.]+pt"/.test(h),fe:/mso-fareast-font-family/.test(h)});
const allOk=(n)=>Object.values(n).every(Boolean);
const IDS=['h1','h2','m11','m12','m21'];
const copyCells=async()=>{await esc(); await caretIn('w01',0); window.__W=[]; S.csel={tid:'tw',ids:IDS,a:'h1'}; const c=await copyEv(); S.csel=null; const wh=await wHtml(); return {c,wh};};
const copyBody=async()=>{await esc(); E.ed.focus(); E.ed.select({id:'w01',off:0},{id:'w02',off:3}); await w(250); window.__W=[]; const c=await copyEv(); return c;};
const firstDiff=(a,b)=>{let i=0;while(i<a.length&&a[i]===b[i])i++;return i>=a.length&&i>=b.length?-1:i;};
const norm2=(h)=>h.replace(/\sdata-[\w-]+="[^"]*"/g,'');
"""
PG_STEPS = [
    ("① 표 전체를 칸 범위로 복사(S.csel 길) → text/html 표에 선(pt solid) · 머리 바탕 #f0f0f0 + bgcolor · 칸 채움 bgcolor · 너비 pt · 머리 굵게 · colspan · 굵은 아래선 1.5pt · 오른쪽 맞춤 · 글자색 · 행 높이 · mso-fareast · async 로 다시 쓴 html(__W)도 같은 표",
     r"""const {c,wh}=await copyCells(); const n=need(c.h), nw=need(wh); const same=norm2(tblOf(c.h))===norm2(tblOf(wh));
localStorage.setItem('pgw214',J({h:c.h,p:c.p}));
return (c.pd&&allOk(n)&&allOk(nw)&&same)||J({pd:c.pd,n,nw,same,len:[c.h.length,wh.length],d:firstDiff(norm2(tblOf(c.h)),norm2(tblOf(wh)))});"""),
    ("② 표 앞뒤 문단까지 본문 범위로 복사 → 같은 서식 항목 · 두 길의 표 HTML 이 같은 꼴(data-* 표식만 빼고 같음)",
     r"""const a=(await copyCells()).c; const b=await copyBody(); const ta=norm2(tblOf(a.h)), tb=norm2(tblOf(b.h)); const n=need(b.h); const d=firstDiff(ta,tb);
return (b.pd&&allOk(n)&&ta.length>0&&d===-1)||J({pd:b.pd,n,len:[ta.length,tb.length],d,a:ta.slice(Math.max(0,d-80),d+120),b:tb.slice(Math.max(0,d-80),d+120)});"""),
    ("③ 본문 범위 복사를 페이지 본문(w02 끝)에 다시 붙이면 표 블록이 서식째 되살아남(머리 행 · 채움 · 굵은 아래선 · 합친 칸 · 행 높이 · 맞춤) · 실행 취소",
     r"""const b=await copyBody(); const t0=JSON.parse(J(tables().find(t=>t.id==='tw'))), n0=tables().length; await esc(); await caretIn('w02',3); const r=await pasteBody({p:b.p,h:b.h}); await w(400);
const nt=tables().filter(t=>t.id!=='tw'); const t1=nt[0]; const same=t1&&J(SI(t1))===J(SI(t0)); let k=0; while(k<3&&tables().length!==n0){await undo();k++;}
return (r.pd&&nt.length===1&&same&&tables().length===n0)||J({r,n:nt.length,t0:SI(t0),t1:t1&&SI(t1),k});"""),
    ("④ 칸 범위 복사를 표 칸(m21) 안에 붙이면 전처럼 글 격자(표 안에 표가 생기지 않음 · 표 수 그대로) · 실행 취소",
     r"""const {c}=await copyCells(); const n0=tables().length, b0=J(B()); await esc(); const host=await cellCaret('m21',false); if(!host) return 'no cell'; const r=await pasteBody({p:c.p,h:c.h}); await w(400);
const t=tables().find(x=>x.id==='tw'), nested=J(t.rows).includes('"type":"table"'), m21=J((t.rows[2]||{}).cells||[]); const ok=tables().length===n0&&!nested&&/머리 1/.test(m21);
let k=0; while(k<4&&J(B())!==b0){await undo();k++;}
return (r.pd&&ok&&J(B())===b0)||J({r,n:[n0,tables().length],nested,m21,k,back:J(B())===b0});"""),
    ("⑤ 칸 범위 복사 HTML 을 공용 읽기(NexaClip.htmlTable - 슬라이드 · 시트가 쓰는 것)로 → 3행 × 2열 · 합친 칸 cs 2 · 머리 바탕 #F0F0F0 · 굵게 · 칸 채움 #FFEEAA · 글자색 #C00000 · 오른쪽 맞춤",
     r"""const {h}=JSON.parse(localStorage.getItem('pgw214')||'{}'); const tb=NexaClip.htmlTable(h); if(!tb) return 'no table';
const g=tb.rows, c=(r,i)=>(g[r]||[])[i]||{}; const up=(v)=>String(v||'').toUpperCase();
const ok=g.length===3&&g[0].length===2&&c(2,0).cs===2&&up(c(0,0).bg)==='#F0F0F0'&&c(0,0).b&&up(c(1,0).bg)==='#FFEEAA'&&up(c(1,0).c)==='#C00000'&&c(1,1).al==='right';
return ok||J({n:g.length,rows:g.map(r=>r.map(x=>x&&{t:x.t,bg:x.bg,b:x.b,c:x.c,al:x.al,cs:x.cs}))});"""),
    ("⑤b 칸 안 여러 문단(보통 문단 · 맞춤 같음) → 한 <p> 에 <br style=mso-data-placement:same-cell> 로 이음(Excel 한 칸 · DP-P91) · 목록이 섞인 칸 · 맞춤이 다른 칸은 문단 그대로 · htmlTable 은 줄바꿈으로 · 페이지에 되붙이면 문단 3개 그대로 · 실행 취소",
     r"""const P=(i,t,k)=>Object.assign({id:i,type:'p',runs:[{t}]},k||{}); const C=(i,ps)=>({id:i,blocks:ps});
const t={id:'tq',type:'table',cols:[34,33,33],rows:[{id:'q0',cells:[C('qa',[P('qa1','1-2'),P('qa2','둘',{runs:[{t:'둘',b:true}]}),P('qa3','셋')]),C('qb',[P('qb1','가'),P('qb2','나',{list:{kind:'bullet',level:0}})]),C('qc',[P('qc1','왼'),P('qc2','오',{align:'right'})])]}]};
const h=NexaRich.toHtml([P('qx','앞'),t],{}); const tds=(tblOf(h).match(/<td[^>]*>[\s\S]*?<\/td>/g)||[]);
const SC='<br style="mso-data-placement:same-cell">', a=tds[0]||'', b=tds[1]||'', c=tds[2]||'';
const one=(a.match(/<p[ >]/g)||[]).length===1&&a.split(SC).length===3&&/<b>둘<\/b>/.test(a), mixB=!b.includes(SC)&&/<li/.test(b), mixC=!c.includes(SC)&&(c.match(/<p[ >]/g)||[]).length===2;
const g=(NexaClip.htmlTable(h)||{rows:[[]]}).rows[0]||[]; const ht=(g[0]||{}).t==='1-2\n둘\n셋';
const n0=tables().length; await esc(); await caretIn('w02',3); const r=await pasteBody({p:'',h}); await w(400);
const nt=tables().filter(x=>x.id!=='tw'), cb=((((nt[0]||{}).rows||[])[0]||{}).cells||[])[0]||{}; const back=(cb.blocks||[]).map(x=>x.runs.map(y=>y.t).join('')).join('|')==='1-2|둘|셋';
let k=0; while(k<3&&tables().length!==n0){await undo();k++;}
return (one&&mixB&&mixC&&ht&&r.pd&&back&&tables().length===n0)||J({one,mixB,mixC,ht,g0:g[0],pd:r.pd,back,cb:(cb.blocks||[]).length,a:a.replace(/ style="[^"]*"/g,'').slice(0,300),b:b.replace(/ style="[^"]*"/g,'').slice(0,200),c:c.replace(/ style="[^"]*"/g,'').slice(0,200)});"""),
]
SL_STEP = ("⑥ 슬라이드에 붙이면 표 객체 3×2 · 합친 칸 · 머리 칸 채움 · 굵게 · 칸 채움 #FFEEAA · 그 칸만 글자색 #C00000(표 전체 글자색 아님 - 0.25.214 addTableObj 고침)(서식이 더 옴) · 실행 취소",
           r"""await goS(2); await esc(); const {h,p}=JSON.parse(localStorage.getItem('pgw214')||'{}'); const ids0=ids(); const pd=await pasteEv({p,h},document.body); const nw=newEls(ids0); const t=nw[0]||{};
const cell=(r,i)=>{const x=((t.rows||[])[r]||{}).cells||[];const v=x[i];return v&&typeof v==='object'?v:{v};}; const up=(v)=>String(v||'').toUpperCase();
const ok=nw.length===1&&t.type==='table-obj'&&(t.rows||[]).length===3&&J(cell(2,0).span)===J([1,2])&&up(cell(0,0).fill)==='#F0F0F0'&&cell(0,0).bold&&up(cell(1,0).fill)==='#FFEEAA'&&up(cell(1,0).color)==='#C00000'&&!(t.style||{}).color&&!cell(0,0).color;
await undo(); return (pd&&ok&&ids().length===ids0.length)||J({pd,t:{type:t.type,style:t.style,rows:(t.rows||[]).map(r=>r.cells)}});""")
SH_STEP = ("⑦ 시트(E20)에 붙이면 값 · 병합(E22:F22) · 머리 채움 · 굵게 · 칸 채움이 옴 · 실행 취소",
           r"""const {h,p}=JSON.parse(localStorage.getItem('pgw214')||'{}'); await focusG(19,4); const pd=await pasteEv({p,h},ED()); await w(300);
const C=(k)=>{const c=sh().cells[k];return c&&typeof c==='object'?c:{v:c};}; const up=(v)=>String(v||'').toUpperCase(); const mg=J(sh().merges||[]);
const got={E20:C('E20'),F20:C('F20'),E21:C('E21'),F21:C('F21'),E22:C('E22'),mg};
const ok=C('E20').v==='머리 1'&&C('F21').v==='오른쪽'&&C('E22').v==='합친 칸'&&/E22:F22/.test(mg)&&up(C('E20').fill)==='#F0F0F0'&&C('E20').b&&up(C('E21').fill)==='#FFEEAA';
let k=0; while(k<4&&C('E20').v!=null){await undo();k++;}
return (ok&&C('E20').v==null)||J({pd,got,k});""")

doc = {"base": "http://127.0.0.1:5667", "pages": [
    {"url": "/studio/#tbltest/1", "wait": 2500, "steps": [{"name": "표 → Word 시험 문서 만들기(페이지 zpgword · 슬라이드 zpgwslide · 시트 zpgwsheet)", "js": make}]},
    {"url": "/studio/page.html?deck=zpgword", "wait": 2500, "steps": [{"name": n, "js": PPRE.replace("q('.pg-obj[data-id=\"PR\"]')", "q('#ed [data-id=\"tw\"]')") + HELP + "\n" + js} for n, js in PG_STEPS]
     + [{"name": "(쪽 끝) 늦춰 저장이 끝날 때까지 기다림", "js": PPRE.replace("q('.pg-obj[data-id=\"PR\"]')", "q('#ed [data-id=\"tw\"]')") + "\nawait until(()=>!S.dirty,8000); return true;"}]},
    {"url": "/studio/#zpgwslide/2", "wait": 2500, "steps": [{"name": SL_STEP[0], "js": SPRE + "\n" + SL_STEP[1]}]},
    {"url": "/studio/sheet.html?deck=zpgwsheet", "wait": 2500, "steps": [{"name": SH_STEP[0], "js": XPRE + "\n" + SH_STEP[1]}]},
]}
out = SC / "pgword_ui_test.json"
out.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
print("ok", out)
