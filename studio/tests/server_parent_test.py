# -*- coding: utf-8 -*-
"""시험이 띄운 서버는 띄운 프로세스가 끝나면 스스로 끝난다(d88f64e · server.py NEXA_SLIDE_EXIT_WITH_PARENT · procutil.watch_parent).

가운데 프로세스(이 시험이 띄움)가 server.py 를 띄우고, 가운데를 강제로 끝낸 뒤 서버 포트를 본다(격리 포트 5755 · 임시 작업 공간):
  self  - env = 가운데 pid(= 서버의 부모)  → 10초 안에 포트가 닫힌다
  none  - env 없음                         → 서버가 남는다(실행기 경유 운영 서버와 같은 경우)
  other - env = 이 시험 pid(부모가 아님)   → 서버가 남는다(부모와 다르면 해당 없음)
남은 서버는 이 시험이 끝낸다(자기가 띄운 pid 만)."""
import os
import signal
import socket
import subprocess
import sys
import time
from pathlib import Path

import testlock  # noqa: F401 - 이 PC 에서 시험은 한 번에 하나
for _s in (sys.stdout, sys.stderr): _s.reconfigure(encoding="utf-8", errors="replace")
HERE = Path(__file__).resolve().parent
STUDIO = HERE.parent
sys.path.insert(0, str(STUDIO))
import tmpfiles  # noqa: E402
import srvwait  # noqa: E402

PORT = 5755
FAILS = []

MIDDLE = r'''
import os, subprocess, sys, time
mode, studio, ws, port, pidf, logf = sys.argv[1:7]
env = {k: v for k, v in os.environ.items() if k != "NEXA_SLIDE_EXIT_WITH_PARENT"}
if mode == "self":
    env["NEXA_SLIDE_EXIT_WITH_PARENT"] = str(os.getpid())
elif mode == "other":
    env["NEXA_SLIDE_EXIT_WITH_PARENT"] = sys.argv[7]
with open(logf, "ab") as lf:
    p = subprocess.Popen([sys.executable, os.path.join(studio, "server.py"), "--workspace", ws, "--port", port], env=env, cwd=ws, stdout=lf, stderr=subprocess.STDOUT)
with open(pidf, "w", encoding="utf-8") as f:
    f.write(str(p.pid))
while True:
    time.sleep(1)
'''


def check(name, cond, extra=""):
    print(("OK  " if cond else "FAIL"), name, "" if cond else extra, flush=True)
    if not cond:
        FAILS.append(name)


def port_closed_within(sec):
    t0 = time.time()
    while time.time() - t0 < sec:
        if not srvwait.port_busy(PORT):
            return True, time.time() - t0
        time.sleep(0.3)
    return False, sec


def wait_port_open(sec=30):
    t0 = time.time()
    while time.time() - t0 < sec:
        if srvwait.port_busy(PORT):
            return True
        time.sleep(0.3)
    return False


def kill_pid(pid):
    try:
        os.kill(pid, signal.SIGTERM)  # Windows = TerminateProcess
    except OSError:
        pass


def one(mode, tmp, ws, env):
    pidf, logf = tmp / f"{mode}.pid", tmp / f"{mode}.log"
    mid = subprocess.Popen([sys.executable, str(tmp / "middle.py"), mode, str(STUDIO), str(ws), str(PORT), str(pidf), str(logf), str(os.getpid())], env=env, cwd=str(tmp), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    spid = None
    try:
        up = wait_port_open()
        for _ in range(50):
            if pidf.is_file() and pidf.read_text(encoding="utf-8").strip().isdigit():
                spid = int(pidf.read_text(encoding="utf-8").strip())
                break
            time.sleep(0.1)
        check(f"[{mode}] 서버가 뜸(포트 {PORT})", up and spid is not None, logf.read_text(encoding="utf-8", errors="replace")[-400:] if logf.is_file() else "로그 없음")
        if not up:
            return
        mid.kill(); mid.wait(10)
        if mode == "self":
            closed, took = port_closed_within(10)
            log = logf.read_text(encoding="utf-8", errors="replace") if logf.is_file() else ""
            check(f"[{mode}] 가운데를 끝내면 10초 안에 포트가 닫힘({took:.1f}초)", closed, log[-400:])
            check(f"[{mode}] 서버 로그에 '서버를 끝낸다'", "서버를 끝낸다" in log, log[-400:])
        else:
            closed, _ = port_closed_within(6)  # watch 주기(2초)의 세 배를 기다려도
            check(f"[{mode}] 가운데를 끝내도 서버가 남음", not closed)
    finally:
        if mid.poll() is None:
            mid.kill()
        if spid:
            kill_pid(spid)
        port_closed_within(10)


def main():
    if srvwait.port_busy(PORT):
        check("시험 포트 비어 있음", False, f"{PORT} 를 누가 쓰고 있다 - 남은 서버(python studio/tests/test_cleanup.py --dry-run)")
        return 1
    with tmpfiles.temp_dir("nexa-srvparent-") as t:
        tmp = Path(t)
        (tmp / "middle.py").write_text(MIDDLE, encoding="utf-8")
        user, proj = tmp / "user", tmp / "projects"
        user.mkdir(); proj.mkdir()
        ws = proj / "srvparent" / "slides"
        env = {**os.environ, "NEXA_SLIDE_USER_DIR": str(user), "NEXA_SLIDE_PROJECTS": str(proj), "PYTHONIOENCODING": "utf-8", "NEXA_SLIDE_WORKSPACE": str(ws), "NEXA_SLIDE_NO_OFFICE": "1"}
        r = subprocess.run([sys.executable, str(STUDIO / "init_workspace.py"), str(ws.parent), "--title", "srvparent", "--port", str(PORT)], env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if not (ws / "nexa-slide.json").is_file():
            check("작업 공간 만들기", False, (r.stdout + r.stderr)[-400:])
            return 1
        for mode in ("self", "none", "other"):
            one(mode, tmp, ws, env)
        check("끝난 뒤 시험 포트가 비었음", not srvwait.port_busy(PORT))
    print(f"\n{'통과' if not FAILS else '실패 ' + str(len(FAILS))}", flush=True)
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
