# -*- coding: utf-8 -*-
"""웹 세션에 열 수 있는 작업 공간별 등록 - 추가 읽기 폴더(sources) · 작업 공간 도구(tools). 관리자가 터미널에서 등록한다(engine-request #33).

    python3 studio/session_grants.py list   [-W <작업 공간>]
    python3 studio/session_grants.py source add <폴더> | rm <폴더>   [-W …]
    python3 studio/session_grants.py tool add <이름> --cwd <폴더> [--args] [--pin <파일> …] -- <명령> [인자 …]   [-W …]
    python3 studio/session_grants.py tool repin <이름> | rm <이름>   [-W …]
    (작업 공간 안에서는 python3 nexa.py session_grants … - 웹 세션 안에서는 거절된다)

등록은 **작업 공간 밖**(사용자 폴더 hub/.studio/wsgrants/<작업 공간 키>.json)에 둔다 - 작업 공간 파일(nexa-slide.json)은 세션의 손이 닿는 곳이라
"등록은 관리자만"이 지켜지지 않는다(docs/dev/session-hardening.md). 등록만으로는 열리지 않는다:
전역 스위치(sessionAllowSources · sessionAllowTools)를 관리자가 켜고, 세션을 시작할 때 관리자가 체크해야 그 세션에 열린다.

- sources: 세션이 **읽기만** 할 수 있는 폴더(절대 경로). 쓰기는 권한 규칙으로 막는다.
- tools: 이름 → 명령(셸을 거치지 않는다) · 실행 폴더 · 인자를 받는지 · 고정 파일(pin - 등록 때의 sha256).
  도구 스크립트는 흔히 작업 공간 저장소 안에 있어 세션이 고칠 수 있다 → 등록 때 고정한 파일이 달라지면 실행을 거절한다(관리자가 내용을 보고 repin).
  명령의 인자 중 있는 파일은 저절로 고정한다. 그 스크립트가 불러 쓰는 다른 파일은 --pin 으로 더한다.
"""
import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from paths import ENGINE, user_dir  # noqa: E402

DIR = user_dir() / "hub" / ".studio" / "wsgrants"


def _file(ws):
    from hub import ws_id
    return DIR / f"{ws_id(Path(ws).resolve())}.json"


def load(ws):
    """{"sources": [절대 경로], "tools": {이름: {cmd, cwd, args, pins}}} - 없으면 빈 것."""
    try:
        d = json.loads(_file(ws).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        d = {}
    d = d if isinstance(d, dict) else {}
    return {"sources": [str(x) for x in d.get("sources") or []], "tools": {k: v for k, v in (d.get("tools") or {}).items() if isinstance(v, dict)}}


def save(ws, d):
    DIR.mkdir(parents=True, exist_ok=True)
    f = _file(ws)
    tmp = f.with_suffix(".tmp")
    tmp.write_text(json.dumps({"workspace": str(Path(ws).resolve()), **d}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    os.replace(tmp, f)


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 16), b""):
            h.update(b)
    return h.hexdigest()


def changed_pins(tool):
    """등록 때와 달라진(또는 없어진) 고정 파일 목록."""
    out = []
    for p, want in (tool.get("pins") or {}).items():
        try:
            if sha(p) != want:
                out.append(p)
        except OSError:
            out.append(p)
    return out


def check_source(p):
    p = Path(p).expanduser().resolve()
    if not p.is_dir():
        raise ValueError(f"폴더가 아니다: {p}")
    eng = ENGINE.resolve()
    if p == eng or eng in p.parents or p in eng.parents:
        raise ValueError(f"엔진 폴더(또는 그 위·아래)는 열 수 없다: {p}")
    if len(p.parts) < 2:
        raise ValueError(f"드라이브·루트 전체는 열 수 없다: {p}")
    return p


def _pins(cmd, cwd, extra):
    pins = {}
    for a in list(cmd[1:]) + list(extra or []):
        q = Path(a) if Path(a).is_absolute() else Path(cwd) / a
        if q.is_file():
            pins[str(q.resolve())] = sha(q)
        elif a in (extra or []):
            raise ValueError(f"고정할 파일이 없다: {q}")
    return pins


def main(argv=None):
    for st in (sys.stdout, sys.stderr):
        try:
            st.reconfigure(encoding="utf-8", errors="replace")
        except Exception:  # noqa: BLE001
            pass
    argv = list(sys.argv[1:] if argv is None else argv)
    rest = []
    if "--" in argv:
        i = argv.index("--")
        argv, rest = argv[:i], argv[i + 1:]
    for flag in ("-W", "--workspace"):  # 하위 명령 뒤에 적어도 되게(안내문이 그렇게 적는다) - 앞으로 옮긴다
        if flag in argv[1:] and argv.index(flag) + 1 < len(argv):
            i = argv.index(flag)
            argv = [flag, argv[i + 1]] + argv[:i] + argv[i + 2:]
    ap = argparse.ArgumentParser(description="웹 세션에 열 수 있는 추가 읽기 폴더·도구 등록(관리자)")
    ap.add_argument("-W", "--workspace", default=os.environ.get("NEXA_SLIDE_WORKSPACE") or ".")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list")
    s = sub.add_parser("source")
    s.add_argument("op", choices=("add", "rm"))
    s.add_argument("path")
    t = sub.add_parser("tool")
    t.add_argument("op", choices=("add", "rm", "repin"))
    t.add_argument("name")
    t.add_argument("--cwd")
    t.add_argument("--args", action="store_true", help="세션이 인자를 덧붙일 수 있다(기본: 등록한 명령 그대로만)")
    t.add_argument("--pin", action="append", default=[], help="고정할 파일(명령이 불러 쓰는 모듈 등) - 달라지면 실행 거절")
    a = ap.parse_args(argv)
    ws = Path(a.workspace).resolve()
    if not (ws / "nexa-slide.json").is_file():
        sys.exit(f"작업 공간이 아니다(nexa-slide.json 없음): {ws}")
    d = load(ws)
    try:
        if a.cmd == "source":
            p = str(check_source(a.path)) if a.op == "add" else str(Path(a.path).expanduser().resolve())
            d["sources"] = [x for x in d["sources"] if x != p] + ([p] if a.op == "add" else [])
            save(ws, d)
        elif a.cmd == "tool":
            if not a.name.replace("_", "").replace("-", "").isalnum():
                raise ValueError("도구 이름은 영문·숫자·_·- 만")
            if a.op == "rm":
                d["tools"].pop(a.name, None)
            elif a.op == "repin":
                tl = d["tools"].get(a.name)
                if not tl:
                    raise ValueError(f"없는 도구: {a.name}")
                tl["pins"] = {p: sha(p) for p in tl.get("pins") or {}}
            else:
                if not rest:
                    raise ValueError("명령을 준다: … tool add <이름> --cwd <폴더> -- <명령> [인자 …]")
                cwd = Path(a.cwd or ws).expanduser().resolve()
                if not cwd.is_dir():
                    raise ValueError(f"실행 폴더가 없다: {cwd}")
                d["tools"][a.name] = {"cmd": rest, "cwd": str(cwd), "args": bool(a.args), "pins": _pins(rest, cwd, a.pin)}
            save(ws, d)
    except (ValueError, OSError) as e:
        sys.exit(str(e))
    print(f"작업 공간: {ws}\n등록 파일: {_file(ws)}")
    print("추가 읽기 폴더:" + ("" if d["sources"] else " (없음)"))
    for p in d["sources"]:
        print(f"  {p}" + ("" if Path(p).is_dir() else "  (지금 없음)"))
    print("도구:" + ("" if d["tools"] else " (없음)"))
    for n, tl in d["tools"].items():
        bad = changed_pins(tl)
        print(f"  {n}: {' '.join(tl.get('cmd') or [])}  (폴더 {tl.get('cwd')} · 인자 {'받음' if tl.get('args') else '안 받음'} · 고정 {len(tl.get('pins') or {})}개" + (f" · ⚠ 달라짐 {len(bad)}개 - 내용을 확인하고 repin" if bad else "") + ")")
    return 0


if __name__ == "__main__":
    import sessguard
    sessguard.refuse("session_grants")
    sys.exit(main())
