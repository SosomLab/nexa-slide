# -*- coding: utf-8 -*-
"""시트 개체 링크 XLSX(0.26.61) - 그림(xdr:pic) · 닫힌 도형(글 상자 xdr:sp)의 link → xdr:cNvPr 안 a:hlinkClick + drawing 관계(hyperlink).
보는 것: 주소 = TargetMode External · 문서 안 "#탭!A1" = 관계 Target "#탭!A1"(TargetMode 없음 - 칸 링크 link_url 과 같은 꼴) · 링크 없는 그림 · 도형 · 선은 hlinkClick 없음 ·
  링크 없는 문서는 전과 같은 drawing 글(링크를 지운 문서와 바이트까지 같음) · 가져오기 순수 함수 sheet_import._pic_link 가 내보낸 그림의 링크를 되읽는다
  (to_doc · import_drawings 는 Excel 을 띄울 수 있어 부르지 않는다). 서버 · Office 없음.
  python studio/tests/xlsx_obj_link_test.py"""
import os
import re
import sys
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import tmpfiles  # noqa: E402
TMP = tmpfiles.process_dir("xlsx-link")  # 시험이 끝나면 지운다
(TMP / "nexa-slide.json").write_text("{}", encoding="utf-8")
os.environ["NEXA_SLIDE_WORKSPACE"] = str(TMP)  # export_xlsx · sheet_import 가 common 을 읽는다 - 빈 작업 공간이면 된다
import export_xlsx  # noqa: E402
import sheet_import  # noqa: E402 - _pic_link(순수 함수)만

FAILS = []


def check(name, ok, got=None):
    print(("OK   " if ok else "FAIL ") + name + ("" if ok else f" → {got!r}"))
    if not ok:
        FAILS.append(name)


def main():
    from PIL import Image
    (TMP / "assets" / "images").mkdir(parents=True, exist_ok=True)
    Image.new("RGB", (40, 20), (200, 85, 61)).save(TMP / "assets" / "images" / "p.png")
    drs = [{"type": "image", "id": "im1", "src": "assets/images/p.png", "at": "B2", "w": 40, "h": 20, "link": "https://a.example/x?y=1&z=2"},
           {"type": "image", "id": "im2", "src": "assets/images/p.png", "at": "B8", "w": 40, "h": 20, "link": "#Sheet2!C3"},
           {"type": "image", "id": "im3", "src": "assets/images/p.png", "at": "B14", "w": 40, "h": 20},
           {"type": "shape", "id": "sh1", "shape": "rect", "at": "F2", "w": 80, "h": 40, "link": "mailto:a@b.c", "text": "메일"},
           {"type": "shape", "id": "sh2", "shape": "ellipse", "at": "F8", "w": 80, "h": 40, "rot": 30},
           {"type": "shape", "id": "ln1", "shape": "line", "at": "F14", "w": 80, "h": 0}]
    deck = {"id": "lk", "title": "개체 링크", "kind": "sheet", "sheets": [{"id": "t1", "name": "Sheet1", "cells": {"A1": 1}, "drawings": drs},
                                                                        {"id": "t2", "name": "Sheet2", "cells": {"C3": "대상"}}]}
    out = TMP / "link.xlsx"
    export_xlsx.export(deck, out)
    with zipfile.ZipFile(out) as z:
        x = z.read("xl/drawings/drawing1.xml").decode("utf-8")
        rr = ET.fromstring(z.read("xl/drawings/_rels/drawing1.xml.rels"))
    rels = {r.get("Id"): (r.get("Target"), r.get("TargetMode")) for r in rr if r.get("Type", "").endswith("/hyperlink")}
    anchors = re.findall(r"<xdr:(?:twoCellAnchor|oneCellAnchor|absoluteAnchor)\b.*?</xdr:(?:twoCellAnchor|oneCellAnchor|absoluteAnchor)>", x, re.S)
    got = []
    for a in anchors:
        m = re.search(r'<xdr:cNvPr [^>]*>\s*<a:hlinkClick [^>]*r:id="(rId\d+)"', a)
        kind = "pic" if "<xdr:pic>" in a else "cxn" if "<xdr:cxnSp" in a else "sp"
        got.append((kind, rels.get(m.group(1)) if m else None))
    check("XLSX - 그림 주소(External) · 그림 #Sheet2!C3(TargetMode 없음) · 링크 없는 그림 · 도형 mailto(External) · 링크 없는 도형 · 선",
          sorted(got, key=str) == sorted([("pic", ("https://a.example/x?y=1&z=2", "External")), ("pic", ("#Sheet2!C3", None)), ("pic", None),
                                          ("sp", ("mailto:a@b.c", "External")), ("sp", None), ("cxn", None)], key=str), (got, rels))
    check("XLSX - 도형 모양 고치기(_shape_fx - 타원 · 회전)는 링크가 있어도 그대로", 'prst="ellipse"' in x and "rot=" in x, x[:400])
    # 가져오기 순수 함수 - 내보낸 그림의 링크를 되읽는다
    XD = "{http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing}"
    hrels = {k: (t, m == "External") for k, (t, m) in rels.items()}
    back = []
    for anc in ET.fromstring(x):
        pic = anc.find(XD + "pic")
        if pic is not None:
            d = {}
            sheet_import._pic_link(pic, d, hrels)
            back.append(d.get("link"))
    check("가져오기 _pic_link - 내보낸 그림 셋의 링크 = 주소 · #Sheet2!C3 · 없음", sorted(back, key=str) == sorted(["https://a.example/x?y=1&z=2", "#Sheet2!C3", None], key=str), back)
    bad = {}
    sheet_import._pic_link(ET.fromstring(x).find(f".//{XD}pic"), bad, {k: ("javascript:x", True) for k in rels})
    check("가져오기 _pic_link - javascript: · 파일 경로 관계는 버린다", "link" not in bad, bad)
    # 링크 없는 문서는 전과 같은 글(링크만 뺀 같은 문서와 drawing XML 이 같고 hyperlink 관계 없음)
    plain = {**deck, "sheets": [{**deck["sheets"][0], "drawings": [{k: v for k, v in d.items() if k != "link"} for d in drs]}, deck["sheets"][1]]}
    export_xlsx.export(plain, TMP / "plain.xlsx")
    with zipfile.ZipFile(TMP / "plain.xlsx") as z:
        px = z.read("xl/drawings/drawing1.xml").decode("utf-8")
        prels = z.read("xl/drawings/_rels/drawing1.xml.rels").decode("utf-8")
    check("링크 없는 문서 - hlinkClick · hyperlink 관계 없음 · 링크 있는 문서에서 hlinkClick 만 뺀 글과 같다",
          "hlinkClick" not in px and "/hyperlink" not in prels and re.sub(r'<xdr:cNvPr ([^>]*)>\s*<a:hlinkClick [^>]*/>\s*</xdr:cNvPr>', r"<xdr:cNvPr \1/>", re.sub(r'r:embed="rId\d+"', "", x)) == re.sub(r'r:embed="rId\d+"', "", px),
          (len(px), len(x)))


if __name__ == "__main__":
    main()
    print(f"실패 {len(FAILS)}개" if FAILS else "통과")
    sys.exit(1 if FAILS else 0)
