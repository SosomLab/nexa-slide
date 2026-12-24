#!/usr/bin/env python3
"""덱 읽기 응답 압축(0.26.74) - GET /api/deck/<id> 가 다른 JSON 응답(send_json)과 같은 _gz 를 거친다.
보는 것: 1KB 이상 · Accept-Encoding: gzip 이면 Content-Encoding gzip + Vary · 풀면 파일 바이트 그대로 · Content-Length = 보낸 바이트 ·
  X-Deck-Version · Cache-Control no-store 유지 · gzip 을 받지 않는 요청 · 작은 덱은 전처럼 압축 없이(헤더도 전과 같은 차례).
server.py 원문에서 _gz · api_get_deck 함수만 떼어(ast) 가짜 요청으로 부른다 - 서버를 띄우지 않고 파일 · 임시 폴더를 쓰지 않는다.
실행: python studio/tests/deck_gzip_test.py
"""
import ast
import gzip
import io
import json
import sys
import threading
from collections import OrderedDict
from pathlib import Path

STUDIO = Path(__file__).resolve().parents[1]
for _s in (sys.stdout, sys.stderr):
    _s.reconfigure(encoding="utf-8", errors="replace")

FAILS, N = [], [0]


def check(name, ok, got=None):
    N[0] += 1
    print(("OK   " if ok else "FAIL ") + name + ("" if ok else f" → {got!r}"[:400]))
    if not ok:
        FAILS.append(name)


src = (STUDIO / "server.py").read_text(encoding="utf-8")
tree = ast.parse(src)
consts = [n for n in tree.body if isinstance(n, ast.Assign) and any(isinstance(t, (ast.Name, ast.Tuple)) and "GZ_" in ast.unparse(t) for t in n.targets)]
cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "H")
fns = [n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name in ("_gz", "api_get_deck")]
check("server.py 에 GZ_ 상수 · H._gz · H.api_get_deck 가 있다", len(consts) >= 2 and len(fns) == 2, (len(consts), [f.name for f in fns]))


class FakePath:
    def __init__(self, data):
        self.data = data

    def exists(self):
        return True

    def read_bytes(self):
        return self.data


ns = {"gzip": gzip, "OrderedDict": OrderedDict, "threading": threading, "json": json}
DECK = {"p": None}
ns.update(deck_path=lambda i: DECK["p"], ver=lambda p: "1234abcd", _keep_base=lambda *a: None)
exec(compile(ast.Module(body=consts + fns, type_ignores=[]), "server.H", "exec"), ns)


class Fake:
    def __init__(self, accept):
        self.headers = {"Accept-Encoding": accept} if accept is not None else {}
        self.sent, self.wfile, self.status = [], io.BytesIO(), None

    def send_response(self, code):
        self.status = code

    def send_header(self, k, v):
        self.sent.append((k, v))

    def end_headers(self):
        pass

    def err(self, status, msg):
        self.status = status

    def send_json(self, obj, status=200, headers=None):
        self.status = status

    _gz = ns["_gz"]


def get(data, accept):
    DECK["p"] = FakePath(data)
    f = Fake(accept)
    ns["api_get_deck"](f, "d1", {})
    return f, dict(f.sent)


big = json.dumps({"id": "d1", "slides": [{"id": f"s{k}", "els": [{"type": "text", "text": "가나다 " * 20}]} for k in range(40)]}, ensure_ascii=False, indent=1).encode("utf-8")
f, h = get(big, "gzip, deflate, br")
body = f.wfile.getvalue()
check("큰 덱 + gzip 받음 → Content-Encoding gzip · Vary Accept-Encoding", h.get("Content-Encoding") == "gzip" and h.get("Vary") == "Accept-Encoding", h)
check("풀면 파일 바이트 그대로(한 바이트도 다르지 않다)", gzip.decompress(body) == big, len(body))
check("Content-Length = 보낸(압축) 바이트 수 · 원래보다 작다", h.get("Content-Length") == str(len(body)) and len(body) < len(big), (h.get("Content-Length"), len(body), len(big)))
check("X-Deck-Version · Content-Type · Cache-Control no-store 유지", h.get("X-Deck-Version") == "1234abcd" and h.get("Content-Type") == "application/json; charset=utf-8" and h.get("Cache-Control") == "no-store" and f.status == 200, h)
print(f"     (잰 값: 덱 {len(big)} B → 압축 {len(body)} B)")
f, h = get(big, None)
check("Accept-Encoding 없음 → 압축 없이 전과 같은 헤더 차례", f.wfile.getvalue() == big and [k for k, _ in f.sent] == ["Content-Type", "Content-Length", "Cache-Control", "X-Deck-Version"], f.sent)
f, h = get(big, "identity")
check("gzip 을 받지 않는 브라우저 → 압축 없음", f.wfile.getvalue() == big and "Content-Encoding" not in h, h)
small = b'{"id":"d1","slides":[]}'
f, h = get(small, "gzip")
check("1KB 아래 덱 → 압축 없이 전과 같다", f.wfile.getvalue() == small and [k for k, _ in f.sent] == ["Content-Type", "Content-Length", "Cache-Control", "X-Deck-Version"] and h["Content-Length"] == str(len(small)), f.sent)

print(f"\n{N[0] - len(FAILS)}/{N[0]} 통과" + (f" · 실패: {FAILS}" if FAILS else ""))
sys.exit(1 if FAILS else 0)
