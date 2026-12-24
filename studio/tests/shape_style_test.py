# -*- coding: utf-8 -*-
"""공용 모양 DrawingML · 검사 · 내보내기/가져오기(shape_style.py · page_doc · sheet_doc · export_docx · export_xlsx · import_docx · sheet_import) - PG-133.
⓪ 그라데이션(5e4987f · s1_check) · 그림 테두리(d908d13 · s2_check) ① 자르기 crop(e232506 · 원본 cr6_new) ② 투명도 opacity · 대체 텍스트 alt(66fd69f · op7_new) ③ 화살표 머리 head(3491af2 · hd8_new)
④ 내보냈다 가져오면 값 유지(8cbaff2 · im11_round - crop · effect · opacity · head · 테두리 · 그림자 섞은 페이지 · 시트 문서).
원본 = 개발 세션 scratchpad 검사(기대값 그대로) · 뺀 것: 옛 소스 수식과의 대조 · 개발 세션이 의도해 넣지 않은 alt 형식 거절 2사례.
작업 공간 = 엔진 example(읽기만) · 임시 파일 = tmpfiles.temp_dir · Excel(COM) 은 띄우지 않는다(sheet_import._import_shapes 끔).
python studio/tests/shape_style_test.py"""
import copy
import io
import math  # noqa: F401 - 원본 본문이 쓴다
import os
import re
import struct
import sys
import types
import zipfile
import zlib
from pathlib import Path
from xml.etree import ElementTree as ET

import testlock  # noqa: F401 - 이 PC 에서 시험은 한 번에 하나

for _s in (sys.stdout, sys.stderr):
    _s.reconfigure(encoding="utf-8", errors="replace")
STUDIO = Path(__file__).resolve().parents[1]
os.environ.setdefault("NEXA_SLIDE_WORKSPACE", str(STUDIO.parent / "example"))
sys.path.insert(0, str(STUDIO))
import export_docx as X  # noqa: E402
import export_xlsx as XL  # noqa: E402
import import_docx as D  # noqa: E402
import page_doc as P  # noqa: E402
import shape_style as S  # noqa: E402
import sheet_doc as SD  # noqa: E402
import sheet_import as SI  # noqa: E402
import tmpfiles  # noqa: E402

SI._import_shapes = lambda *a, **k: False  # Excel(COM) 을 띄우지 않는다 - 파일 안 그림 경로

N = [0, 0]


def check(name, cond, extra=""):
    N[0] += 1
    N[1] += bool(cond)
    print(("OK  " if cond else "FAIL"), name, "" if cond else str(extra)[:400])


# ---------- 공용 시험 문서(원본 cr6_fix) ----------
def png(w, h):
    raw = b"".join(b"\x00" + b"\xff\x00\x00\xff" * w for _ in range(h))
    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b"")


IMGS = {"assets/a.png": (png(4, 2), 400, 200)}
SRC_X = "assets/brand/logo.png"  # 시트 - example 작업 공간의 그림


def page_doc(P):
    d = P.new_page("cr6", "자르기 회귀")
    d["blocks"] = [{"id": "p1", "type": "p", "runs": [{"t": "문단"}]}, {"id": "p2", "type": "p", "runs": [{"t": "둘째"}]}]
    base = {"type": "image", "src": "assets/a.png", "anchor": "p1", "rel": "page", "w": 50, "h": 25}
    d["objects"] = [
        {**base, "id": "g1", "x": 10, "y": 10},
        {**base, "id": "g2", "x": 70, "y": 10, "border": {"c": "#ff0000", "w": 2, "dash": "dash"}},
        {**base, "id": "g3", "x": 10, "y": 50, "shadow": True, "rot": 30},
        {**base, "id": "g4", "x": 70, "y": 50, "effect": "round", "effectLevel": 3, "opacity": 0.5},
        {**base, "id": "g5", "x": 10, "y": 90, "effect": "softEdge", "shadow": {"blur": 10, "color": "#112233"}, "border": {"c": "#00ff0080", "w": 1}},
        {**base, "id": "g6", "x": 70, "y": 90, "effect": "circle", "anchor": "p2", "rel": "para", "wrap": "square"},
        {"id": "s1", "type": "shape", "shape": "rect", "anchor": "p1", "rel": "page", "x": 10, "y": 150, "w": 40, "h": 20, "fill": "#ff000080", "shadow": True},
    ]
    return d


def sheet_doc():
    b = {"type": "image", "src": SRC_X, "w": 120, "h": 60}
    dr = [
        {**b, "id": "i1", "at": "B2"},
        {**b, "id": "i2", "at": "E2", "border": {"c": "#FF0000", "w": 2, "dash": "dot"}},
        {**b, "id": "i3", "at": "B8", "shadow": True},
        {**b, "id": "i4", "at": "E8", "effect": "round", "effectLevel": 1},
        {**b, "id": "i5", "at": "B14", "effect": "softEdge", "shadow": {"dx": 4}, "border": {"c": "#00FF00", "w": 1}},
        {"type": "shape", "id": "s1", "shape": "rect", "at": "H2", "w": 100, "h": 50, "fill": "#FFFF00"},
        {**b, "id": "i6", "at": "H8"},
    ]
    return {"id": "cr6s", "title": "자르기", "kind": "sheet", "slides": [], "sheets": [{"id": "t1", "name": "탭", "cells": {"A1": "값"}, "drawings": dr}]}


CROPS = {"g1": [0.1, 0.2, 0.3, 0.05], "g5": [0.25, 0, 0, 0.5], "g6": [0, 0, 0.4, 0], "i1": [0.1, 0.2, 0.3, 0.05], "i5": [0.25, 0, 0, 0.5], "i6": [0, 0.333333, 0, 0]}


def with_crop(doc):
    d = copy.deepcopy(doc)
    for o in d.get("objects") or [x for s in d.get("sheets", []) for x in s.get("drawings", [])]:
        if o.get("id") in CROPS:
            o["crop"] = list(CROPS[o["id"]])
    return d


def parts(data, skip=("docProps/core.xml", "docProps/app.xml")):
    """zip 바이트 → {이름: 글} (xml · rels 만)"""
    z = zipfile.ZipFile(io.BytesIO(data))
    return {n: z.read(n).decode("utf-8") for n in sorted(z.namelist()) if re.search(r"\.(xml|rels)$", n) and n not in skip}


M = types.SimpleNamespace(deep=copy.deepcopy)
F = types.SimpleNamespace(png=png, IMGS=IMGS, SRC_X=SRC_X, page_doc=page_doc, sheet_doc=sheet_doc, CROPS=CROPS, with_crop=with_crop, parts=parts)


def part_crop():
    """① 자르기 - check_crop · page_doc/sheet_doc 검사 · DOCX/XLSX srcRect · 테두리 + 효과 + 그림자 + 자르기 XML 짜임"""
    A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
    PIC = "{http://schemas.openxmlformats.org/drawingml/2006/picture}"
    XDR = "{http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing}"
    tag = lambda e: e.tag.split("}")[1]  # noqa: E731

    # 1. check_crop
    for c in ([0, 0, 0, 0], [0.1, 0.2, 0.3, 0.4], [0.95, 0, 0, 0], [0.5, 0.94, 0.49, 0.05], [0, 0, 0, 0.95], [1e-9, 0, 0, 0], [0, 0, 0, 0.0]):
        check(f"check_crop 통과 {c}", S.check_crop({"crop": c}) is None, S.check_crop({"crop": c}))
    check("check_crop 키 없음 = None", S.check_crop({}) is None)
    for c in ([0.1, 0.2, 0.3], [0.1] * 5, (0.1, 0.1, 0.1, 0.1), "0.1", None, [True, 0, 0, 0], [0, False, 0, 0], ["0.1", 0, 0, 0], [-0.01, 0, 0, 0], [0.96, 0, 0, 0],
              [0.5, 0, 0.5, 0], [0, 0.6, 0, 0.45], [float("nan"), 0, 0, 0], [float("inf"), 0, 0, 0], [0.95, 0, 0.05, 0]):
        e = S.check_crop({"crop": c}, "자리")
        check(f"check_crop 거절 {c!r}", isinstance(e, str) and e.startswith("자리: "), e)
    check("crop_of 없음 · 넷 다 0 → None", S.crop_of({}) is None and S.crop_of({"crop": [0, 0, 0, 0]}) is None)
    check("crop_of 묶음 0~0.95", S.crop_of({"crop": [0.1, 2, -1, 0]}) == (0.1, 0.95, 0.0, 0.0), S.crop_of({"crop": [0.1, 2, -1, 0]}))
    check("src_rect_xml 값(1/1000 % 정수)", S.src_rect_xml({"crop": [0.1, 0.2, 0.3, 0.05]}) == '<a:srcRect l="10000" t="20000" r="30000" b="5000"/>', S.src_rect_xml({"crop": [0.1, 0.2, 0.3, 0.05]}))
    check("src_rect_xml 반올림 0.333333 → 33333", S.src_rect_xml({"crop": [0, 0.333333, 0, 0]}) == '<a:srcRect l="0" t="33333" r="0" b="0"/>')
    check("src_rect_xml 없음 = \"\"", S.src_rect_xml({}) == "" and S.src_rect_xml({"crop": [0, 0, 0, 0]}) == "")

    # 2. page_doc / sheet_doc
    pd = F.with_crop(F.page_doc(P))
    check("page_doc 그림 crop 통과", P.validate(P.normalize(pd)) is None, P.validate(P.normalize(pd)))
    bad = F.with_crop(F.page_doc(P)); bad["objects"][-1]["crop"] = [0.1, 0, 0, 0]
    e = P.validate(P.normalize(bad)); check("page_doc 도형 crop 거절", isinstance(e, str) and "crop" in e and "그림 개체만" in e, e)
    bad = F.with_crop(F.page_doc(P)); bad["objects"][0]["crop"] = [0.6, 0, 0.5, 0]
    e = P.validate(P.normalize(bad)); check("page_doc 그림 crop 범위 밖 거절", isinstance(e, str) and "crop" in e, e)
    sd = F.with_crop(F.sheet_doc())
    check("sheet_doc 그림 crop 통과", SD.validate(sd) is None, SD.validate(sd))
    bad = F.with_crop(F.sheet_doc()); bad["sheets"][0]["drawings"][5]["crop"] = [0.1, 0, 0, 0]
    e = SD.validate(bad); check("sheet_doc 도형 crop 거절", isinstance(e, str) and "crop 은 그림만" in e, e)
    bad = F.with_crop(F.sheet_doc()); bad["sheets"][0]["drawings"][0]["crop"] = [0.1, 0, 0]
    e = SD.validate(bad); check("sheet_doc 그림 crop 형식 거절", isinstance(e, str) and "crop" in e and "그림 i1" in e, e)

    # 3. DOCX
    data = X.build(pd, images=F.IMGS)
    doc = ET.fromstring(F.parts(data)["word/document.xml"])
    pics = list(doc.iter(f"{PIC}pic"))
    check("DOCX 그림 6개", len(pics) == 6, len(pics))
    order = ["g1", "g2", "g3", "g4", "g5", "g6"]  # 문서의 개체 순서(p1 앵커 다섯 → p2 앵커)
    want = {"g1": (10000, 20000, 30000, 5000), "g5": (25000, 0, 0, 50000), "g6": (0, 0, 40000, 0)}
    for gid, p in zip(order, pics):
        bf = p.find(f"{PIC}blipFill")
        kids = [tag(c) for c in bf]
        sr = bf.find(f"{A}srcRect")
        if gid in want:
            got = tuple(int(sr.get(k)) for k in "ltrb") if sr is not None else None
            check(f"DOCX {gid} srcRect {want[gid]} · blipFill 자식 순서 blip → srcRect → stretch", got == want[gid] and kids == ["blip", "srcRect", "stretch"], (got, kids))
        else:
            check(f"DOCX {gid} 자르기 없음 → srcRect 없음", sr is None and kids == ["blip", "stretch"], kids)
    g5 = pics[4]
    sp = [tag(c) for c in g5.find(f"{PIC}spPr")]
    eff = [tag(c) for c in g5.find(f"{PIC}spPr/{A}effectLst")]
    check("DOCX g5(테두리+부드러운 가장자리+그림자+자르기) spPr 순서 xfrm → prstGeom → ln → effectLst · effectLst = outerShdw → softEdge", sp == ["xfrm", "prstGeom", "ln", "effectLst"] and eff == ["outerShdw", "softEdge"], (sp, eff))
    g6 = pics[5]
    check("DOCX g6(원+자르기) prstGeom ellipse", g6.find(f"{PIC}spPr/{A}prstGeom").get("prst") == "ellipse")

    # 4. XLSX
    with tmpfiles.temp_dir("cr6") as t:
        p = XL.export(sd, Path(t) / "a.xlsx", macros=False)
        xp = F.parts(Path(p).read_bytes())
    dr = ET.fromstring(xp["xl/drawings/drawing1.xml"])  # 파싱이 되는지
    xpics = list(dr.iter(f"{XDR}pic"))
    check("XLSX 그림 6개 · 파싱 됨", len(xpics) == 6, len(xpics))
    xorder = ["i1", "i2", "i3", "i4", "i5", "i6"]
    xwant = {"i1": (10000, 20000, 30000, 5000), "i5": (25000, 0, 0, 50000), "i6": (0, 33333, 0, 0)}
    for iid, p in zip(xorder, xpics):
        bf = p.find(f"{XDR}blipFill")
        kids = [tag(c) for c in bf]
        sr = bf.find(f"{A}srcRect")
        if iid in xwant:
            got = tuple(int(sr.get(k)) for k in "ltrb") if sr is not None else None
            check(f"XLSX {iid} srcRect {xwant[iid]} · blipFill 자식 순서 blip → srcRect → stretch", got == xwant[iid] and kids == ["blip", "srcRect", "stretch"], (got, kids))
        else:
            check(f"XLSX {iid} 자르기 없음 → srcRect 없음", sr is None and kids == ["blip", "stretch"], kids)
    i5 = xpics[4]
    sp = [tag(c) for c in i5.find(f"{XDR}spPr")]
    eff = [tag(c) for c in i5.find(f"{XDR}spPr/{A}effectLst")]
    check("XLSX i5(테두리+부드러운 가장자리+그림자+자르기) spPr 순서 xfrm → prstGeom → ln → effectLst · outerShdw → softEdge", sp == ["xfrm", "prstGeom", "ln", "effectLst"] and eff == ["outerShdw", "softEdge"], (sp, eff))
    # 자르기만 있는 그림 · 자르기 없는 그림이 섞여도 짝이 맞는가(i6 = 맨 뒤 · 도형 뒤에 놓은 그림)
    check("XLSX 도형 하나는 그대로(xdr:sp 1개)", len(list(dr.iter(f"{XDR}sp"))) == 1)
    # 자르기만 있는 문서(테두리 · 그림자 · 효과 없음)도 고쳐지는가 - bordered 판정
    only = {"id": "c", "title": "c", "kind": "sheet", "slides": [], "sheets": [{"id": "t1", "name": "탭", "drawings": [{"type": "image", "id": "a", "src": F.SRC_X, "at": "A1", "w": 50, "h": 50, "crop": [0.2, 0, 0, 0]}]}]}
    with tmpfiles.temp_dir("cr6") as t:
        p = XL.export(only, Path(t) / "b.xlsx", macros=False)
        xb = F.parts(Path(p).read_bytes())["xl/drawings/drawing1.xml"]
    check("XLSX 자르기만 있는 그림 → srcRect l 20000", '<a:srcRect l="20000" t="0" r="0" b="0"/><a:stretch>' in xb, xb[:0])


def part_opacity():
    """② 투명도 · 대체 텍스트 - check_opacity · alpha_mod_xml · page_doc opacity/alt · sheet_doc opacity · XLSX alphaModFix"""
    A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
    XDR = "{http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing}"
    tag = lambda e: e.tag.split("}")[1]  # noqa: E731
    MSG = "opacity(0~1 · 그림 개체만 - 도형의 투명도는 색 #RRGGBBAA)"

    # 1. check_opacity
    for v in (0, 0.0, 0.5, 0.999, 1, 1.0):
        check(f"check_opacity 통과 {v!r}", S.check_opacity({"opacity": v}) is None, S.check_opacity({"opacity": v}))
    check("check_opacity 키 없음 = None", S.check_opacity({}) is None)
    for v in (True, False, "0.5", None, -0.01, 1.01, 2, float("nan"), float("inf"), [0.5]):
        e = S.check_opacity({"opacity": v}, "자리")
        check(f"check_opacity 거절 {v!r}", e == f"자리: {MSG}", e)
    check("check_opacity where 없음 → 앞붙임 없음", S.check_opacity({"opacity": 3}) == MSG)


    check("alpha_mod_xml 0.5 → amt 50000 · 0 → amt 0 · 1 → \"\"", S.alpha_mod_xml({"opacity": 0.5}) == '<a:alphaModFix amt="50000"/>' and S.alpha_mod_xml({"opacity": 0}) == '<a:alphaModFix amt="0"/>' and S.alpha_mod_xml({"opacity": 1}) == "")
    check("alpha_mod_xml dict 아님 → \"\"", S.alpha_mod_xml(None) == "" and S.alpha_mod_xml([0.5]) == "")

    # 3. page_doc
    pd = F.page_doc(P)
    ok_doc = copy.deepcopy(pd)
    ok_doc["objects"][0].update(opacity=0.3, alt="그림 설명")
    ok_doc["objects"][1].update(opacity=1)
    ok_doc["objects"][6]["alt"] = 5  # 도형의 모르는 필드는 전처럼 막지 않는다
    ok_doc["blocks"].append({"id": "p3", "type": "image", "src": "assets/a.png", "alt": "블록"})
    check("page_doc 그림 opacity 0.3 · 1 · alt 글 · 블록 그림 alt 글 · 도형 alt(모르는 필드) 통과", P.validate(P.normalize(copy.deepcopy(ok_doc))) is None, P.validate(P.normalize(copy.deepcopy(ok_doc))))
    for label, fn, want in (
            ("그림 opacity 1.5", lambda d: d["objects"][0].update(opacity=1.5), f"개체 g1: {MSG}"),
            ("그림 opacity True", lambda d: d["objects"][0].update(opacity=True), f"개체 g1: {MSG}"),
            ("도형 opacity 0.5", lambda d: d["objects"][6].update(opacity=0.5), f"개체 s1: {MSG}")):
        d = copy.deepcopy(pd)
        fn(d)
        e = P.validate(P.normalize(d))
        check(f"page_doc {label} 거절", isinstance(e, str) and e.endswith(want), e)

    # 4. sheet_doc
    OPS = {"i1": 0.5, "i3": 0.25, "i5": 0.4, "i6": 0}
    sd = F.with_crop(F.sheet_doc())
    for d in sd["sheets"][0]["drawings"]:
        if d.get("id") in OPS:
            d["opacity"] = OPS[d["id"]]
    check("sheet_doc 그림 opacity 통과(0 · 0.25 · 0.4 · 0.5)", SD.validate(sd) is None, SD.validate(sd))
    b = copy.deepcopy(sd); b["sheets"][0]["drawings"][1]["opacity"] = 1
    check("sheet_doc 그림 opacity 1 통과", SD.validate(b) is None, SD.validate(b))
    b = copy.deepcopy(sd); b["sheets"][0]["drawings"][1]["opacity"] = 1.2
    e = SD.validate(b); check("sheet_doc 그림 opacity 1.2 거절", e == f"탭 탭 그림 i2: {MSG}", e)
    b = copy.deepcopy(sd); b["sheets"][0]["drawings"][5]["opacity"] = 0.5
    e = SD.validate(b); check("sheet_doc 도형 opacity 거절", isinstance(e, str) and "opacity 는 그림만" in e, e)

    # 5. XLSX
    with tmpfiles.temp_dir("op7") as t:
        p = XL.export(sd, Path(t) / "a.xlsx", macros=False)
        xp = F.parts(Path(p).read_bytes())
    xml = xp["xl/drawings/drawing1.xml"]
    dr = ET.fromstring(xml)  # 파싱이 되는가
    xpics = list(dr.iter(f"{XDR}pic"))
    check("XLSX 그림 6개 · 파싱 됨", len(xpics) == 6, len(xpics))
    for iid, pic in zip(["i1", "i2", "i3", "i4", "i5", "i6"], xpics):
        bf = pic.find(f"{XDR}blipFill")
        blip = bf.find(f"{A}blip")
        amf = blip.find(f"{A}alphaModFix")
        kids = [tag(c) for c in bf]
        if iid in OPS:
            want = round(OPS[iid] * 100000)
            check(f"XLSX {iid} alphaModFix amt {want} · a:blip 의 첫 자식 · blipFill 순서 {kids}", amf is not None and int(amf.get("amt")) == want and tag(list(blip)[0]) == "alphaModFix" and kids[0] == "blip", (amf is not None and amf.get("amt"), [tag(c) for c in blip], kids))
        else:
            check(f"XLSX {iid} 투명도 없음 → alphaModFix 없음 · a:blip 자체 닫힘 그대로", amf is None and len(list(blip)) == 0, [tag(c) for c in blip])
    i5 = xpics[4]
    sp = [tag(c) for c in i5.find(f"{XDR}spPr")]
    eff = [tag(c) for c in i5.find(f"{XDR}spPr/{A}effectLst")]
    bf = [tag(c) for c in i5.find(f"{XDR}blipFill")]
    check("XLSX i5(테두리+부드러운 가장자리+그림자+자르기+투명도) spPr 순서 xfrm → prstGeom → ln → effectLst · outerShdw → softEdge · blipFill blip → srcRect → stretch",
          sp == ["xfrm", "prstGeom", "ln", "effectLst"] and eff == ["outerShdw", "softEdge"] and bf == ["blip", "srcRect", "stretch"], (sp, eff, bf))
    check("XLSX 그림 a:blip 의 r:embed 는 남는다", all(pic.find(f"{XDR}blipFill/{A}blip").get("{http://schemas.openxmlformats.org/officeDocument/2006/relationships}embed") for pic in xpics))
    check("XLSX 도형 하나는 그대로(xdr:sp 1개)", len(list(dr.iter(f"{XDR}sp"))) == 1)
    # 투명도만 있는 문서(테두리 · 그림자 · 효과 · 자르기 없음)도 고쳐지는가 - bordered 판정
    only = {"id": "c", "title": "c", "kind": "sheet", "slides": [], "sheets": [{"id": "t1", "name": "탭", "drawings": [{"type": "image", "id": "a", "src": F.SRC_X, "at": "A1", "w": 50, "h": 50, "opacity": 0.75}]}]}
    with tmpfiles.temp_dir("op7") as t:
        p = XL.export(only, Path(t) / "b.xlsx", macros=False)
        xb = F.parts(Path(p).read_bytes())["xl/drawings/drawing1.xml"]
    ET.fromstring(xb)
    check("XLSX 투명도만 있는 그림 → <a:blip …><a:alphaModFix amt=\"75000\"/></a:blip>", '><a:alphaModFix amt="75000"/></a:blip>' in xb, xb[xb.find("<a:blip"):xb.find("<a:blip") + 200])
    # _shape_fx 의 열린 a:blip(안에 자식이 이미 있는 꼴)도 대비 - 직접 부른다
    import io  # noqa: E402
    import zipfile  # noqa: E402
    with tmpfiles.temp_dir("op7") as t:
        p = XL.export({**only, "sheets": [{**only["sheets"][0], "drawings": [{**only["sheets"][0]["drawings"][0], "opacity": 1}]}]}, Path(t) / "c.xlsx", macros=False)
        raw = Path(p).read_bytes()
        zin = zipfile.ZipFile(io.BytesIO(raw))
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as zo:
            for n in zin.namelist():
                s = zin.read(n)
                if n == "xl/drawings/drawing1.xml":
                    s = s.decode("utf-8")
                    import re  # noqa: E402
                    s = re.sub(r"(<a:blip\b[^>]*?)\s*/>", r'\1><a:extLst><a:ext uri="{X}"/></a:extLst></a:blip>', s, count=1).encode("utf-8")
                zo.writestr(n, s)
        zin.close()
        q = Path(t) / "d.xlsx"
        q.write_bytes(buf.getvalue())
        XL._shape_fx(str(q), [], [{"type": "image", "opacity": 0.6}])
        xd = F.parts(q.read_bytes())["xl/drawings/drawing1.xml"]
    ET.fromstring(xd)
    check("XLSX 열린 a:blip(extLst 있음) → alphaModFix 가 extLst 앞", '><a:alphaModFix amt="60000"/><a:extLst>' in xd, xd[xd.find("<a:blip"):xd.find("<a:blip") + 200])


def part_head():
    """③ 화살표 머리 - check_head · head_of · arrow_ends_xml · page_doc/sheet_doc 검사 · DOCX headEnd/tailEnd"""
    A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"

    # 1. shape_style
    check("ARROW_HEADS = none · start · end · both", S.ARROW_HEADS == ("none", "start", "end", "both"))
    check("check_head 키 없음 → None · 네 값 → None", S.check_head({}) is None and all(S.check_head({"head": h}) is None for h in S.ARROW_HEADS))
    bad = [S.check_head({"head": v}, "자리") for v in ("END", "", None, 1, True, "arrow", ["end"])]
    check("check_head 틀린 값 7가지 → 오류 글(자리 앞 붙음)", all(isinstance(e, str) and e.startswith("자리: head = ") for e in bad), bad)
    check("check_head where 없으면 'head = …'", (S.check_head({"head": "x"}) or "").startswith("head = none | start | end | both"))
    check("head_of 키 없음 · 모르는 값 · 비 dict → end · 네 값 그대로", S.head_of({}) == "end" and S.head_of({"head": "x"}) == "end" and S.head_of(None) == "end" and all(S.head_of({"head": h}) == h for h in S.ARROW_HEADS))
    OLD_TAIL = '<a:tailEnd type="triangle"/>'
    check("arrow_ends_xml 없음 · end = 옛 DOCX tailEnd 글 그대로", S.arrow_ends_xml({}) == OLD_TAIL and S.arrow_ends_xml({"head": "end"}) == OLD_TAIL)
    check("arrow_ends_xml none → '' · start → headEnd · both → headEnd + tailEnd(이 순서)", S.arrow_ends_xml({"head": "none"}) == "" and S.arrow_ends_xml({"head": "start"}) == '<a:headEnd type="triangle"/>'
          and S.arrow_ends_xml({"head": "both"}) == '<a:headEnd type="triangle"/><a:tailEnd type="triangle"/>')

    # 2. page_doc
    def pdoc(**kw):
        d = F.page_doc(P)
        base = {"type": "shape", "anchor": "p1", "rel": "page", "x": 10, "y": 200, "w": 40, "h": 10}
        d["objects"] = [{**base, **kw}]
        return P.validate(P.normalize(copy.deepcopy(d)))


    for h in S.ARROW_HEADS:
        check(f"페이지 화살표 head {h} 통과", pdoc(id="a", shape="arrow", head=h) is None, pdoc(id="a", shape="arrow", head=h))
    e = pdoc(id="a", shape="arrow", head="up")
    check("페이지 화살표 head 'up' 거절(값 글)", isinstance(e, str) and "head = none | start | end | both" in e, e)
    for shp in ("line", "rect", "ellipse", "brace-l"):
        e = pdoc(id="a", shape=shp, head="both")
        check(f"페이지 {shp} 에 head 거절", isinstance(e, str) and "head 는 화살표" in e, e)
    d = F.page_doc(P)
    d["objects"][0]["head"] = "end"
    e = P.validate(P.normalize(d))
    check("페이지 그림 개체에 head 거절", isinstance(e, str) and "head 는 화살표" in e, e)

    # 3. sheet_doc
    def sdoc(d):
        return SD.validate({"kind": "sheet", "sheets": [{"id": "t", "name": "탭", "drawings": [d]}]})


    for h in S.ARROW_HEADS:
        check(f"시트 화살표 head {h} 통과", sdoc({"type": "shape", "id": "a", "shape": "arrow", "at": "B2", "w": 100, "h": 0, "head": h}) is None)
    e = sdoc({"type": "shape", "id": "a", "shape": "arrow", "at": "B2", "w": 100, "h": 0, "head": 3})
    check("시트 화살표 head 3 거절", isinstance(e, str) and "head = " in e, e)
    for shp in ("line", "rect", "round", "ellipse"):
        e = sdoc({"type": "shape", "id": "a", "shape": shp, "at": "B2", "w": 100, "h": 10, "head": "start"})
        check(f"시트 {shp} 에 head 거절", isinstance(e, str) and "head 는 화살표" in e, e)
    e = sdoc({"type": "image", "id": "g", "src": "a.png", "at": "B2", "head": "end"})
    e2 = sdoc({"id": "g", "src": "a.png", "at": "B2", "head": "end"})
    check("시트 그림(type image · type 없음)에 head 거절", isinstance(e, str) and "head 는 화살표" in e and isinstance(e2, str) and "head 는 화살표" in e2, (e, e2))
    check("시트 모르는 종류에 head 는 막지 않음(전처럼)", sdoc({"type": "chart", "id": "c", "head": "x"}) is None)

    # 4. DOCX
    d = F.page_doc(P)
    base = {"type": "shape", "anchor": "p1", "rel": "page", "w": 40, "h": 10}
    heads = [None, "end", "none", "start", "both"]
    d["objects"] = [{**base, "id": f"a{i}", "shape": "arrow", "x": 10, "y": 20 + i * 20, "line": {"c": "#ff0000", "w": 2, "dash": "dash"}, **({"head": h} if h else {})} for i, h in enumerate(heads)]
    d["objects"].append({**base, "id": "f1", "shape": "arrow", "x": 100, "y": 20, "flip": True, "head": "start"})
    d["objects"].append({**base, "id": "l1", "shape": "line", "x": 100, "y": 60})
    check("DOCX 시험 문서 검사 통과", P.validate(P.normalize(copy.deepcopy(d))) is None, P.validate(P.normalize(copy.deepcopy(d))))
    parts = F.parts(X.build(d, images=F.IMGS))
    doc = parts["word/document.xml"]
    try:
        root = ET.fromstring(doc)
        check("document.xml XML 파싱", True)
    except ET.ParseError as ex:
        root = None
        check("document.xml XML 파싱", False, ex)
    if root is not None:
        W = "{http://schemas.microsoft.com/office/word/2010/wordprocessingShape}"
        WP = "{http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing}"
        lns = {}
        for anc in root.iter(WP + "anchor"):
            dp = anc.find(WP + "docPr")
            ln = anc.find(f".//{W}spPr/{A}ln")
            if ln is not None:
                lns[dp.get("id")] = ln
        lst = list(lns.values())
        want = {None: ([], ["tailEnd"]), "end": ([], ["tailEnd"]), "none": ([], []), "start": (["headEnd"], []), "both": (["headEnd"], ["tailEnd"])}
        for i, h in enumerate(heads):
            ln = lst[i]
            kids = [c.tag.replace(A, "") for c in ln]
            exp = ["solidFill", "prstDash"] + want[h][0] + want[h][1]
            check(f"DOCX 화살표 head {h or '없음'} → a:ln 자식 {exp}", kids == exp, kids)
            for c in ln:
                if c.tag in (A + "headEnd", A + "tailEnd"):
                    if c.get("type") != "triangle" or len(c.attrib) != 1:
                        check(f"DOCX head {h} {c.tag} type triangle 만", False, c.attrib)
        kids = [c.tag.replace(A, "") for c in lst[5]]
        check("DOCX 뒤집은 화살표 start → solidFill · headEnd", kids == ["solidFill", "headEnd"], kids)
        kids = [c.tag.replace(A, "") for c in lst[6]]
        check("DOCX 선(line) → 머리 없음", kids == ["solidFill"], kids)
    check("DOCX 글 안 headEnd 3개(start · both · 뒤집은 start) · tailEnd 3개(없음 · end · both)", doc.count("<a:headEnd ") == 3 and doc.count("<a:tailEnd ") == 3, (doc.count("<a:headEnd "), doc.count("<a:tailEnd ")))


def part_roundtrip():
    """④ 왕복 - 내보내기 → 가져오기 값 유지(crop ±0.0001 · opacity ±0.005 · effect/수준/head 같음)"""
    def lv(o):
        return o.get("effectLevel", 2) if o.get("effect") in ("round", "softEdge") else None


    def same_props(tag, a, b, shadow=True):
        ca, cb = a.get("crop"), b.get("crop")
        check(f"{tag} crop {ca}", (ca is None and cb is None) or (ca and cb and all(abs(x - y) <= 1e-4 for x, y in zip(ca, cb))), cb)
        oa, ob = a.get("opacity"), b.get("opacity")
        check(f"{tag} opacity {oa}", (oa is None and ob is None) or (oa is not None and ob is not None and abs(oa - ob) <= 0.005), ob)
        check(f"{tag} effect {a.get('effect')}/{lv(a)}", a.get("effect") == b.get("effect") and lv(a) == lv(b), (b.get("effect"), b.get("effectLevel")))
        if shadow:
            check(f"{tag} 그림자 있음 유지(전부터 true 로 읽음)", bool(a.get("shadow")) == bool(b.get("shadow")) and (b.get("shadow") in (None, True)), b.get("shadow"))


    # ---- 1. 페이지 DOCX
    d = P.new_page("im11", "왕복")
    d["blocks"] = [{"id": "p1", "type": "p", "runs": [{"t": "문단"}]}]
    gb = {"type": "image", "src": "assets/a.png", "anchor": "p1", "rel": "page"}
    imgs = [
        {"id": "g1", "w": 50, "h": 25, "crop": [0.1, 0.2, 0.3, 0.05], "opacity": 0.5, "border": {"c": "#ff0000", "w": 2}},
        {"id": "g2", "w": 50, "h": 25, "effect": "round", "effectLevel": 1, "shadow": True},
        {"id": "g3", "w": 50, "h": 25, "effect": "round"},
        {"id": "g4", "w": 50, "h": 25, "effect": "round", "effectLevel": 3, "crop": [0, 0.333333, 0, 0], "opacity": 0.25},
        {"id": "g5", "w": 30, "h": 60, "effect": "softEdge", "effectLevel": 1, "shadow": {"blur": 10, "color": "#112233"}},
        {"id": "g6", "w": 30, "h": 60, "effect": "softEdge", "border": {"c": "#00ff0080", "w": 1, "dash": "dot"}},
        {"id": "g7", "w": 30, "h": 60, "effect": "softEdge", "effectLevel": 3, "opacity": 0},
        {"id": "g8", "w": 40, "h": 40, "effect": "circle", "crop": [0.25, 0, 0, 0.5], "shadow": True},
        {"id": "g9", "w": 40, "h": 40, "effect": "round", "effectLevel": 2, "opacity": 0.99},
        {"id": "g10", "w": 123.4, "h": 77.7, "effect": "round", "effectLevel": 3, "crop": [0.95, 0, 0, 0]},
        {"id": "g11", "w": 50, "h": 25},
    ]
    for i, o in enumerate(imgs):
        o.update(gb, x=10 + (i % 3) * 60, y=10 + (i // 3) * 65)
    sb = {"type": "shape", "shape": "arrow", "anchor": "p1", "rel": "page", "w": 40, "h": 10, "line": {"c": "#0000ff", "w": 2}}
    heads = {"h1": "start", "h2": "both", "h3": "end", "h4": "none", "h5": None}
    arrows = [{**sb, "id": k, "x": 10 + j * 45, "y": 280, **({"head": h} if h else {})} for j, (k, h) in enumerate(heads.items())]
    arrows.append({**sb, "id": "h6", "x": 10, "y": 260, "flip": True, "head": "start"})
    d["objects"] = imgs + arrows
    e = P.validate(P.normalize(M.deep(d)))
    check("페이지 왕복 문서 검사 통과", e is None, e)
    nd, _, warn = D.read(X.build(d, images=F.IMGS), images=True, doc_id="r", title="r")
    check("가져온 페이지 문서 page_doc 검사 통과(normalize 뒤)", P.validate(P.normalize(M.deep(nd))) is None, P.validate(P.normalize(M.deep(nd))))
    got_i = [o for o in nd.get("objects", []) if o["type"] == "image"]
    got_s = [o for o in nd.get("objects", []) if o["type"] == "shape"]
    check("그림 11개 · 화살표/선 6개", len(got_i) == len(imgs) and len(got_s) == len(arrows), (len(got_i), len(got_s)))
    for a, b in zip(imgs, got_i):
        same_props(f"DOCX {a['id']}", a, b)
        bw = {**a["border"], "c": a["border"]["c"].upper()} if a.get("border") else None  # 테두리 되읽기(0.26.66 - shape_style.border_from_ln · 색은 대문자 · 투명도 끝 두 자리 그대로)
        check(f"DOCX {a['id']} 테두리 {bw}", b.get("border") == bw, b.get("border"))
    want = {"h1": ("arrow", "start"), "h2": ("arrow", "both"), "h3": ("arrow", None), "h4": ("line", None), "h5": ("arrow", None), "h6": ("arrow", "start")}
    for a, b in zip(arrows, got_s):
        w = want[a["id"]]
        check(f"DOCX {a['id']} head {a.get('head')} → {w[0]} · head {w[1]}", (b["shape"], b.get("head")) == w, (b["shape"], b.get("head")))
    check("DOCX h6 뒤집기 유지", got_s[-1].get("flip") is True, got_s[-1])

    # 역계산 단위
    check("effect_from_geom 우리 값 아님(adj 25000 · 50×25mm) → None", S.effect_from_geom("roundRect", 25000, 189, 94.5) is None)
    check("effect_from_geom adj 없음(Word 기본) → None", S.effect_from_geom("roundRect", None, 189, 94.5) is None)
    check("effect_from_geom rect → None · ellipse → circle", S.effect_from_geom("rect", None, 10, 10) is None and S.effect_from_geom("ellipse", None, 10, 10) == ("circle", None))
    check("soft_edge_from_rad 57150/114300/228600 → 1/2/3 · 50000 → None", [S.soft_edge_from_rad(r) for r in (57150, 114300, 228600, 50000)] == [1, 2, 3, None])
    check("crop_from_src_rect 음수(넓히기) → None · 넷 다 0 → None · 빠진 속성 = 0",
          S.crop_from_src_rect({"l": "-5000"}) is None and S.crop_from_src_rect({"l": "0", "t": "0", "r": "0", "b": "0"}) is None and S.crop_from_src_rect({"t": "12345"}) == [0, 0.1235, 0, 0])
    check("head_from_ends", [S.head_from_ends(*x) for x in ((True, True), (True, False), (False, True), (False, False))] == ["both", "start", None, None])
    small = S.effect_from_geom("roundRect", 50000, 30, 30)
    check("알려진 한계: 작은 그림(30px)은 수준 2 · 3 이 같은 adj(50000) → 2(키 없음)로 읽음", small == ("round", None), small)

    # ---- 2. 시트 XLSX
    xb = {"type": "image", "src": F.SRC_X}
    xs = [
        {"id": "i1", "at": "B2", "w": 120, "h": 60, "crop": [0.1, 0.2, 0.3, 0.05], "opacity": 0.4, "border": {"c": "#FF0000", "w": 2}},
        {"id": "i2", "at": "E2", "w": 120, "h": 60, "effect": "round", "effectLevel": 1},
        {"id": "i3", "at": "B8", "w": 120, "h": 60, "effect": "round", "effectLevel": 3, "shadow": True},
        {"id": "i4", "at": "E8", "w": 120, "h": 60, "effect": "softEdge", "effectLevel": 3, "crop": [0, 0, 0.5, 0.25]},
        {"id": "i5", "at": "B14", "w": 120, "h": 60, "effect": "softEdge", "shadow": {"dx": 4}},
        {"id": "i6", "at": "E14", "w": 80, "h": 80, "effect": "circle", "opacity": 0.75},
        {"id": "i7", "at": "H2", "w": 200, "h": 100, "effect": "round"},
        {"id": "i8", "at": "H8", "w": 120, "h": 60},
    ]
    sdoc = {"id": "im11s", "title": "왕복", "kind": "sheet", "slides": [], "sheets": [{"id": "t1", "name": "탭", "cells": {"A1": "값"},
            "drawings": [{**xb, **o} for o in xs] + [{"type": "shape", "id": "s1", "shape": "arrow", "at": "K2", "w": 100, "h": 0, "head": "both"}]}]}
    check("시트 왕복 문서 검사 통과", SD.validate(M.deep(sdoc)) is None, SD.validate(M.deep(sdoc)))
    with tmpfiles.temp_dir("im11r") as t:
        p = XL.export(sdoc, Path(t) / "r.xlsx", macros=False)
        sd2, sw = SI.to_doc("im11s", "r", p, Path(t) / "ws")
    check("가져온 시트 문서 sheet_doc 검사 통과", SD.validate(M.deep(sd2)) is None, SD.validate(M.deep(sd2)))
    gx = [o for o in sd2["sheets"][0].get("drawings", []) if o.get("type") == "image"]
    check("시트 그림 8개", len(gx) == len(xs), len(gx))
    for a, b in zip(xs, gx):
        same_props(f"XLSX {a['id']}", a, b, shadow=False)
        bw = {**a["border"], "c": a["border"]["c"].upper()} if a.get("border") else None  # 테두리 되읽기(0.26.66 - _pic_props → shape_style.border_from_ln)
        check(f"XLSX {a['id']} 테두리 {bw} · 그림자 가져오지 않음(범위 밖 · 전과 같음)", b.get("border") == bw and "shadow" not in b, b)


def part_gradient():
    """⓪ 그라데이션 채움(5e4987f · 원본 s1_check.py) - gradient · check_fill · 시트 도형 검사 · grad_fill_xml · XLSX _shape_sp"""
    ss, sheet_doc, export_xlsx = S, SD, XL
    
    def eq(name, got, want):
        check(name, got == want, f"{got!r} != {want!r}")
    
    G = {"gradient": {"angle": 90, "stops": ["#FF0000", "#0000FF80"]}}
    eq("정지점(고른 간격)", ss.gradient(G), (90.0, [(0.0, "#FF0000"), (1.0, "#0000FF80")]))
    eq("위치 정지점 · 각도 정리", ss.gradient({"gradient": {"angle": 450, "stops": [[1, "#111111"], [0, "#222222"]]}}), (90.0, [(0.0, "#222222"), (1.0, "#111111")]))
    eq("정지점 하나는 틀림", ss.gradient({"gradient": {"angle": 0, "stops": ["#111111"]}}), None)
    ok = lambda c: bool(sheet_doc._COLOR.match(c))  # noqa: E731
    eq("검사 - 그라데이션", ss.check_fill(G, ok), None)
    eq("검사 - 단색", ss.check_fill("#FFFFFF", ok), None)
    eq("검사 - 틀린 색", ss.check_fill({"gradient": {"angle": 0, "stops": ["red", "#000000"]}}, ok) is not None, True)
    eq("검사 - 모르는 키", ss.check_fill({"gradient": {"angle": 0, "stops": ["#000000", "#FFFFFF"]}, "alpha": 0.5}, ok) is not None, True)
    eq("검사 - bool 각도", ss.check_fill({"gradient": {"angle": True, "stops": ["#000000", "#FFFFFF"]}}, ok) is not None, True)
    base = {"id": "s1", "type": "shape", "shape": "rect", "at": "B2", "w": 120, "h": 60}
    eq("시트 도형 - 그라데이션 받음", sheet_doc.check_shape({**base, "fill": G}, "시트"), None)
    eq("시트 도형 - 단색 받음", sheet_doc.check_shape({**base, "fill": "#FFFFFF"}, "시트"), None)
    eq("시트 도형 - 토큰은 거절(전과 같다)", sheet_doc.check_shape({**base, "fill": "accent"}, "시트") is not None, True)
    eq("시트 선 - 채움 거절(전과 같다)", sheet_doc.check_shape({"id": "l", "type": "shape", "shape": "line", "at": "B2", "w": 10, "h": 0, "fill": G}, "시트") is not None, True)
    xml = ss.grad_fill_xml(90, [(0, "FF0000", ""), (1, "0000FF", '<a:alpha val="50196"/>')])
    eq("DrawingML", xml, '<a:gradFill rotWithShape="1"><a:gsLst><a:gs pos="0"><a:srgbClr val="FF0000"/></a:gs><a:gs pos="100000"><a:srgbClr val="0000FF"><a:alpha val="50196"/></a:srgbClr></a:gs></a:gsLst><a:lin ang="5400000" scaled="0"/></a:gradFill>')
    block = ('<xdr:sp><xdr:spPr><a:xfrm><a:off x="0" y="0"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:solidFill><a:srgbClr val="FF0000"/></a:solidFill>'
             '<a:ln w="9525"><a:solidFill><a:srgbClr val="333333"/></a:solidFill></a:ln></xdr:spPr></xdr:sp>')
    out = export_xlsx._shape_sp(block, {**base, "fill": G})
    eq("XLSX - 채움이 그라데이션으로 · 선은 그대로", ("<a:gradFill" in out, out.count("<a:solidFill>"), '<a:alpha val="50000"/>' in out), (True, 1, True))
    out2 = export_xlsx._shape_sp(block, {**base, "fill": "#FF000080"})
    eq("XLSX - 단색 투명도는 전과 같다", ("<a:gradFill" in out2, '<a:srgbClr val="FF0000"><a:alpha val="50196"/></a:srgbClr>' in out2), (False, True))


def part_border():
    """⓪ 그림 테두리(d908d13 · 원본 s2_check.py - 고치기 전 출력과의 대조는 뺌) - check_line · page_doc/sheet_doc border · DOCX a:ln"""
    shape_style, page_doc, sheet_doc, export_docx = S, P, SD, X
    
    def ok(c, m):
        check(m, c)
    
    # check_line
    hexok = lambda c: c.startswith("#")  # noqa: E731
    for v in ({}, {"w": 1}, {"c": "#ff0000", "w": 20, "dash": "dot"}, {"w": 0.25, "dash": "solid"}, {"c": "#33333380", "dash": "dash"}):
        ok(shape_style.check_line(v, hexok) is None, f"받음 {v}")
    for v in (None, [], "solid", {"w": 0}, {"w": 21}, {"w": True}, {"w": "1"}, {"dash": "double"}, {"c": 3}, {"c": "red"}, {"x": 1}, {"w": 1, "color": "#000"}):
        ok(isinstance(shape_style.check_line(v, hexok), str), f"거절 {v}")

    # page_doc
    doc = page_doc.new_page("t1", "제목")
    aid = doc["blocks"][0]["id"]
    img = {"id": "o1", "type": "image", "src": "a.png", "anchor": aid, "x": 10, "y": 10, "w": 40, "h": 30}
    shp = {"id": "o2", "type": "shape", "shape": "rect", "anchor": aid, "x": 10, "y": 10, "w": 40, "h": 30}


    def pv(o):
        d = copy.deepcopy(doc)
        d["objects"] = [o]
        return page_doc.validate(d)


    ok(pv(img) is None, "page 그림 테두리 없음")
    for b in ({"w": 1}, {"c": "accent", "w": 2, "dash": "dash"}, {"c": "#ff000080", "w": 0.5, "dash": "dot"}):
        ok(pv({**img, "border": b}) is None, f"page 받음 {b}")
    for b in ({"w": 0}, {"w": 30}, {"dash": "wave"}, {"w": 1, "k": 1}, "solid", {"c": ""}):
        e = pv({**img, "border": b})
        ok(isinstance(e, str) and "border" in e, f"page 거절 {b} → {e}")
    e = pv({**shp, "border": {"w": 1}})
    ok(isinstance(e, str) and "border" in e, f"page 도형 border 거절 → {e}")
    ok(pv(shp) is None, "page 도형 그대로")

    # sheet_doc
    def sv(d):
        return sheet_doc.validate({"sheets": [{"id": "s1", "name": "탭", "drawings": [d]}]})


    simg = {"type": "image", "id": "img1", "src": "a.png", "at": "B2", "w": 100, "h": 50}
    ok(sv(simg) is None, "sheet 그림 테두리 없음")
    ok(sv({**simg, "border": {"c": "#00ff0080", "w": 2, "dash": "dash"}}) is None, "sheet 그림 테두리 받음")
    legacy = {k: v for k, v in simg.items() if k != "type"}
    ok(sv({**legacy, "border": {"w": 1}}) is None, "sheet type 없는 그림 받음")
    for b in ({"c": "accent"}, {"w": 0}, {"dash": "x"}, {"w": 1, "z": 2}, []):
        e = sv({**simg, "border": b})
        ok(isinstance(e, str) and "border" in e, f"sheet 거절 {b} → {e}")
    ok(isinstance(sv({**legacy, "border": {"w": 99}}), str), "sheet type 없는 그림 거절")
    e = sv({"type": "shape", "id": "s1", "shape": "rect", "at": "A1", "w": 10, "h": 10, "border": {"w": 1}})
    ok(isinstance(e, str) and "border" in e, f"sheet 도형 border 거절 → {e}")
    ok(sv({"type": "shape", "id": "s1", "shape": "rect", "at": "A1", "w": 10, "h": 10}) is None, "sheet 도형 그대로")

    # DOCX 조각
    PNG = (b"\x89PNG\r\n\x1a\n" + b"0" * 20, 10, 10)


    def frag(mod, o):
        ctx = mod.Ctx(images={"a.png": PNG})
        return mod._object_image(o, ctx)


    x = frag(export_docx, {**img, "border": {"w": 2, "dash": "dot", "c": "#ff000080"}, "shadow": True})
    want = '<a:ln w="25400"><a:solidFill><a:srgbClr val="FF0000"><a:alpha val="50196"/></a:srgbClr></a:solidFill><a:prstDash val="sysDot"/></a:ln>'
    ok(want in x, "a:ln 들어감(굵기 · 색 · 투명도 · 점선)")
    ok(x.index("<a:xfrm") < x.index("<a:prstGeom") < x.index("<a:ln ") < x.index("<a:effectLst>") < x.index("</pic:spPr>"), "순서 xfrm → prstGeom → ln → effectLst")
    x2 = frag(export_docx, {**img, "border": {"w": 1}})
    ok('<a:ln w="12700"><a:solidFill><a:srgbClr val="333333"/></a:solidFill></a:ln>' in x2, "기본 검정 실선 1pt")
    x3 = frag(export_docx, {**img, "border": {"w": 1, "c": "accent", "dash": "dash"}})
    ok('<a:srgbClr val="C8553D"/></a:solidFill><a:prstDash val="dash"/>' in x3, "토큰 색 · 긴 점선")


for _part in (part_gradient, part_border, part_crop, part_opacity, part_head, part_roundtrip):
    print(f"== {_part.__doc__.split(' - ')[0]}")
    _part()
print(f"요약: {N[1]}/{N[0]} 통과")
sys.exit(0 if N[0] == N[1] else 1)
