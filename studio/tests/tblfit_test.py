# -*- coding: utf-8 -*-
"""표의 행 높이 맞춤 시험 - 행 높이 = max(레이아웃 값, 칸의 글 높이) 한 기준(check_layout.table_row_need).
    python3 studio/tests/tblfit_test.py
칸의 글이 행보다 길면 화면에서 이웃 행과 겹쳤다(레이아웃은 행마다 46px 고정 · 글을 재지 않았다 - 글꼴 세트를 폭이 넓은 것으로 바꾸면 더 잦다).
- 검사(t2.cutoff.cell)가 넘치는 행을 잡는다 · 넘치지 않는 표는 잡지 않는다
- fit_tables 가 표를 늘리고(rowH 합 = h) 아래 요소를 민다 · 맞춘 뒤에는 검사에 잡히지 않는다 · 넘치지 않으면 슬라이드를 건드리지 않는다
- 검사가 쪽 번호 자리표시({page})를 그려질 값으로 바꿔서 잰다(engine-request #29)"""
import copy
import os
import sys
from pathlib import Path

for _s in (sys.stdout, sys.stderr): _s.reconfigure(encoding="utf-8", errors="replace")
HERE = Path(__file__).resolve().parent
STUDIO = HERE.parent
os.environ.setdefault("NEXA_SLIDE_WORKSPACE", str(STUDIO.parent / "example"))
sys.path.insert(0, str(STUDIO))
import check_layout  # noqa: E402
import scale_fonts  # noqa: E402

FAILS = []


def check(name, ok, detail=""):
    print(("OK   " if ok else "FAIL ") + name + ("" if ok else f" → {detail}"))
    if not ok:
        FAILS.append(name)


LONG = "설비 시간창 배타 점유 + 일 근무분 한도 · 넘치면 순연하고 대수를 다시 센다 " * 2


def slide(long_row=True, mode="manual"):
    """mode = 표의 열 너비 방식 - "manual"(사용자 지정 · 열은 그대로 두고 행만 맞춘다 - 아래 1~16 의 뜻) · "auto"(colMode 없음 = 엔진이 내용에 맞춰 나눈다 - 17~)"""
    rows = [["제약", "근거", "해결 방식"], ["FC-01", "REQ-1", LONG if long_row else "짧은 글"], ["FC-02", "REQ-2", "짧은 글"]]
    return {"id": "s01", "elements": [
        {"id": "e01", "type": "text", "x": 64, "y": 80, "w": 800, "h": 60, "text": "제목", "size": 36},
        {"id": "e02", "type": "table", "x": 64, "y": 180, "w": 1152, "h": 138, "rows": rows, "size": 16, **({"colMode": "manual"} if mode == "manual" else {})},
        {"id": "e03", "type": "text", "x": 64, "y": 340, "w": 800, "h": 30, "text": "표 아래 글", "size": 16},
    ]}


def auto_cases():
    """열 너비 자동(colMode 가 manual 이 아닌 표 - 없으면 자동): 짧은 열은 글 폭만큼, 남는 너비는 글이 긴 열에"""
    global N
    N += 6
    a = slide(True, "auto")
    tb = a["elements"][1]
    px = check_layout.table_col_fit(tb)
    check("17 table_col_fit - 열 3개 · 합 = 표 너비 · 긴 글의 열이 가장 넓고 짧은 열은 고르게 나눈 것(384)보다 좁다", bool(px) and len(px) == 3 and sum(px) == 1152 and px[2] > px[0] and px[2] > px[1] and px[0] < 384 and px[1] < 384, str(px))
    check("18 사용자 지정(colMode manual) · 병합 칸이 있는 표는 자동이 아니다(None)", check_layout.table_col_fit(slide()["elements"][1]) is None and check_layout.table_col_fit({**tb, "merge": [[1, 0, 2, 1]]}) is None)
    info = scale_fonts.fit_tables(a)
    t2 = a["elements"][1]
    need, have = check_layout.table_row_need(t2)
    check("19 fit_tables - 자동 표는 colW 가 내용 기준 px 로 · 행은 글에 맞음 · 넘침 없음", info is not None and t2.get("colW") == px and all(nd <= rh + 1 for nd, rh in zip(need, have)) and not cell_issues(a), f"{t2.get('colW')} {need} {have}")
    wide_h = t2["h"]
    m = slide(True)
    scale_fonts.fit_tables(m)
    check("20 긴 열을 넓히면 줄이 줄어 표가 낮다(자동 ≤ 고르게 나눈 사용자 지정)", wide_h <= m["elements"][1]["h"], f"자동 {wide_h} · 고르게 {m['elements'][1]['h']}")
    again = scale_fonts.fit_tables(a)
    check("21 한 번 더 돌리면 바꿀 것이 없다(None) - 되풀이해도 표·아래 요소가 그대로", again is None, str(again))
    # 글을 줄이면 표가 다시 낮아지고, 아래 요소가 그만큼 올라온다(틈이 쌓이지 않는다)
    y0 = a["elements"][2]["y"]
    a["elements"][1]["rows"][1][2] = "짧은 글"
    scale_fonts.fit_tables(a)
    t3, below = a["elements"][1], a["elements"][2]
    check("22 글이 줄면 행이 기본 높이로 돌아가고 아래 요소가 올라온다", t3["h"] < wide_h or wide_h == 138, f"h {wide_h} → {t3['h']} · 아래 y {y0} → {below['y']}")
    check_gap = below["y"] - (t3["y"] + t3["h"])
    if not (0 <= check_gap <= 40):
        FAILS.append("22b 표와 아래 요소 사이 틈")
        print(f"FAIL 22b 표와 아래 요소 사이 틈이 처음과 비슷해야 한다 → {check_gap}")


def cell_issues(sl, n=1):
    return [i for i in check_layout.check_slide(sl, n) if i["rule"] == "t2.cutoff.cell"]


def main():
    s = slide()
    need, have = check_layout.table_row_need(s["elements"][1])
    check("1 필요한 높이 - 긴 글의 행만 행 높이(46)를 넘는다", need[1] > have[1] + 2 and need[0] <= have[0] + 2 and need[2] <= have[2] + 2, f"need {need} have {have}")
    iss = cell_issues(s)
    check("2 검사 t2.cutoff.cell - 넘치는 표를 잡는다(행 1개)", len(iss) == 1 and "e02" in str(iss[0]), str(iss)[:200])
    check("3 넘치지 않는 표는 잡지 않는다", not cell_issues(slide(False)))
    t = copy.deepcopy(s)
    info = scale_fonts.fit_tables(t)
    tb, below = t["elements"][1], t["elements"][2]
    grew = tb["h"] - 138
    check("4 fit_tables - 표가 늘고 rowH 합 = h", info is not None and grew > 0 and isinstance(tb.get("rowH"), list) and sum(tb["rowH"]) == tb["h"], f"{info} h {tb['h']} rowH {tb.get('rowH')}")
    check("5 표 아래 요소가 늘어난 만큼 밀린다 · 위 요소는 그대로", below["y"] == 340 + grew and t["elements"][0]["y"] == 80, f"아래 y {below['y']} 늘어남 {grew}")
    check("6 맞춘 뒤에는 검사에 잡히지 않는다", not cell_issues(t), str(cell_issues(t))[:200])
    u = slide(False)
    before = copy.deepcopy(u)
    check("7 넘치지 않으면 건드리지 않는다(None · 슬라이드 그대로)", scale_fonts.fit_tables(u) is None and u == before)
    # 표가 아닌 요소는 맞추지 않는다(글 상자가 넘쳐도 fit_tables 는 표만)
    v = slide()
    v["elements"][0]["h"] = 10
    scale_fonts.fit_tables(v)
    check("8 표만 맞춘다 - 다른 요소의 높이는 그대로", v["elements"][0]["h"] == 10, v["elements"][0]["h"])
    # 쪽 번호 자리표시
    pg = {"id": "s02", "elements": [{"id": "e07", "type": "pill", "role": "page", "x": 1180, "y": 660, "w": 44, "h": 28, "text": "{page}", "size": 13}]}
    spill = lambda n: [i for i in check_layout.check_slide(pg, n) if i["rule"] == "t2.cutoff.spill"]  # noqa: E731
    check("9 쪽 번호 꼬리표({page}) - 그려질 값(4 · 27)으로 재면 넘치지 않는다", not spill(4) and not spill(27), f"{spill(4)} {spill(27)}"[:200])
    check("10 쪽 번호가 실제로 넓으면(8자리) 잡는다", len(spill(88888888)) == 1)
    check("11 검사가 덱의 글을 바꾸지 않는다(자리표시 그대로)", pg["elements"][0]["text"] == "{page}")
    cli_cases()
    auto_cases()
    print("RESULT", "FAIL" if FAILS else "PASS", f"{N - len(FAILS)}/{N}")
    return 1 if FAILS else 0


N = 20  # 위 11 + 명령(scale_fonts --fit-tables) 5 + 서버 /api/fittables 4


def cli_cases():
    """scale_fonts <덱> --fit-tables 명령(f74873d) - 미리 보기 · 파일로 · 인자 없음 · 서버가 떠 있을 때 저장(51a630d 회귀) · 다시 돌리면 바꿀 것 없음"""
    import json
    import subprocess
    import time
    import urllib.error
    import urllib.request
    import tmpfiles
    port = 5693
    with tmpfiles.temp_dir("nx-tblfit-") as d:
        d = Path(d)
        ws = d / "proj" / "slides"
        env = {**os.environ, "NEXA_SLIDE_USER_DIR": str(d / "user"), "NEXA_SLIDE_PROJECTS": str(d / "projects"), "PYTHONIOENCODING": "utf-8", "NEXA_SLIDE_WORKSPACE": str(ws)}
        subprocess.run([sys.executable, str(STUDIO / "init_workspace.py"), str(ws.parent), "--title", "표맞춤", "--port", str(port)], env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
        s2 = slide(False); s2["id"] = "s02"
        deck = {"id": "tf", "title": "표 맞춤", "slides": [slide(), s2]}
        f = ws / "decks" / "tf.json"
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(json.dumps(deck, ensure_ascii=False, indent=1), encoding="utf-8")
        led = ws / "decks" / ".history" / "tf" / "changes.jsonl"
        nled = lambda: len(led.read_text(encoding="utf-8").splitlines()) if led.is_file() else 0  # noqa: E731
        run = lambda *x: subprocess.run([sys.executable, str(STUDIO / "scale_fonts.py"), "tf", *x], env=env, cwd=str(ws), capture_output=True, text=True, encoding="utf-8", errors="replace")  # noqa: E731
        raw0 = f.read_bytes()
        r = run("--fit-tables", "--dry-run")
        check("12 --fit-tables --dry-run - 넘치는 장(s01)만 '표 맞춤' · s02 는 안 나옴 · 저장 안 함 · 덱 파일 그대로", r.returncode == 0 and "s01  표 맞춤" in r.stdout and "s02" not in r.stdout and "저장하지 않았다" in r.stdout and f.read_bytes() == raw0 and nled() == 0, (r.returncode, r.stdout[-300:], r.stderr[-300:]))
        out = d / "o" / "x.json"
        r = run("--fit-tables", "--out", str(out))
        od = json.loads(out.read_text(encoding="utf-8")) if out.is_file() else {}
        t1 = (od.get("slides") or [{}])[0].get("elements", [{}, {}])[1] if od else {}
        check("13 --fit-tables --out - 파일에 표 맞춘 덱(s01 rowH 합 = h > 138 · s02 그대로) · 덱 파일 그대로 · 원장 없음",
              r.returncode == 0 and isinstance(t1.get("rowH"), list) and sum(t1["rowH"]) == t1.get("h", 0) > 138 and od["slides"][1] == s2 and f.read_bytes() == raw0 and nled() == 0, (r.returncode, r.stdout[-300:], r.stderr[-300:], t1))
        r = run()
        check("14 --ratio · --fit-tables 둘 다 없으면 오류(rc ≠ 0 · '--ratio 또는 --fit-tables 가 필요하다') · 덱 그대로", r.returncode != 0 and "--ratio 또는 --fit-tables 가 필요하다" in r.stderr and f.read_bytes() == raw0, (r.returncode, r.stdout[-200:], r.stderr[-200:]))
        # 서버가 떠 있을 때 저장(51a630d - save_deck.via_server 가 보는 no_merge·propose·src 가 없어 AttributeError 로 죽었다)
        srv = subprocess.Popen([sys.executable, str(STUDIO / "server.py"), "--workspace", str(ws), "--port", str(port)], env=env, cwd=str(ws), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            up = False
            for _ in range(60):
                try:
                    urllib.request.urlopen(f"http://127.0.0.1:{port}/api/decks", timeout=2).read(); up = True; break
                except Exception:  # noqa: BLE001
                    time.sleep(0.5)
            n0 = nled()
            r = run("--fit-tables")
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/deck/tf", timeout=10) as rr:
                sd = json.loads(rr.read())
            t1 = sd["slides"][0]["elements"][1]
            check("15 서버가 떠 있을 때 --fit-tables 저장 - rc 0 · '저장됨(서버' · 원장 한 줄 · 서버의 덱 s01 rowH 가 바뀜(합 = h > 138) · s02 그대로 · AttributeError 없음",
                  up and r.returncode == 0 and "저장됨(서버" in r.stdout and nled() == n0 + 1 and isinstance(t1.get("rowH"), list) and sum(t1["rowH"]) == t1["h"] > 138 and sd["slides"][1] == s2 and "AttributeError" not in r.stderr,
                  (up, r.returncode, r.stdout[-300:], r.stderr[-400:], n0, nled(), t1))
            r = run("--fit-tables")
            check("16 한 번 더 - 넘치는 행이 없어 '바꾼 슬라이드가 없다' · 원장 그대로", r.returncode == 0 and "바꾼 슬라이드가 없다" in r.stdout and nled() == n0 + 1, (r.returncode, r.stdout[-300:], r.stderr[-300:], nled()))
            # 서버 표 맞춤 API(27e30ca - 편집기가 칸 글을 고친 뒤·"열 너비 자동"을 켠 뒤 부른다) - 덱 파일은 건드리지 않는다
            def fit(body):
                rq = urllib.request.Request(f"http://127.0.0.1:{port}/api/fittables/tf", data=json.dumps(body, ensure_ascii=False).encode(), method="POST", headers={"Content-Type": "application/json"})
                try:
                    with urllib.request.urlopen(rq, timeout=15) as rr:
                        return rr.status, json.loads(rr.read())
                except urllib.error.HTTPError as e:
                    return e.code, json.loads(e.read() or b"{}")
            raw1, n1 = f.read_bytes(), nled()
            st, j = fit({"slide": slide()})
            t = ((j.get("slide") or {}).get("elements") or [{}, {}])[1]
            check("17s /api/fittables - 넘치는 표(사용자 지정 열) → changed · 그 장의 rowH 합 = h > 138 · 열 그대로 · 덱 파일·원장 그대로",
                  st == 200 and j.get("changed") is True and isinstance(t.get("rowH"), list) and sum(t["rowH"]) == t.get("h", 0) > 138 and "colW" not in t and f.read_bytes() == raw1 and nled() == n1, (st, str(j)[:300]))
            st, j = fit({"slide": slide(True, "auto")})
            t = ((j.get("slide") or {}).get("elements") or [{}, {}])[1]
            want = check_layout.table_col_fit(slide(True, "auto")["elements"][1])
            check("18s /api/fittables - 열 너비 자동 표(colMode 없음) → colW = table_col_fit(엔진 기준 · 합 = 표 너비) · 행도 맞춤",
                  st == 200 and j.get("changed") is True and t.get("colW") == want and sum(t.get("colW") or [0]) == 1152 and isinstance(t.get("rowH"), list), (st, t.get("colW"), want))
            st, j = fit({"slide": slide(False)})
            check("19s /api/fittables - 넘치지 않는 장 → changed false · slide null", st == 200 and j.get("changed") is False and j.get("slide") is None, (st, j))
            st1, j1 = fit({})
            st2, j2 = fit({"slide": {"id": "s9"}})
            check("20s /api/fittables - slide 없음 · elements 없음 → 400 'slide 필요'", st1 == 400 and st2 == 400 and "slide 필요" in str(j1) + str(j2), (st1, j1, st2, j2))
        finally:
            srv.terminate()
            try:
                srv.wait(timeout=10)
            except subprocess.TimeoutExpired:
                srv.kill()


if __name__ == "__main__":
    sys.exit(main())
