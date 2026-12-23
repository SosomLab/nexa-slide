# -*- coding: utf-8 -*-
"""개체 링크(0.26.61) 시험 - 페이지 · 시트의 그림 · 도형 link(슬라이드 요소 link 와 같은 표기) 거르기 · 형식 검사 · DOCX 내보내기/가져오기 왕복.
보는 것: shape_style.link_safe · check_link · link_from_rel(화면 nexa-shape.js linkSafe 와 같은 규칙) · page_doc · sheet_doc 검사(javascript: · 선 거절) ·
  DOCX = 도형 · 그림의 wp:docPr 안 a:hlinkClick + document.xml.rels 의 hyperlink 관계(주소 External · 문서 안 "#책갈피") · 문서 안 대상은 책갈피로 감싼다 ·
  다시 가져오면 같은 link · 링크 없는 문서는 전과 같은 글(docPr 닫힌 요소).
XLSX 내보내기 · 시트 그림 가져오기(_pic_link)는 작업 공간 · 임시 폴더가 필요해 xlsx_obj_link_test.py 에 따로. 서버 · Office · 임시 폴더 · 작업 공간 없음.
  python studio/tests/obj_link_test.py"""
import io
import re
import struct
import sys
import zipfile
import zlib
from pathlib import Path
from xml.etree import ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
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


# ---- 1. 거르기(화면 nexa-shape.js linkSafe 와 같은 규칙)
cases = {"https://a.example/x?y=1": "https://a.example/x?y=1", " http://a.b ": "http://a.b", "mailto:a@b.c": "mailto:a@b.c", "#intro": "#intro", "#Sheet2!A1": "#Sheet2!A1",
         "www.a.com": "https://www.a.com", "javascript:alert(1)": None, "JavaScript:x": None, "data:text/html,x": None, "file:///c:/x": None, "C:\\x.txt": None,
         "#": None, "": None, "  ": None, "http://a\nb": None, "https:": None, 3: None, None: None}
check("link_safe - 주소(http(s) · mailto) · #대상 · www. 에 https:// · 그 밖(javascript: · data: · file: · 경로 · 제어 문자 · 빈 값)은 None",
      {repr(k): SS.link_safe(k) for k in cases} == {repr(k): v for k, v in cases.items()}, {repr(k): SS.link_safe(k) for k in cases})
check("check_link - 저장 꼴은 거른 값 그대로만(앞뒤 공백 · www. · javascript: 은 까닭)",
      [SS.check_link(v, "w") is None for v in ("https://a.b", "#x", " https://a.b", "www.a.com", "javascript:x", 5)] == [True, True, False, False, False, False])
check("link_from_rel - #… 는 TargetMode 와 무관 · 밖 주소는 External + http(s)/mailto 만",
      [SS.link_from_rel("#Sheet2!A1", False), SS.link_from_rel("#bm", True), SS.link_from_rel("https://a.b", True), SS.link_from_rel("https://a.b", False), SS.link_from_rel("file:///x", True),
       SS.link_from_rel("javascript:x", True), SS.link_from_rel(None, True)] == ["#Sheet2!A1", "#bm", "https://a.b", None, None, None, None])
js = (Path(__file__).resolve().parents[1] / "nexa-shape.js").read_text(encoding="utf-8")
check("화면 규칙과 같은 글 - nexa-shape.js linkSafe 의 정규식(제어 문자 · www. · http(s)/mailto) · 최대 2000",
      all(s in js for s in ("/[\\u0000-\\u001f\\u007f]/", "/^www\\.\\S/i", "/^(https?:|mailto:)\\S/i", "const LINK_MAX = 2000;")) and SS.LINK_MAX == 2000)

# ---- 2. 형식 검사 - 페이지 개체 · 시트 도형 · 그림
def page_with(objs):
    d = P.new_page("l", "링크")
    d["blocks"] = [{"id": "p1", "type": "p", "runs": [{"t": "첫 문단"}]}, {"id": "h1", "type": "p", "style": "h1", "runs": [{"t": "제목 하나"}]},
                   {"id": "p3", "type": "p", "bm": "intro", "runs": [{"t": "책갈피 문단"}]}]
    d["objects"] = objs
    return d


IMG = {"id": "g1", "type": "image", "src": "assets/a.png", "anchor": "p1", "rel": "page", "x": 30, "y": 40, "w": 50, "h": 25}
RECT = {"id": "s1", "type": "shape", "shape": "rect", "anchor": "p1", "x": 10, "y": 10, "w": 40, "h": 20}
LINE = {"id": "l1", "type": "shape", "shape": "line", "anchor": "p1", "x": 10, "y": 80, "w": 40, "h": 0}
check("page_doc - 그림 · 도형 link(주소 · #대상) 통과 · javascript: · 앞뒤 공백 · 선의 link 는 거절",
      [P.validate(P.normalize(page_with([{**IMG, "link": "https://a.b"}, {**RECT, "link": "#intro"}]))) is None,
       bool(P.validate(P.normalize(page_with([{**IMG, "link": "javascript:alert(1)"}])))), bool(P.validate(P.normalize(page_with([{**RECT, "link": " https://a.b"}])))),
       bool(P.validate(P.normalize(page_with([{**LINE, "link": "https://a.b"}]))))] == [True, True, True, True],
      P.validate(P.normalize(page_with([{**IMG, "link": "https://a.b"}, {**RECT, "link": "#intro"}]))))
check("page_doc.link_targets - 개체의 #제목 문단 id 도 책갈피 대상(_Ref_ 이름) · #책갈피 는 그 이름",
      P.link_targets(page_with([{**RECT, "link": "#h1"}, {**IMG, "link": "#intro"}])) == {"p3": "intro", "h1": "_Ref_h1"}, P.link_targets(page_with([{**RECT, "link": "#h1"}])))


def sheet_with(drs):
    return {"kind": "sheet", "id": "s", "title": "s", "sheets": [{"id": "t1", "name": "Sheet1", "cells": {}, "drawings": drs}]}


SIMG = {"type": "image", "id": "im1", "src": "assets/a.png", "at": "B2", "dx": 0, "dy": 0, "w": 100, "h": 50}
SRECT = {"type": "shape", "id": "sh1", "shape": "rect", "at": "B5", "w": 100, "h": 50}
SLINE = {"type": "shape", "id": "ln1", "shape": "line", "at": "B9", "w": 100, "h": 0}
vs = lambda drs: SD.validate(sheet_with(drs))  # noqa: E731
check("sheet_doc - 그림 · 도형 link 통과(#탭!A1 · 주소) · javascript: · 선의 link 거절",
      [vs([{**SIMG, "link": "#Sheet1!A1"}, {**SRECT, "link": "mailto:a@b.c"}]) is None, bool(vs([{**SIMG, "link": "javascript:x"}])), bool(vs([{**SRECT, "link": "vbscript:x"}])),
       bool(vs([{**SLINE, "link": "https://a.b"}]))] == [True, True, True, True], vs([{**SIMG, "link": "#Sheet1!A1"}, {**SRECT, "link": "mailto:a@b.c"}]))

# ---- 3. DOCX 내보내기 - a:hlinkClick + 관계
IMGS = {"assets/a.png": (png(4, 2), 400, 200)}
doc = page_with([{**IMG, "link": "https://a.example/x?y=1&z=2"}, {**RECT, "link": "#intro"}, {**RECT, "id": "s2", "y": 40, "link": "#h1"},
                 {**RECT, "id": "s3", "y": 60, "link": "#없는곳"}, {**RECT, "id": "s4", "y": 90}])
data = X.build(doc, images=IMGS)
z = zipfile.ZipFile(io.BytesIO(data))
dx = z.read("word/document.xml").decode("utf-8")
rels = {r.get("Id"): (r.get("Target"), r.get("TargetMode")) for r in ET.fromstring(z.read("word/_rels/document.xml.rels")) if r.get("Type", "").endswith("/hyperlink")}
docprs = re.findall(r"<wp:docPr [^>]*?(?:/>|>.*?</wp:docPr>)", dx)
hl = {m.group(1): m.group(2) for m in re.finditer(r'<wp:docPr id="\d+" name="([^"]+)"[^>]*><a:hlinkClick xmlns:r="[^"]+" r:id="(rId\d+)"/></wp:docPr>', dx)}
targets = sorted(rels[r][0] for r in hl.values() if r in rels)
check("DOCX - 링크 개체 3개(그림 주소 · 도형 #책갈피 · 도형 #제목)만 docPr 안 a:hlinkClick · 없는 대상 · 링크 없는 도형은 닫힌 docPr",
      len(docprs) == 5 and len(hl) == 3 and sum(1 for d in docprs if d.endswith("/>")) == 2, (docprs, hl))
check("DOCX - 관계 hyperlink: 주소(External · & 는 &amp; 로 적혀 원래 글로 읽힘) · #intro · #_Ref_h1(External)",
      targets == ["#_Ref_h1", "#intro", "https://a.example/x?y=1&z=2"] and all(rels[r][1] == "External" for r in hl.values()), rels)
check("DOCX - 문서 안 대상 문단은 책갈피로 감싼다(intro · _Ref_h1)", 'w:name="intro"' in dx and 'w:name="_Ref_h1"' in dx)
plain = zipfile.ZipFile(io.BytesIO(X.build(page_with([IMG, RECT]), images=IMGS))).read("word/document.xml").decode("utf-8")
check("DOCX - 링크 없는 문서는 hlinkClick · 개체 책갈피 없음(전과 같은 글)", "hlinkClick" not in plain and "_Ref_" not in plain)

# ---- 4. DOCX 가져오기 - 같은 link 로 돌아온다
back, _, warns = I.read(data, doc_id="lb", title="링크")
bo = sorted(back.get("objects") or [], key=lambda o: (o.get("type") != "image", o["y"]))
links = [o.get("link") for o in bo]
check("DOCX 왕복 - 그림 주소 · 도형 #intro · #제목(_Ref_h1 책갈피로) · 없는 대상 · 없음 → 형식 검사 통과",
      links[0] == "https://a.example/x?y=1&z=2" and links[1] == "#intro" and isinstance(links[2], str) and links[2].startswith("#") and links[3:] == [None, None]
      and P.validate(P.normalize(back)) is None, (links, warns))
tgt = links[2][1:] if isinstance(links[2], str) else ""
check("DOCX 왕복 - #제목 링크가 가리키는 책갈피는 가져온 문서의 '제목 하나' 문단", (P.ref_target(back, tgt) or {}).get("runs", [{}])[0].get("t") == "제목 하나", tgt)
zb = io.BytesIO()  # 관계 주소만 javascript: 로 바꾼 문서(다른 도구가 만든 나쁜 링크)
with zipfile.ZipFile(io.BytesIO(data)) as zi, zipfile.ZipFile(zb, "w") as zo:
    for it in zi.infolist():
        b = zi.read(it.filename)
        if it.filename == "word/_rels/document.xml.rels":
            b = b.replace(b"https://a.example/x?y=1&amp;z=2", b"javascript:alert(1)")
        zo.writestr(it, b)
ev, _, _ = I.read(zb.getvalue(), doc_id="ev", title="ev")
check("DOCX 가져오기 - javascript: 관계의 그림 링크는 버린다", all(o.get("link") != "javascript:alert(1)" for o in ev.get("objects") or []) and
      not [o for o in ev.get("objects") or [] if o.get("type") == "image" and o.get("link")], [o.get("link") for o in ev.get("objects") or []])

print(f"{'실패' if fails else '통과'} {n - len(fails)}/{n}")
sys.exit(1 if fails else 0)
