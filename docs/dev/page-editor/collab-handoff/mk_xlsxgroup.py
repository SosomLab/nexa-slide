# XLSX 묶음(grpSp) 풀기 · 절대 자리 앵커(absoluteAnchor) 가져오기(0.26.69 - 개발 커밋 e4ba104 · 3c70fdf · sheet_import.py 만 바뀜) 화면 시나리오 → studio/tests/scenarios/xlsxgroup_test.json
#   바뀐 것: _import_pictures 가 앵커 바로 아래 xdr:grpSp 를 풀어(put_group · _grp_xfrm · _GrpXf) 안의 sp · cxnSp · pic · 안쪽 grpSp 를 하나씩 drawings 로,
#     _anchor_box 가 absoluteAnchor(pos ÷ 9525 → _px_cell · 크기 = ext ÷ 9525)를 읽는다. 그림 이름 = 앵커 칸 dNN-MM · 묶음 안 dNN-gMM · 절대 자리 dNN-aMM(따로 셈).
#     한계(의도): 돌리거나 뒤집은 묶음 = 통째 건너뜀 1 · 묶음 안 차트 · 대체 내용 · 잉크 = 하나씩 건너뜀 · AlternateContent 안 묶음 = 건너뜀(이 시나리오는 돌린 묶음 하나만).
#   ※ 서버(5667)는 반드시 NEXA_SLIDE_NO_OFFICE=1 로 띄운 것이어야 한다 - 묶음이 있으면 needs_excel 이 참이라 아니면 가져오기 때 Excel 이 뜬다(mk_xlsxshape 와 같은 주의).
#   시험용 xlsx: 우리 내보내기는 묶음 · absoluteAnchor 를 만들지 않으므로 이 생성기가 손으로 짠 최소 통합 문서(zip · 고정 날짜 = 매번 같은 바이트)를
#     base64 로 시나리오에 품는다 → 시나리오가 POST /api/decks {action:'import', name '….xlsx', data}(server.py _import_xlsx → sheet_import.to_doc) 로 올린다(작업 공간 폴더에 미리 둘 것 없음).
#     XML 조각 = studio/tests/xlsx_shape_import_test.py 14절(sp_xml · grp_xml · abs_xml · at_off)과 같은 꼴 · 그림 = 이 생성기가 만든 40×20 PNG(zlib).
#   시트 꼴(화면 기본 칸 = sheet.js DEF_W 96 · DEF_H 24 와 같게 해 가져오기 px 와 화면 px 가 맞물리게):
#     sheetFormatPr defaultColWidth 13.7(col_px = int((256×13.7 + 18) ÷ 256 × 7) = 96) · defaultRowHeight 18pt customHeight(= 24px) ·
#     열 B 숨김(너비 13.7 = 기본 → cols 에 안 적힘 · hiddenCols ["B"]) · 열 C 너비 17.1(→ 120px · cols {C:120}) · 행 3 = 30pt(40px · rows {"3":40}) · 행 5 숨김(hiddenRows ["5"]).
#     열 왼쪽(px) A 0 · B 96(폭 0) · C 96 · D 216 · E 312 · F 408 · … L 984 · 행 위(px) 1 0 · 2 24 · 3 48 · 4 88 · 5 112(높이 0) · 6 112 · 7 136 · 8 160 · 9 184 · … 13 280 · 14 304.
#   drawing1.xml(문서 차례) 과 기대값(손 계산 - _GrpXf: x' = ox + (x − chOff.x) × sx · 맨 위 ox = 앵커 상자 왼쪽 위 · sx = 상자 w ÷ chExt · 안쪽 = off 자리 + ext/chExt 곱 · 왼쪽 위 → _px_cell):
#     ① 앵커 칸 그림 twoCellAnchor A14 ~ C17 → A14 0 0 · w = 96(C 왼쪽 96 − 0 · B 숨김) · h = 376 − 304 = 72 · 이름 d01-01(전과 같은 번호)
#     ② 바깥 묶음 twoCellAnchor D2 ~ H12 → 상자 (216, 24) 384 × 232 · chOff (1000, 1000) · chExt (768, 464) → sx = sy = 0.5
#        사각형 off (1000,1000) ext 200×100 → (216, 24) = D2 0 0 · 100×50 → shape1
#        타원 off (1240,1000) ext 160×160 → (336, 24) = E2 dx 24 · 80×80 → shape2
#        그림 off (1000,1240) ext 240×120 → (216, 144) = D7 dy 8 · 120×60 → 이름 d01-g01
#        안쪽 묶음 off (1240,1200) ext 480×240 · chOff (0,0) · chExt 960×480 → 원점 (336, 124) · 배율 0.5 × 0.5 = 0.25
#          안 사각형 off (0,0) ext 480×160 → (336, 124) = E6 dx 24 · dy 12(숨긴 행 5 건너뜀) · 120×40 → shape3
#          안 타원 off (480,240) ext 240×160 → (456, 184) = F9 dx 48 · 60×40 → shape4
#     ③ 절대 자리 그림 pos (1000, 300) ext 100×50 → L13 dx 16 · dy 20 · 100×50 · 이름 d01-a01
#     ④ 절대 자리 사각형 pos (130, 115) ext 80×40 → C6 dx 34(B 숨김 = 0 폭) · dy 3(행 5 숨김) · 80×40 → shape5
#     ⑤ 돌린 묶음(rot 5400000) twoCellAnchor J2 ~ L6 · 사각형 + 타원 → 통째 건너뜀 1 → 경고 "도형·글 상자·그 밖의 그림 1개는 옮기지 않았다(…)" 한 줄
#     → drawings 8 = 그림 3(d01-01 · d01-g01 · d01-a01) + 도형 5(shape1~5) · 근사 경고 없음.
#     생성 전 오프라인 확인: 같은 바이트를 NEXA_SLIDE_NO_OFFICE=1 로 sheet_import.to_doc(asset_root = 임시 폴더)에 넣어 위 값 · 경고 · 탭 꼴이 그대로 나옴을 실측했다.
#   화면: sheet.js renderDrawings x = G.colX[칸] + dx(G.colX[0] = 머리 폭 HW) → style.left − G.colX[0] = 위 절대 px(±3) · 크기 = w · h · G.colX/rowY 에 숨김 · 너비 · 높이 반영.
#     그림 data-did = 파일 이름 줄기(drawId - id 없는 그림) → d01-01 · d01-g01 · d01-a01 · img naturalWidth 40.
#   남는 것: 가져온 그림 assets/sheets/<가져온 id>/d01-01.png · d01-g01.png · d01-a01.png · 시트 원본 out/import/<시각>-zxg-….xlsx(+ .import.json) - 지우는 API 가 없다(시험 작업 공간 안).
# 실행: 나중에(5667 · testlock 이 빌 때 · NEXA_SLIDE_NO_OFFICE=1 서버) 협업 세션이 - 이 생성기는 JSON 만 만든다.
#   생성: ~/.pyenv/pyenv-win/versions/3.14.10/python.exe docs/dev/page-editor/collab-handoff/mk_xlsxgroup.py [--out <json>] [--xlsx <저장할 xlsx 경로 - 오프라인 확인용>]
import base64
import json
import struct
import sys
import zipfile
import zlib
from io import BytesIO
from pathlib import Path

SC = Path(__file__).resolve().parents[4] / "studio" / "tests" / "scenarios"
EMU = 9525
TAG = "zxg"


def jd(o):
    return json.dumps(o, ensure_ascii=False)


# ---------------------------------------------------------------- 시험용 xlsx(손으로 짠 최소 통합 문서)
def png(w=40, h=20, rgb=(0xC0, 0x30, 0x30)):
    """단색 PNG(w×h · 8비트 RGB) - 화면에서 naturalWidth 를 볼 수 있게 진짜 그림"""
    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    raw = b"".join(b"\x00" + bytes(rgb) * w for _ in range(h))
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b"")


XDNS = "http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing"
ANS = "http://schemas.openxmlformats.org/drawingml/2006/main"
RNS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
MNS = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
PR = "http://schemas.openxmlformats.org/package/2006/relationships"
NID = [10]  # cNvPr id 차례


def nid():
    NID[0] += 1
    return NID[0]


def e(px):
    return int(px * EMU)


def fill(c):
    return f'<a:solidFill><a:srgbClr val="{c}"/></a:solidFill>'


def ln(c="000000", w=12700):
    return f'<a:ln w="{w}">{fill(c)}</a:ln>'


def sp(prst, off, ext, c):
    """도형(xdr:sp) - off · ext = px(묶음 자식 좌표 · 절대 자리면 off 는 0)"""
    i = nid()
    return (f'<xdr:sp macro="" textlink=""><xdr:nvSpPr><xdr:cNvPr id="{i}" name="{prst} {i}"/><xdr:cNvSpPr/></xdr:nvSpPr>'
            f'<xdr:spPr><a:xfrm><a:off x="{e(off[0])}" y="{e(off[1])}"/><a:ext cx="{e(ext[0])}" cy="{e(ext[1])}"/></a:xfrm>'
            f'<a:prstGeom prst="{prst}"><a:avLst/></a:prstGeom>{fill(c)}{ln()}</xdr:spPr></xdr:sp>')


def pic(off, ext):
    i = nid()
    return (f'<xdr:pic><xdr:nvPicPr><xdr:cNvPr id="{i}" name="Picture {i}"/><xdr:cNvPicPr><a:picLocks noChangeAspect="1"/></xdr:cNvPicPr></xdr:nvPicPr>'
            f'<xdr:blipFill><a:blip r:embed="rId1"/><a:stretch><a:fillRect/></a:stretch></xdr:blipFill>'
            f'<xdr:spPr><a:xfrm><a:off x="{e(off[0])}" y="{e(off[1])}"/><a:ext cx="{e(ext[0])}" cy="{e(ext[1])}"/></a:xfrm>'
            f'<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></xdr:spPr></xdr:pic>')


def grp(body, off, ext, choff, chext, attrs=""):
    i = nid()
    return (f'<xdr:grpSp><xdr:nvGrpSpPr><xdr:cNvPr id="{i}" name="Group {i}"/><xdr:cNvGrpSpPr/></xdr:nvGrpSpPr><xdr:grpSpPr>'
            f'<a:xfrm{attrs}><a:off x="{e(off[0])}" y="{e(off[1])}"/><a:ext cx="{e(ext[0])}" cy="{e(ext[1])}"/>'
            f'<a:chOff x="{e(choff[0])}" y="{e(choff[1])}"/><a:chExt cx="{e(chext[0])}" cy="{e(chext[1])}"/></a:xfrm></xdr:grpSpPr>{body}</xdr:grpSp>')


def two(fr, to, body):
    """twoCellAnchor - fr/to = (열, 행) 0 부터 · 오프셋 0"""
    f = f"<xdr:from><xdr:col>{fr[0]}</xdr:col><xdr:colOff>0</xdr:colOff><xdr:row>{fr[1]}</xdr:row><xdr:rowOff>0</xdr:rowOff></xdr:from>"
    t = f"<xdr:to><xdr:col>{to[0]}</xdr:col><xdr:colOff>0</xdr:colOff><xdr:row>{to[1]}</xdr:row><xdr:rowOff>0</xdr:rowOff></xdr:to>"
    return f"<xdr:twoCellAnchor>{f}{t}{body}<xdr:clientData/></xdr:twoCellAnchor>"


def absa(pos, ext, body):
    return f'<xdr:absoluteAnchor><xdr:pos x="{e(pos[0])}" y="{e(pos[1])}"/><xdr:ext cx="{e(ext[0])}" cy="{e(ext[1])}"/>{body}<xdr:clientData/></xdr:absoluteAnchor>'


def drawing_xml():
    NID[0] = 10
    inner = grp(sp("rect", (0, 0), (480, 160), "70AD47") + sp("ellipse", (480, 240), (240, 160), "FFC000"),
                off=(1240, 1200), ext=(480, 240), choff=(0, 0), chext=(960, 480))
    outer = grp(sp("rect", (1000, 1000), (200, 100), "4472C4") + sp("ellipse", (1240, 1000), (160, 160), "ED7D31") + pic((1000, 1240), (240, 120)) + inner,
                off=(216, 24), ext=(384, 232), choff=(1000, 1000), chext=(768, 464))
    rot = grp(sp("rect", (0, 0), (100, 50), "7030A0") + sp("ellipse", (100, 0), (100, 50), "7030A0"),
              off=(792, 24), ext=(200, 100), choff=(0, 0), chext=(200, 100), attrs=' rot="5400000"')
    ancs = [
        two((0, 13), (2, 16), pic((0, 0), (96, 72))),       # ① 앵커 칸 그림 A14 ~ C17
        two((3, 1), (7, 11), outer),                        # ② 바깥 묶음 D2 ~ H12(중첩 · 배율 · 묶음 안 그림)
        absa((1000, 300), (100, 50), pic((0, 0), (100, 50))),  # ③ 절대 자리 그림
        absa((130, 115), (80, 40), sp("rect", (0, 0), (80, 40), "5B9BD5")),  # ④ 절대 자리 사각형(숨긴 열 B · 행 5 · 행 3 높이)
        two((9, 1), (11, 5), rot),                          # ⑤ 돌린 묶음 J2 ~ L6 = 통째 건너뜀 1
    ]
    return f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<xdr:wsDr xmlns:xdr="{XDNS}" xmlns:a="{ANS}" xmlns:r="{RNS}">' + "".join(ancs) + "</xdr:wsDr>"


SHEET = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<worksheet xmlns="{MNS}" xmlns:r="{RNS}">'
         '<sheetFormatPr defaultColWidth="13.7" defaultRowHeight="18" customHeight="1"/>'
         '<cols><col min="2" max="2" width="13.7" hidden="1" customWidth="1"/><col min="3" max="3" width="17.1" customWidth="1"/></cols>'
         '<sheetData><row r="1"><c r="A1"><v>1</v></c></row><row r="3" ht="30" customHeight="1"><c r="A3"><v>3</v></c></row>'
         '<row r="5" hidden="1"><c r="A5"><v>5</v></c></row></sheetData><drawing r:id="rId1"/></worksheet>')
PARTS = {
    "[Content_Types].xml": ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/>'
                            '<Default Extension="png" ContentType="image/png"/>'
                            '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
                            '<Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
                            '<Override PartName="/xl/drawings/drawing1.xml" ContentType="application/vnd.openxmlformats-officedocument.drawing+xml"/></Types>'),
    "_rels/.rels": (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<Relationships xmlns="{PR}">'
                    '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>'),
    "xl/workbook.xml": (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<workbook xmlns="{MNS}" xmlns:r="{RNS}">'
                        '<sheets><sheet name="묶음" sheetId="1" r:id="rId1"/></sheets></workbook>'),
    "xl/_rels/workbook.xml.rels": (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<Relationships xmlns="{PR}">'
                                   '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/></Relationships>'),
    "xl/worksheets/sheet1.xml": SHEET,
    "xl/worksheets/_rels/sheet1.xml.rels": (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<Relationships xmlns="{PR}">'
                                            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/drawing" Target="../drawings/drawing1.xml"/></Relationships>'),
    "xl/drawings/_rels/drawing1.xml.rels": (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<Relationships xmlns="{PR}">'
                                            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="../media/image1.png"/></Relationships>'),
}


def build_xlsx():
    """시험용 xlsx 바이트 - 고정 날짜(1980-01-01)라 매번 같다"""
    buf = BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for name, text in {**PARTS, "xl/drawings/drawing1.xml": drawing_xml()}.items():
            z.writestr(zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0)), text.encode("utf-8"), zipfile.ZIP_DEFLATED)
        z.writestr(zipfile.ZipInfo("xl/media/image1.png", (1980, 1, 1, 0, 0, 0)), png(), zipfile.ZIP_STORED)
    return buf.getvalue()


# ---------------------------------------------------------------- 기대값(머리 주석의 손 계산)
# (화면 id, type, shape | None, at, dx, dy, w, h, 절대 px x, y, 그림 파일 이름 | None)
WANT = [
    ["d01-01", "image", None, "A14", 0, 0, 96, 72, 0, 304, "d01-01.png"],
    ["shape1", "shape", "rect", "D2", 0, 0, 100, 50, 216, 24, None],
    ["shape2", "shape", "ellipse", "E2", 24, 0, 80, 80, 336, 24, None],
    ["d01-g01", "image", None, "D7", 0, 8, 120, 60, 216, 144, "d01-g01.png"],
    ["shape3", "shape", "rect", "E6", 24, 12, 120, 40, 336, 124, None],
    ["shape4", "shape", "ellipse", "F9", 48, 0, 60, 40, 456, 184, None],
    ["d01-a01", "image", None, "L13", 16, 20, 100, 50, 1000, 300, "d01-a01.png"],
    ["shape5", "shape", "rect", "C6", 34, 3, 80, 40, 130, 115, None],
]
FILLS = {"shape1": "#4472C4", "shape2": "#ED7D31", "shape3": "#70AD47", "shape4": "#FFC000", "shape5": "#5B9BD5"}
TABW = {"hiddenCols": ["B"], "hiddenRows": ["5"], "cols": {"C": 120}, "rows": {"3": 40}}
SKIPW = "도형·글 상자·그 밖의 그림 1개는 옮기지 않았다(Excel 이 있는 PC 에서 가져오면 그림으로 옮긴다)"
# drawing1.xml 꼴(수) - 앵커 5 · 묶음 3(바깥 · 안쪽 · 돌린) · 절대 자리 2 · 그림 3 · 도형 7(바깥 2 · 안쪽 2 · 돌린 2 · 절대 1) · rot 1
XC = {"two": 3, "abs": 2, "grp": 3, "pic": 3, "sp": 7, "rot": 1}
# 속성 탭(고르기만) - 절대 자리 그림 · 안쪽 묶음 사각형 · 묶음 안 그림
PROPW = [["d01-a01", {"id": "d01-a01", "at": "L13", "dx": "16", "dy": "20", "w": "100", "h": "50"}],
         ["shape3", {"id": "shape3", "at": "E6", "dx": "24", "dy": "12", "w": "120", "h": "40"}],
         ["d01-g01", {"id": "d01-g01", "at": "D7", "dx": "0", "dy": "8", "w": "120", "h": "60"}]]

# ---------------------------------------------------------------- 공용(모든 단계 앞)
H = r"""const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s); const J=(o)=>JSON.stringify(o);
const SK=(o)=>Array.isArray(o)?o.map(SK):o&&typeof o==='object'?Object.keys(o).sort().reduce((a,k)=>(a[k]=SK(o[k]),a),{}):o; const JK=(o)=>J(SK(o));
const SS=(k)=>sessionStorage.getItem(k); const SSset=(k,v)=>sessionStorage.setItem(k,typeof v==='string'?v:J(v)); const SSdel=(k)=>sessionStorage.removeItem(k);
const SJ=(k)=>{ try{ return JSON.parse(sessionStorage.getItem(k)||'null'); }catch(e){ return null; } };
const srv=async(id)=>{ const r=await fetch('/api/deck/'+encodeURIComponent(id),{cache:'no-store'}); let j=null; try{ j=await r.json(); }catch(e){} return {st:r.status,j}; };
const post=async(u,b)=>{ const r=await fetch(u,{method:'POST',headers:{'Content-Type':'application/json'},body:J(b||{})}); let j=null; try{ j=await r.json(); }catch(e){} return {st:r.status,j}; };
const DRS=(d)=>((((d||{}).sheets||[])[0]||{}).drawings||[]);
const DID=(d,i)=>String(d.id||(String(d.src||'').split('/').pop()||'').replace(/\.[^.]+$/,'')||'img'+(i+1));
const WANT=__WANT__, FILLS=__FILLS__, TABW=__TABW__, SKIPW=__SKIPW__, XC=__XC__, PROPW=__PROPW__;
"""

# 시트 편집기(가져온 문서) 도우미 - 본보기 mk_xlsxshape.py SHE 와 같은 고르기 · 속성 탭 열기
SHE = r"""const N=NexaSheet, X=N.x, S=N.S;
if(S.ti!==0){ X.switchTab(0); await w(600); }
const side=async()=>{ document.body.classList.remove('noside'); NexaSheetSide.showTab('props'); await w(250); NexaSheetSide.renderProps(true); await w(250); return !!q('#sp-props'); };
const blur=()=>{ const a=document.activeElement; if(a&&a!==document.body&&a.blur) a.blur(); };
const pickD=async(id)=>{ X.drawPick(id); await w(200); await side(); blur(); return J([...(S.drawSel||[])])===J([id]); };
const unsel=async()=>{ S.drawSel=null; X.markDrawings(); await w(200); };
const PV=()=>{ const h=q('#sp-props'); const v=(s)=>{ const e=h?h.querySelector(s):null; return e?e.value:null; };
  return {id:v('[data-d="id"]'), at:v('[data-d="at"]'), dx:v('[data-d="dx"]'), dy:v('[data-d="dy"]'), w:v('[data-d="w"]'), h:v('[data-d="h"]')}; };
"""

WAIT_IMP = r"""const ID=SS('zxg_id'); if(!ID) return '가져온 시트 id 없음(zxg_id)';
await until(()=>window.NexaSheet&&NexaSheet.S&&NexaSheet.S.id===ID&&NexaSheet.S.deck&&document.body.dataset.ready==='1'&&window.NexaSheetSide&&q('#draws .drw[data-did="shape1"]'),20000); await w(600);
if(!(window.NexaSheet&&NexaSheet.S&&NexaSheet.S.id===ID)) return '가져온 시트 '+ID+' 가 뜨지 않았다 · 지금 '+location.pathname+location.search;
"""


def sub(js, **kw):
    for k, v in kw.items():
        js = js.replace("__" + k + "__", v)
    return js


def step(name, js, **kw):
    d = {"name": name, "js": sub(H, WANT=jd(WANT), FILLS=jd(FILLS), TABW=jd(TABW), SKIPW=jd(SKIPW), XC=jd(XC), PROPW=jd(PROPW)) + js}
    d.update(kw)
    return d


# ---------------------------------------------------------------- ⓪ 준비 - 품은 xlsx 꼴 확인
UNZ = r"""const unzip1=async(buf,name)=>{ const dv=new DataView(buf), u8=new Uint8Array(buf), td=new TextDecoder(); let e=buf.byteLength-22; while(e>=0&&dv.getUint32(e,true)!==0x06054b50) e--; if(e<0) return null;
  let p=dv.getUint32(e+16,true); const n=dv.getUint16(e+10,true);
  for(let i=0;i<n;i++){ const m=dv.getUint16(p+10,true), cs=dv.getUint32(p+20,true), fl=dv.getUint16(p+28,true), xl=dv.getUint16(p+30,true), cl=dv.getUint16(p+32,true), lo=dv.getUint32(p+42,true); const nm=td.decode(u8.subarray(p+46,p+46+fl));
    if(nm===name){ const s0=lo+30+dv.getUint16(lo+26,true)+dv.getUint16(lo+28,true), data=u8.subarray(s0,s0+cs); if(m===0) return td.decode(data); return await new Response(new Blob([data]).stream().pipeThrough(new DecompressionStream('deflate-raw'))).text(); }
    p+=46+fl+xl+cl; } return null; };
const cnt=(s,x)=>String(s||'').split(x).length-1;
const XB=__XB__.replace(/-/g,'+').replace(/_/g,'/'); const u8=Uint8Array.from(atob(XB),c=>c.charCodeAt(0));
"""
MAKE = r"""if(SS('zxg-lang')===null) SSset('zxg-lang',J(localStorage.getItem('nexa-lang')));
for(const k of Object.keys(sessionStorage)) if(/^zxg_/.test(k)) SSdel(k);
const xml=await unzip1(u8.buffer,'xl/drawings/drawing1.xml'); const r={size:u8.length, dr:!!xml};
r.c={two:cnt(xml,'<xdr:twoCellAnchor>'), abs:cnt(xml,'<xdr:absoluteAnchor>'), grp:cnt(xml,'<xdr:grpSp>'), pic:cnt(xml,'<xdr:pic>'), sp:cnt(xml,'<xdr:sp '), rot:cnt(xml,'<a:xfrm rot="5400000">')};
const sh=await unzip1(u8.buffer,'xl/worksheets/sheet1.xml'); r.sh=!!sh&&/hidden="1" customWidth/.test(sh)&&/<row r="5" hidden="1">/.test(sh)&&/ht="30" customHeight="1"/.test(sh);
return (r.dr&&JK(r.c)===JK(XC)&&r.sh)||J(r);"""

# ---------------------------------------------------------------- ① 가져오기
IMP = r"""const imp=await post('/api/decks',{action:'import',name:'zxg-'+Date.now()+'.xlsx',title:'XLSX 묶음 · 절대 자리 가져오기 시험',data:XB});
const r={st:imp.st, kind:imp.j&&imp.j.kind, err:imp.j&&imp.j.error, ws:imp.j&&imp.j.warnings};
if(imp.j&&imp.j.id){ SSset('zxg_id',imp.j.id); SSset('zxg_res',imp.j); const d=await srv(imp.j.id); r.dst=d.st; SSset('zxg_doc',d.j); }
return (r.st===200&&r.kind==='sheet'&&!!SS('zxg_id')&&r.dst===200)||J(r);"""

# ---------------------------------------------------------------- ② drawings 대조
DRW = r"""const d=SJ('zxg_doc'), id=SS('zxg_id'); if(!d||!id) return '앞 단계에서 가져온 시트 문서 없음(zxg_doc)';
const ds=DRS(d); const r={n:ds.length, bad:[]};
WANT.forEach((e,i)=>{ const o=ds[i]; if(!o){ r.bad.push({want:e[0],miss:true}); return; }
  const got=[DID(o,i), o.type, o.type==='shape'?o.shape:null, o.at, o.dx, o.dy, o.w, o.h];
  if(JK(got)!==JK(e.slice(0,8))) r.bad.push({i,got,want:e.slice(0,8)});
  if(e[10]&&![e[10],'d01-01.png'].map(n=>'assets/sheets/'+id+'/'+n).includes(o.src)) r.bad.push({i,src:o.src,want:e[10]});
  if(o.type==='shape'&&(o.fill!==FILLS[o.id]||JK(o.line)!==JK({c:'#000000',w:1}))) r.bad.push({i,fill:o.fill,line:o.line}); });
r.ids=ds.filter(o=>o.type==='shape').map(o=>o.id); r.idOk=J(r.ids)===J(['shape1','shape2','shape3','shape4','shape5']);
r.imgs=ds.filter(o=>o.type==='image').length;
return (r.n===WANT.length&&!r.bad.length&&r.idOk&&r.imgs===3)||J(r);"""

# ---------------------------------------------------------------- ③ 경고 · 탭 꼴
WRN = r"""const res=SJ('zxg_res'), d=SJ('zxg_doc'); if(!res||!d) return '앞 단계 가져오기 응답 없음(zxg_res)';
const ws=(res.warnings||[]).map(String); const t=(d.sheets||[])[0]||{};
const r={ws, skip:ws.filter(x=>x===SKIPW).length, other:ws.filter(x=>/도형|비슷한 모양|옮기지 않았다/.test(x)&&x!==SKIPW), tab:{hiddenCols:t.hiddenCols, hiddenRows:t.hiddenRows, cols:t.cols, rows:t.rows}};
return (r.skip===1&&!r.other.length&&JK(r.tab)===JK(TABW))||J(r);"""

NAV = r"""const id=SS('zxg_id'); if(!id) return '앞 단계에서 가져온 문서 id 없음(zxg_id)';
setTimeout(()=>{ location.href='/studio/sheet.html?deck='+encodeURIComponent(id)+'&lang=ko'; },30); return true;"""

# ---------------------------------------------------------------- ④ 화면 자리
POS = WAIT_IMP + SHE + r"""const G=X.G, x0=G.colX[0], y0=G.rowY[0]; const r={bad:[], grid:{}};
r.grid={b:G.colX[2]-G.colX[1], c:G.colX[3]-G.colX[2], d:G.colX[4]-G.colX[3], r3:G.rowY[3]-G.rowY[2], r5:G.rowY[5]-G.rowY[4], r6:G.rowY[6]-G.rowY[5]};
const gridOk=JK(r.grid)===JK({b:0,c:120,d:96,r3:40,r5:0,r6:24});
for(const e of WANT){ const el=q('#draws .drw[data-did="'+e[0]+'"]'); if(!el){ r.bad.push({id:e[0],noEl:true}); continue; }
  const b=[parseFloat(el.style.left)-x0, parseFloat(el.style.top)-y0, parseFloat(el.style.width), parseFloat(el.style.height)], a=[e[8],e[9],e[6],e[7]];
  if(b.some((v,k)=>!(Math.abs(v-a[k])<=3))) r.bad.push({id:e[0],got:b,want:a}); }
r.n=document.querySelectorAll('#draws .drw').length; r.shapes=document.querySelectorAll('#draws .drw.shape').length;
return (gridOk&&!r.bad.length&&r.n===8&&r.shapes===5)||J(r);"""

# ---------------------------------------------------------------- ⑤ 그림 로드
IMGL = WAIT_IMP + r"""const ids=['d01-01','d01-g01','d01-a01'];
await until(()=>ids.every(id=>{ const el=q('#draws img.drw[data-did="'+id+'"]'); return el&&el.complete; }),15000);
const r=ids.map(id=>{ const el=q('#draws img.drw[data-did="'+id+'"]'); return el?{id, nw:el.naturalWidth, nh:el.naturalHeight, vis:el.style.visibility||'', src:el.getAttribute('src')}:{id, miss:true}; });
return r.every(x=>x.nw===40&&x.nh===20&&x.vis!=='hidden'&&/d01-(g|a)?01\.png/.test(x.src||''))||J(r);"""

# ---------------------------------------------------------------- ⑥ 속성 탭
PROP = WAIT_IMP + SHE + r"""const r={bad:[]}; await unsel();
for(const [id,e] of PROPW){ const ok=await pickD(id); const p=PV(); const got={}; for(const k of Object.keys(e)) got[k]=p[k];
  if(!ok||JK(got)!==JK(e)) r.bad.push({id,ok,got,want:e}); }
await unsel(); r.dirty=!!S.dirty;
return (!r.bad.length&&!r.dirty)||J(r);"""

# ---------------------------------------------------------------- ⑦ 정리
CLEAN = r"""const v=JSON.parse(SS('zxg-lang')||'null'); if(v===null) localStorage.removeItem('nexa-lang'); else localStorage.setItem('nexa-lang',v); SSdel('zxg-lang');
const id=SS('zxg_id'); const r={id};
if(id){ const x=await post('/api/decks',{action:'delete',id}); r.del=x.st===200||(x.st===400&&/없는/.test((x.j&&x.j.error)||'')); }
for(const k of Object.keys(sessionStorage)) if(/^zxg_/.test(k)) SSdel(k);
const lst=await (await fetch('/api/decks',{cache:'no-store'})).text(); r.left=!!id&&lst.includes('"'+id+'"'); r.lang=localStorage.getItem('nexa-lang'); r.ss=SS('zxg-lang');
return (!!id&&r.del&&!r.left&&r.ss===null&&r.lang===v)||J(r);"""

HOME = "/studio/#tbltest/1"


def build():
    # base64url(- · _)로 품는다 - 표준 base64 의 '/' 가 이어져 한 줄 JS 안에 '//' 가 생기지 않게(생성기 규칙) · JS 가 표준 base64 로 되돌려 쓴다(서버 b64decode validate)
    xb = base64.urlsafe_b64encode(build_xlsx()).decode("ascii")
    u = sub(UNZ, XB=jd(xb))
    xbj = "const XB=" + jd(xb) + ".replace(/-/g,'+').replace(/_/g,'/');\n"
    p0 = [
        step("⓪ 준비 - nexa-lang 처음 값 sessionStorage zxg-lang 에 · zxg_* 지움 · 품은 시험 xlsx(손으로 짠 최소 통합 문서) 의 drawing1.xml = twoCellAnchor 3 · absoluteAnchor 2 · "
             "grpSp 3(바깥 · 안쪽 · 돌린) · pic 3 · sp 7 · rot 5400000 1 · sheet1.xml 에 열 B 숨김 · 행 3 30pt · 행 5 숨김", u + MAKE),
        step("① (서버 NEXA_SLIDE_NO_OFFICE=1 필수 - 아니면 묶음 때문에 Excel 이 뜬다) POST /api/decks {action:'import', name 'zxg-….xlsx', data(품은 base64)} → 200 · kind sheet · "
             "id 를 sessionStorage zxg_id 에 · 문서를 zxg_doc 에", xbj + IMP, timeout=180000),
        step("② 가져온 drawings 8 - 문서 차례 [그림 d01-01 A14 96×72 · shape1 rect D2 100×50 · shape2 ellipse E2 dx24 80×80 · 그림 d01-g01 D7 dy8 120×60 · "
             "shape3 rect E6 dx24 dy12 120×40(안쪽 묶음 배율 0.25) · shape4 ellipse F9 dx48 60×40 · 그림 d01-a01 L13 dx16 dy20 100×50(절대 자리) · shape5 rect C6 dx34 dy3 80×40(절대 자리 · 숨긴 B · 5)] · "
             "src = assets/sheets/<id>/d01-01 · d01-g01 · d01-a01.png(같은 media 파트면 d01-01.png 공유 허용 · 0.26.74) · 채움 · 선 그대로 · 돌린 묶음 자식 없음", DRW),
        step("③ 가져오기 경고 = '도형·글 상자·그 밖의 그림 1개는 옮기지 않았다(…)' 한 줄(돌린 묶음 통째 1) · 그 밖의 도형 · 근사 줄 없음 · 탭 hiddenCols [B] · hiddenRows [5] · cols {C:120} · rows {3:40}", WRN),
        step("(옮김) 가져온 시트 열기 - /studio/sheet.html?deck=<sessionStorage zxg_id>&lang=ko", NAV, wait=4000),
        step("④ 가져온 시트 화면 - G.colX/rowY: B 폭 0 · C 120 · D 96 · 행 3 40 · 행 5 0 · 행 6 24 · #draws .drw 8(도형 5) 의 style left − colX[0] · top − rowY[0] · width · height 가 "
             "손 계산 절대 px(±3 - 묶음 자식 _GrpXf · 절대 자리 pos ÷ 9525)와 같음", POS, timeout=60000),
        step("⑤ 그림 셋 로드 - #draws img.drw[data-did=d01-01 · d01-g01 · d01-a01] complete · naturalWidth 40 · naturalHeight 20(품은 PNG) · 숨김(onerror) 아님", IMGL, timeout=60000),
        step("⑥ 속성 탭(#sp-props) - 하나씩 고르기: d01-a01 이름 · 고정 칸 L13 · 16 · 20 · 100 × 50 / shape3 E6 · 24 · 12 · 120 × 40 / d01-g01 D7 · 0 · 8 · 120 × 60 → 고름 풂 · 고치지 않음(S.dirty 거짓)",
             PROP, timeout=90000),
    ]
    p1 = [step("⑦ 정리 - nexa-lang 되돌림 · 가져온 시트 지우기(휴지통) · /api/decks 목록에 없음 · sessionStorage zxg_* · zxg-lang 지움 "
               "(가져온 그림 assets/sheets/<id>/d01-01 · d01-g01 · d01-a01.png · 시트 원본 out/import/<시각>-zxg-….xlsx 는 지우는 API 가 없어 남는다)", CLEAN, timeout=60000)]
    return {"base": "http://127.0.0.1:5667", "timeout": 600, "pages": [
        {"url": HOME, "wait": 2500, "steps": p0},
        {"url": "/studio/?h=2#tbltest/1", "wait": 2500, "steps": p1}]}


if __name__ == "__main__":
    if "--xlsx" in sys.argv:
        Path(sys.argv[sys.argv.index("--xlsx") + 1]).write_bytes(build_xlsx())
    out = Path(sys.argv[sys.argv.index("--out") + 1]) if "--out" in sys.argv else SC / "xlsxgroup_test.json"
    doc = build()
    out.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print("ok", out.name, sum(len(p["steps"]) for p in doc["pages"]), "단계")
