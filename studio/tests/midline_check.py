# -*- coding: utf-8 -*-
"""줄 가운데 주석이 뒤의 코드를 삼키는 꼴 검사 - py_compile · node --check 로는 안 잡힌다(문법은 맞고 뜻만 빠진다).

잡는 것(파이썬 · studio/**/*.py): 코드가 쉼표로 끝나고 그 뒤 '#' 주석 안에 `, "키": 값` 꼴이 이어지는 줄.
  예) "user": self.user,  # 이른 거부… "ip": self.client_ip(), "via": …   ← 2e71851(8168866 부터 접근 로그에 ip · via 가 빠짐)
주석은 tokenize 로 찾으므로 문자열 안의 '#'(색 "#EEEEEE" 등)은 주석으로 보지 않는다.
  python studio/tests/midline_check.py [경로 …]   → 걸린 줄 목록 · 종료 코드 1
"""
import io
import re
import sys
import tokenize
from pathlib import Path

STUDIO = Path(__file__).resolve().parents[1]
KEYS = re.compile(r',\s*["\'][A-Za-z_][\w-]*["\']\s*:\s*\S')   # 주석 안에 이어지는 `, "키": 값`


def scan(path):
    hits = []
    try:
        src = path.read_text(encoding="utf-8")
        toks = list(tokenize.generate_tokens(io.StringIO(src).readline))
    except (SyntaxError, tokenize.TokenError, UnicodeDecodeError):
        return hits
    lines = src.splitlines()
    for t in toks:
        if t.type != tokenize.COMMENT:
            continue
        row, col = t.start
        code = lines[row - 1][:col].rstrip()
        if not code.endswith(",") or not code.strip() or code.lstrip().startswith("#"):
            continue  # 주석만 있는 줄 · 쉼표로 끝나지 않는 코드는 대상 아님
        if KEYS.search(t.string):
            hits.append((row, lines[row - 1].strip()[:160]))
    return hits


def main(argv):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    files = [Path(a) for a in argv] if argv else sorted(p for p in STUDIO.rglob("*.py") if "node_modules" not in p.parts)
    bad = 0
    for f in files:
        for row, line in scan(f):
            bad += 1
            print(f"FAIL {f.relative_to(STUDIO.parent) if f.is_relative_to(STUDIO.parent) else f}:{row} - {line}")
    print(f"줄 가운데 주석(사전 키를 삼키는 꼴) - py {len(files)}개 · 걸린 줄 {bad}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
