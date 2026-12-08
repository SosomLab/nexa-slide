# -*- coding: utf-8 -*-
"""백업 붙들기(f803640) 단위 확인 - 서버 없이 ledger 만(개발 세션 pin_test 를 옮김 · 11사례).
ledger.request_ts · pinned_backups(끝나지 않은 요청마다 그 뒤 사람 첫 저장 직전 백업 · 상한 PIN_MAX) · prune_backups(붙든 것은 세지도 지우지도 않음).
작업 공간 = tmpfiles.temp_dir 의 빈 폴더(NEXA_SLIDE_WORKSPACE)."""
import datetime as dt
import json
import os
import sys
from pathlib import Path

for _s in (sys.stdout, sys.stderr):
    _s.reconfigure(encoding="utf-8", errors="replace")

import testlock  # noqa: F401,E402 - 이 PC 에서 시험은 한 번에 하나

STUDIO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDIO))
import tmpfiles  # noqa: E402

N, FAILS = [0], []


def check(name, cond, got=""):
    N[0] += 1
    print(("OK  " if cond else "FAIL"), name, "" if cond else str(got)[:400])
    if not cond:
        FAILS.append(name)


def run(ws):
    os.environ["NEXA_SLIDE_WORKSPACE"] = str(ws)
    import ledger  # noqa: E402 - 작업 공간을 정한 뒤에 읽는다(DECKS)
    from common import DECKS  # noqa: E402

    deck = "zpin"
    h = DECKS / ".history" / deck
    h.mkdir(parents=True, exist_ok=True)
    t0 = dt.datetime(2026, 12, 1, 10, 0, 0)
    names, lines = [], []
    for k in range(70):  # 70번의 저장 - 1분 간격 · k=5 만 AI
        t = t0 + dt.timedelta(minutes=k)
        n = t.strftime("%Y%m%d-%H%M%S-000000") + ".json"
        (h / n).write_text("{}", encoding="utf-8")
        names.append(n)
        lines.append({"seq": k + 1, "ts": t.isoformat(timespec="seconds"), "origin": "editor" if k != 5 else "claude", "kind": "change",
                      "before": {"backup": n}, "after": {}})
    (h / "changes.jsonl").write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in lines), encoding="utf-8")
    rq = DECKS / f"{deck}.requests.json"

    def reqs(*items):
        rq.write_text(json.dumps([{"id": i, "status": s} for i, s in items]), encoding="utf-8")

    def left():
        return sorted(f.name for f in h.glob("*.json"))

    check("request_ts 초", ledger.request_ts("r20261201100230") == dt.datetime(2026, 12, 1, 10, 2, 30).timestamp())
    check("request_ts 밀리초", abs(ledger.request_ts("r20261201100230500-ab") - dt.datetime(2026, 12, 1, 10, 2, 30).timestamp() - 0.5) < 1e-6)
    check("request_ts 형식 아님 → None", ledger.request_ts("req-mrp") is None and ledger.request_ts(None) is None)

    # 요청 A = 10:02:30 뒤 첫 사람 저장 = 10:03(k=3) · 요청 B = 10:04:30 뒤 첫 '사람' 저장 = 10:06(k=6 - k=5 는 AI)
    reqs(("r20261201100230", "open"), ("r20261201100430", "working"), ("r20261201100000", "done"), ("r20261201101000", "rejected"))
    pins = ledger.pinned_backups(deck)
    check("붙든 것 = 요청마다 뒤의 첫 사람 저장 직전 백업(끝난 요청 제외 · AI 저장 건너뜀)", pins == {names[3], names[6]}, sorted(pins))
    ledger.prune_backups(deck, 50)
    L = left()
    check("붙든 2개 + 최신 50개가 남는다", L == sorted([names[3], names[6]] + names[20:]), (len(L), L[:4]))
    check("그 밖의 오래된 것은 지워진다", names[0] not in L and names[4] not in L and names[19] not in L)

    reqs(("r20261201100230", "done"), ("r20261201100430", "working"))
    ledger.prune_backups(deck, 50)
    L = left()
    check("요청이 끝나면 풀린다(A 의 백업은 지워지고 B 것은 남는다)", names[3] not in L and names[6] in L and len(L) == 51, len(L))

    reqs()
    ledger.prune_backups(deck, 50)
    check("요청이 없으면 예전과 같다(최신 50개)", left() == names[20:], len(left()))

    rq.unlink()
    ledger.prune_backups(deck, 50)
    check("요청 파일이 없어도 그대로", left() == names[20:])

    rq.write_text("{깨짐", encoding="utf-8")
    check("요청 파일이 깨져도 멈추지 않는다", ledger.pinned_backups(deck) == set())

    reqs(*[(f"r2026120110{s:02d}30", "open") for s in range(21, 59)])  # 10:21:30 ~ 10:58:30 요청 38개
    pins = ledger.pinned_backups(deck)
    check("붙드는 수의 상한(30) - 새 것부터", len(pins) == ledger.PIN_MAX and names[59] in pins and names[22] not in pins, len(pins))


with tmpfiles.temp_dir("ledgerpin") as t:
    run(Path(t))

print(f"## RESULT ledger_pin_test {N[0] - len(FAILS)}/{N[0]}")
sys.exit(1 if FAILS else 0)
