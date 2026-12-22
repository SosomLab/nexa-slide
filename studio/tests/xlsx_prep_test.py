# -*- coding: utf-8 -*-
"""시트 XLSX 내보내기 수식 준비 빠른 길(0.26.48 _fast_prepare) - XlsxWriter Worksheet._prepare_formula 를 시트 인스턴스에서 바꿔 끼우는 것.
보는 것: ① 지금 판에서 빠른 길이 켜진다 ② 수식 여러 꼴(새 함수 · 이미 _xlfn. · 배열 {} · 앞 = 없음 · 낱말 꼬리가 같은 이름 · 글 상수 안)
결과가 원래 함수와 글자 그대로 같다(use_future_functions 켬/끔 · expand 인수) ③ 판이 바뀌어 원래 함수 소스 꼴이 다르면(줄 하나 더 ·
re.sub 꼴이 아님 · 소스를 못 읽음) None = 원래 함수 그대로 쓴다 ④ 적용 자리는 `if _PREP:` 안에서만 바꿔 끼운다.
서버 · Office 없음(내보내기 모듈만 읽는다).
  python xlsx_prep_test.py"""
import inspect
import os
import sys
import types
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import tmpfiles  # noqa: E402
TMP = tmpfiles.process_dir("xlsx-prep")  # 시험이 끝나면 지운다
(TMP / "nexa-slide.json").write_text("{}", encoding="utf-8")
os.environ["NEXA_SLIDE_WORKSPACE"] = str(TMP)  # export_xlsx 가 common 을 읽는다 - 빈 작업 공간이면 된다
import export_xlsx  # noqa: E402
from xlsxwriter.worksheet import Worksheet  # noqa: E402

FAILS = []


def check(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else " - " + str(detail)))
    if not ok:
        FAILS.append(name)


FORMULAS = [
    "=SUM(A1:A3)", "SUM(A1:A3)", "=XLOOKUP(A1,B:B,C:C)", "=FILTER(A1:B9,A1:A9>2)", "=_xlfn.XLOOKUP(A1,B:B,C:C)",
    "{=SUM(A1:A3*B1:B3)}", "=IFS(A1>1,\"a\",TRUE,\"b\")", "=CONCAT(A1,B1)", "=TEXTJOIN(\",\",TRUE,A1:A3)", "=SORT(UNIQUE(A1:A9))",
    "=LET(x,A1,x*2)", "=MAXIFS(A:A,B:B,\">1\")", "=STDEV.S(A1:A9)", "=NORM.DIST(1,0,1,TRUE)", "=MYSORT(A1)", "=XSORT(A1)",
    "=\"SORT(\"&A1", "=IF(A1,SEQUENCE(3),0)", "=SUBTOTAL(103,OFFSET(A1,ROW(A1:A3)-1,0,1))", "=WORKDAY.INTL(A1,5,1,H1:H9)",
    "=LAMBDA(x,x+1)(2)", "=A1+B2", "", "=", "=ISOWEEKNUM(A1)", "=AGGREGATE(9,6,A1:A9)", "=FORECAST.LINEAR(1,A1:A9,B1:B9)",
]


def same_as_orig(prep, use_future):
    class W:  # _prepare_formula 가 읽는 것은 use_future_functions 하나
        pass
    w = W()
    w.use_future_functions = use_future
    bad = []
    for f in FORMULAS:
        for ex in (False, True):
            a = Worksheet._prepare_formula(w, f, ex)
            b = prep(w, f, ex)
            if a != b:
                bad.append((f, ex, a, b))
    return bad


def with_orig(fn):
    """Worksheet._prepare_formula 를 잠깐 fn 으로 바꿔 _fast_prepare() 결과를 본다."""
    keep = Worksheet._prepare_formula
    Worksheet._prepare_formula = fn
    try:
        return export_xlsx._fast_prepare()
    finally:
        Worksheet._prepare_formula = keep


def main():
    check("① 지금 XlsxWriter 판에서 빠른 길이 켜진다(_PREP 있음)", callable(export_xlsx._PREP), export_xlsx._PREP)
    if callable(export_xlsx._PREP):
        for uf in (False, True):
            bad = same_as_orig(export_xlsx._PREP, uf)
            check(f"② 수식 {len(FORMULAS)}꼴 × expand 2 결과 = 원래 함수(use_future_functions={uf})", not bad, bad[:3])

    src = inspect.getsource(Worksheet._prepare_formula)
    ns = {}
    # ③-1 줄 하나 더(판이 바뀐 꼴) - None
    extra = src.replace("return formula", "formula = formula.strip()\n        return formula", 1)
    exec(compile(_dedent(extra), "<xw-extra>", "exec"), {"re": __import__("re")}, ns)
    f1 = ns["_prepare_formula"]
    f1.__source__ = extra
    check("③-1 원래 함수에 모르는 줄이 하나 더 있으면 None(원래대로)", _with_src(f1, _dedent(extra)) is None)
    # ③-2 re.sub 이 없는 꼴 - None
    def plain(self, formula, expand_future_functions=False):
        return formula.lstrip("=")
    check("③-2 re.sub 꼴이 없는 원래 함수면 None", with_orig(plain) is None)
    # ③-3 소스를 못 읽음 - None
    keep = inspect.getsource
    def boom(obj):
        raise OSError("no source")
    inspect.getsource = boom
    try:
        r = export_xlsx._fast_prepare()
    finally:
        inspect.getsource = keep
    check("③-3 원래 함수 소스를 못 읽으면 None", r is None, r)
    # ④ 적용 자리
    s = Path(export_xlsx.__file__).read_text(encoding="utf-8")
    check("④ 바꿔 끼우기는 `if _PREP:` 안에서만", "if _PREP:\n            ws._prepare_formula = types.MethodType(_PREP, ws)" in s
          and s.count("ws._prepare_formula = ") == 1)
    print("\n실패:", FAILS or "없음")
    sys.exit(1 if FAILS else 0)


def _dedent(src):
    import textwrap
    return textwrap.dedent(src)


def _with_src(fn, text):
    """exec 로 만든 함수는 inspect.getsource 가 못 읽으므로 그 함수에 한해 text 를 돌려준다."""
    keep = inspect.getsource
    def gs(obj):
        if obj is fn:
            return text
        return keep(obj)
    inspect.getsource = gs
    try:
        return with_orig(fn)
    finally:
        inspect.getsource = keep


if __name__ == "__main__":
    main()
