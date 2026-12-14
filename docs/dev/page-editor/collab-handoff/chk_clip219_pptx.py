# clip219_ui_test 가 남긴 zc9slide 슬라이드 3(F8 - Word 꼴 HTML 을 서식째 붙인 글 상자)을 export_pptx.py 로 내보내
# 슬라이드 XML 의 a:rPr(b · i · u · 색)과 a:t 의 폭 없는 빈칸(U+200B)을 본다. 그 덱으로 check_parity(-W 시험 작업 공간 zc9slide)도 돌린다.
# 실행: clipx_run.py clip219_ui_test 다음에 - python.exe chk_clip219_pptx.py  (시험 잠금을 잡고 돈다 - 시험 작업 공간을 같이 쓴다)
import json
import os
import re
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
STUDIO = Path(__file__).resolve().parents[4] / "studio"
sys.path.insert(0, str(STUDIO / "tests"))
sys.path.insert(0, str(STUDIO))
import testlock  # noqa: E402,F401 - 시험 작업 공간(<임시>/nexa-slide-tests)을 다른 실행과 같이 쓰지 않게
import tmpfiles  # noqa: E402

WORK = Path(os.environ.get("NEXA_TEST_DIR") or Path(tempfile.gettempdir()) / "nexa-slide-tests")
USER, PROJ = WORK / "user", WORK / "projects"
WS = PROJ / "ui시험" / "slides"
ENV = {**os.environ, "NEXA_SLIDE_USER_DIR": str(USER), "NEXA_SLIDE_PROJECTS": str(PROJ), "PYTHONIOENCODING": "utf-8", "NEXA_SLIDE_WORKSPACE": str(WS)}
A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"

deck = json.loads((WS / "decks" / "zc9slide.json").read_text(encoding="utf-8"))
els = deck["slides"][2]["elements"]
print("## 덱 슬라이드 3 요소", len(els), [(e.get("type"), (e.get("text") or "")[:30]) for e in els])
res = {}
with tmpfiles.temp_dir("chk219-") as d:
    out = Path(d) / "zc9slide.pptx"
    r = subprocess.run([sys.executable, str(STUDIO / "export_pptx.py"), "zc9slide", "--out", str(out)], env=ENV, capture_output=True, text=True, encoding="utf-8", errors="replace")
    print("## export rc", r.returncode, (r.stdout + r.stderr).strip()[-300:])
    with zipfile.ZipFile(out) as z:
        xml = z.read("ppt/slides/slide3.xml").decode("utf-8")
import xml.etree.ElementTree as ET  # noqa: E402

root = ET.fromstring(xml)
runs = []
for p in root.iter(A + "p"):
    for rr in p.findall(A + "r"):
        rp, t = rr.find(A + "rPr"), rr.find(A + "t")
        txt = t.text if t is not None and t.text else ""
        at = dict(rp.attrib) if rp is not None else {}
        sf = rp.find(A + "solidFill") if rp is not None else None
        col = sf.find(A + "srgbClr").get("val") if sf is not None and sf.find(A + "srgbClr") is not None else None
        hl = rp.find(A + "highlight") if rp is not None else None
        hlc = hl.find(A + "srgbClr").get("val") if hl is not None and hl.find(A + "srgbClr") is not None else None
        runs.append({"t": txt, "b": at.get("b"), "i": at.get("i"), "u": at.get("u"), "col": col, "hl": hlc})


def find(word):
    return next((x for x in runs if x["t"].replace("​", "").strip() == word), None)


vis = lambda s: s.replace("​", "⟨ZW⟩")  # noqa: E731
chk = {
    "굵게 b=1": (find("굵게") or {}).get("b") == "1",
    "기울임 i=1": (find("기울임") or {}).get("i") == "1",
    "밑줄 u=sng": (find("밑줄") or {}).get("u") == "sng",
    "빨간 글 srgbClr FF0000": ((find("빨간 글") or {}).get("col") or "").upper() == "FF0000",
    "제목 줄 b=1": (find("회의 제목") or {}).get("b") == "1",
}
print("## 확인 a:rPr")
for k, v in chk.items():
    print(("OK  " if v else "FAIL"), k)
print("   형광 run:", find("형광"))
zw_runs = [vis(x["t"]) for x in runs if "​" in x["t"]]
print("## (info) a:t 에 U+200B 가 든 run", len(zw_runs), zw_runs)
print("## (info) 기울임 주변 run", [dict(x, t=vis(x["t"])) for x in runs if "기울임" in x["t"] or "​" in x["t"]][:6])
r = subprocess.run([sys.executable, str(STUDIO / "check_parity.py"), "-W", str(WS), "zc9slide"], env=ENV, capture_output=True, text=True, encoding="utf-8", errors="replace")
tail = [ln for ln in (r.stdout + r.stderr).splitlines() if ln.strip()][-3:]
print("## check_parity -W <시험 작업 공간> zc9slide rc", r.returncode, tail)
print("## RESULT", "OK" if all(chk.values()) else "FAIL")
