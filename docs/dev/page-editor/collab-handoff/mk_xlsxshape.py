# XLSX 도형 · 선 가져오기(0.26.68 - 개발 커밋 bd7a78f · sheet_import.py 만 바뀜) 화면 시나리오 → studio/tests/scenarios/xlsxshape_test.json
#   바뀐 것: sheet_import._import_pictures 가 그림 없는 앵커의 xdr:sp · xdr:cxnSp 를 새 _sp_drawing 으로 시트 벡터 도형 {type:"shape", id:"shape"+n …} 으로 가져온다
#     (Excel 없이 - NEXA_SLIDE_NO_OFFICE=1 이면 _import_shapes 의 export_shapes 가 [] 라 이 길로 온다). 자리 = 그림과 같은 _anchor_box · 돌린 상자 = _pic_unrot.
#   ※ 서버(5667)는 반드시 NEXA_SLIDE_NO_OFFICE=1 로 띄운 것이어야 한다 - 아니면 가져오기 단계에서 Excel 이 뜬다(도형이 있으면 needs_excel 이 참).
#     화면에서 그 설정을 알아낼 API 가 없어 시나리오가 미리 막지 못한다(verify.py 기본 = NO_OFFICE 켬 · clipx_run.py 는 부른 셸 환경을 물려받는다).
#   흐름 = 시트 덱 zxs(그림 1 + 도형 19) PUT → POST /api/export/zxs(XLSX) → drawing1.xml 꼴 → POST /api/decks {action:'import'} → 새 시트 drawings 대조 →
#     경고 → 가져온 문서를 다시 내보내기 · 다시 가져오기(같은 도형) → 원본 · 가져온 문서를 시트 편집기로 열어 화면 자리 · 속성 탭 대조 → 정리.
#   기대값의 근거:
#     · 도형 s1~s6 · l1~l5 = studio/tests/xlsx_shape_roundtrip_test.py SHAPES 그대로(같은 값 · 그 시험의 WANT = 원본 + dx · dy 없으면 0 - "왕복 {id}" 줄).
#       같은 묶음이 xlsx_shape_import_test.py 13절(SRC a~l4 · same(...))에도 있다 - 바뀌는 것은 dx · dy 0 채움뿐.
#     · 그림 i1 = roundtrip_test "그림 하나 - 전과 같은 이름 d01-01 · 투명도"(src 끝 /d01-01.png · opacity 0.7) · 도형 id = "shape1~"(같은 시험 "도형 N개가 벡터 도형으로").
#     · 이 시나리오에서 더한 x1~x6 · l6 · l7 (왕복에서 바뀌는 값 - 의도):
#       x1 line 키 없음 → {c:"#333333", w:1}: export_xlsx._export `ln = dr.get("line", {})` · `_shape_rgb(None) or ("#333333", 0)` · width 1 → import _sp_line.
#       x2 닫힌 도형 dash sysDot → dot: XL_DASH sysDot → XlsxWriter round_dot(→ prstDash sysDot) → DASH_FROM sysDot = dot(import_test 5절 "선 모양 9가지").
#          선 색 #C0000080 → 투명도 round((1-128/255)×100)=50 → a:alpha 50000 → round(0.5×255)=128 → 80 그대로.
#       x3 채움 #2E75B6B3 → 그대로(바뀌지 않음 - 확인): _shape_sp alpha() 가 채움 srgbClr 에 a:alpha round(179/255×100000)=70196 을 쓰고 import_pptx._color 가 round(0.70196×255)=179=B3 으로 읽는다
#          (정수 % 투명도 길 - XlsxWriter transparency - 은 선 색에만: x2 의 80 은 50% → 128 로 같아진다). 생성 전 오프라인 확인(export_xlsx.export → sheet_import.to_doc · NO_OFFICE)에서 B3 을 실측.
#       x4 round + radius 12(120×60) → rect + radius 12: _shape_sp adj = int(12/60×100000)=20000 ≠ 16667 → _sp_drawing rect + round(0.2×60,1)=12
#          (import_test 1절 "roundRect adj 12500 = rect + radius 7.5" 와 같은 규칙 · adj 16667 만 round - s2).
#       x5 shadow {blur:4} → {blur:4, dx:2, dy:3, color:"#000000", alpha:0.3}: shadow_spec 이 SHADOW_DEF 로 채워 쓰고 _sp_shadow 가 다섯 키로 읽는다
#          (import_test 8절 "기본값과 같은 객체 - true 가 아니라 객체로").
#       x6 shadow true → true(import_test 8절 "true(고정 글 SHADOW_TRUE_XML)").
#       l6 선 dash sysDot → dot: line_xml LN_DASH sysDot → sysDot → DASH_FROM dot.
#       l7 화살표 arrowStart 만 → arrowEnd {type:"triangle", size:"lg"} 더함: ends_xml → arrow_of(end) = 옛 head 기본 end = 삼각 lg(w · len 있음) → ends_from_ln
#          (import_test 4절 "ends_xml 의 역" · head 키는 생기지 않는다).
#     · 경고: 모두 옮겼으므로 '도형' 이 든 줄이 없다(roundtrip_test "경고에 도형 건너뜀 · 근사 줄이 없음" · import_test 13절 "왕복 - 도형 9개 · 경고 없음").
#       못 옮긴 것이 있을 때의 문구(N = 실제로 못 옮긴 수)는 import_test 12절 - 이 시나리오의 우리 출력에는 없다.
#     · drawing1.xml 꼴(수 = 위 규칙에서 셈): xdr:cxnSp 7(선 · 화살표) · xdr:sp 12(닫힌 도형) · xdr:pic 1 · prstDash sysDot 2(x2 · l6) ·
#       roundRect 3(s2 16667 · s4 20000 · x4 20000) · "val 16667" 1 · a:outerShdw 3(s3 · x5 · x6). 다시 내보낸 것도 같은 수(dot → sysDot · rect+radius → roundRect).
#     · 화면: 시트 shapeHtml 은 style left/top = 칸 자리 + dx/dy · width/height = w/h(px) - 원본 덱 화면과 ±3px · lined · data-rot · data-fliph · data-link 같음.
#     · 속성 탭(#sp-props · NexaShape.rows): 선 모양 button[data-ns=dash].on(sysDot 도 dot 으로 켜짐 · line null = none) · input[data-ns=lw] · [data-ns-more=lc|fill] data-now ·
#       input[data-ns=radius] · button[data-ns=shadow].on · input[data-ns=shblur] · 화살촉 button[data-ns="arrowEnd.type"].on …
#   다루지 않는 것: Excel 을 띄우는 길(_import_shapes · needs_excel) · 글 상자 글 정렬(시트 도형에 필드가 없다).
#   남는 것: 가져온 그림(작업 공간 assets/sheets/<가져온 id>/d01-01.png 두 벌) · 시트 원본(out/import) · 내보낸 xlsx(out) - 지우는 API 가 없다(시험 작업 공간 안).
# 실행: 나중에(5667 · testlock 이 빌 때 · NEXA_SLIDE_NO_OFFICE=1 서버) 협업 세션이 - 이 생성기는 JSON 만 만든다.
#   생성: ~/.pyenv/pyenv-win/versions/3.14.10/python.exe docs/dev/page-editor/collab-handoff/mk_xlsxshape.py [--out <json>]
import json
import sys
from pathlib import Path

SC = Path(__file__).resolve().parents[4] / "studio" / "tests" / "scenarios"
IMG = "assets/images/t.png"
DID = "zxs"


def jd(o):
    return json.dumps(o, ensure_ascii=False)


# ---------------------------------------------------------------- 시험 덱(그림 1 + 도형 19)
# s1~s6 · l1~l5 = xlsx_shape_roundtrip_test.py SHAPES 그대로
SHAPES = [
    {"type": "shape", "id": "s1", "shape": "rect", "at": "B2", "dx": 4, "dy": 6, "w": 160, "h": 80, "fill": "#EEEEEE", "line": {"c": "#0000FF", "w": 2.5, "dash": "dash"}, "text": "가 <b>&\n둘째 줄"},
    {"type": "shape", "id": "s2", "shape": "round", "at": "F2", "w": 120, "h": 60, "fill": "#FF000080", "line": None, "rot": 30, "flipH": True},
    {"type": "shape", "id": "s3", "shape": "ellipse", "at": "B10", "w": 100, "h": 100, "fill": {"gradient": {"angle": 45, "stops": ["#FF0000", "#0000FF"]}},
     "line": {"c": "#333333", "w": 1}, "shadow": {"blur": 8, "dx": 3, "dy": 4, "color": "#222222", "alpha": 0.4}, "link": "https://example.com/c"},
    {"type": "shape", "id": "s4", "shape": "rect", "at": "F10", "w": 120, "h": 50, "radius": 10, "line": {"c": "#00AA00", "w": 1, "dash": "lgDashDot"},
     "effect": "glow", "effectLevel": 1, "effectColor": "#00FF00"},
    {"type": "shape", "id": "s5", "shape": "rect", "at": "B18", "w": 100, "h": 40, "rot": 90, "line": {"c": "#333333", "w": 1}, "link": "#탭!A1"},
    {"type": "shape", "id": "s6", "shape": "rect", "at": "F18", "w": 160, "h": 80, "text": "글 상자", "fill": "#FFFFFF", "line": {"c": "#333333", "w": 1}},
    {"type": "shape", "id": "l1", "shape": "line", "at": "J2", "dx": 4, "dy": 12, "w": 160, "h": 0, "line": {"c": "#000000", "w": 1}},
    {"type": "shape", "id": "l2", "shape": "arrow", "at": "J6", "w": 120, "h": 60, "flip": True, "line": {"c": "#C00000", "w": 2, "dash": "sysDash"}, "head": "both"},
    {"type": "shape", "id": "l3", "shape": "line", "at": "J12", "w": 100, "h": 40, "line": {"c": "#0000FF80", "w": 1.5},
     "arrowStart": {"type": "oval", "size": "sm"}, "arrowEnd": {"type": "stealth", "size": "lg"}},
    {"type": "shape", "id": "l4", "shape": "arrow", "at": "J18", "w": 100, "h": 40, "line": {"c": "#000000", "w": 1}},
    {"type": "shape", "id": "l5", "shape": "arrow", "at": "J22", "w": 100, "h": 40, "line": {"c": "#000000", "w": 1}, "head": "none"},
    # 이 시나리오에서 더한 것(왕복에서 값이 바뀌는 경우)
    {"type": "shape", "id": "x1", "shape": "rect", "at": "P2", "w": 120, "h": 60, "fill": "#FFF59D"},
    {"type": "shape", "id": "x2", "shape": "rect", "at": "P8", "w": 120, "h": 60, "fill": "#FFFFFF", "line": {"c": "#C0000080", "w": 1.5, "dash": "sysDot"}},
    {"type": "shape", "id": "x3", "shape": "rect", "at": "P14", "w": 120, "h": 60, "fill": "#2E75B6B3", "line": {"c": "#333333", "w": 1}},
    {"type": "shape", "id": "x4", "shape": "round", "at": "P20", "w": 120, "h": 60, "radius": 12, "fill": "#EEEEEE", "line": {"c": "#333333", "w": 1}},
    {"type": "shape", "id": "x5", "shape": "rect", "at": "T2", "w": 120, "h": 60, "fill": "#FFFFFF", "line": {"c": "#333333", "w": 1}, "shadow": {"blur": 4}},
    {"type": "shape", "id": "x6", "shape": "ellipse", "at": "T8", "w": 80, "h": 80, "fill": "#DDEBF7", "line": {"c": "#1F4E79", "w": 2}, "shadow": True},
    {"type": "shape", "id": "l6", "shape": "line", "at": "J26", "dy": 10, "w": 140, "h": 0, "line": {"c": "#7030A0", "w": 2, "dash": "sysDot"}},
    {"type": "shape", "id": "l7", "shape": "arrow", "at": "J30", "w": 120, "h": 40, "line": {"c": "#000000", "w": 1}, "arrowStart": {"type": "oval", "size": "med"}},
]
IMGD = {"type": "image", "id": "i1", "src": IMG, "at": "N2", "w": 120, "h": 60, "opacity": 0.7}
DECK = {"id": DID, "title": "XLSX 도형 왕복 시험 시트", "kind": "sheet", "slides": [], "sheets": [
    {"id": "t1", "name": "탭", "cells": {"A1": "값"}, "drawings": [IMGD] + SHAPES}]}

# 왕복에서 바뀌는 값(의도 - 머리 주석의 근거)
CHANGE = {
    "x1": {"line": {"c": "#333333", "w": 1}},
    "x2": {"line": {"c": "#C0000080", "w": 1.5, "dash": "dot"}},
    "x4": {"shape": "rect"},
    "x5": {"shadow": {"blur": 4, "dx": 2, "dy": 3, "color": "#000000", "alpha": 0.3}},
    "l6": {"line": {"c": "#7030A0", "w": 2, "dash": "dot"}},
    "l7": {"arrowEnd": {"type": "triangle", "size": "lg"}},
}
WANT = [{"dx": 0, "dy": 0, **{k: v for k, v in s.items() if k not in ("type", "id")}, **CHANGE.get(s["id"], {})} for s in SHAPES]
OIDS = [s["id"] for s in SHAPES]
NEW = {s["id"]: f"shape{i + 1}" for i, s in enumerate(SHAPES)}
# drawing1.xml 꼴(수) - 처음 내보내기 · 다시 내보내기 같음
XC = {"cxn": 7, "sp": 12, "pic": 1, "sysDot": 2, "rr": 3, "adj0": 1, "shdw": 3}
# 속성 탭 기대(가져온 문서에서 고른 도형 하나씩) - 없는 칸은 null
PROPS = [
    ("s1", {"id": "shape1", "at": "B2", "shape": "rect", "dash": "dash", "lw": "2.5", "lc": "#0000FF", "fill": "#EEEEEE"}),
    ("s2", {"shape": "round", "dash": "none", "lc": None, "fill": "#FF000080"}),
    ("x1", {"shape": "rect", "dash": "solid", "lw": "1", "lc": "#333333", "fill": "#FFF59D"}),
    ("x2", {"dash": "dot", "lw": "1.5", "lc": "#C0000080"}),
    ("x4", {"shape": "rect", "radius": "12"}),
    ("x5", {"sh": "1", "shblur": "4"}),
    ("x6", {"shape": "ellipse", "sh": "1", "lc": "#1F4E79"}),
    ("l6", {"shape": "line", "dash": "dot", "lw": "2", "lc": "#7030A0"}),
    ("l7", {"shape": "arrow", "aS": "oval", "aE": "triangle", "aEs": "lg"}),
]
PROPW = [[NEW[o], o, e] for o, e in PROPS]

# ---------------------------------------------------------------- 공용(모든 단계 앞)
H = r"""const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s); const J=(o)=>JSON.stringify(o);
const SK=(o)=>Array.isArray(o)?o.map(SK):o&&typeof o==='object'?Object.keys(o).sort().reduce((a,k)=>(a[k]=SK(o[k]),a),{}):o; const JK=(o)=>J(SK(o));
const SS=(k)=>sessionStorage.getItem(k); const SSset=(k,v)=>sessionStorage.setItem(k,typeof v==='string'?v:J(v)); const SSdel=(k)=>sessionStorage.removeItem(k);
const SJ=(k)=>{ try{ return JSON.parse(sessionStorage.getItem(k)||'null'); }catch(e){ return null; } };
const srv=async(id)=>{ const r=await fetch('/api/deck/'+encodeURIComponent(id),{cache:'no-store'}); let j=null; try{ j=await r.json(); }catch(e){} return {st:r.status,j}; };
const post=async(u,b)=>{ const r=await fetch(u,{method:'POST',headers:{'Content-Type':'application/json'},body:J(b||{})}); let j=null; try{ j=await r.json(); }catch(e){} return {st:r.status,j}; };
const putD=async(id,d)=>(await fetch('/api/deck/'+encodeURIComponent(id)+'?force=1',{method:'PUT',headers:{'Content-Type':'application/json'},body:J(d)})).status;
const B64=(u)=>{ let s=''; for(let i=0;i<u.length;i+=0x8000) s+=String.fromCharCode.apply(null,u.subarray(i,i+0x8000)); return btoa(s); };
const unzip1=async(buf,name)=>{ const dv=new DataView(buf), u8=new Uint8Array(buf), td=new TextDecoder(); let e=buf.byteLength-22; while(e>=0&&dv.getUint32(e,true)!==0x06054b50) e--; if(e<0) return null;
  let p=dv.getUint32(e+16,true); const n=dv.getUint16(e+10,true);
  for(let i=0;i<n;i++){ const m=dv.getUint16(p+10,true), cs=dv.getUint32(p+20,true), fl=dv.getUint16(p+28,true), xl=dv.getUint16(p+30,true), cl=dv.getUint16(p+32,true), lo=dv.getUint32(p+42,true); const nm=td.decode(u8.subarray(p+46,p+46+fl));
    if(nm===name){ const s0=lo+30+dv.getUint16(lo+26,true)+dv.getUint16(lo+28,true), data=u8.subarray(s0,s0+cs); if(m===0) return td.decode(data); return await new Response(new Blob([data]).stream().pipeThrough(new DecompressionStream('deflate-raw'))).text(); }
    p+=46+fl+xl+cl; } return null; };
const cnt=(s,x)=>String(s||'').split(x).length-1;
const xget=async(id)=>{ const res=await fetch('/api/export/'+encodeURIComponent(id),{method:'POST'}); let j=null; try{ j=await res.json(); }catch(e){} const r={st:res.status, ok:!!(j&&j.ok), url:j&&j.url, xw:j&&j.warnings};
  if(!(r.st===200&&r.ok&&r.url)) return {r, buf:null}; const buf=await (await fetch(j.url,{cache:'no-store'})).arrayBuffer(); r.size=buf.byteLength; return {r, buf}; };
const XCNT=(xml)=>({cxn:cnt(xml,'<xdr:cxnSp '), sp:cnt(xml,'<xdr:sp '), pic:cnt(xml,'<xdr:pic>'), sysDot:cnt(xml,'<a:prstDash val="sysDot"/>'), rr:cnt(xml,'prst="roundRect"'), adj0:cnt(xml,'fmla="val 16667"'), shdw:cnt(xml,'<a:outerShdw ')});
const DRS=(d)=>((((d||{}).sheets||[])[0]||{}).drawings||[]); const SHP=(d)=>DRS(d).filter(x=>x.type==='shape'); const IMGS=(d)=>DRS(d).filter(x=>x.type==='image');
const SHPW=(ws)=>(ws||[]).map(String).filter(x=>/도형|비슷한 모양|옮기지 않았다\(Excel/.test(x));
const IMPX=async(buf,tag,title)=>await post('/api/decks',{action:'import',name:'zxs-'+tag+'-'+Date.now()+'.xlsx',title,data:B64(new Uint8Array(buf))});
const BOX=(el)=>[parseFloat(el.style.left), parseFloat(el.style.top), parseFloat(el.style.width), parseFloat(el.style.height), el.classList.contains('lined'), el.dataset.rot||null, el.dataset.fliph||null, el.dataset.link||null];
const WANT=__WANT__, OIDS=__OIDS__, XC=__XC__, PROPW=__PROPW__;
"""

# 시트 편집기(열린 문서 id = ID) 도우미 - 본보기 mk_propsfin.py SH 와 같은 고르기 · 속성 탭 열기
SHE = r"""const N=NexaSheet, X=N.x, S=N.S;
if(S.ti!==0){ X.switchTab(0); await w(600); }
const side=async()=>{ document.body.classList.remove('noside'); NexaSheetSide.showTab('props'); await w(250); NexaSheetSide.renderProps(true); await w(250); return !!q('#sp-props'); };
const blur=()=>{ const a=document.activeElement; if(a&&a!==document.body&&a.blur) a.blur(); };
const pickD=async(id)=>{ X.drawPick(id); await w(200); await side(); blur(); return J([...(S.drawSel||[])])===J([id]); };
const unsel=async()=>{ S.drawSel=null; X.markDrawings(); await w(200); };
const PV=()=>{ const h=q('#sp-props'); const g=(s)=>h?h.querySelector(s):null; const v=(s)=>{ const e=g(s); return e?e.value:null; }; const at=(s,k)=>{ const e=g(s); return e?e.getAttribute(k):null; };
  return {id:v('[data-d="id"]'), at:v('[data-d="at"]'), shape:v('select[data-d="shape"]'), dash:at('button[data-ns="dash"].on','data-v'), lw:v('input[data-ns="lw"]'), lc:at('[data-ns-more="lc"]','data-now'),
    fill:at('[data-ns-more="fill"]','data-now'), radius:v('input[data-ns="radius"]'), sh:at('button[data-ns="shadow"].on','data-v'), shblur:v('input[data-ns="shblur"]'),
    aS:at('button[data-ns="arrowStart.type"].on','data-v'), aE:at('button[data-ns="arrowEnd.type"].on','data-v'), aEs:at('button[data-ns="arrowEnd.size"].on','data-v')}; };
"""


def sub(js, **kw):
    for k, v in kw.items():
        js = js.replace("__" + k + "__", v)
    return js


def step(name, js, **kw):
    d = {"name": name, "js": sub(H, WANT=jd(WANT), OIDS=jd(OIDS), XC=jd(XC), PROPW=jd(PROPW)) + js}
    d.update(kw)
    return d


# ---------------------------------------------------------------- ⓪ 준비
MAKE = sub(r"""if(SS('zxs-lang')===null) SSset('zxs-lang',J(localStorage.getItem('nexa-lang')));
for(const k of Object.keys(sessionStorage)) if(/^zxs_/.test(k)) SSdel(k);
const r={put:await putD('zxs',__DECK__)}; const d=(await srv('zxs')).j||{}; const ds=DRS(d); const f=(id)=>ds.find(x=>x.id===id)||{};
r.kept=[!('line' in f('x1')), f('x2').line, f('x5').shadow, f('x6').shadow, f('l6').line, f('x4').shape, f('x4').radius, f('l7').arrowEnd===undefined, f('s2').line, ds.length];
return (r.put===200&&JK(r.kept)===JK([true,{c:'#C0000080',w:1.5,dash:'sysDot'},{blur:4},true,{c:'#7030A0',w:2,dash:'sysDot'},'round',12,true,null,20]))||J(r);""", DECK=jd(DECK))

# ---------------------------------------------------------------- ① 내보내기 → 가져오기
X1 = r"""const {r,buf}=await xget('zxs'); if(!buf) return J(r);
const xml=await unzip1(buf,'xl/drawings/drawing1.xml'); r.dr=!!xml; r.c=XCNT(xml);
const imp=await IMPX(buf,'a','XLSX 도형 왕복(가져온 시트)'); r.ist=imp.st; r.kind=imp.j&&imp.j.kind; r.iw=imp.j&&imp.j.warnings; r.err=imp.j&&imp.j.error;
if(imp.j&&imp.j.id){ SSset('zxs_id1',imp.j.id); SSset('zxs_res1',imp.j); const d=await srv(imp.j.id); r.dst=d.st; SSset('zxs_doc1',d.j); }
return (r.st===200&&r.ok&&r.dr&&JK(r.c)===JK(XC)&&r.ist===200&&r.kind==='sheet'&&!!SS('zxs_id1')&&r.dst===200)||J(r);"""

# ---------------------------------------------------------------- ② 가져온 drawings 대조
X2 = r"""const d=SJ('zxs_doc1'); if(!d) return '앞 단계에서 가져온 시트 문서 없음(zxs_doc1)';
const ds=DRS(d), sx=SHP(d), gx=IMGS(d); const r={n:sx.length, ids:sx.map(x=>x.id), bad:[]};
r.idOk=J(r.ids)===J(WANT.map((_,i)=>'shape'+(i+1)));
WANT.forEach((e,i)=>{ const o=sx[i]; if(!o){ r.bad.push({oid:OIDS[i],miss:true}); return; } const g={...o}; delete g.type; delete g.id; if(JK(g)!==JK(e)) r.bad.push({oid:OIDS[i],id:o.id,got:g,want:e}); });
r.img=gx.map(x=>({at:x.at,src:x.src,op:x.opacity,w:x.w,h:x.h})); r.imgOk=gx.length===1&&String(gx[0].src||'').endsWith('/d01-01.png')&&gx[0].opacity===0.7&&gx[0].at==='N2'&&gx[0].w===120&&gx[0].h===60;
r.first=!!ds.length&&ds[0].type==='image';
return (r.n===WANT.length&&r.idOk&&!r.bad.length&&r.imgOk&&r.first)||J({...r, ids:r.idOk?'ok':r.ids});"""

# ---------------------------------------------------------------- ③ 경고
X3 = r"""const res=SJ('zxs_res1'); if(!res) return '앞 단계 가져오기 응답 없음(zxs_res1)';
const ws=(res.warnings||[]).map(String); const r={ws, shp:SHPW(ws), lines:ws.filter(x=>/선 \d+개는 옮기지 않았다/.test(x)), pb:ws.filter(x=>/그림 테두리/.test(x))};
return (!r.shp.length&&!r.lines.length&&!r.pb.length)||J(r);"""

# ---------------------------------------------------------------- ④ 다시 내보내기 → 다시 가져오기
X4 = r"""const id1=SS('zxs_id1'), d1=SJ('zxs_doc1'); if(!id1||!d1) return '앞 단계에서 가져온 문서 없음(zxs_id1)';
const {r,buf}=await xget(id1); if(!buf) return J(r);
const xml=await unzip1(buf,'xl/drawings/drawing1.xml'); r.dr=!!xml; r.c=XCNT(xml);
const imp=await IMPX(buf,'b','XLSX 도형 왕복(다시 가져온 시트)'); r.ist=imp.st; r.kind=imp.j&&imp.j.kind; r.err=imp.j&&imp.j.error; r.ws2=SHPW(imp.j&&imp.j.warnings);
let d2=null; if(imp.j&&imp.j.id){ SSset('zxs_id2',imp.j.id); const d=await srv(imp.j.id); r.dst=d.st; d2=d.j; }
r.n1=SHP(d1).length; r.n2=SHP(d2).length; r.i2=IMGS(d2).length; r.same=JK(SHP(d1))===JK(SHP(d2));
if(!r.same) r.diff=SHP(d2).map((o,i)=>JK(o)===JK(SHP(d1)[i])?null:{id:o.id,got:o,was:SHP(d1)[i]}).filter(Boolean);
return (r.st===200&&r.ok&&r.dr&&JK(r.c)===JK(XC)&&r.ist===200&&r.kind==='sheet'&&!!SS('zxs_id2')&&r.dst===200&&r.n1===WANT.length&&r.n2===r.n1&&r.i2===1&&r.same&&!r.ws2.length)||J(r);"""

# ---------------------------------------------------------------- ⑤ 화면 - 원본 자리 적기 → 가져온 문서 자리 대조
WAIT_ORIG = r"""await until(()=>window.NexaSheet&&NexaSheet.S&&NexaSheet.S.id==='zxs'&&NexaSheet.S.deck&&document.body.dataset.ready==='1'&&window.NexaSheetSide&&q('#draws .drw[data-did="s1"]'),20000); await w(600);
if(!(window.NexaSheet&&NexaSheet.S&&NexaSheet.S.id==='zxs')) return '원본 시트 zxs 가 뜨지 않았다 · 지금 '+location.pathname+location.search;
"""
S1 = WAIT_ORIG + SHE + r"""const pos={}, miss=[]; for(const id of OIDS){ const el=q('#draws .drw.shape[data-did="'+id+'"]'); if(!el){ miss.push(id); continue; } pos[id]=BOX(el); }
SSset('zxs_pos',pos); const nan=Object.entries(pos).filter(([k,b])=>b.slice(0,4).some(v=>!isFinite(v))).map(([k])=>k);
return (!miss.length&&!nan.length&&Object.keys(pos).length===OIDS.length&&!!q('#draws .drw[data-did="i1"]'))||J({miss,nan,pos});"""

NAV = r"""const id=SS('zxs_id1'); if(!id) return '앞 단계에서 가져온 문서 id 없음(zxs_id1)';
setTimeout(()=>{ location.href='/studio/sheet.html?deck='+encodeURIComponent(id)+'&lang=ko'; },30); return true;"""

WAIT_IMP = r"""const ID=SS('zxs_id1'); if(!ID) return '가져온 시트 id 없음(zxs_id1)';
await until(()=>window.NexaSheet&&NexaSheet.S&&NexaSheet.S.id===ID&&NexaSheet.S.deck&&document.body.dataset.ready==='1'&&window.NexaSheetSide&&q('#draws .drw[data-did="shape1"]'),20000); await w(600);
if(!(window.NexaSheet&&NexaSheet.S&&NexaSheet.S.id===ID)) return '가져온 시트 '+ID+' 가 뜨지 않았다 · 지금 '+location.pathname+location.search;
"""
S2 = WAIT_IMP + SHE + r"""const pos=SJ('zxs_pos')||{}; const r={bad:[]};
OIDS.forEach((oid,i)=>{ const el=q('#draws .drw.shape[data-did="shape'+(i+1)+'"]'); if(!el){ r.bad.push({oid,noEl:true}); return; } const b=BOX(el), a=pos[oid]; if(!a){ r.bad.push({oid,noPos:true}); return; }
  const off=[0,1,2,3].some(k=>!(Math.abs(b[k]-a[k])<=3)); if(off||J(b.slice(4))!==J(a.slice(4))) r.bad.push({oid,got:b,want:a}); });
r.img=!!q('#draws .drw[data-did="d01-01"]'); r.n=document.querySelectorAll('#draws .drw.shape').length;
return (!r.bad.length&&r.img&&r.n===OIDS.length)||J(r);"""

# ---------------------------------------------------------------- ⑥ 속성 탭(가져온 문서 - 고르기만 · 고치지 않음)
S3 = WAIT_IMP + SHE + r"""const r={bad:[]}; await unsel();
for(const [id,oid,e] of PROPW){ const ok=await pickD(id); const p=PV(); const got={}; for(const k of Object.keys(e)) got[k]=p[k];
  if(!ok||JK(got)!==JK(e)) r.bad.push({id,oid,ok,got,want:e}); }
await unsel(); r.dirty=!!S.dirty;
return (!r.bad.length&&!r.dirty)||J(r);"""

# ---------------------------------------------------------------- ⑦ 정리
CLEAN = r"""const v=JSON.parse(SS('zxs-lang')||'null'); if(v===null) localStorage.removeItem('nexa-lang'); else localStorage.setItem('nexa-lang',v); SSdel('zxs-lang');
const del=async(id)=>{ const x=await post('/api/decks',{action:'delete',id}); return x.st===200||(x.st===400&&/없는/.test((x.j&&x.j.error)||'')); };
const IDS=['zxs',SS('zxs_id1'),SS('zxs_id2')].filter(Boolean); const r={ids:IDS, del:[]}; for(const id of IDS) r.del.push(await del(id));
for(const k of Object.keys(sessionStorage)) if(/^zxs_/.test(k)) SSdel(k);
const lst=await (await fetch('/api/decks',{cache:'no-store'})).text(); r.left=IDS.filter(id=>lst.includes('"'+id+'"')); r.lang=localStorage.getItem('nexa-lang'); r.ss=SS('zxs-lang');
return (IDS.length===3&&r.del.every(Boolean)&&!r.left.length&&r.ss===null&&r.lang===v)||J(r);"""

HOME = "/studio/#tbltest/1"


def build():
    p0 = [
        step("⓪ 준비 - nexa-lang 처음 값 sessionStorage zxs-lang 에 · zxs_* 지움 · 시트 덱 zxs(그림 i1 + 도형 19 - roundtrip_test SHAPES 11 + 바뀌는 경우 8) PUT → "
             "서버가 x1 line 키 없음 · x2 · l6 sysDot · x5 shadow {blur:4} · x6 shadow true · x4 round+radius 12 · l7 arrowEnd 없음 · s2 line null 을 그대로 받음", MAKE),
        step("① (서버 NEXA_SLIDE_NO_OFFICE=1 필수 - 아니면 Excel 이 뜬다) POST /api/export/zxs(XLSX) → xl/drawings/drawing1.xml = xdr:cxnSp 7 · xdr:sp 12 · xdr:pic 1 · "
             "prstDash sysDot 2 · roundRect 3 · val 16667 1 · outerShdw 3 → POST /api/decks {action:'import', name '….xlsx'} → 200 · kind sheet · id 를 sessionStorage zxs_id1 에", X1, timeout=180000),
        step("② 가져온 시트 drawings - 맨 앞 그림 하나(N2 · 120×60 · opacity 0.7 · src …/d01-01.png) + type shape 19 · id shape1~shape19(원본 순서) · 필드 = 원본 + dx · dy 0 채움 · "
             "x3 #2E75B6B3 그대로 · 바뀌는 것만 다름: x1 line → {#333333, 1} · x2 · l6 sysDot → dot · x4 round → rect + radius 12 · x5 shadow 다섯 키 · l7 arrowEnd 삼각 lg", X2),
        step("③ 가져오기 경고 - '도형' · '비슷한 모양' · '옮기지 않았다(Excel …)' · '선 N개' · '그림 테두리' 줄이 없음(모두 옮김 - 근사 0 · 건너뜀 0)", X3),
        step("④ 가져온 문서를 다시 POST /api/export(XLSX) → drawing1.xml 같은 수 → 다시 import → 200 · 도형 19 · 그림 1 · 도형 필드가 ② 와 똑같음 · 도형 경고 없음 · id zxs_id2", X4, timeout=180000),
    ]
    p1 = [
        step("⑤-1 원본 덱 zxs 시트 편집기 - #draws .drw.shape[data-did=s1…l7] 19개의 style left · top · width · height(px) · lined · data-rot · data-fliph · data-link 를 sessionStorage zxs_pos 에 · 그림 i1 보임",
             S1, timeout=60000),
        step("(옮김) 가져온 시트 열기 - /studio/sheet.html?deck=<sessionStorage zxs_id1>&lang=ko", NAV, wait=4000),
        step("⑤-2 가져온 시트 화면 - #draws .drw.shape[data-did=shape1~19] 19개 · 같은 순서의 원본 도형과 자리 · 크기 ±3px · lined · data-rot(s5 90 · s2 30) · data-fliph · data-link 같음 · 그림 d01-01 보임",
             S2, timeout=60000),
        step("⑥ 가져온 시트 속성 탭(#sp-props) - 하나씩 고르기: shape1(s1) id · at B2 · rect · 선 dash · 2.5 · #0000FF · 채움 #EEEEEE / s2 round · 선 없음(none) · lc 칸 없음 · #FF000080 / "
             "x1 solid · 1 · #333333 · #FFF59D / x2 점선(dot) · 1.5 · #C0000080 / x4 rect · 모서리 12 / x5 그림자 있음 · 흐림 4 / x6 ellipse · 그림자 있음 / l6 line · 점선 · 2 · #7030A0 / "
             "l7 arrow · 시작 oval · 끝 triangle lg → 고름 풂 · 고치지 않음(S.dirty 거짓)", S3, timeout=90000),
    ]
    p2 = [step("⑦ 정리 - nexa-lang 되돌림 · zxs · 가져온 시트 둘 지우기(휴지통) · /api/decks 목록에 없음 · sessionStorage zxs_* · zxs-lang 지움 "
               "(가져온 그림 assets/sheets/<id>/d01-01.png 두 벌 · 시트 원본 out/import · 내보낸 xlsx 는 지우는 API 가 없어 남는다)", CLEAN, timeout=60000)]
    return {"base": "http://127.0.0.1:5667", "timeout": 900, "pages": [
        {"url": HOME, "wait": 2500, "steps": p0},
        {"url": f"/studio/sheet.html?deck={DID}&lang=ko", "wait": 3000, "steps": p1},
        {"url": "/studio/?h=2#tbltest/1", "wait": 2500, "steps": p2}]}


if __name__ == "__main__":
    out = Path(sys.argv[sys.argv.index("--out") + 1]) if "--out" in sys.argv else SC / "xlsxshape_test.json"
    doc = build()
    out.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print("ok", out.name, sum(len(p["steps"]) for p in doc["pages"]), "단계")
