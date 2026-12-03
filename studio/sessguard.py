# -*- coding: utf-8 -*-
"""웹 세션 가드 — 서버가 띄운 작업 공간 AI 세션(웹 세션) 안에서 부르면 안 되는 관리 명령을 막는다.

웹 세션은 답할 사람이 없는 채로 돌고, 작업 공간 실행기(`python nexa.py <도구>`)로 엔진 도구를 부른다.
실행기는 studio 의 스크립트를 이름으로 부르므로, 계정·배포·서비스·실행기 갱신 같은 관리 명령이 그대로 열려 있었다
(engine-request #33 조사 - docs/dev/session-hardening.md). 두 겹으로 막는다:

  1. 실행기(nexa.py)가 웹 세션이면 `agents/session_tools.json` 의 허용 목록에 있는 도구만 부른다(새 실행기).
  2. 관리 명령 스크립트가 스스로 거절한다(이 모듈 - 옛 실행기가 남은 작업 공간에서도 막힌다).

웹 세션인지는 서버가 세션 프로세스에 넣는 환경 변수로 안다(NEXA_SLIDE_SESSION=web:<에이전트> + NEXA_SLIDE_WORKSPACE).
엔진 개발 세션(engine:<에이전트>)과 사람이 터미널에서 부르는 것은 해당하지 않는다.
세션이 `.env`·실행기를 고쳐 이 변수를 바꾸지 못하게 하는 것은 권한 규칙(wsession.PROTECTED)과 실행기(웹 세션이면 .env 를 덮어쓰지 않음)가 맡는다.
"""
import json
import os
import sys
from pathlib import Path

TOOLS_FILE = Path(__file__).resolve().parent / "agents" / "session_tools.json"


def in_web_session(env=None):
    env = os.environ if env is None else env
    return str(env.get("NEXA_SLIDE_SESSION") or "").startswith("web:") and bool(env.get("NEXA_SLIDE_WORKSPACE"))


def allowed_tools():
    """웹 세션이 실행기로 부를 수 있는 도구 이름(service 는 'service <하위 명령>')."""
    return set(json.loads(TOOLS_FILE.read_text(encoding="utf-8"))["tools"])


def session_grant(grant, label=None):
    """이 작업 공간의 웹 세션에 그 권한(grants 의 이름)이 없으면 거절 이유, 있거나 세션이 없으면(터미널 사용자의 직접 실행) None.
    환경 변수가 아니라 **작업 공간 서버에 물어** 정한다(fetch_asset.web_block 과 같은 길 - .env·환경 변수로 바꿀 수 없게)."""
    import urllib.request
    from common import running_server
    why = f"이 웹 세션에는 '{label or grant}' 권한이 없다 - 관리자가 전역 설정에서 켜고 세션을 그 권한으로 다시 시작해야 한다"
    web = in_web_session()
    run = running_server()
    if not run:
        return why + "(작업 공간 서버에 확인하지 못함)" if web else None
    try:
        with urllib.request.urlopen(f"{run['url']}api/wsession", timeout=5) as r:
            info = json.loads(r.read().decode("utf-8"))
    except Exception:  # noqa: BLE001 - 응답 없음·형식 오류
        return why + "(작업 공간 서버에 확인하지 못함)" if web else None
    if (info.get("state") or "off") == "off":
        return why + "(세션이 꺼져 있다)" if web else None
    return None if grant in (info.get("grants") or []) else why


def refuse(tool, ok=False):
    """웹 세션 안이면 끝낸다(ok 가 참이면 그 호출은 허용 - 읽기 전용 하위 명령)."""
    if ok or not in_web_session():
        return
    sys.exit(f"{tool}: 웹 세션 안에서는 쓸 수 없다 - 관리 명령은 관리자가 터미널이나 시작 페이지에서 한다(필요하면 사용자에게 그렇게 알린다)")
