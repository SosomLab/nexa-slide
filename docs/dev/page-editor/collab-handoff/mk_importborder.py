# 가져오기 그림 테두리 되읽기(0.26.66 - 개발 커밋 7517a43) + 액자 되읽기(0.26.73 - d5e96fb · PG-236) 화면 시나리오 → studio/tests/scenarios/importborder_test.json
#   바뀐 것: shape_style.border_from_ln(새 - line_xml 의 역) · import_docx._float_image 가 pic:spPr/a:ln → 그림 border {c, w, dash} ·
#     sheet_import._pic_props(scheme · lost) + _theme_rgb · 경고 pic_border(테마 색 변형 · 그라데이션 테두리만 - 우리 출력에는 없다). PPTX · 줄 안 그림 · JS 는 그대로.
#   흐름 = 우리 내보내기 → 다시 가져오기(서버 API) → 새 문서 objects / drawings 의 border 대조 → 가져온 문서를 화면에서 열어 border-style · 색 확인.
#     ① 페이지 덱 zibpg(떠 있는 그림 13개) PUT → POST /api/export/zibpg(DOCX) → 받은 DOCX 의 word/document.xml 꼴(a:ln 12 · prstDash sysDot 2 · a:alpha · 액자 선) →
#        POST /api/decks {action:'import', name:'….docx', data(base64)}(server.py _import_docx) → 새 페이지 문서
#     ② 시트 덱 zibsh(그림 13개 - 도형 없음 = Excel 을 띄우지 않는다: sheet_import.import_drawings 의 needs_excel 이 거짓 → _import_pictures · 파일 안 그림 길) →
#        POST /api/export/zibsh(XLSX) → xl/drawings/drawing1.xml 꼴 → import(name '….xlsx' → _import_xlsx) → 새 시트 문서
#     ③ 가져온 페이지 · 시트를 화면에서 열어 그림 상자의 getComputedStyle border-top-style · color(+ 액자 그림 = 액자 테두리 + box-shadow · page-render.js effectCss)
#     ④ 정리 - 덱 둘 · 가져온 문서 둘 지움(휴지통) · nexa-lang 처음 값으로(sessionStorage zib-lang · 한국어 쪽 URL 에 lang=ko)
#   기대값의 근거(코드):
#     · 굵기 = pt 그대로(모형 border.w 도 pt · line_xml: int(w × 12700) EMU · border_from_ln: round(EMU ÷ 12700, 2) · 정수면 int) - px 변환 없음.
#       화면만 pt → 페이지 mm(1pt = 0.3528mm) · 시트 px(96/72) - page-render.js borderCss. 화면 굵기는 기기 픽셀로 반올림되어 > 0 만 본다.
#     · 색: export_docx ctx.color_alpha · export_xlsx _pic_border_rgb = "#RRGGBBAA" 끝 두 자리 → a:alpha round(AA/255 × 100000) · 되읽기 round(a/100000 × 255) → 같은 두 자리(80 → 50196 → 80 · 40 → 25098 → 40).
#       달라지는 것(의도): 소문자 → 대문자(srgbClr val 을 대문자로 씀) · 끝 FF(불투명) → a:alpha 를 쓰지 않아 6자리 · 색 없음 → line_xml 기본 #333333.
#     · 선 모양: 내보내기 LN_DASH(dot → sysDot · sysDot → sysDot · 그 밖 같은 이름 · solid 는 prstDash 없음) → 되읽기 DASH_FROM(sysDot → dot).
#       달라지는 것(의도 - import_pptx DASH_FULL 과 같은 접기): 'sysDot' → 'dot' · 'solid' → dash 키 없음. 'dot' 은 dot 으로 돌아온다.
#     · 액자(effect frame): 내보내기 pic_fx_xml 이 border 대신 액자 선(frame_line: frameWidth px(없으면 수준 px - EFFECT_PX frame (3, 6, 10)) × 0.75pt · 색 frameColor | #FFFFFF)
#       + 그림자가 없으면 FRAME_SHADOW. 가져오기(0.26.73)는 그 꼴과 정확히 같으면 액자로 되읽는다(shape_style.frame_from - import_docx 떠 있는 그림 · sheet_import._pic_props 공용):
#       굵기 px 가 수준 px(3 · 6 · 10)면 effectLevel(6 = 수준 2 기본 = 키 없음) · 아니면 frameWidth · 색이 #FFFFFF 면 frameColor 없음 · border · shadow 키 없음.
#       → FR1(수준 2 · 흰색) = {effect frame} 만 · FR2(effectLevel 3 + frameWidth 8 + #112233) = {effect frame, frameWidth 8, frameColor #112233}
#         (effectLevel 3 은 돌아오지 않는다 - 내보내기가 frameWidth 8px 만 쓰므로 수준을 알 수 없고 화면도 같다). FR1 의 빨간 border 는 내보내지 않으므로 돌아오지 않는다.
#       근거: studio/tests/pic_tone_test.py 8절(frame_from · DOCX · XLSX · PPTX 메모리 왕복) + 이 두 값을 shape_style.pic_fx_xml → frame_from 으로 메모리에서 대조(서버 · 임시 파일 없이).
#       화면: page-render.js effectCss frame = border {frameWidth | 수준 px}px solid {frameColor | #fff} + box-shadow 0 2px 6px · 액자면 border 를 그리지 않는다(페이지 objectEl · 시트 renderDrawings 같은 규칙).
#         페이지는 #paper 에 zoom 이 걸려 굵기는 > 0 · FR2 > FR1 만 · 시트는 굵기 px 를 ±1 로 본다.
#     · 테두리 없는 그림 = a:ln 을 쓰지 않는다(pic_fx_xml '') → border 키 없음.
#     · 경고: 우리 출력은 srgbClr 단색뿐 → border_from_ln 의 lost 가 비어 '그림 테두리 N개는 옮기지 않았다' 경고 없음(페이지 LOST pic_border · 시트 같은 글).
#   맞춤: 페이지 그림은 alt(= 시험 id - DOCX wp:docPr descr 로 왕복)로 · 시트 그림은 at 칸(가져온 그림에는 id 가 없다 - 화면 id = X.drawId)으로 찾는다.
#   남는 것: 가져온 페이지 그림(assets) · 시트 원본(out/import) - 지우는 API 가 없다(시험 작업 공간 안).
# 실행: 나중에(5667 · testlock 이 빌 때) 협업 세션이 - 이 생성기는 JSON 만 만든다.
#   생성: ~/.pyenv/pyenv-win/versions/3.14.10/python.exe docs/dev/page-editor/collab-handoff/mk_importborder.py [--out <json>]
import json
import sys
from pathlib import Path

SC = Path(__file__).resolve().parents[4] / "studio" / "tests" / "scenarios"
IMG = "assets/images/t.png"


def jd(o):
    return json.dumps(o, ensure_ascii=False)


# ---------------------------------------------------------------- 시험 그림(페이지 · 시트 같은 묶음)
# (이름, 덱에 넣는 필드, 되읽은 기대 border | None)
CASES = [
    ("B1", {"border": {"c": "#1F4E79", "w": 2}}, {"c": "#1F4E79", "w": 2}),                                         # 실선(dash 키 없음) 그대로
    ("B2", {"border": {"c": "#C00000", "w": 1.5, "dash": "dash"}}, {"c": "#C00000", "w": 1.5, "dash": "dash"}),
    ("B3", {"border": {"c": "#00b050", "w": 0.75, "dash": "dot"}}, {"c": "#00B050", "w": 0.75, "dash": "dot"}),     # 소문자 → 대문자 · dot → sysDot → dot
    ("B4", {"border": {"c": "#7030A0", "w": 3, "dash": "sysDot"}}, {"c": "#7030A0", "w": 3, "dash": "dot"}),        # sysDot → dot(DASH_FROM 접기)
    ("B5", {"border": {"c": "#1F4E7980", "w": 2.25, "dash": "lgDashDot"}}, {"c": "#1F4E7980", "w": 2.25, "dash": "lgDashDot"}),  # 반투명 80 → 50196 → 80
    ("B6", {"border": {"c": "#FF000040", "w": 4.5, "dash": "sysDash"}}, {"c": "#FF000040", "w": 4.5, "dash": "sysDash"}),        # 40 → 25098 → 40
    ("B7", {"border": {"c": "#123456", "w": 1, "dash": "solid"}}, {"c": "#123456", "w": 1}),                        # 'solid' → 키 없음
    ("B8", {"border": {"w": 2, "dash": "lgDashDotDot"}}, {"c": "#333333", "w": 2, "dash": "lgDashDotDot"}),         # 색 없음 → #333333
    ("B9", {"border": {"c": "#ABCDEFFF", "w": 1, "dash": "dashDot"}}, {"c": "#ABCDEF", "w": 1, "dash": "dashDot"}), # 끝 FF → 6자리
    ("B10", {"border": {"c": "#000000", "w": 6, "dash": "lgDash"}}, {"c": "#000000", "w": 6, "dash": "lgDash"}),
    ("G0", {}, None),                                                                                                # 테두리 없음
    ("FR1", {"effect": "frame", "border": {"c": "#FF0000", "w": 3}}, None),                                          # 액자 수준 2 = 6px 흰색 → 액자로 되읽음(빨간 border 는 내보내지 않음)
    ("FR2", {"effect": "frame", "effectLevel": 3, "frameWidth": 8, "frameColor": "#112233"}, None),                  # frameWidth 8px · #112233 → 액자(effectLevel 은 안 돌아옴)
]
FRAMES = {"FR1", "FR2"}
# 되읽은 액자 필드(shape_style.frame_from) - effect · effectLevel · frameColor · frameWidth(없으면 null)
FXK = ("effect", "effectLevel", "frameColor", "frameWidth")
FXW = {"FR1": {"effect": "frame"}, "FR2": {"effect": "frame", "frameColor": "#112233", "frameWidth": 8}}

# 받은 파일 안 a:ln 글(shape_style.line_xml 그대로 - 굵기 EMU · 대문자 색 · a:alpha · prstDash) - 페이지 DOCX · 시트 XLSX 같은 글
LN_WANT = [
    '<a:ln w="25400"><a:solidFill><a:srgbClr val="1F4E79"/></a:solidFill></a:ln>',
    '<a:ln w="19050"><a:solidFill><a:srgbClr val="C00000"/></a:solidFill><a:prstDash val="dash"/></a:ln>',
    '<a:ln w="9525"><a:solidFill><a:srgbClr val="00B050"/></a:solidFill><a:prstDash val="sysDot"/></a:ln>',
    '<a:ln w="38100"><a:solidFill><a:srgbClr val="7030A0"/></a:solidFill><a:prstDash val="sysDot"/></a:ln>',
    '<a:ln w="28575"><a:solidFill><a:srgbClr val="1F4E79"><a:alpha val="50196"/></a:srgbClr></a:solidFill><a:prstDash val="lgDashDot"/></a:ln>',
    '<a:ln w="57150"><a:solidFill><a:srgbClr val="FF0000"><a:alpha val="25098"/></a:srgbClr></a:solidFill><a:prstDash val="sysDash"/></a:ln>',
    '<a:ln w="12700"><a:solidFill><a:srgbClr val="123456"/></a:solidFill></a:ln>',
    '<a:ln w="25400"><a:solidFill><a:srgbClr val="333333"/></a:solidFill><a:prstDash val="lgDashDotDot"/></a:ln>',
    '<a:ln w="12700"><a:solidFill><a:srgbClr val="ABCDEF"/></a:solidFill><a:prstDash val="dashDot"/></a:ln>',
    '<a:ln w="76200"><a:solidFill><a:srgbClr val="000000"/></a:solidFill><a:prstDash val="lgDash"/></a:ln>',
    '<a:ln w="57150"><a:solidFill><a:srgbClr val="FFFFFF"/></a:solidFill></a:ln>',
    '<a:ln w="76200"><a:solidFill><a:srgbClr val="112233"/></a:solidFill></a:ln>',
]

# 페이지 개체(떠 있는 그림 · alt = 이름) - 3열 × 5줄(mm)
PBLOCKS = [{"id": "p01", "type": "p", "runs": [{"t": "그림 테두리 왕복 시험 첫 문단"}]}, {"id": "p02", "type": "p", "runs": [{"t": "둘째 문단"}]}]
POBJS = [{"id": n, "type": "image", "anchor": "p01", "rel": "page", "x": 20 + (k % 3) * 55, "y": 40 + (k // 3) * 40, "w": 40, "h": 25, "src": IMG, "alt": n, **f}
         for k, (n, f, _) in enumerate(CASES)]
# 시트 그림(at 칸 - 4열 × 4줄 · 도형 없음)
AT = [f"{c}{r}" for r in (2, 8, 14, 20) for c in ("B", "E", "H", "K")]
SDRAW = [{"type": "image", "id": n, "src": IMG, "at": AT[k], "dx": 0, "dy": 0, "w": 120, "h": 80, **f} for k, (n, f, _) in enumerate(CASES)]
SHEETD = {"id": "zibsh", "title": "그림 테두리 왕복 시험 시트", "kind": "sheet", "slides": [], "sheets": [
    {"id": "t1", "name": "S1", "cells": {"A1": "그림 테두리 왕복"}, "drawings": SDRAW}]}

# 기대(가져온 문서) - 페이지: alt → {border, shadow, effect, effectLevel, frameColor, frameWidth}(없으면 null) · 시트: at → 같은 키 + name
def _exp(n, b):
    fx = FXW.get(n, {})
    return {"border": b, "shadow": None, **{k: fx.get(k) for k in FXK}}


EXPP = {n: _exp(n, b) for n, _, b in CASES}
EXPS = {AT[k]: {**_exp(n, b), "name": n} for k, (n, _, b) in enumerate(CASES)}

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
const HEX=(c)=>{ const m=/^#([0-9a-f]{2})([0-9a-f]{2})([0-9a-f]{2})([0-9a-f]{2})?$/i.exec(c||''); return m?[parseInt(m[1],16),parseInt(m[2],16),parseInt(m[3],16),m[4]?parseInt(m[4],16)/255:1]:null; };
const CCOL=(s)=>{ const m=/^rgba?\(\s*(\d+),\s*(\d+),\s*(\d+)(?:,\s*([\d.]+))?\s*\)$/.exec(s||''); return m?[+m[1],+m[2],+m[3],m[4]===undefined?1:+m[4]]:null; };
const SAMEC=(css,hex)=>{ const a=CCOL(css), b=HEX(hex); return !!a&&!!b&&a[0]===b[0]&&a[1]===b[1]&&a[2]===b[2]&&Math.abs(a[3]-b[3])<0.02; };
const STYOF=(d)=>(d==='dot'||d==='sysDot')?'dotted':['dash','sysDash','dashDot','lgDash','lgDashDot','lgDashDotDot'].includes(d)?'dashed':'solid';
const NV=(v)=>v===undefined?null:v;
const GOT=(o)=>({border:NV(o.border), shadow:NV(o.shadow), effect:NV(o.effect), effectLevel:NV(o.effectLevel), frameColor:NV(o.frameColor), frameWidth:NV(o.frameWidth)});
const FRC=(e)=>e.frameColor||'#FFFFFF'; const FRW=(e)=>e.frameWidth||[3,6,10][(e.effectLevel||2)-1]; const NOBS=(cs)=>!cs.boxShadow||cs.boxShadow==='none';
const PBW=(ws)=>(ws||[]).filter(x=>/그림 테두리/.test(String(x)));
const EXPP=__EXPP__, EXPS=__EXPS__, LNW=__LNW__;
const xget=async(id)=>{ const res=await fetch('/api/export/'+id,{method:'POST'}); let j=null; try{ j=await res.json(); }catch(e){} const r={st:res.status, ok:!!(j&&j.ok), url:j&&j.url, xw:j&&j.warnings};
  if(!(r.st===200&&r.ok&&r.url)) return {r, buf:null}; const buf=await (await fetch(j.url,{cache:'no-store'})).arrayBuffer(); r.size=buf.byteLength; return {r, buf}; };
const lnChk=(xml)=>{ const L=String(xml||'').match(/<a:ln\b[^>]*>[\s\S]*?<\/a:ln>/g)||[]; return {n:L.length, miss:LNW.filter(x=>!L.includes(x)), extra:L.filter(x=>!LNW.includes(x)), sysDot:cnt(xml,'<a:prstDash val="sysDot"/>'), red0:!String(xml||'').includes('<a:srgbClr val="FF0000"/>')}; };
const lnOk=(c)=>c.n===12&&!c.miss.length&&!c.extra.length&&c.sysDot===2&&c.red0;
"""


def sub(js, **kw):
    for k, v in kw.items():
        js = js.replace("__" + k + "__", v)
    return js


def step(name, js, **kw):
    d = {"name": name, "js": sub(H, EXPP=jd(EXPP), EXPS=jd(EXPS), LNW=jd(LN_WANT)) + js}
    d.update(kw)
    return d


# ---------------------------------------------------------------- ⓪ 준비
MKPG = r"""const mkPage=async(id,title,objs)=>{ const tp=await (await fetch('/api/deck/zzcmpage',{cache:'no-store'})).json(); delete tp.version; const pg={...(tp.page||{}),header:{blocks:[]},footer:{blocks:[]},number:{show:false,pos:'footer-center'},first:null}; delete pg.even;
 const d={...tp,id,title,blocks:__PB__,objects:objs,page:pg}; delete d.comments; return d; };
""".replace("__PB__", jd(PBLOCKS))
MAKE = MKPG + sub(r"""if(SS('zib-lang')===null) SSset('zib-lang',J(localStorage.getItem('nexa-lang')));
for(const k of Object.keys(sessionStorage)) if(/^zib_/.test(k)) SSdel(k);
const r={a:await putD('zibpg',await mkPage('zibpg','그림 테두리 왕복 시험 페이지',__PO__)), b:await putD('zibsh',__SH__)};
const pg=(await srv('zibpg')).j||{}, sh=(await srv('zibsh')).j||{}; const po=(id)=>(pg.objects||[]).find(o=>o.id===id)||{}; const so=(id)=>((((sh.sheets||[])[0]||{}).drawings||[]).find(d=>d.id===id))||{};
r.kept=[po('B4').border, po('B5').border, po('FR2').effect, po('B1').alt, so('B4').border, so('B5').border, so('FR2').effect];
return (r.a===200&&r.b===200&&SS('zib-lang')!==null&&JK(r.kept)===JK([{c:'#7030A0',w:3,dash:'sysDot'},{c:'#1F4E7980',w:2.25,dash:'lgDashDot'},'frame','B1',{c:'#7030A0',w:3,dash:'sysDot'},{c:'#1F4E7980',w:2.25,dash:'lgDashDot'},'frame']))||J(r);""",
                  PO=jd(POBJS), SH=jd(SHEETD))

# ---------------------------------------------------------------- ① 페이지 DOCX 내보내기 → 가져오기
PX = r"""const {r,buf}=await xget('zibpg'); if(!buf) return J(r);
const xml=await unzip1(buf,'word/document.xml'); r.ln=lnChk(xml);
const imp=await post('/api/decks',{action:'import',name:'zib-page-'+Date.now()+'.docx',title:'그림 테두리 왕복(가져온 페이지)',data:B64(new Uint8Array(buf))});
r.ist=imp.st; r.kind=imp.j&&imp.j.kind; r.iw=imp.j&&imp.j.warnings; r.err=imp.j&&imp.j.error;
if(imp.j&&imp.j.id){ SSset('zib_pg_id',imp.j.id); SSset('zib_pg_res',imp.j); const d=await srv(imp.j.id); r.dst=d.st; SSset('zib_pg_doc',d.j); }
return (r.st===200&&r.ok&&lnOk(r.ln)&&r.ist===200&&r.kind==='page'&&!!SS('zib_pg_id')&&r.dst===200)||J(r);"""

PJ = r"""const d=SJ('zib_pg_doc'), res=SJ('zib_pg_res')||{}; if(!d) return '앞 단계에서 가져온 페이지 문서 없음(zib_pg_doc)';
const ims=(d.objects||[]).filter(o=>o.type==='image'); const r={n:ims.length, pbw:PBW(res.warnings), bad:[]};
for(const [k,e] of Object.entries(EXPP)){ const o=ims.find(x=>x.alt===k); if(!o){ r.bad.push({k,miss:true}); continue; }
  const got=GOT(o); if(JK(got)!==JK(e)) r.bad.push({k,got,want:e}); }
return (r.n===13&&!r.pbw.length&&!r.bad.length)||J({...r, ws:res.warnings});"""

# ---------------------------------------------------------------- ② 시트 XLSX 내보내기 → 가져오기
SX = r"""const {r,buf}=await xget('zibsh'); if(!buf) return J(r);
const xml=await unzip1(buf,'xl/drawings/drawing1.xml'); r.dr=!!xml; r.ln=lnChk(xml);
const imp=await post('/api/decks',{action:'import',name:'zib-sheet-'+Date.now()+'.xlsx',title:'그림 테두리 왕복(가져온 시트)',data:B64(new Uint8Array(buf))});
r.ist=imp.st; r.kind=imp.j&&imp.j.kind; r.iw=imp.j&&imp.j.warnings; r.err=imp.j&&imp.j.error;
if(imp.j&&imp.j.id){ SSset('zib_sh_id',imp.j.id); SSset('zib_sh_res',imp.j); const d=await srv(imp.j.id); r.dst=d.st; SSset('zib_sh_doc',d.j); }
return (r.st===200&&r.ok&&r.dr&&lnOk(r.ln)&&r.ist===200&&r.kind==='sheet'&&!!SS('zib_sh_id')&&r.dst===200)||J(r);"""

SJD = r"""const d=SJ('zib_sh_doc'), res=SJ('zib_sh_res')||{}; if(!d) return '앞 단계에서 가져온 시트 문서 없음(zib_sh_doc)';
const ds=(((d.sheets||[])[0]||{}).drawings||[]).filter(x=>x.type==='image'); const ws=res.warnings||[];
const r={n:ds.length, pbw:PBW(ws), skip:ws.filter(x=>/옮기지 않았다\(Excel/.test(String(x))), bad:[], order:ds.map(x=>x.at)};
for(const [at,e] of Object.entries(EXPS)){ const o=ds.find(x=>x.at===at); if(!o){ r.bad.push({at,name:e.name,miss:true}); continue; }
  const got=GOT(o), want={...e}; delete want.name; if(JK(got)!==JK(want)) r.bad.push({at,name:e.name,got,want}); }
return (r.n===13&&!r.pbw.length&&!r.skip.length&&!r.bad.length)||J({...r, ws});"""

# ---------------------------------------------------------------- ③ 화면(가져온 문서 열기)
def nav(key, path, name):
    js = sub(r"""const id=SS('__K__'); if(!id) return '앞 단계에서 가져온 문서 id 없음(__K__)';
setTimeout(()=>{ location.href='__P__?deck='+encodeURIComponent(id)+'&lang=ko'; },30); return true;""", K=key, P=path)
    return step(f"(옮김) 가져온 {name} 열기 - {path}?deck=<sessionStorage {key}>&lang=ko", js, wait=4000)


PS = r"""const ID=SS('zib_pg_id'); if(!ID) return '가져온 페이지 id 없음';
await until(()=>window.NexaPageEditor&&NexaPageEditor.S.id===ID&&NexaPageEditor.S.deck&&document.body.dataset.ready==='1'&&q('.pg-obj.image img'),20000); await w(600);
const S=NexaPageEditor.S; if(!(S.id===ID&&S.deck)) return '페이지 '+ID+' 가 뜨지 않았다 · 지금 '+location.pathname+location.search;
const ims=(S.deck.objects||[]).filter(o=>o.type==='image'); const r={n:ims.length, bad:[]}, fw={};
for(const [k,e] of Object.entries(EXPP)){ const o=ims.find(x=>x.alt===k); const el=o&&q('.pg-obj[data-id="'+o.id+'"]'); const img=el&&el.querySelector('img');
  if(!img){ r.bad.push({k,miss:true}); continue; } const cs=getComputedStyle(img); const st=cs.borderTopStyle, col=cs.borderTopColor, bw=parseFloat(cs.borderTopWidth)||0, sh=/drop-shadow/.test(cs.filter||'');
  if(e.effect==='frame'){ fw[k]=bw; if(st!=='solid'||!SAMEC(col,FRC(e))||!(bw>0)||NOBS(cs)) r.bad.push({k,frame:true,st,col,bw,bs:cs.boxShadow,want:{c:FRC(e),w:FRW(e)}}); }
  else if(!e.border){ if(st!=='none'||bw>0) r.bad.push({k,st,bw}); }
  else if(st!==STYOF(e.border.dash)||!SAMEC(col,e.border.c)||!(bw>0)) r.bad.push({k,st,col,bw,want:e.border});
  if(e.effect!=='frame'&&!NOBS(cs)) r.bad.push({k,boxShadow:cs.boxShadow});
  if(sh!==!!e.shadow) r.bad.push({k,shadow:sh,filter:cs.filter}); }
r.fw=fw; if(!(fw.FR2>fw.FR1)) r.bad.push({fwOrder:fw});
return (r.n===13&&!r.bad.length)||J(r);"""

SS_ = r"""const ID=SS('zib_sh_id'); if(!ID) return '가져온 시트 id 없음';
await until(()=>window.NexaSheet&&NexaSheet.S&&NexaSheet.S.id===ID&&NexaSheet.S.deck&&document.body.dataset.ready==='1'&&q('#draws .drw'),20000); await w(600);
const N=NexaSheet, X=N.x, S=N.S; if(!(S.id===ID&&S.deck)) return '시트 '+ID+' 가 뜨지 않았다 · 지금 '+location.pathname+location.search;
if(S.ti!==0){ X.switchTab(0); await w(600); }
const ds=X.sheet().drawings||[]; const r={n:ds.filter(d=>d.type==='image').length, bad:[]};
for(const [at,e] of Object.entries(EXPS)){ const i=ds.findIndex(d=>d.type==='image'&&d.at===at); if(i<0){ r.bad.push({at,name:e.name,miss:true}); continue; }
  const id=X.drawId(ds[i],i), el=q('#draws .drw[data-did="'+CSS.escape(String(id))+'"]'); if(!el){ r.bad.push({at,name:e.name,id,noEl:true}); continue; }
  const cs=getComputedStyle(el); const st=cs.borderTopStyle, col=cs.borderTopColor, bw=parseFloat(cs.borderTopWidth)||0;
  if(e.effect==='frame'){ if(st!=='solid'||!SAMEC(col,FRC(e))||Math.abs(bw-FRW(e))>1||NOBS(cs)) r.bad.push({at,name:e.name,frame:true,st,col,bw,bs:cs.boxShadow,want:{c:FRC(e),w:FRW(e)}}); continue; }
  if(!NOBS(cs)) r.bad.push({at,name:e.name,boxShadow:cs.boxShadow});
  if(!e.border){ if(st!=='none'||bw>0) r.bad.push({at,name:e.name,st,bw}); }
  else if(st!==STYOF(e.border.dash)||!SAMEC(col,e.border.c)||!(bw>0)) r.bad.push({at,name:e.name,st,col,bw,want:e.border}); }
return (r.n===13&&!r.bad.length)||J(r);"""

# ---------------------------------------------------------------- ④ 정리
CLEAN = r"""const v=JSON.parse(SS('zib-lang')||'null'); if(v===null) localStorage.removeItem('nexa-lang'); else localStorage.setItem('nexa-lang',v); SSdel('zib-lang');
const del=async(id)=>{ const x=await post('/api/decks',{action:'delete',id}); return x.st===200||(x.st===400&&/없는/.test((x.j&&x.j.error)||'')); };
const IDS=['zibpg','zibsh',SS('zib_pg_id'),SS('zib_sh_id')].filter(Boolean); const r={ids:IDS, del:[]}; for(const id of IDS) r.del.push(await del(id));
for(const k of Object.keys(sessionStorage)) if(/^zib_/.test(k)) SSdel(k);
const lst=await (await fetch('/api/decks',{cache:'no-store'})).text(); r.left=IDS.filter(id=>lst.includes('"'+id+'"')); r.lang=localStorage.getItem('nexa-lang'); r.ss=SS('zib-lang');
return (IDS.length===4&&r.del.every(Boolean)&&!r.left.length&&r.ss===null&&r.lang===v)||J(r);"""

HOME = "/studio/#tbltest/1"


def build():
    p0 = [
        step("⓪ 준비 - nexa-lang 처음 값 sessionStorage zib-lang 에 · zib_* 지움 · 페이지 덱 zibpg(떠 있는 그림 13 - 테두리 10 · 없음 1 · 액자 2) · 시트 덱 zibsh(같은 묶음 · 도형 없음) PUT → "
             "서버가 B4 sysDot · B5 #1F4E7980 · FR2 effect frame · alt 를 그대로 받음", MAKE),
        step("①-1 페이지 POST /api/export/zibpg(DOCX) → 받은 word/document.xml 의 a:ln 12개 = line_xml 글 그대로(굵기 EMU = pt × 12700 · 대문자 색 · 80 → a:alpha 50196 · 40 → 25098 · FF → alpha 없음 · "
             "색 없음 → 333333 · solid = prstDash 없음 · dot · sysDot → sysDot 2개 · 액자 = 흰 57150 · 112233 76200 · FR1 빨간 border 는 쓰지 않음) → "
             "POST /api/decks {action:'import', name '….docx', data base64} → 200 · kind page · 문서 id 를 sessionStorage zib_pg_id 에", PX, timeout=180000),
        step("①-2 가져온 페이지 objects(alt 로 찾음) - 그림 13 · border = 기대(B3 소문자 → #00B050 · B4 sysDot → dot · B7 'solid' → dash 키 없음 · B8 → #333333 · B9 …FF → #ABCDEF · "
             "B5 #1F4E7980 · B6 #FF000040 · 굵기 0.75 · 1.5 · 2.25 · 4.5 pt 그대로) · G0 border 없음 · 액자 FR1 = effect frame 만(수준 2 · 흰색 = 키 없음) · FR2 = effect frame + frameWidth 8 + frameColor #112233(effectLevel 3 은 안 돌아옴) · "
             "액자 둘 border · shadow 키 없음(0.26.73 frame_from) · 모든 그림 shadow 없음 · 가져오기 경고에 '그림 테두리' 없음(pic_border)", PJ),
        step("②-1 시트 POST /api/export/zibsh(XLSX) → xl/drawings/drawing1.xml 의 a:ln 12개 = 페이지와 같은 글 → import(name '….xlsx' - 그림만이라 Excel 없이 파일 안 그림 길) → 200 · kind sheet · id zib_sh_id",
             SX, timeout=180000),
        step("②-2 가져온 시트 drawings(at 칸으로 찾음) - 그림 13 · border = 페이지와 같은 기대 · 액자 = 페이지와 같은 effect frame 필드(FR1 키 없음 · FR2 frameWidth 8 + #112233) · border · shadow 키 없음 · "
             "경고에 '그림 테두리' · 'Excel 이 있는 PC' 없음", SJD),
        nav("zib_pg_id", "/studio/page.html", "페이지"),
        step("③-1 가져온 페이지 화면 - 그림 img 의 border-top-style = dot → dotted · 무늬 → dashed · 실선 → solid · 색 = border.c(투명도 포함 rgba) · 굵기 > 0 · G0 none · 액자 둘 = solid #fff / #112233(effectCss frame) + box-shadow · 굵기 FR2(8px) > FR1(6px) · drop-shadow 없음 · 그 밖 box-shadow 없음",
             PS, timeout=60000),
        nav("zib_sh_id", "/studio/sheet.html", "시트"),
        step("③-2 가져온 시트 화면 - #draws .drw[data-did=X.drawId] 의 border-top-style · 색 = 같은 규칙 · G0 none · 액자 둘 = solid #fff 6px / #112233 8px(±1) + box-shadow · 그 밖 box-shadow 없음", SS_, timeout=60000),
    ]
    p1 = [step("④ 정리 - nexa-lang 되돌림 · zibpg · zibsh · 가져온 페이지 · 시트 지우기(휴지통) · /api/decks 목록에 없음 · sessionStorage zib_* · zib-lang 지움 "
               "(가져온 그림 assets · 시트 원본 out/import 는 지우는 API 가 없어 남는다)", CLEAN, timeout=60000)]
    return {"base": "http://127.0.0.1:5667", "timeout": 900, "pages": [{"url": HOME, "wait": 2500, "steps": p0}, {"url": "/studio/?h=2#tbltest/1", "wait": 2500, "steps": p1}]}


if __name__ == "__main__":
    out = Path(sys.argv[sys.argv.index("--out") + 1]) if "--out" in sys.argv else SC / "importborder_test.json"
    doc = build()
    out.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print("ok", out.name, sum(len(p["steps"]) for p in doc["pages"]), "단계")
