# 개발 세션 인계 — 2026-12-13 16:40

새 개발 세션이 대화 기록 없이 이어받기 위한 문서다. 협업 세션의 인계는 `feat/page-collab` 의 `STATUS.md` "다음 세션 시작점"과 `docs/dev/page-editor/collab-handoff/`(bee34ef)에 있다.
이 문서의 일이 끝나면 지운다(상태의 정본은 STATUS · TODO · decisions).

> **갱신 2026-12-13 저녁**: 2절의 203 · 204 와 3절의 E1 · E2 · E3 · E4 · P2 는 main 에 들어갔다(0.25.203 ~ 0.25.205 · 1285085). 남은 것은 TODO PG-136(E6 · P1 · P3 · P4 · Word 묶음)과 4절 슬라이드 글꼴 이름 지정. full 검증은 협업이 main 기준으로 다시 돈다.

## 0. 새 세션이 처음 할 일

1. `git fetch origin` → `git status` → `git log --oneline HEAD..origin/main`(작업 트리 = `.claude/worktrees/page-editor` · 브랜치 `feat/page-editor`).
2. `ListAgents` 로 협업 세션을 찾아 역할 · 작업 트리를 교환한다.
3. `/nexa-slide-server` 로 엔진 요청 큐 감시를 잇는다(앞 세션이 아직 떠 있으면 `--takeover`). 30분마다 만료되니 다시 띄운다.
4. 아래 1절의 "사용자 상시 지시"를 그대로 따른다.

## 1. 사용자 상시 지시(이 세션에서 받은 것 · 아직 유효)

| 지시 | 내용 |
|---|---|
| 병합되면 운영 반영하고 알려줘 | 협업의 병합 알림이 오면 개발 세션이 운영 반영 → 사용자에게 알린다. 절차는 2절 |
| 슬라이드 글꼴 이름 지정 기능도 진행해줘 | 조사 끝 · 설계 전. 4절 |
| Office 실물 자동 시험 | "이번만 열린 파일을 이용하거나 직접 프로그램을 실행" 허용(2026-12-13 · 세 파일을 열어 둠). 3절. **허용은 이 작업에 한한다** - 날이 바뀌었거나 다른 일로 Office 를 몰아야 하면 다시 묻는다 |
| 입력이 없으면 자동 개발 | `/loop /autodev`(앞 세션은 세션 이동을 위해 루프를 멈췄다) |

## 2. 병합 대기 · 운영 반영

- 운영 = main `e22aa6e`(0.25.201 + 202). 허브 5599 · 작업 공간 서버 5605(`D:/NexaSlide/세방전지-프로젝트-진행/slides`).
- **203**(35c9bac 칸 서식 · 53ecf72 Excel 줄 갈림 · 089cf64 병합 유지 · 이름 색): 협업이 full 검증 중(`out/verify/20261213-161003` · 예상 종료 17:05 무렵) → 병합 알림 대기.
- **204**(1221f6b 차트 주고받기 · 3c7fc27 차트 표본 · 4967a8c 페이지 빈 자리 붙여넣기): 203 뒤. 시나리오 초안은 협업 인계 폴더.
- 운영 반영 절차: 운영 트리 `git pull --ff-only origin main` → `python studio/service.py restart` → 작업 공간에서 `python nexa.py status`(처리 중 0 확인) → `python nexa.py restart` → `curl` 로 302 확인 → page-editor 는 `git merge origin/main` + push, engine-dev 는 `git merge --ff-only origin/main` + push → 작업판 `done` → 사용자에게 알림 + 협업에 통지.
- 203 반영 뒤 사용자에게 알릴 말: "Excel 에서 다시 복사해 시트에 붙여 보고, 시트 안에서 한 번 더 복사해 보세요". 204 반영 뒤: 차트(도형 + 차트 같이 복사했을 때 둘 다 붙는지) · 페이지 빈 자리 누르고 Ctrl+V.

## 3. Office 실물 자동 시험(작업판 `officelive` · 커밋 afe82e2)

`studio/tests/office_live.py` + `studio/tests/cdp_bridge.js`. run_all · verify 에 넣지 않는다(Office 를 몰고 이 PC 클립보드를 덮어쓴다).

### 실행

```
<venv>/Scripts/python.exe studio/tests/office_live.py --only excel,ppt,word \
  --xlsx "C:/Users/kiros33/Downloads/요구사항추적매트릭스 MP.xlsx" \
  --docx "C:/Users/kiros33/Downloads/자료수집-일반.docx" \
  --pptx "C:/Users/kiros33/Downloads/주간업무.pptx" --work <작업 폴더>
```

- pywin32 가 필요하다. 엔진의 파이썬에는 없으니 가상 환경을 따로 만든다: `python -m venv --system-site-packages <폴더>` → `<폴더>/Scripts/python.exe -m pip install pywin32`.
  앞 세션 것은 그 세션의 scratchpad(`…/scratchpad/live/venv2`)에 있어 지워질 수 있다.
- `--work` 아래에 `summary.md`(단계마다 덧붙음) · `clips/`(붙인 클립보드 원문) · `dumps/`(들어간 요소)가 남는다. **사용자 업무 자료가 들어 있으니 저장소 밖에 둔다.**
- 협업의 run_all 이 도는 중이면 클립보드를 쓰는 시험(clip_native_api_test · clip_png_test)과 겹치지 않게 시간을 맞춘다. 포트 5697 · Chrome 디버그 9347 로 격리돼 있고 testlock 은 잡지 않는다.
- 소요: Excel 95초 · PowerPoint 57초.

### 방식(결정으로 남길 것 - decisions.md 에 아직 안 적음)

헤드리스 Chrome 은 OS 클립보드를 쓰지 않는다(탐침으로 확인 - paste 이벤트는 오지만 비어 있고 copy 도 OS 로 안 나간다). 그래서 **Chrome 의 클립보드 변환 층만** 흉내 낸다.

- 붙여넣기: 실제 클립보드의 글 · HTML(CF_HTML 의 StartHTML 부터) · 그림(`PNG` 형식 바이트, 없으면 비트맵 → PNG)을 DataTransfer 에 담아 paste 이벤트로.
- 복사: copy 이벤트가 담은 글 · HTML 과 `navigator.clipboard.write` 의 그림을 실제 클립보드에 쓰고(Chrome 꼴 CF_HTML), 붙잡아 둔 서버 호출(clip-native · clip-xls · clip-png)을 그 뒤에 보낸다.
- 그 밖(Office 의 클립보드 내용 · 편집기 코드 · 서버의 클립보드 읽기/쓰기 · Office 의 붙여넣기)은 실물이다. 준 파일은 복사만 하고, 붙여넣기는 숨은 Excel/Word · 창 없는 PowerPoint 새 문서에 한 뒤 저장 없이 닫는다.

### 결과(작업 브랜치 HEAD = 203 + 204 포함 코드 기준)

| 묶음 | 통과 | 실패 | 비고 |
|---|---|---|---|
| Excel → 시트(만든 표) | 18 | 1 | 첫 실행분. 그 뒤 열 너비 판정 등 보강 |
| 시트 → Excel(만든 시트) | 10 | 1(+ 참고 2) | 열 너비 · 행 높이는 참고로 바꿈 |
| Excel(준 파일 5시트) → 시트 → Excel | 36 | 20 | 필터로 숨은 행 처리를 넣은 뒤 **다시 안 돌림** |
| PowerPoint(준 파일 4장) → 슬라이드 | 14 | 4 | |
| PowerPoint → 페이지 · 시트 | 5 | 0 | |
| 슬라이드 → PowerPoint | 6 | 2 | |
| 페이지 · 시트 → PowerPoint | 9 | 1 | |
| **Word 묶음** | - | - | **작성만 하고 한 번도 안 돌렸다** - 첫 실행에서 시험 코드 오류가 날 수 있다 |

통과로 확인된 것: Excel 서식 · 숫자 형식(#,##0 · 0.0%) · 글 서식 칸(001) · 수식(참조 옮김 포함) · 병합 · 행 높이 · 열 너비 · 칸 안 줄바꿈 · 긴 글 / 시트 → Excel 수식 · 서식 · 테두리 · 병합 · 줄바꿈 /
PowerPoint 도형 112개짜리 장이 글 · 자리 그대로 요소로 / 표 하나 → 표 요소 / 슬라이드의 표 · 차트 · 묶음이 PowerPoint 개체로 / 페이지 · 시트 도형과 칸 범위가 PowerPoint 도형 · 표로.

### 결함 후보(고치기 전 · 원인 확인 순서대로)

| # | 증상 | 근거 | 볼 곳 |
|---|---|---|---|
| E1 | Excel 에서 옆 칸으로 **넘쳐 보이는 글을 시트가 병합으로 만든다** | Excel HTML 이 `colspan=6` + `style="mso-ignore:colspan"` 로 적는다(진짜 병합 아님). 준 파일 3 · 4 · 5번 시트 | `nexa-table.js` layout(공용 - 페이지 · 슬라이드도 같은지) · `nexa-clip.js` htmlTable |
| E2 | Excel 의 **글 칸이 숫자 · 날짜로 바뀐다**('2026-03-27' → 46108 · '1' → 1) | Excel HTML 은 숫자 칸에도 `x:num` 을 안 적는 때가 많아(표시 글이 값과 같을 때) HTML 만으로는 못 가린다. 서버가 이미 읽는 XML Spreadsheet(`clip-sheet`)의 `ss:Type="String"` 으로 가릴 수 있다 | `server.py` api_post_clip_sheet · `clip_paste.xls_formulas` · `sheet.js` pasteHtml |
| E3 | Excel 기본 형식 **"#,##0.00" 이 "#,##0" 으로** | HTML 에 `mso-number-format:Standard` 로 온다(이름 형식). Fixed · Percent · Scientific · Short Date 등 이름 형식도 같이 볼 것 | `sheet.js` fmtOfMso |
| E4 | 빈칸 · 줄바꿈만 다른 칸 3건(준 파일 4번 시트 Y22 · Y23 · Y28) | 원인 미확인 - 보강한 "처음 달라지는 자리" 출력으로 다시 돌려 본다 | `sheet.js` cellText |
| E5 | 굵게가 빠진 칸 12건(준 파일 5번 시트) | 필터로 숨은 행 때문에 대조가 밀린 것일 수 있다 - 다시 돌려 확인 | - |
| E6 | 시트 → Excel **글자색 #C00000 이 #FF0000** 으로 | 채움색은 정확히 간다. XML Spreadsheet 의 글자색 표기 확인 | `nexa-clip.js` xlsXml |
| P1 | 슬라이드 → PowerPoint **자리가 (+480pt, +270pt) = 쪽의 절반만큼 밀린다** | 7개 모두 같은 양. 대조 실험: PowerPoint → PowerPoint 는 같은 방식(창 없는 새 문서 · `Shapes.Paste`)에서 자리 그대로 | `clip_native.py` 의 좌표(lockedCanvas · 묶음 기준점) |
| P2 | 슬라이드 표 객체 · 시트 칸의 **글자색이 PowerPoint 표에 안 간다**(검정) | 채움 · 굵게는 간다 | `clip_native.py` 표 칸 |
| P3 | PowerPoint 에서 **표를 다른 도형과 같이 복사하면 표가 그림으로** 들어온다(알림 없음) | 4장: 표 자리에 `image` 요소. 표만 복사하면 표 요소로 온다(Art::Table). PowerPoint 가 GVML 에 표를 그림으로 싣는 것일 수 있다 - `clips/` 로 확인 | `clip_paste.py` _walk |
| P4 | PowerPoint → 슬라이드 자리가 조금 다른 장(1장 글 상자 dx +46 · dw −44 / 4장 전체 dx −6 · dy −14) | 글 상자 안쪽 여백 처리 · "밖에 걸치면 가운데로" 규칙일 수 있다(설계인지 확인). 3장 · 13장은 전부 일치 | `clip_paste.py` · `studio.js` addPptEls |

사용자에게 정정할 것: 앞서 "시트 → Excel 로 열 너비 · 행 높이도 간다"고 안내했는데, Excel 의 기본 붙여넣기는 열 너비 · 행 높이를 옮기지 않는다(Excel 끼리도 같다).

### 다음 할 일

1. Word 묶음을 돌려 시험 코드부터 맞춘다(`--only word`).
2. Excel 묶음을 다시 돌려 E4 · E5 를 가린다.
3. 결함을 고친다(E1 · E3 · P2 는 작고 분명 / E2 · P1 은 원인 확인 먼저) → 고칠 때마다 같은 명령으로 다시 확인.
4. 협업에 넘길 것: 고친 것마다 Office 없이 도는 시나리오(클립 원문을 가짜 글로 줄인 표본) · decisions.md 에 "헤드리스 Chrome 클립보드 층 흉내" 기록 · STATUS · TODO 행.
5. 사용자에게 결과 보고(통과한 항목 · 결함 · 고친 것 · 사람이 직접 봐야 하는 것 = Chrome 의 실제 클립보드 변환).

## 4. 슬라이드 글꼴 이름 지정(작업판 `slidefont` · 조사 끝 · 설계 전)

조사(Explore · 85회 읽기)의 결론만 적는다. 다시 조사하지 않아도 되게 자리까지 남긴다.

- 지금은 요소 글꼴이 **역할 3개**(body · heading · mono)뿐이다. `fontRole`(render.js:83) · `font_role`(common.py:381)이 모르는 값을 body 로 바꾼다 - `el.font = "맑은 고딕"` 은 조용히 무시된다.
- `check_parity.py` 표본(:38-41 `colFont: ["body", "", "code", "x"]`)이 "모르는 값 = body"를 고정한다 → **`el.font` 의 뜻을 넓히지 말고 새 필드(예: `face`)를 둔다**(추천안).
- 시트 · 페이지는 이미 한 칸에 역할 또는 이름을 받는다(`sheet.js:687` cellFamily · `page.js:41` ctx.font - 이름이면 `'이름', 본문 스택`). 고르기 목록도 공용이다(`nexa-format.js:43-57` fontNames · fontOptions · `font_catalog.json`).
- 고칠 자리:

| 파일 | 자리 | 할 일 |
|---|---|---|
| render.js | `font()` :109 · elBox :646 · shape :706 · elTable :980 · bullets :1043 · chart :757 | 이름 → `'이름', 세트 본문 css` |
| render.js | `shift()` :84 | 이름에는 pptTextShift 가 없다 - 본문 값으로 쓸지 정한다(줄 위치 1~2px 차이 가능) |
| render.js · common.py | `TABLE_OBJ_CELL_KEYS`(:334 / :1236) · tableObjGrid(:346) / table_obj_grid(:1247) · tableGrid(:441) / table_grid(:1412) · tableToObj · objToTable | 칸 · 행 · 열 · style 의 새 키를 같은 우선순위로(check_parity 가 비교) |
| export_pptx.py | `fonts_of` :54 · `set_run` :64-99 · fill_markup_text :205 · do_table :641 · do_bullets :792 · do_chart :939 | `a:latin` · `a:ea` · `a:cs` 에 이름(이름 하나면 셋 다 같게 - DOCX · XLSX 와 같은 방식) |
| export_pptx.py · common.py | `_blank_split` :102 · `blank_chars` :878 | 이름이면 건너뛴다(지금은 본문 글꼴의 빈 글자 기준으로 잘못 나눔) |
| studio.js | 서식 막대 :745 · onFtb :906 · 속성 seg :1253 · :1306 · :1338 · STYLE_KEYS :702 · 칸 서식 :763 · cellApply :1494 · CELL_FMT :1570 · fontOf :1195 · 복사 ffOf :2445 | 역할 3개 + 이름 목록 · 칸 글꼴 UI(지금 없음) · 복사 HTML 에 이름 우선 |
| nexa-clip.js · clip_paste.py | htmlTable :301 · tableObj :431 · `_text` :470 · `_table` :779 | 밖에서 온 글꼴을 남길지(선택 - DR-P48 "글꼴 이름 = 덱 역할 글꼴"을 바꾸는 일) |
| check_parity.py · 문서 | 표본 추가("x" → body 기대는 유지) · deck-format.md:28 · fonts.md · editor.md:26 · STATUS.md:38 "범위 밖" | |

- 제약: `engine_regress` 는 새 필드가 없는 기존 덱의 PPTX XML 이 한 바이트도 바뀌지 않기를 요구한다(bullets 가 `el.font` 를 읽게 고치는 것도 기존 덱을 바꾼다 - 지금도 화면 · PPTX 모두 body 고정인 불일치가 있다).
  화면에는 작업 공간 `fonts/`(`/api/fontcss`)나 브라우저 PC 에 설치된 글꼴만 보인다. 글자 단위 글꼴은 슬라이드 글 표기에 없어 범위 밖(요소 · 칸 단위만).
- 사용자가 이 기능을 요청한 계기: Excel → 슬라이드로 붙였을 때 엑셀 글꼴이 아니라 덱 글꼴로 나온다(설계상 한계라고 답함).

## 5. 그 밖

- 작업 트리에 `studio/tests/run_all.py` 가 M 으로 보이지만 내용 차이는 없다(줄 끝 흔적) - 커밋하지 않는다.
- 미착수 후보: `sheet.js` parseHtmlTable 이 `td{…}` 기본 규칙(글자 크기 10pt 등)을 읽게 하기.
- 사용자 결정 대기(예전부터): 접속 프로필 CLI 확인 · 포트 5600 고아 서버(PID 9440 - 건드리지 않음) 정리 · 병합된 원격 브랜치 삭제 여부 · 서식 막대 3단계.
- 사용자에게 안내한 "지금 시험해 볼 수 있는 미확인 항목"은 3절 자동 시험이 대부분 대신한다. 자동으로 못 보는 것은 Chrome 의 실제 클립보드 변환뿐이다.
