#!/usr/bin/env python3
"""[초안 0.25.199 · 아직 돌리지 않음] /api/clip-native(요소 복사에 PowerPoint 고유 형식 덧붙이기 - ac060be + b67f616 + 9d7646a) 서버 판정 시험.
9d7646a 계약: 본문 {deck, n, els[], marker, fontPreset?} → 200 {ok:true, bytes, format} | 200 {ok:false, reason: gone|busy|type|platform|disabled|pptx, off?}
            오류 = 400(els · marker 꼴 · marker 가 문자열 아님) · 404(덱 · 허브 직접) · 413 · 500 · 504.  판정 순서: platform → disabled → 413 → 404(덱) → 400 → gone/busy

기본(클립보드 읽기만 - 사용자 클립보드를 바꾸지 않는다):
  ④ 표식이 클립보드에 없음 → 200 {ok:false, reason:gone}(하위 프로세스 전 - 빠르게 · 형식 목록 그대로) · 400(marker 꼴 · 숫자 marker · els 없음/빈/꼴 틀림) · 404(덱)
  ⑤ 작업 공간 nexa-slide.json nativeClipboard:false → 200 {ok:false, reason:disabled, off:true}(서버 다시 띄움 - CONFIG 는 시작 때 읽는다)
선택:
  --hub              ⑦ 허브 직접 /api/clip-native → 404 · 중계 /w/<id>/api/clip-native → ④ 와 같은 판정(허브 서비스를 띄운다 - 처음엔 따로 확인)
  --write-clipboard  ★ 사용자 알림 뒤에만 ★ 성공 경로(200) - 시험이 CF_HTML 에 표식을 넣는다 = 사용자 클립보드를 덮어쓴다.
                     환경 변수 NEXA_CLIP_WRITE_OK=1 도 있어야 돈다.
실행: NEXA_SLIDE_NO_OFFICE=1 python studio/tests/clip_native_api_test.py [--hub] [--write-clipboard]
포트: 작업 공간 서버 5669 · 허브 5670(다른 시험 · 운영 5599/5600/5601/5605 와 겹치지 않게)
"""
import ctypes
import json
import os
import secrets
import string
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
STUDIO = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(STUDIO))
import testlock  # noqa: E402,F401 - 이 PC 에서 시험은 한 번에 하나(협업 full 검증 중이면 여기서 기다린다)
import tmpfiles  # noqa: E402
import srvwait  # noqa: E402

for _s in (sys.stdout, sys.stderr):
    _s.reconfigure(encoding="utf-8", errors="replace")

os.environ["NEXA_SLIDE_NO_OFFICE"] = "1"
PORT, HUB_PORT = 5669, 5670
B = f"http://127.0.0.1:{PORT}"
FORMAT = "Art::Table ClipFormat"
FORMAT_SHAPES = "Art::GVML ClipFormat"
WORK = tmpfiles.process_dir("clipnat")   # 이 시험 전용 USER · PROJECTS · 작업 공간(끝나면 지움)
USER, PROJ = WORK / "user", WORK / "projects"
FAILS = []
EL_TABLE = {"id": "T1", "type": "table", "x": 60, "y": 60, "w": 480, "h": 150, "rows": [["a1", "b1"], ["a2", "b2"]], "colW": [1, 1], "size": 16}
EL_OBJ = {"id": "T2", "type": "table-obj", "x": 60, "y": 60, "w": 400, "h": 96, "cols": [{"w": 1}, {"w": 2}],
          "rows": [{"h": 48, "header": True, "cells": ["항목", "내용"]}, {"h": 48, "cells": [{"v": "가", "fill": "#C00000", "color": "#FFFFFF"}, "나"]}]}
EL_RECT = {"id": "R1", "type": "rect", "x": 600, "y": 300, "w": 200, "h": 100, "fill": "#DCE3F0"}
EL_TEXT = {"id": "X1", "type": "text", "x": 60, "y": 400, "w": 300, "h": 60, "text": "글 상자", "size": 20}
EL_CHART = {"id": "C1", "type": "chart", "chart": "bar", "x": 360, "y": 420, "w": 260, "h": 180, "size": 14, "categories": ["가", "나"], "series": [{"name": "계열", "values": [1, 2]}]}
DECK = {"id": "zcnat", "title": "고유 형식", "slides": [{"id": "s1", "elements": [EL_TABLE, EL_OBJ, EL_RECT, EL_TEXT, EL_CHART]}]}


def check(name, cond, extra=""):
    print(("OK  " if cond else "FAIL"), name, "" if cond else str(extra)[:600])
    if not cond:
        FAILS.append(name)


def marker(n=10):
    """서버 꼴([a-z0-9]{6,12}) · 아무도 복사한 적 없는 난수"""
    return "".join(secrets.choice(string.ascii_lowercase + string.digits) for _ in range(n))


# ---------- 클립보드 - 읽기만(형식 목록) ----------
def clip_formats():
    """지금 클립보드의 형식 이름 목록(읽기만) → list | None(Windows 아님 · 잠김)"""
    if os.name != "nt":
        return None
    from ctypes import wintypes
    u = ctypes.windll.user32
    u.OpenClipboard.argtypes = [wintypes.HWND]; u.OpenClipboard.restype = wintypes.BOOL
    u.EnumClipboardFormats.argtypes = [wintypes.UINT]; u.EnumClipboardFormats.restype = wintypes.UINT
    u.GetClipboardFormatNameW.argtypes = [wintypes.UINT, wintypes.LPWSTR, ctypes.c_int]
    for _ in range(12):
        if u.OpenClipboard(None):
            break
        time.sleep(0.05)
    else:
        return None
    out = []
    try:
        f = 0
        while True:
            f = u.EnumClipboardFormats(f)
            if not f:
                break
            buf = ctypes.create_unicode_buffer(256)
            n = u.GetClipboardFormatNameW(f, buf, 256)
            out.append(buf.value if n else f"#{f}")   # 표준 형식(CF_TEXT 등)은 이름이 없다 - 번호로
    finally:
        u.CloseClipboard()
    return out


# ---------- 서버 ----------
def env(ws=None, hub=False):
    e = {k: v for k, v in os.environ.items() if k not in ("NEXA_SLIDE_WORKSPACE", "NEXA_SLIDE_EXPERIMENTAL")}
    e.update({"NEXA_SLIDE_USER_DIR": str(USER), "NEXA_SLIDE_PROJECTS": str(PROJ), "PYTHONIOENCODING": "utf-8", "NEXA_SLIDE_NO_OFFICE": "1"})
    if ws and not hub:
        e["NEXA_SLIDE_WORKSPACE"] = str(ws)
    return e


def workspace(native=None):
    ws = PROJ / "clipnat" / "slides"
    if not (ws / "nexa-slide.json").is_file():
        r = subprocess.run([sys.executable, str(STUDIO / "init_workspace.py"), str(ws.parent), "--title", "clipnat", "--port", str(PORT)],
                           env=env(ws), capture_output=True, text=True, encoding="utf-8", errors="replace")
        if not (ws / "nexa-slide.json").is_file():
            raise SystemExit("FAIL init_workspace - " + (r.stdout + r.stderr)[-400:])
    cfg = json.loads((ws / "nexa-slide.json").read_text(encoding="utf-8"))
    cfg.pop("nativeClipboard", None)
    if native is not None:
        cfg["nativeClipboard"] = native
    (ws / "nexa-slide.json").write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")
    (ws / "decks").mkdir(parents=True, exist_ok=True)
    (ws / "decks" / "zcnat.json").write_text(json.dumps(DECK, ensure_ascii=False), encoding="utf-8")
    return ws


class Server:
    def __init__(self, ws):
        if srvwait.port_busy(PORT):
            raise SystemExit(f"FAIL 시험 포트 {PORT} 가 이미 쓰임 - 남은 서버(test_cleanup.py --dry-run 으로 확인)")
        self.logf = open(WORK / f"server-{int(time.time() * 1000)}.log", "w", encoding="utf-8", errors="replace")
        self.p = subprocess.Popen([sys.executable, str(STUDIO / "server.py"), "--workspace", str(ws), "--port", str(PORT)],
                                  env=env(ws), cwd=str(ws), stdout=self.logf, stderr=subprocess.STDOUT)
        ok, why = srvwait.wait_up(self.p, B + "/api/decks")
        if not ok:
            self.stop()
            raise SystemExit(f"FAIL 서버 시작 - {why}")

    def stop(self):
        self.p.terminate()   # 이 시험이 띄운 프로세스만
        try:
            self.p.wait(timeout=10)
        except subprocess.TimeoutExpired:
            self.p.kill()
        self.logf.close()


def post(path, body, base=B, raw=None, opener=None):
    """→ (상태, JSON, 걸린 초). Origin 머리글 - 쓰기 요청의 출처 확인(origin_ok)을 넘게"""
    data = raw if raw is not None else json.dumps(body, ensure_ascii=False).encode("utf-8")
    rq = urllib.request.Request(base + path, data=data, method="POST", headers={"Content-Type": "application/json", "Origin": base, "Accept": "application/json"})
    t0 = time.time()
    try:
        with (opener.open if opener else urllib.request.urlopen)(rq, timeout=60) as r:
            return r.status, json.loads(r.read() or b"{}"), time.time() - t0
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read() or b"{}"), time.time() - t0
        except ValueError:
            return e.code, {}, time.time() - t0
    except (ConnectionError, urllib.error.URLError) as e:   # 413 - 서버가 본문을 다 읽지 않고 닫으면 보내는 쪽에서 끊김으로 보일 수 있다
        return -1, {"conn": type(e).__name__}, time.time() - t0


def body(**kw):
    b = {"deck": "zcnat", "n": 1, "els": [EL_TABLE], "marker": marker(), "fontPreset": ""}
    b.update(kw)
    return b


# ---------- ④ 판정(클립보드 읽기만) ----------
def gone(s, j):
    return s == 200 and j.get("ok") is False and j.get("reason") == "gone" and not j.get("off")


def judge(prefix, base=B, opener=None):
    f0 = clip_formats()
    s, j, dt = post("/api/clip-native", body(), base, opener=opener)
    f1 = clip_formats()
    # 하위 프로세스(clip_native.py · python-pptx 가져오기 ≈ 1초 이상)를 띄우지 않았다 = 빠르다 · 클립보드 형식 그대로(덧붙이지 않음)
    check(f"{prefix}④a 클립보드에 없는 표식(표 하나) → 200 {{ok:false, reason:gone}}(off 없음) · 빠름(<1.0초) · 형식 목록 그대로 · 고유 형식 없음",
          gone(s, j) and dt < 1.0 and (f0 is None or (f0 == f1 and FORMAT not in (f1 or []) and FORMAT_SHAPES not in (f1 or []))), (s, j, round(dt, 3), f0, f1))
    for name, els in (("table-obj 하나", [EL_OBJ]), ("도형 2개(rect + text)", [EL_RECT, EL_TEXT]), ("차트만", [EL_CHART]), ("표 + 도형 + 차트", [EL_TABLE, EL_RECT, EL_CHART])):
        s, j, _ = post("/api/clip-native", body(els=els), base, opener=opener)
        check(f"{prefix}④a' {name} → 표식이 없으니 같은 판정 gone(종류 판정 type 은 표식이 있을 때만 - 성공 경로에서)", gone(s, j), (s, j))
    for name, mk in (("5자(짧음)", "abc12"), ("대문자", "ABCDEF12"), ("13자(긺)", "a" * 13), ("기호", "abc-def12"), ("따옴표(HTML 깨기)", 'ab"cd12'), ("빈 글", ""),
                     ("숫자(문자열 아님)", 12345678), ("목록", ["abcdef12"]), ("없음(null)", None)):
        s, j, _ = post("/api/clip-native", body(marker=mk), base, opener=opener)
        check(f"{prefix}④b marker 틀림 - {name} → 400", s == 400, (s, j))
    for name, kw in (("els 없음", {"els": None}), ("els 빈 배열", {"els": []}), ("els 가 객체", {"els": EL_TABLE}), ("els 안에 type 없는 것", {"els": [{"id": "z"}]}),
                     ("els 안에 글", {"els": ["table"]}), ("els 301개", {"els": [EL_RECT] * 301}), ("옛 본문(el 하나 · els 없음)", {"els": None, "el": EL_TABLE})):
        bd = body(**kw)
        if bd.get("els") is None:
            bd.pop("els")
        s, j, _ = post("/api/clip-native", bd, base, opener=opener)
        check(f"{prefix}④c {name} → 400", s == 400, (s, j))
    s, j, _ = post("/api/clip-native", body(els=[EL_RECT] * 300), base, opener=opener)
    check(f"{prefix}④c' els 300개(상한) → 400 아님(gone)", gone(s, j), (s, j))
    s, j, _ = post("/api/clip-native", body(deck="nodeck"), base, opener=opener)
    check(f"{prefix}④d 없는 덱 → 404", s == 404, (s, j))
    s, j, _ = post("/api/clip-native", body(deck="../x"), base, opener=opener)
    check(f"{prefix}④d 덱 id 꼴 틀림(../x) → 404", s == 404, (s, j))
    s, j, _ = post("/api/clip-native", body(deck="nodeck", marker="X"), base, opener=opener)
    check(f"{prefix}④d' 덱 판정이 marker 판정보다 먼저(없는 덱 + 틀린 marker → 404)", s == 404, (s, j))
    s, j, _ = post("/api/clip-native", None, base, raw=b"not json", opener=opener)
    check(f"{prefix}④e 본문이 JSON 아님 → 400(500 아님)", s == 400, (s, j))
    for name, raw in (("JSON 배열", b"[1]"), ("숫자", b"12345678"), ("글", '"표"'.encode("utf-8")), ("null", b"null"), ("빈 본문", b"")):
        s, j, _ = post("/api/clip-native", None, base, raw=raw, opener=opener)
        check(f"{prefix}④e' 본문이 객체가 아님({name}) → 400(4d1a854 전에는 500)", s == 400, (s, j))
    if opener is None:   # 머리글만 보낸다 - 서버는 Content-Length 만 보고 413 으로 끊으므로, 본문을 실제로 보내면 보내는 도중 연결이 끊겨(ConnectionAborted) 판정이 흔들린다
        import http.client
        from urllib.parse import urlsplit
        u = urlsplit(base)
        hc = http.client.HTTPConnection(u.hostname, u.port, timeout=30)
        try:
            hc.putrequest("POST", (u.path or "") + "/api/clip-native")
            for k, v in (("Content-Type", "application/json"), ("Origin", base), ("Content-Length", str(4 * 1024 * 1024 + 1))):
                hc.putheader(k, v)
            hc.endheaders()
            s = hc.getresponse().status
        except (OSError, http.client.HTTPException) as e:
            s = type(e).__name__
        finally:
            hc.close()
        check(f"{prefix}④f 4MB 넘는 본문(Content-Length) → 413", s == 413, s)


# ---------- ⑤ 끄기 ----------
def disabled():
    ws = workspace(native=False)
    srv = Server(ws)
    try:
        s, j, _ = post("/api/clip-native", body())
        check("⑤ nativeClipboard:false → 200 {ok:false, reason:disabled, off:true}", s == 200 and j.get("ok") is False and j.get("reason") == "disabled" and j.get("off") is True, (s, j))
        s, j, _ = post("/api/clip-native", body(deck="nodeck", marker="X", els=[]))
        check("⑤' 꺼져 있으면 덱 · 꼴이 틀린 본문도 disabled(끄기가 먼저 - 400/404 아님)", s == 200 and j.get("reason") == "disabled", (s, j))
    finally:
        srv.stop()
    workspace(native=None)


# ---------- ⑦ 허브(선택 --hub) ----------
def hub_relay():
    """허브 서비스(5670)를 이 시험 전용 USER · PROJECTS 로 띄우고: 허브 직접 /api/clip-native → 404 · 작업 공간 중계 /w/<id>/api/clip-native → ④ 판정.
    ★ 처음 돌릴 때 볼 점: service.py 가 띄우는 작업 공간 서버의 포트(--port auto 시작점)가 5599/5600/5601/5605 와 겹치지 않는지 먼저 확인."""
    import http.cookiejar
    hb = f"http://127.0.0.1:{HUB_PORT}"
    USER.mkdir(parents=True, exist_ok=True)
    PROJ.mkdir(parents=True, exist_ok=True)
    s = USER / "settings.json"
    cfg = json.loads(s.read_text(encoding="utf-8")) if s.is_file() else {}
    cfg.update({"hubPort": HUB_PORT, "hubProxy": True, "engine": str(STUDIO.parent)})
    s.write_text(json.dumps(cfg, ensure_ascii=False), encoding="utf-8")
    he = env(hub=True)
    run = lambda *a: subprocess.run([sys.executable, *map(str, a)], env=he, cwd=str(USER), capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180)  # noqa: E731
    print("  ", (run(STUDIO / "service.py", "start").stdout or "").strip()[-160:])
    before = {d.name for d in PROJ.iterdir()}
    op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
    try:
        post("/api/auth/setup", {"id": "admin", "password": "clipnat-pass-123"}, hb, opener=op)
        s1, j1, _ = post("/api/clip-native", body(), hb, opener=op)
        check("⑦a 허브 직접 /api/clip-native → 404(작업 공간 서버에서)", s1 == 404, (s1, j1))
        sc, rc, _ = post("/api/project", {"action": "create", "title": "clipnat 허브", "kind": "deck"}, hb, opener=op)
        url = (rc or {}).get("url") or ""
        base = hb + "/" + url.replace(hb, "").strip("/").split("/studio")[0].strip("/") if url else ""
        check("⑦b 허브에서 작업 공간 만들기 → 주소 /w/<id>", sc == 200 and "/w/" in base, (sc, rc))
        if "/w/" in base:
            rq = urllib.request.Request(base + "/api/deck/zcnat", data=json.dumps(DECK, ensure_ascii=False).encode(), method="PUT",
                                        headers={"Content-Type": "application/json", "Origin": hb})
            try:
                with op.open(rq, timeout=30) as r:
                    put_st = r.status
            except urllib.error.HTTPError as e:
                put_st = e.code
            check("⑦c 중계로 덱 저장 200", put_st == 200, put_st)
            judge("⑦ 중계 · ", base, opener=op)   # 중계도 같은 판정(gone · 400 · 404 · 413)
    finally:
        for d in sorted(PROJ.iterdir()):   # 이 허브가 만든 작업 공간 서버만 내린다
            ws = d / "slides"
            if d.name not in before and (ws / "nexa.py").is_file():
                run(ws / "nexa.py", "stop")
        print("  ", (run(STUDIO / "service.py", "stop").stdout or "").strip()[-160:])


# ---------- ★ 사용자 알림 뒤에만 - 성공 경로(사용자 클립보드를 덮어쓴다) ----------
def put_cf_html(fragment):
    """CF_HTML("HTML Format")에 조각을 쓴다 - 클립보드를 비우고 쓰므로 사용자가 복사해 둔 것이 사라진다"""
    from ctypes import wintypes
    u, k = ctypes.windll.user32, ctypes.windll.kernel32
    u.OpenClipboard.argtypes = [wintypes.HWND]; u.OpenClipboard.restype = wintypes.BOOL
    u.RegisterClipboardFormatW.argtypes = [wintypes.LPCWSTR]; u.RegisterClipboardFormatW.restype = wintypes.UINT
    u.SetClipboardData.argtypes = [wintypes.UINT, wintypes.HANDLE]; u.SetClipboardData.restype = wintypes.HANDLE
    k.GlobalAlloc.argtypes = [wintypes.UINT, ctypes.c_size_t]; k.GlobalAlloc.restype = wintypes.HGLOBAL
    k.GlobalLock.argtypes = [wintypes.HGLOBAL]; k.GlobalLock.restype = ctypes.c_void_p
    k.GlobalUnlock.argtypes = [wintypes.HGLOBAL]
    pre = "<html><body><!--StartFragment-->"
    post_ = "<!--EndFragment--></body></html>"
    head = "Version:0.9\r\nStartHTML:{:010d}\r\nEndHTML:{:010d}\r\nStartFragment:{:010d}\r\nEndFragment:{:010d}\r\n"
    hl = len(head.format(0, 0, 0, 0).encode())
    f8, p8, q8 = fragment.encode("utf-8"), pre.encode(), post_.encode()
    data = head.format(hl, hl + len(p8) + len(f8) + len(q8), hl + len(p8), hl + len(p8) + len(f8)).encode() + p8 + f8 + q8 + b"\0"
    fmt = u.RegisterClipboardFormatW("HTML Format")
    for _ in range(12):
        if u.OpenClipboard(None):
            break
        time.sleep(0.05)
    else:
        return False
    try:
        u.EmptyClipboard()
        h = k.GlobalAlloc(0x0002, len(data))
        p = k.GlobalLock(h)
        ctypes.memmove(p, data, len(data))
        k.GlobalUnlock(h)
        return bool(u.SetClipboardData(fmt, h))
    finally:
        u.CloseClipboard()


def success_path_user_notice_only():
    """★ 사용자 알림 뒤에만 ★ - 표식이 든 HTML 을 클립보드에 쓰고 POST(복사마다 새 표식 - 브라우저가 복사할 때마다 클립보드를 통째로 바꾸는 것과 같게).
    표 1개 → 200 {ok:true, format: Art::Table} · 도형 2개 → Art::GVML · 차트만 → 200 {ok:false, reason:type} · 다른 표식 → gone. 덧붙인 뒤 HTML Format 은 남는다."""
    if os.environ.get("NEXA_CLIP_WRITE_OK") != "1":
        print("SKIP 성공 경로 - 사용자 클립보드를 덮어쓴다(NEXA_CLIP_WRITE_OK=1 + --write-clipboard 일 때만)")
        return
    for name, els, fmt in (("표 1개", [EL_TABLE], FORMAT), ("표 객체 1개", [EL_OBJ], FORMAT), ("도형 2개(rect + text)", [EL_RECT, EL_TEXT], FORMAT_SHAPES),
                           ("표 + 도형(여러 개 = 도형 형식)", [EL_TABLE, EL_RECT], FORMAT_SHAPES)):
        m = marker()
        if not put_cf_html(f'<div data-nexa-clip="{m}"><p>{name}</p></div>'):
            check(f"★ {name} - CF_HTML 에 표식 쓰기", False, "클립보드 잠김")
            continue
        f0 = clip_formats() or []
        s, j, dt = post("/api/clip-native", body(marker=m, els=els))
        f1 = clip_formats() or []
        if s == 200 and j.get("reason") == "pptx":
            print("SKIP 성공 경로 - python-pptx 없음:", j)
            return
        check(f"★ {name} → 200 {{ok:true, bytes>0, format:{fmt}}}", s == 200 and j.get("ok") is True and (j.get("bytes") or 0) > 0 and j.get("format") == fmt, (s, j, round(dt, 2)))
        check(f"★ {name} - 형식 목록에 {fmt} 가 더해지고 HTML Format 은 남음(비우지 않고 덧붙임)", fmt not in f0 and fmt in f1 and "HTML Format" in f1, (f0, f1))
    m = marker()
    put_cf_html(f'<div data-nexa-clip="{m}"><p>차트</p></div>')
    s, j, _ = post("/api/clip-native", body(marker=m, els=[EL_CHART]))
    check("★ 차트만(표식 있음) → 도형 형식으로 실린다(차트 부품 + 내장 워크북)", s == 200 and j.get("ok") is True and j.get("format") == FORMAT_SHAPES, (s, j))
    s, j, _ = post("/api/clip-native", body(marker=m, els=[{"id": "C0", "type": "chart", "x": 0, "y": 0, "w": 100, "h": 100}]))
    check("★ 데이터 없는 차트만(표식 있음) → 200 {ok:false, reason:type}(off 없음)", s == 200 and j.get("ok") is False and j.get("reason") == "type" and not j.get("off"), (s, j))
    s, j, _ = post("/api/clip-native", body(marker=marker()))
    check("★ 같은 클립보드에 다른 표식 → gone", gone(s, j), (s, j))


def main():
    hub = "--hub" in sys.argv
    write = "--write-clipboard" in sys.argv
    if os.name != "nt":
        print("SKIP - Windows 에서만(서버가 501)")
        return 0
    print("클립보드 형식(시작 · 읽기만):", clip_formats())
    ws = workspace()
    srv = Server(ws)
    try:
        judge("")
        if write:
            success_path_user_notice_only()
    finally:
        srv.stop()
    disabled()
    if hub:
        hub_relay()
    print("RESULT " + ("FAIL " + str(len(FAILS)) if FAILS else "PASS"))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
