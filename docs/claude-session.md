# Claude Code 세션 연결

편집기에서 남긴 요청 메모를 Claude Code 세션이 **바로** 받아 처리하게 하는 방법이다.

> 작업 공간을 만든 직후의 연결 순서, Claude 가 아닌 AI 도구(Codex CLI·Gemini CLI·Cursor 등) 연결, 고치기 반복 과정은 [ai-editing.md](ai-editing.md).
> **웹 세션**(허브에서 [세션 시작] — 서버가 `claude -p` 를 턴마다 실행, 같은 규약·같은 파일·같은 표시)은 [dev/web-session-design.md](dev/web-session-design.md). 웹 세션이 살아 있으면 아래 수동 감시는 `{"event":"refused","reason":"web-session"}` 으로 거절된다(`--takeover` 로도 서버를 끊지 않는다) — 허브나 세션 칩에서 끊은 뒤 시작한다.

```
편집기 ──(요청 남기기 / 지금 보내기)──▶ decks/<id>.requests.json · out/.studio/flush.json
                                              │
                    watch_requests.py --stream (세션이 Monitor 로 실행, 1초마다 확인)
                       │  ├─ 하트비트 → out/.studio/session.json ──▶ /api/session ──▶ 편집기 "세션 연결됨"
                       │  └─ 요청 묶음 → JSON 한 줄 출력
                       ▼
               Claude Code 세션(알림) ──▶ request_status working → save_deck(덱 수정) → request_status done --reply
                                              │
                                     편집기가 2초 안에 덱·요청 다시 불러옴
```

## 1. 감시 시작 (세션에서)

Claude Code 의 **Monitor** 도구로 상시 스트림을 건다. 표준 출력 한 줄 = 알림 하나.

```
Monitor
  command:     python3 <엔진>/studio/watch_requests.py --workspace <작업 공간> --stream --takeover --label "<세션 이름>"
  description: nexa-slide 요청 (<작업 공간>)
  timeout_ms:  1800000          # 최대 30분 — {"event":"ttl"} 또는 만료 알림이 오면 같은 명령으로 다시 건다
```

실행기를 쓰는 저장소라면 `python3 <작업 공간>/nexa.py watch_requests --stream`.

**가장 쉬운 방법**: 그 작업 공간 폴더(CLI) 또는 저장소 루트(VS Code)에서 연 Claude Code 세션에 **`/nexa-slide-session`** 한 줄 — 위 Monitor 명령을 모델 ID(`--agent claude --model <자기 모델>`)와 함께 걸고 요청 처리 규약을 따른다(명령 파일은 `init_workspace`/`update_launcher` 가 둔다, [home.md](home.md) 수동 엔진 세션). 웹 세션이 맡고 있으면 `refused` — 시작 페이지·Studio 의 [세션 중지] 뒤 다시. 서버 작업(엔진 요청 큐)은 `/nexa-slide-server`.
**Codex CLI** 에서는 같은 폴더의 스킬 **`$nexa-slide-session`** · **`$nexa-slide-server`**(`.codex/skills/`, 0.22.22)가 같은 일을 한다 — Monitor 가 없어 1회 대기 명령(`watch_requests --ttl 600` / `watch_engine_requests --wait --ttl 600`)을 반복한다([openai-codex.md](openai-codex.md) 3절). 작업 공간 세션이 엔진에 넘긴 요청은 **승인 대기**로 들어가고, 그 세션은 스스로 승인 · 거절하지 못한다(`engine_request approve · reject` 는 작업 공간 안에서 거부 - 0.25.131). 승인은 시작 페이지 서버 작업 카드의 관리자 또는 수동 엔진 세션의 사용자가 한다.

- `--stream` 은 기본 **1780초(`--ttl`) 뒤 스스로 끝나며** `{"event": "ttl"}` 한 줄을 낸다. Monitor 가 만료되면 셸만 끝나고
  python 이 남아 하트비트만 쓰는 "가짜 연결"(편집기는 연결됨인데 요청이 어디에도 가지 않음)이 생기기 때문이다(Windows 실측).
  0.21.14 부터는 감시가 표준 출력의 읽는 쪽(Monitor 를 건 세션)이 닫힌 것을 보고 스스로 끝나므로(`procutil.StdoutWatch` — 몇 초 연속 + 실제 한 줄 쓰기 실패일 때만) 세션·VS Code 가 닫혀도 고아가 남지 않는다. 시작 페이지 카드·Studio 의 [끊기]/[세션 중지]로 밖에서 끝낼 수도 있다.
- 다시 건 감시는 아직 `open` 인 요청을 한 번 더 내보낸다(답을 기다리는 것 포함) — 이미 물어 둔 것이면 다시 처리하지 않는다.
- `--takeover`: 같은 작업 공간에 살아 있는 이전 감시(위와 같이 남은 것 포함)를 끝내고 넘겨받는다. 다시 걸 때 붙여 둔다.
- Monitor 를 쓸 수 없는 환경: 1회 모드(`--stream` 없이)를 Bash 백그라운드로 실행한다. 요청이 생기면 목록을 출력하고 끝나므로, 처리 후 다시 건다.
- 세션을 닫거나 Monitor 가 만료되면 하트비트가 끊겨 편집기에 몇 초 안에 "세션 연결 없음"이 뜬다. 그동안 남긴 요청은 파일에 남아 있다가 다음 감시 때 전달된다.

## 2. 이벤트 형식

```json
{"event": "requests", "reason": "quiet", "count": 2,
 "items": [{"deck": "ch00", "id": "r2026…", "slide": "s05", "element": "e03", "text": "표를 두 장으로"}]}
```

| reason | 언제 |
|---|---|
| `quiet` | 마지막 변경 뒤 `--quiet`초(기본 3) 동안 조용할 때 — 메모를 이어 남길 시간을 준다 |
| `flush` | 편집기 "지금 보내기" — 기다리지 않고 바로. 새 요청이 없으면 열린 요청 전체를 다시 보낸다 |

한 번 보낸 요청은 내용이 바뀌거나 다시 열릴(done → open) 때까지 다시 보내지 않는다.

요청 상태는 `draft`(편집기 초안 — 감시가 보내지 않음) → `open`(보냄) → `working` → `done`. 편집기 "요청 N개 보내기"가 초안을 open 으로 바꾸고 즉시 전달한다.

편집기 요청 칸(세 화면 같다 · 0.25.137): **Enter = 모아 두기**(`draft` - 감시가 보내지 않는다) · **Ctrl+Enter = 바로 보내기**(`open`) · Shift+Enter = 줄바꿈. 모아 둔 것은 입력 칸 아래 막대의 '요청 N개 보내기'로 한꺼번에 `open` 이 된다(지우기 = 확인 뒤 모아 둔 것만 버림 · 슬라이드도 같은 막대 0.25.141).
요소를 **여러 개** 고른 채(Shift/Ctrl+클릭·범위 선택) 남긴 메모에는 `elements: ["e03", "e05", …]` 가 붙고 `element` 는 그 첫 요소다 — 세션은 `elements` 모두를 대상으로 처리한다(`draft_deck --element e03,e05`).
그리기 모드 요청에는 `region` 이 붙는다 — 슬라이드 좌표(1280×720): `{"kind": "rect", "box": [x, y, w, h]}` · `{"kind": "pen", "points": [[x, y], …], "box": [...]}` · `{"kind": "pin", "points": [[x, y]]}`.
영역 요청은 그 좌표와 겹치는 요소들을 대상으로 처리한다(`element` 는 null).
**시트 문서**(덱 JSON `"kind": "sheet"`, 시트 화면 `sheet.html`)의 요청은 `slide` = 시트 탭 id, `range` = 고른 셀 범위(`A1`·`B2:D5`)다 — 세션은 그 탭의 `cells` 를 고친다
(`draft_deck <덱> --slide <탭> --range <범위>` 가 줄 번호를 알려 준다). 형식은 [sheets.md](sheets.md).
**페이지 문서**(`"kind": "page"`)는 장이 없고 본문이 `blocks` 목록이다 — 요청의 `slide` 는 블록 id 이거나 비어 있다. 있던 블록 `id` 는 바꾸지 않고, 저장은 같은 `save_deck`(서버와 같은 형식 검사, `studio/agents/turn_prompt.md` 의 페이지 문단). 형식은 [pages.md](pages.md). 페이지 편집기의 요청 패널([AI 요청])이 보내는 대상은 블록 id 다 - `slide` = `element` = 고른 첫 블록, 여러 블록이면 `elements`(선택이 걸친 맨 위 단계 블록 목록, 50개까지), 표 칸 안이면 그 표, 문서 전체(고른 블록이 없거나 패널의 "문서 전체" 체크)면 `slide` 는 null 이고 `element`·`elements` 는 없다. 후속 요청은 `parent`. 페이지 문서에는 제안 저장(`--propose`)을 쓰지 않는다.
시트에서 그림·도형을 고른 요청에는 `element`·`elements` = 그 탭 `drawings` 의 그림·도형 id 가 붙는다(도형은 `type: "shape"` · `id` 필수 · **저장할 때 형식 검사** - 끄는 값은 필드를 빼고 선 · 화살표에는 채움·회전·글을 두지 않는다 · 틀리면 `save_deck` 이 "시트 형식이 아니다 - …" 로 멈춘다 - 규칙 표는 sheets.md)(`drawings[].id`, 없으면 `src` 파일 이름에서 확장자를 뺀 것, 그것도 없으면 `img<순번>` - 1부터). 세션은 그 그림(`at`·`dx`·`dy`·`w`·`h`·`src`)을 고친다.
**후속 요청**(편집기 [후속 요청])이면 `parent`(바로 앞 요청 id)·`thread`(대화의 뿌리 요청 id)와 `context: [{id, status, text, reply, attachments?}…]` 가 붙는다 — 같은 대화의 앞선 요청·답이 오래된 순(최근 6개, 항목당 800자, 첨부는 경로만)이고 이번 요청은 항목 자신의 `text` 다. 대상(`slide`·`element`·`region`)은 따로 주지 않으면 원 요청에서 물려받는다. 앞선 요청의 상태는 바꾸지 않는다.

**첨부**가 있으면 `attachments: [{path, name, type, size}]` 가 붙는다 — 편집기에서 클립보드 그림(Ctrl+V)·끌어다 놓기·📎 로 올린 파일로, 작업 공간 안 `out/attach/<덱>/…` 에 있다(git 제외).
세션은 **먼저 Read 로 열어 본다**(그림은 내용을 보고, 글 파일은 읽어서) — 참고 디자인·캡처·손그림·자료. 그림을 슬라이드에 넣는 요청이면 `image` 요소의 `src` 에 그 경로를 그대로 쓴다.
PPTX 첨부는 Read 로 열리지 않으므로 `nexa.py import_pptx <파일>` 로 꺼낸다(단순한 PPT 는 `--deck <id>` 로 바로 덱으로 — 글·글머리·표·그림·차트·도형이 원본 위치·크기로 들어오고 글자 색·글꼴은 템플릿 기본, 그 뒤 편집기나 '레이아웃 고치기'로 다듬는다. 0.26.10 부터 표는 병합(`merge`)·칸 선(`borders` - 맞닿은 변은 위·왼쪽 칸에 한 번)·칸 채움(`cellFill`)·열 폭(`colMode: manual`)·행 높이(`rowH`)·글자 크기까지, 칸 글의 문단은 `\n`·굵게는 `**…**`. 칸 선이 하나라도 있는 표는 `header: false`. 글자 없는 사각형·둥근 사각형·타원·프리셋 도형·연결선도 원본 채움·테두리·회전·화살 머리와 함께 `rect`·`ellipse`·`shape`·`line`/`arrow` 요소로 들어오고, 그 도형에 단 PPTX 댓글은 그 요소에 붙는다)(프리셋 도형은 `shape`(덱 `shape` 요소 종류), 단락 글머리는 `[1.]`·`[•]` 로 표시 — 덱에서는 `marker`/`subMarker` 또는 글 앞에 그대로 적으면 자동 감지된다) — `out/import/<이름>/slides.md`(슬라이드별 제목·본문·표(병합·칸 선·칸 채움 줄 포함)·차트 값·도형 채움·선·화살 머리·댓글·발표자 노트, 도형 위치 1280×720 기준)·`slides.json`·`images/`(그림, `src` 에 그대로). 덱으로 자동 변환하지는 않고 세션이 읽어 알맞은 장(`slide_types`)으로 옮긴다.
Word(.docx)·Excel(.xlsx/.xlsm)·PDF 첨부는 `nexa.py import_doc <파일>` — `out/import/<이름>/content.md`(Word: 제목 수준·문단(굵게)·목록 수준·표·각주·그림 / Excel: 시트별 표(날짜 변환, 계산값이 없으면 수식)·병합·숨긴 시트·차트 계열 값 / PDF: 책갈피·쪽별 글·표·그림)·`content.json`·`images/`. Word·Excel 은 추가 설치 없이, PDF 는 PyMuPDF(`pip install pymupdf`)가 있으면 글·표·그림, pypdf 만 있으면 글만, 둘 다 없으면 내장 읽개(`studio/pdf_text.py`, 설치 없음)로 글·책갈피·JPEG 그림(표 구조·암호 걸린 PDF·ToUnicode 없는 글꼴은 못 읽는다 - 그때는 pymupdf 설치). 옛 형식(.doc·.xls·.ppt)은 새 형식으로 저장해 다시 올린다. 입력·출력은 작업 공간 안만(저장소 루트 접근 세션이면 그 루트까지).

**페이지 문서에 Word 첨부를 서식째 넣기**: 분석만 하면 위의 `import_doc`(content.md), 내용을 이 페이지 문서에 넣어야 하면 `nexa.py import_docx <파일> --blocks` - 문서를 만들지 않고 같은 형식의 블록을 `out/import/<이름>/page.json`(`title`·`page`·`styles`·`blocks`)에 꺼낸다(그림은 `assets/images/` 에 꺼내 `src` 가 그대로 쓰인다 · Word 의 떠 있는 도형·글 상자(`objects`)는 지금 page.json 에 들어가지 않는다). 필요한 블록만 사본의 `blocks` 에 넣고, 넣는 블록의 `id` 는 지워 새로 매기게 하며 그 문서에 없는 `style` 이름은 있는 것으로 바꾼다(`studio/agents/turn_prompt.md` 의 페이지 문단).
테마를 바꿔 달라는 요청은 `nexa.py set_template [<이름>]`(목록·선택, [templates.md](templates.md)) — 반영에는 서버 재시작이 필요하므로 웹 세션은 `reply` 에 안내만 한다.

## 3. 처리 규약 (세션이 지킬 것)

요청 1건마다:

1. **받으면 가장 먼저**(읽기·조사 전에 · 묶음이면 요청마다) `python3 nexa.py request_status <deck> <요청 id> working` — 편집기에 "세션 처리 중"이 뜬다. 요청 파일·덱 파일(덱 폴더의 JSON)은 Edit·Write 로 직접 고치지 않는다 - 권한으로 막혀 있다(DR-P25). 서버가 떠 있으면 서버가 잠금 안에서 쓰고, 없으면 도구가 원자적으로 쓴다.
   - 단계가 바뀔 때, 그리고 30초 넘게 걸릴 일 앞에서 한 번 `… <요청 id> --progress "2/4 · 표 고치는 중"`(`n/N · 지금 하는 일` 한 줄) — 카드에 바로 보인다(3.1).
2. `decks/<deck>.json` 을 고친다.
   - **서버가 떠 있으면 `nexa.py save_deck <덱> --from <새 덱 파일> --request <요청 id> --note "…"` 로 저장한다** - 변경 원장에 "Claude(정확)" 로 남고
     백업과 **병합 저장**도 서버가 한다([change-ledger.md](change-ledger.md) · [collab.md](collab.md) 1단계) — **사본(draft_deck)을 만든 뒤** 편집기가 저장했으면
     덮지 않고 요소·셀 단위로 합치고, 같은 곳을 사람과 다르게 고쳤으면 **사람의 값이 남는다**. 그때 출력의 "충돌 n건" 줄을 reply 에 알린다.
     종료 코드 2(병합할 수 없음)면 draft_deck 부터 다시 한다. `--no-merge` 는 예전처럼 409, `--force` 는 사람의 변경을 지우니 꼭 필요할 때만.
   - **큰 변경은 `--propose`**(요청 글에 "제안" · 장 여러 개 재구성·삭제): 파일에 쓰지 않고 제안으로 남긴다([collab.md](collab.md) 3단계 첫 조각).
     사용자가 요청 카드에서 장(탭)마다 골라 받고, 받을 때 그 사이 바뀐 것과 병합된다. reply 에 "제안을 남겼습니다(n곳)".
     서버가 없을 때만 직접 쓴다(그때도 `save_deck` 이 원자적으로 쓰고 원장 줄을 남긴다). 파일을 직접 덮어쓰면 "Claude 추정" 또는 "외부" 로 기록된다.
   - 요소 `id` 는 유지.
   - 대상은 `slide`(슬라이드 id)·`element`(요소 id, 슬라이드 안에서 유일)로 찾는다.
   - 새 슬라이드는 `layouts.build_slide()` 로 만들어 끼우면 모양 규칙이 지켜진다.
   - 내용 원본을 함께 관리한다면 `content/<deck>.json` 에도 같은 변경을 옮긴다(다음 build 때 사라지지 않게).
3. `request_status <deck> <요청 id> done --reply "무엇을 했는지 한두 문장"` - 여러 줄이거나 `< > | &` 가 든 답은 `--reply-file <파일>`(Windows python 래퍼가 인자를 자른다 - 잘린 값은 거부된다).
4. 할 수 없거나 확인이 필요하면 `request_status <deck> <요청 id> open --reply "질문"` - `open` 그대로 두고 답에 질문을 적는다. **사용자에게 고르게 하거나 묻는 reply 면 `done` 으로 하지 않는다**(웹 세션은 질문으로 끝나는 reply 인데 `done` 이면 경고 이벤트를 남긴다). 사용자는 편집기 **[후속 요청]** 으로 답하고, 그 답은 아래 `context` 가 붙은 새 요청으로 온다.

요청 파일은 서버도 쓰므로, 읽고-고치고-쓰기 사이가 길지 않게 한다(편집기가 그사이 새 요청을 추가했을 수 있다 — 쓰기 직전에 다시 읽어 합친다).

### 3.1 단계 시각과 진행 메모

요청 한 건이 어느 단계인지 요청 항목에 남는다. 시각은 쓰는 쪽(서버·도구)이 상태가 바뀔 때 스스로 찍는다 - `POST update` 로 보낸 값은 버린다.

| 필드 | 언제 |
|---|---|
| `sentAt` | 초안 → 대기, 또는 처음부터 대기로 추가 |
| `deliveredAt` · `deliveredTo {kind: manual\|web, label}` | 감시(수동)·웹 세션이 세션에 넘긴 직후. `status` 와 `updated` 는 그대로다(착수와 구분). **첫 전달 시각을 지킨다** - 감시를 다시 걸어 같은 요청이 또 나가면 `deliveredTo` 만 바뀌고, 값이 같으면 파일을 쓰지 않는다 |
| `startedAt` · `doneAt` | `working` · `done` 이 된 때 |
| `reopenedAt` | 사용자가 `done` 을 다시 연 때([다시 열기]). 다음 완료 뒤에도 남고, 또 다시 열면 새 값 |
| `askedAt` | 세션이 답을 적어 `open` 으로 둔 때(`request_status … open --reply "질문"`). 사용자가 후속 요청으로 답하거나 다시 보내거나, 착수·완료하면 지운다. 턴이 끝나도록 처리하지 못해 서버가 되돌린 것은 질문이 아니라 찍지 않는다 |

다시 `open` 이 되면 `deliveredAt`·`deliveredTo`·`startedAt`·`doneAt` 을 지운다. 대기 중인 요청의 글을 고치면(`POST update` 의 `text`) `deliveredAt`·`deliveredTo` 만 지운다 - 감시가 고친 글을 다시 내보낼 때 새로 찍힌다. 화면의 접수 시각은 `created`·`sentAt`·`reopenedAt` 가운데 가장 늦은 것이다. 이 필드들은 재전송 지문(`request_key`)에 들어가지 않는다.

처리 중 메모는 `python3 nexa.py request_status <deck> <요청 id> --progress "2/3 · 검사 중"`(또는 `--step 2 --total 3`)로 남긴다 - 200자 한 줄, 상태·답은 바뀌지 않는다.
요청 파일이 아니라 `out/.studio/live.json` 에 쓰고, `done`·`open` 이 되면 지워진다. `GET /api/requests/<덱>` 의 항목에 `live {text, step, total, t, by, act?}` 로 합쳐 나오고,
`/api/version/<덱>` 과 SSE `version` 의 `live` 값이 바뀐다(`requests` 판은 그대로라 요청 목록을 다시 읽을 신호가 따로 있다).

- **웹 세션의 자동 신호**: 턴이 도는 동안 서버가 지금 쓰는 도구를 그 턴의 요청들에 `live.act {name, summary, t}` 로 적는다(3초에 한 번까지 · 요약은 첫 줄 200자). 세션이 적은 `text`·`step`·`total` 은 덮지 않고 `t`(마지막 신호)만 새로 한다. 턴이 끝나면 지운다. 화면은 `text` 가 없을 때만 도구를 흐리게 보인다.
- **수동 세션의 활동**: 훅(`session_hook.py`)이 감시 담당 세션을 작업 중으로 적어 두었으면, 처리 중 요청의 마지막 신호가 5분을 넘어도 색을 바꾸지 않고 "세션 작업 중"을 붙인다. 훅이 없으면 신호 시각만으로 본다.
- **엔진 요청으로 넘긴 것**: `engineRequest` 가 있고 세션이 답을 적어 `open` 으로 둔 요청은 "엔진 반영 대기 · 서버 작업 #n" 으로 보인다. 그 엔진 요청이 적용되면 다시 열려 전달되고, 거절되면 "답을 기다리는 중"이 된다.

## 4. 편집기 표시

| 위치 | 표시 |
|---|---|
| 머리줄 세션 칩 | 초록 "세션 연결됨" / 파랑 "세션 처리 중 n" / 회색 "세션 연결 없음". 마우스를 올리면 세션 이름·마지막 확인 시각·대기·처리 중 수 |
| 머리줄 "요청 보내기 (n)" | 열린 요청이 있을 때만 보인다 — 누르면 즉시 전달(flush) |
| 요청 탭 | 상태 칩 대기·처리 중·완료, 단계 줄(접수 → 전달 → 착수 → 완료 · 경과 · 진행 글 - 3.1), Claude 답변, "지금 보내기 (n)" 버튼, 연결 여부 안내 |
| 썸네일 | 슬라이드별 열린 요청 수 · 내 편집이 아닌 변경 "변경 N" |
| 변경 탭 | 원장 - 세션이 바꾼 장·요소가 Claude 배지(정확/추정)와 요청 id 로 남는다 |

연결 판정: 하트비트가 `interval × 4 + 2`초(기본 6초) 안에 갱신되면 연결됨.

## 5. 웹 세션 — 서버가 세션을 띄운다

터미널을 열지 않고 **허브(시작 페이지)나 Studio 의 세션 칩에서 [세션 시작]** 을 누르면, 그 작업 공간 서버가 AI CLI(`claude` 또는 `codex`)를 **요청 묶음마다 한 턴씩** 실행해 위 규약 그대로 처리한다(`studio/wsession.py`, 설계 [dev/web-session-design.md](dev/web-session-design.md)).

| | 수동 세션(1~5절) | 웹 세션 |
|---|---|---|
| 시작 | Claude Code 세션에 `/nexa-slide-session`(= Monitor 로 `watch_requests --stream --agent claude --model …`) | 허브 최근 작업 [세션 시작] / Studio 세션 칩 ▾ → "웹 세션 시작…"(에이전트·모델 선택, 서버가 꺼져 있으면 허브가 먼저 띄움) |
| 요청 전달 | Monitor 알림 → 세션이 처리 | 서버가 같은 판정(`requests_core`)으로 묶음을 만들어 `claude -p`(stdin 프롬프트 = `studio/agents/turn_prompt.md` + 요청 JSON)를 실행 |
| 권한 | 작업 공간 `.claude/settings.json`(사람이 승인 창에서 판단) | 엔진 권한 템플릿(`agents/permissions.json` workspace+web)을 `--settings` 로, `--restricted --permission-mode dontAsk` — 작업 공간 안 Read/Edit/Write 와 `python3 nexa.py …` 만. 물음은 모두 거절. **웹 검색**은 기본 막힘 — 관리자가 전역 `sessionAllowWeb` 을 켜고 시작 창에서 "이 세션에 웹 검색 허용"을 고른 세션(claude 만)에서만 `WebSearch`·`WebFetch` 가 열린다(칩·세션 줄에 "웹 허용", 접근 로그 `session.start:…:web`, 턴 로그에 요청 URL). 그 세션의 턴 프롬프트에는 출처 URL 기록·수집 자료는 작업 공간 **루트** `research/<주제>.md`(`content/` 안이 아님 — 거기는 덱 원본) 보관·검색어에 내부 정보 금지 규칙이 덧붙는다. **git·저장소 루트**도 같은 틀 — 전역 `sessionAllowGit`·`sessionAllowPush`·`sessionRepoRoot` 를 켜고 시작 창에서 고른 세션만 git 기록(`add`·`commit`·`switch`·`merge`…)·push·저장소 루트 문서 읽기·쓰기(`--add-dir`)가 열린다. 강제 push·`reset --hard`·`clean`·`rebase`·`config`·`remote`·`git -C`·`restore` 등은 켜도 거절. 커밋 작성자는 이 PC 의 git 사용자, 메시지 끝에 `Requested-by: <세션 시작 사용자>` 트레일러. git 이 대화형으로 묻지 않게 `GIT_TERMINAL_PROMPT=0`·`GCM_INTERACTIVE=never`·`GIT_MERGE_AUTOEDIT=no` |
| 저장 | `save_deck` | 같다 — `draft_deck`(사본+줄 번호) → Edit → `save_deck --from`. 원장 `actor.user` = 세션을 시작한 사용자 |
| 못 고치는 파일 · 못 부르는 도구(0.25.133) | 덱 폴더 JSON(`decks/*.json` - 덱 · 요청 파일, 0.25.174 DR-P25)만 막음 - 나머지는 사람이 판단 | `nexa.py` · `.env` · `nexa-slide.json` · `nexa-slide.local.json` · `.claude/**` · 서버 상태 파일 · 덱 폴더 JSON 은 고치지 못한다(설정은 `set_fonts` · `set_template` 같은 도구로). 실행기는 `studio/agents/session_tools.json` 의 도구만 부르고, 관리 명령(auth · engine_deploy · service · update_launcher · init_workspace · install_fonts …)은 거절된다 - 글꼴 설치는 사용자가 터미널에서. 관리자가 연 세션은 등록된 추가 읽기 폴더를 읽고(`sessionAllowSources`) 등록 도구를 `nexa.py tool <이름>` 으로 돌린다(`sessionAllowTools`) - [dev/session-hardening.md](dev/session-hardening.md) |
| 표시 | 칩 "세션 연결됨" | 칩 "웹 세션 · 모델 · 사용자", 칩 메뉴의 진행 패널(SSE: 턴 시작·도구·글·턴 끝·경고), 턴 로그, 모델 바꾸기(실행 중이면 턴이 끝난 뒤), 세션 중지 |
| 끝 | 세션 종료·Monitor 만료 | [세션 중지]·유휴 `sessionIdleMinutes`(60분)·서버 종료 — 실행 중 턴의 프로세스 트리까지 끝낸다. 턴 한도 `sessionTurnMinutes`(20분) |
| 함께 쓰기 | 웹 세션이 살아 있으면 `watch_requests` 는 `{"event":"refused","reason":"web-session"}` (`--takeover` 로도 서버를 끊지 않는다) | 수동 감시가 살아 있으면 시작을 거절한다 |

- **세션 식별자**: 웹 세션은 시작할 때 claude 세션 ID(UUID)를 정해 첫 턴을 `--session-id` 로 만들고 이후 `--resume` 한다(표시 이름 `nexa-slide workspace: <폴더> #<ID 앞 8자리>` — `claude --resume` 목록에서 이 이름으로 보이고 `#56e85d12` 처럼 검색할 수 있다). 시작 페이지 세션 줄·서버 작업 카드·Studio 세션 칩 메뉴에 `ID 1a2b3c4d`(앞 8자리)가 보이고, 누르면 확인 명령 `cd "<폴더>"; claude --resume <ID>` 를 복사한다(첫 턴이 끝나야 열린다 · 웹 세션이 도는 중에 이어 쓰면 대화가 섞이니 보기만, 또는 세션 중지 뒤에). `/api/session`·`/api/wsession` 의 `sessionId`·`cwd`.
- **접속 프로필**(0.25.187 · DR-P38~P43): 시작 창 = AI(에이전트 · 모델) + 프로필 카드 + '이 작업 공간 기본으로 저장'. `작업 공간`(작업 공간 폴더만 · 웹 · Git · 등록 도구 ✕ - 기본) / `프로젝트`(저장소 전체 읽기 · 쓰기 · 웹 검색 · 커밋+push · 등록 도구 - 요청 묶음마다 커밋 하나 + 바로 push) / `전체`(+ PC 전체 읽기 · 쓰기는 저장소 안 · 비밀 자리는 읽기도 막음 · `--restricted` 그대로 + `--add-dir` 에 드라이브 뿌리(C:\ · D:\ … - 0.25.190 · DP-P80: 제한 모드를 풀면 사용자 · 작업 공간 설정의 '항상 허용'이 합쳐짐) · 실제 CLI 에서 드라이브 뿌리를 받는지 확인은 사용자 몫). 프로젝트 · 전체는 claude 전용 · 허브 관리자 + 이 PC 직접 접속만 · 상한 `sessionProfileMax`. 실행할 수 있는 명령 = 정해진 명령(nexa.py · git 커밋 · push - 강제 push · 되돌리기는 늘 막음) + 관리자가 등록한 도구. 서버 작업(엔진) 세션은 '기본 · 개발' 프로필 - 개발 = 엔진 저장소 `.claude/settings.json` 의 허용 · 거절 그대로(ask → deny) + PC 전체 읽기 · 웹 검색 · 관리자만 · 시작할 때마다 고름(요청 글이 명령 실행으로 이어질 수 있어 승인된 요청만 처리하는 기존 승인 절차가 관문).
- 처리하지 못한 요청은 서버가 `open` 으로 두고 `reply` 에 "세션이 처리하지 못했습니다: <사유>" 를 적는다(침묵 실패 없음).
- 로그: `out/.studio/sessions/<시작 시각>/turn-N.jsonl`(CLI 출력 원문)·`session.log`, 접근 로그 `event=session.*`. 이 PC 의 동시 웹 세션 수는 `sessionMax`(3).
- 서비스 유형 `codex` 는 [openai-codex.md](openai-codex.md) 5절(미확인). 설치·로그인은 [claude-install.md](claude-install.md).

## 6. 여러 작업 공간 · 여러 세션

- **작업 공간 하나 = 감시 하나 = 세션 하나.** 각 저장소(폴더)에서 연 Claude 세션이 자기 작업 공간의 감시를 띄운다.
  세션의 작업 폴더·규칙·git 이 그 저장소라서 요청 처리와 커밋이 제자리에 남는다.
- 같은 작업 공간에 살아 있는 감시가 있으면 새 감시는 시작하지 않고 한 줄을 낸 뒤 끝난다(같은 요청이 두 세션에 가지 않게):
  `{"event": "refused", "reason": "already-watched", "pid": …, "label": "…", "last_seen": "…"}` — 다른 세션이 맡고 있다는 뜻. 꼭 넘겨받아야 하면 `--force`.
- 다른 작업 공간(다른 저장소·다른 포트)은 각자 감시를 띄우면 된다 — 상태 파일(`out/.studio/`)이 작업 공간마다 따로 있다.
