# DOCX 묶음 도형(wpg:wgp) 풀어 가져오기(0.26.70 - 개발 커밋 0488304 · 675f5cf · import_docx.py 만 바뀜) 화면 시나리오 → studio/tests/scenarios/docxgroup_test.json
#   바뀐 것: Reader._run 의 떠 있는 개체 분기가 _group(scope) 을 먼저 부른다 → wp:anchor 안 wpg:wgp 를 평탄화(_grp_walk) - 자식 wps:wsp → 도형(_wsp_obj) · pic:pic → 그림(_pic_obj) ·
#     안쪽 wpg:grpSp 는 _GrpXf 로 좌표를 합성(EMU 그대로 · 자식마다 mm 0.1 반올림 한 번). 못 옮긴 자식(모르는 모양 · 돌린 안쪽 묶음 · 차트 틀) = LOST grp_child 로 셈.
#     675f5cf: 묶음 자식 그림에는 wrap · side 를 주지 않고, 묶음 앵커가 wrapNone 이 아니면 경고 한 번.
#     전에는 안에 하나뿐인 묶음을 앵커 상자 전체 크기로 옮겼다 → 이제 자식 자기 자리 · 크기.
#     한계(의도 - 이 시나리오는 건드리지 않음): 돌리거나 뒤집은 맨 위 묶음 = 예전 결과 그대로 · 묶음 자체의 링크 · 대체 글(wp:docPr)은 자식에 주지 않는다.
#   ※ 서버(5667)는 NEXA_SLIDE_NO_OFFICE=1 로 띄운 것이라고 가정한다(DOCX 가져오기는 Word 를 쓰지 않는 순수 파이썬 길이지만 다른 시나리오와 같은 조건으로).
#   시험용 docx: 우리 내보내기는 묶음을 만들지 않으므로 이 생성기가 손으로 짠 최소 문서(zip · 고정 날짜 1980-01-01 = 매번 같은 바이트)를
#     base64url 로 품는다 → 시나리오가 POST /api/decks {action:'import', name '….docx', data}(server.py _import_docx → import_docx.read · save_images) 로 올린다.
#     XML 조각 = studio/tests/docx_group_import_test.py 의 wsp · pic · grp · anchor 와 같은 꼴(E(mm) = round(mm × 36000) EMU) · 그림 = 40×20 PNG(zlib).
#   document.xml(문서 차례)과 기대값(손 계산 - _GrpXf: x' = ax + (x − chOff.x) × sx · sx = extent ÷ chExt · 안쪽 = 바깥 pt(off) 자리 + ext/chExt 곱 · 모든 값 = 정수 EMU 라 반올림 오차 없음):
#     ① 문단 1 - 중첩 묶음(rel page · wrapNone) 앵커 (20, 30) 120×80 · chOff (0,0) chExt 240×160 → sx = sy = 0.5
#        사각형 off (0,0) ext 60×40 → (20, 30) 30×20 · 타원 off (80,0) 40×40 → (60, 30) 20×20 ·
#        글 상자(사각형 · 글 "묶음 안 글 상자") off (0,60) 100×40 → (20, 60) 50×20 · 그림(pic · descr "묶음 그림") off (140,0) 80×40 → (90, 30) 40×20
#        안쪽 묶음 off (120,80) ext 120×80 chOff (0,0) chExt 240×160 → 원점 pt(120,80) = (80, 70) · 배율 0.5 × 0.5 = 0.25
#          안 사각형 off (0,0) 120×80 → (80, 70) 30×20 · 안 타원 off (120,80) 120×80 → (110, 90) 30×20
#     ② 안쪽 묶음의 별(star5 - PRST_SHAPE 에 없음 · 글 없음) 하나 → 건너뜀 · LOST grp_child n = 1
#     ③ 문단 2 - mc:AlternateContent(mc:Choice Requires="wpg" = 묶음 · mc:Fallback = v:group VML 같은 글) 앵커 (20, 150) 100×40 · 배율 1
#        사각형 글 상자(글 "대체 상자 글") off (0,0) 60×40 → (20, 150) 60×40 · 타원 off (70,0) 30×30 → (90, 150) 30×30 - Fallback 은 다시 들어오지 않고 글은 개체 안에만
#     ④ 문단 3 - wrapSquare 묶음(positionH column · positionV paragraph → rel para) 앵커 (10, 5) 100×50 · chExt 200×100 → 0.5
#        사각형 off (0,0) 60×40 → (10, 5) 30×20 · 그림 off (100,20) 80×60 → (60, 15) 40×30 · 자식에 wrap · side 없음 · 글 배치 경고 한 번
#     ⑤ 문단 4 - 안에 wsp 하나뿐인 묶음(rel page · wrapNone) 앵커 (130, 150) 60×40 · 배율 1 · 타원 off (20,10) 30×20 → (150, 160) 30×20(전에는 앵커 상자 130,150 60×40)
#     → objects 11 = 도형 9 + 그림 2(src = assets/images/<id>-import-1.png · import-2.png - _pic_rid 차례 · save_images) · 겹침 = 문서 차례 · z · wrap · side 키 없음 ·
#       경고 = 두 줄 그대로(grp_child n=1 · 묶음 도형의 글 배치) - "글 상자는 글만" · "떠 있는 그림·도형은 옮기지 않았다" 없음.
#     단위 시험 근거(docx_group_import_test.py): '중첩 - 안쪽 자식 = 바깥 off 자리 + 안쪽 배율 0.5 합성' · '배율 - … 절반' · '못 옮긴 자식 - lost grp_child' ·
#       'AlternateContent - 개체 2개(Fallback VML 은 다시 넣지 않음)' · '… 글 상자 글은 개체 안에만' · 'square 묶음 - 자식에 wrap · side 키 없음' · '… 글 배치 경고 한 번' ·
#       '도형 하나 묶음 - 자식 자리' · '겹침 차례 - 문서 차례'.
#     생성 전 오프라인 확인: --docx 로 같은 바이트를 써서 import_docx.read(메모리 - 임시 폴더 없음) + save_images(asset_root = 스크래치 폴더 직접 지정)에 넣어 위 값 · 경고를 실측했다.
#   화면(페이지 편집기 /studio/page.html): .pg-obj[data-id] 의 getBoundingClientRect ÷ (쪽 .pg-sheet 너비 ÷ S.box.w) = mm · 크기 = 문서 w · h(±0.5mm) ·
#     같은 묶음 안 개체끼리 왼쪽 위 차이 = 문서 x · y 차이(±0.5mm - 앵커 기준과 무관한 묶음 배치 확인) · DOM 차례 = objects 차례.
#   남는 것: 가져온 그림 assets/images/<가져온 id>-import-1.png · -import-2.png(지우는 API 가 없다 - 시험 작업 공간 안) · DOCX 가져오기는 out/import 에 원본을 남기지 않는다.
# 실행: 나중에(5667 · testlock 이 빌 때 · NEXA_SLIDE_NO_OFFICE=1 서버) 협업 세션이 - 이 생성기는 JSON 만 만든다.
#   생성: ~/.pyenv/pyenv-win/versions/3.14.10/python.exe docs/dev/page-editor/collab-handoff/mk_docxgroup.py [--out <json>] [--docx <저장할 docx 경로 - 오프라인 확인용>]
import base64
import json
import struct
import sys
import zipfile
import zlib
from io import BytesIO
from pathlib import Path

SC = Path(__file__).resolve().parents[4] / "studio" / "tests" / "scenarios"
TAG = "zdg"


def jd(o):
    return json.dumps(o, ensure_ascii=False)


# ---------------------------------------------------------------- 시험용 docx(손으로 짠 최소 문서)
def png(w=40, h=20, rgb=(0x30, 0x60, 0xC0)):
    """단색 PNG(w×h · 8비트 RGB) - 화면에서 naturalWidth 를 볼 수 있게 진짜 그림"""
    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    raw = b"".join(b"\x00" + bytes(rgb) * w for _ in range(h))
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b"")


NS = ('xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
      'xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing" xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
      'xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture" xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006" '
      'xmlns:v="urn:schemas-microsoft-com:vml" xmlns:wps="http://schemas.microsoft.com/office/word/2010/wordprocessingShape" '
      'xmlns:wpg="http://schemas.microsoft.com/office/word/2010/wordprocessingGroup"')
WPG_URI = "http://schemas.microsoft.com/office/word/2010/wordprocessingGroup"
PR = "http://schemas.openxmlformats.org/package/2006/relationships"
NID = [10]  # cNvPr · docPr id 차례


def nid():
    NID[0] += 1
    return NID[0]


def E(mm):
    return int(round(mm * 36000))


def xfrm(x, y, w, h):
    return f'<a:xfrm><a:off x="{E(x)}" y="{E(y)}"/><a:ext cx="{E(w)}" cy="{E(h)}"/></a:xfrm>'


def gxfrm(x, y, w, h, cx, cy, cw, ch):
    return (f'<wpg:grpSpPr><a:xfrm><a:off x="{E(x)}" y="{E(y)}"/><a:ext cx="{E(w)}" cy="{E(h)}"/>'
            f'<a:chOff x="{E(cx)}" y="{E(cy)}"/><a:chExt cx="{E(cw)}" cy="{E(ch)}"/></a:xfrm></wpg:grpSpPr>')


def wsp(x, y, w, h, prst="rect", fill="FF0000", text=None):
    """묶음 자식 도형(wps:wsp) - 자리 · 크기 = 자식 좌표(mm 단위로 적고 EMU 로)"""
    i = nid()
    tx = f'<wps:txbx><w:txbxContent><w:p><w:r><w:t>{text}</w:t></w:r></w:p></w:txbxContent></wps:txbx>' if text else ""
    return (f'<wps:wsp><wps:cNvPr id="{i}" name="{prst} {i}"/><wps:cNvSpPr/><wps:spPr>{xfrm(x, y, w, h)}<a:prstGeom prst="{prst}"><a:avLst/></a:prstGeom>'
            f'<a:solidFill><a:srgbClr val="{fill}"/></a:solidFill></wps:spPr>{tx}<wps:bodyPr/></wps:wsp>')


def pic(x, y, w, h, descr=""):
    i = nid()
    return (f'<pic:pic><pic:nvPicPr><pic:cNvPr id="{i}" name="Picture {i}" descr="{descr}"/><pic:cNvPicPr/></pic:nvPicPr>'
            f'<pic:blipFill><a:blip r:embed="rId1"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill>'
            f'<pic:spPr>{xfrm(x, y, w, h)}<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr></pic:pic>')


def grp(x, y, w, h, cx, cy, cw, ch, kids):
    i = nid()
    return f'<wpg:grpSp><wpg:cNvPr id="{i}" name="Group {i}"/><wpg:cNvGrpSpPr/>{gxfrm(x, y, w, h, cx, cy, cw, ch)}{kids}</wpg:grpSp>'


def anchor(ax, ay, aw, ah, cx, cy, cw, ch, kids, rel="page", wrap="<wp:wrapNone/>"):
    """떠 있는 묶음 앵커 - rel page = 쪽 기준 · column = positionH column + positionV paragraph(rel para)"""
    i = nid()
    return (f'<wp:anchor distT="0" distB="0" distL="0" distR="0" simplePos="0" relativeHeight="{i}" behindDoc="0" locked="0" layoutInCell="1" allowOverlap="1">'
            f'<wp:simplePos x="0" y="0"/><wp:positionH relativeFrom="{rel}"><wp:posOffset>{E(ax)}</wp:posOffset></wp:positionH>'
            f'<wp:positionV relativeFrom="{"paragraph" if rel == "column" else rel}"><wp:posOffset>{E(ay)}</wp:posOffset></wp:positionV>'
            f'<wp:extent cx="{E(aw)}" cy="{E(ah)}"/><wp:effectExtent l="0" t="0" r="0" b="0"/>{wrap}<wp:docPr id="{i}" name="묶음 {i}"/><wp:cNvGraphicFramePr/>'
            f'<a:graphic><a:graphicData uri="{WPG_URI}"><wpg:wgp><wpg:cNvGrpSpPr/>{gxfrm(0, 0, aw, ah, cx, cy, cw, ch)}{kids}</wpg:wgp></a:graphicData></a:graphic></wp:anchor>')


P_TEXT = ["첫 문단 - 중첩 묶음", "둘째 문단 - 대체 내용 묶음", "셋째 문단 - 옆으로 흐르는 묶음", "넷째 문단 - 하나뿐인 묶음"]
T_BOX, T_ALT = "묶음 안 글 상자", "대체 상자 글"


def para(run, text):
    return f"<w:p><w:r>{run}</w:r><w:r><w:t>{text}</w:t></w:r></w:p>"


def document_xml():
    NID[0] = 10
    inner = grp(120, 80, 120, 80, 0, 0, 240, 160,
                wsp(0, 0, 120, 80, "rect", "70AD47") + wsp(120, 80, 120, 80, "ellipse", "FFC000") + wsp(0, 80, 40, 40, "star5", "7F7F7F"))
    g1 = anchor(20, 30, 120, 80, 0, 0, 240, 160,
                wsp(0, 0, 60, 40, "rect", "4472C4") + wsp(80, 0, 40, 40, "ellipse", "ED7D31") + wsp(0, 60, 100, 40, "rect", "FFF2CC", text=T_BOX)
                + pic(140, 0, 80, 40, descr="묶음 그림") + inner)
    g3 = anchor(20, 150, 100, 40, 0, 0, 100, 40, wsp(0, 0, 60, 40, "rect", "DDEBF7", text=T_ALT) + wsp(70, 0, 30, 30, "ellipse", "A9D18E"))
    fb = ('<w:pict><v:group style="position:absolute;width:283pt;height:113pt"><v:rect style="width:170pt;height:113pt"><v:textbox><w:txbxContent>'
          f'<w:p><w:r><w:t>{T_ALT}</w:t></w:r></w:p></w:txbxContent></v:textbox></v:rect><v:oval style="width:85pt;height:85pt"/></v:group></w:pict>')
    ac = f'<mc:AlternateContent><mc:Choice Requires="wpg"><w:drawing>{g3}</w:drawing></mc:Choice><mc:Fallback>{fb}</mc:Fallback></mc:AlternateContent>'
    g4 = anchor(10, 5, 100, 50, 0, 0, 200, 100, wsp(0, 0, 60, 40, "rect", "C00000") + pic(100, 20, 80, 60), rel="column",
                wrap='<wp:wrapSquare wrapText="bothSides"/>')
    g5 = anchor(130, 150, 60, 40, 0, 0, 60, 40, wsp(20, 10, 30, 20, "ellipse", "7030A0"))
    body = (para(f"<w:drawing>{g1}</w:drawing>", P_TEXT[0]) + para(ac, P_TEXT[1]) + para(f"<w:drawing>{g4}</w:drawing>", P_TEXT[2])
            + para(f"<w:drawing>{g5}</w:drawing>", P_TEXT[3])
            + '<w:sectPr><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1440" w:right="1440" w:bottom="1440" w:left="1440" w:header="720" w:footer="720" w:gutter="0"/></w:sectPr>')
    return f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<w:document {NS}><w:body>{body}</w:body></w:document>'


PARTS = {
    "[Content_Types].xml": ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/>'
                            '<Default Extension="png" ContentType="image/png"/>'
                            '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>'),
    "_rels/.rels": (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<Relationships xmlns="{PR}">'
                    '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>'),
    "word/_rels/document.xml.rels": (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<Relationships xmlns="{PR}">'
                                     '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="media/image1.png"/></Relationships>'),
}


def build_docx():
    """시험용 docx 바이트 - 고정 날짜(1980-01-01)라 매번 같다"""
    buf = BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for name, text in {**PARTS, "word/document.xml": document_xml()}.items():
            z.writestr(zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0)), text.encode("utf-8"), zipfile.ZIP_DEFLATED)
        z.writestr(zipfile.ZipInfo("word/media/image1.png", (1980, 1, 1, 0, 0, 0)), png(), zipfile.ZIP_STORED)
    return buf.getvalue()


# ---------------------------------------------------------------- 기대값(머리 주석의 손 계산)
# g = 묶음(문단 차례 0~3) · type · shape · x y w h(mm) · rel · fill · 글 상자 글 · 그림 파일 꼬리(save_images: <id>-import-N.png) · alt
def W(g, t, shape, x, y, w, h, rel="page", fill=None, text=None, src=None, alt=None):
    return {"g": g, "type": t, "shape": shape, "x": x, "y": y, "w": w, "h": h, "rel": rel, "fill": fill, "text": text, "src": src, "alt": alt}


WANT = [
    W(0, "shape", "rect", 20, 30, 30, 20, fill="#4472C4"),
    W(0, "shape", "ellipse", 60, 30, 20, 20, fill="#ED7D31"),
    W(0, "shape", "rect", 20, 60, 50, 20, fill="#FFF2CC", text=T_BOX),
    W(0, "image", None, 90, 30, 40, 20, src="import-1.png", alt="묶음 그림"),
    W(0, "shape", "rect", 80, 70, 30, 20, fill="#70AD47"),
    W(0, "shape", "ellipse", 110, 90, 30, 20, fill="#FFC000"),
    W(1, "shape", "rect", 20, 150, 60, 40, fill="#DDEBF7", text=T_ALT),
    W(1, "shape", "ellipse", 90, 150, 30, 30, fill="#A9D18E"),
    W(2, "shape", "rect", 10, 5, 30, 20, rel="para", fill="#C00000"),
    W(2, "image", None, 60, 15, 40, 30, rel="para", src="import-2.png"),
    W(3, "shape", "ellipse", 150, 160, 30, 20, fill="#7030A0"),
]
WARNS = ["묶음 도형 안의 개체 1개는 옮기지 않았다(지원하지 않는 모양 · 돌리거나 뒤집은 안쪽 묶음 · 차트 등 - 나머지는 하나씩 옮김)",
         "묶음 도형의 글 배치(위아래 · 옆으로 흐름)는 옮기지 않았다(풀어 옮긴 개체는 글 앞 · 글 뒤로만 놓인다)"]
# document.xml 꼴(수) - wgp 4(맨 위 묶음) · grpSp 1(안쪽) · wsp 10(① 3 + 안쪽 3(별 포함) · ③ 2 · ④ 1 · ⑤ 1) · pic 2 · AlternateContent 1 · v:group 1 · wrapSquare 1 · wrapNone 3 · star5 1
XC = {"wgp": 4, "grpSp": 1, "wsp": 10, "pic": 2, "ac": 1, "vgroup": 1, "square": 1, "none": 3, "star": 1}
# 속성 탭(고르기만) - 글 상자 · 묶음 안 그림 · 하나뿐인 묶음 타원(문서 차례 번호 · 머리 글 조각)
PROPW = [[2, "글 상자"], [3, "그림"], [10, "도형"]]

# ---------------------------------------------------------------- 공용(모든 단계 앞)
H = r"""const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s); const J=(o)=>JSON.stringify(o);
const SK=(o)=>Array.isArray(o)?o.map(SK):o&&typeof o==='object'?Object.keys(o).sort().reduce((a,k)=>(a[k]=SK(o[k]),a),{}):o; const JK=(o)=>J(SK(o));
const SS=(k)=>sessionStorage.getItem(k); const SSset=(k,v)=>sessionStorage.setItem(k,typeof v==='string'?v:J(v)); const SSdel=(k)=>sessionStorage.removeItem(k);
const SJ=(k)=>{ try{ return JSON.parse(sessionStorage.getItem(k)||'null'); }catch(e){ return null; } };
const srv=async(id)=>{ const r=await fetch('/api/deck/'+encodeURIComponent(id),{cache:'no-store'}); let j=null; try{ j=await r.json(); }catch(e){} return {st:r.status,j}; };
const post=async(u,b)=>{ const r=await fetch(u,{method:'POST',headers:{'Content-Type':'application/json'},body:J(b||{})}); let j=null; try{ j=await r.json(); }catch(e){} return {st:r.status,j}; };
const TXT=(bs)=>(bs||[]).map(b=>(b.runs||[]).map(r=>r.t||'').join(''));
const WANT=__WANT__, WARNS=__WARNS__, XC=__XC__, PROPW=__PROPW__, PTEXT=__PTEXT__, TBOX=__TBOX__, TALT=__TALT__;
"""

# 페이지 편집기(가져온 문서) 도우미 - 본보기 mk_propsfin.py PG(NexaPageEditor · .pg-obj[data-id] · #sp-props)와 같은 고르기 · 속성 탭 열기
PGE = r"""const ID=SS('zdg_id'); if(!ID) return '가져온 페이지 id 없음(zdg_id)';
await until(()=>window.NexaPageEditor&&NexaPageEditor.S&&NexaPageEditor.S.id===ID&&NexaPageEditor.S.deck&&document.body.dataset.ready==='1'&&q('.pg-obj[data-id]')&&q('#sheets > .pg-sheet'),20000); await w(600);
const PE=window.NexaPageEditor, S=PE.S; if(!(S.id===ID&&S.deck)) return '페이지 '+ID+' 가 뜨지 않았다 · 지금 '+location.pathname+location.search;
const OBS=()=>S.deck.objects||[]; const OE=(id)=>q('.pg-obj[data-id="'+id+'"]');
const mmpx=()=>{ const sh=q('#sheets > .pg-sheet'); return sh&&S.box&&S.box.w?sh.getBoundingClientRect().width/S.box.w:0; };
const blur=()=>{ const a=document.activeElement; if(a&&a!==document.body&&a.blur) a.blur(); };
const closeM=async()=>{ for(let i=0;i<3&&q('.menu');i++){ document.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true,cancelable:true})); await w(150); if(q('.menu')){ document.body.dispatchEvent(new MouseEvent('mousedown',{bubbles:true})); await w(120); } } return !q('.menu'); };
const sideProps=async()=>{ const SD=PE.side(); if(SD&&SD.tab()!=='props'){ SD.showTab('props'); await w(300); } return !!q('#sp-props'); };
const pickO=async(id)=>{ await closeM(); const el=OE(id); if(!el) return false; el.scrollIntoView({block:'center'}); await w(250); const r=el.getBoundingClientRect();
  el.dispatchEvent(new MouseEvent('contextmenu',{bubbles:true,cancelable:true,button:2,clientX:r.left+2,clientY:r.top+2})); await until(()=>q('.menu'),2000); await closeM(); await sideProps(); await w(300); blur(); return S.obj===id; };
"""

# ---------------------------------------------------------------- ⓪ 준비 - 품은 docx 꼴 확인
UNZ = r"""const unzip1=async(buf,name)=>{ const dv=new DataView(buf), u8=new Uint8Array(buf), td=new TextDecoder(); let e=buf.byteLength-22; while(e>=0&&dv.getUint32(e,true)!==0x06054b50) e--; if(e<0) return null;
  let p=dv.getUint32(e+16,true); const n=dv.getUint16(e+10,true);
  for(let i=0;i<n;i++){ const m=dv.getUint16(p+10,true), cs=dv.getUint32(p+20,true), fl=dv.getUint16(p+28,true), xl=dv.getUint16(p+30,true), cl=dv.getUint16(p+32,true), lo=dv.getUint32(p+42,true); const nm=td.decode(u8.subarray(p+46,p+46+fl));
    if(nm===name){ const s0=lo+30+dv.getUint16(lo+26,true)+dv.getUint16(lo+28,true), data=u8.subarray(s0,s0+cs); if(m===0) return td.decode(data); return await new Response(new Blob([data]).stream().pipeThrough(new DecompressionStream('deflate-raw'))).text(); }
    p+=46+fl+xl+cl; } return null; };
const cnt=(s,x)=>String(s||'').split(x).length-1;
const XB=__XB__.replace(/-/g,'+').replace(/_/g,'/'); const u8=Uint8Array.from(atob(XB),c=>c.charCodeAt(0));
"""
MAKE = r"""if(SS('zdg-lang')===null) SSset('zdg-lang',J(localStorage.getItem('nexa-lang')));
for(const k of Object.keys(sessionStorage)) if(/^zdg_/.test(k)) SSdel(k);
const xml=await unzip1(u8.buffer,'word/document.xml'); const r={size:u8.length, doc:!!xml};
r.c={wgp:cnt(xml,'<wpg:wgp>'), grpSp:cnt(xml,'<wpg:grpSp>'), wsp:cnt(xml,'<wps:wsp>'), pic:cnt(xml,'<pic:pic>'), ac:cnt(xml,'<mc:AlternateContent>'), vgroup:cnt(xml,'<v:group '),
  square:cnt(xml,'<wp:wrapSquare '), none:cnt(xml,'<wp:wrapNone/>'), star:cnt(xml,'prst="star5"')};
r.png=!!(await unzip1(u8.buffer,'word/media/image1.png'));
return (r.doc&&JK(r.c)===JK(XC)&&r.png)||J(r);"""

# ---------------------------------------------------------------- ① 가져오기
IMP = r"""const imp=await post('/api/decks',{action:'import',name:'zdg-'+Date.now()+'.docx',title:'DOCX 묶음 도형 가져오기 시험',data:XB});
const r={st:imp.st, kind:imp.j&&imp.j.kind, err:imp.j&&imp.j.error, ws:imp.j&&imp.j.warnings};
if(imp.j&&imp.j.id){ SSset('zdg_id',imp.j.id); SSset('zdg_res',imp.j); const d=await srv(imp.j.id); r.dst=d.st; SSset('zdg_doc',d.j); }
return (r.st===200&&r.kind==='page'&&!!SS('zdg_id')&&r.dst===200)||J(r);"""

# ---------------------------------------------------------------- ② objects 대조
OBJ = r"""const d=SJ('zdg_doc'), id=SS('zdg_id'); if(!d||!id) return '앞 단계에서 가져온 페이지 문서 없음(zdg_doc)';
const ob=d.objects||[]; const r={n:ob.length, bad:[]};
const pb=(d.blocks||[]).filter(b=>b.type==='p'); const pid=PTEXT.map(t=>{ const b=pb.find(x=>TXT([x])[0].includes(t)); return b?b.id:null; });
WANT.forEach((e,i)=>{ const o=ob[i]; if(!o){ r.bad.push({i,miss:true}); return; }
  const got=[o.type, o.type==='shape'?o.shape:null, o.x, o.y, o.w, o.h, o.rel, o.fill||null], want=[e.type, e.shape, e.x, e.y, e.w, e.h, e.rel, e.fill];
  if(JK(got)!==JK(want)) r.bad.push({i,got,want});
  const tx=o.blocks?TXT(o.blocks):null; if(JK(tx)!==JK(e.text?[e.text]:null)) r.bad.push({i,text:tx,want:e.text});
  if(e.src&&o.src!=='assets/images/'+id+'-'+e.src) r.bad.push({i,src:o.src,want:e.src});
  if(e.type==='image'&&(o.alt||null)!==e.alt) r.bad.push({i,alt:o.alt,want:e.alt});
  const extra=['wrap','side','z','link'].filter(k=>k in o); if(extra.length) r.bad.push({i,extra});
  if(!pid[e.g]||o.anchor!==pid[e.g]) r.bad.push({i,anchor:o.anchor,want:pid[e.g]}); });
r.ids=new Set(ob.map(o=>o.id)).size; r.imgs=ob.filter(o=>o.type==='image').length; r.pid=pid;
return (r.n===WANT.length&&!r.bad.length&&r.ids===WANT.length&&r.imgs===2&&pid.every(Boolean))||J(r);"""

# ---------------------------------------------------------------- ③ 경고 · 문단 글
WRN = r"""const res=SJ('zdg_res'), d=SJ('zdg_doc'); if(!res||!d) return '앞 단계 가져오기 응답 없음(zdg_res)';
const ws=(res.warnings||[]).map(String); const ps=TXT((d.blocks||[]).filter(b=>b.type==='p'));
const r={ws, ps, grp:ws.filter(x=>x===WARNS[0]).length, wrap:ws.filter(x=>x===WARNS[1]).length,
  other:ws.filter(x=>/묶음|글 상자|떠 있는 그림|도형/.test(x)&&!WARNS.includes(x)), dup:ps.filter(t=>t.includes(TBOX)||t.includes(TALT))};
r.pOk=PTEXT.every(t=>ps.filter(x=>x.includes(t)).length===1);
return (ws.length===2&&r.grp===1&&r.wrap===1&&!r.other.length&&!r.dup.length&&r.pOk)||J(r);"""

NAV = r"""const id=SS('zdg_id'); if(!id) return '앞 단계에서 가져온 문서 id 없음(zdg_id)';
setTimeout(()=>{ location.href='/studio/page.html?deck='+encodeURIComponent(id)+'&lang=ko'; },30); return true;"""

# ---------------------------------------------------------------- ④ 화면 자리 · 크기
POS = PGE + r"""const m=mmpx(); if(!(m>0)) return '쪽 mm 비율 없음 · box '+J(S.box);
const ob=OBS(); const r={m:+m.toFixed(4), n:ob.length, bad:[]}; const R={};
ob.forEach((o,i)=>{ const el=OE(o.id); if(!el){ r.bad.push({i,id:o.id,noEl:true}); return; } const b=el.getBoundingClientRect(); R[i]=b;
  const got=[b.width/m, b.height/m], e=WANT[i]; if(!e) return; if(Math.abs(got[0]-e.w)>0.5||Math.abs(got[1]-e.h)>0.5) r.bad.push({i,size:got.map(v=>+v.toFixed(2)),want:[e.w,e.h]}); });
for(let g=0;g<4;g++){ const ix=WANT.map((e,i)=>e.g===g?i:-1).filter(i=>i>=0); const a=ix[0]; if(!R[a]) continue;
  for(const i of ix.slice(1)){ if(!R[i]) continue; const got=[(R[i].left-R[a].left)/m, (R[i].top-R[a].top)/m], want=[WANT[i].x-WANT[a].x, WANT[i].y-WANT[a].y];
    if(Math.abs(got[0]-want[0])>0.5||Math.abs(got[1]-want[1])>0.5) r.bad.push({g,i,rel:got.map(v=>+v.toFixed(2)),want}); } }
const ids=ob.map(o=>o.id); r.dom=[...document.querySelectorAll('.pg-obj[data-id]')].map(e=>e.dataset.id).filter(x=>ids.includes(x)); r.domOk=J(r.dom)===J(ids);
return (r.n===WANT.length&&!r.bad.length&&r.domOk)||J(r);"""

# ---------------------------------------------------------------- ⑤ 그림 로드
IMGL = PGE + r"""const ims=OBS().filter(o=>o.type==='image'); if(ims.length!==2) return '그림 개체 '+ims.length;
await until(()=>ims.every(o=>{ const el=OE(o.id), im=el&&el.querySelector('img'); return im&&im.complete; }),15000);
const r=ims.map(o=>{ const el=OE(o.id), im=el&&el.querySelector('img'); return im?{id:o.id, nw:im.naturalWidth, nh:im.naturalHeight, src:im.getAttribute('src')}:{id:o.id, miss:true}; });
return r.every(x=>x.nw===40&&x.nh===20&&/import-[12]\.png/.test(x.src||''))||J(r);"""

# ---------------------------------------------------------------- ⑥ 글 상자 글이 한 번만
TXTS = PGE + r"""const ed=q('#ed'); const r={};
for(const t of [TBOX,TALT]){ const bodies=[...document.querySelectorAll('.pg-obj .pg-obj-body')].filter(e=>e.textContent.includes(t)).length;
  const inEd=ed?ed.textContent.split(t).length-1:-1; r[t]={bodies, inEd}; }
r.ok=Object.values(r).every(x=>x.bodies===1&&x.inEd===0); r.ps=PTEXT.map(t=>ed?ed.textContent.split(t).length-1:-1);
return (r.ok&&r.ps.every(n=>n===1))||J(r);"""

# ---------------------------------------------------------------- ⑦ 속성 탭
PROP = PGE + r"""const ob=OBS(); const r={bad:[]};
for(const [i,lab] of PROPW){ const o=ob[i]; if(!o){ r.bad.push({i,miss:true}); continue; } const ok=await pickO(o.id);
  const host=q('#sp-props'), pp=host&&host.querySelector('[data-po="'+o.id+'"]'), sec=pp&&pp.closest('.sec'), h3=sec&&sec.querySelector('h3');
  const v=(k)=>{ const e=pp&&pp.querySelector('[data-pn="'+k+'"]'); return e?parseFloat(e.value):null; };
  const got={x:v('x'), y:v('y'), w:v('w'), h:v('h')}, want={x:o.x, y:o.y, w:o.w, h:o.h};
  const near=Object.keys(want).every(k=>got[k]!==null&&Math.abs(got[k]-want[k])<0.05);
  if(!ok||!pp||!h3||!h3.textContent.includes(lab)||!near) r.bad.push({i,id:o.id,ok,pp:!!pp,h3:h3&&h3.textContent.trim().slice(0,30),got,want}); }
await closeM(); r.dirty=!!S.dirty;
return (!r.bad.length&&!r.dirty)||J(r);"""

# ---------------------------------------------------------------- ⑧ 정리
CLEAN = r"""const v=JSON.parse(SS('zdg-lang')||'null'); if(v===null) localStorage.removeItem('nexa-lang'); else localStorage.setItem('nexa-lang',v); SSdel('zdg-lang');
const id=SS('zdg_id'); const r={id};
if(id){ const x=await post('/api/decks',{action:'delete',id}); r.del=x.st===200||(x.st===400&&/없는/.test((x.j&&x.j.error)||'')); }
for(const k of Object.keys(sessionStorage)) if(/^zdg_/.test(k)) SSdel(k);
const lst=await (await fetch('/api/decks',{cache:'no-store'})).text(); r.left=!!id&&lst.includes('"'+id+'"'); r.lang=localStorage.getItem('nexa-lang'); r.ss=SS('zdg-lang');
return (!!id&&r.del&&!r.left&&r.ss===null&&r.lang===v)||J(r);"""

HOME = "/studio/#tbltest/1"


def sub(js, **kw):
    for k, v in kw.items():
        js = js.replace("__" + k + "__", v)
    return js


def step(name, js, **kw):
    d = {"name": name, "js": sub(H, WANT=jd(WANT), WARNS=jd(WARNS), XC=jd(XC), PROPW=jd(PROPW), PTEXT=jd(P_TEXT), TBOX=jd(T_BOX), TALT=jd(T_ALT)) + js}
    d.update(kw)
    return d


def build():
    # base64url(- · _)로 품는다 - 표준 base64 의 '/' 가 이어져 한 줄 JS 안에 '//' 가 생기지 않게(생성기 규칙) · JS 가 표준 base64 로 되돌려 쓴다(서버 b64decode validate)
    xb = base64.urlsafe_b64encode(build_docx()).decode("ascii")
    u = sub(UNZ, XB=jd(xb))
    xbj = "const XB=" + jd(xb) + ".replace(/-/g,'+').replace(/_/g,'/');\n"
    p0 = [
        step("⓪ 준비 - nexa-lang 처음 값 sessionStorage zdg-lang 에 · zdg_* 지움 · 품은 시험 docx(손으로 짠 최소 문서)의 word/document.xml = wpg:wgp 4 · 안쪽 wpg:grpSp 1 · "
             "wps:wsp 10(별 star5 1 포함) · pic:pic 2 · mc:AlternateContent 1(Fallback v:group 1) · wrapSquare 1 · wrapNone 3 · word/media/image1.png 있음", u + MAKE),
        step("① (서버 NEXA_SLIDE_NO_OFFICE=1 가정) POST /api/decks {action:'import', name 'zdg-….docx', data(품은 base64)} → 200 · kind page · "
             "id 를 sessionStorage zdg_id 에 · 문서를 zdg_doc 에", xbj + IMP, timeout=180000),
        step("② 가져온 objects 11 - 문서 차례(= 겹침 차례) [① 중첩 묶음 rect 20,30 30×20 · ellipse 60,30 20×20 · 글 상자 rect 20,60 50×20 '묶음 안 글 상자' · 그림 90,30 40×20 alt '묶음 그림' · "
             "안쪽(배율 0.25) rect 80,70 30×20 · ellipse 110,90 30×20 / ③ AlternateContent rect 20,150 60×40 '대체 상자 글' · ellipse 90,150 30×30 / "
             "④ wrapSquare(rel para) rect 10,5 30×20 · 그림 60,15 40×30 / ⑤ 하나뿐인 묶음 ellipse 150,160 30×20(앵커 상자 60×40 아님)] · 채움 · rel · 앵커 = 그 문단 · "
             "src = assets/images/<id>-import-1 · import-2.png · wrap · side · z · link 키 없음 · id 11개 다름", OBJ),
        step("③ 가져오기 경고 2줄 뿐(차례 무관 - 실측은 글 배치 줄이 먼저) = '묶음 도형 안의 개체 1개는 옮기지 않았다(…)'(별 1) 한 줄 · '묶음 도형의 글 배치(…)는 옮기지 않았다(…)' 한 줄 · 그 밖의 묶음 · 글 상자 · 떠 있는 그림 경고 없음 · "
             "문단 글 4개 각 한 번 · 글 상자 글('묶음 안 글 상자' · '대체 상자 글')은 문단에 없음(Fallback VML 이 다시 들어오지 않음)", WRN),
        step("(옮김) 가져온 페이지 열기 - /studio/page.html?deck=<sessionStorage zdg_id>&lang=ko", NAV, wait=4000),
        step("④ 페이지 편집기 화면 - .pg-obj[data-id] 11 의 getBoundingClientRect ÷ (쪽 너비 px ÷ S.box.w mm) = 문서 w × h(±0.5mm) · "
             "같은 묶음 안 개체끼리 왼쪽 위 차이 = 문서 x · y 차이(±0.5mm) · DOM 차례 = objects 차례", POS, timeout=60000),
        step("⑤ 그림 둘 로드 - .pg-obj[data-id] img complete · naturalWidth 40 · naturalHeight 20(품은 PNG) · src …import-1 · import-2.png", IMGL, timeout=60000),
        step("⑥ 글 상자 글이 한 번만 - '묶음 안 글 상자' · '대체 상자 글' 이 .pg-obj-body 하나에만 · 본문 #ed 에는 0 · 문단 글 4개는 #ed 에 한 번씩", TXTS, timeout=60000),
        step("⑦ 속성 탭(#sp-props) - 하나씩 고르기(오른쪽 단추 → 메뉴 닫기): 글 상자(머리 '글 상자') · 묶음 안 그림(머리 '그림') · 하나뿐인 묶음 타원(머리 '도형') → "
             "[data-po=id] 의 x · y · w · h 칸 = 문서 값 · 고치지 않음(S.dirty 거짓)", PROP, timeout=90000),
    ]
    p1 = [step("⑧ 정리 - nexa-lang 되돌림 · 가져온 페이지 지우기(휴지통) · /api/decks 목록에 없음 · sessionStorage zdg_* · zdg-lang 지움 "
               "(가져온 그림 assets/images/<id>-import-1.png · -import-2.png 는 지우는 API 가 없어 남는다 · DOCX 가져오기는 out/import 를 쓰지 않는다)", CLEAN, timeout=60000)]
    return {"base": "http://127.0.0.1:5667", "timeout": 600, "pages": [
        {"url": HOME, "wait": 2500, "steps": p0},
        {"url": "/studio/?h=2#tbltest/1", "wait": 2500, "steps": p1}]}


if __name__ == "__main__":
    if "--docx" in sys.argv:
        Path(sys.argv[sys.argv.index("--docx") + 1]).write_bytes(build_docx())
    out = Path(sys.argv[sys.argv.index("--out") + 1]) if "--out" in sys.argv else SC / "docxgroup_test.json"
    doc = build()
    out.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print("ok", out.name, sum(len(p["steps"]) for p in doc["pages"]), "단계")
