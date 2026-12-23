# -*- coding: utf-8 -*-
"""페이지 문서(kind = "page") 시험 - 숨김 스위치 · 만들기 · 저장 검사 · 종류별 편집기 이동 · page.html 편집(헤드리스 Chrome) · 두 창 관찰.
    python studio/tests/page_ui_test.py
- 실험 기능을 끈 작업 공간(page끔시험)과 켠 작업 공간(page시험 - nexa-slide.json "experimental": {"page": true})을 따로 만든다(포트 5667).
- 화면 단계는 smoke.js 시나리오(실제 입력 = CDP Input.insertText · dispatchKeyEvent). 판정은 상태 덤프 + 기대 값.
- 두 창(옛 판 위 다른 문단 저장)은 blocks 병합기(PG-080) 전이라 결과를 관찰만 한다(단언하지 않음 - 줄에 '관찰' 로 찍는다)."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

import testlock  # noqa: F401 - 이 PC 에서 시험은 한 번에 하나(고정 포트·임시 폴더·Chrome)
for _s in (sys.stdout, sys.stderr): _s.reconfigure(encoding="utf-8", errors="replace")
HERE = Path(__file__).resolve().parent
STUDIO = HERE.parent
sys.path.insert(0, str(STUDIO))
import tmpfiles  # noqa: E402
import officeutil  # noqa: E402
import srvwait  # noqa: E402

WORK = Path(os.environ.get("NEXA_TEST_DIR") or Path(tempfile.gettempdir()) / "nexa-slide-tests")
USER, PROJ, PORT = WORK / "user", WORK / "projects", 5667
B = f"http://127.0.0.1:{PORT}"
FAILS, NOTES = [], []
SRV_LOG = [None]  # 지금 떠 있는 시험 서버의 로그 파일(요청 줄 · 오류) - 시나리오가 시간을 넘기면 끝 20줄을 남긴다


def docx_open(pw, f, timeout=180):
    """docx_open_check.ps1(Word 로 열기) - NEXA_SLIDE_NO_OFFICE=1 이면 띄우지 않고 SKIP 줄 + 판정 불가(99)로 돌려준다(DR-P26 · 부르는 곳은 99 를 이미 '판정 불가'로 다룬다)."""
    if not officeutil.office_ok():
        officeutil.skip(f"Word 열기 {Path(f).name}")
        return subprocess.CompletedProcess([], 99, stdout='{"skip": "NO_OFFICE"}', stderr="")
    return subprocess.run([pw, "-NoProfile", "-File", str(HERE / "docx_open_check.ps1"), "-Docx", str(f)], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout)


def check(name, cond, extra=""):
    print(("OK  " if cond else "FAIL"), name, "" if cond else str(extra)[:600])
    if not cond:
        FAILS.append(name)


def env(ws):
    return {**os.environ, "NEXA_SLIDE_USER_DIR": str(USER), "NEXA_SLIDE_PROJECTS": str(PROJ), "PYTHONIOENCODING": "utf-8", "NEXA_SLIDE_WORKSPACE": str(ws)}


def call(method, url, body=None, timeout=None):
    rq = urllib.request.Request(B + url, data=None if body is None else json.dumps(body, ensure_ascii=False).encode(), method=method, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(rq, timeout=timeout or (240 if "pdf=1" in url or "/api/export/" in url or (body or {}).get("action") == "import" else 15)) as r:  # Word·Excel·Chrome 을 띄우는 호출은 처음 뜰 때 15초를 넘는다(간헐 시간 초과의 원인)
            return r.status, json.loads(r.read() or b"{}"), r.headers.get("X-Deck-Version")
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read() or b"{}"), None
        except ValueError:
            return e.code, {}, None


def workspace(name, experimental):
    ws = PROJ / name / "slides"
    if not (ws / "nexa-slide.json").is_file():
        subprocess.run([sys.executable, str(STUDIO / "init_workspace.py"), str(ws.parent), "--title", name, "--port", str(PORT)], env=env(ws), capture_output=True, text=True, encoding="utf-8")
    cfg = json.loads((ws / "nexa-slide.json").read_text(encoding="utf-8"))
    if experimental:
        cfg["experimental"] = {"page": True}
    else:
        cfg["experimental"] = {"page": False}  # 기본이 켬이라(RELEASED) 끈 상태는 명시한다
    (ws / "nexa-slide.json").write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")
    d = ws / "decks"
    d.mkdir(parents=True, exist_ok=True)
    for f in d.glob("*.json"):  # 시험 전용 작업 공간 - 지난 실행의 문서(추천 횟수 등)가 남지 않게
        f.unlink()
    for sub in (".history", ".trash"):  # 지난 실행의 백업·원장·휴지통도(같은 id 의 기록이 쌓여 50개가 차면 '기록 되돌리기'가 고친 판만 고른다 - 2026-11-29)
        shutil.rmtree(d / sub, ignore_errors=True)
    return ws


class Server:
    def __init__(self, ws):
        self.ws = ws
        e = {k: v for k, v in env(ws).items() if k != "NEXA_SLIDE_EXPERIMENTAL"}
        self.log = _srv_log_dir() / f"server-{ws.parent.name}-{int(time.time() * 1000)}.log"  # 서버 로그를 파일로(전에는 버림) - TIMEOUT 때 끝 20줄
        self.logf = open(self.log, "w", encoding="utf-8", errors="replace")
        SRV_LOG[0] = self.log
        if srvwait.port_busy(PORT):  # 남은 옛 서버(중단한 시험 등)가 포트를 쥐고 있으면 그 서버에 붙어 돌지 않게 바로 드러낸다
            raise SystemExit(f"FAIL 시험 포트 {PORT} 가 이미 쓰임 - 남은 서버가 있다(python studio/tests/test_cleanup.py --dry-run 으로 확인)")
        self.p = subprocess.Popen([sys.executable, str(STUDIO / "server.py"), "--workspace", str(ws), "--port", str(PORT)], env=e, cwd=str(ws), stdout=self.logf, stderr=subprocess.STDOUT)
        ok, why = srvwait.wait_up(self.p, B + "/api/decks")
        if not ok:
            raise SystemExit(f"FAIL 작업 공간 서버 시작 - {why} · 로그 {self.log}")

    def stop(self):
        self.p.terminate()
        try:
            self.p.wait(timeout=10)
        except subprocess.TimeoutExpired:
            self.p.kill()
        self.logf.close()


_SRV_DIR = []


def _srv_log_dir():
    """서버 로그 폴더 - 프로세스가 끝날 때 지운다(tmpfiles.process_dir)"""
    if not _SRV_DIR:
        _SRV_DIR.append(tmpfiles.process_dir("pgsrv"))
    return _SRV_DIR[0]


def _tail(path, n=20):
    try:
        return Path(path).read_text(encoding="utf-8", errors="replace").splitlines()[-n:]
    except (OSError, TypeError):
        return ["(서버 로그 없음)"]


def deck_file(ws, i):
    return json.loads((ws / "decks" / f"{i}.json").read_text(encoding="utf-8"))


def scenario(steps_pages, limit=None, name="page_scn"):
    """smoke.js 로 시나리오를 돌려 (줄들, 종료 코드). limit = 이 시나리오의 시간 상한(초 - smoke 기본 240초. 쪽이 많은 본 시나리오만 늘린다 · 단계 상한은 그대로).
    쪽이 여럿이면 쪽마다 걸린 초를 TIME 줄로 덧붙인다(판정 무관 - 시간을 넘기면 어느 쪽에서 썼는지 · 그때 서버 로그 끝 20줄도). smoke 출력을 받는 대로 읽어 시각을 잰다"""
    with tmpfiles.temp_dir("nx-page-") as d:
        f = Path(d) / f"{name}.json"
        f.write_text(json.dumps({"base": B, "pages": steps_pages, **({"timeout": limit} if limit else {})}, ensure_ascii=False), "utf-8")
        p = subprocess.Popen(["node", str(HERE / "smoke.js"), str(f)], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace")
        err = []
        th = threading.Thread(target=lambda: err.append(p.stderr.read()), daemon=True)  # stderr 파이프가 차서 node 가 서지 않게 따로 읽는다
        th.start()
        killer = threading.Timer(max(600, (limit or 0) + 120), p.kill)  # 전과 같은 바깥 상한
        killer.start()
        t0, out, rows, cur = time.time(), [], [], None
        try:
            for raw in p.stdout:
                l, now = raw.rstrip("\n"), time.time() - t0
                if l.startswith("== "):  # 쪽 시작(smoke: "== <url> (진입 n초)" - 이동 · 조용해짐까지 쓴 초를 앞으로 돌려 쪽 시작으로)
                    try:
                        ent = float(l.rsplit("(진입 ", 1)[1].split("초")[0])
                    except (IndexError, ValueError):
                        ent = 0.0
                    if cur:
                        rows.append((cur[0], now - ent - cur[1], ""))
                    cur = (l[3:].rsplit(" (진입", 1)[0], now - ent)
                elif l.startswith("## RESULT") and cur:
                    rows.append((cur[0], now - cur[1], "")); cur = None  # noqa: E702
                out.append(l)
            p.wait()
        finally:
            killer.cancel()
            th.join(5)
        total = time.time() - t0
    lines = [l for l in out if l.startswith(("OK", "FAIL"))]
    timeout = any(l.startswith("FAIL TIMEOUT") for l in lines) or p.returncode not in (0, 1)
    if cur:  # 시간을 넘겨(또는 죽어) 끝나지 않은 쪽
        rows.append((cur[0], total - cur[1], " ←멈춤"))
    if len(steps_pages) > 1:
        slow = sorted(rows, key=lambda r: -r[1])[:5]
        lines.append(f"TIME {name} 쪽 {len(rows)}/{len(steps_pages)} · 합계 {total:.1f}초(상한 {limit or 240}초) · 느린 쪽: " + " · ".join(f"{u.split('/')[-1]} {t:.1f}" for u, t, _ in slow))
        for k in range(0, len(rows), 6):
            lines.append(f"TIME {name} 쪽 {k + 1}~{min(k + 6, len(rows))}: " + " · ".join(f"{u.split('/')[-1]} {t:.1f}초{m}" for u, t, m in rows[k:k + 6]))
        if timeout:
            lines.append(f"TIME {name} 시간 초과 · 서버 로그 끝 20줄(rc {p.returncode}):")
            lines += [f"TIME | {x[:300]}" for x in _tail(SRV_LOG[0])]
            if err and err[0].strip():
                lines.append(f"TIME {name} node stderr: {err[0].strip()[-300:]}")
    return lines, p.returncode


# ---------------------------------------------------------------- 화면 시나리오 조각
# 첫 줄: 편집기 전역이 생길 때까지 기다린다(15초) - 없으면 사유를 돌려준다(새로 고침 직후 초기화가 늦은 것인지 · 서버가 페이지를 못 준 것인지 갈리게 - 판정 그대로).
# 전에는 바로 E.S 를 읽어 'Cannot read properties of undefined (reading S)' 만 남았다(bundle83 full 1회차 확대 ③).
H = ("const __pl=await until(async()=>!!(window.NexaPageEditor&&window.NexaPageEditor.S),15000);"
     "if(!__pl)return 'page not loaded '+JSON.stringify({rs:document.readyState,url:location.href,title:document.title,scripts:[...document.scripts].map(s=>(s.src||'').split('/').pop()).filter(Boolean).slice(0,12),body:(document.body&&document.body.innerText||'').slice(0,80)});"
     "const E=window.NexaPageEditor;const S=E.S;const idle=()=>until(async()=>(!S.dirty&&!S.saving&&document.querySelector('#status').textContent==='저장됨'),10000);"
     "const srv=async(id)=>(await (await fetch('/api/deck/'+id,{cache:'no-store'})).json());const bid=(k)=>S.deck.blocks[k].id;"
     "const el=(id)=>document.querySelector('#ed [data-id=\"'+id+'\"]');const tx=(b)=>(b.runs||[]).map(r=>r.t).join('');"
     "const D=()=>JSON.stringify({blocks:S.deck.blocks,caret:(E.ed.selection()||{}).f,status:document.querySelector('#status').textContent});")
INS = lambda t: [{"method": "Input.insertText", "params": {"text": t}, "wait": 40}]  # noqa: E731


def KEY(k, code, vk, mods=0, text=None):
    down = {"type": "keyDown" if text else "rawKeyDown", "key": k, "code": code, "windowsVirtualKeyCode": vk, "nativeVirtualKeyCode": vk, "modifiers": mods}
    if text:
        down["text"] = text
    return [{"method": "Input.dispatchKeyEvent", "params": down, "wait": 20},
            {"method": "Input.dispatchKeyEvent", "params": {"type": "keyUp", "key": k, "code": code, "windowsVirtualKeyCode": vk, "nativeVirtualKeyCode": vk, "modifiers": mods}, "wait": 80}]


def step(name, js, pre=None, cdp=None, **kw):
    s = {"name": name, "js": js, **kw}
    if pre is not None:
        s["pre"] = H + pre + " return true;"
    if cdp:
        s["cdp"] = cdp
    return s


def page_steps(pid):
    """page.html 편집 - pid 는 새로 만든 페이지 문서(b01 제목 · b02 빈 본문)"""
    return [
        step("편집 - 본문에 글 치기 → 0.7초 뒤 저장됨 · 서버 파일의 runs",
             H + "await idle();const f=await srv('" + pid + "');const b=f.blocks.find(x=>x.id===bid(1));return tx(b)==='안녕하세요 페이지' || D();",
             pre="E.ed.focus();E.ed.select({id:bid(1),off:0});", cdp=INS("안녕하세요 페이지"), wait=200),
        step("편집 - 굵게 단추 → runs 의 b · 화면 span 굵기 700",
             H + "await idle();const b=S.deck.blocks[1];const r=b.runs.find(x=>x.b);const sp=[...el(b.id).querySelectorAll('span')].find(s=>s.textContent==='안녕');"
                 "return r&&r.t==='안녕'&&sp&&getComputedStyle(sp).fontWeight>=700 || D();",
             pre="E.ed.select({id:bid(1),off:0},{id:bid(1),off:2});document.querySelector('[data-mark=b]').click();"),
        step("편집 - 글자색·형광펜 단추(서식 막대의 공용 단추를 실제 클릭 순서로 → 공용 색 창 · ea0091e) → 표준 색 #c00000 · #ffd400 → runs 의 c·hl · 화면 색",
             H + "await idle();const b=S.deck.blocks[1];const r=b.runs.find(x=>x.t==='페이지');const sp=[...el(b.id).querySelectorAll('span')].find(s=>s.textContent==='페이지');"
                 "return r&&r.c==='#c00000'&&r.hl==='#ffd400'&&sp&&getComputedStyle(sp).color==='rgb(192, 0, 0)'&&getComputedStyle(sp).backgroundColor==='rgb(255, 212, 0)' || D()+JSON.stringify([r,sp&&[getComputedStyle(sp).color,getComputedStyle(sp).backgroundColor]]);",
             pre="const realClick=(b)=>{b.dispatchEvent(new MouseEvent('mousedown',{bubbles:true,cancelable:true,button:0,detail:1}));b.dispatchEvent(new MouseEvent('mouseup',{bubbles:true,cancelable:true,button:0,detail:1}));b.dispatchEvent(new MouseEvent('click',{bubbles:true,cancelable:true,button:0,detail:1}));};const nc=async(k,v)=>{E.ed.select({id:bid(1),off:6},{id:bid(1),off:9});realClick(document.querySelector('#fmtMarks [data-mark='+k+']'));await until(()=>document.querySelector('.menu.nx-color'),2000);const b=document.querySelector('.menu.nx-color [data-nc=\"'+v+'\"]');b.dispatchEvent(new MouseEvent('mousedown',{bubbles:true,cancelable:true}));b.click();await new Promise(r=>setTimeout(r,150));};await nc('c','#c00000');await nc('hl','#ffd400');"),
        step("편집 - 스타일 '제목 1'(h1) → block.style · 글자 크기 20pt(26.7px) 상당",
             H + "await idle();const b=S.deck.blocks[1];const fs=parseFloat(getComputedStyle(el(b.id)).fontSize);return b.style==='h1'&&Math.abs(fs-26.67)<1.5 || D()+' fontSize='+fs;",
             pre="E.ed.select({id:bid(1),off:1});const s=document.querySelector('#selStyle');s.value='h1';s.dispatchEvent(new Event('change',{bubbles:true}));"),
        step("편집 - 가운데 정렬 단추 → block.align · text-align",
             H + "await idle();const b=S.deck.blocks[1];return b.align==='center'&&getComputedStyle(el(b.id)).textAlign==='center' || D();",
             pre="E.ed.select({id:bid(1),off:1});document.querySelector('[data-align=center]').click();"),
        step("목록 - 번호 매기기 두 문단 → 머리 기호 1. 2. · Tab → a. · Shift+Tab → 1. 2.",
             H + "await idle();const ids=[S.deck.blocks[2].id,S.deck.blocks[3].id];const m1=ids.map(i=>el(i).dataset.marker);"
                 "E.ed.select({id:ids[1],off:0});document.querySelector('#ed').dispatchEvent(new KeyboardEvent('keydown',{key:'Tab',bubbles:true,cancelable:true}));await new Promise(r=>setTimeout(r,80));const m2=ids.map(i=>el(i).dataset.marker);"
                 "document.querySelector('#ed').dispatchEvent(new KeyboardEvent('keydown',{key:'Tab',shiftKey:true,bubbles:true,cancelable:true}));await new Promise(r=>setTimeout(r,80));const m3=ids.map(i=>el(i).dataset.marker);"
                 "return m1.join()==='1.,2.'&&m2.join()==='1.,a.'&&m3.join()==='1.,2.' || JSON.stringify({m1,m2,m3,lv:S.deck.blocks.slice(2,4).map(b=>b.list)});",
             pre="E.ed.select({id:bid(1),off:tx(S.deck.blocks[1]).length});", cdp=KEY("Enter", "Enter", 13, text="\r") + INS("첫째") + KEY("Enter", "Enter", 13, text="\r") + INS("둘째")
             + [{"method": "Runtime.evaluate", "params": {"expression": "(()=>{const S=NexaPageEditor.S;const a=S.deck.blocks[2].id,b=S.deck.blocks[3].id;NexaPageEditor.ed.select({id:a,off:0},{id:b,off:2});document.querySelector('[data-list=number]').click();})()"}, "wait": 120}]),
        step("목록 - 빈 목록 문단에서 Enter → 목록이 풀림(list 없음)",
             H + "await new Promise(r=>setTimeout(r,150));const b=S.deck.blocks[4];return b&&!b.list&&tx(b)==='' || D();",
             pre="const id=S.deck.blocks[3].id;E.ed.select({id,off:tx(S.deck.blocks[3]).length});", cdp=KEY("Enter", "Enter", 13, text="\r") + KEY("Enter", "Enter", 13, text="\r")),
        step("쪽 나누기 - Ctrl+Enter → break 블록(kind page) + 새 빈 문단",
             H + "await new Promise(r=>setTimeout(r,150));const k=S.deck.blocks.findIndex(b=>b.type==='break');return k>0&&S.deck.blocks[k].kind==='page'&&S.deck.blocks[k+1]&&S.deck.blocks[k+1].type==='p' || D();",
             pre="const b=S.deck.blocks[S.deck.blocks.length-1];E.ed.select({id:b.id,off:0});", cdp=KEY("Enter", "Enter", 13, mods=2)),
        step("실행 취소 - 이어 친 글(abc)은 한 묶음 · 다시 실행",
             H + "await new Promise(r=>setTimeout(r,100));const b0=tx(S.deck.blocks[S.deck.blocks.length-1]);E.undo();await new Promise(r=>setTimeout(r,80));const b1=tx(S.deck.blocks[S.deck.blocks.length-1]);E.redo();await new Promise(r=>setTimeout(r,80));const b2=tx(S.deck.blocks[S.deck.blocks.length-1]);"
                 "return b0==='abc'&&b1===''&&b2==='abc' || JSON.stringify({b0,b1,b2});",
             pre="const b=S.deck.blocks[S.deck.blocks.length-1];E.ed.select({id:b.id,off:0});", cdp=INS("a") + INS("b") + INS("c")),
        step("저장 - 다 저장된 뒤 서버 파일 = 화면 문서(blocks)",
             H + "await idle();const f=await srv('" + pid + "');return JSON.stringify(f.blocks)===JSON.stringify(S.deck.blocks) || JSON.stringify({srv:f.blocks.length,scr:S.deck.blocks.length});"),
    ]


PS = "const q=(s)=>document.querySelector(s);const setv=(id,v)=>{const e=q(id);e.value=v;e.dispatchEvent(new Event('change',{bubbles:true}));};"


def token_steps():
    """템플릿 토큰(tokens.json)의 글꼴·색 - 제목 1(h1 = font title → 토큰 heading)의 글꼴 · 글자색 단추가 아닌 accent 토큰 값"""
    return [step("토큰 - 제목 1 문단의 글꼴 = tokens.json fonts.heading.css 의 첫 글꼴 · 토큰 accent 는 primary 값(기본 #c8553d 아님)",
                 H + "const t=await (await fetch('tokens.json',{cache:'no-store'})).json();const h=S.deck.blocks.find(b=>b.style==='h1');if(!h)return 'h1 없음';"
                     "const ff=getComputedStyle(el(h.id)).fontFamily;const want=((t.fonts||{}).heading||{}).css||'';const first=want.split(',')[0].replace(/[\"']/g,'').trim();"
                     "const prim=(t.colors||{}).primary||'';return !!first&&ff.replace(/[\"']/g,'').includes(first)&&prim&&prim.toLowerCase()!=='#c8553d' || JSON.stringify({ff,want,prim});")]


def setup_steps(pid):
    """쪽 설정 대화 상자 - A4 가로 · 여백 30/30/20/20 · 머리말 오른쪽 · 쪽 번호 아래 가운데"""
    return [
        step("쪽 설정 - A4 가로·여백 30/30/20/20·머리말 '문서 머리'(오른쪽)·쪽 번호 아래 가운데 → #paper 297mm · 서버 page · #pgHeader",
             H + PS + "q('[data-act=setup]').click();await until(async()=>q('#psOk'),3000);setv('#psSize','A4');setv('#psOrient','landscape');setv('#psMt',30);setv('#psMb',30);setv('#psMl',20);setv('#psMr',20);"
                      "q('#psHeader').value='문서 머리';setv('#psHeaderAlign','right');setv('#psNum','footer-center');q('#psOk').click();await idle();"
                      "const w=q('#paper').getBoundingClientRect().width/(96/25.4);const f=await srv('" + pid + "');const pg=f.page;"
                      "return !q('#psOk')&&Math.abs(w-297)<3&&pg.orient==='landscape'&&pg.margin.t===30&&pg.margin.b===30&&pg.margin.l===20&&pg.margin.r===20&&pg.header.blocks[0].align==='right'"
                      "&&pg.number.show===true&&pg.number.pos==='footer-center'&&/문서 머리/.test(q('#pgHeader').textContent) || JSON.stringify({w,page:pg,head:q('#pgHeader').textContent,open:!!q('#psOk')});"),
        step("쪽 설정 - 여백이 지나치게 크면(왼쪽·오른쪽 100) 오류 글이 뜨고 닫히지 않음 · Esc 로 닫힘",
             H + PS + "q('[data-act=setup]').click();await until(async()=>q('#psOk'),3000);setv('#psMl',100);setv('#psMr',100);setv('#psOrient','portrait');q('#psOk').click();await new Promise(r=>setTimeout(r,150));"
                      "const err=q('#psErr').textContent,open=!!q('#psOk');document.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true}));await new Promise(r=>setTimeout(r,150));"
                      "return /여백/.test(err)&&open&&!q('#psOk')&&S.deck.page.orient==='landscape' || JSON.stringify({err,open,after:!!q('#psOk'),orient:S.deck.page.orient});"),
        step("쪽 설정 - 실행 취소로 되돌아감(세로) · 다시 실행(가로)",
             H + "E.undo();await new Promise(r=>setTimeout(r,120));const a=S.deck.page.orient;E.redo();await new Promise(r=>setTimeout(r,120));const b=S.deck.page.orient;await idle();"
                 "return a!=='landscape'&&b==='landscape' || JSON.stringify({a,b});"),
    ]


def table_steps(pid):
    """표 - 넣기(prompt 2×3) · 칸 안 편집 · Tab · 칸 안 서식 · 칸 안 목록 막음 · 오른쪽 클릭 메뉴 · 실행 취소 · 칸 안 한글 조합"""
    T = "const tb=()=>S.deck.blocks.find(b=>b.type==='table');const cells=()=>[...document.querySelectorAll('#ed .pg-cell')];const ctext=(c)=>((c.blocks||[])[0]&&(c.blocks[0].runs||[]).map(r=>r.t).join(''))||'';"
    menu = lambda label, cell="#ed table td,#ed table th": ("{const td=document.querySelector('" + cell + "');td.dispatchEvent(new MouseEvent('contextmenu',{bubbles:true,cancelable:true,clientX:200,clientY:200}));"  # noqa: E731
                          "await until(async()=>document.querySelector('.menu'),2000);const fd=()=>[...document.querySelectorAll('.menu button')].find(b=>b.textContent.includes('" + label + "')&&!b.dataset.sub);let mb=fd();if(!mb){const n=document.querySelectorAll('.menu button[data-sub]').length;for(let i=0;i<n&&!mb;i++){const sb=document.querySelectorAll('.menu button[data-sub]')[i];if(!sb)break;sb.click();await new Promise(r=>setTimeout(r,120));mb=fd();if(!mb){const bk=[...document.querySelectorAll('.menu button')].find(b=>/^‹/.test(b.textContent.trim()));if(bk){bk.click();await new Promise(r=>setTimeout(r,120));}}}}if(!mb)return 'no menu item " + label + "';mb.click();await new Promise(r=>setTimeout(r,150));}")
    return [
        step("표 - [표] → '2×3' → table 블록(행 2·열 3·첫 행 머리글)",
             H + T + "window.prompt=()=>'2×3';E.ed.select({id:bid(1),off:0});document.querySelector('[data-act=table]').click();await new Promise(r=>setTimeout(r,250));[...document.querySelectorAll('.menu button')].find(b=>b.textContent.trim().startsWith('크기 직접 입력')).click();await new Promise(r=>setTimeout(r,200));const t=tb();"
                     "return t&&t.rows.length===2&&t.cols.length===3&&t.rows.every(r=>r.cells.length===3)&&t.rows[0].head===true || D();"),
        step("표 - 첫 칸에 글 치기 → 그 칸 runs · 표 요소가 다시 만들어지지 않음 · 본문 문단은 그대로 · 실행 취소 기록 1개만 늘어남",
             H + T + "await idle();const t=tb();const c=t.rows[0].cells[0];return window.__tblEl===document.querySelector('#ed table')&&ctext(c)==='칸글'&&tx(S.deck.blocks[1])===window.__b1&&S.undo.length-window.__u<=1 "
                     "|| JSON.stringify({same:window.__tblEl===document.querySelector('#ed table'),cell:ctext(c),b1:[tx(S.deck.blocks[1]),window.__b1],undo:[window.__u,S.undo.length]});",
             pre=T + "window.__tblEl=document.querySelector('#ed table');window.__b1=tx(S.deck.blocks[1]);window.__u=S.undo.length;cells()[0].focus();", cdp=INS("칸") + INS("글"), wait=200),
        step("표 - Tab → 다음 칸으로 초점",
             H + T + "await new Promise(r=>setTimeout(r,120));return document.activeElement===cells()[1] || JSON.stringify({active:document.activeElement&&document.activeElement.className,idx:cells().indexOf(document.activeElement)});",
             pre=T + "cells()[0].focus();", cdp=KEY("Tab", "Tab", 9)),
        step("표 - 칸 안에서 굵게 단추 → 그 칸 runs 의 b",
             H + T + "await idle();const c=tb().rows[0].cells[1];return (c.blocks[0].runs||[]).some(r=>r.b&&r.t==='굵게') || JSON.stringify(c.blocks);",
             pre=T + "cells()[1].focus();", cdp=INS("굵게") + [{"method": "Runtime.evaluate", "params": {"expression": "(()=>{const h=[...document.querySelectorAll('#ed .pg-cell')][1];const sel=getSelection();sel.selectAllChildren(h.querySelector('[data-id]')||h);document.dispatchEvent(new Event('selectionchange'));})()"}, "wait": 120},
                                                              {"method": "Runtime.evaluate", "params": {"expression": "document.querySelector('[data-mark=b]').click()"}, "wait": 150}]),
        step("표 - 칸 안에서 목록 단추 → '표 칸 안에서는 아직' 토스트 · 목록 안 생김",
             H + T + "await new Promise(r=>setTimeout(r,150));const t=document.querySelector('#toast').textContent;return /표 칸 안에서는 아직/.test(t)&&!S.deck.blocks.some(b=>b.list&&b.type==='table') || t;",
             pre=T + "cells()[1].focus();", cdp=[{"method": "Runtime.evaluate", "params": {"expression": "document.querySelector('[data-list=bullet]').click()"}, "wait": 120}]),
        step("표 - 오른쪽 클릭 메뉴: 아래에 행 넣기(행 3) · 오른쪽에 열 넣기(열 4, 모든 행 4칸) · 행 지우기(행 2) · 머리글 행 끄기",
             H + T + menu("아래에 행 넣기") + "const r3=tb().rows.length;" + menu("오른쪽에 열 넣기") + "const c4=tb().cols.length,all4=tb().rows.every(r=>r.cells.length===4);" + menu("행 지우기", "#ed table tr:last-child td") + "const r2=tb().rows.length;"
                     + menu("머리글 행") + "const head=!!tb().rows[0].head;return r3===3&&c4===4&&all4&&r2===2&&!head || JSON.stringify({r3,c4,all4,r2,head});"),
        step("표 - 칸 안 한글 조합 '한' 이 한 번만",
             H + T + "await idle();const c=tb().rows[1].cells[0];const t=ctext(c);return t==='한' || JSON.stringify(c.blocks);",
             pre=T + "document.querySelector('#ed table tr:nth-child(2) .pg-cell').focus();", cdp=[{"method": "Input.imeSetComposition", "params": {"text": x, "selectionStart": len(x), "selectionEnd": len(x)}, "wait": 30} for x in ("ㅎ", "하", "한")] + INS("한"), wait=200),
        step("표 - 표 지우기 → blocks 에서 사라지고 문단이 남음 · 실행 취소로 되돌아옴",
             H + T + menu("표 지우기") + "const gone=!tb(),paras=S.deck.blocks.filter(b=>b.type==='p').length;E.undo();await new Promise(r=>setTimeout(r,150));const back=!!tb();await idle();"
                     "return gone&&paras>=1&&back || JSON.stringify({gone,paras,back});"),
    ]


def export_steps(pid):
    W = ("if(!window.__of){window.__of=window.fetch.bind(window);window.__reqs=[];window.fetch=async(u,o={})=>{const r=await window.__of(u,o);if(String(u).includes('/api/export/')){const c=r.clone();"
         "window.__reqs.push({u:String(u),st:r.status,j:await c.json().catch(()=>null)});}return r;};}")
    return [
        step("내보내기 ▾ - 'Word 문서 (.docx)' → POST /api/export 200 · url .docx · 내려받기 링크",
             W + "window.__reqs.length=0;document.querySelector('#btnExport').click();await until(async()=>document.querySelector('.menu'),2000);[...document.querySelectorAll('.menu button')].find(b=>/docx/.test(b.textContent)).click();"
                 "await until(async()=>window.__reqs.length,15000);const r=window.__reqs[0];return r&&r.st===200&&r.j&&r.j.ok&&/\\.docx(\\?|$)/.test(r.j.url) || JSON.stringify(window.__reqs);"),
        step("내보내기 ▾ - 'PDF (Word 로 변환)' → 200(Word 있음, method word) 또는 501(needPrint)",
             W + "window.__reqs.length=0;document.querySelector('#btnExport').click();await until(async()=>document.querySelector('.menu'),2000);[...document.querySelectorAll('.menu button')].find(b=>/PDF/.test(b.textContent)).click();"
                 "await until(async()=>window.__reqs.length,120000);const r=window.__reqs[0];return r&&((r.st===200&&r.j&&r.j.ok&&/\\.pdf(\\?|$)/.test(r.j.url))||r.st===501) || JSON.stringify(window.__reqs);", timeout=150000),
    ]


IMG = ("const imgs=()=>S.deck.blocks.filter(b=>b.type==='image');"
       "const put=async(name,type,w,h)=>{let blob;if(type.startsWith('image/')){const c=document.createElement('canvas');c.width=w;c.height=h;const g=c.getContext('2d');g.fillStyle='#c8553d';g.fillRect(0,0,w,h);"
       "blob=await new Promise(r=>c.toBlob(r,type));}else blob=new Blob(['글'],{type});const dt=new DataTransfer();dt.items.add(new File([blob],name,{type}));const inp=document.querySelector('#inImage');inp.files=dt.files;"
       "inp.dispatchEvent(new Event('change',{bubbles:true}));};")


def image_steps(pid):
    """그림 - 넣기(png) · 고르기(.sel)·Delete · 오른쪽 클릭 메뉴(크게·왼쪽·설명) · png·jpg·gif 아닌 형식 거절"""
    return [
        step("그림 - 파일 넣기(png 800×400) → image 블록(src · w ≤ 본문 너비) · 서버 파일",
             H + IMG + "const n0=imgs().length;E.ed.select({id:bid(1),off:0});await put('그림.png','image/png',800,400);await until(async()=>imgs().length>n0,8000);await idle();"
                       "const b=imgs()[imgs().length-1];const f=await srv('" + pid + "');const fb=f.blocks.find(x=>x.id===(b&&b.id));"
                       "return b&&b.src&&b.w>0&&b.w<=S.box.cw+0.5&&fb&&fb.src===b.src || JSON.stringify({b,cw:S.box.cw,srv:fb});"),
        step("그림 - 누르면 .sel · Delete 로 지움",
             H + IMG + "const b=imgs()[imgs().length-1];const ie=document.querySelector('#ed > [data-id='+JSON.stringify(b.id)+']');ie.dispatchEvent(new MouseEvent('mousedown',{bubbles:true}));await new Promise(r=>setTimeout(r,80));"
                       "const sel=ie.classList.contains('sel');document.querySelector('#ed').dispatchEvent(new KeyboardEvent('keydown',{key:'Delete',bubbles:true,cancelable:true}));"
                       "document.dispatchEvent(new KeyboardEvent('keydown',{key:'Delete',bubbles:true,cancelable:true}));await new Promise(r=>setTimeout(r,150));"
                       "return sel&&!S.deck.blocks.some(x=>x.id===b.id) || JSON.stringify({sel,still:S.deck.blocks.some(x=>x.id===b.id)});"),
        step("그림 - 오른쪽 클릭 메뉴: 크게(+25%) · 왼쪽 · 설명(캡션)",
             H + IMG + "await put('둘.png','image/png',200,100);await until(async()=>imgs().length,8000);const b=imgs()[imgs().length-1];const w0=b.w;"
                       "const ctx=async(label)=>{const ie=document.querySelector('#ed > [data-id='+JSON.stringify(b.id)+']');ie.dispatchEvent(new MouseEvent('contextmenu',{bubbles:true,cancelable:true,clientX:300,clientY:300}));"
                       "await until(async()=>document.querySelector('.menu'),2000);const mb=[...document.querySelectorAll('.menu button')].find(x=>x.textContent.includes(label));if(!mb)return false;mb.click();await new Promise(r=>setTimeout(r,150));return true;};"
                       "window.prompt=()=>'그림 설명 시험';const a=await ctx('크게'),c=await ctx('왼쪽'),d=await ctx('설명');await idle();const x=S.deck.blocks.find(y=>y.id===b.id);"
                       "return a&&c&&d&&x.w>w0&&x.align==='left'&&x.caption==='그림 설명 시험' || JSON.stringify({a,c,d,w0,x});"),
        step("그림 - png·jpg·gif 아닌 형식(svg·글)은 거절 토스트 · 블록이 늘지 않음",
             H + IMG + "await new Promise(r=>setTimeout(r,800));const n0=imgs().length;await put('a.txt','text/plain');await new Promise(r=>setTimeout(r,600));const t1=document.querySelector('#toast').textContent;"
                       "return imgs().length===n0&&t1.length>0 || JSON.stringify({n0,n:imgs().length,toast:t1});"),
    ]


# 서식·링크·찾기 시험 문서 - f1 "첫 문단 글" · f2 "둘째 " + 굵은 "문단" + " 끝" · f3 "셋째 문단" · 표(칸에 "문단")
FMT_DOC = {"id": "pgfmt", "title": "서식 시험", "kind": "page", "slides": [], "blocks": [
    {"id": "f1", "type": "p", "runs": [{"t": "첫 문단 글"}]},
    {"id": "f2", "type": "p", "runs": [{"t": "둘째 "}, {"t": "문단", "b": True}, {"t": " 끝"}]},
    {"id": "f3", "type": "p", "runs": [{"t": "셋째 문단"}]},
    {"id": "ft", "type": "table", "cols": [40, 40], "rows": [{"id": "fr1", "cells": [{"id": "fc1", "blocks": [{"id": "fp1", "type": "p", "runs": [{"t": "칸 문단"}]}]},
                                                                                {"id": "fc2", "blocks": [{"id": "fp2", "type": "p", "runs": [{"t": "칸"}]}]}]}]},
    {"id": "f4", "type": "p", "runs": [{"t": "끝"}]}]}
MRG_DOC = {"id": "pgmrg", "title": "합치기 시험", "kind": "page", "slides": [], "blocks": [
    {"id": "m0", "type": "p", "runs": [{"t": "표"}]},
    {"id": "mt", "type": "table", "cols": [30, 30, 30], "rows": [
        {"id": f"mr{r}", "cells": [{"id": f"mc{r}{c}", "blocks": [{"id": f"mp{r}{c}", "type": "p", "runs": [{"t": f"{r}{c}"}]}]} for c in range(3)]} for r in range(3)]},
    {"id": "m9", "type": "p", "runs": [{"t": "끝"}]}]}
B_ = "const blk=(id)=>S.deck.blocks.find(b=>b.id===id);const chg=(id,v)=>{const e=document.querySelector(id);e.value=v;e.dispatchEvent(new Event('change',{bubbles:true}));};"


def fmt_steps():
    return [
        step("문단 음영 [▨] → block.fill #e6e6e6 · 화면 배경 rgb(230, 230, 230) · 다시 누르면 꺼짐 · 한 번 더 눌러 켜 둠(DOCX 확인용)",
             H + B_ + "const sh=document.querySelector('[data-act=shade]');if(!sh)return 'no shade button';E.ed.select({id:'f3',off:1});sh.click();await new Promise(r=>setTimeout(r,150));"
                      "const on=blk('f3').fill,bg=getComputedStyle(el('f3')).backgroundColor,cls=sh.classList.contains('on');E.ed.select({id:'f3',off:1});sh.click();await new Promise(r=>setTimeout(r,150));"
                      "const off=blk('f3').fill,bg2=getComputedStyle(el('f3')).backgroundColor;E.ed.select({id:'f3',off:1});sh.click();await new Promise(r=>setTimeout(r,150));await idle();"
                      "return on==='#e6e6e6'&&bg==='rgb(230, 230, 230)'&&cls&&!off&&/rgba\\(0, 0, 0, 0\\)|transparent/.test(bg2)&&blk('f3').fill==='#e6e6e6' || JSON.stringify({on,bg,cls,off,bg2,last:blk('f3').fill});"),
        step("줄 간격 2 → block.line 2 · 화면 line-height = 글자 크기의 2배",
             H + B_ + "E.ed.select({id:'f1',off:1});chg('#selLine','2');await new Promise(r=>setTimeout(r,120));const e=el('f1'),cs=getComputedStyle(e);const lh=parseFloat(cs.lineHeight),fs=parseFloat(cs.fontSize);"
                      "return blk('f1').line===2&&Math.abs(lh-2*fs)<1.5 || JSON.stringify({line:blk('f1').line,lh,fs});"),
        step("글꼴 고정폭(mono) → runs font mono · 화면 font-family 가 고정폭",
             H + B_ + "E.ed.select({id:'f1',off:0},{id:'f1',off:2});chg('#selFont','mono');await new Promise(r=>setTimeout(r,120));const r=blk('f1').runs.find(x=>x.font==='mono');"
                      "const sp=[...el('f1').querySelectorAll('span')].find(x=>x.textContent===(r&&r.t));return r&&r.t==='첫 '&&sp&&/consolas|mono/i.test(getComputedStyle(sp).fontFamily) || JSON.stringify({runs:blk('f1').runs,ff:sp&&getComputedStyle(sp).fontFamily});"),
        step("글꼴 목록(ffdb3d2 · 시트와 같은 공용 목록) - 빈 값 '글꼴' · body · heading · mono 역할 3개(d3ba579 heading 통일) · 구분선 option[disabled] · 글꼴 이름(Noto Sans KR)",
             H + B_ + "const s=document.querySelector('#selFont');const o=[...s.options];const v=o.map(x=>x.value);const lb=(k)=>(o.find(x=>x.value===k)||{}).textContent;"
                      "return v[0]===''&&lb('')==='글꼴'&&lb('body')==='본문 글꼴'&&lb('heading')==='제목 글꼴'&&lb('mono')==='고정폭 글꼴'&&o.some(x=>x.disabled)&&v.includes('Noto Sans KR') || JSON.stringify({v:v.slice(0,20),dis:o.filter(x=>x.disabled).length});"),
        step("  글꼴 이름(Noto Sans KR)을 고르면 run.font = 그 이름 · 화면 font-family 가 그 이름으로 시작하고 뒤에 본문 스택 · 실행 취소",
             H + B_ + "E.ed.select({id:'f1',off:0},{id:'f1',off:2});chg('#selFont','Noto Sans KR');await new Promise(r=>setTimeout(r,150));const r=blk('f1').runs.find(x=>x.font==='Noto Sans KR');"
                      "const sp=r&&[...el('f1').querySelectorAll('span')].find(x=>x.textContent===r.t);const ff=sp?getComputedStyle(sp).fontFamily:'';E.undo();await new Promise(r=>setTimeout(r,200));"
                      "return !!r&&/^[\"']?Noto Sans KR[\"']?\\s*,/.test(ff)&&ff.split(',').length>1&&!blk('f1').runs.some(x=>x.font==='Noto Sans KR') || JSON.stringify({runs:blk('f1').runs,ff});"),
        step("  목록에 없는 글꼴('휴먼명조')이 든 글자를 고르면 그 이름이 목록에 생기고 #selFont.value = 그 이름 · 실행 취소",
             H + B_ + "E.ed.select({id:'f1',off:0},{id:'f1',off:2});E.ed.setMark('font','휴먼명조');await new Promise(r=>setTimeout(r,150));E.ed.select({id:'f1',off:1});await new Promise(r=>setTimeout(r,250));"
                      "const s=document.querySelector('#selFont');const v=s.value,has=[...s.options].some(x=>x.value==='휴먼명조'),r=blk('f1').runs.find(x=>x.font==='휴먼명조');E.undo();await new Promise(r=>setTimeout(r,200));"
                      "return !!r&&v==='휴먼명조'&&has || JSON.stringify({v,has,runs:blk('f1').runs});"),
        step("링크 - 고른 글에 https://example.com → runs link · 화면 .nt-link",
             H + B_ + "E.ed.select({id:'f3',off:0},{id:'f3',off:2});window.prompt=()=>'https://example.com';document.querySelector('[data-act=link]').click();await new Promise(r=>setTimeout(r,120));"
                      "const r=blk('f3').runs.find(x=>x.link);return r&&r.link==='https://example.com'&&r.t==='셋째'&&!!el('f3').querySelector('.nt-link') || JSON.stringify(blk('f3').runs);"),
        step("링크 - javascript: 는 거절 토스트 · 빈 값이면 링크 풀림 · 선택이 없으면 '먼저 고르세요'",
             H + B_ + "E.ed.select({id:'f3',off:0},{id:'f3',off:2});window.prompt=()=>'javascript:alert(1)';document.querySelector('[data-act=link]').click();await new Promise(r=>setTimeout(r,120));const t1=document.querySelector('#toast').textContent,still=blk('f3').runs.some(x=>x.link==='https://example.com');"
                      "window.prompt=()=>'';E.ed.select({id:'f3',off:0},{id:'f3',off:2});document.querySelector('[data-act=link]').click();await new Promise(r=>setTimeout(r,120));const gone=!blk('f3').runs.some(x=>x.link);"
                      "E.ed.select({id:'f3',off:1});document.querySelector('[data-act=link]').click();await new Promise(r=>setTimeout(r,120));const t2=document.querySelector('#toast').textContent;"
                      "return /http/.test(t1)&&still&&gone&&/먼저 고르세요/.test(t2) || JSON.stringify({t1,still,gone,t2});"),
        step("찾기 - '문단' 다음 2번 → '2 / n' · 그 자리 선택 / 바꾸기 1건 → 그 자리만 '단락'(굵은 글 안이면 굵게 유지)",
             H + B_ + "document.querySelector('[data-act=find]').click();await until(async()=>getComputedStyle(document.querySelector('#findBox')).display!=='none',2000);const f=document.querySelector('#fbFind');f.value='문단';f.dispatchEvent(new Event('input',{bubbles:true}));"
                      "document.querySelector('#fbNext').click();document.querySelector('#fbNext').click();await new Promise(r=>setTimeout(r,120));const info=document.querySelector('#fbMsg').textContent;const sel=E.ed.selection();"
                      "document.querySelector('#fbRep').value='단락';document.querySelector('#fbOne').click();await new Promise(r=>setTimeout(r,150));const f2=blk('f2').runs;"
                      "return /^2 \\/ \\d+$/.test(info)&&sel&&sel.f.id==='f2'&&tx(blk('f2'))==='둘째 단락 끝'&&f2.some(x=>x.b&&x.t==='단락')&&tx(blk('f1'))==='첫 문단 글' || JSON.stringify({info,sel,f1:tx(blk('f1')),f2});"),
        step("찾기 - 모두 바꾸기 → 본문+표 칸 수 합계('3곳을 바꿨습니다') · 실행 취소 1번에 모두 되돌아감 · Esc 로 닫힘",
             H + B_ + "const f=document.querySelector('#fbFind');f.value='문단';f.dispatchEvent(new Event('input',{bubbles:true}));document.querySelector('#fbRep').value='段';const u0=S.undo.length;document.querySelector('#fbAll').click();await new Promise(r=>setTimeout(r,150));"
                      "const info=document.querySelector('#fbMsg').textContent;const cell=blk('ft').rows[0].cells[0].blocks[0].runs.map(r=>r.t).join('');const after=[tx(blk('f1')),tx(blk('f3')),cell];E.undo();await new Promise(r=>setTimeout(r,150));"
                      "const back=[tx(blk('f1')),tx(blk('f3')),blk('ft').rows[0].cells[0].blocks[0].runs.map(r=>r.t).join('')];document.querySelector('#fbFind').dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true}));await new Promise(r=>setTimeout(r,100));"
                      "const closed=getComputedStyle(document.querySelector('#findBox')).display==='none';"
                      "return /^3곳을 바꿨습니다$/.test(info)&&after.join('|')==='첫 段 글|셋째 段|칸 段'&&back.join('|')==='첫 문단 글|셋째 문단|칸 문단'&&closed || JSON.stringify({info,after,back,closed,u0,u:S.undo.length});"),
    ]


def ruby_steps():
    return [
        step("윗주 - '글' 에 윗주 'S' → runs ruby · block.line 2 · 화면 data-ruby 와 ::before 내용",
             H + B_ + "chg('#selLine','');E.ed.select({id:'f4',off:0},{id:'f4',off:1});window.prompt=()=>'S';const rb=document.querySelector('[data-act=ruby]');if(!rb)return 'no ruby button';rb.click();await new Promise(r=>setTimeout(r,150));"
                      "const r=blk('f4').runs.find(x=>x.ruby);const sp=el('f4').querySelector('[data-ruby]');const before=sp&&getComputedStyle(sp,'::before').content;"
                      "return r&&r.ruby==='S'&&r.t==='끝'&&blk('f4').line===2&&sp&&sp.dataset.ruby==='S'&&/S/.test(before||'') || JSON.stringify({runs:blk('f4').runs,line:blk('f4').line,ruby:sp&&sp.dataset.ruby,before});"),
        step("윗주 - 있어도 선택 위치·글 길이 그대로(뒤에 친 글의 offset)",
             H + B_ + "await new Promise(r=>setTimeout(r,100));return tx(blk('f4'))==='끝!'&&(E.ed.selection()||{}).f.off===2 || JSON.stringify({t:tx(blk('f4')),sel:E.ed.selection()});",
             pre=B_ + "E.ed.select({id:'f4',off:1});", cdp=INS("!")),
        step("윗주 - 빈 값으로 떼기",
             H + B_ + "E.ed.select({id:'f4',off:0},{id:'f4',off:1});window.prompt=()=>'';document.querySelector('[data-act=ruby]').click();await new Promise(r=>setTimeout(r,150));const gone=!blk('f4').runs.some(x=>x.ruby);"
                      "E.ed.select({id:'f4',off:0},{id:'f4',off:1});window.prompt=()=>'S';document.querySelector('[data-act=ruby]').click();await new Promise(r=>setTimeout(r,150));await idle();"
                      "return gone&&blk('f4').runs.some(x=>x.ruby==='S') || JSON.stringify({gone,runs:blk('f4').runs});"),
    ]


def merge_steps():
    M = ("const t=()=>S.deck.blocks.find(b=>b.id==='mt');const td=(r,c)=>document.querySelector('#ed [data-id=mt] td[data-id=mc'+r+c+'],#ed [data-id=mt] th[data-id=mc'+r+c+']');"
         "const menu=async(r,c,label)=>{const x=td(r,c);if(!x)return 'no cell '+r+c;x.dispatchEvent(new MouseEvent('contextmenu',{bubbles:true,cancelable:true,clientX:200,clientY:200}));await until(async()=>document.querySelector('.menu'),2000);"
         "const fd=()=>[...document.querySelectorAll('.menu button')].find(b=>b.textContent.includes(label)&&!b.dataset.sub);let mb=fd();if(!mb){const n=document.querySelectorAll('.menu button[data-sub]').length;for(let i=0;i<n&&!mb;i++){const sb=document.querySelectorAll('.menu button[data-sub]')[i];if(!sb)break;sb.click();await new Promise(r=>setTimeout(r,120));mb=fd();if(!mb){const bk=[...document.querySelectorAll('.menu button')].find(b=>/^‹/.test(b.textContent.trim()));if(bk){bk.click();await new Promise(r=>setTimeout(r,120));}}}}if(!mb){document.querySelectorAll('.menu').forEach(m=>m.remove());return 'no item '+label;}const dis=mb.disabled;if(!dis)mb.click();else document.querySelectorAll('.menu').forEach(m=>m.remove());await new Promise(r=>setTimeout(r,150));return dis?'disabled':'ok';};"
         "const ctext=(c)=>c.blocks.map(b=>(b.runs||[]).map(r=>r.t).join('')).join('/');")
    return [
        step("칸 합치기 - (1,1) 오른쪽과 → colspan 2 · 그 행 칸 2개 · 두 칸의 글이 이어짐",
             H + M + "const a=await menu(0,0,'오른쪽 칸과 합치기');const r0=t().rows[0];return a==='ok'&&r0.cells.length===2&&r0.cells[0].colspan===2&&/00.*01/.test(ctext(r0.cells[0])) || JSON.stringify({a,r0});"),
        step("칸 합치기 - 합친 칸에서 '아래 칸과 합치기' 는 아래 칸 너비가 달라 꺼져 있음",
             H + M + "const a=await menu(0,0,'아래 칸과 합치기');return a==='disabled' || a;"),
        step("칸 합치기 - (2,1) 아래와 → rowspan 2 · 아래 행 칸 2개 · 칸 나누기 → 원래 칸 수 · 다시 아래와 합침",
             H + M + "window.prompt=(m,d)=>d;const a=await menu(1,0,'아래 칸과 합치기');const r1=t().rows[1],r2=t().rows[2];const ok1=a==='ok'&&r1.cells[0].rowspan===2&&r2.cells.length===2;"
                     "const b=await menu(1,0,'칸 나누기');const n=[t().rows[1].cells.length,t().rows[2].cells.length];const c=await menu(1,0,'아래 칸과 합치기');"
                     "return ok1&&b==='ok'&&n.join()==='3,3'&&c==='ok'&&t().rows[1].cells[0].rowspan===2 || JSON.stringify({a,ok1,b,n,c,rows:t().rows.map(r=>r.cells.map(x=>[x.id,x.colspan,x.rowspan]))});"),
        step("배치용 표 - 표 메뉴 '테두리 없음' → border none · 표 클래스 pg-noborder · 편집기에서는 칸 경계가 흐린 점선",
             H + M + "const a=await menu(0,0,'테두리 없음');const tb=document.querySelector('#ed [data-id=mt] table')||document.querySelector('#ed table[data-id=mt]');const cs=getComputedStyle(td(0,0));"
                     "return a==='ok'&&t().border==='none'&&tb&&tb.classList.contains('pg-noborder')&&cs.borderTopStyle==='dashed' || JSON.stringify({a,border:t().border,cls:tb&&tb.className,style:cs.borderTopStyle,color:cs.borderTopColor});"),
        step("배치용 표 - 인쇄용 규칙(page-render CSS)으로는 테두리 색이 투명",
             H + M + "const d=document.implementation.createHTMLDocument('x');window.NexaPage.injectCss(d);const tb=d.createElement('table');tb.className='pg-table pg-noborder';tb.innerHTML='<tr><td>a</td><td>b</td></tr>';d.body.appendChild(tb);"
                     "const f=document.createElement('iframe');f.style.cssText='position:fixed;left:-9999px;width:300px;height:100px';document.body.appendChild(f);f.contentDocument.open();f.contentDocument.write('<!doctype html><html><head></head><body></body></html>');f.contentDocument.close();"
                     "window.NexaPage.injectCss(f.contentDocument);f.contentDocument.body.innerHTML=tb.outerHTML;const c=f.contentWindow.getComputedStyle(f.contentDocument.querySelector('td'));const col=c.borderTopColor;f.remove();"
                     "return /rgba\\(0, 0, 0, 0\\)|transparent/.test(col) || col;"),
        step("배치용 표 - '칸 사이 세로선만' → border inner-v · 클래스 pg-innerv · 둘째 칸 왼쪽 선 실선",
             H + M + "const a=await menu(0,0,'칸 사이 세로선만');const tb=document.querySelector('#ed [data-id=mt] table')||document.querySelector('#ed table[data-id=mt]');const c2=[...tb.querySelectorAll('tr')].find(r=>r.children.length>1).children[1];const cs=getComputedStyle(c2);"
                     "return a==='ok'&&t().border==='inner-v'&&tb.classList.contains('pg-innerv')&&cs.borderLeftStyle==='solid' || JSON.stringify({a,border:t().border,cls:tb&&tb.className,left:cs.borderLeftStyle});"),
        step("합친 표 저장 - 서버 파일에 colspan·rowspan",
             H + M + "await idle();const f=await srv('pgmrg');const tt=f.blocks.find(b=>b.id==='mt');return tt.rows[0].cells[0].colspan===2&&tt.rows[1].cells[0].rowspan===2&&tt.border==='inner-v' || JSON.stringify({border:tt.border,rows:tt.rows.map(r=>r.cells.map(x=>[x.colspan,x.rowspan]))});"),
    ]


def study_steps():
    return [
        step("해설지(study-guide) - 2단: 배치용 표 1개 · 칸 2개 · 왼쪽 칸 너비 ≈ 67%(±3)",
             H + "const t=S.deck.blocks.find(b=>b.type==='table'&&b.border);const tb=t&&(document.querySelector('#ed [data-id='+t.id+'] table')||document.querySelector('#ed table[data-id='+t.id+']'));"
                 "const cells=tb?[...tb.querySelector('tr').children]:[];const r=cells.length===2?cells[0].getBoundingClientRect().width/tb.getBoundingClientRect().width:0;"
                 "return !!t&&t.rows.length===1&&t.rows[0].cells.length===2&&cells.length===2&&Math.abs(r-0.67)<=0.03 || JSON.stringify({border:t&&t.border,cells:cells.length,ratio:r});"),
        step("해설지 - 윗주 3개(S·V·접속사) · ::before 내용이 각각 그 글",
             H + "const sp=[...document.querySelectorAll('#ed [data-ruby]')];const b=sp.map(x=>getComputedStyle(x,'::before').content);"
                 "return sp.length===3&&sp.every((x,i)=>b[i].includes(x.dataset.ruby))&&sp.map(x=>x.dataset.ruby).join()==='S,V,접속사' || JSON.stringify({n:sp.length,r:sp.map(x=>x.dataset.ruby),b});"),
        step("해설지 - 머리말에 날짜와 제목 · 자리 글({title}·{date})이 남지 않음",
             H + "const h=document.querySelector('#pgHeader').textContent;const all=JSON.stringify(S.deck);"
                 "return /\\d{4}-\\d{2}-\\d{2}/.test(h)&&h.includes(S.deck.title)&&!/\\{(title|date)\\}/.test(all) || JSON.stringify({h,left:(all.match(/\\{(title|date)\\}/g)||[])});"),
    ]


POLL_DOC = {"id": "pgpoll", "title": "밖의 변경", "kind": "page", "slides": [], "blocks": [
    {"id": "q1", "type": "p", "runs": [{"t": "하나"}]},
    {"id": "q2", "type": "p", "runs": [{"t": "둘"}]},
    {"id": "qt", "type": "table", "cols": [50, 50], "rows": [{"id": "qr1", "cells": [{"id": "qc1", "blocks": [{"id": "qp1", "type": "p", "runs": [{"t": "칸"}]}]},
                                                                               {"id": "qc2", "blocks": [{"id": "qp2", "type": "p", "runs": [{"t": "칸2"}]}]}]}]},
    {"id": "q3", "type": "p", "runs": [{"t": "셋"}]}]}
FLOW_DOC = {"id": "pgflow", "title": "쪽 나눔", "kind": "page", "slides": [], "blocks": [
    {"id": "f0", "type": "p", "runs": [{"t": "머리 문단"}]},
    {"id": "fl", "type": "p", "runs": [{"t": "쪽나눔 " + "가나다라마바사아자차카타파하 " * 260}]},
    {"id": "ft", "type": "table", "cols": [30, 70], "rows": [{"id": f"fr{k}", "cells": [{"id": f"fc{k}a", "blocks": [{"id": f"fp{k}a", "type": "p", "runs": [{"t": f"행{k}"}]}]},
                                                                                     {"id": f"fc{k}b", "blocks": [{"id": f"fp{k}b", "type": "p", "runs": [{"t": "값"}]}]}]} for k in range(40)]},
    {"id": "fz", "type": "p", "runs": [{"t": "끝 문단"}]}]}
# 실제 편집기의 쪽 나눔(PG-102) - 종이 장(.pg-sheet)의 화면 좌표로 본문 범위를 잡는다(확대에도 그대로)
FL = ("const SH=()=>[...document.querySelectorAll('#sheets .pg-sheet')];"
      "const bodies=()=>{const b=S.box;return SH().map(x=>{const r=x.getBoundingClientRect();const k=r.height/b.h;return [r.top+b.t*k,r.bottom-b.b*k];});};"
      "const pageAt=(a,z)=>{z=z===undefined?a:z;return bodies().findIndex(([t,u])=>a>=t-1.5&&z<=u+1.5);};"
      "const audit=()=>{const bad=[],rg=document.createRange();for(const e of document.querySelector('#ed').children){if(e.classList.contains('pg-break'))continue;"
      "if(e.tagName==='TABLE'){for(const tr of e.rows){if(tr.classList.contains('pg-gaprow')||tr.classList.contains('pg-headrep'))continue;const r=tr.getBoundingClientRect();if(r.height&&pageAt(r.top,r.bottom)<0)bad.push(e.dataset.id+'/'+tr.rowIndex+'@'+Math.round(r.top));}continue;}"
      "const w=document.createTreeWalker(e,4);let n;while((n=w.nextNode())){rg.selectNodeContents(n);for(const r of rg.getClientRects())if(r.width>0&&r.height>0&&pageAt(r.top,r.bottom)<0)bad.push(e.dataset.id+'@'+Math.round(r.top));}}return bad;};"
      "const gaps=(id)=>[...document.querySelectorAll((id?'#ed [data-id='+id+'] ':'#ed ')+'.pg-gap')];const gapRows=()=>document.querySelectorAll('#ed tr.pg-gaprow').length;"
      "const pushed=()=>[...document.querySelector('#ed').children].filter(e=>e._pgPush).length;"
      "const cr=(id,off)=>{const w=document.createTreeWalker(el(id),4);let n,l=off;while((n=w.nextNode())){if(l<n.data.length)break;l-=n.data.length;}const r=document.createRange();r.setStart(n,l);r.setEnd(n,l+1);return r.getClientRects()[0];};"
      "const info=()=>document.querySelector('#pageInfo').textContent;const tick=(ms)=>new Promise(r=>setTimeout(r,ms||200));"
      "const FD=()=>JSON.stringify({pages:S.pages,sheets:SH().length,info:info(),gaps:gaps().length,rows:gapRows(),pushed:pushed(),bad:audit().slice(0,6)});"
      "const settle=async()=>{await tick(400);let k=-1,j=0;while(j++<20){const g=gaps().length+gapRows()+pushed()*100+S.pages*10000;if(g===k)break;k=g;await tick(250);}};"
      "const chg=(id,v)=>{const e=document.querySelector(id);e.value=v;e.dispatchEvent(new Event('change',{bubbles:true}));};")


def flow_steps():
    """실시간 쪽 나눔(PG-102 1차 · 56e5c25) - 긴 문단 · 표 40행 · 쪽 번호 · 쪽 설정 · 확대 · 편집 · 실행 취소 · 저장 · 인쇄"""
    PSD = PS + "const setup=async(f)=>{q('[data-act=setup]').click();await until(async()=>q('#psOk'),3000);f();q('#psOk').click();await idle();await settle();};"
    return [
        step("쪽 나눔 ① 긴 문단이 쪽을 넘으면 그 문단에 .pg-gap · 걸친 줄·행 없음 · 쪽 수 = 종이 장 수 = #pageInfo 'n쪽'",
             H + FL + "await until(async()=>gaps('fl').length>0,8000);await settle();window.__p0=S.pages;"
                      "return gaps('fl').length>=1&&audit().length===0&&S.pages>=3&&SH().length===S.pages&&parseInt(info())===S.pages || FD();"),
        step("쪽 나눔 ② .pg-gap 바로 뒤 글자는 다음 종이 본문 안, 바로 앞 글자는 앞 종이",
             H + FL + "const g=gaps('fl')[0];const o=g._off;const a=cr('fl',o-1),b=cr('fl',o+1);const pa=pageAt(a.top,a.bottom),pb=pageAt(b.top,b.bottom);"
                      "return pa>=0&&pb===pa+1 || JSON.stringify({o,pa,pb,a:[a.top,a.bottom],b:[b.top,b.bottom],bodies:bodies().slice(0,4)});"),
        step("쪽 나눔 ⑤ 표 40행 → 쪽 경계에 빈 행(tr.pg-gaprow) · 행이 쪽에 걸치지 않음",
             H + FL + "return document.querySelectorAll('#ed [data-id=ft] tr.pg-gaprow').length>=1&&audit().length===0 || FD();"),
        step("쪽 나눔 ③ 쪽 번호(아래 가운데)를 켜면 .pg-num 이 쪽마다 1, 2, 3 …",
             H + FL + PSD + "await setup(()=>setv('#psNum','footer-center'));const ns=[...document.querySelectorAll('#covers .pg-num')].map(x=>x.textContent);"
                            "return ns.length===S.pages&&ns.every((t,i)=>t===String(i+1)) || JSON.stringify({ns,pages:S.pages});"),
        step("쪽 나눔 ④ 방향을 가로로 → 쪽 수가 다시 잡힘(늘어남) · 종이 장 수 같음 · 걸친 줄 없음",
             H + FL + PSD + "const n0=S.pages;await setup(()=>setv('#psOrient','landscape'));"
                            "if(S.pages>n0&&SH().length===S.pages&&parseInt(info())===S.pages&&audit().length===0)return true;"
                            "const f1=JSON.parse(FD());await tick(2000);const b2=audit();const tr=[...document.querySelectorAll('#ed [data-id=ft] tr')].filter(x=>!x.classList.contains('pg-gaprow')&&!x.classList.contains('pg-headrep'));const r37=tr[37]&&tr[37].getBoundingClientRect();"
                            "window.__d4=JSON.stringify({n0,f:f1,after2s:b2.slice(0,4),row37:r37&&[Math.round(r37.top),Math.round(r37.bottom)],gapRowsAt:[...document.querySelectorAll('#ed tr.pg-gaprow')].map(x=>Math.round(x.getBoundingClientRect().top)),bodies:bodies().map(x=>x.map(Math.round)),box:S.box});return 'bad - 다음 덤프 단계';"),
        step("쪽 나눔 ④ 덤프(실패했을 때만 값 - 판정 아님)", "return window.__d4||'없음';", dump=True),
        step("쪽 나눔 ④ 세로로 되돌리면 처음 쪽 수",
             H + FL + PSD + "await setup(()=>setv('#psOrient','portrait'));return S.pages===window.__p0&&audit().length===0 || JSON.stringify({p0:window.__p0,f:JSON.parse(FD())});"),
        step("쪽 나눔 ④ 위·아래 여백 +40mm → 쪽 수 늘어남 · 걸친 줄 없음 · 되돌리면 처음 쪽 수",
             H + FL + PSD + "const m=JSON.parse(JSON.stringify(S.deck.page.margin));await setup(()=>{setv('#psMt',m.t+40);setv('#psMb',m.b+40);});const n1=S.pages,b1=audit();"
                            "await setup(()=>{setv('#psMt',m.t);setv('#psMb',m.b);});"
                            "return n1>window.__p0&&b1.length===0&&S.pages===window.__p0&&S.deck.page.margin.t===m.t || JSON.stringify({p0:window.__p0,n1,b1:b1.slice(0,4),f:JSON.parse(FD())});"),
        step("쪽 나눔 ⑥ 150% 확대 → 쪽 수 같음 · 걸친 줄·행 없음 · 다시 100%",
             H + FL + "chg('#selZoom','1.5');await settle();const n=S.pages,b=audit(),z=getComputedStyle(document.querySelector('#paper')).zoom;chg('#selZoom','1');await settle();"
                      "try{localStorage.removeItem('nexaPageZoom');}catch(e){}return z==='1.5'&&n===window.__p0&&b.length===0&&S.pages===window.__p0 || JSON.stringify({z,n,p0:window.__p0,b:b.slice(0,6)});"),
        step("쪽 나눔 ⑦ 나뉜 문단의 .pg-gap 바로 뒤에 글 치기 → 모델의 그 자리에 들어감 · 화면 글 = 모델 · 걸친 줄 없음",
             H + FL + "await idle();await settle();const t=tx(S.deck.blocks.find(b=>b.id==='fl'));const o=window.__go;"
                      "return t===window.__b.slice(0,o+2)+'쪽글'+window.__b.slice(o+2)&&el('fl').textContent===t&&audit().length===0&&gaps('fl').length>=1 || JSON.stringify({o,near:t.slice(o-3,o+8),scr:el('fl').textContent===t,f:JSON.parse(FD())});",
             pre=FL + "await settle();window.__b=tx(S.deck.blocks.find(b=>b.id==='fl'));window.__go=gaps('fl')[0]._off;E.ed.focus();E.ed.select({id:'fl',off:window.__go+2});",
             cdp=INS("쪽글"), wait=200),
        step("쪽 나눔 ⑧ 나뉜 문단에서 한글 조합(ㅎ → 하 → 한) → 글이 맞음",
             H + FL + "await idle();await settle();const t=tx(S.deck.blocks.find(b=>b.id==='fl'));const o=window.__go;"
                      "return t===window.__b.slice(0,o+2)+'쪽글한'+window.__b.slice(o+2)&&el('fl').textContent===t&&audit().length===0 || JSON.stringify({near:t.slice(o-3,o+10),f:JSON.parse(FD())});",
             pre=FL + "E.ed.focus();E.ed.select({id:'fl',off:window.__go+4});",
             cdp=[{"method": "Input.imeSetComposition", "params": {"text": x, "selectionStart": len(x), "selectionEnd": len(x)}, "wait": 30} for x in ("ㅎ", "하", "한")] + INS("한"), wait=200),
        step("쪽 나눔 ⑨ 실행 취소로 글을 되돌리면 빈 자리가 다시 잡힘(같은 쪽 수 · 걸친 줄 없음)",
             H + FL + "E.ed.focus();for(let i=0;i<8&&tx(S.deck.blocks.find(b=>b.id==='fl'))!==window.__b;i++){E.undo();await tick(120);}await idle();await settle();"
                      "const t=tx(S.deck.blocks.find(b=>b.id==='fl'));return t===window.__b&&el('fl').textContent===t&&gaps('fl').length>=1&&S.pages===window.__p0&&audit().length===0 || JSON.stringify({same:t===window.__b,f:JSON.parse(FD())});"),
        step("쪽 나눔 ⑩ 저장된 JSON 에 빈 자리 흔적 없음(pg-gap · pg-gaprow · _pgPush · 빈 행) · 표는 40행 그대로",
             H + FL + "await idle();const f=await srv('pgflow');const j=JSON.stringify(f);const t=f.blocks.find(b=>b.id==='ft');"
                      "return !/pg-gap|pg-gaprow|pg-headrep|_pg|marginTop/.test(j)&&t.rows.length===40&&tx(f.blocks.find(b=>b.id==='fl'))===window.__b || JSON.stringify({hit:(j.match(/pg-gap|pg-gaprow|pg-headrep|_pg|marginTop/)||[])[0],rows:t.rows.length});"),
        # 실제 인쇄 순서 = 화면에서 beforeprint → 인쇄 매체 → 화면 매체 → afterprint(Chrome)
        step("쪽 나눔 ⑪ 인쇄 시작(화면에서 beforeprint) → 인쇄 상태 · 원본의 빈 자리는 그대로 · 쪽 사본(.pg-printpage) 수 = 화면 쪽 수(2889d3f - 1단 문서도 쪽 사본 방식)",
             H + FL + "window.dispatchEvent(new Event('beforeprint'));await tick(400);const np=document.querySelectorAll('#printPages .pg-printpage').length;"
                      "return gaps('fl').length>=1&&np===window.__p0&&np>=2&&document.body.classList.contains('print-sheets') || JSON.stringify({np,p0:window.__p0,cls:document.body.className,f:JSON.parse(FD())}).slice(0,300);"),
        step("쪽 나눔 ⑪ 인쇄 매체 → 원래 종이는 숨고 쪽 사본이 찍힌다 · 사본 안의 빈 자리(.pg-gap · 표 빈 행)는 화면 높이 그대로(강제 쪽 나눔 아님)",
             H + FL + "const pp=[...document.querySelectorAll('#printPages .pg-printpage')],g=[...document.querySelectorAll('#printPages .pg-gap')],rw=[...document.querySelectorAll('#printPages tr.pg-gaprow')];"
                      "const gs=g.map(x=>{const c=getComputedStyle(x);return [c.breakBefore,Math.round(x.getBoundingClientRect().height)];}),rs=rw.map(x=>[getComputedStyle(x).breakBefore,Math.round(x.getBoundingClientRect().height)]);"
                      "const hid=getComputedStyle(document.querySelector('#scroll > #paper')).display,shown=pp.filter(x=>x.getBoundingClientRect().height>100).length;"
                      "return pp.length===window.__p0&&shown===pp.length&&hid==='none'&&g.length>=1&&gs.every(([b,h])=>b!=='page'&&h>10)&&rw.length>=1&&rs.every(([b,h])=>b!=='page'&&h>0) || JSON.stringify({n:pp.length,p0:window.__p0,shown,hid,gs,rs}).slice(0,300);",
             cdp=[{"method": "Emulation.setEmulatedMedia", "params": {"media": "print"}, "wait": 200}]),
        step("쪽 나눔 ⑪ 화면 매체 → afterprint → 빈 자리 높이가 돌아오고 쪽 수 그대로 · 걸친 줄 없음",
             H + FL + "window.dispatchEvent(new Event('afterprint'));await settle();return gaps('fl').length>=1&&gaps('fl').every(x=>x.getBoundingClientRect().height>10)&&S.pages===window.__p0&&audit().length===0&&!document.querySelector('#printPages') || JSON.stringify({f:JSON.parse(FD()),p0:window.__p0,host:!!document.querySelector('#printPages')}).slice(0,300);",
             cdp=[{"method": "Emulation.setEmulatedMedia", "params": {"media": ""}, "wait": 200}]),
        step("쪽 나눔 ⑫ 화면 쪽 수(Chrome PDF 와 비교용)", H + FL + "await settle();return 'screenPages='+S.pages;", dump=True),
    ]


def flow_print_steps():
    return [step("쪽 나눔 ⑪ ?print=1(서버 Chrome 인쇄 화면, af677ef) → 인쇄 상태 · 쪽 나눔 빈 자리가 남음(긴 문단 .pg-gap · 표 빈 행 - 인쇄 매체에서 강제 쪽 나눔이 된다)",
                 "await new Promise(r=>setTimeout(r,1500));const ed=document.querySelector('#ed');const g=ed.querySelectorAll('[data-id=fl] .pg-gap').length,r=ed.querySelectorAll('tr.pg-gaprow').length;"
                 "return document.body.classList.contains('printing')&&ed.children.length>=4&&g>=1&&r>=1 || JSON.stringify({printing:document.body.classList.contains('printing'),n:ed.children.length,g,r});"),
            step("다단 인쇄 ⑥ 1단 문서의 인쇄 화면도 쪽 사본 방식(2889d3f) - body.print-sheets · 쪽 사본(.pg-printpage) 수 = 쪽 수",
                 "const n=document.querySelectorAll('#printPages .pg-printpage').length,sh=document.querySelectorAll('#sheets .pg-sheet').length;return document.body.classList.contains('print-sheets')&&n===sh&&n>=2 || JSON.stringify({cls:document.body.className,n,sheets:sh});")]


OBJ_J = ("const tick=(ms)=>new Promise(r=>setTimeout(r,ms||200));const shape=async(label)=>{document.querySelector('[data-act=shape]').click();await tick(60);"
     "const b=[...document.querySelectorAll('.menu button')].find(x=>x.textContent.includes(label));if(!b)throw new Error('메뉴 없음 '+label);b.click();await tick(200);};"
     "const O=()=>S.deck.objects||[];const oe=(k)=>document.querySelector('.pg-obj[data-id=\"'+O()[k].id+'\"]');"
     "const geo=()=>{const sh=document.querySelector('.pg-sheet').getBoundingClientRect();return {sh,mm:sh.width/S.box.w};};"
     "const ctxm=async(el,label)=>{const r=el.getBoundingClientRect();el.dispatchEvent(new MouseEvent('contextmenu',{bubbles:true,cancelable:true,clientX:r.left+3,clientY:r.top+3}));await tick(60);"
     "const b=[...document.querySelectorAll('.menu button')].find(x=>x.textContent.includes(label));if(!b)throw new Error('메뉴 없음 '+label);b.click();await tick(200);};"
     "const drag=async(target,dx,dy)=>{const r=target.getBoundingClientRect(),cx=r.left+r.width/2,cy=r.top+r.height/2;target.dispatchEvent(new PointerEvent('pointerdown',{bubbles:true,cancelable:true,button:0,clientX:cx,clientY:cy}));"
     "window.dispatchEvent(new PointerEvent('pointermove',{clientX:cx+dx/2,clientY:cy+dy/2}));window.dispatchEvent(new PointerEvent('pointermove',{clientX:cx+dx,clientY:cy+dy}));window.dispatchEvent(new PointerEvent('pointerup',{}));await tick(250);};")
LINE_J = ("const LE=(o)=>NexaObjects.lineEnds(o);const nr=(a,b)=>Math.abs(a-b)<0.3;const hd=(k,n)=>oe(k).querySelector('[data-nxh=\"'+n+'\"]');"
          "const pick=async(k)=>{const t=oe(k);if(t.classList.contains('sel'))return;const r=t.getBoundingClientRect();t.dispatchEvent(new PointerEvent('pointerdown',{bubbles:true,cancelable:true,button:0,clientX:r.left+r.width/2,clientY:r.top+r.height/2}));window.dispatchEvent(new PointerEvent('pointerup',{}));await tick(250);};"
          "const dragK=async(target,dx,dy,m)=>{const r=target.getBoundingClientRect(),cx=r.left+r.width/2,cy=r.top+r.height/2,M=m||{};target.dispatchEvent(new PointerEvent('pointerdown',{bubbles:true,cancelable:true,button:0,clientX:cx,clientY:cy,...M}));"
          "window.dispatchEvent(new PointerEvent('pointermove',{clientX:cx+dx/2,clientY:cy+dy/2,...M}));window.dispatchEvent(new PointerEvent('pointermove',{clientX:cx+dx,clientY:cy+dy,...M}));window.dispatchEvent(new PointerEvent('pointerup',{...M}));await tick(300);};")
OBJ_PROBE = [
    ("타원 넣기 - 문서에 개체 1 · 첫 문단에 매임 · 화면 자리 = x·y(mm) · 고른 상태",
     "await tick(400); E.ed.focus(); E.ed.select({id:bid(0),off:0}); await shape('타원'); const o=O()[0], oel=oe(0), g=geo(), r=oel.getBoundingClientRect();"
     "return O().length===1&&o.shape==='ellipse'&&o.anchor===bid(0)&&oel.classList.contains('sel')&&!!oel.querySelector('ellipse')&&Math.abs((r.left-g.sh.left)/g.mm-o.x)<0.6&&Math.abs((r.top-g.sh.top)/g.mm-o.y)<0.6"
     "||JSON.stringify({o,r:[r.left,r.top],sh:[g.sh.left,g.sh.top],mm:g.mm})"),
    ("끌어 옮기기 - x +20mm · y +10mm",
     "const o=O()[0], g=geo(); await drag(oe(0), 20*g.mm, 10*g.mm); const p=O()[0]; return Math.abs(p.x-o.x-20)<0.3&&Math.abs(p.y-o.y-10)<0.3&&oe(0).classList.contains('sel')||JSON.stringify([o,p])"),
    ("끄는 중 키 무시(8914ddd · 세 화면 같은 기준) - 개체를 끄는 도중 Delete · → 를 눌러도 개체는 남고 끈 만큼만(x +10mm) · 놓자마자 Delete 는 지움 → 실행 취소로 돌아옴",
     "const o=O()[0], n0=O().length, g=geo(), t=oe(0), r=t.getBoundingClientRect(), cx=r.left+r.width/2, cy=r.top+r.height/2; const K=(k)=>document.dispatchEvent(new KeyboardEvent('keydown',{key:k,bubbles:true,cancelable:true}));"
     "t.dispatchEvent(new PointerEvent('pointerdown',{bubbles:true,cancelable:true,button:0,clientX:cx,clientY:cy}));window.dispatchEvent(new PointerEvent('pointermove',{clientX:cx+5*g.mm,clientY:cy}));K('Delete');K('ArrowRight');await tick(100);"
     "window.dispatchEvent(new PointerEvent('pointermove',{clientX:cx+10*g.mm,clientY:cy}));window.dispatchEvent(new PointerEvent('pointerup',{}));await tick(250);"
     "const p=O()[0], n1=O().length; K('Delete'); await tick(200); const n2=O().length; E.undo(); await tick(300); const n3=O().length, q=O()[0];"
     "return n1===n0&&!!p&&Math.abs(p.x-o.x-10)<0.3&&Math.abs(p.y-o.y)<0.3&&n2===n0-1&&n3===n0&&!!q&&Math.abs(q.x-p.x)<0.01||JSON.stringify({n0,n1,n2,n3,o,p,q})"),
    ("크기 손잡이 - w +10mm · h +5mm",
     "const o=O()[0], g=geo(); await drag(oe(0).querySelector('.pg-obj-h'), 10*g.mm, 5*g.mm); const p=O()[0]; return Math.abs(p.w-o.w-10)<0.3&&Math.abs(p.h-o.h-5)<0.3&&Math.abs(p.x-o.x)<0.01||JSON.stringify([o,p])"),
    ("오른쪽 클릭 - 채움 회색 · 긴 점선 · 글 뒤로(#objsBack)",
     "await ctxm(oe(0),'채움 - 회색'); await ctxm(oe(0),'긴 점선'); await ctxm(oe(0),'글 뒤로'); const o=O()[0], oel=oe(0), e=oel.querySelector('ellipse');"
     "return o.fill==='#eeeeee'&&o.line.dash==='dash'&&o.z==='behind'&&oel.parentNode.id==='objsBack'&&e.getAttribute('fill')==='#eeeeee'&&!!e.getAttribute('stroke-dasharray')||JSON.stringify([o,oel.parentNode.id,e.outerHTML])"),
    ("글 상자 넣기 - 안의 글에 초점 · 글 치기 → 개체의 blocks · 초점 유지",
     "E.ed.focus(); E.ed.select({id:bid(0),off:0}); await shape('글 상자'); const b=oe(1).querySelector('.pg-obj-body'); const f0=document.activeElement===b;"
     "b.dispatchEvent(new InputEvent('beforeinput',{inputType:'insertText',data:'상자 글',bubbles:true,cancelable:true})); await tick(200); const o=O()[1];"
     "return f0&&tx(o.blocks[0])==='상자 글'&&oe(1).querySelector('.pg-obj-body').textContent==='상자 글'&&document.activeElement===oe(1).querySelector('.pg-obj-body')||JSON.stringify({f0,o,dom:oe(1).outerHTML.slice(0,300)})"),
    ("화살표·중괄호 넣기 - 선 도형은 높이 0 · 화살촉 · 중괄호 path",
     "E.ed.focus(); E.ed.select({id:bid(0),off:0}); await shape('화살표'); E.ed.focus(); E.ed.select({id:bid(0),off:0}); await shape('중괄호 {'); const a=O()[2], c=O()[3];"
     "return a.shape==='arrow'&&a.h===0&&!!oe(2).querySelector('polygon')&&c.shape==='brace-l'&&!!oe(3).querySelector('path')||JSON.stringify([a,c])"),
    # 선 끝점(ae45e4f · PG-112) - 손잡이 p1 · p2(p2 에 .pg-obj-h 유지) · 끝점 끌기는 반대쪽 끝 제자리 · 1mm 격자(Ctrl 풀기) · Shift 15° · flip · 머리 바뀜 · 실행 취소 한 단계
    ("선 끝점 ① 화살표를 고르면 손잡이 p1 · p2(p2 = .pg-obj-h) · p1 을 Ctrl 로 +5,+3mm → 끝(p2) 제자리 · 시작만 옮겨짐 · 실행 취소 한 번에 제자리",
     LINE_J + "await pick(2); const h1=hd(2,'p1'), h2=hd(2,'p2'); if(!h1||!h2) return 'no p1/p2 '+oe(2).outerHTML.slice(0,300); const o=O()[2], e0=LE(o); await dragK(h1,5*geo().mm,3*geo().mm,{ctrlKey:true}); const p=O()[2], e1=LE(p); E.undo(); await tick(300); const b=O()[2];"
     "return h2.classList.contains('pg-obj-h')&&nr(e1.x2,e0.x2)&&nr(e1.y2,e0.y2)&&nr(e1.x1,e0.x1+5)&&nr(e1.y1,e0.y1+3)&&JSON.stringify(b)===JSON.stringify(o)||JSON.stringify({e0,e1,o,p,b})"),
    ("  ② p2 를 시작보다 위로(Ctrl 0,-10mm) → flip true · 요소에 .nx-flip · 끝이 끈 자리 · 실행 취소",
     LINE_J + "await pick(2); const o=O()[2], e0=LE(o); await dragK(hd(2,'p2'),0,-10*geo().mm,{ctrlKey:true}); const p=O()[2], e1=LE(p), cls=oe(2).classList.contains('nx-flip'); E.undo(); await tick(300); const b=O()[2];"
     "return !!p.flip&&cls&&nr(e1.x1,e0.x1)&&nr(e1.y1,e0.y1)&&nr(e1.y2,e0.y2-10)&&nr(e1.x2,e0.x2)&&!b.flip||JSON.stringify({o,p,cls,b})"),
    ("  ③ p2 를 시작 왼쪽으로(Ctrl -(w+10)mm) → 두 끝이 바뀜 = 머리 head 'start' · x = 새 왼쪽 끝 · 실행 취소 → 머리 그대로",
     LINE_J + "await pick(2); const o=O()[2], e0=LE(o); await dragK(hd(2,'p2'),-(o.w+10)*geo().mm,0,{ctrlKey:true}); const p=O()[2]; E.undo(); await tick(300); const b=O()[2];"
     "return p.head==='start'&&nr(p.x,e0.x1-10)&&nr(p.w,10)&&(b.head||'end')===(o.head||'end')&&nr(b.x,o.x)||JSON.stringify({o,p,b})"),
    ("  ④ Shift 로 p2 를 +10,+14mm(15.6°) → 각도 15° · ⑤ Ctrl 없이 끈 끝은 1mm 격자(Shift 없이 +3.4,+2.6mm → 끝 좌표가 정수 mm) · 실행 취소",
     LINE_J + "await pick(2); const o=O()[2]; await dragK(hd(2,'p2'),10*geo().mm,14*geo().mm,{shiftKey:true}); const e1=LE(O()[2]), ang=Math.atan2(e1.y2-e1.y1,e1.x2-e1.x1)*180/Math.PI; E.undo(); await tick(300); await pick(2);"
     "await dragK(hd(2,'p2'),3.4*geo().mm,2.6*geo().mm,{}); const e2=LE(O()[2]); E.undo(); await tick(300); const b=O()[2]; const g=(v)=>Math.abs(v-Math.round(v))<0.05;"
     "return Math.abs(Math.abs(ang)-15)<0.3&&g(e2.x2)&&g(e2.y2)&&JSON.stringify(b)===JSON.stringify(o)||JSON.stringify({ang,e1,e2,o,b})"),
    ("저장 - 서버 문서에 개체 4개(형식 검사 통과)",
     "await idle(); const d=await srv(S.id); return d.objects.length===4&&d.objects[1].blocks[0].runs[0].t==='상자 글'&&document.querySelector('#status').textContent==='저장됨'||JSON.stringify([d.objects,document.querySelector('#status').textContent])"),
    ("Delete - 고른 개체를 지운다 · 실행 취소로 돌아온다",
     "const oel=oe(2); oel.dispatchEvent(new PointerEvent('pointerdown',{bubbles:true,cancelable:true,button:0,clientX:oel.getBoundingClientRect().left+2,clientY:oel.getBoundingClientRect().top})); window.dispatchEvent(new PointerEvent('pointerup',{})); await tick(100);"
     "document.dispatchEvent(new KeyboardEvent('keydown',{key:'Delete',bubbles:true,cancelable:true})); await tick(200); const n1=O().length; E.undo(); await tick(300); const n2=O().length, drawn=document.querySelectorAll('.pg-obj').length;"
     "return n1===3&&n2===4&&drawn===4||JSON.stringify([n1,n2,drawn])"),
    ("매인 문단이 다음 쪽으로 가면 개체도 따라간다(쪽 기준)",
     "const o=O()[1], y0=oe(1).getBoundingClientRect().top; const big=Array.from({length:60},(_,i)=>({id:'fill'+i,type:'p',runs:[{t:'채움 문단 '+i}]})); S.deck.blocks=[...big,...S.deck.blocks]; E.ed.refresh(); E.flow.run(); await tick(300);"
     "const shs=[...document.querySelectorAll('.pg-sheet')], r=oe(1).getBoundingClientRect(), k=shs.findIndex(s=>{const q=s.getBoundingClientRect();return r.top>=q.top-1&&r.top<=q.bottom;}), g=geo(), q=shs[k].getBoundingClientRect();"
     "return shs.length>=2&&k>=1&&Math.abs((r.top-q.top)/g.mm-o.y)<0.6||JSON.stringify({sheets:shs.length,k,y:o.y})"),
]
OBJ_DOC = {"id": "pgobj", "title": "개체 시험", "kind": "page", "slides": [], "blocks": [
    {"id": f"ob{k:02d}", "type": "p", "runs": [{"t": f"개체 문단 {k} - " + "가나다라마바사아자차카타파하 " * 3}]} for k in range(70)]}
# 개체(PG-103 1차 · 3cb9020) - 앞 9단계는 개발 세션 탐침(objs_probe.py)을 그대로 옮긴 것, 뒤는 협업 세션이 더한 것
OBJ_X = ("const shs=()=>[...document.querySelectorAll('#sheets .pg-sheet')];const sheetOf=(y)=>shs().findIndex(s=>{const q=s.getBoundingClientRect();return y>=q.top-1&&y<=q.bottom+1;});"
         "const ob=()=>O().find(o=>o.shape==='brace-l');const be=()=>[...document.querySelectorAll('.pg-obj')].find(e=>e.dataset.id===ob().id);"
         "const rects=()=>{const P=document.querySelector('#paper').getBoundingClientRect();const m={};document.querySelectorAll('.pg-obj').forEach(e=>{const r=e.getBoundingClientRect();m[e.dataset.id]=[r.left-P.left,r.top-P.top,r.width,r.height].map(Math.round);});return m;};"
         "const ext=async(id,f)=>{const r=await fetch('/api/deck/'+id,{cache:'no-store'});const v=r.headers.get('X-Deck-Version');const d=await r.json();f(d);"
         "const p=await fetch('/api/deck/'+id+'?base='+v+'&merge=1',{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)});return p.status;};")


def obj_steps():
    J = H + OBJ_J + OBJ_X
    out = [step(n, J + js) for n, js in OBJ_PROBE if not n.startswith("매인 문단이 다음 쪽")]
    out += [
        step("개체 ⑩ 다른 쪽으로 끌면(한 쪽 높이만큼 아래) 그 쪽의 문단에 다시 매임 · 쪽 안 높이(y) 그대로",
             J + "const o=ob(),a0=o.anchor,k0=sheetOf(be().getBoundingClientRect().top);const st=shs()[1].getBoundingClientRect().top-shs()[0].getBoundingClientRect().top;await drag(be(),0,st);await tick(300);"
                 "const p=ob(),k1=sheetOf(be().getBoundingClientRect().top),ae=el(p.anchor),ka=ae?sheetOf(ae.getBoundingClientRect().top):-9;"
                 "return k1===k0+1&&p.anchor!==a0&&ka===k1&&p.rel==='page'&&Math.abs(p.y-o.y)<0.6 || JSON.stringify({k0,k1,ka,a0,oy:o.y,dy:+(p.y-o.y).toFixed(3),st,o,p});"),
        step("개체 ⑪ 매인 문단을 Backspace 로 앞 문단에 합치면(문단이 없어짐) 남은 문단에 다시 매임",
             J + "await tick(300);const p=ob();const ids=S.deck.blocks.map(b=>b.id);return !ids.includes(window.__ba)&&ids.includes(p.anchor)&&p.anchor!==window.__ba || JSON.stringify({gone:window.__ba,anchor:p.anchor,still:ids.includes(window.__ba)});",
             pre=OBJ_J + OBJ_X + "window.__ba=ob().anchor;E.ed.focus();E.ed.select({id:window.__ba,off:0});", cdp=KEY("Backspace", "Backspace", 8), wait=150),
        step("개체 ⑫ '문단을 따라 움직임(문단 기준)' 으로 바꾸면 rel para · 화면 자리 그대로(±1px)",
             J + "const r0=be().getBoundingClientRect();await ctxm(be(),'문단을 따라 움직임');await tick(300);const p=ob(),r1=be().getBoundingClientRect();"
                 "return p.rel==='para'&&Math.abs(r1.left-r0.left)<1&&Math.abs(r1.top-r0.top)<1 || JSON.stringify({p,r0:[r0.left,r0.top],r1:[r1.left,r1.top]});"),
        step("개체 ⑬ 저장 뒤 화면 자리를 기억(새로 고침 비교용) - 그려진 개체 수 = 문서 개체 수",
             J + "await idle();const m=rects();try{localStorage.setItem('nxObjRects',JSON.stringify(m));}catch(e){}return Object.keys(m).length===O().length&&O().length===4 || JSON.stringify({m,n:O().length});"),
        step("개체 ⑭ 인쇄 시작(화면에서 beforeprint) → 도형은 옮기지 않는다(원본은 #objs·#objsBack 그대로) · 쪽 사본 수 = 쪽 수 · 도형마다 어느 쪽 사본의 개체 층에 들어 있음(2889d3f)",
             J + "window.dispatchEvent(new Event('beforeprint'));await tick(400);const all=[...document.querySelectorAll('.pg-obj')],orig=all.filter(e=>!e.closest('#printPages')),cp=all.filter(e=>e.closest('#printPages'));"
                 "const stay=orig.filter(e=>e.closest('#objs,#objsBack')).length,inLayer=cp.filter(e=>e.closest('#objs,#objsBack')).length,np=document.querySelectorAll('#printPages .pg-printpage').length;"
                 "return orig.length===O().length&&stay===orig.length&&cp.length>=O().length&&inLayer===cp.length&&np===S.pages&&!document.querySelector('#ed .pg-obj') || JSON.stringify({n:O().length,orig:orig.length,stay,cp:cp.length,inLayer,np,pages:S.pages});"),
        step("개체 ⑭ 인쇄 매체 → 쪽 사본의 도형이 보임(display none 아님 · 너비 있음) · 원래 종이는 숨음",
             J + "const es=[...document.querySelectorAll('#printPages .pg-obj')];const vis=es.filter(e=>getComputedStyle(e).display!=='none'&&e.getBoundingClientRect().width>0).length;const hid=getComputedStyle(document.querySelector('#scroll > #paper')).display;"
                 "return es.length>=O().length&&vis===es.length&&hid==='none' || JSON.stringify({n:O().length,dom:es.length,vis,hid});",
             cdp=[{"method": "Emulation.setEmulatedMedia", "params": {"media": "print"}, "wait": 200}]),
        step("개체 ⑭ 화면 매체 → afterprint → 쪽 사본이 걷히고 도형은 #objs·#objsBack 에 그대로 보임",
             J + "window.dispatchEvent(new Event('afterprint'));await tick(400);const es=[...document.querySelectorAll('.pg-obj')];const back=es.filter(e=>e.closest('#objs,#objsBack')).length;"
                 "return es.length===O().length&&back===O().length&&!document.querySelector('#printPages')&&getComputedStyle(document.querySelector('#objs')).display!=='none' || JSON.stringify({n:O().length,dom:es.length,back,host:!!document.querySelector('#printPages')});",
             cdp=[{"method": "Emulation.setEmulatedMedia", "params": {"media": ""}, "wait": 200}]),
    ]
    return out


# 공용 개체 조작(nexa-objects.js) 기준 - 손잡이 8방향 · 화살표 · Ctrl+D · Shift 더하기·한 축 끌기 · Esc · Delete (개발 세션 objs2_probe 를 옮김 · DR-P14 · PG-112)
OBJ2_K = ("const key=async(k,o)=>{document.body.dispatchEvent(new KeyboardEvent('keydown',Object.assign({key:k,bubbles:true,cancelable:true},o||{})));await tick(200);};"
     "const down=async(el,o)=>{const r=el.getBoundingClientRect();const init=Object.assign({bubbles:true,cancelable:true,button:0,clientX:r.left+2,clientY:r.top+r.height/2},o||{});"
     "el.dispatchEvent(new PointerEvent('pointerdown',init));window.dispatchEvent(new PointerEvent('pointerup',{}));await tick(150);};"
     "const sels=()=>[...document.querySelectorAll('.pg-obj.sel')].map(e=>e.dataset.id);")

OBJ2_PROBE = [
    ("사각형 넣기 - 손잡이 8개 · 고른 상태",
     "await tick(400); E.ed.focus(); E.ed.select({id:bid(0),off:0}); await shape('사각형'); const ob=oe(0);"
     "return O().length===1&&ob.classList.contains('sel')&&ob.querySelectorAll('.nx-h').length===8||JSON.stringify([O().length,ob.className,ob.querySelectorAll('.nx-h').length])"),
    ("nw 손잡이 - 왼쪽 위로 10·5mm 늘림(오른쪽 아래 고정)",
     "const o=O()[0], g=geo(); await drag(oe(0).querySelector('[data-nxh=nw]'), -10*g.mm, -5*g.mm); const p=O()[0];"
     "return Math.abs(p.w-o.w-10)<0.3&&Math.abs(p.h-o.h-5)<0.3&&Math.abs(p.x-o.x+10)<0.3&&Math.abs(p.y-o.y+5)<0.3||JSON.stringify([o,p])"),
    ("e 손잡이 - 너비만 +8mm",
     "const o=O()[0], g=geo(); await drag(oe(0).querySelector('[data-nxh=e]'), 8*g.mm, 20); const p=O()[0];"
     "return Math.abs(p.w-o.w-8)<0.3&&Math.abs(p.h-o.h)<0.01&&Math.abs(p.x-o.x)<0.01||JSON.stringify([o,p])"),
    ("화살표 - 오른쪽 0.5mm · Shift+아래 5mm",
     "const o=O()[0]; await key('ArrowRight'); await key('ArrowDown',{shiftKey:true}); const p=O()[0];"
     "return Math.abs(p.x-o.x-0.5)<0.01&&Math.abs(p.y-o.y-5)<0.01&&oe(0).classList.contains('sel')||JSON.stringify([o,p,sels()])"),
    ("Ctrl+D - 복제(+2mm = 격자 1mm 두 칸 · DR-P30) · 새 것이 골라짐",
     "const o=O()[0]; await key('d',{ctrlKey:true}); const c=O()[1];"
     "return O().length===2&&c.id!==o.id&&Math.abs(c.x-o.x-2)<0.01&&Math.abs(c.y-o.y-2)<0.01&&sels().length===1&&sels()[0]===c.id||JSON.stringify([O(),sels()])"),
    # 격자 1mm(c961a07 · 사용자 결정 2026-12-07 ③) - 누른 개체(b)가 종이 기준 정수 mm 에 붙고 둘이 같은 만큼 움직인다(옛 기대 = 둘 다 +10 ±0.3)
    ("Shift+누르기 - 둘 다 고름 · 같이 끌기(+10mm · 누른 개체가 1mm 격자에)",
     "const a=O()[0], b=O()[1], g=geo(); await down(oe(0),{shiftKey:true}); const n=sels().length; await drag(oe(1), 10*g.mm, 0); const p=O();"
     "return n===2&&Math.abs(p[1].x-b.x-10)<0.8&&Math.abs(p[1].x-Math.round(p[1].x))<0.01&&Math.abs((p[0].x-a.x)-(p[1].x-b.x))<0.01||JSON.stringify([n,a,b,p])"),
    ("Shift 끌기 - 한 축으로만(가로가 더 크면 세로 0)",
     "const a=O()[0], g=geo(); const ob=oe(1), r=ob.getBoundingClientRect(), cx=r.left+r.width/2, cy=r.top+r.height/2;"
     "ob.dispatchEvent(new PointerEvent('pointerdown',{bubbles:true,cancelable:true,button:0,clientX:cx,clientY:cy}));"
     "window.dispatchEvent(new PointerEvent('pointermove',{clientX:cx+8*g.mm,clientY:cy+3*g.mm,shiftKey:true}));window.dispatchEvent(new PointerEvent('pointerup',{}));await tick(250);"
     "const p=O()[0]; return Math.abs(p.x-a.x-8)<0.3&&Math.abs(p.y-a.y)<0.01||JSON.stringify([a,p])"),
    ("실행 취소 한 번 = 끌기 한 번",
     "const a=O()[0]; document.querySelector('[data-act=undo]').click(); await tick(250); const p=O()[0]; return Math.abs(p.x-a.x+8)<0.3||JSON.stringify([a,p])"),
    # DR-P31(5a56ca9) - 개체 복사 · 잘라내기 · 붙여넣기 · 모두 고르기(copy · cut · paste 이벤트 · 합성 keydown 으로는 안 생겨 ClipboardEvent 를 쏜다)
    ("개체 copy → paste 두 번 = +2mm · +4mm · 새 id · 새 것이 골라짐 · 실행 취소 두 번에 원래 수 · Ctrl+A = 개체 모두",
     "const CE=(t,dt)=>{const ev=new ClipboardEvent(t,{clipboardData:dt||new DataTransfer(),bubbles:true,cancelable:true});(document.activeElement||document.body).dispatchEvent(ev);return ev;};"
     "await key('Escape'); await down(oe(0)); const o=O()[0], n0=O().length, ids0=O().map(x=>x.id); const dt=new DataTransfer(); const ce=CE('copy',dt); await tick(150); const txt=dt.getData('text/plain'), html=dt.getData('text/html');"
     "const p1=new DataTransfer(); p1.setData('text/plain',txt); p1.setData('text/html',html); CE('paste',p1); await tick(250); const c1=O().find(x=>!ids0.includes(x.id)), s1=sels();"
     "const p2=new DataTransfer(); p2.setData('text/plain',txt); p2.setData('text/html',html); CE('paste',p2); await tick(250); const c2=O().find(x=>!ids0.includes(x.id)&&(!c1||x.id!==c1.id)), n2=O().length;"
     "const bnew=!(o.blocks||[]).length||[c1,c2].every(c=>c&&(c.blocks||[]).every((b,i)=>b.id!==o.blocks[i].id));"
     "await key('a',{ctrlKey:true}); const all=sels().length;"
     "document.querySelector('[data-act=undo]').click(); await tick(250); document.querySelector('[data-act=undo]').click(); await tick(250); const n3=O().length; await key('Escape');"
     "return /^<div data-nexa-clip=\"/.test(html)&&ce.defaultPrevented&&c1&&c2&&Math.abs(c1.x-o.x-2)<0.01&&Math.abs(c1.y-o.y-2)<0.01&&Math.abs(c2.x-o.x-4)<0.01&&Math.abs(c2.y-o.y-4)<0.01&&s1.length===1&&s1[0]===c1.id&&n2===n0+2&&bnew&&all===n2&&n3===n0||JSON.stringify({txt,html:html.slice(0,80),pd:ce.defaultPrevented,o,c1,c2,s1,n0,n2,n3,all,bnew})"),
    ("개체 cut 뒤 본문에 캐럿을 둔 채 paste = 개체가 붙고 본문에 표식 글이 안 들어감 · 개체를 안 고른 때 Ctrl+A · copy = 본문 쪽(개체 안 고름 · 표식 아님) · 실행 취소로 제자리",
     "const CE=(t,dt)=>{const ev=new ClipboardEvent(t,{clipboardData:dt||new DataTransfer(),bubbles:true,cancelable:true});(document.activeElement||document.body).dispatchEvent(ev);return ev;};"
     "const body=()=>JSON.stringify(S.deck.blocks||[]); await key('Escape'); const n0=O().length, b0=body(); await down(oe(0)); const ct=new DataTransfer(); CE('cut',ct); await tick(250); const txt=ct.getData('text/plain'), html=ct.getData('text/html'), n1=O().length;"
     "E.ed.focus(); E.ed.select({id:bid(0),off:0}); await tick(150); const pd=new DataTransfer(); pd.setData('text/plain',txt); pd.setData('text/html',html); const pe=CE('paste',pd); await tick(300); const n2=O().length, b2=body();"
     "await key('Escape'); E.ed.focus(); E.ed.select({id:bid(0),off:0}); await tick(150); const s0=sels().length; const cd=new DataTransfer(); CE('copy',cd); await tick(150); const ctxt=cd.getData('text/plain');"
     "await key('a',{ctrlKey:true}); const sa=sels().length;"
     "document.querySelector('[data-act=undo]').click(); await tick(250); document.querySelector('[data-act=undo]').click(); await tick(250); const n3=O().length; await key('Escape');"
     "return /^<div data-nexa-clip=\"/.test(html)&&n1===n0-1&&n2===n0&&pe.defaultPrevented&&!/nexa 개체/.test(b2)&&b2===b0&&s0===0&&!/nexa 개체/.test(ctxt)&&sa===0&&n3===n0||JSON.stringify({txt,n0,n1,n2,n3,pd:pe.defaultPrevented,b0:b0.slice(0,120),b2:b2.slice(0,120),s0,ctxt:ctxt.slice(0,60),sa})"),
    # 가드(c1adb90 - 1603708 에서 주석이 '입력칸 · 본문 편집기면 개체 키를 받지 않음' 가드를 삼켜 본문 Backspace 가 고른 개체를 지웠다 · node --check 로 못 잡는 꼴이라 판정으로 둔다)
    ("가드 - 개체를 고른 채 본문에 캐럿을 두고 Backspace · Delete = 개체 그대로(수 · 고른 것) · 키는 본문 편집기로 감",
     "await key('Escape'); await down(oe(0)); const n0=O().length, id0=O()[0].id, s0=sels(); E.ed.focus(); E.ed.select({id:bid(0),off:2}); await tick(150);"
     "const ed=document.querySelector('#ed'); const kd=(k)=>{const ev=new KeyboardEvent('keydown',{key:k,bubbles:true,cancelable:true});ed.dispatchEvent(ev);return ev;}; kd('Backspace'); await tick(150); kd('Delete'); await tick(200);"
     "const n1=O().length, still=O().some(o=>o.id===id0); await key('Escape');"
     "return s0.length===1&&n1===n0&&still||JSON.stringify({n0,n1,still,s0,ae:document.activeElement&&document.activeElement.id})"),
    ("가드 - 속성 패널 입력칸에 초점을 둔 채 Delete · 화살표 = 개체 그대로(수 · 자리)",
     "await key('Escape'); await down(oe(0)); const o=O()[0], n0=O().length; const SD=E.side&&E.side(); if(document.body.classList.contains('noside')) document.querySelector('#sideBtn').click(); if(SD) SD.showTab('props'); await tick(400);"
     "const i=document.querySelector('#sp-props input[data-ns]'); if(!i) return 'no props input'; i.focus(); for(const k of ['Delete','ArrowRight','ArrowDown']) i.dispatchEvent(new KeyboardEvent('keydown',{key:k,bubbles:true,cancelable:true})); await tick(250);"
     "const p=O().find(x=>x.id===o.id), n1=O().length; i.blur(); await tick(100); await key('Escape');"
     "return n1===n0&&p&&Math.abs(p.x-o.x)<0.01&&Math.abs(p.y-o.y)<0.01||JSON.stringify({n0,n1,o,p,inp:i.dataset.ns})"),
    ("여럿 고른 것 중 하나를 누르면 그것만 남음(n=1) · Esc - 고르기 풀림",
     "await down(oe(0)); const n=sels().length; await key('Escape'); return n===1&&sels().length===0||JSON.stringify([n,sels()])"),
    ("Delete - 고른 것 지움 · 바깥 누르면 풀림",
     "await down(oe(0)); await down(oe(1),{shiftKey:true}); await key('Delete'); const n=O().length; await shape('타원'); const s1=sels().length;"
     "document.querySelector('#ed').dispatchEvent(new MouseEvent('mousedown',{bubbles:true})); await tick(100); return n===0&&s1===1&&sels().length===0||JSON.stringify([n,s1,sels()])"),
]


def order_steps(kind):
    """개체 겹침 순서 단축키(공용 NexaObjects order 훅 · 36661ba · 3b10e9f) - 실제 클릭 · 실제 키.
    목록 순서 · 화면(DOM) 순서 · 세 개가 겹친 자리 맨 위(elementFromPoint)가 함께 바뀌고, 바뀔 것이 없으면 실행 취소 단계도 없다"""
    pg = kind == "page"
    ids = ["A", "B", "C"] if pg else ["r1", "r2", "r3"]
    sel_el = (lambda i: f"q('.pg-obj[data-id=\"{i}\"]')") if pg else (lambda i: f"q('#draws .drw[data-did=\"{i}\"]')")
    G = ("const w=(n)=>new Promise(r=>setTimeout(r,n)), q=(s)=>document.querySelector(s), qa=(s)=>[...document.querySelectorAll(s)]; "
         "const P=(type,X,Y)=>({method:'Input.dispatchMouseEvent',params:{type,x:Math.round(X),y:Math.round(Y),button:type==='mouseMoved'?'none':'left',buttons:type==='mousePressed'?1:0,clickCount:1},wait:40}); "
         "const els=()=>[" + ",".join(sel_el(i) for i in ids) + "]; "
         + ("const L=()=>(NexaPageEditor.S.deck.objects||[]).map(o=>o.id).join(''); const dom=()=>qa('#objs > .pg-obj').map(e=>e.dataset.id).join(''); "
            "const top=()=>{ const rs=els().map(e=>e.getBoundingClientRect()); const x=(Math.max(...rs.map(r=>r.left))+Math.min(...rs.map(r=>r.right)))/2, y=(Math.max(...rs.map(r=>r.top))+Math.min(...rs.map(r=>r.bottom)))/2; const e=document.elementFromPoint(x,y); return e&&e.closest('.pg-obj')?e.closest('.pg-obj').dataset.id:null; }; "
            "const sel=()=>qa('.pg-obj.nx-sel').map(e=>e.dataset.id).join(''); " if pg else
            "const L=()=>(NexaSheet.S.deck.sheets[0].drawings||[]).map(d=>d.id).join(''); const dom=()=>qa('#draws .drw').map(e=>e.dataset.did).join(''); "
            "const top=()=>{ const rs=els().map(e=>e.getBoundingClientRect()); const x=(Math.max(...rs.map(r=>r.left))+Math.min(...rs.map(r=>r.right)))/2, y=(Math.max(...rs.map(r=>r.top))+Math.min(...rs.map(r=>r.bottom)))/2; const e=document.elementFromPoint(x,y); return e&&e.closest('.drw')?e.closest('.drw').dataset.did:null; }; "
            "const sel=()=>[...(NexaSheet.S.drawSel||[])].join(''); ")
         + "const ST=()=>({L:L(), dom:dom(), top:top(), sel:sel()}); ")
    a, b, c = ids
    fwd, front, back, undo = KEY("]", "BracketRight", 221, 2), KEY("]", "BracketRight", 221, 3), KEY("[", "BracketLeft", 219, 3), KEY("z", "KeyZ", 90, 2)
    lab = "페이지" if pg else "시트"

    def want(order, ttop):
        return (G + f"await w(500); const s=ST(); return (s.L==={order!r} && s.dom==={order!r} && s.top==={ttop!r} && s.sel==={a!r}) || JSON.stringify(s);")
    ready = ("await until(()=>window.NexaPageEditor&&NexaPageEditor.S&&NexaPageEditor.S.deck&&" if pg else "await until(()=>window.NexaSheet&&NexaSheet.S&&NexaSheet.S.deck&&") + "els().every(Boolean),15000); "
    pick = G + ready + f"const e={sel_el(a)}; e.scrollIntoView({{block:'center'}}); await w(200); const r=e.getBoundingClientRect(); const X=r.left+8, Y=r.top+8; return JSON.stringify([P('mouseMoved',X,Y),P('mousePressed',X,Y),P('mouseReleased',X,Y)]);"
    return [
        {"name": f"[겹침 순서 · {lab}] {a} 실제 클릭(고름) → Ctrl+] → 목록 · 화면 순서 {b}{a}{c} · 겹친 자리 맨 위 {c} · 고른 표시 그대로", "cdpJs": pick, "cdp": fwd, "js": want(b + a + c, c)},
        {"name": f"  Ctrl+] → {b}{c}{a} · 맨 위 {a}(화면 겹침도 바뀜 - 3b10e9f)", "cdp": fwd, "js": want(b + c + a, a)},
        {"name": f"  Alt+Ctrl+[ → {a}{b}{c}(맨 뒤) · 맨 위 {c}", "cdp": back, "js": want(a + b + c, c)},
        {"name": f"  Ctrl+Z → {b}{c}{a} · 맨 위 {a}", "cdp": undo, "js": want(b + c + a, a)},
        {"name": f"  되돌린 뒤 다시 누르지 않고 이미 맨 앞에서 Alt+Ctrl+] → 그대로(되돌린 뒤에도 고른 개체가 키를 받음 - 7391493)", "cdp": front, "js": want(b + c + a, a)},
        {"name": f"  Ctrl+Z → {b}{a}{c}(바뀔 것이 없던 키는 실행 취소 단계를 만들지 않음)", "cdp": undo, "js": want(b + a + c, c)},
        {"name": f"  되돌린 뒤 다시 누르지 않고 Ctrl+] → {b}{c}{a} · 맨 위 {a}(개체 키가 본문으로 가지 않음)", "cdp": fwd, "js": want(b + c + a, a)},
    ]


def save_key_steps(kind):
    """Ctrl+S 공용(NexaShell.keys · bundle92) - 본문 · 격자 밖(개체를 고른 뒤 · 찾기 창 · 칸 편집 중)에서도 실제 Ctrl+S 가 저장하고 브라우저 저장 창을 막는다.
    키 직전 덱 제목을 바꿔(자동 저장은 걸리지 않음) 키 뒤 1.5초 안 PUT 수 · 창 bubble 에서 본 defaultPrevented 를 본다"""
    pg = kind == "page"
    SX = "NexaPageEditor.S" if pg else "NexaSheet.S"
    G = ("const w=(n)=>new Promise(r=>setTimeout(r,n)), q=(s)=>document.querySelector(s); "
         "const P=(type,X,Y)=>({method:'Input.dispatchMouseEvent',params:{type,x:Math.round(X),y:Math.round(Y),button:type==='mouseMoved'?'none':'left',buttons:type==='mousePressed'?1:0,clickCount:1},wait:40}); "
         "const C=(X,Y)=>[P('mouseMoved',X,Y),P('mousePressed',X,Y),P('mouseReleased',X,Y)]; "
         "if(!window.__k92){ window.__k92=1; window.__puts=[]; window.__keys=[]; const of=window.fetch; "
         "window.fetch=function(u,o){ if(o&&o.method==='PUT'&&/\\/api\\/deck\\//.test(String(u))) window.__puts.push(performance.now()); return of.apply(this,arguments); }; "
         "window.addEventListener('keydown',(e)=>{ if((e.ctrlKey||e.metaKey)&&(e.key||'').toLowerCase()==='s') window.__keys.push({t:performance.now(),dp:e.defaultPrevented}); }); } "
         f"await until(()=>{SX}&&{SX}.deck,15000); {SX}.deck.title='Ctrl+S 시험 '+(window.__mk=(window.__mk||0)+1); ")
    want = ("const w=(n)=>new Promise(r=>setTimeout(r,n)); await w(1500); const k=window.__keys.slice(-1)[0]; const n=k?window.__puts.filter(t=>t>=k.t-5).length:-1; "
            "return (k && k.dp && n===1) || JSON.stringify({dp:k&&k.dp, puts:n, a:document.activeElement&&(document.activeElement.id||document.activeElement.tagName)});")
    cs, esc = KEY("s", "KeyS", 83, 2), KEY("Escape", "Escape", 27)
    # Ctrl+Shift+S · Ctrl+Alt+S 는 저장하지 않는다(ffefded · bundle93) - 두 키 모두 창 bubble defaultPrevented 아님 · 그 뒤 PUT 0 · 글 그대로
    css_cas = KEY("s", "KeyS", 83, 10) + KEY("s", "KeyS", 83, 3)
    mark = "window.__k0=window.__keys.length; window.__p0=window.__puts.length; "

    def no_save(txt):  # txt = 그대로여야 할 글을 돌려주는 JS 식
        return ("const w=(n)=>new Promise(r=>setTimeout(r,n)), q=(s)=>document.querySelector(s); await w(1500); const ks=window.__keys.slice(window.__k0); const n=window.__puts.length-window.__p0; "
                f"const t={txt}; return (ks.length===2 && ks.every(k=>!k.dp) && n===0 && t===window.__t0) || JSON.stringify({{ks, puts:n, t, t0:window.__t0}});")

    def endclk(sel, txt):  # 그 요소의 마지막 글자 오른쪽 끝을 실제로 누른다(캐럿을 둔다)
        return (G + mark + f"window.__t0={txt}; const b=q('{sel}'); b.scrollIntoView({{block:'center'}}); await w(200); const tw=document.createTreeWalker(b,NodeFilter.SHOW_TEXT); let t,l=null; while((t=tw.nextNode())) l=t; "
                "const r=document.createRange(); r.setStart(l,l.data.length-1); r.setEnd(l,l.data.length); const x=r.getBoundingClientRect(); return JSON.stringify(C(x.right-1, x.top+x.height/2));")
    if pg:
        tb, tg, tq = ("(q('#ed [data-id=\"u01\"]')||{}).textContent", "(q('.pg-obj[data-id=\"G\"]')||{}).textContent", "(q('#ed [data-id=\"q11\"]')||{}).textContent")
        return [
            {"name": "[Ctrl+S 공용 · 페이지] 글상자 G 테두리를 눌러 개체를 고른 뒤 Ctrl+S → 저장 1번 · 브라우저 저장 창 막힘(전에는 본문 · 칸 밖에서 저장 안 됨 - bundle92)",
             "cdpJs": G + "const e=q('.pg-obj[data-id=\"G\"]'); e.scrollIntoView({block:'center'}); await w(200); const r=e.getBoundingClientRect(); return JSON.stringify(C(r.left+1.5, r.top+r.height/2));", "cdp": cs, "js": want},
            {"name": "  찾기 창(Ctrl+F) 입력 칸에서 Ctrl+S → 저장 1번", "cdpJs": G + "return JSON.stringify([]);", "cdp": KEY("f", "KeyF", 70, 2) + cs, "js": want},
            {"name": "  (Esc - 찾기 닫기)", "cdp": esc, "js": "return true;"},
            {"name": "[Ctrl+Shift/Alt+S 저장 안 함 · 페이지] 본문 끝에 캐럿 → Ctrl+Shift+S · Ctrl+Alt+S → 저장 0 · 브라우저 기본 동작 그대로 · 글 그대로(전에는 Shift · Alt 를 안 봐 저장 - bundle93)",
             "cdpJs": endclk('#ed [data-id=\"u01\"]', tb), "cdp": css_cas, "js": no_save(tb)},
            {"name": "  표 칸 q11 끝에 캐럿 → 같은 두 키 → 저장 0 · 글 그대로", "cdpJs": endclk('#ed [data-id=\"q11\"]', tq), "cdp": css_cas, "js": no_save(tq)},
            {"name": "  글상자 G 글 끝에 캐럿 → 같은 두 키 → 저장 0 · 글 그대로", "cdpJs": endclk('.pg-obj[data-id=\"G\"]', tg), "cdp": css_cas, "js": no_save(tg)},
            {"name": "  (Esc)", "cdp": esc, "js": "return true;"},
        ]
    return [
        {"name": "[Ctrl+S 공용 · 시트] B2 에 'x'(칸 편집 중) → Ctrl+S → 저장 1번 · 브라우저 저장 창 막힘(전에는 격자에서 편집 중이 아닐 때만)",
         "cdpJs": G + "const c=q('#grid td[data-r=\"1\"][data-c=\"1\"]'); c.scrollIntoView({block:'center'}); await w(100); const r=c.getBoundingClientRect(); return JSON.stringify(C(r.left+r.width/2, r.top+r.height/2));",
         "cdp": KEY("x", "KeyX", 88, text="x") + cs, "js": want},
        {"name": "  Esc(편집 취소)", "cdp": esc, "js": "return true;"},
        {"name": "[Ctrl+Shift/Alt+S 저장 안 함 · 시트] 격자 B2 를 고른 뒤 Ctrl+Shift+S · Ctrl+Alt+S → 저장 0 · 칸 값 그대로 · 편집 시작 안 함(전에는 Ctrl+Shift+S 가 저장 - 03a4747)",
         "cdpJs": G + mark + "window.__t0=String(NexaSheet.S.deck.sheets[0].cells.B2||''); const c=q('#grid td[data-r=\"1\"][data-c=\"1\"]'); c.scrollIntoView({block:'center'}); await w(100); const r=c.getBoundingClientRect(); return JSON.stringify(C(r.left+r.width/2, r.top+r.height/2));",
         "cdp": css_cas, "js": no_save("String(NexaSheet.S.deck.sheets[0].cells.B2||'')+(NexaSheet.S.edit?' (편집 중)':'')")},
    ]


def slide_save_doc():
    """slide_save_steps 의 슬라이드 덱 pgsave - 글 상자 e1(서식 있는 글 편집) · 표 e2(colW 는 이미 mm 값 - [1,1] 비율이면 편집 뒤 너비를 다시 재 한 번 더 저장한다)"""
    return {"id": "pgsave", "title": "편집 중 저장 시험", "slides": [{"id": "s1", "elements": [
        {"id": "e1", "type": "text", "x": 80, "y": 60, "w": 700, "h": 100, "text": "가나다"},
        {"id": "e2", "type": "table", "x": 80, "y": 220, "w": 500, "h": 100, "rows": [["열 1", "열 2"], ["값", "값"]], "colW": [270, 230], "size": 16}]}]}


def slide_save_steps():
    """슬라이드 글 · 표 칸 편집 중 Ctrl+S(6b9a2bb) - 편집 상자가 키를 모두 막아(stopPropagation) 저장도 안 되고 브라우저 저장 창이 떴다.
    이제 편집을 끝내(친 글 반영) 저장 1번 · Ctrl+Shift+S 는 저장하지 않고 편집 계속. 편집 상자에 단 듣개로 defaultPrevented 를 본다(창까지 올라오지 않음)"""
    G = ("const w=(n)=>new Promise(r=>setTimeout(r,n)), q=(s)=>document.querySelector(s); "
         "if(!window.__k93){ window.__k93=1; window.__puts=[]; const of=window.fetch; "
         "window.fetch=function(u,o){ if(o&&o.method==='PUT'&&/\\/api\\/deck\\//.test(String(u))) window.__puts.push(performance.now()); return of.apply(this,arguments); }; } "
         "await until(()=>window.NexaStudioLink&&NexaStudioLink.S&&NexaStudioLink.S.deck&&q('#stage [data-id=\"e2\"]'),15000); ")

    def dbl(eid, fx, fy):  # 실제 더블클릭으로 편집을 시작
        return (G + "const P2=(type,X,Y,n)=>({method:'Input.dispatchMouseEvent',params:{type,x:Math.round(X),y:Math.round(Y),button:'left',buttons:type==='mousePressed'?1:0,clickCount:n},wait:40}); "
                f"const e=q('#stage [data-id=\"{eid}\"]'); const r=e.getBoundingClientRect(); const X=r.left+r.width*{fx}, Y=r.top+r.height*{fy}; "
                "return JSON.stringify([P2('mousePressed',X,Y,1),P2('mouseReleased',X,Y,1),P2('mousePressed',X,Y,2),P2('mouseReleased',X,Y,2)]);")
    # 편집이 자리 잡은 뒤(0.8초) 편집 상자에 듣개를 단다
    hook = ("const w=(n)=>new Promise(r=>setTimeout(r,n)), q=(s)=>document.querySelector(s); await w(800); const ed=q('#stage .editor'); window.__dp=[]; window.__ed0=!!ed; "
            "if(ed) ed.addEventListener('keydown',(e)=>{ if((e.ctrlKey||e.metaKey)&&(e.key||'').toLowerCase()==='s') setTimeout(()=>window.__dp.push(e.defaultPrevented),0); }); "
            "window.__p0=window.__puts.length; return JSON.stringify([]);")

    def res(eid, cond):  # cond 는 o(아래 값)를 보는 JS 식
        return ("const w=(n)=>new Promise(r=>setTimeout(r,n)), q=(s)=>document.querySelector(s); await w(1500); const L=NexaStudioLink.S; "
                "const sv=await (await fetch('/api/deck/pgsave')).json(); const el=sv.slides[0].elements.find(x=>x.id==='" + eid + "'); "
                "const o={ed0:window.__ed0, ed:!!q('#stage .editor'), editing:!!L.editing, puts:window.__puts.length-window.__p0, dp:window.__dp, sv:JSON.stringify(el.text||el.rows)}; "
                f"return ({cond}) || JSON.stringify(o);")
    cs, css, esc = KEY("s", "KeyS", 83, 2), KEY("s", "KeyS", 83, 10), KEY("Escape", "Escape", 27)
    end, tx = KEY("End", "End", 35), KEY("X", "KeyX", 88, text="X")
    saved = "o.ed0 && !o.ed && !o.editing && o.puts===1 && o.dp.length===1 && o.dp[0]===true && o.sv.includes('{t}X')"
    kept = "o.ed0 && o.ed && o.editing && o.puts===0 && o.dp.length===1 && o.dp[0]===false"
    return [
        {"name": "[편집 중 Ctrl+S · 슬라이드] 글 상자 e1 을 더블클릭(편집)", "cdpJs": dbl("e1", 0.1, 0.5), "js": "await new Promise(r=>setTimeout(r,900)); return !!document.querySelector('#stage .editor');"},
        {"name": "  0.8초 뒤 End · X · Ctrl+S → 편집 끝 · 저장 1번 · 서버 덱에 '가나다X' · 브라우저 저장 창 막힘(전에는 편집 상자가 키를 막아 저장 0 - 6b9a2bb)",
         "cdpJs": hook, "cdp": end + tx + cs, "js": res("e1", saved.replace("{t}", "가나다"))},
        {"name": "  다시 편집 → 안 고치고 Ctrl+S → 편집 끝 · 오류 없음", "cdpJs": dbl("e1", 0.1, 0.5), "js": "await new Promise(r=>setTimeout(r,900)); return true;"},
        {"name": "    (결과)", "cdpJs": hook, "cdp": cs, "js": res("e1", "o.ed0 && !o.ed && !o.editing && o.puts===0 && o.dp[0]===true")},
        {"name": "  다시 편집 → Ctrl+Shift+S → 저장 0 · 편집 계속", "cdpJs": dbl("e1", 0.1, 0.5), "js": "await new Promise(r=>setTimeout(r,900)); return true;"},
        {"name": "    (결과)", "cdpJs": hook, "cdp": css, "js": res("e1", kept)},
        {"name": "    (Esc)", "cdp": esc, "js": "await new Promise(r=>setTimeout(r,600)); return !document.querySelector('#stage .editor');"},
        {"name": "[편집 중 Ctrl+S · 슬라이드] 표 e2 첫 칸을 더블클릭(칸 편집)", "cdpJs": dbl("e2", 0.1, 0.25), "js": "await new Promise(r=>setTimeout(r,900)); return !!document.querySelector('#stage .editor');"},
        {"name": "  0.8초 뒤 End · X · Ctrl+S → 편집 끝 · 저장 1번 · 서버 덱 칸 '열 1X'", "cdpJs": hook, "cdp": end + tx + cs, "js": res("e2", saved.replace("{t}", "열 1"))},
        {"name": "  다시 칸 편집 → Ctrl+Shift+S → 저장 0 · 편집 계속", "cdpJs": dbl("e2", 0.1, 0.25), "js": "await new Promise(r=>setTimeout(r,900)); return true;"},
        {"name": "    (결과)", "cdpJs": hook, "cdp": css, "js": res("e2", kept)},
        {"name": "    (Esc)", "cdp": esc, "js": "await new Promise(r=>setTimeout(r,600)); return !document.querySelector('#stage .editor');"},
    ]


def slide_link_doc():
    """slide_link_steps 의 덱 pglink - 운영 덱처럼 머리 오른쪽 위 작은 글 링크 3개 한 줄(h1) + 요소 링크 · 없는 장 · 링크 없는 글 · 표 칸 글 링크 · 시트 연결 표(K1 - el.link 객체)"""
    sl = lambda i, els=None: {"id": i, "elements": els or [{"id": "t" + i, "type": "text", "x": 80, "y": 80, "w": 600, "h": 80, "text": "장 " + i}]}  # noqa: E731
    first = [
        {"id": "h1", "type": "text", "x": 820, "y": 16, "w": 440, "h": 30, "size": 12, "align": "right",
         "text": "[[link:#3|요구사항 List]] · [[link:#s07|참고 자료]] · [[link:https://example.com/plan|설계/구현 목록]]"},
        {"id": "L1", "type": "rect", "x": 80, "y": 120, "w": 200, "h": 80, "fill": "#ddeeff", "text": "도형", "link": "#3"},
        {"id": "L3", "type": "text", "x": 560, "y": 120, "w": 200, "h": 60, "text": "없는 장", "link": "#999"},
        {"id": "N1", "type": "text", "x": 80, "y": 240, "w": 300, "h": 60, "text": "링크 없음"},
        {"id": "T1", "type": "table", "x": 80, "y": 400, "w": 500, "h": 120, "rows": [["[[link:#4|넷째 장]]", "가"], ["나", "다"]], "colW": [250, 250], "size": 16},
        {"id": "K1", "type": "table", "x": 640, "y": 400, "w": 400, "h": 120, "rows": [["a", "b"], ["1", "2"]], "colW": [200, 200], "size": 16,
         "link": {"deck": "pglinkS", "tab": "S", "range": "A1:B2"}},
    ]
    return {"id": "pglink", "title": "링크 Ctrl+클릭 시험", "slides": [sl("s01", first), sl("s02"), sl("s03"), sl("s04"), sl("s07")]}


def slide_link_steps():
    """슬라이드 편집 화면에서 링크 Ctrl+클릭 = 이동(dcd3600) - 전에는 발표 화면에서만 이동하고 편집 화면에서는 선택에 더해졌다.
    #번호 · #슬라이드id = 그 장 · 웹 주소 = 새 탭(window.open 을 가로채 인자만 본다) · 없는 장 = 알림만 · 링크 요소 Shift+클릭 = 선택 더하기 · 시트 연결(객체)은 링크 아님(발표 화면도)"""
    G = ("const w=(n)=>new Promise(r=>setTimeout(r,n)), q=(s)=>document.querySelector(s); "
         "const PX=(type,X,Y,m)=>({method:'Input.dispatchMouseEvent',params:{type,x:Math.round(X),y:Math.round(Y),modifiers:m||0,button:type==='mouseMoved'?'none':'left',buttons:type==='mousePressed'?1:0,clickCount:1},wait:50}); "
         "if(!window.__o96){ window.__o96=1; window.__open=[]; window.open=function(){ window.__open.push([...arguments].map(String)); return null; }; } "
         "await until(()=>window.NexaStudioLink&&NexaStudioLink.S&&NexaStudioLink.S.deck&&q('#stage [data-id=\"h1\"]'),15000); ")

    def clk(sel, m=2):
        return (G + f"const e=q('{sel}'); const r=e.getBoundingClientRect(); const X=r.left+r.width/2, Y=r.top+r.height/2; window.__o0=window.__open.length; "
                f"const t=q('#toast'); if(t) t.textContent=''; return JSON.stringify([PX('mouseMoved',X,Y,{m}),PX('mousePressed',X,Y,{m}),PX('mouseReleased',X,Y,{m})]);")

    def res(cond):
        return ("const w=(n)=>new Promise(r=>setTimeout(r,n)), q=(s)=>document.querySelector(s); await w(700); const L=NexaStudioLink.S; "
                "const o={cur:L.cur, open:window.__open.slice(window.__o0), toast:(q('#toast')||{}).textContent||'', sel:L.sel, multi:(L.multi||[]).slice()}; "
                f"return ({cond}) || JSON.stringify(o);")
    home = {"name": "  (1장으로 - 레일 첫 썸네일)", "cdpJs": clk('#left .thumb[data-i="0"]', 0), "js": res("o.cur===0")}
    H1 = '#stage [data-id="h1"]'
    return [
        {"name": "[링크 Ctrl+클릭 · 슬라이드] 머리 줄 '요구사항 List'(#3) Ctrl+클릭 → 3장으로(전에는 편집 화면에서 선택에 더함 - dcd3600)", "cdpJs": clk(H1 + ' [data-link="#3"]'), "js": res("o.cur===2 && !o.open.length")},
        home,
        {"name": "  머리 줄 '참고 자료'(#s07 - 슬라이드 id) → 5장으로", "cdpJs": clk(H1 + ' [data-link="#s07"]'), "js": res("o.cur===4 && !o.open.length")},
        home,
        {"name": "  머리 줄 '설계/구현 목록'(https) → 새 탭 · 장은 그대로", "cdpJs": clk(H1 + ' [data-link^="https"]'), "js": res("o.cur===0 && o.open.length===1 && o.open[0][0]==='https://example.com/plan' && o.open[0][1]==='_blank'")},
        {"name": "  표 칸 글 링크 '넷째 장'(#4) → 4장으로", "cdpJs": clk('#stage [data-id="T1"] [data-link="#4"]'), "js": res("o.cur===3")},
        home,
        {"name": "  요소 링크 #999(없는 장) → 알림만 · 이동 없음", "cdpJs": clk('#stage [data-id="L3"]'), "js": res("o.cur===0 && /#999/.test(o.toast) && !o.open.length")},
        {"name": "  링크 없는 N1 을 고른 뒤 링크 요소 L1 Shift+클릭 → 선택에 더함(이동 없음)", "cdpJs": clk('#stage [data-id="N1"]', 0), "js": res("o.sel==='N1'")},
        {"name": "    (Shift+클릭)", "cdpJs": clk('#stage [data-id="L1"]', 8), "js": res("o.cur===0 && o.sel==='N1' && o.multi.includes('L1')")},
        {"name": "  시트 연결 표 K1(링크 = 객체) Ctrl+클릭 → 이동 · 새 탭 없음", "cdpJs": clk('#stage [data-id="K1"]'), "js": res("o.cur===0 && !o.open.length")},
        {"name": "  발표(Shift+F5) 중 K1 을 눌러도 빈 탭이 열리지 않음(전에는 '[object Object]' 탭)", "cdp": KEY("F5", "F5", 116, 8),
         "js": "await new Promise(r=>setTimeout(r,1500)); return document.querySelector('#present').classList.contains('show');"},
        {"name": "    (K1 누름)", "cdpJs": clk('#present [data-id="K1"]', 0), "js": res("!o.open.length")},
        {"name": "    (Esc)", "cdp": KEY("Escape", "Escape", 27), "js": "await new Promise(r=>setTimeout(r,800)); return !document.querySelector('#present').classList.contains('show');"},
    ]


def slide_link_hint_doc():
    """slide_link_hint_steps 의 덱 pglinkh - slide_link_doc 와 같은 내용(링크 Ctrl+클릭 시험이 장을 옮기므로 따로 둔다)"""
    d = slide_link_doc()
    d["id"], d["title"] = "pglinkh", "링크 알림 시험"
    return d


def slide_link_hint_steps():
    """슬라이드 편집 화면 링크 알림(e0f25df) - Ctrl 을 누르고 있는 동안 링크 위 커서 = 손(body.lnk) · 떼거나 창을 떠나면 없어짐 · 글 편집 중에는 안 붙음 ·
    링크에 머무르면 title('Ctrl+클릭 = 슬라이드 #3 로 이동' · '… 열기') · 시트 연결(객체)은 없음 · 저장되는 덱에는 안 들어감 · 영어 화면은 영어. 실제 키 · 마우스"""
    G = ("const w=(n)=>new Promise(r=>setTimeout(r,n)), q=(s)=>document.querySelector(s); "
         "await until(()=>window.NexaStudioLink&&NexaStudioLink.S&&NexaStudioLink.S.deck&&q('#stage [data-id=L1]'),15000); ")
    K = lambda t, key, code, vk, m=0: {"method": "Input.dispatchKeyEvent", "params": {"type": t, "key": key, "code": code, "windowsVirtualKeyCode": vk, "modifiers": m}, "wait": 60}  # noqa: E731
    cd, cu = [K("rawKeyDown", "Control", "ControlLeft", 17, 2)], [K("keyUp", "Control", "ControlLeft", 17)]
    esc = [K("rawKeyDown", "Escape", "Escape", 27), K("keyUp", "Escape", "Escape", 27)]
    ctrl_s = cd + [K("rawKeyDown", "s", "KeyS", 83, 2), K("keyUp", "s", "KeyS", 83, 2)] + cu

    def res(cond, pre=""):
        return ("const w=(n)=>new Promise(r=>setTimeout(r,n)), q=(s)=>document.querySelector(s); await w(400); " + pre +
                "const cur=(e)=>e?getComputedStyle(e).cursor:null; const tt=(s)=>{ const e=q(s); return e?e.title:null; }; "
                "const o={lnk:document.body.classList.contains('lnk'), L1:cur(q('#stage [data-id=L1]')), h1a:cur(q('#stage [data-id=h1] [data-link]')), N1:cur(q('#stage [data-id=N1]')), editing:!!NexaStudioLink.S.editing, "
                "tL1:tt('#stage [data-id=L1]'), tH:tt('#stage [data-id=h1] [data-link^=https]'), tK1:tt('#stage [data-id=K1]')}; "
                f"return ({cond}) || JSON.stringify(o);")

    def hover(sel):
        return (G + f"const e=q('{sel}'); const r=e.getBoundingClientRect(); const X=Math.round(r.left+Math.min(12,r.width/2)), Y=Math.round(r.top+r.height/2); "
                "return JSON.stringify([{method:'Input.dispatchMouseEvent',params:{type:'mouseMoved',x:X-30,y:Y+200,button:'none'},wait:60},{method:'Input.dispatchMouseEvent',params:{type:'mouseMoved',x:X,y:Y,button:'none'},wait:150}]);")
    dbl = (G + "const e=q('#stage [data-id=N1]'); const r=e.getBoundingClientRect(); const X=Math.round(r.left+r.width/2), Y=Math.round(r.top+r.height/2); "
           "const M=(type,c)=>({method:'Input.dispatchMouseEvent',params:{type,x:X,y:Y,button:'left',buttons:type==='mousePressed'?1:0,clickCount:c},wait:40}); "
           "return JSON.stringify([M('mouseMoved',1),M('mousePressed',1),M('mouseReleased',1),M('mousePressed',2),M('mouseReleased',2)]);")
    return [
        {"name": "[링크 알림 · 슬라이드] Ctrl 누름 → 링크 요소 · 글 속 링크 조각 커서 = 손 · 링크 없는 요소는 그대로(e0f25df)", "cdpJs": G + "return JSON.stringify([]);", "cdp": cd,
         "js": res("o.lnk && o.L1==='pointer' && o.h1a==='pointer' && o.N1!=='pointer'")},
        {"name": "  Ctrl 뗌 → 원래 커서", "cdp": cu, "js": res("!o.lnk && o.L1!=='pointer' && o.h1a!=='pointer'")},
        {"name": "  Ctrl 누른 채 창을 떠남(blur) → 손 모양이 남지 않음", "cdpJs": G + "return JSON.stringify([]);", "cdp": cd,
         "js": res("!o.lnk && o.L1!=='pointer'", "window.dispatchEvent(new Event('blur')); await w(200); ")},
        {"name": "    (Ctrl 뗌)", "cdp": cu, "js": res("!o.lnk")},
        {"name": "  글 편집 중 Ctrl 누름 → 손 모양 안 붙음", "cdpJs": dbl, "cdp": cd, "js": res("o.editing && !o.lnk")},
        {"name": "    (Ctrl 뗌 · Esc 두 번)", "cdp": cu + esc + esc, "js": res("!o.editing && !o.lnk")},
        {"name": "  요소 링크 L1(#3)에 머무름 → title 'Ctrl+클릭 = 슬라이드 #3 로 이동'", "cdpJs": hover("#stage [data-id=L1]"), "js": res("o.tL1==='Ctrl+클릭 = 슬라이드 #3 로 이동'")},
        {"name": "  글 속 링크 조각(https)에 머무름 → title '… 열기'", "cdpJs": hover("#stage [data-id=h1] [data-link^=https]"), "js": res("o.tH==='Ctrl+클릭 = https://example.com/plan 열기'")},
        {"name": "  시트 연결 표 K1 에 머무름 → title 없음(링크 아님)", "cdpJs": hover("#stage [data-id=K1]"), "js": res("!o.tK1")},
        {"name": "  Ctrl+S → 저장된 덱에 title 글이 없음", "cdpJs": G + "return JSON.stringify([]);", "cdp": ctrl_s,
         "js": "await new Promise(r=>setTimeout(r,1200)); const j=await (await fetch('/api/deck/pglinkh',{cache:'no-store'})).text(); return (j.length>500 && !j.includes('Ctrl+클릭 =')) || j.slice(0,300);"},
    ]


def slide_link_hint_en_steps():
    """영어 화면(?lang=en)에서 링크 title 이 영어(en.js patterns) - 끝에 언어 설정을 지워 같은 시나리오 뒤 화면에 남지 않게 한다"""
    G = ("const w=(n)=>new Promise(r=>setTimeout(r,n)), q=(s)=>document.querySelector(s); "
         "await until(()=>window.NexaStudioLink&&NexaStudioLink.S&&NexaStudioLink.S.deck&&q('#stage [data-id=L1]'),15000); ")

    def hover(sel):
        return (G + f"const e=q('{sel}'); const r=e.getBoundingClientRect(); const X=Math.round(r.left+Math.min(12,r.width/2)), Y=Math.round(r.top+r.height/2); "
                "return JSON.stringify([{method:'Input.dispatchMouseEvent',params:{type:'mouseMoved',x:X-30,y:Y+200,button:'none'},wait:60},{method:'Input.dispatchMouseEvent',params:{type:'mouseMoved',x:X,y:Y,button:'none'},wait:150}]);")
    tt = "await new Promise(r=>setTimeout(r,500)); const t=(s)=>(document.querySelector(s)||{}).title; "
    return [
        {"name": "[링크 알림 · 영어 화면] L1 에 머무름 → 'Ctrl+click = go to slide #3'", "cdpJs": hover("#stage [data-id=L1]"),
         "js": tt + "const v=t('#stage [data-id=L1]'); return v==='Ctrl+click = go to slide #3' || v;"},
        {"name": "  https 조각 → 'Ctrl+click = open https://example.com/plan'", "cdpJs": hover("#stage [data-id=h1] [data-link^=https]"),
         "js": tt + "const v=t('#stage [data-id=h1] [data-link^=https]'); return v==='Ctrl+click = open https://example.com/plan' || v;"},
        {"name": "  (언어 설정 지움 - 뒤 화면은 기본 언어)", "js": "try { localStorage.removeItem('nexa-lang'); } catch (e) {} return true;"},
    ]


def table_frag_doc():
    """table_frag_steps 의 문서 pgtfrag - 1단 · 머리글 행이 있는 70행 표 T(3쪽에 걸침) · 머리글 없는 N · 머리글 칸이 합쳐진(AB · C) P"""
    import page_doc
    cell = lambda cid, t: {"id": cid, "blocks": [{"id": cid + "p", "type": "p", "runs": [{"t": t}]}]}  # noqa: E731

    def tb(tid, head=True, span=False):
        rows = []
        if head:
            rows.append({"id": tid + "h", "head": True, "cells": [dict(cell(tid + "hAB", "머리AB"), colspan=2), cell(tid + "hC", "머리C")] if span else [cell(f"{tid}h{c}", f"머리{'ABC'[c]}") for c in range(3)]})
        rows += [{"id": f"{tid}r{r}", "cells": [cell(f"{tid}r{r}c{c}", f"{tid}{r}-{'ABC'[c]}") for c in range(3)]} for r in range(1, 71)]
        return {"id": tid, "type": "table", "cols": [34, 33, 33], "rows": rows}
    d = page_doc.new_page("pgtfrag", "이어진 표 조각 열 고르기")
    d["blocks"] = [{"id": "p0", "type": "p", "runs": [{"t": "첫 문단"}]}, tb("T"), {"id": "p1", "type": "p", "runs": [{"t": "가운데"}]}, tb("N", head=False),
                   {"id": "p2", "type": "p", "runs": [{"t": "끝"}]}, tb("P", span=True)]
    return d


def table_frag_steps():
    """쪽을 넘어 이어진 표 조각의 위 가장자리에서 열 · 표 전체 고르기(bc1fad8) - 전에는 표 상자 맨 위에서만 됐다. 실제 마우스.
    반복 머리글 행(사본) 칸 오른쪽 클릭 = 원래 머리글 칸의 메뉴(머리글 칸이 합쳐진 표도 cellIndex 로 맞는 칸)"""
    G = ("const w=(n)=>new Promise(r=>setTimeout(r,n)), q=(s)=>document.querySelector(s); "
         "const PX=(type,X,Y,m,b)=>({method:'Input.dispatchMouseEvent',params:{type,x:Math.round(X),y:Math.round(Y),modifiers:m||0,button:b===2?'right':(type==='mouseMoved'?'none':'left'),buttons:type==='mousePressed'?(b||1):0,clickCount:1},wait:60}); "
         "const TB=(tid)=>{ const td=q('#ed td[data-id^=\"'+tid+'r1c\"]'); return td&&td.closest('table'); }; "
         "const FRS=(tid)=>{ const tb=TB(tid); const a=[tb.querySelector('tr')]; for(const g of tb.querySelectorAll('tr.pg-gaprow')) if(g.nextElementSibling) a.push(g.nextElementSibling); return a; }; "
         "const CX=(tid,col,k)=>{ const tr=FRS(tid)[k]; let c=0; for(const td of tr.children){ const s=td.colSpan||1; if(col>=c&&col<c+s){ const r=td.getBoundingClientRect(); return r.left+r.width*((col-c)+0.5)/s; } c+=s; } return null; }; "
         "await until(()=>window.NexaPageEditor&&NexaPageEditor.S&&NexaPageEditor.S.deck&&TB('T')&&TB('T').querySelector('tr.pg-gaprow'),15000); ")

    def edge(tid, k, col, dy, m=0, dx=None, hover=False):
        xs = f"TB('{tid}').getBoundingClientRect().left+({dx})" if dx is not None else f"CX('{tid}',{col},{k})"
        ev = "[PX('mouseMoved',X,Y,M)]" if hover else "[PX('mouseMoved',X,Y,M),PX('mousePressed',X,Y,M),PX('mouseReleased',X,Y,M)]"
        return G + f"const tr=FRS('{tid}')[{k}]; tr.scrollIntoView({{block:'center'}}); await w(250); const X={xs}, Y=tr.getBoundingClientRect().top+({dy}), M={m}; return JSON.stringify({ev});"

    def rrep(tid, k, col):  # k 번째 조각 머리의 반복 머리글 사본 col 번째 칸을 오른쪽 클릭
        return G + (f"const tr=FRS('{tid}')[{k}]; tr.scrollIntoView({{block:'center'}}); await w(250); const r=tr.children[{col}].getBoundingClientRect(); const X=r.left+r.width/2, Y=r.top+r.height/2, M=0; "
                    "return JSON.stringify([PX('mouseMoved',X,Y),PX('mousePressed',X,Y,0,2),PX('mouseReleased',X,Y,0,2)]);")

    def res(cond):
        return ("await new Promise(r=>setTimeout(r,400)); const S=NexaPageEditor.S, cs=S.csel; const b=(id)=>S.deck.blocks.find(x=>x.id===id); "
                "const o={tpick:document.body.dataset.tpick||'', line:cs&&cs.line, tid:cs&&cs.tid, n:cs&&cs.ids.length, csel:document.querySelectorAll('#ed .pg-csel').length, rep:document.querySelectorAll('#ed tr.pg-headrep .pg-csel').length, "
                "T:b('T').rows[0].cells.map(c=>c.id), menu:[...document.querySelectorAll('.menu button')].map(x=>x.textContent.replace('✓','').trim()+(x.disabled?'(X)':''))}; "
                f"return ({cond}) || JSON.stringify(o);")
    col = lambda tid, a, z, n: f"o.line && o.line.what==='col' && o.line.a==={a} && o.line.z==={z} && o.tid==='{tid}' && o.n==={n} && o.csel==={n} && o.rep===0"  # noqa: E731
    pick = ("const bt=[...document.querySelectorAll('.menu button')].find(x=>x.textContent.trim().startsWith('오른쪽에 열 넣기')); if(bt) bt.click(); await new Promise(r=>setTimeout(r,900)); ")
    return [
        {"name": "[이어진 표 조각 · 페이지] 둘째 쪽 조각 위 가장자리(반복 머리글 위 5px) B열 → 커서 ↓ · 누르면 B열 전체(모든 쪽 · 사본 제외 - 전에는 표 맨 위에서만 - bc1fad8)",
         "cdpJs": edge("T", 1, 1, -5), "js": res("o.tpick==='col' && " + col("T", 1, 1, 71))},
        {"name": "  셋째 쪽 조각 C열 Shift+누르기 → B~C", "cdpJs": edge("T", 2, 2, -5, m=8), "js": res(col("T", 1, 2, 142))},
        {"name": "  둘째 쪽 조각 왼쪽 위 모서리 → 표 전체", "cdpJs": edge("T", 1, 0, -5, dx=-6), "js": res("o.line && o.line.what==='table' && o.n===213")},
        {"name": "  머리글 행 없는 표 N 의 둘째 쪽 조각(첫 실제 행 위) B열 → B열 전체", "cdpJs": edge("N", 1, 1, -5), "js": res(col("N", 1, 1, 70))},
        {"name": "  쪽 사이 빈 행 한가운데에서는 열 구역 아님(커서 그대로)",
         "cdpJs": G + "const g=TB('T').querySelector('tr.pg-gaprow'); g.scrollIntoView({block:'center'}); await w(250); const r=g.getBoundingClientRect(); return JSON.stringify([PX('mouseMoved',CX('T',1,1),r.top+r.height/2)]);",
         "js": res("o.tpick===''")},
        {"name": "  반복 머리글 사본 C칸 오른쪽 클릭 → 원래 C칸 메뉴('오른쪽 칸과 합치기' 꺼짐)", "cdpJs": rrep("T", 1, 2), "js": res("o.menu.includes('오른쪽 칸과 합치기(X)') && o.menu.includes('오른쪽에 열 넣기')")},
        {"name": "    '오른쪽에 열 넣기' → 새 열이 C 오른쪽(끝)", "js": pick + res("o.T.length===4 && o.T[2]==='Th2' && !/^Th/.test(o.T[3])")},
        {"name": "    Ctrl+Z → 3열", "cdp": KEY("z", "KeyZ", 90, 2), "js": res("o.T.length===3 && o.T.join()==='Th0,Th1,Th2'")},
        {"name": "  머리글 칸이 합쳐진 표 P - 사본 둘째 칸(C) 오른쪽 클릭 → C 기준 메뉴(열 1개 · 오른쪽 합치기 꺼짐)", "cdpJs": rrep("P", 1, 1), "js": res("o.menu.includes('오른쪽 칸과 합치기(X)') && o.menu.includes('열 지우기')")},
        {"name": "    (Esc)", "cdp": KEY("Escape", "Escape", 27), "js": "return true;"},
        {"name": "    사본 첫 칸(AB) 오른쪽 클릭 → AB 기준 메뉴(열 2개 · 오른쪽 합치기 켬)", "cdpJs": rrep("P", 1, 0), "js": res("o.menu.includes('오른쪽 칸과 합치기') && o.menu.includes('열 2개 지우기')")},
        {"name": "    (Esc)", "cdp": KEY("Escape", "Escape", 27), "js": "return true;"},
    ]


def recent_color_doc():
    """recent_color_steps 의 문서 pgrcol - 문단 p0 + 표 tb 2×2"""
    import page_doc
    cell = lambda cid, t: {"id": cid, "blocks": [{"id": cid + "p", "type": "p", "runs": [{"t": t}]}]}  # noqa: E731
    d = page_doc.new_page("pgrcol", "최근 쓴 색 시험")
    d["blocks"] = [{"id": "p0", "type": "p", "runs": [{"t": "가나다라마바"}]},
                   {"id": "tb", "type": "table", "cols": [50, 50], "rows": [{"id": "r1", "cells": [cell("c11", "가"), cell("c12", "나")]}, {"id": "r2", "cells": [cell("c21", "다"), cell("c22", "라")]}]},
                   {"id": "p1", "type": "p", "runs": [{"t": "끝"}]}]
    return d


def recent_color_steps(kind):
    """공용 색 창 '최근 쓴 색'(cf841bb) - 표준 색에 없는 #rrggbb 를 직접 고르면 localStorage nexa-recent-colors 에 남아 다음에 '최근 쓴 색' 줄로(세 편집기 공용).
    페이지 표 칸 선 색 · 시트 셀 서식 창 글자색 · 채우기도 브라우저 색 입력 대신 공용 색 창. 색 값 입력(브라우저 색 창)만 JS, 나머지는 실제 클릭.
    끝에 최근 색을 비운다(같은 시험 안의 다음 화면이 견본 수를 세는 곳에 영향이 없게)"""
    G = ("const w=(n)=>new Promise(r=>setTimeout(r,n)), q=(s)=>document.querySelector(s); "
         "const PX=(type,X,Y)=>({method:'Input.dispatchMouseEvent',params:{type,x:Math.round(X),y:Math.round(Y),button:type==='mouseMoved'?'none':'left',buttons:type==='mousePressed'?1:0,clickCount:1},wait:50}); "
         "const VIS=(b)=>{ if(b&&!b.getBoundingClientRect().width){ const P=b.closest('.nx-morepop'); const M=P&&P.parentNode.querySelector(':scope > .nx-more'); if(M) M.click(); } return b; }; const CL=(el)=>{ if(!el) return []; el=VIS(el); el.scrollIntoView({block:'nearest'}); const r=el.getBoundingClientRect(); const X=r.left+r.width/2, Y=r.top+r.height/2; return [PX('mouseMoved',X,Y),PX('mousePressed',X,Y),PX('mouseReleased',X,Y)]; }; ")
    LS = "JSON.parse(localStorage.getItem('nexa-recent-colors')||'[]')"

    def clk(expr, pre=""):
        return G + pre + f"return JSON.stringify(CL({expr}));"

    def res(cond, extra=""):
        return ("const w=(n)=>new Promise(r=>setTimeout(r,n)), q=(s)=>document.querySelector(s); await w(500); const m=q('.menu.nx-color'); "
                "const o={ls:" + LS + ", menu:!!m, rec:m?[...m.querySelectorAll('.nx-recent [data-nc]')].map(x=>x.dataset.nc):[], z:m?getComputedStyle(m).zIndex:'', "
                "top:m?(()=>{ const r=m.getBoundingClientRect(); const e=document.elementFromPoint(r.left+r.width/2,r.top+8); return !!(e&&m.contains(e)); })():false" + extra + "}; "
                f"return ({cond}) || JSON.stringify(o);")
    custom = lambda v: G + f"const inp=q('.menu.nx-color input[type=color]'); if(inp) inp.value='{v}'; return JSON.stringify(CL(q('.menu.nx-color [data-nc-apply]')));"  # noqa: E731
    std = "q('.menu.nx-color').querySelectorAll('.nx-pal:not(.pal) [data-nc]')[2]"
    if kind == "page":
        PW = "await until(()=>window.NexaPageEditor&&NexaPageEditor.S&&NexaPageEditor.S.deck&&q('#ed [data-id=\"p0\"]'),15000); "
        sel = "const e=q('#ed [data-id=\"p0\"]'); e.closest('[contenteditable]').focus(); getSelection().setBaseAndExtent(e,0,e,e.childNodes.length); await w(200); "
        run0 = ", run:NexaPageEditor.S.deck.blocks.find(x=>x.id==='p0').runs.map(r=>r.c||'-').join()"
        tb = (", bdlg:!!q('.menu.nx-border'), bc:(q('.menu.nx-border [data-nbd-c]')||{}).title||'', "
              "tb:JSON.stringify(NexaPageEditor.S.deck.blocks.find(x=>x.id==='tb').rows[0].cells[0].border||{})")
        return [
            {"name": "[최근 쓴 색 · 페이지] (최근 색 비움)", "js": PW.replace("await until", "const q=(s)=>document.querySelector(s); await until") + "localStorage.removeItem('nexa-recent-colors'); return true;"},
            {"name": "  p0 글자를 고르고 서식 줄 글자색 → 공용 색 창(최근 줄 없음)", "cdpJs": clk("(q('#fmtMarks .nx-cb-more[data-mark=\"c\"]')||q('#fmtMarks [data-mark=\"c\"]'))", PW + sel), "js": res("o.menu && !o.rec.length && !o.ls.length")},
            {"name": "  직접 고르기 #123456 → [이 색 쓰기] → 글자에 적용 · 최근 쓴 색에 남음(cf841bb)", "cdpJs": custom("#123456"), "js": res("!o.menu && o.ls.join()==='#123456' && o.run==='#123456'", run0)},
            {"name": "  다시 열기 → '최근 쓴 색' 줄에 #123456", "cdpJs": clk("(q('#fmtMarks .nx-cb-more[data-mark=\"c\"]')||q('#fmtMarks [data-mark=\"c\"]'))", PW + sel), "js": res("o.rec.join()==='#123456'")},
            {"name": "  표준 색 견본을 고르면 최근 쓴 색은 그대로", "cdpJs": clk(std), "js": res("!o.menu && o.ls.join()==='#123456'")},
            {"name": "[표 칸 선 색 · 페이지] 칸 '가' 누름 → 속성 탭", "cdpJs": clk("q('#ed [data-id=\"c11p\"]')"), "js": "return true;"},
            {"name": "    (속성 탭)", "cdpJs": clk("q('#sideTabs [data-stab=\"props\"]')"), "js": res("!!q('#sp-props [data-bdmenu]')")},
            {"name": "  칸 절 분리형 '테두리' ▾ 누름 → 공용 테두리 창(0.26.7 - 세 화면 같은 창)", "cdpJs": clk("q('#sp-props [data-bdmenu]')"), "js": res("o.bdlg", tb)},
            {"name": "  창의 선 색 단추 누름 → 브라우저 색 창 대신 공용 색 창(최근 줄 #123456)", "cdpJs": clk("q('.menu.nx-border [data-nbd-c]')"), "js": res("!o.bdlg && o.menu && o.rec.join()==='#123456'", tb)},
            {"name": "  최근 #123456 → 테두리 창이 그 색으로 다시 뜸(색 단추 #123456)", "cdpJs": clk("q('.menu.nx-color .nx-recent [data-nc]')"), "js": res("o.bdlg && /#123456/i.test(o.bc)", tb)},
            {"name": "    (창의 '바깥') → 칸 테두리 색 #123456 · 창 닫힘", "cdpJs": clk("q('.menu.nx-border [data-nbd-w=\"box\"]')"), "js": res("!o.bdlg && o.tb.includes('#123456')", tb)},
            {"name": "  ([요청] 탭으로 되돌림 - 고른 탭이 기억되어 같은 시험의 뒤 화면이 속성 탭으로 시작하지 않게)", "cdpJs": clk("q('#sideTabs [data-stab=\"reqs\"]')"),
             "js": "await new Promise(r=>setTimeout(r,300)); return !!document.querySelector('#sideTabs [data-stab=\"reqs\"].on');"},
        ]
    SW = "await until(()=>window.NexaSheet&&NexaSheet.S&&NexaSheet.S.deck&&q('#grid td[data-r=\"1\"][data-c=\"1\"]'),15000); "
    dlg = (", dlg:!!q('.fmtDlg'), fillOn:(q('.fmtDlg [data-k=\"fillOn\"]')||{}).checked, fill:(q('.fmtDlg [data-k=\"fill\"]')||{}).value, "
           "b2:JSON.stringify((NexaSheet.S.deck.sheets[0].cells||{}).B2||'')")
    return [
        {"name": "[최근 쓴 색 · 시트] B2 고름 → 도구 줄 글자색 → 페이지에서 고른 #123456 이 최근 줄에(편집기 공용)", "cdpJs": clk("q('#grid td[data-r=\"1\"][data-c=\"1\"]')", SW), "js": "return true;"},
        {"name": "    (글자색 단추)", "cdpJs": clk("q('#tools [data-t=\"color\"]')"), "js": res("o.menu && o.rec.join()==='#123456'")},
        {"name": "  최근 #123456 누름 → B2 글자색 #123456(대문자 hex - 직접 고른 것과 같은 꼴)", "cdpJs": clk("q('.menu.nx-color .nx-recent [data-nc]')"), "js": res("!o.menu && o.b2.includes('\"color\":\"#123456\"')", dlg)},
        {"name": "[셀 서식 창 색 · 시트] Ctrl+1 → 채우기 입력 누름 → 공용 색 창이 대화 상자 위(z 120)", "cdp": KEY("1", "Digit1", 49, 2), "js": res("o.dlg", dlg)},
        {"name": "    (채우기 입력)", "cdpJs": clk("q('.fmtDlg [data-k=\"fill\"]')"), "js": res("o.menu && o.z==='120' && o.top", dlg)},
        {"name": "  표준 색 견본 → '지정' 켜짐 · 값", "cdpJs": clk(std), "js": res("!o.menu && o.dlg && o.fillOn && o.fill==='#7f7f7f'", dlg)},
        {"name": "  다시 열어 Esc → 색 창만 닫힘(서식 창은 남음)", "cdpJs": clk("q('.fmtDlg [data-k=\"fill\"]')"), "js": res("o.menu", dlg)},
        {"name": "    (Esc)", "cdp": KEY("Escape", "Escape", 27), "js": res("!o.menu && o.dlg", dlg)},
        {"name": "  다시 열어 '채우기 없음' → '지정' 꺼짐", "cdpJs": clk("q('.fmtDlg [data-k=\"fill\"]')"), "js": res("o.menu", dlg)},
        {"name": "    (채우기 없음)", "cdpJs": clk("q('.menu.nx-color [data-nc-none]')"), "js": res("!o.menu && o.dlg && !o.fillOn", dlg)},
        {"name": "  글자색 입력을 눌러 색 창을 띄운 채 [취소] → 서식 창 · 색 창 둘 다 닫힘", "cdpJs": clk("q('.fmtDlg [data-k=\"color\"]')"), "js": res("o.menu", dlg)},
        {"name": "    ([취소])", "cdpJs": clk("[...document.querySelectorAll('.fmtDlg button')].find(x=>x.textContent.trim()==='취소')"), "js": res("!o.menu && !o.dlg", dlg)},
        {"name": "  (최근 색 비움 - 뒤 화면의 견본 수에 영향 없게)", "js": "localStorage.removeItem('nexa-recent-colors'); return true;"},
    ]


def multicol_table_doc():
    """multicol_table_steps 의 문서 pgmcol - 2단 구역 안에 머리글 행 있는 50행 표 C(둘째 단 머리에 사본) · 그 뒤 1단"""
    import page_doc
    cell = lambda cid, t: {"id": cid, "blocks": [{"id": cid + "p", "type": "p", "runs": [{"t": t}]}]}  # noqa: E731
    rows = [{"id": "Ch", "head": True, "cells": [cell(f"Ch{c}", f"머리{'ABC'[c]}") for c in range(3)]}]
    rows += [{"id": f"Cr{r}", "cells": [cell(f"Cr{r}c{c}", f"C{r}-{'ABC'[c]}") for c in range(3)]} for r in range(1, 51)]
    d = page_doc.new_page("pgmcol", "다단 표 조각 고르기")
    d["blocks"] = [{"id": "p0", "type": "p", "runs": [{"t": "첫 문단"}]}, {"id": "bk1", "type": "break", "kind": "section", "columns": {"count": 2, "gap": 8}},
                   {"id": "C", "type": "table", "cols": [34, 33, 33], "rows": rows},
                   {"id": "bk2", "type": "break", "kind": "section", "columns": {"count": 1, "gap": 8}}, {"id": "p9", "type": "p", "runs": [{"t": "끝"}]}]
    return d


def multicol_table_steps():
    """다단 구역에서 옆 단으로 옮겨진 표 조각의 가장자리 고르기(3fdb2c8) - 조각마다 위 = 열 · 왼쪽(단 사이 틈) = 행 · 모서리 = 표 전체. 실제 마우스.
    행은 누른 그 행(같은 높이의 첫 단 행이 아니라)이어야 한다"""
    G = ("const w=(n)=>new Promise(r=>setTimeout(r,n)), q=(s)=>document.querySelector(s); "
         "const PX=(type,X,Y,m)=>({method:'Input.dispatchMouseEvent',params:{type,x:Math.round(X),y:Math.round(Y),modifiers:m||0,button:type==='mouseMoved'?'none':'left',buttons:type==='mousePressed'?1:0,clickCount:1},wait:60}); "
         "const TB=()=>{ const td=q('#ed td[data-id=\"Cr1c0\"]'); return td&&td.closest('table'); }; "
         "const FR2=()=>TB().querySelector('tr.pg-colfirst'); "
         "await until(()=>window.NexaPageEditor&&NexaPageEditor.S&&NexaPageEditor.S.deck&&TB()&&TB().querySelector('tr.pg-colfirst'),15000); ")

    def top(col, dx=None, m=0):
        xs = "fr.getBoundingClientRect().left+(" + str(dx) + ")" if dx is not None else f"(()=>{{ const r=fr.children[{col}].getBoundingClientRect(); return r.left+r.width/2; }})()"
        return G + f"const fr=FR2(); fr.scrollIntoView({{block:'center'}}); await w(250); const X={xs}, Y=fr.getBoundingClientRect().top-5, M={m}; return JSON.stringify([PX('mouseMoved',X,Y,M),PX('mousePressed',X,Y,M),PX('mouseReleased',X,Y,M)]);"

    def left(nth):
        return (G + f"const fr=FR2(); let tr=fr; for(let i=0;i<{nth};i++) tr=tr.nextElementSibling; tr.scrollIntoView({{block:'center'}}); await w(250); "
                "window.__want=NexaPageEditor.S.deck.blocks.find(b=>b.id==='C').rows.findIndex(r=>r.id===tr.dataset.id); const r=tr.getBoundingClientRect(); const X=fr.getBoundingClientRect().left-8, Y=r.top+r.height/2; "
                "return JSON.stringify([PX('mouseMoved',X,Y),PX('mousePressed',X,Y),PX('mouseReleased',X,Y)]);")

    def res(cond):
        return ("await new Promise(r=>setTimeout(r,400)); const cs=NexaPageEditor.S.csel; "
                "const o={tpick:document.body.dataset.tpick||'', line:cs&&cs.line, tid:cs&&cs.tid, n:cs&&cs.ids.length, want:window.__want, rep:document.querySelectorAll('#ed tr.pg-headrep .pg-csel').length}; "
                f"return ({cond}) || JSON.stringify(o);")
    return [
        {"name": "[다단 표 조각 · 페이지] 2단 구역 둘째 단으로 옮겨진 조각 위 가장자리 B열 → B열 전체(51칸 · 사본 제외 - 전에는 둘째 단에서 안 됨 - 3fdb2c8)",
         "cdpJs": top(1), "js": res("o.tpick==='col' && o.line && o.line.what==='col' && o.line.a===1 && o.n===51 && o.rep===0")},
        {"name": "  둘째 단 조각 왼쪽(단 사이 틈) 셋째 행 → 누른 그 행(같은 높이의 첫 단 행이 아님)", "cdpJs": left(3), "js": res("o.tpick==='row' && o.line && o.line.what==='row' && o.line.a===o.want && o.want>3")},
        {"name": "  둘째 단 조각 왼쪽 위 모서리 → 표 전체", "cdpJs": top(0, dx=-6), "js": res("o.line && o.line.what==='table' && o.n===153")},
        {"name": "  둘째 단 C열 Shift+누르기(앞서 고른 줄 없음 → C열만) 뒤 첫 단 맨 위 A열 Shift → A~C", "cdpJs": top(2), "js": res("o.line && o.line.what==='col' && o.line.a===2")},
        {"name": "    (첫 단 맨 위 A열 Shift+누르기)", "cdpJs": G + "const tr=TB().querySelector('tr'); tr.scrollIntoView({block:'center'}); await w(250); const r=tr.children[0].getBoundingClientRect(); const X=r.left+r.width/2, Y=tr.getBoundingClientRect().top-5; return JSON.stringify([PX('mouseMoved',X,Y,8),PX('mousePressed',X,Y,8),PX('mouseReleased',X,Y,8)]);",
         "js": res("o.line && o.line.what==='col' && o.line.a===2 && o.line.z===0 && o.n===153")},
    ]


def headrep_dbl_doc():
    """headrep_dbl_steps 의 문서 pghrep - 3쪽 넘는 표 T(머리글 1행) · 머리글 칸 합친 P(AB · C) · 머리글 2행 H · 2단 구역 표 C"""
    import page_doc
    cell = lambda cid, t: {"id": cid, "blocks": [{"id": cid + "p", "type": "p", "runs": [{"t": t}]}]}  # noqa: E731

    def body(tid, n):
        return [{"id": f"{tid}r{r}", "cells": [cell(f"{tid}r{r}c{c}", f"{tid}{r}-{'ABC'[c]}") for c in range(3)]} for r in range(1, n + 1)]

    def head(tid, k="h", t="머리"):
        return {"id": tid + k, "head": True, "cells": [cell(f"{tid}{k}{c}", f"{t}{'ABC'[c]}") for c in range(3)]}
    tb = lambda tid, rows: {"id": tid, "type": "table", "cols": [34, 33, 33], "rows": rows}  # noqa: E731
    span = {"id": "Ph", "head": True, "cells": [dict(cell("PhAB", "머리AB"), colspan=2), cell("PhC", "머리C")]}
    d = page_doc.new_page("pghrep", "반복 머리글 두 번 누르기")
    d["blocks"] = [{"id": "p0", "type": "p", "runs": [{"t": "첫 문단"}]}, tb("T", [head("T")] + body("T", 110)), tb("P", [span] + body("P", 70)),
                   tb("H", [head("H"), head("H", "g", "둘째")] + body("H", 70)),
                   {"id": "bk1", "type": "break", "kind": "section", "columns": {"count": 2, "gap": 8}}, tb("C", [head("C")] + body("C", 50)),
                   {"id": "bk2", "type": "break", "kind": "section", "columns": {"count": 1, "gap": 8}}, {"id": "p9", "type": "p", "runs": [{"t": "끝"}]}]
    return d


def headrep_dbl_steps():
    """반복된 머리글 행(다음 쪽 · 옆 단의 보기 전용 사본) 칸을 두 번 누르면 원래 머리글 칸으로(63ebca2) - 초점 · 캐럿 · 화면 안 · 알림 ·
    이어 친 글자가 원래 칸과 모든 사본에. 한 번 누르기 · 본문 칸 두 번 누르기(낱말 고르기)는 그대로. 실제 마우스"""
    G = ("const w=(n)=>new Promise(r=>setTimeout(r,n)), q=(s)=>document.querySelector(s); "
         "const PX=(type,X,Y,cc)=>({method:'Input.dispatchMouseEvent',params:{type,x:Math.round(X),y:Math.round(Y),button:type==='mouseMoved'?'none':'left',buttons:type==='mousePressed'?1:0,clickCount:cc||1},wait:40}); "
         "const TB=(tid)=>{ const td=q('#ed td[data-id=\"'+tid+'r1c0\"]'); return td&&td.closest('table'); }; const REPS=(tid)=>[...TB(tid).querySelectorAll('tr.pg-headrep')]; "
         "await until(()=>window.NexaPageEditor&&NexaPageEditor.S&&NexaPageEditor.S.deck&&TB('T')&&TB('C')&&REPS('T').length>=2,15000); "
         "document.querySelectorAll('[class*=toast],#toast').forEach(e=>e.textContent=''); ")

    def at(tid, k, col, n=2):
        ev = ("[PX('mouseMoved',X,Y),PX('mousePressed',X,Y),PX('mouseReleased',X,Y),PX('mousePressed',X,Y,2),PX('mouseReleased',X,Y,2)]" if n == 2 else
              "[PX('mouseMoved',X,Y),PX('mousePressed',X,Y),PX('mouseReleased',X,Y)]")
        return G + f"const tr=REPS('{tid}')[{k}]; tr.scrollIntoView({{block:'center'}}); await w(300); const r=tr.children[{col}].getBoundingClientRect(); const X=r.left+r.width/2, Y=r.top+r.height/2; return JSON.stringify({ev});"

    def res(cond):
        return ("await new Promise(r=>setTimeout(r,600)); const a=document.activeElement, sel=getSelection(); const an=sel.anchorNode&&(sel.anchorNode.nodeType===1?sel.anchorNode:sel.anchorNode.parentElement); "
                "const cd=(e)=>{ const t=e&&e.closest&&e.closest('td[data-id],th[data-id]'); return t?t.dataset.id:null; }; "
                "const ce=document.querySelector('#ed [data-id=\"'+cd(an)+'\"]'), rr=ce&&ce.getBoundingClientRect(); "
                "const o={focus:cd(a), caret:cd(an), vis:!!rr&&rr.top>=0&&rr.bottom<=innerHeight, toast:[...document.querySelectorAll('[class*=toast],#toast')].some(e=>e.textContent.includes('반복된 머리글 행')), sel:String(sel)}; "
                f"return ({cond}) || JSON.stringify(o);")
    TXT = ("await new Promise(r=>setTimeout(r,900)); const S=NexaPageEditor.S; const ct=(c)=>c.blocks.map(k=>(k.runs||[]).map(r=>r.t).join('')).join('/'); "
           "const TB=(tid)=>{ const td=document.querySelector('#ed td[data-id=\"'+tid+'r1c0\"]'); return td&&td.closest('table'); }; "
           "const o={model:ct(S.deck.blocks.find(x=>x.id==='T').rows[0].cells[1]), reps:[...TB('T').querySelectorAll('tr.pg-headrep')].map(r=>r.children[1].textContent.trim())}; ")
    ok = lambda cid: res(f"o.focus==='{cid}' && o.caret==='{cid}' && o.vis && o.toast")  # noqa: E731
    return [
        {"name": "[반복 머리글 두 번 누르기 · 페이지] 둘째 쪽 머리글 사본 B칸 두 번 → 원래 머리글 칸 Th1 에 초점 · 캐럿 · 화면 안 · 알림(전에는 반응 없음 - 63ebca2)", "cdpJs": at("T", 0, 1), "js": ok("Th1")},
        {"name": "  이어서 'Z' → 원래 칸 'Z머리B' · 모든 사본에 반영", "cdp": INS("Z"),
         "js": TXT + "return (o.model==='Z머리B' && o.reps.length>=2 && o.reps.every(t=>t==='Z머리B')) || JSON.stringify(o);"},
        {"name": "  Ctrl+Z → '머리B' · 사본도", "cdp": KEY("z", "KeyZ", 90, 2), "js": TXT + "return (o.model==='머리B' && o.reps.every(t=>t==='머리B')) || JSON.stringify(o);"},
        {"name": "  셋째 쪽 사본 C칸 두 번 → Th2", "cdpJs": at("T", 1, 2), "js": ok("Th2")},
        {"name": "  머리글 칸 합친 표 P 사본 둘째 칸(C) 두 번 → PhC(칸 번호가 아니라 그 칸)", "cdpJs": at("P", 0, 1), "js": ok("PhC")},
        {"name": "  P 사본 첫 칸(AB 합침) 두 번 → PhAB", "cdpJs": at("P", 0, 0), "js": ok("PhAB")},
        {"name": "  머리글 2행 표 H 사본의 둘째 머리글 행 A칸 두 번 → 둘째 머리글 원래 칸 Hg0", "cdpJs": at("H", 1, 0), "js": ok("Hg0")},
        {"name": "  2단 구역 표 C 옆 단 사본 B칸 두 번 → Ch1", "cdpJs": at("C", 0, 1), "js": ok("Ch1")},
        {"name": "  (Esc)", "cdp": KEY("Escape", "Escape", 27), "js": "return true;"},
        {"name": "  사본 한 번 누르기 → 원래 칸으로 안 감 · 알림 없음(전과 같음)", "cdpJs": at("T", 0, 0, n=1), "js": res("!o.toast && o.focus!=='Th0' && o.caret!=='Th0'")},
        {"name": "  본문 칸 Tr5c1 두 번 → 낱말 고르기 · 알림 없음(전과 같음)",
         "cdpJs": G + "const td=q('#ed td[data-id=\"Tr5c1\"]'); td.scrollIntoView({block:'center'}); await w(300); const r=td.getBoundingClientRect(); const X=r.left+12, Y=r.top+r.height/2; "
                  "return JSON.stringify([PX('mouseMoved',X,Y),PX('mousePressed',X,Y),PX('mouseReleased',X,Y),PX('mousePressed',X,Y,2),PX('mouseReleased',X,Y,2)]);",
         "js": res("o.focus==='Tr5c1' && o.sel==='T5' && !o.toast")},
    ]


def undo_keys_slide_doc():
    """undo_keys_steps 의 슬라이드 덱 pgundoS - 글 상자 e1 · 둘째 장"""
    return {"id": "pgundoS", "title": "실행 취소 키 시험", "slides": [{"id": "s1", "elements": [{"id": "e1", "type": "text", "x": 100, "y": 100, "w": 400, "h": 80, "text": "글 상자"}]}, {"id": "s2", "elements": []}]}


def undo_keys_sheet_doc():
    """undo_keys_steps 의 시트 pgundoH"""
    return {"id": "pgundoH", "title": "실행 취소 키 시트", "kind": "sheet", "slides": [], "sheets": [{"id": "t01", "name": "S", "cells": {"A1": "값"}}]}


def undo_keys_steps(kind):
    """실행 취소 키 공용화(6ddacac - NexaShell.keys undo/redo/busy) - Ctrl+Z · Ctrl+Y · Ctrl+Shift+Z 가 한 번씩만(실행 취소 스택 길이) ·
    글 편집 중 · 발표 중 · 칸 편집 중에는 문서가 안 바뀜 · Ctrl+Alt+Z 는 아무 일 없음 · 시트는 초점이 격자 밖이어도 실행 취소 · 초점이 격자로 돌아옴. 실제 키 · 마우스"""
    cz, cy, csz, caz, esc = KEY("z", "KeyZ", 90, 2), KEY("y", "KeyY", 89, 2), KEY("Z", "KeyZ", 90, 10), KEY("z", "KeyZ", 90, 3), KEY("Escape", "Escape", 27)
    pause = [{"method": "Runtime.evaluate", "params": {"expression": "new Promise(r=>setTimeout(r,900))", "awaitPromise": True}}]
    M = ("const M=(type,X,Y,c)=>({method:'Input.dispatchMouseEvent',params:{type,x:Math.round(X),y:Math.round(Y),button:type==='mouseMoved'?'none':'left',buttons:type==='mousePressed'?1:0,clickCount:c||1},wait:50}); "
         "const C=(e,dbl)=>{ const r=e.getBoundingClientRect(); const X=r.left+r.width/2, Y=r.top+r.height/2; return JSON.stringify([M('mouseMoved',X,Y),M('mousePressed',X,Y),M('mouseReleased',X,Y)].concat(dbl?[M('mousePressed',X,Y,2),M('mouseReleased',X,Y,2)]:[])); }; ")
    if kind == "slide":
        G = ("const w=(n)=>new Promise(r=>setTimeout(r,n)), q=(s)=>document.querySelector(s); " + M +
             "await until(()=>window.NexaStudioLink&&NexaStudioLink.S&&NexaStudioLink.S.deck&&q('#stage [data-id=e1]'),15000); ")
        st = "NexaStudioLink.S"
        ex = "x:(NexaStudioLink.S.deck.slides[0].elements.find(e=>e.id==='e1')||{}).x, ed:!!NexaStudioLink.S.editing, pres:document.querySelector('#present').classList.contains('show')"
    else:
        G = ("const w=(n)=>new Promise(r=>setTimeout(r,n)), q=(s)=>document.querySelector(s); " + M +
             "await until(()=>window.NexaSheet&&NexaSheet.S&&NexaSheet.S.deck&&q('#editor'),15000); ")
        st = "NexaSheet.S"
        ex = "B2:String(((NexaSheet.S.deck.sheets[0]||{}).cells||{}).B2||''), edit:!!NexaSheet.S.edit, act:(document.activeElement||{}).id||''"

    def res(cond):
        return ("await new Promise(r=>setTimeout(r,500)); const S=" + st + "; const o={u:S.undo.length, r:S.redo.length, " + ex + "}; "
                f"return ({cond}) || JSON.stringify(o);")
    if kind == "slide":
        right = KEY("ArrowRight", "ArrowRight", 39)
        f5s = KEY("F5", "F5", 116, 8)
        return [
            {"name": "[실행 취소 키 · 슬라이드] e1 고름 · → 세 번 → 실행 취소 3단계(x 103)", "cdpJs": G + "return C(q('#stage [data-id=e1]'));", "cdp": right + right + right, "js": res("o.u===3 && o.r===0 && o.x===103")},
            {"name": "  Ctrl+Z → 한 번만(u 2 · r 1 · x 102 - 6ddacac 공용 처리)", "cdp": cz, "js": res("o.u===2 && o.r===1 && o.x===102")},
            {"name": "  Ctrl+Y → 다시 실행 한 번(u 3 · r 0)", "cdp": cy, "js": res("o.u===3 && o.r===0 && o.x===103")},
            {"name": "  Ctrl+Z · Ctrl+Shift+Z → 되돌린 뒤 다시 실행 한 번", "cdp": cz + csz, "js": res("o.u===3 && o.r===0 && o.x===103")},
            {"name": "  Ctrl+Alt+Z → 아무 일 없음", "cdp": caz, "js": res("o.u===3 && o.r===0 && o.x===103")},
            {"name": "    (Esc - 선택 풀기)", "cdp": esc, "js": res("!o.ed")},
            {"name": "  e1 두 번 눌러 글 편집", "cdpJs": G + "await w(600); return C(q('#stage [data-id=e1]'), true);", "cdp": pause, "js": res("o.ed")},
            {"name": "  편집 중 'ab' · Ctrl+Z → 편집 상자 안만(문서 u · r 그대로)", "cdp": INS("ab") + cz, "js": res("o.ed && o.u===3 && o.r===0 && o.x===103")},
            {"name": "    (Esc 두 번)", "cdp": esc + esc, "js": res("!o.ed")},
            {"name": "  발표(Shift+F5) 중 Ctrl+Z → 문서 그대로", "cdpJs": G + "const S=NexaStudioLink.S; window.__u=[S.undo.length,S.redo.length]; return JSON.stringify([]);", "cdp": f5s + pause + cz,
             "js": res("o.pres && o.u===window.__u[0] && o.r===window.__u[1] && o.x===103")},
            {"name": "    (Esc - 발표 끝)", "cdp": esc, "js": res("!o.pres")},
        ]
    return [
        {"name": "[실행 취소 키 · 시트] 격자 B2 '7' Enter → 실행 취소 1단계", "cdpJs": G + "q('#editor').focus(); return JSON.stringify([]);",
         "cdp": KEY("ArrowRight", "ArrowRight", 39) + KEY("ArrowDown", "ArrowDown", 40) + INS("7") + KEY("Enter", "Enter", 13, text="\r"), "js": res("o.u===1 && o.r===0 && o.B2==='7'")},
        {"name": "  Ctrl+Z → 한 번만(u 0 · r 1)", "cdp": cz, "js": res("o.u===0 && o.r===1 && o.B2===''")},
        {"name": "  Ctrl+Y → 한 번만", "cdp": cy, "js": res("o.u===1 && o.r===0 && o.B2==='7'")},
        {"name": "  Ctrl+Z · Ctrl+Shift+Z → 되돌린 뒤 다시 실행 한 번", "cdp": cz + csz, "js": res("o.u===1 && o.r===0 && o.B2==='7'")},
        {"name": "  Ctrl+Alt+Z → 아무 일 없음", "cdp": caz, "js": res("o.u===1 && o.r===0 && o.B2==='7'")},
        {"name": "  칸 편집 중('8') Ctrl+Z → 문서 그대로", "cdp": KEY("ArrowUp", "ArrowUp", 38) + INS("8") + cz, "js": res("o.edit && o.u===1 && o.r===0 && o.B2==='7'")},
        {"name": "    (Esc)", "cdp": esc, "js": res("!o.edit && o.B2==='7'")},
        {"name": "  옆 패널 [요청] 탭을 눌러 초점이 격자 밖 → Ctrl+Z → 실행 취소 · 초점이 격자로(6ddacac - 전에는 안 됨)", "cdpJs": G + "return C(q('[data-stab=reqs]'));",
         "cdp": cz, "js": res("o.u===0 && o.r===1 && o.B2==='' && o.act==='editor'")},
        {"name": "  도구 단추에 초점 → Ctrl+Y → 다시 실행 · 초점 격자", "cdpJs": G + "const b=q('#tools button'); b.focus(); return JSON.stringify([]);", "cdp": cy,
         "js": res("o.u===1 && o.r===0 && o.B2==='7' && o.act==='editor'")},
    ]


def undo_focus_doc():
    """undo_focus_steps 의 문서 pgundo - 표 tt 2×2(q11 '가' · q22 '라') · 글상자 G(표와 겹치지 않게 아래)"""
    import page_doc
    d = page_doc.new_page("pgundo", "되돌린 뒤 초점 시험")
    cell = lambda cid, pid, t: {"id": cid, "blocks": [{"id": pid, "type": "p", "runs": [{"t": t}]}]}  # noqa: E731
    d["blocks"] = [{"id": "u01", "type": "p", "runs": [{"t": "첫 문단 글"}]},
                   {"id": "tt", "type": "table", "cols": [50, 50], "rows": [{"id": "r1", "cells": [cell("c11", "q11", "가"), cell("c12", "q12", "나")]},
                                                                          {"id": "r2", "cells": [cell("c21", "q21", "다"), cell("c22", "q22", "라")]}]},
                   {"id": "u02", "type": "p", "runs": [{"t": "둘째 문단 글"}]}]
    d["objects"] = [{"id": "G", "type": "shape", "shape": "rect", "anchor": "u01", "rel": "page", "x": 120, "y": 170, "w": 50, "h": 20, "fill": "#fff",
                     "blocks": [{"id": "gb1", "type": "p", "runs": [{"t": "상자"}]}]}]
    return d


def undo_focus_steps():
    """표 칸 · 글상자 안에서 되돌린 뒤에도 그 자리에서 이어 친다(6983a15) - 실제 클릭 · 실제 키. pgundo = 표 tt(q11 '가' · q22 '라') + 글상자 G('상자').
    전에는 Ctrl+Z · Ctrl+Y 가 칸 · 글상자를 다시 그리며 초점이 빠져(BODY) 이어 친 글자가 버려졌다"""
    G = ("const w=(n)=>new Promise(r=>setTimeout(r,n)), q=(s)=>document.querySelector(s); "
         "const P=(type,X,Y)=>({method:'Input.dispatchMouseEvent',params:{type,x:Math.round(X),y:Math.round(Y),button:type==='mouseMoved'?'none':'left',buttons:type==='mousePressed'?1:0,clickCount:1},wait:40}); "
         "const tc=(s)=>{ const e=q(s); return e?e.textContent:null; }; "
         "const at=()=>{ const a=document.activeElement; if(!a||a===document.body) return 'BODY'; const o=a.closest&&a.closest('.pg-obj'); if(o) return 'obj:'+o.dataset.id; "
         "const c=a.closest&&a.id!=='ed'&&a.closest('#ed [data-id]'); return c?c.dataset.id:(a.id||a.tagName); }; "
         "const ST=()=>({q11:tc('#ed [data-id=\"q11\"]'), q22:tc('#ed [data-id=\"q22\"]'), G:tc('.pg-obj[data-id=\"G\"]'), at:at()}); ")

    def endclk(sel):  # 그 요소의 마지막 글자 오른쪽 끝을 실제로 누른다(쉬지 않고 - 자리가 바뀌면 실행 취소 묶음이 끊긴다 · 0708086)
        return (G + "await until(()=>window.NexaPageEditor&&NexaPageEditor.S&&NexaPageEditor.S.deck&&q('.pg-obj[data-id=\"G\"]'),15000); "
                f"const b=q('{sel}'); b.scrollIntoView({{block:'center'}}); await w(200); const tw=document.createTreeWalker(b,NodeFilter.SHOW_TEXT); let t,l=null; while((t=tw.nextNode())) l=t; "
                "const r=document.createRange(); r.setStart(l,l.data.length-1); r.setEnd(l,l.data.length); const x=r.getBoundingClientRect(); const X=x.right-1, Y=x.top+x.height/2; "
                "return JSON.stringify([P('mouseMoved',X,Y),P('mousePressed',X,Y),P('mouseReleased',X,Y)]);")

    def fast(*pairs):  # (선택자, 글자들) … - 자리를 먼저 잰 뒤 누르고 치기를 쉬지 않고 한 번에 보낸다(1.2초 안)
        js = (G + "await until(()=>window.NexaPageEditor&&NexaPageEditor.S&&NexaPageEditor.S.deck&&q('.pg-obj[data-id=\"G\"]'),15000); "
              "const KY=(c)=>{ const u=c.toUpperCase().charCodeAt(0); return [{method:'Input.dispatchKeyEvent',params:{type:'keyDown',key:c,code:'Key'+c.toUpperCase(),windowsVirtualKeyCode:u,nativeVirtualKeyCode:u,text:c},wait:20},"
              "{method:'Input.dispatchKeyEvent',params:{type:'keyUp',key:c,code:'Key'+c.toUpperCase(),windowsVirtualKeyCode:u,nativeVirtualKeyCode:u},wait:60}]; }; "
              "const PT=(sel)=>{ const b=q(sel); const tw=document.createTreeWalker(b,NodeFilter.SHOW_TEXT); let t,l=null; while((t=tw.nextNode())) l=t; const r=document.createRange(); r.setStart(l,l.data.length-1); r.setEnd(l,l.data.length); const x=r.getBoundingClientRect(); return [x.right-1, x.top+x.height/2]; }; "
              "q('#ed [data-id=\"tt\"]').scrollIntoView({block:'center'}); await w(200); const ev=[]; ")
        for i, (sel, _) in enumerate(pairs):
            js += f"const p{i}=PT('{sel}'); "
        for i, (_, chars) in enumerate(pairs):
            js += f"ev.push(P('mouseMoved',p{i}[0],p{i}[1]),P('mousePressed',p{i}[0],p{i}[1]),P('mouseReleased',p{i}[0],p{i}[1])); " + "".join(f"ev.push(...KY('{c}')); " for c in chars)
        return js + "return JSON.stringify(ev);"

    # 붙인 뒤부터 document 의 selectionchange 듣개 순증(같은 함수 add · remove 짝을 맞춘다) - 버려진 편집기가 남으면 늘어난다
    LH = (G + "if(!window.__lh){ window.__lh=1; const live=new Set(); window.__sc=()=>live.size; const a=document.addEventListener.bind(document), r=document.removeEventListener.bind(document); "
          "document.addEventListener=function(t,f,o){ if(t==='selectionchange') live.add(f); return a(t,f,o); }; document.removeEventListener=function(t,f,o){ if(t==='selectionchange') live.delete(f); return r(t,f,o); }; } ")

    def want(q11, q22, g, where):
        return G + f"await w(500); const s=ST(); return (s.q11==={q11!r} && s.q22==={q22!r} && s.G==={g!r} && s.at==={where!r}) || JSON.stringify(s);"
    tx = lambda c: KEY(c, "Key" + c.upper(), ord(c.upper()), text=c)  # noqa: E731
    undo, redo = KEY("z", "KeyZ", 90, 2), KEY("y", "KeyY", 89, 2)
    c11, c22 = '#ed [data-id="q11"]', '#ed [data-id="q22"]'
    return [
        {"name": "[되돌린 뒤 초점] 표 칸 q11 끝 실제 클릭 → 'kl' → '가kl' · 초점 칸 c11", "cdpJs": endclk(c11), "cdp": tx("k") + tx("l"), "js": want("가kl", "라", "상자", "c11")},
        {"name": "  Ctrl+Z → '가' · 초점이 그 칸에 남음(전에는 BODY - 6983a15)", "cdp": undo, "js": want("가", "라", "상자", "c11")},
        {"name": "  Ctrl+Y → '가kl' · 초점 c11", "cdp": redo, "js": want("가kl", "라", "상자", "c11")},
        {"name": "  'm' → '가klm'(이어 친 글자가 그 칸에 들어감)", "cdp": tx("m"), "js": want("가klm", "라", "상자", "c11")},
        {"name": "  q22 끝 클릭 'b' · q11 끝 클릭 'c' → Ctrl+Z → 'c' 빠짐 · 초점 c11", "cdpJs": endclk(c22), "cdp": tx("b"),
         "js": want("가klm", "라b", "상자", "c22")},
        {"name": "    (q11 끝 'c')", "cdpJs": endclk(c11), "cdp": tx("c"), "js": want("가klmc", "라b", "상자", "c11")},
        {"name": "    Ctrl+Z → '가klm' · 초점 c11", "cdp": undo, "js": want("가klm", "라b", "상자", "c11")},
        {"name": "  Ctrl+Z → 'b' 빠짐 · 초점이 고친 칸 c22 로 감", "cdp": undo, "js": want("가klm", "라", "상자", "c22")},
        {"name": "  'n' → '라n'", "cdp": tx("n"), "js": want("가klm", "라n", "상자", "c22")},
        {"name": "[되돌린 뒤 초점] 글상자 G 끝 실제 클릭 → 'xy' → '상자xy' · 초점 글상자", "cdpJs": endclk('.pg-obj[data-id="G"]'), "cdp": tx("x") + tx("y"), "js": want("가klm", "라n", "상자xy", "obj:G")},
        {"name": "  Ctrl+Z → '상자' · 초점이 글상자에 남음(전에는 BODY)", "cdp": undo, "js": want("가klm", "라n", "상자", "obj:G")},
        {"name": "  'z' → '상자z'", "cdp": tx("z"), "js": want("가klm", "라n", "상자z", "obj:G")},
        {"name": "  Ctrl+Z → Ctrl+Y → '상자z' · 초점 글상자 → 'w' → '상자zw'", "cdp": undo + redo + tx("w"), "js": want("가klm", "라n", "상자zw", "obj:G")},
        {"name": "[옮겨 치기] q11 'o' → 쉬지 않고 q22 'p' → 글상자 'q'(1.2초 안 · 한 번에 보냄)", "cdpJs": fast((c11, "o"), (c22, "p"), ('.pg-obj[data-id="G"]', "q")),
         "js": want("가klmo", "라np", "상자zwq", "obj:G")},
        {"name": "  Ctrl+Z → 'q' 만 되돌려짐 · 초점 글상자(자리가 바뀌면 묶음이 끊김 - 0708086)", "cdp": undo, "js": want("가klmo", "라np", "상자zw", "obj:G")},
        {"name": "  Ctrl+Z → 'p' 만 · 초점 c22", "cdp": undo, "js": want("가klmo", "라n", "상자zw", "c22")},
        {"name": "  Ctrl+Z → 'o' 만 · 초점 c11", "cdp": undo, "js": want("가klm", "라n", "상자zw", "c11")},
        {"name": "  같은 칸에서 빠르게 'rst' → Ctrl+Z 한 번에 빠짐(같은 자리는 전처럼 한 묶음)", "cdpJs": fast((c11, "rst")), "cdp": undo, "js": want("가klm", "라n", "상자zw", "c11")},
        {"name": "[편집기 정리] 칸에서 ('a' · Ctrl+Z) ×20 → 다시 그린 칸 · 글상자 편집기의 selectionchange 듣개가 그 수만큼만(칸 4 + 글상자 1 = 5 · 전에는 되돌릴 때마다 쌓임 - 6fabddd)",
         "cdpJs": LH + endclk(c11).replace(G, ""), "cdp": (tx("a") + undo) * 20,
         "js": G + "await w(700); const n=window.__sc(); window.__sc1=n; return (n===5 && ST().q11==='가klm') || JSON.stringify({sc:n, s:ST()});"},
        {"name": "  한 번 더 ('a' · Ctrl+Z) ×20 → 듣개 수 그대로", "cdp": (tx("a") + undo) * 20,
         "js": G + "await w(700); const n=window.__sc(); return (n===window.__sc1 && ST().q11==='가klm' && ST().at==='c11') || JSON.stringify({sc:n, was:window.__sc1, s:ST()});"},
        {"name": "  q22 오른쪽 클릭 → 행 지우기 → 지워진 칸의 편집기도 정리(듣개 = 남은 칸 2 + 글상자 1 = 3 · 전에는 5 그대로 - 9147baa)",
         "cdpJs": G + "const c=q('#ed [data-id=\"q22\"]'); c.scrollIntoView({block:'center'}); await w(200); const r=c.getBoundingClientRect(); "
                  "c.dispatchEvent(new MouseEvent('contextmenu',{bubbles:true,cancelable:true,clientX:r.left+5,clientY:r.top+5,button:2})); await w(300); "
                  "const b=[...document.querySelectorAll('.menu button')].find(x=>/^행.*지우기/.test(x.textContent.trim())); if(b) b.click(); return JSON.stringify([]);",
         "js": G + "await w(900); const n=window.__sc(), cells=document.querySelectorAll('#ed td[data-id], #ed th[data-id]').length; return (n===3 && cells===2 && ST().q22===null) || JSON.stringify({sc:n, cells, s:ST()});"},
        {"name": "  Ctrl+Z → 행이 돌아오고(듣개 = 칸 4 + 글상자 1) 돌아온 q22 에 'y'", "cdp": undo,
         "js": G + "await w(900); const n=window.__sc(); return (n===5 && ST().q22==='라n') || JSON.stringify({sc:n, s:ST()});"},
        {"name": "    (q22 'y')", "cdpJs": endclk(c22), "cdp": tx("y"), "js": want("가klm", "라ny", "상자zw", "c22")},
    ]


def cell_sweep_doc():
    """cell_sweep_steps 의 문서 pgsweep - 문단 u01 · 표 tt 2×2(c11 · c12 · c21 · c22) · 문단 u02(글상자 없음 - 듣개 수 = 칸 수)"""
    d = undo_focus_doc()
    d["id"], d["title"], d["objects"] = "pgsweep", "칸 편집기 정리 시험", []
    return d


def cell_sweep_steps():
    """칸 편집기 정리(3ac4189) - 편집을 거치지 않는 다시 그리기(밖의 변경 받기 · 기록 되돌리기) 뒤에도 사라진 칸의 편집기를 정리(selectionchange 듣개 수 = 남은 칸 수).
    전에는 다음 편집 때까지 남았다. 칸 나누기 → 합치기 → Ctrl+Z ×2 되풀이도 칸 수만큼만. 듣개 장치는 undo_focus_steps 와 같다(붙인 뒤의 add · remove 짝)"""
    G = ("const w=(n)=>new Promise(r=>setTimeout(r,n)), q=(s)=>document.querySelector(s), qa=(s)=>[...document.querySelectorAll(s)]; "
         "await until(()=>window.NexaPageEditor&&NexaPageEditor.S&&NexaPageEditor.S.deck&&q('#ed [data-id=\"q11\"]'),15000); const E=NexaPageEditor, S=E.S; "
         "if(!window.__lh){ window.__lh=1; const live=new Set(); window.__sc=()=>live.size; const a=document.addEventListener.bind(document), r=document.removeEventListener.bind(document); "
         "document.addEventListener=function(t,f,o){ if(t==='selectionchange') live.add(f); return a(t,f,o); }; document.removeEventListener=function(t,f,o){ if(t==='selectionchange') live.delete(f); return r(t,f,o); }; } "
         "const cells=()=>qa('#ed td[data-id], #ed th[data-id]').length; const idle=async()=>{ await until(async()=>!S.dirty&&!S.saving,10000); }; "
         "const ext=async(f)=>{ const r=await fetch('/api/deck/pgsweep',{cache:'no-store'}); const v=r.headers.get('X-Deck-Version'); const d=await r.json(); f(d, d.blocks.find(b=>b.id==='tt')); "
         "const p=await fetch('/api/deck/pgsweep?base='+v+'&merge=1',{method:'PUT',headers:{'Content-Type':'application/json','X-Nexa-Tab':'zz-other-tab'},body:JSON.stringify(d)}); return p.status; }; "
         "const R2={id:'r2',cells:[{id:'c21',blocks:[{id:'q21',type:'p',runs:[{t:'다'}]}]},{id:'c22',blocks:[{id:'q22',type:'p',runs:[{t:'라'}]}]}]}; ")
    pick = ("const pick=async(cid)=>{ const h=q('#ed td[data-id=\"'+cid+'\"] .pg-cell'); h.focus(); const rg=document.createRange(); rg.selectNodeContents(h); rg.collapse(true); getSelection().removeAllRanges(); getSelection().addRange(rg); "
            "document.dispatchEvent(new Event('selectionchange')); await w(450); E.side().showTab('props'); await w(300); }; "
            "const pt=async(sel)=>{ const b=q('#sp-props '+sel); if(!b||b.disabled) return false; b.click(); await w(450); return true; }; ")
    undo = KEY("z", "KeyZ", 90, 2)
    chk = "await w(800); const n=window.__sc(); return (n===cells() && cells()===4) || JSON.stringify({sc:n, cells:cells(), rows:S.deck.blocks.find(b=>b.id==='tt').rows.length});"
    cyc = (G + pick + "if(document.body.classList.contains('noside')) q('#sideBtn').click(); await w(200); window.prompt=()=>'2×2'; await pick('c11'); const a=await pt('[data-pt-act=split]'); "
           "const n1=cells(); const first=S.deck.blocks.find(b=>b.id==='tt').rows[0].cells[0].id; await pick(first); const b=await pt('[data-pt-act=merge-right]'); window.__cyc={a,b,n1,n2:cells()}; "
           "q('#ed td[data-id=\"'+first+'\"] .pg-cell').focus(); await w(200); return JSON.stringify([]);")
    return [
        {"name": "[칸 편집기 정리 · 다시 그리기] 듣개 장치 · 밖에서 첫 문단을 고침 → 다시 그린 뒤 듣개 = 칸 4",
         "js": G + "await w(500); const st=await ext((d)=>{ d.blocks[0].runs=[{t:'밖 고침 1'}]; }); await until(()=>(q('#ed [data-id=\"u01\"]')||{}).textContent==='밖 고침 1',8000); "
                   "await w(800); const n=window.__sc(); return (st===200 && n===4 && cells()===4) || JSON.stringify({st, sc:n, cells:cells()});"},
        {"name": "  밖에서 둘째 행을 지움 → 밖의 변경 받기 뒤(편집 없이) 듣개 = 남은 칸 2(3ac4189 - 전에는 다음 편집 때까지 남음)",
         "js": G + "const st=await ext((d,t)=>{ t.rows=t.rows.slice(0,1); }); await until(()=>cells()===2,8000); await w(800); const n=window.__sc(); "
                   "return (st===200 && n===2 && cells()===2) || JSON.stringify({st, sc:n, cells:cells()});"},
        {"name": "  밖에서 행을 되돌림 → 듣개 = 칸 4",
         "js": G + "const st=await ext((d,t)=>{ t.rows=[t.rows[0], R2]; }); await until(()=>cells()===4,8000); await w(800); const n=window.__sc(); "
                   "return (st===200 && n===4 && cells()===4) || JSON.stringify({st, sc:n, cells:cells()});"},
        {"name": "  기록 탭에서 행이 하나인 판으로 [되돌리기] → 듣개 = 남은 칸 2(3ac4189)",
         "js": G + "if(document.body.classList.contains('noside')) q('#sideBtn').click(); await w(200); window.confirm=()=>true; if(window.NexaDialog) NexaDialog.confirm=async()=>true; "
                   "const L=await (await fetch('/api/history/pgsweep',{cache:'no-store'})).json(); let f=null; for(const h of (Array.isArray(L)?L:[])){ const d=await (await fetch('/api/history/pgsweep?f='+encodeURIComponent(h.file),{cache:'no-store'})).json(); "
                   "const t=(d.blocks||[]).find(b=>b.id==='tt'); if(t&&t.rows.length===1){ f=h.file; break; } } if(!f) return JSON.stringify({nofile:true, n:(L||[]).length}); "
                   "E.side().showTab('hist'); await until(()=>qa('#sp-hist [data-hf]').some(b=>b.dataset.hf===f),8000); qa('#sp-hist [data-hf]').find(b=>b.dataset.hf===f).click(); "
                   "await until(()=>cells()===2,8000); await idle(); await w(800); const n=window.__sc(); return (n===2 && cells()===2) || JSON.stringify({f, sc:n, cells:cells()});"},
        {"name": "  (밖에서 행을 되돌림 · 듣개 = 칸 4)",
         "js": G + "await idle(); const st=await ext((d,t)=>{ t.rows=[t.rows[0], R2]; }); await until(()=>cells()===4,8000); await w(800); const n=window.__sc(); "
                   "return (st===200 && n===4) || JSON.stringify({st, sc:n, cells:cells()});"},
    ] + [
        {"name": f"  칸 나누기 2×2 → 오른쪽과 합치기 → Ctrl+Z ×2 ({i}/3) → 표 2×2 · 듣개 = 칸 4", "cdpJs": cyc, "cdp": undo + undo,
         "js": G + "await w(500); const c=window.__cyc||{}; const n=window.__sc(); return (c.a && c.b && c.n1===7 && c.n2===6 && n===cells() && cells()===4) || JSON.stringify({c, sc:n, cells:cells()});"}
        for i in (1, 2, 3)
    ] + [
        {"name": "  (정리 - 옆 패널 닫음 · 기억 지움)", "js": G + "await idle(); if(!document.body.classList.contains('noside')) q('#sideBtn').click(); await w(200); "
                                                       "try{ localStorage.removeItem('nexaPageSide'); localStorage.removeItem('nexa-pageSideTab'); }catch(e){} return true;"},
    ]


def slide_zorder_doc():
    """slide_zorder_steps 의 덱 pgzord - 글 요소 A B C D(아래 → 위 · 겹치지 않게)"""
    return {"id": "pgzord", "title": "여러 요소 순서 시험", "slides": [{"id": "s1", "elements": [
        {"id": i, "type": "text", "x": 60 + k * 200, "y": 100 + k * 40, "w": 150, "h": 70, "text": i} for k, i in enumerate("ABCD")]}]}


def slide_zorder_steps():
    """슬라이드 여러 요소를 골라 한 칸 앞으로(Ctrl+]) · 뒤로(Ctrl+[) - 끝에 붙어 있는 요소는 그대로 · 고른 요소끼리 순서가 뒤바뀌지 않음(20ca704 - 전에는 맨 위 둘 + 앞으로 = A C B 꼴).
    실제 클릭(Shift+클릭으로 더함) · 실제 키 · 실행 취소 한 번에 돌아옴"""
    G = ("await until(()=>window.NexaStudioLink&&NexaStudioLink.S&&NexaStudioLink.S.deck&&document.querySelector('#stage [data-id=D]'),15000); "
         "const MV=(type,X,Y,m)=>({method:'Input.dispatchMouseEvent',params:{type,x:Math.round(X),y:Math.round(Y),modifiers:m||0,button:type==='mouseMoved'?'none':'left',buttons:type==='mousePressed'?1:0,clickCount:1},wait:60}); "
         "const TAP=(id,m)=>{ const r=document.querySelector('#stage [data-id=\"'+id+'\"]').getBoundingClientRect(); const X=r.left+r.width/2, Y=r.top+r.height/2; return [MV('mouseMoved',X,Y,m),MV('mousePressed',X,Y,m),MV('mouseReleased',X,Y,m)]; }; ")
    fwd, bwd, undo = KEY("]", "BracketRight", 221, 2), KEY("[", "BracketLeft", 219, 2), KEY("z", "KeyZ", 90, 2)
    esc = KEY("Escape", "Escape", 27)

    def pick(ids):
        return G + "return JSON.stringify([].concat(TAP('" + ids[0] + "')" + "".join(f", TAP('{i}',8)" for i in ids[1:]) + "));"

    def order(want):
        return ("await new Promise(r=>setTimeout(r,500)); const o=NexaStudioLink.S.deck.slides[0].elements.map(e=>e.id).join(''); "
                "const dom=[...document.querySelectorAll('#stage [data-id]')].map(e=>e.dataset.id).filter(i=>'ABCD'.includes(i)).join(''); "
                f"return (o==='{want}' && dom==='{want}') || JSON.stringify({{o, dom}});")
    out = []
    for name, ids, key, want in [("맨 위 둘 C·D + Ctrl+] → 그대로 ABCD(전에는 ABDC)", "CD", fwd, "ABCD"),
                                 ("맨 아래 둘 A·B + Ctrl+[ → 그대로 ABCD(전에는 BACD)", "AB", bwd, "ABCD"),
                                 ("가운데 둘 B·C + Ctrl+] → ADBC", "BC", fwd, "ADBC"),
                                 ("떨어진 둘 A·C + Ctrl+] → BADC", "AC", fwd, "BADC"),
                                 ("자판 배열 B + Ctrl+](key '*' · code BracketRight) → ACBD(241deed - 전에는 key 만 봐서 아무것도)", "B", KEY("*", "BracketRight", 221, 2), "ACBD"),
                                 ("자판 배열 C + Ctrl+Alt+[(key 'ü' · code BracketLeft) → CABD 맨 뒤", "C", KEY("ü", "BracketLeft", 219, 3), "CABD")]:
        out += [{"name": f"[여러 요소 순서 · 슬라이드] {name}", "cdpJs": pick(list(ids)), "cdp": key, "js": order(want)},
                {"name": "  Ctrl+Z → ABCD", "cdp": undo, "js": order("ABCD")},
                {"name": "    (Esc)", "cdp": esc, "js": "return true;"}]
    return out


def obj2_steps():
    J = H + OBJ_J + OBJ2_K
    out = [step(n, J + js) for n, js in OBJ2_PROBE]
    out.append(step("  저장 뒤 서버 문서의 개체 = 화면(타원 1개)",
                    J + "await idle(); const d=await (await fetch('/api/deck/'+S.id,{cache:'no-store'})).json(); const o=d.objects||[];"
                    "return o.length===1&&O().length===1&&o[0].id===O()[0].id||JSON.stringify([o.length,O().length])"))
    return out


def obj_reload_steps():
    J = H + OBJ_J + OBJ_X
    probe_follow = [step(n, H + OBJ_J + js) for n, js in OBJ_PROBE if n.startswith("매인 문단이 다음 쪽")]  # 탐침 단계는 shs 를 스스로 선언한다
    return [
        step("개체 ⑮ 새로 고침 뒤 그대로 그려짐 - 개수·자리(#paper 기준 ±2px)·글 상자 글",
             J + "await tick(800);let m={};try{m=JSON.parse(localStorage.getItem('nxObjRects')||'{}');localStorage.removeItem('nxObjRects');}catch(e){}const n=rects();const bad=Object.keys(m).filter(k=>!n[k]||n[k].some((v,i)=>Math.abs(v-m[k][i])>2));"
                 "const tb=O().find(o=>Array.isArray(o.blocks)&&o.blocks.length&&tx(o.blocks[0])==='상자 글');"
                 "return Object.keys(m).length===4&&Object.keys(n).length===4&&!bad.length&&!!tb || JSON.stringify({before:m,after:n,bad});"),
        step("개체 ⑯ 두 창 병합 - 이 창은 문단 끝에 글을 치고, 다른 창(밖의 저장)은 타원을 옮김 → 둘 다 남음(화면·서버)",
             J + "const st=await ext(S.id,(d)=>{const o=d.objects.find(x=>x.shape==='ellipse');window.__oid=o.id;window.__ox=Math.round((o.x+15)*10)/10;o.x=window.__ox;});"
                 "const ok=await until(async()=>{const o=S.deck.objects.find(x=>x.id===window.__oid);return o&&Math.abs(o.x-window.__ox)<0.05;},8000);await idle();"
                 "const f=await srv(S.id);const fo=f.objects.find(x=>x.id===window.__oid);const mine=tx(S.deck.blocks.find(x=>x.id===window.__mb)),fm=tx(f.blocks.find(x=>x.id===window.__mb));"
                 "return st===200&&ok&&mine.endsWith('병합글')&&fm.endsWith('병합글')&&Math.abs(fo.x-window.__ox)<0.05&&f.objects.length===4 || JSON.stringify({st,ok,mine:mine.slice(-8),fm:fm.slice(-8),fx:fo&&fo.x,want:window.__ox,n:f.objects.length});",
             pre="const b=S.deck.blocks.find(x=>x.type==='p'&&tx(x).length);window.__mb=b.id;E.ed.focus();E.ed.select({id:b.id,off:tx(b).length});", cdp=INS("병합글"), wait=100),
    ] + probe_follow


# AI 요청 패널(PG-081) - 개발 세션 탐침(req_probe.py) 도우미·단계 그대로
REQ_J = "const tick=(ms)=>new Promise(r=>setTimeout(r,ms||200));const q=(s)=>document.querySelector(s);const reqs=async()=>(await (await fetch('/api/requests/'+S.id,{cache:'no-store'})).json());"
REQ_PROBE = [
    ("처음에는 펴져 있다(기억 없음 - 엔진 요청 #31 · 0.25.75) · 머리줄 ▤(#sideBtn · class ib · 슬라이드 #rightBtn 과 같음 · 글 단추 아님) · 처음 탭 = 요청 · 세션 칩이 있다",
     "await tick(600); const off=!document.body.classList.contains('noside')&&getComputedStyle(q('#side')).display!=='none'&&localStorage.getItem('nexaPageSide')===null; const sb=q('#sideBtn'); const look=sb.classList.contains('ib')&&sb.textContent.trim()==='▤'&&/Ctrl\\+\\\\/.test(sb.title);"
     "const tab=(document.querySelector('#sideTabs [data-stab].on')||{}).dataset; return off&&look&&!document.body.classList.contains('noside')&&q('#side').offsetWidth>300&&!!q('#sessChip')&&tab&&tab.stab==='reqs'||JSON.stringify([off,look,sb.outerHTML.slice(0,160),q('#side').offsetWidth,q('#sessChip')&&q('#sessChip').textContent,tab&&tab.stab])"),
    ("대상 - 본문에서 고른 문단들(요청 칸으로 가도 남는다) · 문서 전체 체크",
     "S.deck.blocks=[{id:'a1',type:'p',runs:[{t:'첫째 문단입니다'}]},{id:'a2',type:'p',runs:[{t:'둘째 문단'}]},{id:'a3',type:'p',runs:[{t:'셋째'}]}]; E.ed.refresh(); S.dirty=true; E.ed.focus(); E.ed.select({id:'a1',off:1},{id:'a2',off:2}); await tick(150);"
     "const t1=q('#reqTarget').textContent; q('#reqText').focus(); await tick(100); const t2=q('#reqTarget').textContent, marked=[...document.querySelectorAll('#ed > .req-on')].map(e=>e.dataset.id).join();"
     "q('#reqWhole').click(); await tick(50); const t3=q('#reqTarget').textContent; q('#reqWhole').click(); await tick(50);"
     "return /첫째 문단입니다.*블록 2개/.test(t1)&&t2===t1&&marked==='a1,a2'&&t3==='문서 전체'||JSON.stringify([t1,t2,marked,t3])"),
    ("보내기 - 먼저 저장하고 요청이 생긴다(element = 첫 블록 · elements = 블록 목록) · 목록에 카드",
     "q('#reqText').value='두 문단을 한 문단으로 합쳐 주세요'; q('#reqSend').click(); await until(async()=>(await reqs()).length===1,8000); const r=(await reqs())[0]; await tick(300); const d=await srv(S.id);"
     "return r.status==='open'&&r.slide==='a1'&&r.element==='a1'&&JSON.stringify(r.elements)==='[\"a1\",\"a2\"]'&&/합쳐/.test(r.text)&&d.blocks.length===3&&d.blocks[0].id==='a1'&&!!q('#reqList .req')&&q('#reqText').value===''&&/열린 AI 요청 1건/.test(q('#sideBtn').title)&&q('#sideBtn').textContent.trim()==='▤'"
     "||JSON.stringify({r,blocks:d.blocks.map(b=>b.id),card:!!q('#reqList .req'),btn:q('#sideBtn').textContent,title:q('#sideBtn').title})"),
    ("문서 전체 요청 - 범위 없이",
     "q('#reqWhole').click(); q('#reqText').value='전체 맞춤법 검사'; q('#reqSend').click(); await until(async()=>(await reqs()).length===2,8000); const r=(await reqs()).find(x=>/맞춤법/.test(x.text)); q('#reqWhole').click();"
     "return !r.slide&&!r.element&&!r.elements||JSON.stringify(r)"),
    ("세션이 done + reply 로 바꾸면(파일) 카드에 답이 보인다 · 카드를 누르면 그 문단으로",
     "const list=await reqs(); const r=list.find(x=>x.element==='a1'); await fetch('/api/requests/'+S.id,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({action:'update',id:r.id,status:'done',reply:'합쳤습니다'})});"
     "await until(async()=>/합쳤습니다/.test(q('#reqList').textContent),9000); E.ed.select({id:'a3',off:0}); const card=q('#reqList .req[data-rid=\"'+r.id+'\"]'); card.click(); await tick(300); const s=E.ed.selection();"
     "return !!s&&((s.a.id==='a1'&&s.f.id==='a2')||(s.a.id==='a2'&&s.f.id==='a1'))||JSON.stringify({s,txt:q('#reqList').textContent.slice(0,200)})"),
    ("닫으면 기억한다 · 폭 맞춤이 패널 너비를 뺀 자리에 맞는다",
     "q('#selZoom').value='fit'; q('#selZoom').dispatchEvent(new Event('change')); await tick(200); const w1=q('#paper').getBoundingClientRect().width; q('#sideBtn').click(); await tick(250); const w2=q('#paper').getBoundingClientRect().width;"
     "const mem=localStorage.getItem('nexaPageSide'); q('#selZoom').value='1'; q('#selZoom').dispatchEvent(new Event('change')); localStorage.removeItem('nexaPageZoom'); localStorage.removeItem('nexaPageSide');"
     "return document.body.classList.contains('noside')&&mem==='0'&&w2>w1+100||JSON.stringify([w1,w2,mem])"),
]


def req_steps():
    """AI 요청 패널(PG-081 · 2e5457d) - 앞의 6단계는 개발 세션 탐침(req_probe.py) 그대로, 사이사이 협업 세션이 더한 것"""
    J = H + REQ_J
    P = [step(n, J + js) for n, js in REQ_PROBE]
    R1 = step("요청 ⑦ 세션이 연결되지 않은 작업 공간 - 패널 안내에 '세션 연결 없음' · 세션 칩이 보임",
              J + "const h=(q('#reqHint')||{}).textContent||'';return /세션 연결 없음/.test(h)&&!!q('#sessChip')&&q('#sessChip').offsetWidth>0 || JSON.stringify({h,chip:q('#sessChip')&&q('#sessChip').textContent});")
    R2 = step("요청 ⑧ 후속 요청 - 카드의 [후속 요청] → 입력칸에 적어 보내기 → parent = 그 요청 · 목록에 '후속' 표시",
              J + "const r=(await reqs()).find(x=>x.element==='a1');const card=[...document.querySelectorAll('#reqList .req')].find(c=>c.dataset.rid===r.id);const b=card&&card.querySelector('[data-fu]');if(!b)return 'no fu button';b.click();"
                  "await until(async()=>q('#fuText'),3000);q('#fuText').value='한 문장 더 줄여 주세요';q('[data-fusend]').click();await until(async()=>(await reqs()).some(x=>x.parent===r.id),8000);"
                  "const f=(await reqs()).find(x=>x.parent===r.id);await tick(300);return !!f&&/줄여/.test(f.text)&&f.status==='open'&&!!q('#reqList .fu-tag') || JSON.stringify({f,tag:!!q('#reqList .fu-tag')});")
    R3 = step("요청 ⑨ 표 칸 안에 커서 → 대상 = 그 표('표') · 요청 칸으로 가면 표에 .req-on",
              J + "const t={id:'at',type:'table',cols:[50,50],rows:[{id:'ar',cells:[{id:'ac1',blocks:[{id:'ap1',type:'p',runs:[{t:'칸 글'}]}]},{id:'ac2',blocks:[{id:'ap2',type:'p',runs:[{t:'칸 둘'}]}]}]}]};"
                  "S.deck.blocks=[...S.deck.blocks,t];E.ed.refresh();S.dirty=true;await tick(200);const c=document.querySelector('#ed [data-id=at] .pg-cell');c.focus();const sel=getSelection();sel.selectAllChildren(c);sel.collapseToEnd();"
                  "document.dispatchEvent(new Event('selectionchange'));await tick(150);q('#reqText').focus();await tick(120);const tg=q('#reqTarget').textContent,on=[...document.querySelectorAll('#ed > .req-on')].map(e=>e.dataset.id).join();"
                  "return tg==='표'&&on==='at' || JSON.stringify({tg,on});")
    R5 = step("요청 ⑩ 패널을 편 채 폭 맞춤 → 종이 = #scroll 안쪽 - 32px(±2%) · 150% → 100% 의 1.5배(±2%)",
              J + "const chg=(v)=>{q('#selZoom').value=v;q('#selZoom').dispatchEvent(new Event('change',{bubbles:true}));};const pw=()=>q('#paper').getBoundingClientRect().width;"
                  "const open=!document.body.classList.contains('noside');chg('fit');await tick(300);const want=q('#scroll').clientWidth-32,wf=pw();chg('1');await tick(250);const w1=pw();chg('1.5');await tick(250);const w2=pw();chg('1');await tick(200);"
                  "try{localStorage.removeItem('nexaPageZoom');}catch(e){}return open&&Math.abs(wf/want-1)<=0.02&&Math.abs(w2/w1-1.5)<=0.03 || JSON.stringify({open,wf,want,w1,w2});")
    R6 = step("요청 ⑫ 떠나기 전 저장 끝(표를 넣은 변경이 서버에 - 다음 화면이 같은 문서)", H + "await E.save();await idle();const f=await srv(S.id);return !S.dirty&&f.blocks.some(b=>b.id==='at') || JSON.stringify({dirty:S.dirty,ids:f.blocks.map(b=>b.id)});")
    return [P[0], R1, P[1], P[2], P[3], R2, P[4], R3, R5, P[5], R6]


def req_reload_steps():
    J = H + REQ_J
    return [step("요청 ⑪ 새로 고침 뒤 요청 목록 유지 - 패널을 열면 카드(답 '합쳤습니다' · 후속 · 문서 전체 요청)",
                 J + "await tick(800);q('#sideBtn').click();await until(async()=>/합쳤습니다/.test(q('#reqList').textContent),6000);const t=q('#reqList').textContent;const n=(await reqs()).length;"
                     "q('#sideBtn').click();await tick(150);try{localStorage.removeItem('nexaPageSide');}catch(e){}"
                     "return /합쳤습니다/.test(t)&&/맞춤법/.test(t)&&/줄여/.test(t)&&n===3 || JSON.stringify({n,t:t.slice(0,300)});"),
            step("요청 ⑪ 새로 고침 뒤 손대지 않았으면 저장할 것 없음(떠날 때 '저장 안 된 변경' 확인창이 뜨지 않음)",
                 J + "await tick(300);const d0=S.dirty;await tick(1500);const ver=await (await fetch('/api/deck/'+S.id,{cache:'no-store'})).json();"
                     "return !S.dirty&&!d0 || JSON.stringify({d0,dirty:S.dirty,saving:S.saving,status:document.querySelector('#status').textContent,blocks:S.deck.blocks.map(b=>b.id),srv:ver.blocks.map(b=>b.id)});", dump=False)]


# 다단(PG-101) · 각주(PG-105) - 개발 세션 탐침(cols_probe.py · fn_probe.py) 도우미·단계 그대로
COLS_J = ("const tick=(ms)=>new Promise(r=>setTimeout(r,ms||200));const q=(s)=>document.querySelector(s);const qa=(s)=>[...document.querySelectorAll(s)];"
     "const W='가나다라마바사 아자차카 타파하 quick brown fox jumps over the lazy dog 그리고 다시 ';const para=(id,n)=>({id,type:'p',runs:[{t:W.repeat(n)}]});"
     "const setDoc=async(bs)=>{S.deck.blocks=bs;S.deck.objects=[];E.ed.refresh();S.dirty=true;E.flow.rerun();await tick(350);};"
     "const spot=(id)=>{const e=el(id),r=e.getBoundingClientRect(),h=q('#ed').getBoundingClientRect(),sh=qa('.pg-sheet').findIndex(s=>{const t=s.getBoundingClientRect();return r.top>=t.top-1&&r.top<=t.bottom;});return {x:Math.round(r.left-h.left),w:Math.round(r.width),top:r.top,bottom:r.bottom,page:sh};};"
     "const menu=async(act,label)=>{q('[data-act='+act+']').click();await tick(80);const b=qa('.menu button').find(x=>x.textContent.includes(label));if(!b)throw new Error('메뉴 없음 '+label);b.click();await tick(350);};")
COLS_PROBE = [
    ("쪽 설정 - 단 2 → page.columns · 문단이 단 너비로 · 둘째 단으로 넘어간다 · 겹침 없음",
     "await tick(500); await setDoc(Array.from({length:10},(_,i)=>para('p'+i,5))); q('[data-act=setup]').click(); await tick(150); q('#psCols').value='2'; q('#psOk').click(); await tick(500);"
     "const s=Array.from({length:10},(_,i)=>spot('p'+i)), cw=q('#ed').offsetWidth, colW=Math.round((cw-8*cw/S.box.cw)/2);"
     "const clash=[];for(let i=0;i<10;i++)for(let j=i+1;j<10;j++){const a=s[i],b=s[j];if(a.page===b.page&&a.x===b.x&&a.top<b.bottom-1&&b.top<a.bottom-1)clash.push(i+'x'+j);}"
     "return S.deck.page.columns.count===2&&s.every(o=>Math.abs(o.w-colW)<=1)&&s[0].x===0&&s.some(o=>o.x>colW)&&clash.length===0&&qa('.pg-gap').length===0"
     "||JSON.stringify({cols:S.deck.page.columns,colW,s:s.map(o=>[o.x,o.w,o.page,Math.round(o.top)]),clash,gaps:qa('.pg-gap').length})"),
    ("저장 - 서버 문서에 columns · 새로 고친 것처럼 다시 읽어도 같은 자리",
     "await idle(); const d=await srv(S.id); const before=Array.from({length:10},(_,i)=>spot('p'+i)).map(o=>[o.x,o.page]); E.ed.refresh(); E.flow.rerun(); await tick(300); const after=Array.from({length:10},(_,i)=>spot('p'+i)).map(o=>[o.x,o.page]);"
     "return d.page.columns.count===2&&JSON.stringify(before)===JSON.stringify(after)||JSON.stringify([d.page.columns,before,after])"),
    ("[단] 메뉴 - '여기서부터 1단' 을 넣으면 그 뒤는 본문 너비 · 구역 나누기 블록에 표시",
     "E.ed.focus(); E.ed.select({id:'p3',off:0}); await menu('cols','여기서부터 1단'); const k=S.deck.blocks.findIndex(b=>b.type==='break'&&b.kind==='section'), br=S.deck.blocks[k], e=el(br.id), nxt=S.deck.blocks[k+1], cw=q('#ed').offsetWidth;"
     "const p5=spot('p5'); return k===4&&br.columns.count===1&&e.dataset.cols==='1'&&/1단/.test(e.dataset.label)&&nxt.type==='p'&&Math.abs(p5.w-cw)<=1&&p5.x===0&&spot('p1').w<cw/2+10"
     "||JSON.stringify({k,br,label:e&&e.dataset.label,p5,p1:spot('p1'),cw})"),
    ("단 나누기 - 2단 구역에서 넣으면 다음 문단이 다음 단 머리",
     "E.ed.focus(); E.ed.select({id:'p0',off:0}); await menu('cols','단 나누기'); const a=spot('p0'), b=spot('p1'); return S.deck.blocks[1].kind==='column'&&b.x>a.x&&Math.abs(b.top-a.top)<=2||JSON.stringify([S.deck.blocks.slice(0,3).map(x=>x.kind||x.id),a,b])"),
    ("Word 로 내보내기 - 구역 sectPr(2단 → 1단)", "await idle(); const r=await (await fetch('/api/export/'+S.id,{method:'POST',headers:{'Content-Type':'application/json'},body:'{}'})).json(); window.__docx=r.path; return r.ok===true||JSON.stringify(r)"),
]
FN_J = ("const tick=(ms)=>new Promise(r=>setTimeout(r,ms||200));const q=(s)=>document.querySelector(s);const qa=(s)=>[...document.querySelectorAll(s)];"
     "const W='가나다라마바사 아자차카 타파하 quick brown fox jumps over the lazy dog 그리고 다시 ';const para=(id,n,fn)=>({id,type:'p',runs:fn?[{t:W.repeat(n)},{t:'끝',fn}]:[{t:W.repeat(n)}]});"
     "const setDoc=async(bs,objs)=>{S.deck.blocks=bs;S.deck.objects=objs||[];E.ed.refresh();S.dirty=true;document.dispatchEvent(new Event('selectionchange'));E.flow.rerun();await tick(350);};"
     "const sheets=()=>qa('.pg-sheet').map(s=>s.getBoundingClientRect());const pageOf=(r)=>sheets().findIndex(s=>r.top>=s.top-1&&r.top<=s.bottom);")
FN_PROBE = [
    ("각주 달기 - [각주] 단추(커서 앞 글자) → 글 조각 fn · 번호 1 · 쪽 아래에 각주 글",
     "await tick(500); await setDoc([{id:'a1',type:'p',runs:[{t:'첫째 문단입니다'}]},{id:'a2',type:'p',runs:[{t:'둘째 문단'}]}]); E.ed.focus(); E.ed.select({id:'a1',off:4}); const op=window.prompt; window.prompt=()=>'각주 글 하나'; q('[data-act=fn]').click(); window.prompt=op; await tick(400);"
     "const r=S.deck.blocks[0].runs, sp=q('#ed [data-fn]'), box=q('.pg-fnotes');"
     "return r.some(x=>x.t==='문'&&x.fn==='각주 글 하나')&&sp&&sp.dataset.fnn==='1'&&getComputedStyle(sp,'::after').content==='\"1\"'&&box&&/각주 글 하나/.test(box.textContent)&&box.dataset.page==='1'"
     "||JSON.stringify({r,fnn:sp&&sp.dataset.fnn,after:sp&&getComputedStyle(sp,'::after').content,box:box&&box.outerHTML.slice(0,200)})"),
    ("각주 자리 - 각주 상자가 그 쪽 본문 아래 끝에 붙고 본문과 겹치지 않는다",
     "await setDoc(Array.from({length:9},(_,i)=>para('p'+i,6,i%3===0?'각주 '+i+' - 조금 긴 설명 글을 붙여 둔다':null))); const out=[];"
     "for(const b of qa('.pg-fnotes')){const k=+b.dataset.page-1, s=sheets()[k], r=b.getBoundingClientRect(), mm=s.width/S.box.w, bottom=s.bottom-S.box.b*mm;"
     "const texts=qa('#ed > .nt-p').flatMap(p=>{const w=document.createTreeWalker(p,4),rg=document.createRange();const a=[];let n;while((n=w.nextNode())){rg.selectNodeContents(n);for(const c of rg.getClientRects())if(c.width>0&&c.height>0)a.push(c);}return a;}).filter(c=>c.top>=s.top&&c.bottom<=s.bottom);"
     "const over=texts.filter(c=>c.bottom>r.top+1&&c.top<r.bottom-1).length; out.push({k,off:Math.round(Math.abs(r.bottom-bottom)),over,n:b.children.length});}"
     "const refs=qa('#ed [data-fn]').map(sp=>({n:sp.dataset.fnn,p:pageOf(sp.getClientRects()[sp.getClientRects().length-1])}));const inBox=qa('.pg-fnotes').flatMap(b=>[...b.children].map(c=>({n:c.querySelector('sup').textContent,p:+b.dataset.page-1})));"
     "return out.length>=1&&out.every(o=>o.off<=2&&o.over===0)&&refs.length===3&&JSON.stringify(refs)===JSON.stringify(inBox)&&qa('.pg-sheet').length>=2||JSON.stringify({out,refs,inBox,sheets:qa('.pg-sheet').length})"),
    ("저장 - 서버 문서에 fn · 실행 취소로 각주가 사라진다",
     "await setDoc([{id:'a1',type:'p',runs:[{t:'첫째 문단입니다'}]}]); E.ed.focus(); E.ed.select({id:'a1',off:2}); const op=window.prompt; window.prompt=()=>'주석'; q('[data-act=fn]').click(); window.prompt=op; await idle(); const d=await srv(S.id);"
     "const ok1=d.blocks[0].runs.some(x=>x.fn==='주석'); E.undo(); await tick(300); return ok1&&!S.deck.blocks[0].runs.some(x=>x.fn)&&!q('.pg-fnotes')||JSON.stringify([d.blocks[0].runs,S.deck.blocks[0].runs])"),
    ("인쇄 준비(beforeprint) - 쪽 사본 수 = 쪽 수 · 도형은 옮기지 않고 한 쪽 사본에 · 각주는 그 쪽 사본의 쪽 아래 상자에(문서 끝 목록 없음) · afterprint 로 사본이 걷히고 원래대로(2889d3f)",
     "await setDoc([para('p0',3,'인쇄 각주'),...Array.from({length:12},(_,i)=>para('q'+i,5))],[{id:'o1',type:'shape',shape:'ellipse',anchor:'q8',rel:'page',x:40,y:60,w:30,h:15}]); await tick(300);"
     "const sum=(a)=>a.reduce((x,y)=>x+y,0), before=q('.pg-obj').getBoundingClientRect(), gaps=qa('.pg-gap').length+qa('#ed > .pg-pushed').length, p0=S.pages; window.dispatchEvent(new Event('beforeprint')); await tick(300);"
     "const pgs=qa('#printPages .pg-printpage'), stay=q('.pg-obj').parentNode.id==='objs', objc=pgs.map(p=>p.querySelectorAll('.pg-obj').length), fnc=pgs.map(p=>[...p.querySelectorAll('.pg-fnotes')].filter(b=>/인쇄 각주/.test(b.textContent)).length), end=!!q('.pg-printnotes'), printing=S.printing;"
     "window.dispatchEvent(new Event('afterprint')); await tick(400); const o2=q('.pg-obj'), after=o2.getBoundingClientRect();"
     "return gaps>=1&&p0>=2&&pgs.length===p0&&stay&&sum(objc)===1&&fnc[0]===1&&sum(fnc)===1&&!end&&printing===true&&S.printing===false&&!q('#printPages')&&o2.parentNode.id==='objs'&&Math.abs(after.top-before.top)<2"
     "||JSON.stringify({gaps,p0,n:pgs.length,stay,objc,fnc,end,printing,host:!!q('#printPages'),back:o2.parentNode.id,a:after.top-before.top})"),
    ("저장해 둔다(서버 Chrome PDF 용)", "await setDoc([para('p0',3,'인쇄 각주'),...Array.from({length:12},(_,i)=>para('q'+i,5))],[{id:'o1',type:'shape',shape:'ellipse',anchor:'q8',rel:'page',x:40,y:60,w:30,h:15,line:{c:'#ff0000',w:2},blocks:[{id:'o1b',type:'p',runs:[{t:'O1Z'}]}]}]); E.save(); await idle(); window.__pages=qa('.pg-sheet').length; const op=pageOf(q('.pg-obj').getBoundingClientRect()), fp=pageOf(q('#ed [data-fn]').getClientRects()[0]); return 'SCREEN_PAGES='+window.__pages+' objs='+(await srv(S.id)).objects.length+' objPage='+op+' fnPage='+fp"),
]

# 다단(PG-101 1차 · 2422be3) - 협업 세션 도우미: 겹침(같은 쪽에서 두 블록 사각형이 겹침) · 단 너비 · 화면 자리 기억
COL_X = ("const cw=()=>q('#ed').offsetWidth;const gapPx=()=>((S.deck.page.columns||{}).gap??8)*cw()/S.box.cw;const colW=(n)=>Math.round((cw()-(n-1)*gapPx())/n);"
         "const overlaps=()=>{const es=[...q('#ed').children].filter(e=>e.dataset.id&&!e.classList.contains('pg-break')&&e.getBoundingClientRect().height>0);const bad=[];"
         # 보이는 자리로 잰다 - 단 경계에서 나뉜 문단(.pg-colpart)은 실제 상자가 한 단에 길게 남고 꼬리는 보이는 곳만 옮겨져 있어, 글 줄의 사각형으로 본다
         "const boxes=(e)=>{if(!e.querySelector('.pg-colpart'))return [e.getBoundingClientRect()];const rg=document.createRange(),w=document.createTreeWalker(e,4),out=[];let n;while((n=w.nextNode())){rg.selectNodeContents(n);for(const r of rg.getClientRects())if(r.width>0&&r.height>0)out.push(r);}return out;};"
         "const hit=(a,b)=>a.left<b.right-1&&b.left<a.right-1&&a.top<b.bottom-1&&b.top<a.bottom-1;"
         "for(let i=0;i<es.length;i++){const A=boxes(es[i]);for(let j=i+1;j<es.length;j++){const B=boxes(es[j]);if(A.some(a=>B.some(b=>hit(a,b))))bad.push(es[i].dataset.id+'x'+es[j].dataset.id);}}return bad;};"
         "const spots=()=>{const m={};for(const b of S.deck.blocks){const e=el(b.id);if(!e||b.type==='break')continue;const s=spot(b.id);m[b.id]=[s.x,s.w,s.page];}return m;};")


def cols_steps():
    J = H + COLS_J + COL_X
    P = {n: js for n, js in COLS_PROBE}
    names = [n for n, _ in COLS_PROBE]
    PJ = H + COLS_J  # 탐침 단계는 cw·colW 를 스스로 선언한다
    out = [step(names[0], PJ + P[names[0]]), step(names[1], PJ + P[names[1]]), step(names[2], PJ + P[names[2]])]
    out += [
        step("다단 ① 구역 1단 → 2단 - p6 에서 '여기서부터 2단' → 구역 나누기는 p6 뒤(새 빈 문단 앞) · p4~p6 은 본문 너비 · p7 부터 단 너비 · 겹침 없음",
             J + "E.ed.focus();E.ed.select({id:'p6',off:0});await menu('cols','여기서부터 2단');const p5=spot('p5'),p6=spot('p6'),p7=spot('p7'),w2=colW(2);const ids=S.deck.blocks.map(b=>b.id),k=S.deck.blocks.findIndex((b,i)=>i>ids.indexOf('p4')&&b.type==='break'&&b.kind==='section');"
                 "if(k===ids.indexOf('p6')+1&&S.deck.blocks[k].columns.count===2&&Math.abs(p5.w-cw())<=1&&Math.abs(p6.w-cw())<=1&&Math.abs(spot('p4').w-cw())<=1&&Math.abs(p7.w-w2)<=1&&overlaps().length===0)return true;"
                 "window.__c1=JSON.stringify({k,p4:spot('p4'),p5,p6,p7,w2,cw:cw(),ov:overlaps().slice(0,4),blocks:S.deck.blocks.map(b=>b.type==='break'?b.kind+(b.columns?b.columns.count:''):b.id)});return 'bad - 다음 덤프';"),
        step("다단 ① 덤프(실패했을 때만 - 판정 아님)", "return window.__c1||'없음';", dump=True),
        # 탐침 4단계의 기대를 고침(개발 세션 지적): 단 나누기 뒤에 새 빈 문단이 생기고 그것이 다음 단 머리에 온다
        step("다단 ② 단 나누기(2단 구역, p0 머리) → 단 나누기 블록 바로 뒤 문단이 둘째 단 머리(왼쪽 자리 > 0 · 첫 쪽 본문 위 끝)",
             J + "E.ed.focus();E.ed.select({id:'p0',off:0});await menu('cols','단 나누기');const k=S.deck.blocks.findIndex(b=>b.type==='break'&&b.kind==='column');const nb=S.deck.blocks[k+1];"
                 "const h=spot(nb.id),top0=q('#ed').getBoundingClientRect().top;"
                 "return k>=0&&nb&&nb.type==='p'&&h.x>0&&h.page===0&&Math.abs(h.top-top0)<=2&&overlaps().length===0 || JSON.stringify({k,nb,h,top0,ov:overlaps().slice(0,4),blocks:S.deck.blocks.slice(0,4).map(b=>b.kind||b.id)});"),
        step(names[4], PJ + P[names[4]]),
        step("다단 ③ 150% 확대 → 겹침 없음 · 쪽 수 같음 · 단 자리(왼쪽 비율) 같음 · 다시 100%",
             J + "const cwR=()=>q('#ed').getBoundingClientRect().width;const n0=S.pages,r0=spot('p1').x/cwR();const chg=(v)=>{q('#selZoom').value=v;q('#selZoom').dispatchEvent(new Event('change',{bubbles:true}));};chg('1.5');await tick(700);"
                 "const n1=S.pages,ov=overlaps(),r1=spot('p1').x/cwR();chg('1');await tick(500);try{localStorage.removeItem('nexaPageZoom');}catch(e){}"
                 "return n1===n0&&ov.length===0&&Math.abs(r1-r0)<0.01 || JSON.stringify({n0,n1,r0,r1,ov:ov.slice(0,4)});"),
        step("다단 ④ 가로 방향 → 단 너비 다시(가로 본문의 반) · 겹침 없음 · 세로로 되돌림",
             J + "const setO=async(v)=>{q('[data-act=setup]').click();await tick(150);q('#psOrient').value=v;q('#psOrient').dispatchEvent(new Event('change',{bubbles:true}));q('#psOk').click();await idle();await tick(500);};"
                 "await setO('landscape');const w=spot('p1').w,want=colW(2),ov=overlaps();await setO('portrait');"
                 "return Math.abs(w-want)<=1&&ov.length===0&&S.deck.page.orient!=='landscape' || JSON.stringify({w,want,ov:ov.slice(0,4)});"),
        step("다단 ⑤ 2단 구역에 표 · 도형 → 표 너비 = 단 너비 · 겹침 없음 · 도형이 그려짐",
             J + "const t={id:'ct',type:'table',cols:[50,50],rows:[{id:'cr',cells:[{id:'cc1',blocks:[{id:'cp1',type:'p',runs:[{t:'칸'}]}]},{id:'cc2',blocks:[{id:'cp2',type:'p',runs:[{t:'칸2'}]}]}]}]};"
                 "S.deck.blocks=[...S.deck.blocks,t];S.deck.objects=[{id:'co1',type:'shape',shape:'ellipse',anchor:'p7',rel:'para',x:5,y:2,w:20,h:10}];E.ed.refresh();S.dirty=true;E.flow.rerun();await tick(500);"
                 "const tw=el('ct').getBoundingClientRect().width,want=colW(2),ov=overlaps(),ob=[...document.querySelectorAll('.pg-obj')].filter(e=>e.dataset.id==='co1').length;await E.save();await idle();"
                 "return Math.abs(tw-want)<=2&&ov.length===0&&ob===1 || JSON.stringify({tw,want,ov:ov.slice(0,4),ob});"),
        step("다단 ⑥ 쪽 설정 3단 → 첫 구역 문단 너비 = 3단 너비 · 겹침 없음",
             J + "q('[data-act=setup]').click();await tick(150);q('#psCols').value='3';q('#psCols').dispatchEvent(new Event('change',{bubbles:true}));q('#psOk').click();await idle();await tick(500);"
                 "const w=spot('p1').w,want=colW(3);return S.deck.page.columns.count===3&&Math.abs(w-want)<=1&&overlaps().length===0 || JSON.stringify({w,want,cols:S.deck.page.columns,ov:overlaps().slice(0,4)});"),
        step("다단 ⑦ 저장 뒤 자리 기억(새로 고침 비교용)",
             J + "await idle();const m=spots();try{localStorage.setItem('nxColSpots',JSON.stringify(m));}catch(e){}return Object.keys(m).length>=10 || JSON.stringify(m);"),
        step("다단 ⑧ 화면 쪽 수(Chrome PDF 와 비교용)", J + "await tick(300);return 'colScreenPages='+S.pages;", dump=True),
    ]
    return out


def cols_reload_steps():
    J = H + COLS_J + COL_X
    return [step("다단 ⑨ 새로 고침 뒤 같은 자리(블록마다 왼쪽·너비 ±1px · 쪽) · 겹침 없음",
                 J + "await tick(900);let m={};try{m=JSON.parse(localStorage.getItem('nxColSpots')||'{}');localStorage.removeItem('nxColSpots');}catch(e){}const n=spots();"
                     "const bad=Object.keys(m).filter(k=>!n[k]||Math.abs(n[k][0]-m[k][0])>1||Math.abs(n[k][1]-m[k][1])>1||n[k][2]!==m[k][2]);"
                     "return Object.keys(m).length>=10&&!bad.length&&overlaps().length===0 || JSON.stringify({bad:bad.slice(0,6).map(k=>[k,m[k],n[k]]),ov:overlaps().slice(0,4)});")]


# 낱말 풀이 표 - 개발 세션 탐침(gloss_probe.py) 도우미·단계 그대로
GL_J = "const tick=(ms)=>new Promise(r=>setTimeout(r,ms||200));const q=(s)=>document.querySelector(s);const qa=(s)=>[...document.querySelectorAll(s)];"
GL_PROBE = [
    ("공용 서식 단추 - 막대에 8개(굵게 · 기울임 · 밑줄 · 취소선 · 위·아래 첨자 + 글자색 · 형광 - ea0091e) · mousedown 으로 굵게 · on 표시 · click() 으로도",
     "await tick(500); S.deck.blocks=[{id:'a1',type:'p',runs:[{t:'The quick brown fox jumps over the lazy dog and runs away fast'}]},{id:'a2',type:'p',runs:[{t:'둘째 문단'}]}]; E.ed.refresh(); S.dirty=true; E.ed.focus(); E.ed.select({id:'a1',off:4},{id:'a1',off:9});"
     "const n=qa('#fmtMarks [data-mark]').length; q('#fmtMarks [data-mark=b]').dispatchEvent(new MouseEvent('mousedown',{bubbles:true,cancelable:true})); await tick(150);"
     "const r=S.deck.blocks[0].runs, on=q('#fmtMarks [data-mark=b]').classList.contains('on'); E.ed.select({id:'a1',off:10},{id:'a1',off:15}); q('#fmtMarks [data-mark=i]').click(); await tick(150); const r2=S.deck.blocks[0].runs;"
     "return n===8&&r.some(x=>x.t==='quick'&&x.b)&&on&&r2.some(x=>x.t==='brown'&&x.i)&&!r2.some(x=>x.t==='brown'&&x.b)||JSON.stringify([n,r,on,r2])"),
    ("낱말 풀이 표 - 문단이 테두리 없는 표로: 윗줄 낱말(서식 유지) · 아랫줄 빈 뜻 칸 · 낱말 수 그대로",
     "E.ed.select({id:'a1',off:0}); q('[data-act=gloss]').click(); await tick(400); const ts=S.deck.blocks.filter(b=>b.type==='table'); const words=ts.flatMap(t=>t.rows[0].cells.map(c=>c.blocks[0].runs.map(r=>r.t).join('')));"
     "const bold=ts[0].rows[0].cells[1].blocks[0].runs[0].b===true, empty=ts.every(t=>t.rows[1].cells.every(c=>c.blocks[0].runs.length===0)), nb=ts.every(t=>t.border==='none'&&t.rows.length===2&&t.cols.length===t.rows[0].cells.length);"
     "return ts.length>=1&&words.join(' ')==='The quick brown fox jumps over the lazy dog and runs away fast'&&bold&&empty&&nb&&!S.deck.blocks.some(b=>b.id==='a1')&&document.activeElement.classList.contains('pg-cell')"
     "||JSON.stringify({n:ts.length,words,bold,empty,nb,act:document.activeElement.className})"),
    ("뜻 칸에 글 치기 → 저장 · 서버 형식 검사 통과 · 실행 취소로 문단이 돌아온다",
     "document.activeElement.dispatchEvent(new InputEvent('beforeinput',{inputType:'insertText',data:'그',bubbles:true,cancelable:true})); await idle(); const d=await srv(S.id); const t=d.blocks.find(b=>b.type==='table');"
     "const ok=t&&t.rows[1].cells[0].blocks[0].runs[0].t==='그'; E.undo(); E.undo(); await tick(300); return ok&&S.deck.blocks[0].type==='p'&&S.deck.blocks[0].id==='a1'||JSON.stringify([t&&t.rows[1].cells[0],S.deck.blocks.map(b=>b.type)])"),
]

def gloss_steps():
    """낱말 풀이 표(83629b9) · 공용 서식 단추 nexa-format(b01a5cb) - 앞 3단계는 개발 세션 탐침(gloss_probe.py) 그대로, 뒤는 협업 세션이 더한 것"""
    J = H + GL_J
    out = [step(n, J + js) for n, js in GL_PROBE]
    gl = ("const gl=async(blocks)=>{S.deck.blocks=blocks;E.ed.refresh();S.dirty=true;E.ed.focus();E.ed.select({id:blocks[0].id,off:0});q('[data-act=gloss]').click();await tick(600);"
          "const ts=S.deck.blocks.filter(b=>b.type==='table');return {ts,words:ts.flatMap(t=>t.rows[0].cells.map(c=>c.blocks[0].runs.map(r=>r.t).join('')))};};"
          "const shape=(ts)=>ts.every(t=>t.border==='none'&&t.rows.length===2&&t.cols.length===t.rows[0].cells.length&&t.rows[1].cells.every(c=>c.blocks[0].runs.length===0));")
    out += [
        step("낱말 풀이 ④ 한글 문장 - 낱말 그대로 · 굵게 '오늘' 유지 · 모양(테두리 없음 · 2행 · 뜻 칸 빔)",
             J + gl + "const {ts,words}=await gl([{id:'k1',type:'p',runs:[{t:'나는 '},{t:'오늘',b:true},{t:' 아침에 학교에 갔다.'}]}]);"
                 "const b=ts.flatMap(t=>t.rows[0].cells).find(c=>c.blocks[0].runs.map(r=>r.t).join('')==='오늘');"
                 "return words.join(' ')==='나는 오늘 아침에 학교에 갔다.'&&b&&b.blocks[0].runs.every(r=>r.b)&&shape(ts)&&!S.deck.blocks.some(x=>x.id==='k1') || JSON.stringify({words,b,n:ts.length});"),
        step("낱말 풀이 ⑤ 아주 긴 문장(낱말 400개) - 표 여러 개 · 낱말 수·순서 그대로 · 쪽이 넘어감(종이 2장 이상) · 표 너비가 종이 안",
             J + gl + "const W=Array.from({length:400},(_,i)=>'낱말'+i);const {ts,words}=await gl([{id:'k2',type:'p',runs:[{t:W.join(' ')}]}]);await tick(800);"
                 "const sh=qa('.pg-sheet').length;const ed=q('#ed').getBoundingClientRect();const wide=qa('#ed table').filter(t=>t.getBoundingClientRect().right>ed.right+2).length;"
                 "window.__gl5={n:ts.length,words:words.length,same:words.join(' ')===W.join(' '),sh,wide};"
                 "return ts.length>=2&&words.join(' ')===W.join(' ')&&shape(ts)&&sh>=2&&wide===0&&qa('#ed table').length>=ts.length || JSON.stringify(window.__gl5);"),
        step("낱말 풀이 ⑥ 저장 - 서버 문서에 표가 그대로(표 수 · 낱말 400)",
             J + "await idle();const d=await srv(S.id);const ts=d.blocks.filter(b=>b.type==='table');const n=ts.reduce((a,t)=>a+t.rows[0].cells.length,0);"
                 "return ts.length===window.__gl5.n&&n===400 || JSON.stringify({ts:ts.length,n,want:window.__gl5});"),
    ]
    return out


def fn_steps():
    """각주(PG-105) · 인쇄 준비(PG-054) - 앞 6단계는 개발 세션 탐침(fn_probe.py) 그대로, 뒤는 협업 세션이 더한 것"""
    J = H + FN_J
    out = [step(n, J + js, **({"dump": True} if n.startswith("저장해 둔다") else {})) for n, js in FN_PROBE]
    keep = out.pop()  # 서버 PDF 용 저장 단계는 맨 끝에
    out += [
        step("각주 ⑦ 앞에 문단이 늘어 각주 붙은 문단이 다음 쪽으로 가면 각주 상자도 그 쪽으로",
             J + "const base=Array.from({length:6},(_,i)=>para('p'+i,6,i===3?'따라가는 각주':null));await setDoc(base);"
                 "const at=()=>{const sp=q('#ed [data-fn]');const rs=sp.getClientRects();return pageOf(rs[rs.length-1]);};const box=()=>{const b=qa('.pg-fnotes').find(x=>/따라가는 각주/.test(x.textContent));return b?+b.dataset.page-1:-9;};"
                 "const a0=at(),b0=box();await setDoc([...Array.from({length:8},(_,i)=>para('x'+i,6)),...base]);const a1=at(),b1=box();"
                 "return a0===b0&&a1===b1&&a1>a0 || JSON.stringify({a0,b0,a1,b1});"),
        step("각주 ⑧ 긴 각주(여러 줄) - 상자가 그 쪽 종이 안 · 본문 줄과 겹치지 않음",
             J + "await setDoc([para('p0',4,W.repeat(6)),...Array.from({length:8},(_,i)=>para('q'+i,6))]);const b=q('.pg-fnotes');if(!b)return 'no box';const k=+b.dataset.page-1,s=sheets()[k],r=b.getBoundingClientRect();"
                 "const lines=qa('#ed > .nt-p').flatMap(p=>{const w=document.createTreeWalker(p,4),rg=document.createRange();const a=[];let n;while((n=w.nextNode())){rg.selectNodeContents(n);for(const c of rg.getClientRects())if(c.width>0&&c.height>0)a.push(c);}return a;}).filter(c=>c.top>=s.top&&c.bottom<=s.bottom);"
                 "const over=lines.filter(c=>c.bottom>r.top+1&&c.top<r.bottom-1).length;return r.height>30&&r.top>=s.top&&r.bottom<=s.bottom+1&&over===0 || JSON.stringify({h:r.height,box:[r.top,r.bottom],sheet:[s.top,s.bottom],over});"),
        step("각주 ⑨ 표 칸 안의 글에 단 각주 - 번호가 보이고 그 쪽 각주 상자에 글",
             J + "await setDoc([{id:'t1',type:'table',cols:[50,50],rows:[{id:'r1',cells:[{id:'c1',blocks:[{id:'cp1',type:'p',runs:[{t:'칸 글'},{t:'끝',fn:'칸 각주'}]}]},{id:'c2',blocks:[{id:'cp2',type:'p',runs:[{t:'둘'}]}]}]}]}]);"
                 "const sp=q('#ed table [data-fn]'),b=q('.pg-fnotes');return !!sp&&sp.dataset.fnn==='1'&&!!b&&/칸 각주/.test(b.textContent) || JSON.stringify({sp:!!sp,fnn:sp&&sp.dataset.fnn,box:b&&b.textContent});"),
        step("각주 ⑩ 150% 확대 - 각주 상자 수 같음 · 상자마다 제 쪽 종이 안 · 다시 100%",
             J + "await setDoc(Array.from({length:9},(_,i)=>para('p'+i,6,i%3===0?'확대 각주 '+i:null)));const n0=qa('.pg-fnotes').length;const chg=(v)=>{q('#selZoom').value=v;q('#selZoom').dispatchEvent(new Event('change',{bubbles:true}));};chg('1.5');await tick(700);"
                 "const bad=qa('.pg-fnotes').filter(b=>{const s=sheets()[+b.dataset.page-1],r=b.getBoundingClientRect();return !s||r.top<s.top-1||r.bottom>s.bottom+1;}).length,n1=qa('.pg-fnotes').length;chg('1');await tick(400);try{localStorage.removeItem('nexaPageZoom');}catch(e){}"
                 "return n0>=1&&n1===n0&&bad===0 || JSON.stringify({n0,n1,bad});"),
        keep,
    ]
    return out


# 새 문서 창(716e328) - 개발 세션 탐침(newdoc_probe.py) 도우미·단계 그대로
ND_J = ("const tick=(ms)=>new Promise(r=>setTimeout(r,ms||200));const q=(s)=>document.querySelector(s);const qa=(s)=>[...document.querySelectorAll(s)];"
     "const ndWait=async(f)=>{const t0=Date.now();while(!f()&&Date.now()-t0<30000)await tick(250);(window.__ndw=window.__ndw||[]).push(Date.now()-t0);};"
     "const openNew=async()=>{window.__p=NexaNewDoc.open({api:async(m,u,b)=>{const x=await fetch(u,{method:m,headers:{'Content-Type':'application/json'},body:b?JSON.stringify(b):undefined});return {ok:x.ok,status:x.status,data:await x.json().catch(()=>null)};}});await ndWait(()=>q('.nd-box')&&q('.nd-kinds [data-kind]')&&q('#ndFile'));};"
     "const ND_ACC={deck:'.pptx',sheet:'.xlsx,.xlsm',page:'.docx'};const kind=async(k)=>{q('.nd-kinds [data-kind='+k+']').click();await ndWait(()=>q('.nd-tpl[data-tpl]')&&q('#ndFile')&&(!ND_ACC[k]||q('#ndFile').accept===ND_ACC[k]));};")
ND_PROBE = [
    ("새 문서 창 - 종류 칩 셋의 이름은 슬라이드 · 시트 · 페이지 · 이름과 설명에 괄호('(')가 없다(제품 이름 없이 - 사용자 지시 2026-11-29)",
     "await openNew(); const bs=qa('.nd-kinds [data-kind]'); const names=bs.map(b=>b.querySelector('b').textContent.replace(/^[^가-힣A-Za-z]+/,'').trim()), descs=bs.map(b=>(b.querySelector('small')||{}).textContent||'');"
     "const all=bs.map(b=>b.textContent).join(' | '); document.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true})); await tick(300); return bs.length===3&&names.join('|')==='슬라이드|시트|페이지'&&descs.every(d=>d.length>0)&&!/[()（）]/.test(all)&&!/PowerPoint|Excel|Word|Pages|엑셀|워드|파워포인트/.test(all)||JSON.stringify({names,descs})"),
    ("슬라이드 - 템플릿 칸: '빈 덱' + 시작용 내용들 · PowerPoint 가져오기 단추",
     "await openNew(); await kind('deck'); const cards=qa('.nd-tpl[data-tpl]').map(x=>x.dataset.tpl); const imp=q('#ndImport'), f=q('#ndFile');"
     "return cards[0]===''&&cards.includes('consulting')&&cards.length>=5&&/PowerPoint/.test(imp.textContent)&&f.accept==='.pptx'||JSON.stringify([cards,imp&&imp.textContent,f&&f.accept])"),
    ("시트 - 테마 칸: '빈 시트' + 테마들 · Excel 가져오기 · [자세히] 는 예전 창이 있을 때만",
     "await kind('sheet'); const cards=qa('.nd-tpl[data-tpl]').map(x=>x.dataset.tpl); const imp=q('#ndImport'), f=q('#ndFile');"
     "return cards[0]===''&&cards.length>=2&&/Excel/.test(imp.textContent)&&f.accept==='.xlsx,.xlsm'&&(!!q('#ndMore')===!!window.NexaSheetNew)||JSON.stringify([cards,imp&&imp.textContent,f&&f.accept,!!q('#ndMore')])"),
    ("페이지 - 전과 같이 템플릿 11종 · Word 가져오기",
     "await kind('page'); const cards=qa('.nd-tpl[data-tpl]').map(x=>x.dataset.tpl); return cards.length===11&&cards.includes('report')&&q('#ndFile').accept==='.docx'&&q('.nd-tpl.on').dataset.tpl==='blank'||JSON.stringify(cards)"),
    ("슬라이드 + 시작용 내용 '컨설팅' 으로 만들기 → 여러 장짜리 덱",
     "await kind('deck'); qa('.nd-tpl[data-tpl]').find(x=>x.dataset.tpl==='consulting').click(); q('#ndTitle').value='컨설팅 시험'; q('#ndOk').click(); const r=await window.__p; const d=await (await fetch('/api/deck/'+r.id)).json();"
     "return r.kind==='deck'&&d.title==='컨설팅 시험'&&d.slides.length>=10&&!d.kind||JSON.stringify([r,d.slides&&d.slides.length,d.kind])"),
    ("시트 + 테마로 만들기 → 그 테마의 시트 문서",
     "await openNew(); await kind('sheet'); const t=qa('.nd-tpl[data-tpl]').find(x=>x.dataset.tpl); const name=t.dataset.tpl; t.click(); q('#ndTitle').value='테마 시트'; q('#ndOk').click(); const r=await window.__p; const d=await (await fetch('/api/deck/'+r.id)).json();"
     "return r.kind==='sheet'&&d.kind==='sheet'&&d.title==='테마 시트'&&d.sheets.length>=1&&(d.theme===name||(d.theme&&d.theme.name===name))||JSON.stringify([r,name,d.theme,d.sheets&&d.sheets.length])"),
]


def newdoc_all_steps():
    """새 문서 창 - 세 종류 모두 템플릿 + 파일 가져오기(716e328 · 47ab604). 앞 5단계는 개발 세션 탐침(newdoc_probe.py) 그대로"""
    J = H + ND_J
    pick = ("const pickFile=async(url,name,type)=>{const b=await (await fetch(url,{cache:'no-store'})).blob();const dt=new DataTransfer();dt.items.add(new File([b],name,{type}));const f=q('#ndFile');f.files=dt.files;f.dispatchEvent(new Event('change',{bubbles:true}));};"
            # 실패 진단(판정 · 기대값 · 상한 그대로): ex = 내보내기 응답 요약(ok · status · url · 오류 글 · ms) · url 이 없으면 가져오기로 넘기지 않고 바로 export-failed
            "const exportOf=async(id)=>{const t0=Date.now();let x=null,j=null;try{x=await fetch('/api/export/'+id,{method:'POST',headers:{'Content-Type':'application/json'},body:'{}'});j=await x.json().catch(()=>null);}"
            "catch(e){return {ok:false,status:null,url:null,err:String(e),ms:Date.now()-t0};}"
            "return {ok:x.ok,status:x.status,url:(j&&j.url)||null,err:(j&&(j.error||j.message||j.detail))||(x.ok?null:'HTTP '+x.status),ms:Date.now()-t0};};"
            "const ndErr=()=>{const e=q('#ndErr');return e?e.textContent.trim():null;};")
    return [step(n, J + js) for n, js in ND_PROBE] + [
        step("새 문서 ⑥ 파일 고르기로 PowerPoint(.pptx) 가져오기 - 내보낸 덱을 [PowerPoint 가져오기] 로 → 새 슬라이드 덱 · 장 수 같음",
             J + pick + "const T0=Date.now();const src=(await (await fetch('/api/decks')).json()).find(d=>d.title==='컨설팅 시험');const ex=await exportOf(src.id);"
                        "if(!ex.url)return JSON.stringify({r:'export-failed',ex,ms:Date.now()-T0});await openNew();await kind('deck');"
                        "await pickFile(ex.url,'가져온 컨설팅.pptx','application/vnd.openxmlformats-officedocument.presentationml.presentation');const r=await Promise.race([window.__p,new Promise(z=>setTimeout(()=>z('timeout'),120000))]);"
                        "const err=ndErr();const d=r&&r.id&&await (await fetch('/api/deck/'+r.id)).json();const s0=(await (await fetch('/api/deck/'+src.id)).json()).slides.length;"
                        "return !!d&&!d.kind&&d.slides.length===s0 || JSON.stringify({r,s0,n:d&&d.slides&&d.slides.length,kind:d&&d.kind,ex,ndErr:err,ms:Date.now()-T0});", timeout=150000),
        step("새 문서 ⑦ 파일 고르기로 Excel(.xlsx) 가져오기 - 내보낸 시트를 시트 종류의 [Excel 가져오기] 로 → 새 시트 문서 · 탭 수 같음",
             J + pick + "const T0=Date.now();const src=(await (await fetch('/api/decks')).json()).find(d=>d.title==='테마 시트');const ex=await exportOf(src.id);"
                        "if(!ex.url)return JSON.stringify({r:'export-failed',ex,ms:Date.now()-T0});await openNew();await kind('sheet');"
                        "await pickFile(ex.url,'가져온 시트.xlsx','application/vnd.openxmlformats-officedocument.spreadsheetml.sheet');const r=await Promise.race([window.__p,new Promise(z=>setTimeout(()=>z('timeout'),120000))]);"
                        "const err=ndErr();const d=r&&r.id&&await (await fetch('/api/deck/'+r.id)).json();const t0=(await (await fetch('/api/deck/'+src.id)).json()).sheets.length;"
                        "return !!d&&d.kind==='sheet'&&d.sheets.length===t0 || JSON.stringify({r,t0,n:d&&d.sheets&&d.sheets.length,kind:d&&d.kind,ex,ndErr:err,ms:Date.now()-T0});", timeout=150000),
        step("새 문서 ⑧ 시트 [자세히…] - 예전 시트 창(.nx-sn)이 있으면 그 창으로(없으면 단추 없음)",
             J + "await openNew();await kind('sheet');const m=q('#ndMore');if(!m)return !window.NexaSheetNew || 'NexaSheetNew 있는데 단추 없음';m.click();await until(()=>q('.nx-sn'),4000);const ok=!!q('.nx-sn');"
                 "document.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true}));await tick(300);document.querySelectorAll('.nx-sn,.nd-back,.nd-box').forEach(e=>e.remove());return ok || 'no .nx-sn';"),
    ]


POLL_DEL = {"id": "pgpdel", "title": "지울 문서", "kind": "page", "slides": [], "blocks": [{"id": "d1", "type": "p", "runs": [{"t": "곧 지움"}]}]}


def poll_steps():
    """밖의 변경 따라가기(page.js poll - 3초마다 /api/version) - 다른 창·AI 저장"""
    X = ("const ext=async(id,f)=>{const r=await fetch('/api/deck/'+id,{cache:'no-store'});const v=r.headers.get('X-Deck-Version');const d=await r.json();f(d);"
         "const p=await fetch('/api/deck/'+id+'?base='+v+'&merge=1',{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)});return p.status;};"
         "const setT=(d,id,t)=>{const b=d.blocks.find(x=>x.id===id);b.runs=[{t}];};const toastT=()=>(document.querySelector('#toast')||{}).textContent||'';")
    return [
        step("밖의 변경 ① 깨끗한 화면 - 밖에서 q2 를 고쳐 저장 → 4초 안에 화면에 그 글 · 토스트 '밖에서 바뀐 문서를 다시 불러왔습니다 - … 변경 탭' · 선택(q1) 유지",
             H + X + "await idle();E.ed.focus();E.ed.select({id:'q1',off:1});const st=await ext('pgpoll',(d)=>setT(d,'q2','밖 고침'));let seen='';"
                     "const ok=await until(async()=>{const t=toastT();if(/밖에서 바뀐/.test(t))seen=t;return el('q2')&&el('q2').textContent==='밖 고침';},5000);await new Promise(r=>setTimeout(r,100));if(!seen)seen=toastT();"
                     "const sel=E.ed.selection();return st===200&&ok&&/밖에서 바뀐 문서를 다시 불러왔습니다/.test(seen)&&sel&&sel.f.id==='q1' || JSON.stringify({st,ok,q2:el('q2')&&el('q2').textContent,toast:seen,sel:sel&&sel.f});"),
        step("밖의 변경 ② 고치는 중(저장 전) - 밖에서 q3 을 고친 뒤 poll → 저장하며 병합 · 내 q1 글과 밖의 q3 글이 둘 다 서버·화면에",
             H + X + "await E.poll();await idle();const f=await srv('pgpoll');const t=(id)=>tx(f.blocks.find(b=>b.id===id));"
                     "return window.__extSt===200&&t('q1').includes('내글')&&t('q3')==='밖 셋'&&el('q3').textContent==='밖 셋'&&tx(S.deck.blocks.find(b=>b.id==='q1')).includes('내글') || JSON.stringify({st:window.__extSt,q1:t('q1'),q3:t('q3'),scr:el('q3')&&el('q3').textContent,status:document.querySelector('#status').textContent});",
             pre=X + "await idle();E.ed.focus();E.ed.select({id:'q1',off:2});window.__extSt=await ext('pgpoll',(d)=>setT(d,'q3','밖 셋'));", cdp=INS("내글"), wait=50),
        step("밖의 변경 ④ 표 칸을 편집 중(초점만) - 밖에서 q2 를 고침 → 다시 그려져도 오류 없음 · 칸 글 그대로 · 초점이 그 칸(.pg-cell)으로 돌아옴",
             H + X + "await idle();const c=[...document.querySelectorAll('#ed .pg-cell')][0];c.focus();const st=await ext('pgpoll',(d)=>setT(d,'q2','밖 둘째'));window.__errs=[];window.addEventListener('error',(e)=>window.__errs.push(String(e.message)));"
                     "const ok=await until(async()=>el('q2')&&el('q2').textContent==='밖 둘째',5000);await new Promise(r=>setTimeout(r,200));const a=document.activeElement;const inCell=!!(a&&a.closest&&a.closest('.pg-cell'));"
                     "window.__pollNote='표 칸 편집 중 밖 변경: 초점 '+(inCell?'칸에 남음':'잃음('+(a&&a.tagName)+')');const cellTxt=(document.querySelector('#ed .pg-cell')||{}).textContent;"
                     "return st===200&&ok&&!window.__errs.length&&cellTxt==='칸'&&inCell&&a.classList.contains('pg-cell') || JSON.stringify({st,ok,errs:window.__errs,cellTxt,inCell,active:a&&a.className});"),
        step("밖의 변경 ④ 이어 친 글이 그 칸(첫 칸)에 들어감",
             H + "await new Promise(r=>setTimeout(r,150));await idle();const c=document.querySelector('#ed .pg-cell');const t=S.deck.blocks.find(b=>b.id==='qt');const ct=(t.rows[0].cells[0].blocks||[]).map(tx).join('');"
                 "return c.textContent==='칸이어'&&ct==='칸이어' || JSON.stringify({scr:c.textContent,doc:ct,q1:tx(S.deck.blocks.find(b=>b.id==='q1'))});", cdp=INS("이어"), wait=100),
        step("밖의 변경 ⑥ 실행 취소 - 내 글을 치고 저장 → 밖에서 q2 고침이 반영된 뒤 실행 취소 단추가 켜져 있음 · 실행 취소(E.undo) → 내 글만 사라지고 밖의 글은 남음(서버도)",
             H + X + "await idle();const st=await ext('pgpoll',(d)=>setT(d,'q2','밖 여섯'));const ok=await until(async()=>el('q2')&&el('q2').textContent==='밖 여섯',5000);"
                     "const ub=document.querySelector('[data-act=undo]');const en=ub&&!ub.disabled;const before=tx(S.deck.blocks.find(b=>b.id==='q3'));E.ed.focus();E.undo();await new Promise(r=>setTimeout(r,150));await idle();"
                     "const f=await srv('pgpoll');const t=(d,id)=>tx(d.blocks.find(b=>b.id===id));"
                     "return st===200&&ok&&en&&before.includes('끝말')&&!t(S.deck,'q3').includes('끝말')&&t(S.deck,'q2')==='밖 여섯'&&!t(f,'q3').includes('끝말')&&t(f,'q2')==='밖 여섯' || JSON.stringify({st,ok,en,before,q3:t(S.deck,'q3'),q2:t(S.deck,'q2'),srv:[t(f,'q2'),t(f,'q3')]});",
             pre="await idle();E.ed.focus();const b=S.deck.blocks.find(x=>x.id==='q3');E.ed.select({id:'q3',off:tx(b).length});", cdp=INS("끝말"), wait=100),
    ]


def live_steps():
    """실시간 연결(nexa-live.js SSE) - 페이지도 슬라이드·시트(live_test)와 같은 기준: 밖의 저장을 폴링 없이 받고, 함께 보는 사람을 칩과 문단 띠로 보인다"""
    X = ("const ext=async(id,f)=>{const r=await fetch('/api/deck/'+id,{cache:'no-store'});const v=r.headers.get('X-Deck-Version');const d=await r.json();f(d);"
         "const p=await fetch('/api/deck/'+id+'?base='+v+'&merge=1',{method:'PUT',headers:{'Content-Type':'application/json','X-Nexa-Tab':'zz-other'},body:JSON.stringify(d)});return p.status;};"
         "const setT=(d,id,t)=>{const b=d.blocks.find(x=>x.id===id);b.runs=[{t}];};const tick=(ms)=>new Promise(r=>setTimeout(r,ms));"
         "const vc=()=>performance.getEntriesByType('resource').filter(e=>/\\/api\\/version\\//.test(e.name)).length;"
         "const pres=(b)=>fetch('/api/presence/pgpoll',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(b)});"
         "const chip=()=>{const c=document.querySelector('#liveChip');return c&&!c.hidden?c.textContent:'';};")
    return [
        step("실시간 ③ 연결이 살아 있음 - NexaPageEditor.live().healthy() 가 true",
             H + "const ok=await until(async()=>!!(E.live&&E.live()&&E.live().healthy()),8000);return ok?true:JSON.stringify({live:!!(E.live&&E.live()),healthy:!!(E.live&&E.live()&&E.live().healthy())});"),
        step("실시간 ① 밖의 저장이 폴링 없이 곧 반영 - 저장 뒤 1초 안에 화면에 그 글 · 6초 동안 /api/version 호출 2번 이하(3초 폴링이면 2번 이상 더)",
             H + X + "await idle();await tick(1800);const before=vc();const st=await ext('pgpoll',(d)=>setT(d,'q2','실시간 고침'));const t0=Date.now();"
                     "const ok=await until(async()=>el('q2')&&el('q2').textContent==='실시간 고침',5000);const dt=Date.now()-t0;await tick(6000);const calls=vc()-before;"
                     "return st===200&&ok&&dt<1000&&calls<=2?true:JSON.stringify({st,ok,dt,calls,healthy:!!(E.live()&&E.live().healthy()),q2:el('q2')&&el('q2').textContent});"),
        step("실시간 ② 함께 보는 사람 - 다른 창이 q3 문단에 있으면 '함께 1' 칩 · 그 문단에 data-live 와 왼쪽 색 띠 · 이름",
             H + X + "const r=await pres({tab:'zz-other',where:{block:'q3'},user:'홍길동'});const ok=await until(async()=>/함께 1/.test(chip())&&el('q3')&&el('q3').dataset.live==='zz-other',5000);"
                     "const e=el('q3');const sh=e?e.style.boxShadow:'';const ti=e?e.title:'';const n=document.querySelectorAll('#ed [data-live]').length;"
                     "return r.status===200&&ok&&!!sh&&ti.includes('홍길동')&&n===1?true:JSON.stringify({st:r.status,chip:chip(),live:e&&e.dataset.live,sh,ti,n,others:E.live()&&E.live().others()});"),
        step("  그 창이 나가면 칩과 띠가 사라진다",
             H + X + "const r=await pres({tab:'zz-other',where:{},user:'홍길동',leave:true});const ok=await until(async()=>!chip()&&!document.querySelector('#ed [data-live]'),5000);const e=el('q3');"
                     "return r.status===200&&ok&&!(e&&e.style.boxShadow)?true:JSON.stringify({st:r.status,chip:chip(),n:document.querySelectorAll('#ed [data-live]').length,sh:e&&e.style.boxShadow});"),
        step("실시간 ④ 내 저장 직후 밖의 저장 - 바로 다시 읽지 않고(내 저장 뒤 1.5초 안은 미룸) 1.5초쯤 뒤 반영 · 내 글도 그대로(화면·서버)",
             H + X + "await idle();const t0=S.savedAt||Date.now();const st=await ext('pgpoll',(d)=>setT(d,'q2','직후 밖'));const tp=Date.now()-t0;"
                     "const ok=await until(async()=>el('q2')&&el('q2').textContent==='직후 밖',8000);const dt=Date.now()-t0;await idle();const f=await srv('pgpoll');const t=(d,id)=>tx(d.blocks.find(b=>b.id===id));"
                     "return st===200&&ok&&dt>=1000&&dt<=5000&&t(S.deck,'q1').includes('직전')&&t(f,'q1').includes('직전')&&t(f,'q2')==='직후 밖'?true:JSON.stringify({st,ok,tp,dt,savedAt:S.savedAt,q1:t(S.deck,'q1'),srv:[t(f,'q1'),t(f,'q2')],q2:el('q2')&&el('q2').textContent});",
             pre="await idle();E.ed.focus();E.ed.select({id:'q1',off:0});", cdp=INS("직전"), wait=100),
    ]


CSP_TXT = "".join(f"다단 문단 나눔 시험 글 {i:02d}번째 줄입니다. " for i in range(1, 61))  # 한 단에 다 안 들어가는 긴 문단(약 1,400자)
CSP_ADD = "".join(f"늘린 글 {i:02d} 실행 취소로 걷힐 조각입니다. " for i in range(1, 61))
CSP_DOC = {"id": "pgcsp", "title": "다단 문단 나눔", "kind": "page", "slides": [], "blocks": [
    {"id": "c1", "type": "p", "runs": [{"t": CSP_TXT}]},
    {"id": "c2", "type": "p", "runs": [{"t": "뒤 문단"}]}]}
CSP = ("const parts=(id)=>[...document.querySelectorAll('#ed '+(id?'[data-id='+id+'] ':'')+'.pg-colpart')];const blk=(id)=>S.deck.blocks.find(b=>b.id===id);"
       "const at=(p)=>parseInt(p._at,10);const top=(id,off)=>{const r=cr(id,off);return r?Math.round(r.top):null;};const lft=(id,off)=>{const r=cr(id,off);return r?Math.round(r.left):null;};"
       "const CD=()=>JSON.stringify({np:parts().length,at:parts().map(p=>p._at).slice(0,2),bad:audit().slice(0,2),sel:(E.ed.selection()||{}).f}).slice(0,110);const FX=(o)=>(JSON.stringify(o)+CD()).slice(0,199);")
CSP_PRE = "const parts=()=>[...document.querySelectorAll('#ed .pg-colpart')];const blk=(id)=>S.deck.blocks.find(b=>b.id===id);await new Promise(r=>setTimeout(r,600));"


def csplit_steps():
    """다단 구역의 문단을 단 경계에서 나눈다(PG-101 2차 - 꼬리 줄을 span.pg-colpart 로 보이는 곳만 옮김) - 실제 편집기에서: 개발 세션이 확인하지 못한 것 ①~⑤"""
    J = H + FL + CSP
    return [
        step("다단 나눔 ⓪ 2단 문서의 긴 문단 - 단 경계에서 나뉨(조각 1개 이상) · 꼬리 첫 글자가 머리보다 오른쪽 단 또는 다음 쪽 · 글자 수 그대로 · 쪽 밖에 걸친 줄 없음",
             J + "await settle();const p=parts('c1');if(!p.length)return ('no colpart · '+CD()).slice(0,199);const off=at(p[0]);const h=cr('c1',0),t=cr('c1',off),b=cr('c1',off-1);"
                 "const moved=t.left>h.left+50||pageAt(t.top,t.bottom)>pageAt(h.top,h.bottom);const up=t.top<b.top-20||pageAt(t.top,t.bottom)>pageAt(b.top,b.bottom);"
                 "return S.deck.page.columns.count===2&&off>0&&off<tx(blk('c1')).length&&moved&&up&&el('c1').textContent===tx(blk('c1'))&&audit().length===0 || FX({off,len:tx(blk('c1')).length,moved,up,h:[Math.round(h.left),Math.round(h.top)],t:[Math.round(t.left),Math.round(t.top)]});"),
        step("다단 나눔 ① 한글 조합 중(꼬리에서 ㅎ → 하) - 조합 중에는 다시 나누지 않는다(조각 노드 그대로) · 모델은 아직 그대로 · 화면에는 조합 글자",
             J + "const c=window.__cs,p=parts('c1');const dom=el('c1').textContent;"
                 "return !!c&&p[0]===c.node&&tx(blk('c1')).length===c.len&&dom.length===c.len+1&&dom.slice(c.off+3,c.off+4)==='하' || FX({same:p[0]===(c&&c.node),model:tx(blk('c1')).length,dom:dom.length,len:c&&c.len,ch:dom.slice((c?c.off:0)+2,(c?c.off:0)+6)});",
             pre=CSP_PRE + "const off=parseInt(parts()[0]._at,10);E.ed.focus();E.ed.select({id:'c1',off:off+3});window.__cs={off,len:tx(blk('c1')).length,t:tx(blk('c1')),node:parts()[0]};",
             cdp=[{"method": "Input.imeSetComposition", "params": {"text": "ㅎ", "selectionStart": 1, "selectionEnd": 1}, "wait": 60},
                  {"method": "Input.imeSetComposition", "params": {"text": "하", "selectionStart": 1, "selectionEnd": 1}, "wait": 120}], wait=100),
        step("다단 나눔 ① 조합 끝(한) - 모델에 그 자리로 들어감 · 다시 나뉨(조각 있음 · 글자 수 = 모델) · 커서는 넣은 글자 뒤 · 걸친 줄 없음",
             J + "await settle();const c=window.__cs,t=tx(blk('c1')),sel=(E.ed.selection()||{}).f;const want=c.t.slice(0,c.off+3)+'한'+c.t.slice(c.off+3);"
                 "return t===want&&el('c1').textContent===t&&parts('c1').length>=1&&audit().length===0&&sel&&sel.id==='c1'&&sel.off===c.off+4 || FX({eq:t===want,dl:t.length-c.t.length,x:t.slice(c.off,c.off+8),domEq:el('c1').textContent===t,off:c.off});",
             cdp=INS("한"), wait=150),
        step("다단 나눔 ② 머리 끝 줄에서 아래 화살표 → 커서가 꼬리 첫 줄로(글자 위치는 늘고 · 화면은 다음 단 머리)",
             J + "await tick(150);const c=window.__cs2,sel=(E.ed.selection()||{}).f;if(!sel)return ('no selection '+CD()).slice(0,199);const off=at(parts('c1')[0]);"
                 "const y0=top('c1',c.from),y1=top('c1',Math.min(sel.off,tx(blk('c1')).length-1)),yt=top('c1',off);"
                 "return sel.id==='c1'&&sel.off>=off&&sel.off>c.from&&Math.abs(y1-yt)<=3&&y1!==y0 || FX({from:c.from,to:sel.off,off,y0,y1,yt,x0:lft('c1',c.from),x1:lft('c1',Math.min(sel.off,tx(blk('c1')).length-1))});",
             pre=CSP_PRE + "const off=parseInt(parts()[0]._at,10);E.ed.focus();E.ed.select({id:'c1',off:off-3});window.__cs2={from:off-3};", cdp=KEY("ArrowDown", "ArrowDown", 40), wait=150),
        step("다단 나눔 ③ 짧은 뒤 문단에 긴 글을 넣으면 그 문단도 나뉨 → 실행 취소로 글이 줄면 조각이 걷힘(글·화면 그대로 · 걸친 줄 없음)",
             J + "await settle();const n1=parts('c2').length,l1=tx(blk('c2')).length,b1=audit().length;E.ed.focus();E.undo();await settle();"
                 "const n2=parts('c2').length,t2=tx(blk('c2'));return n1>=1&&l1>1000&&b1===0&&n2===0&&t2==='뒤 문단'&&el('c2').textContent==='뒤 문단'&&parts('c1').length>=1&&audit().length===0 || FX({n1,l1,b1,n2,t2:t2.slice(0,20)});",
             pre="await idle();E.ed.focus();E.ed.select({id:'c2',off:0});", cdp=INS(CSP_ADD), wait=200),
        step("다단 나눔 ④ 저장한 문서 JSON 에 나눔 흔적 없음(pg-colpart · data-pg-split · pg-gap 없음 · c1 은 run 하나 · 글 = 화면 모델)",
             J + "await idle();const r=await fetch('/api/deck/pgcsp',{cache:'no-store'});const raw=await r.text();const f=JSON.parse(raw);const b=f.blocks.find(x=>x.id==='c1');"
                 "return !/colpart|pg-split|pg-gap|colsplit/.test(raw)&&b.runs.length===1&&tx(b)===tx(blk('c1'))&&Object.keys(b).sort().join()==='id,runs,type' || JSON.stringify({hit:(raw.match(/colpart|pg-split|pg-gap|colsplit/)||[])[0],runs:b.runs.length,keys:Object.keys(b),eq:tx(b)===tx(blk('c1'))}).slice(0,199);"),
        step("다단 나눔 ⑤ 150% 확대에서도 나뉘어 있고 쪽 밖에 걸친 줄 없음 · 100% 로 돌려도 같음",
             J + "chg('#selZoom','1.5');await settle();const n15=parts('c1').length,b15=audit().slice(0,5),a15=parts('c1')[0]&&parts('c1')[0]._at,st15=parts('c1')[0]&&[parts('c1')[0].style.left,parts('c1')[0].style.top],bd15=bodies().map(x=>x.map(Math.round)).slice(0,2);chg('#selZoom','1');await settle();const n10=parts('c1').length,b10=audit().slice(0,5),a10=parts('c1')[0]&&parts('c1')[0]._at;"
                 "return n15>=1&&!b15.length&&n10>=1&&!b10.length || FX({b15:b15.slice(0,2),a15,st15,bd15,n10,b10:b10.slice(0,1),st10:parts('c1')[0]&&[parts('c1')[0].style.left,parts('c1')[0].style.top]});"),
    ]


CSF_L = lambda a, b: "".join(f"각주 다단 시험 글 {i:03d}번째 줄입니다. " for i in range(a, b))  # noqa: E731
CSF_DOC = {"id": "pgcsf", "title": "다단 각주 문단 나눔", "kind": "page", "slides": [], "blocks": [
    {"id": "f1", "type": "p", "runs": [{"t": CSF_L(1, 5)}, {"t": "머리낱말", "fn": "머리 쪽 각주 글"}, {"t": " " + CSF_L(5, 125)}, {"t": "꼬리낱말", "fn": "꼬리 쪽 각주 글"}, {"t": " 끝 줄입니다."}]},
    {"id": "f2", "type": "p", "runs": [{"t": "뒤 문단"}]}]}
CSF = ("const qa=(s)=>[...document.querySelectorAll(s)];const shs=()=>qa('.pg-sheet').map(x=>x.getBoundingClientRect());const pgOf=(r)=>shs().findIndex(x=>r.top>=x.top-1&&r.top<=x.bottom);"
       "const refs=()=>qa('#ed [data-fn]').map(sp=>{const c=sp.getClientRects();return {n:sp.dataset.fnn,p:pgOf(c[c.length-1])};});"
       "const inBox=()=>qa('.pg-fnotes').flatMap(b=>[...b.children].map(c=>({n:c.querySelector('sup').textContent,p:+b.dataset.page-1})));"
       "const boxes=()=>qa('.pg-fnotes').map(b=>{const k=+b.dataset.page-1,sh=shs()[k],r=b.getBoundingClientRect(),mm=sh.width/S.box.w,bottom=sh.bottom-S.box.b*mm;"
       "const tx_=qa('#ed > .nt-p').flatMap(p=>{const w=document.createTreeWalker(p,4),rg=document.createRange(),a=[];let n;while((n=w.nextNode())){rg.selectNodeContents(n);for(const c of rg.getClientRects())if(c.width>0&&c.height>0)a.push(c);}return a;})"
       ".filter(c=>c.top>=sh.top&&c.bottom<=sh.bottom);return {k,off:Math.round(Math.abs(r.bottom-bottom)),over:tx_.filter(c=>c.bottom>r.top+1&&c.top<r.bottom-1).length,n:b.children.length};});")


def csplit_fn_steps():
    """다단 구역에서 각주가 달린 문단도 단 경계에서 나눈다(1974d97) - 2단 문서 · 긴 문단의 머리 쪽 낱말과 꼬리 쪽 낱말에 각주 하나씩"""
    J = H + FL + CSP + CSF
    return [
        step("다단 각주 나눔 ① 각주가 달린 긴 문단이 나뉨(조각 1개 이상) · 글자 수 그대로 · 쪽 밖에 걸친 줄 없음",
             J + "await settle();const n=parts('f1').length;return S.deck.page.columns.count===2&&n>=1&&el('f1').textContent===tx(blk('f1'))&&audit().length===0 || FX({n,eq:el('f1').textContent===tx(blk('f1')),pages:S.pages});"),
        step("다단 각주 나눔 ② 본문의 각주 번호가 각각 한 번만 보임([data-fn] 수 = 각주 수 2 · 번호 1·2 · 나뉜 앞 조각에는 번호 없음)",
             J + "await settle();const sp=qa('#ed [data-fn]'),held=qa('#ed [data-fn-hold]');const shown=sp.map(x=>getComputedStyle(x,'::after').content).join();const hid=held.every(x=>getComputedStyle(x,'::after').content==='none');"
                 "return sp.length===2&&sp.map(x=>x.dataset.fnn).join()==='1,2'&&shown==='\"1\",\"2\"'&&hid || FX({n:sp.length,fnn:sp.map(x=>x.dataset.fnn),shown,held:held.length,hid});"),
        step("다단 각주 나눔 ③ 쪽 아래 각주 상자 - 머리 쪽 각주는 머리가 있는 쪽(1쪽)에 · 꼬리는 다음 쪽이라 꼬리 쪽 각주는 그 쪽(2쪽)에",
             J + "await settle();const r=refs(),b=inBox();return r.length===2&&JSON.stringify(r)===JSON.stringify(b)&&r[0].p===0&&r[1].p>=1&&qa('.pg-sheet').length>=2 || FX({r,b,sheets:qa('.pg-sheet').length});"),
        step("다단 각주 나눔 ④ 각주 상자가 그 쪽 본문 아래 끝에 붙고 본문 줄과 겹치지 않는다",
             J + "await settle();const o=boxes();return o.length>=2&&o.every(x=>x.off<=2&&x.over===0) || FX({o});"),
        step("다단 각주 나눔 ⑤ 각주를 하나 더 달면 다시 계산(각주 3 · 번호 1·2·3 · 걸친 줄·겹침 없음) → 실행 취소로 지우면 처음 그대로(각주 2 · 걸친 줄·겹침 없음)",
             J + "await settle();const t0=tx(blk('f1'));E.ed.focus();E.ed.select({id:'f1',off:700});const op=window.prompt;window.prompt=()=>'가운데 각주 글';document.querySelector('[data-act=fn]').click();window.prompt=op;await settle();"
                 "const n3=qa('#ed [data-fn]').map(x=>x.dataset.fnn).join(),a3=audit().length,o3=boxes(),m3=JSON.stringify(refs())===JSON.stringify(inBox());E.ed.focus();E.undo();await settle();"
                 "const n2=qa('#ed [data-fn]').map(x=>x.dataset.fnn).join(),a2=audit().length,o2=boxes(),m2=JSON.stringify(refs())===JSON.stringify(inBox());"
                 "return n3==='1,2,3'&&a3===0&&m3&&o3.every(x=>x.off<=2&&x.over===0)&&n2==='1,2'&&a2===0&&m2&&o2.every(x=>x.off<=2&&x.over===0)&&tx(blk('f1'))===t0&&parts('f1').length>=1 || FX({n3,a3,m3,o3,n2,a2,m2,o2,same:tx(blk('f1'))===t0});"),
    ]


PRN_DOC = {"id": "pgprn", "title": "다단 인쇄", "kind": "page", "slides": [], "blocks": [
    {"id": "h1", "type": "p", "runs": [{"t": "머리 문단 HEAD"}]},
    {"id": "c1", "type": "p", "runs": [{"t": " ".join(f"M{i:03d} 가나다라 마바사 아자차카 타파하" for i in range(1, 221))}]},
    {"id": "c2", "type": "p", "runs": [{"t": "꼬리 문단 TAIL"}]}],
    "objects": [{"id": "po1", "type": "shape", "shape": "rect", "anchor": "h1", "rel": "page", "x": 120, "y": 8, "w": 50, "h": 12, "blocks": [{"id": "pob1", "type": "p", "runs": [{"t": "OBJMARK"}]}]}]}


def pdf_page_texts(data):
    """PDF 쪽마다의 글(공백 뺌) - 표준 라이브러리 읽개(pdf_text - 객체 스트림까지 읽는다). 못 읽으면 None"""
    if not data:
        return None
    try:
        import pdf_text
        with tmpfiles.temp_dir("pg-pdf") as d_:
            f_ = Path(d_) / "x.pdf"
            f_.write_bytes(data)
            return ["".join((p.get("text") or "").split()) for p in pdf_text.read(str(f_))["pages"]]
    except Exception as e_:  # noqa: BLE001
        print("   (PDF 글 읽기 실패 - 쪽 수는 /Type /Page 세기로)", repr(e_)[:160])
        return None


def pdf_count(data):
    """PDF 쪽 수 - pdf_text 로 센다(Chrome PDF 는 쪽 객체가 객체 스트림 안에 있어 /Type /Page 글자 세기로는 덜 세일 수 있다). 못 읽으면 글자 세기"""
    t_ = pdf_page_texts(data)
    if t_ is not None:
        return len(t_)
    import re
    return (len(re.findall(rb"/Type\s*/Page\b", data)) - len(re.findall(rb"/Type\s*/Pages\b", data))) if data else 0


def print_steps():
    """다단 문서의 인쇄(PG-110 2단계) - 화면 쪽별 표지 모으기(서버 Chrome PDF 와 비교용) · 브라우저 안에서 인쇄 진입/복귀"""
    SCAN = ("const tick=(ms)=>new Promise(r=>setTimeout(r,ms||200));await tick(1200);const shs=[...document.querySelectorAll('.pg-sheet')].map(x=>x.getBoundingClientRect());"
            "const per=shs.map(()=>new Set()),rg=document.createRange(),tw=document.createTreeWalker(document.querySelector('#ed'),4);let n;"
            "while((n=tw.nextNode())){const re=/M\\d{3}|HEAD|TAIL/g;let m;while((m=re.exec(n.data))){rg.setStart(n,m.index);rg.setEnd(n,m.index+m[0].length);const r=rg.getClientRects()[0];if(!r)continue;"
            "const k=shs.findIndex(x=>r.top>=x.top-1&&r.bottom<=x.bottom+1);if(k>=0)per[k].add(m[0]);}}")
    return [
        step("다단 인쇄 ⓪ 화면 쪽별 표지(서버 Chrome PDF 와 비교용)",
             H + SCAN + "const o={pages:S.pages,parts:document.querySelectorAll('#ed .pg-colpart').length,per:per.map(x=>[...x].sort())};"
                        "return S.deck.page.columns.count===2&&o.pages>=2&&o.parts>=1?'PRNSCREEN='+JSON.stringify(o):'BAD '+JSON.stringify({pages:o.pages,parts:o.parts,cols:S.deck.page.columns});", dump=True),
        step("다단 인쇄 ⑤ 인쇄 진입(print 매체 + beforeprint) → 쪽 사본(.pg-printpage) 수 = 쪽 수 · body.print-sheets · @page margin 0 · 원래 종이는 숨김 · 사본에 편집 속성 없음",
             H + "const tick=(ms)=>new Promise(r=>setTimeout(r,ms||200));const st=()=>document.getElementById('pg-print').textContent;const np=()=>document.querySelectorAll('#printPages .pg-printpage').length;"
                 "window.__prn={p0:S.pages,c0:document.querySelectorAll('#ed .pg-colpart').length,s0:st()};const p0=S.pages;window.dispatchEvent(new Event('beforeprint'));await tick(400);"
                 "const a={n:np(),cls:document.body.classList.contains('print-sheets'),m0:/margin:\\s*0\\s*;/.test(st()),hid:getComputedStyle(document.querySelector('#paper')).display,"
                 "ed:document.querySelectorAll('#printPages [contenteditable]').length,shown:getComputedStyle(document.querySelector('#printPages')).display};"
                 "return a.n===p0&&p0>=2&&a.cls&&a.m0&&a.hid==='none'&&a.ed===0&&a.shown==='block' || JSON.stringify({p0,a}).slice(0,199);",
             cdp=[{"method": "Emulation.setEmulatedMedia", "params": {"media": "print"}, "wait": 150}], wait=100),
        step("다단 인쇄 ⑤ 인쇄 끝(매체가 화면으로 돌아온 뒤 afterprint) → 사본 없음 · body.print-sheets 없음 · @page 되돌아옴 · 화면 그대로(종이 보임 · 쪽 수·조각 수)",
             H + "const tick=(ms)=>new Promise(r=>setTimeout(r,ms||200));const st=()=>document.getElementById('pg-print').textContent;const c=window.__prn;window.dispatchEvent(new Event('afterprint'));await tick(900);"
                 "const p=document.querySelector('#paper');const b={n:document.querySelectorAll('.pg-printpage').length,host:!!document.querySelector('#printPages'),cls:document.body.classList.contains('print-sheets'),"
                 "same:st()===c.s0,pages:S.pages,parts:document.querySelectorAll('#ed .pg-colpart').length,paper:getComputedStyle(p).display!=='none'&&p.offsetHeight>0};"
                 "return b.n===0&&!b.host&&!b.cls&&b.same&&b.pages===c.p0&&b.parts===c.c0&&b.paper || JSON.stringify({p0:c.p0,c0:c.c0,b}).slice(0,199);",
             cdp=[{"method": "Emulation.setEmulatedMedia", "params": {"media": ""}, "wait": 250}], wait=100),
    ]


def print_back_steps(tag):
    """인쇄 뒤 쪽 나눔 다시 재기 - print 매체가 아직 켜진 채 afterprint 가 오는 순서: 그때는 다시 재지 않고(인쇄 규칙으로 재면 틀린다), 매체가 화면으로 돌아온 뒤 인쇄 전과 같아야 한다"""
    K = ("const tick=(ms)=>new Promise(r=>setTimeout(r,ms||200));const cnt=(q)=>document.querySelectorAll(q).length;"
         "const key=()=>[S.pages,cnt('#sheets .pg-sheet'),cnt('#ed .pg-colpart'),cnt('#ed .pg-gap'),cnt('#ed tr.pg-gaprow')].join();")
    return [
        step(f"인쇄 뒤 다시 재기 ① {tag} - print 매체를 켠 채 beforeprint → afterprint: 아직 인쇄 매체인 동안에는 쪽 나눔을 다시 재지 않는다(쪽 수·종이 장·조각·빈 자리 수 그대로)",
             H + K + "await tick(800);const k0=key();window.__pb={k0};window.dispatchEvent(new Event('beforeprint'));await tick(400);window.dispatchEvent(new Event('afterprint'));await tick(900);const k1=key();"
                     "return S.pages>=2&&k1===k0&&!document.querySelector('#printPages') || JSON.stringify({k0,k1,host:!!document.querySelector('#printPages'),cls:document.body.className}).slice(0,199);",
             cdp=[{"method": "Emulation.setEmulatedMedia", "params": {"media": "print"}, "wait": 150}], wait=100),
        step(f"인쇄 뒤 다시 재기 ② {tag} - 매체가 화면으로 돌아온 뒤: 인쇄 전과 같음(쪽 수·종이 장·조각·빈 자리 수) · 종이 보임 · 인쇄 상태 아님",
             H + K + "await tick(1500);const k2=key(),p=document.querySelector('#paper');const vis=getComputedStyle(p).display!=='none'&&p.offsetHeight>0;const cls=document.body.className;"
                     "return k2===window.__pb.k0&&vis&&!/print-sheets|printing/.test(cls)&&!document.querySelector('#printPages') || JSON.stringify({k0:window.__pb.k0,k2,vis,cls}).slice(0,199);",
             cdp=[{"method": "Emulation.setEmulatedMedia", "params": {"media": ""}, "wait": 300}], wait=100),
    ]


def _prm_block(k):
    t = f"K{k:02d} " + "문단 많은 다단 인쇄 시험 글입니다 가나다라 마바사 아자차카 타파하 " * 6
    if k == 2:
        return {"id": f"m{k:02d}", "type": "p", "runs": [{"t": t}, {"t": "앞각주말", "fn": "FNA 앞쪽 각주 글"}]}
    if k == 40:
        return {"id": f"m{k:02d}", "type": "p", "runs": [{"t": t}, {"t": "뒤각주말", "fn": "FNB 뒤쪽 각주 글"}]}
    return {"id": f"m{k:02d}", "type": "p", "runs": [{"t": t}]}


PRM_DOC = {"id": "pgprm", "title": "다단 인쇄 - 블록 많음", "kind": "page", "slides": [], "blocks": [_prm_block(k) for k in range(1, 49)],
           "objects": [{"id": "mo1", "type": "shape", "shape": "rect", "anchor": "m01", "rel": "page", "x": 120, "y": 8, "w": 50, "h": 12, "blocks": [{"id": "mob1", "type": "p", "runs": [{"t": "OBJA"}]}]},
                       {"id": "mo2", "type": "shape", "shape": "rect", "anchor": "m40", "rel": "page", "x": 120, "y": 8, "w": 50, "h": 12, "blocks": [{"id": "mob2", "type": "p", "runs": [{"t": "OBJB"}]}]}]}


def print_part_steps():
    """쪽 사본 인쇄의 부분 복제(ad223b2) - 쪽 사본마다 그 쪽에 보이는 블록·층만 들어가고, 남긴 블록의 자리는 원본과 같다"""
    PRE = ("const tick=(ms)=>new Promise(r=>setTimeout(r,ms||200));await tick(1500);const paper=document.querySelector('#paper'),pt=paper.getBoundingClientRect().top,ed=document.querySelector('#ed');"
           "const shs=[...document.querySelectorAll('#sheets .pg-sheet')].map(x=>x.getBoundingClientRect());const pg=(r)=>shs.findIndex(x=>r.top>=x.top-1&&r.top<x.bottom);"
           "const tops={};for(const e of ed.children)if(e.dataset.id)tops[e.dataset.id]=e.getBoundingClientRect().top-pt;"
           "const abs=(q)=>[...document.querySelectorAll(q)].filter(e=>getComputedStyle(e).position==='absolute');const per=(q)=>{const a=shs.map(()=>0);for(const e of abs(q)){const k=pg(e.getBoundingClientRect());if(k>=0)a[k]++;}return a;};"
           "const kp=shs.map(()=>new Set()),rg=document.createRange(),tw=document.createTreeWalker(ed,4);let n;while((n=tw.nextNode())){const re=/K\\d{2}/g;let m;while((m=re.exec(n.data))){rg.setStart(n,m.index);rg.setEnd(n,m.index+3);const r=rg.getClientRects()[0];if(!r)continue;const k=pg(r);if(k>=0)kp[k].add(m[0]);}}"
           "window.__pm={p0:S.pages,n0:ed.children.length,tops,objs:per('#objs > *'),fn:shs.map((_,k)=>document.querySelectorAll('.pg-fnotes[data-page=\"'+(k+1)+'\"]').length),kp:kp.map(x=>[...x].sort()),"
           "objA:pg(([...document.querySelectorAll('#objs *')].find(e=>e.textContent.trim()==='OBJA')||paper).getBoundingClientRect()),objB:pg(([...document.querySelectorAll('#objs *')].find(e=>e.textContent.trim()==='OBJB')||paper).getBoundingClientRect())};")
    return [
        step("다단 인쇄(부분 복제) ⓪ 블록 많은 2단 문서 - 3쪽 이상 · 블록 48 · 각주 상자 2쪽에 · 글 상자 2개(화면 쪽별 표지는 서버 Chrome PDF 와 비교용)",
             H + "const tick=(ms)=>new Promise(r=>setTimeout(r,ms||200));await tick(300);const c=window.__pm;"
                 "return c&&c.p0>=3&&c.n0===48&&c.fn.filter(x=>x>0).length===2&&c.objs.reduce((a,b)=>a+b,0)===2&&c.objA===0&&c.objB>=1?'PRMSCREEN='+JSON.stringify({pages:c.p0,per:c.kp}):'BAD '+JSON.stringify(c&&{p0:c.p0,n0:c.n0,fn:c.fn,objs:c.objs,objA:c.objA,objB:c.objB}).slice(0,180);",
             pre=PRE, dump=True),
        step("다단 인쇄(부분 복제) ① 인쇄 진입 - 쪽 사본마다 #ed 자식 수가 원본보다 적음 · 첫 쪽 빼고 pg-printskip 하나 · 남긴 블록의 자리(top − 사본 종이 top)가 원본과 1px 안 · 모든 블록이 어느 쪽 사본엔가 있음",
             H + "const tick=(ms)=>new Promise(r=>setTimeout(r,ms||200));const c=window.__pm;window.dispatchEvent(new Event('beforeprint'));await tick(500);const pgs=[...document.querySelectorAll('#printPages .pg-printpage')];const bad=[],seen=new Set(),ns=[];"
                 "pgs.forEach((pg,k)=>{const ed=pg.querySelector('#ed'),pc=pg.querySelector('.pg-paperclone');if(!ed||!pc){bad.push('쪽'+(k+1)+' 사본 없음');return;}const kids=[...ed.children],sk=kids.filter(e=>e.classList.contains('pg-printskip')).length;ns.push(kids.length);"
                 "if(kids.length>=c.n0)bad.push('쪽'+(k+1)+' 자식 '+kids.length);if(sk!==(k?1:0)&&!(k===0&&sk===0))bad.push('쪽'+(k+1)+' skip '+sk);if(k>0&&sk!==1)bad.push('쪽'+(k+1)+' skip≠1');"
                 "const t0=pc.getBoundingClientRect().top;for(const e of kids){const id=e.dataset.id;if(!id)continue;seen.add(id);const d=e.getBoundingClientRect().top-t0-c.tops[id];if(!(Math.abs(d)<=1))bad.push(id+'@쪽'+(k+1)+' '+Math.round(d*10)/10);}});"
                 "const miss=Object.keys(c.tops).filter(id=>!seen.has(id));if(miss.length)bad.push('빠진 블록 '+miss.slice(0,4));window.__pmN=ns;"
                 "return pgs.length===c.p0&&!bad.length || JSON.stringify({pages:pgs.length,p0:c.p0,ns,bad:bad.slice(0,5)}).slice(0,199);",
             cdp=[{"method": "Emulation.setEmulatedMedia", "params": {"media": "print"}, "wait": 150}], wait=100),
        step("다단 인쇄(부분 복제) ② 쪽 아래 각주 상자·글 상자는 그 쪽 사본에만(쪽별 개수 = 화면 · OBJA 는 1쪽 사본 · OBJB 는 그 쪽 사본에만)",
             H + "const c=window.__pm,pgs=[...document.querySelectorAll('#printPages .pg-printpage')];const abs=(root,q)=>[...root.querySelectorAll(q)].filter(e=>getComputedStyle(e).position==='absolute').length;"
                 "const fn=pgs.map(pg=>pg.querySelectorAll('.pg-fnotes').length),wrong=pgs.map((pg,k)=>[...pg.querySelectorAll('.pg-fnotes')].filter(b=>+b.dataset.page!==k+1).length),objs=pgs.map(pg=>abs(pg,'#objs > *'));"
                 "const has=(pg,t)=>[...pg.querySelectorAll('#objs *')].some(e=>e.textContent.trim()===t);const a=pgs.map(pg=>has(pg,'OBJA')?1:0),b=pgs.map(pg=>has(pg,'OBJB')?1:0);"
                 "const one=(v,k)=>v.every((x,i)=>x===(i===k?1:0));"
                 "return JSON.stringify(fn)===JSON.stringify(c.fn)&&wrong.every(x=>x===0)&&JSON.stringify(objs)===JSON.stringify(c.objs)&&one(a,c.objA)&&one(b,c.objB) || JSON.stringify({fn,want:c.fn,wrong,objs,wantO:c.objs,a,b}).slice(0,199);"),
        step("다단 인쇄(부분 복제) ③ 인쇄 끝(매체 복귀 뒤 afterprint) → 사본 없음 · 화면 그대로(쪽 수 · 블록 수 · 블록 자리)",
             H + "const tick=(ms)=>new Promise(r=>setTimeout(r,ms||200));const c=window.__pm;window.dispatchEvent(new Event('afterprint'));await tick(1000);const paper=document.querySelector('#paper'),pt=paper.getBoundingClientRect().top,ed=document.querySelector('#ed');"
                 "const moved=[...ed.children].filter(e=>e.dataset.id&&Math.abs(e.getBoundingClientRect().top-pt-c.tops[e.dataset.id])>1).map(e=>e.dataset.id);"
                 "return !document.querySelector('#printPages')&&!document.querySelector('.pg-printskip')&&!document.body.classList.contains('print-sheets')&&S.pages===c.p0&&ed.children.length===c.n0&&!moved.length || JSON.stringify({host:!!document.querySelector('#printPages'),pages:S.pages,n:ed.children.length,moved:moved.slice(0,5)}).slice(0,199);",
             cdp=[{"method": "Emulation.setEmulatedMedia", "params": {"media": ""}, "wait": 300}], wait=100),
    ]


def _ctb_rows(n):
    return [{"id": f"tr{r:02d}", "cells": [{"id": f"tc{r:02d}{c}", "blocks": [{"id": f"tp{r:02d}{c}", "type": "p", "runs": [{"t": f"R{r:02d}{c}"}]}]} for c in "ab"]} for r in range(1, n + 1)]


def _ctb_doc(did):
    return {"id": did, "title": "다단 표 행 나눔", "kind": "page", "slides": [], "blocks": [
        {"id": "a0", "type": "p", "runs": [{"t": "앞 문단 TBA"}]},
        {"id": "tb", "type": "table", "cols": [50, 50], "rows": _ctb_rows(60)},
        {"id": "a9", "type": "p", "runs": [{"t": "뒤 문단 TBZ"}]}]}


CTB = ("const tb=()=>el('tb');const rws=()=>[...tb().rows].filter(r=>!r.classList.contains('pg-gaprow')&&!r.classList.contains('pg-headrep'));const crw=()=>rws().filter(r=>r.classList.contains('pg-colrow'));"
       "const rr=(r)=>{const q=r.getBoundingClientRect();return {l:Math.round(q.left),t:q.top,b:q.bottom,p:pageAt(q.top,q.bottom)};};"
       "const groups=()=>{const g={};rws().forEach((r,i)=>{const q=rr(r);(g[q.p+':'+Math.round(q.l/20)]=g[q.p+':'+Math.round(q.l/20)]||[]).push({i,...q});});return g;};"
       "const order=()=>{const bad=[];for(const [k,a] of Object.entries(groups()))for(let j=1;j<a.length;j++){if(a[j].i!==a[j-1].i+1)bad.push(k+' 순서 '+a[j-1].i+'→'+a[j].i);else if(a[j].t<a[j-1].b-1)bad.push(k+' 겹침 '+a[j-1].i+'/'+a[j].i);}return bad;};"
       "const redo=async(f)=>{const t=JSON.parse(JSON.stringify(S.deck.blocks.find(b=>b.id==='tb')));f(t);S.deck.blocks=S.deck.blocks.map(b=>b.id==='tb'?t:b);E.ed.refresh();S.dirty=true;document.dispatchEvent(new Event('selectionchange'));E.flow.rerun();await settle();};const blk=(id)=>S.deck.blocks.find(b=>b.id===id);"
       "const TD=(o)=>JSON.stringify(Object.assign({rows:rws().length,cr:crw().length,groups:Object.entries(groups()).map(([k,a])=>k+'='+a.length),bad:audit().slice(0,3)},o||{})).slice(0,500);")


def coltable_steps():
    """다단 구역의 표를 단 경계에서 행 단위로 나눈다(217e600 colrow) - 2단 문서 · 60행 표"""
    J = H + FL + CTB
    return [
        step("다단 표 ① 60행 표가 단 경계에서 행 단위로 나뉨 - 옮겨 그린 행(tr.pg-colrow)이 있고 · 모든 행이 어느 쪽 본문 안(걸친 행 없음) · 표는 .pg-coltable",
             J + "await settle();const n=rws().length,c=crw().length,out=rws().filter(r=>rr(r).p<0).length;"
                 "return S.deck.page.columns.count===2&&n===60&&c>=1&&out===0&&audit().length===0&&tb().classList.contains('pg-coltable')&&document.querySelectorAll('#ed tr.pg-colfirst').length>=1 || TD({out,first:document.querySelectorAll('#ed tr.pg-colfirst').length});"),
        step("다단 표 ② 같은 단 안에서 행들이 차례대로 위 → 아래로 이어지고 서로 겹치지 않음 · 단마다 왼쪽 자리가 다름(2곳 이상)",
             J + "await settle();const bad=order(),ks=Object.keys(groups()),ls=new Set(rws().map(r=>Math.round(rr(r).l/20)));return !bad.length&&ks.length>=2&&ls.size>=2 || TD({ord:bad.slice(0,4),ls:[...ls]});"),
        step("다단 표 ③ 표 뒤 문단이 마지막 조각 아래(같은 단이면 마지막 행 아래 · 어느 행과도 겹치지 않음) · 표 앞 문단은 첫 행 위",
             J + "await settle();const a9=el('a9').getBoundingClientRect(),a0=el('a0').getBoundingClientRect(),rs=rws().map(r=>r.getBoundingClientRect()),last=rs[rs.length-1];"
                 "const hit=rs.filter(q=>a9.left<q.right-1&&q.left<a9.right-1&&a9.top<q.bottom-1&&q.top<a9.bottom-1).length;const same=Math.abs(a9.left-last.left)<30&&pageAt(a9.top,a9.bottom)===pageAt(last.top,last.bottom);"
                 "return hit===0&&(!same||a9.top>=last.bottom-1)&&a0.bottom<=rs[0].top+1&&pageAt(a9.top,a9.bottom)>=0 || TD({hit,same,a9:[Math.round(a9.left),Math.round(a9.top)],last:[Math.round(last.left),Math.round(last.bottom)]});"),
        step("다단 표 ⑥ 옮겨 그린 행의 칸에 글 치기 → 모델·화면에 들어감 · 저장 → 서버 문서 그대로 · 배치를 기억(새로 고침 비교용)",
             J + "await settle();await idle();const f=await srv('pgctb');const t=f.blocks.find(b=>b.id==='tb');const k=window.__ctb.k,ct=tx(t.rows[k].cells[0].blocks[0]),mt=tx(blk('tb').rows[k].cells[0].blocks[0]);"
                 "const sp=rws().map(r=>{const q=rr(r);return [q.l,Math.round(q.t),q.p];});try{localStorage.setItem('nxCtb',JSON.stringify({sp,cr:crw().length,pages:S.pages}));}catch(e){}"
                 "return ct.includes('칸글')&&mt===ct&&t.rows.length===60&&crw().length>=1&&audit().length===0&&!order().length || TD({k,ct,mt,srvRows:t.rows.length});",
             pre="const rw=[...document.querySelector('#ed [data-id=\"tb\"]').rows];const k=rw.findIndex(r=>r.classList.contains('pg-colrow'))+2;window.__ctb={k};const c=rw[k].querySelector('.pg-cell');c.focus();"
                 "const rg=document.createRange();rg.selectNodeContents(c);rg.collapse(false);const sl=getSelection();sl.removeAllRanges();sl.addRange(rg);", cdp=INS("칸글"), wait=150),
    ]


def coltable_reload_steps():
    J = H + FL + CTB
    return [
        step("다단 표 ⑥ 다시 열어 같은 배치(행마다 왼쪽·위 ±1px · 쪽 · 옮겨 그린 행 수 · 쪽 수)",
             J + "await settle();let m={};try{m=JSON.parse(localStorage.getItem('nxCtb')||'{}');localStorage.removeItem('nxCtb');}catch(e){}const sp=rws().map(r=>{const q=rr(r);return [q.l,Math.round(q.t),q.p];});"
                 "const bad=(m.sp||[]).map((a,i)=>!sp[i]||Math.abs(sp[i][0]-a[0])>1||Math.abs(sp[i][1]-a[1])>1||sp[i][2]!==a[2]?i:-1).filter(i=>i>=0);"
                 "return (m.sp||[]).length===60&&sp.length===60&&!bad.length&&crw().length===m.cr&&S.pages===m.pages&&audit().length===0 || TD({had:(m.sp||[]).length,badRows:bad.slice(0,5),cr0:m.cr,p0:m.pages,pages:S.pages});"),
        step("다단 표 ⑤ 세로로 합친 칸(rowspan 2)이 단 끝에 걸리면 그 묶음째 다음 단으로 - 두 행이 같은 단에 있고 순서·겹침 없음",
             J + "await settle();const first=rws().findIndex(r=>r.classList.contains('pg-colfirst'));if(first<2)return 'no colfirst '+TD({first});"
                 "await redo((t)=>{t.rows[first-1].cells[0].rowspan=2;t.rows[first].cells=[t.rows[first].cells[1]];});"
                 "const a=rr(rws()[first-1]),b=rr(rws()[first]);const sameCol=a.p===b.p&&Math.abs(a.l-b.l)<30,nf=rws().findIndex(r=>r.classList.contains('pg-colfirst'));"
                 "const td0=rws()[first-1].cells[0];return td0.rowSpan===2&&sameCol&&b.t>=a.t&&nf<=first-1&&audit().length===0&&!order().length || TD({first,nf,a,b,span:td0.rowSpan,ord:order().slice(0,3)});"),
        step("다단 표 ④ 행을 지워 한 단에 다 들어가면 옮겨 그린 행이 없다(pg-colrow 0 · pg-colfirst 0) · 뒤 문단은 표 아래",
             J + "await redo((t)=>{t.rows=t.rows.slice(0,5).map(r=>({...r,cells:r.cells.map(c=>{const d={...c};delete d.rowspan;return d;})}));t.rows.forEach((r,i)=>{if(r.cells.length<2)r.cells=[{id:'zc'+i,blocks:[{id:'zp'+i,type:'p',runs:[{t:'z'}]}]},...r.cells];});});"
                 "E.save();await idle();const rs=rws().map(r=>r.getBoundingClientRect()),a9=el('a9').getBoundingClientRect();"
                 "return rws().length===5&&crw().length===0&&document.querySelectorAll('#ed tr.pg-colfirst').length===0&&a9.top>=rs[4].bottom-1&&audit().length===0 || TD({a9:Math.round(a9.top),last:Math.round(rs[rs.length-1].bottom)});"),
    ]


def coltable_scan_steps():
    return [step("다단 표 ⑦ 화면 쪽별 표지(서버 Chrome PDF 와 비교용 - 손대지 않은 같은 문서 pgctb2)",
                 H + "const tick=(ms)=>new Promise(r=>setTimeout(r,ms||200));await tick(1500);const shs=[...document.querySelectorAll('.pg-sheet')].map(x=>x.getBoundingClientRect());const per=shs.map(()=>new Set()),rg=document.createRange(),tw=document.createTreeWalker(document.querySelector('#ed'),4);let n;"
                     "while((n=tw.nextNode())){const re=/R\\d{2}a|TBA|TBZ/g;let m;while((m=re.exec(n.data))){rg.setStart(n,m.index);rg.setEnd(n,m.index+m[0].length);const r=rg.getClientRects()[0];if(!r)continue;const k=shs.findIndex(x=>r.top>=x.top-1&&r.bottom<=x.bottom+1);if(k>=0)per[k].add(m[0]);}}"
                     "const c=document.querySelectorAll('#ed tr.pg-colrow').length;return c>=1?'CTBSCREEN='+JSON.stringify({pages:S.pages,cr:c,per:per.map(x=>[...x].sort())}):'BAD colrow '+c;", dump=True)]


def _bal_doc(did):
    return {"id": did, "title": "구역 끝 단 균형", "kind": "page", "slides": [], "blocks": [
        {"id": "t0", "type": "p", "runs": [{"t": "제목 BTT"}]},
        {"id": "b1", "type": "break", "kind": "section", "columns": {"count": 2, "gap": 8}},
        *[{"id": f"p{k:02d}", "type": "p", "runs": [{"t": f"B{k:02d} 균형 시험 문단입니다 가나다라 마바사 아자차카 타파하"}]} for k in range(1, 13)],
        {"id": "b2", "type": "break", "kind": "section", "columns": {"count": 1, "gap": 8}},
        {"id": "z9", "type": "p", "runs": [{"t": "뒤 구역 문단 BZZ"}]}]}


BAL = ("const blk=(id)=>S.deck.blocks.find(b=>b.id===id);const pid=()=>S.deck.blocks.filter(b=>b.type==='p'&&/^p\\d/.test(b.id)).map(b=>b.id);"
       "const trs=(id)=>{const w=document.createTreeWalker(el(id),4),rg=document.createRange(),a=[];let n;while((n=w.nextNode())){rg.selectNodeContents(n);for(const c of rg.getClientRects())if(c.width>0&&c.height>0)a.push(c);}return a;};"
       "const ends=()=>{const g={},er=document.querySelector('#ed').getBoundingClientRect(),mid=er.left+er.width/2;for(const id of pid())for(const c of trs(id)){const k=pageAt(c.top,c.bottom)+':'+((c.left+c.right)/2<mid?0:1);const o=g[k]=g[k]||{t:1e9,b:-1e9,ids:new Set()};o.t=Math.min(o.t,c.top);o.b=Math.max(o.b,c.bottom);o.ids.add(id);}"
       "return Object.keys(g).sort().map(k=>({k,t:Math.round(g[k].t),b:Math.round(g[k].b),n:g[k].ids.size}));};"
       "const mk=(k)=>({id:'p'+String(k).padStart(2,'0'),type:'p',runs:[{t:'B'+String(k).padStart(2,'0')+' 균형 시험 문단입니다 가나다라 마바사 아자차카 타파하'}]});"
       "const setB=async(bs)=>{S.deck.blocks=bs;E.ed.refresh();S.dirty=true;document.dispatchEvent(new Event('selectionchange'));E.flow.rerun();await settle();};"
       "const ph=()=>el('p01').getBoundingClientRect().height;const BD=(o)=>JSON.stringify(Object.assign({ends:ends(),ph:Math.round(ph()),pages:S.pages,bad:audit().slice(0,3)},o||{})).slice(0,600);")


def balance_steps():
    """구역 끝 단 균형(0bc87c3) - 다단 구역이 구역 나누기로 끝나면 그 구역의 마지막 쪽에서 단 높이를 고르게(Word 의 이어지는 구역 나누기와 같다)"""
    J = H + FL + BAL
    return [
        step("단 균형 ① 2단 구역(문단 12개)이 구역 나누기로 끝남 → 두 단에 나뉘어 놓이고 두 단의 글 아래 끝 차이가 한 문단 높이 안 · 걸친 줄 없음",
             J + "await settle();const e=ends();if(e.length!==2)return 'cols '+BD();const d=Math.abs(e[0].b-e[1].b);"
                 "return S.pages===1&&e[0].n>=4&&e[1].n>=4&&e[0].n+e[1].n===12&&d<=ph()*1.5+2&&Math.abs(e[0].t-e[1].t)<=2&&audit().length===0 || BD({d});"),
        step("단 균형 ② 뒤 구역(1단) 문단은 두 단 중 낮은 쪽 끝보다 아래에서 시작 · 본문 너비 · 어느 문단과도 겹치지 않음",
             J + "await settle();const e=ends(),low=Math.max(...e.map(x=>x.b)),z=el('z9').getBoundingClientRect(),t0=el('t0').getBoundingClientRect();"
                 "const hit=pid().filter(id=>{const q=el(id).getBoundingClientRect();return z.left<q.right-1&&q.left<z.right-1&&z.top<q.bottom-1&&q.top<z.bottom-1;}).length;"
                 "return z.top>=low-1&&z.top-low<ph()*3&&hit===0&&Math.abs(z.width-t0.width)<=1&&z.width>el('p01').getBoundingClientRect().width*1.8 || BD({z:[Math.round(z.left),Math.round(z.top),Math.round(z.width)],low,hit});"),
        step("단 균형 ② 다단 구역을 끝내는 구역 나누기 표시 줄은 본문 너비(±2px) · 본문 왼쪽 · 두 단의 글 아래 끝보다 아래(오른쪽 단 너비로만 그려지던 것)",
             J + "await settle();const e=ends(),low=Math.max(...e.map(x=>x.b)),b=el('b2'),t0=el('t0').getBoundingClientRect();if(!b)return 'no b2 element';const r=b.getBoundingClientRect();"
                 "return Math.abs(r.width-t0.width)<=2&&Math.abs(r.left-t0.left)<=2&&r.top>=low-1&&b.classList.contains('pg-break') || BD({b2:[Math.round(r.left),Math.round(r.top),Math.round(r.width)],t0:[Math.round(t0.left),Math.round(t0.width)],low,cls:b.className});"),
        step("단 균형 ③ 마지막 구역 나누기를 지우면(구역이 문서 끝에서 끝남) 균형을 잡지 않는다 - 왼쪽 단부터 채움(문단 12개가 모두 왼쪽 단)",
             J + "await setB(S.deck.blocks.filter(b=>b.id!=='b2'));const e=ends();return e.length===1&&e[0].n===12&&audit().length===0 || (e.length===2&&e[0].b>e[1].b+ph()*1.5+2) || BD();"),
        step("단 균형 ④ 긴 문단 하나만 있는 2단 구역(구역 나누기로 끝남) → 단 경계에서 나뉘어(pg-colpart) 두 단에 반씩(아래 끝 차이 두 줄 안)",
             J + "const long={id:'p01',type:'p',runs:[{t:'B01 '+'균형 시험 긴 문단입니다 가나다라 마바사 아자차카 타파하 '.repeat(24)}]};"
                 "await setB([blk('t0'),blk('b1'),long,{id:'b2',type:'break',kind:'section',columns:{count:1,gap:8}},blk('z9')]);const e=ends(),np=document.querySelectorAll('#ed [data-id=p01] .pg-colpart').length;"
                 "const lh=parseFloat(getComputedStyle(el('p01')).lineHeight)||24;if(e.length!==2)return 'cols '+BD({np});const d=Math.abs(e[0].b-e[1].b),z=el('z9').getBoundingClientRect();"
                 "return np>=1&&S.pages===1&&d<=lh*2+2&&z.top>=Math.max(e[0].b,e[1].b)-1&&el('p01').textContent===long.runs[0].t&&audit().length===0 || BD({np,d,lh});"),
        step("단 균형 ⑤ 두 쪽에 걸친 2단 구역(문단 80개) → 앞 쪽은 두 단 모두 꽉 채우고(쪽 본문 아래 끝 가까이) 마지막 쪽만 고르게 · 뒤 구역은 그 아래",
             J + "await setB([blk('t0'),blk('b1'),...Array.from({length:80},(_,i)=>mk(i+1)),{id:'b2',type:'break',kind:'section',columns:{count:1,gap:8}},blk('z9')]);"
                 "const e=ends(),bd=bodies(),lastP=Math.max(...e.map(x=>+x.k.split(':')[0])),first=e.filter(x=>+x.k.split(':')[0]<lastP),last=e.filter(x=>+x.k.split(':')[0]===lastP),h=ph();"
                 "const full=first.length>=2&&first.every(x=>bd[+x.k.split(':')[0]][1]-x.b<h*1.5+2),bal=last.length===2&&Math.abs(last[0].b-last[1].b)<=h*1.5+2,z=el('z9').getBoundingClientRect();"
                 "const tot=e.reduce((a,x)=>a+x.n,0);E.save();await idle();"
                 "return S.pages>=2&&lastP>=1&&full&&bal&&tot>=80&&z.top>=Math.max(...last.map(x=>x.b))-1&&pageAt(z.top,z.bottom)===lastP&&audit().length===0 || BD({lastP,full,bal,tot,z:Math.round(z.top),bd:bd.map(x=>x.map(Math.round))});"),
        step("단 균형 ⑧ 2단 → 3단(다단에서 다단으로) - 2단 구역의 두 단이 고르게 끝나고 · 구역 나누기 줄은 본문 너비 · 3단 구역이 그 아래에서 시작(3단 너비 · 겹침 없음)",
             J + "const qk=(k)=>({id:'q'+String(k).padStart(2,'0'),type:'p',runs:[{t:'C'+String(k).padStart(2,'0')+' 삼단 구역 문단입니다 가나다라 마바사'}]});"
                 "await setB([blk('t0'),blk('b1'),...Array.from({length:12},(_,i)=>mk(i+1)),{id:'b2',type:'break',kind:'section',columns:{count:3,gap:8}},...Array.from({length:6},(_,i)=>qk(i+1))]);"
                 "const e=ends();if(e.length!==2)return 'cols '+BD();const low=Math.max(...e.map(x=>x.b)),d=Math.abs(e[0].b-e[1].b),br=el('b2').getBoundingClientRect(),t0=el('t0').getBoundingClientRect(),pw=el('p01').getBoundingClientRect().width;"
                 "const qs=Array.from({length:6},(_,i)=>el('q'+String(i+1).padStart(2,'0')).getBoundingClientRect()),ps=pid().map(id=>el(id).getBoundingClientRect());"
                 "const hit=qs.filter(q=>ps.some(p=>q.left<p.right-1&&p.left<q.right-1&&q.top<p.bottom-1&&p.top<q.bottom-1)).length;E.save();await idle();"
                 "return d<=ph()*1.5+2&&Math.abs(br.width-t0.width)<=2&&br.top>=low-1&&qs.every(q=>q.top>=low-1&&q.width<pw*0.8&&q.width>pw*0.5)&&hit===0&&audit().length===0 || BD({d,low,br:[Math.round(br.top),Math.round(br.width)],q:qs.slice(0,3).map(q=>[Math.round(q.left),Math.round(q.top),Math.round(q.width)]),pw:Math.round(pw),hit});"),
    ]


def balance_scan_steps():
    return [step("단 균형 ⑥ 화면 쪽별 표지(서버 Chrome PDF 와 비교용 - 손대지 않은 같은 문서 pgbal2)",
                 H + "const tick=(ms)=>new Promise(r=>setTimeout(r,ms||200));await tick(1500);const shs=[...document.querySelectorAll('.pg-sheet')].map(x=>x.getBoundingClientRect());const per=shs.map(()=>new Set()),rg=document.createRange(),tw=document.createTreeWalker(document.querySelector('#ed'),4);let n;"
                     "while((n=tw.nextNode())){const re=/B\\d{2}|BTT|BZZ/g;let m;while((m=re.exec(n.data))){rg.setStart(n,m.index);rg.setEnd(n,m.index+3);const r=rg.getClientRects()[0];if(!r)continue;const k=shs.findIndex(x=>r.top>=x.top-1&&r.bottom<=x.bottom+1);if(k>=0)per[k].add(m[0]);}}"
                     "return 'BALSCREEN='+JSON.stringify({pages:S.pages,per:per.map(x=>[...x].sort())});", dump=True)]


def _cth_doc(did):
    d = _ctb_doc(did)
    d["title"] = "다단 표 머리글 되풀이"
    d["blocks"][1]["rows"].insert(0, {"id": "trh", "head": True, "cells": [{"id": f"thc{c}", "blocks": [{"id": f"thp{c}", "type": "p", "runs": [{"t": f"HDX{c}"}]}]} for c in "ab"]})
    return d


CTH = ("const all=()=>[...tb().rows].filter(r=>!r.classList.contains('pg-gaprow'));const reps=()=>all().filter(r=>r.classList.contains('pg-headrep'));"
       "const frag=()=>{const g={};for(const r of all()){const q=r.getBoundingClientRect();if(!q.height)continue;const k=pageAt(q.top,q.bottom)+':'+Math.round(q.left/20);(g[k]=g[k]||[]).push({r,t:q.top,b:q.bottom});}"
       "return Object.keys(g).sort().map(k=>({k,rows:g[k].sort((a,b)=>a.t-b.t)}));};"
       "const HD=(o)=>JSON.stringify(Object.assign({all:all().length,reps:reps().length,frag:frag().map(f=>f.k+'='+f.rows.length+(f.rows[0].r.classList.contains('head')?'h':'')),bad:audit().slice(0,3)},o||{})).slice(0,600);")


def colhead_steps():
    """다단 구역의 표가 다음 단·다음 쪽으로 이어질 때 머리글 행을 조각마다 되풀이(77c644d)"""
    J = H + FL + CTB + CTH
    return [
        step("다단 표 머리글 ① 조각마다 첫 행이 머리글(원본 또는 사본 tr.pg-headrep) · 사본 수 = 조각 수 − 1 · 사본에 data-id·편집 속성 없음 · 조각 안에서 겹침 없음 · 걸친 행 없음",
             J + "await settle();const f=frag(),rp=reps();const firstHead=f.every(x=>x.rows[0].r.classList.contains('head'));const lap=f.some(x=>x.rows.some((a,i)=>i>0&&a.t<x.rows[i-1].b-1));"
                 "const clean=rp.every(r=>!r.hasAttribute('data-id')&&!r.isContentEditable&&[...r.querySelectorAll('*')].every(x=>!x.isContentEditable&&!x.hasAttribute('data-id')));"
                 "const orig=f[0].rows[0].r;return f.length>=3&&firstHead&&rp.length===f.length-1&&clean&&!lap&&!orig.classList.contains('pg-headrep')&&orig.dataset.id==='trh'&&rws().length===61&&audit().length===0&&!order().length || HD({firstHead,clean,lap,ord:order().slice(0,3)});"),
        step("다단 표 머리글 ②가 머리글 칸에 줄을 늘리는 편집(행 높이가 커짐) → 사본도 같은 글·같은 높이 · 조각마다 첫 행이 머리글 · 사본 수 = 조각 수 − 1 · 겹침·걸친 행 없음",
             J + "await settle();const f=frag(),rp=reps(),o=tb().rows[0],oh=o.getBoundingClientRect().height,dh=rws()[1].getBoundingClientRect().height,want=o.cells[0].textContent;"
                 "const lap=f.some(x=>x.rows.some((a,i)=>i>0&&a.t<x.rows[i-1].b-1));const hs=rp.map(r=>Math.round(r.getBoundingClientRect().height));"
                 "return want.includes('길게늘린머리글')&&oh>dh*1.5&&rp.length===f.length-1&&rp.length>=2&&rp.every(r=>r.cells[0].textContent===want)&&hs.every(h=>Math.abs(h-oh)<=1)&&f.every(x=>x.rows[0].r.classList.contains('head'))&&!lap&&audit().length===0&&!order().length"
                 " || HD({want:want.slice(0,30),oh:Math.round(oh),dh:Math.round(dh),hs,rep0:rp.map(r=>r.cells[0].textContent.slice(0,30)),lap});",
             pre="await new Promise(r=>setTimeout(r,800));const c=document.querySelector('#ed [data-id=\"tb\"]').rows[0].querySelector('.pg-cell');c.focus();const rg=document.createRange();rg.selectNodeContents(c);rg.collapse(false);const sl=getSelection();sl.removeAllRanges();sl.addRange(rg);", cdp=INS(" 길게늘린머리글 가나다라마바사 아자차카타파하 가나다라마바사 아자차카타파하"), wait=150),
        step("다단 표 머리글 ② 원본 머리글 칸의 글을 고치면 사본도 따라 바뀜 · ③ 사본 칸을 눌러도 편집되지 않음(초점이 사본 안으로 안 감 · 글 그대로) · 저장한 서버 문서에 사본 없음(행 61 그대로)",
             J + "await settle();const rp=reps(),want=tb().rows[0].cells[0].textContent;const follow=rp.length>=2&&rp.every(r=>r.cells[0].textContent===want)&&want.includes('머글');const rep0=rp.map(r=>r.cells[0].textContent);let follow2=null,rep2=null;if(!follow){E.flow.rerun();await settle();rep2=reps().map(r=>r.cells[0].textContent);follow2=rep2.length>=2&&rep2.every(x=>x===want);}"
                 "const c=rp[0].cells[0],t0=rp[0].textContent;c.dispatchEvent(new MouseEvent('mousedown',{bubbles:true,cancelable:true,button:0}));c.dispatchEvent(new MouseEvent('mouseup',{bubbles:true,button:0}));c.click();try{c.focus();}catch(e){}await tick(200);"
                 "const inRep=!!(document.activeElement&&document.activeElement.closest&&document.activeElement.closest('.pg-headrep'));const same=reps()[0]&&reps()[0].textContent===t0;"
                 "await idle();const raw=await (await fetch('/api/deck/pgcth',{cache:'no-store'})).text();const f=JSON.parse(raw),t=f.blocks.find(b=>b.id==='tb');"
                 "const sp=all().map(r=>{const q=r.getBoundingClientRect();return [Math.round(q.left),Math.round(q.top),r.classList.contains('pg-headrep')?1:0];});try{localStorage.setItem('nxCth',JSON.stringify({sp,pages:S.pages}));}catch(e){}"
                 "return follow&&!inRep&&same&&t.rows.length===61&&t.rows.filter(r=>r.head).length===1&&tx(t.rows[0].cells[0].blocks[0]).includes('머글')&&!/headrep|colrow|_colhead/.test(raw) || HD({follow,want,rep0,follow2,rep2,inRep,same,srvRows:t.rows.length,heads:t.rows.filter(r=>r.head).length});",
             pre="await new Promise(r=>setTimeout(r,800));const c=document.querySelector('#ed [data-id=\"tb\"]').rows[0].querySelector('.pg-cell');c.focus();const rg=document.createRange();rg.selectNodeContents(c);rg.collapse(false);const sl=getSelection();sl.removeAllRanges();sl.addRange(rg);",
             cdp=INS("머글"), wait=150),
    ]


def colhead_reload_steps():
    J = H + FL + CTB + CTH
    return [
        step("다단 표 머리글 ⑤ 다시 열어 같은 배치(사본 포함 행마다 왼쪽·위 ±1px · 사본 자리 같음 · 쪽 수)",
             J + "await settle();let m={};try{m=JSON.parse(localStorage.getItem('nxCth')||'{}');localStorage.removeItem('nxCth');}catch(e){}const sp=all().map(r=>{const q=r.getBoundingClientRect();return [Math.round(q.left),Math.round(q.top),r.classList.contains('pg-headrep')?1:0];});"
                 "const a=m.sp||[];const bad=a.map((x,i)=>!sp[i]||Math.abs(sp[i][0]-x[0])>1||Math.abs(sp[i][1]-x[1])>1||sp[i][2]!==x[2]?i:-1).filter(i=>i>=0);"
                 "return a.length>=63&&sp.length===a.length&&!bad.length&&S.pages===m.pages&&audit().length===0 || HD({had:a.length,now:sp.length,badRows:bad.slice(0,5),p0:m.pages,pages:S.pages});"),
        step("다단 표 머리글 ④ 행을 줄여 한 단에 다 들어가면 사본이 없다(pg-headrep 0 · pg-colrow 0 · 머리글은 원본 하나)",
             J + "await redo((t)=>{t.rows=t.rows.slice(0,6);});E.save();await idle();return all().length===6&&reps().length===0&&crw().length===0&&tb().rows[0].classList.contains('head')&&audit().length===0 || HD();"),
    ]


def colhead_scan_steps():
    return [step("다단 표 머리글 ⑥ 화면 쪽별 머리글 글(HDXa) 개수·행 표지(서버 Chrome PDF 와 비교용 - 손대지 않은 같은 문서 pgcth2)",
                 H + "const tick=(ms)=>new Promise(r=>setTimeout(r,ms||200));await tick(1500);const shs=[...document.querySelectorAll('.pg-sheet')].map(x=>x.getBoundingClientRect());const hd=shs.map(()=>0),per=shs.map(()=>new Set()),rg=document.createRange(),tw=document.createTreeWalker(document.querySelector('#ed'),4);let n;"
                     "while((n=tw.nextNode())){const re=/R\\d{2}a|HDXa/g;let m;while((m=re.exec(n.data))){rg.setStart(n,m.index);rg.setEnd(n,m.index+m[0].length);const r=rg.getClientRects()[0];if(!r)continue;const k=shs.findIndex(x=>r.top>=x.top-1&&r.bottom<=x.bottom+1);if(k<0)continue;if(m[0]==='HDXa')hd[k]++;else per[k].add(m[0]);}}"
                     "const reps=document.querySelectorAll('#ed tr.pg-headrep').length;return reps>=2?'CTHSCREEN='+JSON.stringify({pages:S.pages,reps,hd,per:per.map(x=>[...x].sort())}):'BAD reps '+reps;", dump=True),
            step("다단 배율 - 150% 로 키웠다가 100% 로 되돌리면 처음과 같은 배치(표 행·머리글 사본·문단마다 왼쪽·위 ±1px · 쪽 수 · 사본 수 · 옮겨 그린 행 수) · 150% 에서도 걸친 줄·행 없음",
                 H + FL + "await settle();const snap=()=>{const pt=document.querySelector('#paper').getBoundingClientRect();const a=[];for(const e of document.querySelector('#ed').children){if(e.tagName==='TABLE'){for(const r of e.rows){if(r.classList.contains('pg-gaprow'))continue;const q=r.getBoundingClientRect();a.push([Math.round(q.left-pt.left),Math.round(q.top-pt.top),r.classList.contains('pg-headrep')?1:0]);}}"
                          "else{const q=e.getBoundingClientRect();a.push([Math.round(q.left-pt.left),Math.round(q.top-pt.top),2]);}}return {a,pages:S.pages,reps:document.querySelectorAll('#ed tr.pg-headrep').length,cr:document.querySelectorAll('#ed tr.pg-colrow').length};};"
                          "chg('#selZoom','1');await settle();const s0=snap();chg('#selZoom','1.5');await settle();const b15=audit().slice(0,3),p15=S.pages,z15=getComputedStyle(document.querySelector('#paper')).zoom;chg('#selZoom','1');await settle();const s1=snap();"
                          "try{localStorage.removeItem('nexaPageZoom');}catch(e){}"
                          "const bad=s0.a.map((x,i)=>!s1.a[i]||Math.abs(s1.a[i][0]-x[0])>1||Math.abs(s1.a[i][1]-x[1])>1||s1.a[i][2]!==x[2]?i:-1).filter(i=>i>=0);"
                          "return z15==='1.5'&&s0.a.length>=64&&s1.a.length===s0.a.length&&!bad.length&&s1.pages===s0.pages&&s1.reps===s0.reps&&s1.cr===s0.cr&&s0.reps>=2&&!b15.length&&p15===s0.pages&&audit().length===0"
                          " || JSON.stringify({z15,n0:s0.a.length,n1:s1.a.length,bad:bad.slice(0,5).map(i=>[i,s0.a[i],s1.a[i]]),p:[s0.pages,p15,s1.pages],reps:[s0.reps,s1.reps],cr:[s0.cr,s1.cr],b15}).slice(0,500);")]


def head1_steps():
    """1단 표가 쪽을 넘을 때의 머리글 사본(tr.pg-headrep)도 원본을 따라간다(ab122e7 - 전에는 행 높이가 그대로면 사본이 옛 글로 남았다)"""
    J = H + FL + CTB + CTH
    return [
        step("1단 표 머리글 ① 쪽을 넘는 머리글 표 - 다음 쪽 머리에 사본(tr.pg-headrep)이 있고 사본에 data-id·편집 속성 없음 · 원본 머리글 칸의 글을 고치면 사본도 따라 바뀜 · 저장한 서버 문서에 사본 없음",
             J + "await settle();const rp=reps(),want=tb().rows[0].cells[0].textContent;const clean=rp.every(r=>!r.hasAttribute('data-id')&&!r.isContentEditable&&[...r.querySelectorAll('*')].every(x=>!x.isContentEditable&&!x.hasAttribute('data-id')));"
                 "const pgs=new Set(rp.map(r=>{const q=r.getBoundingClientRect();return pageAt(q.top,q.bottom);}));await idle();const raw=await (await fetch('/api/deck/pgh1',{cache:'no-store'})).text();const t=JSON.parse(raw).blocks.find(b=>b.id==='tb');"
                 "return S.pages>=2&&!(S.deck.page.columns&&S.deck.page.columns.count>1)&&rp.length>=1&&rp.length===S.pages-1&&!pgs.has(0)&&clean&&want.includes('머글')&&rp.every(r=>r.cells[0].textContent===want)&&t.rows.length===61&&!/headrep/.test(raw)&&audit().length===0"
                 " || HD({pages:S.pages,want,rep0:rp.map(r=>r.cells[0].textContent),clean,pgs:[...pgs],srvRows:t.rows.length});",
             pre="await new Promise(r=>setTimeout(r,800));const c=document.querySelector('#ed [data-id=\"tb\"]').rows[0].querySelector('.pg-cell');c.focus();const rg=document.createRange();rg.selectNodeContents(c);rg.collapse(false);const sl=getSelection();sl.removeAllRanges();sl.addRange(rg);", cdp=INS("머글"), wait=150),
    ]


def _cln_doc(did):
    d = _bal_doc(did)
    d["title"] = "단 사이 구분선"
    d["blocks"][1]["columns"] = {"count": 2, "gap": 8, "line": True}
    return d


CLN = ("const lns=(root)=>[...(root||document.querySelector('#scroll > #paper')).querySelectorAll('#covers .pg-colline')].map(x=>x.getBoundingClientRect()).filter(r=>r.height>0).map(r=>({x:(r.left+r.right)/2,t:r.top,b:r.bottom,p:pageAt(r.top+1,r.top+2)}));"
       "const gapsX=(n)=>{const er=document.querySelector('#ed').getBoundingClientRect(),g=((S.deck.blocks.find(b=>b.id==='b1')||{}).columns||S.deck.page.columns||{}).gap??8,gp=g*er.width/S.box.cw,cw=(er.width-(n-1)*gp)/n;"
       "return Array.from({length:n-1},(_,i)=>er.left+(i+1)*cw+i*gp+gp/2);};"
       "const near=(a,b,t)=>Math.abs(a-b)<=t;const menuC=async(label)=>{document.querySelector('[data-act=cols]').click();await tick(120);const b=[...document.querySelectorAll('.menu button')].find(x=>x.textContent.includes(label));"
       "if(!b)return 'no menu '+label;if(b.disabled)return 'disabled';b.click();await settle();return 'ok';};"
       "const LD=(o)=>JSON.stringify(Object.assign({lines:lns().map(l=>[Math.round(l.x),Math.round(l.t),Math.round(l.b),l.p]),ends:ends(),pages:S.pages},o||{})).slice(0,600);")


def colline_steps():
    """단 사이 구분선(d18a296) - 구역의 columns.line: 1단 제목 → 2단(line) 문단 12개 → 1단 뒤 문단"""
    J = H + FL + BAL + CLN
    return [
        step("단 구분선 ① line 을 켠 2단 구역 → 선 1개(그 구역이 걸친 쪽 수 × (단 수 − 1)) · 왼쪽 자리 = 두 단 사이 가운데(±2px) · 위·아래가 그 구역의 글 범위 안(±3px) · 1단 구역(제목·뒤 문단)에는 닿지 않음",
             J + "await settle();const l=lns(),e=ends(),gx=gapsX(2),t0=el('t0').getBoundingClientRect(),z=el('z9').getBoundingClientRect();if(l.length!==1||e.length!==2)return LD({gx});"
                 "const top=Math.min(...e.map(x=>x.t)),bot=Math.max(...e.map(x=>x.b));const b1=el('b1');"
                 "return near(l[0].x,gx[0],2)&&l[0].t>=top-3&&l[0].b<=bot+3&&l[0].b-l[0].t>(bot-top)*0.8&&l[0].t>=t0.bottom-1&&l[0].b<=z.top+3&&b1&&b1.dataset.line==='1' || LD({gx:gx.map(Math.round),top,bot,t0:Math.round(t0.bottom),z:Math.round(z.top),dl:b1&&b1.dataset.line});"),
        step("단 구분선 ③ [단] 메뉴의 '단 사이 구분선'으로 끔 → 선이 사라지고 저장한 서버 문서의 line 이 false · 다시 켬 → 선이 생기고 line true · 실행 취소 → 다시 꺼짐",
             J + "await settle();E.ed.focus();E.ed.select({id:'p01',off:1});const a=await menuC('단 사이 구분선');const n1=lns().length,m1=!!(blk('b1').columns||{}).line;await idle();const s1=!!(((await srv('pgcln')).blocks.find(b=>b.id==='b1')||{}).columns||{}).line;"
                 "E.ed.focus();E.ed.select({id:'p01',off:1});const b=await menuC('단 사이 구분선');const n2=lns().length,m2=!!(blk('b1').columns||{}).line;await idle();const s2=!!(((await srv('pgcln')).blocks.find(x=>x.id==='b1')||{}).columns||{}).line;"
                 "E.ed.focus();E.undo();await settle();const n3=lns().length,m3=!!(blk('b1').columns||{}).line;E.redo();await settle();const n4=lns().length;await idle();"
                 "return a==='ok'&&n1===0&&!m1&&!s1&&b==='ok'&&n2===1&&m2&&s2&&n3===0&&!m3&&n4===1 || LD({a,n1,m1,s1,b,n2,m2,s2,n3,m3,n4});"),
        step("단 구분선 ③ 1단 구역(뒤 문단)에서는 [단] 메뉴의 '단 사이 구분선'이 꺼져 있다(고를 수 없음)",
             J + "E.ed.focus();E.ed.select({id:'z9',off:1});const a=await menuC('단 사이 구분선');document.querySelectorAll('.menu').forEach(m=>m.remove());return a==='disabled'&&lns().length===1 || LD({a});"),
        step("단 구분선 ② 3단 구역(line) → 쪽마다 선 2개 · 자리 = 단 사이 가운데 둘(±2px)",
             J + "await setB([blk('t0'),{id:'b1',type:'break',kind:'section',columns:{count:3,gap:8,line:true}},...Array.from({length:18},(_,i)=>mk(i+1)),{id:'b2',type:'break',kind:'section',columns:{count:1,gap:8}},blk('z9')]);"
                 "const l=lns().sort((a,b)=>a.x-b.x),gx=gapsX(3);E.save();await idle();return S.pages===1&&l.length===2&&near(l[0].x,gx[0],2)&&near(l[1].x,gx[1],2)&&Math.abs(l[0].t-l[1].t)<=1&&Math.abs(l[0].b-l[1].b)<=1&&audit().length===0 || LD({gx:gx.map(Math.round)});"),
    ]


def colline_doc_steps():
    """문서 전체 2단(page.columns.line) · 여러 쪽 · 쪽 설정에서 단 수를 바꿔도 line 유지 · 인쇄(쪽 사본)에도 선"""
    J = H + FL + BAL + CLN
    PSD = PS + "const setup=async(f)=>{q('[data-act=setup]').click();await until(async()=>q('#psOk'),3000);f();q('#psOk').click();await idle();await settle();};"
    return [
        step("단 구분선 ④ 문서 전체 2단(page.columns.line) · 문단 70개(여러 쪽) → 쪽마다 선 1개 · 자리 = 두 단 사이 가운데 · 각 선이 그 쪽 본문 안",
             J + "await settle();const l=lns(),gx=gapsX(2),bd=bodies();const perPage=bd.map((_,k)=>l.filter(x=>x.p===k).length);"
                 "window.__cl={pages:S.pages,n:l.length};return S.pages>=2&&l.length===S.pages&&perPage.every(n=>n===1)&&l.every(x=>near(x.x,gx[0],2)&&x.t>=bd[x.p][0]-3&&x.b<=bd[x.p][1]+3) || LD({gx:gx.map(Math.round),perPage,bd:bd.map(x=>x.map(Math.round))});"),
        step("단 구분선 ⑤ 인쇄 매체(beforeprint) → 쪽 사본마다 선이 그 쪽 것 1개씩(합 = 화면의 선 수) · 보임",
             J + "const c=window.__cl;window.dispatchEvent(new Event('beforeprint'));await tick(500);const pgs=[...document.querySelectorAll('#printPages .pg-printpage')];"
                 "const per=pgs.map(pg=>[...pg.querySelectorAll('.pg-colline')].filter(x=>{const r=x.getBoundingClientRect(),q=pg.getBoundingClientRect();return r.height>0&&getComputedStyle(x).display!=='none'&&r.bottom>q.top+1&&r.top<q.bottom-1;}).length);"
                 "return pgs.length===c.pages&&per.every(n=>n===1)&&per.reduce((a,b)=>a+b,0)===c.n || JSON.stringify({pages:c.pages,n:c.n,copies:pgs.length,per}).slice(0,199);",
             cdp=[{"method": "Emulation.setEmulatedMedia", "params": {"media": "print"}, "wait": 150}], wait=100),
        step("  인쇄 끝(매체 복귀 뒤 afterprint) → 사본 없음 · 선 수 그대로",
             J + "const c=window.__cl;window.dispatchEvent(new Event('afterprint'));await settle();return !document.querySelector('#printPages')&&lns().length===c.n&&S.pages===c.pages || LD({host:!!document.querySelector('#printPages'),want:c});",
             cdp=[{"method": "Emulation.setEmulatedMedia", "params": {"media": ""}, "wait": 300}], wait=100),
        step("단 구분선 ④ 쪽 설정에서 단 수를 3으로 바꿔도 line 유지 → 쪽마다 선 2개 · 저장한 서버 문서 page.columns = {count 3, line true}",
             J + PSD + "await setup(()=>setv('#psCols','3'));const l=lns(),gx=gapsX(3),bd=bodies(),perPage=bd.map((_,k)=>l.filter(x=>x.p===k).length);const f=await srv('pgcln2');const c=f.page.columns||{};"
                 "return c.count===3&&c.line===true&&S.deck.page.columns.line===true&&perPage.every(n=>n===2)&&l.every(x=>near(x.x,gx[0],2)||near(x.x,gx[1],2))&&audit().length===0 || LD({c,gx:gx.map(Math.round),perPage});"),
    ]


def _zm_doc():
    """3단 조합(구분선 · 단 균형 · 머리글 표 · 각주) - 개발 세션 combo_probe.py 의 doc(3, 45) 그대로. 배율을 되돌렸을 때 배치가 달라지던 문서(6aac054 전: 문단 조각 2 → 3)"""
    def para(pid, t, fn=None):
        runs = [{"t": t}]
        if fn:
            runs += [{"t": "각주말", "fn": fn + " 각주 글"}, {"t": " 끝."}]
        return {"id": pid, "type": "p", "runs": runs}

    def cell(cid, t):
        return {"id": cid, "blocks": [{"id": cid + "p", "type": "p", "runs": [{"t": t}]}]}
    rs = [{"id": "trh", "head": True, "cells": [cell("tha", "HDA"), cell("thb", "HDB")]}]
    rs += [{"id": f"tr{k:03d}", "cells": [cell(f"tc{k:03d}a", f"T{k:03d}Z"), cell(f"tc{k:03d}b", "칸 " * (1 + k % 3))]} for k in range(1, 46)]
    body = [para(f"a{i:02d}", f"K{i:02d}Z " + "가나다라 마바사 아자차카 " * (2 + i % 4), {3: "F01Z", 9: "F02Z"}.get(i)) for i in range(1, 13)]
    body += [{"id": "tb", "type": "table", "cols": [35, 65], "rows": rs}]
    body += [para(f"b{i:02d}", f"K{20 + i:02d}Z " + "하나둘셋넷 다섯여섯 " * (2 + i % 3), {4: "F03Z"}.get(i)) for i in range(1, 9)]
    return ([para("h1", "제목 K00Z 한 단"), {"id": "s1", "type": "break", "kind": "section", "columns": {"count": 3, "gap": 6, "line": True}}] + body
            + [{"id": "s2", "type": "break", "kind": "section", "columns": {"count": 1}}, para("t1", "뒤 구역 K99Z 한 단 " + "가나다 " * 40)])


def zoom_combo_steps():
    """배율을 되돌린 뒤 다단 배치가 처음과 같다(6aac054) - 3단 조합 문서. 판정 = 문단 조각 수 같음 + 쪽·단별 글 아래 끝 ±1px(고치기 전에는 조각 2 → 3 · 단 끝 자리가 달라졌다)"""
    return [step("다단 배율(3단 조합 - 구분선·단 균형·머리글 표·각주) - 150% → 100% 로 되돌리면 처음과 같음: 문단 조각(.pg-colpart) 수 · 쪽·단별 글 아래 끝(±1px) · 쪽 수 · 머리글 사본·옮겨 그린 행·구분선 수 · 뒤 구역 자리 · 100% 에서 걸친 줄 없음",
                 H + FL + "await settle();const snap=()=>{const er=document.querySelector('#ed').getBoundingClientRect(),cw=er.width/3,mb={},rg=document.createRange();"
                          "const add=(r)=>{if(!(r.width>0&&r.height>0))return;const p=pageAt(r.top,r.bottom),k=p+':'+Math.min(2,Math.floor((r.left-er.left+2)/cw));mb[k]=Math.max(mb[k]||0,Math.round(r.bottom-er.top));};"
                          "for(const e of document.querySelector('#ed').children){const id=e.dataset.id||'';if(e.tagName==='TABLE'){for(const tr of e.rows)if(!tr.classList.contains('pg-gaprow'))add(tr.getBoundingClientRect());continue;}"
                          "if(!/^[ab]\\d/.test(id))continue;const tw=document.createTreeWalker(e,4);let n;while((n=tw.nextNode())){rg.selectNodeContents(n);for(const r of rg.getClientRects())add(r);}}"
                          "const cnt=(q)=>document.querySelectorAll(q).length;return {mb,pages:S.pages,parts:cnt('#ed .pg-colpart'),reps:cnt('#ed tr.pg-headrep'),cr:cnt('#ed tr.pg-colrow'),lines:cnt('#scroll > #paper #covers .pg-colline'),tail:Math.round(el('t1').getBoundingClientRect().top-er.top)};};"
                          "chg('#selZoom','1');await settle();const A=snap();chg('#selZoom','1.5');await settle();const b15=audit().slice(0,6),p15=S.pages;window.__zm15=b15;chg('#selZoom','1');await settle();const C=snap();const a100=audit().slice(0,3);try{localStorage.removeItem('nexaPageZoom');}catch(e){}"
                          "const ks=[...new Set([...Object.keys(A.mb),...Object.keys(C.mb)])].sort();const bad=ks.filter(k=>!(Math.abs((A.mb[k]||0)-(C.mb[k]||0))<=1));"
                          "return A.pages>=2&&A.parts>=1&&A.reps>=1&&A.lines>=2&&ks.length>=4&&!bad.length&&C.parts===A.parts&&C.pages===A.pages&&C.reps===A.reps&&C.cr===A.cr&&C.lines===A.lines&&Math.abs(C.tail-A.tail)<=1&&p15===A.pages&&!a100.length"
                          " || JSON.stringify({bad:bad.map(k=>[k,A.mb[k],C.mb[k]]),parts:[A.parts,C.parts],pages:[A.pages,p15,C.pages],reps:[A.reps,C.reps],cr:[A.cr,C.cr],lines:[A.lines,C.lines],tail:[A.tail,C.tail],b15,a100,A:A.mb}).slice(0,600);"),
            step("  다단 배율(3단 조합) - 150% 에서 쪽 본문 밖에 걸친 줄 없음(PG-121 f9b8e20 - 머리글 사본이 원본보다 낮아 뒤 블록이 올라가 있던 것)", "return !(window.__zm15||['?']).length || JSON.stringify(window.__zm15);"),
            step("  다단 표의 머리글 사본 높이 = 원본 머리글 행 높이(±0.5px · PG-121)",
                 "const tb=document.querySelector('#ed [data-id=\"tb\"]');const o=tb.rows[0].getBoundingClientRect().height;const hs=[...tb.querySelectorAll('tr.pg-headrep')].map(r=>r.getBoundingClientRect().height);"
                 "return hs.length>=2&&hs.every(h=>Math.abs(h-o)<=0.5) || JSON.stringify({o,hs});")]


# ☰ 덱 목록 메뉴 통일(4057c30 · 사용자 지시 2026-11-29 "덱의 유형이 슬라이드·페이지·시트 중 선택 · 페이지에서도 새 덱 추가가 보이게") - 세 편집기가 같은 메뉴 · "새 덱…" 으로 다른 유형을 만들면 그 유형의 편집기로
DKM = ("const lab=(d)=>{const k=NexaKinds.of(d);return (d.start?'★ ':'')+k.icon+' '+(d.title||d.id)+(k.kind==='deck'&&d.slides!=null?' ('+d.slides+'장)':'');};"
       "const items=()=>[...document.querySelectorAll('.menu button')].map(x=>x.textContent.trim().replace(/^✓\\s*/,''));")


def decknew_step(btn, own, kind, title):
    return step(f"☰ 덱 목록({own}) - 머리 '덱 N개' · 덱마다 '유형 기호 + 제목' · 맨 아래 '새 덱…' 하나 → 새 덱 창(제목 '새 덱' · '유형' · 지금 유형이 골라짐 · 자리 글 '새 덱 제목') → 유형 {kind} 로 '{title}' 만들기",
                "await until(async()=>document.querySelector('" + btn + "'),8000);await new Promise(r=>setTimeout(r,800));const f=await (await fetch('/api/decks',{cache:'no-store'})).json();const ds=Array.isArray(f)?f:(f.decks||[]);" + DKM +
                "document.querySelector('" + btn + "').click();await until(async()=>document.querySelectorAll('.menu button').length,4000);const it=items(),head=(document.querySelector('.menu')||{}).textContent||'';"
                "const want=[...ds.map(lab),'새 덱…'];const same=JSON.stringify(it)===JSON.stringify(want)&&head.includes('덱 '+ds.length+'개');const nb=[...document.querySelectorAll('.menu button')].find(x=>x.textContent.trim()==='새 덱…');if(!same||!nb){document.querySelectorAll('.menu').forEach(m=>m.remove());return JSON.stringify({same,it,want}).slice(0,400);}"
                "nb.click();await until(async()=>document.querySelector('.nd-back #ndTitle'),5000);const dl=document.querySelector('.nd-back');if(!dl)return 'no dialog';"
                "const hd=(dl.querySelector('h3')||{}).textContent,kl=(dl.querySelector('.nd-kindlabel')||{}).textContent,on=[...dl.querySelectorAll('.nd-kinds [data-kind].on')].map(b=>b.dataset.kind).join(),ph=dl.querySelector('#ndTitle').placeholder,al=dl.querySelector('.nd-box').getAttribute('aria-label');"
                "if(hd!=='새 덱'||kl!=='유형'||on!=='" + own + "'||ph!=='새 덱 제목'||al!=='새 덱')return JSON.stringify({hd,kl,on,ph,al});"
                "dl.querySelector('[data-kind=" + kind + "]').click();await new Promise(r=>setTimeout(r,500));dl.querySelector('#ndTitle').value='" + title + "';setTimeout(()=>dl.querySelector('#ndOk').click(),50);return true;", wait=3500)


def decknew_land(kind, title):
    path = {"deck": "/studio/", "sheet": "/studio/sheet.html", "page": "/studio/page.html"}[kind]
    return step(f"  → 만든 덱({kind} '{title}')의 편집기로 이동 · /api/decks 에 그 유형으로 있음",
                "const ok=await until(async()=>location.pathname==='" + path + "'||(location.pathname==='/studio/index.html'&&'" + kind + "'==='deck'),12000);await new Promise(r=>setTimeout(r,1500));"
                "const f=await (await fetch('/api/decks',{cache:'no-store'})).json();const d=(Array.isArray(f)?f:(f.decks||[])).find(x=>x.title==='" + title + "');const k=d&&NexaKinds.of(d).kind;"
                "const id=d&&('" + kind + "'==='deck'?decodeURIComponent(location.hash.slice(1).split('/')[0]):new URLSearchParams(location.search).get('deck'));"
                "return !!ok&&!!d&&k==='" + kind + "'&&id===d.id || JSON.stringify({path:location.pathname,hash:location.hash,search:location.search,d:d&&{id:d.id,kind:d.kind},k,id});")


def decknew_steps():
    return [decknew_step("#deckList", "deck", "sheet", "새 덱 왕복 시트"), decknew_land("sheet", "새 덱 왕복 시트"),
            decknew_step("#deckList", "sheet", "page", "새 덱 왕복 페이지"), decknew_land("page", "새 덱 왕복 페이지"),
            decknew_step("#btnDecks", "page", "deck", "새 덱 왕복 슬라이드"), decknew_land("deck", "새 덱 왕복 슬라이드")]


# 덱 탭 막대(161e72c - 공용 nexa-decktabs.js 를 페이지·시트에도) - 두 편집기에서 같은 단계
DT_CFG = {"page": {"a": "pgtabA", "b": "pgtabB", "list": "btnDecks", "S": "NexaPageEditor.S", "head": "document.querySelector('#docTitle').value", "suf": "P"},
          "sheet": {"a": "pgtabS", "b": "pgtabT", "list": "deckList", "S": "NexaSheet.S", "head": "document.querySelector('#titleText').textContent.trim()", "suf": "S"}}
DT = ("const w=(n)=>new Promise(r=>setTimeout(r,n));const q=(s)=>document.querySelector(s),qa=(s)=>[...document.querySelectorAll(s)];"
      "const list=async()=>{const f=await (await fetch('/api/decks',{cache:'no-store'})).json();return Array.isArray(f)?f:(f.decks||[]);};"
      "const tabs=()=>qa('#deckBar nav [data-deck]');const tab=(id)=>q('#deckBar nav [data-deck=\"'+id+'\"]');"
      "const ctx=async(id)=>{document.querySelectorAll('.menu').forEach(m=>m.remove());tab(id).dispatchEvent(new MouseEvent('contextmenu',{bubbles:true,cancelable:true,clientX:120,clientY:40}));await until(()=>qa('.menu button').length,3000);};"
      "const pick=(t)=>{const b=qa('.menu button').find(x=>x.textContent.trim().replace(/^✓\\s*/,'')===t);if(b)b.click();return !!b;};"
      "const here=()=>/\\/(page|sheet)\\.html$/.test(location.pathname)?new URLSearchParams(location.search).get('deck'):decodeURIComponent(location.hash.slice(1).split('/')[0]);")


def deck_tab_steps(kind):
    c = DT_CFG[kind]
    a, b, s, sf = c["a"], c["b"], c["S"], c["suf"]
    own = "페이지" if kind == "page" else "시트"
    if kind == "page":
        dirty_pre = "E.ed.focus();const bb=S.deck.blocks[S.deck.blocks.length-1];E.ed.select({id:bb.id,off:0});"
        dirty_js = "const st=" + s + ";const d0=!!st.dirty;"
        dirty_cdp = INS("탭이동글")
        saved = "(d.blocks||[]).some(x=>(x.runs||[]).map(r=>r.t).join('').includes('탭이동글'))"
    else:
        dirty_pre = None
        dirty_js = ("const st=" + s + ";const td=q('td[data-r=\"2\"][data-c=\"1\"]');td.dispatchEvent(new MouseEvent('mousedown',{bubbles:true,button:0}));window.dispatchEvent(new MouseEvent('mouseup'));"
                    "const ed=q('#editor');ed.focus();ed.value='탭이동값';ed.dispatchEvent(new Event('input',{bubbles:true}));await w(150);const d0=!!(st.edit||st.dirty);")
        dirty_cdp = None
        saved = "(d.sheets||[{}])[0].cells&&String((d.sheets[0].cells.B3&&d.sheets[0].cells.B3.v!==undefined)?d.sheets[0].cells.B3.v:d.sheets[0].cells.B3)==='탭이동값'"
    return [
        step(f"덱 탭({own}) ① 탭 = /api/decks(같은 순서 · '★ 유형 기호 제목') · 지금 덱만 on · 보이는 자리 · 끝에 ＋ · 앞에 ☰(#{c['list']})",
             "await until(()=>document.querySelectorAll('#deckBar nav [data-deck]').length,8000);" + DT + "await w(900);const ds=await list();const T=tabs();"
             "const ids=T.map(x=>x.dataset.deck),want=ds.map(d=>d.id),txt=T.map(x=>x.textContent.trim()),wt=ds.map(d=>(d.start?'★ ':'')+NexaKinds.of(d).icon+' '+(d.title||d.id));"
             "const on=T.filter(x=>x.classList.contains('on')).map(x=>x.dataset.deck);const nav=q('#deckBar nav'),last=nav.lastElementChild,ls=q('#deckBar #" + c["list"] + "');"
             f"const cr=tab('{a}').getBoundingClientRect(),nr=nav.getBoundingClientRect();const vis=cr.left>=nr.left-1&&cr.right<=nr.right+1;"
             f"const ok=JSON.stringify(ids)===JSON.stringify(want)&&JSON.stringify(txt)===JSON.stringify(wt)&&on.join()==='{a}'&&vis&&last&&last.dataset.deckadd&&last.textContent.trim()==='＋'&&ls&&ls.textContent.trim()==='☰';"
             "return ok||JSON.stringify({n:[ids.length,want.length],diff:ids.findIndex((x,i)=>x!==want[i]||txt[i]!==wt[i]),on,vis,last:last&&last.outerHTML.slice(0,80),ls:!!ls}).slice(0,600);"),
        step(f"덱 탭({own}) ② 탭이 넘치면 ‹ › - 맨 앞에서 ‹ 꺼짐 · › 로 뒤로 · ‹ 로 다시 앞으로(넘치지 않으면 둘 다 꺼짐)",
             DT + "const nav=q('#deckBar nav'),pv=q('#deckBar [data-dk=prev]'),nx=q('#deckBar [data-dk=next]');const over=nav.scrollWidth>nav.clientWidth+1;"
             "if(!over)return (pv.disabled&&nx.disabled)||'넘치지 않는데 화살표가 켜짐';"
             "nav.scrollLeft=0;nav.dispatchEvent(new Event('scroll'));await w(250);const d0=pv.disabled,s0=nav.scrollLeft;nx.click();await until(()=>nav.scrollLeft>s0+5,3000);await w(500);"
             "const s1=nav.scrollLeft,d1=pv.disabled;pv.click();await until(()=>nav.scrollLeft<s1-5,3000);await w(500);const s2=nav.scrollLeft;"
             "return (d0&&s1>s0&&!d1&&s2<s1&&q('#deckBar').classList.contains('scroll'))||JSON.stringify({d0,s0,s1,d1,s2,sw:nav.scrollWidth,cw:nav.clientWidth});"),
        step(f"덱 탭({own}) ③ 오른쪽 클릭 메뉴 - 머리 '제목 · id' · 제목 바꾸기 · 복제 · 시작 덱으로(또는 해제) · 덱 삭제(휴지통) · 새 덱…",
             DT + DKM + f"await ctx('{a}');const it=items(),hd=(q('.menu')||{{}}).textContent||'';document.querySelectorAll('.menu').forEach(m=>m.remove());"
             f"const want=['제목 바꾸기','복제',it[2]==='시작 덱 해제'?'시작 덱 해제':'시작 덱으로','덱 삭제(휴지통)','새 덱…'];"
             f"return (JSON.stringify(it)===JSON.stringify(want)&&hd.includes('id {a}'))||JSON.stringify({{it,hd:hd.slice(0,120)}});"),
        step(f"덱 탭({own}) ④ 제목 바꾸기 → 탭 글 · 머리 제목 · 저장된 제목이 같이 바뀜(고침 표시 없음)",
             DT + f"window.prompt=()=>'덱 탭 새 제목{sf}';await ctx('{a}');if(!pick('제목 바꾸기'))return 'no item';"
             f"const ok=await until(()=>tab('{a}')&&tab('{a}').textContent.includes('덱 탭 새 제목{sf}')&&{c['head']}==='덱 탭 새 제목{sf}',6000);await w(600);"
             f"const d=await (await fetch('/api/deck/{a}',{{cache:'no-store'}})).json();return (!!ok&&d.title==='덱 탭 새 제목{sf}'&&!{s}.dirty)||JSON.stringify({{t:tab('{a}').textContent,h:{c['head']},api:d.title,dirty:{s}.dirty}});"),
        step(f"덱 탭({own}) ⑤ 다른 창이 덱을 만들면 이 창의 탭에 저절로 생김(판 따라가기)",
             DT + f"const r=await fetch('/api/decks',{{method:'POST',headers:{{'Content-Type':'application/json','X-Nexa-Tab':'other-window'}},body:JSON.stringify({{action:'create',kind:'page',title:'다른 창 덱{sf}'}})}});const j=await r.json();"
             f"const ok=await until(()=>tabs().some(x=>x.textContent.includes('다른 창 덱{sf}')),20000);return (r.ok&&!!ok)||JSON.stringify({{st:r.status,j,n:tabs().length}}).slice(0,300);", wait=500),
        step(f"덱 탭({own}) ⑥ 고치는 중에 다른 덱 탭({b})을 누름 - 누르기 전 고침 있음",
             DT + dirty_js + f"setTimeout(()=>tab('{b}').click(),60);return d0||JSON.stringify({{dirty:st.dirty,edit:!!st.edit}});", pre=dirty_pre, cdp=dirty_cdp, wait=500),
        step(f"  → {b} 로 이동 · 앞 덱({a})에 고친 것이 저장됨",
             DT + f"const ok=await until(()=>here()==='{b}'&&tab('{b}')&&tab('{b}').classList.contains('on'),12000);await w(800);const d=await (await fetch('/api/deck/{a}',{{cache:'no-store'}})).json();"
             f"return (!!ok&&{saved})||JSON.stringify({{here:here(),d:JSON.stringify(d.blocks||d.sheets).slice(0,300)}});"),
        step(f"덱 탭({own}) ⑦ 복제 → 새 덱으로 이동(같은 유형 · 제목)",
             DT + f"window.prompt=()=>'덱 탭 복제{sf}';await ctx('{b}');return pick('복제')||'no item';", wait=500),
        step("  → 복제한 덱의 편집기 · 탭이 on",
             DT + f"const ok=await until(async()=>{{const h=here();return h&&h!=='{b}'&&tab(h)&&tab(h).classList.contains('on');}},12000);await w(600);const ds=await list();const d=ds.find(x=>x.title==='덱 탭 복제{sf}');"
             f"window.__dtCopy=d&&d.id;return (!!ok&&!!d&&d.id===here()&&NexaKinds.of(d).kind==='{kind}'&&location.pathname.endsWith('/{kind}.html'))||JSON.stringify({{here:here(),d,path:location.pathname}});"),
        step(f"덱 탭({own}) ⑧ 지금 덱(복제본) 삭제 → 휴지통 · 목록 첫 덱으로 이동",
             DT + f"window.confirm=()=>true;const id=here();sessionStorage.setItem('dtGone',id);await ctx(id);return pick('덱 삭제(휴지통)')||'no item';", wait=500),
        step("  → 지운 덱은 /api/decks 에 없음 · 목록 첫 덱의 편집기",
             DT + "const g=sessionStorage.getItem('dtGone');const ok=await until(()=>here()&&here()!==g,12000);await w(1200);const ds=await list();"
             "return (!!ok&&!ds.some(x=>x.id===g)&&ds.length&&here()===ds[0].id)||JSON.stringify({g,here:here(),first:ds[0]&&ds[0].id,still:ds.some(x=>x.id===g)});"),
    ]


SIDE_DOC = {"id": "pgside", "title": "옆 패널", "kind": "page", "slides": [], "blocks": [
    *[{"id": f"k{i:02d}", "type": "p", "runs": [{"t": f"K{i:02d}Z 가나다라 마바사 아자차카 타파하"}]} for i in range(1, 9)],
    {"id": "st1", "type": "table", "cols": [50, 50], "rows": [{"id": "sr1", "cells": [{"id": "sc1", "blocks": [{"id": "sp1", "type": "p", "runs": [{"t": "칸 하나"}]}]}, {"id": "sc2", "blocks": [{"id": "sp2", "type": "p", "runs": [{"t": "칸 둘"}]}]}]}]}],
    "objects": [{"id": "po1", "type": "shape", "shape": "rect", "anchor": "k01", "rel": "page", "x": 120, "y": 60, "w": 50, "h": 20}]}
# 개발 세션 탐침(pageside_probe.py)의 도우미 그대로 - 옆 패널이 닫혀 있으면 연다
SW = ("const w=(n)=>new Promise(r=>setTimeout(r,n));await until(()=>window.NexaPageEditor&&NexaPageEditor.S.deck&&NexaPageEditor.side&&NexaPageEditor.side(),8000);await w(900);"
      "const E=NexaPageEditor,S=E.S,SD=E.side();const q=(s)=>document.querySelector(s),qa=(s)=>[...document.querySelectorAll(s)];"
      "if(document.body.classList.contains('noside'))q('#sideBtn').click();await w(200);const txt=(id)=>(S.deck.blocks.find(b=>b.id===id)||{runs:[]}).runs.map(r=>r.t).join('');"
      "const marks=()=>qa('#ed > .chg-on').map(e=>e.dataset.id);const cnt=()=>({t:q('#chgCnt').textContent,h:q('#chgCnt').hidden||getComputedStyle(q('#chgCnt')).display==='none'});")
# 두 창 되돌리기 도우미(⑦b~⑦d) - 다른 창 저장(ext · X-Nexa-Tab zz-…) · 서버 문서 · 이 창의 deck PUT 만 고르기(mine) · 그 블록 묶음의 [직전으로] 단추(btn)
RS = ("window.confirm=()=>true;const res={},urls=[];const srvd=async()=>{const r=await fetch('/api/deck/pgside',{cache:'no-store'});return {v:r.headers.get('X-Deck-Version'),d:await r.json()};};"
      "const bt=(d,id)=>(d.blocks.find(b=>b.id===id)||{runs:[]}).runs.map(r=>r.t).join('');const idle=()=>until(async()=>!S.dirty&&!S.saving,10000);"
      "const ext=async(id,t,tab)=>{const {v,d}=await srvd();d.blocks.find(b=>b.id===id).runs=[{t}];const p=await fetch('/api/deck/pgside?base='+encodeURIComponent(v)+'&merge=1',{method:'PUT',headers:{'Content-Type':'application/json','X-Nexa-Tab':tab||'zz-other-tab'},body:JSON.stringify(d)});return p.status;};"
      "const mine=(u,o)=>{const m=String((o&&o.method)||'GET').toUpperCase(),h=(o&&o.headers)||{},tab=(h.get?h.get('X-Nexa-Tab'):h['X-Nexa-Tab'])||'';return m==='PUT'&&/\\/api\\/deck\\/pgside/.test(String(u))&&!String(tab).startsWith('zz');};"
      "const btn=async(id)=>{SD.showTab('chg');await SD.loadChanges();await w(400);const g=SD.P.changes.find(x=>(x.items||[]).some(i=>i.sid===id));if(!g)return 'no group '+id;const b=qa('#sp-chg [data-chg-restore]').find(x=>x.dataset.chgRestore===g.backup);return b||('no restore '+id+' '+g.backup);};")


# 페이지 표 속성 탭(5c4f9b2 - 표/행/열/칸 절 · 너비·정렬 · 행 높이 · 세로 맞춤 · 넣기·지우기·합치기) - 문서 pgtprop
TP_DOC = [{"id": "a1", "type": "p", "runs": [{"t": "표 위 문단"}]},
          {"id": "tt", "type": "table", "cols": [50, 50], "rows": [{"id": "r1", "cells": [{"id": "c11", "blocks": [{"id": "q11", "type": "p", "runs": [{"t": "가"}]}]}, {"id": "c12", "blocks": [{"id": "q12", "type": "p", "runs": [{"t": "나"}]}]}]},
                                                               {"id": "r2", "cells": [{"id": "c21", "blocks": [{"id": "q21", "type": "p", "runs": [{"t": "다"}]}]}, {"id": "c22", "blocks": [{"id": "q22", "type": "p", "runs": [{"t": "라"}]}]}]}]},
          {"id": "a2", "type": "p", "runs": [{"t": "표 아래 문단"}]}]
TP = (SW + "SD.showTab('props');await w(200);const T=()=>S.deck.blocks.find(b=>b.id==='tt');const tbl=()=>q('#ed table.pg-table');"
      "const pick=async(cid)=>{const h=q('#ed td[data-id=\"'+cid+'\"] .pg-cell, #ed th[data-id=\"'+cid+'\"] .pg-cell');h.focus();const rg=document.createRange();rg.selectNodeContents(h);rg.collapse(true);getSelection().removeAllRanges();getSelection().addRange(rg);document.dispatchEvent(new Event('selectionchange'));await w(450);SD.showTab('props');await w(300);};"
      "const inp=async(k,v)=>{const e=q('#sp-props [data-ptn=\"'+k+'\"]');if(!e)return false;e.value=v;e.dispatchEvent(new Event('change',{bubbles:true}));await w(400);return true;};"
      "const pt=async(sel)=>{const b=q('#sp-props '+sel);if(!b||b.disabled)return false;b.click();await w(400);return true;};const h3=()=>qa('#sp-props .sec h3').map(x=>x.firstChild.textContent.trim());")


# 페이지 표 - 워드식 표 다루기(bundle45 · ba54b84 · e57e816 · 71a3511) - 가장자리 고르기 · 키 · 범위 서식 · 클립보드 · 격자 넣기 · 정렬 · 표↔글 · 나누기 · 행 높이 · 5차 선·줄무늬. 실제 마우스·키(CDP) - 문서 pgtword
_TWC = lambda i, t: {"id": i, "blocks": [{"id": i + "p", "type": "p", "runs": [{"t": t}] if t else []}]}  # noqa: E731
TW_DOC = [{"id": "p0", "type": "p", "runs": [{"t": "표 위 문단"}]},
          {"id": "t1", "type": "table", "cols": [30, 30, 40], "rows": [{"id": f"r{r}", **({"head": True} if r == 0 else {}), "cells": [_TWC(f"c{r}{c}", f"{r}-{c}" if (r, c) != (2, 1) else "") for c in range(3)]} for r in range(4)]},
          {"id": "t2", "type": "table", "cols": [50, 50], "rows": [{"id": f"s{r}", "cells": [_TWC(f"d{r}{c}", f"둘{r}{c}") for c in range(2)]} for r in range(2)]},
          {"id": "p1", "type": "p", "runs": [{"t": "사이 문단"}]}, {"id": "p2", "type": "p", "runs": [{"t": "끝 문단"}]}]
TWH = ("const w=(n)=>new Promise(r=>setTimeout(r,n));const q=(s)=>document.querySelector(s),qa=(s)=>[...document.querySelectorAll(s)];await until(()=>window.NexaPageEditor&&NexaPageEditor.S.deck,8000);await w(100);const E=NexaPageEditor,S=E.S;"
       "const B=(id)=>S.deck.blocks.find(b=>b.id===id);const cell=(cid)=>q('#ed td[data-id=\"'+cid+'\"], #ed th[data-id=\"'+cid+'\"]');"
       "const ctext=(cid)=>{for(const t of S.deck.blocks.filter(b=>b.type==='table'))for(const r of t.rows)for(const c of r.cells)if(c.id===cid)return c.blocks.map(b=>(b.runs||[]).map(x=>x.t).join('')).join('|');return null;};"
       "const csel=()=>S.csel?S.csel.ids.slice().sort().join():'';const rng=()=>document.body.classList.contains('pg-range');const tb=(id)=>cell(B(id).rows[0].cells[0].id).closest('table');"
       "const fc=()=>{const n=getSelection().focusNode;const e=n&&(n.nodeType===1?n:n.parentElement);const td=e&&e.closest('td,th');return td&&td.dataset.id;};"
       "const ord=()=>S.deck.blocks.map(b=>b.type==='table'?b.id+'['+b.rows.length+'x'+b.cols.length+']':b.type).join(' ');const toast=()=>(q('#toast')||{}).textContent||'';"
       "const msub=async(re)=>{let b=qa('.menu button').find(x=>re.test(x.textContent)&&!x.dataset.sub);if(b)return b;const n=qa('.menu button[data-sub]').length;for(let i=0;i<n;i++){const sb=qa('.menu button[data-sub]')[i];if(!sb)break;sb.click();await w(150);b=qa('.menu button').find(x=>re.test(x.textContent)&&!x.dataset.sub);if(b)return b;const bk=qa('.menu button').find(x=>/^‹/.test(x.textContent.trim()));if(bk){bk.click();await w(150);}}return null;};")
TWM = ("const P=(type,X,Y,o)=>({method:'Input.dispatchMouseEvent',params:Object.assign({type,x:Math.round(X),y:Math.round(Y),button:type==='mouseMoved'?'none':'left',buttons:0,clickCount:1,modifiers:0},o||{}),wait:40});"
       "const click=(X,Y,o)=>[P('mouseMoved',X,Y,o),P('mousePressed',X,Y,o),P('mouseReleased',X,Y,o)];"
       "const drag=(X,Y,dx,dy,m)=>{m=m||0;return [P('mouseMoved',X,Y,{modifiers:m}),P('mousePressed',X,Y,{modifiers:m,buttons:1}),...[1,2,3,4,5,6].map(k=>P('mouseMoved',X+dx*k/6,Y+dy*k/6,{modifiers:m,button:'left',buttons:1})),P('mouseReleased',X+dx,Y+dy,{modifiers:m})];};"
       "const mid=(e)=>{const r=e.getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2];};")


def tws(name, js, cj=None, cdp=None):
    """실제 마우스(cj = 좌표를 재서 CDP 목록을 돌려주는 JS) · 키(cdp) 뒤에 js 로 확인"""
    s_ = {"name": name, "js": TWH + js}
    if cj:
        s_["cdpJs"] = TWH + TWM + cj
    if cdp:
        s_["cdp"] = cdp
    return s_


_TWZ = KEY("z", "KeyZ", 90, 2)
_TWROW = lambda a, b=None: ("const T=tb('t1');T.scrollIntoView({block:'center'});await w(250);const Tr=T.getBoundingClientRect(),a=cell('" + a + "').getBoundingClientRect()" + (",b=cell('" + b + "').getBoundingClientRect();return JSON.stringify(drag(Tr.left-10,a.top+a.height/2,0,b.top-a.top));" if b else ";return JSON.stringify([P('mouseMoved',Tr.left-10,a.top+a.height/2),...click(Tr.left-10,a.top+a.height/2)]);"))  # noqa: E731
_TWCELL = lambda cid, tid="t1": "const T=tb('" + tid + "');T.scrollIntoView({block:'center'});await w(250);const [x,y]=mid(cell('" + cid + "'));return JSON.stringify(click(x,y));"  # noqa: E731
_TWBTN = lambda sel: "const b=q('" + sel + "');if(!b)return '[]';b.scrollIntoView({block:'nearest'});await w(150);const [x,y]=mid(b);return JSON.stringify(click(x,y));"  # noqa: E731
_TWMORE = "const m=q('.nx-more:not([hidden])');if(!m||!q('.nx-morepop [data-act=table]'))return '[]';const [x,y]=mid(m);return JSON.stringify(click(x,y));"  # [표] 단추가 ⋯ 로 넘쳤으면 먼저 연다


def tpick_key_steps():
    """표 넣기 격자 키보드(PG-130 · 6c9b55c · DP-P67) - 화살표 = 크기(첫 키 1×1 · 8×10 안) · Enter = 넣기 · 맨 아래 행에서 ↓ = 아래 항목 · Esc 공용 · 본문 커서는 그대로"""
    GS = ("const gs=()=>{const n=qa('.tpick i').filter(x=>/26,\\s*115,\\s*232/.test(x.style.background)).length;const kb=q('.menu button.kb');"
          "return {open:!!q('.menu'),grid:qa('.tpick i').length,n,lab:(q('.tpick-n')||{}).textContent||'',kb:kb?kb.textContent.trim():null,t:S.deck.blocks.filter(b=>b.type==='table').length,o:ord(),sel:JSON.stringify(E.ed.selection())};};")
    P1 = "const p=q('#ed [data-id=\"p1\"]');p.scrollIntoView({block:'center'});await w(250);const r=p.getBoundingClientRect();return JSON.stringify(click(r.left+20,r.top+r.height/2));"
    OPEN = "await w(150);const [x,y]=mid(q('[data-act=table]'));return JSON.stringify(click(x,y));"
    R_, L_, D_, U_ = KEY("ArrowRight", "ArrowRight", 39), KEY("ArrowLeft", "ArrowLeft", 37), KEY("ArrowDown", "ArrowDown", 40), KEY("ArrowUp", "ArrowUp", 38)
    ENTER, ESC = KEY("Enter", "Enter", 13, text="\r"), KEY("Escape", "Escape", 27)
    return [
        tws("표 넣기 격자 키(6c9b55c · DP-P67) ⓪ 문단 p1 끝에 커서", "await w(250);return (E.ed.selection()&&E.ed.selection().f.id)==='p1'||'커서 없음';", P1, KEY("End", "End", 35)),
        tws("  (⋯ 더 보기 - 넘쳤을 때만)", "await w(250);return true;", _TWMORE),
        tws("  ([표] → 격자 8×10 · 칠 0 · 안내 '… 화살표 키 + Enter')",
            GS + "await w(300);const s=gs();window.__tk={sel:s.sel,o:s.o,hint:s.lab};return (s.open&&s.grid===80&&s.n===0&&/화살표 키 \\+ Enter/.test(s.lab))||JSON.stringify(s);", OPEN),
        tws("표 넣기 격자 키 ① → → → ↓(첫 키 = 1×1) = '2행 × 3열' · 칠해진 칸 6 · 메뉴 열림 · 짚은 항목 없음 · ⑦ 본문 커서 그대로",
            GS + "await w(300);const s=gs();return (s.open&&s.lab==='2행 × 3열'&&s.n===6&&s.kb===null&&s.sel===window.__tk.sel)||JSON.stringify({s,sel0:window.__tk.sel});", None, R_ + R_ + R_ + D_),
        tws("표 넣기 격자 키 ② Enter = p1 뒤에 [2x3] 표 · 메뉴 닫힘 · 새 표 첫 칸에 초점",
            GS + "await w(500);const s=gs();const t=S.deck.blocks.find(b=>b.type==='table'&&b.rows.length===2&&b.cols.length===3);const f=fc();"
            "return (!s.open&&s.t===3&&/p t\\w+\\[2x3\\] p/.test(s.o)&&t&&f===t.rows[0].cells[0].id)||JSON.stringify({s,f,first:t&&t.rows[0].cells[0].id});", None, ENTER),
        tws("  (Ctrl+Z → 표 없어짐)", "await w(350);return S.deck.blocks.filter(b=>b.type==='table').length===2||ord();", None, _TWZ),
        tws("표 넣기 격자 키 ③ 다시 p1 끝에 커서", "await w(250);return (E.ed.selection()&&E.ed.selection().f.id)==='p1'||'커서 없음';", P1, KEY("End", "End", 35)),
        tws("  (⋯ 더 보기 - 넘쳤을 때만)", "await w(250);return true;", _TWMORE),
        tws("  ([표] → 칠 0)", GS + "await w(300);const s=gs();window.__tk={sel:s.sel,o:s.o,hint:s.lab};return (s.open&&s.n===0)||JSON.stringify(s);", OPEN),
        tws("  (첫 키 ← = 1행 × 1열 · 칠 1)", GS + "await w(300);const s=gs();return (s.lab==='1행 × 1열'&&s.n===1&&s.kb===null)||JSON.stringify(s);", None, L_),
        tws("  (← ↑ 더 눌러도 1행 × 1열 · 본문 커서 그대로)", GS + "await w(300);const s=gs();return (s.lab==='1행 × 1열'&&s.n===1&&s.open&&s.sel===window.__tk.sel)||JSON.stringify({s,sel0:window.__tk.sel});", None, L_ + U_),
        tws("  (→ 12번 = 열 10 에서 멈춤 · '1행 × 10열' · 칠 10)", GS + "await w(400);const s=gs();return (s.lab==='1행 × 10열'&&s.n===10&&s.open)||JSON.stringify(s);", None, R_ * 12),
        tws("표 넣기 격자 키 ④ ↓ 8번(1→8행 7번 · 8번째에 격자를 벗어남) = 칠 0 · 짚은 항목 '크기 직접 입력…' · 안내 글 복원 · 표 안 생김",
            GS + "await w(400);const s=gs();return (s.open&&s.n===0&&/^크기 직접 입력/.test(s.kb||'')&&s.lab===window.__tk.hint&&s.t===2&&s.sel===window.__tk.sel)||JSON.stringify({s,hint:window.__tk.hint});", None, D_ * 8),
        tws("표 넣기 격자 키 ⑥ Esc = 메뉴 닫힘 · 본문 그대로", GS + "await w(350);const s=gs();return (!s.open&&s.t===2&&s.o===window.__tk.o)||JSON.stringify({s,o0:window.__tk.o});", None, ESC),
        tws("표 넣기 격자 키 ⑤ 다시 p1 끝에 커서", "await w(250);return (E.ed.selection()&&E.ed.selection().f.id)==='p1'||'커서 없음';", P1, KEY("End", "End", 35)),
        tws("  (⋯ 더 보기 - 넘쳤을 때만)", "await w(250);return true;", _TWMORE),
        tws("  ([표] → 칠 0)", GS + "await w(300);const s=gs();window.__tk={sel:s.sel,o:s.o,hint:s.lab};return (s.open&&s.n===0)||JSON.stringify(s);", OPEN),
        tws("  (아무것도 안 고른 채 Enter = 메뉴 그대로 · 표 안 생김 · 본문 그대로(ea2bee6))", GS + "await w(400);const s=gs();return (s.open&&s.t===2&&s.n===0&&s.o===window.__tk.o&&s.sel===window.__tk.sel)||JSON.stringify({s,o0:window.__tk.o});", None, ENTER),
        tws("  (Esc = 메뉴 닫힘 · 본문 그대로)", GS + "await w(350);const s=gs();return (!s.open&&s.t===2&&s.o===window.__tk.o)||JSON.stringify({s,o0:window.__tk.o});", None, ESC),
    ]


def cellmix_steps():
    """페이지 표 칸 속성 '섞임'(aaf7007 · DP-P68) - 고른 칸들의 채우기 · 세로 맞춤 · 칸 여백이 서로 다르면 기준 칸 값 대신 섞임 · 값을 고르면 고른 칸 전부"""
    PM = ("const cv=(c,k)=>{for(const r of B('t1').rows)for(const x of r.cells)if(x.id===c)return x[k];};const ip=()=>q('#sp-props [data-ptn=cellpad]');"
          "const mx=()=>qa('#sp-props [data-mixed]').map(x=>x.dataset.mixed).sort().join();const on=(a)=>qa('#sp-props [data-'+a+'].on').length;")
    PT = ("document.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true}));await w(100);const T=tb('t1');T.scrollIntoView({block:'center'});await w(250);"
          "const pt=(c)=>{const r=(cell(c).querySelector('.pg-p')||cell(c)).getBoundingClientRect();return [r.left+5,r.top+r.height/2];};")
    ONE = lambda c: PT + f"const [a0,a1]=pt('{c}');return JSON.stringify(click(a0,a1));"  # noqa: E731
    TWO = PT + "const [a0,a1]=pt('c11'),[b0,b1]=pt('c12');return JSON.stringify([...click(a0,a1),...click(b0,b1,{modifiers:2})]);"
    INP = "const i=q('#sp-props [data-ptn=cellpad]');if(!i)return '[]';i.scrollIntoView({block:'center'});await w(150);const r=i.getBoundingClientRect();return JSON.stringify(click(r.left+r.width/2,r.top+r.height/2));"
    BTN = lambda sel: "const b=q('#sp-props " + sel + "');if(!b)return '[]';b.scrollIntoView({block:'center'});await w(150);const [x,y]=mid(b);return JSON.stringify(click(x,y));"  # noqa: E731
    return [
        tws("칸 속성 섞임(aaf7007 · DP-P68) ① c11 하나 → data-mixed 없음 · 여백 placeholder '표와 같게'",
            PM + "await w(400);const i=ip();return (i&&mx()===''&&i.placeholder==='표와 같게'&&i.value==='')||JSON.stringify({mx:mx(),ph:i&&i.placeholder,v:i&&i.value});", ONE("c11")),
        tws("  (여백 4 입력 → c11 pad 4)", PM + "await w(500);return cv('c11','pad')===4||JSON.stringify([cv('c11','pad'),cv('c12','pad')]);", INP, KEY("a", "KeyA", 65, 2) + INS("4") + KEY("Enter", "Enter", 13)),
        tws("칸 속성 섞임 ② c11(pad 4) + Ctrl c12(pad 없음) → 여백 value '' · placeholder '섞임' · [data-mixed=pad] · 채우기·세로 맞춤은 섞임 아님",
            PM + "await w(450);const i=ip();return (csel()==='c11,c12'&&i&&i.value===''&&i.placeholder==='섞임'&&i.dataset.mixed==='pad'&&mx()==='pad')||JSON.stringify({c:csel(),v:i&&i.value,ph:i&&i.placeholder,mx:mx()});", TWO),
        tws("칸 속성 섞임 ⑥ 섞인 여백 칸을 누름(값 없이) → 아직 c11 pad 4 · c12 없음",
            PM + "await w(500);return (cv('c11','pad')===4&&cv('c12','pad')===undefined)||JSON.stringify({p:[cv('c11','pad'),cv('c12','pad')],c:csel()});",
            PT + "const i=q('#sp-props [data-ptn=cellpad]');if(!i)return '[]';i.scrollIntoView({block:'center'});await w(150);const r=i.getBoundingClientRect();const T2=tb('t1');T2.scrollIntoView({block:'center'});"
            "return JSON.stringify([...click(r.left+r.width/2,r.top+r.height/2)]);"),
        tws("  (값 없이 다른 칸 c00 누름 → c11 pad 4 · c12 없음 그대로 - 빈 값 저장 안 됨)", PM + "await w(500);return (cv('c11','pad')===4&&cv('c12','pad')===undefined)||JSON.stringify([cv('c11','pad'),cv('c12','pad'),cv('c00','pad')]);", ONE("c00")),
        tws("  (다시 c11 + Ctrl c12 → 섞임)", PM + "await w(450);const i=ip();return (csel()==='c11,c12'&&i&&i.dataset.mixed==='pad')||JSON.stringify({c:csel(),mx:mx()});", TWO),
        tws("칸 속성 섞임 ③ 섞인 여백에 3 입력 → 두 칸 pad 3 · 다시 그린 칸 value '3' · data-mixed 없음 · placeholder '표와 같게'",
            PM + "await until(()=>{const i=ip();return i&&i.value==='3'&&!i.dataset.mixed;},5000);const i=ip();return (cv('c11','pad')===3&&cv('c12','pad')===3&&i&&i.value==='3'&&!i.dataset.mixed&&i.placeholder==='표와 같게'&&mx()==='')||"
                 "JSON.stringify({p:[cv('c11','pad'),cv('c12','pad')],v:i&&i.value,mx:mx(),ph:i&&i.placeholder,c:csel(),act:document.activeElement&&document.activeElement.outerHTML.slice(0,80)});",
            INP, KEY("a", "KeyA", 65, 2) + INS("3") + KEY("Enter", "Enter", 13)),
        tws("칸 속성 섞임 ④ c11 하나 고름", PM + "await w(450);return !!q('#sp-props [data-pt-fill]')||'채우기 칸 없음';", ONE("c11")),
        tws("  (노랑 누름)", PM + "await w(450);return (cv('c11','fill')==='#fff59d'&&!cv('c12','fill'))||JSON.stringify([cv('c11','fill'),cv('c12','fill')]);", BTN('[data-pt-fill="#fff59d"]')),
        tws("  (c11 + Ctrl c12 → 채우기 .on 0 · [data-mixed=fill])", PM + "await w(450);return (csel()==='c11,c12'&&on('pt-fill')===0&&mx()==='fill')||JSON.stringify({c:csel(),on:on('pt-fill'),mx:mx()});", TWO),
        tws("  (하늘 누름 → 두 칸 fill 같음 · .on 1 · 섞임 없음)",
            PM + "await until(()=>on('pt-fill')===1,5000);return (cv('c11','fill')==='#e3f2fd'&&cv('c12','fill')==='#e3f2fd'&&on('pt-fill')===1&&mx()==='')||JSON.stringify({f:[cv('c11','fill'),cv('c12','fill')],on:on('pt-fill'),mx:mx()});",
            BTN('[data-pt-fill="#e3f2fd"]')),
        tws("칸 속성 섞임 ⑤ c11 하나 고름", PM + "await w(450);return !!q('#sp-props [data-pt-valign]')||'세로 맞춤 칸 없음';", ONE("c11")),
        tws("  (가운데 누름)", PM + "await w(450);return (cv('c11','valign')==='middle'&&!cv('c12','valign'))||JSON.stringify([cv('c11','valign'),cv('c12','valign')]);", BTN('[data-pt-valign="middle"]')),
        tws("  (c11 + Ctrl c12 → 세로 맞춤 .on 0 · [data-mixed=valign])", PM + "await w(450);return (csel()==='c11,c12'&&on('pt-valign')===0&&mx()==='valign')||JSON.stringify({c:csel(),on:on('pt-valign'),mx:mx()});", TWO),
        tws("  (아래 누름 → 두 칸 bottom · .on 1 · 섞임 없음)",
            PM + "await until(()=>on('pt-valign')===1,5000);return (cv('c11','valign')==='bottom'&&cv('c12','valign')==='bottom'&&on('pt-valign')===1&&mx()==='')||JSON.stringify({v:[cv('c11','valign'),cv('c12','valign')],on:on('pt-valign'),mx:mx()});",
            BTN('[data-pt-valign="bottom"]')),
        tws("  (Ctrl+Z 여섯 번 → c11 · c12 pad · fill · valign 모두 없음)",
            PM + "await w(600);const o=['c11','c12'].map(c=>[cv(c,'pad'),cv(c,'fill'),cv(c,'valign')]);return o.flat().every(v=>v===undefined||v==='')||JSON.stringify(o);", None, _TWZ * 6),
    ]


def tword_steps():
    return [
        tws("워드식 표 ⓪ 속성 탭 열기", "if(document.body.classList.contains('noside'))q('#sideBtn').click();await w(200);q('#sideTabs [data-stab=props]').click();await w(300);return !!q('#sp-props');"),
        tws("워드식 표 ① 행 가장자리(표 왼쪽 바깥 10px) 누름 → 그 행 3칸 범위 · body.pg-range", "await w(300);return (csel()==='c10,c11,c12'&&rng())||JSON.stringify({c:csel(),r:rng()});", _TWROW("c10")),
        tws("워드식 표 ② 행 가장자리 끌기 1→3행 → 9칸", "await w(300);return csel()==='c10,c11,c12,c20,c21,c22,c30,c31,c32'||csel();", _TWROW("c10", "c30")),
        tws("워드식 표 ③ 열 가장자리(위 7px) 둘째 열 → Shift+누름 셋째 열 → 두 열 8칸",
            "await w(300);return csel()==='c01,c02,c11,c12,c21,c22,c31,c32'||csel();",
            "const T=tb('t1');T.scrollIntoView({block:'center'});await w(250);const Tr=T.getBoundingClientRect(),a=cell('c01').getBoundingClientRect(),b=cell('c02').getBoundingClientRect();return JSON.stringify([P('mouseMoved',a.left+a.width/2,Tr.top-7),...click(a.left+a.width/2,Tr.top-7),...click(b.left+b.width/2,Tr.top-7,{modifiers:8})]);"),
        tws("워드식 표 ④ 왼쪽 위 모서리 → 표 전체 12칸", "await w(300);return (S.csel&&S.csel.ids.length===12)||csel();",
            "const T=tb('t1');T.scrollIntoView({block:'center'});await w(250);const Tr=T.getBoundingClientRect();return JSON.stringify([P('mouseMoved',Tr.left-8,Tr.top-6),...click(Tr.left-8,Tr.top-6)]);"),
        tws("워드식 표 ⑤ Esc → 범위 풀림", "await w(250);return (!csel()&&!rng())||csel();", None, KEY("Escape", "Escape", 27)),
        tws("워드식 표 ⑥ 칸 끝에서 → = 옆 칸(c11 → c12)", "await w(250);return fc()==='c12'||JSON.stringify({f:fc(),c:csel()});", _TWCELL("c11"), KEY("End", "End", 35) + KEY("ArrowRight", "ArrowRight", 39)),
        tws("워드식 표 ⑦ 칸 끝에서 Shift+→ → 범위 c11~c12 · Shift+↓ → 2×2", "await w(250);return csel()==='c11,c12,c21,c22'||csel();",
            _TWCELL("c11"), KEY("End", "End", 35) + KEY("ArrowRight", "ArrowRight", 39, 8) + KEY("ArrowDown", "ArrowDown", 40, 8)),
        tws("워드식 표 ⑧ 범위에서 Delete → 고른 칸 글 비움", "await w(350);const v=['c11','c12','c21','c22'].map(ctext);return v.every(x=>x==='')||JSON.stringify(v);", None, KEY("Delete", "Delete", 46)),
        tws("워드식 표 ⑨ Ctrl+Z 한 번 → 네 칸 모두 돌아옴", "await w(350);const v=['c11','c12','c21','c22'].map(ctext);return v.join()==='1-1,1-2,,2-2'||JSON.stringify(v);", None, _TWZ),
        tws("워드식 표 ⑩ 빈 칸(c21)에서 Ctrl+A → 표 전체", "await w(300);return (S.csel&&S.csel.ids.length===12)||csel();", _TWCELL("c21"), KEY("a", "KeyA", 65, 2)),
        tws("워드식 표 ⑪ 행 범위 + Ctrl+B → 고른 칸 모두 굵게(e57e816) · Ctrl+Z",
            "await w(350);const bold=['c10','c11','c12'].map(c=>{for(const r of B('t1').rows)for(const x of r.cells)if(x.id===c)return x.blocks.every(b=>(b.runs||[]).length&&b.runs.every(r=>r.b));});return bold.every(Boolean)||JSON.stringify(bold);",
            _TWROW("c10"), KEY("b", "KeyB", 66, 2)),
        tws("  (Ctrl+Z → 굵게 풀림)", "await w(350);return !B('t1').rows[1].cells[0].blocks[0].runs[0].b||'아직 굵게';", None, _TWZ),
        tws('워드식 표 ㊲ 공용 메뉴 Esc(5ff969a · 7e07bf1) - 행 1 가장자리 → 범위 c10~c12', 'await w(350);window.__rg=csel();return csel()===\'c10,c11,c12\'||csel();', 'const T=tb(\'t1\');T.scrollIntoView({block:\'center\'});await w(250);const Tr=T.getBoundingClientRect(),a=cell(\'c10\').getBoundingClientRect();return JSON.stringify([P(\'mouseMoved\',Tr.left-10,a.top+a.height/2),...click(Tr.left-10,a.top+a.height/2)]);'),
        tws('  (범위 칸 c11 오른쪽 클릭 → 메뉴 · 범위 그대로)', 'await w(350);return (!!q(\'.menu\')&&csel()===window.__rg)||JSON.stringify({m:!!q(\'.menu\'),c:csel()});', 'await w(150);const b=cell(\'c11\').getBoundingClientRect();return JSON.stringify([P(\'mouseMoved\',b.left+10,b.top+b.height/2),P(\'mousePressed\',b.left+10,b.top+b.height/2,{button:\'right\',buttons:2}),P(\'mouseReleased\',b.left+10,b.top+b.height/2,{button:\'right\'})]);'),
        tws('  (실제 Esc → 메뉴만 닫힘 · 범위 그대로)', 'await w(350);return (!!!q(\'.menu\')&&csel()===window.__rg)||JSON.stringify({m:!!q(\'.menu\'),c:csel()});', None, KEY("Escape", "Escape", 27)),
        tws('  (다시 오른쪽 클릭 → 모양 묶음)', 'await w(350);return (!!q(\'.menu\')&&csel()===window.__rg)||JSON.stringify({m:!!q(\'.menu\'),c:csel()});', 'await w(150);const b=cell(\'c11\').getBoundingClientRect();return JSON.stringify([P(\'mouseMoved\',b.left+10,b.top+b.height/2),P(\'mousePressed\',b.left+10,b.top+b.height/2,{button:\'right\',buttons:2}),P(\'mouseReleased\',b.left+10,b.top+b.height/2,{button:\'right\'})]);'),
        tws('  (모양)', 'await w(300);return /‹ 모양/.test((q(\'.menu button\')||{}).textContent||\'\')||\'하위 아님\';', 'await w(150);const g=qa(\'.menu button[data-sub]\').find(x=>/모양/.test(x.textContent));if(!g)return \'[]\';const r=g.getBoundingClientRect();return JSON.stringify(click(r.left+10,r.top+r.height/2));'),
        tws('  (Esc)', 'await w(350);return (!q(\'.menu\')&&csel()===window.__rg)||JSON.stringify({m:!!q(\'.menu\'),c:csel()});', None, KEY("Escape", "Escape", 27)),
        tws('  (메뉴 없을 때 Esc → 기존 동작대로 범위 풀림)', 'await w(350);return (!csel()&&!rng())||csel();', None, KEY("Escape", "Escape", 27)),
        tws("워드식 표 ⑫ 범위 복사(copy 이벤트) → 탭 구분 글 · HTML 표(빈 칸 자리 유지 · <table data-nexa-clip> 표식)",
            "await w(300);const dt=new DataTransfer();const ev=new ClipboardEvent('copy',{clipboardData:dt,bubbles:true,cancelable:true});(document.activeElement||document.body).dispatchEvent(ev);"
            "const t=dt.getData('text/plain'),h=dt.getData('text/html');return (t==='2-0\\t\\t2-2'&&/<table data-nexa-clip=\"[a-z0-9]{6,12}\"[ >]/.test(h)&&ev.defaultPrevented)||JSON.stringify({t,h:h.slice(0,80),p:ev.defaultPrevented});", _TWROW("c20")),
        tws("워드식 표 ⑬ 칸(c11)에 탭 구분 글 붙이기 → 오른쪽·아래 칸으로 채움 · Ctrl+Z",
            "await w(200);const dt=new DataTransfer();dt.setData('text/plain','가\\t나\\n다\\t라');const h=cell('c11').querySelector('.pg-cell')||cell('c11');h.dispatchEvent(new ClipboardEvent('paste',{clipboardData:dt,bubbles:true,cancelable:true}));await w(500);"
            "const v=['c11','c12','c21','c22'].map(ctext);return v.join()==='가,나,다,라'||JSON.stringify(v);", _TWCELL("c11")),
        tws("  (Ctrl+Z → 원래 글)", "await w(350);const v=['c11','c12','c21','c22'].map(ctext);return v.join()==='1-1,1-2,,2-2'||JSON.stringify(v);", None, _TWZ),
        tws("워드식 표 ⑭ 격자로 표 넣기 - 문단 '사이' 에 커서", "await w(250);return (E.ed.selection()&&E.ed.selection().f.id)==='p1'||'커서 없음';",
            "const p=q('#ed [data-id=\"p1\"]');p.scrollIntoView({block:'center'});await w(250);const r=p.getBoundingClientRect();return JSON.stringify(click(r.left+20,r.top+r.height/2));", KEY("End", "End", 35)),
        tws("  (⋯ 더 보기 - 넘쳤을 때만)", "await w(250);return true;", _TWMORE),
        tws("  ([표] 단추 → 격자 8×10)", "await w(300);return qa('.tpick i').length===80||qa('.tpick i').length;", "await w(150);const [x,y]=mid(q('[data-act=table]'));return JSON.stringify(click(x,y));"),
        tws("  (격자 2행×3열 위로 움직여 누름 → '사이' 뒤에 2×3 표 · 글자 표시)",
            "await w(500);return (window.__twl==='2행 × 3열'&&/p t\\w+\\[2x3\\] p/.test(ord())&&!q('.menu'))||JSON.stringify({l:window.__twl,o:ord()});",
            "await w(200);const g=q('.tpick i[data-r=\"2\"][data-c=\"3\"]');if(!g)return '[]';q('.tpick').addEventListener('mousemove',()=>{window.__twl=(q('.tpick-n')||{}).textContent;});const a=mid(q('.tpick i[data-r=\"1\"][data-c=\"1\"]')),b=mid(g);return JSON.stringify([P('mouseMoved',a[0],a[1]),P('mouseMoved',b[0],b[1]),...click(b[0],b[1])]);"),
        tws("  (Ctrl+Z → 표 없어짐)", "await w(350);return S.deck.blocks.filter(b=>b.type==='table').length===2||ord();", None, _TWZ),
        *tpick_key_steps(),
        tws("워드식 표 ⑮ 칸 안에서 [표] → 막힘 알림(표 안의 표는 아직 없음) - c11 누름", "await w(300);return true;", _TWCELL("c11")),
        tws("  (⋯ 더 보기 - 넘쳤을 때만)", "await w(250);return true;", _TWMORE),
        tws("  ([표] → 알림 · 격자 안 열림)", "await w(400);return (/표 칸 안에서는/.test(toast())&&!q('.tpick'))||toast()||'알림 없음';", "await w(150);const [x,y]=mid(q('[data-act=table]'));return JSON.stringify(click(x,y));"),
        tws("워드식 표 ⑯ 정렬 - c11 → 속성 [내림차순] → 머리글 그대로 · 3-1, 1-1, (빈) 순 · Ctrl+Z",
            "await w(300);return true;", _TWCELL("c11")),
        tws("  (내림차순)", "await w(400);const v=B('t1').rows.map(r=>ctext(r.cells[1].id)).join();return v==='0-1,3-1,1-1,'||v;", _TWBTN("#sp-props [data-pt-act=sort-desc]")),
        tws("  (Ctrl+Z)", "await w(350);const v=B('t1').rows.map(r=>ctext(r.cells[1].id)).join();return v==='0-1,1-1,,3-1'||v;", None, _TWZ),
        tws("워드식 표 ⑰ 아래 칸과 합치면 정렬 막힘 · 세로 합침이 걸친 행에서 표 나누기 막힘(알림 · 표 수 그대로) - c11 누름", "await w(300);return true;", _TWCELL("c11")),
        ]


def tword_steps2():
    return [
        tws("  (아래 칸과 합치기 누름)", "await w(400);const a=q('#sp-props [data-pt-act=sort-asc]');return (B('t1').rows[1].cells[1].rowspan===2&&a&&a.disabled)||JSON.stringify({rs:B('t1').rows[1].cells[1].rowspan,d:a&&a.disabled});", _TWBTN("#sp-props [data-pt-act=merge-below]")),
        tws("  (행 2 칸 c20 누름)", "await w(300);return true;", _TWCELL("c20")),
        tws("  (누름)", "await w(400);return (/세로로 합친 칸/.test(toast())&&S.deck.blocks.filter(b=>b.type==='table').length===2)||JSON.stringify({t:toast(),o:ord()});", _TWBTN("#sp-props [data-pt-act=split-table]")),
        tws("  (Ctrl+Z → 합침 풀림)", "await w(350);return !(B('t1').rows[1].cells[1].rowspan>1)||'아직 합침';", None, _TWZ),
        tws("워드식 표 ⑱ 합침 없는 행 3(c30)에서 표 나누기 → 표 둘(사이 빈 문단) · Ctrl+Z", "await w(300);return true;", _TWCELL("c30")),
        tws("  (누름)", "await w(400);return /^p t1\\[3x3\\] p t\\w+\\[1x3\\] t2/.test(ord())||ord();", _TWBTN("#sp-props [data-pt-act=split-table]")),
        tws("  (Ctrl+Z)", "await w(350);return /^p t1\\[4x3\\] t2\\[2x2\\] p p$/.test(ord())||ord();", None, _TWZ),
        tws("워드식 표 ⑲ 표를 글로 - t2 → 속성 [표를 글로] → 문단 2개(칸 = 탭)", "await w(300);return true;", _TWCELL("d00", "t2")),
        tws("  (누름)", "await w(400);const ps=S.deck.blocks.filter(b=>b.type==='p').map(b=>(b.runs||[]).map(r=>r.t).join('')).filter(t=>t.includes('\\t'));return ps.join('|')==='둘00\\t둘01|둘10\\t둘11'||JSON.stringify(ps);", _TWBTN("#sp-props [data-pt-act=to-text]")),
        tws("워드식 표 ⑳ 그 두 문단을 끌어 고름 → [표] → [고른 문단을 표로] → 2×2(글 같음)",
            "await w(300);const s=E.ed.selection();return (s&&s.a.id!==s.f.id)||'고르지 못함';",
            "const ps=qa('#ed .pg-p').filter(e=>/^둘00.?둘01$|^둘10.?둘11$/.test(e.textContent.replace(/\\s+/g,'.')));if(ps.length<2)return '[]';ps[0].scrollIntoView({block:'center'});await w(250);const a=ps[0].getBoundingClientRect(),b=ps[1].getBoundingClientRect();return JSON.stringify(drag(a.left+2,a.top+a.height/2,60,b.top-a.top));"),
        tws("  (⋯)", "await w(250);return true;", _TWMORE),
        tws("  ([표])", "await w(300);return !!q('.menu')||'메뉴 없음';", "await w(150);const [x,y]=mid(q('[data-act=table]'));return JSON.stringify(click(x,y));"),
        tws("  ([고른 문단을 표로])",
            "await w(500);const t=S.deck.blocks.find(b=>b.type==='table'&&b.id!=='t1');const g=t&&t.rows.map(r=>r.cells.map(c=>ctext(c.id)).join(',')).join('/');return g==='둘00,둘01/둘10,둘11'||JSON.stringify({g,o:ord()});",
            "await w(200);const b=qa('.menu button').find(b=>/고른 문단을 표로/.test(b.textContent));if(!b)return '[]';const [x,y]=mid(b);return JSON.stringify(click(x,y));"),
        tws("워드식 표 ㉑ 행 높이 고르게 - c12 를 세 줄로(Enter) → 행 1~3 가장자리 끌기 → 오른쪽 메뉴 [행 높이 고르게] → 세 행 같은 높이(가장 높은 행) · 다시 눌러도 같음(71a3511)",
            "await w(350);return ctext('c12')==='1-2|둘|셋'||ctext('c12');", _TWCELL("c12"),
            KEY("End", "End", 35) + KEY("Enter", "Enter", 13, text="\r") + INS("둘") + KEY("Enter", "Enter", 13, text="\r") + INS("셋")),
        tws("  (행 1~3 가장자리 끌기 + 오른쪽 클릭)", "await w(350);return csel()==='c10,c11,c12,c20,c21,c22,c30,c31,c32'||csel();",
            _TWROW("c10", "c30")[:-len("return JSON.stringify(drag(Tr.left-10,a.top+a.height/2,0,b.top-a.top));")] + "const r=cell('c21').getBoundingClientRect();return JSON.stringify([...drag(Tr.left-10,a.top+a.height/2,0,b.top-a.top),P('mousePressed',r.left+10,r.top+5,{button:'right'}),P('mouseReleased',r.left+10,r.top+5,{button:'right'})]);"),
        tws("  ([행 높이 고르게])",
            "await w(600);const hs=['r1','r2','r3'].map(id=>Math.round(q('#ed tr[data-id=\"'+id+'\"]:not(.pg-headrep)').getBoundingClientRect().height));const h=B('t1').rows.map(r=>r.h||0);window.__twh=h.join();"
            "return (hs[0]===hs[1]&&hs[1]===hs[2]&&!h[0]&&h[1]>0&&h[1]===h[2]&&h[2]===h[3])||JSON.stringify({hs,h});",
            "const b=(await msub(/행 높이 고르게/));if(!b)return '[]';b.scrollIntoView({block:'nearest'});await w(150);const [x,y]=mid(b);return JSON.stringify(click(x,y));"),
        tws("  (속성 [행 높이 고르게] 한 번 더 → 같은 값)", "await w(500);const h=B('t1').rows.map(r=>r.h||0).join();return h===window.__twh||JSON.stringify({h,before:window.__twh});", _TWBTN("#sp-props [data-pt-act=even-rows]")),
        tws("워드식 표 ㉒ 5차 - 선 굵기 1.5 · 줄무늬 있음 · 칸 여백 2 → 모델 line.w · band · pad · 화면 CSS 변수 · 줄무늬 행",
            "await w(300);return !!q('#sp-props [data-ptn=linew]')||'속성 없음';", _TWCELL("c00")),
        tws("  (값 넣기)",
            "const set=async(k,v)=>{const e=q('#sp-props [data-ptn=\"'+k+'\"]');e.value=v;e.dispatchEvent(new Event('change',{bubbles:true}));await w(400);};await set('linew',1.5);await set('pad',2);const b=q('#sp-props [data-pt-band=on]');b&&b.click();await w(400);"
            "const t=B('t1'),T=tb('t1'),st=T.style,band=qa('#ed tr.pg-bandrow').map(r=>r.dataset.id);"
            "return ((t.line||{}).w===1.5&&t.pad===2&&t.band===true&&st.getPropertyValue('--tb-w')==='1.5pt'&&st.getPropertyValue('--tb-pad')==='2mm'&&band.join()==='r2')||JSON.stringify({l:t.line,p:t.pad,b:t.band,w:st.getPropertyValue('--tb-w'),pad:st.getPropertyValue('--tb-pad'),band});"),
        tws("워드식 표 ㉓ 저장됨 · 서버 문서에도 line · pad · band · 행 h(형식 검사 통과)",
            "await until(()=>!S.dirty&&!S.saving,10000);await w(500);const d=await (await fetch('/api/deck/pgtword',{cache:'no-store'})).json();const t=d.blocks.find(b=>b.id==='t1');"
            "return (q('#status').textContent==='저장됨'&&(t.line||{}).w===1.5&&t.pad===2&&t.band===true&&t.rows[1].h>0)||JSON.stringify({s:q('#status').textContent,l:t.line,p:t.pad,b:t.band,h:t.rows.map(r=>r.h)});"),
    ]


def tword_steps3():
    """bundle46 - 표 6차 행 높이 끌기 · 7차 표 스타일 · 범위 복사 br(mso) · 범위 + 한글 조합 · 개체 메뉴 순서(공용 NexaShape.menu)"""
    HS = "const hs=()=>B('t1').rows.map(r=>r.h||0);const trh=(id)=>Math.round(q('#ed tr[data-id=\"'+id+'\"]:not(.pg-headrep)').getBoundingClientRect().height);"
    LN = "const T=tb('t1');T.scrollIntoView({block:'center'});await w(250);const r=cell('c10').getBoundingClientRect();"
    STY = "const look=()=>{const t=B('t1');return JSON.stringify({border:t.border,line:t.line,band:t.band,headFill:t.headFill});};const on=()=>qa('#sp-props [data-pt-style].on').map(b=>b.dataset.ptStyle).join();"
    return [
        tws("워드식 표 ㉔ 행 높이 끌기(a651384) - 행 1 아래 선에서 커서 row-resize · 끌기 +30px → rows[1].h · 높이 늘어남 · 열 너비 그대로",
            HS + "await w(500);return (hs()[1]>window.__twh[1]&&hs()[2]===window.__twh[2]&&trh('r1')>window.__tw0+20&&window.__twc==='row-resize'&&B('t1').cols.join()===window.__twcols)||JSON.stringify({h:hs(),was:window.__twh,tr:trh('r1'),tr0:window.__tw0,cur:window.__twc});",
            HS + LN + "window.__tw0=trh('r1');window.__twh=hs();window.__twcols=B('t1').cols.join();const x=r.left+r.width/2,y=r.bottom-1;"
            "return JSON.stringify([P('mouseMoved',x,y),{method:'Runtime.evaluate',params:{expression:\"window.__twc=getComputedStyle(document.elementFromPoint(\"+Math.round(x)+\",\"+Math.round(y)+\")).cursor\"},wait:30},P('mousePressed',x,y,{buttons:1}),...[1,2,3,4,5,6].map(k=>P('mouseMoved',x,y+5*k,{buttons:1})),P('mouseReleased',x,y+30)]);"),
        tws("  (Ctrl+Z → 끌기 전 h)", HS + "await w(400);return hs().join()===window.__twh.join()||JSON.stringify({h:hs(),was:window.__twh});", None, _TWZ),
        tws("  (열 경계와 행 선이 만나는 자리에서 끌기 → 열 너비가 먼저 · h 그대로)", HS + "await w(500);return (hs().join()===window.__twh.join()&&B('t1').cols.join()!==window.__twcols)||JSON.stringify({h:hs(),cols:B('t1').cols});",
            HS + LN + "window.__twcols=B('t1').cols.join();return JSON.stringify(drag(r.right,r.bottom-1,25,0));"),
        tws("  (Ctrl+Z → 열 너비 처음)", "await w(400);return B('t1').cols.join()===window.__twcols||B('t1').cols.join();", None, _TWZ),
        tws("워드식 표 ㉕ 표 스타일(54d2f75) - 칸을 누르면 스타일 단추 5개 · 지금 모양과 같은 것이 켜짐", STY + "await w(400);return (qa('#sp-props [data-pt-style]').length===5)||qa('#sp-props [data-pt-style]').length;", "const T=tb('t1');T.scrollIntoView({block:'center'});await w(250);const p=cell('c11').querySelector('.pg-p')||cell('c11');const r=p.getBoundingClientRect();return JSON.stringify(click(r.left+r.width/2,r.top+r.height/2));"),  # 칸의 글 줄을 누른다 - 높아진 행(㉑)의 글 아래 빈 자리를 누르면 칸에 커서가 안 들어가는 것은 따로 보고(main 에서도 같음)
        tws("  ([줄무늬] → band · 머리글 색 · 옅은 선 · 켜짐 표시 · 화면 줄무늬 행)", STY + "await w(500);const t=B('t1');return (t.band===true&&t.headFill==='#dbe5f1'&&(t.line||{}).c==='#bbbbbb'&&on()==='band'&&qa('#ed tr.pg-bandrow').length>0)||JSON.stringify({l:look(),on:on()});", _TWBTN("#sp-props [data-pt-style=band]")),
        tws("  ([굵은 선] → 줄무늬 · 머리글 색 지움 · line 1pt #333333 · 켜짐 bold)", STY + "await w(500);const t=B('t1');return (!t.band&&!t.headFill&&(t.line||{}).w===1&&(t.line||{}).c==='#333333'&&on()==='bold')||JSON.stringify({l:look(),on:on()});", _TWBTN("#sp-props [data-pt-style=bold]")),
        tws("  ([선 없음] → border none · 표 클래스 pg-noborder)", STY + "await w(500);const t=B('t1');return (t.border==='none'&&!t.line&&on()==='none'&&tb('t1').classList.contains('pg-noborder'))||JSON.stringify({l:look(),on:on()});", _TWBTN("#sp-props [data-pt-style=none]")),
        tws("  (선 굵기를 직접 1.5 로 → 어느 스타일과도 달라 켜짐 없음)", STY + "await w(200);const i=q('#sp-props [data-ptn=linew]');i.value=1.5;i.dispatchEvent(new Event('change',{bubbles:true}));await w(500);return (on()==='')||JSON.stringify({l:look(),on:on()});", _TWBTN("#sp-props [data-pt-style=plain]")),
        tws("  ([기본] → 네 필드 모두 없음 · 켜짐 plain)", STY + "await w(500);return (look()==='{}'&&on()==='plain')||JSON.stringify({l:look(),on:on()});", _TWBTN("#sp-props [data-pt-style=plain]")),
        tws("워드식 표 ㉖ 범위 복사 - 칸 안 줄바꿈은 HTML 에서 <br style=\"mso-data-placement:same-cell\">(d91c8fb · 엑셀 한 칸) · 글은 \"…\" 로 감쌈",
            "await w(300);const dt=new DataTransfer();(document.activeElement||document.body).dispatchEvent(new ClipboardEvent('copy',{clipboardData:dt,bubbles:true,cancelable:true}));const h=dt.getData('text/html'),t=dt.getData('text/plain');"
            "return (/<br style=\"mso-data-placement:same-cell\">/.test(h)&&/\"1-2\\n둘\\n셋\"/.test(t))||JSON.stringify({h,t});",
            "const T=tb('t1');T.scrollIntoView({block:'center'});await w(250);const Tr=T.getBoundingClientRect(),a=cell('c10').getBoundingClientRect();return JSON.stringify([P('mouseMoved',Tr.left-10,a.top+a.height/2),...click(Tr.left-10,a.top+a.height/2)]);"),
        tws("워드식 표 ㉗ 범위(행 3)를 고른 채 한글 조합 입력(a1074f1) → 범위 풀림 · 글은 한 칸에만",
            "await w(500);const v=['c30','c31','c32'].map(ctext);return (!csel()&&!rng()&&v.filter(x=>x.includes('한')).length===1)||JSON.stringify({c:csel(),v});",
            "const T=tb('t1');const Tr=T.getBoundingClientRect(),a=cell('c30').getBoundingClientRect();return JSON.stringify([P('mouseMoved',Tr.left-10,a.top+a.height/2),...click(Tr.left-10,a.top+a.height/2)]);",
            [{"method": "Input.imeSetComposition", "params": {"text": x, "selectionStart": len(x), "selectionEnd": len(x)}, "wait": 60} for x in ("ㅎ", "하", "한")] + INS("한")),
        tws("워드식 표 ㉘ 저장됨(형식 검사 통과)", "await until(()=>!S.dirty&&!S.saving,10000);await w(400);return q('#status').textContent==='저장됨'||q('#status').textContent;"),
    ]


def tword_steps4():
    """bundle47 - 높아진 행 칸의 글 아래 빈 자리 누름 → 그 칸 글 끝 · 열 너비/행 높이 끌기 중 Esc = 취소(5711ce6)"""
    R = "const fcell=()=>{const n=getSelection().focusNode;const e=n&&(n.nodeType===1?n:n.parentElement);const td=e&&e.closest('td,th');return td&&td.dataset.id;};"
    ESC = "{method:'Input.dispatchKeyEvent',params:{type:'rawKeyDown',key:'Escape',code:'Escape',windowsVirtualKeyCode:27},wait:60},{method:'Input.dispatchKeyEvent',params:{type:'keyUp',key:'Escape',code:'Escape',windowsVirtualKeyCode:27},wait:60}"
    LN = "const T=tb('t1');T.scrollIntoView({block:'center'});await w(250);const r=cell('c10').getBoundingClientRect();window.__u0=S.undo.length;window.__h0=B('t1').rows.map(r=>r.h||0).join();window.__c0=B('t1').cols.join();"
    CK = "await w(500);const h=B('t1').rows.map(r=>r.h||0).join(),c=B('t1').cols.join();return (h===window.__h0&&c===window.__c0&&S.undo.length===window.__u0)||JSON.stringify({h,h0:window.__h0,c,c0:window.__c0,u:S.undo.length,u0:window.__u0});"
    return [
        tws("워드식 표 ㉙ 높아진 행(최소 높이)의 칸 c31 에서 글 아래 빈 자리(85%) 누름 → 커서가 그 칸 글 끝 · 속성 탭 표 절 · 글자를 치면 끝에 붙음(5711ce6)",
            R + "await w(400);return (fcell()==='c31'&&S.cell&&S.cell.cid==='c31'&&/^표/.test((q('#sp-props .sec h3')||{}).textContent||''))||JSON.stringify({f:fcell(),c:S.cell,at:window.__twat});",
            "const p=q('#ed [data-id=p0]').getBoundingClientRect();const T=tb('t1');T.scrollIntoView({block:'center'});await w(250);const r=cell('c31').getBoundingClientRect();window.__twat=(document.elementFromPoint(r.left+r.width/2,r.top+r.height*0.85)||{}).tagName;"
            "return JSON.stringify([...click(p.left+20,p.top+p.height/2),...click(r.left+r.width/2,r.top+r.height*0.85)]);"),
        tws("  (x 입력 → c31 끝에 붙음 · Ctrl+Z)", "await w(400);const v=ctext('c31');document.execCommand&&0;return /x$/.test(v)||v;", None, INS("x")),
        tws("  (Ctrl+Z)", "await w(400);return !/x$/.test(ctext('c31'))||ctext('c31');", None, _TWZ),
        tws("  (빈 자리 c32 에서 c22 쪽으로 끌기 → 범위 두 칸)", "await w(400);return csel()==='c22,c32'||csel();",
            "const a=cell('c32').getBoundingClientRect(),b=cell('c22').getBoundingClientRect();return JSON.stringify(drag(a.left+a.width/2,a.top+a.height*0.85,0,(b.top+b.height*0.5)-(a.top+a.height*0.85)));"),
        tws("워드식 표 ㉚ 행 선 끌기 중 Esc → 놓아도 h 그대로 · 실행 취소 기록 안 늘어남(5711ce6)", CK,
            LN + "const x=r.left+r.width/2,y=r.bottom-1;return JSON.stringify([P('mouseMoved',x,y),P('mousePressed',x,y,{buttons:1}),P('mouseMoved',x,y+15,{buttons:1}),P('mouseMoved',x,y+30,{buttons:1})," + ESC + ",P('mouseMoved',x,y+40,{buttons:1}),P('mouseReleased',x,y+40)]);"),
        tws("  (열 경계 끌기 중 Esc → 열 너비 그대로 · 기록 그대로)", CK,
            LN + "const x=r.right,y=r.top+r.height/2;return JSON.stringify([P('mouseMoved',x,y),P('mousePressed',x,y,{buttons:1}),P('mouseMoved',x+15,y,{buttons:1}),P('mouseMoved',x+30,y,{buttons:1})," + ESC + ",P('mouseMoved',x+40,y,{buttons:1}),P('mouseReleased',x+40,y)]);"),
        tws("워드식 표 ㉜ 표 스타일 켜짐은 값으로 판정(6d7219b) - [기본] 뒤 선 굵기 1 을 먼저 · 선 색 검정을 나중에 → line {w, c} 순서여도 '굵은 선' 켜짐",
            "await w(300);const p=q('#sp-props [data-pt-style=plain]');p&&p.click();await w(400);const i=q('#sp-props [data-ptn=linew]');i.value=1;i.dispatchEvent(new Event('change',{bubbles:true}));await w(450);"
            "const b=q('#sp-props [data-pt-linec=\"#333333\"]');b&&b.click();await w(450);const on=qa('#sp-props [data-pt-style].on').map(x=>x.dataset.ptStyle).join();const k=Object.keys(B('t1').line||{}).join();return (on==='bold'&&k==='w,c')||JSON.stringify({on,k});",
            "const T=tb('t1');T.scrollIntoView({block:'center'});await w(250);const p=cell('c22').querySelector('.pg-p')||cell('c22');const r=p.getBoundingClientRect();return JSON.stringify(click(r.left+r.width/2,r.top+r.height/2));"),
        tws("  (Ctrl+Z 세 번)", "await w(400);return true;", None, _TWZ + _TWZ + _TWZ),
        tws("워드식 표 ㉝ 합친 칸이 든 HTML 표를 본문에 붙이면 새 표에서도 합친 채(426b5c5) - colspan 2 rowspan 2",
            "const sh=(t)=>t.rows.map(r=>r.cells.map(c=>ctext(c.id)+(c.colspan>1?'[c'+c.colspan+']':'')+(c.rowspan>1?'[r'+c.rowspan+']':'')).join(',')).join('/');const tabs=()=>S.deck.blocks.filter(b=>b.type==='table');window.__tn=tabs().map(t=>t.id);const dt=new DataTransfer();dt.setData('text/html','<table><tr><td colspan=2 rowspan=2>큰칸</td><td>c</td></tr><tr><td>f</td></tr><tr><td>g</td><td>h</td><td>i</td></tr></table>');q('#ed').dispatchEvent(new ClipboardEvent('paste',{clipboardData:dt,bubbles:true,cancelable:true}));await w(700);"
            "const t=tabs().find(x=>!window.__tn.includes(x.id));window.__tm=t&&t.id;return (t&&sh(t)==='큰칸[c2][r2],c/f/g,h,i')||JSON.stringify(t&&sh(t));",
            "document.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true}));const p=q('#ed [data-id=p2]');p.scrollIntoView({block:'center'});await w(250);const r=p.getBoundingClientRect();return JSON.stringify(click(r.right-5,r.top+r.height/2));"),
        tws("  (그 표의 큰칸 누름 → End · Shift+→ → 범위 copy → HTML 에 colspan·rowspan · 덮인 자리 없음(칸 3개) · TSV 는 네모 - 0.25.214 표 HTML 은 Word 꼴이라 칸 글로 비교)",
            "await w(400);const dt=new DataTransfer();(document.activeElement||document.body).dispatchEvent(new ClipboardEvent('copy',{clipboardData:dt,bubbles:true,cancelable:true}));const h=dt.getData('text/html'),x=dt.getData('text/plain');window.__th=h;"
            "const hT=(h.match(/<table[\\s\\S]*<\\/table>/)||[''])[0],tds=hT.match(/<td[^>]*>[\\s\\S]*?<\\/td>/g)||[],tx=tds.map(c=>c.replace(/<[^>]+>/g,''));return (/<table data-nexa-clip=\"[a-z0-9]{6,12}\"[ >]/.test(h)&&/^<td colspan=\"2\" rowspan=\"2\"/.test(tds[0]||'')&&JSON.stringify(tx)==='[\"큰칸\",\"c\",\"f\"]'&&x==='큰칸\\t\\tc\\n\\t\\tf')||JSON.stringify({h:hT.replace(/ style=\"[^\"]*\"/g,''),x});",
            "const t=S.deck.blocks.find(b=>b.id===window.__tm);const c=cell(t.rows[0].cells[0].id);c.scrollIntoView({block:'center'});await w(250);const r=c.querySelector('.pg-p').getBoundingClientRect();return JSON.stringify(click(r.left+5,r.top+r.height/2));",
            KEY("End", "End", 35) + KEY("ArrowRight", "ArrowRight", 39, 8)),
        tws("  (그 HTML 을 t1 의 c10 칸에 붙이면 합침 없이 칸마다 - t1 구조 그대로)",
            "await w(200);const dt=new DataTransfer();dt.setData('text/html',window.__th);cell('c10').querySelector('.pg-cell').dispatchEvent(new ClipboardEvent('paste',{clipboardData:dt,bubbles:true,cancelable:true}));await w(600);"
            "const t=B('t1');return (!t.rows.some(r=>r.cells.some(c=>c.colspan>1||c.rowspan>1))&&ctext('c10')==='큰칸'&&ctext('c12')==='c')||JSON.stringify({c10:ctext('c10'),c12:ctext('c12')});",
            "document.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true}));const T=tb('t1');T.scrollIntoView({block:'center'});await w(250);const r=cell('c10').querySelector('.pg-p').getBoundingClientRect();return JSON.stringify(click(r.left+5,r.top+r.height/2));"),
        tws("  (Ctrl+Z 두 번 → t1 원래 글 · 붙인 새 표 없어짐)", "await w(400);return (ctext('c10')!=='큰칸'&&!S.deck.blocks.some(b=>b.id===window.__tm))||JSON.stringify({c10:ctext('c10'),tm:window.__tm});", None, _TWZ + _TWZ),
        tws('워드식 표 ㉞ 위 표와 합치기(6bb9f0e · b5c8360) - 첫 표 t1 칸 메뉴에서는 꺼짐 · 바로 위 항목은 여기서 표 나누기',
            'await w(350);const b=(await msub(/위 표와 합치기/));const it=qa(\'.menu button\').map(x=>x.textContent.trim());const k=it.findIndex(t=>/위 표와 합치기/.test(t));return (b&&b.disabled&&/여기서 표 나누기/.test(it[k-1]||\'\'))||JSON.stringify({on:b&&!b.disabled,prev:it[k-1]});',
            'document.dispatchEvent(new KeyboardEvent(\'keydown\',{key:\'Escape\',bubbles:true}));await w(100);const c=cell(\'c11\');c.scrollIntoView({block:\'center\'});await w(250);const r=(c.querySelector(\'.pg-p\')||c).getBoundingClientRect();const x=r.left+5,y=r.top+r.height/2;return JSON.stringify([{method:\'Input.dispatchKeyEvent\',params:{type:\'rawKeyDown\',key:\'Escape\',code:\'Escape\',windowsVirtualKeyCode:27},wait:60},{method:\'Input.dispatchKeyEvent\',params:{type:\'keyUp\',key:\'Escape\',code:\'Escape\',windowsVirtualKeyCode:27},wait:120},...click(x,y),P(\'mousePressed\',x,y,{button:\'right\',buttons:2}),P(\'mouseReleased\',x,y,{button:\'right\'})]);'),
        tws('  (t1 바로 아래 붙은 2열 표(⑳ 에서 다시 만든 표) 칸 메뉴 → 꺼짐 · 열 수 다름)', 'await w(350);const b=(await msub(/위 표와 합치기/));return (b&&b.disabled)||\'켜짐\';', 'document.dispatchEvent(new KeyboardEvent(\'keydown\',{key:\'Escape\',bubbles:true}));await w(100);const nx=S.deck.blocks[S.deck.blocks.findIndex(b=>b.id===\'t1\')+1];const c=cell(nx.rows[0].cells[0].id);c.scrollIntoView({block:\'center\'});await w(250);const r=(c.querySelector(\'.pg-p\')||c).getBoundingClientRect();const x=r.left+5,y=r.top+r.height/2;return JSON.stringify([{method:\'Input.dispatchKeyEvent\',params:{type:\'rawKeyDown\',key:\'Escape\',code:\'Escape\',windowsVirtualKeyCode:27},wait:60},{method:\'Input.dispatchKeyEvent\',params:{type:\'keyUp\',key:\'Escape\',code:\'Escape\',windowsVirtualKeyCode:27},wait:120},...click(x,y),P(\'mousePressed\',x,y,{button:\'right\',buttons:2}),P(\'mouseReleased\',x,y,{button:\'right\'})]);'),
        tws('  (p0 누름으로 메뉴 닫기 → t1 행 2 칸 c20 글 줄 누름 → 속성 탭)', "await w(300);window.__tj0=S.deck.blocks.filter(b=>b.type===\'table\').length;window.__tjr=JSON.stringify(B(\'t1\').rows);return (S.cell&&S.cell.cid===\'c20\')||JSON.stringify(S.cell);",
            "const p0=q(\'#ed [data-id=p0]\');p0.scrollIntoView({block:\'center\'});await w(200);const a=p0.getBoundingClientRect();const L=[...click(a.left+5,a.top+a.height/2)];const c=cell(\'c20\');c.scrollIntoView({block:\'center\'});await w(250);const r=(c.querySelector(\'.pg-p\')||c).getBoundingClientRect();return JSON.stringify([...L,...click(r.left+5,r.top+r.height/2)]);"),
        tws('  (속성 [여기서 표 나누기] → t1 은 2행 · 사이 빈 문단 · 아래 새 표)', "await w(600);const i=S.deck.blocks.findIndex(b=>b.id===\'t1\');const nx=S.deck.blocks[i+2];window.__tjn=nx&&nx.id;return (S.deck.blocks[i+1].type===\'p\'&&nx&&nx.type===\'table\'&&B(\'t1\').rows.length===2)||JSON.stringify({next:nx&&nx.type,rows:B(\'t1\').rows.length,toast:(q(\'#toast\')||{}).textContent});", _TWBTN("#sp-props [data-pt-act=split-table]")),
        tws('  (아래 표의 칸 메뉴 → 위 표와 합치기 켜짐)',
            'await w(350);const b=(await msub(/위 표와 합치기/));return (b&&!b.disabled)||\'꺼짐\';',
            "const t=S.deck.blocks.find(b=>b.id===window.__tjn);document.dispatchEvent(new KeyboardEvent(\'keydown\',{key:\'Escape\',bubbles:true}));await w(100);const c=cell(t.rows[0].cells[0].id);c.scrollIntoView({block:\'center\'});await w(250);const r=(c.querySelector(\'.pg-p\')||c).getBoundingClientRect();const x=r.left+5,y=r.top+r.height/2;"
            "const L=[{method:\'Input.dispatchKeyEvent\',params:{type:\'rawKeyDown\',key:\'Escape\',code:\'Escape\',windowsVirtualKeyCode:27},wait:60},{method:\'Input.dispatchKeyEvent\',params:{type:\'keyUp\',key:\'Escape\',code:\'Escape\',windowsVirtualKeyCode:27},wait:120},...click(x,y),P(\'mousePressed\',x,y,{button:\'right\',buttons:2}),P(\'mouseReleased\',x,y,{button:\'right\'})];return JSON.stringify(L);"),
        tws('  (위 표와 합치기 누름)', "await w(700);return (JSON.stringify(B(\'t1\').rows)===window.__tjr&&S.deck.blocks.filter(b=>b.type===\'table\').length===window.__tj0)||JSON.stringify({rows:B(\'t1\').rows.length,n:S.deck.blocks.filter(b=>b.type===\'table\').length});", 'await w(150);const b=(await msub(/위 표와 합치기/));if(!b||b.disabled)return \'[]\';b.scrollIntoView({block:\'nearest\'});await w(100);const r=b.getBoundingClientRect();return JSON.stringify(click(r.left+10,r.top+r.height/2));'),
        tws('  (Ctrl+Z 두 번 → 나누기 전과 같음)', "await w(500);return (JSON.stringify(B(\'t1\').rows)===window.__tjr&&S.deck.blocks.filter(b=>b.type===\'table\').length===window.__tj0)||\'다름\';", None, _TWZ + _TWZ),
        tws('워드식 표 ㉟ 내용에 맞춤(1cc7032 · 877b159) - t1 칸 → 속성 [내용에 맞춤](열 너비 고르게 앞) → 표 너비 줄고 열 비율 바뀜 · 한 번 더 눌러도 같은 값',
            'const m=()=>JSON.stringify({w:B(\'t1\').width,c:B(\'t1\').cols});await w(300);const b=q(\'#sp-props [data-pt-act=fit]\');window.__f0=m();return (b&&/열 너비 고르게/.test((b.nextElementSibling||{}).textContent||\'\'))||\'단추 없음\';', 'document.dispatchEvent(new KeyboardEvent(\'keydown\',{key:\'Escape\',bubbles:true}));const p0=q(\'#ed [data-id=p0]\');p0.scrollIntoView({block:\'center\'});await w(200);const a=p0.getBoundingClientRect();const c=cell(\'c22\');c.scrollIntoView({block:\'center\'});await w(250);const r=(c.querySelector(\'.pg-p\')||c).getBoundingClientRect();return JSON.stringify([...click(a.left+5,a.top+a.height/2),...click(r.left+5,r.top+r.height/2)]);'),
        tws('  (누름)', 'const m=()=>JSON.stringify({w:B(\'t1\').width,c:B(\'t1\').cols});await w(600);window.__f1=m();const t=B(\'t1\');return (t.width>=10&&t.width<100&&window.__f1!==window.__f0)||window.__f1;', _TWBTN('#sp-props [data-pt-act=fit]')),
        tws('  (한 번 더 → 같은 값)', 'const m=()=>JSON.stringify({w:B(\'t1\').width,c:B(\'t1\').cols});await w(600);return m()===window.__f1||m();', _TWBTN('#sp-props [data-pt-act=fit]')),
        tws('  (Ctrl+Z 두 번 → 처음 · 확대 150% 로)', 'const m=()=>JSON.stringify({w:B(\'t1\').width,c:B(\'t1\').cols});await w(500);q(\'#selZoom\').value=\'1.5\';q(\'#selZoom\').dispatchEvent(new Event(\'change\'));await w(900);return m()===window.__f0||m();', None, _TWZ + _TWZ),
        tws('  (150% 에서 칸 누름)', 'await w(300);return true;', 'document.dispatchEvent(new KeyboardEvent(\'keydown\',{key:\'Escape\',bubbles:true}));const p0=q(\'#ed [data-id=p0]\');p0.scrollIntoView({block:\'center\'});await w(200);const a=p0.getBoundingClientRect();const c=cell(\'c22\');c.scrollIntoView({block:\'center\'});await w(250);const r=(c.querySelector(\'.pg-p\')||c).getBoundingClientRect();return JSON.stringify([...click(a.left+5,a.top+a.height/2),...click(r.left+5,r.top+r.height/2)]);'),
        tws('  (150% 에서 [내용에 맞춤] → 100% 때와 같은 값(배율과 무관) · 배율 그대로)', 'const m=()=>JSON.stringify({w:B(\'t1\').width,c:B(\'t1\').cols});await w(600);const z=getComputedStyle(q(\'#paper\')).zoom;q(\'#selZoom\').value=\'1\';q(\'#selZoom\').dispatchEvent(new Event(\'change\'));await w(700);return (m()===window.__f1&&z===\'1.5\')||JSON.stringify({m:m(),f1:window.__f1,z});', _TWBTN('#sp-props [data-pt-act=fit]')),
        tws('  (Ctrl+Z → 처음)', 'const m=()=>JSON.stringify({w:B(\'t1\').width,c:B(\'t1\').cols});await w(500);return m()===window.__f0||m();', None, _TWZ),
        tws('워드식 표 ㊱ 행 옮기기(297154c) - c20 에서 실제 키 Alt+Shift+↑ → r2 가 r1 자리로 · 커서 같은 칸', 'const rid=()=>B(\'t1\').rows.map(r=>r.id+(r.head?\'H\':\'\')).join();await w(400);window.__mr=rid();return true;', 'document.dispatchEvent(new KeyboardEvent(\'keydown\',{key:\'Escape\',bubbles:true}));const p0=q(\'#ed [data-id=p0]\');p0.scrollIntoView({block:\'center\'});await w(200);const a=p0.getBoundingClientRect();const c=cell(\'c20\');c.scrollIntoView({block:\'center\'});await w(250);const r=(c.querySelector(\'.pg-p\')||c).getBoundingClientRect();return JSON.stringify([...click(a.left+5,a.top+a.height/2),...click(r.left+5,r.top+r.height/2)]);'),
        tws('  (Alt+Shift+↑)', 'const rid=()=>B(\'t1\').rows.map(r=>r.id+(r.head?\'H\':\'\')).join();await w(450);const v=rid().split(\',\');return (v[1].startsWith(\'r2\')&&v[2].startsWith(\'r1\')&&fc()===\'c20\')||JSON.stringify({v,f:fc()});', None, KEY("ArrowUp", "ArrowUp", 38, 9)),
        tws('  (Alt+Shift+↑ 한 번 더 → 맨 위 · 머리글 표시는 맨 위 자리에 남음)', 'const rid=()=>B(\'t1\').rows.map(r=>r.id+(r.head?\'H\':\'\')).join();await w(450);const v=rid().split(\',\');return (v[0]===\'r2H\'&&v[1]===\'r0\')||JSON.stringify(v);', None, KEY("ArrowUp", "ArrowUp", 38, 9)),
        tws('  (Alt+Shift+↓ 두 번 → 처음 순서)', 'const rid=()=>B(\'t1\').rows.map(r=>r.id+(r.head?\'H\':\'\')).join();await w(500);return rid()===window.__mr||rid();', None, KEY("ArrowDown", "ArrowDown", 40, 9) + KEY("ArrowDown", "ArrowDown", 40, 9)),
        tws('  (메뉴 → 표 아래로 옮기기 켜짐 · 누르면 t1 이 다음 블록과 자리 바꿈 · Ctrl+Z 로 원래)', 'await w(350);const b=(await msub(/표 아래로 옮기기/));window.__mo=S.deck.blocks.map(b=>b.id).join();return (b&&!b.disabled)||\'꺼짐\';', 'document.dispatchEvent(new KeyboardEvent(\'keydown\',{key:\'Escape\',bubbles:true}));const p0=q(\'#ed [data-id=p0]\');p0.scrollIntoView({block:\'center\'});await w(200);const a=p0.getBoundingClientRect();const c=cell(\'c10\');c.scrollIntoView({block:\'center\'});await w(250);const r=(c.querySelector(\'.pg-p\')||c).getBoundingClientRect();return JSON.stringify([...click(a.left+5,a.top+a.height/2),...click(r.left+5,r.top+r.height/2),P(\'mousePressed\',r.left+5,r.top+r.height/2,{button:\'right\',buttons:2}),P(\'mouseReleased\',r.left+5,r.top+r.height/2,{button:\'right\'})]);'),
        tws('  (누름)', 'await w(500);const o=S.deck.blocks.map(b=>b.id);const i=o.indexOf(\'t1\');const was=window.__mo.split(\',\');return (o[i-1]===was[was.indexOf(\'t1\')+1])||o.join();', 'await w(150);const b=(await msub(/표 아래로 옮기기/));if(!b||b.disabled)return \'[]\';b.scrollIntoView({block:\'nearest\'});await w(100);const r=b.getBoundingClientRect();return JSON.stringify(click(r.left+10,r.top+r.height/2));'),
        tws('  (Ctrl+Z → 원래 블록 순서)', 'await w(500);return S.deck.blocks.map(b=>b.id).join()===window.__mo||\'다름\';', None, _TWZ),
        tws('워드식 표 ㊳ 떨어진 칸(b48ec57) - c00 누름 · Ctrl+c12 · Ctrl+c21 → 세 칸 · 표시', 'await w(350);window.__lv=null;return (csel()===\'c00,c12,c21\'&&qa(\'#ed .pg-csel\').length===3)||csel();', 'document.dispatchEvent(new KeyboardEvent(\'keydown\',{key:\'Escape\',bubbles:true}));await w(100);const T=tb(\'t1\');T.scrollIntoView({block:\'center\'});await w(250);const pt=(c)=>{const r=(cell(c).querySelector(\'.pg-p\')||cell(c)).getBoundingClientRect();return [r.left+5,r.top+r.height/2];};const [a0,a1]=pt(\'c00\'),[b0,b1]=pt(\'c12\'),[c0,c1]=pt(\'c21\');return JSON.stringify([...click(a0,a1),...click(b0,b1,{modifiers:2}),...click(c0,c1,{modifiers:2})]);'),
        tws('  (Delete → 고른 세 칸만 비움 · 이웃 c01·c11 그대로)', 'const v=()=>[\'c00\',\'c12\',\'c21\',\'c01\',\'c11\'].map(ctext);await w(400);const x=v();return (x[0]===\'\'&&x[1]===\'\'&&x[2]===\'\'&&!!x[3]&&!!x[4])||JSON.stringify(x);', None, KEY("Delete", "Delete", 46)),
        tws('  (Ctrl+Z → 돌아옴)', 'const v=()=>[\'c00\',\'c12\',\'c21\',\'c01\',\'c11\'].map(ctext);await w(400);const x=v();return (!!x[0]&&!!x[1])||JSON.stringify(x);', None, _TWZ),
        tws('  (다시 고름 → 고른 칸 오른쪽 클릭)', 'await w(350);window.__lr=B(\'t1\').rows.length;return (!!q(\'.menu\'))||\'메뉴 없음\';', 'document.dispatchEvent(new KeyboardEvent(\'keydown\',{key:\'Escape\',bubbles:true}));await w(100);const T=tb(\'t1\');T.scrollIntoView({block:\'center\'});await w(250);const pt=(c)=>{const r=(cell(c).querySelector(\'.pg-p\')||cell(c)).getBoundingClientRect();return [r.left+5,r.top+r.height/2];};const [a0,a1]=pt(\'c00\'),[b0,b1]=pt(\'c12\'),[c0,c1]=pt(\'c21\');const b=cell(\'c21\').getBoundingClientRect();return JSON.stringify([...click(a0,a1),...click(b0,b1,{modifiers:2}),...click(c0,c1,{modifiers:2}),P(\'mousePressed\',b.left+10,b.top+b.height/2,{button:\'right\',buttons:2}),P(\'mouseReleased\',b.left+10,b.top+b.height/2,{button:\'right\'})]);'),
        tws('  (위에 행 넣기 → 한 줄만(떨어진 선택은 줄 수를 세지 않음) · Ctrl+Z)', 'await w(500);const n=B(\'t1\').rows.length;return n===window.__lr+1||JSON.stringify({n,was:window.__lr});', 'await w(150);const b=qa(\'.menu button\').find(x=>/위에 행 넣기/.test(x.textContent));if(!b)return \'[]\';const r=b.getBoundingClientRect();return JSON.stringify(click(r.left+10,r.top+r.height/2));'),
        tws('  (Ctrl+Z)', 'await w(400);return B(\'t1\').rows.length===window.__lr||B(\'t1\').rows.length;', None, _TWZ),
        tws('워드식 표 ㊴ 표 들여쓰기 - c11 누름 → 속성 [들여쓰기(mm)] 칸', 'await w(400);return !!q(\'#sp-props [data-ptn=indent]\')||\'칸 없음\';', 'document.dispatchEvent(new KeyboardEvent(\'keydown\',{key:\'Escape\',bubbles:true}));await w(100);const T=tb(\'t1\');T.scrollIntoView({block:\'center\'});await w(250);const r=(cell(\'c11\').querySelector(\'.pg-p\')||cell(\'c11\')).getBoundingClientRect();return JSON.stringify(click(r.left+5,r.top+r.height/2));'),
        tws('  (15 입력 · ㊴(b48ec57) - c11 → 속성 [들여쓰기(mm)] 15 입력 → indent 15 · 화면 marginLeft 15mm', 'await w(500);const t=B(\'t1\'),T=tb(\'t1\');return (t.indent===15&&T.style.marginLeft===\'15mm\')||JSON.stringify({i:t.indent,ml:T.style.marginLeft});', 'const i=q(\'#sp-props [data-ptn=indent]\');if(!i)return \'[]\';i.scrollIntoView({block:\'center\'});await w(150);const r=i.getBoundingClientRect();return JSON.stringify(click(r.left+r.width/2,r.top+r.height/2));', KEY("a", "KeyA", 65, 2) + INS("15") + KEY("Enter", "Enter", 13)),
        tws('  (Ctrl+Z → 필드 없음)', 'await w(400);return (B(\'t1\').indent===undefined&&!tb(\'t1\').style.marginLeft)||JSON.stringify(B(\'t1\').indent);', None, _TWZ),
        tws('워드식 표 ㊵ 칸마다 여백(57e396d) - c11 누름 → 속성 [칸 여백(mm)] 칸(비어 있음 = 표와 같게)', "await w(400);const i=q('#sp-props [data-ptn=cellpad]');return (!!i&&i.value==='')||(i?i.value:'칸 없음');", "document.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true}));await w(100);const T=tb('t1');T.scrollIntoView({block:'center'});await w(250);const pt=(c)=>{const r=(cell(c).querySelector('.pg-p')||cell(c)).getBoundingClientRect();return [r.left+5,r.top+r.height/2];};const [a0,a1]=pt('c11');return JSON.stringify(click(a0,a1));"),
        tws('  (4 입력 → c11 만 pad 4 · 화면 4mm · 이웃 c12 는 필드 없음 · 표 여백)', "const pm=(c)=>{for(const r of B('t1').rows)for(const x of r.cells)if(x.id===c)return x.pad;};const pc=(c)=>Math.round(parseFloat(getComputedStyle(cell(c)).paddingLeft)/3.7795*10)/10;await w(500);return (pm('c11')===4&&pc('c11')===4&&pm('c12')===undefined&&pc('c12')<3)||JSON.stringify({m:[pm('c11'),pm('c12')],c:[pc('c11'),pc('c12')]});", "const i=q('#sp-props [data-ptn=cellpad]');if(!i)return '[]';i.scrollIntoView({block:'center'});await w(150);const r=i.getBoundingClientRect();return JSON.stringify(click(r.left+r.width/2,r.top+r.height/2));", KEY("a", "KeyA", 65, 2) + INS("4") + KEY("Enter", "Enter", 13)),
        tws('  (떨어진 칸 c00 · Ctrl+c12 → 두 칸 고름)', "await w(400);return csel()==='c00,c12'||csel();", "document.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true}));await w(100);const T=tb('t1');T.scrollIntoView({block:'center'});await w(250);const pt=(c)=>{const r=(cell(c).querySelector('.pg-p')||cell(c)).getBoundingClientRect();return [r.left+5,r.top+r.height/2];};const [a0,a1]=pt('c00'),[b0,b1]=pt('c12');return JSON.stringify([...click(a0,a1),...click(b0,b1,{modifiers:2})]);"),
        tws('  (입력 칸 3 → 두 칸만 3 · c11 4 그대로 · c01 없음)', "const pm=(c)=>{for(const r of B('t1').rows)for(const x of r.cells)if(x.id===c)return x.pad;};const pc=(c)=>Math.round(parseFloat(getComputedStyle(cell(c)).paddingLeft)/3.7795*10)/10;await w(500);return (pm('c00')===3&&pm('c12')===3&&pm('c11')===4&&pm('c01')===undefined&&pc('c12')===3)||JSON.stringify([pm('c00'),pm('c12'),pm('c11'),pm('c01')]);", "const i=q('#sp-props [data-ptn=cellpad]');if(!i)return '[]';i.scrollIntoView({block:'center'});await w(150);const r=i.getBoundingClientRect();return JSON.stringify(click(r.left+r.width/2,r.top+r.height/2));", KEY("a", "KeyA", 65, 2) + INS("3") + KEY("Enter", "Enter", 13)),
        tws('  (비우기 → 두 칸 필드 지움 = 표 여백)', "const pm=(c)=>{for(const r of B('t1').rows)for(const x of r.cells)if(x.id===c)return x.pad;};const pc=(c)=>Math.round(parseFloat(getComputedStyle(cell(c)).paddingLeft)/3.7795*10)/10;await w(500);return (pm('c00')===undefined&&pm('c12')===undefined&&pm('c11')===4)||JSON.stringify([pm('c00'),pm('c12'),pm('c11')]);", "const i=q('#sp-props [data-ptn=cellpad]');if(!i)return '[]';i.scrollIntoView({block:'center'});await w(150);const r=i.getBoundingClientRect();return JSON.stringify(click(r.left+r.width/2,r.top+r.height/2));", KEY("a", "KeyA", 65, 2) + KEY("Delete", "Delete", 46) + KEY("Enter", "Enter", 13)),
        tws('  (Ctrl+Z 세 번 → 3 · 없음 · c11 도 없음)', "const pm=(c)=>{for(const r of B('t1').rows)for(const x of r.cells)if(x.id===c)return x.pad;};const pc=(c)=>Math.round(parseFloat(getComputedStyle(cell(c)).paddingLeft)/3.7795*10)/10;await w(500);return (['c00','c12','c11'].every(c=>pm(c)===undefined))||JSON.stringify([pm('c00'),pm('c12'),pm('c11')]);", None, _TWZ + _TWZ + _TWZ),
        *cellmix_steps(),
        tws('워드식 표 ㊶ 공용 메뉴 키(6c89ade) - c11 오른쪽 클릭 → 메뉴 · 짚은 것 없음', "const ms=()=>{const m=q('.menu');const kb=m&&m.querySelector('button.kb');return {open:!!m,kb:kb?kb.textContent.trim():null,back:!!(m&&m.querySelector('button[data-back]'))};};await w(350);const s=ms();return (s.open&&s.kb===null)||JSON.stringify(s);", "document.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true}));await w(100);const T=tb('t1');T.scrollIntoView({block:'center'});await w(250);const r=(cell('c11').querySelector('.pg-p')||cell('c11')).getBoundingClientRect();return JSON.stringify([...click(r.left+5,r.top+r.height/2),P('mousePressed',r.left+5,r.top+r.height/2,{button:'right',buttons:2}),P('mouseReleased',r.left+5,r.top+r.height/2,{button:'right'})]);"),
        tws("  (↓ → 첫 항목 '위에 행 넣기' 짚음 · ↑ 두 번 → 끝에서 돌아 마지막 앞)", "const ms=()=>{const m=q('.menu');const kb=m&&m.querySelector('button.kb');return {open:!!m,kb:kb?kb.textContent.trim():null,back:!!(m&&m.querySelector('button[data-back]'))};};await w(300);const s=ms();return (s.kb===window.__k2)||JSON.stringify({s,want:window.__k2});", "const bs=[...q('.menu').querySelectorAll('button[data-i]:not(:disabled)')];window.__k2=bs[bs.length-2].textContent.trim();return '[]';", KEY("ArrowDown", "ArrowDown", 40) + KEY("ArrowUp", "ArrowUp", 38) + KEY("ArrowUp", "ArrowUp", 38)),
        tws("  (End → 마지막 '새 댓글' · ↑ → '표' 묶음(0.26.0) · → → 하위 열림 · 첫 항목 짚음 · ‹ 돌아가기 있음)", "const ms=()=>{const m=q('.menu');const kb=m&&m.querySelector('button.kb');return {open:!!m,kb:kb?kb.textContent.trim():null,back:!!(m&&m.querySelector('button[data-back]'))};};await w(350);const s=ms();return (s.back&&!!s.kb&&!/^‹/.test(s.kb))||JSON.stringify(s);", None, KEY("End", "End", 35) + KEY("ArrowUp", "ArrowUp", 38) + KEY("ArrowRight", "ArrowRight", 39)),
        tws("  (← → 바깥 메뉴 · 나온 '표' 묶음을 짚음)", "const ms=()=>{const m=q('.menu');const kb=m&&m.querySelector('button.kb');return {open:!!m,kb:kb?kb.textContent.trim():null,back:!!(m&&m.querySelector('button[data-back]'))};};await w(350);const s=ms();return (!s.back&&/^표/.test(s.kb||''))||JSON.stringify(s);", None, KEY("ArrowLeft", "ArrowLeft", 37)),
        tws("  (Home · Enter → '위에 행 넣기' 실행 · 메뉴 닫힘 · 행 +1 · 커서 c11)", "const ms=()=>{const m=q('.menu');const kb=m&&m.querySelector('button.kb');return {open:!!m,kb:kb?kb.textContent.trim():null,back:!!(m&&m.querySelector('button[data-back]'))};};await w(450);const s=ms();const f1=fc();return (!s.open&&B('t1').rows.length===window.__r0+1&&f1==='c11')||JSON.stringify({s,n:B('t1').rows.length,r0:window.__r0,f1});", "window.__r0=B('t1').rows.length;return '[]';", KEY("Home", "Home", 36) + KEY("Enter", "Enter", 13)),
        tws('  (Ctrl+Z → 행 수 처음)', "await w(400);return B('t1').rows.length===window.__r0||B('t1').rows.length;", None, _TWZ),
        tws('  (메뉴 없을 때 c11 에서 ↓ → 아래 칸 c21 - 전과 같음)', "await w(350);const f1=fc();return f1==='c21'||f1;", "document.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true}));await w(100);const r=(cell('c11').querySelector('.pg-p')||cell('c11')).getBoundingClientRect();return JSON.stringify(click(r.left+5,r.top+r.height/2));", KEY("ArrowDown", "ArrowDown", 40)),
        tws("워드식 표 ㉛ 저장됨", "await until(()=>!S.dirty&&!S.saving,10000);await w(400);return q('#status').textContent==='저장됨'||q('#status').textContent;"),
    ]


# 개체 안내선·붙음(bundle65 · 2e974b9 - 공용 attach guides · box · showGuides) - 실제 마우스
GUIDE_STEPS = [
 {
  "name": "개체 안내선 ①(bundle65 · 공용 attach guides) - gx1 누름",
  "js": "const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s); await until(()=>window.NexaPageEditor&&NexaPageEditor.S.deck,8000); await w(300); const E=NexaPageEditor, S=E.S; const O=(id)=>(S.deck.objects||[]).find(o=>o.id===id); const oel=(id)=>q('#objs .pg-obj[data-id=\"'+id+'\"], #objsBack .pg-obj[data-id=\"'+id+'\"]'); const kmm=()=>{const d=document.createElement('div'); d.style.width='100mm'; q('#paper').appendChild(d); const v=d.getBoundingClientRect().width/100; d.remove(); return v;}; const PB=(id)=>{const r=oel(id).getBoundingClientRect(), p=q('#paper').getBoundingClientRect(), k=kmm(); return {x:(r.left-p.left)/k, y:(r.top-p.top)/k, w:r.width/k, h:r.height/k};}; const gl=()=>[...document.querySelectorAll('#paper > .nx-guide')].map(g=>g.style.width==='0px'?'v':'h').sort().join(''); const P=(type,X,Y,o)=>({method:'Input.dispatchMouseEvent',params:Object.assign({type,x:Math.round(X),y:Math.round(Y),button:type==='mouseMoved'?'none':'left',buttons:0,clickCount:1,modifiers:0},o||{}),wait:30}); const click=(X,Y,o)=>[P('mouseMoved',X,Y,o),P('mousePressed',X,Y,Object.assign({buttons:1},o||{})),P('mouseReleased',X,Y,o)]; const octr=(id)=>{const r=oel(id).getBoundingClientRect(); return [r.left+r.width/2, r.top+r.height/2];}; const drg=(X,Y,dx,dy,mm)=>{ const X2=X+dx, Y2=Y+dy; window.__rel=[X2,Y2]; window.__gs=[]; window.__gm=()=>setTimeout(()=>window.__gs.push(gl()),0); window.addEventListener('pointermove',window.__gm,true); const o=(i)=>({buttons:1,modifiers:(i>=4?(mm||0):0)}); return [P('mouseMoved',X,Y),P('mousePressed',X,Y,{buttons:1}),...[1,2,3,4,5,6,7,8].map(i=>P('mouseMoved',X+dx*i/8,Y+dy*i/8,o(i))),Object.assign(P('mouseMoved',X2,Y2,o(8)),{wait:150})]; }; await w(300); return (E.OBJ?true:true);",
  "cdpJs": "const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s); await until(()=>window.NexaPageEditor&&NexaPageEditor.S.deck,8000); await w(300); const E=NexaPageEditor, S=E.S; const O=(id)=>(S.deck.objects||[]).find(o=>o.id===id); const oel=(id)=>q('#objs .pg-obj[data-id=\"'+id+'\"], #objsBack .pg-obj[data-id=\"'+id+'\"]'); const kmm=()=>{const d=document.createElement('div'); d.style.width='100mm'; q('#paper').appendChild(d); const v=d.getBoundingClientRect().width/100; d.remove(); return v;}; const PB=(id)=>{const r=oel(id).getBoundingClientRect(), p=q('#paper').getBoundingClientRect(), k=kmm(); return {x:(r.left-p.left)/k, y:(r.top-p.top)/k, w:r.width/k, h:r.height/k};}; const gl=()=>[...document.querySelectorAll('#paper > .nx-guide')].map(g=>g.style.width==='0px'?'v':'h').sort().join(''); const P=(type,X,Y,o)=>({method:'Input.dispatchMouseEvent',params:Object.assign({type,x:Math.round(X),y:Math.round(Y),button:type==='mouseMoved'?'none':'left',buttons:0,clickCount:1,modifiers:0},o||{}),wait:30}); const click=(X,Y,o)=>[P('mouseMoved',X,Y,o),P('mousePressed',X,Y,Object.assign({buttons:1},o||{})),P('mouseReleased',X,Y,o)]; const octr=(id)=>{const r=oel(id).getBoundingClientRect(); return [r.left+r.width/2, r.top+r.height/2];}; const drg=(X,Y,dx,dy,mm)=>{ const X2=X+dx, Y2=Y+dy; window.__rel=[X2,Y2]; window.__gs=[]; window.__gm=()=>setTimeout(()=>window.__gs.push(gl()),0); window.addEventListener('pointermove',window.__gm,true); const o=(i)=>({buttons:1,modifiers:(i>=4?(mm||0):0)}); return [P('mouseMoved',X,Y),P('mousePressed',X,Y,{buttons:1}),...[1,2,3,4,5,6,7,8].map(i=>P('mouseMoved',X+dx*i/8,Y+dy*i/8,o(i))),Object.assign(P('mouseMoved',X2,Y2,o(8)),{wait:150})]; }; const [X,Y]=octr('gx1'); return JSON.stringify(click(X,Y));"
 },
 {
  "name": "  (gx1 왼쪽을 gx2 왼쪽 +0.7mm 로 끄는 중 → 세로 안내선 하나 · 왼쪽이 붙음(종이 기준 ±0.15mm))",
  "js": "const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s); await until(()=>window.NexaPageEditor&&NexaPageEditor.S.deck,8000); await w(300); const E=NexaPageEditor, S=E.S; const O=(id)=>(S.deck.objects||[]).find(o=>o.id===id); const oel=(id)=>q('#objs .pg-obj[data-id=\"'+id+'\"], #objsBack .pg-obj[data-id=\"'+id+'\"]'); const kmm=()=>{const d=document.createElement('div'); d.style.width='100mm'; q('#paper').appendChild(d); const v=d.getBoundingClientRect().width/100; d.remove(); return v;}; const PB=(id)=>{const r=oel(id).getBoundingClientRect(), p=q('#paper').getBoundingClientRect(), k=kmm(); return {x:(r.left-p.left)/k, y:(r.top-p.top)/k, w:r.width/k, h:r.height/k};}; const gl=()=>[...document.querySelectorAll('#paper > .nx-guide')].map(g=>g.style.width==='0px'?'v':'h').sort().join(''); const P=(type,X,Y,o)=>({method:'Input.dispatchMouseEvent',params:Object.assign({type,x:Math.round(X),y:Math.round(Y),button:type==='mouseMoved'?'none':'left',buttons:0,clickCount:1,modifiers:0},o||{}),wait:30}); const click=(X,Y,o)=>[P('mouseMoved',X,Y,o),P('mousePressed',X,Y,Object.assign({buttons:1},o||{})),P('mouseReleased',X,Y,o)]; const octr=(id)=>{const r=oel(id).getBoundingClientRect(); return [r.left+r.width/2, r.top+r.height/2];}; const drg=(X,Y,dx,dy,mm)=>{ const X2=X+dx, Y2=Y+dy; window.__rel=[X2,Y2]; window.__gs=[]; window.__gm=()=>setTimeout(()=>window.__gs.push(gl()),0); window.addEventListener('pointermove',window.__gm,true); const o=(i)=>({buttons:1,modifiers:(i>=4?(mm||0):0)}); return [P('mouseMoved',X,Y),P('mousePressed',X,Y,{buttons:1}),...[1,2,3,4,5,6,7,8].map(i=>P('mouseMoved',X+dx*i/8,Y+dy*i/8,o(i))),Object.assign(P('mouseMoved',X2,Y2,o(8)),{wait:150})]; }; await w(300); const a=PB('gx1'), b=PB('gx2'); return ((window.__gs||[]).slice(-1)[0]==='v'&&Math.abs(a.x-b.x)<0.15)||JSON.stringify({g:(window.__gs||[]).slice(-1)[0],a:a.x,b:b.x});",
  "cdpJs": "const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s); await until(()=>window.NexaPageEditor&&NexaPageEditor.S.deck,8000); await w(300); const E=NexaPageEditor, S=E.S; const O=(id)=>(S.deck.objects||[]).find(o=>o.id===id); const oel=(id)=>q('#objs .pg-obj[data-id=\"'+id+'\"], #objsBack .pg-obj[data-id=\"'+id+'\"]'); const kmm=()=>{const d=document.createElement('div'); d.style.width='100mm'; q('#paper').appendChild(d); const v=d.getBoundingClientRect().width/100; d.remove(); return v;}; const PB=(id)=>{const r=oel(id).getBoundingClientRect(), p=q('#paper').getBoundingClientRect(), k=kmm(); return {x:(r.left-p.left)/k, y:(r.top-p.top)/k, w:r.width/k, h:r.height/k};}; const gl=()=>[...document.querySelectorAll('#paper > .nx-guide')].map(g=>g.style.width==='0px'?'v':'h').sort().join(''); const P=(type,X,Y,o)=>({method:'Input.dispatchMouseEvent',params:Object.assign({type,x:Math.round(X),y:Math.round(Y),button:type==='mouseMoved'?'none':'left',buttons:0,clickCount:1,modifiers:0},o||{}),wait:30}); const click=(X,Y,o)=>[P('mouseMoved',X,Y,o),P('mousePressed',X,Y,Object.assign({buttons:1},o||{})),P('mouseReleased',X,Y,o)]; const octr=(id)=>{const r=oel(id).getBoundingClientRect(); return [r.left+r.width/2, r.top+r.height/2];}; const drg=(X,Y,dx,dy,mm)=>{ const X2=X+dx, Y2=Y+dy; window.__rel=[X2,Y2]; window.__gs=[]; window.__gm=()=>setTimeout(()=>window.__gs.push(gl()),0); window.addEventListener('pointermove',window.__gm,true); const o=(i)=>({buttons:1,modifiers:(i>=4?(mm||0):0)}); return [P('mouseMoved',X,Y),P('mousePressed',X,Y,{buttons:1}),...[1,2,3,4,5,6,7,8].map(i=>P('mouseMoved',X+dx*i/8,Y+dy*i/8,o(i))),Object.assign(P('mouseMoved',X2,Y2,o(8)),{wait:150})]; }; const k=kmm(), a=PB('gx1'), b=PB('gx2'); const [X,Y]=octr('gx1'); return JSON.stringify(drg(X,Y,Math.round((b.x-a.x+0.7)*k),0,0));"
 },
 {
  "name": "  (놓기 → 안내선이 남지 않음 · 모형 x 가 gx2 와 같음 - 가로는 모형 값으로 잼(7c4a88b))",
  "js": "const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s); await until(()=>window.NexaPageEditor&&NexaPageEditor.S.deck,8000); await w(300); const E=NexaPageEditor, S=E.S; const O=(id)=>(S.deck.objects||[]).find(o=>o.id===id); const oel=(id)=>q('#objs .pg-obj[data-id=\"'+id+'\"], #objsBack .pg-obj[data-id=\"'+id+'\"]'); const kmm=()=>{const d=document.createElement('div'); d.style.width='100mm'; q('#paper').appendChild(d); const v=d.getBoundingClientRect().width/100; d.remove(); return v;}; const PB=(id)=>{const r=oel(id).getBoundingClientRect(), p=q('#paper').getBoundingClientRect(), k=kmm(); return {x:(r.left-p.left)/k, y:(r.top-p.top)/k, w:r.width/k, h:r.height/k};}; const gl=()=>[...document.querySelectorAll('#paper > .nx-guide')].map(g=>g.style.width==='0px'?'v':'h').sort().join(''); const P=(type,X,Y,o)=>({method:'Input.dispatchMouseEvent',params:Object.assign({type,x:Math.round(X),y:Math.round(Y),button:type==='mouseMoved'?'none':'left',buttons:0,clickCount:1,modifiers:0},o||{}),wait:30}); const click=(X,Y,o)=>[P('mouseMoved',X,Y,o),P('mousePressed',X,Y,Object.assign({buttons:1},o||{})),P('mouseReleased',X,Y,o)]; const octr=(id)=>{const r=oel(id).getBoundingClientRect(); return [r.left+r.width/2, r.top+r.height/2];}; const drg=(X,Y,dx,dy,mm)=>{ const X2=X+dx, Y2=Y+dy; window.__rel=[X2,Y2]; window.__gs=[]; window.__gm=()=>setTimeout(()=>window.__gs.push(gl()),0); window.addEventListener('pointermove',window.__gm,true); const o=(i)=>({buttons:1,modifiers:(i>=4?(mm||0):0)}); return [P('mouseMoved',X,Y),P('mousePressed',X,Y,{buttons:1}),...[1,2,3,4,5,6,7,8].map(i=>P('mouseMoved',X+dx*i/8,Y+dy*i/8,o(i))),Object.assign(P('mouseMoved',X2,Y2,o(8)),{wait:150})]; }; await w(400); return (q('#paper > .nx-guide')===null&&O('gx1').x===O('gx2').x)||JSON.stringify({n:document.querySelectorAll('#paper > .nx-guide').length,a:O('gx1').x,b:O('gx2').x});",
  "cdpJs": "const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s); await until(()=>window.NexaPageEditor&&NexaPageEditor.S.deck,8000); await w(300); const E=NexaPageEditor, S=E.S; const O=(id)=>(S.deck.objects||[]).find(o=>o.id===id); const oel=(id)=>q('#objs .pg-obj[data-id=\"'+id+'\"], #objsBack .pg-obj[data-id=\"'+id+'\"]'); const kmm=()=>{const d=document.createElement('div'); d.style.width='100mm'; q('#paper').appendChild(d); const v=d.getBoundingClientRect().width/100; d.remove(); return v;}; const PB=(id)=>{const r=oel(id).getBoundingClientRect(), p=q('#paper').getBoundingClientRect(), k=kmm(); return {x:(r.left-p.left)/k, y:(r.top-p.top)/k, w:r.width/k, h:r.height/k};}; const gl=()=>[...document.querySelectorAll('#paper > .nx-guide')].map(g=>g.style.width==='0px'?'v':'h').sort().join(''); const P=(type,X,Y,o)=>({method:'Input.dispatchMouseEvent',params:Object.assign({type,x:Math.round(X),y:Math.round(Y),button:type==='mouseMoved'?'none':'left',buttons:0,clickCount:1,modifiers:0},o||{}),wait:30}); const click=(X,Y,o)=>[P('mouseMoved',X,Y,o),P('mousePressed',X,Y,Object.assign({buttons:1},o||{})),P('mouseReleased',X,Y,o)]; const octr=(id)=>{const r=oel(id).getBoundingClientRect(); return [r.left+r.width/2, r.top+r.height/2];}; const drg=(X,Y,dx,dy,mm)=>{ const X2=X+dx, Y2=Y+dy; window.__rel=[X2,Y2]; window.__gs=[]; window.__gm=()=>setTimeout(()=>window.__gs.push(gl()),0); window.addEventListener('pointermove',window.__gm,true); const o=(i)=>({buttons:1,modifiers:(i>=4?(mm||0):0)}); return [P('mouseMoved',X,Y),P('mousePressed',X,Y,{buttons:1}),...[1,2,3,4,5,6,7,8].map(i=>P('mouseMoved',X+dx*i/8,Y+dy*i/8,o(i))),Object.assign(P('mouseMoved',X2,Y2,o(8)),{wait:150})]; }; window.removeEventListener('pointermove',window.__gm,true); const [X,Y]=window.__rel; return JSON.stringify([P('mouseReleased',X,Y)]);"
 },
 {
  "name": "  (허용 범위 밖 +4mm → 안내선 없음 · 끈 만큼)",
  "js": "const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s); await until(()=>window.NexaPageEditor&&NexaPageEditor.S.deck,8000); await w(300); const E=NexaPageEditor, S=E.S; const O=(id)=>(S.deck.objects||[]).find(o=>o.id===id); const oel=(id)=>q('#objs .pg-obj[data-id=\"'+id+'\"], #objsBack .pg-obj[data-id=\"'+id+'\"]'); const kmm=()=>{const d=document.createElement('div'); d.style.width='100mm'; q('#paper').appendChild(d); const v=d.getBoundingClientRect().width/100; d.remove(); return v;}; const PB=(id)=>{const r=oel(id).getBoundingClientRect(), p=q('#paper').getBoundingClientRect(), k=kmm(); return {x:(r.left-p.left)/k, y:(r.top-p.top)/k, w:r.width/k, h:r.height/k};}; const gl=()=>[...document.querySelectorAll('#paper > .nx-guide')].map(g=>g.style.width==='0px'?'v':'h').sort().join(''); const P=(type,X,Y,o)=>({method:'Input.dispatchMouseEvent',params:Object.assign({type,x:Math.round(X),y:Math.round(Y),button:type==='mouseMoved'?'none':'left',buttons:0,clickCount:1,modifiers:0},o||{}),wait:30}); const click=(X,Y,o)=>[P('mouseMoved',X,Y,o),P('mousePressed',X,Y,Object.assign({buttons:1},o||{})),P('mouseReleased',X,Y,o)]; const octr=(id)=>{const r=oel(id).getBoundingClientRect(); return [r.left+r.width/2, r.top+r.height/2];}; const drg=(X,Y,dx,dy,mm)=>{ const X2=X+dx, Y2=Y+dy; window.__rel=[X2,Y2]; window.__gs=[]; window.__gm=()=>setTimeout(()=>window.__gs.push(gl()),0); window.addEventListener('pointermove',window.__gm,true); const o=(i)=>({buttons:1,modifiers:(i>=4?(mm||0):0)}); return [P('mouseMoved',X,Y),P('mousePressed',X,Y,{buttons:1}),...[1,2,3,4,5,6,7,8].map(i=>P('mouseMoved',X+dx*i/8,Y+dy*i/8,o(i))),Object.assign(P('mouseMoved',X2,Y2,o(8)),{wait:150})]; }; await w(300); const a=PB('gx1'), b=PB('gx2'); return ((window.__gs||[]).slice(-1)[0]===''&&Math.abs(a.x-b.x-4)<0.5)||JSON.stringify({g:(window.__gs||[]).slice(-1)[0],d:a.x-b.x});",
  "cdpJs": "const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s); await until(()=>window.NexaPageEditor&&NexaPageEditor.S.deck,8000); await w(300); const E=NexaPageEditor, S=E.S; const O=(id)=>(S.deck.objects||[]).find(o=>o.id===id); const oel=(id)=>q('#objs .pg-obj[data-id=\"'+id+'\"], #objsBack .pg-obj[data-id=\"'+id+'\"]'); const kmm=()=>{const d=document.createElement('div'); d.style.width='100mm'; q('#paper').appendChild(d); const v=d.getBoundingClientRect().width/100; d.remove(); return v;}; const PB=(id)=>{const r=oel(id).getBoundingClientRect(), p=q('#paper').getBoundingClientRect(), k=kmm(); return {x:(r.left-p.left)/k, y:(r.top-p.top)/k, w:r.width/k, h:r.height/k};}; const gl=()=>[...document.querySelectorAll('#paper > .nx-guide')].map(g=>g.style.width==='0px'?'v':'h').sort().join(''); const P=(type,X,Y,o)=>({method:'Input.dispatchMouseEvent',params:Object.assign({type,x:Math.round(X),y:Math.round(Y),button:type==='mouseMoved'?'none':'left',buttons:0,clickCount:1,modifiers:0},o||{}),wait:30}); const click=(X,Y,o)=>[P('mouseMoved',X,Y,o),P('mousePressed',X,Y,Object.assign({buttons:1},o||{})),P('mouseReleased',X,Y,o)]; const octr=(id)=>{const r=oel(id).getBoundingClientRect(); return [r.left+r.width/2, r.top+r.height/2];}; const drg=(X,Y,dx,dy,mm)=>{ const X2=X+dx, Y2=Y+dy; window.__rel=[X2,Y2]; window.__gs=[]; window.__gm=()=>setTimeout(()=>window.__gs.push(gl()),0); window.addEventListener('pointermove',window.__gm,true); const o=(i)=>({buttons:1,modifiers:(i>=4?(mm||0):0)}); return [P('mouseMoved',X,Y),P('mousePressed',X,Y,{buttons:1}),...[1,2,3,4,5,6,7,8].map(i=>P('mouseMoved',X+dx*i/8,Y+dy*i/8,o(i))),Object.assign(P('mouseMoved',X2,Y2,o(8)),{wait:150})]; }; const k=kmm(), a=PB('gx1'), b=PB('gx2'); const [X,Y]=octr('gx1'); return JSON.stringify(drg(X,Y,Math.round((b.x-a.x+4)*k),0,0));"
 },
 {
  "name": "  (놓기 · Ctrl+Z 두 번 → 처음 자리 20 - 다음 끌기가 끌기 시작 기준(3px)을 넘게)",
  "js": "const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s); await until(()=>window.NexaPageEditor&&NexaPageEditor.S.deck,8000); await w(300); const E=NexaPageEditor, S=E.S; const O=(id)=>(S.deck.objects||[]).find(o=>o.id===id); const oel=(id)=>q('#objs .pg-obj[data-id=\"'+id+'\"], #objsBack .pg-obj[data-id=\"'+id+'\"]'); const kmm=()=>{const d=document.createElement('div'); d.style.width='100mm'; q('#paper').appendChild(d); const v=d.getBoundingClientRect().width/100; d.remove(); return v;}; const PB=(id)=>{const r=oel(id).getBoundingClientRect(), p=q('#paper').getBoundingClientRect(), k=kmm(); return {x:(r.left-p.left)/k, y:(r.top-p.top)/k, w:r.width/k, h:r.height/k};}; const gl=()=>[...document.querySelectorAll('#paper > .nx-guide')].map(g=>g.style.width==='0px'?'v':'h').sort().join(''); const P=(type,X,Y,o)=>({method:'Input.dispatchMouseEvent',params:Object.assign({type,x:Math.round(X),y:Math.round(Y),button:type==='mouseMoved'?'none':'left',buttons:0,clickCount:1,modifiers:0},o||{}),wait:30}); const click=(X,Y,o)=>[P('mouseMoved',X,Y,o),P('mousePressed',X,Y,Object.assign({buttons:1},o||{})),P('mouseReleased',X,Y,o)]; const octr=(id)=>{const r=oel(id).getBoundingClientRect(); return [r.left+r.width/2, r.top+r.height/2];}; const drg=(X,Y,dx,dy,mm)=>{ const X2=X+dx, Y2=Y+dy; window.__rel=[X2,Y2]; window.__gs=[]; window.__gm=()=>setTimeout(()=>window.__gs.push(gl()),0); window.addEventListener('pointermove',window.__gm,true); const o=(i)=>({buttons:1,modifiers:(i>=4?(mm||0):0)}); return [P('mouseMoved',X,Y),P('mousePressed',X,Y,{buttons:1}),...[1,2,3,4,5,6,7,8].map(i=>P('mouseMoved',X+dx*i/8,Y+dy*i/8,o(i))),Object.assign(P('mouseMoved',X2,Y2,o(8)),{wait:150})]; }; await w(400); return (q('#paper > .nx-guide')===null&&O('gx1').x===20)||O('gx1').x;",
  "cdpJs": "const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s); await until(()=>window.NexaPageEditor&&NexaPageEditor.S.deck,8000); await w(300); const E=NexaPageEditor, S=E.S; const O=(id)=>(S.deck.objects||[]).find(o=>o.id===id); const oel=(id)=>q('#objs .pg-obj[data-id=\"'+id+'\"], #objsBack .pg-obj[data-id=\"'+id+'\"]'); const kmm=()=>{const d=document.createElement('div'); d.style.width='100mm'; q('#paper').appendChild(d); const v=d.getBoundingClientRect().width/100; d.remove(); return v;}; const PB=(id)=>{const r=oel(id).getBoundingClientRect(), p=q('#paper').getBoundingClientRect(), k=kmm(); return {x:(r.left-p.left)/k, y:(r.top-p.top)/k, w:r.width/k, h:r.height/k};}; const gl=()=>[...document.querySelectorAll('#paper > .nx-guide')].map(g=>g.style.width==='0px'?'v':'h').sort().join(''); const P=(type,X,Y,o)=>({method:'Input.dispatchMouseEvent',params:Object.assign({type,x:Math.round(X),y:Math.round(Y),button:type==='mouseMoved'?'none':'left',buttons:0,clickCount:1,modifiers:0},o||{}),wait:30}); const click=(X,Y,o)=>[P('mouseMoved',X,Y,o),P('mousePressed',X,Y,Object.assign({buttons:1},o||{})),P('mouseReleased',X,Y,o)]; const octr=(id)=>{const r=oel(id).getBoundingClientRect(); return [r.left+r.width/2, r.top+r.height/2];}; const drg=(X,Y,dx,dy,mm)=>{ const X2=X+dx, Y2=Y+dy; window.__rel=[X2,Y2]; window.__gs=[]; window.__gm=()=>setTimeout(()=>window.__gs.push(gl()),0); window.addEventListener('pointermove',window.__gm,true); const o=(i)=>({buttons:1,modifiers:(i>=4?(mm||0):0)}); return [P('mouseMoved',X,Y),P('mousePressed',X,Y,{buttons:1}),...[1,2,3,4,5,6,7,8].map(i=>P('mouseMoved',X+dx*i/8,Y+dy*i/8,o(i))),Object.assign(P('mouseMoved',X2,Y2,o(8)),{wait:150})]; }; window.removeEventListener('pointermove',window.__gm,true); const [X,Y]=window.__rel; return JSON.stringify([P('mouseReleased',X,Y)]);",
  "cdp": [
   {
    "method": "Input.dispatchKeyEvent",
    "params": {
     "type": "rawKeyDown",
     "key": "z",
     "code": "KeyZ",
     "windowsVirtualKeyCode": 90,
     "modifiers": 2
    },
    "wait": 40
   },
   {
    "method": "Input.dispatchKeyEvent",
    "params": {
     "type": "keyUp",
     "key": "z",
     "code": "KeyZ",
     "windowsVirtualKeyCode": 90,
     "modifiers": 2
    },
    "wait": 300
   },
   {
    "method": "Input.dispatchKeyEvent",
    "params": {
     "type": "rawKeyDown",
     "key": "z",
     "code": "KeyZ",
     "windowsVirtualKeyCode": 90,
     "modifiers": 2
    },
    "wait": 40
   },
   {
    "method": "Input.dispatchKeyEvent",
    "params": {
     "type": "keyUp",
     "key": "z",
     "code": "KeyZ",
     "windowsVirtualKeyCode": 90,
     "modifiers": 2
    },
    "wait": 300
   }
  ]
 },
 {
  "name": "  (끌다가 Ctrl(누른 뒤에 잡음) +0.7mm → 붙지 않음)",
  "js": "const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s); await until(()=>window.NexaPageEditor&&NexaPageEditor.S.deck,8000); await w(300); const E=NexaPageEditor, S=E.S; const O=(id)=>(S.deck.objects||[]).find(o=>o.id===id); const oel=(id)=>q('#objs .pg-obj[data-id=\"'+id+'\"], #objsBack .pg-obj[data-id=\"'+id+'\"]'); const kmm=()=>{const d=document.createElement('div'); d.style.width='100mm'; q('#paper').appendChild(d); const v=d.getBoundingClientRect().width/100; d.remove(); return v;}; const PB=(id)=>{const r=oel(id).getBoundingClientRect(), p=q('#paper').getBoundingClientRect(), k=kmm(); return {x:(r.left-p.left)/k, y:(r.top-p.top)/k, w:r.width/k, h:r.height/k};}; const gl=()=>[...document.querySelectorAll('#paper > .nx-guide')].map(g=>g.style.width==='0px'?'v':'h').sort().join(''); const P=(type,X,Y,o)=>({method:'Input.dispatchMouseEvent',params:Object.assign({type,x:Math.round(X),y:Math.round(Y),button:type==='mouseMoved'?'none':'left',buttons:0,clickCount:1,modifiers:0},o||{}),wait:30}); const click=(X,Y,o)=>[P('mouseMoved',X,Y,o),P('mousePressed',X,Y,Object.assign({buttons:1},o||{})),P('mouseReleased',X,Y,o)]; const octr=(id)=>{const r=oel(id).getBoundingClientRect(); return [r.left+r.width/2, r.top+r.height/2];}; const drg=(X,Y,dx,dy,mm)=>{ const X2=X+dx, Y2=Y+dy; window.__rel=[X2,Y2]; window.__gs=[]; window.__gm=()=>setTimeout(()=>window.__gs.push(gl()),0); window.addEventListener('pointermove',window.__gm,true); const o=(i)=>({buttons:1,modifiers:(i>=4?(mm||0):0)}); return [P('mouseMoved',X,Y),P('mousePressed',X,Y,{buttons:1}),...[1,2,3,4,5,6,7,8].map(i=>P('mouseMoved',X+dx*i/8,Y+dy*i/8,o(i))),Object.assign(P('mouseMoved',X2,Y2,o(8)),{wait:150})]; }; await w(300); const a=PB('gx1'), b=PB('gx2'); return ((window.__gs||[]).slice(-1)[0]===''&&Math.abs(a.x-b.x-0.7)<0.4)||JSON.stringify({g:(window.__gs||[]).slice(-1)[0],d:a.x-b.x});",
  "cdpJs": "const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s); await until(()=>window.NexaPageEditor&&NexaPageEditor.S.deck,8000); await w(300); const E=NexaPageEditor, S=E.S; const O=(id)=>(S.deck.objects||[]).find(o=>o.id===id); const oel=(id)=>q('#objs .pg-obj[data-id=\"'+id+'\"], #objsBack .pg-obj[data-id=\"'+id+'\"]'); const kmm=()=>{const d=document.createElement('div'); d.style.width='100mm'; q('#paper').appendChild(d); const v=d.getBoundingClientRect().width/100; d.remove(); return v;}; const PB=(id)=>{const r=oel(id).getBoundingClientRect(), p=q('#paper').getBoundingClientRect(), k=kmm(); return {x:(r.left-p.left)/k, y:(r.top-p.top)/k, w:r.width/k, h:r.height/k};}; const gl=()=>[...document.querySelectorAll('#paper > .nx-guide')].map(g=>g.style.width==='0px'?'v':'h').sort().join(''); const P=(type,X,Y,o)=>({method:'Input.dispatchMouseEvent',params:Object.assign({type,x:Math.round(X),y:Math.round(Y),button:type==='mouseMoved'?'none':'left',buttons:0,clickCount:1,modifiers:0},o||{}),wait:30}); const click=(X,Y,o)=>[P('mouseMoved',X,Y,o),P('mousePressed',X,Y,Object.assign({buttons:1},o||{})),P('mouseReleased',X,Y,o)]; const octr=(id)=>{const r=oel(id).getBoundingClientRect(); return [r.left+r.width/2, r.top+r.height/2];}; const drg=(X,Y,dx,dy,mm)=>{ const X2=X+dx, Y2=Y+dy; window.__rel=[X2,Y2]; window.__gs=[]; window.__gm=()=>setTimeout(()=>window.__gs.push(gl()),0); window.addEventListener('pointermove',window.__gm,true); const o=(i)=>({buttons:1,modifiers:(i>=4?(mm||0):0)}); return [P('mouseMoved',X,Y),P('mousePressed',X,Y,{buttons:1}),...[1,2,3,4,5,6,7,8].map(i=>P('mouseMoved',X+dx*i/8,Y+dy*i/8,o(i))),Object.assign(P('mouseMoved',X2,Y2,o(8)),{wait:150})]; }; const k=kmm(), a=PB('gx1'), b=PB('gx2'); const [X,Y]=octr('gx1'); return JSON.stringify(drg(X,Y,Math.round((b.x-a.x+0.7)*k),0,2));"
 },
 {
  "name": "  (놓기 · Ctrl+Z)",
  "js": "const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s); await until(()=>window.NexaPageEditor&&NexaPageEditor.S.deck,8000); await w(300); const E=NexaPageEditor, S=E.S; const O=(id)=>(S.deck.objects||[]).find(o=>o.id===id); const oel=(id)=>q('#objs .pg-obj[data-id=\"'+id+'\"], #objsBack .pg-obj[data-id=\"'+id+'\"]'); const kmm=()=>{const d=document.createElement('div'); d.style.width='100mm'; q('#paper').appendChild(d); const v=d.getBoundingClientRect().width/100; d.remove(); return v;}; const PB=(id)=>{const r=oel(id).getBoundingClientRect(), p=q('#paper').getBoundingClientRect(), k=kmm(); return {x:(r.left-p.left)/k, y:(r.top-p.top)/k, w:r.width/k, h:r.height/k};}; const gl=()=>[...document.querySelectorAll('#paper > .nx-guide')].map(g=>g.style.width==='0px'?'v':'h').sort().join(''); const P=(type,X,Y,o)=>({method:'Input.dispatchMouseEvent',params:Object.assign({type,x:Math.round(X),y:Math.round(Y),button:type==='mouseMoved'?'none':'left',buttons:0,clickCount:1,modifiers:0},o||{}),wait:30}); const click=(X,Y,o)=>[P('mouseMoved',X,Y,o),P('mousePressed',X,Y,Object.assign({buttons:1},o||{})),P('mouseReleased',X,Y,o)]; const octr=(id)=>{const r=oel(id).getBoundingClientRect(); return [r.left+r.width/2, r.top+r.height/2];}; const drg=(X,Y,dx,dy,mm)=>{ const X2=X+dx, Y2=Y+dy; window.__rel=[X2,Y2]; window.__gs=[]; window.__gm=()=>setTimeout(()=>window.__gs.push(gl()),0); window.addEventListener('pointermove',window.__gm,true); const o=(i)=>({buttons:1,modifiers:(i>=4?(mm||0):0)}); return [P('mouseMoved',X,Y),P('mousePressed',X,Y,{buttons:1}),...[1,2,3,4,5,6,7,8].map(i=>P('mouseMoved',X+dx*i/8,Y+dy*i/8,o(i))),Object.assign(P('mouseMoved',X2,Y2,o(8)),{wait:150})]; }; await w(400); return q('#paper > .nx-guide')===null;",
  "cdpJs": "const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s); await until(()=>window.NexaPageEditor&&NexaPageEditor.S.deck,8000); await w(300); const E=NexaPageEditor, S=E.S; const O=(id)=>(S.deck.objects||[]).find(o=>o.id===id); const oel=(id)=>q('#objs .pg-obj[data-id=\"'+id+'\"], #objsBack .pg-obj[data-id=\"'+id+'\"]'); const kmm=()=>{const d=document.createElement('div'); d.style.width='100mm'; q('#paper').appendChild(d); const v=d.getBoundingClientRect().width/100; d.remove(); return v;}; const PB=(id)=>{const r=oel(id).getBoundingClientRect(), p=q('#paper').getBoundingClientRect(), k=kmm(); return {x:(r.left-p.left)/k, y:(r.top-p.top)/k, w:r.width/k, h:r.height/k};}; const gl=()=>[...document.querySelectorAll('#paper > .nx-guide')].map(g=>g.style.width==='0px'?'v':'h').sort().join(''); const P=(type,X,Y,o)=>({method:'Input.dispatchMouseEvent',params:Object.assign({type,x:Math.round(X),y:Math.round(Y),button:type==='mouseMoved'?'none':'left',buttons:0,clickCount:1,modifiers:0},o||{}),wait:30}); const click=(X,Y,o)=>[P('mouseMoved',X,Y,o),P('mousePressed',X,Y,Object.assign({buttons:1},o||{})),P('mouseReleased',X,Y,o)]; const octr=(id)=>{const r=oel(id).getBoundingClientRect(); return [r.left+r.width/2, r.top+r.height/2];}; const drg=(X,Y,dx,dy,mm)=>{ const X2=X+dx, Y2=Y+dy; window.__rel=[X2,Y2]; window.__gs=[]; window.__gm=()=>setTimeout(()=>window.__gs.push(gl()),0); window.addEventListener('pointermove',window.__gm,true); const o=(i)=>({buttons:1,modifiers:(i>=4?(mm||0):0)}); return [P('mouseMoved',X,Y),P('mousePressed',X,Y,{buttons:1}),...[1,2,3,4,5,6,7,8].map(i=>P('mouseMoved',X+dx*i/8,Y+dy*i/8,o(i))),Object.assign(P('mouseMoved',X2,Y2,o(8)),{wait:150})]; }; window.removeEventListener('pointermove',window.__gm,true); const [X,Y]=window.__rel; return JSON.stringify([P('mouseReleased',X,Y)]);",
  "cdp": [
   {
    "method": "Input.dispatchKeyEvent",
    "params": {
     "type": "rawKeyDown",
     "key": "z",
     "code": "KeyZ",
     "windowsVirtualKeyCode": 90,
     "modifiers": 2
    },
    "wait": 40
   },
   {
    "method": "Input.dispatchKeyEvent",
    "params": {
     "type": "keyUp",
     "key": "z",
     "code": "KeyZ",
     "windowsVirtualKeyCode": 90,
     "modifiers": 2
    },
    "wait": 300
   }
  ]
 },
 {
  "name": "  (본문 가운데 - gx1 가운데를 본문 가운데 +0.6mm → 세로 안내선 · 붙음)",
  "js": "const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s); await until(()=>window.NexaPageEditor&&NexaPageEditor.S.deck,8000); await w(300); const E=NexaPageEditor, S=E.S; const O=(id)=>(S.deck.objects||[]).find(o=>o.id===id); const oel=(id)=>q('#objs .pg-obj[data-id=\"'+id+'\"], #objsBack .pg-obj[data-id=\"'+id+'\"]'); const kmm=()=>{const d=document.createElement('div'); d.style.width='100mm'; q('#paper').appendChild(d); const v=d.getBoundingClientRect().width/100; d.remove(); return v;}; const PB=(id)=>{const r=oel(id).getBoundingClientRect(), p=q('#paper').getBoundingClientRect(), k=kmm(); return {x:(r.left-p.left)/k, y:(r.top-p.top)/k, w:r.width/k, h:r.height/k};}; const gl=()=>[...document.querySelectorAll('#paper > .nx-guide')].map(g=>g.style.width==='0px'?'v':'h').sort().join(''); const P=(type,X,Y,o)=>({method:'Input.dispatchMouseEvent',params:Object.assign({type,x:Math.round(X),y:Math.round(Y),button:type==='mouseMoved'?'none':'left',buttons:0,clickCount:1,modifiers:0},o||{}),wait:30}); const click=(X,Y,o)=>[P('mouseMoved',X,Y,o),P('mousePressed',X,Y,Object.assign({buttons:1},o||{})),P('mouseReleased',X,Y,o)]; const octr=(id)=>{const r=oel(id).getBoundingClientRect(); return [r.left+r.width/2, r.top+r.height/2];}; const drg=(X,Y,dx,dy,mm)=>{ const X2=X+dx, Y2=Y+dy; window.__rel=[X2,Y2]; window.__gs=[]; window.__gm=()=>setTimeout(()=>window.__gs.push(gl()),0); window.addEventListener('pointermove',window.__gm,true); const o=(i)=>({buttons:1,modifiers:(i>=4?(mm||0):0)}); return [P('mouseMoved',X,Y),P('mousePressed',X,Y,{buttons:1}),...[1,2,3,4,5,6,7,8].map(i=>P('mouseMoved',X+dx*i/8,Y+dy*i/8,o(i))),Object.assign(P('mouseMoved',X2,Y2,o(8)),{wait:150})]; }; await w(300); const a=PB('gx1'), b=S.box; return ((window.__gs||[]).slice(-1)[0].includes('v')&&Math.abs(a.x+a.w/2-(b.l+b.cw/2))<0.15)||JSON.stringify({g:(window.__gs||[]).slice(-1)[0],c:a.x+a.w/2,body:b.l+b.cw/2});",
  "cdpJs": "const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s); await until(()=>window.NexaPageEditor&&NexaPageEditor.S.deck,8000); await w(300); const E=NexaPageEditor, S=E.S; const O=(id)=>(S.deck.objects||[]).find(o=>o.id===id); const oel=(id)=>q('#objs .pg-obj[data-id=\"'+id+'\"], #objsBack .pg-obj[data-id=\"'+id+'\"]'); const kmm=()=>{const d=document.createElement('div'); d.style.width='100mm'; q('#paper').appendChild(d); const v=d.getBoundingClientRect().width/100; d.remove(); return v;}; const PB=(id)=>{const r=oel(id).getBoundingClientRect(), p=q('#paper').getBoundingClientRect(), k=kmm(); return {x:(r.left-p.left)/k, y:(r.top-p.top)/k, w:r.width/k, h:r.height/k};}; const gl=()=>[...document.querySelectorAll('#paper > .nx-guide')].map(g=>g.style.width==='0px'?'v':'h').sort().join(''); const P=(type,X,Y,o)=>({method:'Input.dispatchMouseEvent',params:Object.assign({type,x:Math.round(X),y:Math.round(Y),button:type==='mouseMoved'?'none':'left',buttons:0,clickCount:1,modifiers:0},o||{}),wait:30}); const click=(X,Y,o)=>[P('mouseMoved',X,Y,o),P('mousePressed',X,Y,Object.assign({buttons:1},o||{})),P('mouseReleased',X,Y,o)]; const octr=(id)=>{const r=oel(id).getBoundingClientRect(); return [r.left+r.width/2, r.top+r.height/2];}; const drg=(X,Y,dx,dy,mm)=>{ const X2=X+dx, Y2=Y+dy; window.__rel=[X2,Y2]; window.__gs=[]; window.__gm=()=>setTimeout(()=>window.__gs.push(gl()),0); window.addEventListener('pointermove',window.__gm,true); const o=(i)=>({buttons:1,modifiers:(i>=4?(mm||0):0)}); return [P('mouseMoved',X,Y),P('mousePressed',X,Y,{buttons:1}),...[1,2,3,4,5,6,7,8].map(i=>P('mouseMoved',X+dx*i/8,Y+dy*i/8,o(i))),Object.assign(P('mouseMoved',X2,Y2,o(8)),{wait:150})]; }; const k=kmm(), a=PB('gx1'), b=S.box; const [X,Y]=octr('gx1'); return JSON.stringify(drg(X,Y,Math.round(((b.l+b.cw/2)-(a.x+a.w/2)+0.6)*k),0,0));"
 },
 {
  "name": "  (놓기 · Ctrl+Z → 처음 자리)",
  "js": "const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s); await until(()=>window.NexaPageEditor&&NexaPageEditor.S.deck,8000); await w(300); const E=NexaPageEditor, S=E.S; const O=(id)=>(S.deck.objects||[]).find(o=>o.id===id); const oel=(id)=>q('#objs .pg-obj[data-id=\"'+id+'\"], #objsBack .pg-obj[data-id=\"'+id+'\"]'); const kmm=()=>{const d=document.createElement('div'); d.style.width='100mm'; q('#paper').appendChild(d); const v=d.getBoundingClientRect().width/100; d.remove(); return v;}; const PB=(id)=>{const r=oel(id).getBoundingClientRect(), p=q('#paper').getBoundingClientRect(), k=kmm(); return {x:(r.left-p.left)/k, y:(r.top-p.top)/k, w:r.width/k, h:r.height/k};}; const gl=()=>[...document.querySelectorAll('#paper > .nx-guide')].map(g=>g.style.width==='0px'?'v':'h').sort().join(''); const P=(type,X,Y,o)=>({method:'Input.dispatchMouseEvent',params:Object.assign({type,x:Math.round(X),y:Math.round(Y),button:type==='mouseMoved'?'none':'left',buttons:0,clickCount:1,modifiers:0},o||{}),wait:30}); const click=(X,Y,o)=>[P('mouseMoved',X,Y,o),P('mousePressed',X,Y,Object.assign({buttons:1},o||{})),P('mouseReleased',X,Y,o)]; const octr=(id)=>{const r=oel(id).getBoundingClientRect(); return [r.left+r.width/2, r.top+r.height/2];}; const drg=(X,Y,dx,dy,mm)=>{ const X2=X+dx, Y2=Y+dy; window.__rel=[X2,Y2]; window.__gs=[]; window.__gm=()=>setTimeout(()=>window.__gs.push(gl()),0); window.addEventListener('pointermove',window.__gm,true); const o=(i)=>({buttons:1,modifiers:(i>=4?(mm||0):0)}); return [P('mouseMoved',X,Y),P('mousePressed',X,Y,{buttons:1}),...[1,2,3,4,5,6,7,8].map(i=>P('mouseMoved',X+dx*i/8,Y+dy*i/8,o(i))),Object.assign(P('mouseMoved',X2,Y2,o(8)),{wait:150})]; }; await w(400); return (q('#paper > .nx-guide')===null&&O('gx1').x===20)||O('gx1').x;",
  "cdpJs": "const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s); await until(()=>window.NexaPageEditor&&NexaPageEditor.S.deck,8000); await w(300); const E=NexaPageEditor, S=E.S; const O=(id)=>(S.deck.objects||[]).find(o=>o.id===id); const oel=(id)=>q('#objs .pg-obj[data-id=\"'+id+'\"], #objsBack .pg-obj[data-id=\"'+id+'\"]'); const kmm=()=>{const d=document.createElement('div'); d.style.width='100mm'; q('#paper').appendChild(d); const v=d.getBoundingClientRect().width/100; d.remove(); return v;}; const PB=(id)=>{const r=oel(id).getBoundingClientRect(), p=q('#paper').getBoundingClientRect(), k=kmm(); return {x:(r.left-p.left)/k, y:(r.top-p.top)/k, w:r.width/k, h:r.height/k};}; const gl=()=>[...document.querySelectorAll('#paper > .nx-guide')].map(g=>g.style.width==='0px'?'v':'h').sort().join(''); const P=(type,X,Y,o)=>({method:'Input.dispatchMouseEvent',params:Object.assign({type,x:Math.round(X),y:Math.round(Y),button:type==='mouseMoved'?'none':'left',buttons:0,clickCount:1,modifiers:0},o||{}),wait:30}); const click=(X,Y,o)=>[P('mouseMoved',X,Y,o),P('mousePressed',X,Y,Object.assign({buttons:1},o||{})),P('mouseReleased',X,Y,o)]; const octr=(id)=>{const r=oel(id).getBoundingClientRect(); return [r.left+r.width/2, r.top+r.height/2];}; const drg=(X,Y,dx,dy,mm)=>{ const X2=X+dx, Y2=Y+dy; window.__rel=[X2,Y2]; window.__gs=[]; window.__gm=()=>setTimeout(()=>window.__gs.push(gl()),0); window.addEventListener('pointermove',window.__gm,true); const o=(i)=>({buttons:1,modifiers:(i>=4?(mm||0):0)}); return [P('mouseMoved',X,Y),P('mousePressed',X,Y,{buttons:1}),...[1,2,3,4,5,6,7,8].map(i=>P('mouseMoved',X+dx*i/8,Y+dy*i/8,o(i))),Object.assign(P('mouseMoved',X2,Y2,o(8)),{wait:150})]; }; window.removeEventListener('pointermove',window.__gm,true); const [X,Y]=window.__rel; return JSON.stringify([P('mouseReleased',X,Y)]);",
  "cdp": [
   {
    "method": "Input.dispatchKeyEvent",
    "params": {
     "type": "rawKeyDown",
     "key": "z",
     "code": "KeyZ",
     "windowsVirtualKeyCode": 90,
     "modifiers": 2
    },
    "wait": 40
   },
   {
    "method": "Input.dispatchKeyEvent",
    "params": {
     "type": "keyUp",
     "key": "z",
     "code": "KeyZ",
     "windowsVirtualKeyCode": 90,
     "modifiers": 2
    },
    "wait": 300
   }
  ]
 },
{
  "name": "덱 탭 줄 끌기(bundle66 · c6e08a9 - 세 화면 공용 기본 · 페이지) - 넘친 탭 줄의 탭 하나를 눌러 왼쪽으로 120 끌기 → 줄이 120 움직이고 그 탭으로 가지 않음 · 커서 grab",
  "cdpJs": "const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s); const cur=()=>{ try{ return (window.NexaStudioLink&&NexaStudioLink.S.id)||(window.NexaPageEditor&&NexaPageEditor.S.id)||(window.NexaSheet&&NexaSheet.S.id)||null; }catch(e){ return null; } }; const nav=()=>q('.nx-deckbar nav'); const P=(type,X,Y,o)=>({method:'Input.dispatchMouseEvent',params:Object.assign({type,x:Math.round(X),y:Math.round(Y),button:type==='mouseMoved'?'none':'left',buttons:0,clickCount:1,modifiers:0},o||{}),wait:40}); await w(300); const n=nav(); n.scrollLeft=0; await w(100); const r=n.getBoundingClientRect(); const bs=[...n.querySelectorAll('button[data-deck]')].filter(b=>!b.classList.contains('on')).filter(b=>{const x=b.getBoundingClientRect(); return x.left>=r.left&&x.right<=r.right;}); const b=bs[bs.length-1]; if(!b) return '[]'; const x=b.getBoundingClientRect(); window.__sl0=n.scrollLeft; window.__cur0=cur(); window.__url0=location.href; const X=Math.round(x.left+x.width/2), Y=Math.round(x.top+x.height/2); return JSON.stringify([P('mouseMoved',X,Y),P('mousePressed',X,Y,{buttons:1}),...[1,2,3,4,5].map(i=>P('mouseMoved',X-i*24,Y,{buttons:1})),P('mouseReleased',X-120,Y)]);",
  "js": "const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s); const cur=()=>{ try{ return (window.NexaStudioLink&&NexaStudioLink.S.id)||(window.NexaPageEditor&&NexaPageEditor.S.id)||(window.NexaSheet&&NexaSheet.S.id)||null; }catch(e){ return null; } }; const nav=()=>q('.nx-deckbar nav'); await w(800); const n=nav(), b=q('.nx-deckbar'); const mv=Math.round(n.scrollLeft-window.__sl0); return (b.classList.contains('drag')&&getComputedStyle(n).cursor==='grab'&&Math.abs(mv-120)<=2&&cur()===window.__cur0&&location.href===window.__url0)||JSON.stringify({mv,cls:b.className,cur:[cur(),window.__cur0],url:location.href===window.__url0,sw:n.scrollWidth,cw:n.clientWidth});"
 },
{
  "name": "  (세로 휠 100 → 줄이 오른쪽으로 움직임(양은 환경마다 다름) · 페이지)",
  "cdpJs": "const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s); const cur=()=>{ try{ return (window.NexaStudioLink&&NexaStudioLink.S.id)||(window.NexaPageEditor&&NexaPageEditor.S.id)||(window.NexaSheet&&NexaSheet.S.id)||null; }catch(e){ return null; } }; const nav=()=>q('.nx-deckbar nav'); const P=(type,X,Y,o)=>({method:'Input.dispatchMouseEvent',params:Object.assign({type,x:Math.round(X),y:Math.round(Y),button:type==='mouseMoved'?'none':'left',buttons:0,clickCount:1,modifiers:0},o||{}),wait:40}); const n=nav(); window.__sl1=n.scrollLeft; const r=n.getBoundingClientRect(), X=Math.round(r.left+r.width/2), Y=Math.round(r.top+r.height/2); return JSON.stringify([P('mouseMoved',X,Y),{method:'Input.dispatchMouseEvent',params:{type:'mouseWheel',x:X,y:Y,deltaX:0,deltaY:100,modifiers:0},wait:400}]);",
  "js": "const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s); const cur=()=>{ try{ return (window.NexaStudioLink&&NexaStudioLink.S.id)||(window.NexaPageEditor&&NexaPageEditor.S.id)||(window.NexaSheet&&NexaSheet.S.id)||null; }catch(e){ return null; } }; const nav=()=>q('.nx-deckbar nav'); await w(300); const n=nav(); const mv=Math.round(n.scrollLeft-window.__sl1); const room=n.scrollWidth-n.clientWidth-window.__sl1; return (mv>0)||JSON.stringify({mv,room});"
 },
{
  "name": "머리줄 순서(bundle67 · 71b6a85 - 세 화면 같게 · 페이지) - ☰ 앱 메뉴 → 덱 탭 줄 → 제목 → 빈칸 → 상태 → 세션 → … → ⋯",
  "js": "const kids=[...document.querySelector('header').children].map(e=>e.id?('#'+e.id):(e.classList.contains('sp')?'.sp':'')).filter(Boolean); const at=(k)=>kids.indexOf(k); const ok=at('#menuBtn')===0&&at('#deckBar')===1&&at('#docTitle')>at('#deckBar')&&at('.sp')===at('#docTitle')+1&&at('#status')>at('.sp')&&at('#sessChip')>at('#status')&&at('#moreBtn')>at('#sessChip')&&!document.querySelector('#backLink'); return ok||JSON.stringify(kids);"
 },
{
  "name": "  (☰ 앱 메뉴 누름 → 슬라이드 · 시트와 같은 앱 메뉴가 열림('홈' · '기준 폴더 설정') · Esc 로 닫힘)",
  "cdpJs": "const b=document.querySelector('#menuBtn'); const r=b.getBoundingClientRect(); const X=Math.round(r.left+r.width/2), Y=Math.round(r.top+r.height/2); return JSON.stringify([{method:'Input.dispatchMouseEvent',params:{type:'mousePressed',x:X,y:Y,button:'left',buttons:1,clickCount:1},wait:40},{method:'Input.dispatchMouseEvent',params:{type:'mouseReleased',x:X,y:Y,button:'left',buttons:0,clickCount:1},wait:500}]);",
  "js": "await new Promise(r=>setTimeout(r,300)); const m=document.querySelector('.nx-open'); const t=m?m.textContent:''; document.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true})); await new Promise(r=>setTimeout(r,300)); return (!!m&&/홈/.test(t)&&/기준 폴더 설정/.test(t)&&document.querySelector('#menuBtn').classList.contains('nx-menubtn'))||JSON.stringify({open:!!m,t:t.slice(0,80)});"
 },
{
  "name": "제목 칸 Enter(bundle68 · 901c193) - 제목 칸에 '안내선 문서 2' + 실제 Enter → 바로 반영(문서 제목 · 창 제목) · 초점 빠짐 · 본문 문단 수 그대로 · 칸 폭 140 이상",
  "cdpJs": "const t=document.querySelector('#docTitle'); const r=t.getBoundingClientRect(); const X=Math.round(r.left+10), Y=Math.round(r.top+r.height/2); window.__t0=NexaPageEditor.S.deck.title; window.__nb=NexaPageEditor.S.deck.blocks.length; return JSON.stringify([{method:'Input.dispatchMouseEvent',params:{type:'mousePressed',x:X,y:Y,button:'left',buttons:1,clickCount:1},wait:40},{method:'Input.dispatchMouseEvent',params:{type:'mouseReleased',x:X,y:Y,button:'left',buttons:0,clickCount:1},wait:200}]);",
  "cdp": [
   {
    "method": "Input.dispatchKeyEvent",
    "params": {
     "type": "rawKeyDown",
     "key": "a",
     "code": "KeyA",
     "windowsVirtualKeyCode": 65,
     "modifiers": 2
    },
    "wait": 40
   },
   {
    "method": "Input.dispatchKeyEvent",
    "params": {
     "type": "keyUp",
     "key": "a",
     "code": "KeyA",
     "windowsVirtualKeyCode": 65,
     "modifiers": 2
    },
    "wait": 200
   },
   {
    "method": "Input.insertText",
    "params": {
     "text": "안내선 문서 2"
    },
    "wait": 100
   },
   {
    "method": "Input.dispatchKeyEvent",
    "params": {
     "type": "rawKeyDown",
     "key": "Enter",
     "code": "Enter",
     "windowsVirtualKeyCode": 13,
     "modifiers": 0
    },
    "wait": 40
   },
   {
    "method": "Input.dispatchKeyEvent",
    "params": {
     "type": "keyUp",
     "key": "Enter",
     "code": "Enter",
     "windowsVirtualKeyCode": 13,
     "modifiers": 0
    },
    "wait": 200
   }
  ],
  "js": "await new Promise(r=>setTimeout(r,700)); const S=NexaPageEditor.S, t=document.querySelector('#docTitle'); return (S.deck.title==='안내선 문서 2'&&/^안내선 문서 2/.test(document.title)&&document.activeElement!==t&&S.deck.blocks.length===window.__nb&&t.getBoundingClientRect().width>=139)||JSON.stringify({t:S.deck.title,v:t.value,act:document.activeElement&&document.activeElement.id,nb:[S.deck.blocks.length,window.__nb],w:t.getBoundingClientRect().width});"
 },
{
  "name": "  (다시 누르고 '버릴 제목' + Esc → 칸이 원래 제목으로 · 반영 안 됨 · 초점 빠짐)",
  "cdpJs": "const t=document.querySelector('#docTitle'); const r=t.getBoundingClientRect(); const X=Math.round(r.left+10), Y=Math.round(r.top+r.height/2); window.__t0=NexaPageEditor.S.deck.title; window.__nb=NexaPageEditor.S.deck.blocks.length; return JSON.stringify([{method:'Input.dispatchMouseEvent',params:{type:'mousePressed',x:X,y:Y,button:'left',buttons:1,clickCount:1},wait:40},{method:'Input.dispatchMouseEvent',params:{type:'mouseReleased',x:X,y:Y,button:'left',buttons:0,clickCount:1},wait:200}]);",
  "cdp": [
   {
    "method": "Input.dispatchKeyEvent",
    "params": {
     "type": "rawKeyDown",
     "key": "a",
     "code": "KeyA",
     "windowsVirtualKeyCode": 65,
     "modifiers": 2
    },
    "wait": 40
   },
   {
    "method": "Input.dispatchKeyEvent",
    "params": {
     "type": "keyUp",
     "key": "a",
     "code": "KeyA",
     "windowsVirtualKeyCode": 65,
     "modifiers": 2
    },
    "wait": 200
   },
   {
    "method": "Input.insertText",
    "params": {
     "text": "버릴 제목"
    },
    "wait": 100
   },
   {
    "method": "Input.dispatchKeyEvent",
    "params": {
     "type": "rawKeyDown",
     "key": "Escape",
     "code": "Escape",
     "windowsVirtualKeyCode": 27,
     "modifiers": 0
    },
    "wait": 40
   },
   {
    "method": "Input.dispatchKeyEvent",
    "params": {
     "type": "keyUp",
     "key": "Escape",
     "code": "Escape",
     "windowsVirtualKeyCode": 27,
     "modifiers": 0
    },
    "wait": 200
   }
  ],
  "js": "await new Promise(r=>setTimeout(r,700)); const S=NexaPageEditor.S, t=document.querySelector('#docTitle'); return (S.deck.title==='안내선 문서 2'&&t.value==='안내선 문서 2'&&document.activeElement!==t)||JSON.stringify({t:S.deck.title,v:t.value});"
 }
]

def tprop_steps():
    return [
        step("표 속성 ① 칸을 고르면 속성 탭에 표 · 행 · 열 · 칸 절(표 2×2 · 1번째 행 · 1번째 열)",
             TP + "await pick('c11');const hs=h3(),hint=(q('#sp-props .sec h3 .hint')||{}).textContent;return (['표','행','열','칸'].every(x=>hs.includes(x))&&hint==='2×2')||JSON.stringify({hs,hint});"),
        step("표 속성 ② 너비 60 · 정렬 가운데 → 모델 width 60 · align center · 화면 표 폭 60% · 좌우 margin auto",
             TP + "await pick('c11');await inp('width',60);await pt('[data-pt-align=center]');const t=T(),st=tbl().style;"
                  "return (t.width===60&&t.align==='center'&&st.width==='60%'&&st.marginLeft==='auto'&&st.marginRight==='auto')||JSON.stringify({w:t.width,a:t.align,st:[st.width,st.marginLeft,st.marginRight]});"),
        step("표 속성 ③ 행 높이 15mm → rows[0].h 15 · tr height 15mm / 비우면 지움",
             TP + "await pick('c11');await inp('rowh',15);const h1=T().rows[0].h,tr=q('#ed tr[data-id=\"r1\"]').style.height;await pick('c21');await inp('rowh',22);await inp('rowh','');const h2=T().rows[1].h;"
                  "return (h1===15&&tr==='15mm'&&h2===undefined)||JSON.stringify({h1,tr,h2});"),
        step("표 속성 ④ 칸 세로 맞춤 가운데 → valign middle · td vertical-align middle / 위 → 지움",
             TP + "await pick('c22');await pt('[data-pt-valign=middle]');const v1=T().rows[1].cells[1].valign,va=q('#ed td[data-id=\"c22\"]').style.verticalAlign;await pick('c12');await pt('[data-pt-valign=middle]');await pt('[data-pt-valign=top]');const v2=T().rows[0].cells[1].valign;"
                  "return (v1==='middle'&&va==='middle'&&v2===undefined)||JSON.stringify({v1,va,v2});"),
        step("표 속성 ⑤ 아래에 행 넣기 → 3행 · 오른쪽에 열 넣기 → 열 3개(열 비율 그대로 이어받음) · 새 열 지우기 → 2개(c11 은 남음)",
             TP + "await pick('c11');await pt('[data-pt-act=row-below]');const n1=T().rows.length;await pick('c11');await pt('[data-pt-act=col-right]');const c1=T().cols.length,cells=T().rows.map(r=>r.cells.length).join();"
                  "await pick(T().rows[0].cells[1].id);await pt('[data-pt-act=col-del]');const c2=T().cols.length,keep=!!T().rows[0].cells.find(c=>c.id==='c11');return (n1===3&&c1===3&&cells==='3,3,3'&&c2===2&&keep)||JSON.stringify({n1,c1,cells,c2,keep});"),
        step("표 속성 ⑥ 아래 칸과 합치기 → rowspan 2 · 걸친 행 [지우기] · [오른쪽에 넣기]도 이제 됨(500bd9d - 전에는 막힘) · 칸 나누기(기본값 = 원래 크기) → 원래대로",
             TP + "window.prompt=(m,d)=>d;await pick('c11');await pt('[data-pt-act=merge-below]');const rs=T().rows[0].cells[0].rowspan;await pick('c11');const rd=q('#sp-props [data-pt-act=row-del]'),cr=q('#sp-props [data-pt-act=col-right]');"
                  "const open=rd&&!rd.disabled&&cr&&!cr.disabled;"
                  "await pt('[data-pt-act=split]');const rs2=T().rows[0].cells[0].rowspan;return (rs===2&&open&&!(rs2>1))||JSON.stringify({rs,open,rdt:rd&&rd.title,rs2});"),
        step("표 속성 ⑦ 저장된 문서에도 width 60 · align center · 행 h 15 · c22 valign middle(형식 검사 통과)",
             TP + "await until(async()=>!S.dirty&&!S.saving,10000);await w(500);const d=await (await fetch('/api/deck/pgtprop',{cache:'no-store'})).json();const t=d.blocks.find(b=>b.id==='tt');"
                  "const v=(t.rows.flatMap(r=>r.cells).find(c=>c.id==='c22')||{}).valign;return (t.width===60&&t.align==='center'&&t.rows[0].h===15&&v==='middle')||JSON.stringify({w:t.width,a:t.align,h:t.rows.map(r=>r.h),v});"),
    ]


def sidew_steps(kind):
    """오른쪽 패널 폭(ba2058f - 공용 NexaSide.resizer): 기본 392 · #sideSplit 끌기 240 ~ min(720, 화면 절반) · 두 번 누르면 처음 폭 · 기억(키)"""
    key = "nexaPageSideW" if kind == "page" else "nexa-sheetSideW"
    opn = ("if(document.body.classList.contains('noside'))q('#sideBtn').click();" if kind == "page" else "if(q('#side').getBoundingClientRect().width<50)q('#sideBtn').click();")
    return [step(f"오른쪽 패널 폭({'페이지' if kind == 'page' else '시트'}) - 기본 392 · 끌면 넓어지고 기억({key}) · 끝까지 끌면 min(720, 화면 절반) · 반대로 240 · 두 번 누르면 392·기억 지움",
                 "const w=(n)=>new Promise(r=>setTimeout(r,n));const q=(s)=>document.querySelector(s);await until(()=>q('#sideSplit'),8000);await w(800);" + opn + "await w(400);"
                 f"const K='{key}';const LS=()=>{{try{{return localStorage.getItem(K);}}catch(e){{return 'x';}}}};const W=()=>Math.round(q('#side').getBoundingClientRect().width);"
                 "const h=q('#sideSplit');h.dispatchEvent(new MouseEvent('dblclick',{bubbles:true}));await w(300);const w0=W(),l0=LS();"
                 "const drag=async(dx)=>{const r=h.getBoundingClientRect(),x=r.left+3,y=r.top+40;h.dispatchEvent(new MouseEvent('mousedown',{bubbles:true,button:0,clientX:x,clientY:y}));window.dispatchEvent(new MouseEvent('mousemove',{clientX:x+dx,clientY:y}));await w(80);window.dispatchEvent(new MouseEvent('mouseup',{clientX:x+dx,clientY:y}));await w(300);};"
                 "await drag(-150);const w1=W(),l1=LS();await drag(-3000);const w2=W(),mx=Math.min(720,Math.round(innerWidth*0.5));await drag(3000);const w3=W();h.dispatchEvent(new MouseEvent('dblclick',{bubbles:true}));await w(300);const w4=W(),l4=LS();"
                 + ("q('#sideBtn').click();await w(200);try{localStorage.removeItem('nexa-pageSideTab');}catch(e){}" if kind == "page" else "") +  # 다음 시험이 '처음 탭 = 요청'을 본다
                 "return (Math.abs(w0-392)<=1&&l0===null&&Math.abs(w1-(w0+150))<=2&&+l1===w1&&Math.abs(w2-mx)<=1&&Math.abs(w3-240)<=1&&Math.abs(w4-392)<=1&&l4===null)||JSON.stringify({w0,l0,w1,l1,w2,mx,w3,w4,l4,iw:innerWidth});")]


# 그림 붙여넣기·배치 · 표 2차 · 머리줄 메뉴(d1dc664) - 개발 세션 탐침 bundle3_probe.py 의 JS 를 그대로 쓰고 판정을 붙였다. 문서 pgimg
B3W = "const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s), qa=(s)=>[...document.querySelectorAll(s)]; const R=(x)=>Math.round(x*10)/10; "
B3PG = B3W + "await until(()=>window.NexaPageEditor&&NexaPageEditor.S.deck,8000); await w(700); const E=NexaPageEditor, S=E.S; if(document.body.classList.contains('noside')) q('#sideBtn').click(); await w(200); q('#sideTabs [data-stab=props]').click(); await w(200); "
# 속성 탭 단추 - mousedown 을 먼저 보낸 뒤에도 단추가 남아 있어야 누를 수 있다(keepOn #side - 전에는 mousedown 에 고른 개체가 풀려 단추가 사라졌다)
B3CK = "const ck=async(s)=>{ const b=q('#sp-props '+s); if(!b) return 'none:'+s; b.dispatchEvent(new MouseEvent('mousedown',{bubbles:true,cancelable:true})); await w(60); const b2=q('#sp-props '+s); if(!b2) return 'gone-after-mousedown:'+s; b2.click(); await w(350); return ''; }; "
B3MENU = "const menu=async(btn)=>{ q(btn).click(); await w(250); const m=qa('.menu > *').map(x=>x.textContent.trim()).filter(Boolean); document.body.dispatchEvent(new PointerEvent('pointerdown',{bubbles:true})); document.body.click(); await w(150); return m; }; "
B3PNG = ("const mkPng=async(wd,ht)=>{ const c=document.createElement('canvas'); c.width=wd; c.height=ht; const g=c.getContext('2d'); g.fillStyle='#3d55cc'; g.fillRect(0,0,wd,ht); const b=await new Promise(r=>c.toBlob(r,'image/png')); return new File([b],'image.png',{type:'image/png'}); }; "
         "const pasteImg=async(target,withText)=>{ const dt=new DataTransfer(); dt.items.add(await mkPng(200,100)); if(withText) dt.setData('text/plain','글'); const ev=new ClipboardEvent('paste',{clipboardData:dt,bubbles:true,cancelable:true}); target.dispatchEvent(ev); return ev.defaultPrevented; }; ")
B3DOC = [{"id": "m1", "type": "p", "runs": [{"t": "그림 문단 하나 - 가나다라 마바사"}]}, {"id": "m2", "type": "p", "runs": [{"t": "그림 문단 둘 - 아자차카 타파하"}]}]
has = "const has=(L,xs)=>xs.every(x=>L.some(t=>t.includes(x))); "


def b3_steps():
    return [
        step("머리줄(페이지) - ⎙ 인쇄 · 내보내기 ▾ · ⋯ · ▤ 순서 · 내보내기 메뉴 = Word · PDF 둘 · 인쇄… / ⋯ = 쪽 설정… · 찾기·바꾸기 · 화면 배치 초기화",
             B3PG + B3MENU + has + "const order=qa('header > button, header > a').filter(e=>getComputedStyle(e).display!=='none').map(e=>e.id); const exp=await menu('#btnExport'), more=await menu('#moreBtn'); "
             "const ix=['btnPrint','btnExport','moreBtn','sideBtn'].map(i=>order.indexOf(i)); const okO=ix.every(i=>i>=0)&&ix.every((v,k)=>k===0||v>ix[k-1]); "
             "return (okO&&has(exp,['Word 문서 (.docx)','PDF (Word 로 변환)','PDF (화면 그대로)','인쇄…'])&&has(more,['쪽 설정…','찾기·바꾸기','편집기 화면 배치 초기화']))||JSON.stringify({order,exp,more});"),
        step("그림 ① 붙여넣기 - 클립보드에 글이 같이 있으면 그림을 넣지 않음(글이 먼저 - 0.25.216 부터 그림 + 글은 도형 길을 물은 뒤 글을 넣는다 · DP-P95) · 그림만이면 그림 블록 1개(본문 너비 안)",
             B3PG + B3PNG + "const imgs=()=>S.deck.blocks.filter(b=>b.type==='image'); E.ed.focus(); const p0=q('#ed > .pg-p'); const rg=document.createRange(); rg.selectNodeContents(p0); rg.collapse(false); getSelection().removeAllRanges(); getSelection().addRange(rg); await w(200); "
             "const withText=await pasteImg(p0,true); await w(600); const n0=imgs().length; const p1=q('#ed > .pg-p'); const prevented=await pasteImg(p1,false); await until(()=>imgs().length===1,6000); await w(500); const b=imgs()[0]||{}; "
             "return (n0===0&&prevented&&imgs().length===1&&b.w>0&&b.w<=S.box.cw&&/^assets\\//.test(b.src||''))||JSON.stringify({withText,n0,prevented,n:imgs().length,b});"),
        step("그림 ② 배치 - 글 앞(개체로 · 보이던 자리 0.5px 안 · #objs) → 글 뒤(z behind · #objsBack) - 속성 단추는 mousedown 뒤에도 눌린다(keepOn)",
             B3PG + B3CK + "const objs=()=>S.deck.objects||[]; const imgs=()=>S.deck.blocks.filter(b=>b.type==='image'); const bel=q('#ed > .pg-image'); bel.dispatchEvent(new MouseEvent('mousedown',{bubbles:true,cancelable:true})); await w(300); "
             "const places=qa('#sp-props [data-pb-place]').map(b=>b.dataset.pbPlace+(b.classList.contains('on')?'*':'')); const br=bel.querySelector('img').getBoundingClientRect(); const e1=await ck('[data-pb-place=front]'); await w(500); "
             "const o=objs()[0]||{}; const oel=q('.pg-obj.image'); const orr=oel?oel.getBoundingClientRect():null; const same=orr?[orr.left-br.left,orr.top-br.top,orr.width-br.width,orr.height-br.height].every(v=>Math.abs(v)<=0.5):false; const layer=oel&&oel.parentNode.id; "
             "const places2=qa('#sp-props [data-po-place]').map(b=>b.dataset.poPlace+(b.classList.contains('on')?'*':'')); const e2=await ck('[data-po-place=behind]'); const z=(objs()[0]||{}).z, layer2=(q('.pg-obj.image')||{parentNode:{}}).parentNode.id; "
             "return (places.join()==='char,inline*,topbottom,square,front,behind'&&!e1&&imgs().length===0&&objs().length===1&&o.type==='image'&&same&&layer==='objs'&&places2.includes('front*')&&!e2&&z==='behind'&&layer2==='objsBack')||JSON.stringify({places,e1,n:imgs().length,o,same,layer,places2,e2,z,layer2});"),
        step("그림 ③ 배치 위아래 - rel para · wrap topbottom · y 0 · z 없음 · 매인 문단에 --pg-res 자리(문단이 그만큼 커짐) · 그림 위 = 문단 위(1px 안)",
             B3PG + B3CK + "const objs=()=>S.deck.objects||[]; const pick=q('.pg-obj.image'); const pr=pick.getBoundingClientRect(); pick.dispatchEvent(new PointerEvent('pointerdown',{bubbles:true,button:0,clientX:pr.left+3,clientY:pr.top+3,pointerId:1})); window.dispatchEvent(new PointerEvent('pointerup',{bubbles:true,pointerId:1})); await w(400); "
             "const pB=q('#ed > .pg-p[data-id=\"'+objs()[0].anchor+'\"]').getBoundingClientRect().height; const e1=await ck('[data-po-place=topbottom]'); await w(600); const o2=objs()[0]; const ael=q('#ed > .pg-p[data-id=\"'+o2.anchor+'\"]'); "
             "const res=ael.style.getPropertyValue('--pg-res'), grew=ael.getBoundingClientRect().height-pB, top=q('.pg-obj.image').getBoundingClientRect().top-ael.getBoundingClientRect().top; "
             "return (!e1&&o2.rel==='para'&&o2.wrap==='topbottom'&&o2.y===0&&!o2.z&&/mm$/.test(res)&&ael.dataset.res==='1'&&grew>20&&Math.abs(top)<=1)||JSON.stringify({e1,o2,res,grew:R(grew),top:R(top)});"),
        step("그림 ④ 배치 문단처럼 → 다시 그림 블록 1 · 개체 0 · --pg-res 자리 없어짐 · 저장됨(형식 검사 통과)",
             B3PG + B3CK + "const objs=()=>S.deck.objects||[]; const imgs=()=>S.deck.blocks.filter(b=>b.type==='image'); const pick=q('.pg-obj.image'); const pr=pick.getBoundingClientRect(); pick.dispatchEvent(new PointerEvent('pointerdown',{bubbles:true,button:0,clientX:pr.left+3,clientY:pr.top+3,pointerId:1})); window.dispatchEvent(new PointerEvent('pointerup',{bubbles:true,pointerId:1})); await w(400); "
             "const e1=await ck('[data-po-place=inline]'); await w(500); const n=imgs().length, no=objs().length, res=qa('#ed > .pg-p[data-res]').length; await E.save(); await w(900); const st=q('#status').textContent; const d=await (await fetch('/api/deck/pgimg',{cache:'no-store'})).json(); "
             "return (!e1&&n===1&&no===0&&res===0&&st==='저장됨'&&(d.blocks||[]).filter(b=>b.type==='image').length===1&&!(d.objects||[]).length)||JSON.stringify({e1,n,no,res,st,srv:[(d.blocks||[]).length,(d.objects||[]).length]});"),
        step("표 2차 ① 열 경계 끌기(+60px) - 가까이 가면 pg-colrz · 왼쪽 열이 넓어지고 오른쪽 이웃만 좁아짐 · 표 너비 그대로 · 표 칸에 그림 붙여넣기 → 그 칸 문단에 그림 조각(글자처럼 - PG-126 · 전에는 안내 토스트) · 본문 그림 블록은 늘지 않음",
             B3PG + B3PNG + "window.prompt=()=>'3×3'; E.ed.focus(); const last=[...q('#ed').children].filter(e=>e.classList.contains('pg-p')).pop(); const rg=document.createRange(); rg.selectNodeContents(last); rg.collapse(false); getSelection().removeAllRanges(); getSelection().addRange(rg); await w(150); q('[data-act=table]').click();await new Promise(r=>setTimeout(r,250));[...document.querySelectorAll('.menu button')].find(b=>b.textContent.trim().startsWith('크기 직접 입력')).click(); await w(500); "
             "const T=()=>S.deck.blocks.find(b=>b.type==='table'); const c0=T().cols.slice(); const t=q('#ed table'), r=t.getBoundingClientRect(); const x1=r.left+r.width/3, y=r.top+r.height/2; const tgt=document.elementFromPoint(x1+1,y); "
             "const mo=(ty,x,el)=>(el||window).dispatchEvent(new MouseEvent(ty,{bubbles:true,cancelable:true,clientX:x,clientY:y,button:0,buttons:ty==='mouseup'?0:1})); "
             "tgt.dispatchEvent(new MouseEvent('mousemove',{bubbles:true,clientX:x1+1,clientY:y})); await w(100); const cls=q('#ed table').classList.contains('pg-colrz'); mo('mousedown',x1+1,tgt); mo('mousemove',x1+61); mo('mouseup',x1+61); await w(400); const c1=T().cols; const tw=q('#ed table').getBoundingClientRect().width/r.width; "
             "q('#ed table .pg-cell').focus(); await w(250); const nb0=S.deck.blocks.filter(b=>b.type==='image').length; await pasteImg(q('#ed table .pg-cell'),false); await until(()=>(T().rows[0].cells[0].blocks[0].runs||[]).some(x=>x.img),6000); await w(400); const cr=T().rows[0].cells[0].blocks[0].runs||[], cimg=cr.filter(x=>x.img).length, nb1=S.deck.blocks.filter(b=>b.type==='image').length, cel=!!q('#ed table .nt-img img'); "
             "return (cls&&c1.length===3&&c1[0]>c0[0]+5&&c1[1]<c0[1]-5&&Math.abs(c1[2]-c0[2])<0.2&&Math.abs(tw-1)<0.01&&cimg===1&&nb1===nb0&&cel)||JSON.stringify({cls,c0,c1,tw,cimg,nb0,nb1,cel});"),
        step("표 2차 ② 칸 범위 - 첫 칸 글 끝에 커서를 두고(① 에서 붙인 그림 조각 고름이 풀림) Shift+누르기로 4칸 pg-csel · 속성 '칸 4개 선택' · 채우기가 4칸 모두에 · 범위 유지 · 고른 칸 합치기 → colspan 2 · rowspan 2 · 저장됨",
             B3PG + B3CK + "const T=()=>S.deck.blocks.find(b=>b.type==='table'); const cells=()=>qa('#ed table .pg-cell'); const tds=()=>qa('#ed table td, #ed table th'); { const c0=cells()[0]; c0.focus(); const rg=document.createRange(); rg.selectNodeContents(c0); rg.collapse(false); getSelection().removeAllRanges(); getSelection().addRange(rg); document.dispatchEvent(new Event('selectionchange')); } await w(400); "
             "const td4=tds()[4], r4=td4.getBoundingClientRect(); td4.dispatchEvent(new MouseEvent('mousedown',{bubbles:true,cancelable:true,clientX:r4.left+5,clientY:r4.top+5,button:0,shiftKey:true})); await w(400); "
             "const sel=qa('#ed .pg-csel').length, secs=qa('#sp-props .sec h3').map(h=>h.textContent.trim()); const e1=await ck('[data-pt-fill=\"#e3f2fd\"]'); const filled=T().rows.flatMap(r=>r.cells).filter(c=>c.fill==='#e3f2fd').length, kept=qa('#ed .pg-csel').length; "
             "const e2=await ck('[data-pt-act=merge-sel]'); const t2=T(), c=t2.rows[0].cells[0]; await E.save(); await w(900); const st=q('#status').textContent; "
             "if(!document.body.classList.contains('noside')) q('#sideBtn').click(); await w(200); try{localStorage.removeItem('nexa-pageSideTab');}catch(e){} "  # 다음 시험이 '처음엔 접힘 · 처음 탭 = 요청'을 본다
             "return (sel===4&&secs.some(x=>/칸 4개 선택/.test(x))&&!e1&&filled===4&&kept===4&&!e2&&c.colspan===2&&c.rowspan===2&&st==='저장됨')||JSON.stringify({sel,secs,e1,filled,kept,e2,span:[c.colspan,c.rowspan],rows:t2.rows.map(r=>r.cells.length),st});"),
    ]


def b3_sheet_steps():
    return [step("머리줄(시트) - 내보내기 ▾ 가 메뉴(📊 엑셀 내보내기 (.xlsx) - 바로 받지 않음) · ⋯ = 시트 테마… · 글꼴 세트… · 화면 배치 초기화",
                 B3W + B3MENU + "const has=(L,xs)=>xs.every(x=>L.some(t=>t.includes(x))); await until(()=>window.NexaSheet&&NexaSheet.S.deck,8000); await w(600); const exp=await menu('#exportBtn'), more=await menu('#moreBtn'); const btn=q('#exportBtn').textContent.trim(); "
                 "return (has(exp,['엑셀 내보내기 (.xlsx)'])&&has(more,['시트 테마…','글꼴 세트…','편집기 화면 배치 초기화'])&&/▾/.test(btn))||JSON.stringify({exp,more,btn});")]


# 쪽 미리보기 레일(PG-125 - #rail · Shadow DOM 사본 #railMini · 틀 #railFrames .thumb) - 개발 세션 탐침 rail_probe.py 의 JS + 판정. 문서 pgrail(빈 문서) · pgrail2(표·그림 블록·도형)
RW = ("const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s), qa=(s)=>[...document.querySelectorAll(s)]; const R=(x)=>Math.round(x*10)/10; "
      "await until(()=>window.NexaPageEditor&&NexaPageEditor.S.deck&&NexaPageEditor.rail,8000); await w(700); const E=NexaPageEditor, S=E.S; ")
RAIL2_DOC = [{"id": "q1", "type": "p", "runs": [{"t": "레일 선택자 문서"}]},
             {"id": "qt", "type": "table", "cols": [50, 50], "rows": [{"id": "qr", "cells": [{"id": "qc1", "blocks": [{"id": "qp1", "type": "p", "runs": [{"t": "칸"}]}]}, {"id": "qc2", "blocks": [{"id": "qp2", "type": "p", "runs": []}]}]}]},
             {"id": "q2", "type": "p", "runs": [{"t": "둘째 문단"}]}]
RAIL2_OBJ = [{"id": "qo", "type": "shape", "shape": "rect", "anchor": "q1", "x": 120, "y": 40, "w": 30, "h": 15}]


def rail_steps():
    return [
        step("레일 ① 기본으로 보임(폭 226 · 빈 문서 1쪽 = 틀 1) → 문단 140개 → 쪽 N · 틀 N · Shadow 사본의 쪽 N · 문서의 #ed 는 1개 그대로 · 틀과 사본 쪽 자리 0.5px 안 · 틀 비율 = 용지 비율",
             RW + "try{localStorage.removeItem('nexaPageRail');localStorage.removeItem('nexaPageRailW');}catch(e){} const vis=getComputedStyle(q('#rail')).display!=='none', w0=R(q('#rail').getBoundingClientRect().width), f0n=qa('#railFrames .thumb').length, p0=S.pages; "
                  "for(let i=0;i<140;i++) S.deck.blocks.push({id:'x'+i,type:'p',runs:[{t:'문단 '+i+' - 쪽 미리보기를 채우는 글입니다. 여러 줄이 되도록 조금 길게 적습니다. 가나다라마바사 아자차카타파하.'}]}); "
                  "E.ed.refresh(); E.flow.reflow(); await w(1800); E.rail.draw(); await w(500); "
                  "const sr=q('#railMini').shadowRoot; const fr=qa('#railFrames .thumb'); const f0=fr[0].getBoundingClientRect(); const cs=sr?sr.querySelectorAll('.pg-sheet'):[]; const s0=cs[0]?cs[0].getBoundingClientRect():{}; "
                  "const d={vis,w0,f0n,p0,pages:S.pages,frames:fr.length,shadowPaper:!!(sr&&sr.querySelector('#paper')),clone:cs.length,ed:qa('#ed').length,sheets:qa('#sheets .pg-sheet').length,dpos:[f0.left-s0.left,f0.top-s0.top,f0.width-s0.width,f0.height-s0.height].map(R),ratio:R(f0.height/f0.width),paper:R(S.box.h/S.box.w),num:fr.map(x=>x.querySelector('.num')?x.querySelector('.num').textContent.trim():x.textContent.trim()).join()}; "
                  "return (vis&&Math.abs(w0-226)<=1&&f0n===1&&p0===1&&S.pages>=5&&d.frames===S.pages&&d.shadowPaper&&d.clone===S.pages&&d.ed===1&&d.sheets===S.pages&&d.dpos.every(v=>Math.abs(v)<=0.5)&&Math.abs(d.ratio-d.paper)<=0.02)||JSON.stringify(d);"),
        step("레일 ② 3번째 틀을 누르면 3쪽으로(.cur = 2) · 고른 쪽을 잡아 두는 700ms(엔진 요청 #31) 뒤 맨 위로 스크롤 → 0 · 맨 아래 → 마지막 쪽(레일도 따라 스크롤)",
             RW + "const sc=q('#scroll'); const fr=qa('#railFrames .thumb'); fr[2].click(); await w(500); const c1=[E.rail.page(),qa('#railFrames .thumb.cur').map(x=>x.dataset.i).join()]; await w(500); sc.scrollTop=0; await w(400); const c2=[E.rail.page(),qa('#railFrames .thumb.cur').map(x=>x.dataset.i).join()]; "
                  "sc.scrollTop=sc.scrollHeight; await w(500); const n=fr.length; const c3=[E.rail.page(),qa('#railFrames .thumb.cur').map(x=>x.dataset.i).join(),R(q('#railScroll').scrollTop)]; "
                  "return (c1[0]===2&&c1[1]==='2'&&c2[0]===0&&c2[1]==='0'&&c3[0]===n-1&&c3[1]===String(n-1)&&c3[2]>0)||JSON.stringify({c1,c2,c3,n});"),
        step("레일 ③ 글을 치면 사본이 다시 그려짐(첫 문단 글이 Shadow 사본에 나타남 · 틀 수 그대로)",
             RW + "await until(()=>{const sr=q('#railMini').shadowRoot;return sr&&sr.textContent.includes('레일새글');},6000); await w(300); const sr=q('#railMini').shadowRoot; return (sr.textContent.includes('레일새글')&&qa('#railFrames .thumb').length===S.pages)||JSON.stringify({has:sr.textContent.includes('레일새글'),n:qa('#railFrames .thumb').length,p:S.pages});",
             pre="E.ed.focus();E.ed.select({id:S.deck.blocks[0].id,off:0});", cdp=INS("레일새글"), wait=300),
        step("레일 ④ 폭 - 226 → 오른쪽으로 100px 끌면 326(틀도 넓어짐) · 크게 끌면 480(최대) · 두 번 누르면 226 · ◧ 로 숨김(LS nexaPageRail '0') · Ctrl+Shift+\\ 로 다시(틀 그대로) · 오른쪽 단추 메뉴 5항목",
             RW + "const rw=()=>R(q('#rail').getBoundingClientRect().width); const sp=q('#railSplit'), r=sp.getBoundingClientRect(); const mo=(t,x,tg)=>(tg||window).dispatchEvent(new MouseEvent(t,{bubbles:true,cancelable:true,clientX:x,clientY:r.top+60,button:0})); "
                  "const w0=rw(), fw0=R(q('#railFrames .thumb').getBoundingClientRect().width); mo('mousedown',r.left+3,sp); mo('mousemove',r.left+103); mo('mouseup',r.left+103); await w(500); const w1=rw(), fw1=R(q('#railFrames .thumb').getBoundingClientRect().width), l1=localStorage.getItem('nexaPageRailW'); "
                  "const r2=sp.getBoundingClientRect(); mo('mousedown',r2.left+3,sp); mo('mousemove',r2.left+900); mo('mouseup',r2.left+900); await w(300); const wMax=rw(); sp.dispatchEvent(new MouseEvent('dblclick',{bubbles:true})); await w(500); const w2=rw(); "
                  "q('#railBtn').click(); await w(300); const hid=getComputedStyle(q('#rail')).display, ls=localStorage.getItem('nexaPageRail'); "
                  "document.dispatchEvent(new KeyboardEvent('keydown',{key:'|',code:'Backslash',ctrlKey:true,shiftKey:true,bubbles:true,cancelable:true})); await w(800); const shown=getComputedStyle(q('#rail')).display, nf=qa('#railFrames .thumb').length; "
                  "const f=qa('#railFrames .thumb')[1]; const fr=f.getBoundingClientRect(); f.dispatchEvent(new MouseEvent('contextmenu',{bubbles:true,cancelable:true,clientX:fr.left+10,clientY:fr.top+10})); await w(250); const menu=qa('.menu > *').map(x=>x.textContent.trim()).filter(Boolean); document.body.click(); await w(150); "
                  "const d={w0,w1,fw0,fw1,l1,wMax,w2,hid,ls,shown,nf,pages:S.pages,menu}; "
                  "return (Math.abs(w0-226)<=1&&Math.abs(w1-326)<=2&&fw1>fw0+50&&+l1===Math.round(w1)&&Math.abs(wMax-Math.min(480,Math.round(innerWidth*0.35)))<=1&&Math.abs(w2-226)<=1&&hid==='none'&&ls==='0'&&shown!=='none'&&nf===S.pages&&menu.filter(x=>!/^\\d+쪽/.test(x)).length>=4)||JSON.stringify(d);"),
        step("레일 ⑤ 인쇄 시작(beforeprint) → 쪽 사본(.pg-printpage)에 레일·틀이 없음 · 인쇄 매체에서 레일 숨김 · afterprint 뒤 레일 그대로",
             RW + "window.dispatchEvent(new Event('beforeprint')); await w(500); const pp=qa('#printPages .pg-printpage'); const inPP=pp.some(x=>x.querySelector('#rail,#railMini,#railFrames,.thumb')); return (pp.length===S.pages&&!inPP)||JSON.stringify({n:pp.length,p:S.pages,inPP});"),
        step("  인쇄 매체 → #rail display none",
             RW + "const d=getComputedStyle(q('#rail')).display; return d==='none'||d;", cdp=[{"method": "Emulation.setEmulatedMedia", "params": {"media": "print"}, "wait": 200}]),
        step("  화면 매체 → afterprint → 레일 다시 보임 · 틀 = 쪽 수 · 끝에 레일 폭·숨김 기억을 지운다",
             RW + "window.dispatchEvent(new Event('afterprint')); await w(900); const d=getComputedStyle(q('#rail')).display, n=qa('#railFrames .thumb').length; try{localStorage.removeItem('nexaPageRail');localStorage.removeItem('nexaPageRailW');}catch(e){} return (d!=='none'&&n===S.pages&&!qa('#printPages .pg-printpage').length)||JSON.stringify({d,n,p:S.pages});",
             cdp=[{"method": "Emulation.setEmulatedMedia", "params": {"media": "screen"}, "wait": 200}]),
    ]


def rail2_steps():
    return [step("레일 ⑥ 표·도형이 있는 문서 - 사본은 Shadow DOM 안이라 문서 전체 선택자 개수가 그대로(#ed 1 · 표 1 · 칸 편집기 2 · 개체 1 · [data-id=\"q1\"] 1) · 사본에는 같은 것이 있음",
                 RW + "await w(800); E.rail.draw(); await w(600); const sr=q('#railMini').shadowRoot; "
                      "const d={ed:qa('#ed').length,tbl:qa('table.pg-table').length,cells:qa('.pg-cell').length,obj:qa('.pg-obj').length,id:qa('[data-id=\"q1\"]').length,cTbl:sr?sr.querySelectorAll('table.pg-table').length:-1,cObj:sr?sr.querySelectorAll('.pg-obj').length:-1}; "
                      "return (d.ed===1&&d.tbl===1&&d.cells===2&&d.obj===1&&d.id===1&&d.cTbl===1&&d.cObj===1)||JSON.stringify(d);")]



# 쪽 미리보기 - 새로 연 직후 사본 너비(3ea2bee - 사용자 신고: 새로 고친 직후 사본의 오른쪽이 잘림 · 폭을 조절하면 정상). 문서 pgrail3(130문단 · 8쪽 - 레일에 세로 막대)
#   잼 = .pg-railwrap 의 그려진 너비(종이 너비 × 배율) 대 #railList.clientWidth(1px 안) · 첫 카드 위 ~ 끝 카드 아래 대 사본 높이(1.5px 안) · 카드 수 = 쪽 수
#   고치기 전(main da49ad3): 사본 187 대 칸 172(dW +15 = 막대 폭) 로 재현. 쪽을 줄여 막대가 없어질 때(1쪽)는 3ea2bee 뒤에도 사본 172 대 칸 187 → 73196ba(막대 자리를 늘 비워 둠)로 고침
RAIL3_DOC = [{'id': 'r0', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 0 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r1', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 1 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r2', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 2 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r3', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 3 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r4', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 4 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r5', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 5 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r6', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 6 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r7', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 7 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r8', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 8 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r9', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 9 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r10', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 10 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r11', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 11 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r12', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 12 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r13', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 13 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r14', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 14 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r15', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 15 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r16', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 16 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r17', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 17 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r18', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 18 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r19', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 19 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r20', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 20 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r21', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 21 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r22', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 22 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r23', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 23 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r24', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 24 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r25', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 25 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r26', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 26 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r27', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 27 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r28', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 28 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r29', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 29 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r30', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 30 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r31', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 31 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r32', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 32 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r33', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 33 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r34', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 34 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r35', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 35 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r36', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 36 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r37', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 37 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r38', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 38 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r39', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 39 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r40', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 40 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r41', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 41 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r42', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 42 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r43', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 43 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r44', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 44 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r45', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 45 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r46', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 46 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r47', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 47 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r48', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 48 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r49', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 49 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r50', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 50 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r51', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 51 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r52', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 52 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r53', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 53 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r54', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 54 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r55', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 55 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r56', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 56 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r57', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 57 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r58', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 58 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r59', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 59 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r60', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 60 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r61', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 61 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r62', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 62 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r63', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 63 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r64', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 64 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r65', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 65 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r66', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 66 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r67', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 67 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r68', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 68 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r69', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 69 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r70', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 70 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r71', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 71 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r72', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 72 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r73', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 73 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r74', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 74 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r75', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 75 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r76', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 76 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r77', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 77 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r78', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 78 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r79', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 79 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r80', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 80 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r81', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 81 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r82', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 82 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r83', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 83 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r84', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 84 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r85', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 85 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r86', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 86 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r87', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 87 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r88', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 88 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r89', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 89 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r90', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 90 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r91', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 91 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r92', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 92 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r93', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 93 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r94', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 94 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r95', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 95 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r96', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 96 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r97', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 97 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r98', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 98 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r99', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 99 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r100', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 100 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r101', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 101 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r102', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 102 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r103', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 103 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r104', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 104 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r105', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 105 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r106', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 106 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r107', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 107 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r108', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 108 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r109', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 109 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r110', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 110 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r111', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 111 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r112', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 112 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r113', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 113 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r114', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 114 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r115', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 115 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r116', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 116 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r117', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 117 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r118', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 118 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r119', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 119 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r120', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 120 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r121', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 121 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r122', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 122 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r123', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 123 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r124', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 124 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r125', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 125 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r126', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 126 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r127', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 127 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r128', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 128 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}, {'id': 'r129', 'type': 'p', 'runs': [{'t': '새로 연 직후 문단 129 - 쪽 미리보기의 세로 막대가 생기도록 여러 쪽을 채우는 글입니다. 가나다라마바사 아자차카타파하 다시 한 번 길게.'}]}]
RAIL3_PRE = 'const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s), qa=(s)=>[...document.querySelectorAll(s)]; const R=(x)=>Math.round(x*10)/10; await until(()=>window.NexaPageEditor&&NexaPageEditor.S.deck&&NexaPageEditor.rail,8000); const E=NexaPageEditor, S=E.S; '
RAIL3_MEAS = "const M=()=>{ const sr=q('#railMini').shadowRoot, wrap=sr&&sr.querySelector('.pg-railwrap'), fr=qa('#railFrames .thumb'), list=q('#railList'), rs=q('#railScroll'); if(!wrap||!fr.length) return {none:true}; const wr=wrap.getBoundingClientRect(), f0=fr[0].getBoundingClientRect(), fl=fr[fr.length-1].getBoundingClientRect(); return {wrapW:R(wr.width), listW:list.clientWidth, dW:R(wr.width-list.clientWidth), wrapH:R(wr.height), frameSpan:R(fl.bottom-f0.top), dH:R(wr.height-(fl.bottom-f0.top)), thumbH:R(f0.height), n:fr.length, pages:S.pages, bar:rs.scrollHeight>rs.clientHeight, miniW:R(q('#railMini').getBoundingClientRect().width)}; }; const ok=(m)=>!m.none&&Math.abs(m.dW)<=1&&Math.abs(m.dH)<=1.5&&m.n===m.pages; "


def rail3_steps():
    return [step("레일 ⑦ 여러 쪽 문서를 새로 연 직후(그리기를 다시 부르지 않음) - 사본 너비 = 칸 너비(1px 안 · 세로 막대가 생긴 뒤 배율) · 카드 자리 = 사본 높이 · 카드 수 = 쪽 수(6쪽 이상 · 레일에 세로 막대)",
                 RAIL3_PRE + RAIL3_MEAS + "await until(()=>qa('#railFrames .thumb').length>=6,8000); await w(1500); const m=M(); return (ok(m)&&m.bar&&m.pages>=6)||JSON.stringify(m);"),
            step("레일 ⑧ 1쪽으로 줄여 레일 막대가 없어져도 사본 너비 = 칸 너비 · 카드 높이 맞음(73196ba - 막대 자리를 늘 비워 둠 · scrollbar-gutter stable)",
                 RAIL3_PRE + RAIL3_MEAS + "S.deck.blocks=S.deck.blocks.slice(0,1); E.ed.refresh(); E.flow.reflow(); await until(()=>S.pages===1&&qa('#railFrames .thumb').length===1,6000); await w(1200); const m=M(); return (ok(m)&&!m.bar)||JSON.stringify(m);"),
            step("레일 ⑨ 다시 여러 쪽(막대 다시 생김) → 사본 너비 맞음 · 레일 폭을 80px 넓혀도 맞음(칸이 50px 넘게 넓어짐) · 끝에 폭 기억 지움 · 1쪽으로 돌림",
                 RAIL3_PRE + RAIL3_MEAS + "for(let i=0;i<70;i++) S.deck.blocks.push({id:'y'+i,type:'p',runs:[{t:'다시 늘린 문단 '+i+' - 쪽 미리보기 막대가 다시 생기도록 길게 적습니다. 가나다라마바사 아자차카타파하.'}]}); E.ed.refresh(); E.flow.reflow(); await until(()=>S.pages>=6&&qa('#railFrames .thumb').length===S.pages,8000); await w(1200); const m1=M(); const sp=q('#railSplit'), r=sp.getBoundingClientRect(); const mo=(t,x,tg)=>(tg||window).dispatchEvent(new MouseEvent(t,{bubbles:true,cancelable:true,clientX:x,clientY:r.top+60,button:0})); mo('mousedown',r.left+3,sp); mo('mousemove',r.left+83); mo('mouseup',r.left+83); await w(1200); const m2=M(); sp.dispatchEvent(new MouseEvent('dblclick',{bubbles:true})); await w(300); try{localStorage.removeItem('nexaPageRailW');localStorage.removeItem('nexaPageRail');}catch(e){} S.deck.blocks=S.deck.blocks.slice(0,1); E.ed.refresh(); E.flow.reflow(); await w(300); return (ok(m1)&&m1.bar&&ok(m2)&&m2.bar&&m2.listW>m1.listW+50)||JSON.stringify({m1,m2});")]


# 페이지 표 3차(PG-123 - 행/열/표 통째 고르기 · 칸별 테두리) - 개발 세션 탐침 tbl3_probe.py 의 JS + 판정. 문서 pgcell3(문단 1 + 3×3 표를 시험에서 넣음)
T3 = ("const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s), qa=(s)=>[...document.querySelectorAll(s)]; "
      "await until(()=>window.NexaPageEditor&&NexaPageEditor.S.deck,8000); await w(500); const E=NexaPageEditor, S=E.S; if(document.body.classList.contains('noside')) q('#sideBtn').click(); await w(200); q('#sideTabs [data-stab=props]').click(); await w(200); "
      "const ck=async(s)=>{ const b=q('#sp-props '+s); if(!b) return 'none:'+s; b.dispatchEvent(new MouseEvent('mousedown',{bubbles:true,cancelable:true})); b.click(); await w(350); return ''; }; "
      "const T=()=>S.deck.blocks.find(b=>b.type==='table'); const B=(r,c)=>(T().rows[r].cells[c].border||null); const tds=()=>qa('#ed table td, #ed table th'); const sel=()=>qa('#ed .pg-csel').length; "
      "const foc=async(i)=>{ qa('#ed table .pg-cell')[i].focus(); await w(300); }; const J=(x)=>JSON.stringify(x); "
      # 0.26.7(PG-134 ⑤): 칸 절 테두리 = 분리형 단추 하나(▾ data-bdmenu = 공용 테두리 창 .menu.nx-border) - 마지막 테두리를 v 로 맞추고 ▾ → 창의 어디에(v.where) 한 자리
      "const dlgB=()=>q('.menu.nx-border'); const TK={w:1.5,c:'#333333'}; "
      "const bdv=async(v)=>{ NexaColor.setBorder(v); await w(80); const e=await ck('[data-bdmenu]'); if(e) return e; for(let i=0;i<30&&!dlgB();i++) await w(100); const d=dlgB(); if(!d) return 'no dialog'; const b=d.querySelector('[data-nbd-w=\"'+v.where+'\"]'); if(!b) return 'no where '+v.where; b.click(); await w(400); return dlgB()?'still open':''; }; "
      "const THK=(where)=>bdv({where,w:1.5,c:'#333333',dash:'solid'}); ")


def tbl3_steps():
    return [
        step("표 3차 ① 통째 고르기 - 3×3 표 가운데 칸에서 행 → 3칸 · 열 → 3칸 · 표 전체 → 9칸(td.pg-csel) · 속성 탭 '칸 9개 선택' · 테두리 = 분리형 단추 하나(왼쪽 data-bdlast · ▾ data-bdmenu - 0.26.7 · 옛 [기본][바깥 굵게][아래 굵게][없음] 단추 없음) · 마지막 테두리 적어 둠",
             T3 + "window.prompt=()=>'3×3'; E.ed.focus(); const p0=q('#ed > .pg-p'); const rg=document.createRange(); rg.selectNodeContents(p0); rg.collapse(false); getSelection().removeAllRanges(); getSelection().addRange(rg); await w(150); q('[data-act=table]').click();await new Promise(r=>setTimeout(r,250));[...document.querySelectorAll('.menu button')].find(b=>b.textContent.trim().startsWith('크기 직접 입력')).click(); await w(600); "
                  "await foc(4); const e1=await ck('[data-pt-sel=row]'); const row=sel(); await foc(4); const e2=await ck('[data-pt-sel=col]'); const col=sel(); await foc(4); const e3=await ck('[data-pt-sel=table]'); const all=sel(); "
                  "const head=/칸 9개 선택/.test(q('#sp-props').textContent); const bd={old:qa('#sp-props [data-pt-bd],#sp-props [data-pt-bdx],#sp-props [data-ptb]').length,menu:!!q('#sp-props [data-bdmenu]'),last:!!q('#sp-props [data-bdlast]')}; sessionStorage.setItem('t3_last', localStorage.getItem('nexa-last-colors')==null?'-':localStorage.getItem('nexa-last-colors')); "
                  "return (!e1&&!e2&&!e3&&T().rows.length===3&&row===3&&col===3&&all===9&&head&&bd.old===0&&bd.menu&&bd.last)||J({e1,e2,e3,row,col,all,head,bd});"),
        step("표 3차 ② 바깥 굵게(9칸 - 테두리 창 '바깥' 1.5pt 실선 #333333 · 0.26.7 부터 저장은 {w:1.5, c:'#333333'} - 'thick' 은 옛 문서만) - 모서리 칸만 바깥 두 변 · 가장자리 칸은 한 변 · 가운데 칸은 border 없음 · 화면 굵은 선 2px · 안쪽 선 1px · 고른 범위(9칸)가 남음",
             T3 + "const e=await THK('box'); await w(300); const m={c00:B(0,0),c01:B(0,1),c11:B(1,1),c22:B(2,2),c12:B(1,2)}; const cs=(i)=>getComputedStyle(tds()[i]); "
                  "const css={top0:cs(0).borderTopWidth,left0:cs(0).borderLeftWidth,bot8:cs(8).borderBottomWidth,right8:cs(8).borderRightWidth,midTop:cs(4).borderTopWidth,col0:cs(0).borderTopColor}; const kept=sel(); "
                  "const px=(v)=>parseFloat(v); "
                  "return (!e&&J(m.c00)===J({top:TK,left:TK})&&J(m.c01)===J({top:TK})&&m.c11===null&&J(m.c22)===J({bottom:TK,right:TK})&&J(m.c12)===J({right:TK})&&px(css.top0)>=1.9&&px(css.left0)>=1.9&&px(css.bot8)>=1.9&&px(css.right8)>=1.9&&px(css.midTop)<=1.1&&kept===9)||J({e,m,css,kept});"),
        step("표 3차 ③ 한 칸(가운데 칸을 눌러 범위가 풀림 · 0칸) - 창 모양 '없음' '모두' → 네 변 none · 화면 hidden / '아래' 1.5pt #333333 → bottom 만(나머지 none 그대로) / '바깥' → 네 변 / '지우기' → border 키 없음(표 기본 선) · 이웃 칸(모서리 · 오른쪽 칸)은 그대로",
             T3 + "const pc=qa('#ed table .pg-cell')[4]; pc.dispatchEvent(new MouseEvent('mousedown',{bubbles:true,cancelable:true,button:0})); pc.dispatchEvent(new MouseEvent('mouseup',{bubbles:true,button:0})); await foc(4); const one=sel(); const e1=await bdv({where:'all',w:1.5,c:'#333333',dash:'none'}); const n=B(1,1), st=tds()[4].style.borderTopStyle; const e2=await THK('bottom'); const bo=B(1,1); "
                  "const e3=await THK('box'); const bx=B(1,1); const e4=await bdv({where:'clear',w:1.5,c:'#333333',dash:'solid'}); const cl=B(1,1), nokey=!('border' in T().rows[1].cells[1]); const nb=B(0,0), nr=B(1,2); "
                  "const SK=(o)=>J(o&&typeof o==='object'?Object.keys(o).sort().reduce((a,k)=>(a[k]=o[k],a),{}):o); "
                  "return (!e1&&!e2&&!e3&&!e4&&one===0&&SK(n)===SK({top:'none',right:'none',bottom:'none',left:'none'})&&st==='hidden'&&SK(bo)===SK({top:'none',right:'none',bottom:TK,left:'none'})&&SK(bx)===SK({top:TK,right:TK,bottom:TK,left:TK})&&cl===null&&nokey&&J(nb)===J({top:TK,left:TK})&&J(nr)===J({right:TK}))||J({one,e1,e2,e3,e4,n,st,bo,bx,cl,nokey,nb,nr});"),
        step("표 3차 ④ 칸 메뉴 - '행 전체 고르기 · 열 전체 고르기 · 표 전체 고르기' 3항목 · 첫 칸에서 열 전체 → 3칸 · 표 전체 → 9칸",
             T3 + "const cm=async(i)=>{ const td=tds()[i]; const r=td.getBoundingClientRect(); td.dispatchEvent(new MouseEvent('contextmenu',{bubbles:true,cancelable:true,clientX:r.left+5,clientY:r.top+5})); await w(300); const g=qa('.menu button[data-sub]').find(b=>/고르기/.test(b.textContent)); if(g){ g.click(); await w(200); } return qa('.menu button'); }; "
                  "let bs=await cm(0); const items=bs.map(b=>b.textContent.trim()).filter(x=>/전체 고르기/.test(x)); const mc=bs.find(b=>b.textContent.includes('열 전체 고르기')); if(mc) mc.click(); await w(400); const col=sel(); "
                  "bs=await cm(0); const mt=bs.find(b=>b.textContent.includes('표 전체 고르기')); if(mt) mt.click(); await w(400); const all=sel(); "
                  "return (items.join()==='행 전체 고르기,열 전체 고르기,표 전체 고르기'&&col===3&&all===9)||J({items,col,all});"),
        step("표 3차 ⑤ 저장 → 서버 문서의 칸 border 가 화면 모형과 같음(형식 검사 통과) · 다시 그린 화면도 굵은 선 · 끝에 옆 패널 기억(nexaPageSide · 탭 nexa-pageSideTab)을 지우고 마지막 테두리를 ① 전으로 되돌린다(뒤 단계는 접힌 패널에서 시작)",
             T3 + "await E.save(); await w(900); const st=q('#status').textContent; const d=await (await fetch('/api/deck/pgcell3',{cache:'no-store'})).json(); const t=(d.blocks||[]).find(b=>b.type==='table')||{rows:[]}; "
                  "const srv=t.rows.map(r=>r.cells.map(c=>J(c.border||null))).flat(), mine=T().rows.map(r=>r.cells.map(c=>J(c.border||null))).flat(); E.ed.refresh(); await w(500); const top0=parseFloat(getComputedStyle(tds()[0]).borderTopWidth); try{localStorage.removeItem('nexaPageSide');localStorage.removeItem('nexa-pageSideTab'); const l=sessionStorage.getItem('t3_last'); if(l!=null){ if(l==='-') localStorage.removeItem('nexa-last-colors'); else localStorage.setItem('nexa-last-colors',l); sessionStorage.removeItem('t3_last'); }}catch(e){} "
                  "return (st==='저장됨'&&srv.length===9&&J(srv)===J(mine)&&srv[0]===J({top:TK,left:TK})&&top0>=1.9)||J({st,srv,mine,top0});"),
    ]


# 쪽 미리보기 배지(3ecceb1 - 쪽 카드의 요청N · 처리N · 변경N) - 실제 흐름: 요청 보내기 → 세션 상태 바꿈(요청 파일 API) → 다른 창 저장(밖의 변경) → 확인함. 문서 pgbadge(문단 140개 · 여러 쪽)
BADGE_DOC = [{"id": f"x{i}", "type": "p", "runs": [{"t": f"문단 {i} - 쪽 미리보기 배지를 보는 글입니다. 여러 줄이 되도록 조금 길게 적습니다. 가나다라마바사 아자차카타파하."}]} for i in range(140)]
BW = ("const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s), qa=(s)=>[...document.querySelectorAll(s)]; "
      "await until(()=>window.NexaPageEditor&&NexaPageEditor.S.deck&&NexaPageEditor.rail&&NexaPageEditor.side&&NexaPageEditor.side(),8000); await w(900); const E=NexaPageEditor, S=E.S, SD=E.side(); "
      "if(document.body.classList.contains('noside')) q('#sideBtn').click(); await w(200); "
      "const reqs=async()=>(await (await fetch('/api/requests/'+S.id,{cache:'no-store'})).json()); const J=(x)=>JSON.stringify(x); "
      "const bd=()=>qa('#railFrames .thumb').map(t=>({i:+t.dataset.i,b:[...t.querySelectorAll('.badges .bd')].map(x=>x.className.replace('bd ','')+':'+x.textContent)})).filter(x=>x.b.length); "
      "const pg=(id)=>{ const el=q('#ed > [data-id=\"'+id+'\"]'); const y=el.getBoundingClientRect().top; let k=0; qa('#sheets .pg-sheet').forEach((s,i)=>{ if(s.getBoundingClientRect().top<=y+1) k=i; }); return k; }; "
      "const upd=(id,st)=>fetch('/api/requests/'+S.id,{method:'POST',headers:{'Content-Type':'application/json'},body:J({action:'update',id,status:st})}); ")


def badge_steps():
    return [
        step("배지 ① 처음엔 배지 0 · x60 문단을 고르고 요청 보내기 → 그 쪽 카드에만 '요청1'(요청 파일에 open · element x60) · 배지 높이 18px",
             BW + "const n0=qa('#railFrames .bd').length; SD.showTab('reqs'); await w(200); E.ed.focus(); E.ed.select({id:'x60',off:0},{id:'x60',off:2}); await w(150); "
                  "q('#reqText').value='배지 시험 요청'; q('#reqSend').click(); await until(async()=>(await reqs()).length===1,8000); const r=(await reqs())[0]||{}; await until(()=>bd().length===1,6000); await w(200); "
                  "const got=bd(), want=[{i:pg('x60'),b:['req:요청1']}], h=q('#railFrames .bd')?getComputedStyle(q('#railFrames .bd')).height:''; "
                  "return (S.pages>=5&&n0===0&&r.status==='open'&&r.element==='x60'&&J(got)===J(want)&&h==='18px')||J({pages:S.pages,n0,r,got,want,h});"),
        step("배지 ② 세션이 요청을 working 으로 바꾸면(요청 파일) 그 카드의 배지가 '처리1' 로(요청 배지는 없어짐)",
             BW + "const r=(await reqs())[0]; await upd(r.id,'working'); await until(()=>J(bd())===J([{i:pg('x60'),b:['work:처리1']}]),12000); const got=bd(); "
                  "return J(got)===J([{i:pg('x60'),b:['work:처리1']}])||J({got,p:pg('x60')});"),
        step("배지 ③ 다른 창(다른 탭 id)이 x120 을 고쳐 저장 → 밖의 변경으로 다시 읽음 · x120 쪽 카드에 '변경1' · 처리1 은 그대로 · 저장 뒤 100ms 간격 표본에 틀린 쪽에 붙은 배지 0(967391d - 쪽 나눔이 자리를 잡은 뒤에 센다)",
             BW + "const r=await fetch('/api/deck/'+S.id,{cache:'no-store'}),v=r.headers.get('X-Deck-Version'),d=await r.json(); d.blocks.find(b=>b.id==='x120').runs=[{t:'X120Z 다른 창 고침'}]; "
                  "await fetch('/api/deck/'+S.id+'?base='+v+'&merge=1',{method:'PUT',headers:{'Content-Type':'application/json','X-Nexa-Tab':'zz-badge-tab'},body:J(d)}); "
                  "const smp=[]; const t0=Date.now(); let seen=0; while(Date.now()-t0<12000){ const b=bd(); smp.push(J(b)); if(b.some(x=>x.b.some(y=>/^chg:/.test(y)))){ if(!seen) seen=Date.now(); else if(Date.now()-seen>1500) break; } await w(100); } "
                  "const got=bd(), pc=pg('x120'), pw=pg('x60'); const fin=J([{i:pw,b:['work:처리1']},{i:pc,b:['chg:변경1']}].sort((m,n)=>m.i-n.i)), workOnly=J([{i:pw,b:['work:처리1']}]); "
                  "const wrong=[...new Set(smp.filter(x=>x!==fin&&x!==workOnly&&x!=='[]'))]; const chg=got.filter(x=>x.b.some(y=>/^chg:/.test(y))); "
                  "return (J(got)===fin&&chg.length===1&&pc!==pw&&seen&&wrong.length===0)||J({got,pc,pw,n:smp.length,wrong:wrong.slice(0,3)});"),
        step("배지 ④ 변경 탭 [확인함] → 변경 배지 없어짐 · 문서 전체 요청을 보내도 배지 없음 · 첫 요청을 done 으로 → 배지 0 · 배지 상자(.badges) 0 · 끝에 옆 패널 기억을 지운다",
             BW + "SD.showTab('chg'); await SD.loadChanges(); await w(400); q('#sp-chg [data-chg-seen]').click(); await until(()=>!bd().some(x=>x.b.some(y=>/^chg:/.test(y))),6000); const a=bd(); "
                  "SD.showTab('reqs'); await w(200); q('#reqWhole').click(); q('#reqText').value='전체 맞춤법'; q('#reqSend').click(); await until(async()=>(await reqs()).length===2,8000); q('#reqWhole').click(); await w(1500); const b=bd(); "
                  "const r=(await reqs()).find(x=>x.element==='x60'); await upd(r.id,'done'); await until(()=>bd().length===0,12000); await w(300); const c=bd(), boxes=qa('#railFrames .badges').length; "
                  "try{localStorage.removeItem('nexaPageSide');localStorage.removeItem('nexa-pageSideTab');}catch(e){} "
                  "return (J(a)===J([{i:pg('x60'),b:['work:처리1']}])&&J(b)===J(a)&&c.length===0&&boxes===0)||J({a,b,c,boxes});"),
    ]


# 그림 배치 '옆으로 흐름'(2cf1c00 - wrap square · side · 문단 ::before float) - 개발 세션 탐침 wrapsq_probe.py 의 JS + 판정. 문서 pgwrapsq(짧은 문단 + 긴 문단 둘)
SQ_LONG = "긴 문단 글입니다. 그림 옆으로 글이 흐르는지 보려고 여러 줄이 되도록 길게 적습니다. " * 9
SQ_DOC = [{"id": "a0", "type": "p", "runs": [{"t": "첫 문단"}]}, {"id": "a1", "type": "p", "runs": [{"t": SQ_LONG}]}, {"id": "a2", "type": "p", "runs": [{"t": SQ_LONG}]}]
SQW = ("const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s), qa=(s)=>[...document.querySelectorAll(s)]; const R=(x)=>Math.round(x*10)/10; const J=(x)=>JSON.stringify(x); "
       "await until(()=>window.NexaPageEditor&&NexaPageEditor.S.deck,8000); await w(700); const E=NexaPageEditor, S=E.S; if(document.body.classList.contains('noside')) q('#sideBtn').click(); await w(200); q('#sideTabs [data-stab=props]').click(); await w(200); "
       "const ck=async(s)=>{ const b=q('#sp-props '+s); if(!b) return 'none:'+s; b.dispatchEvent(new MouseEvent('mousedown',{bubbles:true,cancelable:true})); b.click(); await w(500); return ''; }; "
       "const objs=()=>S.deck.objects||[]; const pick=async()=>{ const o=q('#objs .pg-obj.image, #objsBack .pg-obj.image')||q('.pg-obj.image'); const r=o.getBoundingClientRect(); o.dispatchEvent(new PointerEvent('pointerdown',{bubbles:true,button:0,clientX:r.left+3,clientY:r.top+3,pointerId:1})); window.dispatchEvent(new PointerEvent('pointerup',{bubbles:true,pointerId:1})); await w(400); }; "
       "const lines=(el)=>{ const r=document.createRange(); r.selectNodeContents(el); return [...r.getClientRects()].filter(x=>x.width>2); }; "
       "const geo=(root,img)=>{ const o=objs()[0]; const a=root.querySelector('[data-id=\"'+o.anchor+'\"]'), ar=a.getBoundingClientRect(), im=img.getBoundingClientRect(), ls=lines(a); const bes=ls.filter(x=>x.top<im.bottom-2), und=ls.filter(x=>x.top>=im.bottom); "
       "return {fl:a.dataset.fl||null, top:R(im.top-ar.top), left:R(im.left-ar.left), right:R(ar.right-im.right), besL:bes.length?R(Math.min(...bes.map(x=>x.left))-im.right):null, besR:bes.length?R(im.left-Math.max(...bes.map(x=>x.right))):null, undL:und.length?R(Math.min(...und.map(x=>x.left))-ar.left):null, n:[bes.length,und.length]}; }; "
       "const mkPng=async(wd,ht)=>{ const c=document.createElement('canvas'); c.width=wd; c.height=ht; const g=c.getContext('2d'); g.fillStyle='#3d55cc'; g.fillRect(0,0,wd,ht); const b=await new Promise(r=>c.toBlob(r,'image/png')); return new File([b],'image.png',{type:'image/png'}); }; ")


def wrapsq_steps():
    return [
        step("옆으로 흐름 ① 본문 그림(붙여넣기) → 속성 '옆으로 흐름' - 다음 문단(a1)에 매임 · rel para · y 0 · side 왼쪽(적지 않음) · 문단 data-fl left · 그림이 문단 왼쪽 위(0.5px 안) · 그림 옆 줄은 그림과 겹치지 않음 · 그림 아래 줄은 온 너비(왼쪽 1px 안) · 본문 그림 블록 0",
             SQW + "E.ed.focus(); const p0=q('#ed > [data-id=a0]'); const rg=document.createRange(); rg.selectNodeContents(p0); rg.collapse(false); getSelection().removeAllRanges(); getSelection().addRange(rg); await w(200); "
                   "const dt=new DataTransfer(); dt.items.add(await mkPng(240,180)); p0.dispatchEvent(new ClipboardEvent('paste',{clipboardData:dt,bubbles:true,cancelable:true})); await until(()=>S.deck.blocks.some(b=>b.type==='image'),6000); await w(500); "
                   "q('#ed > .pg-image').dispatchEvent(new MouseEvent('mousedown',{bubbles:true,cancelable:true})); await w(300); const places=qa('#sp-props [data-pb-place]').map(b=>b.dataset.pbPlace).join(); const e1=await ck('[data-pb-place=square]'); await w(700); "
                   "const o=objs()[0]||{}; const g=geo(document.querySelector('#ed'),q('.pg-obj.image')); const seg=qa('#sp-props [data-po-side]').map(b=>b.dataset.poSide+(b.classList.contains('on')?'*':'')).join(), pl=qa('#sp-props [data-po-place]').map(b=>b.dataset.poPlace+(b.classList.contains('on')?'*':'')).join(); "
                   "return (places.includes('square')&&!e1&&o.wrap==='square'&&o.rel==='para'&&o.anchor==='a1'&&o.y===0&&!o.side&&g.fl==='left'&&Math.abs(g.top)<=0.5&&Math.abs(g.left)<=0.5&&g.besL>=0&&g.undL!==null&&Math.abs(g.undL)<=1&&g.n[0]>=3&&g.n[1]>=3&&!S.deck.blocks.some(b=>b.type==='image')&&seg==='left*,right'&&pl.includes('square*'))||J({places,e1,o,g,seg,pl});"),
        step("옆으로 흐름 ② 놓는 쪽 오른쪽 → side right · data-fl right · 그림이 문단 오른쪽 위(0.5px 안) · 옆 줄의 오른쪽 끝이 그림 왼쪽보다 앞 · 아래 줄은 온 너비 · 다시 왼쪽 → side 지워짐",
             SQW + "await pick(); const e1=await ck('[data-po-side=right]'); await w(500); const o=objs()[0]; const g=geo(document.querySelector('#ed'),q('.pg-obj.image')); "
                   "await pick(); const e2=await ck('[data-po-side=left]'); await w(500); const back=objs()[0].side||null, fl2=q('#ed > [data-id=a1]').dataset.fl; await pick(); await ck('[data-po-side=right]'); await w(500); "
                   "return (!e1&&!e2&&o.side==='right'&&g.fl==='right'&&Math.abs(g.top)<=0.5&&Math.abs(g.right)<=0.5&&g.besR>=0&&g.undL!==null&&Math.abs(g.undL)<=1&&back===null&&fl2==='left'&&objs()[0].side==='right')||J({e1,e2,o,g,back,fl2});"),
        step("옆으로 흐름 ③ 인쇄 시작(beforeprint) → 쪽 사본(.pg-printpage)이 생김 · 사본에 그림 개체가 있음",
             SQW + "window.dispatchEvent(new Event('beforeprint')); await w(700); const n=qa('#printPages .pg-printpage').length, img=!!q('#printPages .pg-obj.image'); return (n>=1&&img)||J({n,img});"),
        step("  인쇄 매체에서 사본의 흐름이 화면과 같음 - 사본의 a1 문단 data-fl right · 사본의 그림이 그 문단 오른쪽 위(0.5px 안) · 옆 줄이 그림과 겹치지 않음 · 아래 줄 온 너비",
             SQW + "const pp=q('#printPages'); const img=pp.querySelector('.pg-obj.image'); const g=geo(pp,img); return (g.fl==='right'&&Math.abs(g.top)<=0.5&&Math.abs(g.right)<=0.5&&g.besR!==null&&g.besR>=0&&g.undL!==null&&Math.abs(g.undL)<=1&&g.n[0]>=3&&g.n[1]>=1)||J(g);",
             cdp=[{"method": "Emulation.setEmulatedMedia", "params": {"media": "print"}, "wait": 300}]),
        step("  화면 매체 → afterprint → 사본 없음",
             SQW + "window.dispatchEvent(new Event('afterprint')); await w(600); const n=qa('#printPages .pg-printpage').length; return n===0||J({n});",
             cdp=[{"method": "Emulation.setEmulatedMedia", "params": {"media": "screen"}, "wait": 200}]),
        step("옆으로 흐름 ④ 매인 문단(a1)에 커서를 두고 글머리 기호(•) → 목록 문단에도 흐름(598e363 - 전에는 쓰지 않음): data-fl right 그대로 · 그림 자리 = ::before float right · 글머리 = ::after(absolute) · 다시 눌러 풀면 보통 문단의 흐름",
             SQW + "const sel=async()=>{ E.ed.focus(); E.ed.select({id:'a1',off:3}); await w(200); }; await sel(); q('[data-list=bullet]').click(); await w(800); const a=q('#ed > [data-id=a1]'); const li=a.classList.contains('pg-li'), fl=a.dataset.fl||null, lst=(S.deck.blocks.find(x=>x.id==='a1')||{}).list; "
                   "const bf=getComputedStyle(a,'::before'), af=getComputedStyle(a,'::after'); const pse={bfFloat:bf.float, afPos:af.position, afContent:af.content}; "
                   "await sel(); q('[data-list=bullet]').click(); await w(800); const b=q('#ed > [data-id=a1]'); const li2=b.classList.contains('pg-li'), fl2=b.dataset.fl||null; "
                   "return (li&&!!lst&&fl==='right'&&pse.bfFloat==='right'&&pse.afPos==='absolute'&&pse.afContent!=='none'&&pse.afContent!=='normal'&&!li2&&fl2==='right')||J({li,lst,fl,pse,li2,fl2});"),
        step("옆으로 흐름 ⑤ 글 앞으로 바꾸면 wrap · side · data-fl 지워짐 · 저장 → 서버 문서도 같음(형식 검사 통과) · 끝에 옆 패널 기억을 지운다",
             SQW + "await pick(); const e1=await ck('[data-po-place=front]'); await w(500); const o=objs()[0]; const fl=qa('#ed > [data-fl]').length; await E.save(); await w(900); const st=q('#status').textContent; const d=await (await fetch('/api/deck/'+S.id,{cache:'no-store'})).json(); const so=(d.objects||[])[0]||{}; "
                   "try{localStorage.removeItem('nexaPageSide');localStorage.removeItem('nexa-pageSideTab');}catch(e){} "
                   "return (!e1&&!o.wrap&&!o.side&&fl===0&&st==='저장됨'&&so.type==='image'&&!so.wrap&&!so.side)||J({e1,o,fl,st,so});"),
    ]


# 그림 '글자처럼'(f2de9c0 · PG-126 - 글 조각 {t: U+FFFC, img}) - 개발 세션 탐침 imgrun_probe.py 의 JS + 판정 + 화살표·Delete(CDP 키) · 맨 끝 그림 뒤 치기 · 배치 오가기 · 찾아 바꾸기 · 인쇄 사본. 문서 pgimgrun
IR_LONG = "긴 문단 글입니다. 줄이 여러 개가 되도록 길게 적습니다. " * 8
IR_DOC = [{"id": "a0", "type": "p", "runs": [{"t": "그림 앞 글 "}]}, {"id": "a1", "type": "p", "runs": [{"t": IR_LONG}]}, {"id": "a2", "type": "p", "runs": [{"t": "끝 문단"}]}]
IRW = ("const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s), qa=(s)=>[...document.querySelectorAll(s)]; const R=(x)=>Math.round(x*10)/10; const J=(x)=>JSON.stringify(x); "
       "await until(()=>window.NexaPageEditor&&NexaPageEditor.S.deck,8000); await w(600); const E=NexaPageEditor, S=E.S, T=NexaText; if(document.body.classList.contains('noside')) q('#sideBtn').click(); await w(200); q('#sideTabs [data-stab=props]').click(); await w(200); "
       "const ck=async(s)=>{ const b=q('#sp-props '+s); if(!b) return 'none:'+s; b.dispatchEvent(new MouseEvent('mousedown',{bubbles:true,cancelable:true})); b.click(); await w(500); return ''; }; "
       "const mkPng=async(wd,ht)=>{ const c=document.createElement('canvas'); c.width=wd; c.height=ht; const g=c.getContext('2d'); g.fillStyle='#3d55cc'; g.fillRect(0,0,wd,ht); const b=await new Promise(r=>c.toBlob(r,'image/png')); return new File([b],'image.png',{type:'image/png'}); }; "
       "const blk=(id)=>S.deck.blocks.find(b=>b.id===id); const imgOff=(runs)=>{ let o=0; for(const r of runs||[]){ if(r.img) return o; o+=r.t.length; } return -1; }; const nImg=(runs)=>(runs||[]).filter(r=>r.img).length; "
       "const caret=(el,atEnd)=>{ const rg=document.createRange(); rg.selectNodeContents(el); rg.collapse(!atEnd); getSelection().removeAllRanges(); getSelection().addRange(rg); }; "
       "const bi=(host,type,data)=>host.dispatchEvent(new InputEvent('beforeinput',{inputType:type,data:data===undefined?null:data,bubbles:true,cancelable:true})); "
       "const domLen=(id)=>{ const el=q('#ed > [data-id=\"'+id+'\"]'); return el?el.textContent.length:-1; }; const off=()=>{ const s=E.ed.selection(); return s?s.f.id+':'+s.f.off:null; }; "
       "const pickRun=async(id)=>{ const sp=q('#ed > [data-id=\"'+id+'\"] .nt-img'); sp.dispatchEvent(new MouseEvent('mousedown',{bubbles:true,cancelable:true,button:0})); await w(400); }; "
       "const pickObj=async()=>{ const o=q('.pg-obj.image'); const r=o.getBoundingClientRect(); o.dispatchEvent(new PointerEvent('pointerdown',{bubbles:true,button:0,clientX:r.left+3,clientY:r.top+3,pointerId:1})); window.dispatchEvent(new PointerEvent('pointerup',{bubbles:true,pointerId:1})); await w(400); }; ")
IR_PRE = ("const blk=(id)=>S.deck.blocks.find(b=>b.id===id); const imgOff=(runs)=>{ let o=0; for(const r of runs||[]){ if(r.img) return o; o+=r.t.length; } return -1; }; "
          "E.ed.focus(); E.ed.select({id:'a0',off:imgOff(blk('a0').runs)});")
_KEY = lambda k, code, vk: [{"method": "Input.dispatchKeyEvent", "params": {"type": "rawKeyDown", "key": k, "code": code, "windowsVirtualKeyCode": vk, "nativeVirtualKeyCode": vk}, "wait": 20},  # noqa: E731
                            {"method": "Input.dispatchKeyEvent", "params": {"type": "keyUp", "key": k, "code": code, "windowsVirtualKeyCode": vk, "nativeVirtualKeyCode": vk}, "wait": 150}]


def imgrun_steps():
    return [
        step("글자처럼 ① 본문 그림(붙여넣기) → 속성 배치 '글자처럼'(배치 6가지 - 글자처럼이 맨 앞) - 그림 블록 0 · a0 문단 안 span.nt-img(고른 표시 .sel) · 앞 글과 같은 줄 · 모형 길이 = DOM 길이 · 속성 탭 '그림 (글자처럼)'",
             IRW + "E.ed.focus(); const p0=q('#ed > [data-id=a0]'); caret(p0,true); await w(200); const dt=new DataTransfer(); dt.items.add(await mkPng(120,60)); p0.dispatchEvent(new ClipboardEvent('paste',{clipboardData:dt,bubbles:true,cancelable:true})); "
                   "await until(()=>S.deck.blocks.some(b=>b.type==='image'),6000); await w(500); q('#ed > .pg-image').dispatchEvent(new MouseEvent('mousedown',{bubbles:true,cancelable:true})); await w(300); const places=qa('#sp-props [data-pb-place]').map(b=>b.dataset.pbPlace).join(); "
                   "const e1=await ck('[data-pb-place=char]'); await w(700); const a0=blk('a0'), io=imgOff(a0.runs), el0=q('#ed > [data-id=a0]'), ni=el0.querySelector('.nt-img'), ir=ni?ni.querySelector('img').getBoundingClientRect():null; "
                   "const tr=(()=>{ const r=document.createRange(); r.selectNodeContents(el0.firstChild); return r.getBoundingClientRect(); })(); const h3=qa('#sp-props h3').map(x=>x.textContent).join('|'); "
                   "const d={places,e1,blocksImage:S.deck.blocks.filter(b=>b.type==='image').length,io,ni:!!ni,sel:!!(ni&&ni.classList.contains('sel')),same:!!ir&&ir.bottom>tr.top&&ir.top<tr.bottom+2,ml:T.length(a0.runs),dl:domLen('a0'),h3}; "
                   "return (places==='char,inline,topbottom,square,front,behind'&&!e1&&d.blocksImage===0&&io>=0&&d.ni&&d.sel&&d.same&&d.ml===d.dl&&/글자처럼/.test(h3))||J(d);"),
        step("글자처럼 ② 그림 바로 앞에서 치기 → 그림이 한 칸 뒤로 · 그림 바로 뒤에서 Backspace 한 번 = 그림만 지움 · 실행 취소로 되돌아옴 · 모형 길이 = DOM 길이",
             IRW + "const io=imgOff(blk('a0').runs); E.ed.focus(); E.ed.select({id:'a0',off:io}); await w(100); bi(q('#ed'),'insertText','가'); await w(300); const io1=imgOff(blk('a0').runs), l1=[T.length(blk('a0').runs),domLen('a0')]; "
                   "E.ed.select({id:'a0',off:io1+1}); await w(100); bi(q('#ed'),'deleteContentBackward'); await w(300); const gone=imgOff(blk('a0').runs)<0, txt=T.text(blk('a0').runs); E.undo(); await w(500); const back=imgOff(blk('a0').runs); "
                   "return (io1===io+1&&l1[0]===l1[1]&&gone&&txt.indexOf(T.OBJ)<0&&back===io1&&nImg(blk('a0').runs)===1&&T.length(blk('a0').runs)===domLen('a0'))||J({io,io1,l1,gone,txt,back});"),
        step("글자처럼 ③ 그림 바로 앞에서 → 키(CDP 진짜 키) 한 번 = 그림을 건너 그림 바로 뒤로",
             IRW + "const io=imgOff(blk('a0').runs); return off()==='a0:'+(io+1)||J({off:off(),io});", pre=IR_PRE, cdp=_KEY("ArrowRight", "ArrowRight", 39)),
        step("  ← 키 한 번 = 다시 그림 바로 앞으로",
             IRW + "const io=imgOff(blk('a0').runs); return off()==='a0:'+io||J({off:off(),io});", cdp=_KEY("ArrowLeft", "ArrowLeft", 37)),
        step("  그림 바로 앞에서 Delete 키 한 번 = 그림만 지움(앞뒤 글 그대로) · 실행 취소로 되돌림",
             IRW + "const gone=nImg(blk('a0').runs)===0, t=T.text(blk('a0').runs); E.undo(); await w(500); return (gone&&t.indexOf(T.OBJ)<0&&t.length>0&&nImg(blk('a0').runs)===1)||J({gone,t,after:nImg(blk('a0').runs)});",
             pre=IR_PRE, cdp=_KEY("Delete", "Delete", 46)),
        step("글자처럼 ④ 문단 맨 끝이 그림일 때 그 뒤에 커서 → 진짜 글 입력(CDP insertText)이 그림 뒤에 붙음",
             IRW + "const b=blk('a2'); return (T.text(b.runs).endsWith(T.OBJ+'Z끝')&&nImg(b.runs)===1&&T.length(b.runs)===domLen('a2'))||J({t:T.text(b.runs).replace(T.OBJ,'□'),ml:T.length(b.runs),dl:domLen('a2')});",
             pre=("const T=NexaText; const src=S.deck.blocks.find(b=>b.id==='a0').runs.find(r=>r.img).img.src; "
                  "S.deck.blocks=S.deck.blocks.map(b=>b.id==='a2'?{...b,runs:[{t:'끝 문단'},{t:T.OBJ,img:{src,w:20,h:10}}]}:b); E.ed.refresh(); E.ed.focus(); E.ed.select({id:'a2',off:6});"),
             cdp=[{"method": "Input.insertText", "params": {"text": "Z끝"}, "wait": 300}]),
        step("글자처럼 ⑤ 큰 그림(60×80mm)이 낀 줄이 쪽 끝 가까이 - 예외 없이 쪽이 나뉘고 그림이 한 쪽 본문 안에 · 화면 오류 없음",
             IRW + "const src=blk('a0').runs.find(r=>r.img).img.src; const fill=[]; for(let k=0;k<16;k++) fill.push({id:'f'+k,type:'p',runs:[{t:'채움 문단 '+k+' '+'가나다라 '.repeat(20)}]}); "
                   "const big={id:'bg',type:'p',runs:[{t:'큰 그림 앞 글 '.repeat(3)},{t:T.OBJ,img:{src,w:60,h:80}},{t:' 큰 그림 뒤 글'.repeat(6)}]}; const errs=[]; const on=(e)=>errs.push(String(e.message||e)); window.addEventListener('error',on); "
                   "S.deck.blocks=[...S.deck.blocks.slice(0,1),...fill,big,...S.deck.blocks.slice(1)]; E.ed.refresh(); E.flow.reflow(); await w(1500); window.removeEventListener('error',on); "
                   "const im=q('#ed > [data-id=bg] .nt-img img').getBoundingClientRect(), sh=qa('.pg-sheet').map(x=>x.getBoundingClientRect()), mm=sh[0].height/S.box.h; const inside=sh.some(r=>im.top>=r.top+S.box.t*mm-2&&im.bottom<=r.bottom-S.box.b*mm+2); "
                   "return (S.pages>=2&&inside&&errs.length===0&&Math.abs(im.height/mm-80)<2)||J({pages:S.pages,inside,errs,h:R(im.height/mm)});"),
        step("글자처럼 ⑥ 배치 오가기 - 그림 조각을 누르면 속성 '그림 (글자처럼)' · 글 앞 → 떠 있는 그림(조각 없어짐) → 글자처럼(조각 돌아옴) → 위아래 → 글자처럼 → 옆으로 흐름 → 글자처럼 · 오갈 때마다 그림 하나(조각 수 -1 → 그대로 · 떠 있는 그림 +1 → 0 · 돌아온 조각은 매인 문단의 처음에)",
             IRW + "const cnt=()=>({run:S.deck.blocks.reduce((n,b)=>n+nImg(b.runs),0),obj:(S.deck.objects||[]).filter(o=>o.type==='image').length,blk:S.deck.blocks.filter(b=>b.type==='image').length}); const log=[]; "
                   "await pickRun('a0'); const seg=qa('#sp-props [data-pr-place]').map(b=>b.dataset.prPlace+(b.classList.contains('on')?'*':'')).join(); "
                   "for(const how of ['front','topbottom','square']){ const src=S.deck.blocks.some(b=>nImg(b.runs))?null:'?'; const pre=cnt(); "
                   "  if(!q('#ed .nt-img')){ log.push('조각 없음'); break; } const anc=q('#ed .nt-img').closest('[data-id]').dataset.id; await pickRun(anc); const e1=await ck('[data-pr-place='+how+']'); await w(500); const mid=cnt(), wrap=((S.deck.objects||[]).find(o=>o.type==='image')||{}).wrap||null, z=((S.deck.objects||[]).find(o=>o.type==='image')||{}).z||null; "
                   "  await pickObj(); const e2=await ck('[data-po-place=char]'); await w(500); const end=cnt(); log.push({how,e1,e2,pre,mid,wrap,end}); } "
                   "const ok=log.length===3&&log.every(x=>typeof x==='object'&&!x.e1&&!x.e2&&x.pre.obj===0&&x.mid.run===x.pre.run-1&&x.mid.obj===1&&x.end.run===x.pre.run&&x.end.obj===0&&x.end.blk===0)&&log[1].wrap==='topbottom'&&log[2].wrap==='square'&&!log[0].wrap; "
                   "return (seg.startsWith('char*')&&ok)||J({seg,log});"),
        step("글자처럼 ⑥-2 떠 있는 그림 회전 · 그림자(f93b9bc) · Shift 손잡이(fcfe969): 글 앞으로 → 속성 회전 30 · 그림자 → 상자 rotate(30deg) · 그림 drop-shadow → se 손잡이 끌기(비율 유지) → Shift+se 끌기(그림은 비율 풀림) → 다시 글자처럼(회전 · 그림자 버림 · 저장됨)",
             IRW + 'const anc=q(\'#ed .nt-img\').closest(\'[data-id]\').dataset.id; await pickRun(anc); const e1=await ck(\'[data-pr-place=front]\'); await w(600); const O=()=>(S.deck.objects||[]).find(o=>o.type===\'image\'); const box=()=>q(\'.pg-obj.image\'); const pickC=async()=>{ const b=box(), im=b.querySelector(\'img\')||b, r=im.getBoundingClientRect(); im.dispatchEvent(new PointerEvent(\'pointerdown\',{bubbles:true,button:0,clientX:(r.left+r.right)/2,clientY:(r.top+r.bottom)/2,pointerId:1})); window.dispatchEvent(new PointerEvent(\'pointerup\',{bubbles:true,pointerId:1})); await w(400); }; await pickC(); const ri=q(\'#sp-props [data-pn="rot"]\'); if(!ri) return \'no rot input\'; ri.value=\'30\'; ri.dispatchEvent(new Event(\'change\',{bubbles:true})); await w(400); const sb=q(\'#sp-props [data-ns="shadow"][data-v="1"]\'); if(sb) sb.click(); await w(400); const o1={rot:O().rot, shadow:O().shadow, tf:box().style.transform, filt:(box().querySelector(\'img\')||{style:{}}).style.filter}; await pickC(); const H=(k)=>[...document.querySelectorAll(\'.nx-h\')].find(h=>h.dataset.nxh===k&&h.offsetParent); const C=(h)=>{ const x=h.getBoundingClientRect(); return [(x.left+x.right)/2,(x.top+x.bottom)/2]; }; const drag=async(dx,dy,shift)=>{ const h=H(\'se\'); if(!h) return false; const [x,y]=C(h); h.dispatchEvent(new PointerEvent(\'pointerdown\',{bubbles:true,cancelable:true,button:0,clientX:x,clientY:y,pointerId:2,shiftKey:shift})); for(const k of [1,2,3]) window.dispatchEvent(new PointerEvent(\'pointermove\',{bubbles:true,clientX:x+dx*k/3,clientY:y+dy*k/3,pointerId:2,shiftKey:shift})); window.dispatchEvent(new PointerEvent(\'pointerup\',{bubbles:true,clientX:x+dx,clientY:y+dy,pointerId:2,shiftKey:shift})); await w(400); return true; }; const r0=O().w/O().h; await drag(40,20,false); const r1=O().w/O().h; await pickC(); await drag(40,0,true); const r2=O().w/O().h; await pickC(); const e2=await ck(\'[data-po-place=char]\'); await w(600); const back={obj:(S.deck.objects||[]).filter(o=>o.type===\'image\').length, run:!!q(\'#ed .nt-img\')}; await E.save(); await w(800); for(const t0=Date.now();q(\'#status\').textContent!==\'저장됨\'&&Date.now()-t0<30000;) await w(250); const st=q(\'#status\').textContent; return (!e1&&o1.rot===30&&o1.shadow===true&&/rotate\\(30deg\\)/.test(o1.tf||\'\')&&/drop-shadow/.test(o1.filt||\'\')&&Math.abs(r1-r0)<0.02&&Math.abs(r2-r1)>0.1&&!e2&&back.obj===0&&back.run&&st===\'저장됨\')||J({e1,o1,r0,r1,r2,e2,back,st});'),
        step("글자처럼 ⑥-3 그림 투명도(ee68a60): 글 앞으로 → 속성 투명도 60 → opacity 0.4 · img opacity 0.4 → 다시 글자처럼(투명도 버림 · 저장됨)",
             IRW + 'const anc=q(\'#ed .nt-img\').closest(\'[data-id]\').dataset.id; await pickRun(anc); const e1=await ck(\'[data-pr-place=front]\'); await w(600); const O=()=>(S.deck.objects||[]).find(o=>o.type===\'image\'); const box=()=>q(\'.pg-obj.image\'); const pickC=async()=>{ const b=box(), im=b.querySelector(\'img\')||b, r=im.getBoundingClientRect(); im.dispatchEvent(new PointerEvent(\'pointerdown\',{bubbles:true,button:0,clientX:(r.left+r.right)/2,clientY:(r.top+r.bottom)/2,pointerId:1})); window.dispatchEvent(new PointerEvent(\'pointerup\',{bubbles:true,pointerId:1})); await w(400); }; await pickC(); const oi=q(\'#sp-props [data-ns="opacity"]\'); if(!oi) return \'no opacity input\'; oi.value=\'60\'; oi.dispatchEvent(new Event(\'change\',{bubbles:true})); await w(400); const o1={op:O().opacity, img:(box().querySelector(\'img\')||{style:{}}).style.opacity}; await pickC(); const e2=await ck(\'[data-po-place=char]\'); await w(600); const back={obj:(S.deck.objects||[]).filter(o=>o.type===\'image\').length, run:!!q(\'#ed .nt-img\'), op:JSON.stringify(S.deck.blocks).includes(\'opacity\')}; await E.save(); await w(800); for(const t0=Date.now();q(\'#status\').textContent!==\'저장됨\'&&Date.now()-t0<30000;) await w(250); const st=q(\'#status\').textContent; return (!e1&&o1.op===0.4&&o1.img===\'0.4\'&&!e2&&back.obj===0&&back.run&&!back.op&&st===\'저장됨\')||J({e1,o1,e2,back,st});'),
        step("글자처럼 ⑦ 찾아 바꾸기(모두 바꾸기) - 그림 조각이 든 문단의 글을 바꿔도 그림은 그대로 하나(자리도 글 사이 그대로)",
             IRW + "const src=S.deck.blocks.flatMap(b=>b.runs||[]).find(r=>r.img).img.src; const id='rp1'; S.deck.blocks=[...S.deck.blocks.slice(0,1),{id,type:'p',runs:[{t:'그림 앞 글 '},{t:T.OBJ,img:{src,w:15,h:8}},{t:' 그림 앞 뒤 글'}]},...S.deck.blocks.slice(1)]; E.ed.refresh(); await w(500); if(!q('#fbFind')||q('#findBox').hidden){ q('[data-act=find]').click(); await w(300); } const before=T.text(blk(id).runs); q('#fbFind').value='그림 앞'; q('#fbRep').value='그림앞'; q('#fbAll').click(); await w(600); const r=blk(id).runs, t=T.text(r); "
                   "return (nImg(r)===1&&t.indexOf('그림 앞')<0&&t.split('그림앞').join('그림 앞')===before&&imgOff(r)===before.indexOf(T.OBJ)-1&&T.length(r)===domLen(id))||J({before:before.replace(T.OBJ,'□'),t:t.replace(T.OBJ,'□'),n:nImg(r)});"),
        step("글자처럼 ⑧ 인쇄 사본(beforeprint)에도 줄 안 그림 - 사본의 .nt-img img 수 = 화면의 수 · afterprint 뒤 사본 없음",
             IRW + "const n0=qa('#ed .nt-img img').length; window.dispatchEvent(new Event('beforeprint')); await w(800); const n1=qa('#printPages .nt-img img').length, pp=qa('#printPages .pg-printpage').length; window.dispatchEvent(new Event('afterprint')); await w(600); "
                   "return (n0>=2&&n1===n0&&pp>=2&&!qa('#printPages .pg-printpage').length)||J({n0,n1,pp});"),
        step("글자처럼 ⑨ 표 칸 안에 붙여넣기 → 그 칸 문단에 그림 조각(칸 너비 안) · 칸 안의 블록은 문단 그대로 · 속성 탭은 '글자처럼만' 안내",
             IRW + "S.deck.blocks=[...S.deck.blocks,{id:'t1',type:'table',cols:[50,50],rows:[{id:'r1',cells:[{id:'c1',blocks:[{id:'cp1',type:'p',runs:[{t:'칸 글 '}]}]},{id:'c2',blocks:[{id:'cp2',type:'p',runs:[]}]}]}]},{id:'z9',type:'p',runs:[]}]; E.ed.refresh(); await w(700); "
                   "const host=q('#ed [data-id=c1] .pg-cell'); host.focus(); caret(host.querySelector('[data-id=cp1]'),true); await w(200); const dt=new DataTransfer(); dt.items.add(await mkPng(400,200)); host.dispatchEvent(new ClipboardEvent('paste',{clipboardData:dt,bubbles:true,cancelable:true})); "
                   "await until(()=>imgOff(blk('t1').rows[0].cells[0].blocks[0].runs)>=0,6000); await w(500); const cr=blk('t1').rows[0].cells[0].blocks[0].runs, cell=q('#ed [data-id=c1]').getBoundingClientRect(), ci=q('#ed [data-id=c1] .nt-img img').getBoundingClientRect(); "
                   "const types=blk('t1').rows[0].cells[0].blocks.map(b=>b.type).join(); const hint=/글자처럼만/.test(q('#sp-props').textContent); "
                   "return (imgOff(cr)>=0&&types==='p'&&ci.right<=cell.right+1&&ci.width>10)||J({off:imgOff(cr),types,fits:[R(ci.right),R(cell.right)],hint});"),
        step("글자처럼 ⑩ 저장 → 서버 문서에 그림 조각(길이 1 · src) - 본문 · 표 칸 · 끝에 옆 패널 기억을 지운다",
             IRW + "await E.save(); await w(900); const st=q('#status').textContent; const d=await (await fetch('/api/deck/'+S.id,{cache:'no-store'})).json(); const all=[]; "
                   "for(const b of d.blocks||[]){ for(const x of b.runs||[]) if(x.img) all.push({at:'body',t:x.t.length,src:!!x.img.src}); if(b.type==='table') for(const row of b.rows) for(const c of row.cells) for(const p of c.blocks||[]) for(const x of p.runs||[]) if(x.img) all.push({at:'cell',t:x.t.length,src:!!x.img.src}); } "
                   "try{localStorage.removeItem('nexaPageSide');localStorage.removeItem('nexa-pageSideTab');}catch(e){} "
                   "return (st==='저장됨'&&all.length>=3&&all.every(x=>x.t===1&&x.src)&&all.some(x=>x.at==='cell'))||J({st,all});"),
    ]


# 쪽 미리보기 키보드 · 오른쪽 패널 처음 값 = 보임(57c3010 · 엔진 요청 #31) - 개발 세션 탐침 req31_probe.py 의 JS + 판정. 문서 pgrkey(문단 260개 · 16쪽 안팎 · 끝 쪽은 짧다) + 표 하나(칸 초점 시험)
RK_DOC = [{"id": f"x{i}", "type": "p", "runs": [{"t": f"문단 {i} - 쪽 미리보기 키보드를 보는 글입니다. 여러 줄이 되도록 조금 길게 적습니다. 가나다라마바사 아자차카타파하."}]} for i in range(260)] + [
    {"id": "kt", "type": "table", "cols": [50, 50], "rows": [{"id": "kr", "cells": [{"id": "kc1", "blocks": [{"id": "kp1", "type": "p", "runs": [{"t": "칸"}]}]}, {"id": "kc2", "blocks": [{"id": "kp2", "type": "p", "runs": []}]}]}]},
    {"id": "xe", "type": "p", "runs": [{"t": "끝"}]}]
RKW = ("const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s), qa=(s)=>[...document.querySelectorAll(s)]; const R=(x)=>Math.round(x); const J=(x)=>JSON.stringify(x); "
       "await until(()=>window.NexaPageEditor&&NexaPageEditor.S.deck&&NexaPageEditor.rail,8000); await w(700); const E=NexaPageEditor, S=E.S; "
       "const cur=()=>qa('#railFrames .thumb.cur').map(x=>+x.dataset.i).join(); const vis=()=>{ const c=q('#railFrames .thumb.cur'); if(!c) return null; const a=c.getBoundingClientRect(), b=q('#railScroll').getBoundingClientRect(); return a.top>=b.top-1&&a.bottom<=b.bottom+1; }; "
       "const per=()=>{ const f=qa('#railFrames .thumb'); const st=f[1].getBoundingClientRect().top-f[0].getBoundingClientRect().top; return Math.max(1,Math.floor(q('#railScroll').clientHeight/st)-1); }; "
       "const key=async(k,tg)=>{ const ev=new KeyboardEvent('keydown',{key:k,bubbles:true,cancelable:true}); (tg||q('#railScroll')).dispatchEvent(ev); await w(450); return {k,cur:cur(),page:E.rail.page(),vis:vis(),pre:ev.defaultPrevented}; }; ")


def railkey_steps():
    return [
        step("미리보기 키보드 ① 처음 열면 오른쪽 패널 보임(기억 nexaPageSide 없음 - 엔진 요청 #31) · 쪽이 여럿 · 카드를 누르면 그 쪽 · 미리보기(#railScroll · tabindex 0)에 초점",
             RKW + "const ls=localStorage.getItem('nexaPageSide'), shown=getComputedStyle(q('#side')).display!=='none'&&!document.body.classList.contains('noside'); E.rail.draw(); await w(400); qa('#railFrames .thumb')[0].click(); await w(400); "
                   "const d={ls,shown,pages:S.pages,cur:cur(),focus:document.activeElement&&document.activeElement.id,ti:q('#railScroll').tabIndex}; return (ls===null&&shown&&S.pages>=8&&d.cur==='0'&&d.focus==='railScroll'&&d.ti===0)||J(d);"),
        step("미리보기 키보드 ② ↓ ↓ = 1 · 2 · PageDown = 2 + (보이는 카드 수 - 1) · End = 마지막 · ↓ 끝에서 멈춤 · ↑ = 마지막 - 1 · Home = 0 · ↑ · PageUp 처음에서 멈춤 - 매번 .cur 카드가 미리보기 안에 보이고 본문이 그 쪽 · 키는 막힘(preventDefault)",
             RKW + "const n=S.pages, p=per(); const ks=[]; for(const k of ['ArrowDown','ArrowDown','PageDown','End','ArrowDown','ArrowUp','Home','ArrowUp','PageUp']) ks.push(await key(k)); "
                   "const want=[1,2,Math.min(n-1,2+p),n-1,n-1,n-2,0,0,0]; const ok=ks.every((x,i)=>x.cur===String(want[i])&&x.page===want[i]&&x.vis&&x.pre); return ok||J({n,p,want,ks});"),
        step("미리보기 키보드 ③ End 뒤 700ms 가 지나도(끝 쪽이 짧아 본문이 끝까지 못 내려가도) .cur 는 마지막 카드 · 그 뒤 사용자가 본문을 가운데로 스크롤하면 .cur 가 스크롤 위치를 따름",
             RKW + "const n=S.pages; await key('End'); await w(1200); const endCur=cur(); const sc=q('#scroll'); sc.scrollTop=sc.scrollHeight/2; await w(200); sc.dispatchEvent(new Event('scroll')); await w(700); const mid=cur(), pg=E.rail.page(); "
                   "return (endCur===String(n-1)&&mid===String(pg)&&pg>0&&pg<n-1)||J({n,endCur,mid,pg});"),
        step("미리보기 키보드 ④ 키는 미리보기에 초점이 있을 때만 - 본문(#ed)의 ↓ · 표 칸(.pg-cell)의 ↓ · PageDown 은 가로채지 않음(막지 않고 고른 쪽도 그대로) · Ctrl+↓ 는 미리보기에서도 건드리지 않음",
             RKW + "const c0=cur(); const ed=q('#ed'); ed.focus(); const a=await key('ArrowDown',ed); const cell=q('#ed .pg-cell'); cell.focus(); const b=await key('ArrowDown',cell), b2=await key('PageDown',cell); "
                   "q('#railScroll').focus(); const ev=new KeyboardEvent('keydown',{key:'ArrowDown',ctrlKey:true,bubbles:true,cancelable:true}); q('#railScroll').dispatchEvent(ev); await w(300); "
                   "return (!a.pre&&!b.pre&&!b2.pre&&!ev.defaultPrevented)||J({c0,a,b,b2,ctrl:ev.defaultPrevented});"),
        step("미리보기 키보드 ⑤ ▤ 로 접으면 기억 '0' · 다시 펴면 '1' · 끝에 기억을 지운다(뒤 문서는 처음 값 = 보임)",
             RKW + "q('#sideBtn').click(); await w(300); const a=localStorage.getItem('nexaPageSide'), hid=document.body.classList.contains('noside'); q('#sideBtn').click(); await w(300); const b=localStorage.getItem('nexaPageSide'), sh=!document.body.classList.contains('noside'); "
                   "try{localStorage.removeItem('nexaPageSide');localStorage.removeItem('nexa-pageSideTab');}catch(e){} return (a==='0'&&hid&&b==='1'&&sh)||J({a,hid,b,sh});"),
    ]


# 목록 문단 옆으로 흐름(598e363) - 번호 · 글머리 기호 · 확인란 · 2단계 · 오른쪽. 글머리(::after · absolute)가 첫 줄 글 바로 앞 · 그림이 왼쪽이면 글머리도 그림 오른쪽 · 그림 아래 줄은 목록 들여쓰기. 문서 pglistsq
LQ_DOC = [{"id": "a0", "type": "p", "runs": [{"t": "첫 문단"}]}, {"id": "a1", "type": "p", "list": {"kind": "number", "level": 0}, "runs": [{"t": SQ_LONG}]}, {"id": "a2", "type": "p", "runs": [{"t": SQ_LONG}]}]
LQW = SQW + ("const mk=()=>{ const a=q('#ed > [data-id=a1]'), ar=a.getBoundingClientRect(), af=getComputedStyle(a,'::after'), im=q('.pg-obj.image').getBoundingClientRect(); const ls=lines(a).sort((x,y)=>x.top-y.top||x.left-y.left); const fl=ls[0]; "
             "const mL=ar.left+parseFloat(af.left), mR=mL+parseFloat(af.width), pad=parseFloat(getComputedStyle(a).paddingLeft); const und=ls.filter(x=>x.top>=im.bottom), bes=ls.filter(x=>x.top<im.bottom-2); "
             "return {li:a.classList.contains('pg-li'), fl:a.dataset.fl||null, c:af.content, pos:af.position, gap:R(fl.left-mR), mL:R(mL-ar.left), imL:R(im.left-ar.left), imR:R(im.right-ar.left), arW:R(ar.width), pad:R(pad), undL:und.length?R(Math.min(...und.map(x=>x.left))-ar.left):null, besL:bes.length?R(Math.min(...bes.map(x=>x.left))-im.right):null, besR:bes.length?R(im.left-Math.max(...bes.map(x=>x.right))):null, n:[bes.length,und.length], bf:getComputedStyle(a,'::before').float}; }; "
             "const setList=async(l)=>{ S.deck.blocks=S.deck.blocks.map(b=>b.id==='a1'?{...b,list:l}:b); E.ed.refresh(); E.flow.reflow(); await w(800); }; "
             "const okL=(g)=>g.li&&g.fl==='left'&&g.bf==='left'&&g.pos==='absolute'&&g.gap>=0&&g.gap<=8&&g.mL>=g.imR-1&&Math.abs(g.imL-g.pad)<=0.5&&g.besL!==null&&g.besL>=0&&g.undL!==null&&Math.abs(g.undL-g.pad)<=2&&g.n[0]>=2&&g.n[1]>=1; ")


def listsq_steps():
    return [
        step("목록 옆으로 흐름 ① 번호 목록 문단(a1)에 그림을 옆으로 흐름(왼쪽) - 글머리 '1.' 이 그림 오른쪽 · 첫 줄 글 바로 앞(0~8px) · 그림은 목록 들여쓰기(padding) 자리에서 시작 · 그림 옆 줄은 그림과 겹치지 않음 · 그림 아래 줄은 목록 들여쓰기(padding)",
             LQW + "E.ed.focus(); const p0=q('#ed > [data-id=a0]'); const rg=document.createRange(); rg.selectNodeContents(p0); rg.collapse(false); getSelection().removeAllRanges(); getSelection().addRange(rg); await w(200); "
                   "const dt=new DataTransfer(); dt.items.add(await mkPng(240,180)); p0.dispatchEvent(new ClipboardEvent('paste',{clipboardData:dt,bubbles:true,cancelable:true})); await until(()=>S.deck.blocks.some(b=>b.type==='image'),6000); await w(500); "
                   "q('#ed > .pg-image').dispatchEvent(new MouseEvent('mousedown',{bubbles:true,cancelable:true})); await w(300); const e1=await ck('[data-pb-place=square]'); await w(800); const o=objs()[0]||{}; const g=mk(); "
                   "return (!e1&&o.anchor==='a1'&&o.wrap==='square'&&/1\\./.test(g.c)&&okL(g))||J({e1,anchor:o.anchor,g});"),
        step("목록 옆으로 흐름 ② 글머리 기호(•) 목록으로 - 같은 자리 규칙(글머리가 그림 오른쪽 · 글 바로 앞 · 아래 줄은 들여쓰기)",
             LQW + "await setList({kind:'bullet',level:0}); const g=mk(); return (!/1\\./.test(g.c)&&okL(g))||J(g);"),
        step("목록 옆으로 흐름 ③ 확인란 목록으로 - 같은 자리 규칙",
             LQW + "await setList({kind:'check',level:0}); const g=mk(); return okL(g)||J(g);"),
        step("목록 옆으로 흐름 ④ 2단계 들여쓰기(bullet level 1) - 들여쓰기가 1단계보다 큼 · 같은 자리 규칙(그림 아래 줄 = 2단계 들여쓰기)",
             LQW + "await setList({kind:'bullet',level:0}); const g0=mk(); await setList({kind:'bullet',level:1}); const g=mk(); return (g.pad>g0.pad+5&&okL(g))||J({g0,g});"),
        step("목록 옆으로 흐름 ⑤ 그림을 오른쪽으로 - 글머리는 보통 목록 자리(문단 안 · 글 바로 앞) · 그림은 문단 오른쪽 끝 · 옆 줄 오른쪽 끝이 그림보다 앞 · 끝에 옆 패널 기억을 지운다",
             LQW + "await setList({kind:'number',level:0}); await pick(); const e1=await ck('[data-po-side=right]'); await w(700); const g=mk(); "
                   "try{localStorage.removeItem('nexaPageSide');localStorage.removeItem('nexa-pageSideTab');}catch(e){} "
                   "return (!e1&&g.li&&g.fl==='right'&&g.bf==='right'&&g.pos==='absolute'&&g.gap>=0&&g.gap<=8&&g.mL>=0&&Math.abs(g.arW-g.imR)<=0.5&&g.besR!==null&&g.besR>=0&&g.undL!==null&&Math.abs(g.undL-g.pad)<=2)||J({e1,g});"),
    ]


# 미주(251d315 · PG-105) - 개발 세션 탐침 endnote_probe.py 의 JS + 판정(탐침 기록의 값). 문서 pgendnote
EN_DOC = [{"id": "a1", "type": "p", "runs": [{"t": "첫째 문단입니다"}]}, {"id": "a2", "type": "p", "runs": [{"t": "둘째 문단입니다"}]},
          {"id": "t1", "type": "table", "cols": [50, 50], "rows": [{"id": "r1", "cells": [{"id": "c1", "blocks": [{"id": "cp1", "type": "p", "runs": [{"t": "칸 글"}]}]}, {"id": "c2", "blocks": [{"id": "cp2", "type": "p", "runs": [{"t": "둘째 칸"}]}]}]}]},
          {"id": "a3", "type": "p", "runs": [{"t": "끝 문단"}]}]
ENW = ("const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s), qa=(s)=>[...document.querySelectorAll(s)]; const J=(x)=>JSON.stringify(x); "
       "await until(()=>window.NexaPageEditor&&NexaPageEditor.S.deck,8000); await w(600); const E=NexaPageEditor, S=E.S, T=NexaText; "
       "const blk=(id)=>S.deck.blocks.find(b=>b.id===id); const ens=(runs)=>(runs||[]).filter(r=>r.en).map(r=>r.t+'='+r.en); "
       "const caret=(el,atEnd)=>{ const rg=document.createRange(); rg.selectNodeContents(el); rg.collapse(!atEnd); getSelection().removeAllRanges(); getSelection().addRange(rg); }; "
       "const bi=(host,type,data)=>host.dispatchEvent(new InputEvent('beforeinput',{inputType:type,data:data===undefined?null:data,bubbles:true,cancelable:true})); "
       "const withPrompt=async(v,fn)=>{ const op=window.prompt; window.prompt=()=>v; try{ fn(); } finally { window.prompt=op; } await w(500); }; "
       "const types=()=>S.deck.blocks.map(b=>b.type==='p'?'p':b.type).join(','); const nos=(x)=>x.replace(/\\s+/g,''); "
       "const rows=(b)=>[...b.querySelectorAll('tr')].filter(r=>!r.classList.contains('pg-gaprow')&&!r.classList.contains('pg-headrep')); const box=()=>{ const b=q('#ed > .pg-endnotes'); return b?rows(b).map(x=>nos(x.textContent)).join('|'):null; }; "
       "const marks=()=>qa('#ed [data-en]').map(sp=>sp.dataset.enn+':'+getComputedStyle(sp,'::after').content).join('|'); ")


def endnote_steps():
    return [
        step("미주 ① 둘째 문단에 [미주] → 글 조각 en · 본문 끝에 묶음 블록(id endnotes) · 묶음 '미주 | i. 둘째 미주 글' · 번호 i · 실행 취소 한 번이면 미주와 묶음이 함께 사라짐 · 다시 실행으로 돌아옴",
             ENW + "const t0=types(); E.ed.focus(); E.ed.select({id:'a2',off:2}); await w(200); await withPrompt('둘째 미주 글',()=>q('[data-act=endnote]').click()); "
                   "const a={en:J(ens(blk('a2').runs)),types:types(),last:S.deck.blocks[S.deck.blocks.length-1].id,box:box(),marks:marks()}; E.undo(); await w(500); const u={en:J(ens(blk('a2').runs)),types:types(),box:box()}; E.redo(); await w(500); const r={en:J(ens(blk('a2').runs)),types:types(),box:box()}; "
                   "return (t0==='p,p,table,p'&&a.en==='[\"째=둘째 미주 글\"]'&&a.types==='p,p,table,p,endnotes'&&a.last==='endnotes'&&a.box==='미주|i.둘째미주글'&&a.marks==='i:\"i\"'&&u.en==='[]'&&u.types==='p,p,table,p'&&u.box===null&&r.en===a.en&&r.types===a.types&&r.box===a.box)||J({t0,a,u,r});"),
        step("미주 ② 앞 문단(첫째)에 미주를 더하면 번호를 문서 차례로 다시 매김 - 첫째 = i · 둘째 = ii · 묶음도 그 차례",
             ENW + "E.ed.focus(); E.ed.select({id:'a1',off:5}); await w(200); await withPrompt('첫째 미주',()=>q('[data-act=endnote]').click()); const d={a1:J(ens(blk('a1').runs)),box:box(),marks:marks()}; "
                   "return (d.a1==='[\"단=첫째 미주\"]'&&d.box==='미주|i.첫째미주|ii.둘째미주글'&&d.marks==='i:\"i\"|ii:\"ii\"')||J(d);"),
        step("미주 ③ 각주와 섞임 - 미주가 걸린 그 글자에 각주 · 다른 문단에도 각주 → 각주 번호 1 · 2(미주와 따로) · 한 글자에 둘이면 표시 '1,i' · 미주 묶음 그대로",
             ENW + "E.ed.focus(); E.ed.select({id:'a1',off:4},{id:'a1',off:5}); await w(200); await withPrompt('같은 글자 각주',()=>q('[data-act=fn]').click()); E.ed.focus(); E.ed.select({id:'a2',off:6}); await w(200); await withPrompt('다른 각주',()=>q('[data-act=fn]').click()); "
                   "const d={a1:J(blk('a1').runs.filter(r=>r.en||r.fn).map(r=>[r.t,r.fn||'',r.en||''])),fnn:qa('#ed [data-fn]').map(s=>s.dataset.fnn).join(),marks:marks(),box:box()}; "
                   "return (d.a1==='[[\"단\",\"같은 글자 각주\",\"첫째 미주\"]]'&&d.fnn==='1,2'&&d.marks==='i:\"1,i\"|ii:\"ii\"'&&d.box==='미주|i.첫째미주|ii.둘째미주글')||J(d);"),
        step("미주 ④ 표 칸 안에도 미주 - 칸의 글 끝 → iii · 묶음 넷째 줄 · 묶음 블록은 여전히 하나(맨 끝)",
             ENW + "const host=q('#ed [data-id=c1] .pg-cell'); host.focus(); caret(host.querySelector('[data-id=cp1]'),true); await w(400); await withPrompt('칸 미주',()=>q('[data-act=endnote]').click()); "
                   "const d={cell:J(ens(blk('t1').rows[0].cells[0].blocks[0].runs)),box:box(),marks:marks(),types:types()}; "
                   "return (d.cell==='[\"글=칸 미주\"]'&&d.box==='미주|i.첫째미주|ii.둘째미주글|iii.칸미주'&&d.marks==='i:\"1,i\"|ii:\"ii\"|iii:\"iii\"'&&d.types==='p,p,table,p,endnotes')||J(d);"),
        step("미주 ⑤ 묶음의 항목을 누르면 그 미주 글을 고침(prompt) · 실행 취소 한 번이면 원래 글 · 다시 실행",
             ENW + "await withPrompt('고친 둘째',()=>q('#ed > .pg-endnotes .pg-en-item[data-k=\"1\"]').click()); const a={a2:J(ens(blk('a2').runs)),box:box()}; E.undo(); await w(500); const u={a2:J(ens(blk('a2').runs)),box:box()}; E.redo(); await w(500); "
                   "return (a.a2==='[\"째=고친 둘째\"]'&&a.box==='미주|i.첫째미주|ii.고친둘째|iii.칸미주'&&u.a2==='[\"째=둘째 미주 글\"]'&&J(ens(blk('a2').runs))===a.a2)||J({a,u});"),
        step("미주 ⑥ 묶음은 고르기 대상이 아님(눌러도 S.pick 없음) · 마지막 문단 끝에서 Delete 해도 묶음이 지워지거나 끌려오지 않음",
             ENW + "q('#ed > .pg-endnotes').dispatchEvent(new MouseEvent('mousedown',{bubbles:true,cancelable:true})); await w(200); const pick=S.pick||null; E.ed.focus(); const n=T.length(blk('a3').runs); E.ed.select({id:'a3',off:n}); await w(200); bi(q('#ed'),'deleteContentForward'); await w(500); "
                   "const d={pick,types:types(),box:box(),a3:T.text(blk('a3').runs)}; return (pick===null&&d.types==='p,p,table,p,endnotes'&&d.box==='미주|i.첫째미주|ii.고친둘째|iii.칸미주'&&d.a3==='끝 문단')||J(d);"),
        step("미주 ⑦ 저장 → 서버 문서도 같음(묶음 블록 하나 · 맨 끝 · 미주 글) · 형식 검사 통과(저장됨)",
             ENW + "await E.save(); await w(900); const st=q('#status').textContent; const doc=await (await fetch('/api/deck/'+S.id,{cache:'no-store'})).json(); const bb=doc.blocks||[]; "
                   "const d={st,types:bb.map(b=>b.type).join(','),last:(bb[bb.length-1]||{}).id,n:bb.filter(b=>b.type==='endnotes').length,a1:J(ens((bb.find(b=>b.id==='a1')||{}).runs)),a2:J(ens((bb.find(b=>b.id==='a2')||{}).runs))}; "
                   "return (st==='저장됨'&&d.types==='p,p,table,p,endnotes'&&d.last==='endnotes'&&d.n===1&&d.a1==='[\"단=첫째 미주\"]'&&d.a2==='[\"째=고친 둘째\"]')||J(d);"),
        step("미주 ⑧ 인쇄 사본(beforeprint)에 묶음(.pg-endnotes · 항목 셋) · afterprint 뒤 화면 묶음 그대로 · 쪽 미리보기 사본(Shadow)에도 묶음(항목 셋) · 예전 인쇄 경로의 각주 목록 class 는 pg-printnotes(이름이 겹치지 않음)",
             ENW + "window.dispatchEvent(new Event('beforeprint')); await w(600); const pr=qa('#printPages .pg-endnotes').map(b=>rows(b).map(x=>nos(x.textContent)).join('|')).filter(Boolean); const pn=qa('#printPages .pg-printnotes, #ed > .pg-printnotes').length; window.dispatchEvent(new Event('afterprint')); await w(700); "
                   "const after=box(); E.rail.draw(); await w(500); const sr=q('#railMini').shadowRoot; const rail=sr?[!!sr.querySelector('.pg-endnotes'),sr.querySelectorAll('.pg-en-item').length]:null; "
                   "return (pr.length===1&&pr[0]==='미주|i.첫째미주|ii.고친둘째|iii.칸미주'&&pn===0&&after==='미주|i.첫째미주|ii.고친둘째|iii.칸미주'&&J(rail)==='[true,3]')||J({pr,pn,after,rail});"),
        step("미주 ⑨ 항목을 하나씩 비워서 떼면 그 미주가 빠지고 번호가 다시 매겨짐 · 마지막 미주를 떼면 묶음 블록이 사라짐(문서에 en 없음)",
             ENW + "const steps=[]; for(let k=0;k<4;k++){ const it=q('#ed > .pg-endnotes .pg-en-item'); if(!it) break; await withPrompt('',()=>it.click()); steps.push(box()); } "
                   "const d={steps,types:types(),box:box(),anyEn:J(S.deck.blocks).includes('\"en\"'),marks:marks()}; "
                   "return (steps[0]==='미주|i.고친둘째|ii.칸미주'&&steps[1]==='미주|i.칸미주'&&steps[2]===null&&d.types==='p,p,table,p'&&d.box===null&&!d.anyEn&&d.marks==='')||J(d);"),
        step("미주 ⑩ 쪽 경계에 걸쳐 나뉜 미주 조각 - 번호 표시는 한 번만(data-en-hold 1) · 묶음 항목 하나 · 끝에 옆 패널 기억을 지운다",
             ENW + "let r=null; for(const nf of [8,10,11,12,13,14,15,16]){ const fill=[]; for(let k=0;k<nf;k++) fill.push({id:'f'+k,type:'p',runs:[{t:'채움 문단 '+k+' '+'가나다라 '.repeat(20)}]}); "
                   "S.deck.blocks=[...fill,{id:'lg',type:'p',runs:[{t:'앞 글 '.repeat(10)},{t:'미주가 걸린 긴 조각 '.repeat(40),en:'긴 조각 미주'},{t:' 뒤 글'}]},{id:'z',type:'p',runs:[{t:'끝'}]},{id:'endnotes',type:'endnotes'}]; E.ed.refresh(); E.flow.reflow(); await w(1500); "
                   "const el=q('#ed > [data-id=lg]'); r={nf,pages:S.pages,pieces:[...el.querySelectorAll('span')].filter(x=>x.dataset.pgSplit).length,en:qa('#ed [data-en]').length,hold:qa('#ed [data-en-hold]').length,marks:marks(),box:box()}; if(r.pieces>0) break; } "
                   "try{localStorage.removeItem('nexaPageSide');localStorage.removeItem('nexa-pageSideTab');}catch(e){} "
                   "return (r&&r.pieces>0&&r.pages>=2&&r.hold===1&&r.marks==='i:\"i\"'&&r.box==='미주|i.긴조각미주')||J(r);"),
    ]


# 너비가 다른 단(53771bd · PG-101 · columns.widths) - 개발 세션 탐침 colw_probe.py 의 JS 를 그대로(쪽 설정 · [단] 메뉴로 바꿈) + 판정(탐침 기록의 값). 문서 pgcolw · pgcolw2
CW = ("const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s), qa=(s)=>[...document.querySelectorAll(s)]; "
     "if(!window.__errs){ window.__errs=[]; window.addEventListener('error',(e)=>window.__errs.push(String(e.message||e))); const cerr=console.error; console.error=(...a)=>{ window.__errs.push('console: '+a.join(' ')); cerr(...a); }; } "
     "await until(()=>window.NexaPageEditor&&NexaPageEditor.S.deck,8000); await w(300); const E=NexaPageEditor, S=E.S; "
     "const TXT='가나다라마바사 아자차카 타파하 quick brown fox jumps over the lazy dog 그리고 다시 '; const para=(id,n)=>({id,type:'p',runs:[{t:TXT.repeat(n)}]}); "
     "const el=(id)=>q('#ed > [data-id=\"'+id+'\"]'); "
     "const sheetOf=(r)=>qa('#sheets .pg-sheet').findIndex(s=>{const t=s.getBoundingClientRect(); return r.top>=t.top-1&&r.top<=t.bottom;}); "
     "const spot=(id)=>{ const e=el(id); if(!e) return null; const r=e.getBoundingClientRect(), h=q('#ed').getBoundingClientRect(), z=h.width/q('#ed').offsetWidth||1; return {x:Math.round((r.left-h.left)/z), w:Math.round(r.width/z), top:Math.round((r.top-h.top)/z), bot:Math.round((r.bottom-h.top)/z), pg:sheetOf(r)}; }; "
     "const lines=()=>qa('#covers .pg-colline').map(d=>({x:Math.round(parseFloat(d.style.left)-q('#ed').offsetLeft), top:Math.round(parseFloat(d.style.top)-q('#ed').offsetTop), h:Math.round(parseFloat(d.style.height))})); "
     "const setup=async(n,wv,custom)=>{ q('[data-act=setup]').click(); await w(150); q('#psCols').value=String(n); q('#psCols').onchange(); if(wv!==undefined){ q('#psColW').value=wv; q('#psColW').onchange(); if(custom!==undefined) q('#psColWc').value=custom; } q('#psOk').click(); await w(900); const err=q('#psErr'); return err?err.textContent:''; }; "
     "const menu=async(label)=>{ q('[data-act=cols]').click(); await w(100); const b=qa('.menu button').find(x=>x.textContent.includes(label)); if(!b){ const all=qa('.menu button, .menu .h').map(x=>x.textContent); document.body.click(); throw new Error('메뉴 없음 '+label+' '+JSON.stringify(all)); } b.click(); await w(900); }; "
     "const menuItems=async()=>{ q('[data-act=cols]').click(); await w(100); const a=qa('.menu button, .menu .h').map(x=>(x.disabled?'(x)':'')+x.textContent); document.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true})); qa('.menu').forEach(m=>m.remove()); return a; }; "
     "const setDoc=async(bs,objs)=>{ S.deck.blocks=bs; S.deck.objects=objs||[]; E.ed.refresh(); S.dirty=true; E.flow.rerun(); await w(900); }; ")


def colw_steps():
    return [
        step('단 너비 ① 문서 2단 2:1(쪽 설정) - 왼쪽 단 너비 / 오른쪽 = 2(±0.05) · 왼쪽 단부터 채움 · 겹치는 블록 없음 · 표 · 도형 그대로 · 오류 없음',
             CW + ' const d={}; const bs=[]; for(let i=0;i<14;i++) bs.push(para(\'p\'+i,4)); bs.splice(6,0,{id:\'t1\',type:\'table\',cols:[50,50],rows:[{id:\'r1\',head:true,cells:[{id:\'c1\',blocks:[{id:\'cp1\',type:\'p\',runs:[{t:\'머리 1\'}]}]},{id:\'c2\',blocks:[{id:\'cp2\',type:\'p\',runs:[{t:\'머리 2\'}]}]}]},{id:\'r2\',cells:[{id:\'c3\',blocks:[{id:\'cp3\',type:\'p\',runs:[{t:\'칸 글 \'.repeat(6)}]}]},{id:\'c4\',blocks:[{id:\'cp4\',type:\'p\',runs:[{t:\'둘째 칸\'}]}]}]}]}); await setDoc(bs,[{id:\'o1\',type:\'shape\',shape:\'rect\',anchor:\'p2\',rel:\'para\',x:5,y:2,w:20,h:8}]); d.err21=await setup(2,\'2,1\'); d.cols=S.deck.page.columns; const ids=S.deck.blocks.map(b=>b.id), sp=ids.map(id=>[id,spot(id)]); d.spots=sp.map(([id,s])=>id+\':\'+s.x+\'/\'+s.w+\'/\'+s.top+\'-\'+s.bot+\'@\'+s.pg); const c0=sp.filter(([,s])=>s.x===0), c1=sp.filter(([,s])=>s.x>0); d.w0=[...new Set(c0.map(([,s])=>s.w))]; d.w1=[...new Set(c1.map(([,s])=>s.w))]; d.ratio=d.w1.length&&d.w0.length?+(d.w0[0]/d.w1[0]).toFixed(3):null; const p0=sp.filter(([,s])=>s.pg===0); let mono=true, seen1=false; for(const [,s] of p0){ if(s.x>0) seen1=true; else if(seen1) mono=false; } d.fillOrder=mono; d.c0bottom=Math.max(...p0.filter(([,s])=>s.x===0).map(([,s])=>s.bot)); d.x1=[...new Set(c1.map(([,s])=>s.x))]; d.lines0=lines(); const clash=[]; for(let i=0;i<sp.length;i++) for(let j=i+1;j<sp.length;j++){ const a=sp[i][1], b=sp[j][1]; if(a.pg===b.pg&&a.x===b.x&&a.top<b.bot-1&&b.top<a.bot-1) clash.push(sp[i][0]+\'x\'+sp[j][0]); } d.clash=clash; d.pages=S.pages; d.obj=!!q(\'.pg-obj\'); d.errs=window.__errs.slice(); return (d.err21===\'\'&&JSON.stringify(d.cols)===\'{"count":2,"gap":8,"widths":[2,1]}\'&&d.w0.length===1&&d.w1.length===1&&Math.abs(d.ratio-2)<0.05&&d.fillOrder&&d.clash.length===0&&d.obj&&d.pages>=2&&d.errs.length===0)||JSON.stringify(d)'),
        step("단 너비 ② 단 사이 구분선 - 두 단 사이 틈의 가운데(1px 안) · [단] 메뉴에 '단 너비 · 2:1 · 같은 너비 · 1 : 2 · 비율 직접 입력…'",
             CW + " const d={}; E.ed.focus(); E.ed.select({id:'p0',off:0}); await w(200); await menu('단 사이 구분선'); d.line=S.deck.page.columns; d.lines=lines(); const s0=spot('p0'), s1=S.deck.blocks.map(b=>spot(b.id)).find(s=>s&&s.x>0); d.col0Right=s0.x+s0.w; d.col1Left=s1&&s1.x; d.mid=s1?(s0.x+s0.w+s1.x)/2:null; d.items=await menuItems(); d.errs=window.__errs.slice(); return (d.line.line===true&&d.lines.length>=2&&d.lines.every(l=>Math.abs(l.x-d.mid)<=1)&&['단 너비 · 2:1','(x)✓ 2 : 1','1 : 2','비율 직접 입력…','같은 너비'].every(x=>d.items.includes(x))&&d.errs.length===0)||JSON.stringify(d)"),
        step('단 너비 ③ 구역 끝 단 균형(2:1) - 두 단의 바닥 차이가 한 문단 높이 안 · 그 뒤 1단 문단은 온 너비로 그 아래',
             CW + " const d={}; const bs=[]; for(let i=0;i<8;i++) bs.push(para('q'+i,2)); bs.push({id:'sx',type:'break',kind:'section',columns:{count:1}}); bs.push(para('tail',2)); await setDoc(bs); const sp=bs.map(b=>[b.id,spot(b.id)]); d.spots=sp.map(([id,s])=>id+':'+s.x+'/'+s.w+'/'+s.top+'-'+s.bot+'@'+s.pg); const c0=sp.filter(([id,s])=>id[0]==='q'&&s.x===0), c1=sp.filter(([id,s])=>id[0]==='q'&&s.x>0); d.bottom0=Math.max(...c0.map(([,s])=>s.bot)); d.bottom1=c1.length?Math.max(...c1.map(([,s])=>s.bot)):null; d.n0=c0.length; d.n1=c1.length; d.tailTop=spot('tail').top; d.tailW=spot('tail').w; d.edW=q('#ed').offsetWidth; d.errs=window.__errs.slice(); return (d.n0>0&&d.n1>0&&d.n0+d.n1===8&&Math.abs(d.bottom0-d.bottom1)<=75&&d.tailTop>Math.max(d.bottom0,d.bottom1)&&d.tailW===d.edW&&d.errs.length===0)||JSON.stringify(d)"),
        step('단 너비 ④ 인쇄 사본의 블록 너비·자리 = 화면 그대로 · 사본에도 구분선 · 쪽 미리보기 사본도 같은 배치(넓은 단 : 좁은 단 = 2)',
             CW + " const d={}; const bs=[]; for(let i=0;i<14;i++) bs.push(para('p'+i,4)); await setDoc(bs); const ed={}; for(const b of bs){ const s=spot(b.id); ed[b.id]=[s.x,s.w,s.pg]; } d.editPages=S.pages; window.dispatchEvent(new Event('beforeprint')); await w(700); const pp=qa('#printPages .pg-printpage'); d.printPages=pp.length; const orig={}; for(const b of bs){ const e=el(b.id); orig[b.id]=[e.style.width, e.style.left||'0']; } const pr={}; pp.forEach((pg,k)=>{ for(const e of pg.querySelectorAll('[data-id]')){ const id=e.dataset.id; if(!orig[id]) continue; (pr[id]=pr[id]||[]).push(k+':'+e.style.width+'/'+(e.style.left||'0')); } }); d.print=pr; d.inPrint=Object.keys(pr).length; d.mismatch=Object.keys(pr).filter(id=>pr[id].some(v=>v.split(':')[1]!==orig[id][0]+'/'+orig[id][1])); d.printLines=qa('#printPages .pg-colline').length; window.dispatchEvent(new Event('afterprint')); await w(800); try { E.rail.draw(); await w(500); const sr=q('#railMini')&&q('#railMini').shadowRoot; const root=sr||q('#railMini'); const rw={}; if(root) for(const e of root.querySelectorAll('[data-id]')){ if(ed[e.dataset.id]&&!rw[e.dataset.id]) rw[e.dataset.id]=e.offsetWidth; } d.rail=rw; d.railRatio=rw.p0&&ed.p0?+(rw.p0/ed.p0[1]).toFixed(3):null; const wide=Object.keys(rw).filter(k=>ed[k][0]===0), nar=Object.keys(rw).filter(k=>ed[k][0]>0); d.railW=[...new Set(wide.map(k=>rw[k]))].concat(['|'],[...new Set(nar.map(k=>rw[k]))]); } catch(e){ d.rail={err:String(e)}; } d.errs=window.__errs.slice(); return (d.printPages===d.editPages&&d.mismatch.length===0&&d.inPrint===14&&d.printLines>=2&&Math.abs(d.railRatio-1)<0.02&&d.railW.length===3&&Math.abs(d.railW[0]/d.railW[2]-2)<0.05&&d.errs.length===0)||JSON.stringify(d)"),
        step("단 너비 ⑤ 같은 너비로 되돌리면 widths 지워짐 · 직접 입력 '3, 3'(같음)은 지움 · '9, 1'(15% 보다 좁음)은 오류 · 창이 남고 문서 그대로 · '1.5, 1' 통과 · 속성 탭 '2단 (너비 1.5:1)'",
             CW + " const d={}; d.err=await setup(2,''); d.cols=S.deck.page.columns; d.hasWidths='widths' in (S.deck.page.columns||{}); const s=S.deck.blocks.map(b=>spot(b.id)); d.ws=[...new Set(s.map(o=>o.w))]; d.xs=[...new Set(s.map(o=>o.x))]; d.lines=lines(); d.err2=await setup(2,'custom','3, 3'); d.cols2=S.deck.page.columns; d.err3=await setup(2,'custom','9, 1'); d.dlgOpen=!!q('#psOk'); if(q('#psCancel')) q('#psCancel').click(); await w(300); d.cols3=S.deck.page.columns; d.err4=await setup(2,'custom','1.5, 1'); d.cols4=S.deck.page.columns; E.side().showTab('props'); E.ed.focus(); E.ed.select({id:S.deck.blocks[0].id,off:0}); await w(800); const h3=qa('.sec h3').find(h=>h.textContent==='문서'); d.props=h3?h3.parentElement.textContent.replace(/\\s+/g,' ').slice(0,120):null; d.errs=window.__errs.slice(); return (d.err===''&&!d.hasWidths&&d.ws.length===1&&d.err2===''&&!('widths' in d.cols2)&&/15%/.test(d.err3)&&d.dlgOpen&&!('widths' in d.cols3)&&d.err4===''&&JSON.stringify(d.cols4.widths)==='[1.5,1]'&&/2단 \\(너비 1\\.5:1\\)/.test(d.props||'')&&d.errs.length===0)||JSON.stringify(d)"),
        step('단 너비 ⑥ 4단(쪽 설정 1~4) · 단 너비 선택지 · 같은 너비 4단 - 구분선 쪽마다 3개 · 표 행 나눔·머리글 되풀이 / 2:1:1:1 - 단 너비 두 가지(2배) · 넓은 단 가운데서 넘치는 표는 표째 다음(가장 좁은) 단으로 옮겨 거기서 행 나눔(표 너비 = 좁은 단 · PG-101 ② 규칙 0.25.232)',
             CW + ' const d={}; const bs=[]; for(let i=0;i<24;i++) bs.push(para(\'p\'+i,3)); bs.splice(10,0,{id:\'t1\',type:\'table\',cols:[50,50],rows:Array.from({length:40},(_,i)=>({id:\'r\'+i,...(i===0?{head:true}:{}),cells:[{id:\'c\'+i+\'a\',blocks:[{id:\'cp\'+i+\'a\',type:\'p\',runs:[{t:i===0?\'머리\':\'행 \'+i}]}]},{id:\'c\'+i+\'b\',blocks:[{id:\'cp\'+i+\'b\',type:\'p\',runs:[{t:\'둘째 \'+i}]}]}]}))}); await setDoc(bs); d.err=await setup(4,\'\'); d.cols=S.deck.page.columns; q(\'[data-act=setup]\').click(); await w(150); d.opts=qa(\'#psCols option\').map(o=>o.value); d.wopts4=(q(\'#psCols\').value=\'4\', q(\'#psCols\').onchange(), qa(\'#psColW option\').map(o=>o.textContent)); q(\'#psCancel\').click(); await w(200); const s=S.deck.blocks.map(b=>[b.id,spot(b.id)]); d.xs=[...new Set(s.map(([,o])=>o.x))].sort((a,b)=>a-b); d.ws=[...new Set(s.map(([,o])=>o.w))]; if(!S.deck.page.columns.line) await menu(\'단 사이 구분선\'); const L=lines(); d.lineN=L.length; d.linesByTop={}; for(const l of L){ d.linesByTop[l.top]=(d.linesByTop[l.top]||0)+1; } d.lineXs=[...new Set(L.map(l=>l.x))].sort((a,b)=>a-b); const t=q(\'#ed > [data-id=t1]\'); d.colrows=t.querySelectorAll(\'tr.pg-colrow\').length; d.headreps=t.querySelectorAll(\'tr.pg-headrep\').length; d.pages=S.pages; d.err4w=await setup(4,\'2,1,1,1\'); const s2=S.deck.blocks.map(b=>[b.id,spot(b.id)]); d.xs4w=[...new Set(s2.map(([,o])=>o.x))].sort((a,b)=>a-b); d.ws4w=[...new Set(s2.map(([,o])=>o.w))].sort((a,b)=>b-a); d.colrows4w=q(\'#ed > [data-id=t1]\').querySelectorAll(\'tr.pg-colrow\').length; d.t4w=spot(\'t1\'); d.lines4w=lines().length; d.errs=window.__errs.slice(); return (d.err===\'\'&&JSON.stringify(d.opts)===\'["1","2","3","4"]\'&&JSON.stringify(d.wopts4)===\'["같게","2:1:1:1","1:1:1:2","비율 직접 입력"]\'&&d.xs.length===4&&d.ws.length===1&&d.lineN===3*d.pages&&d.colrows>0&&d.headreps>=1&&d.err4w===\'\'&&d.xs4w.length===4&&d.ws4w.length===2&&Math.abs(d.ws4w[0]/d.ws4w[1]-2)<0.05&&d.colrows4w>0&&d.t4w&&d.t4w.x>0&&d.t4w.w===d.ws4w[1]&&d.errs.length===0)||JSON.stringify(d)'),
        step("단 너비 ⑦ 구역 나누기 3단 - [단] 메뉴 '2 : 1 : 1' → 구역 표시 '여기서부터 3단 (2:1:1)'(문단이 단 경계에서 나뉘어 두 단에 다 들어갈 수 있다 - 단 자리 2개 이상) · 직접 입력 '1, 1, 2' · 같은 너비 · 실행 취소 · 다시 실행 · 저장(서버 문서)",
             CW + ' const d={}; await setup(1,\'\'); const bs=[]; for(let i=0;i<10;i++) bs.push(para(\'p\'+i,3)); await setDoc(bs); E.ed.focus(); E.ed.select({id:\'p2\',off:0}); await w(200); await menu(\'여기서부터 3단\'); const k=S.deck.blocks.findIndex(b=>b.type===\'break\'&&b.kind===\'section\'); d.k=k; d.sec0=S.deck.blocks[k]&&S.deck.blocks[k].columns; E.ed.focus(); E.ed.select({id:\'p5\',off:0}); await w(200); d.items=await menuItems(); await menu(\'2 : 1 : 1\'); d.sec1=S.deck.blocks[k].columns; d.label=el(S.deck.blocks[k].id).dataset.label; d.dw=el(S.deck.blocks[k].id).dataset.widths; const s=S.deck.blocks.slice(k+1).map(b=>[b.id,spot(b.id)]); d.xs=[...new Set(s.map(([,o])=>o.x))].sort((a,b)=>a-b); d.ws=[...new Set(s.map(([,o])=>o.w))].sort((a,b)=>b-a); const op=window.prompt; window.prompt=()=>\'1, 1, 2\'; try { await menu(\'비율 직접 입력\'); } finally { window.prompt=op; } d.sec2=S.deck.blocks[k].columns; const s2=S.deck.blocks.slice(k+1).map(b=>[b.id,spot(b.id)]); d.xs2=[...new Set(s2.map(([,o])=>o.x))].sort((a,b)=>a-b); d.ws2=[...new Set(s2.map(([,o])=>o.w))].sort((a,b)=>b-a); await menu(\'같은 너비\'); d.sec3=S.deck.blocks[k].columns; await menu(\'1 : 1 : 2\'); E.undo(); await w(700); d.undo=S.deck.blocks[k].columns; E.redo(); await w(700); d.redo=S.deck.blocks[k].columns; S.dirty=true; await E.save(); await w(1200); const r=await (await fetch(\'/api/deck/\'+encodeURIComponent(S.id),{cache:\'no-store\'})).json(); const doc=r.deck||r.data||r; d.saved={page:doc.page&&doc.page.columns, sec:(doc.blocks||[]).filter(b=>b.type===\'break\').map(b=>b.columns)}; d.status=q(\'#status\').textContent; d.errs=window.__errs.slice(); return (d.sec0&&d.sec0.count===3&&!(\'widths\' in d.sec0)&&d.items.includes(\'(x)✓ 여기서부터 3단\')&&d.items.includes(\'2 : 1 : 1\')&&JSON.stringify(d.sec1)===\'{"count":3,"gap":8,"widths":[2,1,1]}\'&&d.label===\'여기서부터 3단 (2:1:1)\'&&d.dw===\'2,1,1\'&&d.xs.length>=2&&d.ws.length===2&&JSON.stringify(d.sec2.widths)===\'[1,1,2]\'&&d.xs2.length===3&&!(\'widths\' in d.sec3)&&!(\'widths\' in d.undo)&&JSON.stringify(d.redo.widths)===\'[1,1,2]\'&&JSON.stringify(d.saved.sec)===\'[{"count":3,"gap":8,"widths":[1,1,2]}]\'&&d.status===\'저장됨\'&&d.errs.length===0)||JSON.stringify(d)'),
    ]


def colw_reload_steps():
    return [step('단 너비 ⑧ 다시 읽기 - 구역 나누기의 widths [1,1,2] · 표시 · 배치 그대로', CW + " const d={}; await w(600); const k=S.deck.blocks.findIndex(b=>b.type==='break'&&b.kind==='section'); d.sec=S.deck.blocks[k]&&S.deck.blocks[k].columns; d.dw=el(S.deck.blocks[k].id).dataset.widths; const s=S.deck.blocks.slice(k+1).map(b=>[b.id,spot(b.id)]); d.xs=[...new Set(s.map(([,o])=>o.x))].sort((a,b)=>a-b); d.ws=[...new Set(s.map(([,o])=>o.w))].sort((a,b)=>b-a); d.errs=window.__errs.slice(); return (d.sec&&JSON.stringify(d.sec.widths)==='[1,1,2]'&&d.dw==='1,1,2'&&d.xs.length===3&&d.ws.length===2&&d.errs.length===0)||JSON.stringify(d)")]


def colw_long_steps():
    return [step('단 너비 ⑨ 긴 문단 - 같은 너비 2단에서도 · 1:2 에서도 단 경계에서 나뉨(.pg-colpart - f68a81c 부터 너비가 다른 단도 나눔 · 전에는 통째로) · 머리 조각은 앞 문단과 같은 단 · 끝에 1단으로 되돌리고 옆 패널 기억을 지운다', CW + "const d={}; await setup(1,''); const bs=[para('f0',6),{id:'lg',type:'p',runs:[{t:TXT.repeat(18)}]},para('f1',2)]; await setDoc(bs); await setup(2,''); await w(400); d.eq={parts:qa('#ed [data-id=lg] .pg-colpart').length, lg:spot('lg'), f0:spot('f0')}; d.err=await setup(2,'custom','1, 2'); await w(500); d.w={parts:qa('#ed [data-id=lg] .pg-colpart').length, lg:spot('lg'), f0:spot('f0'), f1:spot('f1'), cols:S.deck.page.columns}; await setup(1,''); try{localStorage.removeItem('nexaPageSide');localStorage.removeItem('nexa-pageSideTab');}catch(e){} d.errs=window.__errs.slice(); return (d.eq.parts>0&&d.err===''&&d.w.parts>0&&d.w.lg.x===d.w.f0.x&&d.w.lg.pg===d.w.f0.pg&&d.errs.length===0)||JSON.stringify(d);")]



# 미주 묶음 = 표(61656c8 · 행 = 미주 하나) - 길면 쪽을 넘어 행 단위로 이어지고 넘어간 쪽마다 제목 행 되풀이 · 다단 구역 끝 · 보통 표 기능(속성 표 절 · 열 경계 끌기 · 칸 범위)은 걸리지 않음. 개발 세션 탐침 enlong_probe.py. 문서 pgenlong
ENL_DOC = [{"id": f"x{i}", "type": "p", "runs": [{"t": f"문단 {i} 글 "}, {"t": "주", "en": f"미주 {i} - 조금 긴 미주 글입니다. 두 줄이 되도록 길게 적습니다. 가나다라마바사 아자차카타파하 가나다라마바사 아자차카타파하 가나다라마바사."}]} for i in range(90)] + [{"id": "endnotes", "type": "endnotes"}]


def enlong_steps():
    return [
        step("미주 표 ① 미주 90개 - 묶음은 table.pg-endnotes · 미주 행이 여러 쪽에 걸침 · 쪽 경계에 잘린 행 0 · 넘어간 쪽마다 제목 행 되풀이(headrep = 걸친 쪽 수 - 1) · 칸 테두리 0 · 오류 없음",
             ENW + "await w(1500); const errs=[]; const on=(e)=>errs.push(String(e.message||e)); window.addEventListener('error',on); E.flow.reflow(); await w(1500); window.removeEventListener('error',on); "
                   "const t=q('#ed > .pg-endnotes'); const sheets=qa('#sheets .pg-sheet').map(s=>s.getBoundingClientRect()); const pg=(y)=>{ let k=0; sheets.forEach((s,i)=>{ if(s.top<=y+1) k=i; }); return k; }; "
                   "const items=qa('#ed > .pg-endnotes tr.pg-en-item'); const pages=[...new Set(items.map(x=>pg(x.getBoundingClientRect().top)))]; const cut=items.filter(x=>{ const r=x.getBoundingClientRect(), s=sheets[pg(r.top)]; return r.bottom>s.bottom+1; }).length; "
                   "const d={tag:t&&t.tagName,pages:S.pages,items:items.length,itemPages:pages.length,gap:qa('#ed > .pg-endnotes tr.pg-gaprow').length,headrep:qa('#ed > .pg-endnotes tr.pg-headrep').length,cut,bd:getComputedStyle(items[0].children[1]).borderTopWidth,head:nos((t.querySelector('tr.pg-en-head')||{}).textContent||''),first:nos(items[0].textContent).slice(0,8),errs}; "
                   "return (d.tag==='TABLE'&&d.items===90&&d.itemPages>=3&&d.cut===0&&d.headrep===d.itemPages-1&&d.gap>=1&&d.bd==='0px'&&d.head==='미주'&&d.first.startsWith('i.미주0')&&errs.length===0)||J(d);"),
        step("미주 표 ② 미주 표는 보통 표가 아님 - 항목을 눌러도 속성 탭에 표 절이 없음 · 칸 경계 가까이에서 열 경계 끌기 표시(pg-colrz) 없음 · Shift+누르기로 칸 범위(pg-csel) 안 생김 · 문서의 table.pg-table 수 0 · 넷째 항목을 눌러 고치면 그 미주 글",
             ENW + "if(document.body.classList.contains('noside')) q('#sideBtn').click(); await w(200); q('#sideTabs [data-stab=props]').click(); await w(200); const t=q('#ed > .pg-endnotes'); const it=qa('#ed > .pg-endnotes tr.pg-en-item'); "
                   "const td=it[1].children[1], r=td.getBoundingClientRect(); td.dispatchEvent(new MouseEvent('mousedown',{bubbles:true,cancelable:true,clientX:r.left+3,clientY:r.top+3,button:0})); td.dispatchEvent(new MouseEvent('mouseup',{bubbles:true,clientX:r.left+3,clientY:r.top+3,button:0})); await w(400); "
                   "const secs=qa('#sp-props .sec h3').map(h=>h.textContent.trim()); const x=it[1].children[0].getBoundingClientRect().right; td.dispatchEvent(new MouseEvent('mousemove',{bubbles:true,clientX:x+1,clientY:r.top+3})); await w(100); const rz=t.classList.contains('pg-colrz'); "
                   "it[3].children[1].dispatchEvent(new MouseEvent('mousedown',{bubbles:true,cancelable:true,clientX:r.left+3,clientY:it[3].getBoundingClientRect().top+3,button:0,shiftKey:true})); await w(300); const csel=qa('#ed .pg-csel').length; "
                   "const op=window.prompt; window.prompt=()=>'고친 미주 셋'; try{ it[3].children[1].click(); } finally { window.prompt=op; } await w(600); const en3=(S.deck.blocks.find(b=>b.id==='x3').runs.find(r=>r.en)||{}).en; "
                   "const d={secs,rz,csel,pgt:qa('#ed table.pg-table').length,en3}; return (!secs.some(h=>/^표|^행|^열|^칸/.test(h))&&!rz&&csel===0&&d.pgt===0&&en3==='고친 미주 셋')||J(d);"),
        step("미주 표 ③ 문서가 2단(구분선 켬)일 때 끝의 미주 표 - 행이 두 단에 나뉘어 흐름(pg-colrow · 단 두 자리 · 표 너비 = 단 너비) · 칸 테두리 0(선이 생기지 않음) · 행은 쪽 경계에서 잘리지 않음 · 인쇄 시작",
             ENW + "S.deck.page.columns={count:2,gap:8,line:true}; E.ed.refresh(); S.dirty=true; E.flow.rerun(); await w(2500); const t=q('#ed > .pg-endnotes'); const items=qa('#ed > .pg-endnotes tr.pg-en-item'); "
                   "const sheets=qa('#sheets .pg-sheet').map(s=>s.getBoundingClientRect()); const pg=(y)=>{ let k=0; sheets.forEach((s,i)=>{ if(s.top<=y+1) k=i; }); return k; }; const cut=items.filter(x=>{ const r=x.getBoundingClientRect(), s=sheets[pg(r.top)]; return r.bottom>s.bottom+1; }).length; "
                   "const cs=getComputedStyle(items[0].children[1]); const xs=[...new Set(items.map(x=>Math.round(x.getBoundingClientRect().left)))]; "
                   "const d={colrows:t.querySelectorAll('tr.pg-colrow').length,xs:xs.length,tw:Math.round(t.getBoundingClientRect().width),edw:q('#ed').offsetWidth,bd:[cs.borderTopWidth,cs.borderLeftWidth],items:items.length,cut}; window.dispatchEvent(new Event('beforeprint')); await w(800); "
                   "return (d.colrows>0&&d.xs===2&&d.tw<d.edw/2&&d.bd.join()==='0px,0px'&&d.items===90&&d.cut===0&&qa('#printPages .pg-printpage').length>=2)||J(d);"),
        step("  인쇄 매체 - 쪽 사본마다 그 쪽 상자 안에 든 미주 행만 세어 모두 더하면 90 · 사본의 묶음도 표",
             ENW + "const pt=qa('#printPages .pg-endnotes'); const vis=pt.map(b=>{ const pp=b.closest('.pg-printpage').getBoundingClientRect(); return [...b.querySelectorAll('tr.pg-en-item')].filter(r=>{ const x=r.getBoundingClientRect(); return x.height>0&&x.top>=pp.top-1&&x.bottom<=pp.bottom+1; }).length; }); const sum=vis.reduce((a,b)=>a+b,0); "
                   "return (sum===90&&pt.every(b=>b.tagName==='TABLE'))||J({vis,sum,tags:pt.map(b=>b.tagName)});",
             cdp=[{"method": "Emulation.setEmulatedMedia", "params": {"media": "print"}, "wait": 300}]),
        step("  화면 매체 → afterprint → 사본 없음 · 1단으로 되돌리고 저장(다음 문서로 갈 때 '저장 안 됨' 경고가 뜨지 않게) · 끝에 옆 패널 기억을 지운다",
             ENW + "window.dispatchEvent(new Event('afterprint')); await w(700); const n=qa('#printPages .pg-printpage').length; S.deck.page.columns={count:1}; E.ed.refresh(); S.dirty=true; E.flow.rerun(); await w(1500); await E.save(); await w(900); try{localStorage.removeItem('nexaPageSide');localStorage.removeItem('nexa-pageSideTab');}catch(e){} "
                   "return (n===0&&!q('#ed > .pg-endnotes').classList.contains('pg-coltable')&&!S.dirty&&q('#status').textContent==='저장됨')||J({n,cls:q('#ed > .pg-endnotes').className,dirty:S.dirty,st:q('#status').textContent});",
             cdp=[{"method": "Emulation.setEmulatedMedia", "params": {"media": "screen"}, "wait": 200}]),
    ]


# 너비가 다른 단의 문단 나눔(f68a81c · PG-101) - 꼬리 조각 .pg-colpart(block · 제 단 너비 · 왼쪽 = 단 x 차). 글자는 공백 아닌 글자 하나하나의 사각형으로 본다(줄 끝 공백 사각형은 단 밖으로 나갈 수 있어 판정에 쓰지 않음). 문서 pgusplit
US = ("const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s), qa=(s)=>[...document.querySelectorAll(s)]; const R=(x)=>Math.round(x); const J=(x)=>JSON.stringify(x); "
      "if(!window.__errs){ window.__errs=[]; window.addEventListener('error',(e)=>window.__errs.push(String(e.message||e))); } "
      "await until(()=>window.NexaPageEditor&&NexaPageEditor.S.deck,8000); await w(400); const E=NexaPageEditor, S=E.S, T=NexaText; "
      "const TXT='가나다라마바사 아자차카 타파하 quick brown fox jumps over the lazy dog 그리고 다시 '; const para=(id,n,x)=>({id,type:'p',runs:[{t:TXT.repeat(n)}],...(x||{})}); "
      "const ed=q('#ed'); const Z=()=>ed.getBoundingClientRect().width/ed.offsetWidth||1; const blk=(id)=>S.deck.blocks.find(b=>b.id===id); "
      "const bodies=()=>{ const sh=qa('#sheets .pg-sheet').map(s=>s.getBoundingClientRect()); const mm=sh.length?sh[0].height/S.box.h:1; return sh.map(s=>({top:s.top+S.box.t*mm, bottom:s.bottom-S.box.b*mm})); }; "
      "const pgOf=(y)=>{ let k=-1; qa('#sheets .pg-sheet').map(s=>s.getBoundingClientRect()).forEach((s,i)=>{ if(y>=s.top-1&&y<=s.bottom+1) k=i; }); return k; }; "
      "const glyphs=(el)=>{ const tw=document.createTreeWalker(el,4), rg=document.createRange(), h=ed.getBoundingClientRect(), z=Z(), out=[]; let n; while((n=tw.nextNode())){ if(n.parentElement&&n.parentElement.closest('.pg-gap')) continue; const d=n.data; for(let i=0;i<d.length;i++){ if(/\\s/.test(d[i])) continue; rg.setStart(n,i); rg.setEnd(n,i+1); const r=rg.getBoundingClientRect(); if(r.width>0&&r.height>0) out.push({l:(r.left-h.left)/z, r:(r.right-h.left)/z, t:r.top, b:r.bottom}); } } return out; }; "
      "const info=(id)=>{ const el=q('#ed > [data-id=\"'+id+'\"]'); if(!el) return null; const gs=glyphs(el), xs=el._pgXs||[0], ws=el._pgWs||[ed.offsetWidth], B=bodies(); "
      "  const colOf=(r)=>{ let k=0; xs.forEach((x,i)=>{ if(r.l>=x-2) k=i; }); return k; }; let bad=0, below=0; const seq=[]; "
      "  for(const r of gs){ const c=colOf(r); if(r.r>xs[c]+ws[c]+1||r.l<xs[c]-1) bad++; const pg=pgOf((r.t+r.b)/2); if(pg<0||r.b>B[pg].bottom+1) below++; const key=pg+':'+c; if(seq[seq.length-1]!==key) seq.push(key); } "
      "  const parts=[...el.querySelectorAll('.pg-colpart')].map(p=>({disp:p.style.display,w:Math.round(parseFloat(p.style.width)||0),left:Math.round(parseFloat(p.style.left)||0),bf:getComputedStyle(p,'::before').content})); "
      "  return {ws:ws.map(R), xs:xs.map(R), parts, seq, bad, below, n:gs.length, text:el.textContent}; }; "
      "const lineRects=(el)=>{ const tw=document.createTreeWalker(el,4), rg=document.createRange(), h=ed.getBoundingClientRect(), z=Z(), out=[]; let n; while((n=tw.nextNode())){ rg.selectNodeContents(n); for(const r of rg.getClientRects()){ if(r.width>0&&r.height>0) out.push({l:(r.left-h.left)/z, r:(r.right-h.left)/z, t:r.top, b:r.bottom}); } } return out; }; "
      "const overlap=()=>{ const all=[]; for(const el of ed.children){ if(!el.dataset.id) continue; for(const r of lineRects(el)) all.push({id:el.dataset.id, ...r}); } let n=0; const ex=[]; for(let i=0;i<all.length;i++) for(let j=i+1;j<all.length;j++){ const a=all[i], b=all[j]; if(a.id===b.id) continue; const ox=Math.min(a.r,b.r)-Math.max(a.l,b.l), oy=Math.min(a.b,b.b)-Math.max(a.t,b.t); if(ox>2&&oy>3){ n++; if(ex.length<3) ex.push(a.id+'x'+b.id); } } return {n, ex}; }; "
      "const setDoc=async(bs,cols)=>{ S.deck.blocks=bs; S.deck.objects=[]; S.deck.page.columns=cols; E.ed.refresh(); S.dirty=true; E.flow.rerun(); await w(1600); }; "
      "const okInfo=(x)=>x&&x.bad===0&&x.below===0; ")
US_ONE = ("await setDoc([para('a',3),para('b',26),para('c',3),para('d',30),para('e',2)],{count:2,gap:8,widths:[2,1]}); ")


def usplit_steps():
    return [
        step("단 문단 나눔 ① 2:1 - 긴 문단 b 는 넓은 단 → 좁은 단으로 · d 는 좁은 단 → 다음 쪽 넓은 단으로 나뉨(꼬리 조각 block · 너비 = 그 단 너비) · 공백 아닌 글자가 모두 제 단 x 범위 안 · 쪽 본문 아래 끝을 넘지 않음 · 블록끼리 겹침 0 · 글 그대로 · 다시 돌려도 같음",
             US + US_ONE + "const d={pages:S.pages}; for(const id of ['a','b','c','d','e']) d[id]=info(id); d.ov=overlap(); d.same=d.b.text===TXT.repeat(26)&&d.d.text===TXT.repeat(30); "
                  "const pw=(x,c)=>x.parts.some(p=>p.disp==='block'&&Math.abs(p.w-x.ws[c])<=1); E.flow.rerun(); await w(1000); const b2=info('b'), d2=info('d'); d.stable=J(b2.parts)===J(d.b.parts)&&J(d2.parts)===J(d.d.parts); "
                  "return (['a','b','c','d','e'].every(id=>okInfo(d[id]))&&d.b.parts.length>=1&&d.b.seq.join()==='0:0,0:1'&&pw(d.b,1)&&d.d.parts.length>=1&&d.d.seq.some(k=>k.startsWith('1:0'))&&pw(d.d,0)&&d.ov.n===0&&d.same&&d.stable&&window.__errs.length===0)||J({pages:d.pages,b:{...d.b,text:0},d:{...d.d,text:0},ov:d.ov,same:d.same,stable:d.stable,errs:window.__errs});"),
        step("단 문단 나눔 ② 꼬리 조각 안에 커서(그 조각의 글자 자리 - 브라우저 선택) → 진짜 글 입력(CDP insertText 'QZ')이 모형의 같은 글자 자리에 들어감 · 커서는 그 뒤 · 다시 나뉨 · 글자 범위 그대로",
             US + "await w(800); const off=window.__usOff, b0=window.__usBefore, t=T.text(blk('b').runs), x=info('b'), sel=E.ed.selection(); return (typeof off==='number'&&t===b0.slice(0,off)+'QZ'+b0.slice(off)&&sel&&sel.f.id==='b'&&sel.f.off===off+2&&x.parts.length>=1&&okInfo(x))||J({off,at:t.indexOf('QZ'),sel:sel&&sel.f,parts:x.parts.length,bad:x.bad,below:x.below});",
             pre="const uEl=document.querySelector('#ed > [data-id=b]'); const uPart=uEl.querySelector('.pg-colpart'); const uTn=document.createTreeWalker(uPart,4).nextNode(); document.querySelector('#ed').focus(); const uPre=document.createRange(); uPre.setStart(uEl,0); uPre.setEnd(uTn,7); window.__usOff=uPre.toString().length; window.__usBefore=NexaText.text(S.deck.blocks.find(x=>x.id==='b').runs); const rg=document.createRange(); rg.setStart(uTn,7); rg.collapse(true); getSelection().removeAllRanges(); getSelection().addRange(rg); document.dispatchEvent(new Event('selectionchange'));",
             cdp=[{"method": "Input.insertText", "params": {"text": "QZ"}, "wait": 900}]),
        step("  꼬리 조각 안에서 Backspace 두 번(beforeinput) → 원래 글 · Enter → 그 자리에서 문단이 둘로(뒤 문단 = 남은 글) · 실행 취소 → 한 문단 · 원래 글",
             US + "const off=window.__usOff, b0=window.__usBefore; const bi=(t)=>q('#ed').dispatchEvent(new InputEvent('beforeinput',{inputType:t,bubbles:true,cancelable:true})); E.ed.focus(); E.ed.select({id:'b',off:off+2}); await w(100); bi('deleteContentBackward'); bi('deleteContentBackward'); await w(500); const t1=T.text(blk('b').runs); "
                  "E.ed.select({id:'b',off}); await w(100); bi('insertParagraph'); await w(900); const k=S.deck.blocks.findIndex(x=>x.id==='b'), nb=S.deck.blocks[k+1], t2=T.text(blk('b').runs), t3=nb?T.text(nb.runs):''; "
                  "E.undo(); await w(900); const t4=T.text(blk('b').runs), n4=S.deck.blocks.length; "
                  "return (t1===b0&&t2===b0.slice(0,off)&&t3===b0.slice(off)&&t4===b0&&n4===5)||J({ok1:t1===b0,t2:t2.length,t3:t3.length,ok4:t4===b0,n4});"),
        step("단 문단 나눔 ③ 저장 · 끝에 옆 패널 기억을 지운다",
             US + "await E.save(); await w(900); try{localStorage.removeItem('nexaPageSide');localStorage.removeItem('nexa-pageSideTab');}catch(e){} const d=await (await fetch('/api/deck/'+S.id,{cache:'no-store'})).json(); window.__usParts=info('b').parts.length; "
                  "return (q('#status').textContent==='저장됨'&&JSON.stringify(d.page.columns.widths)==='[2,1]'&&d.blocks.length===5)||J({st:q('#status').textContent,cols:d.page.columns,n:d.blocks.length});"),
    ]


def usplit_reload_steps():
    return [
        step("단 문단 나눔 ③ 다시 읽기 - 같은 나눔(b · d 꼬리 조각 · 글자 범위 · 겹침 0)",
             US + "await w(1500); const b=info('b'), d=info('d'), ov=overlap(); return (b.parts.length>=1&&b.seq.join()==='0:0,0:1'&&d.parts.length>=1&&okInfo(b)&&okInfo(d)&&ov.n===0)||J({b:{...b,text:0},d:{...d,text:0},ov});"),
        step("단 문단 나눔 ④ 1:2:1 3단 · 쪽을 넘는 아주 긴 문단(70배) - 조각 셋 이상 · 2쪽 이상 · 글자 범위 · 쪽 본문 · 겹침 0",
             US + "await setDoc([para('a',2),para('b',70),para('c',2)],{count:3,gap:6,widths:[1,2,1]}); const b=info('b'), ov=overlap(); return (S.pages>=2&&b.parts.length>=3&&okInfo(b)&&okInfo(info('c'))&&ov.n===0&&b.text===TXT.repeat(70))||J({pages:S.pages,b:{...b,text:b.text.length},ov});"),
        step("단 문단 나눔 ⑤ 각주가 꼬리 조각에 있으면 그 쪽 아래에 각주 - 2:1 · 좁은 단 → 다음 쪽으로 넘는 문단의 끝 글자에 각주 · 각주 상자의 쪽 = 그 글자의 쪽 · 그 쪽의 본문 글자는 각주 상자 위",
             US + "const bs=[para('a',3),para('b',26),para('c',3),{id:'d',type:'p',runs:[{t:TXT.repeat(30)},{t:'끝',fn:'꼬리 조각 각주'}]},para('e',2)]; await setDoc(bs,{count:2,gap:8,widths:[2,1]}); "
                  "const sp=q('#ed [data-fn]'), r=[...sp.getClientRects()].pop(), pg=pgOf((r.top+r.bottom)/2); const box=qa('#fnotes .pg-fnotes').find(x=>/꼬리 조각 각주/.test(x.textContent)); const bp=box?+box.dataset.page-1:-1; const btop=box?box.getBoundingClientRect().top:0; "
                  "const d=info('d'); const onPg=glyphs(q('#ed > [data-id=d]')).filter(g=>pgOf((g.t+g.b)/2)===pg); const maxB=Math.max(...onPg.map(g=>g.b)); "
                  "return (d.parts.length>=1&&box&&bp===pg&&maxB<=btop+1&&d.bad===0)||J({pg,bp,maxB:R(maxB),btop:R(btop),parts:d.parts.length,bad:d.bad});"),
        step("단 문단 나눔 ⑥ 목록 문단(번호) - 글머리는 머리 조각에만(꼬리 조각의 ::before 없음) · 들여쓰기 10mm 문단 - 꼬리 조각 너비 ≤ 그 단 너비 · 둘 다 글자 범위 · 겹침 0",
             US + "await setDoc([para('a',3),para('b',26,{list:{kind:'number',level:0}}),para('c',3),para('d',30,{indent:10}),para('e',2)],{count:2,gap:8,widths:[2,1]}); const b=info('b'), d=info('d'), ov=overlap(); "
                  "const okB=b.parts.length>=1&&b.parts.every(p=>p.bf==='none'||p.bf==='normal'), okD=d.parts.length>=1&&d.parts.every(p=>p.w<=Math.max(...d.ws)+1); "
                  "return (okB&&okD&&okInfo(b)&&okInfo(d)&&ov.n===0)||J({b:{...b,text:0},d:{...d,text:0},ov});"),
        step("단 문단 나눔 ⑦ 나누지 않는 문단(바탕색 fill) - 넓은 단의 남은 자리에 안 들어가면 조각 없이 통째로 다음(좁은) 단에 · 글자 범위 · 쪽 본문 · 겹침 0(그 단보다 긴 바탕색 문단은 쪽 아래로 넘친다 - 나누지 않는 한계)",
             US + "let b=null, ov=null, an=0; for(const n of [20,22,24,26,28,30]){ an=n; await setDoc([para('a',n),para('b',6,{fill:'#eeeeee'}),para('c',2)],{count:2,gap:8,widths:[2,1]}); b=info('b'); ov=overlap(); if(b.seq[0]==='0:1') break; } return (b.parts.length===0&&b.seq.length===1&&b.seq[0]==='0:1'&&okInfo(b)&&ov.n===0)||J({an,b:{...b,text:0},ov});"),
        step("단 문단 나눔 ⑧ 구역 나누기(2:1 구역 → 1단) - 구역 끝 균형과 함께 나뉘어도 겹침 0 · 뒤 1단 문단은 두 단의 글 아래",
             US + "await setDoc([para('a',3),para('b',20),para('c',2),{id:'sx',type:'break',kind:'section',columns:{count:1}},para('t',2)],{count:2,gap:8,widths:[2,1]}); const ov=overlap(), b=info('b'); "
                  "const up=Math.max(...['a','b','c'].flatMap(id=>glyphs(q('#ed > [data-id='+id+']')).map(g=>g.b))), tt=Math.min(...glyphs(q('#ed > [data-id=t]')).map(g=>g.t)); "
                  "return (ov.n===0&&okInfo(b)&&tt>=up-1)||J({ov,b:{...b,text:0},up:R(up),tt:R(tt)});"),
        step("단 문단 나눔 ⑨ 인쇄 시작 - 쪽 사본에도 꼬리 조각(block) · 쪽 미리보기 사본(Shadow)에도 꼬리 조각",
             US + "await setDoc([para('a',3),para('b',26),para('c',3),para('d',30),para('e',2)],{count:2,gap:8,widths:[2,1]}); E.rail.draw(); await w(600); const sr=q('#railMini').shadowRoot; const rail=sr?[...sr.querySelectorAll('.pg-colpart')].filter(p=>p.style.display==='block').length:-1; "
                  "window.dispatchEvent(new Event('beforeprint')); await w(800); const pr=qa('#printPages .pg-colpart').filter(p=>p.style.display==='block').length; return (rail>=2&&pr>=2)||J({rail,pr});"),
        step("  인쇄 매체 - 사본의 꼬리 조각 글자가 그 쪽 상자 안(공백 아닌 글자 중 쪽 상자 밖으로 나가 보이는 것 0)",
             US + "let out=0, n=0; for(const pp of qa('#printPages .pg-printpage')){ const box=pp.getBoundingClientRect(); for(const part of pp.querySelectorAll('.pg-colpart')){ const tw=document.createTreeWalker(part,4), rg=document.createRange(); let t; while((t=tw.nextNode())){ for(let i=0;i<t.data.length;i+=7){ if(/\\s/.test(t.data[i])) continue; rg.setStart(t,i); rg.setEnd(t,i+1); const r=rg.getBoundingClientRect(); if(!r.width) continue; if(r.top>=box.top-1&&r.bottom<=box.bottom+1){ n++; if(r.left<box.left-1||r.right>box.right+1) out++; } } } } } return (n>0&&out===0)||J({n,out});",
             cdp=[{"method": "Emulation.setEmulatedMedia", "params": {"media": "print"}, "wait": 300}]),
        step("  화면 매체 → afterprint",
             US + "window.dispatchEvent(new Event('afterprint')); await w(700); return qa('#printPages .pg-printpage').length===0||'left';",
             cdp=[{"method": "Emulation.setEmulatedMedia", "params": {"media": "screen"}, "wait": 200}]),
        step("단 문단 나눔 ⑩ 같은 너비 2단 · 1단으로 되돌리면 너비가 다른 단의 조각이 걷힘(display:block · width 남지 않음) · 1단에서는 조각 0 · 저장 · 끝에 옆 패널 기억을 지운다",
             US + "S.deck.page.columns={count:2,gap:8}; E.ed.refresh(); S.dirty=true; E.flow.rerun(); await w(1600); const eq=qa('#ed .pg-colpart').map(p=>[p.style.display,p.style.width]).filter(x=>x[0]==='block'||x[1]); const ov=overlap(); "
                  "S.deck.page.columns={count:1}; E.ed.refresh(); S.dirty=true; E.flow.rerun(); await w(1600); const one=qa('#ed .pg-colpart').length; await E.save(); await w(900); try{localStorage.removeItem('nexaPageSide');localStorage.removeItem('nexa-pageSideTab');}catch(e){} "
                  "return (eq.length===0&&ov.n===0&&one===0&&!S.dirty)||J({eq,ov,one,dirty:S.dirty});"),
        # 꼬리 조각 경계 조작(b6d1038 · 실제 키 CDP) - 2:1 머리 → 꼬리 경계 · 1:2:1 조각 사이 경계 · 세 번 클릭(click detail 3)
        step("단 문단 나눔 경계 준비 - 2:1 · 긴 문단 b(26배) · 꼬리 조각 시작 글자 자리(T0)를 기억",
             US + "await setDoc([para('a',3),para('b',26),para('c',2)],{count:2,gap:8,widths:[2,1]}); const b=q('#ed > [data-id=b]'), p=b.querySelector('.pg-colpart'); if(!p) return 'no part'; const r=document.createRange(); r.setStart(b,0); r.setEnd(p,0); window.__t0=r.toString().length; return window.__t0>100||J({t0:window.__t0});"),
        step("단 문단 나눔 경계-a 머리 조각 끝(b:T0)에서 → (실제 키) → b:T0+1(조각 경계에서 한 번에 한 글자)",
             H + "const s=E.ed.selection(); return (s&&s.f.id==='b'&&s.f.off===window.__t0+1&&s.a.off===s.f.off)||JSON.stringify({s,t0:window.__t0});",
             pre="E.ed.focus();E.ed.select({id:'b',off:window.__t0},{id:'b',off:window.__t0});", cdp=KEY("ArrowRight", "ArrowRight", 39)),
        step("단 문단 나눔 경계-b 경계 앞(b:T0-2)에서 Shift+→ ×4(실제 키) → 선택 b:T0-2 ~ b:T0+2",
             H + "const s=E.ed.selection(); return (s&&s.a.off===window.__t0-2&&s.f.off===window.__t0+2)||JSON.stringify({s,t0:window.__t0});",
             pre="E.ed.focus();E.ed.select({id:'b',off:window.__t0-2},{id:'b',off:window.__t0-2});", cdp=KEY("ArrowRight", "ArrowRight", 39, 8) * 4),
        step("단 문단 나눔 경계-c 꼬리 조각 안 세 번 클릭(click detail 3) → 문단 전체 b:0 ~ b:글자 수",
             H + "const b=document.querySelector('#ed > [data-id=b]'), p=b.querySelector('.pg-colpart'), t=document.createTreeWalker(p,4).nextNode(); const rg=document.createRange(); rg.setStart(t,3); rg.setEnd(t,4); const r=rg.getBoundingClientRect(); "
             "getSelection().setBaseAndExtent(t,3,t,3); for(const [ty,d] of [['mousedown',3],['mouseup',3],['click',3]]) t.parentElement.dispatchEvent(new MouseEvent(ty,{bubbles:true,cancelable:true,button:0,detail:d,clientX:r.left+2,clientY:(r.top+r.bottom)/2})); await new Promise(z=>setTimeout(z,300)); "
             "const s=E.ed.selection(), n=tx(S.deck.blocks.find(x=>x.id==='b')).length; return (s&&s.a.id==='b'&&s.f.id==='b'&&Math.min(s.a.off,s.f.off)===0&&Math.max(s.a.off,s.f.off)===n)||JSON.stringify({s,n});"),
        step("단 문단 나눔 경계-g 2:1 머리 조각 끝 줄 가운데에서 ↓(실제 키) → 꼬리 조각 첫 줄 · 가로 자리 한 글자 안(c772508 · cc570c7)",
             H + "const qb=()=>document.querySelector('#ed > [data-id=b]'); const pts=()=>[...qb().querySelectorAll('.pg-colpart')]; const offAt=(n,i)=>{ const r=document.createRange(); r.setStart(qb(),0); r.setEnd(n,i); return r.toString().length; }; const lines=(k)=>{ const root=k<0?qb():pts()[k]; const tw=document.createTreeWalker(root,4); const cs=[]; let n; while((n=tw.nextNode())){ if(k<0&&n.parentElement.closest('.pg-colpart')) continue; if(n.parentElement.closest('.pg-gap')) continue; for(let i=0;i<n.data.length;i++){ if(/\\\\s/.test(n.data[i])) continue; const r=document.createRange(); r.setStart(n,i); r.setEnd(n,i+1); const b=r.getBoundingClientRect(); if(b.width>0) cs.push({off:offAt(n,i), y:Math.round((b.top+b.bottom)/2)}); } } const ys=[...new Set(cs.map(c=>c.y))].sort((a,b)=>a-b); return ys.map(y=>cs.filter(c=>c.y===y)); }; const colL=(node)=>{ const el=node.nodeType===1?node:node.parentElement; const pp=el.closest('.pg-colpart'); if(pp) return pp.getBoundingClientRect().left; const ed=document.querySelector('#ed'); return ed.getBoundingClientRect().left+((qb()._pgXs||[0])[0]||0)*(ed.getBoundingClientRect().width/ed.offsetWidth||1); }; const cx=()=>{ const g=getSelection(); const r=document.createRange(); r.setStart(g.focusNode,g.focusOffset); r.collapse(true); const b=r.getBoundingClientRect(); return Math.round(b.left-colL(g.focusNode)); }; const s=E.ed.selection(); const ls=lines(0); const first=ls[0].map(c=>c.off); const lo=Math.min(...first), hi=Math.max(...first)+1; const dx=cx()-window.__ux; return (s&&s.f.off>=lo&&s.f.off<=hi&&Math.abs(dx)<=16)||JSON.stringify({s,lo,hi,dx,from:window.__u0});",
             pre="const qb=()=>document.querySelector('#ed > [data-id=b]'); const pts=()=>[...qb().querySelectorAll('.pg-colpart')]; const offAt=(n,i)=>{ const r=document.createRange(); r.setStart(qb(),0); r.setEnd(n,i); return r.toString().length; }; const lines=(k)=>{ const root=k<0?qb():pts()[k]; const tw=document.createTreeWalker(root,4); const cs=[]; let n; while((n=tw.nextNode())){ if(k<0&&n.parentElement.closest('.pg-colpart')) continue; if(n.parentElement.closest('.pg-gap')) continue; for(let i=0;i<n.data.length;i++){ if(/\\\\s/.test(n.data[i])) continue; const r=document.createRange(); r.setStart(n,i); r.setEnd(n,i+1); const b=r.getBoundingClientRect(); if(b.width>0) cs.push({off:offAt(n,i), y:Math.round((b.top+b.bottom)/2)}); } } const ys=[...new Set(cs.map(c=>c.y))].sort((a,b)=>a-b); return ys.map(y=>cs.filter(c=>c.y===y)); }; const colL=(node)=>{ const el=node.nodeType===1?node:node.parentElement; const pp=el.closest('.pg-colpart'); if(pp) return pp.getBoundingClientRect().left; const ed=document.querySelector('#ed'); return ed.getBoundingClientRect().left+((qb()._pgXs||[0])[0]||0)*(ed.getBoundingClientRect().width/ed.offsetWidth||1); }; const cx=()=>{ const g=getSelection(); const r=document.createRange(); r.setStart(g.focusNode,g.focusOffset); r.collapse(true); const b=r.getBoundingClientRect(); return Math.round(b.left-colL(g.focusNode)); }; const ls=lines(-1); const ln=ls[ls.length-1]; const o=ln[Math.floor(ln.length/2)].off; window.__u0=o; E.ed.focus(); E.ed.select({id:'b',off:o},{id:'b',off:o}); const g=getSelection(); const fe=(g.focusNode.nodeType===1?g.focusNode:g.focusNode.parentElement); fe.scrollIntoView({block:'center'}); window.__ux=cx();", cdp=KEY("ArrowDown", "ArrowDown", 40)),
        step("단 문단 나눔 경계-h 거기서 ↑(실제 키) → 처음 자리(한 글자 안)",
             H + "const qb=()=>document.querySelector('#ed > [data-id=b]'); const pts=()=>[...qb().querySelectorAll('.pg-colpart')]; const offAt=(n,i)=>{ const r=document.createRange(); r.setStart(qb(),0); r.setEnd(n,i); return r.toString().length; }; const lines=(k)=>{ const root=k<0?qb():pts()[k]; const tw=document.createTreeWalker(root,4); const cs=[]; let n; while((n=tw.nextNode())){ if(k<0&&n.parentElement.closest('.pg-colpart')) continue; if(n.parentElement.closest('.pg-gap')) continue; for(let i=0;i<n.data.length;i++){ if(/\\\\s/.test(n.data[i])) continue; const r=document.createRange(); r.setStart(n,i); r.setEnd(n,i+1); const b=r.getBoundingClientRect(); if(b.width>0) cs.push({off:offAt(n,i), y:Math.round((b.top+b.bottom)/2)}); } } const ys=[...new Set(cs.map(c=>c.y))].sort((a,b)=>a-b); return ys.map(y=>cs.filter(c=>c.y===y)); }; const colL=(node)=>{ const el=node.nodeType===1?node:node.parentElement; const pp=el.closest('.pg-colpart'); if(pp) return pp.getBoundingClientRect().left; const ed=document.querySelector('#ed'); return ed.getBoundingClientRect().left+((qb()._pgXs||[0])[0]||0)*(ed.getBoundingClientRect().width/ed.offsetWidth||1); }; const cx=()=>{ const g=getSelection(); const r=document.createRange(); r.setStart(g.focusNode,g.focusOffset); r.collapse(true); const b=r.getBoundingClientRect(); return Math.round(b.left-colL(g.focusNode)); }; const s=E.ed.selection(); return (s&&Math.abs(s.f.off-window.__u0)<=1)||JSON.stringify({s,from:window.__u0});", cdp=KEY("ArrowUp", "ArrowUp", 38)),
        step("단 문단 나눔 경계 준비 2 - 1:2:1 · 긴 문단 b(60배) · 조각 시작 자리들(조각 둘 이상)",
             US + "await setDoc([para('a',2),para('b',60),para('c',2)],{count:3,gap:8,widths:[1,2,1]}); const b=q('#ed > [data-id=b]'); const ps=[...b.querySelectorAll('.pg-colpart')]; window.__offs=ps.map(p=>{ const r=document.createRange(); r.setStart(b,0); r.setEnd(p,0); return r.toString().length; }); return window.__offs.length>=2||J({offs:window.__offs});"),
        step("단 문단 나눔 경계-d 조각과 조각 사이 경계(두 번째 조각 시작)에서 → (실제 키) → 한 글자 앞으로",
             H + "const o=window.__offs[1]; const s=E.ed.selection(); return (s&&s.f.off===o+1)||JSON.stringify({s,o,offs:window.__offs});",
             pre="E.ed.focus();E.ed.select({id:'b',off:window.__offs[1]},{id:'b',off:window.__offs[1]});", cdp=KEY("ArrowRight", "ArrowRight", 39)),
        step("단 문단 나눔 경계-e 그 자리 +1 에서 ← (실제 키) → 경계",
             H + "const o=window.__offs[1]; const s=E.ed.selection(); return (s&&s.f.off===o)||JSON.stringify({s,o});",
             pre="E.ed.focus();E.ed.select({id:'b',off:window.__offs[1]+1},{id:'b',off:window.__offs[1]+1});", cdp=KEY("ArrowLeft", "ArrowLeft", 37)),
        step("단 문단 나눔 경계-f 두 번째 경계 앞(o2-2)에서 Shift+→ ×4(실제 키) → 선택 o2-2 ~ o2+2",
             H + "const o=window.__offs[1]; const s=E.ed.selection(); return (s&&s.a.off===o-2&&s.f.off===o+2)||JSON.stringify({s,o});",
             pre="E.ed.focus();E.ed.select({id:'b',off:window.__offs[1]-2},{id:'b',off:window.__offs[1]-2});", cdp=KEY("ArrowRight", "ArrowRight", 39, 8) * 4),
        step("단 문단 나눔 경계-i 1:2:1 두 번째 조각 끝 줄 가운데에서 ↓(실제 키) → 다음 쪽 첫 단의 조각 첫 줄 · 가로 자리 한 글자 안",
             H + "const qb=()=>document.querySelector('#ed > [data-id=b]'); const pts=()=>[...qb().querySelectorAll('.pg-colpart')]; const offAt=(n,i)=>{ const r=document.createRange(); r.setStart(qb(),0); r.setEnd(n,i); return r.toString().length; }; const lines=(k)=>{ const root=k<0?qb():pts()[k]; const tw=document.createTreeWalker(root,4); const cs=[]; let n; while((n=tw.nextNode())){ if(k<0&&n.parentElement.closest('.pg-colpart')) continue; if(n.parentElement.closest('.pg-gap')) continue; for(let i=0;i<n.data.length;i++){ if(/\\\\s/.test(n.data[i])) continue; const r=document.createRange(); r.setStart(n,i); r.setEnd(n,i+1); const b=r.getBoundingClientRect(); if(b.width>0) cs.push({off:offAt(n,i), y:Math.round((b.top+b.bottom)/2)}); } } const ys=[...new Set(cs.map(c=>c.y))].sort((a,b)=>a-b); return ys.map(y=>cs.filter(c=>c.y===y)); }; const colL=(node)=>{ const el=node.nodeType===1?node:node.parentElement; const pp=el.closest('.pg-colpart'); if(pp) return pp.getBoundingClientRect().left; const ed=document.querySelector('#ed'); return ed.getBoundingClientRect().left+((qb()._pgXs||[0])[0]||0)*(ed.getBoundingClientRect().width/ed.offsetWidth||1); }; const cx=()=>{ const g=getSelection(); const r=document.createRange(); r.setStart(g.focusNode,g.focusOffset); r.collapse(true); const b=r.getBoundingClientRect(); return Math.round(b.left-colL(g.focusNode)); }; const s=E.ed.selection(); const ls=lines(2); const first=ls[0].map(c=>c.off); const lo=Math.min(...first), hi=Math.max(...first)+1; const dx=cx()-window.__ux; return (s&&s.f.off>=lo&&s.f.off<=hi&&Math.abs(dx)<=16)||JSON.stringify({s,lo,hi,dx,from:window.__u0});",
             pre="const qb=()=>document.querySelector('#ed > [data-id=b]'); const pts=()=>[...qb().querySelectorAll('.pg-colpart')]; const offAt=(n,i)=>{ const r=document.createRange(); r.setStart(qb(),0); r.setEnd(n,i); return r.toString().length; }; const lines=(k)=>{ const root=k<0?qb():pts()[k]; const tw=document.createTreeWalker(root,4); const cs=[]; let n; while((n=tw.nextNode())){ if(k<0&&n.parentElement.closest('.pg-colpart')) continue; if(n.parentElement.closest('.pg-gap')) continue; for(let i=0;i<n.data.length;i++){ if(/\\\\s/.test(n.data[i])) continue; const r=document.createRange(); r.setStart(n,i); r.setEnd(n,i+1); const b=r.getBoundingClientRect(); if(b.width>0) cs.push({off:offAt(n,i), y:Math.round((b.top+b.bottom)/2)}); } } const ys=[...new Set(cs.map(c=>c.y))].sort((a,b)=>a-b); return ys.map(y=>cs.filter(c=>c.y===y)); }; const colL=(node)=>{ const el=node.nodeType===1?node:node.parentElement; const pp=el.closest('.pg-colpart'); if(pp) return pp.getBoundingClientRect().left; const ed=document.querySelector('#ed'); return ed.getBoundingClientRect().left+((qb()._pgXs||[0])[0]||0)*(ed.getBoundingClientRect().width/ed.offsetWidth||1); }; const cx=()=>{ const g=getSelection(); const r=document.createRange(); r.setStart(g.focusNode,g.focusOffset); r.collapse(true); const b=r.getBoundingClientRect(); return Math.round(b.left-colL(g.focusNode)); }; const ls=lines(1); const ln=ls[ls.length-1]; const o=ln[Math.floor(ln.length/2)].off; window.__u0=o; E.ed.focus(); E.ed.select({id:'b',off:o},{id:'b',off:o}); const g=getSelection(); const fe=(g.focusNode.nodeType===1?g.focusNode:g.focusNode.parentElement); fe.scrollIntoView({block:'center'}); window.__ux=cx();", cdp=KEY("ArrowDown", "ArrowDown", 40)),
        step("단 문단 나눔 경계-j 거기서 ↑(실제 키) → 처음 자리(한 글자 안 - 갈 줄이 화면 밖이어도)",
             H + "const qb=()=>document.querySelector('#ed > [data-id=b]'); const pts=()=>[...qb().querySelectorAll('.pg-colpart')]; const offAt=(n,i)=>{ const r=document.createRange(); r.setStart(qb(),0); r.setEnd(n,i); return r.toString().length; }; const lines=(k)=>{ const root=k<0?qb():pts()[k]; const tw=document.createTreeWalker(root,4); const cs=[]; let n; while((n=tw.nextNode())){ if(k<0&&n.parentElement.closest('.pg-colpart')) continue; if(n.parentElement.closest('.pg-gap')) continue; for(let i=0;i<n.data.length;i++){ if(/\\\\s/.test(n.data[i])) continue; const r=document.createRange(); r.setStart(n,i); r.setEnd(n,i+1); const b=r.getBoundingClientRect(); if(b.width>0) cs.push({off:offAt(n,i), y:Math.round((b.top+b.bottom)/2)}); } } const ys=[...new Set(cs.map(c=>c.y))].sort((a,b)=>a-b); return ys.map(y=>cs.filter(c=>c.y===y)); }; const colL=(node)=>{ const el=node.nodeType===1?node:node.parentElement; const pp=el.closest('.pg-colpart'); if(pp) return pp.getBoundingClientRect().left; const ed=document.querySelector('#ed'); return ed.getBoundingClientRect().left+((qb()._pgXs||[0])[0]||0)*(ed.getBoundingClientRect().width/ed.offsetWidth||1); }; const cx=()=>{ const g=getSelection(); const r=document.createRange(); r.setStart(g.focusNode,g.focusOffset); r.collapse(true); const b=r.getBoundingClientRect(); return Math.round(b.left-colL(g.focusNode)); }; const s=E.ed.selection(); return (s&&Math.abs(s.f.off-window.__u0)<=1)||JSON.stringify({s,from:window.__u0});", cdp=KEY("ArrowUp", "ArrowUp", 38)),
        step("  단 문단 나눔 경계 끝 - 저장(다음 화면에서 beforeunload 경고가 나지 않게)", H + "await E.save(); await idle(); return true;"),
    ]


def side_steps():
    """페이지 옆 패널(9724444 - 속성 · 요청 · 기록 · 변경, 슬라이드·시트와 같은 구조 · 공용 nexa-side.js)"""
    return [
        step("옆 패널 ① 탭 넷(속성 · AI 요청 · 기록 · 변경) · 처음엔 요청 탭 · 보이는 판은 하나",
             SW + "const tabs=qa('#sideTabs [data-stab]').map(b=>b.dataset.stab),on=qa('#sideTabs [data-stab].on').map(b=>b.dataset.stab),vis=qa('#side .spanel').filter(p=>getComputedStyle(p).display!=='none').map(p=>p.id);"
                  "return tabs.join()==='props,reqs,cmts,hist,chg'&&on.join()==='reqs'&&vis.join()==='sp-reqs' || JSON.stringify({tabs,on,vis});"),
        step("옆 패널 ② 변경 - 내 편집을 저장하면 원장에 '편집' 묶음 · 그 블록(k01)에 파란 점선 · 변경 탭 숫자 · 출처 필터(전체·편집·협업·AI…)",
             SW + "E.ed.focus();E.ed.select({id:'k01',off:0},{id:'k01',off:0});document.execCommand('insertText',false,'고침 ');await w(300);await E.save();await w(900);"
                  "SD.showTab('chg');await SD.loadChanges();await w(500);const g=SD.P.changes[0]||{};const items=(g.items||[]).map(i=>i.sid);const fil=qa('#sp-chg .chg-fil button').map(b=>b.textContent.trim().split(' ')[0]);"
                  "const org=(q('#sp-chg .chg-rec .org')||{}).textContent,c=cnt();"
                  "return items.includes('k01')&&marks().includes('k01')&&!c.h&&+c.t>=1&&/편집/.test(org||'')&&['전체','편집','협업','AI'].every(x=>fil.includes(x)) || JSON.stringify({n:SD.P.changes.length,items,marks:marks(),c,org,fil});"),
        step("옆 패널 ③ [확인함] → 점선 0 · 숫자 숨김 → [최근 3개 표시] → 다시 점선 → [표시 끄기] → 0 → 다시 켜기 → 그대로 → 묶음 [숨기기]/[표시] 가 그 묶음만 바꿈",
             SW + "SD.showTab('chg');await SD.loadChanges();await w(400);const m0=marks().length;q('#sp-chg [data-chg-seen]').click();await w(250);const m1=marks().length,c1=cnt();"
                  "q('#sp-chg [data-chg-recent]').click();await w(250);const m2=marks().length;q('#sp-chg [data-chg-off]').click();await w(250);const m3=marks().length,off=q('#sp-chg [data-chg-off]').textContent;"
                  "q('#sp-chg [data-chg-off]').click();await w(250);const m4=marks().length;q('#sp-chg [data-chg-tg]').click();await w(250);const m5=marks().length;q('#sp-chg [data-chg-tg]').click();await w(250);const m6=marks().length;"
                  "return m0>=1&&m1===0&&c1.h&&m2>=1&&m3===0&&m4===m2&&m5!==m4&&m6===m4 || JSON.stringify({m0,m1,c1,m2,m3,off,m4,m5,m6});"),
        step("옆 패널 ④ 변경 항목을 누르면 그 블록으로(커서가 그 블록 · 화면에 보임)",
             SW + "SD.showTab('chg');await SD.loadChanges();await w(400);q('#scroll').scrollTop=0;const it=q('#sp-chg .chg-it[data-csid]');if(!it)return 'no item';const sid=it.dataset.csid;it.click();await w(600);"
                  "const sel=E.ed.selection(),r=q('#ed [data-id=\"'+sid+'\"]').getBoundingClientRect(),vh=q('#scroll').getBoundingClientRect();return !!sel&&sel.f.id===sid&&r.bottom>vh.top&&r.top<vh.bottom || JSON.stringify({sid,sel:sel&&sel.f.id});"),
        step("옆 패널 ⑤ 다른 창(다른 탭 id)의 저장 → 밖의 변경으로 다시 읽음 · 필터 '협업' 에 그 묶음 · 그 블록(k05)에 점선",
             SW + "const r=await fetch('/api/deck/pgside',{cache:'no-store'}),v=r.headers.get('X-Deck-Version'),d=await r.json();d.blocks.find(b=>b.id==='k05').runs=[{t:'K05Z 다른 창 고침'}];"
                  "const p=await fetch('/api/deck/pgside?base='+v+'&merge=1',{method:'PUT',headers:{'Content-Type':'application/json','X-Nexa-Tab':'zz-other-tab'},body:JSON.stringify(d)});"
                  "const got=!!(await until(async()=>txt('k05')==='K05Z 다른 창 고침',8000));SD.showTab('chg');await SD.loadChanges();await w(400);q('#sp-chg [data-chgf=editor]').click();await w(250);"
                  "const recs=qa('#sp-chg .chg-rec'),its=recs.flatMap(x=>[...x.querySelectorAll('[data-csid]')].map(i=>i.dataset.csid)),orgs=recs.map(x=>(x.querySelector('.org')||{}).textContent);q('#sp-chg [data-chgf=all]').click();await w(200);"
                  "return p.status===200&&got&&recs.length>=1&&its.includes('k05')&&orgs.every(o=>/협업/.test(o||''))&&marks().includes('k05') || JSON.stringify({st:p.status,got,recs:recs.length,its,orgs,marks:marks()});"),
        step("옆 패널 ⑥ 그 묶음의 [직전으로] → 그 변경 전 글로 돌아감(화면·서버) · 실행 취소에 남음",
             SW + "window.confirm=()=>true;SD.showTab('chg');await SD.loadChanges();await w(400);const g=SD.P.changes.find(x=>(x.items||[]).some(i=>i.sid==='k05'));if(!g)return 'no group';"
                  "const b=qa('#sp-chg [data-chg-restore]').find(x=>x.dataset.chgRestore===g.backup);if(!b)return JSON.stringify({restore:false,backup:g.backup,exists:g.backupExists});const u0=S.undo.length;b.click();"
                  "const ok=!!(await until(async()=>txt('k05').startsWith('K05Z 가나다라'),8000));await until(async()=>!S.dirty&&!S.saving,8000);const srv=await (await fetch('/api/deck/pgside',{cache:'no-store'})).json();"
                  "return ok&&srv.blocks.find(x=>x.id==='k05').runs.map(r=>r.t).join('').startsWith('K05Z 가나다라')&&S.undo.length>u0 || JSON.stringify({k05:txt('k05'),u0,u:S.undo.length});"),
        step("옆 패널 ⑦ 기록 - 목록 2줄 이상 · [되돌리기] → 화면·서버 글이 그 시점 · 원장 action restore · 실행 취소에 남음",
             SW + "window.confirm=()=>true;SD.showTab('hist');await until(async()=>qa('#sp-hist .hist').length>=2,6000);const rows=qa('#sp-hist .hist').length,before=txt('k01'),u0=S.undo.length;"
                  "qa('#sp-hist [data-hf]').slice(-1)[0].click();await until(async()=>txt('k01')!==before,8000);await until(async()=>!S.dirty&&!S.saving,8000);const after=txt('k01');"
                  "const r=await (await fetch('/api/changes/pgside?group=1&limit=3',{cache:'no-store'})).json(),srv=await (await fetch('/api/deck/pgside',{cache:'no-store'})).json();const st=srv.blocks.find(b=>b.id==='k01').runs.map(r=>r.t).join('');"
                  "return rows>=2&&after!==before&&st===after&&(r.groups||[]).some(g=>g.action==='restore')&&S.undo.length>u0 || JSON.stringify({rows,before:before.slice(0,10),after:after.slice(0,10),st:st.slice(0,10),acts:(r.groups||[]).map(g=>g.action)});"),
        # 두 창 되돌리기(DR-P23 · fb6a0cb · 묶음 131) - 슬라이드 opsave e3 의 페이지판. 되돌리기 = 병합 저장(PUT merge=1&action=restore) 이라 그 PUT 직전 다른 창 저장이 남아야 한다
        step("옆 패널 ⑦b 두 창 되돌리기 - 다른 창이 고친 k03 묶음 [직전으로] 를 누른 사이(되돌리기 PUT 직전) 또 다른 창이 k06 저장 → k03 = 기록 값 · k06 = 그 창 값(화면·서버) · PUT 은 merge=1&action=restore · 원장 restore",
             SW + RS + "const k3=txt('k03'),k6=txt('k06');window.__pgK6=k6;res.a0=await ext('k03','K03Y 되돌릴 고침');await until(async()=>txt('k03')==='K03Y 되돌릴 고침',8000);await idle();"
                  "const f0=window.fetch;let hit=0;window.fetch=async(u,o={})=>{if(mine(u,o)){urls.push(String(u).replace(/^[^?]*\\?/,''));if(/action=restore/.test(String(u))&&!hit){hit=1;res.ext6=await ext('k06','K06 밖창 고침','zz-third-tab');}}return f0(u,o);};"
                  "try{const b=await btn('k03');if(typeof b==='string')return b;b.click();await until(async()=>hit===1,8000);await idle();"
                  "await until(async()=>{const d=(await srvd()).d;return bt(d,'k03')===k3&&bt(d,'k06')==='K06 밖창 고침';},8000);await until(async()=>txt('k03')===k3&&txt('k06')==='K06 밖창 고침',8000);}finally{window.fetch=f0;}"
                  "const d=(await srvd()).d,lg=await (await fetch('/api/changes/pgside?group=1&limit=3',{cache:'no-store'})).json();"
                  "Object.assign(res,{hit,urls,sk03:bt(d,'k03').slice(0,14),sk06:bt(d,'k06').slice(0,14),lk03:txt('k03').slice(0,14),lk06:txt('k06').slice(0,14),acts:(lg.groups||[]).map(g=>g.action)});"
                  "return hit===1&&bt(d,'k03')===k3&&bt(d,'k06')==='K06 밖창 고침'&&txt('k03')===k3&&txt('k06')==='K06 밖창 고침'&&urls.some(u=>/action=restore/.test(u)&&/merge=1/.test(u)&&!/force=1/.test(u))&&res.acts.includes('restore') || JSON.stringify(res);"),
        step("옆 패널 ⑦c 두 창 되돌리기 - 같은 블록: k04 묶음 [직전으로] PUT 직전 다른 창이 k04 를 또 고침 → k04 = 되돌린(기록) 값(화면·서버)",
             SW + RS + "const k4=txt('k04');res.b0=await ext('k04','K04Y 되돌릴 고침');await until(async()=>txt('k04')==='K04Y 되돌릴 고침',8000);await idle();"
                  "const f0=window.fetch;let hit=0;window.fetch=async(u,o={})=>{if(mine(u,o)){urls.push(String(u).replace(/^[^?]*\\?/,''));if(/action=restore/.test(String(u))&&!hit){hit=1;res.ext4=await ext('k04','K04 밖창 같은 곳','zz-third-tab');}}return f0(u,o);};"
                  "try{const b=await btn('k04');if(typeof b==='string')return b;b.click();await until(async()=>hit===1,8000);await idle();"
                  "await until(async()=>bt((await srvd()).d,'k04')===k4,8000);await until(async()=>txt('k04')===k4,8000);}finally{window.fetch=f0;}"
                  "const d=(await srvd()).d;Object.assign(res,{hit,urls,k4:k4.slice(0,14),sk04:bt(d,'k04').slice(0,14),lk04:txt('k04').slice(0,14)});"
                  "return hit===1&&bt(d,'k04')===k4&&txt('k04')===k4&&urls.some(u=>/action=restore/.test(u)&&/merge=1/.test(u)) || JSON.stringify(res);"),
        step("옆 패널 ⑦d 저장 중 되돌리기 - 다른 창 둘(tab 이 달라 묶음이 둘)이 k08 · k07 을 고침 → k07 묶음 되돌리기 PUT 을 1.5초 붙잡은 사이 k08 묶음도 [직전으로] → 미뤄진 두 번째 저장도 action=restore · 둘 다 기록 값 · 끝에 k06 을 처음 글로",
             SW + RS + "const k7=txt('k07'),k8=txt('k08');res.c8=await ext('k08','K08Y 되돌릴 고침','zz-a');await until(async()=>txt('k08')==='K08Y 되돌릴 고침',8000);await idle();"
                  "res.c7=await ext('k07','K07Y 되돌릴 고침','zz-b');await until(async()=>txt('k07')==='K07Y 되돌릴 고침',8000);await idle();"
                  "const b7=await btn('k07');if(typeof b7==='string')return b7;res.bk7=b7.dataset.chgRestore;const b8=await btn('k08');if(typeof b8==='string')return b8;res.bk8=b8.dataset.chgRestore;if(res.bk7===res.bk8)return JSON.stringify({sameGroup:true,...res});"
                  "const pick=(bk)=>qa('#sp-chg [data-chg-restore]').find(x=>x.dataset.chgRestore===bk&&x.isConnected);"
                  "const f0=window.fetch;let held=0;window.fetch=async(u,o={})=>{if(mine(u,o)){urls.push(String(u).replace(/^[^?]*\\?/,''));if(/action=restore/.test(String(u))&&!held){held=1;res.atHold={saving:!!S.saving,dirty:!!S.dirty};await w(1500);}}return f0(u,o);};"
                  "try{const c7=pick(res.bk7);if(!c7)return JSON.stringify({noBtn:'k07',...res});c7.click();if(!(await until(async()=>held===1,8000)))return JSON.stringify({noHold:true,...res,urls});const c8=pick(res.bk8);res.c8btn=!!c8;if(!c8)return JSON.stringify({noBtn:'k08',...res,urls});c8.click();await w(50);res.saveMeta=S.saveMeta?JSON.stringify(S.saveMeta):null;await w(250);await until(async()=>urls.length>=2,10000);await idle();"
                  "await until(async()=>{const d=(await srvd()).d;return bt(d,'k07')===k7&&bt(d,'k08')===k8;},8000);await until(async()=>txt('k07')===k7&&txt('k08')===k8,8000);}finally{window.fetch=f0;}"
                  "const d=(await srvd()).d;Object.assign(res,{held,urls,sk07:bt(d,'k07').slice(0,14),sk08:bt(d,'k08').slice(0,14),lk07:txt('k07').slice(0,14),lk08:txt('k08').slice(0,14)});"
                  "const ok=held===1&&urls.length>=2&&urls.every(u=>/action=restore/.test(u))&&bt(d,'k07')===k7&&bt(d,'k08')===k8&&txt('k07')===k7&&txt('k08')===k8;"
                  "if(window.__pgK6){await ext('k06',window.__pgK6);await until(async()=>txt('k06')===window.__pgK6,8000);await idle();}return ok || JSON.stringify(res);"),
        step("옆 패널 ⑦e 같은 묶음 [직전으로] 를 저장 중에 두 번 → 그 뒤 글자 하나 친 보통 저장은 action=restore 가 아님(1d98714 - 남은 saveMeta) · 끝에 그 글자를 지움",
             SW + RS + "const k7=txt('k07'),k2=txt('k02');res.c7=await ext('k07','K07X 두 번 되돌릴 고침','zz-c');await until(async()=>txt('k07')==='K07X 두 번 되돌릴 고침',8000);await idle();"
                  "const b=await btn('k07');if(typeof b==='string')return b;const bk=b.dataset.chgRestore;"
                  "const f0=window.fetch;let held=0;window.fetch=async(u,o={})=>{if(mine(u,o)){urls.push(String(u).replace(/^[^?]*\\?/,''));if(/action=restore/.test(String(u))&&!held){held=1;await w(1500);}}return f0(u,o);};"
                  "try{b.click();if(!(await until(async()=>held===1,8000)))return JSON.stringify({noHold:true,urls});const b2=qa('#sp-chg [data-chg-restore]').find(x=>x.dataset.chgRestore===bk&&x.isConnected);res.second=!!b2;if(b2)b2.click();await w(300);await idle();"
                  "await until(async()=>bt((await srvd()).d,'k07')===k7&&txt('k07')===k7,8000);res.restoreUrls=urls.slice();urls.length=0;"
                  "E.ed.focus();E.ed.select({id:'k02',off:0},{id:'k02',off:0});document.execCommand('insertText',false,'z');await until(async()=>urls.length>=1,10000);await idle();res.typeUrls=urls.slice();}finally{window.fetch=f0;}"
                  "res.k07=txt('k07').slice(0,14);res.k02=txt('k02').slice(0,14);"
                  "const ok=res.restoreUrls.length>=1&&res.restoreUrls.every(u=>/action=restore/.test(u))&&res.typeUrls.length>=1&&res.typeUrls.every(u=>!/action=restore/.test(u))&&txt('k07')===k7&&txt('k02')==='z'+k2;"
                  "if(txt('k02').startsWith('z')){document.execCommand('delete');await until(async()=>txt('k02')===k2,5000);await idle();}return ok || JSON.stringify(res);"),
        step("옆 패널 ⑧ 속성 - 문단: 정렬(가운데) · 스타일 바꾸기 / 표 칸 안: 표 · 행 · 열 · 칸 절(5c4f9b2) 다음에 '표 칸의 문단' / 문서: 선택 없음",
             SW + "SD.showTab('props');E.ed.focus();E.ed.select({id:'k02',off:0},{id:'k02',off:0});await w(400);const h1=qa('#sp-props .sec h3').map(x=>x.textContent.trim());"
                  "q('#sp-props [data-pa-align=center]').click();await w(300);const al=S.deck.blocks.find(b=>b.id==='k02').align;const sel=q('#sp-props select[data-pa=style]');const nv=[...sel.options].map(o=>o.value).find(v=>v!=='body');sel.value=nv;sel.dispatchEvent(new Event('change',{bubbles:true}));await w(300);"
                  "const sty=S.deck.blocks.find(b=>b.id==='k02').style;const c=q('#ed .pg-cell');c.focus();const rg=document.createRange();rg.selectNodeContents(c);rg.collapse(true);getSelection().removeAllRanges();getSelection().addRange(rg);document.dispatchEvent(new Event('selectionchange'));await w(500);"
                  "const h2=qa('#sp-props .sec h3').map(x=>x.textContent.trim());return /문단/.test(h1[0]||'')&&al==='center'&&sty===nv&&/^표/.test(h2[0]||'')&&/^행/.test(h2[1]||'')&&/^열/.test(h2[2]||'')&&h2[3]==='칸'&&/표 칸의 문단/.test(h2[4]||'') || JSON.stringify({h1,al,sty,nv,h2});"),
        step("옆 패널 ⑧-2 속성 칸 줄 간격([data-pa=line] · 21d0e8c) - 목록 '기본 · 1 · 1.15 · 1.2 · 1.4 · 1.5 · 1.6 · 1.8 · 2 · 2.5 · 3' · 1.6 고르면 block.line 1.6 · 실행 취소",
             SW + "SD.showTab('props');E.ed.focus();E.ed.select({id:'k02',off:0},{id:'k02',off:0});await w(400);const s=q('#sp-props select[data-pa=line]');if(!s)return 'no [data-pa=line] · h3='+qa('#sp-props .sec h3').map(x=>x.textContent.trim()).join('|');"
                  "const v=[...s.options].map(x=>x.value).join(',');s.value='1.6';s.dispatchEvent(new Event('change',{bubbles:true}));await w(300);const ln=S.deck.blocks.find(b=>b.id==='k02').line;window.NexaPageEditor.undo();await w(300);const back=S.deck.blocks.find(b=>b.id==='k02').line;"
                  "return v===',1,1.15,1.2,1.4,1.5,1.6,1.8,2,2.5,3'&&ln===1.6&&back!==1.6 || JSON.stringify({v,ln,back});"),
        step("옆 패널 ⑨ 속성 - 도형: 너비 · 채움 고치기(문서에 들어감)",
             SW + "SD.showTab('props');const el=q('.pg-obj');const r=el.getBoundingClientRect();el.dispatchEvent(new PointerEvent('pointerdown',{bubbles:true,button:0,clientX:r.left+3,clientY:r.top+3,pointerId:1}));window.dispatchEvent(new PointerEvent('pointerup',{bubbles:true,pointerId:1}));await w(400);"
                  "const h=qa('#sp-props .sec h3').map(x=>x.textContent.trim());const inp=q('#sp-props [data-pn=w]');if(inp){inp.value='70';inp.dispatchEvent(new Event('change',{bubbles:true}));}await w(300);const f=q('#sp-props [data-ns=fill][data-v=\"#fff59d\"]');if(f)f.click();await w(300);"
                  "const o=S.deck.objects[0];return /도형/.test(h[0]||'')&&!!inp&&o.w===70&&o.fill==='#fff59d' || JSON.stringify({h,inp:!!inp,w:o.w,fill:o.fill,obj:S.obj});"),
        step("옆 패널 ⑩ 속성 - 그림 블록: 본문 문단에 커서를 두고(앞 단계가 표 칸에 두었다 - 칸 안이면 글자처럼 조각이 된다 PG-126) 그림을 넣고 누르면 '그림' 절(너비 · 정렬 · 설명)",
             SW + IMG + "E.ed.focus();E.ed.select({id:'k02',off:0},{id:'k02',off:0});await w(300);await put('side.png','image/png',120,60);await until(async()=>imgs().length>=1,6000);await w(500);for(const t0=Date.now();!q('#ed > .pg-image')&&Date.now()-t0<30000;)await w(250);const im=q('#ed > .pg-image');if(!im)return 'no image';const r=im.getBoundingClientRect();"
                  "im.dispatchEvent(new MouseEvent('mousedown',{bubbles:true,button:0,clientX:r.left+5,clientY:r.top+5}));im.dispatchEvent(new MouseEvent('mouseup',{bubbles:true,button:0}));SD.showTab('props');await w(500);"
                  "const h=qa('#sp-props .sec h3').map(x=>x.textContent.trim()),pb=q('#sp-props [data-pb]');return /그림/.test(h[0]||'')&&!!pb || JSON.stringify({h,pick:S.pick,pb:!!pb});"),
        step("옆 패널 ⑩-1 속성(앞 단계가 고른 그림을 문단 클릭으로 풀고) - 표 칸 채우기 [색…](공용 색 창 · a810948): 표준 색 #22a06b → 모형 fill · 칸 배경 · 직접 고른 #123456 · '지금 색' 단추 · 없음 → fill 없음 · 실행 취소 → #123456",
             SW + 'const cm=async(attr,v,custom)=>{const b=q(attr.startsWith(\'ns:\')?\'#sp-props [data-ns-more="\'+attr.slice(3)+\'"]\':\'#sp-props [data-colormore="\'+attr+\'"]\');if(!b)return \'no \'+attr;b.click();await until(()=>q(\'.menu.nx-color\'),2000);const m=q(\'.menu.nx-color\');if(custom){const i=m.querySelector(\'input[type=color]\');i.value=custom;const a=m.querySelector(\'[data-nc-apply]\');a.dispatchEvent(new MouseEvent(\'mousedown\',{bubbles:true,cancelable:true}));a.click();}else{const x=v===null?m.querySelector(\'[data-nc-none]\'):m.querySelector(\'[data-nc="\'+v+\'"]\');if(!x)return \'no swatch \'+v;x.dispatchEvent(new MouseEvent(\'mousedown\',{bubbles:true,cancelable:true}));x.click();}await w(350);return \'\';};const cellAt=(id)=>{const c=q(\'#ed .pg-cell[data-id="\'+id+\'"]\')||q(\'#ed [data-cell="\'+id+\'"]\')||qa(\'#ed .pg-cell\')[id===\'sc2\'?1:0];return c;};const caret=(c)=>{c.focus();const rg=document.createRange();rg.selectNodeContents(c);rg.collapse(true);getSelection().removeAllRanges();getSelection().addRange(rg);document.dispatchEvent(new Event(\'selectionchange\'));};const cellM=(id)=>S.deck.blocks.find(b=>b.id===\'st1\').rows[0].cells.find(c=>c.id===id);' + "const clk=(id)=>{const e=q('#ed [data-id=\"'+id+'\"]');const r=e.getBoundingClientRect();for(const t of ['mousedown','mouseup','click'])e.dispatchEvent(new MouseEvent(t,{bubbles:true,cancelable:true,button:0,detail:1,clientX:r.left+5,clientY:r.top+5}));};SD.showTab('props');clk('k02');await w(300);E.ed.focus();E.ed.select({id:'k02',off:0},{id:'k02',off:0});await w(300);const c=cellAt('sc1');caret(c);await w(500);let e=await cm('pt-fill','#22a06b');const f1=(cellM('sc1')||{}).fill;await w(200);const c1=cellAt('sc1');const td=c1.closest('td')||c1;const bg1=getComputedStyle(td).backgroundColor;caret(cellAt('sc1'));await w(400);e+=await cm('pt-fill',null,'#123456');const f2=(cellM('sc1')||{}).fill;caret(cellAt('sc1'));await w(400);const now=[...qa('#sp-props [data-pt-fill]')].some(b=>b.dataset.ptFill==='#123456'&&/지금/.test(b.textContent));e+=await cm('pt-fill',null);const f3=(cellM('sc1')||{}).fill;E.undo();await w(400);const f4=(cellM('sc1')||{}).fill;return !e&&f1==='#22a06b'&&bg1==='rgb(34, 160, 107)'&&f2==='#123456'&&now&&!f3&&f4==='#123456' || JSON.stringify({e,f1,bg1,f2,now,f3,f4});"),
        step("옆 패널 ⑩-2 속성 - 개체 채움 [색…] 표준 색 #7c3aed → o.fill / 선 색 줄(po-lc - 검정 · 강조 · 회색 + 색…) 테마 색 accent → line.c / 직접 고른 #c00000 → line.c",
             SW + 'const cm=async(attr,v,custom)=>{const b=q(attr.startsWith(\'ns:\')?\'#sp-props [data-ns-more="\'+attr.slice(3)+\'"]\':\'#sp-props [data-colormore="\'+attr+\'"]\');if(!b)return \'no \'+attr;b.click();await until(()=>q(\'.menu.nx-color\'),2000);const m=q(\'.menu.nx-color\');if(custom){const i=m.querySelector(\'input[type=color]\');i.value=custom;const a=m.querySelector(\'[data-nc-apply]\');a.dispatchEvent(new MouseEvent(\'mousedown\',{bubbles:true,cancelable:true}));a.click();}else{const x=v===null?m.querySelector(\'[data-nc-none]\'):m.querySelector(\'[data-nc="\'+v+\'"]\');if(!x)return \'no swatch \'+v;x.dispatchEvent(new MouseEvent(\'mousedown\',{bubbles:true,cancelable:true}));x.click();}await w(350);return \'\';};const cellAt=(id)=>{const c=q(\'#ed .pg-cell[data-id="\'+id+\'"]\')||q(\'#ed [data-cell="\'+id+\'"]\')||qa(\'#ed .pg-cell\')[id===\'sc2\'?1:0];return c;};const caret=(c)=>{c.focus();const rg=document.createRange();rg.selectNodeContents(c);rg.collapse(true);getSelection().removeAllRanges();getSelection().addRange(rg);document.dispatchEvent(new Event(\'selectionchange\'));};const cellM=(id)=>S.deck.blocks.find(b=>b.id===\'st1\').rows[0].cells.find(c=>c.id===id);' + "SD.showTab('props');const el=q('.pg-obj');const r=el.getBoundingClientRect();el.dispatchEvent(new PointerEvent('pointerdown',{bubbles:true,button:0,clientX:r.left+3,clientY:r.top+3,pointerId:1}));window.dispatchEvent(new PointerEvent('pointerup',{bubbles:true,pointerId:1}));await w(500);let e=await cm('ns:fill','#7c3aed');const o=()=>S.deck.objects[0];const f=o().fill;const lc=!!q('#sp-props [data-ns-more=\"lc\"]');let l1=null,l2=null;if(lc){e+=await cm('ns:lc','accent');l1=(o().line||{}).c;e+=await cm('ns:lc',null,'#c00000');l2=(o().line||{}).c;}return !e&&f==='#7c3aed'&&lc&&l1==='accent'&&l2==='#c00000' || JSON.stringify({e,f,lc,l1,l2,line:o().line});"),
        step("옆 패널 ⑩-5 속성 - 도형 회전 · 모서리 · 굵기 · 그림자(e7081d5): 회전 30 → rot · 개체 상자 rotate(30deg)(그림에는 transform 없음 - eccfa72) · -90 → 270 · 0 → 지워짐 · 모서리 5 → rx 5 · 굵기 2.5pt → stroke-width 0.88 · 그림자 있음 → drop-shadow · 없음 → 지워짐 · 줄 이름(굵기·회전·모서리·그림자)",
             SW + 'const el=q(\'.pg-obj\');const r=el.getBoundingClientRect();el.dispatchEvent(new PointerEvent(\'pointerdown\',{bubbles:true,button:0,clientX:r.left+3,clientY:r.top+3,pointerId:1}));window.dispatchEvent(new PointerEvent(\'pointerup\',{bubbles:true,pointerId:1}));await w(400);SD.showTab(\'props\');await w(400);const o=()=>S.deck.objects[0];const id=o().id;const setv=async(k,v)=>{const i=(q(\'#sp-props input[data-ns="\'+k+\'"]\')||q(\'#sp-props [data-pn="\'+k+\'"]\'));if(!i)return \'no \'+k;i.value=String(v);i.dispatchEvent(new Event(\'change\',{bubbles:true}));await w(350);return \'\';};const svg=()=>q(\'#objs .pg-obj[data-id="\'+id+\'"] svg\')||q(\'.pg-obj[data-id="\'+id+\'"] svg\');let e=\'\';const box=()=>q(\'#objs .pg-obj[data-id="\'+id+\'"]\')||q(\'.pg-obj[data-id="\'+id+\'"]\');e+=await setv(\'rot\',30);const r1=o().rot,t1=box()&&box().style.transform,s1=svg()&&svg().style.transform;e+=await setv(\'rot\',-90);const r2=o().rot;e+=await setv(\'rot\',0);const r3=o().rot,t3=box()&&box().style.transform;e+=await setv(\'radius\',5);const rd=o().radius,rx=svg()&&svg().querySelector(\'rect\')?svg().querySelector(\'rect\').getAttribute(\'rx\'):null;e+=await setv(\'lw\',2.5);const lw=(o().line||{}).w,sw=svg()&&(svg().querySelector(\'rect,ellipse,path\')||{getAttribute:()=>null}).getAttribute(\'stroke-width\');const sb=q(\'#sp-props [data-ns=shadow][data-v="1"]\');if(sb)sb.click();await w(350);const sh=o().shadow,f=svg()&&svg().style.filter;const sb0=q(\'#sp-props [data-ns=shadow][data-v=""]\');if(sb0)sb0.click();await w(350);const sh0=o().shadow;const rows=[...q(\'#sp-props\').querySelectorAll(\'label\')].map(x=>x.textContent.trim());return !e&&r1===30&&/rotate\\(30deg\\)/.test(t1||\'\')&&!s1&&r2===270&&r3===undefined&&!t3&&rd===5&&rx===\'5\'&&lw===2.5&&sw===\'0.88\'&&sh===true&&/drop-shadow/.test(f||\'\')&&sh0===undefined&&[\'굵기(pt)\',\'회전(°)\',\'모서리(mm)\',\'그림자\'].every(x=>rows.includes(x)) || JSON.stringify({e,r1,t1,s1,r2,r3,t3,rd,rx,lw,sw,sh,f,sh0,rows});'),
        step("옆 패널 ⑩-6 돌린 개체 크기 조절(eccfa72) - 90° 로 돌린 도형의 e 손잡이(화면 아래쪽)를 아래로 40px 끌면 w 가 40px 만큼 늘고 반대쪽 w 손잡이는 화면에서 제자리(2px 안)",
             SW + 'const el=q(\'.pg-obj\');const id=el.dataset.id;const o=()=>S.deck.objects.find(x=>x.id===id);const r=el.getBoundingClientRect();el.dispatchEvent(new PointerEvent(\'pointerdown\',{bubbles:true,button:0,clientX:r.left+3,clientY:r.top+3,pointerId:1}));window.dispatchEvent(new PointerEvent(\'pointerup\',{bubbles:true,pointerId:1}));await w(300);SD.showTab(\'props\');await w(300);const i=q(\'#sp-props input[data-ns="rot"]\');i.value=\'90\';i.dispatchEvent(new Event(\'change\',{bubbles:true}));await w(400);const b=q(\'.pg-obj[data-id="\'+id+\'"]\');const sv=b.querySelector(\'svg\')||b;const r2=sv.getBoundingClientRect();sv.dispatchEvent(new PointerEvent(\'pointerdown\',{bubbles:true,button:0,clientX:r2.left+r2.width/2,clientY:r2.top+r2.height/2,pointerId:1}));window.dispatchEvent(new PointerEvent(\'pointerup\',{bubbles:true,pointerId:1}));await w(300);const C=(h)=>{const x=h.getBoundingClientRect();return [(x.left+x.right)/2,(x.top+x.bottom)/2];};const H=(k)=>[...document.querySelectorAll(\'.nx-h\')].find(h=>h.dataset.nxh===k&&h.offsetParent);const he=H(\'e\'),hw=H(\'w\');if(!he||!hw)return \'no handles\';const pe=C(he),pw=C(hw),w0=o().w,mm=document.querySelector(\'#sheets .pg-sheet\').getBoundingClientRect().width/210;he.dispatchEvent(new PointerEvent(\'pointerdown\',{bubbles:true,button:0,clientX:pe[0],clientY:pe[1],pointerId:2}));for(const k of [1,2,3])window.dispatchEvent(new PointerEvent(\'pointermove\',{bubbles:true,clientX:pe[0],clientY:pe[1]+k*13.33,pointerId:2}));window.dispatchEvent(new PointerEvent(\'pointerup\',{bubbles:true,clientX:pe[0],clientY:pe[1]+40,pointerId:2}));await w(400);const hw2=H(\'w\'),pw2=hw2?C(hw2):[0,0];const dw=o().w-w0,dd=Math.hypot(pw2[0]-pw[0],pw2[1]-pw[1]);window.__w6=[w0,o().w];return Math.abs(dw-40/mm)<=0.6&&dd<=2 || JSON.stringify({w0,w1:o().w,dw,want:40/mm,dd,pe,pw,pw2});'),
        step("옆 패널 ⑩-7 실제 키 Ctrl+Z(초점이 글 밖 - 개체를 고른 채) → 크기 조절 전 w",
             SW + "const id=document.querySelector('.pg-obj').dataset.id;const o=S.deck.objects.find(x=>x.id===id);return (window.__w6&&Math.abs(o.w-window.__w6[0])<0.05)||JSON.stringify({w:o.w,was:window.__w6});", cdp=KEY("z", "KeyZ", 90, 2)),
        step("옆 패널 ⑩-8 Shift+손잡이 끌기(fcfe969) - 90° 도형 se 를 Shift 로 오른쪽 39px 끌면 비율 그대로 크기가 바뀌고 고르기는 그대로(전에는 Shift 가 고르기로 빠져 크기가 안 바뀜)",
             SW + "const b=q('.pg-obj:not(.image)');const id=b.dataset.id;const o=()=>S.deck.objects.find(x=>x.id===id);const sv=b.querySelector('svg')||b;const r=sv.getBoundingClientRect();sv.dispatchEvent(new PointerEvent('pointerdown',{bubbles:true,button:0,clientX:r.left+r.width/2,clientY:r.top+r.height/2,pointerId:1}));window.dispatchEvent(new PointerEvent('pointerup',{bubbles:true,pointerId:1}));await w(300);const h=[...document.querySelectorAll('.nx-h')].find(x=>x.dataset.nxh==='se'&&x.offsetParent);if(!h)return 'no se';const hr=h.getBoundingClientRect(),x=(hr.left+hr.right)/2,y=(hr.top+hr.bottom)/2;const r0=o().w/o().h,sel0=S.obj;h.dispatchEvent(new PointerEvent('pointerdown',{bubbles:true,cancelable:true,button:0,clientX:x,clientY:y,pointerId:2,shiftKey:true}));for(const k of [1,2,3])window.dispatchEvent(new PointerEvent('pointermove',{bubbles:true,clientX:x+k*13,clientY:y,pointerId:2,shiftKey:true}));window.dispatchEvent(new PointerEvent('pointerup',{bubbles:true,clientX:x+39,clientY:y,pointerId:2,shiftKey:true}));await w(400);const r1=o().w/o().h;return (Math.abs(r1-r0)<0.02&&S.obj===sel0&&S.obj===id)||JSON.stringify({r0,r1,sel0,sel:S.obj,id});"),
        step("옆 패널 ⑩-9 채움 투명도(ee68a60) - 회색 → 채움 투명도 50 = #eeeeee80(모형 · 화면 rect fill) · 150 → 100(#eeeeee00) · 20 → 흰색 단추로 바꿔도 cc 유지 · 0 이면 6자리 · 없음이면 칸 없음",
             SW + 'const b=q(\'.pg-obj:not(.image)\');const id=b.dataset.id;const o=()=>S.deck.objects.find(x=>x.id===id);const sv=b.querySelector(\'svg\')||b;const r=sv.getBoundingClientRect();sv.dispatchEvent(new PointerEvent(\'pointerdown\',{bubbles:true,button:0,clientX:r.left+r.width/2,clientY:r.top+r.height/2,pointerId:1}));window.dispatchEvent(new PointerEvent(\'pointerup\',{bubbles:true,pointerId:1}));await w(300);SD.showTab(\'props\');await w(300);const orig=o().fill;const fb=(v)=>q(\'#sp-props [data-ns=fill][data-v="\'+v+\'"]\');const fa=()=>q(\'#sp-props input[data-ns="falpha"]\');const rf=()=>{const e=q(\'.pg-obj[data-id="\'+id+\'"] svg rect, .pg-obj[data-id="\'+id+\'"] svg path\');return e&&e.getAttribute(\'fill\');};const setA=async(v)=>{const i=fa();if(!i)return \'no falpha\';i.value=String(v);i.dispatchEvent(new Event(\'change\',{bubbles:true}));await w(350);return o().fill===undefined?null:o().fill;};fb(\'#eeeeee\').click();await w(350);const d={};d.f50=await setA(50);d.r50=rf();d.f100=await setA(150);d.f20=await setA(20);fb(\'#ffffff\').click();await w(350);d.fw=o().fill;d.f0=await setA(0);fb(\'\').click();await w(350);d.none=o().fill===undefined&&!fa();const host=fb(\'\');const hb=document.createElement(\'button\');hb.hidden=true;hb.dataset.poFill=orig||\'\';host.parentNode.appendChild(hb);hb.click();await w(350);d.back=o().fill===orig;return (d.f50===\'#eeeeee80\'&&d.r50===\'#eeeeee80\'&&d.f100===\'#eeeeee00\'&&d.f20===\'#eeeeeecc\'&&d.fw===\'#ffffffcc\'&&d.f0===\'#ffffff\'&&d.none&&d.back)||JSON.stringify({orig,...d});'),
        step('옆 패널 ⑩-10 회전 손잡이(76846e2) - 고른 도형에 .pg-rot 이 보이고 끌면 가운데에서 본 방향으로 돎: 끄는 동안 상자 rotate(47deg) · 모형은 그대로 → 놓으면 rot 47 · 속성 회전 칸 47 · 자리·크기 그대로 · 고르기 그대로 → Shift 로 100° 쪽 = 105(15° 단위)',
             SW + 'let b=q(\'.pg-obj:not(.image)\');const id=b.dataset.id;const o=()=>S.deck.objects.find(x=>x.id===id);const rot=()=>o().rot===undefined?0:o().rot;const cen=(e)=>{const r=e.getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2];};const at=(a,r)=>{const c=cen(b);return [c[0]+r*Math.sin(a*Math.PI/180),c[1]-r*Math.cos(a*Math.PI/180)];};const pdn=(sh)=>{const h=b.querySelector(\'.pg-rot\');const [x,y]=cen(h);h.dispatchEvent(new PointerEvent(\'pointerdown\',{bubbles:true,cancelable:true,button:0,clientX:x,clientY:y,pointerId:3,shiftKey:!!sh}));};const pmv=(a,sh)=>{const [x,y]=at(a,120);window.dispatchEvent(new PointerEvent(\'pointermove\',{bubbles:true,clientX:x,clientY:y,pointerId:3,shiftKey:!!sh}));};const pup=(a,sh)=>{const [x,y]=at(a,120);window.dispatchEvent(new PointerEvent(\'pointerup\',{bubbles:true,clientX:x,clientY:y,pointerId:3,shiftKey:!!sh}));};const sv=b.querySelector(\'svg\')||b;const r0b=sv.getBoundingClientRect();sv.dispatchEvent(new PointerEvent(\'pointerdown\',{bubbles:true,button:0,clientX:r0b.left+r0b.width/2,clientY:r0b.top+r0b.height/2,pointerId:1}));window.dispatchEvent(new PointerEvent(\'pointerup\',{bubbles:true,pointerId:1}));await w(300);SD.showTab(\'props\');await w(300);window.__r10=rot();const box0=JSON.stringify([o().x,o().y,o().w,o().h]);const vis=getComputedStyle(b.querySelector(\'.pg-rot\')).display;pdn();pmv(20);pmv(47);await w(80);const mid={tf:b.style.transform,saved:rot()};pup(47);await w(400);const d={vis,mid,r47:rot(),prop:(q(\'#sp-props input[data-ns="rot"]\')||{}).value,same:JSON.stringify([o().x,o().y,o().w,o().h])===box0,sel:S.obj===id};b=q(\'.pg-obj[data-id="\'+id+\'"]\');pdn(true);pmv(80,true);pmv(100,true);pup(100,true);await w(400);d.r105=rot();return (d.vis===\'block\'&&d.mid.tf===\'rotate(47deg)\'&&d.mid.saved===window.__r10&&d.r47===47&&d.prop===\'47\'&&d.same&&d.sel&&d.r105===105)||JSON.stringify({r0:window.__r10,...d});'),
        step('옆 패널 ⑩-11 실제 키 Ctrl+Z → 47(회전 한 번이 되돌리기 한 번)',
             SW + "let b=q('.pg-obj:not(.image)');const id=b.dataset.id;const o=()=>S.deck.objects.find(x=>x.id===id);const rot=()=>o().rot===undefined?0:o().rot;const cen=(e)=>{const r=e.getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2];};const at=(a,r)=>{const c=cen(b);return [c[0]+r*Math.sin(a*Math.PI/180),c[1]-r*Math.cos(a*Math.PI/180)];};const pdn=(sh)=>{const h=b.querySelector('.pg-rot');const [x,y]=cen(h);h.dispatchEvent(new PointerEvent('pointerdown',{bubbles:true,cancelable:true,button:0,clientX:x,clientY:y,pointerId:3,shiftKey:!!sh}));};const pmv=(a,sh)=>{const [x,y]=at(a,120);window.dispatchEvent(new PointerEvent('pointermove',{bubbles:true,clientX:x,clientY:y,pointerId:3,shiftKey:!!sh}));};const pup=(a,sh)=>{const [x,y]=at(a,120);window.dispatchEvent(new PointerEvent('pointerup',{bubbles:true,clientX:x,clientY:y,pointerId:3,shiftKey:!!sh}));};return rot()===47||JSON.stringify({rot:rot()});", cdp=KEY("z", "KeyZ", 90, 2)),
        step('옆 패널 ⑩-12 실제 키 Ctrl+Z → 처음 각도',
             SW + "let b=q('.pg-obj:not(.image)');const id=b.dataset.id;const o=()=>S.deck.objects.find(x=>x.id===id);const rot=()=>o().rot===undefined?0:o().rot;const cen=(e)=>{const r=e.getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2];};const at=(a,r)=>{const c=cen(b);return [c[0]+r*Math.sin(a*Math.PI/180),c[1]-r*Math.cos(a*Math.PI/180)];};const pdn=(sh)=>{const h=b.querySelector('.pg-rot');const [x,y]=cen(h);h.dispatchEvent(new PointerEvent('pointerdown',{bubbles:true,cancelable:true,button:0,clientX:x,clientY:y,pointerId:3,shiftKey:!!sh}));};const pmv=(a,sh)=>{const [x,y]=at(a,120);window.dispatchEvent(new PointerEvent('pointermove',{bubbles:true,clientX:x,clientY:y,pointerId:3,shiftKey:!!sh}));};const pup=(a,sh)=>{const [x,y]=at(a,120);window.dispatchEvent(new PointerEvent('pointerup',{bubbles:true,clientX:x,clientY:y,pointerId:3,shiftKey:!!sh}));};return rot()===window.__r10||JSON.stringify({rot:rot(),r0:window.__r10});", cdp=KEY("z", "KeyZ", 90, 2)),
        step('옆 패널 ⑩-13 회전 손잡이를 누른 채 200° 쪽으로(놓기 전 - 상자만 돌고 모형은 그대로)',
             SW + "let b=q('.pg-obj:not(.image)');const id=b.dataset.id;const o=()=>S.deck.objects.find(x=>x.id===id);const rot=()=>o().rot===undefined?0:o().rot;const cen=(e)=>{const r=e.getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2];};const at=(a,r)=>{const c=cen(b);return [c[0]+r*Math.sin(a*Math.PI/180),c[1]-r*Math.cos(a*Math.PI/180)];};const pdn=(sh)=>{const h=b.querySelector('.pg-rot');const [x,y]=cen(h);h.dispatchEvent(new PointerEvent('pointerdown',{bubbles:true,cancelable:true,button:0,clientX:x,clientY:y,pointerId:3,shiftKey:!!sh}));};const pmv=(a,sh)=>{const [x,y]=at(a,120);window.dispatchEvent(new PointerEvent('pointermove',{bubbles:true,clientX:x,clientY:y,pointerId:3,shiftKey:!!sh}));};const pup=(a,sh)=>{const [x,y]=at(a,120);window.dispatchEvent(new PointerEvent('pointerup',{bubbles:true,clientX:x,clientY:y,pointerId:3,shiftKey:!!sh}));};window.__u10=S.undo.length;pdn();pmv(150);pmv(200);await w(80);return (b.classList.contains('turning')&&b.style.transform==='rotate(200deg)'&&rot()===window.__r10)||JSON.stringify({tf:b.style.transform,turning:b.classList.contains('turning'),rot:rot()});"),
        step('옆 패널 ⑩-14 실제 키 Esc → 그만(상자 원래 각도 · 놓아도 rot · 되돌리기 그대로 · 고르기 유지 0c96bd3)',
             SW + 'let b=q(\'.pg-obj:not(.image)\');const id=b.dataset.id;const o=()=>S.deck.objects.find(x=>x.id===id);const rot=()=>o().rot===undefined?0:o().rot;const cen=(e)=>{const r=e.getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2];};const at=(a,r)=>{const c=cen(b);return [c[0]+r*Math.sin(a*Math.PI/180),c[1]-r*Math.cos(a*Math.PI/180)];};const pdn=(sh)=>{const h=b.querySelector(\'.pg-rot\');const [x,y]=cen(h);h.dispatchEvent(new PointerEvent(\'pointerdown\',{bubbles:true,cancelable:true,button:0,clientX:x,clientY:y,pointerId:3,shiftKey:!!sh}));};const pmv=(a,sh)=>{const [x,y]=at(a,120);window.dispatchEvent(new PointerEvent(\'pointermove\',{bubbles:true,clientX:x,clientY:y,pointerId:3,shiftKey:!!sh}));};const pup=(a,sh)=>{const [x,y]=at(a,120);window.dispatchEvent(new PointerEvent(\'pointerup\',{bubbles:true,clientX:x,clientY:y,pointerId:3,shiftKey:!!sh}));};const t1=b.style.transform,tn=b.classList.contains(\'turning\');pup(200);await w(400);const r0=window.__r10,want=r0?\'rotate(\'+r0+\'deg)\':\'\';return (t1===want&&!tn&&rot()===r0&&S.obj===id&&S.undo.length===window.__u10&&q(\'.pg-obj[data-id="\'+id+\'"]\').style.transform===want)||JSON.stringify({t1,tn,rot:rot(),r0,sel:S.obj,undo:S.undo.length,u0:window.__u10});', cdp=KEY("Escape", "Escape", 27)),
        step("옆 패널 ⑩-15 투명도 뒷정리(0f7f137) - 채움 #eeeeee80 이면 속성 탭 '회색'이 켜짐(지금 색 단추 없음) · 색 창 직접 고르기 처음 값 #eeeeee / 6자리 #336699 → 지금 색 · 처음 값 #336699 / #00000080 → 표준 색 #000000 견본이 고른 표시 · 처음 값 #000000",
             SW + 'let b=q(\'.pg-obj:not(.image)\');const id=b.dataset.id;const o=()=>S.deck.objects.find(x=>x.id===id);const rot=()=>o().rot===undefined?0:o().rot;const cen=(e)=>{const r=e.getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2];};const at=(a,r)=>{const c=cen(b);return [c[0]+r*Math.sin(a*Math.PI/180),c[1]-r*Math.cos(a*Math.PI/180)];};const pdn=(sh)=>{const h=b.querySelector(\'.pg-rot\');const [x,y]=cen(h);h.dispatchEvent(new PointerEvent(\'pointerdown\',{bubbles:true,cancelable:true,button:0,clientX:x,clientY:y,pointerId:3,shiftKey:!!sh}));};const pmv=(a,sh)=>{const [x,y]=at(a,120);window.dispatchEvent(new PointerEvent(\'pointermove\',{bubbles:true,clientX:x,clientY:y,pointerId:3,shiftKey:!!sh}));};const pup=(a,sh)=>{const [x,y]=at(a,120);window.dispatchEvent(new PointerEvent(\'pointerup\',{bubbles:true,clientX:x,clientY:y,pointerId:3,shiftKey:!!sh}));};const sv=b.querySelector(\'svg\')||b;const r0b=sv.getBoundingClientRect();sv.dispatchEvent(new PointerEvent(\'pointerdown\',{bubbles:true,button:0,clientX:r0b.left+r0b.width/2,clientY:r0b.top+r0b.height/2,pointerId:1}));window.dispatchEvent(new PointerEvent(\'pointerup\',{bubbles:true,pointerId:1}));await w(300);SD.showTab(\'props\');await w(300);const orig=o().fill;const put=async(v)=>{const host=q(\'#sp-props [data-ns=fill][data-v=""]\');const hb=document.createElement(\'button\');hb.hidden=true;hb.dataset.ns=\'fill\';hb.dataset.v=v;host.parentNode.appendChild(hb);hb.click();await w(350);};const look=async()=>{const on=qa(\'#sp-props [data-ns=fill].on\').map(x=>x.textContent);q(\'#sp-props [data-ns-more="fill"]\').click();await until(()=>q(\'.menu.nx-color\'),2000);await w(100);const inp=q(\'.menu.nx-color input[type=color]\');const sw=qa(\'.menu.nx-color [data-nc].on\').map(x=>x.dataset.nc);const v={on,inp:inp&&inp.value,sw};if(window.NexaColor&&NexaColor.dismiss)NexaColor.dismiss();else document.body.dispatchEvent(new MouseEvent(\'mousedown\',{bubbles:true}));await until(()=>!q(\'.menu.nx-color\'),2000);await w(150);return v;};await put(\'#eeeeee\');const i=q(\'#sp-props input[data-ns="falpha"]\');i.value=\'50\';i.dispatchEvent(new Event(\'change\',{bubbles:true}));await w(350);const d={f:o().fill,a:await look()};await put(\'#336699\');d.b=await look();await put(\'#00000080\');d.c=await look();await put(\'\');await put(orig||\'\');d.back=o().fill===orig;return (d.f===\'#eeeeee80\'&&JSON.stringify(d.a.on)===\'["회색"]\'&&d.a.inp===\'#eeeeee\'&&JSON.stringify(d.b.on)===\'["지금 색"]\'&&d.b.inp===\'#336699\'&&d.c.inp===\'#000000\'&&JSON.stringify(d.c.sw)===\'["#000000"]\'&&d.back&&!q(\'.menu.nx-color\'))||JSON.stringify(d);'),
        step("옆 패널 ⑩-16 선 투명도(c49ede6) - 기본 검정에 50 → line.c #33333380 · 화면 stroke 같음 · '검정' 켜짐 → 회색 단추 → #99999980('회색' 켜짐 · 투명도 유지) → 0 → #999999 · 150 → 100(#99999900) · 원래 색으로",
             SW + 'let b=q(\'.pg-obj:not(.image)\');const id=b.dataset.id;const o=()=>S.deck.objects.find(x=>x.id===id);const B=()=>q(\'.pg-obj[data-id="\'+id+\'"]\');const cen=(e)=>{const r=e.getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2];};const pick=async()=>{const sv=B().querySelector(\'svg\')||B();const [x,y]=cen(sv);sv.dispatchEvent(new PointerEvent(\'pointerdown\',{bubbles:true,button:0,clientX:x,clientY:y,pointerId:1}));window.dispatchEvent(new PointerEvent(\'pointerup\',{bubbles:true,pointerId:1}));await w(300);};await pick();SD.showTab(\'props\');await w(300);const orig=(o().line||{}).c;const lb=(v)=>q(\'#sp-props [data-ns=lc][data-v="\'+v+\'"]\');const la=()=>q(\'#sp-props input[data-ns="lalpha"]\');const setA=async(v)=>{const i=la();if(!i)return \'no lalpha\';i.value=String(v);i.dispatchEvent(new Event(\'change\',{bubbles:true}));await w(350);return (o().line||{}).c===undefined?null:o().line.c;};const stroke=()=>{const e=B().querySelector(\'svg rect, svg path, svg ellipse\');return e&&e.getAttribute(\'stroke\');};const on=()=>qa(\'#sp-props [data-ns=lc].on\').map(x=>x.textContent);lb(\'\').click();await w(350);const d={};d.a50=await setA(50);d.s50=stroke();d.on50=on();lb(\'#999999\').click();await w(350);d.g=(o().line||{}).c;d.gon=on();d.z=await setA(0);d.over=await setA(150);await setA(0);const host=lb(\'\');const hb=document.createElement(\'button\');hb.hidden=true;hb.dataset.poLc=orig||\'\';host.parentNode.appendChild(hb);hb.click();await w(350);d.back=(o().line||{}).c===orig;return (d.a50===\'#33333380\'&&d.s50===\'#33333380\'&&JSON.stringify(d.on50)===\'["검정"]\'&&d.g===\'#99999980\'&&JSON.stringify(d.gon)===\'["회색"]\'&&d.z===\'#999999\'&&d.over===\'#99999900\'&&d.back)||JSON.stringify({orig,...d});'),
        step('옆 패널 ⑩-17 글 뒤 개체 손잡이(c49ede6 · db474c1) - 글 뒤로 보내고 Alt+누름으로 고름 → 본문(#ed)이 받은 se 자리 누름을 손잡이로 넘겨 크기가 바뀌고 고르기 그대로 → 회전 손잡이 자리 누름으로 +40° → 쪽 설정 창을 띄우고 창 배경(.dlg-back)의 se 자리를 누르면 넘겨받지 않음(개체 그대로 · 창 닫힘) → 되돌리기로 처음대로',
             SW + 'let b=q(\'.pg-obj:not(.image)\');const id=b.dataset.id;const o=()=>S.deck.objects.find(x=>x.id===id);const B=()=>q(\'.pg-obj[data-id="\'+id+\'"]\');const cen=(e)=>{const r=e.getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2];};const pick=async()=>{const sv=B().querySelector(\'svg\')||B();const [x,y]=cen(sv);sv.dispatchEvent(new PointerEvent(\'pointerdown\',{bubbles:true,button:0,clientX:x,clientY:y,pointerId:1}));window.dispatchEvent(new PointerEvent(\'pointerup\',{bubbles:true,pointerId:1}));await w(300);};await pick();SD.showTab(\'props\');await w(300);const u0=S.undo.length;const r0=o().rot;q(\'#sp-props [data-po-z="behind"]\').click();await w(400);const ed=q(\'#ed\');const [cx,cy]=cen(B());ed.dispatchEvent(new MouseEvent(\'mousedown\',{bubbles:true,cancelable:true,altKey:true,clientX:cx,clientY:cy,button:0}));ed.dispatchEvent(new MouseEvent(\'mouseup\',{bubbles:true,altKey:true,clientX:cx,clientY:cy}));await w(350);const d={behind:!!B().closest(\'#objsBack\'),sel:S.obj===id};const w0=o().w;const hs=()=>B().querySelector(\'.nx-h[data-nxh="se"]\');let [x,y]=cen(hs());ed.dispatchEvent(new PointerEvent(\'pointerdown\',{bubbles:true,cancelable:true,button:0,buttons:1,clientX:x,clientY:y,pointerId:5}));for(const k of [1,2,3])window.dispatchEvent(new PointerEvent(\'pointermove\',{bubbles:true,clientX:x+k*10,clientY:y+k*5,pointerId:5,buttons:1}));window.dispatchEvent(new PointerEvent(\'pointerup\',{bubbles:true,clientX:x+30,clientY:y+15,pointerId:5}));await w(400);d.wUp=o().w>w0+1;d.sel2=S.obj===id;const [rx,ry]=cen(B().querySelector(\'.pg-rot\'));const [c2x,c2y]=cen(B());ed.dispatchEvent(new PointerEvent(\'pointerdown\',{bubbles:true,cancelable:true,button:0,clientX:rx,clientY:ry,pointerId:6}));const tx=c2x+120*Math.sin(((r0||0)+40)*Math.PI/180),ty=c2y-120*Math.cos(((r0||0)+40)*Math.PI/180);window.dispatchEvent(new PointerEvent(\'pointermove\',{bubbles:true,clientX:tx,clientY:ty,pointerId:6}));window.dispatchEvent(new PointerEvent(\'pointerup\',{bubbles:true,clientX:tx,clientY:ty,pointerId:6}));await w(400);d.rot=o().rot;d.want=((r0||0)+40)%360;const ps=q(\'[data-pd-setup]\');if(ps)ps.click();await w(500);const back=q(\'.dlg-back\');d.dlg=!!back;const w1=o().w,rt1=o().rot,u1=S.undo.length;[x,y]=cen(hs());if(back){back.dispatchEvent(new PointerEvent(\'pointerdown\',{bubbles:true,cancelable:true,button:0,clientX:x,clientY:y,pointerId:7}));back.dispatchEvent(new MouseEvent(\'mousedown\',{bubbles:true,cancelable:true,button:0,clientX:x,clientY:y}));window.dispatchEvent(new PointerEvent(\'pointermove\',{bubbles:true,clientX:x+30,clientY:y+15,pointerId:7}));window.dispatchEvent(new PointerEvent(\'pointerup\',{bubbles:true,clientX:x+30,clientY:y+15,pointerId:7}));back.dispatchEvent(new MouseEvent(\'mouseup\',{bubbles:true}));}await w(400);d.closed=!q(\'.dlg-back\');d.same=o().w===w1&&o().rot===rt1&&S.undo.length===u1;while(S.undo.length>u0)E.undo();await w(400);d.restored=o().z===undefined&&o().rot===r0&&!B().closest(\'#objsBack\');return (d.behind&&d.sel&&d.wUp&&d.sel2&&d.rot===d.want&&d.dlg&&d.closed&&d.same&&d.restored)||JSON.stringify(d);'),
        step("옆 패널 ⑩-3 속성 - 문단 바탕 [색…] 표준 #ffd400 → block.fill · 화면 배경 / 창이 떠 있는 동안 속성 탭이 다시 그려져도(다른 문단으로) 고르면 아무 일 없음 · 오류 없음",
             SW + 'const cm=async(attr,v,custom)=>{const b=q(attr.startsWith(\'ns:\')?\'#sp-props [data-ns-more="\'+attr.slice(3)+\'"]\':\'#sp-props [data-colormore="\'+attr+\'"]\');if(!b)return \'no \'+attr;b.click();await until(()=>q(\'.menu.nx-color\'),2000);const m=q(\'.menu.nx-color\');if(custom){const i=m.querySelector(\'input[type=color]\');i.value=custom;const a=m.querySelector(\'[data-nc-apply]\');a.dispatchEvent(new MouseEvent(\'mousedown\',{bubbles:true,cancelable:true}));a.click();}else{const x=v===null?m.querySelector(\'[data-nc-none]\'):m.querySelector(\'[data-nc="\'+v+\'"]\');if(!x)return \'no swatch \'+v;x.dispatchEvent(new MouseEvent(\'mousedown\',{bubbles:true,cancelable:true}));x.click();}await w(350);return \'\';};const cellAt=(id)=>{const c=q(\'#ed .pg-cell[data-id="\'+id+\'"]\')||q(\'#ed [data-cell="\'+id+\'"]\')||qa(\'#ed .pg-cell\')[id===\'sc2\'?1:0];return c;};const caret=(c)=>{c.focus();const rg=document.createRange();rg.selectNodeContents(c);rg.collapse(true);getSelection().removeAllRanges();getSelection().addRange(rg);document.dispatchEvent(new Event(\'selectionchange\'));};const cellM=(id)=>S.deck.blocks.find(b=>b.id===\'st1\').rows[0].cells.find(c=>c.id===id);' + "const clk=(id)=>{const e=q('#ed [data-id=\"'+id+'\"]');const r=e.getBoundingClientRect();for(const t of ['mousedown','mouseup','click'])e.dispatchEvent(new MouseEvent(t,{bubbles:true,cancelable:true,button:0,detail:1,clientX:r.left+5,clientY:r.top+5}));};SD.showTab('props');clk('k03');await w(300);E.ed.focus();E.ed.select({id:'k03',off:0},{id:'k03',off:0});await w(400);let e=await cm('pa-fill','#ffd400');const f=S.deck.blocks.find(b=>b.id==='k03').fill;const bg=getComputedStyle(q('#ed [data-id=\"k03\"]')).backgroundColor;E.ed.focus();E.ed.select({id:'k04',off:0},{id:'k04',off:0});document.dispatchEvent(new Event('selectionchange'));await until(()=>q('#sp-props [data-colormore=\"pa-fill\"]'),3000);q('#sp-props [data-colormore=\"pa-fill\"]').click();await until(()=>q('.menu.nx-color'),2000);E.ed.select({id:'k05',off:0},{id:'k05',off:0});document.dispatchEvent(new Event('selectionchange'));await w(500);const m=q('.menu.nx-color');const x=m&&m.querySelector('[data-nc=\"#1a73e8\"]');if(x){x.dispatchEvent(new MouseEvent('mousedown',{bubbles:true,cancelable:true}));x.click();}await w(300);const f4=S.deck.blocks.find(b=>b.id==='k04').fill,f5=S.deck.blocks.find(b=>b.id==='k05').fill;return !e&&f==='#ffd400'&&bg==='rgb(255, 212, 0)'&&f4!=='#1a73e8' || JSON.stringify({e,f,bg,f4,f5,menuStill:!!m});"),
        step("옆 패널 ⑩-4 표 칸 안 글자색(서식 막대 공용 단추) → 칸 문단 runs 의 c / 공용 색 창 값을 기억된 슬라이드 값과 비교(같은 클래스 · 같은 표준 색 16 · 같은 계산 스타일)",
             SW + "const c=q('#ed .pg-cell');c.focus();const p=c.querySelector('[data-id]')||c;const t=document.createTreeWalker(p,4).nextNode();getSelection().setBaseAndExtent(t,0,t,1);document.dispatchEvent(new Event('selectionchange'));await w(300);const realClick=(b)=>{b.dispatchEvent(new MouseEvent('mousedown',{bubbles:true,cancelable:true,button:0,detail:1}));b.dispatchEvent(new MouseEvent('mouseup',{bubbles:true,cancelable:true,button:0,detail:1}));b.dispatchEvent(new MouseEvent('click',{bubbles:true,cancelable:true,button:0,detail:1}));};realClick(q('#fmtMarks [data-mark=c]'));await until(()=>q('.menu.nx-color'),2000);const m=q('.menu.nx-color');if(!m)return 'no color menu (실제 클릭 순서)';const cs=getComputedStyle(m),sw=m.querySelector('.nx-pal:not(.pal) [data-nc]'),sc=getComputedStyle(sw);const v={cls:m.className,css:['border-radius','padding-top','padding-left','background-color','box-shadow','font-size'].map(x=>cs.getPropertyValue(x)).join('|'),sw:[sc.width,sc.height,sc.borderRadius,sc.borderTopWidth].join('|'),std:[...m.querySelectorAll('.nx-pal:not(.pal) [data-nc]')].map(x=>x.dataset.nc).join(','),apply:m.querySelector('[data-nc-apply]').className};sw.dispatchEvent(new MouseEvent('mousedown',{bubbles:true,cancelable:true}));q('.menu.nx-color [data-nc=\"#c00000\"]').click();await w(300);const cell=S.deck.blocks.find(b=>b.id==='st1').rows[0].cells[0];const runs=cell.blocks[0].runs;return runs.some(r=>r.c==='#c00000')&&v.cls==='menu nx-color'&&v.std.split(',').length===16 || JSON.stringify({runs,v});"),
        step("옆 패널 ⑪ 엔진이 바뀐 것처럼(판 요청의 engine 값을 바꿈 · 그동안 실시간 연결(SSE)은 끊는다 - SSE 로 오는 진짜 판이 가짜 기준과 달라 띠를 다시 띄우던 경합) → 갱신 알림 '새로 고침' · ✕ 로 닫힘 → 고치는 중에 또 바뀌면 '저장하고 새로 고침'",
             SW + "const L=E.live&&E.live();if(L)L.stop();const of=window.fetch;let eng='zz-eng-'+Date.now();window.fetch=async(u,o)=>{const r=await of(u,o);if(String(u).includes('/api/version/')){const d=await r.clone().json().catch(()=>null);if(d&&d.engine!==undefined){d.engine=eng;return new Response(JSON.stringify(d),{status:200,headers:{'Content-Type':'application/json'}});}}return r;};"
                  "await until(async()=>!S.dirty&&!S.saving,8000);await E.poll();const a=!!(await until(()=>q('#engNotice').classList.contains('show'),8000)),t1=q('#engReload').textContent.trim();q('#engClose').click();await w(200);const closed=!q('#engNotice').classList.contains('show');"
                  "E.ed.focus();E.ed.select({id:'k03',off:0},{id:'k03',off:0});document.execCommand('insertText',false,'더 ');eng='zz-eng2-'+Date.now();const d1=S.dirty;await E.poll();const b=!!(await until(()=>q('#engNotice').classList.contains('show'),8000)),t2=q('#engReload').textContent.trim();q('#engClose').click();window.fetch=of;if(L)L.reconnect();"
                  "return a&&t1==='새로 고침'&&closed&&d1&&b&&t2==='저장하고 새로 고침' || JSON.stringify({a,t1,closed,d1,b,t2});"),
        step("옆 패널 ⑫ 인쇄(쪽 사본)에는 변경 점선·알림 줄이 나오지 않는다(사본의 .chg-on 은 윤곽선 없음 · 알림·옆 패널 숨김)",
             SW + "q('#sp-chg [data-chg-recent]')&&SD.showTab('chg');await SD.loadChanges();q('#sp-chg [data-chg-recent]').click();await w(300);const m=marks().length;q('#engNotice').classList.add('show');window.dispatchEvent(new Event('beforeprint'));await w(500);"
                  "const cp=qa('#printPages .chg-on'),outl=cp.map(e=>getComputedStyle(e).outlineStyle),eng=getComputedStyle(q('#engNotice')).display,side=getComputedStyle(q('#side')).display;"
                  "return m>=1&&cp.length>=1&&outl.every(x=>x==='none')&&eng==='none'&&side==='none' || JSON.stringify({m,cp:cp.length,outl:outl.slice(0,3),eng,side});",
             cdp=[{"method": "Emulation.setEmulatedMedia", "params": {"media": "print"}, "wait": 150}], wait=100),
        step("  인쇄 끝(매체 복귀 뒤 afterprint) → 사본 없음 · 알림 닫기",
             "window.dispatchEvent(new Event('afterprint'));await new Promise(r=>setTimeout(r,800));document.querySelector('#engNotice').classList.remove('show');return !document.querySelector('#printPages') || 'printPages';",
             cdp=[{"method": "Emulation.setEmulatedMedia", "params": {"media": ""}, "wait": 300}], wait=100),
        step("옆 패널 ⑬ 탭 기억 - 기록 탭으로 바꾸고 새로 고치면 기록 탭(LS nexa-pageSideTab) · [AI 요청] 단추는 요청 탭으로",
             SW + "SD.showTab('hist');await w(200);let k='';try{k=localStorage.getItem('nexa-pageSideTab');}catch(e){}window.__sk=k;E.save&&await E.save();setTimeout(()=>location.reload(),100);return k==='hist' || 'LS='+k;", wait=3500),
        step("  새로 고친 뒤 기록 탭 · ▤ 로 닫고 다시 펴도 보던 탭(기록) 그대로(383062f - 슬라이드와 같은 UX · 전에는 요청 탭으로 갔다) · 끝에 패널을 닫아 둔다(다음 시험이 '처음엔 접힘'을 본다)",
             SW + "const t0=SD.tab(),on0=qa('#sideTabs [data-stab].on').map(b=>b.dataset.stab).join();q('#sideBtn').click();await w(200);const closed=document.body.classList.contains('noside');q('#sideBtn').click();await w(300);const t1=SD.tab();"
                  "q('#sideBtn').click();await w(200);const shut=document.body.classList.contains('noside');try{localStorage.removeItem('nexa-pageSideTab');}catch(e){}return t0==='hist'&&on0==='hist'&&closed&&t1==='hist'&&shut || JSON.stringify({t0,on0,closed,t1,shut});"),
    ]


def poll_del_steps():
    return [
        step("밖의 변경 ③ 문서를 API 로 지움 → 상태 칩 '지워진 문서' · 그 뒤 6.5초 동안 이 문서로 나가는 요청 0(폴링 멈춤)",
             H + "await idle();let n=0,after=false;const of=window.fetch;window.fetch=function(u,o){if(after&&/pgpdel|\\/api\\/version/.test(String(u)))n++;return of.apply(this,arguments);};"
                 "const r=await of('/api/decks',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({action:'delete',id:'pgpdel'})});"
                 "const ok=await until(async()=>document.querySelector('#status').textContent==='지워진 문서',6000);after=true;await new Promise(r=>setTimeout(r,6500));window.fetch=of;"
                 "return r.status===200&&ok&&n===0 || JSON.stringify({del:r.status,ok,status:document.querySelector('#status').textContent,after:n});"),
    ]


ZOOM = ("const chg=(id,v)=>{const e=document.querySelector(id);e.value=v;e.dispatchEvent(new Event('change',{bubbles:true}));};const pw=()=>document.querySelector('#paper').getBoundingClientRect().width;"
        "const lines=()=>(document.querySelectorAll('#sheets .pg-sheet').length-1);const info=()=>document.querySelector('#pageInfo').textContent;const pages=()=>parseInt(info());const tick=(ms)=>new Promise(r=>setTimeout(r,ms||200));")


def zoom_steps():
    """확대·축소(d17e657) - 긴 문서(pglong)"""
    return [
        step("확대 ① 150% → 종이 너비 = 100% 의 1.5배(±2%) · 쪽 경계선 수와 'n쪽' 은 100% 때와 같음",
             H + ZOOM + "chg('#selZoom','1');await tick();const w1=pw(),l1=lines(),k1=pages();chg('#selZoom','1.5');await tick();const w2=pw(),l2=lines(),k2=pages();"
                        "return Math.abs(w2/w1-1.5)<=0.03&&l1===l2&&k1===k2&&k1>=2&&getComputedStyle(document.querySelector('#paper')).zoom==='1.5' || JSON.stringify({w1,w2,r:w2/w1,l1,l2,k1,k2});"),
        step("확대 ③ 150% 에서 글자 화면 좌표로 찾은 자리(caretRangeFromPoint = 클릭이 쓰는 것)가 그 글자",
             H + ZOOM + "const w=document.createTreeWalker(document.querySelector('#ed'),NodeFilter.SHOW_TEXT,{acceptNode:(t)=>t.textContent.length>3?NodeFilter.FILTER_ACCEPT:NodeFilter.FILTER_SKIP});const n=w.nextNode();if(!n)return 'no text node';const r=document.createRange();r.setStart(n,2);r.setEnd(n,3);"
                        "const q=r.getBoundingClientRect();const c=document.caretRangeFromPoint(q.left+q.width*0.25,q.top+q.height/2);return c&&c.startContainer===n&&c.startOffset===2 || JSON.stringify({rect:[q.left,q.top,q.width,q.height],got:c&&[c.startContainer.textContent.slice(0,8),c.startOffset]});"),
        step("확대 ④ #pageInfo 글자 수 = 본문 문단 글 길이의 합(표 칸 제외)",
             H + ZOOM + "const n=S.deck.blocks.filter(b=>Array.isArray(b.runs)).reduce((a,b)=>a+[...tx(b)].length,0);const m=info().match(/([\\d,]+)자/);const got=m?Number(m[1].replace(/,/g,'')):-1;"
                        "return got===n&&n>0 || JSON.stringify({info:info(),want:n,got});"),
    ]


def zoom_reload_steps():
    return [
        step("확대 ① 새로 고침 뒤 150% 유지(#selZoom · 종이 zoom)",
             H + ZOOM + "return document.querySelector('#selZoom').value==='1.5'&&getComputedStyle(document.querySelector('#paper')).zoom==='1.5' || JSON.stringify({sel:document.querySelector('#selZoom').value,z:getComputedStyle(document.querySelector('#paper')).zoom});"),
        step("확대 ② 폭 맞춤 → 종이 너비 ≈ #scroll 안쪽 너비 - 32px(±2%)",
             H + ZOOM + "chg('#selZoom','fit');await tick(300);const want=document.querySelector('#scroll').clientWidth-32,w=pw();window.__fit1=w;return Math.abs(w/want-1)<=0.02 || JSON.stringify({w,want});"),
        step("확대 ② 창 너비를 900px 로 바꾸면 폭 맞춤이 따라감",
             H + ZOOM + "await tick(400);const want=document.querySelector('#scroll').clientWidth-32,w=pw();return Math.abs(w/want-1)<=0.02&&Math.abs(w-window.__fit1)>20 || JSON.stringify({w,want,before:window.__fit1,inner:innerWidth});",
             cdp=[{"method": "Emulation.setDeviceMetricsOverride", "params": {"width": 900, "height": 900, "deviceScaleFactor": 1, "mobile": False}, "wait": 300}]),
        step("확대 ⑤ 인쇄 매체(@media print)에서는 zoom 1 - 150% 상태에서도 종이 크기가 확대와 무관",
             H + ZOOM + "const z=getComputedStyle(document.querySelector('#paper')).zoom;window.__pz=z;return z==='1' || JSON.stringify({printZoom:z,sel:document.querySelector('#selZoom').value});",
             pre=ZOOM + "chg('#selZoom','1.5');await tick();",
             cdp=[{"method": "Emulation.clearDeviceMetricsOverride", "params": {}, "wait": 100}, {"method": "Emulation.setEmulatedMedia", "params": {"media": "print"}, "wait": 200}]),
        step("확대 ⑤ 화면 매체로 돌리면 다시 1.5",
             H + "const z=getComputedStyle(document.querySelector('#paper')).zoom;return z==='1.5' || z;",
             cdp=[{"method": "Emulation.setEmulatedMedia", "params": {"media": ""}, "wait": 200}]),
    ]


def zoom_edit_steps():
    """확대 ③ - 150% 에서 글 치기 · 글자 위치로 찾기(누른 자리 = 그 글자) · 표 칸 편집 · 칸 메뉴 자리"""
    M = ("const td=(r,c)=>document.querySelector('#ed [data-id=mt] td[data-id=mc'+r+c+'],#ed [data-id=mt] th[data-id=mc'+r+c+']');")
    return [
        step("확대 ③ 150% 에서 본문 끝에 글 치기 → 그 문단 끝에 들어가고 저장됨",
             H + ZOOM + "await idle();const b=S.deck.blocks.find(x=>Array.isArray(x.runs)&&tx(x).length);return tx(b).endsWith('줌글') || JSON.stringify({t:tx(b)});",
             pre=ZOOM + "chg('#selZoom','1.5');await tick();E.ed.focus();const b=S.deck.blocks.find(x=>Array.isArray(x.runs)&&tx(x).length);E.ed.select({id:b.id,off:tx(b).length});",
             cdp=INS("줌글"), wait=200),
        step("확대 ③ 150% 에서 칸 오른쪽 클릭 → 메뉴가 누른 자리 근처(가로: 왼쪽/오른쪽 모서리 ±40px · 세로: 누른 높이가 메뉴 안 - 화면 아래가 모자라면 위로 밀림)",
             H + ZOOM + M + "const x=td(1,1)||document.querySelector('#ed [data-id=mt] td');const q=x.getBoundingClientRect();const cx=q.left+q.width/2,cy=q.top+q.height/2;x.dispatchEvent(new MouseEvent('contextmenu',{bubbles:true,cancelable:true,clientX:cx,clientY:cy}));"
                             "await until(async()=>document.querySelector('.menu'),2000);const m=document.querySelector('.menu');const mr=m&&m.getBoundingClientRect();document.querySelectorAll('.menu').forEach(z=>z.remove());"
                             "return !!m&&(Math.abs(mr.left-cx)<=40||Math.abs(mr.right-cx)<=40)&&(Math.abs(mr.top-cy)<=40||(mr.top-4<=cy&&cy<=mr.bottom+4)) || JSON.stringify({click:[cx,cy],menu:mr&&[mr.left,mr.top,mr.right,mr.bottom]});"),
        step("확대 ③ 150% 에서 표 칸에 글 치기 → 그 칸의 문서에 들어감",
             H + "await idle();const t=S.deck.blocks.find(b=>b.id==='mt');const all=JSON.stringify(t);return all.includes('칸줌') || all.slice(0,300);",
             pre="const c=[...document.querySelectorAll('#ed .pg-cell')].pop();c.focus();const sel=getSelection();sel.selectAllChildren(c);sel.collapseToEnd();", cdp=INS("칸줌"), wait=200),
        step("확대 되돌림 - 100% · 기억한 값 지움(다음 시험에 남기지 않음)",
             H + ZOOM + "chg('#selZoom','1');await tick();try{localStorage.removeItem('nexaPageZoom');}catch(e){}return getComputedStyle(document.querySelector('#paper')).zoom==='1' || 'zoom not reset';"),
    ]


IMPORT_DOCX = [b""]  # 가져오기 시험용 .docx(우리 내보내기로 만든 것 - Word 가 만든 문서는 page_word_import_test)


def import_ui_steps(b64):
    return [step("새 문서 → 페이지 → [Word 문서(.docx)에서 가져오기] 에 파일 → page.html 로 이동 · 본문에 글",
                 ND + "await open();nd().querySelector('[data-kind=page]').click();await until(async()=>nd().querySelector('#ndFile'),5000);const bin=Uint8Array.from(atob('" + b64 + "'),c=>c.charCodeAt(0));"
                      "const dt=new DataTransfer();dt.items.add(new File([bin],'가져오기 화면.docx',{type:'application/vnd.openxmlformats-officedocument.wordprocessingml.document'}));const inp=nd().querySelector('#ndFile');inp.files=dt.files;"
                      "setTimeout(()=>inp.dispatchEvent(new Event('change',{bubbles:true})),50);return true;", wait=3000),
            ]


def import_ui_check_steps():
    return [step("(앞 단계) 가져온 문서가 page.html 로 열리고 본문에 '가져온 글'",
                 "await until(async()=>location.pathname.endsWith('page.html')&&window.NexaPageEditor,8000);const S=window.NexaPageEditor&&NexaPageEditor.S;"
                 "return location.pathname.endsWith('page.html')&&S&&S.deck.blocks.some(b=>(b.runs||[]).map(r=>r.t).join('').includes('가져온 글')) || JSON.stringify({href:location.href,blocks:S&&S.deck.blocks.length});")]


ND = ("const nd=()=>document.querySelector('.nd-back');const open=async()=>{document.querySelector('#deckTabs [data-deckadd]').click();await until(async()=>nd()&&nd().querySelector('#ndTitle'),5000);};"
      "const kinds=()=>[...nd().querySelectorAll('[data-kind]')].map(b=>b.dataset.kind);")


def newdoc_off_steps():
    return [step("새 문서 대화 상자(꺼진 작업 공간) - 슬라이드 [＋] → 종류 둘(슬라이드·시트) · Esc 로 닫힘 · 바깥 누르기로 닫힘",
                 ND + "await open();const k=kinds();document.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true}));await new Promise(r=>setTimeout(r,150));const e1=!nd();"
                      "await open();nd().dispatchEvent(new MouseEvent('mousedown',{bubbles:true}));await new Promise(r=>setTimeout(r,150));const e2=!nd();"
                      "return k.join()==='deck,sheet'&&e1&&e2 || JSON.stringify({k,e1,e2});")]


def newdoc_on_steps():
    return [
        step("새 문서 대화 상자(켠 작업 공간) - 종류 셋 · 제목이 비면 오류 글 · 페이지 → 템플릿 카드 11개(일반 문서·학습 자료)",
             ND + "await open();const k=kinds();nd().querySelector('#ndTitle').value='';nd().querySelector('#ndOk').click();await new Promise(r=>setTimeout(r,150));const err=nd().querySelector('#ndErr').textContent;"
                  "nd().querySelector('[data-kind=page]').click();await until(async()=>nd().querySelectorAll('.nd-tpl[data-tpl]').length,5000);const n=nd().querySelectorAll('.nd-tpl[data-tpl]').length,g=[...nd().querySelectorAll('.nd-group')].map(x=>x.textContent);"
                  "document.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true}));return k.join()==='deck,sheet,page'&&/제목/.test(err)&&n===11&&g.some(x=>/일반/.test(x))&&g.some(x=>/학습/.test(x)) || JSON.stringify({k,err,n,g});"),
        step("새 문서 대화 상자 - 슬라이드로 만들면 그 덱이 열리고 덱 탭에 생김(탭 글 = 종류 기호 + 제목 · 0.25.129)",
             ND + "await open();nd().querySelector('[data-kind=deck]').click();nd().querySelector('#ndTitle').value='대화 상자 덱';nd().querySelector('#ndOk').click();"
                  "await until(async()=>{const o=document.querySelector('#deckTabs button.on');return o&&o.textContent.trim()==='▭ 대화 상자 덱'&&!nd();},8000);const o=document.querySelector('#deckTabs button.on');"
                  "return !!o&&o.textContent.trim()==='▭ 대화 상자 덱' || JSON.stringify({on:o&&o.textContent,dlg:!!nd()});"),
        # 716e328 부터 시트도 [만들기] 가 바로 만든다(테마 칸) - 예전 시트 창(.nx-sn)은 [자세히…](#ndMore). 바로 만들기는 newdoc_all_steps ⑤ 에서
        step("새 문서 대화 상자 - 시트를 고르면 테마 칸 · [자세히…] → 예전 시트 창(.nx-sn)으로 넘어감",
             ND + "await open();nd().querySelector('[data-kind=sheet]').click();await until(async()=>nd()&&nd().querySelectorAll('.nd-tpl[data-tpl]').length>=2&&nd().querySelector('#ndMore'),5000);const cards=nd().querySelectorAll('.nd-tpl[data-tpl]').length,m=nd().querySelector('#ndMore');if(!m)return JSON.stringify({cards,more:false});"
                  "m.click();await until(async()=>document.querySelector('.nx-sn'),5000);"
                  "const ok=cards>=2&&!!document.querySelector('.nx-sn')&&!nd();const sn=document.querySelector('.nx-sn');if(sn)sn.remove();return ok || JSON.stringify({cards,sn:!!document.querySelector('.nx-sn'),dlg:!!nd()});"),
        step("새 문서 대화 상자 - 페이지 + 템플릿 '보고서'(report) 로 만들면 page.html 로 가고 문서 template = report",
             ND + "await open();nd().querySelector('[data-kind=page]').click();await until(async()=>nd().querySelector('[data-tpl=report]'),5000);nd().querySelector('[data-tpl=report]').click();"
                  "nd().querySelector('#ndTitle').value='대화 상자 보고서';setTimeout(()=>nd().querySelector('#ndOk').click(),50);return true;", wait=2500),
    ]


def newdoc_rec_steps():
    return [step("새 문서 대화 상자 - (앞 단계) 페이지 + 템플릿 '보고서' 로 만든 뒤 page.html 로 갔고 문서 template = report",
                 "const id=new URLSearchParams(location.search).get('deck');const f=await (await fetch('/api/decks',{cache:'no-store'})).json();const d=(Array.isArray(f)?f:[]).find(x=>x.title==='대화 상자 보고서');"
                 "const doc=d&&await (await fetch('/api/deck/'+d.id,{cache:'no-store'})).json();return !!d&&d.kind==='page'&&doc.template==='report' || JSON.stringify({d,tpl:doc&&doc.template});"),
            step("새 문서 대화 상자 - 같은 템플릿(report)으로 두 번 만든 뒤 다시 열면 '자주 쓰는 템플릿' 맨 앞에 '2회'",
                 ND + "await open();nd().querySelector('[data-kind=page]').click();await until(async()=>nd().querySelectorAll('.nd-tpl[data-tpl]').length,5000);const g=nd().querySelector('.nd-group').textContent,first=nd().querySelector('.nd-tpl[data-tpl]');"
                      "const r={g,tpl:first.dataset.tpl,rec:(first.querySelector('.rec')||{}).textContent};document.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true}));"
                      "return /자주/.test(g)&&r.tpl==='report'&&/2회/.test(r.rec||'') || JSON.stringify(r);")]


def main():
    ws_off = workspace("page끔시험", False)
    ws_on = workspace("page시험", True)
    # 1. 숨김 - 끈 작업 공간
    srv = Server(ws_off)
    try:
        st, r, _ = call("POST", "/api/decks", {"action": "create", "kind": "page", "title": "숨김"})
        _, cfg, _ = call("GET", "/api/config")
        check("1 숨김 - 실험 기능을 끈 작업 공간: 페이지 만들기 400 · /api/config experimental = []", st == 400 and cfg.get("experimental") == [], json.dumps({"st": st, "r": r, "exp": cfg.get("experimental")}, ensure_ascii=False))
        # 2. 기존 종류 PUT 은 영향 없음(끈 작업 공간)
        st1, r1, _ = call("PUT", "/api/deck/pgslide", {"id": "pgslide", "title": "슬라이드", "slides": [{"id": "s1", "elements": [{"id": "e1", "type": "text", "x": 10, "y": 10, "w": 100, "h": 40, "text": "글"}]}]})
        st2, r2, _ = call("PUT", "/api/deck/pgsheet", {"id": "pgsheet", "title": "시트", "kind": "sheet", "slides": [], "sheets": [{"id": "t01", "name": "S", "cells": {"A1": 1}}]})
        check("2 기존 슬라이드·시트 PUT 은 그대로 200", st1 == 200 and st2 == 200, (st1, r1, st2, r2))
        import base64 as _b64
        import export_docx as _xd
        import page_doc as _pd
        _doc = _pd.new_page("imp", "가져오기 원본"); _doc["blocks"] = [{"id": "i1", "type": "p", "runs": [{"t": "가져온 글"}]}]
        IMPORT_DOCX[0] = _xd.build(_doc)
        st_, r_, _ = call("POST", "/api/decks", {"action": "import", "name": "x.docx", "data": _b64.b64encode(IMPORT_DOCX[0]).decode()})
        check("가져오기 - 꺼진 작업 공간에서 .docx 가져오기 400", st_ == 400, (st_, r_))
        lines, _ = scenario([{"url": "/studio/index.html#pgslide", "wait": 2500, "steps": newdoc_off_steps()}])
        for l in lines:
            print("  ", l[:700])
            if l.startswith("FAIL"):
                FAILS.append("화면(꺼짐): " + l[5:80])
    finally:
        srv.stop()
    # 1. 켠 작업 공간
    srv = Server(ws_on)
    try:
        _, cfg, _ = call("GET", "/api/config")
        st, r, _ = call("POST", "/api/decks", {"action": "create", "kind": "page", "title": "첫 페이지"})
        pid = (r or {}).get("id") or ""
        f = deck_file(ws_on, pid) if pid and (ws_on / "decks" / f"{pid}.json").is_file() else {}
        check("1 켠 작업 공간: /api/config experimental = ['page'] · 만들기 201(또는 200) · 파일 kind page · blocks 2개",
              cfg.get("experimental") == ["page"] and st in (200, 201) and f.get("kind") == "page" and len(f.get("blocks") or []) == 2, json.dumps({"st": st, "r": r, "exp": cfg.get("experimental"), "f": f}, ensure_ascii=False)[:500])
        NOTES.append(f"만들기 응답 코드 {st} · 응답 {json.dumps(r, ensure_ascii=False)[:160]}")
        rc = subprocess.run([sys.executable, str(ws_on / "nexa.py"), "deck", "create", "pgcli", "--kind", "page", "--title", "명령으로"], env={**env(ws_on), "NEXA_SLIDE_HOME": str(STUDIO.parent)}, cwd=str(ws_on), capture_output=True, text=True, encoding="utf-8", errors="replace")
        fc = deck_file(ws_on, "pgcli") if (ws_on / "decks" / "pgcli.json").is_file() else {}
        check("1 nexa.py deck create pgcli --kind page - 파일 kind page", rc.returncode == 0 and fc.get("kind") == "page", (rc.returncode, (rc.stdout + rc.stderr)[-300:]))
        # 2. 저장 검사
        base = deck_file(ws_on, pid)
        bad1 = json.loads(json.dumps(base)); bad1["blocks"].append({"id": "x1", "type": "모르는종류"})
        bad2 = json.loads(json.dumps(base)); bad2["blocks"].append({"id": base["blocks"][0]["id"], "type": "p", "runs": []})
        s1, e1, _ = call("PUT", f"/api/deck/{pid}", bad1)
        s2, e2, _ = call("PUT", f"/api/deck/{pid}", bad2)
        good = json.loads(json.dumps(base)); good["blocks"][1]["runs"] = [{"t": "맞는 형식"}]
        s3, e3, _ = call("PUT", f"/api/deck/{pid}", good)
        check("2 형식이 틀린 page PUT(모르는 블록 종류 · id 중복) → 400 '페이지 형식 아님' · 맞는 것 200",
              s1 == 400 and s2 == 400 and "페이지 형식 아님" in str(e1.get("error")) and "페이지 형식 아님" in str(e2.get("error")) and s3 == 200, json.dumps([s1, e1, s2, e2, s3, e3], ensure_ascii=False)[:500])
        s1, _, _ = call("PUT", "/api/deck/pgslide", {"id": "pgslide", "title": "슬라이드", "slides": [{"id": "s1", "elements": []}]})
        s2, _, _ = call("PUT", "/api/deck/pgsheet", {"id": "pgsheet", "title": "시트", "kind": "sheet", "slides": [], "sheets": [{"id": "t01", "name": "S", "cells": {"A1": 1}}]})
        check("2 켠 작업 공간에서도 슬라이드·시트 PUT 200", s1 == 200 and s2 == 200, (s1, s2))
        # 긴 문서(문단 80개) - 쪽 경계선
        long_ = json.loads(json.dumps(base)); long_["id"] = "pglong"; long_["title"] = "긴 문서"
        long_["blocks"] = [{"id": f"L{k:02d}", "type": "p", "runs": [{"t": f"{k}번째 문단 - " + "가나다라마바사아자차카타파하 " * 6}]} for k in range(80)]
        sl, el_, _ = call("PUT", "/api/deck/pglong", long_)
        # 새로 만든 문서를 화면 시험용으로 다시 비운다(제목 + 빈 본문)
        st_, _, v_ = call("GET", f"/api/deck/{pid}")
        fresh = deck_file(ws_on, pid); fresh["blocks"] = [fresh["blocks"][0], {"id": "b02", "type": "p", "runs": []}]
        call("PUT", f"/api/deck/{pid}?base={v_}", fresh)
        # 3·4. 화면
        enc = lambda s: urllib.request.quote(s)  # noqa: E731
        pages = [
            {"url": f"/studio/index.html#{pid}", "wait": 2500, "steps": [step("3 이동 - 슬라이드 화면에서 페이지 문서를 열면 page.html?deck=", f"await until(async()=>location.pathname.endsWith('page.html'),6000);return location.pathname.endsWith('/page.html')&&new URLSearchParams(location.search).get('deck')==='{pid}' || location.href;")]},
            {"url": f"/studio/sheet.html?deck={pid}", "wait": 2500, "steps": [step("3 이동 - 시트 화면에서 페이지 문서를 열면 page.html?deck=", f"await until(async()=>location.pathname.endsWith('page.html'),6000);return location.pathname.endsWith('/page.html')&&new URLSearchParams(location.search).get('deck')==='{pid}' || location.href;")]},
            {"url": "/studio/page.html?deck=pgslide", "wait": 2500, "steps": [step("3 이동 - page.html 에서 슬라이드 id 를 열면 슬라이드 편집기로", "await until(async()=>!location.pathname.endsWith('page.html'),6000);return /index\\.html$|\\/studio\\/$/.test(location.pathname)&&location.hash.includes('pgslide') || location.href;")]},
            {"url": "/studio/page.html?deck=pgsheet", "wait": 2500, "steps": [step("3 이동 - page.html 에서 시트 id 를 열면 시트 편집기로", "await until(async()=>location.pathname.endsWith('sheet.html'),6000);return location.pathname.endsWith('/sheet.html')&&location.search.includes('pgsheet') || location.href;")]},
            {"url": f"/studio/page.html?deck={pid}", "wait": 2500, "steps": [
                step("3 덱 목록 메뉴(page.html) - 세 종류가 다 보이고(¶·▦·▭) 지금 문서에 ✓", "document.querySelector('#btnDecks').click();await until(async()=>document.querySelector('.menu'),4000);const t=document.querySelector('.menu').textContent;document.querySelectorAll('.menu').forEach(m=>m.remove());"
                     "return /¶/.test(t)&&/▦/.test(t)&&/▭/.test(t)&&/✓/.test(t) || t;"),
                *page_steps(pid)]},
            {"url": f"/studio/page.html?deck={pid}", "wait": 2500, "steps": [
                step("다시 열기 - 새로 고친 뒤 같은 모양(스타일 h1·가운데·굵게·목록 기호·쪽 나누기)",
                     H + "const b=S.deck.blocks;const has=(f)=>b.some(f);return b[1].style==='h1'&&b[1].align==='center'&&b[1].runs.some(r=>r.b)&&has(x=>x.list&&x.list.kind==='number')&&has(x=>x.type==='break')"
                         "&&!!document.querySelector('#ed .pg-li[data-marker=\"1.\"]') || D();")]},
            {"url": "/studio/page.html?deck=pglong", "wait": 3000, "steps": [
                step("긴 문서(문단 80개) - 쪽 경계선 수 = #pageInfo 의 n쪽 - 1 · 2쪽 이상", "const n=(document.querySelectorAll('#sheets .pg-sheet').length-1);const t=document.querySelector('#pageInfo').textContent;const k=parseInt(t);return k>=2&&n===k-1 || JSON.stringify({lines:n,info:t});")]},
            {"url": f"/studio/page.html?deck={pid}", "wait": 2500, "steps": token_steps() + setup_steps(pid) + export_steps(pid) + image_steps(pid)},
            {"url": "/studio/page.html?deck=pgtbl", "wait": 2500, "steps": table_steps("pgtbl")},
            {"url": "/studio/page.html?deck=pgfmt", "wait": 2500, "steps": fmt_steps() + ruby_steps()},
            {"url": "/studio/page.html?deck=pgmrg", "wait": 2500, "steps": merge_steps()},
            {"url": "/studio/page.html?deck=pgsgid", "wait": 2500, "steps": study_steps()},
            {"url": "/studio/page.html?deck=pgpoll", "wait": 2500, "steps": poll_steps()},
            {"url": "/studio/page.html?deck=pgpoll", "wait": 2500, "steps": live_steps()},
            {"url": "/studio/page.html?deck=pgpdel", "wait": 2500, "steps": poll_del_steps()},
            {"url": "/studio/page.html?deck=pglong", "wait": 3000, "steps": zoom_steps()},
            {"url": "/studio/page.html?deck=pglong", "wait": 3000, "steps": zoom_reload_steps()},
            {"url": "/studio/page.html?deck=pgmrg", "wait": 2500, "steps": zoom_edit_steps()},
            {"url": "/studio/page.html?deck=pgflow", "wait": 3000, "steps": flow_steps()},
            {"url": "/studio/page.html?deck=pgflow&print=1", "wait": 2500, "steps": flow_print_steps()},
            {"url": "/studio/page.html?deck=pgcsp", "wait": 3000, "steps": csplit_steps()},
            {"url": "/studio/page.html?deck=pgcsf", "wait": 3000, "steps": csplit_fn_steps()},
            {"url": "/studio/page.html?deck=pgprn", "wait": 3000, "steps": print_steps() + print_back_steps("다단(pgprn)")},
            {"url": "/studio/page.html?deck=pgflow", "wait": 3000, "steps": print_back_steps("1단(pgflow)")},
            {"url": "/studio/page.html?deck=pgprm", "wait": 3000, "steps": print_part_steps()},
            {"url": "/studio/page.html?deck=pgctb", "wait": 3000, "steps": coltable_steps()},
            {"url": "/studio/page.html?deck=pgctb", "wait": 3000, "steps": coltable_reload_steps()},
            {"url": "/studio/page.html?deck=pgctb2", "wait": 3000, "steps": coltable_scan_steps()},
            {"url": "/studio/page.html?deck=pgcth", "wait": 3000, "steps": colhead_steps()},
            {"url": "/studio/page.html?deck=pgcth", "wait": 3000, "steps": colhead_reload_steps()},
            {"url": "/studio/page.html?deck=pgcth2", "wait": 3000, "steps": colhead_scan_steps()},
            {"url": "/studio/page.html?deck=pgh1", "wait": 3000, "steps": head1_steps()},
            {"url": "/studio/page.html?deck=pgzm", "wait": 3000, "steps": zoom_combo_steps()},
            {"url": "/studio/index.html#pgslide", "wait": 3000, "steps": decknew_steps()},
            {"url": "/studio/page.html?deck=pgside", "wait": 3000, "steps": side_steps()},
            {"url": "/studio/page.html?deck=pgtprop", "wait": 3000, "steps": tprop_steps() + sidew_steps("page")},
            {"url": "/studio/page.html?deck=pgguide", "wait": 3000, "steps": GUIDE_STEPS},  # 개체 안내선·붙음(bundle65 · 공용 attach)
            {"url": "/studio/page.html?deck=pgtword", "wait": 3000, "steps": tword_steps() + tword_steps2() + tword_steps3() + tword_steps4()},
            {"url": "/studio/page.html?deck=pgimg", "wait": 3000, "steps": b3_steps()},
            {"url": "/studio/page.html?deck=pgrail", "wait": 3000, "steps": rail_steps()},
            {"url": "/studio/page.html?deck=pgrail2", "wait": 3000, "steps": rail2_steps()},
            {"url": "/studio/page.html?deck=pgrail3", "wait": 3000, "steps": rail3_steps()},
            {"url": "/studio/page.html?deck=pgcell3", "wait": 3000, "steps": tbl3_steps()},
            {"url": "/studio/page.html?deck=pgbadge", "wait": 3000, "steps": badge_steps()},
            {"url": "/studio/page.html?deck=pgwrapsq", "wait": 3000, "steps": wrapsq_steps()},
            {"url": "/studio/page.html?deck=pgimgrun", "wait": 3000, "steps": imgrun_steps()},
            {"url": "/studio/page.html?deck=pgrkey", "wait": 3000, "steps": railkey_steps()},
            {"url": "/studio/page.html?deck=pglistsq", "wait": 3000, "steps": listsq_steps()},
            {"url": "/studio/page.html?deck=pgendnote", "wait": 3000, "steps": endnote_steps()},
            {"url": "/studio/page.html?deck=pgenlong", "wait": 3000, "steps": enlong_steps()},
            {"url": "/studio/page.html?deck=pgcolw", "wait": 3000, "steps": colw_steps()},
            {"url": "/studio/page.html?deck=pgcolw", "wait": 3000, "steps": colw_reload_steps()},
            {"url": "/studio/page.html?deck=pgcolw2", "wait": 3000, "steps": colw_long_steps()},
            {"url": "/studio/page.html?deck=pgusplit", "wait": 3000, "steps": usplit_steps()},
            {"url": "/studio/page.html?deck=pgusplit", "wait": 3000, "steps": usplit_reload_steps()},
            {"url": "/studio/page.html?deck=pgtabA", "wait": 3000, "steps": deck_tab_steps("page")},
            {"url": "/studio/sheet.html?deck=pgtabT", "wait": 3000, "steps": sidew_steps("sheet") + b3_sheet_steps()},
            {"url": "/studio/sheet.html?deck=pgtabS", "wait": 3000, "steps": deck_tab_steps("sheet")},
            {"url": "/studio/page.html?deck=pgbal", "wait": 3000, "steps": balance_steps()},
            {"url": "/studio/page.html?deck=pgbal2", "wait": 3000, "steps": balance_scan_steps()},
            {"url": "/studio/page.html?deck=pgcln", "wait": 3000, "steps": colline_steps()},
            {"url": "/studio/page.html?deck=pgcln2", "wait": 3000, "steps": colline_doc_steps()},
            {"url": "/studio/page.html?deck=pgobj", "wait": 3000, "steps": obj_steps()},
            {"url": "/studio/page.html?deck=pgobj", "wait": 3000, "steps": obj_reload_steps()},
            {"url": "/studio/page.html?deck=pgo2id", "wait": 2500, "steps": obj2_steps()},
            {"url": "/studio/page.html?deck=pgord", "wait": 3000, "steps": order_steps("page")},
            {"url": "/studio/sheet.html?deck=pgordS", "wait": 3000, "steps": order_steps("sheet")},
            {"url": "/studio/page.html?deck=pgundo", "wait": 3000, "steps": undo_focus_steps()},
            {"url": "/studio/page.html?deck=pgsweep", "wait": 3000, "steps": cell_sweep_steps()},
            {"url": "/studio/page.html?deck=pgundo", "wait": 3000, "steps": save_key_steps("page")},
            {"url": "/studio/sheet.html?deck=pgordS", "wait": 3000, "steps": save_key_steps("sheet")},
            {"url": "/studio/index.html#pgsave", "wait": 3000, "steps": slide_save_steps()},
            {"url": "/studio/index.html#pglink", "wait": 3000, "steps": slide_link_steps()},
            {"url": "/studio/index.html#pglinkh", "wait": 3000, "steps": slide_link_hint_steps()},
            {"url": "/studio/index.html?lang=en#pglinkh", "wait": 3000, "steps": slide_link_hint_en_steps()},
            {"url": "/studio/page.html?deck=pgtfrag", "wait": 3000, "steps": table_frag_steps()},
            {"url": "/studio/page.html?deck=pgmcol", "wait": 3000, "steps": multicol_table_steps()},
            {"url": "/studio/page.html?deck=pghrep", "wait": 3000, "steps": headrep_dbl_steps()},
            {"url": "/studio/index.html#pgundoS", "wait": 3000, "steps": undo_keys_steps("slide")},
            {"url": "/studio/index.html#pgzord", "wait": 3000, "steps": slide_zorder_steps()},
            {"url": "/studio/sheet.html?deck=pgundoH", "wait": 3000, "steps": undo_keys_steps("sheet")},
            {"url": "/studio/page.html?deck=pgrcol", "wait": 3000, "steps": recent_color_steps("page")},
            {"url": "/studio/sheet.html?deck=pgordS", "wait": 3000, "steps": recent_color_steps("sheet")},
            {"url": "/studio/page.html?deck=pgreqid", "wait": 2500, "steps": req_steps()},
            {"url": "/studio/page.html?deck=pgreqid", "wait": 2500, "steps": req_reload_steps()},
            {"url": "/studio/page.html?deck=pgcolid", "wait": 2500, "steps": cols_steps()},
            {"url": "/studio/page.html?deck=pgcolid", "wait": 2500, "steps": cols_reload_steps()},
            {"url": "/studio/page.html?deck=pgfnid", "wait": 2500, "steps": fn_steps()},
            {"url": "/studio/page.html?deck=pgglid", "wait": 2500, "steps": gloss_steps()},
            {"url": "/studio/page.html?deck=pgflow", "wait": 2500, "steps": newdoc_all_steps()},
            {"url": "/studio/index.html#pgslide", "wait": 2500, "steps": newdoc_on_steps()},
        ]
        import page_doc
        for doc_ in (FMT_DOC, MRG_DOC, POLL_DOC, POLL_DEL, FLOW_DOC, OBJ_DOC):  # 쪽 설정·스타일은 새 문서 기본값에 블록만 바꿔 넣는다
            full = page_doc.new_page(doc_["id"], doc_["title"]); full["blocks"] = doc_["blocks"]
            st_, r_, _ = call("PUT", f"/api/deck/{doc_['id']}", full)
            check(f"서식·합치기 시험 문서 {doc_['id']} 만들기 200", st_ == 200, (st_, r_))
        full = page_doc.new_page(CSP_DOC["id"], CSP_DOC["title"]); full["blocks"] = CSP_DOC["blocks"]; full["page"]["columns"] = {"count": 2, "gap": 8}  # 다단 문단 나눔(PG-101 2차)
        st_, r_, _ = call("PUT", "/api/deck/pgcsp", full)
        check("다단 문단 나눔 시험 문서 pgcsp 만들기 200", st_ == 200, (st_, r_))
        full = page_doc.new_page(CSF_DOC["id"], CSF_DOC["title"]); full["blocks"] = CSF_DOC["blocks"]; full["page"]["columns"] = {"count": 2, "gap": 8}  # 다단 + 각주가 달린 문단 나눔
        st_, r_, _ = call("PUT", "/api/deck/pgcsf", full)
        check("다단 각주 문단 나눔 시험 문서 pgcsf 만들기 200", st_ == 200, (st_, r_))
        full = page_doc.new_page(PRN_DOC["id"], PRN_DOC["title"]); full["blocks"] = PRN_DOC["blocks"]; full["objects"] = PRN_DOC["objects"]  # 다단 인쇄(PG-110 2단계) - 2단 · 쪽 번호 · 머리말 · 글 상자
        full["page"]["columns"] = {"count": 2, "gap": 8}; full["page"]["number"] = {"show": True, "pos": "footer-center"}; full["page"]["header"] = {"blocks": [{"id": "hh1", "type": "p", "runs": [{"t": "HDRMARK"}]}]}
        st_, r_, _ = call("PUT", "/api/deck/pgprn", full)
        check("다단 인쇄 시험 문서 pgprn 만들기 200", st_ == 200, (st_, r_))
        full = page_doc.new_page(PRM_DOC["id"], PRM_DOC["title"]); full["blocks"] = PRM_DOC["blocks"]; full["objects"] = PRM_DOC["objects"]; full["page"]["columns"] = {"count": 2, "gap": 8}  # 쪽 사본 부분 복제(ad223b2)
        st_, r_, _ = call("PUT", "/api/deck/pgprm", full)
        check("다단 인쇄(블록 많음) 시험 문서 pgprm 만들기 200", st_ == 200, (st_, r_))
        for did_ in ("pgcth", "pgcth2"):  # 다단 표의 머리글 행 되풀이(77c644d) - pgcth2 는 손대지 않고 PDF·DOCX 비교용
            hd_ = _cth_doc(did_); full = page_doc.new_page(did_, hd_["title"]); full["blocks"] = hd_["blocks"]; full["page"]["columns"] = {"count": 2, "gap": 8}
            st_, r_, _ = call("PUT", f"/api/deck/{did_}", full)
            check(f"다단 표 머리글 시험 문서 {did_} 만들기 200", st_ == 200, (st_, r_))
        hd_ = _cth_doc("pgh1"); full = page_doc.new_page("pgh1", "1단 표 머리글 사본"); full["blocks"] = hd_["blocks"]  # 1단 - 쪽을 넘는 머리글 표(ab122e7)
        st_, r_, _ = call("PUT", "/api/deck/pgh1", full)
        check("1단 표 머리글 시험 문서 pgh1 만들기 200", st_ == 200, (st_, r_))
        for did_ in ("pgcln", "pgcln3"):  # 단 사이 구분선(d18a296) - 구역의 columns.line · pgcln3 은 손대지 않고 DOCX·왕복용
            ld_ = _cln_doc(did_); full = page_doc.new_page(did_, ld_["title"]); full["blocks"] = ld_["blocks"]
            st_, r_, _ = call("PUT", f"/api/deck/{did_}", full)
            check(f"단 구분선 시험 문서 {did_} 만들기 200", st_ == 200, (st_, r_))
        full = page_doc.new_page("pgcln2", "단 사이 구분선 - 문서 전체"); full["page"]["columns"] = {"count": 2, "gap": 8, "line": True}
        full["blocks"] = [{"id": f"p{k:02d}", "type": "p", "runs": [{"t": f"B{k:02d} 균형 시험 문단입니다 가나다라 마바사 아자차카 타파하"}]} for k in range(1, 71)]
        st_, r_, _ = call("PUT", "/api/deck/pgcln2", full)
        check("단 구분선 시험 문서 pgcln2(문서 전체 2단) 만들기 200", st_ == 200, (st_, r_))
        bad_ = page_doc.new_page("pgclnx", "단 구분선 저장 검사"); bad_["page"]["columns"] = {"count": 2, "gap": 8, "line": "yes"}  # ⑦ 저장 검사 - line 은 true/false 만
        sb_, rb_, _ = call("PUT", "/api/deck/pgclnx", bad_)
        bad2_ = page_doc.new_page("pgclnx", "단 구분선 저장 검사"); bad2_["blocks"] = [{"id": "x0", "type": "p", "runs": [{"t": "x"}]}, {"id": "xb", "type": "break", "kind": "section", "columns": {"count": 2, "line": 1}}, {"id": "x1", "type": "p", "runs": [{"t": "y"}]}]
        sb2_, rb2_, _ = call("PUT", "/api/deck/pgclnx", bad2_)
        ok3_ = page_doc.new_page("pgclnx", "단 구분선 저장 검사"); ok3_["page"]["columns"] = {"count": 2, "gap": 8}
        sb3_, rb3_, _ = call("PUT", "/api/deck/pgclnx", ok3_)
        check("단 구분선 ⑦ 저장 검사 - line 이 true/false 가 아니면 거절(문서 page.columns · 구역 나누기 columns 둘 다 400) · line 이 없으면 통과(200)",
              sb_ == 400 and sb2_ == 400 and sb3_ == 200, json.dumps({"page": [sb_, str(rb_)[:120]], "break": [sb2_, str(rb2_)[:120]], "none": sb3_}, ensure_ascii=False))
        full = page_doc.new_page("pgzm", "다단 배율 - 3단 조합"); full["blocks"] = _zm_doc()  # 배율을 되돌린 뒤 배치(6aac054)
        st_, r_, _ = call("PUT", "/api/deck/pgzm", full)
        check("다단 배율 시험 문서 pgzm(3단 조합) 만들기 200", st_ == 200, (st_, r_))
        full = page_doc.new_page("pgside", "옆 패널"); full["blocks"] = SIDE_DOC["blocks"]; full["objects"] = SIDE_DOC["objects"]  # 페이지 옆 패널(9724444)
        st_, r_, _ = call("PUT", "/api/deck/pgside", full)
        check("옆 패널 시험 문서 pgside 만들기 200", st_ == 200, (st_, r_))
        for did_, bl_, ob_ in (("pgrail", None, None), ("pgrail2", RAIL2_DOC, RAIL2_OBJ), ("pgrail3", RAIL3_DOC, [])):  # 쪽 미리보기 레일(PG-125) · pgrail3 = 새로 연 직후 사본 너비(3ea2bee)
            full = page_doc.new_page(did_, "레일")
            if bl_:
                full["blocks"] = bl_; full["objects"] = ob_
            st_, r_, _ = call("PUT", f"/api/deck/{did_}", full)
            check(f"레일 시험 문서 {did_} 만들기 200", st_ == 200, (st_, r_))
        for did_, ttl_, bl_ in (("pglistsq", "목록 옆으로 흐름", LQ_DOC), ("pgendnote", "미주", EN_DOC), ("pgcolw", "단 너비", [{"id": "c0", "type": "p", "runs": [{"t": "단 너비"}]}]), ("pgcolw2", "단 너비 긴 문단", [{"id": "c0", "type": "p", "runs": [{"t": "긴 문단"}]}]), ("pgenlong", "긴 미주", ENL_DOC), ("pgusplit", "단 문단 나눔", [{"id": "c0", "type": "p", "runs": [{"t": "단 문단 나눔"}]}])):  # 목록 옆으로 흐름(598e363) · 미주(251d315)
            full = page_doc.new_page(did_, ttl_); full["blocks"] = bl_
            st_, r_, _ = call("PUT", f"/api/deck/{did_}", full)
            check(f"{ttl_} 시험 문서 {did_} 만들기 200", st_ == 200, (st_, r_))
        full = page_doc.new_page("pgrkey", "미리보기 키보드"); full["blocks"] = RK_DOC  # 엔진 요청 #31(57c3010)
        st_, r_, _ = call("PUT", "/api/deck/pgrkey", full)
        check("미리보기 키보드 시험 문서 pgrkey 만들기 200", st_ == 200, (st_, r_))
        full = page_doc.new_page("pgimgrun", "글자처럼"); full["blocks"] = IR_DOC  # 그림 글자처럼(f2de9c0 · PG-126)
        st_, r_, _ = call("PUT", "/api/deck/pgimgrun", full)
        check("글자처럼 시험 문서 pgimgrun 만들기 200", st_ == 200, (st_, r_))
        full = page_doc.new_page("pgwrapsq", "옆으로 흐름"); full["blocks"] = SQ_DOC  # 그림 배치 옆으로 흐름(2cf1c00)
        st_, r_, _ = call("PUT", "/api/deck/pgwrapsq", full)
        check("옆으로 흐름 시험 문서 pgwrapsq 만들기 200", st_ == 200, (st_, r_))
        full = page_doc.new_page("pgbadge", "쪽 배지"); full["blocks"] = BADGE_DOC  # 쪽 미리보기 배지(3ecceb1)
        st_, r_, _ = call("PUT", "/api/deck/pgbadge", full)
        check("쪽 배지 시험 문서 pgbadge 만들기 200", st_ == 200, (st_, r_))
        full = page_doc.new_page("pgcell3", "표 3차"); full["blocks"] = [{"id": "t3p", "type": "p", "runs": [{"t": "표 3차 시험 문단"}]}]  # 페이지 표 3차(PG-123)
        st_, r_, _ = call("PUT", "/api/deck/pgcell3", full)
        check("표 3차 시험 문서 pgcell3 만들기 200", st_ == 200, (st_, r_))
        full = page_doc.new_page("pgimg", "그림 배치"); full["blocks"] = B3DOC  # 그림 붙여넣기·배치 · 표 2차(d1dc664)
        st_, r_, _ = call("PUT", "/api/deck/pgimg", full)
        check("그림 배치 시험 문서 pgimg 만들기 200", st_ == 200, (st_, r_))
        full = page_doc.new_page("pgtword", "워드식 표"); full["blocks"] = TW_DOC  # 워드식 표 다루기(bundle45)
        st_, r_, _ = call("PUT", "/api/deck/pgtword", full)
        check("워드식 표 시험 문서 pgtword 만들기 200", st_ == 200, (st_, r_))
        full = page_doc.new_page("pgguide", "개체 안내선"); full["blocks"] = [{"id": f"gp{i}", "type": "p", "runs": [{"t": f"문단 {i} " * 6}]} for i in range(8)]  # 개체 안내선·붙음(bundle65)
        full["objects"] = [{"id": "gx1", "type": "shape", "shape": "rect", "anchor": "gp0", "x": 20, "y": 20, "w": 40, "h": 20}, {"id": "gx2", "type": "shape", "shape": "rect", "anchor": "gp0", "x": 90, "y": 70, "w": 30, "h": 20}]
        st_, r_, _ = call("PUT", "/api/deck/pgguide", full)
        check("개체 안내선 시험 문서 pgguide 만들기 200", st_ == 200, (st_, r_))
        full = page_doc.new_page("pgtprop", "표 속성"); full["blocks"] = TP_DOC  # 표 속성 탭(5c4f9b2)
        st_, r_, _ = call("PUT", "/api/deck/pgtprop", full)
        check("표 속성 시험 문서 pgtprop 만들기 200", st_ == 200, (st_, r_))
        for did_, t_ in (("pgtabA", "덱 탭 페이지"), ("pgtabB", "덱 탭 페이지 둘")):  # 덱 탭 막대(161e72c)
            full = page_doc.new_page(did_, t_); st_, r_, _ = call("PUT", f"/api/deck/{did_}", full)
            check(f"덱 탭 시험 문서 {did_} 만들기 200", st_ == 200, (st_, r_))
        for did_, t_ in (("pgtabS", "덱 탭 시트"), ("pgtabT", "덱 탭 시트 둘")):
            st_, r_, _ = call("PUT", f"/api/deck/{did_}", {"id": did_, "title": t_, "kind": "sheet", "slides": [], "sheets": [{"id": "t01", "name": "S", "cells": {"A1": 1}}]})
            check(f"덱 탭 시험 시트 {did_} 만들기 200", st_ == 200, (st_, r_))
        full = page_doc.new_page("pgord", "겹침 순서 시험"); full["blocks"] = [{"id": "o01", "type": "p", "runs": [{"t": "겹침 순서 문단"}]}]  # 개체 겹침 순서 단축키(36661ba · 3b10e9f)
        full["objects"] = [{"id": i, "type": "shape", "shape": "rect", "anchor": "o01", "rel": "page", "x": x, "y": y, "w": 40, "h": 20, "fill": f} for i, x, y, f in (("A", 30, 30, "#e57373"), ("B", 40, 35, "#81c784"), ("C", 50, 40, "#64b5f6"))]
        st_, r_, _ = call("PUT", "/api/deck/pgord", full)
        check("겹침 순서 시험 문서 pgord 만들기 200", st_ == 200, (st_, r_))
        st_, r_, _ = call("PUT", "/api/deck/pgordS", {"id": "pgordS", "title": "겹침 순서 시트", "kind": "sheet", "slides": [], "sheets": [{"id": "t01", "name": "S", "cells": {"A1": "값"}, "drawings": [
            {"type": "shape", "id": "r1", "shape": "rect", "at": "C4", "w": 120, "h": 60}, {"type": "shape", "id": "r2", "shape": "rect", "at": "C4", "dx": 30, "dy": 15, "w": 120, "h": 60},
            {"type": "shape", "id": "r3", "shape": "rect", "at": "C4", "dx": 60, "dy": 30, "w": 120, "h": 60}]}]})
        check("겹침 순서 시험 시트 pgordS 만들기 200", st_ == 200, (st_, r_))
        st_, r_, _ = call("PUT", "/api/deck/pgundo", undo_focus_doc())  # 표 칸 · 글상자 안 되돌린 뒤 초점(6983a15)
        check("되돌린 뒤 초점 시험 문서 pgundo 만들기 200", st_ == 200, (st_, r_))
        st_, r_, _ = call("PUT", "/api/deck/pgsweep", cell_sweep_doc())  # 칸 편집기 정리 - 다시 그리기(3ac4189)
        check("칸 편집기 정리 시험 문서 pgsweep 만들기 200", st_ == 200, (st_, r_))
        st_, r_, _ = call("PUT", "/api/deck/pgsave", slide_save_doc())  # 슬라이드 편집 중 Ctrl+S(6b9a2bb)
        check("편집 중 저장 시험 덱 pgsave 만들기 200", st_ == 200, (st_, r_))
        st_, r_, _ = call("PUT", "/api/deck/pglinkS", {"id": "pglinkS", "title": "링크 시험 연결 원본", "kind": "sheet", "slides": [], "sheets": [{"id": "t01", "name": "S", "cells": {"A1": "a", "B1": "b", "A2": 1, "B2": 2}}]})
        check("링크 시험 연결 원본 시트 pglinkS 만들기 200", st_ == 200, (st_, r_))
        st_, r_, _ = call("PUT", "/api/deck/pglink", slide_link_doc())  # 편집 화면 링크 Ctrl+클릭(dcd3600)
        check("링크 Ctrl+클릭 시험 덱 pglink 만들기 200", st_ == 200, (st_, r_))
        st_, r_, _ = call("PUT", "/api/deck/pglinkh", slide_link_hint_doc())  # 편집 화면 링크 알림(e0f25df)
        check("링크 알림 시험 덱 pglinkh 만들기 200", st_ == 200, (st_, r_))
        st_, r_, _ = call("PUT", "/api/deck/pgtfrag", table_frag_doc())  # 이어진 표 조각 열 고르기(bc1fad8)
        check("이어진 표 조각 시험 문서 pgtfrag 만들기 200", st_ == 200, (st_, r_))
        st_, r_, _ = call("PUT", "/api/deck/pgmcol", multicol_table_doc())  # 다단 표 조각 가장자리 고르기(3fdb2c8)
        check("다단 표 조각 시험 문서 pgmcol 만들기 200", st_ == 200, (st_, r_))
        st_, r_, _ = call("PUT", "/api/deck/pghrep", headrep_dbl_doc())  # 반복 머리글 두 번 누르기(63ebca2)
        check("반복 머리글 시험 문서 pghrep 만들기 200", st_ == 200, (st_, r_))
        st_, r_, _ = call("PUT", "/api/deck/pgzord", slide_zorder_doc())  # 여러 요소 한 칸 순서(20ca704)
        check("여러 요소 순서 시험 덱 pgzord 만들기 200", st_ == 200, (st_, r_))
        for _d in (undo_keys_slide_doc(), undo_keys_sheet_doc()):  # 실행 취소 키 공용화(6ddacac)
            st_, r_, _ = call("PUT", "/api/deck/" + _d["id"], _d)
            check(f"실행 취소 키 시험 덱 {_d['id']} 만들기 200", st_ == 200, (st_, r_))
        st_, r_, _ = call("PUT", "/api/deck/pgrcol", recent_color_doc())  # 최근 쓴 색 · 표 칸 선 색(cf841bb)
        check("최근 쓴 색 시험 문서 pgrcol 만들기 200", st_ == 200, (st_, r_))
        for did_ in ("pgbal", "pgbal2"):  # 구역 끝 단 균형(0bc87c3) - pgbal2 는 손대지 않고 PDF 비교용
            bd_ = _bal_doc(did_); full = page_doc.new_page(did_, bd_["title"]); full["blocks"] = bd_["blocks"]
            st_, r_, _ = call("PUT", f"/api/deck/{did_}", full)
            check(f"단 균형 시험 문서 {did_} 만들기 200", st_ == 200, (st_, r_))
        for did_ in ("pgctb", "pgctb2"):  # 다단 표 행 나눔(217e600) - pgctb2 는 손대지 않고 PDF 비교용
            cd_ = _ctb_doc(did_); full = page_doc.new_page(did_, cd_["title"]); full["blocks"] = cd_["blocks"]; full["page"]["columns"] = {"count": 2, "gap": 8}
            st_, r_, _ = call("PUT", f"/api/deck/{did_}", full)
            check(f"다단 표 시험 문서 {did_} 만들기 200", st_ == 200, (st_, r_))
        st, r, _ = call("POST", "/api/decks", {"action": "create", "kind": "page", "title": "해설지 시험", "theme": "study-guide"})
        sg_id = (r or {}).get("id") or "pgsgid"
        check("해설지 템플릿으로 만들기 200 · template = study-guide", st == 200 and deck_file(ws_on, sg_id).get("template") == "study-guide", (st, r))
        pages = [dict(x, url=x["url"].replace("pgsgid", sg_id)) for x in pages]
        st, r, _ = call("POST", "/api/decks", {"action": "create", "kind": "page", "title": "표 시험"})
        tbl_id = (r or {}).get("id") or "pgtbl"
        pages = [dict(x, url=x["url"].replace("pgtbl", tbl_id)) for x in pages]
        st, r, _ = call("POST", "/api/decks", {"action": "create", "kind": "page", "title": "요청 시험"})  # 요청 파일이 남지 않게 실행마다 새 문서
        req_id = (r or {}).get("id") or "pgreqid"
        pages = [dict(x, url=x["url"].replace("pgreqid", req_id)) for x in pages]
        st, r, _ = call("POST", "/api/decks", {"action": "create", "kind": "page", "title": "다단 시험"})
        col_id = (r or {}).get("id") or "pgcolid"
        st, r, _ = call("POST", "/api/decks", {"action": "create", "kind": "page", "title": "각주 시험"})
        fn_id = (r or {}).get("id") or "pgfnid"
        st, r, _ = call("POST", "/api/decks", {"action": "create", "kind": "page", "title": "낱말 풀이 시험"})
        gl_id = (r or {}).get("id") or "pgglid"
        st, r, _ = call("POST", "/api/decks", {"action": "create", "kind": "page", "title": "개체 조작 시험"})
        o2_id = (r or {}).get("id") or "pgo2id"
        pages = [dict(x, url=x["url"].replace("pgcolid", col_id).replace("pgfnid", fn_id).replace("pgglid", gl_id).replace("pgo2id", o2_id)) for x in pages]
        pages = [dict(x, steps=[dict(y, js=y["js"].replace("'pgtbl'", f"'{tbl_id}'")) for y in x["steps"]]) for x in pages]
        _k = next(k for k, x in enumerate(pages) if "deck=pgimgrun" in x["url"])  # 둘로 나눔(bundle110 - 하나로는 1200초 상한에 붙어 부하 때 넘김 · 쪽 · 단계 · 기대값 · 순서 그대로 · 나누는 자리 = 앞 쪽과 저장소(localStorage)를 넘겨받지 않는 곳)
        lines, rc = scenario(pages[:_k], limit=1200, name="page_scn_a")  # 쪽 40개 넘음 - 기본 상한 240초를 넘는다(2026-11-29 약 250초 · 덱 탭 22단계를 더해 여유를 900초로 · 2026-12-03 워드식 표 · 개체 안내선 · 덱 탭 끌기를 더해 이 시나리오만 870초 안팎이 되어 1200초로 - 시간 상한일 뿐 판정은 그대로)
        l_b, _ = scenario(pages[_k:], limit=1200, name="page_scn_b")
        lines += l_b
        # 같은 템플릿으로 한 번 더 만들어(대화 상자에서 1번 + 여기서 1번 = 2회) 추천 묶음 확인
        call("POST", "/api/decks", {"action": "create", "kind": "page", "title": "보고서 둘", "theme": "report"})
        l2, _ = scenario([{"url": "/studio/index.html#pgslide", "wait": 2500, "steps": newdoc_rec_steps()}])  # 대화 상자로 1번 + API 로 1번 = report 2회
        lines += l2
        # 다단 나눔 ⑥ DOCX 내보내기는 그대로 - 단은 구역 설정(w:cols)으로, 나뉜 문단은 문단 하나로(화면의 조각은 문서에 없다)
        sx_, rx_, _ = call("POST", "/api/export/pgcsp")
        dx_ = ""
        if sx_ == 200 and (rx_ or {}).get("url"):
            import io
            import re
            import zipfile
            with urllib.request.urlopen(B + rx_["url"], timeout=60) as rr:
                dx_ = zipfile.ZipFile(io.BytesIO(rr.read())).read("word/document.xml").decode("utf-8")
            paras_ = [p for p in re.findall(r"<w:p[ >].*?</w:p>", dx_, flags=re.S) if "다단 문단 나눔 시험 글 01번째" in p]
            whole_ = len(paras_) == 1 and "시험 글 60번째" in re.sub(r"<[^>]+>", "", paras_[0])
            check("다단 나눔 ⑥ DOCX - w:cols 2단 · 긴 문단은 문단 하나(첫 줄 ~ 60번째 줄이 한 w:p) · 조각 흔적 없음",
                  bool(re.search(r"<w:cols[^>]*w:num=\"2\"", dx_)) and whole_ and "colpart" not in dx_, json.dumps({"cols": re.findall(r"<w:cols[^>]*>", dx_)[:3], "paras": len(paras_), "whole": whole_}, ensure_ascii=False))
        else:
            check("다단 나눔 ⑥ DOCX 내보내기 200", False, (sx_, rx_))
        # 다단 각주 나눔 ⑥ DOCX 는 그대로 - 각주는 footnotes.xml 에, 본문에는 참조 둘, 긴 문단은 문단 하나
        sx_, rx_, _ = call("POST", "/api/export/pgcsf")
        if sx_ == 200 and (rx_ or {}).get("url"):
            import io
            import re
            import zipfile
            with urllib.request.urlopen(B + rx_["url"], timeout=60) as rr:
                zf_ = zipfile.ZipFile(io.BytesIO(rr.read()))
            dx_ = zf_.read("word/document.xml").decode("utf-8")
            fx_ = zf_.read("word/footnotes.xml").decode("utf-8") if "word/footnotes.xml" in zf_.namelist() else ""
            paras_ = [p for p in re.findall(r"<w:p[ >].*?</w:p>", dx_, flags=re.S) if "각주 다단 시험 글 001번째" in p]
            ft_ = re.sub(r"<[^>]+>", "", fx_)
            check("다단 각주 나눔 ⑥ DOCX - footnotes.xml 에 각주 글 둘 · 본문의 각주 참조 2 · 긴 문단은 w:p 하나(참조 둘이 그 안에) · w:cols 2단 · 조각 흔적 없음",
                  "머리 쪽 각주 글" in ft_ and "꼬리 쪽 각주 글" in ft_ and dx_.count("<w:footnoteReference") == 2 and len(paras_) == 1 and paras_[0].count("<w:footnoteReference") == 2
                  and bool(re.search(r"<w:cols[^>]*w:num=\"2\"", dx_)) and "colpart" not in dx_ and "fnHold" not in dx_,
                  json.dumps({"fn": ["머리 쪽 각주 글" in ft_, "꼬리 쪽 각주 글" in ft_], "refs": dx_.count("<w:footnoteReference"), "paras": len(paras_), "cols": re.findall(r"<w:cols[^>]*>", dx_)[:2]}, ensure_ascii=False))
        else:
            check("다단 각주 나눔 ⑥ DOCX 내보내기 200", False, (sx_, rx_))
        # 다단 인쇄 ①~④ 서버 Chrome PDF(화면 그대로)가 화면과 같은가 - 쪽 수 · 쪽마다 든 표지 글 · 머리말·쪽 번호 · 글 상자 · 각주가 그 쪽에
        import re
        prn_ = next((json.loads(l.rsplit("PRNSCREEN=", 1)[1]) for l in lines if "PRNSCREEN=" in l), None)
        sp_, rp_, _ = call("POST", "/api/export/pgprn?pdf=1&via=chrome")
        pt_ = None
        if sp_ == 200 and (rp_ or {}).get("url"):
            with urllib.request.urlopen(B + rp_["url"], timeout=60) as rr:
                pt_ = pdf_page_texts(rr.read())
        if prn_ is None or pt_ is None:
            check("다단 인쇄 ① 화면 표지·Chrome PDF 를 읽음", False, json.dumps({"screen": prn_ is not None, "st": sp_, "pdf": pt_ is not None}))
        else:
            per_ = [sorted(set(re.findall(r"M\d{3}|HEAD|TAIL", t))) for t in pt_]
            brief_ = lambda x: [[p[0], p[-1], len(p)] if p else [] for p in x]  # noqa: E731
            NOTES.append(f"다단 인쇄: 화면 {prn_['pages']}쪽(조각 {prn_['parts']}) · Chrome PDF {len(pt_)}쪽 · 쪽별 표지 {[len(p) for p in per_]}")
            check("다단 인쇄 ① Chrome PDF 쪽 수 = 화면 쪽 수(같음) · 쪽마다 든 표지 글(M001… · HEAD · TAIL)이 화면과 같음",
                  len(pt_) == prn_["pages"] and per_ == prn_["per"], json.dumps({"screen": prn_["pages"], "pdf": len(pt_), "scr": brief_(prn_["per"]), "pdfper": brief_(per_)}, ensure_ascii=False))
            allm_ = [m for p in per_ for m in p]
            check("다단 인쇄 ① 표지 222개가 빠짐·중복 없이 한 번씩", len(allm_) == 222 and len(set(allm_)) == 222, json.dumps({"n": len(allm_), "uniq": len(set(allm_))}))
            hdr_ = ["HDRMARK" in t for t in pt_]
            num_ = [bool(re.search(r"(?<![0-9M])" + str(k + 1) + r"(?![0-9])", re.sub(r"M\d{3}", "", t))) for k, t in enumerate(pt_)]
            check("다단 인쇄 ③ PDF 쪽마다 머리말 글(HDRMARK)과 쪽 번호가 있음", all(hdr_) and all(num_), json.dumps({"hdr": hdr_, "num": num_}))
            check("다단 인쇄 ④ 글 상자 개체의 글(OBJMARK)이 PDF 1쪽에 있음", "OBJMARK" in pt_[0], json.dumps({"where": [k + 1 for k, t in enumerate(pt_) if "OBJMARK" in t]}))
        prm_ = next((json.loads(l.rsplit("PRMSCREEN=", 1)[1]) for l in lines if "PRMSCREEN=" in l), None)
        sm_, rm_, _ = call("POST", "/api/export/pgprm?pdf=1&via=chrome")
        mt_ = None
        if sm_ == 200 and (rm_ or {}).get("url"):
            with urllib.request.urlopen(B + rm_["url"], timeout=60) as rr:
                mt_ = pdf_page_texts(rr.read())
        if prm_ is None or mt_ is None:
            check("다단 인쇄(부분 복제) ④ 화면 표지·Chrome PDF 를 읽음", False, json.dumps({"screen": prm_ is not None, "st": sm_, "pdf": mt_ is not None}))
        else:
            mper_ = [sorted(set(re.findall(r"K\d{2}", t))) for t in mt_]
            mall_ = [m for p in mper_ for m in p]
            fnp_ = {k: [i + 1 for i, t in enumerate(mt_) if k in t] for k in ("FNA", "FNB", "OBJA", "OBJB", "앞각주말", "뒤각주말")}
            NOTES.append(f"다단 인쇄(블록 많음): 화면 {prm_['pages']}쪽 · Chrome PDF {len(mt_)}쪽 · 쪽별 표지 {[len(p) for p in mper_]} · {json.dumps(fnp_, ensure_ascii=False)}")
            check("다단 인쇄(부분 복제) ④ Chrome PDF 쪽 수 = 화면 쪽 수 · 쪽마다 든 문단 표지(K01~K48)가 화면과 같음 · 48개가 한 번씩",
                  len(mt_) == prm_["pages"] and mper_ == prm_["per"] and len(mall_) == 48 and len(set(mall_)) == 48,
                  json.dumps({"screen": prm_["pages"], "pdf": len(mt_), "scr": [len(p) for p in prm_["per"]], "pdfper": [len(p) for p in mper_], "n": len(mall_)}, ensure_ascii=False))
            check("다단 인쇄(부분 복제) ④ 각주 글·글 상자가 PDF 의 그 쪽에 한 번씩(FNA = 앞각주말의 쪽 · FNB = 뒤각주말의 쪽 · OBJA 1쪽 · OBJB 한 쪽)",
                  len(fnp_["FNA"]) == 1 and fnp_["FNA"] == fnp_["앞각주말"] and len(fnp_["FNB"]) == 1 and fnp_["FNB"] == fnp_["뒤각주말"] and fnp_["OBJA"] == [1] and len(fnp_["OBJB"]) == 1, json.dumps(fnp_, ensure_ascii=False))
        ctb_ = next((json.loads(l.rsplit("CTBSCREEN=", 1)[1]) for l in lines if "CTBSCREEN=" in l), None)
        sc2_, rc2_, _ = call("POST", "/api/export/pgctb2?pdf=1&via=chrome")
        ct_ = None
        if sc2_ == 200 and (rc2_ or {}).get("url"):
            with urllib.request.urlopen(B + rc2_["url"], timeout=60) as rr:
                ct_ = pdf_page_texts(rr.read())
        if ctb_ is None or ct_ is None:
            check("다단 표 ⑦ 화면 표지·Chrome PDF 를 읽음", False, json.dumps({"screen": ctb_ is not None, "st": sc2_, "pdf": ct_ is not None}))
        else:
            cper_ = [sorted(set(re.findall(r"R\d{2}a|TBA|TBZ", t))) for t in ct_]
            call_ = [m for p in cper_ for m in p]
            NOTES.append(f"다단 표: 화면 {ctb_['pages']}쪽(옮겨 그린 행 {ctb_['cr']}) · Chrome PDF {len(ct_)}쪽 · 쪽별 표지 {[len(p) for p in cper_]}")
            check("다단 표 ⑦ Chrome PDF 쪽 수 = 화면 쪽 수 · 쪽마다 든 행 표지(R01a~R60a · TBA · TBZ)가 화면과 같음 · 62개가 한 번씩",
                  len(ct_) == ctb_["pages"] and cper_ == ctb_["per"] and len(call_) == 62 and len(set(call_)) == 62,
                  json.dumps({"screen": ctb_["pages"], "pdf": len(ct_), "scr": [len(p) for p in ctb_["per"]], "pdfper": [len(p) for p in cper_], "n": len(call_)}, ensure_ascii=False))
        bal_ = next((json.loads(l.rsplit("BALSCREEN=", 1)[1]) for l in lines if "BALSCREEN=" in l), None)
        sb2_, rb2_, _ = call("POST", "/api/export/pgbal2?pdf=1&via=chrome")
        bt_ = None
        if sb2_ == 200 and (rb2_ or {}).get("url"):
            with urllib.request.urlopen(B + rb2_["url"], timeout=60) as rr:
                bt_ = pdf_page_texts(rr.read())
        if bal_ is None or bt_ is None:
            check("단 균형 ⑥ 화면 표지·Chrome PDF 를 읽음", False, json.dumps({"screen": bal_ is not None, "st": sb2_, "pdf": bt_ is not None}))
        else:
            bper_ = [sorted(set(re.findall(r"B\d{2}|BTT|BZZ", t))) for t in bt_]
            ball_ = [m for p in bper_ for m in p]
            NOTES.append(f"단 균형: 화면 {bal_['pages']}쪽 · Chrome PDF {len(bt_)}쪽 · 쪽별 표지 {[len(p) for p in bper_]}")
            check("단 균형 ⑥ Chrome PDF 쪽 수 = 화면 쪽 수 · 쪽마다 든 표지(B01~B12 · BTT · BZZ)가 화면과 같음 · 14개가 한 번씩",
                  len(bt_) == bal_["pages"] and bper_ == bal_["per"] and len(ball_) == 14 and len(set(ball_)) == 14,
                  json.dumps({"screen": bal_["pages"], "pdf": len(bt_), "scr": bal_["per"], "pdfper": bper_}, ensure_ascii=False)[:500])
        cth_ = next((json.loads(l.rsplit("CTHSCREEN=", 1)[1]) for l in lines if "CTHSCREEN=" in l), None)
        sh2_, rh2_, _ = call("POST", "/api/export/pgcth2?pdf=1&via=chrome")
        ht_ = None
        if sh2_ == 200 and (rh2_ or {}).get("url"):
            with urllib.request.urlopen(B + rh2_["url"], timeout=60) as rr:
                ht_ = pdf_page_texts(rr.read())
        if cth_ is None or ht_ is None:
            check("다단 표 머리글 ⑥ 화면 표지·Chrome PDF 를 읽음", False, json.dumps({"screen": cth_ is not None, "st": sh2_, "pdf": ht_ is not None}))
        else:
            hper_ = [sorted(set(re.findall(r"R\d{2}a", t))) for t in ht_]
            hcnt_ = [t.count("HDXa") for t in ht_]
            NOTES.append(f"다단 표 머리글: 화면 {cth_['pages']}쪽(사본 {cth_['reps']}) · 쪽별 머리글 {cth_['hd']} · Chrome PDF {len(ht_)}쪽 · 쪽별 머리글 {hcnt_}")
            check("다단 표 머리글 ⑥ Chrome PDF 쪽 수 = 화면 쪽 수 · 머리글 글(HDXa)이 조각 수만큼(쪽별 개수 = 화면 · 합 = 사본 + 1) · 쪽별 행 표지 = 화면",
                  len(ht_) == cth_["pages"] and hcnt_ == cth_["hd"] and sum(hcnt_) == cth_["reps"] + 1 and hper_ == cth_["per"],
                  json.dumps({"screen": cth_["pages"], "pdf": len(ht_), "hd": cth_["hd"], "pdfhd": hcnt_, "reps": cth_["reps"], "rows": [len(p) for p in hper_]}, ensure_ascii=False))
        sx2_, rx2_, _ = call("POST", "/api/export/pgcth2")
        if sx2_ == 200 and (rx2_ or {}).get("url"):
            import io
            import zipfile
            with urllib.request.urlopen(B + rx2_["url"], timeout=60) as rr:
                hx_ = zipfile.ZipFile(io.BytesIO(rr.read())).read("word/document.xml").decode("utf-8")
            check("다단 표 머리글 ⑦ DOCX 에는 사본이 없다 - 머리글 행 1번(HDXa 한 번 · w:tblHeader 한 번) · 표 행 61 · 조각 흔적 없음",
                  hx_.count("HDXa") == 1 and hx_.count("<w:tblHeader") == 1 and hx_.count("<w:tr>") + hx_.count("<w:tr ") == 61 and "headrep" not in hx_,
                  json.dumps({"hd": hx_.count("HDXa"), "tblHeader": hx_.count("<w:tblHeader"), "tr": hx_.count("<w:tr>") + hx_.count("<w:tr ")}))
        else:
            check("다단 표 머리글 ⑦ DOCX 내보내기 200", False, (sx2_, rx2_))
        sl_, rl_, _ = call("POST", "/api/export/pgcln3")
        if sl_ == 200 and (rl_ or {}).get("url"):
            import io
            import zipfile
            with urllib.request.urlopen(B + rl_["url"], timeout=60) as rr:
                lraw_ = rr.read()
            lx_ = zipfile.ZipFile(io.BytesIO(lraw_)).read("word/document.xml").decode("utf-8")
            cols_ = re.findall(r"<w:cols[^>]*>", lx_)
            sep_ = [c for c in cols_ if 'w:sep="1"' in c]
            check("단 구분선 ⑥ DOCX - line 을 켠 구역(2단)에만 w:sep=\"1\"(구역 3개 · w:sep 은 w:num=\"2\" 인 구역 하나 · 1단 구역은 w:cols 없음)",
                  lx_.count("<w:sectPr") == 3 and len(sep_) == 1 and 'w:num="2"' in sep_[0] and lx_.count('w:sep=') == 1, json.dumps({"sect": lx_.count("<w:sectPr"), "cols": cols_}, ensure_ascii=False))
            import import_docx
            back_, _, warn_ = import_docx.read(lraw_, doc_id="clnback")
            bks_ = [b for b in back_["blocks"] if b.get("type") == "break" and b.get("kind") == "section"]
            lines_ = [(b.get("columns") or {}).get("count") for b in bks_ if (b.get("columns") or {}).get("line") is True]
            other_ = [b.get("columns") for b in bks_ if (b.get("columns") or {}).get("line") is not True]
            check("단 구분선 ⑥ 그 DOCX 를 다시 가져오면 2단 구역의 columns.line = true(왕복) · 다른 구역에는 line 없음 · 문서 page.columns 에 line 없음",
                  lines_ == [2] and all(not (c or {}).get("line") for c in other_) and not ((back_.get("page") or {}).get("columns") or {}).get("line"),
                  json.dumps({"breaks": [b.get("columns") for b in bks_], "page": (back_.get("page") or {}).get("columns"), "warn": warn_}, ensure_ascii=False)[:400])
        else:
            check("단 구분선 ⑥ DOCX 내보내기 200", False, (sl_, rl_))
        sf_, rf_, _ = call("POST", "/api/export/pgcsf?pdf=1&via=chrome")
        ft2_ = None
        if sf_ == 200 and (rf_ or {}).get("url"):
            with urllib.request.urlopen(B + rf_["url"], timeout=60) as rr:
                ft2_ = pdf_page_texts(rr.read())
        if ft2_ is None:
            check("다단 인쇄 ② 다단 + 각주 문서의 Chrome PDF 를 읽음", False, (sf_, rf_))
        else:
            w_ = lambda key: [k + 1 for k, t in enumerate(ft2_) if key in t]  # noqa: E731
            hw_, hn_, tw_, tn_ = w_("머리낱말"), w_("머리쪽각주글"), w_("꼬리낱말"), w_("꼬리쪽각주글")
            NOTES.append(f"다단 각주 인쇄: PDF {len(ft2_)}쪽 · 머리 낱말 {hw_} 각주 {hn_} · 꼬리 낱말 {tw_} 각주 {tn_}")
            check("다단 인쇄 ② 각주 글이 PDF 의 그 쪽(참조가 있는 쪽)에 있음 - 문서 끝에 몰리지 않음(머리 각주 = 1쪽 · 꼬리 각주 = 꼬리 낱말의 쪽)",
                  len(hw_) == 1 and hn_ == hw_ and hw_ == [1] and len(tw_) == 1 and tn_ == tw_ and len(ft2_) >= 2, json.dumps({"pages": len(ft2_), "hw": hw_, "hn": hn_, "tw": tw_, "tn": tn_}))
        # 쪽 나눔 - 서버 Chrome PDF 쪽 수 vs 화면 쪽 수(±1 이면 통과, 다르면 수치를 남긴다)
        scr = next((int(l.rsplit("screenPages=", 1)[1].split()[0]) for l in lines if "screenPages=" in l), None)
        st_, r_, _ = call("POST", "/api/export/pgflow?pdf=1&via=chrome")
        pdfb_ = b""
        if st_ == 200 and r_.get("url"):
            with urllib.request.urlopen(B + r_["url"], timeout=60) as rr:
                pdfb_ = rr.read()
        npdf = pdf_count(pdfb_)
        NOTES.append(f"쪽 나눔: 화면 {scr}쪽 · Chrome PDF {npdf}쪽")
        for tag, key, did in (("다단", "colScreenPages=", col_id), ("각주·도형", "SCREEN_PAGES=", fn_id)):  # 서버 Chrome PDF 쪽 수 = 화면 쪽 수(±1)
            sc_ = next((int(l.rsplit(key, 1)[1].split()[0]) for l in lines if key in l), None)
            s2_, r2_, _ = call("POST", f"/api/export/{did}?pdf=1&via=chrome")
            pb_ = b""
            if s2_ == 200 and r2_.get("url"):
                with urllib.request.urlopen(B + r2_["url"], timeout=60) as rr:
                    pb_ = rr.read()
            np_ = pdf_count(pb_)
            NOTES.append(f"{tag}: 화면 {sc_}쪽 · Chrome PDF {np_}쪽")
            ok_ = sc_ is not None and np_ > 0 and abs(np_ - sc_) <= 1
            check(f"{tag} - Chrome PDF 쪽 수 = 화면 쪽 수 ±1", ok_, json.dumps({"screen": sc_, "pdf": np_, "st": s2_}, ensure_ascii=False))
            if tag == "각주·도형":  # 1단 문서도 쪽 사본 방식(2889d3f) - 각주 글은 참조가 있는 쪽에(문서 끝에 몰리지 않는다) · 글 상자는 제 쪽에
                tx_ = pdf_page_texts(pb_) or []
                op_ = next((int(l.rsplit("objPage=", 1)[1].split()[0]) for l in lines if "objPage=" in l), None)
                fp_ = next((int(l.rsplit("fnPage=", 1)[1].split()[0]) for l in lines if "fnPage=" in l), None)
                fnw_, obw_ = [k for k, t in enumerate(tx_) if "인쇄각주" in t], [k for k, t in enumerate(tx_) if "O1Z" in t]
                NOTES.append(f"1단 각주·글 상자 인쇄: PDF {len(tx_)}쪽 · 각주 글 {fnw_}(화면 참조 {fp_}) · 글 상자 {obw_}(화면 {op_}) - 쪽 번호는 0부터")
                check("1단 인쇄 - Chrome PDF 쪽 수 = 화면 쪽 수(같음) · 각주 글이 참조와 같은 쪽에 한 번 · 글 상자(O1Z)가 화면의 그 쪽에 한 번",
                      len(tx_) == sc_ and fp_ is not None and fnw_ == [fp_] and op_ is not None and obw_ == [op_], json.dumps({"screen": sc_, "pdf": len(tx_), "fn": fnw_, "fnPage": fp_, "obj": obw_, "objPage": op_}))
        check("쪽 나눔 ⑫ Chrome PDF 쪽 수 = 화면 쪽 수 ±1", scr is not None and npdf > 0 and abs(npdf - scr) <= 1, json.dumps({"screen": scr, "pdf": npdf, "st": st_}, ensure_ascii=False))
        for l in lines:
            print("  ", l[:700])
            if l.startswith("FAIL"):
                FAILS.append("화면: " + l[5:80])
        # 4. 내보내기 API - DOCX 내려받기 · 이름 · 가로·머리말 구조 · PDF · 슬라이드 내보내기 그대로
        import zipfile, io  # noqa: E401
        st, r, _ = call("POST", f"/api/export/{pid}")
        data = b""
        if st == 200 and r.get("url"):
            with urllib.request.urlopen(B + r["url"], timeout=30) as rr:
                data = rr.read()
        title = deck_file(ws_on, pid).get("title")
        xml = zipfile.ZipFile(io.BytesIO(data)).read("word/document.xml").decode("utf-8") if data[:2] == b"PK" else ""
        check("4 내보내기 API - POST /api/export/<페이지> 200 · /out/ 내려받기 · 이름 = 제목.docx · document.xml 에 가로(orient)·headerReference",
              st == 200 and data[:2] == b"PK" and r.get("name") == f"{title}.docx" and 'w:orient="landscape"' in xml and "headerReference" in xml,
              json.dumps({"st": st, "r": r, "bytes": len(data), "orient": 'w:orient="landscape"' in xml, "head": "headerReference" in xml}, ensure_ascii=False)[:400])
        st, r, _ = call("POST", f"/api/export/{pid}?pdf=1")
        if officeutil.office_ok():
            check("4 내보내기 API ?pdf=1 - Word 있으면 200 method word · 없으면 501 needPrint", (st == 200 and r.get("method") == "word" and str(r.get("url", "")).split("?")[0].endswith(".pdf")) or (st == 501 and r.get("needPrint")), json.dumps({"st": st, "r": r}, ensure_ascii=False)[:300])
        else:  # NO_OFFICE - 서버도 Word 를 띄우지 않고 Chrome 인쇄 길로(67a80d6 · DR-P26)
            check("4 내보내기 API ?pdf=1(NO_OFFICE) - Word 대신 200 method chrome · PDF 파일(67a80d6)", st == 200 and r.get("method") == "chrome" and str(r.get("url", "")).split("?")[0].endswith(".pdf"), json.dumps({"st": st, "r": r}, ensure_ascii=False)[:300])
        NOTES.append(f"PDF 내보내기 응답 {st} · {json.dumps(r, ensure_ascii=False)[:160]}")
        # 토큰 글꼴이 DOCX styles.xml 에 - 제목(heading → title) 의 rFonts latin·ea
        try:
            with urllib.request.urlopen(B + "/studio/tokens.json", timeout=10) as rr:
                tok = json.loads(rr.read())
        except Exception:  # noqa: BLE001
            tok = {}
        hd = (tok.get("fonts") or {}).get("heading") or {}
        styles = zipfile.ZipFile(io.BytesIO(data)).read("word/styles.xml").decode("utf-8") if data[:2] == b"PK" else ""
        lat, ea = hd.get("latin") or hd.get("ea"), hd.get("ea") or hd.get("latin")
        check("4 DOCX styles.xml 의 글꼴 = 작업 공간 토큰 heading 의 latin·ea", bool(lat) and f'w:ascii="{lat}"' in styles and f'w:eastAsia="{ea}"' in styles,
              json.dumps({"heading": hd, "has_ascii": bool(lat) and f'w:ascii="{lat}"' in styles, "has_ea": bool(ea) and f'w:eastAsia="{ea}"' in styles}, ensure_ascii=False)[:300])
        # Chrome 인쇄 PDF(?via=chrome) - method chrome · PDF 파일 · 남는 Chrome 없음(시험 전에 있던 것은 그대로)
        def chromes():
            if os.name != "nt":
                return set()
            out = subprocess.run(["tasklist", "/FI", "IMAGENAME eq chrome.exe", "/FO", "CSV", "/NH"], capture_output=True, text=True, encoding="utf-8", errors="replace").stdout
            return {l.split(",")[1].strip('"') for l in out.splitlines() if l.startswith('"chrome')}
        before = chromes()
        st, r, _ = call("POST", f"/api/export/{pid}?pdf=1&via=chrome")
        pdfb = b""
        if st == 200 and r.get("url"):
            with urllib.request.urlopen(B + r["url"], timeout=60) as rr:
                pdfb = rr.read()
        # "남는 Chrome" = 끝내 죽지 않는 것. 주 프로세스가 끝난 뒤 자식(gpu·crashpad·utility)이 수백 ms 남을 수 있어(PG-122 ①)
        # 응답 직후 한 번이 아니라 5초 안에 0 이 되는지 본다(0.25초마다 · 5초 뒤에도 남으면 FAIL)
        t_ = time.time(); left = chromes() - before
        while left and time.time() - t_ < 5:
            time.sleep(0.25); left = chromes() - before
        gone_s = round(time.time() - t_, 2)
        pages = pdfb.count(b"/Type /Page") - pdfb.count(b"/Type /Pages") if pdfb else 0
        check("4 내보내기 API ?pdf=1&via=chrome - 200 method chrome · PDF 파일 · 남는 Chrome 없음(5초 안에 0)",
              st == 200 and r.get("method") == "chrome" and pdfb[:5] == b"%PDF-" and not left, json.dumps({"st": st, "r": r, "bytes": len(pdfb), "left": sorted(left), "zero_after_s": gone_s}, ensure_ascii=False)[:400])
        NOTES.append(f"Chrome PDF: 새 chrome.exe 가 0 이 되기까지 {gone_s}초")
        NOTES.append(f"Chrome PDF: {len(pdfb)} 바이트 · 쪽 표시 {pages}개 · 응답 pages={r.get('pages')}")
        st, r, _ = call("POST", f"/api/export/{pid}?pdf=1")
        check("4 내보내기 API ?pdf=1(via 없음) - Word 가 있으면 그대로 method word", st == 200 and r.get("method") in ("word", "chrome"), json.dumps({"st": st, "r": r}, ensure_ascii=False)[:300])
        NOTES.append(f"via 없는 PDF 방법 = {r.get('method')}")
        st, r, _ = call("POST", "/api/export/pgsheet")
        check("4 시트 내보내기는 그대로(xlsx)", st == 200 and str(r.get("url", "")).split("?")[0].endswith(".xlsx"), json.dumps({"st": st, "r": r}, ensure_ascii=False)[:300])
        # 표 문서를 Word 로 열어 표 수·행·열(Word 가 없거나 사용자가 띄워 두었으면 관찰만)
        st, r, _ = call("POST", f"/api/export/{tbl_id}")
        if st == 200 and r.get("url"):
            with tmpfiles.temp_dir("nx-pgtbl-") as d:
                f = Path(d) / "t.docx"
                with urllib.request.urlopen(B + r["url"], timeout=30) as rr:
                    f.write_bytes(rr.read())
                pw = __import__("shutil").which("pwsh") or __import__("shutil").which("powershell")
                if pw:
                    w = docx_open(pw, f, 180)
                    j = json.loads((w.stdout.strip().splitlines() or ["{}"])[-1] or "{}")
                    if w.returncode == 99:
                        NOTES.append(f"표 문서 Word 열기 - 판정 불가: {j.get('skip')}")
                    else:
                        tb = next((b for b in deck_file(ws_on, tbl_id)["blocks"] if b.get("type") == "table"), {})
                        check(f"4 표 문서 DOCX 를 Word 로 열면 표 {1 if tb else 0}개", w.returncode == 0 and j.get("tables") == (1 if tb else 0), json.dumps(j, ensure_ascii=False)[:300])
        # 서식 문서 DOCX - f1 문단의 pPr 에 spacing line=480(pStyle·numPr 뒤 · ind·jc 앞) · hyperlink 는 링크를 풀었으므로 없음 · 합친 표 gridSpan·vMerge · Word 로 열림
        import re as _re
        st, r, _ = call("POST", "/api/export/pgfmt")
        fx = b""
        if st == 200 and r.get("url"):
            with urllib.request.urlopen(B + r["url"], timeout=30) as rr:
                fx = rr.read()
        dx = zipfile.ZipFile(io.BytesIO(fx)).read("word/document.xml").decode("utf-8") if fx[:2] == b"PK" else ""
        ppr = next((m.group(1) for m in _re.finditer(r"<w:p>(?:<w:pPr>(.*?)</w:pPr>)?(?:(?!</w:p>).)*?첫 (?:(?!</w:p>).)*?</w:p>", dx)), "") or ""
        order = _re.findall(r"<w:(pStyle|numPr|spacing|ind|jc)\b", ppr)
        sp_ok = 'w:line="480"' in ppr and order.index("spacing") > max([order.index(x) for x in ("pStyle", "numPr") if x in order] or [-1]) and order.index("spacing") < min([order.index(x) for x in ("ind", "jc") if x in order] or [99])
        check("4 DOCX 줄 간격 2 - 그 문단 pPr 에 spacing line=480(pStyle·numPr 뒤, ind·jc 앞)", st == 200 and sp_ok, json.dumps({"st": st, "pPr": ppr[:300], "order": order}, ensure_ascii=False))
        shp = next((m.group(0) for m in _re.finditer(r"<w:p>(?:(?!</w:p>).)*?셋째 문단(?:(?!</w:p>).)*?</w:p>", dx)), "")
        check("4 DOCX 문단 음영 - '셋째 문단' pPr 에 w:shd fill E6E6E6", 'w:fill="E6E6E6"' in shp and "<w:shd" in shp.split("</w:pPr>")[0], shp[:300])
        check("4 DOCX 윗주 - document.xml 에 w:ruby 1개(본문 '끝' 위 'S')", dx.count("<w:ruby>") == 1, f"w:ruby {dx.count('<w:ruby>')}개")
        if pw_ := (__import__("shutil").which("pwsh") or __import__("shutil").which("powershell")):
            with tmpfiles.temp_dir("nx-pgfmt-") as d:
                f = Path(d) / "f.docx"; f.write_bytes(fx)
                w = docx_open(pw_, f, 180)
                j = json.loads((w.stdout.strip().splitlines() or ["{}"])[-1] or "{}")
                if w.returncode != 99:
                    check("4 서식 문서(줄 간격·고정폭·윗주) DOCX 를 Word 로 - 경고 없이 열림", w.returncode == 0 and j.get("ok"), json.dumps(j, ensure_ascii=False)[:300])
        st, r, _ = call("POST", "/api/export/pgmrg")
        mx = b""
        if st == 200 and r.get("url"):
            with urllib.request.urlopen(B + r["url"], timeout=30) as rr:
                mx = rr.read()
        mdx = zipfile.ZipFile(io.BytesIO(mx)).read("word/document.xml").decode("utf-8") if mx[:2] == b"PK" else ""
        check("4 합친 표 DOCX - gridSpan 2 · vMerge(restart + 이어짐)", 'w:gridSpan w:val="2"' in mdx and 'w:vMerge w:val="restart"' in mdx and "<w:vMerge/>" in mdx,
              json.dumps({"gridSpan": 'w:gridSpan w:val="2"' in mdx, "restart": 'w:vMerge w:val="restart"' in mdx, "cont": "<w:vMerge/>" in mdx}, ensure_ascii=False))
        tb_ = (_re.search(r"<w:tblBorders>(.*?)</w:tblBorders>", mdx) or [None, ""])[1] if mdx else ""
        check("4 배치용 표(inner-v) DOCX - tblBorders 에 insideV 만 single · 나머지 none(Word 가 nil 을 정의 안 됨으로 읽음) · 머리 행 회색 칠 없음",
              'w:insideV w:val="single"' in tb_ and all(f'<w:{x} w:val="none"' in tb_ for x in ("top", "left", "bottom", "right", "insideH")) and 'w:fill="F0F0F0"' not in mdx, tb_[:400])
        pw_ = __import__("shutil").which("pwsh") or __import__("shutil").which("powershell")
        if pw_ and mx[:2] == b"PK":
            with tmpfiles.temp_dir("nx-pgmrg-") as d:
                f = Path(d) / "m.docx"; f.write_bytes(mx)
                w = docx_open(pw_, f, 180)
                j = json.loads((w.stdout.strip().splitlines() or ["{}"])[-1] or "{}")
                if w.returncode == 99:
                    NOTES.append(f"합친 표 Word 열기 - 판정 불가: {j.get('skip')}")
                else:
                    check("4 합친 표 DOCX 를 Word 로 - 경고 없이 열림 · 표 1", w.returncode == 0 and j.get("ok") and j.get("tables") == 1, json.dumps(j, ensure_ascii=False)[:300])
            # 테두리 없음(none)으로 바꿔 다시 내보내 Word 에서 선이 하나도 없는지
            dm = deck_file(ws_on, "pgmrg"); vm = None
            for b_ in dm.get("blocks") or []:
                if b_.get("id") == "mt":
                    b_["border"] = "none"
            st_, r_, _ = call("PUT", "/api/deck/pgmrg", dm)
            st, r, _ = call("POST", "/api/export/pgmrg")
            nx = b""
            if st == 200 and r.get("url"):
                with urllib.request.urlopen(B + r["url"], timeout=30) as rr:
                    nx = rr.read()
            ndx = zipfile.ZipFile(io.BytesIO(nx)).read("word/document.xml").decode("utf-8") if nx[:2] == b"PK" else ""
            tn = (_re.search(r"<w:tblBorders>(.*?)</w:tblBorders>", ndx) or [None, ""])[1]
            check("4 배치용 표(none) DOCX - tblBorders 여섯 개 모두 none", st_ == 200 and tn.count('w:val="none"') == 6 and "single" not in tn, tn[:400])
            with tmpfiles.temp_dir("nx-pgnob-") as d:
                f = Path(d) / "n.docx"; f.write_bytes(nx)
                w = docx_open(pw_, f, 180)
                j = json.loads((w.stdout.strip().splitlines() or ["{}"])[-1] or "{}")
                if w.returncode == 99:
                    NOTES.append(f"배치용 표 Word 열기 - 판정 불가: {j.get('skip')}")
                else:
                    check("4 배치용 표(none)·합친 칸 DOCX 를 Word 로 - 경고 없이 열림(선 종류 판정은 합치지 않은 표로 pageword 에서)", w.returncode == 0 and j.get("ok"), json.dumps(j, ensure_ascii=False)[:300])
        gd = deck_file(ws_on, gl_id)
        gn = sum(1 for b_ in gd.get("blocks") or [] if b_.get("type") == "table")
        st, r, _ = call("POST", f"/api/export/{gl_id}")
        gx = b""
        if st == 200 and r.get("url"):
            with urllib.request.urlopen(B + r["url"], timeout=60) as rr:
                gx = rr.read()
        gdx = zipfile.ZipFile(io.BytesIO(gx)).read("word/document.xml").decode("utf-8") if gx[:2] == b"PK" else ""
        gbs = _re.findall(r"<w:tblBorders>(.*?)</w:tblBorders>", gdx)
        check("낱말 풀이 DOCX - 표 수 = 문서의 표 수(2개 이상) · 표마다 테두리 6개 모두 none", gn >= 2 and gdx.count("<w:tbl>") == gn and len(gbs) == gn and all(x.count('w:val="none"') == 6 and "single" not in x for x in gbs),
              json.dumps({"st": st, "doc": gn, "tbl": gdx.count("<w:tbl>"), "borders": len(gbs), "bad": [x[:160] for x in gbs if x.count('w:val="none"') != 6][:2]}, ensure_ascii=False))
        if pw_ and gx[:2] == b"PK":
            with tmpfiles.temp_dir("nx-pggl-") as d:
                f = Path(d) / "g.docx"; f.write_bytes(gx)
                w = docx_open(pw_, f, 240)
                j = json.loads((w.stdout.strip().splitlines() or ["{}"])[-1] or "{}")
                if w.returncode == 99:
                    NOTES.append(f"낱말 풀이 Word 열기 - 판정 불가: {j.get('skip')}")
                else:
                    check("낱말 풀이 DOCX 를 Word 로 - 경고 없이 열림 · 표 수 같음 · 2쪽 이상", w.returncode == 0 and j.get("ok") and j.get("tables") == gn and (j.get("pages") or 0) >= 2, json.dumps({**j, "want": gn}, ensure_ascii=False)[:400])
        # 가져오기 API(켠 작업 공간) - 그림 든 문서(앞에서 내보낸 pid)를 다시 가져와 그림이 assets/images/<id>-import-*.png 로
        st, r, _ = call("POST", f"/api/export/{pid}")
        src = b""
        if st == 200 and r.get("url"):
            with urllib.request.urlopen(B + r["url"], timeout=30) as rr:
                src = rr.read()
        import base64 as _b64
        st, r, _ = call("POST", "/api/decks", {"action": "import", "name": "그림 문서.docx", "data": _b64.b64encode(src).decode()})
        iid = (r or {}).get("id") or ""
        imgs = sorted(p_.name for p_ in (ws_on / "assets" / "images").glob(f"{iid}-import-*")) if iid else []
        f_ = deck_file(ws_on, iid) if iid and (ws_on / "decks" / f"{iid}.json").is_file() else {}
        check("가져오기 API - 켠 작업 공간 200 · kind page · blocks · warnings 키 · 그림이 assets/images/<id>-import-* 로",
              st == 200 and f_.get("kind") == "page" and f_.get("blocks") and "warnings" in (r or {}) and imgs and all(b.get("src", "").startswith("assets/images/") for b in f_["blocks"] if b.get("type") == "image"),
              json.dumps({"st": st, "r": {k: (r or {}).get(k) for k in ("id", "kind", "warnings", "error")}, "imgs": imgs}, ensure_ascii=False)[:400])
        if iid:
            l3, _ = scenario([{"url": f"/studio/page.html?deck={iid}", "wait": 3000, "steps": [step("가져온 문서 - page.html 에서 그림이 보임(naturalWidth > 0)",
                "await until(async()=>[...document.querySelectorAll('#ed img')].every(i=>i.complete),5000);const im=[...document.querySelectorAll('#ed img')];return im.length>0&&im.every(i=>i.naturalWidth>0) || JSON.stringify(im.map(i=>[i.src,i.naturalWidth]));")]}])
            for l in l3:
                print("  ", l[:600])
                if l.startswith("FAIL"):
                    FAILS.append("화면: " + l[5:80])
        st, r, _ = call("POST", "/api/export/pgsheet")
        xb = b""
        if st == 200 and r.get("url"):
            with urllib.request.urlopen(B + r["url"], timeout=30) as rr:
                xb = rr.read()
        st, r, _ = call("POST", "/api/decks", {"action": "import", "name": "시트.xlsx", "data": _b64.b64encode(xb).decode()})
        xid = (r or {}).get("id") or ""
        check("가져오기 API - .xlsx 는 그대로 시트 문서", st == 200 and xid and deck_file(ws_on, xid).get("kind") == "sheet", json.dumps({"st": st, "r": r}, ensure_ascii=False)[:300])
        import io as _io, zipfile as _zf  # noqa: E401
        fake = _io.BytesIO()
        with _zf.ZipFile(fake, "w") as z_:
            z_.writestr("hello.txt", "docx 아님")
        st, r, _ = call("POST", "/api/decks", {"action": "import", "name": "가짜.docx", "data": _b64.b64encode(fake.getvalue()).decode()})
        check("가져오기 API - docx 가 아닌 zip 을 .docx 이름으로 올리면 400", st == 400, json.dumps({"st": st, "r": r}, ensure_ascii=False)[:300])
        # 시작용 내용 · PowerPoint 가져오기(47ab604)
        st, lst, _ = call("GET", "/api/starters")
        names = [x.get("name") for x in lst] if isinstance(lst, list) else []
        check("시작용 내용 API - GET /api/starters 목록(name·label·slides) · consulting 있음", st == 200 and "consulting" in names and all({"name", "label", "slides"} <= set(x) for x in lst),
              json.dumps({"st": st, "names": names}, ensure_ascii=False)[:300])
        st, r, _ = call("POST", "/api/decks", {"action": "create", "title": "시작용 API", "starter": "consulting"})
        sid = (r or {}).get("id")
        sd = deck_file(ws_on, sid) if st == 200 and sid else {}
        want = next((x.get("slides") for x in lst if x.get("name") == "consulting"), None) if names else None
        check("시작용 내용으로 만들기 - 여러 장 덱(목록의 장 수와 같음) · content/<id>.json 원본 생김", st == 200 and len(sd.get("slides") or []) >= 2 and len(sd.get("slides") or []) == want and (ws_on / "content" / f"{sid}.json").is_file(),
              json.dumps({"st": st, "id": sid, "slides": len(sd.get("slides") or []), "want": want, "content": (ws_on / "content" / f"{sid}.json").is_file() if sid else None}, ensure_ascii=False))
        st, r, _ = call("POST", "/api/decks", {"action": "create", "title": "없는 것", "starter": "없는시작용"})
        check("시작용 내용 - 없는 이름은 400", st == 400, json.dumps({"st": st, "r": r}, ensure_ascii=False)[:200])
        if sid:
            def _post(url, body, t=300):
                rq_ = urllib.request.Request(B + url, data=json.dumps(body, ensure_ascii=False).encode(), method="POST", headers={"Content-Type": "application/json"})
                try:
                    with urllib.request.urlopen(rq_, timeout=t) as rr_:
                        return rr_.status, json.loads(rr_.read() or b"{}")
                except urllib.error.HTTPError as e_:
                    return e_.code, json.loads(e_.read() or b"{}")
            s1, ex = _post(f"/api/export/{sid}", {})
            pdata = Path(ex["path"]).read_bytes() if s1 == 200 and ex.get("path") else b""
            s2, im = _post("/api/decks", {"action": "import", "name": "가져온 발표.pptx", "data": _b64.b64encode(pdata).decode()}) if pdata else (0, {})
            idd = deck_file(ws_on, im["id"]) if s2 == 200 and im.get("id") else {}
            check("PowerPoint 가져오기 API - 내보낸 .pptx 를 가져오면 새 슬라이드 덱 · 장 수 같음", s2 == 200 and not idd.get("kind") and len(idd.get("slides") or []) == len(sd.get("slides") or []),
                  json.dumps({"export": s1, "import": s2, "r": {k: im.get(k) for k in ("id", "title", "kind", "error")}, "n": len(idd.get("slides") or []), "want": len(sd.get("slides") or [])}, ensure_ascii=False)[:400])
        st, r, _ = call("POST", "/api/decks", {"action": "import", "name": "x.pptx", "data": _b64.b64encode(b"not a zip").decode()})
        check("PowerPoint 가져오기 - zip 이 아니면 400", st == 400, json.dumps({"st": st, "r": r}, ensure_ascii=False)[:200])
        l4, _ = scenario([{"url": "/studio/index.html#pgslide", "wait": 2500, "steps": import_ui_steps(_b64.b64encode(IMPORT_DOCX[0]).decode())}])
        for l in l4:
            print("  ", l[:600])
            if l.startswith("FAIL"):
                FAILS.append("화면: " + l[5:80])
        _, dl, _ = call("GET", "/api/decks")
        got = [x for x in (dl if isinstance(dl, list) else []) if x.get("kind") == "page" and "가져오기" in str(x.get("title", "")) and x.get("id") != iid]
        txt_ok = any("가져온 글" in json.dumps(deck_file(ws_on, x["id"]).get("blocks"), ensure_ascii=False) for x in got)
        check("화면 가져오기 - 새 문서 대화 상자로 올린 .docx 가 페이지 문서로 만들어지고 본문에 '가져온 글'", bool(got) and txt_ok, json.dumps([(x.get("id"), x.get("title")) for x in got], ensure_ascii=False)[:300])
        # 그림이 든 문서를 Word 로 - InlineShapes
        st, r, _ = call("POST", f"/api/export/{pid}")
        if st == 200 and r.get("url"):
            with tmpfiles.temp_dir("nx-pgimg-") as d:
                f = Path(d) / "img.docx"
                with urllib.request.urlopen(B + r["url"], timeout=30) as rr:
                    f.write_bytes(rr.read())
                pw = __import__("shutil").which("pwsh") or __import__("shutil").which("powershell")
                if pw:
                    w = docx_open(pw, f, 180)
                    j = json.loads((w.stdout.strip().splitlines() or ["{}"])[-1] or "{}")
                    nimg = sum(1 for b in deck_file(ws_on, pid)["blocks"] if b.get("type") == "image")
                    if w.returncode == 99:
                        NOTES.append(f"그림 문서 Word 열기 - 판정 불가: {j.get('skip')}")
                    else:
                        check(f"4 그림 {nimg}개 든 문서 DOCX 를 Word 로 열면 InlineShapes {nimg}", w.returncode == 0 and j.get("inlineShapes") == nimg, json.dumps(j, ensure_ascii=False)[:300])
        # 5. 두 창 - 관찰
        f0, v0 = deck_file(ws_on, pid), call("GET", f"/api/deck/{pid}")[2]
        a = json.loads(json.dumps(f0)); a["blocks"][0]["runs"] = [{"t": "창 A 가 고친 제목"}]
        sa, ra, _ = call("PUT", f"/api/deck/{pid}?base={v0}&merge=1", a)
        b = json.loads(json.dumps(f0)); k = next(i for i, x in enumerate(b["blocks"]) if i > 0 and x.get("type") == "p")
        b["blocks"][k]["runs"] = [{"t": "창 B 가 고친 문단"}]
        sb, rb, _ = call("PUT", f"/api/deck/{pid}?base={v0}&merge=1", b)
        fin = deck_file(ws_on, pid)
        tA = "".join(r.get("t", "") for r in fin["blocks"][0].get("runs") or [])
        tB = "".join(r.get("t", "") for r in fin["blocks"][k].get("runs") or [])
        obs = f"A {sa} · B {sb}(merged={rb.get('merged')} · 충돌 {len(rb.get('conflicts') or [])} {json.dumps((rb.get('conflicts') or [])[:2], ensure_ascii=False)[:200]}) · 결과 제목='{tA}' · 문단='{tB}'"
        NOTES.append("5 두 창(옛 판 위 다른 문단) 관찰: " + obs)
        print("관찰 5 두 창(옛 판 위 다른 문단):", obs)
    finally:
        srv.stop()
    for n in NOTES:
        print("  ·", n)
    print(f"\n{'전부 통과' if not FAILS else '실패: ' + ', '.join(FAILS)}")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
