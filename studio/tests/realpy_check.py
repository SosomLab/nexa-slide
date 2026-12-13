#!/usr/bin/env python3
"""realpy.py(PG-137) - venv 런처로 시작한 시험 진입점을 실제 python 으로 다시 실행하는 계획. 실행은 하지 않고 계획(plan)만 본다.
실행: python studio/tests/realpy_check.py (venv 든 아니든 - 둘 다 확인하도록 sys 값을 바꿔 끼운다)
"""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
for _s in (sys.stdout, sys.stderr):
    _s.reconfigure(encoding="utf-8", errors="replace")
import realpy  # noqa: E402

fail = 0


def t(name, ok, detail=None):
    global fail
    print(("PASS " if ok else "FAIL ") + name + ("" if ok or detail is None else " :: " + str(detail)[:600]))
    if not ok:
        fail = 1


old = (os.name, sys.prefix, sys.base_prefix, sys.executable, getattr(sys, "_base_executable", None), list(sys.path))
real = sys._base_executable if os.path.isfile(getattr(sys, "_base_executable", "") or "") else sys.executable
try:
    if old[0] != "nt":
        print("SKIP realpy_check - Windows 가 아니다(venv 런처 두 겹은 Windows 만)")
    else:
        # venv 처럼: prefix ≠ base_prefix · executable = 런처 · _base_executable = 실제 python(있는 파일)
        sys.prefix, sys.base_prefix = r"D:\x\.venv", os.path.dirname(real)
        sys.executable, sys._base_executable = r"D:\x\.venv\Scripts\python.exe", real
        sys.path[:] = [r"D:\x\.venv\lib\site-packages", r"D:\other\site-packages", r"D:\x\.venv\lib"]
        p = realpy.plan(["studio/tests/verify.py", "--level", "quick"], {"PATH": "p", "PYTHONPATH": r"D:\keep"})
        t("venv 런처 → 계획 있음", p is not None)
        if p:
            cmd, env = p
            t("명령 = [실제 python, 절대 경로 스크립트, 인자 그대로]", cmd[0] == real and os.path.isabs(cmd[1]) and cmd[1].endswith(os.path.join("studio", "tests", "verify.py")) and cmd[2:] == ["--level", "quick"], cmd)
            t("PYTHONPATH = venv 의 site-packages 앞 · 원래 값 뒤 · 다른 site-packages 는 빼고", env["PYTHONPATH"] == os.pathsep.join([r"D:\x\.venv\lib\site-packages", r"D:\keep"]), env["PYTHONPATH"])
            t("표시 NEXA_TEST_REAL_PY=1 · 시작한 런처 경로 · 나머지 환경 그대로", env[realpy.MARK] == "1" and env[realpy.FROM] == r"D:\x\.venv\Scripts\python.exe" and env["PATH"] == "p", env)
        t("표시가 이미 있으면 다시 실행하지 않는다(무한 반복 방지)", realpy.plan(["a.py"], {realpy.MARK: "1"}) is None)
        sys._base_executable = r"D:\없는\python.exe"
        t("실제 python 파일이 없으면 다시 실행하지 않는다", realpy.plan(["a.py"], {}) is None)
        sys._base_executable = sys.executable
        t("_base_executable = executable(런처 아님)이면 계획 없음", realpy.plan(["a.py"], {}) is None)
        sys.prefix = sys.base_prefix
        sys._base_executable = real
        t("venv 아님(prefix = base_prefix) → 계획 없음", realpy.plan(["a.py"], {}) is None)
        os.environ.pop(realpy.FROM, None)
        t("다시 실행되지 않은 쪽의 요약 줄 = 빈 글", realpy.note() == "")
        os.environ[realpy.FROM] = r"D:\x\.venv\Scripts\python.exe"
        n = realpy.note()
        t("다시 실행된 쪽의 요약 줄 = '> 경고: venv 런처(…)로 시작해 실제 python(…)으로 다시 실행함'", n.startswith("> 경고: venv 런처(D:\\x\\.venv\\Scripts\\python.exe)로 시작해 실제 python(") and n.endswith("\n\n"), n)
finally:
    os.environ.pop(realpy.FROM, None)
    sys.prefix, sys.base_prefix, sys.executable = old[1], old[2], old[3]
    if old[4] is not None:
        sys._base_executable = old[4]
    sys.path[:] = old[5]

print("RESULT " + ("FAIL" if fail else "PASS"))
sys.exit(fail)
