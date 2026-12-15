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
calls["close_fail"] = 100; got = L.clip_read(); calls["close_fail"] = 0
ok("읽은 뒤 닫기가 끝내 실패 → 경합 아님(보완 3 - 우리 쪽 순서 문제 · 읽은 값은 씀)", L.STATE["race_open"] is None and got["fmts"] == [], L.STATE["race_open"])

# 9 보완 3 - 닫기 1418(이미 닫힘) = 성공 · 읽은 값 유지 · RACE 아님 (실물 live26 · 27 excel)
class E1418(Exception):
    winerror = 1418


cbm.IsClipboardFormatAvailable = lambda f: f == 13
cbm.GetClipboardData = lambda f: "읽은 글" if f == 13 else None
mode = {"k": "1418"}
def _close2():
    if mode["k"] == "1418":
        raise E1418(1418, "CloseClipboard", "스레드에 열려 있는 클립보드가 없습니다.")
    if mode["k"] == "first-then-1418":
        mode["k"] = "1418"
        raise OSError("첫 닫기 오류(실제로는 닫힘)")
cbm.CloseClipboard = _close2
world["owner"] = "excel.exe"; L.clip_mark(None)
got = L.clip_read()
ok("닫기 1418 → 읽은 글 그대로 · RACE 아님", got["p"] == "읽은 글" and L.STATE["race_open"] is None, (got, L.STATE["race_open"]))
mode["k"] = "first-then-1418"; n0 = len(L.RESULTS)
got = L.clip_read()
ok("첫 닫기 다른 오류 → 다시 닫기 1418 = 닫힌 것 · 읽은 글 그대로 · 첫 오류를 INFO 로", got["p"] == "읽은 글" and L.STATE["race_open"] is None and any("첫 닫기 오류" in r[2] for r in L.RESULTS[n0:]), L.RESULTS[n0:])
mode["k"] = "ok"
# 열기 실패 · 임자가 시험이 띄운 Office → RACE 아님 / rdpclip → RACE
keep_open = cbm.OpenClipboard
cbm.OpenClipboard = lambda *a: (_ for _ in ()).throw(OSError("열기 막힘"))
L.time.sleep = lambda s: None  # 60 × 50ms 를 기다리지 않게
world["owner"] = "excel.exe"; L.clip_mark(None)
got = L.clip_read()
ok("열기 실패 · 임자 excel.exe(시험의 Office) → 빈 내용 · RACE 아님", got["p"] is None and L.STATE["race_open"] is None, L.STATE["race_open"])
world["owner"] = "rdpclip.exe"; L.STATE["mark"] = None
got = L.clip_read()
ok("열기 실패 · 임자 rdpclip.exe → RACE", got["p"] is None and bool(L.STATE["race_open"]), L.STATE["race_open"])
cbm.OpenClipboard = keep_open; cbm.CloseClipboard = _close; world["owner"] = ""; L.clip_mark(None)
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
# 7 화면 복사 뒤 서버 덧붙이기 'gone' → 복사부터 한 번 다시 · 그래도면 RACE(PG-184 보완 2)
class FakeEnv(L.Env):
    def __init__(self, results):
        self.results, self.n = list(results), 0

    def _copy(self, *a, **k):
        self.n += 1
        world["owner"] = ""; world["seq"] += 1; L.clip_mark(None)
        return self.results.pop(0)


OKR = {"calls": [{"k": "clip-native", "st": 200, "res": {"ok": True}}]}
GONE = {"calls": [{"k": "clip-native", "st": 200, "res": {"ok": False, "reason": "gone"}}]}
fe = FakeEnv([GONE, OKR])
r = fe.copy()
ok("복사 뒤 gone → 한 번 다시 → 깨끗(RACE 아님)", fe.n == 2 and r is OKR and L.STATE["race_open"] is None, (fe.n, L.STATE["race_open"]))
fe = FakeEnv([GONE, GONE])
fe.copy(); L.check("복사 뒤 판정", False, "g")
ok("두 번 다 gone → RACE", fe.n == 2 and L.RESULTS[-1][1] == "RACE", L.RESULTS[-1])
fe = FakeEnv([OKR]); fe.copy()
ok("gone 없음 → 한 번만", fe.n == 1 and L.STATE["race_open"] is None)
fe = FakeEnv([GONE]); fe.copy(again=False)
ok("again=False(경합 확인의 다시 복사) → 다시 하지 않음", fe.n == 1)
ok("copy_race - 다른 응답 이유(nomatch)는 경합 아님", L.copy_race({"calls": [{"k": "clip-paste", "res": {"ok": False, "reason": "nomatch"}}]}) is None)

# 8 P11 차트 만들기 - python-pptx pptx 를 만들고(차트 부품 있음) 가짜 PowerPoint 로 여는 순서 · 실패 때 다음 방법
import tempfile, zipfile  # noqa: E401,E402


class Shp:
    def __init__(self, chart): self.HasChart = chart


class Shapes:
    def __init__(self, items): self.items = items
    @property
    def Count(self): return len(self.items)
    def __call__(self, i): return self.items[i - 1]


def _no_chart(*a):
    raise RuntimeError("차트 못 만듦")


class Slides:
    def __init__(self, items): self.sl = types.SimpleNamespace(Shapes=Shapes(items))
    def __call__(self, i): return self.sl
    def Add(self, i, layout): return types.SimpleNamespace(Shapes=types.SimpleNamespace(AddChart2=_no_chart, AddChart=_no_chart))


class Pres:
    closed = 0
    def __init__(self, items): self.Slides = Slides(items); self.Saved = False
    def Close(self): Pres.closed += 1


opened = []
class App:
    def __init__(self, open_ok=True): self.Presentations = types.SimpleNamespace(Open=self.open, Add=lambda w: Pres([])); self.open_ok = open_ok
    def open(self, f, ro, un, ww):
        opened.append((f, ro, un, ww))
        if not self.open_ok: raise RuntimeError("열기 실패")
        return Pres([Shp(False), Shp(True)])


with tempfile.TemporaryDirectory(prefix="nexa-slide-tmp-race-") as d:
    try:
        import pptx  # noqa: F401
        has_pptx = True
    except ImportError:
        has_pptx = False
    pres, shp, how = L.ppt_chart(App(), d)
    f = pathlib.Path(d) / "live-chart.pptx"
    if has_pptx:
        names = zipfile.ZipFile(f).namelist()
        ok("P11 - python-pptx pptx 에 차트 부품(ppt/charts/chart*.xml) · 내장 워크북", any(x.startswith("ppt/charts/chart") for x in names) and any(x.startswith("ppt/embeddings/") for x in names), names)
        ok("P11 - 첫 방법 = pptx 를 읽기 전용 · 창 없이 열어 HasChart 도형", shp is not None and shp.HasChart and "python-pptx" in how and opened[-1][1:] == (-1, 0, 0), (how, opened[-1:]))
    else:
        print("  (python-pptx 없음 - P11 pptx 판정 건너뜀)")
    Pres.closed = 0
    pres, shp, how = L.ppt_chart(App(open_ok=False), d)
    ok("P11 - 열기 실패 → AddChart2 · AddChart 차례로 · 다 실패면 None + 세 까닭 · 만든 문서는 닫음", shp is None and pres is None and "열기" in how and "AddChart2" in how and "AddChart(51" in how and Pres.closed == 2, (how, Pres.closed))
ok("rdpclip 확인은 True/False/None", L.rdpclip_running() in (True, False, None))
print(f"{n - bad}/{n}")
print("RESULT", "FAIL" if bad else "PASS")
sys.exit(1 if bad else 0)
