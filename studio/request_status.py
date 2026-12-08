# -*- coding: utf-8 -*-
"""요청의 상태·답을 쓴다 - AI 세션이 요청 파일(decks/<덱>.requests.json)을 직접 고치지 않게(DR-P25).

    python3 nexa.py request_status <덱> <요청 id> working
    python3 nexa.py request_status <덱> <요청 id> done --reply "무엇을 했는지 한두 문장"
    python3 nexa.py request_status <덱> <요청 id> done --reply-file out/.studio/reply.md     여러 줄·< > | & 가 든 답은 파일로
    python3 nexa.py request_status <덱> <요청 id> open --reply "확인이 필요한 것(질문)"       할 수 없거나 물어야 하면 open 그대로 + 답
    python3 nexa.py request_status <덱> <요청 id> --reply "…"                               상태는 두고 답만

왜: 덱 파일(decks/*.json)은 세션 권한으로 직접 편집이 막힌다(저장은 save_deck - 변경 원장·백업·사람 변경 보호를 거친다).
요청 파일도 같은 폴더·같은 꼴 이름이라 함께 막히므로, 상태·답은 이 도구로 쓴다. 편집기도 이 파일을 쓰므로 서버가 떠 있으면
서버에 맡기고(POST /api/requests/<덱> update - 잠금 안에서 쓴다), 없으면 파일을 읽어 그 항목만 고쳐 원자적으로 쓴다.
"""
import argparse
import datetime as dt
import json
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import DECKS, running_server, safe_id  # noqa: E402
import ledger  # noqa: E402
import procutil  # noqa: E402

STATUSES = ("working", "done", "open")  # 편집기가 아는 상태(nexa-requests.js ST) 가운데 세션이 쓰는 것
MANGLED = "goto :error"                 # pyenv-win 래퍼(.bat)가 여러 줄 인자를 자르고 붙이는 꼬리


def text_arg(value, file):
    if file:
        value = sys.stdin.read() if file == "-" else Path(file).read_text(encoding="utf-8")
    if value and MANGLED in value:
        raise ValueError(f"--reply 값이 python 래퍼(pyenv-win .bat)에 잘렸다('{MANGLED}' 포함) - 여러 줄이거나 < > | & 가 든 답은 --reply-file <파일> 로 넘긴다")
    return value


def via_server(deck, payload):
    """서버가 떠 있으면 그쪽에서 쓴다 - 고친 뒤의 요청 목록(list) 또는 None(서버 없음·실패)."""
    try:
        run = running_server()
        if not (run and run.get("url")):
            return None
        base = run["url"].rstrip("/")
        req = urllib.request.Request(f"{base}/api/requests/{deck}", data=json.dumps(payload, ensure_ascii=False).encode("utf-8"), method="POST",
                                     headers={"Content-Type": "application/json", "Origin": base})
        with urllib.request.urlopen(req, timeout=30) as r:
            d = json.loads(r.read().decode("utf-8"))
        items = d.get("requests") if isinstance(d, dict) else d
        return items if isinstance(items, list) else None
    except Exception as e:  # noqa: BLE001 - 서버 경유는 편의, 파일 쓰기로 이어 간다
        print(f"안내: 서버 경유 실패({type(e).__name__}) - 요청 파일에 직접 쓴다", file=sys.stderr)
        return None


def direct(path, rid, status, reply):
    items = procutil.read_json(path)
    if not isinstance(items, list):
        raise ValueError("요청 파일 형식이 다르다(배열이 아님)")
    for q in items:
        if isinstance(q, dict) and q.get("id") == rid:
            if status:
                q["status"] = status
            if reply is not None:
                q["reply"] = reply
            q["updated"] = dt.datetime.now().isoformat(timespec="seconds")
            ledger.atomic_write(path, json.dumps(items, ensure_ascii=False, indent=1))  # 겹치면 다시 시도 · 끝내 안 되면 예외(조용히 버리지 않는다)
            return items
    return items


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass
    ap = argparse.ArgumentParser(description="요청의 상태·답 쓰기")
    ap.add_argument("deck")
    ap.add_argument("id")
    ap.add_argument("status", nargs="?", choices=STATUSES, help="working(처리 시작) · done(끝) · open(그대로 두고 답·질문만)")
    ap.add_argument("--reply", help="답(한두 문장)")
    ap.add_argument("--reply-file", help="답이 든 파일('-' = 표준 입력) - 여러 줄일 때")
    a = ap.parse_args()
    deck = a.deck
    if not safe_id(deck):
        sys.exit(f"오류: 덱 이름이 올바르지 않다: {deck}")
    try:
        reply = text_arg(a.reply, a.reply_file)
    except (OSError, ValueError) as e:
        sys.exit(f"오류: {e}")
    if not a.status and reply is None:
        sys.exit("오류: 상태(working|done|open)나 --reply 가운데 하나는 있어야 한다")
    path = DECKS / f"{deck}.requests.json"
    if not path.is_file():
        sys.exit(f"오류: 요청 파일이 없다: {path}")
    try:
        before = procutil.read_json(path)
    except (OSError, ValueError) as e:
        sys.exit(f"오류: 요청 파일을 읽지 못했다: {e}")
    cur = next((q for q in before if isinstance(q, dict) and q.get("id") == a.id), None) if isinstance(before, list) else None
    if cur is None:
        ids = ", ".join(str(q.get("id")) for q in before[-5:] if isinstance(q, dict)) if isinstance(before, list) else ""
        sys.exit(f"오류: 요청 id '{a.id}' 가 {path.name} 에 없다(최근: {ids or '없음'})")
    payload = {"action": "update", "id": a.id}
    if a.status:
        payload["status"] = a.status
    if reply is not None:
        payload["reply"] = reply
    items = via_server(deck, payload)
    how = "서버"
    if items is None:
        try:
            items = direct(path, a.id, a.status, reply)
        except (OSError, ValueError) as e:
            sys.exit(f"오류: 요청 파일을 쓰지 못했다: {e}")
        how = "파일"
    now = next((q for q in items if isinstance(q, dict) and q.get("id") == a.id), None)
    if now is None or (a.status and now.get("status") != a.status) or (reply is not None and now.get("reply") != reply):
        sys.exit(f"오류: 쓴 값이 반영되지 않았다({how}) - 요청 파일을 다시 확인한다")
    print(f"요청 {a.id}: status {cur.get('status')} → {now.get('status')}" + (f" · reply {len(reply)}자" if reply is not None else "") + f" ({how})")
    if now.get("status") == "done":
        try:
            from wsession import QUESTION_RX
            if QUESTION_RX.search(str(now.get("reply") or "")):
                print("주의: 답이 질문으로 끝난다 - 사용자에게 묻는 것이면 done 이 아니라 open 으로 둔다")
        except Exception:  # noqa: BLE001
            pass
        if not str(now.get("reply") or "").strip():
            print("주의: done 인데 reply 가 비었다 - 무엇을 했는지 --reply 로 적는다")


if __name__ == "__main__":
    main()
