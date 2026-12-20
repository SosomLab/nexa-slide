# -*- coding: utf-8 -*-
"""표시 형식(엑셀 숫자 서식 코드) 엔진 - nexa-numfmt.js 의 파이썬 짝(같은 규칙 · 같은 결과 · 같은 사례 파일 tests/numfmt_cases.json).

    format(v, code)  → {"text": 글, "color": "#rrggbb" | None}  (날짜 범위 밖이면 "bad": True · "####")
    text(v, code)    → 글만(TEXT 함수)
    general(v)       → 일반(General) 숫자 글
    is_date(code)    → 숫자 구역에 날짜·시간 코드가 있는가
    builtin(id)      → 내장 형식 번호(0~49) → 코드 | None
    compile_fmt(code)→ 해석 결과(형식 코드마다 캐시)

v = 숫자 · 글 · 논리값 · None(빈 칸) · 오류(code 속성이 있는 것 - sheet_calc.FErr).
규칙은 nexa-numfmt.js 머리 주석과 같다.
"""
import math
import re
from decimal import Context, Decimal, ROUND_HALF_UP

COLORS = {"black": "#000000", "blue": "#0000ff", "cyan": "#00ffff", "green": "#00ff00", "magenta": "#ff00ff", "red": "#ff0000", "white": "#ffffff", "yellow": "#ffff00",
          "검정": "#000000", "파랑": "#0000ff", "녹청": "#00ffff", "녹색": "#00ff00", "자홍": "#ff00ff", "빨강": "#ff0000", "흰색": "#ffffff", "노랑": "#ffff00"}
PALETTE = ["000000", "ffffff", "ff0000", "00ff00", "0000ff", "ffff00", "ff00ff", "00ffff", "800000", "008000", "000080", "808000", "800080", "008080", "c0c0c0", "808080",
           "9999ff", "993366", "ffffcc", "ccffff", "660066", "ff8080", "0066cc", "ccccff", "000080", "ff00ff", "ffff00", "00ffff", "800080", "800000", "008080", "0000ff",
           "00ccff", "ccffff", "ccffcc", "ffff99", "99ccff", "ff99cc", "cc99ff", "ffcc99", "3366ff", "33cccc", "99cc00", "ffcc00", "ff9900", "ff6600", "666699", "969696",
           "003366", "339966", "003300", "333300", "993300", "993366", "333399", "333333"]
MON = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
WDAY = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]
KDAY = ["일", "월", "화", "수", "목", "금", "토"]
BUILTIN = {0: "General", 1: "0", 2: "0.00", 3: "#,##0", 4: "#,##0.00", 5: '"$"#,##0_);("$"#,##0)', 6: '"$"#,##0_);[Red]("$"#,##0)', 7: '"$"#,##0.00_);("$"#,##0.00)',
           8: '"$"#,##0.00_);[Red]("$"#,##0.00)', 9: "0%", 10: "0.00%", 11: "0.00E+00", 12: "# ?/?", 13: "# ??/??", 14: "mm-dd-yy", 15: "d-mmm-yy", 16: "d-mmm", 17: "mmm-yy",
           18: "h:mm AM/PM", 19: "h:mm:ss AM/PM", 20: "h:mm", 21: "h:mm:ss", 22: "m/d/yy h:mm", 37: "#,##0 ;(#,##0)", 38: "#,##0 ;[Red](#,##0)", 39: "#,##0.00;(#,##0.00)",
           40: "#,##0.00;[Red](#,##0.00)", 41: '_(* #,##0_);_(* (#,##0);_(* "-"_);_(@_)', 42: '_("$"* #,##0_);_("$"* (#,##0);_("$"* "-"_);_(@_)',
           43: '_(* #,##0.00_);_(* (#,##0.00);_(* "-"??_);_(@_)', 44: '_("$"* #,##0.00_);_("$"* (#,##0.00);_("$"* "-"??_);_(@_)', 45: "mm:ss", 46: "[h]:mm:ss", 47: "mmss.0",
           48: "##0.0E+0", 49: "@"}  # ECMA-376 18.8.30 표준 표(5~8 · 41~44 는 로캘마다 다르다 - 여기는 en-US)
DATE_T = {"y", "m", "d", "h", "s", "ap", "wk", "eh", "em", "es"}
MAXDAY = 2958466
_CTX = Context(prec=1200)


# ---------------------------------------------------------------- 십진 글 산수
def _sci(x, p):
    """x > 0 → (유효 숫자 p 자리 글, 10 의 지수) - 절댓값 반 올림(JS toExponential 과 같다)."""
    d = Decimal(x)
    e = d.adjusted()
    q = d.quantize(Decimal((0, (1,), e - p + 1)), rounding=ROUND_HALF_UP, context=_CTX)
    ds = "".join(str(k) for k in q.as_tuple().digits)
    if len(ds) > p:
        ds, e = ds[:p], e + 1
    return ds, e


def _plain(d, e):
    if e >= 0:
        ip = d[:e + 1] if len(d) > e + 1 else d + "0" * (e + 1 - len(d))
        fp = d[e + 1:]
    else:
        ip, fp = "0", "0" * (-e - 1) + d
    ip = ip.lstrip("0") or "0"
    return ip, fp.rstrip("0")


def _dec(x):
    return ("0", "") if x == 0 else _plain(*_sci(x, 15))


def _inc(s):
    a = list(s)
    i = len(a) - 1
    while i >= 0 and a[i] == "9":
        a[i] = "0"
        i -= 1
    if i < 0:
        a.insert(0, "1")
    else:
        a[i] = str(int(a[i]) + 1)
    return "".join(a)


def _round_dec(ip, fp, nd):
    if len(fp) <= nd:
        return ip, fp + "0" * (nd - len(fp))
    up = fp[nd] >= "5"
    s = ip + fp[:nd]
    if up:
        s = _inc(s)
    k = len(s) - nd
    return (s[:k].lstrip("0") or "0"), s[k:]


# ---------------------------------------------------------------- 일반(General)
def general(v):
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return str(v)
    v = float(v)
    if not math.isfinite(v):
        return "#NUM!"
    if v == 0:
        return "0"
    a, sg = abs(v), ("-" if v < 0 else "")
    if v.is_integer() and a < 1e15:
        return sg + _dec(a)[0]
    if a < 1e-9 or a >= 1e15:
        d, e = _sci(a, 6)
        m = re.sub(r"\.?0+$", "", d[0] + "." + d[1:])
        ea = abs(e)
        return sg + m + "E" + ("-" if e < 0 else "+") + ("0" if ea < 10 else "") + str(ea)
    ip, fp = _plain(*_sci(a, 10))  # 유효 10자리(Excel 실측 3.14159265358979 → 3.141592654)
    return sg + ip + ("." + fp if fp else "")


# ---------------------------------------------------------------- 해석
SYS_FMT = {"F800": '[$-412]yyyy"년" m"월" d"일" dddd', "F400": "[$-412]AM/PM h:mm:ss"}  # 시스템 긴 날짜 · 시간(한국어 Windows - 실측 2026년 12월 20일 일요일) - 구역의 나머지 코드는 쓰지 않는다(Excel 과 같다)


_KO_LC = re.compile(r"[0-9a-f]*412|ko(?:-kr)?", re.I)  # 로캘 표지가 한국어 - LCID(412 · 0412 · F412) 또는 이름(ko · ko-KR · 대소문자 무시)


def _split_sections(code):
    out, cur, q, i, n = [], "", False, 0, len(code)
    while i < n:
        ch = code[i]
        if q:
            cur += ch
            if ch == '"':
                q = False
            i += 1
            continue
        if ch == '"':
            q = True
            cur += ch
            i += 1
            continue
        if ch in "\\_*":
            cur += code[i:i + 2]
            i += 2
            continue
        if ch == "[":
            j = code.find("]", i)
            if j > 0:
                cur += code[i:j + 1]
                i = j + 1
                continue
        if ch == ";":
            out.append(cur)
            cur = ""
            i += 1
            continue
        cur += ch
        i += 1
    out.append(cur)
    return out


_COND_RX = re.compile(r"^(<=|>=|<>|<|>|=)\s*([-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?)$")
_COLN_RX = re.compile(r"^(?:color|색)\s*(\d+)$", re.I)


def _tok(t, **kw):
    kw["t"] = t
    return kw


def _parse_section(src):
    m = re.search(r"\[\$-(F800|F400)\]", src, re.I)
    if m:
        src = SYS_FMT[m.group(1).upper()]
    T = []
    sec = {"T": T, "color": None, "cond": None, "date": False, "at": False, "gen": False, "empty": src == ""}

    def lit(s):
        T.append({"t": "lit", "v": s, "r": s})

    i, n = 0, len(src)
    while i < n:
        ch = src[i]
        lo = ch.lower()
        if ch == '"':
            j = src.find('"', i + 1)
            if j < 0:
                j = n
            lit(src[i + 1:j])
            i = j + 1
            continue
        if ch == "\\":
            lit(src[i + 1:i + 2])
            i += 2
            continue
        if ch == "_":
            lit(" ")
            i += 2
            continue
        if ch == "*":  # 채움 - 칸 너비만큼 되풀이하는 글자를 한 번만(Excel 은 적어도 한 번 · 화면 · TEXT 는 너비를 모른다)
            lit(src[i + 1:i + 2])
            i += 2
            continue
        if ch == "[":
            j = src.find("]", i)
            if j < 0:
                lit(src[i:])
                break
            b = src[i + 1:j]
            bl = b.lower()
            i = j + 1
            m = _COND_RX.match(b.strip())
            if m:
                sec["cond"] = (m.group(1), float(m.group(2)))
                continue
            if b[:1] == "$":
                sym = b[1:].split("-")[0]
                if sym:
                    lit(sym)
                if "-" in b and _KO_LC.fullmatch(b.split("-", 1)[1].strip()):
                    sec["ko"] = True  # 로캘 표지 412(한국어) - AM/PM = 오전/오후 · ddd/dddd = 요일(Excel 한국어와 같다 · to_excel 이 오전/오후를 이 꼴로 쓴다)
                continue
            if re.fullmatch(r"h+|m+|s+", b, re.I):
                T.append({"t": "e" + bl[0], "n": len(b), "r": "[" + b + "]"})
                sec["date"] = True
                continue
            if bl in COLORS:
                sec["color"] = COLORS[bl]
                continue
            m = _COLN_RX.match(b.strip())
            if m:
                k = int(m.group(1))
                if 1 <= k <= 56:
                    sec["color"] = "#" + PALETTE[k - 1]
            continue
        if ch in "0#?":
            T.append({"t": "dig", "v": ch, "r": ch})
            i += 1
            continue
        simple = {".": "dot", ",": "comma", "%": "pct", "/": "slash"}
        if ch in simple:
            T.append({"t": simple[ch], "r": ch})
            i += 1
            continue
        if ch == "@":
            T.append({"t": "at", "r": "@"})
            sec["at"] = True
            i += 1
            continue
        if ch in "Ee" and src[i + 1:i + 2] in ("+", "-") and src[i + 1:i + 2]:
            T.append({"t": "exp", "r": src[i:i + 2]})
            i += 2
            continue
        if lo == "g" and src[i:i + 7].lower() == "general":
            T.append({"t": "gen", "r": src[i:i + 7]})
            sec["gen"] = True
            i += 7
            continue
        if lo == "a" and src[i:i + 5].upper() == "AM/PM":
            T.append({"t": "ap", "k": 5, "r": src[i:i + 5]})
            sec["date"] = True
            i += 5
            continue
        if lo == "a" and src[i:i + 3].upper() == "A/P":
            T.append({"t": "ap", "k": 3, "r": src[i:i + 3]})
            sec["date"] = True
            i += 3
            continue
        if src.startswith("오전/오후", i):
            T.append({"t": "ap", "k": 0, "r": "오전/오후"})
            sec["date"] = True
            i += 5
            continue
        if lo in "ymdhsa":
            j = i
            while j < n and src[j].lower() == lo:
                j += 1
            k = j - i
            if lo == "a":
                if k >= 3:
                    T.append({"t": "wk", "n": k, "r": src[i:j]})
                    sec["date"] = True
                else:
                    lit(src[i:j])
                i = j
                continue
            T.append({"t": lo, "n": k, "r": src[i:j]})
            sec["date"] = True
            i = j
            continue
        lit(ch)
        i += 1
    if sec["date"]:
        _prep_date(sec)
    elif not sec["at"] and not sec["gen"]:
        _prep_num(sec)
    return sec


def _prep_date(sec):
    T = sec["T"]

    def is_d(t):
        return t["t"] in DATE_T

    i = 0
    while i < len(T):
        t = T[i]
        if t["t"] == "m" and t["n"] <= 2:
            p = i - 1
            while p >= 0 and not is_d(T[p]):
                p -= 1
            q = i + 1
            while q < len(T) and not is_d(T[q]):
                q += 1
            if (p >= 0 and T[p]["t"] in ("h", "eh")) or (q < len(T) and T[q]["t"] in ("s", "es")):
                t["t"] = "mi"
        if t["t"] == "dot" and i > 0 and T[i - 1]["t"] in ("s", "es") and i + 1 < len(T) and T[i + 1]["t"] == "dig" and T[i + 1]["v"] == "0":
            j = i + 1
            while j < len(T) and T[j]["t"] == "dig" and T[j]["v"] == "0":
                j += 1
            T[i:j] = [{"t": "sub", "n": min(3, j - i - 1), "r": "." + "0" * (j - i - 1)}]
        i += 1
    sec["ap"] = any(t["t"] == "ap" for t in T)
    sec["sub"] = max([t["n"] for t in T if t["t"] == "sub"] or [0])


def _prep_num(sec):
    T = sec["T"]
    sec["pct"] = sum(1 for t in T if t["t"] == "pct")
    sec["frac"] = None
    si = next((i for i, t in enumerate(T) if t["t"] == "slash" and i > 0 and T[i - 1]["t"] == "dig"), -1)
    if si > 0:
        a = si - 1
        while a > 0 and T[a - 1]["t"] == "dig":
            a -= 1
        b, den, dph = si + 1, "", []
        while b < len(T) and (T[b]["t"] == "dig" or (T[b]["t"] == "lit" and re.fullmatch(r"\d+", T[b]["v"]))):
            den += T[b]["v"]
            dph.append(b)
            b += 1
        if dph:
            fixed = bool(re.fullmatch(r"[1-9]\d*", den)) and T[si + 1]["t"] == "lit"
            sec["frac"] = {"num": list(range(a, si)), "slash": si, "den": dph, "fixed": int(den) if fixed else 0, "w": len(dph),
                           "ip": [k for k, t in enumerate(T) if t["t"] == "dig" and k < a]}
            sec["scale"] = 0
            return
    ei = next((i for i, t in enumerate(T) if t["t"] == "exp"), -1)
    end = len(T) if ei < 0 else ei
    di = -1
    for i in range(end):
        if T[i]["t"] == "dot":
            if di < 0:
                di = i
            else:
                T[i] = {"t": "lit", "v": ".", "r": "."}
    int_end = end if di < 0 else di
    ip, fp, ep = [], [], []
    for i, t in enumerate(T):
        if t["t"] == "dig":
            (ip if i < int_end else fp if i < end else ep).append(i)
    last = max(ip[-1] if ip else -1, fp[-1] if fp else -1)
    group, scale = False, 0
    for i in range(end):
        if T[i]["t"] != "comma":
            continue
        if i < int_end and ip and ip[0] < i < ip[-1]:
            T[i] = {"t": "grp", "r": ","}
            group = True
        elif last >= 0 and i > last and all(t["t"] in ("scl", "dot") for t in T[last + 1:i]):
            T[i] = {"t": "scl", "r": ","}
            scale += 1
        else:
            T[i] = {"t": "lit", "v": ",", "r": ","}
    sec.update(ip=ip, fp=fp, ep=ep, di=di, ei=ei, group=group, scale=scale)


_cache = {}


def compile_fmt(code):
    code = "" if code is None else str(code)
    c = _cache.get(code)
    if c:
        return c
    key, code = code, excel_code(code)  # Excel 이 내보낸 파일에서 보일 꼴로 그린다(to_excel 이 바꾸는 것 가운데 표시가 달라지는 것 - 소문자 e 지수 · General 로 떨어지는 코드) · 캐시는 원래 코드로
    secs = [_parse_section(s) for s in _split_sections(code)[:4]]
    if code == "" or code.lower() == "general":
        secs = []
    text, nums = None, secs
    if len(secs) == 4:
        text, nums = secs[3], secs[:3]
    elif secs and secs[-1]["at"]:
        text, nums = secs[-1], secs[:-1]
    c = {"nums": nums, "text": text, "date": any(s["date"] for s in nums)}
    if len(_cache) > 2000:
        _cache.clear()
    _cache[key] = c
    return c


def excel_code(code):
    """그리기 전 정규화(nexa-numfmt.js excelCode 와 같다) - to_excel 이 General 로 떨어뜨리는 코드는 General · 지수의 소문자 e 는 E."""
    if not code or code.lower() == "general":
        return code
    if to_excel(code) == "General":
        return "General"
    out, q, b = [], False, False
    for i, ch in enumerate(code):
        if q:
            q = ch != '"'
        elif b:
            b = ch != "]"
        elif ch == '"':
            q = True
        elif ch == "[":
            b = True
        elif ch == "e" and code[i + 1:i + 2] in ("+", "-") and i and code[i - 1] in "0#?." and (i < 2 or code[i - 2] not in "\\_*"):
            ch = "E"
        out.append(ch)
    return "".join(out)


# ---------------------------------------------------------------- 그리기
def _test(cond, v):
    op, x = cond
    return {"<": v < x, "<=": v <= x, ">": v > x, ">=": v >= x, "=": v == x}.get(op, v != x)


def _pick(nums, v):
    L = len(nums)
    if not L:
        return None
    s0 = nums[0]
    if s0["cond"]:
        if _test(s0["cond"], v):
            return 0
    elif L == 1 or (L == 2 and v >= 0) or v > 0:
        return 0
    if L < 2:
        return None
    s1 = nums[1]
    if s1["cond"]:
        if _test(s1["cond"], v):
            return 1
    elif v < 0 or (L == 2 and s0["cond"]):
        return 1
    return None if L < 3 else 2


def _fill_int(T, ph, ds, out):
    j = len(ds)
    for k in range(len(ph) - 1, -1, -1):
        if k == 0:
            s, j = ds[:j], 0
        else:
            s = ds[j - 1] if j > 0 else ""
            if j > 0:
                j -= 1
        if s == "":
            p = T[ph[k]]["v"]
            s = "0" if p == "0" else " " if p == "?" else ""
        out[ph[k]] = s


def _group_int(ph, out):
    D = sum(1 for k in ph for ch in out[k] if "0" <= ch <= "9")
    e = 0
    for k in ph:
        s = ""
        for ch in out[k]:
            s += ch
            if "0" <= ch <= "9":
                e += 1
                r = D - e
                if r > 0 and r % 3 == 0:
                    s += ","
        out[k] = s


def _fill_dec(T, ph, ds, out):
    trim = True
    for k in range(len(ph) - 1, -1, -1):
        p, c = T[ph[k]]["v"], ds[k]
        if trim and c == "0" and p != "0":
            out[ph[k]] = " " if p == "?" else ""
            continue
        trim = False
        out[ph[k]] = c


def _render_num(sec, x):
    T = sec["T"]
    out = [None] * len(T)
    if sec["pct"]:
        x *= float(100 ** sec["pct"])
    if sec.get("scale"):
        x /= float(1000 ** sec["scale"])
    if sec["frac"]:
        return _render_frac(sec, x, out)
    ip, fp = sec["ip"], sec["fp"]
    nd = len(fp)
    E = None
    if sec["ei"] >= 0:
        ni = len(ip)
        eng = ni > 1 and any(T[k]["v"] == "#" for k in ip)
        if x == 0:
            I, F, E = "0", "0" * nd, 0
        else:
            d, e = _sci(x, 15)

            def exp_of(ee):
                return (ee // ni) * ni if eng else ee + (1 if ni == 0 else 0)  # 정수부가 0 만이면 정수 한 자리 + 앞 0 채움(Excel 실측 00.00E+00 → 01.23E+04)
            E = exp_of(e)
            I, F = _round_dec(*_plain(d, e - E), nd)
            lim = ni if eng else 1 - (1 if ni == 0 else 0)
            if (0 if I == "0" else len(I)) > lim:
                E = exp_of(e + 1)
                I, F = _round_dec(*_plain(d, e - E), nd)
    else:
        I, F = _round_dec(*_dec(x), nd)
    ids = "" if I == "0" else I
    if ip:
        _fill_int(T, ip, ids, out)
        if sec["group"]:
            _group_int(ip, out)
    if nd:
        _fill_dec(T, fp, F, out)
    if E is not None:
        ep = sec["ep"]
        ea = str(abs(E))
        w = sum(1 for k in ep if T[k]["v"] == "0")
        s = "0" * (w - len(ea)) + ea if len(ea) < w else ea
        for i, k in enumerate(ep):
            out[k] = s if i == 0 else ""
        r0 = T[sec["ei"]]["r"]
        out[sec["ei"]] = r0[0] + ("-" if E < 0 else "+" if r0[1] == "+" else "")
    r = []
    for i, t in enumerate(T):
        if out[i] is not None:
            r.append(out[i])
        elif t["t"] == "dot":
            r.append(("" if ip else ids) + ".")
        elif t["t"] == "lit":
            r.append(t["v"])
        elif t["t"] == "pct":
            r.append("%")
        elif t["t"] in ("grp", "scl"):
            pass
        else:
            r.append(t["r"])
    r = "".join(r)
    if not ip and sec["di"] < 0 and ids and (fp or sec["ep"]):
        r = ids + r
    return r


def _render_frac(sec, x, out):
    T, f = sec["T"], sec["frac"]
    has_i = len(f["ip"]) > 0
    I, rest = 0, x
    if has_i:
        I = math.floor(x)
        rest = x - I
    if f["fixed"]:
        d = f["fixed"]
        n = math.floor(rest * d + 0.5)
    else:
        max_d = 10 ** f["w"] - 1  # 연분수 수렴 분수 가운데 분모가 자리 수 안인 마지막 것(Excel 실측 π # ??/?? → 3 1/7 - 가장 가까운 14/99 가 아니다)
        n, d, h0, h1, k0, k1, y = 0, 1, 0, 1, 1, 0, rest
        for _ in range(64):
            a = math.floor(y)
            h2, k2 = a * h1 + h0, a * k1 + k0
            if k2 > max_d:
                break
            n, d, h0, h1, k0, k1 = h2, k2, h1, h2, k1, k2
            if y - a < 1e-12:
                break
            y = 1 / (y - a)
    if has_i and n >= d:
        I += 1
        n -= d
    blank = has_i and n == 0
    if has_i:
        _fill_int(T, f["ip"], ("0" if blank else "") if I == 0 else _dec(float(I))[0], out)
    if blank:
        w = len(f["num"]) + 1 + f["w"]
        for i, k in enumerate(f["num"]):
            out[k] = " " * w if i == 0 else ""
        out[f["slash"]] = ""
        for k in f["den"]:
            out[k] = ""
    else:
        _fill_int(T, f["num"], str(n), out)
        if f["fixed"]:
            for i, k in enumerate(f["den"]):
                out[k] = str(d) if i == 0 else ""
        else:
            ds = str(d)
            for i, k in enumerate(f["den"]):
                p = T[k]["v"]
                out[k] = ds[i] if i < len(ds) else " " if p == "?" else "0" if p == "0" else ""
            if len(ds) > len(f["den"]):
                out[f["den"][-1]] += ds[len(f["den"]):]
    r = []
    for i, t in enumerate(T):
        r.append(out[i] if out[i] is not None else t["v"] if t["t"] == "lit" else "%" if t["t"] == "pct" else "/" if t["t"] == "slash" else t["r"])
    return "".join(r)


def _p2(x):
    return ("0" if x < 10 else "") + str(x)


def ymd(day):
    """날짜 일련번호(정수) → (년, 월, 일) - 계산 엔진(sheet_calc.py DAY0 · sheetcalc.js)과 같은 기준일 1899-12-30 · 1900 윤년 버그 미적용(0.26.20).
    일련번호 61 이상은 엑셀과 같고, 60(엑셀 1900-02-29)과 그 앞은 엑셀보다 하루 앞 날짜다."""
    z = day - 25569 + 719468
    era = z // 146097
    doe = z - era * 146097
    yoe = (doe - doe // 1460 + doe // 36524 - doe // 146096) // 365
    doy = doe - (365 * yoe + yoe // 4 - yoe // 100)
    mp = (5 * doy + 2) // 153
    d = doy - (153 * mp + 2) // 5 + 1
    m = mp + 3 if mp < 10 else mp - 9
    return yoe + era * 400 + (1 if m <= 2 else 0), m, d


def _render_date(sec, x):
    if not (x >= 0) or x >= MAXDAY:
        return None
    k = sec["sub"]
    unit = 10 ** k
    ticks = math.floor(x * 86400 * unit + 0.5)
    tot = ticks // unit
    sub = ticks - tot * unit
    day = tot // 86400
    tod = tot - day * 86400
    H, Mi, Sx = tod // 3600, (tod // 60) % 60, tod % 60
    Y, M, D = ymd(day)
    wd = (day + 6) % 7
    r = []
    for t in sec["T"]:
        tt = t["t"]
        if tt == "y":
            r.append(_p2(Y % 100) if t["n"] <= 2 else str(Y))
        elif tt == "m":
            n = t["n"]
            r.append(str(M) if n == 1 else _p2(M) if n == 2 else MON[M - 1][:3] if n == 3 else MON[M - 1][0] if n == 5 else MON[M - 1])
        elif tt == "mi":
            r.append(str(Mi) if t["n"] == 1 else _p2(Mi))
        elif tt == "d":
            n = t["n"]
            r.append(str(D) if n == 1 else _p2(D) if n == 2 else (KDAY[wd] + ("요일" if n >= 4 else "")) if sec.get("ko") else WDAY[wd][:3] if n == 3 else WDAY[wd])
        elif tt == "h":
            h = (H % 12 or 12) if sec["ap"] else H
            r.append(str(h) if t["n"] == 1 else _p2(h))
        elif tt == "s":
            r.append(str(Sx) if t["n"] == 1 else _p2(Sx))
        elif tt == "sub":
            r.append("." + str(sub).rjust(k, "0")[:t["n"]])
        elif tt in ("eh", "em", "es"):
            v = str(tot // 3600 if tt == "eh" else tot // 60 if tt == "em" else tot)
            r.append("0" * (t["n"] - len(v)) + v if len(v) < t["n"] else v)
        elif tt == "ap":
            pm = H >= 12
            if t["k"] == 0:
                r.append("오후" if pm else "오전")
            elif t["k"] == 5:
                r.append(("오후" if pm else "오전") if sec.get("ko") else t["r"][3:5] if pm else t["r"][0:2])
            else:
                r.append(t["r"][2] if pm else t["r"][0])
        elif tt == "wk":
            r.append(KDAY[wd] + ("요일" if t["n"] >= 4 else ""))
        elif tt == "lit":
            r.append(t["v"])
        else:
            r.append(t["r"])
    return "".join(r)


def _render_gen(sec, x):
    return "".join(general(x) if t["t"] == "gen" else t["v"] if t["t"] == "lit" else t["r"] for t in sec["T"])


def _render_text(sec, s):
    return "".join(s if t["t"] == "at" else t["v"] if t["t"] == "lit" else t["r"] for t in sec["T"])


def format(v, code):  # noqa: A001 - nexa-numfmt.js format 과 같은 이름
    if v is None or v == "":
        return {"text": "", "color": None}
    if isinstance(v, bool):  # 논리값 - 글 구역(@)이 있으면 그 구역으로(Excel 실측 "x"@ → xTRUE)
        t = compile_fmt(code)["text"]
        return {"text": _render_text(t, "TRUE" if v else "FALSE"), "color": t["color"]} if t else {"text": "TRUE" if v else "FALSE", "color": None}
    if hasattr(v, "code"):
        return {"text": str(v.code), "color": None}
    c = compile_fmt(code)
    if isinstance(v, str):
        t = c["text"]
        return {"text": _render_text(t, v), "color": t["color"]} if t else {"text": v, "color": None}
    if not isinstance(v, (int, float)):
        return {"text": str(v), "color": None}
    v = float(v)
    if not math.isfinite(v):
        return {"text": "#NUM!", "color": None}
    i = _pick(c["nums"], v)
    if i is None:
        return {"text": general(v), "color": None}
    sec = c["nums"][i]
    cd = sec["cond"]  # 부호를 떼는 구역 = 조건 없는 형식의 둘째 구역 · 조건이 음수만 받는 구역([<0] · [<=-1]) - 그 밖의 조건 형식은 음수에 -(Excel 실측 [>=100]"big";"small" → -small · [<=100]0 → -5 · [<0]"neg" → neg)
    hide = (i == 1 and not any(s["cond"] for s in c["nums"])) or bool(cd and ((cd[0] == "<" and cd[1] <= 0) or (cd[0] == "<=" and cd[1] < 0)))
    x = abs(v)
    neg = v < 0 and not hide and not _rounds_zero(sec, x)  # 0 으로 반올림된 음수는 부호 없음(Excel 실측 0 → -0.4 = 0)
    if sec["empty"]:
        return {"text": "", "color": sec["color"]}
    if sec["date"]:
        t = _render_date(sec, -x if neg else x)
        return {"text": "####", "color": sec["color"], "bad": True} if t is None else {"text": t, "color": sec["color"]}
    body = _render_gen(sec, x) if sec["gen"] else _render_text(sec, general(x)) if sec["at"] else _render_num(sec, x)
    return {"text": ("-" if neg else "") + body, "color": sec["color"]}


def _rounds_zero(sec, x):
    """보이는 숫자가 0 인가(소수 자리에서 반올림) - 날짜 · 지수 · 분수 · 일반 구역은 아니라고 본다."""
    if sec["date"] or sec["gen"] or sec["at"] or sec.get("frac") or sec.get("ei", -1) >= 0 or "fp" not in sec:
        return False
    if sec.get("pct"):
        x *= float(100 ** sec["pct"])
    if sec.get("scale"):
        x /= float(1000 ** sec["scale"])
    I, F = _round_dec(*_dec(x), len(sec["fp"]))
    return I == "0" and not F.strip("0")


def text(v, code):
    return format(v, code)["text"]


XL_COLORS = {"검정": "Black", "파랑": "Blue", "녹청": "Cyan", "녹색": "Green", "자홍": "Magenta", "빨강": "Red", "흰색": "White", "노랑": "Yellow"}
_HANGUL = re.compile(r"[\u1100-\u11ff\u3131-\u318e\uac00-\ud7a3]+")


def to_excel(code, warn=None):
    """편집기 형식 코드 → Excel 이 파일에서 받는 꼴(내보내기 전용 · 화면 표시는 같다 - 실측 거부 14건, office-live-1221 a_report2).
    한국어 색 [빨강] → [Red] · [색N] → [ColorN] · 오전/오후 → AM/PM(구역 앞에 [$-412] - 엔진은 412 의 AM/PM 을 오전/오후로 그린다) · 지수 e+ → E+ ·
    따옴표 없는 한글(원 · 년 · 시 …) → "원" · [$원](로캘 없는 통화 기호) → "원". 고칠 수 없는 꼴(%% 잇달음)은 General + warn 에 한 줄."""
    if not isinstance(code, str) or not code or code.lower() == "general":
        return code
    out_secs = []
    for sec in _split_sections(code):
        o, i, n, ko = [], 0, len(sec), False
        while i < n:
            ch = sec[i]
            if ch == '"':
                j = sec.find('"', i + 1)
                j = n - 1 if j < 0 else j
                o.append(sec[i:j + 1])
                i = j + 1
                continue
            if ch in "\\_*" and i + 1 < n:
                o.append(sec[i:i + 2])
                i += 2
                continue
            if ch == "[":
                j = sec.find("]", i)
                j = n - 1 if j < 0 else j
                b = sec[i + 1:j]
                m = re.fullmatch(r"색\s*(\d+)", b.strip())
                if b.strip() in XL_COLORS:
                    o.append("[" + XL_COLORS[b.strip()] + "]")
                elif m:
                    o.append(f"[Color{m.group(1)}]")
                elif b[:1] == "$" and "-" not in b and _HANGUL.search(b):
                    o.append('"' + b[1:].replace('"', "") + '"')
                else:
                    o.append(sec[i:j + 1])
                i = j + 1
                continue
            if sec.startswith("오전/오후", i):
                o.append("AM/PM")
                ko = True
                i += 5
                continue
            if ch == "e" and sec[i + 1:i + 2] in ("+", "-") and i and sec[i - 1] in "0#?.":
                o.append("E")
                i += 1
                continue
            m = _HANGUL.match(sec, i)
            if m:
                o.append('"' + m.group(0) + '"')
                i = m.end()
                continue
            o.append(ch)
            i += 1
        s = "".join(o)
        if ko and not re.search(r"\[\$[^\]]*-[^\]]*\]", s):
            s = "[$-412]" + s
        if re.search(r"%%", re.sub(r'"[^"]*"', "", s)):
            if warn is not None:
                warn.append(f"표시 형식 {code} 는 Excel 이 받지 않는 꼴(%% 잇달음)이라 General 로 내보냈다")
            return "General"
        out_secs.append(s)
    return ";".join(out_secs)


def is_date(code):
    return compile_fmt(code)["date"]


def builtin(fid):
    return BUILTIN.get(fid)
