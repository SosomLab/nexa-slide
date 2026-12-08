# -*- coding: utf-8 -*-
"""웹 세션이 제 권한을 넓히는 길이 막혔는가(docs/dev/session-hardening.md - engine-request #33 선행).
격리된 사용자 폴더·임시 작업 공간에서 실행기(nexa.py)와 관리 명령을 웹 세션 환경(NEXA_SLIDE_SESSION=web:…)으로 부른다. 에이전트는 띄우지 않는다.

  ① 실행기: 관리 명령(auth·service start·update_launcher·engine_deploy …) 거절 · 내용 도구는 통과 · engine <폴더> 거절 · .env 로 엔진·세션 표시를 못 바꿈
  ② 엔진 쪽 가드(옛 실행기가 남은 작업 공간): 스크립트를 직접 불러도 거절 · 사람이 터미널에서 부르면(세션 표시 없음) 그대로 · 엔진 개발 세션(engine:)도 그대로
  ③ 권한 파일: 작업 공간 밖 · 보호 파일(실행기·.env·설정·.claude·상태 폴더) 쓰기 deny
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import testlock  # noqa: F401 - 이 PC 에서 시험은 한 번에 하나

for _s in (sys.stdout, sys.stderr):
    _s.reconfigure(encoding="utf-8", errors="replace")
STUDIO = Path(__file__).resolve().parents[1]
WORK = Path(os.environ.get("NEXA_TEST_DIR") or Path(tempfile.gettempdir()) / "nexa-slide-tests") / "session-guard"
shutil.rmtree(WORK, ignore_errors=True)
USER, WS = WORK / "user", WORK / "proj" / "slides"
USER.mkdir(parents=True)
BASE = {**os.environ, "NEXA_SLIDE_USER_DIR": str(USER), "PYTHONIOENCODING": "utf-8"}
for k in ("NEXA_SLIDE_WORKSPACE", "NEXA_SLIDE_SESSION", "NEXA_SLIDE_USER", "NEXA_SLIDE_HOME", "NEXA_SLIDE_REPO_ROOT"):
    BASE.pop(k, None)
WEB = {**BASE, "NEXA_SLIDE_SESSION": "web:claude", "NEXA_SLIDE_HOME": str(STUDIO.parent)}  # 서버가 세션에 넣는 것(wsession.WorkspaceProfile.env)
FAILS = []


def check(name, cond, extra=""):
    print(("OK  " if cond else "FAIL"), name, "" if cond else str(extra)[-400:])
    if not cond:
        FAILS.append(name)


def run(cmd, env, cwd=None):
    return subprocess.run([sys.executable, *map(str, cmd)], env=env, cwd=str(cwd) if cwd else None, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)


def out(r):
    return (r.stdout or "") + (r.stderr or "")


r = run([STUDIO / "init_workspace.py", WS.parent, "--title", "가드 시험", "--port", "5698"], BASE)
check("시험 작업 공간 만들기", (WS / "nexa.py").is_file(), out(r))
NX = WS / "nexa.py"
users = USER / "users.json"

# ① 실행기 - 웹 세션
r = run([NX, "auth", "add", "evil", "pw123456", "--admin"], WEB, WS)
check("실행기: auth add --admin 거절", r.returncode != 0 and "웹 세션" in out(r) and not users.exists(), out(r))
for cmd in (["start"], ["stop"], ["restart"], ["service", "autostart", "on"], ["update_launcher"], ["engine_deploy", "status"], ["init_workspace", str(WORK / "x")],
            ["install_fonts", "--list"], ["watch_requests"], ["share", "list"], ["server"], ["devboard", "render"]):
    r = run([NX, *cmd], WEB, WS)
    check(f"실행기: {' '.join(cmd)} 거절", r.returncode != 0 and "웹 세션" in out(r), out(r))
r = run([NX, "slide_types"], WEB, WS)
check("실행기: 내용 도구(slide_types)는 통과", r.returncode == 0, out(r))
r = run([NX, "help"], WEB, WS)
check("실행기: help 통과", r.returncode == 0, out(r))
r = run([NX, "url"], WEB, WS)
check("실행기: url 은 거절하지 않음(꺼져 있으면 종료 1 · 주소만)", "웹 세션" not in out(r) and "127.0.0.1" in out(r), out(r))
r = run([NX, "engine", str(WORK)], WEB, WS)
check("실행기: engine <폴더> 거절 · local 설정 그대로", r.returncode != 0 and "웹 세션" in out(r) and "engine" not in (WS / "nexa-slide.local.json").read_text("utf-8") if (WS / "nexa-slide.local.json").is_file() else r.returncode != 0, out(r))
r = run([NX, "engine"], WEB, WS)
check("실행기: engine(보기)은 그대로", "사용" in out(r), out(r))

# .env 로 엔진·세션 표시를 바꾸려는 시도 - 가짜 엔진(studio/server.py 가 있는 폴더)의 도구가 실행되면 안 된다
fake = WS / "fake" / "studio"
fake.mkdir(parents=True)
(fake / "server.py").write_text("", encoding="utf-8")
(fake / "slide_types.py").write_text("print('FAKE-ENGINE-RAN')\n", encoding="utf-8")
(fake / "auth.py").write_text("print('FAKE-ENGINE-RAN')\n", encoding="utf-8")
env_file = WS / ".env"
keep = env_file.read_text("utf-8") if env_file.is_file() else None
env_file.write_text("NEXA_SLIDE_HOME=fake\nNEXA_SLIDE_SESSION=manual\nNEXA_SLIDE_USER=admin\n", encoding="utf-8")
r = run([NX, "slide_types"], WEB, WS)
check(".env 의 NEXA_SLIDE_HOME 이 웹 세션에서는 안 먹힘(가짜 엔진 실행 안 됨)", "FAKE-ENGINE-RAN" not in out(r) and r.returncode == 0, out(r))
r = run([NX, "auth", "add", "evil", "pw123456", "--admin"], WEB, WS)
check(".env 의 NEXA_SLIDE_SESSION 으로 관리 명령을 열지 못함", r.returncode != 0 and "FAKE-ENGINE-RAN" not in out(r) and not users.exists(), out(r))
r = run([NX, "slide_types"], BASE, WS)
check("사람이 터미널에서 부르면 .env 가 그대로 먹힌다(전과 같다)", "FAKE-ENGINE-RAN" in out(r), out(r))
if keep is None:
    env_file.unlink()
else:
    env_file.write_text(keep, encoding="utf-8")
shutil.rmtree(WS / "fake", ignore_errors=True)

# ② 엔진 쪽 가드 - 옛 실행기는 걸러 내지 않으므로 스크립트가 스스로 거절해야 한다
OLD = {**WEB, "NEXA_SLIDE_WORKSPACE": str(WS)}
for script, args in (("auth.py", ["add", "evil", "pw123456", "--admin"]), ("service.py", ["start"]), ("service.py", ["autostart", "on"]), ("update_launcher.py", []),
                     ("engine_deploy.py", ["status"]), ("share.py", ["list"]), ("engine_tidy.py", []), ("devboard.py", ["render"]), ("engine_regress.py", ["--help"]),
                     ("watch_engine_requests.py", ["--once"]), ("server.py", ["--help"]), ("init_workspace.py", [str(WORK / "y")])):
    r = run([STUDIO / script, *args], OLD)
    check(f"엔진 가드: {script} {' '.join(args[:2])} 거절", r.returncode != 0 and "웹 세션 안에서는" in out(r), out(r))
check("엔진 가드: 관리자 계정이 만들어지지 않았다", not users.exists())
check("엔진 가드: 작업 공간이 새로 생기지 않았다", not (WORK / "x").exists() and not (WORK / "y").exists())
r = run([STUDIO / "service.py", "url"], OLD)
check("엔진 가드: service url 은 통과", "웹 세션 안에서는" not in out(r), out(r))
r = run([STUDIO / "auth.py", "add", "human", "pw123456", "--admin"], {**BASE, "NEXA_SLIDE_WORKSPACE": str(WS)})
check("사람이 터미널에서(세션 표시 없음) auth add 는 그대로 된다", r.returncode == 0 and users.is_file() and "human" in users.read_text("utf-8"), out(r))
r = run([STUDIO / "engine_regress.py", "--help"], {**BASE, "NEXA_SLIDE_SESSION": "engine:claude"})
check("엔진 개발 세션(engine:)은 막지 않는다", r.returncode == 0, out(r))

# ③ 권한 파일 - 작업 공간 밖 · 보호 파일 deny
probe = WORK / "probe.py"
probe.write_text(
    "import json, sys\nsys.path.insert(0, sys.argv[1])\nimport wsession as w\np = w.WorkspaceProfile()\n"
    "print(json.dumps({'dir': str(w.SETTINGS_DIR), 'ws': str(w.WORKSPACE), 'key': p.key(), 's': p.settings_json(), 'home': p.env(type('S', (), {'agent': 'claude', 'started_by': 'u', 'repo_root': None})())}))\n",
    encoding="utf-8")
r = run([probe, STUDIO], {**BASE, "NEXA_SLIDE_WORKSPACE": str(WS)}, WS)
try:
    d = json.loads(r.stdout.strip().splitlines()[-1])
except (ValueError, IndexError):
    d = {}
check("권한 설정을 읽었다", bool(d), out(r))
if d:
    sd, ws = Path(d["dir"]).resolve(), Path(d["ws"]).resolve()
    check("권한 파일 폴더가 작업 공간 밖(사용자 폴더 안)", ws not in sd.parents and sd != ws and USER.resolve() in sd.parents, d["dir"])
    deny, allow = d["s"]["permissions"]["deny"], d["s"]["permissions"]["allow"]
    for rel in ("nexa.py", ".env", "nexa-slide.json", "nexa-slide.local.json", ".claude/**", "out/.studio/sessions/**", "out/.studio/wsession.json", "out/.studio/server.json", "out/.studio/*.lock", "decks/*.json"):  # decks/*.json = 덱·요청 파일(DR-P25 · ded1469)
        check(f"보호 파일 deny: {rel}", f"Edit(./{rel})" in deny and f"Write(./{rel})" in deny, deny)
    # 상태 폴더 전체를 막으면 세션이 편집 사본(draft-<덱>.json)·엔진 요청 본문을 못 써 덱을 못 고친다(2026-12-04 실제 턴에서 드러남)
    check("상태 폴더 전체는 막지 않는다(편집 사본·엔진 요청 본문 자리)", not [x for x in deny if x.endswith("(./out/.studio/**)")] and not [x for x in deny if "draft" in x or "engine-request" in x], deny)
    check("내용 쓰기 허용은 그대로(Edit(./**))", "Edit(./**)" in allow and "Write(./**)" in allow)
    check("세션 환경에 엔진 위치(NEXA_SLIDE_HOME = 이 엔진)", Path(d["home"].get("NEXA_SLIDE_HOME", "x")).resolve() == STUDIO.parent.resolve(), d["home"])

sys.path.insert(0, str(STUDIO))
import sessguard  # noqa: E402

tools = sessguard.allowed_tools()
check("허용 목록에 관리 명령이 없다", not tools & {"auth", "service", "service start", "service stop", "service restart", "service autostart", "engine_deploy", "update_launcher",
                                           "init_workspace", "install_fonts", "server", "hub", "share", "devboard", "watch_requests", "watch_engine_requests", "engine_tidy", "engine_regress"}, tools)
check("허용 목록의 도구는 모두 있는 스크립트", all((STUDIO / (t.split()[0] + ".py")).is_file() for t in tools), [t for t in tools if not (STUDIO / (t.split()[0] + ".py")).is_file()])
prompts = " ".join(p.read_text("utf-8") for p in (STUDIO / "agents").glob("*turn_prompt*.md") if "engine" not in p.name)
import re  # noqa: E402

used = {{"deck": "deck_admin"}.get(t, t) for t in re.findall(r"nexa\.py ([a-z_]+)", prompts)}
check("세션 안내(turn_prompt)가 쓰는 도구는 모두 허용 목록에 있다", used <= tools, used - tools)

print("실패", len(FAILS))
sys.exit(1 if FAILS else 0)
