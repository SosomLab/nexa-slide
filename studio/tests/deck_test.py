# -*- coding: utf-8 -*-
"""덱 관리(deck_admin) 시험 - 짧은 해시 id 로 만들기·복제·시작 덱·목록(CLI) 과 작업 공간 서버 /api/decks(copy·start) 를 확인한다."""
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

import testlock  # noqa: F401 - 이 PC 에서 시험은 한 번에 하나(고정 포트·임시 폴더를 같이 쓴다, testlock.py)
import srvwait  # noqa: E402
for _s in (sys.stdout, sys.stderr): _s.reconfigure(encoding="utf-8", errors="replace")
HERE = Path(__file__).resolve().parent
STUDIO = HERE.parent
WORK = Path(os.environ.get("NEXA_TEST_DIR") or Path(tempfile.gettempdir()) / "nexa-slide-tests")
USER, PROJ, PORT = WORK / "user", WORK / "projects", 5667
WS = PROJ / "deck시험" / "slides"
ENV = {**os.environ, "NEXA_SLIDE_USER_DIR": str(USER), "NEXA_SLIDE_PROJECTS": str(PROJ), "PYTHONIOENCODING": "utf-8", "NEXA_SLIDE_WORKSPACE": str(WS)}
FAILS = []


def check(name, cond, extra=""):
    print(("OK  " if cond else "FAIL"), name, "" if cond else extra)
    if not cond:
        FAILS.append(name)


def cli(*args):
    r = subprocess.run([sys.executable, str(STUDIO / "deck_admin.py"), *args], env=ENV, cwd=str(WS), capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.returncode, (r.stdout + r.stderr).strip()


LOGF = None


def deck_list_cache(base, req, i3):
    """/api/decks 요약 줄 캐시(DECK_ROWS · 654ce0b) - 저장 · 새 덱 · 복제 · 지우기 · 시작 덱 · 읽기 오류가 바로 목록에 보이는지."""
    row = lambda lst, i: next((x for x in lst if x["id"] == i), None)  # noqa: E731
    lst0 = req("GET", "/api/decks")
    req("GET", "/api/decks")  # 두 번째는 캐시에서
    d = req("GET", f"/api/deck/{i3}")
    d["title"] = "캐시 새 제목"
    v0 = row(lst0, i3)["version"]
    time.sleep(0.05)
    with urllib.request.urlopen(urllib.request.Request(base + f"/api/deck/{i3}?force=1", data=json.dumps(d).encode(), method="PUT",
                                                       headers={"Content-Type": "application/json", "Origin": base}), timeout=60) as r:
        r.read()
    lst = req("GET", "/api/decks")
    r3 = row(lst, i3) or {}
    fv = str((WS / "decks" / f"{i3}.json").stat().st_mtime_ns)
    check("목록 캐시 ① 저장(제목 변경) 직후 새 제목 · 새 version(= 파일 mtime_ns)", r3.get("title") == "캐시 새 제목" and r3.get("version") == fv and fv != v0, str(r3)[:200])
    r = req("POST", "/api/decks", {"action": "create", "title": "캐시 새 덱"})
    n1 = r.get("id")
    r = req("POST", "/api/decks", {"action": "copy", "id": i3, "title": "캐시 복제"})
    n2 = r.get("id")
    lst = req("GET", "/api/decks")
    check("목록 캐시 ② 새 덱 · 복제 직후 목록에 생김", bool(row(lst, n1)) and (row(lst, n2) or {}).get("title") == "캐시 복제", str([x["id"] for x in lst]))
    req("POST", "/api/decks", {"action": "delete", "id": n1})
    req("POST", "/api/decks", {"action": "delete", "id": n2})
    lst = req("GET", "/api/decks")
    check("목록 캐시 ③ 지우기 직후 목록에서 빠짐", not row(lst, n1) and not row(lst, n2), str([x["id"] for x in lst]))
    req("POST", "/api/decks", {"action": "start", "id": i3})
    a = row(req("GET", "/api/decks"), i3) or {}
    req("POST", "/api/decks", {"action": "start", "id": ""})
    b = row(req("GET", "/api/decks"), i3) or {}
    check("목록 캐시 ④ 시작 덱 바꾼 직후 start 반영(켬 → 끔 · 캐시 줄에 남지 않음)", a.get("start") is True and b.get("start") is False, f"{a.get('start')} {b.get('start')}")
    bad = WS / "decks" / "zzbad.json"
    bad.write_text("{ 깨진", encoding="utf-8")
    try:
        e1 = row(req("GET", "/api/decks"), "zzbad") or {}
        bad.write_text(json.dumps({"id": "zzbad", "title": "고친 덱", "slides": []}, ensure_ascii=False), encoding="utf-8")
        e2 = row(req("GET", "/api/decks"), "zzbad") or {}
    finally:
        bad.unlink()
    e3 = row(req("GET", "/api/decks"), "zzbad")
    check("목록 캐시 ⑤ 읽기 오류 덱 줄 그대로 · 고치면 제목 · 지우면 빠짐", str(e1.get("title", "")).startswith("(읽기 오류") and e2.get("title") == "고친 덱" and e3 is None, f"{e1} {e2} {e3}")


def studio_etag(base):
    """엔진 화면 .js · .css = ETag 재검증(304) · HTML = no-store · 파일이 바뀌면(mtime) 200 · HEAD."""
    def get(path, method="GET", inm=None):
        h = {"If-None-Match": inm} if inm else {}
        try:
            with urllib.request.urlopen(urllib.request.Request(base + path, method=method, headers=h), timeout=30) as r:
                return r.status, r.headers, len(r.read())
        except urllib.error.HTTPError as e:
            return e.code, e.headers, 0
    c1, h1, n1 = get("/studio/page.js")
    et, cc = h1.get("ETag"), h1.get("Cache-Control") or ""
    c2, _, n2 = get("/studio/page.js", inm=et)
    check("엔진 .js ① 첫 응답 200 + ETag · private, max-age=0, must-revalidate · If-None-Match → 304(본문 없음)",
          c1 == 200 and n1 > 1000 and bool(et) and "must-revalidate" in cc and "max-age=0" in cc and c2 == 304 and n2 == 0, f"{c1} {et} {cc} {c2} {n2}")
    c3, h3, _ = get("/studio/nexa-shell.css")
    c3b, _, _ = get("/studio/nexa-shell.css", inm=h3.get("ETag"))
    check("엔진 .css ② ETag · 304", c3 == 200 and bool(h3.get("ETag")) and c3b == 304, f"{c3} {h3.get('ETag')} {c3b}")
    p = STUDIO / "page.js"
    st = p.stat()
    try:
        os.utime(p, ns=(st.st_atime_ns, st.st_mtime_ns + 2_000_000_000))  # 내용은 그대로 · 수정 시각만(시험 뒤 되돌림)
        c4, h4, n4 = get("/studio/page.js", inm=et)
    finally:
        os.utime(p, ns=(st.st_atime_ns, st.st_mtime_ns))
    check("엔진 .js ③ 파일이 바뀌면(mtime) 옛 ETag 로도 200 · 새 ETag", c4 == 200 and n4 == n1 and h4.get("ETag") not in (None, et), f"{c4} {h4.get('ETag')} {et}")
    bad = []
    for path in ("/studio/page.html", "/studio/index.html", "/studio/"):
        c, h, _ = get(path)
        if c != 200 or "no-store" not in (h.get("Cache-Control") or "") or h.get("ETag"):
            bad.append((path, c, h.get("Cache-Control"), h.get("ETag")))
    check("엔진 HTML ④ page.html · index.html · /studio/ 는 그대로 no-store(ETag 없음)", not bad, str(bad))
    c5, h5, n5 = get("/studio/page.js", method="HEAD")
    c6, _, _ = get("/studio/page.js", method="HEAD", inm=h5.get("ETag"))
    check("엔진 .js ⑤ HEAD - 200 + ETag(본문 없음) · If-None-Match → 304", c5 == 200 and bool(h5.get("ETag")) and n5 == 0 and c6 == 304, f"{c5} {h5.get('ETag')} {n5} {c6}")


def slow_log():
    """접근 로그 - 300ms 넘은 요청에만 ' · NNNms'(넘지 않은 줄은 전과 같은 꼴)."""
    lines = (WORK / "deck_test.server.log").read_text(encoding="utf-8", errors="replace").splitlines()
    reqs = [l for l in lines if '"GET ' in l or '"POST ' in l or '"PUT ' in l or '"HEAD ' in l]
    tagged = [l for l in reqs if re.search(r" · \d+ms$", l)]
    bad = [l for l in tagged if int(re.search(r" · (\d+)ms$", l).group(1)) < 300]
    plain = [l for l in reqs if l.rstrip().endswith(('" 200 -', '" 304 -')) or re.search(r'" \d{3} (-|\d+)$', l)]
    check("접근 로그 ⑥ 요청 줄 있음 · ' · NNNms' 는 300 이상만 · 나머지는 옛 꼴(\"…\" 코드 크기)",
          len(reqs) > 10 and not bad and len(plain) + len(tagged) == len(reqs), f"reqs={len(reqs)} tagged={len(tagged)} bad={bad[:2]} odd={[l for l in reqs if l not in plain and l not in tagged][:2]}")
    print(f"  (참고) 느린 요청 줄 {len(tagged)}개", *(t[-90:] for t in tagged[:3]), sep="\n    ")


def main():
    for d in (USER, PROJ):
        d.mkdir(parents=True, exist_ok=True)
    if not (WS / "nexa-slide.json").is_file():
        subprocess.run([sys.executable, str(STUDIO / "init_workspace.py"), str(WS.parent), "--title", "deck시험", "--port", str(PORT)], env=ENV, capture_output=True, text=True, encoding="utf-8")
    for f in (WS / "decks").glob("*.json"):
        f.unlink()
    code, out = cli("create", "--title", "첫 덱")
    m = re.search(r"decks[\\/]([a-z][0-9a-f]{7})\.json", out)
    check("create - id 없이 만들면 짧은 해시 id(8자)", code == 0 and m, out[-200:])
    i1 = m.group(1) if m else ""
    d = json.loads((WS / "decks" / f"{i1}.json").read_text(encoding="utf-8")) if i1 else {}
    check("  덱 안 id·제목", d.get("id") == i1 and d.get("title") == "첫 덱", str({k: d.get(k) for k in ("id", "title")}))
    code, out = cli("create", "named", "--title", "이름 준 덱")
    check("create - id 를 주면 그대로", code == 0 and (WS / "decks" / "named.json").is_file(), out[-200:])
    code, out = cli("copy", i1, "--title", "둘째 덱")
    m2 = re.search(r"→ ([a-z][0-9a-f]{7}) ", out)
    check("copy - 새 해시 id·제목", code == 0 and m2 and m2.group(1) != i1, out[-200:])
    i2 = m2.group(1) if m2 else ""
    if i2:
        d2 = json.loads((WS / "decks" / f"{i2}.json").read_text(encoding="utf-8"))
        check("  복제본 id·제목·슬라이드 수", d2.get("id") == i2 and d2.get("title") == "둘째 덱" and len(d2.get("slides", [])) == len(d.get("slides", [])))
    code, out = cli("start", i2)
    cfg = json.loads((WS / "nexa-slide.json").read_text(encoding="utf-8"))
    check("start - nexa-slide.json startDeck", code == 0 and cfg.get("startDeck") == i2, out[-200:])
    code, out = cli("list")
    check("list - ★ 표시", code == 0 and any(l.startswith("★") and i2 in l for l in out.splitlines()), out[-300:])
    code, out = cli("start")
    cfg = json.loads((WS / "nexa-slide.json").read_text(encoding="utf-8"))
    check("start 해제", code == 0 and "startDeck" not in cfg, out[-200:])
    # 서버 API
    srvwait.must_free(PORT)  # 남은 옛 서버에 붙어 돌지 않게(srvwait)
    global LOGF
    LOGF = open(WORK / "deck_test.server.log", "w", encoding="utf-8")
    srv = subprocess.Popen([sys.executable, str(STUDIO / "server.py"), "--workspace", str(WS), "--port", str(PORT)], env=ENV, cwd=str(WS), stdout=subprocess.DEVNULL, stderr=LOGF)
    try:
        base = f"http://127.0.0.1:{PORT}"
        srvwait.must_up(srv, base + "/api/decks", 60)

        def req(method, path, body=None):
            h = {"Accept": "application/json", "Origin": base, "Content-Type": "application/json"}
            with urllib.request.urlopen(urllib.request.Request(base + path, data=json.dumps(body).encode() if body is not None else None, method=method, headers=h), timeout=60) as r:
                return json.loads(r.read())
        r = req("POST", "/api/decks", {"action": "create", "title": "API 덱"})
        check("API create(id 없이)", r.get("ok") and re.fullmatch(r"[a-z][0-9a-f]{7}", r.get("id", "")), str(r)[:200])
        i3 = r.get("id")
        r = req("POST", "/api/decks", {"action": "copy", "id": i3, "title": "API 복제"})
        check("API copy", r.get("ok") and r.get("id") != i3 and any(x["id"] == r.get("id") and x["title"] == "API 복제" for x in r.get("decks", [])), str(r)[:200])
        r = req("POST", "/api/decks", {"action": "start", "id": i3})
        lst = req("GET", "/api/decks")
        check("API start → /api/decks start 표시", r.get("ok") and any(x["id"] == i3 and x.get("start") for x in lst) and sum(1 for x in lst if x.get("start")) == 1, str(lst)[:300])
        r = req("POST", "/api/decks", {"action": "start", "id": ""})
        lst = req("GET", "/api/decks")
        check("API start 해제", r.get("ok") and not any(x.get("start") for x in lst))
        # 내보내기 파일 이름 = 덱 제목(저장은 out/<id>.pptx 그대로)
        r = req("POST", f"/api/export/{i3}")
        check("export 응답 name 이 '덱 제목.pptx'", r.get("ok") and r.get("name") == "API 덱.pptx" and r.get("url", "").startswith(f"/out/{i3}.pptx"), str(r)[:200])
        with urllib.request.urlopen(urllib.request.Request(base + f"/out/{i3}.pptx", method="HEAD"), timeout=30) as h:
            cd = h.headers.get("Content-Disposition") or ""
        check("GET /out/<id>.pptx 의 Content-Disposition 에 제목", "filename*=UTF-8''API%20%EB%8D%B1.pptx" in cd, cd)
        # 그림·산출물은 ETag 재검증(304) - 썸네일을 다시 그릴 때 다시 받지 않게
        with urllib.request.urlopen(base + f"/out/{i3}.pptx", timeout=30) as h:
            et = h.headers.get("ETag"); cc = h.headers.get("Cache-Control") or ""
        code = None
        try:
            urllib.request.urlopen(urllib.request.Request(base + f"/out/{i3}.pptx", headers={"If-None-Match": et or ""}), timeout=30)
        except urllib.error.HTTPError as e:
            code = e.code
        check("ETag + If-None-Match → 304 · must-revalidate", bool(et) and code == 304 and "must-revalidate" in cc, f"etag={et} code={code} cc={cc}")
        deck_list_cache(base, req, i3)
        studio_etag(base)
        # id 없이 부른 /api/history · /api/changes = 400 'deck id required'(2e71851 - 전에는 500 TypeError) · id 있으면 200
        for name in ("history", "changes"):
            code, body = None, ""
            try:
                urllib.request.urlopen(base + f"/api/{name}", timeout=30)
            except urllib.error.HTTPError as e:
                code, body = e.code, e.read().decode("utf-8", "replace")
            check(f"GET /api/{name}(id 없음) → 400 deck id required", code == 400 and "deck id required" in body, f"{code} {body[:120]}")
        with urllib.request.urlopen(base + f"/api/history/{i3}", timeout=30) as h:
            check("  GET /api/history/<id> → 200", h.status == 200, str(h.status))
    finally:
        srv.terminate()
        try:
            srv.wait(timeout=20)
        except Exception:  # noqa: BLE001
            pass
        LOGF.close()
    slow_log()
    print("실패:", FAILS or "없음")
    sys.exit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
