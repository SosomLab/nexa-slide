# nexa-slide — Claude 작업 안내

- 엔진 코드는 `studio/`, 문서는 `docs/`. 작업 공간(덱·내용·산출물)은 이 저장소 밖에 있고 `--workspace` 또는 `NEXA_SLIDE_WORKSPACE` 로 지정한다(`docs/configuration.md`).
- **렌더 규칙은 두 곳에 같이 있다**: `render.js`(편집기 HTML)와 `common.py`·`export_pptx.py`(PPTX). 한쪽을 고치면 다른 쪽도 고치고
  `python3 studio/check_parity.py -W example` 로 동일성을, PowerPoint 가 있으면 `compare.py` 로 픽셀 차이를 확인한다.
- 회귀 확인: 작업 공간의 덱을 고치기 전·후 `export_pptx.py --out` 결과의 슬라이드 XML 이 같아야 한다(기능 추가가 아니라면).
- 편집기 요청 처리(세션 연결)는 `docs/claude-session.md` 의 규약을 따른다 — `working` → 덱 수정 → `done` + `reply`.
- **엔진에 슬라이드 내용을 저장하지 않는다** - 작업 공간은 엔진 밖(기본 = OS 문서 폴더/NexaSlide/<제목>, 또는 사용자가 지정한 폴더·저장소). 서버는 작업 공간이 없거나 엔진 안이면 시작 페이지(허브)로 뜬다(`docs/home.md`).
- 회사·제품 로고 등 상표 파일을 이 저장소에 넣지 않는다(MIT 배포). 예제 로고는 `example/assets/brand/` 의 자리 표시 이미지뿐.
- **글꼴 파일(.ttf·.otf·.woff 등)을 이 저장소에 넣지 않는다** - 작업 공간 `fonts/` 에 두고, 회사 서체 같은 전용 글꼴 세트는 작업 공간 `nexa-slide.json` 의 `fontPresets` 에 정의한다(엔진 템플릿 `fontPresets` 에는 공개 글꼴만). `docs/fonts.md`.
- **개발 전에 항상 바깥 변경을 확인한다** - nexa-slide 는 다른 세션·사람·기기에서도 고쳐진다. 작업을 시작할 때와 main 에 병합하기 전에 매번
  `git fetch origin` → `git status`(작업 트리에 내가 만들지 않은 변경이 있는지) → `git log --oneline HEAD..origin/main`(원격 main 의 새 커밋)을 보고,
  새 커밋이 있으면 작업 브랜치에 먼저 `git merge origin/main` 으로 받은 뒤 개발한다. 고치려는 파일이 바깥에서 바뀌었으면 그 내용을 읽고 이어서 고친다(덮어쓰지 않는다).
  병합은 `git pull --ff-only origin main` 뒤 `--no-ff`, 충돌이 나면 양쪽 의도를 살려 풀고 시험을 다시 돌린다. 병합·push 뒤에는 작업 브랜치도
  `git merge --ff-only origin/main` 으로 main 에 맞춰 push 한다(그래야 다음 확인 때 `HEAD..origin/main` 에 바깥 변경만 보인다).
- **OS 임시 폴더는 `studio/tmpfiles.py` 로만** - `tmpfiles.temp_dir(prefix)`(with 블록) 또는 `process_dir(prefix)`(프로세스 끝에 지움). 직접 `mkdtemp` 금지, 연 파일은 닫고 끝낸다. `run_all.py` 의 누수 시험이 Temp 에 남긴 것을 잡는다(쌓이면 로그온이 느려진다 - `docs/dev/temp-files-design.md`).
- **Windows pyenv-win 주의**: `python`/`python3` 는 .bat 래퍼라 인자를 cmd 로 다시 해석한다 - 여러 줄 인자는 첫 줄에서 잘리고(`|| goto :error` 가 붙음) `< > | &` 는 리다이렉트가 되어 엉뚱한 파일(예: `10.0`)이 생긴다. `python -c` 여러 줄 금지(스크립트 파일로), 긴 본문은 `--body-file`/`--reply-file`, 그런 문자가 꼭 필요하면 `~/.pyenv/pyenv-win/versions/<판>/python.exe` 를 직접 부른다. 커밋 전 `git status` 로 낯선 파일을 확인한다.
  **표준 입력으로 스크립트를 넘기지 않는다**(`python3 - <<EOF` · `echo … | python` 금지 - 2026-12-13 사고): 래퍼를 거치면 대화형 REPL 로 뜨고, 콘솔이 없는 백그라운드에서는 3.14 REPL 이 같은 오류를 끝없이 찍어 출력 파일이 디스크를 채운다(11시간 · 88.8GB · C 드라이브 0). 스크립트는 파일로 쓰고 실제 `python.exe` 를 부른다. 인자 없는 `python` 도 띄우지 않는다. 파이썬이 있는지는 `ls ~/.pyenv/pyenv-win/versions/` 로 본다.
  **백그라운드 작업을 멈춘 뒤에는 자식이 남았는지 본다** - `TaskStop` 은 셸만 멈추고 래퍼가 띄운 `python.exe` 는 살아남을 수 있다. `tasklist` 로 확인하고, 남았으면(직접 끝낼 수 없으면) 사용자에게 PID 를 알린다. 서브에이전트에 맡길 때도 이 두 줄을 지시에 넣는다.
- 사용자 답변은 **항상 한국어** — 다른 세션·에이전트 메시지, 자동 알림, 영어 도구 출력에 이어 답할 때도, 짧은 답변도 예외 없음.
- 문서·주석·커밋 메시지는 한국어.
- **페이지 편집기(세 번째 문서 종류) 무인 개발**: 규칙 = `docs/dev/autodev.md`, 설계·결정·백로그·상태 = `docs/dev/page-editor/`(design · decisions · TODO · STATUS). 작업은 브랜치 `feat/page-editor`(worktree `.claude/worktrees/page-editor`)에서만, 한 사이클 = `/autodev`(연속은 `/loop /autodev`).
  결정이 필요하면 기다리지 않고 추천안으로 진행해 `decisions.md` 에 DP 로 남긴다. 배포(`engine_deploy`)·강제 push·삭제·완성 전인 새 기능의 숨김 해제(`RELEASED` 에 넣기)는 하지 않고 STATUS "결정 대기"에 적는다(페이지 문서는 이미 기본이 켬 - DR-P13 · 병합 뒤 운영 허브·작업 공간 서버 재시작은 개발 세션이 한다 - 사용자 허용 2026-11-28). 검증은 `studio/tests/verify.py --level quick|full` 의 요약만 본다.
- **모델이 바뀌어도 분담은 그대로**(사용자 지시 2026-12-13 · 전역 규칙 `~/.claude/CLAUDE.md` §1): 개발 세션이 Fable 로 돌아도 간단 수정 · 상태 점검 · 기록 · 시험 실행 · 조사는 협업 세션(`SendMessage`) 또는 `Agent(model: "opus")` 로 넘긴다. 서브에이전트는 `model` 을 안 주면 부모 모델을 이어받으니 항상 적고, 간단 작업에 `fork` 는 쓰지 않는다(늘 부모 모델).
- **일의 수준으로 모델을 고른다**(사용자 지시 2026-12-13 · 전역 §1): 복잡한 로직 개발 · 다각적 분석 = Fable / 일반 분석 · 요약 · 이미 알려진 구조에서 해법이 있는 설계 · 개발(기존 패턴 따르기 · 원인이 드러난 결함) = Opus. Opus 로 풀리지 않으면 멈추고 시도한 것 · 막힌 까닭 · Fable 로 할 범위를 적어 **사용자에게 Fable 승인을 청한다**(승인 전에 스스로 Fable 로 넘기지 않는다).
