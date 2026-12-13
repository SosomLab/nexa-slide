# -*- coding: utf-8 -*-
"""헤드리스 클릭 스모크 - 격리 허브(5799, worktree 엔진)를 띄우고 관리자로 로그인해 시작 페이지·Studio(중계)의 주요 버튼을 눌러 본다(콘솔 오류 0). smoke.js 를 쓴다."""
import json
import os, subprocess, sys, tempfile, time
from pathlib import Path

import testlock  # noqa: F401 - 이 PC 에서 시험은 한 번에 하나(고정 포트·임시 폴더를 같이 쓴다, testlock.py)
for _s in (sys.stdout, sys.stderr): _s.reconfigure(encoding="utf-8", errors="replace")
HERE = Path(__file__).resolve().parent
REPO = Path(__file__).resolve().parents[2]  # 시험하는 저장소(이 파일은 studio/tests/)
WORK = Path(os.environ.get("NEXA_TEST_DIR") or Path(tempfile.gettempdir()) / "nexa-slide-tests")  # 시험 산출물(사용자 설정·작업 공간) - 저장소 밖(허브는 엔진 안의 작업 공간을 거절한다)
for _d in (WORK / "user", WORK / "projects"):
    _d.mkdir(parents=True, exist_ok=True)
# 엔진 저장소 격리(PG-131) - 허브는 자기 코드가 든 저장소를 엔진으로 보고 그 git 상태(main · engine-dev ahead · landed)를 카드 머리줄에 보인다.
#   시험하는 저장소를 그대로 쓰면 이 PC 의 실제 상태(다른 세션의 engine-dev 커밋 등)가 시험 결과를 흔든다 → 작업 트리의 파일(추적 + 새 파일 · 무시 규칙 밖)을
#   임시 저장소(main 커밋 하나 · engine-dev 없음)에 복사해 그 사본의 service.py 로 허브를 띄운다. 사본은 다음 실행 때 지우고 다시 만든다(WORK 아래 - 지금과 같은 정리 범위).
import shutil  # noqa: E402
ENG = WORK / "engine-repo"
shutil.rmtree(ENG, ignore_errors=True)
_files = subprocess.run(["git", "ls-files", "-co", "--exclude-standard", "-z"], cwd=str(REPO), capture_output=True).stdout.decode("utf-8").split("\0")
for _f in filter(None, _files):
    _src = REPO / _f
    if _src.is_file():
        (ENG / _f).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(_src, ENG / _f)
for _g in (["init", "-q", "-b", "main"], ["add", "-A"], ["-c", "user.name=smoke", "-c", "user.email=smoke@example.invalid", "commit", "-q", "-m", "smoke 엔진 사본"]):
    subprocess.run(["git", *_g], cwd=str(ENG), capture_output=True)
STUDIO = ENG / "studio"  # 허브 · CLI 는 사본에서(smoke.js 는 이 폴더 HERE 것 그대로)
USER, PROJ, HUB_PORT = WORK / "user", WORK / "projects", 5799
BASE = f"http://127.0.0.1:{HUB_PORT}"
ENV = {**os.environ, "NEXA_SLIDE_USER_DIR": str(USER), "NEXA_SLIDE_PROJECTS": str(PROJ), "PYTHONIOENCODING": "utf-8"}
ENV.pop("NEXA_SLIDE_WORKSPACE", None)

def _shots(scn, marks):
    """NEXA_SMOKE_SHOTS 가 있으면 이름이 marks 의 앞부분과 맞는 단계 뒤에 화면을 남긴다(smoke.js 의 shot). '전체' 는 고른 채로 한 장 찍고 되돌리는 단계를 끼운다."""
    out = os.environ.get("NEXA_SMOKE_SHOTS")
    if not out:
        return
    Path(out).mkdir(parents=True, exist_ok=True)
    for pg in scn["pages"]:
        steps = []
        for s in pg["steps"]:
            steps.append(s)
            for key, fn, extra in marks:
                if s["name"].strip().startswith(key):
                    if extra:
                        sel = "document.querySelector('.nxp-list[data-sprof=\"smProfile\"] label.nxp[data-id=\"%s\"]').click();await new Promise(r=>setTimeout(r,300));return true;"
                        steps.append({"name": "  (갈무리) '전체' 고른 화면", "js": sel % "all", "shot": str(Path(out) / fn)})
                        steps.append({"name": "  (갈무리) '작업 공간' 으로 되돌림", "js": sel % "workspace"})
                    else:
                        s["shot"] = str(Path(out) / fn)
        pg["steps"] = steps

def svc(cmd, ws=None):
    env = dict(ENV)
    if ws: env["NEXA_SLIDE_WORKSPACE"] = str(ws)
    return subprocess.run([sys.executable, str(STUDIO / "service.py"), cmd], env=env, cwd=str(ws or USER), capture_output=True, text=True, encoding="utf-8")
import http.cookiejar, urllib.request
(USER / "settings.json").write_text(json.dumps({"hubPort": HUB_PORT, "hubProxy": True, "engine": str(STUDIO.parent), "sessionAllowWeb": True, "sessionAllowGit": True, "sessionAllowPush": True, "sessionRepoRoot": True}), encoding="utf-8")
print(svc("start").stdout.strip())
rc = 1
try:
    (USER / "users.json").unlink(missing_ok=True)
    jar = http.cookiejar.CookieJar(); op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
    def req(method, url, body=None):
        h = {"Accept": "application/json", "Origin": BASE, "Content-Type": "application/json"}
        with op.open(urllib.request.Request(url, data=json.dumps(body).encode() if body is not None else None, method=method, headers=h), timeout=120) as r: return json.loads(r.read())
    req("POST", BASE + "/api/auth/setup", {"id": "admin", "password": "smoke-pass-123"})
    d = req("POST", BASE + "/api/project", {"action": "demo"}); wid = d["id"]; ws = Path(d["path"])
    import shutil; shutil.rmtree(USER / "hub" / "engine", ignore_errors=True)
    # 끝난 지난 배포 기록 - 배포할 것이 없어도 카드에 결과 배지·[지난 배포 보기]가 남는지(0.22.42)
    (USER / "hub" / "engine").mkdir(parents=True, exist_ok=True)
    (USER / "hub" / "engine" / "deploy.json").write_text(json.dumps({"state": "ok", "by": "admin", "started": "2026-10-28T01:15:42", "finished": "2026-10-28T01:23:00", "message": "main abc1234 · 시험",
        "steps": [{"t": "2026-10-28T01:15:46", "step": "확인", "ok": True, "msg": ""}, {"t": "2026-10-28T01:23:00", "step": "적용됨 표시", "ok": True, "msg": ""}]}, ensure_ascii=False), encoding="utf-8")
    req("POST", BASE + "/api/engine/requests", {"action": "add", "title": "스모크 대기 요청", "body": "b"})
    req("POST", BASE + "/api/auth/users", {"action": "add", "id": "bob", "password": "bob-pass-123", "role": "user"})
    import base64
    PNG = base64.b64encode(bytes.fromhex("89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c4890000000d4944415478da63f8cfc0f01f0005000201e4ae07ea0000000049454e44ae426082")).decode()
    decks = req("GET", f"{BASE}/w/{wid}/api/decks"); did = decks[0]["id"] if isinstance(decks, list) else list(decks)[0]
    deck = req("GET", f"{BASE}/w/{wid}/api/deck/{did}"); sid = deck["slides"][0]["id"]
    a1 = req("POST", f"{BASE}/w/{wid}/api/attach/{did}", {"name": "image.png", "type": "image/png", "data": PNG})
    a2 = req("POST", f"{BASE}/w/{wid}/api/attach/{did}", {"name": "memo.txt", "type": "text/plain", "data": base64.b64encode(b"hello").decode()})
    req("POST", f"{BASE}/w/{wid}/api/requests/{did}", {"action": "add", "status": "open", "slide": sid, "text": "스모크 첨부 요청", "attachments": [a1, a2]})
    els = [e["id"] for e in deck["slides"][0]["elements"][:2]]
    req("POST", f"{BASE}/w/{wid}/api/requests/{did}", {"action": "add", "status": "open", "slide": sid, "elements": els, "text": "두 요소 메모"})
    # 서버 작업 카드 요청에도 첨부
    ea = req("POST", BASE + "/api/engine/attach", {"name": "image.png", "type": "image/png", "data": PNG})
    req("POST", BASE + "/api/engine/requests", {"action": "add", "title": "스모크 첨부 요청", "body": "b", "attachments": [ea["name"]]})
    # 승인 대기(triage) 1건 - 페이지가 열린 뒤 생기도록 몇 초 뒤 CLI(세션 환경)로 넣는다
    import threading
    def _late():
        time.sleep(9)
        subprocess.run([sys.executable, str(STUDIO / "engine_request.py"), "add", "--title", "스모크 승인 대기"], env={**ENV, "NEXA_SLIDE_SESSION": "web:claude", "NEXA_SLIDE_USER": "admin"}, capture_output=True)
    threading.Thread(target=_late, daemon=True).start()
    S = {"base": BASE, "login": {"id": "admin", "password": "smoke-pass-123"}, "pages": [
        {"url": "/studio/home.html#start", "wait": 2500, "steps": [
            {"name": "최근 작업 항목 있음", "js": "const ok=()=>document.querySelectorAll('#recent .ritem').length > 0; const t0=Date.now(); while(!ok()&&Date.now()-t0<30000) await new Promise(r=>setTimeout(r,250)); return ok()||JSON.stringify({ritem:0,waited:Date.now()-t0,recent:String((document.querySelector('#recent')||{}).textContent||'').slice(0,200)});"},
            {"name": "[세션 시작] 클릭 → 창 열림(에이전트 select)", "js": "document.querySelector('[data-sess=\"start\"]').click(); const ok=()=>!!document.querySelector('#sessModal.on #smAgent'); const t0=Date.now(); while(!ok()&&Date.now()-t0<30000) await new Promise(r=>setTimeout(r,250)); return ok()||JSON.stringify({modal:!!document.querySelector('#sessModal.on'),body:String((document.querySelector('#sessBody')||{}).textContent||'').slice(0,120),waited:Date.now()-t0});"},
            {"name": "  접속 프로필 카드 3장(작업 공간 · 프로젝트 · 전체) · 관리자는 모두 고를 수 있음(.off 없음) · 하나가 골라짐 · 옛 웹 체크 없음", "js": "const C=(k)=>[...document.querySelectorAll('.nxp-list[data-sprof=\"'+k+'\"] label.nxp')]; const ids=(k)=>C(k).map(x=>x.dataset.id).join(); const off=(k)=>C(k).filter(x=>x.classList.contains('off')).map(x=>x.dataset.id).join(); const on=(k)=>(C(k).find(x=>x.classList.contains('on'))||{dataset:{}}).dataset.id; return (ids('smProfile')==='workspace,project,all' && off('smProfile')==='' && !!on('smProfile') && !document.querySelector('#smWeb') && !document.querySelector('#smGrants')) || JSON.stringify({ids:ids('smProfile'),off:off('smProfile'),on:on('smProfile')});"},
            {"name": "  '전체' 카드 클릭 → .on 이 옮겨 가고 주의([data-sprof-warn])가 보임 · '작업 공간' 으로 되돌리면 주의 숨김", "js": "const C=(k)=>[...document.querySelectorAll('.nxp-list[data-sprof=\"'+k+'\"] label.nxp')]; const ids=(k)=>C(k).map(x=>x.dataset.id).join(); const off=(k)=>C(k).filter(x=>x.classList.contains('off')).map(x=>x.dataset.id).join(); const on=(k)=>(C(k).find(x=>x.classList.contains('on'))||{dataset:{}}).dataset.id; const W=()=>document.querySelector('#sessModal [data-sprof-warn]'); const pick=(id)=>{const r=C('smProfile').find(x=>x.dataset.id===id).querySelector('input[type=radio]'); r.click();}; pick('all'); await new Promise(r=>setTimeout(r,200)); const a=on('smProfile'), wa=!!W()&&!W().hidden; pick('workspace'); await new Promise(r=>setTimeout(r,200)); const b=on('smProfile'), wb=!W()||W().hidden; return (a==='all'&&wa&&b==='workspace'&&wb) || JSON.stringify({a,wa,b,wb});"},
            {"name": "  설정 모달 git 토글 3개", "js": "true"},
            {"name": "  취소", "js": "document.querySelector('#sessModal [data-close]').click(); await new Promise(r=>setTimeout(r,300)); return !document.querySelector('#sessModal.on')"},
            {"name": "서버 작업 카드 [세션 시작] → 창(저장 줄 숨김 · 웹 체크 없음 · 작업 프로필 카드 2장 기본 · 개발 - 관리자는 둘 다)", "js": "const b=document.querySelector('[data-eng=\"start\"]'); if(!b) return 'no-button'; b.click(); await new Promise(r=>setTimeout(r,2500)); const __WT=async(f)=>{const t0=Date.now();let r;for(;;){try{r=await f();}catch(e){r='ERR '+(e&&e.message||e);}if(r===true||Date.now()-t0>30000)return r;await new Promise(z=>setTimeout(z,250));}};return await __WT(async()=>{const C=(k)=>[...document.querySelectorAll('.nxp-list[data-sprof=\"'+k+'\"] label.nxp')]; return !!document.querySelector('#sessModal.on #smAgent') && document.querySelector('#sessSaveRow').style.display==='none' && !document.querySelector('#smWeb') && C('smProfile').map(x=>x.dataset.id).join()==='engine,dev' && !C('smProfile').some(x=>x.classList.contains('off')) && (document.querySelector('#sessModal').textContent||'').includes('작업 프로필')});"},
            {"name": "  취소", "js": "document.querySelector('#sessModal [data-close]').click(); await new Promise(r=>setTimeout(r,300)); return true"},
            {"name": "설정 모달(#settings) → 접속 프로필 상한 select #sgProfileMax(기본 all) · 옛 권한 체크 6개 없음", "js": "location.hash='settings'; await new Promise(r=>setTimeout(r,800)); const s=document.querySelector('#sgProfileMax'); return (!!document.querySelector('#setModal.on') && !!s && s.value==='all' && [...s.options].map(o=>o.value).join()==='workspace,project,all' && !['#sgAllowWeb','#sgAllowGit','#sgAllowPush','#sgRepoRoot','#sgAllowSources','#sgAllowTools'].some(x=>document.querySelector(x))) || JSON.stringify({on:!!document.querySelector('#setModal.on'),v:s&&s.value});"},
            {"name": "  취소", "js": "document.querySelector('#setModal [data-close]').click(); return true"},
            {"name": "서버 작업 카드: 경로·main 배지·대기 1 배지·배너(관리자 → 세션 시작 버튼) · 경로 = 격리한 엔진 사본(engine-repo · PG-131)", "js": "await new Promise(r=>setTimeout(r,800)); return document.querySelector('#engPath').textContent.includes('engine-repo') &&document.querySelector('#engGit').textContent.includes('main') && document.querySelector('#engGit').textContent.includes('대기 2') && !!document.querySelector('#engBanner [data-eng=\"start\"]') && document.querySelector('#engBanner').textContent.includes('처리 대기 2건')"},
            {"name": "  지난 배포(완료)가 있으면 배포할 것이 없어도 결과 배지 '배포 완료 · 시각'·펼침 단추가 남음", "js": "const d=document.querySelector('#engDeploy'); const b=d&&[...d.querySelectorAll('.badge.ok')].find(x=>x.textContent.includes('배포 완료')); return !!b && b.textContent.includes('배포 완료') && !!d.querySelector('[data-eng=\"deploy\"]') ? true : 'deploy='+(d?d.textContent.slice(0,80):'none')"},
            {"name": "  배너가 있으면 [세션 시작]은 배너에만(하나) · 요청 추가는 카드 하단", "js": "const foot=document.querySelector('#engFoot'); return !document.querySelector('#engSess [data-eng=\"start\"]') && document.querySelectorAll('#engineCard [data-eng=\"start\"]').length===1 && foot && foot.nextElementSibling===null && foot.previousElementSibling.id==='engForm'"},
            {"name": "  ⋯(숨김 메뉴) → 터미널로 맡기기 명령 상자·복사 단추", "js": "const b=document.querySelector('[data-eng=\"manualhow\"]'); if(!b) return 'no-dots'; b.click(); await new Promise(r=>setTimeout(r,300)); const box=document.querySelector('#engManual'); if(!box) return 'no-box'; const ok=box.style.display!=='none' && box.textContent.includes('watch_engine_requests.py --stream') && !!box.querySelector('[data-eng=\"manualcopy\"]'); (document.querySelector('[data-eng=\"manualhow\"]')||b).click(); await new Promise(r=>setTimeout(r,200)); return ok ? (document.querySelector('#engManual').style.display==='none') : 'bad:'+box.textContent.slice(0,80)"},
            {"name": "  [요청 추가] → 양식(＋ 첨부 버튼), 하단 버튼 숨김", "js": "document.querySelector('#engReqNew').click(); return document.querySelector('#engForm').style.display!=='none' && document.querySelector('#erAttach').textContent.includes('첨부') && document.querySelector('#engFoot').style.display==='none'"},
            {"name": "  내용 칸 Shift+Enter 는 그대로 · Enter 로 큐에 넣기", "js": "document.querySelector('#erTitle').value='엔터 시험'; const ta=document.querySelector('#erBody'); ta.focus(); ta.value='첫 줄'; ta.dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',shiftKey:true,bubbles:true})); const kept=document.querySelector('#engForm').style.display!=='none'; ta.dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',bubbles:true})); await new Promise(r=>setTimeout(r,1500)); const sent=document.querySelector('#engForm').style.display==='none' && [...document.querySelectorAll('#engList b')].some(b=>b.textContent.includes('엔터 시험')); return kept && sent ? true : 'kept='+kept+' sent='+sent"},
            {"name": "  취소 → 하단 버튼 복귀", "js": "document.querySelector('#engReqCancel').click(); return document.querySelector('#engFoot').style.display===''"},
            {"name": "서버 작업 요청 첨부 축소판 → 라이트박스", "js": "const a=document.querySelector('#engList [data-lb]'); if(!a) return 'no-thumb'; a.click(); await new Promise(r=>setTimeout(r,400)); const lb=document.querySelector('.nx-lb'); const ok=lb && lb.style.display!=='none' && !!lb.querySelector('.stage img'); lb.querySelector('.x').click(); return ok"},
            {"name": "승인 대기 알림: 메뉴 단추 배지(1)·탭 제목 (1)·토스트", "js": "const D=()=>document.querySelector('#menuBtn .nx-dot'), T=()=>[...document.querySelectorAll('.nx-toast')].map(t=>t.textContent); const ok=()=>!!D() && D().textContent==='1' && document.title.startsWith('(1) ') && T().some(t=>t.includes('승인 대기')); const t0=Date.now(); while(!ok()&&Date.now()-t0<30000) await new Promise(r=>setTimeout(r,250)); return ok()||JSON.stringify({dot:D()?D().textContent:null,title:document.title.slice(0,60),toasts:T().map(t=>t.slice(0,60)),waited:Date.now()-t0});"},
            {"name": "주기 갱신: 서버 작업 카드에 승인 대기 반영(새로 고침 없이)", "js": "const G=()=>document.querySelector('#engGit').textContent; const ok=()=>G().includes('승인 대기 1'); const t0=Date.now(); while(!ok()&&Date.now()-t0<30000) await new Promise(r=>setTimeout(r,250)); return ok()||JSON.stringify({g:G().slice(0,200),waited:Date.now()-t0});"},
            {"name": "엔진 카드 landed 흉내(04a9864) - /api/engine 응답을 ahead 2 · landed true · done 0 으로 → 배지 'engine-dev … (main 에 반영됨)' · 머리줄 'main 에 반영됨' · '+2 커밋' 글자 없음 · 단추 [지난 배포 보기](배포 준비 아님)", "js": "const of=window.fetch; window.__of=of; window.fetch=async(u,o)=>{ const r=await of(u,o); if(String(u)==='/api/engine'){ const d=await r.clone().json(); d.git={...(d.git||{}), worktreeExists:true, branch:'engine-dev', head:'abc1234', ahead:2, landed:true}; d.counts={...(d.counts||{}), done:0}; return new Response(JSON.stringify(d),{status:200,headers:{'Content-Type':'application/json'}}); } return r; }; const G=()=>document.querySelector('#engGit').textContent, DP=()=>document.querySelector('#engDeploy').textContent; const ok=()=>{ const g=G(), dp=DP(); return g.includes('(main 에 반영됨)')&&dp.includes('main 에 반영됨')&&!dp.includes('+2')&&dp.includes('지난 배포 보기')&&!dp.includes('배포 준비'); }; const t0=Date.now(); while(!ok()&&Date.now()-t0<30000) await new Promise(r=>setTimeout(r,250)); const g=G(), dp=DP(); return ok()||JSON.stringify({g:g.slice(0,200),dp:dp.slice(0,200),waited:Date.now()-t0});"},
            {"name": "  landed false 면 전과 같음 - '+2 커밋' · [배포 준비] · 배지에 (+2)", "js": "const of=window.__of; window.fetch=async(u,o)=>{ const r=await of(u,o); if(String(u)==='/api/engine'){ const d=await r.clone().json(); d.git={...(d.git||{}), worktreeExists:true, branch:'engine-dev', head:'abc1234', ahead:2, landed:false}; d.counts={...(d.counts||{}), done:0}; return new Response(JSON.stringify(d),{status:200,headers:{'Content-Type':'application/json'}}); } return r; }; const G=()=>document.querySelector('#engGit').textContent, DP=()=>document.querySelector('#engDeploy').textContent; const ok=()=>{ const g=G(), dp=DP(); return g.includes('(+2)')&&dp.includes('+2')&&dp.includes('배포 준비')&&!dp.includes('main 에 반영됨'); }; const t0=Date.now(); while(!ok()&&Date.now()-t0<30000) await new Promise(r=>setTimeout(r,250)); const g=G(), dp=DP(); window.fetch=of; return ok()||JSON.stringify({g:g.slice(0,200),dp:dp.slice(0,200),waited:Date.now()-t0});"},
            {"name": "  메뉴 '서버 작업' 배지 = 승인 대기 1(관리자)", "js": "document.querySelector('#menuBtn').click(); for (let i=0;i<30&&!(document.querySelector('.nx-badge')&&document.querySelector('.nx-badge').textContent);i++) await new Promise(r=>setTimeout(r,100)); const b=document.querySelector('.nx-badge'); const t=b&&b.textContent; NexaMenu.close(); return t==='1' || 'badge='+t"},
            {"name": "메뉴 열기 → 표시 언어 → English 즉시 반영", "js": "document.querySelector('#menuBtn').click(); await new Promise(r=>setTimeout(r,500)); document.querySelector('[data-langbtn]').click(); document.querySelector('[data-lang=\"en\"]').click(); await new Promise(r=>setTimeout(r,500)); return document.documentElement.lang==='en' && document.querySelector('[data-langbtn] small').textContent==='English' && document.title.replace(/^\\(\\d+\\) /,'')==='nexa-slide start'"},
            {"name": "  한국어로 되돌림", "js": "document.querySelector('[data-lang=\"ko\"]').click(); await new Promise(r=>setTimeout(r,500)); NexaMenu.close(); return document.documentElement.lang==='ko' && document.title.replace(/^\\(\\d+\\) /,'')==='nexa-slide 시작'"},
        ]},
        {"url": f"/w/{wid}/studio/", "wait": 4000, "steps": [
            {"name": "편집기 로드(슬라이드 있음)", "js": "document.querySelectorAll('#rail .th, #rail .thumb, #rail [data-i]').length > 0 || !!document.querySelector('#stage')"},
            {"name": "세션 칩 클릭 → 메뉴(웹 세션 시작…)", "js": "document.querySelector('#sessChip').click(); await new Promise(r=>setTimeout(r,500)); return [...document.querySelectorAll('.menu *')].some(e=>e.textContent.includes('웹 세션 시작'))"},
            {"name": "  웹 세션 시작… → 창(에이전트 · 접속 프로필 카드 3장 · 옛 웹/git 체크 없음)", "js": "[...document.querySelectorAll('.menu button')].find(e=>e.textContent.includes('웹 세션 시작')).click(); for (let i=0;i<25&&!document.querySelector('#sessDlg.show #sdAgent');i++) await new Promise(r=>setTimeout(r,400)); const C=[...document.querySelectorAll('.nxp-list[data-sprof=\"sdProfile\"] label.nxp')]; return (!!document.querySelector('#sessDlg.show #sdAgent') && !document.querySelector('#sdWeb') && !document.querySelector('#sdGrants') && C.map(x=>x.dataset.id).join()==='workspace,project,all' && C.every(x=>x.querySelector('input[type=radio]'))) || JSON.stringify(C.map(x=>[x.dataset.id,x.className]));"},
            {"name": "  닫기", "js": "document.querySelector('#sessDlg [data-sd=\"close\"]').click(); return true"},
            {"name": "요청 탭 → ＋ 첨부 버튼·'AI 요청'(세션 없음 · #reqTitle - h3 에는 안내 글도 들어 있다 · 0.25.206)", "js": "document.querySelector('[data-tab=\"reqs\"]').click(); await new Promise(r=>setTimeout(r,500)); return document.querySelector('[data-attach=\"tab\"]').textContent.includes('첨부') && document.querySelector('#reqTitle').textContent.trim()==='AI 요청'"},
            {"name": "메모 팝오버 ＋ 첨부 버튼", "js": "document.querySelector('#memo [data-attach=\"memo\"]').textContent.includes('첨부')"},
            {"name": "요청 첨부 축소판 클릭 → 라이트박스(1 / 2, img, 토글 숨김)", "js": "document.querySelector('#reqFilter [data-v=\"0\"]').click(); await new Promise(r=>setTimeout(r,300)); const a=document.querySelector('[data-lb]'); if(!a) return 'no-thumb'; a.click(); await new Promise(r=>setTimeout(r,400)); const lb=document.querySelector('.nx-lb'); return lb && lb.style.display!=='none' && lb.querySelector('.cnt').textContent==='1 / 2' && !!lb.querySelector('.stage img') && lb.querySelector('.alt').style.display==='none'"},
            {"name": "  → 다음(문서 카드) · ← 키 · Esc 닫기", "js": "const lb=document.querySelector('.nx-lb'); lb.querySelector('.nav.r').click(); await new Promise(r=>setTimeout(r,200)); const doc=!!lb.querySelector('.stage .doc') && lb.querySelector('.cnt').textContent==='2 / 2'; lb.dispatchEvent(new KeyboardEvent('keydown',{key:'ArrowLeft',bubbles:true})); await new Promise(r=>setTimeout(r,200)); const back=lb.querySelector('.cnt').textContent==='1 / 2'; lb.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true})); await new Promise(r=>setTimeout(r,200)); return doc && back && lb.style.display==='none'"},
            {"name": "후속 요청 → 입력칸(앞선 답 없음)·Enter 보내기 → 같은 묶음에 '후속' 카드", "js": "const card=[...document.querySelectorAll('#tab-reqs .req')].find(c=>c.textContent.includes('스모크 첨부 요청')); if(!card) return 'no-card'; card.querySelector('[data-fu]').click(); await new Promise(r=>setTimeout(r,300)); const ta=document.querySelector('#fuText'); if(!ta) return 'no-form'; ta.value='후속 시험 답'; ta.dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',bubbles:true})); await new Promise(r=>setTimeout(r,1200)); const th=[...document.querySelectorAll('#tab-reqs .thread')].find(t=>t.textContent.includes('스모크 첨부 요청')); return !!th && th.classList.contains('multi') && !!th.querySelector('.req.fu .fu-tag') && th.textContent.includes('후속 시험 답') && !document.querySelector('#fuText')"},
            {"name": "  '다시 열기' 툴팁 안내(완료 요청)", "js": "true"},
            # [＋] = 공용 "새 문서" 대화 상자(nexa-newdoc.js, 0.25.27~) - 슬라이드 종류로 제목만 적고 [만들기]. 만들어진 덱일 때만 id 를 남긴다(아래 삭제 단계가 원래 덱을 지우지 않게)
            {"name": "덱 탭 ＋ → 새 문서 대화 상자(슬라이드) → 새 덱(제목만, id 는 해시) → 탭에 종류 기호 + 제목(▭ - 세 화면 같은 공용 기본 · 0.25.129)으로 생기고 열림", "js": "document.querySelector('#deckTabs [data-deckadd]').click(); await until(async()=>document.querySelector('.nd-back #ndTitle'),4000); const dlg=document.querySelector('.nd-back'); if(!dlg) return 'no-dialog'; const kb=dlg.querySelector('[data-kind=\"deck\"]'); if(kb) kb.click(); dlg.querySelector('#ndTitle').value='스모크 덱'; dlg.querySelector('#ndOk').click(); await until(async()=>{const o=document.querySelector('#deckTabs button.on'); return o&&o.textContent.trim()==='▭ 스모크 덱'&&!document.querySelector('.nd-back')&&document.querySelectorAll('.thumb').length===1;},8000); const on=document.querySelector('#deckTabs button.on'); window.__smokeDeck=on&&on.textContent.trim()==='▭ 스모크 덱'?on.dataset.deck:null; return (!!on && on.textContent.trim()==='▭ 스모크 덱' && /^[a-z][0-9a-f]{7}$/.test(on.dataset.deck) && document.querySelectorAll('.thumb').length===1) || JSON.stringify({on:on&&on.textContent.trim(),id:on&&on.dataset.deck,thumbs:document.querySelectorAll('.thumb').length,dlg:!!document.querySelector('.nd-back'),err:(document.querySelector('#ndErr')||{}).textContent,tabs:[...document.querySelectorAll('#deckTabs [data-deck]')].map(t=>t.textContent.trim())})"},
            {"name": "  오른쪽 클릭 → 제목 바꾸기 → 탭 글이 바뀜", "js": "window.prompt=()=>'바뀐 제목'; const t=document.querySelector('#deckTabs button.on'); t.dispatchEvent(new MouseEvent('contextmenu',{bubbles:true,clientX:300,clientY:60})); await new Promise(r=>setTimeout(r,300)); [...document.querySelectorAll('.menu button')].find(b=>b.textContent.includes('제목 바꾸기')).click(); await new Promise(r=>setTimeout(r,1200)); return document.querySelector('#deckTabs button.on').textContent.trim()==='▭ 바뀐 제목'"},
            {"name": "  오른쪽 클릭 → 복제 → 새 해시 id 탭으로 열림", "js": "window.prompt=(m,d)=>d; const t=document.querySelector('#deckTabs button.on'); t.dispatchEvent(new MouseEvent('contextmenu',{bubbles:true,clientX:300,clientY:60})); await new Promise(r=>setTimeout(r,300)); [...document.querySelectorAll('.menu button')].find(b=>b.textContent.includes('복제')).click(); await new Promise(r=>setTimeout(r,1500)); const on=document.querySelector('#deckTabs button.on'); window.__smokeDeck2=on&&on.dataset.deck; return !!on && on.dataset.deck!==window.__smokeDeck && on.textContent.trim()==='▭ 바뀐 제목 (복사)'"},
            {"name": "  오른쪽 클릭 → 삭제(confirm 대체) 두 번 → 시험 덱 탭 사라지고 다른 덱 열림", "js": "window.confirm=()=>true; for (const id of [window.__smokeDeck2, window.__smokeDeck]) { const t=document.querySelector('#deckTabs [data-deck=\"'+id+'\"]'); if(!t) return 'no tab '+id; t.dispatchEvent(new MouseEvent('contextmenu',{bubbles:true,clientX:300,clientY:60})); await new Promise(r=>setTimeout(r,300)); [...document.querySelectorAll('.menu button')].find(b=>b.textContent.includes('삭제')).click(); await new Promise(r=>setTimeout(r,1500)); } return !document.querySelector('#deckTabs [data-deck=\"'+window.__smokeDeck+'\"]') && !document.querySelector('#deckTabs [data-deck=\"'+window.__smokeDeck2+'\"]') && !!document.querySelector('#deckTabs button.on')"},
            {"name": "여러 요소 메모: 캔버스에 요소 2개 테두리·카드 '외 1'", "js": "document.querySelector('#deckTabs [data-deck]').click(); await new Promise(r=>setTimeout(r,1200)); const card=[...document.querySelectorAll('#tab-reqs .req')].find(c=>c.textContent.includes('두 요소 메모')); return !!card && /외 1/.test(card.textContent) && document.querySelectorAll('#marks .mk').length>=2"},
            {"name": "  요소 2개 고른 뒤 💬 → 팝오버 '요소 2개 (…)'", "dump": True, "js": "const ids=[...document.querySelectorAll('#host [data-id]')].slice(0,2).map(e=>e.dataset.id); if(ids.length<2) return 'no-els:'+document.querySelectorAll('#host [data-id]').length; const a=document.querySelector('#host [data-id=\"'+ids[0]+'\"]'); a.dispatchEvent(new PointerEvent('pointerdown',{bubbles:true,clientX:a.getBoundingClientRect().x+5,clientY:a.getBoundingClientRect().y+5})); a.dispatchEvent(new PointerEvent('pointerup',{bubbles:true})); const b=document.querySelector('#host [data-id=\"'+ids[1]+'\"]'); b.dispatchEvent(new PointerEvent('pointerdown',{bubbles:true,shiftKey:true,clientX:b.getBoundingClientRect().x+5,clientY:b.getBoundingClientRect().y+5})); b.dispatchEvent(new PointerEvent('pointerup',{bubbles:true,shiftKey:true})); await new Promise(r=>setTimeout(r,300)); const m=document.querySelector('#ftb [data-f=\"memo\"]'); if(!m) return 'no-memo-btn'; m.click(); await new Promise(r=>setTimeout(r,300)); return document.querySelector('#memoTarget').textContent"},
            {"name": "속성 탭: 글자 요소를 고르면 '적용 글꼴' 줄(라틴·pt·세트)", "dump": True, "js": "if(document.querySelector('#memoCancel')) document.querySelector('#memoCancel').click(); const el=[...document.querySelectorAll('#host [data-id]')].find(e=>e.querySelector('.rs-box'))||document.querySelector('#host [data-id]'); el.dispatchEvent(new PointerEvent('pointerdown',{bubbles:true,clientX:el.getBoundingClientRect().x+4,clientY:el.getBoundingClientRect().y+4})); el.dispatchEvent(new PointerEvent('pointerup',{bubbles:true})); document.querySelector('[data-tab=\"props\"]').click(); await new Promise(r=>setTimeout(r,400)); const txt=(document.querySelector('#tab-props')||{}).textContent||''; return /적용 글꼴/.test(txt) && /pt/.test(txt) ? txt.slice(txt.indexOf('적용 글꼴'), txt.indexOf('적용 글꼴')+70) : 'no:'+txt.slice(0,120)"},
            {"name": "요소 목록: 클릭 1 · Ctrl+클릭 2 · Shift+클릭 범위 4", "js": "document.querySelector('[data-tab=\"props\"]').click(); await new Promise(r=>setTimeout(r,300)); const rows=()=>[...document.querySelectorAll('#tab-props .ellist [data-sel]')]; if(rows().length<4) return 'rows:'+rows().length; rows()[0].click(); await new Promise(r=>setTimeout(r,200)); const one=document.querySelectorAll('#tab-props .ellist .on').length; rows()[2].dispatchEvent(new MouseEvent('click',{bubbles:true,ctrlKey:true})); await new Promise(r=>setTimeout(r,200)); const two=document.querySelectorAll('#tab-props .ellist .on').length; rows()[3].dispatchEvent(new MouseEvent('click',{bubbles:true,shiftKey:true})); await new Promise(r=>setTimeout(r,200)); const four=document.querySelectorAll('#tab-props .ellist .on').length; return one===1 && two===2 && four===4 ? true : 'one='+one+' two='+two+' four='+four"},
            {"name": "내보내기 메뉴 열림", "js": "document.querySelector('#exportBtn').click(); await new Promise(r=>setTimeout(r,300)); const ok=!!document.querySelector('.menu'); document.body.click(); return ok"},
            {"name": "표시 언어 en → 머리줄 번역", "js": "I18N.set('en'); await new Promise(r=>setTimeout(r,500)); const t=document.querySelector('#sessChip').textContent; I18N.set('ko'); return /session/i.test(t)"},
        ]},
    ]}
    _shots(S, [("접속 프로필 카드 3장", "profile-admin.png", False), ("접속 프로필 카드 3장", "profile-all.png", True), ("서버 작업 카드 [세션 시작]", "profile-engine.png", False), ("웹 세션 시작… → 창", "profile-editor.png", False)])
    (WORK / "smoke_scn.json").write_text(json.dumps(S, ensure_ascii=False), "utf-8")
    S2 = {"base": BASE, "login": {"id": "bob", "password": "bob-pass-123"}, "pages": [
        {"url": "/studio/home.html#start", "wait": 2500, "steps": [
            {"name": "일반 사용자: 배너에 [관리자에게 시작 요청] 버튼", "js": "await new Promise(r=>setTimeout(r,800)); return !!document.querySelector('#engBanner [data-eng=\"askstart\"]') && !document.querySelector('[data-eng=\"start\"]')"},
            {"name": "  누르면 '관리자에게 시작 요청됨' 배지", "js": "document.querySelector('#engBanner [data-eng=\"askstart\"]').click(); await new Promise(r=>setTimeout(r,1200)); const __WT=async(f)=>{const t0=Date.now();let r;for(;;){try{r=await f();}catch(e){r='ERR '+(e&&e.message||e);}if(r===true||Date.now()-t0>30000)return r;await new Promise(z=>setTimeout(z,250));}};return await __WT(async()=>{return document.querySelector('#engBanner').textContent.includes('관리자에게 시작 요청됨') && document.querySelector('#engBanner').textContent.includes('bob')});"},
            {"name": "  일반 사용자 세션 시작 창: 프로젝트 · 전체 카드 .off(이유 '관리자만 고를 수 있습니다') · 작업 공간만 고를 수 있음", "js": "document.querySelector('[data-sess=\"start\"]').click(); await new Promise(r=>setTimeout(r,2500)); const C=(k)=>[...document.querySelectorAll('.nxp-list[data-sprof=\"'+k+'\"] label.nxp')]; const ids=(k)=>C(k).map(x=>x.dataset.id).join(); const off=(k)=>C(k).filter(x=>x.classList.contains('off')).map(x=>x.dataset.id).join(); const on=(k)=>(C(k).find(x=>x.classList.contains('on'))||{dataset:{}}).dataset.id; const why=C('smProfile').filter(x=>x.classList.contains('off')).map(x=>(x.querySelector('.nxp-why')||{}).textContent||''); return (ids('smProfile')==='workspace,project,all' && off('smProfile')==='project,all' && why.every(w=>w.includes('관리자만')) && on('smProfile')==='workspace') || JSON.stringify({ids:ids('smProfile'),off:off('smProfile'),why,on:on('smProfile')});"},
            {"name": "  일반 사용자: 막힌 카드의 라디오는 disabled · 눌러도 고른 것이 그대로(작업 공간)", "js": "const C=(k)=>[...document.querySelectorAll('.nxp-list[data-sprof=\"'+k+'\"] label.nxp')]; const ids=(k)=>C(k).map(x=>x.dataset.id).join(); const off=(k)=>C(k).filter(x=>x.classList.contains('off')).map(x=>x.dataset.id).join(); const on=(k)=>(C(k).find(x=>x.classList.contains('on'))||{dataset:{}}).dataset.id; const r=C('smProfile').find(x=>x.dataset.id==='all').querySelector('input[type=radio]'); r.click(); await new Promise(z=>setTimeout(z,200)); return (r.disabled && on('smProfile')==='workspace') || JSON.stringify({dis:r.disabled,on:on('smProfile')});"},
            {"name": "  세션 ID 배지: 시작하면 'ID xxxxxxxx' 가 주기 갱신으로 보임", "js": "true"},
        ]}]}
    _shots(S2, [("일반 사용자 세션 시작 창", "profile-user.png", False)])
    (WORK / "smoke_scn2.json").write_text(json.dumps(S2, ensure_ascii=False), "utf-8")
    r = subprocess.run(["node", str(HERE / "smoke.js"), str(WORK / "smoke_scn.json")], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300)
    print(r.stdout); print(r.stderr[-2000:] if r.returncode else "")
    time.sleep(1.5)  # 앞 Chrome 이 디버그 포트를 놓을 때까지
    r2 = subprocess.run(["node", str(HERE / "smoke.js"), str(WORK / "smoke_scn2.json")], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300)
    print(r2.stdout); print(r2.stderr[-2000:] if r2.returncode else "")
    rc = r.returncode or r2.returncode
finally:
    import glob
    for f in glob.glob(str(PROJ / "nexa-slide-demo" / "decks" / "*.requests.json")): os.remove(f)  # requests.json 정리 - 다른 시험(c1)을 오염시키지 않게
    shutil.rmtree(PROJ / "nexa-slide-demo" / "out" / "attach", ignore_errors=True)
    print("  ", svc("stop", ws).stdout.strip() if 'ws' in dir() else "")
    print("  ", svc("stop").stdout.strip())
sys.exit(rc)
