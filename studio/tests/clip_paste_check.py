#!/usr/bin/env python3
"""PowerPoint 도형 → 슬라이드 요소(clip_paste.py) - 왕복(요소 → clip_native 의 Art::GVML → clip_paste.convert → 요소)이 같은 자리 · 채움 · 글 · 선을 돌려주는가,
이 PC 의 붙여넣기인가(그림 · 글 해시) 판정, 해로운 입력(DOCTYPE · zip 아님) 거절, 예제 덱 전수 변환.
클립보드에는 쓰지 않는다(clipboard_read 는 읽기만) · PowerPoint 를 띄우지 않는다. 실제 PowerPoint 에서 복사한 것을 붙이는 확인은 사람이 한다.
실행: python studio/tests/clip_paste_check.py
"""
import hashlib, io, json, os, re, subprocess, sys, zipfile
from pathlib import Path

TESTS = Path(__file__).resolve().parent
STUDIO, ROOT = TESTS.parent, TESTS.parent.parent
sys.path.insert(0, str(STUDIO))
import clip_paste  # noqa: E402
import tmpfiles  # noqa: E402

fail = 0


def t(name, ok, detail=None):
    global fail
    print(("PASS " if ok else "FAIL ") + name + ("" if ok or detail is None else " :: " + str(detail)[:700]))
    if not ok:
        fail = 1


ENV = {**os.environ, "PYTHONIOENCODING": "utf-8"}


def package(els):
    """요소들 → Art::GVML 패키지(clip_native.py --out - 서버가 부르는 길 그대로 · 클립보드를 건드리지 않는다)."""
    with tmpfiles.temp_dir("clipp-test") as d:
        f = d / "req.json"
        f.write_text(json.dumps({"els": els, "n": 1}, ensure_ascii=False), encoding="utf-8")
        out = d / "out.bin"
        r = subprocess.run([sys.executable, str(STUDIO / "clip_native.py"), str(f), "--out", str(out), "-W", str(ROOT / "example")],
                           capture_output=True, timeout=180, env=ENV, cwd=str(ROOT))
        try:
            res = json.loads((r.stdout.decode("utf-8", "replace").strip().splitlines() or ["{}"])[-1])
        except ValueError:
            res = {"raw": r.stdout.decode("utf-8", "replace")[-300:] + r.stderr.decode("utf-8", "replace")[-300:]}
        return res, (out.read_bytes() if out.exists() else None)


# ---- 이 PC 의 붙여넣기인가(해시)
PNG = b"\x89PNG\r\n\x1a\n" + b"\x00\x00\x00\x00IHDR" + b"\x00" * 4 + b"\x00\x00\x00\x00IEND\xaeB`\x82"
H = lambda b: hashlib.sha256(b).hexdigest()  # noqa: E731
t("그림 해시가 같으면 이 PC", clip_paste.proof_ok({"PNG": PNG}, png_sha=H(PNG)))
t("클립보드 메모리 군더더기(IEND 뒤)는 잘라 비교", clip_paste.proof_ok({"PNG": PNG + b"\x00" * 13}, png_sha=H(PNG)))
t("다른 그림 = 아님", not clip_paste.proof_ok({"PNG": PNG}, png_sha=H(PNG + b"x")))
t("글 해시(줄바꿈 \\r\\n · 끝 줄바꿈 무시)", clip_paste.proof_ok({"text": "가나다라\r\n마바\r\n"}, text_sha=H("가나다라\n마바".encode("utf-8"))))
t("짧은 글(4글자 미만)은 증거로 치지 않는다", not clip_paste.proof_ok({"text": "가나"}, text_sha=H("가나".encode("utf-8"))))
t("해시 없이 = 아님", not clip_paste.proof_ok({"PNG": PNG, "text": "가나다라"}))
cb = clip_paste.clipboard_read()
t("클립보드 읽기(읽기만) = 사전(Windows) · 다른 OS = None", isinstance(cb, dict) if os.name == "nt" else cb is None, type(cb))

# ---- 해로운 입력
for name, data in (("zip 아님", b"not a zip"), ("DOCTYPE", None)):
    if data is None:
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as z:
            z.writestr("clipboard/drawings/drawing1.xml", '<?xml version="1.0"?><!DOCTYPE a [<!ENTITY x "y">]><a:graphic xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"/>')
        data = buf.getvalue()
    try:
        clip_paste.convert(data)
        t(f"거절 - {name}", False, "통과됨")
    except ValueError:
        t(f"거절 - {name}", True)

# ---- 왕복
ELS = [
    {"id": "e1", "type": "rect", "x": 64, "y": 80, "w": 320, "h": 96, "fill": "#1F4E79", "radius": 12, "stroke": "#C00000", "strokeWidth": 2, "strokeDash": "dash",
     "text": "굵은 **강조** 와 [[#FFC000|색 글자]]", "size": 20, "color": "#FFFFFF", "align": "center", "valign": "middle", "rot": 15},
    {"id": "e2", "type": "text", "x": 420, "y": 80, "w": 400, "h": 120, "text": "첫 줄\n둘째 줄 *기울임*", "size": 24, "color": "#202020", "lineHeight": 1.5, "pad": [4, 8, 4, 8]},
    {"id": "e3", "type": "ellipse", "x": 880, "y": 80, "w": 200, "h": 120, "fill": "#70AD47", "text": "원", "size": 18, "color": "#000000"},
    {"id": "e4", "type": "shape", "shape": "triangle", "x": 64, "y": 240, "w": 160, "h": 120, "fill": "#ED7D31", "stroke": "#000000", "strokeWidth": 1},
    {"id": "e5", "type": "line", "x1": 260, "y1": 250, "x2": 460, "y2": 350, "color": "#404040", "width": 3},
    {"id": "e6", "type": "arrow", "x1": 700, "y1": 360, "x2": 500, "y2": 250, "color": "#C00000", "width": 2, "head": "both", "dash": "dot"},
    {"id": "e7", "type": "curve", "x": 760, "y": 240, "w": 200, "h": 120, "points": [[0, 120], [100, 120], [100, 0], [200, 0]], "color": "#ED7D31", "width": 3, "head": "end"},
    {"id": "e8", "type": "image", "x": 1000, "y": 240, "w": 200, "h": 100, "src": "assets/brand/logo.png", "crop": [0.1, 0, 0.1, 0], "opacity": 0.6},
    {"id": "e9", "type": "group", "x": 64, "y": 420, "w": 400, "h": 200, "children": [
        {"id": "c1", "type": "rect", "x": 0, "y": 0, "w": 180, "h": 80, "fill": "#DEEBF7"},
        {"id": "c2", "type": "rect", "x": 220, "y": 120, "w": 180, "h": 80, "fill": "#FBE5D6", "text": "묶음 안", "size": 16, "color": "#000000"}]},
    {"id": "e10", "type": "table-obj", "x": 560, "y": 420, "w": 600, "h": 144, "cols": [{"w": 200}, {"w": 400}],
     "rows": [{"h": 48, "cells": ["항목", "내용"]}, {"h": 48, "cells": [{"v": "가", "fill": "#C00000", "color": "#FFFFFF", "bold": True}, "나"]},
              {"h": 48, "cells": [{"v": "합친 칸", "span": [1, 2]}, ""]}], "style": {"header": False, "size": 14}},
]
res, data = package(ELS)
if res.get("why") == "pptx":
    print("SKIP 왕복 - python-pptx 없음")
else:
    t("패키지를 만든다(도형 형식)", res.get("ok") and data and res.get("format") == "Art::GVML ClipFormat", res)
    r = clip_paste.convert(data) if data else {"els": [], "media": {}, "skipped": []}
    got = r["els"]
    by = {}
    for e in got:   # 순서 = 그리는 순서(z) - 표는 맨 뒤로 모인다
        by.setdefault(e["type"], []).append(e)
    near = lambda a, b, d=1.0: a is not None and b is not None and abs(float(a) - float(b)) <= d  # noqa: E731
    box = lambda e, o: all(near(e.get(k), o[k]) for k in ("x", "y", "w", "h"))  # noqa: E731
    t("요소 수 = 10(빠짐 없음 · 바꾸지 못한 것 없음)", len(got) == 10 and not r["skipped"], [e["type"] for e in got] + r["skipped"])
    rc = [e for e in by.get("rect", []) if e.get("radius")]
    e1 = rc[0] if rc else {}
    t("rect - 자리 · 채움 · 반경 · 테두리(색 · 두께 · 파선) · 회전", box(e1, ELS[0]) and e1.get("fill") == "#1F4E79" and near(e1.get("radius"), 12) and e1.get("stroke") == "#C00000"
      and near(e1.get("strokeWidth"), 2, 0.05) and e1.get("strokeDash") == "dash" and near(e1.get("rot"), 15, 0.01), e1)
    t("rect 글 - 굵게 · 다른 색 run 표기 · 크기 · 색 · 맞춤", e1.get("text") == "굵은 **강조** 와 [[#FFC000|색 글자]]" and near(e1.get("size"), 20, 0.1) and e1.get("color") == "#FFFFFF"
      and e1.get("align") == "center" and e1.get("valign") == "middle", {k: e1.get(k) for k in ("text", "size", "color", "align", "valign")})
    e2 = next((e for e in by.get("text", [])), {})
    t("text - 자리 · 두 줄 · 기울임 · 줄 간격 · 여백", box(e2, ELS[1]) and e2.get("text") == "첫 줄\n둘째 줄 \u200b*기울임*\u200b" and near(e2.get("lineHeight"), 1.5, 0.01)
      and e2.get("pad") == [4, 8, 4, 8] and near(e2.get("size"), 24, 0.1), e2)
    e3 = next((e for e in by.get("ellipse", [])), {})
    t("ellipse - 자리 · 채움 · 글", box(e3, ELS[2]) and e3.get("fill") == "#70AD47" and e3.get("text") == "원", e3)
    e4 = next((e for e in by.get("shape", [])), {})
    t("shape - 종류(triangle) · 채움 · 테두리", box(e4, ELS[3]) and e4.get("shape") == "triangle" and e4.get("fill") == "#ED7D31" and e4.get("stroke") == "#000000", e4)
    e5 = next((e for e in by.get("line", [])), {})
    t("line - 끝점 · 색 · 두께", all(near(e5.get(k), ELS[4][k]) for k in ("x1", "y1", "x2", "y2")) and e5.get("color") == "#404040" and near(e5.get("width"), 3, 0.05), e5)
    e6 = next((e for e in by.get("arrow", [])), {})
    t("arrow - 끝점(뒤집힌 방향) · 양쪽 머리 · 점선", all(near(e6.get(k), ELS[5][k]) for k in ("x1", "y1", "x2", "y2")) and e6.get("head") == "both" and e6.get("dash") == "dot", e6)
    e7 = next((e for e in by.get("curve", [])), {})
    t("curve - 자리 · 점 · 끝 머리", box(e7, ELS[6]) and all(near(a[0], b[0]) and near(a[1], b[1]) for a, b in zip(e7.get("points") or [], ELS[6]["points"])) and e7.get("head") == "end", e7)
    e8 = next((e for e in by.get("image", [])), {})
    blob = r["media"].get(e8.get("media"))
    t("image - 자리 · 자르기 · 투명도 · 그림 바이트 = 원본", box(e8, ELS[7]) and e8.get("crop") == [0.1, 0, 0.1, 0] and near(e8.get("opacity"), 0.6, 0.01)
      and blob == (ROOT / "example" / "assets" / "brand" / "logo.png").read_bytes(), {k: e8.get(k) for k in ("x", "y", "w", "h", "crop", "opacity", "media")})
    e9 = next((e for e in by.get("group", [])), {})
    kids = e9.get("children") or []
    t("group - 묶음 상자 · 자식 2개(묶음 기준 좌표 · 글)", box(e9, ELS[8]) and len(kids) == 2 and box(kids[0], ELS[8]["children"][0]) and box(kids[1], ELS[8]["children"][1])
      and kids[1].get("text") == "묶음 안", e9)
    e10 = next((e for e in by.get("table-obj", [])), {})
    rows = e10.get("rows") or []
    t("table-obj - 자리 · 열 너비 · 칸 글 · 채움 · 글자색 · 굵게 · 병합", box(e10, ELS[9]) and [c["w"] for c in e10.get("cols", [])] == [200, 400] and len(rows) == 3
      and rows[0]["cells"] == ["항목", "내용"] and isinstance(rows[1]["cells"][0], dict) and rows[1]["cells"][0].get("fill") == "#C00000" and rows[1]["cells"][0].get("bold")
      and isinstance(rows[2]["cells"][0], dict) and rows[2]["cells"][0].get("span") == [1, 2], rows)

    # ---- 표 하나만(Art::Table - 자리 없는 a:graphic) → 왼쪽 위 1인치(96px)에 같은 표
    rt, tdata = package([ELS[9]])
    tt = (clip_paste.convert(tdata)["els"] if tdata else [])
    t1 = tt[0] if tt else {}
    trows = t1.get("rows") or []
    t("표 형식(Art::Table) - 자리 1인치 · 크기 · 열 너비 · 칸 글 · 채움 · 병합", rt.get("format") == "Art::Table ClipFormat" and len(tt) == 1 and t1.get("type") == "table-obj"
      and abs(t1.get("x", 0) - 96) < 1 and abs(t1.get("y", 0) - 96) < 1 and abs(t1.get("w", 0) - ELS[9]["w"]) < 1 and [c["w"] for c in t1.get("cols", [])] == [200, 400]
      and trows and trows[0]["cells"] == ["항목", "내용"] and trows[1]["cells"][0].get("fill") == "#C00000" and trows[2]["cells"][0].get("span") == [1, 2], [rt, t1])

    # ---- 원본 글꼴 유지(골라 붙여넣기 · 서버 요청 face: true) - convert(face=True) 만 글 상자 · 도형 · 표 칸에 face. 표는 가장 많은 글꼴 = style.face · 다른 칸만 칸 face
    def has_face(o):
        if isinstance(o, dict):
            return "face" in o or any(has_face(v) for v in o.values())
        return isinstance(o, list) and any(has_face(v) for v in o)
    FE = [{"id": "f1", "type": "text", "x": 64, "y": 64, "w": 400, "h": 80, "text": "본문 글", "size": 20, "face": "Noto Serif KR"},
          {"id": "f2", "type": "rect", "x": 64, "y": 200, "w": 200, "h": 80, "fill": "#DEEBF7", "text": "도형", "size": 18, "face": "Segoe UI"},
          {"id": "f3", "type": "table-obj", "x": 500, "y": 64, "w": 400, "h": 144, "cols": [{"w": 200}, {"w": 200}],
           "rows": [{"h": 48, "cells": ["가", "나"]}, {"h": 48, "cells": [{"v": "다", "face": "Gulim"}, "라"]}, {"h": 48, "cells": ["마", "바"]}], "style": {"header": False, "size": 14, "face": "Arial"}}]
    rf, fdata = package(FE)
    f0 = clip_paste.convert(fdata)["els"] if fdata else []
    f1 = clip_paste.convert(fdata, face=True)["els"] if fdata else []
    t("원본 글꼴 - 플래그 없으면 face 없음(전과 같은 결과)", rf.get("ok") and len(f0) == 3 and not has_face(f0), f0)
    fb = {e["type"]: e for e in f1}
    ftab = fb.get("table-obj", {})
    t("원본 글꼴 - 플래그 있으면 글 상자 · 도형 face", fb.get("text", {}).get("face") == "Noto Serif KR" and fb.get("rect", {}).get("face") == "Segoe UI", [e.get("face") for e in f1])
    t("원본 글꼴 - 표: 가장 많은 글꼴 → style.face · 다른 칸만 칸 face", ftab.get("style", {}).get("face") == "Arial" and ftab["rows"][1]["cells"][0] == {"v": "다", "face": "Gulim"}
      and ftab["rows"][0]["cells"] == ["가", "나"] and ftab["rows"][2]["cells"] == ["마", "바"], ftab)
    strip = lambda o: ({k: strip(v) for k, v in o.items() if k != "face"} if isinstance(o, dict) else [strip(v) for v in o] if isinstance(o, list) else o)  # noqa: E731
    cnorm = lambda c: c if isinstance(c, str) else (strip(c)["v"] if list(strip(c)) == ["v"] else strip(c))  # noqa: E731
    t("원본 글꼴 - face 말고는 플래그 없을 때와 같다(face 만 있던 칸은 글만)", json.dumps([strip(e) for e in f1[:2]]) == json.dumps(f0[:2]) and strip(ftab.get("style", {})) == f0[2]["style"]
      and [[cnorm(c) for c in r["cells"]] for r in ftab["rows"]] == [r["cells"] for r in f0[2]["rows"]], [f0, f1])

    def rezip_draw(data, fn):
        src = zipfile.ZipFile(io.BytesIO(data))
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as z:
            for n in src.namelist():
                b = src.read(n)
                z.writestr(n, fn(b) if n.startswith("clipboard/drawings/") and n.endswith(".xml") and "_rels" not in n else b)
        return buf.getvalue()
    if fdata:
        th = clip_paste.convert(rezip_draw(fdata, lambda b: re.sub(rb'typeface="[^"]*"', b'typeface="+mn-lt"', b)), face=True)["els"]
        t("원본 글꼴 - 테마 참조(+mn-lt)는 이름이 아니라 버린다(덱 글꼴)", len(th) == 3 and not has_face(th), [e.get("face") for e in th])
        ea = clip_paste.convert(rezip_draw(fdata, lambda b: re.sub(rb'<a:latin [^>]*/>', b"", b)), face=True)["els"]
        t("원본 글꼴 - a:latin 이 없으면 a:ea", {e["type"]: e.get("face") for e in ea if e["type"] != "table-obj"} == {"text": "Noto Serif KR", "rect": "Segoe UI"}, [e.get("face") for e in ea])
    import xml.etree.ElementTree as ET
    TX = ('<a:txBody xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"><a:bodyPr/><a:p>'
          '<a:r><a:rPr><a:latin typeface="AAA"/></a:rPr><a:t>{a}</a:t></a:r><a:r><a:rPr><a:latin typeface="BBB"/></a:rPr><a:t>{b}</a:t></a:r>'
          '<a:r><a:rPr><a:latin typeface="+mn-lt"/></a:rPr><a:t>{c}</a:t></a:r></a:p></a:txBody>')
    mix = lambda a, b, c, face=True: clip_paste._text(ET.fromstring(TX.format(a=a, b=b, c=c)), clip_paste.Theme(None), None, face)  # noqa: E731
    t("원본 글꼴 - 섞이면 글자 수가 가장 많은 것 · 테마 참조 글자가 가장 많으면 face 없음 · 플래그 없으면 없음",
      mix("가나다라마", "바", "사아").get("face") == "AAA" and mix("가", "나다라", "마").get("face") == "BBB" and "face" not in mix("가", "나", "다라마바") and "face" not in mix("가나다라마", "바", "사", False))
    t("원본 글꼴 - 이름 정리(1~64자 · 금지 글자 · 테마 참조 · 앞뒤 빈칸)", clip_paste.face_name(" Arial ") == "Arial" and clip_paste.face_name("+mj-ea") == "" and clip_paste.face_name("a;b") == ""
      and clip_paste.face_name("x" * 65) == "" and clip_paste.face_name("") == "" and clip_paste.face_name(None) == "")

    # ---- 차트 - 차트 부품 + 내장 워크북을 싣고, 받을 때는 차트 부품에 저장된 값으로 되돌린다
    CB = {"x": 100, "y": 80, "w": 600, "h": 360, "size": 14, "categories": ["1분기", "2분기", "3분기"],
          "series": [{"name": "매출", "values": [10, 20.5, 30]}, {"name": "이익", "values": [3, None, 9]}]}
    KINDS = ["column", "stackedColumn", "stackedColumn100", "bar", "stackedBar", "stackedBar100", "line", "area", "pie", "doughnut"]
    CH = [dict(CB, id="c%d" % i, type="chart", chart=k) for i, k in enumerate(KINDS)]
    CH.append(dict(CB, id="cc", type="chart", chart="combo", secondaryAxis=True, title="제목 A", labels=True, legend="right", numFmt="#,##0", axisTitle="값", catTitle="분기",
                   colors=["#C00000", "#0F2540"], grid=False, axisMax=50))
    rc, cdata = package(CH + [{"id": "r1", "type": "rect", "x": 10, "y": 10, "w": 50, "h": 50, "fill": "#C00000"}])
    cz = zipfile.ZipFile(io.BytesIO(cdata)) if cdata else None
    cn = set(cz.namelist()) if cz else set()
    t("차트 꾸러미 - 차트 부품 · 그 관계 · 내장 워크북이 차트마다 · 내용 유형 · 도형 관계(chart)", rc.get("ok") and rc.get("format") == "Art::GVML ClipFormat"
      and all(f"clipboard/charts/chart{k}.xml" in cn and f"clipboard/charts/_rels/chart{k}.xml.rels" in cn and f"clipboard/embeddings/Microsoft_Excel_Sheet{k}.xlsx" in cn for k in range(1, len(CH) + 1))
      and cz.read("[Content_Types].xml").decode("utf-8").count("drawingml.chart+xml") == len(CH) and 'Extension="xlsx"' in cz.read("[Content_Types].xml").decode("utf-8")
      and cz.read("clipboard/drawings/_rels/drawing1.xml.rels").decode("utf-8").count("relationships/chart") == len(CH)
      and 'r:id="rId1"' in cz.read("clipboard/charts/chart1.xml").decode("utf-8") and cz.read("clipboard/embeddings/Microsoft_Excel_Sheet1.xlsx")[:2] == b"PK", [rc, sorted(cn)[:6]])
    cr = clip_paste.convert(cdata) if cdata else {"els": [], "skipped": ["없음"]}
    cc = [e for e in cr["els"] if e.get("type") == "chart"]
    t("차트 왕복 - 종류 %d가지 · 자리 · 범주 · 계열 값(빈 칸은 빈 칸) · 건너뛴 것 없음" % len(CH), [e.get("chart") for e in cc] == KINDS + ["combo"] and not cr["skipped"] and len(cr["els"]) == len(CH) + 1
      and all((e["x"], e["y"], e["w"], e["h"]) == (100, 80, 600, 360) and e["categories"] == CB["categories"] and e["series"][0] == CB["series"][0] for e in cc)
      and all(e["series"] == CB["series"] for e in cc if e["chart"] not in ("pie", "doughnut")), [(e.get("chart"), e.get("series")) for e in cc][:3] + cr["skipped"])
    co = cc[-1] if cc else {}
    t("차트 왕복 - 콤보(선 계열 · 보조 축) · 제목 · 범례 자리 · 값 표시 · 색 · 숫자 형식 · 축 제목 · 눈금선 끔 · 고정한 축 최댓값", co.get("lineSeries") == [1] and co.get("secondaryAxis") is True and co.get("title") == "제목 A"
      and co.get("legend") == "right" and co.get("labels") is True and co.get("colors") == ["#C00000", "#0F2540"] and co.get("numFmt") == "#,##0" and co.get("axisTitle") == "값" and co.get("catTitle") == "분기"
      and co.get("grid") is False and co.get("axisMax") == 50, co)
    t("차트 왕복 - 기본값: 범례 아래 · 글자 크기 14 · 스스로 잡힌 축 최댓값은 고정으로 옮기지 않는다 · 원형은 조각 색", cc and cc[0].get("legend") == "bottom" and cc[0].get("size") == 14 and "axisMax" not in cc[0] and "title" not in cc[0]
      and "labels" not in cc[0] and len(cc[8].get("colors") or []) == 3, [cc[0] if cc else None, cc[8].get("colors") if len(cc) > 8 else None])
    r1, d1 = package([dict(CH[0], colors=["#A91F24", "#4C7A9E"])])
    t("차트 하나만 복사해도 도형 형식으로 실린다", r1.get("ok") and r1.get("format") == "Art::GVML ClipFormat" and [e.get("type") for e in clip_paste.convert(d1)["els"]] == ["chart"], r1)

    def rezip(data, name, fn):   # 꾸러미의 한 부품을 고쳐 다시 묶는다(PowerPoint 가 만드는 다른 꼴 흉내)
        src, buf = zipfile.ZipFile(io.BytesIO(data)), io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
            for i in src.infolist():
                z.writestr(i.filename, fn(src.read(i.filename)) if i.filename == name else src.read(i.filename))
        return buf.getvalue()
    if d1:
        odd = clip_paste.convert(rezip(d1, "clipboard/charts/chart1.xml", lambda b: b.replace(b"barChart", b"scatterChart")))
        t("옮길 수 없는 종류(분산형)는 뺀다 - 건너뛴 것에 적는다(화면은 그림으로 붙인다)", odd["els"] == [] and any("차트" in x for x in odd["skipped"]), odd)
        gone = clip_paste.convert(rezip(d1, "clipboard/drawings/_rels/drawing1.xml.rels", lambda b: b.replace(b"../charts/chart1.xml", b"../charts/none.xml")))
        t("차트 부품이 없으면 뺀다(터지지 않는다)", gone["els"] == [] and gone["skipped"] == ["차트"], gone)
        nox = rezip(d1, "clipboard/embeddings/Microsoft_Excel_Sheet1.xlsx", lambda b: b"not a workbook")
        t("내장 워크북은 열지 않는다 - 깨져 있어도 저장된 값으로 옮긴다", [e.get("series") for e in clip_paste.convert(nox)["els"]] == [CB["series"]])
        sch = rezip(d1, "clipboard/charts/chart1.xml", lambda b: b.replace(b'<a:srgbClr val="A91F24"/>', b'<a:schemeClr val="accent2"><a:lumMod val="75000"/></a:schemeClr>', 1))
        c1 = clip_paste.convert(sch)["els"][0].get("colors") or [""]
        t("계열 색이 테마 색(schemeClr + lumMod)이면 꾸러미의 테마로 푼다", bool(re.fullmatch(r"#[0-9A-F]{6}", c1[0] or "")) and c1[0] != "#A91F24", c1)

        # PowerPoint 가 쓰는 꼴의 차트 부품(clip_chart_xml.py - 규격대로 만든 표본)으로 바꿔 끼워 읽는다
        import clip_chart_xml as CX
        th = zipfile.ZipFile(io.BytesIO(d1)).read("clipboard/theme/theme1.xml").decode("utf-8")
        acc = ["#" + re.search(r'<a:accent%d><a:srgbClr val="([0-9A-Fa-f]{6})"' % k, th).group(1).upper() for k in (1, 2, 3)]
        swap = lambda xml: clip_paste.convert(rezip(d1, "clipboard/charts/chart1.xml", lambda b: xml.encode("utf-8")))  # noqa: E731
        r = swap(CX.column())
        e = r["els"][0] if r["els"] else {}
        t("PowerPoint 꼴 - 세로 막대: 계열은 c:order 순 · 빈 값 · 테마 색(둘째는 lumMod 로 어둡게) · 제목(글 조각 이어서) · 범례 아래 · 값 표시 · 글자 크기(축 12pt → 17.7px)",
          e.get("chart") == "column" and [s["name"] for s in e.get("series", [])] == ["첫째", "둘째", "셋째"] and e["series"][0]["values"] == [1.5, None, 3, 4] and e["series"][2]["values"] == [7, 8, 9, 10]
          and e["categories"] == ["가 항목", "나 항목", "다 항목", "라 항목"] and e["colors"][0] == acc[0] and e["colors"][2] == acc[2] and e["colors"][1] != acc[1] and re.fullmatch(r"#[0-9A-F]{6}", e["colors"][1])
          and e.get("title") == "분기 실적" and e.get("legend") == "bottom" and e.get("labels") is True and e.get("size") == 17.7 and "numFmt" not in e and "grid" not in e and "axisMax" not in e
          and not r["skipped"], [e, r["skipped"]])
        r = swap(CX.combo())
        e = r["els"][0] if r["els"] else {}
        t("PowerPoint 꼴 - 막대 + 선: 콤보 · 선 계열 · 보조 축 · 선 색(a:ln) · 숫자 범주 · 축 제목 · 숫자 형식(주 · 보조) · 고정 최댓값 · 눈금선 없음 · 범례 없음 · 제목 없음",
          e.get("chart") == "combo" and e.get("lineSeries") == [1] and e.get("secondaryAxis") is True and e.get("colors") == [acc[0], acc[1]] and e.get("categories") == ["2023", "2024", "2025"]
          and e["series"][1] == {"name": "성장률", "values": [0.1, 0.5, 0.47]} and e.get("axisTitle") == "매출(억)" and e.get("catTitle") == "연도" and e.get("numFmt") == "#,##0" and e.get("numFmt2") == "0%"
          and e.get("axisMax") == 300 and e.get("grid") is False and e.get("legend") == "none" and "title" not in e and "labels" not in e and not r["skipped"], [e, r["skipped"]])
        r = swap(CX.pie())
        e = r["els"][0] if r["els"] else {}
        t("PowerPoint 꼴 - 원형: 조각 색(c:dPt) · 백분율 표시 = 값 표시 · 범례 오른쪽(legendPos 없음) · 글 없는 제목 = 계열 이름 · 글자 크기(범례 10.8pt → 16px) · 축 항목 없음",
          e.get("chart") == "pie" and e.get("colors") == acc and e.get("labels") is True and e.get("legend") == "right" and e.get("title") == "비중" and e.get("size") == 16
          and e["series"] == [{"name": "비중", "values": [60, 30, 10]}] and not any(k in e for k in ("numFmt", "grid", "axisMax", "axisTitle")) and not r["skipped"], [e, r["skipped"]])
        r = swap(CX.bar3d_multilevel())
        e = r["els"][0] if r["els"] else {}
        t("PowerPoint 꼴 - 3차원 누적 가로 막대 → 누적 가로 막대 · 여러 단계 범주는 가장 안쪽 단계 · 범례 위 → 아래",
          e.get("chart") == "stackedBar" and e.get("categories") == ["1월", "2월", "3월"] and [s["values"] for s in e.get("series", [])] == [[1, 2, 3], [4, 5, 6]] and e.get("legend") == "bottom"
          and "title" not in e and not r["skipped"], [e, r["skipped"]])

    # ---- 예제 덱 전수(표 계획 빼고 · 차트 포함) - 변환이 터지지 않고 요소 수가 맞는가
    deck = json.loads((ROOT / "example" / "decks" / "demo.json").read_text(encoding="utf-8"))
    bad, total, nslides = [], 0, 0
    for n, s in enumerate(deck.get("slides", []), 1):
        els = [e for e in s.get("elements", []) if e.get("type") != "plan-table"]
        if not els:
            continue
        res, data = package(els)
        if not res.get("ok") or not data:
            bad.append((n, "패키지", res))
            continue
        try:
            rr = clip_paste.convert(data)
        except Exception as e:  # noqa: BLE001
            bad.append((n, "변환", repr(e)))
            continue
        nslides += 1
        total += len(rr["els"])
        if not rr["els"]:
            bad.append((n, "빈 결과", len(els)))
    t(f"예제 덱 전수 - {nslides}장 · 요소 {total}개 변환(실패 0)", not bad and nslides > 0, bad[:5])

# Word 그림 주소(0.25.202) - 이 PC 클립보드 HTML 에 그대로 있고 임시 폴더의 msohtmlclip* 그림일 때만 읽는다
#   임시 폴더 뿌리를 시험 폴더로 바꿔 끼워(_temp_roots) 사용자 임시 폴더에 아무것도 만들지 않는다
with tmpfiles.temp_dir("clipw-test") as d:
    old_roots = clip_paste._temp_roots
    clip_paste._temp_roots = lambda: [d.resolve()]
    try:
        img = d / "msohtmlclip1" / "01" / "clip_image001.png"
        img.parent.mkdir(parents=True)
        img.write_bytes(b"\x89PNG\r\n\x1a\nfake")
        other = d / "secret.png"
        other.write_bytes(b"\x89PNG\r\n\x1a\nsecret")
        txt = d / "msohtmlclip1" / "01" / "clip_filelist.xml"
        txt.write_text("<xml/>", encoding="utf-8")
        url = img.resolve().as_uri()
        html = f'<img src="{url}">'
        got = clip_paste.word_image(url, html)
        t("word_image - 클립보드 HTML 에 있는 msohtmlclip 그림 → 바이트 · 확장자", got == (img.read_bytes(), ".png"), got)
        t("word_image - HTML 에 없는 주소는 거절", clip_paste.word_image(url, "<p>다른 것</p>") is None)
        t("word_image - msohtmlclip 밖 파일 거절", clip_paste.word_image(other.resolve().as_uri(), f'<img src="{other.resolve().as_uri()}">') is None)
        t("word_image - 그림이 아닌 파일 거절", clip_paste.word_image(txt.resolve().as_uri(), f'<a href="{txt.resolve().as_uri()}">') is None)
        up = (d / "msohtmlclip1" / ".." / "secret.png")
        t("word_image - .. 로 빠져나가기 거절", clip_paste.word_image(up.as_uri() if up.is_absolute() else "file:///x", f'<img src="{up.as_uri()}">') is None)
        t("word_image - file: 아닌 주소 거절", clip_paste.word_image("https://example.com/a.png", '<img src="https://example.com/a.png">') is None)
    finally:
        clip_paste._temp_roots = old_roots

# Excel XML Spreadsheet → 수식(0.25.202) - ss:Index · MergeAcross 로 칸 자리를 센다
XLS = """<?xml version="1.0"?>
<Workbook xmlns="urn:schemas-microsoft-com:office:spreadsheet" xmlns:ss="urn:schemas-microsoft-com:office:spreadsheet">
 <Worksheet ss:Name="Sheet1"><Table ss:ExpandedColumnCount="4" ss:ExpandedRowCount="3">
  <Row><Cell><Data ss:Type="Number">10</Data></Cell><Cell ss:MergeAcross="1"><Data ss:Type="String">합침</Data></Cell><Cell ss:Formula="=RC[-3]*2"><Data ss:Type="Number">20</Data></Cell></Row>
  <Row><Cell ss:Index="2" ss:Formula="=SUM(R[-1]C[-1]:R[-1]C[-1])"><Data ss:Type="Number">10</Data></Cell></Row>
  <Row ss:Index="3"><Cell ss:Formula="=R1C1&amp;&quot;원&quot;"><Data ss:Type="String">10원</Data></Cell></Row>
 </Table></Worksheet></Workbook>""".encode("utf-8") + b"\x00"
xr = clip_paste.xls_formulas(XLS)
t("xls_formulas - 칸 자리(MergeAcross · Index) · 수식 R1C1 그대로 · 크기", xr["formulas"] == [[0, 3, "=RC[-3]*2"], [1, 1, "=SUM(R[-1]C[-1]:R[-1]C[-1])"], [2, 0, "=R1C1&\"원\""]] and xr["rows"] == 3 and xr["cols"] == 4, xr)
# E2/E4(1285085) - ss:Type="String" 칸 글 = texts(수식 칸 · 숫자 칸 · 빈칸뿐인 글은 빼고 · 줄바꿈 · 줄 끝 빈칸 그대로)
t("xls_formulas - texts = 글 칸(수식 칸 '10원' 은 빼고 · 합친 칸 자리 그대로)", xr.get("texts") == [[0, 1, "합침"]], xr.get("texts"))
XLS2 = """<?xml version="1.0"?>
<Workbook xmlns="urn:schemas-microsoft-com:office:spreadsheet" xmlns:ss="urn:schemas-microsoft-com:office:spreadsheet">
 <Worksheet ss:Name="S"><Table>
  <Row><Cell><Data ss:Type="String">2026-03-27</Data></Cell><Cell><Data ss:Type="String">1</Data></Cell><Cell><Data ss:Type="String">a &#10;b</Data></Cell></Row>
  <Row><Cell><Data ss:Type="Number">5</Data></Cell><Cell><Data ss:Type="DateTime">2026-03-27T00:00:00.000</Data></Cell><Cell><Data ss:Type="String">   </Data></Cell><Cell ss:Index="5"><Data ss:Type="String"><B>굵</B>은 글</Data></Cell></Row>
 </Table></Worksheet></Workbook>""".encode("utf-8")
x2 = clip_paste.xls_formulas(XLS2)
t("xls_formulas - texts: 날짜 · 숫자처럼 보이는 글 칸 · 줄 끝 빈칸 + 줄바꿈 유지 · 숫자/날짜 칸과 빈칸뿐인 글은 뺌 · ss:Index · 안쪽 서식 글 이음", x2["texts"] == [[0, 0, "2026-03-27"], [0, 1, "1"], [0, 2, "a \nb"], [1, 4, "굵은 글"]] and x2["formulas"] == [] and x2["cols"] == 5, x2)
for name, bad_x in (("DOCTYPE", b'<?xml version="1.0"?><!DOCTYPE x [<!ENTITY e "x">]><Workbook/>'), ("표 없음", b'<Workbook xmlns="urn:schemas-microsoft-com:office:spreadsheet"/>')):
    try:
        clip_paste.xls_formulas(bad_x)
        t(f"xls_formulas - {name} 거절", False)
    except ValueError:
        t(f"xls_formulas - {name} 거절", True)

# ---- P3 · 0.25.213: PowerPoint 가 표를 그림(a:pic '표 n')으로 실은 것 → 그림은 넣고 알림 / mc:AlternateContent → Choice 또는 Fallback · 둘 다 못 읽으면 알림
_r3, d3 = package([ELS[0], ELS[7]])
if d3:
    def redraw(data, fn):
        src, buf = zipfile.ZipFile(io.BytesIO(data)), io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
            for i in src.infolist():
                b = src.read(i.filename)
                z.writestr(i.filename, fn(b.decode("utf-8")).encode("utf-8") if i.filename == "clipboard/drawings/drawing1.xml" else b)
        return buf.getvalue()
    MCNS = 'xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006"'
    pic_named = lambda nm: lambda x: re.sub(r'(<a:nvPicPr><a:cNvPr [^>]*?name=")[^"]*(")', lambda m: m.group(1) + nm + m.group(2), x, count=1)  # noqa: E731
    for nm in ("표 3", "Table 12"):
        r = clip_paste.convert(redraw(d3, pic_named(nm)))
        t(f"그림 이름 '{nm}'(PowerPoint 가 표를 그림으로 실음) → 그림은 그대로 넣고 skipped 에 '표(그림으로 붙음 …)'", [e["type"] for e in r["els"]].count("image") == 1 and any(s.startswith("표(그림으로 붙음") for s in r["skipped"]), r["skipped"])
    r = clip_paste.convert(redraw(d3, pic_named("그림 5")))
    t("보통 그림 이름이면 알림 없음", not any(s.startswith("표(") for s in r["skipped"]), r["skipped"])

    def wrap_sp(choice_inner, fallback=True):
        def f(x):
            m = re.search(r"<a:sp>.*?</a:sp>", x, re.S)
            sp = m.group(0)
            alt = f'<mc:AlternateContent {MCNS}><mc:Choice Requires="a14">{choice_inner(sp)}</mc:Choice>' + (f"<mc:Fallback>{sp}</mc:Fallback>" if fallback else "") + "</mc:AlternateContent>"
            return x[:m.start()] + alt + x[m.end():]
        return f
    base = [e["type"] for e in clip_paste.convert(d3)["els"]]
    r = clip_paste.convert(redraw(d3, wrap_sp(lambda sp: sp, fallback=False)))
    t("mc:AlternateContent - Choice 가 읽는 도형이면 Choice 를 읽는다(요소 그대로)", [e["type"] for e in r["els"]] == base and not r["skipped"], ([e["type"] for e in r["els"]], base, r["skipped"]))
    r = clip_paste.convert(redraw(d3, wrap_sp(lambda sp: '<a14:foo xmlns:a14="http://schemas.microsoft.com/office/drawing/2010/main"/>')))
    t("mc:AlternateContent - Choice 가 모르는 것이면 Fallback 을 읽는다", [e["type"] for e in r["els"]] == base and not r["skipped"], ([e["type"] for e in r["els"]], base, r["skipped"]))
    r = clip_paste.convert(redraw(d3, wrap_sp(lambda sp: '<a14:foo xmlns:a14="http://schemas.microsoft.com/office/drawing/2010/main"/>', fallback=False)))
    t("mc:AlternateContent - 둘 다 못 읽으면 그 도형은 빠지고 skipped 에 남는다(조용히 버리지 않음)", len(r["els"]) == len(base) - 1 and any("대체 내용" in s for s in r["skipped"]), ([e["type"] for e in r["els"]], r["skipped"]))
else:
    print("SKIP P3 · AlternateContent - 꾸러미를 못 만듦", _r3)

print("RESULT", "FAIL" if fail else "OK")
sys.exit(fail)
