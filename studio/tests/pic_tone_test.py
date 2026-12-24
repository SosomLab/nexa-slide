# -*- coding: utf-8 -*-
"""그림 톤 · 효과(0.26.63) 시험 - 페이지 · 시트 그림의 tone(gray · blur · dim · sepia) · 효과 frame · glow + effectColor · frameColor · frameWidth ·
닫힌 도형의 glow · softEdge(슬라이드와 같은 필드 · 값).
보는 것: shape_style 의 이름 · 값이 슬라이드(render.js · export_pptx.py 원문)와 같다 · check_effect · check_tone · page_doc · sheet_doc 검사 ·
  DOCX = a:blip 안 a:grayscl · a:lum · a:duotone(PPTX 와 같은 꼴 · blur 는 내보내지 않음) · a:effectLst 의 a:glow(그림자 앞) · a:softEdge(뒤) · 액자 = 테두리 대신 액자 선 + 기본 그림자 ·
  다시 가져오면 톤 · 빛 · 도형 효과 · 액자(0.26.73 - shape_style.frame_from · DOCX · XLSX · PPTX 왕복)가 같다 · XLSX(XlsxWriter 메모리 통합 문서 → _shape_fx - 파일은 메모리에) 같은 글 · sheet_import._pic_props 되읽기 ·
  톤 · 새 효과가 없는 문서는 전과 같은 글(고정 글).
서버 · Office · 임시 폴더 없음(작업 공간 = 엔진 example 읽기만 - export_xlsx 가 common 을 읽는다).
  python studio/tests/pic_tone_test.py"""
import io
import os
import re
import struct
import sys
import zipfile
import zlib
from pathlib import Path
from xml.etree import ElementTree as ET

STUDIO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDIO))
os.environ.setdefault("NEXA_SLIDE_WORKSPACE", str(STUDIO.parent / "example"))
import export_docx as X  # noqa: E402
import import_docx as I  # noqa: E402
import page_doc as P  # noqa: E402
import shape_style as SS  # noqa: E402
import sheet_doc as SD  # noqa: E402

fails, n = [], 0


def check(name, ok, got=None):
    global n
    n += 1
    print(("OK   " if ok else "FAIL ") + name + ("" if ok else f" → {got!r}"))
    if not ok:
        fails.append(name)


def png(w, h):
    raw = b"".join(b"\x00" + b"\xcc\x55\x3d" * w for _ in range(h))
    chunk = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)  # noqa: E731
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b"")


PNG = png(4, 2)
A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"

# ---- 1. 이름 · 값이 슬라이드와 같다(원문 대조)
rj = (STUDIO / "render.js").read_text(encoding="utf-8")
ep = (STUDIO / "export_pptx.py").read_text(encoding="utf-8")
pr = (STUDIO / "page-render.js").read_text(encoding="utf-8")
js = (STUDIO / "nexa-shape.js").read_text(encoding="utf-8")
check("EFFECT_PX = render.js · export_pptx.py EFFECT_PX(frame · glow 포함) · page-render.js 같은 값",
      'const EFFECT_PX = { softEdge: [6, 12, 24], round: [8, 16, 32], frame: [3, 6, 10], glow: [8, 16, 24] };' in rj
      and 'EFFECT_PX = {"softEdge": (6, 12, 24), "round": (8, 16, 32), "frame": (3, 6, 10), "glow": (8, 16, 24)}' in ep
      and SS.EFFECT_PX == {"softEdge": (6, 12, 24), "round": (8, 16, 32), "frame": (3, 6, 10), "glow": (8, 16, 24)}
      and 'const EFFECT_PX = { softEdge: [6, 12, 24], round: [8, 16, 32], frame: [3, 6, 10], glow: [8, 16, 24] }' in pr)
check("톤 CSS = render.js TONE(page-render.js TONE_CSS 같은 글) · shape_style.TONES = nexa-shape.js TONES",
      'const TONE = { gray: "grayscale(1)", blur: "blur(4px)", dim: "brightness(.5)", sepia: "sepia(.8)" };' in rj
      and 'const TONE_CSS = { gray: "grayscale(1)", blur: "blur(4px)", dim: "brightness(.5)", sepia: "sepia(.8)" };' in pr
      and 'const TONES = ["gray", "blur", "dim", "sepia"]' in js and SS.TONES == ("gray", "blur", "dim", "sepia"))
check("톤 XML = export_pptx.do_image 꼴(grayscl · lum bright -50000 · grayscl + duotone 2B1D0E · F3E6CF) · blur 는 '' · 없음 ''",
      [SS.tone_xml({"tone": t}) for t in ("gray", "dim", "sepia", "blur", None)]
      == ["<a:grayscl/>", '<a:lum bright="-50000"/>', '<a:grayscl/><a:duotone><a:srgbClr val="2B1D0E"/><a:srgbClr val="F3E6CF"/></a:duotone>', "", ""]
      and 'rgb_el(dt, "#2B1D0E"); rgb_el(dt, "#F3E6CF")' in ep and 'set("bright", "-50000")' in ep)
check("빛 · 액자 기본값 - GLOW_DEF(page-render.js 같은 글) · 빛 투명도 60000 · 액자 흰색 · 액자 그림자 = export_pptx 와 같다",
      f'GLOW_DEF = "{SS.GLOW_DEF}"' in pr and 'etree.SubElement(c, qn("a:alpha")).set("val", "60000")' in ep
      and SS.FRAME_DEF == "#FFFFFF" and 'el.get("frameColor") or "#FFFFFF"' in ep and '"shadow": {"blur": 6, "dx": 0, "dy": 2, "alpha": 0.3}' in ep
      and SS.FRAME_SHADOW == {"blur": 6, "dx": 0, "dy": 2, "alpha": 0.3})
check("효과 목록 - 그림 다섯(슬라이드와 같다) · 도형 = glow · softEdge(export_pptx.apply_effect 와 같다) · nexa-shape.js 같은 값",
      SS.IMAGE_EFFECTS == ("round", "circle", "softEdge", "frame", "glow") and SS.SHAPE_EFFECTS == ("glow", "softEdge") and 'e not in ("softEdge", "glow")' in ep
      and 'const EFFECTS = ["round", "circle", "softEdge", "frame", "glow"], SHAPE_EFFECTS = ["glow", "softEdge"]' in js)

# ---- 2. 검사
check("check_effect - 그림 다섯 · 수준 · 빛 색 #RRGGBB · 액자 색 · 두께(0 < w ≤ 40) 통과 · 모르는 값 · 토큰 색 · 범위 밖은 까닭",
      [SS.check_effect({"effect": "glow", "effectLevel": 3, "effectColor": "#00FF00"}), SS.check_effect({"effect": "frame", "frameColor": "#112233", "frameWidth": 5}),
       bool(SS.check_effect({"effect": "zz"})), bool(SS.check_effect({"effect": "glow", "effectColor": "primary"})), bool(SS.check_effect({"effect": "frame", "frameWidth": 0})),
       bool(SS.check_effect({"effect": "frame", "frameWidth": 41})), bool(SS.check_effect({"effect": "frame", "frameColor": "#fff"}))] == [None, None, True, True, True, True, True])
check("check_effect(shape) - 도형은 glow · softEdge 만 · 액자 필드 거절",
      [SS.check_effect({"effect": "glow"}, shape=True), SS.check_effect({"effect": "softEdge", "effectLevel": 1}, shape=True), bool(SS.check_effect({"effect": "round"}, shape=True)),
       bool(SS.check_effect({"effect": "frame"}, shape=True)), bool(SS.check_effect({"effect": "glow", "frameWidth": 3}, shape=True))] == [None, None, True, True, True])
check("check_tone - 넷 · 키 없음 통과 · 모르는 값 거절", [SS.check_tone({}), SS.check_tone({"tone": "sepia"}), bool(SS.check_tone({"tone": "red"}))] == [None, None, True])


def page_with(objs):
    d = P.new_page("l", "톤")
    d["blocks"] = [{"id": "p1", "type": "p", "runs": [{"t": "첫 문단"}]}]
    d["objects"] = objs
    return d


B = {"anchor": "p1", "rel": "page", "w": 40, "h": 20}
IMG = {**B, "type": "image", "src": "a.png"}
RECT = {**B, "type": "shape", "shape": "rect"}
pv = lambda objs: P.validate(P.normalize(page_with(objs)))  # noqa: E731
check("page_doc - 그림 tone · frame · glow + 색 · 도형 glow · softEdge 통과 · 도형 tone · 도형 frame · 선 효과 · 모르는 톤 거절",
      [pv([{**IMG, "id": "a", "x": 1, "y": 1, "tone": "gray", "effect": "glow", "effectLevel": 1, "effectColor": "#FF0000"},
           {**IMG, "id": "b", "x": 1, "y": 30, "tone": "blur", "effect": "frame", "frameWidth": 6, "frameColor": "#000000", "border": {"w": 1}},
           {**RECT, "id": "c", "x": 50, "y": 1, "effect": "glow"}, {**RECT, "id": "d", "x": 50, "y": 30, "shape": "ellipse", "effect": "softEdge", "effectLevel": 3}]) is None,
       bool(pv([{**RECT, "id": "a", "x": 1, "y": 1, "tone": "gray"}])), bool(pv([{**RECT, "id": "a", "x": 1, "y": 1, "effect": "frame"}])),
       bool(pv([{**B, "type": "shape", "shape": "line", "id": "a", "x": 1, "y": 1, "h": 0, "effect": "glow"}])), bool(pv([{**IMG, "id": "a", "x": 1, "y": 1, "tone": "neon"}]))]
      == [True, True, True, True, True], pv([{**RECT, "id": "c", "x": 50, "y": 1, "effect": "glow"}]))
sv = lambda drs: SD.validate({"kind": "sheet", "id": "s", "title": "s", "sheets": [{"id": "t1", "name": "Sheet1", "cells": {}, "drawings": drs}]})  # noqa: E731
SIMG = {"type": "image", "id": "im1", "src": "a.png", "at": "B2", "w": 100, "h": 50}
SRECT = {"type": "shape", "id": "sh1", "shape": "rect", "at": "B5", "w": 100, "h": 50}
check("sheet_doc - 그림 tone · frame · glow · 도형 glow · softEdge 통과 · 도형 tone · 도형 round · 선 효과 · 틀린 빛 색 거절",
      [sv([{**SIMG, "tone": "sepia", "effect": "frame", "frameWidth": 4}, {**SRECT, "effect": "glow", "effectColor": "#00AA00", "effectLevel": 2}]) is None,
       bool(sv([{**SRECT, "tone": "gray"}])), bool(sv([{**SRECT, "effect": "round"}])), bool(sv([{**SRECT, "shape": "line", "h": 0, "effect": "glow"}])),
       bool(sv([{**SIMG, "effect": "glow", "effectColor": "red"}]))] == [True, True, True, True, True],
      sv([{**SIMG, "tone": "sepia", "effect": "frame", "frameWidth": 4}, {**SRECT, "effect": "glow", "effectColor": "#00AA00", "effectLevel": 2}]))

# ---- 3. DOCX 내보내기
NEW = [{**IMG, "id": "g1", "x": 1, "y": 1, "tone": "gray", "opacity": 0.5},
       {**IMG, "id": "g2", "x": 1, "y": 30, "tone": "dim", "effect": "glow", "effectLevel": 1, "effectColor": "#00FF00", "shadow": True},
       {**IMG, "id": "g3", "x": 1, "y": 60, "tone": "sepia", "effect": "frame", "border": {"c": "#FF0000", "w": 3}},
       {**IMG, "id": "g4", "x": 1, "y": 90, "tone": "blur", "effect": "frame", "effectLevel": 3, "frameWidth": 8, "frameColor": "#112233", "shadow": {"blur": 2}},
       {**RECT, "id": "r1", "x": 50, "y": 1, "effect": "glow", "shadow": True},
       {**RECT, "id": "r2", "x": 50, "y": 30, "shape": "ellipse", "effect": "softEdge", "effectLevel": 1}]
IMGS = {"a.png": (PNG, 4, 2)}
data = X.build(page_with(NEW), images=IMGS)
doc = zipfile.ZipFile(io.BytesIO(data)).read("word/document.xml").decode("utf-8")
BLIP = r"<a:blip\b[^>]*/>|<a:blip\b[^>]*>.*?</a:blip>"
blips = re.findall(BLIP, doc)
check("DOCX 톤 - a:blip 안 alphaModFix 뒤 grayscl · lum · grayscl + duotone · blur 는 그대로(자체 닫힌 blip)",
      len(blips) == 4 and blips[0].endswith('><a:alphaModFix amt="50000"/><a:grayscl/></a:blip>') and blips[1].endswith('><a:lum bright="-50000"/></a:blip>')
      and blips[2].endswith('><a:grayscl/><a:duotone><a:srgbClr val="2B1D0E"/><a:srgbClr val="F3E6CF"/></a:duotone></a:blip>') and blips[3].endswith("/>") and "artisticBlur" not in doc, blips)
pics = re.findall(r"<pic:spPr>.*?</pic:spPr>", doc)
SH_TRUE = SS.SHADOW_TRUE_XML[len("<a:effectLst>"):-len("</a:effectLst>")]
check("DOCX 빛 - a:effectLst 안 a:glow(rad 8px · 색 · alpha 60000)가 그림자 앞(DrawingML 차례)",
      '<a:effectLst><a:glow rad="76200"><a:srgbClr val="00FF00"><a:alpha val="60000"/></a:srgbClr></a:glow>' + SH_TRUE + "</a:effectLst>" in pics[1], pics[1])
check("DOCX 액자 - 테두리(border) 대신 흰 액자 선(수준 2 = 6px × 0.75pt = 57150 EMU) + 기본 그림자(blur 6 · dy 2 · 0.3) · 빨간 테두리는 없다",
      '<a:ln w="57150"><a:solidFill><a:srgbClr val="FFFFFF"/></a:solidFill></a:ln>' in pics[2] and "FF0000" not in pics[2]
      and SS.shadow_xml(SS.FRAME_SHADOW) in pics[2], pics[2])
check("DOCX 액자 - frameWidth 8px · frameColor 그대로(76200 · 112233) · 자기 그림자가 있으면 그 그림자",
      '<a:ln w="76200"><a:solidFill><a:srgbClr val="112233"/></a:solidFill></a:ln>' in pics[3] and SS.shadow_xml({"blur": 2}) in pics[3], pics[3])
sps = re.findall(r"<wps:spPr>.*?</wps:spPr>", doc)
check("DOCX 도형 효과 - 빛(기본 색 GLOW_DEF · 그림자 앞) · 부드러운 가장자리(수준 1 = 6px = 57150)",
      f'<a:effectLst><a:glow rad="152400"><a:srgbClr val="{SS.GLOW_DEF[1:]}"><a:alpha val="60000"/></a:srgbClr></a:glow>{SH_TRUE}</a:effectLst>' in sps[0]
      and '<a:effectLst><a:softEdge rad="57150"/></a:effectLst>' in sps[1], sps)

# ---- 4. DOCX 가져오기 왕복
got = I.read(data)[0].get("objects", [])
gi = [o for o in got if o.get("type") == "image"]
gs = [o for o in got if o.get("type") != "image"]
check("DOCX 가져오기 - 톤 gray · dim · sepia 되읽기 · blur 는 내보내지 않아 없음",
      [o.get("tone") for o in gi] == ["gray", "dim", "sepia", None], [o.get("tone") for o in gi])
check("DOCX 가져오기 - 그림 빛(수준 1 · 색) · 액자는 액자로 되읽는다(0.26.73 - 테두리 · 그림자 없음) · 자기 그림자를 준 액자는 전처럼 테두리 + 그림자",
      (gi[1].get("effect"), gi[1].get("effectLevel"), gi[1].get("effectColor")) == ("glow", 1, "#00FF00") and gi[2].get("effect") == "frame" and "shadow" not in gi[2]
      and "border" not in gi[2] and gi[3].get("effect") is None and gi[3].get("shadow") is True and gi[3].get("border") == {"c": "#112233", "w": 6},
      [(o.get("effect"), o.get("effectLevel"), o.get("effectColor"), o.get("border")) for o in gi])
check("DOCX 가져오기 - 도형 빛(기본 색은 적지 않는다) · 부드러운 가장자리 수준 1",
      [(o.get("effect"), o.get("effectLevel"), o.get("effectColor")) for o in gs] == [("glow", None, None), ("softEdge", 1, None)], [(o.get("effect"), o.get("effectLevel")) for o in gs])
check("DOCX 가져온 것을 다시 내보내면 톤 · 빛 · 도형 효과 글이 같다",
      all(s in zipfile.ZipFile(io.BytesIO(X.build(page_with([{**o, "anchor": "p1", "rel": "page"} for o in got]), images={o["src"]: (PNG, 4, 2) for o in gi})))
          .read("word/document.xml").decode("utf-8") for s in ('<a:grayscl/></a:blip>', '<a:lum bright="-50000"/>', '<a:glow rad="76200"><a:srgbClr val="00FF00">', '<a:softEdge rad="57150"/>')))

# ---- 5. 전과 같다 - 톤 · 새 효과가 없는 그림 · 도형(0.26.62 출력을 고정한 글)
OLD = [{**IMG, "id": "o1", "x": 1, "y": 1, "shadow": True, "effect": "softEdge", "effectLevel": 3, "opacity": 0.5, "border": {"c": "#FF0000", "w": 2, "dash": "dot"}},
       {**RECT, "id": "o2", "x": 50, "y": 1, "shadow": {"blur": 10, "color": "#112233"}}]
od = zipfile.ZipFile(io.BytesIO(X.build(page_with(OLD), images=IMGS))).read("word/document.xml").decode("utf-8")
check("DOCX 전과 같다 - 그림(테두리 · 그림자 · 부드러운 가장자리 · 투명도) · 도형(그림자 객체) 글이 0.26.62 와 같다",
      re.search(r"<pic:spPr>.*?</pic:spPr>", od).group(0).endswith('<a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:ln w="25400"><a:solidFill><a:srgbClr val="FF0000"/></a:solidFill><a:prstDash val="sysDot"/></a:ln>'
                                                                   + SS.SHADOW_TRUE_XML[:-len("</a:effectLst>")] + '<a:softEdge rad="228600"/></a:effectLst></pic:spPr>')
      and '<a:blip r:embed="' in od and '><a:alphaModFix amt="50000"/></a:blip>' in od
      and re.search(r"<wps:spPr>.*?</wps:spPr>", od).group(0).endswith('<a:effectLst><a:outerShdw blurRad="95250" dist="34342" dir="3378595" algn="ctr" rotWithShape="0"><a:srgbClr val="112233"><a:alpha val="30000"/></a:srgbClr></a:outerShdw></a:effectLst></wps:spPr>'),
      re.findall(r"<(?:pic|wps):spPr>.*?</(?:pic|wps):spPr>", od))

# ---- 6. XLSX - XlsxWriter 메모리 통합 문서 → _shape_fx(Path 를 메모리로 바꿔 파일 없이) → 같은 글 · 시트 가져오기 _pic_props 되읽기
import export_xlsx as XL  # noqa: E402
import sheet_import as SI  # noqa: E402 - _pic_props(순수 함수)만 부른다(엑셀을 띄우는 to_doc · import_drawings 는 부르지 않는다)
import xlsxwriter  # noqa: E402


class MemPath:
    store = {}

    def __init__(self, p):
        self.p = str(p)

    def read_bytes(self):
        return MemPath.store[self.p]

    def write_bytes(self, b):
        MemPath.store[self.p] = b


XPICS = [{"w": 100, "h": 50, "tone": "gray"}, {"w": 100, "h": 50, "tone": "sepia", "effect": "glow", "effectLevel": 3, "effectColor": "#0000FF"},
         {"w": 100, "h": 50, "tone": "blur", "effect": "frame", "border": {"c": "#FF0000", "w": 2}}, {"w": 100, "h": 50, "tone": "dim", "opacity": 0.4}]
XSHAPES = [{"shape": "rect", "w": 100, "h": 60, "effect": "glow", "shadow": True}, {"shape": "ellipse", "w": 100, "h": 60, "effect": "softEdge", "effectLevel": 2}]
buf = io.BytesIO()
wb = xlsxwriter.Workbook(buf, {"in_memory": True})
ws = wb.add_worksheet("S")
for i, _ in enumerate(XPICS):
    ws.insert_image(i * 5, 1, "a.png", {"image_data": io.BytesIO(PNG), "x_scale": 25, "y_scale": 25})
for i, _ in enumerate(XSHAPES):
    ws.insert_textbox(i * 5, 6, "t", {"width": 100, "height": 60})
wb.close()
MemPath.store["o.xlsx"] = buf.getvalue()
_path = XL.Path
XL.Path = MemPath
try:
    XL._shape_fx("o.xlsx", XSHAPES, XPICS)
finally:
    XL.Path = _path
dr = zipfile.ZipFile(io.BytesIO(MemPath.store["o.xlsx"])).read("xl/drawings/drawing1.xml").decode("utf-8")
xb = re.findall(BLIP, dr)
check("XLSX 톤 - DOCX 와 같은 a:blip 글(gray · sepia · blur 없음 · alphaModFix 뒤 lum)",
      len(xb) == 4 and xb[0].endswith("><a:grayscl/></a:blip>") and xb[1].endswith('><a:grayscl/><a:duotone><a:srgbClr val="2B1D0E"/><a:srgbClr val="F3E6CF"/></a:duotone></a:blip>')
      and xb[2].endswith("/>") and xb[3].endswith('><a:alphaModFix amt="40000"/><a:lum bright="-50000"/></a:blip>'), xb)
xp = re.findall(r"<xdr:pic>.*?</xdr:pic>", dr, re.S)
check("XLSX 그림 빛 · 액자 - a:glow(24px · 0000FF) · 액자 = 흰 선 + 기본 그림자(테두리 FF0000 없음)",
      '<a:effectLst><a:glow rad="228600"><a:srgbClr val="0000FF"><a:alpha val="60000"/></a:srgbClr></a:glow></a:effectLst>' in xp[1]
      and '<a:ln w="57150"><a:solidFill><a:srgbClr val="FFFFFF"/></a:solidFill></a:ln>' + SS.shadow_xml(SS.FRAME_SHADOW) in xp[2] and "FF0000" not in xp[2], xp[1:3])
xs = re.findall(r"<xdr:sp[ >].*?</xdr:sp>", dr, re.S)
check("XLSX 도형 효과 - 빛(그림자 앞) · 부드러운 가장자리(12px = 114300)",
      f'<a:effectLst><a:glow rad="152400"><a:srgbClr val="{SS.GLOW_DEF[1:]}"><a:alpha val="60000"/></a:srgbClr></a:glow>{SH_TRUE}</a:effectLst>' in xs[0]
      and '<a:effectLst><a:softEdge rad="114300"/></a:effectLst>' in xs[1], xs)
root = ET.fromstring(dr)
back = []
for pic in root.iter("{http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing}pic"):
    d = {"w": 100, "h": 50}
    SI._pic_props(pic, d, A)
    back.append({k: d[k] for k in ("tone", "effect", "effectLevel", "effectColor", "border") if k in d})
check("XLSX 가져오기(_pic_props) - 톤 gray · sepia(+ 빛 3 · 색) · blur 없음 + 액자(0.26.73 - 테두리 없음) · dim",
      back == [{"tone": "gray"}, {"tone": "sepia", "effect": "glow", "effectLevel": 3, "effectColor": "#0000FF"}, {"effect": "frame"}, {"tone": "dim"}], back)

# ---- 7. 슬라이드 PPTX - 효과에 안 맞는 낡은 필드(빛 색 · 액자 색 · 두께 · 원 · 없음의 세기)는 결과를 바꾸지 않는다(편집할 때 setFx 가 지워도 PPTX 가 같다)
import export_pptx as EP  # noqa: E402
from lxml import etree  # noqa: E402
from pptx import Presentation  # noqa: E402
from pptx.util import Emu  # noqa: E402

FX_KEYS = ("effect", "effectLevel", "effectColor", "frameColor", "frameWidth")


def set_fx(o, v):
    """nexa-shape.js setFx 와 같은 정리(시험용 옮김)"""
    o = dict(o)
    if not v:
        for k in FX_KEYS:
            o.pop(k, None)
        return o
    o["effect"] = v
    if v not in ("round", "softEdge", "frame", "glow"):
        o.pop("effectLevel", None)
    if v != "glow":
        o.pop("effectColor", None)
    if v != "frame":
        o.pop("frameColor", None)
        o.pop("frameWidth", None)
    return o


def pptx_sp(el):
    prs = Presentation()
    sl = prs.slides.add_slide(prs.slide_layouts[6])
    if el["type"] == "image":
        shp = sl.shapes.add_picture(io.BytesIO(PNG), Emu(0), Emu(0), Emu(952500), Emu(476250))
    else:
        from pptx.enum.shapes import MSO_SHAPE
        shp = sl.shapes.add_shape(MSO_SHAPE.RECTANGLE, Emu(0), Emu(0), Emu(952500), Emu(476250))
    EP.apply_shadow(shp, el)
    EP.apply_effect(shp, el)
    if el["type"] == "image":
        EP.image_border(shp, el)
    return etree.tostring(shp._element.spPr).decode()


STALE = {"effectColor": "#00FF00", "frameColor": "#112233", "frameWidth": 9, "effectLevel": 3, "border": {"c": "#FF0000", "w": 2}, "shadow": {"blur": 4}}
diff = []
for typ in ("image", "rect"):
    for e in ("", "round", "circle", "softEdge", "frame", "glow"):
        el = {"id": "e", "type": typ, "x": 0, "y": 0, "w": 100, "h": 50, **STALE, **({"effect": e} if e else {})}
        clean = set_fx(el, e)
        if e and e != "circle" and "effectLevel" not in clean:
            clean["effectLevel"] = 3
        if pptx_sp(el) != pptx_sp(clean):
            diff.append((typ, e))
check("슬라이드 PPTX - 낡은 효과 필드가 남은 그림 · 상자 = 정리한 것과 같은 spPr(효과 여섯 × 2)", not diff, diff)

# ---- 8. 액자 왕복(0.26.73) - 내보낸 액자 XML → 가져오기 = 액자 필드(테두리 · 그림자 없음) → 다시 내보내면 같은 XML · 한 값만 달라도 전처럼 테두리(메모리만)
import import_pptx as IP  # noqa: E402

FRAMES = [{"effect": "frame"}, {"effect": "frame", "effectLevel": 1}, {"effect": "frame", "effectLevel": 3}, {"effect": "frame", "frameWidth": 4},
          {"effect": "frame", "frameWidth": 4.5, "frameColor": "#112233"}, {"effect": "frame", "effectLevel": 3, "frameColor": "#00FF00"},
          {"effect": "frame", "frameWidth": 40, "frameColor": "#ABCDEF"}, {"effect": "frame", "frameWidth": 0.5}]
FS = {"blur": 6, "dx": 0, "dy": 2, "alpha": 0.3}
WB = {"c": "#FFFFFF", "w": 4.5}
NOT_FRAME = [{"border": {**WB, "dash": "dash"}, "shadow": FS}, {"border": {"c": "#FFFFFF80", "w": 4.5}, "shadow": FS}, {"border": WB, "shadow": {**FS, "alpha": 0.31}},
             {"border": WB, "shadow": {**FS, "blur": 7}}, {"border": WB, "shadow": {**FS, "color": "#111111"}}, {"border": WB, "shadow": {**FS, "dx": 1}},
             {"border": {"c": "#FFFFFF", "w": 4.51}, "shadow": FS}, {"border": WB}, {"border": WB, "shadow": True}, {"effect": "softEdge", "border": WB, "shadow": FS},
             {"effect": "glow", "border": WB, "shadow": FS}, {"effect": "round", "border": WB, "shadow": FS}, {"effect": "circle", "border": WB, "shadow": FS},
             {"effect": "frame", "shadow": {"blur": 2}}, {"effect": "frame", "shadow": True}]
FXK = ("effect", "effectLevel", "frameColor", "frameWidth", "border", "shadow")
fx_of = lambda o: {k: o[k] for k in FXK if k in o}  # noqa: E731
NS_SP = '<p:spPr xmlns:p="urn:t" xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"><a:prstGeom prst="rect"><a:avLst/></a:prstGeom>'
sp_of = lambda o: ET.fromstring(NS_SP + SS.pic_fx_xml(o, XL._pic_border_rgb) + "</p:spPr>")  # noqa: E731
check("frame_from - pic_fx_xml 이 쓴 액자(수준 1 · 2 · 3 · frameWidth · frameColor) → 같은 필드",
      [SS.frame_from(sp_of(o)) for o in FRAMES] == FRAMES, [SS.frame_from(sp_of(o)) for o in FRAMES])
check("frame_from - 흰 실선 테두리 + 액자 그림자를 따로 준 그림은 같은 XML 이라 액자(화면이 같다)",
      SS.pic_fx_xml({"border": WB, "shadow": FS}, XL._pic_border_rgb) == SS.pic_fx_xml({"effect": "frame"}, XL._pic_border_rgb) and SS.frame_from(sp_of({"border": WB, "shadow": FS})) == {"effect": "frame"})
check("frame_from - 한 값만 달라도 None(점선 · 반투명 · 그림자 투명도 · 흐림 · 색 · 자리 · 굵기 수식 밖 · 그림자 없음 · 고정 그림자 true · 다른 효과 · 자기 그림자)",
      [SS.frame_from(sp_of(o)) for o in NOT_FRAME[:9] + NOT_FRAME[13:]] == [None] * 11, [SS.frame_from(sp_of(o)) for o in NOT_FRAME])
_sp = sp_of({"effect": "frame"})
_sp.find(f"{A}prstGeom").set("prst", "roundRect")
_sp2 = sp_of({"effect": "frame"})
_sp2.find(f"{A}ln").set("cap", "rnd")
check("frame_from - 사각형 밖 모양 · a:ln 의 다른 속성 · 없음(None)은 None", [SS.frame_from(_sp), SS.frame_from(_sp2), SS.frame_from(None)] == [None, None, None])

# DOCX - 내보내기 → 가져오기 → 다시 내보내기
FD = [{**IMG, "id": f"f{i}", "x": 1, "y": 1 + i * 22, **o} for i, o in enumerate(FRAMES + NOT_FRAME)]
fdata = X.build(page_with(FD), images=IMGS)
fdoc = zipfile.ZipFile(io.BytesIO(fdata)).read("word/document.xml").decode("utf-8")
fgot = [o for o in I.read(fdata)[0].get("objects", []) if o.get("type") == "image"]
check("DOCX 액자 왕복 - 가져오면 액자 필드가 원본과 같다(테두리 · 그림자 키 없음)",
      [fx_of(o) for o in fgot[:len(FRAMES)]] == FRAMES, [fx_of(o) for o in fgot[:len(FRAMES)]])
check("DOCX 액자 아님 - 한 값만 다른 꼴은 전처럼 테두리(+ 그림자 true) · effect frame 없음",
      len(fgot) == len(FD) and all(o.get("effect") != "frame" and "border" in o for o in fgot[len(FRAMES):]), [fx_of(o) for o in fgot[len(FRAMES):]])
fre = zipfile.ZipFile(io.BytesIO(X.build(page_with([{**o, "anchor": "p1", "rel": "page"} for o in fgot[:len(FRAMES)]]), images={o["src"]: (PNG, 4, 2) for o in fgot}))
                      ).read("word/document.xml").decode("utf-8")
check("DOCX 액자 왕복 - 가져온 것을 다시 내보내면 pic:spPr 의 a:ln + a:effectLst 가 같다",
      len(re.findall(r"<pic:spPr>.*?</pic:spPr>", fre)) == len(FRAMES) and [re.sub(r"<a:xfrm>.*?</a:xfrm>", "", x) for x in re.findall(r"<pic:spPr>.*?</pic:spPr>", fre)]
      == [re.sub(r"<a:xfrm>.*?</a:xfrm>", "", x) for x in re.findall(r"<pic:spPr>.*?</pic:spPr>", fdoc)[:len(FRAMES)]])

# XLSX - _shape_fx(메모리) → _pic_props → 다시 _shape_fx


def xlsx_pics(pics):
    b = io.BytesIO()
    w = xlsxwriter.Workbook(b, {"in_memory": True})
    s = w.add_worksheet("S")
    for i, _ in enumerate(pics):
        s.insert_image(i * 5, 1, "a.png", {"image_data": io.BytesIO(PNG), "x_scale": 25, "y_scale": 25})
    w.close()
    MemPath.store["f.xlsx"] = b.getvalue()
    XL.Path = MemPath
    try:
        XL._shape_fx("f.xlsx", [], pics)
    finally:
        XL.Path = _path
    return zipfile.ZipFile(io.BytesIO(MemPath.store["f.xlsx"])).read("xl/drawings/drawing1.xml").decode("utf-8")


fdr = xlsx_pics([{"w": 100, "h": 50, **o} for o in FRAMES + NOT_FRAME])
xback = []
for pic in ET.fromstring(fdr).iter("{http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing}pic"):
    d = {"w": 100, "h": 50}
    SI._pic_props(pic, d, A)
    xback.append(d)
check("XLSX 액자 왕복 - _pic_props 가 액자 필드를 원본과 같게(테두리 키 없음)", [fx_of(d) for d in xback[:len(FRAMES)]] == FRAMES, [fx_of(d) for d in xback[:len(FRAMES)]])
check("XLSX 액자 아님 - 한 값만 다른 꼴은 전처럼 테두리 · effect frame 없음",
      len(xback) == len(FRAMES + NOT_FRAME) and all(d.get("effect") != "frame" and "border" in d for d in xback[len(FRAMES):]), [fx_of(d) for d in xback[len(FRAMES):]])
fdr2 = xlsx_pics(xback[:len(FRAMES)])
SPX = r"<xdr:spPr>.*?</xdr:spPr>"
check("XLSX 액자 왕복 - 다시 내보내면 그림 xdr:spPr 가 같다", len(re.findall(SPX, fdr2, re.S)) == len(FRAMES) and re.findall(SPX, fdr2, re.S) == re.findall(SPX, fdr, re.S)[:len(FRAMES)])


# PPTX - export_pptx(image_border → apply_shadow → apply_effect - 내보내기 차례) → _pic_style → 다시
def pptx_pic(el):
    prs = Presentation()
    sl = prs.slides.add_slide(prs.slide_layouts[6])
    shp = sl.shapes.add_picture(io.BytesIO(PNG), Emu(0), Emu(0), Emu(952500), Emu(476250))
    el = {"type": "image", "x": 0, "y": 0, "w": 100, "h": 50, **el}
    EP.image_border(shp, el)
    EP.apply_shadow(shp, el)
    EP.apply_effect(shp, el)
    return shp


pback = []
for o in FRAMES + NOT_FRAME:
    item = {}
    IP._pic_style(pptx_pic(o), item, IP._Theme())
    pback.append(item)
check("PPTX 액자 왕복 - _pic_style 이 액자 필드를 원본과 같게(테두리 · 그림자 키 없음)", [fx_of(d) for d in pback[:len(FRAMES)]] == FRAMES, [fx_of(d) for d in pback[:len(FRAMES)]])
check("PPTX 액자 아님 - 한 값만 다른 꼴은 전처럼 테두리 · effect frame 없음",
      all(d.get("effect") != "frame" and "border" in d for d in pback[len(FRAMES):]), [fx_of(d) for d in pback[len(FRAMES):]])
check("PPTX 액자 왕복 - 다시 내보내면 p:spPr 가 같다",
      [etree.tostring(pptx_pic(fx_of(d))._element.spPr) for d in pback[:len(FRAMES)]] == [etree.tostring(pptx_pic(o)._element.spPr) for o in FRAMES])
check("PPTX 덱 옮기기(to_deck) - 그림 요소에 액자 색 · 두께를 넘긴다(effect · effectLevel 은 _apply_shape)",
      '("crop", "opacity", "border", "alt", "tone", "frameColor", "frameWidth")' in (STUDIO / "import_pptx.py").read_text(encoding="utf-8"))

print(f"\n{'실패 ' + str(len(fails)) if fails else '통과'} {n - len(fails)}/{n}")
sys.exit(1 if fails else 0)
