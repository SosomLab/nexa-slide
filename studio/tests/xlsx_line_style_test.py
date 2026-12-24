# -*- coding: utf-8 -*-
"""시트 선 모양 · 화살촉 XLSX(0.26.62) - 도형 line.dash 9가지 · 선 · 화살표 arrowStart · arrowEnd {type, size}(슬라이드 · 페이지와 같은 필드).
보는 것: 선 · 화살표(xdr:cxnSp) a:ln = a:prstDash 같은 이름 + a:headEnd / a:tailEnd type · w · len(PPTX · 페이지 DOCX 와 같은 꼴) ·
  닫힌 도형(글 상자 xdr:sp)의 테두리 a:prstDash = 같은 이름(XlsxWriter dash_type 을 거쳐) ·
  화살촉 · 새 선 모양이 없는 문서는 전과 같은 a:ln 글(0.26.61 출력을 고정한 글). 시트 XLSX 가져오기는 Excel 이 없을 때(NEXA_SLIDE_NO_OFFICE 포함) 선 · 화살표를 벡터 도형으로 되읽는다(0.26.68 - 왕복은 xlsx_shape_roundtrip_test · Excel 이 있으면 그림으로).
  작업 공간 · 임시 폴더(tmpfiles)를 쓴다 - 서버 · Office 없음. 순수 검사는 line_style_test.py.
  python studio/tests/xlsx_line_style_test.py"""
import os
import re
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

FAILS, N = [], [0]


def check(name, ok, got=None):
    N[0] += 1
    print(("OK   " if ok else "FAIL ") + name + ("" if ok else f" → {got!r}"))
    if not ok:
        FAILS.append(name)


def drawing_lns(export, deck, out):
    export(deck, out)
    with zipfile.ZipFile(out) as z:
        x = z.read("xl/drawings/drawing1.xml").decode("utf-8")
    return re.findall(r"<xdr:(?:sp|cxnSp)\b.*?</xdr:(?:sp|cxnSp)>", x, re.S)


def run(tmp):
    import export_xlsx
    sheet = lambda drs: {"id": "ls", "title": "선 모양", "kind": "sheet", "sheets": [{"id": "t1", "name": "Sheet1", "cells": {"A1": 1}, "drawings": drs}]}  # noqa: E731
    new = [{"type": "shape", "id": "l1", "shape": "line", "at": "B2", "w": 100, "h": 0, "line": {"c": "#C00000", "w": 2, "dash": "lgDashDot"}, "arrowStart": {"type": "stealth", "size": "sm"}, "arrowEnd": {"type": "oval"}},
           {"type": "shape", "id": "a1", "shape": "arrow", "at": "B6", "w": 100, "h": 20, "head": "both", "arrowEnd": {"type": "diamond", "size": "lg"}},
           {"type": "shape", "id": "a2", "shape": "arrow", "at": "B10", "w": 100, "h": 20, "line": {"dash": "sysDash"}, "arrowEnd": {"type": "arrow", "size": "sm"}},
           {"type": "shape", "id": "r1", "shape": "rect", "at": "F2", "w": 80, "h": 40, "line": {"c": "#0000FF", "w": 1.5, "dash": "dashDot"}},
           {"type": "shape", "id": "r2", "shape": "ellipse", "at": "F8", "w": 80, "h": 40, "line": {"dash": "lgDash"}},
           {"type": "shape", "id": "r3", "shape": "round", "at": "F14", "w": 80, "h": 40, "line": {"dash": "lgDashDotDot"}},
           {"type": "shape", "id": "r4", "shape": "rect", "at": "F20", "w": 80, "h": 40, "line": {"dash": "sysDash"}}]
    sp = drawing_lns(export_xlsx.export, sheet(new), tmp / "new.xlsx")
    ln = [re.search(r"<a:ln\b.*?</a:ln>", s, re.S).group(0) if re.search(r"<a:ln\b.*?</a:ln>", s, re.S) else "" for s in sp]
    check("XLSX 선 - 연결선(cxnSp) a:ln = prstDash lgDashDot + headEnd stealth sm + tailEnd oval med(이 차례 · PPTX 와 같은 꼴)",
          "<xdr:cxnSp" in sp[0] and ln[0].endswith('<a:prstDash val="lgDashDot"/><a:headEnd type="stealth" w="sm" len="sm"/><a:tailEnd type="oval" w="med" len="med"/></a:ln>'), ln[:1])
    check("XLSX 화살표 - head both + 끝 diamond lg = 시작 옛 삼각(lg) · 끝 diamond / 끝만 열린 화살표 sm + sysDash",
          ln[1].endswith('<a:headEnd type="triangle" w="lg" len="lg"/><a:tailEnd type="diamond" w="lg" len="lg"/></a:ln>')
          and ln[2].endswith('<a:prstDash val="sysDash"/><a:tailEnd type="arrow" w="sm" len="sm"/></a:ln>') and "headEnd" not in ln[2], ln[1:3])
    check("XLSX 닫힌 도형 테두리 - prstDash 같은 이름(dashDot · lgDash · lgDashDotDot · sysDash)",
          ['<a:prstDash val="dashDot"/>' in ln[3], '<a:prstDash val="lgDash"/>' in ln[4], '<a:prstDash val="lgDashDotDot"/>' in ln[5], '<a:prstDash val="sysDash"/>' in ln[6]] == [True] * 4, ln[3:])
    check("XL_DASH - 공용 이름 → XlsxWriter dash_type 이 LN_DASH 와 같은 prstDash 가 되게(dash · dot 은 전과 같은 dash · round_dot)",
          export_xlsx.XL_DASH["dash"] == "dash" and export_xlsx.XL_DASH["dot"] == "round_dot" and set(export_xlsx.XL_DASH) == set(export_xlsx.shape_style.LN_DASH))
    old = [{"type": "shape", "id": "s1", "shape": "arrow", "at": "B2", "w": 100, "h": 20},
           {"type": "shape", "id": "s2", "shape": "arrow", "at": "B6", "w": 100, "h": 20, "head": "both", "line": {"c": "#0000FF80", "w": 3, "dash": "dot"}},
           {"type": "shape", "id": "s3", "shape": "line", "at": "B10", "w": 100, "h": 0, "line": {"dash": "dash"}},
           {"type": "shape", "id": "s4", "shape": "rect", "at": "F2", "w": 80, "h": 40, "line": {"c": "#C00000", "w": 2, "dash": "dash"}},
           {"type": "shape", "id": "s5", "shape": "ellipse", "at": "F8", "w": 80, "h": 40, "line": {"dash": "dot"}}]
    want = ['<a:ln w="12700"><a:solidFill><a:srgbClr val="333333"/></a:solidFill><a:tailEnd type="triangle"/></a:ln>',
            '<a:ln w="38100"><a:solidFill><a:srgbClr val="0000FF"><a:alpha val="50196"/></a:srgbClr></a:solidFill><a:prstDash val="sysDot"/><a:headEnd type="triangle"/><a:tailEnd type="triangle"/></a:ln>',
            '<a:ln w="12700"><a:solidFill><a:srgbClr val="333333"/></a:solidFill><a:prstDash val="dash"/></a:ln>',
            '<a:ln w="25400" cmpd="sng"><a:solidFill><a:srgbClr val="C00000"/></a:solidFill><a:prstDash val="dash"/></a:ln>',
            '<a:ln w="12700" cmpd="sng"><a:solidFill><a:srgbClr val="333333"/></a:solidFill><a:prstDash val="sysDot"/></a:ln>']
    osp = drawing_lns(export_xlsx.export, sheet(old), tmp / "old.xlsx")
    oln = [m.group(0) for m in (re.search(r"<a:ln\b.*?</a:ln>", s, re.S) for s in osp) if m]
    check("XLSX 전과 같다 - 옛 꼴(머리 head · dash · dot · 반투명)의 a:ln 글이 0.26.61 과 같다", oln == want, oln)
    print(f"\n{'실패 ' + str(len(FAILS)) if FAILS else '통과'} {N[0] - len(FAILS)}/{N[0]}")
    return 1 if FAILS else 0


if __name__ == "__main__":
    import tmpfiles  # noqa: E402
    TMP = tmpfiles.process_dir("xlsx-line")  # 시험이 끝나면 지운다
    (TMP / "nexa-slide.json").write_text("{}", encoding="utf-8")
    os.environ["NEXA_SLIDE_WORKSPACE"] = str(TMP)  # export_xlsx 가 common 을 읽는다 - 빈 작업 공간이면 된다
    sys.exit(run(TMP))
