# nexa-slide

**웹 편집기에서 고치고, Office 에서 계속 고칠 수 있는 파일을 만드는 문서 엔진 — 슬라이드(PPTX) · 시트(XLSX) · 페이지(DOCX·PDF).**
문서 JSON 하나가 원본이다. 슬라이드는 브라우저 렌더(`render.js`)와 PPTX 변환(`export_pptx.py`)이 같은 규칙으로 각각 그리고,
시트(`"kind": "sheet"`, [docs/sheets.md](docs/sheets.md))는 엑셀처럼 셀을 채워 `.xlsx` 로, 페이지(`"kind": "page"`, [docs/pages.md](docs/pages.md))는 Word 같은 글 문서를 `.docx`·PDF 로 내보낸다.
Claude Code 세션과 연결하면 편집기에 남긴 요청 메모가 세션에 바로 전달되어 처리된다.

- 서버는 Python 표준 라이브러리만 쓴다(외부 웹 프레임워크·CDN·npm 없음). PPTX 생성에 `python-pptx`.
- PPTX 는 이미지로 굽지 않는다 — 글상자·도형·표·연결선·그룹 그대로라 PowerPoint 에서 계속 고칠 수 있다.
- 화면과 PPT 의 어긋남을 수치로 검증한다(`compare.py` 픽셀 차이, `check_parity.py` JS↔Python 결과 동일성).
- 라이선스: [MIT](LICENSE) — 상업적 사용 포함 무료. 제3자 구성요소는 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

## 빠른 시작

```bash
git clone git@github.com:SosomLab/nexa-slide.git
cd nexa-slide
python3 -m pip install -r requirements.txt

python3 studio/service.py start      # 시작 페이지 → http://127.0.0.1:5599/  (새로 만들기 · 열기 · 최근 작업 시작/중지 · 튜토리얼 · 데모 · 템플릿 · 샘플)
                                     # 처음 접속하면 관리자 계정을 만든다(로컬이어도 로그인 필수 - docs/auth.md). 계정은 이 PC 의 사용자 설정 폴더에만, 저장소에는 없다
                                     # 여기서 연 작업 공간은 같은 포트의 /w/<이름>/ 으로 쓴다 - 포트 하나로 여러 Studio (docs/home.md "한 주소로 중계")

# 명령으로 작업 공간 만들기 → docs/new-project.md  (준 폴더 = 저장소 루트, 작업 공간 = 그 아래 slides/)
python3 studio/init_workspace.py ../my-talk --title "신제품 소개"
# 강의 교안이면 시작용 교안으로 → docs/lecture-starter.md
python3 studio/init_workspace.py ../my-course --title "과정 이름" --starter lecture-course
# 첫 문서를 시트로(docs/sheets.md) · 페이지로(docs/pages.md, --page-template 는 studio/page_templates.py 의 이름 - 없으면 빈 문서)
python3 studio/init_workspace.py ../my-budget --title "예산" --kind sheet
python3 studio/init_workspace.py ../my-report --title "주간 보고" --kind page --page-template report
python3 ../my-talk/slides/nexa.py start   # 덱이 있으면 바로 Studio
```

**엔진에는 슬라이드 내용을 저장하지 않는다.** 시작 페이지에서 템플릿·작성 방향·자료를 받고 **내용을 둘 폴더·저장소를 먼저 정한다**.
정하지 않으면 운영체제의 문서 폴더 아래 `NexaSlide/<제목>` 에 만든다. 자세히는 [docs/home.md](docs/home.md).

### AI 세션 준비 — [세션 시작] 을 쓰려면

편집기·시작 페이지의 **[세션 시작]**(요청 메모를 AI 가 받아 덱을 고치는 웹 세션, 서버 요청을 처리하는 엔진 세션)은 서버가 **AI CLI 를 직접 실행**해서 동작한다.
그래서 서버를 띄운 PC 에 아래 CLI 중 하나 이상이 **설치·로그인**되어 있고, 서버를 실행하는 **같은 사용자 계정**의 터미널에서 `claude`·`codex` 명령이 실행되어야 한다.
CLI 가 없거나 로그인하지 않았으면 [세션 시작] 이 실패한다(편집·내보내기는 CLI 없이도 된다). 설치한 뒤에는 PATH 가 반영되도록 **서버를 재시작**한다(`python3 studio/service.py restart`).

<details open>
<summary><b>Claude Code</b> (기본) — <code>claude</code></summary>

```powershell
# Windows PowerShell
irm https://claude.ai/install.ps1 | iex
# 또는 WinGet
winget install Anthropic.ClaudeCode
```

```bash
# macOS · Linux · WSL
curl -fsSL https://claude.ai/install.sh | bash
# 또는 Homebrew(macOS) / npm(Node.js 22 이상)
brew install --cask claude-code
npm install -g @anthropic-ai/claude-code
```

```bash
claude --version     # 설치 확인
claude               # 처음 실행 → 브라우저 로그인 → /exit
claude -p "Reply with exactly: OK" --output-format json --max-turns 1   # 서버가 부르는 방식(비대화형) 확인 - "result": "OK"
```

자세히: [docs/claude-install.md](docs/claude-install.md)(PATH·서버에서 쓸 때·문제 해결)
</details>

<details>
<summary><b>OpenAI Codex CLI</b> — <code>codex</code></summary>

```powershell
# Windows PowerShell
powershell -ExecutionPolicy ByPass -c "irm https://chatgpt.com/codex/install.ps1 | iex"
```

```bash
# macOS · Linux
curl -fsSL https://chatgpt.com/codex/install.sh | sh
# 또는 npm / Homebrew(macOS)
npm install -g @openai/codex
brew install --cask codex
```

```bash
codex --version         # 설치 확인
codex login             # ChatGPT 계정 로그인(API 키: codex login --with-api-key)
codex login status      # 로그인 확인
```

**Windows 주의**: npm·chocolatey 로 깐 `codex.exe` 는 명령 실행 보조 파일이 없어 세션이 아무 명령도 못 한다 — **Codex 데스크톱 앱**을 설치하면 엔진이 앱의 `codex.exe` 를 자동으로 쓴다.
자세히: [docs/openai-codex.md](docs/openai-codex.md)
</details>

세션 시작 창에서 AI(`claude`·`codex`)와 모델을 고른다. 다른 AI(Gemini CLI·Cursor 등)는 [세션 시작] 대신 직접 연 세션으로 쓴다 — [docs/ai-editing.md](docs/ai-editing.md).

## 여러 작업 공간을 함께 운영

엔진은 **실행 코드와 디자인 템플릿**을 제공하고, 각 폴더·저장소는 `nexa-slide.json` 에서 **고르기만** 한다(포트·템플릿·글꼴 프리셋·브랜드 파일·경로) — 디자인 값은 저장소에 두지 않는다([docs/templates.md](docs/templates.md)).

```
D:\Projects\
├─ nexa-slide\                 엔진(이 저장소) — 한 벌만 clone
├─ repo-A\slides\  nexa-slide.json {"port": 5600, …} + nexa.py   ← repo-A 에서 연 Claude 세션이 감시
└─ repo-B\deck\    nexa-slide.json {"port": 5610, …} + nexa.py   ← repo-B 에서 연 Claude 세션이 감시
```

- 작업 공간마다 포트가 다르면 서버를 함께 띄울 수 있다. 같은 포트·같은 작업 공간의 두 번째 서버는 거부한다(`--port auto` 는 빈 포트를 찾는다).
- **작업 공간 하나 = 서버 하나 = 요청 감시 하나 = Claude 세션 하나.** 상태 파일(`out/.studio/`)이 작업 공간마다 따로라 서로 섞이지 않는다.
- `python3 <작업 공간>/nexa.py start | stop | restart | status | url` — [docs/operation.md](docs/operation.md#여러-작업-공간)
- **포트 하나로**: 시작 페이지(허브, 5599)에서 열면 `http://127.0.0.1:5599/w/<이름>/` 로 그 작업 공간의 Studio 를 쓴다 — 허브가 각 서버로 넘겨 주고, 꺼져 있으면 띄운다(설정 포트가 겹치면 빈 포트로).
  `nexa.py start` 로 띄운 서버가 있으면 그 서버를 그대로 쓴다 — [docs/operation.md](docs/operation.md#허브-중계--포트-하나5599로-여러-studio)

## 구조

```
nexa-slide/
├─ studio/                 엔진 — 이 폴더만 있으면 어디서든 동작(작업 공간은 --workspace 로 지정)
│   ├─ server.py           로컬 서버(정적 파일 + API + /w/<이름>/ 중계) ├─ index.html · studio.js   슬라이드 편집기
│   ├─ hub.py · paths.py   시작 페이지 동작 · 기준 폴더·사용자 설정 ├─ home.html · menu.js     시작 페이지 · 기본 메뉴(i18n.js 표시 언어 · lightbox.js 첨부 미리보기)
│   ├─ common.py           작업 공간·설정 해석, 공용 규칙      ├─ render.js                요소 → HTML 렌더러
│   ├─ layouts.py          레이아웃 빌더 21종                  ├─ slide.html               검증용 1:1 슬라이드
│   ├─ build_deck.py       content → 덱 JSON                  ├─ (토큰은 templates/<이름>/)
│   ├─ export_pptx.py      덱 JSON → PPTX                     ├─ fonts.css                편집기 글꼴(@font-face)
│   ├─ watch_requests.py   요청 감시 → Claude 세션 전달        ├─ render_pptx.ps1          PowerPoint 렌더(Windows)
│   ├─ compare.py · check_parity.py   일치 검증                └─ install_fonts.ps1        OFL 글꼴 설치(Windows)
│   ├─ service.py · status.py   서비스 시작·중지·상태(작업 공간별 포트)
│   ├─ init_workspace.py    새 작업 공간 만들기(설정·실행기·CLAUDE.md·시작 내용·빈 포트·.env 샘플)
│   ├─ update_launcher.py   예전 작업 공간의 실행기(nexa.py)를 최신 판으로(.env·PC 별 설정 지원)
│   ├─ layout_samples.py    레이아웃 21종과 필드 예시(초안 작성용)
│   ├─ check_layout.py      레이아웃 검사 — 겹침·넘침·최소 글자(pt)·슬라이드 밖·고정폭 정렬
│   ├─ ledger.py · deckdiff.py   변경 원장(decks/.history/<덱>/changes.jsonl) · 덱 비교(장·요소 diff) — docs/change-ledger.md
│   ├─ save_deck.py · check_changes.py   Claude 세션용 저장(원장에 Claude 로) · 비교 규칙 golden 검사
│   ├─ markup_esc.py       슬라이드 글 표기 막기(글 속 * · ** · [[ · {page} 가 표기로 읽히지 않게) - render.js Render.markEsc 와 같은 규칙
│   ├─ templates/          디자인 템플릿 17종 — lecture(기본) · lecture-large · 목적별 4(brief·notice·schedule·proposal) · 검토로 들인 시각 템플릿 11(keynote·archive·blueprint·swiss·editorial·ledger·signal·forest·graphite·casebook·electric). tokens.json · template.json · design/
│   ├─ sheet.html · sheet.js · export_xlsx.py · sheet_import.py · sheet_theme.py · sheet_themes/   시트 화면 · XLSX 내보내기 · 엑셀 가져오기 · 시트 테마 — docs/sheets.md
│   ├─ page.html · page.js · page-render.js · page-flow.js · page_doc.py · page_templates.py   페이지 화면 · 그리기 · 실시간 쪽 나눔 · 형식 검사 · 페이지 템플릿 11종 — docs/pages.md
│   ├─ nexa-text.js · nexa-newdoc.js   공용 글 편집 엔진(페이지 본문 · 슬라이드 글·표 칸) · 새 문서 창(세 종류 템플릿 + 파일 가져오기)
│   ├─ nexa-htmlgrid.js    HTML 표 읽기 공용 낮은 층(칸 자리 · 칸 글 · CSS 색 · 선 · 출처 - 슬라이드 · 페이지 · 시트 붙여넣기가 같이 씀 · nexa-clip · nexa-rich · nexa-table 보다 먼저 싣는다)
│   ├─ nexa-format.js · nexa-reqpanel.js   공용 글자 서식 단추(페이지 서식 막대 · 슬라이드 편집 중 서식 줄) · AI 요청 패널 배선(페이지 · 시트)
│   ├─ export_docx.py · import_docx.py · render_docx.ps1   페이지 → DOCX · Word 문서 → 페이지 · Word 로 PDF(Windows)
│   ├─ deckmerge.py        동시 편집 3-way 병합(장·요소 · 탭·셀 · 블록 단위) — docs/collab.md
│   └─ set_fonts.py · gen_tokens_css.py · render_mermaid.py
├─ example/                예제(데모 원본) - 서버는 엔진 안에서 열지 않고 시작 페이지 "데모"가 기준 폴더로 복사해 연다
├─ starters/               시작용 내용 — 템플릿 유형 15종(정기 보고·결정 요청·IR·전략·리서치·피치·제안·사례·캠페인·컨설팅·강의·교육·수업·정책·강연, 기본 구성) + 직접 쓴 예시 6종(강의 교안·일정·회고·공지·RFP 발주/응답) (init_workspace.py --starter)
└─ docs/                   설치 · 설정 · 서버 · 운영 · 세션 연결 · 덱 형식 · 편집기
```

**작업 공간**은 덱을 만드는 쪽(교재·발표 저장소)의 폴더다. 엔진은 작업 공간의 `nexa-slide.json` 을 읽어
`content/`·`decks/`·`out/`·브랜드(로고)·토큰을 찾는다. 엔진과 내용이 분리되어 있어 엔진만 업데이트할 수 있다.

새로 만들 때 고른 폴더는 **저장소 관리 기준 폴더(루트)**다 — 기초 자료를 모아 정리하고 필요하면 관련 소스도 개발한다(구조 자유).
슬라이드는 그 자료를 근거로 그 아래 **`slides/`**(이름은 바꿀 수 있음 — `--slides-dir`)에서 만든다. nexa-slide 가 만드는 폴더는 이것 하나이고,
루트에는 `SLIDES.md`(개념·서버 실행), 저장소 표식 `.nexa-slide.json`(`{"workspace": "slides"}` — 열기·도구가 작업 공간 폴더를 찾는다)과,
없을 때만 `CLAUDE.md`·`AGENTS.md` 를 둔다([docs/new-project.md](docs/new-project.md#2-작업-공간-만들기)).

**여러 PC 에서 같은 저장소**를 쓸 때 PC 마다 다른 값은 커밋하지 않는 파일로 주입한다 — `slides/.env` 의 `NEXA_SLIDE_HOME`(엔진 위치, 가장 먼저)과
`slides/nexa-slide.local.json`(포트 등 설정 덮어쓰기). 만들 때 샘플 `.env.example` 과 이 PC 의 `.env` 가 함께 생기고, 다른 PC 는 샘플을 복사해 고친다.
예전 작업 공간은 `python3 slides/nexa.py update_launcher`. 자세히는 [docs/configuration.md](docs/configuration.md#여러-pc-에서-쓰기--pc-별-설정-env--nexa-slidelocaljson).

## 문서

| 문서 | 내용 |
|---|---|
| **[docs/home.md](docs/home.md)** | **시작 페이지·기본 메뉴 — 기준 폴더(OS 문서 폴더), 새로 만들기·열기·데모·템플릿·샘플, 사용자 설정** |
| **[docs/new-project.md](docs/new-project.md)** | **새 폴더·저장소에서 시작하기 — VS Code·Claude Desktop 연결, 슬라이드 초안 작성·검토·내보내기 상세 절차(macOS·Windows 명령)** |
| [docs/install.md](docs/install.md) | 요구 사항, 설치, 글꼴, 새 작업 공간 만들기, 기존 저장소에 붙이기(실행기) |
| [docs/starters.md](docs/starters.md) | 시작용 내용 — 템플릿 유형 15종의 기본 구성 + 직접 쓴 예시 6종, 디자인 템플릿 17종, 공통 작성 규칙, 새 레이아웃 필드 |
| [docs/lecture-starter.md](docs/lecture-starter.md) | 강의 교안 시작용(`--starter lecture-course`) — 구성 순서, 장·절·실습 번호 체계, 각주·노트 규약, 작성 규칙 |
| [docs/templates.md](docs/templates.md) | 디자인 템플릿 — 제공 템플릿, 폴더 구성, 작업 공간이 고르는 것, 바꾸기·새로 만들기 |
| [docs/configuration.md](docs/configuration.md) | `nexa-slide.json` 전 항목·기본값, 작업 공간 찾기 순서, `tokens.json`·글꼴 프리셋 |
| [docs/server.md](docs/server.md) | 서버 실행 옵션, URL 구성, API 전체, 보안 범위, 동시 편집 처리 |
| [docs/auth.md](docs/auth.md) | 허브 로그인·계정(최초 관리자, 역할, 비밀번호 초기화) · 허브↔작업 공간 서버 공유 비밀 · 접근 로그 · 밖에 열 때 권장 |
| [docs/server-admin.md](docs/server-admin.md) | 운영자용 절차 — 처음 띄우기, 인증 판으로 올리기, 매일 운영, 사용자 관리, 복구, 자동 시작, 백업, 점검표 |
| [docs/mechanism.md](docs/mechanism.md) | 동작 원리(그림) — 구성도, 로그인·중계·수동 세션·웹 세션 시퀀스, 웹 세션 상태도, 상태 파일 위치, 알려진 한계 |
| [docs/dev/web-session-design.md](docs/dev/web-session-design.md) | 웹 AI 세션 설계(B 단계) — 턴 실행 모델, 어댑터, 권한, 설정, API, 수명, 결정 기록 |
| **[docs/change-ledger.md](docs/change-ledger.md)** | **변경 원장 - 편집기·Claude·빌드·외부의 모든 변경을 덱당 1,000건 보존, 출처 배지·최근 수정 대상·되돌리기, `save_deck`** |
| [docs/operation.md](docs/operation.md) | 일상 운영 — 빌드·내보내기·렌더·비교, 백업·복원, 포트·프로세스 점검, 문제 해결 |
| **[docs/ai-editing.md](docs/ai-editing.md)** | **새로 만든 작업 공간에서 AI 로 고치기 — Claude Code(터미널·VS Code·Desktop)·그 밖의 AI(Codex·Gemini CLI·Cursor) 연결, 요청·초안·마무리 과정** |
| [docs/claude-session.md](docs/claude-session.md) | Claude Code 세션 연결 — 상시 감시(Monitor), 세션 상태 표시, 지금 보내기, 처리 규약(`save_deck` 으로 저장) |
| [docs/claude-install.md](docs/claude-install.md) | Claude Code 설치·로그인 — 운영체제별 설치, 비대화형 실행 확인, 서버에서 쓸 때(같은 사용자·토큰) |
| [docs/openai-codex.md](docs/openai-codex.md) | OpenAI(Codex CLI)로 쓰기 — 설치·로그인, 수동 세션(1회 대기 반복), 웹 세션 서비스 유형 |
| [docs/fonts.md](docs/fonts.md) | 글꼴 — 기본 세트(엔진)와 작업 공간 전용 글꼴(`fonts/` · `fontPresets`), 편집기 글꼴 창, `install_fonts` |
| [docs/slide-types.md](docs/slide-types.md) | 슬라이드 유형 54개 — 목적·구성 기준, 고를 신호, 초안·요청 처리의 장 선별 기준, 편집기 "유형으로 추가" |
| [docs/deck-format.md](docs/deck-format.md) | 덱 JSON·요소 모델, content 형식, 레이아웃, 인라인 강조, 각주 규칙 |
| [docs/editor.md](docs/editor.md) | 슬라이드 편집기 조작(새 문서 창 · 보이는 서식으로 글 편집), 화면↔PPT 일치 규칙, 알려진 한계 |
| **[docs/sheets.md](docs/sheets.md)** | **시트 문서(`kind: sheet`) — 형식, 요청, API, 시트 테마, 엑셀 가져오기, 시트 → 슬라이드 연결, XLSX 내보내기** |
| **[docs/pages.md](docs/pages.md)** | **페이지 문서(`kind: page`) — 기본 켬·끄는 법, 만들기·템플릿, 편집·표, 실시간 쪽 나눔, 도형·글 상자, 다단, 각주, DOCX·PDF 내보내기·인쇄, Word 가져오기, 동시 편집, AI 요청** |
| [docs/collab.md](docs/collab.md) | 동시 편집 — 3-way 병합(`PUT ?merge=1`)·실시간 갱신·함께 보는 사람·AI 제안 부분 수락, 단계별 결과 |
| [docs/research/](docs/research/genspark-ai-slides.md) | 참고 조사 — Genspark AI Slides 실측(진행 과정·저장 구조·편집 화면·레이아웃 검사 원문) |
