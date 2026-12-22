# 설정

## 작업 공간을 찾는 순서

모든 도구(`server.py`·`build_deck.py`·`export_pptx.py`·`watch_requests.py` …)가 같은 규칙을 쓴다(`studio/common.py`).

1. 명령행 `--workspace <경로>` (또는 `-W`, `--workspace=<경로>`) — 어느 위치에 써도 된다
2. 환경변수 `NEXA_SLIDE_WORKSPACE`
3. 현재 폴더부터 위로 올라가며 `nexa-slide.json` 이 있는 첫 폴더 — 저장소 루트면 **루트 표식 `.nexa-slide.json`** 의 `workspace`(예: `slides`·`ppt`)가 가리키는 폴더,
   표식이 없으면 `slides/`(저장소형: 저장소 루트나 그 아래 폴더에서 실행)

**루트 표식 `.nexa-slide.json`**(저장소 루트, 커밋한다) — `{"workspace": "ppt"}`. 이 저장소의 작업 공간 폴더 이름이다.
`init_workspace.py` 가 만들고(이미 다른 작업 공간을 가리키면 고치지 않음), 예전 저장소는 `nexa.py update_launcher` 가 더한다.
시작 페이지 "열기"·엔진 도구·세션 훅이 이것으로 작업 공간을 찾는다 — 작업 공간 폴더 이름을 바꿔도(`--slides-dir`) 루트에서 그대로 동작한다.

못 찾으면 현재 폴더를 작업 공간으로 쓰지 않는다(엔진 폴더에 내용이 생기지 않게).
서버·`service.py`·`status.py` 는 허브(시작 페이지)로 뜨고, 나머지 도구는 안내를 내고 끝난다.
엔진 폴더 안의 작업 공간(예: `example/`)은 서버가 열지 않는다 - 시작 페이지 "데모"가 기준 폴더로 복사해 연다([home.md](home.md)).

정해진 작업 공간은 `NEXA_SLIDE_WORKSPACE` 로 하위 프로세스에 넘어간다(서버가 실행하는 export·set_fonts·렌더도 같은 작업 공간을 쓴다).

환경 변수 `NEXA_SLIDE_EXPERIMENTAL=<이름>[,…]`(끄기는 `-<이름>`)는 기능 켜고 끄기를 작업 공간 설정보다 먼저 정한다 — 예: `NEXA_SLIDE_EXPERIMENTAL=-page` 로 서버를 띄우면 페이지 문서를 만들 수 없다([아래 `experimental`](#nexa-slidejson), [pages.md](pages.md)).

환경 변수 `NEXA_SLIDE_NO_OFFICE=1` 이면 XLSX 가져오기가 Excel(COM)로 그림·도형을 떠내지 않고 Excel 이 없을 때와 같은 길(파일 안 그림)로 간다(`sheet_theme.export_shapes` - 0.25.170). AI 세션의 탐침·자동 시험이 사용자 화면에 Excel 을 띄우지 않게 할 때 건다. 지금은 이 한 곳만 막는다 - 페이지 PDF 내보내기(Word) · PPTX 렌더(PowerPoint) 같은 다른 Office 경로는 그대로다.

작업 공간 밖의 **전역(사용자) 설정** `settings.json` 의 키 목록은 [home.md](home.md#사용자-설정) — 허브 인증·로그(`sessionDays`·`publicHosts`·`accessLogDays`·`accessLogStatic`)와 보기 전용 공유 링크(`shareMaxDays` 기본 90 · `shareCreate` `any`/`admin`)는 [auth.md](auth.md).

## `nexa-slide.json`

경로는 모두 **작업 공간 폴더 기준 상대 경로**다. 파일이 없으면 전부 기본값으로 동작한다.

| 키 | 기본값 | 설명 |
|---|---|---|
| `port` | `5600` | 서버 포트. 함께 띄울 작업 공간끼리 다르게 준다(명령행 `--port` 가 우선). 허브 중계(`/w/<이름>/`)로 열 때는 이 포트가 쓰는 중이면 다음 빈 포트로 띄우므로 겹쳐도 멈추지 않는다([operation.md](operation.md#허브-중계--포트-하나5599로-여러-studio)). 이 포트에는 로그인이 없다 — 밖에 열지 않는다([auth.md](auth.md)) |
| `title` | 폴더 이름 | 편집기 머리줄·브라우저 탭 제목, 통합본(`book`) 덱 제목 |
| `engine` | — | 실행기(`nexa.py`)가 엔진을 찾는 기본 경로. PC 마다 다르면 `nexa-slide.local.json` 또는 PC 설정이 우선([아래](#여러-pc-에서-쓰기--pc-별-설정-env--nexa-slidelocaljson)). 엔진 자신은 읽지 않는다 |
| `assetRoot` | `.` | 덱의 그림 경로(`src`·`img`)의 기준 폴더. 서버가 이 폴더를 `/` 로 내준다 |
| `content` | `content` | 내용 원본 `<id>.json` · 공통 슬라이드 `_common.json` |
| `decks` | `decks` | 덱 `<id>.json` · 요청 메모 `<id>.requests.json` · 백업 `.history/` |
| `out` | `out` | PPTX · 렌더 PNG · 비교 이미지 · 세션 상태 `.studio/` |
| `template` | `lecture` | **디자인 템플릿 이름**(`studio/templates/<이름>/`, 또는 이 작업 공간의 회사 템플릿 `templates/<이름>/` — 엔진 템플릿을 `extends` 하고 색만 바꾼 것) — 색·글꼴·글자 크기·검사 기준은 모두 템플릿에 있다([templates.md](templates.md)) |
| `fontPreset` | 템플릿 기본 | 템플릿 `fontPresets` 또는 작업 공간 `fontPresets` 중 하나(편집기 글꼴 선택·`set_fonts.py` 가 바꾼다) |
| `fontPresets` | 없음 | 작업 공간 전용 글꼴 세트 `{이름: {body, heading?, mono?}}` — 글꼴 파일은 `fonts/`(`fontsDir` 로 바꿀 수 있음). [fonts.md](fonts.md) |
| `brand.name` | `""` | 로고 대체 글자(alt) |
| `brand.logo` | `assets/brand/logo.png` | 머리 오른쪽·표지 로고(`assetRoot` 기준). **PNG 만** — 가로세로 비율을 PNG 머리에서 읽는다. 시작 페이지의 회사 템플릿 마법사가 올린 로고를 여기에 저장하고 `brand.name` 을 함께 쓴다 |
| `brand.wordmark` | `assets/brand/wordmark.png` | 바닥 워드마크 |
| `brand.favicon` | — | 편집기 파비콘 |
| `partLabels` | `Part 1`·`Part 2`·`Part 3`·`Appendix` | 부(`day1`/`day2`/`day3`/`apx`) 칩 이름 |
| `coverBadge` | `Presentation` | 표지 배지 기본 문구(content 의 `badge` 가 우선) |
| `check` | `{}` | 검사에서 뺄 것만 — `ignore`(규칙 id 목록), `ignoreSlides`(덱별 슬라이드 id). 기준값(최소 pt)은 템플릿 |
| `endNextNote` | `""` | 문서 끝(EoD) "다음 순서" 칩 뒤에 붙일 설명(예: `"  (장 번호가 아니라 교육 순서)"`) |
| `repo` | 없음 | 저장소형 작업 공간 표시(`init_workspace.py` 가 씀) — `root`(저장소 관리 기준 폴더, 보통 `..`). 시작 페이지가 저장소 루트를 보인다 |
| `sessionProfile` | `workspace` | 웹 세션 접속 프로필 기본값(`workspace` 작업 공간 폴더만 · `project` 저장소 전체 · 웹 검색 · 커밋+push · 등록 도구 · `all` + PC 전체 읽기(쓰기는 저장소 안 · 비밀 자리 제외)) - 시작 창에서 '이 작업 공간 기본으로 저장' 하면 여기에 적힌다. project · all 은 허브 관리자 · 이 PC 직접 접속만(0.25.187 · DR-P38~P42) |
| `sessionProfileMax` | `all` | 고를 수 있는 가장 넓은 프로필(전역 사용자 설정 · 작업 공간 설정 중 좁은 쪽). 허브 설정 'AI 세션 전역 기본' 의 상한 select 가 이 값을 쓴다(all 이면 키를 지움) |
| `sessionAllowGit` · `sessionAllowPush` · `sessionRepoRoot` · `sessionAllowWeb` · `sessionAllowSources` · `sessionAllowTools` | 없음 | `false` 로 두면 이 작업 공간에서 웹 세션의 git 기록·push·저장소 루트 접근·웹 검색·추가 읽기 폴더·도구 실행(0.25.133)을 끈다(켜는 것은 사용자 설정 전역 스위치만 — [home.md](home.md) 사용자 설정). `nexa-slide.local.json` 에 두면 이 PC 만 |
| `experimental` | 없음 | 기능 켜고 끄기 `{"<이름>": true\|false}`. 지금 이름은 `page`(페이지 문서, [pages.md](pages.md)) 하나이고 기본이 켬이라 `{"page": false}` 로 끈다. 판단 순서는 환경 변수 `NEXA_SLIDE_EXPERIMENTAL`(`page` 켬 · `-page` 끔, 쉼표로 여러 개) → 이 키 → 엔진 기본값(`server.py` 의 `RELEASED`). 시작 페이지(허브)는 이 키를 읽지 않고 환경 변수와 기본값만 본다(`hub.py`). 끄면 작업 공간 서버의 페이지 만들기·.docx 가져오기(`POST /api/decks`)가 400 이고 `/api/config` 의 `experimental` 에서 빠진다 - 서버는 이미 있는 페이지 문서의 읽기·저장은 막지 않는다. 명령행 인자는 없고, 서버를 띄우기 전 환경 변수로만 덮어쓴다. `init_workspace.py --kind page` 는 `{"page": true}` 를 적는다(환경 변수 `-page` 가 이 키보다 앞서므로 그때는 꺼진다) |
| `nativeClipboard` | 켬 | `false` 면 슬라이드에서 복사할 때 PowerPoint 고유 형식(표 · 도형)을 이 PC 클립보드에 덧붙이지 않는다(0.25.199 · Windows 만). 브라우저 하나만 끄려면 localStorage `nexa-clipNative` = `"0"` |

예 — 교재 저장소의 `ppt/` 를 작업 공간으로, 그림 경로는 저장소 루트 기준:

```json
{
  "port": 5600,
  "title": "SQL 튜닝 교재",
  "engine": "../../nexa-slide",
  "template": "lecture",
  "fontPreset": "modern",
  "assetRoot": "..",
  "brand": {"name": "ACME", "logo": "assets/brand/acme-ci.png",
            "wordmark": "assets/brand/acme-wordmark.png", "favicon": "assets/brand/favicon.png"},
  "partLabels": {"day1": "Day1 · 설계", "day2": "Day2 · 쿼리와 옵티마이저", "day3": "Day3 · 실무 종합", "apx": "부록"},
  "coverBadge": "SQL 실무 교육",
  "endNextNote": "  (장 번호가 아니라 교육 순서)"
}
```

> 기존 덱의 그림 경로가 저장소 루트 기준이면 `assetRoot` 를 그 루트로 맞춘다. 덱 JSON 은 고치지 않아도 된다.

> **원칙**: 작업 공간은 고르기만 한다 — `tokens.json`·디자인 기준 문서·검사 기준값을 작업 공간에 두지 않는다. 예외는 회사 색·로고·서체처럼 공개 엔진에 넣을 수 없는 것뿐:
> 작업 공간 템플릿 `templates/<이름>/template.json`(엔진 템플릿 `extends` + `tokenOverrides` 만 — [templates.md](templates.md#작업-공간-템플릿회사-템플릿--extends--tokenoverrides-만))과 전용 글꼴(`fonts/` + `fontPresets`). 다른 크기·검사 기준·레이아웃이 필요하면 엔진에 템플릿을 추가한다.

## 여러 PC 에서 쓰기 — PC 별 설정 `.env` · `nexa-slide.local.json`

작업 공간 저장소를 여러 PC 에서 clone 해 고치면, PC 마다 다른 값(엔진 위치·포트 등)이 생긴다. 이것은 공유 설정에 커밋하지 않고
작업 공간 폴더의 PC 별 파일에 둔다 — 둘 다 `.gitignore` 에 들어 있다.

**`.env`** — 실행기(`nexa.py`) 환경. `NEXA_SLIDE_HOME=<엔진 폴더>` 를 적으면 그 엔진이 **가장 먼저** 쓰인다.
`init_workspace.py` 가 샘플 **`.env.example`**(커밋)과 이 PC 의 **`.env`**(지금 엔진 위치가 채워짐)를 함께 만든다.
다른 PC 에서 clone 했으면 `.env.example` 을 `.env` 로 복사해 그 PC 의 엔진 위치를 적는다.

```
# slides/.env
NEXA_SLIDE_HOME=D:/Projects/nexa-slide       # 절대 경로 또는 작업 공간 기준 상대 경로, Windows 도 / 가능, ~ 가능
```

`.env` 의 다른 `KEY=VALUE` 도 실행기가 엔진 도구에 환경변수로 넘긴다(셸 환경변수보다 우선). `#` 주석·`export` 접두·따옴표 값을 읽는다.

**`nexa-slide.local.json`** — 설정 덮어쓰기. 모든 도구가 이 파일의 값을 `nexa-slide.json` 위에 덮어써 읽는다
(dict 값은 안쪽 항목만 — 예: `{"brand": {"logo": "…"}}`). 편집기·`set_fonts` 가 설정을 저장할 때는 공유 `nexa-slide.json` 에만 쓴다.

```json
{ "engine": "D:/Tools/nexa-slide", "port": 5610 }
```

**엔진 위치**는 실행기(`nexa.py`)가 다음 순서로 찾는다 — 실제로 엔진(`studio/server.py`)이 있는 첫 경로:

1. `.env` 의 `NEXA_SLIDE_HOME` — git 에서 제외되는 이 PC 전용 파일, **있으면 가장 먼저**
2. `nexa-slide.local.json` 의 `engine` — 이 PC 전용. `python3 nexa.py engine <엔진 폴더>` 가 쓴다(`--clear` 로 지움)
3. 셸 환경변수 `NEXA_SLIDE_HOME`
4. 이 PC 의 사용자 설정(`settings.json`) `engine` — 엔진을 한 번 실행하면(시작 페이지·`service.py start`·`init_workspace.py`) 그 위치가 기록된다
5. `nexa-slide.json` 의 `engine` — 저장소에 커밋된 기본값(작업 공간 기준 상대 경로)

앞 순서(`.env`·`nexa-slide.local.json`)에 적은 경로에 엔진이 없으면 알림 한 줄을 내고 다음 순서로 넘어간다.

그래서 PC 마다 엔진을 다른 곳에 두어도, 그 PC 에서 엔진을 한 번 실행하면 저장소의 실행기가 그 엔진을 쓴다. 엔진을 옮겼으면 새 위치에서 다시 실행하거나
`nexa.py engine <새 위치>` 로 정한다. 지금 어느 엔진을 쓰는지: `python3 nexa.py engine`.

예전에 만든 작업 공간은 실행기를 새 판으로 바꾼다 — `python3 <작업 공간>/nexa.py update_launcher`
(실행기를 바꾸고, `.gitignore` 에 `.env`·`nexa-slide.local.json` 을 더하고, 없으면 `.env.example`·`.env`·`.claude/commands/nexa-slide-server.md`·`nexa-slide-session.md`(슬래시 명령)·`.claude/settings.json` 을 둔다. 설정·내용은 그대로). clone 이후 순서는 [install.md](install.md#저장소를-받은-뒤-할-일-clone-이후), 시작 페이지 **ⓘ 설정 안내**가 실제 경로로 채운 명령을 보여 준다.

## 템플릿 `tokens.json` — 디자인 토큰

`studio/templates/<이름>/tokens.json`. 단위는 px(슬라이드 1280×720 기준). 편집기(`render.js`)와 PPTX(`export_pptx.py`)가 같은 값을 읽는다.

| 키 | 내용 |
|---|---|
| `colors` | 색 역할 → `#RRGGBB` 또는 다른 토큰 이름(따라감). 부 색 `day1`·`day1-container`·`on-day1-container` … |
| `radius` | `r-s`·`r-m`·`r-l`·`r-full` → px |
| `fonts` | 현재 글꼴 `body`·`mono` — 각각 `latin`(라틴)·`ea`(한글) |
| `fontPresets` · `fontPreset` | 글꼴 세트 목록과 현재 이름. `set_fonts.py <이름>` 또는 편집기 글꼴 선택이 `fonts` 를 바꾼다 |
| `codeStyle` | 코드 색(예약어·함수·테이블·별칭·문자열·숫자·주석·바인드) |
| `pptTextShift` | (자동) PowerPoint 줄 배치 보정 `{body: [a, b], heading: [a, b], mono: [a, b]}` — 서버가 역할별 글꼴 파일(`measure.regular`)의 세로 메트릭(winAscent+winDescent)으로 계산해 `fonts` 와 각 `fontPresets[*]` 에 넣는다(`common.ppt_text_shift`). 세트에 직접 적어 두면 그 값을 쓴다. 글꼴 파일을 못 찾으면 기본 메트릭 1.2 로 계산(항목에 `"default"` 표시) |

작업 공간이 고른 `fontPreset` 이 `fonts` 를 정한다. 색·반경·보정값을 바꾸려면 새 템플릿을 만든다([templates.md](templates.md#새-템플릿-만들기)).

## 편집기 옵션

세 편집기의 **옵션 창**(⋯ 더보기 → **옵션…** · ☰ 서랍 → **옵션** - 0.26.53)에서 무거운 기능을 켬/끔으로 끈다. 항목은 편집기마다 다르다 -
슬라이드 [editor.md](editor.md#옵션-창) · 페이지 [pages.md](pages.md#옵션-창) · 시트 [sheets.md](sheets.md#옵션-창). 공용 모듈은 `studio/nexa-prefs.js`(`NexaPrefs`).

- **저장 위치 = 브라우저 localStorage** — 편집기마다 · 브라우저마다 따로다. 서버 · 작업 공간(`nexa-slide.json` 등)에는 저장하지 않으므로 다른 PC · 다른 브라우저로 옮겨 가지 않는다.
- **켬/끔만** 있고 기본은 모두 켬이다. 끄면 그 기능을 쓰지 않을 뿐 문서 내용 · 저장 · 내보내기 결과는 같다.
- **키 규칙**: 끈 것만 `nexa-perf-<slide|page|sheet>-<항목 id>` = `"0"` 으로 적고, 켜면 키를 지운다(기본이 켬이므로). 기본값이 바뀌면 끄지 않은 항목은 새 기본을 따라간다.
- **기존 키를 그대로 쓰는 항목** — 옵션 창이 생기기 전부터 스위치가 있던 항목은 키 이름을 바꾸지 않고 그 키를 읽고 쓴다(옛 설정 유지 · 원래 스위치와 같은 값):

| 항목(id) | 편집기 | 키 | 값 | 같은 값을 쓰는 스위치 |
|---|---|---|---|---|
| 복사할 때 그림도 함께 담기(`clipPng`) | 셋 다(한 키) | `nexa-clipPng` | `"0"` = 끔 · `"1"` = 켬 | 골라 붙여넣기 창의 스위치 |
| 변경 표시(`changes`) | 슬라이드 | `nexa-chgOff` | `"1"` = 끔 · 켜면 키 지움 | 변경 탭 [표시 끄기] |
| 변경 표시(`changes`) | 페이지 | `nexa-pageChgOff` | 〃 | 〃 |
| 변경 표시(`changes`) | 시트 | `nexa-sheetChgOff` | 〃 | 〃 |
| 코드 언어 이름표(`langTag`) | 슬라이드 | `nexa-langTag` | `"0"` = 끔 · `"1"` = 켬 | 속성 탭 언어 칸 옆 **표시** · ⋯ 더보기의 같은 항목 |
| 쪽 미리보기 보이기(`rail`) | 페이지 | `nexaPageRail` | `"0"` = 끔 · `"1"` = 켬 | ◧ · Ctrl+Shift+\ · ⋯ 더보기 |

  그 밖의 항목(함께 보는 사람 표시 `presence` 포함)은 모두 `nexa-perf-…` 키다(예: `nexa-perf-sheet-statusSum`).
- **모두 켜기(기본값)** — 창 아래 단추. 지금 탭의 항목을 모두 기본(켬)으로 되돌린다(`nexa-perf-…` 키는 지우고, 기존 키 항목은 그 키에 켬 값을 적는다 - 위 표의 값).
- **다른 창에 바로 반영** — 같은 브라우저의 다른 창(탭)에서 바꾸면 storage 이벤트로 새로 고침 없이 적용되고, 열려 있는 옵션 창의 체크도 맞춘다(`nexa-perf-…` 키와 위 표의 기존 키 모두).
- **화면 배치 초기화**(⋯ 더보기)는 그 화면의 배치 키를 지운다 - 슬라이드는 `nexa-langTag` 도 지워 코드 언어 이름표가 기본(켬)으로 돌아간다 · 페이지는 `nexaPageRail` 도 지운다. `nexa-perf-…` 키는 건드리지 않는다.
