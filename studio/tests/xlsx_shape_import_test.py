# -*- coding: utf-8 -*-
"""XLSX 도형 · 선 가져오기(0.26.68) 시험 - Excel 이 없을 때(파일 안 그림 길) xdr:sp · xdr:cxnSp 를 시트 벡터 도형(type shape)으로 읽는다.
보는 것: sheet_import._sp_drawing(모양 다섯 · roundRect adj → radius · 회전 · 돌린 상자 되돌리기 · flipH/V · 선 flip 네 조합과 양끝 맞바꿈 · 선 모양 9가지 ·
  화살촉 종류 · 채움 단색/투명도/테마 색/색 변형/style fillRef/noFill/그라데이션/무늬 · 선 noFill · 그림자 · 빛 · 부드러운 가장자리 · 링크 · 여러 문단 글 · 글 상자 ·
  꺾인 연결선 근사 · 건너뜀(triangle · custGeom · 선 회전)) · _import_pictures(메모리 zip - 변형 없는 묶음 · 대체 내용 · 깨진 앵커 = 건너뜀 · id · 경고 문구) ·
  묶음 풀기(0.26.69 - 1단 · 중첩 · 배율 · chOff · 묶음 안 그림 이름 dNN-gMM · 못 옮긴 자식 수 · 돌린 묶음 통째 1) · 절대 자리 앵커(그림 · 도형 · 묶음 · 숨긴 열 · 행) ·
  export_xlsx 의 역(XlsxWriter 메모리 통합 문서 → export_xlsx._shape_fx → _import_pictures 되읽기) · 결과 문서가 sheet_doc.validate 를 통과.
파일을 쓰지 않는다(전부 메모리) · 서버 · Office 없음 · import_drawings · to_doc 는 부르지 않는다.
  python studio/tests/xlsx_shape_import_test.py"""
import io
import os
import sys
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

os.environ["NEXA_SLIDE_NO_OFFICE"] = "1"  # 이 시험은 Excel 길(import_drawings)을 부르지 않지만 혹시라도 - 기존 시험(no_office_test)과 같은 안전장치
STUDIO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDIO))
os.environ.setdefault("NEXA_SLIDE_WORKSPACE", str(STUDIO.parent / "example"))
for _s in (sys.stdout, sys.stderr):
    _s.reconfigure(encoding="utf-8", errors="replace")
import export_xlsx as XL  # noqa: E402
import import_pptx as IP  # noqa: E402 - 색 변형 계산(_hsl_mod)의 기대값
import shape_style as SS  # noqa: E402
import sheet_doc as SD  # noqa: E402
import sheet_import as SI  # noqa: E402 - _sp_drawing · _sp_ctx · _sp_line · _import_pictures(순수 · 메모리)만

fails, n = [], 0


def check(name, ok, got=None):
    global n
    n += 1
    print(("OK   " if ok else "FAIL ") + name + ("" if ok else f" → {got!r}"))
    if not ok:
        fails.append(name)


XDNS = "http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing"
ANS = "http://schemas.openxmlformats.org/drawingml/2006/main"
RNS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
NSD = f'xmlns:xdr="{XDNS}" xmlns:a="{ANS}" xmlns:r="{RNS}"'
XD, A = "{" + XDNS + "}", "{" + ANS + "}"
EMU = 9525
ACC = {"accent1": "4472C4", "accent2": "ED7D31", "accent3": "A5A5A5", "accent4": "FFC000", "accent5": "5B9BD5", "accent6": "70AD47"}
THEME = (f'<a:theme xmlns:a="{ANS}" name="t"><a:themeElements><a:clrScheme name="t">'
         '<a:dk1><a:sysClr val="windowText" lastClr="000000"/></a:dk1><a:lt1><a:sysClr val="window" lastClr="FFFFFF"/></a:lt1>'
         '<a:dk2><a:srgbClr val="44546A"/></a:dk2><a:lt2><a:srgbClr val="E7E6E6"/></a:lt2>'
         + "".join(f'<a:{k}><a:srgbClr val="{v}"/></a:{k}>' for k, v in ACC.items())
         + '<a:hlink><a:srgbClr val="0563C1"/></a:hlink><a:folHlink><a:srgbClr val="954F72"/></a:folHlink></a:clrScheme>'
         '<a:fmtScheme name="m"><a:fillStyleLst><a:solidFill><a:schemeClr val="phClr"/></a:solidFill><a:gradFill/><a:gradFill/></a:fillStyleLst>'
         '<a:lnStyleLst><a:ln w="6350"/><a:ln w="12700"/><a:ln w="19050"/></a:lnStyleLst></a:fmtScheme></a:themeElements></a:theme>')
CTX = SI._sp_ctx(THEME)
TAB = {"cols": {}, "rows": {}, "_defW": 64, "_defH": 20}
HRELS = {"rId1": ("https://example.com/a", True), "rId2": ("#탭!A1", False), "rId3": ("file:///c:/x.txt", True)}
check("_sp_ctx - 테마 색 · fillStyleLst 태그 · lnStyleLst 굵기", CTX["scheme"].get("accent1") == "4472C4" and CTX["fills"] == ["solidFill", "gradFill", "gradFill"]
      and CTX["lnw"] == [6350, 12700, 19050], CTX)
check("_sp_ctx - 테마 없음 = Office 기본 굵기 · 빈 표", SI._sp_ctx("")["lnw"] == [6350, 12700, 19050] and SI._sp_ctx("")["fills"] == [])


def anchor_xml(body, fr=(1, 0, 2, 0), to=(3, 0, 5, 0), one=None):
    """앵커 글 - fr/to = (열, 열 오프셋 px, 행, 행 오프셋 px) · one = (w, h) px 면 oneCellAnchor"""
    f = (f"<xdr:from><xdr:col>{fr[0]}</xdr:col><xdr:colOff>{fr[1] * EMU}</xdr:colOff><xdr:row>{fr[2]}</xdr:row><xdr:rowOff>{fr[3] * EMU}</xdr:rowOff></xdr:from>")
    if one:
        return f'<xdr:oneCellAnchor>{f}<xdr:ext cx="{one[0] * EMU}" cy="{one[1] * EMU}"/>{body}<xdr:clientData/></xdr:oneCellAnchor>'
    t = f"<xdr:to><xdr:col>{to[0]}</xdr:col><xdr:colOff>{to[1] * EMU}</xdr:colOff><xdr:row>{to[2]}</xdr:row><xdr:rowOff>{to[3] * EMU}</xdr:rowOff></xdr:to>"
    return f'<xdr:twoCellAnchor editAs="oneCell">{f}{t}{body}<xdr:clientData/></xdr:twoCellAnchor>'


def sp_xml(prst="rect", fill="", ln="", xf="", extra="", name="Rectangle 1", txbox=False, link="", text=None, style="", geom=None, tag="sp", ext=(128, 60)):
    """도형 글(xdr:sp · tag cxnSp 면 연결선) - spPr = xfrm · prstGeom · 채움 · 선 · 그 밖(effectLst)"""
    tb = ' txBox="1"' if txbox else ""
    if tag == "sp":
        nv = f'<xdr:nvSpPr><xdr:cNvPr id="2" name="{name}">{link}</xdr:cNvPr><xdr:cNvSpPr{tb}/></xdr:nvSpPr>'
    else:
        nv = f'<xdr:nvCxnSpPr><xdr:cNvPr id="2" name="{name}">{link}</xdr:cNvPr><xdr:cNvCxnSpPr/></xdr:nvCxnSpPr>'
    g = geom if geom is not None else f'<a:prstGeom prst="{prst}"><a:avLst/></a:prstGeom>'
    tx = ""
    if text is not None:
        tx = '<xdr:txBody><a:bodyPr/><a:lstStyle/>' + "".join(f"<a:p>{p}</a:p>" for p in text) + "</xdr:txBody>"
    return (f'<xdr:{tag} macro="">{nv}<xdr:spPr><a:xfrm{xf}><a:off x="0" y="0"/><a:ext cx="{ext[0] * EMU}" cy="{ext[1] * EMU}"/></a:xfrm>'
            f"{g}{fill}{ln}{extra}</xdr:spPr>{style}{tx}</xdr:{tag}>")


def conv(body, **kw):
    """도형 글 → (_sp_drawing 결과, near)"""
    a = ET.fromstring(anchor_xml(body, **kw).replace(">", f" {NSD}>", 1))  # 첫 태그(앵커)에 이름공간 선언
    node = a.find(XD + "sp") if a.find(XD + "sp") is not None else a.find(XD + "cxnSp")
    near = []
    return SI._sp_drawing(TAB, a, node, CTX, HRELS, near), near


def solid(c, mods=""):
    return f'<a:solidFill><a:srgbClr val="{c}">{mods}</a:srgbClr></a:solidFill>' if mods else f'<a:solidFill><a:srgbClr val="{c}"/></a:solidFill>'


def ln(w=12700, c="000000", dash="", ends="", inner=None):
    body = inner if inner is not None else solid(c)
    return f'<a:ln w="{w}">{body}{dash}{ends}</a:ln>'


BOX = {"at": "B3", "dx": 0, "dy": 0, "w": 128, "h": 60}
LN1 = {"c": "#000000", "w": 1}
CLOSED = []  # 검사 통과를 볼 닫힌 도형 · 선 모음

# ---- 1. 모양 다섯 · 둥근 모서리 adj
for name, prst, geom, want in [
    ("rect", "rect", None, {"shape": "rect"}),
    ("ellipse", "ellipse", None, {"shape": "ellipse"}),
    ("roundRect adj 없음 = round", "roundRect", None, {"shape": "round"}),
    ("roundRect adj 16667(내보내기 기본) = round", "roundRect", '<a:prstGeom prst="roundRect"><a:avLst><a:gd name="adj" fmla="val 16667"/></a:avLst></a:prstGeom>', {"shape": "round"}),
    ("roundRect adj 12500 = rect + radius 7.5(짧은 변 60 × 0.125)", "roundRect", '<a:prstGeom prst="roundRect"><a:avLst><a:gd name="adj" fmla="val 12500"/></a:avLst></a:prstGeom>', {"shape": "rect", "radius": 7.5}),
    ("roundRect adj 50000 = rect + radius 30", "roundRect", '<a:prstGeom prst="roundRect"><a:avLst><a:gd name="adj" fmla="val 50000"/></a:avLst></a:prstGeom>', {"shape": "rect", "radius": 30}),
    ("roundRect adj 0 = rect(모서리 없음)", "roundRect", '<a:prstGeom prst="roundRect"><a:avLst><a:gd name="adj" fmla="val 0"/></a:avLst></a:prstGeom>', {"shape": "rect"}),
]:
    d, near = conv(sp_xml(prst, solid("FF0000"), ln(25400, "0000FF"), geom=geom))
    check(f"모양 {name}", d == {**want, **BOX, "fill": "#FF0000", "line": {"c": "#0000FF", "w": 2}} and near == [], (d, near))
    CLOSED.append(d)
for prst, want in [("line", "line"), ("straightConnector1", "line")]:
    d, near = conv(sp_xml(prst, "", ln(), tag="cxnSp", name="Straight Connector 1"))
    check(f"선 모양 {prst} → {want}", d == {"shape": want, **BOX, "line": LN1} and near == [], (d, near))
    CLOSED.append(d)

# ---- 2. 회전 · 돌린 상자 · 뒤집기(닫힌 도형)
d, near = conv(sp_xml("rect", solid("FF0000"), ln(), xf=' rot="1800000"'))
check("회전 30° (xfrm rot 1800000) → rot 30 · 자리 그대로", d.get("rot") == 30 and d["at"] == "B3" and (d["w"], d["h"]) == (128, 60), d)
CLOSED.append(d)
d, near = conv(sp_xml("rect", solid("FF0000"), ln(), xf=' rot="1234567"'))
check("회전 20.6° - 0.1 단위로", d.get("rot") == 20.6, d)
# 90°: 엑셀 앵커 = 돌린 뒤 상자(40×100 · 왼쪽 30px) → 돌리기 전 100×40 · 가운데 같음 → A2 + dy 10
d, near = conv(sp_xml("rect", solid("FF0000"), ln(), xf=' rot="5400000"', ext=(100, 40)), fr=(0, 30, 0, 0), one=(40, 100))
check("회전 90° - 돌린 뒤 상자 앵커를 돌리기 전 상자로(_pic_unrot · A2 dy 10 · 100×40)",
      (d["at"], d["dx"], d["dy"], d["w"], d["h"], d.get("rot")) == ("A2", 0, 10, 100, 40, 90), d)
CLOSED.append(d)
d, near = conv(sp_xml("ellipse", solid("FF0000"), ln(), xf=' flipH="1" flipV="1"'))
check("닫힌 도형 flipH · flipV → true", d.get("flipH") is True and d.get("flipV") is True and "flip" not in d, d)
CLOSED.append(d)

# ---- 3. 선 뒤집기 네 조합 · 양끝 맞바꿈
TRI_T = '<a:tailEnd type="triangle"/>'
for xf, want_flip, want_head, name in [("", False, None, "뒤집기 없음 = 끝(tail) 머리 · head 키 없음"),
                                       (' flipV="1"', True, None, "flipV = flip"),
                                       (' flipH="1"', True, "start", "flipH = flip + 양끝 맞바꿈(끝 머리 → 시작)"),
                                       (' flipH="1" flipV="1"', False, "start", "flipH + flipV = flip 없음 + 양끝 맞바꿈")]:
    d, near = conv(sp_xml("line", "", ln(ends=TRI_T), xf=xf, tag="cxnSp", name="Straight Arrow Connector 1"))
    check(f"선 {name}", d["shape"] == "arrow" and bool(d.get("flip")) == want_flip and d.get("head") == want_head and near == [], d)
    CLOSED.append(d)
d, near = conv(sp_xml("line", "", ln(ends='<a:headEnd type="oval" w="sm" len="sm"/><a:tailEnd type="stealth" w="lg" len="lg"/>'), xf=' flipH="1"', tag="cxnSp"))
check("flipH - 따로 고른 화살촉도 양끝이 바뀐다(시작 stealth lg · 끝 oval sm)",
      d.get("arrowStart") == {"type": "stealth", "size": "lg"} and d.get("arrowEnd") == {"type": "oval", "size": "sm"} and d.get("flip") is True, d)
CLOSED.append(d)

# ---- 4. 화살촉 · 머리
for ends, name, want in [
    ('<a:headEnd type="triangle"/><a:tailEnd type="triangle"/>', "옛 꼴 양쪽 = arrow head both", {"shape": "arrow", "head": "both"}),
    ('<a:headEnd type="triangle"/>', "옛 꼴 시작만 = arrow head start", {"shape": "arrow", "head": "start"}),
    ('<a:tailEnd type="none"/>', "type none = 머리 없음 = line", {"shape": "line"}),
]:
    d, near = conv(sp_xml("line", "", ln(ends=ends), tag="cxnSp", name="Straight Connector 3"))
    got = {k: v for k, v in d.items() if k in ("shape", "head", "arrowStart", "arrowEnd")}
    check(f"화살촉 {name}", got == want, d)
    CLOSED.append(d)
d, near = conv(sp_xml("line", "", ln(), tag="cxnSp", name="Straight Arrow Connector 4"))
check("머리 없는 화살표(이름 Straight Arrow Connector · 끝 없음) = arrow head none(내보내기 head none 의 역)", d.get("shape") == "arrow" and d.get("head") == "none", d)
CLOSED.append(d)
for t in SS.ARROW_TYPES[1:]:
    for size in SS.ARROW_SIZES:
        d, near = conv(sp_xml("line", "", ln(ends=f'<a:tailEnd type="{t}" w="{size}" len="{size}"/>'), tag="cxnSp", name="Straight Connector 5"))
        if d != {"shape": "line", **BOX, "line": LN1, "arrowEnd": {"type": t, "size": size}}:
            check(f"화살촉 종류 {t} {size}", False, d)
            break
    else:
        continue
    break
else:
    check("화살촉 종류 5가지 × 크기 3 - line + arrowEnd {type, size}(이름이 선이면 line)", True)
d, near = conv(sp_xml("line", "", ln(ends='<a:headEnd type="triangle"/><a:tailEnd type="diamond" len="lg"/>'), tag="cxnSp", name="Straight Arrow Connector 6"))
check("옛 꼴 삼각 + 새 꼴 섞임 - 옛 꼴은 보통 크기 삼각으로 채움 · 화살표 이름이면 arrow",
      d.get("shape") == "arrow" and d.get("arrowStart") == {"type": "triangle", "size": "med"} and d.get("arrowEnd") == {"type": "diamond", "size": "lg"}, d)
CLOSED.append(d)
# export_xlsx 의 끝 글(shape_style.ends_xml)의 역 - 문서 → 끝 글 → 다시 읽기
for o in [{"shape": "arrow"}, {"shape": "arrow", "head": "both"}, {"shape": "arrow", "head": "start"}, {"shape": "line", "arrowStart": {"type": "oval", "size": "sm"}},
          {"shape": "line", "arrowEnd": {"type": "arrow", "size": "lg"}, "arrowStart": {"type": "diamond", "size": "med"}}]:
    name = "Straight Arrow Connector 1" if o["shape"] == "arrow" else "Straight Connector 1"
    d, near = conv(sp_xml("line", "", ln(ends=SS.ends_xml(o)), tag="cxnSp", name=name))
    got = {k: v for k, v in d.items() if k in ("shape", "head", "arrowStart", "arrowEnd")}
    check(f"ends_xml 의 역 {o}", got == o, got)

# ---- 5. 선 모양 9가지 - 그림 테두리(border_from_ln)와 같은 규칙
bad = []
for dname in SS.DASHES:
    pd = f'<a:prstDash val="{SS.LN_DASH[dname]}"/>' if dname in SS.LN_DASH else ""
    x = ln(31750, "C00000", pd)
    got = SI._sp_line(ET.fromstring(x.replace("<a:ln", f"<a:ln {NSD}", 1)), None, CTX, [])
    ref = SS.border_from_ln(ET.fromstring(x.replace("<a:ln", f"<a:ln {NSD}", 1)))
    want = {"c": "#C00000", "w": 2.5, **({"dash": SS.DASH_FROM[SS.LN_DASH[dname]]} if dname in SS.LN_DASH else {})}
    if got != want or got != ref:
        bad.append((dname, got, ref))
check("선 모양 9가지 - prstDash → DASH_FROM(sysDot → dot) · border_from_ln 과 같은 결과", bad == [], bad)
for x, want, name in [
    (ln(12700, inner='<a:solidFill><a:srgbClr val="00FF00"><a:alpha val="50000"/></a:srgbClr></a:solidFill>'), {"c": "#00FF0080", "w": 1}, "투명도 50% → #RRGGBB80"),
    ('<a:ln><a:solidFill><a:srgbClr val="00FF00"/></a:solidFill></a:ln>', {"c": "#00FF00", "w": 1}, "굵기 없음 · style 없음 = 1pt"),
    (ln(600000), {"c": "#000000", "w": 20}, "굵기 47pt → 20(상한)"),
    (ln(12700, dash='<a:custDash><a:ds d="100000" sp="100000"/></a:custDash>'), {"c": "#000000", "w": 1, "dash": "dash"}, "사용자 점선 = dash(근사)"),
]:
    near = []
    got = SI._sp_line(ET.fromstring(x.replace("<a:ln", f"<a:ln {NSD}", 1)), None, CTX, near)
    check(f"선 {name}", got == want, (got, near))
check("선 noFill · 굵기 0 · 완전 투명 = None", [SI._sp_line(ET.fromstring(x.replace("<a:ln", f"<a:ln {NSD}", 1)), None, CTX, []) for x in
                                         ['<a:ln w="12700"><a:noFill/></a:ln>', ln(0), ln(12700, inner='<a:solidFill><a:srgbClr val="00FF00"><a:alpha val="0"/></a:srgbClr></a:solidFill>')]]
      == [None, None, None])
d, near = conv(sp_xml("rect", solid("FFFFFF"), '<a:ln w="12700"><a:noFill/></a:ln>'))
check("닫힌 도형 선 noFill → line: null", d.get("line", "x") is None, d)
CLOSED.append(d)
d, near = conv(sp_xml("rect", solid("FFFFFF"), ""))
check("닫힌 도형 a:ln 없음 · style 없음 = line: null(DrawingML 기본 = 선 없음)", d.get("line", "x") is None, d)
d, near = conv(sp_xml("line", "", '<a:ln w="12700"><a:noFill/></a:ln>', tag="cxnSp"))
check("선 noFill = 옮기지 않음(None - 시트 선은 line 을 없앨 수 없다)", d is None, d)

# ---- 6. 채움
H = IP._hsl_mod
for fill, want, wnear, name in [
    (solid("FF0000", '<a:alpha val="80000"/>'), "#FF0000CC", False, "단색 + 투명도 80% → #FF0000CC"),
    ('<a:solidFill><a:schemeClr val="accent1"/></a:solidFill>', "#4472C4", False, "테마 색 accent1"),
    ('<a:solidFill><a:schemeClr val="bg1"/></a:solidFill>', "#FFFFFF", False, "테마 별칭 bg1 = lt1"),
    ('<a:solidFill><a:schemeClr val="accent2"><a:lumMod val="75000"/></a:schemeClr></a:solidFill>', "#" + H("ED7D31", [("lumMod", 0.75)]), False, "색 변형 lumMod 75%(import_pptx._color · _hsl_mod 그대로)"),
    ('<a:solidFill><a:schemeClr val="accent1"><a:lumMod val="60000"/><a:lumOff val="40000"/></a:schemeClr></a:solidFill>', "#" + H("4472C4", [("lumMod", 0.6), ("lumOff", 0.4)]), False, "lumMod + lumOff"),
    ('<a:solidFill><a:srgbClr val="808080"><a:tint val="50000"/></a:srgbClr></a:solidFill>', "#" + H("808080", [("tint", 0.5)]), False, "srgbClr + tint"),
    ('<a:solidFill><a:sysClr val="window" lastClr="FFFFFF"/></a:solidFill>', "#FFFFFF", False, "sysClr lastClr"),
    ('<a:solidFill><a:prstClr val="red"/></a:solidFill>', "#FF0000", False, "prstClr red"),
    ('<a:solidFill><a:schemeClr val="accent1"><a:hueMod val="50000"/></a:schemeClr></a:solidFill>', "#4472C4", True, "모르는 변형 hueMod - 바탕 색 + 근사"),
    ('<a:gradFill><a:gsLst><a:gs pos="0"><a:srgbClr val="FF0000"/></a:gs><a:gs pos="100000"><a:srgbClr val="0000FF"/></a:gs></a:gsLst><a:lin ang="5400000" scaled="0"/></a:gradFill>',
     {"gradient": {"angle": 90, "stops": ["#FF0000", "#0000FF"]}}, False, "선형 그라데이션 90° 고른 정지점 → 색 목록"),
    ('<a:gradFill><a:gsLst><a:gs pos="30000"><a:srgbClr val="00FF00"/></a:gs><a:gs pos="0"><a:srgbClr val="FF0000"/></a:gs><a:gs pos="100000"><a:schemeClr val="accent1"/></a:gs></a:gsLst><a:lin ang="0"/></a:gradFill>',
     {"gradient": {"angle": 0, "stops": [[0.0, "#FF0000"], [0.3, "#00FF00"], [1.0, "#4472C4"]]}}, False, "고르지 않은 정지점 → [[위치, 색]] · 위치 순 · 테마 색"),
    ('<a:gradFill><a:gsLst><a:gs pos="0"><a:srgbClr val="FF0000"/></a:gs><a:gs pos="100000"><a:srgbClr val="0000FF"/></a:gs></a:gsLst><a:path path="circle"/></a:gradFill>',
     "#FF0000", True, "방사형 그라데이션 = 첫 색 + 근사"),
    ('<a:pattFill prst="pct5"><a:fgClr><a:srgbClr val="FF0000"/></a:fgClr><a:bgClr><a:srgbClr val="FFFFFF"/></a:bgClr></a:pattFill>', None, True, "무늬 = 채움 없음 + 근사"),
    ('<a:noFill/>', None, False, "noFill = fill 키 없음"),
    ("", None, False, "채움 요소 · style 없음 = 채움 없음"),
]:
    d, near = conv(sp_xml("rect", fill, ln()))
    check(f"채움 {name}", d.get("fill") == want and ("fill" in d) == (want is not None) and bool(near) == wnear, (d.get("fill"), near))
    CLOSED.append(d)
d, near = conv(sp_xml("rect", solid("FF0000", '<a:alpha val="50000"/>'), ln()))
check("투명도 50% = #FF000080(내보내기 _shape_sp alpha 의 역)", d.get("fill") == "#FF000080", d)
# 테두리 export(_shape_sp) 의 그라데이션 글(grad_fill_xml)의 역
g = SS.grad_fill_xml(135, [(0, "112233", ""), (0.5, "445566", '<a:alpha val="50000"/>'), (1, "778899", "")])
d, near = conv(sp_xml("rect", g, ln()))
check("grad_fill_xml 의 역 - 135° · 세 색 · 반투명 정지점", d.get("fill") == {"gradient": {"angle": 135, "stops": ["#112233", "#44556680", "#778899"]}} and near == [], d.get("fill"))

# ---- 7. xdr:style(엑셀 기본 도형) - fillRef · lnRef
STYLE = ('<xdr:style><a:lnRef idx="2"><a:schemeClr val="accent1"><a:shade val="50000"/></a:schemeClr></a:lnRef><a:fillRef idx="1"><a:schemeClr val="accent1"/></a:fillRef>'
         '<a:effectRef idx="0"><a:schemeClr val="accent1"/></a:effectRef><a:fontRef idx="minor"><a:schemeClr val="lt1"/></a:fontRef></xdr:style>')
d, near = conv(sp_xml("rect", "", "", style=STYLE))
check("style 만 있는 엑셀 기본 도형 - 채움 = fillRef 색 · 선 = lnRef 색(shade) · 굵기 = 테마 lnStyleLst[2] 1pt",
      d.get("fill") == "#4472C4" and d.get("line") == {"c": "#" + H("4472C4", [("shade", 0.5)]), "w": 1} and near == [], (d, near))
CLOSED.append(d)
d, near = conv(sp_xml("rect", solid("00FF00"), '<a:ln w="38100"/>', style=STYLE))
check("spPr 채움이 style 을 이긴다 · a:ln 에 채움이 없으면 lnRef 색 + a:ln 굵기(3pt)", d.get("fill") == "#00FF00" and d.get("line") == {"c": "#" + H("4472C4", [("shade", 0.5)]), "w": 3}, d)
d, near = conv(sp_xml("rect", "", "", style=STYLE.replace('fillRef idx="1"', 'fillRef idx="0"').replace('lnRef idx="2"', 'lnRef idx="0"')))
check("fillRef · lnRef idx 0 = 채움 없음 · 선 없음", "fill" not in d and d.get("line", "x") is None and near == [], d)
d, near = conv(sp_xml("rect", "", "", style=STYLE.replace('fillRef idx="1"', 'fillRef idx="3"')))
check("fillRef idx 3(테마 그라데이션) = ref 색 단색 + 근사", d.get("fill") == "#4472C4" and "fill" in near, (d, near))

# ---- 8. 그림자 · 빛 · 부드러운 가장자리
for sh, name in [(True, "true(고정 글 SHADOW_TRUE_XML)"), ({"blur": 10, "dx": -4, "dy": 5, "color": "#112233", "alpha": 0.5}, "객체(blur · dx · dy · 색 · alpha)"),
                 ({"blur": 6, "dx": 2, "dy": 3, "color": "#000000", "alpha": 0.3}, "기본값과 같은 객체 - true 가 아니라 객체로"),
                 ({"blur": 0, "dx": 0, "dy": 8, "color": "#FF0000", "alpha": 1}, "아래로만 · 불투명")]:
    d, near = conv(sp_xml("rect", solid("FFFFFF"), ln(), extra=SS.shadow_xml(sh)))
    check(f"그림자 {name} - shadow_xml 의 역", d.get("shadow") == sh and near == [], d.get("shadow"))
    CLOSED.append(d)
d, near = conv(sp_xml("rect", solid("FFFFFF"), ln(), extra='<a:effectLst><a:outerShdw blurRad="50800" dist="38100" dir="2700000" algn="tl"><a:prstClr val="black"><a:alpha val="40000"/></a:prstClr></a:outerShdw></a:effectLst>'))
check("엑셀 바깥 그림자 프리셋 → 객체(blur 5.3 · 45° 4px · 검정 40%)", d.get("shadow") == {"blur": 5.3, "dx": 2.8, "dy": 2.8, "color": "#000000", "alpha": 0.4}, d.get("shadow"))
CLOSED.append(d)
for o in [{"effect": "glow"}, {"effect": "glow", "effectLevel": 3, "effectColor": "#00FF00"}, {"effect": "softEdge", "effectLevel": 1}, {"effect": "softEdge"},
          {"effect": "glow", "effectLevel": 1, "shadow": True}]:
    d, near = conv(sp_xml("rect", solid("FFFFFF"), ln(), extra=SS.shape_fx_xml(o)))
    got = {k: d[k] for k in ("effect", "effectLevel", "effectColor", "shadow") if k in d}
    check(f"도형 효과 {o} - shape_fx_xml 의 역(fx_of_shape)", got == o and near == [], (got, near))
    CLOSED.append(d)
d, near = conv(sp_xml("rect", solid("FFFFFF"), ln(), extra='<a:effectLst><a:glow rad="63500"><a:srgbClr val="FF0000"/></a:glow><a:reflection/></a:effectLst>'))
check("우리 수준이 아닌 빛 · 반사 = 버림 + 근사", "effect" not in d and near == ["fx"], (d, near))

# ---- 9. 링크 · 글 · 글 상자
for lk, want in [('<a:hlinkClick r:id="rId1"/>', "https://example.com/a"), ('<a:hlinkClick r:id="rId2"/>', "#탭!A1"), ('<a:hlinkClick r:id="rId3"/>', None)]:
    d, near = conv(sp_xml("rect", solid("FFFFFF"), ln(), link=lk))
    check(f"링크 {want}", d.get("link") == want, d)
    CLOSED.append(d)
d, near = conv(sp_xml("line", "", ln(), tag="cxnSp", link='<a:hlinkClick r:id="rId1"/>'))
check("선의 링크는 버림(시트 선에 없다) + 근사", "link" not in d and near == ["fx"], (d, near))
d, near = conv(sp_xml("rect", solid("FFFFFF"), ln(), text=['<a:r><a:rPr b="1"/><a:t>가</a:t></a:r><a:r><a:t>나</a:t></a:r>', '<a:r><a:t>둘</a:t></a:r><a:br/><a:r><a:t>셋</a:t></a:r>',
                                                          '<a:endParaRPr/>', '<a:fld id="{1}" type="slidenum"><a:t>7</a:t></a:fld>']))
check("글 - run 잇기 · 문단 = 줄바꿈 · a:br = 줄바꿈 · 빈 문단 · 필드 글", d.get("text") == "가나\n둘\n셋\n\n7", d.get("text"))
CLOSED.append(d)
d, near = conv(sp_xml("rect", solid("FFFFFF"), ln(), text=["<a:endParaRPr/>"]))
check("빈 글 = text 키 없음", "text" not in d, d)
d, near = conv(sp_xml("rect", '<a:noFill/>', '<a:ln><a:noFill/></a:ln>', txbox=True, name="TextBox 1", text=["<a:r><a:t>글 상자</a:t></a:r>"]))
check("글 상자(txBox=1 · 채움 · 선 없음) = rect + text · line null · fill 없음", d == {"shape": "rect", **BOX, "line": None, "text": "글 상자"}, d)
CLOSED.append(d)

# ---- 10. 근사 · 건너뜀
for prst in ("bentConnector3", "curvedConnector3", "bentConnector2"):
    d, near = conv(sp_xml(prst, "", ln(ends=TRI_T), tag="cxnSp", name="Elbow Connector 1"))
    check(f"{prst} → 직선 근사(arrow · 근사 표시)", d is not None and d["shape"] == "arrow" and "geom" in near, (d, near))
    CLOSED.append(d)
for body, name in [(sp_xml("triangle", solid("FF0000"), ln()), "triangle"),
                   (sp_xml("rect", solid("FF0000"), ln(), geom='<a:custGeom><a:pathLst/></a:custGeom>'), "custGeom"),
                   (sp_xml("line", "", ln(), xf=' rot="2700000"', tag="cxnSp"), "선 회전 45°"),
                   (sp_xml("rect", solid("FF0000"), ln(), geom=""), "prstGeom 없음")]:
    d, near = conv(body)
    check(f"건너뜀 {name} → None", d is None, d)
d, near = conv(sp_xml("line", "", ln(), tag="cxnSp"), to=(1, 0, 2, 0))
check("길이 0 선 → None", d is None, d)
d, near = conv(sp_xml("line", "", ln(), tag="cxnSp"), to=(1, 0, 6, 0))
check("세로 선(w 0 · h 80)", d is not None and (d["w"], d["h"]) == (0, 80), d)
CLOSED.append(d)
d, near = conv(sp_xml("rect", solid("FF0000"), ln()), fr=(2, 10, 1, 5), to=(4, 20, 3, 15))
check("자리 · 크기 - from C2 + (10, 5)px · to E4 + (20, 15)px → w 138 · h 50", (d["at"], d["dx"], d["dy"], d["w"], d["h"]) == ("C2", 10, 5, 138, 50), d)

# ---- 11. 검사 통과(sheet_doc.validate)
DOC = {"kind": "sheet", "id": "s", "title": "s", "sheets": [{"id": "t1", "name": "S", "cells": {}, "drawings": [{"type": "shape", "id": f"shape{i + 1}", **o} for i, o in enumerate(CLOSED) if o]}]}
check(f"가져온 도형 {len(DOC['sheets'][0]['drawings'])}개가 sheet_doc.validate 를 통과", SD.validate(DOC) is None, SD.validate(DOC))

# ---- 12. _import_pictures(메모리 zip) - 건너뜀 · id · 경고 · 예외는 그 도형만
WS = ('<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"/>')
RELS = ('<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/drawing" Target="../drawings/drawing1.xml"/></Relationships>')
DRELS = ('<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
         '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink" Target="https://example.com/b" TargetMode="External"/></Relationships>')
BROKEN = anchor_xml(sp_xml("rect", solid("FF0000"), ln())).replace("<xdr:col>1</xdr:col>", "<xdr:col>x</xdr:col>", 1)
ANCS = [anchor_xml(sp_xml("rect", solid("FF0000"), ln(), link='<a:hlinkClick r:id="rId1"/>')),
        anchor_xml(sp_xml("triangle", solid("FF0000"), ln())),
        anchor_xml(sp_xml("line", "", ln(ends=TRI_T), tag="cxnSp", name="Straight Arrow Connector 2")),
        anchor_xml('<xdr:grpSp><xdr:nvGrpSpPr><xdr:cNvPr id="9" name="Group 1"/><xdr:cNvGrpSpPr/></xdr:nvGrpSpPr><xdr:grpSpPr/>' + sp_xml("rect", solid("FF0000"), ln()) + "</xdr:grpSp>"),
        anchor_xml('<mc:AlternateContent xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006"><mc:Choice Requires="a14">' + sp_xml("rect") + "</mc:Choice></mc:AlternateContent>"),
        anchor_xml(sp_xml("rect", solid("FF0000"), ln(), geom='<a:custGeom><a:pathLst/></a:custGeom>')),
        BROKEN,
        anchor_xml(sp_xml("bentConnector3", "", ln(), tag="cxnSp")),
        anchor_xml(sp_xml("ellipse", "", "", style=STYLE), fr=(5, 0, 1, 0), to=(7, 0, 4, 0)),
        '<xdr:absoluteAnchor><xdr:pos x="0" y="0"/><xdr:ext cx="952500" cy="952500"/>' + sp_xml("rect", solid("FF0000"), ln()) + "<xdr:clientData/></xdr:absoluteAnchor>"]
DRAW = f'<xdr:wsDr {NSD}>' + "".join(ANCS) + "</xdr:wsDr>"


def mem_zip(files):
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        for k, v in files.items():
            z.writestr(k, v)
    return zipfile.ZipFile(io.BytesIO(b.getvalue()))


Z = mem_zip({"xl/worksheets/sheet1.xml": WS, "xl/worksheets/_rels/sheet1.xml.rels": RELS, "xl/drawings/drawing1.xml": DRAW,
             "xl/drawings/_rels/drawing1.xml.rels": DRELS, "xl/theme/theme1.xml": THEME})
tab = {"id": "t1", "name": "S", "cells": {}, "_part": "xl/worksheets/sheet1.xml", "cols": {}, "_defW": 64, "_defH": 20,
       "drawings": [{"type": "shape", "id": "shape1", "shape": "rect", "at": "A1", "w": 10, "h": 10}]}
warns = []
SI._import_pictures(Z, [tab], Path("never-written"), "assets/sheets/x", warns)
got = tab["drawings"][1:]
check("옮긴 도형 5개(사각형 · 화살표 · 꺾인 선 근사 · style 타원 · 절대 자리 사각형 A1 100×100 - 0.26.69) · 차례 그대로", [g.get("shape") for g in got] == ["rect", "arrow", "line", "ellipse", "rect"] and (got[-1]["at"], got[-1]["w"], got[-1]["h"]) == ("A1", 100, 100), got)
check("id - 탭에 있던 shape1 과 겹치지 않게 shape2~6", [g.get("id") for g in got] == ["shape2", "shape3", "shape4", "shape5", "shape6"], [g.get("id") for g in got])
check("링크(drawing 관계) · style 타원 채움 · 자리 F2", got and got[0].get("link") == "https://example.com/b" and got[3].get("fill") == "#4472C4" and got[3].get("at") == "F2", got)
check("경고 - 못 옮긴 것만(triangle · 변형 없는 묶음 · 대체 내용 · custGeom · 깨진 앵커 = 5) · 근사 한 줄",
      warns == ["도형·글 상자·그 밖의 그림 5개는 옮기지 않았다(Excel 이 있는 PC 에서 가져오면 그림으로 옮긴다)",
                "도형 1개는 비슷한 모양 · 색으로 옮겼다(꺾인 · 굽은 연결선은 직선 · 무늬 · 그림 채움은 채움 없이 · 테마 그라데이션 채움은 단색 · 그 밖의 효과는 빼고)"], warns)
for k in [k for k in tab if k.startswith("_")]:
    tab.pop(k)
v = SD.validate({"kind": "sheet", "id": "s", "title": "s", "sheets": [tab]})
check("_import_pictures 결과 탭이 sheet_doc.validate 를 통과", v is None, v)
warns2, tab2 = [], {"id": "t1", "name": "S", "cells": {}, "_part": "xl/worksheets/sheet1.xml", "cols": {}, "_defW": 64, "_defH": 20}
SI._import_pictures(mem_zip({"xl/worksheets/sheet1.xml": WS, "xl/worksheets/_rels/sheet1.xml.rels": RELS,
                             "xl/drawings/drawing1.xml": f'<xdr:wsDr {NSD}>' + ANCS[1] + ANCS[3] + "</xdr:wsDr>"}), [tab2], Path("never-written"), "x", warns2)
check("옮긴 도형이 없으면 전과 같은 경고 하나(테마 없는 파일)", warns2 == ["도형·글 상자·그 밖의 그림 2개는 옮기지 않았다(Excel 이 있는 PC 에서 가져오면 그림으로 옮긴다)"] and "drawings" not in tab2, (warns2, tab2))



class FakeDest:
    """그림 자산 폴더 자리 - 파일을 쓰지 않고 이름 · 크기만 적는다(_import_pictures 의 mkdir · / · write_bytes)"""
    store = {}

    def __init__(self, p="d"):
        self.p = p

    def mkdir(self, **k):
        pass

    def __truediv__(self, name):
        return FakeDest(self.p + "/" + name)

    def write_bytes(self, b):
        FakeDest.store[self.p] = len(b)


PIC = ('<xdr:pic><xdr:nvPicPr><xdr:cNvPr id="3" name="Picture 1"/><xdr:cNvPicPr/></xdr:nvPicPr><xdr:blipFill><a:blip r:embed="rId5"/><a:stretch><a:fillRect/></a:stretch></xdr:blipFill>'
       f'<xdr:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{128 * EMU}" cy="{60 * EMU}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></xdr:spPr></xdr:pic>')
DRELS5 = DRELS.replace("</Relationships>", '<Relationship Id="rId5" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="../media/image1.png"/>'
                      '<Relationship Id="rId6" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="../media/image2.png"/>'
                      '<Relationship Id="rId7" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="../media/image3.png"/></Relationships>')
PIC2, PIC3 = PIC.replace('r:embed="rId5"', 'r:embed="rId6"'), PIC.replace('r:embed="rId5"', 'r:embed="rId7"')  # 다른 media 파트(0.26.74 - 같은 파트는 파일을 한 번만 쓴다)
MEDIA = {"xl/media/image1.png": b"\x89PNG-", "xl/media/image2.png": b"\x89PNG-2", "xl/media/image3.png": b"\x89PNG-3"}
tab3, w3 = {"id": "t1", "name": "S", "cells": {}, "_part": "xl/worksheets/sheet1.xml", "cols": {}, "_defW": 64, "_defH": 20}, []
SI._import_pictures(mem_zip({"xl/worksheets/_rels/sheet1.xml.rels": RELS, "xl/drawings/_rels/drawing1.xml.rels": DRELS5, **MEDIA,
                             "xl/drawings/drawing1.xml": f'<xdr:wsDr {NSD}>' + ANCS[0] + anchor_xml(PIC) + ANCS[2] + anchor_xml(PIC2, fr=(4, 2, 1, 3), to=(6, 0, 5, 0)) + "</xdr:wsDr>"}),
                    [tab3], FakeDest(), "assets/sheets/x", w3)
imgs = [o for o in tab3.get("drawings") or [] if o.get("type") == "image"]
check("도형 사이의 그림 - 파일 이름 번호는 전처럼 그림만 센다(d01-01 · d01-02) · 자리 · 크기는 같은 _anchor_box",
      [o.get("src") for o in imgs] == ["assets/sheets/x/d01-01.png", "assets/sheets/x/d01-02.png"] and [(o["at"], o["dx"], o["dy"], o["w"], o["h"]) for o in imgs] == [("B3", 0, 0, 128, 60), ("E2", 2, 3, 126, 77)]
      and [o.get("type") for o in tab3["drawings"]] == ["shape", "image", "shape", "image"] and w3 == [], (tab3.get("drawings"), w3))

# ---- 13. export_xlsx 의 역 - XlsxWriter 메모리 통합 문서(글 상자 옵션 = export_xlsx._export 와 같은 식) → _shape_fx → _import_pictures
import xlsxwriter  # noqa: E402
from xlsxwriter.utility import xl_cell_to_rowcol  # noqa: E402


class MemPath:
    store = {}

    def __init__(self, p):
        self.p = str(p)

    def read_bytes(self):
        return MemPath.store[self.p]

    def write_bytes(self, b):
        MemPath.store[self.p] = b


SRC = [
    {"type": "shape", "id": "a", "shape": "rect", "at": "B2", "dx": 4, "dy": 6, "w": 160, "h": 80, "fill": "#EEEEEE", "line": {"c": "#0000FF", "w": 2.5, "dash": "dash"}, "text": "가 <b>&\n둘째 줄"},
    {"type": "shape", "id": "b", "shape": "round", "at": "F2", "w": 120, "h": 60, "fill": "#FF000080", "line": None, "rot": 30, "flipH": True},
    {"type": "shape", "id": "c", "shape": "ellipse", "at": "B10", "w": 100, "h": 100, "fill": {"gradient": {"angle": 45, "stops": ["#FF0000", "#0000FF"]}}, "line": {"c": "#333333", "w": 1},
     "shadow": {"blur": 8, "dx": 3, "dy": 4, "color": "#222222", "alpha": 0.4}, "link": "https://example.com/c"},
    {"type": "shape", "id": "d", "shape": "rect", "at": "F10", "w": 120, "h": 50, "radius": 10, "line": {"c": "#00AA00", "w": 1, "dash": "lgDashDot"}, "effect": "glow", "effectLevel": 1, "effectColor": "#00FF00"},
    {"type": "shape", "id": "e", "shape": "rect", "at": "B18", "w": 100, "h": 40, "rot": 90, "line": {"c": "#333333", "w": 1}},
    {"type": "shape", "id": "l1", "shape": "line", "at": "J2", "dx": 4, "dy": 12, "w": 160, "h": 0, "line": {"c": "#000000", "w": 1}},
    {"type": "shape", "id": "l2", "shape": "arrow", "at": "J6", "w": 120, "h": 60, "flip": True, "line": {"c": "#C00000", "w": 2, "dash": "sysDash"}, "head": "both"},
    {"type": "shape", "id": "l3", "shape": "line", "at": "J12", "w": 100, "h": 40, "line": {"c": "#0000FF80", "w": 1.5}, "arrowStart": {"type": "oval", "size": "sm"}, "arrowEnd": {"type": "stealth", "size": "lg"}},
    {"type": "shape", "id": "l4", "shape": "arrow", "at": "J18", "w": 100, "h": 40, "line": {"c": "#000000", "w": 1}},
]
check("왕복 원본 문서가 검사 통과", SD.validate({"kind": "sheet", "id": "s", "title": "s", "sheets": [{"id": "t1", "name": "S", "cells": {}, "drawings": SRC}]}) is None)
buf = io.BytesIO()
wb = xlsxwriter.Workbook(buf, {"in_memory": True})
ws = wb.add_worksheet("S")
fx = []
for dr in SRC:  # export_xlsx._export 의 도형 분기와 같은 옵션(선 · 화살표 = 빈 자리 표시 글 상자 · 닫힌 도형 = 채움 · 선 · 글 · 링크)
    r0, c0 = xl_cell_to_rowcol(dr["at"])
    if dr["shape"] in XL.LINE_SHAPES:
        ws.insert_textbox(r0, c0, "", {"width": int(dr["w"]), "height": int(dr["h"]), "x_offset": dr.get("dx", 0), "y_offset": dr.get("dy", 0), "object_position": 1,
                                       "fill": {"none": True}, "line": {"none": True}})
        fx.append(dr)
        continue
    grad = SS.gradient(dr.get("fill"))
    fill = XL._shape_rgb(grad[1][0][1] if grad else dr.get("fill"))
    opt = {"width": max(8, int(dr["w"])), "height": max(8, int(dr["h"])), "x_offset": dr.get("dx", 0), "y_offset": dr.get("dy", 0), "object_position": 1,
           "fill": {"color": fill[0], "transparency": fill[1]} if fill else {"none": True}, "align": {"vertical": "middle", "horizontal": "center"}}
    lnv = dr.get("line", {})
    if lnv is None:
        opt["line"] = {"none": True}
    else:
        lc = XL._shape_rgb(lnv.get("c")) or ("#333333", 0)
        opt["line"] = {"color": lc[0], "width": float(lnv.get("w", 1)), "transparency": lc[1]}
        if lnv.get("dash") in XL.XL_DASH:
            opt["line"]["dash_type"] = XL.XL_DASH[lnv["dash"]]
    if dr.get("link"):
        opt["url"] = dr["link"]
    ws.insert_textbox(r0, c0, str(dr.get("text") or ""), opt)
    cells = XL._rot_cells(ws, dr, r0, c0, opt)
    fx.append({**dr, "_rotCells": cells} if cells else dr)
wb.close()
MemPath.store["o.xlsx"] = buf.getvalue()
_path = XL.Path
XL.Path = MemPath
try:
    XL._shape_fx("o.xlsx", fx, [])
finally:
    XL.Path = _path
zx = zipfile.ZipFile(io.BytesIO(MemPath.store["o.xlsx"]))
dname = next(k for k in zx.namelist() if k.startswith("xl/drawings/drawing"))
sheet_part = "xl/worksheets/sheet1.xml"
check("내보낸 drawing 에 xdr:cxnSp 4개 · xdr:sp 5개", zx.read(dname).decode("utf-8").count("<xdr:cxnSp") == 4 and zx.read(dname).decode("utf-8").count("<xdr:sp ") == 5)
rt, rw = {"id": "t1", "name": "S", "cells": {}, "_part": sheet_part, "cols": {}, "_defW": 64, "_defH": 20}, []
SI._import_pictures(zx, [rt], Path("never-written"), "x", rw)
back = {s["id"]: b for s, b in zip(SRC, rt.get("drawings") or [])}
check("왕복 - 도형 9개 · 경고 없음", len(rt.get("drawings") or []) == 9 and rw == [], (rt.get("drawings"), rw))


def same(i, want, keys=None):
    b = {k: v for k, v in (back.get(i) or {}).items() if k not in ("type", "id")}
    w = {"dx": 0, "dy": 0, **{k: v for k, v in want.items() if k not in ("type", "id")}}  # dx · dy 없음 = 0
    if keys:
        b, w = {k: b.get(k) for k in keys}, {k: w.get(k) for k in keys}
    check(f"왕복 {i} - {sorted(w)}", b == w, (b, w))


S = {s["id"]: s for s in SRC}
same("a", S["a"])  # 사각형 · 채움 · 선 점선 · 글 두 문단
same("b", {**S["b"], "fill": "#FF000080"})  # 둥근 모서리(adj 16667) · 반투명 · 선 없음 · 회전 · 좌우 뒤집기
same("c", S["c"])  # 타원 · 그라데이션 · 그림자 객체 · 링크
same("d", S["d"])  # rect + radius · 빛 수준 1 · 색
same("e", S["e"])  # 90° - 돌린 상자 앵커 되돌리기
same("l1", S["l1"])
same("l2", {**S["l2"], "line": {"c": "#C00000", "w": 2, "dash": "sysDash"}})  # 화살표 양쪽 · flip
same("l3", S["l3"])  # 선 + 화살촉 둘 · 반투명 선
same("l4", S["l4"])  # 화살표 기본(끝 머리 · head 키 없음)
rt2 = dict(rt)
for k in [k for k in rt2 if k.startswith("_")]:
    rt2.pop(k)
v = SD.validate({"kind": "sheet", "id": "s", "title": "s", "sheets": [rt2]})
check("왕복 결과가 sheet_doc.validate 를 통과", v is None, v)


# ---- 14. 묶음(xdr:grpSp) 풀기 · 절대 자리 앵커(0.26.69) - _import_pictures(메모리 zip · FakeDest)
def at_off(xml, x, y):
    """도형 · 그림 글의 a:off(0, 0)를 (x, y) px 자리로(EMU)"""
    return xml.replace('<a:off x="0" y="0"/>', f'<a:off x="{x * EMU}" y="{y * EMU}"/>', 1)


def grp_xml(body, off=(64, 40), ext=(256, 100), choff=None, chext=None, attrs="", xfrm=True):
    """묶음 글 - off · ext · chOff · chExt = px(EMU 로 적는다 · chOff/chExt 기본 = off/ext) · attrs = a:xfrm 의 rot · flipH 등"""
    co, ce = choff or off, chext or ext
    x = (f'<a:xfrm{attrs}><a:off x="{off[0] * EMU}" y="{off[1] * EMU}"/><a:ext cx="{ext[0] * EMU}" cy="{ext[1] * EMU}"/>'
         f'<a:chOff x="{co[0] * EMU}" y="{co[1] * EMU}"/><a:chExt cx="{ce[0] * EMU}" cy="{ce[1] * EMU}"/></a:xfrm>') if xfrm else ""
    return (f'<xdr:grpSp><xdr:nvGrpSpPr><xdr:cNvPr id="9" name="Group 1"/><xdr:cNvGrpSpPr/></xdr:nvGrpSpPr><xdr:grpSpPr>{x}</xdr:grpSpPr>'
            f"{body}</xdr:grpSp>")


def abs_xml(body, pos=(100, 50), ext=(128, 60)):
    return (f'<xdr:absoluteAnchor><xdr:pos x="{pos[0] * EMU}" y="{pos[1] * EMU}"/><xdr:ext cx="{ext[0] * EMU}" cy="{ext[1] * EMU}"/>'
            f"{body}<xdr:clientData/></xdr:absoluteAnchor>")


GA = {"fr": (1, 0, 2, 0), "to": (5, 0, 7, 0)}  # 묶음 앵커 B3 ~ F8 = (64, 40) px · 256 × 100
RECT = sp_xml("rect", solid("FF0000"), ln())
ELL = sp_xml("ellipse", solid("00FF00"), ln())


def run(*ancs, tab_extra=None):
    """앵커 글들 → (탭, 경고) - 그림 파일은 FakeDest 에 이름 · 크기만"""
    FakeDest.store = {}
    t = {"id": "t1", "name": "S", "cells": {}, "_part": "xl/worksheets/sheet1.xml", "cols": {}, "_defW": 64, "_defH": 20, **(tab_extra or {})}
    w = []
    SI._import_pictures(mem_zip({"xl/worksheets/_rels/sheet1.xml.rels": RELS, "xl/drawings/_rels/drawing1.xml.rels": DRELS5, **MEDIA,
                                 "xl/drawings/drawing1.xml": f'<xdr:wsDr {NSD}>' + "".join(ancs) + "</xdr:wsDr>", "xl/theme/theme1.xml": THEME}),
                        [t], FakeDest(), "assets/sheets/x", w)
    return t, w


def boxes(t):
    return [(o.get("type"), o.get("shape"), o["at"], o["dx"], o["dy"], o["w"], o["h"]) for o in t.get("drawings") or []]


def skip_warn(k):
    return f"도형·글 상자·그 밖의 그림 {k}개는 옮기지 않았다(Excel 이 있는 PC 에서 가져오면 그림으로 옮긴다)"


def valid(t):
    t = {k: v for k, v in t.items() if not k.startswith("_")}
    return SD.validate({"kind": "sheet", "id": "s", "title": "s", "sheets": [t]})


# 묶음 1단 - chOff · chExt = off · ext(배율 1) · 자식 자리 = 묶음 상자 + (자식 off - chOff)
t, w = run(anchor_xml(grp_xml(at_off(RECT, 64, 40) + at_off(ELL, 192, 80)), **GA))
check("묶음 1단 - 사각형 B3 · 타원 D5(128×60) · 경고 없음", boxes(t) == [("shape", "rect", "B3", 0, 0, 128, 60), ("shape", "ellipse", "D5", 0, 0, 128, 60)] and w == [], (boxes(t), w))
check("묶음 1단 - id shape1 · shape2 · 채움 · 선 그대로(0.26.68 규칙)", [o["id"] for o in t["drawings"]] == ["shape1", "shape2"] and t["drawings"][1].get("fill") == "#00FF00"
      and t["drawings"][0].get("line") == LN1, t.get("drawings"))
check("묶음 1단 - sheet_doc.validate 통과", valid(t) is None, valid(t))

# 중첩 2단 - 안쪽 묶음(off (64, 40) · ext 128×60 · chOff 0 · chExt 256×120 = 배율 0.5)
inner = grp_xml(at_off(sp_xml("rect", solid("FF0000"), ln(), ext=(256, 120)), 0, 0) + at_off(sp_xml("ellipse", solid("FF0000"), ln(), ext=(64, 40)), 128, 60),
                off=(64, 40), ext=(128, 60), choff=(0, 0), chext=(256, 120))
t, w = run(anchor_xml(grp_xml(inner + at_off(RECT, 192, 80)), **GA))
check("중첩 2단 - 안쪽 배율 0.5 합성(B3 128×60 · C4 dy 10 32×20) · 바깥 자식 D5 · 문서 차례",
      boxes(t) == [("shape", "rect", "B3", 0, 0, 128, 60), ("shape", "ellipse", "C4", 0, 10, 32, 20), ("shape", "rect", "D5", 0, 0, 128, 60)] and w == [], (boxes(t), w))
deep = grp_xml(grp_xml(at_off(sp_xml("rect", solid("FF0000"), ln(), ext=(400, 400)), 0, 0), off=(0, 0), ext=(200, 200), choff=(0, 0), chext=(400, 400)),
               off=(64, 40), ext=(128, 60), choff=(0, 0), chext=(400, 120))
t, w = run(anchor_xml(grp_xml(deep), **GA))
check("중첩 3단 - 배율 곱(가로 0.5 × 0.32 = 0.16 · 세로 0.5 × 0.5 = 0.25 · 400 → 64 × 100)", boxes(t) == [("shape", "rect", "B3", 0, 0, 64, 100)], boxes(t))

# 배율 - chExt(128×50) ≠ ext(256×100) = 2배
t, w = run(anchor_xml(grp_xml(at_off(sp_xml("rect", solid("FF0000"), ln(), ext=(64, 25)), 32, 25), off=(64, 40), ext=(256, 100), choff=(0, 0), chext=(128, 50)), **GA))
check("배율 chExt ≠ ext - 자리 C5 dy 10 · 크기 2배 128×50", boxes(t) == [("shape", "rect", "C5", 0, 10, 128, 50)], boxes(t))
# 앵커 상자가 기준 - 상자가 a:xfrm ext 와 달라도(엑셀이 앵커를 고친 뒤) 자식은 상자에 맞춘다
t, w = run(anchor_xml(grp_xml(at_off(sp_xml("rect", solid("FF0000"), ln(), ext=(256, 100)), 64, 40)), fr=(1, 0, 2, 0), to=(9, 0, 12, 0)))
check("앵커 상자가 기준 - 상자 512×200 · 자식 = 묶음 전체 → 512×200", boxes(t) == [("shape", "rect", "B3", 0, 0, 512, 200)], boxes(t))

# chOff ≠ 0 - 자식 좌표가 (1000, 2000) px 쪽에 있어도 묶음 상자로 옮긴다
t, w = run(anchor_xml(grp_xml(at_off(RECT, 1010, 2005), choff=(1000, 2000)), **GA))
check("chOff ≠ 0 - (1010, 2005) → B3 dx 10 · dy 5", boxes(t) == [("shape", "rect", "B3", 10, 5, 128, 60)], boxes(t))

# 묶음 안 선 · 자식 회전 · 뒤집기는 0.26.68 규칙 그대로(자식 a:xfrm 은 돌리기 전 상자 = _pic_unrot 안 함)
t, w = run(anchor_xml(grp_xml(at_off(sp_xml("line", "", ln(ends=TRI_T), tag="cxnSp", name="Straight Arrow Connector 2", xf=' flipV="1"'), 64, 40)
                              + at_off(sp_xml("rect", solid("FF0000"), ln(), xf=' rot="5400000"', ext=(100, 40)), 64, 40)), **GA))
check("묶음 안 화살표 flip · 회전 90° 사각형(돌리기 전 상자 그대로 B3 100×40 · rot 90)",
      [(o["shape"], o.get("flip"), o.get("rot"), o["w"], o["h"]) for o in t.get("drawings") or []] == [("arrow", True, None, 128, 60), ("rect", None, 90, 100, 40)] and w == [], (t.get("drawings"), w))

# 묶음 안 그림 - 그림 길과 같은 처리(_pic_props · _pic_link) · 이름 dNN-gMM · 묶음 밖 그림 번호는 전과 같다
GPIC = at_off(PIC.replace('<xdr:cNvPr id="3" name="Picture 1"/>', '<xdr:cNvPr id="3" name="Picture 1"><a:hlinkClick r:id="rId1"/></xdr:cNvPr>')
              .replace('<a:blip r:embed="rId5"/>', '<a:blip r:embed="rId6"><a:alphaModFix amt="50000"/></a:blip>'), 192, 80)
t, w = run(anchor_xml(PIC), anchor_xml(grp_xml(at_off(RECT, 64, 40) + GPIC), **GA), anchor_xml(PIC3, fr=(4, 2, 1, 3), to=(6, 0, 5, 0)))
check("묶음 안 그림 - 차례(그림 · 도형 · 그림 · 그림) · 자리 D5 128×60",
      [o["type"] for o in t.get("drawings") or []] == ["image", "shape", "image", "image"] and boxes(t)[2] == ("image", None, "D5", 0, 0, 128, 60) and w == [], (boxes(t), w))
check("묶음 안 그림 - 파일 이름 d01-g01 · 묶음 밖 그림은 전처럼 d01-01 · d01-02",
      [o.get("src") for o in t["drawings"] if o["type"] == "image"] == ["assets/sheets/x/d01-01.png", "assets/sheets/x/d01-g01.png", "assets/sheets/x/d01-02.png"]
      and sorted(FakeDest.store) == ["d/d01-01.png", "d/d01-02.png", "d/d01-g01.png"], (t.get("drawings"), FakeDest.store))
check("묶음 안 그림 - 투명도 · 링크(_pic_props · _pic_link)", t["drawings"][2].get("opacity") == 0.5 and t["drawings"][2].get("link") == "https://example.com/b", t["drawings"][2])
check("묶음 안 그림 - validate 통과", valid(t) is None, valid(t))

# 옮길 수 없는 자식 - 하나씩 센다 · 하나도 못 옮기면 1
TRI = sp_xml("triangle", solid("FF0000"), ln())
GF = '<xdr:graphicFrame macro=""><xdr:nvGraphicFramePr><xdr:cNvPr id="5" name="Chart 1"/><xdr:cNvGraphicFramePr/></xdr:nvGraphicFramePr><xdr:xfrm/><a:graphic/></xdr:graphicFrame>'
t, w = run(anchor_xml(grp_xml(at_off(RECT, 64, 40) + TRI + GF + at_off(sp_xml("bentConnector3", "", ln(), tag="cxnSp"), 64, 40)), **GA))
check("못 옮긴 자식(삼각형 · 차트) = 2 · 꺾인 연결선 근사 1 · 옮긴 것 2",
      [o["shape"] for o in t.get("drawings") or []] == ["rect", "line"] and w == [skip_warn(2), "도형 1개는 비슷한 모양 · 색으로 옮겼다(꺾인 · 굽은 연결선은 직선 · 무늬 · 그림 채움은 채움 없이 · 테마 그라데이션 채움은 단색 · 그 밖의 효과는 빼고)"], (t.get("drawings"), w))
t, w = run(anchor_xml(grp_xml(TRI + TRI + GF), **GA))
check("묶음 안 어느 것도 못 옮기면 1", "drawings" not in t and w == [skip_warn(1)], (t.get("drawings"), w))
t, w = run(anchor_xml(grp_xml(at_off(PIC.replace("rId5", "rId9"), 64, 40) + at_off(RECT, 64, 40)), **GA))
check("묶음 안 관계 없는 그림 = 1 · 사각형은 옮김", [o["type"] for o in t.get("drawings") or []] == ["shape"] and w == [skip_warn(1)] and FakeDest.store == {}, (t.get("drawings"), w))
t, w = run(anchor_xml(grp_xml(at_off(RECT, 64, 40).replace('<a:off x="609600"', '<a:off x="z"')), **GA), anchor_xml(grp_xml(at_off(RECT, 64, 40), xfrm=False), **GA))
check("자식 좌표가 숫자가 아님(하나뿐인 자식) = 1 · 묶음 변형 없음 = 1", "drawings" not in t and w == [skip_warn(2)], (t.get("drawings"), w))

# 돌리거나 뒤집은 묶음 = 통째 건너뜀 1(자식 수가 아니라)
t, w = run(anchor_xml(grp_xml(at_off(RECT, 64, 40) + at_off(ELL, 192, 80), attrs=' rot="5400000"'), **GA),
           anchor_xml(grp_xml(at_off(RECT, 64, 40) + at_off(ELL, 192, 80), attrs=' flipH="1"'), **GA))
check("돌린 묶음 · 뒤집은 묶음 = 하나씩(2) · 자식은 옮기지 않음", "drawings" not in t and w == [skip_warn(2)], (t.get("drawings"), w))
t, w = run(anchor_xml(grp_xml(at_off(RECT, 64, 40) + at_off(ELL, 192, 80), attrs=' rot="21600000"'), **GA))
check("360° 묶음 = 돌리지 않은 것과 같다", len(t.get("drawings") or []) == 2 and w == [], (t.get("drawings"), w))
t, w = run(anchor_xml(grp_xml(grp_xml(at_off(RECT, 64, 40) + at_off(ELL, 64, 40), attrs=' flipV="1"') + at_off(ELL, 192, 80)), **GA))
check("뒤집은 안쪽 묶음 = 1 · 바깥 자식은 옮김", [o["shape"] for o in t.get("drawings") or []] == ["ellipse"] and w == [skip_warn(1)], (t.get("drawings"), w))

# 절대 자리 앵커(absoluteAnchor) - pos px → _px_cell 칸 + dx · dy · ext → w · h
t, w = run(abs_xml(PIC), abs_xml(RECT), abs_xml(grp_xml(at_off(RECT, 64, 40) + at_off(ELL, 192, 80)), pos=(64, 40), ext=(256, 100)), anchor_xml(PIC2))
check("절대 자리 그림 · 도형 = B3 dx 36 · dy 10 · 128×60 · 묶음 = 1단과 같은 자리 · 문서 차례",
      boxes(t) == [("image", None, "B3", 36, 10, 128, 60), ("shape", "rect", "B3", 36, 10, 128, 60), ("shape", "rect", "B3", 0, 0, 128, 60), ("shape", "ellipse", "D5", 0, 0, 128, 60),
                   ("image", None, "B3", 0, 0, 128, 60)] and w == [], (boxes(t), w))
check("절대 자리 그림 이름 d01-a01 · 앵커 칸 그림은 전처럼 d01-01",
      [o.get("src") for o in t["drawings"] if o["type"] == "image"] == ["assets/sheets/x/d01-a01.png", "assets/sheets/x/d01-01.png"], [o.get("src") for o in t["drawings"]])
check("절대 자리 · 묶음 결과 validate 통과 · id 겹침 없음", valid(t) is None and len({o.get("id") for o in t["drawings"] if o["type"] == "shape"}) == 3, valid(t))
HID = {"hiddenCols": ["A"], "hiddenRows": ["2"], "cols": {"B": 30}}
t, w = run(abs_xml(PIC), abs_xml(RECT), tab_extra=HID)
x0, y0 = SI._offset_px({**HID, "_defW": 64, "_defH": 20}, 3, 3)
check("절대 자리 - 숨긴 열 A · 행 2 · 열 B 30px = 0 폭은 건너뛴다(D4 dx 6 · dy 10 · _offset_px 와 맞물림)",
      boxes(t) == [("image", None, "D4", 6, 10, 128, 60), ("shape", "rect", "D4", 6, 10, 128, 60)] and (x0 + 6, y0 + 10) == (100, 50), (boxes(t), x0, y0))
t, w = run(abs_xml(sp_xml("rect", solid("FF0000"), ln(), xf=' rot="5400000"', ext=(100, 40)), pos=(30, 0), ext=(40, 100)))
check("절대 자리 돌린 도형 - 앵커 칸 도형과 같은 되돌리기(A2 dy 10 · 100×40)", boxes(t) == [("shape", "rect", "A2", 0, 10, 100, 40)], boxes(t))
t, w = run('<xdr:absoluteAnchor><xdr:pos x="0" y="0"/>' + RECT + "<xdr:clientData/></xdr:absoluteAnchor>")
check("절대 자리 ext 없음 = 건너뜀 1", "drawings" not in t and w == [skip_warn(1)], (t.get("drawings"), w))

# 묶음 · 절대 자리가 섞인 문서 - 탭에 있던 개체와 id 가 겹치지 않는다
t, w = run(anchor_xml(RECT), anchor_xml(grp_xml(at_off(RECT, 64, 40) + at_off(ELL, 192, 80)), **GA), abs_xml(ELL),
           tab_extra={"drawings": [{"type": "shape", "id": "shape2", "shape": "rect", "at": "A1", "w": 10, "h": 10}]})
check("섞인 문서 - id shape1 · shape3 · shape4 · shape5(있던 shape2 와 안 겹침) · validate", [o["id"] for o in t["drawings"]] == ["shape2", "shape1", "shape3", "shape4", "shape5"]
      and valid(t) is None, ([o["id"] for o in t["drawings"]], valid(t)))

# 같은 media 파트를 여러 그림이 가리킴(0.26.74) - 파일은 처음 한 번만 · 뒤 그림은 같은 src · 다른 그림 이름 · 번호는 전처럼(그 자리 번호는 빈다)
t, w = run(anchor_xml(PIC), anchor_xml(PIC2, fr=(4, 2, 1, 3), to=(6, 0, 5, 0)), anchor_xml(PIC, fr=(8, 0, 1, 0), to=(10, 0, 3, 0)),
           anchor_xml(grp_xml(at_off(RECT, 64, 40) + GPIC), **GA), abs_xml(PIC), abs_xml(PIC3), anchor_xml(PIC3, fr=(8, 0, 9, 0), to=(10, 0, 11, 0)))
srcs = [o.get("src", "").rsplit("/", 1)[-1] for o in t.get("drawings") or [] if o["type"] == "image"]
check("같은 media 파트 = 파일 한 번(셋 = d01-01 · d01-02 · d01-a02) · 묶음 안 · 절대 자리 그림도 같은 파트면 처음 src · 번호는 전처럼 세어 03 · g01 · a01 · 04 는 빈다",
      srcs == ["d01-01.png", "d01-02.png", "d01-01.png", "d01-02.png", "d01-01.png", "d01-a02.png", "d01-a02.png"]
      and sorted(FakeDest.store) == ["d/d01-01.png", "d/d01-02.png", "d/d01-a02.png"] and w == [], (srcs, FakeDest.store, w))
check("같은 파트 그림도 자리 · 속성은 제 것(투명도 · 링크 · 자리)", [o["at"] for o in t["drawings"] if o["type"] == "image"][:3] == ["B3", "E2", "I2"] and t["drawings"][4].get("opacity") == 0.5, boxes(t))
check("중복 결과 validate 통과", valid(t) is None, valid(t))
dids = [o.get("id") or o["src"].rsplit("/", 1)[-1].rsplit(".", 1)[0] for o in t["drawings"] if o["type"] == "image"]  # sheet.js drawId · deckdiff._draw_id 와 같은 규칙
check("같은 파트 그림의 정체(drawId) = 중복이 없었다면 쓴 이름(01 · 02 · 03 · g01 · a01 · a02 · 04) · 서로 다르다",
      dids == ["d01-01", "d01-02", "d01-03", "d01-g01", "d01-a01", "d01-a02", "d01-04"] and len(set(dids)) == len(dids), dids)
check("id 는 파일을 같이 쓰는 뒤 그림에만(처음 쓴 그림 · 겹침 없는 그림은 id 없음)", [("id" in o) for o in t["drawings"] if o["type"] == "image"] == [False, False, True, True, True, False, True],
      [o.get("id") for o in t["drawings"] if o["type"] == "image"])

print(f"\n{'실패 ' + str(len(fails)) if fails else '통과'} {n - len(fails)}/{n}")
sys.exit(1 if fails else 0)
