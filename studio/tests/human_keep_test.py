# -*- coding: utf-8 -*-
"""사람 변경 보존 설계 보완(keep17) 확인 - 서버 모듈을 프로세스 안에서 부른다(포트 없음). 04200d3 · 6a5a469 - 시험 폴더(NEXA_TEST_DIR 또는 Temp/nexa-slide-tests/keep)에 엔진 example 을 복사한 작업 공간 · 격리 사용자 폴더"""
import copy
import datetime as dt
import json
import sys
import time
from pathlib import Path

for _s in (sys.stdout, sys.stderr):
    _s.reconfigure(encoding="utf-8", errors="replace")
import os  # noqa: E402
import shutil  # noqa: E402
import tempfile  # noqa: E402

import testlock  # noqa: F401,E402 - 이 PC 에서 시험은 한 번에 하나

STUDIO = Path(__file__).resolve().parents[1]
WORK = Path(os.environ.get("NEXA_TEST_DIR") or Path(tempfile.gettempdir()) / "nexa-slide-tests") / "keep"
if WORK.exists():
    shutil.rmtree(WORK, ignore_errors=True)
WORK.mkdir(parents=True, exist_ok=True)
_WS = WORK / "ws"
shutil.copytree(STUDIO.parent / "example", _WS, ignore=shutil.ignore_patterns("out", ".history"))
os.environ["NEXA_SLIDE_WORKSPACE"] = str(_WS)
os.environ["NEXA_SLIDE_USER_DIR"] = str(WORK / "user")
os.environ["NEXA_SLIDE_PROJECTS"] = str(WORK / "projects")
sys.path.insert(0, str(STUDIO))
import deckmerge  # noqa: E402
import ledger  # noqa: E402
import server  # noqa: E402

FAILS, N = [], [0]


def check(name, cond, extra=""):
    N[0] += 1
    print(("OK  " if cond else "FAIL"), name, "" if cond else str(extra)[:400])
    if not cond:
        FAILS.append(name)


def doc(i, t1="가", t2="나", upd=None):
    return {"id": i, "title": i, "updated": upd or dt.datetime.now().isoformat(timespec="seconds"),
            "slides": [{"id": "s01", "layout": "blank", "elements": [{"id": "e01", "type": "text", "x": 1, "y": 1, "w": 5, "h": 1, "text": t1},
                                                                       {"id": "e02", "type": "text", "x": 1, "y": 3, "w": 5, "h": 1, "text": t2}]}]}


def el(d, eid):
    return next((e for e in d["slides"][0]["elements"] if e["id"] == eid), None)


def save(i, deck, origin):
    """서버 저장(api_put_deck 의 쓰기 부분)과 같은 순서 - 백업 · 쓰기 · 원장 · 기억"""
    p = server.deck_path(i)
    old = server.LAST.get(i)
    deck = copy.deepcopy(deck)
    deck["updated"] = dt.datetime.now().isoformat(timespec="seconds")
    before = {"ver": server.ver(p), "size": old["sig"][1], "hash": old["hash"], "backup": server.backup(i)}
    text = server.dumps(deck)
    server.atomic_write(p, text)
    data = text.encode("utf-8")
    ledger.record(i, old["obj"], before, deck, server._meta(p, data, deck), origin, "exact", "save", {}, None)
    server._remember(i, p, data, deck)
    return deck


def fresh(i):
    p = server.deck_path(i)
    d0 = doc(i)
    server.atomic_write(p, server.dumps(doc(i, t2="처음")))  # 첫 저장이 원장에 남게 내용이 다른 판에서 시작
    with server.WRITE_LOCK:
        server.track(i)
        d0 = save(i, d0, "claude")  # 원장에 updated 가 적힌 첫 판(AI 가 읽어 둔 판)
    time.sleep(1.1)  # updated 는 초 단위 - 다음 저장이 같은 초에 들지 않게(같은 초면 앞 줄을 기준으로 삼아 더 넓게 지킨다)
    return p, d0


def main():
    # 1 삭제 대 수정
    b = doc("x")
    o = copy.deepcopy(b); el(o, "e02")["text"] = "AI"
    t = copy.deepcopy(b); t["slides"][0]["elements"].pop(1)
    m, c = deckmerge.merge3(b, o, t, prefer="theirs")
    check("1 기본 - 삭제 대 수정은 수정을 남긴다(전과 같다)", el(m, "e02") is not None)
    m, c = deckmerge.merge3(b, o, t, prefer="theirs", keep_delete="theirs")
    check("1 keep_delete - 사람이 지운 요소는 AI 가 고쳐도 되살아나지 않는다 · 충돌로 남는다", el(m, "e02") is None and len(c) == 1 and "삭제를 남김" in c[0].get("rule", ""), c)
    m, c = deckmerge.merge3(b, t, o, prefer="theirs", keep_delete="theirs")
    check("1 keep_delete - AI 가 지우고 사람이 고친 것은 사람 것이 남는다", el(m, "e02") is not None and el(m, "e02")["text"] == "AI")

    # 2 AI 가 파일을 직접 씀 - 사람 변경 보존
    real_attr = server.attribute
    p, d0 = fresh("kd1")
    with server.WRITE_LOCK:
        h = copy.deepcopy(d0); el(h, "e01")["text"] = "사람이 고침"
        save("kd1", h, "editor")
    stale = copy.deepcopy(d0); el(stale, "e02")["text"] = "AI 가 고침"  # 옛 내용 + AI 변경 · updated 는 옛 판
    time.sleep(0.05)
    server.atomic_write(p, server.dumps(stale))
    server.attribute = lambda i: ("claude", "inferred", {"label": "t"}, {"t": 1})
    with server.WRITE_LOCK:
        server.detect("kd1", immediate=True)
    now = json.loads(p.read_text(encoding="utf-8"))
    last = ledger.read("kd1")[-1]
    check("2 직접 쓰기(AI) - 사람이 고친 글이 남는다", el(now, "e01")["text"] == "사람이 고침", el(now, "e01"))
    check("2 직접 쓰기(AI) - AI 의 다른 변경은 들어간다", el(now, "e02")["text"] == "AI 가 고침")
    g = (last.get("evidence") or {}).get("guard") or {}
    check("2 원장에 보호 기록 · 밖에서 쓴 원래 내용 백업", last.get("origin") == "claude" and g.get("raw") and (server.DECKS / ".history" / "kd1" / g["raw"]).is_file(), last)
    check("2 서버 기억이 다시 쓴 파일과 같다", server.LAST["kd1"]["hash"] == ledger.sha256(p.read_bytes()))

    # 3 출처 모르는 밖의 쓰기 - 건드리지 않는다
    p, d0 = fresh("kd2")
    with server.WRITE_LOCK:
        h = copy.deepcopy(d0); el(h, "e01")["text"] = "사람이 고침"
        save("kd2", h, "editor")
    time.sleep(0.05)
    server.atomic_write(p, server.dumps(d0))
    server.attribute = lambda i: ("external", "unknown", {}, None)
    with server.WRITE_LOCK:
        server.detect("kd2", immediate=True)
    now = json.loads(p.read_text(encoding="utf-8"))
    check("3 밖의 쓰기(출처 모름) - 파일을 다시 쓰지 않는다", el(now, "e01")["text"] == "가")
    server.attribute = real_attr

    # 4 원장 백업으로 기준본
    p, d0 = fresh("kd3")
    v0 = server.ver(p)
    with server.WRITE_LOCK:
        h = copy.deepcopy(d0); el(h, "e01")["text"] = "둘째"
        save("kd3", h, "editor")
    server.BASES.pop("kd3", None)
    bd = server._ledger_base("kd3", v0)
    check("4 기억에 없는 판 - 원장 백업에서 기준본을 찾는다", isinstance(bd, dict) and el(bd, "e01")["text"] == "가" and bd.get("updated") == d0["updated"], bd)
    check("4 없는 판은 None", server._ledger_base("kd3", "123") is None)

    # 5 기준 백업이 지워짐 - 덮어쓰지 않는다
    row = [e for e in ledger.read("kd3") if e.get("origin") == "editor"][-1]
    (server.DECKS / ".history" / "kd3" / row["before"]["backup"]).unlink()
    stale = copy.deepcopy(d0); el(stale, "e02")["text"] = "AI"
    r = server._guard_human("kd3", stale, json.loads(p.read_text(encoding="utf-8")), None, stale["updated"], None)
    check("5 기준 백업 없음 - no-base(덮어쓰지 않고 멈춘다)", r == "no-base", r)
    cur = json.loads(p.read_text(encoding="utf-8"))
    r = server._guard_human("kd3", cur, cur, None, cur["updated"], None)
    check("5 사본을 다시 만들면(지금 판) 걸리지 않는다", r is None, r)

    # 6 항목 없는 사람 저장(quiet)도 지킨다
    p, d0 = fresh("kd4")
    with server.WRITE_LOCK:
        h = copy.deepcopy(d0); h["slides"][0]["transition"] = "fade"
        save("kd4", h, "editor")
    kinds = [e.get("kind") for e in ledger.read("kd4") if e.get("origin") == "editor"]
    stale = copy.deepcopy(d0); el(stale, "e02")["text"] = "AI"
    r = server._guard_human("kd4", stale, json.loads(p.read_text(encoding="utf-8")), None, stale["updated"], None)
    check("6 항목 없는 사람 저장(" + ",".join(map(str, kinds)) + ")도 보호 - 장 속성이 남는다", isinstance(r, tuple) and r[0]["slides"][0].get("transition") == "fade" and el(r[0], "e02")["text"] == "AI", r if not isinstance(r, tuple) else r[2])

    # 7 시트 - 사람이 행을 넣고 셀을 고친 뒤 AI 가 옛 판(행 넣기 전)으로 저장
    import sheet_struct
    i = "kd5"
    p = server.deck_path(i)
    mk = lambda cells: {"id": i, "kind": "sheet", "title": i, "updated": dt.datetime.now().isoformat(timespec="seconds"),  # noqa: E731
                        "sheets": [{"id": "t1", "name": "표", "cells": {k: {"v": v} for k, v in cells.items()}}]}
    server.atomic_write(p, server.dumps(mk({"A1": "처음"})))
    with server.WRITE_LOCK:
        server.track(i)
        s0 = save(i, mk({"A1": "머리", "A3": "가", "A5": "나"}), "claude")
    time.sleep(1.1)
    ops = [{"op": "insertRows", "tab": "t1", "at": 1, "n": 1}]
    h = sheet_struct.apply(s0, ops)
    h["sheets"][0]["cells"]["A4"]["v"] = "사람"
    with server.WRITE_LOCK:
        pp = server.deck_path(i); old = server.LAST[i]
        h["updated"] = dt.datetime.now().isoformat(timespec="seconds")
        before = {"ver": server.ver(pp), "size": old["sig"][1], "hash": old["hash"], "backup": server.backup(i)}
        text = server.dumps(h); server.atomic_write(pp, text); data = text.encode("utf-8")
        ledger.record(i, old["obj"], before, h, server._meta(pp, data, h), "editor", "exact", "save", {}, None, replay={"struct": ops})
        server._remember(i, pp, data, h)
    stale = copy.deepcopy(s0); stale["sheets"][0]["cells"]["A5"]["v"] = "AI"
    r = server._guard_human(i, stale, json.loads(p.read_text(encoding="utf-8")), None, stale["updated"], None)
    cells = {k: (v.get("v") if isinstance(v, dict) else v) for k, v in r[0]["sheets"][0]["cells"].items()} if isinstance(r, tuple) else r
    check("7 시트 - 사람이 행을 넣은 뒤의 AI 옛 판 저장: 사람 셀 · AI 셀이 옮겨진 칸에 남는다", cells == {"A1": "머리", "A4": "사람", "A6": "AI"}, cells)
    stale2 = copy.deepcopy(stale); stale2["updated"] = "2020-01-01T00:00:00"
    r = server._guard_human(i, stale2, json.loads(p.read_text(encoding="utf-8")), "r20200101000000000", None, None)
    check("7 시트 - 보낸 문서의 판을 모르면 옮기지 않고 건너뛴다(전과 같다)", r is None, r)

    print(f"요약: {N[0] - len(FAILS)}/{N[0]} 통과")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
