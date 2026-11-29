# -*- coding: utf-8 -*-
"""PPTX 빈 글자 나눔 시험(57e9f0a) - 글꼴이 자리만 있고 그림이 없는 글자(— – • 등)를 그 글자만 대체 글꼴(BLANK_FALLBACK) 조각으로 나누는가.
    python3 studio/tests/pptx_blank_test.py
빈 글자가 있는 글꼴 파일은 저장소에 둘 수 없으므로(글꼴 파일 금지) common.blank_chars 를 흉내 내어 export_pptx.set_run 이 run 을 나누는지 본다."""
import os
import sys
from pathlib import Path

for _s in (sys.stdout, sys.stderr): _s.reconfigure(encoding="utf-8", errors="replace")
HERE = Path(__file__).resolve().parent
STUDIO = HERE.parent
os.environ.setdefault("NEXA_SLIDE_WORKSPACE", str(STUDIO.parent / "example"))
sys.path.insert(0, str(STUDIO))
import common  # noqa: E402
import export_pptx  # noqa: E402
from pptx import Presentation  # noqa: E402
from pptx.oxml.ns import qn  # noqa: E402
from pptx.util import Emu  # noqa: E402

FAILS = []


def check(name, ok, detail=""):
    print(("OK   " if ok else "FAIL ") + name + ("" if ok else f" → {detail}"))
    if not ok:
        FAILS.append(name)


def runs_of(text, blank, bold=False):
    """blank = 흉내 낸 빈 글자 집합. set_run 으로 run 하나를 쓰고 그 문단의 run 들을 (글, latin, ea, cs, 굵게) 로 돌려준다"""
    orig = common.blank_chars
    seen = []
    common.blank_chars = lambda role="body", b=False: (seen.append((role, b)), frozenset(blank))[1]
    try:
        prs = Presentation()
        sl = prs.slides.add_slide(prs.slide_layouts[6])
        tb = sl.shapes.add_textbox(Emu(0), Emu(0), Emu(914400), Emu(457200))
        r = tb.text_frame.paragraphs[0].add_run()
        export_pptx.set_run(r, text, 16, bold=bold)
        out = []
        for el in tb.text_frame.paragraphs[0]._p.iter(qn("a:r")):
            rp = el.find(qn("a:rPr"))
            tf = lambda t: (rp.find(qn(t)).get("typeface") if rp is not None and rp.find(qn(t)) is not None else None)  # noqa: E731
            out.append((el.find(qn("a:t")).text, tf("a:latin"), tf("a:ea"), tf("a:cs"), rp.get("b") if rp is not None else None))
        return out, seen
    finally:
        common.blank_chars = orig


def main():
    base_latin, base_ea = export_pptx.fonts_of("body")
    fb = common.BLANK_FALLBACK
    rs, seen = runs_of("요약 — 끝", {"—"})
    check("1 빈 글자 하나 - 조각 3개(앞 · 빈 글자 · 뒤) · 글을 이으면 원문 그대로",
          len(rs) == 3 and [x[0] for x in rs] == ["요약 ", "—", " 끝"], rs)
    check("2 가운데 조각만 대체 글꼴(latin · ea · cs 모두 BLANK_FALLBACK) · 앞뒤는 원래 글꼴",
          len(rs) == 3 and rs[1][1:4] == (fb, fb, fb) and rs[0][1:3] == (base_latin, base_ea) and rs[2][1:3] == (base_latin, base_ea), rs)
    check("3 나뉜 조각은 같은 서식(굵게 등)을 이어받는다", len(rs) == 3 and len({x[4] for x in rs}) == 1, rs)
    rs, _ = runs_of("요약 — 끝", set())
    check("4 빈 집합(재는 글꼴 파일이 없는 세트) - run 하나 · 원래 글꼴 그대로", len(rs) == 1 and rs[0][0] == "요약 — 끝" and rs[0][1] == base_latin, rs)
    rs, _ = runs_of("줄표 없는 글", {"—"})
    check("5 빈 글자가 글에 없으면 그대로(run 하나)", len(rs) == 1 and rs[0][0] == "줄표 없는 글", rs)
    rs, _ = runs_of("—•—가", {"—", "•"})
    check("6 이어진 빈 글자는 한 조각으로 · 글자 순서 그대로(—•— | 가)", [x[0] for x in rs] == ["—•—", "가"] and rs[0][1] == fb and rs[1][1] == base_latin, rs)
    rs, seen = runs_of("A — B", {"—"}, bold=True)
    check("7 굵은 글은 굵은 글꼴의 빈 글자로 묻는다(blank_chars(…, True)) · 조각 3개 모두 굵게", seen and seen[-1][1] is True and len(rs) == 3 and all(x[4] == "1" for x in rs), (seen, rs))
    n = 7
    print("RESULT", "FAIL" if FAILS else "PASS", f"{n - len(FAILS)}/{n}")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
