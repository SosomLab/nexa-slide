#!/usr/bin/env python3
"""시험이 남긴 것만 치운다 - 남은 시험 서버·시험용 Chrome 을 내리고 OS 임시 폴더의 시험 잔여물을 지운다.

왜: 시험을 도중에 끊으면 격리 서버(server.py --workspace <Temp>/nexa-slide-tests/… --port 5667)가 남아
포트를 쥐고, 다음 시험이 뜨지 못한다. 세션에는 프로세스 종료·폴더 삭제 권한을 넓게 주지 않으므로
(.claude/settings.json 의 deny), **시험 것만** 골라 치우는 이 스크립트를 쓴다(사용자 허용 2026-12-08).

대상(이것만):
  프로세스 - 명령줄에 시험 표식(nexa-slide-tests · nexa-slide-tmp- · nx-smoke-)이 든 python·chrome·node
  임시 폴더 - <Temp>/nexa-slide-tests · nexa-slide-tests.lock* · nexa-slide-tmp-* · nx-smoke-* · scoped_dir*(1시간 넘은 것)
운영 서버(5599·작업 공간 서버) · 다른 저장소의 프로세스·폴더는 건드리지 않는다.

시험이 도는 중이면(verify.py · run_all.py · gate_full.py · *_test.py 프로세스가 살아 있으면) 아무것도 하지 않는다 - 끊긴 뒤에 쓴다.
  python studio/tests/test_cleanup.py            # 치우고 요약 한 줄씩
  python studio/tests/test_cleanup.py --dry-run  # 무엇을 치울지만
  python studio/tests/test_cleanup.py --force    # 시험이 도는 중이어도(그 시험은 깨진다)
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time

MARKS = ("nexa-slide-tests", "nexa-slide-tmp-", "nx-smoke-")          # 시험이 만든 것의 표식(명령줄 · 폴더 이름)
RUNNERS = ("verify.py", "run_all.py", "gate_full.py", "_test.py")     # 시험을 돌리는 프로세스
NAMES = ("python", "chrome", "node", "chromedriver")
SCOPED_MIN_AGE = 3600                                                 # scoped_dir* 는 1시간 넘은 것만(다른 Chrome 이 쓰는 중일 수 있다)


def processes():
    """[(pid, 이름, 명령줄)] - 실패하면 빈 목록(그때는 프로세스를 건드리지 않는다)."""
    try:
        if os.name == "nt":
            ps = "Get-CimInstance Win32_Process | Select-Object ProcessId, Name, CommandLine | ConvertTo-Json -Compress"
            out = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", ps], capture_output=True, timeout=60).stdout
            rows = json.loads(out.decode("utf-8", "replace") or "[]")
            if isinstance(rows, dict):
                rows = [rows]
            return [(int(r["ProcessId"]), str(r.get("Name") or ""), str(r.get("CommandLine") or "")) for r in rows]
        out = subprocess.run(["ps", "-eo", "pid=,comm=,args="], capture_output=True, timeout=30).stdout.decode("utf-8", "replace")
        res = []
        for line in out.splitlines():
            p = line.split(None, 2)
            if len(p) >= 2 and p[0].isdigit():
                res.append((int(p[0]), p[1], p[2] if len(p) > 2 else ""))
        return res
    except Exception as e:  # noqa: BLE001 - 목록을 못 얻으면 아무것도 내리지 않는다
        print(f"프로세스 목록 실패: {e}")
        return []


def kill(pid):
    try:
        if os.name == "nt":
            r = subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], capture_output=True, timeout=30)
            return r.returncode == 0
        os.kill(pid, 9)
        return True
    except Exception:  # noqa: BLE001
        return False


def main():
    ap = argparse.ArgumentParser(description="시험 잔여물(프로세스 · 임시 폴더) 정리")
    ap.add_argument("--dry-run", action="store_true", help="무엇을 치울지만 보인다")
    ap.add_argument("--force", action="store_true", help="시험이 도는 중이어도 치운다")
    a = ap.parse_args()
    me = {os.getpid(), os.getppid()}
    procs = [p for p in processes() if p[0] not in me]

    running = [p for p in procs if p[1].lower().startswith("python") and any(r in p[2] for r in RUNNERS) and "test_cleanup.py" not in p[2]]
    if running and not a.force:
        print(f"SKIP 시험이 도는 중({len(running)}개 · 첫 pid {running[0][0]}) - 끝난 뒤 다시 실행하거나 --force")
        return 2

    left = [p for p in procs if p[1].lower().startswith(NAMES) and any(m in p[2] for m in MARKS) and p not in running]
    ok = 0
    for pid, name, cmd in left:
        done = a.dry_run or kill(pid)
        ok += 1 if done else 0
        print(f"{'would-kill' if a.dry_run else 'kill' if done else 'KILL-FAIL'} {pid} {name} {cmd[:110]}")
    print(f"프로세스 대상 {len(left)} · 처리 {ok}")
    if left and not a.dry_run:
        time.sleep(1.5)  # 파일 손잡이가 풀리기를 기다린다

    tmp = tempfile.gettempdir()
    now, n, rm, fail = time.time(), 0, 0, []
    for name in sorted(os.listdir(tmp)):
        p = os.path.join(tmp, name)
        mine = name == "nexa-slide-tests" or name.startswith(("nexa-slide-tests.lock", "nexa-slide-tmp-", "nx-smoke-"))
        if not mine and name.startswith("scoped_dir"):
            try:
                mine = now - os.path.getmtime(p) > SCOPED_MIN_AGE
            except OSError:
                mine = False
        if not mine:
            continue
        n += 1
        if a.dry_run:
            continue
        try:
            if os.path.isdir(p) and not os.path.islink(p):
                shutil.rmtree(p)
            else:
                os.remove(p)
            rm += 1
        except OSError as e:
            fail.append(f"{name}: {e.strerror or e}")
    print(f"임시 폴더 대상 {n} · 삭제 {rm} · 실패 {len(fail)}" + (" (dry-run)" if a.dry_run else ""))
    for f in fail[:5]:
        print("  FAIL", f)
    return 1 if fail or ok < len(left) else 0


if __name__ == "__main__":
    sys.exit(main())
