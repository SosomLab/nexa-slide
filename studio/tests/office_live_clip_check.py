#!/usr/bin/env python3
"""office_live.py 의 클립보드 뒷정리(PG-139)와 서버 응답 대기(PG-136) - Office · Chrome · 실제 클립보드 없이 가짜로 확인한다.
- clip_start_note: 시작 때 형식 수 · 이름을 한 줄로 · 못 읽으면 사유(예외 없음)
- clip_end: 비우고(EmptyClipboard) 남은 형식 수 · 비우지 못하면 사유(예외 없음) · 열고 닫기 짝
- main: 묶음이 예외로 죽어도, Env 를 못 만들어도 끝에 clip_end 가 돈다(summary 에 '끝 - 클립보드' 줄)
- word_truth · page_truth · keep_saved · doc_sig(0.25.209 F1 · F5 · F7): 그림 표지 · 목록 종류 · 단계별 저장 상태 · 내용 서명이 같을 때만 되돌림
- Env.wait_calls: pend 0 · 모든 st 가 0 아닐 때까지 기다림 · 넘으면 '서버 응답 대기 초과' FAIL(초기값 st 0 을 결과로 읽지 않는다)
실제 클립보드 · COM 은 건드리지 않는다(pywin32 모듈을 가짜로 끼우고 office_live.cb 도 가짜로 바꾼다) - pywin32 가 없어도 돈다.
실행: python studio/tests/office_live_clip_check.py
"""
import contextlib
import io
import sys
import types
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
for _s in (sys.stdout, sys.stderr):
    _s.reconfigure(encoding="utf-8", errors="replace")
# pywin32 는 늘 가짜로 끼운다 - pywin32 가 없는 파이썬(run_all)에서도 돌고, 있어도 실제 클립보드 · COM 에 닿지 않는다
_fake_cb = types.ModuleType("win32clipboard")
_fake_cb.RegisterClipboardFormat = lambda name: 49000 + len(name)
_fake_com = types.ModuleType("pythoncom")
_fake_com.CoInitialize = lambda: None
_fake_w32 = types.ModuleType("win32com")
_fake_wc = types.ModuleType("win32com.client")
_fake_w32.client = _fake_wc
sys.modules.update({"win32clipboard": _fake_cb, "pythoncom": _fake_com, "win32com": _fake_w32, "win32com.client": _fake_wc})
import tmpfiles  # noqa: E402

fail = 0


def t(name, ok, detail=None):
    global fail
    print(("PASS " if ok else "FAIL ") + name + ("" if ok or detail is None else " :: " + str(detail)[:600]))
    if not ok:
        fail = 1


import office_live as L  # noqa: E402 - 모듈을 읽어도 클립보드는 건드리지 않는다(형식 이름 등록뿐)

REAL_CB = L.cb


class FakeCB:
    """win32clipboard 흉내 - 형식 목록 · 열림 상태 · 비운 횟수를 기록한다."""

    def __init__(self, fmts, fail_open=False, fail_empty=False):
        self.fmts, self.fail_open, self.fail_empty = list(fmts), fail_open, fail_empty
        self.opened, self.emptied, self.log = 0, 0, []

    def OpenClipboard(self):
        if self.fail_open:
            raise RuntimeError("busy")
        self.opened += 1
        self.log.append("open")

    def CloseClipboard(self):
        self.opened -= 1
        self.log.append("close")

    def EnumClipboardFormats(self, f):
        ids = [x[0] for x in self.fmts]
        i = ids.index(f) + 1 if f else 0
        return ids[i] if i < len(ids) else 0

    def GetClipboardFormatName(self, f):
        name = dict(self.fmts)[f]
        if name is None:
            raise Exception("표준 형식")
        return name

    def EmptyClipboard(self):
        if self.fail_empty:
            raise RuntimeError("denied")
        self.emptied += 1
        self.fmts = []


try:
    L.time.sleep = lambda s: None  # _clip_open 의 재시도 대기를 건너뛴다(60번 × 0.05초)
    fc = L.cb = FakeCB([(13, None), (49999, "HTML Format"), (50001, "Art::GVML ClipFormat")])
    note = L.clip_start_note()
    t("시작 때 형식 3개 - 수 · 이름(표준 형식은 CF_ 이름) · '덮어씀 · 끝나면 비움'", note.startswith("- 시작 때 클립보드 형식 3개(덮어씀 · 끝나면 비움)") and "CF_UNICODETEXT" in note and "Art::GVML ClipFormat" in note
      and fc.emptied == 0 and fc.opened == 0, [note, fc.log])
    end = L.clip_end()
    t("끝 - 비움(EmptyClipboard 한 번) · 남은 형식 0개 · 열고 닫기 짝", end == "- 끝 - 클립보드 비움(남은 형식 0개)\n" and fc.emptied == 1 and fc.opened == 0 and fc.log.count("open") == fc.log.count("close"), [end, fc.log])
    L.cb = FakeCB([])
    t("시작 때 비어 있음 = '형식 0개'(이름 목록 없음)", L.clip_start_note() == "- 시작 때 클립보드 형식 0개(덮어씀 · 끝나면 비움)\n")
    L.cb = FakeCB([(13, None)], fail_open=True)
    t("다른 프로그램이 쥐고 있으면 - 시작 줄 = 읽지 못함 · 끝 줄 = 비우지 못함(예외 없음)", L.clip_start_note().startswith("- 시작 때 클립보드: 읽지 못함(") and L.clip_end().startswith("- 끝 - 클립보드를 비우지 못함("))
    fc = L.cb = FakeCB([(13, None)], fail_empty=True)
    e2 = L.clip_end()
    t("비우기가 거절되면 사유 · 클립보드는 닫는다", e2.startswith("- 끝 - 클립보드를 비우지 못함(") and fc.opened == 0, [e2, fc.log])

    # main - 묶음이 예외로 죽어도 · Env 를 못 만들어도 끝에 비운다
    class FakeCdp:
        def errors(self):
            return []

    class FakeEnv:
        closed = 0

        def __init__(self, *a):
            self.cdp = FakeCdp()

        def close(self):
            FakeEnv.closed += 1

    def boom(env, a):
        raise ValueError("묶음 안 예외")

    old = (L.Env, dict(L.CASES), list(L.RESULTS), sys.argv, L.pythoncom.CoInitialize)
    L.pythoncom.CoInitialize = lambda: None
    try:
        with tmpfiles.temp_dir("olclip") as d:
            for label, env_cls in (("묶음 예외", FakeEnv), ("Env 실패", None)):
                fc = L.cb = FakeCB([(13, None), (50001, "Art::GVML ClipFormat")])
                L.RESULTS.clear()
                L.CASES.clear()
                L.CASES["boom"] = boom
                if env_cls:
                    L.Env = env_cls
                else:
                    def bad_env(*a):
                        raise RuntimeError("서버를 못 띄움")
                    L.Env = bad_env
                w = d / label.replace(" ", "")
                sys.argv = ["office_live.py", "--work", str(w), "--only", "boom"]
                rc, exc = None, None
                try:
                    with contextlib.redirect_stdout(io.StringIO()):  # 기대한 실패 줄(FAIL [-] …)이 이 시험의 실패처럼 보이지 않게
                        L.main()
                except SystemExit as e:
                    rc = e.code
                except Exception as e:  # noqa: BLE001
                    exc = e
                sm = (w / "summary.md").read_text(encoding="utf-8")
                t(f"main({label}) - 끝에 클립보드 비움 · summary 에 시작 줄 · 끝 줄", fc.emptied == 1 and "- 시작 때 클립보드 형식 2개" in sm and "- 끝 - 클립보드 비움(남은 형식 0개)" in sm
                  and (rc == 1 if env_cls else exc is not None), [label, rc, exc, fc.emptied, sm[-400:]])
            t("main(묶음 예외) - Env.close 도 불렸다", FakeEnv.closed == 1, FakeEnv.closed)
    finally:
        L.Env, cases, results, sys.argv, L.pythoncom.CoInitialize = old
        L.CASES.clear(); L.CASES.update(cases); L.RESULTS[:] = results; L.STATE["summary"] = None  # noqa: E702 - 요약 파일은 지운 임시 폴더에 있었다

    # Env.wait_calls - 초기값(st 0)을 결과로 읽지 않는다
    seq = []

    class SeqCdp:
        def ev(self, js):
            return seq.pop(0) if len(seq) > 1 else seq[0]

    E = L.Env.__new__(L.Env)
    E.cdp = SeqCdp()
    seq[:] = [{"pend": 1, "calls": [{"k": "clip-paste", "st": 0, "res": None}]}, {"pend": 0, "calls": [{"k": "clip-paste", "st": 0, "res": None}]},
              {"pend": 0, "calls": [{"k": "clip-paste", "st": 200, "res": {"ok": True}}]}]
    n0 = len(L.RESULTS)
    got = E.wait_calls(limit=5)
    t("wait_calls - pend 1 → pend 0 이어도 st 0 이면 더 기다림 → st 200 결과", got == [{"k": "clip-paste", "st": 200, "res": {"ok": True}}] and len(L.RESULTS) == n0, got)
    seq[:] = [{"pend": 0, "calls": []}]
    t("wait_calls - 호출이 없으면 바로 빈 목록", E.wait_calls(limit=5) == [] and len(L.RESULTS) == n0)
    clock = [0.0]
    L.time.time = lambda: clock.__setitem__(0, clock[0] + 1) or clock[0]
    seq[:] = [{"pend": 1, "calls": [{"k": "clip-paste", "st": 0, "res": None}]}]
    with contextlib.redirect_stdout(io.StringIO()):
        got = E.wait_calls(limit=3)
    last = L.RESULTS[-1] if len(L.RESULTS) > n0 else None
    t("wait_calls - 상한을 넘으면 '서버 응답 대기 초과' FAIL + {pend, calls} 덤프", last is not None and last[1] == "FAIL" and "서버 응답 대기 초과(3초)" in last[2] and '"pend": 1' in last[3], last)
finally:
    L.cb = REAL_CB

# ---- Word 사실 읽기(0.25.209 F1 · F5 · F7) - 가짜 Word 문서로
from types import SimpleNamespace as NS  # noqa: E402


class Coll(list):
    @property
    def Count(self):
        return len(self)


def wpara(text, inline=0, table=False, lt=0, lvl=1, ns=None, ls="", outline=10):
    lf = NS(ListType=lt, ListLevelNumber=lvl, ListString=ls, ListTemplate=NS(ListLevels=lambda n: NS(NumberStyle=ns)) if ns is not None else None)
    rng = NS(Text=text + "\r", InlineShapes=NS(Count=inline), Information=lambda k: table, ListFormat=lf, Font=NS(Bold=0))
    return NS(Range=rng, OutlineLevel=outline)


class FakeDoc:
    def __init__(self, paras):
        self.Paragraphs, self.Tables, self.Saved = Coll(paras), Coll(), True
        self.Content, self.InlineShapes, self.Shapes = NS(Text="".join(x.Range.Text for x in paras)), NS(Count=1), NS(Count=0)


doc = FakeDoc([wpara("앞 글/뒤", inline=1), wpara("\x01", inline=1), wpara("a/b"), wpara("칸", table=True),
               wpara("글머리", lt=3, ns=23, ls="\uf0b7"), wpara("번호", lt=3, ns=0, ls="1."), wpara("틀 없음", lt=2), wpara("", outline=10)])
with contextlib.redirect_stdout(io.StringIO()):
    wp, wt = L.word_truth(doc, trace="가짜")
t("word_truth - 글 속 그림 '/' 와 \\x01 → 그림 표지 · 그림 없는 문단의 '/' 는 그대로 · 표 안 · 빈 문단 제외(F1)", [x["t"] for x in wp] == ["앞 글" + L.PIC + "뒤", L.PIC, "a/b", "글머리", "번호", "틀 없음"], [x["t"] for x in wp])
t("word_truth - 목록 종류는 NumberStyle 23 = 글머리(ListType 3 이어도) · 틀 없으면 ListType(F5)", [x["list"] for x in wp[3:]] == ["bullet", "number", "bullet"], [(x["list"], x["ls"]) for x in wp])
saves = [r for r in L.RESULTS if r[1] == "INFO" and r[2].startswith("가짜 · ")]
t("word_truth(trace) - 읽는 단계마다 저장 상태 INFO 3줄(Information · ListFormat · 표 칸)(F7)", len(saves) >= 3 and "Information(12)" in saves[-3][2] and "ListFormat" in saves[-2][2] and "Cells" in saves[-1][2], [r[2] for r in saves])
pp, _pt, other = L.page_truth([{"type": "p", "runs": [{"t": "앞 글"}, {"t": "\ufffc", "img": {"src": "assets/images/a.png"}}, {"t": "뒤"}]}, {"type": "image", "src": "assets/images/b.png"}, {"type": "break"}])
t("page_truth - 글 속 그림 U+FFFC · 그림 블록 → Word 와 같은 그림 표지(F1 · F2)", [x["t"] for x in pp] == ["앞 글" + L.PIC + "뒤", L.PIC] and other == ["break"], (pp, other))

ws = [L.want_style(x) for x in ({"sn": "문서 제목", "lvl": 1}, {"sn": "Title", "lvl": 10}, {"sn": "제목 1", "lvl": 1}, {"sn": "제목 3", "lvl": 3}, {"sn": "", "lvl": 10}, {"sn": "제목 4", "lvl": 4})]
t("want_style - 스타일 이름 문서 제목 · Title = title(개요 수준보다 앞) · 개요 1~3 = h1~h3 · 그 밖 판정 안 함(0.25.210 · DP-P84 뒤 기대)", ws == ["title", "title", "h1", "h3", None, None], ws)
p2 = doc.Paragraphs[0]
p2.Style = NS(NameLocal="문서 제목")
with contextlib.redirect_stdout(io.StringIO()):
    wp2, _ = L.word_truth(doc)
t("word_truth - 문단 스타일 이름(NameLocal)을 sn 으로 · 못 읽으면 빈 글", wp2[0]["sn"] == "문서 제목" and wp2[1]["sn"] == "", [x["sn"] for x in wp2])
del p2.Style
pb, _x, _y = L.page_truth([{"type": "p", "style": "h1", "runs": [{"t": "제목"}]}, {"type": "p", "style": "title", "runs": [{"t": "문서"}]}, {"type": "p", "runs": [{"t": "보통"}]}, {"type": "p", "runs": [{"t": "굵게", "b": True}]}])
t("page_truth - 제목 스타일(h1~h3 · title) 문단은 굵은 것으로 · 보통 문단은 runs 굵게대로(0.25.210)", [x["bold"] for x in pb] == [True, True, False, True], [x["bold"] for x in pb])

sig0 = L.doc_sig("word", doc)
n0 = len(L.RESULTS)
doc.Saved = False
with contextlib.redirect_stdout(io.StringIO()):
    L.keep_saved("가짜 문서", doc, True, sig0, L.doc_sig("word", doc))
got = [r[1] for r in L.RESULTS[n0:]]
t("keep_saved - 서명 같고 읽기로 Saved 가 바뀌면 처음 값으로 되돌림 · OK 2줄 + INFO(F7)", doc.Saved is True and got.count("OK") == 2 and "FAIL" not in got and "INFO" in got, (doc.Saved, L.RESULTS[n0:]))
doc.Saved, doc.Content.Text = False, "바뀐 글"
n0 = len(L.RESULTS)
with contextlib.redirect_stdout(io.StringIO()):
    L.keep_saved("가짜 문서", doc, True, sig0, L.doc_sig("word", doc))
got = [r[1] for r in L.RESULTS[n0:]]
t("keep_saved - 서명이 다르면 FAIL · 저장 상태를 되돌리지 않음(F7)", doc.Saved is False and got[0] == "FAIL", (doc.Saved, L.RESULTS[n0:]))
xl = NS(Worksheets=[NS(Name="S1", UsedRange=NS(Address="$A$1:$B$2", Formula=(("1", "=A1"),)))])
ppt = NS(Slides=[NS(Shapes=Coll([NS(HasTextFrame=0)]))])
t("doc_sig - Excel(시트 이름 · 범위 · 수식 해시) · PowerPoint(도형 수 · 글 해시) 서명을 만든다", L.doc_sig("excel", xl)[0][:2] == ("S1", "$A$1:$B$2") and L.doc_sig("powerpoint", ppt)[0][0] == 1, (L.doc_sig("excel", xl), L.doc_sig("powerpoint", ppt)))

# ---- 페이지 표 → Word 판정(0.25.214) - 가짜 Word 표로
def wcell(r, c, t, bg=-16777216, bold=0, color=-16777216, align=0, sa=0.0, w=100.0, tls=1, bc=0x8A8A8A, bls=1, blw=4, np=1):
    bd = {-1: NS(LineStyle=tls, Color=bc, LineWidth=4), -3: NS(LineStyle=bls, Color=bc, LineWidth=blw)}
    return NS(RowIndex=r, ColumnIndex=c, Range=NS(Text=t + "\r\x07", Font=NS(Bold=bold, Color=color), ParagraphFormat=NS(Alignment=align, SpaceAfter=sa), Paragraphs=NS(Count=np)),
              Shading=NS(BackgroundPatternColor=bg), Width=w, Borders=lambda k: bd[k])


def wtable(cells):
    return NS(Range=NS(Cells=Coll(cells)))


GOOD = [wcell(1, 1, "머리 1", bg=0xF0F0F0, bold=-1, w=135), wcell(1, 2, "머리 2", bg=0xF0F0F0, bold=-1, w=315),
        wcell(2, 1, "굵빨", bg=0xAAEEFF, bold=-1, color=0x0000C0, w=135), wcell(2, 2, "오른쪽", align=2, w=315, blw=12), wcell(3, 1, "합친 칸\x0b둘째 줄", w=450)]
props = L.word_table_props(wtable(list(reversed(GOOD))))
t("word_table_props - 칸 사실(행 · 열 차례 · BGR → #RRGGBB · 자동 색 = None · 아래 선 굵기)", [x["t"] for x in props] == ["머리 1", "머리 2", "굵빨", "오른쪽", "합친 칸\n둘째 줄"] and props[4]["lb"] and props[4]["np"] == 1 and props[0]["bg"] == "#F0F0F0" and props[2]["bg"] == "#FFEEAA" and props[2]["color"] == "#C00000" and props[3]["bg"] is None and props[3]["blw"] == 12 and props[0]["bc"] == "#8A8A8A", props)
res = L.pgtable_word_checks(props)
t("pgtable_word_checks - 맞는 표는 8개 판정 모두 참", len(res) == 8 and all(ok for _n, ok, _d in res), [(n, ok) for n, ok, _d in res])
bads = {"채움 없음": dict(i=0, bg=-16777216), "글자색 없음": dict(i=2, color=-16777216), "아래 선 보통": dict(i=3, blw=4), "문단 뒤 8pt": dict(i=1, sa=8.0), "선 없음": dict(i=4, tls=0), "너비 반반": dict(i=0, w=225), "칸 안 두 문단(줄바꿈 아님)": dict(i=4, np=2)}
for nm, ch in bads.items():
    i = ch.pop("i")
    src = list(GOOD)
    base = src[i]
    kw = {"bg": base.Shading.BackgroundPatternColor, "bold": base.Range.Font.Bold, "color": base.Range.Font.Color, "align": base.Range.ParagraphFormat.Alignment, "sa": base.Range.ParagraphFormat.SpaceAfter, "w": base.Width,
          "tls": base.Borders(-1).LineStyle, "blw": base.Borders(-3).LineWidth, "np": base.Range.Paragraphs.Count}
    kw.update(ch)
    src[i] = wcell(base.RowIndex, base.ColumnIndex, base.Range.Text[:-2], **kw)
    r2 = L.pgtable_word_checks(L.word_table_props(wtable(src)))
    t(f"pgtable_word_checks - {nm} → 판정 하나 이상 거짓", any(not ok for _n, ok, _d in r2), [(n, ok) for n, ok, _d in r2])

# ---- 통째로 굵은 문단 비교(0.25.214 실물 FAIL '굵은 문단 0개') - 제목 문단은 빼고 견줌
wpb = [{"t": "문서", "lvl": 10, "sn": "Title", "bold": False}, {"t": "제목", "lvl": 1, "sn": "제목 1", "bold": False}, {"t": "보통", "lvl": 10, "sn": "표준", "bold": False}, {"t": "굵게", "lvl": 10, "sn": "표준", "bold": True}]
ppb, _x, _y = L.page_truth([{"type": "p", "style": "title", "runs": [{"t": "문서"}]}, {"type": "p", "style": "h1", "runs": [{"t": "제목"}]}, {"type": "p", "runs": [{"t": "보통"}]}, {"type": "p", "runs": [{"t": "굵게", "b": True}]}])
bm = L.bold_mismatch(wpb, ppb)
t("bold_mismatch - Word 제목 스타일이 굵지 않아도(새 Word 테마) 제목 문단은 빼고 견줌 → 어긋남 0 · 견준 2문단", bm == ([], 2), bm)
ppb[3]["bold"] = False
bm2 = L.bold_mismatch(wpb, ppb)
t("bold_mismatch - 보통 문단의 굵기가 다르면 잡는다", len(bm2[0]) == 1 and "굵게" in bm2[0][0], bm2)

t("work_in_engine - 엔진 저장소 안 = 참 · 밖 = 거짓(--work 를 시작 전에 거절)", L.work_in_engine(L.STUDIO.parent / "out" / "live") and not L.work_in_engine(L.STUDIO.parent.parent / "elsewhere-live"), (L.STUDIO.parent,))

# ---- 시트 → Excel 형식 이름(PG-136 E6 · 0.25.215)
t("xls_format_ok - 팔레트 밖 글자색 범위 = NexaSlide XML Spreadsheet 만 · 보통 = XML Spreadsheet 만",
  L.xls_format_ok(["HTML Format", "NexaSlide XML Spreadsheet"], True) and not L.xls_format_ok(["HTML Format", "XML Spreadsheet"], True) and not L.xls_format_ok(["XML Spreadsheet", "NexaSlide XML Spreadsheet"], True)
  and L.xls_format_ok(["HTML Format", "XML Spreadsheet"], False) and not L.xls_format_ok(["NexaSlide XML Spreadsheet"], False) and not L.xls_format_ok([], False), None)

print("RESULT " + ("FAIL" if fail else "PASS"))
sys.exit(fail)
