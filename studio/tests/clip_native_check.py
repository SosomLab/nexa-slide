#!/usr/bin/env python3
"""PowerPoint 고유 클립보드 형식(clip_native.py) - 패키지 꼴 · 이 PC 의 브라우저 판정 · 표식이 없으면 쓰지 않음.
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


# ---- 이 PC 의 브라우저에서 온 요청인가
def req(via_hub=False, peer="127.0.0.1", **h):
    hd = {k.replace("_", "-").lower(): v for k, v in h.items()}
    return clip_native.local_request(lambda k: hd.get(k.lower()), via_hub, peer)


t("직접 접속 - 루프백 주소 + 루프백 Origin", req(Host="127.0.0.1:5605", Origin="http://127.0.0.1:5605") and req(Host="localhost:5605", Origin="http://localhost:5605") and req(peer="::1", Host="[::1]:5605", Origin="http://[::1]:5605"))
t("Origin 없음(브라우저가 아니다) · null = 거절", not req(Host="127.0.0.1:5605") and not req(Host="127.0.0.1:5605", Origin="null"))
t("다른 사이트의 Origin = 거절", not req(Host="127.0.0.1:5605", Origin="https://evil.example") and not req(Host="127.0.0.1:5605", Origin="http://127.0.0.1.evil.example"))
t("다른 기기에서 연결(주소가 루프백이 아님) = 거절", not req(peer="192.168.0.7", Host="127.0.0.1:5605", Origin="http://127.0.0.1:5605"))
t("공개 주소 · 내부망 주소로 연 화면 = 거절", not req(Host="slide.example.com", Origin="https://slide.example.com") and not req(Host="192.168.0.5:5605", Origin="http://192.168.0.5:5605"))
t("터널 · 프록시 흔적 = 거절", not req(Host="127.0.0.1:5605", Origin="http://127.0.0.1:5605", Cf_Ray="abc") and not req(Host="127.0.0.1:5605", Origin="http://127.0.0.1:5605", X_Forwarded_For="1.2.3.4")
  and not req(Host="127.0.0.1:5605", Origin="http://127.0.0.1:5605", Cf_Connecting_IP="1.2.3.4"))
t("허브 중계 - 허브가 받은 Host · 허브에 연결한 쪽이 모두 루프백", req(via_hub=True, Host="127.0.0.1:5605", X_Forwarded_Host="localhost:5599", X_Nexa_Peer="127.0.0.1", Origin="http://localhost:5599"))
t("허브 중계 - 허브에 다른 기기가 연결 = 거절(이 서버에 연결한 쪽은 늘 허브다)", not req(via_hub=True, Host="127.0.0.1:5605", X_Forwarded_Host="localhost:5599", X_Nexa_Peer="192.168.0.7", Origin="http://localhost:5599"))
t("허브 중계 - 연결한 쪽 표시가 없음(옛 허브) = 거절", not req(via_hub=True, Host="127.0.0.1:5605", X_Forwarded_Host="localhost:5599", Origin="http://localhost:5599"))
t("허브 중계 - 허브가 공개 주소로 받음 = 거절", not req(via_hub=True, Host="127.0.0.1:5605", X_Forwarded_Host="slide.example.com", X_Nexa_Peer="127.0.0.1", Origin="https://slide.example.com"))
t("허브 중계가 아니면 X-Forwarded-Host · X-Nexa-Peer 를 믿지 않음", not req(peer="192.168.0.7", Host="192.168.0.5:5605", X_Forwarded_Host="localhost:5599", X_Nexa_Peer="127.0.0.1", Origin="http://localhost:5599"))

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


code, res, data = call({"el": EL, "n": 1, "marker": "x"}, "--out", "@out")
if res.get("why") == "pptx":
    print("SKIP 패키지 - python-pptx 없음")
else:
    t("패키지를 만든다", code == 0 and res.get("ok") and data and res.get("bytes") == len(data), res)
    if data:
        import io
        z = zipfile.ZipFile(io.BytesIO(data))
        names = set(z.namelist())
        t("부품 5개(내용 유형 · 관계 · 표 · 테마 · 표→테마 관계)", names == {"[Content_Types].xml", "_rels/.rels", "clipboard/drawings/drawing1.xml", "clipboard/theme/theme1.xml",
                                                              "clipboard/drawings/_rels/drawing1.xml.rels"}, names)
        dr = z.read("clipboard/drawings/drawing1.xml").decode("utf-8")
        t("표 = <a:graphic> 안의 <a:tbl>(PPTX 와 같은 XML) · 열 2 · 행 3", dr.count("<a:graphic ") == 1 and 'uri="http://schemas.openxmlformats.org/drawingml/2006/table"' in dr and dr.count("<a:gridCol") == 2 and dr.count("<a:tr ") == 3, dr[:300])
        t("열 너비 · 행 높이 = EMU(px × 9525)", 'w="1905000"' in dr and 'w="3810000"' in dr and dr.count('h="457200"') == 3, dr[:500])
        t("칸 서식 - 채움 · 글자색 · 굵게 · 글", 'val="C00000"' in dr and 'val="FFFFFF"' in dr and ' b="1"' in dr and "<a:t>가</a:t>" in dr and "나 &lt;&amp;&gt;" in dr, dr[:200])
        t("슬라이드 부품을 가리키는 것이 없다(r:id · 링크)", "r:id" not in dr and "r:embed" not in dr and "hlinkClick" not in dr)
        th = z.read("clipboard/theme/theme1.xml").decode("utf-8")
        t("테마 = <a:clipboardTheme>(themeElements + clrMap)", "<a:clipboardTheme " in th and "<a:themeElements>" in th and '<a:clrMap bg1="lt1" tx1="dk1"' in th and th.rstrip().endswith("</a:clipboardTheme>"), th[:200])
        ct = z.read("[Content_Types].xml").decode("utf-8")
        t("내용 유형 - drawing · theme", "officedocument.drawing+xml" in ct and "officedocument.theme+xml" in ct)

    code, res, _ = call({"el": {**EL, "type": "plan-table"}, "n": 1}, "--out", "@out")
    t("표가 아니면 거절(type)", code != 0 and res.get("ok") is False and res.get("why") == "type", res)
    # 표식이 클립보드의 HTML 에 없으면 쓰지 않는다 - 아무도 복사한 적 없는 표식이라 늘 gone(Windows) · 다른 OS 는 platform. 클립보드는 읽기만 한다
    code, res, _ = call({"el": EL, "n": 1, "marker": 'data-nexa-clip="' + uuid.uuid4().hex + '"'})
    t("클립보드에 그 복사의 표식이 없으면 덧붙이지 않는다", code != 0 and res.get("ok") is False and res.get("why") in (("gone", "busy") if os.name == "nt" else ("platform",)), res)

print("RESULT " + ("FAIL" if fail else "PASS"))
sys.exit(fail)
