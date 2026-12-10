# 운영

아래 명령의 `-W <ws>` 는 `--workspace <작업 공간>` 의 줄임이다(실행기를 쓰면 생략).

## 작업 흐름

```bash
python3 studio/build_deck.py   -W <ws> ch00            # content/ch00.json → decks/ch00.json (덱이 있으면 멈춤)
python3 studio/build_deck.py   -W <ws> ch00 --force    # 덮어쓰기(기존 덱은 .history 백업)
python3 studio/build_deck.py   -W <ws> book [--chapters ch00 ch18]   # 통합본
python3 studio/export_pptx.py  -W <ws> ch00            # → out/ch00.pptx
python3 studio/export_xlsx.py  -W <ws> <시트>          # 시트 문서(kind sheet) → out/<시트>.xlsx(매크로가 있으면 .xlsm, --no-macros 로 빼기) - docs/sheets.md
python3 studio/export_docx.py  -W <ws> <페이지> [--out <파일>]   # 페이지 문서(kind page) → out/<페이지>.docx - docs/pages.md
python3 studio/import_docx.py  -W <ws> <파일.docx> [--id <id>] [--title <제목>]   # Word 문서 → decks/<id>.json 페이지 문서
python3 studio/import_docx.py  -W <ws> <파일.docx> --blocks    # 문서를 만들지 않고 블록만 → out/import/<이름>/page.json(요청 첨부를 있는 페이지 문서에 넣을 때 - claude-session.md)
python3 studio/render_mermaid.py -W <ws> ch18 [--all]  # content 의 mermaid → PNG (바뀐 것만)
pwsh -File studio/render_pptx.ps1 -Pptx <ws>/out/ch00.pptx -OutDir <ws>/out/ch00   # PowerPoint 렌더 PNG
python3 studio/compare.py      -W <ws> ch00 [--slides 1,5] [--port 5600]   # 브라우저 vs PowerPoint 픽셀 비교
python3 studio/check_parity.py -W <ws> [ch00 …]        # render.js ↔ common.py 결과 동일 확인(node 필요)
python3 studio/gen_tokens_css.py -W <ws> [--write]     # 템플릿 tokens.json ↔ 템플릿 design/tokens.css 값 일치 확인/갱신
python3 studio/set_fonts.py    -W <ws> [default|modern]   # 글꼴 프리셋
python3 studio/check_layout.py -W <ws> [ch00 …] [--json]  # 레이아웃 검사(ERROR 가 있으면 종료 코드 1)
python3 studio/scale_fonts.py  -W <ws> ch00 --ratio 1.2 [--role body,title] [--slides s03] [--dry-run] [--keep-ratio] [--no-fit]
                                                       # 덱 전체 글자 크기를 비율로(상자 높이·세로 배치도 다시 잡음) - 아래 "글자 크기 일괄 확대"
```

## 글자 크기 일괄 확대 — `scale_fonts`

요소별 고정 `size`·고정 상자로 된 덱(원본 PPT 를 옮긴 덱 등)을 "전반적으로 조금 더 크게" 할 때. 템플릿 `lecture-large` 는 역할별 **하한**만 올려 이미 큰 글에는 효과가 없지만, 이 명령은 **비율**이라 모든 글이 같이 커진다.

```bash
python3 nexa.py scale_fonts policy --ratio 1.2 --dry-run      # 슬라이드별로 무엇이 바뀌는지만
python3 nexa.py scale_fonts policy --ratio 1.2                # 저장(save_deck 과 같은 경로 - 변경 원장·백업·충돌 검사)
python3 nexa.py scale_fonts policy --ratio 1.2 --role body    # 본문(role 없는 요소)만 · title,subtitle,label,crumb,page,footnotes
python3 nexa.py check_layout policy                           # 저장 뒤 확인
```

**표 행 높이만 맞추기** - `python3 nexa.py scale_fonts <덱> --fit-tables [--dry-run | --out x.json]`: 글자 크기는 그대로 두고 표의 행 높이만 칸의 글에 맞춘다(행 높이 = max(지금, 글 높이) · 늘어난 만큼 아래 요소를 민다). 이미 만든 덱이나 글꼴 세트를 바꾼 뒤 검사에 `t2.cutoff.cell` 이 나올 때 쓴다. 넘치는 행이 없는 장은 건드리지 않고, 저장은 위와 같은 경로(원장·백업 - 서버가 떠 있으면 서버로). `--ratio`·`--fit-tables` 둘 다 없으면 오류.

**표 열 너비 - 자동 · 사용자 지정(`colMode`, 0.25.67)**: 렌더 표의 `colMode` 가 없으면 **자동** - 맞출 때(빌드 · `--fit-tables` · 편집기에서 칸 글을 고칠 때) 짧은 열은 글 폭만큼 주고 남는 너비를 글이 긴 열에 나눈 뒤 행 높이를 맞춘다(기준 = `check_layout.table_col_fit` · `table_row_need`). `"colMode": "manual"` 이면 `colW` 를 그대로 두고 행 높이만 맞춘다 - 편집기에서 열 경계를 끌거나 열 비율을 적으면 저절로 manual. 병합 칸이 있는 표 · `plan-table` · `table-obj` 는 자동으로 나누지 않는다. 기존 표는 `colMode` 가 없어 자동이 되니, 열을 손으로 맞춘 덱이면 맞추기 전에 그 표에 `"colMode": "manual"` 을 적는다.

슬라이드마다 ① 글자 크기(`size`·`subSize`)에 비율을 곱하고(정수 px. 바닥 부품 `crumb`·`page`·`footnotes`·`decor` 와 잠긴 요소는 `--role` 로 고르지 않는 한 그대로)
② 글이 상자보다 커지면 상자 높이를 늘리고(줄바꿈 없는 글·칩은 폭도, 표는 행 높이 `rowH`), 늘어난 만큼 그 아래(가로로 겹치는) 요소를 내린다 — 글상자를 담은 카드(rect)는 안의 글에 맞춰 같이 늘고 그 아래도 내려간다. 오른쪽으로 커진 칩은 같은 줄의 오른쪽 이웃을 민다.
③ 바닥 부품 위 한계를 넘으면 그 장만 비율을 0.02 씩 낮춰 들어가는 값으로 한다(`--keep-ratio` 면 낮추지 않음). 1.02 까지 낮춰도 넘치면 그 장은 그대로 두고 알린다 — 내용을 줄이거나 장을 나눈 뒤 다시 돌린다.
줄 수·폭 추정은 `check_layout` 과 같은 방법이므로 저장 뒤 검사로 확인한다. 가로로 촘촘한 도식(시퀀스 등)은 세로만 다시 잡으므로 겹침이 남을 수 있다.

content 로 만드는 덱은 내용 파일에 `"fontScale": 1.2` 를 두면 `build_deck` 이 같은 규칙으로 적용한다(다시 빌드해도 유지 - [deck-format.md](deck-format.md)). 편집기에서 고친 덱에 명령으로 적용했다면 다음 `build_deck --force` 가 그 수정을 되돌리니 content 에도 `fontScale` 을 적는다.

## 레이아웃 검사

편집기 "검사" 탭이 저장할 때마다 자동으로 다시 검사한다(썸네일 ⚠ 배지 = 그 슬라이드 건수, 빨강 = ERROR 포함). 항목을 누르면 그 슬라이드·요소로 가고 해당 영역을 점선으로 표시한다.

| 규칙 | 등급 | 내용 |
|---|---|---|
| `t1.overlap.text-text` | ERROR(작은 쪽 10% 이상)/WARNING | 글자가 있는 두 요소의 실제 글자 영역이 겹침 |
| `t1.overlap.text-crosses-border` | WARNING | 글자 영역이 다른 도형의 경계에 걸침(시퀀스 다이어그램 이름표처럼 의도일 수 있음 — 눈으로 확인) |
| `t2.cutoff.spill` | ERROR(15% 이상)/WARNING | 글자가 자기 상자보다 높음(줄 수 추정) · 줄바꿈 없는 줄이 폭을 넘음 · 코드/실행계획 줄 수가 상자보다 김 |
| `t2.cutoff.container` | WARNING | 글자 영역이 그것을 담은 도형 밖으로 나감 |
| `t2.cutoff.cell` | ERROR | 표 칸의 글이 행 높이를 넘침(화면에서 이웃 행과 겹친다) - 행 높이 = max(레이아웃 값, 글 높이)로 빌드가 맞추므로 손으로 고정한 `rowH` 가 작을 때 남는다 |
| `t3.offslide` | ERROR | 요소가 1280×720 밖으로 나감 |
| `t4.font.min` | ERROR | 글자 크기 < 역할별 최소 pt(pt = px × 0.75). 기본 `default` 9pt · `footnotes` 7pt |
| `t5.mono.align` | WARNING | 실행계획의 `\|` 열 위치가 줄마다 다름(강조 표시를 뺀 원문 기준) |

규칙 id 는 Genspark `check_slide_layout` 형식(t1 겹침·t2 잘림 계층)을 본떴고, 최소 글자·고정폭 정렬·요소로 이동은 nexa-slide 에만 있다.
기준값(역할별 최소 pt)은 **템플릿** `check.minFontPt` 에 있다([templates.md](templates.md)). 작업 공간은 뺄 것만 고른다:

```json
"check": {"ignore": ["t1.overlap.text-crosses-border"], "ignoreSlides": {"ch00": ["s12"]}}
```

줄바꿈은 어절 단위로 글꼴 폭을 재서 흉내 내는 추정이다(Pillow 가 있으면 실제 글꼴). 최종 확인은 `compare.py`(PowerPoint 렌더 대조).

- **build 보호**: `--force` 여도 마지막 빌드 뒤 편집기에서 고친 슬라이드가 있으면 멈추고 번호·종류를 알려 준다.
  고친 내용을 content 에 옮긴 뒤 다시 빌드하거나, 버려도 되면 `--discard-edits`. 비교 기준 = `decks/.history/<id>/last-build.json`.
  요소 좌표·앞뒤 순서·색을 바꾸거나 글상자를 더하는 정도면 덱에 덧입히지 말고 content 의 `place`·`extra` 로 적는다([deck-format.md](deck-format.md#요소-자리앞뒤-순서추가-요소--place--extra-모든-레이아웃)) — 매번 `--discard-edits` 가 필요 없다.
- 공통 슬라이드(`content/_common.json`)를 바꾸면 각 장을 `--force` 로 다시 빌드한다.

## 여러 작업 공간

엔진은 한 벌, 서비스 구성은 각 작업 공간(`nexa-slide.json` + `nexa.py`)에 둔다. 서버는 작업 공간마다 프로세스 하나다.

### 단독 — 작업 공간마다 포트

```bash
python3 <작업 공간>/nexa.py start      # 그 작업 공간의 설정 포트로 백그라운드 실행(이미 떠 있으면 주소만 알림)
python3 <작업 공간>/nexa.py status     # 작업 공간·덱·서버(포트·pid)·세션 연결·대기/처리 중 요청
python3 <작업 공간>/nexa.py url        # 접속 주소
python3 <작업 공간>/nexa.py stop       # 그 작업 공간 서버만 종료
```

### 허브 중계 — 포트 하나(5599)로 여러 Studio

```bash
python3 studio/service.py start        # 허브(시작 페이지) → http://127.0.0.1:5599/
#   시작 페이지 "최근 작업"·"폴더·저장소 열기"·"새 슬라이드 만들기" → http://127.0.0.1:5599/w/<이름>/  (그 작업 공간의 Studio)
#   최근 작업의 포트 배지 = 그 서버로 바로 가는 주소(새 탭) · 시작/중지 = 그 작업 공간 서버만
python3 studio/service.py stop         # 허브만 끈다 - 작업 공간 서버들은 그대로 돈다(각각 nexa.py stop, 또는 시작 페이지 "중지")
```

- 허브는 `/w/<이름>/…` 를 그 작업 공간 서버로 넘긴다. 서버가 꺼져 있으면 첫 요청 때 띄운다(`--port auto` — 설정 포트가 쓰는 중이면 다음 빈 포트).
- `<이름>` 은 폴더 이름 + 경로 해시 6자(예 `신제품-소개-3fa9c1`). 시작 페이지에서 열거나 만든 작업 공간(최근 작업)만 중계한다.
- 두 방식을 섞어도 된다 — 작업 공간당 서버는 하나이므로 `nexa.py start` 로 띄운 서버가 있으면 허브는 그 서버로 넘기고, 허브가 띄운 서버는 `nexa.py status`·`stop` 으로 다룬다.
  Claude 세션(`watch_requests`)은 서버가 어느 쪽으로 떴든 그 작업 공간의 파일만 보므로 영향이 없다.
- 끄는 방법: 시작 페이지 "중지"(그 작업 공간 서버만) · `nexa.py stop` · 허브 자체는 `service.py stop`. 허브를 끄면 `/w/…` 주소만 끊기고 각 서버의 직접 주소는 그대로다.
- 시작 페이지 메뉴 "기준 폴더 설정"의 **중계** 토글(사용자 설정 `hubProxy`)을 끄면 전처럼 열기·만들기가 작업 공간 서버의 포트로 바로 간다.
  자세한 동작은 [home.md](home.md#한-주소로-중계--허브-포트-하나로-여러-studio), 두 방식 비교는 [server.md](server.md#두-가지-운용-방식).

| 원칙 | 이유 |
|---|---|
| 작업 공간마다 `port` 를 다르게 | 단독으로 함께 띄우기. 겹치면 뒤에 띄운 쪽이 "포트를 쓸 수 없다"로 멈춘다(허브가 띄울 때는 빈 포트로 비켜 간다) |
| 작업 공간당 서버 하나 | 두 번째 시작은 거부(기존 주소 안내). 허브 중계도 떠 있는 서버를 그대로 쓴다. 동시 시작은 `out/.studio/start.lock` 으로 줄을 세운다 |
| 작업 공간당 요청 감시 하나 | 살아 있는 감시가 있으면 새 감시는 `{"event":"refused"}` 한 줄을 내고 끝난다 |
| Claude 세션은 그 작업 공간의 저장소에서 연다 | 세션의 작업 폴더·규칙(CLAUDE.md)·git 이 그 저장소이므로 요청 처리·커밋이 그 저장소에 남는다 |

## 인증 · 계정 (허브)

허브는 로컬이어도 로그인이 필요하다. 자세한 규칙·저장 위치·API 는 [auth.md](auth.md).
처음 띄우기·인증 판으로 올리기·사용자 관리·복구·자동 시작·백업을 순서대로 따라 하려면 [server-admin.md](server-admin.md)(운영자용).

```bash
# 처음 — 허브에 접속하면 최초 관리자 설정 페이지. 이미 밖에 열어 둔 허브를 새 판으로 올릴 때는 재시작 "전에" 터미널에서 관리자를 만든다
python3 studio/auth.py add <아이디> --admin
python3 studio/service.py restart
# 운영
python3 studio/auth.py list                      # 사용자·역할
python3 studio/auth.py reset-password <아이디>    # 비밀번호 초기화(이 PC 에서만 - 원격 불가). 그 사용자의 로그인은 모두 끊긴다
python3 studio/auth.py role <아이디> admin        # 관리자 지정(웹 /account 에서도)
```

- 계정 `users.json`·세션·공유 비밀·접근 로그는 **사용자 설정 폴더**에만 있다(`%APPDATA%\nexa-slide` 등). 저장소에 들어가지 않으므로 clone 한 PC 마다 따로 만든다.
- 관리자를 모두 잃었으면 `users.json` 을 지우고(터널은 먼저 끊거나 `add --admin` 으로 바로 만든다) 다시 접속한다.
- 접근 로그 `hub/logs/access-YYYY-MM-DD.log` — `deny` 줄(`login.fail`·`login.locked`·위조 헤더·Host 변조)을 가끔 본다. 보관 `accessLogDays`(30일).
- 밖에 열 때는 **허브 포트만** 터널에 연결한다. 작업 공간 서버 포트(5600~)에는 로그인이 없다.

## 백업 · 복원

| 대상 | 위치 | 보존 |
|---|---|---|
| 편집기 저장 전 덱 | `decks/.history/<id>/<시각>.json` | 최근 50개 |
| build 덮어쓰기 전 덱 | `decks/.history/<id>/<시각>-build.json` | 50개에 포함 |
| 밖에서 바뀌기 직전 덱 | `decks/.history/<id>/<시각>-ext.json` | 50개에 포함 |
| 마지막 빌드 결과 | `decks/.history/<id>/last-build.json` | 1개 |
| **변경 원장**(누가 언제 어느 장·요소를) | `decks/.history/<id>/changes.jsonl` | 덱당 1,000줄(`ledger.keep`) - [change-ledger.md](change-ledger.md) |
| 원장 잠금 | `out/.studio/ledger-<id>.lock` | 상태 파일(내용 없음) |

복원 = 편집기 기록 탭·변경 탭 "직전으로"(원장에 `restore` 로 남는다), 또는 백업 파일을 `decks/<id>.json` 으로 복사(원장에는 "외부" 로 남는다). 편집기가 2초 안에 다시 불러온다(편집 중이면 충돌 선택).
`.history` 와 `out/` 은 git 에서 제외한다 — 덱 JSON 자체는 작업 공간 저장소에서 git 으로 관리한다.

## 엔진을 새 판으로 올린 뒤 - 떠 있는 작업 공간 서버도 재시작

엔진을 main 에 병합(또는 배포)한 뒤에는 **허브뿐 아니라 떠 있는 작업 공간 서버도** 재시작해야 서버 쪽(파이썬) 변경이 반영된다 - 작업 공간 서버는 허브와 따로 도는 프로세스라 허브 재시작으로는 바뀌지 않는다(2026-11-26: 11-25 부터 떠 있던 작업 공간 서버가 옛 코드라 새 문서 창에 "페이지"가 보이지 않았다).

```bash
python3 studio/service.py restart          # 허브
python3 nexa.py restart                    # 각 작업 공간 폴더에서 - 그 작업 공간 서버
```

- 서버 작업의 **[배포]**(`engine_deploy.py`, 재시작 켬)는 main 반영 뒤 허브를 재시작하고, 사용자 설정 최근 작업(`recent`)에 있는 작업 공간 가운데 **배포 직전에 떠 있던 서버**를 모두 `service.py restart` 한다(단계 "작업 공간 재시작 <이름>"). 허브가 새 판으로 뜨지 않으면 main 을 되돌린다.
- `git merge`·`git pull` 로 main 을 손으로 올렸으면 위 두 명령을 직접 돌린다. 최근 작업에 없는 작업 공간(`nexa.py start` 로만 띄운 것)은 [배포]도 건드리지 않으니 그 폴더에서 `nexa.py restart`.
- 브라우저 화면(JS)만 바뀐 판이면 재시작 없이 새로 고침으로 반영된다(엔진 `studio/` 의 HTML 은 no-store · `.js`·`.css` 는 ETag 재검증(max-age=0 · must-revalidate - 바뀐 파일만 다시 받고 그대로면 304)). 서버 쪽 파이썬(`server.py`·`hub.py` 등)이 바뀌었으면 재시작이 필요하다.

## 포트·프로세스 점검

```powershell
# Windows — 5600 을 쓰는 프로세스와 명령줄
Get-NetTCPConnection -LocalPort 5600 -State Listen | % { Get-CimInstance Win32_Process -Filter "ProcessId=$($_.OwningProcess)" } | select ProcessId, CommandLine
# 요청 감시 프로세스
Get-CimInstance Win32_Process -Filter "Name like 'python%'" | ? CommandLine -like '*watch_requests*' | select ProcessId, CommandLine
Stop-Process -Id <PID> -Force
```

```bash
# macOS / Linux
lsof -iTCP:5600 -sTCP:LISTEN
pgrep -fl watch_requests
```

- 같은 작업 공간에 감시를 둘 이상 띄우지 않는다 — 같은 요청이 두 세션에 전달된다. 하트비트 파일(`out/.studio/session.json`)은 마지막에 쓴 감시의 것만 남는다.
- Windows Git Bash 의 `kill` 은 래퍼만 끝내고 python 이 남을 수 있다 — `Stop-Process`/`taskkill /F` 를 쓴다.
- 시험이 띄운 작업 공간 서버가 남았는지: 시험 서버는 둘 다 `server.py` 다 - 시험이 직접 띄운 것은 `server.py --workspace <임시 폴더>\nexa-slide-tests\… --port 5667` 꼴, 격리 허브(5799)가 띄운 것은 `server.py --port auto`(작업 공간은 명령줄에 없고 실행 폴더·`NEXA_SLIDE_WORKSPACE` - `out/.studio/server.json` 의 `pid` 로 맞춰 본다). 엔진 사본 경로로 찾는다:
  `Get-CimInstance Win32_Process -Filter "Name like 'python%'" | ? CommandLine -like '*<엔진 사본>\studio\server.py*' | select ProcessId, CreationDate, CommandLine`(시험이 직접 띄운 것만이면 `-like '*nexa-slide-tests*'`).
  남은 것은 그 작업 공간 폴더에서 `nexa.py stop`(그 작업 공간을 서비스하는 서버만 내린다), 작업 공간이 이미 지워졌으면 `Stop-Process -Id <PID> -Force`. 운영 서버(5599 허브·5600~)와 헷갈리지 않게 명령줄의 엔진 경로·작업 공간을 먼저 본다. `run_all` 은 묶음마다 이 엔진 사본의 server.py 가 늘었는지 보고 늘었으면 "서버 프로세스 누수"로 실패한다([dev/tests.md](dev/tests.md)).

## 문제 해결

| 증상 | 확인 |
|---|---|
| 편집기 "덱 없음" | 작업 공간이 맞는지(`/api/config` 의 `workspace`), `decks/` 에 덱이 있는지 — 없으면 build_deck |
| 로고가 안 보임 | `nexa-slide.json` `brand.logo` 경로가 `assetRoot` 기준인지 |
| 그림이 깨짐(404) | 덱의 `src` 가 `assetRoot` 기준 상대 경로인지 |
| "포트를 쓸 수 없다" | 다른 작업 공간이 그 포트를 쓰는 중 — `nexa-slide.json` 의 `port` 를 바꾸거나 `--port auto`(허브 중계로 열면 자동) |
| "이미 실행 중" | 그 작업 공간 서버가 떠 있다 — `nexa.py url` 로 주소 확인 |
| `/w/<이름>/` 이 404 "모르는 작업 공간" | 최근 작업에 없는 작업 공간 — 시작 페이지에서 "폴더·저장소 열기"로 한 번 열면 목록에 올라 중계된다. 폴더를 옮겼으면 이름(해시)이 바뀐다 |
| 허브가 401 또는 로그인 페이지만 보여 줌 | 정상 — 허브는 로그인 필수. 비밀번호를 잊었으면 `python3 studio/auth.py reset-password <아이디>`([auth.md](auth.md)) |
| 로그인이 429 "잠겼다" | 5회 실패 → 15분 잠금. 허브 재시작으로도 풀린다(`service.py restart`) |
| 허브가 400 "허용되지 않은 Host" | 루프백·Cloudflare 경유가 아닌 호스트로 들어왔다 — 사용자 설정 `publicHosts` 에 그 호스트를 적는다 |
| 허브 `service.py start` 가 "응답이 없다"로 끝남 | 구 판 `common.py`(`/api/config` 로 확인)와 새 서버가 섞였다 — 엔진을 같은 판으로 맞춘다(새 판은 `/api/auth/state` 로 확인) |
| `/w/<이름>/` 이 502 "연결할 수 없다" | 허브가 그 서버를 띄우지 못했다 — 그 작업 공간에서 `nexa.py start` 로 직접 띄워 오류를 본다(`out/.studio/server.log`) |
| 중계로 연 Studio 에서 그림·글꼴이 404 | 편집기 코드가 옛 판(접두 미지원)일 수 있다 — 브라우저 강제 새로 고침(Ctrl+F5) 후에도 그러면 엔진을 최신으로 |
| 시작 페이지의 포트 배지와 `nexa-slide.json` 의 `port` 가 다름 | 설정 포트가 쓰는 중이어서 허브가 빈 포트로 띄웠다(정상). 배지의 포트가 실제 포트, `server.json` 과 같다 |
| `start` 하면 빈 콘솔 창이 뜨고 닫으면 서버가 꺼짐(Windows venv) | 0.13.3 이하 `service.py` 문제 - 0.13.4 이상으로 올린 뒤 `restart` |
| "세션 연결 없음" | 세션이 감시를 실행 중인지([claude-session.md](claude-session.md)). Monitor 는 최대 30분 — 만료되면 다시 건다 |
| PPT 렌더 실패 | PowerPoint 설치·`pwsh` 경로, 이전 렌더가 진행 중이면 429 |
| PPT 와 화면 글자 위치가 다름 | 그 글꼴 파일이 설치돼 있거나 작업 공간 `fonts/` 에 있는지 확인(보정은 글꼴 메트릭으로 자동) · `studio/tests/shift_bench.py` 로 대조 |
| 저장 충돌이 반복 | 같은 덱을 다른 브라우저 탭에서 열었는지 |
