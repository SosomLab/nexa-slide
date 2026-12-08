# -*- coding: utf-8 -*-
"""요청 상태·답 쓰기 도구(studio/request_status.py · ded1469 · DR-P25) 시험 - AI 세션이 덱 폴더 JSON 을 직접 고치지 않게.

파일 길(서버 없음 · 원자적 쓰기) 12가지 → 서버 길(격리 5756 · POST /api/requests/<덱> update) → 권한 템플릿(작업 공간 settings deny ./decks/*.json ·
덱 폴더 이름을 바꾼 작업 공간은 그 폴더 · 웹 세션 settings deny) → 세션 지침(turn_prompt · CLAUDE.md/AGENTS.md 템플릿 · 명령 · 스킬 · 세션 도구 목록)."""
import json
import os
import subprocess
import sys
from pathlib import Path

import testlock  # noqa: F401 - 이 PC 에서 시험은 한 번에 하나
for _s in (sys.stdout, sys.stderr): _s.reconfigure(encoding="utf-8", errors="replace")
HERE = Path(__file__).resolve().parent
STUDIO = HERE.parent
sys.path.insert(0, str(STUDIO))
import tmpfiles  # noqa: E402
import srvwait  # noqa: E402

PORT = 5756
FAILS = []


def check(name, cond, extra=""):
    print(("OK  " if cond else "FAIL"), name, "" if cond else str(extra)[:600], flush=True)
    if not cond:
        FAILS.append(name)


def items0():
    return [{"id": "r1", "status": "open", "text": "제목 바꿔 줘", "element": "e01"},
            {"id": "r2", "status": "open", "text": "색 바꿔 줘"},
            {"id": "r3", "status": "working", "text": "그대로 둘 것", "reply": "앞 답"}]


def main():
    with tmpfiles.temp_dir("nexa-reqstatus-") as t:
        tmp = Path(t)
        user, proj = tmp / "user", tmp / "projects"
        user.mkdir(); proj.mkdir()
        ws = proj / "reqst" / "slides"
        env = {**os.environ, "NEXA_SLIDE_USER_DIR": str(user), "NEXA_SLIDE_PROJECTS": str(proj), "PYTHONIOENCODING": "utf-8", "NEXA_SLIDE_WORKSPACE": str(ws), "NEXA_SLIDE_NO_OFFICE": "1"}
        r = subprocess.run([sys.executable, str(STUDIO / "init_workspace.py"), str(ws.parent), "--title", "reqst", "--port", str(PORT)], env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if not (ws / "nexa-slide.json").is_file():
            check("작업 공간 만들기", False, r.stdout + r.stderr)
            return 1
        decks = ws / "decks"
        decks.mkdir(exist_ok=True)
        (decks / "d1.json").write_text(json.dumps({"title": "d1", "slides": []}, ensure_ascii=False), encoding="utf-8")
        rq = decks / "d1.requests.json"

        def reset():
            rq.write_text(json.dumps(items0(), ensure_ascii=False, indent=1), encoding="utf-8")

        def rs(*args, stdin=None):
            p = subprocess.run([sys.executable, str(STUDIO / "request_status.py"), *args], env=env, cwd=str(ws), input=stdin, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
            return p.returncode, (p.stdout + p.stderr).strip()

        def cur():
            return {q["id"]: q for q in json.loads(rq.read_text(encoding="utf-8"))}

        check("시작 - 시험 포트 비어 있음(서버 없음 = 파일 길)", not srvwait.port_busy(PORT), f"{PORT} 사용 중")
        # ① working
        reset(); rc, o = rs("d1", "r1", "working"); c = cur()
        check("① working → status working · (파일) · 다른 항목 그대로", rc == 0 and c["r1"]["status"] == "working" and "(파일)" in o and c["r2"] == items0()[1] and c["r3"] == items0()[2], o)
        check("① updated 시각을 적음 · 원래 키(text · element) 그대로", "updated" in c["r1"] and c["r1"]["text"] == "제목 바꿔 줘" and c["r1"]["element"] == "e01", c["r1"])
        # ② done + reply
        rc, o = rs("d1", "r1", "done", "--reply", "제목을 바꿨습니다"); c = cur()
        check("② done --reply → status done · reply · 출력 'working → done · reply n자'", rc == 0 and c["r1"]["status"] == "done" and c["r1"]["reply"] == "제목을 바꿨습니다" and "working → done" in o and "자" in o, o)
        # ③ open + 질문
        rc, o = rs("d1", "r2", "open", "--reply", "어떤 색으로 할까요?"); c = cur()
        check("③ open --reply(질문) → open 그대로 · 답 · 주의 없음(open 이라)", rc == 0 and c["r2"]["status"] == "open" and c["r2"]["reply"] == "어떤 색으로 할까요?" and "주의" not in o, o)
        # ④ 답만
        rc, o = rs("d1", "r3", "--reply", "덧붙인 답"); c = cur()
        check("④ 상태 없이 --reply → 상태는 그대로(working) · 답만 바뀜", rc == 0 and c["r3"]["status"] == "working" and c["r3"]["reply"] == "덧붙인 답", o)
        # ⑤ --reply-file 여러 줄 · < > | &
        reset(); body = "첫 줄 <b> & 'x'\n둘째 줄 a|b > c\n"
        (tmp / "reply.md").write_text(body, encoding="utf-8")
        rc, o = rs("d1", "r1", "done", "--reply-file", str(tmp / "reply.md")); c = cur()
        check("⑤ --reply-file → 여러 줄 · < > | & 글자 그대로", rc == 0 and c["r1"]["reply"] == body, (o, c["r1"].get("reply")))
        # ⑥ --reply-file - (표준 입력)
        rc, o = rs("d1", "r2", "done", "--reply-file", "-", stdin="표준 입력 답\n둘째"); c = cur()
        check("⑥ --reply-file - → 표준 입력의 답", rc == 0 and c["r2"]["reply"] == "표준 입력 답\n둘째", (o, c["r2"].get("reply")))
        # ⑦ 래퍼에 잘린 값 거부
        reset(); before = rq.read_text(encoding="utf-8")
        rc, o = rs("d1", "r1", "done", "--reply", "첫 줄 || goto :error")
        check("⑦ 'goto :error' 꼬리(pyenv-win 래퍼에 잘림) → 오류 · --reply-file 안내 · 파일 그대로", rc != 0 and "--reply-file" in o and rq.read_text(encoding="utf-8") == before, o)
        # ⑧ 상태도 답도 없음
        rc, o = rs("d1", "r1")
        check("⑧ 상태·답 둘 다 없음 → 오류 · 파일 그대로", rc != 0 and "하나는" in o and rq.read_text(encoding="utf-8") == before, o)
        # ⑨ 없는 id
        rc, o = rs("d1", "zz", "done", "--reply", "x")
        check("⑨ 없는 요청 id → 오류 · 최근 id 를 보여 줌 · 파일 그대로", rc != 0 and "zz" in o and "r1" in o and rq.read_text(encoding="utf-8") == before, o)
        # ⑩ 잘못된 덱 이름
        rc, o = rs("../d1", "r1", "working")
        check("⑩ 덱 이름 '../d1' → 오류(올바르지 않다) · 파일 그대로", rc != 0 and "올바르지" in o and rq.read_text(encoding="utf-8") == before, o)
        # ⑪ 요청 파일 없음 · 모르는 상태
        rc, o = rs("nodeck", "r1", "working")
        check("⑪ 요청 파일이 없는 덱 → 오류(요청 파일이 없다)", rc != 0 and "없다" in o, o)
        rc2, o2 = rs("d1", "r1", "rejected")
        check("⑪ 모르는 상태(rejected) → 인자 오류 · 파일 그대로", rc2 != 0 and rq.read_text(encoding="utf-8") == before, o2)
        # ⑫ done 인데 질문 · 빈 답 → 주의
        rc, o = rs("d1", "r1", "done", "--reply", "어느 쪽으로 할까요?")
        check("⑫ done + 질문으로 끝나는 답 → 주의(open 으로 둔다)", rc == 0 and "주의" in o and "open" in o, o)
        rc, o = rs("d1", "r2", "done")
        check("⑫ done + 답 없음 → 주의(reply 가 비었다)", rc == 0 and "주의" in o and "reply" in o, o)
        junk = [p.name for p in decks.iterdir() if p.name not in ("d1.json", "d1.requests.json") and not p.name.startswith(".")]
        check("파일 길 뒤 덱 폴더에 임시 파일이 남지 않음 · 요청 파일은 JSON 배열", not junk and isinstance(json.loads(rq.read_text(encoding="utf-8")), list), junk)

        # 서버 길 - 서버가 떠 있으면 POST update(잠금 안에서 쓴다)
        reset()
        logf = open(tmp / "server.log", "wb")
        srv = subprocess.Popen([sys.executable, str(STUDIO / "server.py"), "--workspace", str(ws), "--port", str(PORT)], env=env, cwd=str(ws), stdout=logf, stderr=subprocess.STDOUT)
        try:
            ok, why = srvwait.wait_up(srv, f"http://127.0.0.1:{PORT}/api/decks")
            check("서버 길 - 격리 서버 뜸", ok, why)
            if ok:
                rc, o = rs("d1", "r1", "working"); c = cur()
                check("서버 길 ① working → (서버) · 파일에 반영", rc == 0 and "(서버)" in o and c["r1"]["status"] == "working", o)
                rc, o = rs("d1", "r1", "done", "--reply", "서버로 끝냄"); c = cur()
                check("서버 길 ② done --reply → (서버) · 파일에 반영 · 다른 항목 그대로", rc == 0 and "(서버)" in o and c["r1"]["status"] == "done" and c["r1"]["reply"] == "서버로 끝냄" and c["r3"]["reply"] == "앞 답", o)
                rc, o = rs("d1", "r2", "--reply", "답만"); c = cur()
                check("서버 길 ③ 답만 → 상태 그대로(open) · 답", rc == 0 and c["r2"]["status"] == "open" and c["r2"]["reply"] == "답만", o)
                # ④ 99cf074 - 요청 목록 GET 을 빠르게 되풀이하는 동안 POST update 50번(바꿔 쓰기 os.replace 와 읽기가 겹침) → 500 0건
                import threading
                import urllib.error
                import urllib.request
                base = f"http://127.0.0.1:{PORT}"
                stop, gets, bad = threading.Event(), [0], []

                def poll():
                    while not stop.is_set() and gets[0] + len(bad) < 3000:  # 쉼 없이(39b663d 촘촘한 판) · 서버가 HTTP/1.0 이라 연결 재사용이 안 돼 연결마다 TIME_WAIT - 3000개에서 멈춰 포트 고갈(WinError 10048)을 막는다
                        try:
                            with urllib.request.urlopen(f"{base}/api/requests/d1", timeout=10) as r:
                                json.loads(r.read().decode("utf-8")); gets[0] += 1
                        except urllib.error.HTTPError as e:
                            bad.append(f"GET {e.code}")
                        except Exception as e:  # noqa: BLE001
                            bad.append(f"GET {type(e).__name__}")
                pollers = [threading.Thread(target=poll, daemon=True) for _ in range(3)]
                for t in pollers:
                    t.start()
                posts = 0
                for k in range(50):
                    body = json.dumps({"action": "update", "id": "r3", "status": "working" if k % 2 else "open", "reply": f"되풀이 {k}"}, ensure_ascii=False).encode("utf-8")
                    req = urllib.request.Request(f"{base}/api/requests/d1", data=body, method="POST", headers={"Content-Type": "application/json", "Origin": base})
                    try:
                        with urllib.request.urlopen(req, timeout=30) as r:
                            r.read(); posts += 1
                    except urllib.error.HTTPError as e:
                        bad.append(f"POST {e.code} {e.read().decode('utf-8', 'replace')[:200]}")
                    except Exception as e:  # noqa: BLE001
                        bad.append(f"POST {type(e).__name__} {e}"[:200])
                stop.set()
                for t in pollers:
                    t.join(15)
                c = cur()
                print(f"     ④ 겹침 표본: GET {gets[0]}번(3스레드 · 쉼 없음) · POST {posts}번")
                check("서버 길 ④ GET 되풀이 중 POST update 50번 → 500 0건 · 오류 0 · 마지막 답 '되풀이 49'(99cf074 · 39b663d - 읽기 재시도 · 요청 파일 읽기/바꿔 쓰기 잠금)",
                      posts == 50 and not bad and gets[0] > 0 and c["r3"]["reply"] == "되풀이 49", {"posts": posts, "gets": gets[0], "bad": bad[:5], "reply": c["r3"].get("reply"), "log": ("" if not bad else [l for l in (tmp / "server.log").read_text(encoding="utf-8", errors="replace").splitlines() if "Error" in l or "error" in l][-6:])})
        finally:
            srv.terminate()
            try:
                srv.wait(15)
            except subprocess.TimeoutExpired:
                srv.kill(); srv.wait(10)
            logf.close()

        # 권한 템플릿 - 작업 공간 settings(init_workspace 가 만든 것) deny ./decks/*.json
        st = json.loads((ws / ".claude" / "settings.json").read_text(encoding="utf-8")) if (ws / ".claude" / "settings.json").is_file() else {}
        deny = ((st.get("permissions") or {}).get("deny") or [])
        check("작업 공간 settings deny - Edit(./decks/*.json) · Write(./decks/*.json)", "Edit(./decks/*.json)" in deny and "Write(./decks/*.json)" in deny, deny)
        check("작업 공간 settings - 내용 쓰기 허용은 그대로(덱 폴더 JSON 만 막음)", not [x for x in deny if x in ("Edit(./**)", "Write(./**)", "Edit(./decks/**)")], deny)
        # 덱 폴더 이름을 바꾼 작업 공간 → 그 폴더로
        ws2 = proj / "reqst2" / "slides"
        subprocess.run([sys.executable, str(STUDIO / "init_workspace.py"), str(ws2.parent), "--title", "reqst2", "--port", str(PORT)], env={**env, "NEXA_SLIDE_WORKSPACE": str(ws2)}, capture_output=True, text=True, encoding="utf-8", errors="replace")
        cfg = json.loads((ws2 / "nexa-slide.json").read_text(encoding="utf-8")); cfg["decks"] = "my_decks"
        (ws2 / "nexa-slide.json").write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")
        import init_workspace
        (ws2 / ".claude" / "settings.json").write_text("{}", encoding="utf-8")  # 덱 폴더를 정한 뒤 처음 만드는 경우(이름을 나중에 바꾸면 합치기는 더하기만 해 ./decks/ 항목도 남는다 - 더 막을 뿐)
        init_workspace.ensure_claude_settings(ws2)
        deny2 = (json.loads((ws2 / ".claude" / "settings.json").read_text(encoding="utf-8")).get("permissions") or {}).get("deny") or []
        check("덱 폴더 'my_decks' 작업 공간 → deny Edit/Write(./my_decks/*.json) · ./decks/ 는 없음", "Edit(./my_decks/*.json)" in deny2 and "Write(./my_decks/*.json)" in deny2 and not [x for x in deny2 if "(./decks/" in x], deny2)
        check("다시 합쳐도 같은 항목이 겹치지 않음", (init_workspace.ensure_claude_settings(ws2) or True) and len(json.loads((ws2 / ".claude" / "settings.json").read_text(encoding="utf-8"))["permissions"]["deny"]) == len(deny2), deny2)

        # 웹 세션 settings deny(wsession - session_guard_test 와 같은 길)
        probe = tmp / "probe.py"
        probe.write_text("import json, sys\nsys.path.insert(0, sys.argv[1])\nimport wsession as w\np = w.WorkspaceProfile()\nprint(json.dumps(p.settings_json()))\n", encoding="utf-8")
        r = subprocess.run([sys.executable, str(probe), str(STUDIO)], env=env, cwd=str(ws), capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
        try:
            wd = json.loads(r.stdout.strip().splitlines()[-1])["permissions"]["deny"]
        except (ValueError, IndexError, KeyError, TypeError):
            wd = []
        check("웹 세션 settings deny - Edit(./decks/*.json) · Write(./decks/*.json)", "Edit(./decks/*.json)" in wd and "Write(./decks/*.json)" in wd, (wd, r.stderr[-300:]))

    # 세션 지침 - 요청 파일을 Edit 로 고치라는 말이 없고 request_status 를 쓴다
    tp = (STUDIO / "agents" / "turn_prompt.md").read_text(encoding="utf-8")
    check("turn_prompt - request_status working · done · open 을 쓴다", all(f"request_status <deck> <id> {s}" in tp for s in ("working", "done", "open")), "")
    check("turn_prompt - 요청 파일 직접 Edit 지시 없음('(Edit)' · 'status 를 \"working\" 으로 바꾼다')", "(Edit)" not in tp and '"working"` 으로 바꾼다' not in tp, "")
    tools = json.loads((STUDIO / "agents" / "session_tools.json").read_text(encoding="utf-8"))["tools"]
    check("세션 도구 목록에 request_status", "request_status" in tools, tools)
    import init_workspace as iw
    for name, txt in (("CLAUDE_MD", iw.CLAUDE_MD), ("AGENTS_MD", iw.AGENTS_MD), *((f"명령 {k}", v) for k, v in iw.CLAUDE_COMMANDS.items() if "session" in k), *((f"스킬 {k}", v) for k, v in iw.CODEX_SKILLS.items() if "session" in k)):
        check(f"{name} - request_status 를 쓰고 요청 파일 status 를 직접 바꾸라는 말 없음", "request_status" in txt and "requests.json` 의 status" not in txt and "requests.json` 에서 status" not in txt, "")
    print(f"\n{'통과' if not FAILS else '실패 ' + str(len(FAILS))}", flush=True)
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
