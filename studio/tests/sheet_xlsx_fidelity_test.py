# -*- coding: utf-8 -*-
"""시트 XLSX 충실도 시험 - 엑셀에서 자주 쓰는데 가져오기 · 내보내기에서 말없이 잃던 것(칸 링크 · 정렬 확장 · 탭 색/숨김/머리글/확대 ·
채움 무늬 · 그라데이션 · 대각선/이중 테두리 · 위/아래 첨자 · 이중 밑줄 · indexed 색 · 데이터 유효성 전 종류 · 페이지 설정 · 시트 보호 · 행/열 그룹 · 가져오기 경고).

기준은 왕복: 우리 문서 → export_xlsx → sheet_import.import_xlsx = 같은 값. 엑셀이 쓴 꼴은 내보낸 파일의 XML 을 코드로 고쳐 만든다(저장소에 xlsx 를 두지 않는다).
서버 · Excel · 브라우저 없이 돈다 - import_xlsx 만 부른다(그림 · 도형 분기 import_drawings 는 to_doc 의 asset_root 가 있을 때만 - 15번 묶음만 부르고 Excel 호출 sheet_theme.export_shapes 는 가짜로 바꾼다).

    python studio/tests/sheet_xlsx_fidelity_test.py
"""
import copy
import os
import re
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import tmpfiles  # noqa: E402
TMP = tmpfiles.process_dir("sheet-fid")  # 시험이 끝나면 지운다
(TMP / "nexa-slide.json").write_text("{}", encoding="utf-8")
os.environ["NEXA_SLIDE_WORKSPACE"] = str(TMP)  # export_xlsx 가 common 을 읽는다 - 빈 작업 공간이면 된다
import export_xlsx  # noqa: E402
import sheet_import  # noqa: E402

FAILS = []


def check(name, ok, got=None):
    print(("OK   " if ok else "FAIL ") + name + ("" if ok else f" → {got}"))
    if not ok:
        FAILS.append(name)


def doc_of(*tabs, **top):
    return {"kind": "sheet", "title": "충실도", "slides": [], "sheets": [{"id": f"t{i + 1:02d}", "name": f"S{i + 1}", "cells": {}, **t} for i, t in enumerate(tabs)], **top}


def export(doc, name):
    out = TMP / name
    export_xlsx.export(copy.deepcopy(doc), out)
    with zipfile.ZipFile(out) as z:
        parts = {n: z.read(n).decode("utf-8", "replace") for n in z.namelist() if n.endswith((".xml", ".rels"))}
    return out, parts


def roundtrip(doc, name):
    """(가져온 탭들, 경고, 내보낸 XML 파트) - import_xlsx 만(Excel 을 띄우는 그림 분기 없음)"""
    out, parts = export(doc, name)
    tabs, warnings, _ = sheet_import.import_xlsx(out)
    return tabs, warnings, parts


def patch(src, name, edits=None, add=None):
    """xlsx 의 파트 글을 고친 사본 - edits {파트: 글 → 글} · add {파트: 글}(새 파트 · [Content_Types] 는 부르는 쪽이 edits 로)"""
    dst = TMP / name
    with zipfile.ZipFile(src) as zin, zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as zout:
        for info in zin.infolist():
            data = zin.read(info.filename)
            if edits and info.filename in edits:
                data = edits[info.filename](data.decode("utf-8")).encode("utf-8")
            zout.writestr(info.filename, data)
        for n, t in (add or {}).items():
            zout.writestr(n, t.encode("utf-8"))
    return dst


def cell(tab, ref):
    c = tab["cells"].get(ref)
    return c if isinstance(c, dict) else {"v": c}


# ---------------------------------------------------------------- 1. 칸 링크
def links_check():
    doc = doc_of({"cells": {
        "A1": {"v": "홈", "link": "https://example.com/a"}, "A2": {"v": 5, "link": "#'S2'!B2", "linkTip": "둘째 탭으로"},
        "A3": {"f": "=1+1", "link": "mailto:x@y.z"}, "A4": {"v": "빨강", "link": "https://a.b", "color": "#FF0000"},
        "A5": {"v": "이 탭", "link": "#C9"}, "A6": {"v": "값만"}}}, {"cells": {"B2": "여기"}})
    tabs, _, parts = roundtrip(doc, "links.xlsx")
    x1 = parts["xl/worksheets/sheet1.xml"]
    check("링크 - <hyperlinks> 에 칸 다섯", x1.count("<hyperlink ") == 5 and 'location="\'S2\'!B2"' in x1 and 'tooltip="둘째 탭으로"' in x1, re.findall(r"<hyperlink [^>]*>", x1))
    check("링크 - 바깥 주소는 rels(External)", "https://example.com/a" in parts["xl/worksheets/_rels/sheet1.xml.rels"] and "mailto:x@y.z" in parts["xl/worksheets/_rels/sheet1.xml.rels"], parts.get("xl/worksheets/_rels/sheet1.xml.rels"))
    a, e = tabs[0], doc["sheets"][0]["cells"]
    got = {k: {kk: vv for kk, vv in cell(a, k).items() if kk in ("v", "f", "link", "linkTip", "color", "u")} for k in e}
    want = {k: {kk: vv for kk, vv in (c if isinstance(c, dict) else {"v": c}).items() if kk in ("v", "f", "link", "linkTip", "color", "u")} for k, c in e.items()}
    want["A3"]["v"] = 2
    check("링크 - 왕복(값 · 수식 · 주소 · 풍선말 · 직접 준 색은 남고 기본 파랑 밑줄은 떼어짐)", got == want, (got, want))
    # 엑셀이 쓴 꼴 - 범위에 건 링크 · 위치만 있는 링크 · 주소#위치 · 하이퍼링크 스타일(테마 링크 색 theme=10 + 밑줄)
    src, _ = export(doc_of({"cells": {"B1": "가", "B2": "나", "C1": "다"}}), "links-x0.xlsx")
    rel = '<Relationship Id="rIdL1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink" Target="https://ex.com/doc.html" TargetMode="External"/>'
    sty = lambda t: t.replace("</fonts>", '<font><u/><sz val="11"/><color theme="10"/><name val="Calibri"/></font></fonts>').replace('<fonts count="1">', '<fonts count="2">').replace(  # noqa: E731
        "</cellXfs>", '<xf numFmtId="0" fontId="1" fillId="0" borderId="0" applyFont="1"/></cellXfs>').replace('<cellXfs count="1">', '<cellXfs count="2">')
    sheet = lambda t: t.replace('<c r="C1" t="s">', '<c r="C1" s="1" t="s">').replace("</sheetData>", '</sheetData><hyperlinks><hyperlink ref="B1:B2" r:id="rIdL1" location="part2"/>'  # noqa: E731
                                                                                     '<hyperlink ref="C1" location="S1!A1" display="다" tooltip="처음"/></hyperlinks>')
    rels = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">' + rel + "</Relationships>"
    xs = patch(src, "links-x.xlsx", {"xl/styles.xml": sty, "xl/worksheets/sheet1.xml": sheet}, {"xl/worksheets/_rels/sheet1.xml.rels": rels})
    t = sheet_import.import_xlsx(xs)[0][0]
    check("링크 - 엑셀 꼴(범위 링크는 칸마다 · 주소#위치 · 위치만 · 링크 스타일 색 떼기)",
          cell(t, "B1").get("link") == "https://ex.com/doc.html#part2" and cell(t, "B2").get("link") == "https://ex.com/doc.html#part2"
          and cell(t, "C1") == {"v": "다", "link": "#S1!A1", "linkTip": "처음"}, {k: t["cells"].get(k) for k in ("B1", "B2", "C1")})


# ---------------------------------------------------------------- 2. 정렬 확장
ALIGN_KEYS = ("v", "align", "valign", "indent", "rot", "vert", "shrink", "wrap")


def align_check():
    cells = {"A1": {"v": "들여", "indent": 2}, "A2": {"v": "오른", "align": "right", "indent": 1},  # 글 칸의 왼쪽 + 들여쓰기 = 들여쓰기만(일반 정렬과 같다 - 파일에는 왼쪽으로 적힌다)
             "A3": {"v": "위로", "rot": 45},
             "A4": {"v": "아래로", "rot": -30}, "A5": {"v": "세로", "vert": True}, "A6": {"v": "줄여서 맞춤 긴 글", "shrink": True},
             "A7": {"v": "*", "align": "fill"}, "A8": {"v": "양쪽 맞춤 글", "align": "justify", "valign": "justify"}, "A9": {"v": "균등", "align": "distributed", "valign": "distributed"},
             "A10": {"v": "끝까지 위", "rot": 90}, "A11": {"v": "끝까지 아래", "rot": -90}}
    tabs, _, parts = roundtrip(doc_of({"cells": cells}), "align.xlsx")
    st = parts["xl/styles.xml"]
    check("정렬 - 파일 형식(indent · textRotation 45/120/255/90/180 · shrinkToFit · fill · justify · distributed)",
          all(s in st for s in ('indent="2"', 'textRotation="45"', 'textRotation="120"', 'textRotation="255"', 'textRotation="90"', 'textRotation="180"', 'shrinkToFit="1"',
                                'horizontal="fill"', 'horizontal="justify"', 'horizontal="distributed"', 'vertical="justify"', 'vertical="distributed"')), re.findall(r"<alignment[^>]*>", st))
    got = {k: {kk: vv for kk, vv in cell(tabs[0], k).items() if kk in ALIGN_KEYS} for k in cells}
    check("정렬 - 왕복", got == cells, {k: (got[k], cells[k]) for k in cells if got[k] != cells[k]})
    src, _ = export(doc_of({"cells": {"B1": "가"}}), "align-x0.xlsx")
    sty = lambda t: t.replace("</cellXfs>", '<xf numFmtId="0" fontId="0" fillId="0" borderId="0" applyAlignment="1"><alignment horizontal="centerContinuous" textRotation="135" indent="3" shrinkToFit="true"/></xf></cellXfs>').replace(  # noqa: E731
        '<cellXfs count="1">', '<cellXfs count="2">')
    xs = patch(src, "align-x.xlsx", {"xl/styles.xml": sty, "xl/worksheets/sheet1.xml": lambda t: t.replace('<c r="B1" t="s">', '<c r="B1" s="1" t="s">')})
    b1 = cell(sheet_import.import_xlsx(xs)[0][0], "B1")
    check("정렬 - 엑셀 꼴(textRotation 135 = 아래로 45 · indent · shrinkToFit=true · 선택 영역의 가운데 = 가운데)", b1 == {"v": "가", "align": "center", "rot": -45, "indent": 3, "shrink": True}, b1)


# ---------------------------------------------------------------- 3. 탭 색 · 숨김 · 머리글 · 확대
def tabs_check():
    doc = doc_of({"hidden": True, "tabColor": "#FF0000", "cells": {"A1": 1}}, {"tabColor": "#00B050", "headers": False, "zoom": 85, "cells": {"A1": 2}},
                 {"hidden": "very", "zoom": 150, "cells": {"A1": 3}})
    tabs, _, parts = roundtrip(doc, "tabs.xlsx")
    keys = ("name", "hidden", "tabColor", "headers", "zoom")
    got = [{k: t.get(k) for k in keys if k in t} for t in tabs]
    want = [{k: t.get(k) for k in keys if k in t} for t in doc["sheets"]]
    check("탭 - 색 · 숨김(첫 탭도) · veryHidden · 머리글 · 확대 왕복", got == want, (got, want))
    wb = parts["xl/workbook.xml"]
    check("탭 - 첫 탭이 숨김이면 보이는 첫 탭이 활성(activeTab=1)", 'activeTab="1"' in wb and 'state="hidden"' in wb and 'state="veryHidden"' in wb, re.findall(r"<(?:workbookView|sheet) [^>]*>", wb))
    # 탭마다 배율(sheet.js tabZoom · zoomPut - 100% 는 필드 없음) - 끝값 10 · 400 · 필드 없음 · 100 을 적어 둔 옛 문서 = 서로 다른 탭이 각자 왕복
    zdoc = doc_of({"zoom": 10, "cells": {"A1": 1}}, {"zoom": 400, "cells": {"A1": 2}}, {"cells": {"A1": 3}}, {"zoom": 100, "cells": {"A1": 4}}, {"zoom": 75, "cells": {"A1": 5}})
    ztabs, _, zparts = roundtrip(zdoc, "tabs-zoom.xlsx")
    check("탭 배율 - 탭마다 왕복(10 · 400 · 없음 · 100 → 없음 · 75)", [t.get("zoom") for t in ztabs] == [10, 400, None, None, 75], [t.get("zoom") for t in ztabs])
    check("탭 배율 - 100% 탭은 zoomScale 을 쓰지 않는다 · 다른 탭은 제 값", ["zoomScale" in zparts[f"xl/worksheets/sheet{i}.xml"] for i in range(1, 6)] == [True, True, False, False, True]
          and 'zoomScale="75"' in zparts["xl/worksheets/sheet5.xml"], [re.findall(r'zoomScale="\d+"', zparts[f"xl/worksheets/sheet{i}.xml"]) for i in range(1, 6)])
    plain, _ = export(doc_of({"cells": {"A1": 1}}, {"hidden": True, "cells": {}}), "tabs-plain.xlsx")
    with zipfile.ZipFile(plain) as z:
        check("탭 - 두째 탭만 숨김이면 활성 그대로(activeTab 없음)", "activeTab" not in z.read("xl/workbook.xml").decode("utf-8"), "")


# ---------------------------------------------------------------- 4. 무늬 · 그라데이션 · 대각선 · 이중선 · 첨자 · 이중 밑줄 · indexed 색
LOOK_KEYS = ("v", "fill", "pat", "grad", "diag", "bd", "va", "u", "color")


def look_check():
    cells = {"A1": {"v": 1, "pat": {"t": "darkGrid", "fg": "#FF0000", "bg": "#FFFF00"}}, "A2": {"v": 2, "pat": {"t": "gray125", "fg": "#000000"}},
             "A3": {"v": 3, "grad": {"deg": 90, "stops": [[0, "#FFFFFF"], [1, "#4472C4"]]}}, "A4": {"v": 4, "grad": {"stops": [[0, "#FF0000"], [0.5, "#00FF00"], [1, "#0000FF"]]}},
             "A5": {"v": 5, "grad": {"path": {"l": 0.5, "r": 0.5, "t": 0.5, "b": 0.5}, "stops": [[0, "#FFFFFF"], [1, "#000000"]]}},
             "A6": {"v": 6, "diag": {"up": True, "c": "#FF0000"}}, "A7": {"v": 7, "diag": {"up": True, "down": True, "c": "#0000FF", "w": 1.5}},
             "A8": {"v": 8, "bd": {"b": {"c": "#000000", "w": 2.25, "dbl": True}}}, "A9": {"v": "x2", "va": "super"}, "A10": {"v": "H2O", "va": "sub"},
             "A11": {"v": "이중", "u": "double"}, "A12": {"v": "회계", "u": "singleAccounting"}, "A13": {"v": "한 줄", "u": True},
             "A14": {"v": 14, "grad": {"deg": 45, "stops": [[0, "#FFFFFF"], [1, "#4472C4"]]}}}
    tabs, _, parts = roundtrip(doc_of({"cells": cells}), "look.xlsx")
    st = parts["xl/styles.xml"]
    check("모양 - 파일 형식(무늬 · gradientFill · diagonalUp/Down · double · vertAlign · 이중 밑줄)",
          all(s in st for s in ('patternType="darkGrid"', 'patternType="gray125"', '<gradientFill degree="90">', '<gradientFill type="path" left="0.5"', 'diagonalUp="1"', 'diagonalDown="1"',
                                'style="double"', '<vertAlign val="superscript"/>', '<u val="double"/>', '<u val="singleAccounting"/>')) and "01FE0" not in st, "")
    got = {k: {kk: vv for kk, vv in cell(tabs[0], k).items() if kk in LOOK_KEYS} for k in cells}
    check("모양 - 왕복", got == cells, {k: (got[k], cells[k]) for k in cells if got[k] != cells[k]})
    src, _ = export(doc_of({"cells": {"B1": "가", "B2": "나"}}), "look-x0.xlsx")
    sty = lambda t: t.replace("</fills>", '<fill><patternFill patternType="solid"><fgColor indexed="22"/><bgColor indexed="64"/></patternFill></fill></fills>').replace(  # noqa: E731
        '<fills count="2">', '<fills count="3">').replace("</fonts>", '<font><sz val="11"/><color indexed="53"/><name val="Calibri"/></font><font><sz val="11"/><color indexed="12"/><name val="Calibri"/></font></fonts>').replace(
        '<fonts count="1">', '<fonts count="3">').replace("</cellXfs>", '<xf numFmtId="0" fontId="1" fillId="2" borderId="0" applyFill="1" applyFont="1"/><xf numFmtId="0" fontId="2" fillId="0" borderId="0" applyFont="1"/></cellXfs>').replace(
        '<cellXfs count="1">', '<cellXfs count="3">').replace("</styleSheet>", '<colors><indexedColors>' + '<rgbColor rgb="FF000000"/>' * 12 + '<rgbColor rgb="FF123456"/></indexedColors></colors></styleSheet>')
    xs = patch(src, "look-x.xlsx", {"xl/styles.xml": sty, "xl/worksheets/sheet1.xml": lambda t: t.replace('<c r="B1" t="s">', '<c r="B1" s="1" t="s">').replace('<c r="B2" t="s">', '<c r="B2" s="2" t="s">')})
    t = sheet_import.import_xlsx(xs)[0][0]
    check("모양 - indexed 색(기본 표 22 · 53 · 통합 문서가 바꾼 12)", cell(t, "B1").get("fill") == "#C0C0C0" and cell(t, "B1").get("color") == "#FF6600" and cell(t, "B2").get("color") == "#123456",
          (t["cells"].get("B1"), t["cells"].get("B2")))


# ---------------------------------------------------------------- 5. 데이터 유효성 전 종류
def dv_check():
    dvs = [{"range": "A1:A5", "list": ["가", "나"]}, {"range": "B1:B5", "source": "$H$1:$H$3"},  # 예전 꼴 - 출력이 바뀌지 않아야 한다
           {"range": "C1:C5", "type": "whole", "v1": 1, "v2": 10, "prompt": {"title": "정수", "text": "1~10"}, "error": {"title": "틀림", "text": "1에서 10까지", "style": "warning"}},
           {"range": "D1:D5", "type": "decimal", "op": "gt", "v1": 0.5, "blank": False},
           {"range": "E1:E5", "type": "date", "op": "ge", "v1": 46023, "error": {"style": "information"}},
           {"range": "F1:F5", "type": "time", "op": "notBetween", "v1": 0.25, "v2": 0.75, "noError": True},
           {"range": "G1:G5", "type": "textLength", "op": "le", "v1": "$H$1"},
           {"range": "I1:I5", "type": "custom", "v1": "ISNUMBER(I1)", "prompt": {"text": "숫자만"}, "noPrompt": True},
           {"range": "J1:J5", "type": "any", "prompt": {"title": "안내", "text": "아무 값"}},
           {"range": "K1:K5", "list": ["a", "b"], "noDrop": True}]
    tabs, _, parts = roundtrip(doc_of({"validations": dvs, "cells": {"H1": 5}}), "dv.xlsx")
    got = tabs[0].get("validations")
    check("유효성 - 전 종류 왕복(조건 · 값 · 빈 칸 · 드롭다운 · 입력/오류 메시지 · 스타일)", got == dvs, [(a, b) for a, b in zip(got or [], dvs) if a != b] or got)
    x1 = parts["xl/worksheets/sheet1.xml"]
    check("유효성 - 파일 형식(whole between · decimal greaterThan · errorStyle · custom 수식 · showDropDown)",
          all(s in x1 for s in ('type="whole"', 'operator="greaterThan"', 'errorStyle="warning"', 'errorStyle="information"', "<formula1>ISNUMBER(I1)</formula1>", 'showDropDown="1"', 'type="textLength"')), re.findall(r"<dataValidation [^>]*>", x1))


# ---------------------------------------------------------------- 6. 페이지 설정
def print_check():
    full = {"landscape": True, "paper": 9, "scale": 85, "margins": {"l": 0.5, "r": 0.5, "t": 1, "h": 0.2}, "area": "A1:F30", "titleRows": "1:2", "titleCols": "A:B",
            "breaks": {"rows": [20, 40], "cols": [6]}, "header": "&C&A", "footer": "&C&P / &N", "gridlines": True, "headings": True, "centerH": True, "centerV": True}
    fit = {"fitWidth": 1, "fitHeight": 2}
    old = {"landscape": True, "fitWidth": 1}  # 예전 꼴 - 그대로 돌아와야 한다
    doc = doc_of({"print": full, "cells": {"A1": 1}}, {"print": fit, "cells": {"A1": 2}}, {"print": old, "cells": {"A1": 3}}, {"cells": {"A1": 4}})
    out, parts = export(doc, "print.xlsx")
    d2, _ = sheet_import.to_doc("pr", "인쇄", out)  # 인쇄 영역 · 제목은 이름 정의 - to_doc(asset_root 없음 = 그림 분기 없음)
    got = [t.get("print") for t in d2["sheets"]]
    check("페이지 설정 - 왕복(용지 · 배율 · 여백 · 영역 · 제목 행/열 · 쪽 나누기 · 머리글/바닥글 · 눈금선/머리글 인쇄 · 가운데 · 맞춤 · 예전 꼴)", got == [full, fit, old, None], got)
    wb, x1 = parts["xl/workbook.xml"], parts["xl/worksheets/sheet1.xml"]
    check("페이지 설정 - 파일 형식(_xlnm.Print_Area · Print_Titles · rowBreaks · printOptions)",
          "_xlnm.Print_Area" in wb and "_xlnm.Print_Titles" in wb and '<rowBreaks count="2"' in x1 and 'gridLines="1"' in x1 and 'paperSize="9"' in x1, re.findall(r"<definedName[^>]*>[^<]*", wb))
    check("페이지 설정 - 이름 정의(_xlnm.)는 문서 names 에 새지 않는다", not d2.get("names") and not any(t.get("names") for t in d2["sheets"]), d2.get("names"))


# ---------------------------------------------------------------- 7. 시트 보호 · 잠금 칸
def protect_check():
    p1 = {"allow": ["selectLockedCells", "selectUnlockedCells"]}
    p2 = {"allow": ["selectUnlockedCells", "formatCells", "insertRows", "sort", "autoFilter", "objects"]}
    p3 = {"allow": ["selectLockedCells", "selectUnlockedCells"], "pw": {"legacy": "CC1A"}}
    p4 = {"allow": ["selectLockedCells", "selectUnlockedCells"], "pw": {"alg": "SHA-512", "hash": "aGFzaA==", "salt": "c2FsdA==", "spin": 100000}}
    cells = {"A1": {"v": 1, "unlock": True}, "A2": {"f": "=A1*2", "hideF": True}, "A3": 3}
    doc = doc_of({"protect": p1, "cells": cells}, {"protect": p2, "cells": {"A1": 1}}, {"protect": p3, "cells": {"A1": 1}}, {"protect": p4, "cells": {"A1": 1}}, {"cells": {"A1": 1}})
    tabs, _, parts = roundtrip(doc, "protect.xlsx")
    got = [t.get("protect") for t in tabs]
    check("보호 - 왕복(허용 목록 · 옛 해시 · 새 해시 보존 · 보호 없음)", got == [p1, p2, p3, p4, None], got)
    a = tabs[0]["cells"]
    check("보호 - 칸 잠금 풀림 · 수식 숨김", a["A1"].get("unlock") is True and a["A2"].get("hideF") is True and not isinstance(a["A3"], dict), a)
    x4 = parts["xl/worksheets/sheet4.xml"]
    check("보호 - 새 해시는 <sheetProtection> 속성으로", 'algorithmName="SHA-512"' in x4 and 'spinCount="100000"' in x4 and 'sheet="1"' in x4, re.findall(r"<sheetProtection[^>]*>", x4))


# ---------------------------------------------------------------- 8. 행 · 열 그룹(윤곽)
def outline_check():
    o1 = {"rows": {"2": 1, "3": 2, "4": 2, "5": 1}, "cols": {"B": 1, "C": 1}, "closedRows": ["6"], "closedCols": ["D"]}
    o2 = {"rows": {"3": 1}, "above": True, "left": True}
    doc = doc_of({"outline": o1, "rows": {"3": 40}, "hiddenRows": ["2", "3", "4", "5"], "hiddenCols": ["B", "C"], "cols": {"C": 120}, "cells": {"A1": 1}}, {"outline": o2, "cells": {"A1": 1}})
    tabs, _, parts = roundtrip(doc, "outline.xlsx")
    got = [t.get("outline") for t in tabs]
    check("그룹 - 왕복(행/열 수준 · 접힌 요약 줄 · 요약 위/왼쪽)", got == [o1, o2], got)
    t0 = tabs[0]
    check("그룹 - 숨김은 그대로 · 접힘 표시만 있는 열(D)에 너비가 생기지 않는다", t0.get("hiddenRows") == ["2", "3", "4", "5"] and t0.get("hiddenCols") == ["B", "C"] and "D" not in (t0.get("cols") or {}),
          (t0.get("hiddenRows"), t0.get("hiddenCols"), t0.get("cols")))
    x1 = parts["xl/worksheets/sheet1.xml"]
    check("그룹 - 파일 형식(outlineLevel · collapsed · outlineLevelRow)", 'outlineLevel="2"' in x1 and 'collapsed="1"' in x1 and 'outlineLevelRow="2"' in x1, re.findall(r"<(?:row|col|sheetFormatPr) [^>]*>", x1)[:12])


# ---------------------------------------------------------------- 9. 가져오기 경고 - 지금 조용히 사라지던 것마다 한 줄
def warn_check():
    doc = doc_of({"conds": [{"range": "A1:A5", "type": "scale", "colors": ["#FFFFFF", "#FF0000"]}], "tables": [{"name": "표1", "ref": "C1:D3", "cols": ["가", "나"], "totals": True}],
                  "cells": {"A1": 1, "C1": "가", "D1": "나", "C2": 1, "D2": 2}})
    src, parts = export(doc, "warn-0.xlsx")
    tbl = next(n for n in parts if n.startswith("xl/tables/"))
    x14 = ('<extLst><ext uri="{05C60535-1F16-4fd2-B633-F4F36F0B64E0}" xmlns:x14="http://schemas.microsoft.com/office/spreadsheetml/2009/9/main"><x14:sparklineGroups>'
           '<x14:sparklineGroup><x14:sparklines><x14:sparkline><xm:f xmlns:xm="http://schemas.microsoft.com/office/excel/2006/main">S1!A1:A5</xm:f><xm:sqref xmlns:xm="http://schemas.microsoft.com/office/excel/2006/main">B1</xm:sqref></x14:sparkline>'
           '</x14:sparklines></x14:sparklineGroup></x14:sparklineGroups></ext></extLst>')

    def sheet(t):
        t = t.replace('<cfRule type="colorScale" priority="1">', '<cfRule type="colorScale" priority="1" stopIfTrue="1">')
        t = re.sub(r"(<colorScale>.*?)(<color [^>]*/>)(<color [^>]*/>)(</colorScale>)", lambda m: m.group(1).replace('<cfvo type="max"/>', '<cfvo type="percentile" val="50"/><cfvo type="max"/>') + m.group(2) + '<color rgb="FFFFFF00"/>' + m.group(3) + m.group(4), t, flags=re.S)
        t = re.sub(r"<sheetView ([^>]*)/>", r'<sheetView \1><pane xSplit="2000" ySplit="1500" topLeftCell="C5"/></sheetView>', t)
        t = t.replace("</worksheet>", "<customSheetViews><customSheetView guid=\"{00000000-0000-0000-0000-000000000001}\"/></customSheetViews>" + x14 + "</worksheet>") if "<extLst>" not in t else t
        return t
    add = {"xl/pivotTables/pivotTable1.xml": "<pivotTableDefinition/>", "xl/slicers/slicer1.xml": "<slicers/>", "xl/timelines/timeline1.xml": "<timelines/>", "xl/charts/chart1.xml": "<chartSpace/>",
           "xl/connections.xml": "<connections/>", "xl/externalLinks/externalLink1.xml": "<externalLink/>", "customXml/item1.xml": "<DataMashup xmlns=\"http://schemas.microsoft.com/DataMashup\">AAA</DataMashup>"}
    edits = {"xl/worksheets/sheet1.xml": sheet, tbl: lambda t: t.replace('<tableColumn id="2" name="나"/>', '<tableColumn id="2" name="나" totalsRowFunction="sum"/>'),
             "xl/workbook.xml": lambda t: t.replace("</bookViews>", '</bookViews><customWorkbookViews><customWorkbookView name="v" guid="{00000000-0000-0000-0000-000000000002}" windowWidth="1" windowHeight="1" activeSheetId="1"/></customWorkbookViews>')}
    xs = patch(src, "warn.xlsx", edits, add)
    t0, warnings, _ = sheet_import.import_xlsx(xs)
    check("경고 - 3색 색조(가운데 50%) · 색조의 stopIfTrue 는 그대로 옮겨 경고가 없다", t0[0].get("conds") == [{"range": "A1:A5", "type": "scale", "colors": ["#FFFFFF", "#FFFF00", "#FF0000"]}]
          and not any("조건부" in w for w in warnings), (t0[0].get("conds"), warnings))
    want = ["스파크라인 1개", "창 나누기", "사용자 지정 보기 1개", "요약 행 함수 1개(sum)", "피벗 테이블 1개", "슬라이서 1개 · 시간 표시 막대 1개", "차트 1개",
            "데이터 연결 · 파워 쿼리", "외부 통합 문서 링크 1개", "통합 문서 사용자 지정 보기 1개"]
    miss = [w for w in want if not any(w in x for x in warnings)]
    check("경고 - 종류마다 한 줄(스파크라인 · 창 나누기 · 사용자 지정 보기 · 요약 행 함수 · 피벗 · 슬라이서/시간 막대 · 차트 · 데이터 연결/파워 쿼리 · 외부 링크)", not miss, (miss, warnings))
    _, w0, _ = sheet_import.import_xlsx(src)
    check("경고 - 그런 것이 없는 파일은 새 경고 없음", w0 == [], w0)


# ---------------------------------------------------------------- 10. 조건부 서식 전 종류 · 우선순위 · 중지
def cond_check():
    st = lambda c: {"fill": c}  # noqa: E731
    conds = [{"range": "A1:A6", "type": "gt", "value": 25, "style": {"fill": "#FF0000", "i": True, "u": True, "strike": True, "bd": "#00FF00"}, "stop": True},
             {"range": "A1:A6", "type": "notBetween", "value": 15, "value2": 45, "style": {"color": "#0000FF"}},
             {"range": "B1:B6", "type": "text", "op": "begins", "value": "가", "style": st("#FFC7CE")}, {"range": "B1:B6", "type": "text", "op": "notContains", "value": "x", "style": {"b": True}},
             {"range": "B1:B6", "type": "text", "op": "ends", "value": "라", "style": st("#FFC7CE")},
             {"range": "C1:C6", "type": "date", "value": "last7Days", "style": st("#C6EFCE")}, {"range": "C1:C6", "type": "date", "value": "nextMonth", "style": st("#C6EFCE")},
             {"range": "B1:B6", "type": "blank", "style": st("#EEEEEE")}, {"range": "B1:B6", "type": "noblank", "style": st("#DDDDDD")},
             {"range": "B1:B6", "type": "error", "style": st("#CCCCCC")}, {"range": "B1:B6", "type": "noerror", "style": st("#BBBBBB")},
             {"range": "A1:A6", "type": "above", "eq": True, "style": st("#AAAAAA")}, {"range": "A1:A6", "type": "below", "style": st("#999999")},
             {"range": "A1:A6", "type": "top", "value": 20, "pct": True, "style": st("#888888")}, {"range": "B1:B6", "type": "unique", "style": st("#777777")},
             {"range": "A1:B6", "type": "formula", "value": "$A1>25", "style": st("#FFEB9C")},
             {"range": "A1:A6", "type": "scale", "colors": ["#F8696B", "#FFEB84", "#63BE7B"]},
             {"range": "A1:A6", "type": "bar", "bar": {"color": "#5B9BD5", "solid": True, "neg": "#00B050"}}, {"range": "C1:C6", "type": "bar", "bar": {"color": "#638EC6"}},
             {"range": "A1:A6", "type": "icons", "icons": {"set": "3Arrows"}}, {"range": "C1:C6", "type": "icons", "icons": {"set": "5Rating", "rev": True, "only": True, "cut": [10, 30, 50, 70]}},
             {"range": "A1:A6", "type": "icons", "icons": {"set": "3TrafficLights1"}}, {"range": "C1:C6", "type": "icons", "icons": {"set": "4RedToBlack"}}]
    cells = {"A1": 10, "A2": 20, "A3": 30, "A4": 40, "A5": 50, "A6": -10, "B1": "가", "B2": "나", "B3": "가라", "C1": 46000, "C2": 46001}
    tabs, warnings, parts = roundtrip(doc_of({"conds": conds, "cells": cells}), "cond.xlsx")
    got = tabs[0].get("conds") or []
    check("조건부 서식 - 전 종류 왕복(차례 = 우선순위 · 중지 · 기울임/밑줄/취소선/테두리 · 3색 · 막대 단색/음수 · 아이콘 거꾸로/아이콘만/기준)", got == conds,
          [(a, b) for a, b in zip(got, conds) if a != b] or (len(got), len(conds)))
    check("조건부 서식 - 가져오기 경고 없음", not [w for w in warnings if "조건부" in w], warnings)
    x1 = parts["xl/worksheets/sheet1.xml"]
    pr = [int(p) for p in re.findall(r'<cfRule [^>]*priority="(\d+)"', x1)]
    check("조건부 서식 - 파일 형식(priority 1.. · stopIfTrue · timePeriod · expression · iconSet · x14 dataBar)",
          sorted(pr) == list(range(1, len(conds) + 1)) and 'stopIfTrue="1"' in x1 and 'timePeriod="last7Days"' in x1 and 'type="expression"' in x1 and 'iconSet="5Rating"' in x1 and "x14:dataBar" in x1, pr)
    # 엑셀이 쓴 꼴 - 파일 안 차례와 우선순위가 다르면 우선순위 차례로
    two = [{"range": "A1:A6", "type": "gt", "value": 25, "style": st("#FF0000")}, {"range": "A1:A6", "type": "lt", "value": 15, "style": st("#00FF00")}]
    src, _ = export(doc_of({"conds": two, "cells": cells}), "cond-x0.xlsx")
    sw = lambda t: t.replace('priority="1"', 'priority="X"').replace('priority="2"', 'priority="1"').replace('priority="X"', 'priority="2"')  # noqa: E731
    got2 = sheet_import.import_xlsx(patch(src, "cond-x.xlsx", {"xl/worksheets/sheet1.xml": sw}))[0][0].get("conds")
    check("조건부 서식 - 엑셀 꼴(우선순위가 파일 차례와 다름 → 우선순위 차례로)", got2 == two[::-1], got2)


# ---------------------------------------------------------------- 11. 문서 → export → import = 완전히 같은 문서(키 단위 - 없던 값이 생기거나 있던 값이 빠지면 잡는다)
EXACT = {
    "숨긴 행 · 열 + 그룹 접기(사용자 높이 · 너비 유지 · 기본 높이는 적지 않음)": {
        "cells": {"A1": 1, "A2": 2, "A6": "요약"}, "rows": {"4": 40}, "cols": {"C": 120}, "hiddenRows": ["2", "3", "4", "5"], "hiddenCols": ["C", "D"],
        "outline": {"rows": {"2": 1, "3": 1, "4": 1, "5": 1}, "closedRows": ["6"]}},
    "링크 · 들여쓰기 칸(일반 정렬이 왼쪽으로 바뀌지 않음)": {"cells": {"B2": {"v": "홈", "link": "https://example.com"}, "B3": {"v": "들여", "indent": 2}, "B4": {"v": 5, "align": "left", "indent": 1}}},
    "그라데이션 · 대각선(기본값 deg 0 · w 1 은 적지 않는 꼴)": {"cells": {"C1": {"v": 1, "grad": {"stops": [[0, "#FFFFFF"], [1, "#000000"]]}}, "C2": {"v": 2, "diag": {"up": True, "c": "#FF0000"}}}},
    "조건부 서식 · 유효성 · 페이지 설정 · 보호": {"cells": {"A1": 1, "A2": 2}, "conds": [{"range": "A1:A2", "type": "formula", "value": "$A1>1", "style": {"fill": "#FFC7CE"}, "stop": True}],
                                       "validations": [{"range": "B1:B5", "list": ["가", "나"]}], "protect": {"allow": ["selectLockedCells", "selectUnlockedCells"]}},
    "탭 색 · 확대 · 틀 고정 · 병합": {"cells": {"A1": "머리", "B2": 3}, "tabColor": "#00B050", "zoom": 85, "freeze": "A2", "merges": ["C1:D2"]},
}


def exact_check():
    for name, t in EXACT.items():
        out, _ = export(doc_of(t), "exact.xlsx")
        d2, _ = sheet_import.to_doc("ex", "정확", out)  # asset_root 없음 = 그림 분기 없음
        got = {k: v for k, v in d2["sheets"][0].items() if k not in ("id", "name", "size")}
        check(f"왕복 정확 - {name}", got == t, {k: (got.get(k), t.get(k)) for k in set(got) | set(t) if got.get(k) != t.get(k)})


# ---------------------------------------------------------------- 12. 표 - 편집기에서 만든 표(머리글 필터 = 탭 필터 · 머리글을 고친 표 · 요약 행 SUBTOTAL · 스타일)
def table_check():
    cells = {"A1": "이름", "B1": "새 금액", "A2": "가", "B2": 10, "A3": "나", "B3": 20, "A4": "요약", "B4": {"f": "=SUBTOTAL(109,표1[금액])"}}
    tb = {"name": "표1", "ref": "A1:B4", "cols": ["이름", "금액"], "totals": True, "style": "TableStyleLight9"}
    tabs, _, parts = roundtrip(doc_of({"cells": cells, "tables": [tb], "filter": {"ref": "A1:B4"}}), "table.xlsx")
    tx = next(v for k, v in parts.items() if k.startswith("xl/tables/"))
    x1 = parts["xl/worksheets/sheet1.xml"]
    check("표 - 머리글 칸 글로 열 이름(새 금액) · 탭 필터가 표 범위면 시트 autoFilter 를 쓰지 않는다 · 스타일 이름",
          'name="새 금액"' in tx and "<autoFilter" not in x1 and 'TableStyleLight9' in tx, (re.findall(r"<tableColumn [^>]*>", tx), "<autoFilter" in x1))
    t = tabs[0].get("tables") or [{}]
    check("표 - 왕복(이름 · 범위 · 열 · 요약 · 스타일)", t[0] == {**tb, "cols": ["이름", "새 금액"]}, t)
    # 엑셀이 여는 꼴(실측 b10j · b10k): 요약 칸에 글/수식이 있으면 표 열에 totalsRowLabel · totalsRowFunction(SUBTOTAL 109 = sum …) · 그 밖은 custom + totalsRowFormula
    cols = re.findall(r"<tableColumn [^>]*?(?:/>|>.*?</tableColumn>)", tx)
    check("표 - 요약 행 열 속성(이름 열 totalsRowLabel · 금액 열 totalsRowFunction sum) · 구조적 참조도 새 열 이름",
          len(cols) == 2 and 'totalsRowLabel="요약"' in cols[0] and 'totalsRowFunction="sum"' in cols[1] and "<f>SUBTOTAL(109,표1[새 금액])</f>" in x1, (cols, re.findall(r"<f>[^<]*</f>", x1)))
    cu = {**cells, "B4": {"f": "=SUBTOTAL(109,표1[금액])*2"}, "C1": {"f": "=SUM(표1[금액])"}}
    tabs2, w2, p2 = roundtrip(doc_of({"cells": cu, "tables": [tb]}), "table-custom.xlsx")
    tx2 = next(v for k, v in p2.items() if k.startswith("xl/tables/"))
    check("표 - 요약 칸이 다른 수식이면 custom + totalsRowFormula · 가져올 때 경고 없음 · 칸 수식은 새 열 이름",
          'totalsRowFunction="custom"><totalsRowFormula>SUBTOTAL(109,표1[새 금액])*2</totalsRowFormula>' in tx2 and not [w for w in w2 if "요약" in w]
          and cell(tabs2[0], "B4").get("f") == "=SUBTOTAL(109,표1[새 금액])*2" and cell(tabs2[0], "C1").get("f") == "=SUM(표1[새 금액])", (tx2[150:700], w2))
    bad = {**tb, "name": "Tbl1"}
    tabs3, _, p3 = roundtrip(doc_of({"cells": {**cells, "B4": {"f": "=SUBTOTAL(109,Tbl1[금액])"}}, "tables": [bad]}), "table-badname.xlsx")
    tx3 = next(v for k, v in p3.items() if k.startswith("xl/tables/"))
    check("표 - 칸 주소 꼴 이름(Tbl1)은 _Tbl1 로 내보내고 수식도 같이(엑셀이 깨진 파일로 보던 것)",
          'displayName="_Tbl1"' in tx3 and "<f>SUBTOTAL(109,_Tbl1[새 금액])</f>" in p3["xl/worksheets/sheet1.xml"] and (tabs3[0].get("tables") or [{}])[0].get("name") == "_Tbl1", tx3[100:300])
    check("표 이름 판정 - 칸 주소 · R1C1 꼴 · 빈칸 · 숫자 시작은 안 됨", [export_xlsx.table_name_ok(n) for n in ["표1", "Sales_2026", "Tbl1", "A1", "XFD1048576", "XFE1", "R1C1", "R", "c", "표 1", "1표"]],
          [True, True, False, False, False, True, False, False, False, False, False])
    plain, _ = export(doc_of({"cells": cells, "filter": {"ref": "A1:B4"}}), "table-flt.xlsx")
    with zipfile.ZipFile(plain) as z:
        check("표 - 표가 없으면 탭 필터는 그대로", "<autoFilter" in z.read("xl/worksheets/sheet1.xml").decode("utf-8"), "")


# ---------------------------------------------------------------- 13. 차트 - 시트 차트 개체 → 엑셀 네이티브 차트(계열 = 시트 범위 참조) → 가져오기 = 같은 개체
CHART_CELLS = {"A1": "분기", "B1": "매출", "C1": "이익", "A2": "1Q", "B2": 100, "C2": 10, "A3": "2Q", "B3": 150, "C3": 25, "A4": "3Q", "B4": 120, "C4": {"v": 0.3, "fmt": "0%"}}
CHARTS = {
    "세로 막대 · 제목 · 값 표시 · 계열 색 · 숫자 형식 · 축 제목": {"type": "chart", "id": "chart1", "chart": "column", "range": "A1:C4", "title": "분기 실적", "labels": True,
                                                  "colors": [None, "#112233"], "numFmt": "#,##0", "axisTitle": "억 원", "catTitle": "분기", "at": "E2", "dx": 8, "dy": 4, "w": 480, "h": 288},
    "누적 가로 · 계열 = 행 · 범례 오른쪽 · 눈금선 끔": {"type": "chart", "id": "chart1", "chart": "stackedBar", "range": "A1:C4", "byRow": True, "legend": "right", "grid": False, "at": "E2", "dx": 0, "dy": 0, "w": 400, "h": 240},
    "100% 세로 · 꺾은선 · 영역": {"type": "chart", "id": "chart1", "chart": "stackedColumn100", "range": "A1:C4", "at": "F3", "dx": 0, "dy": 0, "w": 320, "h": 200},
    "콤보 · 보조 축(선 = 마지막 계열) · 보조 형식 · 보조 제목": {"type": "chart", "id": "chart1", "chart": "combo", "range": "A1:C4", "secondaryAxis": True, "numFmt2": "0%", "axisTitle2": "이익률",
                                                 "at": "E2", "dx": 0, "dy": 0, "w": 480, "h": 288},
    "원형 · 값 표시(백분율) · 한 계열 범위": {"type": "chart", "id": "chart1", "chart": "pie", "range": "A1:B4", "labels": True, "at": "E2", "dx": 0, "dy": 0, "w": 300, "h": 300},
    "도넛 · 글자 크기": {"type": "chart", "id": "chart1", "chart": "doughnut", "range": "A1:B4", "size": 16, "at": "E2", "dx": 0, "dy": 0, "w": 300, "h": 300},
    "꺾은선": {"type": "chart", "id": "chart1", "chart": "line", "range": "A1:C4", "at": "E2", "dx": 0, "dy": 0, "w": 480, "h": 288},
    "영역": {"type": "chart", "id": "chart1", "chart": "area", "range": "A1:C4", "at": "E2", "dx": 0, "dy": 0, "w": 480, "h": 288},
}


def chart_check():
    for name, ch in CHARTS.items():
        tabs, warnings, parts = roundtrip(doc_of({"cells": CHART_CELLS, "drawings": [ch]}), "chart.xlsx")
        got = (tabs[0].get("drawings") or [None])[0]
        check(f"차트 왕복 - {name}", got == ch and not [w for w in warnings if "차트" in w],
              ({k: (got.get(k), ch.get(k)) for k in set(got or {}) | set(ch) if (got or {}).get(k) != ch.get(k)} if got else got, warnings))
    _, _, parts = roundtrip(doc_of({"cells": CHART_CELLS, "drawings": [CHARTS["세로 막대 · 제목 · 값 표시 · 계열 색 · 숫자 형식 · 축 제목"]]}), "chart-x.xlsx")
    cx = parts.get("xl/charts/chart1.xml", "")
    check("차트 - 파일 형식(barDir col · 계열 = 시트 범위 참조 · 이름 칸 참조 · 제목 · 숫자 형식 · 엑셀 기본 색)",
          all(s in cx for s in ('<c:barDir val="col"/>', "<c:f>'S1'!$B$2:$B$4</c:f>", "<c:f>'S1'!$A$2:$A$4</c:f>", "<c:f>'S1'!$C$1</c:f>", "분기 실적", 'formatCode="#,##0"', "4472C4", "112233")), cx[:300])
    # 다른 탭 범위 · 숨긴 행(엑셀이 뺀다 - plotVisOnly) · 범위 없는 차트(값만)는 내보내지 않는다
    t2 = {"type": "chart", "id": "chart1", "chart": "column", "range": "'S1'!A1:C4", "at": "A1", "dx": 0, "dy": 0, "w": 480, "h": 288}
    tabs, _, parts = roundtrip(doc_of({"cells": CHART_CELLS, "hiddenRows": ["3"]}, {"name": "요약 탭", "drawings": [t2, {"type": "chart", "id": "chart2", "chart": "pie", "categories": ["가"], "series": [{"name": "s", "values": [1]}], "at": "H1"}]}), "chart-tab.xlsx")
    got = (tabs[1].get("drawings") or [None])
    check("차트 - 다른 탭 범위('탭!범위') 왕복 · 값만인 차트는 내보내지 않음", got == [t2] and 'plotVisOnly val="1"' in "".join(v for k, v in parts.items() if k.startswith("xl/charts/")), got)
    # 엑셀이 쓴 꼴 - 계열이 떨어진 열(B · D)이면 범위로 못 읽어 값만 + 경고
    src, _ = export(doc_of({"cells": {**CHART_CELLS, "D1": "비용", "D2": 1, "D3": 2, "D4": 3}, "drawings": [{**CHARTS["꺾은선"], "range": "A1:D4"}]}), "chart-sc0.xlsx")
    sc = patch(src, "chart-sc.xlsx", {"xl/charts/chart1.xml": lambda t: t.replace("$C$1", "$D$1").replace("$C$2:$C$4", "$D$2:$D$4")})
    tabs, warnings, _ = sheet_import.import_xlsx(sc)
    d = (tabs[0].get("drawings") or [{}])[0]
    check("차트 - 흩어진 계열은 값만(categories · series) + 경고 · 범위 없음", "range" not in d and d.get("categories") == ["1Q", "2Q", "3Q"] and len(d.get("series", [])) == 3 and any("값만" in w for w in warnings), (d, warnings))
    # 차트가 없는 문서 - 차트 파트 없음 · 가져오기에 drawings 없음
    tabs, warnings, parts = roundtrip(doc_of({"cells": CHART_CELLS}), "chart-none.xlsx")
    check("차트 - 차트 없는 문서는 차트 파트 · drawings · 경고 없음", not [k for k in parts if "chart" in k] and "drawings" not in tabs[0] and not warnings, (list(parts), warnings))


# ---------------------------------------------------------------- 14. 칸 안 일부 글자 서식(runs ↔ 엑셀 rich string)
def rich_check():
    runs = [{"t": "굵게 ", "b": True}, {"t": "빨강", "c": "#FF0000", "size": 14}, {"t": " 보통 "}, {"t": "기울임밑줄", "i": True, "u": True, "s": True, "font": "Arial"}, {"t": "2", "sup": True}]
    v = "".join(r["t"] for r in runs)
    cells = {"A1": {"v": v, "runs": runs}, "A2": {"v": "고친 글", "runs": runs}, "A3": {"v": "한 조각", "runs": [{"t": "한 조각", "b": True}]}, "A4": {"f": "=A1", "runs": runs}}
    tabs, warnings, parts = roundtrip(doc_of({"cells": cells}), "rich.xlsx")
    c = tabs[0]["cells"]
    sst = parts.get("xl/sharedStrings.xml", "")
    check("rich - 왕복(굵게 · 색 · 크기 · 기울임 · 밑줄 · 취소선 · 글꼴 · 위 첨자) · 파일은 <r><rPr>", cell(tabs[0], "A1") == {"v": v, "runs": runs} and "<r><rPr><b/>" in sst, (c.get("A1"), sst[:400]))
    check("rich - 글이 runs 와 다른 칸(고친 칸) · 수식 칸은 보통 글 · 한 조각은 칸 서식으로(runs 없음)", "runs" not in cell(tabs[0], "A2") and "runs" not in cell(tabs[0], "A4") and "runs" not in cell(tabs[0], "A3"),
          (c.get("A2"), c.get("A3"), c.get("A4")))
    _, _, p0 = roundtrip(doc_of({"cells": {"A1": {"v": v}}}), "rich-0.xlsx")
    check("rich - runs 없는 문서는 rich string 을 쓰지 않는다", "<r>" not in p0.get("xl/sharedStrings.xml", ""), p0.get("xl/sharedStrings.xml", "")[:200])


# ---------------------------------------------------------------- 16. 표시 형식 - Excel 이 거부하는 꼴(실측 14건 office-live-1221 a_report2)을 받는 꼴로 · 화면 표시는 같게
XL_REJECT = {"0.00e+00": "0.00E+00", "#,##0원": '#,##0"원"', "[빨강]0": "[Red]0", "[파랑]#,##0;[빨강]-#,##0": "[Blue]#,##0;[Red]-#,##0", "[색5]0": "[Color5]0",
             "[녹색]0": "[Green]0", "[검정]0": "[Black]0", "#,##0 [$원]": '#,##0 "원"', "yyyy년 mm월 dd일": 'yyyy"년" mm"월" dd"일"', "오전/오후 h:mm": "[$-412]AM/PM h:mm",
             "h시 mm분": 'h"시" mm"분"', "0%%": "General"}


def xlfmt_check():
    import numfmt
    got = {k: numfmt.to_excel(k) for k in XL_REJECT}
    check("형식 정규화 - 거부 꼴 → 받는 꼴(%% 는 General)", got == XL_REJECT, {k: v for k, v in got.items() if v != XL_REJECT[k]})
    same = [k for k, v in XL_REJECT.items() if v != "General" and "e+" not in k for x in [46376.75, -1234.5, 5] if numfmt.text(x, k) != numfmt.text(x, v)]
    check("형식 정규화 - 화면 표시는 같다(오전/오후 = [$-412]AM/PM · 따옴표 붙인 한글 · 영어 색)", not same, same)
    cells = {f"A{i + 1}": {"v": 46376.75 if "h" in k or "y" in k else 1234, "fmt": k} for i, k in enumerate(XL_REJECT)}
    _, _, parts = roundtrip(doc_of({"cells": cells}), "xlfmt.xlsx")
    codes = re.findall(r'formatCode="([^"]*)"', parts["xl/styles.xml"])
    import html as H
    codes = [H.unescape(c) for c in codes]
    check("형식 정규화 - styles.xml 에 거부 꼴이 없다", not [c for c in codes if c in XL_REJECT and XL_REJECT[c] != c], codes)
    check("형식 정규화 - 거부 없는 꼴(₩ · 영어 색 · aaaa)은 그대로", [numfmt.to_excel(c) for c in ["[$₩-412]#,##0", "#,##0;[Red]-#,##0", 'yyyy"년" m"월" d"일" aaaa', "General", ""]] == ["[$₩-412]#,##0", "#,##0;[Red]-#,##0", 'yyyy"년" m"월" d"일" aaaa', "General", ""])


# ---------------------------------------------------------------- 17. 가져오기 보강 - 슬라이서 이름 · 둘 곳 없는 도형 경고 · rich 조각의 '끔'
def import_more_check():
    src, _ = export(doc_of({"cells": {"A1": 1}}), "imp-0.xlsx")
    sl = patch(src, "imp-sl.xlsx", {"xl/workbook.xml": lambda t: t.replace("</workbook>", '<definedNames><definedName name="Slicer_지역">#N/A</definedName><definedName name="합계">S1!$A$1</definedName></definedNames></workbook>')
                                     if "<definedNames>" not in t else t.replace("<definedNames>", '<definedNames><definedName name="Slicer_지역">#N/A</definedName><definedName name="합계">S1!$A$1</definedName>')})
    d, _ = sheet_import.to_doc("sl", "슬라이서", sl)
    check("가져오기 - 슬라이서 이름(Slicer_…: #N/A)은 버리고 다른 이름은 그대로", d.get("names") == {"합계": "S1!$A$1"}, d.get("names"))
    box = {"type": "shape", "id": "s1", "shape": "rect", "at": "A3", "w": 120, "h": 40, "text": "도형"}
    out, _ = export(doc_of({"cells": CHART_CELLS, "drawings": [CHARTS["꺾은선"], box]}), "imp-noroot.xlsx")
    d2, w2 = sheet_import.to_doc("nr", "둘 곳 없음", out)
    check("가져오기 - 작업 공간 없이 가져오면 도형은 경고(차트는 옮김)", [x.get("type") for x in d2["sheets"][0].get("drawings") or []] == ["chart"] and any("둘 곳" in x and "1개" in x for x in w2), w2)
    runs = [{"t": "굵게 "}, {"t": "보통", "b": False}, {"t": " 기울임", "i": True}]
    tabs, _, _ = roundtrip(doc_of({"cells": {"A1": {"v": "굵게 보통 기울임", "b": True, "runs": runs}}}), "imp-rich.xlsx")
    check("rich - 굵은 칸의 보통 조각은 b:false 로 왕복(Excel 은 첫 조각 서식을 칸 글꼴에 둔다)", cell(tabs[0], "A1").get("runs") == runs, cell(tabs[0], "A1"))


# ---------------------------------------------------------------- 18. Excel 이 입력부터 받지 않는 수식(RANK 의 범위 인수에 배열 상수 · 계산 배열) - 수식은 빼고 값만
def rank_export_check():
    cells = {"A1": {"f": "=RANK.AVG(3,{1,3,3,5})"}, "A2": {"f": "=RANK(2,SEQUENCE(3))"}, "A3": {"f": "=RANK(2,B1:B3)"}, "B1": 1, "B2": 2, "B3": 3}
    tabs, _, parts = roundtrip(doc_of({"cells": cells}), "rank.xlsx")
    x1 = parts["xl/worksheets/sheet1.xml"]
    fs = re.findall(r"<f>([^<]*)</f>", x1)
    check("수식 거부 - RANK 의 배열 상수 · 계산 배열 수식은 파일에 없고 #VALUE! 값 · 범위를 준 RANK 는 수식 그대로",
          not [f for f in fs if "{" in f or "SEQUENCE" in f] and any("RANK(2,B1:B3)" in f for f in fs) and cell(tabs[0], "A1").get("v") == "#VALUE!" and cell(tabs[0], "A3").get("f") == "=RANK(2,B1:B3)", (fs, cell(tabs[0], "A1")))
    import sheet_calc
    check("수식 거부 판정(sheet_calc.excel_rejects) - 배열 상수 · 계산 · 값은 까닭 · 범위 · INDEX · 이름은 None",
          [bool(sheet_calc.excel_rejects(f)) for f in ["=RANK(1,{1,2})", "=RANK.EQ(1,A1:A3*2)", "=RANK(1,5)", "=RANK(1,A1:A3)", "=RANK(1,INDEX(A1:B3,0,1))", "=RANK(1,매출)", "=SUM({1,2})", "=1+RANK(1,Sheet2!A1:A3)"]]
          == [True, True, True, False, False, False, False, False])


# ---------------------------------------------------------------- 15. Excel(COM) 분기 - XML 로 읽은 차트만이면 Excel 을 띄우지 않고, 도형이 섞여 띄워도 차트를 그림으로 또 넣지 않는다
def excel_gate_check():
    import sheet_theme
    from PIL import Image
    png = TMP / "fake-shape.png"
    Image.new("RGB", (8, 8), "red").save(png)
    calls, ret = [], []
    real = sheet_theme.export_shapes

    def fake(src, out, text=False):  # Excel 을 띄우지 않는 가짜 - 부른 횟수만 센다(NEXA_SLIDE_NO_OFFICE 와 무관)
        calls.append(str(src))
        return [dict(x) for x in ret]
    chart = {**CHARTS["꺾은선"]}
    box = {"type": "shape", "id": "s1", "shape": "rect", "at": "A8", "w": 120, "h": 40, "text": "도형"}
    sheet_theme.export_shapes = fake
    try:
        for name, drawings, back, want_calls, want in [
            ("차트만 - Excel 0회 · 차트 개체 하나", [chart], [], 0, ["chart"]),
            ("도형 + 차트 - Excel 1회 · Excel 이 차트 이름을 돌려줘도 그림 중복 없음", [chart, box],
             [{"sheet": 1, "type": 3, "name": "Chart 1", "cell": "E2"}, {"sheet": 1, "type": 17, "name": "TextBox 2", "cell": "A8"}], 1, ["chart", "image"]),
            ("도형 + 차트 - 이름 없이 돌아온 차트는 앵커 칸(E2)으로 맞춰 중복 없음", [chart, box],
             [{"sheet": 1, "type": 3, "name": "", "cell": "E2"}, {"sheet": 1, "type": 17, "name": "TextBox 2", "cell": "A8"}], 1, ["chart", "image"]),
        ]:
            calls.clear()
            ret[:] = [{**x, "png": str(png), "left": 0, "top": 0, "width": 30, "height": 30, "cellLeft": 0, "cellTop": 0} for x in back]
            out, _ = export(doc_of({"cells": CHART_CELLS, "drawings": drawings}), "gate.xlsx")
            doc, _ = sheet_import.to_doc("gate", "가드", out, asset_root=TMP / "assets")
            got = [d.get("type") for d in doc["sheets"][0].get("drawings") or []]
            check(f"Excel 분기 - {name}", len(calls) == want_calls and sorted(got) == sorted(want) and not any(k.startswith("_") for k in doc["sheets"][0]), (len(calls), got))
    finally:
        sheet_theme.export_shapes = real


def main():
    for st in (sys.stdout, sys.stderr):
        try:
            st.reconfigure(encoding="utf-8", errors="replace")
        except Exception:  # noqa: BLE001
            pass
    for fn in [links_check, align_check, tabs_check, look_check, dv_check, print_check, protect_check, outline_check, warn_check, cond_check, exact_check, table_check, chart_check, rich_check, excel_gate_check, xlfmt_check, import_more_check, rank_export_check]:
        try:
            fn()
        except Exception as e:  # noqa: BLE001 - 한 묶음이 죽어도 나머지는 돈다
            import traceback
            traceback.print_exc()
            check(f"{fn.__name__} 가 끝까지 돌았다", False, f"{type(e).__name__}: {e}")
    print(f"\n{'실패 ' + str(len(FAILS)) + '건' if FAILS else '모두 통과'}")
    sys.exit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
