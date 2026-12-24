#!/usr/bin/env python3
"""글꼴 응답 압축(0.26.74) - otf · ttf 는 결과를 기억할 수 있을 때(key = 파일 경로 · mtime · 크기)만 gzip(H._gz · GZ_FONT_TYPES).
보는 것: key 가 있는 otf · ttf → 압축 · 풀면 같은 바이트 · 같은 key 두 번째는 기억한 결과(다시 압축하지 않음) · key 가 없으면 압축 안 함(요청마다 수 MB 압축 = 느려짐) ·
  woff · woff2 · 그림은 전처럼 압축 안 함 · 글자 종류(JSON) 판정은 전과 같다 · /api/fontfile(api_get_fontfile) 도 key 를 주고 _gz 를 거친다.
server.py 원문에서 함수만 떼어(ast) 부른다 - 서버를 띄우지 않고 파일 · 임시 폴더를 쓰지 않는다.
실행: python studio/tests/font_gzip_test.py
"""
import ast
import gzip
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
consts = [n for n in tree.body if isinstance(n, ast.Assign) and any("GZ_" in ast.unparse(t) for t in n.targets)]
cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "H")
gz = next(n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name == "_gz")
ff = next((n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name == "api_get_fontfile"), None)
ns = {"gzip": gzip, "OrderedDict": OrderedDict, "threading": threading}
exec(compile(ast.Module(body=consts + [gz], type_ignores=[]), "server.H._gz", "exec"), ns)
check("GZ_FONT_TYPES 에 otf · ttf 가 있고 woff · woff2 는 없다", {"font/otf", "font/ttf"} <= set(ns["GZ_FONT_TYPES"]) and not {"font/woff", "font/woff2"} & set(ns["GZ_FONT_TYPES"]), ns.get("GZ_FONT_TYPES"))


class Fake:
    headers = {"Accept-Encoding": "gzip, deflate"}


F = Fake()
_gz = ns["_gz"]
font = (b"\x00\x01\x00\x00\x00\x10" + bytes(range(256)) * 40) * 8  # 글꼴처럼 되풀이가 있는 바이트(80KB)
key = ("C:/ws/fonts/a.ttf", 123, len(font))
z1 = _gz(F, font, "font/ttf", key)
check("key 가 있는 ttf → 압축 · 풀면 같은 바이트", z1 is not None and gzip.decompress(z1) == font and len(z1) < len(font), None if z1 is None else len(z1))
z2 = _gz(F, font, "font/ttf", key)
check("같은 key 두 번째 = 기억한 결과(같은 객체 - 다시 압축하지 않는다)", z2 is z1, (id(z1), id(z2)))
check("key 가 있는 otf → 압축", _gz(F, font, "font/otf", ("o", 1, len(font))) is not None)
check("key 가 없으면 글꼴은 압축 안 함(요청마다 수 MB 압축하지 않게)", _gz(F, font, "font/ttf") is None and _gz(F, font, "font/otf", None) is None)
check("woff · woff2 · 그림은 key 가 있어도 압축 안 함(전과 같다)", all(_gz(F, font, t, ("x" + t, 1, 1)) is None for t in ("font/woff", "font/woff2", "image/png", "application/octet-stream")))
check("JSON 은 key 없이도 전처럼 압축", _gz(F, font, "application/json; charset=utf-8") is not None)


class NoGz:
    headers = {"Accept-Encoding": "identity"}


check("gzip 을 받지 않는 브라우저 → 글꼴도 압축 안 함", _gz(NoGz(), font, "font/ttf", ("n", 1, 1)) is None)
check("작은 글꼴(1KB 아래)은 압축 안 함", _gz(F, font[:500], "font/ttf", ("s", 1, 500)) is None)
ffsrc = ast.unparse(ff) if ff else ""
check("/api/fontfile 이 key(경로 · mtime · 크기)를 주고 _gz 를 거친다 · Content-Encoding gzip · Vary",
      "self._gz(data, ctype, (str(p), st.st_mtime_ns, st.st_size))" in ffsrc and "'Content-Encoding', 'gzip'" in ffsrc and "'Vary', 'Accept-Encoding'" in ffsrc, ffsrc[:300])
st = next(n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name == "static")
check("정적 파일(/wsfonts 등)은 재검증 대상이면 key 를 준다(글꼴이 기억 길을 탄다)", "self._gz(data, ctype, (str(p), st.st_mtime_ns, st.st_size) if cacheable else None)" in ast.unparse(st))

print(f"\n{N[0] - len(FAILS)}/{N[0]} 통과" + (f" · 실패: {FAILS}" if FAILS else ""))
sys.exit(1 if FAILS else 0)
