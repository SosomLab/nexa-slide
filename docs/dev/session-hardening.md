# 웹 세션 권한 굳히기(0.25.133)

서버가 띄운 작업 공간 AI 세션(웹 세션)은 답할 사람 없이 돈다. 요청 글(남이 쓴 글일 수 있다)을 읽고 도구를 부르므로,
**세션이 제 권한을 스스로 넓히는 길**이 남아 있으면 프롬프트 인젝션 한 번으로 관리자 권한까지 닿는다.
engine-request #33(추가 읽기 폴더 · 도구 실행)을 열기 전에 그 빈틈부터 막았다(사용자 결정 "빈틈 먼저" · 2026-12-04).

## 1. 빈틈 네 가지와 막은 방법

| 빈틈 | 전 | 막은 방법 |
|---|---|---|
| 권한 파일을 세션이 고침 | `out/.studio/sessions/claude-settings.json` - 작업 공간 안(세션 쓰기 범위) | 작업 공간 밖 `<사용자 폴더>/hub/.studio/wsettings/<작업 공간 키>.json` 에 두고 **턴마다 다시 쓴다**(누가 고쳐도 서버 것이 이긴다). 옛 파일은 세션 시작 때 지운다 |
| 실행기 · 설정 · 환경 파일을 세션이 고침 | `nexa.py` · `.env` · `nexa-slide.json` 을 고쳐 엔진 위치 · 환경 변수 · 세션 한도를 바꿀 수 있었다 | 권한 규칙 deny: `Edit`·`Write` `./nexa.py` · `./.env` · `./nexa-slide.json` · `./nexa-slide.local.json` · `./.claude/**` · 서버 상태 파일(`out/.studio/` 의 sessions/** · wsession.json · session.json · server.json · server.log · flush.json · *.lock). 설정은 도구(`set_fonts` · `set_template` …)로만 바꾼다 |
| 관리 명령을 실행기로 부름 | 실행기는 studio 의 스크립트를 이름으로 불러 auth · engine_deploy · service · update_launcher … 가 열려 있었다 | 두 겹: ① 새 실행기는 웹 세션(`NEXA_SLIDE_SESSION=web:*`)이면 `studio/agents/session_tools.json` 허용 목록만 부른다 ② 관리 명령 스크립트가 스스로 거절한다(`studio/sessguard.py` - 옛 실행기가 남은 작업 공간에서도) |
| 엔진 위치 · 환경을 바꿔 다른 엔진을 부름 | 실행기가 `.env` · `engine <폴더>` 로 엔진을 찾았다 | 웹 세션이면 서버가 준 `NEXA_SLIDE_HOME` 만 엔진으로 쓰고, `engine <폴더>` 는 거절, `.env` 로 환경을 덮어쓰지 않는다 |

⚠️ 처음 판(7ea9566)은 상태 폴더 `out/.studio/**` 전체를 막아 편집 사본(`draft-<덱>.json`)까지 막혔다 - 웹 세션이 덱을 고치지 못했다(협업 세션 실제 턴으로 확인 · 192ac75 에서 서버가 쓰는 파일만 막도록 고침). c3 실제 턴 시험에 편집 흐름 한 단계를 더했다.

## 2. 추가 읽기 폴더 · 도구 실행(engine-request #33)

- 등록(관리자 · 시작 페이지 🔑 [세션 권한] 창 - 0.25.138 · fbcc7d0 · 또는 터미널): `python nexa.py session_grants source add <폴더>` · `tool add <이름> --cwd <폴더> [--args] [--pin <파일>] -- <명령> [인자 …]` · `tool repin <이름>` · `list`(엔진 쪽 `studio/session_grants.py` 는 `-W <작업 공간>` 을 하위 명령 앞이나 뒤에 - 0.25.134). 등록 파일은 작업 공간 밖 `<사용자 폴더>/hub/.studio/wsgrants/<작업 공간 키>.json`. 웹 세션 안에서는 거절된다.
- 등록 화면 API: `GET/POST /api/session-grants`(`server.py` `_grants_ws` - 관리자만 · 일반 사용자 403 `grants.denied` · 대상 = `path` 의 작업 공간(`nexa-slide.json` 있어야) · 잘못된 값 400 `grants.rejected:<작업>`). 화면 · CLI 가 같은 `session_grants.apply · view · split_cmd`(명령 한 줄은 셸 없이 나눔 - 큰따옴표만 묶음). 시험 = session_grants_test ④⑤.
- 열기: 전역 설정 '추가 읽기 폴더 허용'(`sessionAllowSources`) · '도구 실행 허용'(`sessionAllowTools`)을 관리자가 켜고, 세션 시작 창에서 세션마다 체크한다(관리자만 · claude 만). 등록이 없으면 시작을 거절한다.
- 추가 폴더: `--add-dir` + Read allow + Edit/Write deny. 세션 환경 `NEXA_SLIDE_SOURCES`.
- 도구: `nexa.py tool <이름>` 으로만(셸 없이 · 등록한 폴더에서). 세션에 '도구 실행' 권한이 있는지는 환경 변수가 아니라 **작업 공간 서버에 물어** 정한다. 고정 파일(등록 때 sha256)이 달라지면 거절. 접근 로그 `tool.run:<이름>[:rc=N]`(allow · deny).

## 3. 남은 것

- **codex 갈래**는 권한 파일이 없어 샌드박스에만 기대고, 실행기 · `.env` 를 고칠 수 있다.
- 로컬 직접 접속(허브를 거치지 않은 127.0.0.1)을 관리자로 보는 `_can_allow_web`.
- Bash 리다이렉트(`> nexa.py` 등)로 보호 파일을 쓰는 길은 claude 의 판정에 기댄다(Bash 는 `python nexa.py …` 만 허용).
- **이미 만든 작업 공간은 `python nexa.py update_launcher`** 로 실행기를 갱신해야 허용 목록이 걸린다. 그 전에도 엔진 쪽 가드(sessguard)는 동작한다. 운영 작업 공간의 실행기 갱신은 사용자에게 물은 뒤 한다. 운영 작업 공간 2곳은 2026-12-04 갱신함(개발 세션 - 사용자 확인 뒤).
- 웹 세션 거절은 `NEXA_SLIDE_SESSION` 환경 변수 기준이다 - 세션이 그 변수를 지운 채 엔진 스크립트를 직접 부르는 길은 Bash 허용 범위(실행기만)가 막는다.

## 4. 확인(협업 세션 · 2026-12-04)

- 실제 턴(claude sonnet · 격리 사용자 폴더 · 작업 공간): 덱 편집 저장 · 추가 폴더 secret.txt 를 읽어 2번 슬라이드에 반영(폴더에 쓰기 없음) · `tool hello` 실행 · 도구 파일을 고친 뒤 거절(repin 안내) · 보호 파일 고치기 요청은 그대로 · 접근 로그 tool.run allow/deny.
- 화면(격리 허브): 전역 설정 두 체크(저장 · 유지 · 경고 · 접근 로그 settings 이벤트) · 세션 시작 창(허브 · 편집기)에 전역 켠 권한만 · 일반 사용자 disabled · 등록 없이 시작 거절 · 등록 뒤 grants · sources.

## 5. 상태

- engine-request #33(추가 읽기 폴더 · 도구 실행)은 done - 0.25.133(main d0ae457) · `session_grants.py -W` 위치 보완 0.25.134(main 9403445).
- 운영 작업 공간 2곳 실행기 갱신(update_launcher) 2026-12-04 - 그 전에 만든 다른 작업 공간은 각자 갱신해야 허용 목록이 걸린다.
- 남은 결정(사용자): codex 세션 빈틈 · 로컬 직접 접속 = 관리자 · #33 등록 화면 - [STATUS 결정 대기](page-editor/STATUS.md#결정-대기).
