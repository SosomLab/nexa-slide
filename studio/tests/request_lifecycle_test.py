# -*- coding: utf-8 -*-
"""요청 수명 주기 시험(reqlive.py) - 접수 → 전달 → 착수 → 진행 → 완료가 데이터로 남는가. 서버·브라우저를 띄우지 않는다.

A 엔진 큐(engine_requests)  전이별 시각 · 다시 열면 초기화 · mark 가 updated/history/awaiting 을 안 건드림 · 수동 감시가 전달 표시 뒤 다시 내보내지 않음 · 진행 메모
B 작업 공간 요청             서버 처리기(가짜 요청 - 포트 안 엶) add/send/update/delivered · request_status 파일 길 · wsession.reconcile · 지문 불변 · 감시 재전송 없음 · version 의 live
작업 공간·사용자 설정 폴더 = 임시 폴더(tmpfiles). 실행: python studio/tests/request_lifecycle_test.py"""
import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
STUDIO = HERE.parent
sys.path.insert(0, str(STUDIO))
import tmpfiles  # noqa: E402

for _s in (sys.stdout, sys.stderr):
    _s.reconfigure(encoding="utf-8", errors="replace")
FAILS = []
OLD = "2026-01-01T00:00:00"  # 시각이 초 단위라 '바뀌지 않음'은 옛 값을 심어 두고 본다


def check(name, cond, extra=""):
    print(("OK  " if cond else "FAIL"), name, "" if cond else str(extra)[:600], flush=True)
    if not cond:
        FAILS.append(name)


def raises(fn, *a, **k):
    try:
        fn(*a, **k)
    except ValueError:
        return True
    return False


def tool(env, name, *args):
    p = subprocess.run([sys.executable, str(STUDIO / name), *args], env=env, cwd=env["NEXA_TEST_CWD"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
    return p.returncode, p.stdout, p.stderr


def events(out, kind):
    return [d for d in (json.loads(x) for x in out.splitlines() if x.startswith("{")) if d.get("event") == kind]


def engine(env):
    import engine_requests as q
    import reqlive

    def poke(rid, **kv):  # 큐 파일에 옛 값을 심는다
        d = q._read()
        next(x for x in d["items"] if x["id"] == rid).update(kv)
        q._write(d)

    a = q.add("첫 요청", kind="cli")["id"]
    x = q.get(a)
    check("A 넣은 직후 - 단계 시각 없음", not [k for k in reqlive.STAGE_FIELDS if k in x], x)
    poke(a, updated=OLD, awaiting=True)
    before = q.get(a)
    q.mark_delivered([a], "manual", "내  세션")
    x = q.get(a)
    check("A 전달 표시 - deliveredAt · deliveredTo{manual, 이름}", x.get("deliveredAt") and x["deliveredTo"] == {"kind": "manual", "label": "내 세션"}, x)
    check("A 전달 표시 - updated · history · awaiting · status 그대로", {k: v for k, v in x.items() if k not in q.MARK_FIELDS} == before, x)
    check("A mark - 허용 밖 필드·없는 요청은 거부", raises(q.mark, a, status="done") and raises(q.mark, a, updated=OLD) and raises(q.mark, 999, deliveredAt=OLD))
    check("A mark_delivered - 없는 요청이어도 예외 없음", q.mark_delivered([999], "manual", "x") == [])
    x = q.update(a, status="working", by="t")
    check("A working → startedAt(history 시각과 같음) · 전달 시각은 남음 · doneAt 없음", x["startedAt"] == x["history"][-1]["t"] and x.get("deliveredAt") and "doneAt" not in x, x)
    poke(a, startedAt=OLD)
    x = q.update(a, status="working", by="t", reply="메모")
    check("A 같은 상태로 다시 부르면 startedAt 그대로", x["startedAt"] == OLD, x)
    r = q.progress(a, "2/3 · 검사 중", by="t")
    up = q.get(a)["updated"]
    check("A 진행 - 2/3 을 단계로 · 글만 남음", (r["step"], r["total"], r["text"]) == (2, 3, "검사 중"), r)
    lv = q.with_live(q.load())[0]
    check("A with_live - 항목에 live · 큐 파일에는 없음 · updated 그대로", lv["live"]["text"] == "검사 중" and "live" not in q.get(a) and q.get(a)["updated"] == up, lv)
    x = q.update(a, status="done", by="t", reply="끝")
    check("A done → doneAt · startedAt 남음 · live 지워짐", x["doneAt"] == x["history"][-1]["t"] and x["startedAt"] == OLD and not reqlive.read(q.LIVE), x)
    check("A 끝난 요청의 진행은 거부", raises(q.progress, a, "늦은 메모"))
    x = q.update(a, status="open", by="t")
    check("A done → open(사람) → reopenedAt", x.get("reopenedAt") == x["history"][-1]["t"], x)
    check("A 다시 open → 단계 시각 모두 지움 · history 는 남음", not [k for k in reqlive.STAGE_FIELDS if k in x] and [h["status"] for h in x["history"]] == ["open", "working", "done", "open"], x)
    x = q.update(a, status="working", by="t")
    check("A 재작업 → 새 startedAt", x["startedAt"] != OLD, x)
    q.progress(a, "하나")
    q.update(a, status="open", by="engine-session")
    poke(a, reopenedAt=OLD)
    q.mark_delivered([a], "manual", "s")
    poke(a, deliveredAt=OLD)
    v0 = q.QUEUE.stat().st_mtime_ns
    q.mark_delivered([a], "manual", "s")
    check("A 같은 세션에 다시 전달 - 첫 시각 그대로 · 큐 파일을 안 씀", q.get(a)["deliveredAt"] == OLD and q.QUEUE.stat().st_mtime_ns == v0, q.get(a))
    q.mark_delivered([a], "manual", "s2")
    check("A 다른 세션에 다시 전달 - 첫 시각 그대로 · deliveredTo 만", q.get(a)["deliveredAt"] == OLD and q.get(a)["deliveredTo"]["label"] == "s2", q.get(a))
    check("A 세션이 working → open 으로 되돌림은 다시 열기가 아니다", q.get(a)["reopenedAt"] == OLD, q.get(a))
    check("A 세션이 되돌린 요청(awaiting) - 전달 표시 뒤에도 awaiting 유지 · live 지워짐", q.get(a).get("awaiting") is True and not reqlive.read(q.LIVE), q.get(a))

    # 웹 엔진 세션 - 큐가 꺼내며 working 으로 바꾼 뒤 전달 표시
    import wsession
    q.update(a, status="rejected", by="t")
    b = q.add("둘째", kind="cli")["id"]
    batch, _ = wsession.EngineQueueSource().poll()
    wsession.EngineProfile().mark_delivered(batch, "engine:claude")
    x = q.get(b)
    check("A 웹 엔진 세션 - web · engine:claude · 전달 시각이 착수보다 늦지 않음", batch[0]["id"] == b and x["deliveredTo"] == {"kind": "web", "label": "engine:claude"} and x["deliveredAt"] <= x["startedAt"], x)

    # CLI
    rc, o, e = tool(env, "engine_request.py", "progress", str(b), "구현", "--step", "1", "--total", "4")
    v = reqlive.read(q.LIVE).get(str(b)) or {}
    check("A CLI progress --step --total", rc == 0 and (v.get("step"), v.get("total"), v.get("text")) == (1, 4, "구현"), (o, e, v))
    rc, o, e = tool(env, "engine_request.py", "progress", str(b), "x", "--step", "5", "--total", "4")
    check("A CLI progress - step > total 거부 · 메모 그대로", rc != 0 and reqlive.read(q.LIVE)[str(b)] == v, (o, e))
    q.update(b, status="done", by="t")
    rc, o, e = tool(env, "engine_request.py", "progress", str(b), "x")
    check("A CLI progress - 끝난 요청 거부", rc != 0 and "처리 중이 아니다" in e, (o, e))

    # 웹 엔진 세션의 도구 신호 - 허브가 적는다(세션의 progress 없이)
    e1 = q.add("도구 신호", kind="cli")["id"]
    q.update(e1, status="working", by="engine-session")
    seen = {}
    prof = wsession.EngineProfile()
    prof.reconcile = lambda *a: []
    fake_turn(wsession.WebSession(prof), [q.get(e1)], [("Bash", "python3 studio/check_parity.py")], lambda: seen.update(x=next(i for i in q.with_live(q.load()) if i["id"] == e1)))
    check("A 턴의 도구 → live.act · 턴이 끝나면 지움 · 큐 상태 그대로", ((seen["x"].get("live") or {}).get("act") or {}).get("summary") == "python3 studio/check_parity.py"
          and str(e1) not in reqlive.read(q.LIVE) and q.get(e1)["status"] == "working", (seen, reqlive.read(q.LIVE)))
    q.update(e1, status="done", by="t")
    check("A 끝난 요청에는 도구 신호를 안 적음", q.act([e1], "Read", "x") == [] and str(e1) not in reqlive.read(q.LIVE))

    # 수동 감시 실물 - 전달 표시(큐 쓰기) 뒤에도 같은 요청을 한 번만 내보낸다
    c = q.add("셋째", kind="cli")["id"]
    poke(c, updated=OLD)
    rc, o, e = tool(env, "watch_engine_requests.py", "--stream", "--ttl", "4", "--label", "감시 시험")
    got = [d["item"]["id"] for d in events(o, "request")]
    x = q.get(c)
    check("A 수동 감시 --stream 4초 - 한 번만 내보냄", got == [c], (got, e))
    check("A 수동 감시 - deliveredTo 감시 이름 · status open · updated 그대로", (x.get("deliveredTo") or {}).get("label") == "감시 시험" and x["status"] == "open" and x["updated"] == OLD, x)


def side_file(tmp):
    import reqlive
    p = tmp / "side" / "live.json"
    check("live 없음 - read {} · version 0 · clear 는 거짓", reqlive.read(p) == {} and reqlive.version(p) == "0" and reqlive.clear(p, ["x"]) is False)
    reqlive.set_(p, "d1/r1", "가" * 500)
    check("live 글 200자 제한", len(reqlive.read(p)["d1/r1"]["text"]) == 200)
    v1 = reqlive.version(p, "d1/")
    reqlive.set_(p, "d2/r1", "다른 덱")
    check("live version - 다른 덱의 메모는 이 덱의 판을 안 바꿈", v1 == reqlive.version(p, "d1/") != "0" and reqlive.version(p, "d2/") not in ("0", v1))
    reqlive.set_(p, "d1/r1", "새 글")
    check("live version - 이 덱의 메모가 바뀌면 바뀜", reqlive.version(p, "d1/") != v1)
    reqlive.set_(p, "d1/r2", "x", keep=lambda k: k != "d2/r1")
    check("live - 쓸 때 없어진 요청의 키 청소", set(reqlive.read(p)) == {"d1/r1", "d1/r2"}, reqlive.read(p))
    reqlive.clear(p, ["d1/r1", "d1/r2"])
    check("live clear - 비면 version 0 · 임시 파일 없음", reqlive.version(p, "d1/") == "0" and not list(p.parent.glob("*.tmp")))
    # 도구 신호(act) - 세션이 적은 글은 그대로, 마지막 신호만 새로
    reqlive.set_(p, "d1/r1", "2/3 · 검사 중")
    hit = reqlive.set_act(p, ["d1/r1", "d1/r2", "d1/끝남"], "Bash", "\ncat > a.txt <<EOF\n본문 원문\nEOF" + "가" * 300, t="2099-01-01T00:00:00", keep=lambda k: k != "d1/끝남")
    d = reqlive.read(p)
    check("act - 글 · 단계는 그대로 · t 는 새 신호 · 요약은 첫 줄만", (d["d1/r1"]["text"], d["d1/r1"]["step"], d["d1/r1"]["total"], d["d1/r1"]["t"]) == ("검사 중", 2, 3, "2099-01-01T00:00:00")
          and d["d1/r1"]["act"] == {"name": "Bash", "summary": "cat > a.txt <<EOF", "t": "2099-01-01T00:00:00"}, d)
    check("act - 글이 없던 요청에도 · 끝난 요청에는 안 적음", hit == ["d1/r1", "d1/r2"] and d["d1/r2"]["text"] == "" and d["d1/r2"]["act"]["name"] == "Bash" and "d1/끝남" not in d, d)
    reqlive.set_act(p, ["d1/r1"], "Read", "나" * 500, t="2000-01-01T00:00:00")
    d = reqlive.read(p)["d1/r1"]
    check("act - 요약 200자 · 늦게 온 옛 신호가 t 를 되돌리지 않음", len(d["act"]["summary"]) == 200 and d["t"] == "2099-01-01T00:00:00", d)
    reqlive.set_(p, "d1/r1", "새 글")
    check("세션이 글을 적어도 act 는 남음", reqlive.read(p)["d1/r1"].get("act") and reqlive.read(p)["d1/r1"]["text"] == "새 글")
    v0 = p.stat().st_mtime_ns
    check("act - 적을 요청이 없으면 파일을 안 씀", reqlive.set_act(p, ["d1/x"], "Read", keep=lambda k: False) == [] and p.stat().st_mtime_ns == v0)
    reqlive.clear(p, ["d1/r1", "d1/r2"])
    check("진행 글 해석 - '12/25 회의록' · '5/3 · x' 는 글 그대로 · '2/3' 만도 단계", reqlive.parse("12/25 회의록") == ("12/25 회의록", None, None)
          and reqlive.parse("5/3 · x") == ("5/3 · x", None, None) and reqlive.parse("2/3") == ("", 2, 3), reqlive.parse("5/3 · x"))
    check("진행 글 - 빈 글 거부", raises(reqlive.parse, "  "))


def act_writer():
    """턴의 도구 신호 스레드 - 간격마다 마지막 하나만 · 쓰기가 막히거나 실패해도 put 은 막히지 않음 · stop 뒤에는 쓰지 않음."""
    import time
    import wsession
    got = []

    def write(name, summary, t):
        got.append((name, time.time()))
        if len(got) == 1:
            raise OSError("잠깐 못 씀")
    w = wsession.ActWriter(write, every=0.4)
    t0 = time.time()
    while time.time() - t0 < 1.0:
        w.put(f"t{len(got)}", "")
        time.sleep(0.02)
    gaps = [b[1] - a[1] for a, b in zip(got, got[1:])]
    check("act 스레드 - 1초에 50번 불러도 0.4초에 한 번 이하 · 실패해도 계속", 2 <= len(got) <= 4 and all(g >= 0.35 for g in gaps), (got, gaps))
    w.stop()
    n = len(got)
    w.put("늦음", "")
    time.sleep(0.6)
    check("act 스레드 - stop 뒤에는 쓰지 않음 · 스레드 끝남", len(got) == n and not w._th.is_alive(), got[n:])
    slow = wsession.ActWriter(lambda *a: time.sleep(0.5), every=0.1)
    slow.put("a", "")
    time.sleep(0.1)
    t0 = time.time()
    slow.put("b", "")
    fast = time.time() - t0
    slow.stop()
    check("act 스레드 - 쓰는 중에도 put 은 바로 돌아옴 · stop 은 쓰던 것을 기다림", fast < 0.1 and not slow._th.is_alive(), fast)


def fake_turn(sess, batch, tools, during):
    """_turn 을 에이전트 프로세스 없이 - 도구 이벤트를 넣고 신호가 적히기를 기다렸다가 during() 을 부른다."""
    import time

    def run_once(ag, n, prompt, max_turns, env, kw):
        for name, summary in tools:
            sess._acts.put(name, summary)
        time.sleep(0.5)
        during()
        return {"ok": True, "text": "끝"}, 0
    sess._run_once = run_once
    sess.p.prompt = lambda *a: "p"
    sess.agent, sess.model = "claude", "m"
    sess._log_dir = sess.p.state_dir / "sessions" / "t"
    sess._log_dir.mkdir(parents=True, exist_ok=True)
    sess._turn(batch, "quiet")


def workspace(ws, env):
    argv0 = sys.argv
    sys.argv = [argv0[0]]
    try:
        import server
    finally:
        sys.argv = argv0
    import reqlive
    import request_status as rs
    import requests_core as rc
    import wsession
    rq = ws / "decks" / "d1.requests.json"
    (ws / "decks" / "d1.json").write_text(json.dumps({"title": "d1", "slides": []}), encoding="utf-8")

    def cur():
        return {r["id"]: r for r in json.loads(rq.read_text(encoding="utf-8"))}

    def poke(rid, **kv):
        items = list(cur().values())
        next(r for r in items if r["id"] == rid).update(kv)
        rq.write_text(json.dumps(items, ensure_ascii=False), encoding="utf-8")

    def handler(body=None, via_hub=False):
        h = server.H.__new__(server.H)
        h.via_hub, h.out = via_hub, None
        h.body_json = lambda: body
        h.send_json = lambda obj, status=200, headers=None: setattr(h, "out", (status, obj))
        h.err = lambda status, msg: setattr(h, "out", (status, {"error": msg}))
        return h

    def post(body, **k):
        h = handler(body, **k)
        h.api_post_requests("d1", {})
        return h.out

    def get(what="requests"):
        h = handler()
        getattr(h, f"api_get_{what}")("d1", {})
        return h.out[1]

    # add · send
    _, items = post({"action": "add", "text": "바로 보냄", "sentAt": OLD, "doneAt": OLD})
    r1 = items[-1]
    check("B add(open) → sentAt = created · 보낸 시각 값은 버림", r1["sentAt"] == r1["created"] != OLD and "doneAt" not in r1, r1)
    _, items = post({"action": "add", "text": "초안", "status": "draft"})
    r2 = items[-1]
    check("B add(draft) → sentAt 없음", "sentAt" not in r2, r2)
    _, items = post({"action": "send"})
    r2 = items[-1]
    check("B send → 초안에 sentAt", r2["status"] == "open" and r2["sentAt"] == r2["updated"], r2)
    a, b = r1["id"], r2["id"]

    # 전달 - 서버 길(request_status.mark_delivered → POST delivered)
    poke(a, updated=OLD)
    keys = [rc.request_key(r) for r in rc.open_requests()]
    track = rc.RequestTracker(quiet=0)
    track.poll()
    batch, reason = track.poll()
    check("B 감시 묶음 - 두 요청", reason == "quiet" and {r["id"] for r in batch} == {a, b}, (batch, reason))
    real_run, real_post, sent = rs.running_server, rs.post, []

    def fake_post(url, deck, payload, timeout=30):
        sent.append(payload)
        st, out = post(payload)
        if st != 200:
            raise OSError(st)
        return out
    rs.running_server, rs.post = (lambda: {"url": "http://x"}), fake_post
    try:
        rs.mark_delivered(batch, "manual", "터미널")
        c = cur()
        check("B 전달(서버 길) - deliveredAt · deliveredTo · status open · updated 그대로", len(sent) == 1 and c[a].get("deliveredAt") and c[a]["deliveredTo"] == {"kind": "manual", "label": "터미널"}
              and c[a]["status"] == "open" and c[a]["updated"] == OLD and c[b].get("deliveredAt"), c)
        check("B 전달 뒤 지문 불변 · 감시가 다시 내보내지 않음", keys == [rc.request_key(r) for r in rc.open_requests()] and [track.poll()[0] for _ in range(3)] == [None] * 3)
        poke(a, deliveredAt=OLD)
        v0 = server.ver(rq)
        rs.mark_delivered([r for r in batch if r["id"] == a], "manual", "터미널")
        check("B 같은 세션에 다시 전달 - 첫 시각 그대로 · 요청 파일 판 그대로", cur()[a]["deliveredAt"] == OLD and server.ver(rq) == v0)
        rs.mark_delivered([r for r in batch if r["id"] == a], "web", "web:claude")
        check("B 다른 세션에 다시 전달 - 첫 시각 그대로 · deliveredTo 만", cur()[a]["deliveredAt"] == OLD and cur()[a]["deliveredTo"]["kind"] == "web", cur()[a])
        poke(a, deliveredAt="2026-02-02T00:00:00")
        text0 = rq.read_text(encoding="utf-8")
        rs.post = lambda *x, **k: (_ for _ in ()).throw(OSError("옛 서버"))
        rs.mark_delivered(batch, "web", "web:claude")
        check("B 서버가 있는데 실패 → 예외 없음 · 파일에 직접 쓰지 않음", rq.read_text(encoding="utf-8") == text0)
    finally:
        rs.running_server, rs.post = real_run, real_post
    check("B delivered - kind 가 틀리면 400 · 허브 경유 403", post({"action": "delivered", "ids": [a], "to": {"kind": "x"}})[0] == 400
          and post({"action": "delivered", "ids": [a], "to": {"kind": "web"}}, via_hub=True)[0] == 403)
    v0 = server.ver(rq)
    post({"action": "delivered", "ids": ["없음"], "to": {"kind": "web"}})
    check("B delivered - 찍을 것이 없으면 요청 파일 판 그대로", server.ver(rq) == v0)

    # update 전이
    post({"action": "update", "id": a, "status": "working", "startedAt": OLD, "deliveredAt": OLD})
    c = cur()[a]
    check("B update working → startedAt 서버 시각(보낸 값 버림) · 전달 시각 남음", c["startedAt"] != OLD and c["deliveredAt"] != OLD, c)

    # 진행 - CLI(파일 길)
    v0, l0, u0 = server.ver(rq), server.live_ver("d1"), c["updated"]
    code, o, e = tool(env, "request_status.py", "d1", a, "--progress", "2/3 · 검사 중")
    item = next(r for r in get() if r["id"] == a)
    check("B CLI --progress → GET requests 의 live · 요청 파일에는 안 씀", code == 0 and (item.get("live") or {}).get("text") == "검사 중" and item["live"]["step"] == 2 and "live" not in cur()[a], (o, e, item))
    ver = get("version")
    check("B version - live 만 바뀌고 requests 판은 그대로", ver["live"] == server.live_ver("d1") != l0 and ver["requests"] == v0 and cur()[a]["updated"] == u0, ver)
    check("B 다른 요청에는 live 없음", "live" not in next(r for r in get() if r["id"] == b))
    code, o, e = tool(env, "request_status.py", "d1", a, "done", "--progress", "x")
    check("B CLI --progress 를 상태와 함께 → 거부", code != 0 and cur()[a]["status"] == "working", (o, e))

    _, items = post({"action": "update", "id": a, "status": "done", "reply": "끝"})
    c = cur()[a]
    check("B done → doneAt · live 지워짐(version 0)", c.get("doneAt") and server.live_ver("d1") == "0" and "live" not in next(r for r in items if r["id"] == a), c)
    code, o, e = tool(env, "request_status.py", "d1", a, "--progress", "늦음")
    check("B 끝난 요청의 진행은 거부", code != 0 and "처리 중이 아니다" in e, (o, e))
    s0 = c["sentAt"]
    post({"action": "update", "id": a, "status": "open"})
    c = cur()[a]
    check("B 사용자가 done → open → reopenedAt · askedAt 없음", c.get("reopenedAt") and "askedAt" not in c, c)
    post({"action": "update", "id": a, "status": "done"})
    check("B 다시 done 이어도 reopenedAt 남음", cur()[a].get("reopenedAt") == c["reopenedAt"])
    poke(a, reopenedAt=OLD)
    post({"action": "update", "id": a, "status": "open"})
    c = cur()[a]
    check("B 또 다시 열면 reopenedAt 새 값", c["reopenedAt"] != OLD, c)
    check("B 다시 open → 단계 시각 지움 · sentAt 은 남음", not [k for k in reqlive.STAGE_FIELDS if k in c] and c["sentAt"] == s0, c)
    post({"action": "update", "id": b, "reply": "답만"})
    check("B 상태 없는 update → 전달 시각 그대로", cur()[b].get("deliveredAt"), cur()[b])

    # 되물음 - 세션 도구가 답을 적어 open 으로(서버 길 = by session)
    ask = {"action": "update", "id": b, "status": "open", "reply": "어느 표인가요?", "by": "session"}
    post({**ask, "status": "working"})
    post(ask)
    c = cur()[b]
    check("B 세션이 open + 답 → askedAt · reopenedAt 없음", c.get("askedAt") and "reopenedAt" not in c, c)
    rs.stamp_delivered([c], [b], {"kind": "manual", "label": "x"})
    check("B 다시 전달되어도 askedAt 은 남음(감시가 저절로 다시 내보낸다)", c.get("askedAt") and c.get("deliveredAt"))
    post({**ask, "status": "working"})
    check("B 착수 → askedAt 지움", "askedAt" not in cur()[b])
    post(ask)
    poke(b, sentAt=None)
    items = list(cur().values())
    next(r for r in items if r["id"] == b).pop("sentAt")
    rq.write_text(json.dumps(items, ensure_ascii=False), encoding="utf-8")
    _, items = post({"action": "add", "text": "둘째 표요", "parent": b})
    c = cur()[b]
    check("B 후속 요청으로 답하면 원 요청의 askedAt 지움 · 옛 항목이면 sentAt = created", "askedAt" not in c and c["sentAt"] == c["created"] and c["status"] == "open", c)
    post({"action": "delete", "id": items[-1]["id"]})
    post(ask)
    post({"action": "update", "id": b, "status": "open"})
    check("B 사용자가 다시 보내면(open) askedAt 지움 · 끝난 적이 없으니 reopenedAt 없음", "askedAt" not in cur()[b] and "reopenedAt" not in cur()[b], cur()[b])

    # request_status 파일 길(서버 없음)
    code, o, e = tool(env, "request_status.py", "d1", b, "open", "--reply", "어느 쪽?")
    check("B 파일 길 open --reply → askedAt", cur()[b].get("askedAt"), (o, e, cur()[b]))
    code, o, e = tool(env, "request_status.py", "d1", a, "working")
    check("B 파일 길 working → startedAt", "(파일)" in o and cur()[a].get("startedAt"), (o, e))
    tool(env, "request_status.py", "d1", a, "--progress", "하는 중")
    code, o, e = tool(env, "request_status.py", "d1", a, "done", "--reply", "끝")
    check("B 파일 길 done → doneAt · live 지워짐", cur()[a].get("doneAt") and server.live_ver("d1") == "0", (o, e, cur()[a]))

    # wsession.reconcile - 처리하지 못한 working 을 open 으로
    tool(env, "request_status.py", "d1", b, "working")
    tool(env, "request_status.py", "d1", b, "--progress", "하다 끊김")
    p = wsession.WorkspaceProfile()
    un = p.reconcile([{"deck": "d1", "id": b}], None, 1, lambda *x, **k: None)
    c = cur()[b]
    check("B reconcile → open · 단계 시각 지움 · live 지워짐", un == [b] and c["status"] == "open" and not [k for k in reqlive.STAGE_FIELDS if k in c] and server.live_ver("d1") == "0", c)
    check("B reconcile 의 방치 사유는 되물음이 아니다(askedAt 없음 · sentAt 있음)", "askedAt" not in c and c.get("sentAt"), c)

    # 감시 실물(파일 길) - 전달 표시 뒤 한 번만
    code, o, e = tool(env, "watch_requests.py", "--stream", "--quiet", "0.3", "--interval", "0.3", "--ttl", "4", "--label", "감시 B")
    ev = events(o, "requests")
    c = cur()[b]
    check("B 수동 감시 --stream 4초 - 묶음 한 번", len(ev) == 1 and [i["id"] for i in ev[0]["items"]] == [b], (o, e))
    check("B 수동 감시 - deliveredTo 감시 이름(파일 길)", c.get("deliveredTo") == {"kind": "manual", "label": "감시 B"} and c["status"] == "open", (c, e))

    # 대기 중 요청의 글을 고치면 다시 내보내고 전달 시각도 새로
    k0 = rc.request_key({"deck": "d1", **cur()[b]})
    post({"action": "update", "id": b, "text": cur()[b]["text"]})
    check("B 같은 글로 update - 전달 표시 그대로", cur()[b].get("deliveredAt"), cur()[b])
    poke(b, deliveredAt=OLD)
    post({"action": "update", "id": b, "text": "고친 글"})
    c = cur()[b]
    check("B 글을 고치면 deliveredAt · deliveredTo 지움 · 지문이 바뀜(다시 내보냄)", "deliveredAt" not in c and "deliveredTo" not in c and rc.request_key({"deck": "d1", **c}) != k0, c)
    rs.mark_delivered([{"deck": "d1", "id": b}], "manual", "감시 B")
    check("B 다시 전달되면 새 deliveredAt", cur()[b].get("deliveredAt") not in (None, OLD), cur()[b])

    # 웹 세션 턴의 도구 신호 - open 인 채여도 보이고, 끝난 요청에는 안 적고, 턴이 끝나면 지운다
    post({"action": "update", "id": a, "status": "done"})
    poke(b, reply="물어 둔 답")
    p = wsession.WorkspaceProfile()
    p.mark_delivered = lambda *x: None
    seen = {}
    fake_turn(wsession.WebSession(p), [{"deck": "d1", "id": a}, {"deck": "d1", "id": b}], [("Read", "decks/d1.json"), ("Edit", "out/.studio/draft-d1.json")], lambda: seen.update({r["id"]: r for r in get()}))
    check("B 턴의 도구 → open 요청의 live.act · 끝난 요청에는 없음", seen[b]["status"] == "open" and ((seen[b].get("live") or {}).get("act") or {}).get("name") in ("Read", "Edit") and "live" not in seen[a], seen)
    check("B 턴이 끝나면 손대지 않은 open 요청의 신호도 지움", server.live_ver("d1") == "0" and cur()[b]["status"] == "open")
    check("감시 기본 대기 3초 - 수동 · 웹 같은 값", rc.QUIET == 3 and rc.RequestTracker().quiet == 3 and wsession.WorkspaceProfile().source().quiet == 3)

    # 적용된 엔진 요청이 원 요청을 다시 연다(서버 꺼짐 - 파일 직접)
    import engine_requests as q
    poke(a, reopenedAt=OLD)
    ok = q._origin_update(str(ws), "d1", a, {"status": "open", "engineNote": "n"})
    c = cur()[a]
    check("엔진 요청 적용 → 원 요청 open · 단계 시각 지움", ok and c["status"] == "open" and "doneAt" not in c and "startedAt" not in c and c["reopenedAt"] != OLD, c)


def main():
    with tmpfiles.temp_dir("reqlife") as t:
        t = Path(t).resolve()
        ws = t / "ws"
        (ws / "decks").mkdir(parents=True)
        (ws / "nexa-slide.json").write_text(json.dumps({"title": "reqlife", "port": 5758}), encoding="utf-8")
        for k in ("NEXA_SLIDE_SESSION", "NEXA_SLIDE_USER", "NEXA_SLIDE_WORKSPACE"):
            os.environ.pop(k, None)
        os.environ.update({"NEXA_SLIDE_USER_DIR": str(t / "user"), "NEXA_SLIDE_PROJECTS": str(t / "projects"), "NEXA_SLIDE_NO_OFFICE": "1", "PYTHONIOENCODING": "utf-8", "NEXA_TEST_CWD": str(ws)})
        eng_env = dict(os.environ)
        os.environ["NEXA_SLIDE_WORKSPACE"] = str(ws)
        side_file(t)
        act_writer()
        engine(eng_env)
        workspace(ws, dict(os.environ))
    print(f"\n{'통과' if not FAILS else '실패 ' + str(len(FAILS)) + ': ' + ' / '.join(FAILS)}", flush=True)
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
