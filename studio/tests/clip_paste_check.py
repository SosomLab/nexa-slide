#!/usr/bin/env python3
"""PowerPoint 도형 → 슬라이드 요소(clip_paste.py) - 왕복(요소 → clip_native 의 Art::GVML → clip_paste.convert → 요소)이 같은 자리 · 채움 · 글 · 선을 돌려주는가,
이 PC 의 붙여넣기인가(그림 · 글 해시) 판정, 해로운 입력(DOCTYPE · zip 아님) 거절, 예제 덱 전수 변환.
클립보드에는 쓰지 않는다(clipboard_read 는 읽기만) · PowerPoint 를 띄우지 않는다. 실제 PowerPoint 에서 복사한 것을 붙이는 확인은 사람이 한다.
실행: python studio/tests/clip_paste_check.py
"""
import hashlib, io, json, os, subprocess, sys, zipfile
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
    t("text - 자리 · 두 줄 · 기울임 · 줄 간격 · 여백", box(e2, ELS[1]) and e2.get("text") == "첫 줄\n둘째 줄 *기울임*" and near(e2.get("lineHeight"), 1.5, 0.01)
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

    # ---- 예제 덱 전수(차트 · 표 계획 빼고) - 변환이 터지지 않고 요소 수가 맞는가
    deck = json.loads((ROOT / "example" / "decks" / "demo.json").read_text(encoding="utf-8"))
    bad, total, nslides = [], 0, 0
    for n, s in enumerate(deck.get("slides", []), 1):
        els = [e for e in s.get("elements", []) if e.get("type") not in ("chart", "plan-table")]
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
for name, bad_x in (("DOCTYPE", b'<?xml version="1.0"?><!DOCTYPE x [<!ENTITY e "x">]><Workbook/>'), ("표 없음", b'<Workbook xmlns="urn:schemas-microsoft-com:office:spreadsheet"/>')):
    try:
        clip_paste.xls_formulas(bad_x)
        t(f"xls_formulas - {name} 거절", False)
    except ValueError:
        t(f"xls_formulas - {name} 거절", True)

print("RESULT", "FAIL" if fail else "OK")
sys.exit(fail)
