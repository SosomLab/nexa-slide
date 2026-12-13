#!/usr/bin/env python3
"""[초안 0.25.204 · 아직 돌리지 않음] 차트 주고받기(1221f6b) - /api/clip-paste · /api/clip-native 처리기 시험. 서버를 띄우지 않고 처리기를 가짜 요청으로 부른다(clip_native_handler_test 방식).
clip_paste.clipboard_read · clip_native.clipboard_has · clipboard_add 를 바꿔치기해(끝나면 꼭 되돌린다) 사용자 클립보드를 건드리지 않는다.
꾸러미는 실제 clip_native.py --out(하위 프로세스 · 클립보드 안 씀)으로 만들고, PowerPoint 꼴 차트 부품은 clip_chart_xml.py 표본으로 바꿔 끼운다. python-pptx 가 없으면 SKIP.
작업 공간 = example 사본(임시 폴더 · tmpfiles). PowerPoint 를 띄우지 않는다.
실행: python studio/tests/clip_chart_handler_test.py
"""
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
STUDIO, ROOT = HERE.parent, HERE.parent.parent
sys.path.insert(0, str(STUDIO))
sys.path.insert(0, str(HERE))
import tmpfiles  # noqa: E402
import clip_chart_xml as CX  # noqa: E402

for _s in (sys.stdout, sys.stderr):
    _s.reconfigure(encoding="utf-8", errors="replace")

FAILS = []
MARK = "abc123xyz0"
PNG = b"\x89PNG\r\n\x1a\n" + b"\x00\x00\x00\x00IHDR" + b"\x00" * 4 + b"\x00\x00\x00\x00IEND\xaeB`\x82" + b"\x00" * 7   # 끝 군더더기 = 클립보드 메모리 올림 흉내
CHART = {"id": "c1", "type": "chart", "chart": "column", "x": 100, "y": 80, "w": 600, "h": 360, "size": 14, "categories": ["1분기", "2분기", "3분기"],
         "series": [{"name": "매출", "values": [10, 20.5, 30]}, {"name": "이익", "values": [3, None, 9]}]}
RECT = {"id": "r1", "type": "rect", "x": 10, "y": 10, "w": 50, "h": 50, "fill": "#C00000"}
BARE = {"id": "c0", "type": "chart", "x": 0, "y": 0, "w": 100, "h": 100}   # 데이터 없는 차트


def t(name, cond, d=None):
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else " :: " + str(d)[:600]))
    if not cond:
        FAILS.append(name)


def package(els, ws):
    """요소들 → Art::GVML 꾸러미(clip_native.py --out - 서버가 부르는 길 · 클립보드 안 씀) → (결과, 바이트)"""
    with tmpfiles.temp_dir("clipch-pkg") as d:
        f, out = d / "req.json", d / "out.bin"
        f.write_text(json.dumps({"els": els, "n": 1}, ensure_ascii=False), encoding="utf-8")
        r = subprocess.run([sys.executable, str(STUDIO / "clip_native.py"), str(f), "--out", str(out), "-W", str(ws)],
                           capture_output=True, timeout=180, env={**os.environ, "PYTHONIOENCODING": "utf-8"}, cwd=str(ROOT))
        try:
            res = json.loads((r.stdout.decode("utf-8", "replace").strip().splitlines() or ["{}"])[-1])
        except ValueError:
            res = {"raw": (r.stdout + r.stderr).decode("utf-8", "replace")[-300:]}
        return res, (out.read_bytes() if out.exists() else None)


def rezip(data, name, fn):
    src, buf = zipfile.ZipFile(io.BytesIO(data)), io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for i in src.infolist():
            z.writestr(i.filename, fn(src.read(i.filename)) if i.filename == name else src.read(i.filename))
    return buf.getvalue()


def run(ws):
    os.environ.update({"NEXA_SLIDE_WORKSPACE": str(ws), "NEXA_SLIDE_USER_DIR": str(ws.parent / "user"), "NEXA_SLIDE_PROJECTS": str(ws.parent / "projects"),
                       "NEXA_SLIDE_NO_OFFICE": "1", "PYTHONIOENCODING": "utf-8"})
    argv0 = sys.argv
    sys.argv = [argv0[0]]
    try:
        import server
        import clip_native
        import clip_paste
    finally:
        sys.argv = argv0
    if os.name != "nt":
        print("SKIP - Windows 에서만(처리기가 platform 으로 답한다)")
        return
    r0, P_MIX = package([CHART, RECT], ws)
    if r0.get("why") == "pptx" or not P_MIX:
        print("SKIP - 꾸러미를 만들 수 없음(python-pptx?):", r0)
        return
    _, P_ONE = package([CHART], ws)

    clip = {"GVML": None, "PNG": PNG, "formats": 3}
    added, conv_n = [], [0]
    orig = (clip_paste.clipboard_read, clip_paste.convert, clip_native.clipboard_has, clip_native.clipboard_add)
    conv0 = clip_paste.convert
    clip_paste.clipboard_read = lambda *a, **k: dict(clip)
    clip_paste.convert = lambda data: (conv_n.__setitem__(0, conv_n[0] + 1), conv0(data))[1]   # 몇 번 바꿨는가(캐시 확인)
    clip_native.clipboard_has = lambda m: True
    clip_native.clipboard_add = lambda n, d, m=None, **k: (added.append((n, d, m)), "ok")[1]

    class Fake:
        def __init__(self, body):
            raw = json.dumps(body, ensure_ascii=False).encode("utf-8")
            self.headers = {"Content-Length": str(len(raw))}
            self.rfile = io.BytesIO(raw)
            self.out = None

        def body_json(self):
            return server.H.body_json(self)

        def send_json(self, obj, status=200, headers=None):
            self.out = (status, obj)

        def err(self, status, msg):
            self.out = (status, {"error": msg})

    def paste(chart=None, **kw):
        f = Fake({"deck": "demo", "png": hashlib.sha256(clip_paste.png_core(PNG)).hexdigest(), **({"chart": chart} if chart is not None else {}), **kw})
        server.H.api_post_clip_paste(f, None, {})
        return f.out

    def native(els):
        f = Fake({"deck": "demo", "n": 1, "marker": MARK, "els": els})
        server.H.api_post_clip_native(f, None, {})
        return f.out

    types = lambda r: [e.get("type") for e in (r[1].get("els") or [])]  # noqa: E731
    try:
        # ① 슬라이드(chart:true) - 차트 요소를 받는다
        server.CLIP_PASTE_LAST.clear(); clip["GVML"] = P_MIX
        r = paste(chart=True)
        ch = [e for e in (r[1].get("els") or []) if e.get("type") == "chart"]
        t("① chart:true · 차트 + 사각형 꾸러미 → ok · els [chart, rect] · 차트 값(범주 · 계열) 그대로 · skipped 없음",
          r[0] == 200 and r[1].get("ok") and sorted(types(r)) == ["chart", "rect"] and ch and ch[0].get("chart") == "column"
          and ch[0].get("categories") == CHART["categories"] and ch[0].get("series") == CHART["series"] and not r[1].get("skipped"), r)
        for name, xml, kind in (("세로 막대", CX.column(), "column"), ("콤보", CX.combo(), "combo"), ("원형", CX.pie(), "pie"), ("3차원 누적 가로 막대", CX.bar3d_multilevel(), "stackedBar")):
            server.CLIP_PASTE_LAST.clear(); clip["GVML"] = rezip(P_ONE, "clipboard/charts/chart1.xml", lambda b, x=xml: x.encode("utf-8"))
            r = paste(chart=True)
            t(f"①b PowerPoint 꼴 차트 부품({name}) · chart:true → chart 요소 chart={kind}", r[0] == 200 and r[1].get("ok") and types(r) == ["chart"] and r[1]["els"][0].get("chart") == kind, r)
        server.CLIP_PASTE_LAST.clear(); clip["GVML"] = rezip(P_ONE, "clipboard/charts/chart1.xml", lambda b: b.replace(b"barChart", b"scatterChart"))
        r = paste(chart=True)
        t("①c 옮길 수 없는 종류(분산형)만 · chart:true → 200 {ok:false, reason:empty} · skipped 에 차트", r[0] == 200 and r[1].get("ok") is False and r[1].get("reason") == "empty" and any("차트" in s for s in r[1].get("skipped") or []), r)

        # ② 페이지 · 시트(chart 없음) - 차트는 빠지고 skipped '차트'
        server.CLIP_PASTE_LAST.clear(); clip["GVML"] = P_MIX
        r = paste()
        t("② chart 없음 · 차트 + 사각형 → ok · els [rect] 만 · skipped 에 '차트'", r[0] == 200 and r[1].get("ok") and types(r) == ["rect"] and "차트" in (r[1].get("skipped") or []), r)
        server.CLIP_PASTE_LAST.clear()
        for name, v in (("false", False), ("글 'true'", "true"), ("1", 1)):
            r = paste(chart=v)
            t(f"②b chart:{name}(참 True 아님) → 차트 빠짐", r[0] == 200 and "chart" not in types(r), r)

        # ③ 차트뿐 + chart 없음 → empty(화면은 그림으로)
        server.CLIP_PASTE_LAST.clear(); clip["GVML"] = P_ONE
        r = paste()
        t("③ 차트뿐 · chart 없음 → 200 {ok:false, reason:empty, skipped:['차트']}", r == (200, {"ok": False, "reason": "empty", "skipped": ["차트"]}) or (r[0] == 200 and r[1].get("reason") == "empty" and "차트" in r[1].get("skipped", [])), r)
        r = paste(chart=True)
        t("③b 같은 꾸러미 · chart:true → ok · els [chart]", r[0] == 200 and r[1].get("ok") and types(r) == ["chart"], r)

        # ④ 캐시(CLIP_PASTE_LAST)에도 같은 거름 - 슬라이드 → 페이지 · 페이지 → 슬라이드 순서 둘 다
        server.CLIP_PASTE_LAST.clear(); clip["GVML"] = P_MIX; conv_n[0] = 0
        a, b = paste(chart=True), paste()
        t("④ 같은 꾸러미 슬라이드(chart:true) → 페이지(없음) - 둘째는 캐시(다시 바꾸지 않음) · 페이지에는 차트 안 감 · skipped '차트'",
          conv_n[0] == 1 and "chart" in types(a) and types(b) == ["rect"] and "차트" in (b[1].get("skipped") or []), [conv_n[0], types(a), b])
        server.CLIP_PASTE_LAST.clear(); conv_n[0] = 0
        a, b = paste(), paste(chart=True)
        t("④b 반대 순서(페이지 → 슬라이드) - 캐시에는 거르기 전 것이 남아 슬라이드는 차트를 받음", conv_n[0] == 1 and types(a) == ["rect"] and sorted(types(b)) == ["chart", "rect"], [conv_n[0], types(a), types(b)])
        server.CLIP_PASTE_LAST.clear(); clip["GVML"] = P_ONE; conv_n[0] = 0
        a, b = paste(chart=True), paste()
        t("④c 차트뿐 - 슬라이드 ok 뒤 페이지 → 캐시에서도 empty", conv_n[0] == 1 and types(a) == ["chart"] and b[1].get("reason") == "empty", [conv_n[0], a, b])

        # ⑤ 보내기 - /api/clip-native 차트만 → 차트 부품 + 내장 워크북 · 데이터 없는 차트뿐 → type
        server.CLIP_NATIVE_LAST.clear(); added.clear()
        r = native([CHART])
        names = set(zipfile.ZipFile(io.BytesIO(added[-1][1])).namelist()) if added else set()
        t("⑤ clip-native 차트만 → ok · format Art::GVML · 덧붙인 꾸러미에 clipboard/charts/chart1.xml · 그 관계 · embeddings/Microsoft_Excel_Sheet1.xlsx",
          r[0] == 200 and r[1].get("ok") and r[1].get("format") == "Art::GVML ClipFormat" and added and added[-1][0] == "Art::GVML ClipFormat"
          and {"clipboard/charts/chart1.xml", "clipboard/charts/_rels/chart1.xml.rels", "clipboard/embeddings/Microsoft_Excel_Sheet1.xlsx"} <= names, [r, sorted(names)[:8]])
        if added:
            xl = zipfile.ZipFile(io.BytesIO(added[-1][1])).read("clipboard/embeddings/Microsoft_Excel_Sheet1.xlsx")
            t("⑤b 내장 워크북 = xlsx(zip · PK)", xl[:2] == b"PK", xl[:8])
            back = clip_paste.convert(added[-1][1])["els"]
            t("⑤c 보낸 꾸러미를 다시 받으면 같은 차트(왕복)", [e.get("type") for e in back] == ["chart"] and back[0].get("series") == CHART["series"], back)
        r = native([CHART, RECT])
        t("⑤d 차트 + 사각형 → ok · 도형 형식", r[0] == 200 and r[1].get("ok") and r[1].get("format") == "Art::GVML ClipFormat", r)
        r = native([BARE])
        t("⑤e 데이터 없는 차트뿐 → 200 {ok:false, reason:type}(off 없음)", r == (200, {"ok": False, "reason": "type"}), r)
    finally:
        clip_paste.clipboard_read, clip_paste.convert, clip_native.clipboard_has, clip_native.clipboard_add = orig   # 바꿔치기를 꼭 되돌린다
    t("바꿔치기 되돌림", (clip_paste.clipboard_read, clip_paste.convert, clip_native.clipboard_has, clip_native.clipboard_add) == orig)
    t("끝나면 잠금이 풀려 있음", not server.CLIP_NATIVE_LOCK.locked())


def main():
    cwd = os.getcwd()
    with tmpfiles.temp_dir("clipch") as d:
        ws = Path(d) / "ws"
        shutil.copytree(ROOT / "example", ws, ignore=shutil.ignore_patterns(".git", "out", ".history", ".trash"))
        try:
            os.chdir(ws)
            run(ws)
        finally:
            os.chdir(cwd)
    print("RESULT " + (f"FAIL {len(FAILS)}" if FAILS else "PASS"))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
