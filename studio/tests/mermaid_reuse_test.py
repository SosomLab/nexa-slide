#!/usr/bin/env python3
"""다이어그램 PNG 다시 쓰기(0.26.74) - /api/mermaid(server.H.api_post_mermaid)는 임시 폴더에 그린 뒤, 그림 폴더에 바이트가 같은 PNG 가 있고
그 짝 .mmd 의 코드도 같으면(server.mermaid_pair_same) 그 파일을 준다. 아니면 전처럼 <이름>-<날짜-시각>.png + .mmd.
보는 것: 처리기를 server.py 원문에서 떼어(ast) 가짜 npx(subprocess.run 바꿔치기 - mermaid-cli · Chrome 을 띄우지 않는다)로 부른다 -
  처음 = 새 png + mmd(이름 규칙 그대로 · 응답 꼴 src · mmd · w · h) · 같은 코드 다시 = 파일이 늘지 않고 같은 src · mmd · 같은 그림이지만 코드가 다르면 새 파일 ·
  짝 .mmd 가 없는 같은 그림은 다시 쓰지 않는다 · 렌더 실패면 그림 폴더에 .mmd 를 남기지 않는다 · 임시 폴더는 tmpfiles(블록이 끝나면 지운다).
폴더 = 임시 폴더(tmpfiles.temp_dir).
실행: python studio/tests/mermaid_reuse_test.py
"""
import ast
import datetime as dt
import json
import os
import re
import subprocess
import sys
import time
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


def png_of(code, w=200, h=100):
    """가짜 렌더 결과 - 코드에 따라 정해지는 PNG 머리(크기 w × h) + 본문"""
    return b"\x89PNG\r\n\x1a\n" + b"\x00\x00\x00\rIHDR" + w.to_bytes(4, "big") + h.to_bytes(4, "big") + code.encode("utf-8")[:64].ljust(64, b"-")


def run(root, tmpfiles):
    root = Path(root)
    src = (STUDIO / "server.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "H")
    fns = [n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name == "api_post_mermaid"]
    pair = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "mermaid_pair_same"]
    check("server.py 에 api_post_mermaid · mermaid_pair_same", len(fns) == 1 and len(pair) == 1)
    state = {"fail": False, "img": None, "calls": 0}

    def fake_run(cmd, **k):
        state["calls"] += 1
        i, o = Path(cmd[cmd.index("-i") + 1]), Path(cmd[cmd.index("-o") + 1])
        check("렌더 입력 · 출력은 그림 폴더 밖(임시 폴더)", root not in i.parents and root not in o.parents, (i, o))
        if state["fail"]:
            return subprocess.CompletedProcess(cmd, 1, "", "Parse error on line 1")
        o.write_bytes(state["img"] or png_of(i.read_text(encoding="utf-8")))
        return subprocess.CompletedProcess(cmd, 0, "", "")

    class FakeSub:
        run = staticmethod(fake_run)
        TimeoutExpired = subprocess.TimeoutExpired

    import shutil as _sh

    class FakeShutil:
        which = staticmethod(lambda n: "npx")
        rmtree = staticmethod(_sh.rmtree)

    class FakeRM:
        CONFIG = {"theme": "base"}

    ns = {"HUB": False, "ASSET_ROOT": root, "re": re, "dt": dt, "json": json, "os": os, "Path": Path, "same_bytes": same_bytes}
    exec(compile(ast.Module(body=pair + fns, type_ignores=[]), "server.H.api_post_mermaid", "exec"), ns)

    class Fake:
        def __init__(self, body):
            self.b, self.out, self._event = body, None, None

        def body_json(self):
            return self.b

        def send_json(self, obj, status=200, headers=None):
            self.out = (status, obj)

        def err(self, status, msg):
            self.out = (status, {"error": msg})

    def draw(code):
        f = Fake({"code": code, "name": "diagram"})
        saved = {k: sys.modules.get(k) for k in ("subprocess", "shutil", "render_mermaid", "tmpfiles")}
        sys.modules.update(subprocess=FakeSub, shutil=FakeShutil, render_mermaid=FakeRM, tmpfiles=tmpfiles)  # 처리기 안의 import 가 가짜를 받는다
        try:
            ns["api_post_mermaid"](f, None, {})
        finally:
            for k, v in saved.items():
                if v is None:
                    sys.modules.pop(k, None)
                else:
                    sys.modules[k] = v
        return f.out

    d = root / "assets" / "images"
    files = lambda: sorted(x.name for x in d.iterdir()) if d.exists() else []  # noqa: E731
    r1 = draw("flowchart LR\n A-->B")
    check("처음 = 새 diagram-<날짜-시각>.png + .mmd · 응답 꼴(ok · src · mmd · w · h)",
          r1[0] == 200 and set(r1[1]) == {"ok", "src", "mmd", "w", "h"} and re.fullmatch(r"assets/images/diagram-\d{8}-\d{6}\.png", r1[1]["src"]) and r1[1]["mmd"] == Path(r1[1]["src"]).with_suffix(".mmd").name
          and (r1[1]["w"], r1[1]["h"]) == (100, 50), r1)
    check("그림 폴더 = png · mmd · 설정 파일", [n for n in files() if not n.startswith("_")] == sorted([Path(r1[1]["src"]).name, r1[1]["mmd"]]) and (d / r1[1]["mmd"]).read_text(encoding="utf-8") == "flowchart LR\n A-->B\n", files())
    before = files()
    r2 = draw("flowchart LR\n A-->B")
    check("같은 코드 다시 = 파일이 늘지 않고 같은 src · mmd", r2[0] == 200 and r2[1] == r1[1] and files() == before, (r2, files()))
    state["img"] = (d / Path(r1[1]["src"]).name).read_bytes()  # 같은 그림이지만 코드가 다르다(공백 등)
    time.sleep(1.1)  # 이름이 초 단위라 - 같은 초에 그린 새 그림은 같은 이름이 된다(전과 같은 규칙)
    r3 = draw("flowchart LR\n  A-->B")
    check("같은 그림 · 다른 코드 = 새 파일(코드 짝이 맞지 않으면 다시 쓰지 않는다)", r3[0] == 200 and r3[1]["src"] != r1[1]["src"] and len(files()) == len(before) + 2, (r3, files()))
    (d / "solo.png").write_bytes(png_of("solo"))
    state["img"] = png_of("solo")
    time.sleep(1.1)
    r4 = draw("solo")
    check("짝 .mmd 가 없는 같은 그림은 다시 쓰지 않는다", r4[0] == 200 and r4[1]["src"] != "assets/images/solo.png", r4)
    n0 = files()
    state["fail"] = True
    r5 = draw("flowchart ??")
    check("렌더 실패 = 400 · 그림 폴더에 새 파일(.mmd 포함)이 생기지 않는다", r5[0] == 400 and "mermaid 렌더 실패" in r5[1]["error"] and files() == n0, (r5, files()))
    check("가짜 npx 만 불렀다(5번)", state["calls"] == 5, state["calls"])


if __name__ == "__main__":
    import tmpfiles  # noqa: E402
    with tmpfiles.temp_dir("mmdreuse") as t:
        run(t, tmpfiles)
    print(f"\n{N[0] - len(FAILS)}/{N[0]} 통과" + (f" · 실패: {FAILS}" if FAILS else ""))
    sys.exit(1 if FAILS else 0)
