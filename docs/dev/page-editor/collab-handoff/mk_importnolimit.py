# 엑셀 가져오기 '큰 파일도 전부 가져오기' · '제한 없이 다시 가져오기'(0.26.60 feat/import-nolimit)
#   → studio/tests/scenarios/importnolimit_test.json
#   ① (가장 중요) 기본 한도로 가져오기(잘림) → 시트 열기 → 자동 저장을 기다림 → 띠 #importNoticeGo → 성공(409 가 아님) → 다시 읽은 시트에 한도 밖 칸
#      열자마자 저장되어 해시가 바뀌면 409 가 된다 - 그때는 '열고 기다리는 사이 서버 문서가 달라졌다(달라진 키)' · '고치지 않았는데 409' 로 결함을 적는다
#   ①-2 한도 밖 칸을 가리키는 수식(A2 =IP6000 · 엑셀 계산값 6000250 · A3 =A2+1 의존 수식)이 든 잘린 파일 - PG-232(5af8e83) 뒤로는 표지 farRef 로
#      다시 계산하지 않고 엑셀 값 그대로(A2 6000250 · A3 6000251 · 격자 td.far 왼쪽 위 주황 삼각형 + 풍선말 - 한국어 · ?lang=en 영어) · 열기만 → 다시 가져오기 200 ·
#      제한 없이 다시 가져오면 표지 없음 / 같은 파일을 하나 더(e) - 새 수식 =A2+1 이 가져온 값을 씀 · XLSX 내보내기에 <f>IP6000</f><v>6000250</v> ·
#      A2 를 직접 고치면(같은 글이어도) 표지가 풀려 다시 계산(0 · 의존 칸 1) / noLimit 가져오기(g)에는 표지 없음
#   ② 새 문서 창(NexaNewDoc) - #ndNoLimit 기억(localStorage nexa-import-nolimit · '자세히' 창 #snNoLimit 와 같은 키) · 가져오는 중 글 · 잘림 → #ndReimport ·
#      .nd-foot 단추 셋(취소 · 다시 가져오기 · 열기) 한 줄 · 넘침 없음 → 다시 가져오기(진행 글) → #ndBig 크기 한 줄 · 단추 숨김 / 서버에서 고친 뒤 → #ndReErr 409 까닭
#   ③ 시트 띠 자리(#engNotice 바로 뒤 · 격자 위) · 고친 뒤(저장 대기 중 = 알림만 · 저장 뒤 = 409 까닭 · 단추 숨김) · 닫으면 격자가 띠 높이만큼 커짐
#   ④ 전체 가져오기(noLimit) - 행 6000 · 열 250 · 한도 밖 칸 있음 · 먼 칸(IP6000)으로 스크롤 · 고쳐 저장(서버에 남음)
#   ⑤ reimport 경로 검사(fetch 로 바로) - 원본 이름에 .. · / · \ · : · 빈 이름 → 409(원본 없음) · 남의 원본 → 409(기록 없음) · 시트 아님 → 409 · 잘못된 id → 400
#   ⑥ (덤 · 판정 없음) 촘촘한 6000행 × 4열 가져오기 · 다시 가져오기 걸린 시간
#   ⑦ 정리 - 만든 문서 모두 지움(휴지통). 작업 공간 out/import 의 원본 · .import.json 은 지우는 API 가 없어 남는다(시험 작업 공간 fixture 안)
# 시험 XLSX 는 커밋하지 않는다 - 브라우저 안에서 만든다(아래 LIB: 무압축 zip 작성기 + 최소 통합 문서 · inlineStr · 수식은 계산값과 함께).
#   칸은 듬성듬성(한도 경계 A5000 · GR1 안 / A5001 · GS1 · IP6000 밖) - 한도 판정에 큰 데이터는 필요 없다. 그림 · 도형이 없어 Excel 을 띄우지 않는다.
# 기대값 = sheet_import.py 규칙(MAX_ROWS 5000 · MAX_COLS 200 · stats {name, rows, cols, cells, (잘렸으면) dropped, srcRows, srcCols} · 경고 문구) · server.py reimport 409 까닭 글 그대로.
# 쪽: P0 가져오기 · ① / P1 ①-2 / P2 ③ · ② / P3 ④ / P4 ⑤ · ⑥ · ⑦ - 쪽마다 /studio/#tbltest/1 에서 시작해 단계 안에서 시트로 옮긴다(가져온 id 는 실행 때 정해진다)
#   python mk_importnolimit.py [--out <json>] [--lib <js>]   (--lib = 브라우저 도우미만 따로 써 본다 - node 로 zip 확인용)
import json
import sys
from pathlib import Path

SC = Path(__file__).resolve().parents[4] / "studio" / "tests" / "scenarios"
out = Path(sys.argv[sys.argv.index("--out") + 1]) if "--out" in sys.argv else SC / "importnolimit_test.json"


def jd(o):
    return json.dumps(o, ensure_ascii=False)


def sub(js, **kw):
    for k, v in kw.items():
        js = js.replace("__" + k + "__", v if isinstance(v, str) and k.startswith("S_") else jd(v))
    return js


def col_name(c):  # sheet_import.col_name 과 같다
    s = ""
    c += 1
    while c:
        c, m = divmod(c - 1, 26)
        s = chr(65 + m) + s
    return s


MR, MC = 5000, 200
TAB = "큰표"
IN_R, IN_C = f"A{MR}", f"{col_name(MC - 1)}1"          # A5000 · GR1 - 한도 안 끝
OUT_R, OUT_C = f"A{MR + 1}", f"{col_name(MC)}1"        # A5001 · GS1 - 한도 밖 첫 칸
FAR = f"{col_name(249)}6000"                           # IP6000 - 원본 끝(6000행 × 250열)
FAR_RC = [5999, 249]
CELLS_A = {"A1": "머리", "B1": 1, "C1": {"f": "B1*2", "v": 2}, IN_R: "끝행", IN_C: "끝열", OUT_R: "넘은행", OUT_C: "넘은열", FAR: 6000250}
CELLS_B = {**CELLS_A, "A2": {"f": FAR, "v": 6000250}, "A3": {"f": "A2+1", "v": 6000251}}   # 한도 밖 칸을 가리키는 수식(엑셀 계산값) · 그것에 기대는 수식(한도 안)
FAR_KO = "한도 밖 칸을 참조 - 가져온 값 표시 중 · 제한 없이 다시 가져오면 풀림"   # sheet.js FAR_TIP · i18n/en.js(PG-232)
FAR_EN = "Refers to cells beyond the import limit - showing the imported value · re-import without the limit to recalculate"
FAR_COLOR = "rgb(245, 158, 11)"   # sheet.html #grid td.far > .cv::before border-top #F59E0B
assert (IN_C, OUT_C, FAR) == ("GR1", "GS1", "IP6000")


def stats(cells, cut):
    inside = [k for k in cells if k not in (OUT_R, OUT_C, FAR)]
    if cut:
        return {"name": TAB, "rows": MR, "cols": MC, "cells": len(inside), "dropped": 3, "srcRows": 6000, "srcCols": 250}
    return {"name": TAB, "rows": 6000, "cols": 250, "cells": len(cells)}


ST_A_CUT, ST_A_FULL, ST_B_CUT, ST_B_FULL = stats(CELLS_A, True), stats(CELLS_A, False), stats(CELLS_B, True), stats(CELLS_B, False)
W_CUT = f"{TAB}: {MR}행·{MC}열을 넘는 칸 3개는 옮기지 않았다(원본 6,000행 × 250열)"
W_FAR = f"{TAB}: 옮기지 않은 칸을 참조하는 수식 1개 - 다시 계산하면 값이 달라질 수 있다"
R_EDIT = "가져온 뒤 문서를 고쳤다 - 고친 것을 잃지 않도록 다시 가져오지 않는다(새로 가져오기로 새 문서를 만든다)"
R_CHG = "가져온 뒤 문서가 바뀌었다 - 다시 가져오면 그 뒤에 고친 내용은 사라진다(이전 판은 기록에 남는다)"   # 409 code changed(0.26.60 보완 b0e5a9e)
REIMPORT_ASK = "가져온 뒤 문서가 바뀌었습니다. 다시 가져오면 그 뒤에 고친 내용은 사라집니다(이전 판은 기록에 남습니다). 계속할까요?"   # 화면 확인 창(sheet.js · nexa-newdoc.js 같은 글)
R_SRC = "가져온 원본이 작업 공간 out/import 에 없다(이 편집기에서 가져온 문서만 다시 가져온다)"
R_MARK = "이 문서를 가져온 기록이 없다"
R_KIND = "시트 문서가 아니다"
R_ID = "없는 문서"
NOTICE = "큰 파일이라 5,000행 · 200열까지만 가져왔습니다"
DIRTY_TOAST = "고친 것이 있어 다시 가져오지 않습니다 - 고친 것을 잃지 않도록(새 문서 창에서 '큰 파일도 전부 가져오기'를 켜고 새로 가져오세요)"
PROG = "다시 가져오는 중… 큰 파일은 몇 분 걸릴 수 있습니다"
NL_LABEL = "큰 파일도 전부 가져오기"
NL_HINT = "5,000행 · 200열을 넘는 칸까지 읽습니다. 가져오기와 편집이 느려질 수 있습니다"
BIG_A = f"칸 {len(CELLS_A)}개 · 6,000행 × 250열 - 큰 문서라 느릴 수 있습니다"
KEYS = ["inl_a", "inl_b", "inl_c", "inl_e", "inl_f", "inl_g", "inl_n", "inl_n2", "inl_t1"]
LANG_BACK = r"""{ const pv=SS('inl_lang'); if(pv!=null){ if(pv==='\u0000') localStorage.removeItem('nexa-lang'); else localStorage.setItem('nexa-lang',pv); SSdel('inl_lang'); } }"""   # ?lang=en 단계 앞의 표시 언어로 되돌림
PIDS = ["zinl_p1", "zinl_p2", "zinl_p3", "zinl_p4", "zinl_p5", "zinl_p6", "zinl_p7", "zinl_p8", "zinl_p9", "zinl_pa", "zinl_pb"]

# ---------------------------------------------------------------- 공용(모든 단계 앞) - 저장소 · 서버 · 지문 · zip/xlsx 작성기 · 가져오기
LIB = r"""const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s); const qa=(s)=>[...document.querySelectorAll(s)]; const J=(o)=>JSON.stringify(o);
const SK=(o)=>Array.isArray(o)?o.map(SK):o&&typeof o==='object'?Object.keys(o).sort().reduce((a,k)=>(a[k]=SK(o[k]),a),{}):o; const JK=(o)=>J(SK(o));
const SS=(k)=>sessionStorage.getItem(k); const SSset=(k,v)=>sessionStorage.setItem(k,typeof v==='string'?v:J(v)); const SSdel=(k)=>sessionStorage.removeItem(k);
const SJ=(k)=>{ try{ return JSON.parse(sessionStorage.getItem(k)||'null'); }catch(e){ return null; } };
const srv=async(id)=>{ const r=await fetch('/api/deck/'+encodeURIComponent(id),{cache:'no-store'}); let j=null; try{ j=await r.json(); }catch(e){} return {st:r.status,j}; };
const post=async(u,b)=>{ const r=await fetch(u,{method:'POST',headers:{'Content-Type':'application/json'},body:J(b||{})}); let j=null; try{ j=await r.json(); }catch(e){} return {st:r.status,j}; };
const putDoc=async(id,d)=>(await fetch('/api/deck/'+encodeURIComponent(id)+'?force=1',{method:'PUT',headers:{'Content-Type':'application/json'},body:J(d)})).status;
const FP=(d)=>{ const o={...(d||{})}; delete o.updated; return JK(o); };
const NRM=(d)=>{ const o={...(d||{})}; delete o.updated; delete o.id; if(Array.isArray(o.sheets)) o.sheets=o.sheets.map(t=>{ if(!t||typeof t!=='object') return t; const cells={};
  for(const [k,c0] of Object.entries(t.cells||{})){ let c=c0; if(c&&typeof c==='object'&&(c.f||c.sp)){ c=Object.fromEntries(Object.entries(c).filter(([kk])=>!(kk==='v'||(kk==='sp'&&!c0.f)))); if(!Object.keys(c).length) continue; } cells[k]=c; } return {...t,cells}; }); return o; };
const CV0=(c)=>c&&typeof c==='object'?(c.v===undefined?null:c.v):(c===undefined?null:c);
const DIFF=(a,b)=>{ const o=[]; if(!a||!b) return ['문서 없음']; for(const k of new Set([...Object.keys(a),...Object.keys(b)])){ if(k==='updated'||k==='sheets') continue; if(JK(a[k])!==JK(b[k])) o.push(k); }
  (a.sheets||[]).forEach((s,i)=>{ const t=(b.sheets||[])[i]||{}; for(const k of new Set([...Object.keys(s),...Object.keys(t)])){ if(k==='cells') continue; if(JK(s[k])!==JK(t[k])) o.push('sheets['+i+'].'+k); }
    const c1=s.cells||{}, c2=t.cells||{}; for(const k of new Set([...Object.keys(c1),...Object.keys(c2)])) if(JK(c1[k])!==JK(c2[k])) o.push('cells.'+k+' '+J(c1[k])+' → '+J(c2[k])); }); return o.slice(0,12); };
const CRCT=(()=>{ const t=new Uint32Array(256); for(let n=0;n<256;n++){ let c=n; for(let k=0;k<8;k++) c=(c&1)?(0xEDB88320^(c>>>1)):(c>>>1); t[n]=c>>>0; } return t; })();
const CRC=(u)=>{ let c=0xFFFFFFFF; for(let i=0;i<u.length;i++) c=CRCT[(c^u[i])&255]^(c>>>8); return (c^0xFFFFFFFF)>>>0; };
const ZIP=(files)=>{ const enc=new TextEncoder(), parts=[], cen=[]; let off=0;
  for(const [name,text] of files){ const nb=enc.encode(name), db=enc.encode(text), crc=CRC(db);
    const h=new DataView(new ArrayBuffer(30)); h.setUint32(0,0x04034b50,true); h.setUint16(4,20,true); h.setUint16(6,0x0800,true); h.setUint16(8,0,true); h.setUint16(10,0,true); h.setUint16(12,0x21,true);
    h.setUint32(14,crc,true); h.setUint32(18,db.length,true); h.setUint32(22,db.length,true); h.setUint16(26,nb.length,true); h.setUint16(28,0,true); parts.push(new Uint8Array(h.buffer),nb,db);
    const c=new DataView(new ArrayBuffer(46)); c.setUint32(0,0x02014b50,true); c.setUint16(4,20,true); c.setUint16(6,20,true); c.setUint16(8,0x0800,true); c.setUint16(10,0,true); c.setUint16(12,0,true); c.setUint16(14,0x21,true);
    c.setUint32(16,crc,true); c.setUint32(20,db.length,true); c.setUint32(24,db.length,true); c.setUint16(28,nb.length,true); c.setUint16(30,0,true); c.setUint16(32,0,true); c.setUint16(34,0,true); c.setUint16(36,0,true); c.setUint32(38,0,true); c.setUint32(42,off,true);
    cen.push(new Uint8Array(c.buffer),nb); off+=30+nb.length+db.length; }
  const csz=cen.reduce((a,b)=>a+b.length,0), e=new DataView(new ArrayBuffer(22)); e.setUint32(0,0x06054b50,true); e.setUint16(8,files.length,true); e.setUint16(10,files.length,true); e.setUint32(12,csz,true); e.setUint32(16,off,true);
  const all=[...parts,...cen,new Uint8Array(e.buffer)], o=new Uint8Array(all.reduce((a,b)=>a+b.length,0)); let p=0; for(const b of all){ o.set(b,p); p+=b.length; } return o; };
const CI=(s)=>{ let n=0; for(const ch of s) n=n*26+ch.charCodeAt(0)-64; return n-1; };
const PR=(k)=>{ const m=k.match(/^([A-Z]+)(\d+)$/); return [+m[2]-1, CI(m[1])]; };
const XE=(s)=>String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
const XLSX=(cells,tab)=>{ const rows=new Map(); for(const k of Object.keys(cells)){ const [r,c]=PR(k); if(!rows.has(r)) rows.set(r,[]); rows.get(r).push([c,k]); }
  const sd=[]; for(const r of [...rows.keys()].sort((a,b)=>a-b)){ sd.push('<row r="'+(r+1)+'">'); for(const [c,k] of rows.get(r).sort((a,b)=>a[0]-b[0])){ const v=cells[k];
      if(v&&typeof v==='object') sd.push('<c r="'+k+'"'+(typeof v.v==='string'?' t="str"':'')+'><f>'+XE(v.f)+'</f><v>'+XE(v.v)+'</v></c>');
      else if(typeof v==='number') sd.push('<c r="'+k+'"><v>'+v+'</v></c>');
      else sd.push('<c r="'+k+'" t="inlineStr"><is><t>'+XE(v)+'</t></is></c>'); } sd.push('</row>'); }
  const NS='http://schemas.openxmlformats.org/', H='<?xml version="1.0" encoding="UTF-8" standalone="yes"?>', REL=NS+'officeDocument/2006/relationships';
  return ZIP([['[Content_Types].xml',H+'<Types xmlns="'+NS+'package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/></Types>'],
    ['_rels/.rels',H+'<Relationships xmlns="'+NS+'package/2006/relationships"><Relationship Id="rId1" Type="'+REL+'/officeDocument" Target="xl/workbook.xml"/></Relationships>'],
    ['xl/workbook.xml',H+'<workbook xmlns="'+NS+'spreadsheetml/2006/main" xmlns:r="'+REL+'"><sheets><sheet name="'+XE(tab||__TAB__)+'" sheetId="1" r:id="rId1"/></sheets></workbook>'],
    ['xl/_rels/workbook.xml.rels',H+'<Relationships xmlns="'+NS+'package/2006/relationships"><Relationship Id="rId1" Type="'+REL+'/worksheet" Target="worksheets/sheet1.xml"/></Relationships>'],
    ['xl/worksheets/sheet1.xml',H+'<worksheet xmlns="'+NS+'spreadsheetml/2006/main"><sheetData>'+sd.join('')+'</sheetData></worksheet>']]); };
const B64=(u)=>{ let s=''; for(let i=0;i<u.length;i+=0x8000) s+=String.fromCharCode.apply(null,u.subarray(i,i+0x8000)); return btoa(s); };
const unzip1=async(buf,name)=>{ const dv=new DataView(buf), u8=new Uint8Array(buf), td=new TextDecoder(); let e=buf.byteLength-22; while(e>=0&&dv.getUint32(e,true)!==0x06054b50) e--; if(e<0) return null;
  let p=dv.getUint32(e+16,true); const n=dv.getUint16(e+10,true);
  for(let i=0;i<n;i++){ const m=dv.getUint16(p+10,true), cs=dv.getUint32(p+20,true), fl=dv.getUint16(p+28,true), xl=dv.getUint16(p+30,true), cl=dv.getUint16(p+32,true), lo=dv.getUint32(p+42,true); const nm=td.decode(u8.subarray(p+46,p+46+fl));
    if(nm===name){ const s0=lo+30+dv.getUint16(lo+26,true)+dv.getUint16(lo+28,true), data=u8.subarray(s0,s0+cs); if(m===0) return td.decode(data); return await new Response(new Blob([data]).stream().pipeThrough(new DecompressionStream('deflate-raw'))).text(); }
    p+=46+fl+xl+cl; } return null; };
const CELLS_A=__CELLS_A__, CELLS_B=__CELLS_B__;
const imp=async(tag,cells,noLimit)=>{ const body={action:'import',name:'inl-'+tag+'-'+Date.now()+'.xlsx',title:'한도 시험 '+tag,data:B64(XLSX(cells))}; if(noLimit) body.noLimit=true;
  const r=await post('/api/decks',body); if(r.j&&r.j.id){ SSset('inl_'+tag,r.j.id); const d=await srv(r.j.id); SSset('inl_doc_'+tag,d.j); SSset('inl_res_'+tag,r.j); } return r; };
""".replace("__TAB__", jd(TAB)).replace("__CELLS_A__", jd(CELLS_A)).replace("__CELLS_B__", jd(CELLS_B))

# 시트 화면 도우미 - ID = sessionStorage 의 그 태그 문서 · 시트가 그 문서로 다 뜰 때까지
SHEET = r"""const TAG=__TAG__, ID=SS('inl_'+TAG); if(!ID) return '앞 단계에서 만든 문서 id 없음(inl_'+TAG+')';
await until(()=>window.NexaSheet&&NexaSheet.S&&NexaSheet.S.deck&&NexaSheet.S.id===ID&&document.body.dataset.ready==='1',20000);
if(!(window.NexaSheet&&NexaSheet.S&&NexaSheet.S.id===ID)) return '시트 '+ID+' 가 뜨지 않았다 · 지금 '+location.pathname+location.search;
const N=NexaSheet, X=N.x, S=N.S, ED=()=>X.ED();
const SH=()=>S.deck.sheets[S.ti];
const raw=(k)=>{ const c=SH().cells[k]; return c===undefined?null:c; };
const V=(k)=>CV0(raw(k));
const KD=(t,key,o)=>{ const ev=new KeyboardEvent('keydown',{key,bubbles:true,cancelable:true,composed:true,...(o||{})}); (t||document.activeElement||document.body).dispatchEvent(ev); return ev; };
const sel=async(k)=>{ if(S.edit) X.endEdit(true); const p=X.parseRef(k); X.selectCell(p.r,p.c); await w(200); };
const put=async(k,t)=>{ await sel(k); X.startEdit('enter',t); await w(80); KD(ED(),'Enter'); await w(350); };
const saved=async()=>{ await until(()=>!S.dirty&&!S.edit,15000); await w(300); return !S.dirty; };
const TOAST=()=>{ const t=q('#toast'); return t?t.textContent:null; };
const R=(e)=>e.getBoundingClientRect();
const TD=(k)=>{ const p=X.parseRef(k); return q('#grid td[data-r="'+p.r+'"][data-c="'+p.c+'"]'); }; const isFar=(k)=>{ const t=TD(k); return !!t&&t.classList.contains('far'); };
const FARS=(cells)=>Object.keys(cells||{}).filter(k=>{ const c=cells[k]; return !!c&&typeof c==='object'&&'farRef' in c; });
const tap=()=>{ if(window.__inlTap) return; window.__inlTap=1; window.__X=[]; const f0=window.fetch.bind(window);
  window.fetch=async(u,o)=>{ const s=String(u&&u.url||u); let b=null; if(o&&o.method==='POST'&&/\/api\/decks(\?|$)/.test(s)){ try{ b=JSON.parse(o.body); }catch(e){} }
    const res=await f0(u,o); if(b&&b.action){ let j=null; try{ j=await res.clone().json(); }catch(e){} const rec={act:b.action,st:res.status,j,body:{...b,data:b.data?'(b64)':undefined}}; window.__X.push(rec);
      if(b.action==='reimport') sessionStorage.setItem('inl_re_'+b.id,J({st:res.status,j})); }
    return res; }; };
""".replace("__TAG__", "'__T__'")


def sheet_js(tag, body):
    return LIB + SHEET.replace("__T__", tag) + body


def step(name, js, **kw):
    d = {"name": name, "js": js}
    d.update(kw)
    return d


def nav(tag, cut, en=False):
    """en = ?lang=en 으로 연다(앞 표시 언어를 sessionStorage inl_lang 에 두고 - en 이 아닌 nav · ⑦ 정리가 되돌린다)"""
    lang = (r"""if(SS('inl_lang')==null) SSset('inl_lang',localStorage.getItem('nexa-lang')==null?'\u0000':localStorage.getItem('nexa-lang'));""" if en else LANG_BACK) + "\n"
    js = LIB + lang + sub(r"""if(window.NexaSheet&&NexaSheet.S&&(NexaSheet.S.dirty||NexaSheet.S.edit)){ if(NexaSheet.S.edit) NexaSheet.x.endEdit(true); await until(()=>!NexaSheet.S.dirty,15000); }
const id=SS('inl_'+__TAG__); if(!id) return '앞 단계에서 만든 문서 id 없음(inl_'+__TAG__+')';
if(__CUT__) SSset('nexaImportCut',id); else SSdel('nexaImportCut');
setTimeout(()=>{ location.href='/studio/sheet.html?deck='+encodeURIComponent(id)+__Q__; },30); return true;""", TAG=tag, CUT=cut, Q="&lang=en" if en else "")
    return step(f"(옮김) 시트 '{tag}' 열기{' - 영어 화면(?lang=en)' if en else ''} - sessionStorage nexaImportCut {'= 그 id(새 문서 창 · 자세히 창이 남기는 것과 같게)' if cut else '없음'}", js, wait=3500)


# ---------------------------------------------------------------- P0 - 가져오기(API · 기본 한도 / 전체)
S0 = LIB + LANG_BACK + "\n" + sub(r"""for(const k of Object.keys(sessionStorage)) if(/^inl_/.test(k)) SSdel(k); SSdel('nexaImportCut'); SSdel('nexaImportWarn'); localStorage.removeItem('nexa-import-nolimit');
const r={}, chk=(tag,res,st,cut,warnIn)=>{ const j=res.j||{}; const tabs=(j.stats&&j.stats.tabs)||[]; const ws=j.warnings||[];
  const o={st:res.st,id:!!j.id,kind:j.kind,sheets:j.sheets,cut:j.cut,noLimit:j.noLimit,tabs:JK(tabs)===JK([st]),warnOk:warnIn.every(x=>ws.includes(x)),noCutWarn:cut||!ws.some(x=>x.includes('넘는 칸'))};
  o.ok=o.st===200&&o.id&&o.kind==='sheet'&&o.sheets===1&&o.cut===cut&&o.noLimit===!cut&&o.tabs&&o.warnOk&&o.noCutWarn; if(!o.ok){ o.got={tabs,ws}; } return o; };
r.a=chk('a',await imp('a',CELLS_A,false),__ST_A_CUT__,true,[__W_CUT__]);
r.b=chk('b',await imp('b',CELLS_B,false),__ST_B_CUT__,true,[__W_CUT__,__W_FAR__]);
r.c=chk('c',await imp('c',CELLS_A,false),__ST_A_CUT__,true,[__W_CUT__]);
r.f=chk('f',await imp('f',CELLS_A,true),__ST_A_FULL__,false,[]);
r.e=chk('e',await imp('e',CELLS_B,false),__ST_B_CUT__,true,[__W_CUT__,__W_FAR__]);
r.g=chk('g',await imp('g',CELLS_B,true),__ST_B_FULL__,false,[]);
const da=SJ('inl_doc_a'); r.src=!!(da&&/^\d{8}-\d{6}-inl-a-\d+\.xlsx$/.test(da.source||'')); r.cellsA=da&&JK(Object.keys(da.sheets[0].cells).sort())===JK(__KEYS_A__);
const FR=(tag)=>{ const d=SJ('inl_doc_'+tag); const c=(d&&d.sheets&&d.sheets[0].cells)||{}; return {far:Object.keys(c).filter(k=>c[k]&&typeof c[k]==='object'&&'farRef' in c[k]),a2:c.A2,a3:c.A3}; };
r.farB=FR('b'); r.farE=FR('e'); r.farG=FR('g');
const cutFar=(x)=>J(x.far)===J(['A2'])&&x.a2&&x.a2.f==='='+__FAR__&&x.a2.farRef===x.a2.f&&x.a2.v===6000250&&x.a3&&x.a3.v===6000251;
r.farOk=cutFar(r.farB)&&cutFar(r.farE)&&r.farG.far.length===0&&!!r.farG.a2&&r.farG.a2.v===6000250;
return (['a','b','c','f','e','g'].every(k=>r[k].ok)&&r.src&&r.cellsA&&r.farOk)||J(r);""",
               ST_A_CUT=ST_A_CUT, ST_B_CUT=ST_B_CUT, ST_A_FULL=ST_A_FULL, ST_B_FULL=ST_B_FULL, W_CUT=W_CUT, W_FAR=W_FAR, FAR=FAR,
               KEYS_A=sorted(k for k in CELLS_A if k not in (OUT_R, OUT_C, FAR)))


def open_wait(tag, extra_ok, extra_r):
    """잘린 시트를 열고 띠를 본 뒤 5초 기다려(자동 저장) 서버 문서가 가져온 때와 같은지 - 다르면 결함(다시 가져오기가 409 가 된다)"""
    return sheet_js(tag, sub(r"""const r={}; tap();
await until(()=>q('#importNotice'),6000); const el=q('#importNotice'), m=el&&el.querySelector('#importNoticeMsg'), go=el&&el.querySelector('#importNoticeGo');
r.notice=!!el; r.msg=m&&m.textContent; r.go=!!(go&&!go.hidden&&!go.disabled&&go.textContent==='제한 없이 다시 가져오기'); r.cut=S.importCut===true;
r.inR=V(__IN_R__); r.outR=V(__OUT_R__); r.far=V(__FAR__);
""" + extra_r + r"""
await w(5000); r.dirty=!!S.dirty; r.edit=!!S.edit;
const d=await srv(ID), d0=SJ('inl_doc_'+TAG); r.same=FP(NRM(d.j))===FP(NRM(d0)); if(FP(d.j)!==FP(d0)) r.diff=DIFF(d0,d.j);
const base=r.notice&&r.msg===__NOTICE__&&r.go&&r.cut&&r.inR==='끝행'&&r.outR===null&&r.far===null""" + extra_ok + r""";
if(base&&!r.dirty&&r.same) return true;
return (r.same?'':'결함 - 열고 5초 기다리는 사이 서버 문서가 가져온 때와 달라졌다(다시 계산 말고 - 해시가 바뀌어 다시 가져오기가 409 가 된다) 달라진 곳 '+J(r.diff)+' / ')+(r.dirty?'저장 대기 중(S.dirty) / ':'')+J(r);""",
                                IN_R=IN_R, OUT_R=OUT_R, FAR=FAR, NOTICE=NOTICE))


def click_go(tag):
    """띠의 [제한 없이 다시 가져오기] - 성공하면 sheet.js 가 location.reload() 한다. 문맥이 사라지면 smoke 가 같은 js 를 새 쪽에서 한 번 더 돌리므로
    응답 기록(sessionStorage inl_re_<id>)이 있으면 다시 누르지 않고 판정만 한다"""
    return sheet_js(tag, r"""const K='inl_re_'+ID; let rec=SJ(K); const r={again:!!rec};
if(!rec){ tap(); const go=q('#importNoticeGo'); if(!go) return '띠 단추 #importNoticeGo 없음';
  r.dirty=!!S.dirty; go.click(); await until(()=>SJ(K)||(q('#importNoticeMsg')&&/못했습니다/.test(q('#importNoticeMsg').textContent)),180000); rec=SJ(K);
  r.msg=q('#importNoticeMsg')&&q('#importNoticeMsg').textContent; if(rec&&rec.st===200) await w(8000); }
if(rec&&rec.st===200&&rec.j&&rec.j.reimported===true) return true;
return '결함 - 다시 가져오기 실패 '+(rec?rec.st:'응답 없음')+' '+J(rec&&rec.j)+(rec&&rec.st===409?' (가져온 뒤 고치지 않았는데 409 - 열어 둔 사이 저장으로 해시가 바뀜)':'')+' · '+J(r);""")


def verify_re(tag, st_full, extra_ok):
    return sheet_js(tag, sub(r"""const rec=SJ('inl_re_'+ID); if(!(rec&&rec.st===200)) return '앞 단계(다시 가져오기)가 실패해 건너뜀 '+J(rec);
const r={fresh:!window.__inlTap}, j=rec.j||{}; await w(500);
r.res={cut:j.cut,noLimit:j.noLimit,re:j.reimported,id:j.id===ID,tabs:JK((j.stats&&j.stats.tabs)||[])===JK([__ST__]),noCutWarn:!(j.warnings||[]).some(x=>x.includes('넘는 칸'))};
r.vals=[V(__OUT_R__),V(__OUT_C__),V(__FAR__),V(__IN_R__)]; r.notice=!!q('#importNotice'); r.ss=SS('nexaImportCut'); r.cut=!!S.importCut;
const d=(await srv(ID)).j||{}, d0=SJ('inl_doc_'+TAG)||{}; r.srv=CV0((d.sheets&&d.sheets[0].cells||{})[__FAR__]); r.source=d.source===d0.source; r.n=Object.keys(d.sheets[0].cells).length;
return (r.fresh&&r.res.cut===false&&r.res.noLimit===true&&r.res.re===true&&r.res.id&&r.res.tabs&&r.res.noCutWarn&&J(r.vals)===J(['넘은행','넘은열',6000250,'끝행'])
 &&!r.notice&&r.ss===null&&!r.cut&&r.srv===6000250&&r.source&&r.n===__ST__.cells""" + extra_ok + r""")||(r.fresh?'':'다시 읽지 않았다(location.reload 없음) / ')+J(r)+' '+J(j);""",
                             ST=st_full, OUT_R=OUT_R, OUT_C=OUT_C, FAR=FAR, IN_R=IN_R))


P0 = [
    step("⓪ (준비) 브라우저에서 XLSX 를 만들어(무압축 zip · 칸 A1 B1 C1(=B1*2) A5000 GR1 + 한도 밖 A5001 GS1 IP6000) POST /api/decks import - a · c 기본(잘림: stats 5000행 × 200열 · 칸 5 · dropped 3 · 원본 6000 × 250 · 경고 '큰표: 5000행·200열을 넘는 칸 3개는 옮기지 않았다(원본 6,000행 × 250열)') · b · e = 그 + A2 =IP6000 · A3 =A2+1(경고 '옮기지 않은 칸을 참조하는 수식 1개' 도 · A2 만 표지 farRef = '=IP6000' · v 6000250) · f = noLimit(잘리지 않음 · 6000 × 250 · 칸 8) · g = b 를 noLimit(칸 10 · 표지 없음) · source = out/import 의 '<시각>-inl-a-….xlsx'", S0, timeout=120000),
    nav("a", True),
    step("① 잘린 시트(a) 열기 - 띠 #importNotice '큰 파일이라 5,000행 · 200열까지만 가져왔습니다' · [제한 없이 다시 가져오기] · S.importCut · A5000 있음 · A5001 · IP6000 없음 / 5초 기다린 뒤 저장 대기 없음 · 서버 문서 = 가져온 때 그대로(updated · 수식 칸 v 빼고 - 다르면 결함으로 달라진 곳을 적는다)", open_wait("a", "", ""), timeout=60000),
    step("① 띠 [제한 없이 다시 가져오기] → POST reimport {id, noLimit:true} = 200 · reimported(409 면 결함: 고치지 않았는데 거절) → 문서 다시 읽기(location.reload)", click_go("a"), timeout=240000, wait=1500),
    step("① 다시 읽은 시트 - 새 쪽(새로 고침) · 응답 cut false · noLimit · stats 6000 × 250 · 칸 8 · '넘는 칸' 경고 없음 / A5001 '넘은행' · GS1 '넘은열' · IP6000 6000250 · 띠 없음 · nexaImportCut 지움 · S.importCut 아님 · 서버도 · source 그대로", verify_re("a", ST_A_FULL, ""), timeout=60000),
]
ST_FAR = sheet_js("b", sub(r"""const r={}; await w(300); const td=TD('A2'), cv=td&&td.querySelector('.cv');
r.far=[isFar('A2'),isFar('A3'),isFar('A1')]; r.n=qa('#grid td.far').length; r.tt=td&&td.getAttribute('title'); r.txt=cv&&cv.textContent;
if(cv){ const b=getComputedStyle(cv,'::before'); r.tri=[b.borderTopColor,b.content!=='none',parseFloat(b.borderTopWidth)>0,b.left,b.top]; }
r.fr=(raw('A2')||{}).farRef; r.vals=[V('A2'),V('A3')]; r.dirty=!!S.dirty;
return (J(r.far)===J([true,false,false])&&r.n===1&&r.tt===__KO__&&r.txt==='6000250'&&!!r.tri&&r.tri[0]===__COL__&&r.tri[1]&&r.tri[2]&&r.tri[3]==='0px'&&r.tri[4]==='0px'
 &&r.fr==='='+__FAR__&&J(r.vals)===J([6000250,6000251])&&!r.dirty)||J(r);""", KO=FAR_KO, COL=FAR_COLOR, FAR=FAR))

ST_FAR_EN = sheet_js("b", sub(r"""const r={}; await w(300); r.eff=window.I18N&&I18N.effective(); const td=TD('A2');
r.far=isFar('A2'); r.tt=td&&td.getAttribute('title'); r.dirty=!!S.dirty;
""" + LANG_BACK + r"""
r.back=localStorage.getItem('nexa-lang');
return (r.eff==='en'&&r.far&&r.tt===__EN__&&!r.dirty)||J(r);""", EN=FAR_EN))

S_E1 = sheet_js("e", sub(r"""const r={}; await w(300);
r.far0=[isFar('A2'),isFar('A3')]; r.fr0=(raw('A2')||{}).farRef; r.v0=[V('A2'),V('A3')];
await put('B2','=A2+1'); r.b2f=(raw('B2')||{}).f; r.b2=V('B2'); r.far1=[isFar('A2'),isFar('B2')]; r.fr1=(raw('A2')||{}).farRef; r.a2=V('A2');
r.saved=await saved(); const c=((((await srv(ID)).j||{}).sheets||[{}])[0].cells)||{}; r.srv=[(c.A2||{}).farRef,CV0(c.A2),CV0(c.A3),CV0(c.B2)];
return (J(r.far0)===J([true,false])&&r.fr0==='='+__FAR__&&J(r.v0)===J([6000250,6000251])&&r.b2f==='=A2+1'&&r.b2===6000251&&J(r.far1)===J([true,false])&&r.fr1==='='+__FAR__&&r.a2===6000250
 &&r.saved&&J(r.srv)===J(['='+__FAR__,6000250,6000251,6000251]))||J(r);""", FAR=FAR))

S_EX = sheet_js("e", sub(r"""const r={}; if(S.dirty||S.edit) await saved();
const ex=await post('/api/export/'+encodeURIComponent(ID),{}); r.st=ex.st; r.url=ex.j&&ex.j.url; if(!(ex.st===200&&ex.j&&ex.j.ok&&r.url)) return '내보내기 실패 '+J(ex);
r.ext=/\.xlsx(\?|$)/.test(r.url); const res=await fetch(r.url,{cache:'no-store'}); r.get=res.status; const buf=await res.arrayBuffer();
const xml=await unzip1(buf,'xl/worksheets/sheet1.xml'); if(!xml) return 'sheet1.xml 없음 '+J(r);
const cellX=(k)=>{ const m=xml.match(new RegExp('<c r="'+k+'"[^>]*>(.*?)</c>')); return m?m[1]:null; };
r.a2=cellX('A2'); r.a3=cellX('A3'); r.b2=cellX('B2');
r.ok=[/<f>IP6000<\/f><v>6000250(\.0)?<\/v>/.test(r.a2||''),/<f>A2\+1<\/f><v>6000251(\.0)?<\/v>/.test(r.a3||''),/<f>A2\+1<\/f><v>6000251(\.0)?<\/v>/.test(r.b2||'')];
r.noFar=!/farRef/.test(xml); r.dirty=!!S.dirty; r.fr=(raw('A2')||{}).farRef;
return (r.ext&&r.get===200&&J(r.ok)===J([true,true,true])&&r.noFar&&!r.dirty&&r.fr==='='+__FAR__)||J(r);""", FAR=FAR))

S_KEEP = sheet_js("e", sub(r"""const r={}; await sel('A2'); X.startEdit('enter','=IP6000'); await w(120); r.ed=!!S.edit;
r.txt=ED().value; ED().blur(); await w(300); if(S.edit) X.endEdit(true); await w(300);
r.left=!S.edit; r.f=(raw('A2')||{}).f; r.fr=(raw('A2')||{}).farRef; r.far=isFar('A2'); r.v=[V('A2'),V('A3')]; r.dirty=!!S.dirty;
return (r.ed&&r.txt==='='+__FAR__&&r.left&&r.f==='='+__FAR__&&r.fr==='='+__FAR__&&r.far&&J(r.v)===J([6000250,6000251]))||J(r);""", FAR=FAR))

S_FXB = sheet_js("e", sub(r"""const r={}; await sel('A2'); const fx=q('#fxIn'); fx.focus(); fx.value='=IP6000'; fx.dispatchEvent(new Event('input',{bubbles:true})); await w(120);
r.u0=S.undo.length; KD(fx,'Enter'); await w(500); r.u1=S.undo.length;
r.fr=(raw('A2')||{}).farRef===undefined; r.far=isFar('A2'); r.v=[V('A2'),V('A3')];
X.focusGrid(); await w(100); KD(document.activeElement,'z',{ctrlKey:true,code:'KeyZ'}); await w(600);
r.u2=S.undo.length; r.ae=(document.activeElement||{}).id||(document.activeElement||{}).tagName; r.ufr=(raw('A2')||{}).farRef; r.ufar=isFar('A2'); r.uv=[V('A2'),V('A3')];
return (r.fr&&!r.far&&J(r.v)===J([0,1])&&r.ufr==='='+__FAR__&&r.ufar&&J(r.uv)===J([6000250,6000251]))||J(r);""", FAR=FAR))

S_E2 = sheet_js("e", sub(r"""const r={}; await put('A2','=IP6000'); await w(300);
r.f=(raw('A2')||{}).f; r.fr=(raw('A2')||{}).farRef===undefined; r.far=isFar('A2'); r.tt=TD('A2')&&TD('A2').getAttribute('title'); r.n=qa('#grid td.far').length;
r.v=[V('A2'),V('A3'),V('B2')]; r.txt=(TD('A2')&&TD('A2').querySelector('.cv')||{}).textContent;
r.saved=await saved(); const c=((((await srv(ID)).j||{}).sheets||[{}])[0].cells)||{}; r.srv=[(c.A2||{}).f,'farRef' in (c.A2||{}),CV0(c.A2),CV0(c.A3),CV0(c.B2)]; r.srvFar=FARS(c);
return (r.f==='='+__FAR__&&r.fr&&!r.far&&r.tt!==__KO__&&r.n===0&&J(r.v)===J([0,1,1])&&r.saved&&J(r.srv)===J(['='+__FAR__,false,0,1,1])&&r.srvFar.length===0)||J(r);""", FAR=FAR, KO=FAR_KO))

P1 = [
    nav("b", True),
    step("①-2 한도 밖을 가리키는 수식이 든 잘린 시트(b · A2 =IP6000 엑셀 값 6000250 · A3 =A2+1) 열기 - 띠 · A2 수식 · 표지 farRef 그대로 · A2 6000250 · A3 6000251(PG-232 - 다시 계산하지 않고 엑셀 값) / 5초 뒤 서버 문서가 가져온 때 그대로(수식 칸 v 빼고) · 저장 대기 없음",
         open_wait("b", "&&r.a2f==='='+" + jd(FAR) + "&&r.a2fr===r.a2f&&r.a2===6000250&&r.a3===6000251", "r.a2f=(raw('A2')||{}).f; r.a2fr=(raw('A2')||{}).farRef; r.a2=V('A2'); r.a3=V('A3');"), timeout=60000),
    step("①-2 ⓐ 격자 표지 - A2 칸(td)만 class far(A3 · A1 아님 · 격자에 하나) · 왼쪽 위 주황 삼각형(.cv::before border-top #F59E0B · left 0 · top 0) · 풍선말(title) '" + FAR_KO + "' · 칸 글 6000250 · 저장 대기 없음", ST_FAR, timeout=30000),
    nav("b", True, en=True),
    step("①-2 ⓖ 영어 화면(?lang=en) - A2 td.far 풍선말 '" + FAR_EN + "'(i18n/en.js) · 저장 대기 없음 → 표시 언어 되돌림", ST_FAR_EN, timeout=30000),
    nav("b", True),
    step("①-2 ⓓ 띠 [제한 없이 다시 가져오기] → 200(409 면 결함 - 열기만 했는데 거절 · 해시에서 farRef 를 뺀다)", click_go("b"), timeout=240000, wait=1500),
    step(f"①-2 ⓔ 다시 읽은 시트 - stats 6000 × 250 · 칸 {len(CELLS_B)} · 한도 밖 칸 · A2 = 6000250(IP6000 을 다시 계산) · A3 6000251 · 표지 farRef 없음(화면 · 서버) · td.far 없음",
         verify_re("b", ST_B_FULL, "&&V('A2')===6000250&&V('A3')===6000251&&FARS(SH().cells).length===0&&FARS(d.sheets[0].cells).length===0&&qa('#grid td.far').length===0"), timeout=60000),
    nav("e", True),
    step("①-2 ⓒ 같은 잘린 파일(e) - A2 표지 · A2 6000250 · A3(=A2+1) 6000251 / 빈 칸 B2 에 새 수식 =A2+1 → 6000251(가져온 값을 씀 · B2 는 표지 없음) · A2 표지 그대로 → 저장 → 서버 A2 farRef · B2 6000251", S_E1, timeout=60000),
    step("①-2 ⓕ XLSX 내보내기(POST /api/export/<id> → /out/<id>.xlsx) - xl/worksheets/sheet1.xml 에 A2 <f>IP6000</f><v>6000250</v> · A3 · B2 <f>A2+1</f><v>6000251</v> · farRef 글 없음 · 문서 그대로", S_EX, timeout=150000),
    step("①-2 ⓗ 표지 칸 A2 편집을 열고(같은 글) 확정 없이 나감(초점 잃음 · endEdit 확정 아님 - 수식 편집 중 다른 칸 누르기는 참조 넣기라 뺐다) → 표지 · 값 유지(farRef 그대로 · td.far · A2 6000250 · A3 6000251 - 607abc8 Enter · Tab 확정 때만 푼다)", S_KEEP, timeout=60000),
    step("①-2 ⓘ 입력줄(#fxIn)에서 같은 글 =IP6000 Enter → 표지 풀림 · 다시 계산 A2 0 · A3 1 → Ctrl+Z 한 번 = 표지 · 값 돌아옴(실행 취소 한 단계)", S_FXB, timeout=60000),
    step("①-2 ⓑ A2 를 직접 고침(칸 편집기에서 같은 글 =IP6000 다시 입력 → Enter 확정 - 607abc8 같은 글이어도 Enter · Tab 이면 표지를 푼다) → farRef 없음 · td.far · 풍선말 없음 · 다시 계산 A2 0 · A3 1 · B2 1 → 저장 → 서버도 표지 없음", S_E2, timeout=60000),
]

# ---------------------------------------------------------------- P2 - ③ 시트 띠 · ② 새 문서 창
S3A = sheet_js("c", r"""const r={}; tap();
await until(()=>q('#importNotice'),6000); const el=q('#importNotice'), gw=q('#gridWrap'); if(!el) return '띠 없음';
const n=R(el), g=R(gw), go=el.querySelector('#importNoticeGo'), cl=el.querySelector('#importNoticeClose'), m=el.querySelector('#importNoticeMsg');
r.prev=el.previousElementSibling&&el.previousElementSibling.id; r.vis=n.width>200&&n.height>10; r.above=n.bottom<=g.top+1; r.role=el.getAttribute('role');
r.inBox=[go,cl,m].every(e=>{ const b=R(e); return b.left>=n.left-0.5&&b.right<=n.right+0.5&&b.top>=n.top-0.5&&b.bottom<=n.bottom+0.5; });
r.oneRow=Math.abs(R(go).top-R(cl).top)<3&&Math.abs((R(m).top+R(m).bottom)/2-(R(go).top+R(go).bottom)/2)<6; r.noOv=el.scrollWidth<=el.clientWidth+1;
r.order=R(m).right<=R(go).left+0.5&&R(go).right<=R(cl).left+0.5; r.gwIn=g.bottom<=innerHeight+1&&g.height>100; r.cl=cl.title;
return (r.prev==='engNotice'&&r.vis&&r.above&&r.role==='status'&&r.inBox&&r.oneRow&&r.noOv&&r.order&&r.gwIn&&r.cl==='닫기')||J(r);""")

S3B = sheet_js("c", sub(r"""const K='inl_re_'+ID, K3='inl_3b'; let p1=SJ(K3);
if(p1){ const rec=SJ(K); if(rec&&rec.st===200&&rec.j&&rec.j.reimported===true) return true; return '다시 가져오기(예) 실패 '+J(rec)+' · '+J(p1); }
const r={}; tap(); const n0=window.__X.length; const reN=()=>window.__X.slice(n0).filter(x=>x.act==='reimport');
await sel('B1'); X.startEdit('enter','77'); await w(60); KD(ED(),'Enter'); await w(10);
r.dirtyAtClick=!!(S.dirty||S.edit); q('#importNoticeGo').click(); await w(250); r.t1=TOAST(); r.sentDirty=reN().length;
r.saved=await saved(); r.srvB1=CV0(((await srv(ID)).j.sheets[0].cells||{}).B1);
const hl=await (await fetch('/api/history/'+encodeURIComponent(ID),{cache:'no-store'})).json(); r.h0=Array.isArray(hl)?hl.length:-1;
const DLG=()=>{ const b=q('.nx-dlg-back'); if(!b) return null; const ok=b.querySelector('[data-nx="ok"]'), ca=b.querySelector('[data-nx="cancel"]'); return {t:(b.querySelector('h3')||{}).textContent, x:(b.querySelector('.nx-dlg-text')||{}).textContent, ok:ok&&ok.textContent, ca:ca&&ca.textContent}; };
q('#importNoticeGo').click(); await until(()=>q('.nx-dlg-back'),30000); r.dlg=DLG();
const rec=SJ(K)||{}; r.st=rec.st; r.code=rec.j&&rec.j.code; r.err=rec.j&&rec.j.error; r.n1=reN().length; r.msg1=(q('#importNoticeMsg')||{}).textContent;
const go=()=>q('#importNoticeGo'); r.go1=!!go()&&[go().hidden,go().disabled];
if(r.dlg) q('.nx-dlg-back [data-nx="cancel"]').click(); await w(700);
r.gone=!q('.nx-dlg-back'); r.n2=reN().length; r.msg2=(q('#importNoticeMsg')||{}).textContent; r.go2=!!go()&&[go().hidden,go().disabled]; r.cut=S.importCut; r.ss=SS('nexaImportCut')===ID; r.b1=V('B1'); r.srvB1b=CV0(((await srv(ID)).j.sheets[0].cells||{}).B1);
const ok1=(!r.dirtyAtClick||(r.t1===__DT__&&r.sentDirty===0))&&r.saved&&r.srvB1===77&&r.h0>=0&&!!r.dlg&&r.dlg.t==='제한 없이 다시 가져오기'&&r.dlg.x===__ASK__&&r.dlg.ok==='다시 가져오기'&&r.dlg.ca==='취소'
 &&r.st===409&&r.code==='changed'&&r.err===__RC__&&r.n1===1&&r.msg1===__NOTICE__&&J(r.go1)===J([false,false])
 &&r.gone&&r.n2===1&&r.msg2===__NOTICE__&&J(r.go2)===J([false,false])&&r.cut===true&&r.ss&&r.b1===77&&r.srvB1b===77;
if(!ok1) return '아니오 단계까지 어긋남 '+J(r);
SSset(K3,r); SSdel(K); go().click(); await until(()=>q('.nx-dlg-back'),30000); r.dlg2=DLG(); if(!r.dlg2) return '두 번째 확인 창 없음 '+J(r);
r.ask2=reN().slice(-1).map(x=>[x.st,x.j&&x.j.code,!!x.body.force]); if(J(r.ask2)!==J([[409,'changed',false]])) return '두 번째 누름이 먼저 보통 요청(409 changed)을 보내지 않음 '+J(r);
SSdel(K); q('.nx-dlg-back [data-nx="ok"]').click(); await until(()=>SJ(K)||/못했습니다/.test((q('#importNoticeMsg')||{}).textContent||''),180000);
const rec2=SJ(K); r.force=reN().slice(-1).map(x=>x.body.force); if(rec2&&rec2.st===200){ SSset(K3,r); await w(8000); }
if(rec2&&rec2.st===200&&rec2.j&&rec2.j.reimported===true) return true;
return '다시 가져오기(예) 실패 '+J(rec2)+' · '+J(r);""", DT=DIRTY_TOAST, ASK=REIMPORT_ASK, RC=R_CHG, NOTICE=NOTICE))

S3V = sheet_js("c", sub(r"""const rec=SJ('inl_re_'+ID), p1=SJ('inl_3b'); if(!(rec&&rec.st===200)||!p1) return '앞 단계(다시 가져오기 예)가 실패해 건너뜀 '+J(rec);
const r={fresh:!window.__inlTap, force:p1.force}; await w(500); const j=rec.j||{};
r.res={cut:j.cut,noLimit:j.noLimit,re:j.reimported,tabs:JK((j.stats&&j.stats.tabs)||[])===JK([__ST__])};
r.vals=[V('B1'),V(__FAR__)]; r.notice=!!q('#importNotice'); r.cut=!!S.importCut; r.ss=SS('nexaImportCut'); r.dirty=!!S.dirty;
const hl=await (await fetch('/api/history/'+encodeURIComponent(ID),{cache:'no-store'})).json(); r.h=[p1.h0,hl.length];
let hit=null; for(const h of hl.slice(0,4)){ const d=await (await fetch('/api/history/'+encodeURIComponent(ID)+'?f='+encodeURIComponent(h.file),{cache:'no-store'})).json(); if(CV0(((d.sheets||[{}])[0].cells||{}).B1)===77){ hit=h; break; } }
r.hit=hit&&{kind:hit.kind,file:hit.file};
document.body.classList.remove('noside'); NexaSheetSide.showTab('hist'); await until(()=>q('#sp-hist .hist'),8000); await w(300);
const row=hit&&[...qa('#sp-hist .hist')].find(x=>x.querySelector('[data-hf="'+hit.file+'"]')); r.row=row?[(row.querySelector('.k')||{}).textContent,(row.querySelector('[data-hf]')||{}).textContent]:null;
NexaSheetSide.showTab('props'); await w(200);
return (r.fresh&&r.res.cut===false&&r.res.noLimit===true&&r.res.re===true&&r.res.tabs&&J(r.vals)===J([1,6000250])&&!r.notice&&!r.cut&&r.ss===null&&!r.dirty
 &&r.h[1]>r.h[0]&&!!r.hit&&r.hit.kind==='save'&&J(r.row)===J(['저장 전','되돌리기']))||J(r);""", ST=ST_A_FULL, FAR=FAR))

S3C = sheet_js("c", r"""const r={}; const el=q('#importNotice'), gw=q('#gridWrap'); if(!el) return '띠 없음';
const nh=R(el).height+parseFloat(getComputedStyle(el).marginTop||'0')+parseFloat(getComputedStyle(el).marginBottom||'0'), h0=R(gw).height, t0=R(gw).top, c0=gw.clientHeight, cut0=S.importCut;
el.querySelector('#importNoticeClose').click(); await w(500);
const g=R(gw); r.gone=!q('#importNotice'); r.nh=Math.round(nh); r.grew=Math.round(g.height-h0); r.up=Math.round(t0-g.top); r.bottom=g.bottom<=innerHeight+1; r.ch=gw.clientHeight-c0>=Math.floor(nh-3);
r.cut=[cut0,S.importCut]; r.dirty=!!S.dirty;
return (r.gone&&Math.abs(r.grew-r.nh)<=3&&Math.abs(r.up-r.nh)<=3&&r.bottom&&r.ch&&r.cut[0]===true&&r.cut[1]===true&&!r.dirty)||J(r);""")


ND = r"""if(!window.NexaNewDoc) return 'NexaNewDoc 없음';
const openND=async()=>{ window.__ndP=NexaNewDoc.open({api:X.api,kind:'sheet'}); await until(()=>q('.nd-back #ndNoLimit'),10000); return q('.nd-back'); };
const closeND=async()=>{ const b=q('#ndCancel'); if(b) b.click(); return await Promise.race([window.__ndP,w(3000).then(()=>'안 닫힘')]); };
const pickND=async(tag,cells)=>{ const f=new File([XLSX(cells)],'inl-'+tag+'-'+Date.now()+'.xlsx',{type:'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'});
  const dt=new DataTransfer(); dt.items.add(f); const inp=q('#ndFile'); inp.files=dt.files; inp.dispatchEvent(new Event('change',{bubbles:true}));
  await until(()=>q('#ndReimport')||/가져오지 못했습니다/.test(q('#ndErr').textContent)||q('#ndOk').textContent==='열기',60000);
  const im=window.__X.filter(x=>x.act==='import').pop(); const id=im&&im.j&&im.j.id; if(id) SSset('inl_'+tag,id); return {id,im}; };
const watchErr=()=>{ const log=[]; const mo=new MutationObserver(()=>{ const t=q('#ndErr'); if(t) log.push(t.textContent); }); mo.observe(q('#ndErr'),{childList:true,characterData:true,subtree:true}); return {log,stop:()=>mo.disconnect()}; };
"""

S4A = sheet_js("c", ND + sub(r"""const r={}; tap(); localStorage.removeItem('nexa-import-nolimit');
await openND(); r.c0=q('#ndNoLimit').checked; r.lbl=q('.nd-nolimit span').textContent; r.hint=q('.nd-nolimit-hint').textContent;
q('#ndNoLimit').click(); await w(150); r.ls1=localStorage.getItem('nexa-import-nolimit'); r.close1=await closeND();
await openND(); r.c1=q('#ndNoLimit').checked; r.close2=await closeND();
if(window.NexaSheetNew){ const p=NexaSheetNew.open(); await until(()=>q('#snNoLimit'),10000); r.sn1=q('#snNoLimit').checked; q('#snNoLimit').click(); await w(150); r.ls2=localStorage.getItem('nexa-import-nolimit');
  q('#snCancel').click(); r.snClose=await Promise.race([p,w(3000).then(()=>'안 닫힘')]); } else r.sn1='NexaSheetNew 없음';
await openND(); r.c2=q('#ndNoLimit').checked; r.close3=await closeND(); r.left=!!q('.nd-back')||!!q('.nx-sn');
return (r.c0===false&&r.lbl===__LBL__&&r.hint===__HINT__&&r.ls1==='1'&&r.close1===null&&r.c1===true&&r.close2===null&&r.sn1===true&&r.ls2==='0'&&r.snClose===null&&r.c2===false&&r.close3===null&&!r.left)||J(r);""",
                                   LBL=NL_LABEL, HINT=NL_HINT))

S4B = sheet_js("c", ND + sub(r"""const r={}; tap(); localStorage.setItem('nexa-import-nolimit','0'); SSdel('nexaImportCut');
await openND(); r.c=q('#ndNoLimit').checked; const W=watchErr(); const {id,im}=await pickND('n',CELLS_A); W.stop();
r.id=!!id; r.noLimitSent=im&&im.body.noLimit; r.prog=W.log.includes('가져오는 중…'); const e=q('#ndErr');
r.head=(e.querySelector('b')||{}).textContent; r.warn=e.textContent.includes('그대로 옮기지 못한 것:')&&e.textContent.includes(__W_CUT__); r.big=!!q('#ndBig');
const rb=q('#ndReimport'); r.rb=rb&&[rb.textContent,rb.hidden,rb.disabled,rb.title]; r.ok=[q('#ndOk').textContent,q('#ndOk').disabled]; r.ss=SS('nexaImportCut')===id;
r.res=im&&im.j&&{cut:im.j.cut,noLimit:im.j.noLimit,tabs:JK((im.j.stats||{}).tabs||[])===JK([__ST__])};
const ft=q('.nd-foot'), box=q('.nd-box'), bs=[...ft.querySelectorAll('button')], F=R(ft), B=R(box);
r.ids=bs.map(b=>b.id); r.oneRow=bs.every(b=>Math.abs(R(b).top-R(bs[0]).top)<2); r.fit=ft.scrollWidth<=ft.clientWidth+1&&bs.every(b=>R(b).left>=F.left-0.5&&R(b).right<=F.right+0.5);
r.noWrap=bs.every(b=>b.scrollWidth<=b.clientWidth+1&&Math.abs(R(b).height-R(bs[0]).height)<1.5); r.boxIn=B.left>=0&&B.right<=innerWidth&&B.top>=0&&B.bottom<=innerHeight;
r.gap=bs.slice(1).every((b,i)=>R(b).left>=R(bs[i]).right+4);
return (r.c===false&&r.id&&r.noLimitSent===undefined&&r.prog&&r.head==='가져왔습니다.'&&r.warn&&!r.big&&J(r.rb)===J(['제한 없이 다시 가져오기',false,false,'5,000행 · 200열을 넘는 칸까지 같은 문서로 다시 가져옵니다(가져온 뒤 고치지 않았을 때만)'])
 &&J(r.ok)===J(['열기',false])&&r.ss&&r.res&&r.res.cut===true&&r.res.noLimit===false&&r.res.tabs&&J(r.ids)===J(['ndCancel','ndReimport','ndOk'])&&r.oneRow&&r.fit&&r.noWrap&&r.boxIn&&r.gap)||J(r);""",
                                   W_CUT=W_CUT, ST=ST_A_CUT))

S4C = sheet_js("c", ND + sub(r"""const r={}; tap(); const ID2=SS('inl_n'); if(!q('#ndReimport')) return '앞 단계의 창(#ndReimport)이 없다';
const W=watchErr(); q('#ndReimport').click(); r.busy=[q('#ndReimport').disabled,q('#ndOk').disabled];
await until(()=>q('#ndReimport').hidden||q('#ndReErr'),180000); W.stop();
const rec=window.__X.filter(x=>x.act==='reimport').pop()||{}; r.req=rec.body&&JK({action:rec.body.action,id:rec.body.id,noLimit:rec.body.noLimit})===JK({action:'reimport',id:ID2,noLimit:true}); r.st=rec.st;
r.prog=W.log.includes(__PROG__); r.reErr=q('#ndReErr')&&q('#ndReErr').textContent; r.big=q('#ndBig')&&q('#ndBig').textContent; const e=q('#ndErr');
r.head=(e.querySelector('b')||{}).textContent; r.noWarn=!e.textContent.includes('그대로 옮기지 못한 것'); r.hidden=q('#ndReimport').hidden; r.ss=SS('nexaImportCut'); r.ok=[q('#ndOk').textContent,q('#ndOk').disabled];
const d=(await srv(ID2)).j||{}; r.far=CV0(((d.sheets||[{}])[0].cells||{})[__FAR__]);
const v=await closeND(); r.close=v&&v.id===ID2; r.left=!!q('.nd-back');
return (r.busy[0]&&r.busy[1]&&r.req&&r.st===200&&r.prog&&!r.reErr&&r.big===__BIG__&&r.head==='가져왔습니다.'&&r.noWarn&&r.hidden&&r.ss===null&&J(r.ok)===J(['열기',false])&&r.far===6000250&&r.close&&!r.left)||J(r);""",
                                   PROG=PROG, BIG=BIG_A, FAR=FAR))

S4D = sheet_js("c", ND + sub(r"""const r={}; tap(); localStorage.setItem('nexa-import-nolimit','0');
await openND(); const {id}=await pickND('n2',CELLS_A); if(!id) return '가져오지 못함 '+q('#ndErr').textContent;
const d=(await srv(id)).j; d.sheets[0].cells.B1=99; r.put=await putDoc(id,d);
const DLG=()=>{ const b=q('.nx-dlg-back'); if(!b) return null; return {t:(b.querySelector('h3')||{}).textContent, x:(b.querySelector('.nx-dlg-text')||{}).textContent, ok:(b.querySelector('[data-nx="ok"]')||{}).textContent}; };
const reN=()=>window.__X.filter(x=>x.act==='reimport'&&x.body.id===id);
q('#ndReimport').click(); await until(()=>q('.nx-dlg-back')||q('#ndReErr'),30000); r.dlg=DLG();
const rec=reN().pop()||{}; r.st=rec.st; r.code=rec.j&&rec.j.code; r.err=rec.j&&rec.j.error;
if(r.dlg) q('.nx-dlg-back [data-nx="cancel"]').click(); await w(600);
r.gone=!q('.nx-dlg-back'); r.n1=reN().length; r.reErr=!!q('#ndReErr'); r.keep=q('#ndErr').textContent.includes('그대로 옮기지 못한 것:'); const rb=q('#ndReimport'); r.rb=[rb.hidden,rb.disabled]; r.ok=q('#ndOk').disabled;
r.ss=SS('nexaImportCut')===id; r.b1=CV0(((await srv(id)).j.sheets[0].cells||{}).B1);
const ok1=r.put===200&&!!r.dlg&&r.dlg.t==='제한 없이 다시 가져오기'&&r.dlg.x===__ASK__&&r.dlg.ok==='다시 가져오기'&&r.st===409&&r.code==='changed'&&r.err===__RC__
 &&r.gone&&r.n1===1&&!r.reErr&&r.keep&&J(r.rb)===J([false,false])&&r.ok===false&&r.ss&&r.b1===99;
if(ok1){ q('#ndReimport').click(); await until(()=>q('.nx-dlg-back'),30000); r.dlg2=!!DLG(); if(r.dlg2) q('.nx-dlg-back [data-nx="ok"]').click();
  await until(()=>q('#ndReimport').hidden||q('#ndReErr'),180000); const L=reN(), last=L[L.length-1]||{}, mid=L[L.length-2]||{}; r.n2=L.length; r.mid=[mid.st,mid.j&&mid.j.code,!!(mid.body&&mid.body.force)]; r.force=last.body&&last.body.force; r.st2=last.st;
  r.hidden=q('#ndReimport').hidden; r.reErr2=q('#ndReErr')&&q('#ndReErr').textContent; r.big=!!q('#ndBig'); r.ss2=SS('nexaImportCut');
  const c=((await srv(id)).j.sheets[0].cells||{}); r.srv=[CV0(c.B1),CV0(c[__FAR__])]; }
const v=await closeND(); r.close=v&&v.id===id; SSdel('nexaImportCut'); localStorage.removeItem('nexa-import-nolimit');
return (ok1&&r.dlg2&&r.n2===3&&J(r.mid)===J([409,'changed',false])&&r.force===true&&r.st2===200&&r.hidden&&!r.reErr2&&r.big&&r.ss2===null&&J(r.srv)===J([1,6000250])&&r.close)||J(r);""", ASK=REIMPORT_ASK, RC=R_CHG, FAR=FAR))

P2 = [
    nav("c", True),
    step("③ 띠 자리 - #engNotice 바로 뒤 · role status · 격자(#gridWrap) 위 · 글 · [제한 없이 다시 가져오기] · ✕(닫기) 가 띠 안 한 줄(글 → 단추 → ✕ 차례 · 넘침 없음) · 격자 아래 끝이 창 안", S3A),
    step("③ 띠 ✕ → 띠 없어짐 · 격자 높이가 띠 높이(바깥 여백 포함)만큼 커지고 위로 올라감 · 아래 끝은 창 안 · 저장 대기 없음 · S.importCut 그대로(참 - 닫기만)", S3C),
    nav("c", True),
    step("③ B1 에 77 입력 → 저장 대기 중 띠 단추 = 알림 '고친 것이 있어 다시 가져오지 않습니다 - …'(요청 안 보냄) / 저장 뒤 다시 누름 → 409 code changed → 확인 창(NexaDialog '제한 없이 다시 가져오기' · '가져온 뒤 문서가 바뀌었습니다 … 계속할까요?' · [취소] [다시 가져오기]) · 띠 글 그대로 · 단추 남음 → 취소 = 요청 더 없음 · B1 77 · S.importCut 참 / 다시 눌러 [다시 가져오기] → force:true 200 → 다시 읽기", S3B, timeout=240000, wait=1500),
    step("③ 다시 읽은 시트 - 응답 cut false · noLimit · stats 6000 × 250 · B1 = 1(엑셀 값 - 고친 77 은 사라짐) · IP6000 6000250 · 띠 없음 · nexaImportCut 지움 / 기록(/api/history) 이 늘고 최근 판 하나가 B1 77(저장 전 백업) · 기록 탭(#sp-hist)에 그 줄 '저장 전' · [되돌리기]", S3V, timeout=60000),
    step("② 새 문서 창(NexaNewDoc.open kind sheet) - '큰 파일도 전부 가져오기' 체크 · 안내 글 / 기억 값 없음 = 꺼짐 → 켜면 localStorage nexa-import-nolimit 1 → 다시 열면 켜짐 → '자세히' 창(NexaSheetNew) #snNoLimit 도 켜짐(같은 키) · 끄면 0 → 새 문서 창도 꺼짐", S4A, timeout=60000),
    step("② 새 문서 창에서 XLSX 고르기(체크 끔 · noLimit 안 보냄) → '가져오는 중…' → '가져왔습니다. 그대로 옮기지 못한 것:' + 잘림 경고 · #ndBig 없음 · [제한 없이 다시 가져오기](보임 · 풍선말) · [열기] · nexaImportCut = 그 id / .nd-foot 단추 셋 [취소 · 다시 가져오기 · 열기] 한 줄 · 넘침 · 줄바꿈 없음 · 창이 화면 안", S4B, timeout=90000),
    step("② [제한 없이 다시 가져오기] → 누르는 동안 단추 · 열기 잠금 · '다시 가져오는 중… 큰 파일은 몇 분 걸릴 수 있습니다' → reimport {id, noLimit:true} 200 → '가져왔습니다.' + #ndBig '칸 8개 · 6,000행 × 250열 - 큰 문서라 느릴 수 있습니다' · 경고 없음 · 단추 숨김 · nexaImportCut 지움 · 서버 IP6000 · 취소 = 만든 문서로 닫힘", S4C, timeout=240000),
    step("② 새 문서 창에서 (잘린) 가져오기 뒤 서버에서 고침(PUT B1 99) → [제한 없이 다시 가져오기] → 409 code changed → 확인 창 → 취소 = #ndReErr 없음 · 앞 경고 남음 · 단추 남음(잠금 풀림) · B1 99 / 다시 누름(보통 요청 409 changed → 확인 창) [다시 가져오기] → force:true 200 · 단추 숨김 · #ndBig · nexaImportCut 지움 · 서버 B1 1 · IP6000 6000250", S4D, timeout=240000),
]


# ---------------------------------------------------------------- P3 - ④ 전체 가져오기
S5A = sheet_js("f", sub(r"""const r={}; await w(300);
r.notice=!!q('#importNotice'); r.cut=!!S.importCut; r.G=[X.G.rows>=6000,X.G.cols>=250]; r.vals=[V('A1'),V('C1'),V(__IN_R__),V(__IN_C__),V(__OUT_R__),V(__OUT_C__),V(__FAR__)]; r.n=Object.keys(SH().cells).length;
const gw=q('#gridWrap'); await sel(__FAR__); await w(800); await until(()=>q('#grid td[data-r="'+__RC__[0]+'"][data-c="'+__RC__[1]+'"]'),5000);
const td=q('#grid td[data-r="'+__RC__[0]+'"][data-c="'+__RC__[1]+'"]'); r.td=!!td; r.cv=td&&((td.querySelector('.cv')||td).textContent); r.cur=[S.cur.r,S.cur.c]; r.scroll=[gw.scrollTop>1000,gw.scrollLeft>1000];
if(td){ const a=R(td), g=R(gw); r.inView=a.bottom>g.top&&a.top<g.bottom&&a.right>g.left&&a.left<g.right; }
r.dirty=!!S.dirty;
return (!r.notice&&!r.cut&&J(r.G)===J([true,true])&&J(r.vals)===J(['머리',2,'끝행','끝열','넘은행','넘은열',6000250])&&r.n===8&&r.td&&r.cv==='6000250'&&J(r.cur)===J(__RC__)&&J(r.scroll)===J([true,true])&&r.inView&&!r.dirty)||J(r);""",
                        IN_R=IN_R, IN_C=IN_C, OUT_R=OUT_R, OUT_C=OUT_C, FAR=FAR, RC=FAR_RC))

S5B = sheet_js("f", sub(r"""const r={}; await put(__OUT_R__,'한도 밖 고침'); r.v2=V(__OUT_R__); await put(__FAR__,'먼 칸 고침'); r.v=V(__FAR__); await w(300); r.saved=await saved();
const d=(await srv(ID)).j||{}, c=(d.sheets&&d.sheets[0].cells)||{}; r.srv=[CV0(c[__FAR__]),CV0(c[__OUT_R__]),CV0(c[__OUT_C__])]; r.n=Object.keys(c).length;
r.disp=(q('#grid td[data-r="'+__RC__[0]+'"][data-c="'+__RC__[1]+'"] .cv')||{}).textContent;
return (r.v==='먼 칸 고침'&&r.v2==='한도 밖 고침'&&r.saved&&J(r.srv)===J(['먼 칸 고침','한도 밖 고침','넘은열'])&&r.n===8&&r.disp==='먼 칸 고침')||J(r);""",
                        FAR=FAR, OUT_R=OUT_R, OUT_C=OUT_C, RC=FAR_RC))

P3 = [
    nav("f", False),
    step("④ 전체로 가져온 시트(f) - 띠 없음 · 격자 6000행 · 250열 이상 · A1 · C1(=B1*2 → 2) · A5000 · GR1 · 한도 밖 A5001 · GS1 · IP6000 = 6000250 · 칸 8 / IP6000 고르면 그 칸까지 스크롤(세로 · 가로) · 칸 글 '6000250' · 저장 대기 없음", S5A, timeout=60000),
    step("④ 먼 칸 고치기 - IP6000 '먼 칸 고침' · A5001 '한도 밖 고침' → 저장 → 서버 칸 같음 · GS1 그대로 · 칸 수 8 · 화면 글", S5B, timeout=60000),
]

# ---------------------------------------------------------------- P4 - ⑤ 경로 검사 · ⑥ 시간 · ⑦ 정리
S6 = LIB + sub(r"""const r={bad:[]}; const A=SJ('inl_doc_a'); if(!A||!A.source) return '앞 단계 문서 a 의 source 없음'; const src=A.source;
const mk=(id,source,kind)=>({id,title:'경로 시험',kind:kind||'sheet',version:'0.1',slides:[],sheets:[{id:'t01',name:'S',cells:{A1:1}}],source});
const re=async(id)=>{ const x=await post('/api/decks',{action:'reimport',id,noLimit:true}); return [x.st,x.j&&x.j.error]; };
const cases=[['zinl_p1','../'+src],['zinl_p2','..'],['zinl_p3','x/'+src],['zinl_p4','x\\'+src],['zinl_p5','..\\'+src],['zinl_p6','C:'+src],['zinl_p7','.'],['zinl_p8',''],['zinl_p9','../../decks/'+SS('inl_a')+'.json']];
for(const [id,s] of cases){ const p=await putDoc(id,mk(id,s)); const g=(await srv(id)).j||{}; const got=await re(id); const ok=p===200&&g.source===s&&got[0]===409&&got[1]===__R_SRC__; if(!ok) r.bad.push({id,s,p,src:g.source,got}); }
{ const p=await putDoc('zinl_pa',mk('zinl_pa',src)); const got=await re('zinl_pa'); if(!(p===200&&got[0]===409&&got[1]===__R_MARK__)) r.bad.push({id:'zinl_pa',p,got}); }
{ const p=await putDoc('zinl_pb',mk('zinl_pb',src,'deck')); const got=await re('zinl_pb'); if(!(p===200&&got[0]===409&&got[1]===__R_KIND__)) r.bad.push({id:'zinl_pb',p,got}); }
for(const id of ['../'+SS('inl_a'),'a/b','a\\b','zinl_none',''])  { const got=await re(id); if(!(got[0]===400&&got[1]===__R_ID__)) r.bad.push({id,got}); }
const a2=(await srv(SS('inl_a'))).j||{}; r.aSame=a2.source===src;
return (!r.bad.length&&r.aSame)||J(r);""", R_SRC=R_SRC, R_MARK=R_MARK, R_KIND=R_KIND, R_ID=R_ID)

S7 = LIB + r"""const cells={}; for(let r=1;r<=6000;r++) for(let c=0;c<4;c++) cells[String.fromCharCode(65+c)+r]=r*10+c; cells.GS1='넘은열';
const t0=performance.now(); const a=await imp('t1',cells,false); const t1=performance.now(); const id=a.j&&a.j.id; if(!id) throw new Error('가져오기 실패 '+a.st+' '+J(a.j));
const b=await post('/api/decks',{action:'reimport',id,noLimit:true}); const t2=performance.now(); if(b.st!==200) throw new Error('다시 가져오기 실패 '+b.st+' '+J(b.j));
const ta=((a.j.stats||{}).tabs||[{}])[0], tb=((b.j.stats||{}).tabs||[{}])[0];
const del=await post('/api/decks',{action:'delete',id});
return '시간(판정 없음) 기본 가져오기 '+Math.round(t1-t0)+'ms(칸 '+ta.cells+' · '+ta.rows+'×'+ta.cols+' · 버림 '+ta.dropped+') · 다시 가져오기(전체) '+Math.round(t2-t1)+'ms(칸 '+tb.cells+' · '+tb.rows+'×'+tb.cols+') · 지움 '+del.st;"""

S8 = LIB + LANG_BACK + "\n" + sub(r"""const r={}, del=async(id)=>{ const x=await post('/api/decks',{action:'delete',id}); return x.st===200||(x.st===400&&/없는/.test((x.j&&x.j.error)||'')); };
for(const k of __KEYS__){ const id=SS(k); r[k]=id?await del(id):true; }
for(const id of __PIDS__) r[id]=await del(id);
const lst=await (await fetch('/api/decks',{cache:'no-store'})).text(); r.left=[...__KEYS__.map(k=>SS(k)).filter(Boolean),...__PIDS__].filter(id=>lst.includes('"'+id+'"'));
for(const k of Object.keys(sessionStorage)) if(/^inl_/.test(k)) SSdel(k); SSdel('nexaImportCut'); SSdel('nexaImportWarn'); localStorage.removeItem('nexa-import-nolimit');
return (Object.entries(r).filter(([k])=>k!=='left').every(([,v])=>v===true)&&!r.left.length)||J(r);""", KEYS=KEYS, PIDS=PIDS)

P4 = [
    step("⑤ reimport 경로 검사(fetch) - 시트 문서 source 에 '../<원본>' · '..' · 'x/<원본>' · 'x\\<원본>' · '..\\<원본>' · 'C:<원본>' · '.' · '' · '../../decks/<id>.json' → 모두 409 '가져온 원본이 작업 공간 out/import 에 없다(…)' / 남의 원본(a 의 source) → 409 '이 문서를 가져온 기록이 없다' / 슬라이드 문서 → 409 '시트 문서가 아니다' / id '../<id>' · 'a/b' · 'a\\b' · 없는 id · 빈 id → 400 '없는 문서' · a 는 그대로", S6, timeout=60000),
    step("⑥ (덤 · 판정 없음) 촘촘한 6000행 × 4열 + GS1 - 기본 가져오기 · 전체 다시 가져오기 걸린 시간 · 크기 → 바로 지움", S7, timeout=180000, dump=True),
    step("⑦ 정리 - 표시 언어 되돌림(inl_lang 이 남았으면) · 가져온 문서 a b c e f g n n2(t1 은 ⑥ 에서) · 경로 시험 문서 zinl_p* 지우기(휴지통) · 덱 목록에 없음 · sessionStorage inl_* · nexaImportCut · localStorage nexa-import-nolimit 지움 (out/import 원본 · .import.json 은 지우는 API 가 없어 남는다)", S8, timeout=60000),
]

HOME = "/studio/#tbltest/1"
doc = {"base": "http://127.0.0.1:5667", "timeout": 1200, "ignoreErrors": "status of 409|status of 400", "pages": [
    {"url": HOME, "wait": 2500, "steps": P0},
    {"url": HOME, "wait": 2500, "steps": P1},
    {"url": HOME, "wait": 2500, "steps": P2},
    {"url": HOME, "wait": 2500, "steps": P3},
    {"url": HOME, "wait": 2500, "steps": P4},
]}
out.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
if "--lib" in sys.argv:
    Path(sys.argv[sys.argv.index("--lib") + 1]).write_text(LIB.split("const imp=")[0] + "module.exports={XLSX,CELLS_A,CELLS_B};\n", encoding="utf-8", newline="\n")
print("ok", out, sum(len(p["steps"]) for p in doc["pages"]))
