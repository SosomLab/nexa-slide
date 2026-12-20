# -*- coding: utf-8 -*-
"""시트 구조 작업(행·열 삽입·삭제) - 동시 편집 3-2(docs/collab.md). 화면 sheet.js 의 shiftAxis 와 같은 규칙.

    apply(doc, ops)          문서 사본에 구조 작업들을 차례로 - ops = [{op: insertRows|deleteRows|insertCols|deleteCols, tab, at, n}]
                             셀 단위(엑셀 삽입… · 삭제…의 셀 밀기 · 당기기) = {op: insertCellsDown|deleteCellsUp|insertCellsRight|deleteCellsLeft, tab, at, n, lo, hi} - shift_cells
    shift(doc, tab, axis, at, n)  탭 하나의 행("r")·열("c")을 at 부터 n 칸(음수 = 삭제) 옮긴다(문서를 고친다)

옮기는 것: 셀 키 · 병합 셀 · 행 높이(rows)·열 너비(cols) · 틀 고정 · 화면 크기(size) · 모든 탭의 수식 참조(같은 탭의 이름 없는 참조,
다른 탭의 '이름!' 참조 - 칸·범위·열 전체 A:C·행 전체 3:5·넘친 범위 H2#). 지워진 칸을 가리키던 참조는 #REF!.

병합 저장에서 쓰는 곳: 시트 화면이 행·열을 넣거나 지운 저장에 __struct 를 붙이면, 서버가 기준본과 지금 파일 둘 다에 같은 작업을 먼저
적용한 뒤 셀 병합한다 - 한쪽이 행을 넣는 사이 다른 쪽이 고친 아래 셀이 엉뚱한 칸에 들어가지 않게."""
import copy
import re

import sheet_calc

OPS = {"insertRows": ("r", 1), "deleteRows": ("r", -1), "insertCols": ("c", 1), "deleteCols": ("c", -1)}
col_index, col_name = sheet_calc.col_index, sheet_calc.col_name
END = re.compile(r"^(\$?)([A-Za-z]{1,3})?(\$?)(\d+)?$")


def key(r, c):
    return f"{col_name(c)}{r + 1}"


def _ref(k):
    m = re.fullmatch(r"([A-Za-z]{1,3})(\d+)", k or "")
    return (int(m.group(2)) - 1, col_index(m.group(1))) if m else None


def _range(s):
    a, _, b = str(s or "").partition(":")
    p, q = _ref(a), _ref(b or a)
    if not p or not q:
        return None
    return {"r1": min(p[0], q[0]), "c1": min(p[1], q[1]), "r2": max(p[0], q[0]), "c2": max(p[1], q[1])}


def _range_name(g):
    a, b = key(g["r1"], g["c1"]), key(g["r2"], g["c2"])
    return a if a == b else f"{a}:{b}"


def shift(doc, tab, axis, at, n):
    sheets = [t for t in doc.get("sheets") or [] if isinstance(t, dict)]
    sh = next((t for t in sheets if t.get("id") == tab), None)
    if sh is None or not n:
        return doc
    dele, cnt = n < 0, abs(n)
    end = at + cnt - 1

    def mv(v):  # 끝점 하나(행 또는 열 번호) → 새 번호(지워지면 None)
        if not dele:
            return v + cnt if v >= at else v
        if v > end:
            return v - cnt
        return None if v >= at else v

    def mv_range(a, b):  # (시작, 끝) → 새 (시작, 끝) - 통째로 지워지면 None, 삭제가 범위 안이면 줄어든다
        if dele:
            if a >= at and b <= end:
                return None
            na = a - cnt if a > end else at if a >= at else a
            nb = b - cnt if b > end else at - 1 if b >= at else b
            return na, nb
        return (a + cnt if a >= at else a), (b + cnt if b >= at else b)
    ri = 0 if axis == "r" else 1
    cells = {}
    for k, raw in (sh.get("cells") or {}).items():
        p = _ref(k)
        if not p:
            cells[k] = raw
            continue
        v = mv(p[ri])
        if v is None:
            continue
        cells[key(v, p[1]) if axis == "r" else key(p[0], v)] = raw
    sh["cells"] = cells
    for d in sh.get("drawings") or []:  # 그림·도형의 고정 칸 - 칸과 같이 옮긴다(화면 sheet.js shiftAxis 와 같은 규칙). 고정 칸이 지워지면 지운 자리에 붙인다
        if not isinstance(d, dict):
            continue
        p = _ref(str(d.get("at") or "A1"))
        if not p:
            continue
        v = mv(p[ri])
        if v is None:
            d["at"] = key(at, p[1]) if axis == "r" else key(p[0], at)
            d.pop("dy" if axis == "r" else "dx", None)
        else:
            d["at"] = key(v, p[1]) if axis == "r" else key(p[0], v)
    if sh.get("merges"):
        out = []
        for m in sh["merges"]:
            g = _range(m)
            if not g:
                continue
            a, b = (g["r1"], g["r2"]) if axis == "r" else (g["c1"], g["c2"])
            nr = mv_range(a, b)
            if not nr:
                continue
            g = {**g, **({"r1": nr[0], "r2": nr[1]} if axis == "r" else {"c1": nr[0], "c2": nr[1]})}
            if g["r1"] != g["r2"] or g["c1"] != g["c2"]:
                out.append(_range_name(g))
        if out:
            sh["merges"] = out
        else:
            sh.pop("merges", None)
    if axis == "r" and isinstance(sh.get("rows"), dict):
        sh["rows"] = {str(v + 1): x for k, x in sh["rows"].items() if str(k).isdigit() for v in [mv(int(k) - 1)] if v is not None}
    if axis == "c" and isinstance(sh.get("cols"), dict):
        sh["cols"] = {col_name(v): x for k, x in sh["cols"].items() if re.fullmatch(r"[A-Za-z]{1,3}", str(k)) for v in [mv(col_index(k))] if v is not None}
    if sh.get("freeze"):
        f = _ref(sh["freeze"])
        if f:
            v = f[ri]
            if v > at:
                nv = max(at, v - cnt) if dele else v + cnt
                sh["freeze"] = key(nv, f[1]) if axis == "r" else key(f[0], nv)
    flt = sh.get("filter")
    if isinstance(flt, dict):  # 필터(엑셀 자동 필터) - 범위·가린 행·열 조건 - sheet.js shiftAxis 와 같다
        g = _range(flt.get("ref") or "")
        nr = mv_range(*((g["r1"], g["r2"]) if axis == "r" else (g["c1"], g["c2"]))) if g else None
        if not nr:
            sh.pop("filter", None)
        else:
            flt["ref"] = _range_name({**g, **({"r1": nr[0], "r2": nr[1]} if axis == "r" else {"c1": nr[0], "c2": nr[1]})})
            if axis == "r" and isinstance(flt.get("rows"), list):
                flt["rows"] = [str(v + 1) for k in flt["rows"] if str(k).isdigit() for v in [mv(int(k) - 1)] if v is not None]
                if not flt["rows"]:
                    flt.pop("rows")
            if axis == "c" and isinstance(flt.get("cols"), dict):
                flt["cols"] = {col_name(v): x for k, x in flt["cols"].items() if re.fullmatch(r"[A-Za-z]{1,3}", str(k)) for v in [mv(col_index(k))] if v is not None}
                if not flt["cols"]:
                    flt.pop("cols")
    _shift_more(sh, axis, at, cnt, dele, mv, mv_range, lambda f: _rewrite(f, lambda nm: True if nm is None else nm.lower() == str(sh.get("name") or "").lower(), axis, mv, mv_range))
    if isinstance(sh.get("size"), dict):
        k2 = "rows" if axis == "r" else "cols"
        if sh["size"].get(k2):
            sh["size"] = {**sh["size"], k2: max(1, int(sh["size"][k2]) + n)}
    name = str(sh.get("name") or "")
    for s2 in sheets:  # 수식 참조 - 이 탭을 가리키는 참조
        for k, raw in (s2.get("cells") or {}).items():
            if isinstance(raw, dict) and isinstance(raw.get("f"), str) and raw["f"].startswith("="):
                raw["f"] = _rewrite(raw["f"], lambda nm: (s2 is sh) if nm is None else nm.lower() == name.lower(), axis, mv, mv_range)

    def name_def(v, own):  # 이름 정의 값("데이터!$B$2:$B$5" · "0.1" · "=…") - 이름 없는 참조는 own 탭(문서 이름이면 없음)
        if not isinstance(v, str) or not v:
            return v
        f = v if v.startswith("=") else "=" + v
        out = _rewrite(f, lambda nm: (own is sh) if nm is None else nm.lower() == name.lower(), axis, mv, mv_range)
        return out if v.startswith("=") else out[1:]
    # 이름 정의(엑셀 이름 관리자) - 문서 names(통합 문서 범위)·탭 names(시트 범위). 범위 안에 넣으면 늘고, 지운 칸만 가리키면 #REF!
    if isinstance(doc.get("names"), dict):
        doc["names"] = {k: name_def(v, None) for k, v in doc["names"].items()}
    for s2 in sheets:
        if isinstance(s2.get("names"), dict):
            s2["names"] = {k: name_def(v, s2) for k, v in s2["names"].items()}
    for s2 in sheets:  # 차트 데이터 범위(탭 drawings type chart · range) - 이름 정의와 같은 규칙(sheet.js shiftAxis 와 같다)
        for d in s2.get("drawings") or []:
            if isinstance(d, dict) and d.get("type") == "chart" and isinstance(d.get("range"), str) and d["range"]:
                d["range"] = name_def(d["range"], s2)
    return doc


def _shift_more(sh, axis, at, cnt, dele, mv, mv_range, rw):
    """숨긴 행·열 · 그룹(outline) · 페이지 설정(인쇄 영역 · 제목 행/열 · 쪽 나누기) · 조건부 서식 · 유효성 · 표 - sheet.js shiftAxis(shiftMore)와 같은 규칙.
    범위가 통째로 지워지면 그 항목을 뺀다 · 조건부 서식 수식 · 유효성 수식/원본은 이 탭 참조를 수식처럼 옮긴다."""
    is_r = axis == "r"
    idx_of = (lambda k: int(k) - 1 if str(k).isdigit() else None) if is_r else (lambda k: col_index(k) if re.fullmatch(r"[A-Za-z]{1,3}", str(k)) else None)
    name_of = (lambda i: str(i + 1)) if is_r else col_name

    def mv_key(k):  # 행 번호 "5" · 열 이름 "C" → 새 이름(지워지면 None · 모르는 꼴은 그대로)
        i = idx_of(k)
        if i is None:
            return k
        v = mv(i)
        return None if v is None else name_of(v)

    def mv_g(s):  # "A1:F30" → 새 글(통째로 지워지면 None)
        g = _range(str(s).replace("$", ""))
        if not g:
            return s
        nr = mv_range(*((g["r1"], g["r2"]) if is_r else (g["c1"], g["c2"])))
        return None if nr is None else _range_name({**g, **({"r1": nr[0], "r2": nr[1]} if is_r else {"c1": nr[0], "c2": nr[1]})})

    def mv_parts(s):  # "A1:A5 C1:C5" → 남은 조각(없으면 None)
        out = [p for p in (mv_g(x) for x in str(s or "").split()) if p]
        return " ".join(out) if out else None

    def rwv(v):  # 수식 글(= 없어도) → 이 탭 참조를 옮긴 글
        if not isinstance(v, str) or not v:
            return v
        out = rw(v if v.startswith("=") else "=" + v)
        return out if v.startswith("=") else out[1:]
    hk = "hiddenRows" if is_r else "hiddenCols"
    if isinstance(sh.get(hk), list):
        sh[hk] = [y for y in (mv_key(k) for k in sh[hk]) if y is not None]
        if not sh[hk]:
            sh.pop(hk)
    ol = sh.get("outline")
    if isinstance(ol, dict):
        lk, ck = ("rows", "closedRows") if is_r else ("cols", "closedCols")
        if isinstance(ol.get(lk), dict):
            ol[lk] = {y: v for k, v in ol[lk].items() for y in [mv_key(k)] if y is not None}
        if isinstance(ol.get(ck), list):
            ol[ck] = [y for y in (mv_key(k) for k in ol[ck]) if y is not None]
        for k in (lk, ck):
            if k in ol and not ol[k]:
                ol.pop(k)
        if not ol:
            sh.pop("outline")
    pr = sh.get("print")
    if isinstance(pr, dict):
        if pr.get("area"):
            a = mv_parts(pr["area"])
            if a:
                pr["area"] = a
            else:
                pr.pop("area")
        tk = "titleRows" if is_r else "titleCols"
        m = re.fullmatch(r"\$?(\d+):\$?(\d+)" if is_r else r"\$?([A-Za-z]{1,3}):\$?([A-Za-z]{1,3})", str(pr.get(tk) or ""))
        if m:
            a, b = idx_of(m.group(1)), idx_of(m.group(2))
            nr = mv_range(min(a, b), max(a, b))
            if nr is None:
                pr.pop(tk)
            else:
                pr[tk] = f"{name_of(nr[0])}:{name_of(nr[1])}"
        bk = "rows" if is_r else "cols"
        if isinstance(pr.get("breaks"), dict) and isinstance(pr["breaks"].get(bk), list):  # 쪽 나누기 = 이 줄 뒤(1부터) = 다음 쪽 첫 줄(0부터)
            pr["breaks"][bk] = [v for v in (mv(int(b)) if isinstance(b, (int, float)) and not isinstance(b, bool) else b for b in pr["breaks"][bk]) if v is not None]
            if not pr["breaks"][bk]:
                pr["breaks"].pop(bk)
            if not pr["breaks"]:
                pr.pop("breaks")
    if isinstance(sh.get("conds"), list):
        out = []
        for cd in sh["conds"]:
            if not isinstance(cd, dict):
                continue
            rg = mv_parts(cd.get("range"))
            if not rg:
                continue
            cd["range"] = rg
            if cd.get("type") == "formula":
                cd["value"] = rwv(cd.get("value"))
            out.append(cd)
        if out:
            sh["conds"] = out
        else:
            sh.pop("conds")
    if isinstance(sh.get("validations"), list):
        out = []
        for dv in sh["validations"]:
            if not isinstance(dv, dict):
                continue
            rg = mv_parts(dv.get("range"))
            if not rg:
                continue
            dv["range"] = rg
            for k in ("source", "v1", "v2"):
                if isinstance(dv.get(k), str):
                    dv[k] = rwv(dv[k])
            out.append(dv)
        if out:
            sh["validations"] = out
        else:
            sh.pop("validations")
    if isinstance(sh.get("tables"), list):
        out = []
        for tb in sh["tables"]:
            g = _range(str(tb.get("ref") or "")) if isinstance(tb, dict) else None
            if not g:
                if isinstance(tb, dict):
                    out.append(tb)
                continue
            a, b = (g["r1"], g["r2"]) if is_r else (g["c1"], g["c2"])
            nr = mv_range(a, b)
            if nr is None:
                continue
            tb["ref"] = _range_name({**g, **({"r1": nr[0], "r2": nr[1]} if is_r else {"c1": nr[0], "c2": nr[1]})})
            if not is_r and isinstance(tb.get("cols"), list):  # 열 이름 - 지운 열은 빼고 표 안에 넣은 열은 '열n'
                cols = [n for j, n in enumerate(tb["cols"]) if mv(g["c1"] + j) is not None]
                if not dele and g["c1"] < at <= g["c2"]:
                    seen = {str(n).lower() for n in cols}
                    new, k = [], 1
                    while len(new) < cnt:
                        nm = f"열{len(cols) + k}"
                        k += 1
                        if nm.lower() not in seen:
                            seen.add(nm.lower())
                            new.append(nm)
                    p = at - g["c1"]
                    cols = cols[:p] + new + cols[p:]
                tb["cols"] = cols
            out.append(tb)
        if out:
            sh["tables"] = out
        else:
            sh.pop("tables")


def _rewrite(f, targets, axis, mv, mv_range, span=None):
    """수식의 참조 중 이 탭을 가리키는 것만 옮긴다 - 글자("…")·함수 이름은 그대로. 읽지 못하는 수식은 그대로 둔다."""
    src, out, i, last = f[1:], [], 0, 0
    while i < len(src):
        m = sheet_calc.TOK.match(src, i)
        if not m or m.end() == i:
            return f
        g = m.groups()
        if g[3]:
            nm = g[2][:-1].strip("'").replace("''", "'") if g[2] else None
            if targets(nm):
                new = _move_ref(g[3], axis, mv, mv_range, span)
                s = m.start(4)
                out.append(src[last:s] + new)
                last = m.end(4)
        i = m.end()
        if g[3] and src[i:i + 1] == "#" and ":" not in g[3]:  # 넘친 범위 참조 H2# - '#' 는 참조 뒤에 붙은 표시(sheet_calc.tokenize 와 같다)
            i += 1
    return "=" + "".join(out) + src[last:]


def _move_ref(text, axis, mv, mv_range, span=None):
    parts = text.split(":")
    ends = []
    for p in parts:
        m = END.match(p)
        if not m:
            return text
        ends.append({"ca": m.group(1), "c": col_index(m.group(2)) if m.group(2) else None, "ra": m.group(3), "r": int(m.group(4)) - 1 if m.group(4) else None})
    idx = "r" if axis == "r" else "c"
    if any(e[idx] is None for e in ends):  # 열 전체(A:C)를 행 작업이 · 행 전체(3:5)를 열 작업이 - 그대로
        return text
    if span is not None:  # 셀 단위 밀기 · 당기기 - 직각 방향이 그 열(행) 범위 안에 통째로 든 참조만 옮긴다(엑셀과 같다)
        pi = "c" if axis == "r" else "r"
        if any(e[pi] is None or not span[0] <= e[pi] <= span[1] for e in ends):
            return text

    def fmt(e):
        return (f"{e['ca']}{col_name(e['c'])}" if e["c"] is not None else "") + (f"{e['ra']}{e['r'] + 1}" if e["r"] is not None else "")
    if len(ends) == 1:
        v = mv(ends[0][idx])
        if v is None:
            return "#REF!"
        ends[0][idx] = v
        return fmt(ends[0])
    nr = mv_range(ends[0][idx], ends[1][idx])
    if nr is None:
        return "#REF!"
    ends[0][idx], ends[1][idx] = nr
    return fmt(ends[0]) + ":" + fmt(ends[1])


CELL_OPS = {"insertCellsDown": ("r", 1), "deleteCellsUp": ("r", -1), "insertCellsRight": ("c", 1), "deleteCellsLeft": ("c", -1)}


def cell_block(sh, axis, at, lo, hi):
    """셀 단위 밀기 · 당기기(행 axis "r" = 그 열 lo..hi 의 at 행부터 아래쪽)를 막는 까닭 | None.
    병합 칸 · 표 · 조건부 서식 · 필터 범위가 움직이는 칸과 안 움직이는 칸에 걸치면 엑셀처럼 막는다(sheet.js cellBlock 과 같다)."""
    def straddle(g):
        a2, p1, p2 = (g["r2"], g["c1"], g["c2"]) if axis == "r" else (g["c2"], g["r1"], g["r2"])
        return a2 >= at and p2 >= lo and p1 <= hi and (p1 < lo or p2 > hi)
    for m in sh.get("merges") or []:
        g = _range(m)
        if g and straddle(g):
            return f"병합 칸({m})"
    for tb in sh.get("tables") or []:
        g = _range(str((tb or {}).get("ref") or "")) if isinstance(tb, dict) else None
        if g and straddle(g):
            return f"표({tb.get('name') or tb.get('ref')})"
    for cd in sh.get("conds") or []:
        for part in str((cd or {}).get("range") or "").split() if isinstance(cd, dict) else []:
            g = _range(part.replace("$", ""))
            if g and straddle(g):
                return f"조건부 서식({part})"
    flt = sh.get("filter")
    g = _range(str(flt.get("ref") or "")) if isinstance(flt, dict) else None
    if g and straddle(g):
        return f"필터({flt.get('ref')})"
    return None


def shift_cells(doc, tab, axis, at, n, lo, hi):
    """셀 단위 삽입(n > 0 = 아래로 · 오른쪽으로 밀기)·삭제(n < 0 = 위로 · 왼쪽으로 당기기) - 직각 방향 lo..hi(행 작업이면 열 번호) 안의 칸만.
    행·열 작업(shift)의 규칙을 그 범위 안으로 한정해 쓴다: 셀 키 · 병합 · 조건부 서식 · 유효성 · 표 · 필터(범위가 통째로 안에 든 것) · 모든 탭 수식 · 이름 정의 · 차트 범위(참조가 통째로 안에 든 것).
    행 높이 · 열 너비 · 숨김 · 그룹 · 틀 고정 · 그림 자리는 그대로(엑셀과 같다). 막힌 작업(cell_block)은 아무것도 하지 않는다. → 막은 까닭 | None"""
    sheets = [t for t in doc.get("sheets") or [] if isinstance(t, dict)]
    sh = next((t for t in sheets if t.get("id") == tab), None)
    if sh is None or not n or lo > hi:
        return None
    why = cell_block(sh, axis, at, lo, hi)
    if why:
        return why
    dele, cnt = n < 0, abs(n)
    end = at + cnt - 1

    def mv(v):
        if not dele:
            return v + cnt if v >= at else v
        if v > end:
            return v - cnt
        return None if v >= at else v

    def mv_range(a, b):
        if dele:
            if a >= at and b <= end:
                return None
            return (a - cnt if a > end else at if a >= at else a), (b - cnt if b > end else at - 1 if b >= at else b)
        return (a + cnt if a >= at else a), (b + cnt if b >= at else b)
    ri, pi = (0, 1) if axis == "r" else (1, 0)
    inside = lambda g: lo <= (g["c1"] if axis == "r" else g["r1"]) and (g["c2"] if axis == "r" else g["r2"]) <= hi  # noqa: E731

    def mv_g(text):  # "A1:B5" → 새 글 | None(통째로 지워짐) · 직각 방향이 범위 밖이면 그대로
        g = _range(str(text).replace("$", ""))
        if not g or not inside(g):
            return text
        nr = mv_range(*((g["r1"], g["r2"]) if axis == "r" else (g["c1"], g["c2"])))
        return None if nr is None else _range_name({**g, **({"r1": nr[0], "r2": nr[1]} if axis == "r" else {"c1": nr[0], "c2": nr[1]})})
    cells = {}
    for k, raw in (sh.get("cells") or {}).items():
        p = _ref(k)
        if not p or not lo <= p[pi] <= hi:
            cells[k] = raw
            continue
        v = mv(p[ri])
        if v is not None:
            cells[key(v, p[1]) if axis == "r" else key(p[0], v)] = raw
    sh["cells"] = cells
    if sh.get("merges"):
        out = []
        for m in sh["merges"]:
            nm = mv_g(m)
            g = _range(nm) if nm else None
            if g and (g["r1"] != g["r2"] or g["c1"] != g["c2"]):
                out.append(nm)
        if out:
            sh["merges"] = out
        else:
            sh.pop("merges", None)
    name = str(sh.get("name") or "")
    own = lambda f: _rewrite(f, lambda nm: True if nm is None else nm.lower() == name.lower(), axis, mv, mv_range, (lo, hi))  # noqa: E731
    for k in ("conds", "validations"):
        if isinstance(sh.get(k), list):
            out = []
            for it in sh[k]:
                if not isinstance(it, dict):
                    continue
                parts = [x for x in (mv_g(x) for x in str(it.get("range") or "").split()) if x]
                if not parts:
                    continue
                it["range"] = " ".join(parts)
                for f in (("value",) if k == "conds" and it.get("type") == "formula" else ("source", "v1", "v2") if k == "validations" else ()):
                    if isinstance(it.get(f), str) and it[f]:
                        v = it[f]
                        it[f] = own(v) if v.startswith("=") else own("=" + v)[1:]
                out.append(it)
            if out:
                sh[k] = out
            else:
                sh.pop(k)
    if isinstance(sh.get("tables"), list):
        out = []
        for tb in sh["tables"]:
            if isinstance(tb, dict) and tb.get("ref"):
                nr = mv_g(tb["ref"])
                if nr is None:
                    continue
                tb["ref"] = nr
            out.append(tb)
        if out:
            sh["tables"] = out
        else:
            sh.pop("tables")
    flt = sh.get("filter")
    if isinstance(flt, dict) and flt.get("ref"):
        nr = mv_g(flt["ref"])
        if nr is None:
            sh.pop("filter")
        else:
            flt["ref"] = nr
    for s2 in sheets:
        for k, raw in (s2.get("cells") or {}).items():
            if isinstance(raw, dict) and isinstance(raw.get("f"), str) and raw["f"].startswith("="):
                raw["f"] = _rewrite(raw["f"], lambda nm: (s2 is sh) if nm is None else nm.lower() == name.lower(), axis, mv, mv_range, (lo, hi))

    def name_def(v, own_tab):
        if not isinstance(v, str) or not v:
            return v
        out = _rewrite(v if v.startswith("=") else "=" + v, lambda nm: (own_tab is sh) if nm is None else nm.lower() == name.lower(), axis, mv, mv_range, (lo, hi))
        return out if v.startswith("=") else out[1:]
    if isinstance(doc.get("names"), dict):
        doc["names"] = {k: name_def(v, None) for k, v in doc["names"].items()}
    for s2 in sheets:
        if isinstance(s2.get("names"), dict):
            s2["names"] = {k: name_def(v, s2) for k, v in s2["names"].items()}
        for d in s2.get("drawings") or []:
            if isinstance(d, dict) and d.get("type") == "chart" and isinstance(d.get("range"), str) and d["range"]:
                d["range"] = name_def(d["range"], s2)
    return None


def apply(doc, ops):
    """문서 사본에 구조 작업들을 차례로. 모르는 작업·잘못된 값은 건너뛴다."""
    out = copy.deepcopy(doc)
    for o in ops or []:
        if isinstance(o, dict) and o.get("op") in CELL_OPS:  # 셀 단위 - {op, tab, at, n, lo, hi}(lo..hi = 직각 방향 번호)
            axis, sign = CELL_OPS[o["op"]]
            try:
                at, n, lo, hi = int(o.get("at")), int(o.get("n") or 1), int(o.get("lo")), int(o.get("hi"))
            except (TypeError, ValueError):
                continue
            if at >= 0 and n > 0 and 0 <= lo <= hi:
                shift_cells(out, o.get("tab"), axis, at, sign * n, lo, hi)
            continue
        if not isinstance(o, dict) or o.get("op") not in OPS:
            continue
        axis, sign = OPS[o["op"]]
        try:
            at, n = int(o.get("at")), int(o.get("n") or 1)
        except (TypeError, ValueError):
            continue
        if at < 0 or n <= 0:
            continue
        shift(out, o.get("tab"), axis, at, sign * n)
    return out
