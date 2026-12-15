# -*- coding: utf-8 -*-
"""실제 Office(Word · Excel · PowerPoint) ↔ 편집기 클립보드 자동 시험 - 사람이 Ctrl+C / Ctrl+V 로 해 보던 것을 한 번에.

    <pywin32 가 있는 파이썬> studio/tests/office_live.py --xlsx <파일> --docx <파일> --pptx <파일> [--only excel,word,ppt] [--work <폴더>] [--port 5697]

- **run_all · verify 에 넣지 않는다** - Office 를 실제로 몰고(COM) 이 PC 의 클립보드를 덮어쓴다. 사람이 허락했을 때만 손으로 돌린다(DR-P26 - 시험은 기본으로 Office 를 띄우지 않는다).
- 준 파일은 **읽기만** 한다(열려 있으면 그 창에서 복사만 · 닫혀 있으면 그 종류는 건너뜀). 붙여넣기 대상은 이 시험이 따로 띄운 숨은 Office 의 새 문서이고 저장하지 않고 닫는다.
  파일 내용은 저장소에 남기지 않는다 - 요약에는 개수와 어긋난 자리(주소 · 앞 30자)만 적는다.
- 서버는 격리해 띄운다(포트 · 작업 공간 = --work 아래). testlock 을 잡지 않으므로 다른 시험(5667)과 포트가 겹치지 않는다. 클립보드는 PC 에 하나뿐이라 클립보드를 쓰는 다른 시험과는 같이 돌리지 않는다.
- 헤드리스 Chrome 은 OS 클립보드를 쓰지 않는다(자체 클립보드). 그래서 **Chrome 의 클립보드 변환 층만** 여기서 흉내 낸다:
    붙여넣기 = 실제 클립보드의 글(CF_UNICODETEXT) · HTML(CF_HTML 의 StartHTML 부터 - Chrome 이 getData('text/html') 로 주는 꼴) · 그림(PNG 형식 바이트, 없으면 비트맵 → PNG)을 DataTransfer 에 담아 paste 이벤트로.
    복사 = copy 이벤트가 담은 글 · HTML 과 navigator.clipboard.write 가 쓴 그림을 실제 클립보드에 쓴다(Chrome 꼴 CF_HTML). 그동안 서버의 덧붙이기 호출(clip-native · clip-xls · clip-png)은 붙잡아 두었다가 쓴 뒤에 보낸다.
  그 밖(Office 의 클립보드 내용 · 편집기 코드 · 서버의 클립보드 읽기/쓰기 · Office 의 붙여넣기)은 전부 실물이다.
- 클립보드 경합(PG-184): 쓴 직후 순번 · 임자를 기억해 읽기 · Office 붙이기 직전에 견준다. 남(rdpclip 등)이 바꿨으면 '경합' INFO 를 적고 복사부터 한 번 다시 ·
  두 번째도 경합이거나 클립보드를 50ms × 10 거듭해도 못 열고 · 닫으면 다음 복사까지 그 단계의 FAIL 을 RACE 로 센다(종료 코드 3 = FAIL 없음 · RACE 있음). 시작 때 rdpclip 이 떠 있으면 요약 맨 위에 경고.
- 출력: 단계마다 `OK|FAIL|RACE|SKIP 이름` 한 줄 · 끝에 묶음별 표. 같은 내용을 <work>/summary.md 에 단계가 끝날 때마다 덧붙인다(도는 중에도 볼 수 있게).
"""
import argparse
import base64
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
STUDIO = HERE.parent
sys.path.insert(0, str(STUDIO))
sys.path.insert(0, str(HERE))
for _s in (sys.stdout, sys.stderr):
    _s.reconfigure(encoding="utf-8", errors="replace")

try:
    import pythoncom
    import win32clipboard as cb
    import win32com.client as wc
except ImportError:
    print("SKIP office_live - pywin32 가 없다(pip install pywin32 · 시험용 가상 환경에)")
    sys.exit(0)

import srvwait  # noqa: E402
import tmpfiles  # noqa: E402

CF_HTML = cb.RegisterClipboardFormat("HTML Format")
CF_PNG = cb.RegisterClipboardFormat("PNG")
CF_RTF = cb.RegisterClipboardFormat("Rich Text Format")
RESULTS = []  # (묶음, 판정, 이름, 덧글)
STATE = {"group": "-", "summary": None, "t0": time.time(), "mark": None, "race_open": None, "races": 0}


# ---------------------------------------------------------------- 클립보드 경합(PG-184)
# 원격 데스크톱 클립보드 공유(rdpclip.exe) 같은 남이 우리가 쓴 내용을 덮으면 묶음마다 흩어진 FAIL 이 났다(0.25.224 실물 4번).
# 쓴 직후 순번 · 임자를 기억해 두고(clip_mark) 읽기 · Office 붙이기 직전에 견준다(clip_guard) - 남이 바꿨으면 '경합'으로 적고 복사부터 한 번만 다시,
# 두 번째도 경합이면 다음 복사까지 그 단계의 FAIL 을 RACE 로 센다(판정 못 함 - 제품 결함으로 세지 않는다).
import ctypes  # noqa: E402

_U32, _K32 = ctypes.windll.user32, ctypes.windll.kernel32
CLIP_OK_OWNERS = {"", "python.exe", "pythonw.exe", "excel.exe", "winword.exe", "powerpnt.exe", "chrome.exe"}  # "" = 창 없이 연 쪽(우리 · pywin32)


def clip_seq():
    return int(_U32.GetClipboardSequenceNumber())


def clip_owner():
    """클립보드 임자 창의 프로세스 이름(소문자) - 임자 창이 없으면 "" · 이름을 못 읽으면 'pid N'."""
    hwnd = _U32.GetClipboardOwner()
    if not hwnd:
        return ""
    pid = ctypes.c_ulong()
    _U32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    h = _K32.OpenProcess(0x1000, False, pid.value)  # PROCESS_QUERY_LIMITED_INFORMATION
    if not h:
        return f"pid {pid.value}"
    try:
        buf, n = ctypes.create_unicode_buffer(520), ctypes.c_ulong(520)
        return os.path.basename(buf.value).lower() if _K32.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(n)) else f"pid {pid.value}"
    finally:
        _K32.CloseHandle(h)


def clip_mark(redo=None):
    """우리(또는 우리가 시킨 Office)가 클립보드에 쓴 직후 - 순번 · 임자 · 다시 복사하는 함수를 기억한다. 새 복사 = 새 단계라 RACE 표시를 거둔다."""
    STATE["mark"] = {"seq": clip_seq(), "owner": clip_owner(), "redo": redo}
    STATE["race_open"] = None


def _race_why(m):
    """경합이면 그 까닭 글 · 아니면 None. 순번만 바뀌고 임자가 같으면 경합이 아니다(Office 가 늦게 그리는 형식을 채울 때도 순번이 오른다)."""
    if not m:
        return None
    seq, own = clip_seq(), clip_owner()
    if own not in CLIP_OK_OWNERS:
        return f"임자 {own}(순번 {m['seq']} → {seq})"
    if seq != m["seq"] and own != m["owner"]:
        return f"임자 {m['owner'] or '-'} → {own or '-'}(순번 {m['seq']} → {seq})"
    return None


def clip_guard(where=""):
    """읽기 · 붙이기 직전 확인 - 깨끗하면 True. 경합이면 '경합' 줄을 적고 복사부터 한 번 다시 · 그래도 경합이면 False(이 단계 FAIL → RACE)."""
    m = STATE["mark"]
    why = _race_why(m)
    if not why:
        if m:
            m["seq"], m["owner"] = clip_seq(), clip_owner()
        return True
    STATE["races"] += 1
    _note("INFO", f"경합 - {where} {why} · 복사부터 한 번 다시")
    if m and m.get("redo"):
        try:
            m["redo"]()  # 다시 복사 → clip_mark 가 새로 기억한다
        except Exception as e:  # noqa: BLE001 - 다시 복사가 죽어도 판정은 RACE 쪽으로
            why = f"다시 복사 실패({str(e)[:200]})"
        else:
            why = _race_why(STATE["mark"])
            if not why:
                return True
    STATE["race_open"] = why or "다시 복사할 수 없음"
    _note("INFO", f"경합 - {where} 두 번째도 {STATE['race_open']} · 이 단계의 FAIL 은 RACE 로 센다")
    return False


def clip_after(where=""):
    """붙인 뒤 확인 - 붙이는 동안(화면 → 서버 /api/clip-paste 가 실제 클립보드를 다시 읽는다) 남이 덮었으면 이 단계 FAIL → RACE.
    이미 붙였으므로 다시 하지 않는다(문서에 두 번 들어간다) - 0.25.224 실물 '시트 → 시트(다른 문서)' 의 잡히지 않은 경합(PG-184 보완)."""
    why = _race_why(STATE["mark"])
    if not why:
        return True
    STATE["races"] += 1
    STATE["race_open"] = STATE["race_open"] or why
    _note("INFO", f"경합 - {where} {why} · 붙이는 동안 바뀜 · 이 단계의 FAIL 은 RACE 로 센다")
    return False


def copy_race(r):
    """화면 복사 결과 → 경합이면 까닭 글 · 아니면 None. 서버 덧붙이기 응답 reason 'gone' · 임자가 허용 밖 · 쓴 뒤 임자와 순번이 같이 바뀜."""
    gone = [c.get("k") for c in (r.get("calls") or []) if isinstance(c.get("res"), dict) and c["res"].get("reason") == "gone"]
    if gone:
        return f"서버 덧붙이기 gone({', '.join(map(str, gone))} · 임자 {clip_owner() or '-'})"
    own = clip_owner()
    if own not in CLIP_OK_OWNERS:
        return f"임자 {own}"
    return _race_why(STATE["mark"])


def rdpclip_running():
    try:
        out = subprocess.run(["tasklist", "/FI", "IMAGENAME eq rdpclip.exe", "/NH"], capture_output=True, text=True, timeout=20).stdout
    except Exception:  # noqa: BLE001 - 못 보면 없다고 치지 않고 None
        return None
    return "rdpclip.exe" in out.lower()


# ---------------------------------------------------------------- 판정 · 요약
def _note(verdict, name, extra=""):
    RESULTS.append((STATE["group"], verdict, name, extra))
    line = f"{verdict:4} [{STATE['group']}] {name}" + (f"\n       {extra}" if extra and verdict != "OK" else "")
    print(line, flush=True)
    if STATE["summary"]:
        with open(STATE["summary"], "a", encoding="utf-8", newline="") as f:
            f.write(f"- {time.strftime('%H:%M:%S')} {line}\n")


def check(name, cond, extra=""):
    if not cond and STATE["race_open"]:  # 이 단계의 클립보드를 남이 덮었다 - 판정 못 함(PG-184)
        _note("RACE", name, f"[경합: {STATE['race_open']}] " + str(extra)[:800])
        return False
    _note("OK" if cond else "FAIL", name, "" if cond else str(extra)[:900])
    return bool(cond)


def skip(name, why):
    _note("SKIP", name, why)


def info(name, text):
    _note("INFO", name + " · " + str(text)[:900])


def group(name):
    STATE["group"] = name
    STATE["mark"], STATE["race_open"] = None, None  # 새 묶음 - 앞 묶음의 경합 표시를 넘기지 않는다(PG-184)
    print(f"\n== {name} ({time.time() - STATE['t0']:.0f}초)", flush=True)


# ---------------------------------------------------------------- 클립보드(이 PC · 실물)
def _clip_open():
    for _ in range(60):
        try:
            cb.OpenClipboard()
            return
        except Exception:  # noqa: BLE001 - 다른 프로그램이 잠깐 쥐고 있다
            time.sleep(0.05)
    raise ClipBusy(f"클립보드를 열지 못했다(다른 프로그램이 쥐고 있다 · 임자 {clip_owner() or '-'})")


class ClipBusy(RuntimeError):
    """클립보드 열기 · 닫기 · 비우기를 짧게 거듭해도 못 함 - 남이 쥐고 있다(경합 · PG-184)."""


def _winerr(e):
    w = getattr(e, "winerror", None)
    return w if w is not None else (e.args[0] if getattr(e, "args", None) and isinstance(e.args[0], int) else None)


def _clip_close():
    """닫기 - 50ms × 10 거듭. 1418(ERROR_CLIPBOARD_NOT_OPEN = 이 스레드에 열린 클립보드가 없다)은 이미 닫힌 것이라 성공으로 친다:
    첫 닫기가 다른 오류를 내면서 실제로는 닫혔으면 거듭한 닫기가 모두 1418 이 되어, 요약에는 마지막 1418 만 남고 읽은 값까지 버렸다
    (0.25.226 실물 live26 · 27 excel - 숨은 Excel 이 복사한 것을 읽는 단계에서만 매번 RACE 22 · PG-184 보완 3). 실패 글에는 첫 오류를 남긴다."""
    first = None
    for _ in range(10):
        try:
            cb.CloseClipboard()
            return
        except Exception as e:  # noqa: BLE001
            if _winerr(e) == 1418:
                if first is not None:
                    _note("INFO", f"클립보드 닫기 - 첫 닫기 오류({str(first)[:200]}) 뒤 이미 닫혀 있음(1418) · 닫힌 것으로 침")
                return
            first = first or e
            time.sleep(0.05)
    raise ClipBusy(f"클립보드를 닫지 못했다({first})")


def _close_after(where):
    """읽은 뒤 닫기 - 실패해도 읽은 값은 그대로 쓴다(닫기는 우리 쪽 순서 문제 · 경합으로 세지 않는다 · PG-184 보완 3)."""
    try:
        _clip_close()
    except ClipBusy as e:
        _note("INFO", f"클립보드 닫기 - {where} 뒤 {str(e)[:200]} · 읽은 값은 그대로 쓴다(경합으로 세지 않음)")


OWN_OFFICE = {"excel.exe", "winword.exe", "powerpnt.exe"}  # 시험이 띄운 Office - 그쪽이 쥐고 있는 것은 경합이 아니다(우리가 시킨 복사 · 늦은 그리기)


def _busy(e, where):
    """클립보드를 거듭해도 못 열고 · 못 쓰고 · 못 비움 → 이 단계는 RACE(PG-184 ③). 임자가 시험이 띄운 Office 면 RACE 로 세지 않는다(보완 3)."""
    own = clip_owner()
    if own in OWN_OFFICE:
        _note("INFO", f"클립보드 - {where} {str(e)[:200]} · 임자 {own}(시험이 띄운 Office) - 경합으로 세지 않음")
        return
    STATE["races"] += 1
    STATE["race_open"] = STATE["race_open"] or str(e)[:200]
    _note("INFO", f"경합 - {where} {str(e)[:200]} · 이 단계의 FAIL 은 RACE 로 센다")


def clip_formats():
    try:
        return _clip_formats()
    except ClipBusy as e:
        _busy(e, "형식 읽기")
        return []


def _clip_formats():
    _clip_open()
    try:
        out, f = [], 0
        while True:
            f = cb.EnumClipboardFormats(f)
            if not f:
                return out
            try:
                out.append(cb.GetClipboardFormatName(f))
            except Exception:  # noqa: BLE001 - 표준 형식은 이름이 없다
                out.append({1: "CF_TEXT", 2: "CF_BITMAP", 3: "CF_METAFILEPICT", 8: "CF_DIB", 13: "CF_UNICODETEXT", 14: "CF_ENHMETAFILE", 15: "CF_HDROP", 17: "CF_DIBV5"}.get(f, str(f)))
    finally:
        _close_after("형식 읽기")


def clip_empty():
    """클립보드를 비운다 - 이 시험이 쓴 Office · Chrome 꼴 내용이 남아 뒤에 도는 시험(clipnativeapi ④a '고유 형식 없음')이 걸리지 않게(PG-139)."""
    _clip_open()
    try:
        cb.EmptyClipboard()
    finally:
        _clip_close()


def clip_start_note():
    """시작 때 클립보드에 있던 형식 → summary 한 줄(시험이 덮어쓰고 끝에 비운다 - 사람이 복사해 둔 것이 있었음을 남긴다). 못 읽으면 그 사유."""
    try:
        f = _clip_formats()  # 경합 처리 없이(시작 줄은 사유만 적는다)
    except Exception as e:  # noqa: BLE001 - 적기만 한다
        return f"- 시작 때 클립보드: 읽지 못함({e})\n"
    return f"- 시작 때 클립보드 형식 {len(f)}개(덮어씀 · 끝나면 비움){': ' + ', '.join(map(str, f[:8])) if f else ''}\n"


def clip_end():
    """끝날 때 클립보드 비우기 → summary 에 적을 한 줄(실패해도 예외를 내지 않는다)."""
    last = None
    for _ in range(10):  # 50ms × 10 (PG-184 ④ - 남이 쥐고 있으면 잠깐 뒤 다시)
        try:
            clip_empty()
            left = _clip_formats()
            return f"- 끝 - 클립보드 비움(남은 형식 {len(left)}개)\n"
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(0.05)
    return f"- 끝 - 클립보드를 비우지 못함({last} · 임자 {clip_owner() or '-'} - 경합 의심)\n"


def cf_markup(raw):
    """CF_HTML 바이트 → Chrome 이 paste 의 getData('text/html') 로 주는 글(StartHTML 부터 끝까지)."""
    if not raw:
        return ""
    m = re.search(rb"StartHTML:(-?\d+)", raw[:400])
    s = int(m.group(1)) if m else -1
    if s < 0:
        m = re.search(rb"StartFragment:(\d+)", raw[:400])
        s = int(m.group(1)) if m else max(0, raw.find(b"<"))
    return raw[s:].rstrip(b"\x00").decode("utf-8", "replace")


def clip_read():
    """실제 클립보드 → {fmts, p(글), h(HTML), png(바이트 · 없으면 None), rtf}. 읽기 전에 경합을 본다(clip_guard · PG-184) - 못 열면 빈 내용(RACE · 임자가 시험의 Office 면 RACE 아님).
    읽은 뒤 닫기에 실패해도 읽은 값은 쓴다(보완 3)."""
    clip_guard("읽기 전")
    try:
        return _clip_read()
    except ClipBusy as e:
        _busy(e, "읽기")
        return {"fmts": [], "p": None, "h": "", "png": None, "rtf": None}


def _clip_read():
    fmts = _clip_formats()
    _clip_open()
    try:
        def get(fmt):
            try:
                return cb.GetClipboardData(fmt) if cb.IsClipboardFormatAvailable(fmt) else None
            except Exception:  # noqa: BLE001 - 늦게 그리는 형식을 원본이 못 주는 때
                return None
        p, raw, png, rtf = get(cb.CF_UNICODETEXT), get(CF_HTML), get(CF_PNG), get(CF_RTF)
    finally:
        _close_after("읽기")
    if png is None and any(x in fmts for x in ("CF_DIB", "CF_BITMAP", "CF_DIBV5")):  # Chrome 은 비트맵을 PNG 로 바꿔 준다
        try:
            from PIL import ImageGrab
            im = ImageGrab.grabclipboard()
            if im is not None and not isinstance(im, list):
                buf = io.BytesIO()
                im.save(buf, "PNG")
                png = buf.getvalue()
        except Exception:  # noqa: BLE001
            png = None
    if isinstance(rtf, bytes):
        rtf = rtf.rstrip(b"\x00").decode("latin-1", "replace")
    return {"fmts": fmts, "p": p, "h": cf_markup(raw), "png": bytes(png) if png else None, "rtf": rtf}


def _chrome_cf_html(html, url):
    pre, post = "<html>\r\n<body>\r\n<!--StartFragment-->", "<!--EndFragment-->\r\n</body>\r\n</html>"
    head = "Version:0.9\r\nStartHTML:%010d\r\nEndHTML:%010d\r\nStartFragment:%010d\r\nEndFragment:%010d\r\nSourceURL:%s\r\n"
    n0 = len((head % (0, 0, 0, 0, url)).encode("utf-8"))
    b_pre, b_html, b_post = pre.encode("utf-8"), html.encode("utf-8"), post.encode("utf-8")
    return (head % (n0, n0 + len(b_pre) + len(b_html) + len(b_post), n0 + len(b_pre), n0 + len(b_pre) + len(b_html), url)).encode("utf-8") + b_pre + b_html + b_post + b"\x00"


def clip_write(p, h, png, url, redo=None):
    """Chrome 이 복사 때 하듯 실제 클립보드에 쓴다(글 · HTML · 그림). 이 PC 의 클립보드를 덮어쓴다. 쓴 뒤 순번 · 임자를 기억한다(PG-184)."""
    try:
        _clip_write(p, h, png, url)
    except ClipBusy as e:
        _busy(e, "쓰기")
        return
    clip_mark(redo)


def _clip_write(p, h, png, url):
    dib = None
    if png:
        from PIL import Image
        buf = io.BytesIO()
        Image.open(io.BytesIO(png)).convert("RGB").save(buf, "BMP")
        dib = buf.getvalue()[14:]
    _clip_open()
    try:
        cb.EmptyClipboard()
        if p is not None:
            cb.SetClipboardData(cb.CF_UNICODETEXT, re.sub(r"\r?\n", "\r\n", p))  # Chrome 은 Windows 에서 줄바꿈을 CRLF 로 쓴다
        if h:
            cb.SetClipboardData(CF_HTML, _chrome_cf_html(h, url))
        if png:
            cb.SetClipboardData(CF_PNG, png)
            cb.SetClipboardData(cb.CF_DIB, dib)
    finally:
        _clip_close()


# ---------------------------------------------------------------- 헤드리스 Chrome(CDP 다리)
SHIM = r"""
(() => {
  if (window.__nx) return;
  const nx = window.__nx = { calls: [], W: [], gate: null, open: null, pend: 0, last: null, quiet: Date.now() };
  const f0 = window.fetch.bind(window);
  window.fetch = async (u, o) => {
    const s = String((u && u.url) || u), m = /\/api\/(clip-[a-z]+|image)\b/.exec(s);
    nx.pend++;
    try {
      if (!m) return await f0(u, o);
      if (nx.gate && /clip-(native|xls|png)/.test(m[1])) await nx.gate;
      const rec = { k: m[1], st: 0, res: null };
      nx.calls.push(rec);
      const r = await f0(u, o);
      rec.st = r.status;
      try { rec.res = await r.clone().json(); } catch (e) { rec.res = null; }
      return r;
    } finally { nx.pend--; nx.quiet = Date.now(); }
  };
  const b64 = async (blob) => { const u = new Uint8Array(await blob.arrayBuffer()); let s = ""; for (let i = 0; i < u.length; i += 0x8000) s += String.fromCharCode.apply(null, u.subarray(i, i + 0x8000)); return btoa(s); };
  Object.defineProperty(navigator, "clipboard", { configurable: true, value: {
    write: async (items) => { const it = {}; for (const x of items) for (const t of x.types) { const b = await x.getType(t); it[t] = t === "image/png" ? await b64(b) : await b.text(); } nx.W.push(it); },
    writeText: async (t) => { nx.W.push({ "text/plain": String(t) }); },
    read: async () => (nx.R ? [{ types: Object.keys(nx.R), getType: async (t) => nx.R[t] }] : []), readText: async () => (nx.R && nx.R["text/plain"] ? await nx.R["text/plain"].text() : "") } });
  nx.R = null;
  nx.feed = (c) => {  // 골라 붙여넣기용 - 실제 클립보드 내용을 navigator.clipboard.read 가 돌려주게(헤드리스 Chrome 은 OS 클립보드를 못 읽는다)
    const R = {};
    if (c.h) R["text/html"] = new Blob([c.h], { type: "text/html" });
    if (c.p) R["text/plain"] = new Blob([c.p], { type: "text/plain" });
    if (c.png) R["image/png"] = new Blob([Uint8Array.from(atob(c.png), (ch) => ch.charCodeAt(0))], { type: "image/png" });
    nx.R = Object.keys(R).length ? R : null;
  };
  nx.paste = (c, t) => {
    const dt = new DataTransfer();
    if (c.png) dt.items.add(new File([Uint8Array.from(atob(c.png), (ch) => ch.charCodeAt(0))], "image.png", { type: "image/png" }));
    if (c.p != null) dt.setData("text/plain", c.p);
    if (c.h) dt.setData("text/html", c.h);
    if (c.rtf) dt.setData("text/rtf", c.rtf);
    t = t || document.activeElement || document.body;
    const ev = new ClipboardEvent("paste", { clipboardData: dt, bubbles: true, cancelable: true });
    t.dispatchEvent(ev);
    let bi = false;
    if (!ev.defaultPrevented && (t.isContentEditable || /^(INPUT|TEXTAREA)$/.test(t.tagName))) { bi = true; t.dispatchEvent(new InputEvent("beforeinput", { inputType: "insertFromPaste", dataTransfer: dt, bubbles: true, cancelable: true })); }
    return { pd: ev.defaultPrevented, bi, types: [...dt.types] };
  };
  nx.copy = (t, type) => {
    nx.W.length = 0; nx.calls.length = 0;
    nx.gate = new Promise((r) => { nx.open = r; });
    const dt = new DataTransfer();
    t = t || document.activeElement || document.body;
    const ev = new ClipboardEvent(type || "copy", { clipboardData: dt, bubbles: true, cancelable: true });
    t.dispatchEvent(ev);
    nx.last = { p: dt.getData("text/plain"), h: dt.getData("text/html"), pd: ev.defaultPrevented };
    return nx.last.pd;
  };
  nx.release = () => { if (nx.open) nx.open(); nx.gate = null; nx.open = null; };
})();
"""


class Cdp:
    def __init__(self, prof, port):
        self.p = subprocess.Popen(["node", str(HERE / "cdp_bridge.js"), str(prof), str(port)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding="utf-8")
        first = json.loads(self.p.stdout.readline() or '{"ready": false, "error": "다리가 바로 끝났다"}')
        if not first.get("ready"):
            raise RuntimeError("Chrome 을 띄우지 못했다: " + str(first.get("error")))
        self.n = 0
        self.send("Page.addScriptToEvaluateOnNewDocument", {"source": SHIM})

    def send(self, method, params=None, browser=False):
        self.n += 1
        self.p.stdin.write(json.dumps({"id": self.n, "method": method, "params": params or {}, "browser": browser}) + "\n")
        self.p.stdin.flush()
        line = self.p.stdout.readline()
        if not line:
            raise RuntimeError("CDP 다리가 끝났다")
        return json.loads(line)

    def ev(self, js):
        """페이지 안에서 평가(await 가능 · return 값은 JSON 으로 올 수 있는 것)."""
        r = self.send("Runtime.evaluate", {"expression": "(async () => { %s\n})()" % js, "awaitPromise": True, "returnByValue": True})
        res = r.get("result") or {}
        if "exceptionDetails" in res:
            d = res["exceptionDetails"]
            raise RuntimeError("페이지 오류: " + str((d.get("exception") or {}).get("description") or d.get("text"))[:600])
        if "result" not in res:
            raise RuntimeError("CDP 평가 실패: " + json.dumps(r, ensure_ascii=False)[:300])
        return res["result"].get("value")

    def nav(self, url, ready="true"):
        self.send("Page.navigate", {"url": url})
        time.sleep(0.4)
        for _ in range(150):
            try:
                if self.ev("return document.readyState === 'complete' && !!window.__nx && !!(%s);" % ready):
                    break
            except RuntimeError:
                pass
            time.sleep(0.2)
        else:
            raise RuntimeError("페이지가 준비되지 않았다: " + url)
        time.sleep(0.5)

    def settle(self, ms=12000, quiet=500):
        """보낸 요청이 다 끝나고 quiet(ms) 동안 조용할 때까지."""
        t0 = time.time()
        while (time.time() - t0) * 1000 < ms:
            if self.ev("return window.__nx.pend === 0 && Date.now() - window.__nx.quiet >= %d;" % quiet):
                return True
            time.sleep(0.15)
        return False

    def errors(self):
        return (self.send("bridge.errors").get("result") or {}).get("errors") or []

    def close(self):
        try:
            self.p.stdin.close()
            self.p.wait(15)
        except Exception:  # noqa: BLE001
            self.p.kill()


class Env:
    """격리 서버 + Chrome. paste()/copy() = 실제 클립보드와 페이지 사이의 다리."""

    def __init__(self, work, port, cdp_port):
        self.work, self.port, self.base = work, port, f"http://127.0.0.1:{port}"
        user, proj = work / "user", work / "projects"
        self.ws = proj / "live" / "slides"
        for d in (user, proj, work / "prof"):
            d.mkdir(parents=True, exist_ok=True)
        env = {**os.environ, "NEXA_SLIDE_USER_DIR": str(user), "NEXA_SLIDE_PROJECTS": str(proj), "PYTHONIOENCODING": "utf-8", "NEXA_SLIDE_WORKSPACE": str(self.ws),
               "NEXA_SLIDE_EXIT_WITH_PARENT": str(os.getpid())}
        if not (self.ws / "nexa-slide.json").is_file():
            subprocess.run([sys.executable, str(STUDIO / "init_workspace.py"), str(self.ws.parent), "--title", "live", "--port", str(port)], env=env, capture_output=True, text=True, encoding="utf-8")
        if srvwait.port_busy(port):
            raise RuntimeError(f"포트 {port} 가 이미 쓰인다(--port 로 바꾼다)")
        self.srv = subprocess.Popen([sys.executable, str(STUDIO / "server.py"), "--workspace", str(self.ws), "--port", str(port)], env=env, cwd=str(self.ws), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        ok, why = srvwait.wait_up(self.srv, self.base + "/api/decks")
        if not ok:
            raise RuntimeError("격리 서버가 뜨지 않았다: " + str(why))
        self.cdp = Cdp(work / "prof", cdp_port)

    def api(self, method, path, body=None):
        req = urllib.request.Request(self.base + path, method=method, data=None if body is None else json.dumps(body).encode("utf-8"), headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.loads(r.read().decode("utf-8") or "null")

    def put(self, deck):
        return self.api("PUT", "/api/deck/" + deck["id"], deck)

    def paste(self, target_js="null", pre=""):
        """실제 클립보드 → 페이지 paste. target_js = 받을 요소를 주는 식(없으면 지금 초점)."""
        c = clip_read()
        arg = {"p": c["p"], "h": c["h"], "rtf": None, "png": base64.b64encode(c["png"]).decode("ascii") if c["png"] else None}
        self.n_clip = getattr(self, "n_clip", 0) + 1
        clips = self.work / "clips"  # 붙인 클립보드 원문(작업 폴더에만 - 실패 원인을 볼 때)
        clips.mkdir(exist_ok=True)
        (clips / f"{self.n_clip:02d}.html").write_text(c["h"] or "", encoding="utf-8", newline="")
        (clips / f"{self.n_clip:02d}.txt").write_text(c["p"] or "", encoding="utf-8", newline="")
        self.cdp.ev("window.__nx.calls.length = 0; return 1;")
        r = self.cdp.ev("%s\nreturn window.__nx.paste(%s, %s);" % (pre, json.dumps(arg), target_js))
        r["n"] = self.n_clip
        self.cdp.settle()
        r["calls"] = self.wait_calls()
        clip_after("화면 붙이기")
        r["clip"] = {"fmts": c["fmts"], "p": len(c["p"] or ""), "h": len(c["h"] or ""), "png": len(c["png"] or b"")}
        return r

    def special(self, pre, mode):
        """실제 클립보드로 골라 붙여넣기(Ctrl+Alt+V) - 창이 뜨면 항목 mode(default · face · picture · text)를 누른다(없으면 취소).
        꺼진 항목(F9 - 이 자리에서 쓸 수 없음)이면 누르지 않고 취소한다. 돌려주는 것 = {opts(창의 항목), off({항목: 까닭}), picked, toast, calls}."""
        c = clip_read()
        arg = {"p": c["p"], "h": c["h"], "png": base64.b64encode(c["png"]).decode("ascii") if c["png"] else None}
        self.cdp.ev("window.__nx.calls.length = 0; window.__nx.feed(%s); return 1;" % json.dumps(arg))
        got = self.cdp.ev("%s\nconst t0 = document.activeElement || document.body; t0.dispatchEvent(new KeyboardEvent('keydown', { key: 'v', code: 'KeyV', ctrlKey: true, altKey: true, bubbles: true, cancelable: true }));"
                          " for (let i = 0; i < 50 && !document.querySelector('.nxc-back'); i++) await new Promise((r) => setTimeout(r, 100));"
                          " const bs = [...document.querySelectorAll('.nxc-back .nxc-list button')], opts = bs.map((b) => b.dataset.v), off = Object.fromEntries(bs.filter((b) => b.disabled).map((b) => [b.dataset.v, (b.querySelector('span') || {}).textContent || '']));"
                          " const b = document.querySelector('.nxc-back .nxc-list button[data-v=%s]'), ok = !!b && !b.disabled; if (ok) b.click(); else { const x = document.querySelector('.nxc-back button[data-v=\"\"]'); if (x) x.click(); }"
                          " await new Promise((r) => setTimeout(r, 600)); return { opts, off, picked: ok, toast: (document.querySelector('#toast') || {}).textContent || '' };" % (pre, json.dumps(mode)))
        self.cdp.settle()
        got["calls"] = self.wait_calls()
        clip_after("골라 붙여넣기")
        self.cdp.ev("window.__nx.R = null; return 1;")
        return got

    def wait_calls(self, limit=30):
        """서버 호출이 다 끝날 때까지(pend 0 · 모든 호출의 st 가 0 아님) 기다린 뒤 호출 목록. 넘으면 '응답 대기 초과' FAIL + {pend, calls} 덤프.
        st 0 · res null 은 기록의 초기값이다 - 끝나기 전에 읽으면 '응답 없음'처럼 보인다(부하 때 · PG-136 준 파일 3장 · 제품 결함 아님)."""
        js = "return { pend: window.__nx.pend, calls: window.__nx.calls.map((c) => ({ k: c.k, st: c.st, res: c.res })) };"
        t0 = time.time()
        while True:
            got = self.cdp.ev(js)
            if got["pend"] == 0 and all(c["st"] != 0 for c in got["calls"]):
                return got["calls"]
            if time.time() - t0 > limit:
                check(f"서버 응답 대기 초과({limit}초)", False, json.dumps(got, ensure_ascii=False)[:900])
                return got["calls"]
            time.sleep(0.2)

    def copy(self, target_js="null", pre="", kind="copy", again=True):
        """페이지 copy → 실제 클립보드(Chrome 꼴) → 붙잡아 둔 서버 덧붙이기 호출을 보낸다. 돌려주는 것 = {pd, p, h, png, calls}.
        덧붙이기(clip-native · clip-xls · clip-png) 응답이 'gone'(그 사이 남이 덮음)이거나 임자가 우리 · Office · Chrome 밖이면 '경합'으로 적고 복사부터 한 번 다시 ·
        그래도면 이 단계의 FAIL 을 RACE 로(PG-184 보완 - 0.25.226 실물 '복사 뒤 Art::GVML' · 'XML Spreadsheet 덧붙임' FAIL 이 rdpclip 이 덮은 꼴이었다)."""
        r = self._copy(target_js, pre, kind)
        why = copy_race(r)
        if not why or not again:
            return r
        STATE["races"] += 1
        _note("INFO", f"경합 - 화면 복사 뒤 {why} · 복사부터 한 번 다시")
        r = self._copy(target_js, pre, kind)
        why = copy_race(r)
        if why:
            STATE["race_open"] = why
            _note("INFO", f"경합 - 화면 복사 뒤 두 번째도 {why} · 이 단계의 FAIL 은 RACE 로 센다")
        return r

    def _copy(self, target_js="null", pre="", kind="copy"):
        pd = self.cdp.ev("%s\nreturn window.__nx.copy(%s, %s);" % (pre, target_js, json.dumps(kind)))
        last, n = -1, 0
        for _ in range(40):  # 그림 쓰기(navigator.clipboard.write)는 늦게 온다 - 더 오지 않을 때까지(최대 8초)
            time.sleep(0.2)
            k = self.cdp.ev("return window.__nx.W.length;")
            n = n + 1 if k == last else 0
            last = k
            if n >= 6:
                break
        got = self.cdp.ev("return { last: window.__nx.last, W: window.__nx.W };")
        p, h, png = got["last"]["p"], got["last"]["h"], None
        for it in got["W"]:  # 나중에 쓴 것이 이긴다(브라우저도 통째로 바꿔 쓴다)
            p, h = it.get("text/plain", p), it.get("text/html", h)
            png = base64.b64decode(it["image/png"]) if it.get("image/png") else png
        clip_write(p, h, png, self.base + "/", redo=lambda: self.copy(target_js, pre, kind, again=False))
        self.cdp.ev("window.__nx.release(); return 1;")
        time.sleep(0.3)
        self.cdp.settle()
        calls = self.cdp.ev("return window.__nx.calls.map((c) => ({ k: c.k, st: c.st, res: c.res }));")
        return {"pd": pd, "p": p or "", "h": h or "", "png": len(png or b""), "calls": calls, "fmts": clip_formats()}

    def close(self):
        self.cdp.close()
        self.srv.terminate()
        try:
            self.srv.wait(8)
        except subprocess.TimeoutExpired:
            self.srv.kill()


# ---------------------------------------------------------------- Office(COM)
def running(prog, path):
    """돌고 있는 Office 에서 path 를 연 문서를 찾는다 - 없으면 None(열지 않는다)."""
    try:
        app = wc.GetActiveObject(prog)
    except Exception:  # noqa: BLE001 - 그 프로그램이 돌고 있지 않다
        return None, None
    docs = {"Excel.Application": lambda: app.Workbooks, "Word.Application": lambda: app.Documents, "PowerPoint.Application": lambda: app.Presentations}[prog]()
    want = os.path.normcase(os.path.abspath(path))
    for d in docs:
        if os.path.normcase(os.path.abspath(d.FullName)) == want:
            return app, d
    return app, None


def office_copy(do, want="HTML Format"):
    """Office 의 복사(do())가 클립보드에 실제로 올라올 때까지 - 방금 뜬 숨은 Office 는 첫 복사가 비는 때가 있다."""
    for _ in range(5):
        do()
        time.sleep(0.3)
        if want in clip_formats():
            clip_mark(lambda: office_copy(do, want))
            return True
        time.sleep(1.0)
    return False


def col_name(c):
    s = ""
    c += 1
    while c:
        c, r = divmod(c - 1, 26)
        s = chr(65 + r) + s
    return s


def key(r, c):
    return col_name(c) + str(r + 1)


def bgr_hex(v):
    v = int(v)
    return "#%02X%02X%02X" % (v & 255, (v >> 8) & 255, (v >> 16) & 255)


def xl_truth(ws, rows, c1, nc):
    """Excel 범위의 사실 - rows = 볼 행 번호들(보이는 행만 · 필터로 숨은 행은 Excel 이 복사하지 않는다) → {(행 순서, 열): {v, b, fill, f}} · 병합 집합{(r1, c1, r2, c2)}(0부터)."""
    at = {r: i for i, r in enumerate(rows)}
    cells, merges = {}, set()
    for r in rows:
        i = at[r]
        for j in range(nc):
            c = ws.Cells(r, c1 + j)
            if c.MergeCells:
                ma = c.MergeArea
                if ma.Row != r or ma.Column != c1 + j:
                    continue
                last = max([at[x] for x in range(r, r + ma.Rows.Count) if x in at] or [i])
                c2 = min(j + ma.Columns.Count, nc) - 1
                if last > i or c2 > j:
                    merges.add((i, j, last, c2))
            it = c.Interior
            cells[(i, j)] = {"v": c.Value2, "b": bool(c.Font.Bold), "fill": None if it.ColorIndex == -4142 else bgr_hex(it.Color), "f": c.Formula if c.HasFormula else None}
    return cells, merges


SHEET_PRE = "const N = window.NexaSheet, X = N.x, S = N.S; const sh = () => X.sheet(); const ED = () => X.ED(); const w = (n) => new Promise((r) => setTimeout(r, n));" \
            " const KD = (k, o, t) => (t || document).dispatchEvent(new KeyboardEvent('keydown', { key: k, bubbles: true, cancelable: true, ...(o || {}) }));"
SHEET_READY = "window.NexaSheet && NexaSheet.S && NexaSheet.S.deck && NexaSheet.x.sheet() && NexaSheet.x.sheet().cells"


XLS_EXCEL, XLS_NEXA = "XML Spreadsheet", "NexaSlide XML Spreadsheet"


def xls_format_ok(fmts, nexa):
    """시트 셀 복사 뒤 클립보드 형식 판정(PG-136 E6 · 0.25.215) - nexa = 팔레트 밖 글자색이 있고 수식이 모두 x:fmla 로 가는 범위
    → Excel 몫이 아닌 'NexaSlide XML Spreadsheet' 만(Excel 이 HTML 을 읽어 글자색 그대로) / 아니면 'XML Spreadsheet'(수식 R1C1 · 글자색만 56색 팔레트)."""
    fmts = list(fmts or [])
    return (XLS_NEXA in fmts and XLS_EXCEL not in fmts) if nexa else (XLS_EXCEL in fmts and XLS_NEXA not in fmts)


def sheet_dump(env):
    return env.cdp.ev(SHEET_PRE + "return { cells: sh().cells || {}, merges: sh().merges || [], cols: sh().cols || {}, rows: sh().rows || {}, toast: (document.querySelector('#toast') || {}).textContent || '' };")


def sheet_open(env, deck_id, cells=None, **more):
    env.put({"id": deck_id, "title": deck_id, "kind": "sheet", "slides": [], "sheets": [{"id": "t01", "name": "S", "cells": cells or {}, **more}]})
    env.cdp.nav(f"{env.base}/studio/sheet.html?deck={deck_id}", SHEET_READY)
    env.cdp.ev("sessionStorage.clear(); localStorage.removeItem('nexa-clip'); localStorage.removeItem('nexa-clipPng'); localStorage.removeItem('nexa-clipNative'); return 1;")


def sheet_paste(env, r, c):
    return env.paste("ED()", SHEET_PRE + f"ED().focus(); KD('Escape', {{}}, ED()); await w(100); X.selectCell({r}, {c}); ED().focus(); await w(150); S.clip = null;")


def sheet_copy(env, r1, c1, r2, c2):
    return env.copy("ED()", SHEET_PRE + f"ED().focus(); KD('Escape', {{}}, ED()); await w(100); X.selectCell({r1}, {c1}); X.selectRange({{ r1: {r1}, c1: {c1}, r2: {r2}, c2: {c2} }}); ED().focus(); await w(150);")


def cell_of(d, k):
    v = d["cells"].get(k)
    return v if isinstance(v, dict) else ({} if v is None else {"v": v})


def parse_merge(s):
    m = re.fullmatch(r"([A-Z]+)(\d+):([A-Z]+)(\d+)", s)
    cn = lambda t: sum((ord(ch) - 64) * 26 ** i for i, ch in enumerate(reversed(t))) - 1  # noqa: E731
    return (int(m.group(2)) - 1, cn(m.group(1)), int(m.group(4)) - 1, cn(m.group(3)))


def _same_value(a, b):
    """Excel 값 a 와 시트 값 b 가 같은가 → 'ok' | 'ws'(빈칸·줄바꿈만 다름) | 'bad'."""
    if a is None or a == "":
        return "ok" if b in (None, "") else "bad"
    if isinstance(a, (int, float)) and not isinstance(a, bool):
        try:
            return "ok" if b is not None and not isinstance(b, bool) and abs(float(b) - float(a)) <= 1e-9 * max(1.0, abs(float(a))) else "bad"
        except (TypeError, ValueError):
            return "bad"
    if isinstance(a, bool):
        return "ok" if str(b).upper() == str(a).upper() else "bad"
    sa, sb = str(a).replace("\r\n", "\n").replace("\r", "\n"), "" if b is None else str(b).replace("\r\n", "\n")
    if sa == sb or sa.rstrip() == sb.rstrip():
        return "ok"
    return "ws" if re.sub(r"\s+", "", sa) == re.sub(r"\s+", "", sb) else "bad"


def compare_grid(truth, merges, d, at=(0, 0)):
    """Excel 사실 ↔ 시트 덤프. 돌려주는 것 = 어긋난 종류별 목록(주소 · 짧은 글)."""
    bad = {"값": [], "빈칸·줄바꿈": [], "굵게": [], "채움": []}
    short = lambda v: repr(v)[:34]  # noqa: E731

    def where(x, y):  # 처음 달라지는 자리 앞뒤
        x, y = str(x).replace("\r\n", "\n"), str(y)
        n = next((i for i in range(min(len(x), len(y))) if x[i] != y[i]), min(len(x), len(y)))
        return f"{n}번째 글자부터 엑셀 {x[max(0, n - 8):n + 10]!r} ≠ 시트 {y[max(0, n - 8):n + 10]!r}"
    for (i, j), t in truth.items():
        k = key(at[0] + i, at[1] + j)
        o = cell_of(d, k)
        r = _same_value(t["v"], o.get("v"))
        if r == "bad":
            bad["값"].append(f"{k} 엑셀 {short(t['v'])} ≠ 시트 {short(o.get('v'))}")
        elif r == "ws":
            bad["빈칸·줄바꿈"].append(f"{k} {where(t['v'], o.get('v'))}")
        if t["v"] not in (None, "") and bool(o.get("b")) != t["b"]:
            bad["굵게"].append(f"{k} 엑셀 {t['b']} ≠ 시트 {bool(o.get('b'))}")
        tf, sf = (t["fill"] or "#FFFFFF").upper(), str(o.get("fill") or "#FFFFFF").upper()
        if tf != sf:
            bad["채움"].append(f"{k} 엑셀 {tf} ≠ 시트 {sf}")
    want = {(at[0] + a, at[1] + b, at[0] + c, at[1] + e) for a, b, c, e in merges}
    got = {parse_merge(m) for m in d["merges"]}
    bad["병합"] = [f"엑셀에만 {sorted(want - got)[:4]} · 시트에만 {sorted(got - want)[:4]}"] if want != got else []
    return bad


def report_grid(name, bad, n):
    for kind, items in bad.items():
        check(f"{name} · {kind} 같음({n}칸)", not items, f"{len(items)}건 - " + " | ".join(items[:4]))


def own_excel():
    app = wc.DispatchEx("Excel.Application")
    app.Visible = False
    app.DisplayAlerts = False
    return app


def case_excel(env, a):
    xl_app, book = running("Excel.Application", a.xlsx) if a.xlsx else (None, None)
    own = own_excel()
    try:
        wb = own.Workbooks.Add()
        ws = wb.Worksheets(1)
        # ---- X1 만든 표(가짜 글) - 서식 · 숫자 형식 · 글 서식 칸 · 수식 · 병합 · 행 높이 · 열 너비 · 칸 안 줄바꿈 · 긴 글
        group("Excel → 시트 (만든 표)")
        long_text = "이 칸은 줄바꿈 없이 아주 길게 이어지는 설명 글이다. " * 5
        ws.Range("A1:F1").Value = (("품목", "금액", "비율", "코드", "날짜", "비고"),)
        ws.Range("D2:D3").NumberFormat = "@"
        ws.Range("A2:F2").Value = (("가", 1234567, 0.125, "001", "2026-12-13", "첫 줄\n둘째 줄"),)
        ws.Range("A3:F3").Value = (("나", 2500.5, 0.5, "010-1234", "2026-01-05", long_text.strip()),)
        ws.Range("A4").Value = "합계"
        ws.Range("B4").Formula = "=SUM(B2:B3)"
        ws.Range("C4").Formula = "=AVERAGE(C2:C3)"
        ws.Range("B2").NumberFormat = "#,##0"
        ws.Range("B3:B4").NumberFormat = "#,##0.00"
        ws.Range("C2").NumberFormat = "0.0%"
        ws.Range("C3:C4").NumberFormat = "0%"
        ws.Range("E2:E3").NumberFormat = "yyyy-mm-dd"
        hd = ws.Range("A1:F1")
        hd.Font.Bold = True
        hd.Font.Color = 0xFFFFFF
        hd.Interior.Color = 0x794E1F  # BGR = #1F4E79
        hd.HorizontalAlignment = -4108
        ws.Range("A1:F4").Borders.LineStyle = 1
        ws.Range("F2:F3").WrapText = True
        ws.Range("A5:C5").Merge()
        ws.Range("A5").Value = "병합 칸"
        ws.Rows(5).RowHeight = 30
        ws.Columns(2).ColumnWidth = 22
        ws.Columns(6).ColumnWidth = 40
        b_px, f_px, sum_v = round(ws.Columns(2).Width / 0.75), round(ws.Columns(6).Width / 0.75), ws.Range("B4").Value2
        check("숨은 Excel 의 복사가 클립보드에 올라왔다", office_copy(lambda: ws.Range("A1:F5").Copy()))
        sheet_open(env, "zlivex1")
        r = sheet_paste(env, 0, 0)
        d = sheet_dump(env)
        C = lambda k: cell_of(d, k)  # noqa: E731
        check("붙여넣기를 화면이 받았다(기본 처리 막음)", r["pd"], r)
        info("클립보드", f"형식 {len(r['clip']['fmts'])}개 · 글 {r['clip']['p']}자 · HTML {r['clip']['h']}자 · 그림 {r['clip']['png']}바이트 · 서버 호출 {[(c['k'], (c['res'] or {}).get('ok'), (c['res'] or {}).get('reason')) for c in r['calls']]}")
        check("머리글 - 굵게 · 채움 #1F4E79 · 흰 글자 · 가운데", C("A1").get("v") == "품목" and C("A1").get("b") is True and C("A1").get("fill") == "#1F4E79" and C("A1").get("color") == "#FFFFFF" and C("A1").get("align") == "center", C("A1"))
        check("천 단위 쉼표 칸 = 숫자 1234567 + 형식 #,##0", C("B2").get("v") == 1234567 and C("B2").get("fmt") == "#,##0", C("B2"))
        check("소수 둘째 자리 칸 = 숫자 2500.5 + 형식 #,##0.00", C("B3").get("v") == 2500.5 and C("B3").get("fmt") == "#,##0.00", C("B3"))
        check("백분율 칸 = 숫자 0.125 + 형식 0.0%", C("C2").get("v") == 0.125 and C("C2").get("fmt") == "0.0%", C("C2"))
        check("글 서식 칸 '001' · '010-1234' 가 글로 남는다(앞의 0 유지)", C("D2").get("v") == "001" and C("D3").get("v") == "010-1234", [C("D2"), C("D3")])
        e2 = C("E2")
        check("날짜 칸 - 날짜 형식(yyyy-mm-dd) 숫자이거나 글 '2026-12-13'", e2.get("v") == "2026-12-13" or (isinstance(e2.get("v"), (int, float)) and "yy" in str(e2.get("fmt", "")).lower()), e2)
        check("칸 안 줄바꿈(Alt+Enter) = 줄바꿈 하나", C("F2").get("v") == "첫 줄\n둘째 줄", C("F2"))
        check("긴 글 칸 = 줄 갈림 없이 원문 그대로", C("F3").get("v") == long_text.strip(), repr(C("F3").get("v"))[:200])
        check("수식 = SUM(B2:B3) · AVERAGE(C2:C3) 가 수식으로", C("B4").get("f") == "=SUM(B2:B3)" and C("C4").get("f") == "=AVERAGE(C2:C3)", [C("B4"), C("C4")])
        check("수식 값 = 엑셀 계산값", abs(float(C("B4").get("v") or 0) - float(sum_v)) < 1e-6, [C("B4"), sum_v])
        check("알림 '엑셀 수식 2개를 같이 붙였습니다'", "수식 2개" in d["toast"], d["toast"])
        check("테두리가 칸에 있다(B2)", bool(C("B2").get("bd")), C("B2"))
        check("병합 A5:C5", "A5:C5" in d["merges"], d["merges"])
        check("행 높이 5행 = 40px(30pt)", abs(float(d["rows"].get("5", 0)) - 40) <= 2, d["rows"])
        check(f"열 너비 B = {b_px}px · F = {f_px}px(엑셀 값)", abs(float(d["cols"].get("B", 0)) - b_px) <= 3 and abs(float(d["cols"].get("F", 0)) - f_px) <= 3, d["cols"])
        # ---- X2 다른 자리(C3)에 붙이면 수식 참조가 옮겨진다
        office_copy(lambda: ws.Range("A1:F5").Copy())
        sheet_open(env, "zlivex2")
        sheet_paste(env, 2, 2)
        d = sheet_dump(env)
        check("C3 에 붙이면 수식 참조가 그 자리로(D6 = SUM(D4:D5) · E6 = AVERAGE(E4:E5))", cell_of(d, "D6").get("f") == "=SUM(D4:D5)" and cell_of(d, "E6").get("f") == "=AVERAGE(E4:E5)", [cell_of(d, "D6"), cell_of(d, "E6")])
        check("C3 에 붙인 병합 = C7:E7", "C7:E7" in d["merges"], d["merges"])
        # ---- X1b 일반 서식 칸에 ' 로 적은 글 '0012(PG-185 x:str) - Excel HTML 의 td 가 글임을 어떻게 적는지 본다(FAIL 이어도 알려진 한계 후보 - INFO 의 td 원문이 목적)
        ws.Range("H1").Value = "코드2"
        ws.Range("H2").Value = "'0012"
        office_copy(lambda: ws.Range("H1:H2").Copy())
        sheet_open(env, "zlivex1s")
        r = sheet_paste(env, 0, 0)
        d = sheet_dump(env)
        raw = (env.work / "clips" / f"{r['n']:02d}.html").read_text(encoding="utf-8") if (env.work / "clips" / f"{r['n']:02d}.html").is_file() else ""
        tds = re.findall(r"<td\b[^>]*>(?:(?!</td>).)*0012(?:(?!</td>).)*</td>", raw, re.S | re.I)
        info("일반 서식 '0012 칸의 td 원문", (tds[0] if tds else "0012 가 든 td 없음 · HTML " + str(len(raw)) + "자").replace("\r", "").replace("\n", " ")[:600])
        check("시트 값 글 0012 · 앞의 0 유지(일반 서식 칸에 ' 로 적은 글)", cell_of(d, "A2").get("v") == "0012", cell_of(d, "A2"))
        own.CutCopyMode = False

        # ---- X3 시트 → Excel(만든 시트)
        group("시트 → Excel (만든 시트)")
        cells = {"A1": {"v": "품목", "b": True, "fill": "#1F4E79", "color": "#FFFFFF", "align": "center"}, "B1": {"v": "금액", "b": True}, "C1": "코드", "D1": "비고",
                 "A2": "가", "B2": {"v": 1200, "fmt": "#,##0", "bd": "#000000", "b": True}, "C2": "0123", "D2": {"v": "첫 줄\n둘째 줄", "wrap": True},
                 "A3": "나", "B3": {"v": 0.25, "fmt": "0.0%"}, "C3": "A-7", "D3": {"v": "기울임", "i": True, "color": "#C00000"},
                 "A4": "합", "B4": {"f": "=SUM(B2:B3)", "v": 1200.25}, "A5": {"v": "병합", "align": "center"}}
        sheet_open(env, "zlivex3", cells, cols={"B": 150}, rows={"2": 40}, merges=["A5:C5"])
        env.cdp.ev(SHEET_PRE + "for (let i = 0; i < 50 && !(sh().cells.B4 && sh().cells.B4.v === 1200.25); i++) await w(100); return 1;")
        c = sheet_copy(env, 0, 0, 4, 3)
        check("복사를 화면이 처리했다 · HTML 에 표식(data-nexa-clip)", c["pd"] and "data-nexa-clip" in c["h"], {"pd": c["pd"], "h": c["h"][:200]})
        xls = [x for x in c["calls"] if x["k"] == "clip-xls"]
        check("팔레트 밖 글자색(D3 #C00000) · 수식 모두 x:fmla → 서버가 'NexaSlide XML Spreadsheet' 만 덧붙임 · 'XML Spreadsheet' 없음(Excel 이 HTML 을 읽게 - E6)", any((x["res"] or {}).get("ok") for x in xls) and xls_format_ok(c["fmts"], True), {"calls": c["calls"], "fmts": c["fmts"]})
        check("HTML 의 B4 에 x:fmla=\"=SUM(B2:B3)\"(표 왼쪽 위 = A1 기준)", 'x:fmla="=SUM(B2:B3)"' in c["h"], c["h"][c["h"].find("x:fmla") - 40:c["h"].find("x:fmla") + 60] if "x:fmla" in c["h"] else "x:fmla 없음")
        ws2 = wb.Worksheets.Add()
        ws2.Activate()
        ws2.Range("A1").Select()
        clip_guard("Office 붙이기 전")
        ws2.Paste()
        g = lambda addr: ws2.Range(addr)  # noqa: E731
        check("A1 글 · 굵게 · 채움 #1F4E79 · 흰 글자", g("A1").Value2 == "품목" and bool(g("A1").Font.Bold) and bgr_hex(g("A1").Interior.Color) == "#1F4E79" and bgr_hex(g("A1").Font.Color) == "#FFFFFF",
              [g("A1").Value2, g("A1").Font.Bold, bgr_hex(g("A1").Interior.Color), bgr_hex(g("A1").Font.Color)])
        check("B2 숫자 1200 + 표시 형식 #,##0 + 굵게", g("B2").Value2 == 1200 and g("B2").NumberFormat == "#,##0" and bool(g("B2").Font.Bold), [g("B2").Value2, g("B2").NumberFormat])
        check("B2 테두리 네 변", all(g("B2").Borders(k).LineStyle != -4142 for k in (7, 8, 9, 10)), [g("B2").Borders(k).LineStyle for k in (7, 8, 9, 10)])
        check("B3 숫자 0.25 + 표시 형식 0.0%", g("B3").Value2 == 0.25 and g("B3").NumberFormat == "0.0%", [g("B3").Value2, g("B3").NumberFormat])
        check("C2 '0123' 이 글로(앞의 0 유지)", g("C2").Value2 == "0123", repr(g("C2").Value2))
        check("D2 칸 안 줄바꿈이 한 칸에(아래 행이 밀리지 않음)", str(g("D2").Value2).replace("\r", "") == "첫 줄\n둘째 줄" and g("A3").Value2 == "나", [repr(g("D2").Value2), g("A3").Value2])
        check("D3 기울임 + 글자색 #C00000", bool(g("D3").Font.Italic) and bgr_hex(g("D3").Font.Color) == "#C00000", [g("D3").Font.Italic, bgr_hex(g("D3").Font.Color)])
        check("B4 가 수식으로(=SUM(B2:B3)) · 값 1200.25", g("B4").Formula == "=SUM(B2:B3)" and abs(g("B4").Value2 - 1200.25) < 1e-9, [g("B4").Formula, g("B4").Value2])
        check("A5:C5 병합", bool(g("A5").MergeCells) and g("A5").MergeArea.Address == "$A$5:$C$5", [g("A5").MergeCells, g("A5").MergeArea.Address])
        info("열 너비 · 행 높이", f"B 열 {ws2.Columns(2).Width}pt(시트 112.5pt) · 2행 {ws2.Rows(2).RowHeight}pt(시트 30pt) - Excel 의 기본 붙여넣기는 열 너비 · 행 높이를 옮기지 않는다(Excel 끼리도 같다 - 판정하지 않음)")

        # ---- X3d 같은 클립보드를 다른 시트 문서에 → 'NexaSlide XML Spreadsheet' 에서 수식째(/api/clip-sheet 가 XLSN 도 읽음 · 0.25.215)
        group("시트 → 시트(다른 문서 · Excel 몫이 아닌 형식의 수식)")
        sheet_open(env, "zlivex3d")
        r = sheet_paste(env, 0, 0)
        d = sheet_dump(env)
        b4 = cell_of(d, "B4")
        info("붙여넣기", f"클립 {r['n']:02d} · 형식 {r['clip']['fmts']} · 서버 호출 {[(x['k'], (x['res'] or {}).get('ok'), (x['res'] or {}).get('reason')) for x in r['calls']]} · 알림 '{d['toast']}'")
        check("B4 = 수식 =SUM(B2:B3) · 값 1200.25(XLSN 에서 읽음)", b4.get("f") == "=SUM(B2:B3)" and abs(float(b4.get("v") or 0) - 1200.25) < 1e-9, b4)

        # ---- X3b 팔레트 색만 쓰는 범위(A1:C4 - D3 #C00000 빼고) → 전처럼 'XML Spreadsheet'(수식 R1C1)
        group("시트 → Excel (팔레트 색만 · XML Spreadsheet)")
        sheet_open(env, "zlivex3b", cells, cols={"B": 150}, rows={"2": 40}, merges=["A5:C5"])
        env.cdp.ev(SHEET_PRE + "for (let i = 0; i < 50 && !(sh().cells.B4 && sh().cells.B4.v === 1200.25); i++) await w(100); return 1;")
        c = sheet_copy(env, 0, 0, 3, 2)
        xls = [x for x in c["calls"] if x["k"] == "clip-xls"]
        check("팔레트 색만(흰 글자) → 'XML Spreadsheet' · 'NexaSlide XML Spreadsheet' 없음", any((x["res"] or {}).get("ok") for x in xls) and xls_format_ok(c["fmts"], False), {"calls": c["calls"], "fmts": c["fmts"]})
        ws3 = wb.Worksheets.Add()
        ws3.Activate()
        ws3.Range("A1").Select()
        clip_guard("Office 붙이기 전")
        ws3.Paste()
        g3 = lambda addr: ws3.Range(addr)  # noqa: E731
        check("A1 흰 글자 · B4 수식 =SUM(B2:B3)", bgr_hex(g3("A1").Font.Color) == "#FFFFFF" and g3("B4").Formula == "=SUM(B2:B3)", [bgr_hex(g3("A1").Font.Color), g3("B4").Formula])

        # ---- X3c 절대 참조 수식 + 팔레트 밖 글자색 → x:fmla 로 못 보내 XML Spreadsheet(수식 맞음 · 글자색은 팔레트 색 = 알려진 한계)
        group("시트 → Excel (절대 참조 + #C00000 · 알려진 한계)")
        sheet_open(env, "zlivex3c", {"A1": 1, "A2": 2, "A3": {"f": "=$A$1+A2", "v": 3, "color": "#C00000"}})
        env.cdp.ev(SHEET_PRE + "for (let i = 0; i < 50 && !(sh().cells.A3 && sh().cells.A3.v === 3); i++) await w(100); return 1;")
        c = sheet_copy(env, 0, 0, 2, 0)
        check("절대 참조 수식이 있으면 'XML Spreadsheet'(수식을 R1C1 로 바르게) · HTML 에 그 칸 x:fmla 없음", xls_format_ok(c["fmts"], False) and "x:fmla" not in c["h"], {"fmts": c["fmts"], "fmla": "x:fmla" in c["h"]})
        ws4 = wb.Worksheets.Add()
        ws4.Activate()
        ws4.Range("A1").Select()
        clip_guard("Office 붙이기 전")
        ws4.Paste()
        check("A3 수식 =$A$1+A2 · 값 3", ws4.Range("A3").Formula == "=$A$1+A2" and ws4.Range("A3").Value2 == 3, [ws4.Range("A3").Formula, ws4.Range("A3").Value2])
        info("A3 글자색(알려진 한계 - XML Spreadsheet 글자색은 56색 팔레트로)", f"{bgr_hex(ws4.Range('A3').Font.Color)} (원래 #C00000 · 기대 #FF0000)")

        # ---- X5 Excel(만든 표) → 슬라이드 · 페이지 (PG-145 T1 · 0.25.217) + F12(Excel 한 칸 → 슬라이드)
        group("Excel → 슬라이드 · 페이지")
        ws5 = wb.Worksheets.Add()
        ws5.Range("A1:C3").Value = (("항목", "수량", "비고"), ("가", 10, "첫째"), ("나", 20, "둘째"))
        h5 = ws5.Range("A1:C1")
        h5.Font.Bold = True
        h5.Font.Color = 0xFFFFFF
        h5.Interior.Color = 0x794E1F  # #1F4E79
        ws5.Range("A1:C4").Borders.LineStyle = 1
        ws5.Range("A4:C4").Merge()
        ws5.Range("A4").Value = "병합 줄"
        rng5 = ws5.Range("A1:C4")
        check("숨은 Excel 의 복사가 클립보드에 올라왔다(A1:C4)", office_copy(lambda: rng5.Copy()))
        slide_open(env, "zlivexs1", [])
        r = env.paste("document.body", SLIDE_PRE + "await esc();")
        d = slide_dump(env)
        tob = [e for e in d["els"] if e.get("type") == "table-obj"]
        info("Excel 범위 → 슬라이드", f"클립 {r['n']:02d} · 형식 {len(r['clip']['fmts'])}개 · 호출 {[(c['k'], (c['res'] or {}).get('ok')) for c in r['calls']]} · 요소 {[e.get('type') for e in d['els']]} · 알림 '{d['toast'][:80]}'")
        check("Excel 범위 → 슬라이드 = 표 객체 하나 · 4행 × 3열", len(d["els"]) == 1 and len(tob) == 1 and len(tob[0].get("rows") or []) == 4 and len(tob[0]["rows"][0]["cells"]) == 3, [(e.get("type"), len(e.get("rows") or [])) for e in d["els"]])
        if tob:
            rw = tob[0]["rows"]
            h0, m0 = tcell(rw[0]["cells"][0]), tcell(rw[3]["cells"][0])
            check("머리 칸 '항목' · 채움 #1F4E79 · 흰 글자 · 굵게", sq(h0.get("v")) == "항목" and str(h0.get("fill", "")).upper() == "#1F4E79" and str(h0.get("color", "")).upper() == "#FFFFFF" and bool(h0.get("bold")), h0)
            check("값 칸 B2 = 10 · C3 = '둘째'", sq(tcell(rw[1]["cells"][1]).get("v")) == "10" and sq(tcell(rw[2]["cells"][2]).get("v")) == "둘째", [rw[1]["cells"], rw[2]["cells"]])
            check("병합 줄 A4:C4 = 첫 칸 span [1, 3]", sq(m0.get("v")) == "병합줄" and list(m0.get("span") or []) == [1, 3], m0)
        office_copy(lambda: ws5.Range("B2").Copy())
        slide_open(env, "zlivexs2", [])
        r = env.paste("document.body", SLIDE_PRE + "await esc();")
        d = slide_dump(env)
        info("Excel 한 칸(B2) → 슬라이드 (F12 판정)", f"형식 {r['clip']['fmts']} · 그림 {r['clip']['png']}바이트 · 호출 {[(c['k'], (c['res'] or {}).get('ok')) for c in r['calls']]} · 요소 {[(e.get('type'), el_texts(e)) for e in d['els']]}")
        check("Excel 한 칸 → 슬라이드 = 그림이 아니라 글 '10'(F12 판정)", len(d["els"]) == 1 and d["els"][0].get("type") != "image" and sq(" ".join(el_texts(d["els"][0]))) == "10", [(e.get("type"), el_texts(e)) for e in d["els"]])
        office_copy(lambda: rng5.Copy())
        page_open(env, "zlivexp1", [{"id": "b01", "type": "p", "runs": [{"t": "앞"}]}, {"id": "b02", "type": "p", "runs": [{"t": "뒤"}]}])
        r = env.paste("document.activeElement", PAGE_PRE + "await esc(); await caretIn('b02', 0);")
        d = page_dump(env)
        tbs = [b for b in d["blocks"] if b.get("type") == "table"]
        info("Excel 범위 → 페이지", f"블록 {[b.get('type') for b in d['blocks']]} · 개체 {len(d['objects'])} · 알림 '{d['toast'][:80]}'")
        check("Excel 범위 → 페이지 = 표 블록 하나 · 4행 · 머리 글", len(tbs) == 1 and len(tbs[0].get("rows") or []) == 4 and [pcell_text(c) for c in tbs[0]["rows"][0]["cells"]] == ["항목", "수량", "비고"], tbs[:1] or d["blocks"])
        if tbs:
            p0, p3 = tbs[0]["rows"][0]["cells"][0], tbs[0]["rows"][3]["cells"][0]
            check("머리 칸 채움 #1F4E79 · 병합 줄 colspan 3", str(p0.get("fill", "")).upper() == "#1F4E79" and p3.get("colspan") == 3 and pcell_text(p3) == "병합줄", [{k: v for k, v in p0.items() if k != "blocks"}, {k: v for k, v in p3.items() if k != "blocks"}])

        # ---- X6 골라 붙여넣기(Ctrl+Alt+V) 실물 - 슬라이드 [그림으로] · [글로] · 페이지 [표로] 를 표 칸 · 글 상자 안에서(F9 판정 info)
        group("골라 붙여넣기(Ctrl+Alt+V) · Excel 범위")
        office_copy(lambda: rng5.Copy())
        slide_open(env, "zlivexv1", [])
        g = env.special(SLIDE_PRE + "await esc();", "picture")
        d = slide_dump(env)
        info("슬라이드 Ctrl+Alt+V 창 항목", f"{g['opts']} · 알림 '{g['toast'][:60]}'")
        check("슬라이드 Ctrl+Alt+V 창 = 표로 · 그림으로 · 글로", g["opts"][:1] == ["default"] and "picture" in g["opts"] and "text" in g["opts"], g)
        check("[그림으로] → 그림 요소 하나", [e.get("type") for e in d["els"]] == ["image"], [e.get("type") for e in d["els"]])
        slide_open(env, "zlivexv2", [])
        g = env.special(SLIDE_PRE + "await esc();", "text")
        d = slide_dump(env)
        check("[글로] → 글 상자 하나(표 글이 들어감)", [e.get("type") for e in d["els"]] == ["text"] and "항목" in sq(" ".join(el_texts(d["els"][0]))) and "병합줄" in sq(" ".join(el_texts(d["els"][0]))), [(e.get("type"), el_texts(e)) for e in d["els"]])
        slide_open(env, "zlivexv3", [{"id": "T", "type": "table-obj", "x": 100, "y": 100, "w": 400, "h": 120, "cols": [{"w": 1}, {"w": 1}], "rows": [{"h": 60, "cells": ["ㄱ", "ㄴ"]}, {"h": 60, "cells": ["ㄷ", "ㄹ"]}]}])
        g = env.special(SLIDE_PRE + "await esc(); await down('T'); await w(200);", "default")
        d = slide_dump(env)
        tT = next((e for e in d["els"] if e.get("id") == "T"), {})
        check("슬라이드 표 객체만 고른 채(칸은 안 고름) [표로] = 새 표 객체 · 고른 표는 그대로(F9 - 칸을 고르면 그 칸에)", len(d["els"]) == 2 and [tcell(x).get("v") for rr in tT.get("rows") or [] for x in rr["cells"]] == ["ㄱ", "ㄴ", "ㄷ", "ㄹ"] and any(e.get("type") == "table-obj" and e.get("id") != "T" for e in d["els"]),
              [(e.get("id"), e.get("type")) for e in d["els"]])
        info("슬라이드 표 객체를 고른 채 Ctrl+Alt+V [표로] (F9 판정)", f"요소 {[(e.get('id'), e.get('type'), len(e.get('rows') or [])) for e in d['els']]} · 원래 표 칸 {[tcell(x).get('v') for rr in (next((e for e in d['els'] if e.get('id') == 'T'), {}).get('rows') or []) for x in rr['cells']]} · 알림 '{d['toast'][:60]}'")
        pg_f9 = [{"id": "b01", "type": "p", "runs": [{"t": "첫 문단"}]},
                 {"id": "tt", "type": "table", "cols": [50, 50], "rows": [{"id": "r1", "cells": [{"id": "c11", "blocks": [{"id": "q11", "type": "p", "runs": [{"t": "칸"}]}]}, {"id": "c12", "blocks": [{"id": "q12", "type": "p", "runs": [{"t": "옆"}]}]}]}]},
                 {"id": "b02", "type": "p", "runs": [{"t": "가운데 문단"}]}, {"id": "b03", "type": "p", "runs": [{"t": "끝 문단"}]}]
        box_f9 = [{"id": "BX", "type": "shape", "shape": "rect", "anchor": "b01", "rel": "page", "x": 30, "y": 60, "w": 60, "h": 25, "line": {"c": "#333333", "w": 1}, "blocks": [{"id": "bq", "type": "p", "runs": [{"t": "상자 글"}]}]}]
        for where, pre in (("본문 가운데 문단", "await caretIn('b02', 0);"), ("표 칸 안", "await cellCaret('c11', true);"), ("글 상자 안", "await boxCaret('BX');")):
            page_open(env, "zlivexv4", pg_f9, box_f9)
            g = env.special(PAGE_PRE + "await esc(); " + pre, "default")
            d = page_dump(env)
            seq = [(b.get("id"), b.get("type"), len(b.get("rows") or [])) for b in d["blocks"]]
            inner = [c.get("id") for b in d["blocks"] if b.get("type") == "table" for rr in b.get("rows") or [] for c in rr.get("cells") or [] if any(x.get("type") == "table" for x in c.get("blocks") or [])]
            info(f"페이지 Ctrl+Alt+V [표로] · {where} (F9 판정)", f"창 {g['opts']} · 블록 차례 {seq} · 표 속 표 칸 {inner} · 개체 {[(o.get('id'), len(o.get('blocks') or [])) for o in d['objects']]} · 알림 '{d['toast'][:60]}'")
            tt_cells = [pcell_text(c) for b in d["blocks"] if b.get("id") == "tt" for rr in b.get("rows") or [] for c in rr.get("cells") or []]
            if where == "표 칸 안":
                check("페이지 표 칸 안 Ctrl+Alt+V [표로] = 그 칸부터 글 격자(Ctrl+V 와 같음 · 새 표 블록 · 표 속 표 없음 - F9 0.25.218)", [b.get("type") for b in d["blocks"]].count("table") == 1 and not inner and bool(tt_cells) and tt_cells[0] == "항목", {"seq": seq, "tt": tt_cells[:8], "inner": inner})
            if where == "글 상자 안":
                check("페이지 글 상자 안 Ctrl+Alt+V = 창이 뜸 · [표로] 꺼짐(까닭 '글 상자 안에는 표를 넣을 수 없습니다') · 문서 그대로(F9 0.25.218)", bool(g["opts"]) and "글 상자 안에는 표를" in (g["off"].get("default") or "") and [b.get("id") for b in d["blocks"]] == ["b01", "tt", "b02", "b03"], {"opts": g["opts"], "off": g["off"], "seq": seq})
            if where == "본문 가운데 문단":
                ids = [b.get("id") for b in d["blocks"]]
                new_t = [i for i, b in enumerate(d["blocks"]) if b.get("type") == "table" and b.get("id") != "tt"]
                check("페이지 본문 Ctrl+Alt+V [표로] = 새 표가 커서 자리(가운데 문단 앞뒤)에", len(new_t) == 1 and ids.index("b02") - 1 <= new_t[0] <= ids.index("b02") + 1, seq)

        # ---- X7 슬라이드 · 페이지 → Excel (PG-145 T1)
        group("슬라이드 · 페이지 → Excel")
        st_els = [{"id": "T", "type": "table-obj", "x": 100, "y": 100, "w": 480, "h": 150, "cols": [{"w": 1}, {"w": 2}],
                   "rows": [{"h": 50, "cells": [{"v": "항목", "fill": "#1F4E79", "color": "#FFFFFF", "bold": True}, {"v": "내용", "fill": "#1F4E79", "color": "#FFFFFF", "bold": True}]},
                            {"h": 50, "cells": ["가", {"v": "빨강", "color": "#C00000"}]}, {"h": 50, "cells": [{"v": "합친 줄", "span": [1, 2]}, ""]}]},
                  {"id": "X", "type": "text", "x": 100, "y": 300, "w": 400, "h": 50, "text": "슬라이드 글"}]
        slide_open(env, "zlivese", st_els)
        c = env.copy("document.body", SLIDE_PRE + "await esc(); await down('T');")
        check("슬라이드 표 객체 복사를 화면이 처리했다(HTML 에 표)", c["pd"] and "<table" in c["h"], {"pd": c["pd"], "h": c["h"][:200]})
        ws7 = wb.Worksheets.Add()
        ws7.Activate()
        ws7.Range("A1").Select()
        clip_guard("Office 붙이기 전")
        ws7.Paste()
        g7 = lambda addr: ws7.Range(addr)  # noqa: E731
        info("슬라이드 표 → Excel", f"A1:B3 = {[[g7(a).Value2 for a in rw] for rw in (('A1', 'B1'), ('A2', 'B2'), ('A3', 'B3'))]} · 형식 {c['fmts']}")
        check("슬라이드 표 → Excel 칸 글(A1 '항목' · B2 '빨강' · A3 '합친 줄')", g7("A1").Value2 == "항목" and g7("B2").Value2 == "빨강" and g7("A3").Value2 == "합친 줄", [g7("A1").Value2, g7("B2").Value2, g7("A3").Value2])
        check("머리 칸 채움 #1F4E79 · 흰 글자 · 굵게", bgr_hex(g7("A1").Interior.Color) == "#1F4E79" and bgr_hex(g7("A1").Font.Color) == "#FFFFFF" and bool(g7("A1").Font.Bold), [bgr_hex(g7("A1").Interior.Color), bgr_hex(g7("A1").Font.Color), g7("A1").Font.Bold])
        check("B2 글자색 #C00000 · 합친 줄 A3:B3 병합", bgr_hex(g7("B2").Font.Color) == "#C00000" and bool(g7("A3").MergeCells) and g7("A3").MergeArea.Address == "$A$3:$B$3", [bgr_hex(g7("B2").Font.Color), g7("A3").MergeCells, g7("A3").MergeArea.Address])
        tc7 = lambda i, ps, **k: {"id": i, **k, "blocks": [{"id": i + p_[0], "type": "p", "runs": [{"t": p_[1]}]} for p_ in ps]}  # noqa: E731
        pt7 = {"id": "pt", "type": "table", "cols": [40, 60], "rows": [
            {"id": "pr1", "head": True, "cells": [tc7("a1", [("x", "머리 1")], fill="#FFEEAA"), tc7("a2", [("x", "머리 2")])]},
            {"id": "pr2", "cells": [tc7("b1", [("x", "첫 줄"), ("y", "둘째 줄")]), tc7("b2", [("x", "옆 칸")])]},
            {"id": "pr3", "cells": [tc7("c1", [("x", "합친 칸")], colspan=2)]}]}
        page_open(env, "zlivepe", [{"id": "w01", "type": "p", "runs": [{"t": "표 앞"}]}, pt7, {"id": "w02", "type": "p", "runs": [{"t": "표 뒤"}]}])
        c = env.copy("null", PAGE_PRE + "await esc(); await caretIn('w01', 0); S.csel = { tid: 'pt', ids: ['a1', 'a2', 'b1', 'b2', 'c1'], a: 'a1' };")
        env.cdp.ev("if (window.NexaPageEditor) NexaPageEditor.S.csel = null; return 1;")
        check("페이지 표 칸 범위 복사를 화면이 처리했다(HTML 에 표)", c["pd"] and "<table" in c["h"], {"pd": c["pd"], "h": c["h"][:200]})
        ws8 = wb.Worksheets.Add()
        ws8.Activate()
        ws8.Range("A1").Select()
        clip_guard("Office 붙이기 전")
        ws8.Paste()
        g8 = lambda addr: ws8.Range(addr)  # noqa: E731
        info("페이지 표 → Excel", f"A1:B4 = {[[g8(a).Value2 for a in rw] for rw in (('A1', 'B1'), ('A2', 'B2'), ('A3', 'B3'), ('A4', 'B4'))]}")
        check("페이지 표 → Excel 칸 글(A1 '머리 1' · B2 '옆 칸')", g8("A1").Value2 == "머리 1" and g8("B2").Value2 == "옆 칸", [g8("A1").Value2, g8("B2").Value2])
        check("칸 안 두 문단이 한 칸에(같은 칸 줄바꿈 - DP-P91 · 아래 행이 밀리지 않음)", str(g8("A2").Value2 or "").replace("\r", "").split("\n") == ["첫 줄", "둘째 줄"] and g8("A3").Value2 == "합친 칸", [repr(g8("A2").Value2), g8("A3").Value2])
        check("머리 칸 채움 #FFEEAA · 합친 칸 A3:B3 병합", bgr_hex(g8("A1").Interior.Color) == "#FFEEAA" and bool(g8("A3").MergeCells) and g8("A3").MergeArea.Address == "$A$3:$B$3", [bgr_hex(g8("A1").Interior.Color), g8("A3").MergeCells, g8("A3").MergeArea.Address])

        # ---- X8 잘라내기 실물 - 슬라이드 표 객체 잘라내기 → Excel (⑧)
        group("잘라내기 → Excel")
        slide_open(env, "zlivecut", st_els)
        c = env.copy("document.body", SLIDE_PRE + "await esc(); await down('T');", kind="cut")
        left = env.cdp.ev(SLIDE_PRE + "return els().map((e) => e.id);")
        check("슬라이드 표 객체 잘라내기 = 화면이 처리 · 표가 슬라이드에서 빠짐(글 상자는 남음)", c["pd"] and left == ["X"], {"pd": c["pd"], "left": left})
        ws9 = wb.Worksheets.Add()
        ws9.Activate()
        ws9.Range("A1").Select()
        clip_guard("Office 붙이기 전")
        ws9.Paste()
        check("잘라낸 표 → Excel 칸 글 · 머리 채움", ws9.Range("A1").Value2 == "항목" and ws9.Range("B2").Value2 == "빨강" and bgr_hex(ws9.Range("A1").Interior.Color) == "#1F4E79", [ws9.Range("A1").Value2, ws9.Range("B2").Value2, bgr_hex(ws9.Range("A1").Interior.Color)])
        own.CutCopyMode = False

        # ---- X4 사용자 파일(열려 있는 것) - 범위를 그대로 붙여 Excel 의 사실과 칸마다 대조 + 시트 → Excel 왕복
        if not a.xlsx:
            return
        group("Excel(준 파일) → 시트 → Excel")
        if book is None:
            skip("준 엑셀 파일", "Excel 에 열려 있지 않다(열어 두면 그 창에서 복사만 한다)")
            return
        saved0, n_deck = book.Saved, 0
        sig0 = doc_sig("excel", book)
        for sheet in book.Worksheets:
            u = sheet.UsedRange
            nc = min(u.Columns.Count, 40)
            rows = [r for r in range(u.Row, u.Row + u.Rows.Count) if not (sheet.FilterMode and sheet.Rows(r).Hidden)][:a.rows]
            nr = len(rows)
            if nr * nc < 4:
                continue
            n_deck += 1
            name = f"시트 {n_deck}({nr}×{nc}{' · 필터로 숨은 행 빼고' if sheet.FilterMode else ''})"
            truth, merges = xl_truth(sheet, rows, u.Column, nc)
            saved_note("준 Excel 파일", book, f"{name} 사실 읽기")
            office_copy(lambda: sheet.Range(sheet.Cells(rows[0], u.Column), sheet.Cells(rows[-1], u.Column + nc - 1)).Copy())
            sheet_open(env, f"zliveu{n_deck}")
            r = sheet_paste(env, 0, 0)
            d = sheet_dump(env)
            n_f = sum(1 for t in truth.values() if t["f"])
            got_f = sum(1 for v in d["cells"].values() if isinstance(v, dict) and v.get("f"))
            info(name, f"클립 {r['n']:02d} · HTML {r['clip']['h']}자 · 병합 {len(merges)} · 수식 {n_f} → 시트 수식 {got_f} · 알림 '{d['toast']}'")
            report_grid(f"{name} Excel → 시트", compare_grid(truth, merges, d), nr * nc)
            check(f"{name} 수식 칸 수 같음", n_f == got_f, f"엑셀 {n_f} · 시트 {got_f}")
            # 왕복: 방금 붙인 범위를 시트에서 복사 → 숨은 Excel 새 시트에 붙여 원본 사실과 대조
            c = sheet_copy(env, 0, 0, nr - 1, nc - 1)
            wsr = wb.Worksheets.Add()
            wsr.Activate()
            wsr.Range("A1").Select()
            clip_guard("Office 붙이기 전")
            wsr.Paste()
            back, back_m = xl_truth(wsr, list(range(1, nr + 1)), 1, nc)
            fake = {"cells": {key(i, j): {"v": t["v"], "b": t["b"], "fill": t["fill"]} for (i, j), t in back.items()}, "merges": [f"{key(a1, b1)}:{key(a2, b2)}" for a1, b1, a2, b2 in back_m]}
            report_grid(f"{name} 왕복(Excel → 시트 → Excel)", compare_grid(truth, merges, fake), nr * nc)
            xl_app.CutCopyMode = False
            saved_note("준 Excel 파일", book, f"{name} 복사 · 왕복")
        keep_saved("준 Excel 파일", book, saved0, sig0, doc_sig("excel", book))
    finally:
        try:
            own.CutCopyMode = False
            for b in list(own.Workbooks):
                b.Close(False)
            own.Quit()
        except Exception as e:  # noqa: BLE001
            print("숨은 Excel 정리 실패:", e)


# ---------------------------------------------------------------- 슬라이드 · 페이지 화면 도우미
JS_BASE = "const w = (n) => new Promise((r) => setTimeout(r, n)); const q = (s) => document.querySelector(s); const qa = (s) => [...document.querySelectorAll(s)];" \
          " const KD = (k, o, t) => (t || document).dispatchEvent(new KeyboardEvent('keydown', { key: k, bubbles: true, cancelable: true, ...(o || {}) }));" \
          " const toastT = () => (q('#toast') || {}).textContent || '';"
SLIDE_PRE = JS_BASE + " const S = window.NexaStudioLink.S; const els = () => S.deck.slides[S.cur].elements || [];" \
    " const esc = async () => { if (document.activeElement && /^(INPUT|TEXTAREA|SELECT)$/.test(document.activeElement.tagName)) document.activeElement.blur(); if (S.mode !== 'edit') { KD('e'); await w(150); } KD('Escape'); await w(150); KD('Escape'); await w(150); };" \
    " const down = async (id, o) => { const el = q('#host .rs-el[data-id=\"' + id + '\"]'), r = el.getBoundingClientRect(); el.dispatchEvent(new PointerEvent('pointerdown', { bubbles: true, cancelable: true, button: 0, clientX: r.left + 6, clientY: r.top + 6, ...(o || {}) })); window.dispatchEvent(new PointerEvent('pointerup', { bubbles: true })); await w(250); };"
PAGE_PRE = JS_BASE + " const E = window.NexaPageEditor, S = E.S; const B = () => S.deck.blocks || []; const O = () => S.deck.objects || [];" \
    " const esc = async () => { KD('Escape', {}, document.body); await w(150); };" \
    " const caretIn = async (bid, off) => { E.ed.focus(); E.ed.select({ id: bid, off: off || 0 }); await w(200); };" \
    " const down = async (el, o) => { const r = el.getBoundingClientRect(); el.dispatchEvent(new PointerEvent('pointerdown', { bubbles: true, cancelable: true, button: 0, clientX: r.left + Math.min(6, r.width / 2), clientY: r.top + r.height / 2, ...(o || {}) })); window.dispatchEvent(new PointerEvent('pointerup', {})); await w(200); };" \
    " const cellCaret = async (cid, end) => { const td = q('#ed [data-id=\"' + cid + '\"]'); const host = (td && td.querySelector('.pg-cell')) || td; host.focus(); const pp = host.querySelector('[data-id]') || host; const rg = document.createRange(); rg.selectNodeContents(pp); rg.collapse(!end); getSelection().removeAllRanges(); getSelection().addRange(rg); document.dispatchEvent(new Event('selectionchange')); await w(300); };" \
    " const boxCaret = async (id) => { const body = q('.pg-obj[data-id=\"' + id + '\"] .pg-obj-body'); body.focus(); const tgt = body.querySelector('[data-id]') || body; const rg = document.createRange(); rg.selectNodeContents(tgt); rg.collapse(false); getSelection().removeAllRanges(); getSelection().addRange(rg); document.dispatchEvent(new Event('selectionchange')); await w(300); };"
PAGE_READY = "window.NexaPageEditor && NexaPageEditor.S && NexaPageEditor.S.deck && document.querySelector('#ed [data-id]')"
CLEAR_LS = "sessionStorage.clear(); localStorage.removeItem('nexa-clip'); localStorage.removeItem('nexa-clipPng'); localStorage.removeItem('nexa-clipNative'); return 1;"
DECK_W = 1280  # 슬라이드 좌표 너비(px)


def slide_open(env, deck_id, elements):
    env.put({"id": deck_id, "title": deck_id, "slides": [{"id": "s1", "elements": elements}]})
    env.cdp.send("Page.navigate", {"url": "about:blank"})
    time.sleep(0.3)
    env.cdp.nav(f"{env.base}/studio/#{deck_id}/1", "window.NexaStudioLink && NexaStudioLink.S && NexaStudioLink.S.id === '%s' && NexaStudioLink.S.deck && NexaStudioLink.S.deck.slides && document.querySelector('#host .rs-slide, #host .empty')" % deck_id)
    env.cdp.ev(CLEAR_LS)


def slide_dump(env):
    return env.cdp.ev(SLIDE_PRE + "return { els: els(), toast: toastT() };")


def page_open(env, deck_id, blocks, objects=None):
    import page_doc
    doc = page_doc.new_page(deck_id, deck_id)
    doc["blocks"] = blocks
    if objects:
        doc["objects"] = objects
    doc.pop("version", None)
    env.put(doc)
    env.cdp.nav(f"{env.base}/studio/page.html?deck={deck_id}", PAGE_READY)
    env.cdp.ev(CLEAR_LS)


def page_pic(env, name="live-pagepic.png"):
    """작은 PNG 를 격리 서버에 올리고(/api/image) 그 src(assets/images/…)를 돌려준다 - 페이지 그림 블록용."""
    from PIL import Image
    png = env.work / name
    Image.new("RGB", (120, 60), (192, 0, 0)).save(png)
    r = env.api("POST", "/api/image", {"name": name, "type": "image/png", "data": base64.b64encode(png.read_bytes()).decode("ascii")})
    return r["src"]


PAGE_PIC_SEL = PAGE_PRE + "await esc(); E.ed.focus(); E.ed.select({ id: 'g01', off: 1 }, { id: 'g02', off: 0 }); await w(300);"  # 앞 문단 끝 ~ 뒤 문단 처음 = 가운데 블록만(빈 조각은 세지 않음 - F4)


def page_dump(env):
    return env.cdp.ev(PAGE_PRE + "return { blocks: B(), objects: O(), toast: toastT() };")


def sq(s):
    """견줄 때의 글 - 빈칸 · 줄바꿈 · 제어 문자를 뺀다."""
    return re.sub(r"[\s\x00-\x1f ​﻿]+", "", str(s or ""))


def unmark(s):
    """슬라이드 글 표기를 벗긴다(**굵게** · ==강조== · [[색|글]] · __밑줄__ · ~~취소~~ · *기울임*)."""
    s = re.sub(r"\[\[[^|\]]*\|([^\]]*)\]\]", r"\1", str(s or ""))
    return re.sub(r"\*\*|==|__|~~|\*|\^\{|_\{|\}", "", s)


def el_texts(el):
    """슬라이드 요소 하나에 든 글 모두(묶음 자식 · 표 칸 포함)."""
    out = []
    if isinstance(el.get("text"), str):
        out.append(unmark(el["text"]))
    for it in el.get("items") or []:
        out.append(unmark(it if isinstance(it, str) else (it or {}).get("text", "")))
    for row in el.get("rows") or []:
        for c in (row.get("cells") if isinstance(row, dict) else row) or []:
            out.append(unmark(c.get("v", "") if isinstance(c, dict) else c))
    for ch in el.get("children") or []:
        out += el_texts(ch)
    return out


def tcell(x):
    """슬라이드 표 객체 칸 → {v, fill, color, bold, span ...}(글만인 칸은 문자열)."""
    return x if isinstance(x, dict) else {"v": x}


def pcell_text(c):
    """페이지 표 칸 하나의 글(문단 여럿은 이어서)."""
    return sq(" ".join(t for x in (c or {}).get("blocks") or [] for t in block_texts(x)))


def runs_text(b):
    return "".join(r.get("t", "") for r in b.get("runs") or [])


def block_texts(b):
    """페이지 블록 하나에 든 글 모두(표 칸 · 개체 안 문단 포함)."""
    if b.get("type") == "table":
        return [t for r in b.get("rows") or [] for c in r.get("cells") or [] for x in c.get("blocks") or [] for t in block_texts(x)]
    out = [runs_text(b)] if b.get("runs") is not None else []
    for x in b.get("blocks") or []:
        out += block_texts(x)
    return out


def _md5(x):
    return hashlib.md5(str(x).encode("utf-8", "replace")).hexdigest()[:12]


def doc_sig(kind, o):
    """준 파일의 내용 서명(F7) - 읽기만 했는데 저장 상태(Saved)가 바뀌었을 때 내용이 정말 그대로인지 가린다.
    word = (글 해시 · 문단 · 표 · 그림 수) · excel = 시트마다 (이름 · 쓰인 범위 · 수식 해시) · powerpoint = 슬라이드마다 (도형 수 · 글 해시)."""
    if kind == "word":
        return (_md5(o.Content.Text), int(o.Paragraphs.Count), int(o.Tables.Count), int(o.InlineShapes.Count) + int(o.Shapes.Count))
    if kind == "excel":
        return tuple((ws.Name, ws.UsedRange.Address, _md5(ws.UsedRange.Formula)) for ws in o.Worksheets)
    return tuple((int(sl.Shapes.Count), _md5([ppt_text(sh) for sh in sl.Shapes])) for sl in o.Slides)


def saved_note(name, o, stage):
    info(name, f"{stage} 뒤 저장 상태(Saved) = {o.Saved}")


def keep_saved(name, o, saved0, sig0, sig1):
    """끝에 - 내용 서명이 처음과 같으면 읽기 탓에 바뀐 저장 상태를 되돌리고, 다르면 FAIL(되돌리지 않는다 · F7)."""
    same = sig0 == sig1
    check(f"{name} 내용을 바꾸지 않았다(내용 서명 같음)", same, "" if same else f"전 {str(sig0)[:160]} · 후 {str(sig1)[:160]}")
    now = o.Saved
    if now != saved0 and same:
        o.Saved = saved0
        info(name, f"저장 상태가 읽기만으로 {saved0} → {now} 로 바뀌어 처음 값으로 되돌렸다(내용 서명 같음)")
    check(f"{name} 저장 상태 그대로", o.Saved == saved0 or not same, f"전 {saved0} · 후 {o.Saved}")


# ---------------------------------------------------------------- PowerPoint
def ppt_text(sh):
    try:
        if sh.HasTextFrame and sh.TextFrame.HasText:
            return sh.TextFrame.TextRange.Text
    except Exception:  # noqa: BLE001 - 글 틀이 없는 종류
        pass
    return ""


def ppt_shape(sh, k):
    """PowerPoint 도형의 사실 - 종류 · 자리(px) · 글(묶음 자식 · 표 칸 포함)."""
    o = {"type": int(sh.Type), "x": sh.Left * k, "y": sh.Top * k, "w": sh.Width * k, "h": sh.Height * k, "texts": [], "table": None}
    if o["type"] == 6:
        for i in range(1, sh.GroupItems.Count + 1):
            t = ppt_text(sh.GroupItems(i))
            if t:
                o["texts"].append(t)
    elif sh.HasTable:
        tb = sh.Table
        o["table"] = [[ppt_text(tb.Cell(r, c).Shape) for c in range(1, tb.Columns.Count + 1)] for r in range(1, tb.Rows.Count + 1)]
        o["texts"] = [t for row in o["table"] for t in row if t]
    else:
        t = ppt_text(sh)
        if t:
            o["texts"].append(t)
    return o


PPT_KIND = {1: "도형", 5: "자유형", 6: "묶음", 9: "선", 13: "그림", 17: "글 상자", 19: "표", 3: "차트", 14: "자리 표시"}


def box_match(truth, els, tol=5):
    """자리 · 크기가 맞는 요소를 찾은 도형 수."""
    def box(e):
        if all(isinstance(e.get(k), (int, float)) for k in ("x", "y", "w", "h")):
            return (e["x"], e["y"], e["w"], e["h"])
        if all(isinstance(e.get(k), (int, float)) for k in ("x1", "y1", "x2", "y2")):
            return (min(e["x1"], e["x2"]), min(e["y1"], e["y2"]), abs(e["x2"] - e["x1"]), abs(e["y2"] - e["y1"]))
        return None
    boxes = [b for b in map(box, els) if b]
    hit = 0
    for t in truth:
        if any(abs(b[0] - t["x"]) <= tol and abs(b[1] - t["y"]) <= tol and abs(b[2] - t["w"]) <= tol and abs(b[3] - t["h"]) <= tol for b in boxes):
            hit += 1
    return hit


def texts_missing(want, got_texts):
    hay = "\x00".join(sq(t) for t in got_texts)
    return [t for t in want if sq(t) and sq(t) not in hay]


def ppt_new_slide(app):
    pres = app.Presentations.Add(0)  # 창 없이
    return pres, pres.Slides.Add(1, 12)  # 빈 레이아웃


def ppt_chart(app, work):
    """차트 도형 하나가 든 PowerPoint 문서 → (pres, 차트 도형, 어떻게) · 다 안 되면 (None, None, 까닭들).
    ① 시험이 python-pptx 로 만든 pptx(막대 차트 · 내장 워크북)를 창 없이 · 읽기 전용으로 열기 - 숨은 PowerPoint 의 AddChart2 는 com_error -2147467259 로
       계속 실패했다(P11 F13 SKIP · 차트 데이터용 Excel 을 띄우는 단계로 보임). 여는 것은 Excel 을 띄우지 않는다.
    ② AddChart2(-1, 51, …) ③ AddChart(51, …)(옛 방식) - ①이 안 될 때(python-pptx 가 없는 파이썬 등)."""
    why = []
    try:
        from pptx import Presentation as PptxDoc
        from pptx.chart.data import CategoryChartData
        from pptx.enum.chart import XL_CHART_TYPE
        from pptx.util import Pt
        doc = PptxDoc()
        sl = doc.slides.add_slide(doc.slide_layouts[6])  # 빈 레이아웃
        cd = CategoryChartData()
        cd.categories = ["가", "나", "다"]
        cd.add_series("값", (3, 5, 2))
        sl.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Pt(60), Pt(60), Pt(400), Pt(250), cd)
        f = Path(work) / "live-chart.pptx"
        doc.save(str(f))
        pres = app.Presentations.Open(str(f), -1, 0, 0)  # 읽기 전용(msoTrue) · Untitled 아님 · 창 없이
        shs = pres.Slides(1).Shapes
        for i in range(1, shs.Count + 1):
            if shs(i).HasChart:
                return pres, shs(i), "python-pptx 로 만든 pptx 를 열어 그 차트"
        pres.Saved = True
        pres.Close()
        why.append("python-pptx pptx 에 차트 도형이 없음")
    except Exception as e:  # noqa: BLE001 - 다음 방법으로
        why.append(f"python-pptx pptx 열기: {type(e).__name__}: {e!r}"[:300])
    for name, make in (("AddChart2(-1, 51, 60, 60, 400, 250)", lambda s: s.Shapes.AddChart2(-1, 51, 60, 60, 400, 250)),
                       ("AddChart(51, 60, 60, 400, 250)", lambda s: s.Shapes.AddChart(51, 60, 60, 400, 250))):
        pres, s = ppt_new_slide(app)
        try:
            return pres, make(s), name
        except Exception as e:  # noqa: BLE001
            why.append(f"{name}: {type(e).__name__}: {e!r}"[:300])
            pres.Saved = True
            pres.Close()
    return None, None, " · ".join(why)


def ppt_paste(app, do_check):
    """편집기에서 복사한 것을 PowerPoint 새 슬라이드에 붙여 do_check(도형 목록)를 부른다. 저장하지 않고 닫는다."""
    pres, sl = ppt_new_slide(app)
    try:
        try:
            clip_guard("Office 붙이기 전")
            sl.Shapes.Paste()
        except Exception as e:  # noqa: BLE001
            check("PowerPoint 에 붙여넣기가 됐다", False, str(e)[:300])
            return
        do_check([sl.Shapes(i) for i in range(1, sl.Shapes.Count + 1)])
    finally:
        pres.Saved = True
        pres.Close()


def kinds_of(shapes):
    return [PPT_KIND.get(int(s.Type), str(int(s.Type))) for s in shapes]


def case_ppt(env, a):
    started = False
    try:
        app = wc.GetActiveObject("PowerPoint.Application")
    except Exception:  # noqa: BLE001 - 돌고 있지 않다
        app = wc.Dispatch("PowerPoint.Application")
        started = True
    pres = running("PowerPoint.Application", a.pptx)[1] if a.pptx else None
    try:
        # ---- P1 준 파일의 슬라이드 → 슬라이드 편집기(도형으로 · 글 · 자리 · 표)
        if a.pptx and pres is None:
            group("PowerPoint(준 파일) → 슬라이드")
            skip("준 PowerPoint 파일", "PowerPoint 에 열려 있지 않다")
        elif pres is not None:
            group("PowerPoint(준 파일) → 슬라이드")
            saved0, k = pres.Saved, DECK_W / pres.PageSetup.SlideWidth
            sig0 = doc_sig("powerpoint", pres)
            seen, picks = set(), []
            for s in pres.Slides:
                kinds = {int(sh.Type) for sh in s.Shapes}
                if kinds - seen and s.Shapes.Count <= 130:
                    picks.append(s.SlideIndex)
                    seen |= kinds
            first_table, small = None, None
            for n_case, idx in enumerate(picks[:a.slides], 1):
                s = pres.Slides(idx)
                truth = [ppt_shape(sh, k) for sh in s.Shapes]
                first_table = first_table or next(((idx, i + 1) for i, t in enumerate(truth) if t["table"]), None)
                small = small or (idx if len(truth) <= 12 else None)
                name = f"슬라이드 {idx}장(도형 {len(truth)}개: " + " · ".join(f"{PPT_KIND.get(t, t)} {sum(1 for x in truth if x['type'] == t)}" for t in sorted({x['type'] for x in truth})) + ")"
                if not office_copy(lambda: s.Shapes.Range().Copy(), "Art::GVML ClipFormat"):
                    check(f"{name} 복사가 클립보드에 올라왔다(Art::GVML)", False, clip_formats())
                    continue
                slide_open(env, f"zlivep{n_case}", [])
                r = env.paste("document.body", SLIDE_PRE + "await esc();")
                d = slide_dump(env)
                els = d["els"]
                dumps = env.work / "dumps"  # 들어간 요소(작업 폴더에만 - 실패 원인을 볼 때)
                dumps.mkdir(exist_ok=True)
                (dumps / f"ppt-slide{idx}.json").write_text(json.dumps({"truth": truth, "els": els}, ensure_ascii=False, indent=1), encoding="utf-8", newline="")
                cp = [c for c in r["calls"] if c["k"] == "clip-paste"]
                res = (cp[0]["res"] if cp else None) or {}
                info(name, f"클립 {r['n']:02d} · 그림 {r['clip']['png']}바이트 · clip-paste {res.get('ok')} {res.get('reason', '')} · 건너뜀 {res.get('skipped')} · 요소 {len(els)}개 {sorted({e.get('type') for e in els})} · 알림 '{d['toast'][:80]}'")
                check(f"{name} 서버가 PowerPoint 도형을 읽었다(clip-paste ok)", res.get("ok") is True, cp or r["calls"])
                check(f"{name} 그림 한 장이 아니라 요소들로 들어왔다", len(els) >= max(1, round(len(truth) * 0.8)) and not (len(els) == 1 and els[0].get("type") == "image" and len(truth) > 1), f"도형 {len(truth)} → 요소 {len(els)}")
                miss = texts_missing([t for x in truth for t in x["texts"]], [t for e in els for t in el_texts(e)])
                n_text = sum(len(x["texts"]) for x in truth)
                check(f"{name} 글이 모두 들어왔다({n_text}개)", not miss, f"빠진 글 {len(miss)}개 - " + " | ".join(repr(m)[:40] for m in miss[:4]))
                hit = box_match(truth, els)
                off = [(round(e.get("x", 0) - t["x"]), round(e.get("y", 0) - t["y"]), round(e.get("w", 0) - t["w"]), round(e.get("h", 0) - t["h"])) for t, e in zip(truth, els)][:6] if len(truth) == len(els) else "개수 다름"
                check(f"{name} 자리 · 크기가 원래와 같다({hit}/{len(truth)})", hit >= len(truth) * 0.85, f"차례대로 본 어긋남(dx, dy, dw, dh) {off}")
                tabs_t, tabs_e = [x["table"] for x in truth if x["table"]], [e for e in els if e.get("type") in ("table-obj", "table")]
                if tabs_t:
                    got = [[[sq(unmark(c.get("v", "") if isinstance(c, dict) else c)) for c in (row.get("cells") if isinstance(row, dict) else row)] for row in e.get("rows") or []] for e in tabs_e]
                    want = [[[sq(c) for c in row] for row in t] for t in tabs_t]
                    check(f"{name} 표 {len(tabs_t)}개가 편집 가능한 표로(행 · 열 · 칸 글 같음)", sorted(map(json.dumps, got)) == sorted(map(json.dumps, want)), f"표 {len(tabs_t)} → {len(tabs_e)} · 크기 {[(len(t), len(t[0])) for t in want]} → {[(len(t), len(t[0]) if t else 0) for t in got]}")
            # ---- P2 표 하나만 복사 → 표 요소 하나
            if first_table:
                idx, i = first_table
                sh = pres.Slides(idx).Shapes(i)
                want = [[sq(c) for c in row] for row in ppt_shape(sh, k)["table"]]
                office_copy(lambda: sh.Copy(), "Art::GVML ClipFormat")
                slide_open(env, "zlivept", [])
                r = env.paste("document.body", SLIDE_PRE + "await esc();")
                els = slide_dump(env)["els"]
                tb = [e for e in els if e.get("type") in ("table-obj", "table")]
                got = [[sq(unmark(c.get("v", "") if isinstance(c, dict) else c)) for c in (row.get("cells") if isinstance(row, dict) else row)] for row in (tb[0].get("rows") if tb else [])]
                info(f"표 하나({idx}장)", f"클립 {r['n']:02d} · 형식 {[f for f in r['clip']['fmts'] if 'Art::' in f or 'HTML' in f]} · 요소 {[e.get('type') for e in els]}")
                check(f"표 하나만 복사({idx}장 · {len(want)}×{len(want[0])}) → 표 요소 하나(그림 아님) · 칸 글 같음", len(els) == 1 and len(tb) == 1 and got == want, f"요소 {[e.get('type') for e in els]} · 칸 글 같음 {got == want}")
                fills = sum(1 for row in (tb[0].get("rows") if tb else []) for c in (row.get("cells") if isinstance(row, dict) else []) if isinstance(c, dict) and (c.get("fill") or c.get("bold") or c.get("color")))
                info("표 칸 서식", f"채움 · 굵게 · 글자색이 실린 칸 {fills}개")
            # ---- P3 같은 PowerPoint 도형 → 페이지 · 시트(그 화면의 개체로)
            if small:
                s = pres.Slides(small)
                truth = [ppt_shape(sh, k) for sh in s.Shapes]
                want_t = [t for x in truth for t in x["texts"]]
                group("PowerPoint(준 파일) → 페이지 · 시트")
                office_copy(lambda: s.Shapes.Range().Copy(), "Art::GVML ClipFormat")
                page_open(env, "zlivepp", [{"id": "b01", "type": "p", "runs": [{"t": "첫 문단"}]}, {"id": "b02", "type": "p", "runs": []}])
                r = env.paste("document.activeElement", PAGE_PRE + "await esc(); await caretIn('b02', 0);")
                d = page_dump(env)
                got_t = [t for o in d["objects"] for t in block_texts(o)] + [t for b in d["blocks"] for t in block_texts(b)]
                info(f"{small}장 → 페이지", f"개체 {len(d['objects'])}개 {sorted({str(o.get('shape') or o.get('type')) for o in d['objects']})} · 블록 {[b.get('type') for b in d['blocks']]} · 알림 '{d['toast'][:100]}'")
                check(f"{small}장(도형 {len(truth)}개) → 페이지 개체로(본문 그림 한 장이 아님)", len(d["objects"]) >= 1, [b.get("type") for b in d["blocks"]])
                miss = texts_missing(want_t, got_t)
                check(f"{small}장 → 페이지 · 글이 모두 들어왔다({len(want_t)}개)", not miss, " | ".join(repr(m)[:40] for m in miss[:4]))
                office_copy(lambda: s.Shapes.Range().Copy(), "Art::GVML ClipFormat")
                sheet_open(env, "zliveps")
                r = sheet_paste(env, 1, 1)
                dr = env.cdp.ev(SHEET_PRE + "return { dr: sh().drawings || [], cells: sh().cells || {}, toast: (document.querySelector('#toast') || {}).textContent || '' };")
                got_t = [str(x.get("text", "")) for x in dr["dr"]] + [str(v.get("v", "") if isinstance(v, dict) else v) for v in dr["cells"].values()]
                info(f"{small}장 → 시트", f"떠 있는 개체 {len(dr['dr'])}개 {sorted({str(x.get('shape') or x.get('type')) for x in dr['dr']})} · 칸 {len(dr['cells'])} · 알림 '{dr['toast'][:100]}'")
                check(f"{small}장(도형 {len(truth)}개) → 시트의 떠 있는 개체로", len(dr["dr"]) >= 1, dr["toast"])
                miss = texts_missing(want_t, [unmark(t) for t in got_t])
                check(f"{small}장 → 시트 · 글이 모두 들어왔다({len(want_t)}개)", not miss, " | ".join(repr(m)[:40] for m in miss[:4]))
            # 대조 실험 - PowerPoint 끼리 붙이면 자리가 그대로인가(아래 '슬라이드 → PowerPoint' 의 자리 판정이 이 붙여넣기 방식에서 뜻이 있는지)
            s = pres.Slides(picks[0])
            office_copy(lambda: s.Shapes.Range().Copy(), "Art::GVML ClipFormat")
            p2, sl2 = ppt_new_slide(app)
            try:
                clip_guard("Office 붙이기 전")
                sl2.Shapes.Paste()
                STATE["ppt_keeps_pos"] = all(abs(sl2.Shapes(i).Left - s.Shapes(i).Left) <= 1 and abs(sl2.Shapes(i).Top - s.Shapes(i).Top) <= 1 for i in range(1, min(sl2.Shapes.Count, s.Shapes.Count) + 1))
                info("대조 실험", f"PowerPoint → PowerPoint(창 없는 새 문서) 붙여넣기에서 자리 그대로 = {STATE['ppt_keeps_pos']} · 첫 도형 ({s.Shapes(1).Left:.0f},{s.Shapes(1).Top:.0f}) → ({sl2.Shapes(1).Left:.0f},{sl2.Shapes(1).Top:.0f}) · 쪽 크기 {pres.PageSetup.SlideWidth:.0f}×{pres.PageSetup.SlideHeight:.0f} → {p2.PageSetup.SlideWidth:.0f}×{p2.PageSetup.SlideHeight:.0f}")
            finally:
                p2.Saved = True
                p2.Close()
            saved_note("준 PowerPoint 파일", pres, "슬라이드 읽기 · 복사")
            keep_saved("준 PowerPoint 파일", pres, saved0, sig0, doc_sig("powerpoint", pres))

        # ---- P4 슬라이드 요소 → PowerPoint(도형 · 표 · 차트 · 묶음이 그림이 아니라 개체로)
        group("슬라이드 → PowerPoint")
        elements = [
            {"id": "X", "type": "text", "x": 60, "y": 40, "w": 400, "h": 60, "text": "글 상자 제목", "size": 28, "bold": True},
            {"id": "R", "type": "rect", "x": 60, "y": 140, "w": 240, "h": 100, "fill": "#1F4E79", "color": "#FFFFFF", "text": "사각형 글", "size": 18},
            {"id": "E", "type": "ellipse", "x": 340, "y": 140, "w": 160, "h": 100, "fill": "#C00000"},
            {"id": "T1", "type": "table", "x": 60, "y": 280, "w": 480, "h": 150, "rows": [["품목", "수량"], ["가", "1"], ["나", "2"]], "colW": [1, 1], "size": 16},
            {"id": "T2", "type": "table-obj", "x": 600, "y": 280, "w": 400, "h": 96, "cols": [{"w": 1}, {"w": 2}], "rows": [{"h": 48, "header": True, "cells": ["항목", "내용"]}, {"h": 48, "cells": [{"v": "가", "fill": "#C00000", "color": "#FFFFFF"}, "나"]}]},
            {"id": "C1", "type": "chart", "chart": "column", "x": 60, "y": 460, "w": 360, "h": 220, "size": 14, "categories": ["1분기", "2분기"], "series": [{"name": "매출", "values": [10, 20]}, {"name": "비용", "values": [7, 9]}]},
            {"id": "G", "type": "group", "x": 700, "y": 460, "w": 300, "h": 120, "children": [{"id": "c1", "type": "rect", "x": 0, "y": 0, "w": 140, "h": 120, "fill": "#00B050"}, {"id": "c2", "type": "ellipse", "x": 160, "y": 0, "w": 140, "h": 120, "fill": "#FFC000"}]},
        ]
        slide_open(env, "zlives1", elements)
        ids = [e["id"] for e in elements]
        c = env.copy("document.body", SLIDE_PRE + "await esc(); await down(%s); for (const i of %s) await down(i, { shiftKey: true });" % (json.dumps(ids[0]), json.dumps(ids[1:])))
        nat = [x for x in c["calls"] if x["k"] == "clip-native"]
        info("복사", f"고유 형식 호출 {[(x['res'] or {}).get('ok') for x in nat]} {[(x['res'] or {}).get('reason') for x in nat if not (x['res'] or {}).get('ok')]} · 그림 {c['png']}바이트 · 형식 {[f for f in c['fmts'] if 'Art::' in f or 'HTML' in f or f == 'PNG']}")
        check("복사 뒤 서버가 PowerPoint 형식(Art::GVML)을 클립보드에 덧붙였다", any((x["res"] or {}).get("ok") for x in nat) and "Art::GVML ClipFormat" in c["fmts"], {"calls": nat, "fmts": c["fmts"]})

        def chk_slide(shapes):
            kinds = kinds_of(shapes)
            texts = [t for s in shapes for t in ppt_shape(s, 1)["texts"]]
            info("PowerPoint 에 들어간 것", f"{len(shapes)}개 {kinds} · 자리(pt) {[(round(s.Left), round(s.Top), round(s.Width), round(s.Height)) for s in shapes]}")
            check("그림 한 장이 아니라 개체들로(7개 이상 · 그림 없음)", len(shapes) >= 7 and "그림" not in kinds, kinds)
            check("글 상자 · 사각형의 글", not texts_missing(["글 상자 제목", "사각형 글"], texts), texts[:8])
            tabs = [ppt_shape(s, 1)["table"] for s in shapes if s.HasTable]
            check("표 2개가 PowerPoint 표로(3×2 · 2×2 · 칸 글)", sorted(json.dumps(t, ensure_ascii=False) for t in tabs) == sorted(json.dumps(t, ensure_ascii=False) for t in [[["품목", "수량"], ["가", "1"], ["나", "2"]], [["항목", "내용"], ["가", "나"]]]), tabs)
            t2 = next((s for s in shapes if s.HasTable and s.Table.Rows.Count == 2), None)
            check("표 객체 칸 채움 #C00000 · 흰 글자", bool(t2) and bgr_hex(t2.Table.Cell(2, 1).Shape.Fill.ForeColor.RGB) == "#C00000" and bgr_hex(t2.Table.Cell(2, 1).Shape.TextFrame.TextRange.Font.Color.RGB) == "#FFFFFF",
                  t2 and [bgr_hex(t2.Table.Cell(2, 1).Shape.Fill.ForeColor.RGB), bgr_hex(t2.Table.Cell(2, 1).Shape.TextFrame.TextRange.Font.Color.RGB)])
            ch = [s for s in shapes if s.HasChart]
            check("차트가 PowerPoint 차트로(편집 가능 · 계열 2)", len(ch) == 1 and ch[0].Chart.SeriesCollection().Count == 2, f"차트 {len(ch)}개")
            gr = [s for s in shapes if int(s.Type) == 6]
            check("묶음이 묶음으로(자식 2)", len(gr) == 1 and gr[0].GroupItems.Count == 2, kinds)
            rc = next((s for s in shapes if ppt_text(s) == "사각형 글"), None)
            check("사각형 채움 #1F4E79 · 자리(60,140 · 240×100 → pt)", bool(rc) and bgr_hex(rc.Fill.ForeColor.RGB) == "#1F4E79" and abs(rc.Left - 45) <= 2 and abs(rc.Top - 105) <= 2 and abs(rc.Width - 180) <= 2 and abs(rc.Height - 75) <= 2,
                  rc and [bgr_hex(rc.Fill.ForeColor.RGB), rc.Left, rc.Top, rc.Width, rc.Height])
        ppt_paste(app, chk_slide)

        # ---- P4b 슬라이드 → PowerPoint 덮임 보강(F24 · PG-168) - 회전 · 선 · 화살표 · 그림 · 아이콘 · 도형 25종 · 글 run 서식
        group("슬라이드 → PowerPoint (회전 · 선 · 그림 · 아이콘 · 도형 · 글 서식)")
        pic4 = page_pic(env, "live-p4b.png")
        els4 = [
            {"id": "RR", "type": "rect", "x": 60, "y": 60, "w": 200, "h": 80, "rot": 30, "fill": "#1F4E79", "color": "#FFFFFF", "text": "돈 사각형", "size": 18},
            {"id": "LN", "type": "line", "x1": 320, "y1": 60, "x2": 520, "y2": 60, "x": 320, "y": 60, "w": 200, "h": 0, "color": "#333333", "width": 2},
            {"id": "AR", "type": "arrow", "x1": 320, "y1": 140, "x2": 520, "y2": 200, "x": 320, "y": 140, "w": 200, "h": 60, "color": "#C00000", "width": 3},
            {"id": "IM", "type": "image", "x": 600, "y": 60, "w": 160, "h": 80, "src": pic4},
            {"id": "IC", "type": "icon", "icon": "check", "x": 820, "y": 60, "w": 80, "h": 80, "fill": "#00B050"},
            {"id": "TR", "type": "shape", "shape": "triangle", "x": 60, "y": 260, "w": 160, "h": 120, "fill": "#ED7D31"},
            {"id": "TX", "type": "text", "x": 300, "y": 260, "w": 600, "h": 60, "size": 20, "text": "보통 **굵게** *기울임* __밑줄__ [[#FF0000|빨강]]"},
        ]
        slide_open(env, "zlives4b", els4)
        ids4 = [e["id"] for e in els4]
        c = env.copy("document.body", SLIDE_PRE + "await esc(); await down(%s); for (const i of %s) await down(i, { shiftKey: true });" % (json.dumps(ids4[0]), json.dumps(ids4[1:])))
        check("복사 뒤 Art::GVML 이 클립보드에", "Art::GVML ClipFormat" in c["fmts"], {"calls": [x for x in c["calls"] if x["k"] == "clip-native"], "fmts": c["fmts"]})

        def chk_s4b(shapes):
            kinds = kinds_of(shapes)
            info("PowerPoint 에 들어간 것(P4b)", f"{len(shapes)}개 {kinds} · 회전 {[round(float(x.Rotation)) for x in shapes]} · 자동 도형 {[int(x.AutoShapeType) if int(x.Type) == 1 else None for x in shapes]}")
            check("요소 7개가 개체 7개로", len(shapes) == 7, kinds)
            rr = next((x for x in shapes if ppt_text(x) == "돈 사각형"), None)
            check("30° 사각형 → Rotation 30 · 글 · 채움 #1F4E79", bool(rr) and abs(((float(rr.Rotation) - 30 + 180) % 360) - 180) <= 1 and bgr_hex(rr.Fill.ForeColor.RGB) == "#1F4E79",
                  rr and [float(rr.Rotation), bgr_hex(rr.Fill.ForeColor.RGB)])
            lines = [x for x in shapes if int(x.Type) == 9 or (int(x.Type) == 1 and x.Connector)]
            arrows = [x for x in lines if int(x.Line.EndArrowheadStyle) != 1 or int(x.Line.BeginArrowheadStyle) != 1]
            check("선 · 화살표 → 선 2개 · 그중 화살 머리 있는 것 1개(#C00000)", len(lines) == 2 and len(arrows) == 1 and bgr_hex(arrows[0].Line.ForeColor.RGB) == "#C00000",
                  [(int(x.Type), int(x.Line.BeginArrowheadStyle), int(x.Line.EndArrowheadStyle), bgr_hex(x.Line.ForeColor.RGB)) for x in lines])
            check("그림 → 그림 하나", kinds.count("그림") >= 1, kinds)
            tri = [x for x in shapes if int(x.Type) == 1 and int(x.AutoShapeType) == 7]
            check("삼각형(도형 25종) → PowerPoint 이등변 삼각형(AutoShapeType 7) · 채움 #ED7D31", len(tri) == 1 and bgr_hex(tri[0].Fill.ForeColor.RGB) == "#ED7D31", [int(x.AutoShapeType) for x in shapes if int(x.Type) == 1])
            others = [x for x in shapes if x is not rr and x not in lines and x not in tri and int(x.Type) != 13 and "굵게" not in ppt_text(x)]
            info("아이콘 → PowerPoint", f"{[(PPT_KIND.get(int(x.Type), int(x.Type)), x.Width, x.Height) for x in others]}")
            check("아이콘이 빠지지 않음(개체 하나로)", len(others) == 1, [PPT_KIND.get(int(x.Type), int(x.Type)) for x in others])
            tx = next((x for x in shapes if "굵게" in ppt_text(x)), None)
            if not tx:
                check("글 상자(서식 글) → 글 있는 개체", False, kinds)
                return
            tr = tx.TextFrame.TextRange
            runs = {}
            for k in range(1, tr.Runs().Count + 1):
                rn = tr.Runs(k)
                runs[rn.Text.strip("\u200b ")] = rn
            info("글 run(P4b)", f"{[(t, bool(r.Font.Bold), bool(r.Font.Italic), int(r.Font.Underline), bgr_hex(r.Font.Color.RGB)) for t, r in runs.items()]} · U+200B {tr.Text.count(chr(0x200b))}개")
            ok = all(k in runs for k in ("굵게", "기울임", "밑줄", "빨강"))
            check("글 run 서식 - 굵게 · 기울임 · 밑줄 · 빨강 #FF0000 · 표기 글자(** · __ · [[)가 글에 없음", ok and bool(runs["굵게"].Font.Bold) and bool(runs["기울임"].Font.Italic) and bool(runs["밑줄"].Font.Underline)
                  and bgr_hex(runs["빨강"].Font.Color.RGB) == "#FF0000" and not any(m in tr.Text for m in ("**", "__", "[[")), [tr.Text, list(runs)])
        ppt_paste(app, chk_s4b)

        # ---- P5 페이지 개체 · 페이지 표 칸 범위 → PowerPoint
        group("페이지 · 시트 → PowerPoint")
        cell = lambda i, t, **k: {"id": i, "blocks": [{"id": "q" + i, "type": "p", "runs": [{"t": t, **({"b": True} if k.get("b") else {})}]}], **{x: y for x, y in k.items() if x != "b"}}  # noqa: E731
        blocks = [{"id": "b01", "type": "p", "runs": [{"t": "첫 문단"}]},
                  {"id": "tt1", "type": "table", "cols": [50, 50], "rows": [{"id": "r1", "cells": [cell("c11", "갑", fill="#FFFF00", b=True), cell("c12", "을")]}, {"id": "r2", "cells": [cell("c21", "병"), cell("c22", "정")]}]},
                  {"id": "b03", "type": "p", "runs": [{"t": "끝 문단"}]}]
        objects = [{"id": "PR", "type": "shape", "shape": "rect", "anchor": "b01", "rel": "page", "x": 30, "y": 60, "w": 50, "h": 20, "fill": "#ffeeaa", "line": {"c": "#333333", "w": 1}, "blocks": [{"id": "pq1", "type": "p", "runs": [{"t": "페이지 도형"}]}]},
                   {"id": "PA", "type": "shape", "shape": "arrow", "anchor": "b01", "rel": "page", "x": 100, "y": 60, "w": 40, "h": 20, "line": {"c": "#C00000", "w": 2}}]
        page_open(env, "zlivepg", blocks, objects)
        c = env.copy("null", PAGE_PRE + "await esc(); await down(q('.pg-obj[data-id=\"PR\"]')); await down(q('.pg-obj[data-id=\"PA\"]'), { shiftKey: true });")
        check("페이지 개체 복사 뒤 Art::GVML 이 클립보드에", "Art::GVML ClipFormat" in c["fmts"], {"calls": c["calls"], "fmts": c["fmts"]})

        def chk_pg(shapes):
            kinds, texts = kinds_of(shapes), [t for s in shapes for t in ppt_shape(s, 1)["texts"]]
            rc = next((s for s in shapes if ppt_text(s) == "페이지 도형"), None)
            check("페이지 도형 2개 → PowerPoint 도형 2개(그림 없음 · 글 · 채움 #FFEEAA)", len(shapes) == 2 and "그림" not in kinds and bool(rc) and bgr_hex(rc.Fill.ForeColor.RGB) == "#FFEEAA", [kinds, texts])
        ppt_paste(app, chk_pg)
        c = env.copy("null", PAGE_PRE + "await esc(); await caretIn('b01', 0); S.csel = { tid: 'tt1', ids: ['c11', 'c12', 'c21', 'c22'], a: 'c11' };")
        env.cdp.ev(PAGE_PRE + "S.csel = null; return 1;")
        check("페이지 표 칸 범위 복사 뒤 PowerPoint 표 형식(Art::Table)이 클립보드에", "Art::Table ClipFormat" in c["fmts"], {"calls": c["calls"], "fmts": c["fmts"]})

        def chk_pgt(shapes):
            tabs = [s for s in shapes if s.HasTable]
            ok = len(shapes) == 1 and len(tabs) == 1 and ppt_shape(tabs[0], 1)["table"] == [["갑", "을"], ["병", "정"]]
            check("페이지 표 칸 2×2 → PowerPoint 표 하나(칸 글)", ok, kinds_of(shapes))
            if ok:
                c11 = tabs[0].Table.Cell(1, 1).Shape
                check("페이지 표 칸 서식(채움 #FFFF00 · 굵게)이 PowerPoint 표에", bgr_hex(c11.Fill.ForeColor.RGB) == "#FFFF00" and bool(c11.TextFrame.TextRange.Font.Bold), [bgr_hex(c11.Fill.ForeColor.RGB), c11.TextFrame.TextRange.Font.Bold])
        ppt_paste(app, chk_pgt)

        # ---- P6 시트 칸 범위 · 시트 도형 → PowerPoint
        cells = {"A1": {"v": "머리", "b": True, "fill": "#FFFF00", "color": "#C00000"}, "B1": "둘", "A2": 1, "B2": 2}
        sheet_open(env, "zlivesp", cells, drawings=[{"type": "shape", "id": "SH", "shape": "rect", "at": "E2", "w": 120, "h": 50, "fill": "#FFEEAA", "line": {"c": "#333333", "w": 1}, "text": "시트 도형"}])
        c = sheet_copy(env, 0, 0, 1, 1)
        check("시트 칸 범위 복사 뒤 PowerPoint 표 형식(Art::Table)이 클립보드에", "Art::Table ClipFormat" in c["fmts"], {"calls": c["calls"], "fmts": c["fmts"]})

        def chk_st(shapes):
            tabs = [s for s in shapes if s.HasTable]
            ok = len(shapes) == 1 and len(tabs) == 1 and ppt_shape(tabs[0], 1)["table"] == [["머리", "둘"], ["1", "2"]]
            check("시트 칸 2×2 → PowerPoint 표 하나(칸 글)", ok, [kinds_of(shapes), tabs and ppt_shape(tabs[0], 1)["table"]])
            if ok:
                a1 = tabs[0].Table.Cell(1, 1).Shape
                check("시트 칸 서식(채움 #FFFF00 · 글자색 #C00000 · 굵게)이 PowerPoint 표에", bgr_hex(a1.Fill.ForeColor.RGB) == "#FFFF00" and bgr_hex(a1.TextFrame.TextRange.Font.Color.RGB) == "#C00000" and bool(a1.TextFrame.TextRange.Font.Bold),
                      [bgr_hex(a1.Fill.ForeColor.RGB), bgr_hex(a1.TextFrame.TextRange.Font.Color.RGB), a1.TextFrame.TextRange.Font.Bold])
        ppt_paste(app, chk_st)
        c = env.copy("ED()", SHEET_PRE + "ED().focus(); KD('Escape', {}, ED()); await w(100); X.selectCell(0, 0); await w(100); { const el = document.querySelector('#draws .drw[data-did=\"SH\"]'), r = el.getBoundingClientRect(); el.dispatchEvent(new PointerEvent('pointerdown', { bubbles: true, cancelable: true, button: 0, clientX: r.left + Math.min(6, r.width / 2), clientY: r.top + r.height / 2 })); window.dispatchEvent(new PointerEvent('pointerup', {})); await w(250); }")
        check("시트 도형 복사 뒤 Art::GVML 이 클립보드에", "Art::GVML ClipFormat" in c["fmts"], {"calls": c["calls"], "fmts": c["fmts"]})

        def chk_sd(shapes):
            check("시트 도형 → PowerPoint 도형 하나(그림 아님 · 글 · 채움 #FFEEAA)", len(shapes) == 1 and int(shapes[0].Type) != 13 and ppt_text(shapes[0]) == "시트 도형" and bgr_hex(shapes[0].Fill.ForeColor.RGB) == "#FFEEAA", [kinds_of(shapes), [ppt_text(s) for s in shapes]])
        ppt_paste(app, chk_sd)
        # ---- P6b 시트 칸 범위 - 병합 · 기울임 · 밑줄 · 칸 선(빨간 아래 선) → PowerPoint 표(F26 · 0.25.218)
        sheet_open(env, "zlivesp2", {"A1": {"v": "병합 머리", "b": True}, "A2": {"v": "기울임", "i": True, "bd": {"b": "#FF0000"}}, "B2": {"v": "밑줄", "u": True}}, merges=["A1:B1"])
        c = sheet_copy(env, 0, 0, 1, 1)
        check("시트 칸 범위(병합 · 기울임 · 밑줄 · 선) 복사 뒤 Art::Table 이 클립보드에", "Art::Table ClipFormat" in c["fmts"], {"calls": c["calls"], "fmts": c["fmts"]})

        def chk_st2(shapes):
            tabs = [s for s in shapes if s.HasTable]
            if not (len(shapes) == 1 and len(tabs) == 1):
                check("시트 칸 2×2(병합) → PowerPoint 표 하나", False, kinds_of(shapes))
                return
            tb = tabs[0].Table
            c11, a2, b2, bb = tb.Cell(1, 1).Shape, tb.Cell(2, 1).Shape.TextFrame.TextRange, tb.Cell(2, 2).Shape.TextFrame.TextRange, tb.Cell(2, 1).Borders(3)  # 3 = 아래
            w1, w2 = tb.Columns(1).Width, tb.Columns(2).Width
            info("시트 칸(병합 · 기울임 · 밑줄 · 선) → PowerPoint 표", f"칸 글 {ppt_shape(tabs[0], 1)['table']} · 첫 칸 너비 {round(c11.Width, 1)} · 열 {round(w1, 1)} + {round(w2, 1)} · A2 기울임 {a2.Font.Italic} · B2 밑줄 {b2.Font.Underline} '{b2.Text}' · A2 아래 선 {bgr_hex(bb.ForeColor.RGB)} {bb.Weight}pt 보임 {bb.Visible}")
            check("병합 A1:B1 → 첫 칸이 두 열에 걸침(너비 = 두 열 · 글 '병합 머리' · 굵게)", abs(c11.Width - (w1 + w2)) <= 2 and sq(c11.TextFrame.TextRange.Text) == "병합머리" and bool(c11.TextFrame.TextRange.Font.Bold), [c11.Width, w1, w2, c11.TextFrame.TextRange.Text])
            check("A2 기울임 · B2 밑줄(표기 __ 가 글에 남지 않음)", bool(a2.Font.Italic) and bool(b2.Font.Underline) and b2.Text == "밑줄", [a2.Font.Italic, b2.Font.Underline, b2.Text])
            check("A2 아래 선 빨강 #FF0000(보임)", bgr_hex(bb.ForeColor.RGB) == "#FF0000" and bool(bb.Visible) and bb.Weight > 0, [bgr_hex(bb.ForeColor.RGB), bb.Visible, bb.Weight])
        ppt_paste(app, chk_st2)

        # ---- P5b 페이지 본문 범위 - 표 하나만 = PowerPoint 표(Art::Table) · 그림만 = 그림(F4 · 0.25.219)
        group("페이지 본문 범위(표 하나 · 그림만) → PowerPoint")
        cell5 = lambda i, t, **k: {"id": i, "blocks": [{"id": "q" + i, "type": "p", "runs": [{"t": t}]}], **k}  # noqa: E731
        page_open(env, "zlivep5b", [{"id": "g01", "type": "p", "runs": [{"t": "앞"}]},
                                    {"id": "gt", "type": "table", "cols": [50, 50], "rows": [{"id": "r1", "cells": [cell5("t11", "갑", fill="#FFFF00"), cell5("t12", "을")]}, {"id": "r2", "cells": [cell5("t21", "병"), cell5("t22", "정")]}]},
                                    {"id": "g02", "type": "p", "runs": [{"t": "뒤"}]}])
        c = env.copy("null", PAGE_PIC_SEL)
        check("본문 범위 = 표 하나 → 표식 · clip-native 호출 · Art::Table 이 클립보드에(F4)", "data-nexa-clip" in c["h"] and any(x["k"] == "clip-native" for x in c["calls"]) and "Art::Table ClipFormat" in c["fmts"], {"calls": c["calls"], "fmts": c["fmts"]})

        def chk_pbt(shapes):
            tabs = [s for s in shapes if s.HasTable]
            ok = len(shapes) == 1 and len(tabs) == 1 and ppt_shape(tabs[0], 1)["table"] == [["갑", "을"], ["병", "정"]]
            check("본문 범위 표 → PowerPoint 표 하나(칸 글 · 채움 #FFFF00)", ok and bgr_hex(tabs[0].Table.Cell(1, 1).Shape.Fill.ForeColor.RGB) == "#FFFF00", [kinds_of(shapes), tabs and ppt_shape(tabs[0], 1)["table"]])
        ppt_paste(app, chk_pbt)
        src = page_pic(env)
        page_open(env, "zlivep5c", [{"id": "g01", "type": "p", "runs": [{"t": "앞"}]}, {"id": "gi", "type": "image", "src": src, "w": 40}, {"id": "g02", "type": "p", "runs": [{"t": "뒤"}]}])
        c = env.copy("null", PAGE_PIC_SEL)
        check("본문 범위 = 그림만 → <img> + PNG 가 클립보드에 · clip-native 없음(F4)", "<img" in c["h"] and c["png"] > 0 and not any(x["k"] == "clip-native" for x in c["calls"]), {"png": c["png"], "calls": c["calls"], "fmts": c["fmts"]})

        def chk_pbi(shapes):
            check("본문 범위 그림 → PowerPoint 그림 하나", len(shapes) == 1 and "그림" in kinds_of(shapes), kinds_of(shapes))
        ppt_paste(app, chk_pbi)

        # ---- P9 회전(F6 · 0.25.220) - 페이지 · 시트 회전 도형 → PowerPoint 같은 각도 / PowerPoint 30° 도형 · 그림 → 페이지(둘 다 30°) · 시트(도형만 - 시트 그림은 회전 모형이 없다)
        group("회전 주고받기(F6) - 페이지 · 시트 ↔ PowerPoint")
        near = lambda v, want: v is not None and abs(((float(v) - want + 180) % 360) - 180) <= 1  # noqa: E731
        page_open(env, "zlivep9r", [{"id": "b01", "type": "p", "runs": [{"t": "첫 문단"}]}],
                  [{"id": "PR30", "type": "shape", "shape": "rect", "anchor": "b01", "rel": "page", "x": 40, "y": 60, "w": 50, "h": 20, "rot": 30, "fill": "#ffeeaa", "line": {"c": "#333333", "w": 1}}])
        c = env.copy("null", PAGE_PRE + "await esc(); await down(q('.pg-obj[data-id=\"PR30\"]'));")
        check("페이지 회전 도형 복사 뒤 Art::GVML 이 클립보드에", "Art::GVML ClipFormat" in c["fmts"], {"calls": c["calls"], "fmts": c["fmts"]})

        def chk_pr(shapes):
            check("페이지 30° 도형 → PowerPoint 도형 하나 · Rotation 30", len(shapes) == 1 and near(shapes[0].Rotation, 30), [kinds_of(shapes), [float(x.Rotation) for x in shapes]])
        ppt_paste(app, chk_pr)
        sheet_open(env, "zlivesp9r", {"A1": "회전"}, drawings=[{"type": "shape", "id": "SR", "shape": "rect", "at": "C2", "w": 120, "h": 50, "rot": 20, "fill": "#AAEEFF", "line": {"c": "#333333", "w": 1}}])
        c = env.copy("ED()", SHEET_PRE + "ED().focus(); KD('Escape', {}, ED()); await w(100); X.selectCell(0, 0); await w(100); { const el = document.querySelector('#draws .drw[data-did=\"SR\"]'), r = el.getBoundingClientRect(); el.dispatchEvent(new PointerEvent('pointerdown', { bubbles: true, cancelable: true, button: 0, clientX: r.left + Math.min(6, r.width / 2), clientY: r.top + r.height / 2 })); window.dispatchEvent(new PointerEvent('pointerup', {})); await w(250); }")
        check("시트 회전 도형 복사 뒤 Art::GVML 이 클립보드에", "Art::GVML ClipFormat" in c["fmts"], {"calls": c["calls"], "fmts": c["fmts"]})

        def chk_sr(shapes):
            check("시트 20° 도형 → PowerPoint 도형 하나 · Rotation 20", len(shapes) == 1 and near(shapes[0].Rotation, 20), [kinds_of(shapes), [float(x.Rotation) for x in shapes]])
        ppt_paste(app, chk_sr)
        pres9, sl9 = ppt_new_slide(app)
        try:
            from PIL import Image
            png9 = env.work / "live-rot.png"
            Image.new("RGB", (80, 40), (0, 160, 80)).save(png9)
            rb = sl9.Shapes.AddShape(1, 60, 60, 160, 60)
            rb.Fill.ForeColor.RGB = 0xAAEEFF
            rb.Rotation = 30
            pc = sl9.Shapes.AddPicture(str(png9), False, True, 300, 60, 120, 60)
            pc.Rotation = 30
            check("PowerPoint 30° 도형 + 그림 복사가 클립보드에", office_copy(lambda: sl9.Shapes.Range().Copy(), "Art::GVML ClipFormat"))
            page_open(env, "zlivep9p", [{"id": "b01", "type": "p", "runs": [{"t": "앞"}]}, {"id": "b02", "type": "p", "runs": [{"t": "뒤"}]}])
            r = env.paste("document.activeElement", PAGE_PRE + "await esc(); await caretIn('b02', 0);")
            d = page_dump(env)
            info("PowerPoint 30° 도형 · 그림 → 페이지", f"호출 {[(x['k'], (x['res'] or {}).get('ok')) for x in r['calls']]} · 개체 {[(o.get('type'), o.get('shape'), o.get('rot')) for o in d['objects']]} · 알림 '{d['toast'][:80]}'")
            sh9 = [o for o in d["objects"] if o.get("type") == "shape"]
            im9 = [o for o in d["objects"] if o.get("type") == "image"]
            check("PowerPoint 30° 도형 · 그림 → 페이지 개체 둘 다 rot 30", len(sh9) == 1 and len(im9) == 1 and near(sh9[0].get("rot"), 30) and near(im9[0].get("rot"), 30), [(o.get("type"), o.get("rot")) for o in d["objects"]])
            office_copy(lambda: sl9.Shapes.Range().Copy(), "Art::GVML ClipFormat")
            sheet_open(env, "zlivep9s")
            r = sheet_paste(env, 1, 1)
            dr = env.cdp.ev(SHEET_PRE + "return { drawings: sh().drawings || [], toast: (document.querySelector('#toast') || {}).textContent || '' };")
            info("PowerPoint 30° 도형 · 그림 → 시트", f"호출 {[(x['k'], (x['res'] or {}).get('ok')) for x in r['calls']]} · 개체 {[(x.get('type'), x.get('shape'), x.get('rot')) for x in dr['drawings']]} · 알림 '{dr['toast'][:80]}'")
            shs = [x for x in dr["drawings"] if x.get("type") == "shape"]
            ims = [x for x in dr["drawings"] if x.get("type") != "shape"]
            check("PowerPoint 30° 도형 → 시트 도형 rot 30 · 그림은 회전 없음(시트 모형)", len(shs) == 1 and near(shs[0].get("rot"), 30) and len(ims) == 1 and not ims[0].get("rot"), [(x.get("type"), x.get("rot")) for x in dr["drawings"]])
        finally:
            pres9.Saved = True
            pres9.Close()
        # ---- P7 만든 PowerPoint 문서(준 파일 없이) - 글 있는 도형 · 병합 표 → 페이지 · 시트(F1 · F3 · 0.25.216) + 고른 것별 클립보드 형식(info)
        group("PowerPoint(만든 문서) → 페이지 · 시트")
        pres7, sl7 = ppt_new_slide(app)
        try:
            box = sl7.Shapes.AddShape(1, 60, 60, 220, 80)
            box.TextFrame.TextRange.Text = "글 있는 도형"
            box.Fill.ForeColor.RGB = 0xAAEEFF
            bare = sl7.Shapes.AddShape(9, 320, 60, 100, 80)
            tshape = sl7.Shapes.AddTable(2, 3, 60, 200, 360, 80)
            tb7 = tshape.Table
            tb7.Cell(1, 1).Merge(tb7.Cell(1, 2))
            for (r_, c_), t_ in {(1, 1): "병합 머리", (1, 3): "셋", (2, 1): "가", (2, 2): "나", (2, 3): "다"}.items():
                tb7.Cell(r_, c_).Shape.TextFrame.TextRange.Text = t_
            for what, do in (("글 있는 도형", lambda: box.Copy()), ("글 없는 도형", lambda: bare.Copy()), ("도형 안 글만", lambda: box.TextFrame.TextRange.Copy()), ("병합 표", lambda: tshape.Copy())):
                office_copy(do, "Art::GVML ClipFormat" if what != "도형 안 글만" else "HTML Format")
                info(f"PowerPoint {what} 복사 = 클립보드 형식", ", ".join(clip_formats()))
            # 글 있는 도형 → 페이지 본문 · 시트 = 떠 있는 도형(글 포함) - F3 pptAsk(PowerPoint 글 + 그림이면 묻는다)
            office_copy(lambda: box.Copy(), "Art::GVML ClipFormat")
            page_open(env, "zlivep7a", [{"id": "b01", "type": "p", "runs": [{"t": "앞"}]}, {"id": "b02", "type": "p", "runs": [{"t": "뒤"}]}])
            r = env.paste("document.activeElement", PAGE_PRE + "await esc(); await caretIn('b02', 0);")
            d = page_dump(env)
            objs = [o for o in d["objects"] if "글있는도형" in sq(" ".join(block_texts(o)))]
            info("글 있는 도형 → 페이지", f"호출 {[(c['k'], (c['res'] or {}).get('ok')) for c in r['calls']]} · 개체 {[(o.get('type'), o.get('shape')) for o in d['objects']]} · 본문 글 {[sq(' '.join(block_texts(b)))[:20] for b in d['blocks']]} · 알림 '{d['toast'][:80]}'")
            check("글 있는 PowerPoint 도형 → 페이지 = 떠 있는 도형(글 포함 · 본문 글 아님 - F3)", len(objs) == 1 and objs[0].get("type") == "shape" and not any("글있는도형" in sq(" ".join(block_texts(b))) for b in d["blocks"]), [(o.get("type"), block_texts(o)) for o in d["objects"]])
            sheet_open(env, "zlivep7b")
            r = sheet_paste(env, 1, 1)
            dr = env.cdp.ev(SHEET_PRE + "return { drawings: sh().drawings || [], cells: sh().cells || {} };")
            info("글 있는 도형 → 시트", f"호출 {[(c['k'], (c['res'] or {}).get('ok')) for c in r['calls']]} · 개체 {[(x.get('type'), x.get('shape'), x.get('text')) for x in dr['drawings']]} · 칸 {list(dr['cells'])[:6]}")
            check("글 있는 PowerPoint 도형 → 시트 = 도형 개체(글 포함 · 칸 글 아님 - F3)", any("글있는도형" in sq(str(x.get("text") or "")) for x in dr["drawings"]) and not any("글있는도형" in sq(str(v.get("v") if isinstance(v, dict) else v)) for v in dr["cells"].values()), dr)
            # 병합 표 → 페이지 본문 = 표 블록 colspan 2 · 시트 = 병합 유지(F1)
            office_copy(lambda: tshape.Copy(), "Art::GVML ClipFormat")
            page_open(env, "zlivep7c", [{"id": "b01", "type": "p", "runs": [{"t": "앞"}]}, {"id": "b02", "type": "p", "runs": [{"t": "뒤"}]}])
            r = env.paste("document.activeElement", PAGE_PRE + "await esc(); await caretIn('b02', 0);")
            d = page_dump(env)
            tbs = [b for b in d["blocks"] if b.get("type") == "table"]
            c0 = ((tbs[0].get("rows") or [{}])[0].get("cells") or [{}])[0] if tbs else {}
            info("병합 표 → 페이지", f"블록 {[b.get('type') for b in d['blocks']]} · 개체 {len(d['objects'])} · 알림 '{d['toast'][:80]}'")
            check("PowerPoint 병합 표 → 페이지 = 표 블록 · 첫 칸 colspan 2 · 칸 글", len(tbs) == 1 and c0.get("colspan") == 2 and "병합머리" in sq(" ".join(t for x in c0.get("blocks") or [] for t in block_texts(x))), tbs[:1] or d["blocks"])
            sheet_open(env, "zlivep7d")
            r = sheet_paste(env, 0, 0)
            sd = sheet_dump(env)
            info("병합 표 → 시트", f"칸 {sorted(sd['cells'])[:8]} · 병합 {sd['merges']} · 알림 '{sd['toast'][:80]}'")
            check("PowerPoint 병합 표 → 시트 = A1 '병합 머리' · 병합 A1:B1 유지", sq(cell_of(sd, "A1").get("v")) == "병합머리" and any(str(m).upper().startswith("A1:B1") for m in sd["merges"]), {"A1": cell_of(sd, "A1"), "merges": sd["merges"]})
            # ---- P8 만든 PowerPoint → 슬라이드(준 파일 없이 · PG-145 T1) - 글 있는 도형 · 병합 표
            group("PowerPoint(만든 문서) → 슬라이드")
            office_copy(lambda: box.Copy(), "Art::GVML ClipFormat")
            slide_open(env, "zlivep8a", [])
            r = env.paste("document.body", SLIDE_PRE + "await esc();")
            d = slide_dump(env)
            info("글 있는 도형 → 슬라이드", f"호출 {[(c['k'], (c['res'] or {}).get('ok')) for c in r['calls']]} · 요소 {[(e.get('type'), el_texts(e)) for e in d['els']]}")
            check("PowerPoint 글 있는 도형 → 슬라이드 = 도형 하나(글 · 채움 #FFEEAA · 그림 아님)", len(d["els"]) == 1 and d["els"][0].get("type") not in ("image", "text") and "글있는도형" in sq(" ".join(el_texts(d["els"][0]))) and str(d["els"][0].get("fill", "")).upper() == "#FFEEAA", d["els"])
            office_copy(lambda: tshape.Copy(), "Art::GVML ClipFormat")
            slide_open(env, "zlivep8b", [])
            r = env.paste("document.body", SLIDE_PRE + "await esc();")
            d = slide_dump(env)
            tob = [e for e in d["els"] if e.get("type") == "table-obj"]
            info("병합 표 → 슬라이드", f"요소 {[(e.get('type'), len(e.get('rows') or [])) for e in d['els']]}")
            c0 = tcell(tob[0]["rows"][0]["cells"][0]) if tob else {}
            check("PowerPoint 병합 표 → 슬라이드 = 표 객체 2×3 · 첫 칸 '병합 머리' span [1, 2]", len(d["els"]) == 1 and len(tob) == 1 and len(tob[0]["rows"]) == 2 and sq(c0.get("v")) == "병합머리" and list(c0.get("span") or []) == [1, 2], tob[:1] or d["els"])

            # ---- D9 판정 - PowerPoint 선 · 글 상자 → 페이지 · 시트가 개체로 들어오는가(docs/pages.md:103 · sheets.md:183)
            group("PowerPoint 선 · 글 상자 → 페이지 · 시트 (D9)")
            ln9 = sl7.Shapes.AddLine(60, 330, 300, 330)
            ln9.Line.ForeColor.RGB = 0x0000C0  # #C00000
            tb9 = sl7.Shapes.AddTextbox(1, 340, 310, 220, 40)
            tb9.TextFrame.TextRange.Text = "PPT 글 상자"
            rng9 = sl7.Shapes.Range([ln9.Name, tb9.Name])
            office_copy(lambda: rng9.Copy(), "Art::GVML ClipFormat")
            info("선 + 글 상자 복사 = 클립보드 형식", ", ".join(clip_formats()))
            page_open(env, "zlivep9a", [{"id": "b01", "type": "p", "runs": [{"t": "앞"}]}, {"id": "b02", "type": "p", "runs": [{"t": "뒤"}]}])
            r = env.paste("document.activeElement", PAGE_PRE + "await esc(); await caretIn('b02', 0);")
            d = page_dump(env)
            info("선 + 글 상자 → 페이지", f"호출 {[(c['k'], (c['res'] or {}).get('ok')) for c in r['calls']]} · 개체 {[(o.get('type'), o.get('shape'), sq(' '.join(block_texts(o)))[:12]) for o in d['objects']]} · 본문 {[sq(' '.join(block_texts(b)))[:12] for b in d['blocks']]} · 알림 '{d['toast'][:80]}'")
            check("PowerPoint 선 + 글 상자 → 페이지 = 떠 있는 개체 2개(선 · 글 'PPT 글 상자' · 그림 아님 - D9)", len(d["objects"]) == 2 and all(o.get("type") == "shape" for o in d["objects"]) and any("PPT글상자" in sq(" ".join(block_texts(o))) for o in d["objects"]),
                  [(o.get("type"), o.get("shape")) for o in d["objects"]])
            sheet_open(env, "zlivep9b")
            r = sheet_paste(env, 1, 1)
            dr = env.cdp.ev(SHEET_PRE + "return { drawings: sh().drawings || [], cells: sh().cells || {} };")
            info("선 + 글 상자 → 시트", f"호출 {[(c['k'], (c['res'] or {}).get('ok')) for c in r['calls']]} · 개체 {[(x.get('type'), x.get('shape'), x.get('text')) for x in dr['drawings']]} · 칸 {list(dr['cells'])[:6]}")
            check("PowerPoint 선 + 글 상자 → 시트 = 개체 2개(선 · 글 상자 글 · 칸 글 아님 - D9)", len(dr["drawings"]) == 2 and any("PPT글상자" in sq(str(x.get("text") or "")) for x in dr["drawings"]) and not dr["cells"], dr)
        finally:
            pres7.Saved = True
            pres7.Close()

        # ---- P10 F17(0.25.221) 슬라이드 골라 붙여넣기(Ctrl+Alt+V)의 PowerPoint 도형 '개체로'(ppt) - 글 있는 도형 · 글 없는 도형
        group("PowerPoint 도형 → 슬라이드 Ctrl+Alt+V '개체로' (F17)")
        pres10, sl10 = ppt_new_slide(app)
        try:
            box10 = sl10.Shapes.AddShape(1, 60, 60, 220, 80)
            box10.TextFrame.TextRange.Text = "개체로 글 도형"
            box10.Fill.ForeColor.RGB = 0xAAEEFF  # #FFEEAA
            bare10 = sl10.Shapes.AddShape(9, 320, 60, 100, 80)  # 타원 · 글 없음
            bare10.Fill.ForeColor.RGB = 0xC0C000  # #00C0C0
            for what, shp, kw, deck in (("글 있는 도형", box10, "개체로글도형", "zlivef17a"), ("글 없는 도형", bare10, None, "zlivef17b")):
                if not office_copy(lambda s=shp: s.Copy(), "Art::GVML ClipFormat"):
                    check(f"PowerPoint {what} 복사가 클립보드에 올라왔다(Art::GVML)", False, clip_formats())
                    continue
                slide_open(env, deck, [])
                g = env.special(SLIDE_PRE + "await esc();", "ppt")
                d = slide_dump(env)
                cp = [c for c in g["calls"] if c["k"] == "clip-paste"]
                res = (cp[0]["res"] if cp else None) or {}
                ed = env.cdp.ev(SLIDE_PRE + "const id = S.sel; KD('Enter'); await w(500); const ok = !!(S.editing && S.editing.el && S.editing.el.id === id);"
                                " if (S.editing) KD('Escape', {}, S.editing.ed); await w(300); return { id, ok };") if d["els"] else {"id": None, "ok": False}
                info(f"{what} → 슬라이드 Ctrl+Alt+V", f"창 항목 {g['opts']} · 꺼짐 {g['off']} · 고름 {g['picked']} · clip-paste {res.get('ok')} {res.get('reason', '')} · 요소 {[(e.get('type'), el_texts(e)[:1]) for e in d['els']]} · 편집 {ed.get('ok')} · 알림 '{g['toast'][:80]}'")
                check(f"{what} → Ctrl+Alt+V 창에 '개체로'(ppt) 항목이 있고 켜짐", "ppt" in g["opts"] and "ppt" not in g["off"], {"opts": g["opts"], "off": g["off"]})
                if kw:
                    check(f"{what} → [개체로] = 서버가 도형을 읽음(clip-paste ok) · 요소 하나(그림 · 글 상자 아님) · 글 '개체로 글 도형'", g["picked"] and res.get("ok") is True and len(d["els"]) == 1
                          and d["els"][0].get("type") not in ("image", "text") and kw in sq(" ".join(el_texts(d["els"][0]))), {"calls": g["calls"], "els": d["els"]})
                    check(f"{what} → [개체로] 결과는 편집할 수 있는 요소(Enter 로 글 편집이 열림)", bool(ed.get("ok")), ed)
                else:
                    # 의심: navigator.clipboard.read 의 PNG(브라우저가 다시 만든 것)와 paste 이벤트의 PNG 해시가 달라 서버가 nomatch - 이 다리는 두 길 모두 같은 원본 PNG 를 준다(아래 Ctrl+V 와 견줌)
                    info(f"{what} → [개체로] 결과(nomatch 인가)", f"clip-paste {res.get('ok')} reason={res.get('reason')} · 요소 {[e.get('type') for e in d['els']]}")
                    office_copy(lambda s=shp: s.Copy(), "Art::GVML ClipFormat")
                    slide_open(env, deck + "v", [])
                    r = env.paste("document.body", SLIDE_PRE + "await esc();")
                    d2 = slide_dump(env)
                    cp2 = [c for c in r["calls"] if c["k"] == "clip-paste"]
                    res2 = (cp2[0]["res"] if cp2 else None) or {}
                    info(f"{what} → 같은 것을 Ctrl+V(견줌)", f"clip-paste {res2.get('ok')} reason={res2.get('reason')} · 요소 {[e.get('type') for e in d2['els']]} · 그림 {r['clip']['png']}바이트")
        finally:
            pres10.Saved = True
            pres10.Close()

        # ---- P11 F13(0.25.221) PowerPoint 차트만 → 페이지 · 시트(차트 개체가 없는 화면) = 그림 + '차트는 그림으로 넣었습니다' 알림
        group("PowerPoint 차트만 → 페이지 · 시트 (F13)")
        pres11, ch11, how11 = ppt_chart(app, env.work)  # python-pptx pptx 열기 → AddChart2 → AddChart(까닭은 요약에)
        try:
            if ch11 is None:
                skip("PowerPoint 차트 만들기", f"세 방법 모두 실패 - {how11}"[:900])
            else:
                info("PowerPoint 차트 만들기", how11)
                check("숨은 PowerPoint 의 차트 복사가 클립보드에 올라왔다(Art::GVML)", office_copy(lambda: ch11.Copy(), "Art::GVML ClipFormat"), clip_formats())
                wait_chart = "for (let i = 0; i < 40 && !/차트는 그림으로/.test(toastT()); i++) await w(100); return toastT();"
                page_open(env, "zlivef13a", [{"id": "b01", "type": "p", "runs": [{"t": "앞"}]}, {"id": "b02", "type": "p", "runs": [{"t": "뒤"}]}])
                r = env.paste("document.activeElement", PAGE_PRE + "await esc(); await caretIn('b02', 0);")
                tst = env.cdp.ev(PAGE_PRE + wait_chart)
                d = page_dump(env)
                cp = [c for c in r["calls"] if c["k"] == "clip-paste"]
                res = (cp[0]["res"] if cp else None) or {}
                n_img = sum(1 for b in d["blocks"] if b.get("type") == "image") + sum(1 for o in d["objects"] if o.get("type") == "image")
                info("차트 → 페이지", f"clip-paste {res.get('ok')} reason={res.get('reason')} skipped={res.get('skipped')} · 블록 {[b.get('type') for b in d['blocks']]} · 개체 {[o.get('type') for o in d['objects']]} · 알림 '{tst[:100]}'")
                check("PowerPoint 차트만 → 페이지 = 그림 하나 · 알림 '차트는 그림으로 넣었습니다'(F13)", n_img == 1 and "차트는 그림으로" in tst, {"res": res, "blocks": [b.get("type") for b in d["blocks"]], "toast": tst})
                office_copy(lambda: ch11.Copy(), "Art::GVML ClipFormat")
                sheet_open(env, "zlivef13b")
                r = sheet_paste(env, 1, 1)
                tst = env.cdp.ev(SHEET_PRE + "const toastT = () => (document.querySelector('#toast') || {}).textContent || ''; " + wait_chart)
                dr = env.cdp.ev(SHEET_PRE + "return { drawings: sh().drawings || [] };")
                info("차트 → 시트", f"호출 {[(c['k'], (c['res'] or {}).get('ok'), (c['res'] or {}).get('reason')) for c in r['calls']]} · 개체 {[x.get('type') for x in dr['drawings']]} · 알림 '{tst[:100]}'")
                check("PowerPoint 차트만 → 시트 = 떠 있는 그림 하나 · 알림 '차트는 그림으로 넣었습니다'(F13)", [x.get("type") for x in dr["drawings"]] == ["image"] and "차트는 그림으로" in tst, {"drawings": dr["drawings"], "toast": tst})
        finally:
            if pres11 is not None:
                pres11.Saved = True
                pres11.Close()
    finally:
        if started:
            try:
                app.Quit()
            except Exception as e:  # noqa: BLE001
                print("PowerPoint 정리 실패:", e)


# ---------------------------------------------------------------- Word
def wtext(s):
    """Word 문단 글 - 문단 끝 · 칸 끝 표시와 제어 문자를 뺀다(줄바꿈 \\x0b 는 \\n 으로)."""
    return re.sub(r"[\x00-\x09\x0c-\x1f]", "", str(s or "").replace("\x0b", "\n")).replace(" ", " ")


PIC = "\u25a3"  # 그림 자리 표지 - Word 의 글 속 그림('/' · \x01)과 페이지의 U+FFFC · 그림 블록을 같은 글자로 견준다(F1)


def word_list_kind(lf, lt):
    """Word 목록 종류 - ListType 만으로는 글머리를 번호로 잘못 읽는다(F5). 그 수준의 NumberStyle 23(wdListNumberStyleBullet) = 글머리."""
    if not lt:
        return None
    try:
        return "bullet" if int(lf.ListTemplate.ListLevels(int(lf.ListLevelNumber)).NumberStyle) == 23 else "number"
    except Exception:  # noqa: BLE001 - 목록 서식 틀이 없는 목록
        return "bullet" if lt == 2 else "number" if lt in (3, 4, 5) else None


def word_para_text(rng):
    """문단 글 - 글 속 그림은 Range.Text 에 \x01 또는 '/' 로 나온다 → 그림 표지(그림 수만큼 · F1)."""
    raw = str(rng.Text or "")
    n = int(rng.InlineShapes.Count)
    if n:
        raw = raw.replace("\x01", PIC) if "\x01" in raw else raw.replace("/", PIC, n)
    return wtext(raw)


def word_truth(doc, trace=None):
    """Word 문서의 사실 - 본문 문단 [{t, lvl(개요 수준), list, ll, ls(번호 글자), bold}] (표 안 제외 · 빈 문단 제외 · 그림 = PIC) · 표 [[칸 글…]](읽는 차례).
    trace = 이름을 주면 읽는 단계마다 저장 상태(Saved)를 INFO 로 남긴다(F7 - 어느 읽기가 Saved 를 바꾸는지)."""
    body = []
    for p in doc.Paragraphs:
        rng = p.Range
        if not rng.Information(12):  # 표 안 제외
            body.append((p, rng))
    if trace:
        saved_note(trace, doc, "Information(12)")
    paras = []
    for p, rng in body:
        t = word_para_text(rng)
        if not t.strip():
            continue
        lf = rng.ListFormat
        lt = int(lf.ListType)
        try:
            sn = str(p.Style.NameLocal or "")
        except Exception:  # noqa: BLE001 - 스타일을 못 읽는 문단
            sn = ""
        paras.append({"t": t, "lvl": int(p.OutlineLevel), "sn": sn, "list": word_list_kind(lf, lt), "ll": int(lf.ListLevelNumber) - 1 if lt else 0, "ls": lf.ListString if lt else "", "bold": rng.Font.Bold == -1})
    if trace:
        saved_note(trace, doc, "ListFormat")
    tables = []
    for tb in doc.Tables:
        cells = [(int(c.RowIndex), int(c.ColumnIndex), wtext(c.Range.Text)) for c in tb.Range.Cells]
        tables.append([t for _r, _c, t in sorted(cells)])
    if trace:
        saved_note(trace, doc, "표 칸(Cells)")
    return paras, tables


HEAD_STYLES = ("title", "h1", "h2", "h3")
TITLE_NAMES = re.compile(r"^(문서 제목|title|제목)$", re.I)


def want_style(x):
    """Word 문단 → 기대 페이지 스타일 - 스타일 이름이 문서 제목 · Title · 제목이면 title(DP-P84), 개요 1~3 이면 h1~h3, 그 밖은 None(판정 안 함)."""
    if TITLE_NAMES.match(str(x.get("sn") or "").strip()):
        return "title"
    return f"h{x['lvl']}" if x["lvl"] in (1, 2, 3) else None


def page_truth(blocks):
    """페이지 블록 → 같은 꼴(본문 문단 · 표)."""
    paras, tables, other = [], [], []
    for b in blocks:
        if b.get("type") == "table":
            tables.append(["\n".join(t for x in c.get("blocks") or [] for t in block_texts(x)) for r in b.get("rows") or [] for c in r.get("cells") or []])
        elif b.get("type") == "image":  # 그림 블록 = 그림 하나뿐인 문단(F1 · F2)
            paras.append({"t": PIC, "style": None, "list": None, "ll": 0, "bold": False})
        elif b.get("type") == "p":
            t = runs_text(b).replace("\ufffc", PIC)
            if t.strip():
                runs = [r for r in b.get("runs") or [] if r.get("t", "").strip()]
                # 제목 스타일(h1~h3 · title) 문단은 굵은 것으로 친다 - Word 의 제목 문단은 굵게지만 페이지는 스타일로 굵게 보이고 runs 에 b 가 없다(DP-P84 뒤)
                paras.append({"t": t, "style": b.get("style"), "list": (b.get("list") or {}).get("kind"), "ll": (b.get("list") or {}).get("level", 0), "bold": b.get("style") in HEAD_STYLES or (bool(runs) and all(r.get("b") for r in runs))})
        else:
            other.append(b.get("type"))
    return paras, tables, other


def bold_mismatch(wp, pp):
    """통째로 굵은 문단 비교 → (어긋난 것 [글], 견준 문단 수). 제목 문단(Word 기대가 title · h1~h3 이거나 페이지가 제목 스타일)은 뺀다 -
    Word 제목 스타일은 판(테마)마다 굵기가 달라(새 Word 의 제목 1 · 문서 제목은 굵지 않음) 굵기로 견줄 수 없고, 제목 여부는 제목 수준 판정이 본다(0.25.214 실물 '굵은 문단 0개' FAIL)."""
    pairs = [(i, x, y) for i, (x, y) in enumerate(zip(wp, pp)) if want_style(x) not in HEAD_STYLES and y.get("style") not in HEAD_STYLES]
    return [f"{i}:{x['t'][:14]!r} Word {x['bold']} ≠ 페이지 {y['bold']}" for i, x, y in pairs if x["bold"] != y["bold"]], len(pairs)


def compare_doc(name, wp, wt, blocks):
    pp, pt, other = page_truth(blocks)
    info(name, f"Word 문단 {len(wp)} · 표 {len(wt)} → 페이지 문단 {len(pp)} · 표 {len(pt)} · 그 밖 {sorted(set(map(str, other)))}")
    if any(x["list"] for x in wp):
        info(name, "Word 목록 글자(ListString) " + " | ".join(f"{x['t'][:8]!r} {x['ls']!r}={x['list']} L{x['ll']}" for x in wp if x["list"])[:400])
    a, b = [sq(x["t"]) for x in wp], [sq(x["t"]) for x in pp]
    same = a == b
    if not same:
        import difflib
        ops = [o for o in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes() if o[0] != "equal"]
        extra = f"문단 {len(a)} → {len(b)} · 다른 곳 {len(ops)} - " + " | ".join(f"{o[0]} Word[{o[1]}:{o[2]}] {[x[:16] for x in a[o[1]:o[2]][:2]]} ↔ 페이지[{o[3]}:{o[4]}] {[x[:16] for x in b[o[3]:o[4]][:2]]}" for o in ops[:3])
    check(f"{name} · 본문 문단 글이 차례대로 같다({len(a)}문단)", same, "" if same else extra)
    if same:
        bad = [f"{i}:{x['t'][:14]!r} Word 수준 {x['lvl']} · 스타일 {x.get('sn')!r} ≠ {y['style']}" for i, (x, y) in enumerate(zip(wp, pp)) if want_style(x) and y["style"] != want_style(x)]
        check(f"{name} · 제목 수준(문서 제목 스타일 = title · 개요 1~3 = h1~h3 · {sum(1 for x in wp if want_style(x))}개)", not bad, f"{len(bad)}건 - " + " | ".join(bad[:4]))
        bad = [f"{i}:{x['t'][:14]!r} Word {x['list']} L{x['ll']} ≠ {y['list']} L{y['ll']}" for i, (x, y) in enumerate(zip(wp, pp)) if (x["list"], x["ll"] if x["list"] else 0) != (y["list"], y["ll"] if y["list"] else 0)]
        check(f"{name} · 목록 종류 · 수준({sum(1 for x in wp if x['list'])}문단)", not bad, f"{len(bad)}건 - " + " | ".join(bad[:4]))
        bad, n_b = bold_mismatch(wp, pp)
        check(f"{name} · 통째로 굵은 문단(제목 문단 빼고 {n_b}문단 중 Word 굵게 {sum(1 for x, y in zip(wp, pp) if x['bold'] and want_style(x) not in HEAD_STYLES and y.get('style') not in HEAD_STYLES)}개)", not bad, f"{len(bad)}건 - " + " | ".join(bad[:5]))
    else:
        junk = [y["t"][:20] for y in pp for x in wp if x["ls"] and sq(y["t"]) == sq(x["ls"] + x["t"])]
        check(f"{name} · 번호 · 글머리 글자가 본문 글로 섞이지 않았다", not junk, junk[:4])
    ta, tb2 = [[sq(c) for c in t] for t in wt], [[sq(c) for c in t] for t in pt]
    bad = [f"표 {i + 1}: 칸 {len(x)} → {len(y)}" + ("" if len(x) != len(y) else " · 다른 칸 " + str(next((k for k in range(len(x)) if x[k] != y[k]), -1))) for i, (x, y) in enumerate(zip(ta, tb2)) if x != y]
    check(f"{name} · 표 {len(wt)}개가 편집 가능한 표로(칸 수 · 칸 글 같음)", len(ta) == len(tb2) and not bad, f"표 {len(ta)} → {len(tb2)} · " + " | ".join(bad[:4]))


def _hex_or_none(v):
    v = int(v)
    return bgr_hex(v) if v >= 0 else None  # wdColorAutomatic(-16777216) 등 음수 = 자동


def word_table_props(tb):
    """Word 표 하나의 사실 - 칸마다 {r, c, t, bg, bold, color, align, sa, w, tls(위 선 종류), bc(위 선 색), blw(아래 선 굵기)} (행 · 열 차례).
    LineWidth: 4 = 0.5pt · 6 = 0.75pt · 8 = 1pt · 12 = 1.5pt · Alignment 2 = 오른쪽."""
    cells = []
    for c in tb.Range.Cells:
        rg = c.Range
        top, bot = c.Borders(-1), c.Borders(-3)  # wdBorderTop · wdBorderBottom
        cells.append({"r": int(c.RowIndex), "c": int(c.ColumnIndex), "t": wtext(rg.Text), "bg": _hex_or_none(c.Shading.BackgroundPatternColor),
                      "bold": rg.Font.Bold == -1, "color": _hex_or_none(rg.Font.Color), "align": int(rg.ParagraphFormat.Alignment), "sa": float(rg.ParagraphFormat.SpaceAfter),
                      "w": float(c.Width), "np": int(rg.Paragraphs.Count), "lb": "\n" in wtext(rg.Text), "tls": int(top.LineStyle), "bc": _hex_or_none(top.Color), "blw": int(bot.LineWidth) if int(bot.LineStyle) else 0})
    return sorted(cells, key=lambda x: (x["r"], x["c"]))


def pgtable_word_checks(cells):
    """페이지 시험 표(머리 2칸 · 채움 · 굵은 빨강 · 오른쪽 정렬 + 아래 굵은 선 · 가로 병합) → Word 표 사실의 판정 [(이름, 참거짓, 덤프)] (0.25.214)."""
    by = {sq(x["t"]): x for x in cells}
    h1, h2, m11, m12, m21 = (by.get(k) or {} for k in ("머리1", "머리2", "굵빨", "오른쪽", "합친칸둘째줄"))
    out = [("칸 글 차례 · 칸 수 5(가로 병합 = 3행에 칸 하나)", [sq(x["t"]) for x in cells] == ["머리1", "머리2", "굵빨", "오른쪽", "합친칸둘째줄"] and sum(1 for x in cells if x["r"] == 3) == 1, [(x["r"], x["c"], x["t"]) for x in cells]),
           ("머리 행 - 칸 채움 #F0F0F0 · 굵게", all(x.get("bg") == "#F0F0F0" and x.get("bold") for x in (h1, h2)), [(x.get("bg"), x.get("bold")) for x in (h1, h2)]),
           ("칸 채움 #FFEEAA · 굵게 · 글자색 #C00000", m11.get("bg") == "#FFEEAA" and m11.get("bold") and m11.get("color") == "#C00000", m11),
           ("오른쪽 정렬 · 아래 굵은 선(1.5pt 근처 ≥ 1pt · 보통 칸보다 굵게)", m12.get("align") == 2 and m12.get("blw", 0) >= 8 and m12.get("blw", 0) > h1.get("blw", 99), {"m12": (m12.get("align"), m12.get("blw")), "h1 blw": h1.get("blw")}),
           ("모든 칸에 선(위 선 있음 · 색 #8A8A8A)", bool(cells) and all(x["tls"] != 0 and x["bc"] == "#8A8A8A" for x in cells), [(x["t"], x["tls"], x["bc"]) for x in cells]),
           ("문단 뒤 간격 0(Word 기본 8pt 가 끼지 않음)", bool(cells) and all(abs(x["sa"]) < 0.5 for x in cells), [x["sa"] for x in cells]),
           ("열 너비 비 30:70 · 병합 칸 = 두 열 합", bool(h1 and h2 and m21) and abs(h1["w"] / max(1, h1["w"] + h2["w"]) - 0.3) < 0.06 and abs(m21["w"] - h1["w"] - h2["w"]) < 3, [(x.get("t"), x.get("w")) for x in (h1, h2, m21)]),
           ("칸 안 두 문단 → Word 한 칸 · 한 문단 안 줄바꿈(same-cell br · DP-P91)", m21.get("np") == 1 and m21.get("lb") is True, {k: m21.get(k) for k in ("t", "np", "lb")})]
    return out


def case_word(env, a):
    w_app, doc = running("Word.Application", a.docx) if a.docx else (None, None)
    own = wc.DispatchEx("Word.Application")
    own.Visible = False
    own.DisplayAlerts = 0
    try:
        # ---- W1 만든 문서(가짜 글) - 제목 · 글자 서식 · 목록 수준 · 병합 표 · 그림 · 쪽 나누기
        group("Word → 페이지 (만든 문서)")
        from PIL import Image
        png = env.work / "live-pic.png"
        Image.new("RGB", (80, 40), (0, 112, 192)).save(png)
        d = own.Documents.Add()
        lines = ["워드 제목", "제목 하나", "제목 둘", "제목 셋", "보통 굵게 기울임 밑줄 빨강 형광", "번호 하나", "번호 둘", "글머리 하나", "글머리 둘", "표 자리", "그림 자리", "쪽 나누기 앞", "끝 문단"]
        d.Content.Text = "\r".join(lines + [""])  # 끝 빈 문단 = 빈 문단 안 그림 자리(F2)
        P = lambda i: d.Paragraphs(i)  # noqa: E731
        for i, st in ((1, -63), (2, -2), (3, -3), (4, -4)):
            P(i).Style = st
        ws_ = P(5).Range.Words
        ws_(2).Font.Bold = True
        ws_(3).Font.Italic = True
        ws_(4).Font.Underline = 1
        ws_(5).Font.Color = 0x0000FF
        ws_(6).HighlightColorIndex = 7
        d.Range(P(6).Range.Start, P(7).Range.End).ListFormat.ApplyNumberDefault()
        d.Range(P(8).Range.Start, P(9).Range.End).ListFormat.ApplyBulletDefault()
        P(9).Range.ListFormat.ListIndent()
        P(12).Range.InsertBreak(7)
        d.InlineShapes.AddPicture(str(png), False, True, P(11).Range)
        tb = d.Tables.Add(P(10).Range, 2, 2)
        tb.Borders.Enable = True
        tb.Cell(1, 1).Merge(tb.Cell(1, 2))
        tb.Cell(1, 1).Range.Text = "병합 머리"
        tb.Cell(1, 1).Shading.BackgroundPatternColor = 0xF3E2D9
        tb.Cell(2, 1).Range.Text = "가"
        tb.Cell(2, 2).Range.Text = "나"
        last = d.Paragraphs.Last.Range
        d.InlineShapes.AddPicture(str(png), False, True, d.Range(last.Start, last.Start))
        wp, wt = word_truth(d)
        check("숨은 Word 의 복사가 클립보드에 올라왔다", office_copy(lambda: d.Content.Copy()))
        empty = [{"id": "w01", "type": "p", "runs": [{"t": "앞 문단"}]}, {"id": "wE", "type": "p", "runs": []}]
        page_open(env, "zlivew1", empty)
        r = env.paste("document.activeElement", PAGE_PRE + "await esc(); await caretIn('wE', 0);")
        dump = page_dump(env)
        new = dump["blocks"][1:]
        info("붙여넣기", f"클립 {r['n']:02d} · HTML {r['clip']['h']}자 · 그림 {r['clip']['png']}바이트 · 서버 호출 {[(c['k'], (c['res'] or {}).get('ok'), (c['res'] or {}).get('reason')) for c in r['calls']]} · 블록 {[(b.get('type'), b.get('style') or (b.get('list') or {}).get('kind') or '') for b in new]} · 알림 '{dump['toast'][:80]}'")
        compare_doc("만든 문서", wp, wt, new)
        byt = {sq(runs_text(b)): b for b in new if b.get("type") == "p"}
        check("제목 스타일(Title) = 페이지 제목", (byt.get("워드제목") or {}).get("style") == "title", byt.get("워드제목"))
        fm = (byt.get("보통굵게기울임밑줄빨강형광") or {}).get("runs") or []
        of = lambda word: next((x for x in fm if word in x.get("t", "")), {})  # noqa: E731
        check("글자 서식 - 굵게 · 기울임 · 밑줄 · 글자색 #FF0000 · 형광", of("굵게").get("b") is True and of("기울임").get("i") is True and of("밑줄").get("u") is True and str(of("빨강").get("c", "")).upper() == "#FF0000" and bool(of("형광").get("hl")), fm)
        tbl = next((b for b in new if b.get("type") == "table"), None)
        c11 = ((tbl or {}).get("rows") or [{}])[0].get("cells", [{}])[0]
        check("병합 칸(가로 2) + 칸 채움 #D9E2F3", bool(tbl) and c11.get("colspan") == 2 and str(c11.get("fill", "")).upper() == "#D9E2F3", c11)
        srcs = [str(b.get("src") or "") for b in new if b.get("src") or b.get("type") in ("image", "img")] + [str((x.get("img") or {}).get("src") or "") for b in new for x in b.get("runs") or [] if x.get("img")]
        check("문서 안 그림 2장이 그림으로(블록 · 글 속 그림 · 작업 공간에 저장 · data: 아님)", len(srcs) == 2 and all(x and not x.startswith("data:") for x in srcs), {"srcs": [x[:40] for x in srcs], "blocks": [b.get("type") for b in new]})
        tail = [b for b in new if b.get("type") != "p" or runs_text(b).strip() or any(x.get("img") for x in b.get("runs") or [])]
        check("빈 문단 안 그림 → 그림 블록", bool(tail) and tail[-1].get("type") == "image", [(b.get("type"), runs_text(b)[:8]) for b in tail[-3:]])
        check("쪽 나누기 유지", any(b.get("type") == "break" for b in new), [b.get("type") for b in new])
        # ---- W2 그림만 복사 → 그림
        office_copy(lambda: d.InlineShapes(1).Range.Copy(), "CF_BITMAP")
        page_open(env, "zlivew2", empty)
        r = env.paste("document.activeElement", PAGE_PRE + "await esc(); await caretIn('wE', 0);")
        dump = page_dump(env)
        new = dump["blocks"]
        oimg = [o for o in dump["objects"] if o.get("type") in ("image", "img")]
        info("그림만", f"클립 {r['n']:02d} · 형식 {len(r['clip']['fmts'])} · HTML {r['clip']['h']}자 · 그림 {r['clip']['png']}바이트 · 호출 {[(c['k'], (c['res'] or {}).get('ok'), (c['res'] or {}).get('reason')) for c in r['calls']]} · 블록 {[b.get('type') for b in new]} · 개체 {[o.get('type') for o in dump['objects']]}")
        check("그림만 복사 → 본문 그림 블록 하나(떠 있는 개체 그림 없음 · DP-P86)", sum(1 for b in new if b.get("type") == "image") == 1 and not oimg, {"blocks": [b.get("type") for b in new], "objects": [o.get("type") for o in dump["objects"]]})
        # ---- W3 표 칸에 목록 · 글 상자에 서식 글
        cellb = lambda i, t: {"id": i, "blocks": [{"id": "q" + i, "type": "p", "runs": [{"t": t}]}]}  # noqa: E731
        blocks = [{"id": "w01", "type": "p", "runs": [{"t": "첫 문단"}]}, {"id": "tt1", "type": "table", "cols": [50, 50], "rows": [{"id": "r1", "cells": [cellb("c11", "갑"), cellb("c12", "을")]}, {"id": "r2", "cells": [cellb("c21", "병"), cellb("c22", "정")]}]}, {"id": "w03", "type": "p", "runs": [{"t": "끝"}]}]
        objects = [{"id": "PB", "type": "shape", "shape": "rect", "anchor": "w01", "rel": "page", "x": 100, "y": 100, "w": 60, "h": 25, "line": None, "blocks": [{"id": "pb1", "type": "p", "runs": [{"t": "글상자"}]}]}]
        office_copy(lambda: d.Range(P(6).Range.Start, P(9).Range.End).Copy())
        page_open(env, "zlivew3", blocks, objects)
        r = env.paste("document.activeElement", PAGE_PRE + "await esc(); await cellCaret('c11', false);")
        dump = page_dump(env)
        t1 = next(b for b in dump["blocks"] if b.get("id") == "tt1")
        cb = t1["rows"][0]["cells"][0].get("blocks") or []
        check("표 칸 하나에 번호 · 글머리 목록 → 행이 늘지 않고(2행 2열) 그 칸 안에 목록 문단", len(t1["rows"]) == 2 and all(len(x["cells"]) == 2 for x in t1["rows"]) and sum(1 for b in cb if b.get("list")) >= 4,
              {"rows": len(t1["rows"]), "cell": [(runs_text(b)[:10], (b.get("list") or {}).get("kind")) for b in cb]})
        office_copy(lambda: P(5).Range.Copy())
        r = env.paste("document.activeElement", PAGE_PRE + "await esc(); await boxCaret('PB');")
        dump = page_dump(env)
        pb = next(o for o in dump["objects"] if o.get("id") == "PB")
        runs = [x for b in pb.get("blocks") or [] for x in b.get("runs") or []]
        check("글 상자 안에 서식 있는 글 → 굵게 · 글자색 유지", any(x.get("b") for x in runs) and any(x.get("c") for x in runs), runs)

        # ---- W4 페이지 → Word
        group("페이지 → Word")
        kc = lambda i, t, **k: {"id": i, **k, "blocks": [{"id": "q" + i, "type": "p", "runs": [{"t": t}]}]}  # noqa: E731
        blocks = [{"id": "k0", "type": "p", "style": "title", "runs": [{"t": "문서 제목"}]}, {"id": "k1", "type": "p", "style": "h1", "runs": [{"t": "큰 제목"}]}, {"id": "k1b", "type": "p", "style": "h2", "runs": [{"t": "작은 제목"}]},
                  {"id": "k2", "type": "p", "list": {"kind": "bullet", "level": 0}, "runs": [{"t": "항목 가"}]}, {"id": "k2b", "type": "p", "list": {"kind": "bullet", "level": 1}, "runs": [{"t": "항목 가-1"}]},
                  {"id": "k3", "type": "p", "list": {"kind": "number", "level": 0}, "runs": [{"t": "항목 나"}]},
                  {"id": "kt", "type": "table", "cols": [50, 50], "rows": [{"id": "kr1", "cells": [kc("kc11", "머리 병합", colspan=2, fill="#D9E2F3")]}, {"id": "kr2", "cells": [kc("kc21", "ㄱ"), kc("kc22", "ㄴ")]}]},
                  {"id": "k4", "type": "p", "runs": [{"t": "보통 "}, {"t": "굵게", "b": True}, {"t": " "}, {"t": "빨강", "c": "#C00000"}, {"t": " "}, {"t": "기울임", "i": True}]}, {"id": "k5", "type": "p", "runs": [{"t": "복사 끝"}]}]
        page_open(env, "zlivew4", blocks)
        c = env.copy("null", PAGE_PRE + "await esc(); E.ed.focus(); E.ed.select({ id: 'k0', off: 0 }, { id: 'k5', off: 4 }); await w(300);")
        check("복사를 화면이 처리했다(HTML 에 제목 · 목록 · 표)", c["pd"] and "<h1" in c["h"] and "<table" in c["h"] and "<li" in c["h"], {"pd": c["pd"], "h": c["h"][:300]})
        d2 = own.Documents.Add()
        clip_guard("Office 붙이기 전")
        d2.Content.Paste()
        wp, wt = word_truth(d2)
        by = {sq(x["t"]): x for x in wp}
        info("Word 에 들어간 것", f"문단 {[(x['t'][:8], x['lvl'], x['list'], x['ll']) for x in wp]} · 표 {wt}")
        check("문단 글이 차례대로(제목 · 목록 · 본문)", [sq(x["t"]) for x in wp] == ["문서제목", "큰제목", "작은제목", "항목가", "항목가-1", "항목나", "보통굵게빨강기울임", "복사끝"], [x["t"] for x in wp])
        check("제목이 Word 제목 수준으로(큰 제목 = 개요 1 · 작은 제목 = 개요 2)", (by.get("큰제목") or {}).get("lvl") == 1 and (by.get("작은제목") or {}).get("lvl") == 2, [(x["t"], x["lvl"]) for x in wp[:3]])
        check("목록이 Word 목록으로(글머리 2 · 번호 1 · 안쪽 수준)", (by.get("항목가") or {}).get("list") == "bullet" and (by.get("항목가-1") or {}).get("list") == "bullet" and (by.get("항목가-1") or {}).get("ll", 0) >= 1 and (by.get("항목나") or {}).get("list") == "number", [(x["t"], x["list"], x["ll"]) for x in wp])
        check("표가 Word 표로(칸 3 = 병합 + 2 · 칸 글)", len(wt) == 1 and [sq(t) for t in wt[0]] == ["머리병합", "ㄱ", "ㄴ"], wt)
        if d2.Tables.Count:
            sh0 = d2.Tables(1).Range.Cells(1).Shading.BackgroundPatternColor
            check("병합 칸 채움 #D9E2F3", bgr_hex(sh0) == "#D9E2F3", bgr_hex(sh0) if sh0 >= 0 else sh0)
        fr = next((p.Range for p in d2.Paragraphs if sq(wtext(p.Range.Text)) == "보통굵게빨강기울임"), None)
        if fr is not None:
            wd = {sq(fr.Words(i).Text): fr.Words(i).Font for i in range(1, fr.Words.Count + 1)}
            check("글자 서식 - 굵게 · 글자색 #C00000 · 기울임", bool(wd.get("굵게") and wd["굵게"].Bold) and bool(wd.get("빨강")) and bgr_hex(wd["빨강"].Color) == "#C00000" and bool(wd.get("기울임") and wd["기울임"].Italic), {k: (v.Bold, bgr_hex(v.Color) if v.Color >= 0 else v.Color, v.Italic) for k, v in wd.items()})

        # ---- W6 페이지 표 → Word(칸 범위 · 본문 범위 복사) - 칸 채움 · 선 · 굵게 · 색 · 정렬 · 간격 · 너비 · 병합 · 칸 안 줄바꿈(0.25.214)
        group("페이지 표 → Word")
        tc = lambda i, runs, **k: {"id": i, **k, "blocks": [{"id": "q" + i, "type": "p", "runs": runs}]}  # noqa: E731
        tw = {"id": "tw", "type": "table", "cols": [30, 70], "rows": [
            {"id": "r0", "head": True, "cells": [tc("h1", [{"t": "머리 1"}]), tc("h2", [{"t": "머리 2"}])]},
            {"id": "r1", "h": 12, "cells": [tc("m11", [{"t": "굵빨", "b": True, "c": "#C00000"}], fill="#FFEEAA"),
                                            {"id": "m12", "border": {"bottom": "thick"}, "blocks": [{"id": "qm12", "type": "p", "align": "right", "runs": [{"t": "오른쪽"}]}]}]},
            {"id": "r2", "cells": [{"id": "m21", "colspan": 2, "blocks": [{"id": "qm21", "type": "p", "runs": [{"t": "합친 칸"}]}, {"id": "qm21b", "type": "p", "runs": [{"t": "둘째 줄"}]}]}]}]}
        page_open(env, "zlivew6", [{"id": "w01", "type": "p", "runs": [{"t": "표 앞"}]}, tw, {"id": "w02", "type": "p", "runs": [{"t": "표 뒤"}]}])
        for how, pre in (("칸 범위", PAGE_PRE + "await esc(); await caretIn('w01', 0); S.csel = { tid: 'tw', ids: ['h1', 'h2', 'm11', 'm12', 'm21'], a: 'h1' };"),
                         ("본문 범위", PAGE_PRE + "await esc(); E.ed.focus(); E.ed.select({ id: 'w01', off: 0 }, { id: 'w02', off: 3 }); await w(300);")):
            c = env.copy("null", pre)
            env.cdp.ev("if (window.NexaPageEditor) NexaPageEditor.S.csel = null; return 1;")
            check(f"{how} 복사를 화면이 처리했다(HTML 에 표 · bgcolor · mso-fareast)", c["pd"] and "<table" in c["h"] and "bgcolor=" in c["h"] and "mso-fareast" in c["h"], {"pd": c["pd"], "h": c["h"][:300]})
            d6 = own.Documents.Add()
            clip_guard("Office 붙이기 전")
            d6.Content.Paste()
            if not d6.Tables.Count:
                check(f"{how} → Word 표 하나", False, wtext(d6.Content.Text)[:200])
                continue
            cells = word_table_props(d6.Tables(1))
            info(f"{how} → Word", f"표 {d6.Tables.Count} · 칸 {[(x['t'], x['bg'], x['bold'], x['color'], x['align'], x['sa'], round(x['w'], 1), x['tls'], x['bc'], x['blw']) for x in cells]}")
            for name, ok, dump in pgtable_word_checks(cells):
                check(f"{how} → Word · {name}", ok, dump)

        # ---- W7 Word → 슬라이드: 글 · 표 · 글 = 요소가 차례로(F2) · 글 상자 = 도형 길(F3 VML 판정) (0.25.216)
        group("Word → 슬라이드")
        d7 = own.Documents.Add()
        d7.Content.Text = "표 앞 글\r표 자리\r표 뒤 글\r"
        t7 = d7.Tables.Add(d7.Paragraphs(2).Range, 2, 2)
        t7.Borders.Enable = True
        for (r_, c_), t_ in {(1, 1): "ㄱ", (1, 2): "ㄴ", (2, 1): "ㄷ", (2, 2): "ㄹ"}.items():
            t7.Cell(r_, c_).Range.Text = t_
        office_copy(lambda: d7.Content.Copy())
        slide_open(env, "zlivew7a", [])
        r = env.paste("document.body", SLIDE_PRE + "await esc();")
        d = slide_dump(env)
        seq = [(e.get("type"), sq(str(e.get("text") or ""))[:12]) for e in sorted(d["els"], key=lambda e: (e.get("y") or 0))]
        info("글 · 표 · 글 → 슬라이드", f"클립 {r['n']:02d} · 호출 {[(c['k'], (c['res'] or {}).get('ok')) for c in r['calls']]} · 요소(위→아래) {seq} · 알림 '{d['toast'][:100]}'")
        kinds = [k for k, _t in seq]
        check("Word 글 · 표 · 글 → 슬라이드 요소 3개가 위에서 아래로 글 · 표 · 글(F2 · 글이 버려지지 않음)", len(seq) == 3 and kinds[1] in ("table-obj", "table") and "표앞글" in seq[0][1] and "표뒤글" in seq[2][1], seq)
        check("붙여넣기에서 PowerPoint 도형 길(/api/clip-paste)을 묻지 않음(Word 표 든 글 - F3)", not any(c["k"] == "clip-paste" for c in r["calls"]), r["calls"])
        d8 = own.Documents.Add()
        d8.Content.Text = "글 상자 옆 글\r"
        tbx = d8.Shapes.AddTextbox(1, 100, 100, 200, 60)
        tbx.TextFrame.TextRange.Text = "워드 글 상자"
        # 숨은 Word 는 Shape.Select 가 먹지 않는 때가 있다(실물 12-15: 형식이 DataObject · Ole Private Data 뿐) - 방법을 차례로 · HTML 이 올라온 첫 방법을 쓴다
        def w7_select():
            d8.Activate()
            d8.Shapes(1).Select()
            own.Selection.Copy()

        def w7_range():
            d8.Activate()
            d8.Shapes.Range([1]).Select()
            own.Selection.Copy()

        def w7_anchor():  # 글 상자가 매인 문단째(사용자가 문단을 고른 꼴 - 글 + 글 상자)
            tbx.Anchor.Paragraphs(1).Range.Copy()

        how = ""
        for nm, fn in (("Shapes(1).Select", w7_select), ("Shapes.Range.Select", w7_range), ("매인 문단 Range.Copy", w7_anchor)):
            try:
                if office_copy(fn) and "워드글상자" in sq(clip_read()["h"] or ""):
                    how = nm
                    break
            except Exception as ex:  # noqa: BLE001 - 방법마다 COM 이 거절할 수 있다
                info(f"Word 글 상자 복사 방법 {nm}", f"COM 오류 {str(ex)[:120]}")
        c8 = clip_read()
        h8 = c8["h"] or ""
        info("Word 글 상자 복사 = 방법 · 형식 · HTML 의 VML", f"방법 {how or '(모두 안 됨)'} · 형식 {c8['fmts']} · v:textbox {'<v:textbox' in h8} · v:shape {'<v:shape' in h8} · HTML {len(h8)}자 · 앞 {h8[h8.find('<v:'):h8.find('<v:') + 200] if '<v:' in h8 else '(VML 없음)'}")
        if not how:
            skip("Word 글 상자 → 슬라이드에 '워드 글 상자' 글이 들어감", f"Word 복사가 클립보드에 올라오지 않음(HTML 에 글 상자 글 없음 · 형식 {c8['fmts']}) - 시험 환경 · 제품 판정 아님")
        else:
            slide_open(env, "zlivew7b", [])
            r = env.paste("document.body", SLIDE_PRE + "await esc();")
            d = slide_dump(env)
            info("Word 글 상자 → 슬라이드", f"방법 {how} · 호출 {[(c['k'], (c['res'] or {}).get('ok'), (c['res'] or {}).get('reason')) for c in r['calls']]} · 요소 {[(e.get('type'), str(e.get('text') or '')[:12]) for e in d['els']]} · 알림 '{d['toast'][:100]}'")
            check(f"Word 글 상자({how}) → 슬라이드에 '워드 글 상자' 글이 들어감(도형 또는 글 상자 · 그림 한 장 아님)", any("워드글상자" in sq(" ".join(el_texts(e))) for e in d["els"]), [(e.get("type"), el_texts(e)) for e in d["els"]])

        # ---- W8 슬라이드 → Word · 시트 → Word (PG-145 T1 · 0.25.217)
        group("슬라이드 · 시트 → Word")
        slide_open(env, "zlivesw", [{"id": "T", "type": "table-obj", "x": 100, "y": 100, "w": 480, "h": 100, "cols": [{"w": 1}, {"w": 1}],
                                     "rows": [{"h": 50, "cells": [{"v": "항목", "fill": "#1F4E79", "color": "#FFFFFF", "bold": True}, {"v": "내용", "fill": "#1F4E79", "color": "#FFFFFF", "bold": True}]}, {"h": 50, "cells": ["가", "나"]}]},
                                    {"id": "X", "type": "text", "x": 100, "y": 260, "w": 400, "h": 50, "text": "슬라이드 글"}])
        c = env.copy("document.body", SLIDE_PRE + "await esc(); await down('T'); await down('X', { shiftKey: true });")
        check("슬라이드 표 객체 + 글 상자 복사를 화면이 처리했다", c["pd"] and "<table" in c["h"], {"pd": c["pd"], "h": c["h"][:200]})
        d8w = own.Documents.Add()
        clip_guard("Office 붙이기 전")
        d8w.Content.Paste()
        wp, wt = word_truth(d8w)
        info("슬라이드 → Word", f"문단 {[x['t'][:12] for x in wp]} · 표 {wt}")
        check("슬라이드 표 → Word 표 하나(칸 글)", len(wt) == 1 and [sq(t) for t in wt[0]] == ["항목", "내용", "가", "나"], wt)
        check("슬라이드 글 상자 글이 Word 에", any("슬라이드글" in sq(x["t"]) for x in wp), [x["t"] for x in wp])
        if d8w.Tables.Count:
            wc1 = d8w.Tables(1).Range.Cells(1)
            check("머리 칸 채움 #1F4E79 · 굵게", bgr_hex(wc1.Shading.BackgroundPatternColor) == "#1F4E79" and bool(wc1.Range.Font.Bold), [bgr_hex(wc1.Shading.BackgroundPatternColor) if wc1.Shading.BackgroundPatternColor >= 0 else wc1.Shading.BackgroundPatternColor, wc1.Range.Font.Bold])
        cells_sw = {"A1": {"v": "품목", "b": True, "fill": "#FFFF00"}, "B1": {"v": "금액", "b": True, "fill": "#FFFF00"}, "A2": "가", "B2": {"v": 1200, "fmt": "#,##0"}, "A3": {"v": "합친 칸"}}
        sheet_open(env, "zlivesw2", cells_sw, merges=["A3:B3"])
        c = sheet_copy(env, 0, 0, 2, 1)
        check("시트 칸 범위 복사를 화면이 처리했다(HTML 에 표)", c["pd"] and "<table" in c["h"], {"pd": c["pd"], "h": c["h"][:200]})
        d9w = own.Documents.Add()
        clip_guard("Office 붙이기 전")
        d9w.Content.Paste()
        wp, wt = word_truth(d9w)
        info("시트 → Word", f"표 {wt} · 문단 {[x['t'][:12] for x in wp]}")
        check("시트 → Word 표 하나 · 칸 글(1200 은 표시 형식 '1,200')", len(wt) == 1 and [sq(t) for t in wt[0]][:4] == ["품목", "금액", "가", "1,200"] and "합친칸" in [sq(t) for t in wt[0]], wt)
        if d9w.Tables.Count:
            wc1 = d9w.Tables(1).Range.Cells(1)
            check("시트 머리 칸 채움 #FFFF00 · 굵게 · 합친 칸 = 칸 5개(병합)", bgr_hex(wc1.Shading.BackgroundPatternColor) == "#FFFF00" and bool(wc1.Range.Font.Bold) and d9w.Tables(1).Range.Cells.Count == 5,
                  [bgr_hex(wc1.Shading.BackgroundPatternColor) if wc1.Shading.BackgroundPatternColor >= 0 else wc1.Shading.BackgroundPatternColor, wc1.Range.Font.Bold, d9w.Tables(1).Range.Cells.Count])

        # ---- W9 Word → 시트 (PG-145 T1)
        group("Word → 시트")
        d10 = own.Documents.Add()
        d10.Content.Text = "표 자리\r"
        t10 = d10.Tables.Add(d10.Paragraphs(1).Range, 3, 2)
        t10.Borders.Enable = True
        for (r_, c_), t_ in {(1, 1): "머리 가", (1, 2): "머리 나", (2, 1): "값 1", (2, 2): "값 2", (3, 1): "합친 줄"}.items():
            t10.Cell(r_, c_).Range.Text = t_
        t10.Rows(1).Range.Font.Bold = True
        t10.Rows(1).Shading.BackgroundPatternColor = 0xAAEEFF  # #FFEEAA
        t10.Cell(3, 1).Merge(t10.Cell(3, 2))
        check("숨은 Word 의 표 복사가 클립보드에 올라왔다", office_copy(lambda: t10.Range.Copy()))
        sheet_open(env, "zlivews")
        r = sheet_paste(env, 0, 0)
        sd = sheet_dump(env)
        info("Word 표 → 시트", f"칸 {[(k, cell_of(sd, k).get('v')) for k in sorted(sd['cells'])][:8]} · 병합 {sd['merges']} · 알림 '{sd['toast'][:80]}'")
        check("Word 표 → 시트 칸 글(A1 '머리 가' · B2 '값 2' · A3 '합친 줄')", sq(cell_of(sd, "A1").get("v")) == "머리가" and sq(cell_of(sd, "B2").get("v")) == "값2" and sq(cell_of(sd, "A3").get("v")) == "합친줄", {k: cell_of(sd, k) for k in ("A1", "B2", "A3")})
        check("머리 칸 굵게 · 채움 #FFEEAA · 병합 A3:B3", bool(cell_of(sd, "A1").get("b")) and str(cell_of(sd, "A1").get("fill", "")).upper() == "#FFEEAA" and "A3:B3" in sd["merges"], [cell_of(sd, "A1"), sd["merges"]])

        # ---- W10 Word 글 + 그림 → 슬라이드 (F12 판정 - plainPaste 가 그림 파일을 먼저 쓰는가)
        #      0.25.222(F18 실물 4aca146) 뒤로는 글 상자 + 그림 요소가 된다 - 글 요소 판정만 두고 요소 · 알림은 info(알림 글 '글로 붙였습니다' 는 판정하지 않는다)
        group("Word 글 + 그림 → 슬라이드")
        d11 = own.Documents.Add()
        d11.Content.Text = "그림 앞 글\r그림 자리\r그림 뒤 글\r"
        d11.InlineShapes.AddPicture(str(png), False, True, d11.Paragraphs(2).Range)
        check("숨은 Word 의 글 + 그림 복사가 클립보드에 올라왔다", office_copy(lambda: d11.Content.Copy()))
        slide_open(env, "zlivewf", [])
        r = env.paste("document.body", SLIDE_PRE + "await esc();")
        d = slide_dump(env)
        info("Word 글 + 그림 → 슬라이드 (F12 판정)", f"형식 {r['clip']} · 호출 {[(c['k'], (c['res'] or {}).get('ok')) for c in r['calls']]} · 요소 {[(e.get('type'), el_texts(e)[:2]) for e in d['els']]} · 알림 '{d['toast'][:100]}'")
        check("Word 글 + 그림 → 슬라이드에 글이 들어감(그림 한 장만이 아님 - F12 판정)", any("그림앞글" in sq(" ".join(el_texts(e))) for e in d["els"]), [(e.get("type"), el_texts(e)) for e in d["els"]])

        # ---- W11 Word 서식 글 → 슬라이드 글 상자에 서식째(F8 · 0.25.219)
        group("Word 서식 글 → 슬라이드")
        d12 = own.Documents.Add()
        d12.Content.Text = "보통 굵게 기울임 밑줄 빨강\r글머리 하나\r글머리 둘\r"
        d12.Range(3, 5).Font.Bold = True
        d12.Range(6, 9).Font.Italic = True
        d12.Range(10, 12).Font.Underline = 1
        d12.Range(13, 15).Font.Color = 0x0000C0  # #C00000
        d12.Range(d12.Paragraphs(2).Range.Start, d12.Paragraphs(3).Range.End).ListFormat.ApplyBulletDefault()
        check("숨은 Word 의 서식 글 복사가 클립보드에 올라왔다", office_copy(lambda: d12.Content.Copy()))
        slide_open(env, "zlivew11", [])
        r = env.paste("document.body", SLIDE_PRE + "await esc();")
        d = slide_dump(env)
        tx = "\n".join(str(e.get("text") or "") for e in d["els"] if e.get("type") == "text")
        info("Word 서식 글 → 슬라이드", f"호출 {[(c['k'], (c['res'] or {}).get('ok')) for c in r['calls']]} · 요소 {[(e.get('type'), e.get('bold'), e.get('size'), e.get('color')) for e in d['els']]} · 글 {tx!r}"[:900])
        check("글 상자 하나 · 굵게 **굵게** · 밑줄 __밑줄__ · 기울임 *기울임* · 빨강 [[#C00000|빨강]](F8)", len(d["els"]) == 1 and d["els"][0].get("type") == "text" and "**굵게**" in tx and "__밑줄__" in tx
              and "*기울임*" in tx and bool(re.search(r"\[\[#C00000\|빨강\]\]", tx, re.I)), tx)
        check("글머리 두 줄이 목록 표시와 함께(글머리 글자 + 빈칸 + 글)", bool(re.search(r"^\s*\S \s*글머리 하나\s*$", tx, re.M)) and bool(re.search(r"^\s*\S \s*글머리 둘\s*$", tx, re.M)), tx)

        # ---- W12 페이지 그림만 고른 본문 범위 → Word 그림(F4 · 0.25.219)
        group("페이지 그림 범위 → Word")
        src = page_pic(env)
        page_open(env, "zlivew12", [{"id": "g01", "type": "p", "runs": [{"t": "앞"}]}, {"id": "gi", "type": "image", "src": src, "w": 40}, {"id": "g02", "type": "p", "runs": [{"t": "뒤"}]}])
        c = env.copy("null", PAGE_PIC_SEL)
        check("페이지 그림만 범위 복사 = 화면이 처리 · HTML 에 <img> · 그림(PNG)도 클립보드에", c["pd"] and "<img" in c["h"] and c["png"] > 0 and "PNG" in c["fmts"], {"pd": c["pd"], "png": c["png"], "fmts": c["fmts"], "h": c["h"][:200]})
        d13 = own.Documents.Add()
        clip_guard("Office 붙이기 전")
        d13.Content.Paste()
        info("페이지 그림 → Word", f"그림 {d13.InlineShapes.Count} · 떠 있는 {d13.Shapes.Count} · 글 {wtext(d13.Content.Text)[:60]!r}")
        check("페이지 그림 → Word 그림 하나(글 없음 - 본문 안 그림 자리 '/' · 빈칸 · 문단 끝은 뺌)", d13.InlineShapes.Count + d13.Shapes.Count == 1 and not re.sub(r"[\s/\x01]", "", wtext(d13.Content.Text)), [d13.InlineShapes.Count, d13.Shapes.Count, wtext(d13.Content.Text)[:60]])

        # ---- W13 F18(0.25.221) Word 글 + 그림 → 슬라이드 = 글 상자 + 그림 요소 · 시트 = 칸 글 + 떠 있는 그림(서버 /api/clip-file 이 file:// 그림을 작업 공간에)
        group("Word 글 + 그림 → 슬라이드 · 시트 (F18)")
        d14 = own.Documents.Add()
        d14.Content.Text = "그림 앞 글 F18\r그림 자리\r"
        d14.InlineShapes.AddPicture(str(png), False, True, d14.Paragraphs(2).Range)
        if not office_copy(lambda: d14.Content.Copy()):
            check("숨은 Word 의 글 + 그림 복사가 클립보드에 올라왔다", False, clip_formats())
        else:
            slide_open(env, "zlivew13a", [])
            r = env.paste("document.body", SLIDE_PRE + "await esc();")
            d = slide_dump(env)
            cf = [c for c in r["calls"] if c["k"] == "clip-file"]
            res = (cf[0]["res"] if cf else None) or {}
            info("Word 글 + 그림 → 슬라이드 (F18)", f"형식 {r['clip']['fmts']} · 호출 {[(c['k'], (c['res'] or {}).get('ok')) for c in r['calls']]} · 요소 {[(e.get('type'), el_texts(e)[:1], e.get('src')) for e in d['els']]} · 알림 '{d['toast'][:80]}'")
            ups = [c for c in r["calls"] if c["k"] == "image" and (c["res"] or {}).get("ok") and (c["res"] or {}).get("src")]
            check("Word 글 + 그림 → 슬라이드 = 그림을 받음(/api/clip-file ok 또는 /api/image 올리기 - 실물 Chrome 은 data: 그림 · 0.25.222)", (res.get("ok") is True and bool(res.get("srcs"))) or bool(ups), r["calls"])
            check("Word 글 + 그림 → 슬라이드 = 글 상자('그림 앞 글 F18') + 그림 요소(assets/…)", any(e.get("type") == "text" and "그림앞글F18" in sq(" ".join(el_texts(e))) for e in d["els"])
                  and any(e.get("type") == "image" and str(e.get("src", "")).startswith("assets/") for e in d["els"]), [(e.get("type"), el_texts(e), e.get("src")) for e in d["els"]])
            office_copy(lambda: d14.Content.Copy())
            sheet_open(env, "zlivew13b")
            r = sheet_paste(env, 1, 1)
            time.sleep(1.5)  # 그림은 칸 글 뒤에 따로(clipFiles 응답 뒤 insertImageSrcs)
            sd = sheet_dump(env)
            dr = env.cdp.ev(SHEET_PRE + "return { drawings: sh().drawings || [] };")
            info("Word 글 + 그림 → 시트 (F18)", f"호출 {[(c['k'], (c['res'] or {}).get('ok')) for c in r['calls']]} · 칸 {[(k, cell_of(sd, k).get('v')) for k in sorted(sd['cells'])[:4]]} · 개체 {[(x.get('type'), x.get('at'), x.get('src')) for x in dr['drawings']]} · 알림 '{sd['toast'][:100]}'")
            check("Word 글 + 그림 → 시트 = B2 '그림 앞 글 F18' · 떠 있는 그림 하나(at B2 · assets/…)", sq(cell_of(sd, "B2").get("v")) == "그림앞글F18"
                  and [(x.get("type"), x.get("at")) for x in dr["drawings"]] == [("image", "B2")] and str(dr["drawings"][0].get("src", "")).startswith("assets/"), {"B2": cell_of(sd, "B2"), "drawings": dr["drawings"], "toast": sd["toast"]})

        # ---- W14 PG-179(0.25.222) Word 문단 + 2×2 표 + 문단 → 시트 = 첫 열에 위 문단 · 그 아래 표 · 표 아래 문단(전에는 표만 들어가고 문단이 사라졌다)
        group("Word 문단 + 표 → 시트 (PG-179)")
        d15 = own.Documents.Add()
        d15.Content.Text = "머리 문단 W14\r표 자리\r꼬리 문단 W14\r"
        t15 = d15.Tables.Add(d15.Paragraphs(2).Range, 2, 2)
        t15.Borders.Enable = True
        for (r_, c_), t_ in {(1, 1): "항목", (1, 2): "값", (2, 1): "사과", (2, 2): "3"}.items():
            t15.Cell(r_, c_).Range.Text = t_
        t15.Rows(1).Range.Font.Bold = True
        if not office_copy(lambda: d15.Content.Copy()):
            check("숨은 Word 의 문단 + 표 복사가 클립보드에 올라왔다", False, clip_formats())
        else:
            sheet_open(env, "zlivew14")
            r = sheet_paste(env, 1, 1)
            time.sleep(0.8)
            sd = sheet_dump(env)
            colv = lambda col: {k: cell_of(sd, k).get("v") for k in sorted(sd["cells"]) if re.fullmatch(col + r"\d+", k)}  # noqa: E731
            info("Word 문단 + 표 → 시트", f"호출 {[(c['k'], (c['res'] or {}).get('ok')) for c in r['calls']]} · B 열 {colv('B')} · C 열 {colv('C')} · 알림 '{sd['toast'][:80]}'")
            check("Word 문단 + 표 → 시트 B2 = 위 문단 '머리 문단 W14'", sq(cell_of(sd, "B2").get("v")) == "머리문단W14", colv("B"))
            check("그 아래 표 B3:C4(B3 '항목' 굵게 · C3 '값' · B4 '사과' · C4 3)", sq(cell_of(sd, "B3").get("v")) == "항목" and bool(cell_of(sd, "B3").get("b")) and sq(cell_of(sd, "C3").get("v")) == "값"
                  and sq(cell_of(sd, "B4").get("v")) == "사과" and str(cell_of(sd, "C4").get("v")) in ("3", "3.0"), {k: cell_of(sd, k) for k in ("B3", "C3", "B4", "C4")})
            tail = [k for k, v in colv("B").items() if sq(v) == "꼬리문단W14"]
            check("표 아래 문단 '꼬리 문단 W14' = B 열 5행(표 바로 아래 · Word 가 표 뒤에 빈 문단을 넣으면 6행까지)", tail in (["B5"], ["B6"]), colv("B"))
            check("문단은 첫 열(B)에만 - C 열은 표 칸뿐(C3 · C4)", set(colv("C")) <= {"C3", "C4"}, colv("C"))

        # ---- W5 준 파일(열려 있는 문서) 통째로 → 페이지 → Word 왕복
        if not a.docx:
            return
        group("Word(준 파일) → 페이지 → Word")
        if doc is None:
            skip("준 Word 파일", "Word 에 열려 있지 않다")
            return
        saved0 = doc.Saved
        sig0 = doc_sig("word", doc)
        info("준 Word 파일", f"시작 저장 상태(Saved) = {saved0}")
        wp, wt = word_truth(doc, trace="준 Word 파일")
        office_copy(lambda: doc.Content.Copy())
        saved_note("준 Word 파일", doc, "Content.Copy")
        page_open(env, "zlivew5", [{"id": "wE", "type": "p", "runs": []}])
        r = env.paste("document.activeElement", PAGE_PRE + "await esc(); await caretIn('wE', 0);")
        dump = page_dump(env)
        info("붙여넣기", f"클립 {r['n']:02d} · HTML {r['clip']['h']}자 · 그림 {r['clip']['png']}바이트 · 서버 호출 {[(c['k'], (c['res'] or {}).get('ok'), (c['res'] or {}).get('reason')) for c in r['calls']]} · 알림 '{dump['toast'][:80]}'")
        compare_doc("준 문서 Word → 페이지", wp, wt, dump["blocks"])
        ps = [b for b in dump["blocks"] if b.get("type") == "p"]
        if ps:
            c = env.copy("null", PAGE_PRE + "await esc(); E.ed.focus(); E.ed.select({ id: %s, off: 0 }, { id: %s, off: %d }); await w(400);" % (json.dumps(ps[0]["id"]), json.dumps(ps[-1]["id"]), len(runs_text(ps[-1]))))
            d3 = own.Documents.Add()
            clip_guard("Office 붙이기 전")
            d3.Content.Paste()
            bp, bt = word_truth(d3)
            a1, b1 = [sq(x["t"]) for x in wp], [sq(x["t"]) for x in bp]
            first, last = sq(runs_text(ps[0])), sq(runs_text(ps[-1]))
            lo, hi = (a1.index(first) if first in a1 else 0), (len(a1) - a1[::-1].index(last) if last in a1 else len(a1))
            check(f"준 문서 왕복(Word → 페이지 → Word) · 본문 문단 글 같음({hi - lo}문단)", a1[lo:hi] == b1, f"Word {hi - lo} → 다시 Word {len(b1)}")
            check(f"준 문서 왕복 · 표 {len(wt)}개 칸 글 같음", [[sq(c) for c in t] for t in wt] == [[sq(c) for c in t] for t in bt], f"표 {len(wt)} → {len(bt)}")
            n_list = sum(1 for x in wp[lo:hi] if x["list"])
            check(f"준 문서 왕복 · 목록 문단 수 같음({n_list})", n_list == sum(1 for x in bp if x["list"]), f"{n_list} → {sum(1 for x in bp if x['list'])}")
        keep_saved("준 Word 파일", doc, saved0, sig0, doc_sig("word", doc))
    finally:
        try:
            for x in list(own.Documents):
                x.Close(0)
            own.Quit(0)
        except Exception as e:  # noqa: BLE001
            print("숨은 Word 정리 실패:", e)


CASES = {"excel": case_excel, "ppt": case_ppt, "word": case_word}


def work_in_engine(work):
    """작업 폴더가 엔진 저장소(studio 의 부모) 안인가 - 서버는 엔진 안 작업 공간을 거절한다(시작 페이지로 뜸) → 격리 서버가 '뜨지 않았다(rc 1)'만 남던 것을 시작 전에 알린다."""
    try:
        Path(work).resolve().relative_to(STUDIO.parent.resolve())
        return True
    except ValueError:
        return False


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--xlsx")
    ap.add_argument("--docx")
    ap.add_argument("--pptx")
    ap.add_argument("--only", default=",".join(CASES))
    ap.add_argument("--work", help="격리 작업 폴더(서버 작업 공간 · Chrome 프로필 · summary.md). 없으면 임시 폴더(끝나면 지움)")
    ap.add_argument("--port", type=int, default=5697)
    ap.add_argument("--cdp-port", type=int, default=9347)
    ap.add_argument("--rows", type=int, default=30, help="준 엑셀 파일에서 시트마다 볼 행 수")
    ap.add_argument("--slides", type=int, default=4, help="준 PowerPoint 파일에서 볼 슬라이드 수(도형 종류가 새로 나오는 장부터)")
    a = ap.parse_args()
    if a.work and work_in_engine(a.work):
        print(f"작업 폴더가 엔진 저장소 안이다: {a.work} - 서버가 엔진 안 작업 공간을 거절한다(--work 를 엔진 밖으로 · 안 주면 임시 폴더)")
        return 2
    work = Path(a.work) if a.work else tmpfiles.process_dir("live")
    work.mkdir(parents=True, exist_ok=True)
    STATE["summary"] = work / "summary.md"
    rdp = rdpclip_running()
    warn = ("> ⚠️ rdpclip.exe(원격 데스크톱 클립보드 공유)가 떠 있다 - 원격 쪽 클립보드가 밀려 들어와 경합(RACE)이 날 수 있다. 결과가 흩어지면 원격 접속을 끊고 다시 돌린다.\n\n" if rdp
            else "> rdpclip.exe 가 떠 있는지 보지 못했다(tasklist 실패)\n\n" if rdp is None else "")
    if warn:
        print(warn.strip(), flush=True)
    STATE["summary"].write_text(f"# office_live {time.strftime('%Y-%m-%d %H:%M:%S')} · pid {os.getpid()} · 포트 {a.port}\n\n" + warn + clip_start_note() + "\n", encoding="utf-8", newline="")
    pythoncom.CoInitialize()
    env = None
    try:
        env = Env(work, a.port, a.cdp_port)
        for name in [x.strip() for x in a.only.split(",") if x.strip()]:
            t0 = time.time()
            try:
                CASES[name](env, a)
            except Exception as e:  # noqa: BLE001 - 한 묶음이 죽어도 다음 묶음으로(끝까지 간다)
                import traceback
                check(f"{name} 묶음이 끝까지 돌았다", False, "".join(traceback.format_exception(e))[-900:])
            errs = env.cdp.errors()
            if errs:
                info(f"{name} 콘솔 오류 {len(errs)}건", " | ".join(errs[:4]))
            print(f"-- {name} {time.time() - t0:.0f}초", flush=True)
    finally:
        try:
            if env:
                env.close()
        finally:
            end = clip_end()  # 실패 · 예외로 끝나도 클립보드는 비운다(PG-139)
            print(end.strip(), flush=True)
            with open(STATE["summary"], "a", encoding="utf-8", newline="") as f:
                f.write(end)
    by = {}
    for g, v, _n, _e in RESULTS:
        by.setdefault(g, {"OK": 0, "FAIL": 0, "SKIP": 0, "INFO": 0, "RACE": 0})[v] += 1
    lines = ["", "| 묶음 | OK | FAIL | RACE | SKIP |", "|---|---|---|---|---|"] + [f"| {g} | {c['OK']} | {c['FAIL']} | {c['RACE']} | {c['SKIP']} |" for g, c in by.items()]
    fails = [(g, n) for g, v, n, _e in RESULTS if v == "FAIL"]
    races = [(g, n) for g, v, n, _e in RESULTS if v == "RACE"]
    lines += ["", f"실패 {len(fails)}건(위 FAIL 줄 · 같은 내용이 {STATE['summary']} 에)"]
    if races or STATE["races"]:
        lines += [f"경합(RACE) {len(races)}건 · 경합 감지 {STATE['races']}번 - 클립보드를 남이 덮어 판정 못 한 것(제품 결함으로 세지 않음 · 경합 없을 때 다시){' · rdpclip 떠 있음' if rdp else ''}"]
    print("\n".join(lines))
    with open(STATE["summary"], "a", encoding="utf-8", newline="") as f:
        f.write("\n".join(lines) + "\n")
    sys.exit(1 if fails else 3 if races else 0)  # 3 = 실패는 없지만 경합으로 판정 못 한 단계가 있다(PG-184)


if __name__ == "__main__":
    sys.exit(main())
