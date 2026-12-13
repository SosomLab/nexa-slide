"""시험 진입점(verify.py · run_all.py)이 venv 런처로 시작됐으면 실제 python 으로 자신을 다시 실행한다(PG-137 · DP-P83).

Windows 의 venv(`.venv\\Scripts\\python.exe`)는 런처다 - 실제 python(sys._base_executable)을 자식으로 띄운다. 시험이 서버를 sys.executable 로 띄우면
서버가 [런처 → 실제 python] 두 겹이 되어
- EXIT_WITH_PARENT 가 런처를 부모로 봐 부모가 끝나도 서버가 남고(srvparent 10.0초 실패)
- Server.stop 의 terminate 가 런처만 죽여 앞 서버가 잠깐 남아 다음 묶음이 '포트 이미 쓰임'(2026-12-13 full 20261213-175210 실측).
다시 실행할 때 venv 의 site-packages 를 PYTHONPATH 앞에 넣어 같은 패키지를 본다. 표시 NEXA_TEST_REAL_PY=1 로 두 번 다시 실행하지 않는다.
판정 기준 · 상한은 바꾸지 않는다 - 시험을 도는 파이썬만 바꾼다.
"""
import os
import subprocess
import sys

MARK = "NEXA_TEST_REAL_PY"
FROM = "NEXA_TEST_VENV_FROM"


def is_venv_launcher():
    """Windows 이고 venv 안에서 돌며 실제 python 이 따로 있을 때 True."""
    if os.name != "nt" or sys.prefix == getattr(sys, "base_prefix", sys.prefix):
        return False
    base = getattr(sys, "_base_executable", "") or ""
    return bool(base) and os.path.normcase(os.path.abspath(base)) != os.path.normcase(os.path.abspath(sys.executable)) and os.path.isfile(base)


def plan(argv=None, environ=None):
    """다시 실행할 명령 · 환경(필요 없으면 None) - 실행하지 않고 계획만(시험용)."""
    environ = os.environ if environ is None else environ
    if environ.get(MARK) or not is_venv_launcher():
        return None
    argv = list(sys.argv if argv is None else argv)
    site = [p for p in sys.path if p and p.lower().endswith("site-packages") and os.path.normcase(p).startswith(os.path.normcase(sys.prefix))]
    env = dict(environ)
    env[MARK], env[FROM] = "1", sys.executable
    env["PYTHONPATH"] = os.pathsep.join(site + ([environ["PYTHONPATH"]] if environ.get("PYTHONPATH") else []))
    return [sys._base_executable, os.path.abspath(argv[0]), *argv[1:]], env


def ensure(name):
    """venv 런처로 시작됐으면 경고 한 줄을 찍고 실제 python 으로 다시 실행한 뒤 그 종료 코드로 끝낸다. 아니면 아무 일도 하지 않는다."""
    p = plan()
    if not p:
        return
    cmd, env = p
    print(f"경고: {name} 이 venv 런처({sys.executable})로 시작됨 - 서버가 두 겹이 되어 포트 · 부모 감시가 어긋난다(PG-137). 실제 python({cmd[0]})으로 다시 실행한다", flush=True)
    try:
        r = subprocess.run(cmd, env=env)
    except KeyboardInterrupt:
        sys.exit(130)
    sys.exit(r.returncode)


def note():
    """다시 실행된 쪽이 요약 맨 위에 적을 한 줄(다시 실행되지 않았으면 빈 글)."""
    src = os.environ.get(FROM)
    return f"> 경고: venv 런처({src})로 시작해 실제 python({sys.executable})으로 다시 실행함(PG-137 · DP-P83)\n\n" if src else ""
