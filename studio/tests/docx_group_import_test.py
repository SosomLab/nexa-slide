# -*- coding: utf-8 -*-
"""DOCX 묶음 도형 가져오기(0.26.70) 시험 - 떠 있는 wp:anchor 안의 wpg:wgp 를 풀어 자식 wps:wsp → 도형 개체 · pic:pic → 그림 개체로 하나씩.
보는 것: 좌표 x = 앵커 자리 + (자식 off - chOff) × (extent ÷ chExt) · 중첩 묶음 합성 · 배율 · chOff ≠ 0 · 묶음 안 그림(대체 글 · 투명도) · 자식 링크 ·
  옮길 수 없는 자식(모르는 모양 = lost grp_child · 글 상자 = 글만 문단으로) · 돌린 묶음 = 전과 같이 옮기지 않음 · 돌린 안쪽 묶음 = 그 묶음만 ·
  AlternateContent(Choice + Fallback VML) = 한 번만 · 글 뒤(behindDoc) · 겹침 차례 = 문서 차례 · 묶음 하나뿐인 도형도 자식 자리로 · page_doc 검사 통과.
메모리 안에서만(DOCX 조각을 zip 으로 만들어 import_docx.read) - 서버 · Office · 임시 폴더 · 작업 공간 없음.
  python studio/tests/docx_group_import_test.py"""
import io
import struct
import sys
import zipfile
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import import_docx as I  # noqa: E402
import page_doc as P  # noqa: E402

fails, n = [], 0


def check(name, ok, got=None):
    global n
    n += 1
    print(("OK   " if ok else "FAIL ") + name + ("" if ok else f" → {got!r}"))
    if not ok:
        fails.append(name)


NS = ('xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
      'xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing" xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
      'xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture" xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006" '
      'xmlns:v="urn:schemas-microsoft-com:vml" xmlns:wps="http://schemas.microsoft.com/office/word/2010/wordprocessingShape" '
      'xmlns:wpg="http://schemas.microsoft.com/office/word/2010/wordprocessingGroup"')
WPG_URI = "http://schemas.microsoft.com/office/word/2010/wordprocessingGroup"
REL_IMG = '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="media/a.png"/>'
REL_LINK = '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink" Target="https://a.example/x" TargetMode="External"/>'


def png(w, h):
    raw = b"".join(b"\x00" + b"\xcc\x55\x3d" * w for _ in range(h))
    chunk = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)  # noqa: E731
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b"")


def E(mm):
    return int(round(mm * 36000))


def docx(body):
    bio = io.BytesIO()
    with zipfile.ZipFile(bio, "w") as z:
        z.writestr("[Content_Types].xml", '<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"/>')
        z.writestr("word/document.xml", f'<?xml version="1.0" encoding="UTF-8"?><w:document {NS}><w:body>{body}</w:body></w:document>')
        z.writestr("word/_rels/document.xml.rels", '<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                   + REL_IMG + REL_LINK + "</Relationships>")
        z.writestr("word/media/a.png", png(4, 2))
    return bio.getvalue()


def imp(body):
    return I.read(docx(body), images=True, doc_id="g", title="g")


def xfrm(x, y, w, h, extra=""):
    return f'<a:xfrm{extra}><a:off x="{E(x)}" y="{E(y)}"/><a:ext cx="{E(w)}" cy="{E(h)}"/></a:xfrm>'


def gxfrm(x, y, w, h, cx, cy, cw, ch, extra=""):
    return (f'<wpg:grpSpPr><a:xfrm{extra}><a:off x="{E(x)}" y="{E(y)}"/><a:ext cx="{E(w)}" cy="{E(h)}"/>'
            f'<a:chOff x="{E(cx)}" y="{E(cy)}"/><a:chExt cx="{E(cw)}" cy="{E(ch)}"/></a:xfrm></wpg:grpSpPr>')


def wsp(x, y, w, h, prst="rect", fill="FF0000", link=False, text=None, ln=""):
    nv = '<wps:cNvPr id="9" name="s">' + ('<a:hlinkClick r:id="rId2"/>' if link else "") + "</wps:cNvPr>"
    tx = f'<wps:txbx><w:txbxContent><w:p><w:r><w:t>{text}</w:t></w:r></w:p></w:txbxContent></wps:txbx>' if text else ""
    fl = f'<a:solidFill><a:srgbClr val="{fill}"/></a:solidFill>' if fill else ""
    return (f'<wps:wsp>{nv}<wps:cNvSpPr/><wps:spPr>{xfrm(x, y, w, h)}<a:prstGeom prst="{prst}"><a:avLst/></a:prstGeom>{fl}{ln}</wps:spPr>'
            f'{tx}<wps:bodyPr/></wps:wsp>')


def pic(x, y, w, h, descr="", alpha=None):
    am = f'<a:alphaModFix amt="{alpha}"/>' if alpha is not None else ""
    return (f'<pic:pic><pic:nvPicPr><pic:cNvPr id="5" name="p" descr="{descr}"/><pic:cNvPicPr/></pic:nvPicPr>'
            f'<pic:blipFill><a:blip r:embed="rId1">{am}</a:blip><a:stretch><a:fillRect/></a:stretch></pic:blipFill>'
            f'<pic:spPr>{xfrm(x, y, w, h)}<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr></pic:pic>')


def grp(x, y, w, h, cx, cy, cw, ch, kids, extra=""):
    return f'<wpg:grpSp><wpg:cNvGrpSpPr/>{gxfrm(x, y, w, h, cx, cy, cw, ch, extra)}{kids}</wpg:grpSp>'


def anchor(ax, ay, aw, ah, cx, cy, cw, ch, kids, rel="page", behind="0", wrap="<wp:wrapNone/>", gextra=""):
    return (f'<wp:anchor distT="0" distB="0" distL="0" distR="0" simplePos="0" relativeHeight="5" behindDoc="{behind}" locked="0" layoutInCell="1" allowOverlap="1">'
            f'<wp:simplePos x="0" y="0"/><wp:positionH relativeFrom="{rel}"><wp:posOffset>{E(ax)}</wp:posOffset></wp:positionH>'
            f'<wp:positionV relativeFrom="{"paragraph" if rel == "column" else rel}"><wp:posOffset>{E(ay)}</wp:posOffset></wp:positionV>'
            f'<wp:extent cx="{E(aw)}" cy="{E(ah)}"/><wp:effectExtent l="0" t="0" r="0" b="0"/>{wrap}<wp:docPr id="1" name="묶음"/><wp:cNvGraphicFramePr/>'
            f'<a:graphic><a:graphicData uri="{WPG_URI}"><wpg:wgp><wpg:cNvGrpSpPr/>{gxfrm(0, 0, aw, ah, cx, cy, cw, ch, gextra)}{kids}</wpg:wgp></a:graphicData></a:graphic></wp:anchor>')


def para(*draw, text="본문"):
    return "<w:p>" + "".join(f"<w:r><w:drawing>{d}</w:drawing></w:r>" for d in draw) + f"<w:r><w:t>{text}</w:t></w:r></w:p>"


def box(o):
    return (o.get("x"), o.get("y"), o.get("w"), o.get("h"))


def ok_doc(doc):
    e = P.validate(doc)
    return e if e else P.validate(P.normalize(doc))


LOST_GRP = I.LOST["grp_child"].split("{n}")[0]

# ---- 1. 묶음 1단(도형 2) · 배율 1 · 자식 링크 · 앞 문단에 매임
doc, imgs, warn = imp(para(anchor(20, 30, 100, 50, 0, 0, 100, 50, wsp(0, 0, 40, 20, link=True) + wsp(60, 30, 40, 20, prst="ellipse", fill="00FF00"))))
ob = doc.get("objects") or []
check("1단 - 도형 2개가 개체 2개로(묶음 개념 없이 평탄화)", [(o["type"], o.get("shape")) for o in ob] == [("shape", "rect"), ("shape", "ellipse")], ob)
check("1단 - 자리 = 앵커 자리 + 자식 off(배율 1)", [box(o) for o in ob] == [(20.0, 30.0, 40.0, 20.0), (80.0, 60.0, 40.0, 20.0)], [box(o) for o in ob])
check("1단 - 채움 · rel page · 같은 문단에 매임 · id 서로 다름",
      [o.get("fill") for o in ob] == ["#FF0000", "#00FF00"] and all(o.get("rel") == "page" for o in ob) and len({o["id"] for o in ob}) == 2
      and len({o.get("anchor") for o in ob}) == 1 and ob[0].get("anchor") == doc["blocks"][0]["id"], ob)
check("1단 - 자식 wps:cNvPr 의 a:hlinkClick → link(앞 도형만)", ob[0].get("link") == "https://a.example/x" and "link" not in ob[1], ob)
check("1단 - 경고 없음(옮기지 않음 · 글 상자 경고 없음)", not [w for w in warn if "옮기지 않았다" in w or "글 상자" in w], warn)
check("1단 - page_doc 검사 통과", ok_doc(doc) is None, ok_doc(doc))

# ---- 2. 배율(extent ÷ chExt = 0.5)
doc, _, _ = imp(para(anchor(20, 30, 100, 50, 0, 0, 200, 100, wsp(100, 50, 100, 50))))
ob = doc.get("objects") or []
check("배율 - 자식 좌표 범위 200×100 을 100×50 에 → 자리 · 크기 절반", [box(o) for o in ob] == [(70.0, 55.0, 50.0, 25.0)], [box(o) for o in ob])

# ---- 3. chOff ≠ 0
doc, _, _ = imp(para(anchor(20, 30, 100, 50, 10, 20, 100, 50, wsp(10, 20, 30, 10) + wsp(60, 45, 30, 10))))
ob = doc.get("objects") or []
check("chOff ≠ 0 - x = 앵커 + (off - chOff)", [box(o) for o in ob] == [(20.0, 30.0, 30.0, 10.0), (70.0, 55.0, 30.0, 10.0)], [box(o) for o in ob])

# ---- 4. 중첩 묶음(합성) · 안의 화살표
arrow_ln = '<a:ln w="25400"><a:solidFill><a:srgbClr val="0000FF"/></a:solidFill><a:tailEnd type="triangle"/></a:ln>'
inner = grp(50, 50, 40, 40, 0, 0, 80, 80, wsp(40, 40, 40, 40, prst="ellipse") + wsp(0, 0, 80, 0, prst="straightConnector1", fill=None, ln=arrow_ln))
doc, _, warn = imp(para(anchor(10, 10, 100, 100, 0, 0, 100, 100, wsp(0, 0, 10, 10) + inner)))
ob = doc.get("objects") or []
check("중첩 - 바깥 1 + 안쪽 2 = 개체 3(문서 차례)", [o.get("shape") for o in ob] == ["rect", "ellipse", "arrow"], [o.get("shape") for o in ob])
check("중첩 - 안쪽 자식 = 바깥 off 자리 + 안쪽 배율 0.5 합성", [box(o) for o in ob] == [(10.0, 10.0, 10.0, 10.0), (80.0, 80.0, 20.0, 20.0), (60.0, 60.0, 40.0, 0.0)], [box(o) for o in ob])
check("중첩 - 화살표 선 색 · 굵기(기존 _shape 규칙 그대로)", ob[2].get("line", {}).get("c") == "#0000FF" and ob[2]["line"].get("w") == 2.0, ob[2])
check("중첩 - page_doc 검사 통과", ok_doc(doc) is None, ok_doc(doc))

# 3단 중첩
deep = grp(0, 0, 50, 50, 0, 0, 100, 100, grp(0, 0, 50, 50, 0, 0, 100, 100, wsp(100, 100, 100, 100)))
doc, _, _ = imp(para(anchor(0, 0, 100, 100, 0, 0, 100, 100, deep)))
ob = doc.get("objects") or []
check("3단 중첩 - 배율 0.5 × 0.5", [box(o) for o in ob] == [(25.0, 25.0, 25.0, 25.0)], [box(o) for o in ob])

# ---- 5. 묶음 안 그림
doc, imgs, warn = imp(para(anchor(20, 30, 100, 50, 0, 0, 100, 50, wsp(0, 0, 40, 20) + pic(50, 10, 30, 20, descr="묶음 그림", alpha=50000))))
ob = doc.get("objects") or []
im = [o for o in ob if o["type"] == "image"]
check("묶음 안 그림 - 그림 개체(src · 자리 · 크기)", len(im) == 1 and box(im[0]) == (70.0, 40.0, 30.0, 20.0) and im[0]["src"] in imgs, ob)
check("묶음 안 그림 - pic:cNvPr 대체 글 · 투명도(기존 _float_image 규칙)", im and im[0].get("alt") == "묶음 그림" and im[0].get("opacity") == 0.5, im)
check("묶음 안 그림 - 도형 → 그림 차례 · 검사 통과", [o["type"] for o in ob] == ["shape", "image"] and ok_doc(doc) is None, (ob, ok_doc(doc)))

# 그림 하나만 든 묶음 - 전에는 앵커 상자로 그림 하나였다 · 이제 자식 자리
doc, _, _ = imp(para(anchor(20, 30, 100, 50, 0, 0, 100, 50, pic(50, 10, 30, 20))))
ob = doc.get("objects") or []
check("그림 하나 묶음 - 자식 자리(앵커 상자 전체가 아님)", [box(o) for o in ob] == [(70.0, 40.0, 30.0, 20.0)], [box(o) for o in ob])
# 도형 하나만 든 묶음 - 전에는 앵커 상자로 도형 하나였다
doc, _, _ = imp(para(anchor(20, 30, 100, 50, 0, 0, 100, 50, wsp(50, 10, 30, 20))))
check("도형 하나 묶음 - 자식 자리", [box(o) for o in doc.get("objects") or []] == [(70.0, 40.0, 30.0, 20.0)], doc.get("objects"))

# ---- 6. 옮길 수 없는 자식
doc, _, warn = imp(para(anchor(0, 0, 100, 50, 0, 0, 100, 50, wsp(0, 0, 10, 10, prst="star5") + wsp(20, 0, 10, 10)
                                + '<wpg:graphicFrame><wpg:cNvPr id="3" name="차트"/></wpg:graphicFrame>')))
ob = doc.get("objects") or []
check("못 옮긴 자식 - 아는 모양만 개체(별 · 차트 틀은 빠짐)", [box(o) for o in ob] == [(20.0, 0.0, 10.0, 10.0)], ob)
check("못 옮긴 자식 - lost grp_child 한 줄에 2개", any(w.startswith(LOST_GRP) and "2개" in w for w in warn), warn)
check("못 옮긴 자식 - 전의 '떠 있는 그림·도형은 옮기지 않았다' 경고 없음", not any("떠 있는 그림·도형은 옮기지 않았다" in w for w in warn), warn)
# 모르는 모양의 글 상자 자식 - 글은 문단으로(전과 같은 경고)
doc, _, warn = imp(para(anchor(0, 0, 100, 50, 0, 0, 100, 50, wsp(0, 0, 10, 10, prst="star5", text="별 안 글") + wsp(20, 0, 10, 10))))
ps = ["".join(r.get("t", "") for r in b.get("runs", [])) for b in doc["blocks"] if b["type"] == "p"]
check("못 옮긴 글 상자 자식 - 글을 문단으로 · 글 상자 경고 · grp_child 는 세지 않음",
      "별 안 글" in ps and any("글 상자는 글만" in w for w in warn) and not any(w.startswith(LOST_GRP) for w in warn) and len(doc.get("objects") or []) == 1, (ps, warn))
# 하나도 못 옮긴 묶음 - 전과 같은 길(경고 문구 그대로)
doc, _, warn = imp(para(anchor(0, 0, 100, 50, 0, 0, 100, 50, wsp(0, 0, 10, 10, prst="star5") + wsp(20, 0, 10, 10, prst="star5"))))
check("하나도 못 옮김 - 개체 없음 · 전과 같은 경고(떠 있는 그림·도형)", not doc.get("objects") and any("떠 있는 그림·도형은 옮기지 않았다" in w for w in warn)
      and not any(w.startswith(LOST_GRP) for w in warn), (doc.get("objects"), warn))

# ---- 7. 돌린 · 뒤집은 묶음
doc, _, warn = imp(para(anchor(0, 0, 100, 50, 0, 0, 100, 50, wsp(0, 0, 10, 10) + wsp(20, 0, 10, 10), gextra=' rot="5400000"')))
check("돌린 묶음 - 통째로 옮기지 않음(전과 같은 경고)", not doc.get("objects") and any("떠 있는 그림·도형은 옮기지 않았다" in w for w in warn), (doc.get("objects"), warn))
doc, _, warn = imp(para(anchor(0, 0, 100, 50, 0, 0, 100, 50, wsp(0, 0, 10, 10) + wsp(20, 0, 10, 10), gextra=' flipH="1"')))
check("뒤집은 묶음 - 통째로 옮기지 않음", not doc.get("objects"), doc.get("objects"))
doc, _, warn = imp(para(anchor(0, 0, 100, 50, 0, 0, 100, 50, wsp(0, 0, 10, 10, text="돌린 도형 글") + wsp(20, 0, 10, 10), gextra=' rot="5400000"')))
check("돌린 묶음 - 전처럼 글 상자 글은 문단으로", any("돌린 도형 글" == "".join(r.get("t", "") for r in b.get("runs", [])) for b in doc["blocks"] if b["type"] == "p") and not doc.get("objects"),
      doc["blocks"])
doc, _, warn = imp(para(anchor(0, 0, 100, 100, 0, 0, 100, 100, wsp(0, 0, 10, 10) + grp(50, 50, 40, 40, 0, 0, 40, 40, wsp(0, 0, 10, 10) + wsp(20, 20, 10, 10), extra=' rot="2700000"'))))
check("돌린 안쪽 묶음 - 그 묶음만 빠지고(1로 셈) 바깥 자식은 옮김", [box(o) for o in doc.get("objects") or []] == [(0.0, 0.0, 10.0, 10.0)]
      and any(w.startswith(LOST_GRP) and "1개" in w for w in warn), (doc.get("objects"), warn))
rd = imp(para(anchor(0, 0, 100, 50, 0, 0, 100, 50, wsp(0, 0, 10, 10).replace("<a:xfrm>", '<a:xfrm rot="1800000">') + wsp(20, 0, 10, 10))))[0]
check("묶음 자식의 회전(자식 xfrm rot)은 그 개체의 rot", [o.get("rot") for o in rd.get("objects") or []] == [30.0, None], rd.get("objects"))

# ---- 8. AlternateContent - Choice(묶음) + Fallback(VML) = 한 번만
choice = f'<w:drawing>{anchor(10, 10, 100, 50, 0, 0, 100, 50, wsp(0, 0, 40, 20, text="상자 글") + wsp(50, 0, 40, 20, prst="ellipse"))}</w:drawing>'
fallback = ('<w:pict><v:group style="position:absolute;width:100pt;height:50pt"><v:rect style="width:40pt;height:20pt"><v:textbox><w:txbxContent>'
            '<w:p><w:r><w:t>상자 글</w:t></w:r></w:p></w:txbxContent></v:textbox></v:rect><v:oval style="width:40pt;height:20pt"/></v:group></w:pict>')
body = f'<w:p><w:r><mc:AlternateContent><mc:Choice Requires="wpg">{choice}</mc:Choice><mc:Fallback>{fallback}</mc:Fallback></mc:AlternateContent></w:r><w:r><w:t>본문</w:t></w:r></w:p>'
doc, _, warn = imp(body)
ob = doc.get("objects") or []
ps = ["".join(r.get("t", "") for r in b.get("runs", [])) for b in doc["blocks"] if b["type"] == "p"]
check("AlternateContent - 개체 2개(Fallback VML 은 다시 넣지 않음)", [o.get("shape") for o in ob] == ["rect", "ellipse"], ob)
check("AlternateContent - 글 상자 글은 개체 안에만(문단으로 두 번 나오지 않음)",
      ob and ["".join(r.get("t", "") for r in b.get("runs", [])) for b in ob[0].get("blocks", [])] == ["상자 글"] and "상자 글" not in ps and not any("글 상자는 글만" in w for w in warn), (ob, ps, warn))
check("AlternateContent - 검사 통과", ok_doc(doc) is None, ok_doc(doc))

# ---- 9. 글 뒤 · 겹침 차례 · 묶음 다음 도형
lone = ('<wp:anchor behindDoc="0" relativeHeight="9" simplePos="0" locked="0" layoutInCell="1" allowOverlap="1"><wp:simplePos x="0" y="0"/>'
        f'<wp:positionH relativeFrom="page"><wp:posOffset>{E(5)}</wp:posOffset></wp:positionH><wp:positionV relativeFrom="page"><wp:posOffset>{E(5)}</wp:posOffset></wp:positionV>'
        f'<wp:extent cx="{E(10)}" cy="{E(10)}"/><wp:wrapNone/><wp:docPr id="7" name="홀로"/><a:graphic><a:graphicData uri="http://schemas.microsoft.com/office/word/2010/wordprocessingShape">'
        + wsp(0, 0, 10, 10, prst="roundRect", fill="123456").replace('<wps:cNvPr id="9" name="s"></wps:cNvPr>', "") + "</a:graphicData></a:graphic></wp:anchor>")
doc, _, _ = imp(para(anchor(0, 0, 100, 50, 0, 0, 100, 50, wsp(0, 0, 10, 10) + pic(10, 0, 10, 10) + wsp(20, 0, 10, 10, prst="ellipse"), behind="1"), lone))
ob = doc.get("objects") or []
check("글 뒤 묶음 - 자식 모두 z behind · 묶음 밖 도형은 앞", [o.get("z") for o in ob] == ["behind", "behind", "behind", None], [o.get("z") for o in ob])
check("겹침 차례 - 문서 차례(도형 · 그림 · 도형 · 묶음 다음 도형)", [(o["type"], o.get("shape")) for o in ob] == [("shape", "rect"), ("image", None), ("shape", "ellipse"), ("shape", "round")], ob)
check("겹침 차례 - id 4개 모두 다름 · 검사 통과", len({o["id"] for o in ob}) == 4 and ok_doc(doc) is None, (ob, ok_doc(doc)))

# 문단 기준 묶음 - rel para 를 자식 모두에
doc, _, _ = imp(para(anchor(5, 5, 100, 50, 0, 0, 100, 50, wsp(0, 0, 10, 10) + pic(20, 0, 10, 10), rel="column")))
ob = doc.get("objects") or []
check("문단 기준 묶음 - 자식 모두 rel para", [o.get("rel") for o in ob] == ["para", "para"] and [box(o)[:2] for o in ob] == [(5.0, 5.0), (25.0, 5.0)], ob)

# 옆으로 흐르는(square) · 위아래(topbottom) 묶음 - 자식에 wrap · side 를 주지 않고 변환한 자리 그대로 · 경고 한 번
WRAP_W = "묶음 도형의 글 배치"
for wr in ('<wp:wrapSquare wrapText="bothSides"/>', "<wp:wrapTopAndBottom/>"):
    doc, _, warn = imp(para(anchor(5, 5, 100, 50, 0, 0, 100, 50, wsp(0, 0, 10, 10) + pic(70, 20, 20, 10) + wsp(40, 0, 10, 10, prst="ellipse"), rel="column", wrap=wr)))
    ob = doc.get("objects") or []
    nm = wr.split()[0].split(":")[1].rstrip("/>")
    check(f"{nm} 묶음 - 그림 · 도형 자리가 변환 식대로(그림이 x=0 으로 붙지 않음)", [box(o) for o in ob] == [(5.0, 5.0, 10.0, 10.0), (75.0, 25.0, 20.0, 10.0), (45.0, 5.0, 10.0, 10.0)], [box(o) for o in ob])
    check(f"{nm} 묶음 - 자식에 wrap · side 키 없음 · rel para", all("wrap" not in o and "side" not in o and o.get("rel") == "para" for o in ob), ob)
    check(f"{nm} 묶음 - 글 배치 경고 한 번 · 그림 둘러싸기 경고는 없음 · 검사 통과",
          sum(w.startswith(WRAP_W) for w in warn) == 1 and not any(w.startswith("그림의 글 둘러싸기") for w in warn) and ok_doc(doc) is None, (warn, ok_doc(doc)))
doc, _, warn = imp(para(anchor(5, 5, 100, 50, 0, 0, 100, 50, wsp(0, 0, 10, 10) + pic(70, 20, 20, 10), rel="column")))
check("wrapNone 묶음 - 글 배치 경고 없음", not any(w.startswith(WRAP_W) for w in warn), warn)

# ---- 10. 묶음 없는 문서는 그대로(도형 하나)
doc, _, _ = imp(para(lone))
check("묶음 없는 문서 - 도형 하나 그대로(앵커 상자)", [box(o) for o in doc.get("objects") or []] == [(5.0, 5.0, 10.0, 10.0)], doc.get("objects"))

print(f"\n{n - len(fails)}/{n} 통과" + (f" - 실패: {', '.join(fails)}" if fails else ""))
sys.exit(1 if fails else 0)
