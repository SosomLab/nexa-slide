# -*- coding: utf-8 -*-
"""작업 저장 빠른 길(0.26.76) 동일성 시험 - 서버·파일 없이 메모리 안에서만.
    python3 studio/tests/ops_save_fast_test.py
① 원장 비교 한정(deckdiff.diff_deck only = deckops.cell_only) == 전체 비교 - 무작위 시트 덱 × 무작위 칸 작업
   (추가 · 고침 · 지우기 · 없는 칸 지우기 · 같은 값 덮기 · 계산값만 · 같은 칸 두 번 · 여러 탭 · 없는 탭(버림 · 기준본 되살리기) · 200칸 넘게)
② apply(cow=True) == apply(깊은 복사) - 결과 객체 · dumps(indent=1) 문자열 · 적용 수 · 버린 작업, 원본 doc 은 dumps 기준 그대로
③ 칸 아닌 작업이 섞이면 cell_only 가 None · cow 도 깊은 복사 길(같은 결과 · 안 바뀐 탭도 새 객체)
④ 슬라이드 · 페이지 덱은 기존 길(only 를 줘도 전체 비교와 같다 · cow 결과도 같다)
server.api_post_ops 의 조건(LAST 의 파일 내용 == 작업을 얹은 파일 내용일 때만 only)은 서버 코드에 있다 - 여기서는 그 조건이 참인 경우를 흉내 낸다."""
import copy
import json
import os
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
# deckdiff 가 부르는 common 은 작업 공간이 있어야 뜬다 - 예제 작업 공간을 쓴다(읽기만 · pagediff_test 와 같다)
os.environ.setdefault("NEXA_SLIDE_WORKSPACE", str(HERE.parents[1] / "example"))
import deckdiff  # noqa: E402
import deckops  # noqa: E402

for _s in (sys.stdout, sys.stderr):
    _s.reconfigure(encoding="utf-8", errors="replace")

FAILS = []
COUNT = {"a": 0, "a_fast": 0, "b": 0, "b_cow": 0, "c": 0, "d": 0}


def check(name, ok, detail=""):
    if not ok:
        FAILS.append(name)
        print("FAIL", name, str(detail)[:800])


def dumps(o):
    return json.dumps(o, ensure_ascii=False, indent=1)


def col(n):
    s = ""
    while n:
        n, r = divmod(n - 1, 26)
        s = chr(65 + r) + s
    return s


def rand_val(r):
    k = r.random()
    if k < 0.3:
        return r.randint(0, 50)
    if k < 0.45:
        return r.choice(["가", "나", "abc", "", "긴 글 " * r.randint(1, 20)])
    if k < 0.55:
        return float(r.randint(0, 5))  # 1.0 꼴 - canon 이 1 로 본다
    if k < 0.75:
        return {"v": r.randint(0, 9), "f": r.choice(["=A1+1", "SUM(A1:B2)", "=B3"])}
    if k < 0.85:
        return {"v": r.choice([1, "x"]), "s": {"b": True}}
    if k < 0.92:
        return {"v": r.randint(0, 3), "note": "메모"}
    return {"v": "c", "cm": "t" + str(r.randint(1, 3)), "link": "http://x"}


def rand_key(r, odd=False):
    if odd and r.random() < 0.5:
        return r.choice(["zz", "A01", "a1", "AA", "1A", "$B$2"])  # 정렬 동률이 날 수 있는 키 - 빠른 길이 전체 비교로 떨어져야
    return f"{col(r.randint(1, 8))}{r.randint(1, 12)}"


def rand_tab(r, tid):
    cells = {}
    for _ in range(r.randint(0, 40)):
        cells[rand_key(r)] = rand_val(r)
    t = {"id": tid, "name": "탭 " + tid}
    if r.random() < 0.9:
        t["cells"] = cells
    if r.random() < 0.4:
        t["cols"] = {"A": 80, "C": 120}
    if r.random() < 0.3:
        t["merges"] = ["A1:B2"]
    if r.random() < 0.3:
        t["drawings"] = [{"id": "d1", "src": "assets/x.png", "at": "B2", "w": 10, "h": 10}]
    return t


def rand_sheet(r):
    n = r.randint(1, 5)
    return {"kind": "sheet", "id": "doc", "title": "시험", "updated": "2026-12-25T00:00:00", "slides": [],
            "sheets": [rand_tab(r, f"t{i}") for i in range(n)]}


def rand_cell_ops(r, doc, base=None):
    tabs = [t["id"] for t in doc["sheets"]]
    ops = []
    for _ in range(r.randint(1, 12)):
        tid = r.choice(tabs) if r.random() < 0.9 else r.choice(["없는탭", "t9"])
        t = next((x for x in doc["sheets"] if x["id"] == tid), None)
        have = list((t or {}).get("cells") or {})
        k = r.random()
        if k < 0.15 and have:  # 같은 값으로 덮기(변화 없음)
            key = r.choice(have)
            ops.append({"op": "cell", "tab": tid, "key": key, "value": copy.deepcopy(t["cells"][key])})
        elif k < 0.3 and have:  # 지우기
            ops.append({"op": "cell", "tab": tid, "key": r.choice(have), "del": True})
        elif k < 0.35:  # 없는 칸 지우기
            ops.append({"op": "cell", "tab": tid, "key": "H99", "del": True})
        elif k < 0.45 and have:  # 수식 칸 계산값만
            key = r.choice(have)
            v = t["cells"][key]
            ops.append({"op": "cell", "tab": tid, "key": key, "value": {**v, "v": "계산"} if isinstance(v, dict) else v})
        else:
            ops.append({"op": "cell", "tab": tid, "key": rand_key(r, odd=r.random() < 0.1), "value": rand_val(r)})
        if r.random() < 0.15:
            ops.append(dict(ops[-1]))  # 같은 칸 두 번
    return ops


def server_after(doc):
    """서버가 _save_doc 에서 하는 덱 수준 손질 - id · updated"""
    doc["id"] = "doc"
    doc["updated"] = "2026-12-25T00:00:01"
    return doc


def same_apply(name, doc, ops, base=None, expect_cow=None):
    """② cow 와 깊은 복사 결과가 같고 원본이 안 바뀌는가"""
    before = dumps(doc)
    a, na, da = deckops.apply(doc, ops, base=base)
    b, nb, db = deckops.apply(doc, ops, base=base, cow=True)
    check(f"{name} 결과 객체", a == b)
    check(f"{name} dumps 문자열", dumps(a) == dumps(b))
    check(f"{name} 적용 수 · 버린 작업", na == nb and da == db, (na, nb, da, db))
    check(f"{name} 원본 그대로", dumps(doc) == before)
    shared = any(x is y for x in b.get("sheets") or [] for y in doc.get("sheets") or [])
    if expect_cow is not None:
        check(f"{name} 길(cow={expect_cow})", shared == expect_cow or (expect_cow and len(doc.get("sheets") or []) <= len(deckops.cell_only(doc, ops) or {})), shared)
    COUNT["b"] += 1
    COUNT["b_cow"] += shared
    # 결과를 고쳐도 원본이 안 바뀐다(원장의 before · 캐시로 쓰일 때를 흉내)
    server_after(b)
    for t in b.get("sheets") or []:
        if isinstance(t, dict) and isinstance(t.get("cells"), dict) and not any(t is y for y in doc.get("sheets") or []):  # 안 바뀐 탭은 일부러 나눠 가진다
            t["cells"]["ZZ1"] = 1
    check(f"{name} 결과 손질 뒤 원본 그대로(건드린 탭)", dumps(doc) == before)
    return a


def same_diff(name, old, new, only):
    """① 한정 비교 == 전체 비교(+ 원장 줄의 요약 · 덱 필드)"""
    full = deckdiff.diff_deck(old, new)
    fast = deckdiff.diff_deck(old, new, only=only)
    check(f"{name} 항목", fast == full, f"\n  빠름 {json.dumps(fast, ensure_ascii=False)[:400]}\n  전체 {json.dumps(full, ensure_ascii=False)[:400]}")
    check(f"{name} 직렬화(차례 · 키 순서)", json.dumps(fast, ensure_ascii=False) == json.dumps(full, ensure_ascii=False))
    check(f"{name} 요약", deckdiff.summary(fast) == deckdiff.summary(full))
    COUNT["a"] += 1
    if only is not None and deckdiff._diff_sheet_only(old, new, only) is not None:
        COUNT["a_fast"] += 1
    return full


def main():
    r = random.Random(20261225)
    # ① · ② 무작위
    for n in range(400):
        doc = rand_sheet(r)
        base = None
        if r.random() < 0.2:  # 기준본에만 있는 탭 - 없는 탭 작업이 되살린다(탭 순서가 달라져 빠른 비교는 전체로)
            base = copy.deepcopy(doc)
            base["sheets"].append(rand_tab(r, "t9"))
        ops = rand_cell_ops(r, doc)
        only = deckops.cell_only(doc, ops)
        check(f"#{n} cell_only", only is not None and set(only) == {o["tab"] for o in ops})
        new = server_after(same_apply(f"#{n} apply", doc, ops, base=base))
        same_diff(f"#{n} diff", doc, new, only)

    # ① 200칸 넘게(truncated)
    doc = rand_sheet(r)
    ops = [{"op": "cell", "tab": "t0", "key": f"{col(c)}{row}", "value": row * c} for row in range(1, 30) for c in range(1, 10)]
    new = server_after(same_apply("많은 칸 apply", doc, ops, expect_cow=True))
    full = same_diff("많은 칸 diff", doc, new, deckops.cell_only(doc, ops))
    check("많은 칸 - truncated 있음", any(it.get("truncated") for it in full))

    # ① 안 바뀜(같은 값 덮기만) - 항목 없음
    doc = rand_sheet(r)
    t0 = doc["sheets"][0]
    t0["cells"] = {"A1": 1}
    ops = [{"op": "cell", "tab": "t0", "key": "A1", "value": 1}]
    new = server_after(same_apply("같은 값 apply", doc, ops, expect_cow=True))
    check("같은 값 diff 빈 목록", same_diff("같은 값 diff", doc, new, deckops.cell_only(doc, ops)) == [])

    # ① cells 키가 없는 탭에 칸 추가 · 시트 목록 없는 덱
    doc = {"kind": "sheet", "sheets": [{"id": "a", "name": "A"}]}
    ops = [{"op": "cell", "tab": "a", "key": "B2", "value": 3}]
    new = same_apply("cells 없음 apply", doc, ops, expect_cow=True)
    same_diff("cells 없음 diff", doc, new, deckops.cell_only(doc, ops))
    doc = {"kind": "sheet"}
    same_apply("sheets 없음 apply", doc, ops)

    # ① 빠른 길이 떨어져야 하는 꼴 - 탭 순서가 다름 · id 겹침 · 정렬 동률
    doc = rand_sheet(r)
    doc["sheets"] = [rand_tab(r, "a"), rand_tab(r, "b")]
    new = copy.deepcopy(doc)
    new["sheets"].reverse()
    new["sheets"][0].setdefault("cells", {})["A1"] = "새"
    check("탭 순서 다름 → 전체로", deckdiff._diff_sheet_only(doc, new, {"b": {"A1"}}) is None)
    same_diff("탭 순서 다름 diff", doc, new, {"b": {"A1"}})
    dup = {"kind": "sheet", "sheets": [{"id": "a", "cells": {}}, {"id": "a", "cells": {"A1": 1}}]}
    check("탭 id 겹침 → 전체로", deckdiff._diff_sheet_only(dup, dup, {"a": {"A1"}}) is None)
    tie = {"kind": "sheet", "sheets": [{"id": "a", "cells": {"zz": 1, "yy": 2}}]}
    tie2 = {"kind": "sheet", "sheets": [{"id": "a", "cells": {"zz": 3, "yy": 4}}]}
    check("정렬 동률 → 전체로", deckdiff._diff_sheet_only(tie, tie2, {"a": {"zz", "yy"}}) is None)
    same_diff("정렬 동률 diff", tie, tie2, {"a": {"zz", "yy"}})
    check("cells 가 dict 아님 → cow 안 함", not deckops._cow_ok({"kind": "sheet", "sheets": [{"id": "a", "cells": None}]}, {"a": {"A1"}}))

    # ③ 칸 아닌 작업이 섞임
    for n in range(60):
        doc = rand_sheet(r)
        ops = rand_cell_ops(r, doc)
        extra = r.choice([{"op": "cols", "tab": "t0", "key": "B", "value": 99}, {"op": "tab-set", "tab": "t0", "key": "name", "value": "새 이름"},
                          {"op": "deck-set", "key": "title", "value": "새 제목"}, {"op": "rows", "tab": "t0", "key": "3", "del": True},
                          {"op": "tab-add", "tab": "tx", "after": None, "value": {"id": "tx", "name": "X"}}, {"op": "tabs-order", "ids": ["t0"]}])
        ops.insert(r.randint(0, len(ops)), extra)
        check(f"섞임#{n} cell_only None", deckops.cell_only(doc, ops) is None)
        new = server_after(same_apply(f"섞임#{n} apply", doc, ops, expect_cow=False))
        same_diff(f"섞임#{n} diff", doc, new, None)
        COUNT["c"] += 1
    for bad in ([{"op": "cell", "key": "A1", "value": 1}], [{"op": "cell", "tab": "t0", "value": 1}], [{"op": "cell", "tab": None, "key": "A1"}],
                [{"op": "cell", "tab": True, "key": "A1", "value": 1}], [{"op": "cell", "tab": "t0", "key": 5, "value": 1}], []):
        check(f"cell_only 거절 {bad}", deckops.cell_only(rand_sheet(r), bad) is None)

    # ④ 슬라이드 · 페이지
    sl = {"slides": [{"id": "s1", "elements": [{"id": "e1", "type": "text", "text": "가"}]}]}
    ops = [{"op": "cell", "tab": "s1", "key": "A1", "value": 1}, {"op": "set", "slide": "s1", "el": "e1", "key": "text", "value": "나"}]
    check("슬라이드 cell_only None", deckops.cell_only(sl, ops[:1]) is None)
    new = same_apply("슬라이드 apply", sl, ops)
    same_diff("슬라이드 diff(only 무시)", sl, new, {"s1": {"A1"}})
    pg = {"kind": "page", "blocks": [{"id": "b1", "runs": [{"t": "글"}]}]}
    pg2 = {"kind": "page", "blocks": [{"id": "b1", "runs": [{"t": "글!"}]}]}
    check("페이지 cell_only None", deckops.cell_only(pg, ops[:1]) is None)
    same_apply("페이지 apply", pg, [{"op": "deck-set", "key": "title", "value": "t"}])
    same_diff("페이지 diff(only 무시)", pg, pg2, {"b1": {"A1"}})
    COUNT["d"] = 2

    print(f"① 한정 비교 == 전체 {COUNT['a']}건(빠른 길 실제로 탄 것 {COUNT['a_fast']}) · ② cow == 깊은 복사 {COUNT['b']}건(공유 탭 있음 {COUNT['b_cow']})"
          f" · ③ 섞임 {COUNT['c']}건 · ④ 슬라이드/페이지 {COUNT['d']}건")
    print(f"\n{'전부 통과' if not FAILS else f'실패 {len(FAILS)}'}")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
