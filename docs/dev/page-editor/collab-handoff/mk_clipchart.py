# -*- coding: utf-8 -*-
# [초안 0.25.204 · 아직 돌리지 않음] 차트 주고받기(1221f6b) 화면 시나리오 → <출력 경로>(기본 = 이 폴더의 clipchart_ui_test.json)
# /api/clip-paste · /api/clip-native 는 fetch 바꿔치기(서버에 가지 않음 · 본문 기록) - 도우미(CM · PG · SH)는 mk_clippaste_ps.py 의 것을 그대로 읽어 쓴다.
# 코드 사실(1221f6b): 슬라이드 pptPaste 만 chart:true · 페이지 · 시트는 chart 키 없음. nativeSend 는 차트를 거르지 않는다(세 화면 공용).
import json
import sys
from pathlib import Path

HERE = Path(__file__).parent
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "clipchart_ui_test.json"
src = (HERE / "mk_clippaste_ps.py").read_text(encoding="utf-8")
ns = {"__file__": str(HERE / "mk_clippaste_ps.py")}
exec(src[:src.index("setup = r")], ns)   # CM · PG · SH · PAGE_BLOCKS · PAGE_OBJS · SHEET(시트 · 페이지 문서 꼴) - 출력은 쓰지 않는다
CM, PG, SH = ns["CM"], ns["PG"], ns["SH"]
PG = PG.replace("zcppage", "zcchpage")
SH = SH.replace("zcpsheet", "zcchsheet")

CHART = {"type": "chart", "chart": "column", "x": 100, "y": 80, "w": 600, "h": 360, "size": 14, "categories": ["1분기", "2분기", "3분기"],
         "series": [{"name": "매출", "values": [10, 20.5, 30]}, {"name": "이익", "values": [3, None, 9]}]}
DECK = {"id": "zcchart", "title": "차트 주고받기", "slides": [{"id": "s1", "elements": [
    {**CHART, "id": "C1", "x": 640, "y": 300, "w": 500, "h": 300},
    {"id": "R", "type": "rect", "x": 60, "y": 560, "w": 200, "h": 100, "fill": "#DCE3F0"}]}]}

SL = CM + r"""const S=window.NexaStudioLink.S; await until(()=>S.id==='zcchart'&&S.deck&&S.deck.slides,10000);
if(S.id!=='zcchart'){location.hash='#zcchart/1';await until(()=>S.id==='zcchart',10000);}
const els=()=>S.deck.slides[S.cur].elements||[]; const ids=()=>els().map(e=>e.id); const E=(id)=>q('#host .rs-el[data-id="'+id+'"]'); const newEls=(b)=>els().filter(e=>!b.includes(e.id));
const sels=()=>[S.sel,...(S.multi||[])].filter(Boolean); const undo=async(k)=>{for(let i=0;i<(k||1);i++){q('#undoBtn').click();await w(300);}};
const esc=async()=>{if(document.activeElement&&/^(INPUT|TEXTAREA|SELECT)$/.test(document.activeElement.tagName))document.activeElement.blur();if(S.mode!=='edit'){KD('e');await w(150);}KD('Escape');await w(150);KD('Escape');await w(150);};
const down=async(id,o)=>{const el=E(id),r=el.getBoundingClientRect();el.dispatchEvent(new PointerEvent('pointerdown',{bubbles:true,cancelable:true,button:0,clientX:r.left+6,clientY:r.top+6,...(o||{})}));window.dispatchEvent(new PointerEvent('pointerup',{bubbles:true}));await w(250);};
const CH=""" + json.dumps(CHART, ensure_ascii=False) + r""";
"""

setup = r"""const put=async(id,d)=>(await fetch('/api/deck/'+id,{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)})).status;
const tp=await (await fetch('/api/deck/zzcmpage')).json(); const page={...tp,id:'zcchpage',title:'차트 페이지',blocks:""" + json.dumps(ns["PAGE_BLOCKS"], ensure_ascii=False) + r""",objects:""" + json.dumps(ns["PAGE_OBJS"], ensure_ascii=False) + r"""}; delete page.version;
const a=await put('zcchart',""" + json.dumps(DECK, ensure_ascii=False) + r"""); const b=await put('zcchpage',page); const c=await put('zcchsheet',""" + json.dumps({**ns["SHEET"], "id": "zcchsheet"}, ensure_ascii=False) + r""");
sessionStorage.clear(); localStorage.removeItem('nexa-clip'); localStorage.removeItem('nexa-clipNative');
const ok=await until(async()=>document.querySelector('#deckTabs button[data-deck="zcchart"]'),15000);
return (a===200&&b===200&&c===200&&!!ok)||JSON.stringify({a,b,c,ok:!!ok});"""


def st(name, js, pre, **kw):
    return {"name": name, "js": pre + js, "timeout": 60000, **kw}


slide = [
    st("s① 슬라이드 캔버스 PNG paste → /api/clip-paste 본문 {deck, png, chart:true}(키 셋) / 응답 els=[chart] → chart 요소 하나(원래 자리 100,80 · chart column · 범주 · 계열 그대로 · 새 id) · 선택됨 · 화면에 차트 그림(svg · 범주 글) · 실행 취소 한 번", r"""
await esc(); window.__CP.length=0; window.__RESP={ok:true,els:[CH],skipped:[]}; const b0=ids();
const pd=await paste({file:fileOf(await pngBytes('#c33'))},document.body); await until(()=>newEls(b0).length>=1,8000); await w(600);
const nw=newEls(b0), e=nw[0]||{}, c0=window.__CP[0]||{}, dom=e.id?E(e.id):null, html=dom?dom.innerHTML:'';
const st={id:e.id,type:e.type,chart:e.chart,x:e.x,y:e.y,w:e.w,h:e.h,cats:e.categories,series:e.series,sel:S.sel,svg:!!(dom&&dom.querySelector('svg')),rects:dom?dom.querySelectorAll('svg rect, svg path').length:0,cat1:html.includes('1분기')};
sessionStorage.setItem('cc_s1',J(st));
const ok=pd&&window.__CP.length===1&&J(Object.keys(c0).sort())===J(['chart','deck','png'])&&c0.chart===true&&nw.length===1&&e.type==='chart'&&e.chart==='column'&&e.x===100&&e.y===80
  &&J(e.categories)===J(CH.categories)&&J(e.series)===J(CH.series)&&S.sel===e.id&&st.svg&&st.cat1;
await undo(1); const back=ids().length===b0.length;
return (ok&&back)||J({pd,cp:window.__CP,st,back});""", SL),
    st("s①' 덤프 - 붙인 차트 요소 · 그림(svg 조각 수 · 범주 글)", r"""return 'chart='+sessionStorage.getItem('cc_s1');""", SL, dump=True),
    st("s② 슬라이드 차트 C1 하나 복사 → /api/clip-native 1~2번 · els=[chart C1(chart column · 범주 · 계열)] · marker = nexa-clip id(차트를 거르지 않음 - 1221f6b)", r"""
await esc(); await down('C1'); window.__CN.length=0; const c=await copyEv(); const rec=LSC()||{}; await w(4000); const cs=CN(); const e0=((cs[0]||{}).b||{}).els||[];
await esc();
return (c.pd&&oneCopy(cs)&&cs[0].b.marker===rec.id&&e0.length===1&&e0[0].type==='chart'&&e0[0].id==='C1'&&e0[0].chart==='column'&&J(e0[0].series)===J(CH.series))||J({pd:c.pd,n:cs.length,mk:cs[0]&&cs[0].b.marker,rid:rec.id,els:e0.map(x=>({id:x.id,type:x.type}))});""", SL),
    st("s③ C1 + R 함께 복사 → els = [chart C1 · rect R](차트 빠지지 않음)", r"""
await esc(); await down('C1'); await down('R',{shiftKey:true}); window.__CN.length=0; await copyEv(); await w(4000); const cs=CN(); const e0=((cs[0]||{}).b||{}).els||[]; await esc();
return (oneCopy(cs)&&J(e0.map(x=>x.id).sort())===J(['C1','R'])&&e0.some(x=>x.type==='chart'))||J({n:cs.length,els:e0.map(x=>({id:x.id,type:x.type}))});""", SL),
]

page = [
    st("p① 페이지 본문 PNG paste → /api/clip-paste 본문에 chart 키 없음({deck, png}) · 응답 none → 그림(전과 같음) · 실행 취소", r"""
await esc(); await caretIn('b02',0); window.__CP.length=0; window.__RESP={ok:false,reason:'none'}; const s0=srcN(S.deck);
await paste({file:fileOf(await pngBytes('#3c3'))},document.activeElement); await until(()=>srcN(S.deck)>s0,8000); await w(300); const c0=window.__CP[0]||{}; const s1=srcN(S.deck); await undo(1);
return (window.__CP.length===1&&J(Object.keys(c0).sort())===J(['deck','png'])&&s1===s0+1)||J({cp:window.__CP,s0,s1});""", PG),
    st("p② (서버가 차트를 거른 뒤의 꼴) 응답 {ok:false, reason:'empty', skipped:['차트']} → 그림으로", r"""
await esc(); await caretIn('b02',0); window.__CP.length=0; window.__RESP={ok:false,reason:'empty',skipped:['차트']}; const s0=srcN(S.deck), o0=O().length;
await paste({file:fileOf(await pngBytes('#33c'))},document.activeElement); await until(()=>srcN(S.deck)>s0,8000); await w(300); const s1=srcN(S.deck); await undo(1);
return (window.__CP.length===1&&s1===s0+1&&O().length===o0)||J({n:window.__CP.length,s0,s1});""", PG),
    st("(쪽 끝) 늦춰 저장 대기", r"""const ok=await until(()=>!S.dirty,15000); return ok?true:'dirty 가 풀리지 않음';""", PG),
]

sheet = [
    st("h① 시트 셀 PNG paste → /api/clip-paste 본문에 chart 키 없음 · 응답 none → 그림 하나 · 실행 취소", r"""
await focusG(4,1); window.__CP.length=0; window.__RESP={ok:false,reason:'none'}; const d0=DID(); await paste({file:fileOf(await pngBytes('#3c3'))},ED()); await until(()=>newDr(d0).length>=1,8000); await w(300);
const c0=window.__CP[0]||{}, nd=newDr(d0); let k=0; while(k<3&&newDr(d0).length){await undo(1);k++;}
return (window.__CP.length===1&&J(Object.keys(c0).sort())===J(['deck','png'])&&nd.length===1&&nd[0].type==='image')||J({cp:window.__CP,nd:nd.map(d=>d.type)});""", SH),
    st("(쪽 끝) 늦춰 저장 대기", r"""const ok=await until(()=>!S.dirty,15000); return ok?true:'dirty 가 풀리지 않음';""", SH),
]
slide.append(st("(쪽 끝) 늦춰 저장 대기", r"""const ok=await until(()=>!S.dirty,15000); return ok?true:'dirty 가 풀리지 않음';""", SL))

sc = {"base": "http://127.0.0.1:5667", "pages": [
    {"url": "/studio/#tbltest/1", "wait": 2500, "steps": [{"name": "차트 주고받기 시험 문서 만들기(zcchart · zcchpage · zcchsheet)", "js": setup}]},
    {"url": "/studio/#zcchart/1", "wait": 2500, "steps": slide},
    {"url": "/studio/page.html?deck=zcchpage", "wait": 2500, "steps": page},
    {"url": "/studio/sheet.html?deck=zcchsheet", "wait": 2500, "steps": sheet},
]}
OUT.write_text(json.dumps(sc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
print("ok", OUT)
