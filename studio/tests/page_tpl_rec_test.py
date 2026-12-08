# -*- coding: utf-8 -*-
"""허브의 페이지 템플릿 추천(PG-071 · e7e441d) - page_templates.count_used · hub.page_template_rec · /api/home pageTemplates · 시작 페이지 칩 순서.
    python studio/tests/page_tpl_rec_test.py
- 서버 없이: count_used(페이지 문서만 · 요청 파일·깨진 파일·슬라이드·템플릿 없는 문서 제외 · names) · page_template_rec(작업 공간 합산 · 순서 11종 그대로 · 점수 REC_USED×횟수 ·
  최근 없음 = 0 · 못 읽는 경로) · 슬라이드 template_rec 꼴 그대로 · home.html 인라인 스크립트 문법(node --check).
- 격리 허브(5751 · 운영 허브 5599 는 건드리지 않는다 · NEXA_SLIDE_NO_OFFICE=1): 최근 목록에 report 2 · letter 1 작업 공간 → /api/home rec.used · 순서 그대로 /
  시작 페이지 '페이지' 칩 순서 report · letter · 나머지 · 'N회' · 기본 선택 그대로 · 고른 칩이 계획 요청 본문에 / 최근 목록이 비면 표시 없음(예전 화면)."""
import http.cookiejar
import json
import os
import re
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
from pathlib import Path

import testlock  # noqa: F401 - 이 PC 에서 시험은 한 번에 하나(고정 포트·Chrome)
for _s in (sys.stdout, sys.stderr): _s.reconfigure(encoding="utf-8", errors="replace")
HERE = Path(__file__).resolve().parent
STUDIO = HERE.parent
sys.path.insert(0, str(STUDIO))
import tmpfiles  # noqa: E402
import hub  # noqa: E402
import page_templates  # noqa: E402

WORK = Path(os.environ.get("NEXA_TEST_DIR") or Path(tempfile.gettempdir()) / "nexa-slide-tests")
USER, PROJ, PORT = WORK / "pgrec-user", WORK / "pgrec-projects", 5751
B = f"http://127.0.0.1:{PORT}"
PASS = "pgrec-pass-123"
FAILS = []
BASE_ENV = {k: v for k, v in os.environ.items() if k not in ("NEXA_SLIDE_WORKSPACE", "NEXA_SLIDE_EXPERIMENTAL")}
BASE_ENV.update({"NEXA_SLIDE_USER_DIR": str(USER), "NEXA_SLIDE_PROJECTS": str(PROJ), "PYTHONIOENCODING": "utf-8", "NEXA_SLIDE_NO_OFFICE": "1"})


def check(name, cond, extra=""):
    print(("OK  " if cond else "FAIL"), name, "" if cond else str(extra)[:600])
    if not cond:
        FAILS.append(name)


def ws(root, name, decks_dir, docs):
    p = root / name
    (p / decks_dir).mkdir(parents=True, exist_ok=True)
    (p / "nexa-slide.json").write_text(json.dumps({"title": name, "decks": decks_dir}, ensure_ascii=False), encoding="utf-8")
    for i, d in docs.items():
        (p / decks_dir / f"{i}.json").write_text(d if isinstance(d, str) else json.dumps(d, ensure_ascii=False), encoding="utf-8")
    return p


def offline(root):
    a = ws(root, "wsA", "decks", {"p1": {"kind": "page", "template": "report", "blocks": []}, "p2": {"kind": "page", "template": "report", "blocks": []},
                                  "p3": {"kind": "page", "template": "letter", "blocks": []}, "p4": {"kind": "page", "blocks": []},
                                  "s1": {"slides": [], "template": "report"}, "bad": "{깨짐", "p1.requests": [{"kind": "page", "template": "report"}]})
    b = ws(root, "wsB", "docs", {"q1": {"kind": "page", "template": "report", "blocks": []}, "q2": {"kind": "page", "template": "vocab", "blocks": []}})
    u = page_templates.count_used(a / "decks")
    check("count_used - 페이지 문서만(템플릿 없는 문서 · 슬라이드 · 깨진 파일 · 요청 파일 제외)", u == {"report": 2, "letter": 1}, u)
    u2 = page_templates.count_used(a / "decks", ["p1", "p3", "없음", "s1"])
    check("count_used names - 준 덱만 읽는다(없는 이름·슬라이드는 건너뜀)", u2 == {"report": 1, "letter": 1}, u2)
    check("count_used - 없는 폴더는 {}", page_templates.count_used(root / "없는곳") == {})
    names = [t["name"] for t in page_templates.info()]
    recent = [{"path": str(a), "workspace": True, "pages": ["p1", "p2", "p3", "p4"]}, {"path": str(b), "workspace": True, "pages": ["q1", "q2"]},
              {"path": str(root / "없는곳"), "workspace": False}, {"path": str(root / "빈것"), "workspace": True, "pages": []}]
    out = hub.page_template_rec(page_templates.info(), recent)
    by = {t["name"]: t for t in out}
    check("page_template_rec - 순서 · 항목 수 그대로(11종)", [t["name"] for t in out] == names and len(out) == 11, [t["name"] for t in out])
    check("page_template_rec - 작업 공간들을 합쳐 센다(report 3 · letter 1 · vocab 1 · 다른 폴더 이름 docs 도)",
          (by["report"]["rec"]["used"], by["letter"]["rec"]["used"], by["vocab"]["rec"]["used"]) == (3, 1, 1), {k: v["rec"] for k, v in by.items() if v["rec"]["used"]})
    check("page_template_rec - 점수 = REC_USED × 횟수 · 안 쓴 것은 {score 0, used 0}", by["report"]["rec"]["score"] == hub.REC_USED * 3 and by["blank"]["rec"] == {"score": 0, "used": 0}, by["report"]["rec"])
    check("page_template_rec - 원래 필드 그대로(name · label · desc · group)", all(k in by["report"] for k in ("label", "desc", "group", "name")), list(by["report"]))
    check("page_template_rec - 최근 작업이 없으면 모두 0", all(t["rec"] == {"score": 0, "used": 0} for t in hub.page_template_rec(page_templates.info(), [])))
    check("page_template_rec - 읽지 못할 경로가 섞여도 11종", len(hub.page_template_rec(page_templates.info(), [{"path": "Z:/없음/없음", "workspace": True, "pages": ["x"]}])) == 11)
    check("page_templates.info() 원본은 바뀌지 않는다(rec 없음)", all("rec" not in t for t in page_templates.info()))
    st = hub.template_rec(hub.templates(), [])
    check("슬라이드 template_rec 반환 꼴 그대로(score · used · preview · like · dup)", st and all(set(t["rec"]) >= {"score", "used", "preview", "like", "dup"} for t in st), st[:1])
    html = (STUDIO / "home.html").read_text(encoding="utf-8")
    blocks = [m for m in re.findall(r"<script(?![^>]*\bsrc=)[^>]*>(.*?)</script>", html, flags=re.S) if m.strip()]
    bad = []
    for k, js in enumerate(blocks):
        f = root / f"home_inline_{k}.js"
        f.write_text(js, encoding="utf-8")
        r = subprocess.run(["node", "--check", str(f)], capture_output=True, text=True, encoding="utf-8", errors="replace")
        if r.returncode:
            bad.append(r.stderr[:300])
    check(f"home.html 인라인 스크립트 {len(blocks)}개 문법(node --check)", blocks and not bad, bad)
    return a


class Hub:
    def __init__(self, recent):
        self.env = dict(BASE_ENV)
        self.env["NEXA_SLIDE_EXPERIMENTAL"] = "page"
        USER.mkdir(parents=True, exist_ok=True)
        PROJ.mkdir(parents=True, exist_ok=True)
        self.set_recent(recent)
        (USER / "users.json").unlink(missing_ok=True)
        print("  ", self.run([STUDIO / "service.py", "start"])[1].strip()[-160:])
        self.jar = http.cookiejar.CookieJar()
        self.op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(self.jar))
        self.req("POST", "/api/auth/setup", {"id": "admin", "password": PASS})

    def set_recent(self, paths):
        s = USER / "settings.json"
        cfg = json.loads(s.read_text(encoding="utf-8")) if s.is_file() else {}
        cfg.update({"hubPort": PORT, "hubProxy": True, "engine": str(STUDIO.parent), "recent": [{"path": str(p), "title": Path(p).name, "opened": "2026-12-08T14:00:00"} for p in paths]})
        s.write_text(json.dumps(cfg, ensure_ascii=False), encoding="utf-8")

    def run(self, args):
        r = subprocess.run([sys.executable, *map(str, args)], env=self.env, cwd=str(USER), capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180)
        return r.returncode, r.stdout + r.stderr

    def req(self, method, url, body=None):
        h = {"Accept": "application/json", "Origin": B, "Content-Type": "application/json"}
        rq = urllib.request.Request(B + url, data=json.dumps(body, ensure_ascii=False).encode() if body is not None else None, method=method, headers=h)
        try:
            with self.op.open(rq, timeout=180) as r:
                return r.status, json.loads(r.read() or b"{}")
        except urllib.error.HTTPError as e:
            try:
                return e.code, json.loads(e.read() or b"{}")
            except ValueError:
                return e.code, {}

    def stop(self):
        print("  ", self.run([STUDIO / "service.py", "stop"])[1].strip()[-160:])


def scenario(root, pages, tag):
    f = root / f"pgrec_{tag}.json"
    f.write_text(json.dumps({"base": B, "login": {"id": "admin", "password": PASS}, "pages": pages}, ensure_ascii=False), "utf-8")
    r = subprocess.run(["node", str(HERE / "smoke.js"), str(f)], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=600)
    lines = [l for l in r.stdout.splitlines() if l.startswith(("OK", "FAIL"))]
    if not lines:
        FAILS.append(f"화면({tag}): 결과 줄 없음")
        print("   smoke.js 출력:", (r.stdout + r.stderr)[-600:])
    for l in lines:
        print("  ", l[:600])
        if l.startswith("FAIL"):
            FAILS.append("화면: " + l[5:70])


KINDS = "const kinds=()=>[...document.querySelectorAll('#fKind [data-kind]')].map(b=>b.dataset.kind);"
WRAP = ("if(!window.__of){window.__of=window.fetch.bind(window);window.__plans=[];window.fetch=async(u,o={})=>{if(String(u).includes('/api/project')&&o.body){try{const b=JSON.parse(o.body);if(b.action==='plan')window.__plans.push(b);}catch(e){}}"
        "return window.__of(u,o);};}")
OPEN_PAGE = (KINDS + "await until(async()=>kinds().length===3,6000);document.querySelector('#fKind [data-kind=page]').click();"
             "await until(async()=>document.querySelectorAll('#pageOpts [data-ptpl]').length===11,5000);"
             "const chips=()=>[...document.querySelectorAll('#pageOpts [data-ptpl]')];const order=chips().map(x=>x.dataset.ptpl);const on=chips().filter(x=>x.classList.contains('on')).map(x=>x.dataset.ptpl);"
             "const rec=chips().filter(x=>x.dataset.rec==='1').map(x=>[x.dataset.ptpl,(x.querySelector('.ptpl-used')||{}).textContent||'',x.title]);const smalls=document.querySelectorAll('#pageOpts .ptpl-used').length;")


def main():
    names = [t["name"] for t in page_templates.info()]
    first = names[0]
    rest = [n for n in names if n not in ("report", "letter")]
    with tmpfiles.temp_dir("nx-pgrec-") as d:
        root = Path(d)
        a = offline(root)
        h = Hub([a])
        try:
            st, home = h.req("GET", "/api/home")
            pt = home.get("pageTemplates") or []
            by = {t.get("name"): (t.get("rec") or {}) for t in pt}
            check("허브 /api/home pageTemplates - 순서 11종 그대로", st == 200 and [t.get("name") for t in pt] == names, [t.get("name") for t in pt])
            check("허브 /api/home pageTemplates - rec.used report 2 · letter 1 · 나머지 0 · score = REC_USED×used",
                  by.get("report", {}).get("used") == 2 and by.get("letter", {}).get("used") == 1 and all(by.get(n, {}).get("used") == 0 for n in rest)
                  and all(by.get(n, {}).get("score") == hub.REC_USED * by.get(n, {}).get("used", -1) for n in names),
                  json.dumps({n: by.get(n) for n in names}, ensure_ascii=False))
            check("허브 /api/home recent - 작업 공간 pages 에 p1~p4(슬라이드 s1 제외)", any(sorted(r.get("pages") or []) == ["p1", "p2", "p3", "p4"] for r in home.get("recent") or []),
                  [(r.get("path"), r.get("pages")) for r in home.get("recent") or []])
            exp_order = json.dumps(["report", "letter"] + rest, separators=(",", ":"))
            exp_names = json.dumps(names, separators=(",", ":"))
            scenario(root, [{"url": "/studio/home.html#new", "wait": 2500, "steps": [
                {"name": "시작 페이지(최근 report 2 · letter 1) - 페이지 칩 순서 report · letter · 나머지(기본 순서) · 'N회'(2회 · 1회) · data-rec 둘 · title '최근 작업 공간에서 N번 씀' · 기본 선택 그대로",
                 "js": OPEN_PAGE + f"const ok=JSON.stringify(order)==={json.dumps(exp_order)}&&rec.length===2&&rec[0][0]==='report'&&rec[0][1]==='2회'&&rec[1][0]==='letter'&&rec[1][1]==='1회'"
                       "&&/최근 작업 공간에서 2번 씀/.test(rec[0][2])&&/최근 작업 공간에서 1번 씀/.test(rec[1][2])&&smalls===2"
                       f"&&on.length===1&&on[0]==={json.dumps(first)};return ok || JSON.stringify({{order,rec,smalls,on}});"},
                {"name": "시작 페이지 - 앞의 추천 칩 'letter'를 고르면 그 칩만 켜지고 계획 요청 본문 pageTemplate letter · 다른 칩(vocab)도 그대로 쓰임",
                 "js": WRAP + "const t=document.querySelector('#fTitle');t.value='추천 계획 시험';t.dispatchEvent(new Event('input',{bubbles:true}));"
                       "document.querySelector('#pageOpts [data-ptpl=letter]').click();await until(async()=>window.__plans.some(b=>b.kind==='page'&&b.pageTemplate==='letter'),8000);"
                       "const on1=[...document.querySelectorAll('#pageOpts [data-ptpl].on')].map(x=>x.dataset.ptpl);const p1=window.__plans.slice(-1)[0]||{};"
                       "const ord1=[...document.querySelectorAll('#pageOpts [data-ptpl]')].map(x=>x.dataset.ptpl).slice(0,2).join();"
                       "document.querySelector('#pageOpts [data-ptpl=vocab]').click();await until(async()=>window.__plans.some(b=>b.kind==='page'&&b.pageTemplate==='vocab'),8000);const p2=window.__plans.slice(-1)[0]||{};"
                       "return on1.join()==='letter'&&p1.pageTemplate==='letter'&&p2.pageTemplate==='vocab'&&ord1==='report,letter' || JSON.stringify({on1,p1:{kind:p1.kind,t:p1.pageTemplate},p2:{kind:p2.kind,t:p2.pageTemplate},ord1,n:window.__plans.length});"}]}], "rec")
            h.set_recent([])  # home() 은 부를 때마다 설정을 읽는다
            st2, home2 = h.req("GET", "/api/home")
            pt2 = home2.get("pageTemplates") or []
            check("허브(최근 없음) /api/home pageTemplates - 11종 · 모두 rec {score 0, used 0}", st2 == 200 and [t.get("name") for t in pt2] == names and all(t.get("rec") == {"score": 0, "used": 0} for t in pt2),
                  json.dumps([[t.get("name"), t.get("rec")] for t in pt2], ensure_ascii=False)[:400])
            scenario(root, [{"url": "/studio/home.html#new", "wait": 2500, "steps": [
                {"name": "시작 페이지(최근 없음) - 칩 순서 = 기본 순서 · 'N회'·data-rec 없음 · title 에 '번 씀' 없음 · 기본 선택 첫 템플릿(예전 화면과 같음)",
                 "js": OPEN_PAGE + f"const ok=JSON.stringify(order)==={json.dumps(exp_names)}&&rec.length===0&&smalls===0&&!chips().some(x=>/번 씀/.test(x.title))&&on.length===1&&on[0]==={json.dumps(first)};"
                       "return ok || JSON.stringify({order,rec,smalls,on});"}]}], "none")
        finally:
            h.stop()
    print(f"\n{'전부 통과' if not FAILS else '실패: ' + ', '.join(FAILS)}")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
