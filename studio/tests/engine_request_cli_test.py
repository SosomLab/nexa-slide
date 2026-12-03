# -*- coding: utf-8 -*-
"""엔진 요청 CLI(studio/engine_request.py) - 0.22.24 (엔진 요청 #5).
--body-file(파일·표준 입력)로 여러 줄·< > | & 가 든 본문이 그대로 저장되는가, 래퍼에 잘린 값("|| goto :error")은 거부하는가,
status applied --applied-commit 이 appliedCommit 에 들어가는가, --reply-file. 격리된 사용자 설정 폴더에서 python.exe 를 직접 부른다(pyenv 래퍼를 거치지 않음)."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import testlock  # noqa: F401 - 이 PC 에서 시험은 한 번에 하나(고정 포트·임시 폴더를 같이 쓴다, testlock.py)

for _s in (sys.stdout, sys.stderr):
    _s.reconfigure(encoding="utf-8", errors="replace")
STUDIO = Path(__file__).resolve().parents[1]
WORK = Path(os.environ.get("NEXA_TEST_DIR") or Path(tempfile.gettempdir()) / "nexa-slide-tests")
USER = WORK / "engine-request-cli" / "user"
shutil.rmtree(USER.parent, ignore_errors=True)
USER.mkdir(parents=True)
ENV = {**os.environ, "NEXA_SLIDE_USER_DIR": str(USER), "PYTHONIOENCODING": "utf-8"}
for k in ("NEXA_SLIDE_WORKSPACE", "NEXA_SLIDE_SESSION", "NEXA_SLIDE_USER"):
    ENV.pop(k, None)
FAILS = []


def check(name, cond, extra=""):
    print(("OK  " if cond else "FAIL"), name, "" if cond else extra)
    if not cond:
        FAILS.append(name)


def cli(*args, inp=None):
    return subprocess.run([sys.executable, str(STUDIO / "engine_request.py"), *args], env=ENV, capture_output=True, text=True, encoding="utf-8", errors="replace", input=inp)


def show(rid):
    r = cli("show", str(rid))
    return json.loads(r.stdout) if r.returncode == 0 else {}


BODY = "첫 줄\n둘째 줄: a < b > c | d & e\n\n셋째 줄 `--allow <덱>[:<장>]`\n"
f = USER / "body.md"
f.write_text(BODY, encoding="utf-8")
r = cli("add", "--title", "본문 파일", "--body-file", str(f), "--kind", "cli")
check("add --body-file → open", r.returncode == 0 and "#1 (open)" in r.stdout, r.stdout + r.stderr)
check("여러 줄·< > | & 본문이 그대로 저장", show(1).get("body") == BODY, repr(show(1).get("body"))[:200])

r = cli("add", "--title", "표준 입력", "--body-file", "-", "--kind", "cli", inp=BODY)
check("add --body-file - (stdin)", r.returncode == 0 and show(2).get("body") == BODY, r.stderr[-200:])

r = cli("add", "--title", "잘린 본문", "--body", "설계 메모: docs/dev/x.md ||  goto :error", "--kind", "cli")
check("래퍼에 잘린 --body 는 거부(종료 1·안내)", r.returncode != 0 and "goto :error" in (r.stderr + r.stdout) and "--body-file" in (r.stderr + r.stdout), r.stdout + r.stderr)
check("거부된 요청은 저장되지 않음", not show(3))

for st in ("working", "done"):
    cli("status", "1", st, "--by", "t", *(("--commit", "abc1234") if st == "done" else ()))
r = cli("status", "1", "applied", "--applied-commit", "def5678", "--by", "admin")
x = show(1)
check("status applied --applied-commit → appliedCommit", r.returncode == 0 and x.get("appliedCommit") == "def5678" and x.get("commit") == "abc1234", json.dumps(x, ensure_ascii=False)[:300])
cli("status", "2", "working", "--by", "t")
rf = USER / "reply.md"
rf.write_text("답 1줄\n답 2줄 <x>\n", encoding="utf-8")
r = cli("status", "2", "done", "--by", "t", "--commit", "aaa", "--reply-file", str(rf))
check("status --reply-file", r.returncode == 0 and show(2).get("reply") == "답 1줄\n답 2줄 <x>\n", r.stderr[-200:])
r = cli("status", "2", "applied", "--commit", "bbb", "--by", "admin")
check("applied 의 옛 --commit 도 appliedCommit 으로(처리 커밋 보존)", show(2).get("appliedCommit") == "bbb" and show(2).get("commit") == "aaa")
r = cli("status", "2", "open", "--reply", "x || goto :error", "--by", "t")
check("잘린 --reply 도 거부", r.returncode != 0)

# ---- 적용됨은 처리 커밋이 엔진에 병합된 뒤에만(엔진 요청 #23 - 병합 전에 적용됨으로 바뀌어 작업 공간이 없는 명령을 쓰려 했다)
os.environ["NEXA_SLIDE_USER_DIR"] = str(USER)
sys.path.insert(0, str(STUDIO))
import engine_requests as er  # noqa: E402
REPO = USER.parent / "repo"


def rm_repo():
    """git 개체 파일은 읽기 전용이라 Windows 에서 rmtree 가 못 지운다 - 쓰기 가능으로 바꿔 지운다(앞선 실행이 남긴 것도)."""
    if REPO.exists():
        shutil.rmtree(REPO, onerror=lambda fn, p, _e: (os.chmod(p, 0o700), fn(p)))


rm_repo()
REPO.mkdir()


def git(*args):
    r = subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "commit.gpgsign=false", *args], cwd=str(REPO), capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.stdout.strip()


git("init", "-q", "-b", "main")
(REPO / "a.txt").write_text("a", encoding="utf-8")
git("add", "a.txt"); git("commit", "-q", "-m", "a")
base = git("rev-parse", "--short", "HEAD")
git("checkout", "-q", "-b", "dev")
(REPO / "b.txt").write_text("b", encoding="utf-8")
git("add", "b.txt"); git("commit", "-q", "-m", "b")
dev = git("rev-parse", "--short", "HEAD")
git("checkout", "-q", "main")
er.ENGINE = REPO
check("unmerged: 병합 안 된 커밋 참 · 들어 있는 커밋 거짓 · 모르는 커밋·빈 값 거짓(막지 않음)", bool(base and dev) and er.unmerged(dev) is True and er.unmerged(base) is False
      and er.unmerged("abc1234") is False and er.unmerged(None) is False and er.unmerged("--help") is False, (base, dev))
rid = er.add("병합 전 적용됨", kind="cli")["id"]
er.update(rid, status="working", by="t")
er.update(rid, status="done", by="t", commit=dev, branch="dev")
try:
    er.update(rid, status="applied", by="admin", appliedCommit=base)
    err = ""
except ValueError as e:
    err = str(e)
check("병합 전 applied → 거절(커밋·브랜치·배포 안내) · 상태 done 그대로", dev in err and "dev" in err and "배포" in err and show(rid).get("status") == "done" and not show(rid).get("appliedAt"), (err, show(rid).get("status")))
git("merge", "-q", "--no-ff", "-m", "merge dev", "dev")
x = er.update(rid, status="applied", by="admin", appliedCommit=git("rev-parse", "--short", "HEAD"))
check("병합 뒤 applied → 통과", x.get("status") == "applied" and show(rid).get("appliedAt"), x)
rm_repo()

# ---- 처리 커밋의 내용이 이미 main 에 있으면(cherry-pick 등 다른 경로) 들어간 것으로 · 완료 요청은 저절로 적용됨(04a9864 - 엔진 카드 "배포 불필요")
REPO.mkdir()
git("init", "-q", "-b", "main")
(REPO / "a.txt").write_text("a", encoding="utf-8"); git("add", "a.txt"); git("commit", "-q", "-m", "a")
(REPO / "studio").mkdir(); (REPO / "studio" / "x.py").write_text("x = 1\n", encoding="utf-8"); git("add", "studio/x.py"); git("commit", "-q", "-m", "py")
base2 = git("rev-parse", "--short", "HEAD")
git("checkout", "-q", "-b", "engine-dev")
(REPO / "c.txt").write_text("c", encoding="utf-8"); git("add", "c.txt"); git("commit", "-q", "-m", "c")
picked = git("rev-parse", "--short", "HEAD")
(REPO / "d.txt").write_text("d", encoding="utf-8"); git("add", "d.txt"); git("commit", "-q", "-m", "d")
real = git("rev-parse", "--short", "HEAD")
git("checkout", "-q", "main"); (REPO / "m.txt").write_text("m", encoding="utf-8"); git("add", "m.txt"); git("commit", "-q", "-m", "m")  # main 이 앞서 나가 있어야 cherry-pick 이 다른 커밋이 된다(부모가 같으면 같은 커밋이 되어 그냥 조상이 된다)
git("cherry-pick", picked)
git("checkout", "-q", "-b", "side", base2); git("merge", "-q", "--no-ff", "-m", "merge main into side", "main")
mrg = git("rev-parse", "--short", "HEAD")
git("checkout", "-q", "main")
er.ENGINE = REPO
lp = (er.landed(base2), er.landed(picked), er.landed(real), er.landed("abc1234"), er.landed(None), er.landed("--help"), er.landed(mrg))
check("landed: 조상 True · cherry-pick 된 커밋 True · 안 들어간 커밋 False · 모르는 해시 · None · '--help' 는 None", lp[:6] == (True, True, False, None, None, None), (lp, base2, picked, real))
print("     참고 - main 을 받아 넣은 병합 커밋의 landed:", lp[6], "(처리 커밋이 이런 병합 커밋이면 unmerged 가 막는다 - 처리 커밋은 보통 병합이 아니다)")
check("unmerged = landed False 만(cherry-pick 된 커밋은 막지 않음 · 안 들어간 커밋은 막음 · 모름은 막지 않음)", er.unmerged(picked) is False and er.unmerged(real) is True and er.unmerged("abc1234") is False and er.unmerged(None) is False)
# settle - 원 요청 재개를 세고, 큐는 이 시험의 격리 폴더
calls = []
_ro = er.resume_origin
er.resume_origin = lambda item, status: calls.append((item["id"], status)) or True
ids = {}
for name, cm, st_ in (("들어간 완료", picked, "done"), ("안 들어간 완료", real, "done"), ("처리 중", picked, "working"), ("대기", None, "open")):
    rid_ = er.add(name, kind="cli")["id"]; ids[name] = rid_
    if st_ in ("working", "done"):
        er.update(rid_, status="working", by="t")
    if st_ == "done":
        er.update(rid_, status="done", by="t", commit=cm, branch="engine-dev")
calls.clear()
old = er._LOADED - 3600
os.utime(REPO / "studio" / "x.py", (old, old))
er._SETTLED[0] = 0
got = er.settle()
head2 = git("rev-parse", "--short", "HEAD")
a_ = show(ids["들어간 완료"]); hist = a_.get("history") or []
check("settle: 내용이 들어간 완료 요청만 적용됨(by auto · appliedCommit = HEAD) · 안 들어간 완료 · 처리 중 · 대기는 그대로",
      got == [ids["들어간 완료"]] and a_.get("status") == "applied" and a_.get("appliedCommit") == head2 and any((h.get("by") == "auto") for h in hist if isinstance(h, dict))
      and show(ids["안 들어간 완료"]).get("status") == "done" and show(ids["처리 중"]).get("status") == "working" and show(ids["대기"]).get("status") == "open",
      json.dumps({"got": got, "a": {k: a_.get(k) for k in ("status", "appliedCommit")}, "hist": hist[-2:] if hist else None}, ensure_ascii=False)[:400])
check("settle: 원 요청 재개(resume_origin)는 적용된 그 요청에 한 번만", calls == [(ids["들어간 완료"], "applied")], calls)
check("settle: 10초 안에 다시 부르면 빈 목록", er.settle() == [])
rid_ = er.add("코드가 바뀐 뒤", kind="cli")["id"]; er.update(rid_, status="working", by="t"); er.update(rid_, status="done", by="t", commit=picked, branch="engine-dev")
new = er._LOADED + 3600
os.utime(REPO / "studio" / "x.py", (new, new))
er._SETTLED[0] = 0
check("settle: 프로세스가 읽은 뒤 studio/*.py 가 바뀌었으면(재시작 전) 아무것도 안 함", er.settle() == [] and show(rid_).get("status") == "done")
er.resume_origin = _ro
# git_info().landed · plan().noop - 임시 저장소의 engine-dev worktree
os.environ.setdefault("NEXA_SLIDE_WORKSPACE", str(STUDIO.parent / "example"))  # wsession 을 불러오려면 작업 공간이 있어야 한다(읽기만)
import wsession  # noqa: E402
import engine_deploy as ed  # noqa: E402


def wt_for(branch):
    wt = REPO / ".claude" / "worktrees" / "engine-dev"
    if wt.exists():
        git("worktree", "remove", "--force", str(wt))
    git("branch", "-f", "engine-dev", branch)
    git("worktree", "add", "-q", str(wt), "engine-dev")
    prof = wsession.EngineProfile(); prof.engine = REPO; prof.cwd = wt
    ed.ENGINE = REPO; ed.WORKTREE = wt
    gi = prof.git_info(); pl = ed.plan(fetch=False)
    return gi, pl


git("branch", "-q", "only-picked", picked)       # main 에 cherry-pick 된 커밋 하나뿐인 브랜치
git("branch", "-q", "with-real", real)           # 진짜 변경(d.txt)이 있는 브랜치
git("checkout", "-q", "-b", "picked-then-main", picked); git("merge", "-q", "--no-ff", "-m", "merge main", "main"); git("checkout", "-q", "main")  # cherry-pick 된 커밋 + main 받기
res = {k: wt_for(b) for k, b in (("picked", "only-picked"), ("real", "with-real"), ("pmain", "picked-then-main"), ("side", "side"))}
brief = {k: {"ahead": gi.get("ahead"), "landed": gi.get("landed"), "noop": pl.get("noop"), "files": pl.get("files"), "blk": [b for b in pl.get("blockers") or [] if "배포할 변경이 없다" in b][:1]} for k, (gi, pl) in res.items()}
check("git_info.landed · plan.noop - 진짜 변경이 있는 브랜치는 False · False", brief["real"]["landed"] is False and brief["real"]["noop"] is False, brief)
check("git_info.landed · plan.noop - main 만 받아 넣은 브랜치(+1 병합 커밋 · 파일 0) · cherry-pick 된 커밋 뒤 main 을 받은 브랜치 → True · True · blockers '배포할 변경이 없다'",
      all(brief[k]["landed"] is True and brief[k]["noop"] is True and brief[k]["blk"] for k in ("side", "pmain")), brief)
print("     참고 - cherry-pick 된 커밋만 있고 main 을 받지 않은 브랜치:", brief["picked"])
git("worktree", "remove", "--force", str(REPO / ".claude" / "worktrees" / "engine-dev"))
rm_repo()

# ---- 허브가 뜰 때 settle 한 번(bundle17 · server.py main) - 이 엔진(studio/..)의 HEAD 에 이미 들어 있는 처리 커밋의 완료 요청은 카드를 열지 않아도 적용됨
#   격리 사용자 폴더(큐) · 작업 공간 없이 server.py 를 허브로 띄우고(포트 5691) 큐 파일만 본다. 모르는 커밋의 완료 요청은 그대로
import time  # noqa: E402
import urllib.request  # noqa: E402
HUSER = WORK / "engine-request-cli" / "hub-user"
shutil.rmtree(HUSER, ignore_errors=True); HUSER.mkdir(parents=True)
(HUSER / "settings.json").write_text(json.dumps({"hubPort": 5691}), encoding="utf-8")  # 허브 기본 포트(5599)에 운영 허브가 떠 있으면 '이미 실행 중' 으로 물러나므로 격리 포트를 허브 포트로
HENV = {**ENV, "NEXA_SLIDE_USER_DIR": str(HUSER)}
eng = STUDIO.parent
anc = subprocess.run(["git", "rev-parse", "--short", "HEAD~1"], cwd=str(eng), capture_output=True, text=True).stdout.strip()
def hcli(*a):
    return subprocess.run([sys.executable, str(STUDIO / "engine_request.py"), *a], env=HENV, capture_output=True, text=True, encoding="utf-8", errors="replace")
hcli("add", "--title", "들어간 완료", "--kind", "cli"); hcli("add", "--title", "모르는 커밋 완료", "--kind", "cli")
for i, cm in ((1, anc), (2, "abc1234")):
    hcli("status", str(i), "working", "--by", "t"); hcli("status", str(i), "done", "--by", "t", "--commit", cm)
hq = HUSER / "hub" / "engine" / "requests.json"
def hst():
    try:
        return {x["id"]: x for x in json.loads(hq.read_text(encoding="utf-8"))["items"]}
    except (OSError, ValueError, KeyError):
        return {}
pre = {k: v.get("status") for k, v in hst().items()}
srv = subprocess.Popen([sys.executable, str(STUDIO / "server.py"), "--port", "5691"], env=HENV, cwd=str(HUSER), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
up = False
try:
    for _ in range(60):
        try:
            urllib.request.urlopen("http://127.0.0.1:5691/", timeout=2).read(); up = True; break
        except Exception:  # noqa: BLE001
            time.sleep(0.5)
    for _ in range(40):
        if hst().get(1, {}).get("status") == "applied":
            break
        time.sleep(0.5)
finally:
    srv.terminate()
    try:
        out_ = srv.communicate(timeout=10)[0] or ""
    except subprocess.TimeoutExpired:
        srv.kill(); out_ = srv.communicate()[0] or ""
q_ = hst(); h1 = q_.get(1, {})
head_ = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=str(eng), capture_output=True, text=True).stdout.strip()
check("허브 시작 settle: 큐에 완료 2건(HEAD~1 · 모르는 커밋)으로 시작", bool(anc) and pre == {1: "done", 2: "done"}, (anc, pre))
check("허브 시작 settle: 허브로 뜸(시작 페이지 안내) · 들어간 완료 → 적용됨(by auto · appliedCommit = 엔진 HEAD) · 모르는 커밋 완료는 그대로 · 로그 '엔진 요청 자동 적용됨: #1'(실패 줄 없음)",
      up and "시작 페이지" in out_ and h1.get("status") == "applied" and h1.get("appliedCommit") == head_ and any(isinstance(h, dict) and h.get("by") == "auto" for h in h1.get("history") or [])
      and q_.get(2, {}).get("status") == "done" and "엔진 요청 자동 적용됨: #1" in out_ and "#2" not in out_ and "자동 적용 확인 실패" not in out_, json.dumps({"up": up, "out": out_[-300:], "1": {k: h1.get(k) for k in ("status", "appliedCommit")}, "head": head_, "2": q_.get(2, {}).get("status")}, ensure_ascii=False))
shutil.rmtree(HUSER, ignore_errors=True)

# ---- 승인 대기(triage)를 수동 세션으로(a94a063 · 사용자 지시 2026-12-03) - 감시 --stream 의 triage 이벤트 · approve · reject · 작업 공간 세션 거부(따로 격리한 큐)
import time  # noqa: E402
TUSER = WORK / "engine-request-cli" / "triage"
shutil.rmtree(TUSER, ignore_errors=True)
TUSER.mkdir(parents=True)
TENV = {**ENV, "NEXA_SLIDE_USER_DIR": str(TUSER)}
TWS = TUSER / "ws"
TWS.mkdir()
TWENV = {**TENV, "NEXA_SLIDE_WORKSPACE": str(TWS)}  # 작업 공간 세션(웹 세션)과 같은 환경 - 세션 요청은 triage 로 들어간다


def tcli(*a, env=TENV):
    return subprocess.run([sys.executable, str(STUDIO / "engine_request.py"), *a], env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")


def tshow(i):
    r = tcli("show", str(i))
    return json.loads(r.stdout) if r.returncode == 0 else {}


def twatch(ttl, *extra, during=None):
    pr = subprocess.Popen([sys.executable, str(STUDIO / "watch_engine_requests.py"), "--stream", "--ttl", str(ttl), "--label", "cli-test", *extra], env=TENV,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace")
    if during:
        time.sleep(3)
        during()
    out_, _ = pr.communicate(timeout=ttl + 30)
    ev_ = []
    for ln in out_.splitlines():
        try:
            ev_.append(json.loads(ln))
        except ValueError:
            pass
    return ev_


tcli("add", "--title", "세션 요청 하나", "--body", "b1", "--request", "r1", env=TWENV)
tcli("add", "--title", "세션 요청 둘", "--body", "b2", "--request", "r2", env=TWENV)
tcli("add", "--title", "보통 요청", "--body", "b3", "--kind", "cli")
check("수동 세션 승인 대기 - 준비: 작업 공간 세션 요청 2 → triage · cli 1 → open", [tshow(i).get("status") for i in (1, 2, 3)] == ["triage", "triage", "open"], [tshow(i).get("status") for i in (1, 2, 3)])
ev = twatch(4)
check("감시 --stream → triage 이벤트 #1 · #2(item 필드 · hint) · request 이벤트는 open #3 만",
      sorted(e["item"]["id"] for e in ev if e.get("event") == "triage") == [1, 2] and all("hint" in e and "attachments" in e["item"] for e in ev if e.get("event") == "triage")
      and [e["item"]["id"] for e in ev if e.get("event") == "request"] == [3], [e.get("event") for e in ev])
check("감시 --no-triage → triage 이벤트 없음", not [e for e in twatch(4, "--no-triage") if e.get("event") == "triage"])
ev = twatch(9, during=lambda: tcli("add", "--title", "세션 요청 둘", "--body", "덧붙임", "--request", "r2", env=TWENV))
check("감시 중 승인 대기 요청이 고쳐지면(덧붙임) 다시 알림 · 감시를 다시 띄우면 처음 한 번 다시 알림",
      len([e for e in ev if e.get("event") == "triage" and e["item"]["id"] == 2]) == 2, [(e.get("event"), (e.get("item") or {}).get("id")) for e in ev])
o1 = subprocess.run([sys.executable, str(STUDIO / "watch_engine_requests.py")], env=TENV, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
check("1회 모드(Codex 반복용) → triage 이벤트 없음(전과 같음)", '"event": "triage"' not in o1.stdout, o1.stdout[-200:])
r = tcli("approve", "1", "--by", "사용자")
check("approve → open · 기록 by '사용자 (수동 세션 승인)'", r.returncode == 0 and tshow(1).get("status") == "open" and any("수동 세션 승인" in str(h.get("by")) for h in tshow(1).get("history") or []), r.stdout + r.stderr)
r = tcli("approve", "1")
check("승인 대기가 아닌 요청 approve → 거부(이미 다른 곳에서 정해짐)", r.returncode != 0 and "승인 대기가 아니다" in r.stderr, r.stderr)
r = tcli("reject", "2")
check("reject 이유 없이 → 거부", r.returncode != 0 and "--reply" in r.stderr, r.stderr)
r = tcli("reject", "2", "--reply", "범위 밖", "--by", "사용자")
check("reject --reply → rejected · reply · '수동 세션 거절'", r.returncode == 0 and tshow(2).get("status") == "rejected" and tshow(2).get("reply") == "범위 밖", r.stdout + r.stderr)
tcli("add", "--title", "세션 요청 넷", "--body", "b4", "--request", "r4", env=TWENV)
ra, rr, rs = tcli("approve", "4", env=TWENV), tcli("reject", "4", "--reply", "x", env=TWENV), tcli("status", "4", "open", "--by", "ws", env=TWENV)
check("작업 공간 세션 환경 - approve · reject · 승인 대기 요청의 status 변경 모두 거부 · 그대로 triage", ra.returncode != 0 and rr.returncode != 0 and rs.returncode != 0 and tshow(4).get("status") == "triage", [ra.stderr[-80:], rs.stderr[-80:]])
r = tcli("status", "3", "working", "--by", "ws", env=TWENV)
check("작업 공간 세션 환경 - 승인 대기가 아닌 요청의 status 는 전과 같이 됨", r.returncode == 0 and tshow(3).get("status") == "working", r.stderr[-200:])
sys.path.insert(0, str(STUDIO))
import init_workspace  # noqa: E402
(TWS / "nexa.py").write_text(init_workspace.LAUNCHER.format(ws=TWS.as_posix()), encoding="utf-8")
LEN = {**TENV, "NEXA_SLIDE_HOME": str(STUDIO.parent)}
la = subprocess.run([sys.executable, str(TWS / "nexa.py"), "engine_request", "approve", "4"], env=LEN, capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=str(TWS))
check("작업 공간 실행기(nexa.py engine_request approve) → 거부(실행기가 NEXA_SLIDE_WORKSPACE 를 붙임) · 그대로 triage", la.returncode != 0 and tshow(4).get("status") == "triage", la.stdout[-150:] + la.stderr[-150:])
shutil.rmtree(TUSER, ignore_errors=True)

print("\n실패:", ", ".join(FAILS) if FAILS else "없음")
sys.exit(1 if FAILS else 0)
