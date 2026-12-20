# -*- coding: utf-8 -*-
"""스튜디오 공용 — 토큰·색 해석·인라인 강조 파서·코드 하이라이트·글자 폭 추정.

render.js 에 같은 규칙이 JS로 있다. 한쪽을 고치면 다른 쪽도 같이 고친다.
  - 인라인 강조: **굵게**, ==강조(CI 적색·굵게)==, [[토큰|색 글자]]
  - 치환: {page} = 슬라이드 순번(1부터)
  - 코드 하이라이트: 주석(-- … / /* … */ / # …), 문자열('…'), 키워드(대문자·소문자 무관)
"""
import json
import os
import math
import re
import sys
from pathlib import Path

for _s in (sys.stdout, sys.stderr):  # Windows 콘솔(cp949)에서도 한글·기호 출력
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

STUDIO = Path(__file__).resolve().parent  # 엔진 폴더 (이 파일이 있는 곳)
CONFIG_NAME = "nexa-slide.json"


def _workspace():
    """작업 공간(덱·내용·산출물이 있는 폴더)을 정한다.

    우선순위: 명령행 --workspace <경로> > 환경변수 NEXA_SLIDE_WORKSPACE > 현재 폴더부터 위로 올라가며
    nexa-slide.json 이 있는 첫 폴더(저장소형이면 루트 표식 .nexa-slide.json 이 가리키는 폴더, 없으면 slides/). 못 찾으면 None — 현재 폴더(엔진 폴더일 수 있다)를 작업 공간으로 쓰지 않는다.
    --workspace 는 여기서 꺼내 지우므로 각 도구의 인자 해석과 겹치지 않는다.
    """
    argv = sys.argv
    for k, a in enumerate(argv[1:], 1):
        if a in ("--workspace", "-W") and k + 1 < len(argv):
            os.environ["NEXA_SLIDE_WORKSPACE"] = argv[k + 1]
            del argv[k:k + 2]
            break
        if a.startswith("--workspace="):
            os.environ["NEXA_SLIDE_WORKSPACE"] = a.split("=", 1)[1]
            del argv[k]
            break
    env = os.environ.get("NEXA_SLIDE_WORKSPACE")
    if env:
        return Path(env).resolve()
    from paths import repo_workspace
    cwd = Path.cwd().resolve()
    for d in (cwd, *cwd.parents):
        if (d / CONFIG_NAME).is_file():
            return d
        ws = repo_workspace(d)  # 저장소형 — 저장소 루트(또는 그 아래 폴더)에서 실행: 루트 표식 .nexa-slide.json 또는 slides/
        if ws:
            return ws
    return None


# 작업 공간 없이 도는 도구 — 서버는 이때 허브(시작 페이지)로 뜬다. 나머지 도구는 작업 공간이 있어야 한다.
HUB_TOOLS = {"server.py", "service.py", "status.py"}
_TOOL = Path(sys.argv[0]).name if sys.argv and sys.argv[0] else ""
WORKSPACE = _workspace()
REFUSED = None  # 엔진 폴더 안이라 서버가 열지 않은 작업 공간
if WORKSPACE is not None and _TOOL in HUB_TOOLS:
    from paths import inside_engine
    if inside_engine(WORKSPACE):  # 엔진은 슬라이드 내용을 자기 폴더에 두지 않는다(예제는 데모로 복사해 연다)
        REFUSED, WORKSPACE = WORKSPACE, None
if WORKSPACE is None and _TOOL not in HUB_TOOLS and __name__ != "__main__":
    sys.exit("nexa-slide 작업 공간을 찾지 못했다 — --workspace <폴더> 를 주거나 작업 공간(nexa-slide.json 이 있는 폴더) 안에서 실행한다. "
             "새로 만들려면 서버(python3 studio/server.py)를 띄워 시작 페이지에서 만든다")
HUB = WORKSPACE is None  # 허브 모드: 시작 페이지만(덱 API 는 빈 결과)
if HUB:
    os.environ.pop("NEXA_SLIDE_WORKSPACE", None)
else:
    os.environ["NEXA_SLIDE_WORKSPACE"] = str(WORKSPACE)  # 하위 프로세스(export·set_fonts 등)도 같은 작업 공간
LOCAL_NAME = "nexa-slide.local.json"  # PC 별 설정(엔진 위치·포트 등, git 제외) - nexa-slide.json 위에 덮어쓴다


def _merge(base, over):
    out = dict(base)
    for k, v in over.items():
        out[k] = _merge(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else v
    return out


def read_config(shared=False):
    """작업 공간 설정을 지금 다시 읽는다 = nexa-slide.json + nexa-slide.local.json(PC 별, 덮어씀).
    shared=True 면 공유 파일만 - 설정을 고쳐 쓸 때(PC 별 값이 공유 파일에 섞이지 않게)."""
    if HUB:
        return {}
    f = WORKSPACE / CONFIG_NAME
    cfg = json.loads(f.read_text(encoding="utf-8")) if f.is_file() else {}
    loc = WORKSPACE / LOCAL_NAME
    if not shared and loc.is_file():
        try:
            over = json.loads(loc.read_text(encoding="utf-8"))
        except ValueError as e:
            sys.exit(f"{loc} 를 읽지 못했다(JSON 오류): {e}")
        if isinstance(over, dict):
            cfg = _merge(cfg, over)
    return cfg


CONFIG = read_config()


def _ws_path(key, default):
    return (WORKSPACE / CONFIG.get(key, default)).resolve()


if HUB:  # 허브 상태(서버 정보·로그)는 사용자 설정 폴더에 — 엔진·현재 폴더에 아무것도 쓰지 않는다
    from paths import hub_port, user_dir
    OUT = user_dir() / "hub"
    REPO = ASSET_ROOT = CONTENT = DECKS = OUT / "_no-workspace"  # 만들지 않는 자리(덱·그림 없음)
    DEFAULT_PORT = hub_port()
else:
    # 덱 JSON 의 그림 경로(src·img)는 assetRoot 기준 상대 경로다. 서버는 이 폴더를 / 로 내준다.
    REPO = ASSET_ROOT = _ws_path("assetRoot", ".")
    CONTENT = _ws_path("content", "content")
    DECKS = _ws_path("decks", "decks")
    OUT = _ws_path("out", "out")
    DEFAULT_PORT = int(CONFIG.get("port", 5600))  # 작업 공간마다 다른 포트를 주면 여러 서버를 함께 띄울 수 있다
STATE = OUT / ".studio"  # 세션 연결 상태·즉시 전송 신호·실행 중 서버 정보 (git 제외 영역)
SERVER_INFO = STATE / "server.json"  # 실행 중인 서버 {port, url, pid, workspace, started}


def _serves_here(port):
    """그 포트의 nexa-slide 서버가 이 작업 공간을 내주고 있는지 (/api/config 의 path 로 확인)."""
    import socket
    import urllib.request
    try:  # 닫힌 포트는 Windows 에서 연결 거부까지 1.5초 이상 걸린다 → 짧게 먼저 두드린다
        socket.create_connection(("127.0.0.1", int(port)), timeout=0.3).close()
    except OSError:
        return False
    try:  # 허브는 로그인 없이 닿는 /api/auth/state 로(모든 API 가 인증 뒤에 있다), 작업 공간 서버는 /api/config(로컬 직접 접속은 인증 없음)
        with urllib.request.urlopen(f"http://127.0.0.1:{int(port)}/api/{'auth/state' if HUB else 'config'}", timeout=1.5) as r:
            cfg = json.loads(r.read().decode("utf-8"))
        if HUB:
            return cfg.get("mode") == "hub"
        return bool(cfg.get("path")) and Path(cfg["path"]).resolve() == WORKSPACE
    except Exception:  # noqa: BLE001 — 응답 없음·다른 서비스
        return False


def running_server():
    """이 작업 공간에서 실제로 살아 있는 서버 {port, url, pid, started, …} 또는 None.
    server.json 의 포트를 먼저, 그다음 설정 포트를 물어본다(비정상 종료로 server.json 이 낡았을 수 있다)."""
    try:
        info = json.loads(SERVER_INFO.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        info = {}
    if info.get("port") and _serves_here(info["port"]):
        return info
    if _serves_here(DEFAULT_PORT):
        return {"port": DEFAULT_PORT, "url": f"http://127.0.0.1:{DEFAULT_PORT}/", "pid": "?", "started": "?"}
    return None


def server_port(default=None):
    """이 작업 공간에서 실행 중인 서버 포트, 없으면 설정 포트."""
    run = running_server()
    return int(run["port"]) if run else (default or DEFAULT_PORT)
# ---------- 템플릿 — 디자인(색·글꼴·크기·검사 기준·디자인 기준 문서)은 엔진의 templates/<이름>/ 에 있고,
#            작업 공간은 nexa-slide.json 의 "template"(·"fontPreset")으로 고르기만 한다.
#            예외(0.22.26, 회사 템플릿): 작업 공간 templates/<이름>/template.json — 엔진 템플릿을 extends 하고
#            tokenOverrides·label·description·parts 만 바꾼다(마법사가 만든다 - docs/templates.md). tokens·design·sizes·check 는
#            쓸 수 없어 무시하고 경고한다. 엔진 템플릿과 같은 이름이면 엔진 것이 쓰인다(만들 때 거부). ----------
TEMPLATES = STUDIO / "templates"
WS_TEMPLATES = (WORKSPACE / "templates") if WORKSPACE is not None else None  # 작업 공간 템플릿 폴더(없어도 된다)
WS_TEMPLATE_KEYS = ("extends", "label", "description", "tokenOverrides", "parts", "i18n")  # 작업 공간 템플릿에 허용하는 키
DEFAULT_TEMPLATE = "lecture"
_warned = set()


def warn_once(msg):
    """같은 알림은 한 번만(stderr) - 템플릿은 import 때와 목록에서 여러 번 읽힌다."""
    if msg not in _warned:
        _warned.add(msg)
        print(f"알림: {msg}", file=sys.stderr)


def _merge(base, over):
    out = dict(base)
    for k, v in over.items():
        out[k] = _merge(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else v
    return out


def template_dir(name):
    """이름 → (템플릿 폴더, 작업 공간 것인가). 엔진 templates/ 먼저, 없으면 작업 공간 templates/. 둘 다 없으면 (None, False)."""
    d = TEMPLATES / str(name)
    if (d / "template.json").is_file():
        return d, False
    if WS_TEMPLATES is not None and re.fullmatch(r"[A-Za-z0-9_-]+", str(name)) and (WS_TEMPLATES / name / "template.json").is_file():
        return WS_TEMPLATES / name, True
    return None, False


def template_dirs():
    """[(이름, 폴더, 작업 공간 것인가)] — 엔진 것(폴더 순) 뒤에 작업 공간 것. 엔진과 겹치는 작업 공간 이름은 빼고 알린다."""
    out = [(p.name, p, False) for p in sorted(TEMPLATES.iterdir()) if (p / "template.json").is_file()]
    if WS_TEMPLATES is not None and WS_TEMPLATES.is_dir():
        names = {n for n, _, _ in out}
        for p in sorted(WS_TEMPLATES.iterdir()):
            if not (p / "template.json").is_file() or not re.fullmatch(r"[A-Za-z0-9_-]+", p.name):
                continue
            if p.name in names:
                warn_once(f"작업 공간 템플릿 {p.name} 은 엔진 템플릿과 이름이 같아 쓰지 않는다(엔진 것이 쓰인다) - 폴더 이름을 바꾼다")
                continue
            out.append((p.name, p, True))
    return out


def load_template(name, _seen=()):
    """templates/<이름>/template.json — "extends" 를 따라 합친다. 경로 항목(tokens·design)은 정의한 템플릿 폴더 기준.
    작업 공간 템플릿은 허용 키(WS_TEMPLATE_KEYS)만 읽고 extends 는 엔진 템플릿이어야 한다(아니면 DEFAULT_TEMPLATE 바탕, 경고)."""
    d, ws = template_dir(name)
    if d is None:
        have = ", ".join(n for n, _, _ in template_dirs())
        raise SystemExit(f"없는 템플릿: {name} — 있는 것: {have}")
    raw = json.loads((d / "template.json").read_text(encoding="utf-8"))
    if ws:
        bad = [k for k in raw if k not in WS_TEMPLATE_KEYS and not k.startswith("_")]
        if bad:
            warn_once(f"작업 공간 템플릿 {name}: {', '.join(bad)} 은 작업 공간 템플릿에 둘 수 없어 무시한다(extends·label·description·tokenOverrides·parts 만 - docs/templates.md)")
        raw = {k: v for k, v in raw.items() if k in WS_TEMPLATE_KEYS}
        if not isinstance(raw.get("extends"), str) or not (TEMPLATES / raw["extends"] / "template.json").is_file():
            warn_once(f"작업 공간 템플릿 {name}: extends 가 엔진 템플릿이 아니라 {DEFAULT_TEMPLATE} 를 바탕으로 쓴다")
            raw["extends"] = DEFAULT_TEMPLATE
    for k in ("tokens",):
        if k in raw:
            raw[k] = str((d / raw[k]).resolve())
    if isinstance(raw.get("design"), dict):
        raw["design"] = {k: str((d / v).resolve()) for k, v in raw["design"].items()}
    base = load_template(raw["extends"], _seen + (name,)) if raw.get("extends") and raw["extends"] not in _seen else {}
    out = _merge(base, {k: v for k, v in raw.items() if k != "extends"})
    out["name"] = name
    if ws:
        out["workspace"] = True
    return out


def list_templates():
    """템플릿 목록 — 숨긴 템플릿(hidden: 검토 대상으로 옮김)은 빼되, 이 작업 공간이 쓰는 것이면 남긴다. 작업 공간 템플릿은 workspace: true."""
    out = []
    for name, p, ws in template_dirs():
        t = json.loads((p / "template.json").read_text(encoding="utf-8"))
        if t.get("hidden") and name != TEMPLATE["name"]:
            continue
        item = {"name": name, "label": t.get("label", name), "i18n": t.get("i18n") or {}}
        if ws:
            item["workspace"] = True
        out.append(item)
    return out


# NEXA_SLIDE_TEMPLATE 은 미리보기·비교용 임시 덮어쓰기(설정 파일은 그대로)
TEMPLATE = load_template(os.environ.get("NEXA_SLIDE_TEMPLATE") or CONFIG.get("template", DEFAULT_TEMPLATE))
TOKENS = Path(TEMPLATE["tokens"])
SIZES = TEMPLATE.get("sizes", {})
MIN_PX = {k: v for k, v in SIZES.get("minPx", {}).items() if not k.startswith("_")}


def fit_size(px, role=None):
    """템플릿 최소 크기 적용 — 역할(role) 값이 있으면 그것, 없으면 default. 이미 크면 그대로(여러 번 적용해도 같음)."""
    if px is None:
        return px
    lim = MIN_PX.get(role or "default", MIN_PX.get("default", 0)) or 0
    return max(px, lim) if lim else px


def resolve_tokens(config=None):
    """템플릿 토큰 + 작업 공간이 고른 글꼴 프리셋(fontPreset). config 를 주면 그 설정으로(서버가 매번 새로 읽을 때)."""
    t = json.loads(TOKENS.read_text(encoding="utf-8"))
    # 템플릿의 tokenOverrides(색·반경 등)를 토큰 파일 위에 덮는다 — 목적별 템플릿은 lecture 토큰을 바탕으로 값만 바꾼다
    ov = TEMPLATE.get("tokenOverrides") or {}
    t = _merge(t, {k: v for k, v in ov.items() if k != "fonts"})
    cfg = config if config is not None else CONFIG
    if isinstance(cfg.get("fontPresets"), dict):  # 작업 공간 전용 글꼴 세트(회사 서체 등) — 파일은 작업 공간 fonts/ 에 둔다
        t["fontPresets"] = {**t.get("fontPresets", {}), **cfg["fontPresets"]}
    preset = cfg.get("fontPreset")
    if preset and preset in t.get("fontPresets", {}):
        f = json.loads(json.dumps(t["fontPresets"][preset]))
        for k in ("body", "mono"):  # 세트에 없는 역할은 기본값(heading 은 아래에서 세트의 body 를 따른다)
            f.setdefault(k, t["fonts"][k])
        t["fonts"] = f
        t["fontPreset"] = preset
    if ov.get("fonts"):  # 글꼴 덮어쓰기는 프리셋 뒤에(예: heading 만 명조)
        t["fonts"] = _merge(t["fonts"], ov["fonts"])
    t["fonts"].setdefault("heading", t["fonts"]["body"])
    t["fontOverrides"] = ov.get("fonts") or {}  # 슬라이드·덱 글꼴 세트도 같은 순서로 계산하게(render.js presetFonts)
    # PowerPoint 줄 배치 보정 - 글꼴 파일의 세로 메트릭으로 역할마다 계산해 넣는다(render.js shift 가 fonts.pptTextShift[역할] 을 쓴다). 세트에 직접 적은 값이 있으면 그대로
    t["fonts"]["pptTextShift"] = ppt_text_shift(t["fonts"])
    for name, pr in (t.get("fontPresets") or {}).items():
        if isinstance(pr, dict) and not isinstance(pr.get("pptTextShift"), dict):
            pf = json.loads(json.dumps(pr))
            for k in ("body", "mono"):
                pf.setdefault(k, t["fonts"][k])
            if ov.get("fonts"):
                pf = _merge(pf, ov["fonts"])
            pf.setdefault("heading", pf["body"])
            pr["pptTextShift"] = ppt_text_shift(pf)
    return t


# ---------- PowerPoint 줄 배치 보정(글꼴 메트릭)
# PowerPoint 의 '정확히' 줄 간격은 줄 상자 안에서 글자를 CSS 와 다르게 놓는다(여분 줄 높이의 대부분을 위에 둔다). 브라우저 글자를
# shift = size × (SHIFT_A × lineHeight − SHIFT_C × C) px 만큼 내리면 맞는다. C = 글꼴의 (winAscent + winDescent) / unitsPerEm (글꼴 파일에서 읽음).
# 상수는 Pretendard·KoPub돋움체(Medium·Bold)·JetBrains Mono 를 PowerPoint 렌더와 대조해 맞춘 값(studio/tests/shift_bench.py, 잔차 ±1px, 2026-10-16).
SHIFT_A, SHIFT_C, SHIFT_C_DEFAULT = 0.355, 0.362, 1.2
_vmetric = {}


def font_vmetric(name):
    """글꼴 파일(measure 이름)의 (winAscent + winDescent) / unitsPerEm - 없거나 못 읽으면 None. TTF·OTF·TTC 머리만 읽는다(fontTools 불필요)."""
    if name in _vmetric:
        return _vmetric[name]
    val = None
    try:
        import struct
        path = _font_file(name)
        if path:
            b = path.read_bytes()
            off = struct.unpack(">I", b[12:16])[0] if b[:4] == b"ttcf" else 0
            num = struct.unpack(">H", b[off + 4:off + 6])[0]
            tabs = {}
            for i in range(num):
                tag, _cs, o, _ln = struct.unpack(">4sIII", b[off + 12 + i * 16: off + 12 + (i + 1) * 16])
                tabs[tag.decode("latin1")] = o
            upm = struct.unpack(">H", b[tabs["head"] + 18:tabs["head"] + 20])[0]
            o = tabs["OS/2"]
            w_asc, w_desc = struct.unpack(">HH", b[o + 74:o + 78])
            if upm and w_asc + w_desc:
                val = (w_asc + w_desc) / upm
    except (OSError, KeyError, struct.error, ValueError):
        val = None
    _vmetric[name] = val
    return val


def ppt_text_shift(fonts):
    """역할별 [a, b] - render.js shift(): size × (a × lineHeight + b). 글꼴 파일을 못 찾으면 C = SHIFT_C_DEFAULT."""
    out = {}
    for role in ("body", "heading", "mono"):
        f = fonts.get(role) or fonts.get("body") or {}
        ms = f.get("measure") or {}
        c = font_vmetric(ms.get("regular") or "") if ms else None
        out[role] = [SHIFT_A, round(-SHIFT_C * (c if c else SHIFT_C_DEFAULT), 4)]
        if not c:
            out[role].append("default")  # 메트릭을 못 읽어 기본 C 로 계산했다는 표시
    return out


def preset_fonts(name, t=None):
    """글꼴 세트 이름 → 역할별 글꼴(resolve_tokens 와 같은 규칙: 빠진 body·mono 는 지금 값, 템플릿 글꼴 덮어쓰기는 뒤에, heading 은 body).
    없는 이름이면 None. 슬라이드·덱의 fontPreset 에 쓴다."""
    t = t or tokens()
    p = (t.get("fontPresets") or {}).get(name) if name else None
    if not p:
        return None
    f = json.loads(json.dumps(p))
    for k in ("body", "mono"):
        f.setdefault(k, t["fonts"][k])
    if t.get("fontOverrides"):
        f = _merge(f, t["fontOverrides"])
    f.setdefault("heading", f["body"])
    return f


_font_over = None  # 지금 다루는 장의 글꼴 세트(슬라이드 fontPreset > 덱 fontPreset) — 없으면 작업 공간 글꼴


def use_fonts(name):
    """내보내기·검사가 장마다 부른다 — 이름이 없거나 모르는 세트면 작업 공간 글꼴로."""
    global _font_over
    _font_over = preset_fonts(name) if name else None


def cur_fonts():
    return _font_over or tokens()["fonts"]


def font_role(k):
    """글꼴 역할 이름 정규화(render.js fontRole 와 같은 규칙): mono·code → mono, heading → heading, 그 밖(없음·body·모르는 값) → body"""
    return "mono" if k in ("mono", "code") else "heading" if k == "heading" else "body"


_FACE_BAD = re.compile(r"['\"\\;{}<>\x00-\x1f\x7f]")


def font_face(v):
    """글꼴 이름(face) 정리(render.js fontFace 와 같은 규칙) - 문자열 · 앞뒤 빈칸(공백 · NBSP · 전각 공백)을 뗀 뒤 1~64자 ·
    따옴표 · 역슬래시 · ;{}<> · 제어 문자가 없을 때만 그 이름, 아니면 "" """
    if not isinstance(v, str) or _FACE_BAD.search(v):
        return ""
    s = v.strip(" \u00a0\u3000")
    return s if 1 <= len(s) <= 64 else ""


BRAND = {"name": "", "logo": "", "wordmark": "", "favicon": "", **CONFIG.get("brand", {})}

_tokens = None


def tokens():
    global _tokens
    if _tokens is None:
        _tokens = resolve_tokens()
    return _tokens


def color(value, default="#000000"):
    """토큰명 또는 #hex → '#RRGGBB'. 토큰이 다른 토큰을 가리키면 따라간다. 모르면 default."""
    if not value:
        return None
    cs = tokens()["colors"]
    v = value
    for _ in range(5):
        if isinstance(v, str) and v.startswith("#"):
            return v.upper() if len(v) == 7 else default
        if v in cs:
            v = cs[v]
        else:
            return default
    return default


def color_alpha(value, default="#000000"):
    """토큰명 또는 #RRGGBB·#RRGGBBAA → ('#RRGGBB', 불투명도 0~1). 모르면 (default, 1). render.colorAlpha 와 같은 규칙."""
    if not value:
        return None
    cs = tokens()["colors"]
    v = value
    for _ in range(5):
        if not isinstance(v, str):
            return default, 1.0
        if v.startswith("#"):
            if len(v) == 7:
                return v.upper(), 1.0
            if len(v) == 9 and re.fullmatch(r"[0-9A-Fa-f]{2}", v[7:9]):
                return v[:7].upper(), round(int(v[7:9], 16) / 255, 3)
            return default, 1.0
        if v in cs:
            v = cs[v]
        else:
            return default, 1.0
    return default, 1.0


def _clamp01(v, dflt):
    try:
        return max(0.0, min(1.0, float(v)))
    except (TypeError, ValueError):
        return dflt


def fill_spec(value):
    """도형 채우기(fill) 값을 정규화한다(render.fillSpec 와 같은 규칙). 없으면 None.
    - 토큰·"#RRGGBB"·"#RRGGBBAA"(끝 두 자리 = 불투명도) → {"kind": "solid", "color": "#RRGGBB", "alpha": 0~1}
    - {"color": …, "alpha": 0~1} → 단색 + 투명도
    - {"gradient": {"angle": 도, "stops": [[위치 0~1, 색, (불투명도)], …] 또는 [색, 색, …](고른 간격)}, "alpha": …}
      → {"kind": "gradient", "angle": 0~360(0 = 왼→오, 90 = 위→아래, 시계 방향 - PPT a:lin 과 같음), "stops": [[위치, "#RRGGBB", 불투명도], …]}
    정지점이 하나면 단색, 없으면 None."""
    if not value:
        return None
    if isinstance(value, str):
        ca = color_alpha(value)
        return {"kind": "solid", "color": ca[0], "alpha": ca[1]} if ca else None
    if not isinstance(value, dict):
        return None
    base_a = _clamp01(value.get("alpha", 1), 1.0)
    g = value.get("gradient")
    if not isinstance(g, dict):
        ca = color_alpha(value.get("color"))
        return {"kind": "solid", "color": ca[0], "alpha": round(ca[1] * base_a, 3)} if ca else None
    raw = g.get("stops") or []
    n = len(raw)
    stops = []
    for i, st in enumerate(raw):
        if isinstance(st, str):  # 색만 → 고른 간격
            pos, col, a = (i / (n - 1) if n > 1 else 0.0), st, 1.0
        elif isinstance(st, (list, tuple)) and len(st) >= 2:
            pos, col, a = st[0], st[1], (st[2] if len(st) > 2 else 1.0)
        else:
            continue
        ca = color_alpha(col)
        if not ca:
            continue
        stops.append([round(_clamp01(pos, 0.0), 4), ca[0], round(ca[1] * _clamp01(a, 1.0) * base_a, 3)])
    stops.sort(key=lambda s: s[0])
    if not stops:
        return None
    if len(stops) == 1:
        return {"kind": "solid", "color": stops[0][1], "alpha": stops[0][2]}
    try:
        ang = float(g.get("angle", 0)) % 360
    except (TypeError, ValueError):
        ang = 0.0
    return {"kind": "gradient", "angle": round(ang, 2), "stops": stops}


def bg_spec(value):
    """슬라이드 배경(bg) → {"kind": "solid"|"gradient"|"image", …} (render.bgSpec 과 같은 규칙 - check_parity).
    글자(토큰 · #RRGGBB) = 전과 같은 단색(color) · 객체 = 도형 채우기(fill_spec - {color, alpha} · {gradient}) 또는 {"image": assetRoot 기준 경로}(채우기 cover · 밑색 surface).
    모르는 값은 surface."""
    if not value or isinstance(value, str):
        return {"kind": "solid", "color": color(value or "surface"), "alpha": 1}
    if isinstance(value, dict) and isinstance(value.get("image"), str) and value["image"].strip():
        return {"kind": "image", "src": value["image"].strip()}
    return fill_spec(value) or {"kind": "solid", "color": color("surface"), "alpha": 1}


def radius(value, w, h):
    """radius(px 숫자 또는 토큰 r-s/r-m/r-l/r-full) → px (짧은 변의 절반을 넘지 않음)."""
    if value in (None, 0, "0", ""):
        return 0
    r = tokens()["radius"].get(value, value) if isinstance(value, str) else value
    try:
        r = float(r)
    except (TypeError, ValueError):
        r = 0
    return max(0.0, min(r, min(w, h) / 2))


# ---------- 인라인 강조 ----------
_MARK = re.compile(r"\*\*(.+?)\*\*|==(.+?)==|\[\[([#A-Za-z0-9_-]+(?:,bg:[#A-Za-z0-9_-]+)?(?:,sz:\d{1,3}(?:\.\d{1,2})?)?)\|(.+?)\]\]|__(.+?)__|(?<![A-Za-z0-9_*])\*([^*\s](?:[^*]*?[^*\s])?)\*(?![A-Za-z0-9_*])"
                   r"|~~(.+?)~~|\^\{(.+?)\}|_\{(.+?)\}|\[\[(?:link|url):(\S+?)\|(.+?)\]\]|\[\[bg:([#A-Za-z0-9_-]+(?:,sz:\d{1,3}(?:\.\d{1,2})?)?)\|(.+?)\]\]|\[\[sz:(\d{1,3}(?:\.\d{1,2})?)\|(.+?)\]\]")
# **굵게** ==강조== [[색|글]] __밑줄__ *기울임* ~~취소선~~ ^{위첨자} _{아래첨자} [[link:url|글]](글자 링크, #3 = 슬라이드) [[bg:색|글]](형광펜 배경) (render.js MARK 와 같다)
# [[sz:24|글]] = 글자 단위 크기(px - 덱 단위 · PPTX run sz = px × 0.75) - 색 · 형광과 한 꼴로도 적는다: [[색,sz:24|글]] · [[색,bg:색,sz:24|글]] · [[bg:색,sz:24|글]]
# 낱말 글자는 [A-Za-z0-9_] 로 적는다(\w 아님 - PG-183): Python 의 \w 는 유니코드라 `*강조*는` · `가*x*나` · [[한글|글]] 이 화면(JS - \w = ASCII)과 갈렸다.
# 기준은 화면이다. re.ASCII 플래그는 \s 까지 ASCII 로 바꿔 막음 글자(별 뒤 U+200A)가 깨지므로 쓰지 않는다.
# 표기 막기(mark_esc) · 막음 글자 빼기(mark_unesc) - 규칙은 markup_esc.py 하나(render.js Render.markEsc · markUnesc 와 같다 · PG-183).
# runs 는 막음 글자를 지우지 않는다(PPTX a:t 에 그대로 - 폭이 없어 보이지 않는다 · PG-174)
from markup_esc import mark_esc, mark_unesc  # noqa: E402,F401


def _split_sz(s):
    """'색,bg:색,sz:24' → ('색,bg:색', 24.0) · 크기가 없으면 (글 그대로, None)"""
    head, sep, n = s.partition(",sz:")
    return (head, float(n)) if sep else (s, None)


def runs(text, page=None, base=None):
    """'a **b** ==c== [[s1|d]] __u__ *i* ~~s~~ ^{2} _{2} [[link:u|l]] [[bg:s1|h]]'
    → [(글자, {'bold'|'color'|'underline'|'italic'|'strike'|'sup'|'sub'|'link'|'bg'|'size'})] (줄바꿈은 호출자가 먼저 나눈다 · size = 글자 단위 크기 px).
    강조는 겹쳐 쓸 수 있다 - 안쪽 글을 다시 풀어 바깥 스타일과 합친다(예: [[s1|**굵은 색 글자**]], **[[s1|색]]**). render.js runs 와 같은 규칙."""
    if page is not None:
        text = text.replace("{page}", str(page))
    b = dict(base or {})
    out, pos = [], 0

    def push(t, st):
        out.extend(runs(t, None, {**b, **st}))
    for m in _MARK.finditer(text):
        if m.start() > pos:
            out.append((text[pos:m.start()], dict(b)))
        if m.group(1) is not None:
            push(m.group(1), {"bold": True})
        elif m.group(2) is not None:
            push(m.group(2), {"bold": True, "color": "primary"})
        elif m.group(5) is not None:
            push(m.group(5), {"underline": True})
        elif m.group(6) is not None:
            push(m.group(6), {"italic": True})
        elif m.group(7) is not None:
            push(m.group(7), {"strike": True})
        elif m.group(8) is not None:
            push(m.group(8), {"sup": True})
        elif m.group(9) is not None:
            push(m.group(9), {"sub": True})
        elif m.group(11) is not None:
            push(m.group(11), {"link": m.group(10)})
        elif m.group(13) is not None:
            g, z = _split_sz(m.group(12))
            push(m.group(13), {"bg": g, "size": z} if z else {"bg": g})
        elif m.group(15) is not None:  # [[sz:24|글]] 글자 단위 크기(px)
            push(m.group(15), {"size": float(m.group(14))})
        else:  # [[색|글]] 또는 [[색,bg:색|글]](글자색 + 형광) · 끝에 ,sz:24(크기)
            cg, z = _split_sz(m.group(3))
            c, _, g = cg.partition(",bg:")
            st = {"color": c, "bg": g} if g else {"color": c}
            push(m.group(4), {**st, "size": z} if z else st)
        pos = m.end()
    if pos < len(text):
        out.append((text[pos:], dict(b)))
    return out or [("", dict(b))]


def plain(text):
    return "".join(t for t, _ in runs(text))


# ---------- 코드 하이라이트 (ppt/design/concept.html hlSQL() 이식 — render.js hlSQL 과 같은 결과) ----------
# 역할: k 예약어·타입·함수(굵게) · tb 테이블·CTE · al 테이블 별칭(기울임) · ca 결과 컬럼 별칭(기울임)
#       st 문자열 · nu 숫자 · co 주석 · bi 바인드 · None 일반(컬럼 등)
SQL_KW = set(("select from where and or not in exists join left right full outer inner cross on as group by order having union all with recursive "
              "case when then else end between like is null distinct insert into values update set delete merge using matched connect prior start table desc asc over "
              "partition fetch first rows only create index primary key foreign references constraint default level nocycle siblings search depth breadth cycle to").split(" "))
SQL_TYPE = set("varchar varchar2 number date text char integer int timestamp clob blob boolean".split(" "))
_SQL_RX = re.compile(r"""(--[^\n]*|/\*[\s\S]*?\*/)|('(?:[^']|'')*')|(:[A-Za-z_]\w*)|(\b\d+(?:\.\d+)?\b)|("[^"]+"|[A-Za-z_][\w$#]*)|(\s+|[^\s])""", re.A)
_WS = re.compile(r"^\s+$")


def hl_sql(src):
    """SQL → [(글자, 역할)] (줄바꿈 포함). 2패스: 1차로 테이블·별칭 수집, 2차로 칠하기."""
    toks = []
    for m in _SQL_RX.finditer(src):
        kind = "co" if m.group(1) else "st" if m.group(2) else "bi" if m.group(3) else "nu" if m.group(4) else "id" if m.group(5) else "p"
        toks.append((kind, m.group(0)))
    tables, aliases = set(), set()

    def nxt(i):
        for j in range(i + 1, len(toks)):
            if not _WS.match(toks[j][1]):
                return toks[j]
        return None

    def run_pass():
        prev, expect, out = "", False, []
        for i, (t, v) in enumerate(toks):
            if t != "id":
                if not (t == "p" and (_WS.match(v) or v == ".")):
                    expect = False
                if t == "p" and v == ",":
                    prev = "from" if prev == "_t" else prev
                out.append((v, None if t == "p" else t))
                continue
            low, nx = v.lower(), nxt(i)
            if low in SQL_TYPE:
                prev = low
                out.append((v, "k"))
            elif low in SQL_KW:
                if low != "recursive":
                    prev = low
                expect = False
                out.append((v, "k"))
            elif nx and nx[1] == "(" and prev not in ("with", "_t"):
                prev = ""
                out.append((v, "k"))
            elif nx and nx[1] == ".":
                out.append((v, "al" if low in aliases else "tb"))
            elif prev in ("from", "join", "into", "update", "with", "table", "using", "merge"):
                tables.add(low)
                prev, expect = "_t", True
                out.append((v, "tb"))
            elif expect and prev == "_t":
                aliases.add(low)
                expect, prev = False, ""
                out.append((v, "al"))
            elif prev == "as":
                prev = ""
                out.append((v, "tb" if low in tables else "ca"))
            elif low in tables:
                out.append((v, "tb"))
            elif low in aliases:
                out.append((v, "al"))
            else:
                prev = ""
                out.append((v, None))
        return out

    run_pass()          # 1차: 테이블·별칭 수집
    return run_pass()   # 2차: 색 입히기


PY_KW = set("def return import from as for in if elif else while with try except finally class lambda and or not is None True False yield pass break continue raise async await".split())
_PY_RX = re.compile(r"""(#[^\n]*)|('[^'\n]*'|"[^"\n]*")|(\b\d+(?:\.\d+)?\b)|([A-Za-z_]\w*)|(\s+|[^\s])""", re.A)


def hl_python(src):
    out = []
    for m in _PY_RX.finditer(src):
        v = m.group(0)
        out.append((v, "co" if m.group(1) else "st" if m.group(2) else "nu" if m.group(3)
                    else ("k" if v in PY_KW else None) if m.group(4) else None))
    return out


# ---------- 여러 언어 하이라이트 - 언어 정의는 code_langs.json(render.js 와 같은 파일·같은 알고리즘) ----------
LANGS = json.loads((STUDIO / "code_langs.json").read_text(encoding="utf-8"))
_LANG_SETS = {}


def lang_of(el):
    """el["lang"] → 정의 이름(별칭 포함, 대소문자 무시). 없으면 sql(예전 기본), 모르면 plain"""
    lw = str(el.get("lang") or "sql").lower()
    if lw in LANGS and not lw.startswith("_"):
        return lw
    for k, v in LANGS.items():
        if not k.startswith("_") and lw in (v.get("alias") or []):
            return k
    return "plain"


def _isa(c):
    return ("A" <= c <= "Z") or ("a" <= c <= "z") or c == "_"


def _isd(c):
    return "0" <= c <= "9"


def hl_generic(src, name):
    sp, n, out = LANGS[name], len(src), []
    if name not in _LANG_SETS:
        low = (lambda w: w.lower()) if sp.get("ci") else (lambda w: w)
        _LANG_SETS[name] = [set(low(w) for w in (sp.get(k) or [])) for k in ("kw", "types", "lits", "fn")]
    KW, TY, LI, FN = _LANG_SETS[name]
    idx = sp.get("idx") or ""
    id0 = lambda c: _isa(c) or (c != "" and c in idx)  # noqa: E731
    id1 = lambda c: _isa(c) or _isd(c) or (c != "" and c in idx)  # noqa: E731
    at = lambda j: src[j] if 0 <= j < n else ""  # noqa: E731

    def push(v, r):
        if out and out[-1][1] is None and r is None:
            out[-1][0] += v
        else:
            out.append([v, r])

    def eol(i):
        e = src.find("\n", i)
        return n if e < 0 else e

    def skip_sp(j):
        while j < n and src[j] in (" ", "\t"):
            j += 1
        return j

    i = 0
    while i < n:
        c, prev, nx = src[i], (src[i - 1] if i else "\n"), at(i + 1)
        k = i - 1
        while k >= 0 and src[k] in (" ", "\t"):
            k -= 1
        at_line = k < 0 or src[k] == "\n"
        j, role = -1, None
        if sp.get("diff") and (i == 0 or prev == "\n"):
            j = eol(i)
            role = "st" if c == "+" else "bi" if c == "-" else "co" if c == "@" else None
        if j < 0 and sp.get("md") and at_line and c == "#":
            j, role = eol(i), "k"
        if j < 0:
            for a, b in sp.get("block") or []:
                if src.startswith(a, i):
                    e = src.find(b, i + len(a))
                    j, role = (n if e < 0 else e + len(b)), "co"
                    break
        if j < 0 and sp.get("vars") and c == "$" and nx:
            if nx in ("{", "("):
                e = src.find("}" if nx == "{" else ")", i)
                j = n if e < 0 else e + 1
            elif id0(nx) or _isd(nx):
                j = i + 2
                while j < n and id1(src[j]):
                    j += 1
            elif nx in "@#?*!$-":
                j = i + 2
            if j >= 0:
                role = "bi"
        if j < 0:
            for a in sp.get("line") or []:
                if src.startswith(a, i) and not (sp.get("hashWs") and a == "#" and not prev.isspace()):
                    j, role = eol(i), "co"
                    break
        if j < 0 and sp.get("pre") and c == "#" and at_line:
            j, role = eol(i), "bi"
        if j < 0:
            for s in sp.get("str") or []:
                a, b, raw = s[0], s[1], (len(s) > 2 and bool(s[2]))
                if not src.startswith(a, i):
                    continue
                m = i + len(a)
                while m < n:
                    if not raw and sp.get("esc") and src[m] == "\\":
                        m += 2
                        continue
                    if src.startswith(b, m):
                        if raw and len(b) == 1 and at(m + 1) == b:
                            m += 2
                            continue
                        m += len(b)
                        break
                    if len(b) == 1 and not sp.get("ml") and not raw and src[m] == "\n":
                        break
                    m += 1
                j, role = min(m, n), "st"
                if sp.get("keys") and at(skip_sp(j)) == sp["keys"]:
                    role = "tb"
                break
        if j < 0 and sp.get("tags") and c == "<" and (_isa(nx) or nx in ("/", "!", "?")):
            j = i + 1
            while j < n and (id1(src[j]) or src[j] in "/!?:-."):
                j += 1
            role = "tb"
        if j < 0 and sp.get("deco") and c == "@" and _isa(nx):
            j = i + 1
            while j < n and (id1(src[j]) or src[j] == "."):
                j += 1
            role = "bi"
        if j < 0 and (_isd(c) or (c == "." and _isd(nx))) and not (i > 0 and id1(prev)):
            j = i + 1
            while j < n and (_isa(src[j]) or _isd(src[j]) or src[j] == "."):
                j += 1
            role = "nu"
        if j < 0 and (id0(c) or ((KW or LI) and c in "@!$~" and id0(nx))):
            j = i + 1
            while j < n and id1(src[j]):
                j += 1
            w = src[i:j]
            lw = w.lower() if sp.get("ci") else w
            role = "k" if lw in KW else "tb" if lw in TY else "nu" if lw in LI else "ca" if lw in FN else None
            if role is None and sp.get("keys"):
                t = skip_sp(j)
                if at(t) == sp["keys"] and at(t + 1) != sp["keys"]:
                    role = "tb"
            if role is None and sp.get("attrs") and at(skip_sp(j)) == "=":
                role = "ca"
            if role is None and sp.get("calls", True) is not False and at(skip_sp(j)) == "(":
                role = "ca"
            if role is None and not id0(c):
                j = i + 1
        if j < 0:
            j, role = i + 1, None
        push(src[i:j], role)
        i = j
    return [tuple(t) for t in out]


def highlight(src, el):
    name = lang_of(el)
    if name == "sql":
        return hl_sql(src)
    return [(src, None)] if name == "plain" else hl_generic(src, name)


def code_lines(el):
    """code 요소 → 표시 줄 [{n: 줄 번호 글자, focus, gap(생략 줄), runs:[(글자, 역할)]}]
    start(시작 번호) · focus(강조 줄 번호) · show([[from,to],…] 구간만, 사이는 ⋮ 한 줄)"""
    src = str(el.get("text", ""))
    toks = highlight(src, el)
    lines = [[]]
    for v, role in toks:
        for i, part in enumerate(v.split("\n")):
            if i:
                lines.append([])
            if part:
                lines[-1].append((part, role))
    start = int(el.get("start", 1) or 1)
    focus = set(int(x) for x in (el.get("focus") or []))
    show = el.get("show") or None
    out, gap = [], False
    for i, ln in enumerate(lines):
        n = start + i
        if show and not any(a <= n <= b for a, b in show):
            if not gap:
                out.append({"n": "⋮", "focus": False, "gap": True, "runs": []})
                gap = True
            continue
        gap = False
        out.append({"n": str(n), "focus": n in focus, "gap": False, "runs": ln})
    return out


CODE_GUTTER_W = 48   # 줄 번호 열 폭(px) — 오른쪽 여백 12, 코드 왼쪽 여백 14
CODE_PAD_Y = 12


def code_style(role):
    """역할 → (색 토큰, 굵게, 기울임)"""
    return tuple(tokens()["codeStyle"].get(role or "ink", tokens()["codeStyle"]["ink"]))


# ---------- 글자 폭(레이아웃 빌더용) ----------
_fonts = {}


def fonts_dir():
    """작업 공간의 글꼴 파일 폴더(nexa-slide.json "fontsDir", 기본 fonts/). 글꼴 파일은 엔진에 두지 않는다."""
    return (WORKSPACE / CONFIG.get("fontsDir", "fonts")) if WORKSPACE else None


def _font_file(name):
    import os
    wd = fonts_dir()
    for d in ((wd,) if wd else ()) + (Path("C:/Windows/Fonts"), Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft/Windows/Fonts",
                                     Path.home() / "Library/Fonts", Path("/Library/Fonts"), Path.home() / ".local/share/fonts"):
        if (d / name).exists():
            return d / name
    return None


# 글꼴의 "빈 글자" - 글자 자리(폭)는 있는데 그림이 없는 기호(예: 어떤 회사 서체의 긴 줄표 — · 짧은 줄표 – · 글머리 •). 그 글꼴로 그리면 빈칸이 된다.
#   화면은 @font-face 의 unicode-range 로(server.py api_get_fontcss), PPTX 는 그 글자만 대신할 글꼴로(export_pptx.set_run) 같은 결과를 낸다
BLANK_PROBE = [*range(0x2010, 0x2028), *range(0x2030, 0x203C), *range(0x2190, 0x219A), *range(0x25A0, 0x25D0), 0x00B7, 0x00D7, 0x2212, 0x2713, 0x2714, 0x2715]
BLANK_FALLBACK = "맑은 고딕"  # 빈 글자를 대신 그릴 글꼴(PowerPoint 가 설치된 Windows 의 기본 한글 글꼴)
_blank_cache = {}


def blank_glyphs(path):
    """그 글꼴 파일의 빈 글자들(문자 집합) - 파일·수정 시각마다 한 번 잰다. 못 읽으면 빈 집합"""
    try:
        key = (str(path), Path(path).stat().st_mtime_ns)
    except OSError:
        return frozenset()
    if key not in _blank_cache:
        out = set()
        try:
            from PIL import ImageFont
            f = ImageFont.truetype(str(path), 64)
            for cp in BLANK_PROBE:
                ch = chr(cp)
                if f.getlength(ch) > 0 and f.getmask(ch).getbbox() is None:
                    out.add(ch)
        except Exception:  # noqa: BLE001
            out = set()
        _blank_cache[key] = frozenset(out)
    return _blank_cache[key]


def blank_chars(role="body", bold=False):
    """지금 글꼴 세트에서 그 역할(body · heading · mono)의 글꼴이 빈칸으로 그리는 글자들 - 재는 글꼴 파일(measure)이 없으면 빈 집합"""
    try:
        f = cur_fonts().get(font_role(role)) or cur_fonts()["body"]
        ms = f.get("measure") or {}
        name = ms.get("bold" if bold else "regular") or ms.get("regular")
        path = _font_file(name) if name else None
        return blank_glyphs(path) if path else frozenset()
    except Exception:  # noqa: BLE001
        return frozenset()


def text_width(s, size_px, bold=False, mono=False):
    """문자열 폭(px) 추정. Pillow + 설치된 글꼴이 있으면 현재 글꼴 프리셋(tokens.json fonts.*.measure)으로 잰다.
    고정폭: 라틴은 글꼴로 재고, 한글·한자 등 넓은 글자는 라틴 2칸으로 센다(코드의 한글은 D2Coding 등 2칸 글꼴)."""
    s = plain(s)
    key = (bold, mono, round(size_px * 4), id(_font_over))
    if key not in _fonts:
        try:
            from PIL import ImageFont
            ms = cur_fonts()["mono" if mono else "body"].get("measure") or {}
            name = ms.get("bold" if bold else "regular") or (
                ("consolab.ttf" if bold else "consola.ttf") if mono else ("malgunbd.ttf" if bold else "malgun.ttf"))
            path = _font_file(name) or _font_file(("consolab.ttf" if bold else "consola.ttf") if mono else ("malgunbd.ttf" if bold else "malgun.ttf"))
            _fonts[key] = ImageFont.truetype(str(path), size=max(1, round(size_px * 4)))
        except Exception:
            _fonts[key] = None
    f = _fonts[key]
    if f is not None:
        if mono:
            cw = f.getlength("M") / 4
            return max(sum(cw * (2 if ord(ch) > 0x2E80 else 1) for ch in line) for line in s.split("\n"))
        return max(f.getlength(line) for line in s.split("\n")) / 4
    w = 0
    for ch in max(s.split("\n"), key=len):
        w += size_px * (0.55 if mono else (1.0 if ord(ch) > 0x2E80 else (0.3 if ch == " " else 0.56)))
    return w


def text_pad_effective(el, default=0):
    """글 영역 여백 = max(pad, PowerPoint 도형 글 영역 들여넣기) (위, 오, 아, 왼) - render.js elBox·export_pptx.text_pad 와 같은 규칙.
    타원 = 폭·높이 × 0.14645, 둥근 사각형·칩 = 반경 × 0.29289, fill 없는 text 는 pad 그대로."""
    t, r, b, l = pad_of(el, default)
    kind = el.get("type")
    if kind == "text" and not el.get("fill"):
        return (t, r, b, l)
    w, h = float(el.get("w", 0)), float(el.get("h", 0))
    if kind == "ellipse":
        ix, iy = w * 0.14645, h * 0.14645
    else:
        rad = min(w, h) / 2 if kind == "pill" else radius(el.get("radius"), w, h)
        ix = iy = 0.29289 * rad
    return (max(t, iy), max(r, ix), max(b, iy), max(l, ix))


def pad_of(el, default=0):
    """pad(숫자 또는 [위, 오, 아, 왼]) → 네 값 튜플 (render.js padOf 와 같은 규칙)"""
    p = el.get("pad", default)
    if isinstance(p, (int, float)):
        return (p, p, p, p)
    p = list(p) + [0] * 4
    return tuple(p[:4])


# ---------- 글머리 번호 자동 감지 (render.js bulletNum 과 같은 규칙) ----------
_NUM_PATTERNS = [  # (정규식, 종류) - 글 앞의 "1. " "1) " "(1) " "a. " "A) " "①" "가. " + 공백 → 글머리 대신 번호. 두 자리까지(2024. 같은 연도는 제외), "1.5배" 처럼 공백 없는 것은 제외
    (re.compile(r"^\s*(\d{1,2})([.)])\s+(?=\S)"), "arabic"),
    (re.compile(r"^\s*\((\d{1,2})\)\s+(?=\S)"), "arabicBoth"),
    (re.compile(r"^\s*([a-z])([.)])\s+(?=\S)"), "alphaLc"),
    (re.compile(r"^\s*([A-Z])([.)])\s+(?=\S)"), "alphaUc"),
    (re.compile(r"^\s*([\u2460-\u2473])\s*(?=\S)"), "circle"),
    (re.compile(r"^\s*([\uac00-\ud7a3])([.)])\s+(?=\S)"), "korean"),
    (re.compile(r"^\s*([*+\-\u2013\u2014])\s+(?=\S)"), "symbol"),  # * + - – — + 공백 → 그 기호가 글머리
    (re.compile(r"^\s*([·‧∙ㆍ•●○◦◎■□▪▫◆◇◈▲△▼▽▶►▸▹▷→➜➤➢✓✔✗✘✦✧★☆※◉⦁])\s*(?=\S)"), "symbol"),  # 글머리 기호(공백 없어도)
]
BULLET_HEAVY = "●■◆▲▼★◉"  # 글자 크기의 60% 로 그리는 굵은 기호(● 과 같게) - 나머지 기호·번호는 100%


# 로마 숫자 번호 - 글 앞 "II. " "iv) " 꼴(1~39 · I V X 만). 여러 글자면 로마 숫자, 한 글자(I · V · X · i · v · x)는 같은 목록(형제 항목)에
#   같은 꼴(대소문자 · 구두점)의 여러 글자 로마 번호가 있을 때만(아니면 알파벳 - "I. " 뒤 "J. ") - render.js ROMAN_HEAD · romanCtx 와 같다
_ROMAN_HEAD = re.compile(r"^\s*([ivx]+|[IVX]+)([.)])\s+(?=\S)")
_ROMAN_OK = re.compile(r"^X{0,3}(IX|IV|V?I{0,3})$")


def _roman_val(t):
    u = t.upper()
    if not _ROMAN_OK.match(u):
        return 0
    n = hi = 0
    for ch in reversed(u):
        v = {"I": 1, "V": 5, "X": 10}[ch]
        n += -v if v < hi else v
        hi = max(hi, v)
    return n


def _roman_key(t, sep):
    return ("I" if t == t.upper() else "i") + sep


def roman_ctx(texts):
    """한 목록의 글들 → 그 목록에 있는 여러 글자 로마 번호 꼴 집합("I." · "i)" …)."""
    out = set()
    for t in texts:
        m = _ROMAN_HEAD.match(str(t if t is not None else ""))
        if m and len(m.group(1)) > 1 and _roman_val(m.group(1)):
            out.add(_roman_key(m.group(1), m.group(2)))
    return out


def roman_of(n):
    """순번 → 로마 숫자(대문자 · 1~3999, 그 밖은 아라비아 숫자) - render.js romanOf 와 같다."""
    if not 1 <= n <= 3999:
        return str(n)
    out = ""
    for v, r in ((1000, "M"), (900, "CM"), (500, "D"), (400, "CD"), (100, "C"), (90, "XC"), (50, "L"), (40, "XL"), (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")):
        while n >= v:
            out += r
            n -= v
    return out


def bullet_num(text, roman=None):
    """글 앞의 번호(1. · a) · ① · II. …)나 글머리 기호(* - · • ■ …)를 떼어 {label, scheme, start, rest[, kind=symbol]} 로. 없으면 None.
    scheme 은 PPTX a:buAutoNum type(없으면 글자 그대로 buChar). 기호는 kind=symbol - 글머리 색으로 그린다. roman = 그 목록의 roman_ctx(한 글자 로마 판정)."""
    s = str(text if text is not None else "")
    rm = _ROMAN_HEAD.match(s)
    if rm and _roman_val(rm.group(1)) and (len(rm.group(1)) > 1 or (roman and _roman_key(rm.group(1), rm.group(2)) in roman)):
        t, sep = rm.group(1), rm.group(2)
        return {"label": t + sep, "scheme": ("romanUc" if t == t.upper() else "romanLc") + ("Period" if sep == "." else "ParenR"), "start": _roman_val(t), "rest": s[rm.end():]}
    for rx, kind in _NUM_PATTERNS:
        m = rx.match(s)
        if not m:
            continue
        rest = s[m.end():]
        if kind == "arabic":
            n, sep = int(m.group(1)), m.group(2)
            return {"label": f"{n}{sep}", "scheme": "arabicPeriod" if sep == "." else "arabicParenR", "start": n, "rest": rest}
        if kind == "arabicBoth":
            n = int(m.group(1))
            return {"label": f"({n})", "scheme": "arabicParenBoth", "start": n, "rest": rest}
        if kind in ("alphaLc", "alphaUc"):
            ch, sep = m.group(1), m.group(2)
            start = ord(ch.lower()) - 96
            scheme = ("alphaLc" if kind == "alphaLc" else "alphaUc") + ("Period" if sep == "." else "ParenR")
            return {"label": f"{ch}{sep}", "scheme": scheme, "start": start, "rest": rest}
        if kind == "circle":
            ch = m.group(1)
            return {"label": ch, "scheme": "circleNumDbPlain", "start": ord(ch) - 0x2460 + 1, "rest": rest}
        if kind == "symbol":  # 글머리 기호 - 글머리 색(dot/subColor)으로, 번호가 아니라 글자 그대로(buChar)
            return {"label": m.group(1), "scheme": None, "start": 0, "kind": "symbol", "rest": rest}
        return {"label": f"{m.group(1)}{m.group(2)}", "scheme": None, "start": 1, "rest": rest}  # 가. 나. - 자동 번호 종류가 없어 글자 그대로
    return None


def num_hang(label, size, hang):
    """번호 글머리의 내어쓰기 폭 px - 번호가 ●보다 넓으면 넓힌다(글 시작 위치도 그만큼 밀린다). 기호(한 글자)는 그대로. render.js numHang 과 같은 식."""
    if len(label) <= 1:
        return hang
    w = sum(1.0 if ord(ch) > 0x2E80 else 0.55 for ch in label)  # 한글·한자 같은 전각 글자는 1em
    return max(hang, math.ceil(size * (w + 0.25)))


def level_hangs(rows, size, sub):
    """수준별 내어쓰기 하나(PowerPoint 처럼 같은 목록 · 같은 수준의 글이 같은 x 에서 시작) - 그 수준 행(글머리 없음 제외)의 가장 넓은 번호 폭. render.js levelHangs 와 같다."""
    out = [b[2] for b in BULLET_LVL]
    for _t, lvl, _a, num in rows:
        if not (num and num.get("kind") in ("none", "off")):
            out[lvl] = max(out[lvl], num_hang(num["label"], sub if lvl else size, BULLET_LVL[lvl][2]) if num else BULLET_LVL[lvl][2])
    return out


# ---------- 글머리 종류(marker · subMarker) - 기호 또는 번호 매기기 (render.js markerNum 과 같은 규칙) ----------
NUM_STYLES = {  # 번호 매기기 종류 → PPTX a:buAutoNum type(None 이면 글자 그대로 buChar)
    "1.": "arabicPeriod", "1)": "arabicParenR", "(1)": "arabicParenBoth", "a.": "alphaLcPeriod", "a)": "alphaLcParenR",
    "A.": "alphaUcPeriod", "A)": "alphaUcParenR", "①": "circleNumDbPlain", "가.": None,
    "i.": "romanLcPeriod", "i)": "romanLcParenR", "I.": "romanUcPeriod", "I)": "romanUcParenR",
}
KOR_NUM = "가나다라마바사아자차카타파하"


def num_label(style, n):
    """번호 매기기 종류와 순번 n(1부터) → 표시 글자. 모르는 종류면 None."""
    if style not in NUM_STYLES:
        return None
    if style == "①":
        return chr(0x2460 + n - 1) if 1 <= n <= 20 else f"({n})"
    if style == "가.":
        return (KOR_NUM[n - 1] if 1 <= n <= len(KOR_NUM) else str(n)) + "."
    if style in ("i.", "i)", "I.", "I)"):
        return (roman_of(n) if style[0] == "I" else roman_of(n).lower()) + style[1]
    a = chr(96 + n) if 1 <= n <= 26 else str(n)
    return {"1.": f"{n}.", "1)": f"{n})", "(1)": f"({n})", "a.": f"{a}.", "a)": f"{a})", "A.": f"{a.upper()}.", "A)": f"{a.upper()})"}[style]


def marker_num(style, lvl, n):
    """요소의 marker(수준 0)/subMarker(수준 1) 설정 → 그 행의 번호·기호 {label, scheme, start, kind} 또는 None(기본 ●/–).
    번호 종류(NUM_STYLES)는 순번 n 으로 번호를 매기고(kind=auto), "none" 은 글머리 없음, 그 밖의 글자는 기호(kind=symbol)."""
    if not style or style == ("●" if lvl == 0 else "–"):
        return None
    if style in NUM_STYLES:
        return {"label": num_label(style, n), "scheme": NUM_STYLES[style], "start": n, "kind": "auto"}
    if style == "none":
        return {"label": "", "scheme": None, "start": 0, "kind": "none"}
    return {"label": str(style), "scheme": None, "start": 0, "kind": "symbol"}


# 글머리 수준(0~4 = 5단계)별 기본 글머리 · 글 시작(marL) · 글머리 폭(hang) px - PowerPoint 기본(• – • – ») 꼴. 0 · 1 단계는 전과 같다(render.js BULLET_LVL 과 같다).
# 2단계 이상은 하위(subSize · subColor)와 같은 크기 · 색, 글머리 종류는 기본 기호(subMarker 는 1단계만)
BULLET_LVL = [("●", 28, 28), ("–", 48, 20), ("●", 72, 20), ("–", 96, 20), ("»", 120, 20)]
_JS_FLOAT = re.compile(r"\s*([+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?)")
_JS_INT = re.compile(r"\s*([+-]?\d+)")


def _js_float(v):
    """JS parseFloat 과 같은 뜻 - 숫자 또는 숫자로 시작하는 글 → float, 아니면 None(참·거짓은 숫자가 아님)"""
    if isinstance(v, bool) or v is None:
        return None
    if isinstance(v, (int, float)):
        return float(v) if math.isfinite(v) else None
    m = _JS_FLOAT.match(str(v))
    return float(m.group(1)) if m else None


def _js_int(v):
    """JS parseInt(v, 10) 과 같은 뜻 - 숫자는 소수점 아래를 버리고, 글은 앞의 정수, 아니면 None"""
    if isinstance(v, bool) or v is None:
        return None
    if isinstance(v, (int, float)):
        return int(v) if math.isfinite(v) else None
    m = _JS_INT.match(str(v))
    return int(m.group(1)) if m else None


def para_spec(el):
    """문단 서식(요소 단위) → {before, after, marL, first} px (render.js paraSpec 과 같은 규칙 - check_parity).
    spaceBefore · spaceAfter = 문단 앞 · 뒤 간격(PPTX a:spcBef · a:spcAft) · indentLeft = 왼쪽 들여쓰기(marL) · indentFirst = 첫 줄(양수 들여쓰기 · 음수 내어쓰기 - indent, marL 보다 왼쪽으로는 못 감).
    숫자가 아니거나 음수인 간격 · 들여쓰기는 0 - 0 이면 아무것도 쓰지 않는다(새 필드가 없는 덱은 PPTX 그대로)."""
    def n(k):
        f = _js_float(el.get(k))
        return math.floor(f * 100 + 0.5) / 100 if f is not None else 0.0  # JS Math.round(n * 100) / 100
    before, after, marl = max(0.0, n("spaceBefore")), max(0.0, n("spaceAfter")), max(0.0, n("indentLeft"))
    return {"before": before, "after": after, "marL": marl, "first": max(-marl, n("indentFirst"))}


# ---------- 글머리(bullets) → 행 (render.js bulletRows 와 같은 규칙) ----------
def bullet_rows(el):
    """bullets → [[글자, 수준, 뒤 간격 px, 번호]]. gap(항목 사이)·subGap(하위 사이).
    번호 = 글 앞의 "1. " 같은 번호·기호를 자동 감지한 {label, scheme, start[, kind]}(글자에서는 뗀다), 없으면 요소의 marker/subMarker(글머리 종류 - 기호·번호 매기기·none)에서,
    그것도 없으면 None(기본 ●/–). autoNum: false 면 감지하지 않는다.
    spread 가 참이면 균등 간격 - 행 높이(줄 수 = 줄바꿈 수 + 1, 자동 줄바꿈은 세지 않음)를 뺀 나머지를 행 사이에 고르게 나눠
    상자 높이를 채운다(원본 PPT 의 "세로 고르게" 글상자를 옮길 때). 마지막 행 뒤는 0."""
    gap, sub_gap = el.get("gap", 14), el.get("subGap", 6)
    auto = el.get("autoNum", True) is not False
    marker, sub_marker = el.get("marker"), el.get("subMarker")
    rows = []
    cnt = [0] * len(BULLET_LVL)  # 수준별 순번(번호 매기기용) - 하위는 상위 항목마다 다시 1부터
    st = _js_int(el.get("start"))
    off = st - 1 if st is not None and st > 1 else 0  # 번호 시작 값(start - 항목 수준의 번호 매기기만 · 기본 1)

    def row(text, lvl, roman, nob=False):
        nonlocal off
        cnt[lvl] += 1
        for k in range(lvl + 1, len(cnt)):
            cnt[k] = 0
        if nob:  # 항목 {bullet: false} = 글머리 없음 · 뒤 번호는 1부터 다시(PowerPoint buNone 끊김 - start 도 더하지 않는다) - render.js 와 같다
            cnt[lvl] = 0
            if not lvl:
                off = 0
            return [text, lvl, 0, {"label": "", "scheme": None, "start": 0, "kind": "off"}]  # kind off - 글은 목록 왼쪽 끝(marL 0 · indent 0 · render.js 와 같다)
        num = bullet_num(text, roman) if auto else None  # 글 앞에 적은 번호·기호가 먼저
        if num:
            text = num.pop("rest")
        elif lvl <= 1:
            num = marker_num(marker if lvl == 0 else sub_marker, lvl, cnt[lvl] + (0 if lvl else off))  # 요소에 고른 글머리 종류(subMarker 는 1단계만)
        return [text, lvl, 0, num]

    def walk(items, lvl):  # items = 문자열 또는 {text, sub:[…]} - sub 의 항목도 {text, sub} 면 한 단계 더(4 단계 아래는 4 단계로)
        roman = roman_ctx([it.get("text") if isinstance(it, dict) else it for it in items or []])  # 이 목록(형제 항목)의 로마 번호 꼴
        for it in items or []:
            if lvl == 0 and isinstance(it, str):
                it = {"text": it}
            obj = lvl == 0 or isinstance(it, dict)
            rows.append(row(it.get("text", "") if obj else it, lvl, roman, obj and it.get("bullet") is False))
            if obj and it.get("sub"):
                walk(it["sub"], min(lvl + 1, len(BULLET_LVL) - 1))

    walk(el.get("items", []), 0)
    for i, r in enumerate(rows):  # 뒤 간격 - 다음 행이 하위면 subGap, 아니면(마지막 포함) gap
        r[2] = sub_gap if i < len(rows) - 1 and rows[i + 1][1] > 0 else gap
    if el.get("spread") and len(rows) > 1:
        size, sub, lh = float(el.get("size", 20)), float(el.get("subSize", 17)), float(el.get("lineHeight", 1.55))
        pt, _, pb, _ = pad_of(el)
        used = sum((sub if lvl else size) * lh * (str(t).count("\n") + 1) for t, lvl, _, _ in rows) + para_spec(el)["before"] * max(0, len(rows) - 1)  # 첫 문단 앞 간격은 PowerPoint 가 그리지 않는다
        g = max(0.0, (float(el["h"]) - pt - pb - used) / (len(rows) - 1))
        for i, r in enumerate(rows):
            r[2] = g if i < len(rows) - 1 else 0
    return rows


def load_deck(deck_id):
    return json.loads((DECKS / f"{deck_id}.json").read_text(encoding="utf-8"))


def safe_id(deck_id):
    return bool(re.fullmatch(r"[A-Za-z0-9_-]{1,64}", deck_id or ""))


# ---------- 실행계획(plan) 강조: [[글자]] = warn, [[ok:글자]] = ok ----------
# 표시는 글자 폭을 바꾸지 않는다(배경색·글자색·굵게만). 표시 기호 자체는 폭을 차지하지 않으므로
# 원문 정렬을 유지하려면 [[ ]] 를 뺀 글자가 원문과 같게 쓴다.
_PLAN = re.compile(r"\[\[(?:(warn|ok):)?(.+?)\]\]")
HL_ROLE = {"warn": ("primary-container", "primary"), "ok": ("lab-container", "lab")}


def plan_runs(line):
    out, pos = [], 0
    for m in _PLAN.finditer(line):
        if m.start() > pos:
            out.append((line[pos:m.start()], None))
        out.append((m.group(2), m.group(1) or "warn"))
        pos = m.end()
    if pos < len(line):
        out.append((line[pos:], None))
    return out


# ---------- 표(table · plan-table) → 셀 격자 (render.js 의 tableGrid 와 같은 규칙) ----------
CELL_PADX = 14
_NUM = re.compile(r"^[\s*+\-]?[\d,.\s%:]*\d[\d,.\s%KMG]*$")


def row_heights(el, n):
    """행 높이(px) - rowH(행별 비율, colW 처럼)를 h 에 맞춰 나눈다. 없으면 고르게, 모자란 행은 준 값의 평균,
    0 이하·숫자 아님이 있으면 무시(render.js rowHeights 와 같은 규칙)."""
    N = max(1, n)
    raw = el.get("rowH")
    try:
        r = [float(v) for v in raw] if isinstance(raw, list) else []
    except (TypeError, ValueError):
        r = []
    if not r or any(not v > 0 for v in r):
        return [el["h"] / N] * n
    avg = sum(r) / len(r)
    r = (r + [avg] * n)[:n]
    tot = sum(r)
    return [el["h"] * v / tot for v in r]


def shape_text_rect(shape, w, h):
    """도형(shape 요소)의 글 영역 [l, t, r, b] - render.js SHAPES[*].rect 와 같은 식(PowerPoint 프리셋의 글 상자)."""
    ss = min(w, h)
    R = {
        "triangle": lambda: [w / 4, h / 2, 3 * w / 4, h], "rtTriangle": lambda: [w / 12, h / 2, 7 * w / 12, 11 * h / 12],
        "diamond": lambda: [w / 4, h / 4, 3 * w / 4, 3 * h / 4], "parallelogram": lambda: [ss / 8, 0, w - ss / 8, h], "trapezoid": lambda: [ss / 8, 0, w - ss / 8, h],
        "pentagon": lambda: [0.191 * w, 0.382 * h, 0.809 * w, h], "hexagon": lambda: [ss / 8, 0, w - ss / 8, h],
        "octagon": lambda: [ss * 0.29289 / 2, ss * 0.29289 / 2, w - ss * 0.29289 / 2, h - ss * 0.29289 / 2],
        "rightArrow": lambda: [0, h / 4, w - ss / 4, 3 * h / 4], "leftArrow": lambda: [ss / 4, h / 4, w, 3 * h / 4],
        "upArrow": lambda: [w / 4, ss / 4, 3 * w / 4, h], "downArrow": lambda: [w / 4, 0, 3 * w / 4, h - ss / 4],
        "leftRightArrow": lambda: [ss / 4, h / 4, w - ss / 4, 3 * h / 4],
        "chevron": lambda: [min(ss / 2, w / 2), 0, w - min(ss / 2, w / 2) / 2, h], "homePlate": lambda: [0, 0, w - min(ss / 2, w) / 2, h],
        "star5": lambda: [0.318 * w, 0.382 * h, 0.682 * w, 0.764 * h], "plus": lambda: [ss / 4, ss / 4, w - ss / 4, h - ss / 4],
        "callout": lambda: [0, 0, w, h], "roundCallout": lambda: [ss / 6 * 0.29, ss / 6 * 0.29, w - ss / 6 * 0.29, h - ss / 6 * 0.29],
        "can": lambda: [0, ss / 4, w, h - ss / 8], "cube": lambda: [0, ss / 4, w - ss / 4, h],
        # 순서도 4종(0.22.23) - ECMA-376 presetShapeDefinitions 의 textRect
        "flowChartProcess": lambda: [0, 0, w, h], "flowChartDecision": lambda: [w / 4, h / 4, 3 * w / 4, 3 * h / 4],
        "flowChartDocument": lambda: [0, 0, w, h * 17322 / 21600], "flowChartInputOutput": lambda: [w / 5, 0, 4 * w / 5, h],
    }
    if shape in PRESET_GEOM or shape in RECT_GEOM:
        g = PRESET_GEOM.get(shape) or RECT_GEOM[shape]
        val = geo_vars(g, w, h)
        return [val(k) for k in g["r"]]
    return R.get(shape, R["diamond"])()


# 프리셋 기하(도형 43종) - ECMA-376 presetShapeDefinitions 의 avLst(a) · gdLst(g) · rect(r) 를 그대로 - render.js PRESET_GEOM 과 같은 자료(경로는 화면만 쓴다).
#   이름 = PowerPoint prst(export_pptx 가 prstGeom 으로 그대로 쓰고 PowerPoint 가 그린다 · 여기는 도형 안 글 상자만 계산)
PRESET_GEOM = {"upDownArrow":{"a":[["adj1","val 50000"],["adj2","val 50000"]],"g":[["maxAdj2","*/ 50000 h ss"],["a1","pin 0 adj1 100000"],["a2","pin 0 adj2 maxAdj2"],["y2","*/ ss a2 100000"],["y3","+- b 0 y2"],["dx1","*/ w a1 200000"],["x1","+- hc 0 dx1"],["x2","+- hc dx1 0"],["dy1","*/ x1 y2 wd2"],["y1","+- y2 0 dy1"],["y4","+- y3 dy1 0"]],"r":["x1","y1","x2","y4"]},"bentArrow":{"a":[["adj1","val 25000"],["adj2","val 25000"],["adj3","val 25000"],["adj4","val 43750"]],"g":[["a2","pin 0 adj2 50000"],["maxAdj1","*/ a2 2 1"],["a1","pin 0 adj1 maxAdj1"],["a3","pin 0 adj3 50000"],["th","*/ ss a1 100000"],["aw2","*/ ss a2 100000"],["th2","*/ th 1 2"],["dh2","+- aw2 0 th2"],["ah","*/ ss a3 100000"],["bw","+- r 0 ah"],["bh","+- b 0 dh2"],["bs","min bw bh"],["maxAdj4","*/ 100000 bs ss"],["a4","pin 0 adj4 maxAdj4"],["bd","*/ ss a4 100000"],["bd3","+- bd 0 th"],["bd2","max bd3 0"],["x3","+- th bd2 0"],["x4","+- r 0 ah"],["y3","+- dh2 th 0"],["y4","+- y3 dh2 0"],["y5","+- dh2 bd 0"],["y6","+- y3 bd2 0"]],"r":["l","t","r","b"]},"uturnArrow":{"a":[["adj1","val 25000"],["adj2","val 25000"],["adj3","val 25000"],["adj4","val 43750"],["adj5","val 75000"]],"g":[["a2","pin 0 adj2 25000"],["maxAdj1","*/ a2 2 1"],["a1","pin 0 adj1 maxAdj1"],["q2","*/ a1 ss h"],["q3","+- 100000 0 q2"],["maxAdj3","*/ q3 h ss"],["a3","pin 0 adj3 maxAdj3"],["q1","+- a3 a1 0"],["minAdj5","*/ q1 ss h"],["a5","pin minAdj5 adj5 100000"],["th","*/ ss a1 100000"],["aw2","*/ ss a2 100000"],["th2","*/ th 1 2"],["dh2","+- aw2 0 th2"],["y5","*/ h a5 100000"],["ah","*/ ss a3 100000"],["y4","+- y5 0 ah"],["x9","+- r 0 dh2"],["bw","*/ x9 1 2"],["bs","min bw y4"],["maxAdj4","*/ bs 100000 ss"],["a4","pin 0 adj4 maxAdj4"],["bd","*/ ss a4 100000"],["bd3","+- bd 0 th"],["bd2","max bd3 0"],["x3","+- th bd2 0"],["x8","+- r 0 aw2"],["x6","+- x8 0 aw2"],["x7","+- x6 dh2 0"],["x4","+- x9 0 bd"],["x5","+- x7 0 bd2"],["cx","+/ th x7 2"]],"r":["l","t","r","b"]},"stripedRightArrow":{"a":[["adj1","val 50000"],["adj2","val 50000"]],"g":[["maxAdj2","*/ 84375 w ss"],["a1","pin 0 adj1 100000"],["a2","pin 0 adj2 maxAdj2"],["x4","*/ ss 5 32"],["dx5","*/ ss a2 100000"],["x5","+- r 0 dx5"],["dy1","*/ h a1 200000"],["y1","+- vc 0 dy1"],["y2","+- vc dy1 0"],["dx6","*/ dy1 dx5 hd2"],["x6","+- r 0 dx6"]],"r":["x4","y1","x6","y2"]},"notchedRightArrow":{"a":[["adj1","val 50000"],["adj2","val 50000"]],"g":[["maxAdj2","*/ 100000 w ss"],["a1","pin 0 adj1 100000"],["a2","pin 0 adj2 maxAdj2"],["dx2","*/ ss a2 100000"],["x2","+- r 0 dx2"],["dy1","*/ h a1 200000"],["y1","+- vc 0 dy1"],["y2","+- vc dy1 0"],["x1","*/ dy1 dx2 hd2"],["x3","+- r 0 x1"]],"r":["x1","y1","x3","y2"]},"rightArrowCallout":{"a":[["adj1","val 25000"],["adj2","val 25000"],["adj3","val 25000"],["adj4","val 64977"]],"g":[["maxAdj2","*/ 50000 h ss"],["a2","pin 0 adj2 maxAdj2"],["maxAdj1","*/ a2 2 1"],["a1","pin 0 adj1 maxAdj1"],["maxAdj3","*/ 100000 w ss"],["a3","pin 0 adj3 maxAdj3"],["q2","*/ a3 ss w"],["maxAdj4","+- 100000 0 q2"],["a4","pin 0 adj4 maxAdj4"],["dy1","*/ ss a2 100000"],["dy2","*/ ss a1 200000"],["y1","+- vc 0 dy1"],["y2","+- vc 0 dy2"],["y3","+- vc dy2 0"],["y4","+- vc dy1 0"],["dx3","*/ ss a3 100000"],["x3","+- r 0 dx3"],["x2","*/ w a4 100000"],["x1","*/ x2 1 2"]],"r":["l","t","x2","b"]},"flowChartTerminator":{"a":[],"g":[["il","*/ w 1018 21600"],["ir","*/ w 20582 21600"],["it","*/ h 3163 21600"],["ib","*/ h 18437 21600"]],"r":["il","it","ir","ib"]},"flowChartMultidocument":{"a":[],"g":[["y2","*/ h 3675 21600"],["y8","*/ h 20782 21600"],["x3","*/ w 9298 21600"],["x4","*/ w 12286 21600"],["x5","*/ w 18595 21600"]],"r":["l","y2","x5","y8"]},"flowChartPredefinedProcess":{"a":[],"g":[["x2","*/ w 7 8"]],"r":["wd8","t","x2","b"]},"flowChartManualInput":{"a":[],"g":[],"r":["l","hd5","r","b"]},"flowChartPreparation":{"a":[],"g":[["x2","*/ w 4 5"]],"r":["wd5","t","x2","b"]},"flowChartConnector":{"a":[],"g":[["idx","cos wd2 2700000"],["idy","sin hd2 2700000"],["il","+- hc 0 idx"],["ir","+- hc idx 0"],["it","+- vc 0 idy"],["ib","+- vc idy 0"]],"r":["il","it","ir","ib"]},"flowChartOffpageConnector":{"a":[],"g":[["y1","*/ h 4 5"]],"r":["l","t","r","y1"]},"flowChartOnlineStorage":{"a":[],"g":[["x2","*/ w 5 6"]],"r":["wd6","t","x2","b"]},"flowChartMagneticDisk":{"a":[],"g":[["y3","*/ h 5 6"]],"r":["l","hd3","r","y3"]},"flowChartDelay":{"a":[],"g":[["idx","cos wd2 2700000"],["idy","sin hd2 2700000"],["ir","+- hc idx 0"],["it","+- vc 0 idy"],["ib","+- vc idy 0"]],"r":["l","it","ir","ib"]},"flowChartMerge":{"a":[],"g":[["x2","*/ w 3 4"]],"r":["wd4","t","x2","vc"]},"flowChartCollate":{"a":[],"g":[["ir","*/ w 3 4"],["ib","*/ h 3 4"]],"r":["wd4","hd4","ir","ib"]},"wedgeEllipseCallout":{"a":[["adj1","val -20833"],["adj2","val 62500"]],"g":[["dxPos","*/ w adj1 100000"],["dyPos","*/ h adj2 100000"],["xPos","+- hc dxPos 0"],["yPos","+- vc dyPos 0"],["sdx","*/ dxPos h 1"],["sdy","*/ dyPos w 1"],["pang","at2 sdx sdy"],["stAng","+- pang 660000 0"],["enAng","+- pang 0 660000"],["dx1","cos wd2 stAng"],["dy1","sin hd2 stAng"],["x1","+- hc dx1 0"],["y1","+- vc dy1 0"],["dx2","cos wd2 enAng"],["dy2","sin hd2 enAng"],["x2","+- hc dx2 0"],["y2","+- vc dy2 0"],["stAng1","at2 dx1 dy1"],["enAng1","at2 dx2 dy2"],["swAng1","+- enAng1 0 stAng1"],["swAng2","+- swAng1 21600000 0"],["swAng","?: swAng1 swAng1 swAng2"],["idx","cos wd2 2700000"],["idy","sin hd2 2700000"],["il","+- hc 0 idx"],["ir","+- hc idx 0"],["it","+- vc 0 idy"],["ib","+- vc idy 0"]],"r":["il","it","ir","ib"]},"cloudCallout":{"a":[["adj1","val -20833"],["adj2","val 62500"]],"g":[["dxPos","*/ w adj1 100000"],["dyPos","*/ h adj2 100000"],["xPos","+- hc dxPos 0"],["yPos","+- vc dyPos 0"],["ht","cat2 hd2 dxPos dyPos"],["wt","sat2 wd2 dxPos dyPos"],["g2","cat2 wd2 ht wt"],["g3","sat2 hd2 ht wt"],["g4","+- hc g2 0"],["g5","+- vc g3 0"],["g6","+- g4 0 xPos"],["g7","+- g5 0 yPos"],["g8","mod g6 g7 0"],["g9","*/ ss 6600 21600"],["g10","+- g8 0 g9"],["g11","*/ g10 1 3"],["g12","*/ ss 1800 21600"],["g13","+- g11 g12 0"],["g14","*/ g13 g6 g8"],["g15","*/ g13 g7 g8"],["g16","+- g14 xPos 0"],["g17","+- g15 yPos 0"],["g18","*/ ss 4800 21600"],["g19","*/ g11 2 1"],["g20","+- g18 g19 0"],["g21","*/ g20 g6 g8"],["g22","*/ g20 g7 g8"],["g23","+- g21 xPos 0"],["g24","+- g22 yPos 0"],["g25","*/ ss 1200 21600"],["g26","*/ ss 600 21600"],["x23","+- xPos g26 0"],["x24","+- g16 g25 0"],["x25","+- g23 g12 0"],["il","*/ w 2977 21600"],["it","*/ h 3262 21600"],["ir","*/ w 17087 21600"],["ib","*/ h 17337 21600"],["g27","*/ w 67 21600"],["g28","*/ h 21577 21600"],["g29","*/ w 21582 21600"],["g30","*/ h 1235 21600"],["pang","at2 dxPos dyPos"]],"r":["il","it","ir","ib"]},"borderCallout1":{"a":[["adj1","val 18750"],["adj2","val -8333"],["adj3","val 112500"],["adj4","val -38333"]],"g":[["y1","*/ h adj1 100000"],["x1","*/ w adj2 100000"],["y2","*/ h adj3 100000"],["x2","*/ w adj4 100000"]],"r":["l","t","r","b"]},"star4":{"a":[["adj","val 12500"]],"g":[["a","pin 0 adj 50000"],["iwd2","*/ wd2 a 50000"],["ihd2","*/ hd2 a 50000"],["sdx","cos iwd2 2700000"],["sdy","sin ihd2 2700000"],["sx1","+- hc 0 sdx"],["sx2","+- hc sdx 0"],["sy1","+- vc 0 sdy"],["sy2","+- vc sdy 0"],["yAdj","+- vc 0 ihd2"]],"r":["sx1","sy1","sx2","sy2"]},"star6":{"a":[["adj","val 28868"],["hf","val 115470"]],"g":[["a","pin 0 adj 50000"],["swd2","*/ wd2 hf 100000"],["dx1","cos swd2 1800000"],["x1","+- hc 0 dx1"],["x2","+- hc dx1 0"],["y2","+- vc hd4 0"],["iwd2","*/ swd2 a 50000"],["ihd2","*/ hd2 a 50000"],["sdx2","*/ iwd2 1 2"],["sx1","+- hc 0 iwd2"],["sx2","+- hc 0 sdx2"],["sx3","+- hc sdx2 0"],["sx4","+- hc iwd2 0"],["sdy1","sin ihd2 3600000"],["sy1","+- vc 0 sdy1"],["sy2","+- vc sdy1 0"],["yAdj","+- vc 0 ihd2"]],"r":["sx1","sy1","sx4","sy2"]},"star8":{"a":[["adj","val 37500"]],"g":[["a","pin 0 adj 50000"],["dx1","cos wd2 2700000"],["x1","+- hc 0 dx1"],["x2","+- hc dx1 0"],["dy1","sin hd2 2700000"],["y1","+- vc 0 dy1"],["y2","+- vc dy1 0"],["iwd2","*/ wd2 a 50000"],["ihd2","*/ hd2 a 50000"],["sdx1","*/ iwd2 92388 100000"],["sdx2","*/ iwd2 38268 100000"],["sdy1","*/ ihd2 92388 100000"],["sdy2","*/ ihd2 38268 100000"],["sx1","+- hc 0 sdx1"],["sx2","+- hc 0 sdx2"],["sx3","+- hc sdx2 0"],["sx4","+- hc sdx1 0"],["sy1","+- vc 0 sdy1"],["sy2","+- vc 0 sdy2"],["sy3","+- vc sdy2 0"],["sy4","+- vc sdy1 0"],["yAdj","+- vc 0 ihd2"]],"r":["sx1","sy1","sx4","sy4"]},"star16":{"a":[["adj","val 37500"]],"g":[["a","pin 0 adj 50000"],["dx1","*/ wd2 92388 100000"],["dx2","*/ wd2 70711 100000"],["dx3","*/ wd2 38268 100000"],["dy1","*/ hd2 92388 100000"],["dy2","*/ hd2 70711 100000"],["dy3","*/ hd2 38268 100000"],["x1","+- hc 0 dx1"],["x2","+- hc 0 dx2"],["x3","+- hc 0 dx3"],["x4","+- hc dx3 0"],["x5","+- hc dx2 0"],["x6","+- hc dx1 0"],["y1","+- vc 0 dy1"],["y2","+- vc 0 dy2"],["y3","+- vc 0 dy3"],["y4","+- vc dy3 0"],["y5","+- vc dy2 0"],["y6","+- vc dy1 0"],["iwd2","*/ wd2 a 50000"],["ihd2","*/ hd2 a 50000"],["sdx1","*/ iwd2 98079 100000"],["sdx2","*/ iwd2 83147 100000"],["sdx3","*/ iwd2 55557 100000"],["sdx4","*/ iwd2 19509 100000"],["sdy1","*/ ihd2 98079 100000"],["sdy2","*/ ihd2 83147 100000"],["sdy3","*/ ihd2 55557 100000"],["sdy4","*/ ihd2 19509 100000"],["sx1","+- hc 0 sdx1"],["sx2","+- hc 0 sdx2"],["sx3","+- hc 0 sdx3"],["sx4","+- hc 0 sdx4"],["sx5","+- hc sdx4 0"],["sx6","+- hc sdx3 0"],["sx7","+- hc sdx2 0"],["sx8","+- hc sdx1 0"],["sy1","+- vc 0 sdy1"],["sy2","+- vc 0 sdy2"],["sy3","+- vc 0 sdy3"],["sy4","+- vc 0 sdy4"],["sy5","+- vc sdy4 0"],["sy6","+- vc sdy3 0"],["sy7","+- vc sdy2 0"],["sy8","+- vc sdy1 0"],["idx","cos iwd2 2700000"],["idy","sin ihd2 2700000"],["il","+- hc 0 idx"],["it","+- vc 0 idy"],["ir","+- hc idx 0"],["ib","+- vc idy 0"],["yAdj","+- vc 0 ihd2"]],"r":["il","it","ir","ib"]},"irregularSeal1":{"a":[],"g":[["x5","*/ w 4627 21600"],["x12","*/ w 8485 21600"],["x21","*/ w 16702 21600"],["x24","*/ w 14522 21600"],["y3","*/ h 6320 21600"],["y6","*/ h 8615 21600"],["y9","*/ h 13937 21600"],["y18","*/ h 13290 21600"]],"r":["x5","y3","x21","y9"]},"ribbon2":{"a":[["adj1","val 16667"],["adj2","val 50000"]],"g":[["a1","pin 0 adj1 33333"],["a2","pin 25000 adj2 75000"],["x10","+- r 0 wd8"],["dx2","*/ w a2 200000"],["x2","+- hc 0 dx2"],["x9","+- hc dx2 0"],["x3","+- x2 wd32 0"],["x8","+- x9 0 wd32"],["x5","+- x2 wd8 0"],["x6","+- x9 0 wd8"],["x4","+- x5 0 wd32"],["x7","+- x6 wd32 0"],["dy1","*/ h a1 200000"],["y1","+- b 0 dy1"],["dy2","*/ h a1 100000"],["y2","+- b 0 dy2"],["y4","+- t dy2 0"],["y3","+/ y4 b 2"],["hR","*/ h a1 400000"],["y6","+- b 0 hR"],["y7","+- y1 0 hR"]],"r":["x2","t","x9","y2"]},"wave":{"a":[["adj1","val 12500"],["adj2","val 0"]],"g":[["a1","pin 0 adj1 20000"],["a2","pin -10000 adj2 10000"],["y1","*/ h a1 100000"],["dy2","*/ y1 10 3"],["y2","+- y1 0 dy2"],["y3","+- y1 dy2 0"],["y4","+- b 0 y1"],["y5","+- y4 0 dy2"],["y6","+- y4 dy2 0"],["dx1","*/ w a2 100000"],["of2","*/ w a2 50000"],["x1","abs dx1"],["dx2","?: of2 0 of2"],["x2","+- l 0 dx2"],["dx5","?: of2 of2 0"],["x5","+- r 0 dx5"],["dx3","+/ dx2 x5 3"],["x3","+- x2 dx3 0"],["x4","+/ x3 x5 2"],["x6","+- l dx5 0"],["x10","+- r dx2 0"],["x7","+- x6 dx3 0"],["x8","+/ x7 x10 2"],["x9","+- r 0 x1"],["xAdj","+- hc dx1 0"],["xAdj2","+- hc 0 dx1"],["il","max x2 x6"],["ir","min x5 x10"],["it","*/ h a1 50000"],["ib","+- b 0 it"]],"r":["il","it","ir","ib"]},"frame":{"a":[["adj1","val 12500"]],"g":[["a1","pin 0 adj1 50000"],["x1","*/ ss a1 100000"],["x4","+- r 0 x1"],["y4","+- b 0 x1"]],"r":["x1","x1","x4","y4"]},"donut":{"a":[["adj","val 25000"]],"g":[["a","pin 0 adj 50000"],["dr","*/ ss a 100000"],["iwd2","+- wd2 0 dr"],["ihd2","+- hd2 0 dr"],["idx","cos wd2 2700000"],["idy","sin hd2 2700000"],["il","+- hc 0 idx"],["ir","+- hc idx 0"],["it","+- vc 0 idy"],["ib","+- vc idy 0"]],"r":["il","it","ir","ib"]},"noSmoking":{"a":[["adj","val 18750"]],"g":[["a","pin 0 adj 50000"],["dr","*/ ss a 100000"],["iwd2","+- wd2 0 dr"],["ihd2","+- hd2 0 dr"],["ang","at2 w h"],["ct","cos ihd2 ang"],["st","sin iwd2 ang"],["m","mod ct st 0"],["n","*/ iwd2 ihd2 m"],["drd2","*/ dr 1 2"],["dang","at2 n drd2"],["dang2","*/ dang 2 1"],["swAng","+- -10800000 dang2 0"],["t3","at2 w h"],["stAng1","+- t3 0 dang"],["stAng2","+- stAng1 0 cd2"],["ct1","cos ihd2 stAng1"],["st1","sin iwd2 stAng1"],["m1","mod ct1 st1 0"],["n1","*/ iwd2 ihd2 m1"],["dx1","cos n1 stAng1"],["dy1","sin n1 stAng1"],["x1","+- hc dx1 0"],["y1","+- vc dy1 0"],["x2","+- hc 0 dx1"],["y2","+- vc 0 dy1"],["idx","cos wd2 2700000"],["idy","sin hd2 2700000"],["il","+- hc 0 idx"],["ir","+- hc idx 0"],["it","+- vc 0 idy"],["ib","+- vc idy 0"]],"r":["il","it","ir","ib"]},"heart":{"a":[],"g":[["dx1","*/ w 49 48"],["dx2","*/ w 10 48"],["x1","+- hc 0 dx1"],["x2","+- hc 0 dx2"],["x3","+- hc dx2 0"],["x4","+- hc dx1 0"],["y1","+- t 0 hd3"],["il","*/ w 1 6"],["ir","*/ w 5 6"],["ib","*/ h 2 3"]],"r":["il","hd4","ir","ib"]},"lightningBolt":{"a":[],"g":[["x1","*/ w 5022 21600"],["x3","*/ w 8472 21600"],["x4","*/ w 8757 21600"],["x5","*/ w 10012 21600"],["x8","*/ w 12860 21600"],["x9","*/ w 13917 21600"],["x11","*/ w 16577 21600"],["y1","*/ h 3890 21600"],["y2","*/ h 6080 21600"],["y4","*/ h 7437 21600"],["y6","*/ h 9705 21600"],["y7","*/ h 12007 21600"],["y10","*/ h 14277 21600"],["y11","*/ h 14915 21600"]],"r":["x4","y4","x9","y10"]},"moon":{"a":[["adj","val 50000"]],"g":[["a","pin 0 adj 87500"],["g0","*/ ss a 100000"],["g0w","*/ g0 w ss"],["g1","+- ss 0 g0"],["g2","*/ g0 g0 g1"],["g3","*/ ss ss g1"],["g4","*/ g3 2 1"],["g5","+- g4 0 g2"],["g6","+- g5 0 g0"],["g6w","*/ g6 w ss"],["g7","*/ g5 1 2"],["g8","+- g7 0 g0"],["dy1","*/ g8 hd2 ss"],["g10h","+- vc 0 dy1"],["g11h","+- vc dy1 0"],["g12","*/ g0 9598 32768"],["g12w","*/ g12 w ss"],["g13","+- ss 0 g12"],["q1","*/ ss ss 1"],["q2","*/ g13 g13 1"],["q3","+- q1 0 q2"],["q4","sqrt q3"],["dy4","*/ q4 hd2 ss"],["g15h","+- vc 0 dy4"],["g16h","+- vc dy4 0"],["g17w","+- g6w 0 g0w"],["g18w","*/ g17w 1 2"],["dx2p","+- g0w g18w w"],["dx2","*/ dx2p -1 1"],["dy2","*/ hd2 -1 1"],["stAng1","at2 dx2 dy2"],["enAngp1","at2 dx2 hd2"],["enAng1","+- enAngp1 0 21600000"],["swAng1","+- enAng1 0 stAng1"]],"r":["g12w","g15h","g0w","g16h"]},"cloud":{"a":[],"g":[["il","*/ w 2977 21600"],["it","*/ h 3262 21600"],["ir","*/ w 17087 21600"],["ib","*/ h 17337 21600"],["g27","*/ w 67 21600"],["g28","*/ h 21577 21600"],["g29","*/ w 21582 21600"],["g30","*/ h 1235 21600"]],"r":["il","it","ir","ib"]},"arc":{"a":[["adj1","val 16200000"],["adj2","val 0"]],"g":[["stAng","pin 0 adj1 21599999"],["enAng","pin 0 adj2 21599999"],["sw11","+- enAng 0 stAng"],["sw12","+- sw11 21600000 0"],["swAng","?: sw11 sw11 sw12"],["wt1","sin wd2 stAng"],["ht1","cos hd2 stAng"],["dx1","cat2 wd2 ht1 wt1"],["dy1","sat2 hd2 ht1 wt1"],["wt2","sin wd2 enAng"],["ht2","cos hd2 enAng"],["dx2","cat2 wd2 ht2 wt2"],["dy2","sat2 hd2 ht2 wt2"],["x1","+- hc dx1 0"],["y1","+- vc dy1 0"],["x2","+- hc dx2 0"],["y2","+- vc dy2 0"],["sw0","+- 21600000 0 stAng"],["da1","+- swAng 0 sw0"],["g1","max x1 x2"],["ir","?: da1 r g1"],["sw1","+- cd4 0 stAng"],["sw2","+- 27000000 0 stAng"],["sw3","?: sw1 sw1 sw2"],["da2","+- swAng 0 sw3"],["g5","max y1 y2"],["ib","?: da2 b g5"],["sw4","+- cd2 0 stAng"],["sw5","+- 32400000 0 stAng"],["sw6","?: sw4 sw4 sw5"],["da3","+- swAng 0 sw6"],["g9","min x1 x2"],["il","?: da3 l g9"],["sw7","+- 3cd4 0 stAng"],["sw8","+- 37800000 0 stAng"],["sw9","?: sw7 sw7 sw8"],["da4","+- swAng 0 sw9"],["g13","min y1 y2"],["it","?: da4 t g13"],["cang1","+- stAng 0 cd4"],["cang2","+- enAng cd4 0"],["cang3","+/ cang1 cang2 2"]],"r":["il","it","ir","ib"]},"pie":{"a":[["adj1","val 0"],["adj2","val 16200000"]],"g":[["stAng","pin 0 adj1 21599999"],["enAng","pin 0 adj2 21599999"],["sw1","+- enAng 0 stAng"],["sw2","+- sw1 21600000 0"],["swAng","?: sw1 sw1 sw2"],["wt1","sin wd2 stAng"],["ht1","cos hd2 stAng"],["dx1","cat2 wd2 ht1 wt1"],["dy1","sat2 hd2 ht1 wt1"],["x1","+- hc dx1 0"],["y1","+- vc dy1 0"],["wt2","sin wd2 enAng"],["ht2","cos hd2 enAng"],["dx2","cat2 wd2 ht2 wt2"],["dy2","sat2 hd2 ht2 wt2"],["x2","+- hc dx2 0"],["y2","+- vc dy2 0"],["idx","cos wd2 2700000"],["idy","sin hd2 2700000"],["il","+- hc 0 idx"],["ir","+- hc idx 0"],["it","+- vc 0 idy"],["ib","+- vc idy 0"]],"r":["il","it","ir","ib"]},"chord":{"a":[["adj1","val 2700000"],["adj2","val 16200000"]],"g":[["stAng","pin 0 adj1 21599999"],["enAng","pin 0 adj2 21599999"],["sw1","+- enAng 0 stAng"],["sw2","+- sw1 21600000 0"],["swAng","?: sw1 sw1 sw2"],["wt1","sin wd2 stAng"],["ht1","cos hd2 stAng"],["dx1","cat2 wd2 ht1 wt1"],["dy1","sat2 hd2 ht1 wt1"],["wt2","sin wd2 enAng"],["ht2","cos hd2 enAng"],["dx2","cat2 wd2 ht2 wt2"],["dy2","sat2 hd2 ht2 wt2"],["x1","+- hc dx1 0"],["y1","+- vc dy1 0"],["x2","+- hc dx2 0"],["y2","+- vc dy2 0"],["x3","+/ x1 x2 2"],["y3","+/ y1 y2 2"],["midAng0","*/ swAng 1 2"],["midAng","+- stAng midAng0 cd2"],["idx","cos wd2 2700000"],["idy","sin hd2 2700000"],["il","+- hc 0 idx"],["ir","+- hc idx 0"],["it","+- vc 0 idy"],["ib","+- vc idy 0"]],"r":["il","it","ir","ib"]},"mathPlus":{"a":[["adj1","val 23520"]],"g":[["a1","pin 0 adj1 73490"],["dx1","*/ w 73490 200000"],["dy1","*/ h 73490 200000"],["dx2","*/ ss a1 200000"],["x1","+- hc 0 dx1"],["x2","+- hc 0 dx2"],["x3","+- hc dx2 0"],["x4","+- hc dx1 0"],["y1","+- vc 0 dy1"],["y2","+- vc 0 dx2"],["y3","+- vc dx2 0"],["y4","+- vc dy1 0"]],"r":["x1","y2","x4","y3"]},"mathMinus":{"a":[["adj1","val 23520"]],"g":[["a1","pin 0 adj1 100000"],["dy1","*/ h a1 200000"],["dx1","*/ w 73490 200000"],["y1","+- vc 0 dy1"],["y2","+- vc dy1 0"],["x1","+- hc 0 dx1"],["x2","+- hc dx1 0"]],"r":["x1","y1","x2","y2"]},"mathMultiply":{"a":[["adj1","val 23520"]],"g":[["a1","pin 0 adj1 51965"],["th","*/ ss a1 100000"],["a","at2 w h"],["sa","sin 1 a"],["ca","cos 1 a"],["ta","tan 1 a"],["dl","mod w h 0"],["rw","*/ dl 51965 100000"],["lM","+- dl 0 rw"],["xM","*/ ca lM 2"],["yM","*/ sa lM 2"],["dxAM","*/ sa th 2"],["dyAM","*/ ca th 2"],["xA","+- xM 0 dxAM"],["yA","+- yM dyAM 0"],["xB","+- xM dxAM 0"],["yB","+- yM 0 dyAM"],["xBC","+- hc 0 xB"],["yBC","*/ xBC ta 1"],["yC","+- yBC yB 0"],["xD","+- r 0 xB"],["xE","+- r 0 xA"],["yFE","+- vc 0 yA"],["xFE","*/ yFE 1 ta"],["xF","+- xE 0 xFE"],["xL","+- xA xFE 0"],["yG","+- b 0 yA"],["yH","+- b 0 yB"],["yI","+- b 0 yC"],["xC2","+- r 0 xM"],["yC3","+- b 0 yM"]],"r":["xA","yB","xE","yH"]},"mathDivide":{"a":[["adj1","val 23520"],["adj2","val 5880"],["adj3","val 11760"]],"g":[["a1","pin 1000 adj1 36745"],["ma1","+- 0 0 a1"],["ma3h","+/ 73490 ma1 4"],["ma3w","*/ 36745 w h"],["maxAdj3","min ma3h ma3w"],["a3","pin 1000 adj3 maxAdj3"],["m4a3","*/ -4 a3 1"],["maxAdj2","+- 73490 m4a3 a1"],["a2","pin 0 adj2 maxAdj2"],["dy1","*/ h a1 200000"],["yg","*/ h a2 100000"],["rad","*/ h a3 100000"],["dx1","*/ w 73490 200000"],["y3","+- vc 0 dy1"],["y4","+- vc dy1 0"],["a","+- yg rad 0"],["y2","+- y3 0 a"],["y1","+- y2 0 rad"],["y5","+- b 0 y1"],["x1","+- hc 0 dx1"],["x3","+- hc dx1 0"],["x2","+- hc 0 rad"]],"r":["x1","y3","x3","y4"]},"mathEqual":{"a":[["adj1","val 23520"],["adj2","val 11760"]],"g":[["a1","pin 0 adj1 36745"],["2a1","*/ a1 2 1"],["mAdj2","+- 100000 0 2a1"],["a2","pin 0 adj2 mAdj2"],["dy1","*/ h a1 100000"],["dy2","*/ h a2 200000"],["dx1","*/ w 73490 200000"],["y2","+- vc 0 dy2"],["y3","+- vc dy2 0"],["y1","+- y2 0 dy1"],["y4","+- y3 dy1 0"],["x1","+- hc 0 dx1"],["x2","+- hc dx1 0"],["yC1","+/ y1 y2 2"],["yC2","+/ y3 y4 2"]],"r":["x1","y1","x2","y4"]}}
# 옛 도형 9종의 글 상자 = PowerPoint 프리셋 rect 식(render.js RECT_GEOM 과 같은 자료 - 모양은 그대로 · 화면 · check_layout 만 쓴다)
RECT_GEOM = {"rtTriangle":{"a":[],"g":[["it","*/ h 7 12"],["ir","*/ w 7 12"],["ib","*/ h 11 12"]],"r":["wd12","it","ir","ib"]},"parallelogram":{"a":[["adj","val 25000"]],"g":[["maxAdj","*/ 100000 w ss"],["a","pin 0 adj maxAdj"],["x1","*/ ss a 200000"],["x2","*/ ss a 100000"],["x6","+- r 0 x1"],["x5","+- r 0 x2"],["x3","*/ x5 1 2"],["x4","+- r 0 x3"],["il","*/ wd2 a maxAdj"],["q1","*/ 5 a maxAdj"],["q2","+/ 1 q1 12"],["il","*/ q2 w 1"],["it","*/ q2 h 1"],["ir","+- r 0 il"],["ib","+- b 0 it"],["q3","*/ h hc x2"],["y1","pin 0 q3 h"],["y2","+- b 0 y1"]],"r":["il","it","ir","ib"]},"trapezoid":{"a":[["adj","val 25000"]],"g":[["maxAdj","*/ 50000 w ss"],["a","pin 0 adj maxAdj"],["x1","*/ ss a 200000"],["x2","*/ ss a 100000"],["x3","+- r 0 x2"],["x4","+- r 0 x1"],["il","*/ wd3 a maxAdj"],["it","*/ hd3 a maxAdj"],["ir","+- r 0 il"]],"r":["il","it","ir","b"]},"pentagon":{"a":[["hf","val 105146"],["vf","val 110557"]],"g":[["swd2","*/ wd2 hf 100000"],["shd2","*/ hd2 vf 100000"],["svc","*/ vc  vf 100000"],["dx1","cos swd2 1080000"],["dx2","cos swd2 18360000"],["dy1","sin shd2 1080000"],["dy2","sin shd2 18360000"],["x1","+- hc 0 dx1"],["x2","+- hc 0 dx2"],["x3","+- hc dx2 0"],["x4","+- hc dx1 0"],["y1","+- svc 0 dy1"],["y2","+- svc 0 dy2"],["it","*/ y1 dx2 dx1"]],"r":["x2","it","x3","y2"]},"hexagon":{"a":[["adj","val 25000"],["vf","val 115470"]],"g":[["maxAdj","*/ 50000 w ss"],["a","pin 0 adj maxAdj"],["shd2","*/ hd2 vf 100000"],["x1","*/ ss a 100000"],["x2","+- r 0 x1"],["dy1","sin shd2 3600000"],["y1","+- vc 0 dy1"],["y2","+- vc dy1 0"],["q1","*/ maxAdj -1 2"],["q2","+- a q1 0"],["q3","?: q2 4 2"],["q4","?: q2 3 2"],["q5","?: q2 q1 0"],["q6","+/ a q5 q1"],["q7","*/ q6 q4 -1"],["q8","+- q3 q7 0"],["il","*/ w q8 24"],["it","*/ h q8 24"],["ir","+- r 0 il"],["ib","+- b 0 it"]],"r":["il","it","ir","ib"]},"chevron":{"a":[["adj","val 50000"]],"g":[["maxAdj","*/ 100000 w ss"],["a","pin 0 adj maxAdj"],["x1","*/ ss a 100000"],["x2","+- r 0 x1"],["x3","*/ x2 1 2"],["dx","+- x2 0 x1"],["il","?: dx x1 l"],["ir","?: dx x2 r"]],"r":["il","t","ir","b"]},"star5":{"a":[["adj","val 19098"],["hf","val 105146"],["vf","val 110557"]],"g":[["a","pin 0 adj 50000"],["swd2","*/ wd2 hf 100000"],["shd2","*/ hd2 vf 100000"],["svc","*/ vc  vf 100000"],["dx1","cos swd2 1080000"],["dx2","cos swd2 18360000"],["dy1","sin shd2 1080000"],["dy2","sin shd2 18360000"],["x1","+- hc 0 dx1"],["x2","+- hc 0 dx2"],["x3","+- hc dx2 0"],["x4","+- hc dx1 0"],["y1","+- svc 0 dy1"],["y2","+- svc 0 dy2"],["iwd2","*/ swd2 a 50000"],["ihd2","*/ shd2 a 50000"],["sdx1","cos iwd2 20520000"],["sdx2","cos iwd2 3240000"],["sdy1","sin ihd2 3240000"],["sdy2","sin ihd2 20520000"],["sx1","+- hc 0 sdx1"],["sx2","+- hc 0 sdx2"],["sx3","+- hc sdx2 0"],["sx4","+- hc sdx1 0"],["sy1","+- svc 0 sdy1"],["sy2","+- svc 0 sdy2"],["sy3","+- svc ihd2 0"],["yAdj","+- svc 0 ihd2"]],"r":["sx1","sy1","sx4","sy3"]},"plus":{"a":[["adj","val 25000"]],"g":[["a","pin 0 adj 50000"],["x1","*/ ss a 100000"],["x2","+- r 0 x1"],["y2","+- b 0 x1"],["d","+- w 0 h"],["il","?: d l x1"],["ir","?: d r x2"],["it","?: d x1 t"],["ib","?: d y2 b"]],"r":["il","it","ir","ib"]},"roundCallout":{"a":[["adj1","val -20833"],["adj2","val 62500"],["adj3","val 16667"]],"g":[["dxPos","*/ w adj1 100000"],["dyPos","*/ h adj2 100000"],["xPos","+- hc dxPos 0"],["yPos","+- vc dyPos 0"],["dq","*/ dxPos h w"],["ady","abs dyPos"],["adq","abs dq"],["dz","+- ady 0 adq"],["xg1","?: dxPos 7 2"],["xg2","?: dxPos 10 5"],["x1","*/ w xg1 12"],["x2","*/ w xg2 12"],["yg1","?: dyPos 7 2"],["yg2","?: dyPos 10 5"],["y1","*/ h yg1 12"],["y2","*/ h yg2 12"],["t1","?: dxPos l xPos"],["xl","?: dz l t1"],["t2","?: dyPos x1 xPos"],["xt","?: dz t2 x1"],["t3","?: dxPos xPos r"],["xr","?: dz r t3"],["t4","?: dyPos xPos x1"],["xb","?: dz t4 x1"],["t5","?: dxPos y1 yPos"],["yl","?: dz y1 t5"],["t6","?: dyPos t yPos"],["yt","?: dz t6 t"],["t7","?: dxPos yPos y1"],["yr","?: dz y1 t7"],["t8","?: dyPos yPos b"],["yb","?: dz t8 b"],["u1","*/ ss adj3 100000"],["u2","+- r 0 u1"],["v2","+- b 0 u1"],["il","*/ u1 29289 100000"],["ir","+- r 0 il"],["ib","+- b 0 il"]],"r":["il","il","ir","ib"]}}
_GEO_ANG = math.pi / 10800000  # 각 단위 = 1/60000 도
_FMLA = {
    "val": lambda x, y, z: x, "*/": lambda x, y, z: x * y / z, "+-": lambda x, y, z: x + y - z, "+/": lambda x, y, z: (x + y) / z, "?:": lambda x, y, z: y if x > 0 else z,
    "abs": lambda x, y, z: abs(x), "at2": lambda x, y, z: math.atan2(y, x) / _GEO_ANG, "cat2": lambda x, y, z: x * math.cos(math.atan2(z, y)),
    "sat2": lambda x, y, z: x * math.sin(math.atan2(z, y)), "cos": lambda x, y, z: x * math.cos(y * _GEO_ANG), "sin": lambda x, y, z: x * math.sin(y * _GEO_ANG),
    "tan": lambda x, y, z: x * math.tan(y * _GEO_ANG), "max": lambda x, y, z: max(x, y), "min": lambda x, y, z: min(x, y), "mod": lambda x, y, z: math.sqrt(x * x + y * y + z * z),
    "pin": lambda x, y, z: x if y < x else z if y > z else y, "sqrt": lambda x, y, z: math.sqrt(x),
}
_GEO_DIV = re.compile(r"^(w|h|ss)d(\d+)$")


def geo_vars(d, w, h):
    """프리셋 안내식을 계산한 값 찾기 함수(이름 · 수 글 → 수) - render.js geoVars 와 같다."""
    v = {"w": w, "h": h, "ss": min(w, h), "ls": max(w, h), "l": 0, "t": 0, "r": w, "b": h, "hc": w / 2, "vc": h / 2, "cd2": 10800000, "cd4": 5400000, "cd8": 2700000,
         "3cd4": 16200000, "3cd8": 8100000, "5cd8": 13500000, "7cd8": 18900000}

    def val(x):
        if isinstance(x, (int, float)):
            return x
        if x in v:
            return v[x]
        m = _GEO_DIV.match(x)
        return v[m.group(1)] / int(m.group(2)) if m else float(x)
    for n, f in d["a"] + d["g"]:
        op, *s = f.split()
        a = [val(t) for t in s] + [0, 0]
        v[n] = _FMLA[op](a[0], a[1], a[2])
    return val


def table_merges(el, nr, nc):
    """표 merge → (span{(r,c): (rows, cols)}, skip{(r,c)}) - 왼쪽 위 셀이 rows×cols 를 차지하고 나머지는 그리지 않는다. render.js tableMerges 와 같은 규칙."""
    span, skip = {}, set()
    for m in el.get("merge") or []:
        try:
            r, c, rs, cs = (int(v) for v in list(m)[:4])
        except (TypeError, ValueError):
            continue
        if r < 0 or c < 0 or r >= nr or c >= nc:
            continue
        rs, cs = max(1, min(rs, nr - r)), max(1, min(cs, nc - c))
        if rs == 1 and cs == 1:
            continue
        cells = {(r + i, c + j) for i in range(rs) for j in range(cs)}
        if any(k in skip or k in span for k in cells):
            continue  # 앞의 병합과 겹치면 무시
        span[(r, c)] = (rs, cs)
        skip |= cells - {(r, c)}
    return span, skip


def _tidx(v):
    """셀 좌표 - None·'*'·'' = 전체(줄 전체), 그 밖은 정수. 못 읽으면 False."""
    if v is None or v in ("*", ""):
        return None
    try:
        return int(v)
    except (TypeError, ValueError):
        return False


# 선 · 도형 테두리 모양(dash · strokeDash) - render.js LINE_DASHES 와 같은 이름 · 무늬(굵기 배수). PPTX prstDash 는 같은 이름(dash · dot 은 옛 값 그대로 dash · sysDot)
LINE_DASHES = {"solid": [], "dash": [4, 3], "dot": [1, 1], "sysDash": [3, 1], "sysDot": [1, 1], "dashDot": [4, 3, 1, 3], "lgDash": [8, 3], "lgDashDot": [8, 3, 1, 3],
               "lgDashDotDot": [8, 3, 1, 3, 1, 3]}
# 화살촉 종류 · 크기(a:headEnd · a:tailEnd type · w · len) - render.js ARROW_TYPES · ARROW_SIZES 와 같다(크기 = 굵기 배수 - 화면용)
ARROW_TYPES = ["none", "triangle", "arrow", "stealth", "diamond", "oval"]
ARROW_SIZES = {"sm": 2, "med": 3, "lg": 5}
LINE_ROUTES = ("elbow", "elbowV", "curved", "curvedV")  # 선 경로 - 꺾인 · 굽은 연결선(V = 세로 먼저 · 꺾임 50%) → bentConnector3 · curvedConnector3


def prst_dash(v):
    """덱 선 모양 → PPTX prstDash 값(None = 실선). dot = sysDot · 모르는 값 = dash(옛 규칙 그대로)."""
    if not v or v == "solid":
        return None
    return "sysDot" if v == "dot" else v if isinstance(v, str) and v in LINE_DASHES else "dash"


def arrow_of(el, end):
    """한 끝의 화살촉 {type, size} | None - arrowStart · arrowEnd 가 있으면 그것, 없으면 옛 head(삼각 · 크게). render.js arrowOf 와 같다."""
    o = el.get("arrowStart" if end == "start" else "arrowEnd")
    if isinstance(o, dict):
        return {"type": o["type"], "size": o.get("size") if o.get("size") in ARROW_SIZES else "med"} if o.get("type") in ARROW_TYPES and o.get("type") != "none" else None
    head = el.get("head", "end" if el.get("type") == "arrow" else "none")  # 옛 export style_line 과 같은 기본값
    return {"type": "triangle", "size": "lg"} if head in ("both", end) else None


def line_dash(v):
    """칸 선 종류(PG-134 ④) - "dash"(긴 점선) · "dot"(점선)만 살리고 그 밖(없음 · "solid" · 모르는 값)은 "" = 실선 (render.js lineDash 와 같다)"""
    return v if v in ("dash", "dot") else ""


def table_cell_styles(el, cells, nc):
    """셀별 채움·테두리(0.22.12) - render.js tableCellStyles 와 같은 규칙.
    cellFill: [[행, 열, 색], …] (행·열에 null/'*' = 그 줄 전체) → cells[r][c].fill
    gridLines: 참이면 모든 칸에 격자(rule 색 1px - 각 칸의 아래·오른쏙, 첫 행 위, 첫 열 왼쪽만 그려 겹치지 않게)
    borders: [[행, 열, 변(T·B·L·R 조합), 색?, 두께?, 종류?], …] → cells[r][c].bd = {변: [색, 두께, 종류?]} (gridLines 위에 덮어씀). bd 는 있을 때만 둔다.
    종류(여섯째 자리) = "dash"·"dot" 일 때만 셋째 자리로 붙인다 - 없거나 "solid" 면 옛 덱처럼 [색, 두께] 그대로."""
    nr = len(cells)
    for f in el.get("cellFill") or []:
        try:
            r, c, col = list(f)[:3]
        except (TypeError, ValueError):
            continue
        r, c = _tidx(r), _tidx(c)
        if r is False or c is False or not col:
            continue
        for i in range(nr):
            if r is not None and i != r:
                continue
            for j in range(nc):
                if c is None or j == c:
                    cells[i][j]["fill"] = col
    if el.get("banding"):  # 줄무늬 - 본문 둘째 행부터 한 줄 걸러 바탕(셀 채움이 없을 때만). 머리 행 뒤 첫 본문 행은 비움
        k = 0
        for i in range(nr):
            if cells[i] and cells[i][0].get("head"):
                continue
            if k % 2 == 1:
                for j in range(nc):
                    if not cells[i][j].get("fill"):
                        cells[i][j]["fill"] = el.get("bandFill") or "surface-container"
            k += 1
    rule = el.get("rule", "surface-container-high")
    bds = {}
    grid_only = set()  # 격자(gridLines)가 그은 변 (행, 열, 변) - 맞닿은 변 해소에서 표 기본 선으로 본다(resolve_edges)
    if el.get("gridLines"):
        for i in range(nr):
            for j in range(nc):
                d = {"B": [rule, 1], "R": [rule, 1]}
                if i == 0:
                    d["T"] = [rule, 1]
                if j == 0:
                    d["L"] = [rule, 1]
                own = cells[i][j].get("bd") or {}  # 칸 자신의 bd(표 객체)가 있는 변은 격자가 덮지 않는다(명시 값 > 격자 기본 선 · render.js 와 같다)
                d = {sd: v for sd, v in d.items() if not own.get(sd)}
                bds[(i, j)] = d
                grid_only |= {(i, j, sd) for sd in d}
    for b in el.get("borders") or []:
        try:
            b = list(b)
            r, c, sides = _tidx(b[0]), _tidx(b[1]), str(b[2] or "").upper()
            col = b[3] if len(b) > 3 and b[3] else rule
            w = float(b[4]) if len(b) > 4 and b[4] not in (None, "") else 1
            ds = line_dash(b[5]) if len(b) > 5 else ""
        except (TypeError, ValueError, IndexError):
            continue
        if r is False or c is False or not sides:
            continue
        for i in range(nr):
            if r is not None and i != r:
                continue
            for j in range(nc):
                if c is not None and j != c:
                    continue
                d = bds.setdefault((i, j), {})
                for sd in sides:
                    if sd in "TBLR":
                        d[sd] = [col, w, ds] if ds else [col, w]
                        grid_only.discard((i, j, sd))
    for (i, j), d in bds.items():
        if d:
            cells[i][j]["bd"] = {**(cells[i][j].get("bd") or {}), **d}
    return grid_only


def _edge_w(v):
    try:
        return float(v[1])
    except (TypeError, ValueError, IndexError):
        return 0.0


def resolve_edges(g, span):
    """맞닿은 변 해소(edge resolution) - render.js resolveEdges 와 같은 규칙. g = table_grid 결과, span = table_merges 의 span
    → E[행][열] = {"T","B","L","R": [색, 두께, 종류?] | None} (덮인 칸 포함 모든 바닥 칸).
    칸 한 변의 값 = 칸 bd(격자가 그은 변은 표 기본 선) · 없으면 기본(본문 행 아래 rule) · 합친 칸 바깥 변은 원점 칸의 값(안쪽 변은 제 값 그대로).
    맞닿은 변(위 칸 B ↔ 아래 칸 T · 왼쪽 칸 R ↔ 오른쪽 칸 L, 같은 합친 칸 안은 제외)마다 이긴 값 하나:
    ① 명시한 선(borders · 칸 bd)이 기본 선·없음을 이긴다 ② 둘 다 명시면 굵은 쪽 ③ 같으면 위·왼쪽 칸 - 이긴 값을 두 칸 모두에 쓴다
    (PowerPoint 는 둘이 다르면 위·왼쪽 것을 그린다). ④ 둘 다 기본·없음이면 두 칸 제 값 그대로(옛 결과와 같다)."""
    cells = g["cells"]
    nr, nc = len(cells), len(g["colW"])
    go = g.get("gridOnly") or set()
    area = [[(i, j, 1, 1) for j in range(nc)] for i in range(nr)]
    for (r, c), (rs, cs) in (span or {}).items():
        for i in range(r, r + rs):
            for j in range(c, c + cs):
                area[i][j] = (r, c, rs, cs)

    def own(i, j, s):
        v = (cells[i][j].get("bd") or {}).get(s)
        if v:
            return v, (i, j, s) not in go
        return ([g["rule"], 1] if s == "B" and not cells[i][j].get("head") else None), False
    E, X = [], []
    for i in range(nr):
        E.append([])
        X.append([])
        for j in range(nc):
            r, c, rs, cs = area[i][j]
            edge = {"T": i == r, "B": i == r + rs - 1, "L": j == c, "R": j == c + cs - 1}
            e, x = {}, {}
            for s in "TBLR":
                v, ex = own(r, c, s) if edge[s] else own(i, j, s)
                e[s], x[s] = v, edge[s] and ex
            E[i].append(e)
            X[i].append(x)

    def win(i1, j1, s1, i2, j2, s2):
        if area[i1][j1][:2] == area[i2][j2][:2]:
            return  # 같은 합친 칸 안
        a, b, ax, bx = E[i1][j1][s1], E[i2][j2][s2], X[i1][j1][s1], X[i2][j2][s2]
        if not ax and not bx:
            return
        w = (b if _edge_w(b) > _edge_w(a) else a) if ax and bx else (a if ax else b)
        E[i1][j1][s1] = E[i2][j2][s2] = w
        X[i1][j1][s1] = X[i2][j2][s2] = True
    for i in range(1, nr):
        for j in range(nc):
            win(i - 1, j, "B", i, j, "T")
    for i in range(nr):
        for j in range(1, nc):
            win(i, j - 1, "R", i, j, "L")
    return E


def table_edges(el, g=None):
    """표 → (g, span, skip, E) - 격자 · 병합 · 맞닿은 변 해소(render.js tableEdges 와 같다)"""
    g = g or table_grid(el)
    if el.get("type") == "plan-table":
        span, skip = {}, set()
    else:
        span, skip = table_merges({"merge": g["merge"]} if g.get("merge") is not None else el, len(g["cells"]), len(g["colW"]))
    return g, span, skip, resolve_edges(g, span)


TABLE_OBJ_CELL_KEYS = ("fill", "color", "bold", "italic", "align", "valign", "font", "face", "size", "pad", "bd")  # 셀 객체가 가질 수 있는 서식 키(우선순위 셀 > 행 > 열 > 표)


def _num(v, dflt):
    try:
        x = float(v)
        return x if x > 0 else dflt
    except (TypeError, ValueError):
        return dflt


def table_obj_grid(el):
    """표 객체(table-obj) → table_grid 와 같은 격자(render.js tableObjGrid 와 같은 규칙).
    rows: [{h, header, 서식…, cells: [문자열 | {v, 서식…, span: [행수, 열수]}]}] (행이 배열이면 cells 로 본다)
    cols: [{w, font, align, 서식…}] · style: {headFill, headColor, rule, gridLines, size, font, color, header}
    셀 > 행 > 열 > style > 기본. 병합은 셀 span 으로(격자의 merge 로 돌려준다). cellFill·borders 덧씌우기도 받는다."""
    st = el.get("style") or {}
    rows = [r if isinstance(r, dict) else {"cells": list(r)} for r in (el.get("rows") or [])]
    cols = [c if isinstance(c, dict) else {"w": c} for c in (el.get("cols") or [])]
    nc = max([len(cols)] + [len(r.get("cells") or []) for r in rows] + [1])
    cols = (cols + [{}] * nc)[:nc]
    ratios = [_num(c.get("w", 1), 1) for c in cols]
    tot = sum(ratios) or 1
    colW = [el["w"] * r / tot for r in ratios]
    rowH = row_heights({"h": el["h"], "rowH": [_num(r.get("h", 1), 1) for r in rows]}, len(rows)) if rows else []
    head_fill, head_color = st.get("headFill", "surface-container-high"), st.get("headColor", "on-surface")
    base_font, base_color = st.get("font"), st.get("color", "on-surface")
    cells, merge = [], []
    for i, r in enumerate(rows):
        rc = (list(r.get("cells") or []) + [""] * nc)[:nc]
        hd = bool(r.get("header")) if "header" in r else (i == 0 and st.get("header", True) is not False)
        row = []
        for j in range(nc):
            c = rc[j] if isinstance(rc[j], dict) else {"v": rc[j]}
            col = cols[j]

            def pick(k, dflt):
                for src in (c, r, col):
                    if src.get(k) is not None:
                        return src[k]
                return dflt
            font = pick("font", None)
            face = next((f for f in (font_face(src.get("face")) for src in (c, r, col, st, el)) if f), "")
            cell = {"text": "" if c.get("v") is None else str(c.get("v")), "fill": pick("fill", head_fill if hd else None),
                    "color": pick("color", head_color if hd else base_color), "bold": bool(pick("bold", hd)),
                    "align": pick("align", "left"), "font": "body" if (hd and font is None) else font_role(font if font is not None else base_font), "head": hd}
            if face:
                cell["face"] = face
            for k in ("italic", "size", "valign", "pad", "bd"):
                v = pick(k, None)
                if v is not None:
                    cell[k] = dict(v) if k == "bd" and isinstance(v, dict) else v
            row.append(cell)
            sp = c.get("span")
            if isinstance(sp, (list, tuple)) and len(sp) == 2:
                try:
                    rs, cs = int(sp[0]), int(sp[1])
                    if rs > 1 or cs > 1:
                        merge.append([i, j, rs, cs])
                except (TypeError, ValueError):
                    pass
        cells.append(row)
    rule = st.get("rule", el.get("rule", "surface-container-high"))
    grid_only = table_cell_styles({"cellFill": el.get("cellFill"), "borders": el.get("borders"), "gridLines": st.get("gridLines", el.get("gridLines")), "rule": rule,
                                   "banding": st.get("banding", el.get("banding")), "bandFill": st.get("bandFill", el.get("bandFill"))}, cells, nc)
    return {"x": el["x"], "y": el["y"], "tw": el["w"], "colW": colW, "rowH": rowH, "cells": cells, "rule": rule,
            "size": st.get("size", 16), "callouts": [], "merge": merge, "gridOnly": grid_only}


def table_to_obj(el):
    """렌더 표(table) → 표 객체(table-obj). 머리·열 글꼴·열 정렬·행 높이·셀 채움·테두리·병합을 객체 구조로 옮긴다(글은 그대로). render.js tableToObj 와 같다."""
    rows = el.get("rows") or []
    nc = max([len(r) for r in rows] + [1])
    fonts, aligns = list(el.get("colFont") or []), list(el.get("align") or [])
    colw = list(el.get("colW") or [])
    cols = []
    for j in range(nc):
        c = {"w": _num(colw[j], 1) if j < len(colw) else 1}
        if j < len(fonts) and fonts[j]:
            c["font"] = font_role(fonts[j])
        if j < len(aligns) and aligns[j]:
            c["align"] = aligns[j]
        cols.append(c)
    rowh = list(el.get("rowH") or [])
    header = el.get("header", True)
    fills = {}
    for f in el.get("cellFill") or []:
        try:
            r, c, col = list(f)[:3]
        except (TypeError, ValueError):
            continue
        r, c = _tidx(r), _tidx(c)
        if r is False or c is False or not col:
            continue
        for i in range(len(rows)):
            if r is not None and i != r:
                continue
            for j in range(nc):
                if c is None or j == c:
                    fills[(i, j)] = col
    spans = {(int(m[0]), int(m[1])): [int(m[2]), int(m[3])] for m in (el.get("merge") or []) if isinstance(m, (list, tuple)) and len(m) >= 4}
    out_rows = []
    for i, r in enumerate(rows):
        cells = []
        for j in range(nc):
            v = str(r[j]) if j < len(r) else ""
            o = {}
            if (i, j) in fills:
                o["fill"] = fills[(i, j)]
            if (i, j) in spans:
                o["span"] = spans[(i, j)]
            cells.append({"v": v, **o} if o else v)
        ro = {"cells": cells}
        if i == 0 and header:
            ro["header"] = True
            if any(fonts):
                ro["font"] = "body"  # 렌더 표의 머리 행은 항상 본문 글꼴
        if i < len(rowh):
            ro["h"] = _num(rowh[i], 1)
        out_rows.append(ro)
    style = {k: el[k] for k in ("headFill", "headColor", "rule", "gridLines", "size", "font", "face", "color") if el.get(k) is not None}
    if not header:
        style["header"] = False
    new = {k: v for k, v in el.items() if k not in ("rows", "colW", "rowH", "colFont", "align", "merge", "cellFill", "header", "headFill", "headColor", "rule", "gridLines", "size", "font", "face", "color")}
    new.update({"type": "table-obj", "cols": cols, "rows": out_rows, "style": style})
    if el.get("borders"):
        new["borders"] = el["borders"]
    return new


def obj_to_table(el):
    """표 객체 → 렌더 표. 글·열 폭·열 글꼴·열 정렬·행 높이·머리·style·셀 채움·span 은 옮기고, 셀·행 단위 글자 서식(색·굵게·크기·세로·여백·기울임)은 버린다.
    돌려주는 값: (새 요소, 버린 서식 키 목록)."""
    g = table_obj_grid(el)
    rows = [r if isinstance(r, dict) else {"cells": list(r)} for r in (el.get("rows") or [])]
    cols = [c if isinstance(c, dict) else {"w": c} for c in (el.get("cols") or [])]
    nc = len(g["colW"])
    st = el.get("style") or {}
    out = {k: v for k, v in el.items() if k not in ("rows", "cols", "style")}
    out["type"] = "table"
    out["rows"] = [["" if not isinstance(c, dict) and c is None else (str(c.get("v", "") if isinstance(c, dict) else c)) for c in ((list(r.get("cells") or []) + [""] * nc)[:nc])] for r in rows]
    out["colW"] = [_num(c.get("w", 1), 1) for c in (cols + [{}] * nc)[:nc]]
    if any(c.get("font") for c in cols):
        out["colFont"] = [font_role(c.get("font")) if c.get("font") else "" for c in (cols + [{}] * nc)[:nc]]
    if any(c.get("align") for c in cols):
        out["align"] = [c.get("align") or "" for c in (cols + [{}] * nc)[:nc]]
    if any(r.get("h") is not None for r in rows):
        out["rowH"] = [_num(r.get("h", 1), 1) for r in rows]
    if rows and not (bool(rows[0].get("header")) if "header" in rows[0] else st.get("header", True) is not False):
        out["header"] = False
    for k in ("headFill", "headColor", "rule", "gridLines", "size", "font", "face", "color"):
        if st.get(k) is not None:
            out[k] = st[k]
    fills, merge, dropped = [], [], set()
    if any(c.get("face") is not None for c in cols[:nc]):
        dropped.add("face")
    for i, r in enumerate(rows):
        for k in TABLE_OBJ_CELL_KEYS:
            if r.get(k) is not None and k != "fill" and not (k == "font" and r.get("header") and r.get("font") == "body"):
                dropped.add(k)
        if r.get("fill") is not None:
            fills.append([i, None, r["fill"]])
        for j, c in enumerate((list(r.get("cells") or []) + [""] * nc)[:nc]):
            if not isinstance(c, dict):
                continue
            if c.get("fill") is not None:
                fills.append([i, j, c["fill"]])
            if isinstance(c.get("span"), (list, tuple)) and len(c["span"]) == 2:
                merge.append([i, j, int(c["span"][0]), int(c["span"][1])])
            for k in TABLE_OBJ_CELL_KEYS:
                if k not in ("fill", "bd") and c.get(k) is not None:
                    dropped.add(k)
            if c.get("bd"):
                dropped.add("bd")
    if fills or el.get("cellFill"):
        out["cellFill"] = list(el.get("cellFill") or []) + fills
    if merge:
        out["merge"] = merge
    return out, sorted(dropped)


def table_grid(el):
    """반환: {x, y, tw, colW(px), rowH(px), cells[r][c]{text,fill,color,bold,align,font,head,bd?}, rule, callouts[], merge?}"""
    if el.get("type") == "table-obj":
        return table_obj_grid(el)
    is_plan = el.get("type") == "plan-table"
    if is_plan:
        cols = el.get("columns", [])
        body = el.get("rows", [])
        n = len(body) + 1
        has_note = any(r.get("note") for r in body)
        cw = el.get("calloutW", 0) if has_note else 0
        tw = el["w"] - (cw + 24 if cw else 0)
    else:
        rows = el.get("rows", [])
        cols = rows[0] if rows else []
        n = len(rows)
        tw, cw = el["w"], 0
    nc = max(1, len(cols))
    ratios = el.get("colW") or [1] * nc
    ratios = (list(ratios) + [1] * nc)[:nc]
    tot = sum(ratios) or 1
    colW = [tw * r / tot for r in ratios]
    rowH = row_heights(el, n)
    even = all(v == rowH[0] for v in rowH)

    def row_top(k):
        return rowH[0] * k if even else sum(rowH[:k])
    header = el.get("header", True) if not is_plan else True
    head_fill, head_color = el.get("headFill", "surface-container-high"), el.get("headColor", "on-surface")
    # 본문 셀 글꼴 = colFont[열](비어 있으면 el.font, 둘 다 없으면 body) - 값은 body·heading·mono("code" 도 mono). 머리 행은 항상 본문
    fonts = el.get("colFont") or []
    def_font = font_role(el.get("font"))
    face = font_face(el.get("face"))
    aligns = el.get("align") or []
    cells = []
    if is_plan:
        op = el.get("opCol", 1)
        auto = []
        for j in range(nc):
            vals = [str((r.get("cells") or [])[j]) if j < len(r.get("cells") or []) else "" for r in body]
            auto.append("right" if j != op and any(v.strip() for v in vals) and all((not v.strip()) or _NUM.match(v) for v in vals) else "left")
        cells.append([{"text": str(c), "fill": head_fill, "color": head_color, "bold": True, "font": "body",
                       "align": aligns[j] if j < len(aligns) and aligns[j] else auto[j], "head": True} for j, c in enumerate(cols)])
        for r in body:
            rc = list(r.get("cells") or []) + [""] * nc
            hl = {int(k): v for k, v in (r.get("hl") or {}).items()}
            row = []
            for j in range(nc):
                t = str(rc[j])
                if j == op:
                    t = "  " * int(r.get("depth", 0)) + t
                role = hl.get(j)
                fill, color = HL_ROLE.get(role, (None, el.get("color", "on-surface")))
                row.append({"text": t, "fill": fill, "color": color, "bold": bool(role), "font": "mono",
                            "align": aligns[j] if j < len(aligns) and aligns[j] else auto[j], "head": False})
            cells.append(row)
    else:
        for i, r in enumerate(el.get("rows", [])):
            rc = list(r) + [""] * nc
            hd = header and i == 0
            cells.append([{"text": str(rc[j]), "fill": head_fill if hd else None,
                           "color": head_color if hd else el.get("color", "on-surface"), "bold": hd,
                           "align": (aligns[j] if j < len(aligns) and aligns[j] else "left"),
                           "font": "body" if hd else font_role(fonts[j] if j < len(fonts) and fonts[j] else def_font), "head": hd,
                           **({"face": face} if face else {})}
                          for j in range(nc)])
    grid_only = table_cell_styles(el, cells, nc)
    callouts = []
    if is_plan and cw:
        size = el.get("size", 15)
        for i, r in enumerate(el.get("rows", [])):
            if not r.get("note"):
                continue
            roles = set((r.get("hl") or {}).values())
            role = "warn" if "warn" in roles else ("ok" if "ok" in roles else None)
            fill, color = HL_ROLE.get(role, ("surface-container", "on-surface-variant"))
            if role:
                color = f"on-{fill}" if f"on-{fill}" in tokens()["colors"] else color
            lines = str(r["note"]).count("\n") + 1
            bh = max(rowH[i + 1] - 8, lines * size * 1.5 + 12)
            cy = el["y"] + row_top(i + 1) + rowH[i + 1] / 2
            callouts.append({"row": i + 1, "text": r["note"], "fill": fill, "color": color,
                             "line": HL_ROLE[role][1] if role else "outline-variant",
                             "x": el["x"] + tw + 24, "y": cy - bh / 2, "w": cw, "h": bh, "cy": cy, "tx": el["x"] + tw})
    return {"x": el["x"], "y": el["y"], "tw": tw, "colW": colW, "rowH": rowH, "cells": cells,
            "rule": el.get("rule", "surface-container-high"), "size": el.get("size", 16), "callouts": callouts, "gridOnly": grid_only}
