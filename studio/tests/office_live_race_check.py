#!/usr/bin/env python3
"""office_live.py 의 클립보드 경합 처리(PG-184) - 가짜 pywin32 · 가짜 순번 · 임자로 확인한다(Office · 실제 클립보드를 쓰지 않음).
- 순번만 오르고 임자가 같으면 경합 아님(Office 가 늦게 그리는 형식) · 남(rdpclip)이 덮으면 복사부터 한 번 다시 · 두 번째도 경합이면 그 단계 FAIL → RACE · 새 복사 뒤에는 FAIL
- 클립보드 닫기 실패는 50ms × 10 거듭 · 끝내 못 하면 빈 내용 + RACE · 끝 비우기도 거듭 뒤 '경합 의심' 한 줄
실행: python studio/tests/office_live_race_check.py
"""
import pathlib
import sys
import types
root = pathlib.Path(__file__).resolve().parents[2]
cbm = types.ModuleType("win32clipboard")
cbm.RegisterClipboardFormat = lambda n: 49000
cbm.CF_UNICODETEXT, cbm.CF_DIB = 13, 8
calls = {"close": 0, "close_fail": 0}
def _close():
    calls["close"] += 1
    if calls["close_fail"] > 0:
        calls["close_fail"] -= 1
        raise OSError("가짜 닫기 실패")
cbm.CloseClipboard = _close
cbm.OpenClipboard = lambda *a: None
cbm.EnumClipboardFormats = lambda f: 0
cbm.EmptyClipboard = lambda: None
sys.modules["win32clipboard"] = cbm
sys.modules["pythoncom"] = types.ModuleType("pythoncom")
w = types.ModuleType("win32com"); wc = types.ModuleType("win32com.client"); w.client = wc
sys.modules["win32com"], sys.modules["win32com.client"] = w, wc
sys.path.insert(0, str(root / "studio" / "tests"))
import office_live as L  # noqa: E402

n = bad = 0
def ok(name, c, info=""):
    global n, bad
    n += 1
    if not c:
        bad += 1; print("  실패", name, info)

world = {"seq": 1, "owner": ""}
L.clip_seq = lambda: world["seq"]
L.clip_owner = lambda: world["owner"]
L.STATE["summary"] = None

# 1 깨끗 - 순번만 오르고 임자 같음(늦게 그리기)
L.clip_mark(None); world["seq"] = 2
ok("순번만 바뀜 = 경합 아님", L.clip_guard("t1") is True and L.STATE["race_open"] is None)
# 2 rdpclip 이 덮음 → 다시 복사가 깨끗하게 쓰면 통과
redo_n = []
def redo():
    redo_n.append(1); world["owner"] = ""; world["seq"] += 1; L.clip_mark(redo)
L.clip_mark(redo); world["owner"] = "rdpclip.exe"; world["seq"] += 1
r = L.clip_guard("t2")
ok("경합 → 복사부터 한 번 다시 → 깨끗", r is True and len(redo_n) == 1 and L.STATE["race_open"] is None, (r, redo_n))
# 3 다시 복사해도 또 덮임 → RACE
def redo_bad():
    world["owner"] = ""; world["seq"] += 1; L.clip_mark(redo_bad); world["owner"] = "rdpclip.exe"; world["seq"] += 1
L.clip_mark(redo_bad); world["owner"] = "rdpclip.exe"; world["seq"] += 1
r = L.clip_guard("t3")
ok("두 번째도 경합 → False · race_open", r is False and bool(L.STATE["race_open"]))
L.check("가짜 판정", False, "x")
ok("그 단계 FAIL → RACE", L.RESULTS[-1][1] == "RACE", L.RESULTS[-1])
L.check("통과 판정", True)
ok("그 단계 OK 는 OK", L.RESULTS[-1][1] == "OK")
world["owner"] = ""; L.clip_mark(None); L.check("새 복사 뒤 실패", False, "y")
ok("새 복사 뒤 FAIL 은 FAIL", L.RESULTS[-1][1] == "FAIL")
# 4 다른 우리 Office 로 바뀜(excel → winword 복사 뒤 붙이기) = 허용 임자 · 순번 + 임자 바뀜이면 경합(우리 표시 없이 바뀐 것)
L.clip_mark(None); world["owner"] = "excel.exe"; world["seq"] += 1
ok("표시 없이 임자가 바뀜 = 경합(다시 복사 없음 → RACE)", L.clip_guard("t4") is False)
# 5 닫기 실패 거듭 → 50ms × 10 안에 풀리면 통과 · 끝내 못 닫으면 RACE 빈 내용
world["owner"] = ""; L.clip_mark(None)
calls["close_fail"] = 3; got = L.clip_read()
ok("닫기 3번 실패 뒤 풀림 = 읽기 정상", got["fmts"] == [] and L.STATE["race_open"] is None, got)
calls["close_fail"] = 100; got = L.clip_read()
ok("닫기 끝내 실패 → 빈 내용 · RACE", got["p"] is None and bool(L.STATE["race_open"]), L.STATE["race_open"])
calls["close_fail"] = 100; end = L.clip_end(); calls["close_fail"] = 0
ok("끝 비우기 - 끝내 못 하면 '경합 의심' 한 줄", "비우지 못함" in end and "경합 의심" in end, end)
ok("끝 비우기 - 정상", "클립보드 비움" in L.clip_end())
# 6 붙이는 동안 바뀜(PG-184 보완) - 다시 하지 않고 RACE
rd = []
world["owner"] = ""; L.clip_mark(lambda: rd.append(1))
ok("붙인 뒤 그대로면 True", L.clip_after("t6") is True and L.STATE["race_open"] is None)
world["owner"] = "excel.exe"; world["seq"] += 1
ok("붙이는 동안 임자 · 순번이 바뀜 → False · RACE · 다시 복사 안 함", L.clip_after("t6") is False and bool(L.STATE["race_open"]) and rd == [], rd)
L.check("붙인 뒤 판정", False, "z")
ok("그 단계 FAIL → RACE(붙인 뒤)", L.RESULTS[-1][1] == "RACE")
world["owner"] = ""
ok("rdpclip 확인은 True/False/None", L.rdpclip_running() in (True, False, None))
print(f"{n - bad}/{n}")
print("RESULT", "FAIL" if bad else "PASS")
sys.exit(1 if bad else 0)
