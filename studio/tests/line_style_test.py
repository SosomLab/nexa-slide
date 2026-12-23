# -*- coding: utf-8 -*-
"""선 모양 · 화살촉(0.26.62) 시험 - 페이지 · 시트 도형의 line.dash 9가지 · arrowStart · arrowEnd {type, size}(슬라이드 선과 같은 필드 · 값).
보는 것: shape_style 의 이름 · 값이 슬라이드(common.py · render.js 원문)와 같다 · check_arrows · ends_xml · ends_from_ln · page_doc · sheet_doc 검사 ·
  DOCX = a:prstDash 같은 이름 · a:headEnd / a:tailEnd type · w · len(PPTX 와 같은 꼴) · 다시 가져오면 같은 그림(선 모양 · 양 끝 화살촉) ·
  화살촉 · 새 선 모양이 없는 문서는 전과 같은 a:ln 글(0.26.61 의 출력을 고정한 글과 같다).
XLSX 내보내기는 작업 공간 · 임시 폴더가 필요해 xlsx_line_style_test.py 에 따로. 서버 · Office · 임시 폴더 · 작업 공간 없음.
  python studio/tests/line_style_test.py"""
import ast
import os
import io
import re
import sys
import zipfile
from pathlib import Path

STUDIO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDIO))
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


def common_literal(name):
    """common.py 의 상수 리터럴(가져오지 않고 - common 은 작업 공간이 있어야 뜬다)"""
    tree = ast.parse((STUDIO / "common.py").read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name for t in node.targets):
            return ast.literal_eval(node.value)
    return None


# ---- 1. 이름 · 값이 슬라이드와 같다
check("shape_style.DASHES = common.LINE_DASHES 의 이름(9가지 · 같은 차례)", list(SS.DASHES) == list(common_literal("LINE_DASHES")), SS.DASHES)
check("shape_style.ARROW_TYPES · ARROW_SIZES = common.ARROW_TYPES · ARROW_SIZES", list(SS.ARROW_TYPES) == common_literal("ARROW_TYPES") and list(SS.ARROW_SIZES) == list(common_literal("ARROW_SIZES")))
js = (STUDIO / "nexa-shape.js").read_text(encoding="utf-8")
check("화면 공용 칸(nexa-shape.js)과 같은 이름 - DASH_PAT 이름 · ARROW_TYPES · 크기",
      all(f"{d}: [" in js.split("const DASH_PAT = ", 1)[1].split(";", 1)[0] for d in SS.DASHES)
      and 'const ARROW_TYPES = ["none", "triangle", "arrow", "stealth", "diamond", "oval"], ARROW_SIZES = { sm: 2, med: 3, lg: 5 };' in js)
check("LN_DASH - dash · dot 은 전과 같은 값(dash · sysDot) · 나머지는 같은 이름(common.prst_dash 와 같다)",
      SS.LN_DASH == {"dash": "dash", "dot": "sysDot", "sysDash": "sysDash", "sysDot": "sysDot", "dashDot": "dashDot", "lgDash": "lgDash", "lgDashDot": "lgDashDot", "lgDashDotDot": "lgDashDotDot"})
check("DASH_FROM - 가져오기 = import_pptx.DASH_FULL 과 같다", "DASH_FULL = " in (STUDIO / "import_pptx.py").read_text(encoding="utf-8")
      and all(f'"{k}": "{v}"' in (STUDIO / "import_pptx.py").read_text(encoding="utf-8").split("DASH_FULL = ", 1)[1].split("}", 1)[0] for k, v in SS.DASH_FROM.items()))

# ---- 2. 검사 · 화살촉 계산
check("check_arrows - {type, size?} 만 · 모르는 종류 · 크기 · 키 · 객체 아님은 까닭",
      [SS.check_arrows({}), SS.check_arrows({"arrowEnd": {"type": "oval"}}), SS.check_arrows({"arrowStart": {"type": "none", "size": "lg"}}), bool(SS.check_arrows({"arrowEnd": {"type": "zz"}})),
       bool(SS.check_arrows({"arrowEnd": {"type": "oval", "size": "xl"}})), bool(SS.check_arrows({"arrowEnd": {"type": "oval", "w": 1}})), bool(SS.check_arrows({"arrowStart": "oval"}))] == [None, None, None, True, True, True, True])
check("arrow_of - 화살표 = 옛 head(없으면 end · 삼각 크게) · 선 = 없음 · 따로 고른 끝 · 크기 없으면 med · none = 없음",
      [SS.arrow_of({"shape": "arrow"}, "end"), SS.arrow_of({"shape": "arrow"}, "start"), SS.arrow_of({"shape": "line"}, "end"), SS.arrow_of({"shape": "line", "arrowEnd": {"type": "arrow"}}, "end"),
       SS.arrow_of({"shape": "arrow", "arrowEnd": {"type": "none", "size": "lg"}}, "end"), SS.arrow_of({"shape": "arrow", "head": "both"}, "start")]
      == [{"type": "triangle", "size": "lg"}, None, None, {"type": "arrow", "size": "med"}, None, {"type": "triangle", "size": "lg"}])
check("ends_xml - 고르지 않은 화살표 = 옛 글(arrow_ends_xml) · 선 = '' · 고른 선 = type · w · len(시작 headEnd → 끝 tailEnd)",
      [SS.ends_xml({"shape": "arrow"}), SS.ends_xml({"shape": "arrow", "head": "none"}), SS.ends_xml({"shape": "line"}),
       SS.ends_xml({"shape": "line", "arrowStart": {"type": "stealth", "size": "sm"}, "arrowEnd": {"type": "oval"}}), SS.ends_xml({"shape": "arrow", "head": "both", "arrowEnd": {"type": "diamond", "size": "lg"}})]
      == ['<a:tailEnd type="triangle"/>', "", "", '<a:headEnd type="stealth" w="sm" len="sm"/><a:tailEnd type="oval" w="med" len="med"/>',
          '<a:headEnd type="triangle" w="lg" len="lg"/><a:tailEnd type="diamond" w="lg" len="lg"/>'])
def E(**attrs):
    """가져오기 시험용 a:headEnd / a:tailEnd 비슷한 요소(속성만 본다)"""
    from xml.etree import ElementTree as ET
    e = ET.Element("x")
    for k, v in attrs.items():
        e.set(k, v)
    return e


check("ends_from_ln - 옛 꼴(type 만 있는 triangle) · none · 모르는 종류 · 없음은 적지 않는다 · len = 크기(없으면 med)",
      [SS.ends_from_ln(None, E(type="triangle")), SS.ends_from_ln(E(type="none"), E(type="zz")), SS.ends_from_ln(E(type="stealth", w="sm", len="sm"), E(type="oval")),
       SS.ends_from_ln(None, E(type="triangle", w="med", len="med"))]
      == [{}, {}, {"arrowStart": {"type": "stealth", "size": "sm"}, "arrowEnd": {"type": "oval", "size": "med"}}, {"arrowEnd": {"type": "triangle", "size": "med"}}])


def page_with(objs):
    d = P.new_page("l", "선 모양")
    d["blocks"] = [{"id": "p1", "type": "p", "runs": [{"t": "첫 문단"}]}]
    d["objects"] = objs
    return d


B = {"type": "shape", "anchor": "p1", "rel": "page", "w": 40, "h": 10}
pv = lambda objs: P.validate(P.normalize(page_with(objs)))  # noqa: E731
check("page_doc - 선 모양 9가지 · 선 · 화살표의 화살촉 통과 · 닫힌 도형의 화살촉 · 모르는 선 모양 · 틀린 화살촉 거절",
      [pv([{**B, "id": "a" + d, "shape": "line", "x": 1, "y": 1, "line": {"dash": d}} for d in SS.DASHES]) is None,
       pv([{**B, "id": "a", "shape": "line", "x": 1, "y": 1, "arrowEnd": {"type": "oval", "size": "sm"}}, {**B, "id": "b", "shape": "arrow", "x": 1, "y": 9, "arrowStart": {"type": "arrow"}}]) is None,
       bool(pv([{**B, "id": "a", "shape": "rect", "x": 1, "y": 1, "arrowEnd": {"type": "oval"}}])), bool(pv([{**B, "id": "a", "shape": "rect", "x": 1, "y": 1, "line": {"dash": "zigzag"}}])),
       bool(pv([{**B, "id": "a", "shape": "line", "x": 1, "y": 1, "arrowEnd": {"type": "oval", "size": "huge"}}]))] == [True, True, True, True, True],
      pv([{**B, "id": "a", "shape": "line", "x": 1, "y": 1, "arrowEnd": {"type": "oval", "size": "sm"}}]))
sv = lambda drs: SD.validate({"kind": "sheet", "id": "s", "title": "s", "sheets": [{"id": "t1", "name": "Sheet1", "cells": {}, "drawings": drs}]})  # noqa: E731
SL = {"type": "shape", "id": "ln1", "shape": "line", "at": "B2", "w": 100, "h": 0}
check("sheet_doc - 선 모양 lgDashDot · 선 · 화살표 화살촉 통과 · 닫힌 도형 화살촉 · 틀린 종류 거절",
      [sv([{**SL, "line": {"dash": "lgDashDot"}, "arrowStart": {"type": "stealth", "size": "lg"}}]) is None, sv([{**SL, "shape": "arrow", "arrowEnd": {"type": "diamond"}}]) is None,
       bool(sv([{**SL, "shape": "rect", "w": 50, "h": 30, "arrowEnd": {"type": "oval"}}])), bool(sv([{**SL, "arrowEnd": {"type": "zz"}}]))] == [True, True, True, True],
      sv([{**SL, "line": {"dash": "lgDashDot"}, "arrowStart": {"type": "stealth", "size": "lg"}}]))

# ---- 3. DOCX 내보내기 · 가져오기 왕복
NEW = [{**B, "id": "l2", "shape": "line", "x": 10, "y": 10, "line": {"c": "#C00000", "w": 2, "dash": "lgDashDot"}, "arrowStart": {"type": "stealth", "size": "sm"}, "arrowEnd": {"type": "oval", "size": "med"}},
       {**B, "id": "a2", "shape": "arrow", "x": 10, "y": 30, "head": "both", "arrowEnd": {"type": "diamond", "size": "lg"}},
       {**B, "id": "a3", "shape": "arrow", "x": 10, "y": 50, "line": {"dash": "sysDash"}, "arrowEnd": {"type": "arrow", "size": "sm"}},
       {**B, "id": "r1", "shape": "rect", "x": 60, "y": 10, "line": {"c": "#0000FF", "w": 1.5, "dash": "dashDot"}},
       {**B, "id": "r2", "shape": "ellipse", "x": 60, "y": 30, "line": {"dash": "lgDash"}},
       {**B, "id": "l3", "shape": "line", "x": 60, "y": 50, "line": {"dash": "lgDashDotDot"}}]
data = X.build(page_with(NEW))
doc = zipfile.ZipFile(io.BytesIO(data)).read("word/document.xml").decode("utf-8")
lns = re.findall(r"<a:ln\b.*?</a:ln>", doc)
check("DOCX - 선 모양 = a:prstDash 같은 이름(lgDashDot · sysDash · dashDot · lgDash · lgDashDotDot) · 화살촉 = headEnd / tailEnd type · w · len(시작 → 끝 차례)",
      len(lns) == 6 and '<a:prstDash val="lgDashDot"/><a:headEnd type="stealth" w="sm" len="sm"/><a:tailEnd type="oval" w="med" len="med"/>' in lns[0]
      and '<a:headEnd type="triangle" w="lg" len="lg"/><a:tailEnd type="diamond" w="lg" len="lg"/>' in lns[1] and '<a:prstDash val="sysDash"/><a:tailEnd type="arrow" w="sm" len="sm"/>' in lns[2]
      and "headEnd" not in lns[2] and '<a:prstDash val="dashDot"/>' in lns[3] and '<a:prstDash val="lgDash"/>' in lns[4] and lns[5].endswith('<a:prstDash val="lgDashDotDot"/></a:ln>'), lns)
got = [o for o in I.read(data)[0].get("objects", []) if o.get("type") != "image"]


def look(o):
    """그려지는 것 - 선 모양 · 양 끝 화살촉(도형 종류 line ↔ arrow 는 가져오기가 끝 표시로 정한다 - 그림이 같으면 같다)"""
    ln = o.get("line") or {}
    return (ln.get("dash", "solid"), SS.arrow_of(o, "start"), SS.arrow_of(o, "end"))


check("DOCX 가져오기 - 같은 차례 · 선 모양 · 양 끝 화살촉이 같다(dot 아닌 이름은 그대로)", [look(o) for o in got] == [look(o) for o in NEW], ([look(o) for o in got], [look(o) for o in NEW]))
check("DOCX 가져오기 - 다시 내보내면 같은 a:ln 글(두 번 왕복 안정)",
      re.findall(r"<a:ln\b.*?</a:ln>", zipfile.ZipFile(io.BytesIO(X.build(page_with([{**o, "anchor": "p1", "rel": "page"} for o in got])))).read("word/document.xml").decode("utf-8")) == lns)

# ---- 4. 전과 같다 - 화살촉 · 새 선 모양이 없는 문서(0.26.61 출력을 고정한 글)
OLD = [{**B, "id": "a1", "shape": "arrow", "x": 10, "y": 10},
       {**B, "id": "a2", "shape": "arrow", "x": 10, "y": 30, "head": "both", "line": {"c": "#C00000", "w": 2, "dash": "dash"}},
       {**B, "id": "a3", "shape": "arrow", "x": 10, "y": 50, "head": "none"},
       {**B, "id": "a4", "shape": "arrow", "x": 10, "y": 70, "head": "start", "flip": True},
       {**B, "id": "l1", "shape": "line", "x": 60, "y": 10, "line": {"dash": "dot"}},
       {**B, "id": "r1", "shape": "rect", "x": 60, "y": 30, "line": {"c": "#0000FF", "w": 1.5, "dash": "dash"}, "fill": "#FFEEAA"},
       {**B, "id": "r2", "shape": "ellipse", "x": 60, "y": 50, "line": None}]
WANT = ['<a:ln w="12700"><a:solidFill><a:srgbClr val="333333"/></a:solidFill><a:tailEnd type="triangle"/></a:ln>',
        '<a:ln w="25400"><a:solidFill><a:srgbClr val="C00000"/></a:solidFill><a:prstDash val="dash"/><a:headEnd type="triangle"/><a:tailEnd type="triangle"/></a:ln>',
        '<a:ln w="12700"><a:solidFill><a:srgbClr val="333333"/></a:solidFill></a:ln>',
        '<a:ln w="12700"><a:solidFill><a:srgbClr val="333333"/></a:solidFill><a:headEnd type="triangle"/></a:ln>',
        '<a:ln w="12700"><a:solidFill><a:srgbClr val="333333"/></a:solidFill><a:prstDash val="sysDot"/></a:ln>',
        '<a:ln w="19050"><a:solidFill><a:srgbClr val="0000FF"/></a:solidFill><a:prstDash val="dash"/></a:ln>',
        "<a:ln><a:noFill/></a:ln>"]
od = zipfile.ZipFile(io.BytesIO(X.build(page_with(OLD)))).read("word/document.xml").decode("utf-8")
check("DOCX 전과 같다 - 옛 꼴(머리 head · dash · dot · 선 없음)의 a:ln 글이 0.26.61 과 같다", re.findall(r"<a:ln\b.*?</a:ln>|<a:ln\b[^>]*/>", od) == WANT, re.findall(r"<a:ln\b.*?</a:ln>", od))
ob = list(I.read(X.build(page_with(OLD)))[0].get("objects", []))
check("DOCX 옛 꼴 가져오기 - arrowStart · arrowEnd 를 새로 적지 않는다 · 선 모양 dash · dot 그대로",
      not any("arrowStart" in o or "arrowEnd" in o for o in ob) and [(o.get("line") or {}).get("dash") for o in ob] == [None, "dash", None, None, "dot", "dash", None], [(o.get("line"), o.get("head")) for o in ob])

# ---- 5. 슬라이드 PPTX - 공용 화살촉 칸은 head 없이 끝 값만 적을 수 있다(옛 고르기 칸은 head 를 늘 적었다) → common.arrow_of · export_pptx.style_line 이 옛 꼴과 같다
#   (export_pptx 는 common 을 읽어 작업 공간이 있어야 뜬다 - 저장소의 예제 작업 공간을 읽기만 한다)
os.environ.setdefault("NEXA_SLIDE_WORKSPACE", str(STUDIO.parent / "example"))
import common as C  # noqa: E402
import export_pptx as EP  # noqa: E402
from lxml import etree  # noqa: E402
from pptx.oxml.ns import qn  # noqa: E402


def pptx_ln(el):
    ln = etree.Element(qn("a:ln"))
    EP.style_line(ln, el)
    return etree.tostring(ln).decode()


def old_form(el):
    """0.26.61 까지의 슬라이드 setProp 꼴 - 끝 값은 그대로 두고 head 를 양 끝에서 셈해 늘 적는다"""
    hs, he = bool(C.arrow_of(el, "start")), bool(C.arrow_of(el, "end"))
    return {**el, "head": "both" if hs and he else "start" if hs else "end" if he else "none"}


HEADLESS = [{"id": "a", "type": "line", "x1": 10, "y1": 10, "x2": 200, "y2": 80, "width": 2, "arrowStart": {"type": "stealth", "size": "med"}},
            {"id": "a", "type": "line", "x1": 10, "y1": 10, "x2": 200, "y2": 80, "width": 2, "arrowEnd": {"type": "oval", "size": "med"}},
            {"id": "a", "type": "line", "x1": 10, "y1": 10, "x2": 200, "y2": 80, "width": 2, "arrowStart": {"type": "diamond", "size": "med"}, "arrowEnd": {"type": "none", "size": "sm"}},
            {"id": "a", "type": "line", "x1": 10, "y1": 10, "x2": 200, "y2": 80, "width": 2, "dash": "lgDash", "arrowStart": {"type": "arrow", "size": "lg"}, "arrowEnd": {"type": "stealth", "size": "med"}},
            {"id": "b", "type": "arrow", "x1": 10, "y1": 10, "x2": 200, "y2": 80, "width": 3, "arrowEnd": {"type": "oval", "size": "lg"}},
            {"id": "d", "type": "arrow", "x1": 0, "y1": 0, "x2": 100, "y2": 50, "route": "elbow", "arrowEnd": {"type": "arrow", "size": "sm"}}]
check("슬라이드 PPTX - head 없이 끝 값만 있는 선 · 화살표 6사례 = 옛 꼴(head 를 셈해 적은 것)과 arrow_of · a:ln 글이 같다",
      all([C.arrow_of(e, k) for k in ("start", "end")] == [C.arrow_of(old_form(e), k) for k in ("start", "end")] and pptx_ln(e) == pptx_ln(old_form(e)) for e in HEADLESS),
      [(pptx_ln(e), pptx_ln(old_form(e))) for e in HEADLESS if pptx_ln(e) != pptx_ln(old_form(e))])
check("슬라이드 PPTX - 시작만 고른 선(head 없음)은 끝에 촉이 없다(tailEnd 없음 · headEnd stealth)", "tailEnd" not in pptx_ln(HEADLESS[0]) and 'headEnd type="stealth"' in pptx_ln(HEADLESS[0]), pptx_ln(HEADLESS[0]))

print(f"\n{'실패 ' + str(len(fails)) if fails else '통과'} {n - len(fails)}/{n}")
sys.exit(1 if fails else 0)
