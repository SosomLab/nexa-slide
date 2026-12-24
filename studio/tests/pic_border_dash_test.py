# -*- coding: utf-8 -*-
"""그림 테두리 선 모양 9가지(0.26.65) 시험 - border.dash 가 도형 선과 같은 이름(solid · dash · dot · sysDash · sysDot · dashDot · lgDash · lgDashDot · lgDashDotDot).
보는 것: 화면 CSS(render.js imageBorderCss · page-render.js borderCss - 못 그리는 꼴은 dotted · dashed 로 가깝게 · 옛 값 · 모르는 값은 전과 같은 글) ·
  슬라이드 PPTX(export_pptx.image_border → a:prstDash 같은 이름 · 옛 값 dash · dot · 없음 · 모르는 값은 전과 같은 spPr) · PPTX 가져오기 되읽기(_pic_style) ·
  DOCX(export_docx.build) · XLSX(export_xlsx._shape_fx - 메모리) 그림 a:ln prstDash · page_doc · sheet_doc 검사 통과.
서버 · Office · 임시 폴더 없음(작업 공간 = 엔진 example 읽기만).
  python studio/tests/pic_border_dash_test.py"""
import io
import os
import re
import struct
import sys
import zipfile
import zlib
from pathlib import Path

STUDIO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDIO))
os.environ.setdefault("NEXA_SLIDE_WORKSPACE", str(STUDIO.parent / "example"))
import common  # noqa: E402
import export_docx as X  # noqa: E402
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
DASHES = ["solid", "dash", "dot", "sysDash", "sysDot", "dashDot", "lgDash", "lgDashDot", "lgDashDotDot"]
PRST = {"solid": None, "dash": "dash", "dot": "sysDot", "sysDash": "sysDash", "sysDot": "sysDot", "dashDot": "dashDot", "lgDash": "lgDash", "lgDashDot": "lgDashDot", "lgDashDotDot": "lgDashDotDot"}

# ---- 1. 이름이 슬라이드 · 공용과 같다 · 화면 CSS 규칙(원문 대조)
rj = (STUDIO / "render.js").read_text(encoding="utf-8")
pr = (STUDIO / "page-render.js").read_text(encoding="utf-8")
check("이름 - common.LINE_DASHES = shape_style.DASHES = 9가지 · LN_DASH(DOCX · XLSX) = PRST",
      list(common.LINE_DASHES) == DASHES and list(SS.DASHES) == DASHES and all(SS.LN_DASH.get(k) == v for k, v in PRST.items() if v) and "solid" not in SS.LN_DASH)
CSS = {"solid": "solid", "dash": "dashed", "dot": "dotted", "sysDash": "dashed", "sysDot": "dotted", "dashDot": "dashed", "lgDash": "dashed", "lgDashDot": "dashed", "lgDashDotDot": "dashed", None: "solid", "zzz": "solid"}


def css_slide(d):  # render.js imgBorderStyle 의 옮김(원문 대조는 아래)
    return "dotted" if d in ("dot", "sysDot") else "dashed" if isinstance(d, str) and d != "solid" and d in common.LINE_DASHES else "solid"


def css_page(d):  # page-render.js borderStyle 의 옮김
    return "dotted" if d in ("dot", "sysDot") else "dashed" if d in ("dash", "sysDash", "dashDot", "lgDash", "lgDashDot", "lgDashDotDot") else "solid"


check("화면 CSS - render.js imgBorderStyle · page-render.js borderStyle 원문 · 같은 규칙(점 = dotted · 그 밖 무늬 = dashed · 없음 · 모르는 값 = solid)",
      'const imgBorderStyle = (d) => (d === "dot" || d === "sysDot" ? "dotted" : typeof d === "string" && d !== "solid" && Object.prototype.hasOwnProperty.call(LINE_DASHES, d) ? "dashed" : "solid");' in rj
      and "border:${R2(w * 4 / 3)}px ${imgBorderStyle(b.dash)} " in rj
      and 'const BORDER_DASHED = ["dash", "sysDash", "dashDot", "lgDash", "lgDashDot", "lgDashDotDot"];' in pr
      and 'const borderStyle = (d) => (d === "dot" || d === "sysDot" ? "dotted" : BORDER_DASHED.includes(d) ? "dashed" : "solid");' in pr
      and "border:${len} ${borderStyle(b.dash)} " in pr
      and all(css_slide(k) == v and css_page(k) == v for k, v in CSS.items()))

# ---- 2. 검사 - page_doc · sheet_doc 가 9가지를 받고 모르는 값은 거절
B = {"anchor": "p1", "rel": "page", "w": 40, "h": 20}
IMG = {**B, "type": "image", "src": "a.png"}


def page_with(objs):
    d = P.new_page("l", "테두리")
    d["blocks"] = [{"id": "p1", "type": "p", "runs": [{"t": "첫 문단"}]}]
    d["objects"] = objs
    return d


pv = lambda objs: P.validate(P.normalize(page_with(objs)))  # noqa: E731
sv = lambda drs: SD.validate({"kind": "sheet", "id": "s", "title": "s", "sheets": [{"id": "t1", "name": "Sheet1", "cells": {}, "drawings": drs}]})  # noqa: E731
SIMG = {"type": "image", "id": "im1", "src": "a.png", "at": "B2", "w": 100, "h": 50}
check("page_doc · sheet_doc - 그림 테두리 dash 9가지 통과 · 모르는 값 거절",
      [pv([{**IMG, "id": f"g{i}", "x": 1, "y": 1 + i * 22, "border": {"w": 1, "dash": d}} for i, d in enumerate(DASHES)]) is None,
       bool(pv([{**IMG, "id": "g", "x": 1, "y": 1, "border": {"w": 1, "dash": "zzz"}}])),
       sv([{**SIMG, "id": f"im{i}", "border": {"w": 1, "dash": d}} for i, d in enumerate(DASHES)]) is None,
       bool(sv([{**SIMG, "border": {"w": 1, "dash": "zzz"}}]))] == [True, True, True, True])

# ---- 3. 슬라이드 PPTX - image_border → a:prstDash · 옛 값은 전과 같은 spPr · PPTX 가져오기 되읽기
import export_pptx as EP  # noqa: E402
import import_pptx as IP  # noqa: E402
from lxml import etree  # noqa: E402
from pptx import Presentation  # noqa: E402
from pptx.enum.dml import MSO_LINE_DASH_STYLE  # noqa: E402
from pptx.util import Emu, Pt  # noqa: E402


def old_border(pic, el):  # 0.26.64 export_pptx.image_border 그대로(옛 값의 XML 이 같은지 대조)
    b = el.get("border")
    if not isinstance(b, dict) or el.get("effect") == "frame":
        return
    w = b.get("w")
    w = min(float(w), 20.0) if isinstance(w, (int, float)) and not isinstance(w, bool) and w > 0 else 1.0
    pic.line.width = Pt(w)
    EP.set_line_color(pic.line, b.get("c") or "#333333", "#333333")
    if b.get("dash") in ("dash", "dot"):
        pic.line.dash_style = MSO_LINE_DASH_STYLE.ROUND_DOT if b["dash"] == "dot" else MSO_LINE_DASH_STYLE.DASH


def pic_of(el, fn):
    prs = Presentation()
    sl = prs.slides.add_slide(prs.slide_layouts[6])
    shp = sl.shapes.add_picture(io.BytesIO(PNG), Emu(0), Emu(0), Emu(952500), Emu(476250))
    fn(shp, el)
    return shp


sp = lambda shp: etree.tostring(shp._element.find(f"{IP._P}spPr")).decode()  # noqa: E731
OLD = [None, {"w": 2}, {"c": "#FF0000", "w": 1.5, "dash": "dash"}, {"c": "#00FF0080", "w": 3, "dash": "dot"}, {"w": 1, "dash": "solid"}, {"w": 1, "dash": "zzz"}]
same_old = [sp(pic_of({"type": "image", **({"border": b} if b else {})}, EP.image_border)) == sp(pic_of({"type": "image", **({"border": b} if b else {})}, old_border)) for b in OLD]
check("PPTX - 테두리 없음 · 실선 · dash · dot · solid · 모르는 값 = 전과 같은 spPr(0.26.64 image_border 와 대조)", all(same_old), same_old)
got = []
for d in DASHES:
    x = sp(pic_of({"type": "image", "border": {"c": "#112233", "w": 2, "dash": d}}, EP.image_border))
    m = re.search(r'<a:prstDash val="([^"]+)"/>', x)
    got.append(m.group(1) if m else None)
check("PPTX - a:prstDash = 같은 이름(dot = sysDot · solid = 없음)", got == [PRST[d] for d in DASHES], got)
check("PPTX - 액자 그림은 테두리 없음(액자가 이긴다 · 새 값도)", "prstDash" not in sp(pic_of({"type": "image", "effect": "frame", "border": {"w": 2, "dash": "lgDash"}}, EP.image_border)))
back = []
for d in DASHES:
    shp = pic_of({"type": "image", "border": {"c": "#112233", "w": 2, "dash": d}}, EP.image_border)
    item = {}
    IP._pic_style(shp, item, IP._Theme())
    back.append(item.get("border", {}).get("dash", "solid"))
WANT_BACK = ["solid", "dash", "dot", "sysDash", "dot", "dashDot", "lgDash", "lgDashDot", "lgDashDotDot"]  # sysDot = dot(선 · 도형 테두리 왕복과 같다)
check("PPTX 가져오기(_pic_style) - 9가지 되읽기(sysDot → dot · 색 · 굵기 그대로)", back == WANT_BACK, back)
shp = pic_of({"type": "image", "border": {"c": "#112233", "w": 2, "dash": "lgDashDot"}}, EP.image_border)
item = {}
IP._pic_style(shp, item, IP._Theme())
check("PPTX 가져오기 - border = {c, w, dash}", item.get("border") == {"c": "#112233", "w": 2, "dash": "lgDashDot"}, item.get("border"))

# ---- 4. DOCX - 그림 a:ln 의 a:prstDash(shape_style.line_xml)
OBJS = [{**IMG, "id": f"g{i}", "x": 1, "y": 1 + i * 22, "border": {"c": "#FF0000", "w": 1, "dash": d}} for i, d in enumerate(DASHES)]
doc = zipfile.ZipFile(io.BytesIO(X.build(page_with(OBJS), images={"a.png": (PNG, 4, 2)}))).read("word/document.xml").decode("utf-8")
lns = re.findall(r'<a:ln w="12700"><a:solidFill><a:srgbClr val="FF0000"/></a:solidFill>(?:<a:prstDash val="([^"]+)"/>)?</a:ln>', doc)
check("DOCX 그림 테두리 - a:prstDash 같은 이름 9가지(solid = 없음)", [x or None for x in lns] == [PRST[d] for d in DASHES], lns)

# ---- 5. XLSX - 그림 a:ln(XlsxWriter 메모리 통합 문서 → _shape_fx - 파일 없이)
import export_xlsx as XL  # noqa: E402
import xlsxwriter  # noqa: E402


class MemPath:
    store = {}

    def __init__(self, p):
        self.p = str(p)

    def read_bytes(self):
        return MemPath.store[self.p]

    def write_bytes(self, b):
        MemPath.store[self.p] = b


XPICS = [{"w": 100, "h": 50, "border": {"c": "#0000FF", "w": 1, "dash": d}} for d in DASHES]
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
xl = re.findall(r'<a:ln w="12700"><a:solidFill><a:srgbClr val="0000FF"/></a:solidFill>(?:<a:prstDash val="([^"]+)"/>)?</a:ln>', dr)
check("XLSX 그림 테두리 - a:prstDash 같은 이름 9가지(solid = 없음)", [x or None for x in xl] == [PRST[d] for d in DASHES], xl)

print(f"\n{'실패 ' + str(len(fails)) if fails else '통과'} {n - len(fails)}/{n}")
sys.exit(1 if fails else 0)
