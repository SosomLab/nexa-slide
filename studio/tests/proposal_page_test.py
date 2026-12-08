# -*- coding: utf-8 -*-
"""페이지 제안 블록 단위(PG-081 · 45ed695) - 서버 없이 proposals + deckmerge.
    python3 studio/tests/proposal_page_test.py
- kind page 의 blocks 를 받을 단위로: 항목 id b:<블록 id>(수정 · 추가 · 삭제) · 순서 = '블록 순서' · '문서 설정'에 blocks 가 섞이지 않음
- 고른 블록만 받기 · 서버와 같은 병합(merge3 prefer ours)이면 제안 뒤 사람이 고친 다른 블록은 남는다
- 슬라이드(s:) · 시트(t:) 제안은 예전과 같다
(개발 세션 확인 스크립트 prop_page_test.py 를 옮김)"""
import copy
import os
import sys
from pathlib import Path

import testlock  # noqa: F401 - 이 PC 에서 시험은 한 번에 하나

for _s in (sys.stdout, sys.stderr):
    _s.reconfigure(encoding="utf-8", errors="replace")
STUDIO = Path(__file__).resolve().parents[1]
os.environ.setdefault("NEXA_SLIDE_WORKSPACE", str(STUDIO.parent / "example"))
sys.path.insert(0, str(STUDIO))
import deckmerge  # noqa: E402
import proposals  # noqa: E402

N = [0, 0]


def check(name, cond, extra=""):
    N[0] += 1
    N[1] += bool(cond)
    print(("OK  " if cond else "FAIL"), name, "" if cond else str(extra)[:400])


def para(i, t, **kw):
    return {"id": i, "type": "p", "runs": [{"t": t}], **kw}


base = {"kind": "page", "id": "zp", "title": "문서", "page": {"size": "A4"}, "updated": "2026-12-08T10:00:00",
        "blocks": [para("b1", "하나"), para("b2", "둘"), para("b3", "셋"), para("b4", "넷")]}
ai = copy.deepcopy(base)
ai["blocks"][0]["runs"][0]["t"] = "하나(AI)"          # b1 글 수정
ai["blocks"][1]["align"] = "center"                   # b2 정렬만
del ai["blocks"][2]                                    # b3 삭제
ai["blocks"].insert(1, para("b9", "새 문단"))          # b1 뒤에 추가
ai["page"] = {"size": "A4", "margin": 20}              # 쪽 설정
ai["updated"] = "2026-12-08T10:05:00"

its = proposals.items(base, ai)
ids = [x["id"] for x in its]
by = {x["id"]: x for x in its}
check("블록마다 한 항목 + 문서 설정(blocks 가 '문서 설정'에 섞이지 않는다)", ids == ["b:b1", "b:b9", "b:b2", "b:b3", "deck"], ids)
check("종류 - 수정 · 추가 · 수정 · 삭제", [by[k]["kind"] for k in ids[:4]] == ["수정", "추가", "수정", "삭제"], [by[k].get("kind") for k in ids])
check("수정 설명에 글 전 → 후", "하나 → 하나(AI)" in by["b:b1"]["detail"] and by["b:b1"]["detail"].startswith("글"), by["b:b1"]["detail"])
check("정렬만 바뀐 블록 설명 = 정렬", by["b:b2"]["detail"] == "정렬", by["b:b2"]["detail"])
check("문서 설정 항목은 page 만(blocks 없음)", by["deck"]["detail"] == "page", by["deck"]["detail"])
check("제목 = 블록의 글", by["b:b9"]["title"] == "새 문단" and by["b:b3"]["title"] == "셋", (by["b:b9"]["title"], by["b:b3"]["title"]))
check("바뀐 것이 없으면 []", proposals.items(base, copy.deepcopy(base)) == [])


def g(d):
    return [(b["id"], b["runs"][0]["t"], b.get("align")) for b in d["blocks"]]


o = proposals.apply(base, ai, ["b:b1"])
check("b1 만 받기 - 나머지는 기준본 그대로", g(o) == [("b1", "하나(AI)", None), ("b2", "둘", None), ("b3", "셋", None), ("b4", "넷", None)] and o["page"] == base["page"], g(o))
o = proposals.apply(base, ai, ["b:b9"])
check("추가 블록만 받기 - AI 사본의 앞 블록(b1) 뒤", [x[0] for x in g(o)] == ["b1", "b9", "b2", "b3", "b4"], g(o))
o = proposals.apply(base, ai, ["b:b3"])
check("삭제만 받기", [x[0] for x in g(o)] == ["b1", "b2", "b4"], g(o))
o = proposals.apply(base, ai, ["deck"])
check("문서 설정만 받기 - 블록은 그대로", o["page"] == ai["page"] and g(o) == g(base), (o.get("page"), g(o)))
o = proposals.apply(base, ai, ids)
check("다 받으면 AI 사본과 같다(updated 제외)", {k: v for k, v in o.items() if k != "updated"} == {k: v for k, v in ai.items() if k != "updated"})

# 순서
ai2 = copy.deepcopy(base)
ai2["blocks"] = [ai2["blocks"][k] for k in (1, 0, 2, 3)]
its2 = proposals.items(base, ai2)
check("순서만 바뀌면 '블록 순서' 한 항목", [(x["id"], x["title"]) for x in its2] == [("order", "블록 순서")], its2)
check("순서 받기", [b["id"] for b in proposals.apply(base, ai2, ["order"])["blocks"]] == ["b2", "b1", "b3", "b4"])

# 받기 = 서버와 같은 병합(merge3 prefer ours) - 제안 뒤 사람이 다른 블록을 고쳤으면 둘 다 남는다
cur = copy.deepcopy(base)
cur["blocks"][3]["runs"][0]["t"] = "넷(사람)"
chosen, left = proposals.pick(its, ["b:b1", "b:b9"])
merged, conflicts = deckmerge.merge3(base, proposals.apply(base, ai, chosen), cur, prefer="ours")
check("b1 · b9 를 받아도 사람이 고친 b4 는 남는다 · 받지 않은 b2 · b3 은 그대로",
      g(merged) == [("b1", "하나(AI)", None), ("b9", "새 문단", None), ("b2", "둘", None), ("b3", "셋", None), ("b4", "넷(사람)", None)] and not conflicts, (g(merged), conflicts))
check("받은 뒤 남는 항목 = b2 · b3 · 문서 설정", [x["id"] for x in left] == ["b:b2", "b:b3", "deck"], [x["id"] for x in left])
check("label - 받은 블록의 이름", proposals.label(its, "b:b1") == by["b:b1"]["title"])

# 슬라이드 · 시트는 그대로
sb = {"id": "zs", "slides": [{"id": "s1", "elements": [{"id": "e1", "type": "text", "text": "가"}]}]}
sa = copy.deepcopy(sb)
sa["slides"][0]["elements"][0]["text"] = "나"
x = proposals.items(sb, sa)
check("슬라이드 제안은 예전과 같다(s:<장> · 요소 subs)", [i["id"] for i in x] == ["s:s1"] and x[0]["subs"][0]["id"] == "s:s1:e1", x)
tb = {"id": "zt", "kind": "sheet", "sheets": [{"id": "t1", "name": "탭", "cells": {"A1": {"v": 1}}}]}
ta = copy.deepcopy(tb)
ta["sheets"][0]["cells"]["A1"] = {"v": 2}
x = proposals.items(tb, ta)
check("시트 제안은 예전과 같다(t:<탭> · 셀 subs)", [i["id"] for i in x] == ["t:t1"] and x[0]["subs"][0]["id"] == "t:t1:A1", x)

print(f"## RESULT proposal_page_test {N[1]}/{N[0]}")
sys.exit(0 if N[0] == N[1] else 1)
