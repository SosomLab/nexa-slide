# -*- coding: utf-8 -*-
"""수동 엔진 개발 세션 - 터미널의 Claude Code 세션이 엔진 요청 큐를 맡는다(웹 엔진 세션 대신). docs/dev/engine-request-design.md 수동 세션 절.

    python3 studio/watch_engine_requests.py --stream [--label "<이름>"]     # Monitor 로 실행 - 처리할 요청(open)이 생길 때마다 JSON 한 줄
    python3 studio/watch_engine_requests.py                                 # 1회: 지금 대기 중인 요청을 출력하고 끝

하트비트: 사용자 설정 폴더 hub/engine/.studio/session.json (kind=manual) - 시작 페이지 "서버 작업" 카드가 "수동 세션 · <이름>" 으로 보이고,
허브의 [세션 시작](웹 엔진 세션)은 이 감시가 살아 있는 동안 거절된다. 웹 엔진 세션이 살아 있으면 이 감시가 거절된다.
Monitor 를 건 세션(터미널·VS Code)이 닫히면 표준 출력의 읽는 쪽이 닫히므로 감시가 스스로 끝난다(1초 안에 stopped). --takeover 는 이전 수동 감시를 실제로 끝낸다.
이벤트: {"event":"request","item":{id,title,body,from,evidence,…},"triage":n}  - 처리는 docs/dev/engine-request-design.md 의 순서대로
         (worktree 에서 구현 → 검증 → 커밋 → python3 studio/engine_request.py status <id> done …).
       {"event":"triage","item":{…}}  - 승인 대기 요청이 생겼다(작업 공간 세션이 넣은 것). 수동 세션은 이것을 **사용자에게 보이고 승인을 묻는다** -
         사용자가 그렇다고 하면 python3 studio/engine_request.py approve <id> (그러면 곧 request 이벤트로 다시 온다), 아니라고 하면 reject <id> --reply "이유".
         세션이 스스로 승인하지 않는다. 허브 카드에서 관리자가 승인하는 길도 그대로다(먼저 한 쪽이 이긴다). --no-triage 로 이 알림을 끈다.
작업 공간이 없어도 된다(엔진 저장소 어디서나).
"""
import argparse
import json
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import engine_requests as q  # noqa: E402
import procutil  # noqa: E402

INTERVAL = 1.0


def _beat(hb, stopped=False):
    q.HEARTBEAT.parent.mkdir(parents=True, exist_ok=True)
    tmp = q.HEARTBEAT.with_name(q.HEARTBEAT.name + f".{os.getpid()}.tmp")
    tmp.write_text(json.dumps({**hb, "ts": time.time(), "last_seen": time.strftime("%Y-%m-%dT%H:%M:%S"), **({"stopped": True} if stopped else {})}, ensure_ascii=False), encoding="utf-8")
    for _ in range(10):  # Windows 는 허브가 읽는 순간 바꿔치기가 PermissionError - 잠깐 뒤 다시
        try:
            os.replace(tmp, q.HEARTBEAT)
            return
        except PermissionError:
            time.sleep(0.03)
    os.replace(tmp, q.HEARTBEAT)


_pid_alive = q.pid_alive


def main():
    for st in (sys.stdout, sys.stderr):
        try:
            st.reconfigure(encoding="utf-8", errors="replace")
        except Exception:  # noqa: BLE001
            pass
    ap = argparse.ArgumentParser(description="수동 엔진 개발 세션 - 엔진 요청 큐 감시")
    ap.add_argument("--stream", action="store_true", help="끝나지 않고 처리할 요청이 생길 때마다 JSON 한 줄")
    ap.add_argument("--wait", action="store_true", help="(1회 모드) 요청이 없으면 바로 끝내지 않고 생길 때까지 기다렸다가 내고 끝난다 - Monitor 가 없는 도구(Codex 등)의 반복용. --ttl 기본 600")
    ap.add_argument("--label", default=os.environ.get("NEXA_SLIDE_SESSION") or "Claude Code")
    ap.add_argument("--takeover", action="store_true", help="살아 있는 이전 수동 감시를 넘겨받는다(웹 엔진 세션은 넘겨받지 않는다)")
    ap.add_argument("--agent", default=None, help="이 감시를 띄운 AI(claude·codex …) - 카드에 표시. 기본: Claude Code 안이면 claude")
    ap.add_argument("--model", default=None, help="그 세션의 모델 ID(예: claude-fable-5-1) - 카드에 표시. 기본: NEXA_SLIDE_MODEL/ANTHROPIC_MODEL")
    ap.add_argument("--no-triage", action="store_true", help="승인 대기(triage) 요청을 알리지 않는다(관리자가 허브 카드에서만 승인)")
    ap.add_argument("--ttl", type=float, default=None, help="이 초 뒤 스스로 끝남(--stream 기본 1780, 0=끝없이)")
    a = ap.parse_args()
    cur = q.session_state()
    if cur.get("connected") and cur.get("kind") == "engine" and _pid_alive(cur.get("pid")):
        print(json.dumps({"event": "refused", "reason": "web-engine-session", "pid": cur.get("pid"), "label": cur.get("label"),
                          "hint": "허브가 띄운 웹 엔진 세션이 큐를 맡고 있다 - 시작 페이지 서버 작업 카드에서 [세션 중지] 뒤 다시"}, ensure_ascii=False), flush=True)
        return 2
    if cur.get("connected") and cur.get("pid") not in (None, os.getpid()) and _pid_alive(cur.get("pid")):
        if not a.takeover:
            print(json.dumps({"event": "refused", "reason": "already-watched", "pid": cur.get("pid"), "label": cur.get("label"),
                              "hint": "--takeover 로 넘겨받는다"}, ensure_ascii=False), flush=True)
            return 2
        if not procutil.kill_tree(cur.get("pid")):  # 넘겨받기 - 이전 감시를 실제로 끝낸다(둘이 같이 돌지 않게)
            print(json.dumps({"event": "refused", "reason": "takeover-failed", "pid": cur.get("pid"), "label": cur.get("label")}, ensure_ascii=False), flush=True)
            return 2
        print(json.dumps({"event": "takeover", "pid": cur.get("pid"), "label": cur.get("label")}, ensure_ascii=False), flush=True)
    hb = {"pid": os.getpid(), "label": a.label, "mode": "stream" if a.stream else "once", "interval": INTERVAL, "kind": "manual",
          "started": time.strftime("%Y-%m-%dT%H:%M:%S"), "cwd": os.getcwd(), "user": os.environ.get("NEXA_SLIDE_USER") or os.environ.get("USERNAME") or "local",
          **procutil.session_meta(a.agent, a.model)}  # agent·model·sessionId·entry - 카드에 모델·세션 ID
    ttl = a.ttl if a.ttl is not None else (1780 if a.stream else (600 if a.wait else 0))
    t0 = time.time()
    emitted = {}  # id → updated(변경이 있으면 다시 알린다)
    asked = {}  # 승인 대기 알림 - id → updated
    if a.stream:  # 연결 직후 한 줄 - Monitor 를 건 세션이 "연결됨 · 대기 n건" 을 바로 알 수 있게(요청은 아래 루프가 이어서 낸다)
        c0 = q.counts()
        print(json.dumps({"event": "idle", "connected": True, "label": a.label, "open": c0.get("open", 0), "triage": c0.get("triage", 0)}, ensure_ascii=False), flush=True)
    sw = procutil.StdoutWatch()
    try:
        while True:
            if sw.closed():  # Monitor 를 건 세션이 닫혔다(몇 초 연속 + 실제 쓰기 실패로 확인) - 고아로 남지 않게 끝낸다(finally 가 stopped 를 쓴다)
                return 0
            try:
                _beat(hb)
            except OSError as e:  # 하트비트 한 번 못 써도 감시는 계속(다음 초에 다시)
                print(f"하트비트 쓰기 실패(계속): {e}", file=sys.stderr, flush=True)
            c = q.counts()
            fresh = []
            all_items = q.load()
            for x in all_items:
                if x.get("status") == "open" and emitted.get(x["id"]) != x.get("updated"):
                    emitted[x["id"]] = x.get("updated")
                    fresh.append(x)
            for x in fresh:
                show = {k: x.get(k) for k in ("id", "title", "body", "from", "evidence", "priority", "created", "reply")}
                show["attachments"] = [f["path"] for f in q.attach_files(x["id"])]
                print(json.dumps({"event": "request", "item": show, "open": c.get("open", 0), "triage": c.get("triage", 0)}, ensure_ascii=False), flush=True)
            if fresh:  # 내보낸 직후 '전달됨' - updated 를 바꾸지 않는 길이라 다시 내보내지 않는다
                q.mark_delivered([x["id"] for x in fresh], "manual", a.label)
            if a.stream and not a.no_triage:  # 승인 대기 - 수동 세션이 연결돼 있으니 사용자가 여기서 확인·승인할 수 있게 알린다(승인은 사용자가 정한다)
                for x in all_items:
                    if x.get("status") == "triage" and asked.get(x["id"]) != x.get("updated"):
                        asked[x["id"]] = x.get("updated")
                        show = {k: x.get(k) for k in ("id", "title", "body", "from", "evidence", "priority", "created")}
                        show["attachments"] = [f["path"] for f in q.attach_files(x["id"])]
                        print(json.dumps({"event": "triage", "item": show, "open": c.get("open", 0), "triage": c.get("triage", 0),
                                          "hint": "사용자에게 보이고 승인을 묻는다 - 승인: engine_request.py approve <id> · 거절: reject <id> --reply 이유 (스스로 승인하지 않는다)"}, ensure_ascii=False), flush=True)
            if not a.stream and (fresh or not a.wait):  # 1회 모드: 요청을 냈거나(--wait 포함) 기다리지 않는 호출이면 끝. --wait 는 요청이 생길 때까지(또는 ttl) 돈다
                if not fresh:
                    print(json.dumps({"event": "idle", "open": c.get("open", 0), "triage": c.get("triage", 0)}, ensure_ascii=False), flush=True)
                return 0
            if ttl and time.time() - t0 > ttl:
                print(json.dumps({"event": "expired", "ttl": ttl, "hint": "다시 실행하면 이어진다"}, ensure_ascii=False), flush=True)
                return 0
            time.sleep(INTERVAL)
    except KeyboardInterrupt:
        return 0
    except (BrokenPipeError, OSError) as e:  # 표준 출력(Monitor 파이프)이 끊긴 것 - 조용히 끝내되 이유는 stderr 에
        print(f"감시 종료(출력 오류): {e}", file=sys.stderr, flush=True)
        return 0
    finally:
        try:
            _beat(hb, stopped=True)
        except OSError:
            pass


if __name__ == "__main__":
    import sessguard
    sessguard.refuse("watch_engine_requests")
    sys.exit(main())
