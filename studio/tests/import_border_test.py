# -*- coding: utf-8 -*-
"""가져오기 그림 테두리(0.26.66) 시험 - 내보내기 shape_style.line_xml 의 역 shape_style.border_from_ln 과 그 호출자.
보는 것: border_from_ln 이 a:ln → {c, w pt, dash} 를 되돌린다(선 모양 9가지 · 색 · 투명도 · 굵기 · 없음 · noFill · 굵기 0 · 완전 투명 · 테마 색 · 못 푼 색은 lost) ·
  페이지 DOCX 떠 있는 그림(import_docx._float_image - export_docx 결과를 다시 읽기 · 테마가 없거나 색 변형이 붙은 테마 색 선은 경고 한 줄 · 테마가 있으면 푼다 - 0.26.67) ·
  시트 XLSX 그림(sheet_import._pic_props - XlsxWriter 메모리 통합 문서 → export_xlsx._shape_fx → 되읽기 · 테마 색 표로 schemeClr) ·
  줄 안 그림(wp:inline - 렌더 · 내보내기가 src · w · h · alt 만 그리므로 테두리 등은 붙이지 않는다).
서버 · Office · 임시 폴더 없음(작업 공간 = 엔진 example 읽기만 - 파일은 전부 메모리).
  python studio/tests/import_border_test.py"""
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
NS = 'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"'


def ln_el(x):
    """a:ln 글 → 요소(이름공간 선언을 붙여 읽는다)"""
    return ET.fromstring(x.replace("<a:ln", f"<a:ln {NS}", 1))


def rgb(c):
    """export_xlsx._pic_border_rgb 와 같은 색 함수(시험이 export 를 부르지 않고 line_xml 만 쓸 때)"""
    m = re.fullmatch(r"#([0-9a-fA-F]{6})([0-9a-fA-F]{2})?", str(c or ""))
    if not m:
        return None, ""
    a = round(int(m.group(2), 16) / 255 * 100000) if m.group(2) else 100000
    return m.group(1).upper(), (f'<a:alpha val="{a}"/>' if a < 100000 else "")


def back(b):
    return SS.border_from_ln(ln_el(SS.line_xml(b, rgb)))


# 내보낸 값 → 되읽은 값(dash: solid = 키 없음 · sysDot = dot 으로 접힌다 - DASH_FROM = import_pptx.DASH_FULL 과 같다)
WANT_DASH = {"solid": None, "dash": "dash", "dot": "dot", "sysDash": "sysDash", "sysDot": "dot", "dashDot": "dashDot", "lgDash": "lgDash", "lgDashDot": "lgDashDot", "lgDashDotDot": "lgDashDotDot"}

# ---- 1. border_from_ln 단위 - line_xml 의 역
check("DASHES 9가지 = WANT_DASH 키(내보내기 이름 그대로)", set(WANT_DASH) == set(SS.DASHES), SS.DASHES)
got = {d: back({"c": "#FF0000", "w": 2, "dash": d}) for d in SS.DASHES}
check("선 모양 9가지 왕복 - solid = 키 없음 · sysDot → dot · 그 밖 같은 이름",
      all(got[d] == {"c": "#FF0000", "w": 2, **({"dash": WANT_DASH[d]} if WANT_DASH[d] else {})} for d in SS.DASHES), got)
check("색 - 소문자 #RRGGBB → 대문자 · 투명도 #RRGGBBAA 끝 두 자리 그대로(80 · 01 · FE)",
      [back({"c": c, "w": 1})["c"] for c in ("#00ff00", "#11223380", "#11223301", "#112233FE")] == ["#00FF00", "#11223380", "#11223301", "#112233FE"],
      [back({"c": c, "w": 1}) for c in ("#00ff00", "#11223380", "#11223301", "#112233FE")])
check("색 없음(검정 기본) → #333333 · 불투명 FF 는 6자리",
      back({"w": 1}) == {"c": "#333333", "w": 1} and back({"c": "#123456FF", "w": 1}) == {"c": "#123456", "w": 1}, (back({"w": 1}), back({"c": "#123456FF", "w": 1})))
check("굵기 pt - 0.25 · 0.75 · 1.5 · 4.5 · 20 그대로 · 정수는 int",
      [back({"c": "#000000", "w": w})["w"] for w in (0.25, 0.75, 1.5, 4.5, 20, 3)] == [0.25, 0.75, 1.5, 4.5, 20, 3]
      and isinstance(back({"c": "#000000", "w": 3})["w"], int), [back({"c": "#000000", "w": w}) for w in (0.25, 0.75, 1.5, 4.5, 20, 3)])
check("굵기 - 20pt 넘음 → 20(check_line 범위) · w 없음 → 1pt(import_pptx 와 같다)",
      SS.border_from_ln(ln_el('<a:ln w="381000"><a:solidFill><a:srgbClr val="000000"/></a:solidFill></a:ln>')) == {"c": "#000000", "w": 20}
      and SS.border_from_ln(ln_el('<a:ln><a:solidFill><a:srgbClr val="000000"/></a:solidFill></a:ln>')) == {"c": "#000000", "w": 1})
NONE_CASES = {"ln 없음": None, "noFill": '<a:ln w="12700"><a:noFill/></a:ln>', "굵기 0": '<a:ln w="0"><a:solidFill><a:srgbClr val="FF0000"/></a:solidFill></a:ln>',
              "완전 투명": '<a:ln w="12700"><a:solidFill><a:srgbClr val="FF0000"><a:alpha val="0"/></a:srgbClr></a:solidFill></a:ln>',
              "채우기 요소 없음(스타일을 따름)": '<a:ln w="12700"><a:prstDash val="dash"/></a:ln>'}
res = {k: (SS.border_from_ln(ln_el(v) if v else None, lost=lst), lst) for k, v in NONE_CASES.items() for lst in [[]]}
check("없음 - ln 없음 · noFill · 굵기 0 · 완전 투명 · 채우기 없음 → None · lost 비어 있음", all(r == (None, []) for r in res.values()), res)
check("이 판의 내보내기 원문 - 그림 border 가 없으면 a:ln 을 쓰지 않는다(pic_fx_xml '' → None)", SS.pic_fx_xml({}, rgb) == "" and SS.pic_fx_xml({"border": {"w": 1}}, rgb).startswith("<a:ln "))
SCH = '<a:ln w="25400"><a:solidFill><a:schemeClr val="{v}"{inner}</a:solidFill><a:prstDash val="lgDash"/></a:ln>'
TH = {"dk1": "000000", "lt1": "FFFFFF", "accent1": "4472C4", "dk2": "44546A"}
lst = []
sch = [SS.border_from_ln(ln_el(SCH.format(v=v, inner="/>")), TH, lst) for v in ("accent1", "tx1", "bg1", "tx2")]
check("테마 색(schemeClr) - 테마 표가 있으면 푼다 · tx1/bg1/tx2 별칭 · 선 모양 그대로",
      sch == [{"c": "#4472C4", "w": 2, "dash": "lgDash"}, {"c": "#000000", "w": 2, "dash": "lgDash"}, {"c": "#FFFFFF", "w": 2, "dash": "lgDash"}, {"c": "#44546A", "w": 2, "dash": "lgDash"}]
      and lst == [], (sch, lst))
check("테마 색 + 투명도(alpha) 는 푼다 → #RRGGBBAA",
      SS.border_from_ln(ln_el(SCH.format(v="accent1", inner='><a:alpha val="50196"/></a:schemeClr>')), TH) == {"c": "#4472C480", "w": 2, "dash": "lgDash"})
LOST_CASES = {"테마 표 없음": (SCH.format(v="accent1", inner="/>"), None), "테마 표에 없는 이름": (SCH.format(v="accent6", inner="/>"), TH),
              "색 변형(lumMod)": (SCH.format(v="accent1", inner='><a:lumMod val="75000"/></a:schemeClr>'), TH),
              "그라데이션 선": ('<a:ln w="12700"><a:gradFill><a:gsLst/></a:gradFill></a:ln>', TH), "prstClr": ('<a:ln w="12700"><a:solidFill><a:prstClr val="red"/></a:solidFill></a:ln>', TH)}
res = {}
for k, (x, th) in LOST_CASES.items():
    lst = []
    res[k] = (SS.border_from_ln(ln_el(x), th, lst), lst)
check("못 푼 색 · 그라데이션 → None + lost ['color'](조용히 버리지 않는다)", all(r == (None, ["color"]) for r in res.values()), res)
check("lost 를 안 주면 그냥 None(목록 없이 불러도 된다)", SS.border_from_ln(ln_el(SCH.format(v="accent1", inner="/>"))) is None)


# ---- 2. 페이지 DOCX 떠 있는 그림 - export_docx → import_docx 왕복
def page_with(objs, blocks=None):
    d = P.new_page("l", "테두리")
    d["blocks"] = blocks or [{"id": "p1", "type": "p", "runs": [{"t": "첫 문단"}]}]
    d["objects"] = objs
    return d


IMG = {"anchor": "p1", "rel": "page", "w": 40, "h": 20, "type": "image", "src": "a.png"}
IMGS = {"a.png": (PNG, 4, 2)}
BORDERS = [{"c": "#FF0000", "w": 2, "dash": d} for d in SS.DASHES] + [{"c": "#00ff0080", "w": 0.5}, {"w": 1}, {"c": "#112233", "w": 20, "dash": "dot"}, None]
objs = [{**IMG, "id": f"g{i}", "x": 1 + (i % 4) * 45, "y": 1 + (i // 4) * 25, **({"border": b} if b else {})} for i, b in enumerate(BORDERS)]
check("페이지 문서 검사 통과(테두리 9가지 + 투명 · 색 없음 · 20pt · 없음)", P.validate(P.normalize(page_with(objs))) is None, P.validate(P.normalize(page_with(objs))))
data = X.build(page_with(objs), images=IMGS)
nd, _, warn = I.read(data)
gi = [o for o in nd.get("objects", []) if o.get("type") == "image"]


def want(b):
    if not b:
        return None
    w = {"c": (b.get("c") or "#333333").upper(), "w": b["w"]}
    if WANT_DASH.get(b.get("dash")):
        w["dash"] = WANT_DASH[b["dash"]]
    return w


check("DOCX 그림 수 같음", len(gi) == len(BORDERS), len(gi))
check("DOCX 떠 있는 그림 테두리 되읽기 - 9가지 · 색 · 투명도 · 굵기 · 색 없음 = #333333 · 없음 = 키 없음",
      [o.get("border") for o in gi] == [want(b) for b in BORDERS], [o.get("border") for o in gi])
check("DOCX 가져온 문서 page_doc 검사 통과 · 경고 없음", P.validate(P.normalize(nd)) is None and not [w for w in warn if "테두리" in w], (P.validate(P.normalize(nd)), warn))
doc2 = zipfile.ZipFile(io.BytesIO(X.build({**page_with([{**o, "anchor": "p1", "rel": "page"} for o in gi])}, images={o["src"]: (PNG, 4, 2) for o in gi}))).read("word/document.xml").decode("utf-8")
doc1 = zipfile.ZipFile(io.BytesIO(data)).read("word/document.xml").decode("utf-8")
ln1 = re.findall(r"<a:ln\b.*?</a:ln>", doc1)
ln2 = re.findall(r"<a:ln\b.*?</a:ln>", doc2)
check("DOCX 다시 내보내면 a:ln 글이 같다(굵기 · 색 · 투명도 · 선 모양 - dot · sysDot 은 둘 다 sysDot)", ln1 == ln2, (ln1, ln2))


def rezip(data, part, fn):
    zin, out = zipfile.ZipFile(io.BytesIO(data)), io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zo:
        for it in zin.infolist():
            b = zin.read(it.filename)
            zo.writestr(it, fn(b.decode("utf-8")).encode("utf-8") if it.filename == part else b)
    return out.getvalue()


one = X.build(page_with([{**IMG, "id": "t1", "x": 1, "y": 1, "border": {"c": "#FF0000", "w": 2}}, {**IMG, "id": "t2", "x": 50, "y": 1, "border": {"c": "#00FF00", "w": 1}}]), images=IMGS)
th = rezip(one, "word/document.xml", lambda s: s.replace('<a:srgbClr val="FF0000"/>', '<a:schemeClr val="accent1"/>', 1))
nd3, _, warn3 = I.read(th)
g3 = [o for o in nd3.get("objects", []) if o.get("type") == "image"]
check("DOCX 테마 색 테두리(테마를 읽지 않는다) - 테두리 없이 옮기고 경고 한 줄 · 다른 그림 테두리는 그대로",
      "border" not in g3[0] and g3[1].get("border") == {"c": "#00FF00", "w": 1} and [w for w in warn3 if "그림 테두리 1개" in w], (g3, warn3))


# ---- 2b. DOCX 테마 색 테두리(0.26.67) - 문서 테마(word/theme/theme1.xml · 관계의 theme 대상)의 색 표로 schemeClr 를 푼다(시트 XLSX 와 같은 표 · shape_style.theme_colors)
THEME = ('<a:theme xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" name="Office"><a:themeElements><a:clrScheme name="Office">'
         '<a:dk1><a:sysClr val="windowText" lastClr="000000"/></a:dk1><a:lt1><a:sysClr val="window" lastClr="FFFFFF"/></a:lt1>'
         '<a:dk2><a:srgbClr val="44546A"/></a:dk2><a:lt2><a:srgbClr val="E7E6E6"/></a:lt2><a:accent1><a:srgbClr val="4472C4"/></a:accent1>'
         '<a:accent2><a:srgbClr val="ED7D31"/></a:accent2></a:clrScheme></a:themeElements></a:theme>')


def addzip(data, part, text):
    zin, out = zipfile.ZipFile(io.BytesIO(data)), io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zo:
        for it in zin.infolist():
            zo.writestr(it, zin.read(it.filename))
        zo.writestr(part, text.encode("utf-8"))
    return out.getvalue()


def imgs_of(data):
    nd_, _, w_ = I.read(data)
    return [o for o in nd_.get("objects", []) if o.get("type") == "image"], w_


SI_OLD = r'<a:(dk1|lt1|dk2|lt2|accent\d|hlink|folHlink)>.*?(?:val|lastClr)="([0-9A-Fa-f]{6})"'  # 0.26.66 sheet_import._theme_rgb 의 식(옮긴 뒤에도 결과가 같은가)
TH_TBL = {"dk1": "000000", "lt1": "FFFFFF", "dk2": "44546A", "lt2": "E7E6E6", "accent1": "4472C4", "accent2": "ED7D31"}
check("shape_style.theme_colors - 테마 글 → 색 표(sysClr lastClr · srgbClr) · 0.26.66 sheet_import 식과 같은 결과",
      SS.theme_colors(THEME) == TH_TBL == dict(re.findall(SI_OLD, THEME, re.S)) and SS.theme_colors("") == {}, SS.theme_colors(THEME))
g5, w5 = imgs_of(addzip(th, "word/theme/theme1.xml", THEME))
check("DOCX 테마 색 테두리 - word/theme/theme1.xml 이 있으면 푼다(accent1 → #4472C4) · 다른 그림 그대로 · 경고 없음",
      g5[0].get("border") == {"c": "#4472C4", "w": 2} and g5[1].get("border") == {"c": "#00FF00", "w": 1} and not [w for w in w5 if "테두리" in w], (g5, w5))
th6 = rezip(one, "word/document.xml", lambda s: s.replace('<a:srgbClr val="FF0000"/>', '<a:schemeClr val="tx1"/>', 1)
            .replace('<a:srgbClr val="00FF00"/>', '<a:schemeClr val="accent2"><a:lumMod val="75000"/></a:schemeClr>', 1))
g6, w6 = imgs_of(addzip(th6, "word/theme/theme1.xml", THEME))
check("DOCX 테마 색 - 별칭 tx1 → dk1(#000000) · 색 변형(lumMod)이 붙은 색은 지금처럼 테두리 없이 경고 한 줄",
      g6[0].get("border") == {"c": "#000000", "w": 2} and "border" not in g6[1] and [w for w in w6 if "그림 테두리 1개" in w], (g6, w6))
rel = ('<Relationship Id="rIdThZ9" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/theme" Target="theme/custom.xml"/></Relationships>')
th7 = addzip(rezip(th, "word/_rels/document.xml.rels", lambda s: s.replace("</Relationships>", rel, 1)), "word/theme/custom.xml", THEME.replace("4472C4", "123ABC"))
g7, w7 = imgs_of(th7)
check("DOCX 테마 - 문서 관계(document.xml.rels)의 theme 대상을 읽는다(다른 이름 · word/ 아래)",
      g7[0].get("border") == {"c": "#123ABC", "w": 2} and not [w for w in w7 if "테두리" in w], (g7, w7))
g8, w8 = imgs_of(addzip(th, "word/theme/theme1.xml", "<a:theme/>"))
check("DOCX 테마 - 테마에 색 표가 없으면 전처럼 테두리 없이 경고 한 줄",
      "border" not in g8[0] and [w for w in w8 if "그림 테두리 1개" in w], (g8, w8))

# ---- 3. 줄 안 그림(wp:inline 그림 블록) - 렌더(page-render.js blockEl) · 내보내기(export_docx._pic_run)가 src · w · h · alt · align · caption 만 → 가져오기도 그대로
pr = (STUDIO / "page-render.js").read_text(encoding="utf-8")
ex = (STUDIO / "export_docx.py").read_text(encoding="utf-8")
check("원문 - 그림 블록 렌더 · 내보내기는 테두리 · 톤 · 효과 · 투명도 · 자르기 · 링크를 쓰지 않는다(_pic_run(src, w, h, alt, …))",
      "def _pic_run(src, w, h, alt, ctx, width_mm):" in ex and 'pic = _pic_run(src, b.get("w"), b.get("h"), b.get("alt"), ctx, width_mm)' in ex
      and 'el = d.createElement("div"); el.className = "pg-image"; el.style.textAlign = b.align || "center";' in pr)
blk = X.build(page_with([], blocks=[{"id": "i1", "type": "image", "src": "a.png", "w": 30, "alt": "그림"}]), images=IMGS)
blk = rezip(blk, "word/document.xml", lambda s: s.replace('<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr>',
                                                          '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:ln w="25400"><a:solidFill><a:srgbClr val="FF0000"/></a:solidFill></a:ln></pic:spPr>', 1))
nd4, _, _ = I.read(blk)
ib = [b for b in nd4.get("blocks", []) if b.get("type") == "image"]
check("줄 안 그림 - a:ln 이 있어도 src · w · alt 만(테두리는 붙이지 않는다 - 그리지 못하는 필드)",
      len(ib) == 1 and set(ib[0]) <= {"id", "type", "src", "w", "h", "alt", "align", "caption"} and ib[0].get("alt") == "그림", ib)

# ---- 4. 시트 XLSX 그림 - XlsxWriter 메모리 통합 문서 → export_xlsx._shape_fx(파일 대신 메모리) → sheet_import._pic_props 되읽기
import export_xlsx as XL  # noqa: E402
import sheet_import as SI  # noqa: E402 - _pic_props · _theme_rgb(순수 함수)만 부른다(엑셀을 띄우는 to_doc · import_drawings 는 부르지 않는다)
import xlsxwriter  # noqa: E402


class MemPath:
    store = {}

    def __init__(self, p):
        self.p = str(p)

    def read_bytes(self):
        return MemPath.store[self.p]

    def write_bytes(self, b):
        MemPath.store[self.p] = b


XB = [{"c": "#FF0000", "w": 2, "dash": d} for d in SS.DASHES] + [{"c": "#0000FF80", "w": 0.75}, {"w": 1}, None]
XPICS = [{"w": 100, "h": 50, **({"border": b} if b else {})} for b in XB]
sv = SD.validate({"kind": "sheet", "id": "s", "title": "s", "sheets": [{"id": "t1", "name": "S", "cells": {},
                  "drawings": [{"type": "image", "id": f"i{i}", "src": "a.png", "at": f"B{i * 5 + 1}", **p} for i, p in enumerate(XPICS)]}]})
check("시트 문서 검사 통과(테두리 9가지 + 투명 · 색 없음 · 없음)", sv is None, sv)
buf = io.BytesIO()
wb = xlsxwriter.Workbook(buf, {"in_memory": True})
ws = wb.add_worksheet("S")
for i, _ in enumerate(XPICS):
    ws.insert_image(i * 5, 1, "a.png", {"image_data": io.BytesIO(PNG), "x_scale": 25, "y_scale": 25})
wb.close()
MemPath.store["o.xlsx"] = buf.getvalue()
_path = XL.Path
XL.Path = MemPath
try:
    XL._shape_fx("o.xlsx", [], XPICS)
finally:
    XL.Path = _path
dr = zipfile.ZipFile(io.BytesIO(MemPath.store["o.xlsx"])).read("xl/drawings/drawing1.xml").decode("utf-8")
XD = "{http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing}"
pics = list(ET.fromstring(dr).iter(XD + "pic"))
xback, xlost = [], []
for pic in pics:
    d = {"w": 100, "h": 50}
    SI._pic_props(pic, d, A, {}, xlost)
    xback.append(d.get("border"))
check("XLSX 그림 수 같음", len(pics) == len(XPICS), len(pics))
check("XLSX 그림 테두리 되읽기(_pic_props) - 9가지 · 투명도 · 색 없음 = #333333 · 없음 = 키 없음 · lost 없음",
      xback == [want(b) for b in XB] and xlost == [], (xback, xlost))
d0 = {"w": 100, "h": 50}
SI._pic_props(pics[-1], d0, A)
check("XLSX _pic_props - 테두리 없는 그림 · 옛 호출(scheme · lost 없이)도 그대로", "border" not in d0, d0)
check("_theme_rgb - 테마 글의 srgbClr · sysClr lastClr 를 읽는다(칸 색과 같은 표)",
      SI._theme_rgb('<a:dk1><a:sysClr val="windowText" lastClr="000000"/></a:dk1><a:lt1><a:sysClr val="window" lastClr="FFFFFF"/></a:lt1><a:accent1><a:srgbClr val="4472C4"/></a:accent1>')
      == {"dk1": "000000", "lt1": "FFFFFF", "accent1": "4472C4"})
scheme_dr = dr.replace('<a:srgbClr val="FF0000"/>', '<a:schemeClr val="accent1"/>', 1).replace('<a:srgbClr val="FF0000"/>', '<a:schemeClr val="accent2"><a:lumMod val="75000"/></a:schemeClr>', 1)
sp = list(ET.fromstring(scheme_dr).iter(XD + "pic"))
sl = []
d1, d2 = {"w": 100, "h": 50}, {"w": 100, "h": 50}
SI._pic_props(sp[0], d1, A, {"accent1": "4472C4"}, sl)
SI._pic_props(sp[1], d2, A, {"accent1": "4472C4", "accent2": "ED7D31"}, sl)
check("XLSX 테마 색 - 테마 표로 푼다(accent1 → #4472C4) · 색 변형(lumMod)은 테두리 없이 lost 한 개",
      d1.get("border") == {"c": "#4472C4", "w": 2} and "border" not in d2 and sl == ["color"], (d1.get("border"), d2.get("border"), sl))

print(f"\n{'실패 ' + str(len(fails)) if fails else '통과'} {n - len(fails)}/{n}")
sys.exit(1 if fails else 0)
