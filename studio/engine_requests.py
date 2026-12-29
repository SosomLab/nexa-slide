# -*- coding: utf-8 -*-
"""엔진 요청 큐 - 작업 공간 세션·사람·다른 세션이 nexa-slide 엔진 변경을 요청하고, 엔진 개발 세션(하나)이 순서대로 처리한다.
docs/dev/engine-request-design.md. 큐는 사용자 설정 폴더 hub/engine/requests.json(저장소 밖) - 여러 프로세스가 쓰므로 잠금 + 원자적 쓰기.

항목  {id, status, title, body, from: {kind: user|session|cli, ws, wsId, user, request, deck, slide}, evidence: [경로…], priority,
       created, updated, reply, branch, commit, test, appliedCommit, appliedAt, engineVersion, history: [{t, status, by}],
       deliveredAt?, deliveredTo?: {kind: manual|web, label}, startedAt?, doneAt?}  - 단계 시각(reqlive.py). 다시 open 이 되면 지운다(이전 값은 history)
       reopenedAt?  - 끝난 요청을 사람이 다시 연 때(남는다). 세션의 되물음은 awaiting
진행  처리 중 메모는 큐가 아니라 곁 파일 .studio/live.json(progress · reqlive.py)
상태  triage(세션이 넣음 - 관리자 승인 대기) → open → working → done → applied · rejected
      사람·CLI 가 넣은 것은 바로 open. 개발 세션이 꺼내면 working, 끝내면 done(+reply·commit) 또는 rejected. 관리자가 병합·재시작 뒤 applied.
"""
import datetime as dt
import json
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import reqlive  # noqa: E402
from filelock import FileLock  # noqa: E402
from paths import user_dir  # noqa: E402

ENGINE_DIR = user_dir() / "hub" / "engine"
QUEUE = ENGINE_DIR / "requests.json"
LOCK = ENGINE_DIR / "requests.lock"
STATUSES = ("triage", "open", "working", "done", "rejected", "applied")
TRANSITIONS = {"triage": ("open", "rejected"), "open": ("working", "rejected", "triage"), "working": ("done", "rejected", "open"),
               "done": ("applied", "open", "rejected"), "rejected": ("open",), "applied": ()}
MAX_BODY = 4000
ATTACH_DIR = ENGINE_DIR / "attach"  # 요청 첨부(허브 화면에서 올린 그림·파일) - <요청 id>/<파일>, 올리는 중에는 _new/<파일>
START_REQ = ENGINE_DIR / "start-request.json"  # 일반 사용자가 관리자에게 엔진 세션 시작을 요청한 기록 {at, by: [이름…], count}
HEARTBEAT = ENGINE_DIR / ".studio" / "session.json"  # 엔진 개발 세션(웹·수동)의 하트비트
LIVE = HEARTBEAT.with_name("live.json")  # 처리 중 요청의 진행 메모(reqlive) - 키 = 요청 번호
MARK_FIELDS = ("deliveredAt", "deliveredTo")  # mark() 로만 쓰는 필드


def _now():
    return dt.datetime.now().isoformat(timespec="seconds")


def _read():
    import procutil
    try:
        d = procutil.read_json(QUEUE)  # 다른 프로세스의 바꿔치기와 겹치면 다시 읽는다 - 한 번 실패를 빈 큐로 치면 그 뒤의 쓰기가 요청을 지운다
        if isinstance(d, dict) and isinstance(d.get("items"), list):
            return d
    except (OSError, ValueError):
        pass
    return {"next": 1, "items": []}


def _write(d):
    ENGINE_DIR.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix="requests.", suffix=".tmp", dir=str(ENGINE_DIR))
    with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
    import procutil
    if not procutil.replace_retry(tmp, QUEUE):  # Windows 는 읽는 쪽과 겹치면 PermissionError - 잠깐 뒤 다시
        raise PermissionError(f"엔진 요청 큐를 쓰지 못했다: {QUEUE}")


def session_state():
    """엔진 개발 세션이 살아 있는가 - 하트비트 파일로 본다(허브 프로세스 밖의 CLI 도 쓴다). {connected, kind, label, agent, model}
    requests_core.heartbeat_status 와 같은 판정이지만 그 모듈은 작업 공간(common)을 요구해 여기서 다시 적는다."""
    import time
    import procutil
    try:
        hb = procutil.read_json(HEARTBEAT)  # 감시가 1초마다 바꿔치기한다 - 겹친 순간의 읽기 실패를 '세션 없음'으로 치지 않는다
    except (OSError, ValueError):
        return {"connected": False}
    age = time.time() - float(hb.get("ts", 0))
    alive = not hb.get("stopped") and age <= float(hb.get("interval", 1)) * 4 + 2
    if alive and hb.get("kind") == "manual" and hb.get("pid") and not pid_alive(hb["pid"]):  # 강제 종료돼 stopped 를 못 쓴 수동 감시
        alive = False
    return {"connected": alive, "age": round(age, 1), **{k: hb.get(k) for k in ("kind", "label", "agent", "model", "user", "pid", "cwd", "started", "sessionId", "entry")}}


def pid_alive(pid):
    """그 pid 가 살아 있는가(Windows 는 OpenProcess - os.kill(pid, 0) 은 Windows 에서 프로세스를 죽이므로 쓰지 않는다)."""
    try:
        pid = int(pid)
    except (TypeError, ValueError):
        return False
    if os.name == "nt":
        import ctypes
        h = ctypes.windll.kernel32.OpenProcess(0x1000, False, pid)
        if not h:
            return False
        code = ctypes.c_ulong()
        ok = ctypes.windll.kernel32.GetExitCodeProcess(h, ctypes.byref(code))
        ctypes.windll.kernel32.CloseHandle(h)
        return bool(ok) and code.value == 259  # STILL_ACTIVE - 끝났지만 핸들이 남아 열리는 프로세스는 죽은 것으로
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def pending_note(status="open"):
    """요청을 넣은 쪽에 돌려줄 안내 - 세션이 꺼져 있으면 처리되지 않는다는 말(넣는 것 자체는 세션이 없어도 된다)."""
    st = session_state()
    if st.get("connected"):
        return ""
    return "엔진 개발 세션이 꺼져 있어 관리자가 시작해야 처리됩니다" + (" (관리자 승인도 필요)" if status == "triage" else "")


def start_request():
    """관리자에게 보낸 세션 시작 요청(없으면 None)."""
    try:
        d = json.loads(START_REQ.read_text(encoding="utf-8"))
        return d if isinstance(d, dict) and d.get("at") else None
    except (OSError, ValueError):
        return None


def request_start(user):
    """일반 사용자가 [관리자에게 시작 요청] - 같은 요청은 묶는다(처음 시각 유지, 사용자 목록·횟수 누적)."""
    with FileLock(LOCK):
        d = start_request() or {"at": _now(), "by": [], "count": 0}
        if user and user not in d["by"]:
            d["by"].append(str(user)[:40])
        d["count"] = int(d.get("count") or 0) + 1
        d["last"] = _now()
        ENGINE_DIR.mkdir(parents=True, exist_ok=True)
        START_REQ.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
        return d


def clear_start_request():
    try:
        START_REQ.unlink()
    except OSError:
        pass


def attach_files(rid):
    """요청의 첨부 파일 목록 [{path(절대), name, size}]."""
    d = ATTACH_DIR / str(rid)
    if not d.is_dir():
        return []
    return [{"path": str(p), "name": p.name, "size": p.stat().st_size} for p in sorted(d.iterdir()) if p.is_file()]


def claim_attachments(rid, names):
    """_new/ 에 올려 둔 파일을 요청 폴더로 옮기고 evidence 에 쓸 경로(사용자 설정 폴더 기준 상대) 목록을 돌려준다."""
    out = []
    src = ATTACH_DIR / "_new"
    dst = ATTACH_DIR / str(rid)
    for n in names or []:
        n = Path(str(n)).name
        p = src / n
        if not n or not p.is_file():
            continue
        dst.mkdir(parents=True, exist_ok=True)
        os.replace(p, dst / n)
        out.append(f"attach/{rid}/{n}")
    return out


def load():
    """항목 목록(읽기만)."""
    return _read()["items"]


def get(rid):
    return next((x for x in load() if x.get("id") == int(rid)), None)


def counts():
    c = {s: 0 for s in STATUSES}
    for x in load():
        c[x.get("status", "open")] = c.get(x.get("status", "open"), 0) + 1
    return c


def add(title, body="", kind="user", user=None, ws=None, ws_id=None, request=None, deck=None, slide=None, evidence=None, priority=0):
    """요청을 넣는다. kind=session 은 triage, 그 밖은 open. 같은 원 요청의 세션 덧붙임은 triage 에만 붙인다."""
    title = " ".join(str(title or "").split())[:200]
    body = str(body or "")[:MAX_BODY]
    if not title:
        raise ValueError("제목을 준다")
    if kind not in ("user", "session", "cli"):
        raise ValueError("kind = user|session|cli")
    with FileLock(LOCK):
        d = _read()
        if ws and request:  # 중복 - 승인 대기 세션 요청에만 덧붙인다
            matches = [x for x in d["items"] if x.get("status") in ("triage", "open", "working")
                       and (x.get("from") or {}).get("ws") == str(ws) and (x.get("from") or {}).get("request") == request]
            target = next((x for x in matches if x.get("status") == "triage"), None) if kind == "session" else (matches[0] if matches else None)
            if target:
                target["body"] = (target.get("body") or "") + f"\n\n--- 덧붙임 {_now()} ---\n{body}"
                target["updated"] = _now()
                _write(d)
                return target
            if kind == "session":
                approved = next((x for x in reversed(matches) if x.get("status") in ("open", "working")), None)
                if approved:
                    body = f"기존 승인 요청 #{approved['id']}에 대한 추가 요청입니다.\n\n{body}"
        item = {"id": d["next"], "status": "triage" if kind == "session" else "open", "title": title, "body": body,
                "from": {"kind": kind, "ws": str(ws) if ws else None, "wsId": ws_id, "user": user, "request": request, "deck": deck, "slide": slide},
                "evidence": [str(e) for e in (evidence or [])][:10], "priority": int(priority or 0), "created": _now(), "updated": _now(),
                "reply": "", "branch": None, "commit": None, "test": None, "appliedCommit": None, "appliedAt": None, "engineVersion": None,
                "history": [{"t": _now(), "status": "triage" if kind == "session" else "open", "by": user or kind}]}
        d["next"] += 1
        d["items"].append(item)
        _write(d)
        return item


ENGINE = Path(__file__).resolve().parent.parent  # 이 큐를 다루는 엔진(허브가 도는 체크아웃 = 운영 main)


def landed(commit):
    """처리 커밋이 이 엔진의 HEAD 에 들어 있는가 - True(들어 있음) · False(없음) · None(알 수 없음: git 없음·저장소 아님·모르는 커밋).
    들어 있음 = HEAD 의 조상이거나, **같은 내용의 커밋이 이미 HEAD 에 있다**(다른 브랜치를 거쳐 cherry-pick 으로 들어간 것 - git cherry 의 '-')."""
    import subprocess
    if not commit or str(commit).startswith("-"):
        return None
    try:
        r = subprocess.run(["git", "merge-base", "--is-ancestor", str(commit), "HEAD"], cwd=str(ENGINE), capture_output=True, timeout=20)
        if r.returncode == 0:
            return True
        if r.returncode != 1:
            return None
        c = subprocess.run(["git", "cherry", "HEAD", str(commit), str(commit) + "~1"], cwd=str(ENGINE), capture_output=True, text=True, timeout=20)
    except (OSError, subprocess.SubprocessError):
        return None
    lines = [l for l in (c.stdout or "").splitlines() if l.strip()] if c.returncode == 0 else []
    return bool(lines) and all(l.startswith("-") for l in lines)


def unmerged(commit):
    """처리 커밋이 이 엔진의 HEAD 에 아직 들어 있지 않으면 True. 판단할 수 없으면 False - 막지 않는다."""
    return landed(commit) is False


_LOADED = dt.datetime.now().timestamp()  # 이 프로세스가 코드를 읽은 때 - 그 뒤에 .py 가 바뀌었으면 도는 서버는 옛 코드다
_SETTLED = [0.0]


def settle(by="auto"):
    """완료(적용 대기)인데 처리 커밋의 내용이 이미 이 엔진에 들어 있는 요청을 적용됨으로 닫는다(배포 카드를 거치지 않고 main 에 병합된 경우 - 따로 누를 것이 없게).
    도는 서버가 옛 코드면(.py 가 프로세스 시작 뒤에 바뀜 - 재시작 전) 하지 않는다: 적용됨은 원 요청을 다시 열어 새 기능을 쓰게 하므로. 10초에 한 번만 본다. 돌려주는 값 = 닫은 id 목록"""
    import subprocess
    now = dt.datetime.now().timestamp()
    if now - _SETTLED[0] < 10:
        return []
    _SETTLED[0] = now
    todo = [x for x in load() if x.get("status") == "done" and x.get("commit")]
    if not todo:
        return []
    try:
        if max(p.stat().st_mtime for p in (ENGINE / "studio").glob("*.py")) > _LOADED:
            return []
        head = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=str(ENGINE), capture_output=True, text=True, timeout=20).stdout.strip()
    except (OSError, ValueError, subprocess.SubprocessError):
        return []
    out = []
    for x in todo:
        if landed(x["commit"]) is True:
            try:
                update(x["id"], status="applied", by=by, appliedCommit=head)
                out.append(x["id"])
            except ValueError:
                pass
    return out


def update(rid, status=None, by=None, **fields):
    """상태 전이(TRANSITIONS 안에서만)와 필드 갱신(reply·branch·commit·test·appliedCommit·engineVersion·priority·title·body).
    applied 는 처리 커밋이 이 엔진에 병합된 뒤에만 - applied 는 되돌릴 수 없고, 원 요청(작업 공간)이 "적용됨" 으로 다시 열려 없는 기능을 쓰려 한다(#23)."""
    with FileLock(LOCK):
        d = _read()
        x = next((x for x in d["items"] if x.get("id") == int(rid)), None)
        if not x:
            raise ValueError(f"없는 요청: {rid}")
        changed = None
        if status:
            if status not in STATUSES:
                raise ValueError(f"상태는 {'|'.join(STATUSES)}")
            if status != x["status"] and status not in TRANSITIONS.get(x["status"], ()):
                raise ValueError(f"{x['status']} → {status} 로 바꿀 수 없다")
            if status == "applied" and x["status"] != "applied" and unmerged(x.get("commit")):
                raise ValueError(f"처리 커밋 {x.get('commit')}({x.get('branch') or '브랜치 모름'})이 이 엔진에 아직 병합되지 않았다 - 먼저 [배포](또는 main 에 병합)한 뒤 적용됨으로 바꾼다")
        now = _now()
        if by != "engine-session":  # 세션 밖(사람·허브·CLI)이 손대면 "세션이 되돌려 답을 기다리는 중" 표시를 지운다 → 큐가 다시 보낸다(wsession EngineQueueSource)
            x.pop("awaiting", None)
        if status:
            if status != x["status"]:
                changed = status
                reqlive.stamp_status(x, x["status"], status, now)  # startedAt · doneAt · 다시 열리면 단계 시각을 지움
                if status == "open" and x["status"] in ("done", "rejected") and by != "engine-session":
                    x["reopenedAt"] = now
                x["status"] = status
                x["history"].append({"t": now, "status": status, "by": by or "?"})
                if status == "applied":
                    x["appliedAt"] = now
                if status == "open" and by == "engine-session":  # 세션이 질문·실패로 되돌림 - 사람이 손대기 전에는 다시 보내지 않는다(무한 반복 방지, 0.22.27)
                    x["awaiting"] = True
        for k, v in fields.items():
            if k == "commit" and str(v or "").lower() == "auto":  # 세션이 커밋을 허브에 맡김(Codex) - 허브가 reconcile 에서 실제 해시를 적는다
                continue
            if k in ("reply", "branch", "commit", "test", "appliedCommit", "engineVersion", "title", "body") and v is not None:
                x[k] = str(v)[:MAX_BODY if k == "body" else 500]
            elif k == "priority" and v is not None:
                x["priority"] = int(v)
            elif k == "evidence" and v is not None:  # 첨부를 요청 폴더로 옮긴 뒤 경로를 덧붙일 때
                x["evidence"] = [str(e) for e in v][:20]
        x["updated"] = now
        _write(d)
    if status and status != "working":  # 끝났거나 되돌아간 요청의 진행 메모는 지운다
        reqlive.clear(LIVE, [x["id"]])
    if changed in ("done", "applied", "rejected"):  # 잠금 밖에서 - 원 요청(작업 공간)에 알리거나 다시 연다
        resume_origin(x, changed)
    return x


def mark(rid, **fields):
    """상태가 아닌 표시(MARK_FIELDS)만 적는다 - updated · history · awaiting 을 건드리지 않는다.
    update() 를 쓰면 updated 가 바뀌어 수동 감시가 같은 요청을 다시 내보내고, awaiting 이 지워져 세션이 되돌린 요청이 다시 돈다."""
    bad = [k for k in fields if k not in MARK_FIELDS]
    if bad:
        raise ValueError(f"mark 로 쓸 수 없는 필드: {', '.join(bad)}")
    with FileLock(LOCK):
        d = _read()
        x = next((x for x in d["items"] if x.get("id") == int(rid)), None)
        if not x:
            raise ValueError(f"없는 요청: {rid}")
        for k, v in fields.items():
            if v is None:
                x.pop(k, None)
            else:
                x[k] = v
        _write(d)
        return x


def mark_delivered(ids, kind, label, at=None):
    """감시·웹 세션이 요청을 세션에 넘긴 직후 - deliveredAt · deliveredTo(이미 있으면 첫 시각을 두고 받은 세션만 - reqlive.set_delivered). 표시는 부가 정보라 실패해도 예외를 내지 않는다(감시가 멈추지 않게)."""
    ok = []
    for rid in ids:
        try:
            x = get(rid)
            if not x:
                raise ValueError(f"없는 요청: {rid}")
            if reqlive.set_delivered(x, reqlive.delivered_to(kind, label), at):  # 값이 같으면 큐 파일을 쓰지 않는다
                mark(rid, deliveredAt=x["deliveredAt"], deliveredTo=x["deliveredTo"])
            ok.append(rid)
        except (OSError, ValueError) as e:
            print(f"전달 표시 실패(계속) #{rid}: {e}", file=sys.stderr, flush=True)
    return ok


def progress(rid, text, step=None, total=None, by=None):
    """처리 중 메모 한 줄(live.json) - 큐 파일(상태 · reply · updated)은 바꾸지 않는다. 끝난 요청에는 적지 않는다."""
    active = {str(x.get("id")) for x in load() if x.get("status") in reqlive.ACTIVE}
    if str(int(rid)) not in active:
        x = get(rid)
        raise ValueError(f"없는 요청: {rid}" if not x else f"#{rid} 은 처리 중이 아니다(지금 {x.get('status')}) - 진행 메모는 open · working 에만")
    return reqlive.set_(LIVE, int(rid), text, step, total, by, keep=lambda k: k in active)


def act(ids, name, summary="", t=None):
    """웹 엔진 세션의 턴이 지금 쓰는 도구(live.json 의 act) - 세션 프로세스 밖(허브)에서 적으므로 샌드박스와 상관없다. 큐 파일은 바꾸지 않는다."""
    active = []

    def keep(k):  # 잠금 안에서 처음 물을 때 큐를 읽는다(reqlive.set_act)
        if not active:
            active.append({str(x.get("id")) for x in load() if x.get("status") in reqlive.ACTIVE})
        return k in active[0]
    return reqlive.set_act(LIVE, [int(i) for i in ids], name, summary, t, keep=keep)


def with_live(items):
    """API 용 - 항목에 live(진행 메모)를 합친 목록."""
    return reqlive.attach(items, LIVE, lambda x: x.get("id"))


# ---------- 원 요청(작업 공간 requests.json) 연결·재개 - from.ws·from.deck·from.request 가 있는 세션 요청만
def _origin_update(ws, deck, rid, fields):
    """작업 공간 요청 하나를 고친다 - 서버가 떠 있으면 POST /api/requests/<deck>(WRITE_LOCK 안), 아니면 파일을 직접 고친다. 실패하면 False."""
    import json as _json
    import urllib.request
    try:
        import hub
        st = hub.server_state(ws)
        if st.get("running") and st.get("url"):
            req = urllib.request.Request(f"{st['url'].rstrip('/')}/api/requests/{deck}", data=_json.dumps({"action": "update", "id": rid, **fields}).encode("utf-8"),
                                         method="POST", headers={"Content-Type": "application/json", "Origin": st["url"].rstrip("/")})
            with urllib.request.urlopen(req, timeout=20):
                return True
        cfg = hub.load_ws_config(ws)
        rp = Path(ws) / cfg.get("decks", "decks") / f"{deck}.requests.json"
        items = _json.loads(rp.read_text(encoding="utf-8")) if rp.is_file() else []
        hit = False
        for r in items:
            if r.get("id") == rid:
                if fields.get("status"):  # 서버가 찍는 것과 같은 규칙(server.api_post_requests update)
                    reqlive.stamp_sent(r, r.get("status"), fields["status"])
                    reqlive.stamp_open(r, r.get("status"), fields["status"])
                    reqlive.stamp_status(r, r.get("status"), fields["status"])
                for k, v in fields.items():
                    if v is None:
                        r.pop(k, None)
                    else:
                        r[k] = v
                r["updated"] = _now(); hit = True
        if hit:
            rp.write_text(_json.dumps(items, ensure_ascii=False, indent=1), encoding="utf-8")
        return hit
    except Exception:  # noqa: BLE001 - 연결은 부가 기능, 큐 자체는 이미 바뀌었다
        return False


def _origin_of(item):
    f = item.get("from") or {}
    if f.get("kind") == "session" and f.get("ws") and f.get("deck") and f.get("request"):
        return f["ws"], f["deck"], f["request"]
    return None


def link_origin(item):
    """add 직후 - 원 요청에 engineRequest(번호)를 적어 편집기 카드에 '엔진 요청 #N' 배지가 보이게."""
    o = _origin_of(item)
    return bool(o) and _origin_update(o[0], o[1], o[2], {"engineRequest": int(item["id"])})


def resume_origin(item, status):
    """상태 변화에 따라 원 요청에 알리고(done) 다시 연다(applied) - applied 는 운영 서버에 반영된 뒤이므로 그때 status 를 open 으로 돌려 작업 공간 세션이 이어서 처리한다."""
    o = _origin_of(item)
    if not o:
        return False
    ws, deck, rid = o
    n = item["id"]
    if status == "done":
        note = f"엔진 요청 #{n} 처리됨" + (f"(커밋 {item.get('commit')})" if item.get("commit") else "") + " - 운영 서버에 적용(재시작)되면 다시 처리합니다."
        return _origin_update(ws, deck, rid, {"engineNote": note})
    if status == "applied":
        note = f"엔진 요청 #{n} 적용됨" + (f"(main {item.get('appliedCommit')})" if item.get("appliedCommit") else "") + " - 다시 처리합니다."
        return _origin_update(ws, deck, rid, {"status": "open", "engineNote": note})
    if status == "rejected":
        return _origin_update(ws, deck, rid, {"engineNote": f"엔진 요청 #{n} 거절됨" + (f" - {item.get('reply')}" if item.get("reply") else "")})
    return False


def reclaim_stale(by="hub"):
    """엔진 세션이 끊긴 채 남은 working 항목을 open 으로 되돌린다(새 엔진 세션 시작 때 - 허브가 죽거나 재시작되면 reconcile 이 돌지 않아 working 이 고아로 남았다, 0.22.28).
    되돌린 항목 id 목록을 돌려준다. awaiting 은 켜지 않으므로 새 세션이 바로 다시 받는다."""
    out = []
    for x in load():
        if x.get("status") == "working":
            update(x["id"], status="open", by=by, reply=(x.get("reply") or "") + "\n[세션이 끊겨 되돌림] 새 엔진 세션이 이어서 처리한다")
            out.append(x["id"])
    return out


def next_open():
    """개발 세션이 다음에 처리할 요청 - open 중 priority 큰 것, 같으면 먼저 들어온 것. working 이 있으면 그것(한 번에 하나)."""
    items = load()
    w = [x for x in items if x.get("status") == "working"]
    if w:
        return w[0]
    o = sorted((x for x in items if x.get("status") == "open"), key=lambda x: (-int(x.get("priority") or 0), x["id"]))
    return o[0] if o else None


def remove(rid):
    with FileLock(LOCK):
        d = _read()
        n = len(d["items"])
        d["items"] = [x for x in d["items"] if x.get("id") != int(rid)]
        if len(d["items"]) == n:
            raise ValueError(f"없는 요청: {rid}")
        _write(d)
    import shutil
    shutil.rmtree(ATTACH_DIR / str(int(rid)), ignore_errors=True)  # 첨부도 같이(남으면 고아)
    reqlive.clear(LIVE, [int(rid)])


def tidy_scan(new_age_hours=24):
    """첨부 정리 보고 - 큐에 없는 요청의 attach/<id>/ 와, 올려만 두고 요청에 붙지 않은 _new/ 파일(new_age_hours 보다 오래된 것)."""
    import time
    ids = {str(x.get("id")) for x in load()}
    items = []
    if ATTACH_DIR.is_dir():
        now = time.time()
        for d in sorted(ATTACH_DIR.iterdir()):
            if d.name == "_new":
                for f in sorted(d.iterdir()):
                    if f.is_file() and now - f.stat().st_mtime > new_age_hours * 3600:
                        items.append({"path": f"attach/_new/{f.name}", "size": f.stat().st_size, "reason": "요청에 붙지 않은 올린 파일(하루 지남)"})
            elif d.is_dir() and d.name not in ids:
                size = sum(f.stat().st_size for f in d.rglob("*") if f.is_file())
                items.append({"path": f"attach/{d.name}", "size": size, "reason": f"큐에 없는 요청 #{d.name} 의 첨부"})
    return {"items": items, "total": sum(i["size"] for i in items)}


def tidy_clean(new_age_hours=24):
    """tidy_scan 이 보고한 것을 지운다 → {removed, size}."""
    import shutil
    rep = tidy_scan(new_age_hours)
    n = size = 0
    for it in rep["items"]:
        p = ENGINE_DIR / it["path"]
        try:
            if p.is_dir():
                shutil.rmtree(p)
            elif p.is_file():
                p.unlink()
            n += 1; size += it["size"]
        except OSError:
            continue
    return {"removed": n, "size": size}
