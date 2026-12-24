#!/usr/bin/env python3
"""같은 바이트 그림 다시 쓰기(0.26.74) - same_bytes.same_bytes_path · /api/image 처리기(server.H.api_post_image).
보는 것: 같은 바이트 → 그 파일 · 크기가 다르면 후보가 아니다 · 크기는 같고 바이트가 다르면 None · 확장자가 다르면 None(대소문자 무시) · 숨김 파일 · 하위 폴더 무시 ·
  여럿이면 이름 차례로 첫 것 · accept 가 거르면 다음 후보 · 해시 기억(_SHA)이 낡아도(같은 크기 · mtime 으로 바뀐 파일) 틀린 파일을 주지 않음 · 폴더가 없으면 None ·
  /api/image 를 같은 그림으로 두 번 → 파일 하나 · 같은 src · 응답 꼴(ok · src · name · size) 그대로 · 다른 그림은 전처럼 <날짜-시각>-<이름> 새 파일.
처리기는 server.py 원문에서 함수만 떼어(ast) 부른다(서버를 띄우지 않는다). 폴더 = 임시 폴더(tmpfiles.temp_dir).
실행: python studio/tests/same_bytes_test.py
"""
import ast
import base64
import datetime as dt
import json
import os
import re
import sys
from pathlib import Path

STUDIO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDIO))
for _s in (sys.stdout, sys.stderr):
    _s.reconfigure(encoding="utf-8", errors="replace")
import same_bytes  # noqa: E402

FAILS, N = [], [0]


def check(name, ok, got=None):
    N[0] += 1
    print(("OK   " if ok else "FAIL ") + name + ("" if ok else f" → {got!r}"[:400]))
    if not ok:
        FAILS.append(name)


PNG_A = b"\x89PNG\r\n\x1a\n" + b"A" * 300
PNG_B = b"\x89PNG\r\n\x1a\n" + b"B" * 300   # 크기는 A 와 같고 바이트가 다르다
PNG_C = b"\x89PNG\r\n\x1a\n" + b"C" * 500


def run(root):
    root = Path(root)
    d = root / "assets" / "images"
    d.mkdir(parents=True)
    sb = same_bytes.same_bytes_path
    check("폴더가 비었으면 None", sb(d, PNG_A, ".png") is None)
    check("폴더가 없으면 None(부르는 쪽이 전처럼 새로 쓴다)", sb(root / "없음", PNG_A, ".png") is None)
    (d / "20260101-000000-b.png").write_bytes(PNG_B)
    (d / "20260101-000000-c.png").write_bytes(PNG_C)
    check("크기는 같고 바이트가 다르면 None", sb(d, PNG_A, ".png") is None)
    (d / "20260102-000000-a.png").write_bytes(PNG_A)
    check("같은 바이트 → 그 파일", sb(d, PNG_A, ".png") == d / "20260102-000000-a.png", sb(d, PNG_A, ".png"))
    check("확장자 대소문자 무시(.PNG)", sb(d, PNG_A, ".PNG") == d / "20260102-000000-a.png")
    check("확장자가 다르면 None(.jpg)", sb(d, PNG_A, ".jpg") is None)
    check("suffix 없이 부르면 확장자를 보지 않는다", sb(d, PNG_A) == d / "20260102-000000-a.png")
    (d / "20260101-000000-a.png").write_bytes(PNG_A)
    check("여럿이면 이름 차례로 첫 것", sb(d, PNG_A, ".png") == d / "20260101-000000-a.png", sb(d, PNG_A, ".png"))
    check("accept 가 거르면 다음 후보", sb(d, PNG_A, ".png", accept=lambda p: p.name != "20260101-000000-a.png") == d / "20260102-000000-a.png")
    check("accept 가 모두 거르면 None", sb(d, PNG_A, ".png", accept=lambda p: False) is None)
    (d / ".hidden.png").write_bytes(PNG_C + b"x")
    (d / "sub").mkdir()
    (d / "sub" / "x.png").write_bytes(PNG_C + b"y")
    check("숨김 파일 · 하위 폴더는 보지 않는다", sb(d, PNG_C + b"x", ".png") is None and sb(d, PNG_C + b"y", ".png") is None)
    check("빈 바이트는 None", sb(d, b"", ".png") is None)
    # 해시 기억이 낡았을 때 - 같은 크기 · 같은 mtime 으로 내용만 바꾼 파일
    p = d / "20260101-000000-b.png"
    st = p.stat()
    sb(d, PNG_B, ".png")  # 기억에 B 의 해시
    p.write_bytes(PNG_A[:len(PNG_B)])
    os.utime(p, ns=(st.st_atime_ns, st.st_mtime_ns))
    got = sb(d, PNG_B, ".png")
    check("기억이 낡아도 틀린 파일을 주지 않는다(바이트를 직접 견준다)", got is None, got)

    # ---- /api/image 처리기
    src = (STUDIO / "server.py").read_text(encoding="utf-8")
    cls = next(n for n in ast.parse(src).body if isinstance(n, ast.ClassDef) and n.name == "H")
    fns = [n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name == "api_post_image"]
    attrs = {t.id: ast.literal_eval(n.value) for n in cls.body if isinstance(n, ast.Assign) for t in n.targets if isinstance(t, ast.Name) and t.id == "IMAGE_TYPES"}
    ns = {"HUB": False, "ASSET_ROOT": root, "re": re, "dt": dt, "Path": Path, "same_bytes": same_bytes}
    exec(compile(ast.Module(body=fns, type_ignores=[]), "server.H.api_post_image", "exec"), ns)

    class Fake:
        IMAGE_TYPES = attrs.get("IMAGE_TYPES", {"image/png": ".png"})
        ATTACH_MAX = 12 * 1024 * 1024

        def __init__(self, body):
            self.b, self.out, self._event = body, None, None

        def body_json(self):
            return self.b

        def send_json(self, obj, status=200, headers=None):
            self.out = (status, obj)

        def err(self, status, msg):
            self.out = (status, {"error": msg})

    def up(data, name):
        f = Fake({"name": name, "type": "image/png", "data": base64.b64encode(data).decode("ascii")})
        ns["api_post_image"](f, None, {})
        return f.out

    before = sorted(x.name for x in d.iterdir())
    r1 = up(PNG_C + b"new", "그림 하나.png")
    after1 = sorted(x.name for x in d.iterdir())
    check("새 그림 → 전처럼 <날짜-시각>-<이름>.png 새 파일 · 응답 꼴(ok · src · name · size)",
          r1[0] == 200 and set(r1[1]) == {"ok", "src", "name", "size"} and re.fullmatch(r"assets/images/\d{8}-\d{6}-그림_하나\.png", r1[1]["src"]) and len(after1) == len(before) + 1, r1)
    r2 = up(PNG_C + b"new", "다른 이름.png")
    after2 = sorted(x.name for x in d.iterdir())
    check("같은 그림을 다시 올림 → 파일 하나 · 같은 src · name · size", r2[0] == 200 and r2[1] == r1[1] and after2 == after1, (r1, r2))
    r3 = up(PNG_A, "a.png")
    check("이미 있던 그림과 같은 바이트 → 그 파일(이름 차례 첫 것)", r3[1].get("src") == "assets/images/20260101-000000-a.png" and sorted(x.name for x in d.iterdir()) == after1, r3)
    print("     " + json.dumps({"files": len(after2)}, ensure_ascii=False))


if __name__ == "__main__":
    import tmpfiles  # noqa: E402
    with tmpfiles.temp_dir("samebytes") as t:
        run(t)
    print(f"\n{N[0] - len(FAILS)}/{N[0]} 통과" + (f" · 실패: {FAILS}" if FAILS else ""))
    sys.exit(1 if FAILS else 0)
