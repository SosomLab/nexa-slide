# clip221_ui_test.json 만들기(0.25.221 클립보드 누락 P3 1차 - F17 209c9f8 · F18 + PG-175 91f38a9 · F20 7107c77 · F13 + F25 0f0b29b · PG-172 02d9396)
# 본보기 = mk_clip220.py · mk_t2gaps.py · mk_clipword.py - clipx_test 의 준비 · 도우미를 빌려 덱 이름만 바꾼다. 서버 PC 클립보드를 읽는 길(/api/clip-*)은 모두 가짜 응답.
# 판정(번호 = 단계 이름 앞):
#   F17  슬라이드 Ctrl+Alt+V 에 PowerPoint 도형 '개체로'(ppt) - 고르면 편집할 수 있는 요소 · 서버가 못 바꾸면 그림(그림 없으면 서식 있는 글) ·
#        고유 형식 끔 · 화면이 끈 개체 자리(off.object - 화면에 그 길이 없어 NexaClip.special 직접) · 다른 기기로 본 뒤(새로 연 창 · nomatch 3번)면 끄고 까닭
#   F18  Word 글 + file:// 그림 → 슬라이드 = 글 상자 + 그림 요소 · 시트 = 칸 글 + 떠 있는 그림 · 페이지 = 전과 같음 / 못 받으면 전과 같음(시트는 못 가져온 수 알림) / Excel HTML 은 옛 길
#   F20  페이지 개체만 고르고 캐럿 없음 → 글 · HTML 붙이기 = 마지막 캐럿 자리(없으면 본문 끝) + 알림 한 줄 / 그림만 · 개체 복사 붙이기는 전과 같음(가로채지 않음)
#   PG-175 슬라이드 글 편집 중 고른 글 복사 · 잘라내기 → HTML 에 서식 · 글 · HTML 에 U+200B/U+200A 없음 → 페이지 run i:true · 같은 슬라이드로 되붙이기(왕복)
#   F13  clip-paste 응답 empty + skipped 차트 + 그림 대체 → 페이지 · 시트 '차트는 그림으로 넣었습니다' 알림(붙일 때마다)
#   F25  시트 3001칸 이상 복사 → 알림 한 번(같은 창 두 번째는 없음) · 그 형식을 원래 안 싣는 때(그림 끔 + 고유 형식 끔)는 없음 · 작은 범위는 없음
#   PG-172 page.html · sheet.html ?lang=en - 골라 붙여넣기 창 · 알림이 영어 / 한국어(기본) 화면은 그대로 / 사용자 글(링크 주소 · 셀 글)이 든 알림은 번역으로 망가지지 않음
#   0.25.223 PG-182 - PG-175e(글 편집 중 Ctrl+V 왕복 · 서식 유지)를 (info) 에서 판정으로(의도된 변화)
#   0.25.222 D1 · D3(F18 실물 4aca146) - Word HTML 실물 꼴(VML 주석 안 file:// · 보이는 img = data:) · 옛 꼴(file://) 한 건은 clip-file 길 · pastePics 기준 · 웹 data: · 시트 탭 한 칸
# 단계 이름에 '(info)' · '(재현)' 이 붙은 것 = 판정 없이 값을 덤프한다(dump)
import json
from pathlib import Path

SC = Path(__file__).resolve().parents[4] / "studio" / "tests" / "scenarios"
src = json.loads((SC / "clipx_test.json").read_text(encoding="utf-8"))
REN = [("zclippage", "zc21page"), ("zclipsheet", "zc21sheet"), ("zclips", "zc21slide")]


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

# ---------------------------------------------------------------- 밖에서 온 클립보드 꼴
IMG1 = "file:///C:/Users/tester/AppData/Local/Temp/msohtmlclip1/01/clip_image001.png"
IMG2 = "file:///C:/Users/tester/AppData/Local/Temp/msohtmlclip1/01/clip_image002.png"
WORD_HEAD = ("<html xmlns:v=\"urn:schemas-microsoft-com:vml\" xmlns:o=\"urn:schemas-microsoft-com:office:office\" xmlns:w=\"urn:schemas-microsoft-com:office:word\" "
             "xmlns=\"http://www.w3.org/TR/REC-html40\"><head><meta http-equiv=Content-Type content=\"text/html; charset=utf-8\"><meta name=ProgId content=Word.Document>"
             "<meta name=Generator content=\"Microsoft Word 15\"></head><body lang=KO style='tab-interval:40.0pt'>\r\n<!--StartFragment-->")
WORD_TAIL = "\r\n<!--EndFragment-->\r\n</body></html>"
WORD_IMG = WORD_HEAD + "\r\n".join([
    "<p class=MsoNormal>그림 위 글<o:p></o:p></p>",
    "<p class=MsoNormal><span lang=EN-US><!--[if gte vml 1]><v:shape id=\"그림_x0020_1\" o:spid=\"_x0000_i1025\" type=\"#_x0000_t75\" "
    "style='width:96pt;height:48pt;visibility:visible;mso-wrap-style:square'><v:imagedata src=\"" + IMG1 + "\" o:title=\"\"/></v:shape><![endif]-->"
    "<![if !vml]><img width=128 height=64 src=\"" + IMG2 + "\" v:shapes=\"그림_x0020_1\"><![endif]></span><o:p></o:p></p>",
]) + WORD_TAIL
WORD_IMG_PLAIN = "그림 위 글\r\n\r\n"
# 0.25.222 D1 - 실물 꼴(Windows Chrome): file:// 는 VML 조건부 주석 안에만 · 보이는 <img> 는 브라우저가 읽어 넣은 data:image(진짜 1px PNG) · 그림 뒤 같은 문단에 글 '그림 자리'
PNG1 = "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="
WPIC = ("<!--[if gte vml 1]><v:shape id=\"Picture_x0020_1\" o:spid=\"_x0000_i1025\" type=\"#_x0000_t75\" style='width:60pt;height:30pt;visibility:visible;mso-wrap-style:square'>"
        "<v:imagedata src=\"" + IMG1 + "\" o:title=\"\"/></v:shape><![endif]--><![if !vml]><img width=80 height=40 src=\"" + PNG1 + "\" v:shapes=\"Picture_x0020_1\"><![endif]>")
WORD_REAL = WORD_HEAD + "\r\n".join([
    "<p class=MsoNormal>그림 위 글<o:p></o:p></p>",
    "<p class=MsoNormal><span lang=EN-US>" + WPIC + "</span>그림 자리<o:p></o:p></p>",
]) + WORD_TAIL
WORD_REAL_PLAIN = "그림 위 글\r\n 그림 자리\r\n"
# D3 - 시트 Word 글 + 그림 · 문단 안에 탭(PG-179 규칙 = 한 칸)
WORD_TAB = WORD_HEAD + "\r\n".join([
    "<p class=MsoNormal>탭<span style='mso-tab-count:1'>\t</span>안 글<o:p></o:p></p>",
    "<p class=MsoNormal><span lang=EN-US>" + WPIC + "</span><o:p></o:p></p>",
]) + WORD_TAIL
WORD_TAB_PLAIN = "탭\t안 글\r\n \r\n"
# D3 - 웹 HTML 의 data: 그림(Word 아님 - 전과 같음) · PowerPoint HTML 의 data: 그림(전과 같음)
WEB_DATA = "<meta charset=\"utf-8\"><p>웹 글 앞</p><p><img src=\"" + PNG1 + "\" width=40 height=20></p><p>웹 글 뒤</p>"
WEB_DATA_PLAIN = "웹 글 앞\n\n웹 글 뒤"
XL_IMG = ("<html xmlns:v=\"urn:schemas-microsoft-com:vml\" xmlns:o=\"urn:schemas-microsoft-com:office:office\" xmlns:x=\"urn:schemas-microsoft-com:office:excel\">"
          "<head><meta name=ProgId content=Excel.Sheet><meta name=Generator content=\"Microsoft Excel 15\"></head><body><!--StartFragment-->"
          "<table border=0 cellpadding=0 cellspacing=0><tr><td>엑셀 가</td><td>엑셀 나</td></tr><tr><td>엑셀 다</td><td><img width=64 height=32 src=\"" + IMG2 + "\"></td></tr></table>"
          "<!--EndFragment--></body></html>")
XL_IMG_PLAIN = "엑셀 가\t엑셀 나\r\n엑셀 다\t\r\n"
PPT_HTML = ("<html xmlns:v=\"urn:schemas-microsoft-com:vml\" xmlns:o=\"urn:schemas-microsoft-com:office:office\" xmlns:p=\"urn:schemas-microsoft-com:office:powerpoint\">"
            "<head><meta http-equiv=Content-Type content=\"text/html; charset=utf-8\"><meta name=ProgId content=PowerPoint.Slide><meta name=Generator content=\"Microsoft PowerPoint 15\"></head>"
            "<body><!--StartFragment--><div v:shape=\"_x0000_s1026\" class=O><div style='mso-line-spacing:\"100 0 0\"'><span lang=KO>상자 글 입니다</span></div></div><!--EndFragment--></body></html>")
PPT_PLAIN = "상자 글 입니다"
PPT_DATA = PPT_HTML.replace("<span lang=KO>상자 글 입니다</span>", "<span lang=KO>상자 글 입니다</span><img src=\"" + PNG1 + "\">")
PPT_EL = {"type": "rect", "x": 100, "y": 120, "w": 200, "h": 80, "fill": "#336699", "text": "상자 글", "size": 18}
TBL_HTML = "<table><tr><td>가</td><td>나</td></tr><tr><td>다</td><td>라</td></tr></table>"
TBL_TSV = "가\t나\n다\t라\n"

CONSTS = ("const IMG2=" + json.dumps(IMG2) + ", WH=" + json.dumps(WORD_IMG, ensure_ascii=False) + ", WP=" + json.dumps(WORD_IMG_PLAIN, ensure_ascii=False)
          + ", XH=" + json.dumps(XL_IMG, ensure_ascii=False) + ", XP=" + json.dumps(XL_IMG_PLAIN, ensure_ascii=False)
          + ", PPTH=" + json.dumps(PPT_HTML, ensure_ascii=False) + ", PPTP=" + json.dumps(PPT_PLAIN, ensure_ascii=False) + ", PPTEL=" + json.dumps(PPT_EL, ensure_ascii=False)
          + ", TH=" + json.dumps(TBL_HTML, ensure_ascii=False) + ", TT=" + json.dumps(TBL_TSV, ensure_ascii=False)
          + ", PNG1=" + json.dumps(PNG1) + ", WR=" + json.dumps(WORD_REAL, ensure_ascii=False) + ", WRP=" + json.dumps(WORD_REAL_PLAIN, ensure_ascii=False)
          + ", WTB=" + json.dumps(WORD_TAB, ensure_ascii=False) + ", WTBP=" + json.dumps(WORD_TAB_PLAIN, ensure_ascii=False)
          + ", WEBH=" + json.dumps(WEB_DATA, ensure_ascii=False) + ", WEBP=" + json.dumps(WEB_DATA_PLAIN, ensure_ascii=False) + ", PPTDH=" + json.dumps(PPT_DATA, ensure_ascii=False) + ";\n")

# 알림 · 창 문구(제품 NOTE · en.js 와 같은 글 - 바뀌면 판정이 알린다)
KO = {
    "pptSet": "PowerPoint 고유 형식 주고받기가 꺼져 있습니다 - 그림 · 글로 붙여 주세요",
    "pptIn": "PowerPoint 고유 형식은 서버 PC 에서 편집할 때만 읽힙니다 - 이 기기에서는 PowerPoint 도형 · 표가 그림(또는 글)으로 붙습니다",
    "chart": "차트는 그림으로 넣었습니다 - 이 화면에는 차트 개체가 없습니다",
    "bigPic": "범위가 커서 그림 · PowerPoint 표 형식은 싣지 않았습니다 - 다른 프로그램에는 글 · HTML 표로 붙습니다",
    "f20": "개체를 고른 채라 본문의 마지막 커서 자리에 붙였습니다",
    "lost1": "그림 1개는 가져오지 못했습니다(다른 기기의 클립보드 · 지원하지 않는 형식) - 그림만 따로 복사해 붙이세요",
}
EN = {
    "chart": "The chart was inserted as a picture - this screen has no chart objects",
    "bigPic": "The range is large, so no picture or PowerPoint table format was added - other programs get text and an HTML table",
    "f20": "Objects were selected, so it was pasted at the last cursor position in the body",
    "lost1": "Could not bring in 1 picture(s) (clipboard of another device · unsupported format) - copy the pictures separately and paste them",
    "pic1": "Inserted the picture",
}
NOTES = "const KO=" + json.dumps(KO, ensure_ascii=False) + ", EN=" + json.dumps(EN, ensure_ascii=False) + ";\n"

# 세 화면 공용 - /api/clip-* 가짜(부른 본문 기록 window.__T · 응답 window.__R - 함수면 본문을 받아 응답) · 까닭 알림 간격 짧게(__nxNoticeMs - 시험 갈고리)
COMMON = r"""
const tap=()=>{if(window.__T)return;window.__T={};window.__R={'/api/clip-paste':{ok:false,reason:'none'},'/api/clip-sheet':{ok:false,reason:'nomatch'},'/api/clip-native':{ok:true},'/api/clip-xls':{ok:true},'/api/clip-file':{ok:false,reason:'nomatch'},'/api/clip-png':{ok:false,reason:'stub'}};
  const f0=window.fetch.bind(window);
  window.fetch=async(u,o)=>{const s=String(u&&u.url||u); if(s.includes('/api/image')&&o&&o.method==='POST') window.__IU=(window.__IU||0)+1; const k=Object.keys(window.__R).find(x=>s.includes(x)); if(!k) return f0(u,o);
    let b=null;try{b=JSON.parse((o||{}).body||'null');}catch(e){} (window.__T[k]=window.__T[k]||[]).push(b); const r=window.__R[k]; const v=typeof r==='function'?r(b):r;
    return new Response(JSON.stringify(v||{}),{status:200,headers:{'Content-Type':'application/json'}});};};
tap(); window.__nxNoticeMs=80;
const nI=()=>window.__IU||0; const NEWPIC=/^assets\/images\/.+\.png$/;
const nT=(k)=>(window.__T[k]||[]).length; const lastT=(k)=>(window.__T[k]||[]).slice(-1)[0]||null;
const up=(v)=>String(v||'').toUpperCase(); const zw=(s)=>(String(s==null?'':s).match(/[\u200a\u200b]/g)||[]).length; const strip=(s)=>String(s==null?'':s).replace(/[\u200a\u200b]/g,'');
const pngFile=async()=>new File([await mkPng(40,30)],'clip.png',{type:'image/png'});
const clrT=()=>{const t=q('#toast'); if(t) t.textContent='';};
const toastWait=async(re,ms)=>{await until(()=>re.test(toastT()),ms||4000); return toastT();};
const hasKo=(s)=>/[가-힣]/.test(String(s||''));
const offBtns=()=>qa('.nxc-back .nxc-list button[disabled]').map(b=>({v:b.dataset.v,t:(b.querySelector('span')||{}).textContent||''}));
const btnOf=(v)=>{const b=q('.nxc-back .nxc-list button[data-v="'+v+'"]');return b?{l:(b.querySelector('b')||{}).textContent||'',t:(b.querySelector('span')||{}).textContent||'',dis:!!b.disabled}:null;};
const dlgText=()=>(dlg()||{}).textContent||'';
const closeDlg=async()=>{if(dlg()){KD('Escape');await w(300);} if(dlg()){const c=q('.nxc-back .nxc-foot button');if(c)c.click();await w(300);} return !dlg();};
const HEX=/^[0-9a-f]{64}$/;
""" + CONSTS + NOTES

# ---------------------------------------------------------------- 시험 문서
IMG = "assets/images/t.png"
SLIDE = {"id": "zc21slide", "title": "클립 221 슬라이드", "slides": [
    {"id": "s1", "elements": [  # PG-175 글 편집 복사 · 잘라내기 · 되붙이기
        {"id": "tx1", "type": "text", "x": 40, "y": 40, "w": 900, "h": 60, "text": "가 *기울임* **굵게** __밑줄__ [[#FF0000|빨강]] 끝", "size": 20},
        {"id": "txz", "type": "text", "x": 40, "y": 140, "w": 900, "h": 60, "text": "별*\u200a표 가\u200b*기울*\u200b나", "size": 20},
        {"id": "txc", "type": "text", "x": 40, "y": 240, "w": 900, "h": 60, "text": "자를 *기울* 글", "size": 20},
        {"id": "tx2", "type": "text", "x": 40, "y": 340, "w": 900, "h": 60, "text": "받을 곳", "size": 20}]},
    {"id": "s2", "elements": [{"id": "z2", "type": "text", "x": 40, "y": 640, "w": 200, "h": 40, "text": "붙일 곳", "size": 16}]},  # F17 · F18 붙일 곳
]}
P = lambda i, t: {"id": i, "type": "p", "runs": [{"t": t}]}  # noqa: E731
BLOCKS = [P("p01", "첫 문단"), P("p02", "둘째 문단"), P("p03", "셋째 문단"), P("p04", "닫기"), P("p05", "끝 문단")]  # p04 = 사전에 있는 낱말(번역 범위 밖이라 그대로여야)
OBJS = [{"id": "PR", "type": "shape", "shape": "rect", "anchor": "p01", "rel": "page", "x": 120, "y": 60, "w": 40, "h": 20, "fill": "#ffeeaa",
         "line": {"c": "#333333", "w": 1}, "blocks": [{"id": "pq1", "type": "p", "runs": [{"t": "페이지 도형"}]}]}]
SHEET = {"id": "zc21sheet", "title": "클립 221 시트", "kind": "sheet", "slides": [], "sheets": [{"id": "t01", "name": "S", "cells": {
    "A1": "가", "A2": "닫기", "B5": {"f": "=HYPERLINK(\"#없는탭!A1 · 닫기\",\"가기\")"}, "B6": {"f": "=HYPERLINK(\"닫기 · 저장\",\"열기\")"}, "AE130": "끝"},
    "drawings": [{"type": "shape", "id": "SH", "shape": "rect", "at": "H2", "w": 120, "h": 50, "fill": "#FFEEAA", "line": {"c": "#333333", "w": 1}, "text": "시트 도형"}]}]}

MAKE = r"""const put=async(id,d)=>(await fetch('/api/deck/'+id,{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)})).status;
const tp=await (await fetch('/api/deck/zzcmpage')).json();
const page={...tp,id:'zc21page',title:'클립 221 페이지',blocks:%s,objects:%s}; delete page.version;
const a=await put('zc21slide',%s); const b=await put('zc21page',page); const c=await put('zc21sheet',%s);
sessionStorage.clear(); localStorage.removeItem('nexa-clip'); localStorage.removeItem('nexa-clipNative');
sessionStorage.setItem('zc21_lang', localStorage.getItem('nexa-lang')==null?'\u0000':localStorage.getItem('nexa-lang'));
localStorage.setItem('nexa-clipPng','0');  // 복사 때 PNG 를 건너뛴다(F25 단계는 따로 켜고 끈다 · 마지막 단계가 지운다)
const ok=await until(async()=>document.querySelector('#deckTabs button[data-deck="zc21slide"]'),15000);
return (a===200&&b===200&&c===200&&!!ok)||JSON.stringify({a,b,c,ok:!!ok});""" % (
    json.dumps(BLOCKS, ensure_ascii=False), json.dumps(OBJS, ensure_ascii=False), json.dumps(SLIDE, ensure_ascii=False), json.dumps(SHEET, ensure_ascii=False))

# ---------------------------------------------------------------- 슬라이드
SL_HELP = COMMON + r"""
const pasteWait=async(c,n,ms)=>{const ids0=ids(); const pd=await pasteEv(c,document.body); await until(()=>newEls(ids0).length>=(n||1),ms||8000); await w(600); return {pd,nw:newEls(ids0),ids0};};
const undoTo=async(ids0)=>{let k=0; while(k<4&&J(ids())!==J(ids0)){await undo();k++;} return J(ids())===J(ids0);};
const edStart=async(id)=>{await esc(); await down(id); KD('Enter'); await until(()=>S.editing&&S.editing.rich,3000); await w(300); return S.editing&&S.editing.rich?S.editing:null;};
const edLine=()=>{const R=S.editing.rich, b=R.blocks[0]; return {id:b.id,t:(b.runs||[]).map(r=>r.t||'').join('')};};
const edSel=async(a,f)=>{const R=S.editing.rich, L=edLine(); R.ed.select({id:L.id,off:a},{id:L.id,off:f==null?L.t.length:f}); document.dispatchEvent(new Event('selectionchange')); await w(200);};
const edCopy=async(type)=>{const ed=S.editing.ed; const t=ed.querySelector('[data-id]')||ed; const dt=new DataTransfer(); const ev=CE(type||'copy',dt,t); await w(300); return {p:dt.getData('text/plain'),h:dt.getData('text/html'),pd:ev.defaultPrevented};};
const edEnd=async()=>{if(S.editing){KD('Escape',{},S.editing.ed); await w(500);} return !S.editing;};
const rich4=(t)=>{t=strip(t); return t.includes('*기울임*')&&t.includes('**굵게**')&&t.includes('__밑줄__')&&/\[\[#FF0000\|빨강\]\]/i.test(t);};
"""
SL1 = [
    ("F17a 슬라이드 Ctrl+Alt+V(PowerPoint 도형 · 글 '상자 글 입니다' + PNG) → 창 첫 항목 ppt '개체로'(켜짐 · 설명 'PowerPoint 도형 그대로 - 편집할 수 있는 요소로') · 고르면 /api/clip-paste 한 번 {deck, chart:true, png · text 해시} · 응답 els → rect 요소 하나(글 '상자 글') · 골라짐 · Enter 로 글 편집이 열림(편집할 수 있는 요소) · 실행 취소",
     r"""await goS(2); await esc(); rdSet({'text/html':PPTH,'text/plain':PPTP,'image/png':await mkPng(40,30)}); window.__R['/api/clip-paste']={ok:true,els:[PPTEL],skipped:[]};
const n0=nT('/api/clip-paste'), ids0=ids(); altV(); const op=await until(()=>dlg(),4000); const bs=dlgBtns(), off=offBtns(), bp=btnOf('ppt');
const ok0=await pick('ppt'); await until(()=>newEls(ids0).length>=1,6000); await w(500); const nw=newEls(ids0), e=nw[0]||{}, b=lastT('/api/clip-paste')||{};
const sel=S.sel; KD('Enter'); const edit=await until(()=>S.editing&&S.editing.el&&S.editing.el.id===e.id,3000); if(S.editing) KD('Escape',{},S.editing.ed); await w(400);
const ok=!!op&&bs[0]==='ppt'&&off.length===0&&bp&&bp.l==='개체로'&&bp.t==='PowerPoint 도형 그대로 - 편집할 수 있는 요소로'&&ok0&&nT('/api/clip-paste')-n0===1&&b.chart===true&&b.deck==='zc21slide'&&HEX.test(b.png||'')&&HEX.test(b.text||'')
  &&nw.length===1&&e.type==='rect'&&e.text==='상자 글'&&sel===e.id&&!!edit;
window.__R['/api/clip-paste']={ok:false,reason:'none'}; const back=await undoTo(ids0);
return (ok&&back)||J({op:!!op,bs,off,bp,ok0,calls:nT('/api/clip-paste')-n0,b,nw,sel,edit:!!edit,back});"""),
    ("F17b 서버가 못 바꿈(nomatch) · PNG 있음 → '개체로' 를 골라도 그림 요소 하나(Ctrl+V 의 대체 길과 같음) · 실행 취소",
     r"""await goS(2); await esc(); await closeDlg(); rdSet({'text/html':PPTH,'text/plain':PPTP,'image/png':await mkPng(40,30)}); window.__R['/api/clip-paste']={ok:false,reason:'nomatch'};
const n0=nT('/api/clip-paste'), ids0=ids(); altV(); const op=await until(()=>dlg(),4000); const bp=btnOf('ppt'); const ok0=await pick('ppt'); await until(()=>newEls(ids0).length>=1,8000); await w(600);
const nw=newEls(ids0), e=nw[0]||{}; const tst=toastT();
const ok=!!op&&bp&&!bp.dis&&ok0&&nT('/api/clip-paste')-n0===1&&nw.length===1&&e.type==='image'&&/^assets\/images\/.+\.png$/.test(e.src||'');
window.__R['/api/clip-paste']={ok:false,reason:'none'}; const back=await undoTo(ids0);
return (ok&&back)||J({op:!!op,bp,ok0,calls:nT('/api/clip-paste')-n0,nw,tst,back});"""),
    ("F17c 서버가 못 바꿈 · PNG 없음(PowerPoint 글만) → '개체로' 를 골라도 서식 있는 글 요소 하나(글 '상자 글 입니다') · 실행 취소",
     r"""await goS(2); await esc(); await closeDlg(); rdSet({'text/html':PPTH,'text/plain':PPTP}); window.__R['/api/clip-paste']={ok:false,reason:'nomatch'};
const n0=nT('/api/clip-paste'), ids0=ids(); altV(); const op=await until(()=>dlg(),4000); const bs=dlgBtns(), bp=btnOf('ppt'); const ok0=await pick('ppt'); await until(()=>newEls(ids0).length>=1,8000); await w(600);
const nw=newEls(ids0), e=nw[0]||{}, b=lastT('/api/clip-paste')||{};
const ok=!!op&&bp&&!bp.dis&&!bs.includes('picture')&&ok0&&nT('/api/clip-paste')-n0===1&&!('png' in b)&&HEX.test(b.text||'')&&nw.length===1&&e.type==='text'&&strip(e.text).includes('상자 글 입니다');
window.__R['/api/clip-paste']={ok:false,reason:'none'}; const back=await undoTo(ids0);
return (ok&&back)||J({op:!!op,bs,bp,ok0,calls:nT('/api/clip-paste')-n0,b,nw,back});"""),
    ("F17d 고유 형식 끔(localStorage nexa-clipNative = 0) → '개체로' 항목은 있으나 꺼짐 · 까닭 = 'PowerPoint 고유 형식 주고받기가 꺼져 있습니다 - 그림 · 글로 붙여 주세요' · 그림으로 · 글로 는 켜짐 · 닫으면 요소 그대로 · 설정 되돌림",
     r"""await goS(2); await esc(); await closeDlg(); localStorage.setItem('nexa-clipNative','0'); rdSet({'text/html':PPTH,'text/plain':PPTP,'image/png':await mkPng(40,30)});
const ids0=ids(), n0=nT('/api/clip-paste'); altV(); const op=await until(()=>dlg(),4000); const bp=btnOf('ppt'), off=offBtns(), bs=dlgBtns(); const closed=await closeDlg(); localStorage.removeItem('nexa-clipNative');
const ok=!!op&&bp&&bp.dis&&bp.t===KO.pptSet&&off.length===1&&off[0].v==='ppt'&&bs.includes('picture')&&bs.includes('text')&&closed&&J(ids())===J(ids0)&&nT('/api/clip-paste')===n0;
return ok||J({op:!!op,bp,off,bs,closed,same:J(ids())===J(ids0)});"""),
    ("F17e 화면이 끈 개체 자리(off.object - 슬라이드에는 pasteCtx 가 없어 화면 길로는 못 감 · NexaClip.special 직접 {ppt:true, off:{object}}) → '개체로' 꺼짐 · 까닭 = 화면이 준 글",
     r"""await goS(2); await esc(); await closeDlg(); rdSet({'text/html':PPTH,'text/plain':PPTP,'image/png':await mkPng(40,30)}); let called=null;
const why='시험 까닭 - 이 자리에는 개체를 넣을 수 없습니다'; const pr=NexaClip.special({ppt:true,off:{object:why},toast:()=>{},pasteAs:(m)=>{called=m;return null;}});
const op=await until(()=>dlg(),4000); const bp=btnOf('ppt'), off=offBtns(); const closed=await closeDlg(); const r=await pr;
const ok=!!op&&bp&&bp.dis&&bp.t===why&&off.length===1&&off[0].v==='ppt'&&closed&&r===null&&called===null;
return ok||J({op:!!op,bp,off,closed,r,called});"""),
    ("F17f 화면에 ppt 를 주지 않으면(NexaClip.special {ppt 없음}) '개체로'(ppt) 항목이 없음 · 그림으로 · 글로 는 있음(페이지 · 시트가 이 꼴)",
     r"""await esc(); await closeDlg(); rdSet({'text/html':PPTH,'text/plain':PPTP,'image/png':await mkPng(40,30)});
const pr=NexaClip.special({toast:()=>{},pasteAs:()=>null}); const op=await until(()=>dlg(),4000); const bs=dlgBtns(); await closeDlg(); await pr;
return (!!op&&!bs.includes('ppt')&&bs.includes('picture')&&bs.includes('text'))||J({op:!!op,bs});"""),
    ("F18a 실물 꼴(0.25.222 D1) 슬라이드 Word 글 + 그림(VML 주석 안 file://…clip_image001 · 보이는 <img> = data:image 1px PNG · 그림 뒤 '그림 자리') Ctrl+V → /api/image 올리기 1번 · /api/clip-file 0번 · 글 상자('그림 위 글' 포함) + 그림 요소 하나(src = 새로 올린 assets/images/…) · 실행 취소",
     r"""await goS(2); await esc(); window.__R['/api/clip-file']={ok:false,reason:'nomatch'}; const n0=nT('/api/clip-file'), i0=nI();
const {pd,nw,ids0}=await pasteWait({p:WRP,h:WR},2,8000); await w(400); const nw2=newEls(ids0); const ty=nw2.map(e=>e.type), txs=nw2.filter(e=>e.type==='text').map(e=>strip(e.text)), ims=nw2.filter(e=>e.type==='image');
const ok=pd&&nT('/api/clip-file')===n0&&nI()-i0===1&&ims.length===1&&NEWPIC.test(ims[0].src||'')&&txs.some(t=>t.includes('그림 위 글'))&&ty.every(t=>t==='text'||t==='image');
const back=await undoTo(ids0);
return (ok&&back)||J({pd,clipFile:nT('/api/clip-file')-n0,ups:nI()-i0,nw:nw2.map(e=>({type:e.type,text:e.text,src:e.src})),back});"""),
    ("F18a' 옛 꼴(<img src=file://…clip_image002> - clip-file 길) 슬라이드 Word 글 + 그림 Ctrl+V → /api/clip-file 한 번 {deck, text 해시, urls=[clip_image002]} · /api/image 0번 · 응답 srcs → 글 상자('그림 위 글') 다음 그림 요소(src assets/images/t.png) 차례로 · 실행 취소",
     r"""await goS(2); await esc(); window.__R['/api/clip-file']=(b)=>({ok:true,srcs:{[IMG2]:'assets/images/t.png'}}); const n0=nT('/api/clip-file');
const i0=nI(); const {pd,nw,ids0}=await pasteWait({p:WP,h:WH},2,8000); const b=lastT('/api/clip-file')||{}; const ty=nw.map(e=>e.type), tx=nw.find(e=>e.type==='text')||{}, im=nw.find(e=>e.type==='image')||{};
const ok=pd&&nT('/api/clip-file')-n0===1&&J(Object.keys(b).sort())===J(['deck','text','urls'])&&b.deck==='zc21slide'&&HEX.test(b.text||'')&&J(b.urls)===J([IMG2])
  &&nw.length===2&&ty[0]==='text'&&ty[1]==='image'&&strip(tx.text)==='그림 위 글'&&im.src==='assets/images/t.png'&&nI()===i0;
window.__R['/api/clip-file']={ok:false,reason:'nomatch'}; const back=await undoTo(ids0);
return (ok&&back)||J({pd,calls:nT('/api/clip-file')-n0,b,nw:nw.map(e=>({type:e.type,text:e.text,src:e.src})),back});"""),
    ("F18b 슬라이드 같은 옛 꼴 Word 글 + 그림 · /api/clip-file nomatch(다른 기기) → 전과 같이 글 상자 하나('그림 위 글') · 그림 요소 없음 · 실행 취소",
     r"""await goS(2); await esc(); window.__R['/api/clip-file']={ok:false,reason:'nomatch'}; const n0=nT('/api/clip-file');
const {pd,nw,ids0}=await pasteWait({p:WP,h:WH},1,8000); await w(600); const nw2=newEls(ids0);
const ok=pd&&nT('/api/clip-file')-n0===1&&nw2.length===1&&nw2[0].type==='text'&&strip(nw2[0].text)==='그림 위 글';
const back=await undoTo(ids0); return (ok&&back)||J({pd,calls:nT('/api/clip-file')-n0,nw:nw2.map(e=>({type:e.type,text:e.text,src:e.src})),back});"""),
    ("F18c 슬라이드 Excel HTML(표 + file:// 그림) Ctrl+V → 옛 길(/api/clip-file 안 부름) · 표 객체 하나(2×2 · '엑셀 가') · 실행 취소",
     r"""await goS(2); await esc(); window.__R['/api/clip-file']=(b)=>({ok:true,srcs:{[IMG2]:'assets/images/t.png'}}); const n0=nT('/api/clip-file');
const {pd,nw,ids0}=await pasteWait({p:XP,h:XH},1,8000); const e=nw[0]||{}; const rows=(e.rows||[]).map(r=>(r.cells||r).map(c=>c&&typeof c==='object'?c.v:c));
const ok=pd&&nT('/api/clip-file')===n0&&nw.length===1&&e.type==='table-obj'&&rows.length===2&&rows[0][0]==='엑셀 가';
window.__R['/api/clip-file']={ok:false,reason:'nomatch'}; const back=await undoTo(ids0);
return (ok&&back)||J({pd,calls:nT('/api/clip-file')-n0,nw:nw.map(e=>e.type),rows,back});"""),
    ("D3a 받아 올 그림 기준(NexaClip.pastePics - 세 화면 공용) → 실물 Word = [data: 하나] · 옛 Word = [file://…clip_image002] · 웹 HTML 의 data: = [] · PowerPoint HTML 의 data: = [] · Excel HTML = [] (웹 · PowerPoint · Excel 은 전과 같은 길)",
     r"""const P=(h)=>NexaClip.pastePics(h); const a=P(WR), b=P(WH), c=P(WEBH), d=P(PPTDH), e=P(XH);
const ok=a.length===1&&/^data:image\/png;base64,/.test(a[0])&&J(b)===J([IMG2])&&c.length===0&&d.length===0&&e.length===0;
return ok||J({word:a.map(x=>x.slice(0,40)),old:b,web:c.map(x=>x.slice(0,40)),ppt:d.map(x=>x.slice(0,40)),xl:e});"""),
    ("D3b 슬라이드 웹 HTML(글 + data: 그림 · Word 아님) Ctrl+V → /api/clip-file 0번 · Word 그림 받기 길을 타지 않음(전과 같은 길) - 결과 요소는 기록",
     r"""await goS(2); await esc(); const n0=nT('/api/clip-file'), i0=nI(); const ids0=ids(); const pd=await pasteEv({p:WEBP,h:WEBH},document.body); await until(()=>newEls(ids0).length>=1,6000); await w(1200);
const nw=newEls(ids0); const r={pd,clipFile:nT('/api/clip-file')-n0,ups:nI()-i0,nw:nw.map(e=>({type:e.type,text:e.text&&strip(e.text),src:e.src}))}; const back=await undoTo(ids0);
return (pd&&r.clipFile===0&&nw.length>=1&&back)||J({...r,back});"""),
    ("PG-175a 슬라이드 글 편집 중 tx1 전체 고름 · Ctrl+C → 기본 동작 막음 · text/html 에 <i>기울임 · <b>굵게 · <u>밑줄 · color:#FF0000 빨강 · text/plain = '가 기울임 굵게 밑줄 빨강 끝' · 글 · HTML 에 U+200B/U+200A 없음 · 표기(** __ [[) 없음 · 덱 그대로",
     r"""await goS(1); const t0=EL('tx1').text; const st=await edStart('tx1'); if(!st) return 'no edit'; await edSel(0); const c=await edCopy('copy'); const ended=await edEnd(); sessionStorage.setItem('zc21_175',J(c));
const H=c.h||'';
const ok=c.pd&&/<i>[^<]*기울임/.test(H)&&/<b>[^<]*굵게/.test(H)&&/<u>[^<]*밑줄/.test(H)&&/color:\s*#ff0000/i.test(H)&&H.includes('빨강')&&c.p==='가 기울임 굵게 밑줄 빨강 끝'&&zw(c.p)===0&&zw(H)===0&&!/\*\*|__|\[\[/.test(c.p)&&ended&&EL('tx1').text===t0;
return ok||J({pd:c.pd,p:c.p,zwP:zw(c.p),zwH:zw(H),h:H.slice(0,900),ended,t:EL('tx1').text});"""),
    ("PG-175b 표기를 막은 글자가 든 tx(별*U+200A표 · 가U+200B*기울*U+200B나) 편집 중 전체 Ctrl+C → 글 = '별*표 가기울나' · 글 · HTML 에 U+200B/U+200A 없음 · HTML <i>기울",
     r"""await goS(1); const st=await edStart('txz'); if(!st) return 'no edit'; const L0=edLine(); await edSel(0); const c=await edCopy('copy'); await edEnd(); const H=c.h||'';
const ok=c.pd&&c.p==='별*표 가기울나'&&zw(c.p)===0&&zw(H)===0&&/<i>[^<]*기울/.test(H);
return ok||J({pd:c.pd,line:L0,p:c.p,zwP:zw(c.p),zwH:zw(H),h:H.slice(0,700)});"""),
    ("PG-175c 글 편집 중 txc '자를 기울 글' 의 '기울'(기울임)만 고름 · Ctrl+X → 같은 길(HTML <i>기울 · 글 '기울' · 폭 없는 글자 없음) · 편집을 마치면 요소 글에서 '기울' 이 빠짐 · 실행 취소로 제자리",
     r"""await goS(1); const t0=EL('txc').text; const st=await edStart('txc'); if(!st) return 'no edit'; const L=edLine(); const i=L.t.indexOf('기울'); await edSel(i,i+2); const c=await edCopy('cut'); await edEnd(); const t1=(EL('txc')||{}).text; const H=c.h||'';
const ok=c.pd&&c.p==='기울'&&/<i>[^<]*기울/.test(H)&&zw(c.p)===0&&zw(H)===0&&!strip(t1).includes('기울')&&strip(t1).includes('자를');
let k=0; while(k<3&&(EL('txc')||{}).text!==t0){await undo();k++;} const back=(EL('txc')||{}).text===t0;
return (ok&&back)||J({pd:c.pd,line:L,p:c.p,h:H.slice(0,500),t1,back});"""),
    ("PG-175d 왕복 - PG-175a 복사를 같은 슬라이드 캔버스에 Ctrl+V(편집 아님) → 새 글 상자 = '가 *기울임* **굵게** __밑줄__ [[#FF0000|빨강]] 끝'(폭 없는 글자 빼고 견줌) · 실행 취소",
     r"""await goS(1); await esc(); const c=JSON.parse(sessionStorage.getItem('zc21_175')||'null'); if(!c) return 'PG-175a 복사 없음';
const {pd,nw,ids0}=await pasteWait({p:c.p,h:c.h},1,8000); const e=nw[0]||{};
const ok=pd&&nw.length===1&&e.type==='text'&&rich4(e.text)&&strip(e.text).replace(/\*\*|__|\*|\[\[#FF0000\||\]\]/gi,'')==='가 기울임 굵게 밑줄 빨강 끝';
const back=await undoTo(ids0); return (ok&&back)||J({pd,nw:nw.map(e=>({type:e.type,text:e.text})),back});"""),
    ("PG-175e 왕복(0.25.223 PG-182 - 글 편집 중 Ctrl+V 도 서식째) - PG-175a 복사를 같은 슬라이드의 다른 글 상자 tx2('받을 곳') 글 편집 중 끝에 Ctrl+V → tx2 글에 서식(*기울임* · **굵게** · __밑줄__ · [[#FF0000|빨강]])이 살아 있음 · 실행 취소",
     r"""await goS(1); const c=JSON.parse(sessionStorage.getItem('zc21_175')||'null'); if(!c) return 'PG-175a 복사 없음'; const t0=EL('tx2').text;
const st=await edStart('tx2'); if(!st) return 'no edit'; await edSel(edLine().t.length,edLine().t.length); const ed=S.editing.ed, tg=ed.querySelector('[data-id]')||ed;
const dt=new DataTransfer(); dt.setData('text/plain',c.p); dt.setData('text/html',c.h); const ev=CE('paste',dt,tg); let bi=null;
if(!ev.defaultPrevented){const b=new InputEvent('beforeinput',{inputType:'insertFromPaste',dataTransfer:dt,bubbles:true,cancelable:true}); tg.dispatchEvent(b); bi=b.defaultPrevented;}
await w(600); const runs=J(S.editing.rich.blocks.map(b=>b.runs)); await edEnd(); const t1=(EL('tx2')||{}).text;
const ok=strip(t1).startsWith('받을 곳')&&rich4(t1);
let k=0; while(k<3&&(EL('tx2')||{}).text!==t0){await undo();k++;} const back=(EL('tx2')||{}).text===t0;
return (ok&&back)||J({ok,pd:ev.defaultPrevented,bi,runs:runs.slice(0,600),t1,back});"""),
    ("(쪽 끝) 늦춰 저장이 끝날 때까지 기다림", r"""const ok=await until(()=>!S.dirty,15000); return ok?true:'dirty 가 풀리지 않음';"""),
]
# 새로 연 창(PPT 상태 처음) - 다른 기기 판정
SL2 = [
    ("F17g 다른 기기로 본 뒤 - 새 창에서 PowerPoint 도형(PNG + 글) Ctrl+V 세 번 · 응답 nomatch(그때마다 그림 · 실행 취소) → Ctrl+Alt+V 의 '개체로' 꺼짐 · 까닭 = 'PowerPoint 고유 형식은 서버 PC 에서 편집할 때만 읽힙니다 - …' · /api/clip-paste 를 더 부르지 않음",
     r"""await goS(2); await esc(); window.__R['/api/clip-paste']={ok:false,reason:'nomatch'}; const seq=[];
for(let i=0;i<3;i++){const ids0=ids(); const pd=await pasteEv({p:PPTP,h:PPTH,f:[await pngFile()]},document.body); await until(()=>newEls(ids0).length>=1,8000); await w(400); seq.push({pd,nw:newEls(ids0).map(e=>e.type)}); let k=0; while(k<3&&J(ids())!==J(ids0)){await undo();k++;}}
const n0=nT('/api/clip-paste'); rdSet({'text/html':PPTH,'text/plain':PPTP,'image/png':await mkPng(40,30)}); altV(); const op=await until(()=>dlg(),4000); const bp=btnOf('ppt'), off=offBtns(); await closeDlg();
const ok=seq.every(s=>s.pd&&J(s.nw)===J(['image']))&&!!op&&bp&&bp.dis&&bp.t===KO.pptIn&&off.length===1&&off[0].v==='ppt'&&nT('/api/clip-paste')===n0;
window.__R['/api/clip-paste']={ok:false,reason:'none'}; return ok||J({seq,op:!!op,bp,off,calls:nT('/api/clip-paste')-n0});"""),
    ("(쪽 끝) 늦춰 저장이 끝날 때까지 기다림", r"""const ok=await until(()=>!S.dirty,15000); return ok?true:'dirty 가 풀리지 않음';"""),
]

# ---------------------------------------------------------------- 페이지
PG_HELP = COMMON + r"""
const downC=async(id)=>{const el=oe(id); if(!el) return false; const r=el.getBoundingClientRect(); await down(el,{clientX:r.left+r.width/2,clientY:r.top+r.height/2}); return true;};
const objSel=(id)=>!!(oe(id)&&oe(id).classList.contains('nx-sel'));
const bT=(id)=>{const b=B().find(x=>x.id===id); return b?runsT(b):null;};
const undoB=async(b0)=>{let k=0; while(k<4&&J(B())!==b0){await undo();k++;} return J(B())===b0;};
const imgN=()=>B().filter(b=>b.type==='image').length+B().reduce((n,b)=>n+(b.runs||[]).filter(r=>r.img).length,0);
const edHasSel=()=>{const s=getSelection(); return !!(s&&s.rangeCount&&q('#ed')&&q('#ed').contains(s.anchorNode));};
// 개체 누르기 - 실제 마우스 누름은 문서 선택을 누른 곳(본문 밖)으로 옮긴다. 합성 pointerdown 은 선택을 그대로 두므로 그 몫(선택 비우기)을 따라 한다(run1: 비우지 않으면 본문 캐럿이 남아 F20 길을 타지 않음)
const pressObj=async(id)=>{await downC(id); getSelection().removeAllRanges(); await w(200);};
"""
PG_KO = [
    ("(info) 화면 언어 - navigator.language · I18N.effective · 번역 범위(data-i18n-scope)",
     r"""return J({nav:navigator.language,eff:window.I18N&&I18N.effective(),lang:window.I18N&&I18N.lang(),scope:document.documentElement.getAttribute('data-i18n-scope'),ls:localStorage.getItem('nexa-lang')});"""),
    ("D3c 페이지 실물 꼴 Word 글 + 그림(data:) Ctrl+V(회귀) → 본문에 문단 '그림 위 글' · 그림이 들어감(그림 블록 또는 글자처럼 놓인 그림 하나 늘어남 · 새로 올린 assets/images/… · 파일 이름은 따지지 않음) · /api/clip-file 0번 · 실행 취소",
     r"""await esc(); await caretIn('p03',0); const b0=J(B()); const n0=nT('/api/clip-file'), i0=nI(), g0=imgN();
const pd=await pasteEv({p:WRP,h:WR}); await until(()=>imgN()>g0,6000); await w(400);
const srcs=[...B().filter(b=>b.type==='image').map(b=>b.src),...B().flatMap(b=>(b.runs||[]).filter(r=>r.img).map(r=>r.img.src))];
const ok=pd&&imgN()-g0===1&&nT('/api/clip-file')===n0&&nI()-i0===1&&srcs.some(s=>NEWPIC.test(s||'')&&s!=='assets/images/t.png')&&B().some(b=>b.type==='p'&&runsT(b).includes('그림 위 글'));
const back=await undoB(b0); return (ok&&back)||J({pd,img:imgN()-g0,clipFile:nT('/api/clip-file')-n0,ups:nI()-i0,blocks:B().map(b=>b.type+':'+(b.src||runsT(b))),back});"""),
    ("D3d 페이지 웹 HTML(글 + data: 그림) Ctrl+V(회귀 - 페이지는 전에도 웹 data: 를 올렸다) → 그림 하나 늘어남 · /api/image 1번 · /api/clip-file 0번 · '웹 글 앞' · '웹 글 뒤' 문단 · 실행 취소",
     r"""await esc(); await caretIn('p03',0); const b0=J(B()); const n0=nT('/api/clip-file'), i0=nI(), g0=imgN();
const pd=await pasteEv({p:WEBP,h:WEBH}); await until(()=>imgN()>g0,6000); await w(400); const tx=btext();
const ok=pd&&imgN()-g0===1&&nI()-i0===1&&nT('/api/clip-file')===n0&&tx.includes('웹 글 앞')&&tx.includes('웹 글 뒤');
const back=await undoB(b0); return (ok&&back)||J({pd,img:imgN()-g0,ups:nI()-i0,clipFile:nT('/api/clip-file')-n0,tx,back});"""),
    ("F18d 페이지 옛 꼴 Word 글 + 그림 Ctrl+V(회귀) → /api/clip-file 한 번(urls=[clip_image002]) · 본문에 문단 '그림 위 글' + 그림 블록(src assets/images/t.png) · 실행 취소",
     r"""await esc(); await caretIn('p03',0); const b0=J(B()); window.__R['/api/clip-file']=(b)=>({ok:true,srcs:{[IMG2]:'assets/images/t.png'}}); const n0=nT('/api/clip-file');
const pd=await pasteEv({p:WP,h:WH}); await until(()=>B().some(b=>b.type==='image'&&b.src==='assets/images/t.png'),6000); await w(300); const bb=lastT('/api/clip-file')||{};
const ok=pd&&nT('/api/clip-file')-n0===1&&J(bb.urls)===J([IMG2])&&B().some(b=>b.type==='p'&&runsT(b)==='그림 위 글')&&B().some(b=>b.type==='image'&&b.src==='assets/images/t.png');
window.__R['/api/clip-file']={ok:false,reason:'nomatch'}; const back=await undoB(b0);
return (ok&&back)||J({pd,calls:nT('/api/clip-file')-n0,bb,blocks:B().map(b=>b.type+':'+(b.src||runsT(b))),back});"""),
    ("F20a 페이지 p02 '둘째 문단' 의 2 자리에 캐럿 → 개체 PR 누름(골라짐 · 본문 캐럿 없음) → 글 '끼움' Ctrl+V(대상 body) → 기본 동작 막음 · p02 = '둘째끼움 문단' · 개체 고르기 풀림 · 알림 = '개체를 고른 채라 본문의 마지막 커서 자리에 붙였습니다' · 실행 취소",
     r"""await esc(); await caretIn('p02',2); await w(300); const b0=J(B()); await pressObj('PR'); const s1=objSel('PR'), c1=edHasSel(); clrT();
const pd=await pasteEv({p:'끼움'},document.body); await until(()=>bT('p02')!=='둘째 문단',4000); await w(300); const t=bT('p02'), tst=toastT(), s2=objSel('PR');
const ok=s1&&!c1&&pd&&t==='둘째끼움 문단'&&tst===KO.f20&&!s2&&J(B().map(b=>b.id))===J(JSON.parse(b0).map(b=>b.id));
const back=await undoB(b0); return (ok&&back)||J({s1,c1,pd,t,tst,s2,back});"""),
    ("F20b 페이지 p03 앞에 캐럿 → 개체 PR 누름 → 웹 HTML '<b>굵은</b> 글' Ctrl+V → p03 = '굵은 글셋째 문단'(run '굵은' 굵게) · 알림 한 줄 · 실행 취소",
     r"""await esc(); await caretIn('p03',0); await w(300); const b0=J(B()); await pressObj('PR'); const s1=objSel('PR'); clrT();
const pd=await pasteEv({p:'굵은 글',h:'<meta charset="utf-8"><b>굵은</b> 글'},document.body); await until(()=>J(B())!==b0,4000); await w(400); const tst=toastT();
const all=B().filter(b=>b.type==='p'), hit=all.find(b=>runsT(b).includes('굵은'))||{}, rb=(hit.runs||[]).find(r=>String(r.t).includes('굵은'))||{};
const ok=s1&&pd&&runsT(hit).startsWith('굵은 글')&&rb.b===true&&tst===KO.f20&&!objSel('PR');
const back=await undoB(b0); return (ok&&back)||J({s1,pd,blocks:all.map(b=>({id:b.id,runs:b.runs})),tst,back});"""),
    ("F20c 개체 PR 고른 채 그림만(PNG) Ctrl+V → F20 이 가로채지 않음(알림 '개체를 고른 채라…' 없음 · 본문 글자 그대로 · 그림 하나 들어감 · /api/clip-paste 먼저 물음 = 그림 받기 길) · 실행 취소",
     r"""await esc(); await caretIn('p02',1); await w(300); const b0=J(B()), tx0=btext(); await pressObj('PR'); const s1=objSel('PR'); clrT(); window.__R['/api/clip-paste']={ok:false,reason:'none'}; const n0=nT('/api/clip-paste'), i0=imgN();
const pd=await pasteEv({f:[await pngFile()]},document.body); await w(1500); const tst=toastT(), i1=imgN(), txNow=btext();
const flat=(s)=>String(s).replace(/\|/g,'');  // 그림 블록이 캐럿 자리에서 문단을 나눌 수 있다(run2) - 글자는 그대로인지만 본다
const ok=s1&&!tst.includes('개체를 고른 채라')&&flat(btext())===flat(tx0)&&i1===i0+1&&nT('/api/clip-paste')-n0===1;
const back=await undoB(b0); return (ok&&back)||J({s1,pd,tst,txNow,tx0,cp:nT('/api/clip-paste')-n0,i0,i1,back});"""),
    ("(info) F20c' 개체 PR 고른 채 그림만 Ctrl+V 의 결과(그림이 들어갔는가 · 알림 글) - 전 동작 기록",
     r"""await esc(); await caretIn('p02',1); await w(300); const b0=J(B()); await pressObj('PR'); clrT(); const i0=imgN(), o0=O().length;
const pd=await pasteEv({f:[await pngFile()]},document.body); await w(1800); const r={pd,img:imgN()-i0,obj:O().length-o0,tst:toastT(),sel:objSel('PR')}; await undoB(b0); return J(r);"""),
    ("F20d 개체 PR 고른 채 Ctrl+C → Ctrl+V(nexa 개체 복사) → 전처럼 개체 하나 더(글 '페이지 도형') · F20 알림 없음 · 본문 글 그대로 · 실행 취소",
     r"""await esc(); await caretIn('p02',1); await w(300); const b0=J(B()), tx0=btext(), o0=J(O().map(o=>o.id)); await pressObj('PR'); const c=await copyEv(); clrT();
const pd=await pasteEv(c,document.body); await until(()=>O().length>JSON.parse(o0).length,5000); await w(400); const nw=O().filter(o=>!JSON.parse(o0).includes(o.id)), tst=toastT();
const ok=c.pd&&pd&&nw.length===1&&(nw[0].blocks||[]).map(runsT).join('')==='페이지 도형'&&!tst.includes('개체를 고른 채라')&&btext()===tx0;
let k=0; while(k<4&&J(O().map(o=>o.id))!==o0){await undo();k++;} const back=J(O().map(o=>o.id))===o0&&J(B())===b0;
return (ok&&back)||J({cpd:c.pd,pd,nw,tst,txSame:btext()===tx0,back});"""),
    ("PG-175f 슬라이드 글 편집 복사(PG-175a)를 페이지 p05 끝에 Ctrl+V → run '기울임' i:true · '굵게' b:true · '밑줄' u:true · '빨강' c #FF0000 · 본문 글에 U+200B/U+200A 없음 · 실행 취소",
     r"""const c=JSON.parse(sessionStorage.getItem('zc21_175')||'null'); if(!c) return 'PG-175a 복사 없음'; await esc(); await caretIn('p05',5); const b0=J(B());
const pd=await pasteEv({p:c.p,h:c.h}); await until(()=>J(B())!==b0,4000); await w(400); const rs=B().flatMap(b=>b.runs||[]); const R=(t)=>rs.find(r=>String(r.t).includes(t))||{};
const ok=pd&&R('기울임').i===true&&!R('기울임').b&&R('굵게').b===true&&R('밑줄').u===true&&up(R('빨강').c)==='#FF0000'&&zw(btext())===0;
const back=await undoB(b0); return (ok&&back)||J({pd,runs:B().filter(b=>J(b).includes('기울임')).map(b=>b.runs),back});"""),
    ("F13a 페이지 그림(PNG) Ctrl+V · /api/clip-paste 응답 {empty, skipped:['차트']} → 그림 블록 하나 · 알림 '그림을 넣었습니다' 뒤에 '차트는 그림으로 넣었습니다 - 이 화면에는 차트 개체가 없습니다' · 두 번째 붙여도 또 알림 · 실행 취소",
     r"""await esc(); await caretIn('p02',0); const b0=J(B()); window.__R['/api/clip-paste']={ok:false,reason:'empty',skipped:['차트']}; const seq=[];
for(let i=0;i<2;i++){clrT(); const i0=imgN(); const pd=await pasteEv({f:[await pngFile()]}); const t=await toastWait(/차트는 그림으로/,5000); seq.push({pd,img:imgN()-i0,t}); await caretIn('p02',0);}
const ok=seq.every(s=>s.pd&&s.img===1&&s.t===KO.chart);
window.__R['/api/clip-paste']={ok:false,reason:'none'}; const back=await undoB(b0); return (ok&&back)||J({seq,back});"""),
    ("F13b 페이지 그림 Ctrl+V · 응답 {empty, skipped:[]} → 그림만 · 차트 알림 없음 · 실행 취소",
     r"""await esc(); await caretIn('p02',0); const b0=J(B()); window.__R['/api/clip-paste']={ok:false,reason:'empty',skipped:[]}; clrT(); const i0=imgN();
const pd=await pasteEv({f:[await pngFile()]}); await until(()=>imgN()>i0,5000); await w(1000); const t=toastT(), n=imgN()-i0;
window.__R['/api/clip-paste']={ok:false,reason:'none'}; const back=await undoB(b0); return (pd&&n===1&&!/차트는 그림으로/.test(t)&&back)||J({pd,n,t,back});"""),
    ("PG-172a 한국어(기본) 페이지 본문 Ctrl+Alt+V(표) → 창 제목 '골라 붙여넣기' · 항목 '표로' · '그림으로' 없음 · '글로' 한국어 그대로 · 닫기",
     r"""await esc(); await caretIn('p02',0); rdSet({'text/html':TH,'text/plain':TT}); altV(); const op=await until(()=>dlg(),4000); await w(300); const h3=(q('.nxc-back h3')||{}).textContent, bd=btnOf('default'), bt=btnOf('text'); const closed=await closeDlg();
const ok=!!op&&I18N.effective()==='ko'&&h3==='골라 붙여넣기'&&bd&&bd.l==='표로'&&bt&&bt.l==='글로'&&closed;
return ok||J({op:!!op,eff:I18N.effective(),h3,bd,bt,closed});"""),
    ("(쪽 끝) 늦춰 저장이 끝날 때까지 기다림", r"""await until(()=>!S.dirty,8000); return true;"""),
]
PG_NC = [
    # 새로 연 페이지도 본문 편집기가 열 때 캐럿을 둔다(run1: 열자마자 #ed 에 선택이 있음) - 그 자리가 '마지막 캐럿 자리'다. 열 때 캐럿이 없으면 본문 끝 문단의 끝
    ("F20e 새로 연 페이지(직접 캐럿을 둔 적 없음) · 개체 PR 누름 → 글 '끝에' Ctrl+V → 열 때의 캐럿 자리(없으면 본문 끝 문단 p05 의 끝)에 붙음 · 알림 한 줄 · 실행 취소",
     r"""await esc(); const s0=E.ed.selection(), b0=J(B()); const at=s0?{id:s0.f.id,off:s0.f.off}:{id:'p05',off:bT('p05').length}; const t0=bT(at.id); await pressObj('PR'); const s1=objSel('PR'); clrT();
const pd=await pasteEv({p:'끝에'},document.body); await until(()=>J(B())!==b0,4000); await w(300); const tst=toastT(); const where=B().filter(b=>b.type==='p').map(b=>b.id+':'+runsT(b));
const ok=s1&&pd&&bT(at.id)===t0.slice(0,at.off)+'끝에'+t0.slice(at.off)&&tst===KO.f20;
const back=await undoB(b0); return (ok&&back)||J({s0,at,s1,pd,where,tst,back});"""),
    ("(쪽 끝) 늦춰 저장이 끝날 때까지 기다림", r"""await until(()=>!S.dirty,8000); return true;"""),
]
PG_EN = [
    ("PG-172b 영어 페이지(?lang=en) 본문 Ctrl+Alt+V(표) → 창 제목 'Paste special' · '표로' = 'As a table' · '글로' = 'As text' · 창에 한글 없음 · 본문 문단 '닫기'(사전 낱말)는 그대로",
     r"""await esc(); await caretIn('p02',0); rdSet({'text/html':TH,'text/plain':TT}); altV(); const op=await until(()=>dlg(),4000); await w(400); const h3=(q('.nxc-back h3')||{}).textContent, bd=btnOf('default'), bt=btnOf('text'), dt=dlgText(); const closed=await closeDlg();
const p04=(q('#ed [data-id="p04"]')||{}).textContent;
const ok=!!op&&I18N.effective()==='en'&&h3==='Paste special'&&bd&&bd.l==='As a table'&&bt&&bt.l==='As text'&&!hasKo(dt)&&closed&&p04==='닫기'&&bT('p04')==='닫기';
return ok||J({op:!!op,eff:I18N.effective(),h3,bd,bt,dt:dt.slice(0,400),closed,p04});"""),
    ("PG-172c 영어 페이지 F20(개체 고른 채 글 붙이기) → 알림 = 'Objects were selected, so it was pasted at the last cursor position in the body' · 붙인 글 '닫기'(사전 낱말)는 본문에 한국어 그대로 · 실행 취소",
     r"""await esc(); await caretIn('p02',2); await w(300); const b0=J(B()); await pressObj('PR'); clrT();
const pd=await pasteEv({p:'닫기'},document.body); await until(()=>bT('p02')!=='둘째 문단',4000); await w(400); const tst=toastT(), t=bT('p02'), dom=(q('#ed [data-id="p02"]')||{}).textContent;
const ok=pd&&tst===EN.f20&&t==='둘째닫기 문단'&&dom==='둘째닫기 문단'; const back=await undoB(b0);
return (ok&&back)||J({pd,tst,t,dom,back});"""),
    ("PG-172d 영어 페이지 F13 → 알림 'Inserted the picture' 뒤 'The chart was inserted as a picture - this screen has no chart objects' · 실행 취소",
     r"""await esc(); await caretIn('p02',0); const b0=J(B()); window.__R['/api/clip-paste']={ok:false,reason:'empty',skipped:['차트']}; clrT(); const seen=[]; const mo=new MutationObserver(()=>{const t=toastT(); if(t&&seen[seen.length-1]!==t) seen.push(t);}); mo.observe(q('#toast'),{childList:true,characterData:true,subtree:true});
const pd=await pasteEv({f:[await pngFile()]}); const t=await toastWait(/chart was inserted/,5000); mo.disconnect();
const ok=pd&&t===EN.chart&&seen.includes(EN.pic1)&&!seen.some(hasKo);
window.__R['/api/clip-paste']={ok:false,reason:'none'}; const back=await undoB(b0); return (ok&&back)||J({pd,t,seen,back});"""),
    ("(쪽 끝) 늦춰 저장이 끝날 때까지 기다림", r"""await until(()=>!S.dirty,8000); return true;"""),
]

# ---------------------------------------------------------------- 시트
SH_HELP = COMMON + r"""
const snap=()=>J({c:sh().cells,d:DR()});
const undoTo=async(s0)=>{let k=0;while(k<6&&snap()!==s0){await undo();k++;}return snap()===s0;};
const bigCopy=async()=>{ED().focus(); X.selectRange(X.clampRange({r1:0,c1:0,r2:100,c2:30})); await w(200); const g=S.sel, n=(g.r2-g.r1+1)*(g.c2-g.c1+1); const c=await copyEv('copy',ED()); await w(700); return {n,pd:c.pd};};
const tdOf=(r,c)=>q('td[data-r="'+r+'"][data-c="'+c+'"]');
"""
SH_KO = [
    ("F18h 실물 꼴(0.25.222 D1) 시트 B2 에서 Word 글 + 그림(data:) Ctrl+V → B2 '그림 위 글' · B3 '그림 자리'(앞 빈칸 없음) · 떠 있는 그림 하나(새로 올린 assets/images/…) · /api/image 1번 · /api/clip-file 0번 · 실행 취소",
     r"""await focusG(1,1); const s0=snap(), d0=DID(); const n0=nT('/api/clip-file'), i0=nI(); clrT();
const pd=await pasteEv({p:WRP,h:WR},ED()); await until(()=>newDr(d0).length>=1,6000); await w(500); const nw=newDr(d0), d=nw[0]||{}, tst=toastT();
const ok=pd&&cv('B2')==='그림 위 글'&&cv('B3')==='그림 자리'&&nw.length===1&&d.type==='image'&&NEWPIC.test(d.src||'')&&d.src!=='assets/images/t.png'&&nI()-i0===1&&nT('/api/clip-file')===n0;
const back=await undoTo(s0); return (ok&&back)||J({pd,b2:cv('B2'),b3:cv('B3'),b4:cv('B4'),c2:cv('C2'),nw,ups:nI()-i0,clipFile:nT('/api/clip-file')-n0,tst,back});"""),
    ("D3e 시트 B2 에서 Word 글 + 그림 · 문단 안에 탭('탭<tab>안 글') Ctrl+V → 열로 나뉘지 않고 한 칸(B2 에 '탭' · '안 글' 모두 · C2 비어 있음 - PG-179 규칙 · 의도된 변화) · 그림 하나 · 실행 취소",
     r"""await focusG(1,1); const s0=snap(), d0=DID();
const pd=await pasteEv({p:WTBP,h:WTB},ED()); await until(()=>newDr(d0).length>=1,6000); await w(500); const b2=String(cv('B2')==null?'':cv('B2')), c2=cv('C2'), b3=cv('B3');
const ok=pd&&b2.includes('탭')&&b2.includes('안 글')&&(c2==null||c2==='')&&newDr(d0).length===1;
const back=await undoTo(s0); return (ok&&back)||J({pd,b2,c2,b3,nw:newDr(d0),back});"""),
    ("F18e 시트 A6 에서 Word 글 + 그림 Ctrl+V · /api/clip-file 응답 srcs → A6 = '그림 위 글' · 떠 있는 그림 하나(at A6 · src assets/images/t.png) · 알림 '그림 1개를 A6 에 넣었습니다 - …' · 실행 취소",
     r"""await focusG(5,0); const s0=snap(), d0=DID(); window.__R['/api/clip-file']=(b)=>({ok:true,srcs:{[IMG2]:'assets/images/t.png'}}); const n0=nT('/api/clip-file'); clrT();
const pd=await pasteEv({p:WP,h:WH},ED()); await until(()=>newDr(d0).length>=1,6000); await w(400); const nw=newDr(d0), d=nw[0]||{}, b=lastT('/api/clip-file')||{}, tst=toastT();
const ok=pd&&cv('A6')==='그림 위 글'&&nT('/api/clip-file')-n0===1&&J(b.urls)===J([IMG2])&&HEX.test(b.text||'')&&nw.length===1&&d.type==='image'&&d.src==='assets/images/t.png'&&d.at==='A6'&&/^그림 1개를 A6 에 넣었습니다 - /.test(tst);
window.__R['/api/clip-file']={ok:false,reason:'nomatch'}; const back=await undoTo(s0); return (ok&&back)||J({pd,a6:cv('A6'),calls:nT('/api/clip-file')-n0,b,nw,tst,back});"""),
    ("F18f 시트 같은 Word 글 + 그림 · /api/clip-file nomatch → A6 = '그림 위 글' · 그림 없음 · 알림 '그림 1개는 가져오지 못했습니다(다른 기기의 클립보드 · 지원하지 않는 형식) - 그림만 따로 복사해 붙이세요' · 실행 취소",
     r"""await focusG(5,0); const s0=snap(), d0=DID(); window.__R['/api/clip-file']={ok:false,reason:'nomatch'}; const n0=nT('/api/clip-file'); clrT();
const pd=await pasteEv({p:WP,h:WH},ED()); const tst=await toastWait(/가져오지 못했습니다/,5000); await w(300);
const ok=pd&&cv('A6')==='그림 위 글'&&nT('/api/clip-file')-n0===1&&newDr(d0).length===0&&tst===KO.lost1;
const back=await undoTo(s0); return (ok&&back)||J({pd,a6:cv('A6'),calls:nT('/api/clip-file')-n0,nw:newDr(d0),tst,back});"""),
    ("F18g 시트 Excel HTML(표 + file:// 그림) Ctrl+V → 옛 길(/api/clip-file 안 부름 · 그림 없음) · A6 = '엑셀 가' · 실행 취소",
     r"""await focusG(5,0); const s0=snap(), d0=DID(); window.__R['/api/clip-file']=(b)=>({ok:true,srcs:{[IMG2]:'assets/images/t.png'}}); const n0=nT('/api/clip-file');
const pd=await pasteEv({p:XP,h:XH},ED()); await w(1200);
const ok=pd&&nT('/api/clip-file')===n0&&newDr(d0).length===0&&cv('A6')==='엑셀 가';
window.__R['/api/clip-file']={ok:false,reason:'nomatch'}; const back=await undoTo(s0); return (ok&&back)||J({pd,calls:nT('/api/clip-file')-n0,a6:cv('A6'),nw:newDr(d0),back});"""),
    ("F13c 시트 B5 에서 그림(PNG) Ctrl+V · 응답 {empty, skipped:['차트']} → 떠 있는 그림 하나 · 알림 '차트는 그림으로 넣었습니다 - 이 화면에는 차트 개체가 없습니다' · 실행 취소",
     r"""await focusG(8,1); const s0=snap(), d0=DID(); window.__R['/api/clip-paste']={ok:false,reason:'empty',skipped:['차트']}; clrT();
const pd=await pasteEv({f:[await pngFile()]},ED()); const t=await toastWait(/차트는 그림으로/,5000); await w(200); const nw=newDr(d0);
const ok=pd&&nw.length===1&&nw[0].type==='image'&&t===KO.chart; window.__R['/api/clip-paste']={ok:false,reason:'none'};
const back=await undoTo(s0); return (ok&&back)||J({pd,nw,t,back});"""),
    ("F25a 시트 2×2 복사 → 큰 범위 알림 없음",
     r"""ED().focus(); X.selectRange({r1:0,c1:0,r2:1,c2:1}); await w(200); clrT(); const c=await copyEv('copy',ED()); await w(700); const t=toastT();
return (c.pd&&!/범위가 커서/.test(t))||J({pd:c.pd,t});"""),
    ("F25b 그림 끔(nexa-clipPng 0) + 고유 형식 끔(nexa-clipNative 0) · 101행 × 31열(3131칸) 복사 → 알림 없음(그 형식을 원래 안 싣는다)",
     r"""localStorage.setItem('nexa-clipPng','0'); localStorage.setItem('nexa-clipNative','0'); clrT(); const r=await bigCopy(); const t=toastT(); localStorage.removeItem('nexa-clipNative');
return (r.pd&&r.n>3000&&!/범위가 커서/.test(t))||J({r,t});"""),
    ("F25c 그림 켬 · 3131칸 복사 → 알림 '범위가 커서 그림 · PowerPoint 표 형식은 싣지 않았습니다 - …' 한 번 · 같은 창에서 다시 복사 → 알림 없음 · 그림 설정 되돌림(끔)",
     r"""localStorage.removeItem('nexa-clipPng'); localStorage.removeItem('nexa-clipNative'); clrT(); const r1=await bigCopy(); const t1=await toastWait(/범위가 커서/,3000);
clrT(); const r2=await bigCopy(); await w(600); const t2=toastT(); localStorage.setItem('nexa-clipPng','0'); await focusG(0,0);
return (r1.pd&&r1.n>3000&&t1===KO.bigPic&&r2.pd&&!/범위가 커서/.test(t2))||J({r1,t1,r2,t2});"""),
    ("PG-172e 한국어(기본) 시트 - 링크 칸 B5(=HYPERLINK('#없는탭!A1 · 닫기')) Ctrl+누름 → 알림 '찾을 수 없는 링크 대상: #없는탭!A1 · 닫기' 그대로",
     r"""await focusG(0,0); clrT(); const td=tdOf(4,1); if(!td) return 'no B5'; td.dispatchEvent(new MouseEvent('mousedown',{bubbles:true,cancelable:true,button:0,ctrlKey:true})); window.dispatchEvent(new MouseEvent('mouseup',{bubbles:true}));
const t=await toastWait(/링크 대상/,3000); return (I18N.effective()==='ko'&&t==='찾을 수 없는 링크 대상: #없는탭!A1 · 닫기')||J({eff:I18N.effective(),t});"""),
    ("(쪽 끝) 늦춰 저장이 끝날 때까지 기다림", r"""await until(()=>!S.dirty,8000); return true;"""),
]
SH_EN = [
    ("PG-172f 영어 시트(?lang=en) 칸 Ctrl+Alt+V(표) → 창 제목 'Paste special' · 창에 한글 없음 · 셀 A2 '닫기'(사전 낱말) 화면 글 그대로",
     r"""await focusG(0,0); rdSet({'text/html':TH,'text/plain':TT}); altV(ED()); const op=await until(()=>dlg(),4000); await w(400); const h3=(q('.nxc-back h3')||{}).textContent, dt=dlgText(); const closed=await closeDlg(); await focusG(0,0);
const a2=(tdOf(1,0)||{}).textContent;
const ok=!!op&&I18N.effective()==='en'&&h3==='Paste special'&&!hasKo(dt)&&closed&&a2==='닫기'&&cv('A2')==='닫기';
return ok||J({op:!!op,eff:I18N.effective(),h3,dt:dt.slice(0,400),closed,a2});"""),
    ("PG-172g 영어 시트 F18 성공 → 알림 'Inserted 1 picture(s) at A6 - drag to move · corners to resize · Delete to remove' · 실패 → 'Could not bring in 1 picture(s) (clipboard of another device · unsupported format) - copy the pictures separately and paste them' · 칸 글 '그림 위 글' 그대로 · 실행 취소",
     r"""await focusG(5,0); const s0=snap(), d0=DID(); window.__R['/api/clip-file']=(b)=>({ok:true,srcs:{[IMG2]:'assets/images/t.png'}}); clrT();
await pasteEv({p:WP,h:WH},ED()); await until(()=>newDr(d0).length>=1,6000); await w(500); const t1=toastT(), a1=cv('A6'); await undoTo(s0);
window.__R['/api/clip-file']={ok:false,reason:'nomatch'}; await focusG(5,0); clrT(); await pasteEv({p:WP,h:WH},ED()); const t2=await toastWait(/Could not bring/,5000); const a2=cv('A6'), dom=(tdOf(5,0)||{}).textContent;
const ok=t1==='Inserted 1 picture(s) at A6 - drag to move · corners to resize · Delete to remove'&&t2===EN.lost1&&a1==='그림 위 글'&&a2==='그림 위 글'&&dom==='그림 위 글';
const back=await undoTo(s0); return (ok&&back)||J({t1,t2,a1,a2,dom,back});"""),
    ("PG-172h 영어 시트 F13 → 'The chart was inserted as a picture - this screen has no chart objects' · F25 3131칸 복사 → 'The range is large, so no picture or PowerPoint table format was added - other programs get text and an HTML table' · 실행 취소",
     r"""await focusG(8,1); const s0=snap(); window.__R['/api/clip-paste']={ok:false,reason:'empty',skipped:['차트']}; clrT();
await pasteEv({f:[await pngFile()]},ED()); const t1=await toastWait(/chart was inserted/,5000); window.__R['/api/clip-paste']={ok:false,reason:'none'}; const back=await undoTo(s0);
localStorage.removeItem('nexa-clipPng'); clrT(); const r=await bigCopy(); const t2=await toastWait(/range is large/,3000); localStorage.setItem('nexa-clipPng','0'); await focusG(0,0);
return (t1===EN.chart&&back&&r.n>3000&&t2===EN.bigPic)||J({t1,back,r,t2});"""),
    ("PG-172i 영어 시트 - 사용자 글이 든 알림: 링크 칸 B5(주소 '#없는탭!A1 · 닫기') Ctrl+누름 → 알림 안의 링크 주소가 번역으로 바뀌지 않음('#없는탭!A1 · 닫기' 가 그대로 들어 있음)",
     r"""await focusG(0,0); clrT(); const td=tdOf(4,1); if(!td) return 'no B5'; td.dispatchEvent(new MouseEvent('mousedown',{bubbles:true,cancelable:true,button:0,ctrlKey:true})); window.dispatchEvent(new MouseEvent('mouseup',{bubbles:true}));
await until(()=>toastT().length>0,3000); await w(300); const t=toastT(); return (t.includes('#없는탭!A1 · 닫기'))||J({t,raw:'찾을 수 없는 링크 대상: #없는탭!A1 · 닫기',tr:I18N.t('찾을 수 없는 링크 대상: #없는탭!A1 · 닫기')});"""),
    ("(재현) 영어 시트 - 사용자 글(링크 주소)이 든 알림이 ' · ' 조각 번역으로 바뀜: B5 '#없는탭!A1 · 닫기'(Ctrl+누름) · B6 '닫기 · 저장'(웹 주소가 아님 → '열 수 없는 링크 주소') - 원문 → 화면 알림",
     r"""const out=[]; for(const [r,c,raw] of [[4,1,'찾을 수 없는 링크 대상: #없는탭!A1 · 닫기'],[5,1,'열 수 없는 링크 주소: 닫기 · 저장']]){await focusG(0,0); clrT(); const td=tdOf(r,c); if(!td){out.push([raw,'no td']);continue;} td.dispatchEvent(new MouseEvent('mousedown',{bubbles:true,cancelable:true,button:0,ctrlKey:true})); window.dispatchEvent(new MouseEvent('mouseup',{bubbles:true})); await until(()=>toastT().length>0,3000); await w(300); out.push([raw,toastT()]);}
return J(out);"""),
    ("(info) 영어 시트 - 사용자 글이 든 다른 알림 문구를 사전(I18N.t)에 넣어 본 결과(시트 테마 이름 · F9 수식 값 · PowerPoint 못 바꾼 것 · 링크 주소)",
     r"""const S1=['시트 테마 "닫기 · 저장" 를 읽지 못했습니다 - 테마 없이 보입니다','= "닫기 · 저장"','PowerPoint 도형을 붙였습니다 - 바꾸지 못한 것: 차트 · 그림','찾을 수 없는 링크 대상: #저장','열 수 없는 링크 주소: 닫기 · 저장','그림 2개를 AA10 에 넣었습니다 - 끌어 옮기기 · 모서리로 크기 · Delete 로 지우기'];
return J(S1.map(s=>[s,I18N.t(s)]));"""),
    ("(끝) 늦춰 저장 · 복사 PNG · 고유 형식 · 표시 언어 되돌림",
     r"""await until(()=>!S.dirty,8000); localStorage.removeItem('nexa-clipPng'); localStorage.removeItem('nexa-clipNative'); const pv=sessionStorage.getItem('zc21_lang'); if(pv==null||pv==='\u0000') localStorage.removeItem('nexa-lang'); else localStorage.setItem('nexa-lang',pv); return true;"""),
]


def steps(prefix, help_, lst, timeout=60000):
    # '(info)' · '(재현)' 단계 = 판정 없이 결과 글을 찍는다(smoke dump)
    return [{"name": n, "js": prefix + help_ + "\n" + js, "timeout": timeout, **({"dump": True} if ("(info)" in n or "(재현)" in n) else {})} for n, js in lst]


PG_PRE = PPRE.replace("q('#ed [data-id=\"p01\"]')", "q('#ed [data-id=\"p01\"]')&&q('.pg-obj[data-id=\"PR\"]')")
doc = {"base": "http://127.0.0.1:5667", "timeout": 900, "ignoreErrors": "127\\.0\\.0\\.1:5999|file:///|clip_image|msohtmlclip", "pages": [
    {"url": "/studio/#tbltest/1", "wait": 2500, "steps": [{"name": "클립 221 시험 문서 만들기(슬라이드 zc21slide · 페이지 zc21page · 시트 zc21sheet) · 복사 PNG 끔 · 표시 언어 기억", "js": MAKE}]},
    {"url": "/studio/#zc21slide/1", "wait": 2500, "steps": steps(SPRE, SL_HELP, SL1)},
    {"url": "/studio/page.html?deck=zc21page", "wait": 2500, "steps": steps(PG_PRE, PG_HELP, PG_KO)},
    {"url": "/studio/page.html?deck=zc21page&r=nc", "wait": 2500, "steps": steps(PG_PRE, PG_HELP, PG_NC)},
    {"url": "/studio/#zc21slide/2", "wait": 2500, "steps": steps(SPRE, SL_HELP, SL2)},
    {"url": "/studio/sheet.html?deck=zc21sheet", "wait": 2500, "steps": steps(XPRE, SH_HELP, SH_KO)},
    {"url": "/studio/page.html?deck=zc21page&lang=en", "wait": 2500, "steps": steps(PG_PRE, PG_HELP, PG_EN)},
    {"url": "/studio/sheet.html?deck=zc21sheet&lang=en", "wait": 2500, "steps": steps(XPRE, SH_HELP, SH_EN)},
]}
out = SC / "clip221_ui_test.json"
out.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
print("ok", out)
