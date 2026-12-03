# -*- coding: utf-8 -*-
"""작업 공간 도구 실행 - 관리자가 등록한 도구(session_grants.py)를 이름으로 부른다(engine-request #33).

    python3 <작업 공간>/nexa.py tool                 # 등록된 도구 목록
    python3 <작업 공간>/nexa.py tool <이름> [인자 …]   # 실행(인자는 그 도구가 '인자 받음'으로 등록됐을 때만)

웹 세션은 이 명령으로만 작업 공간 도구를 돌린다(허용 Bash 는 여전히 nexa.py 뿐). 세션에 '도구 실행' 권한이 있는지는
환경 변수가 아니라 **작업 공간 서버에 물어** 정한다(sessguard.session_grant). 터미널에서 사람이 부르면(세션 없음) 그대로 돈다.
명령은 셸을 거치지 않고(shell=False) 등록한 폴더에서 돌고, 고정 파일이 등록 때와 다르면 거절한다. 실행은 접근 로그에 남는다(event tool.run:<이름>).
도구에는 환경 변수 NEXA_SLIDE_SOURCES(추가 읽기 폴더 - os.pathsep 로 이음)를 넘긴다.
"""
import datetime as dt
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import WORKSPACE  # noqa: E402
import session_grants as sg  # noqa: E402
import sessguard  # noqa: E402


def _log(name, args, result, rc=None):
    try:
        import auth
        from hub import ws_id
        auth.log_access({"t": dt.datetime.now().astimezone().isoformat(timespec="milliseconds"), "result": result, "status": 0, "method": "CLI", "path": "tool",
                         "user": os.environ.get("NEXA_SLIDE_USER") or "", "server": ws_id(WORKSPACE), "event": f"tool.run:{name}" + (f":rc={rc}" if rc is not None else ""),
                         "session": os.environ.get("NEXA_SLIDE_SESSION") or "", "args": [str(a)[:200] for a in args][:20]})
    except Exception:  # noqa: BLE001 - 기록 실패가 실행을 막지 않는다
        pass


def main(argv=None):
    for st in (sys.stdout, sys.stderr):
        try:
            st.reconfigure(encoding="utf-8", errors="replace")
        except Exception:  # noqa: BLE001
            pass
    argv = list(sys.argv[1:] if argv is None else argv)
    d = sg.load(WORKSPACE)
    if not argv:
        print("등록된 도구:" + ("" if d["tools"] else " (없음 - 관리자가 session_grants.py tool add 로 등록한다)"))
        for n, tl in d["tools"].items():
            print(f"  {n}" + (" [인자 …]" if tl.get("args") else "") + f"  → {' '.join(tl.get('cmd') or [])}")
        return 0
    name, args = argv[0], argv[1:]
    tl = d["tools"].get(name)
    if not tl:
        sys.exit(f"등록되지 않은 도구: {name} - `nexa.py tool` 로 목록을 본다(등록은 관리자가 한다)")
    why = sessguard.session_grant("tools", "도구 실행")
    if why:
        _log(name, args, "deny")
        sys.exit(why)
    if args and not tl.get("args"):
        _log(name, args, "deny")
        sys.exit(f"{name}: 인자를 받지 않게 등록된 도구다 - 인자 없이 부른다")
    bad = sg.changed_pins(tl)
    if bad:
        _log(name, args, "deny")
        sys.exit(f"{name}: 등록한 뒤 달라진 파일이 있어 실행하지 않는다 - 관리자가 내용을 확인하고 다시 고정해야 한다(session_grants.py tool repin {name}):\n  " + "\n  ".join(bad))
    cmd = list(tl.get("cmd") or [])
    if cmd and cmd[0] in ("python", "python3", "py"):
        cmd[0] = sys.executable
    env = {**os.environ, "NEXA_SLIDE_SOURCES": os.pathsep.join(d["sources"]), "PYTHONIOENCODING": "utf-8"}
    try:
        rc = subprocess.call([*cmd, *args], cwd=tl.get("cwd") or str(WORKSPACE), env=env, shell=False)
    except OSError as e:
        _log(name, args, "error")
        sys.exit(f"{name}: 실행하지 못했다 - {e}")
    _log(name, args, "allow", rc)
    return rc


if __name__ == "__main__":
    sys.exit(main())
