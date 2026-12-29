# -*- coding: utf-8 -*-
"""요청 수명 주기 - 단계 시각의 규칙과 진행 메모 곁 파일(live.json). 엔진 요청 큐(engine_requests)와 작업 공간 요청(server · request_status · wsession)이 같이 쓴다.

단계  접수(created · sentAt) → 전달(deliveredAt · deliveredTo) → 착수(startedAt) → 진행(live.json) → 완료(doneAt)
시각  요청 레코드에 영구 기록 - 상태가 실제로 바뀔 때 쓰는 쪽(서버·도구)이 스스로 찍는다(클라이언트가 보낸 값은 받지 않는다).
진행  자주 바뀌므로 요청 파일이 아니라 곁 파일에 - 엔진 hub/engine/.studio/live.json · 작업 공간 out/.studio/live.json
      {"<키>": {"text", "step", "total", "t", "by", "act"?}} - 키는 엔진 = 요청 번호, 작업 공간 = "<덱>/<요청 id>". 지금 처리 중인 요청 것만 남는다.
      text·step·total = 세션이 적은 글, act {name, summary, t} = 웹 세션의 턴이 지금 쓰는 도구(wsession 이 저절로 적는다), t = 둘 가운데 마지막 신호 시각
작업 공간(common)을 불러오지 않는다 - 엔진 큐는 작업 공간 없이 돈다.
"""
import datetime as dt
import hashlib
import json
import os
import re
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import procutil  # noqa: E402
from filelock import FileLock  # noqa: E402

STAGE_FIELDS = ("deliveredAt", "deliveredTo", "startedAt", "doneAt")  # 다시 열리면 지우는 것(sentAt · reopenedAt 은 남는다)
ACTIVE = ("open", "working")  # 진행 메모를 받고 보여 주는 상태
MAX_TEXT = 200
STEP_RX = re.compile(r"^\s*(\d{1,3})\s*/\s*(\d{1,3})(?:\s*[·:|–]\s*|\s+-\s+|\s*$)")  # "2/3 · 검사 중" - 구분자가 있어야 단계로 본다("12/25 회의록" 은 글)


def now():
    return dt.datetime.now().isoformat(timespec="seconds")


# ---------- 단계 시각 ----------
def stamp_status(rec, old, new, t=None):
    """상태가 old → new 로 바뀐 레코드에 시각을 찍는다(status 자체는 부르는 쪽이 쓴다). 바뀌지 않았으면 아무것도 하지 않는다."""
    if new == old:
        return
    t = t or now()
    if new == "working":
        rec["startedAt"] = t
        rec.pop("doneAt", None)
    elif new == "done":
        rec["doneAt"] = t
    elif new in ("open", "triage", "draft"):
        for k in STAGE_FIELDS:
            rec.pop(k, None)


def stamp_sent(rec, old, new, t=None):
    """작업 공간 요청만 - 초안(draft)이거나 새로 만든(None) 것이 대기(open)가 된 때."""
    if new == "open" and old in (None, "draft"):
        rec["sentAt"] = t or now()


def stamp_open(rec, old, new, session=False, reply=None, t=None):
    """작업 공간 요청만 - 다시 열기(reopenedAt)와 되물음(askedAt)을 가른다. status 를 준 갱신마다 부른다(old == new 여도).
    세션이 답을 적어 open 으로 = 되물음 · 사람이 끝난 것을 open 으로 = 다시 열기(다음 완료 때도 남고, 또 다시 열면 새 값) · 그 밖의 갱신은 되물음을 끝낸다."""
    t = t or now()
    if new == "open" and session and str(reply or "").strip():
        rec["askedAt"] = t
        return
    settle_ask(rec)
    if new == "open" and old == "done" and not session:
        rec["reopenedAt"] = t


def settle_ask(rec):
    """되물음이 끝났다(사용자가 답함 · 다시 보냄 · 착수 · 완료 · 방치되어 되돌림). sentAt 이 없는 옛 항목에는 created 로 채운다 -
    화면이 새 칸이 없는 항목만 '답이 있으면 질문'으로 짐작하므로(nexa-reqstage.js), 답한 뒤에 다시 질문으로 보이지 않게."""
    rec.pop("askedAt", None)
    if rec.get("status") != "draft" and rec.get("created"):
        rec.setdefault("sentAt", rec["created"])


def text_edited(rec, text):
    """작업 공간 요청만 - 대기 중 요청의 글을 고치면 감시가 다시 내보낸다(지문이 바뀐다). 앞 글의 전달 표시를 지워 다음 전달 때 새로 찍히게. 글을 쓰기 전에 부른다."""
    if rec.get("status") == "open" and text != rec.get("text"):
        rec.pop("deliveredAt", None)
        rec.pop("deliveredTo", None)


def set_delivered(rec, to, t=None):
    """전달 표시 - 첫 전달 시각은 그대로 둔다(감시는 약 30분마다 다시 걸리며 열린 요청을 다시 내보낸다). 받은 세션이 바뀌었으면 deliveredTo 만. 바뀐 것이 있으면 True."""
    if rec.get("deliveredAt") and rec.get("deliveredTo") == to:
        return False
    rec.setdefault("deliveredAt", t or now())
    rec["deliveredTo"] = dict(to)
    return True


def delivered_to(kind, label):
    """deliveredTo 값 {kind: manual|web, label}."""
    if kind not in ("manual", "web"):
        raise ValueError("kind = manual|web")
    return {"kind": kind, "label": " ".join(str(label or "").split())[:80]}


# ---------- 진행 메모(live.json) ----------
def read(path):
    """{키: 진행} - 없거나 못 읽으면 {}."""
    try:
        d = procutil.read_json(path)
    except (OSError, ValueError):
        return {}
    return {k: v for k, v in d.items() if isinstance(v, dict)} if isinstance(d, dict) else {}


def _write(path, d):
    fd, tmp = tempfile.mkstemp(prefix=path.name + ".", suffix=".tmp", dir=str(path.parent))
    with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
        json.dump(d, f, ensure_ascii=False)
    if not procutil.replace_retry(tmp, path):
        raise OSError(f"진행 메모를 쓰지 못했다: {path}")


def _lock(path):
    return FileLock(path.with_name("live.lock"))


def parse(text, step=None, total=None):
    """(글, step, total) - step·total 을 따로 주지 않았으면 글 앞의 "n/N ·" 을 단계로 읽는다."""
    text = " ".join(str(text or "").split())
    if step is None and total is None:
        m = STEP_RX.match(text)
        if m and 0 < int(m.group(2)) and int(m.group(1)) <= int(m.group(2)):
            step, total, text = int(m.group(1)), int(m.group(2)), text[m.end():]
    if step is not None and step < 0 or total is not None and total < 1 or step is not None and total is not None and step > total:
        raise ValueError("--step 은 0 이상, --total 은 1 이상이고 step 은 total 을 넘지 않는다")
    if not text and step is None:
        raise ValueError("진행 글을 준다")
    return text[:MAX_TEXT], step, total


def set_(path, key, text, step=None, total=None, by=None, keep=None):
    """진행 한 줄을 적는다(앞의 것을 바꾼다) → 적은 값. keep(키) 가 거짓인 다른 키(없어졌거나 끝난 요청)는 이때 청소한다."""
    path, key = Path(path), str(key)
    text, step, total = parse(text, step, total)
    rec = {"text": text, "step": step, "total": total, "t": now(), "by": str(by or "session")[:80]}
    path.parent.mkdir(parents=True, exist_ok=True)
    with _lock(path):
        was = read(path)
        d = {k: v for k, v in was.items() if k != key and (keep is None or keep(k))}
        if (was.get(key) or {}).get("act"):
            rec["act"] = was[key]["act"]
        d[key] = rec
        _write(path, d)
    return rec


def set_act(path, keys, name, summary="", t=None, keep=None):
    """지금 쓰는 도구를 여러 요청에 한 번에 적는다 - 세션이 적은 글·단계는 그대로 두고 act 와 t(마지막 신호)만. → 적은 키 목록.
    keep(키) 가 거짓인 키는 적지 않고 청소한다 - 잠금 안에서 보므로, 그 사이 끝난 요청에 다시 적어 남기지 않는다(끝내는 쪽은 상태를 쓴 뒤 clear 한다).
    요약은 첫 줄만 200자 - 여러 줄 명령(heredoc)의 본문을 싣지 않는다."""
    path, t = Path(path), t or now()
    line = next((x for x in str(summary or "").splitlines() if x.strip()), "")
    act = {"name": " ".join(str(name or "").split())[:80], "summary": " ".join(line.split())[:MAX_TEXT], "t": t}
    path.parent.mkdir(parents=True, exist_ok=True)
    with _lock(path):
        d = {k: v for k, v in read(path).items() if keep is None or keep(k)}
        hit = [k for k in map(str, keys) if keep is None or keep(k)]
        if not hit:
            return []
        for k in hit:
            old = d.get(k) or {"text": "", "step": None, "total": None, "by": "tool"}
            d[k] = {**old, "act": act, "t": max(str(old.get("t") or ""), t)}
        _write(path, d)
    return hit


def clear(path, keys):
    """키들을 지운다 - 진행 메모는 부가 정보라 실패해도 예외를 내지 않는다(보여 줄 때도 처리 중인 요청 것만 보인다)."""
    path, keys = Path(path), {str(k) for k in keys}
    try:
        if not path.is_file() or not keys & set(read(path)):
            return False
        with _lock(path):
            d = read(path)
            left = {k: v for k, v in d.items() if k not in keys}
            if len(left) == len(d):
                return False
            _write(path, left)
        return True
    except OSError as e:
        print(f"진행 메모 지우기 실패(계속): {e}", file=sys.stderr)
        return False


def attach(items, path, key):
    """항목마다 live 를 합친 새 목록 - key(항목) 의 진행이 있고 처리 중(open · working)일 때만. 원래 항목은 바꾸지 않는다(파일에 다시 쓰일 수 있다)."""
    d = read(path) if items else {}
    if not d:
        return items
    out = []
    for x in items:
        v = d.get(str(key(x))) if isinstance(x, dict) and x.get("status") in ACTIVE else None
        out.append({**x, "live": v} if v else x)
    return out


_SEEN = {}  # 파일 → (판, 내용) - 0.5초마다 보는 SSE 가 바뀌었을 때만 읽게


def version(path, prefix=""):
    """prefix 로 시작하는 키들의 판(짧은 해시) - 하나도 없으면 "0". 다른 덱의 진행이 바뀌어도 이 값은 그대로다."""
    path = Path(path)
    try:
        st = path.stat()
    except OSError:
        return "0"
    sig = (st.st_mtime_ns, st.st_size, st.st_ino)
    seen = _SEEN.get(str(path))
    if not seen or seen[0] != sig:
        seen = _SEEN[str(path)] = (sig, read(path))
    mine = {k: v for k, v in seen[1].items() if k.startswith(prefix)}
    return hashlib.sha1(json.dumps(mine, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()[:12] if mine else "0"
