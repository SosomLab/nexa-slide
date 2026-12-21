# DOCX 충실도(개발 feat/page-docx-fidelity 2188fda - 114a722 가져오기 손실 막기 · 4bea477 스타일 · 1bdc5fe 문단 · 30c5d95 글자 · 4cca571 목록 · 2188fda 쪽 번호·머리말)
#   페이지 편집기 화면 시나리오 → studio/tests/scenarios/pagedocx_test.json
# ① [문단] 창(도구줄 data-act=para): 앞/뒤 간격 · 줄 간격 고정/최소 · 오른쪽 들여쓰기 · 첫 줄(글자) · 배분 · 다음 문단과 함께 · 줄 나눔 금지 → 문서 값 + blockCss + data-keep-*
# ② [글자] 창(data-act=chars): 물결 밑줄 + 밑줄 색(공용 색 창 표준 색 #c00000) · 두 줄 취소선 · 작은 대문자 · 자간 → runs · span style
# ③ [목록…] 창(data-act=listfmt): "(1)" + 시작 3 · 앞 목록에 이어 · 다단계 1.1.1 · Tab 단계 바꿈 → data-marker
# ④ 쪽 설정(data-act=setup): 번호 꼴 I · 시작 3 · n / N · 첫 쪽 다르게 · 홀짝 다르게 · {title} {date} {page} {pages} → 3쪽 문서의 .pg-hf[data-hf] 글
# ⑤ 위 문서 DOCX 내보내기(/api/export) → 다시 가져오기(/api/decks import) = 같은 값(기대값 = export_docx.build → import_docx.read 실측)
# ⑥ sdt · 필드 · 수식 · 숨김 글 · 기호 · smartTag 가 든 DOCX(아래 docx() 가 zip 으로 XML 직접 - python-docx 안 씀)를 새 덱 창(NexaNewDoc · 파일 입력)으로 가져오기 → 글이 남고 경고 문구(import_docx.LOST)
# ⑦ 옛 styleId(h1 · h2 - 이름이 '제목 N' 이 아닌) DOCX 가져오기 → 제목 1 · 2 로 읽힘(호환)
# ⑧ 정리 - zpagedocx 와 가져온 문서 지우기(휴지통) · /api/decks 목록 글에 없음
# 쪽 나눔 규칙(keepNext · keepLines)의 실제 쪽 넘김은 뺐다 - page_flow_check 98~101 이 덮는다(여기서는 data-keep-next/-lines 까지).
# 실행: clipx_run.py pagedocx_test   ·   생성: python mk_pagedocx.py [--out <json>]
import base64
import io
import json
import sys
import zipfile
from pathlib import Path

SC = Path(__file__).resolve().parents[4] / "studio" / "tests" / "scenarios"
DECK = "zpagedocx"
TITLE = "DOCX 충실도 시험"


# ---------------------------------------------------------------- 시험 문서
def P_(i, t, **kw):
    return {"id": i, "type": "p", "runs": [{"t": t}] if t else [], **kw}


NUM = {"kind": "number", "level": 0}
BLOCKS = [P_("b00", "넷째 제목", style="h4"), P_("b01", "첫 문단 - 배분 정렬과 고정 줄 간격"), P_("b02", "둘째 문단 - 최소 줄 간격"), P_("c01", "Alpha Beta Gamma Delta"),
          P_("l1", "목록 하나", list=NUM), P_("l2", "목록 둘", list=NUM), P_("x1", "끊는 문단"), P_("l3", "목록 셋", list=NUM), P_("l4", "목록 넷", list=NUM),
          P_("x2", "끊는 문단 둘"), P_("m1", "다단계 하나", list=NUM), P_("m2", "다단계 둘", list=NUM), P_("m3", "다단계 셋", list=NUM),
          {"id": "br1", "type": "break", "kind": "page"}, P_("p2", "둘째 쪽 글"), {"id": "br2", "type": "break", "kind": "page"}, P_("p3", "셋째 쪽 글")]

# ①~④ 를 마친 뒤 기대하는 문서(page.js 대화 상자 코드를 읽고 정한 값 - ⑤ 기대값 실측의 입력)
_after = {
    "b01": dict(align="distribute", right=10, before=12, after=6, lineExact=18, firstCh=2, keepNext=True),
    "b02": dict(lineMin=20, keepLines=True),
}
AFTER_BLOCKS = []
for _b in json.loads(json.dumps(BLOCKS)):
    _b.update(_after.get(_b["id"], {}))
    if _b["id"] == "c01":
        _b["runs"] = [{"t": "Alpha", "u": "wave", "uc": "#c00000"}, {"t": " "}, {"t": "Beta", "ds": True}, {"t": " "}, {"t": "Gamma", "caps": "small"}, {"t": " "}, {"t": "Delta", "sp": 2}]
    if _b["id"] in ("l1", "l2"):  # e955677 뒤: 편집기도 start 는 그 단계를 처음 세는 문단(l1)에만 저장(NexaPage.fixStarts)
        _b["list"] = {"kind": "number", "level": 0, "pat": "(%1)", **({"start": 3} if _b["id"] == "l1" else {})}
    if _b["id"] == "l3":
        _b["list"] = {"kind": "number", "level": 0, "pat": "(%1)", "cont": True}
    if _b["id"] == "l4":
        _b["list"] = {"kind": "number", "level": 0, "pat": "(%1)"}
    if _b["id"] in ("m1", "m2", "m3"):
        _b["list"] = {"kind": "number", "level": {"m1": 0, "m2": 1, "m3": 2}[_b["id"]], "multi": True}
    AFTER_BLOCKS.append(_b)
AFTER_PAGE = {"header": {"blocks": [{"id": "header-1", "type": "p", "runs": [{"t": "{title} · {page}/{pages}"}], "align": "right"}]}, "footer": {"blocks": []},
              "number": {"show": True, "pos": "footer-center", "fmt": "upperRoman", "start": 3, "total": True},
              "first": {"header": {"blocks": [{"id": "first-header-1", "type": "p", "runs": [{"t": "표지 {date}"}]}]}, "footer": {"blocks": []}},
              "even": {"header": {"blocks": [{"id": "even-header-1", "type": "p", "runs": [{"t": "짝 {page}"}]}]}, "footer": {"blocks": []}}}

# ---------------------------------------------------------------- ⑥ ⑦ 가져올 DOCX(zip 으로 XML 직접 · 날짜 고정 - 생성할 때마다 같은 바이트)
NS = ('xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
      'xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math"')
CT = ('<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
      '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/>'
      '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
      '<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/></Types>')
RELS = ('<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>')
DRELS = ('<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
         '<Relationship Id="rIdS" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/></Relationships>')


def docx(body, styles=""):
    bio = io.BytesIO()
    with zipfile.ZipFile(bio, "w", zipfile.ZIP_DEFLATED) as z:
        def put(name, s):
            z.writestr(zipfile.ZipInfo(name, date_time=(2026, 12, 21, 0, 0, 0)), s.encode("utf-8"), zipfile.ZIP_DEFLATED)
        put("[Content_Types].xml", CT)
        put("_rels/.rels", RELS)
        put("word/document.xml", f'<?xml version="1.0" encoding="UTF-8"?><w:document {NS}><w:body>{body}<w:sectPr><w:pgSz w:w="11906" w:h="16838"/>'
                                 '<w:pgMar w:top="1440" w:right="1440" w:bottom="1440" w:left="1440"/></w:sectPr></w:body></w:document>')
        put("word/_rels/document.xml.rels", DRELS)
        put("word/styles.xml", f'<?xml version="1.0" encoding="UTF-8"?><w:styles {NS}><w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/></w:style>{styles}</w:styles>')
    return bio.getvalue()


def run(t, rpr=""):
    return f'<w:r>{"<w:rPr>" + rpr + "</w:rPr>" if rpr else ""}<w:t xml:space="preserve">{t}</w:t></w:r>'


def para(inner, ppr=""):
    return f'<w:p>{"<w:pPr>" + ppr + "</w:pPr>" if ppr else ""}{inner}</w:p>'


def fld(instr, result):
    return (f'<w:r><w:fldChar w:fldCharType="begin"/></w:r><w:r><w:instrText xml:space="preserve"> {instr} </w:instrText></w:r>'
            f'<w:r><w:fldChar w:fldCharType="separate"/></w:r>{result}<w:r><w:fldChar w:fldCharType="end"/></w:r>')


DOCX6 = base64.b64encode(docx(
    '<w:sdt><w:sdtPr><w:alias w:val="표지"/></w:sdtPr><w:sdtContent>' + para(run("컨트롤 문단")) + '</w:sdtContent></w:sdt>'
    + para(run("앞 ") + '<w:sdt><w:sdtContent>' + run("안쪽") + '</w:sdtContent></w:sdt>' + run(" 뒤"))
    + para(run("날짜: ") + fld('DATE \\@ "yyyy-MM-dd"', run("2026-12-21")))
    + para(run("링크: ") + fld('HYPERLINK "https://example.com/a"', run("예제 링크")))
    + para(run("식: ") + '<m:oMath><m:r><m:t>x</m:t></m:r><m:sSup><m:e><m:r><m:t>y</m:t></m:r></m:e><m:sup><m:r><m:t>2</m:t></m:r></m:sup></m:sSup></m:oMath>')
    + para(run("보임") + run("숨김", "<w:vanish/>"))
    + para(run("기호 ") + '<w:r><w:sym w:font="Wingdings" w:char="F0FC"/></w:r><w:r><w:sym w:font="Webdings" w:char="0041"/></w:r>')
    + para('<w:smartTag w:uri="urn:x" w:element="place">' + run("서울") + '</w:smartTag><w:customXml w:element="x">' + run(" 시청") + '</w:customXml>'))).decode("ascii")

DOCX7 = base64.b64encode(docx(
    para(run("옛 제목 하나"), '<w:pStyle w:val="h1"/>') + para(run("옛 제목 둘"), '<w:pStyle w:val="h2"/>') + para(run("옛 본문")),
    styles='<w:style w:type="paragraph" w:styleId="h1"><w:name w:val="큰 머리"/><w:basedOn w:val="Normal"/><w:rPr><w:b/><w:sz w:val="36"/></w:rPr></w:style>'
           '<w:style w:type="paragraph" w:styleId="h2"><w:name w:val="작은 머리"/><w:basedOn w:val="Normal"/><w:rPr><w:b/><w:sz w:val="30"/></w:rPr></w:style>')).decode("ascii")

# ---------------------------------------------------------------- 기대값(실측 - export_docx.build → import_docx.read · import_docx.read(DOCX6/7) - 서버 · Word 없이)
#   실측 2026-12-21(c13912a 뒤): 가져올 때 번호 시작 값(start)은 그 단계를 처음 세는 문단(l1)에만 - 목록 가운데 문단(l2) · 앞 목록에 이어 쓴 문단(l3 · l4)에는 없다
#   (2188fda 때는 l3 · l4 에 start 3 이 붙었다). e955677(편집기 fixStarts) 뒤로는 화면 값도 l1 에만 start 3 - 화면 ③ 과 왕복 ⑤ 가 같다(재실측 2026-12-21 f4857d7 - EXP5~7 그대로).
#   두 번째 왕복(가져온 문서를 다시 내보내 다시 가져오기)도 첫 왕복과 같다(메모리 실측 - 시나리오에는 넣지 않음).
_LS = lambda **kw: {"kind": "number", "level": 0, **kw}  # noqa: E731
_PR = lambda t, **kw: {"t": t, **kw, "runs": ["t=" + t]}  # noqa: E731
EXP5 = {"kind": "page", "paras": [
    _PR("넷째 제목", style="h4"),
    _PR("첫 문단 - 배분 정렬과 고정 줄 간격", before=12, after=6, lineExact=18, right=10, firstCh=2, align="distribute", keepNext=True),
    _PR("둘째 문단 - 최소 줄 간격", lineMin=20, keepLines=True),
    {"t": "Alpha Beta Gamma Delta", "runs": ["t=Alpha&u=wave&uc=#c00000", "t= ", "ds=true&t=Beta", "t= ", "caps=small&t=Gamma", "t= ", "sp=2&t=Delta"]},
    _PR("목록 하나", list=_LS(pat="(%1)", start=3)), _PR("목록 둘", list=_LS(pat="(%1)")), _PR("끊는 문단"),
    _PR("목록 셋", list=_LS(pat="(%1)", cont=True)), _PR("목록 넷", list=_LS(pat="(%1)")), _PR("끊는 문단 둘"),
    _PR("다단계 하나", list=_LS(multi=True)), _PR("다단계 둘", list={"kind": "number", "level": 1, "multi": True}), _PR("다단계 셋", list={"kind": "number", "level": 2, "multi": True}),
    _PR("둘째 쪽 글"), _PR("셋째 쪽 글")],
    "breaks": 2, "num": {"show": True, "pos": "footer-center", "fmt": "upperRoman", "start": 3, "total": True},
    "h": '{"t":"{title} · {page}/{pages}","al":"right"}', "f": "", "fh": '{"t":"표지 {date}","al":""}', "ff": "", "fn": False, "eh": '{"t":"짝 {page}","al":""}', "ef": ""}
EXP6 = [_PR("컨트롤 문단"), _PR("앞 안쪽 뒤"), _PR("날짜: 2026-12-21"), {"t": "링크: 예제 링크", "runs": ["t=링크: ", "link=https://example.com/a&t=예제 링크"]},
        _PR("식: xy2"), _PR("보임"), _PR("기호 ✓A"), _PR("서울 시청")]
EXP6_WARN = ["숨김 글 1곳은 버렸다", "수식 1개는 글로 옮겼다(안의 글을 이은 한 줄 - 수식 모양은 옮기지 않음)", "기호 글꼴 문자 1개는 대응하는 유니코드를 몰라 코드 그대로 옮겼다"]
EXP7 = {"paras": [_PR("옛 제목 하나", style="h1"), _PR("옛 제목 둘", style="h2"), _PR("옛 본문")], "h1": True, "h2": True, "warn": []}

# ---------------------------------------------------------------- 공용 도우미
H = r"""const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s); const qa=(s)=>[...document.querySelectorAll(s)]; const J=(o)=>JSON.stringify(o);
const pick=(o,ks)=>{const r={}; for(const k of ks) if(o&&o[k]!==undefined) r[k]=o[k]; return r;};
const nr=(rs)=>(rs||[]).map(r=>Object.keys(r).sort().map(k=>k+'='+String(r[k])).join('&'));
const KEYS=['style','before','after','lineExact','lineMin','line','right','firstCh','first','indent','align','keepNext','keepLines'], LK=['kind','level','fmt','pat','start','multi','cont','restart','bullet'];
const txt=(b)=>(b.runs||[]).map(r=>r.t||'').join('');
const summ=(b)=>{const r={t:txt(b),...pick(b,KEYS)}; if(b.list) r.list=pick(b.list,LK); r.runs=nr(b.runs); return r;};
const post=async(body)=>{const r=await fetch('/api/decks',{method:'POST',headers:{'Content-Type':'application/json'},body:J(body)}); let j=null; try{j=await r.json();}catch(e){} return j||{st:r.status};};
const del=async(id)=>!!(await post({action:'delete',id})).ok;
const getDeck=async(id)=>await (await fetch('/api/deck/'+id,{cache:'no-store'})).json();
const b64d=(s)=>{const b=atob(s); const u=new Uint8Array(b.length); for(let i=0;i<b.length;i++) u[i]=b.charCodeAt(i); return u;};
const b64e=(buf)=>{const u=new Uint8Array(buf); let s=''; for(let i=0;i<u.length;i+=0x8000) s+=String.fromCharCode.apply(null,u.subarray(i,i+0x8000)); return btoa(s);};
const keepImp=(id)=>{const a=JSON.parse(sessionStorage.getItem('pdx_imp')||'[]'); a.push(id); sessionStorage.setItem('pdx_imp',J(a));};
const dropImp=(id)=>{const a=JSON.parse(sessionStorage.getItem('pdx_imp')||'[]').filter(x=>x!==id); sessionStorage.setItem('pdx_imp',J(a));};
"""
PG0 = H + r"""await until(()=>window.NexaPageEditor&&document.body.dataset.ready==='1'&&q('#ed [data-id="b01"]'),20000); await w(300);
const E=NexaPageEditor, S=E.S; const B=()=>S.deck.blocks; const blk=(id)=>B().find(b=>b.id===id); const el=(id)=>q('#ed [data-id="'+id+'"]');
const sel=async(id,a,id2,f)=>{E.ed.focus(); E.ed.select({id,off:a},{id:id2||id,off:f==null?a:f}); document.dispatchEvent(new Event('selectionchange')); await w(250);};
const dlg=()=>q('.dlg-back .dlg'); const dq=(s)=>q('.dlg-back '+s);
const tool=async(act)=>{const b=q('#tools [data-act="'+act+'"]'); if(!b) throw new Error('도구줄에 '+act+' 없음'); b.click(); if(!await until(()=>dlg(),3000)) throw new Error(act+' 창이 안 열림 · 알림 '+((q('#toast')||{}).textContent||'')); await w(150); return dlg().getAttribute('aria-label');};
const setv=(s,v)=>{const x=dq(s); if(!x) throw new Error('창에 '+s+' 없음'); if(x.type==='checkbox') x.checked=!!v; else x.value=String(v); x.dispatchEvent(new Event('input',{bubbles:true})); x.dispatchEvent(new Event('change',{bubbles:true}));};
const okDlg=async()=>{dq('.foot .btn.primary').click(); await w(500); const e=(dq('.err')||{}).textContent||''; if(dlg()) throw new Error('창이 안 닫힘: '+e); await w(300);};
const cancelDlg=async()=>{const b=dq('.foot .btn:not(.primary)'); if(b) b.click(); await w(300);};
const saved=async()=>{await until(()=>!S.dirty,10000); await w(300);};
const mk=(id)=>{const e=q('#ed > [data-id="'+id+'"]'); return e?e.dataset.marker:null;};
const span=(id,t)=>[...(el(id)||document).querySelectorAll('span')].find(s=>s.textContent===t&&!s.querySelector('span'))||null;
"""
BARE = H  # 편집기 준비를 기다리지 않는 단계(정리)

KEY = lambda key, code, vk, mods=0: [{"method": "Input.dispatchKeyEvent", "params": {"type": "rawKeyDown", "key": key, "code": code, "windowsVirtualKeyCode": vk, "nativeVirtualKeyCode": vk, "modifiers": mods}},  # noqa: E731
                                     {"method": "Input.dispatchKeyEvent", "params": {"type": "keyUp", "key": key, "code": code, "windowsVirtualKeyCode": vk, "nativeVirtualKeyCode": vk, "modifiers": mods}, "wait": 500}]
TAB = KEY("Tab", "Tab", 9)

MAKE = (r"""const put=async(id,d)=>(await fetch('/api/deck/'+id+'?force=1',{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)})).status;
const tp=await (await fetch('/api/deck/zzcmpage')).json(); delete tp.version;
const pg={...(tp.page||{}),header:{blocks:[]},footer:{blocks:[]},number:{show:false,pos:'footer-center'},first:null}; delete pg.even;
const d={...tp,id:'%s',title:%s,blocks:%s,objects:[],page:pg}; delete d.comments;
sessionStorage.removeItem('pdx_imp');
const st=await put('%s',d); return st===200||JSON.stringify({st});""" % (DECK, json.dumps(TITLE, ensure_ascii=False), json.dumps(BLOCKS, ensure_ascii=False), DECK))


def step(name, js, pre=None, cdp=None, dump=False, base=None):
    s = {"name": name}
    if pre:
        s["pre"] = (base or PG0) + pre
    if cdp:
        s["cdp"] = cdp
    s["js"] = (base or PG0) + js
    if dump:
        s["dump"] = True
    return s


# ① 문단
S1A = r"""await sel('b01',2); const lab=await tool('para');
setv('#paAlign','distribute'); setv('#paRight',10); setv('#paFirstK','first'); setv('#paFirstV',2); setv('#paFirstU','ch'); setv('#paBefore',12); setv('#paAfter',6); setv('#paLineK','exact'); setv('#paLineV',18); setv('#paKeepNext',true);
await okDlg(); const b=blk('b01'); const got=pick(b,KEYS); const e=el('b01'), s=e.style;
const css={mt:s.marginTop, mb:s.marginBottom, lh:s.lineHeight, pr:s.paddingRight, ti:s.textIndent, ta:s.textAlign, tal:s.textAlignLast, kn:e.dataset.keepNext||'', kl:e.dataset.keepLines||''};
const want={align:'distribute',before:12,after:6,lineExact:18,right:10,firstCh:2,keepNext:true};
const okM=J(pick(b,Object.keys(want)))===J(want)&&!('line' in b)&&!('lineMin' in b)&&!('first' in b)&&!('indent' in b)&&!('keepLines' in b);
return lab==='문단'&&okM&&css.mt==='12pt'&&css.mb==='6pt'&&css.lh==='18pt'&&css.pr==='10mm'&&css.ti==='2em'&&css.ta==='justify'&&css.tal==='justify'&&css.kn==='1'&&css.kl===''||J({lab,got,css});"""
S1B = r"""await sel('b02',1); await tool('para'); setv('#paLineK','min'); setv('#paLineV',20); setv('#paKeepLines',true); await okDlg();
const b=blk('b02'); const e=el('b02'), s=e.style; const r={m:pick(b,KEYS), lh:s.lineHeight, kl:e.dataset.keepLines||'', kn:e.dataset.keepNext||''};
return J(r.m)===J({lineMin:20,keepLines:true})&&/^max\(.*(20pt|26\.666\d*px)\)$/.test(r.lh)&&r.kl==='1'&&r.kn===''||J(r);"""
S1C = r"""await sel('b01',0); await tool('para'); const v=(s)=>{const x=dq(s); return x.type==='checkbox'?x.checked:x.value;};
const r={al:v('#paAlign'),rt:v('#paRight'),fk:v('#paFirstK'),fv:v('#paFirstV'),fu:v('#paFirstU'),bf:v('#paBefore'),af:v('#paAfter'),lk:v('#paLineK'),lv:v('#paLineV'),kn:v('#paKeepNext'),kl:v('#paKeepLines'),lf:v('#paLeft')};
await cancelDlg(); const closed=!dlg(); const same=J(pick(blk('b01'),KEYS));
return closed&&J(r)===J({al:'distribute',rt:'10',fk:'first',fv:'2',fu:'ch',bf:'12',af:'6',lk:'exact',lv:'18',kn:true,kl:false,lf:''})&&same===J({before:12,after:6,lineExact:18,right:10,firstCh:2,align:'distribute',keepNext:true})||J({r,closed,same});"""

# ② 글자
S2A = r"""const chars=async(a,f,fn)=>{await sel('c01',a,'c01',f); await tool('chars'); await fn(); await okDlg();};
await chars(0,5,async()=>{ setv('#chU','wave'); dq('#chUc').click(); const sw=await until(()=>q('.nx-color button[data-nc="#c00000"]'),3000); if(!sw) throw new Error('색 창 표준 색 #c00000 없음'); sw.click(); await w(300); });
await chars(6,10,async()=>{ setv('#chS','double'); });
await chars(11,16,async()=>{ setv('#chCaps','small'); });
await chars(17,22,async()=>{ setv('#chSp',2); });
const rs=nr(blk('c01').runs);
const want=['t=Alpha&u=wave&uc=#c00000','t= ','ds=true&t=Beta','t= ','caps=small&t=Gamma','t= ','sp=2&t=Delta'];
const sa=span('c01','Alpha'), sb=span('c01','Beta'), sg=span('c01','Gamma'), sd=span('c01','Delta');
const st=(s)=>s?{l:s.style.textDecorationLine||s.style.textDecoration, ds:s.style.textDecorationStyle, dc:s.style.textDecorationColor, fv:s.style.fontVariant, tt:s.style.textTransform, ls:s.style.letterSpacing}:null;
const css={a:st(sa),b:st(sb),g:st(sg),d:st(sd)};
const okS=css.a&&/underline/.test(css.a.l)&&css.a.ds==='wavy'&&/c00000|192, 0, 0/i.test(css.a.dc)&&css.b&&/line-through/.test(css.b.l)&&css.b.ds==='double'&&css.g&&css.g.fv==='small-caps'&&css.d&&css.d.ls==='2pt';
return J(rs)===J(want)&&okS||J({rs,css});"""
S2B = r"""await sel('c01',1,'c01',3); await tool('chars'); const r={u:dq('#chU').value, s:dq('#chS').value, c:dq('#chCaps').value, sp:dq('#chSp').value, sw:dq('#chUcSw').style.background};
await cancelDlg(); return r.u==='wave'&&r.s===''&&r.c===''&&r.sp===''&&/192, 0, 0|c00000/i.test(r.sw)&&!dlg()||J(r);"""

# ③ 목록
S3A = r"""await sel('l1',0,'l2',1); const lab=await tool('listfmt'); setv('#liKind','number'); setv('#liFmt','(d)'); setv('#liStart',3); await okDlg(); await w(300);
const r={lab, l1:pick(blk('l1').list,LK), l2:pick(blk('l2').list,LK), m:[mk('l1'),mk('l2'),mk('l3'),mk('l4')]};
const L={kind:'number',level:0,pat:'(%1)',start:3}, L2={kind:'number',level:0,pat:'(%1)'};
return lab==='목록'&&J(r.l1)===J(L)&&J(r.l2)===J(L2)&&J(r.m)===J(['(3)','(4)','1.','2.'])||J(r);"""
S3B = r"""await sel('l3',0,'l4',1); await tool('listfmt'); setv('#liFmt','(d)'); setv('#liRun','cont'); await okDlg(); await w(300);
const r={l3:pick(blk('l3').list,LK), l4:pick(blk('l4').list,LK), m:[mk('l1'),mk('l2'),mk('l3'),mk('l4')]};
return J(r.l3)===J({kind:'number',level:0,pat:'(%1)',cont:true})&&J(r.l4)===J({kind:'number',level:0,pat:'(%1)'})&&J(r.m)===J(['(3)','(4)','(5)','(6)'])||J(r);"""
S3C = r"""await sel('m1',0,'m3',1); await tool('listfmt'); setv('#liFmt','multi'); await okDlg(); await w(300);
const r={l:['m1','m2','m3'].map(i=>pick(blk(i).list,LK)), m:[mk('m1'),mk('m2'),mk('m3')]}; const L={kind:'number',level:0,multi:true};
return r.l.every(x=>J(x)===J(L))&&J(r.m)===J(['1.','2.','3.'])||J(r);"""
S3D_PRE = r"""await sel('m2',1); return true;"""
S3D = r"""await w(300); const r={m2:pick(blk('m2').list,LK), m:[mk('m1'),mk('m2'),mk('m3')]};
return J(r.m2)===J({kind:'number',level:1,multi:true})&&J(r.m)===J(['1.','1.1.','2.'])||J(r);"""
S3E_PRE = r"""await sel('m3',1); return true;"""
S3E = r"""await w(300); const r={m3:pick(blk('m3').list,LK), m:[mk('m1'),mk('m2'),mk('m3')], all:['l1','l2','l3','l4'].map(mk)};
return J(r.m3)===J({kind:'number',level:2,multi:true})&&J(r.m)===J(['1.','1.1.','1.1.1.'])&&J(r.all)===J(['(3)','(4)','(5)','(6)'])||J(r);"""

# ④ 쪽 설정
S4 = r"""await sel('p2',0); const lab=await tool('setup');
setv('#psHeader','{title} · {page}/{pages}'); setv('#psHeaderAlign','right'); setv('#psFooter','');
setv('#psNum','footer-center'); setv('#psNumFmt','upperRoman'); setv('#psNumStart',3); setv('#psNumTotal',true);
setv('#psFirst',true); const fOn=!dq('#psFHeader').disabled; setv('#psFHeader','표지 {date}'); setv('#psFFooter',''); setv('#psFirstNum',false);
setv('#psEven',true); const eOn=!dq('#psEHeader').disabled; setv('#psEHeader','짝 {page}'); setv('#psEFooter','');
await okDlg();
const pg=S.deck.page; const hb=(x,p)=>((((x||{})[p]||{}).blocks)||[]).map(b=>J({t:txt(b),al:b.align||''})).join('|');
const m={num:pick(pg.number,['show','pos','fmt','start','total']), h:hb(pg,'header'), f:hb(pg,'footer'), fh:hb(pg.first,'header'), ff:hb(pg.first,'footer'), fn:!!(pg.first&&pg.first.number), eh:hb(pg.even,'header'), ef:hb(pg.even,'footer')};
await until(()=>S.pages===3&&qa('#covers .pg-pagebox').length===3,8000); await w(400);
const d=new Date(), p2=(x)=>String(x).padStart(2,'0'), today=d.getFullYear()+'-'+p2(d.getMonth()+1)+'-'+p2(d.getDate());
const hf=qa('#covers .pg-pagebox').map(pb=>[...pb.querySelectorAll('.pg-hf')].map(h=>h.dataset.hf+':'+h.textContent.trim()));
const wantHf=[['first:표지 '+today,'first:'],['even:짝 IV','even:IV / 3'],['default:'+S.deck.title+' · V/3','default:V / 3']];
const wantM={num:{show:true,pos:'footer-center',fmt:'upperRoman',start:3,total:true}, h:J({t:'{title} · {page}/{pages}',al:'right'}), f:'', fh:J({t:'표지 {date}',al:''}), ff:'', fn:false, eh:J({t:'짝 {page}',al:''}), ef:''};
await saved(); const srv=await getDeck('%s'); const sp=srv.page||{};
const srvOk=J(pick(sp.number,['show','pos','fmt','start','total']))===J(wantM.num)&&!!sp.first&&!!sp.even;
return lab==='쪽 설정'&&fOn&&eOn&&J(m)===J(wantM)&&J(hf)===J(wantHf)&&srvOk||J({lab,fOn,eOn,m,hf,wantHf,pages:S.pages,srv:{num:sp.number,first:sp.first,even:sp.even}});""" % DECK
S4I = r"""const pg=S.deck.page; const st=(q('#pg-print')||{}).textContent||''; return J({pages:S.pages, print:st.slice(0,900)});"""

# ⑤ 왕복
S5 = r"""const EXP=%s;
await saved(); const ex=await (await fetch('/api/export/%s',{method:'POST',headers:{'Content-Type':'application/json'},body:'{}'})).json(); if(!ex||!ex.ok||!ex.url) return J({ex});
const buf=await (await fetch(ex.url,{cache:'no-store'})).arrayBuffer();
const im=await post({action:'import',name:'%s.docx',title:'%s 왕복',data:b64e(buf)}); const id=im&&im.id; if(!id) return J({im});
keepImp(id); const d=await getDeck(id); const ok1=await del(id); if(ok1) dropImp(id);
const pg=d.page||{}; const hb=(x,p)=>((((x||{})[p]||{}).blocks)||[]).map(b=>J({t:txt(b),al:b.align||''})).join('|');
const got={kind:d.kind, paras:(d.blocks||[]).filter(b=>b.type==='p').map(summ), breaks:(d.blocks||[]).filter(b=>b.type==='break').length,
  num:pick(pg.number,['show','pos','fmt','start','total']), h:hb(pg,'header'), f:hb(pg,'footer'), fh:hb(pg.first,'header'), ff:hb(pg.first,'footer'), fn:!!(pg.first&&pg.first.number), eh:hb(pg.even,'header'), ef:hb(pg.even,'footer')};
const bad=Object.keys(EXP).filter(k=>J(got[k])!==J(EXP[k]));
const pb=bad.includes('paras')?(got.paras||[]).map((x,i)=>J(x)===J(EXP.paras[i])?null:{i,got:x,want:EXP.paras[i]}).filter(Boolean):null;
return /\.docx(\?|$)/.test(ex.url)&&ok1&&!bad.length||J({url:ex.url,ok1,bad,pb,got:Object.fromEntries(bad.filter(k=>k!=='paras').map(k=>[k,got[k]])),warn:im.warnings});"""

# ⑥ 새 덱 창(파일 입력)으로 가져오기 - 경고 문구
S6 = r"""const EXP=%s, WARN=%s;
const api=async(m,u,b)=>{const r=await fetch(u,{method:m,headers:{'Content-Type':'application/json'},body:b?J(b):undefined}); let d=null; try{d=await r.json();}catch(e){} return {ok:r.ok,status:r.status,data:d};};
const pr=NexaNewDoc.open({api,kind:'page'}); const inp=await until(()=>q('.nd-back #ndFile'),5000); if(!inp) return 'ndFile 없음';
const dt=new DataTransfer(); dt.items.add(new File([b64d('%s')],'zpagedocx6.docx',{type:'application/vnd.openxmlformats-officedocument.wordprocessingml.document'})); inp.files=dt.files; inp.dispatchEvent(new Event('change',{bubbles:true}));
const ok=await until(()=>/가져왔습니다/.test((q('.nd-back #ndErr')||{}).textContent||''),15000); const msg=(q('.nd-back #ndErr')||{}).textContent||''; const btn=(q('.nd-back #ndOk')||{}).textContent||'';
const cb=q('.nd-back #ndCancel'); if(cb) cb.click(); const done=await Promise.race([pr,w(3000).then(()=>null)]); const id=done&&done.id; if(id) keepImp(id);
if(!id) return J({ok,msg,btn,done});
const d=await getDeck(id); const ok1=await del(id); if(ok1) dropImp(id);
const got=(d.blocks||[]).filter(b=>b.type==='p').map(summ); const miss=WARN.filter(x=>!msg.includes(x));
return ok&&btn==='열기'&&!q('.nd-back')&&J(got)===J(EXP)&&!miss.length&&ok1||J({ok,btn,msg,miss,got,ok1,left:!!q('.nd-back')});"""

# ⑦ 옛 styleId
S7 = r"""const EXP=%s;
const im=await post({action:'import',name:'zpagedocx7.docx',title:'zpagedocx 옛 스타일',data:'%s'}); const id=im&&im.id; if(!id) return J({im}); keepImp(id);
const d=await getDeck(id); const ok1=await del(id); if(ok1) dropImp(id);
const got={paras:(d.blocks||[]).filter(b=>b.type==='p').map(summ), h1:!!(d.styles&&d.styles.h1), h2:!!(d.styles&&d.styles.h2), warn:im.warnings||[]};
return J(got)===J(EXP)&&ok1||J({got,EXP,ok1});"""

# ⑧ 정리
S8 = r"""const imp=JSON.parse(sessionStorage.getItem('pdx_imp')||'[]'); const r={imp:[]}; for(const id of imp) r.imp.push(await del(id));
r.main=await del('%s'); sessionStorage.removeItem('pdx_imp');
const lst=await (await fetch('/api/decks',{cache:'no-store'})).text(); r.left=lst.includes('"%s"')||imp.some(id=>lst.includes('"'+id+'"'))||/zpagedocx(6|7| 왕복| 옛 스타일)/.test(lst);
return r.main&&r.imp.every(Boolean)&&!r.left||J(r);""" % (DECK, DECK)


def build():
    pg_url = f"/studio/page.html?deck={DECK}"
    P1 = [
        step("①[문단] 창(도구줄 data-act=para) - b01 에 배분 · 오른쪽 10mm · 첫 줄 2글자 · 앞 12pt · 뒤 6pt · 줄 간격 고정 18pt · 다음 문단과 함께 → 문서 {align:distribute,before:12,after:6,lineExact:18,right:10,firstCh:2,keepNext:true} · 화면 margin 12pt/6pt · line-height 18pt · padding-right 10mm · text-indent 2em · text-align(-last) justify · data-keep-next=1", S1A),
        step("①[문단] 창 - b02 에 줄 간격 최소 20pt · 줄 나눔 금지 → {lineMin:20,keepLines:true} · line-height max(…em, 20pt) · data-keep-lines=1", S1B),
        step("①[문단] 창을 b01 에서 다시 열면 지금 값(배분 · 10 · 들여쓰기 2 글자 · 12 · 6 · 고정 18 · 다음 문단과 함께 켬 · 왼쪽 빈 칸) · 취소 = 그대로", S1C),
        step("②[글자] 창(data-act=chars) - Alpha 물결 밑줄 + 밑줄 색(공용 색 창 표준 #c00000) · Beta 두 줄 취소선 · Gamma 작은 대문자 · Delta 자간 2pt → runs [Alpha u=wave uc=#c00000][ ][Beta ds][ ][Gamma caps=small][ ][Delta sp=2] · span 물결(wavy · 색) · line-through double · small-caps · letter-spacing 2pt", S2A),
        step("②[글자] 창을 Alpha 안에서 다시 열면 밑줄 '물결' · 취소선 없음 · 대문자 그대로 · 자간 빈 칸 · 밑줄 색 견본 #c00000 · 취소 = 닫힘", S2B),
        step("③[목록…] 창(data-act=listfmt) - l1~l2 번호 '(1)' + 시작 3 → l1 list {pat:'(%1)',start:3} · l2 {pat} (start 는 첫 문단에만 - e955677 fixStarts) · 머리 (3) (4) · 뒤 목록 l3 l4 는 1. 2.", S3A),
        step("③[목록…] 창 - l3~l4 '(1)' + '앞 목록에 이어 매기기' → l3 {pat,cont:true} · l4 {pat} · 머리 (5) (6)", S3B),
        step("③[목록…] 창 - m1~m3 '다단계 1. → 1.1. → 1.1.1.' → 모두 multi · 머리 1. 2. 3.", S3C),
        step("③ m2 에서 실제 키 Tab → 단계 1 · 머리 1. 1.1. 2.", S3D, pre=S3D_PRE, cdp=TAB),
        step("③ m3 에서 실제 키 Tab 두 번 → 단계 2 · 머리 1. 1.1. 1.1.1. · 위 목록 (3)~(6) 그대로", S3E, pre=S3E_PRE, cdp=TAB + TAB),
        step("④ 쪽 설정(data-act=setup) - 머리말 '{title} · {page}/{pages}' 오른쪽 · 쪽 번호 아래 가운데 · 꼴 I · 시작 3 · n / N · 첫 쪽만 다르게(머리말 '표지 {date}' · 첫 쪽 번호 없음) · 홀짝 다르게(짝수 머리말 '짝 {page}') → 문서 page.number/first/even · 3쪽의 .pg-hf[data-hf] 글 = first '표지 <오늘>'/'' · even '짝 IV'/'IV / 3' · default '<제목> · V/3'/'V / 3' · 서버 사본", S4),
        step("  (info) 인쇄용 @page 규칙(#pg-print - :first · :left 갈래)", S4I, dump=True),
        step("⑤ DOCX 왕복 - POST /api/export/zpagedocx → .docx → POST /api/decks import → 문단 서식 · 글자 서식 · 목록(pat · start · cont · multi) · 제목 4 · 쪽 나눔 2 · 쪽 번호(I · 3 · n/N) · 머리말 자리 표시 · 첫 쪽/짝수 쪽 머리말이 같은 값(기대 = export_docx.build → import_docx.read 실측) · 가져온 문서는 바로 지움", S5 % (json.dumps(EXP5, ensure_ascii=False), DECK, DECK, DECK)),
        step("⑥ 새 덱 창(NexaNewDoc · Word 문서 파일 입력)으로 sdt · 필드(DATE · HYPERLINK) · 수식 · 숨김 글 · 기호 · smartTag/customXml 든 DOCX 가져오기 → '가져왔습니다. 그대로 옮기지 못한 것' 경고(import_docx.LOST 문구) · [열기] · 글이 남음(숨김 글만 버림) · 링크 · 가져온 문서는 바로 지움",
             S6 % (json.dumps(EXP6, ensure_ascii=False), json.dumps(EXP6_WARN, ensure_ascii=False), DOCX6)),
        step("⑦ 옛 styleId(h1 · h2 - 이름 '큰 머리' · '작은 머리') DOCX 가져오기(POST /api/decks import) → 제목 1 · 제목 2 로 읽힘 · 스타일 h1 h2 · 경고 없음 · 바로 지움", S7 % (json.dumps(EXP7, ensure_ascii=False), DOCX7)),
    ]
    return {"base": "http://127.0.0.1:5667", "timeout": 600, "pages": [
        {"url": "/studio/#tbltest/1", "wait": 2500, "steps": [{"name": f"DOCX 충실도 시험 문서 만들기({DECK} - zzcmpage 를 본뜸 · 3쪽)", "js": MAKE}]},
        {"url": pg_url, "wait": 3000, "steps": P1},
        {"url": "/studio/#tbltest/1", "wait": 2500, "steps": [step(f"⑧ 정리 - {DECK} · 남은 가져온 문서 지우기(POST /api/decks delete → 휴지통) · /api/decks 목록 글에 없음", S8, base=BARE)]},
    ]}


if __name__ == "__main__":
    out = Path(sys.argv[sys.argv.index("--out") + 1]) if "--out" in sys.argv else SC / "pagedocx_test.json"
    doc = build()
    out.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print("ok", out.name, sum(len(p["steps"]) for p in doc["pages"]), "단계")
