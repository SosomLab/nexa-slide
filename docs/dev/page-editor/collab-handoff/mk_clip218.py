# clip218_ui_test.json 만들기(0.25.218 클립보드 P2 - F7 f4b086f · F26 1445709 · F10/F11 e69312b · F9 986c074) - clipx_test 의 준비 · 도우미를 빌려 덱 이름만 바꾼다
# (본보기 = mk_clipgaps.py). 서버 PC 클립보드를 읽는 길(/api/clip-*)은 모두 가짜 응답으로 막는다(사용자 클립보드를 건드리지 않게)
import json
from pathlib import Path

SC = Path(__file__).resolve().parents[4] / "studio" / "tests" / "scenarios"
src = json.loads((SC / "clipx_test.json").read_text(encoding="utf-8"))
REN = [("zclippage", "zc8page"), ("zclipsheet", "zc8sheet"), ("zclips", "zc8slide")]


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

# 세 화면 공용 - /api/clip-* 가짜(부른 본문 기록 · window.__R[길] 로 답 - {__status} = 그 상태 코드 · {__delay} = 늦게) · 알림(#toast) 기록
COMMON = r"""
const tap=()=>{if(window.__T)return;window.__T={};window.__R={'/api/clip-paste':{ok:false,reason:'nomatch'},'/api/clip-sheet':{ok:false,reason:'nomatch'},'/api/clip-native':{ok:false,reason:'stub'},'/api/clip-xls':{ok:false,reason:'stub'},'/api/clip-file':{ok:false,reason:'nomatch'},'/api/clip-png':{ok:false,reason:'stub'}};
  const f0=window.fetch.bind(window);
  window.fetch=async(u,o)=>{const s=String(u&&u.url||u);const k=Object.keys(window.__R).find(x=>s.includes(x));if(!k)return f0(u,o);
    let b=null;try{b=JSON.parse((o||{}).body||'null');}catch(e){} (window.__T[k]=window.__T[k]||[]).push(b);
    let r=window.__R[k]; if(typeof r==='function') r=r(b); r=r||{};
    if(r.__delay) await new Promise(res=>setTimeout(res,r.__delay));
    if(r.__status) return new Response('stub',{status:r.__status});
    const o2={...r}; delete o2.__delay; return new Response(JSON.stringify(o2),{status:200,headers:{'Content-Type':'application/json'}});};};
tap();
const calls=(k)=>((window.__T||{})['/api/'+k]||[]).length; const bodies=(k)=>(window.__T||{})['/api/'+k]||[];
const nobs=()=>{if(window.__NO)return;window.__NO=[];const t=q('#toast');if(!t)return;new MutationObserver(rs=>{for(const r of rs)for(const n of r.addedNodes)window.__NO.push(n.textContent||'');}).observe(t,{childList:true});};
nobs();
const NOTE={pptIn:'PowerPoint 고유 형식은 서버 PC 에서 편집할 때만 읽힙니다',pptOut:'PowerPoint 고유 형식은 서버 PC 에서 복사할 때만 실립니다',xl:'수식은 서버 PC 에서 편집할 때만 따라옵니다',xlSlow:'수식을 제때 받지 못해 값으로 붙였습니다'};
const nN=(k)=>(window.__NO||[]).filter(s=>s.startsWith(NOTE[k])).length; const nAll=()=>({pptIn:nN('pptIn'),pptOut:nN('pptOut'),xl:nN('xl'),xlSlow:nN('xlSlow')});
const pngFile=async()=>new File([await mkPng(40,30)],'clip.png',{type:'image/png'});
const PPT_TXT='가나다라 도형 글', PPT_HTML='<html><head><meta name=ProgId content=PowerPoint.Slide><meta name=Generator content="Microsoft PowerPoint 15"></head><body><p>가나다라 도형 글</p></body></html>';
const PPT_ELS=[{type:'rect',x:100,y:100,w:240,h:90,fill:'#336699',text:'가나다라 도형 글',size:18}];
const XL_HEAD='<html xmlns:o="urn:schemas-microsoft-com:office:office" xmlns:x="urn:schemas-microsoft-com:office:excel"><head><meta name=ProgId content=Excel.Sheet><meta name=Generator content="Microsoft Excel 15"></head><body>';
const XL_RANGE={p:'엑셀가\t엑셀나\r\n12\t34\r\n',h:XL_HEAD+'<table border=0 cellpadding=0 cellspacing=0><tr><td>엑셀가</td><td>엑셀나</td></tr><tr><td align=right>12</td><td align=right>34</td></tr></table></body></html>'};
const XT='<table><tr><td>X1</td><td>X2</td></tr><tr><td>X3</td><td>X4</td></tr></table>', XTSV='X1\tX2\nX3\tX4';
const up=(v)=>String(v||'').toUpperCase(); const hasKo=(s)=>/[가-힣]/.test(String(s||''));
"""

# ---------------------------------------------------------------- 시험 덱
SLIDE = {"id": "zc8slide", "title": "클립 218 슬라이드", "slides": [
    {"id": "s1", "elements": [
        {"id": "ta", "type": "table-obj", "x": 40, "y": 40, "w": 300, "h": 80, "cols": [{"w": 1}, {"w": 1}],
         "rows": [{"cells": [{"v": "T1가", "bold": True}, "T1나"]}, {"cells": ["T1다", "T1라"]}]}]},
    {"id": "s2", "elements": []}]}
P = lambda i, t, **k: {"id": i, "type": "p", **k, "runs": [{"t": t}]}  # noqa: E731
C = lambda i, t: {"id": i, "blocks": [P("q" + i, t)]}  # noqa: E731
BLOCKS = [P("p01", "첫 문단"), P("p02", "본문 문단 둘"),
          {"id": "tq", "type": "table", "cols": [50, 50], "rows": [{"id": "qr1", "cells": [C("q11", "갑"), C("q12", "을")]}, {"id": "qr2", "cells": [C("q21", "병"), C("q22", "정")]}]},
          P("p03", "끝 문단")]
OBJECTS = [{"id": "PB", "type": "shape", "shape": "rect", "anchor": "p01", "rel": "page", "x": 100, "y": 100, "w": 60, "h": 20, "line": None,
            "blocks": [{"id": "pq2", "type": "p", "runs": [{"t": "글상자"}]}]}]
SHEET = {"id": "zc8sheet", "title": "클립 218 시트", "kind": "sheet", "slides": [],
         "names": {"DN": "=S!$A$2"},
         "sheets": [
             {"id": "t01", "name": "S", "cells": {
                 "A1": 1, "A2": 2, "B1": {"f": "=A1+A2"}, "C1": {"f": "=SUM(A1:A2)"}, "E1": {"f": "=SUM(A1:A3)"},
                 "A30": {"v": "병합머리", "i": True}, "B30": "숨은칸", "A31": {"v": "밑줄칸", "u": True, "bd": {"b": "#FF0000"}}, "B31": "보통"},
              "merges": ["A30:B30"], "names": {"SN": "=A1"},
              "drawings": [{"type": "shape", "id": "SH", "shape": "rect", "at": "H2", "w": 120, "h": 50, "fill": "#FFEEAA", "line": {"c": "#333333", "w": 1}, "text": "시트 도형"}]},
             {"id": "t02", "name": "T", "cells": {"A1": {"f": "=S!A1"}, "A2": {"f": "=SUM(S!A1:A2)"}}}]}

MAKE = r"""const put=async(id,d)=>(await fetch('/api/deck/'+id,{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)})).status;
const tp=await (await fetch('/api/deck/zzcmpage')).json();
const page={...tp,id:'zc8page',title:'클립 218 페이지',blocks:%s,objects:%s}; delete page.version;
const a=await put('zc8slide',%s); const b=await put('zc8page',page); const c=await put('zc8sheet',%s);
sessionStorage.clear(); localStorage.removeItem('nexa-clip'); localStorage.removeItem('nexa-clipNative');
localStorage.setItem('nexa-clipPng','0');  // 복사 때 서버 PNG 를 건너뛴다(마지막 단계가 지운다)
sessionStorage.setItem('zc8_lang', localStorage.getItem('nexa-lang')==null?'\u0000':localStorage.getItem('nexa-lang'));
const ok=await until(async()=>document.querySelector('#deckTabs button[data-deck="zc8slide"]'),15000);
return (a===200&&b===200&&c===200&&!!ok)||JSON.stringify({a,b,c,ok:!!ok});""" % (
    json.dumps(BLOCKS, ensure_ascii=False), json.dumps(OBJECTS, ensure_ascii=False), json.dumps(SLIDE, ensure_ascii=False), json.dumps(SHEET, ensure_ascii=False))

WAIT_SAVE = ("(쪽 끝) 늦춰 저장이 끝날 때까지 기다림", r"""const ok=await until(()=>!S.dirty,15000); return ok?true:'dirty 가 풀리지 않음';""")

# ---------------------------------------------------------------- 슬라이드 - F9 c
SL_HELP = COMMON + r"""
const cv=(x)=>x&&typeof x==='object'?x.v:x; const gridOf=(t)=>(t.rows||[]).map(r=>r.cells.map(cv));
"""
SL = [
    ("②c F9 슬라이드 표 객체 ta 의 칸 (0,0) 을 고른 채 Ctrl+Alt+V [표로](HTML 표 X1..X4) → 새 요소 없음 · ta 칸이 X1 X2 / X3 X4(cellsPasteBlock) · 실행 취소 한 번에 T1가.. / 대조: 칸 없이 표만 고르면 [표로] = 새 표 객체 · 실행 취소",
     r"""await goS(1); await esc(); const ids0=ids(), g0=J(gridOf(EL('ta')));
await down('ta'); S.cell={id:'ta',set:new Set(['0,0']),anchor:[0,0]};
rdSet({'text/html':XT,'text/plain':XTSV}); altV(); const op=await until(()=>dlg(),4000); const bs=dlgBtns(); const ok0=await pick('default'); await w(400);
const g1=gridOf(EL('ta')); const nw=newEls(ids0).length;
const okA=!!op&&bs[0]==='default'&&ok0&&nw===0&&J(g1)===J([['X1','X2'],['X3','X4']]);
await undo(); const backA=J(gridOf(EL('ta')))===g0&&J(ids())===J(ids0);
await esc(); await down('ta'); S.cell=null; rdSet({'text/html':XT,'text/plain':XTSV}); altV(); const ok1=await pick('default'); await w(400);
const n2=newEls(ids0); const okB=ok1&&n2.length===1&&n2[0].type==='table-obj'&&J(gridOf(n2[0]))===J([['X1','X2'],['X3','X4']])&&J(gridOf(EL('ta')))===g0;
await undo(); const backB=J(ids())===J(ids0); await esc();
return (okA&&backA&&okB&&backB)||J({op:!!op,bs,ok0,nw,g1,backA,ok1,n2:n2.map(e=>({t:e.type,g:gridOf(e)})),backB});"""),
    WAIT_SAVE,
]

# ---------------------------------------------------------------- 페이지 - F9 a · b
PG_HELP = COMMON + r"""
const oB=(id)=>O().find(o=>o.id===id)||{}; const bTxt=(o)=>(o.blocks||[]).map(runsT).join('|');
const cellOf=(tid,cid)=>{const t=B().find(b=>b.id===tid);if(!t)return null;for(const r of t.rows)for(const c of r.cells)if(c.id===cid)return c;return null;};
const cellCaret=async(cid,end)=>{const td=q('#ed [data-id="'+cid+'"]');const host=(td&&td.querySelector('.pg-cell'))||td;if(!host)return null;host.focus();const pp=host.querySelector('[data-id]')||host;const rg=document.createRange();rg.selectNodeContents(pp);rg.collapse(!end);getSelection().removeAllRanges();getSelection().addRange(rg);document.dispatchEvent(new Event('selectionchange'));await w(300);return host;};
const boxCaret=async(id)=>{const body=oe(id)&&oe(id).querySelector('.pg-obj-body');if(!body)return null;body.focus();const tgt=body.querySelector('[data-id]')||body;const rg=document.createRange();rg.selectNodeContents(tgt);rg.collapse(false);getSelection().removeAllRanges();getSelection().addRange(rg);document.dispatchEvent(new Event('selectionchange'));await w(300);return body;};
const offBtns=()=>qa('.nxc-back .nxc-list button[disabled]').map(b=>({v:b.dataset.v,t:(b.querySelector('span')||{}).textContent||''}));
const OFF_KO='글 상자 안에는 표를 넣을 수 없습니다 - 본문을 누른 뒤 붙이세요', OFF_EN='A table cannot go inside a text box - click the body text, then paste';
"""
PG = [
    ("②a F9 페이지 표 칸(q11 '갑' 앞)에서 Ctrl+Alt+V → 창 · 꺼진 항목 없음 · [표로] → 그 칸부터 칸 글 격자(q11 X1 · q12 X2 · q21 X3 · q22 X4 · 표 수 그대로 · 표 속 표 없음 · 본문 그대로) · 실행 취소 한 번",
     r"""await esc(); const host=await cellCaret('q11',false); if(!host) return 'no cell host'; const b0=J(B()), t0=tables().length, body0=J(B().filter(b=>b.id!=='tq'));
rdSet({'text/html':XT,'text/plain':XTSV}); altV(); const op=await until(()=>dlg(),4000); const bs=dlgBtns(), off=offBtns(); const ok0=await pick('default'); await w(400);
const g=['q11','q12','q21','q22'].map(id=>(cellOf('tq',id).blocks||[]).map(b=>b.type==='p'?runsT(b):'['+b.type+']').join('|')); const t=B().find(b=>b.id==='tq');
const ok=!!op&&bs[0]==='default'&&off.length===0&&ok0&&J(g)===J(['X1','X2','X3','X4'])&&tables().length===t0&&t.rows.length===2&&t.rows.every(r=>r.cells.length===2)&&J(B().filter(b=>b.id!=='tq'))===body0;
await undo(); const back=J(B())===b0; await esc();
return (ok&&back)||J({op:!!op,bs,off,ok0,g,t:tables().length,t0,back});"""),
    ("②b F9 페이지 글 상자(PB) 안 Ctrl+Alt+V → 창이 뜸 · [표로] 꺼짐 + 까닭 '글 상자 안에는 표를 …' · 꺼진 단추를 눌러도 창 그대로 · Esc 로 닫힘 / [글로] → 상자 커서 자리에 X1.. · [그림으로] → 상자 안 그림 · 본문 · 개체 수 그대로 · 각각 실행 취소",
     r"""await esc(); let body=await boxCaret('PB'); if(!body) return 'no .pg-obj-body'; const b0=J(B()), o0=J(O()), n0=O().length, t0=tables().length;
const png=await mkPng(40,30); const RD={'text/html':XT,'text/plain':XTSV,'image/png':png};
rdSet(RD); altV(); const op=await until(()=>dlg(),4000); const bs=dlgBtns(), off=offBtns();
const ob=q('.nxc-back .nxc-list button[disabled]'); if(ob) ob.click(); await w(300); const still=!!dlg(); KD('Escape'); await w(400); const closed=!dlg();
const okDlg=!!op&&bs.includes('default')&&bs.includes('picture')&&bs.includes('text')&&off.length===1&&off[0].v==='default'&&off[0].t===OFF_KO&&still&&closed&&J(O())===o0;
body=await boxCaret('PB'); rdSet(RD); altV(); const okT0=await pick('text'); await w(400); const tx=bTxt(oB('PB'));
const okT=okT0&&/^글상자X1/.test(tx)&&/X4/.test(tx)&&J(B())===b0&&O().length===n0&&tables().length===t0;
let k=0; while(k<3&&J(O())!==o0){await undo();k++;} const backT=J(O())===o0;
body=await boxCaret('PB'); rdSet(RD); altV(); const okP0=await pick('picture'); await until(()=>J(oB('PB'))!==J(JSON.parse(o0).find(o=>o.id==='PB')),6000); await w(400);
const pj=J(oB('PB')); const okP=okP0&&pj!==J(JSON.parse(o0).find(o=>o.id==='PB'))&&/assets\/|\.png/.test(pj)&&J(B())===b0&&O().length===n0;
k=0; while(k<3&&J(O())!==o0){await undo();k++;} const backP=J(O())===o0; await esc();
return (okDlg&&okT&&backT&&okP&&backP)||J({op:!!op,bs,off,still,closed,okT0,tx,backT,okP0,pj:pj.slice(0,400),backP,n:O().length,n0});"""),
    ("(쪽 끝) 늦춰 저장이 끝날 때까지 기다림", r"""await until(()=>!S.dirty,8000); return true;"""),
]
PG_EN = [
    # 0.25.221 PG-172(02d9396) - page.html 번역 범위에 #toast · .nxc-back(골라 붙여넣기 창)을 더해 창 글도 번역된다 → 뒤집음(의도한 변경 - 전에는 '까닭이 한국어 그대로'를 판정)
    ("②e F9 영어 화면(page.html?lang=en) 글 상자 Ctrl+Alt+V → 사전(i18n/en.js · I18N.t)에 영어 까닭 · 화면 창의 꺼진 항목 까닭도 영어(PG-172 - 번역 범위에 .nxc-back) · 창에 한글 없음 · 표시 언어 되돌림",
     r"""const eff=window.I18N&&I18N.effective(), tEN=window.I18N?I18N.t(OFF_KO):'', scoped=!!(window.I18N&&I18N.scoped);
await esc(); const body=await boxCaret('PB'); if(!body) return 'no .pg-obj-body';
rdSet({'text/html':XT,'text/plain':XTSV}); altV(); const op=await until(()=>dlg(),4000); await w(300); const off=offBtns(); const dtx=(dlg()||{}).textContent||''; KD('Escape'); await w(400);
const pv=sessionStorage.getItem('zc8_lang'); if(pv==null||pv==='\u0000') localStorage.removeItem('nexa-lang'); else localStorage.setItem('nexa-lang',pv);
const r=(off[0]||{}).t||'';
const ok=eff==='en'&&scoped&&tEN===OFF_EN&&!!op&&off.length===1&&off[0].v==='default'&&r===OFF_EN&&!hasKo(dtx);
return ok||J({eff,scoped,tEN,op:!!op,off,dialogHasKo:hasKo(dtx),dtx:dtx.slice(0,300)});"""),
]

# ---------------------------------------------------------------- 시트
SH_HELP = COMMON + r"""
const C=(k)=>{const c=sh().cells[k];return c&&typeof c==='object'?c:{v:c};};
const TC=(tab,k)=>{const s=S.deck.sheets.find(x=>x.name===tab);const c=s&&s.cells[k];return c&&typeof c==='object'?c:{v:c};};
const snap=()=>J({s:S.deck.sheets.map(s=>({c:s.cells,n:s.names||null,m:s.merges||null,d:(s.drawings||[]).length})),n:S.deck.names||null});
const undoTo=async(s0)=>{let k=0;while(k<6&&snap()!==s0){await undo();k++;}return k;};
const selR=async(r1,c1,r2,c2)=>{await focusG(r1,c1);X.selectRange({r1,c1,r2,c2});ED().focus();await w(150);};
const cutAt=async(r1,c1,r2,c2)=>{await selR(r1,c1,r2,c2);return await copyEv('cut',ED());};
const copyAt=async(r1,c1,r2,c2)=>{await selR(r1,c1,r2,c2);return await copyEv('copy',ED());};
const tab=async(i)=>{X.switchTab(i);await w(300);};
const pngPaste=async()=>{const d0=DR().length;await focusG(44,6);const f=await pngFile();await pasteEv({f:[f]},ED());await until(()=>DR().length>d0,6000);await w(200);return DR().length-d0;};
const xlPaste=async(ms)=>{await focusG(49,1);await pasteEv(XL_RANGE,ED());await until(()=>C('B50').v==='엑셀가',ms||4000);await w(200);return C('B50').v==='엑셀가'&&String(C('C51').v)==='34';};
const nativeCopy=async()=>{const n0=calls('clip-native');await copyAt(29,0,30,1);await until(()=>calls('clip-native')>n0,2500);await w(250);return calls('clip-native')-n0;};
"""
SH1 = [
    ("①a F7 (준비 확인) 탭 S · T · 이름 정의(시트 SN · 문서 DN)가 실림 · B1 =A1+A2 값 3",
     r"""await tab(0); const ok=sh().name==='S'&&S.deck.sheets.length===2&&(sh().names||{}).SN==='=A1'&&(S.deck.names||{}).DN==='=S!$A$2'&&C('B1').f==='=A1+A2'&&C('B1').v===3&&TC('T','A1').f==='=S!A1';
return ok||J({name:sh().name,n:S.deck.sheets.length,SN:sh().names,DN:S.deck.names,B1:C('B1'),TA1:TC('T','A1')});"""),
    ("①b F7 A1:A2 잘라내기 → D5 붙이기 → D5 1 · D6 2 · A1 · A2 빔 · B1 =D5+D6 · C1 =SUM(D5:D6) · 값 3 그대로 · 다른 탭 T!A1 =S!D5 · T!A2 =SUM(S!D5:D6) · 시트 이름 SN =D5 · 문서 이름 DN =S!$D$6($ 도 따라감) · 실행 취소 한 번에 모두 제자리",
     r"""await tab(0); const s0=snap(); const c=await cutAt(0,0,1,0); await focusG(4,3); const pd=await pasteEv({p:c.p,h:c.h},ED()); await until(()=>C('D5').v===1,4000); await w(300);
const got={D5:C('D5').v,D6:C('D6').v,A1:C('A1').v,A2:C('A2').v,B1:C('B1'),C1:C('C1'),E1:C('E1').f,TA1:TC('T','A1').f,TA2:TC('T','A2').f,SN:(sh().names||{}).SN,DN:(S.deck.names||{}).DN};
const ok=c.pd&&got.D5===1&&got.D6===2&&got.A1==null&&got.A2==null&&got.B1.f==='=D5+D6'&&got.B1.v===3&&got.C1.f==='=SUM(D5:D6)'&&got.C1.v===3&&got.TA1==='=S!D5'&&got.TA2==='=SUM(S!D5:D6)'&&got.SN==='=D5'&&got.DN==='=S!$D$6';
await undo(); const back=snap()===s0;
return (ok&&back)||J({cut:c.pd,pd,got,back});"""),
    ("①c F7 수식 칸 자체(B1 =A1+A2)를 잘라 F1 에 → F1 =A1+A2 그대로(상대 이동 없음 - Excel) · 값 3 · B1 빔 · 실행 취소",
     r"""await tab(0); const s0=snap(); const c=await cutAt(0,1,0,1); await focusG(0,5); await pasteEv({p:c.p,h:c.h},ED()); await until(()=>C('F1').f!=null,4000); await w(300);
const got={F1:C('F1'),B1:C('B1').f}; const ok=got.F1.f==='=A1+A2'&&got.F1.v===3&&got.B1==null;
await undo(); const back=snap()===s0; return (ok&&back)||J({got,back});"""),
    ("①d F7 한계(DP) - 범위의 일부만 잘라냄: A1 하나를 D5 로 → B1 =D5+A2(칸 하나는 따라감) · C1 =SUM(A1:A2) · E1 =SUM(A1:A3) · T!A2 =SUM(S!A1:A2) 그대로(범위 전체가 잘라낸 범위 안일 때만) · 실행 취소",
     r"""await tab(0); const s0=snap(); const c=await cutAt(0,0,0,0); await focusG(4,3); await pasteEv({p:c.p,h:c.h},ED()); await until(()=>C('D5').v===1,4000); await w(300);
const got={B1:C('B1').f,C1:C('C1').f,E1:C('E1').f,TA1:TC('T','A1').f,TA2:TC('T','A2').f,SN:(sh().names||{}).SN};
const ok=got.B1==='=D5+A2'&&got.C1==='=SUM(A1:A2)'&&got.E1==='=SUM(A1:A3)'&&got.TA1==='=S!D5'&&got.TA2==='=SUM(S!A1:A2)'&&got.SN==='=D5';
await undo(); const back=snap()===s0; return (ok&&back)||J({got,back});"""),
    ("①e F7 한계(DP) - 다른 탭으로 잘라 붙이기: S!A1:A2 → T!D5 → 값은 옮겨지고(S 의 A1 · A2 빔) 참조는 따라가지 않음(S!B1 =A1+A2 · T!A1 =S!A1 · SN =A1 · DN =S!$A$2) · 실행 취소 한 번",
     r"""await tab(0); const s0=snap(); const c=await cutAt(0,0,1,0); await tab(1); await focusG(4,3); await pasteEv({p:c.p,h:c.h},ED()); await until(()=>C('D5').v===1,4000); await w(300);
const got={TD5:TC('T','D5').v,TD6:TC('T','D6').v,SA1:TC('S','A1').v,SA2:TC('S','A2').v,SB1:TC('S','B1').f,TA1:TC('T','A1').f,SN:(S.deck.sheets[0].names||{}).SN,DN:(S.deck.names||{}).DN};
const ok=got.TD5===1&&got.TD6===2&&got.SA1==null&&got.SA2==null&&got.SB1==='=A1+A2'&&got.TA1==='=S!A1'&&got.SN==='=A1'&&got.DN==='=S!$A$2';
await undo(); const back=snap()===s0; await tab(0); return (ok&&back)||J({got,back});"""),
    ("④ F26 시트 A30:B31(A30:B30 병합 · A30 기울임 · A31 밑줄 + 빨간 아래 선 · 덮인 B30 '숨은칸') 복사 → /api/clip-native 본문 els[0] = table-obj · (0,0) {v 병합머리 · italic · span [1,2]} · (0,1) 빈 글 · (1,0) {v '__밑줄칸__' · 칸 bd {B: [#FF0000, 1]}} · (1,1) 보통 · borders 키 없음(0.26.11 PG-134 ⑤ ⑥ - 칸 선 = 칸 bd · 전에는 borders [[1,0,B,#FF0000,1]])",
     r"""await tab(0); window.__T['/api/clip-native']=[]; const n=await nativeCopy(); const b=bodies('clip-native')[0]||{}; const t=(b.els||[])[0]||{};
const R=(t.rows||[]).map(r=>r.cells); const c00=(R[0]||[])[0]||{}; const c10=(R[1]||[])[0]||{};
const cbd=[]; R.forEach((r,i)=>(r||[]).forEach((x,j)=>{if(x&&typeof x==='object'&&x.bd) for(const k of Object.keys(x.bd)) cbd.push([i,j,k,up(x.bd[k][0]),...x.bd[k].slice(1)]);}));
const ok=n===1&&!!b.marker&&t.type==='table-obj'&&c00.v==='병합머리'&&c00.italic===true&&J(c00.span)===J([1,2])&&R[0][1]===''&&c10.v==='__밑줄칸__'&&R[1][1]==='보통'&&J(cbd)===J([[1,0,'B','#FF0000',1]])&&!('borders' in t);
return ok||J({n,marker:!!b.marker,type:t.type,rows:R,cbd,borders:t.borders});"""),
    # 한 번뿐인 까닭 알림(once)은 NOTICE_MS(1200ms) 뒤에 뜬다(PG-173) - 붙여넣기마다 1.6초 기다린 뒤 센다(시험 갈고리 __nxNoticeMs 는 쓰지 않는다)
    ("③a F10 받기 - 그림만 붙여넣기 · /api/clip-paste nomatch 세 번 → (1.6초 뒤) 알림 0 · 0 · 1번(PowerPoint 고유 형식은 서버 PC 에서 편집할 때만 읽힙니다 …) · 셋째의 #toast 차례 = 결과 알림('그림 1개를 … 넣었습니다') 다음에 까닭 알림 · 마지막 글이 까닭(PG-173) · 넷째는 묻지 않음(호출 3번 그대로) · 알림 1번 그대로 · 그림은 매번 들어감 · 실행 취소",
     r"""await tab(0); const s0=snap(); window.__R['/api/clip-paste']={ok:false,reason:'nomatch'}; window.__T['/api/clip-paste']=[]; const seq=[], nd=[]; let ord=null;
for(let i=0;i<4;i++){const k0=(window.__NO||[]).length; nd.push(await pngPaste()); const early=nN('pptIn'); await w(1600); seq.push([calls('clip-paste'),nN('pptIn')]);
  if(i===2){const ts=(window.__NO||[]).slice(k0), iR=ts.findIndex(s=>/^그림 1개를 .+ 넣었습니다/.test(s)), iN=ts.findIndex(s=>s.startsWith(NOTE.pptIn)); ord={ts,iR,iN,early,final:toastT(),ok:iR>=0&&iN>iR&&ts.length-1===iN&&toastT().startsWith(NOTE.pptIn)};}
  await undoTo(s0);}
const ok=J(seq)===J([[1,0],[2,0],[3,1],[3,1]])&&nd.every(v=>v===1)&&ord&&ord.ok&&snap()===s0;
return ok||J({seq,nd,ord,notes:nAll(),back:snap()===s0});"""),
    ("③b F11 수식(clip-sheet)은 PowerPoint 상태와 따로 - ③a 로 PowerPoint 붙여넣기가 꺼진 뒤에도 Excel 범위 붙여넣기는 /api/clip-sheet 를 물음 · nomatch → 값으로 붙고 (1.6초 뒤) 알림 1번(수식은 서버 PC 에서 …) · 둘째 · 셋째 nomatch 는 알림 없음 · 넷째는 묻지 않음(세 번 내리 nomatch = 다른 기기) · 실행 취소",
     r"""await tab(0); const s0=snap(); window.__R['/api/clip-sheet']={ok:false,reason:'nomatch'}; window.__T['/api/clip-sheet']=[]; const seq=[], vals=[];
for(let i=0;i<4;i++){vals.push(await xlPaste()); await w(1600); seq.push([calls('clip-sheet'),nN('xl')]); await undoTo(s0);}
const ok=J(seq)===J([[1,1],[2,1],[3,1],[3,1]])&&vals.every(Boolean)&&nN('pptIn')===1&&snap()===s0;
return ok||J({seq,vals,notes:nAll(),back:snap()===s0});"""),
    ("③c F10 보내기 - 시트 범위 복사 · /api/clip-native gone 세 번 → (1.6초 뒤) 알림 0 · 0 · 1번(… 서버 PC 에서 복사할 때만 실립니다 …) · 넷째 복사는 보내지 않음",
     r"""await tab(0); window.__R['/api/clip-native']={ok:false,reason:'gone'}; window.__R['/api/clip-xls']={ok:false,reason:'gone'}; window.__T['/api/clip-native']=[]; const seq=[];
for(let i=0;i<4;i++){await nativeCopy(); await w(1600); seq.push([calls('clip-native'),nN('pptOut')]);}
await focusG(0,0); const ok=J(seq)===J([[1,0],[2,0],[3,1],[3,1]]);
return ok||J({seq,notes:nAll()});"""),
    WAIT_SAVE,
]
SH_PLATFORM = [
    ("③d F10 · F11 플랫폼(서버가 Windows 아님 - reason platform · off) - 그림 붙여넣기 · Excel 붙여넣기 · 범위 복사 각 두 번 → (1.6초 뒤) 알림 pptIn · xl · pptOut 각 1번 · 둘째는 묻지 않음(각 호출 1번) · 값 · 그림은 들어감 · 실행 취소",
     r"""await tab(0); const s0=snap(); const PF={ok:false,reason:'platform',off:true}; window.__R['/api/clip-paste']=PF; window.__R['/api/clip-sheet']=PF; window.__R['/api/clip-native']=PF;
const r=[]; for(let i=0;i<2;i++){const a=await pngPaste(); await undoTo(s0); const b=await xlPaste(); await undoTo(s0); await nativeCopy(); await w(1600); r.push({a,b,cp:calls('clip-paste'),cs:calls('clip-sheet'),cn:calls('clip-native'),...nAll()});}
await focusG(0,0); const e={a:1,b:true,cp:1,cs:1,cn:1,pptIn:1,pptOut:1,xl:1,xlSlow:0};
const ok=J(r[0])===J(e)&&J(r[1])===J(e)&&snap()===s0;
return ok||J({r,back:snap()===s0});"""),
    WAIT_SAVE,
]
SH_404 = [
    ("③e F10 · F11 허브(404) - 세 길 모두 404 → 알림 없음 · 둘째부터 묻지 않음(각 호출 1번) · 그림 · 값은 들어감 · 실행 취소",
     r"""await tab(0); const s0=snap(); const NF={__status:404}; window.__R['/api/clip-paste']=NF; window.__R['/api/clip-sheet']=NF; window.__R['/api/clip-native']=NF;
const r=[]; for(let i=0;i<2;i++){const a=await pngPaste(); await undoTo(s0); const b=await xlPaste(); await undoTo(s0); await nativeCopy(); await w(1600); r.push({a,b,cp:calls('clip-paste'),cs:calls('clip-sheet'),cn:calls('clip-native'),...nAll()});}
await focusG(0,0); const e={a:1,b:true,cp:1,cs:1,cn:1,pptIn:0,pptOut:0,xl:0,xlSlow:0};
const ok=J(r[0])===J(e)&&J(r[1])===J(e)&&snap()===s0;
return ok||J({r,back:snap()===s0});"""),
    WAIT_SAVE,
]
SH_DIS = [
    ("③f F10 · F11 설정으로 끔(reason disabled · off) - 세 길 → 알림 없음 · 둘째부터 묻지 않음(각 호출 1번) · 실행 취소",
     r"""await tab(0); const s0=snap(); const DS={ok:false,reason:'disabled',off:true}; window.__R['/api/clip-paste']=DS; window.__R['/api/clip-sheet']=DS; window.__R['/api/clip-native']=DS;
const r=[]; for(let i=0;i<2;i++){const a=await pngPaste(); await undoTo(s0); const b=await xlPaste(); await undoTo(s0); await nativeCopy(); await w(1600); r.push({a,b,cp:calls('clip-paste'),cs:calls('clip-sheet'),cn:calls('clip-native'),...nAll()});}
await focusG(0,0); const e={a:1,b:true,cp:1,cs:1,cn:1,pptIn:0,pptOut:0,xl:0,xlSlow:0};
const ok=J(r[0])===J(e)&&J(r[1])===J(e)&&snap()===s0;
return ok||J({r,back:snap()===s0});"""),
    WAIT_SAVE,
]
SH_OK = [
    ("③g F10 서버 PC 꼴(ok) - PowerPoint 꼴 클립보드(그림 + 글 + meta PowerPoint.Slide) → 도형 1개 · 알림 없음 / 그 뒤(pOk) PowerPoint HTML 인데 nomatch → 칸 글 · 알림 없음 · 각각 실행 취소",
     r"""await tab(0); const s0=snap(); const d0=DR().length; window.__R['/api/clip-paste']={ok:true,els:PPT_ELS}; window.__T['/api/clip-paste']=[];
const f=await pngFile(); await focusG(9,9); await pasteEv({p:PPT_TXT,h:PPT_HTML,f:[f]},ED()); await until(()=>DR().length>d0,5000); await w(300);
await w(1600); const nd=DR().slice(d0); const okA=calls('clip-paste')===1&&nd.length===1&&nd[0].type==='shape'&&nN('pptIn')===0; await undoTo(s0);
window.__R['/api/clip-paste']={ok:false,reason:'nomatch'}; await focusG(9,9); await pasteEv({p:PPT_TXT,h:PPT_HTML,f:[await pngFile()]},ED()); await until(()=>C('J10').v!=null,4000); await w(1600);
const okB=calls('clip-paste')===2&&C('J10').v===PPT_TXT&&nN('pptIn')===0; await undoTo(s0);
return (okA&&okB&&snap()===s0)||J({okA,okB,nd,J10:C('J10'),calls:calls('clip-paste'),notes:nAll(),back:snap()===s0});"""),
    ("③h F11 시간 넘김 - /api/clip-sheet 가 2초 늦게 답하면 1.5초에 값으로 붙고 그 자리에서 바로 알림(수식을 제때 받지 못해 … - once 아님이라 지연 없음) · 두 번이면 알림 2번(once 아님) · 그 뒤 ok 응답 → 알림 없음 · 각각 실행 취소",
     r"""await tab(0); const s0=snap(); window.__R['/api/clip-sheet']={__delay:2000,ok:false,reason:'busy'}; window.__T['/api/clip-sheet']=[]; const seq=[];
for(let i=0;i<2;i++){const t0=Date.now(); const v=await xlPaste(4000); const ms=Date.now()-t0; const now=nN('xlSlow'); await w(900); seq.push({v,slow:now,fast:ms<2400}); await undoTo(s0);}
window.__R['/api/clip-sheet']={ok:true,formulas:[],rows:2,cols:2}; const v3=await xlPaste(); await w(1600); const after={v3,calls:calls('clip-sheet'),...nAll()}; await undoTo(s0);
const ok=J(seq)===J([{v:true,slow:1,fast:true},{v:true,slow:2,fast:true}])&&after.v3&&after.calls===3&&after.xl===0&&after.xlSlow===2&&snap()===s0;
return ok||J({seq,after,back:snap()===s0});"""),
    WAIT_SAVE,
]
END = [
    ("(끝) 복사 PNG 설정 · 표시 언어 되돌림",
     r"""localStorage.removeItem('nexa-clipPng'); const pv=sessionStorage.getItem('zc8_lang'); if(pv==null||pv==='\u0000') localStorage.removeItem('nexa-lang'); else localStorage.setItem('nexa-lang',pv); return true;"""),
]


def steps(prefix, help_, lst, timeout=60000):
    # '(관찰' 로 시작하는 단계 = 판정 없이 결과 글을 찍는다(smoke dump)
    return [{"name": n, "js": prefix + help_ + "\n" + js, "timeout": timeout, **({"dump": True} if n.startswith("③a' (관찰") or "(관찰" in n[:8] else {})} for n, js in lst]


SHEET_URL = "/studio/sheet.html?deck=zc8sheet"
doc = {"base": "http://127.0.0.1:5667", "pages": [
    {"url": "/studio/#tbltest/1", "wait": 2500, "steps": [{"name": "클립 218 시험 문서 만들기(슬라이드 zc8slide · 페이지 zc8page · 시트 zc8sheet) · 복사 PNG 끔", "js": MAKE}]},
    {"url": "/studio/#zc8slide/1", "wait": 2500, "steps": steps(SPRE, SL_HELP, SL)},
    {"url": "/studio/page.html?deck=zc8page", "wait": 2500, "steps": steps(PPRE, PG_HELP, PG)},
    {"url": "/studio/page.html?deck=zc8page&lang=en", "wait": 2500, "steps": steps(PPRE, PG_HELP, PG_EN)},
    {"url": SHEET_URL, "wait": 2500, "steps": steps(XPRE, SH_HELP, SH1)},
    {"url": SHEET_URL + "&r=platform", "wait": 2500, "steps": steps(XPRE, SH_HELP, SH_PLATFORM)},
    {"url": SHEET_URL + "&r=hub404", "wait": 2500, "steps": steps(XPRE, SH_HELP, SH_404)},
    {"url": SHEET_URL + "&r=disabled", "wait": 2500, "steps": steps(XPRE, SH_HELP, SH_DIS)},
    {"url": SHEET_URL + "&r=ok", "wait": 2500, "steps": steps(XPRE, SH_HELP, SH_OK) + [{"name": n, "js": js} for n, js in END]},
]}
out = SC / "clip218_ui_test.json"
out.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
print("ok", out)
