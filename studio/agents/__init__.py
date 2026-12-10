# -*- coding: utf-8 -*-
"""AI 세션 어댑터 묶음 - claude(확인됨) · codex(미확인). docs/dev/web-session-design.md 4·7절.

    get(name)                 어댑터 인스턴스
    probe_all(refresh)        {이름: probe 결과}
    effective(ws_cfg)         우선순위를 적용한 기본값 {agent, model, sources} - 전역(사용자 설정 sessionAgent·sessionModel) < 작업 공간 설정(같은 키)
    web_settings(allow_web)   웹 세션에 --settings 로 넘길 권한 JSON(dict) - permissions.json 의 workspace + web. allow_web 면 WebFetch·WebSearch 를 deny 에서 빼고 allow 에
"""
import json
import sys
from pathlib import Path

STUDIO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDIO))
from paths import load_settings  # noqa: E402
from .claude import ClaudeAgent  # noqa: E402
from .codex import CodexAgent  # noqa: E402

AGENTS = {"claude": ClaudeAgent, "codex": CodexAgent}
DEFAULT_AGENT, DEFAULT_MODEL = "claude", "opus"
LIMITS = {"sessionIdleMinutes": 60, "sessionTurnMinutes": 20, "sessionMax": 3, "sessionMaxTurns": 40, "sessionBudgetUsd": None,
          "engineMaxTurns": 150, "engineTurnMinutes": 60, "engineContinue": 2}  # 엔진 세션(개발 요청) - 도구 반복·턴 시간·한도에 걸렸을 때 같은 대화로 이어 하기 횟수


def get(name):
    cls = AGENTS.get(str(name or "").lower())
    if not cls:
        raise KeyError(f"모르는 에이전트: {name} (claude|codex)")
    return cls()


def probe_all(refresh=False):
    return {n: get(n).probe(refresh=refresh) for n in AGENTS}


def effective(ws_cfg=None):
    """전역 < 작업 공간 순으로 정한 에이전트·모델과 출처. (세션 시작 창의 선택은 호출 쪽이 덮어쓴다)"""
    s = load_settings()
    ws_cfg = ws_cfg or {}
    agent, a_src = DEFAULT_AGENT, "기본"
    if s.get("sessionAgent") in AGENTS:
        agent, a_src = s["sessionAgent"], "전역"
    if ws_cfg.get("sessionAgent") in AGENTS:
        agent, a_src = ws_cfg["sessionAgent"], "작업 공간"
    model, m_src = DEFAULT_MODEL, "기본"
    if s.get("sessionModel"):
        model, m_src = str(s["sessionModel"]), "전역"
    if ws_cfg.get("sessionModel"):
        model, m_src = str(ws_cfg["sessionModel"]), "작업 공간"
    limits = {k: (ws_cfg.get(k) if ws_cfg.get(k) is not None else s.get(k, v)) for k, v in LIMITS.items()}
    # 세션 단위로 고를 수 있는 권한 - 전역(관리자)이 켜야 하고, 작업 공간 설정에 false 로 두면 그 작업 공간에서는 꺼진다(켜는 것은 못 함)
    grants = {g: bool(s.get(k)) and ws_cfg.get(k) is not False for g, k in GRANT_KEYS.items()}
    return {"agent": agent, "model": model, "sources": {"agent": a_src, "model": m_src}, "limits": limits,
            "models": {n: get(n).models() for n in AGENTS}, "allowWeb": grants["web"], "grants": grants}


WEB_TOOLS = ("WebFetch", "WebSearch")  # 세션 단위 웹 검색 허용 때만 열리는 도구(curl·wget·powershell 은 여전히 막는다)
GRANT_KEYS = {"web": "sessionAllowWeb", "git": "sessionAllowGit", "push": "sessionAllowPush", "root": "sessionRepoRoot",
              "sources": "sessionAllowSources", "tools": "sessionAllowTools"}  # sources·tools = 작업 공간별 등록(session_grants.py)이 있어야 한다 - engine-request #33
SESSION_GRANTS = ("git", "push", "root", "sources", "tools")  # 세션 시작 때 고르는 권한(web 은 allowWeb 로 따로 간다) - 서버·허브·세션이 이 목록 하나를 쓴다
GRANT_LABEL = {"git": "git 기록", "push": "push", "root": "저장소 루트 접근", "sources": "추가 읽기 폴더", "tools": "도구 실행"}
GRANT_SWITCHES = tuple(GRANT_KEYS.values())  # 전역 스위치 키(사용자 설정) - 바꾸면 접근 로그에 남는다
# 접속 프로필(사용자 결정 2026-12-11) - 세션 시작 때 하나만 고른다. 덱 수정은 모든 프로필의 기본이고, 폴더 범위가 넓어질수록 웹 검색 · git · 등록 도구가 함께 열린다.
#   workspace = 작업 공간 폴더만(지금까지의 기본) / project = 저장소 전체 읽기·쓰기 + 웹 검색 + 커밋·push + 등록 도구·폴더 /
#   all = project + PC 전체 읽기(쓰기는 저장소 안만 · 비밀이 든 자리는 읽기도 막는다) - 터미널에서 직접 연 수동 세션에 해당.
# project · all 은 관리자(허브 관리자 · 이 PC 직접 접속)만 고른다(server._can_allow_web). 실행할 수 있는 명령은 프로필과 무관하게 정해진 것뿐이다(nexa.py · 허용된 git · 등록 도구).
PROFILES = ("workspace", "project", "all")
PROFILE_INFO = {"workspace": {"label": "작업 공간", "desc": "작업 공간 폴더만 · 덱 수정"},
                "project": {"label": "프로젝트", "desc": "저장소 전체 · 웹 검색 · 커밋·push · 등록 도구"},
                "all": {"label": "전체", "desc": "PC 전체 읽기(쓰기는 저장소 안) · 웹 검색 · 커밋·push · 등록 도구"}}
PROFILE_GRANTS = {"workspace": (), "project": ("git", "push", "root", "sources", "tools"), "all": ("git", "push", "root", "sources", "tools")}


def profile_max(ws_cfg=None):
    """고를 수 있는 가장 넓은 프로필 - 전역 설정 sessionProfileMax(없으면 all) · 작업 공간 설정이 더 좁으면 그것."""
    out = "all"
    for cfg in (load_settings(), ws_cfg or {}):
        v = str(cfg.get("sessionProfileMax") or "").lower()
        if v in PROFILES and PROFILES.index(v) < PROFILES.index(out):
            out = v
    return out


def profile_plan(profile, is_repo, has_sources, has_tools, ws_cfg=None):
    """프로필 → (웹 검색, grants 목록, PC 전체 읽기). 쓸 수 없는 것은 조용히 뺀다(git 저장소가 아니면 git·push·root · 등록이 없으면 sources·tools).
    작업 공간 설정이 그 권한의 스위치를 false 로 두었으면 그것도 뺀다(작업 공간에서 끄는 길은 전과 같다)."""
    ws_cfg = ws_cfg or {}
    off = {g for g, k in GRANT_KEYS.items() if ws_cfg.get(k) is False}
    want = [g for g in PROFILE_GRANTS[profile] if g not in off]
    if not is_repo:
        want = [g for g in want if g not in ("git", "push", "root")]
    if not has_sources:
        want = [g for g in want if g != "sources"]
    if not has_tools:
        want = [g for g in want if g != "tools"]
    return profile != "workspace" and "web" not in off, want, profile == "all"


# PC 전체 읽기(프로필 all)에서도 읽지 못하게 막는 자리 - 자격 증명 · 키 · 브라우저 프로필 · 이 엔진의 사용자 설정(허브 키)
PC_SECRET_HOME = (".ssh", ".aws", ".azure", ".gnupg", ".kube", ".docker", ".claude", ".codex", ".config/gh", ".git-credentials", ".netrc", ".npmrc", ".pypirc",
                  "AppData/Roaming/nexa-slide", "AppData/Local/Google/Chrome/User Data", "AppData/Local/Microsoft/Edge/User Data", "AppData/Roaming/Mozilla",
                  "AppData/Local/Microsoft/Credentials", "AppData/Roaming/Microsoft/Credentials", "AppData/Roaming/Microsoft/Protect")
PC_SECRET_ANY = (".env", ".env.*", "*.pem", "*.key", "*.pfx", "*.p12", "*.kdbx", "id_rsa*", "id_ed25519*", "credentials.json", ".credentials.json")


def pc_grants(perms, home=None):
    """PC 전체 읽기 - 작업 폴더 밖 읽기 막음을 풀고 어느 경로든 Read 를 연다(제자리). Edit·Write 는 열지 않는다(쓰기는 root grant 의 저장소 안만).
    비밀이 든 자리는 Read 도 deny 로 막는다(deny 가 먼저 평가된다)."""
    perms.pop("blockReadsOutsideWorkingDirectories", None)
    perms["allow"] += [x for x in ("Read(//**)",) if x not in perms["allow"]]
    h = claude_path(home or Path.home())
    deny = [r for x in PC_SECRET_HOME for r in (f"Read({h}/{x})", f"Read({h}/{x}/**)")]  # 파일이든 폴더든 막는다
    deny += [f"Read(//**/{x})" for x in PC_SECRET_ANY]
    perms["deny"] += [x for x in deny if x not in perms["deny"]]
    return perms
# git 기록 허용 - 로컬 기록만(조회는 원래 허용). push 허용은 외부 전송이라 따로
GIT_ALLOW = ["Bash(git status*)", "Bash(git diff*)", "Bash(git log*)", "Bash(git show*)", "Bash(git rev-parse *)", "Bash(git add *)", "Bash(git commit *)",
             "Bash(git switch *)", "Bash(git checkout *)", "Bash(git merge *)", "Bash(git branch*)", "Bash(git stash*)", "Bash(git tag*)"]
PUSH_ALLOW = ["Bash(git push*)", "Bash(git pull*)", "Bash(git fetch*)"]
# git 을 열어도 막는 것 - 이력 재작성·강제 push·원격/설정 변경·다른 경로 지정·작업 내용 버리기
GIT_DENY = ["Bash(git push --force*)", "Bash(git push -f*)", "Bash(git push * --force*)", "Bash(git push * -f*)", "Bash(git push --mirror*)", "Bash(git push * --mirror*)",
            "Bash(git push --delete*)", "Bash(git push * --delete*)", "Bash(git push * :*)", "Bash(git reset --hard*)", "Bash(git clean*)", "Bash(git config*)",
            "Bash(git remote*)", "Bash(git filter-*)", "Bash(git rebase*)", "Bash(git -C *)", "Bash(git worktree*)", "Bash(git submodule*)", "Bash(git update-ref*)",
            "Bash(git reflog*)", "Bash(git gc*)", "Bash(git restore*)", "Bash(git checkout -- *)", "Bash(git checkout .*)", "Bash(git stash drop*)", "Bash(git stash clear*)",
            "Bash(git branch -D*)", "Bash(git branch * -D*)", "Bash(git tag -d*)", "Bash(git tag * -d*)"]


def claude_path(p):
    """권한 규칙의 절대 경로 표기 - `//d/Projects/x`(드라이브 문자 소문자, POSIX 구분자)."""
    s = Path(p).resolve().as_posix()
    if len(s) > 1 and s[1] == ":":
        s = "/" + s[0].lower() + s[2:]
    return "/" + s


def git_grants(perms, grants, repo_root=None):
    """git·push·저장소 루트 허용을 권한에 더한다(제자리). repo_root 는 작업 공간을 품은 저장소 루트(작업 공간 자신이면 None)."""
    if "git" in grants or "push" in grants:
        perms["allow"] += [x for x in GIT_ALLOW + (PUSH_ALLOW if "push" in grants else []) if x not in perms["allow"]]
        perms["deny"] += [x for x in GIT_DENY if x not in perms["deny"]]
    if "root" in grants and repo_root:
        r = claude_path(repo_root)
        perms["allow"] += [f"Read({r}/**)", f"Edit({r}/**)", f"Write({r}/**)"]
        perms["deny"] += [f"Edit({r}/.git/**)", f"Write({r}/.git/**)"]  # 저장소 내부 파일은 git 명령으로만
    return perms


def source_grants(perms, sources):
    """추가 읽기 폴더 - 읽기만 연다(제자리). --add-dir 는 편집 범위까지 넓히므로 그 폴더의 Edit·Write 를 deny 로 막는다(deny 가 먼저 평가된다)."""
    for p in sources or []:
        r = claude_path(p)
        perms["allow"] += [x for x in (f"Read({r}/**)",) if x not in perms["allow"]]
        perms["deny"] += [x for x in (f"Edit({r}/**)", f"Write({r}/**)") if x not in perms["deny"]]
    return perms


def web_settings(allow_web=False):
    """웹 세션(claude -p --settings)에 넘길 설정 - 권한 템플릿의 workspace + web 을 합친 것(hooks 없음).
    allow_web 면 WebFetch·WebSearch 만 deny 에서 빼고 allow 에 넣는다(관리자가 전역을 켜고 세션 시작 때 고른 경우)."""
    tpl = json.loads((STUDIO / "agents" / "permissions.json").read_text(encoding="utf-8"))
    ws, web = tpl["workspace"]["permissions"], tpl["web"]["permissions"]
    perms = {"allow": list(ws.get("allow", [])), "deny": list(ws.get("deny", [])) + [x for x in web.get("deny", []) if x not in ws.get("deny", [])]}
    if allow_web:
        perms["deny"] = [x for x in perms["deny"] if x not in WEB_TOOLS]
        perms["allow"] += [x for x in WEB_TOOLS if x not in perms["allow"]]
    for k, v in web.items():
        if k not in ("allow", "deny"):
            perms[k] = v
    return {"permissions": perms}
