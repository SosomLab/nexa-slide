# -*- coding: utf-8 -*-
"""export_docx.py 시험 - 만든 .docx 의 구조(zip 안의 XML)를 본다.  python studio/tests/page_docx_test.py
Word 로 실제로 여는 검증은 따로(tests/docx_open_check.ps1 - Word 가 있을 때)."""
import io
import struct
import sys
import zipfile
import zlib
from pathlib import Path
from xml.etree import ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import export_docx as X  # noqa: E402
import page_doc as P  # noqa: E402

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
fails, n = [], 0


def check(name, ok, got=None):
    global n
    n += 1
    if not ok:
        fails.append(name)
        print(f"FAIL {name}" + (f" - {got!r}" if got is not None else ""))


def png(w, h):
    """아주 작은 PNG(단색) - 그림 넣기 시험용."""
    raw = b"".join(b"\x00" + b"\xcc\x55\x3d" * w for _ in range(h))
    chunk = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)  # noqa: E731
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b"")


sys.stdout.reconfigure(encoding="utf-8", errors="replace")
L = lambda i, kind, lv=0, **kw: {"id": i, "type": "p", "list": {"kind": kind, "level": lv, **kw}, "runs": [{"t": i}]}  # noqa: E731
doc = P.normalize({"id": "d1", "title": "시험 <문서> & 제목", "kind": "page",
                   "page": {"size": "A4", "orient": "landscape", "margin": {"t": 20, "r": 15, "b": 20, "l": 15},
                            "header": {"blocks": [{"id": "hd1", "type": "p", "align": "right", "runs": [{"t": "머리말 글"}]}]}, "number": {"show": True, "pos": "footer-center"}},
                   "blocks": [
                       {"id": "b1", "type": "p", "style": "h1", "runs": [{"t": "제목 & <꺾쇠>"}]},
                       {"id": "b2", "type": "p", "align": "justify", "indent": 10, "runs": [
                           {"t": "보통 "}, {"t": "굵게", "b": True}, {"t": "기울임", "i": True}, {"t": "밑줄", "u": "double"}, {"t": "취소", "s": True},
                           {"t": "색", "c": "accent"}, {"t": "형광", "hl": "#ffff00"}, {"t": "2", "sup": True}, {"t": "크게", "size": 14, "font": "mono"},
                           {"t": "링크", "link": "https://example.com/?a=1&b=2"}, {"t": "漢字", "ruby": "한자"}, {"t": "줄\n바꿈\t탭"}]},
                       L("n1", "number"), L("n2", "number"), L("n3", "number", 1),
                       {"id": "mid", "type": "p", "runs": [{"t": "사이 문단"}]},
                       L("n4", "number"), L("u1", "bullet"), L("u2", "bullet", 1), L("c1", "check"), L("c2", "check", done=True),
                       {"id": "t1", "type": "table", "cols": [30, 30, 40], "rows": [
                           {"id": "r1", "head": True, "cells": [{"id": "c11", "blocks": [{"id": "p11", "type": "p", "runs": [{"t": "머리 1"}]}]}, {"id": "c12", "colspan": 2, "blocks": [{"id": "p12", "type": "p", "runs": [{"t": "머리 2-3"}]}]}]},
                           {"id": "r2", "cells": [{"id": "c21", "rowspan": 2, "fill": "#eeeeee", "border": {"left": "none", "bottom": "thick"}, "blocks": [{"id": "p21", "type": "p", "runs": [{"t": "세로 병합"}]}]}, {"id": "c22", "blocks": []}, {"id": "c23", "valign": "middle", "border": {"top": "thick", "right": "thick", "bottom": "none", "left": "none"}, "blocks": [{"id": "p23", "type": "p", "runs": [{"t": "가"}]}]}]},
                           {"id": "r3", "cells": [{"id": "c32", "blocks": [{"id": "p32", "type": "p", "runs": [{"t": "나"}]}]}]}]},
                       {"id": "im1", "type": "image", "src": "assets/a.png", "w": 60, "caption": "그림 설명"},
                       {"id": "im2", "type": "image", "src": "assets/none.png"},
                       {"id": "br1", "type": "break"},
                       {"id": "b9", "type": "p", "runs": [{"t": "둘째 쪽"}]},
                   ]})
check("시험 문서 형식", P.validate(doc) is None, P.validate(doc))
data = X.build(doc, images={"assets/a.png": (png(4, 2), 400, 200)})
z = zipfile.ZipFile(io.BytesIO(data))
names = set(z.namelist())
check("zip 안의 부분", {"[Content_Types].xml", "_rels/.rels", "word/document.xml", "word/styles.xml", "word/numbering.xml", "word/settings.xml", "word/_rels/document.xml.rels",
                    "word/header1.xml", "word/footer1.xml", "word/media/image1.png", "docProps/core.xml"} <= names, sorted(names))
trees = {}
for nm in names:
    if nm.endswith(".xml") or nm.endswith(".rels"):
        try:
            trees[nm] = ET.fromstring(z.read(nm))
        except ET.ParseError as e:
            check(f"XML 형식 {nm}", False, str(e))
check("XML 모두 읽힘", len(trees) == len([x for x in names if x.endswith(('.xml', '.rels'))]))
d = trees["word/document.xml"]
body = d.find(f"{W}body")
kids = list(body)
check("본문의 마지막은 구역 속성", kids[-1].tag == f"{W}sectPr")
sect = kids[-1]
pg, mar = sect.find(f"{W}pgSz"), sect.find(f"{W}pgMar")
check("용지 - A4 가로(twip)", (pg.get(f"{W}w"), pg.get(f"{W}h"), pg.get(f"{W}orient")) == ("16838", "11906", "landscape"), dict(pg.attrib))
check("여백(twip)", (mar.get(f"{W}top"), mar.get(f"{W}left")) == ("1134", "850"), dict(mar.attrib))
check("머리말·꼬리말 참조", len(sect.findall(f"{W}headerReference")) == 1 and len(sect.findall(f"{W}footerReference")) == 1)
paras = [k for k in kids if k.tag == f"{W}p"]
p1 = paras[0]
check("제목 문단 - 스타일·글 이스케이프", p1.find(f"{W}pPr/{W}pStyle").get(f"{W}val") == "Heading1" and "".join(t.text for t in p1.iter(f"{W}t")) == "제목 & <꺾쇠>")
p2 = paras[1]
ppr = p2.find(f"{W}pPr")
check("문단 - 양쪽 정렬·들여쓰기", ppr.find(f"{W}jc").get(f"{W}val") == "both" and ppr.find(f"{W}ind").get(f"{W}left") == "567", ET.tostring(ppr, encoding="unicode"))
x2 = ET.tostring(p2, encoding="unicode")
for label, frag in (("굵게", "<ns0:b />"), ("기울임", "<ns0:i />"), ("이중 밑줄", 'ns0:val="double"'), ("취소선", "<ns0:strike />"), ("색 토큰", 'ns0:val="C8553D"'),
                    ("형광(Word 형광 16색 = w:highlight)", 'ns0:val="yellow"'), ("위 첨자", 'ns0:val="superscript"'), ("크기 14pt", '<ns0:sz ns0:val="28" />'), ("글꼴", "Consolas"),
                    ("윗주", "<ns0:ruby>"), ("줄바꿈", "<ns0:br />"), ("탭", "<ns0:tab />")):
    check(f"글 조각 - {label}", frag in x2, x2[:0])
link = p2.find(f"{W}hyperlink")
rels = {r.get("Id"): r for r in trees["word/_rels/document.xml.rels"]}
check("링크 - 바깥 관계", link is not None and rels[link.get(f"{R}id")].get("Target") == "https://example.com/?a=1&b=2" and rels[link.get(f"{R}id")].get("TargetMode") == "External")
check("윗주 - 위 글·바탕 글", [t.text for t in p2.find(f".//{W}ruby/{W}rt").iter(f"{W}t")] == ["한자"] and [t.text for t in p2.find(f".//{W}ruby/{W}rubyBase").iter(f"{W}t")] == ["漢字"])
num = lambda p: (p.find(f"{W}pPr/{W}numPr/{W}numId").get(f"{W}val"), p.find(f"{W}pPr/{W}numPr/{W}ilvl").get(f"{W}val")) if p.find(f"{W}pPr/{W}numPr") is not None else None  # noqa: E731
by = {"".join(t.text or "" for t in p.iter(f"{W}t")): p for p in paras}
ids = {k: num(by[k]) for k in ("n1", "n2", "n3", "n4", "u1", "u2", "c1", "c2", "사이 문단")}
check("목록 - 이어진 번호는 같은 인스턴스, 끊기면 새 인스턴스", ids["n1"][0] == ids["n2"][0] == ids["n3"][0] != ids["n4"][0] and ids["n3"][1] == "1" and ids["사이 문단"] is None, ids)
check("목록 - 글머리·확인란·끝낸 확인란", (ids["u1"], ids["u2"], ids["c1"], ids["c2"]) == (("1", "0"), ("1", "1"), ("3", "0"), ("4", "0")), ids)
nb = trees["word/numbering.xml"]
nums = {x.get(f"{W}numId"): x for x in nb.findall(f"{W}num")}
check("번호 정의 - 쓰인 인스턴스가 모두 있다·다시 시작", all(v[0] in nums for v in ids.values() if v) and len(nums[ids["n4"][0]].findall(f"{W}lvlOverride")) == 9, sorted(nums))
abs2 = [x for x in nb.findall(f"{W}abstractNum") if x.get(f"{W}abstractNumId") == "2"][0]
check("번호 꼴 - 1. a. i. 돌려 쓰기", [lv.find(f"{W}numFmt").get(f"{W}val") for lv in abs2.findall(f"{W}lvl")][:4] == ["decimal", "lowerLetter", "lowerRoman", "decimal"])
tbl = body.find(f"{W}tbl")
rows = tbl.findall(f"{W}tr")
grid = [int(g.get(f"{W}w")) for g in tbl.find(f"{W}tblGrid")]
check("표 - 열 3개·너비 비율 3:3:4", len(grid) == 3 and abs(grid[2] / grid[0] - 4 / 3) < 0.01, grid)
check("표 - 머리글 행 반복", rows[0].find(f"{W}trPr/{W}tblHeader") is not None and rows[1].find(f"{W}trPr") is None)
c = lambda r, k: rows[r].findall(f"{W}tc")[k].find(f"{W}tcPr")  # noqa: E731
check("표 - 가로 병합", c(0, 1).find(f"{W}gridSpan").get(f"{W}val") == "2" and len(rows[0].findall(f"{W}tc")) == 2)
check("표 - 세로 병합(시작·이어짐)", c(1, 0).find(f"{W}vMerge").get(f"{W}val") == "restart" and c(2, 0).find(f"{W}vMerge") is not None and c(2, 0).find(f"{W}vMerge").get(f"{W}val") is None and len(rows[2].findall(f"{W}tc")) == 3, [len(r.findall(f"{W}tc")) for r in rows])
check("표 - 칸 채움·세로 정렬·머리 음영", c(1, 0).find(f"{W}shd").get(f"{W}fill") == "EEEEEE" and c(1, 2).find(f"{W}vAlign").get(f"{W}val") == "center" and c(0, 0).find(f"{W}shd").get(f"{W}fill") == "F0F0F0")
_bd = lambda r, k: {e.tag.split("}")[1]: (e.get(f"{W}val"), e.get(f"{W}sz")) for e in (c(r, k).find(f"{W}tcBorders") if c(r, k).find(f"{W}tcBorders") is not None else [])}  # noqa: E731
check("표 - 칸 테두리(PG-123): none = nil · thick = single sz 12 · 적지 않은 변·칸은 없음", _bd(1, 0) == {"left": ("nil", None), "bottom": ("single", "12")} and _bd(1, 2) == {"top": ("single", "12"), "left": ("nil", None), "bottom": ("nil", None), "right": ("single", "12")} and c(0, 0).find(f"{W}tcBorders") is None and c(1, 1).find(f"{W}tcBorders") is None, [_bd(1, 0), _bd(1, 2)])
_ord = lambda r, k: [e.tag.split("}")[1] for e in c(r, k)]  # noqa: E731
check("표 - tcPr 순서(tcW → gridSpan → vMerge → tcBorders → shd → vAlign)", _ord(1, 0) == ["tcW", "vMerge", "tcBorders", "shd"] and _ord(1, 2) == ["tcW", "tcBorders", "vAlign"]
      and [x.tag.split("}")[1] for x in c(1, 2).find(f"{W}tcBorders")] == ["top", "left", "bottom", "right"], [_ord(1, 0), _ord(1, 2)])
check("표 - 모든 칸이 문단으로 끝난다", all(list(tc)[-1].tag == f"{W}p" for tc in tbl.iter(f"{W}tc")))
xml = z.read("word/document.xml").decode("utf-8")
check("그림 - 글자처럼 넣기·크기(60mm, 2:1)", 'r:embed="' in xml and '<wp:extent cx="2160000" cy="1080000"/>' in xml, xml[xml.find("<wp:extent"):][:60])
check("그림 - 캡션·없는 그림 표시", "그림 설명" in xml and "[그림 없음: assets/none.png]" in xml)
check("쪽 나누기", '<w:br w:type="page"/>' in xml)
check("머리말 글·꼬리말 쪽 번호", "머리말 글" in z.read("word/header1.xml").decode("utf-8") and " PAGE " in z.read("word/footer1.xml").decode("utf-8"))
st = trees["word/styles.xml"]
styles = {s.get(f"{W}styleId"): s for s in st.findall(f"{W}style")}
check("스타일 - 본문이 기본, 제목은 상속·개요 수준", styles["Normal"].get(f"{W}default") == "1" and styles["Heading1"].find(f"{W}basedOn").get(f"{W}val") == "Normal"
      and styles["Heading2"].find(f"{W}basedOn").get(f"{W}val") == "Heading1" and styles["Heading2"].find(f"{W}pPr/{W}outlineLvl").get(f"{W}val") == "1"
      and styles["Heading1"].find(f"{W}name").get(f"{W}val") == "heading 1", sorted(styles))
sp = styles["Normal"].find(f"{W}pPr/{W}spacing")
check("스타일 - 줄 간격 1.6·문단 뒤 6pt·크기 10.5pt", (sp.get(f"{W}line"), sp.get(f"{W}after")) == ("384", "120") and styles["Normal"].find(f"{W}rPr/{W}sz").get(f"{W}val") == "21", dict(sp.attrib))
check("스타일 - 제목 다음은 본문", styles["Heading1"].find(f"{W}next").get(f"{W}val") == "Normal")
ct = z.read("[Content_Types].xml").decode("utf-8")
check("콘텐츠 종류 - png·머리말·꼬리말", 'Extension="png"' in ct and "header1.xml" in ct and "footer1.xml" in ct)
check("문서 정보 - 제목 이스케이프", "시험 &lt;문서&gt; &amp; 제목" in z.read("docProps/core.xml").decode("utf-8"))
used = set(__import__("re").findall(r'r:(?:id|embed)="(rId\d+)"', xml + z.read("word/header1.xml").decode("utf-8")))
check("관계 - 쓰인 id 가 모두 정의돼 있다", used <= set(rels), sorted(used - set(rels)))
try:
    X.build({"kind": "page", "blocks": [{"id": "a", "type": "nope"}]})
    check("형식이 틀린 문서는 거절", False)
except ValueError as e:
    check("형식이 틀린 문서는 거절", "페이지 형식 아님" in str(e), str(e))
empty = zipfile.ZipFile(io.BytesIO(X.build(P.new_page("e", ""))))
check("빈 문서 - 머리말·꼬리말 없이도 만들어진다", "word/header1.xml" not in empty.namelist() and ET.fromstring(empty.read("word/document.xml")) is not None)

# 템플릿 토큰 - 영문·한글 글꼴을 따로, 색 별칭(accent·muted·ink)·글꼴 별칭(title = heading)
fonts, colors = X.token_maps({"fonts": {"body": {"css": "x", "latin": "Pretendard", "ea": "맑은 고딕"}, "heading": {"latin": "Inter", "ea": "Pretendard"}, "mono": "Consolas, monospace"},
                              "colors": {"primary": "#A91F24", "on-surface": "#1F1B1B", "on-surface-variant": "#534343", "bad": "red"}})
check("토큰 - 글꼴 {latin, ea}·별칭", fonts["body"] == {"latin": "Pretendard", "ea": "맑은 고딕"} and fonts["title"] == fonts["heading"] and fonts["mono"] == "Consolas", fonts)
check("토큰 - 색 별칭·형식이 아닌 색은 뺌", colors["accent"] == "#A91F24" and colors["muted"] == "#534343" and colors["ink"] == "#1F1B1B" and "bad" not in colors, colors)
zt = zipfile.ZipFile(io.BytesIO(X.build(doc, fonts=fonts, colors=colors, images={"assets/a.png": (png(4, 2), 400, 200)})))
st2, dx2 = zt.read("word/styles.xml").decode("utf-8"), zt.read("word/document.xml").decode("utf-8")
check("토큰 - 본문 글꼴이 영문·한글 따로 나간다", 'w:ascii="Pretendard" w:hAnsi="Pretendard" w:eastAsia="맑은 고딕"' in st2, st2[st2.find("<w:rFonts"):][:120])
check("토큰 - 제목 글꼴(title → heading)·강조 색", 'w:ascii="Inter" w:hAnsi="Inter" w:eastAsia="Pretendard"' in st2 and 'w:val="A91F24"' in dx2)

# 개체(도형·글 상자) - 매인 문단 맨 앞의 떠 있는 도형(wp:anchor + wps:wsp)
od = P.new_page("o", "개체")
od["blocks"] = [{"id": "p1", "type": "p", "runs": [{"t": "첫 문단"}]}, {"id": "p2", "type": "p", "runs": [{"t": "둘째 문단"}]}]
od["objects"] = [
    {"id": "o1", "type": "shape", "shape": "ellipse", "anchor": "p2", "rel": "page", "x": 30, "y": 40, "w": 50, "h": 20, "line": {"c": "#C8553D", "w": 1.5, "dash": "dash"}},
    {"id": "o2", "type": "shape", "shape": "rect", "anchor": "p2", "rel": "para", "x": 5, "y": -3, "w": 60, "h": 25, "fill": "#EEEEEE", "line": None, "z": "behind", "valign": "middle",
     "blocks": [{"id": "ot", "type": "p", "runs": [{"t": "상자 글", "b": True}]}]},
    {"id": "o3", "type": "shape", "shape": "arrow", "anchor": "p1", "x": 20, "y": 60, "w": 40, "h": 10, "flip": True},
    {"id": "o4", "type": "shape", "shape": "brace-l", "anchor": "p1", "x": 10, "y": 80, "w": 4, "h": 30},
]
check("개체 - 형식 검사 통과", P.validate(P.normalize(od)) is None, P.validate(P.normalize(od)))
ox = zipfile.ZipFile(io.BytesIO(X.build(od))).read("word/document.xml").decode("utf-8")
ot = ET.fromstring(ox)
WP = "{http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing}"
A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
WPS = "{http://schemas.microsoft.com/office/word/2010/wordprocessingShape}"
paras = ot.find(f"{W}body").findall(f"{W}p")
per = [len(p.findall(f".//{WP}anchor")) for p in paras]
check("개체 - 매인 문단 안에 들어간다(p1 에 2개 · p2 에 2개)", per[:2] == [2, 2], per)
an = {a.find(f"{WP}docPr").get("name"): a for a in ot.iter(f"{WP}anchor")}
first = paras[1].findall(f".//{WP}anchor")
e1, e2 = first[0], first[1]
check("개체 - 쪽 기준 자리(mm → EMU)", e1.find(f"{WP}positionH").get("relativeFrom") == "page" and e1.find(f"{WP}positionH/{WP}posOffset").text == str(30 * 36000)
      and e1.find(f"{WP}positionV").get("relativeFrom") == "page" and e1.find(f"{WP}positionV/{WP}posOffset").text == str(40 * 36000) and e1.find(f"{WP}extent").get("cx") == str(50 * 36000))
check("개체 - 문단 기준 자리(음수 가능) · 글 뒤로", e2.find(f"{WP}positionH").get("relativeFrom") == "column" and e2.find(f"{WP}positionV").get("relativeFrom") == "paragraph"
      and e2.find(f"{WP}positionV/{WP}posOffset").text == str(-3 * 36000) and e2.get("behindDoc") == "1" and e1.get("behindDoc") == "0")
g1 = e1.find(f".//{WPS}spPr")
check("개체 - 타원 · 채움 없음 · 선 색·굵기·점선", g1.find(f"{A}prstGeom").get("prst") == "ellipse" and g1.find(f"{A}noFill") is not None and g1.find(f"{A}ln").get("w") == str(int(1.5 * 12700))
      and g1.find(f"{A}ln/{A}solidFill/{A}srgbClr").get("val") == "C8553D" and g1.find(f"{A}ln/{A}prstDash").get("val") == "dash")
g2 = e2.find(f".//{WPS}spPr")
check("개체 - 글 상자: 채움 · 선 없음 · 안의 문단 · 세로 가운데", g2.find(f"{A}solidFill/{A}srgbClr").get("val") == "EEEEEE" and g2.find(f"{A}ln/{A}noFill") is not None
      and "".join(t.text for t in e2.iter(f"{W}t")) == "상자 글" and e2.find(f".//{WPS}bodyPr").get("anchor") == "ctr" and e2.find(f".//{WPS}txbx/{W}txbxContent/{W}p") is not None)
ar = paras[0].findall(f".//{WP}anchor")
check("개체 - 화살표: 선 도형 · 끝 화살촉 · 위로 뒤집기 · 글 없음", ar[0].find(f".//{A}prstGeom").get("prst") == "line" and ar[0].find(f".//{A}ln/{A}tailEnd").get("type") == "triangle"
      and ar[0].find(f".//{A}xfrm").get("flipV") == "1" and ar[0].find(f".//{WPS}cNvCnPr") is not None and ar[0].find(f".//{WPS}txbx") is None)
check("개체 - 중괄호 모양", ar[1].find(f".//{A}prstGeom").get("prst") == "leftBrace")
ids_ = [a.find(f"{WP}docPr").get("id") for a in ot.iter(f"{WP}anchor")]
check("개체 - docPr id 가 겹치지 않는다", len(set(ids_)) == 4, ids_)
order = [c.tag.split("}")[1] for c in e2.find(f".//{WPS}wsp")]
check("개체 - wsp 자식 순서(cNvSpPr → spPr → txbx → bodyPr)", order == ["cNvSpPr", "spPr", "txbx", "bodyPr"], order)

# 개체 회전 · 둥근 모서리 · 그림자(e7081d5) - a:xfrm rot · roundRect + avLst adj · ln 뒤 effectLst/outerShdw
rd = P.new_page("r", "회전")
rd["blocks"] = [{"id": "p1", "type": "p", "runs": [{"t": "문단"}]}]
rd["objects"] = [
    {"id": "r1", "type": "shape", "shape": "rect", "anchor": "p1", "x": 10, "y": 10, "w": 50, "h": 20, "rot": 30, "radius": 4, "shadow": True, "line": {"w": 1.75}, "blocks": [{"id": "rt", "type": "p", "runs": [{"t": "돌린 상자"}]}]},
    {"id": "r2", "type": "shape", "shape": "ellipse", "anchor": "p1", "x": 10, "y": 40, "w": 30, "h": 20, "rot": 270},
    {"id": "r3", "type": "shape", "shape": "rect", "anchor": "p1", "x": 10, "y": 70, "w": 40, "h": 10, "radius": 0},
    {"id": "r4", "type": "shape", "shape": "round", "anchor": "p1", "x": 60, "y": 70, "w": 40, "h": 20},
    {"id": "r5", "type": "shape", "shape": "rect", "anchor": "p1", "x": 60, "y": 10, "w": 20, "h": 20, "radius": 50}]
check("개체 회전·모서리·그림자 - 형식 검사 통과", P.validate(P.normalize(rd)) is None, P.validate(P.normalize(rd)))
rt = ET.fromstring(zipfile.ZipFile(io.BytesIO(X.build(rd))).read("word/document.xml").decode("utf-8"))
ra = {a.find(f"{WP}docPr").get("name"): a for a in rt.iter(f"{WP}anchor")}
ran = [a for a in rt.iter(f"{WP}anchor")]
sp = [a.find(f".//{WPS}spPr") for a in ran]
geo = [(s.find(f"{A}prstGeom").get("prst"), [(g.get("name"), g.get("fmla")) for g in s.findall(f"{A}prstGeom/{A}avLst/{A}gd")]) for s in sp]
check("개체 - 회전: a:xfrm rot = 도 × 60000(30° → 1800000 · 270° → 16200000 · 없으면 rot 없음)",
      sp[0].find(f"{A}xfrm").get("rot") == "1800000" and sp[1].find(f"{A}xfrm").get("rot") == "16200000" and sp[2].find(f"{A}xfrm").get("rot") is None, [s.find(f"{A}xfrm").attrib for s in sp])
check("개체 - 모서리: radius 4mm(짧은 변 20mm) → roundRect adj 20000 · radius 0 → rect · round(radius 없음) → roundRect 기본 · 반지름이 짧은 변의 반을 넘으면 50000",
      geo[0] == ("roundRect", [("adj", "val 20000")]) and geo[2][0] == "rect" and geo[3][0] == "roundRect" and geo[4] == ("roundRect", [("adj", "val 50000")]), geo)
ch0 = [c.tag.split("}")[1] for c in sp[0]]
check("개체 - 그림자: ln 뒤 effectLst/outerShdw(blurRad 57150 · dist 34343 · dir 3378000 · 검정 30%) · 그림자 없으면 effectLst 없음 · spPr 자식 순서",
      sp[0].find(f"{A}effectLst/{A}outerShdw") is not None and sp[0].find(f"{A}effectLst/{A}outerShdw").get("blurRad") == "57150" and sp[0].find(f"{A}effectLst/{A}outerShdw").get("dist") == "34343"
      and sp[0].find(f"{A}effectLst/{A}outerShdw").get("dir") == "3378000" and sp[0].find(f"{A}effectLst/{A}outerShdw/{A}srgbClr/{A}alpha").get("val") == "30000"
      and sp[1].find(f"{A}effectLst") is None and ch0.index("ln") < ch0.index("effectLst") and ch0[0] == "xfrm", ch0)
check("개체 - 선 굵기 1.75pt → ln w 22225 · 글 상자 그대로(txbx)", sp[0].find(f"{A}ln").get("w") == "22225" and ran[0].find(f".//{WPS}txbx") is not None)

# 그림 개체 회전 · 그림자(f93b9bc) - pic:spPr 의 a:xfrm rot · a:effectLst/outerShdw
gd = P.new_page("gr", "돌린 그림")
gd["blocks"] = [{"id": "p1", "type": "p", "runs": [{"t": "문단"}]}]
gd["objects"] = [{"id": "g1", "type": "image", "src": "assets/a.png", "anchor": "p1", "rel": "page", "x": 30, "y": 40, "w": 50, "h": 25, "rot": 30, "shadow": True},
                 {"id": "g2", "type": "image", "src": "assets/a.png", "anchor": "p1", "rel": "page", "x": 100, "y": 40, "w": 40, "h": 20}]
check("그림 개체 회전·그림자 - 형식 검사 통과", P.validate(P.normalize(gd)) is None, P.validate(P.normalize(gd)))
_gimg = {"assets/a.png": (png(4, 2), 400, 200)}
gx = X.build(gd, images=_gimg)
gt = ET.fromstring(zipfile.ZipFile(io.BytesIO(gx)).read("word/document.xml").decode("utf-8"))
PIC = "{http://schemas.openxmlformats.org/drawingml/2006/picture}"
gsp = [p.find(f"{PIC}spPr") for p in gt.iter(f"{PIC}pic")]
check("그림 개체 - 회전 30 → pic:spPr a:xfrm rot 1800000 · 그림자 → prstGeom 뒤 effectLst/outerShdw · 없는 그림은 둘 다 없음",
      len(gsp) == 2 and gsp[0].find(f"{A}xfrm").get("rot") == "1800000" and gsp[0].find(f"{A}effectLst/{A}outerShdw") is not None
      and [c.tag.split("}")[1] for c in gsp[0]] == ["xfrm", "prstGeom", "effectLst"] and gsp[1].find(f"{A}xfrm").get("rot") is None and gsp[1].find(f"{A}effectLst") is None,
      [(s.find(f"{A}xfrm").attrib, [c.tag.split("}")[1] for c in s]) for s in gsp])

# 좌우 · 상하 뒤집기(0.26.59) - 닫힌 도형 · 글 상자 · 그림의 a:xfrm flipH · flipV(슬라이드 PPTX 와 같은 속성) · 선의 기울기 flip 은 전처럼 flipV 만
fd = P.new_page("fl", "뒤집기")
fd["blocks"] = [{"id": "p1", "type": "p", "runs": [{"t": "문단"}]}]
fd["objects"] = [{"id": "f1", "type": "shape", "shape": "rect", "anchor": "p1", "x": 10, "y": 10, "w": 50, "h": 20, "flipH": True, "rot": 30},
                 {"id": "f2", "type": "shape", "shape": "rect", "anchor": "p1", "x": 10, "y": 40, "w": 40, "h": 20, "flipV": True, "blocks": [{"id": "ft", "type": "p", "runs": [{"t": "글"}]}]},
                 {"id": "f3", "type": "shape", "shape": "arrow", "anchor": "p1", "x": 10, "y": 70, "w": 40, "h": 10, "flip": True},
                 {"id": "f4", "type": "shape", "shape": "ellipse", "anchor": "p1", "x": 60, "y": 70, "w": 40, "h": 10},
                 {"id": "f5", "type": "image", "src": "assets/a.png", "anchor": "p1", "rel": "page", "x": 80, "y": 100, "w": 50, "h": 25, "flipH": True, "flipV": True}]
check("뒤집기 - 형식 검사 통과", P.validate(P.normalize(fd)) is None, P.validate(P.normalize(fd)))
ft = ET.fromstring(zipfile.ZipFile(io.BytesIO(X.build(fd, images={"assets/a.png": (png(4, 2), 400, 200)}))).read("word/document.xml").decode("utf-8"))
fx_ = [a.find(f".//{A}xfrm").attrib for a in ft.iter(f"{WP}anchor")]
check("뒤집기 - 도형 rot + flipH · 글 상자 flipV · 화살표는 기울기 flipV 만 · 뒤집지 않은 타원은 속성 없음 · 그림 flipH + flipV",
      fx_ == [{"rot": "1800000", "flipH": "1"}, {"flipV": "1"}, {"flipV": "1"}, {}, {"flipH": "1", "flipV": "1"}], fx_)

# 돌린 그림의 둘러싸기 상자(wp:effectExtent) - 편집기 wrapBox 와 같은 식(외곽 - Word 기준 상자) / 2 · 좁아지는 쪽은 0 · 위아래 + 9525(0.75pt) · 3175 배수로 올림 · 90° 의 배수와 돌리지 않은 그림은 0(전과 같은 글)
WP = "{http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing}"
rd = P.new_page("re", "둘러싸기 상자")
rd["blocks"] = [{"id": "p1", "type": "p", "runs": [{"t": "문단 " * 40}]}]
rd["objects"] = [{"id": f"g{k}", "type": "image", "src": "assets/a.png", "anchor": "p1", "rel": "para", "wrap": "square", "x": 0, "y": 0, "w": 50, "h": 25, **({"rot": r} if r is not None else {})}
                 for k, r in enumerate((30, 90, 315, None, 270, 45, 135))]
rx = ET.fromstring(zipfile.ZipFile(io.BytesIO(X.build(rd, images=_gimg))).read("word/document.xml").decode("utf-8"))
ees = [tuple(int(e.get(k)) for k in "ltrb") for e in rx.iter(f"{WP}effectExtent")]
check("돌린 그림 effectExtent - 30° (104775, 400050) · 90°·270° 0(Word 가 h×w 로 바꿔 잡음) · 315°·135°(바꾸지 않음) (57150, 514350) · 45°(바꿈) (504825, 66675) · 없음 0",
      ees == [(104775, 400050, 104775, 400050), (0, 0, 0, 0), (57150, 514350, 57150, 514350), (0, 0, 0, 0), (0, 0, 0, 0), (504825, 66675, 504825, 66675), (57150, 514350, 57150, 514350)], ees)
check("effectExtent 값은 모두 3175(0.25pt) 의 배수", all(v % 3175 == 0 for e in ees for v in e), ees)
# 글-그림 간격(PG-196) - 편집기 WRAP_GAP(1.5mm)과 같은 자리: 옆으로 흐름 = 좌우 3mm(108000) · 아래 1.5mm(54000) · 위 0 / 위아래 = 아래 1.5mm 만 /
#   글 앞 · 글 뒤(둘러싸기 없음) · 쪽 기준 그림은 0(전과 같은 글)
dd = P.new_page("dd", "글-그림 간격")
dd["blocks"] = [{"id": "p1", "type": "p", "runs": [{"t": "문단 " * 40}]}]
dd["objects"] = [{"id": "s", "type": "image", "src": "assets/a.png", "anchor": "p1", "rel": "para", "wrap": "square", "x": 0, "y": 0, "w": 50, "h": 25},
                 {"id": "sr", "type": "image", "src": "assets/a.png", "anchor": "p1", "rel": "para", "wrap": "square", "side": "right", "x": 0, "y": 0, "w": 50, "h": 25, "rot": 45},
                 {"id": "t", "type": "image", "src": "assets/a.png", "anchor": "p1", "rel": "para", "wrap": "topbottom", "x": 10, "y": 0, "w": 50, "h": 25},
                 {"id": "f", "type": "image", "src": "assets/a.png", "anchor": "p1", "rel": "para", "x": 10, "y": 0, "w": 50, "h": 25},
                 {"id": "b", "type": "image", "src": "assets/a.png", "anchor": "p1", "rel": "para", "z": "behind", "x": 10, "y": 0, "w": 50, "h": 25},
                 {"id": "pg", "type": "image", "src": "assets/a.png", "anchor": "p1", "rel": "page", "wrap": "square", "x": 10, "y": 10, "w": 50, "h": 25}]
dx_ = zipfile.ZipFile(io.BytesIO(X.build(dd, images=_gimg))).read("word/document.xml").decode("utf-8")
dists = [tuple(int(a.get("dist" + k)) for k in "TBLR") for a in ET.fromstring(dx_).iter(f"{WP}anchor")]
check("글-그림 간격 - square (0, 54000, 108000, 108000) · 돌린 square 같음 · topbottom (0, 54000, 0, 0) · 글 앞 · 글 뒤 · 쪽 기준 0",
      dists == [(0, 54000, 108000, 108000)] * 2 + [(0, 54000, 0, 0)] + [(0, 0, 0, 0)] * 3, dists)
check("글 앞 · 글 뒤 그림의 anchor 머리 글은 전과 글자 그대로(distT=\"0\" distB=\"0\" distL=\"0\" distR=\"0\")",
      dx_.count('<wp:anchor distT="0" distB="0" distL="0" distR="0" simplePos="0"') == 3 and dx_.count("<wp:wrapNone/>") == 3, dx_.count('distT="0" distB="0" distL="0" distR="0"'))
# 세로 자리 = 편집기가 그리는 자리(y + floatY · PG-196) - 돌린 그림의 둘러싸기 상자가 매인 문단 위로 넘치면 편집기는 그림을 내려 그리므로 DOCX 도 그 자리에 쓴다(화면 = Word).
#   floatY 0 인 그림(안 돌림 · 180° · y 가 충분히 큼 · 글 앞 · 쪽 기준)은 posOffset = int(y × EMU) 전과 같은 글
fyd = P.new_page("fy", "세로 자리")
fyd["blocks"] = [{"id": "p1", "type": "p", "runs": [{"t": "문단 " * 40}]}]
_fyo = [("a", {"wrap": "square", "w": 100, "h": 10, "rot": 45, "y": 2}), ("b", {"wrap": "topbottom", "w": 30, "h": 15, "rot": 90, "y": 0}),
        ("c", {"wrap": "square", "w": 30, "h": 15, "rot": 60, "y": 3}), ("d", {"wrap": "topbottom", "w": 30, "h": 15, "rot": 90, "y": -4}),
        ("e", {"wrap": "square", "w": 30, "h": 15, "y": 2}), ("f", {"wrap": "square", "w": 30, "h": 15, "rot": 180, "y": 2}), ("g", {"wrap": "topbottom", "w": 30, "h": 15, "rot": 90, "y": 10}),
        ("h", {"w": 30, "h": 15, "rot": 90, "y": 0}), ("i", {"wrap": "square", "w": 15, "h": 30, "rot": 90, "y": 0})]
fyd["objects"] = [{"id": k, "type": "image", "src": "assets/a.png", "anchor": "p1", "rel": "para", "x": 0, "alt": k, **v} for k, v in _fyo]
fyx = ET.fromstring(zipfile.ZipFile(io.BytesIO(X.build(fyd, images=_gimg))).read("word/document.xml").decode("utf-8"))
fyp = {a.find(f"{WP}docPr").get("descr"): int(a.find(f"{WP}positionV/{WP}posOffset").text) for a in fyx.iter(f"{WP}anchor")}
check("세로 자리 - 100×10 45° y2 → 45mm · 30×15 90° 위아래 y0 → 7.5 · 60° y3 → 9.24 · 음수 y -4 → 0 + 7.5 · 안 돌림 · 180° · y10 · 글 앞 · 세로로 긴 90° 는 y 그대로",
      fyp == {"a": 1620000, "b": 270000, "c": 332640, "d": 270000, "e": 72000, "f": 72000, "g": 360000, "h": 0, "i": 0}, fyp)
check("float_y = 편집기 floatY(30×15 270° 7.5 · 60° 9.24 · 45° 8.41 · 100×10 45° 45 · 0 · 180 · 360 → 0)",
      [X.float_y({"type": "image", "rel": "para", "wrap": "square", "w": w, "h": h, "rot": r, "y": 0}) for w, h, r in ((30, 15, 270), (30, 15, 60), (30, 15, 45), (100, 10, 45), (30, 15, 0), (30, 15, 180), (30, 15, 360))]
      == [7.5, 9.24, 8.41, 45, 0, 0, 0])
check("간격 값 = 편집기 WRAP_GAP", X.WRAP_GAP == 1.5 and X.wrap_dist(True, False) == (0, 54000, 108000, 108000) and X.wrap_dist(False, True) == (0, 54000, 0, 0) and X.wrap_dist(False, False) == (0, 0, 0, 0))
# Word 16.0 이 직접 다시 매긴 값(30×15 · 15×30mm - office-live-tbl3 wref) - Word 는 좌우·위아래가 조금 비대칭이라 양쪽 평균과 견준다.
#   위아래는 ±6350 EMU(0.5pt) 안(+9525 · 3175 올림으로 맞춤) · 좌우는 Word 가 오른쪽을 덜 잡아 45° 근처에서 평균보다 최대 50800 EMU(1.4mm) 크다(글이 조금 더 떨어질 뿐 가리지 않는다)
WORD_REF = {(30, 15, 30): (19050, 247650, 63500, 241300), (30, 15, 90): (3175, 0, 9525, 9525), (30, 15, 270): (3175, 0, 9525, 9525), (30, 15, 315): (0, 304800, 25400, 317500),
            (30, 15, 45): (269875, 34925, 238125, 47625), (30, 15, 60): (250825, 73025, 238125, 66675), (30, 15, 180): (0, 0, 6350, 0),
            (15, 30, 45): (34925, 307975, 9525, 314325), (15, 30, 60): (73025, 250825, 9525, 238125), (15, 30, 90): (0, 3175, 9525, 9525), (15, 30, 135): (304800, 38100, 203200, 44450)}
near = {k: (X.rot_effect_extent(*k), ((l + r) / 2, (t + b) / 2)) for k, (l, t, r, b) in WORD_REF.items()}
check("rot_effect_extent ≈ Word 가 매긴 값(넓은 · 세로로 긴 그림 × 30 · 45 · 60 · 90 · 135 · 180 · 270 · 315 - 위아래 평균 ±6350 · 좌우 평균 ±50800 EMU)",
      all(abs(o[0] - wv[0]) <= 50800 and abs(o[1] - wv[1]) <= 6350 for o, wv in near.values()), near)
check("경계 - 45 · 225 는 바꿈, 135 · 315 는 바꾸지 않음(Word 규칙 45 ≤ r < 135)", X.rot_effect_extent(50, 25, 45) == X.rot_effect_extent(50, 25, 225) == (504825, 66675)
      and X.rot_effect_extent(50, 25, 135) == X.rot_effect_extent(50, 25, 315) == (57150, 514350), [X.rot_effect_extent(50, 25, d) for d in (45, 135, 225, 315)])
check("rot_effect_extent - 90° · 270° · -90° 는 넓은 · 세로로 긴 그림 모두 0(외곽 = Word 기준 상자 · 위아래 0.75pt 를 더하지 않는다)",
      [X.rot_effect_extent(w, h, d) for w, h in ((50, 25), (25, 50)) for d in (90, 270, -90)] == [(0, 0)] * 6)
check("rot_effect_extent - 0° · 180° · 360° 는 0(돌리지 않은 것과 같다)", [X.rot_effect_extent(50, 25, d) for d in (0, 180, 360)] == [(0, 0)] * 3)

# 개체 투명도(ee68a60) - 채움·선 #RRGGBBAA → a:srgbClr 안 a:alpha · 그림 opacity → a:blip/a:alphaModFix · 투명도 없으면 전과 같은 닫힌 srgbClr
td = P.new_page("ta", "투명도")
td["blocks"] = [{"id": "p1", "type": "p", "runs": [{"t": "문단"}]}]
td["objects"] = [{"id": "s1", "type": "shape", "shape": "rect", "anchor": "p1", "x": 10, "y": 10, "w": 40, "h": 20, "fill": "#ff000080", "line": {"c": "#0000ff40"}},
                 {"id": "s2", "type": "shape", "shape": "rect", "anchor": "p1", "x": 60, "y": 10, "w": 40, "h": 20, "fill": "#00FF00", "line": {"c": "#123456"}},
                 {"id": "s3", "type": "shape", "shape": "rect", "anchor": "p1", "x": 110, "y": 10, "w": 40, "h": 20, "fill": "#ffffffff"},
                 {"id": "g1", "type": "image", "src": "assets/a.png", "anchor": "p1", "rel": "page", "x": 30, "y": 80, "w": 50, "h": 25, "opacity": 0.4},
                 {"id": "g2", "type": "image", "src": "assets/a.png", "anchor": "p1", "rel": "page", "x": 100, "y": 80, "w": 40, "h": 20}]
check("투명도 - 형식 검사 통과", P.validate(P.normalize(td)) is None, P.validate(P.normalize(td)))
_traw = zipfile.ZipFile(io.BytesIO(X.build(td, images={"assets/a.png": (png(4, 2), 400, 200)}))).read("word/document.xml").decode("utf-8")
_tt = ET.fromstring(_traw)
WPS_ = "{http://schemas.microsoft.com/office/word/2010/wordprocessingShape}"
_sp = [w.find(f"{WPS_}spPr") for w in _tt.iter(f"{WPS_}wsp")]
_al = lambda e: (e.get("val"), (e.find(f"{A}alpha").get("val") if e.find(f"{A}alpha") is not None else None)) if e is not None else None  # noqa: E731
check("투명도 - 채움 #ff000080 → FF0000 · alpha 50196 / 선 #0000ff40 → 0000FF · alpha 25098 / 6자리 색은 alpha 없음 / #ffffffff(불투명) → alpha 없음",
      len(_sp) == 3 and _al(_sp[0].find(f"{A}solidFill/{A}srgbClr")) == ("FF0000", "50196") and _al(_sp[0].find(f"{A}ln/{A}solidFill/{A}srgbClr")) == ("0000FF", "25098")
      and _al(_sp[1].find(f"{A}solidFill/{A}srgbClr")) == ("00FF00", None) and _al(_sp[1].find(f"{A}ln/{A}solidFill/{A}srgbClr")) == ("123456", None)
      and _al(_sp[2].find(f"{A}solidFill/{A}srgbClr")) == ("FFFFFF", None),
      [(_al(s.find(f"{A}solidFill/{A}srgbClr")), _al(s.find(f"{A}ln/{A}solidFill/{A}srgbClr"))) for s in _sp])
check("투명도 - 투명도 없는 색은 전과 같은 닫힌 요소(<a:srgbClr val=\"00FF00\"/> · 출력 불변)",
      '<a:solidFill><a:srgbClr val="00FF00"/></a:solidFill>' in _traw and '<a:srgbClr val="123456"/>' in _traw and '<a:srgbClr val="FFFFFF"/>' in _traw, None)
_bl = [b for b in _tt.iter(f"{A}blip")]
check("투명도 - 그림 opacity 0.4 → a:blip/a:alphaModFix amt 40000 · 없는 그림은 alphaModFix 없음",
      len(_bl) == 2 and _bl[0].find(f"{A}alphaModFix") is not None and _bl[0].find(f"{A}alphaModFix").get("amt") == "40000" and _bl[1].find(f"{A}alphaModFix") is None,
      [[(c.tag, c.attrib) for c in b] for b in _bl])

_bt = _traw.split("<a:blip ")[1:]
check("투명도 - 투명도 없는 그림의 a:blip 은 전처럼 닫힌 요소(<a:blip r:embed=\"…\"/> - bdca4fa 와 같은 글 · 0f7f137) · 투명한 그림만 여는 요소 안 alphaModFix",
      len(_bt) == 2 and _bt[0].split(">", 1)[0].endswith('"') and _bt[0].split(">", 1)[1].startswith("<a:alphaModFix") and _bt[1].split(">", 1)[0].endswith('"/') and _traw.count("</a:blip>") == 1,
      [b[:80] for b in _bt])

# 각주 - 글 조각의 fn → 본문의 w:footnoteReference + word/footnotes.xml
fd = P.new_page("f", "각주")
fd["blocks"] = [{"id": "p1", "type": "p", "runs": [{"t": "첫 문장"}, {"t": "끝", "fn": "첫째 각주 <글>"}, {"t": " 그리고 둘째", "fn": "둘째 각주"}]},
                {"id": "t1", "type": "table", "cols": [100], "rows": [{"id": "r1", "cells": [{"id": "c1", "blocks": [{"id": "cp", "type": "p", "runs": [{"t": "칸", "fn": "칸 안 각주"}]}]}]}]}]
fd["page"]["header"] = {"blocks": [{"id": "h1", "type": "p", "runs": [{"t": "머리", "fn": "머리말 각주"}]}]}
fd["objects"] = [{"id": "o1", "type": "shape", "shape": "rect", "anchor": "p1", "x": 10, "y": 10, "w": 40, "h": 20, "blocks": [{"id": "ot", "type": "p", "runs": [{"t": "상자", "fn": "상자 각주"}]}]}]
check("각주 - 형식 검사 통과 · 문서 순서 번호(본문·칸만)", P.validate(P.normalize(fd)) is None and P.footnotes(fd) == [(1, "첫째 각주 <글>"), (2, "둘째 각주"), (3, "칸 안 각주")], (P.validate(P.normalize(fd)), P.footnotes(fd)))
fz = zipfile.ZipFile(io.BytesIO(X.build(fd)))
fx, fn_xml = fz.read("word/document.xml").decode("utf-8"), fz.read("word/footnotes.xml").decode("utf-8")
ft = ET.fromstring(fn_xml)
refs = [e.get(W + "id") for e in ET.fromstring(fx).iter(W + "footnoteReference")]
check("각주 - 본문 참조 id 2·3·4(0·1 은 구분선) · 글 상자 안에는 참조 없음", refs == ["2", "3", "4"], refs)
notes = {f.get(W + "id"): "".join(t.text or "" for t in f.iter(W + "t")).strip() for f in ft.findall(W + "footnote")}
check("각주 - footnotes.xml 에 구분선 둘 + 각주 글(특수 문자 그대로)", set(notes) == {"0", "1", "2", "3", "4"} and notes["2"] == "첫째 각주 <글>" and notes["4"] == "칸 안 각주"
      and ft.find(f"{W}footnote[@{W}id='0']").get(W + "type") == "separator", notes)
check("각주 - 관계·콘텐츠 형식 등록", "relationships/footnotes" in fz.read("word/_rels/document.xml.rels").decode("utf-8") and "wordprocessingml.footnotes+xml" in fz.read("[Content_Types].xml").decode("utf-8"))
check("각주 - 머리말·글 상자 안은 글로 푼다([주: …])", "[주: 머리말 각주]" in fz.read("word/header1.xml").decode("utf-8") and "[주: 상자 각주]" in fx and "footnoteReference" not in fz.read("word/header1.xml").decode("utf-8"))
check("각주 없는 문서 - footnotes.xml 을 만들지 않는다", "word/footnotes.xml" not in zipfile.ZipFile(io.BytesIO(X.build(P.new_page("e2", "")))).namelist())
check("각주 거절 - 빈 글·글이 아닌 값", all(isinstance(P.validate({**P.normalize(fd), "blocks": [{"id": "x", "type": "p", "runs": [{"t": "가", "fn": v}]}], "objects": []}), str) for v in ("", "  ", 3)))

# 다단(구역) - 문서의 단(page.columns) + 구역 나누기(break kind section 의 columns)
cd = P.new_page("c", "다단")
cd["page"]["header"] = {"blocks": [{"id": "h1", "type": "p", "runs": [{"t": "머리"}]}]}
cd["blocks"] = [{"id": "p1", "type": "p", "runs": [{"t": "한 단 머리글"}]}, {"id": "s1", "type": "break", "kind": "section", "columns": {"count": 2, "gap": 10}},
                {"id": "p2", "type": "p", "runs": [{"t": "두 단 본문"}]}, {"id": "k1", "type": "break", "kind": "column"}, {"id": "p3", "type": "p", "runs": [{"t": "둘째 단"}]},
                {"id": "s2", "type": "break", "kind": "section", "columns": {"count": 1}}, {"id": "p4", "type": "p", "runs": [{"t": "다시 한 단"}]}]
check("다단 - 형식 검사 통과 · 구역별 단", P.validate(P.normalize(cd)) is None and [(k, c["count"]) for k, c in P.columns_of(cd)] == [(0, 1), (2, 2), (6, 1)], (P.validate(P.normalize(cd)), P.columns_of(cd)))
cx = ET.fromstring(zipfile.ZipFile(io.BytesIO(X.build(cd))).read("word/document.xml"))
cb = cx.find(f"{W}body")
sps = list(cb.iter(f"{W}sectPr"))
colsn = [(s.find(f"{W}cols").get(W + "num") if s.find(f"{W}cols") is not None else "1") for s in sps]
types = [(s.find(f"{W}type").get(W + "val") if s.find(f"{W}type") is not None else None) for s in sps]
check("다단 - 구역 셋의 sectPr(단 1 · 2 · 1) · 둘째부터 continuous", colsn == ["1", "2", "1"] and types == [None, "continuous", "continuous"], (colsn, types))
check("다단 - 단 간격(mm → twip) · 용지는 구역마다 같이", sps[1].find(f"{W}cols").get(W + "space") == str(X.tw(10)) and all(s.find(f"{W}pgSz") is not None and s.find(f"{W}pgMar") is not None for s in sps))
check("다단 - 머리말 참조는 첫 구역에만 · 마지막 sectPr 은 본문 끝", [len(s.findall(f"{W}headerReference")) for s in sps] == [1, 0, 0] and list(cb)[-1] is sps[-1],
      [len(s.findall(f"{W}headerReference")) for s in sps])
check("다단 - 구역을 닫는 문단은 빈 문단(pPr 안의 sectPr) · 단 나누기는 w:br column", all(p.find(f"{W}pPr/{W}sectPr") is not None and not list(p.iter(f"{W}t")) for p in cb.findall(f"{W}p") if p.find(f"{W}pPr/{W}sectPr") is not None)
      and [b.get(W + "type") for b in cb.iter(f"{W}br")] == ["column"])
one = P.new_page("c1", "두 단 문서"); one["page"]["columns"] = {"count": 2}
ox1 = ET.fromstring(zipfile.ZipFile(io.BytesIO(X.build(one))).read("word/document.xml"))
check("다단 - 문서 전체 2단: sectPr 하나에 cols num 2(간격 기본 8mm)", [s.find(f"{W}cols").get(W + "num") for s in ox1.iter(f"{W}sectPr")] == ["2"] and next(ox1.iter(f"{W}cols")).get(W + "space") == str(X.tw(8)))
for name, mut, word in [("단 수 범위", lambda d: d["page"].update(columns={"count": 9}), "columns"), ("간격 범위", lambda d: d["page"].update(columns={"count": 2, "gap": 99}), "gap"),
                        ("쪽 나누기에 columns", lambda d: d["blocks"].append({"id": "zz", "type": "break", "kind": "page", "columns": {"count": 2}}), "구역 나누기")]:
    bad_d = P.normalize(cd); mut(bad_d)
    e = P.validate(bad_d)
    check(f"다단 거절 - {name}", isinstance(e, str) and word in e, e)

# 표 너비·정렬 · 행 높이(5c4f9b2) - tblW pct(%×50) · jc · trHeight atLeast
def tbl_of(**kw):  # noqa: E302
    t = {"id": "tw", "type": "table", "cols": [50, 50], "rows": [{"id": "rw1", "cells": [{"id": "cw1", "blocks": [{"id": "pw1", "type": "p", "runs": [{"t": "가"}]}]}, {"id": "cw2", "blocks": []}]},
                                                               {"id": "rw2", "cells": [{"id": "cw3", "blocks": []}, {"id": "cw4", "blocks": []}]}], **kw.get("t", {})}
    t["rows"][0].update(kw.get("r", {}))
    dd = P.normalize({"id": "dw", "title": "표 너비", "kind": "page", "blocks": [t]})
    tb_ = ET.fromstring(zipfile.ZipFile(io.BytesIO(X.build(dd))).read("word/document.xml")).find(f"{W}body/{W}tbl")
    tw_ = tb_.find(f"{W}tblPr/{W}tblW")
    jc_ = tb_.find(f"{W}tblPr/{W}jc")
    trs = tb_.findall(f"{W}tr")
    th = [(lambda h: (h.get(f"{W}val"), h.get(f"{W}hRule")) if h is not None else None)(r.find(f"{W}trPr/{W}trHeight")) for r in trs]
    return (tw_.get(f"{W}w"), tw_.get(f"{W}type")), (jc_.get(f"{W}val") if jc_ is not None else None), th, sum(int(g.get(f"{W}w")) for g in tb_.find(f"{W}tblGrid"))
w60 = tbl_of(t={"width": 60, "align": "center"}, r={"h": 12})
w100 = tbl_of()
check("표 너비 60 · 가운데 → tblW 3000 pct · jc center", w60[0] == ("3000", "pct") and w60[1] == "center", w60)
check("행 h 12mm → 첫 행 trHeight 680(twip) atLeast · 둘째 행(h 없음)은 trHeight 없음", w60[2] == [("680", "atLeast"), None], w60[2])
check("너비 60 의 열 합 = 100 의 열 합 × 0.6(1% 안)", abs(w60[3] / w100[3] - 0.6) < 0.01, (w60[3], w100[3]))
check("너비 없음(100) → tblW 5000 pct 그대로 · jc 없음 · trHeight 없음", w100[0] == ("5000", "pct") and w100[1] is None and w100[2] == [None, None], w100)
wr = tbl_of(t={"width": 100, "align": "center"})
check("너비 100 이면 align 이 있어도 jc 없음", wr[0] == ("5000", "pct") and wr[1] is None, wr)
wr = tbl_of(t={"width": 45, "align": "right"})
check("너비 45 · 오른쪽 → tblW 2250 · jc right", wr[0] == ("2250", "pct") and wr[1] == "right", wr)

# 떠 있는 그림(d1dc664) - wp:anchor + pic:pic · 글 앞(behindDoc 0) · 글 뒤(1) · 위아래(wrapTopAndBottom · 문단 기준) · 파일 없으면 내보내지 않음
fi = P.new_page("fi", "떠 있는 그림")
fi["blocks"] = [{"id": "p1", "type": "p", "runs": [{"t": "첫 문단"}]}, {"id": "p2", "type": "p", "runs": [{"t": "둘째 문단"}]}]
fi["objects"] = [{"id": "g1", "type": "image", "src": "assets/a.png", "anchor": "p1", "rel": "page", "x": 30, "y": 40, "w": 50, "h": 25, "alt": "앞 그림"},
                 {"id": "g2", "type": "image", "src": "assets/a.png", "anchor": "p1", "rel": "para", "x": 5, "y": 2, "w": 40, "h": 20, "z": "behind"},
                 {"id": "g3", "type": "image", "src": "assets/a.png", "anchor": "p2", "rel": "para", "x": 0, "y": 0, "w": 60, "h": 30, "wrap": "topbottom"},
                 {"id": "g4", "type": "image", "src": "assets/none.png", "anchor": "p2", "x": 0, "y": 0, "w": 10, "h": 10},
                 {"id": "g5", "type": "image", "src": "assets/a.png", "anchor": "p2", "rel": "para", "x": 0, "y": 0, "w": 30, "h": 20, "wrap": "square"},  # 옆으로 흐름(2cf1c00) - 왼쪽(기본)
                 {"id": "g6", "type": "image", "src": "assets/a.png", "anchor": "p1", "rel": "para", "x": 0, "y": 3, "w": 25, "h": 15, "wrap": "square", "side": "right"}]
check("떠 있는 그림 - 형식 검사 통과", P.validate(P.normalize(fi)) is None, P.validate(P.normalize(fi)))
fz = zipfile.ZipFile(io.BytesIO(X.build(fi, images={"assets/a.png": (png(4, 2), 400, 200)})))
ft = ET.fromstring(fz.read("word/document.xml"))
PIC = "{http://schemas.openxmlformats.org/drawingml/2006/picture}"
anc = [a for a in ft.iter(f"{WP}anchor") if a.find(f".//{PIC}pic") is not None]
fp = ft.find(f"{W}body").findall(f"{W}p")
per = [len([a for a in p.iter(f"{WP}anchor") if a.find(f".//{PIC}pic") is not None]) for p in fp[:2]]
check("떠 있는 그림 - 그림 5개(파일 없는 g4 는 빠짐) · 매인 문단 안(p1 에 3 · p2 에 2)", len(anc) == 5 and per == [3, 2], (len(anc), per))
fa = lambda a: (a.get("behindDoc"), a.find(f"{WP}positionH").get("relativeFrom"), a.find(f"{WP}positionV").get("relativeFrom"), a.find(f"{WP}positionH/{WP}posOffset").text, a.find(f"{WP}positionV/{WP}posOffset").text,  # noqa: E731
                a.find(f"{WP}extent").get("cx"), a.find(f"{WP}extent").get("cy"), a.find(f"{WP}wrapTopAndBottom") is not None, a.find(f"{WP}wrapNone") is not None, a.find(f"{WP}docPr").get("descr"))
g = [fa(a) for a in anc if a.find(f"{WP}wrapSquare") is None]  # 옆으로 흐름 그림은 posOffset 대신 align - 아래에서 따로
check("떠 있는 그림 - 글 앞 · 쪽 기준 30·40mm · 50×25mm · 둘러싸기 없음 · 설명", g[0] == ("0", "page", "page", "1080000", "1440000", "1800000", "900000", False, True, "앞 그림"), g[0])
check("떠 있는 그림 - 글 뒤(behindDoc 1) · 문단 기준(column · paragraph) 5·2mm", g[1][:5] == ("1", "column", "paragraph", "180000", "72000") and g[1][8], g[1])
check("떠 있는 그림 - 위아래(wrapTopAndBottom · 문단 기준 · 글 앞)", g[2][0] == "0" and g[2][1:3] == ("column", "paragraph") and g[2][7] and not g[2][8], g[2])
_sq = {a.find(f"{WP}docPr").get("id"): a for a in anc if a.find(f"{WP}wrapSquare") is not None}
_sqi = [(a.find(f"{WP}wrapSquare").get("wrapText"), a.find(f"{WP}positionH").get("relativeFrom"), (a.find(f"{WP}positionH/{WP}align").text if a.find(f"{WP}positionH/{WP}align") is not None else None), a.find(f"{WP}positionH/{WP}posOffset") is None, a.find(f"{WP}positionV").get("relativeFrom"), a.find(f"{WP}wrapNone") is None) for a in _sq.values()]
check("옆으로 흐름 - wrapSquare bothSides 2개 · positionH column + align(left · right - posOffset 없음) · positionV paragraph · wrapNone 없음", sorted(_sqi) == [("bothSides", "column", "left", True, "paragraph", True), ("bothSides", "column", "right", True, "paragraph", True)], _sqi)
check("떠 있는 그림 - 그림 파일이 media 에 · 관계 있음", any(nm.startswith("word/media/") for nm in fz.namelist()) and all(a.find(f".//{A}blip") is not None for a in anc))

# 글자처럼 놓인 그림(글 조각 img) - 문단 안 그 자리의 w:r > w:drawing > wp:inline · 표 칸 너비를 넘지 않게 · 파일 없으면 [그림 없음] · 머리말·글 상자 안도 파일을 모은다
OBJ = P.OBJ
ir = P.new_page("ir", "글자처럼")
ir["blocks"] = [{"id": "p1", "type": "p", "runs": [{"t": "앞 ", "b": True}, {"t": OBJ, "img": {"src": "assets/a.png", "w": 20, "h": 10, "alt": "줄 안 그림"}}, {"t": " 뒤"}]},
                {"id": "p2", "type": "p", "runs": [{"t": "없음 "}, {"t": OBJ, "img": {"src": "assets/none.png", "w": 10}}]},
                {"id": "t1", "type": "table", "cols": [20, 80], "rows": [{"id": "r1", "cells": [{"id": "c1", "blocks": [{"id": "cp", "type": "p", "runs": [{"t": "칸 "}, {"t": OBJ, "img": {"src": "assets/b.png", "w": 150}}]}]}, {"id": "c2", "blocks": []}]}]}]
ir["page"]["header"] = {"blocks": [{"id": "hp", "type": "p", "runs": [{"t": OBJ, "img": {"src": "assets/c.png", "w": 8}}, {"t": "머리"}]}]}
check("글자처럼 - 형식 검사 통과", P.validate(P.normalize(ir)) is None, P.validate(P.normalize(ir)))
ims = {k: (png(4, 2), 400, 200) for k in ("assets/a.png", "assets/b.png", "assets/c.png")}
iz = zipfile.ZipFile(io.BytesIO(X.build(ir, images=ims)))
it_ = ET.fromstring(iz.read("word/document.xml"))
ip = it_.find(f"{W}body").findall(f"{W}p")
seq = [("t" if r.find(f"{W}t") is not None else "pic" if r.find(f".//{WP}inline") is not None else "?") for r in ip[0].findall(f"{W}r")]
check("글자처럼 - 한 문단 안에 글 · 그림(inline) · 글 차례", seq == ["t", "pic", "t"], seq)
inl = ip[0].find(f".//{WP}inline")
check("글자처럼 - 크기 20×10mm · 설명 · blip", inl is not None and inl.find(f"{WP}extent").attrib == {"cx": "720000", "cy": "360000"} and inl.find(f"{WP}docPr").get("descr") == "줄 안 그림" and inl.find(f".//{A}blip") is not None,
      inl.find(f"{WP}extent").attrib if inl is not None else None)
check("글자처럼 - 파일이 없으면 그 자리에 [그림 없음] 글", "[그림 없음: assets/none.png]" in "".join(t.text or "" for t in ip[1].iter(f"{W}t")))
cinl = next(iter(it_.find(f"{W}body").find(f"{W}tbl").iter(f"{WP}inline")), None)
cw = int(cinl.find(f"{WP}extent").get("cx")) / 36000 if cinl is not None else 0
check("글자처럼 - 표 칸 안 그림은 칸 너비를 넘지 않는다(150mm → 칸 20% 안)", cinl is not None and 0 < cw < 0.2 * P.page_box(ir)["cw"], cw)
hx = iz.read("word/header1.xml").decode("utf-8") if "word/header1.xml" in iz.namelist() else ""
check("글자처럼 - 머리말 안 그림도 내보낸다(파일 모음 · 관계)", "<wp:inline" in hx, hx[:200])
import tmpfiles  # noqa: E402
with tmpfiles.temp_dir("nexa-irun-") as _root:  # 파일 모으기 - 본문 · 표 칸 · 머리말의 글 조각 img.src 도(없는 파일은 뺀다)
    (Path(_root) / "assets").mkdir()
    for _nm in ("a.png", "b.png", "c.png"):
        (Path(_root) / "assets" / _nm).write_bytes(png(4, 2))
    try:
        _got = sorted(X._collect_images(ir, _root))  # noqa: SLF001
    except Exception as _e:  # noqa: BLE001 - PIL 이 없으면 그림을 못 읽는다
        _got = repr(_e)
check("글자처럼 - _collect_images 가 글 조각 그림의 src 도 모은다(본문·표 칸·머리말 · 없는 파일은 뺌)", _got == ["assets/a.png", "assets/b.png", "assets/c.png"], _got)

# 미주(PG-105) - 글 조각의 en → 본문의 w:endnoteReference + word/endnotes.xml · 묶음 블록(endnotes)은 내보내지 않는다(Word 가 문서 끝에 둔다)
ed = P.new_page("en", "미주")
ed["blocks"] = [{"id": "p1", "type": "p", "runs": [{"t": "첫 문장"}, {"t": "끝", "en": "첫째 미주 <글>", "fn": "같은 자리 각주"}, {"t": " 둘째", "en": "둘째 미주"}]},
                {"id": "t1", "type": "table", "cols": [100], "rows": [{"id": "r1", "cells": [{"id": "c1", "blocks": [{"id": "cp", "type": "p", "runs": [{"t": "칸", "en": "칸 안 미주"}]}]}]}]}]
ed["page"]["header"] = {"blocks": [{"id": "h1", "type": "p", "runs": [{"t": "머리", "en": "머리말 미주"}]}]}
ed["objects"] = [{"id": "o1", "type": "shape", "shape": "rect", "anchor": "p1", "x": 10, "y": 10, "w": 40, "h": 20, "blocks": [{"id": "ot", "type": "p", "runs": [{"t": "상자", "en": "상자 미주"}]}]}]
en_n = P.normalize(ed)
check("미주 - 정규화가 묶음 블록을 끝에 하나 둔다(표로 끝나면 앞에 빈 문단) · 형식 검사 통과 · 문서 순서(본문·칸만) · 번호 글 i ii iii",
      [b["type"] for b in en_n["blocks"]] == ["p", "table", "p", "endnotes"] and en_n["blocks"][-1]["id"] == "endnotes" and P.validate(en_n) is None
      and P.endnotes(ed) == [(1, "첫째 미주 <글>"), (2, "둘째 미주"), (3, "칸 안 미주")] and [P.roman(k) for k in (1, 2, 3, 4, 9, 14)] == ["i", "ii", "iii", "iv", "ix", "xiv"],
      ([b["type"] for b in en_n["blocks"]], P.validate(en_n), P.endnotes(ed)))
ez = zipfile.ZipFile(io.BytesIO(X.build(ed)))
ex, en_xml = ez.read("word/document.xml").decode("utf-8"), ez.read("word/endnotes.xml").decode("utf-8")
et = ET.fromstring(en_xml)
erefs = [e.get(W + "id") for e in ET.fromstring(ex).iter(W + "endnoteReference")]
check("미주 - 본문·칸의 참조 id 2·3·4(문서 순서) · 각주와 같은 조각이면 각주 참조 뒤", erefs == ["2", "3", "4"] and ex.index("footnoteReference") < ex.index("endnoteReference"), erefs)
enotes = {f.get(W + "id"): "".join(t.text or "" for t in f.iter(W + "t")).strip() for f in et.findall(W + "endnote")}
check("미주 - endnotes.xml 에 구분선 둘 + 미주 글(특수 문자 그대로)", set(enotes) == {"0", "1", "2", "3", "4"} and enotes["2"] == "첫째 미주 <글>" and enotes["4"] == "칸 안 미주"
      and et.find(f"{W}endnote[@{W}id='0']").get(W + "type") == "separator" and et.find(f"{W}endnote[@{W}id='1']").get(W + "type") == "continuationSeparator", enotes)
_ers = ez.read("word/_rels/document.xml.rels").decode("utf-8")
check("미주 - 관계·콘텐츠 형식 등록(endnotes · 각주와 따로)", "relationships/endnotes" in _ers and 'Target="endnotes.xml"' in _ers and "wordprocessingml.endnotes+xml" in ez.read("[Content_Types].xml").decode("utf-8")
      and 'PartName="/word/endnotes.xml"' in ez.read("[Content_Types].xml").decode("utf-8"))
_es = ez.read("word/settings.xml").decode("utf-8")
check("미주 - settings 의 endnotePr(문서 끝 · lowerRoman) · compat 앞", '<w:endnotePr><w:pos w:val="docEnd"/><w:numFmt w:val="lowerRoman"/>' in _es and _es.index("endnotePr") < _es.index("<w:compat>"), _es[:400])
check("미주 - 머리말·글 상자 안은 글로 푼다([미주: …])", "[미주: 머리말 미주]" in ez.read("word/header1.xml").decode("utf-8") and "[미주: 상자 미주]" in ex and "endnoteReference" not in ez.read("word/header1.xml").decode("utf-8"))
check("미주 - 묶음 블록은 본문에 아무것도 내지 않는다('미주' 제목 글 없음)", ">미주<" not in ex and "endnotes" not in ex)
check("미주 없는 문서 - endnotes.xml · endnotePr 를 만들지 않는다", "word/endnotes.xml" not in zipfile.ZipFile(io.BytesIO(X.build(fd))).namelist() and "endnotePr" not in zipfile.ZipFile(io.BytesIO(X.build(fd))).read("word/settings.xml").decode("utf-8"))
_bad = lambda bs: P.validate({**P.normalize(fd), "blocks": bs, "objects": []})  # noqa: E731
check("미주 거절 - 빈 글·글이 아닌 값 · 2000자 넘음", all(isinstance(_bad([{"id": "x", "type": "p", "runs": [{"t": "가", "en": v}]}]), str) for v in ("", "  ", 3, "가" * 2001)))
check("미주 묶음 거절 - 표 칸 안 · 둘 · 머리말 안", isinstance(_bad([{"id": "t", "type": "table", "cols": [1], "rows": [{"id": "r", "cells": [{"id": "c", "blocks": [{"id": "e", "type": "endnotes"}]}]}]}]), str)
      and isinstance(_bad([{"id": "x", "type": "p", "runs": [{"t": "가", "en": "a"}]}, {"id": "e1", "type": "endnotes"}, {"id": "e2", "type": "endnotes"}]), str)
      and isinstance(P.validate({**P.normalize(fd), "objects": [], "page": {**P.normalize(fd)["page"], "header": {"blocks": [{"id": "e", "type": "endnotes"}]}}}), str))
_mv = P.normalize({"kind": "page", "blocks": [{"id": "z", "type": "endnotes"}, {"id": "a", "type": "p", "runs": [{"t": "가", "en": "미"}]}, {"id": "b", "type": "p", "runs": []}]})
_gone = P.normalize({"kind": "page", "blocks": [{"id": "a", "type": "p", "runs": [{"t": "가"}]}, {"id": "endnotes", "type": "endnotes"}]})
check("미주 정규화 - 맨 끝으로 옮기며 id 를 지킨다 · 미주가 없으면 묶음을 뺀다 · 미주 없는 문서는 그대로", [b["id"] for b in _mv["blocks"]] == ["a", "b", "z"] and [b["type"] for b in _gone["blocks"]] == ["p"]
      and P.normalize(fd)["blocks"] == P.normalize(P.normalize(fd))["blocks"] and all(b["type"] != "endnotes" for b in P.normalize(fd)["blocks"]), (_mv["blocks"], _gone["blocks"]))

# 너비가 다른 단(PG-101) - w:cols equalWidth 0 + 단마다 w:col(너비 · 간격). 같은 너비는 전과 같은 출력
def cols_xml(c):  # noqa: E302
    d = P.new_page("cw", "단 너비"); d["page"]["columns"] = c
    x = ET.fromstring(zipfile.ZipFile(io.BytesIO(X.build(P.normalize(d)))).read("word/document.xml"))
    return next(x.iter(f"{W}cols")), d
_c21, _d21 = cols_xml({"count": 2, "gap": 8, "widths": [2, 1]})
_cols = _c21.findall(f"{W}col")
check("단 너비 - 2:1 은 equalWidth 0 · w:col 둘(너비 2:1 · 첫 단 뒤 간격 8mm · 마지막 단은 간격 없음) · 합 = 본문 너비 - 간격",
      _c21.get(W + "equalWidth") == "0" and len(_cols) == 2 and _cols[0].get(W + "space") == str(X.tw(8)) and _cols[1].get(W + "space") is None
      and abs(int(_cols[0].get(W + "w")) - 2 * int(_cols[1].get(W + "w"))) <= 2 and _c21.get(W + "num") == "2",
      [(c.attrib) for c in _cols] + [_c21.attrib])
_ceq, _ = cols_xml({"count": 2, "gap": 8}); _ceq2, _ = cols_xml({"count": 2, "gap": 8, "widths": [1, 1]})
check("단 너비 - 같은 너비(widths 없음 · 1:1)는 전과 같은 w:cols(자식 없음 · equalWidth 없음)",
      ET.tostring(_ceq) == ET.tostring(_ceq2) and not list(_ceq) and _ceq.get(W + "equalWidth") is None and _ceq.attrib == {W + "num": "2", W + "space": str(X.tw(8))}, (ET.tostring(_ceq), ET.tostring(_ceq2)))
_cs = P.new_page("cs", "구역 단 너비")
_cs["blocks"] = [{"id": "p1", "type": "p", "runs": [{"t": "가"}]}, {"id": "s1", "type": "break", "kind": "section", "columns": {"count": 3, "gap": 6, "widths": [1, 1, 2], "line": True}},
                 {"id": "p2", "type": "p", "runs": [{"t": "나"}]}, {"id": "s2", "type": "break", "kind": "section", "columns": {"count": 1}}, {"id": "p3", "type": "p", "runs": [{"t": "다"}]}]
_csx = ET.fromstring(zipfile.ZipFile(io.BytesIO(X.build(P.normalize(_cs)))).read("word/document.xml"))
_csp = [s.find(f"{W}cols") for s in _csx.iter(f"{W}sectPr")]
_cc = _csp[1].findall(f"{W}col") if _csp[1] is not None else []
check("단 너비 - 구역마다(둘째 구역 3단 1:1:2 · 구분선) · 다른 구역은 그대로",
      _csp[0] is None and _csp[2] is None and _csp[1].get(W + "equalWidth") == "0" and _csp[1].get(W + "sep") == "1" and len(_cc) == 3
      and abs(int(_cc[2].get(W + "w")) - 2 * int(_cc[0].get(W + "w"))) <= 2 and [c.get(W + "space") for c in _cc] == [str(X.tw(6)), str(X.tw(6)), None], [c.attrib for c in _cc])

# 표 5차(bundle45 · ba54b84) - 선 굵기·색 → tblBorders sz(1/8pt)·color · pad → tblCellMar 네 변 · headFill → 머리글 shd · band → 머리글 뺀 짝수 번째 행 F5F5F5 · 칸 변 {w,c,dash} → tcBorders
def t5x(t=None, c=None, border=None):  # noqa: E302
    C_ = lambda i, **k: {"id": i, "blocks": [{"id": "p" + i, "type": "p", "runs": [{"t": i}]}], **k}  # noqa: E731
    tb = {"id": "t5", "type": "table", "cols": [50, 50], **({"border": border} if border else {}), **(t or {}),
          "rows": [{"id": "r0", "head": True, "cells": [C_("h0"), C_("h1")]}] + [{"id": f"r{r}", "cells": [C_(f"a{r}", **(c or {}) if r == 1 else {}), C_(f"b{r}")]} for r in range(1, 5)]}
    x = ET.fromstring(zipfile.ZipFile(io.BytesIO(X.build(P.normalize({"id": "d5", "title": "표 5차", "kind": "page", "blocks": [tb]})))).read("word/document.xml")).find(f"{W}body/{W}tbl")
    bd = {e.tag.split("}")[1]: (e.get(W + "val"), e.get(W + "sz"), e.get(W + "color")) for e in x.find(f"{W}tblPr/{W}tblBorders")}
    mar = {e.tag.split("}")[1]: e.get(W + "w") for e in x.find(f"{W}tblPr/{W}tblCellMar")}
    shd = [(lambda s: s.get(W + "fill") if s is not None else None)(tr.find(f"{W}tc/{W}tcPr/{W}shd")) for tr in x.findall(f"{W}tr")]
    tcb = x.findall(f"{W}tr")[1].find(f"{W}tc/{W}tcPr/{W}tcBorders")
    tcb = {e.tag.split("}")[1]: (e.get(W + "val"), e.get(W + "sz"), e.get(W + "color")) for e in tcb} if tcb is not None else None
    order = [e.tag.split("}")[1] for e in x.findall(f"{W}tr")[1].find(f"{W}tc/{W}tcPr")]
    return bd, mar, shd, tcb, order
_d0 = t5x()  # noqa: E305
check("표 5차 - 새 필드 없음 = 전과 같은 출력(선 single 4 8A8A8A 여섯 변 · 여백 좌우 100 · 머리글 F0F0F0 · 본문 행 바탕 없음 · 칸 테두리 없음)",
      _d0[0] == {s: ("single", "4", "8A8A8A") for s in ("top", "left", "bottom", "right", "insideH", "insideV")} and _d0[1] == {"left": "100", "right": "100"} and _d0[2] == ["F0F0F0", None, None, None, None] and _d0[3] is None, _d0)
_d1 = t5x({"line": {"c": "#1F4E79", "w": 1.5}, "pad": 2, "headFill": "#DDEEFF", "band": True})
check("표 5차 - line 1.5pt #1F4E79 → sz 12 color 1F4E79 · pad 2mm → 네 변 113 · headFill → 머리글 DDEEFF · band → 본문 둘째·넷째 행 F5F5F5",
      set(_d1[0].values()) == {("single", "12", "1F4E79")} and _d1[1] == {s: "113" for s in ("top", "left", "bottom", "right")} and _d1[2] == ["DDEEFF", None, "F5F5F5", None, "F5F5F5"], _d1[:3])
_d2 = t5x({"line": {"w": 0.25}})
check("표 5차 - 가장 가는 선 0.25pt → sz 2(최소) · 색 기본 8A8A8A", set(_d2[0].values()) == {("single", "2", "8A8A8A")}, _d2[0])
_d3 = t5x({"headFill": "#DDEEFF", "band": True}, border="none")
check("표 5차 - border none(배치용 표)에서는 머리글 바탕을 깔지 않는다(전과 같다) · 줄무늬는 깐다", _d3[2] == [None, None, "F5F5F5", None, "F5F5F5"] and set(v[0] for v in _d3[0].values()) == {"none"}, _d3[:3])
_d4 = t5x(c={"border": {"top": {"w": 2, "c": "#FF0000", "dash": "dash"}, "left": "thick", "bottom": "none", "right": {"dash": "double"}}, "fill": "#FFFF00"})
check("표 5차 - 칸 변: {w2 빨강 dash} → dashed 16 FF0000 · thick → single 12 333333 · none → nil · {double} → double 18(2.25pt) 333333 · 순서 tcW→tcBorders→shd",
      _d4[3] == {"top": ("dashed", "16", "FF0000"), "left": ("single", "12", "333333"), "bottom": ("nil", None, None), "right": ("double", "18", "333333")} and _d4[4] == ["tcW", "tcBorders", "shd"], _d4[3:])
_d5 = t5x(c={"border": {"top": {"dash": "dot"}, "bottom": {}}})
check("표 5차 - 칸 변 {dot} → dotted 4(0.5pt) · 빈 {} → single 4 333333", _d5[3] == {"top": ("dotted", "4", "333333"), "bottom": ("single", "4", "333333")}, _d5[3])

# 표 들여쓰기(bundle56 · b48ec57) - 본문 너비 표: tblW dxa = 본문 − indent · gridCol 합 = 그 너비 · tblInd = indent / 가운데 정렬이면 tblInd 없음 / indent 없으면 전과 같음
def _t56(**kw):  # noqa: E302
    t = {"id": "t", "type": "table", "cols": [30, 70], "rows": [{"id": "r", "cells": [{"id": "a", "blocks": []}, {"id": "b", "blocks": []}]}], **kw}
    tb = ET.fromstring(zipfile.ZipFile(io.BytesIO(X.build(P.normalize({"id": "d", "title": "들여쓰기", "kind": "page", "blocks": [t]})))).read("word/document.xml")).find(f"{W}body/{W}tbl")
    tw_ = tb.find(f"{W}tblPr/{W}tblW"); ti = tb.find(f"{W}tblPr/{W}tblInd")
    return (tw_.get(W + "w"), tw_.get(W + "type")), (ti.get(W + "w") if ti is not None else None), sum(int(g.get(W + "w")) for g in tb.find(f"{W}tblGrid"))
_a56, _b56, _c56 = _t56(indent=20), _t56(), _t56(indent=20, width=60, align="center")  # noqa: E305
check("표 indent 20 - 본문 너비 표 tblW dxa(= 본문 − 20mm) · gridCol 합 ≈ tblW · tblInd 1134 / indent 없음 = tblW 5000 pct · tblInd 없음(전과 같음) / 가운데 정렬 표는 tblInd 없음",
      _a56[0][1] == "dxa" and abs(int(_a56[0][0]) - _a56[2]) <= 2 and _a56[1] == str(X.tw(20)) and int(_a56[0][0]) < _b56[2]
      and _b56[0] == ("5000", "pct") and _b56[1] is None and _c56[1] is None and _c56[0] == ("3000", "pct"), {"indent": _a56, "none": _b56, "center": _c56})

# 표 들여쓰기 2(bundle56b · f476c3d) - 너비 % + indent 가 본문을 넘으면 tblW dxa(본문 − indent) · 안 넘으면 pct 그대로
_d95, _d60 = _t56(indent=20, width=95), _t56(indent=10, width=60)
check("표 indent + 너비 % - 95%+20mm(넘침) → tblW dxa = 본문 − 20mm · tblInd 1134 / 60%+10mm → tblW 3000 pct 그대로 · tblInd 567",
      _d95[0][1] == "dxa" and _d95[0][0] == _a56[0][0] and _d95[1] == str(X.tw(20)) and _d60[0] == ("3000", "pct") and _d60[1] == str(X.tw(10)), {"95+20": _d95, "60+10": _d60})

# 칸마다 여백(bundle57 · 57e396d) - cell.pad → tcPr 안 tcMar(네 변 같은 값 = mm × 56.7 dxa) · 순서 tcW → gridSpan → tcBorders → shd → tcMar → vAlign · pad 0 도 씀 · 없으면 tcMar 없음
def _t57(cells):  # noqa: E302
    t = {"id": "t", "type": "table", "cols": [50, 50], "rows": [{"id": "r", "cells": cells}]}
    tb = ET.fromstring(zipfile.ZipFile(io.BytesIO(X.build(P.normalize({"id": "d", "title": "칸 여백", "kind": "page", "blocks": [t]})))).read("word/document.xml")).find(f"{W}body/{W}tbl")
    out = []
    for tc in tb.iter(f"{W}tc"):
        pr = tc.find(f"{W}tcPr")
        m = pr.find(f"{W}tcMar")
        out.append(([ch.tag.split("}")[1] for ch in pr], None if m is None else [(ch.tag.split("}")[1], ch.get(W + "w"), ch.get(W + "type")) for ch in m]))
    return out
_p57 = _t57([{"id": "a", "pad": 4, "fill": "#eeeeee", "valign": "middle", "border": {"top": "thick"}, "blocks": []}, {"id": "b", "pad": 0, "blocks": []}])  # noqa: E305
_q57 = _t57([{"id": "a", "blocks": []}, {"id": "b", "pad": 2.5, "colspan": 1, "blocks": []}])
check("칸 여백 - pad 4 → tcMar top·left·bottom·right 227 dxa · tcPr 순서 tcW tcBorders shd tcMar vAlign / pad 0 → 0 dxa 네 변 / 없음 → tcMar 없음 / 2.5 → 142",
      _p57[0][0] == ["tcW", "tcBorders", "shd", "tcMar", "vAlign"] and _p57[0][1] == [(s, str(X.tw(4)), "dxa") for s in ("top", "left", "bottom", "right")] and X.tw(4) == 227
      and _p57[1][1] == [(s, "0", "dxa") for s in ("top", "left", "bottom", "right")] and _q57[0][1] is None and _q57[1][1][0][1] == str(X.tw(2.5)), {"p": _p57, "q": _q57})

# 글꼴 이름(ffdb3d2 - 페이지 #selFont 가 글꼴 이름을 run.font 로 넣는다) → w:rFonts 의 ascii · eastAsia 가 그 이름
_fd = P.new_page("fn", "")
_fd["blocks"] = [{"id": "fa", "type": "p", "runs": [{"t": "가나", "font": "휴먼명조"}, {"t": "ab", "font": "Noto Sans KR"}]}]
_fx = zipfile.ZipFile(io.BytesIO(X.build(_fd))).read("word/document.xml").decode("utf-8")
check("글꼴 이름 run.font → w:rFonts w:ascii · w:eastAsia 가 그 이름(휴먼명조 · Noto Sans KR)",
      'w:ascii="휴먼명조"' in _fx and 'w:eastAsia="휴먼명조"' in _fx and 'w:ascii="Noto Sans KR"' in _fx and 'w:eastAsia="Noto Sans KR"' in _fx,
      [_fx[i:i + 110] for i in range(len(_fx)) if _fx.startswith("<w:rFonts", i)][:3])

print(f"\n실패 {len(fails)}" if fails else f"\n전부 통과 ({n}사례)")
sys.exit(1 if fails else 0)
