# clip220_ui_test.json 만들기(0.25.220 클립보드 - F5 다른 작업 공간 같은 종류 원본 그대로 030d992 · F6 회전 · 묶음 회전 · 글 서식 57002d7 · F6 ③ d37b37b)
# 본보기 = mk_clip219.py · mk_clip218.py - clipx_test 의 준비 · 도우미를 빌려 덱 이름만 바꾼다. 서버 PC 클립보드를 읽는 길(/api/clip-*)은 모두 가짜 응답.
# 다른 작업 공간 흉내 = nexa-clip 기록의 ws 를 '/w/zzother' 로 · id 를 새로(here=false 길 - nexa-objects pasteRec 의 F5 갈래 = NexaClip.moveIn → o.paste).
#   그 작업 공간의 그림 받기(/w/zzother/assets/…)는 window.__FAKE 로 가짜 PNG(격리 서버에 /w/<id> 중계가 없어서) · __FAKE 에 걸리지 않는 주소는 실제 서버로 가서 404(=못 가져온 그림).
# 단계 이름에 '(info)' 가 붙은 것 = 판정 없이 값을 덤프한다(dump)
import json
from pathlib import Path

SC = Path(__file__).resolve().parents[4] / "studio" / "tests" / "scenarios"
src = json.loads((SC / "clipx_test.json").read_text(encoding="utf-8"))
REN = [("zclippage", "zc20page"), ("zclipsheet", "zc20sheet"), ("zclips", "zc20slide")]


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

# 세 화면 공용 - /api/clip-* 가짜 · 모든 fetch 주소 기록(window.__U) · window.__FAKE = {k} 이면 그 글이 든 주소는 PNG(다른 작업 공간 그림 받기 흉내) ·
# foreign(c) = 지금 nexa-clip 기록을 다른 작업 공간(/w/zzother)에서 온 것으로 바꾼다(새 id · HTML 표식도 새 id)
COMMON = r"""
const tap=()=>{if(window.__T)return;window.__T={};window.__U=[];window.__FAKE=null;window.__R={'/api/clip-paste':{ok:false,reason:'nomatch'},'/api/clip-sheet':{ok:false,reason:'nomatch'},'/api/clip-native':{ok:false,reason:'stub'},'/api/clip-xls':{ok:false,reason:'stub'},'/api/clip-file':{ok:false,reason:'nomatch'},'/api/clip-png':{ok:false,reason:'stub'}};
  const f0=window.fetch.bind(window);
  window.fetch=async(u,o)=>{const s=String(u&&u.url||u); window.__U.push(s);
    if(window.__FAKE&&s.includes(window.__FAKE.k)) return new Response(await mkPng(48,32),{status:200,headers:{'Content-Type':'image/png'}});
    const k=Object.keys(window.__R).find(x=>s.includes(x)); if(!k) return f0(u,o);
    let b=null;try{b=JSON.parse((o||{}).body||'null');}catch(e){} (window.__T[k]=window.__T[k]||[]).push(b);
    return new Response(JSON.stringify(window.__R[k]||{}),{status:200,headers:{'Content-Type':'application/json'}});};};
tap();
const nU=(re)=>(window.__U||[]).filter(s=>re.test(s)).length;
const zw=(s)=>(String(s==null?'':s).match(/[ ​]/g)||[]).length;
const up=(v)=>String(v||'').toUpperCase();
const foreign=(c)=>{const r=LSC(); if(!r||!c) return null; const fid='zf'+Math.random().toString(36).slice(2,9); r.id=fid; r.ws='/w/zzother'; localStorage.setItem('nexa-clip',J(r));
  const h=/data-nexa-clip="[a-z0-9]+"/.test(c.h||'')?c.h.replace(/data-nexa-clip="[a-z0-9]+"/,'data-nexa-clip="'+fid+'"'):'<div data-nexa-clip="'+fid+'"></div>'+(c.h||''); return {p:c.p,h};};
const NEWPIC=/^assets\/images\/.+\.png$/;
"""

# ---------------------------------------------------------------- 시험 문서
IMG = "assets/images/t.png"
SLIDE = {"id": "zc20slide", "title": "클립 220 슬라이드", "slides": [
    {"id": "s1", "elements": [  # ① 원본(작업 공간 A 흉내)
        {"id": "ch1", "type": "chart", "chart": "column", "x": 40, "y": 40, "w": 300, "h": 200, "size": 14, "categories": ["가", "나"], "series": [{"name": "계열", "values": [1, 2]}]},
        {"id": "ic1", "type": "icon", "icon": "check", "x": 380, "y": 40, "w": 80, "h": 80, "fill": "primary"},
        {"id": "r30", "type": "rect", "x": 500, "y": 60, "w": 160, "h": 80, "fill": "#FFEEAA", "rot": 30, "text": "회전 도형", "size": 20},
        {"id": "g1", "type": "group", "x": 700, "y": 300, "w": 220, "h": 100, "children": [
            {"id": "g1a", "type": "image", "x": 0, "y": 0, "w": 100, "h": 100, "src": IMG},
            {"id": "g1b", "type": "rect", "x": 120, "y": 0, "w": 100, "h": 100, "fill": "#CCCCCC"}]},
        {"id": "im1", "type": "image", "x": 40, "y": 400, "w": 160, "h": 100, "src": IMG}]},
    {"id": "s2", "elements": [{"id": "z2", "type": "text", "x": 40, "y": 640, "w": 200, "h": 40, "text": "붙일 곳", "size": 16}]},  # B
    {"id": "s3", "elements": [  # ② 시트 연결 차트(원본 덱은 없는 이름 - 열 때 새로 고침이 조용히 실패하고 값은 그대로)
        {"id": "lc1", "type": "chart", "chart": "column", "x": 100, "y": 100, "w": 400, "h": 260, "size": 14, "categories": ["갑", "을", "병"], "series": [{"name": "값", "values": [3, 5, 7]}],
         "link": {"deck": "zc20nolink", "tab": "S", "range": "A1:B4", "as": "chart"}}]},
    {"id": "s4", "elements": [  # ③a 없는 그림 + 도형
        {"id": "imx", "type": "image", "x": 100, "y": 100, "w": 160, "h": 100, "src": "assets/images/none.png"},
        {"id": "rx", "type": "rect", "x": 400, "y": 100, "w": 160, "h": 100, "fill": "#AADDAA"}]},
    {"id": "s5", "elements": [  # ③b 자식이 모두 없는 그림인 묶음
        {"id": "gx", "type": "group", "x": 100, "y": 100, "w": 340, "h": 100, "children": [
            {"id": "gx1", "type": "image", "x": 0, "y": 0, "w": 160, "h": 100, "src": "assets/images/none.png"},
            {"id": "gx2", "type": "image", "x": 180, "y": 0, "w": 160, "h": 100, "src": "assets/images/none2.png"}]}]},
    {"id": "s6", "elements": [  # ③c 없는 그림 + 도형 묶음
        {"id": "gy", "type": "group", "x": 100, "y": 100, "w": 340, "h": 100, "children": [
            {"id": "gy1", "type": "image", "x": 0, "y": 0, "w": 160, "h": 100, "src": "assets/images/none.png"},
            {"id": "gy2", "type": "rect", "x": 180, "y": 0, "w": 160, "h": 100, "fill": "#AADDAA"}]}]},
    {"id": "s7", "elements": [  # ⑤ 표 칸 일부
        {"id": "tq", "type": "table-obj", "x": 60, "y": 60, "w": 400, "h": 100, "cols": [{"w": 1}, {"w": 1}], "rows": [{"cells": ["A1", "B1"]}, {"cells": ["A2", "B2"]}], "style": {"header": False, "size": 16}},
        {"id": "tt", "type": "table-obj", "x": 60, "y": 300, "w": 400, "h": 100, "cols": [{"w": 1}, {"w": 1}], "rows": [{"cells": ["가", "나"]}, {"cells": ["다", "라"]}], "style": {"header": False, "size": 16}}]},
    {"id": "s8", "elements": [  # 화면 사이 원본(⑥ ⑦ ⑨ ⑩)
        {"id": "r30b", "type": "rect", "x": 40, "y": 40, "w": 160, "h": 80, "fill": "#FFEEAA", "rot": 30, "text": "삼십", "size": 20},
        {"id": "sg", "type": "group", "x": 300, "y": 40, "w": 200, "h": 100, "rot": 90, "children": [
            {"id": "sg1", "type": "rect", "x": 0, "y": 0, "w": 100, "h": 100, "fill": "#AACCEE"},
            {"id": "sg2", "type": "line", "x1": 120, "y1": 50, "x2": 200, "y2": 50, "x": 120, "y": 50, "w": 80, "h": 0, "color": "#333333", "width": 2}]},
        {"id": "tx9", "type": "text", "x": 600, "y": 40, "w": 400, "h": 60, "text": "가 **굵게** *기울임* __밑줄__ [[#FF0000|빨강]]", "size": 20, "align": "center"},
        {"id": "tx9b", "type": "text", "x": 600, "y": 140, "w": 400, "h": 80, "text": "첫 줄\n둘째 줄", "size": 20},
        {"id": "tl", "type": "text", "x": 600, "y": 260, "w": 400, "h": 60, "text": "[[link:https://example.com/a|웹]] 그리고 [[link:#3|쪽]]", "size": 20},
        {"id": "el10", "type": "ellipse", "x": 600, "y": 380, "w": 200, "h": 100, "fill": "#DDEEFF", "text": "타원 글", "size": 20}]},
    {"id": "s9", "elements": [  # (info) 그림 많을 때 복사 기록 크기
        {"id": f"m{i:02d}", "type": "image", "x": 20 + (i % 10) * 120, "y": 40 + (i // 10) * 200, "w": 100, "h": 80, "src": IMG, "alt": f"그림 {i}"} for i in range(20)]},
]}

P = lambda i, t: {"id": i, "type": "p", "runs": [{"t": t}]}  # noqa: E731
BLOCKS = [P("p01", "첫 문단"), P("p02", "둘째 문단"), P("p03", "셋째 문단"), P("p04", "넷째 문단 - 문단 기준 개체가 매인 곳"), P("p05", "끝 문단")]
OBJS = [
    {"id": "PI", "type": "image", "anchor": "p01", "rel": "page", "x": 30, "y": 60, "w": 30, "h": 20, "rot": 45, "src": IMG},
    {"id": "PX", "type": "shape", "shape": "rect", "anchor": "p01", "rel": "page", "x": 80, "y": 60, "w": 50, "h": 20, "line": None,
     "blocks": [{"id": "px1", "type": "p", "runs": [{"t": "그림 글 "}, {"t": "￼", "img": {"src": IMG, "w": 20}}]}]},
    {"id": "PT8", "type": "shape", "shape": "rect", "anchor": "p01", "rel": "page", "x": 30, "y": 100, "w": 60, "h": 15, "line": None,
     "blocks": [{"id": "t8a", "type": "p", "align": "center", "runs": [{"t": "보통 ", "c": "#FF0000", "size": 14}, {"t": "굵게", "b": True, "c": "#FF0000", "size": 14}, {"t": " 끝", "c": "#FF0000", "size": 14}]}]},
    {"id": "PT11", "type": "shape", "shape": "rect", "anchor": "p01", "rel": "page", "x": 100, "y": 100, "w": 60, "h": 15, "line": None,
     "blocks": [{"id": "t11a", "type": "p", "align": "center", "runs": [{"t": "굵은", "b": True, "c": "#0055AA"}, {"t": " 기울인", "i": True, "c": "#0055AA"}]}]},
    {"id": "PBR", "type": "shape", "shape": "bracket-l", "anchor": "p01", "rel": "page", "x": 30, "y": 130, "w": 4, "h": 25, "line": {"c": "#333333", "w": 1}},
    {"id": "PR2", "type": "shape", "shape": "rect", "anchor": "p01", "rel": "page", "x": 50, "y": 130, "w": 40, "h": 20, "fill": "#CCDDEE", "line": {"c": "#333333", "w": 1}},
    {"id": "PA", "type": "shape", "shape": "rect", "anchor": "p04", "rel": "para", "x": 10, "y": 3, "w": 40, "h": 12, "fill": "#EEDDCC", "line": {"c": "#333333", "w": 1},
     "blocks": [{"id": "pa1", "type": "p", "runs": [{"t": "문단 기준"}]}]},
]
BLOCKS_B = [P("q01", "다른 문서 첫 문단"), P("q02", "다른 문서 둘째 문단"), P("q03", "다른 문서 셋째 문단")]
SHEET = {"id": "zc20sheet", "title": "클립 220 시트", "kind": "sheet", "slides": [], "sheets": [{"id": "t01", "name": "S", "cells": {"A1": "가"},
         "drawings": [{"type": "shape", "id": "SH", "shape": "rect", "at": "H2", "w": 120, "h": 50, "rot": 20, "fill": "#FFEEAA", "line": {"c": "#333333", "w": 1}, "text": "시트 도형"},
                      {"type": "image", "id": "img", "src": IMG, "at": "C3", "w": 80, "h": 40}]}]}

MAKE = r"""const put=async(id,d)=>(await fetch('/api/deck/'+id,{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)})).status;
const tp=await (await fetch('/api/deck/zzcmpage')).json();
const page={...tp,id:'zc20page',title:'클립 220 페이지',blocks:%s,objects:%s}; delete page.version;
const pageB={...tp,id:'zc20pageb',title:'클립 220 다른 페이지',blocks:%s,objects:[]}; delete pageB.version;
const a=await put('zc20slide',%s); const b=await put('zc20page',page); const b2=await put('zc20pageb',pageB); const c=await put('zc20sheet',%s);
sessionStorage.clear(); localStorage.removeItem('nexa-clip'); localStorage.removeItem('nexa-clipNative');
localStorage.setItem('nexa-clipPng','0');  // 복사 때 PNG 를 건너뛴다(마지막 단계가 지운다)
const ok=await until(async()=>document.querySelector('#deckTabs button[data-deck="zc20slide"]'),15000);
return (a===200&&b===200&&b2===200&&c===200&&!!ok)||JSON.stringify({a,b,b2,c,ok:!!ok});""" % (
    json.dumps(BLOCKS, ensure_ascii=False), json.dumps(OBJS, ensure_ascii=False), json.dumps(BLOCKS_B, ensure_ascii=False),
    json.dumps(SLIDE, ensure_ascii=False), json.dumps(SHEET, ensure_ascii=False))

# ---------------------------------------------------------------- 슬라이드(첫 방문) - ① ② ③ ⑤ · 화면 사이 원본 복사 · (info) 복사 기록 크기
SL_HELP = COMMON + r"""
const elsOf=(n)=>(S.deck.slides[n-1]||{}).elements||[];
const downC=async(id)=>{const el=E(id); if(!el) return false; const r=el.getBoundingClientRect(); await down(id,{clientX:r.left+r.width/2,clientY:r.top+r.height/2}); return true;};
const pasteWait=async(c,n,ms)=>{const ids0=ids(); const pd=await pasteEv(c,document.body); await until(()=>newEls(ids0).length>=(n||1),ms||8000); await w(600); return {pd,nw:newEls(ids0),ids0};};
const cvv=(x)=>x&&typeof x==='object'?x.v:x; const gridOf=(t)=>(t.rows||[]).map(r=>(r.cells||r).map(cvv));
const picsOf=(list)=>{const out=[];const walk=(x)=>{if(x.type==='image')out.push(x.src);(x.children||[]).forEach(walk);};(list||[]).forEach(walk);return out;};
const shownImgs=(list)=>list.flatMap(e=>{const h=E(e.id);return h?[...h.querySelectorAll('img')]:[];});
"""
SL1 = [
    ("① F5 다른 작업 공간 슬라이드(차트 · 아이콘 · 30° 도형 · 묶음(그림 + 도형) · 그림)를 이 슬라이드 2 에 Ctrl+V → 다섯 요소가 원본 그대로(id · 그림 src 빼고 같음 · 자리 +16px) · 그림 src = 새로 올린 assets/images/…(t.png 아님) · 같은 주소 그림 2개는 한 번만 받고(/w/zzother/…/t.png 1번) 한 번 올림(/api/image 1번) · 화면에 그림 2개가 보임 · 실행 취소 한 번에 제자리",
     r"""await goS(1); await esc(); const sa=await selAll(); const c0=await copyEv(); const rec=LSC()||{}; await esc();
const orig=JSON.parse(J(rec.data||[]));
await goS(2); await esc(); window.__FAKE={k:'/w/zzother/'}; const f0=nU(/\/w\/zzother\/assets\/images\/t\.png/), u0=nU(/\/api\/image/);
const {pd,nw,ids0}=await pasteWait(foreign(c0),5,12000); window.__FAKE=null;
const norm=(e,d)=>{const o=JSON.parse(J(e)); delete o.id; if(d){o.x-=d;o.y-=d;} const fix=(x)=>{if(x.src)x.src='SRC';(x.children||[]).forEach(fix);}; fix(o); return J(o);};
const same=nw.length===orig.length&&orig.length===5&&nw.every((e,i)=>norm(e,16)===norm(orig[i],0));
const srcs=picsOf(nw), okSrc=srcs.length===2&&srcs.every(s=>NEWPIC.test(s)&&s!=='assets/images/t.png');
const fetched=nU(/\/w\/zzother\/assets\/images\/t\.png/)-f0, ups=nU(/\/api\/image/)-u0;
await until(()=>shownImgs(nw).length===2&&shownImgs(nw).every(i=>i.complete&&i.naturalWidth>0),5000); const im=shownImgs(nw).map(i=>({c:i.complete,nw:i.naturalWidth,src:i.getAttribute('src')}));
const shown=im.length===2&&im.every(i=>i.c&&i.nw>0); const tst=toastT();
await undo(); const back=J(ids())===J(ids0);
return (sa.length===5&&pd&&same&&okSrc&&fetched===1&&ups===1&&shown&&back)||J({sa,pd,n:nw.length,types:nw.map(e=>e.type),same,diff:nw.map((e,i)=>norm(e,16)===norm(orig[i]||{},0)?'=':norm(e,16)+' ≠ '+norm(orig[i]||{},0)),srcs,fetched,ups,im,tst,back});"""),
    ("② F5 다른 작업 공간의 시트 연결 차트 → 차트가 값(categories · series)째 붙고 link 없음 · 알림 '시트 연결 1개는 끊고 값만 붙였습니다'(0.25.222 부터 결과 알림 뒤 따로 - 기다려 읽음) · 실행 취소",
     r"""await goS(3); await esc(); await downC('lc1'); const c0=await copyEv(); await esc(); const o=elsOf(3).find(e=>e.id==='lc1')||{};
await goS(2); await esc(); const {pd,nw,ids0}=await pasteWait(foreign(c0),1,8000); const e=nw[0]||{}; const tst=await (async()=>{await until(()=>/시트 연결 1개는/.test(toastT()),5000); return toastT();})();  // 0.25.222 afterSay - 결과 알림 뒤 따로
const ok=pd&&nw.length===1&&e.type==='chart'&&J(e.categories)===J(o.categories)&&J(e.series)===J(o.series)&&!('link' in e)&&!!o.link&&e.x===o.x+16&&/시트 연결 1개는 끊고 값만 붙였습니다/.test(tst);
await undo(); const back=J(ids())===J(ids0);
return (ok&&back)||J({pd,n:nw.length,e:{type:e.type,cat:e.categories,ser:e.series,link:e.link,x:e.x},srcLink:o.link,tst,back});"""),
    ("③a F5 없는 그림 + 도형(다른 작업 공간) → 도형만 붙음 · 알림 '그림 1개는 가져오지 못했습니다' · 실행 취소",
     r"""await goS(4); await esc(); const sa=await selAll(); const c0=await copyEv(); await esc();
await goS(2); await esc(); window.__FAKE={k:'/w/zzother/assets/images/t.png'}; const {pd,nw,ids0}=await pasteWait(foreign(c0),1,8000); window.__FAKE=null; await w(400); const n2=newEls(ids0); const tst=toastT();
const ok=sa.length===2&&pd&&n2.length===1&&n2[0].type==='rect'&&up(n2[0].fill)==='#AADDAA'&&/^그림 1개는 가져오지 못했습니다/.test(tst);
await undo(); const back=J(ids())===J(ids0);
return (ok&&back)||J({sa,pd,nw:n2.map(e=>e.type),tst,back});"""),
    ("③b F5 자식이 모두 없는 그림인 묶음(다른 작업 공간) → 아무것도 안 붙음(빈 묶음째 뺌) · 알림 '그림 2개는 가져오지 못했습니다'",
     r"""await goS(5); await esc(); const sa=await selAll(); const c0=await copyEv(); await esc();
await goS(2); await esc(); const ids0=ids(); window.__FAKE={k:'/w/zzother/assets/images/t.png'}; const pd=await pasteEv(foreign(c0),document.body);
await until(()=>/가져오지 못했습니다/.test(toastT()),8000); await w(800); window.__FAKE=null; const tst=toastT(), nw=newEls(ids0);
return (sa.length===1&&pd&&nw.length===0&&/^그림 2개는 가져오지 못했습니다/.test(tst))||J({sa,pd,nw:nw.map(e=>e.type+':'+J(e.children||[])),tst});"""),
    ("③c F5 없는 그림 + 도형 묶음(다른 작업 공간) → 묶음 유지 · 자식 = 도형 하나 · 알림 '그림 1개는 가져오지 못했습니다' · 실행 취소",
     r"""await goS(6); await esc(); const sa=await selAll(); const c0=await copyEv(); await esc();
await goS(2); await esc(); window.__FAKE={k:'/w/zzother/assets/images/t.png'}; const {pd,nw,ids0}=await pasteWait(foreign(c0),1,8000); window.__FAKE=null; const g=nw[0]||{}; await until(()=>/가져오지 못했습니다/.test(toastT()),5000); const tst=toastT();  // 0.25.222 afterSay - 결과 알림 뒤 따로
const ok=sa.length===1&&pd&&nw.length===1&&g.type==='group'&&(g.children||[]).length===1&&g.children[0].type==='rect'&&g.x===116&&/^그림 1개는 가져오지 못했습니다/.test(tst);
await undo(); const back=J(ids())===J(ids0);
return (ok&&back)||J({sa,pd,nw:nw.map(e=>({t:e.type,x:e.x,ch:(e.children||[]).map(c=>c.type)})),tst,back});"""),
    ("⑤ F5 다른 작업 공간 표 칸 일부(tq 첫 행 A1 · B1) → 이쪽 표 tt 칸 (1,0) 을 고른 채 Ctrl+V → 새 요소 없음 · tt = 가 나 / A1 B1 · 실행 취소로 가 나 / 다 라",
     r"""await goS(7); await esc(); await down('tq'); S.cell={id:'tq',set:new Set(['0,0','0,1']),anchor:[0,0]}; const c0=await copyEv(); const rec=LSC()||{}; await esc(); S.cell=null; await esc();
const g0=J(gridOf(EL('tt'))); const ids0=ids(); const c=foreign(c0);
await down('tt'); S.cell={id:'tt',set:new Set(['1,0']),anchor:[1,0]}; const pd=await pasteEv(c,document.body); await w(800);
const g1=gridOf(EL('tt')), nw=newEls(ids0); const tst=toastT();
const ok=rec.part==='cells'&&pd&&nw.length===0&&J(g1)===J([['가','나'],['A1','B1']]);
await undo(); const back=J(gridOf(EL('tt')))===g0&&J(ids())===J(ids0); S.cell=null; await esc();
return (ok&&back)||J({part:rec.part,pd,nw:nw.map(e=>e.type+':'+J(gridOf(e))),g1,g0,tst,back});"""),
    ("(준비) 화면 사이 원본 복사 - 30° 도형 r30b · 90° 묶음 sg · 서식 글 tx9 · 두 줄 tx9b · 링크 글 tl · 타원 글 el10 → 보관 R30 · SG · T9 · T9B · TL · EL(공용 모형 확인: r30b rot 30 · sg 자식 rect rot 90 · tx9 rich)",
     r"""await goS(8); const out={};
for(const [id,nm] of [['r30b','R30'],['sg','SG'],['tx9','T9'],['tx9b','T9B'],['tl','TL'],['el10','EL']]){await esc(); await downC(id); const sel=S.sel; const c=await copyEv(); keep(nm,c); const r=LSC()||{}; out[nm]={sel,pd:c.pd,kinds:(r.portable||[]).map(x=>x.kind+(x.shape?':'+x.shape:'')+(x.rot?'@'+x.rot:'')+(x.rich?'+rich':''))};}
await esc();
const ok=out.R30.sel==='r30b'&&J(out.R30.kinds)===J(['shape:rect@30+rich'])&&out.SG.sel==='sg'&&J(out.SG.kinds)===J(['shape:rect@90','shape:line'])&&J(out.T9.kinds)===J(['text+rich'])&&J(out.EL.kinds)===J(['shape:ellipse+rich']);
return ok||J(out);"""),
    ("(info) 그림 20개 슬라이드를 모두 골라 복사 → localStorage nexa-clip 글 길이 · data · portable 크기 · 그림 하나당 · localStorage 전체",
     r"""await goS(9); await esc(); const sa=await selAll(); const c=await copyEv(); await esc(); const raw=localStorage.getItem('nexa-clip')||''; const r=JSON.parse(raw||'null')||{};
let tot=0; for(let i=0;i<localStorage.length;i++){const k=localStorage.key(i); tot+=k.length+(localStorage.getItem(k)||'').length;}
return J({sel:sa.length,pd:c.pd,len:raw.length,data:J(r.data||null).length,portable:J(r.portable||null).length,plain:(r.plain||'').length,perPic:Math.round(raw.length/Math.max(1,sa.length)),lsTotal:tot,htmlLen:(c.h||'').length});"""),
    ("(쪽 끝) 늦춰 저장이 끝날 때까지 기다림", r"""const ok=await until(()=>!S.dirty,15000); return ok?true:'dirty 가 풀리지 않음';"""),
]

# ---------------------------------------------------------------- 페이지(첫 방문) - ④ 페이지 → 페이지 · ⑥ ⑦ ⑨ ⑩ 받기 · 원본 복사
PG_HELP = COMMON + r"""
const downC=async(id)=>{const el=oe(id); if(!el) return false; const r=el.getBoundingClientRect(); await down(el,{clientX:r.left+r.width/2,clientY:r.top+r.height/2}); return true;};
const newObjs=(ids0)=>O().filter(o=>!ids0.includes(o.id));
const pasteObj=async(c,n,ms,bid)=>{await esc(); await caretIn(bid||'p02',0); const ids0=O().map(o=>o.id); const pd=await pasteEv(c); await until(()=>newObjs(ids0).length>=(n||1),ms||8000); await w(500); return {pd,nw:newObjs(ids0),ids0};};
const undoObjs=async(ids0)=>{let k=0; while(k<4&&O().length!==ids0.length){await undo();k++;} return J(O().map(o=>o.id))===J(ids0);};
const runsOf=(o)=>(o.blocks||[]).flatMap(b=>b.runs||[]); const txt=(o)=>(o.blocks||[]).map(runsT).join('\n');
const shownImg=(id)=>{const e=oe(id); const i=e&&e.querySelector('img'); return i?{c:i.complete,nw:i.naturalWidth,src:i.getAttribute('src')}:null;};
"""
PG1 = [
    ("④a F5 다른 작업 공간 페이지 그림 개체 PI(45°) → 같은 문서에 Ctrl+V → 원본 그대로(rot 45 · 크기 같음 · 자리 +2mm) · src = 새로 올린 assets/images/…(t.png 아님 · /api/image 1번) · 화면에 보임 · 실행 취소",
     r"""await esc(); await downC('PI'); const c0=await copyEv(); const o0=JSON.parse(J(O().find(o=>o.id==='PI'))); await esc();
window.__FAKE={k:'/w/zzother/'}; const u0=nU(/\/api\/image/); const {pd,nw,ids0}=await pasteObj(foreign(c0),1,10000); window.__FAKE=null; const o=nw[0]||{};
await until(()=>{const s=shownImg(o.id);return s&&s.c&&s.nw>0;},5000); const sh=shownImg(o.id);
const ok=pd&&nw.length===1&&o.type==='image'&&o.rot===45&&o.w===o0.w&&o.h===o0.h&&Math.abs(o.x-o0.x-2)<0.01&&Math.abs(o.y-o0.y-2)<0.01&&NEWPIC.test(o.src||'')&&o.src!=='assets/images/t.png'&&nU(/\/api\/image/)-u0===1&&sh&&sh.nw>0;
const back=await undoObjs(ids0);
return (ok&&back)||J({pd,n:nw.length,o,o0:{x:o0.x,y:o0.y},ups:nU(/\/api\/image/)-u0,sh,back,tst:toastT()});"""),
    ("④b F5 다른 작업 공간 페이지 글 상자 PX(글 속 그림) → 글 '그림 글 ' 그대로 · 글 속 그림 src = 새로 올린 assets/images/… · 실행 취소",
     r"""await esc(); await downC('PX'); const c0=await copyEv(); await esc();
window.__FAKE={k:'/w/zzother/'}; const {pd,nw,ids0}=await pasteObj(foreign(c0),1,10000); window.__FAKE=null; const o=nw[0]||{};
const im=runsOf(o).filter(r=>r.img).map(r=>r.img.src);
const ok=pd&&nw.length===1&&o.shape==='rect'&&o.line===null&&txt(o).startsWith('그림 글 ')&&im.length===1&&NEWPIC.test(im[0])&&im[0]!=='assets/images/t.png';
const back=await undoObjs(ids0);
return (ok&&back)||J({pd,n:nw.length,o,im,back,tst:toastT()});"""),
    ("(준비) 페이지 원본 복사 - 45° 그림 PI · 서식 글 상자 PT8 · PT11 · 괄호 + 사각형(PBR + PR2 Shift) · 문단 기준 PA(화면 자리 기록) → 보관 PI45 · PT8 · PT11 · PBR · PA",
     r"""const out={};
for(const [id,nm] of [['PI','PI45'],['PT8','PT8'],['PT11','PT11']]){await esc(); await downC(id); const c=await copyEv(); keep(nm,c); const r=LSC()||{}; out[nm]=(r.portable||[]).map(x=>x.kind+(x.rot?'@'+x.rot:'')+(x.rich?'+rich':''));}
await esc(); await downC('PBR'); const e2=oe('PR2'), rr=e2.getBoundingClientRect(); await down(e2,{shiftKey:true,clientX:rr.left+rr.width/2,clientY:rr.top+rr.height/2}); const cb=await copyEv(); keep('PBR',cb); const rb=LSC()||{}; out.PBR=(rb.portable||[]).map(x=>x.kind+':'+(x.shape||x.label||''));
await esc(); await downC('PA'); const ca=await copyEv(); keep('PA',ca); const pa=oe('PA').getBoundingClientRect(), b4=q('#ed [data-id="p04"]').getBoundingClientRect(), b1=q('#ed [data-id="p01"]').getBoundingClientRect();
const edT=q('#ed').getBoundingClientRect().top, paO=O().find(o=>o.id==='PA');
sessionStorage.setItem('zc20_pa',J({obj:paO,dTopToAnchor:Math.round(pa.top-b4.top),dTopToFirst:Math.round(pa.top-b1.top),dLeftToFirst:Math.round(pa.left-b1.left),topEd:pa.top-edT,ppm:pa.height/paO.h})); await esc();
const ok=J(out.PI45)===J(['image@45'])&&J(out.PT8)===J(['shape+rich'])&&J(out.PT11)===J(['shape+rich'])&&J(out.PBR.slice().sort())===J(['other:bracket-l','shape:rect']);
return ok||J(out);"""),
    ("⑥a F6 슬라이드 30° 도형(R30) → 페이지 개체 rot 30 · 글 '삼십' · 실행 취소",
     r"""const c=load('R30'); if(!c) return 'no R30'; const {pd,nw,ids0}=await pasteObj(c,1); const o=nw[0]||{};
const ok=pd&&nw.length===1&&o.type==='shape'&&o.shape==='rect'&&o.rot===30&&txt(o)==='삼십';
const back=await undoObjs(ids0); return (ok&&back)||J({pd,nw,back});"""),
    ("⑦ F6 슬라이드 묶음(90° · 자식 사각형 100×100 · 가로 선 80) → 페이지 = 사각형 rot 90 · 선은 세로(끝점이 보이던 대로) · 선 가운데 x = 사각형 가운데 x · 선 위끝 = 사각형 가운데 + 70 · 길이 80(×배율) · 실행 취소",
     r"""const c=load('SG'); if(!c) return 'no SG'; const {pd,nw,ids0}=await pasteObj(c,2); const rc=nw.find(o=>o.shape==='rect')||{}, ln=nw.find(o=>o.shape==='line')||{};
const s=(rc.w||0)/100, rcx=rc.x+rc.w/2, rcy=rc.y+rc.h/2, lx=ln.x+(ln.w||0)/2;
const g={s:+s.toFixed(4),rect:{x:rc.x,y:rc.y,w:rc.w,h:rc.h,rot:rc.rot},line:{x:ln.x,y:ln.y,w:ln.w,h:ln.h,flip:ln.flip},dx:+(lx-rcx).toFixed(2),dTop:+((ln.y-rcy)/(s||1)).toFixed(2),len:+((ln.h||0)/(s||1)).toFixed(2)};
const ok=pd&&nw.length===2&&rc.rot===90&&Math.abs(rc.w-rc.h)<0.2&&!ln.rot&&Math.abs(lx-rcx)<0.6&&(ln.w||0)<0.6&&Math.abs(ln.h-80*s)<0.6&&Math.abs(ln.y-rcy-70*s)<0.6;
const back=await undoObjs(ids0); return (ok&&back)||J({pd,n:nw.length,g,back});"""),
    ("⑨a F6③ 슬라이드 글 상자 '가 **굵게** *기울임* __밑줄__ [[#FF0000|빨강]]'(가운데 · 20px) → 페이지 = 문단 하나 가운데 · run 굵게 · 기울임 · 밑줄 · 빨강(#FF0000) · 모든 run 15pt · 표기 글자 · U+200A/U+200B 없음 · 실행 취소",
     r"""const c=load('T9'); if(!c) return 'no T9'; const {pd,nw,ids0}=await pasteObj(c,1); const o=nw[0]||{}; const ps=(o.blocks||[]).filter(b=>b.type==='p'), rs=runsOf(o);
const R=(t)=>rs.find(r=>String(r.t).includes(t))||{}; const all=rs.map(r=>r.t).join('');
const ok=pd&&nw.length===1&&ps.length===1&&ps[0].align==='center'&&R('굵게').b===true&&!R('굵게').i&&R('기울임').i===true&&R('밑줄').u===true&&up(R('빨강').c)==='#FF0000'&&rs.every(r=>r.size===15)&&all==='가 굵게 기울임 밑줄 빨강'&&zw(all)===0&&!/\*\*|__|\[\[/.test(all);
const back=await undoObjs(ids0); return (ok&&back)||J({pd,n:nw.length,ps,back});"""),
    ("⑨b F6③ 슬라이드 두 줄 글 상자 → 페이지 문단 2개('첫 줄' · '둘째 줄') · 실행 취소",
     r"""const c=load('T9B'); if(!c) return 'no T9B'; const {pd,nw,ids0}=await pasteObj(c,1); const o=nw[0]||{}; const ps=(o.blocks||[]).filter(b=>b.type==='p').map(runsT);
const ok=pd&&nw.length===1&&J(ps)===J(['첫 줄','둘째 줄']); const back=await undoObjs(ids0); return (ok&&back)||J({pd,ps,back});"""),
    ("⑩ F6③ 링크 글 '[[link:https://example.com/a|웹]] 그리고 [[link:#3|쪽]]' → 페이지 run '웹' link https://example.com/a · '쪽' 은 글만(link 없음) / 타원 글 → 문단 가운데 · 각각 실행 취소",
     r"""const c=load('TL'); if(!c) return 'no TL'; const a=await pasteObj(c,1); const o=a.nw[0]||{}; const rs=runsOf(o); const web=rs.find(r=>r.t==='웹')||{}, pg=rs.find(r=>String(r.t).includes('쪽'))||{};
const okL=a.pd&&txt(o)==='웹 그리고 쪽'&&web.link==='https://example.com/a'&&!pg.link; const backL=await undoObjs(a.ids0);
const c2=load('EL'); const b=await pasteObj(c2,1); const e=b.nw[0]||{}; const p0=((e.blocks||[])[0])||{};
const okE=b.pd&&e.shape==='ellipse'&&p0.align==='center'&&runsT(p0)==='타원 글'; const backE=await undoObjs(b.ids0);
return (okL&&backL&&okE&&backE)||J({okL,rs,backL,okE,e:{shape:e.shape,blocks:e.blocks},backE});"""),
    ("(쪽 끝) 늦춰 저장이 끝날 때까지 기다림", r"""await until(()=>!S.dirty,8000); return true;"""),
]

# ---------------------------------------------------------------- 시트(첫 방문) - ④ 시트 → 시트 · ⑥ · ⑨ 받기 · 원본 복사
SH_HELP = COMMON + r"""
const downD=async(id)=>{const el=de(id); if(!el) return false; const r=el.getBoundingClientRect(); await down(el,{clientX:r.left+r.width/2,clientY:r.top+r.height/2}); return true;};
const pasteDr=async(c,n,ms)=>{await focusG(14,1); const ids0=DID(); const pd=await pasteEv(c,ED()); await until(()=>newDr(ids0).length>=(n||1),ms||8000); await w(500); return {pd,nw:newDr(ids0),ids0};};
const undoDr=async(ids0)=>{let k=0; while(k<4&&DR().length!==ids0.length){await undo();k++;} return J(DID())===J(ids0);};
"""
SH = [
    ("④c F5 다른 작업 공간 시트 그림 img → 원본 그대로(at · w · h 같음 · dx dy +16) · src = 새로 올린 assets/images/…(/api/image 1번) · 실행 취소",
     r"""await focusG(0,0); await downD('img'); const c0=await copyEv('copy',ED()); const d0=JSON.parse(J(DR().find(d=>d.id==='img'))); await focusG(0,0);
window.__FAKE={k:'/w/zzother/'}; const u0=nU(/\/api\/image/); const {pd,nw,ids0}=await pasteDr(foreign(c0),1,10000); window.__FAKE=null; const d=nw[0]||{};
const ok=pd&&nw.length===1&&d.type==='image'&&d.at===d0.at&&d.w===d0.w&&d.h===d0.h&&(+d.dx||0)-(+d0.dx||0)===16&&(+d.dy||0)-(+d0.dy||0)===16&&NEWPIC.test(d.src||'')&&d.src!=='assets/images/t.png'&&nU(/\/api\/image/)-u0===1;
const back=await undoDr(ids0); return (ok&&back)||J({pd,nw,d0,ups:nU(/\/api\/image/)-u0,back,tst:toastT()});"""),
    ("④d F5 다른 작업 공간 시트 도형 SH(20°) → 원본 그대로(rot 20 · 글 · 채움 · dx dy +16) · 실행 취소",
     r"""await focusG(0,0); await downD('SH'); const c0=await copyEv('copy',ED()); const d0=JSON.parse(J(DR().find(d=>d.id==='SH'))); keep('XS20',c0); const r=LSC()||{}; await focusG(0,0);
const {pd,nw,ids0}=await pasteDr(foreign(c0),1,8000); const d=nw[0]||{};
const ok=pd&&nw.length===1&&d.type==='shape'&&d.rot===20&&d.text==='시트 도형'&&up(d.fill)==='#FFEEAA'&&(+d.dx||0)-(+d0.dx||0)===16&&J((r.portable||[]).map(x=>x.rot))===J([20]);
const back=await undoDr(ids0); return (ok&&back)||J({pd,nw,portable:r.portable,back});"""),
    ("⑥b F6 슬라이드 30° 도형(R30) → 시트 도형 rot 30 · 글 '삼십' · 실행 취소",
     r"""const c=load('R30'); if(!c) return 'no R30'; const {pd,nw,ids0}=await pasteDr(c,1); const d=nw[0]||{};
const ok=pd&&nw.length===1&&d.type==='shape'&&d.shape==='rect'&&d.rot===30&&d.text==='삼십'; const back=await undoDr(ids0); return (ok&&back)||J({pd,nw,back});"""),
    ("⑨c F6③ 슬라이드 서식 글 상자(T9) → 시트 = 글만('가 굵게 기울임 밑줄 빨강' · 표기 없음 · rich 없음) · 실행 취소",
     r"""const c=load('T9'); if(!c) return 'no T9'; const {pd,nw,ids0}=await pasteDr(c,1); const d=nw[0]||{};
const ok=pd&&nw.length===1&&d.type==='shape'&&d.text==='가 굵게 기울임 밑줄 빨강'&&!('rich' in d)&&!('blocks' in d); const back=await undoDr(ids0); return (ok&&back)||J({pd,nw,back});"""),
    ("(쪽 끝) 늦춰 저장이 끝날 때까지 기다림", r"""await until(()=>!S.dirty,8000); return true;"""),
]

# ---------------------------------------------------------------- 슬라이드(둘째 방문) - ⑥ ⑧ ⑪ ⑫
SL2 = [
    ("⑥c F6 페이지 45° 그림(PI45) → 슬라이드 그림 rot 45 · 실행 취소",
     r"""await goS(2); await esc(); const c=load('PI45'); if(!c) return 'no PI45'; const {pd,nw,ids0}=await pasteWait(c,1); const e=nw[0]||{};
const ok=pd&&nw.length===1&&e.type==='image'&&e.rot===45; await undo(); const back=J(ids())===J(ids0); return (ok&&back)||J({pd,nw,back});"""),
    ("⑥d F6 시트 20° 도형(XS20) → 슬라이드 rect rot 20 · 글 '시트 도형' · 실행 취소",
     r"""await goS(2); await esc(); const c=load('XS20'); if(!c) return 'no XS20'; const {pd,nw,ids0}=await pasteWait(c,1); const e=nw[0]||{};
const ok=pd&&nw.length===1&&e.type==='rect'&&e.rot===20&&e.text==='시트 도형'; await undo(); const back=J(ids())===J(ids0); return (ok&&back)||J({pd,nw,back});"""),
    ("⑧ F6 페이지 글 상자(가운데 · '굵게' 만 굵게 · 모두 빨강 · 14pt) → 슬라이드 = text '보통 **굵게** 끝' · align center · color #FF0000 · size 18~20(14pt ≈ 18.7px) · 실행 취소",
     r"""await goS(2); await esc(); const c=load('PT8'); if(!c) return 'no PT8'; const {pd,nw,ids0}=await pasteWait(c,1); const e=nw[0]||{};
const ok=pd&&nw.length===1&&e.text==='보통 **굵게** 끝'&&e.align==='center'&&up(e.color)==='#FF0000'&&e.size>=18&&e.size<=20&&!e.bold;
await undo(); const back=J(ids())===J(ids0); return (ok&&back)||J({pd,e:{type:e.type,text:e.text,align:e.align,color:e.color,size:e.size,bold:e.bold},back});"""),
    ("⑫ F5 페이지 괄호 + 사각형 → 슬라이드 = 사각형 하나 · 알림 '개체 1개를 붙였습니다 - 1개는 화면 사이에 옮길 수 없는 종류(bracket-l)라 뺐습니다' · 실행 취소",
     r"""await goS(2); await esc(); const c=load('PBR'); if(!c) return 'no PBR'; const {pd,nw,ids0}=await pasteWait(c,1); const tst=toastT();
const ok=pd&&nw.length===1&&nw[0].type==='rect'&&tst==='개체 1개를 붙였습니다 - 1개는 화면 사이에 옮길 수 없는 종류(bracket-l)라 뺐습니다';
await undo(); const back=J(ids())===J(ids0); return (ok&&back)||J({pd,nw:nw.map(e=>e.type),tst,back});"""),
    ("⑪a (준비) F6 페이지 글 상자 PT11(가운데 · 굵은 · 기울인 · #0055AA) → 슬라이드 text '**굵은** *기울인*'(기울임 앞뒤 U+200B 는 F8 표기 규칙 - 빼고 견줌) · 가운데 · #0055AA → 그 요소를 다시 복사해 보관 SP11(rich 있음) · 실행 취소",
     r"""await goS(2); await esc(); const c=load('PT11'); if(!c) return 'no PT11'; const {pd,nw,ids0}=await pasteWait(c,1); const e=nw[0]||{};
await esc(); await down(e.id); const c2=await copyEv(); keep('SP11',c2); const r=LSC()||{}; await esc(); await undo(); const back=J(ids())===J(ids0);
const ok=pd&&nw.length===1&&e.text.replace(/\u200b/g,'')==='**굵은** *기울인*'&&e.align==='center'&&up(e.color)==='#0055AA'&&r.kind==='slide'&&!!((r.portable||[])[0]||{}).rich;
return (ok&&back)||J({pd,e:{type:e.type,text:e.text,align:e.align,color:e.color,size:e.size},portable:r.portable,back});"""),
    ("(info) 새 알림 문구의 영어 사전(i18n/en.js) 항목 - 시트 연결 끊음 · 그림 가져오지 못함 · 화면 사이 옮길 수 없는 종류 · 개체 n개를 붙였습니다",
     r"""const t=await (await fetch('/studio/i18n/en.js')).text(); const has=(s)=>t.includes(s);
const tr=(s)=>{try{const L=(window.NEXA_LOCALES||{}).en; if(!L) return null; if(L.dict[s]) return L.dict[s]; for(const [re,v] of L.patterns||[]) if(re.test(s)) return s.replace(re,v); return '(없음)';}catch(e){return 'err';}};
const S1=['시트 연결 1개는 끊고 값만 붙였습니다','그림 1개는 가져오지 못했습니다','개체 1개를 붙였습니다','개체 1개를 붙였습니다 - 1개는 화면 사이에 옮길 수 없는 종류(bracket-l)라 뺐습니다'];
return J({inFile:{'끊고 값만':has('끊고 값만'),'가져오지 못했습니다':has('가져오지 못했습니다'),'옮길 수 없는 종류':has('옮길 수 없는 종류'),'개체 (\\d+)개를 붙였습니다':has('개체 (\\\\d+)개를 붙였습니다')||has('개체 (\\d+)개를')},loaded:!!(window.NEXA_LOCALES&&NEXA_LOCALES.en),tr:S1.map(s=>[s,tr(s)])});"""),
    ("(쪽 끝) 늦춰 저장이 끝날 때까지 기다림", r"""const ok=await until(()=>!S.dirty,15000); return ok?true:'dirty 가 풀리지 않음';"""),
]

# ---------------------------------------------------------------- 페이지(둘째 방문) - ⑥ 시트 → 페이지 · ⑪ 왕복
PG2 = [
    ("⑥e F6 시트 20° 도형(XS20) → 페이지 개체 rot 20 · 글 '시트 도형' · 실행 취소",
     r"""const c=load('XS20'); if(!c) return 'no XS20'; const {pd,nw,ids0}=await pasteObj(c,1); const o=nw[0]||{};
const ok=pd&&nw.length===1&&o.type==='shape'&&o.rot===20&&txt(o)==='시트 도형'; const back=await undoObjs(ids0); return (ok&&back)||J({pd,nw,back});"""),
    ("⑪b F6 왕복 페이지 → 슬라이드 → 페이지(SP11) → 문단 가운데 · run '굵은' 굵게 · '기울인' 기울임 · 둘 다 #0055AA · 글 '굵은 기울인' · 실행 취소",
     r"""const c=load('SP11'); if(!c) return 'no SP11'; const {pd,nw,ids0}=await pasteObj(c,1); const o=nw[0]||{}; const ps=(o.blocks||[]).filter(b=>b.type==='p'), rs=runsOf(o);
const R=(t)=>rs.find(r=>String(r.t).includes(t))||{};
const ok=pd&&nw.length===1&&ps.length===1&&ps[0].align==='center'&&txt(o)==='굵은 기울인'&&R('굵은').b===true&&!R('굵은').i&&R('기울인').i===true&&!R('기울인').b&&up(R('굵은').c)==='#0055AA'&&up(R('기울인').c)==='#0055AA';
const back=await undoObjs(ids0); return (ok&&back)||J({pd,ps,back});"""),
    ("(쪽 끝) 늦춰 저장이 끝날 때까지 기다림", r"""await until(()=>!S.dirty,8000); return true;"""),
]

# ---------------------------------------------------------------- 다른 페이지 문서 - (info) 문단 기준 개체 자리
PGB = [
    # 0.25.224 PG-177(0dfa960) 부터 판정 - 전에는 (info) 로 첫 블록에 매여 +103px 이 +19px 로 어긋나는 것을 덤프했다
    ("PG-177 문단 기준 페이지 개체 PA(원본 문서 p04 + 3mm · rel para)를 다른 문서(zc20pageb · p04 없음)에 Ctrl+V → 매인 블록 = 본문 위끝 기준 원본 높이를 넘지 않는 마지막 블록(문서 끝을 넘으면 마지막 블록 q03 · dy 는 그 블록 높이 안) · rel para · x 원본 + 2mm · 화면 위끝 = 그 블록 위끝 + dy + 2mm(±2px) · 문서 끝 안이면 원본 높이 + 2mm · _top 없음 · 실행 취소",
     r"""const c=load('PA'); if(!c) return 'no PA'; const src=JSON.parse(sessionStorage.getItem('zc20_pa')||'null'); if(!src||!src.ppm) return 'no src geo';
const {pd,nw,ids0}=await pasteObj(c,1,8000,'q02'); const o=nw[0]||{}; await w(300); const el=oe(o.id), e0=q('#ed').getBoundingClientRect().top;
const pr=el&&el.getBoundingClientRect(), ppm=pr?pr.height/o.h:0, vis=pr?pr.top-e0:null, ySrc=src.topEd/src.ppm;
const L=B().map(b=>{const x=q('#ed [data-id="'+b.id+'"]'); if(!x) return null; const r=x.getBoundingClientRect(); return {id:b.id,top:(r.top-e0)/ppm,h:r.height/ppm};}).filter(Boolean);
let best=null,last=null; for(const x of L){ if(!last||x.top+x.h>=last.top+last.h) last=x; if(x.top<=ySrc+0.05&&(!best||x.top>=best.top)) best=x; }
const end=ySrc>last.top+last.h, ex=end?{...last,dy:Math.max(0,Math.min(ySrc-last.top,last.h))}:best?{...best,dy:ySrc-best.top}:{...L[0],dy:ySrc-L[0].top};
const ok=pd&&nw.length===1&&o.anchor===ex.id&&o.rel==='para'&&Math.abs(o.x-src.obj.x-2)<0.01&&Math.abs(o.y-(ex.dy+2))<=0.3&&Math.abs(vis-(ex.top+ex.dy+2)*ppm)<=2&&(end||Math.abs(vis-(ySrc+2)*ppm)<=2)&&!('_top' in o);
const back=await undoObjs(ids0);
return (ok&&back)||J({pd,src:{anchor:src.obj.anchor,y:src.obj.y,topEd:src.topEd,ppm:src.ppm,ySrc},got:{anchor:o.anchor,rel:o.rel,x:o.x,y:o.y,vis,ppm},ex,end,back});"""),
    ("(쪽 끝) 늦춰 저장이 끝날 때까지 기다림 · 복사 PNG 설정 되돌림", r"""await until(()=>!S.dirty,8000); localStorage.removeItem('nexa-clipPng'); return true;"""),
]


def steps(prefix, help_, lst, timeout=60000):
    # '(info)' 단계 = 판정 없이 결과 글을 찍는다(smoke dump)
    return [{"name": n, "js": prefix + help_ + "\n" + js, "timeout": timeout, **({"dump": True} if "(info)" in n else {})} for n, js in lst]


doc = {"base": "http://127.0.0.1:5667", "timeout": 900, "ignoreErrors": "127\\.0\\.0\\.1:5999|/w/zzother/|none2?\\.png|sheet-range|zc20nolink", "pages": [
    {"url": "/studio/#tbltest/1", "wait": 2500, "steps": [{"name": "클립 220 시험 문서 만들기(슬라이드 zc20slide · 페이지 zc20page · zc20pageb · 시트 zc20sheet) · 복사 PNG 끔", "js": MAKE}]},
    {"url": "/studio/#zc20slide/1", "wait": 2500, "steps": steps(SPRE, SL_HELP, SL1)},
    {"url": "/studio/page.html?deck=zc20page", "wait": 2500, "steps": steps(PPRE, PG_HELP, PG1)},
    {"url": "/studio/sheet.html?deck=zc20sheet", "wait": 2500, "steps": steps(XPRE, SH_HELP, SH)},
    {"url": "/studio/#zc20slide/2", "wait": 2500, "steps": steps(SPRE, SL_HELP, SL2)},
    {"url": "/studio/page.html?deck=zc20page&r=2", "wait": 2500, "steps": steps(PPRE, PG_HELP, PG2)},
    {"url": "/studio/page.html?deck=zc20pageb", "wait": 2500, "steps": steps(PPRE.replace('[data-id="p01"]', '[data-id="q01"]'), PG_HELP, PGB)},
]}
out = SC / "clip220_ui_test.json"
out.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
print("ok", out)
