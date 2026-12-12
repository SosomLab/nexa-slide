#!/usr/bin/env python3
"""/api/clip-native 처리기(server.H.api_post_clip_native) 시험 - 서버를 띄우지 않고 처리기를 가짜 요청으로 부른다.
clip_native.clipboard_has · clipboard_add 를 바꿔치기해(끝나면 꼭 되돌린다) 사용자 클립보드를 건드리지 않고 성공 경로까지 본다.
패키지 만들기는 실제 clip_native.py 하위 프로세스(--out - 클립보드 안 씀 · python-pptx 필요, 없으면 SKIP).
작업 공간 = example 사본(임시 폴더 · tmpfiles). PowerPoint 를 띄우지 않는다.
실행: python studio/tests/clip_native_handler_test.py
"""
import io
import json
import os
import shutil
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
STUDIO, ROOT = HERE.parent, HERE.parent.parent
sys.path.insert(0, str(STUDIO))
import tmpfiles  # noqa: E402

for _s in (sys.stdout, sys.stderr):
    _s.reconfigure(encoding="utf-8", errors="replace")

FAILS = []
TABLE = {"id": "t1", "type": "table-obj", "x": 64, "y": 200, "w": 600, "h": 96, "cols": [{"w": 200}, {"w": 400}],
         "rows": [{"h": 48, "cells": ["가", "나"]}, {"h": 48, "cells": ["다", "라"]}], "style": {"size": 13}}
BOX = {"id": "e1", "type": "rect", "x": 100, "y": 100, "w": 300, "h": 44, "fill": "#0F2540", "text": "상자"}
MARK = "abc123xyz0"


def t(name, cond, d=None):
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else " :: " + str(d)[:500]))
    if not cond:
        FAILS.append(name)


def run(ws):
    os.environ.update({"NEXA_SLIDE_WORKSPACE": str(ws), "NEXA_SLIDE_USER_DIR": str(ws.parent / "user"), "NEXA_SLIDE_PROJECTS": str(ws.parent / "projects"),
                       "NEXA_SLIDE_NO_OFFICE": "1", "PYTHONIOENCODING": "utf-8"})
    argv0 = sys.argv
    sys.argv = [argv0[0]]   # server 가 가져올 때 명령줄을 읽지 않게
    try:
        import server
        import clip_native
    finally:
        sys.argv = argv0
    if os.name != "nt":
        print("SKIP - Windows 에서만(처리기가 platform 으로 답한다)")
        return
    calls, state = [], {"has": True, "add": "ok"}
    orig = (clip_native.clipboard_has, clip_native.clipboard_add)
    cfg0 = server.CONFIG.get("nativeClipboard", "<없음>")
    clip_native.clipboard_has = lambda m: (calls.append(("has", m)), state["has"])[1]
    clip_native.clipboard_add = lambda n, d, m=None, **k: (calls.append(("add", n, len(d), m)), state["add"])[1]

    class Fake:
        def __init__(self, body, length=None):
            raw = body if isinstance(body, bytes) else json.dumps(body, ensure_ascii=False).encode("utf-8")
            self.headers = {"Content-Length": str(length if length is not None else len(raw))}
            self.rfile = io.BytesIO(raw)
            self.out = None

        def body_json(self):
            return server.H.body_json(self)

        def send_json(self, obj, status=200, headers=None):
            self.out = (status, obj)

        def err(self, status, msg):
            self.out = (status, {"error": msg})

    def call(body, **kw):
        f = Fake(body, **kw)
        t0 = time.time()
        server.H.api_post_clip_native(f, None, {})
        return f.out, round(time.time() - t0, 2)

    ok = lambda b: {"deck": "demo", "n": 1, "marker": MARK, **b}  # noqa: E731
    try:
        server.CLIP_NATIVE_LAST.clear()
        for name, raw in (("JSON 배열", b"[1]"), ("숫자", b"12345678"), ("글", '"표"'.encode("utf-8")), ("null", b"null")):
            r, _ = call(raw)
            t(f"본문이 객체가 아님({name}) = 400", r[0] == 400, r)
        r, _ = call(ok({"els": [TABLE], "deck": "no-such"}))
        t("덱 없음 = 404", r[0] == 404, r)
        r, _ = call(ok({"els": []}))
        t("els 빔 = 400", r[0] == 400, r)
        r, _ = call(ok({"els": [TABLE], "marker": 12345678}))
        t("marker 가 문자열이 아님 = 400", r[0] == 400, r)
        r, _ = call(ok({"els": [TABLE], "marker": "ABC"}))
        t("marker 꼴 틀림 = 400", r[0] == 400, r)
        r, _ = call(ok({"els": [TABLE]}), length=5 * 1024 * 1024)
        t("너무 큼 = 413", r[0] == 413, r)
        t("입력 오류에서는 클립보드를 보지 않음", not calls, calls)

        server.CONFIG["nativeClipboard"] = False
        r, _ = call(ok({"els": [TABLE]}))
        t("꺼짐(nativeClipboard:false) = 200 disabled · off", r == (200, {"ok": False, "reason": "disabled", "off": True}), r)
        server.CONFIG.pop("nativeClipboard", None)

        state["has"] = False
        calls.clear()
        r, _ = call(ok({"els": [TABLE]}))
        t("표식 없음 = 200 gone · 패키지를 만들지 않음 · 덧붙이지 않음", r == (200, {"ok": False, "reason": "gone"}) and [c[0] for c in calls] == ["has"], [r, calls])
        state["has"] = None
        r, _ = call(ok({"els": [TABLE]}))
        t("클립보드 잠김 = 200 busy", r == (200, {"ok": False, "reason": "busy"}), r)

        state["has"] = True
        calls.clear()
        r, d1 = call(ok({"els": [TABLE]}))
        if r[0] == 200 and r[1].get("reason") == "pptx":
            print("SKIP 성공 경로 - python-pptx 없음:", r)
        else:
            t("표 하나 = 표 형식(Art::Table) · 표식을 확인하며 덧붙임", r[0] == 200 and r[1].get("ok") and r[1].get("format") == "Art::Table ClipFormat" and (r[1].get("bytes") or 0) > 0
              and calls and calls[-1][0] == "add" and calls[-1][1] == "Art::Table ClipFormat" and calls[-1][3] == f'data-nexa-clip="{MARK}"', [r, calls])
            r, d2 = call(ok({"els": [TABLE]}))
            t("같은 복사의 둘째 요청 = 다시 만들지 않음(마지막 패키지 · 빠름)", r[1].get("ok") and d2 < max(d1 / 3, 0.05), [d1, d2])
            r, d3 = call(ok({"els": [BOX, TABLE]}))
            t("요소 여러 개 = 도형 형식(Art::GVML) · 다시 만듦", r[1].get("ok") and r[1].get("format") == "Art::GVML ClipFormat" and calls[-1][1] == "Art::GVML ClipFormat", [r, calls[-1:]])
            r, _ = call(ok({"els": [BOX]}))
            t("도형 하나 = 도형 형식", r[1].get("ok") and r[1].get("format") == "Art::GVML ClipFormat", r)
            r, _ = call(ok({"els": [{"id": "c", "type": "chart"}]}))
            t("옮길 것 없음(차트뿐) = 200 type(off 없음)", r == (200, {"ok": False, "reason": "type"}), r)
            state["add"] = "gone"
            r, _ = call(ok({"els": [BOX, TABLE]}))
            t("쓰기 직전에 표식이 사라짐 = 200 gone", r == (200, {"ok": False, "reason": "gone"}), r)
            state["add"] = "busy"
            r, _ = call(ok({"els": [BOX, TABLE]}))
            t("쓰기 때 클립보드 잠김 = 200 busy", r == (200, {"ok": False, "reason": "busy"}), r)
            state["add"] = "ok"
            r, _ = call(ok({"els": [{"id": "x", "type": "table-obj", "cols": "bad"}]}))
            t("만들다 실패 = 500", r[0] == 500, r)
        # 동시 요청 - 다른 요청이 클립보드를 쥐고 있으면 최대 8초 기다린 뒤 busy
        got = server.CLIP_NATIVE_LOCK.acquire(timeout=5)
        try:
            r, dl = call(ok({"els": [TABLE]})) if got else ((None, None), 0)
        finally:
            if got:
                server.CLIP_NATIVE_LOCK.release()
        t("동시 요청(잠금을 쥔 채) = 약 8초 뒤 200 busy", got and r == (200, {"ok": False, "reason": "busy"}) and 7 <= dl <= 12, [got, r, dl])
        t("끝나면 잠금이 풀려 있음", not server.CLIP_NATIVE_LOCK.locked())
    finally:
        clip_native.clipboard_has, clip_native.clipboard_add = orig   # 바꿔치기를 꼭 되돌린다
        if cfg0 == "<없음>":
            server.CONFIG.pop("nativeClipboard", None)
        else:
            server.CONFIG["nativeClipboard"] = cfg0
    t("바꿔치기 되돌림", (clip_native.clipboard_has, clip_native.clipboard_add) == orig)


def main():
    cwd = os.getcwd()
    with tmpfiles.temp_dir("clipnh") as d:
        ws = Path(d) / "ws"
        shutil.copytree(ROOT / "example", ws, ignore=shutil.ignore_patterns(".git", "out", ".history", ".trash"))
        try:
            os.chdir(ws)
            run(ws)
        finally:
            os.chdir(cwd)   # 임시 폴더를 지울 수 있게(Windows - 작업 폴더면 못 지운다)
    print("RESULT " + (f"FAIL {len(FAILS)}" if FAILS else "PASS"))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
