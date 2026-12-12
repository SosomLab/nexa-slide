# -*- coding: utf-8 -*-
"""/api/clip-png 시험(클립보드 2단계 ddbeab4) - 실제 헤드리스 Chrome 으로 요소만 그린 PNG 를 받는다.
example 을 임시 작업 공간으로 복사해 격리 서버(5668)를 띄우고:
  ① 200 image/png · PNG 머리  ② 그 요소만(투명 바탕 · 다른 요소 없음)  ③ 작은 상자(100×40)도 왼쪽 위에 요소
  ④ 걸린 시간  ⑤ 입력 검사 400/404  ⑥ 끝난 뒤 그 프로필의 chrome.exe · Temp 의 nexa-clip-* 가 남지 않음
Chrome/Edge 가 없으면 건너뜀(종료 코드 0 · '건너뜀').  python studio/tests/clip_png_test.py
"""
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
STUDIO = HERE.parent
sys.path.insert(0, str(STUDIO))
import testlock  # noqa: F401,E402 - 시험은 한 번에 하나
import srvwait  # noqa: E402
import tmpfiles  # noqa: E402

PORT = 5668
FAILS = []


def check(name, ok, extra=""):
    print(("OK  " if ok else "FAIL") + "  " + name + ("" if ok else f" → {str(extra)[:300]}"))
    if not ok:
        FAILS.append(name)


def post(base, body):
    rq = urllib.request.Request(base + "/api/clip-png", data=json.dumps(body).encode(), method="POST",
                                headers={"Content-Type": "application/json", "Origin": base})
    t0 = time.time()
    try:
        with urllib.request.urlopen(rq, timeout=90) as r:
            return r.status, r.headers.get("Content-Type", ""), r.read(), time.time() - t0
    except urllib.error.HTTPError as e:
        return e.code, e.headers.get("Content-Type", ""), e.read(), time.time() - t0


def chrome_count(marker):
    """이 시험의 프로필 경로가 명령줄에 든 chrome.exe 수(명령줄은 출력하지 않는다)."""
    if os.name != "nt":
        return 0
    ps = f"@(Get-CimInstance Win32_Process -Filter \"name='chrome.exe' or name='msedge.exe'\" | Where-Object {{ $_.CommandLine -like '*{marker}*' }}).Count"
    r = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True, timeout=60)
    try:
        return int((r.stdout or "0").strip() or 0)
    except ValueError:
        return -1


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    from PIL import Image
    browsers = [r"C:\Program Files\Google\Chrome\Application\chrome.exe", r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe", r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"]
    if not any(Path(p).exists() for p in browsers) and not shutil.which("chrome"):
        print("건너뜀 - Chrome/Edge 없음")
        return 0
    tmp0 = set(p.name for p in Path(tempfile.gettempdir()).glob("nexa-clip-*"))
    with tmpfiles.temp_dir("clipws") as d:
        ws = d / "example"
        shutil.copytree(STUDIO.parent / "example", ws, ignore=shutil.ignore_patterns("out", ".studio"))
        deck = json.loads((ws / "decks" / "demo.json").read_text(encoding="utf-8"))
        els = {e["id"]: e for e in deck["slides"][0]["elements"]}
        srvwait.must_free(PORT)
        logf = open(d / "server.log", "w", encoding="utf-8")
        env = {**os.environ, "NEXA_SLIDE_NO_OFFICE": "1"}
        srv = subprocess.Popen([sys.executable, str(STUDIO / "server.py"), "--workspace", str(ws), "--port", str(PORT)], cwd=str(ws), env=env,
                               stdout=subprocess.DEVNULL, stderr=logf)
        base = f"http://127.0.0.1:{PORT}"
        try:
            srvwait.must_up(srv, base + "/api/decks", 60)
            e = els["e03"]
            pad = 12
            box = {"x": e["x"] - pad, "y": e["y"] - pad, "w": e["w"] + 2 * pad, "h": e["h"] + 2 * pad}
            st, ct, data, sec = post(base, {"deck": "demo", "n": 1, "ids": ["e03"], "box": box, "scale": 2})
            check("① 200 · image/png · PNG 머리(\\x89PNG)", st == 200 and ct.startswith("image/png") and data[:8] == b"\x89PNG\r\n\x1a\n", f"{st} {ct} {data[:40]!r}")
            check(f"④ 걸린 시간 {sec:.1f}초(60초 안)", sec < 60, sec)
            if st == 200:
                im = Image.open(io.BytesIO(data)).convert("RGBA")
                W, H = im.size
                cw, ch = int(box["w"] * 2), int(box["h"] * 2)
                a = im.getchannel("A")
                crop = im.crop((0, 0, min(cw, W), min(ch, H)))
                ink = crop.getchannel("A").getbbox()
                outside = a.crop((min(cw, W), 0, W, H)).getbbox() if W > cw else None
                below = a.crop((0, min(ch, H), W, H)).getbbox() if H > ch else None
                corner = im.getpixel((1, 1))
                check(f"② 투명 바탕(구석 화소 알파 0) · 창 {W}×{H}", corner[3] == 0, f"구석 {corner}")
                check("  왼쪽 위 상자(w×h ×2) 안에 그림이 있음", bool(ink), ink)
                check("  상자 밖(오른쪽 · 아래)은 비어 있음 = 다른 요소 · 바탕 없음", outside is None and below is None, {"right": outside, "below": below})
                print(f"   (참고) 그림 범위 {ink} · 상자 {cw}×{ch}")
            # ③ 작은 상자 - e02(pill 126×30)를 100×40 근처로
            e = els["e02"]
            box2 = {"x": e["x"] - 4, "y": e["y"] - 4, "w": 100, "h": 40}
            st2, ct2, data2, sec2 = post(base, {"deck": "demo", "n": 1, "ids": ["e02"], "box": box2, "scale": 2})
            ok2, info = st2 == 200, {}
            if ok2:
                im2 = Image.open(io.BytesIO(data2)).convert("RGBA")
                ink2 = im2.crop((0, 0, 200, 80)).getchannel("A").getbbox()
                info = {"size": im2.size, "ink": ink2}
                ok2 = bool(ink2) and ink2[0] < 20 and ink2[1] < 20
            check(f"③ 작은 상자 100×40 - 왼쪽 위에 요소({sec2:.1f}초)", ok2, info or st2)
            # ⑤ 입력 검사
            for body, want, why in (({"deck": "nope", "n": 1, "ids": ["e03"], "box": box}, 404, "없는 덱"),
                                    ({"deck": "demo", "n": 1, "ids": [], "box": box}, 400, "ids 없음"),
                                    ({"deck": "demo", "n": 1, "ids": ["e03"], "box": {"x": 0, "y": 0, "w": 0, "h": 10}}, 400, "w 0"),
                                    ({"deck": "demo", "n": "x", "ids": ["e03"], "box": box}, 400, "n 숫자 아님")):
                s3 = post(base, body)[0]
                check(f"⑤ {why} → {want}", s3 == want, s3)
        finally:
            srv.terminate()
            try:
                srv.wait(timeout=20)
            except Exception:  # noqa: BLE001
                pass
            logf.close()
        time.sleep(2)
        n = chrome_count(".chrome-profile-clip")
        check("⑥ 끝난 뒤 clip 프로필 chrome.exe 남지 않음", n == 0, n)
    left = sorted(set(p.name for p in Path(tempfile.gettempdir()).glob("nexa-clip-*")) - tmp0)
    check("⑥ Temp 에 nexa-clip-* 가 남지 않음", not left, left[:5])
    print("실패:", FAILS or "없음")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
