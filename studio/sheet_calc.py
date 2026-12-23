# -*- coding: utf-8 -*-
"""시트 수식 계산기(Python) - 화면 sheet.js 와 같은 규칙. xlsx 내보내기의 계산값 캐시·AI 세션의 수식 확인에 쓴다.

    python3 nexa.py sheet_calc <시트 문서>            # 수식을 계산해 오류 셀·순환 참조를 보여 준다(파일은 그대로)
    python3 nexa.py sheet_calc <시트 문서> --cell 탭!B3  # 한 칸 값

문법: 사칙연산·^·&·비교·%, 셀·범위 참조($ 고정, 다른 탭 '이름'!A1), 함수(FUNCS). 오류 값은 문자열("#DIV/0!" 등).
같은 입력이면 화면과 같은 값이 나와야 한다 - 시험 사례는 studio/tests/sheetcalc_cases.json(화면 시나리오와 같이 쓴다).
"""
import argparse
import bisect
import datetime as dt
import functools
import json
import math
import random
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent)) if str(Path(__file__).resolve().parent) not in sys.path else None
import numfmt  # noqa: E402 - 표시 형식 엔진(TEXT 함수 · 화면 nexa-numfmt.js 와 같은 규칙)

ERRS = ("#DIV/0!", "#VALUE!", "#REF!", "#NAME?", "#NUM!", "#N/A", "#NULL!", "#SPILL!", "#CALC!")
DYN = {"FILTER", "SORT", "SORTBY", "UNIQUE", "SEQUENCE", "TRANSPOSE", "TAKE", "DROP", "CHOOSECOLS", "CHOOSEROWS", "HSTACK", "VSTACK", "TOCOL", "TOROW", "TEXTSPLIT", "GROUPBY", "PIVOTBY", "MAP", "BYROW", "BYCOL", "SCAN", "MAKEARRAY"}  # 동적 배열 함수 - 이 함수를 쓴(또는 가져온 동적 배열 da) 수식만 옆 칸으로 넘친다
DAY0 = dt.date(1899, 12, 30)


class FErr(Exception):
    def __init__(self, code):
        super().__init__(code)
        self.code = code


class Rng:
    """범위 값 - rows × cols 2차원(행 우선)."""
    def __init__(self, rows):
        self.rows = rows

    @property
    def vals(self):
        return [v for r in self.rows for v in r]


L = r"[^\W\d]"  # 글자(밑줄 포함)
TOK = re.compile("|".join([
    r"(\s+)",
    r'("(?:[^"]|"")*")',
    rf"((?:'(?:[^']|'')+'|{L}[\w.]*)!)?(\$?[A-Za-z]{{1,3}}\$?\d+(?::\$?[A-Za-z]{{1,3}}\$?\d+)?|\$?[A-Za-z]{{1,3}}:\$?[A-Za-z]{{1,3}}|\$?\d+:\$?\d+)(?![\w(])",
    rf"({L}[\w.]*)(?=\s*\()",
    r"(TRUE|FALSE)(?!\w)",
    r"(\d+(?:\.\d*)?(?:[eE][+-]?\d+)?|\.\d+(?:[eE][+-]?\d+)?)",
    r"(<=|>=|<>|[-+*/^&=<>(),%{};:])",
    r"(#N/A|#[A-Z/0]+[!?])",
    rf"((?:{L}[\w.]*)?\[(?:[^\[\]]|\[[^\[\]]*\])*\])",  # 표 구조적 참조 표1[열] · [@열] · 표1[[#Headers],[열]]
    rf"({L}[\w.]*)",
]), re.I)


def col_index(s):
    n = 0
    for ch in s.upper():
        n = n * 26 + ord(ch) - 64
    return n - 1


_COLS = {}  # 열 번호 → 이름 기억(순수 함수 - 칸 읽기마다 부른다)


def col_name(c):
    s = _COLS.get(c)
    if s is not None:
        return s
    k, s = c, ""
    c += 1
    while c:
        c, m = divmod(c - 1, 26)
        s = chr(65 + m) + s
    if 0 <= k < 16384:
        _COLS[k] = s
    return s


_REF1 = re.compile(r"\$?([A-Za-z]{1,3})\$?(\d+)")
_COLONLY, _ROWONLY = re.compile(r"\$?[A-Za-z]{1,3}"), re.compile(r"\$?\d+")


def parse_ref(s):
    m = _REF1.fullmatch(s.strip())
    return (int(m.group(2)) - 1, col_index(m.group(1))) if m else None


def tokenize(src):
    out, i = [], 0
    while i < len(src):
        m = TOK.match(src, i)
        if not m or m.end() == i:
            raise FErr("#NAME?")
        i = m.end()
        g = m.groups()
        if g[0]:
            continue
        if g[1]:
            out.append(("str", g[1][1:-1].replace('""', '"')))
        elif g[3]:
            sheet = g[2][:-1].strip("'").replace("''", "'") if g[2] else None
            if src[i:i + 1] == "#" and ":" not in g[3]:  # 넘친 범위 참조 H2# (엑셀 파일에는 ANCHORARRAY(H2))
                i += 1
                out.append(("ref", g[3], sheet, "#"))
            else:
                out.append(("ref", g[3], sheet))
        elif g[4]:
            fn = g[4].upper()
            out.append(("fn", re.sub(r"^(?:_XL(?:FN|WS)\.)+", "", fn) if fn.startswith("_XL") else fn))  # 파일에 저장된 새 함수 접두사(_xlfn.TEXTJOIN)
        elif g[5]:
            out.append(("bool", g[5].upper() == "TRUE"))
        elif g[6]:
            out.append(("num", float(g[6])))
        elif g[7]:
            out.append(("op", g[7]))
        elif g[8]:
            out.append(("err", g[8]))
        elif g[9]:
            k = g[9].index("[")
            out.append(("sref", g[9][:k] or None, g[9][k + 1:-1]))
        else:
            out.append(("name", g[10]))
    return out


def parse(src, T=None):
    """수식 글 → 구문 트리. T = 이미 나눈 토큰(같은 글을 tokenize 한 것 - Calc.is_dyn 이 나눠 둔 것을 다시 쓴다)."""
    T, p = (tokenize(src) if T is None else T), [0]

    def peek():
        return T[p[0]] if p[0] < len(T) else None

    def is_op(v):
        t = peek()
        return t is not None and t[0] == "op" and t[1] == v

    def eat(v):
        if not is_op(v):
            raise FErr("#NAME?")
        p[0] += 1

    def binl(nxt, ops):
        def f():
            a = nxt()
            while True:  # 토큰을 한 번만 본다
                t = peek()
                if not (t and t[0] == "op" and t[1] in ops):
                    return a
                p[0] += 1
                a = ("bin", t[1], a, nxt())
        return f

    def unary():
        if is_op("-"):
            p[0] += 1
            return ("neg", unary())
        if is_op("+"):
            p[0] += 1
            return unary()
        a = span()
        while is_op("%"):
            p[0] += 1
            a = ("pct", a)
        return a

    def span():
        """범위 연산자 A1:INDEX(…) · INDEX(…):INDEX(…) - 양쪽이 참조인 식(엑셀에서 가장 먼저 묶인다)."""
        a = prim()
        while is_op(":"):
            p[0] += 1
            a = ("span", a, prim())
        return a

    def prim():
        t = peek()
        if t is None:
            raise FErr("#NAME?")
        p[0] += 1
        k = t[0]
        if k in ("num", "str", "bool"):
            return ("lit", t[1])
        if k == "err":
            return ("err", t[1])
        if k == "name":
            return ("name", t[1].upper())  # LET 이름 - 밖에서는 #NAME?
        if k == "sref":
            return ("sref", t[1], t[2])
        if k == "ref":
            if len(t) > 3:
                a = parse_ref(t[1])
                return ("spill", t[2], a[0], a[1])
            ends = t[1].split(":")
            if _COLONLY.fullmatch(ends[0]):  # 열 전체 A:A - 끝 행은 계산할 때 그 탭의 데이터 끝으로
                return ("range", t[2], 0, col_index(ends[0].lstrip("$")), -1, col_index(ends[-1].lstrip("$")))
            if _ROWONLY.fullmatch(ends[0]):  # 행 전체 1:1
                return ("range", t[2], int(ends[0].lstrip("$")) - 1, 0, int(ends[-1].lstrip("$")) - 1, -1)
            a = parse_ref(ends[0])
            b = parse_ref(ends[-1])
            if len(ends) > 1:
                return ("range", t[2], min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1]))
            return ("ref", t[2], a[0], a[1])
        if k == "fn":
            eat("(")
            args = []
            if not is_op(")"):
                while True:
                    args.append(("lit", None) if is_op(",") or is_op(")") else cmp_())
                    if is_op(","):
                        p[0] += 1
                        continue
                    break
            eat(")")
            return ("fn", t[1], args)
        if k == "op" and t[1] == "(":
            a = cmp_()
            eat(")")
            return a
        if k == "op" and t[1] == "{":  # 배열 상수 {1,-3;"가",TRUE} - 쉼표는 열, 세미콜론은 행
            rows = [[]]
            while True:
                neg = is_op("-")
                if neg:
                    p[0] += 1
                e = peek()
                if e is None or e[0] not in ("num", "str", "bool", "err") or (neg and e[0] != "num"):
                    raise FErr("#NAME?")
                p[0] += 1
                rows[-1].append(FErr(e[1]) if e[0] == "err" else fix(-e[1] if neg else e[1]))
                if is_op(","):
                    p[0] += 1
                    continue
                if is_op(";"):
                    p[0] += 1
                    rows.append([])
                    continue
                eat("}")
                break
            if len({len(r) for r in rows}) != 1:
                raise FErr("#VALUE!")
            return ("arr", Rng(rows))
        raise FErr("#NAME?")
    pow_ = binl(unary, ("^",))
    mul = binl(pow_, ("*", "/"))
    add = binl(mul, ("+", "-"))
    cat = binl(add, ("&",))
    cmp_ = binl(cat, ("=", "<>", "<", ">", "<=", ">="))
    ast = cmp_()
    if p[0] < len(T):
        raise FErr("#NAME?")
    return ast


# ---------------------------------------------------------------- 값 바꾸기
def fix(x):
    if isinstance(x, float):
        if math.isinf(x) or math.isnan(x):
            raise FErr("#NUM!")
        y = float(f"{x:.15g}")
        return int(y) if y.is_integer() and abs(y) < 1e15 else y
    return x


def parse_number_text(s):
    s = str(s).strip()
    if not s:
        return None
    m = re.fullmatch(r"([+-]?)((?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d*)?|\.\d+)(?:[eE]([+-]?\d+))?(%?)", s)
    if m:
        v = float(m.group(2).replace(",", "")) * (10 ** int(m.group(3)) if m.group(3) else 1)
        v = -v if m.group(1) == "-" else v
        return v / 100 if m.group(4) else v
    return date_time_text(s)


# 날짜·시각 글 → 일련값(엑셀 실측 - 글이 숫자로 바뀌는 모든 자리: "12:45:30" · "6:45 PM" · "12시 45분" · "2026-12-20" · "20-Dec-2026" · "Dec 20, 2026" · "2026년 12월 20일" · 날짜 시각)
# "6:45PM"(띄움 없음) · "10000:00" · "12/20/2026" · "오후 6:45" 는 못 읽는다(None) - sheetcalc.js dateTimeText 와 같다
MONRX = r"(jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)"
MONTHS = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"]
DATE_RX = [
    (re.compile(r"(\d{4})[-./](\d{1,2})[-./](\d{1,2})"), lambda m: (int(m[1]), int(m[2]), int(m[3]))),
    (re.compile(r"(\d{4})년\s*(\d{1,2})월\s*(\d{1,2})일"), lambda m: (int(m[1]), int(m[2]), int(m[3]))),
    (re.compile(r"(\d{1,2})[- ]" + MONRX + r"[- ](\d{4})", re.I), lambda m: (int(m[3]), MONTHS.index(m[2][:3].lower()) + 1, int(m[1]))),
    (re.compile(MONRX + r"\s+(\d{1,2}),?\s+(\d{4})", re.I), lambda m: (int(m[3]), MONTHS.index(m[1][:3].lower()) + 1, int(m[2]))),
]
TIME_RX = [re.compile(r"(\d{1,4}):(\d{1,2})(?::(\d{1,2}(?:\.\d+)?))?(?:\s+([AP]M))?", re.I), re.compile(r"(\d{1,4})시(?:\s*(\d{1,2})분)?(?:\s*(\d{1,2}(?:\.\d+)?)초)?")]


def time_text(s):
    """하루 안의 소수(시는 9999 까지 · AM/PM 이면 12 까지) 또는 None."""
    for rx in TIME_RX:
        m = rx.fullmatch(s)
        if not m:
            continue
        h, mi, sec = int(m[1]), int(m[2]) if m[2] else 0, float(m[3]) if m[3] else 0
        if h > 9999:
            return None
        if rx.groups > 3 and m[4]:
            if h > 12:
                return None
            h = h % 12 + (12 if m[4][0] in "pP" else 0)
        return (h * 3600 + mi * 60 + sec) / 86400
    return None


def date_time_text(s):
    for rx, ymd in DATE_RX:
        m = rx.match(s)
        if not m:
            continue
        y, mo, dd = ymd(m)
        try:
            day = (dt.date(y, mo, dd) - DAY0).days
        except ValueError:
            return None
        rest = s[m.end():]
        if not rest:
            return day
        if not rest[0].isspace():
            return None
        t = time_text(rest.strip())
        return None if t is None else day + t
    return time_text(s)


def to_num(v):
    if isinstance(v, FErr):
        raise v
    if v is None or v == "":
        return 0
    if isinstance(v, bool):
        return 1 if v else 0
    if isinstance(v, (int, float)):
        return v
    if v in ERRS:
        raise FErr(v)
    n = parse_number_text(v)
    if n is None:
        raise FErr("#VALUE!")
    return n


def general(v):
    if isinstance(v, bool):
        return "TRUE" if v else "FALSE"
    if isinstance(v, int):
        return str(v)
    a = abs(v)
    if a and (a < 1e-9 or a >= 1e15):
        return f"{v:.5E}".replace("E+0", "E+").replace("E-0", "E-")
    s = f"{v:.11g}"
    return str(int(float(s))) if float(s).is_integer() else s


def to_str(v):
    if isinstance(v, FErr):
        raise v
    if v is None:
        return ""
    if isinstance(v, bool):
        return "TRUE" if v else "FALSE"
    if isinstance(v, (int, float)):
        return general(v)
    return str(v)


def to_bool(v):
    if isinstance(v, FErr):
        raise v
    if isinstance(v, str):
        if v.upper() == "TRUE":
            return True
        if v.upper() == "FALSE":
            return False
        raise FErr("#VALUE!")
    return bool(to_num(v))


def rank(v):
    return 0 if v is None else 1 if isinstance(v, (int, float)) and not isinstance(v, bool) else 2 if isinstance(v, str) else 3


def compare(a, b, op):
    if a is None:
        a = "" if isinstance(b, str) else False if isinstance(b, bool) else 0
    if b is None:
        b = "" if isinstance(a, str) else False if isinstance(a, bool) else 0
    if rank(a) != rank(b):
        d = rank(a) - rank(b)
    elif isinstance(a, str):
        x, y = a.lower(), b.lower()
        d = (x > y) - (x < y)
    else:
        d = (a > b) - (a < b)
    return {"=": d == 0, "<>": d != 0, "<": d < 0, ">": d > 0, "<=": d <= 0, ">=": d >= 0}[op]


def date_of(n):
    return DAY0 + dt.timedelta(days=int(math.floor(to_num(n))))


def serial(d):
    return (d - DAY0).days


def add_months(d, k):
    y, m = divmod(d.month - 1 + k, 12)
    y += d.year
    last = (dt.date(y + (m + 1) // 12, (m + 1) % 12 + 1, 1) - dt.timedelta(days=1)).day
    return dt.date(y, m + 1, min(d.day, last))


def wild_rx(s, whole=True):
    """엑셀 와일드카드 → 정규식(대소문자 무시). ? 한 글자 · * 여러 글자 · ~ 뒤의 ~ * ? 는 글자 그대로. whole = 전체 일치(아니면 들어 있기만 - SEARCH)."""
    out, i = [], 0
    while i < len(s):
        ch = s[i]
        if ch == "~" and i + 1 < len(s) and s[i + 1] in "~*?":
            out.append(re.escape(s[i + 1]))
            i += 2
            continue
        out.append(".*" if ch == "*" else "." if ch == "?" else re.escape(ch))
        i += 1
    body = "".join(out)
    return re.compile(f"^{body}$" if whole else body, re.I | re.S)


def has_wild(s):
    return bool(re.search(r"[*?~]", s))


def criteria(c):
    """SUMIF·COUNTIF 조건 → 판정 함수. ">5" · "<>x" · "=a" · "a*b?" · "~*"(글자 *) · 5."""
    if isinstance(c, (int, float)) and not isinstance(c, bool):
        return lambda v: rank(v) == 1 and v == c
    if isinstance(c, bool):  # 조건이 논리값 TRUE · FALSE 면 같은 논리값 칸만(엑셀 실측 - MINIFS(…, D1:D10, TRUE))
        return lambda v: isinstance(v, bool) and v == c
    s = to_str(c)
    m = re.match(r"^(<=|>=|<>|<|>|=)?(.*)$", s, re.S)
    op, rest = m.group(1) or "=", m.group(2)
    n = parse_number_text(rest)
    if n is not None:
        return lambda v: (rank(v) == 1 and compare(v, n, op)) if op != "<>" else not (rank(v) == 1 and v == n)
    if op in ("=", "<>") and has_wild(rest):
        rx = wild_rx(rest)
        hit = lambda v: isinstance(v, str) and bool(rx.match(v))  # noqa: E731
        return hit if op == "=" else (lambda v: not hit(v))
    if op == "=" and rest == "":
        return lambda v: v is None or v == ""
    return lambda v: compare(v if v is not None else "", rest, op) if (isinstance(v, str) or v is None or op == "<>") else (op == "<>")


# ---------------------------------------------------------------- 계산기
class Calc:
    def __init__(self, doc):
        self.doc = doc
        self.sheets = doc.get("sheets") or []
        self.memo, self.busy, self.ast = {}, set(), {}
        self.at = []  # 계산 중인 셀 (행, 열) - ROW()·COLUMN() 인수 없음
        self.dims = {}
        self.spill, self.anchors, self.dyn = {}, {}, {}
        self.extent, self.scope = {}, []  # 동적 배열 기준 칸 → 넘친 크기 (행 수, 열 수) · LET 이름 묶음  # 넘친 칸 (탭 id, 행, 열) → (값, 기준 칸) · 탭별 동적 배열 수식 칸 · 수식 → 동적인가
        self.names, self.naming = {}, set()  # 이름 정의 (탭 id|None, 이름) → 구문 트리 · 계산 중인 이름(순환)
        self.depth = 0  # LAMBDA 부르기 깊이
        self.keep = None  # keep(탭, 칸, raw) 가 참인 수식 칸은 저장된 값 그대로(recalc keep - 수동 계산 · 시트 계산)
        self.softs, self.cyc, self.trail, self.skip, self.todo = {}, 0, [], set(), {}  # 수식 → INDEX·XLOOKUP 넘침 후보인가 · 순환 만난 수 · 계산한 칸 순서 · 미리 계산을 미룬 칸 · 탭 → 아직 계산하지 않은 기준 칸(행 순서)
        self.toks = {}  # 수식 → is_dyn 이 나눈 토큰(아직 구문 트리를 만들지 않은 수식만 - cell 이 parse 에 넘기고 지운다)
        self.rolls, self.hols = 0, {}  # probe 가 계산한 값을 되돌린 수 · 휴일 범위 기억 (탭, 범위) → (rolls, 휴일 집합) - _holidays 참고

    def kept(self, sh, k):
        """다시 계산하지 않고 저장된 값을 쓰는 수식 칸인가 - recalc keep 또는 한도 밖 참조 표지(far_kept)."""
        raw = (sh.get("cells") or {}).get(k)
        if far_kept(raw):
            return True
        if self.keep is None:
            return False
        return isinstance(raw, dict) and bool(raw.get("f")) and bool(self.keep(sh, k, raw))

    def named(self, nm, sh):
        """이름 정의 → 구문 트리(없으면 None). 탭 names(엑셀 시트 범위 이름)가 문서 names 보다 먼저, 이름은 대소문자 무시.
        탭 이름의 참조에 탭이 없으면 그 탭을 가리킨다(문서 이름은 계산하는 칸의 탭)."""
        for owner in (sh, None):
            book = (owner if owner is not None else self.doc).get("names") or {}
            hit = next((v for k, v in book.items() if str(k).upper() == nm), None)
            if hit is None:
                continue
            key = (owner.get("id") if owner is not None else None, nm)
            if key not in self.names:
                try:
                    node = parse(str(hit)[1:] if str(hit).startswith("=") else str(hit))
                except FErr as e:
                    node = ("err", e.code)
                if owner is not None and node[0] in ("ref", "range") and node[1] is None:
                    node = (node[0], owner.get("name")) + node[2:]
                self.names[key] = node
            return self.names[key]
        return None

    def lam_of(self, nm, sh):
        """f(…) 의 f - LET 이름이나 이름 정의에 담긴 LAMBDA(없으면 None)."""
        for sc in reversed(self.scope):
            if nm in sc:
                return sc[nm] if isinstance(sc[nm], Lam) else None
        node = self.named(nm, sh)
        if node is None or nm in self.naming:
            return None
        self.naming.add(nm)
        try:
            f = _cellv(lambda: self.ev(node, sh))
        finally:
            self.naming.discard(nm)
        return f if isinstance(f, Lam) else None

    def call(self, f, vals, sh):
        """LAMBDA 부르기 - 매개변수를 만든 곳의 이름 묶음 위에 얹는다. 이름 정의 LAMBDA 는 자기를 부를 수 있다(깊이 200까지)."""
        if len(vals) != len(f.params):
            raise FErr("#VALUE!")
        if self.depth > 200:
            raise FErr("#NUM!")
        saved = self.scope
        self.scope, self.depth = f.scope + [dict(zip(f.params, vals))], self.depth + 1
        try:
            return self.ev(f.body, sh)
        finally:
            self.scope, self.depth = saved, self.depth - 1

    def deref(self, n, sh):
        """LET 이름이 아닌 이름 → 이름 정의의 참조·식 - 범위를 받는 함수(SUM·COUNT·ROW·OFFSET)가 참조로 보게."""
        if n[0] == "name" and not any(n[1] in sc for sc in self.scope):
            node = self.named(n[1], sh)
            if node is not None and n[1] not in self.naming:
                return node
        return n

    def is_dyn(self, raw):
        if raw.get("da"):
            return True
        f = raw["f"]
        if f not in self.dyn:  # 한 번 토큰으로 나눠 동적 배열인가 · INDEX·XLOOKUP 넘침 후보인가를 같이 정한다(dynamic · soft 와 같은 판정 - 둘이 따로 나누면 세 번)
            try:
                T = tokenize(f[1:] if f.startswith("=") else f)
            except FErr:
                T = ()
            else:
                if f not in self.ast:
                    self.toks[f] = T
            d = any((t[0] == "fn" and t[1] in DYN) or (t[0] == "ref" and len(t) > 3) for t in T)
            self.dyn[f], self.softs[f] = d, not d and any(t[0] == "fn" and t[1] in SOFT for t in T)
        return self.dyn[f]

    def is_soft(self, raw):
        """결과가 배열일 때만 넘치는 수식인가(INDEX · XLOOKUP 을 쓰고 동적 배열 함수는 없는) - sheetcalc.js isSoft 와 같다."""
        if self.is_dyn(raw):
            return False
        return self.softs[raw["f"]]

    def probe(self, sh, k, key):
        """빈 칸을 읽다가 왼쪽 위의 INDEX · XLOOKUP 칸을 미리 계산해 본다 - 그 안에서 계산 중인 칸을 만나면(순환 #REF!) 그동안 계산한 값을 모두 버린다
        (넘치지 않는 보통 수식이 미리 계산 때문에 순환 오류로 굳지 않게 - 그 칸은 나중에 제 차례에 다시 계산된다)."""
        t0, c0 = len(self.trail), self.cyc
        self.cell(sh, k)
        if self.cyc == c0:
            return
        gone = set(self.trail[t0:])
        del self.trail[t0:]
        self.rolls += 1  # 기억해 둔 휴일 집합이 되돌린 값을 담았을 수 있다 - 다음에 다시 읽는다
        for x in gone:
            self.memo.pop(x, None)
            self.extent.pop(x, None)
        for p in [p for p, e in self.spill.items() if (p[0], e[1]) in gone]:
            del self.spill[p]
        self.todo.clear()  # 되돌린 칸이 다시 계산 대상 - 탭별 todo 를 다시 만든다
        self.skip.add(key)

    def sref(self, n, sh):
        """표1[열] · [@열] · 표1[[#Headers],[열1]:[열2]] → ("ref"|"range", 탭 이름, …)."""
        _, name, inner = n
        hit = None
        for s in self.sheets:
            for t in s.get("tables") or []:
                if name and str(t.get("name", "")).lower() == name.lower():
                    hit = (s, t)
                elif not name and s is sh and self.at:
                    r1, c1, r2, c2 = _tref(t)
                    if r1 <= self.at[-1][0] <= r2 and c1 <= self.at[-1][1] <= c2:
                        hit = (s, t)
        if hit is None:
            raise FErr("#REF!")
        s, t = hit
        spec, cols = table_spec(inner)
        r1, c1, r2, c2 = _tref(t)
        names = [str(x).lower() for x in t.get("cols") or []]
        d1 = r1 + (1 if t.get("header", True) else 0)
        d2 = r2 - (1 if t.get("totals") else 0)
        if "@" in spec or "#this row" in spec:
            if not self.at or not d1 <= self.at[-1][0] <= d2:
                raise FErr("#VALUE!")
            ra = rb = self.at[-1][0]
        elif "#all" in spec:
            ra, rb = r1, r2
        else:
            ra, rb = d1, d2
            if "#headers" in spec:
                ra = r1 if t.get("header", True) else d1
                rb = rb if "#data" in spec else ra
            if "#totals" in spec:
                if not t.get("totals"):
                    raise FErr("#REF!")
                rb = r2
                ra = ra if "#data" in spec else r2
        if cols:
            try:
                k = [c1 + names.index(x.lower()) for x in cols]
            except ValueError:
                raise FErr("#REF!")
            ca, cb = min(k), max(k)
        else:
            ca, cb = c1, c2
        tab = None if s is sh else s.get("name")
        return ("ref", tab, ra, ca) if ra == rb and ca == cb else ("range", tab, ra, ca, rb, cb)

    def anchor_list(self, sh):
        """탭의 넘칠 수 있는 수식 칸(동적 배열 · INDEX·XLOOKUP) [(위치, 칸, INDEX·XLOOKUP 인가, 칸 순서)] - 탭마다 한 번 만든다."""
        sid = sh.get("id")
        if sid not in self.anchors:
            anchors = [(p, k, not self.is_dyn(raw)) for k, raw in (sh.get("cells") or {}).items()
                       if isinstance(raw, dict) and raw.get("f") and (self.is_dyn(raw) or self.is_soft(raw)) and (p := parse_ref(k))]
            self.anchors[sid] = [(p, k, sft, n) for n, (p, k, sft) in enumerate(anchors)]
        return self.anchors[sid]

    def spilled(self, sh, r, c):
        """빈 칸(또는 넘친 칸)의 값 - 왼쪽 위의 동적 배열 수식을 먼저 계산해 넘친 값이 있으면 그것."""
        sid = sh.get("id")
        # 아직 계산하지 않은 기준 칸만 행 순서로(todo) - 이분으로 이 칸보다 위(ar ≤ r)인 앞부분만 보고, 계산이 끝난 것은 빼 나간다. 고르는 순서는 칸 순서 그대로(n)
        todo = self.todo.get(sid)
        if todo is None:
            todo = sorted((a for a in self.anchor_list(sh) if (sid, a[1]) not in self.memo), key=lambda a: (a[0][0], a[3]))
            self.todo[sid] = todo
        if not todo:  # 계산을 기다리는 기준 칸이 없다(넘침이 없는 탭 · 다 계산했다) - 아래 고르기·지우기가 할 일이 없으니 넘친 값만 본다(결과 같음)
            hit = self.spill.get((sid, r, c))
            return hit[0] if hit else None
        pick = sorted((a for a in todo[:bisect.bisect_right(todo, r, key=lambda a: a[0][0])] if a[0][1] <= c), key=lambda a: a[3])
        for _, k, sft, _ in pick:
            if (sid, k) in self.memo or (sid, k) in self.busy:
                continue
            if not sft:
                self.cell(sh, k)
            elif (sid, k) not in self.skip:
                self.probe(sh, k, (sid, k))
        if self.todo.get(sid) is todo:  # probe 되돌림이면 목록이 버려졌다(다음에 다시 만든다)
            n = bisect.bisect_right(todo, r, key=lambda a: a[0][0])
            todo[:n] = [a for a in todo[:n] if (sid, a[1]) not in self.memo]
        hit = self.spill.get((sid, r, c))
        return hit[0] if hit else None

    def spill_out(self, sh, k, v):
        """배열 결과를 기준 칸 k 에서 오른쪽·아래로 넘긴다 - 자리에 값이 있으면 #SPILL!."""
        sid, (ar, ac) = sh.get("id"), parse_ref(k)
        h, w = len(v.rows), len(v.rows[0])
        if h * w > 100000:
            return FErr("#SPILL!")
        cells = sh.get("cells") or {}
        for i in range(h):
            for j in range(w):
                if i == j == 0:
                    continue
                raw = cells.get(f"{col_name(ac + j)}{ar + i + 1}")
                busy = raw.get("f") or (raw.get("v") not in (None, "") and not raw.get("sp")) if isinstance(raw, dict) else raw not in (None, "")
                if busy or (sid, ar + i, ac + j) in self.spill:
                    return FErr("#SPILL!")
        for i in range(h):
            for j in range(w):
                if i or j:
                    x = v.rows[i][j]
                    self.spill[(sid, ar + i, ac + j)] = (0 if x is None else x, k)
        self.extent[(sid, k)] = (h, w)
        return v.rows[0][0]

    def sheet(self, name, cur):
        if name is None:
            return cur
        return next((s for s in self.sheets if str(s.get("name", "")).lower() == name.lower()), None)

    def value(self, sh, r, c):
        k = f"{col_name(c)}{r + 1}"
        raw = (sh.get("cells") or {}).get(k)
        if isinstance(raw, dict) and raw.get("f"):
            return self.cell(sh, k)
        if isinstance(raw, dict) and raw.get("sp") and "v" in raw and self.kept(sh, raw["sp"]):  # 다시 계산하지 않는 동적 배열이 넘친 값
            v = raw["v"]
            return FErr(v) if isinstance(v, str) and v in ERRS else v
        v = raw.get("v") if isinstance(raw, dict) and not raw.get("sp") else None if isinstance(raw, dict) else raw
        if v is None:
            v = self.spilled(sh, r, c)
        if isinstance(v, str) and v in ERRS:
            return FErr(v)
        return v

    def cell(self, sh, k):
        key = (sh.get("id"), k)
        if key in self.memo:
            return self.memo[key]
        if key in self.busy:
            self.cyc += 1
            return FErr("#REF!")  # 순환 참조
        if self.kept(sh, k):  # 저장된 값 그대로 - 넘친 범위 크기는 넘친 칸(sp)에서
            sv = sh["cells"][k].get("v")
            v = FErr(sv) if isinstance(sv, str) and sv in ERRS else sv
            dyn, sft = self.is_dyn(sh["cells"][k]), self.is_soft(sh["cells"][k])
            if dyn or sft:  # INDEX · XLOOKUP 은 넘친 칸이 있을 때만
                p, h, w, n = parse_ref(k), 1, 1, 0
                for kk, x in sh["cells"].items():
                    q = parse_ref(kk) if isinstance(x, dict) and x.get("sp") == k else None
                    if q:
                        n += 1
                        h, w = max(h, q[0] - p[0] + 1), max(w, q[1] - p[1] + 1)
                if dyn or n:
                    self.extent[key] = (h, w)
            self.memo[key] = v
            self.trail.append(key)
            return v
        self.busy.add(key)
        self.at.append(parse_ref(k))
        f = sh["cells"][k]["f"]
        try:
            if f not in self.ast:
                try:
                    self.ast[f] = parse(f[1:] if f.startswith("=") else f, self.toks.pop(f, None))
                except FErr as e:
                    self.ast[f] = ("err", e.code)
            v = self.ev(self.ast[f], sh)
            if self.is_dyn(sh["cells"][k]):
                if isinstance(v, Rng) and len(v.vals) > 1:
                    v = self.spill_out(sh, k, v)
                if not isinstance(v, FErr) and (sh.get("id"), k) not in self.extent:
                    self.extent[(sh.get("id"), k)] = (1, 1)
            elif isinstance(v, Rng) and len(v.vals) > 1 and self.is_soft(sh["cells"][k]):
                v = self.spill_out(sh, k, v)  # INDEX · XLOOKUP 결과가 배열 - 넘친다(한 값이면 보통 수식 그대로)
            if isinstance(v, Lam):
                v = FErr("#CALC!")  # 칸 값이 함수 - 엑셀도 #CALC!
            if isinstance(v, Rng):
                v = v.vals[0] if len(v.vals) == 1 else FErr("#VALUE!")
            if v is None:
                v = 0
            v = fix(v) if not isinstance(v, FErr) else v
        except FErr as e:
            v = e
        except (ZeroDivisionError, OverflowError, ValueError, TypeError, IndexError):
            v = FErr("#VALUE!")
        self.busy.discard(key)
        self.at.pop()
        self.memo[key] = v
        self.trail.append(key)
        if not self.busy:
            self.skip.clear()  # 맨 바깥 칸을 다 계산했다 - 순환으로 미뤘던 미리 계산을 다시 해 볼 수 있다
        return v

    def dim(self, s):
        """탭의 데이터 끝 (행 수, 열 수) - 열 전체·행 전체 참조를 여기까지로 자른다."""
        if s.get("id") not in self.dims:
            rr = cc = 0
            for k in s.get("cells") or {}:
                p = parse_ref(k)
                if p:
                    rr, cc = max(rr, p[0] + 1), max(cc, p[1] + 1)
            self.dims[s.get("id")] = (rr, cc)
        return self.dims[s.get("id")]

    def bounds(self, n, s):
        r1, c1, r2, c2 = n[2], n[3], n[4], n[5]
        if r2 < 0 or c2 < 0:
            rr, cc = self.dim(s)
            r2 = max(rr - 1, r1) if r2 < 0 else r2
            c2 = max(cc - 1, c1) if c2 < 0 else c2
        return r1, c1, r2, c2

    def rng(self, n, sh):
        s = self.sheet(n[1], sh)
        if s is None:
            raise FErr("#REF!")
        r1, c1, r2, c2 = self.bounds(n, s)
        out = Rng([[self.value(s, r, c) for c in range(c1, c2 + 1)] for r in range(r1, r2 + 1)])
        out.origin = (r1, c1)
        return out

    def ev(self, n, sh):
        k = n[0]
        if k == "lit":
            return n[1]
        if k == "err":
            raise FErr(n[1])
        if k == "arr":  # 계산된 배열을 범위처럼(GROUPBY 집계 - 빈 칸·글은 건너뜀)
            return n[1]
        if k == "ref":
            s = self.sheet(n[1], sh)
            if s is None:
                raise FErr("#REF!")
            v = self.value(s, n[2], n[3])
            if isinstance(v, FErr):
                raise v
            return v
        if k == "range":
            return self.rng(n, sh)
        if k == "spill":  # H2# - 그 칸의 동적 배열이 넘친 범위 전체
            s = self.sheet(n[1], sh)
            if s is None:
                raise FErr("#REF!")
            key = f"{col_name(n[3])}{n[2] + 1}"
            raw = (s.get("cells") or {}).get(key)
            if isinstance(raw, dict) and raw.get("f"):
                self.cell(s, key)
            h, w = self.extent.get((s.get("id"), key), (0, 0))
            if not h:
                raise FErr("#REF!")
            return self.rng(("range", n[1], n[2], n[3], n[2] + h - 1, n[3] + w - 1), sh)
        if k == "sref":  # 표 구조적 참조 → 셀·범위
            return self.ev(self.sref(n, sh), sh)
        if k == "span":  # A1:INDEX(…) - 두 참조를 감싸는 범위
            return self.ev(self.refnode(n, sh), sh)
        if k == "name":
            for sc in reversed(self.scope):
                if n[1] in sc:
                    v = sc[n[1]]
                    if isinstance(v, FErr):
                        raise v
                    return v
            node = self.named(n[1], sh)  # 이름 정의(매출 = 데이터!$B$2:$B$5 · 세율 = 0.1)
            if node is None:
                raise FErr("#NAME?")
            if n[1] in self.naming:
                raise FErr("#REF!")  # 이름이 자기를 부른다
            self.naming.add(n[1])
            try:
                return self.ev(node, sh)
            finally:
                self.naming.discard(n[1])
        if k == "neg":
            x = self.ev(n[1], sh)
            if isinstance(x, Rng) and len(x.vals) > 1:  # 배열 - 칸마다
                return amap(lambda v: -to_num(v), x)
            return -to_num(self.sc(x))
        if k == "pct":
            return to_num(self.sc(self.ev(n[1], sh))) / 100
        if k == "bin":
            ra, rb = self.ev(n[2], sh), self.ev(n[3], sh)
            if (isinstance(ra, Rng) and len(ra.vals) > 1) or (isinstance(rb, Rng) and len(rb.vals) > 1):  # 배열 수식 - 칸마다(오류는 그 칸만)
                return azip(lambda x, y: self.binop(n[1], x, y), ra, rb)
            return self.binop(n[1], self.sc(ra), self.sc(rb))
        if k == "fn":
            fn = FUNCS.get(n[1])
            if fn is None:  # LET 이름·이름 정의에 담긴 LAMBDA - f(1, 2)
                lam = self.lam_of(n[1], sh)
                if lam is None:
                    raise FErr("#NAME?")
                return self.call(lam, [_cellv(lambda a=a: self.ev(a, sh)) for a in n[2]], sh)
            if n[1] in SCALAR:  # 한 칸 함수에 배열이 오면 칸마다(엑셀 배열 수식처럼 - SUMPRODUCT(--ISNUMBER(SEARCH(x, 범위))))
                vals = [_cellv(lambda a=a: self.ev(a, sh)) if a[0] != "lit" else a[1] for a in n[2]]  # 오류 인수는 값(FErr)으로 - ISERROR 가 본다
                if any(isinstance(v, Rng) and len(v.vals) > 1 for v in vals):
                    big = max((v for v in vals if isinstance(v, Rng)), key=lambda v: len(v.vals))
                    h, w = len(big.rows), len(big.rows[0])
                    pick = lambda v, i, j: (v.rows[i if len(v.rows) > 1 else 0][j if len(v.rows[0]) > 1 else 0] if isinstance(v, Rng) else v)  # noqa: E731
                    return Rng([[_cellv(lambda: fn(self, [("lit", pick(v, i, j)) for v in vals], sh)) for j in range(w)] for i in range(h)])
            return fn(self, n[2], sh)
        raise FErr("#VALUE!")

    def binop(self, op, a, b):
        if isinstance(a, FErr):
            raise a
        if isinstance(b, FErr):
            raise b
        if True:
            if op == "+":
                return to_num(a) + to_num(b)
            if op == "-":
                return to_num(a) - to_num(b)
            if op == "*":
                return to_num(a) * to_num(b)
            if op == "/":
                d = to_num(b)
                if d == 0:
                    raise FErr("#DIV/0!")
                return to_num(a) / d
            if op == "^":
                try:
                    r = to_num(a) ** to_num(b)
                except (OverflowError, ZeroDivisionError):
                    raise FErr("#NUM!")
                if isinstance(r, complex):
                    raise FErr("#NUM!")
                return r
            if op == "&":
                return to_str(a) + to_str(b)
            return compare(a, b, op)

    @staticmethod
    def sc(v):
        if isinstance(v, FErr):
            raise v
        if isinstance(v, Rng):
            if len(v.vals) != 1:
                raise FErr("#VALUE!")
            x = v.vals[0]
            if isinstance(x, FErr):
                raise x
            return x
        return v

    def one(self, args, i, sh, default=None):
        if i >= len(args):
            return default
        return self.sc(self.ev(args[i], sh))

    def nums(self, args, sh, mode=""):
        """집계 인수 - 참조·범위 안은 숫자만(글·빈 칸 무시, 오류는 그대로), 직접 쓴 값은 숫자로. mode count·counta·blank."""
        out = []
        for a in args:
            a = self.refish(a, sh)
            is_ref = a[0] in ("ref", "range", "arr")
            v = self.ev(a, sh)
            for x in (v.vals if isinstance(v, Rng) else [v]):
                if isinstance(x, FErr):
                    if mode in ("count", "counta", "blank"):
                        if mode == "counta":
                            out.append(x)
                        continue
                    raise x
                if mode == "blank":
                    if x is None or x == "":
                        out.append(x)
                elif is_ref:
                    if isinstance(x, (int, float)) and not isinstance(x, bool):
                        out.append(x)
                    elif mode == "counta" and x is not None and x != "":
                        out.append(x)
                elif mode == "counta":
                    if x is not None:
                        out.append(x)
                elif mode == "count":
                    if isinstance(x, (int, float)) or (isinstance(x, str) and parse_number_text(x) is not None):
                        out.append(x)
                else:
                    out.append(to_num(x))
        return out

    def area(self, a, sh):
        v = self.ev(a, sh)
        return v if isinstance(v, Rng) else Rng([[v]])

    def refish(self, n, sh):
        """참조를 돌려주는 함수(INDEX·OFFSET·INDIRECT·CHOOSE·A1:INDEX(…))면 그 참조 노드 - SUM 등이 범위처럼(글·논리는 건너뜀) 보게. 아니면 그대로."""
        n = self.deref(n, sh)
        if (n[0] == "fn" and n[1] in REFFN) or n[0] == "span":
            try:
                return self.refnode(n, sh)
            except FErr:
                pass
        return n

    def refnode(self, n, sh):
        """INDIRECT·OFFSET·INDEX·CHOOSE·A1:B(…)·이름 정의 → 참조 노드(ref·range). 다른 함수가 범위로 쓸 수 있게."""
        n = self.deref(n, sh)
        if n[0] in ("ref", "range"):
            return n
        if n[0] == "sref":
            return self.sref(n, sh)
        if n[0] == "fn" and n[1] == "INDIRECT":
            A = n[2]
            txt = to_str(self.one(A, 0, sh)).strip()
            a1 = to_bool(self.one(A, 1, sh)) if len(A) > 1 else True
            if not a1:
                node = r1c1(txt, self.at[-1] if self.at else (0, 0))
            else:
                try:
                    node = parse(txt)
                except FErr:
                    raise FErr("#REF!")
            if node is not None and node[0] == "name":  # 이름 정의 INDIRECT("매출")
                d = self.deref(node, sh)
                if d is not node and d[0] in ("ref", "range"):
                    node = d
            if node is None or node[0] not in ("ref", "range") or _past_lim(node):
                raise FErr("#REF!")
            return node
        if n[0] == "fn" and n[1] == "INDEX":  # INDEX(범위, 행, 열) - 참조 꼴(A1:INDEX(…) · SUM(INDEX(…, 0, 2)))
            base = self.refnode(n[2][0], sh)
            s = self.sheet(base[1], sh) or sh
            r1, c1, r2, c2 = self.bounds(base, s) if base[0] == "range" else (base[2], base[3], base[2], base[3])
            a, b, e, f = index_box(r2 - r1 + 1, c2 - c1 + 1, n[2], self, sh)
            return ("ref", base[1], r1 + a, c1 + b) if a == e and b == f else ("range", base[1], r1 + a, c1 + b, r1 + e, c1 + f)
        if n[0] == "fn" and n[1] == "CHOOSE":
            i = int(to_num(self.one(n[2], 0, sh)))
            if i < 1 or i >= len(n[2]):
                raise FErr("#VALUE!")
            return self.refnode(n[2][i], sh)
        if n[0] == "span":  # 두 참조를 감싸는 범위 - 같은 탭이어야
            a, b = self.refnode(n[1], sh), self.refnode(n[2], sh)
            sa, sb = self.sheet(a[1], sh), self.sheet(b[1], sh)
            if sa is None or sa is not sb:
                raise FErr("#REF!")
            box = lambda x: self.bounds(x, sa) if x[0] == "range" else (x[2], x[3], x[2], x[3])  # noqa: E731
            p, q = box(a), box(b)
            return ("range", a[1], min(p[0], q[0]), min(p[1], q[1]), max(p[2], q[2]), max(p[3], q[3]))
        if n[0] == "fn" and n[1] == "OFFSET":
            A = n[2]
            base = self.refnode(A[0], sh)
            dr, dc = int(to_num(self.one(A, 1, sh, 0))), int(to_num(self.one(A, 2, sh, 0)))
            s = self.sheet(base[1], sh) or sh
            r1, c1 = base[2], base[3]
            if base[0] == "range":
                r1, c1, r2, c2 = self.bounds(base, s)
                h, w = r2 - r1 + 1, c2 - c1 + 1
            else:
                h = w = 1
            h = int(to_num(self.one(A, 3, sh, h))) if len(A) > 3 and A[3] != ("lit", None) else h
            w = int(to_num(self.one(A, 4, sh, w))) if len(A) > 4 and A[4] != ("lit", None) else w
            r1, c1 = r1 + dr, c1 + dc
            if r1 < 0 or c1 < 0 or h < 1 or w < 1 or r1 + h > 1048576 or c1 + w > 16384:
                raise FErr("#REF!")
            return ("ref", base[1], r1, c1) if h == w == 1 else ("range", base[1], r1, c1, r1 + h - 1, c1 + w - 1)
        raise FErr("#REF!")


def _tref(t):
    a, _, b = str(t.get("ref", "")).partition(":")
    pa, pb = parse_ref(a), parse_ref(b or a)
    if not pa or not pb:
        raise FErr("#REF!")
    return pa[0], pa[1], pb[0], pb[1]


def table_spec(inner):
    """구조적 참조 안쪽 → (특수 지정 집합 {#all,#data,#headers,#totals,#this row,@}, 열 이름 [처음, 끝])."""
    inner = inner.strip()
    spec, cols = set(), []
    if inner.startswith("@"):
        spec.add("@")
        inner = inner[1:].strip()
    if "[" not in inner:
        items = [inner] if inner else []
    else:
        items = re.findall(r"\[([^\]]*)\]", inner)
    for it in items:
        if it.startswith("#"):
            spec.add(it.lower())
        elif it:
            cols.append(it.replace("'", ""))
    if len(cols) > 2:
        cols = [cols[0], cols[-1]]
    return spec, cols


def _cellv(f, *xs):
    try:
        return f(*xs)
    except FErr as e:
        return e


def amap(f, r):
    return Rng([[_cellv(f, v) for v in row] for row in r.rows])


def azip(f, a, b):
    ra = a.rows if isinstance(a, Rng) else [[a]]
    rb = b.rows if isinstance(b, Rng) else [[b]]
    h, w = max(len(ra), len(rb)), max(len(ra[0]), len(rb[0]))
    pick = lambda m, i, j: m[i if len(m) > 1 else 0][j if len(m[0]) > 1 else 0]  # noqa: E731 - 한 칸·한 줄은 늘려 쓴다
    return Rng([[_cellv(f, pick(ra, i, j), pick(rb, i, j)) for j in range(w)] for i in range(h)])


def _row_col(which):
    def f(c, A, sh):
        if not A:
            at = c.at[-1] if c.at else (0, 0)
            return at[which] + 1
        n = c.deref(A[0], sh)
        if n[0] == "ref":
            return n[2 + which] + 1
        if n[0] == "range":
            s = c.sheet(n[1], sh) or sh
            r1, c1, r2, c2 = c.bounds(n, s)
            if which == 0:
                return Rng([[r + 1] for r in range(r1, r2 + 1)]) if r2 > r1 else r1 + 1
            return Rng([[k + 1 for k in range(c1, c2 + 1)]]) if c2 > c1 else c1 + 1
        if (n[0] == "fn" and n[1] in REFFN) or n[0] in ("span", "sref"):
            return f(c, [c.refnode(n, sh)], sh)
        raise FErr("#VALUE!")
    return f


def _indirect(c, A, sh):
    return c.ev(c.refnode(("fn", "INDIRECT", A), sh), sh)


def _offset(c, A, sh):
    return c.ev(c.refnode(("fn", "OFFSET", A), sh), sh)


_SUBTOTAL_FN = {1: "AVERAGE", 2: "COUNT", 3: "COUNTA", 4: "MAX", 5: "MIN", 6: "PRODUCT", 7: "STDEV.S", 8: "STDEV.P", 9: "SUM", 10: "VAR.S", 11: "VAR.P"}
_SUBTOTAL_IN = re.compile(r"\b(?:SUBTOTAL|AGGREGATE)\s*\(", re.I)


def _subtotal(c, A, sh):
    """SUBTOTAL(함수 번호, 참조1, …) - Excel 규칙(sheetcalc.js subtotal 과 같다): 1~11 · 101~111.
    필터로 가린 행(탭 filter.rows)은 언제나 빼고, 101~111 은 손으로 숨긴 행(hiddenRows - 그룹 접기 포함)도 뺀다. 숨긴 열은 빼지 않는다. 참조 안의 다른 SUBTOTAL 칸은 건너뛴다."""
    k = int(math.trunc(to_num(c.one(A, 0, sh))))
    fn = _SUBTOTAL_FN.get(k % 100) if (1 <= k <= 11 or 101 <= k <= 111) else None
    if not fn or len(A) < 2:
        raise FErr("#VALUE!")
    for i in range(1, len(A)):  # 참조 인수가 OFFSET 이면 행·열·높이·너비를 한 번만 계산해 넣는다 - 배열이면 원소마다 참조를 따로(참조 배열)
        n = c.deref(A[i], sh)
        if n[0] != "fn" or n[1] != "OFFSET" or len(n[2]) < 2:
            continue
        B, arr = list(n[2]), {}
        for j in range(1, min(len(B), 5)):
            if B[j][0] != "lit":
                v = c.ev(B[j], sh)
                B[j] = ("lit", v)
                if isinstance(v, Rng) and len(v.vals) > 1:
                    arr[j] = v
        A = list(A)
        A[i] = ("fn", "OFFSET", B)
        if arr:
            return _subtotal_each(c, A, i, arr, sh)
    args = []
    for a0 in A[1:]:
        a = c.refish(a0, sh)
        if a[0] == "sref":
            a = c.refnode(a, sh)
        if a[0] not in ("ref", "range"):
            args.append(a0)
            continue
        s = c.sheet(a[1], sh)
        if s is None:
            raise FErr("#REF!")
        r1, c1, r2, c2 = (a[2], a[3], a[2], a[3]) if a[0] == "ref" else c.bounds(a, s)
        filt = s.get("filter") if isinstance(s.get("filter"), dict) else {}
        hid = {str(x) for x in (filt.get("rows") or [])}
        if k > 100:
            hid |= {str(x) for x in (s.get("hiddenRows") or [])}
        cells = s.get("cells") or {}
        rows = []
        for r in range(r1, r2 + 1):
            if str(r + 1) in hid:
                continue
            for cc in range(c1, c2 + 1):
                raw = cells.get(f"{col_name(cc)}{r + 1}")
                if isinstance(raw, dict) and raw.get("f") and _SUBTOTAL_IN.search(str(raw["f"])):
                    continue
                rows.append([c.value(s, r, cc)])
        args.append(("arr", Rng(rows or [[None]])))
    return FUNCS[fn](c, args, sh)


def _subtotal_each(c, A, i, arr, sh):
    """SUBTOTAL(103, OFFSET(Q11:Q454, ROW(…)-MIN(ROW(…)), 0, 1)) - OFFSET 의 행·열·높이·너비 가운데 배열인 것(arr {인수 자리: Rng})의 원소마다
    OFFSET 참조를 따로 만들어 SUBTOTAL 을 계산한 같은 꼴의 배열(엑셀 참조 배열 - "보이는 행 중 ▶ 인 칸 수" 관용구). 한 칸·한 줄인 배열은 늘려 쓴다."""
    big = max(arr.values(), key=lambda v: len(v.vals))
    h, w = len(big.rows), len(big.rows[0])
    pick = lambda v, r, q: v.rows[r if len(v.rows) > 1 else 0][q if len(v.rows[0]) > 1 else 0]  # noqa: E731
    B = A[i][2]

    def el(r, q):
        C = list(B)
        for j, v in arr.items():
            C[j] = ("lit", pick(v, r, q))
        D = list(A)
        D[i] = ("fn", "OFFSET", C)
        return _subtotal(c, D, sh)
    return Rng([[_cellv(el, r, q) for q in range(w)] for r in range(h)])


def _rows_cols(which):
    def f(c, A, sh):
        n = c.refish(A[0], sh)
        if n[0] == "range" and n[4 + which] < 0:  # 열 전체 A:A = 1048576 행 · 행 전체 1:1 = 16384 열
            return 1048576 - n[2] if which == 0 else 16384 - n[3]
        r = c.area(n, sh)
        return len(r.rows) if which == 0 else len(r.rows[0]) if r.rows else 0
    return f


def round_x(x, n, how=""):
    f = 10 ** n
    y = float(f"{abs(x) * f:.15g}")
    z = math.ceil(y) if how == "up" else math.floor(y) if how == "down" else math.floor(y + 0.5)
    return math.copysign(z / f, x) if z else 0


def _sum(c, A, sh):
    return sum(c.nums(A, sh))


def _avg(c, A, sh):
    lst = c.nums(A, sh)
    if not lst:
        raise FErr("#DIV/0!")
    return sum(lst) / len(lst)


def _median(c, A, sh):
    lst = sorted(c.nums(A, sh))
    if not lst:
        raise FErr("#NUM!")
    m = len(lst) // 2
    return lst[m] if len(lst) % 2 else (lst[m - 1] + lst[m]) / 2


def _if(c, A, sh):
    if not A:
        raise FErr("#VALUE!")
    cond = c.ev(A[0], sh)
    if isinstance(cond, Rng) and len(cond.vals) > 1:  # 배열 조건 - 칸마다(거짓이고 셋째 인수가 없으면 FALSE)
        yes = c.ev(A[1], sh) if len(A) > 1 else True
        no = c.ev(A[2], sh) if len(A) > 2 else False
        ys = yes if isinstance(yes, Rng) else None
        ns = no if isinstance(no, Rng) else None
        rows = []
        for i, row in enumerate(cond.rows):
            out = []
            for j, v in enumerate(row):
                try:
                    t = to_bool(v)
                except FErr as e:
                    out.append(e)
                    continue
                src, sc = (ys, yes) if t else (ns, no)
                out.append(src.rows[i if len(src.rows) > 1 else 0][j if len(src.rows[0]) > 1 else 0] if src is not None else sc)
            rows.append(out)
        return Rng(rows)
    return (c.one(A, 1, sh, True) if len(A) > 1 else True) if to_bool(c.one(A, 0, sh)) else (c.one(A, 2, sh, False) if len(A) > 2 else False)


def _ifs(c, A, sh):
    for i in range(0, len(A) - 1, 2):
        if to_bool(c.one(A, i, sh)):
            return c.one(A, i + 1, sh)
    raise FErr("#N/A")


def _iferror(c, A, sh):
    try:
        return c.one(A, 0, sh)
    except FErr:
        return c.one(A, 1, sh, "") if len(A) > 1 else ""


def _ifna(c, A, sh):
    try:
        return c.one(A, 0, sh)
    except FErr as e:
        if e.code != "#N/A":
            raise
        return c.one(A, 1, sh, "") if len(A) > 1 else ""


def _switch(c, A, sh):
    x = c.one(A, 0, sh)
    i = 1
    while i + 1 < len(A):
        if compare(x, c.one(A, i, sh), "="):
            return c.one(A, i + 1, sh)
        i += 2
    if i < len(A):
        return c.one(A, i, sh)
    raise FErr("#N/A")


def _choose(c, A, sh):
    i = int(to_num(c.one(A, 0, sh)))
    if i < 1 or i >= len(A):
        raise FErr("#VALUE!")
    return c.ev(A[i], sh)  # 고른 인수 그대로(범위도 - SUM(CHOOSE(2, A1:A3, B1:B3)))


def _ifagg(kind):
    """SUMIF·COUNTIF·AVERAGEIF(S) - 조건 범위와 합 범위는 같은 모양."""
    def f(c, A, sh):
        multi = kind.endswith("S")
        if multi:
            sum_rng = c.area(A[0], sh) if kind != "COUNTIFS" else None
            pairs = A[1:] if kind != "COUNTIFS" else A
        else:
            pairs = A[:2]
            sum_rng = c.area(A[2], sh) if len(A) > 2 and kind != "COUNTIF" else None
        conds = []
        for i in range(0, len(pairs) - 1, 2):
            r = c.area(pairs[i], sh)
            if kind in ("MAXIFS", "MINIFS") and (len(r.rows) != len(sum_rng.rows) or len(r.rows[0]) != len(sum_rng.rows[0])):
                raise FErr("#VALUE!")  # 범위 모양이 다르면(엑셀 실측)
            conds.append((r.vals, criteria(c.one(pairs, i + 1, sh))))
        n = len(conds[0][0]) if conds else 0
        hits = [j for j in range(n) if all(j < len(vals) and ok(vals[j]) for vals, ok in conds)]
        if kind.startswith("COUNT"):
            return len(hits)
        src = (sum_rng.vals if sum_rng is not None else conds[0][0])
        xs = [src[j] for j in hits if j < len(src) and isinstance(src[j], (int, float)) and not isinstance(src[j], bool)]
        if kind.startswith("AVERAGE"):
            if not xs:
                raise FErr("#DIV/0!")
            return sum(xs) / len(xs)
        if kind == "MAXIFS":
            return max(xs) if xs else 0  # 맞는 것이 없으면 0(엑셀과 같게)
        if kind == "MINIFS":
            return min(xs) if xs else 0
        return sum(xs)
    return f


def _sumproduct(c, A, sh):
    arrs = [c.area(a, sh).vals for a in A]
    if len({len(x) for x in arrs}) > 1:
        raise FErr("#VALUE!")
    tot = 0
    for vs in zip(*arrs):
        p = 1
        for v in vs:
            p *= v if isinstance(v, (int, float)) and not isinstance(v, bool) else 0
        tot += p
    return tot


def _product(c, A, sh):
    lst = c.nums(A, sh)
    if not lst:
        return 0  # 숫자가 없으면 0(엑셀 실측)
    p = 1
    for x in lst:
        p *= x
    return p


# ---------------------------------------------------------------- 조회 - MATCH·VLOOKUP·HLOOKUP·LOOKUP·XMATCH·XLOOKUP 이 같이 쓴다(sheetcalc.js 와 같은 규칙)
REFFN = {"INDEX", "OFFSET", "INDIRECT", "CHOOSE"}  # 참조를 돌려줄 수 있는 함수


def _past_lim(n):
    """참조 노드가 시트 한계(1,048,576행 · 16,384열)를 넘는가 - INDIRECT("A20000000") · INDIRECT("R1C40000",FALSE) = #REF!(엑셀 · sheetcalc.js pastLim 과 같다).
    열 전체 · 행 전체의 없는 쪽(< 0)은 넘지 않음."""
    return n[2] >= 1048576 or n[3] >= 16384 or (n[0] == "range" and (n[4] >= 1048576 or n[5] >= 16384))


def _same(v, look):
    """찾는 값과 비교할 수 있는 칸 - 빈 칸·오류·형(숫자/글/논리)이 다른 칸은 건너뛴다."""
    return v is not None and not isinstance(v, FErr) and rank(v) == rank(look)


def _exact_ok(look, wild):
    """정확히 같은 값 찾기 - 글은 대소문자 무시, wild 면 ? * ~ 와일드카드(글끼리만)."""
    if wild and isinstance(look, str) and has_wild(look):
        rx = wild_rx(look)
        return lambda v: isinstance(v, str) and bool(rx.match(v))
    return lambda v: _same(v, look) and compare(v, look, "=")


def _bsearch(look, vals, desc, stop=False, strict=False):
    """근사 일치 이진 탐색(엑셀 MATCH 1·-1 · VLOOKUP TRUE · LOOKUP · XMATCH 2/-2) - 정렬돼 있다고 보고 반씩 좁힌다.
    오름차순이면 찾는 값 이하 중 마지막, desc(내림차순)이면 이상 중 마지막 - 같은 값이 여럿이면 마지막 칸. 없으면 -1.
    stop = 같은 값을 만나면 거기서(XMATCH 이진) · strict = 내림차순에서 찾는 값보다 큰 것만(MATCH -1).
    형이 다른 칸은 가운데서 아래로(없으면 위로) 건너뛴다 - 정렬되지 않은 자료에서는 엑셀처럼 뜻밖의 칸이 나올 수 있다."""
    lo, hi, best = 0, len(vals) - 1, -1
    while lo <= hi:
        mid = (lo + hi) >> 1
        m = mid
        while m <= hi and not _same(vals[m], look):
            m += 1
        if m > hi:
            m = mid - 1
            while m >= lo and not _same(vals[m], look):
                m -= 1
            if m < lo:
                break
        if stop and compare(vals[m], look, "="):
            return m
        if compare(vals[m], look, (">" if strict else ">=") if desc else "<="):
            best, lo = m, m + 1
        else:
            hi = m - 1
    return best


def _match_pos(look, vals, mode):
    """MATCH·VLOOKUP 위치(0 부터) - mode 0 정확(와일드카드) · 1 오름차순 근사(같은 값이 여럿이면 마지막) ·
    -1 내림차순 근사(같은 값이 여럿이면 첫 칸, 엑셀 실측). 빈 칸을 찾으면 #N/A."""
    if look is None:
        raise FErr("#N/A")
    if mode == 0:
        ok = _exact_ok(look, True)
        for i, v in enumerate(vals):
            if ok(v):
                return i
        raise FErr("#N/A")
    if mode < 0:  # 찾는 값보다 큰 것 중 마지막 → 그다음 비교할 수 있는 칸이 같은 값이면 그 칸
        p = _bsearch(look, vals, True, strict=True)
        j = p + 1
        while j < len(vals) and not _same(vals[j], look):
            j += 1
        if j < len(vals) and compare(vals[j], look, "="):
            return j
        if p < 0:
            raise FErr("#N/A")
        return p
    i = _bsearch(look, vals, False)
    if i < 0:
        raise FErr("#N/A")
    return i


def _xfind(look, vals, mode, search):
    """XMATCH·XLOOKUP 찾기 → 위치(0 부터) 또는 -1. mode 0 정확 · -1 정확 또는 다음 작은 값 · 1 정확 또는 다음 큰 값 · 2 와일드카드 /
    search 1 처음부터 · -1 끝부터 · 2 이진(오름차순) · -2 이진(내림차순). 다음 작은/큰 값이 여럿이면 찾는 순서로 처음 것."""
    if mode not in (0, -1, 1, 2) or search not in (1, -1, 2, -2):
        raise FErr("#VALUE!")
    if look is None:
        return -1
    if abs(search) == 2:
        if mode == 2:
            raise FErr("#VALUE!")  # 와일드카드는 이진 탐색과 함께 쓸 수 없다
        desc = search < 0
        i = _bsearch(look, vals, desc, stop=True)  # 가운데 칸이 같은 값이면 거기서 멈춘다(엑셀 실측)
        if i >= 0 and compare(vals[i], look, "="):
            return i
        if mode == 0:
            return -1
        if (mode == -1) != desc:
            return i
        return next((j for j in range(i + 1, len(vals)) if _same(vals[j], look)), -1)
    idx = list(range(len(vals)))[::-1 if search < 0 else 1]
    ok = _exact_ok(look, mode == 2)
    hit = next((i for i in idx if ok(vals[i])), None)
    if hit is not None:
        return hit
    if mode not in (1, -1):
        return -1
    best = -1
    for i in idx:
        if _same(vals[i], look) and compare(vals[i], look, ">" if mode == 1 else "<") and (best < 0 or compare(vals[i], vals[best], "<" if mode == 1 else ">")):
            best = i
    return best


def index_box(h, w, A, c, sh):
    """INDEX 고르기 - h×w 영역에서 행·열(0 또는 생략 = 그 줄 전체) → (r1, c1, r2, c2)(영역 안, 0 부터). 한 행 영역에 수 하나면 열 위치.
    음수 #VALUE! · 영역 밖 #REF! · 영역 번호(넷째 인수)는 1 만."""
    def num(i):
        return int(to_num(c.one(A, i, sh))) if i < len(A) and A[i] != ("lit", None) else 0
    r, k = num(1), num(2)
    if len(A) > 3 and (num(3) or 1) != 1:
        raise FErr("#REF!")
    if len(A) <= 2 and h == 1:
        r, k = 0, r
    if r < 0 or k < 0:
        raise FErr("#VALUE!")
    if r > h or k > w:
        raise FErr("#REF!")
    return (r - 1 if r else 0, k - 1 if k else 0, r - 1 if r else h - 1, k - 1 if k else w - 1)


_R1C1 = re.compile(r"^(?:('(?:[^']|'')+'|[^!:]+)!)?R(\[-?\d+\]|\d+)?C(\[-?\d+\]|\d+)?(?::R(\[-?\d+\]|\d+)?C(\[-?\d+\]|\d+)?)?$", re.I)


def r1c1(s, at):
    """R1C1 주소 글(INDIRECT(…, FALSE)) → 참조 노드. R2C3 절대 · R[-1]C[2] 상대(at = 계산하는 칸) · 'Sheet 2'!R1C1:R2C2 · 못 읽으면 None."""
    m = _R1C1.match(str(s).strip())
    if not m:
        return None
    tab = m.group(1)
    if tab:
        tab = re.sub(r"^'|'$", "", tab).replace("''", "'")

    def one(x, base):
        return base if x is None else base + int(x[1:-1]) if x[0] == "[" else int(x) - 1
    r1, c1 = one(m.group(2), at[0]), one(m.group(3), at[1])
    if r1 < 0 or c1 < 0:
        return None
    if ":" not in m.group(0):
        return ("ref", tab, r1, c1)
    r2, c2 = one(m.group(4), at[0]), one(m.group(5), at[1])
    if r2 < 0 or c2 < 0:
        return None
    return ("range", tab, min(r1, r2), min(c1, c2), max(r1, r2), max(c1, c2))


def _tab_ref(t):
    """ADDRESS 의 탭 이름 - 글자·숫자·밑줄·점이 아닌 것이 있거나 숫자로 시작하면 작은따옴표로 감싼다.
    통합 문서 이름이 붙은 [Book1]Sheet1 은 탭 이름 부분만 보고 감싸지 않는다(엑셀 실측)."""
    m = re.fullmatch(r"\[[^\]]+\](.*)", t, re.S)
    p = m.group(1) if m else t
    if re.fullmatch(r"[^\W\d][\w.]*", p) and not re.fullmatch(r"[A-Za-z]{1,3}\d+", p) and not re.fullmatch(r"[Rr]\d*[Cc]\d*", p):
        return t
    return "'" + t.replace("'", "''") + "'"


def _raise(v):
    if isinstance(v, FErr):
        raise v
    return v


def _vlookup(horiz):
    def f(c, A, sh):
        look, tbl = c.one(A, 0, sh), c.area(A[1], sh)
        idx = int(to_num(c.one(A, 2, sh)))
        approx = to_bool(c.one(A, 3, sh, True)) if len(A) > 3 else True
        rows = tbl.rows if not horiz else [list(x) for x in zip(*tbl.rows)]
        if idx < 1:
            raise FErr("#VALUE!")  # 열(행) 번호 1 미만 #VALUE! · 표 너비 밖 #REF!
        if idx > (len(rows[0]) if rows else 0):
            raise FErr("#REF!")
        pos = _match_pos(look, [r[0] for r in rows], 1 if approx else 0)
        return _raise(rows[pos][idx - 1])
    return f


def _match(c, A, sh):
    """찾는 범위는 한 줄(2차원이면 #N/A) · 방식 생략 = 1(오름차순 근사) · 비운 인수(MATCH(x, r, )) = 0."""
    look, a = c.one(A, 0, sh), c.area(A[1], sh)
    t = int(to_num(c.one(A, 2, sh, 1))) if len(A) > 2 else 1
    if len(a.rows) > 1 and len(a.rows[0]) > 1:
        raise FErr("#N/A")
    return _match_pos(look, a.vals, (t > 0) - (t < 0)) + 1


def _index(c, A, sh):
    """행·열 0(또는 생략) = 그 줄 전체(배열) - 참조 꼴(A1:INDEX(…) · SUM(INDEX(…)))은 refnode."""
    t = c.area(A[0], sh)
    r1, c1, r2, c2 = index_box(len(t.rows), len(t.rows[0]), A, c, sh)
    if r1 == r2 and c1 == c2:
        return _raise(t.rows[r1][c1])
    return Rng([row[c1:c2 + 1] for row in t.rows[r1:r2 + 1]])


def _lookup(c, A, sh):
    """근사 일치만(이하 중 가장 큰 - 이진 탐색). 벡터 꼴 LOOKUP(값, 찾는 줄, 결과 줄) · 배열 꼴 LOOKUP(값, 표) = 넓으면 첫 행 → 끝 행, 아니면 첫 열 → 끝 열."""
    look, a = c.one(A, 0, sh), c.area(A[1], sh)
    h, w = len(a.rows), len(a.rows[0])
    wide = w > h
    keys = a.rows[0] if wide else [r[0] for r in a.rows]
    if len(A) > 2:
        r = c.area(A[2], sh)
        res = r.rows[0] if len(r.rows) == 1 else [x[0] for x in r.rows]
    else:
        res = a.rows[h - 1] if wide else [r[w - 1] for r in a.rows]
    if look is None:
        raise FErr("#N/A")
    i = _bsearch(look, keys, False)
    if i < 0:
        raise FErr("#N/A")
    if i >= len(res) and len(A) > 2:  # 결과 줄이 짧으면 같은 방향으로 늘려 읽는다(엑셀 실측 - LOOKUP(2, A1:A10, B1:B5) 가 B6)
        n = c.refish(A[2], sh)
        s = c.sheet(n[1], sh) if n[0] in ("ref", "range") else None
        if s is not None:
            r1, c1, r2, c2 = c.bounds(n, s) if n[0] == "range" else (n[2], n[3], n[2], n[3])
            down = r2 > r1 or (c2 == c1 and not wide)
            return _raise(c.value(s, r1 + i, c1) if down else c.value(s, r1, c1 + i))
    if i >= len(res):
        raise FErr("#N/A")
    return _raise(res[i])


def _xlookup(c, A, sh):
    """XLOOKUP(값, 찾는 줄, 돌려줄 범위, [없을 때], [방식 0], [찾는 순서 1]) - 돌려줄 범위가 여러 열(행)이면 그 행(열) 전체."""
    look, la, ra = c.one(A, 0, sh), c.area(A[1], sh), c.area(A[2], sh)
    lh, lw = len(la.rows), len(la.rows[0])
    if lh > 1 and lw > 1:
        raise FErr("#VALUE!")
    vert = lw == 1 and (lh > 1 or len(ra.rows) == 1)
    if (len(ra.rows) != lh) if vert else (len(ra.rows[0]) != lw):
        raise FErr("#VALUE!")
    i = _xfind(look, la.vals, int(to_num(_opt(c, A, 4, sh, 0))), int(to_num(_opt(c, A, 5, sh, 1))))
    if i < 0:
        if len(A) > 3 and A[3] != ("lit", None):
            return c.ev(A[3], sh)
        raise FErr("#N/A")
    out = [list(ra.rows[i])] if vert else [[r[i]] for r in ra.rows]
    return _raise(out[0][0]) if len(out) == 1 and len(out[0]) == 1 else Rng(out)


def _address(c, A, sh):
    """ADDRESS(행, 열, [1 $A$1 · 2 A$1 · 3 $A1 · 4 A1], [A1 꼴 TRUE / R1C1 FALSE], [탭 이름])."""
    r, k = int(to_num(c.one(A, 0, sh))), int(to_num(c.one(A, 1, sh)))
    ab, a1, st = int(to_num(_opt(c, A, 2, sh, 1))), to_bool(_opt(c, A, 3, sh, True)), _opt(c, A, 4, sh, None)
    if r < 1 or k < 1 or r > 1048576 or k > 16384 or ab < 1 or ab > 4:
        raise FErr("#VALUE!")
    ra, ca = ab in (1, 2), ab in (1, 3)
    s = (("$" if ca else "") + col_name(k - 1) + ("$" if ra else "") + str(r)) if a1 else ("R" + (str(r) if ra else f"[{r}]") + "C" + (str(k) if ca else f"[{k}]"))
    if st is None:
        return s
    t = to_str(st)
    return (_tab_ref(t) if t else "") + "!" + s  # 빈 글이어도 ! 를 붙인다(엑셀 실측 - !$C$2)


def _randbetween(c, A, sh):
    lo, hi = math.ceil(to_num(c.one(A, 0, sh))), math.floor(to_num(c.one(A, 1, sh)))
    if lo > hi:
        raise FErr("#NUM!")
    return random.randint(lo, hi)


def _text1(fn):
    return lambda c, A, sh: fn(to_str(c.one(A, 0, sh)))


def _left(c, A, sh):
    return to_str(c.one(A, 0, sh))[: int(to_num(c.one(A, 1, sh, 1))) if len(A) > 1 else 1]


def _right(c, A, sh):
    s, n = to_str(c.one(A, 0, sh)), int(to_num(c.one(A, 1, sh, 1))) if len(A) > 1 else 1
    return s[-n:] if n else ""


def _mid(c, A, sh):
    s, st, n = to_str(c.one(A, 0, sh)), int(to_num(c.one(A, 1, sh))), int(to_num(c.one(A, 2, sh)))
    if st < 1 or n < 0:
        raise FErr("#VALUE!")
    return s[st - 1: st - 1 + n]


def _substitute(c, A, sh):
    s, old, new = to_str(c.one(A, 0, sh)), to_str(c.one(A, 1, sh)), to_str(c.one(A, 2, sh))
    if len(A) > 3:
        k = int(to_num(c.one(A, 3, sh)))
        if k < 1:
            raise FErr("#VALUE!")
        idx = -1
        for _ in range(k):
            idx = s.find(old, idx + 1)
            if idx < 0:
                return s
        return s[:idx] + new + s[idx + len(old):]
    return s.replace(old, new) if old else s


def _find(ci):
    def f(c, A, sh):
        what, s = to_str(c.one(A, 0, sh)), to_str(c.one(A, 1, sh))
        st = int(to_num(c.one(A, 2, sh, 1))) if len(A) > 2 else 1
        if st < 1 or st > len(s) + 1:
            raise FErr("#VALUE!")  # 시작이 1 미만이거나 글 길이+1 보다 크면(엑셀 실측)
        if ci:
            rx = wild_rx(what, False)
            m = rx.search(s, st - 1)
            if not m:
                raise FErr("#VALUE!")
            return m.start() + 1
        i = s.find(what, st - 1)
        if i < 0:
            raise FErr("#VALUE!")
        return i + 1
    return f


def _textjoin(c, A, sh):
    dv = c.ev(A[0], sh)
    ds, skip = [to_str(x) for x in (dv.vals if isinstance(dv, Rng) else [dv])], to_bool(c.one(A, 1, sh))
    parts = []
    for a in A[2:]:
        v = c.ev(a, sh)
        for x in (v.vals if isinstance(v, Rng) else [v]):
            s = to_str(x)
            if s or not skip:
                parts.append(s)
    out = parts[0] if parts else ""
    for i, q in enumerate(parts[1:]):  # 구분자 배열이면 돌아가며(엑셀 실측)
        out += ds[i % len(ds)] + q
    return out


def _concat(c, A, sh):
    out = []
    for a in A:
        v = c.ev(a, sh)
        out.append("".join(to_str(x) for x in v.vals) if isinstance(v, Rng) else to_str(v))
    return "".join(out)


def _value(c, A, sh):
    """VALUE - 빈 칸 참조(None)는 0, 빈 글 ""(상수 · 수식이 낸 "")는 #VALUE! (엑셀 - 실제 통합 문서 캐시값과 같다). 배열이면 칸마다 - 빈 칸은 0."""
    v = c.one(A, 0, sh)
    if v is None:
        return 0
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return v
    n = parse_number_text(to_str(v))
    if n is None:
        raise FErr("#VALUE!")
    return n


def _text(c, A, sh):
    """TEXT - 글 값은 형식의 글 구역(@)으로 · 날짜로 보일 수 없는 값(음수 날짜 등)은 #VALUE! (sheetcalc.js 와 같다)."""
    v, fmt = c.one(A, 0, sh), to_str(c.one(A, 1, sh))
    try:
        x = to_num(v)
    except FErr:
        return numfmt.text(to_str(v), fmt)
    r = numfmt.format(x, fmt)
    if r.get("bad"):
        raise FErr("#VALUE!")
    return r["text"]


def _date(c, A, sh):
    y, m, d = (int(to_num(c.one(A, i, sh))) for i in range(3))
    base = dt.date(y if y >= 1900 else y + 1900, 1, 1)
    return serial(add_months(base, m - 1)) + d - 1


def _weekday(c, A, sh):
    """방식 1 일=1 · 2 월=1 · 3 월=0 · 11~17 월~일=1 · 그 밖 #NUM! · 음수 날짜 #NUM!."""
    x = to_num(c.one(A, 0, sh))
    if x < 0:
        raise FErr("#NUM!")
    d = date_of(x).isoweekday() % 7  # 0 = 일
    t = int(to_num(_opt(c, A, 1, sh, 1)))
    if t == 1:
        return d + 1
    if t == 2:
        return (d + 6) % 7 + 1
    if t == 3:
        return (d + 6) % 7
    if 11 <= t <= 17:
        return (d - (t - 10) % 7 + 7) % 7 + 1
    raise FErr("#NUM!")


def _eomonth(c, A, sh):
    d = add_months(date_of(_pos_date(c.one(A, 0, sh))), int(to_num(c.one(A, 1, sh))))
    nxt = add_months(dt.date(d.year, d.month, 1), 1)
    return serial(nxt) - 1


def _opt(c, A, i, sh, default):
    """생략할 수 있는 인수 - 없거나 비워 둔 칸(SORT(A1:B5,,-1))이면 default."""
    return default if i >= len(A) or A[i] == ("lit", None) else c.one(A, i, sh)


def _truthy(x):
    if isinstance(x, FErr):
        raise x
    if x is None or x == "":
        return False
    if isinstance(x, str):
        raise FErr("#VALUE!")
    return bool(to_num(x))


def _transpose_rows(rows):
    return [list(r) for r in zip(*rows)]


def _skey(v):
    """정렬 순서 - 숫자 < 글(대소문자 무시) < 논리 < 오류. 빈 칸은 따로 맨 뒤."""
    if isinstance(v, FErr):
        return (3, v.code)
    if isinstance(v, bool):
        return (2, v)
    if isinstance(v, (int, float)):
        return (0, v)
    return (1, str(v).lower())


def _sort_rows(rows, keys):
    """keys = [(행 → 값, 내림차순?)] - 안정 정렬, 빈 칸은 순서와 관계없이 맨 뒤."""
    import functools

    def cmp(a, b):
        for get, desc in keys:
            x, y = get(a), get(b)
            if x is None or y is None:
                if (x is None) != (y is None):
                    return 1 if x is None else -1
                continue
            kx, ky = _skey(x), _skey(y)
            if kx != ky:
                return (1 if kx > ky else -1) * (-1 if desc else 1)
        return 0
    return sorted(rows, key=functools.cmp_to_key(cmp))


def _filter(c, A, sh):
    arr, inc = c.area(A[0], sh), c.area(A[1], sh)
    rows = arr.rows
    h, w = len(rows), len(rows[0])
    if len(inc.rows) == h and len(inc.rows[0]) == 1:
        out = [rows[i] for i in range(h) if _truthy(inc.rows[i][0])]
    elif len(inc.rows) == 1 and len(inc.rows[0]) == w:
        keep = [j for j in range(w) if _truthy(inc.rows[0][j])]
        out = [[r[j] for j in keep] for r in rows] if keep else []
    else:
        raise FErr("#VALUE!")
    if not out:
        if len(A) > 2 and A[2] != ("lit", None):
            return c.ev(A[2], sh)
        raise FErr("#CALC!")
    return Rng(out)


def _sort(c, A, sh):
    rows = c.area(A[0], sh).rows
    idx, order, by_col = int(to_num(_opt(c, A, 1, sh, 1))), to_num(_opt(c, A, 2, sh, 1)), to_bool(_opt(c, A, 3, sh, False))
    if by_col:
        rows = _transpose_rows(rows)
    if idx < 1 or idx > len(rows[0]) or order not in (1, -1):
        raise FErr("#VALUE!")
    out = _sort_rows(rows, [(lambda r: r[idx - 1], order == -1)])
    return Rng(_transpose_rows(out) if by_col else out)


def _sortby(c, A, sh):
    rows = c.area(A[0], sh).rows
    h, w = len(rows), len(rows[0])
    keys, by_col = [], None
    for i in range(1, len(A), 2):
        b = c.area(A[i], sh)
        order = to_num(_opt(c, A, i + 1, sh, 1))
        if order not in (1, -1):
            raise FErr("#VALUE!")
        col = len(b.rows) == h and len(b.rows[0]) == 1 and h > 1 or (h == 1 and w == 1)
        row = len(b.rows) == 1 and len(b.rows[0]) == w
        if not (col or row) or (by_col is not None and by_col != (not col)):
            raise FErr("#VALUE!")
        by_col = not col
        keys.append((b.rows[0] if by_col else [r[0] for r in b.rows], order == -1))
    if not keys:
        raise FErr("#VALUE!")
    base = _transpose_rows(rows) if by_col else rows
    idx = _sort_rows(list(range(len(base))), [(lambda i, vals=vals: vals[i], desc) for vals, desc in keys])
    out = [base[i] for i in idx]
    return Rng(_transpose_rows(out) if by_col else out)


def _ukey(v):
    if isinstance(v, FErr):
        return ("e", v.code)
    if isinstance(v, bool):
        return ("b", v)
    if isinstance(v, (int, float)):
        return ("n", v)
    return ("z",) if v is None else ("s", str(v).lower())


def _unique(c, A, sh):
    rows = c.area(A[0], sh).rows
    by_col, once = to_bool(_opt(c, A, 1, sh, False)), to_bool(_opt(c, A, 2, sh, False))
    base = _transpose_rows(rows) if by_col else rows
    seen, order = {}, []
    for r in base:
        k = tuple(_ukey(v) for v in r)
        if k not in seen:
            seen[k] = [r, 0]
            order.append(k)
        seen[k][1] += 1
    out = [seen[k][0] for k in order if not once or seen[k][1] == 1]
    if not out:
        raise FErr("#CALC!")
    return Rng(_transpose_rows(out) if by_col else out)


def _sequence(c, A, sh):
    h, w = int(to_num(c.one(A, 0, sh))), int(to_num(_opt(c, A, 1, sh, 1)))
    start, step = to_num(_opt(c, A, 2, sh, 1)), to_num(_opt(c, A, 3, sh, 1))
    if h < 1 or w < 1:
        raise FErr("#CALC!")
    if h * w > 100000:
        raise FErr("#NUM!")
    return Rng([[start + step * (i * w + j) for j in range(w)] for i in range(h)])


def _is(test):
    def f(c, A, sh):
        try:
            v = c.one(A, 0, sh)
        except FErr as e:
            return test(e)
        return test(v)
    return f


FUNCS = {
    "SUM": _sum, "AVERAGE": _avg, "MEDIAN": _median, "PRODUCT": _product,
    "MIN": lambda c, A, sh: min(c.nums(A, sh), default=0), "MAX": lambda c, A, sh: max(c.nums(A, sh), default=0),
    "COUNT": lambda c, A, sh: len(c.nums(A, sh, "count")), "COUNTA": lambda c, A, sh: len(c.nums(A, sh, "counta")),
    "COUNTBLANK": lambda c, A, sh: len(c.nums(A, sh, "blank")),
    "SUMIF": _ifagg("SUMIF"), "SUMIFS": _ifagg("SUMIFS"), "COUNTIF": _ifagg("COUNTIF"), "COUNTIFS": _ifagg("COUNTIFS"),
    "AVERAGEIF": _ifagg("AVERAGEIF"), "AVERAGEIFS": _ifagg("AVERAGEIFS"), "SUMPRODUCT": _sumproduct,
    "ROUND": lambda c, A, sh: round_x(to_num(c.one(A, 0, sh)), int(to_num(c.one(A, 1, sh, 0)))),
    "ROUNDUP": lambda c, A, sh: round_x(to_num(c.one(A, 0, sh)), int(to_num(c.one(A, 1, sh, 0))), "up"),
    "ROUNDDOWN": lambda c, A, sh: round_x(to_num(c.one(A, 0, sh)), int(to_num(c.one(A, 1, sh, 0))), "down"),
    "INT": lambda c, A, sh: math.floor(to_num(c.one(A, 0, sh))), "ABS": lambda c, A, sh: abs(to_num(c.one(A, 0, sh))),
    "MOD": lambda c, A, sh: _mod(to_num(c.one(A, 0, sh)), to_num(c.one(A, 1, sh))),
    "IF": _if, "IFS": _ifs, "IFERROR": _iferror, "IFNA": _ifna, "SWITCH": _switch, "CHOOSE": _choose,
    "AND": lambda c, A, sh: all(to_bool(c.one(A, i, sh)) for i in range(len(A))),
    "OR": lambda c, A, sh: any(to_bool(c.one(A, i, sh)) for i in range(len(A))),
    "NOT": lambda c, A, sh: not to_bool(c.one(A, 0, sh)),
    "VLOOKUP": _vlookup(False), "HLOOKUP": _vlookup(True), "MATCH": _match, "INDEX": _index, "XLOOKUP": _xlookup,
    "LOOKUP": _lookup, "ADDRESS": _address, "RAND": lambda c, A, sh: random.random(), "RANDBETWEEN": _randbetween,
    "CONCAT": _concat, "CONCATENATE": _concat, "TEXTJOIN": _textjoin,
    "LEFT": _left, "RIGHT": _right, "MID": _mid, "LEN": _text1(len), "TRIM": _text1(lambda s: re.sub(r" +", " ", s.strip(" "))),
    "UPPER": _text1(str.upper), "LOWER": _text1(str.lower), "SUBSTITUTE": _substitute, "FIND": _find(False), "SEARCH": _find(True),
    "VALUE": _value, "TEXT": _text,
    "TODAY": lambda c, A, sh: serial(dt.date.today()),
    "NOW": lambda c, A, sh: serial(dt.date.today()) + (dt.datetime.now() - dt.datetime.combine(dt.date.today(), dt.time())).seconds / 86400,
    "DATE": _date, "YEAR": lambda c, A, sh: date_of(c.one(A, 0, sh)).year, "MONTH": lambda c, A, sh: date_of(c.one(A, 0, sh)).month,
    "DAY": lambda c, A, sh: date_of(c.one(A, 0, sh)).day, "WEEKDAY": _weekday,
    "EDATE": lambda c, A, sh: serial(add_months(date_of(_pos_date(c.one(A, 0, sh))), int(to_num(c.one(A, 1, sh))))), "EOMONTH": _eomonth,
    "ROW": _row_col(0), "COLUMN": _row_col(1), "ROWS": _rows_cols(0), "COLUMNS": _rows_cols(1),
    "INDIRECT": _indirect, "OFFSET": _offset, "SUBTOTAL": _subtotal,
    "FILTER": _filter, "SORT": _sort, "SORTBY": _sortby, "UNIQUE": _unique, "SEQUENCE": _sequence,
    "TRANSPOSE": lambda c, A, sh: Rng(_transpose_rows(c.area(A[0], sh).rows)),
    "HYPERLINK": lambda c, A, sh: c.one(A, 1, sh) if len(A) > 1 else c.one(A, 0, sh),  # 보이는 글만 - 주소 따라가기는 시트 화면(sheetcalc.js link)
    "ISBLANK": lambda c, A, sh: A[0][1] is None if A and A[0][0] == "lit" else _is(lambda v: v is None or v == "")(c, A, sh), "ISNUMBER": _is(lambda v: isinstance(v, (int, float)) and not isinstance(v, bool)),  # ISBLANK - 직접 쓴 "" 는 빈 칸이 아니다(엑셀 실측)
    "ISTEXT": _is(lambda v: isinstance(v, str)), "ISERROR": _is(lambda v: isinstance(v, FErr)), "ISNA": _is(lambda v: isinstance(v, FErr) and v.code == "#N/A"),
}


SCALAR = {"ISNUMBER", "ISTEXT", "ISBLANK", "ISERROR", "ISNA", "SEARCH", "FIND", "LEFT", "RIGHT", "MID", "LEN", "TRIM", "UPPER", "LOWER", "SUBSTITUTE",
          "VALUE", "TEXT", "ABS", "INT", "ROUND", "ROUNDUP", "ROUNDDOWN", "MOD", "YEAR", "MONTH", "DAY", "NOT"}


def _mod(a, b):
    if b == 0:
        raise FErr("#DIV/0!")
    return a - b * math.floor(a / b)


# ---------------------------------------------------------------- 표시 형식 - 공용 엔진(numfmt.py · 화면 nexa-numfmt.js 와 같은 규칙)
def format_value(v, fmt):
    """값 → 형식 코드대로 보이는 글(TEXT 함수 · sheet_link 표 글)."""
    return numfmt.text(v, fmt)


# ---------------------------------------------------------------- 문서 전체 계산
def far_kept(raw):
    """가져오기 한도 밖 칸을 가리켜 엑셀 값을 그대로 쓰는 수식 칸인가(PG-232 - sheet_import.far_mark 의 farRef 가 지금 수식 글과 같다 · sheetcalc.js farKept 와 같다)."""
    return isinstance(raw, dict) and bool(raw.get("f")) and raw.get("farRef") == raw.get("f") and raw.get("v") is not None


def recalc(doc, keep=None):
    """모든 탭의 수식을 계산해 v 에 넣는다(오류는 "#…" 문자열). 바뀐 셀 수.
    keep(탭, 칸, raw) 가 참인 수식 칸은 다시 계산하지 않고 저장된 v 를 그대로 쓴다(엑셀 수동 계산 · 시트 계산 - sheetcalc.js recalc opt.keep 과 같다)."""
    c = Calc(doc)
    c.keep = keep
    changed = 0
    no_tables = not any(s.get("tables") for s in doc.get("sheets") or [])
    for sh in doc.get("sheets") or []:
        for k, raw in (sh.get("cells") or {}).items():
            if isinstance(raw, dict) and raw.get("f"):
                if (keep is not None and keep(sh, k, raw)) or far_kept(raw):
                    continue
                raw.pop("farRef", None)  # 낡은 표지(글이 바뀜 · 값 없음) - 버리고 보통 수식(계산값으로 굳지 않게 · sheetcalc.js writeBack 과 같다)
                v = c.cell(sh, k)
                v = v.code if isinstance(v, FErr) else v
                if v == "#NAME?" and raw.get("v") not in (None, "#NAME?") and (unknown_fn(raw["f"]) or unknown_name(raw["f"], c, sh)):
                    continue  # 매크로(VBA) 사용자 함수·정의를 모르는 이름 - 계산할 수 없어 엑셀이 마지막에 계산한 값을 그대로 둔다
                if v == "#REF!" and no_tables and "[" in raw["f"] and raw.get("v") not in (None, "#REF!"):
                    continue  # 표 정의 없이 가져온 옛 문서의 구조적 참조 - 엑셀 값을 그대로
                if raw.get("v") != v:
                    raw["v"] = v
                    changed += 1
    return changed + sync_spill(doc, c)


def _let(c, A, sh):
    """LET(이름1, 값1, …, 계산) - 이름은 뒤의 값·계산에서 쓴다."""
    if len(A) < 3 or len(A) % 2 == 0:
        raise FErr("#VALUE!")
    c.scope.append({})
    try:
        for i in range(0, len(A) - 1, 2):
            if A[i][0] != "name":
                raise FErr("#NAME?")
            c.scope[-1][A[i][1]] = _cellv(lambda i=i: c.ev(A[i + 1], sh))
        return c.ev(A[-1], sh)
    finally:
        c.scope.pop()


def _ymd(y, m, d):
    """그 달 1일에서 d-1 일 뒤(2월 29일이 없는 해면 3월 1일 - JS Date.UTC 와 같다)."""
    return dt.date(y, m, 1) + dt.timedelta(days=d - 1)


def _pos_date(v):
    """날짜 인수 - 음수면 #NUM!(EDATE · EOMONTH)."""
    x = to_num(v)
    if x < 0:
        raise FErr("#NUM!")
    return x


def _datedif(c, A, sh):
    a, b, u = date_of(c.one(A, 0, sh)), date_of(c.one(A, 1, sh)), to_str(c.one(A, 2, sh)).upper()
    if a > b:
        raise FErr("#NUM!")
    months = (b.year - a.year) * 12 + b.month - a.month - (1 if b.day < a.day else 0)
    if u == "Y":
        return months // 12
    if u == "M":
        return months
    if u == "D":
        return (b - a).days
    if u == "YM":
        return months % 12
    if u == "MD":
        return b.day - a.day if b.day >= a.day else b.day - a.day + (dt.date(b.year, b.month, 1) - dt.timedelta(days=1)).day  # 앞 달 날 수로 - 음수도 나온다(엑셀 실측 1/31→3/1 = -1)
    if u == "YD":  # 끝 날짜의 월·일을 시작 해(지났으면 다음 해)로 옮겨 센다(엑셀 실측)
        e = _ymd(a.year, b.month, b.day)
        if e < a:
            e = _ymd(a.year + 1, b.month, b.day)
        return (e - a).days
    raise FErr("#NUM!")


def _hol_key(c, n, sh):
    """휴일 인수를 기억해도 되는 꼴이면 (탭, 범위) 열쇠, 아니면 None.
    칸 참조 · 범위 참조만(이름 · 표 참조 · 함수 결과는 계산하는 칸 · LET 묶음에 따라 달라질 수 있다), 그리고 그 탭에 넘칠 수 있는 수식(동적 배열 ·
    INDEX · XLOOKUP)이 하나도 없을 때만 - 그러면 빈 칸은 늘 빈 칸이다(나중에 계산되는 기준 칸이 넘쳐 들어와 값이 생길 수 없다)."""
    if n[0] not in ("ref", "range"):
        return None
    s = c.sheet(n[1], sh)
    if s is None or c.anchor_list(s):
        return None
    return (id(s),) + (c.bounds(n, s) if n[0] == "range" else (n[2], n[3], n[2], n[3]))


def _holidays(c, A, i, sh):
    """휴일 인수 → 날짜 일련번호 집합. 같은 (탭, 범위)는 한 계산기(recalc 한 번 · 조건부 서식 판정 한 번) 안에서 한 번만 읽는다.
    기억이 낡지 않는 까닭: 계산기는 계산 도중 칸을 고치지 않는다(상수 칸은 그대로 · 수식 칸은 memo 에 한 번 정해지면 그대로).
    예외는 ① 넘친 값이 나중에 생기는 것 - 넘칠 수식이 있는 탭은 기억하지 않는다(_hol_key) ② 순환 - 읽는 동안 순환을 만났으면(cyc 증가 ·
    계산 중인 칸을 #REF! 로 읽음) 기억하지 않는다 ③ probe 의 되돌림(memo 에서 값을 지움) - rolls 가 바뀌면 다시 읽는다. 읽다 오류가 나면 기억하지 않는다."""
    if i >= len(A) or A[i] == ("lit", None):
        return set()
    key = _hol_key(c, A[i], sh)
    hit = c.hols.get(key) if key is not None else None
    if hit is not None and hit[0] == c.rolls:
        return hit[1]
    cyc0, rolls0 = c.cyc, c.rolls
    hol = frozenset(int(to_num(v)) for v in c.area(A[i], sh).vals if v not in (None, ""))
    if key is not None and c.cyc == cyc0 and c.rolls == rolls0:
        c.hols[key] = (rolls0, hol)
    return hol


def _networkdays(c, A, sh):
    a, b = int(to_num(c.one(A, 0, sh))), int(to_num(c.one(A, 1, sh)))
    hol, sign = _holidays(c, A, 2, sh), 1
    if a > b:
        a, b, sign = b, a, -1
    return sign * sum(1 for d in range(a, b + 1) if date_of(d).weekday() < 5 and d not in hol)


def _workday(c, A, sh):
    d, n = int(to_num(c.one(A, 0, sh))), int(to_num(c.one(A, 1, sh)))
    hol, step = _holidays(c, A, 2, sh), 1 if n >= 0 else -1
    while n:
        d += step
        if date_of(d).weekday() < 5 and d not in hol:
            n -= step
    return d


def _xmatch(c, A, sh):
    look, a = c.one(A, 0, sh), c.area(A[1], sh)
    if len(a.rows) > 1 and len(a.rows[0]) > 1:
        raise FErr("#VALUE!")
    i = _xfind(look, a.vals, int(to_num(_opt(c, A, 2, sh, 0))), int(to_num(_opt(c, A, 3, sh, 1))))
    if i < 0:
        raise FErr("#N/A")
    return i + 1


def _rows(c, A, i, sh):
    return [list(r) for r in c.area(A[i], sh).rows]


def _take_drop(drop):
    def f(c, A, sh):
        rows = _rows(c, A, 0, sh)
        h, w = len(rows), len(rows[0])
        r = _opt(c, A, 1, sh, None)
        k = _opt(c, A, 2, sh, None)

        def cut(n, size):
            if n is None:
                return 0, size
            n = int(to_num(n))
            if drop:
                return (n, size) if n >= 0 else (0, size + n)
            return (0, n) if n >= 0 else (size + n, size)
        r1, r2 = cut(r, h)
        c1, c2 = cut(k, w)
        out = [row[max(c1, 0):max(c2, 0)] for row in rows[max(r1, 0):max(r2, 0)]]
        if not out or not out[0]:
            raise FErr("#CALC!")
        return Rng(out)
    return f


def _choose(cols):
    def f(c, A, sh):
        rows = _rows(c, A, 0, sh)
        size = len(rows[0]) if cols else len(rows)
        idx = []
        for i in range(1, len(A)):
            for v in c.area(A[i], sh).vals:
                n = int(to_num(v))
                if n == 0 or abs(n) > size:
                    raise FErr("#VALUE!")
                idx.append(n - 1 if n > 0 else size + n)
        if not idx:
            raise FErr("#VALUE!")
        return Rng([[r[j] for j in idx] for r in rows] if cols else [rows[j] for j in idx])
    return f


def _stack(horiz):
    def f(c, A, sh):
        parts = [_rows(c, A, i, sh) for i in range(len(A))]
        if horiz:
            h = max(len(p) for p in parts)
            return Rng([[x for p in parts for x in (p[i] if i < len(p) else [FErr("#N/A")] * len(p[0]))] for i in range(h)])
        w = max(len(p[0]) for p in parts)
        return Rng([r + [FErr("#N/A")] * (w - len(r)) for p in parts for r in p])
    return f


def _to_line(col):
    def f(c, A, sh):
        rows = _rows(c, A, 0, sh)
        ignore = int(to_num(_opt(c, A, 1, sh, 0)))
        by_col = to_bool(_opt(c, A, 2, sh, False))
        vals = [r[j] for j in range(len(rows[0])) for r in rows] if by_col else [x for r in rows for x in r]
        vals = [x for x in vals if not ((ignore in (1, 3) and x is None) or (ignore in (2, 3) and isinstance(x, FErr)))]
        if not vals:
            raise FErr("#CALC!")
        return Rng([[x] for x in vals] if col else [vals])
    return f


def _textsplit(c, A, sh):
    text = to_str(c.one(A, 0, sh))
    cd = to_str(_opt(c, A, 1, sh, ""))
    rd = _opt(c, A, 2, sh, None)
    skip = to_bool(_opt(c, A, 3, sh, False))
    ci, rds = to_num(_opt(c, A, 4, sh, 0)) != 0, "" if rd is None else to_str(rd)
    if not cd and not rds:
        raise FErr("#VALUE!")  # 구분자가 모두 비면(엑셀 실측)
    pad = _opt(c, A, 5, sh, FErr("#N/A")) if len(A) > 5 and A[5] != ("lit", None) else FErr("#N/A")

    def cut(s, d):  # 4번째 = 1 이면 대소문자 무시
        return re.split(re.escape(d), s, flags=re.I) if ci else s.split(d)
    lines = cut(text, rds) if rds else [text]
    rows = [(cut(ln, cd) if cd else [ln]) for ln in lines]
    if skip:
        rows = [[x for x in r if x != ""] for r in rows]
        rows = [r for r in rows if r]
    if not rows:
        raise FErr("#CALC!")
    w = max(len(r) for r in rows)
    return Rng([r + [pad] * (w - len(r)) for r in rows])


FUNCS.update({"TAKE": _take_drop(False), "DROP": _take_drop(True), "CHOOSECOLS": _choose(True), "CHOOSEROWS": _choose(False),
              "HSTACK": _stack(True), "VSTACK": _stack(False), "TOCOL": _to_line(True), "TOROW": _to_line(False), "TEXTSPLIT": _textsplit})
FUNCS.update({"LET": _let, "DATEDIF": _datedif, "NETWORKDAYS": _networkdays, "WORKDAY": _workday, "XMATCH": _xmatch})

# ---------------------------------------------------------------- LAMBDA (엑셀 365) - 값으로 넘기는 함수. MAP·BYROW·BYCOL·REDUCE·SCAN·MAKEARRAY·GROUPBY 가 부르고,
# LET 이름·이름 정의(이름 관리자 사용자 함수 =세후(금액))에 담으면 f(값) 으로 부른다
class Lam:
    def __init__(self, params, body, scope):
        self.params, self.body, self.scope = params, body, scope  # 매개변수 이름 · 본문 · 만든 곳의 LET 이름 묶음


def _lambda(c, A, sh):
    if not A or any(a[0] != "name" for a in A[:-1]):
        raise FErr("#VALUE!")
    return Lam([a[1] for a in A[:-1]], A[-1], list(c.scope))


def _scalar(v):
    """LAMBDA 결과 한 칸 - 1×1 배열은 값, 더 크면 #CALC!(엑셀: 배열의 배열은 안 된다)."""
    if isinstance(v, Rng):
        if len(v.vals) != 1:
            raise FErr("#CALC!")
        v = v.vals[0]
    if isinstance(v, FErr):
        raise v
    return v


def _lam_arg(c, A, i, sh):
    f = c.ev(A[i], sh) if i < len(A) else None
    if not isinstance(f, Lam):
        raise FErr("#VALUE!")
    return f


def _map(c, A, sh):
    if len(A) < 2:
        raise FErr("#VALUE!")
    f, arrs = _lam_arg(c, A, len(A) - 1, sh), [c.area(a, sh) for a in A[:-1]]
    h, w = len(arrs[0].rows), len(arrs[0].rows[0])
    if any(len(a.rows) != h or len(a.rows[0]) != w for a in arrs):
        raise FErr("#VALUE!")
    return Rng([[_cellv(lambda i=i, j=j: _scalar(c.call(f, [a.rows[i][j] for a in arrs], sh))) for j in range(w)] for i in range(h)])


def _by(rows_):
    def f(c, A, sh):
        rows, lam = c.area(A[0], sh).rows, _lam_arg(c, A, 1, sh)
        if rows_:
            return Rng([[_cellv(lambda r=r: _scalar(c.call(lam, [Rng([r])], sh)))] for r in rows])
        return Rng([[_cellv(lambda j=j: _scalar(c.call(lam, [Rng([[r[j]] for r in rows])], sh))) for j in range(len(rows[0]))]])
    return f


def _reduce(scan):
    def f(c, A, sh):
        acc = _opt(c, A, 0, sh, 0)
        arr, lam = c.area(A[1], sh), _lam_arg(c, A, 2, sh)
        out = []
        for row in arr.rows:
            line = []
            for v in row:
                acc = _scalar(c.call(lam, [acc, v], sh))
                line.append(acc)
            out.append(line)
        return Rng(out) if scan else acc
    return f


def _makearray(c, A, sh):
    h, w, lam = int(to_num(c.one(A, 0, sh))), int(to_num(c.one(A, 1, sh))), _lam_arg(c, A, 2, sh)
    if h < 1 or w < 1:
        raise FErr("#VALUE!")
    if h * w > 100000:
        raise FErr("#NUM!")
    return Rng([[_cellv(lambda i=i, j=j: _scalar(c.call(lam, [i + 1, j + 1], sh))) for j in range(w)] for i in range(h)])


FUNCS.update({"LAMBDA": _lambda, "MAP": _map, "BYROW": _by(True), "BYCOL": _by(False), "REDUCE": _reduce(False), "SCAN": _reduce(True), "MAKEARRAY": _makearray})

# ---------------------------------------------------------------- 수식형 요약 GROUPBY·PIVOTBY (엑셀 365) - 집계는 함수 이름(SUM, 파일에는 _xleta.SUM) 또는 LAMBDA
AGG = ("SUM", "AVERAGE", "COUNT", "COUNTA", "MAX", "MIN", "MEDIAN", "PRODUCT")


def _agg_fn(c, n, sh):
    """집계 - 함수 이름(SUM·_xleta.SUM) 또는 LAMBDA(값 열을 받아 한 값)."""
    nm = re.sub(r"^_XLETA\.", "", n[1]) if n[0] == "name" else None
    if nm in AGG:
        return nm
    f = c.ev(n, sh)
    if not isinstance(f, Lam):
        raise FErr("#VALUE!")
    return f


def _agg(c, fn, vals, sh):
    """값 목록을 범위처럼(빈 칸·글은 건너뜀) 집계 - 오류는 그 칸만."""
    try:
        if isinstance(fn, Lam):
            return _scalar(c.call(fn, [Rng([[v] for v in vals] or [[None]])], sh))
        return FUNCS[fn](c, [("arr", Rng([[v] for v in vals] or [[None]]))], sh)
    except FErr as e:
        return e


def _picked(c, A, i, n, sh):
    """거르기 배열(행마다 참·거짓) → 남길 행 번호."""
    if i >= len(A) or A[i] == ("lit", None):
        return list(range(n))
    f = c.area(A[i], sh).rows
    if len(f) != n:
        raise FErr("#VALUE!")
    return [k for k in range(n) if _truthy(f[k][0])]


def _groups(rows, idx):
    """같은 키(대소문자 무시)끼리 - 처음 나온 순서, (보이는 키, 행 번호들)."""
    seen, out = {}, []
    for k in idx:
        key = tuple(_ukey(v) for v in rows[k])
        if key not in seen:
            seen[key] = (["" if v is None else v for v in rows[k]], [])
            out.append(seen[key])
        seen[key][1].append(k)
    return out


def _fields(c, A, i_hdr, vals, sh):
    """머리글 인수(생략 = 값 첫 줄이 글이고 둘째 줄이 숫자면 1) → (자료 첫 줄이 머리글인가, 결과에 머리글을 보이나). 0 없음 · 1 있음 · 2 없음(만들어 보임) · 3 있음(보임)."""
    hdr = _opt(c, A, i_hdr, sh, None)
    if hdr is None:
        hdr = 1 if len(vals) > 1 and isinstance(vals[0][0], str) and isinstance(vals[1][0], (int, float)) and not isinstance(vals[1][0], bool) else 0
    hdr = int(to_num(hdr))
    if hdr not in (0, 1, 2, 3):
        raise FErr("#VALUE!")
    return hdr in (1, 3), hdr in (2, 3)


def _names(has, rows, w, label):
    """머리글 - 자료 첫 줄, 없으면 만든 이름(Row Field 1 · Column Field 1 · Value 1, 엑셀과 같게)."""
    return ["" if v is None else v for v in rows[0]] if has else [f"{label} {i + 1}" for i in range(w)]


def _sorts(c, A, i, sh, kw, vw):
    """정렬 인수(한 값 또는 배열, 생략 = 1) → (단계별 내림차순인가 [kw], 값 정렬 (값 열, 내림차순인가) 또는 None).
    ±n ≤ 키 열 수는 그 단계의 키(나머지 단계는 오름차순), 그보다 크면 값 열 - 값 열은 혼자만(배열에 섞으면 #VALUE!). 0 은 #VALUE!(엑셀과 같게)."""
    ks = [1] if i >= len(A) or A[i] == ("lit", None) else [int(to_num(v)) for row in c.area(A[i], sh).rows for v in row]
    desc, val = [False] * kw, None
    for s in ks:
        if not s or abs(s) > kw + vw:
            raise FErr("#VALUE!")
        if abs(s) > kw:
            if len(ks) > 1:
                raise FErr("#VALUE!")
            val = (abs(s) - kw - 1, s < 0)
        else:
            desc[abs(s) - 1] = s < 0
    return desc, val


def _tree(keys, idx, depth, desc, val, score, inner_only):
    """필드(행 또는 열) → 줄 [(보이는 키, 행 번호들, 소계·합계인가)]. 단계마다 묶어 키로 정렬하고(desc), 값 정렬(val)이면 그 묶음의 집계값(score)으로 다시 -
    같은 값은 키 순서. 소계는 1 ~ |깊이|-1 단계, 합계는 맨 뒤(깊이 음수면 소계·합계가 묶음 앞). inner_only: 소계 없는 바깥 단계는 값으로 정렬하지 않는다(PIVOTBY 열, 엑셀과 같게)."""
    kw, d = len(keys[0]), abs(depth)
    if d > kw:
        raise FErr("#VALUE!")
    cols = [[[r[lv]] for r in keys] for lv in range(kw)]

    def rec(lv, ids, pre):
        gs = _sort_rows(_groups(cols[lv], ids), [(lambda g: g[0][0], desc[lv])])
        if val and (not inner_only or lv == kw - 1 or lv < d - 1):
            gs = _sort_rows(gs, [(lambda g: score(g[1], val[0]), val[1])])
        out = []
        for (k,), ks in gs:
            if lv == kw - 1:
                out.append((pre + [k], ks, False))
                continue
            sub = [(pre + [k] + [""] * (kw - lv - 1), ks, True)] if lv < d - 1 else []
            kids = rec(lv + 1, ks, pre + [k])
            out += sub + kids if depth < 0 else kids + sub
        return out
    out = rec(0, idx, [])
    if depth:
        tot = (["Total" if d == 1 else "Grand Total"] + [""] * (kw - 1), list(idx), True)
        out = [tot] + out if depth < 0 else out + [tot]
    return out


def _groupby(c, A, sh):
    """GROUPBY(행 필드, 값, 함수, [머리글], [합계 깊이 1 - 2 이상은 소계], [정렬 1 - 배열이면 단계별], [거르기])."""
    keys, vals = c.area(A[0], sh).rows, c.area(A[1], sh).rows
    fn = _agg_fn(c, A[2], sh)
    if len(keys) != len(vals):
        raise FErr("#VALUE!")
    has, show = _fields(c, A, 3, vals, sh)
    kw, vw = len(keys[0]), len(vals[0])
    kh, vh = _names(has, keys, kw, "Row Field"), _names(has, vals, vw, "Value")
    if has:
        keys, vals = keys[1:], vals[1:]
    depth = int(to_num(_opt(c, A, 4, sh, 1)))
    desc, val = _sorts(c, A, 5, sh, kw, vw)
    idx = _picked(c, A, 6, len(keys), sh)
    if not idx:
        raise FErr("#CALC!")
    v = lambda ks, j: _agg(c, fn, [vals[i][j] for i in ks], sh)  # noqa: E731
    out = [k + [v(ks, j) for j in range(vw)] for k, ks, _ in _tree(keys, idx, depth, desc, val, v, False)]
    return Rng(([kh + vh] if show else []) + out)


def _pivotby(c, A, sh):
    """PIVOTBY(행 필드, 열 필드, 값, 함수, [머리글], [행 합계 1], [행 정렬 1], [열 합계 1], [열 정렬 1], [거르기]) - 필드·값 모두 여러 열 가능.
    열 머리글은 열 필드 수만큼의 줄, 값이 여럿이면 열마다 값 수만큼 칸(이때 합계·소계 열은 빈 칸 - 엑셀과 같게)."""
    rk, ck, vals = c.area(A[0], sh).rows, c.area(A[1], sh).rows, c.area(A[2], sh).rows
    fn = _agg_fn(c, A[3], sh)
    if not (len(rk) == len(ck) == len(vals)):
        raise FErr("#VALUE!")
    has, show = _fields(c, A, 4, vals, sh)
    rw, cw, vw = len(rk[0]), len(ck[0]), len(vals[0])
    rh, ch, vh = _names(has, rk, rw, "Row Field"), _names(has, ck, cw, "Column Field"), _names(has, vals, vw, "Value")
    if has:
        rk, ck, vals = rk[1:], ck[1:], vals[1:]
    rd, cd = int(to_num(_opt(c, A, 5, sh, 1))), int(to_num(_opt(c, A, 7, sh, 1)))
    (rdesc, rval), (cdesc, cval) = _sorts(c, A, 6, sh, rw, vw), _sorts(c, A, 8, sh, cw, vw)
    idx = _picked(c, A, 9, len(rk), sh)
    if not idx:
        raise FErr("#CALC!")
    v = lambda ks, j: _agg(c, fn, [vals[i][j] for i in ks], sh)  # noqa: E731
    rows, cols = _tree(rk, idx, rd, rdesc, rval, v, False), _tree(ck, idx, cd, cdesc, cval, v, True)

    def cell(r, col, j):
        if col[2] and vw > 1:
            return ""
        s = set(col[1])
        both = [i for i in r[1] if i in s]
        return v(both, j) if both else ""
    out = [[""] * rw + [", ".join(to_str(x) for x in ch)] + [""] * (len(cols) * vw - 1)] if show else []
    out += [[""] * rw + [col[0][lv] for col in cols for _ in range(vw)] for lv in range(cw)]
    if show:
        out.append(rh + [vh[j] for _ in cols for j in range(vw)])
    out += [r[0] + [cell(r, col, j) for col in cols for j in range(vw)] for r in rows]
    return Rng(out)


FUNCS.update({"GROUPBY": _groupby, "PIVOTBY": _pivotby})


# ---------------------------------------------------------------- 수학 · 통계 · 글 · 날짜·시간 · 정보 함수(엑셀 규칙) - sheetcalc.js 와 같은 규칙
def _q15(x):
    """15자리로 맞춘 수 - 나눗셈 몫의 부동소수 오차(0.3/0.1 = 2.9999…)를 없앤 뒤 올림·내림한다(엑셀이 보는 값과 같게)."""
    return float(f"{x:.15g}") + 0.0


def _ceil_floor(up):
    """CEILING · FLOOR(수, 배수) - 배수 0: CEILING 0 · FLOOR #DIV/0! / 양수 값 · 음수 배수 #NUM! / 음수 값 · 양수 배수: CEILING 0 쪽 · FLOOR 0 에서 멀리 / 둘 다 음수: CEILING 0 에서 멀리 · FLOOR 0 쪽."""
    def f(c, A, sh):
        x, s = to_num(c.one(A, 0, sh)), to_num(_opt(c, A, 1, sh, 1))
        if s == 0:
            if up:
                return 0
            raise FErr("#DIV/0!")
        if x > 0 and s < 0:
            raise FErr("#NUM!")
        return _q15((math.ceil if up else math.floor)(_q15(x / s)) * s)
    return f


def _ceil_floor_math(up):
    """CEILING.MATH · FLOOR.MATH(수, [배수 1], [방식 0]) - 배수 부호는 보지 않는다 · 배수 0 은 0 · 음수 값은 방식 0 이면 CEILING 0 쪽 · FLOOR 0 에서 멀리, 0 이 아니면 반대."""
    def f(c, A, sh):
        x, s, mode = to_num(c.one(A, 0, sh)), abs(to_num(_opt(c, A, 1, sh, 1))), to_num(_opt(c, A, 2, sh, 0))
        if s == 0:
            return 0
        g = math.ceil if ((x < 0 and mode != 0) != up) else math.floor
        return _q15(g(_q15(x / s)) * s)
    return f


def _mround(c, A, sh):
    """0 에서 멀어지게 가장 가까운 배수 - 부호가 다르면 #NUM!."""
    x, m = to_num(c.one(A, 0, sh)), to_num(c.one(A, 1, sh))
    if x == 0 or m == 0:
        return 0
    if (x > 0) != (m > 0):
        raise FErr("#NUM!")
    return math.floor(x / m + 0.5 + 2e-15) * m  # 몫 반올림에 2e-15 덤(엑셀 실측 120건 - 0.15/0.1 은 올림 · 6.05/0.1 은 내림) · 곱은 깎지 않는다


def _sqrt(c, A, sh):
    x = to_num(c.one(A, 0, sh))
    if x < 0:
        raise FErr("#NUM!")
    return math.sqrt(x)


def _power(c, A, sh):
    x, y = to_num(c.one(A, 0, sh)), to_num(c.one(A, 1, sh))
    if x == 0 and y == 0:
        raise FErr("#NUM!")
    if x == 0 and y < 0:
        raise FErr("#DIV/0!")
    try:
        odd = x < 0 and not float(y).is_integer() and abs(_q15(1 / y)) % 2 == 1  # 음수의 홀수 제곱근(POWER(-8, 1/3) = -2, 엑셀 실측)
        r = -(float(-x) ** y) if odd else float(x) ** y
    except (OverflowError, ZeroDivisionError):
        raise FErr("#NUM!")
    if isinstance(r, complex) or math.isinf(r) or math.isnan(r):
        raise FErr("#NUM!")
    return r


def _kth(large):
    """LARGE · SMALL(범위, k) - k 는 올림(1.5 → 2) · 1 미만이거나 숫자 개수보다 크면 #NUM!."""
    def f(c, A, sh):
        lst = sorted(c.nums([A[0]], sh))
        k = math.ceil(_q15(to_num(c.one(A, 1, sh))))
        if k < 1 or k > len(lst):
            raise FErr("#NUM!")
        return lst[len(lst) - k] if large else lst[k - 1]
    return f


REF_NODES = ("ref", "range", "name", "sref", "spill")  # 참조 노드(칸 · 범위 · 이름 · 다른 탭 · 넘친 범위)
REF_FNS = ("INDIRECT", "OFFSET", "INDEX", "CHOOSE", "IF", "IFS", "SWITCH", "XLOOKUP", "LET")  # 참조를 돌려줄 수 있는 함수
REF_ARGS = {"RANK": (1,), "RANK.EQ": (1,), "RANK.AVG": (1,)}  # 함수 → 참조여야 하는 인수 번호(0부터) - Excel 은 여기에 배열 상수 · 계산 배열 · 값을 주면 수식을 받지 않는다(실측 b13s_12)


def not_ref(n):
    """참조가 아닌 인수 노드인가(배열 상수 {…} · 계산 · 값) - sheetcalc.js notRef 와 같다."""
    return isinstance(n, tuple) and bool(n) and not (n[0] in REF_NODES or (n[0] == "fn" and len(n) > 1 and n[1] in REF_FNS))


def _ref_only(A, i):
    """참조여야 하는 인수에 참조가 아닌 것을 주면 #VALUE!(Excel 은 그런 수식을 받지 않는다 - 내보내기는 excel_rejects 로 수식을 빼고 값만)."""
    if len(A) > i and not_ref(A[i]):
        raise FErr("#VALUE!")


def excel_rejects(f):
    """Excel 이 입력부터 받지 않는 수식이면 까닭(글) | None - 지금은 REF_ARGS 의 참조 인수에 참조가 아닌 것(_ref_only 와 같은 판정). 읽지 못하는 수식은 None."""
    if not isinstance(f, str) or not f.startswith("="):
        return None
    up = f.upper()
    if not any(k in up for k in REF_ARGS):
        return None  # 거부 대상 함수 이름이 글에 없으면 구문을 나눌 것도 없다(함수 노드 이름은 글을 대문자로 바꾼 것 - 내보내기에서 칸마다 parse 하던 시간)
    try:
        tree = parse(f[1:])
    except Exception:  # noqa: BLE001
        return None
    stack = [tree]
    while stack:
        n = stack.pop()
        if isinstance(n, tuple) and n:
            if n[0] == "fn" and len(n) > 2 and n[1] in REF_ARGS:
                for i in REF_ARGS[n[1]]:
                    if len(n[2]) > i and not_ref(n[2][i]):
                        return f"{n[1]} 의 {i + 1}번째 인수는 범위(참조)여야 한다"
            stack.extend(x for x in n if isinstance(x, (tuple, list)))
        elif isinstance(n, list):
            stack.extend(n)
    return None


def _rank_eq(c, A, sh):
    """RANK.EQ(수, 범위, [0 내림차순 · 그 밖 오름차순]) - 같은 값은 같은 순위, 범위에 없으면 #N/A."""
    _ref_only(A, 1)
    x, lst, asc = to_num(c.one(A, 0, sh)), c.nums([A[1]], sh), to_num(_opt(c, A, 2, sh, 0)) != 0
    if x not in lst:
        raise FErr("#N/A")
    return 1 + sum(1 for v in lst if (v < x if asc else v > x))


def _stdev_s(c, A, sh):
    """STDEV.S - 표본 표준 편차(n-1). 범위 안 글·논리값은 건너뛰고 직접 쓴 값은 숫자로(SUM 과 같은 nums) · 2개 미만 #DIV/0!."""
    lst = c.nums(A, sh)
    if len(lst) < 2:
        raise FErr("#DIV/0!")
    m = 0.0
    for x in lst:  # sum() 은 보정 합이라 화면(JS)과 끝자리가 다를 수 있다 - 같은 순서로 더한다
        m += x
    m /= len(lst)
    s = 0.0
    for x in lst:
        s += (x - m) * (x - m)
    return math.sqrt(s / (len(lst) - 1))


def _rept(c, A, sh):
    s, n = to_str(c.one(A, 0, sh)), int(to_num(c.one(A, 1, sh)))
    if n < 0 or len(s) * n > 32767:
        raise FErr("#VALUE!")
    return s * n


def _proper(s):
    """글자 아닌 것(숫자·기호·공백) 뒤의 첫 글자는 대문자, 나머지 글자는 소문자."""
    out, prev = [], False
    for ch in s:
        is_l = ch.isalpha()
        out.append((ch.lower() if prev else ch.upper()) if is_l else ch)
        prev = is_l
    return "".join(out)


def _replace(c, A, sh):
    s, st, n, new = to_str(c.one(A, 0, sh)), int(to_num(c.one(A, 1, sh))), int(to_num(c.one(A, 2, sh))), to_str(c.one(A, 3, sh))
    if st < 1 or n < 0:
        raise FErr("#VALUE!")
    return s[:st - 1] + new + s[st - 1 + n:]


def _text_cut(after):
    """TEXTBEFORE · TEXTAFTER(글, 구분자(배열이면 아무거나), [몇 번째 1 · 음수 = 뒤에서], [1 = 대소문자 무시], [1 = 글 끝(음수면 처음)도 구분자], [없을 때 #N/A]).
    몇 번째 0 이거나 글 길이보다 크면 #VALUE! · 빈 구분자는 글자 사이마다(앞에서 찾으면 처음 자리부터)."""
    def f(c, A, sh):
        if len(A) < 2:
            raise FErr("#VALUE!")
        text, dv = to_str(c.one(A, 0, sh)), c.ev(A[1], sh)
        keys0 = [to_str(v) for v in (dv.vals if isinstance(dv, Rng) else [dv])]
        n, ci, end = int(to_num(_opt(c, A, 2, sh, 1))), to_num(_opt(c, A, 3, sh, 0)), to_num(_opt(c, A, 4, sh, 0)) != 0
        if n == 0 or abs(n) > len(text) or ci not in (0, 1):
            raise FErr("#VALUE!")
        hay = text.lower() if ci else text
        keys = [k.lower() if ci else k for k in keys0]
        back = n < 0

        def find(frm):  # frm 부터 다음(뒤로면 frm 앞에서 끝나는 이전) 구분자 (시작, 끝) - 같은 자리면 긴 것
            best = None
            for k in keys:
                if back:
                    i = hay.rfind(k, 0, frm)
                else:
                    i = hay.find(k, frm)
                if i < 0:
                    continue
                e = i + len(k)
                if best is None or ((e > best[1] or (e == best[1] and i < best[0])) if back else (i < best[0] or (i == best[0] and e > best[1]))):
                    best = (i, e)
            return best
        frm, hit = (len(hay) if back else 0), None
        for k in range(abs(n)):
            hit = (None if frm < 0 else find(frm)) if back else (None if frm > len(hay) else find(frm))
            if hit is None:
                if end and k == abs(n) - 1:
                    hit = (0, 0) if back else (len(hay), len(hay))
                break
            frm = (hit[0] if hit[1] > hit[0] else hit[0] - 1) if back else (hit[1] if hit[1] > hit[0] else hit[1] + 1)
        if hit is None:
            if len(A) > 5 and A[5] != ("lit", None):
                return c.ev(A[5], sh)
            raise FErr("#N/A")
        return text[hit[1]:] if after else text[:hit[0]]
    return f


def _time(c, A, sh):
    """하루 안의 소수(24시 넘으면 나머지) - 각 인수는 정수로 자르고 32767 넘으면 · 합이 음수면 #NUM!."""
    h, m, s = (int(to_num(c.one(A, i, sh))) for i in range(3))
    if max(abs(h), abs(m), abs(s)) > 32767:
        raise FErr("#NUM!")
    t = h * 3600 + m * 60 + s
    if t < 0:
        raise FErr("#NUM!")
    return (t % 86400) / 86400


def _hms(part):
    """HOUR · MINUTE · SECOND - 일련값의 소수부를 가장 가까운 초로(24:00:00 은 0) · 음수 #NUM!."""
    def f(c, A, sh):
        x = to_num(c.one(A, 0, sh))
        if x < 0:
            raise FErr("#NUM!")
        s = math.ceil((x - math.floor(x)) * 86400 - 0.5) % 86400  # 0.5초는 내림(엑셀 실측 SECOND(0.5+0.5/86400) = 0)
        return s // 3600 if part == 0 else (s // 60) % 60 if part == 1 else s % 60
    return f


def _days(c, A, sh):
    e, s = to_num(c.one(A, 0, sh)), to_num(c.one(A, 1, sh))
    if e < 0 or s < 0:
        raise FErr("#NUM!")
    return math.floor(e) - math.floor(s)


WEEKSTART = {1: 0, 17: 0, 2: 1, 11: 1, 12: 2, 13: 3, 14: 4, 15: 5, 16: 6}  # WEEKNUM 의 주 시작 요일(0 = 일) - 21 = ISO 는 따로


def _jan1(d):
    return serial(dt.date(date_of(d).year, 1, 1))


def _weeknum(c, A, sh):
    x, t = to_num(c.one(A, 0, sh)), int(to_num(_opt(c, A, 1, sh, 1)))
    if x < 0:
        raise FErr("#NUM!")
    d = math.floor(x)
    dow = date_of(d).isoweekday() % 7  # 0 = 일
    if t == 21:  # ISO - 그 주 목요일이 든 해의 몇째 주
        th = d + 3 - (dow + 6) % 7
        return (th - _jan1(th)) // 7 + 1
    st = WEEKSTART.get(t)
    if st is None:
        raise FErr("#NUM!")
    j = _jan1(d)
    return (d - j + (date_of(j).isoweekday() % 7 - st + 7) % 7) // 7 + 1


def _dt_arg(v):
    """DATEVALUE · TIMEVALUE 의 인수 - 날짜·시각 글만(숫자 · 숫자 글은 #VALUE!)."""
    n = date_time_text(v.strip()) if isinstance(v, str) else None
    if n is None:
        raise FErr("#VALUE!")
    return n


def _na(c, A, sh):
    raise FErr("#N/A")


def _n(c, A, sh):
    v = c.one(A, 0, sh)
    if isinstance(v, bool):
        return 1 if v else 0
    return v if isinstance(v, (int, float)) else 0


def _xor(c, A, sh):
    """참이 홀수 개 - 범위 안 글·빈 칸은 건너뛰고, 논리값이 하나도 없으면 #VALUE!."""
    n = seen = 0
    for a in A:
        r = c.refish(a, sh)
        v = c.ev(r, sh)
        in_ref = isinstance(v, Rng) or r[0] == "ref"
        for x in (v.vals if isinstance(v, Rng) else [v]):
            if isinstance(x, FErr):
                raise x
            if x is None or (isinstance(x, str) and in_ref):
                continue
            seen += 1
            if to_bool(x):
                n += 1
    if not seen:
        raise FErr("#VALUE!")
    return n % 2 == 1


FUNCS.update({
    "TRUNC": lambda c, A, sh: round_x(to_num(c.one(A, 0, sh)), int(to_num(c.one(A, 1, sh, 0))), "down"),
    "CEILING": _ceil_floor(True), "FLOOR": _ceil_floor(False), "CEILING.MATH": _ceil_floor_math(True), "FLOOR.MATH": _ceil_floor_math(False),
    "MROUND": _mround, "SQRT": _sqrt, "POWER": _power,
    "LARGE": _kth(True), "SMALL": _kth(False), "RANK.EQ": _rank_eq, "RANK": _rank_eq,
    "MAXIFS": _ifagg("MAXIFS"), "MINIFS": _ifagg("MINIFS"), "STDEV.S": _stdev_s, "STDEV": _stdev_s,
    "REPT": _rept, "PROPER": _text1(_proper), "REPLACE": _replace,
    "EXACT": lambda c, A, sh: to_str(c.one(A, 0, sh)) == to_str(c.one(A, 1, sh)),
    "TEXTBEFORE": _text_cut(False), "TEXTAFTER": _text_cut(True),
    "TIME": _time, "HOUR": _hms(0), "MINUTE": _hms(1), "SECOND": _hms(2), "DAYS": _days, "WEEKNUM": _weeknum,
    "ISERR": _is(lambda v: isinstance(v, FErr) and v.code != "#N/A"), "ISLOGICAL": _is(lambda v: isinstance(v, bool)),
    "NA": _na, "N": _n, "XOR": _xor,
    "DATEVALUE": lambda c, A, sh: math.floor(_dt_arg(c.one(A, 0, sh))), "TIMEVALUE": lambda c, A, sh: (lambda n: n - math.floor(n))(_dt_arg(c.one(A, 0, sh))),
})
SCALAR |= {"TRUNC", "CEILING", "FLOOR", "CEILING.MATH", "FLOOR.MATH", "MROUND", "SQRT", "POWER", "REPT", "PROPER", "REPLACE", "EXACT", "TIME", "HOUR", "MINUTE", "SECOND",
           "DAYS", "WEEKNUM", "ISERR", "ISLOGICAL"}


# ---------------------------------------------------------------- 2순위 함수 - 수학 · 통계 · 재무 · 날짜 · 글 · 정보(엑셀 규칙, sheetcalc.js 와 같은 규칙)
def _isnum(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def _nf(f):
    """나눗셈 0 · 오버플로 · 정의역 밖 · 결과가 무한·NaN 이면 #NUM!(sheetcalc.js nf 와 같다)."""
    def g(c, A, sh):
        try:
            r = f(c, A, sh)
        except (ZeroDivisionError, OverflowError, ValueError, TypeError):  # TypeError - 음수의 소수 제곱이 복소수가 된 뒤
            raise FErr("#NUM!")
        if isinstance(r, complex) or (isinstance(r, float) and (math.isinf(r) or math.isnan(r))):
            raise FErr("#NUM!")
        return r
    return g


def _x0(c, A, sh, i):
    return to_num(c.one(A, i, sh))


def _nn(c, A, sh, i):
    """정수 인수(소수는 버림) - 음수면 #NUM!."""
    v = math.trunc(to_num(c.one(A, i, sh)))
    if v < 0:
        raise FErr("#NUM!")
    return v


def _trig(f):
    """삼각 함수 인수 - 2^27 이상이면 #NUM!(엑셀)."""
    def g(c, A, sh):
        x = _x0(c, A, sh, 0)
        if abs(x) >= 134217728:
            raise FErr("#NUM!")
        return f(x)
    return _nf(g)


def _parity(odd):
    """ISODD · ISEVEN - 직접 준 논리값은 #VALUE!."""
    def f(c, A, sh):
        v = c.one(A, 0, sh)
        if isinstance(v, bool):
            raise FErr("#VALUE!")
        return abs(math.trunc(to_num(v))) % 2 == (1 if odd else 0)
    return f


def _ints(c, A, sh):
    """GCD · LCM 의 수 - 범위도, 소수는 버림, 음수 #NUM!."""
    out = []
    for x in c.nums(A, sh):
        v = math.trunc(x)
        if v < 0 or v >= 9007199254740992:
            raise FErr("#NUM!")
        out.append(v)
    return out


def _lcm(c, A, sh):
    lst = _ints(c, A, sh)
    if 0 in lst:
        return 0
    r = 1
    for b in lst:
        r = r // math.gcd(r, b) * b
    return float(r) if r >= 9007199254740992 else r


def _fact(c, A, sh):
    n = _nn(c, A, sh, 0)
    if n > 170:
        raise FErr("#NUM!")
    r = 1.0
    for i in range(2, n + 1):
        r *= i
    return r


def _combin(c, A, sh):
    n, k = _nn(c, A, sh, 0), _nn(c, A, sh, 1)
    if k > n:
        raise FErr("#NUM!")
    r = 1.0
    for i in range(1, k + 1):
        r = (r * (n - k + i)) / i
    return math.floor(r + 0.5)


def _permut(c, A, sh):
    n, k = _nn(c, A, sh, 0), _nn(c, A, sh, 1)
    if k > n:
        raise FErr("#NUM!")
    r = 1.0
    for i in range(k):
        r *= n - i
    return r


def _log(c, A, sh):
    x, b = _x0(c, A, sh, 0), to_num(_opt(c, A, 1, sh, 10))
    if x <= 0 or b <= 0:
        raise FErr("#NUM!")
    if b == 1:
        raise FErr("#DIV/0!")
    return math.log10(x) if b == 10 else math.log(x) / math.log(b)


def _pos_log(f):
    def g(c, A, sh):
        x = _x0(c, A, sh, 0)
        if x <= 0:
            raise FErr("#NUM!")
        return f(x)
    return _nf(g)


def _arc(f):
    def g(c, A, sh):
        x = _x0(c, A, sh, 0)
        if abs(x) > 1:
            raise FErr("#NUM!")
        return f(x)
    return _nf(g)


def _quotient(c, A, sh):
    a, b = _x0(c, A, sh, 0), _x0(c, A, sh, 1)
    if b == 0:
        raise FErr("#DIV/0!")
    return math.trunc(a / b)


def _atan2(c, A, sh):
    x, y = _x0(c, A, sh, 0), _x0(c, A, sh, 1)
    if x == 0 and y == 0:
        raise FErr("#DIV/0!")
    return math.atan2(y, x)


def _odd_even(odd):
    def f(c, A, sh):
        x = _x0(c, A, sh, 0)
        a = math.ceil(_q15(abs(x)))
        if (a % 2 == 0) if odd else (a % 2 == 1):
            a += 1
        return -a if x < 0 else a
    return f


def _nums_a(c, A, sh):
    """AVERAGEA · MAXA · MINA - 범위 안 글은 0 · 논리값 1/0 · 빈 칸은 건너뜀, 직접 쓴 값은 숫자로."""
    out = []
    for a0 in A:
        a = c.refish(a0, sh)
        is_ref = a[0] in ("ref", "range", "arr")
        v = c.ev(a, sh)
        for x in (v.vals if isinstance(v, Rng) else [v]):
            if isinstance(x, FErr):
                raise x
            if x is None:
                continue
            out.append((x if _isnum(x) else 1 if x is True else 0) if is_ref else to_num(x))
    return out


def _devs(lst):
    """평균과 편차 제곱합 - 같은 순서로 더한다(JS 와 끝자리까지 같게)."""
    m = 0.0
    for x in lst:
        m += x
    m /= len(lst)
    s = 0.0
    for x in lst:
        s += (x - m) * (x - m)
    return m, s


def _var(pop, sd):
    def f(c, A, sh):
        lst = c.nums(A, sh)
        if len(lst) < (1 if pop else 2):
            raise FErr("#DIV/0!")
        v = _devs(lst)[1] / (len(lst) - (0 if pop else 1))
        return math.sqrt(v) if sd else v
    return f


def _pctl(lst, k, exc):
    """PERCENTILE · QUARTILE - INC 는 (n-1)k, EXC 는 (n+1)k-1 자리를 앞뒤 값으로 나눠 잡는다."""
    n = len(lst)
    if not n:
        raise FErr("#NUM!")
    if exc:
        if k <= 0 or k >= 1:
            raise FErr("#NUM!")
        rk = _q15(k * (n + 1))
        if rk < 1 or rk > n:
            raise FErr("#NUM!")
        h = rk - 1
    else:
        if k < 0 or k > 1:
            raise FErr("#NUM!")
        h = k * (n - 1)
    lo = math.floor(h)
    f = h - lo
    return lst[lo] + f * (lst[lo + 1] - lst[lo]) if lo + 1 < n else lst[lo]


def _pctl_f(exc, quart):
    def f(c, A, sh):
        lst = sorted(c.nums([A[0]], sh))
        k = _x0(c, A, sh, 1)
        if quart:
            k = math.trunc(k)
            if (k < 1 or k > 3) if exc else (k < 0 or k > 4):
                raise FErr("#NUM!")
            k /= 4
        return _pctl(lst, k, exc)
    return _nf(f)


def _pairs(c, ya, xa, sh):
    """두 범위의 짝(둘 다 숫자인 자리만) - 길이가 다르면 #N/A · 오류는 그대로 → (평균x, 평균y, Sxx, Syy, Sxy)."""
    y, x = c.area(ya, sh).vals, c.area(xa, sh).vals
    if len(y) != len(x):
        raise FErr("#N/A")
    P = []
    for a, b in zip(x, y):
        if isinstance(b, FErr):
            raise b
        if isinstance(a, FErr):
            raise a
        if _isnum(a) and _isnum(b):
            P.append((a, b))
    if not P:
        raise FErr("#DIV/0!")
    mx = my = 0.0
    for a, b in P:
        mx += a
        my += b
    mx /= len(P)
    my /= len(P)
    sxx = syy = sxy = 0.0
    for a, b in P:
        sxx += (a - mx) * (a - mx)
        syy += (b - my) * (b - my)
        sxy += (a - mx) * (b - my)
    return mx, my, sxx, syy, sxy


def _slope_of(p):
    if p[2] == 0:
        raise FErr("#DIV/0!")
    return p[4] / p[2]


def _correl_of(p):
    if p[2] == 0 or p[3] == 0:
        raise FErr("#DIV/0!")
    return p[4] / math.sqrt(p[2] * p[3])


def _forecast(c, A, sh):
    x = _x0(c, A, sh, 0)
    p = _pairs(c, A[1], A[2], sh)
    b = _slope_of(p)
    return p[1] - b * p[0] + b * x


def _rsq(c, A, sh):
    r = _correl_of(_pairs(c, A[0], A[1], sh))
    return r * r


def _intercept(c, A, sh):
    p = _pairs(c, A[0], A[1], sh)
    return p[1] - _slope_of(p) * p[0]


def _rank_avg(c, A, sh):
    _ref_only(A, 1)
    x, lst, asc = _x0(c, A, sh, 0), c.nums([A[1]], sh), to_num(_opt(c, A, 2, sh, 0)) != 0
    e = sum(1 for v in lst if v == x)
    if not e:
        raise FErr("#N/A")
    return 1 + sum(1 for v in lst if (v < x if asc else v > x)) + (e - 1) / 2


def _pct_rank(c, A, sh):
    """PERCENTRANK.INC(범위, 값, [자릿수 3]) - 사이 값은 앞뒤로 나눠 잡고, 결과는 자릿수에서 잘라낸다."""
    lst, x, sig = sorted(c.nums([A[0]], sh)), _x0(c, A, sh, 1), math.trunc(to_num(_opt(c, A, 2, sh, 3)))
    n = len(lst)
    if not n or sig < 1:
        raise FErr("#NUM!")
    if x < lst[0] or x > lst[-1]:
        raise FErr("#N/A")
    lo = 0
    while lo < n and lst[lo] < x:
        lo += 1
    r = (1 if n == 1 else lo / (n - 1)) if lst[lo] == x else (lo - 1 + (x - lst[lo - 1]) / (lst[lo] - lst[lo - 1])) / (n - 1)
    p = 10 ** sig
    return math.floor(_q15(r * p)) / p


def _mode(c, A, sh):
    lst = c.nums(A, sh)
    cnt = {}
    for x in lst:
        cnt[x] = cnt.get(x, 0) + 1
    best, bn = None, 1
    for x in lst:
        if cnt[x] > bn:
            bn, best = cnt[x], x
    if best is None:
        raise FErr("#N/A")
    return best


def _averagea(c, A, sh):
    lst = _nums_a(c, A, sh)
    if not lst:
        raise FErr("#DIV/0!")
    s = 0
    for x in lst:  # sum() 은 보정 합이라 JS 와 끝자리가 다를 수 있다
        s += x
    return s / len(lst)


def _geomean(c, A, sh):
    lst = c.nums(A, sh)
    if not lst or any(x <= 0 for x in lst):
        raise FErr("#NUM!")
    s = 0.0
    for x in lst:
        s += math.log(x)
    return math.exp(s / len(lst))


def _harmean(c, A, sh):
    lst = c.nums(A, sh)
    if not lst or any(x <= 0 for x in lst):
        raise FErr("#NUM!")
    s = 0.0
    for x in lst:
        s += 1 / x
    return len(lst) / s


def _avedev(c, A, sh):
    lst = c.nums(A, sh)
    if not lst:
        raise FErr("#NUM!")
    m = _devs(lst)[0]
    s = 0.0
    for x in lst:
        s += abs(x - m)
    return s / len(lst)


def _devsq(c, A, sh):
    lst = c.nums(A, sh)
    if not lst:
        raise FErr("#NUM!")
    return _devs(lst)[1]


def _sumsq(c, A, sh):
    s = 0
    for x in c.nums(A, sh):
        s += x * x
    return s


# 재무 - 종류(type) 0 = 기간 끝 · 그 밖 = 기간 처음
def _typ(c, A, sh, i):
    return 1 if to_num(_opt(c, A, i, sh, 0)) != 0 else 0


def _fo(c, A, sh, i):
    return to_num(_opt(c, A, i, sh, 0))


def _fv_of(r, n, pmt, pv, t):
    if r == 0:
        return -(pv + pmt * n)
    g = (1 + r) ** n
    return -(pv * g + pmt * (1 + r * t) * (g - 1) / r)


def _pmt_of(r, n, pv, fv, t):
    if n == 0 or r == -1:
        raise FErr("#NUM!")
    if r == 0:
        return -(pv + fv) / n
    g = (1 + r) ** n
    return -(r * (fv + pv * g)) / ((1 + r * t) * (g - 1))


def _ipmt_of(r, per, n, pv, fv, t):
    pmt = _pmt_of(r, n, pv, fv, t)
    ip = (0 if t else -pv) if per == 1 else (_fv_of(r, per - 2, pmt, pv, 1) - pmt) if t else _fv_of(r, per - 1, pmt, pv, 0)
    return ip * r


def _newton(f, g):
    """뉴턴법 20회 · 고친 폭 1e-7 아래면 끝, 아니면 #NUM!(엑셀 RATE · IRR)."""
    r = g
    for _ in range(20):
        y, d = f(r)
        r2 = r - y / d
        if math.isinf(r2) or math.isnan(r2):
            raise FErr("#NUM!")
        if abs(r2 - r) < 1e-7:
            return r2
        r = r2
    raise FErr("#NUM!")


def _pv(c, A, sh):
    r, n, pmt, fv, t = _x0(c, A, sh, 0), _x0(c, A, sh, 1), _x0(c, A, sh, 2), _fo(c, A, sh, 3), _typ(c, A, sh, 4)
    if r == 0:
        return -(fv + pmt * n)
    g = (1 + r) ** n
    return -(fv + (pmt * (1 + r * t) * (g - 1)) / r) / g


def _nper(c, A, sh):
    r, pmt, pv, fv, t = _x0(c, A, sh, 0), _x0(c, A, sh, 1), _x0(c, A, sh, 2), _fo(c, A, sh, 3), _typ(c, A, sh, 4)
    if r == 0:
        if pmt == 0:
            raise FErr("#DIV/0!")
        return -(pv + fv) / pmt
    z = (pmt * (1 + r * t)) / r
    a = (-fv + z) / (pv + z)
    if not a > 0:
        raise FErr("#NUM!")
    return math.log(a) / math.log(1 + r)


def _rate(c, A, sh):
    n, pmt, pv, fv, t, g = _x0(c, A, sh, 0), _x0(c, A, sh, 1), _x0(c, A, sh, 2), _fo(c, A, sh, 3), _typ(c, A, sh, 4), to_num(_opt(c, A, 5, sh, 0.1))
    if n <= 0:
        raise FErr("#NUM!")

    def f(r):
        if abs(r) < 1e-10:
            return pv + pmt * n + fv, pv * n + pmt * ((n * (n - 1)) / 2 + t * n)
        g1, g0 = (1 + r) ** n, (1 + r) ** (n - 1)
        return (pv * g1 + (pmt * (1 + r * t) * (g1 - 1)) / r + fv,
                pv * n * g0 + pmt * ((t * (g1 - 1)) / r + ((1 + r * t) * (n * g0 * r - (g1 - 1))) / (r * r)))
    return _newton(f, g)


def _ipmt(prin):
    def f(c, A, sh):
        r, per, n, pv, fv, t = _x0(c, A, sh, 0), _x0(c, A, sh, 1), _x0(c, A, sh, 2), _x0(c, A, sh, 3), _fo(c, A, sh, 4), _typ(c, A, sh, 5)
        if per < 1 or per > n:
            raise FErr("#NUM!")
        ip = _ipmt_of(r, per, n, pv, fv, t)
        return _pmt_of(r, n, pv, fv, t) - ip if prin else ip
    return _nf(f)


def _npv(c, A, sh):
    r = _x0(c, A, sh, 0)
    if r == -1:
        raise FErr("#DIV/0!")
    s = 0.0
    for i, v in enumerate(c.nums(A[1:], sh)):
        s += v / (1 + r) ** (i + 1)
    return s


def _irr(c, A, sh):
    v, g = c.nums([A[0]], sh), to_num(_opt(c, A, 1, sh, 0.1))
    if not any(x > 0 for x in v) or not any(x < 0 for x in v):
        raise FErr("#NUM!")

    def f(r):
        y = d = 0.0
        for j, x in enumerate(v):
            p = (1 + r) ** j
            y += x / p
            d -= (j * x) / (p * (1 + r))
        return y, d
    return _newton(f, g)


def _sln(c, A, sh):
    life = _x0(c, A, sh, 2)
    if life == 0:
        raise FErr("#DIV/0!")
    return (_x0(c, A, sh, 0) - _x0(c, A, sh, 1)) / life


def _db(c, A, sh):
    cost, salv, life, per, mon = _x0(c, A, sh, 0), _x0(c, A, sh, 1), _x0(c, A, sh, 2), math.trunc(_x0(c, A, sh, 3)), math.trunc(to_num(_opt(c, A, 4, sh, 12)))
    if cost < 0 or salv < 0 or life <= 0 or per <= 0 or mon < 1 or mon > 12 or per > life + (1 if mon < 12 else 0):
        raise FErr("#NUM!")
    if cost == 0:
        return 0
    rate = round_x(1 - (salv / cost) ** (1 / life), 3)
    total = (cost * rate * mon) / 12
    if per == 1:
        return total
    for p in range(2, per + 1):
        dep = ((cost - total) * rate * (12 - mon)) / 12 if p > life else (cost - total) * rate
        if p == per:
            return dep
        total += dep
    return 0


def _ddb(c, A, sh):
    cost, salv, life, per, fac = _x0(c, A, sh, 0), _x0(c, A, sh, 1), _x0(c, A, sh, 2), _x0(c, A, sh, 3), to_num(_opt(c, A, 4, sh, 2))
    if cost < 0 or salv < 0 or life <= 0 or per <= 0 or per > life or fac <= 0:
        raise FErr("#NUM!")
    rate = fac / life
    if rate >= 1:
        rate, old = 1, (cost if per == 1 else 0)
    else:
        old = cost * (1 - rate) ** (per - 1)
    nw = cost * (1 - rate) ** per
    d = old - salv if nw < salv else old - nw
    return 0 if d < 0 else d


def _cum(prin):
    def f(c, A, sh):
        r, n, pv, s, e, t = _x0(c, A, sh, 0), _x0(c, A, sh, 1), _x0(c, A, sh, 2), math.trunc(_x0(c, A, sh, 3)), math.trunc(_x0(c, A, sh, 4)), _x0(c, A, sh, 5)
        if r <= 0 or n <= 0 or pv <= 0 or s < 1 or e < s or e > n or t not in (0, 1):
            raise FErr("#NUM!")
        pmt = _pmt_of(r, n, pv, 0, t)
        tot = 0.0
        for p in range(s, e + 1):
            ip = _ipmt_of(r, p, n, pv, 0, t)
            tot += pmt - ip if prin else ip
        return tot
    return _nf(f)


def _effect(c, A, sh):
    r, p = _x0(c, A, sh, 0), math.trunc(_x0(c, A, sh, 1))
    if r <= 0 or p < 1:
        raise FErr("#NUM!")
    return (1 + r / p) ** p - 1


def _nominal(c, A, sh):
    r, p = _x0(c, A, sh, 0), math.trunc(_x0(c, A, sh, 1))
    if r <= 0 or p < 1:
        raise FErr("#NUM!")
    return ((r + 1) ** (1 / p) - 1) * p


def _weekend_mask(c, A, i, sh, all_):
    """주말 요일(0 = 일) - 1~7 두 요일 · 11~17 한 요일 · "0000011"(월~일, 1 = 주말). all_ = "1111111" 을 받을지(NETWORKDAYS.INTL)."""
    w = _opt(c, A, i, sh, 1)
    if isinstance(w, str):
        if not re.fullmatch(r"[01]{7}", w) or (w == "1111111" and not all_):
            raise FErr("#VALUE!")
        return [x == "1" for x in (w[6], w[0], w[1], w[2], w[3], w[4], w[5])]
    k, m = math.trunc(to_num(w)), [False] * 7
    if 1 <= k <= 7:
        m[(k + 5) % 7] = m[(k + 6) % 7] = True
    elif 11 <= k <= 17:
        m[k - 11] = True
    else:
        raise FErr("#NUM!")
    return m


def _work_m(d, m):
    return not m[date_of(d).isoweekday() % 7]


def _networkdays_intl(c, A, sh):
    a, b, sign = math.trunc(_x0(c, A, sh, 0)), math.trunc(_x0(c, A, sh, 1)), 1
    m, hol = _weekend_mask(c, A, 2, sh, True), _holidays(c, A, 3, sh)
    if a > b:
        a, b, sign = b, a, -1
    return sign * sum(1 for d in range(a, b + 1) if _work_m(d, m) and d not in hol)


def _workday_intl(c, A, sh):
    d, n = math.trunc(_x0(c, A, sh, 0)), math.trunc(_x0(c, A, sh, 1))
    m, hol, step = _weekend_mask(c, A, 2, sh, False), _holidays(c, A, 3, sh), 1 if n >= 0 else -1
    while n:
        d += step
        if _work_m(d, m) and d not in hol:
            n -= step
    return d


def _leap(y):
    return (y % 4 == 0 and y % 100 != 0) or y % 400 == 0


def _mdays(y, m):
    return (_ymd(y + (m == 12), m % 12 + 1, 1) - dt.timedelta(days=1)).day


def _year_frac(s, e, basis):
    """YEARFRAC(시작, 끝, [0 미국 30/360 · 1 실제/실제 · 2 실제/360 · 3 실제/365 · 4 유럽 30/360])."""
    if s > e:
        s, e = e, s
    a, b = date_of(s), date_of(e)
    y1, m1, d1, y2, m2, d2 = a.year, a.month, a.day, b.year, b.month, b.day
    days = math.floor(e) - math.floor(s)
    if basis == 0:
        lf1, lf2 = m1 == 2 and d1 == _mdays(y1, 2), m2 == 2 and d2 == _mdays(y2, 2)
        if d1 == 31 and d2 == 31:
            d1 = d2 = 30
        elif d1 == 31:
            d1 = 30
        elif d1 == 30 and d2 == 31:
            d2 = 30
        elif lf1 and lf2:
            d1 = d2 = 30
        elif lf1:
            d1 = 30
        return (d2 + m2 * 30 + y2 * 360 - (d1 + m1 * 30 + y1 * 360)) / 360
    if basis == 4:
        return (min(d2, 30) + m2 * 30 + y2 * 360 - (min(d1, 30) + m1 * 30 + y1 * 360)) / 360
    if basis == 2:
        return days / 360
    if basis == 3:
        return days / 365
    if y1 == y2 or (y1 + 1 == y2 and (m1 > m2 or (m1 == m2 and d1 >= d2))):
        def mar(y):
            return serial(dt.date(y, 3, 1))
        fs, fe = math.floor(s), math.floor(e)
        f29 = (_leap(y1) and fs < mar(y1) and fe >= mar(y1)) or (_leap(y2) and fe >= mar(y2) and fs < mar(y2))
        return days / (366 if (y1 == y2 and _leap(y1)) or f29 or (m2 == 2 and d2 == 29) else 365)
    tot = serial(dt.date(y2 + 1, 1, 1)) - serial(dt.date(y1, 1, 1))
    return days / (tot / (y2 - y1 + 1))


def _yearfrac(c, A, sh):
    s, e, b = _x0(c, A, sh, 0), _x0(c, A, sh, 1), math.trunc(to_num(_opt(c, A, 2, sh, 0)))
    if b < 0 or b > 4 or s < 0 or e < 0:
        raise FErr("#NUM!")
    return _year_frac(s, e, b)


def _days360(c, A, sh):
    a, b, eu = date_of(c.one(A, 0, sh)), date_of(c.one(A, 1, sh)), to_bool(_opt(c, A, 2, sh, False))
    d1, d2 = a.day, b.day
    if d1 == 31:
        d1 = 30
    elif not eu and a.month == 2 and d1 == _mdays(a.year, 2):
        d1 = 30
    if d2 == 31 and (eu or d1 == 30):
        d2 = 30
    return d2 + b.month * 30 + b.year * 360 - d1 - a.month * 30 - a.year * 360


def _char(c, A, sh):
    n = math.trunc(_x0(c, A, sh, 0))
    if n < 1 or n > 255:
        raise FErr("#VALUE!")
    return chr(n)


def _code(c, A, sh):
    """코드 페이지 949(한국어 엑셀) - 128 이상 글자는 cp949 두 바이트 값, 못 바꾸면 유니코드."""
    s = to_str(c.one(A, 0, sh))
    if not s:
        raise FErr("#VALUE!")
    u = ord(s[0])
    if u < 128:
        return u
    try:
        b = s[0].encode("cp949")
    except UnicodeEncodeError:
        return u
    return int.from_bytes(b, "big") if len(b) == 2 else u


def _unichar(c, A, sh):
    n = math.trunc(_x0(c, A, sh, 0))
    if n < 1 or n > 0x10FFFF or 0xD800 <= n <= 0xDFFF:
        raise FErr("#VALUE!")
    return chr(n)


def _unicode(c, A, sh):
    s = to_str(c.one(A, 0, sh))
    if not s:
        raise FErr("#VALUE!")
    return ord(s[0])


def _fixed_text(x, d, comma):
    """FIXED · DOLLAR - d 자리(음수면 10의 배수)로 반올림 · 쉼표 → (음수인가, 글)."""
    if d > 127:
        raise FErr("#VALUE!")
    v = round_x(x, d)
    s = f"{abs(v):.{min(max(d, 0), 100)}f}"
    i, _, f = s.partition(".")
    if comma:
        i = f"{int(i):,}"
    return v < 0, i + (f".{f}" if f else "")


def _fixed(c, A, sh):
    neg, s = _fixed_text(_x0(c, A, sh, 0), math.trunc(to_num(_opt(c, A, 1, sh, 2))), not to_bool(_opt(c, A, 2, sh, False)))
    return ("-" if neg else "") + s


def _dollar(c, A, sh):
    neg, s = _fixed_text(_x0(c, A, sh, 0), math.trunc(to_num(_opt(c, A, 1, sh, 0))), True)
    return ("-" if neg else "") + "₩" + s


def _numbervalue(c, A, sh):
    v = c.one(A, 0, sh)
    if _isnum(v):
        return v
    s = re.sub(r"\s", "", to_str(v))
    ds, gs = to_str(_opt(c, A, 1, sh, ".")), to_str(_opt(c, A, 2, sh, ","))
    if not ds or not gs or ds[0] == gs[0]:
        raise FErr("#VALUE!")
    if not s:
        return 0
    pct = 0
    while s.endswith("%"):
        pct += 1
        s = s[:-1]
    di = s.find(ds[0])
    if di >= 0 and s.find(gs[0], di) >= 0:
        raise FErr("#VALUE!")
    s = s.replace(gs[0], "")
    if len(s.split(ds[0])) > 2:
        raise FErr("#VALUE!")
    s = s.replace(ds[0], ".", 1)
    if not re.fullmatch(r"[+-]?(\d+\.?\d*|\.\d+)([eE][+-]?\d+)?", s):
        raise FErr("#VALUE!")
    return float(s) / 100 ** pct


def _v2t(x, strict):
    """ARRAYTOTEXT · VALUETOTEXT 의 한 값 - strict 면 글을 따옴표로."""
    if isinstance(x, FErr):
        return x.code
    if x is None:
        return ""
    if isinstance(x, str):
        return '"' + x.replace('"', '""') + '"' if strict else x
    return to_str(x)


def _arraytotext(c, A, sh):
    r, f = c.area(A[0], sh), math.trunc(to_num(_opt(c, A, 1, sh, 0)))
    if f not in (0, 1):
        raise FErr("#VALUE!")
    if f:
        return "{" + ";".join(",".join(_v2t(x, True) for x in row) for row in r.rows) + "}"
    return ", ".join(_v2t(x, False) for x in r.vals)


def _valuetotext(c, A, sh):
    try:
        v = c.one(A, 0, sh)
    except FErr as e:
        v = e
    f = math.trunc(to_num(_opt(c, A, 1, sh, 0)))
    if f not in (0, 1):
        raise FErr("#VALUE!")
    return _v2t(v, f == 1)


ETYPE = {"#NULL!": 1, "#DIV/0!": 2, "#VALUE!": 3, "#REF!": 4, "#NAME?": 5, "#NUM!": 6, "#N/A": 7, "#SPILL!": 9, "#CALC!": 14}


def _ref_of(c, a, sh):
    """참조 노드(ref · range) 또는 None - ISREF · ISFORMULA · SHEET · CELL."""
    try:
        n = c.refish(a, sh)
        if n[0] == "sref":
            n = c.sref(n, sh)
    except FErr:
        return None
    return n if n[0] in ("ref", "range") else None


def _isformula(c, A, sh):
    n = _ref_of(c, A[0], sh)
    if n is None:
        raise FErr("#VALUE!")
    s = c.sheet(n[1], sh)
    raw = (s.get("cells") or {}).get(f"{col_name(n[3])}{n[2] + 1}") if s else None
    return isinstance(raw, dict) and bool(raw.get("f"))


def _error_type(c, A, sh):
    try:
        c.one(A, 0, sh)
    except FErr as e:
        if e.code in ETYPE:
            return ETYPE[e.code]
        raise
    raise FErr("#N/A")


def _type(c, A, sh):
    try:
        v = c.ev(A[0], sh)
    except FErr:
        return 16
    if isinstance(v, Rng):
        if len(v.vals) > 1:
            return 64
        v = v.vals[0]
    return 128 if isinstance(v, Lam) else 16 if isinstance(v, FErr) else 2 if isinstance(v, str) else 4 if isinstance(v, bool) else 1


def _no_arg(A):
    return not A or A[0] == ("lit", None)


def _sheet(c, A, sh):
    def idx(s):
        return next(i for i, x in enumerate(c.sheets) if x is s) + 1
    if _no_arg(A):
        return idx(sh)
    n = _ref_of(c, A[0], sh)
    if n is not None:
        return idx(c.sheet(n[1], sh))
    v = c.one(A, 0, sh)
    if not isinstance(v, str):
        raise FErr("#N/A")
    s = c.sheet(v, None)
    if s is None:
        raise FErr("#N/A")
    return idx(s)


def _sheets(c, A, sh):
    if _no_arg(A):
        return len(c.sheets)
    if _ref_of(c, A[0], sh) is not None:
        return 1
    raise FErr("#N/A")


def _cell_info(c, A, sh):
    info = to_str(c.one(A, 0, sh)).lower()
    s = sh
    if len(A) > 1 and A[1] != ("lit", None):
        n = _ref_of(c, A[1], sh)
        if n is None:
            raise FErr("#VALUE!")
        s, r, k = c.sheet(n[1], sh) or sh, n[2], n[3]
    else:
        r, k = c.at[-1] if c.at else (0, 0)
    if info == "row":
        return r + 1
    if info == "col":
        return k + 1
    if info == "address":
        return ("" if s is sh else _tab_ref(s.get("name") or "") + "!") + f"${col_name(k)}${r + 1}"
    if info == "contents":
        v = c.value(s, r, k)
        if isinstance(v, FErr):
            raise v
        return 0 if v is None else v
    if info == "type":  # 빈 칸 b · 글 l · 그 밖(숫자 · 수식) v
        raw = (s.get("cells") or {}).get(f"{col_name(k)}{r + 1}")
        if isinstance(raw, dict) and raw.get("f"):
            return "v"
        v = c.value(s, r, k)
        return "b" if v is None else "l" if isinstance(v, str) else "v"
    raise FErr("#VALUE!")


FUNCS.update({
    "SIGN": lambda c, A, sh: (lambda x: (x > 0) - (x < 0))(_x0(c, A, sh, 0)), "EXP": _nf(lambda c, A, sh: math.exp(_x0(c, A, sh, 0))),
    "LN": _pos_log(math.log), "LOG": _nf(_log), "LOG10": _pos_log(math.log10), "PI": lambda c, A, sh: math.pi,
    "QUOTIENT": _quotient, "GCD": lambda c, A, sh: functools.reduce(math.gcd, _ints(c, A, sh), 0), "LCM": _nf(_lcm),
    "FACT": _nf(_fact), "COMBIN": _nf(_combin), "PERMUT": _nf(_permut), "SUMSQ": _nf(_sumsq),
    "RADIANS": lambda c, A, sh: (_x0(c, A, sh, 0) * math.pi) / 180, "DEGREES": lambda c, A, sh: (_x0(c, A, sh, 0) * 180) / math.pi,
    "SIN": _trig(math.sin), "COS": _trig(math.cos), "TAN": _trig(math.tan), "ASIN": _arc(math.asin), "ACOS": _arc(math.acos),
    "ATAN": lambda c, A, sh: math.atan(_x0(c, A, sh, 0)), "ATAN2": _atan2, "ODD": _odd_even(True), "EVEN": _odd_even(False),
    "ISODD": _parity(True), "ISEVEN": _parity(False),
    "PERCENTILE": _pctl_f(False, False), "PERCENTILE.INC": _pctl_f(False, False), "PERCENTILE.EXC": _pctl_f(True, False),
    "QUARTILE": _pctl_f(False, True), "QUARTILE.INC": _pctl_f(False, True), "QUARTILE.EXC": _pctl_f(True, True),
    "VAR.S": _var(False, False), "VAR": _var(False, False), "VAR.P": _var(True, False), "VARP": _var(True, False), "STDEV.P": _var(True, True), "STDEVP": _var(True, True),
    "MODE": _mode, "MODE.SNGL": _mode, "AVERAGEA": _averagea,
    "MAXA": lambda c, A, sh: max(_nums_a(c, A, sh), default=0), "MINA": lambda c, A, sh: min(_nums_a(c, A, sh), default=0),
    "GEOMEAN": _nf(_geomean), "HARMEAN": _nf(_harmean),
    "CORREL": lambda c, A, sh: _correl_of(_pairs(c, A[0], A[1], sh)), "RSQ": _rsq,
    "SLOPE": lambda c, A, sh: _slope_of(_pairs(c, A[0], A[1], sh)), "INTERCEPT": _intercept,
    "FORECAST": _forecast, "FORECAST.LINEAR": _forecast, "RANK.AVG": _rank_avg, "PERCENTRANK": _pct_rank, "PERCENTRANK.INC": _pct_rank,
    "AVEDEV": _avedev, "DEVSQ": _devsq,
    "PMT": _nf(lambda c, A, sh: _pmt_of(_x0(c, A, sh, 0), _x0(c, A, sh, 1), _x0(c, A, sh, 2), _fo(c, A, sh, 3), _typ(c, A, sh, 4))),
    "PV": _nf(_pv), "FV": _nf(lambda c, A, sh: _fv_of(_x0(c, A, sh, 0), _x0(c, A, sh, 1), _x0(c, A, sh, 2), _fo(c, A, sh, 3), _typ(c, A, sh, 4))),
    "NPER": _nf(_nper), "RATE": _nf(_rate), "IPMT": _ipmt(False), "PPMT": _ipmt(True), "NPV": _nf(_npv), "IRR": _nf(_irr),
    "SLN": _sln, "DB": _nf(_db), "DDB": _nf(_ddb), "CUMIPMT": _cum(False), "CUMPRINC": _cum(True), "EFFECT": _nf(_effect), "NOMINAL": _nf(_nominal),
    "NETWORKDAYS.INTL": _networkdays_intl, "WORKDAY.INTL": _workday_intl, "YEARFRAC": _yearfrac,
    "ISOWEEKNUM": lambda c, A, sh: _weeknum(c, [A[0], ("lit", 21)], sh), "DAYS360": _days360,
    "CHAR": _char, "CODE": _code, "UNICHAR": _unichar, "UNICODE": _unicode, "CLEAN": _text1(lambda s: re.sub(r"[\x00-\x1f]", "", s)),
    "FIXED": _fixed, "DOLLAR": _dollar, "NUMBERVALUE": _numbervalue,
    "T": lambda c, A, sh: (lambda v: v if isinstance(v, str) else "")(c.one(A, 0, sh)),
    "ARRAYTOTEXT": _arraytotext, "VALUETOTEXT": _valuetotext,
    "ISFORMULA": _isformula, "ISREF": lambda c, A, sh: _ref_of(c, A[0], sh) is not None, "ERROR.TYPE": _error_type, "TYPE": _type,
    "ISNONTEXT": _is(lambda v: not isinstance(v, str)), "SHEET": _sheet, "SHEETS": _sheets, "CELL": _cell_info,
})
SCALAR |= {"SIGN", "EXP", "LN", "LOG", "LOG10", "QUOTIENT", "FACT", "COMBIN", "PERMUT", "RADIANS", "DEGREES", "SIN", "COS", "TAN", "ASIN", "ACOS", "ATAN", "ATAN2",
           "ODD", "EVEN", "ISODD", "ISEVEN", "EFFECT", "NOMINAL", "YEARFRAC", "ISOWEEKNUM", "WEEKDAY", "DAYS360", "CHAR", "CODE", "UNICHAR", "UNICODE", "CLEAN",
           "FIXED", "DOLLAR", "NUMBERVALUE", "T", "ISNONTEXT", "ERROR.TYPE"}


def dynamic(raw):
    """동적 배열 수식인가 - 가져온 동적 배열(da) 이거나 FILTER·SORT·UNIQUE·SEQUENCE … 를 쓴 수식."""
    if not isinstance(raw, dict) or not raw.get("f"):
        return False
    if raw.get("da"):
        return True
    f = raw["f"]
    if "#" not in f:  # 넘친 범위 참조(H2#)가 없고 동적 배열 함수 이름도 글에 없으면 토큰으로 나눌 것도 없다(함수 토큰 = 글을 대문자로 · 내보내기가 칸마다 나누던 시간)
        up = f.upper()
        if not any(n in up for n in DYN):
            return False
    try:
        return any((t[0] == "fn" and t[1] in DYN) or (t[0] == "ref" and len(t) > 3) for t in tokenize(f[1:] if f.startswith("=") else f))
    except FErr:
        return False


SOFT = {"INDEX", "XLOOKUP"}  # 결과가 실제로 배열일 때만 넘치는 함수(INDEX(범위, 0, 2) · XLOOKUP 여러 열) - 한 값이면 넘침 없는 보통 수식 그대로


def soft(raw):
    """INDEX · XLOOKUP 을 쓰고 동적 배열이 아닌 수식인가 - 계산 결과가 배열이면 넘친다(내보내기는 넘친 칸 sp 가 있을 때만 동적 배열)."""
    if not isinstance(raw, dict) or not raw.get("f") or dynamic(raw):
        return False
    f = raw["f"]
    try:
        return any(t[0] == "fn" and t[1] in SOFT for t in tokenize(f[1:] if f.startswith("=") else f))
    except FErr:
        return False


def sync_spill(doc, c):
    """계산기의 넘친 값 → 칸 {v, sp: 기준 칸}. 더는 넘치지 않는 칸은 비운다(기준 칸 오른쪽·아래이거나 기준이 없어졌으면)
    - 다른 곳에 복사돼 온 sp 칸은 값만 남긴다. 바뀐 칸 수."""
    changed = 0
    for sh in doc.get("sheets") or []:
        sid, cells = sh.get("id"), sh.get("cells") or {}
        new = {f"{col_name(cc)}{r + 1}": hit for (s, r, cc), hit in c.spill.items() if s == sid}
        for k, raw in list(cells.items()):
            if not isinstance(raw, dict) or not raw.get("sp") or k in new or c.kept(sh, raw["sp"]):  # 다시 계산하지 않는 기준 칸이면 넘친 값을 그대로
                continue
            a, p, ap = cells.get(raw["sp"]), parse_ref(k), parse_ref(raw["sp"])
            gone = not (isinstance(a, dict) and a.get("f")) or (p and ap and p[0] >= ap[0] and p[1] >= ap[1])
            raw.pop("sp")
            if gone:
                raw.pop("v", None)
                if not raw:
                    del cells[k]
            changed += 1
        for k, (v, a) in new.items():
            raw = cells.get(k)
            if not isinstance(raw, dict):
                raw = cells[k] = {}
            v = v.code if isinstance(v, FErr) else fix(v) if isinstance(v, float) else v
            if raw.get("v") != v or raw.get("sp") != a:
                raw["v"], raw["sp"] = v, a
                changed += 1
    return changed


def unknown_fn(f):
    """수식에 계산기가 모르는 함수(매크로 사용자 함수 등)가 있나 - 읽지 못하는 수식(외부 통합 문서 참조 등)도."""
    src = f[1:] if f.startswith("=") else f
    try:
        parse(src)
        return any(t[0] == "fn" and t[1] not in FUNCS for t in tokenize(src))
    except FErr:
        return True


def unknown_name(f, c, sh):
    """수식에 정의를 모르는 이름이 있나 - 이름 정의(names) 없이 가져온 문서. LET 이름도 여기 들지만 #NAME? 일 때만 묻는다."""
    try:
        return any(t[0] == "name" and c.named(t[1].upper(), sh) is None for t in tokenize(f[1:] if f.startswith("=") else f))
    except FErr:
        return True


# ---------------------------------------------------------------- 조건부 서식 판정(화면 sheetcalc.js condEval 과 같은 규칙 - tests/sheetcond_cases.json)
def shift_refs(src, dr, dc):
    """수식 글의 상대 참조를 dr 행 · dc 열 옮긴다($ 고정 · 따옴표 글은 그대로 · 범위를 벗어나면 #REF!)."""
    def one(p):
        m = re.fullmatch(r"(\$?)([A-Za-z]{1,3})(\$?)(\d+)", p)
        if m:
            c, r = col_index(m.group(2)) + (0 if m.group(1) else dc), int(m.group(4)) + (0 if m.group(3) else dr)
            return None if c < 0 or r < 1 else f"{m.group(1)}{col_name(c)}{m.group(3)}{r}"
        m = re.fullmatch(r"(\$?)([A-Za-z]{1,3})", p)
        if m:
            c = col_index(m.group(2)) + (0 if m.group(1) else dc)
            return None if c < 0 else m.group(1) + col_name(c)
        m = re.fullmatch(r"(\$?)(\d+)", p)
        if m:
            r = int(m.group(2)) + (0 if m.group(1) else dr)
            return None if r < 1 else f"{m.group(1)}{r}"
        return None
    out, i = [], 0
    while i < len(src):
        m = TOK.match(src, i)
        if not m or m.end() == i:
            return "".join(out) + src[i:]
        i = m.end()
        if m.group(4):
            ps = [one(p) for p in m.group(4).split(":")]
            out.append("#REF!" if any(p is None for p in ps) else (m.group(3) or "") + ":".join(ps))
        else:
            out.append(m.group(0))
    return "".join(out)


CF_ICON_N = {"3Arrows": 3, "3ArrowsGray": 3, "3Flags": 3, "3TrafficLights1": 3, "3TrafficLights2": 3, "3Signs": 3, "3Symbols": 3, "3Symbols2": 3, "3Stars": 3, "3Triangles": 3,
             "4Arrows": 4, "4ArrowsGray": 4, "4RedToBlack": 4, "4Rating": 4, "4TrafficLights": 4, "5Arrows": 5, "5ArrowsGray": 5, "5Rating": 5, "5Quarters": 5, "5Boxes": 5}
CF_CUTS = {3: [33, 67], 4: [25, 50, 75], 5: [20, 40, 60, 80]}


def _cf_mix(a, b, t):
    return "#" + "".join(f"{math.floor(int(a[i:i + 2], 16) * (1 - t) + int(b[i:i + 2], 16) * t + 0.5):02x}" for i in (1, 3, 5)).upper()


def _cf_pctl(xs, p):
    s = sorted(xs)
    k = (len(s) - 1) * p
    f = math.floor(k)
    return s[f] + (s[f + 1] - s[f]) * (k - f) if f + 1 < len(s) else s[f]


def _cf_style(st):
    o = {k: st[k] for k in ("fill", "color", "b", "i", "u", "strike") if st and st.get(k)}
    if st and st.get("bd"):
        o["cfBd"] = st["bd"]
    return o


def _cf_period(p, d, T):
    """날짜 칸(일련번호)이 기간에 드나 - 주는 일요일부터(엑셀 기본)."""
    ws = T - ((T + 6) % 7)

    def ym(n):
        x = DAY0 + dt.timedelta(days=n)
        return x.year * 12 + x.month - 1
    m = ym(d) - ym(T)
    return {"today": d == T, "yesterday": d == T - 1, "tomorrow": d == T + 1, "last7Days": T - 6 <= d <= T, "thisWeek": ws <= d < ws + 7, "lastWeek": ws - 7 <= d < ws,
            "nextWeek": ws + 7 <= d < ws + 14, "thisMonth": m == 0, "lastMonth": m == -1, "nextMonth": m == 1}.get(p) is True


def _js_float(v):
    """JS parseFloat - 앞의 수만 읽는다(없으면 nan)."""
    if isinstance(v, bool):
        return math.nan
    if isinstance(v, (int, float)):
        return v
    m = re.match(r"\s*([+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?)", str(v)) if v is not None else None
    return float(m.group(1)) if m else math.nan


def _js_str(v):
    if v is None:
        return "null"
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return str(v)


def _fin(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def cond_eval(sh, conds, doc=None, rows=None, cols=None, text=None, today=None):
    """탭의 조건부 서식 → {(행, 열): 덧씌울 것 {fill, color, b, i, u, strike, cfBd, cfBar{a, b, c, solid}, cfIcon{set, i, only}}}.
    conds 의 앞 규칙이 우선(엑셀 우선순위 1 = 맨 앞) - 같은 속성은 앞 규칙 것, 겹치지 않는 속성은 합친다. stop 이면 그 칸에서 뒤 규칙을 보지 않는다(sheetcalc.js condEval 과 같다)."""
    out = {}
    if not conds:
        return out
    cells = sh.get("cells") or {}
    if rows is None or cols is None:
        mr = mc = 0
        for k in cells:
            p = parse_ref(k) if re.fullmatch(r"\$?[A-Za-z]{1,3}\$?\d+", k.strip()) else None
            if p:
                mr, mc = max(mr, p[0] + 1), max(mc, p[1] + 1)
        rows = mr if rows is None else rows
        cols = mc if cols is None else cols

    def raw(r, c):
        return cells.get(f"{col_name(c)}{r + 1}")

    def val(r, c):
        x = raw(r, c)
        return x.get("v") if isinstance(x, dict) else x

    def text0(r, c, v):
        if v is None:
            return ""
        x = raw(r, c)
        if _fin(v) and isinstance(x, dict) and x.get("fmt"):
            return numfmt.text(v, x["fmt"])
        return to_str(v)
    text = text or text0
    if today is None:
        today = (dt.date.today() - DAY0).days

    def part(s):
        a, _, b = str(s).replace("$", "").upper().partition(":")
        e = b or a
        m1, m2 = re.fullmatch(r"([A-Z]{1,3})(\d+)", a), re.fullmatch(r"([A-Z]{1,3})(\d+)", e)
        if m1 and m2:
            g = [int(m1.group(2)) - 1, col_index(m1.group(1)), int(m2.group(2)) - 1, col_index(m2.group(1))]
        elif b and re.fullmatch(r"[A-Z]{1,3}", a) and re.fullmatch(r"[A-Z]{1,3}", b):
            g = [0, col_index(a), rows - 1, col_index(b)]
        elif b and a.isdigit() and b.isdigit():
            g = [int(a) - 1, 0, int(b) - 1, cols - 1]
        else:
            return None
        g = [min(g[0], g[2]), min(g[1], g[3]), min(max(g[0], g[2]), rows - 1), min(max(g[1], g[3]), cols - 1)]
        return g if g[0] <= g[2] and g[1] <= g[3] else None
    calc = []

    def eval_f(src, r, c):
        if not calc:
            calc.append(Calc(doc or {"sheets": [sh]}))
        cc = calc[0]
        cc.at.append((r, c))
        try:
            v = cc.ev(parse(src), sh)
            return v.vals[0] if isinstance(v, Rng) else v
        except Exception:  # noqa: BLE001 - 오류 · 못 읽는 수식은 거짓
            return None
        finally:
            cc.at.pop()
    stopped = set()
    for cd in conds:
        if not isinstance(cd, dict) or not cd.get("type"):
            continue
        gs = [g for g in (part(p) for p in str(cd.get("range") or "").split()) if g]
        pts = []
        for g in gs:
            for r in range(g[0], g[2] + 1):
                for c in range(g[1], g[3] + 1):
                    v = val(r, c)
                    pts.append((r, c, v, text(r, c, v)))
        if not pts:
            continue
        nums = [q[2] for q in pts if _fin(q[2])]
        t, v1, v2 = cd["type"], cd.get("value"), cd.get("value2")
        n1, n2 = _js_float(v1), _js_float(v2)
        test = put = None
        if t == "scale":
            if not nums:
                continue
            lo, hi = min(nums), max(nums)
            cs = cd["colors"] if isinstance(cd.get("colors"), list) and len(cd["colors"]) >= 2 else ["#FFFFFF", "#63BE7B"]
            if len(cs) >= 3:
                mid = _cf_pctl(nums, 0.5)
                put = lambda v, lo=lo, hi=hi, mid=mid, cs=cs: ({"fill": _cf_mix(cs[0], cs[1], 1 if mid == lo else (v - lo) / (mid - lo)) if v <= mid else _cf_mix(cs[1], cs[2], 1 if hi == mid else (v - mid) / (hi - mid))} if _fin(v) else None)  # noqa: E731
            else:
                put = lambda v, lo=lo, hi=hi, cs=cs: ({"fill": _cf_mix(cs[0], cs[-1], 1 if hi == lo else (v - lo) / (hi - lo))} if _fin(v) else None)  # noqa: E731
        elif t == "bar":
            if not nums:
                continue
            b = cd.get("bar") or {}
            lo = b["min"] if _fin(b.get("min")) else min(0, *nums)
            hi = b["max"] if _fin(b.get("max")) else max(0, *nums)
            if not hi > lo:
                continue

            def put(v, b=b, lo=lo, hi=hi):
                if not _fin(v):
                    return None
                at = lambda x: (min(max(x, lo), hi) - lo) / (hi - lo)  # noqa: E731
                ax, p = at(0), at(v)
                o = {"a": min(ax, p), "b": max(ax, p), "c": (b.get("neg") or "#FF0000") if v < 0 else (b.get("color") or "#638EC6")}
                if b.get("solid"):
                    o["solid"] = True
                return {"cfBar": o}
        elif t == "icons":
            if not nums:
                continue
            ic = cd.get("icons") or {}
            st = ic.get("set") if ic.get("set") in CF_ICON_N else "3Arrows"
            n = CF_ICON_N[st]
            cut = ic["cut"] if isinstance(ic.get("cut"), list) and len(ic["cut"]) == n - 1 else CF_CUTS[n]
            lo, hi = min(nums), max(nums)

            def put(v, ic=ic, st=st, n=n, cut=cut, lo=lo, hi=hi):
                if not _fin(v):
                    return None
                i = sum(1 for p in cut if v >= lo + (hi - lo) * p / 100)
                o = {"set": st, "i": n - 1 - i if ic.get("rev") else i}
                if ic.get("only"):
                    o["only"] = True
                return {"cfIcon": o}
        elif t == "formula":
            g0, src = gs[0], re.sub(r"^=", "", "" if v1 is None else str(v1))

            def test(v, tx, r, c, g0=g0, src=src):
                x = eval_f(shift_refs(src, r - g0[0], c - g0[1]), r, c)
                return x is True or (_fin(x) and x != 0)
        elif t in ("dup", "unique"):
            cnt = {}
            for q in pts:
                if q[3] != "":
                    cnt[q[3]] = cnt.get(q[3], 0) + 1
            test = (lambda v, tx, r, c, cnt=cnt: tx != "" and cnt.get(tx, 0) > 1) if t == "dup" else (lambda v, tx, r, c, cnt=cnt: tx != "" and cnt.get(tx) == 1)
        elif t in ("top", "bottom"):
            srt = sorted(nums, reverse=t == "top")
            nn = n1 if n1 == n1 and n1 else 10
            k = max(1, math.floor(len(nums) * nn / 100)) if cd.get("pct") else nn
            cut = srt[int(max(0, min(len(srt), k) - 1))] if srt else None
            test = lambda v, tx, r, c, t=t, cut=cut: _fin(v) and (v >= cut if t == "top" else v <= cut)  # noqa: E731
        elif t in ("above", "below"):
            if not nums:
                continue
            avg = sum(nums) / len(nums)
            eq = bool(cd.get("eq"))
            test = lambda v, tx, r, c, t=t, avg=avg, eq=eq: _fin(v) and ((v >= avg if eq else v > avg) if t == "above" else (v <= avg if eq else v < avg))  # noqa: E731
        elif t == "text":
            w, op = ("" if v1 is None else _js_str(v1)).lower(), cd.get("op") or "contains"

            def test(v, tx, r, c, w=w, op=op):
                s = tx.lower()
                if op == "notContains":
                    return w not in s
                return tx != "" and (s.startswith(w) if op == "begins" else s.endswith(w) if op == "ends" else w in s)
        elif t in ("blank", "noblank"):
            test = lambda v, tx, r, c, t=t: (v is None or (isinstance(v, str) and v.strip() == "")) == (t == "blank")  # noqa: E731
        elif t in ("error", "noerror"):
            test = lambda v, tx, r, c, t=t: (isinstance(v, str) and v in ERRS) == (t == "error")  # noqa: E731
        elif t == "date":
            test = lambda v, tx, r, c, p=_js_str(v1): _fin(v) and _cf_period(p, math.floor(v), today)  # noqa: E731
        elif t in ("between", "notBetween"):
            test = lambda v, tx, r, c, t=t, n1=n1, n2=n2: _fin(v) and n1 == n1 and n2 == n2 and (min(n1, n2) <= v <= max(n1, n2)) == (t == "between")  # noqa: E731
        elif t in ("gt", "ge", "lt", "le", "eq", "ne"):
            num = n1 == n1

            def test(v, tx, r, c, t=t, num=num, n1=n1, s1=_js_str(v1)):
                if num and not _fin(v):
                    return False
                a, b = (v, n1) if num else (tx, s1)
                return {"gt": a > b, "ge": a >= b, "lt": a < b, "le": a <= b, "eq": a == b, "ne": a != b}[t]
        else:
            continue
        sty = _cf_style(cd.get("style"))
        for r, c, v, tx in pts:
            key = (r, c)
            if key in stopped:
                continue
            if put:
                add = put(v)
                if not add:
                    continue
            else:
                if not test(v, tx, r, c):
                    continue
                add = sty
                if cd.get("stop"):
                    stopped.add(key)
            cur = out.get(key)
            out[key] = {**add, **cur} if cur else dict(add)
    return out


def main():
    for st in (sys.stdout, sys.stderr):
        try:
            st.reconfigure(encoding="utf-8", errors="replace")
        except Exception:  # noqa: BLE001
            pass
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    ap = argparse.ArgumentParser(description="시트 수식 계산 - 오류 셀 찾기")
    ap.add_argument("deck")
    ap.add_argument("--cell", help="탭!B3 (탭을 빼면 첫 탭)")
    a = ap.parse_args()
    from common import load_deck, safe_id
    if not safe_id(a.deck):
        sys.exit("잘못된 id")
    doc = load_deck(a.deck)
    if doc.get("kind") != "sheet":
        sys.exit("시트 문서가 아니다")
    if a.cell:
        tab, _, ref = a.cell.rpartition("!")
        if len(tab) > 1 and tab[0] == tab[-1] == "'":  # '내 탭'!A1 · 'O''Neil'!A1 - 따옴표를 벗기고 '' → '
            tab = tab[1:-1].replace("''", "'")
        sh = next((s for s in doc["sheets"] if s.get("name") == tab or s.get("id") == tab), doc["sheets"][0]) if tab else doc["sheets"][0]
        c = Calc(doc)
        raw = sh.get("cells", {}).get(ref.upper())
        v = c.cell(sh, ref.upper()) if isinstance(raw, dict) and raw.get("f") else (raw.get("v") if isinstance(raw, dict) else raw)
        print(json.dumps(v.code if isinstance(v, FErr) else v, ensure_ascii=False))
        return
    recalc(doc)
    bad = [(s["name"], k, r["v"], r["f"]) for s in doc["sheets"] for k, r in (s.get("cells") or {}).items() if isinstance(r, dict) and r.get("f") and r.get("v") in ERRS]
    n = sum(1 for s in doc["sheets"] for r in (s.get("cells") or {}).values() if isinstance(r, dict) and r.get("f"))
    print(f"수식 {n}개 · 오류 {len(bad)}개")
    for t, k, v, f in bad[:40]:
        print(f"  {t}!{k}: {v}   {f}")


if __name__ == "__main__":
    main()
