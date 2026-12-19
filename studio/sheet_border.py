#!/usr/bin/env python3
"""시트 칸 테두리(셀 키 bd)의 겹침 접기 · 병합 칸 정리 - XLSX 가져오기(sheet_import)가 쓴다. 화면 쪽 같은 규칙 = sheetborder.js fold.

Excel 은 '모든 테두리'를 칸마다 네 변에 써서 맞닿은 변이 두 칸에 겹쳐 들어온다. 이 엔진은 한 변을 소유 칸 한 곳에만 둔다(sheetborder.js plan):
  fold(boxes) - 칸 상자 [{r, c, rs, cs, bd}] 에서 위 칸의 b 와 아래 칸의 t(왼 칸의 r 과 오른 칸의 l)가 둘 다 있으면 하나만 남긴다 -
    굵은 쪽(그리기 규칙 win 과 같다) · 같으면 위·왼쪽 칸의 b · r. 지우는 쪽 변이 남기는 쪽 변의 줄 안에 다 들 때만 지운다(병합 칸이 더 길면 남긴다).
  merged(cells, merges) - 병합 안 가려진 칸의 bd 는 버리고 왼쪽 위 칸의 bd 를 병합 바깥 변으로(위 · 왼쪽 = 왼쪽 위 칸 · 아래 = 왼쪽 아래 칸 · 오른쪽 = 오른쪽 위 칸 - 없으면 왼쪽 위 칸의 그 변).
  fold_tab(tab) - 둘을 차례로(가져온 탭 하나).
공용 사례 = tests/sheet_border_fold_cases.json(sheet_border_check.js 와 sheet_border_xlsx_test.py 가 같이 읽는다).
"""
import re

SIDES = ("t", "r", "b", "l")
_REF = re.compile(r"^\$?([A-Za-z]{1,3})\$?([1-9][0-9]*)$")


def _rc(ref):
    m = _REF.match(str(ref or "").strip())
    if not m:
        return None
    c = 0
    for ch in m.group(1).upper():
        c = c * 26 + ord(ch) - 64
    return int(m.group(2)) - 1, c - 1


def _ref(r, c):
    s, c = "", c + 1
    while c > 0:
        c, m = divmod(c - 1, 26)
        s = chr(65 + m) + s
    return f"{s}{r + 1}"


def _expand(bd):
    if bd is None or bd is False:
        return {}
    if isinstance(bd, dict):
        return dict(bd)
    return {k: bd for k in SIDES}


def pack(o):
    """변 표 → 저장 꼴(sheetborder.js pack 과 같다) - 없으면 None · 네 변이 같은 글이면 글 하나"""
    ks = [k for k in SIDES if o.get(k) not in (None, False, "")]
    if not ks:
        return None
    if len(ks) == 4 and all(isinstance(o[k], str) and o[k] == o["t"] for k in ks):
        return o["t"]
    return {k: o[k] for k in ks}


def width(v):
    """변 값의 굵기(pt) - 색 글 = 0.75 · 객체 = w(없으면 0.75)"""
    if isinstance(v, dict):
        w = v.get("w")
        return float(w) if isinstance(w, (int, float)) and not isinstance(w, bool) and w > 0 else 0.75
    return 0.75


def fold(boxes):
    """칸 상자 [{r, c, rs?, cs?, bd}] 의 겹친 변을 접는다(제자리 - bd 가 비면 None)"""
    at = {}
    for i, b in enumerate(boxes):
        b.setdefault("rs", 1)
        b.setdefault("cs", 1)
        for r in range(b["r"], b["r"] + b["rs"]):
            for c in range(b["c"], b["c"] + b["cs"]):
                at[(r, c)] = i
    sd = [_expand(b.get("bd")) for b in boxes]
    for i, u in enumerate(boxes):
        for s, o, step in (("b", "t", "row"), ("r", "l", "col")):
            if not sd[i].get(s):
                continue
            if step == "row":
                line = [(u["r"] + u["rs"], c) for c in range(u["c"], u["c"] + u["cs"])]
                span = (u["c"], u["c"] + u["cs"])
            else:
                line = [(r, u["c"] + u["cs"]) for r in range(u["r"], u["r"] + u["rs"])]
                span = (u["r"], u["r"] + u["rs"])
            seen = []
            for p in line:
                j = at.get(p)
                if j is None or j == i or j in seen:
                    continue
                seen.append(j)
                if not sd[j].get(o) or not sd[i].get(s):
                    continue
                n = boxes[j]
                nspan = (n["c"], n["c"] + n["cs"]) if step == "row" else (n["r"], n["r"] + n["rs"])
                if width(sd[i][s]) >= width(sd[j][o]):
                    if span[0] <= nspan[0] and nspan[1] <= span[1]:
                        del sd[j][o]
                elif nspan[0] <= span[0] and span[1] <= nspan[1]:
                    del sd[i][s]
    for b, o in zip(boxes, sd):
        b["bd"] = pack(o)
    return boxes


def _set_bd(cells, k, bd):
    c = cells.get(k)
    o = dict(c) if isinstance(c, dict) else ({} if c is None else {"v": c})
    if bd is None:
        o.pop("bd", None)
    else:
        o["bd"] = bd
    if not o:
        cells.pop(k, None)
    elif list(o) == ["v"]:
        cells[k] = o["v"]
    else:
        cells[k] = o


def _bd_of(cells, r, c):
    v = cells.get(_ref(r, c))
    return v.get("bd") if isinstance(v, dict) else None


def merged(cells, merges):
    """병합 칸 bd 정리(제자리) → [(r1, c1, r2, c2)] 병합 목록"""
    out = []
    for m in merges or []:
        a, _, b = str(m).partition(":")
        p, q = _rc(a), _rc(b or a)
        if not p or not q:
            continue
        r1, c1, r2, c2 = min(p[0], q[0]), min(p[1], q[1]), max(p[0], q[0]), max(p[1], q[1])
        out.append((r1, c1, r2, c2))
        if r1 == r2 and c1 == c2:
            continue
        a0 = _expand(_bd_of(cells, r1, c1))
        edge = {"t": a0.get("t"), "l": a0.get("l"),
                "b": _expand(_bd_of(cells, r2, c1)).get("b") or a0.get("b"), "r": _expand(_bd_of(cells, r1, c2)).get("r") or a0.get("r")}
        had = any(_bd_of(cells, r, c) is not None for r in range(r1, r2 + 1) for c in range(c1, c2 + 1))
        for r in range(r1, r2 + 1):
            for c in range(c1, c2 + 1):
                if (r, c) != (r1, c1) and _bd_of(cells, r, c) is not None:
                    _set_bd(cells, _ref(r, c), None)
        if had:
            _set_bd(cells, _ref(r1, c1), pack(edge))
    return out


def fold_tab(tab):
    """가져온 탭 하나 - 병합 칸 정리 뒤 겹친 변 접기(제자리)"""
    cells = tab.get("cells") or {}
    ms = merged(cells, tab.get("merges"))
    cover = {}
    for (r1, c1, r2, c2) in ms:
        for r in range(r1, r2 + 1):
            for c in range(c1, c2 + 1):
                cover[(r, c)] = (r1, c1, r2, c2)
    boxes = []
    for k, v in list(cells.items()):
        if not isinstance(v, dict) or v.get("bd") is None:
            continue
        p = _rc(k)
        if not p:
            continue
        m = cover.get(p)
        if m and (m[0], m[1]) != p:
            continue
        boxes.append({"r": p[0], "c": p[1], "rs": m[2] - m[0] + 1 if m else 1, "cs": m[3] - m[1] + 1 if m else 1, "bd": v["bd"], "k": k})
    before = [b["bd"] for b in boxes]
    fold(boxes)
    for b, old in zip(boxes, before):
        if b["bd"] != old:
            _set_bd(cells, b["k"], b["bd"])
    return tab
