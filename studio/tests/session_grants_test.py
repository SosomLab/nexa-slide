# -*- coding: utf-8 -*-
"""웹 세션의 추가 읽기 폴더 · 도구 실행(engine-request #33) - 등록(session_grants.py) · 실행(tool.py) · 권한 규칙.
격리된 사용자 폴더·임시 작업 공간에서 돈다. 에이전트·서버는 띄우지 않는다(서버에 묻는 판정은 '서버 없음' 갈래만 - 세션이 있는 갈래는 화면 시험 몫).

  ① 등록: 폴더·도구 넣기·빼기 · 엔진 폴더·없는 폴더 거절 · 등록 파일이 작업 공간 밖 · 웹 세션 안에서는 등록 거절
  ② 실행: 터미널에서는 그대로 · 등록 폴더에서 · NEXA_SLIDE_SOURCES 전달 · 인자 안 받는 도구에 인자 → 거절 · 고정 파일이 달라지면 거절 → repin 뒤 다시 실행
         웹 세션인데 서버에 확인할 수 없으면 거절 · 등록 안 된 이름 거절
  ③ 권한 규칙: 추가 읽기 폴더는 Read 허용 + Edit·Write deny · 전역 스위치 키 · 권한 목록
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import testlock  # noqa: F401

for _s in (sys.stdout, sys.stderr):
    _s.reconfigure(encoding="utf-8", errors="replace")
STUDIO = Path(__file__).resolve().parents[1]
WORK = Path(os.environ.get("NEXA_TEST_DIR") or Path(tempfile.gettempdir()) / "nexa-slide-tests") / "session-grants"
shutil.rmtree(WORK, ignore_errors=True)
USER, WS, SRC = WORK / "user", WORK / "proj" / "slides", WORK / "원본 문서"
USER.mkdir(parents=True)
SRC.mkdir(parents=True)
(SRC / "a.txt").write_text("원본", encoding="utf-8")
BASE = {**os.environ, "NEXA_SLIDE_USER_DIR": str(USER), "PYTHONIOENCODING": "utf-8"}
for k in ("NEXA_SLIDE_WORKSPACE", "NEXA_SLIDE_SESSION", "NEXA_SLIDE_USER", "NEXA_SLIDE_HOME", "NEXA_SLIDE_REPO_ROOT", "NEXA_SLIDE_SOURCES"):
    BASE.pop(k, None)
WEB = {**BASE, "NEXA_SLIDE_SESSION": "web:claude", "NEXA_SLIDE_HOME": str(STUDIO.parent)}
FAILS = []


def check(name, cond, extra=""):
    print(("OK  " if cond else "FAIL"), name, "" if cond else str(extra)[-400:])
    if not cond:
        FAILS.append(name)


def run(cmd, env, cwd=None):
    return subprocess.run([sys.executable, *map(str, cmd)], env=env, cwd=str(cwd) if cwd else None, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)


def out(r):
    return (r.stdout or "") + (r.stderr or "")


r = run([STUDIO / "init_workspace.py", WS.parent, "--title", "권한 시험", "--port", "5698"], BASE)
check("시험 작업 공간 만들기", (WS / "nexa.py").is_file(), out(r))
NX = WS / "nexa.py"
(WS / "tools").mkdir(exist_ok=True)
tool_py = WS / "tools" / "scan.py"
tool_py.write_text("import os, sys\nprint('SCAN', os.getcwd().replace(chr(92), '/').split('/')[-1], os.environ.get('NEXA_SLIDE_SOURCES', ''), sys.argv[1:])\n", encoding="utf-8")
helper = WS / "tools" / "helper.py"
helper.write_text("X = 1\n", encoding="utf-8")


def reg():
    fs = list((USER / "hub" / ".studio" / "wsgrants").glob("*.json"))
    return json.loads(fs[0].read_text("utf-8")) if fs else {}


# ① 등록
r = run([NX, "session_grants", "source", "add", SRC], BASE, WS)
check("폴더 등록", r.returncode == 0 and str(SRC.resolve()) in reg().get("sources", []), out(r))
r = run([NX, "session_grants", "source", "add", STUDIO.parent], BASE, WS)
check("엔진 폴더는 등록 거절", r.returncode != 0 and "엔진" in out(r), out(r))
r = run([NX, "session_grants", "source", "add", WORK / "없는 폴더"], BASE, WS)
check("없는 폴더는 등록 거절", r.returncode != 0, out(r))
r = run([NX, "session_grants", "tool", "add", "scan", "--cwd", WS, "--pin", "tools/helper.py", "--", "python", "tools/scan.py"], BASE, WS)
t = reg().get("tools", {}).get("scan", {})
check("도구 등록(명령·폴더·인자 안 받음·고정 2개)", r.returncode == 0 and t.get("cmd") == ["python", "tools/scan.py"] and t.get("args") is False and len(t.get("pins", {})) == 2, out(r) + str(t))
r = run([NX, "session_grants", "tool", "add", "scan2", "--cwd", WS, "--args", "--", "python", "tools/scan.py", "--fixed"], BASE, WS)
check("도구 등록(인자 받음)", r.returncode == 0 and reg()["tools"]["scan2"]["args"] is True, out(r))
r = run([NX, "session_grants", "tool", "add", "bad name!", "--", "python", "x.py"], BASE, WS)
check("이상한 도구 이름 거절", r.returncode != 0, out(r))
gdir = (USER / "hub" / ".studio" / "wsgrants").resolve()
check("등록 파일이 작업 공간 밖(사용자 폴더)", WS.resolve() not in gdir.parents and "sources" not in (WS / "nexa-slide.json").read_text("utf-8"))
r = run([NX, "session_grants", "source", "add", WORK], WEB, WS)
check("웹 세션 안(실행기): 등록 거절", r.returncode != 0 and "웹 세션" in out(r) and str(WORK.resolve()) not in reg()["sources"], out(r))
r = run([STUDIO / "session_grants.py", "source", "add", str(WORK), "-W", str(WS)], {**WEB, "NEXA_SLIDE_WORKSPACE": str(WS)})
check("웹 세션 안(직접): 등록 거절", r.returncode != 0 and "웹 세션 안에서는" in out(r) and str(WORK.resolve()) not in reg()["sources"], out(r))
r = run([NX, "session_grants", "list"], BASE, WS)
check("목록에 폴더·도구가 보인다", str(SRC.resolve()) in out(r) and "scan2" in out(r) and "인자 받음" in out(r), out(r))

# ② 실행
r = run([NX, "tool"], BASE, WS)
check("tool(목록)", r.returncode == 0 and "scan" in out(r) and "scan2 [인자" in out(r), out(r))
r = run([NX, "tool", "scan"], BASE, WS)
check("터미널에서 실행 - 등록 폴더에서 돌고 추가 읽기 폴더가 환경으로 간다", r.returncode == 0 and "SCAN slides" in out(r) and str(SRC.resolve()) in out(r), out(r))
r = run([NX, "tool", "scan", "--x"], BASE, WS)
check("인자 안 받는 도구에 인자 → 거절", r.returncode != 0 and "SCAN" not in out(r), out(r))
r = run([NX, "tool", "scan2", "--more", "a b"], BASE, WS)
check("인자 받는 도구 - 등록 인자 뒤에 붙는다", r.returncode == 0 and "['--fixed', '--more', 'a b']" in out(r), out(r))
r = run([NX, "tool", "nope"], BASE, WS)
check("등록 안 된 이름 거절", r.returncode != 0 and "등록되지 않은" in out(r), out(r))
r = run([NX, "tool", "scan"], WEB, WS)
check("웹 세션인데 서버에 확인할 수 없으면 거절(환경 변수로 열리지 않는다)", r.returncode != 0 and "SCAN" not in out(r) and "권한" in out(r), out(r))
helper.write_text("X = 2\n", encoding="utf-8")
r = run([NX, "tool", "scan"], BASE, WS)
check("고정 파일(불러 쓰는 모듈)이 달라지면 거절", r.returncode != 0 and "SCAN" not in out(r) and "helper.py" in out(r), out(r))
r = run([NX, "session_grants", "list"], BASE, WS)
check("목록이 달라진 고정 파일을 알린다", "달라짐" in out(r), out(r))
r = run([NX, "session_grants", "tool", "repin", "scan"], BASE, WS)
r2 = run([NX, "tool", "scan"], BASE, WS)
check("repin 뒤 다시 실행", r.returncode == 0 and r2.returncode == 0 and "SCAN" in out(r2), out(r) + out(r2))
tool_py.write_text(tool_py.read_text("utf-8") + "print('TAMPERED')\n", encoding="utf-8")
r = run([NX, "tool", "scan2"], BASE, WS)
check("도구 스크립트가 달라지면 거절", r.returncode != 0 and "TAMPERED" not in out(r), out(r))
logs = list((USER / "hub" / "logs").glob("access-*.log"))
log = logs[0].read_text("utf-8") if logs else ""
check("실행·거절이 접근 로그에 남는다", '"event":"tool.run:scan:rc=0"' in log and '"result":"deny"' in log, log[-600:])
r = run([NX, "session_grants", "tool", "rm", "scan2"], BASE, WS)
r2 = run([NX, "session_grants", "source", "rm", SRC], BASE, WS)
check("빼기", "scan2" not in reg()["tools"] and reg()["sources"] == [], out(r) + out(r2))

# ③ 권한 규칙
sys.path.insert(0, str(STUDIO))
# 이 프로세스 안에서 부르는 agents 도 격리된 사용자 폴더를 읽게 - 안 넣으면 실제 사용자 설정(전역 스위치를 켠 PC)을 읽어 '전역 기본은 꺼짐'이 깨진다
os.environ.update({k: v for k, v in BASE.items() if k == "NEXA_SLIDE_USER_DIR"})
for _k in ("NEXA_SLIDE_WORKSPACE", "NEXA_SLIDE_SESSION", "NEXA_SLIDE_USER", "NEXA_SLIDE_HOME", "NEXA_SLIDE_REPO_ROOT", "NEXA_SLIDE_SOURCES"):
    os.environ.pop(_k, None)
import agents  # noqa: E402

perms = agents.source_grants({"allow": [], "deny": []}, [SRC])
p = agents.claude_path(SRC)
check("추가 읽기 폴더 = Read 허용 + Edit·Write deny", perms["allow"] == [f"Read({p}/**)"] and perms["deny"] == [f"Edit({p}/**)", f"Write({p}/**)"], perms)
check("전역 스위치 키", agents.GRANT_KEYS.get("sources") == "sessionAllowSources" and agents.GRANT_KEYS.get("tools") == "sessionAllowTools")
check("세션 권한 목록 · 라벨", agents.SESSION_GRANTS == ("git", "push", "root", "sources", "tools") and set(agents.GRANT_LABEL) == set(agents.SESSION_GRANTS))
eff = agents.effective({})
check("전역 기본은 꺼짐", eff["grants"].get("sources") is False and eff["grants"].get("tools") is False, eff["grants"])
import hub  # noqa: E402

check("허브 전역 설정 키에 들어 있다", {"sessionAllowSources", "sessionAllowTools"} <= set(hub.SESSION_KEYS))
import sessguard  # noqa: E402

check("허용 목록: tool 은 있고 session_grants 는 없다", "tool" in sessguard.allowed_tools() and "session_grants" not in sessguard.allowed_tools())
probe = WORK / "probe.py"
probe.write_text("import json, sys\nsys.path.insert(0, sys.argv[1])\nimport wsession as w\np = w.WorkspaceProfile()\n"
                 "print(json.dumps(p.settings_json(grants=['sources'], sources=[sys.argv[2]])['permissions']))\n", encoding="utf-8")
r = run([probe, STUDIO, SRC], {**BASE, "NEXA_SLIDE_WORKSPACE": str(WS)}, WS)
try:
    pm = json.loads(r.stdout.strip().splitlines()[-1])
except (ValueError, IndexError):
    pm = {}
check("세션 권한 파일에 추가 읽기 폴더 규칙이 들어간다", f"Read({p}/**)" in pm.get("allow", []) and f"Edit({p}/**)" in pm.get("deny", []) and f"Write({p}/**)" in pm.get("deny", []), out(r))

# -W 를 하위 명령 뒤에 적어도 된다(fa634ad - 안내문 'source add <폴더> [-W …]' 과 맞춤) · 앞에 적는 것도 그대로
SRC2 = WORK / "원본 둘"
SRC2.mkdir(exist_ok=True)
ra = run([STUDIO / "session_grants.py", "source", "add", SRC2, "-W", WS], BASE, WORK)
rl = run([STUDIO / "session_grants.py", "list", "-W", WS], BASE, WORK)
rr = run([STUDIO / "session_grants.py", "-W", WS, "source", "rm", SRC2], BASE, WORK)
rl2 = run([STUDIO / "session_grants.py", "--workspace", str(WS), "list"], BASE, WORK)
check("엔진 쪽 session_grants.py: -W 를 하위 명령 뒤에(source add · list) · 앞에(source rm · --workspace list)", ra.returncode == 0 and "원본 둘" in rl.stdout and rr.returncode == 0 and "원본 둘" not in rl2.stdout and rl2.returncode == 0, [out(ra)[-200:], rl.stdout[-200:], out(rr)[-200:]])

print("실패", len(FAILS))
sys.exit(1 if FAILS else 0)
