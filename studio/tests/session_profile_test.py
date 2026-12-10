# -*- coding: utf-8 -*-
"""웹 세션 접속 프로필(DR-P38~P43 · 01b18b4 · 64da45b · 0fa6efd · 656930c · 2efb5a4) - 에이전트(claude)는 띄우지 않는다.

  ① 순수 계산: profile_max(전역 · 작업 공간 상한) · profile_plan(프로필 → 웹 · grants · PC 읽기 · 저장소 아님 · 등록 없음 · 작업 공간 끔)
  ② 권한 JSON(settings_json): workspace = 웹 · git 없음 / project = WebSearch·WebFetch · git·push 허용 · 강제 push deny / all = + Read(//**) ·
     blockReadsOutsideWorkingDirectories 없음 · 비밀 자리 Read deny · 쓰기 허용은 저장소 안뿐
  ③ 실행 인자(turn_cmd): workspace · project = --restricted / all = --restricted 유지 + --add-dir 에 저장소 + 드라이브 뿌리(agents.pc_roots - c894296 · 설정 합침을 막으려 제한 모드를 풀지 않음) · --setting-sources 없음 · PowerShell 없음 /
     개발(dev) = --restricted 없음 · PowerShell·WebFetch·WebSearch · 셋 다 --permission-mode dontAsk · dangerously/bypass 없음 · 옛 판(--restricted 없음) 분기
  ④ 개발 프로필 권한(dev_settings): 저장소 .claude/settings.json allow·deny 그대로 + ask → deny · Read(//**) · 비밀 자리 deny · mcp__* deny · Edit/Write 는 저장소 안
  ⑤ 턴 지침(git_note): project/all = '커밋 하나' · 'git add -A' 금지 · push / all = 'PC 전체 읽기'
  ⑥ 격리 서버 /api/agent: profiles 3개 · 관리자(로컬 직접) 모두 allowed · sessionProfileMax=project 면 all 막힘 · engineProfiles(engine · dev) · codex + project 거절
"""
import json
import os
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
from pathlib import Path

import testlock  # noqa: F401 - 이 PC 에서 시험은 한 번에 하나(고정 포트·임시 폴더를 같이 쓴다, testlock.py)
import srvwait  # noqa: E402

for _s in (sys.stdout, sys.stderr):
    _s.reconfigure(encoding="utf-8", errors="replace")
HERE = Path(__file__).resolve().parent
STUDIO = HERE.parent
WORK = Path(os.environ.get("NEXA_TEST_DIR") or Path(tempfile.gettempdir()) / "nexa-slide-tests")
USER, PROJ, PORT = WORK / "user-prof", WORK / "projects", 5667
WS = PROJ / "prof시험" / "slides"
for _d in (USER, PROJ):
    _d.mkdir(parents=True, exist_ok=True)
os.environ["NEXA_SLIDE_USER_DIR"] = str(USER)
os.environ["NEXA_SLIDE_PROJECTS"] = str(PROJ)
SETTINGS = USER / "settings.json"
SETTINGS.write_text("{}", encoding="utf-8")
sys.path.insert(0, str(STUDIO))
import agents  # noqa: E402
from agents.claude import ClaudeAgent  # noqa: E402

FAILS = []


def check(name, cond, extra=""):
    print(("OK  " if cond else "FAIL"), name, "" if cond else str(extra)[:400])
    if not cond:
        FAILS.append(name)


def set_max(v):
    SETTINGS.write_text(json.dumps({"sessionProfileMax": v} if v else {}), encoding="utf-8")


# ① 순수 계산
set_max(None)
check("① profile_max 기본 = all", agents.profile_max() == "all", agents.profile_max())
set_max("project")
check("  전역 sessionProfileMax=project → project", agents.profile_max() == "project", agents.profile_max())
check("  작업 공간 설정이 더 좁으면(workspace) 그것", agents.profile_max({"sessionProfileMax": "workspace"}) == "workspace")
check("  작업 공간 설정이 더 넓어도(all) 전역 상한이 이김", agents.profile_max({"sessionProfileMax": "all"}) == "project")
set_max("엉뚱")
check("  모르는 값은 무시(all)", agents.profile_max() == "all")
set_max(None)
P = agents.profile_plan
check("  workspace → 웹 ✕ · grants 없음 · PC ✕", P("workspace", True, True, True) == (False, [], False), P("workspace", True, True, True))
check("  project(저장소 · 등록 있음) → 웹 · git·push·root·sources·tools · PC ✕", P("project", True, True, True) == (True, ["git", "push", "root", "sources", "tools"], False), P("project", True, True, True))
check("  all → project 와 같은 grants + PC ✓", P("all", True, True, True) == (True, ["git", "push", "root", "sources", "tools"], True), P("all", True, True, True))
check("  저장소 아님 → git·push·root 빠짐", P("project", False, True, True)[1] == ["sources", "tools"], P("project", False, True, True))
check("  등록 없음 → sources·tools 빠짐", P("project", True, False, False)[1] == ["git", "push", "root"], P("project", True, False, False))
check("  작업 공간 설정 allowPush=false 면 push 빠짐 · allowWeb=false 면 웹 ✕",
      "push" not in P("project", True, True, True, {agents.GRANT_KEYS["push"]: False})[1] and P("project", True, True, True, {agents.GRANT_KEYS.get("web", "sessionAllowWeb"): False})[0] is False,
      (agents.GRANT_KEYS, P("project", True, True, True, {agents.GRANT_KEYS["push"]: False})))

# ② 권한 JSON - wsession 의 settings_json 은 작업 공간이 필요하므로 같은 조립(web_settings + pc_grants + git_grants)을 agents 로 본다
REPO = WORK / "prof-repo"
REPO.mkdir(parents=True, exist_ok=True)
r = agents.claude_path(REPO)


def perms(profile):
    web, grants, pc = P(profile, True, False, False)
    s = agents.web_settings(web)
    if pc:
        agents.pc_grants(s["permissions"], home=WORK / "home")
    agents.git_grants(s["permissions"], set(grants), REPO)
    return s["permissions"]


pw, pp, pa = perms("workspace"), perms("project"), perms("all")
has = lambda p, x: x in p.get("allow", [])  # noqa: E731
check("② workspace: WebSearch · WebFetch · git commit · push 허용 없음", not any(has(pw, x) for x in ("WebSearch", "WebFetch", "Bash(git commit *)", "Bash(git push*)")), pw.get("allow"))
check("  project: WebSearch · WebFetch · git commit · git push 허용 · 강제 push · reset --hard deny",
      all(has(pp, x) for x in ("WebSearch", "WebFetch", "Bash(git commit *)", "Bash(git push*)")) and all(x in pp.get("deny", []) for x in ("Bash(git push --force*)", "Bash(git reset --hard*)")), pp)
check("  project: 저장소 루트 쓰기 허용(Edit/Write(<repo>/**))", any(x.startswith("Edit(") and r in x for x in pp["allow"]) and any(x.startswith("Write(") and r in x for x in pp["allow"]), [x for x in pp["allow"] if x.startswith(("Edit", "Write"))])
check("  project: PC 전체 읽기 없음(Read(//**) 없음)", not has(pp, "Read(//**)"))
h = agents.claude_path(WORK / "home")
check("  all: Read(//**) 허용 · blockReadsOutsideWorkingDirectories 없음",
      has(pa, "Read(//**)") and "blockReadsOutsideWorkingDirectories" not in pa, {k: v for k, v in pa.items() if k != "allow" and k != "deny"})
check("  all: 비밀 자리 Read deny(.ssh · .aws · .env · *.pem · Credentials)",
      all(x in pa["deny"] for x in (f"Read({h}/.ssh/**)", f"Read({h}/.aws/**)", "Read(//**/.env)", "Read(//**/*.pem)", f"Read({h}/AppData/Roaming/Microsoft/Credentials/**)")), [x for x in pa["deny"] if x.startswith("Read")][:8])
wr = [x for x in pa["allow"] if x.startswith(("Edit(", "Write("))]
check("  all: 쓰기 허용은 저장소 안뿐(Edit/Write 의 경로가 모두 저장소 아래 또는 상대 경로)", wr and all((r in x) or x.startswith(("Edit(./", "Write(./")) for x in wr) and not any("//**" in x for x in wr), wr)

# ③ 실행 인자
A = ClaudeAgent()
FL = {"--restricted": True, "--tools": True, "--setting-sources": True, "--permission-prompts": True, "--strict-mcp-config": True}


def cmd(**k):
    return A.turn_cmd("sonnet", settings_path="x.json", flags=FL, **k)


ROOTS = agents.pc_roots()
REPO_X = str(Path(__file__).resolve().parents[2])
cw, cp, ca, cd = cmd(), cmd(allow_web=True, add_dirs=[REPO_X]), cmd(allow_web=True, add_dirs=[REPO_X] + ROOTS), cmd(dev=True)
adds = lambda c: [c[i + 1] for i, x in enumerate(c) if x == "--add-dir"]  # noqa: E731
tools = lambda c: c[c.index("--tools") + 1] if "--tools" in c else ""  # noqa: E731
check("③ workspace · project: --restricted 있음", "--restricted" in cw and "--restricted" in cp, (cw, cp))
check("  project: --tools 에 WebFetch · WebSearch", "WebSearch" in tools(cp) and "WebFetch" in tools(cp), tools(cp))
check("  pc_roots(): 비어 있지 않음 · Windows 는 'X:\\' 세 글자 드라이브 뿌리 · 그 밖은 '/'",
      bool(ROOTS) and (all(len(x) == 3 and x[1:] == ":\\" and x[0].isalpha() for x in ROOTS) if os.name == "nt" else ROOTS == ["/"]), ROOTS)
check("  all: --restricted 있음(c894296 - 제한 모드를 풀면 작업 공간 settings.local.json 의 '항상 허용'이 합쳐짐) · --setting-sources 없음 · --tools 에 PowerShell 없음",
      "--restricted" in ca and "--setting-sources" not in ca and "PowerShell" not in tools(ca), ca)
check("  all: --add-dir = 저장소 루트 + pc_roots() 전부 · project 는 저장소뿐(드라이브 뿌리 없음) · workspace 는 --add-dir 없음",
      adds(ca) == [REPO_X] + ROOTS and adds(cp) == [REPO_X] and not adds(cw), {"all": adds(ca), "project": adds(cp), "workspace": adds(cw)})
src = (Path(__file__).resolve().parents[1] / "wsession.py").read_text(encoding="utf-8")
check("  wsession: '전체'(self.pc)일 때만 add_dirs 에 agents.pc_roots() · turn_cmd 에 pc 인자를 넘기지 않음",
      'agents.pc_roots() if getattr(self, "pc", False)' in src and '"pc": True' not in src, "wsession.py add_dirs")
check("  개발(dev): --restricted 없음 · --tools 에 PowerShell · WebFetch · WebSearch", "--restricted" not in cd and all(x in tools(cd) for x in ("PowerShell", "WebFetch", "WebSearch")), cd)
bad = [c for c in (cw, cp, ca, cd) if c[c.index("--permission-mode") + 1] != "dontAsk" or any("dangerously" in x or "bypass" in x.lower() for x in c)]
check("  넷 다 --permission-mode dontAsk · dangerously/bypass 없음", not bad, bad)
old = A.turn_cmd("sonnet", flags={**FL, "--restricted": False}, allow_web=True)
check("  옛 판(--restricted 없는 CLI): --setting-sources project,local + --disallowedTools 분기 그대로", "--restricted" not in old and "--disallowedTools" in old and "--setting-sources" in old, old)

# ④ 개발 프로필 권한
DREPO = WORK / "prof-dev-repo"
(DREPO / ".claude").mkdir(parents=True, exist_ok=True)
(DREPO / ".claude" / "settings.json").write_text(json.dumps({"permissions": {"allow": ["Bash(git status*)", "Bash(python *)"], "deny": ["Bash(git push --force*)"], "ask": ["Bash(git push*)"]}}), encoding="utf-8")
dv = agents.dev_settings(DREPO, home=WORK / "home")["permissions"]
dr = agents.claude_path(DREPO)
check("④ 개발: 저장소 allow 그대로 · deny 그대로 · ask 는 deny 로", all(x in dv["allow"] for x in ("Bash(git status*)", "Bash(python *)")) and all(x in dv["deny"] for x in ("Bash(git push --force*)", "Bash(git push*)")), dv)
check("  개발: Read(//**) · 비밀 자리 deny · mcp__* deny · WebSearch/WebFetch", "Read(//**)" in dv["allow"] and f"Read({h}/.ssh/**)" in dv["deny"] and "mcp__*" in dv["deny"] and all(x in dv["allow"] for x in ("WebSearch", "WebFetch")), dv)
dwr = [x for x in dv["allow"] if x.startswith(("Edit(", "Write("))]
check("  개발: Edit/Write 허용은 저장소 안뿐 · .git 안은 deny", dwr and all(dr in x for x in dwr) and f"Edit({dr}/.git/**)" in dv["deny"], dwr)
try:
    agents.dev_settings(WORK / "prof-no-repo")
    check("  개발: 저장소 권한 파일이 없으면 ValueError", False)
except ValueError:
    check("  개발: 저장소 권한 파일이 없으면 ValueError", True)

# ⑥ 격리 서버 /api/agent(관리자 = 이 PC 직접 접속)
ENV = {**os.environ, "PYTHONIOENCODING": "utf-8", "NEXA_SLIDE_WORKSPACE": str(WS)}
if not (WS / "nexa-slide.json").is_file():
    subprocess.run([sys.executable, str(STUDIO / "init_workspace.py"), str(WS.parent), "--title", "prof시험", "--port", str(PORT)], env=ENV, capture_output=True, text=True, encoding="utf-8")


def server(max_v):
    set_max(max_v)
    srvwait.must_free(PORT)
    s = subprocess.Popen([sys.executable, str(STUDIO / "server.py"), "--workspace", str(WS), "--port", str(PORT)], env=ENV, cwd=str(WS), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    srvwait.must_up(s, f"http://127.0.0.1:{PORT}/api/decks", 60)
    return s


def req(method, path, body=None):
    base = f"http://127.0.0.1:{PORT}"
    h = {"Accept": "application/json", "Origin": base, "Content-Type": "application/json"}
    try:
        with urllib.request.urlopen(urllib.request.Request(base + path, data=json.dumps(body).encode() if body is not None else None, method=method, headers=h), timeout=60) as x:
            return x.status, json.loads(x.read() or b"{}")
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read() or b"{}")
        except ValueError:
            return e.code, {}


for mx in (None, "project"):
    srv = server(mx)
    try:
        st, a = req("GET", "/api/agent")
        prof = a.get("profiles") or []
        ids = [p.get("id") for p in prof]
        allowed = {p.get("id"): p.get("allowed") for p in prof}
        if mx is None:
            check("⑥ /api/agent: profiles 3개(workspace · project · all) · 항목에 label · icon · caps · desc", st == 200 and ids == ["workspace", "project", "all"] and all(p.get("label") and p.get("icon") and p.get("caps") and p.get("desc") for p in prof), a)
            check("  관리자(로컬 직접): 셋 다 allowed · 기본 profile = workspace", allowed == {"workspace": True, "project": True, "all": True} and a.get("profile") == "workspace", (allowed, a.get("profile")))
            ep = a.get("engineProfiles") or []
            check("  engineProfiles = engine · dev · engineProfile = engine · dev 는 claudeOnly · adminOnly", [p.get("id") for p in ep] == ["engine", "dev"] and a.get("engineProfile") == "engine" and any(p.get("id") == "dev" and p.get("claudeOnly") and p.get("adminOnly") for p in ep), ep)
            st2, r2 = req("POST", "/api/wsession", {"action": "start", "agent": "codex", "model": "x", "profile": "project"})
            check("  codex + project → 거절(4xx)", 400 <= st2 < 500, (st2, r2))
            st3, r3 = req("POST", "/api/wsession", {"action": "start", "agent": "claude", "model": "sonnet", "profile": "엉뚱"})
            check("  모르는 프로필 → 거절(4xx)", 400 <= st3 < 500, (st3, r3))
            st4, r4 = req("POST", "/api/engine/session", {"action": "start", "profile": "엉뚱"})
            check("  /api/engine/session 모르는 프로필 → 4xx(엔진 세션을 띄우지 않음)", 400 <= st4 < 500, (st4, r4))
        else:
            check("  sessionProfileMax=project → all 만 막힘(project · workspace 는 됨)", allowed == {"workspace": True, "project": True, "all": False}, allowed)
            st5, r5 = req("POST", "/api/wsession", {"action": "start", "agent": "claude", "model": "sonnet", "profile": "all"})
            check("  상한 project 에서 all 시작 → 거절(4xx)", 400 <= st5 < 500, (st5, r5))
    finally:
        srv.terminate()
        try:
            srv.wait(timeout=20)
        except Exception:  # noqa: BLE001
            pass
set_max(None)

# ⑤ 턴 지침(git_note) - 작업 공간 서버 프로필로(이 시험 작업 공간)
os.environ["NEXA_SLIDE_WORKSPACE"] = str(WS)
from types import SimpleNamespace as NS  # noqa: E402
import wsession  # noqa: E402
WP = wsession.WorkspaceProfile()
G = ["git", "push", "root"]
n_ws = WP.git_note(NS(grants=[], profile="workspace", pc=False, started_by="bob", repo_root=None, sources=[]))
n_pj = WP.git_note(NS(grants=G, profile="project", pc=False, started_by="bob", repo_root=str(REPO), sources=[]))
n_all = WP.git_note(NS(grants=G, profile="all", pc=True, started_by="bob", repo_root=str(REPO), sources=[]))
check("⑤ 턴 지침: workspace = 덧붙임 없음", n_ws == "", n_ws[:200])
check("  project: '커밋 하나' · 바로 git push · 'git add -A' 금지(경로 지정) · PC 읽기 안내 없음",
      "커밋 하나" in n_pj and "git push" in n_pj and "git add -A" in n_pj and "PC 전체 읽기" not in n_pj, n_pj[-600:])
check("  all: 위 + 'PC 전체 읽기' 안내(비밀 자리는 읽지 않음)", "커밋 하나" in n_all and "PC 전체 읽기" in n_all and "비밀" in n_all, n_all[-400:])
print("실패:", FAILS or "없음")
print("  (미확인) 실제 claude CLI 에서 Read(//**) 가 다른 드라이브까지 읽히는지 - 넓은 권한을 실제로 여는 실행이라 시험에서 띄우지 않음(사용자 몫)")
sys.exit(1 if FAILS else 0)
