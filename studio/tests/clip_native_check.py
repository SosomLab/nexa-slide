#!/usr/bin/env python3
"""PowerPoint 고유 클립보드 형식(clip_native.py) - 패키지 꼴 · 이 PC 에서 한 복사인가(클립보드의 표식) · 표식이 없으면 쓰지 않음.
클립보드에는 쓰지 않는다(읽기만 - 표식이 없어 덧붙이지 않는 길) · PowerPoint 를 띄우지 않는다. 실제 붙여넣기는 사람이 확인한다.
실행: python studio/tests/clip_native_check.py
"""
import json, os, subprocess, sys, uuid, zipfile
from pathlib import Path

TESTS = Path(__file__).resolve().parent
STUDIO, ROOT = TESTS.parent, TESTS.parent.parent
sys.path.insert(0, str(STUDIO))
import clip_native  # noqa: E402
import tmpfiles  # noqa: E402

fail = 0


def t(name, ok, detail=None):
    global fail
    print(("PASS " if ok else "FAIL ") + name + ("" if ok or detail is None else " :: " + str(detail)[:600]))
    if not ok:
        fail = 1


def end_marks(xml, want_text):
    """P2(1285085) - 문단마다 끝 표식(a:endParaRPr) = 마지막 글자 서식(a:rPr)과 같은 속성 · 자식(링크 빼고). want_text 문단은 solidFill · b 를 가져야 한다
    → (같지 않은 문단 수, want_text 문단의 끝 표식 XML)"""
    from lxml import etree
    A = "http://schemas.openxmlformats.org/drawingml/2006/main"
    root = etree.fromstring(xml.encode("utf-8"))
    bad, got = 0, None
    for para in root.iter("{%s}p" % A):
        runs = [r for r in para.findall("{%s}r" % A) if r.find("{%s}rPr" % A) is not None]
        end = para.find("{%s}endParaRPr" % A)
        if not runs or end is None:
            continue
        last = runs[-1].find("{%s}rPr" % A)
        kids = lambda e: [etree.tostring(c) for c in e if not c.tag.endswith(("hlinkClick", "hlinkHover", "hlinkMouseOver"))]
        if dict(last.attrib) != dict(end.attrib) or kids(last) != kids(end):
            bad += 1
        if "".join(para.itertext()).strip() == want_text:
            got = etree.tostring(end, encoding="unicode")
    return bad, got


# ---- 이 PC 에서 한 복사인가 = 클립보드 HTML 에 그 표식이 있는가(읽기만)
has = clip_native.clipboard_has('data-nexa-clip="' + uuid.uuid4().hex + '"')
t("아무도 복사한 적 없는 표식 = 없음(Windows) · 다른 OS = 알 수 없음", has in ((False, None) if os.name == "nt" else (None,)), has)
t("빈 표식 = 없음", clip_native.clipboard_has("") is False)

# ---- 패키지(하위 프로세스 - 서버가 부르는 길 그대로 · --out 이라 클립보드를 건드리지 않는다)
EL = {"id": "t1", "type": "table-obj", "x": 64, "y": 200, "w": 600, "h": 144, "cols": [{"w": 200}, {"w": 400}],
      "rows": [{"h": 48, "header": True, "cells": ["항목", "내용"]},
               {"h": 48, "cells": [{"v": "가", "fill": "#C00000", "color": "#FFFFFF", "bold": True}, "나 <&>"]},
               {"h": 48, "cells": ["다", {"v": "라", "align": "right"}]}],
      "style": {"header": True, "size": 13}}
ENV = {**os.environ, "PYTHONIOENCODING": "utf-8"}


def call(body, *more):
    with tmpfiles.temp_dir("clipn-test") as d:
        f = d / "req.json"
        f.write_text(json.dumps(body, ensure_ascii=False), encoding="utf-8")
        out = d / "out.bin"
        r = subprocess.run([sys.executable, str(STUDIO / "clip_native.py"), str(f), *[str(out) if m == "@out" else m for m in more], "-W", str(ROOT / "example")],
                           capture_output=True, timeout=120, env=ENV, cwd=str(ROOT))
        try:
            res = json.loads((r.stdout.decode("utf-8", "replace").strip().splitlines() or ["{}"])[-1])
        except ValueError:
            res = {"raw": r.stdout.decode("utf-8", "replace")[-300:] + r.stderr.decode("utf-8", "replace")[-300:]}
        return r.returncode, res, (out.read_bytes() if out.exists() else None)


code, res, data = call({"els": [EL], "n": 1, "marker": "x"}, "--out", "@out")
if res.get("why") == "pptx":
    print("SKIP 패키지 - python-pptx 없음")
else:
    t("패키지를 만든다", code == 0 and res.get("ok") and data and res.get("bytes") == len(data), res)
    import io
    if data:
        z = zipfile.ZipFile(io.BytesIO(data))
        names = set(z.namelist())
        t("부품 5개(내용 유형 · 관계 · 표 · 테마 · 표→테마 관계)", names == {"[Content_Types].xml", "_rels/.rels", "clipboard/drawings/drawing1.xml", "clipboard/theme/theme1.xml",
                                                              "clipboard/drawings/_rels/drawing1.xml.rels"}, names)
        dr = z.read("clipboard/drawings/drawing1.xml").decode("utf-8")
        t("표 = <a:graphic> 안의 <a:tbl>(PPTX 와 같은 XML) · 열 2 · 행 3", dr.count("<a:graphic ") == 1 and 'uri="http://schemas.openxmlformats.org/drawingml/2006/table"' in dr and dr.count("<a:gridCol") == 2 and dr.count("<a:tr ") == 3, dr[:300])
        t("열 너비 · 행 높이 = EMU(px × 9525)", 'w="1905000"' in dr and 'w="3810000"' in dr and dr.count('h="457200"') == 3, dr[:500])
        t("칸 서식 - 채움 · 글자색 · 굵게 · 글", 'val="C00000"' in dr and 'val="FFFFFF"' in dr and ' b="1"' in dr and "<a:t>가</a:t>" in dr and "나 &lt;&amp;&gt;" in dr, dr[:200])
        t("슬라이드 부품을 가리키는 것이 없다(r:id · 링크)", "r:id" not in dr and "r:embed" not in dr and "hlinkClick" not in dr)
        bad, mark = end_marks(dr, "가")
        t("P2 표 칸 문단 끝 표식 = 마지막 글자 서식(글자색 FFFFFF · 굵게 - 없으면 PowerPoint 가 칸 글꼴을 '섞임'으로 읽는다)", bad == 0 and mark is not None and 'val="FFFFFF"' in mark and 'b="1"' in mark, [bad, mark])
        th = z.read("clipboard/theme/theme1.xml").decode("utf-8")
        t("테마 = <a:clipboardTheme>(themeElements + clrMap)", "<a:clipboardTheme " in th and "<a:themeElements>" in th and '<a:clrMap bg1="lt1" tx1="dk1"' in th and th.rstrip().endswith("</a:clipboardTheme>"), th[:200])
        ct = z.read("[Content_Types].xml").decode("utf-8")
        t("내용 유형 - drawing · theme", "officedocument.drawing+xml" in ct and "officedocument.theme+xml" in ct)

    t("표 하나 = 표 형식", res.get("format") == "Art::Table ClipFormat", res)
    # ---- 시트 칸 범위 → PowerPoint 표(F26) - NexaClip.tableObj 가 만드는 꼴: 병합(span) · 기울임 · 밑줄(__…__) · 칸 선(borders - 격자선 위에)
    SEL = {"id": "s1", "type": "table-obj", "x": 0, "y": 0, "w": 300, "h": 84, "cols": [{"w": 100}, {"w": 100}, {"w": 100}],
           "rows": [{"h": 28, "cells": [{"v": "__합침__", "italic": True, "span": [1, 2]}, "", "c"]},
                    {"h": 28, "cells": [{"v": "세로", "span": [2, 1]}, "x", "y"]}, {"h": 28, "cells": ["", "z", "w"]}],
           "style": {"header": False, "gridLines": True, "size": 14}, "borders": [[1, 2, "B", "#FF0000", 2]]}
    code, res, data = call({"els": [SEL], "n": 1, "marker": "x"}, "--out", "@out")
    dr = zipfile.ZipFile(io.BytesIO(data)).read("clipboard/drawings/drawing1.xml").decode("utf-8") if code == 0 and data else ""
    t("F26 시트 칸 범위 표 - 병합(gridSpan · rowSpan · hMerge · vMerge) · 기울임 i=1 · 밑줄 u=sng(표기 __ 는 글에 안 남음) · 칸 선 색 · 굵기(2px = 19050 EMU)",
      code == 0 and 'gridSpan="2"' in dr and 'rowSpan="2"' in dr and 'hMerge="1"' in dr and 'vMerge="1"' in dr and ' i="1"' in dr and ' u="sng"' in dr
      and "<a:t>합침</a:t>" in dr and "__" not in dr and '<a:lnB w="19050"' in dr and 'val="FF0000"' in dr, {"code": code, "res": res, "xml": dr[:600]})
    # ---- 도형 형식(요소 여러 개 · 표가 아닌 것) - ECMA-376 의 lockedCanvas(CT_Gvml*)
    ELS = [{"id": "e1", "type": "rect", "x": 100, "y": 100, "w": 300, "h": 44, "fill": "#0F2540", "text": "머리 상자", "color": "#FFFFFF", "bold": True, "size": 15, "align": "center"},
           {"id": "e2", "type": "text", "x": 100, "y": 144, "w": 300, "h": 50, "text": "· 본문 한 줄\n· 본문 두 줄", "size": 13},
           {"id": "e3", "type": "arrow", "x1": 250, "y1": 194, "x2": 250, "y2": 230, "color": "#C00000", "width": 2},
           {"id": "e4", "type": "image", "x": 450, "y": 100, "w": 80, "h": 40, "src": "assets/brand/logo.png"},
           {"id": "e5", "type": "group", "x": 600, "y": 100, "w": 100, "h": 100, "children": [{"id": "g1", "type": "ellipse", "x": 0, "y": 0, "w": 100, "h": 100, "fill": "#C00000"}]},
           EL, {"id": "c1", "type": "chart", "x": 0, "y": 0, "w": 10, "h": 10}]
    code, res, data = call({"els": ELS, "n": 1, "marker": "x"}, "--out", "@out")
    t("요소 여러 개 = 도형 형식 패키지", code == 0 and res.get("ok") and res.get("format") == "Art::GVML ClipFormat" and bool(data), res)
    if data:
        z = zipfile.ZipFile(io.BytesIO(data))
        dr = z.read("clipboard/drawings/drawing1.xml").decode("utf-8")
        SW, SH = 1280 * 9525, 720 * 9525  # clip_native._render 의 쪽 크기(export_pptx.E(1280) · E(720) = px × 9525 EMU - 시험 프로세스에서 export_pptx 를 부르면 작업 공간을 찾다 끝난다)
        head = (f'<a:nvGrpSpPr><a:cNvPr id="0" name=""/><a:cNvGrpSpPr/></a:nvGrpSpPr><a:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{SW}" cy="{SH}"/>'
                f'<a:chOff x="0" y="0"/><a:chExt cx="{SW}" cy="{SH}"/></a:xfrm></a:grpSpPr>')
        # PG-136 P1(4763ad9) - PowerPoint 는 묶음 머리 상자를 쪽 가운데에 놓는다: 크기 0 이면 쪽 절반만큼 밀린다 → 머리 상자 = 쪽 전체(off · chOff 0 · ext = chExt = 쪽 크기)
        t("뿌리 = <a:graphic> 안의 <lc:lockedCanvas> · 묶음 머리 상자 = 쪽 전체(off 0 · chOff 0 · ext = chExt = 쪽 크기 · 크기 0 아님 - P1)", 'uri="http://schemas.openxmlformats.org/drawingml/2006/lockedCanvas"' in dr and "<lc:lockedCanvas " in dr
          and SW > 0 and SH > 0 and head in dr and 'cx="0" cy="0"' not in dr[:dr.find("</a:grpSpPr>")], dr[:500])
        t("슬라이드 이름공간(p:)이 남지 않는다 · nvPr 없음", "presentationml" not in dr and "<p:" not in dr and "nvPr" not in dr)
        t("도형 - 자리(EMU) · 채움 · 글은 a:txSp(a:txBody + a:useSpRect)", '<a:off x="952500" y="952500"/><a:ext cx="2857500" cy="419100"/>' in dr and 'val="0F2540"' in dr and "<a:txSp><a:txBody>" in dr
          and "</a:txBody><a:useSpRect/></a:txSp>" in dr and "<a:t>머리 상자</a:t>" in dr, dr[500:1200])
        t("선 = a:cxnSp · 묶음 = a:grpSp(안에 도형) · 표 = a:graphicFrame(a:graphic 다음에 a:xfrm)", "<a:cxnSp><a:nvCxnSpPr>" in dr and "<a:grpSp><a:nvGrpSpPr>" in dr and "<a:graphicFrame><a:nvGraphicFramePr>" in dr
          and "</a:graphic><a:xfrm>" in dr and dr.count("<a:tbl>") == 1)
        bad, mark = end_marks(dr, "머리 상자")
        t("P2 도형 글 문단 끝 표식 = 마지막 글자 서식(글자색 FFFFFF · 굵게)", bad == 0 and mark is not None and 'val="FFFFFF"' in mark and 'b="1"' in mark, [bad, mark])
        t("요소 이름(id 유형)이 도형 이름으로", 'name="e1 rect"' in dr and 'name="e3 arrow"' in dr, dr[:700])
        rl = z.read("clipboard/drawings/_rels/drawing1.xml.rels").decode("utf-8")
        pics = [n for n in z.namelist() if n.startswith("clipboard/media/")]
        t("그림 - 부품(clipboard/media) + 관계(rId2 ~) + 내용 유형 · r:embed 가 그 관계를 가리킴", len(pics) == 1 and 'Id="rId2"' in rl and "relationships/image" in rl and "../media/" + pics[0].rsplit("/", 1)[-1] in rl
          and 'r:embed="rId2"' in dr and 'Extension="png"' in z.read("[Content_Types].xml").decode("utf-8"), [pics, rl[-200:]])
        t("데이터 없는 차트는 뺀다(다른 요소는 그대로)", "c1 chart" not in dr and "chart" not in dr.lower().replace("flowchart", ""))
        t("링크 · 남의 관계 없음", "hlinkClick" not in dr and dr.count("r:embed") == 1 and "r:id" not in dr)

    # ---- 글꼴 이름(face · 0.25.210) - 슬라이드 → PowerPoint 꾸러미에도 그 이름이 latin · ea · cs 셋 다로 실린다
    FEL = [{"id": "f1", "type": "text", "x": 60, "y": 60, "w": 300, "h": 50, "text": "글꼴 이름 글", "size": 20, "face": "Pretendard", "font": "heading"},
           {"id": "f2", "type": "table-obj", "x": 60, "y": 200, "w": 400, "h": 96, "cols": [{"w": 1}, {"w": 1}],
            "rows": [{"h": 48, "cells": ["가", {"v": "나", "face": "Nanum Gothic"}]}, {"h": 48, "cells": ["다", "라"]}], "style": {"header": False, "face": "Noto Sans KR"}}]
    code, res, data = call({"els": FEL, "n": 1, "marker": "x"}, "--out", "@out")
    dr = zipfile.ZipFile(io.BytesIO(data)).read("clipboard/drawings/drawing1.xml").decode("utf-8") if code == 0 and data else ""
    tri = lambda nm: all(f'<a:{k} typeface="{nm}"' in dr for k in ("latin", "ea", "cs"))  # noqa: E731
    t("글꼴 이름(face) - 글 요소 · 표 칸(칸 face) · 표 style face 가 꾸러미에 typeface 로(latin · ea · cs 셋 다) · 역할보다 이름이 이김",
      code == 0 and tri("Pretendard") and tri("Nanum Gothic") and tri("Noto Sans KR"), {"code": code, "res": res, "faces": sorted(set(__import__("re").findall(r'typeface="([^"+]*)"', dr)))})

    code, res, _ = call({"els": [{"id": "c1", "type": "chart", "x": 0, "y": 0, "w": 10, "h": 10}], "n": 1}, "--out", "@out")
    t("옮길 것이 없으면 거절(type) - 데이터 없는 차트뿐", code != 0 and res.get("ok") is False and res.get("why") == "type", res)
    # 표식이 클립보드의 HTML 에 없으면 쓰지 않는다 - 아무도 복사한 적 없는 표식이라 늘 gone(Windows) · 다른 OS 는 platform. 클립보드는 읽기만 한다
    code, res, _ = call({"els": [EL], "n": 1, "marker": 'data-nexa-clip="' + uuid.uuid4().hex + '"'})
    t("클립보드에 그 복사의 표식이 없으면 덧붙이지 않는다", code != 0 and res.get("ok") is False and res.get("why") in (("gone", "busy") if os.name == "nt" else ("platform",)), res)

print("RESULT " + ("FAIL" if fail else "PASS"))
sys.exit(fail)
