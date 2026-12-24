# 슬라이드 그림 액자 PPTX 왕복(0.26.73 - 개발 커밋 d5e96fb · PG-236) 시나리오 → studio/tests/scenarios/frameppt_test.json
#   바뀐 것: shape_style.frame_from(새) · import_pptx._pic_style 이 액자 꼴(흰/단색 실선 + 액자 기본 그림자)을 테두리 · 그림자 대신 effect frame 으로 ·
#     to_deck 이 그림 요소에 frameColor · frameWidth 도 넘김(effect · effectLevel 은 _apply_shape).
#   흐름(서버 API 만 - 화면 확인 없음):
#     ⓪ 슬라이드 덱 zfp(그림 둘 - F1 액자 기본 수준 · F2 effectLevel 3 + frameWidth 8 + frameColor #112233) PUT
#     ① POST /api/export/zfp(PPTX) → ppt/slides/slide1.xml 의 p:pic 둘 · p:spPr(a:xfrm 뺌)를 sessionStorage 에 →
#        POST /api/decks {action:'import', name '….pptx', data base64}(server._import_pptx → import_pptx --deck) → kind deck · id zfp_id
#     ② 가져온 덱의 그림 둘(x 차례) - 액자 필드 대조
#     ③ 가져온 덱을 다시 POST /api/export/<id> → slide1.xml 의 p:pic spPr(a:xfrm 뺌)가 ① 과 글자까지 같다
#     ④ 정리 - zfp · 가져온 덱 지움(휴지통)
#   기대값의 근거(코드 · 메모리 대조):
#     · 내보내기 export_pptx.apply_effect frame: a:ln w = Pt(fw × 0.75)(fw = frameWidth | 수준 px EFFECT_PX frame (3, 6, 10)) · 색 frameColor | #FFFFFF ·
#       그림자가 없으면 FRAME_SHADOW {blur 6, dx 0, dy 2, alpha 0.3} → F1 = w 57150 FFFFFF · F2 = w 76200 112233 · 둘 다 같은 a:outerShdw(blurRad 57150 dist 19050 dir 5400000 · 000000 alpha 30000).
#     · 가져오기 frame_from: 굵기 px 가 수준 px 면 effectLevel(6 = 수준 2 = 키 없음) · 아니면 frameWidth · #FFFFFF 면 frameColor 없음 · border · shadow 키 없음 →
#       F1 = {effect frame} · F2 = {effect frame, frameWidth 8, frameColor #112233}(effectLevel 3 은 돌아오지 않는다 - frameWidth 가 이기므로 화면 · 다시 내보낸 글이 같다).
#     · 다시 내보낸 p:spPr 가 같다 = studio/tests/pic_tone_test.py 8절 'PPTX 액자 왕복 - 다시 내보내면 p:spPr 가 같다'와 같은 뜻(여기선 서버 · to_deck 을 거친 실물 파일).
#       위 값은 export_pptx 그림(image_border → apply_shadow → apply_effect) → import_pptx._pic_style → 다시 내보내기를 메모리에서 돌려 확인했다(서버 · 임시 파일 없이).
#     · a:xfrm 은 뺀다(자리 px → EMU → px 반올림 - 이 시나리오의 대상이 아님).
#   남는 것: 내보낸 out/zfp.pptx · out/<가져온 id>.pptx · 가져온 그림(out/import/zfp-…-<id>/) - 지우는 API 가 없다(시험 작업 공간 안).
# 실행: 나중에(5667 · testlock 이 빌 때) 협업 세션이 - 이 생성기는 JSON 만 만든다.
#   생성: ~/.pyenv/pyenv-win/versions/3.14.10/python.exe docs/dev/page-editor/collab-handoff/mk_frameppt.py [--out <json>]
import json
import sys
from pathlib import Path

SC = Path(__file__).resolve().parents[4] / "studio" / "tests" / "scenarios"
IMG = "assets/images/t.png"


def jd(o):
    return json.dumps(o, ensure_ascii=False)


F1 = {"effect": "frame"}
F2 = {"effect": "frame", "effectLevel": 3, "frameWidth": 8, "frameColor": "#112233"}
DECK = {"id": "zfp", "title": "액자 PPTX 왕복 시험", "slides": [{"id": "s1", "elements": [
    {"id": "F1", "type": "image", "x": 100, "y": 120, "w": 400, "h": 250, "src": IMG, **F1},
    {"id": "F2", "type": "image", "x": 640, "y": 120, "w": 400, "h": 250, "src": IMG, **F2}]}]}
# 가져온 그림(x 차례)의 액자 필드 기대 - effect · effectLevel · frameColor · frameWidth · border · shadow(없으면 null)
EXP = [{"effect": "frame", "effectLevel": None, "frameColor": None, "frameWidth": None, "border": None, "shadow": None},
       {"effect": "frame", "effectLevel": None, "frameColor": "#112233", "frameWidth": 8, "border": None, "shadow": None}]
SHD = '<a:effectLst><a:outerShdw blurRad="57150" dist="19050" dir="5400000" algn="ctr" rotWithShape="0"><a:srgbClr val="000000"><a:alpha val="30000"/></a:srgbClr></a:outerShdw></a:effectLst>'
LNW = ['<a:ln w="57150"><a:solidFill><a:srgbClr val="FFFFFF"/></a:solidFill></a:ln>' + SHD,
       '<a:ln w="76200"><a:solidFill><a:srgbClr val="112233"/></a:solidFill></a:ln>' + SHD]

H = r"""const w=(n)=>new Promise(r=>setTimeout(r,n)); const J=(o)=>JSON.stringify(o);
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
const NV=(v)=>v===undefined?null:v;
const EXP=__EXP__, LNW=__LNW__;
const xget=async(id)=>{ const res=await fetch('/api/export/'+encodeURIComponent(id),{method:'POST'}); let j=null; try{ j=await res.json(); }catch(e){} const r={st:res.status, ok:!!(j&&j.ok), url:j&&j.url, err:j&&j.error};
  if(!(r.st===200&&r.ok&&r.url)) return {r, buf:null}; const buf=await (await fetch(j.url,{cache:'no-store'})).arrayBuffer(); r.size=buf.byteLength; return {r, buf}; };
const picSp=(xml)=>(String(xml||'').match(/<p:pic\b[^>]*>[\s\S]*?<\/p:pic>/g)||[]).map(p=>((p.match(/<p:spPr\b[^>]*>[\s\S]*?<\/p:spPr>/)||[''])[0]).replace(/<a:xfrm\b[^>]*>[\s\S]*?<\/a:xfrm>/,''));
"""


def sub(js, **kw):
    for k, v in kw.items():
        js = js.replace("__" + k + "__", v)
    return js


def step(name, js, **kw):
    d = {"name": name, "js": sub(H, EXP=jd(EXP), LNW=jd(LNW)) + js}
    d.update(kw)
    return d


MAKE = sub(r"""for(const k of Object.keys(sessionStorage)) if(/^zfp_/.test(k)) SSdel(k);
const r={put:await putD('zfp',__DECK__)}; const d=(await srv('zfp')).j||{}; const els=((d.slides||[])[0]||{}).elements||[];
r.kept=els.map(e=>({id:e.id, effect:NV(e.effect), effectLevel:NV(e.effectLevel), frameWidth:NV(e.frameWidth), frameColor:NV(e.frameColor)}));
return (r.put===200&&JK(r.kept)===JK([{id:'F1',effect:'frame',effectLevel:null,frameWidth:null,frameColor:null},{id:'F2',effect:'frame',effectLevel:3,frameWidth:8,frameColor:'#112233'}]))||J(r);""",
           DECK=jd(DECK))

EXIMP = r"""const {r,buf}=await xget('zfp'); if(!buf) return J(r);
const xml=await unzip1(buf,'ppt/slides/slide1.xml'); const sp=picSp(xml); r.n=sp.length; r.lnOk=LNW.map((x,i)=>!!sp[i]&&sp[i].includes(x)); r.border0=sp.every(s=>(s.match(/<a:ln\b/g)||[]).length===1);
if(r.n===2) SSset('zfp_sp',sp); else r.sp=sp;
const imp=await post('/api/decks',{action:'import',name:'zfp-'+Date.now()+'.pptx',title:'액자 PPTX 왕복(가져온 덱)',data:B64(new Uint8Array(buf))});
r.ist=imp.st; r.kind=imp.j&&imp.j.kind; r.iw=imp.j&&imp.j.warnings; r.ierr=imp.j&&imp.j.error;
if(imp.j&&imp.j.id){ SSset('zfp_id',imp.j.id); SSset('zfp_res',imp.j); }
return (r.st===200&&r.ok&&r.n===2&&r.lnOk.every(Boolean)&&r.border0&&r.ist===200&&r.kind==='deck'&&!!SS('zfp_id'))||J(r);"""

CHK = r"""const ID=SS('zfp_id'), res=SJ('zfp_res')||{}; if(!ID) return '앞 단계에서 가져온 덱 id 없음(zfp_id)';
const d=await srv(ID); if(d.st!==200||!d.j) return '가져온 덱을 읽지 못함 '+d.st;
const ims=(d.j.slides||[]).flatMap(s=>s.elements||[]).filter(e=>e.type==='image').sort((a,b)=>a.x-b.x);
const got=ims.map(o=>({effect:NV(o.effect), effectLevel:NV(o.effectLevel), frameColor:NV(o.frameColor), frameWidth:NV(o.frameWidth), border:NV(o.border), shadow:NV(o.shadow)}));
const ws=(res.warnings||[]).filter(x=>/그림|효과|테두리|그림자|액자/.test(String(x)));
return (ims.length===2&&JK(got)===JK(EXP)&&!ws.length)||J({n:ims.length, got, want:EXP, ws, all:res.warnings});"""

REEX = r"""const ID=SS('zfp_id'), sp0=SJ('zfp_sp'); if(!ID||!sp0) return '앞 단계 값 없음(zfp_id · zfp_sp)';
const {r,buf}=await xget(ID); if(!buf) return J(r);
const sp=picSp(await unzip1(buf,'ppt/slides/slide1.xml')); r.n=sp.length; r.same=sp.map((s,i)=>s===sp0[i]);
return (r.n===2&&r.same.every(Boolean))||J({...r, sp0, sp});"""

CLEAN = r"""const del=async(id)=>{ const x=await post('/api/decks',{action:'delete',id}); return x.st===200||(x.st===400&&/없는/.test((x.j&&x.j.error)||'')); };
const IDS=['zfp',SS('zfp_id')].filter(Boolean); const r={ids:IDS, del:[]}; for(const id of IDS) r.del.push(await del(id));
for(const k of Object.keys(sessionStorage)) if(/^zfp_/.test(k)) SSdel(k);
const lst=await (await fetch('/api/decks',{cache:'no-store'})).text(); r.left=IDS.filter(id=>lst.includes('"'+id+'"'));
return (IDS.length===2&&r.del.every(Boolean)&&!r.left.length)||J(r);"""

HOME = "/studio/#tbltest/1"


def build():
    steps = [
        step("⓪ 준비 - sessionStorage zfp_* 지움 · 슬라이드 덱 zfp(그림 둘 - F1 액자 기본 · F2 effectLevel 3 + frameWidth 8 + frameColor #112233) PUT → 서버가 그대로 받음", MAKE),
        step("① POST /api/export/zfp(PPTX) → slide1.xml 의 p:pic 둘 · p:spPr = F1 a:ln w 57150 FFFFFF · F2 w 76200 112233 + 액자 기본 그림자(outerShdw blurRad 57150 dist 19050 · alpha 30000) · a:ln 하나씩 → "
             "spPr(a:xfrm 뺌)를 zfp_sp 에 · POST /api/decks {action:'import', name '….pptx'} → 200 · kind deck · id zfp_id", EXIMP, timeout=180000),
        step("② 가져온 덱 그림 둘(x 차례) - F1 = effect frame 만(effectLevel · frameColor · frameWidth 키 없음) · F2 = effect frame + frameWidth 8 + frameColor #112233(effectLevel 3 은 안 돌아옴) · "
             "둘 다 border · shadow 키 없음(0.26.73 frame_from) · 가져오기 경고에 그림 · 효과 · 테두리 · 그림자 · 액자 없음", CHK),
        step("③ 가져온 덱 다시 POST /api/export/<zfp_id> → slide1.xml 의 p:pic spPr(a:xfrm 뺌) 둘이 ① 과 글자까지 같다", REEX, timeout=180000),
        step("④ 정리 - zfp · 가져온 덱 지우기(휴지통) · /api/decks 목록에 없음 · sessionStorage zfp_* 지움 "
             "(내보낸 out/zfp.pptx · out/<가져온 id>.pptx · 가져온 그림 out/import/zfp-…-<id>/ 는 지우는 API 가 없어 남는다)", CLEAN, timeout=60000),
    ]
    return {"base": "http://127.0.0.1:5667", "timeout": 600, "pages": [{"url": HOME, "wait": 2500, "steps": steps}]}


if __name__ == "__main__":
    out = Path(sys.argv[sys.argv.index("--out") + 1]) if "--out" in sys.argv else SC / "frameppt_test.json"
    doc = build()
    out.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print("ok", out.name, sum(len(p["steps"]) for p in doc["pages"]), "단계")
