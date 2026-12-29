# 변경 이력

## 0.26.77 - 2026-12-29 · 요청 수명 주기 - 접수 → 전달 → 착수 → 진행 → 완료를 기록하고 카드에 단계 줄로 보임

- 배경: "요청에 대한 응답이 늦어 보인다"(사용자). 요청이 세션에 닿았는지가 기록되지 않았고, 작업 공간 요청은 시각이 `updated` 하나뿐이었으며, 착수 뒤의 진행 신호와 경과 시간이 카드에 없었고, 까닭이 다른 기다림이 모두 "대기"로만 보였다.
- 기록(0825f77 · f8ec658): 새 공용 모듈 `reqlive.py` - 서버 작업 요청(엔진 큐)과 작업 공간 요청이 같은 규칙으로 단계 시각을 찍는다: `sentAt`(작업 공간) · `deliveredAt` / `deliveredTo` · `startedAt` · `doneAt` · `reopenedAt`(사람이 끝난 요청을 다시 염) · `askedAt`(작업 공간 - 세션이 답을 적어 `open`). 시각은 쓰는 쪽(서버 · 도구)이 찍고 클라이언트가 보낸 값은 버린다. 다시 `open` 이 되면 전달 · 착수 · 완료 시각을 지운다.
  - 전달 표시는 수동 감시 둘(`watch_requests` · `watch_engine_requests`)과 웹 세션이 넘긴 직후 남긴다. `updated` · `history` · `awaiting` · 재전송 지문을 건드리지 않아 같은 요청을 다시 내보내지 않고, 감시를 다시 걸어 또 나가도 첫 전달 시각을 지킨다.
  - 진행 메모는 요청 파일이 아니라 곁 파일 `live.json` 에: `request_status <덱> <id> --progress "2/3 · 검사 중"` · `engine_request progress <id> "…"`. 상태 · 답은 그대로이고 끝나거나 되돌리면 지운다. API 는 요청 항목의 `live` 와 `/api/version` · SSE `version` 의 `live` 판(덱별)으로 준다.
- 화면(875a352 · f8ec658): 공용 `nexa-reqstage.js` / `.css` **단계 줄** - 세 편집기의 요청 카드 · 시작 페이지 서버 작업 카드 · `/engine` 목록이 같이 쓴다. 네 단계 점과 구간 소요, 지금 상태와 흐르는 경과(문서에 1초 타이머 하나), 진행 글 · 막대, 마지막 신호(5분이 넘으면 색만 바뀜).
  - 기다리는 까닭을 가른다: 세션 없음 · 전달 대기 · 앞 요청 처리 중 · 승인 대기 · 전달됨(읽는 중) · 답을 기다리는 중 · 엔진 반영 대기. 새 칸이 없는 옛 요청은 아는 시각만 보인다.
  - `/engine` 목록이 5초마다 저절로 갱신된다(숨은 탭 · 찾기 글을 치는 중 · 창이 열려 있으면 건너뜀) · 시작 페이지의 수동 세션 줄에 "처리 중 n건".
  - 고침: 세션이 실행 중 ↔ 대기로 바뀌거나 처리 중 건수가 달라져도 요청 탭 안내 줄이 그대로 남던 것 · [다시 열기]가 보내기 신호를 주지 않아 조용함 대기를 다 기다리던 것 · 목록을 다시 그리면 후속 입력칸에 치던 글 · 커서가 사라지던 것.
  - 요청을 보내면 입력 칸을 추가 성공 직후 비운다(83da78a - 전달 신호를 기다리지 않음 · 추가가 실패하면 글이 남는 것은 그대로).
- 세션(529179e): 받으면 **가장 먼저** `working`, 단계가 바뀔 때와 30초 넘게 걸릴 일 앞에서 진행 한 줄(턴 프롬프트 · 수동 세션 명령 틀 · Codex 슬라이드 스킬 · 문서).
  - 웹 세션(작업 공간 · 엔진)은 턴이 쓰는 도구를 서버가 `live.act` 로 저절로 적는다(3초에 한 번까지 · 세션이 적은 글이 있으면 그것을 먼저 보임 · 턴이 끝나면 지움).
  - 수동 세션은 훅이 작업 중이라고 알리면 신호가 오래돼도 색을 바꾸지 않고 "세션 작업 중". 엔진 요청으로 넘긴 요청은 "엔진 반영 대기 · 서버 작업 #n". 대기 중 요청의 글을 고치면 전달 시각을 새로 찍는다.
  - 감시 · 웹 세션이 보내기 전에 기다리는 조용함 기준 **8초 → 3초**(`requests_core.QUIET` · 감시는 `--quiet` 로 바꿀 수 있음).
- **한계**: 이미 만든 작업 공간의 명령 파일은 바뀌지 않는다(`update_launcher` 는 없을 때만 씀 - PG-240) · 웹 엔진 세션의 완료는 턴이 끝나야 반영된다(PG-242) · 목록 전체를 다시 그리면 AI 제안 체크와 "앞선 답 보기" 펼침이 풀린다(PG-241) · 실제 AI 턴으로는 아직 확인하지 않았다(PG-239).
- 렌더 규칙 그대로(render.js · common.py · export_pptx.py 안 건드림). 서버 · 감시 코드가 바뀌어 반영하려면 허브 · 작업 공간 서버 재시작이 필요하고, 떠 있던 수동 감시는 다시 걸어야 새 코드로 돈다.
- 시험: 새 단위 `reqlife`(request_lifecycle_test) · `reqstage`(nexa_reqstage_check) - 둘 다 quick 묶음 · 새 동작 시험 `reqstagelive`(reqstage_live_test ① ~ ⑪ - 실제 서버 · 감시 · 도구 · 헤드리스 화면) · slidereq ② 는 입력 칸이 빌 때까지 기다리게 고침(c32a413 - main 에도 있던 경합 · 기대값 그대로).
- 검증(feat/req-lifecycle 132daa7): editor 시나리오 175/175 통과 · 실패 0 · 합계 7,610초 · 3단계 합본(318b6af) 뒤 다시 돌려 통과 = reqstagelive 3회 · reqlife · reqstage · 요청 · 세션 관련 묶음 · smoke · i18n · parity 같음 · engine_regress 33덱 1,257장 same(기준 origin/main) · 요청 · 세션과 관계없는 나머지 묶음은 합본 전 통과 결과(177묶음 · 실패 0). PC 메모리 부족으로 verify full / editor 가 세 번 끊겨(12-29 19:36 · 21:00 직전 · 21:40) 시나리오마다 결과를 남기며 2분 안팎 조각으로 이어 돌렸다 - 조각마다 자료 · 서버를 새로 만들어, `run_all` 의 editor 한 묶음이 한 서버로 끝까지 도는 조건은 확인하지 않았다(PG-244).
- 확인하지 않은 것: 실제 Claude 턴(웹 세션)과 그 턴의 도구 신호 · 수동 세션 '세션 작업 중'의 실제 화면 · Office 시험(NO_OFFICE) · 요청 추가가 실패하는 경로.

## 0.26.75 - 2026-12-25 · 큰 시트 실행 취소 기록 조각 공유 - 150단계 힙 3,241MB(125단계) → 392MB

- 편집기 공용: **큰 시트의 실행 취소 기록을 조각으로 나눠 안 바뀐 조각은 같이 쓴다**(3079ebd · PG-233 '큰 문서 실행 취소 메모리' 몫) - `NexaDoc.history` 에 `split()` · `unsplit(values)` 옵션: 있으면 항목 본문 = 조각 묶음 `{k, p}` 이고, 바로 앞 항목과 글이 같은 조각은 옛 문자열을 그대로 넣는다(새로 만들지 않음). 넣기 · 되돌리기 / 다시 실행 · 봉인이 묶음과 문자열이 섞인 기록을 다룬다. `split` 이 없거나 `null` 을 돌려주면 전처럼 문서 JSON 문자열.
  - 조각 나누기(`sheetPieces.split` / `unsplit`): 덱 뼈대 · 탭 뼈대 · 칸 조각(칸 주소 해시로 끊어 약 256칸씩) - 되살린 JSON 은 탭 · 칸 키 차례까지 원본과 같다.
  - 범위: 시트에서 칸 합이 20,000 이상일 때만(`sheet.js UNDO_SPLIT_CELLS`). 슬라이드 · 페이지 · 작은 시트는 그대로(전과 같은 문자열 기록).
- 실측(협업 세션 · 포트 5675 격리 · 큰 WBS 시트 수식 38,236 · 기준 main 5112614 → 0.26.75): 편집 497 → 503ms · 실행 취소 595 → 606ms · 다시 하기 581 → 626ms · 자동 저장 2,702 → 2,718ms · 150단계 힙 = 기준은 125단계에서 이미 3,241MB(150단계 채우기는 시간 초과) → 392MB(150단계). 보통 시트 · 페이지 문서는 그대로.
- 탐침(포트 5676 · 칸 26,900 · 1,500 생성 시트): 조각 꼴 · 왕복 · dirty · FOPT · 봉인 / 병합 · 되살리기 · 콘솔 오류 전부 PASS.
- **한계**: 기준(20,000칸)보다 작은 시트는 전처럼 항목마다 문서 전체 사본 · 편집 · 다시 그리기 비용은 줄지 않는다(다시 그리기 ≈300ms - PG-223) · 열 가상 스크롤 · noLimit 10만 행 가져오기 peak 2.3GB 는 남음(PG-233).
- 렌더 규칙 그대로(render.js · common.py · export_pptx.py 안 건드림). 화면 JS 만 바뀌어 서버 재시작은 필요 없다(새로 고침).
- 시험: 새 단위 `nexahistoryshare`(nexa_history_share_check 18/18 - 칸 3.6만 50번 고침 = 같은 조각 99.3% · 글자 수 3.8% · 힙 5.2MB vs 전 방식 128.2MB) · nexa_history_check 16/16 그대로.
- 검증 = 배치 b2672(feat/undosh-collab): regress same 36(기준 7be489a) · parity 같음 · 단위 57 통과 · 시나리오 71 OK · quick 51/51(out/verify/20261225-093454) · full 174/175 · 건너뜀 8(Office)(out/verify/20261225-093757) · 13735초. 실패 1 = editor 묶음 안 common_test 덱 탭 줄 [page] ⑥ '새 지금 탭이 탭 줄 안에 다 보임'(nav scrollWidth 23,310px · 탭이 오른쪽 끝을 34px 넘은 자리에서 멈춤) - 단독 재실행 OK 181.8초 · b2671 의 덱 탭 우클릭 자리 [0,0] 에 이은 두 번째 덱 탭 줄 간헐 → 결함으로 개발 세션에 알림(지금 탭 스크롤이 레이아웃이 가라앉기 전에 한 번만 도는 것으로 의심 · TODO PG-238).

## 0.26.74 - 2026-12-25 · 용량 · 속도 1차 - 덱 읽기 gzip · 같은 바이트 그림은 파일 하나(올리기 · 붙여넣기 · 다이어그램 · XLSX 가져오기 · DOCX 내보내기)

- 서버: **덱 읽기 응답 gzip**(a396e9c) - `GET /api/deck/<id>` 가 다른 JSON 응답(`send_json`)과 같은 `_gz` 를 거친다 - **1KB 이상 · 요청 `Accept-Encoding` 에 gzip 이 있을 때만**(압축 수준 1 · 압축이 원본보다 크면 원본) · `Content-Encoding: gzip` + `Vary: Accept-Encoding`. 풀면 파일 바이트 그대로 · `X-Deck-Version` · `Cache-Control: no-store` 그대로. 허브 중계(`/w/<이름>` · 공유 링크 `/s/<토큰>`)는 작업 공간 서버에 `Accept-Encoding` 을 떼고 받아(공유 링크 덱 거르기가 원문을 봄) 허브가 같은 규칙으로 압축한다.
- 서버: **같은 그림을 다시 올리면 파일을 새로 쓰지 않는다**(1c49ee5) - 새 모듈 `same_bytes.same_bytes_path(폴더, 바이트, 확장자, accept)`: `assets/images` 바로 아래에서 크기가 같은 파일만 후보 · 후보 sha256 을 (경로 · 크기 · mtime)으로 기억 · 기억한 해시가 다르면 읽지 않고 그 밖은 바이트를 직접 견줌(틀린 파일을 주지 않게) · 여럿이면 이름 차례 첫 것. `/api/image`(그림 넣기) · `/api/clip-paste`(PowerPoint 도형 안 그림) · `/api/clip-file`(Word 그림)이 저장 전에 같은 바이트 · **같은 확장자** 파일을 찾으면 그 경로를 준다(확장자가 다르면 새 파일). 응답 꼴 · 새 파일일 때의 이름 규칙은 그대로.
- 서버: **같은 다이어그램을 다시 그리면 PNG 를 새로 두지 않는다**(a6e09d4) - `/api/mermaid` 가 임시 폴더(`tmpfiles.temp_dir("mermaid")`)에 그린 뒤, `assets/images` 에 바이트가 같은 PNG 가 있고 그 짝 `.mmd` 의 코드도 같으면(`mermaid_pair_same`) 그 파일의 `src` · `mmd` 를 준다 · 아니면 전처럼 `<이름>-<날짜-시각>.png` + `.mmd`. 렌더가 실패하면 그림 폴더에 `.mmd` 가 남지 않는다(전에는 남았다).
- 시트 가져오기: **같은 media 파트를 가리키는 그림은 파일을 한 번만 쓴다**(a4146d6 · Excel 없이 파일 안 그림 길 `sheet_import._import_pictures` 의 `put_pic`) - 뒤 그림은 같은 `src`. 이름 · 번호 매김(`dNN-MM` · `dNN-gMM` · `dNN-aMM`)은 전처럼 세므로 겹치는 그림이 없는 문서는 결과가 같고, 겹치면 그 자리 번호만 빈다.
  - 고침(검증 중 찾은 결함 · 902eeb7): 파일을 같이 쓰는 그림 여럿의 정체(화면 `sheet.js drawId` · `deckdiff._draw_id` = `id` 또는 `src` 파일 이름)가 첫 그림 것으로 뭉쳐 고르기 · 속성 탭 · 테두리 표시가 엉켰다 → 중복이 없었다면 썼을 이름이 실제 `src` 파일 이름과 다를 때만 그림에 **`id` = 그 이름**(예 `d01-02`)을 넣는다. 파일은 계속 한 번 · 중복이 없는 문서는 `id` 를 넣지 않아 결과가 전과 같다.
- 페이지 DOCX 내보내기: **바이트가 같은 그림은 `word/media` 파트 하나를 같이 쓴다**(db5d8a6 · `export_docx.Ctx.media_rel` - (sha256, 확장자)가 같으면 처음 넣은 파트와 관계 id 를 다시 씀 · 떠 있는 그림 `_object_image` · 그림 블록 · 줄 안 그림 `_pic_run`). 그림 번호(docPr id · 이름)는 전처럼 센다 · 겹치는 그림이 없는 문서는 파트 바이트까지 같다(옛 모듈 대조: 순수 시험 build 90번 중 겹침 없는 76번 같음 · 겹침 있는 14번만 다름 - 풀린 파트 합 16,708 B 줄어듦).
- **넣지 않은 것**: otf · ttf 글꼴 응답 gzip(0c0233b)은 같은 판에서 되돌렸다(025f490 - 글꼴 응답의 압축본이 GZ_CACHE 에 글꼴마다 5~8MB 씩 남아 전송 절감이 서버 메모리와 맞바뀜 · 로컬 서버라 전송 이득도 작음 → DR-P52 상 손실이 따르는 절감이라 기본에서 뺌). 글꼴 응답은 전과 같다.
- **한계**: 압축은 응답 쪽만(1KB 미만 · gzip 을 받지 않는 요청은 전과 같음) · 같은 그림 찾기는 `assets/images` 바로 아래 · 같은 확장자만(하위 폴더 · 다른 확장자의 같은 그림은 새 파일) · 저장할 때만 보므로 이미 쌓인 중복 파일은 합치지 않는다 · 다이어그램은 코드(`.mmd`)까지 같아야 다시 쓴다 · 붙여넣기 · 올린 그림은 원본 그대로 저장(재압축 없음 - DR-P52 질의 답).
- 렌더 규칙 그대로(render.js · common.py · export_pptx.py 안 건드림). 서버 코드가 바뀌어 반영하려면 허브 · 작업 공간 서버 재시작이 필요.
- 시험: 새 단위 `deckgzip`(deck_gzip_test 8/8) · `samebytes`(same_bytes_test 16/16) · `mermaidreuse`(mermaid_reuse_test 13/13 - 가짜 npx) · `docxmediadedup`(docx_media_dedup_test 10/10) · xlsx_shape_import_test 같은 파트 중복 3 · drawId 2(142/142) · 시나리오 기대 고침 clip222(10e0bd5 - 같은 차트를 다시 붙이면 새 `chart*.png` 가 안 생기고 있던 파일 `src`) · xlsxgroup ②(fd721a4 - 같은 media 파트 그림은 `src` 가 `d01-01.png` 를 공유해도 통과 · 그림 이름 `d01-g01` · `d01-a01` 기대 그대로).
- 검증(feat/docxgroup-collab 903c912 · 0.26.70 ~ 74 묶음): 단독 = 단위 29개 통과 · 시나리오 19개 OK(902eeb7 · 10e0bd5 · fd721a4 고친 뒤) / 서버 실측(포트 5673 격리) = 덱 gzip 직접 · 허브 `/w` · 공유 링크 `/s` PASS · `/api/image` 다시 쓰기 PASS(확장자 다르면 새 파일) · mermaid 다시 쓰기 PASS · clip-paste / clip-file 은 실물 클립보드가 필요해 SKIP / 배치 b2671 - regress same 36(기준 3826676) · parity 같음 · 단위 165/165 · 시나리오 64 OK · quick 51/51(out/verify/20261225-043844) · full 173/174 · 건너뜀 8(Office)(out/verify/20261225-044206) - 실패 1 = editor 묶음 안 common_test 의 덱 탭 오른쪽 클릭 두 단계(탭 자리 0,0 · 메뉴 안 뜸 · 단독 재실행 OK 183초 · 이 묶음에 화면 JS · 그 시나리오 변경 없음 → 간헐로 보고 다음 배치에서 지켜봄) · 13524초.

## 0.26.73 - 2026-12-25 · 액자 그림 왕복 - DOCX · XLSX · PPTX 가져오기에서 액자를 액자로 되읽기

- 세 가져오기: **액자(`effect: "frame"`) 그림을 액자로 되읽는다**(d5e96fb · PG-236 '액자 왕복 손실') - 새 공용 `shape_style.frame_from(sp_pr)` = 내보내기(`pic_fx_xml` · `export_pptx.apply_effect`)가 액자에 쓰는 꼴의 정확한 역. 전에는 액자가 테두리(+ 그림자)로 읽혀 `effect` 가 사라졌다(0.26.66 ~ 72).
  - 액자로 보는 조건(모두 맞아야): `a:prstGeom` 없음 또는 `rect` · `a:ln` = 속성 `w` 하나 + 자식 `a:solidFill` 하나 · 그 안 `a:srgbClr` 하나(6자리 · 자식 없음 = 불투명) · 굵기 = `int(fw × 0.75 × 12700)` EMU 가 되는 fw px(소수 둘째 자리 · 0 < fw ≤ 40) · `a:effectLst` = 자식 `a:outerShdw` 하나가 액자 기본 그림자(`shadow_xml(FRAME_SHADOW)`)와 속성 · 색 · 투명도까지 같다. 하나라도 다르면 전처럼 테두리(· 그림자).
  - 값: fw 3 · 6 · 10 px = `effectLevel` 1 · (2 = 키 없음) · 3 · 그 밖 굵기 = `frameWidth` · 흰색(#FFFFFF)이 아니면 `frameColor`.
  - 붙인 곳: 페이지 `import_docx` 떠 있는 그림(테두리 · 그림자 대신 · 다른 효과가 이미 읽혔으면 보지 않음) · 시트 `sheet_import._pic_props`(테두리 대신 · 같은 조건) · 슬라이드 `import_pptx._pic_style`(테두리 · 그림자 대신 · `to_deck` 이 `frameColor` · `frameWidth` 도 넘김).
- **한계**: 흰 실선 테두리 + 액자 기본 그림자와 똑같은 그림자를 **따로 준 그림**도 같은 XML 이라 액자로 읽힌다(화면은 같다) · 자기 그림자를 준 액자 · 액자 꼴과 한 값이라도 다른 그림(남의 파일의 굵기 · 그림자)은 테두리 + 그림자로 읽힌다 · 줄 안(`wp:inline`) 그림은 여전히 효과를 붙이지 않는다.
- 액자가 아닌 그림의 가져오기 결과는 그대로(옛 모듈과 32가지 입력 대조 - 액자 꼴 11개만 달라짐). 렌더 규칙 그대로(가져오기만).
- 시험: pic_tone_test 기대 = "액자로 되읽음" · 8절 액자 왕복(`frame_from` 단위 · DOCX · XLSX · PPTX 메모리 왕복 = 필드 같음 + 다시 내보낸 spPr 같음 · 한 값만 다르면 테두리) 39/39 · 시나리오 importborder 기대 고침 + 새 frameppt 5단계(b5f8d4e - importborder 액자 FR1 · FR2 = `effect: "frame"`(+ `frameWidth` 8 · `frameColor` #112233) · border · shadow 키 없음 · 화면 solid + box-shadow / frameppt = PPTX 액자 내보내기 → 가져오기 → `effect: "frame"` 유지 · 다시 내보낸 `p:pic` spPr 같음).
- 검증: 0.26.74 줄과 같은 묶음(b2671).

## 0.26.72 - 2026-12-25 · 큰 XLSX 가져오기 흘려 읽기(iterparse) - 최대 메모리 1161MB → 39MB

- 시트 가져오기: **시트 칸 · 공유 문자열을 흘려 읽는다**(46f94eb · PG-233 'ElementTree 0.9GB' 몫) - `sheet_import._stream_cells` 가 시트 XML 을 통째로 `ET.fromstring` 하지 않고 칸(`c`)을 문서 차례로 하나씩 내준다(행이 끝나면 `c` 를 떼고 · 끝난 행 4096개마다 남길 것 없는 행(높이 · 숨김 · 윤곽 속성 · 자식 없음)을 `sheetData` 에서 뗌 · 다른 이름공간 요소가 든 칸 · 행 안 확장은 남겨 경고 · 조건부 서식 확장이 전과 같은 것을 봄 · 다 돈 뒤 칸을 뗀 트리로 열 · 행 · 병합 · 조건부 서식 · 링크 등 아래 코드 그대로) · `_stream_si` 가 공유 문자열 `si` 를 흘려 읽고 다 쓴 것은 뗀다(서식 있는 글 `si` 만 남음).
  - 결과(탭 · 경고 · stats)는 옛 구현과 한 글자도 같다(대조 65건 = 13 입력 × 한도 5).
  - 최대 메모리(tracemalloc): 10만 행 × 20열 기본 한도 1161MB → 39MB · 2만 행 248MB → 39MB · 5만 행 전부 가져오기 847MB → 361MB · 공유 문자열 30만 개 281MB → 72MB · 시간은 거의 같다.
- 고침(검증 중 협업 세션이 찾은 결함 · a277e99): 흘려 읽기 뒤 Windows 에서 xlsx 파일 핸들이 남아(생성기가 쥔 `z.open`) 시험 임시 폴더가 지워지지 않던 것 - `import_xlsx` 가 zip 과 `contextlib.ExitStack` 을 `with` 로 열고 흘려 읽기 생성기를 `closing` 으로 닫은 뒤 zip 을 닫는다(예외 · 중간에 끝나도 GC 를 기다리지 않음) · 같은 파일의 다른 `ZipFile` 도 `with`/`finally`.
- **한계**: 열 가상 스크롤이 없어 넓은 시트는 여전히 느림 · 큰 문서 실행 취소 메모리 · 전부 가져오기는 여전히 수백 MB · 수십 초(아래 실측 · PG-233 남은 것).
- 렌더 규칙 그대로(가져오기만).
- 시험: 새 단위 `xlsxstream`(xlsx_stream_import_test 40단계 - 옛 구현 `_ref_` 와 대조 · 안쪽 함수 · 값 고정 · 3만 행 메모리 상한 150MB).
- 검증: 0.26.74 줄과 같은 묶음(b2671) · 서버 실측(포트 5673 격리) big_100k.xlsx 기본 한도 7.2초 · peak working set 43.6 → 179.7MB / 참고 noLimit 27.9초 · 2,296MB.

## 0.26.71 - 2026-12-24 · 영어 화면에 한국어로 남던 UI 문구 정리

- 세 편집기 · 시작 페이지: **i18n_scan 에서 엔진 소스로 원문이 찾아지는 UI 문구만** 영어 사전(`en.js`)에 더했다(830ace1 · 덱 이름 · 글꼴 이름 · 경로 등 데이터는 그대로).
  - 사전: '커밋'(엔진 세션 시작 창 할 수 있는 것) · 적용 글꼴 · 본문/제목/코드 줄 · 시작 페이지 시트 테마 안내 두 문장.
  - 패턴(낱말을 못박아 기존 whole · 전용 패턴을 가리지 않게): 맞춤 단추 풍선말 '이름 - 까닭' · 변경 탭 최근 수정 대상 '제목 - 종류·종류'(제목은 사용자 글 그대로 · '(레이아웃)' 꼴만 번역) · 작업 공간 행 '경로 - 누르면 새 탭에서 열립니다(…)' · 모델 칸 '(기본 opus)' · '(기본: opus)' · '기본 모델 출처: …' · 오른쪽 클릭 메뉴 제목 '종류 id' · '요소 N개'.
- **한계**: 시트 테마(`sheet_themes/*/theme.json`)의 페이지 이름(표지 · 이력 · 개요 · 요약 · 상세목록)은 데이터라 영어 화면에서도 한국어 · 변경 탭 최근 수정 대상의 '이동' 은 사전의 '이동' = Go 를 따라 'Go' 로 나온다(뜻은 Move) · 페이지 · 시트 속성 패널은 여전히 번역 범위 밖(PG-172).
- 렌더 규칙 그대로(사전만).
- 시험: i18n_check 사례 13개 · 소스의 한글 문자열 1만여 개를 고치기 전 · 뒤로 번역해 대조 - 바뀐 23개는 새로 번역된 것뿐.
- 검증: 0.26.74 줄과 같은 묶음(b2671) · 서버 실측 i18n_scan 남은 한글 UI 403 → 394.

## 0.26.70 - 2026-12-24 · Word 없이 DOCX 묶음 도형(wpg:wgp) 풀어 가져오기

- 페이지 가져오기: **떠 있는 묶음 도형(`wp:anchor` 안 `wpg:wgp`)을 풀어 옮긴다**(0488304) - `import_docx._group` · `_grp_walk` 가 묶음 안 `wps:wsp` → 도형 · 글 상자 개체 · `pic:pic` → 그림 개체 · 안쪽 `wpg:grpSp` 는 좌표를 합성해 차례로(페이지 `objects` 에는 묶음 종류가 없다 · 겹침 = 문서 차례 · 기준(rel) · 글 뒤는 묶음 앵커의 것). 전에는 묶음이 통째로 "떠 있는 그림·도형은 옮기지 않았다"(글 상자면 글만 문단으로)였다.
  - 좌표 = `_GrpXf`: x' = 앵커 `posOffset` + (x - chOff) × extent/chExt(EMU 그대로 합성 · 자식마다 mm 0.1 반올림 한 번) · 중첩 = off 자리 + ext/chExt 곱(`sheet_import._GrpXf` 와 같은 식) · 자식 `a:xfrm` 은 돌리기 전 상자(회전은 자식 `rot`).
  - `mc:AlternateContent` 는 지금처럼 Choice 만 본다(Fallback VML 이 두 번 들어오지 않는다).
  - 몸 나눔: `_shape` → `_wsp_obj(앵커, wsp, box)` · `_float_image` → `_pic_obj(앵커, node, box)` · `_pos_off` 공용 · `_obj_link` 에 자식 `cNvPr` 인자(링크 = 자식 것).
- 묶음 자식 그림에는 **둘러싸기(`wrap` · `side`)를 주지 않는다**(675f5cf) - 변환한 자리 그대로(전에는 `square` 일 때 그 그림만 x=0 으로 붙어 같은 묶음 도형과 어긋났다). 묶음 앵커가 `wrapSquare` · `wrapTight` · `wrapThrough` · `wrapTopAndBottom` 이고 자식을 옮겼으면 경고 한 번 "묶음 도형의 글 배치(위아래 · 옆으로 흐름)는 옮기지 않았다(풀어 옮긴 개체는 글 앞 · 글 뒤로만 놓인다)".
- **한계**: **돌리거나 뒤집은 맨 위 묶음**(`grpSpPr/a:xfrm` 의 `rot` · `flipH` · `flipV`) · 변형(`a:xfrm` off · ext)이 없는 맨 위 묶음 · 하나도 못 옮긴 묶음은 전과 같은 길(경고 그대로) · 못 옮긴 자식(돌리거나 뒤집은 안쪽 묶음 = 1 · 모르는 모양 · 차트 · 상자 없는 자식 등)은 글 상자가 있으면 그 글을 문단으로(전과 같은 경고) · 없으면 새 경고 "묶음 도형 안의 개체 N개는 옮기지 않았다(…)"(`LOST grp_child`) · 줄 안(`wp:inline`) 묶음은 그대로 · 묶음의 글 배치는 옮기지 않음(위 경고). Word 를 띄우지 않는다(XML 만).
- 묶음이 없는 문서는 결과가 같다(기존 시험 입력 67개 옛/새 모듈 대조 - 모두 같음). 렌더 규칙 그대로(가져오기만).
- 시험: 새 단위 `docxgroup`(docx_group_import_test 36 → 43단계 - 메모리 · square · topbottom 묶음 = 변환 식 · wrap 키 없음 · 경고 한 번 · wrapNone 묶음 경고 없음) · 새 시나리오 docxgroup 10단계(69e47c8 - 품은 시험용 docx · 중첩 묶음 배율 0.5 · 0.25 · 글 상자 · 묶음 안 그림 · 못 옮긴 자식 1 · AlternateContent 두 번 없음 · wrapSquare 글 배치 경고 · wsp 하나 묶음 자기 크기 · 화면 ±0.5mm · 그림 로드 · 속성 탭).
- 검증: 0.26.74 줄과 같은 묶음(b2671).

## 0.26.69 - 2026-12-24 · Excel 없이 XLSX 묶음 도형 풀기 · 절대 자리 앵커(absoluteAnchor) 가져오기

- 시트 가져오기(Excel 이 없거나 실패 · `NEXA_SLIDE_NO_OFFICE=1` 일 때의 파일 안 그림 길 `sheet_import._import_pictures`): **묶음 도형(`xdr:grpSp`)을 풀어 옮긴다**(e4ba104) - 앵커 바로 아래 묶음 안의 도형 `xdr:sp` · 연결선 `xdr:cxnSp` · 그림 `xdr:pic` · 안쪽 묶음을 하나씩 탭 `drawings` 로(묶음 정보는 버림 · 겹침 = 문서 차례). 전에는 묶음이 통째로 건너뛰어졌다.
  - 좌표 = `_GrpXf`: x' = ox + (x - chOff) × 배율 · 맨 위 = 앵커 상자(`_anchor_box` px) 왼쪽 위 · 배율 = 상자 w ÷ chExt · 중첩 묶음 = off 자리 + ext/chExt 곱(`import_pptx._Xf` 와 같은 식). 자식 상자 왼쪽 위 → `_px_cell` 로 칸 + dx · dy · 크기 반올림(자식 `a:xfrm` 은 돌리기 전 상자라 `_pic_unrot` 안 함).
  - 도형 변환은 0.26.68 의 몸을 `_sp_shape` 로 나눠 같이 쓴다(0.26.68 결과 그대로) · 그림은 `put_pic` 하나(`_pic_props` · `_pic_link` 그대로).
- 같은 길: **절대 자리 앵커(`xdr:absoluteAnchor`)의 그림 · 도형 · 묶음**을 옮긴다(3c70fdf) - 자리 = `xdr:pos`(EMU ÷ 9525 내림) px → `_px_cell` 로 칸 + dx · dy(숨긴 열 · 행 = 0 폭은 건너뜀 · `_offset_px` 의 거꾸로) · 크기 = `xdr:ext` · 돌린 그림 · 도형은 앵커 칸 그림과 같이 `_pic_unrot`. 전에는 절대 자리 개체는 모두 건너뛰었다.
- 그림 파일 이름: 묶음 안 그림 = `dNN-gMM` · 절대 자리 그림 = `dNN-aMM`(따로 셈) - 앵커 칸 그림 `dNN-MM` 번호는 전과 같다.
- **한계**(건너뜀은 가져오기 경고 "도형·글 상자·그 밖의 그림 N개는 옮기지 않았다(…)" 의 N 에 센다): **돌리거나 뒤집은 묶음**(`grpSpPr/a:xfrm` 의 `rot` · `flipH` · `flipV`)은 자식 좌표에 반영하지 않아 **통째 건너뜀 1**(안쪽 묶음이 돌았으면 그 묶음만 1) · 변형(`a:xfrm` off · ext)이 없는 맨 위 묶음 · 앵커 상자를 모르는 묶음도 건너뜀 1 · 묶음 안의 못 옮긴 자식(차트 · 대체 내용 · 잉크 · 0.26.68 이 못 바꾸는 도형)은 하나씩 세고 하나도 못 옮기면 1 · `ext` 가 없는 절대 자리 앵커는 전처럼 건너뜀. Excel 이 있는 PC 에서는 전처럼 Excel 이 PNG 로 떠낸다(`needs_excel` 그대로 - 이 길은 그 빈자리만 채운다 · PG-224 결정 대기).
- 렌더 규칙 그대로(가져오기만 · render.js · common.py · export_pptx.py 안 건드림). 묶음 · 절대 자리 앵커가 없는 파일은 전과 같은 가져오기 결과.
- 시험: 단위 xlsx_shape_import_test 에 묶음 사례 20(1단 · 중첩 2 · 3단 · 배율 · 앵커 상자 기준 · chOff · 자식 회전/뒤집기 · 묶음 안 그림 · 못 옮긴 자식 · 돌린/뒤집은 묶음) · 절대 자리 사례 7(그림 · 도형 · 묶음 · 이름 · validate · 숨긴 열/행 · 돌린 도형 · ext 없음 · 섞인 문서 id · 기존 절대 자리 사각형 = 옮김 - 건너뜀 6 → 5) · 새 시나리오 xlsxgroup 9단계(707ab1f - 품은 시험용 xlsx · 중첩 묶음 배율 · 묶음 안 그림 d01-g01 · absoluteAnchor 그림 d01-a01 · 도형 · 숨긴 열 · 행 · 돌린 묶음 건너뜀 1 · 화면 자리 ±3px · 그림 로드 · 속성 탭).
- 검증(feat/propsfin2-collab 707ab1f · 0.26.67 ~ 69 묶음): 배치 b2670 - regress same 36(기준 8d81ed4) · parity 같음 · 단위 165/165 통과 · 시나리오 56 전부 OK(0 FAIL) · quick 51/51(out/verify/20261225-001252) · full 168/168 · 건너뜀 8(Office)(out/verify/20261225-001624) · 13126초.

## 0.26.68 - 2026-12-24 · Excel 없이 XLSX 도형 · 선을 XML 에서 읽어 시트 벡터 도형으로 가져오기

- 시트 가져오기(Excel 이 없거나 실패 · `NEXA_SLIDE_NO_OFFICE=1` 일 때의 파일 안 그림 길): 그림이 없는 앵커의 **도형 `xdr:sp` · 연결선 `xdr:cxnSp` 를 시트 벡터 도형(`type: "shape"`)으로** 옮긴다(bd7a78f · 새 `_sp_drawing`). 전에는 이 길에서 도형 · 선이 모두 건너뛰어져 우리가 내보낸 XLSX 를 다시 가져와도 도형이 사라졌다. Excel 길(`_import_shapes` · `needs_excel` · `import_drawings` 분기)은 그대로.
  - 모양: `rect` · `roundRect`(adj 없음 · 16667 = `round` · 그 밖 = `rect` + `radius` px · 0 = `rect` - `export_xlsx._shape_sp` 의 역) · `ellipse` · `line` · `straightConnector1`(머리가 있으면 화살표 · `head` · `arrowStart`/`arrowEnd`) · 꺾인 · 굽은 연결선(`bent`/`curvedConnector2~5`) = 양 끝을 잇는 직선으로 근사.
  - 자리 · 크기: 그림과 같은 계산을 `_anchor_box` 로 뽑아 같이 쓴다(그림 결과 · 파일 번호는 전과 같다) · 돌린 상자(45°~134° · 225°~314°) = `_pic_unrot` · `rot` · `flipH` · `flipV` · 선은 `flip`(flipH 는 양끝 맞바꿈).
  - 색 · 채움 · 선: `import_pptx._color` · `_hsl_mod` 그대로(테마 색 · `lumMod` 등 색 변형 · `alpha`) · `xdr:style` 의 `fillRef` · `lnRef`(테마 `lnStyleLst` 굵기) · 그라데이션(`grad_fill_xml` 의 역) · 선 = `_sp_line`(`border_from_ln` 과 같은 규칙 + 색 변형 · `lnRef` · 선 모양 9가지).
  - 그림자(`shadow_xml` 의 역 - 고정 글 = `true` · 그 밖 = 객체) · 빛 · 부드러운 가장자리(`fx_of_shape`) · 링크(`_pic_link` 가 `nvSpPr` 도 읽음) · 글(`txBody` 문단 → `text`).
- **한계**(경고와 함께): 다섯 모양 밖의 프리셋 · 자유형(`custGeom`) · **돌린 선 · 연결선**(시트 선은 회전이 없다 - 기울기는 `flip`) · 선이 없거나 색을 못 푼 선 · 길이 0 인 선은 건너뛰고 "도형·글 상자·그 밖의 그림 N개는 옮기지 않았다(…)" 의 N 에 센다(N = 실제로 못 옮긴 수). 비슷하게 옮긴 것은 경고 한 줄 "도형 N개는 비슷한 모양 · 색으로 옮겼다(…)" - 꺾인 · 굽은 연결선 = 직선 · 무늬 · 그림 채움 = 채움 없음 · 테마 그라데이션 채움 스타일 = 단색 · 우리 수준 밖 효과(반사 · 안쪽 그림자 등) · 선의 그림자 · 효과 · 글 · 링크 = 버림. 묶음 · 절대 자리 앵커는 0.26.69. Excel 이 있는 PC 에서는 전처럼 Excel 이 도형을 PNG 로 떠낸다(이 길은 Excel 없을 때의 빈자리만 채움 · PG-224 결정 대기).
- 렌더 규칙 그대로(가져오기만). 도형이 없는 파일은 전과 같은 가져오기 결과.
- 시험: 새 단위 `xlsxshapeimp`(xlsx_shape_import_test.py - 메모리 110 · XlsxWriter 메모리 왕복 포함) · `xlsxshapert`(xlsx_shape_roundtrip_test.py - export → `NEXA_SLIDE_NO_OFFICE=1` to_doc · 파일) · xlsx_line_style_test 기대 · 새 시나리오 xlsxshape 10단계(3927d97 - 우리 XLSX 내보내기 → Excel 없이 가져오기 · 그림 1 + 도형 19 필드 대조 · 경고 없음 · 다시 내보내기 왕복 · 화면 자리 ±3px · 속성 탭 칸).
- 검증: 0.26.69 줄과 같은 b2670.

## 0.26.67 - 2026-12-24 · 속성 통일 마무리 남은 것 - 오른쪽 메뉴 그림 테두리 9항목 · DOCX 그림 테두리 테마 색 · 페이지 PDF 흐림 톤 알림

- 세 편집기: **오른쪽 메뉴의 그림 테두리 항목 9가지**(baa804d · PG-237) - 공용 `NexaShape.menu` 의 그림 테두리 항목이 속성 칸 단추(`dashRow` `key: "bdash"`)와 같은 값 · 같은 낱말: **테두리 없음 · 실선 · 파선 · 점선 · 짧은 파선 · 파선-점선 · 긴 파선 · 긴 파선-점선 · 긴 파선-점선-점선**('테두리 ' + 단추 풍선말 · 새 낱말 없음). 항목 앞 그림 = `dashIcon`(순서 항목의 svg 와 같은 꼴 · `svg.nx-dash-i`) · 켜진 항목에 ✓(`sysDot` 은 '점선' 이 켜짐 - `dashRow` 와 같다) · 잠긴 그림은 9항목 모두 꺼짐 · 액자 그림은 전처럼 항목 없음. 공용 메뉴라 슬라이드 · 페이지 · 시트가 같이 바뀐다. 전에는 네 항목(없음 · 실선 · 긴 점선 · 점선)이었다 - 옛 '테두리 긴 점선'(`dash`)은 '테두리 파선'으로(속성 칸 풍선말과 맞춤 · 영어 사전 새 여섯 항목 · 쓰지 않는 '테두리 긴 점선' 뺌).
- 페이지 가져오기: **DOCX 떠 있는 그림 테두리의 테마 색**(f10c60a · PG-237) - `import_docx.Reader` 가 문서 테마(문서 관계의 theme 대상 · 없으면 `word/theme/theme1.xml` · 둘 다 없으면 빈 표)를 새 공용 `shape_style.theme_colors`(dk1 · lt1 · dk2 · lt2 · accent1~6 · hlink · folHlink - `sheet_import._theme_rgb` 의 식을 옮김 · XLSX 결과 그대로)로 읽어 `border_from_ln` 에 넘긴다 → 변형 없는 `a:schemeClr`(tx1 · bg1 · tx2 · bg2 별칭 포함)이 테두리 색으로 돌아온다. 0.26.66 에서는 DOCX 테마 색 테두리를 전부 버렸다.
- 페이지: **PDF(Word 변환) 내보내기에도 흐림 톤 알림**(3e04da4 · PG-236 · PG-237) - Word 길 성공 응답에 `warnings`(중간 DOCX 내보내기 로그의 notice 줄 "흐림 톤 그림 N개는 톤 없이 내보냈습니다" - Word 는 그 DOCX 를 그대로 PDF 로 바꾸니 흐림 톤도 빠진다). 브라우저 인쇄 길은 편집 화면 그대로라 싣지 않는다. 편집기는 그대로(공용 `NexaExport.doneWarn` 이 응답 `warnings` 를 이미 끝 알림에 붙임). 서버 코드가 바뀌어 반영하려면 허브 · 작업 공간 서버 재시작이 필요.
- **한계**: DOCX 그림 테두리에서 색 변형(`lumMod` 등)이 붙은 테마 색 · 테마 파트가 없는 문서의 테마 색 · 그라데이션 · 무늬 선은 전처럼 버리고 경고(`LOST pic_border`) · 줄 안(`wp:inline`) 그림은 여전히 테두리를 붙이지 않는다 · 흐림 톤 자체는 여전히 DOCX · XLSX · PDF 에 넣지 않는다(알림만) · 도형 선 오른쪽 메뉴 항목(실선 · 긴 점선 · 점선)은 그대로.
- 렌더 규칙 그대로(render.js · common.py · export_pptx.py 안 건드림 - 메뉴 · 가져오기 · 서버 응답만).
- 시험: nexa_props_check 165/165(22절 - 9항목 · act 값 · sysDot · svg · 속성 칸 title 과 같은 낱말 · 사전) · nexa_shape_check 155 · menu_keys_check 33/33 · i18n_check · keys_i18n_check · import_border_test 31/31(theme_colors = 옛 식과 같은 결과 · theme1.xml 로 accent1 · tx1 별칭 · lumMod 경고 · 관계의 다른 이름 테마 · 색 표 없는 테마 - 전부 메모리) · export_notice_test 6/6(Word 응답 자리 · log 를 다시 쓰지 않음 · 브라우저 인쇄 응답엔 없음 · 원문 검사 - Word 는 띄우지 않음) · 시나리오 propsfin 56단계(7381a95 · 3927d97 - ①-7 9항목 차례 · 옛 '테두리 긴 점선' 없음 · `svg.nx-dash-i` · ✓ 는 테두리 항목만 / 새 ①-8 sysDot ✓ 점선 · 잠긴 그림 9항목 꺼짐 · 메뉴 고름 = 속성 칸 `[data-ns=bdash].on`).
- 검증: 0.26.69 줄과 같은 b2670.

## 0.26.66 - 2026-12-24 · 가져오기 그림 테두리 되읽기 - 페이지 DOCX 떠 있는 그림 · 시트 XLSX 그림

- 페이지 · 시트 가져오기: **그림 테두리를 되읽는다**(7517a43 · PG-237 '가져오기 그림 테두리' 몫) - 공용 `shape_style.border_from_ln(ln, scheme, lost)` 가 그림 `spPr` 의 `a:ln` 을 `border {c, w pt, dash}` 로(내보내기 `line_xml` 의 역 · 페이지 DOCX 떠 있는 그림 `import_docx._float_image` 의 `pic:spPr/a:ln` · 시트 XLSX 그림 `sheet_import._pic_props` 의 `xdr:spPr/a:ln` 이 같은 함수). 전에는 DOCX · XLSX 에서 가져오면 그림 테두리(색 · 굵기 · 선 모양)가 모두 사라졌다.
  - 굵기 = `w` EMU ÷ 12700(소수 둘째 자리 · 정수면 정수 · `w` 없으면 1pt · 20pt 넘으면 20) · 색 = `a:solidFill` 의 `a:srgbClr`(+ `a:alpha` → 끝 두 자리 · 불투명이면 6자리) · 선 모양 = `a:prstDash` → 9가지 이름(실선 = 키 없음 · `sysDot` → `dot` - PPTX 가져오기와 같은 접기).
  - 테두리 없음으로 읽는 것: `a:ln` 없음 · `a:noFill` · 굵기 0 · 완전 투명 · 채우기 요소 없음.
  - **왕복에서 바뀌는 값(의도)**: `sysDot` → `dot` · 실선은 `dash` 키 없음 · 소문자 색 → 대문자 · `#RRGGBBFF` → `#RRGGBB` · 색 없는 테두리(토큰 · 비움 - 내보내기가 #333333)→ `#333333` · **액자**(`effect: "frame"`)는 내보내기가 그림 선 + 그림자라 **테두리(액자 색 · 굵기 - 기본 흰색 #FFFFFF 4.5pt) + 그림자**로 되읽힌다(페이지만 그림자 · 시트 가져오기는 그림자를 읽지 않아 테두리만 · `effect` 는 사라짐).
- **한계**(경고와 함께 버림 - 조용히 버리지 않는다): 테마 색에 색 변형(`lumMod` 등)이 있는 테두리 · 그라데이션 · 무늬 선 테두리는 옮기지 않고 가져오기 경고 "그림 테두리 N개는 옮기지 않았다(…)" 한 줄(페이지 `LOST pic_border` · 시트 `_import_pictures`). **DOCX 는 테마 색 테두리를 전부 버린다**(DOCX 가져오기는 테마를 읽지 않음) · XLSX 는 테마 표(`_theme_rgb` - 칸 색과 같은 표로 뺌)로 색 변형 없는 테마 색만 푼다. **줄 안(inline) 그림**(`wp:inline` 그림 블록)은 렌더 · 내보내기가 src · w · h · alt 만이라 테두리 · 톤 · 효과 · 투명도 · 자르기 · 링크를 붙이지 않는다. PPTX 가져오기 `_pic_style` 은 그대로(테마 · sysClr · 색 변형 · 투명 처리가 달라 같은 함수로 합치지 않음).
- 렌더 규칙 그대로(render.js · common.py · export_pptx.py 안 건드림 - 가져오기만). 테두리가 없는 파일은 전과 같은 가져오기 결과.
- 시험: 새 단위 `importborder`(import_border_test.py 26) · pictone(pic_tone_test.py 25 - 액자 되읽기 = 흰 테두리 + 그림자 · #112233 6pt) · shape_style_test 왕복 기대값 = 테두리 되읽기(색 대문자) · 새 시나리오 importborder 10단계(3ec191e - 실행 전 · 페이지 DOCX · 시트 XLSX 내보내기 → 다시 가져오기 border 색 · 굵기 · 무늬 · 반투명 · 액자 = 흰 테두리 + 그림자(시트는 테두리만) · 경고 없음 · 화면 border-style).
- 검증(feat/importprops-collab · 기준 3ec191e): 배치 b2669 - regress same 36 · parity 같음 · 단위 161/161 통과 · 시나리오 54 전부 OK(importborder 13.6초 포함) · quick 51/51(out/verify/20261224-132721) · full 166/166 · 건너뜀 8(Office)(out/verify/20261224-133057) · 12974초.

## 0.26.65 - 2026-12-24 · 속성 통일 마무리 - 우클릭 메뉴 링크 항목 · 그림 테두리 선 모양 9가지 · 흐림 톤 내보내기 알림

- 세 편집기: **개체 오른쪽 메뉴에 링크 항목**(07e2b0d) - 공용 `NexaShape.linkItems(l, locked)` + `menu` 의 `a.link`. 차례 = 화면 고유 항목 뒤 구분선 → **링크…** → (링크가 있으면) **링크 열기** · **링크 지우기** → 구분선 → **속성…**. '링크…' 는 속성 탭 링크 칸으로 초점(기능 찾기 `objLink` 와 같은 함수 - 슬라이드 · 페이지 `objLinkFocus` · 시트 `drawLinkFocus`) · '링크 열기' 는 칸의 [열기]와 같은 길(주소 = 새 창 noopener · `#대상` = 문서 안 이동) · '링크 지우기' = 키 삭제(실행 취소 한 단계). **잠긴 개체는 '링크 열기' 만**(켜진 채 · 링크가 없으면 항목 없음 - 잠긴 개체의 값은 바꾸지 않는다). 대상 = 하나 고른 `canLink` 개체 - 슬라이드는 선 · 시트 연결 객체를 빼고(슬라이드 차트는 있음 - DP-P203 과 같음) · 페이지 그림 · 도형 · 글 상자 · 시트 그림 · 닫힌 도형(페이지 · 시트 차트 · 선 · 화살표는 없음). 영어 사전 "링크 열기" · '속성…' = Properties…(a44e6ec - 영어 메뉴 끝 항목이 한국어로 남던 것).
- 세 편집기: **그림 테두리 선 모양 9가지**(5ce7605 · PG-235 '그림 테두리 bdash 3종' 끝) - 페이지 그림 개체 · 시트 그림의 속성 칸 '테두리' 가 도형 선과 같은 공용 `dashRow`(`key: "bdash"` · 묶음 `.nx-dash[role=group][aria-label=테두리 모양]`) - 단추 = **없음** + 선 모양 그림 단추 8(실선 · 파선 · 점선 · 짧은 파선 · 파선-점선 · 긴 파선 · 긴 파선-점선 · 긴 파선-점선-점선 · `sysDot` 은 값만 · 읽으면 '점선' 켜짐). 저장 필드 `border.dash`(9가지 · 실선 = 키 삭제 · 선택자 `[data-ns="bdash"][data-v=…]` 그대로 · 옛 '긴 점선'(`dash`) · '점선'(`dot`)은 값 그대로). 오른쪽 메뉴의 테두리 네 항목은 그대로.
  - 화면은 CSS 로 가깝게(`render.js imgBorderStyle` · `page-render.js borderStyle` - `dot` · `sysDot` = dotted · 그 밖 무늬 = dashed · 없음 · 모르는 값 = solid · 저장값은 그대로).
  - 슬라이드 PPTX `image_border` 가 `a:prstDash` 같은 이름(`dot` = sysDot) · PPTX 가져오기 `_pic_style` 이 테두리 `prstDash` 9가지를 그대로 되읽음(`sysDot` → `dot` · 전에는 dash/dot 둘로 접었다) · DOCX · XLSX 내보내기는 `shape_style.line_xml`(LN_DASH 9가지)이 이미 같은 이름.
- 페이지 · 시트: **흐림 톤 그림 내보내기 알림**(22a4f5e · PG-236) - 흐림 톤(`tone: "blur"`)은 여전히 DOCX · XLSX 에 넣지 않지만, 내보낸 뒤 끝 알림에 "흐림 톤 그림 N개는 톤 없이 내보냈습니다" 를 덧붙인다(전에는 말없이). `shape_style.export_notes` · `NOTICE`(`notice: ` 줄 - export_docx · export_xlsx 가 파일 줄 뒤에 냄) → `server.export_warnings` → 페이지 DOCX(PDF 는 아님) · 시트 XLSX 성공 응답에 `warnings: […]`(가져오기 응답과 같은 이름 · 없으면 응답 그대로) → 공용 `NexaExport.doneWarn` 이 끝 알림 뒤 ' - 글' 로 · 8초(없으면 전과 같은 글 · 5초). 서버 코드가 바뀌어 반영하려면 허브 · 작업 공간 서버 재시작이 필요.
- **렌더 규칙 바뀜**(render.js `imgBorderStyle` · export_pptx.py `image_border` prstDash - 그림 테두리 새 무늬만): 옛 값(없음 · `dash` · `dot` · 실선 · 모르는 값)은 전과 같은 출력(spPr 같음 · regress same 36 · check_parity 같음).
- 시험: 새 단위 `picborder`(pic_border_dash_test.py 10 - 화면 · PPTX · 가져오기 9가지 · 옛 값 같음) · `exportnotice`(export_notice_test.py 5) · nexa_props_check 21 · 22절(161) · nexa_shape_check · menu_keys · ctx_menu14 · nexa_export_check W1 · W2(20) · 새 시나리오 propsfin 53단계(6c00531 - 실행 전 · 세 편집기 우클릭 메뉴 링크… · 링크 열기 · 링크 지우기 · 잠금 · 그림 테두리 9가지 border.dash · 옛 3값 · 흐림 톤 내보내기 warnings · 끝 알림 · 영어).
- 검증(feat/propsfin-collab 340bf8f + 시나리오): 배치 b2668 - regress same 36(기준 7d17eaf) · parity 같음 · export_pptx / import_pptx selftest 통과 · units 28 묶음 전부 통과(nexaprops 161/161) · 시나리오 51 전부 OK · quick 51/51(out/verify/20261224-091044) · full 165/165 · 건너뜀 8(Office)(out/verify/20261224-091356) / 보완 a44e6ec 뒤 i18n_check · propsfin 단독 OK.

## 0.26.64 - 2026-12-24 · 잘린 시트의 잘린 칸 참조 수식은 엑셀 값 그대로 - 표지 farRef · 주황 삼각형 · Enter/Tab 으로 같은 글을 확정하면 풀림

- 시트 가져오기: **한도 밖 칸을 참조하는 수식은 가져온 값을 지킨다**(5af8e83 · PG-232 · 0.26.60 알려진 한계 고침) - 5,000행 · 200열 한도로 잘린 시트에서 잘린 칸을 가리키는 수식(`=IP6000` 등)에 엑셀이 계산해 둔 값(`v`)이 있으면 칸에 표지 `farRef`(= 그때 수식 글)를 붙인다(`sheet_import.far_mark` - `refs_beyond` 판정 재사용). 계산기(`sheetcalc.js` `farKept` · `sheet_calc.py` `far_kept`)는 `farRef === f` 이고 `v` 가 있는 칸을 keep 과 같은 길로 다시 계산하지 않고 그 값을 쓴다 - 그 칸을 쓰는 수식 · 넘친 칸도 그 값으로 계산(전에는 열 때 0). 잘린 칸이 하나도 없으면 표지를 지우고 · 전체 가져오기(큰 파일도 전부 가져오기 · `FULL_LIMITS`)는 표지가 없다.
- **보이는 것**: 표지 칸 왼쪽 위 **주황 삼각형**(`td.far`) + 풍선말 "한도 밖 칸을 참조 - 가져온 값 표시 중 · 제한 없이 다시 가져오면 풀림"(영어 사전 있음 · 메모 · 댓글 풍선말이 먼저).
- **풀리는 길**: 수식 글이 바뀌면(편집 · 행 넣기로 참조가 옮겨짐 · 복사) 저절로 풀리고 다시 계산한다(`writeBack` 이 낡은 표지를 지움 · `putCell` 이 글이 바뀐 표지를 지움) · **같은 글을 Enter · Tab 으로 확정**해도 푼다(0b99a92 · 607abc8 - 칸 안 편집 `endEdit(sure)` · 입력줄 Enter/Tab · `farAt`) · 다른 칸 누르기 · 초점 잃음 · 화살표 · 탭 전환 · 저장으로 편집이 끝나면 글이 같을 때 아무 일도 하지 않는다(들여다보려 열었다 나가도 값 유지) · Esc 는 그대로 · 푼 것은 **Ctrl+Z 한 단계**(mutate 한 번) · **제한 없이 다시 가져오면** 표지 없이 바른 값. 서식 지우기는 표지를 남기고 · 서식 복사 · 채우기는 표지를 서식으로 옮기지 않는다(`sheetx` · `sheetfill` CONTENT).
- 저장 필드: 칸 `farRef`(글 - 가져온 수식 글 · `sheet_doc` 검사 = 글만). 다시 가져오기 판정 해시(`server._import_norm`)는 `farRef` 를 뺀다(같은 글로 풀어도 '고친 것' 으로 보지 않음). XLSX 내보내기는 수식 + 가져온 값 그대로(`<f>IP6000</f><v>6000250</v>`).
- 고침(협업 시나리오가 찾음): 표지 칸에 같은 수식을 다시 입력해도 표지가 풀리지 않던 것 - 같은 글이면 `setInput` 을 부르지 않았다(0b99a92) → 풀기는 Enter · Tab 확정 때만으로 좁힘(607abc8 - 다른 길로 나가면 유지).
- 렌더 규칙 그대로(render.js · common.py · export_pptx.py 안 건드림 - 시트 계산 · 화면 · 가져오기만).
- 시험: 새 단위 `sheetfarref`(sheet_farref_check.js 26 → 32 → 36 - 계산 · 배선 정적 + `setInput` 원문을 떼어 실행한 넣기 결정 · `endEdit sure`) · `sheetfarrefpy`(sheet_farref_test.py 17 - far_mark · 메모리 xlsx 작은 한도 잘림 · 안 잘림 · 전체 · sheet_calc 표지 칸) · 시나리오 importnolimit 24 → 35단계(6b4f8ad · 45b424a - 표지 · 주황 삼각형 · 한/영 풍선말 · 의존 수식 = 가져온 값 · 같은 글 Enter → 풀려 다시 계산 · ⓗ 확정 없이 나가면(초점 잃음) 표지 · 값 유지 · ⓘ 입력줄 같은 글 Enter → 풀림 · Ctrl+Z 한 번에 돌아옴 · 열기만 → 다시 가져오기 200 · noLimit 표지 없음 · XLSX 수식 + 값 그대로).
- 검증: 0.26.63 줄과 같은 묶음(feat/pictone-collab 444646c · 배치 b2667).

## 0.26.63 - 2026-12-24 · 그림 톤 · 효과를 세 편집기에 같게 - 공용 그림 단추(톤 5 · 효과 여섯 · 세기 · 빛 색 · 액자) · 페이지 · 시트 도형 효과

- 세 편집기: **그림 톤 · 효과**(22655f6 · 속성 통일 2단계 · PG-230 '톤') - 공용 `nexa-shape.js` 의 그림(SVG) 단추 `toneRow`(톤) · `effectRow`(효과 + 세기 + 페이지 · 시트는 빛 색 · 액자 색 · 액자 굵기) · `setFx` · `fxPortable` · `fxFocus` · `fxCommands` · `canFx`. 슬라이드는 전의 칸 꼴(`.seg[data-k=tone|effect|effectLevel]`)을 그대로 두고 그림 단추로 · 페이지 · 시트는 `data-ns`.
- **톤**(`tone` - 슬라이드 그림과 같은 값): 원본 · 흑백(`gray`) · 흐리게(`blur`) · 어둡게(`dim`) · 세피아(`sepia`) 단추 5개(작은 풍경 그림에 그 톤 · 풍선말 = 이름 · '원본' = 키 삭제)를 페이지 그림 개체 · 시트 그림에도. 화면 `page-render.js toneCss`(= render.js TONE · 그림에만 - 잘린 그림은 안쪽 img · 그림자 앞).
- **그림 효과**(슬라이드와 같은 필드 · 값): 없음 · 둥근 모서리 · **원 모양**(`circle` - 풍선말 · 영어 Circle · 도형 이름 '원'(Ellipse)과 구별) · 부드러운 가장자리 · **액자**(`frame`) · **빛**(`glow`) 여섯 + **효과 세기** 약 · 중 · 강(`effectLevel` 1 · 2 · 3 - 원 밖 · 풍선말 '효과 세기 · 약|중|강' · `aria-pressed`) · 빛 색(`effectColor` · 없으면 기본 `#C8553D`) · 액자 색(`frameColor` · 없으면 흰색) · 액자 굵기(pt)(`frameWidth` - 저장 px · 비우면 수준 기본 약 2.25 · 중 4.5 · 강 7.5pt). **액자가 테두리를 이긴다** - 액자면 테두리 칸 · 메뉴 항목이 없고 테두리 대신 액자 선 + 그림자가 없으면 기본 그림자(슬라이드 규칙).
- **도형 효과**(페이지 · 시트 닫힌 도형 - 슬라이드 도형과 같은 셋): 없음 · 빛 · 부드러운 가장자리 + 세기 · 빛 색(화면 `shapeFx` - drop-shadow · 마스크). 선 · 화살표 · 차트는 없다.
- **정리 한 함수**(b5738a0 · `setFx` - 공용 apply 와 슬라이드 setProp 이 같이 씀): 없음 = `effect` · `effectLevel` · `effectColor` · `frameColor` · `frameWidth` 다섯 키 삭제 · 새 효과에 안 맞는 빛 색 · 액자 색 · 두께 삭제(세기는 남김) · 저장된 문서는 편집할 때만 고친다(남은 낡은 필드는 render.js · PPTX 결과를 바꾸지 않음 - 순수 검사). 슬라이드 빛 색 '(없음)' = 키 삭제(전에는 `""` 저장) · 슬라이드 칸 이름 **액자 색** · **액자 굵기(pt)**(`data-k` 그대로).
- 함께 따라가는 것: 기능 찾기 **그림 톤…**(`picTone`) · **효과…**(`objEffect`)(세 편집기 같은 id - 속성 탭의 그 칸으로 · 잠긴 것 뺌) · 잠기면 단추 꺼짐 · 화면 사이 **복사 · 붙여넣기**에 톤 · 효과(`fxPortable` · 색 토큰은 #RRGGBB 로) · 영어 사전 · **실행 취소** 한 단계. 페이지 · 시트 속성 패널은 번역 범위 밖(PG-172)이라 영어 화면에서도 한국어 그대로(사전 · 기능 찾기만 영어).
- 내보내기 · 가져오기: DOCX/XLSX 그림 `a:blip` 안 `a:grayscl` · `a:lum` · `a:duotone`(PPTX 와 같은 꼴 · **blur 는 내보내지 않는다** - 확장이 Word/Excel 에서 안전한지 확인 못 함) · `a:glow`(그림자 앞 - DrawingML 차례) · `a:softEdge` · 액자 = `a:ln` + 기본 그림자(`shape_style.pic_fx_xml` · `shape_fx_xml` 공용) / 가져오기 되읽기 = 톤(`tone_from_blip`) · 빛 · 부드러운 가장자리(`fx_of_pic` · DOCX 도형 `fx_of_shape`) · 액자는 테두리 + 그림자로 읽힌다. 저장 검사 `shape_style.check_tone` · `check_effect`(page_doc · sheet_doc - 도형은 glow · softEdge 만 · 톤은 그림만).
- 톤 · 새 효과가 없는 문서는 전과 같은 바이트(옛 모듈과 DOCX 파트 · XLSX drawing sha 같음).
- 렌더 규칙 그대로(render.js · common.py · export_pptx.py 안 건드림 - 슬라이드 렌더 · PPTX 같음 · check_parity 같음 · 페이지 · 시트가 슬라이드 값을 따라감).
- 시험: 새 단위 `pictone`(pic_tone_test.py 24 → 25 - 페이지 · 시트 값 = render.js · export_pptx 원문 · 검사 · DOCX/XLSX 왕복 · 7절 PPTX) · nexa_props_check 19 · 20절(146 → 151) · nexa_shape_check 기대 · effect · docstruct 단위 · 새 시나리오 pictone 52단계(5f033d0 · f05da55 · 3b69b3f - 세 편집기 톤 4 · 효과 · 세기 · 빛 색 · 액자 · 테두리 칸 숨김 · 없음 → 필드 삭제 · 잠금 · 복사 · 명령 · 영어 풍선말 · 실행 취소 · 다시 열기 / 시험 쪽 고침: 페이지 · 시트 메뉴는 '복제' · 한국어 쪽은 `lang=ko` 로 열기(슬라이드 ⑪ 의 `?lang=en` 이 localStorage 에 남음) · ⑪ 페이지 · 시트는 속성 패널이 번역 범위 밖이라 한국어 그대로 + 사전 · 기능 찾기만 영어) · shapecommon ⑥ 슬라이드 효과 select → 그림 단추.
- 검증(0.26.63 · 0.26.64 묶음 · feat/pictone-collab 444646c): 배치 b2667 - regress same 36(기준 6eb11ce) · parity 같음 · units 17 묶음 전부 통과(nexaprops 151/151) · 시나리오 50 전부 OK · quick 51/51(out/verify/20261224-044930) · full 162/163(out/verify/20261224-045250 · 실패 = editor 묶음 common_test '시트 덱 탭 줄 끌기' 1단계 - 단독 재실행 OK 192.7초 · 실제 끌기 흔들림으로 판단 · 0.26.62 full 에선 통과).

## 0.26.62 - 2026-12-24 · 선 모양 · 화살촉을 세 편집기에 같게 - 공용 그림 단추(무늬 8종 · 화살촉 6종 × 3크기) · 탭 이름 바꾸기가 개체 링크도 고침

- 세 편집기: **선 모양 · 화살촉**(445a690 · 속성 통일 2단계 · PG-230 '선 모양') - 공용 `nexa-shape.js` 의 그림(SVG) 단추 `dashRow`(선 모양) · `arrowRow`(화살촉) · `arrowOf` · `setArrow` · `swapEnds` · `endsOf` · `lineFocus` · `lineCommands`. 슬라이드 선 칸의 선 모양 · 화살촉 고르기(select)도 같은 공용 칸으로(슬라이드 고유 칸은 선 경로만 남김) · 어댑터 `toShape`/`fromShape` 가 `head` · `arrowStart` · `arrowEnd` 를 넘긴다.
- **선 모양**: 실선 · 파선 · 점선 · 짧은 파선 · 파선-점선 · 긴 파선 · 긴 파선-점선 · 긴 파선-점선-점선 **8가지 단추**(슬라이드 `LINE_DASHES` 와 같은 이름 · 같은 무늬 · 닫힌 도형은 맨 앞에 '없음') - 페이지 · 시트 도형 `line.dash` 도 9가지 값(`sysDot` 은 `dot` 과 같은 무늬라 단추 없음 · 읽으면 '점선' 켜짐). 옛 '긴 점선'(`dash`) · '점선'(`dot`)은 값 그대로 = 파선 · 점선. 풍선말 = 이름 · `data-ns="dash"` 그대로 · 마지막 선 모양 기억(`NexaColor` 목록)은 전처럼 세 가지만.
- **화살촉**: 선 · 화살표에 끝마다(시작 · 끝) 종류 6(없음 · 삼각형 · 열린 화살표 · 스텔스 · 마름모 · 원) + 크기 3(작게 · 보통 · 크게) 단추 - 저장 필드 `arrowStart` · `arrowEnd` `{type, size}`(슬라이드 필드 그대로)를 페이지 `objects[]` · 시트 `drawings[]` 선 · 화살표에도. 종류가 '없음'이면 크기 단추가 꺼진다. 필드가 없으면 전처럼 `head`(삼각 · 크게)로 그리고, 한 끝을 고치면 `head` 도 맞춘다(화살표는 늘 · 선은 `head` 가 이미 있을 때만 = 슬라이드 선) · 옛 꼴과 같아지면 키를 지운다(문서 JSON · 내보낸 XML 이 전과 같다). 슬라이드 '머리' 칸은 그대로 두고 머리를 바꾸면 어긋난 끝의 화살촉은 옛 꼴로(`setHead` 와 같다).
- 함께 따라가는 것: **끝점 끌기**로 두 끝이 바뀌면 화살촉도 옮긴다(`swapEnds` - 페이지 · 시트) · **잠금**이면 칸이 꺼짐 · **복사 · 붙여넣기**에 화살촉이 실린다(`endsOf` · `nexa-clip` 공용 꼴) · 기능 찾기 **선 모양…**(`lineDash`) · **화살촉…**(`arrowHeads`)(세 편집기 같은 id - 속성 탭의 그 칸으로) · 영어 사전 · **실행 취소** 한 단계.
- 화면 · 내보내기 · 가져오기: 페이지 `page-render` 가 화살촉 종류별 꼴과 새 무늬를 그린다(시트 `shapeHtml` 이 화살촉을 넘김) · DOCX · XLSX `a:prstDash` 같은 이름 · `a:headEnd`/`a:tailEnd` `type · w · len`(PPTX 와 같은 꼴) · XLSX 도형 테두리 `dash_type` 9가지 / DOCX 가져오기 = `prstDash` 이름 그대로 · 화살촉 `ends_from_ln`(옛 `type="triangle"` 만이면 적지 않음) · 검사 `shape_style.DASHES` 9가지 · `check_arrows`(page_doc · sheet_doc - 선 · 화살표만).
- 고침: 시트 끝점 끌기로 두 끝이 바뀌면 미리 보기만 화살촉을 따라가고 저장은 `flip` · `head` 만 옮기던 것(e58ee1f - commit 이 `lineAfter` 결과의 `arrowStart` · `arrowEnd` 도 옮김 · 같은 실행 취소 한 단계). 슬라이드 선의 head 없는 화살촉(공용 칸)과 옛 고르기 칸(head 를 늘 적음)이 render.js · PPTX 에서 같게 그려지는지 확인(의도대로 - DP-P204).
- **탭 이름 바꾸기가 개체 링크도 고침**(7e67190 · PG-234): 시트 탭 이름을 바꾸면 모든 탭의 그림 · 도형 링크 `#옛탭!A1` 도 새 이름으로(칸 링크와 같은 규칙 - 공백 있는 이름은 따옴표 `#'자료 2'!B3` · 대소문자 무시) · **Ctrl+Z 한 번에** 칸 링크와 함께 돌아간다(`renameRefs` · `renameTab` 의 같은 mutate). 탭 삭제 · 복제는 칸 링크처럼 그대로 · 페이지 책갈피 이름 바꾸기는 글자 링크처럼 따라가지 않음.
- 렌더 규칙 그대로(render.js · common.py · export_pptx.py 안 건드림 - 슬라이드 렌더 · PPTX 같음 · check_parity 같음). 필드가 없는 문서는 화면 SVG · DOCX · XLSX `a:ln` 이 전과 같다.
- 시험: 새 단위 `linestyle`(line_style_test - 순수 16 + 5절 head 없는 선 · 화살표 6사례) · 새 `xlsxlinestyle`(xlsx_line_style_test) · nexa_props_check 16 · 17절(134) · sheet_tab_rename_check 3항목(개체 링크 · 따옴표 없는 이름 · 탭 삭제 배선) · 새 시나리오 linestyle 42단계(3215395 · a580a8a - 세 편집기 단추 → 저장 · 무늬 · 촉 · none 크기 꺼짐 · 머리 칸 · 끝점 끌기 · 잠금 · 복사 · 명령 · 키 삭제 · 실행 취소 · 다시 열기) · shapes2 ③a ③c 선 고르기 → 공용 단추 · objlink ⑨-2 탭 이름 바꾸기 → 개체 · 칸 링크 새 이름 · Ctrl+Z 함께 복귀(fe63630 · 44단계).
- 검증(feat/linestyle-collab fe63630): 배치 b2666 - regress same 36(기준 84168d5) · parity 같음 · units 11 묶음 전부 통과(nexaprops 134/134) · 시나리오 48 전부 OK · quick 51/51(out/verify/20261224-010635) · full 160/160 통과 · 건너뜀 8(Office)(out/verify/20261224-011015).

## 0.26.61 - 2026-12-23 · 개체 링크를 세 편집기에 같게 - 페이지 · 시트 그림 · 도형 · 글 상자에도 링크 · 없는 #대상은 저장 전에 거절

- 세 편집기: **개체 링크**(65b7f9d · 속성 통일 2단계 · PG-230) - 슬라이드 요소에만 있던 링크를 페이지 · 시트의 그림 · 도형 · 글 상자에(선 · 화살표 · 페이지 · 시트 차트 제외 - `canLink`). 저장 필드 `link`(글 · 슬라이드와 같은 필드) - 페이지 `objects[]` · 시트 `drawings[]` · 없으면 전과 같다(문서 JSON · 내보내기 글 같음). 공용 `nexa-shape.js` - `linkSafe`(거르기) · `linkWhy`(받지 않는 까닭) · `setLink` · `linkRow`(칸 `input[data-nx-link]` + **[열기]** `button[data-nx-linkopen]`) · `bindLink` · `linkOpen` · `linkClick` · `linkCommand`.
- **걸 수 있는 값**: `http(s)://` · `mailto:` · 문서 안 `#대상`(그 화면의 글자 · 칸 링크와 같은 표기 - 페이지 `#책갈피` · `#블록 id`(제목 아닌 문단 id 도) / 시트 `#탭!A1` · `#A1` · `#이름 정의` / 슬라이드 `#번호` · `#슬라이드 id`) · `www.…` 은 `https://` 를 붙인다 · `javascript:` · `data:` · `file:` · 파일 경로는 거절("http(s):// · mailto: 로 시작하는 주소나 #대상만 걸 수 있습니다").
- **없는 #대상은 저장 전 거절**(3931576 · 세 편집기 같은 길 - 공용 `linkWhy` + `bindLink` 의 `check`): 페이지 "그런 책갈피 · 제목이 없습니다: …" · 슬라이드 "그런 슬라이드가 없습니다: #99"(`slideLinkWhy` - followLink 와 같은 해석 · 속성 칸 · 서식 줄 메뉴) · 시트 "그런 탭 · 칸이 없습니다: …"(`hrefCell` → `drawLinkWhy`) - 알림 뒤 칸은 원래 값. 이미 저장된 낡은 링크 · 가져오기 · 붙여넣기 값은 그대로 두고 열 때 알린다("열 수 없는 링크: …").
- **열기**: 편집 중 그냥 누르기 = 고르기 · **Ctrl+누르기** = 열기(주소 = 새 창 `noopener` · `#대상` = 문서 안 이동 - 페이지 goRef · 시트 followHref · Shift · Alt 와 같이 누르면 전처럼 여럿 고르기) · 칸의 [열기]도 같은 길 · 풍선말 "Ctrl+클릭 = … 로 이동 / 열기". 잠긴 개체는 칸이 꺼지고 [열기]만 남는다(`lockPanel` · `data-nx-keep`). 기능 찾기 **objLink "개체 링크…"**(세 편집기 같은 id · 속성 탭 링크 칸으로 · 시트는 하나 고를 때만). 슬라이드 차트는 전처럼 링크 칸이 있다(페이지 · 시트 차트는 없음 · DP-P203).
- 내보내기 · 가져오기: DOCX `wp:docPr` 안 `a:hlinkClick` + 관계(주소 = External · `#책갈피` = 그 책갈피 이름) · `import_docx` 가 되읽음(javascript: 버림) / XLSX `xdr:cNvPr` 안 `a:hlinkClick`(XlsxWriter `url` · 주소 = External · `#탭!A1` 은 TargetMode 없음 - 칸 링크와 같은 꼴) · 가져오기는 Excel 없는 그림 길 `_pic_link` 만(Excel 로 PNG 가 되는 도형 링크는 아직 못 읽음 - PG-234). 슬라이드 PPTX 는 그대로.
- 고침: 영어 화면에서 슬라이드 링크 풍선말이 'go to 슬라이드 #3' 으로 나오던 것(832a0d0 - 새 일반 개체 링크 패턴이 whole 이라 슬라이드 전용 패턴보다 먼저 잡음 → whole 아님 + `(?!슬라이드 )` · full 에서 pageui 가 잡음).
- 렌더 규칙 그대로(render.js · common.py · export_pptx.py 안 건드림).
- 시험: 새 단위 `objlink`(obj_link_test 14 - 거르기 · 검사 · DOCX 왕복) · 새 `xlsxobjlink`(xlsx_obj_link_test) · nexa_props_check 14 · 15 · 16절(111) · i18n_check 8문구 · sheet_tab_rename_check 배선(hrefCell) · 새 시나리오 objlink 43단계(62e0af6 · d647f3f - 세 편집기 칸 입력 → link · www. → https · javascript:/data:/file: 거절 · 없는 #대상 거절 · [열기] · Ctrl+누르기 noopener/문서 안 이동 · 잠금 · objLink · 선/차트 · 슬라이드 회귀 · 실행 취소 · 다시 열기).
- 검증(feat/objlink-collab): 배치 b2663 - regress same 36 · parity 같음 · units 14 통과 · 시나리오 47 OK · quick 51/51(out/verify/20261223-210319) · full 157/158(20261223-210701 · 실패 pageui = 영어 풍선말 결함 → 832a0d0 고침) / 보완 확인 b2664 - units 통과 · objlink 단독 OK · pageui 단독 통과 · quick 51/51(20261223-235400).

## 0.26.60 - 2026-12-23 · 엑셀 가져오기 '큰 파일도 전부 가져오기' - 5,000행 · 200열 한도 풀기 · 잘린 시트는 제한 없이 다시 가져오기

- 시트 가져오기: 새 문서 창 · 시트 '자세히' 창 · 시작 페이지에 체크 **큰 파일도 전부 가져오기**(켜면 5,000행 · 200열을 넘는 칸까지 · 고른 값은 `nexa-import-nolimit` 에 기억 · 세 창 같은 키). 끄면 전과 같다(문서 JSON 같음). 서버 `import` 의 `noLimit` · 응답 `cut` · `stats.tabs[{name, rows, cols, cells, dropped, srcRows, srcCols}]` · CLI `sheet_import --no-limit` · 허브 `init_workspace --sheet-import-no-limit`.
- **잘렸을 때**: 경고 "{탭}: 5000행·200열을 넘는 칸 {n}개는 옮기지 않았다(원본 {R}행 × {C}열)" + 옮기지 않은 칸을 참조하는 수식 수(2만 개까지 세고 넘으면 '이상') · 숨긴 행이 2000 에서 잘리면 한 줄(전에는 말없이). 새 문서 창에 **[제한 없이 다시 가져오기]** · 큰 문서(칸 20만 개 · 열 500 이상)면 한 줄 안내. 열린 시트에는 띠 `#importNotice`("큰 파일이라 5,000행 · 200열까지만 가져왔습니다" + 단추 · 닫을 때까지 · `sessionStorage nexaImportCut`) · 기능 찾기 `reimportFull`.
- **다시 가져오기**(`POST /api/decks {action:"reimport", id, noLimit}`): 원본(`out/import/` 안만) 옆 `<원본>.import.json` 의 가져온 id · 내용 해시와 지금 문서가 같을 때만 같은 id 로 다시 만든다(백업 · 원장). 해시(`_import_norm` · 표 ver 2 - 옛 표는 모름)는 다시 계산만으로 바뀌는 것(updated · id · 수식 칸 v · 넘친 칸 v/sp)을 뺀다(b0e5a9e - 열기만 해도 409 가 나던 것) · 그래도 다르면 409 `code: "changed"` → 화면이 확인 창(NexaDialog.confirm)으로 묻고 `force: true` 로 다시(고친 것은 기록 탭의 이전 판으로). 고친 것이 있는 열린 시트(dirty · 편집 중)는 다시 가져오지 않는다.
- 알려진 한계: 잘린 시트에서 잘린 칸을 가리키는 수식(`=IP6000` 등)은 열 때 다시 계산되어 0 이 된다 - 이번 판은 그대로(경고 띠 + 제한 없이 다시 가져오기가 길 · PG-232) / 큰 문서 부하(PG-233): 열 가상 스크롤 없음 · 큰 문서 실행 취소 메모리 · 큰 XLSX 에서 ElementTree 0.9GB.
- 렌더 규칙 그대로(render.js · common.py · export_pptx.py 안 건드림).
- 시험: 새 단위 `sheetimportui`(sheet_import_ui_check - 가짜 문서로 새 문서 창 · 원문 배선 · 영어 사전) · 새 시나리오 importnolimit 25단계(81236b8 · 9186655 · 4f54038 - 듬성 XLSX 가져오기 → 열기 → 띠 다시 가져오기 · 열기만 하면 200 · 고친 뒤 확인 창 취소/다시 가져오기 · 새 문서 창 · 경로 검사).
- 검증(0.26.58 ~ 60 묶음 · feat/props2-collab): 배치 b2662 - regress same 35 · parity 같음 · units 통과 · 시나리오 47 중 slidedrag 1 = 시험 기대(굵기 pt · 잠긴 하나는 회전 대상 아님 - 98e1fea 고침 · 단독 OK) · 새 시나리오 lockunify 37 · rotflip 41 · importnolimit 25 OK / quick 51/51(out/verify/20261223-174450) · full 155/156(20261223-174738 · 실패 editor 묶음 = slidedrag 같은 것 · 고침 뒤 단독 OK)

## 0.26.59 - 2026-12-23 · 시트 그림 회전 · 세 편집기 좌우 · 상하 뒤집기 - 돌릴 수 있는 것만(잠긴 것 · 선 · 표 · 차트 제외)

- 시트: **그림 회전**(0bfc0f7) - 그림에 `rot`(도형과 같은 필드 · 없으면 0 · 기존 문서 불변) · 회전 손잡이 · 속성 회전(°) 칸 · 맥락 메뉴 회전 · 돌린 그림 크기 조절(축 기준) · 복사 · 붙여넣기에서 rot 보존(전에는 버림). XLSX 내보내기 그림 `xfrm rot` · 45°~134° · 225°~314° 는 앵커도 돌린 뒤 상자로(도형과 같은 규칙) · 가져오기가 거꾸로 풀어 자리 · 크기 왕복 같게 · 회전 없는 그림만 든 문서는 전과 같은 바이트.
- 세 편집기: **좌우 · 상하 뒤집기**(2331add) - 닫힌 도형 · 글 상자 · 그림에 `flipH` · `flipV`(슬라이드와 같은 필드 · `true` 만 · 없으면 전과 같다). 패널 = 공용 `rotRow`(회전(°) + 아이콘 단추 `.nx-flip-b[data-flip]` · 켜짐 aria-pressed) - 시트 · 페이지는 순서 · 맞춤 아래 · 슬라이드는 자리 그대로 · 오른쪽 메뉴 회전 묶음에 뒤집기 · 기능 찾기 `flipH` · `flipV`. 그리기 차례 rotate → scaleX(-1) → scaleY(-1)(슬라이드와 같음 · 좌우 뒤집기의 글은 되돌림 · 상하는 글도 뒤집힘). DOCX · XLSX 내보내기 · 가져오기에 flipH · flipV(선의 기울기 flip 은 따로 그대로).
- **대상 판정 한 함수**(a581e2b · ebd9588 · 6c34a5b · 84ee696): 공용 `NexaShape.canTurn`(잠기지 않음 · 선 · 화살표 아님 · 차트 아님) · 슬라이드 `TURNABLE`(= 돌릴 수 있는 종류 && 안 잠김) - 패널 ⇋⇅ · 회전 칸 · 서식 줄 ↻ ▾ · 오른쪽 메뉴 · 기능 찾기가 같은 대상(여럿 고름이면 돌릴 수 있는 것만 바꾸고 나머지는 건너뜀 · 회전 '섞임' 판정도 그 대상) · 대상이 없으면 칸 · 단추 꺼짐. 잠긴 요소 하나만 고르면 메뉴에 회전 · 그림자 묶음이 나오지 않는다. 슬라이드 여럿 고름의 다른 칸(위치 · 크기 · 🔗 · 공통 칸 · 색 · 묶음 단추 · 서식 줄 · 메뉴 · 기능 찾기)도 `editEls`(고른 것 중 안 잠긴 것)만 바꾼다(전에는 잠긴 요소도 바뀜 · 대상이 없으면 실행 취소 단계 없음 · 잠금 토글만 예외).
- **붙여넣기 사본은 잠기지 않는다**(84ee696 · 공용 `NexaObjects.unlocked`) - 세 편집기 · 편집기 사이 붙여넣기 · 잘라 붙이기 · 다른 작업 공간 · 페이지 · 시트 Ctrl+D 복제(전에는 잠긴 사본). 시트 여럿 고른 패널에도 회전 · 뒤집기 줄.
- 렌더 규칙 그대로(render.js · common.py · export_pptx.py 안 건드림 - 슬라이드는 이미 flipH · flipV).
- 시험: nexa_props_check 12 + 4 + 5 사례(83 → 87 → 93) · nexa_clip_check 잠긴 개체 붙여넣기 · page_docx · page_import · sheet_roundtrip 뒤집기 · 그림 회전 왕복(961fd1a) · xlsx_rot_anchor 그림 앵커 · 새 시나리오 rotflip 41단계(954fa85 · bad28ae · da7b08f · 9186655). 검증은 0.26.60 줄.

## 0.26.58 - 2026-12-23 · 잠금을 세 편집기에 같게 · 슬라이드 선 굵기 pt 표시 · 슬라이드 차트 계열 색

- 세 편집기: **개체 잠금**(c1814d4) - 페이지 · 시트의 떠 있는 개체(그림 · 도형 · 글 상자 · 차트)에도 `locked: true`(슬라이드와 같은 필드 · 없으면 안 잠김 · 내보내기 그대로). 패널 머리 오른쪽 자물쇠 단추 `button.nx-lockb`(aria-pressed) · 잠기면 칸이 꺼짐(자물쇠 · 복사만 남음) · 오른쪽 메뉴 지우기 바로 뒤 **잠금 / 잠금 풀기**(세 편집기 같은 자리 · 잠기면 맞춤 › · 순서 · 채움 · 선 등도 꺼짐) · 기능 찾기 `lock` · 고른 잠긴 개체에 `nx-locked`(손잡이 감춤 · 점선). 잠긴 개체는 옮기기 · 크기 · 회전 · 지우기 · 순서 · 맞춤 · 글 편집에서 빠지고(어느 길로 와도 가드) 복제본은 풀린다. 슬라이드는 패널 잠금 스위치 · 서식 줄 🔒 를 같은 자물쇠 그림으로 · `toggleLock` 한 함수 · 모두 잠긴 요소의 패널 칸 · 서식 줄 바꾸는 단추를 끈다(복제 · 잠금 · 서식 복사 · 메모만).
- 슬라이드: **선 굵기를 pt 로**(0857654) - 저장은 px 그대로(문서 · 렌더 · PPTX 불변) · 공용 `NexaShape.lwPt`/`lwPx`(같은 pt 를 다시 고르면 옛 px 그대로 - 2px = 1.5pt) · 이름표 **굵기(pt)** · 빠른 단추 0.5 · 1 · 2pt(페이지 · 시트와 같은 목록) · 메뉴 '선 굵게 (2pt)' 등 · 서식 줄 두께(pt) · 액자 그림 테두리(pt). 모서리 토큰 · 표 칸 테두리 글 칸은 그대로.
- 슬라이드: **차트 계열 색 칸**(d5f125b) - 시트 차트와 같은 꼴(공용 `NexaShape.seriesRow` · 계열(원형 · 도넛 = 범주)마다 색 단추 `data-sercolor` · 12개까지) → 공용 색 창 · **기본 색으로**(colors 필드 삭제) · 값은 기존 `colors` 배열 그대로(빈 자리 = 기본 팔레트 · 렌더 · PPTX 와 같음).
- 알려진 차이(DP-P201): 모서리 토큰 · 슬라이드 id 편집은 이번 통일에서 빼고 편집기별로 둔다.
- 렌더 규칙 그대로(render.js · common.py · export_pptx.py 안 건드림).
- 시험: nexa_props_check 0.26.58 29사례(38 → 67 · babc48a) · 기대 갱신(nexa_align_check · sheet_chart_check) · 새 시나리오 lockunify 37단계(9cae04c · 9186655) · slidedrag 기대(98e1fea - 굵기 pt). 검증은 0.26.60 줄.

## 0.26.57 - 2026-12-23 · 맞춤 안내선 보강 + 맞춤 줄 - 크기 조절도 붙음 · 같은 크기 · 같은 간격 표시 · 속성 패널 정렬 단추 8개

- 세 편집기: 작은 개체를 이웃 도형 · 글 상자 · 그림에 PowerPoint 처럼 맞춘다. **크기 조절** 때도 끄는 변이 목표선에 붙고(격자 뒤 · 비율 유지면 한 축 · 돌린 개체 · 선 · Ctrl 끌기는 제외) · 같은 크기면 표시(`.nx-guide.eq`) · 같은 간격이면 표시(`.nx-guide.gap` · 가까운 40개 중) · 축마다 가장 가까운 하나만 · 선은 두 상자 사이 범위만(틀 선은 전체).
- **목표선**: 슬라이드 = 안전 여백 64 선 · 묶음의 자식 상자도 목표 · 페이지 = 같은 쪽 개체만 + 본문 위 · 가운데 · 아래 · 쪽 가운데 세로선 · 시트 = 다른 그림 · 도형.
- **맞춤 줄**(속성 패널 '순서' 아래 · SVG 단추 8개 = 맞춤 6 + 가로/세로 간격 같게): 하나 고름 = 슬라이드/쪽 기준(시트는 꺼짐 + 까닭) · 둘 이상 = 둘레 상자 기준 + 토글 **슬라이드에 맞춤**/**쪽에 맞춤**(키 `nexa-alignTo:<편집기>` · 켜면 간격 같게가 둘부터 켜짐 · 토글은 실행 취소 단계를 늘리지 않음). 맥락 메뉴 · ✥ 메뉴 **맞춤 ›** · 기능 찾기 `맞춤:` 8개(`align:l|c|r|t|m|b|dx|dy`).
- **옵션 창 '편집' 탭** + `맞춤 안내선`(키 `nexa-guides` · 끄면 격자만).
- **공용 계산**(2cddf1c · nexa-objects) - resizeSnap(변 달라붙기 · 같은 크기) · gapSnap(같은 간격 - 가장자리 목표와 더 가까운 쪽 하나) · targetsOf · lineSpan(범위 선) · guideHtml(선은 층 바로 아래 · 표시는 `.nx-gmarks`) · guidesOn · alignWhy · alignPlan. **배선**(750ed8d) - 슬라이드 목표 한 함수 slideTargets · 페이지 목표 · 공용 `NexaShape.alignRow` · 메뉴 · 기능 찾기 · 영어 사전 · 옵션을 끌기 시작 때 한 번만 읽음(4653942).
- **고침**(ff5efd9 - 검증에서 찾음): 둘 고름 + 토글을 켜도 간격 같게 단추가 흐린 채 - 패널 change 처리기가 먼저 다시 그려 기억이 아직 없었다 → 저장을 document capture 단계로 · 슬라이드 onPropChange 가 토글 입력을 요소 속성으로 받아 헛 실행 취소 단계가 생기던 것도.
- 결정 대기(DP-P200 · PG-231): 페이지의 문단 기준(`rel: "para"`) 개체와 선은 맞춤 대상에서 뺐다.
- 렌더 규칙 그대로(편집 화면 동작만 · 저장 JSON 그대로 · render.js · export_pptx.py 그대로).
- 시험: 새 단위 `nexaalign`(nexa_align_check - 2cddf1c 34 · 750ed8d 31 · ff5efd9 3사례 · 사용자 장면 포함) · 새 시나리오 `alignguide_test` 25단계(cd60db8 - 끌기 변 붙음 · 선 범위 · Ctrl 자유 · 옵션 끔 = 격자만 · 같은 크기 · 같은 간격 · 맞춤 1/2/3 고름 · 토글 · 맥락 메뉴 · Alt+Q · 페이지 2쪽 · 시트) · 시험 기대 고침(e2c09ff - slidedrag 묶음 gg 920 → 904(자식 상자도 목표) · sheetx e 손잡이 격자 단계는 안내선 끄고 · prefs 편집 탭 · pageui 투명도 칸 data-ns).
- 검증: 두 판을 한 가지(feat/align-collab)로 - 0.26.57 단독(b2659): units 26 통과(nexaalign 포함) · alignguide_test 25단계(⑮ 결함 → ff5efd9 고침 → OK) · 시나리오 38 + pageui 중 실패 5 는 모두 시험 기대(slidedrag 묶음 자식 상자 목표 · sheetx 새 붙음 · prefs 편집 탭 · pageui 투명도 data-ns) 고쳐 단독 OK / 묶음: quick 51/51(20261223-142050) · full 154/155(20261223-142340 · 7477초 - editor 묶음의 floatstack_test 는 시험 setNum 이 그림 🔗 고정에 걸림(3b24d12 고침 · 단독 OK 85초) · common_test 시트 탭 줄 끌기는 부하 때만(단독 OK 182초)) · regress same 35 · parity 같음

## 0.26.56 - 2026-12-23 · 세 편집기 속성 패널 통일 1단계 - 크기 묶음(가로 🔗 세로) · 그림 배율 · 순서 그림 단추

- 세 편집기: 속성 패널의 크기 칸이 같은 묶음 **가로 🔗 세로** - 🔗 = 비율 고정(그림은 기본 켬 · 도형 · 글 상자 · 차트는 끔 · 바꾼 값은 `nexa-sizelock:<편집기>:<종류>` 에 기억). 그림은 **배율(%)** · **원본 크기** · **[원래 크기]** 도 - 슬라이드 · 페이지에 처음 생김(시트 0.26.41 과 같게) · 원본을 읽기 전엔 "원본 크기 확인 중"(배율 꺼짐).
- **순서 그림 단추**: 겹친 사각형 SVG 단추 4개(맨 앞 · 앞으로 · 뒤로 · 맨 뒤 · 풍선말에 이름 + 실제 단축키 · 못 쓰면 꺼짐) - 패널 + 맥락 메뉴 · 서식 줄 ✥ 의 순서 항목 앞에도 같은 그림. 페이지 패널에 새 순서 줄(`data-po-ord` - 여럿이면 고른 것 모두) · 페이지의 옛 '순서'(글 앞/뒤)는 **글과의 관계**로.
- 슬라이드(4a28230): 그림 자르기 · 투명도 · 대체 텍스트 = 공용 칸(`data-ns` · 저장 값 그대로) · 여럿 고름에 맞춤 단추(위치 조정 메뉴와 같은 함수) · 맥락 메뉴 끝 **속성…**. 페이지(c776c67): 글 상자 **글 세로 정렬** · 선 **기울기 뒤집기**(메뉴와 같은 함수) · 그림 투명도 = 공용 칸 · 문단처럼 놓인 그림에 원본 크기. 시트(5b553cd): 비율 고정 체크 → 🔗(`label.nx-lock` · `input[data-d=lock]` 유지) · 이름표 "크기(px)" · 순서는 크기 바로 아래 · 그림 칸 차례(테두리 → 효과 · 자르기 · 투명도 → 그림자 → 대체 텍스트).
- **공용 모듈**(1465b0e · nexa-shape.js) - `sizeRows` · `bindSize`(치는 동안 따라 보이기) · `lockOn`/`setLock` · `lockedSize` · `orderRow` · `orderCan` · `orderIcon` · 메뉴 orderItems 그림(nexa-shell.js) · 스타일 nexa-shell.css · 영어 사전.
- 문서 JSON · 내보내기 그대로(render.js · common.py · export_pptx.py 안 건드림).
- 알려진 한계(PG-230): 페이지 글자처럼 놓인 그림에는 크기 묶음 없음 · 본문 그림은 원본 크기 글만 · 페이지 · 시트 패널은 영어 화면에서 패널 글이 번역되지 않음(전과 같음).
- 시험: 새 단위 `nexaprops`(nexa_props_check 38 - f116650 · 크기 묶음 마크업 · 비율 고정 계산 · 기억 · bindSize · 순서 단추 title/aria-label/disabled · 세 편집기 배선 · 영어 사전) · 시험 기대 고침(e8a0a7c - ftb · fx · ux2 칸 data-ns · rotwrap2 setNum 은 🔗 끄고 / 3b24d12 floatstack 같은 까닭).
- 검증: 두 판을 한 가지(feat/align-collab)로 - 0.26.56 단독(b2658 · props-collab f116650): regress same 35 · parity 같음 · 단위 24 통과(nexaprops 38/38 포함) · 시나리오 42 단독 중 4 실패 → 모두 시험 선택자(ftb · fx · ux2 data-ns · rotwrap2 그림 🔗 기본 켬) 고쳐 4/4 OK · 제품 결함 0 / 묶음: quick 51/51(20261223-142050) · full 154/155(20261223-142340 · 7477초 - editor 묶음의 floatstack_test 는 시험 setNum 이 그림 🔗 고정에 걸림(3b24d12 고침 · 단독 OK 85초) · common_test 시트 탭 줄 끌기는 부하 때만(단독 OK 182초)) · regress same 35 · parity 같음

## 0.26.55 - 2026-12-23 · 시트 탭 이름 바꾸기가 수식 밖의 참조도 고침 - 조건부 서식 · 유효성 · 이름 정의 · 차트 범위 · 칸 링크

- 시트: 탭 이름을 바꾸면(두 번 누름 · 탭 오른쪽 클릭) 칸 수식뿐 아니라 조건부 서식 수식 · 유효성(목록 원본 · 값 둘) · 이름 정의(문서 · 탭) · 차트 데이터 범위 · 칸 링크(`#탭!A1`)의 옛 탭 이름도 새 이름으로 바뀐다. Ctrl+Z 한 번에 모두 되돌아간다.
- **renameRefs**(6988722 · sheet.js) - 문서 안의 `옛 이름!` 접두만 바꾸는 순수 함수(계산기 토큰과 같은 모양 · 열 전체 `B!A:A` · 넘친 범위 `#` 도) · renameTab 이 mutate 안에서 부름(스냅숏 하나). 새 이름이 글자 · 숫자 · `_` · `.` 만이면 그대로, 아니면 `'…'`(안의 `'` 는 `''`) · 읽지 못하는 수식은 그대로.
- **작은따옴표 탭 이름**(e7fbad3) - `'O''Neil'!B1` 의 `''` 를 풀지 않아 유효성 목록이 비던 것 · 탭 접두 읽기를 공용 `splitTab`(sheet.js) 하나로: 양끝 따옴표를 벗기고 `''` → `'` · 안의 `!` 도(`'A!B'!A1`). 쓰는 곳 = 유효성 목록(sheetx.js dvItems - ▼ 목록 · 입력 때 검사 · 탭 이름 대소문자 무시) · 이름 상자 · 칸 링크 이동(followHref) · renameRefs 의 링크 고쳐 쓰기. 파이썬도 같게 - `sheet_calc.py --cell` 의 `'탭'!A1` · `import_doc._resolve`(가져온 XLSX 범위 값).
- **한계 밖 OFFSET · INDIRECT = #REF!**(2474da1 · 두 엔진) - 결과 참조의 끝이 시트 한계(1,048,576행 · 16,384열)를 넘으면 0 대신 `#REF!`(엑셀과 같다). OFFSET = refnode · INDIRECT = A1 · R1C1 모두 끝점 판정(열 전체 · 행 전체의 없는 쪽은 제외) · 경계 `XFD1048576` · `R1C16384` · `OFFSET(A1,1048575,0)` 은 그대로.
- 렌더 규칙 그대로(시트 문서 · 계산만 · render.js · export_pptx.py 그대로).
- 시험: 새 단위 `sheettabrename`(sheet_tab_rename_check 36 - O'Neil · A!B · 공백 이름 왕복 · 유효성 · 링크 · 이름 · 차트) · sheetcalc 사례 +14(JS · Python 1551/1551) · `import_doc._resolve` 따옴표 탭 범위 직접 호출 6/6 · 새 시나리오 `tabrename_test` 18(9e0125b · ec0f7e3 · a33de86 - 두 번 누름 · 오른쪽 클릭 · 공백 · 작은따옴표 뒤 수식 · 링크 · 조건부 서식 · 유효성 · 이름 정의 · 차트와 화면 · Ctrl+Z/Y · 다시 열기 · XLSX · 한계 밖 #REF! · 칸 링크 Ctrl+누름 · 이름 상자 `'O''Neil'!A1` · 유효성 목록 밖 거절).
- 검증: 세 판을 한 가지(feat/cmd-collab)로 묶어 한 번에 - regress same 35 · parity 같음 · 단위 통과(nexacmd · sheettabrename · sheetcalcinc 포함) · 시나리오 51 단독(tabrename_test 18 · cmdfind_test 70 · prefs_test 111 등) · 0.26.54 회귀 16 단독 · incVerify 91 시나리오 · quick 51/51(20261223-055956) · full 150/153(20261223-061038 · 7551초 - nexashape 는 시험 기대 낡음(4cff532 고침 · 통과) · importpptx3_test ⑩⑪ 은 부하 때 가져온 덱 열기 늦음(단독 OK 11.5초) · pageui 단독 OK 1422초)

## 0.26.54 - 2026-12-23 · 기능 찾기 + 넣기 - 세 편집기 같은 창(Alt+Q · 🔍)과 같은 넣기 패널

- 세 편집기: 기능 이름을 쳐서 찾아 실행하는 **기능 찾기** 창 - 여는 길 넷 = <kbd>Alt</kbd>+<kbd>Q</kbd>(글 입력 중에도 · 한글 자판도) · 머리줄 🔍 · ⋯ 더보기 맨 위 **기능 찾기…** · ☰ 서랍 **기능 찾기**(슬라이드는 전의 Ctrl+K · `/` 도 그대로). 최근 쓴 것 8개가 위 · 지금 못 쓰는 항목도 흐리게 + 까닭.
- **넣기 패널**(검색 칸 + 묶음 타일 · 세 편집기 같은 꼴): 슬라이드 **＋ 넣기 ▾**(전의 ＋ 추가) · 시트 도구줄 **＋ 넣기 ▾**(📊 차트 앞)과 칸 오른쪽 클릭 **넣기 ›** · 페이지 도구줄 **넣기** 메뉴(전의 '삽입') 맨 위 **모두 보기 · 찾기…**.
- **공용 모듈**(84f84b9 · `nexa-cmd.js` NexaCmd) - 등록(add) · 찾기(이름 · 한영 낱말) · 최근 · 창(#cmdpal - 슬라이드 명령 팔레트를 옮김 · 같은 id · class) · 넣기 패널(.inspanel - 슬라이드 ＋ 추가 패널을 옮김) · 접근성(role dialog/combobox/listbox · 메뉴 role menu · aria-activedescendant) · 초점(Esc · 바깥 = 연 단추 · 실행 = 연 때의 편집 자리로 돌려준 뒤) · 단축키 표 첫 줄 공용 `NexaKeys.ROW.cmd` · 영어 사전 `i18n/en.cmd.js` · 서버 `ENGINE_UI`.
- **등록**(938885a · 55c7da8 · e14a87c) - 슬라이드 숨은 기능 47(저장 · 실행 취소 · 모드 · 글꼴 포함 PPTX · 옵션 등 · 부르는 곳 없던 shapeMenu · chartMenu · diagramMenu 삭제) · 페이지 명령 43 · 넣기 26(표 · 그림 · 도형 · 쪽 · 참조 · 글 · 검토) · 시트 명령 67 · 넣기(도형 다섯(화살표 포함) · 글 상자 · 그림 · 차트 종류 · 링크 · 메모 · 댓글). 실행은 도구줄 · 메뉴가 부르던 함수 그대로(새 동작 없음) · 페이지 도구줄에는 단추를 더하지 않음(넓은 창 예산 - toolbar_prio_check).
- **수정**(c875ec8): 페이지 '삽입' 단추 이름표 → '넣기' · 시트 '골라 붙여넣기…' 는 가짜 키 대신 공용 함수(nexa-objects `pasteSpecial()` - Ctrl+Alt+V 와 같은 함수).
- 렌더 규칙 그대로(편집 화면 동작만 · 저장 JSON 그대로 · render.js · export_pptx.py 그대로).
- 시험: 새 단위 `nexacmd`(nexa_cmd_check 76 - 5a90541 · c875ec8 · 등록 · 찾기 · 최근 · 못 쓰는 항목 · 창 키 · 넣기 패널 · 세 편집기 진입점 · 시트/페이지 등록표에 공용 도형 전부 · 영어 사전) · keys_i18n_check 에 en.cmd.js · 새 시나리오 `cmdfind_test` 70(51d10ed · 0f1f2e6 - 여는 길 · 'pdf' 첫 줄 · Esc 초점 · 넣기 묶음 11 · 시트 화살표 두 길 같음 · 차트 범위 · 골라 붙여넣기 · 좁은 창 넘침 · 페이지 커서 자리 · 표 행 · 영어 · 저장 JSON 그대로) · `sheetfzdraw_test` 고침(a33de86 - ＋ 넣기로 ⌫색이 넘침 메뉴로 더 일찍 빠져 자리표를 그 자리로 봄).
- 검증: 세 판을 한 가지(feat/cmd-collab)로 묶어 한 번에 - regress same 35 · parity 같음 · 단위 통과(nexacmd · sheettabrename · sheetcalcinc 포함) · 시나리오 51 단독(tabrename_test 18 · cmdfind_test 70 · prefs_test 111 등) · 0.26.54 회귀 16 단독 · incVerify 91 시나리오 · quick 51/51(20261223-055956) · full 150/153(20261223-061038 · 7551초 - nexashape 는 시험 기대 낡음(4cff532 고침 · 통과) · importpptx3_test ⑩⑪ 은 부하 때 가져온 덱 열기 늦음(단독 OK 11.5초) · pageui 단독 OK 1422초)

## 0.26.52 - 2026-12-23 · 시트 부분 재계산 - 바뀐 칸에 기대는 수식만 다시 계산(칸 고침 약 2배 빠름)

- 시트: 칸을 고치면 그 칸에 기대는 수식만 다시 계산한다 - 큰 문서의 칸 고침 · 실행 취소 · 다시 실행이 빨라짐. 결과는 전체 재계산과 같고, 조금이라도 의심스러우면 전체 재계산으로 떨어진다. 끄개 = 옵션 창 '바뀐 칸만 다시 계산(고급)'(`NexaCalc.incOff`).
- **의존 기록 · 부분 길**(21b481b · sheetcalc.js) - recalc `{retain:true}` 일 때만 수식 칸마다 읽은 것(칸 · 사각형 · 탭 크기 · 넘침 기준 칸 · 늘 다시 계산 = NOW · TODAY · RAND · VBA)을 적고(DepIx - 행 띠 32행 · 열 띠 색인), 다음 recalc 는 구조 · 입력 서명 비교 → 바뀐 칸에서 닿는 수식(추이적 폐포)만 계산. 넘침 · 순환 · 계산 순서 의존 · 고칠 수식이 30% 초과 등은 전체로(까닭 = `NexaCalc.incStat.why`) · 시험용 `incVerify`(전체 계산과 모든 칸 대조) · `incInfo`.
- **보완**(ac1c753) - 스택 넘침을 #NAME?/#REF! 로 삼키던 자리도 순서 의존으로 셈 · 의존 사슬 높이 100 을 넘는 문서는 부분 길을 쓰지 않음 · 서명 비교 · 쓰기 루프를 빠르게.
- **검증기 휘발 칸**(fd49303 · 6b2d30e) - incVerify 가 RAND · NOW 등을 부른 칸(rv)과 거기서 닿는 칸을 값 비교에서 뺌(오탐) · 탭 끝 너머를 읽는 결정적 칸은 그대로 견줌.
- **행 넣기 뒤 inc 복귀**(1d3c281) - 행 넣기 뒤 고침이 늘 전체 계산("앞 계산: 계산 순서")으로 떨어지던 것 - 빈 칸 읽기로 서로 고른 1칸 결과 기준 칸의 순서 의존을 계산이 끝난 뒤 판정.
- 실측(협업 · 실제 문서 두 개 wbs · td · 5회 중앙값): wbs 칸 고침 731.9 → 381.7ms(recalc 391.7 → 39.3ms) · 실행 취소/다시 실행 약 -48% · 첫 recalc +11% · 행 넣기 +13% · 행 넣기 뒤 고침은 1d3c281 뒤 부분 길로 돌아옴(tPaint 1235 → 628ms) · JS 힙 +13 ~ 30%.
- 값 회귀 없음: Excel 캐시 전수 대조 wbs 38,236 · td 336 모두 일치 · 화면 #REF! 0 · incVerify 91 시나리오 OK(휘발 칸 제외 뒤).
- 남은 것: 전체 재계산 비용 +27 ~ 33%(의존 기록) · 깊은 사슬 스택 넘침 근본 해결 · lookup 계열 한계 · 한계 밖 주소 `=A20000000` 받아들임 · 고침 10번 뒤 힙(PG-228).
- 렌더 규칙 그대로(시트 화면 계산 전용 · 계산 결과 sheet_calc.py = sheetcalc.js).
- 시험: 새 단위 `sheetcalcinc`(sheet_calc_inc_check 56 - 33be8d1 · ac1c753 · fd49303 · 6b2d30e · 1d3c281 · 2474da1 · 사례 문서 · 생성 문서에 씨앗 고정 무작위 편집 뒤 부분 길 = 전체 재계산 · 의존 종류별 · 전체로 떨어지는 조건별 · 띠 경계 · 실행 취소 왕복 · 휘발 칸 · 행 넣기 꼴) · sheet_calc_retain_check(forget 뒤 부분 길).
- 검증: 세 판을 한 가지(feat/cmd-collab)로 묶어 한 번에 - regress same 35 · parity 같음 · 단위 통과(nexacmd · sheettabrename · sheetcalcinc 포함) · 시나리오 51 단독(tabrename_test 18 · cmdfind_test 70 · prefs_test 111 등) · 0.26.54 회귀 16 단독 · incVerify 91 시나리오 · quick 51/51(20261223-055956) · full 150/153(20261223-061038 · 7551초 - nexashape 는 시험 기대 낡음(4cff532 고침 · 통과) · importpptx3_test ⑩⑪ 은 부하 때 가져온 덱 열기 늦음(단독 OK 11.5초) · pageui 단독 OK 1422초)

## 0.26.53 - 2026-12-22 · 편집기 옵션 창 - 세 편집기에서 무거운 기능을 켬/끔으로 끄기(성능 16항목)

- 세 편집기: ⋯ 더보기 **옵션…**(화면 배치 초기화 바로 위) · ☰ 서랍 **옵션**으로 옵션 창을 연다. 왼쪽 탭(성능) · 묶음별 체크 줄 · **모두 켜기(기본값)** · 닫기. 체크를 바꾸면 새로 고침 없이 바로 적용되고, 끄면 그 기능을 쓰지 않을 뿐 문서 내용 · 저장 · 내보내기 결과는 같다.
- **항목 16개**(편집기별로 보이는 것만): 공통 3(복사할 때 그림도 함께 담기 · 변경 표시 · 함께 보는 사람 표시) · 슬라이드 4(저장할 때마다 자동 검사 · 편집 중 미리보기 바로 갱신 · 넘침 예상 표시 · 코드 언어 이름표) · 페이지 3(쪽 미리보기 보이기 · 입력 중 쪽 미리보기 바로 갱신 · 글자 수 바로 세기) · 시트 6(선택 범위 합계 · 평균 · 개수 표시 · 함수 자동 완성 · 인수 도움말 · 유효성 검사에 어긋난 칸 표시 · 차트 바로 갱신 · 고급: 바뀐 칸만 다시 계산 · 조건부 서식 빠른 판정).
- **저장**(공용 `nexa-prefs.js` · 182d674) - 브라우저 localStorage 에 **끈 것만** `nexa-perf-<slide|page|sheet>-<항목>` = `"0"`(켜면 키를 지움 - 기본이 켬). 이미 스위치가 있던 항목(그림 함께 담기 · 변경 표시 [표시 끄기] · 코드 언어 이름표 · 쪽 미리보기)은 **기존 키를 그대로** 써서 그 스위치와 같은 값이다(옛 설정 유지) - [configuration.md](docs/configuration.md#편집기-옵션).
- 끄면 달라지는 것(d9e6747 · dc5d6af · 74316cd · 7ce931b): 자동 검사 끔 = 저장 뒤 검사를 건너뛰고 지난 결과를 흐리게 · 미리보기/차트 바로 갱신 끔 = 편집이 멈춘 뒤 한 번에 · 변경 표시 끔 = 끈 동안(변경 탭도 안 볼 때) 판이 바뀌어도 원장을 읽지 않음 · 함께 보는 사람 끔 = 다른 창의 위치를 그리지 않음(내 위치는 계속 보냄 · '함께' 칩은 그대로). 항목별 표는 [editor.md](docs/editor.md#옵션-창) · [pages.md](docs/pages.md#옵션-창) · [sheets.md](docs/sheets.md#옵션-창).
- 다른 창(탭)에서 바꾼 값은 storage 이벤트로 바로 적용되고, 열린 옵션 창의 체크도 맞춘다. 영어 표시 사전 `i18n/en.prefs.js`.
- **수정**(6f288fb): 옵션 창을 닫은 뒤 초점 - 연 요소가 숨었으면(☰ 서랍 안 단추 등) ⋯ 더보기 → ☰ 단추 가운데 보이는 것으로 · 화면 배치 초기화(슬라이드 · 시트)가 빈 값을 써 넣지 않고 키를 지움(코드 언어 이름표가 꺼져 보이던 것 - 이제 옵션 기본값 켬과 같다) · 서버 `ENGINE_UI` 에 `nexa-prefs.js` · `i18n/en.keys.js` · `i18n/en.prefs.js`(엔진 바뀜 알림 대상) · 다른 창에서 기존 키(nexa-clipPng · 변경 표시 끄개 · nexa-langTag · nexaPageRail)를 바꿔도 바로 적용 · 덤: 창 안 탭 선택자의 `CSS.escape` 가 모듈의 CSS(꾸밈 글) 이름에 가려 있던 것.
- 렌더 규칙 그대로(편집 화면 동작만 · render.js · export_pptx.py 그대로).
- 시험: 새 단위 `nexa_prefs_check` 83(587056b · 6f288fb - 저장 규칙 · store 기존 키 · reset · 편집기별 묶음 · 영어 · 진입점 · 끄는 지점 배선) · 새 시나리오 `prefs_test` 111(522bcb2 · cddb840 - ⋯ · ☰ 서랍 · 키보드 · 초점 · 새로 고침 유지 · 기존 스위치와 한 값 · 항목별 효과 · 좁은 창 · 영어 · 두 창 반영 · 화면 배치 초기화 = 키 지움).
- 검증: regress same 35 · parity 같음 · 단위(nexaprefs 포함) 통과 · 시나리오 49 단독(prefs_test 111/111 253초 · engnotice 등) · quick 51/51(20261222-212226) · full 150/150(20261223-013729 · 7353초 - 앞 두 번은 runall 상한 7200초에 걸려 TIMEOUT · 상한 9600초로 올림 6d87b99)

## 0.26.51 - 2026-12-22 · 시트 조건부 서식 판정이 빨라짐 - 수식 규칙을 규칙마다 한 번만 읽음

- 시트: 조건부 서식 판정이 빨라짐 - 수식 규칙을 규칙마다 한 번만 읽고 칸마다는 참조 자리만 옮겨 계산. 값만 보는 규칙은 표시 형식 글을 만들지 않음. 판정 결과는 같음.
- **규칙 틀**(48aee2f · sheetcalc.js cfTemplate · cfBuild · cfNode · condEval) - 옛 길로 떨어지는 경우: 구문 오류 · `A1#` · 참조 앞이 숫자/`.` · 모르는 노드 · 열이 ZZZ 를 넘는 칸. 끄개 `NexaCalc.cfOld`.
- 결과 같음: 판정 3,690규칙(수식 369 × 범위 10 · 칠한 칸 7,166) 새 길 = 옛 길 · 실제 문서 condEval 덤프 전/후 같음(개발 세션) · 화면 새 길 = 옛 길 대조 15단계(큰 탭 1500행 · 값 규칙 · 다른 탭 참조 · `[@열]` · ROW/OFFSET/INDIRECT · 옛 길로 떨어지는 경우 · 혼합 참조 여러 조각 - 다른 칸 0 · 협업).
- 시간(개발 세션 node 실측): 탭 첫 판정 약 0.8s → 0.1s · 고친 뒤 판정 약 0.35s → 0.08s · 힙 약 -80MB. 화면 시나리오의 큰 탭 condMap 새 길 10ms · 옛 길 30ms.
- 렌더 규칙 그대로(시트 화면 판정 전용 · Calc · recalc · sheet_calc.py 그대로).
- 시험: 새 단위 `sheetcfonce`(sheet_cf_once_check 43) · 새 시나리오 `cfonce_test` 15(1a4d6d9).
- 검증(0.26.50 ~ 0.26.51 한 배치 · feat/chart-collab): 아래 0.26.50 에 적음.

## 0.26.50 - 2026-12-22 · 시트 탭 전환 · 자동 저장이 빨라짐 - 한 번 본 탭은 다시 준비하지 않음 · 저장 직렬화 절반

- 시트: 큰 문서에서 한 번 본 탭으로 돌아갈 때 다시 준비하지 않아 탭 전환이 빨라짐 · 조건부 서식 · 유효성 판정이 마지막 계산 결과를 다시 씀 · 자동 저장 한 번의 문서 전체 직렬화가 절반으로 줄어 저장 때 멈춤이 짧아짐(세 편집기 공용).
- **탭별 격자 사전 결과**(5441124 · Q1) - G.preps(최근 8탭) · renderGrid("tab") · 탭 전환에서 버리지 않음 · 문서를 바꾸는 길마다 모두 버림.
- **남긴 계산기**(7363ee2 · Q2) - recalc `{retain:true}` · `forget()` · 조건부 서식 · 유효성 판정이 마지막 recalc 의 계산기를 다시 씀(keep · VBA 대기 · 순환 · 되돌림 · 계산 순서 의존 · 넘침 모양 변화 때는 남기지 않음).
- **자동 저장 직렬화**(b50d848 · Q3 · nexa-doc.js · nexa-merge.js - 세 편집기 공용) - 한 주기 큰 JSON stringify · parse 4·4 → 2·2.
- 실측(실제 일정표 WBS · 헤드리스 Chrome · 3회 중앙값 · 전 0.26.49 → 후 · 협업 세션): 탭 전환 t04 ↔ t05 두 번째부터 830 → 121ms(condMap 0번) · 처음 가는 탭 931 → 842ms · 1MB 넘는 직렬화 207 → 104ms · parse 150 → 84ms · 저장 중 긴 작업 합 -18 ~ -35% · 저장됨까지 ±10%(같은 수준) · 칸 고침(연 직후 C12) 732 → 649ms · 같은 칸 두 번째 766 → 648ms.
- 알려진 것: 다른 탭에 다녀온 뒤 첫 고침은 condMap 이 +200 ~ 280ms(733 → 938ms) - 옮긴 수식 기억(PCF)이 판정한 탭이 바뀌면 비워지는데 탭 전환에서 판정을 건너뛰어 고칠 탭 기준으로 데워져 있지 않음(PG-226 · 0.26.51 판정 바뀜 뒤 다시 잼).
- 저장된 파일 같음: 같은 고침 순서 뒤 서버 덱 JSON 전/후 `/updated` 한 필드만 다름(3회).
- 시험: 새 단위 `nexasavecycle`(11) · `sheetcalcretain`(22) · sheetgridprep 31 · 새 시나리오 `editperf_test` 20(24d08f8 - 다른 탭 고침 뒤 · LRU 8 넘게 오가기 · 탭 이름/추가/삭제/순서 · 수동 계산 · Shift+F9 · F9 · 동적 배열 크기 · 수식 규칙 · F9 미리 보기 = 새로 그린 화면).
- 검증(0.26.50 ~ 0.26.51 한 배치 · feat/chart-collab): engine_regress same 35 · check_parity 같음 · 단위 44(새 nexasavecycle · sheetcalcretain · sheetcfonce + 저장 · 병합 nexadoc · nexafollow · nexahistory · merge · ops · sim · pagemerge) · 시나리오 44(저장 경로 opsave · reloadrace · live · merge_edit · switch_save · slowapi 3 · guard 2 등 더함) · quick 51/51 · full `20261222-165452 147/149(reqcli = 시험 포트 5691 을 같은 때 협업 실측이 씀 · editor = common_test 시트 덱 탭 줄 끌기 부하 · 둘 다 단독 OK) · 시나리오 단계 sheetx_test 선 끝점 7단계는 부하 때 실패 · 단독 OK`.

## 0.26.49 - 2026-12-22 · 시트 큰 문서가 빨라짐 - 세로 스크롤 약 6배(실제 일정표 화면당 1.85s → 0.29s)

- 시트 큰 문서가 빨라짐 - 세로 스크롤 때 탭 전체 사전 작업을 다시 하지 않음 · 수식 구문 트리를 계산 사이에 기억 · 유효성 표지는 보이는 칸만 · 탭 전환은 한 번만 그림 · 고정 행 탭의 맨 위 스크롤 재그리기 없앰.
- **스크롤 재그리기**(2d4196a · P1) - 스크롤로 다시 그릴 때 탭 전체 사전 결과(G.prep - 병합 · 조건부 서식 · 표 색 · 넘침)를 다시 쓰고, 판(G.gen)이 바뀔 때만 새로 만듦.
- **유효성 표지**(d67a05e · P2) - 목록 밖 값 표지(dvMarks)를 그린 칸만 · 그리기 한 번에 한 번 · 칸 고르기(onSel)에서 뺌.
- **구문 트리 기억**(75c2e4b · c6764d0 · P3) - sheetcalc.js 모듈 수준 기억(상한 20만 · 조건부 서식의 옮긴 수식은 따로 15만 · 지금 탭 것만) · 다시 계산마다 수식을 다시 나누지 않음(DP-P193).
- **탭 전환 · 고정 행**(cad0618 · P4) - 탭 전환은 한 번만 그림 · 고정 행 탭의 맨 위 스크롤 재그리기 없앰 · 수식 거울 크기 읽기 · 병합/숨긴 열 기억.
- 실측(실제 일정표 WBS · 수식 3.8만 · 헤드리스 Chrome · 5회 중앙값 · 전 0.26.47 → 후): 세로 스크롤 화면당 1,852 → 290ms(최대 2,308 → 384) · 맨 위로 1,533 → 149ms · 칸 고침 다시 계산 2,283 → 1,585ms · 실행 취소 1,940 → 1,479ms · 큰 탭 전환 1,698 → 1,430ms · 가로 스크롤 그대로 · 2초 넘는 긴 작업 16 → 3건.
- 비용: JS 힙(GC 뒤) 약 +82MB(69.7 → 151.5MB · 예상 60 ~ 150MB 안) · 첫 열기 1,853 → 2,205ms(약 +350ms - 구문 트리 기억을 채우는 몫으로 보임 · PG-223).
- 값 · 화면 회귀 없음: Excel 캐시 전수 대조 WBS 38,236 · 정의서 336(VBA 5칸) 일치 · 칸 고침 · 테두리/채우기 · 조건부 서식 추가/삭제 · 표 만들기 · 행/열 삽입·삭제·숨김 · 필터 · 병합/해제 · 실행 취소/다시 실행 · 바깥 변경 합치기 · 유효성 표지 · 틀 고정+150% 직후 "스크롤만" 한 화면 = 새로 연 화면(합성 시험 문서 26단계 · 협업 세션 · 파일 내용은 저장소에 넣지 않음).
- 남은 것: 의존 그래프 부분 재계산 · 실행 취소 스냅숏 차분 · 행 DOM 재사용 · 조건부 서식 수식 상대 참조를 계산 때 옮기기 · INDIRECT 넓은 범위 다시 읽기 · 첫 열기 +350ms · 큰 탭 전환 1.4s(PG-223).
- 렌더 규칙 그대로(시트 화면 전용 · 계산 결과 sheet_calc.py = sheetcalc.js).
- 시험: 단위 sheetgridprep 23(새 · sheet_grid_prep_check) · sheetcalc 1537 · 시트 check 29 · 배선 정규식 3곳(sheet_pane_layers · sheet_pic_ux · sheet_tab_zoom)은 새 꼴 `renderGrid(true)` · `P0 || viewDims(sh)` 를 그대로 짚음(기준 그대로 · 협업 확인).
- 검증(0.26.48 ~ 0.26.49 시트 한 배치 · feat/chart-collab): 아래 0.26.48 에 적음.

## 0.26.48 - 2026-12-22 · 시트 XLSX 내보내기가 빨라짐 - 수식 많은 문서(수식 3.8만 칸) 36s → 9s

- 시트 XLSX 내보내기가 빨라짐 - 수식 많은 문서(수식 3.8만 칸) 36s → 9s · 내보낸 파일 내용은 그대로.
- **XlsxWriter 수식 준비**(9ef6eb3) - `_prepare_formula`(새 함수 `_xlfn.` 붙이기 - 수식마다 re.sub 160번 남짓)를 같은 결과로 빨리: 원래 함수 소스에서 패턴을 읽어 `(` 앞 낱말 꼬리가 맞는 것만 search · 하나라도 맞으면 원래 함수 · 시트 인스턴스에서만 바꿔 끼움(`if _PREP:`) · 판이 바뀌어 소스 꼴이 다르거나 못 읽으면 원래 함수 그대로.
- **거부 함수 · 넘침 판정 건너뛰기**(1a69527 · be19ae8) - 거부 대상 함수(RANK 류) 이름이 수식 글에 없으면 parse 안 함 · 넘침 참조(#)도 동적 배열 함수 이름도 없으면 tokenize 안 함.
- **표시 형식 변환 기억**(2b2e0a3) - numfmt.to_excel 을 코드별로 한 번.
- 결과 같음: 내보낸 XML 파트 바이트 전/후 같음(시험 문서 73 + 실제 6 = 79개 · 개발 세션) · 실제 일정표 내보내기 36개 파트 같은 바이트(core.xml 제외 · 협업 실측 36.2s → 10.9s).
- 남은 것: 내보내기의 recalc 판정 재사용(PG-223).
- 렌더 규칙 그대로(내보내기 전용).
- 시험: 새 단위 `xlsxprep`(xlsx_prep_test.py · eb619a8 - 수식 27꼴 × expand 결과 = 원래 함수 · use_future_functions 켬/끔 · 원래 함수 꼴이 다르거나 소스를 못 읽으면 None · 바꿔 끼우기는 `if _PREP:` 안에서만) · export 시험 6.
- 검증(0.26.48 ~ 0.26.49 시트 한 배치 · feat/chart-collab): engine_regress same 34 · check_parity 같음 · 단위 33 · 시나리오 26 · quick 51/51 · full `20261222-120407 145/146(editor rangefind [6] K24 가운데가 가로 스크롤 막대 위 → 5874c88 시험 갱신 · 단독 OK)`.

## 0.26.47 - 2026-12-22 · 시트 계산 빨라짐 - 실제 일정표 수식 3.8만 개: 서버 약 23s → 5.3s · 화면 약 2.3s → 1.0s(결과 같음)

- 시트 계산 빨라짐 - 같은 휴일 범위를 쓰는 WORKDAY·NETWORKDAYS(.INTL)가 범위를 한 번만 읽고, 넘침이 없는 탭의 빈 칸 읽기와 수식 토큰 나누기 중복을 줄였다(실제 일정표 수식 3.8만 개: 서버 약 23s → 5.3s · 화면 약 2.3s → 1.0s, 결과 같음)
- **넘침 빈 칸 경로**(781bb00) - 넘침 기준 칸이 남지 않은 탭(todo 가 비면)은 빈 칸 읽기에서 sorted · bisect 를 건너뜀.
- **휴일 집합 기억**(d909f5b) - WORKDAY · NETWORKDAYS · .INTL 이 같은 휴일 범위를 계산기 하나에서 한 번만 읽음 · 넘칠 수식이 없고 순환 · probe 되돌림 · VBA 대기(pend)가 없을 때만 기억(DP-P192) · 사례 4 더함.
- **수식 글 나누기 한 번**(458997e) - 동적 배열 · 넘침 후보 판정(is_dyn)과 구문 트리가 토큰을 같이 씀(세 번 나누던 것) · 파이썬 값싼 것(12aede5 - 연산자 고리가 토큰을 한 번만 보기 · 정규식 미리 컴파일 · 열 이름 기억).
- 결과 같음: 실제 일정표 3.8만 수식 전 칸 덤프 전/후 차이 0(py · js) · Excel 캐시값 대조 일치 · 파일 내용은 저장소에 넣지 않음.
- 남은 것: 상대 참조만 다른 수식의 구문 트리 공유(R1C1 정규화) · 계산기 밖 구문 트리 기억(PG-222).
- 렌더 규칙 그대로(시트 계산 sheet_calc.py = sheetcalc.js).
- 시험: 단위 sheetcalc 사례 py/js 1537(휴일 기억 사례 4 더함 · d909f5b) · 조건부 서식 21 · 넘침 · INDEX/XLOOKUP 넘침 · 순환 · VBA 대기 회귀는 full.
- 검증(0.26.44 ~ 0.26.47 시트 한 배치 · feat/chart-collab): 아래 0.26.44 에 적음.

## 0.26.46 - 2026-12-22 · 시트 계산 수정 - VALUE(빈 칸) = 0 · SUBTOTAL(OFFSET(…, 배열)) 원소마다(실제 Excel 파일 대조)

- **실제 파일 대조** - 사용자 Excel 파일(개발일정 WBS · 수식 38,236)을 Excel 캐시값과 전수 대조해 찾은 결함 2개 · 파일 내용은 저장소에 넣지 않음 · 고친 뒤 재대조 38,236 일치(py = js).
- **VALUE(빈 칸 참조) = 0**(699f18b · sheet_calc.py _value = sheetcalc.js VALUE) - 빈 글 `""`(상수 · 수식이 낸 "")만 그대로 `#VALUE!` · 그 파일에서 26,212칸이 `#VALUE!` 로 나오던 것.
- **SUBTOTAL(OFFSET(…, 배열, …))**(d709546) - `SUBTOTAL(103, OFFSET(범위, ROW(범위)-MIN(ROW(범위)), 0, 1))` 처럼 OFFSET 인수가 배열이면 원소마다 한 칸 참조를 따로 만든 참조 배열로 계산(_subtotal_each = subtotalEach - SUMPRODUCT 로 보이는 행만 세는 꼴) · SUBTOTAL 인수가 OFFSET 일 때만(DP-P191).
- 기존 값 변화(의도 - Excel 과 같아짐): VALUE(빈 칸) `#VALUE!` → 0 · 위 꼴 SUBTOTAL 이 오류 대신 배열.
- 계산 시간: 그 파일에서 오류로 일찍 끝나던 계산이 끝까지 가 py 11.3s → 25s · JS 1.5s → 2.7s 로 늘었고 0.26.47 에서 줄임.
- 남은 것: DATEVALUE · TIMEVALUE(빈 칸 참조) Excel 실측(PG-221) · AGGREGATE(PG-201).
- 렌더 규칙 그대로(시트 계산 sheet_calc.py = sheetcalc.js).
- 시험: 새 시나리오 `subtotal_test`(7단계 · 6687723 - SUBTOTAL 3 · 103 · 9 · 109 · 손으로 숨긴 행 · 필터로 가린 행 · OFFSET 배열 103 · 3 · VALUE 빈 칸 0 · VALUE("") #VALUE!) · 단위 sheetcalc 사례 py/js 1533 · 조건부 서식 21.
- 검증(0.26.44 ~ 0.26.47 시트 한 배치 · feat/chart-collab): 아래 0.26.44 에 적음.

## 0.26.45 - 2026-12-22 · 시트 수식 편집 F4 보완 - 고른 글에 걸친 참조 모두 · 바뀐 구간 다시 고름 · 단축키 창 '수식 편집' 줄

- **F4 보완**(26949b7) - 글을 골라 둔 채 F4 = 고른 글에 걸친 참조 모두를 첫 참조의 다음 단계로(`=A1+B2` 전체 → `=$A$1+$B$2` · 4번이면 처음으로) · F4 뒤 바뀐 구간을 다시 고름 · 캐럿이 참조 앞 · 안 · 뒤에 닿으면 그 참조 · 범위는 두 끝 함께(`A1:B2` → `$A$1:$B$2`).
- **단축키 창(F1) '수식 편집' 줄** - 수식 입력줄 다음 · 계산 앞 · F4 키와 순환 글(en.keys.js 키 2개).
- 렌더 규칙 그대로(시트 전용).
- 시험: `rangefind_test` ⑧(F4 - 전체 고름 4번 · 캐럿 끝 4번 · 캐럿 A1 뒤 1번 · 범위 두 끝 · 단축키 창 줄) · calcnow ⑥ 기대 갱신(6687723 - 도움말 '계산' 앞 줄 = '수식 편집') · 단위 sheet_point 140.
- 검증(0.26.44 ~ 0.26.47 시트 한 배치 · feat/chart-collab): 아래 0.26.44 에 적음.

## 0.26.44 - 2026-12-22 · 시트 범위 찾기(Excel Range Finder) - 수식 편집 중 참조 색 상자의 변을 끌어 옮기기 · 모서리로 크기 바꾸기

- **범위 찾기**(698b6e8) - 수식 편집 중 참조 색 상자의 변 띠(data-rfe)를 끌면 같은 크기로 옮기고(`J6:J19` → `K6:K19`) 모서리 손잡이(data-rfc)를 끌면 크기를 바꿈(`K6:K24`) · 이동량 = 누른 점 아래 칸에서 지금 칸까지 · 수식 글의 그 참조를 바로 바꾸고 놓으면 편집 계속 · 초점 그대로 · 끄는 중 Esc = 끌기만 취소(원래 글 · 캐럿 · 편집 유지 - 한 번 더 Esc 면 편집 취소) · 칸 안 편집기와 수식 입력줄 둘 다 · 틀 고정 · 배율에서도 · 상자 안쪽은 지나가 point · 참조 바꾸기(0.26.43) 그대로(sheetpoint.js rfParse · rfFormat · rfMove · rfSize · rfApply · sheet.js startRangeFinder · renderRefBoxes 변 띠 · 모서리).
- 알려진 한계(결함 아님): 끄는 중 머리글 위는 무시 · 화면 끝 자동 스크롤 없음(추천안 DP-P190) · 틀 고정 경계에서 손잡이가 잘려 보일 수 있음 · 다른 탭 참조 · 이름 · 구조적 참조는 상자 없음(PG-220).
- 렌더 규칙 그대로(시트 전용).
- 시험: 새 시나리오 `rangefind_test`(57단계 · 6687723 - 변 끌기 · 모서리 크기 · 끄는 중 Esc · 입력줄 · 틀 고정 + 150% 탭 · 상자 안쪽은 point 바꾸기 · F4) · 새 단위 sheet_range_finder_check 33(run_all 등록) · sheet_point 140.
- 검증(0.26.44 ~ 0.26.47 시트 한 배치 · feat/chart-collab): engine_regress 34덱 same 34(슬라이드 XML 차이 없음) · check_parity 같음 · 단위 37 · 시나리오 24 · quick 51/51 · full `20261222-032955 143/144(editor = common_test 시트 덱 탭 줄 끌기 · 부하 때 · 같은 배치 시나리오 단계 · 단독 OK)`.

## 0.26.43 - 2026-12-21 · 시트 수식 편집 중 참조 바꾸기 - 캐럿이 참조 뒤 · 안이거나 참조를 골라 둔 채 칸을 누르면 그 참조를 바꿈(Excel)

- **사용자 요청** - `=E4+E5` 에서 E5 뒤에 캐럿을 두고 E6 을 눌러 바꾸고 싶다(Excel 과 같게).
- **참조 바꾸기**(ecfdca6) - 캐럿이 참조 바로 뒤나 안(`=E4+E5|` · `=E4+E|5`)이거나 참조 글을 골라 둔 채 다른 칸을 누르면 그 참조(범위 · `$` · 탭 앞머리 포함 토큰 전체)를 누른 칸 주소로(`=E4+E6` · 끌면 `E6:E8`) · 그 뒤는 기존 point 규칙 · 참조가 아닌 낱말 하나(숫자 · 이름)를 골라 두면 그 부분을 주소로 · 연산자에 걸친 선택 · 숫자/`)`/함수 이름/이름 정의 뒤 · 글 상수 안 · 참조 바로 앞은 전처럼 확정 · 화살표는 바꾸지 않음 · 칸 안 편집기와 수식 입력줄 둘 다(sheetpoint.js refAt · sheet.js refHit · canPointClick = canPoint() || refHit() · sheetx.js capture 안전망도 refAt).
- 기존 동작 변화: 참조로 끝난 수식을 친 뒤 다른 칸을 눌러 확정하던 것이 이제 마지막 참조를 바꿈(Excel 과 같게 한 의도된 변경).
- **Excel 실측 안 됨**(편집 상태의 마우스 동작은 COM 으로 잴 수 없음) - 사용자 직접 확인 대기 · 캐럿이 참조 가운데일 때 바꾸는 것은 추천안(DP-P188).
- 남은 것: Excel 실측(사용자 확인) 결과 반영(PG-217).
- 렌더 규칙 그대로(시트 전용).
- 시험: 새 시나리오 `pointrep_test`(25단계 · 736192d - 캐럿이 참조 뒤 · 안 · 참조를 고른 채 다른 칸 누르기 = 바꿈 · 숫자 · `)` 뒤 · ↓ 는 확정(대조)) · 단위 sheet_point 100(refAt 35사례).
- 검증(0.26.33 ~ 0.26.34 슬라이드 · 0.26.40 ~ 0.26.43 시트 한 배치 · feat/pi4-collab): 아래 0.26.33 에 적음.

## 0.26.42 - 2026-12-21 · 시트 확대/축소 배율을 탭마다 - Excel sheetView zoomScale 과 같은 규칙

- **사용자 요청** - "우리 시트도 탭 별로 배율을 설정할 수 있도록".
- **탭별 배율**(bb3fb48) - 배율을 바꾸면 지금 탭 `zoom`(% 정수 · 100 은 필드를 지움)에 저장 → 자동 저장 · 탭을 그릴 때 그 탭 배율(없으면 100) · 탭 복제는 배율도 복사 · 새 탭 100 · XLSX 탭마다 zoomScale 왕복(10 · 400 · 없음 · 100 → 없음 · 75).
- **보기 설정** - 실행 취소 · 변경 원장 밖(snapshot/mutate 없음 · 되돌리기 때 배율 유지 keepZoom · 변경 비교 TAB_EXTRA 에 zoom 없음) · 틀 고정 · 눈금선은 지금처럼 기록에 들어감(DP-P187).
- 메뉴: 400~25% · '선택 영역에 맞춤' · '사용자 지정…'(10~400% 밖이면 알림) · 범위 25~400 → 10~400 · Ctrl+휠 · −/+ 그대로 · 미리 보기(`?preview=`)는 탭 값을 처음 값으로만 쓰고 바꿔도 문서 · dirty 없음.
- 기존 동작 변화: 문서마다 기억하던 localStorage `sheetZoom-<id>` 와 '첫 탭 zoom 으로 열기'(0.26.27)를 없앰 · 그림 속성 '배율(%)' → '크기 배율(%)'(화면 배율과 구별).
- 렌더 규칙 그대로(시트 전용).
- 시험: 새 시나리오 `tabzoom_test`(32단계 · eed9189) · shapeed 기대 갱신(eed9189 - 확대 100% 뒤 dirty 대신 실행 취소 · 글 · 탭 zoom 확인) · 단위 sheet_tab_zoom_check 21 · 충실도 sheet_xlsx_fidelity_test 갱신(탭마다 zoomScale).
- 검증(0.26.33 ~ 0.26.34 슬라이드 · 0.26.40 ~ 0.26.43 시트 한 배치 · feat/pi4-collab): 아래 0.26.33 에 적음.

## 0.26.41 - 2026-12-21 · 시트 그림과 격자 - 격자 밖으로 나가면 행 · 열을 늘림 · 그림 원본 크기 · 크기 배율

- **사용자 요청** - ① 행이 모자란 곳에 그림을 붙이면 행이 늘어나 그 위에 ② 그림 속성에 원본 크기와 배율(비율 고정 옵션).
- **격자 늘리기**(9ad3683) - 개체 끝이 격자 밖으로 나가면 끝 칸 + 여유(아래 2행 · 오른쪽 1열)까지 행 · 열을 늘림(drawNeed → growDraws → growSize) · 붙여넣기 · 넣기 · 옮기기 · 크기 · 복제 · 속성값 모두 · 개체와 같은 기록(Ctrl+Z 한 번) · 이미 밖에 있는 개체(옛 문서 · 가져온 XLSX)는 문서를 고치지 않고 화면만(viewDims) · '+ 행 20개 더' · '끝에 열 5개 더' 는 보이는 끝에서 · 시트 한도를 넘으면 알림 · XLSX 영향 없음.
- **원본 크기 · 크기 배율**(e7c1580) - 모형 `nw` · `nh`(넣을 때 저장 · 옛 그림은 패널이 파일을 읽어 표시만) · 패널 '원본 크기 W × H px'(자르기가 있으면 '· 자른 뒤 W × H px') · '크기 배율(%)' 가로 · 세로(10~300) · 비율 고정 켬 = 두 칸 같은 값 / 끔 = 바꾼 쪽만 · '원래 크기' = 100% · 공용 NexaObjects.scaleOf · sizeAtScale · NexaFormat.scaleHtml(슬라이드 · 페이지 연결은 보류 - PG-214).
- **패널 다시 그리기 결함 수정**(24f4301) - 단추를 누른 뒤 바로 다시 그림('원래 크기' 뒤 크기 배율 칸이 옛 값으로 남던 것 - 패널 안에 초점이 있으면 무엇이든 다시 그리기를 미뤘음) · 미루는 것은 글 넣는 칸(글 · 숫자 · 색 입력 · textarea · select · contenteditable)에 초점이 있을 때만 · 단추 · 체크는 바로 다시 그리고 같은 단추로 초점 복귀 · 그림 · 차트 · 셀 단추에 같은 규칙.
- 남은 것: 회전한 도형의 바깥 상자 · 행 삽입으로 밀린 개체는 그리기만(PG-216) · 슬라이드 · 페이지 그림 속성의 원본 크기 · 크기 배율(PG-214).
- 렌더 규칙 그대로(시트 · 공용 개체 모듈 nexa-objects.js · nexa-format.js 에 함수 추가).
- 시험: 새 시나리오 `sheetpic_test`(33단계 · eed9189) · 단위 sheet_pic_ux_check(37 → 42 · 24f4301).
- 검증(0.26.33 ~ 0.26.34 슬라이드 · 0.26.40 ~ 0.26.43 시트 한 배치 · feat/pi4-collab): 아래 0.26.33 에 적음.

## 0.26.40 - 2026-12-21 · 시트 행 · 열 삽입/삭제 메뉴를 Excel 과 같게 - 머리 메뉴 한 단계 · 칸 메뉴 삽입…/삭제… 창 · Ctrl++/Ctrl+-

- **사용자 요청** - 엑셀처럼 행 삽입 · 삭제는 머리에서 · 하위 메뉴가 불편.
- **머리 메뉴**(95168a1) - 행 머리 11개(하위 메뉴 없음): 잘라내기 · 복사 · 붙여넣기 │ 삽입(고른 행 수만큼 위) · 삭제 · 내용 지우기 │ 셀 서식… · 행 높이…(px) · 숨기기 · 숨기기 취소(옆에 숨긴 행이 있을 때) │ AI 요청 · 열도 같음(열 너비… · 왼쪽에 삽입) · 고른 범위 밖 머리를 오른쪽 클릭하면 그 행/열을 먼저 고름.
- **칸 메뉴 · 셀 삽입/삭제 창** - 칸 메뉴 14개('행·열 삽입·삭제…' → '삽입…' · '삭제…' · 행/열 전체가 골라져 있으면 창 없이 · 메모 칸은 '메모 ›' 묶음) · 창 = 오른쪽(I) · ●아래(D) · 행 전체(R) · 열 전체(C) / 왼쪽(L) · ●위(U) · 행 · 열 · ↑↓←→ · 글자 · Enter · Esc · 두 번 누르기.
- **도구줄 '행·열 ▾'** 14개 - 위/아래 행 N 삽입 · 왼/오른쪽 열 N 삽입 · 행 삭제 · 열 삭제 · 셀 삽입… · 셀 삭제… │ 행 높이… · 자동 맞춤 · 열 너비… · 자동 맞춤 │ 숨기기 및 숨기기 취소 › · 끝에 더 ›.
- **단축키** - Ctrl++ · Ctrl+Shift+= · 숫자패드 + 삽입 / Ctrl+- · 숫자패드 − 삭제(행/열 전체면 바로 · 아니면 창) · 격자에 초점이 있을 때만 · 편집 중에는 가로채지 않음.
- 기존 동작 변화: 보호된 시트에서 허용(insertRows · deleteRows · insertColumns · deleteColumns · formatRows · formatColumns)이 없으면 행 · 열 삽입/삭제 · 크기 바꾸기를 막고 알림 · 셀 밀기는 늘 막음 · 칸 메뉴 · 도구줄 경로가 바뀜(DP-P186).
- 남은 것: 표 안 '표 행/열 삽입'(PG-213) · 자동 맞춤이 고른 칸만 보는 Excel 방식 · 데이터 ▾ '숨기기 ›' 정리(PG-215).
- 렌더 규칙 그대로(시트 전용).
- 시험: 새 시나리오 `rowcolmenu_test`(38단계 · eed9189) · 기대 갱신(eed9189 - sheetx 행 삽입 경로 = 머리 메뉴 '삽입' · 열 머리 오른쪽 클릭 = 열 고름(↓ C2) · sheetchart ⑥ '셀 삽입…' 창 경로) · 단위 sheet_rowcol_menu_check 30 · ctx_menu14_check · sheet_cells_check 갱신.
- 검증(0.26.33 ~ 0.26.34 슬라이드 · 0.26.40 ~ 0.26.43 시트 한 배치 · feat/pi4-collab): 아래 0.26.33 에 적음.

## 0.26.39 - 2026-12-21 · 시트 칸 편집기를 다시 누르면 편집이 닫히던 것 - Excel 처럼 캐럿 이동 · 글 고르기

- **사용자 보고**(운영 0.26.32) - 칸을 두 번 눌러 편집을 연 뒤 편집기를 다시 누르면 캐럿이 옮겨지거나 글이 골라지는 대신 편집이 닫혔다.
- 원인: onGridDown 에 편집기 대상 분기가 없어 endEdit(true) 까지 내려갔다 → 주 수정은 0.26.37(a6ae9db - 편집기를 누르면 확정하지 않고 '편집' 상태로 둠).
- **빈 곳 보완**(89fd44e) - 편집을 열면 바로 `#fillHandle` 을 감추고 편집 중에는 핸들의 mousedown · dblclick 을 무시(편집기 모서리 옆 1~2px 에서 누르면 채우기가 확정하던 것) · 편집기 글을 누르면 참조(point) 넣기를 끝냄(그 뒤 화살표 = 캐럿 이동) · 편집기 안에서 끌다가 다른 칸 위에서 놓아도 인수 도움말을 초점 기준으로 다시 맞춤.
- **영어 사전**(f7885b4) - en.js 에서 main 페이지 묶음과 겹치는 키 3개("스타일" · "기울임" · "글자 수")를 시트 쪽에서 뺌(시트에서는 번역 범위 밖이라 쓰이지 않던 키 · 화면 문구 그대로).
- Excel 실물 대조 없음(시나리오로 확인).
- 남은 것: 두 번 눌러 열 때 캐럿이 글 끝에 놓임(Excel 은 누른 자리) · 연 직후 더블클릭 간격 안에 한 번 더 누르면 세 번 누름이 되어 줄 전체가 골라짐(PG-209).
- 렌더 규칙 그대로(시트 전용).
- 시험: 새 시나리오 `editclick_test`(39단계 · CDP 실제 마우스 · 74f3148 - 열고 다시 누름 · 끌어 고르기 · 두세 번 누름 · 넘친 편집기 · 모서리 · 수식 point 정리 · 오른쪽 클릭 · 입력줄 ↔ 편집기) · 단위 sheet_point_check 59 · sheet_fill_opts 71 · 기대식 갱신(6db65b1 - sheetchart 배선이 render.js · sheetchart.js 와 sheet.js 사이의 sheetfill.js 를 허용 · sheetfltbtn 이 onGrid 의 gsMarks(6259ffb) 를 허용) · 650e831(clipface ④c · clipx ⑩i 붙여넣기 창에 더하기 · 빼기 · 곱하기 · 나누기 단추).
- 검증(0.26.26 ~ 0.26.28 · 0.26.35 ~ 0.26.39 시트 한 배치 · feat/chart-collab): 아래 0.26.26 에 적음.

## 0.26.38 - 2026-12-21 · 시트 수식 인수 도움말 · 값 제안 · SUBTOTAL 을 Excel 과 같게 + 화면 실측 결함 수정

- **인수 도움말**(3503a21 · 새 sheetfnargs.js) - 함수 괄호 안이면 `#acBox` 위에 서명(지금 인수만 굵게 · 아랫줄 인수 설명 · 중첩이면 가장 안쪽 · 반복 인수 · 인수가 너무 많으면 흐리게) · 함수 237개 인수 자료(= FUNCS 1:1) · 칸 안 편집기와 수식 입력줄 둘 다 · 한글 조합 중에는 갱신 안 함.
- **값 제안 · 자동 완성** - 정해진 값을 받는 인수 61개(VLOOKUP 일치 방식 · MATCH · XLOOKUP · SUBTOTAL · WEEKDAY · DATEDIF · TEXT 형식 · CELL 등) 값 목록(↑↓ · Enter/Tab · 마우스 · Esc 는 목록만 닫고 도움말은 남김) · 함수 자동 완성 뒤에 정의된 이름 · 표 · 탭 이름 · `표1[` 안 열 이름 · 수식 입력줄 자동 완성(새).
- **세 브랜치 맞물림**(2003fbe) - point 로 참조를 넣은 뒤(칸 · 화살표 · F4 - input 이벤트가 없는 길)에도 인수 도움말 갱신(acSync) · ENGINE_UI 에 sheetpoint.js · sheetfill.js.
- **SUBTOTAL 을 Excel 과 같게**(fbaba71 · sheetcalc.js = sheet_calc.py) - 7 · 8 · 10 · 11(STDEV.S · STDEV.P · VAR.S · VAR.P) · 필터로 가린 행은 늘 빼고 101~111 은 손으로 숨긴 행(그룹 접기 포함)도 뺌(전에는 번호를 %100 으로 같게 셈) · 숨긴 열은 빼지 않음 · 범위 안 SUBTOTAL/AGGREGATE 수식 칸은 건너뜀(표 구조적 참조도) · 그 밖 번호 · 참조 없음 #VALUE! · 값 제안 함수 번호 22개.
- 기존 값 변화(의도 - Excel 과 같아짐): 숨긴 행 · 필터 행이 낀 범위의 SUBTOTAL(표 요약 행 109 · XLSX 캐시 값도).
- **검증에서 찾은 결함 수정**(573c480 · 625aac9 · 767efa1) - 이미 다 친 값은 제안에서 빼고(남는 것 없으면 목록 없음 → Enter = 칸 확정 · SUBTOTAL 10 을 치면 10 은 빠지고 101~109 남음) 값 · 이름을 골라 넣은 자리에서는 목록을 다시 열지 않음(함수는 전과 같음) · 값 목록이 열린 채 칸 · 머리를 누르면 목록만 닫고 참조 자리로(capture 에서 초점 이동 → blur → 확정을 먼저 막는 안전망) · 서명만 있으면 `#acBox` 가 마우스를 통과(sigOnly · 끄는 동안도 - 입력줄 편집에서 열 머리 · 첫 행을 누르거나 끌 수 없던 것) · 편집 중 탭을 누르면 한 번에 전환(blur → endEdit → renderTabs 가 누른 단추를 새로 만들어 click 이 사라지던 것 - main 에도 있던 결함) · 유효성 '중지' 뒤 다시 고치기가 늘 건너뛰던 것(undo 가 S.deck 을 새 객체로 바꿔 - 305329a 부터 · 판정을 S.id 로) · 입력줄 Enter/Tab 확정에도 유효성 · 도구줄 쌍 단추 묶음(data-tie - 시트 ↶ ↷ · 자릿수 .0+ .0− · 들여쓰기 ⇤ ⇥(prio 3 → 7) / 페이지 ↶ ↷ - 1100px 에서 넓은 표시 형식이 빠진 자리에 ↶ 만 되넣어 갈라지던 것 · DP-P184).
- Excel 실물 대조 없음(Excel 과 같게 만든 화면 동작 - 시나리오로 확인).
- 남은 것: 함수 이름을 눌러 자세한 도움말 · AGGREGATE · 페이지 도구줄 내어쓰기 · 들여쓰기 짝도 data-tie 로.
- 렌더 규칙 그대로(시트 · 도구줄 전용).
- 시험: 새 시나리오 `arghelp_test`(37단계 - 서명 · 지금 인수 굵게 · 인수 설명 · 값 제안 · 이름/표/열/탭 · 입력줄 · SUBTOTAL · ⑦ 칸 누르기 전 격자 스크롤을 처음으로(b3a6bbe - 앞 K열 편집으로 B2 가 화면 밖)) · fnp1 ⓓ · fnp2 ⓑⓒ 새 꼴(949897a - `.sig` 서명 · `.ad` 인수 설명 · Esc 뒤 같은 글은 닫힌 채) · tbprio 시트 폭 판정(d0d6715 - 넘침 규칙을 planOverflow 설계에 맞춤 · 2600 에서 잰 폭 · 실패 덤프에 상세 · DP-P184) · 단위 sheetarghelp(sheet_arg_help_check 110 + 625aac9 4건) · sheetcalc JS = Python 1528 · toolbar_prio_check(쌍 단추 · 300~2400px 에서 안 갈라짐).
- 검증(0.26.26 ~ 0.26.28 · 0.26.35 ~ 0.26.39 시트 한 배치 · feat/chart-collab): 아래 0.26.26 에 적음.

## 0.26.37 - 2026-12-21 · 시트 수식 편집 중 칸 · 범위 고르기(Excel point 모드)

- **point 모드**(a6ae9db · 새 sheetpoint.js) - 수식(`=` · `+` · `-` 로 시작)을 고치다 커서가 연산자 · `(` · `,` · `:` 뒤면 칸을 눌러 `A5` · 끌어 `A5:B7`(끄는 중에도) · 이어 누르면 방금 넣은 참조를 바꿈 · Shift 넓히기 · Ctrl = `,` + 새 참조(인수 자리) · 열 머리 `A:A`/`A:C` · 행 머리 `5:5` · 화살표/Shift+화살표(칸 안 '입력' 상태 · 숨긴 줄 건너뜀) · F2 입력 ↔ 편집 · F4(`A1 → $A$1 → A$1 → $A1`) · 병합 칸 = 왼쪽 위 · 탭 이름 따옴표 · `+`/`-` 수식은 확정 때 `=` · 참조를 못 받는 자리면 확정 후 이동 · 칸 안과 수식 입력줄 같음(초점 · 커서 유지).
- 원인(기존 동작 - 회귀 아님 · 1단계 25d03af 부터): 참조 넣기가 칸 · 칸 안 편집기 커서 · `=` 로 시작할 때만이라 열 · 행 머리를 누르면 확정 · 이동했고, 넣은 참조 뒤에서 다른 칸을 누르면 바꾸지 않고 확정 · 이동, 수식 입력줄에서만 친 글은 다른 칸을 누르면 사라졌다 → 입력줄에서 치기 시작하면 편집 시작 · 입력줄 blur 가 확정 · 편집 칸 안 누름은 확정하지 않고 '편집' 상태.
- 화살표로 고르기는 칸 안 편집기의 입력 상태에서만(수식 입력줄의 화살표는 커서 이동 - Excel 과 같음).
- Excel 실물 대조 없음(시나리오로 확인).
- 남은 것: 다른 탭의 칸 고르기(지금은 탭을 누르면 확정).
- 렌더 규칙 그대로(시트 전용).
- 시험: 새 시나리오 `sheetpoint_test`(106단계 - 누름 · 끌기 · 바꾸기 · Shift · Ctrl · 열/행 머리 · 화살표 · F2 · F4 · 병합 · + - 수식 · 입력줄) · 단위 sheetpoint(sheet_point_check 47 + 625aac9 4건).
- 검증(0.26.26 ~ 0.26.28 · 0.26.35 ~ 0.26.39 시트 한 배치 · feat/chart-collab): 아래 0.26.26 에 적음.

## 0.26.36 - 2026-12-21 · 시트 자동 채우기 옵션 · 빠른 채우기(Ctrl+E)

- **자동 채우기 옵션**(2a4a23f · 새 sheetfill.js) - 채우기 핸들로 끌어 놓거나 두 번 눌러 채운 뒤 범위 오른쪽 아래 단추(`#fillOptBtn` · Alt+Shift+F10) · 셀 복사 · 연속 데이터 채우기(원본이 연속이 될 때만) · 서식만 · 서식 없이 · (날짜면) 일/평일/월/연 단위 · 빠른 채우기 · 지금 적용된 방식 표시 · 고르면 채우기 전 칸으로 되돌려 다시 채움(기록을 더 넣지 않아 Ctrl+Z 한 번에 채우기 전) · 다음 편집 · 범위 밖 선택 · Esc · 탭 전환 · 실행 취소 때 사라짐 · 틀 고정 사분면 층 · 인쇄 제외 · 기본 채우기 동작은 그대로.
- **빠른 채우기(Ctrl+E)** - 이웃 열 글의 조각(구분자 공백 , - @ . /) · 앞/뒤 n글자 · 여러 칸과 고정 글 이어 붙이기 · 대/소문자 - 예시 전부를 설명하는 가장 단순한 규칙 · 못 찾으면 "빠른 채우기 패턴을 찾지 못했습니다" 알림.
- **결함 수정**(573c480) - 채우기 핸들을 실제 마우스로 두 번 누르면 채우지 않던 것(누르자마자 핸들에 pointer-events:none 을 걸어 dblclick 이 공통 조상으로 가던 기존 결함 - main 027e8a4 도 같은 구조 → 4px 넘게 끈 뒤에만 뚫고 두 번째 mousedown 에서 바로 채움 · 뒤따르는 dblclick 은 800ms 안이면 건너뜀) · 두 번 눌러 채운 뒤에도 옵션 단추 · 핸들을 누르면 열린 채우기 옵션 메뉴 · 단추를 닫음.
- Excel 실물 대조 없음(시나리오로 확인).
- 남은 것: Ctrl+E 로 채운 뒤의 옵션 단추.
- 렌더 규칙 그대로(시트 전용).
- 시험: 새 시나리오 `fillopt_test`(40단계 - 끌기 · 두 번 누르기 뒤 단추 · 메뉴 항목 · 다시 채우기 · Ctrl+Z · 사라지는 때 · Ctrl+E) · 단위 sheetfillopts(sheet_fill_opts_check 71).
- 검증(0.26.26 ~ 0.26.28 · 0.26.35 ~ 0.26.39 시트 한 배치 · feat/chart-collab): 아래 0.26.26 에 적음.

## 0.26.35 - 2026-12-21 · 시트 차트 · XLSX 차트 · 셀 단위 삽입 · 삭제 · 일부 글자 서식 왕복

- **시트 차트**(b1899b8) - 탭의 떠 있는 개체(drawings `type:"chart"` - 슬라이드 차트 필드 + `range` · `byRow`) · 값은 범위에서 그릴 때마다 읽음(계산 값 · 숨긴 행/열 제외) · 그리기는 슬라이드 차트 재사용(render.js elChart) · 넣기 = 도구줄 📊 차트 ▾ · 칸 메뉴 넣기 › 차트 넣기… · 속성 패널(종류 · 제목 · 범례 · 값 표시 · 계열 색 · 축 · 숫자 형식 · 범위 · 행/열 바꾸기) · 그림과 같은 층 · 선택/이동/크기(틀 고정 사분면 포함) · 고른 차트의 데이터 범위 테두리 · 행/열 삽입 · 삭제가 차트 범위를 옮김.
- **XLSX 차트**(48b487c · 4191270) - 내보내기 = Excel 차트(11종 · 누적 · 100% · 콤보 · 보조 축 · 계열 = 시트 범위 참조(다른 탭 포함) · 제목 · 범례 · 값 표시 · 계열 색 · 축 제목 · 숫자 형식 · 축 최댓값 · 눈금선 · 글자 크기 · 앵커) · 가져오기 = 차트 XML → 차트 개체(계열 참조가 한 덩어리면 range · 아니면 값만 + 경고 · 기본값은 적지 않아 왕복 같음) · Excel 분기는 그리기에 도형 · 연결선 · 묶음 · AlternateContent · contentPart · XML 로 못 읽은 graphicFrame 이 있을 때만(needs_excel) · Excel 을 띄워도 XML 로 읽은 차트는 그림으로 또 넣지 않음(chart_done - 이름 → 앵커 칸 대조).
- **셀 단위 삽입 · 삭제**(36b6e4e) - 행·열 ▾ · 칸 메뉴 '행·열 삽입·삭제…' 에 오른쪽/아래로 밀기 · 왼쪽/위로 당기기 · 칸 · 병합 · 조건부 서식 · 유효성 · 표 · 필터 · 모든 탭 수식 · 이름 · 차트 범위가 따라감 · 병합 칸 · 표 · 조건부 서식 · 필터가 걸치면 막고 알림(sheet_struct.shift_cells = JS 같은 골든).
- **일부 글자 서식 왕복**(ab7e866) - 칸 `runs`(페이지 · 슬라이드 글 조각과 같은 키) · Excel rich text 가져오기 · 화면 · 내보내기(write_rich_string) · 칸 글을 바꾸면 runs 를 버림 · 고른 글자에 서식을 주는 편집은 보류(PG-108).
- **표 → 범위 필터**(cfa8d1b) - 요약 행을 켠 표를 범위로 바꾸면 표가 건 탭 필터(요약 행을 뺀 범위)도 지움(가린 행 다시 보임 - Excel 과 같음 · 따로 건 다른 범위 필터는 남김).
- 기존 동작 변화: Office 가 켜진 PC 에서도 그림(과 XML 로 읽은 차트)만 있는 통합 문서는 Excel 을 띄우지 않음 - 그림은 파일 안 원본으로(Excel 없는 PC 와 같음) · 차트 · runs 없는 문서의 XLSX 파트는 바이트 같음(8문서 해시).
- Excel 16 에서 확인: 차트 11종 복구 없이(시트 범위 · 콤보 보조 축 · 다른 탭 범위 · 숨긴 행 제외) · rich string · Office 켜진 PC 에서 도형 + 차트 문서의 차트 중복 없음. 남은 확인: 가로 막대 축 제목 · 눈금선 · 차트 글자 크기.
- 남은 것: 분산 · 거품 · 방사 · 주식 · 폭포(예전처럼 그림 또는 경고) · 차트 시트 · 탭 이름이 바뀔 때 차트 범위 · 값만 있는 차트 XLSX 내보내기 · 피벗 · 고른 글자 서식 편집 UI(PG-108).
- 렌더 규칙 그대로(render.js 는 elChart · chartKinds 를 내놓기만 - check_parity · engine_regress 같음).
- 시험: 새 시나리오 `sheetchart_test`(19단계 - 차트 넣기 · 다시 그림 · 사분면 · 끌기/크기 · 속성 · 열 삽입 따라가기 · 셀 밀기 · XLSX 차트 왕복 · 표 → 범위 필터 · 일부 글자 서식 · ⑦-2 는 서버 XLSX 가져오기가 Excel 분기로 가므로 단독 실행 때 `NEXA_SLIDE_NO_OFFICE=1`) · xlsx2 ④b · ⑨ 기대 갱신(d81bd3b - 끝 상태 필터 없음) · 단위 sheetchart(21) · sheettablefilter(7) · sheetcells · 충실도 chart_check 12 · rich_check 3 · excel_gate_check 3사례 · sheet_struct 골든.
- 검증(0.26.26 ~ 0.26.28 · 0.26.35 ~ 0.26.39 시트 한 배치 · feat/chart-collab): 아래 0.26.26 에 적음.

## 0.26.34 - 2026-12-21 · 슬라이드 도형 68종 · 선 모양 · 화살촉 · 꺾인/굽은 연결선 · 로마 숫자 번호 · PPTX 쪽 번호 필드 + PowerPoint 실물 대조 수정

- **도형 43종 더함**(701e01d) - 블록 화살표 · 순서도 · 설명선 · 별 및 현수막 · 기본 · 수식 도형(이름 = PowerPoint prst 그대로) · ECMA-376 presetShapeDefinitions 의 기하를 그대로 옮겨 기본 조절값 모양을 그림(render.js PRESET_GEOM ↔ common.py - 도형 글 상자 같음) · 넣기 패널 · 도형 메뉴를 갈래별로 · 내보내기 · 가져오기 · 붙여넣기가 같은 이름으로 오감 · 모두 68종.
- **선**(513343d) - 선 모양 9종(`dash` · 도형 `strokeDash` = solid · dash · dot · sysDash · sysDot · dashDot · lgDash · lgDashDot · lgDashDotDot) · 화살촉 종류/크기 양 끝 따로(`arrowStart` · `arrowEnd` = {type, size} - 없으면 옛 `head` 의 삼각 · 크게) · 꺾인/굽은 연결선(`route` = elbow · elbowV · curved · curvedV - 꺾임 50% · 도형에 붙지 않음 · PPTX bentConnector3 · curvedConnector3) · 편집기 선 속성 · 옛 선은 그대로.
- **로마 숫자 번호**(0b8d7f7) - 글머리 `marker` · `subMarker` 에 i. · i) · I. · I) · 글 앞 자동 감지는 여러 글자 로마 번호는 로마 숫자로, 한 글자는 같은 목록에 같은 꼴의 여러 글자 로마 번호가 있을 때만("I. II. III." 첫 줄이 알파벳 9번째로 읽히던 결함) · 가져오기 roman 네 꼴 → marker.
- **PPTX 쪽 번호 필드**(f3048c9 · 07cd9e6 · PG-203) - 글 상자 · 도형 글 · 표 칸 · 글머리의 `{page}` 를 글자(a:r) 대신 a:fld type="slidenum"(run 과 같은 서식)으로 - PowerPoint 에서 장 순서를 바꾸면 번호가 따라감 · `{page}` 값이 그 장의 PowerPoint 번호(파일 안 순번 · 숨긴 장 포함)와 같을 때만 필드, 다르거나 모르면 글자 · 클립보드로 내보낼 때는 글자 · 날짜 필드는 덱에 날짜 자리 표시가 없어 하지 않음.
- **PowerPoint 실물 대조 수정**(feat/slide-ppt-fix 4340e8c 까지) - 글 상자 · 글머리 첫 문단의 `spaceBefore` 를 화면에 그리지 않음(d5c0fa3 - PowerPoint 와 같음 · PPTX 는 그대로) · 가져오기 tint · shade 를 선형 RGB 로 섞음(f3d79e4 - 검정 tint 40% = #CBCBCB) · 목록 가운데 글머리 없는 문단 = 항목 `{text, bullet: false}`(c4f692d · fc14f68 · 4340e8c - 목록 왼쪽 끝에서 시작 · PPTX buNone · 같은 수준 뒤 번호는 1부터 · 가져오기도 글머리를 끈 문단을 이 꼴로) · 번호 목록 글 시작 = 수준마다 그 수준에서 가장 넓은 번호 폭 하나(1415120 levelHangs - 10. 부터 글이 밀리고 로마 번호가 지그재그이던 것) · 옛 도형 9종 글 상자 = 프리셋 rect(184a10a) · 표 스타일의 표 배경(tblBg)을 칸 채움에 합성(4340e8c · PowerPoint 와 ±2).
- 기존 출력 변화(의도): `{page}` 가 든 등록 덱 PPTX 는 그 run 의 a:r → a:fld slidenum 한 쌍만 바뀜(글 · 서식 같음 · engine_regress --allow) · 화면: 글이 든 chevron 의 글 상자 오른쪽 끝(184a10a - 작업 공간 3덱 30요소).
- 기록(정규화 · 개발 판단 DP-P189): 선 모양 고르기는 8칸(sysDot 은 dot 과 같은 무늬라 목록에서 뺌 · 값은 가져오기/JSON) · sysDot ↔ dot(기존 내보내기 유지) · 화살촉 있는 선을 가져오면 line → arrow · "I. J." → marker A. start 9 · 하위 항목 lvl="0"(가져오기가 marL 로 복원).
- PowerPoint 에서 확인: 도형 68종(AutoShapeType 68/68 · PNG 2px 넘는 차이 0) · 새 43종 글 상자 · 옛 도형 9종 글 상자 · 선 모양 9 · 화살촉 종류/크기 · elbow/curved/V 방향 · 쪽 번호 필드(순서 · 숨긴 장) · 양쪽 맞춤 · spcAft · marL/indent · 글머리 5단계 · start · 로마 · 번호 1~12 · 로마 I~XII · 하위 a)~l) 글 시작 x 같음 · 글머리 끈 문단 글 시작 · buNone 다시 셈 · run 크기 · 첫 문단 spcBef · 배경(단색 α · 그라데이션 각도 · cover) · 머리 행 표 · 내장 표 스타일 3종 색 · Themed Style 1 - Accent 1 칸 색 · PowerPoint 파일 가져오기 · 내보낸 7 + PowerPoint 로 만든 2 복구 없이 열림.
- 남은 것: 겹선 · 연결선 꺾임 위치 · 도형에 붙는 연결선 · 도형 조절값 등(PG-218) · 날짜 필드 · 글머리 수준 lvl 속성 · 그라데이션 중간색 등(PG-219) · 목록 원본 내어쓰기(PG-211).
- 렌더 규칙 두 곳 같이(render.js ↔ common.py · export_pptx.py - PRESET_GEOM · LINE_DASHES · 화살촉 · NUM_STYLES · levelHangs · RECT_GEOM · check_parity 같음 · 도형 글 영역 272개(68종)).
- 시험: 새 시나리오 `shapes2_test`(c12714d - 넣기 패널 갈래 · 68종 · 새 도형 글 상자 · 선 모양 · 경로 · 화살촉 · 로마 번호 · PPTX XML · slidenum · 왕복 · 페이지/시트 목록 그대로) · importpptx4 로마 marker · shapecommon · shape_menu 68 · PowerPoint 대조 기대(70c5e38 - slidepara 첫 문단 앞 간격 0 · 로마/번호 글 시작 수준마다 한 값 · importpptx4 ①-3 1.~10. 글 x 같음 · 7b723ba · 8ae6f15 - ①-3 글머리 없는 항목 글 시작 33 · 0 · 33(4340e8c 실측대로)) · slidepara thumbBg 브라우저 정규화 꼴(1ded43d) · main 병합(cbac90c - render.js api 합침(chartKinds · elChart + levelHangs · 선/화살표) · slidepara_test 는 병합된 생성기로 다시 만듦) · export/import selftest(43종 · 선 · 필드 · import 95).
- 검증(0.26.33 ~ 0.26.34 슬라이드 · 0.26.40 ~ 0.26.43 시트 한 배치 · feat/pi4-collab): 아래 0.26.33 에 적음.

## 0.26.33 - 2026-12-21 · PPTX 가져오기 4 - 문단 서식 · 글머리 5단계 · 번호 시작 · 배경 · 글자 단위 크기

- **문단**(18f585f) - algn just/dist → 양쪽 맞춤 · spcBef/spcAft → spaceBefore/After(spcPct 는 글자 크기 × 1.2) · marL/indent → indentLeft/indentFirst(문단마다 다르면 가장 흔한 값 + 경고 paraMixed).
- **글머리** - 글머리가 늘 없어지던 결함 고침 · 내보내기가 적은 수준을 글머리 자리로 되읽음(5단계 sub) · buAutoNum startAt → start · 번호/기호가 이어지면 marker/subMarker, 아니면 글 앞에 · color/subColor/dot · spaceBefore · indentLeft · PowerPoint 꼴 번호 목록(8763d1e - 모든 문단에 같은 startAt 을 적는 꼴을 이어진 문단 수로 셈 · "5. 첫째 … 5. 여섯째" 처럼 같은 번호가 글 앞에 붙던 것 · 덱 형식에 없는 번호 형식은 실제 번호를 글 앞에).
- **배경** - 단색(+α) · 선형 그라데이션 · 그림 · bgRef(phClr) · 무늬 · 방사형만 경고(bgSkipped).
- **글자 단위 크기** - 요소 크기와 다른 run → `[[sz:N|…]]`(기준 = 문단 끝 크기 우선 · 섞이면 ptMixed).
- 그 밖: 표 칸 글 표기 막기(mark_esc) · 파일 이름 꼴 descr 은 대체 텍스트로 옮기지 않음 · 차트 size 정수.
- 왕복 차이(기록): 글 앞 번호 → marker(첫 왕복) · 색 토큰 → hex · gap/subGap 기본값 · 1/75px 반올림 · 테마 배경 스타일 그림 버림 · 링크 글 크기 버림 · 글머리 없는 문단(buNone)은 0.26.34 에서 `{text, bullet: false}` 로.
- 남은 것: custGeom · 분산/방사/거품 차트 · 표 칸 세로 정렬/여백 · 방사형/무늬 배경(PG-197) · 슬라이드 번호 필드 내보내기는 0.26.34(PG-203).
- 렌더 규칙 그대로(가져오기 import_pptx.py).
- 시험: 새 시나리오 `importpptx4_test`(2ff886f - 글머리 5단계 · 번호 시작 · 문단 서식 · 글자 단위 크기 · 배경 · 경고 · 왕복 2회 · 표 칸 막음) · ①-2 PowerPoint 꼴 번호 목록(ea1ca31) · ④ 썸네일 배경 - 브라우저 정규화 꼴(rgb() · rgba 띄어쓰기)도 hex 로 맞춰 비교(f67408b) · import selftest 64 → 85.
- 검증(0.26.33 ~ 0.26.34 슬라이드 · 0.26.40 ~ 0.26.43 시트 한 배치 · feat/pi4-collab): engine_regress 34 중 22덱 1158장 expected(쪽 번호 a:r → a:fld slidenum 한 쌍만 - --allow) · 나머지 same · check_parity 같음 · 단위 39 · 시나리오 76 · quick 51/51 · full `20261222-004107 142/143(editor = common_test 덱 탭 줄 · ux_test 삽입 패널 기대식 낡음 → db3814f 갱신 · 단독 OK)`.

## 0.26.32 - 2026-12-21 · 페이지 Word 기능 3 - 참조 · 스타일 창 · 서식 복사 · 쪽 배경/테두리 · 표 · 기호 · 각주 서식 · 글자 수 + 실제 Word 대조 수정

- **참조**(a0493f2) - 책갈피 · 문서 안 링크 · 상호 참조(글 · 쪽 번호 · 레이블+번호 `show:"label"`) · 캡션 번호(그림 · 표 n) · 값은 그릴 때 정함 · DOCX REF/PAGEREF/SEQ · 숨은 책갈피 `_Ref_<id>` · `_RefL_<이름>`.
- **스타일 창 · 서식 복사**(7aa9529) - 새 스타일 · 바꾸기 · 지우기(쓰던 문단은 기준 스타일로 · 기본 10개는 못 지움) · Word 사용자 스타일을 살려 가져오기 · 🖌 한 번/두 번 누르기(글자 + 문단 서식).
- **쪽 배경 · 쪽 테두리 · 줄 번호**(396804c) - 쪽 배경색 · 쪽 테두리(선 · 굵기 · 가장자리에서 거리) · 줄 번호는 왕복 보존(화면에는 그리지 않음).
- **표**(7a24eec) - 행 쪽 나눔 금지(cantSplit) · 표 스타일 조건부 서식을 칸 채움 · 서식으로 굽기 · 칸 여백 네 변 · 칸 글 세로.
- **기호 창**(2d38182 · 공용 nexa-symbols.js) · **각주 · 미주 글 서식**(e7d6645 · fnr · enr) · **글자 수 창**(0f11086 · 낱말 · 글자 · 문단 · 쪽 · 표 칸 · 각주 포함 여부) · 목록 시작 값은 그 목록 · 그 단계의 첫 문단에만 저장(e955677 · DOCX 가져오기와 같은 규칙).
- **실제 Word 대조 수정**(abc674a · 73ef3fc) - 문서 제목(Title) · 제목 바탕 스타일이 Word 목차 · 탐색 창에 들어가던 것(outlineLvl 9) · Word 상호 참조를 가져오면 쪽 번호 참조가 끊기던 것(문단 전체 책갈피 = bm · 나머지는 별칭) · 기본 스타일 = Word 내장 Normal(별칭 본문) · 제목 pPr 스키마 차례 · 레이블 참조 왕복 안정(레이블 책갈피 이름을 문단 책갈피에서). **모든 문서의 styles.xml 이 바뀜**(Normal 이름/별칭 · outlineLvl 9 · pPr 차례).
- Word 16 에서 확인: 내보낸 DOCX 17개 복구 없이 · 내장 Heading 1~6 · 개요 수준 · 문단 · 글자 서식 · 목록 번호 28문단 · 쪽 번호 · 목차 · 책갈피 · REF/PAGEREF/SEQ(두 번 왕복 같음) · 쪽 배경/테두리 · 칸 여백 · 세로 글 · cantSplit · 머리 행 반복 · 각주 서식/링크 · Word 로 만든 문서 가져오기. 남은 확인: 편집기 ↔ Word 쪽 나눔 차이 · 가져온 DATE 필드가 고정 글 · 표 스타일 선.
- **검증에서 찾은 결함 수정**(84adbfb) - 목차 속성 칸이 표 속성과 같은 칸 이름(data-pt/data-ptn)을 써서 표의 너비 · 행 높이 · 여백 입력을 목차 분기가 가로채던 것(목차 칸 = data-toc/data-tocn · 분기는 toc 블록일 때만) · 새 단추 4개로 넓은 창(2600px)에서도 도구줄이 넘치던 것 → 도구줄 정리: [스타일…] 단추 대신 스타일 목록 끝 '스타일 관리…' · 목차 · Ω · [참조] 를 [삽입] 메뉴 하나로(기호… · 목차 넣기 › · 책갈피 · 문서 안 링크 · 상호 참조 · 캡션 번호). 순수 검사 page_props_check(pageprops) 새로 · toolbar_prio_check 넓은 창 너비 예산.
- 렌더 규칙 그대로(페이지 전용).
- 시험: 새 시나리오 `pageword3_test`(32단계 - 참조 · 레이블 참조 · 스타일 창 · 서식 복사 · 쪽 배경/테두리 · 칸 글 방향/여백 · 기호 · 각주 서식 · 글자 수 · 목록 시작 · DOCX 왕복 · 두 번째 왕복 안정) · page_docx_fidelity 195 · tbprio ① ⋯ 안 단추의 prio 도 검사 · pagetoc/pageword3 새 [삽입] 경로.
- 검증(0.26.30 ~ 0.26.32 한 배치 · feat/docx-collab): 아래 0.26.30 에 적음.

## 0.26.31 - 2026-12-21 · 페이지 자동 목차

- **목차**(54c9749 · f574106 · 87363f7) - 제목 1~6 으로 목차 블록 넣기 · 화면에 쪽 번호 · 누르면 그 제목으로 이동 · DOCX TOC 필드(점선 탭 · 링크)로 내보내기 · 가져오기. 쪽 번호는 편집기 흐름 값을 내보내기 요청에 실어 채우고, 다 받으면 updateFields 없이(Word 가 창 없이 엶) · 못 받으면 updateFields(DP-P181).
- DOCX 가져오기 번호 시작 값은 그 단계를 처음 세는 문단에만(c13912a - cont 문단에 start 가 붙던 것).
- 시험: 새 시나리오 `pagetoc_test`(14단계).
- 검증(0.26.30 ~ 0.26.32 한 배치 · feat/docx-collab): 아래 0.26.30 에 적음.

## 0.26.30 - 2026-12-21 · 페이지 DOCX 충실도 - 문단 · 글자 서식 · 목록 · 스타일 · 쪽 번호 · 머리말

- **문단 서식**(1bdc5fe) - 앞/뒤 간격 · 줄 간격 고정/최소 · 오른쪽 들여쓰기 · 첫 줄(글자 단위) · 배분 정렬 · 쪽 나눔 규칙(다음 문단과 함께 · 줄 나눔 금지 · 앞에서 쪽 나눔).
- **글자 서식**(30c5d95) - 이중 취소선 · 작은/모두 대문자 · 자간 · 밑줄 종류 · 밑줄 색 · 형광(Word 16색 highlight)/음영 구별.
- **목록**(4cca571) - 번호 꼴 · 시작 값 · 이어 매기기/새로 시작 · 글머리 모양 · 다단계 번호.
- **스타일**(4bea477) - Word 내장 제목 스타일(Heading1~6)로 내보내기 · 제목 4~6 · 가져올 때 사용자 스타일 풀기.
- **쪽 번호 · 머리말**(2188fda) - 쪽 번호 꼴 · 시작 · n / N · 머리말 자리 표시 · 첫 쪽/짝수 쪽 머리말.
- **DOCX 가져오기 보강**(114a722) - 콘텐츠 컨트롤 · 필드 결과 · 기호 · 수식 · 차트 · 숨김 글 · 경고 보강.
- 의도한 출력 변화: styleId h1 → Heading1 · 형광 Word 16색 → highlight.
- 보류: keepNext 는 화면 1단만 · 인쇄 @page 쪽 번호 시작 · 목차 한계(cont 하위 새 start · 본문 맨 위 제목만).
- 시험: 새 시나리오 `pagedocx_test`(17단계 - 문단 창 · 글자 서식 · 목록 · 스타일 · 쪽 번호 · 머리말 · DOCX 왕복) · page_word_import_test 는 Word 가 있어야 해서 건너뜀.
- 검증(0.26.30 ~ 0.26.32 한 배치 · feat/docx-collab): engine_regress 34 same · check_parity 같음 · 단위 21 · 시나리오 61 · quick 51/51 · full `20261221-151039 133/133`.

## 0.26.29 - 2026-12-21 · 슬라이드 문단 서식 · 배경 · 글자 단위 크기

- **문단 서식**(204bfb2) - 글 요소(글 상자 · 알약 · 사각형 · 타원 · 도형)에 양쪽 맞춤(`align:"justify"` · PPTX algn=just) · 문단 앞/뒤 간격(`spaceBefore` · `spaceAfter` px · a:spcBef/spcAft) · 들여쓰기(`indentLeft` · `indentFirst` px - 음수 = 내어쓰기 · marL/indent). 글머리는 `{text, sub}` 로 5단계까지(● – ● – » · 글 시작 28·48·72·96·120) · `start`(번호 시작 값 - buAutoNum startAt). 편집기: 정렬 4종 · 간격 메뉴 · 속성 칸(문단 간격 · 들여쓰기 · 시작 번호).
- **슬라이드 배경**(9f9dbcd) - `bg` 가 글자(토큰 · #RRGGBB)면 전과 같고, 객체면 도형 채우기와 같은 모형(`{color, alpha}` · `{gradient}`) 또는 `{image}`(작업 공간 기준 경로 · cover · 밑색 surface). PPTX p:bg = gradFill · blipFill + srcRect · 단색 alpha. 썸네일 · 발표 · 인쇄/PDF · 보기 공유 모두 같은 렌더. 속성 패널에 배경 종류(단색 · 그라데이션 · 그림) · 각도 · 그림 올리기 · 대비 검사는 대표 색(그림이면 재지 않음 · DP-P179).
- **글자 단위 크기**(4f439c2) - 인라인 표기 `[[sz:24|글]]`(색 · 형광과 한 꼴로도 `[[색,bg:색,sz:24|글]]` · px 덱 단위) · 화면 run font-size(첨자는 65%) · PPTX run sz = px × 75 · 글 편집 중 서식 줄 크기 칸(pt · 페이지와 같은 공용 칸).
- 규칙 짝: render.paraSpec ↔ common.para_spec · BULLET_LVL · bulletRows ↔ bullet_rows · bgSpec/bgCss ↔ bg_spec · runs(sz) - check_parity 사례 추가 · 새 필드가 없으면 화면 · PPTX 그대로(engine_regress 34덱 동일).
- 시험: 새 시나리오 `slidepara_test`(18단계 - 양쪽 · 간격 · 들여쓰기 · 글머리 5단계 · 번호 시작 · 배경 단색/그라데이션/그림 · 글자 단위 크기 · PPTX XML) · slide_para_check.js · export_pptx --selftest. 썸네일은 style 에 transform 을 덧써 브라우저가 style 을 rgb() 꼴로 다시 쓰므로 시험은 hex 로 맞춰 비교(제품 변화 아님).
- 검증(feat/para-collab): engine_regress 34 same · check_parity 같음 · 단위 17 · 시나리오 57 · quick 51/51 · full `20261221-091006 131/131`.

## 0.26.28 - 2026-12-21 · 시트 XLSX 2 - 조건부 서식 확장 · 여러 기준 정렬 · 표 · 행·열 따라가기 · CSV/TSV · 연산 붙여넣기 · 이동 옵션 + Excel 대조 수정

- **조건부 서식 확장**(5513ccf) - 수식(범위 왼쪽 위 기준 상대 참조) · 평균 초과/미만 · 고유 · 빈 칸/오류 · 날짜(오늘 · 지난 7일 · 이번/지난/다음 주 · 달) · 사이 밖 · 글 포함 안 함/시작/끝 · 상위/하위 % · 데이터 막대 · 아이콘 집합 17종 · 3색 색조 · 우선순위(앞 규칙이 이김 · 겹치지 않는 속성은 합침) · 중지(stopIfTrue) · 규칙 관리 창 · 판정 sheetcalc.js condEval = sheet_calc.py cond_eval · 가져오기는 3색 · stopIfTrue 를 경고 대신 실제로 옮김.
- **여러 기준 정렬**(bc241f2) - 정렬 창(기준 추가 · 차례 · 셀 값/셀 색/글꼴 색 · 오름/내림 · 머리글 · 대/소문자).
- **표(ListObject)**(4d7c371) - 데이터 ▾ 표 ›(Ctrl+L/Ctrl+T) · 스타일 10종 화면 근사 · 요약 행(`=SUBTOTAL(109,표1[열])`) · 자동 확장 · 범위로 변환(구조적 참조 → 칸 주소).
- **행·열 삽입/삭제 따라가기**(a0526d8) - 숨김 · 그룹 · 페이지 설정 · 조건부 서식 · 유효성 · 표도 옮김(sheet.js shiftMore = sheet_struct.py _shift_more · 골든 사례 5).
- **CSV · TSV**(027f393 · d41d19a) - 가져오기(UTF-8 BOM · UTF-16 · UTF-8 · CP949 · 구분자 자동 · 칸 값은 입력과 같은 규칙) · 내보내기(보이는 값/원 값 · 쉼표 · 탭 · 세미콜론 · UTF-8 BOM · CP949 한국어 ANSI - 못 쓰는 글자는 ? 로 바꾸고 그 수를 알림).
- **연산 붙여넣기 · 이동 옵션**(6259ffb) - 골라 붙여넣기 더하기 · 빼기 · 곱하기 · 나누기 · 데이터 ▾ 이동 옵션…(빈 셀 · 수식 · 상수 · 조건부 서식 · 유효성) · 데이터 ▾ 최상위 14개.
- **XLSX 왕복 정리**(59ff091) - 숨긴 행 높이 · 숨긴 열 너비 · 들여쓰기 칸의 왼쪽 정렬 · 그라데이션 deg 0 · 대각선 w 1 은 적지 않음(0.26.27 의 왕복 결함 - 숨긴 행 29px · 기본값이 생기던 것 · xlsxfid ⑨ 완전히 같음).
- **Excel 실물 대조 수정**(34f0065 · 078beba · 3e47ed1) - 요약 행 표를 Excel 이 열지 못하던 것(표 열 totalsRowLabel · totalsRowFunction · custom 수식 · 칸 주소 꼴 표 이름은 `_이름` · 머리글을 고친 표는 모든 탭 구조적 참조도 새 이름 · 요약 칸에 값이 있으면 요약 행 함수 경고 없음) · RANK · RANK.EQ · RANK.AVG 의 범위 인수에 배열 상수 · 계산 배열 · 값 = #VALUE!(Excel 은 그런 수식을 받지 않음 · 판정은 엔진과 한 곳) · 내보낼 때 그 칸은 값만(오류는 `=#VALUE!` · stderr 에 칸 주소 - 왕복하면 수식이 값이 됨 · 감수).
- 기존 출력 변화: 숨긴 행이 그룹에도 든 행의 `ht="21.75"` customHeight 빠짐 · 숨긴 열은 그 너비 · 표 열 이름 = 머리글 칸 글 · 탭 필터가 표 범위와 같으면 시트 autoFilter 를 쓰지 않음(전에는 Excel 이 복구를 물음) · 요약 행 · 머리글 고친 표 XML · 화면: 겹친 조건부 서식은 앞 규칙 색(우선순위가 뒤집혀 있던 것).
- Excel 16 에서 확인: 조건부 서식 17규칙 · 보이는 결과 34/38 · 요약 행 표 5종 복구 없이 · RANK 배열 상수 = `<f>#VALUE!</f>` 복구 없이 · UTF-8 BOM · CP949 CSV · 수동 계산 + 함수 30개. 따로 적힌 확인 기록 없음: 3_traffic_lights · 아이콘 경계 순서 · x14 데이터 막대 · 내장 표 스타일 색 · 연산 붙여넣기 수식 · 기본 높이 숨긴 행.
- 남은 것(보류): sortState 왕복 · 조건부 서식 multi_range · Excel 2010 확장 아이콘 · 가져온 표의 필터 단추 · 정렬 순수 시험 · 3색 색조 가운데 색 ±1 · 칸 메뉴가 메모 있는 칸에서 딱 14개(항목이 늘면 하위 메뉴로). 셀 단위 삽입 · 삭제(밀기)와 요약 행 표를 범위로 바꿀 때 남던 표 필터는 0.26.35.
- 렌더 규칙 그대로(시트 전용).
- 시험: 새 시나리오 `xlsx2_test`(18단계 - 조건부 서식 우선 · 종류 · 정렬 · 표 · 삽입 따라가기 · CSV · 연산 붙여넣기 · 이동 옵션 · XLSX 왕복) · xlsxfid ⑨ 완전히 같음 · ⑤ 데이터 메뉴 14개 순서(1762d1f) · xlsx2 ⑥-2 CSV CP949 · ⑨-2 요약 행 표 XML(ae2aede) · sheet_csv_test · table_check(표 XML 속성 +4) · rank_export_check · exact_check · cond_check · sheet_comments_check 30/30(보호 뒤 깨져 있던 것) · 기준 브랜치 시험 3건 고침(221b9a9 - i18n 중복 '쪽' · ctx_menu14 옛 목록 '링크…' · sheet_pane_layers 고정 열 머리 검사 꼴).
- 검증(0.26.26 ~ 0.26.28 · 0.26.35 ~ 0.26.39 시트 한 배치 · feat/chart-collab): 아래 0.26.26 에 적음.

## 0.26.27 - 2026-12-21 · 시트 XLSX 충실도 - 칸 링크 · 정렬 · 탭 · 무늬/그라데이션/대각선 · 유효성 · 페이지 설정 · 보호 · 그룹 · 가져오기 경고

- **칸 링크**(6e48cb2) - 셀 키 `link`(https:// · mailto: · `#탭!A1` · `#이름` · 파일 경로) · `linkTip` · XLSX `<hyperlinks>` 왕복 · Ctrl+K(HYPERLINK 수식 칸은 전처럼, 그 밖은 칸 링크) · 오른쪽 메뉴 '링크…' · 파랑 밑줄(#0563C1) · Ctrl+클릭.
- **정렬 확장**(b458219) - 들여쓰기 · 글 회전 · 세로 쌓기 · 셀에 맞춤 · 채우기 · 양쪽 맞춤 · 균등 분할 · 셀 서식 창 맞춤 절 · 도구줄 ⇤ ⇥.
- **탭**(7017c2d) - 탭 색 · 숨기기/숨기기 취소(veryHidden) · 행/열 머리글 표시 · 확대 비율 왕복 · 첫 탭이 숨김이면 보이는 첫 탭을 활성으로.
- **채움 · 테두리 · 글꼴**(578119c) - 무늬 · 그라데이션(styles.xml gradientFill 후처리) · 대각선 · 이중 테두리 · 위/아래 첨자 · 이중/회계 밑줄 · indexed 색 전체.
- **데이터 유효성 전 종류**(305329a) - 정수 · 소수 · 날짜 · 시간 · 글 길이 · 사용자 지정 · 목록 + 입력/오류 메시지 · 중지/경고/정보 · 데이터 ▾ '데이터 유효성 검사…' 창.
- **페이지 설정**(d79792a) - 용지 · 방향 · 여백 · 배율/한 쪽에 맞춤 · 인쇄 영역 · 제목 행/열 · 쪽 나누기 · 머리글/바닥글 · 눈금선/머리글 인쇄 · 가운데 · 탭 오른쪽 메뉴 '페이지 설정…'.
- **시트 보호 · 잠금 칸**(244eb9a) - 허용 옵션 · 칸 잠금 · 수식 숨김 왕복 · 잠긴 칸 편집 막기 · '시트 보호' 창 · 암호 해시는 보존만(암호가 있으면 화면에서 해제 못 함).
- **행 · 열 그룹(윤곽)**(5629a7a) - 수준 · 접힘 왕복 · 데이터 ▾ 그룹 ›(묶기 · 풀기 · 접기 · 펴기 · 수준까지 보이기) · 머리에 수준 띠.
- **가져오기 경고**(85e5762) - 말없이 사라지던 것마다 한 줄(스파크라인 · 창 나누기 · 사용자 지정 보기 · 피벗 · 슬라이서 · 시간 표시 막대 · 차트 · 데이터 연결 · 쿼리 표 · 파워 쿼리 · 외부 링크).
- **Excel 실물 대조 수정**(6b09cf4) - 슬라이서 · 시간 표시 막대가 만든 이름(`Slicer_…` · `Timeline_…` · 값 #N/A)은 버림 · 작업 공간 없이 가져오면 둘 곳 없는 그림 · 도형 수를 경고 · 일부 글자 서식 조각(0.26.35)의 끔(`b:false`)과 칸 글꼴 이어받기.
- 기존 동작 변화: 빈 칸 Ctrl+K = 칸 링크(값 = 표시 글 · 의도된 변경) · 데이터 ▾ '드롭다운 지우기' → '유효성 지우기' · 숨기기 넷은 '숨기기 ›' 하위 메뉴로 · 이중 테두리 문서 값 `double` → `dbl` · 숨긴 첫 탭이 내보내기에서 풀리지 않음.
- Excel 16 에서 확인: 칸 링크 · 정렬 전부 · 탭 색/숨김/확대 · 무늬 · 그라데이션 styles.xml 복구 없이 · 대각선 · 이중선 · 첨자 · 이중/회계 밑줄 · 유효성 11 · 페이지 설정 · 보호 · 그룹 · Excel 로 만든 파일 가져오기.
- 남은 것(보류): 그룹 여백 +/− · 1~8 단추(틀 고정 겹층과 얽힘) · 보호 중 구조 작업(행·열 삽입/삭제 · 정렬) 막기 · 수식 숨김(`hideF`)은 보존만 · 붙여넣기에 유효성 검사 · 가져온 한국어 Excel 문서의 모든 칸 valign middle(문서 기본 세로 맞춤 모형 - 설계). 숨긴 행 왕복 높이 · 기본값(align left · grad deg 0 · diag w 1)이 생기던 것은 0.26.28 에서 고침.
- 렌더 규칙 그대로(시트 전용).
- 시험: 새 시나리오 `xlsxfid_test`(16단계 - 칸 링크 · 정렬 확장 · 탭 색/숨김 · 무늬/그라데이션/대각선/이중선 · 유효성 · 페이지 설정 · 보호 · 그룹 · XLSX 왕복) · sheetx P30 기대 갱신(e7999fa - 빈 칸 Ctrl+K 는 칸 링크) · xlsxfid ④ D5 이중선(250ef82 - Chrome 이 linear-gradient 기본 각도 180deg 를 빼고 돌려주는 꼴도 받기) · 충실도 sheet_xlsx_fidelity_test · import_more_check 3.
- 검증(0.26.26 ~ 0.26.28 · 0.26.35 ~ 0.26.39 시트 한 배치 · feat/chart-collab): 아래 0.26.26 에 적음.

## 0.26.26 - 2026-12-21 · 시트 표시 형식 엔진 - Excel 숫자 서식 코드 + Excel 대조 수정

- **표시 형식 엔진**(b6a979a) - 새 공용 모듈 `nexa-numfmt.js`(NexaNumFmt) = 파이썬 `numfmt.py`(같은 규칙 · 같은 결과 - 숫자는 유효 15자리 십진 글로 반올림) · 구역 1~4 · 조건 `[>=100]` · 색 `[Red]` `[Color1~56]` `[빨강]` `[색N]` · `0 # ?` · 천 단위 · 끝 `,` = 1000 나눔 · `%` · 지수(공학 `##0.0E+0`) · 분수 · `"…"` `\x` `_x` `*x` `@` · 회계 · 날짜 · 시간(`m` 분/월 판정 · `aaa`/`aaaa` · AM/PM · A/P · 오전/오후 · `[h]` `[m]` `[s]` · 소수 초) · `[$₩-412]` 기호 · 내장 형식 0~49 · 범위 밖 날짜 `####`. 쓰는 곳 = 화면 표시 · TEXT(글 값은 글 구역 · 날짜로 못 보이면 #VALUE!) · 내보내기 계산 · 시트 링크 표 · 형식 색이 칸 글자색보다 앞섬(조건부 서식 글자색이 있으면 그것 · DP-P185).
- **날짜 기준일**(c791701) - 표시 형식도 계산 엔진과 같은 기준(1899-12-30 · 1900 윤년 버그 미적용) - 일련번호 60 이하를 Excel 체계로 보이면 입력 · DATE 와 하루 어긋나 편집 뒤 날짜가 밀리던 것.
- **Excel 실물 대조 수정**(90984f9 · 7d7c345 · 839ba8c) - Excel 이 거부하는 형식 코드를 받는 꼴로 내보냄(`[빨강]` → `[Red]` · `[색N]` → `[ColorN]` · 오전/오후 → `[$-412]AM/PM` · 소문자 `e+` → `E+` · 따옴표 없는 한글 · `[$원]` → `"원"` · `%%` 잇달음은 General + 알림 - 칸 형식 · 차트 숫자 형식) · 로캘 412 의 AM/PM · 요일 한국어 · 엔진을 Excel 실측에 맞춤(0 으로 반올림된 음수는 부호 없음 · 조건 형식의 음수 부호 · General 유효 10자리 · 지수 정수부 · 분수 = 연분수 수렴 · 논리값 글 구역 · `[$-F800]` 한국어 긴 날짜 · `[$-F400]` 시스템 시간 · `*x` 채움 한 번) · 로캘 표지 이름 꼴(`ko` · `ko-KR` · `[$₩-ko-KR]`)도 한국어 · 소문자 e 지수와 General 로 내보내는 코드는 화면도 Excel 이 보일 꼴로.
- 기존 출력 변화(의도): 한국어 색 · 오전/오후 · 따옴표 없는 한글 · 소문자 e · `%%` 형식의 styles.xml · 화면 General 11 → 10자리 · 음수 0 · 조건 형식 음수 · 분수 · 지수 · `*` 채움 · 형식 목록 '시간 오전/오후 h:mm' 코드 = `[$-412]AM/PM h:mm`(표시 같음) · 그런 형식이 없는 문서는 XLSX 같음(표 · 차트 없는 문서 8개 same).
- Excel 16 에서 확인: 거부하던 형식 코드 12 + 형식 목록(FMTS) 25 열림 · 대조 사례 320/333(로캘 날짜 구분자 5 · 일련번호 0~60 6 제외) · 로캘 형식 12/12 = 엔진. 남은 확인: 글 칸 · 값 0 칸 형식 색(`[Red]@` · `[White]@` · `[빨강]0` 의 0 - Excel DisplayFormat 이 검정으로 돌려줘 눈 확인 대기).
- 지원 안 함(기록): `*x` 채움은 한 번(회계 ₩ 가 칸 왼쪽 끝에 붙지 않음) · `[DBNum]` · 로캘별 월/요일 이름 · 1904 날짜 체계 · 열 너비가 모자랄 때 `####` · 한국어판 내장 형식 변형 · 날짜 구분자 `/`(한국어 Excel 은 `-`) · 일련번호 0~60 하루 차이(기존 결정 - DP-P185).
- 렌더 규칙 그대로(시트 전용).
- 시험: 새 시나리오 `numfmt_test`(15단계 - 구역 · 색 · 시간 · 날짜 · 회계 · 분수 · 지수 · TEXT · 셀 서식 창 · 옆 패널 · 시트 범위) · 단위 numfmt(numfmt_cases JS = Python · 실측으로 unsure 25 뗌) · 기대 갱신(ae2aede - numfmt 회계 `*` 채움 · FMTS `[$-412]AM/PM` · fnp2 General 10자리 · 형식 코드 정규화) · 충실도 xlfmt_check.
- 검증(0.26.26 ~ 0.26.28 · 0.26.35 ~ 0.26.39 시트 한 배치 · feat/chart-collab): engine_regress 34 same · check_parity 같음 · 단위 31 · 시나리오 70 · quick 50/51(sheetrt 는 개발 쪽 시험이 같은 때 만든 임시 폴더를 누수 검사가 잡은 것 - 환경 · full 에서 통과) · full `20261221-204804 139/140 · 실패 editor 의 clipface · clipx 는 시험 기대식 갱신(650e831) 뒤 단독 OK · importpptx3 · slidereq 는 부하 중 실패 · 단독 OK`.

## 0.26.25 - 2026-12-21 · PPTX 가져오기 충실도 - 글 서식 · 도형 · 그림 · 묶음 · 차트 · 배경 · 구분 · 마스터 도형 · 경고(PG-197)

- **글 서식**(fb0d661) - run 서식을 덱 인라인 표기로(기울임 · 밑줄 · 취소선 · 위/아래 첨자 · 글자색 · 형광 · 링크(URL · 슬라이드 이동) · 줄바꿈 · 쪽 번호 필드 `{page}`) · 글 속 `*` `==` `[[` 는 막음 글자로 · 같은 서식 run 은 한 조각. 상속(제 lstStyle → 레이아웃 · 마스터 자리 표시자 → 마스터 txStyles → defaultTextStyle)으로 크기 · 굵게 · 색 · 글꼴 · 정렬 · 줄 간격 · 여백 · 세로 맞춤 · 자동 맞춤 fontScale · 테마 글꼴(+mj/+mn)을 풀고 종류 기본값과 같으면 적지 않음 · 도형 클릭 링크 · 글머리 수준별 크기 · 색 · 글꼴.
- **도형 · 그림 · 묶음 · 차트**(098a6ea) - 글이 든 도형은 rect · ellipse · shape 요소 하나에 글까지(채움 · 테두리 · 회전 · 뒤집기 · 효과) · 덱에 없는 모양은 사각형(경고) · 그림 자르기 · 회전 · 뒤집기 · 투명도 · 테두리 · 대체 텍스트 · 둥근/원 자르기 · 톤 · 효과(그림자 · 광선 · 부드러운 가장자리) · 묶음은 덱 group 으로 유지(표 · 차트 · 미디어가 든 묶음은 전처럼 풂) · 차트는 붙여넣기와 같은 규칙(누적 · 100% · 콤보 · 보조 축 · 값 표시 · 범례 · 계열 색 · 축 제목 · 숫자 형식).
- **배경 · 구분 · 화면 비율** - 슬라이드 배경 단색(슬라이드 → 레이아웃 → 마스터) · 구분(p14:sectionLst → section) · 16:9 가 아니면 경고(4:3 · 16:10 · A4).
- **마스터 · 레이아웃 도형**(0e28f70) - 자리 표시자가 아닌 로고 · 띠 · 선을 장마다 맨 아래에 요소로(locked · 같은 그림은 파일 하나 · showMasterSp="0" 따름 · 댓글 앵커 대상 아님). 빈 자리 표시자를 '옮기지 못한 개체'로 세던 경고 고침.
- **경고 채널** - 동영상 · OLE · 연결 그림 · SmartArt · 자유형 도형 · 채움/효과 버림 · 크기 섞임 · 차트 종류 · 표 정렬/선 → slides.json warnings · 가져오기 응답 warnings(빈 배열이어도 키).
- 왕복 남은 차이(기록): 색 토큰 → hex · 배경/차트 size 기본값 · 글+채움 → rect · 작은 여백 → 0 · 첫 장 구분 = 덱 제목 · 광선 색 투명도 · 액자 효과 → 테두리 + 그림자 · 묶음 자식 효과/링크 · 그림 대체 텍스트가 파일 이름이면 그대로(0.26.31 에서 고침) · 글머리 수준(0.26.31 에서 고침).
- 렌더 규칙 그대로.
- 시험: 새 시나리오 `importpptx3_test`(11단계 - 글 서식 · 경고 창 · 글 든 도형 · 자른/돌린 그림 · 묶음 · 마스터 잠김 · 차트 · 배경 · 구분 · 4:3) · import_pptx --selftest 64/64.
- 검증(feat/pi3-collab): engine_regress 34 same · check_parity 같음 · 단위 impforce · pptstart · cmtpptx · pptxblank · tableobj · slidecells · clipgaps10 · clipgaps9 · nexaborder · nexaclip · clipppt · htmlgrid · initorder · i18n · keysi18n · comments · smoke · 시나리오 56 · quick 51/51 · full `20261221-063445 130/131(pageui 묶음 Temp 누수 검사 = 개발 쪽 Excel 수정 서브에이전트의 nexa-slide-tmp-xlfix-* · 화면 단계 전부 통과 · 환경)`.

## 0.26.24 - 2026-12-21 · 붙여넣은 표 선 - 모든 자리에 선이 있을 때만 표 선(PG-202)

- **표 선(rule)으로 올리는 조건**(1c2180b · 2bba55d) - 슬라이드에 붙여넣은 HTML 표는 맞닿은 두 변을 합친 보이는 선이 바깥 둘레까지 **모든 자리에** 있을 때만 표 선 = 가장 많은 색 + 다른 변만 칸 선(Excel 합계 행 굵은 선 · PowerPoint 꼴은 전과 같은 덱 값). 빈 자리가 있으면 표 선 없이 아는 변만 칸 선으로 남기고 격자를 끈다 - 선이 없던 칸에 다수색 격자가 보이던 것 고침. 아래 선 없는 칸은 B `["", 0]`(본문 행 아래 기본 선을 막음 · 0.26.8 w 0 = 선 없음 · DP-P177).
- Word 꼴(맞닿은 변 한쪽 none) · 모든 변 같은 선 · 선 없는 표는 전과 같음. 페이지 · 시트는 표 선을 쓰지 않아 영향 없음 · 변 해소 규칙 그대로.
- 렌더 규칙 그대로(check_parity 같음).
- 시험: 새 시나리오 `tblrule_test`(8단계 - 빈 자리 있으면 격자 끔 · 선 있는 변만 bd · Word · Excel 그대로 · PPTX 내보내기 선 자리) · objpastebd ④b 기대 갱신(시트 범위 → 격자 · 표 선 없음 · 빈 선) · clip_gaps10 · slide_cells · html_grid 기준선.
- 검증: 0.26.23 과 한 배치 - full `20261221-040217 131/131`.

## 0.26.23 - 2026-12-21 · PPTX 가져오기 표 칸 정렬 · 글 색 · 표 스타일 · 가져온 직후 화면(PG-197 · PG-198)

- **표 칸**(93d9acf) - 열 정렬 = 열마다 칸 첫 문단 정렬의 다수(다른 칸 수 alignMixed) · 글 색 = 가장 흔한 run 색(머리 행이면 headColor) · 다른 색 run 은 칸 글 `[[#RRGGBB|…]]`.
- **표 스타일(tableStyleId)** - tableStyles.xml 에 정의가 있으면 전체 · 줄무늬(band1H/band2H) · 첫 행의 채움 · 글 색 · 굵게를 칸 채움 · 칸 글로 굽고 header = 첫 행 표시(칸 채움 · noFill · run 색이 앞선다).
- **머리 행 표 왕복**(be80f0f) - 우리가 내보낸 꼴(머리 칸 채움 · 굵게 · 머리 아래 선 없음 · 본문 행 아래 선)을 머리 행 켠 표로 되읽음(rule = 본문 아래 선 색 · headFill · 굵게 표기 없음 · DP-P176). 보이는 칸 선이 있으면 header false 유지.
- **가져온 직후 화면**(PG-198) - 파일 가져오기 뒤 앞 덱 렌더가 잠깐 남던 틈 - 요청 목록을 같은 틱에 비우고 썸네일 · 캔버스를 먼저 그림(덱 열기 · 다시 읽기 순서는 그대로).
- 왕복 남은 차이(기록): 표 선 없음 → 기본 토큰 hex(#ECE8E8) · 색 토큰 → hex · 머리 행 안 굵지 않은 글은 굵게. 세로 정렬 · 칸 여백은 덱 표에 칸 값이 없어 옮기지 않음(PG-197 남음).
- 렌더 규칙 그대로.
- 시험: 새 시나리오 `importpptx_test`(11단계 - 열 정렬 · 글 색 · 표 스타일 · 머리 행 headFill · 가져온 직후 첫 그리기 · 스타일 표 내보내기 → 다시 가져오기 왕복) · import_pptx --selftest 35/35.
- 검증(0.26.23 ~ 0.26.24 한 배치 · feat/pi2-collab): engine_regress 34 same · check_parity 같음 · 단위 impforce · pptstart · cmtpptx · pptxblank · tableobj · slidecells · clipgaps10 · clipgaps9 · nexaborder · nexaclip · clipppt · htmlgrid · initorder · i18n · keysi18n · comments · smoke · 시나리오 55 · quick 51/51 · full `20261221-040217 131/131`.

## 0.26.22 - 2026-12-21 · 수식 입력줄 키보드 접근(PG-199)

- **쉐브론에 Tab 으로**(e86f6fc) - 초점 차례 = 이름 칸 → 쉐브론 → 줄 수 띠(펼쳤을 때만) → 입력줄(마크업 순서 · 화면 자리는 그대로 오른쪽 끝) · Enter/Space 로 펼치기·접기 · focus-visible 테두리. 입력줄 안 Tab/Shift+Tab 은 전처럼 칸 확정·이동.
- **줄 수 띠** - aria-valuenow/min/max 를 줄 수로 · aria-label(en 사전) · ↑↓ Home End(0.26.16) · 띠에 초점을 둔 채 Ctrl+Shift+U 로 접으면 초점이 쉐브론으로.
- **그림 선택 중 입력줄** - 입력줄에 초점이 오면 그림·도형 선택을 푼다(Enter 로 격자에 돌아온 뒤 화살표가 숨은 개체를 옮기던 것 방지 · DP-P175).
- 렌더 규칙 그대로.
- 시험: 새 시나리오 `fxkeys_test`(16단계 - 쉐브론 Tab · Enter/Space · 띠 값 · ↓↓↑ Home End · Ctrl+Shift+U 초점 · 그림 선택 중 입력줄 클릭 · en aria-label) · sheet_fxbar_check 43/43.
- 검증: 0.26.20 과 한 배치 - full `20261221-012424 131/131`.

## 0.26.21 - 2026-12-21 · 시트 함수 237개(2순위 96개) · Excel 실측 사례

- **새 함수 96개**(c921866 · 5f3f88c) - 수학(SIGN · EXP · LN · LOG · LOG10 · PI · QUOTIENT · GCD · LCM · FACT · COMBIN · PERMUT · SUMSQ · 삼각 · ODD · EVEN · ISODD · ISEVEN) · 통계(PERCENTILE · QUARTILE · VAR · STDEV.P · MODE · AVERAGEA · MAXA · MINA · GEOMEAN · HARMEAN · CORREL · SLOPE · INTERCEPT · RSQ · FORECAST · RANK.AVG · PERCENTRANK · AVEDEV · DEVSQ …) · 재무(PMT · PV · FV · NPER · RATE · IPMT · PPMT · NPV · IRR · SLN · DB · DDB · CUMIPMT · CUMPRINC · EFFECT · NOMINAL) · 날짜(NETWORKDAYS.INTL · WORKDAY.INTL · YEARFRAC · ISOWEEKNUM · DAYS360) · 글(CHAR · CODE · UNICHAR · UNICODE · CLEAN · FIXED · DOLLAR · NUMBERVALUE · T · ARRAYTOTEXT · VALUETOTEXT) · 정보(ISFORMULA · ISREF · ERROR.TYPE · TYPE · ISNONTEXT · SHEET · SHEETS · CELL). 자동 완성 · 도움말 FN_HELP 237.
- **함께 바뀐 기존 동작(Excel 실측)** - WEEKDAY 방식 11~17 · 그 밖/음수 날짜 #NUM! · DATEDIF "MD"(음수 가능) · "YD"(시작 해 기준) · PRODUCT 숫자 없으면 0 · TEXTJOIN 구분자 배열 · TEXTSPLIT 5번째 인자 · 빈 구분자 #VALUE! · SUBSTITUTE instance < 1 #VALUE! · FIND · SEARCH 시작이 범위 밖 #VALUE! · EDATE · EOMONTH 음수 날짜 #NUM! · ISBLANK("") FALSE.
- **Excel 실측 사례** - sheetcalc_cases.json 의 `excel` 절에 Excel 16.0 실측 618건(Excel 없이 JS · 파이썬 대조 · DP-P174) · XLSX `_xlfn.` 접두는 Excel 저장 파일과 같음(NETWORKDAYS.INTL · WORKDAY.INTL · PERMUT · DAYS360 은 접두 없음).
- 렌더 규칙 그대로.
- 시험: 새 시나리오 `fnp2_test`(값 9 · TEXTSPLIT 넘침 · 새 함수 96개 자동 완성/인수 안내 ko · en · XLSX 왕복) · JS=Python 1521/1521 · 협업 서버 쪽 확인 - 기존 함수 24개 문서 XLSX 가 main 과 같음 · 새 함수 33개 + TEXTSPLIT 넘침 왕복 값 같음 · sheet_roundtrip.
- 검증: 0.26.20 과 한 배치 - full `20261221-012424 131/131`.

## 0.26.20 - 2026-12-21 · 시트 함수 141개(1순위 35개) · INDEX/XLOOKUP 배열 넘침 · 시각·날짜 글 읽기

- **새 함수 35개**(5b37a5a · aca623a · 7defa89) - TRUNC · CEILING · FLOOR · CEILING.MATH · FLOOR.MATH · MROUND · SQRT · POWER · LARGE · SMALL · RANK.EQ · RANK · MAXIFS · MINIFS · STDEV.S · STDEV · REPT · PROPER · REPLACE · EXACT · TEXTBEFORE · TEXTAFTER · TIME · HOUR · MINUTE · SECOND · DAYS · WEEKNUM · ISERR · ISLOGICAL · NA · N · XOR · DATEVALUE · TIMEVALUE.
- **함께 바뀐 기존 동작** - MATCH -1 같은 값 = 첫 칸 · XLOOKUP/XMATCH 이진 탐색(2 · -2) 같은 값에서 멈춤 · LOOKUP 짧은 결과 벡터 늘려 읽기 · ADDRESS `[Book1]Sheet1` 따옴표 없음 · 빈 이름도 `!` · 수식 안 `#N/A` 상수 · 조건이 TRUE/FALSE 면 논리값 칸만(COUNTIF · SUMIFS 등) · 글 → 수 변환이 시각 글("6:45 PM" · "25:10" · "12시 45분") · 날짜 글("20-Dec-2026" · "2026년 12월 20일") · 날짜+시각을 읽음 · TEXT 시각 형식(h:mm:ss · AM/PM) · **INDEX · XLOOKUP 결과가 배열이면 넘침**(한 값이면 그대로 · `=INDEX(범위,0,2)` 가 #VALUE! → 넘침 · DP-P173).
- XLSX - 넘친 INDEX · XLOOKUP 만 동적 배열 수식으로(한 값이면 전과 같은 일반 수식 - main 과 sheet XML 같음 확인) · 새 함수 10개(TEXTBEFORE · TEXTAFTER · MAXIFS · MINIFS · RANK.EQ · STDEV.S · CEILING.MATH · FLOOR.MATH · DAYS · XOR) `_xlfn.` 접두 · 가져오면 뗌.
- 렌더 규칙 그대로.
- 시험: 새 시나리오 `fnp1_test`(새 함수 값 · INDEX/XLOOKUP 넘침 · #SPILL! · 시각 글 · 자동 완성/인수 안내 · 수동 계산 F9 · XLSX 왕복) · JS=Python 735/735 · Excel 실측 truth 371/372 · truth2 169/170 · sheet_roundtrip.
- 검증(0.26.20 ~ 0.26.22 한 배치 · feat/fn-collab): engine_regress 34 same · check_parity 같음 · 단위 sheetcalc · sheetrt · sheetdoc · sheetpanelayers · sheetfxbar · toolbarprio · initorder · i18n · keysi18n · comments · smoke · 시나리오 53 · quick 50/51(vba 묶음 Temp 누수 검사 - 같은 시각 다른 worktree 의 sheet_roundtrip · 개발 서브에이전트 vba 시험 임시 폴더가 잡힘 · 환경) · full `20261221-012424 131/131`.

## 0.26.19 - 2026-12-20 · 시트 지금 계산 · 계산 옵션 · 조회 함수 엑셀 규칙

- **지금 계산 · 계산 옵션**(2c3f548 · DP-P171) - 격자에서 F9 = 지금 계산(모든 탭 · NOW · TODAY · RAND · RANDBETWEEN 갱신) · Shift+F9 = 시트 계산(지금 탭만) · Ctrl+Alt+F9 = 전체 다시 계산 · 편집 중 F9 는 전처럼 고른 조각을 값으로. 도구줄 Σ 옆 '계산 ▾'(지금 계산 · 시트 계산 · 전체 다시 계산 · 계산 옵션 › 자동 · 수동). 수동이면 고친 칸에 딸린 수식은 저장 값 그대로(새 수식은 넣을 때 계산) · 상태 줄 노란 '계산' 표지(누르면 지금 계산 · 실행 취소로 내용이 돌아가면 꺼짐) · 열 때 다시 계산 안 함 · 슬라이드 연결도 화면 값.
- **저장** - 문서 최상위 `calc: {mode: "manual"}`(자동이면 키 없음) · XLSX `<calcPr calcMode>` 양방향 · 내보내기는 늘 다시 계산한 값 · 계산 옵션 변경과 지금 계산은 실행 취소에 들지 않음.
- **조회 함수 엑셀 규칙**(3072a7d) - MATCH · VLOOKUP · HLOOKUP 근사 일치 = 이진 탐색(전에는 앞에서 훑어 정렬 안 된 자료에서 결과가 달랐음) · 와일드카드 `? * ~` · INDEX 행 · 열 0 = 줄 전체 · 참조 꼴(A1:INDEX()) · XLOOKUP 방식 0 · -1 · 1 · 2 · 순서 1 · -1 · 2 · -2 · 여러 열 반환 · 와일드카드가 기본으로 켜져 있던 것 고침 · CHOOSE 범위 반환 · INDIRECT R1C1 · ROWS(A:A) = 1048576 · **새 함수 LOOKUP · ADDRESS · RAND · RANDBETWEEN**(함수 106개) - 화면 sheetcalc.js 와 파이썬 sheet_calc.py 같은 규칙.
- 렌더 규칙 그대로.
- 시험: 새 시나리오 `calcnow_test`(F9 · Shift+F9 · Ctrl+Alt+F9 · '계산 ▾' 넘침 · 수동 표지 · 새로고침 · sheet-range · XLSX calcMode 왕복 · 조회 함수 15) · tbprio 시트 prio 목록에 #xCalc · 단위 sheetcalc 사례 299 → 463(JS · 파이썬 같음) · sheet_roundtrip calc 옵션.
- 검증: engine_regress 34 same · check_parity 같음 · 단위 · 시나리오 49 · quick 51/51 · full `20261220-201638 131/131`.

## 0.26.18 - 2026-12-20 · 틀 고정 시트 스크롤 때 겹층 표지가 칸과 같은 프레임에 - 사분면 sticky 층

- **겹층 표지를 사분면 sticky 층으로**(c977849 · c6edc6f · 6ac044c · 6fc3da8 · PG-200 · DP-P170) - 담는 틀 `.pqh`(#draws · #marks · #chgMarks · #selLay · #refMarks · #edLay · #drawUiH) 안에 사분면 층 `.pq[data-q]`(00 본문 absolute · 10 위 띠 · 01 왼 띠 sticky · 11 모서리 sticky). 선택 상자 · 채우기 손잡이 · 변경 표시 · 요청 · AI 칸 · 함께 보는 사람 · 수식 참조 테두리 · 편집 칸 · 그림 · 도형 · 손잡이를 칸이 든 사분면 층에 한 번 놓고, 스크롤 때 다시 놓지 않음 - 전에는 scroll 이벤트에서 좌표를 다시 놓아 고정 쪽 표지가 한 프레임 늦게 따라왔음.
- 가림은 clip-path 대신 쌓임 순서(본문 칸 < 본문 층 < 띠 칸 < 띠 층 < 모서리 칸 < 모서리 층 < 머리글) - 엑셀처럼 스크롤 쪽 표지가 고정 칸 밑으로 들어감. 사분면에 걸친 범위는 조각으로(덧 조각 `.pq-x` · 꼬리표는 첫 조각에만).
- **고정 칸을 편집하다 스크롤하면 편집 칸이 안 따라가던 결함도 고쳐짐**.
- 저장 형식 · 렌더 규칙 그대로.
- 시험: 새 시나리오 `panelayers_test`(같은 프레임 sweep 122곳 0px · 가림 탐침 · 고정 칸 편집 · 확대 50/200% · 범위 · 채우기 · 그림 끌기 · 덧 조각 정리) · sheetfz · sheetx · sheetfzdraw · live 기대를 새 층 구조로 · 단위 sheet_pane_layers_check 33 · sheet_draw_pane_check.
- 검증: engine_regress 34 same · check_parity 같음 · 단위 · 시나리오 47 · quick 51/51 · full `20261220-175728 131/131`.

## 0.26.17 - 2026-12-20 · 시트 필터 ▼ · 유효성 ▼ 단추가 스크롤 때 흔들리지 않게

- **필터 ▼ 단추를 머리 칸(td) 안으로**(7d061c5 · DP-P169) - 전에는 격자 위 겹층(#fltLay)에 두고 scroll 이벤트로 자리를 다시 계산해, 합성기가 먼저 화면을 옮긴 프레임 동안 단추가 데이터 행 위에 떠 있다가 돌아왔음. 칸 안에 두면 sticky 칸과 같은 합성 층이라 한 프레임도 어긋나지 않음 · 틀 고정 경계의 2px 선 · 병합 머리 칸 반영.
- **유효성 ▼ · 목록 밖 값 표지도 칸 안으로**(dc70c4e) - placeFilterBtns 없앰 · 같은 칸에 필터 ▼ 가 있으면 그 왼쪽(right 17px).
- 저장 형식 · 렌더 규칙 그대로.
- 시험: 새 시나리오 `fltbtn_test`(같은 프레임 0px · 가로 · 가상 스크롤 · 확대 · 유효성 단추 · 편집 중) · sheetfz 13 · 16 · 17(가림 = elementFromPoint) · sheetx 16(td.dvx) · 단위 sheet_filter_btn_check.
- 검증: engine_regress 34 same · check_parity 같음 · 단위 · 시나리오 45 · quick 51/51 · full `20261220-153136 130/130`.

## 0.26.16 - 2026-12-20 · 시트 수식 입력줄을 엑셀처럼

- **수식 입력줄 = 엑셀식**(e0229b1 · DP-P168) - 긴 글은 줄바꿈해 보이고, 쉐브론(⌄/⌃)과 Ctrl+Shift+U 로 펼치기 · 접기 · 아래 띠를 끌어 줄 수를 정함 · 펼친 채 휠로 스크롤 · 펼침 상태와 줄 수는 기억 · Alt+Enter 는 칸 안 줄바꿈.
- **입력줄 폭이 바뀌면 참조 색칠을 다시 맞춤**(544a793) - 옆 패널을 열고 닫거나 창 크기가 바뀌어 #fxIn 폭이 달라지면 #fxHl 거울이 따라옴(ResizeObserver).
- 도구줄 문구는 번역 범위 밖이라 그대로 두고, 펼치기 · 접기 단추 제목은 영어 사전에 넣음.
- 저장 형식 · 렌더 규칙 그대로.
- 시험: 새 시나리오 `fxbar_test`(한 줄 정렬 · 줄바꿈 · 휠 · 펼침/접힘 · 참조 색칠 겹침 · 띠 끌기 · 틀 고정 · 단축키 · 기억 · 미리보기 · 옆 패널 · 영어 사전) · sheet_fxbar_check.
- 검증: engine_regress 34 same · check_parity 같음 · 단위 11 · 시나리오 44 · quick 51/51 · full `20261220-131447 129/129`.

## 0.26.15 - 2026-12-20 · 붙여넣은 표 글자색 - 기본 글자가 검정으로 굳지 않게 · Word 칸 안 글자색

- **기본 글자가 검정으로 굳던 것 둘**(a6baf88 · PG-185 ④ 실물) - 요소 규칙(td · th · tr · table · body { color }) = 문서 기본 글자색이라 '색 지정 없음'으로 읽는다(Excel 365 의 `td {color:black}` 때문에 슬라이드 표 '기본' 칸이 #000000 으로 굳어 '자동' 칸과 어긋났음) · Word '자동' 글자(color:black + mso-color-alt:windowtext · auto) = 기본색(검정일 때만 - 흰색은 그대로). 공용 NexaHtmlGrid.tagRule · autoText · textColorOf 를 슬라이드 htmlTable · NexaRich · 시트가 같이 쓴다. 배경 · 테두리의 요소 규칙은 그대로.
- **시트가 Word 표 칸 안 글자색을 읽는다**(203914f) - Word 는 색을 칸이 아니라 안쪽 `<span>` · `<font>` · `<p>` 에 싣는다. 검정 음영 머리 행의 흰 글자가 기본색이 되어 검정 위 검정으로 안 보이던 것. 칸 단위 글자색은 글자 수가 가장 많은 색(기본색 포함).
- **슬라이드 표 글자색을 표 전체로 올리는 규칙**(d3d1c8d) - '가장 많은 칸 색' → '글이 있는 모든 칸이 같은 명시색일 때만'. Word 표(머리 두 칸 흰 글자 · '자동' 칸 · 색 없는 칸)에서 동률로 흰색이 표 색이 되어 기본색 칸까지 흰 글자로 보이던 것.
- 렌더 규칙 그대로(읽는 쪽만).
- 시험: 새 시나리오 `wintext2_test`(Excel 365 · Word 표를 슬라이드 · 페이지 · 시트에 붙여 칸마다 글자색) · nexa_clip_check autoText · tagRule · slide_cells_check ②s 두 건 · html_grid_check 기준선(요소 규칙 글자색 빠짐 · 예제 excel365_textcolor.html · word_autocolor.html).
- 검증: engine_regress 34 same · check_parity 같음 · 단위 · 시나리오 50 · quick 51/51 · full `20261220-224359 130/131 - editor 의 common_test 덱 탭 줄 단계가 넘친 탭 줄(scrollWidth 22136) 환경에서 실패 · 같은 브랜치 단독 재실행 OK`.

## 0.26.14 - 2026-12-20 · 슬라이드 도형 종류 · 회전 · 순서 · 그림 효과 항목을 공용으로

- **도형 종류 목록 = 공용 `NexaShape.KINDS`**(68cd26a · PG-133 ⑤ 3단계 · PG-109 · DP-P166) - 슬라이드 화면을 더함: 기본 다섯(사각형 · 둥근 사각형 · 타원 · 선 · 화살표)은 세 화면 같은 이름 · 차례, preset 무리 = 슬라이드 전용 PowerPoint 기본 도형 25종. 슬라이드 넣기 패널 '기본' 의 상자 · 원 · 화살표 → 사각형 · 둥근 사각형 · 타원 · 선(새로) · 화살표 · 서식 줄 · 속성 패널 · 도형 격자 · 넣기 패널의 25종 = `kindList("slide","preset")` · 칸 이름 '종류' → '모양'.
- **회전 · 순서 · 그림 효과 항목 공용**(b46a1a6) - `NexaShape.rotItems`('회전 N°' 머리 · 0/90/180/270° · 오른쪽/왼쪽으로 15° - 개체 메뉴 세 화면과 슬라이드 서식 줄 ↻ ▾) · `orderItems`(맨 앞으로 · 앞으로 가져오기 · 뒤로 보내기 · 맨 뒤로 + 세 화면 같은 단축키 - 페이지 · 시트 메뉴에도 단축키 표시) · `EFFECT_LIST`(그림 효과 없음 · 둥근 모서리 · 원 · 부드러운 가장자리 - 슬라이드 '원형' → '원' · '수준' → '효과 세기'). 영어 사전에 회전 · 순서 항목(전에는 페이지 · 시트 메뉴의 회전 항목이 번역되지 않음).
- 저장 형식 · 렌더 규칙(render.js · common.py · export_pptx.py) 그대로.
- 시험: 새 시나리오 `shapecommon_test`(세 화면 도형 목록 · 회전 · 순서 · 효과 항목 · 단축키 · 영어) · ftb_test '회전 90°' 단계 · nexa_shape_check ⑧.
- 검증: engine_regress 34 same · check_parity 같음 · 단위 · 시나리오 41 · quick 51/51 · full `20261220-084507 128/128`.

## 0.26.13 - 2026-12-20 · 페이지 돌린 그림 글 비켜 가기 - Word 와 더 가깝게

- **돌린 그림의 둘러싸기 상자가 매인 문단 위로 넘치지 않게**(22c8be4 · PG-196) - 화면에서 그림 자리를 내려 그림(floatY) · 쪽 첫 문단의 270° 그림도 위 여백 안 · 작은 끌기는 제자리.
- **DOCX 도 편집기가 그리는 자리로**(86ddc8c) - 세로 자리 = y + floatY · 떠 있는 그림 글-그림 간격(dist*)을 편집기와 같게(de622c6).
- **옆으로 흐름 그림 자리가 앞 문단 그림 자리와 겹치면 쌓지 않고 줄마다 넓은 쪽만**(ca47e18 · floatStack · DP-P167) - 전에는 두 자리 폭을 더해 줄이 한 번 더 들여 써짐(80.78 + 23 = 103.78).
- 저장 형식 그대로.
- 시험: 새 시나리오 `floatstack_test`(오른쪽끼리 · 뒤가 넓음 · 왼+오 · 안 돌린 큰 그림 · clear 쪽 · 쪽 나눔 진동 없음 · 인쇄 사본) · `rotwrap_test` · `rotwrap2_test` floatY 기대 · 판정 보완(오른쪽 그림 문단 끝 짧은 줄은 윗 한계 제외 · 앞 문단 상자와 겹친 줄은 넓은 쪽).
- 검증: engine_regress 34 same · check_parity 같음 · 단위 11 · 시나리오 43 · quick 51/51 · full `20261220-110220 128/128`.

## 0.26.12 - 2026-12-20 · 붙여넣기 HTML 의 시스템 색을 세 화면이 한 규칙으로

- **공용 `NexaHtmlGrid.cssColor(v, kind)`**(afe5478 · 937f5c0 · PG-185 ④ · DP-P164) - kind "text" | "fill" | "border": 글자 windowtext · auto · initial = 기본색(검정으로 굳히지 않음 · 물려받은 색도 끊음) · inherit · currentcolor = 물려받음 / 배경 window · auto · initial · transparent = 채움 없음 · **windowtext = 검정 채움 #000000**(Word 반전 머리 행 - 빠지면 흰 글자만 남아 안 보임) / 선 windowtext · auto · currentcolor = #000000(DP-P123 그대로) · window = #FFFFFF · transparent = 선 없음 / 거의 투명한 rgba(알파 < 0.1) = 색 없음(전에는 슬라이드 표에서 rgba(0,0,0,0) 이 검정 글자 · 검정 채움).
- 슬라이드 htmlTable(rule 셈) · NexaRich(페이지 본문 · 칸 서식 - `<font color=windowtext>` 가 검정으로 굳던 것 · color:auto 가 물려받은 색을 못 끊던 것) · 시트 parseHtmlTable(자체 toHex 대신 공용 · rgba 도 읽음)이 같은 규칙. html_grid 기준선은 web_borders 시트 칸 rgba(255,0,0,.5) 채움 = #FF0000 한 곳(다른 두 읽기와 같아짐).
- 시험: 새 시나리오 `wintext_test`(세 화면에 windowtext · window · auto · rgba 투명 HTML 붙여넣기 → 글자 · 채움 · 선 색) · nexa_clip_check · nexa_rich_check 시스템 색 규칙.
- 검증: engine_regress 34 same · check_parity 같음 · 단위 12 · 시나리오 38 · quick 51/51 · full `20261220-041535 128/128`.

## 0.26.11 - 2026-12-20 · 표 객체에 붙여넣은 칸 선 = 칸 bd · 테두리 창 한 변은 한 칸에만

- **붙여넣은 칸 선을 칸 bd 로**(3cf37f4 · PG-134 ⑤ ⑥ · DR-P51 고침) - 0.26.8 에서 칸 자신의 bd 가 격자(gridLines)를 이기게 되어, 표 객체로 붙여넣는 칸 선(HTML 표 · 페이지 칸 · 시트 범위 · 고른 칸에 붙이기)을 덧씌우기 borders 대신 칸 bd 에 둔다(NexaClip.bdCells · tableObj · tableObjEl · cellsPasteBlock 은 붙인 bd 의 변을 그 칸을 콕 집은 덧씌우기에서 뺀다). 렌더 표(table)는 그대로 borders · 옛 문서(표 객체 + borders) 불변.
- **테두리 창 한 변은 한 칸에만**(9c8a79f · DP-P165) - 선 · 없음 · 변 하나를 정할 때 맞닿은 이웃 칸의 마주 보는 변(이웃 칸 bd 의 그 변 · 이웃을 콕 집은 borders 의 그 변 글자)을 먼저 지운다. 고치기 전에는 '없음'(굵기 0)이나 더 얇은 선이 붙여넣기가 이웃에 남긴 굵은 칸 bd 에 해소(DP-P161 '굵은 쪽')에서 져서 화면에 그대로 남았다(objpastebd ⑦b 로 발견). cellBorderApply · NexaBorder.clearPlan 에 선택 인자 sides(병합 사각형 바깥 변 기준 · 표 가장자리는 이웃 없음 · 기존 호출 결과 그대로).
- 시험: 새 시나리오 `objpastebd_test`(Excel · Word · 페이지 · 시트 붙여넣기 → 칸 bd · borders 없음 · 화면 변 · 옛 덧씌우기 표에 붙이기 · 테두리 창 '아래' · '없음' · '아래 1px 대 이웃 굵은 선' · '지우기' · PPTX lnB/lnR) · clip218 · clip224 · sheetbd · tblborder 기대값을 칸 bd 로 · nexa_border_check 90.
- 검증: engine_regress 34 same · check_parity 같음 · 단위 · 시나리오 41 · quick 51/51 · full `20261220-062620 128/128`.

## 0.26.10 - 2026-12-20 · PPTX 가져오기 - 표 병합 · 칸 선 · 칸 채움 · 빈 도형 · 댓글 앵커

- **표**(008005b · DP-P163): gridSpan · rowSpan(hMerge · vMerge) → merge · `a:lnL/R/T/B` → 칸 borders(색 · 두께 px · prstDash → dash|dot · noFill/투명 = 없음) · 맞닿은 변은 위·왼쪽 칸이 한 번만 소유(DP-P161 해소의 역방향 · 합친 칸 변의 구간별 차이는 굵은 쪽을 맞은편 칸 T·L 에) · 칸 채움 solidFill + alpha → cellFill `#rrggbb[aa]` · 칸 글 문단 = 줄바꿈(굵게 `**`) · 열 폭 · 행 높이(px · colMode manual) · 글자 크기. 칸 선이 적힌 표는 header false · rule = 아래 선이 모두 같은 1px 실선이면 그 색, 아니면 투명.
- **글자 없는 도형**: rect · roundRect · ellipse · 프리셋 도형 · 연결선 → rect/ellipse/shape/line·arrow 요소(채움 · 선 · 선형 그라데이션 · 회전 · 테마 색) · 그 도형에 단 PPTX 댓글이 요소 앵커로 붙는다.
- 안 한 것(PG-197): 칸 가로·세로 정렬 · 칸 여백 · 칸 글 색 · tableStyleId · 그림자 · 무늬 · 방사형 그라데이션 · 사용자 정의 도형 · 글 있는 도형의 채움·선 · header:true 표.
- 시험: 새 시나리오 `importpptx_test`(가져온 표 병합 · 칸 선 · 칸 채움 · 빈 도형 · 댓글 앵커 화면 확인) · `import_pptx.py --selftest` 23/23 · 가져오기 설명 6곳(claude-session · editor · home · table-model-design · feature-comparison).
- 검증 도구: `verify.py` full 의 runall 상한 5400 → 7200초(시나리오가 늘어 소요가 5165 → 5400초로 늘어 끊김).
- 검증: engine_regress 34 same · check_parity 같음 · 단위 · 시나리오 · quick 51/51 · full `20261220-015833 128/128`.

## 0.26.9 - 2026-12-19 · 페이지 돌린 떠 있는 그림의 글 비켜 가기 = Word 규칙

- **둘러싸기 상자 `wrapBox(w,h,rot)`**(fe139dd · PG-129 · DP-P162) - 실제 Word 16.0 출력(PDF 그림 행렬 실측) 대조: 그림 자리(posOffset)는 돌리기 전 w×h 상자 기준이라 화면과 같음(90° · 270° 도 0 차이). 다른 곳만 고침 - ① 글이 비켜 가는 영역 = max(Word 레이아웃 상자(45°≤r<135° · 225°≤r<315° 는 h×w), 돌린 외곽)(전에는 외곽만) · `floatOf` · `reserveOf` 가 이것을 쓴다. ② **옆으로 흐름(square) 그림의 단 끝 맞춤** - 둘러싸기 상자를 단 끝에 맞춘다(새 `floatX(o)` · drawObjects 가 left 를 그만큼 옮김 · 전에는 돌리기 전 상자를 단 끝에: 30×15 90° 는 7.5mm 안쪽 · 30° 는 여백 쪽으로 1.74mm 넘침).
- 저장 값(x · y · w · h · rot) 불변 · 0° · 180° · 안 돌린 그림은 전과 같음. DOCX `rot_effect_extent` 위아래 +9525 EMU(3175 배수 올림 · 90° 배수는 0 · rot 없는 그림 XML 불변).
- 남은 차이(이번에 안 함 · PG-196): Word 는 쪽 첫 문단 그림을 위 여백 위로 못 올라가게 내림 · 글-그림 간격 Word 0 대 편집기 3mm · topbottom 에서 앞 문단 줄 밀기.
- 시험: 새 시나리오 `rotwrap2_test`(square 왼쪽/오른쪽 45 · 90 · 135 · 270 · 315° 의 돌린 외곽 끝 = 단 끝 · floatX · 글 겹침 0 · 실행 취소/다시 하기 자리 · 끌기 문턱 아래·끄는 중 튀지 않음 · 놓은 뒤 x · y 는 끈 만큼 · topbottom reserveOf · 인쇄 쪽 사본 자리 같음) · rotwrap ②③④ 기대값(80.78 · 0 · 58.5 / 23 / 43) · 단위 page_rotwrap_check 32.
- 검증: engine_regress 34 same · check_parity 같음 · 단위 · 시나리오 38 · quick 51/51 · full `20261219-215918 128/128`.

## 0.26.8 - 2026-12-19 · 표 맞닿은 변 해소 2단계 - 화면 · PPTX 같은 규칙 · 칸 글 문단 · DOCX effectExtent

- **맞닿은 변 해소**(36316e3 · 1d1a965 · PG-134 ⑤ 2단계 · DP-P161) - 슬라이드 표에서 두 칸이 맞닿은 변의 선을 한 규칙으로 정한다: 칸에 명시한 선 > 표 기본 선(rule · 격자) · 둘 다 명시면 **굵은 쪽**, 굵기가 같으면 **위 · 왼쪽 칸** · 굵기 0 = 선 없음. 편집기는 그 변을 한 칸만 그린다(아래 · 오른 칸의 border-top/left 없음 - 두 겹 · 2px 넘침 없음) · PPTX 는 두 칸 모두에 같은 선(lnR = 이웃 lnL · 0 = noFill). 격자 켠 표 객체에서도 칸 bd 가 격자를 이긴다(전에는 격자가 덮었다). 합친 칸의 바깥 변도 같은 규칙.
- **칸 글 문단**(e9fe694) - PPTX 내보내기에서 칸 글의 줄바꿈(`\n`)이 `a:p` 문단 둘로(전에는 한 문단 안 줄바꿈).
- **DOCX 돌린 떠 있는 그림**(57c81c2 · 9427bad) - `wp:effectExtent` 를 돌린 외곽 상자만큼(전에는 0 이라 45° 근처에서 Word 가 돌리기 전 상자로 글을 흘려 그림이 글을 가렸다) · Word 가 가로세로를 바꿔 잡는 범위(45°≤r<135° · 225°≤r<315°)는 h×w 기준. 안 돌린 그림은 전과 같음.
- **의도한 산출물 변화 8덱**: 세방전지 req-fp · req-mp · req-mrp · weekly / 가정형호스피스 20261015 · 20261016 / SQL 튜닝 ch00 · ch01(맞닿은 변 · 칸 글 문단). 그 밖의 덱은 같음.
- 시험: 새 시나리오 `tableedges_test`(다른 선 → 한 줄 · 굵은 쪽 · 위/왼쪽 · 창 '안쪽' · 합친 칸 바깥 두 겹 없음 · 격자 표 객체 칸 bd · 굵기 0 · PPTX lnR = lnL · noFill · 칸 글 두 문단) · nexaborder 71 · tblborder ④ · docstruct 표 렌더 기대값을 새 규칙으로.
- 검증: engine_regress(허용 8덱 외 same) · check_parity 같음 · 단위 20 · 시나리오 31 · quick 50/51(docstruct 옛 기대값 → 고친 뒤 단독 OK) · full `20261219-191658 127/128(common 간헐 · 시나리오 단계 OK) · regress 허용 8덱만 다름`.

## 0.26.7 - 2026-12-19 · 표 칸 테두리 통일 1단계 - 세 화면 테두리 창 하나

- **테두리 창 하나**(b72404c · PG-134 ⑤ · DR-P51) - 슬라이드 표 칸 · 페이지 표 칸 · 시트 칸이 같은 `NexaColor.openBorder` 를 분리형 '테두리' 단추의 ▾ 로 연다(구성 · 문구 같음): 굵기 pt(0.25 ~ 6) · 모양 실선 / 긴 점선 / 점선 / **없음** · 색(그 화면의 색 묶음 · '기본' = 그 화면의 표 기본 선) · 어디에 8(모두 · 바깥 · 안쪽 · 위 · 아래 · 왼쪽 · 오른쪽 · 지우기). 왼쪽 단추 = 마지막 설정 다시 적용.
  - **'지우기'** = 칸 수준 설정을 없애 표 기본 선으로(이웃의 맞닿은 변도 - `NexaBorder.clearPlan`) · **'없음'** = 선 없음 명시(페이지 "none" · 슬라이드 굵기 0 · 시트는 지우기와 같음).
  - 없어진 UI: 슬라이드 셀 테두리 ▾ 의 옛 항목(칸마다 변 7 · "굵은 선(2px) 위" · "테두리 지우기" · px 굵기 줄) / 페이지 옆 패널 칸 절의 [기본][바깥 굵게][아래 굵게][없음] · 선 모양 고정 칸 · 선 적용 7단추. 속성 탭 날 글 칸은 남김.
- **codec 한 곳** `studio/nexa-border.js`(NexaBorder) - 저장 형식 네 가지(슬라이드 borders · 표 객체 칸 bd · 페이지 border · 시트 bd)는 그대로 두고 기준 꼴(변마다 없음 / `{w:0}` / `{c, w(pt), dash}`)과 오간다. nexa-clip bd* · sheetborder side/enc/clipSide 는 껍데기.
- **시트 얇은 실선 보존** - 0.25 · 0.5 · 1pt 가 0.75 로 바뀌던 것 고침(0.75 만 색 글).
- 렌더 · 내보내기 파일 불변(check_parity 같음 · engine_regress 같음). 설계 = `docs/dev/border-unify-design.md`.
- 시험: 단위 nexaborder 71 · 새 시나리오 `bordercommon_test`(세 화면 같은 순서 - 같은 창 · '없음' 이면 굵기 꺼짐 · 모두 · 지우기 · 없음 · 마지막 설정 · 페이지 범위 유지 · 시트 0.5pt 저장 뒤 유지) · tblborder · tblmergebd · pageui · sheetbd 를 새 창으로.
- 검증: engine_regress 35 same · check_parity 같음 · 단위 · 시나리오 33종 · quick 51/51 · full `20261219-165527 127/128(common 간헐 - 시나리오 단계 · 단독 OK)`.

## 0.26.6 - 2026-12-19 · 슬라이드 표 N×M 합치기 · 칸 범위 붙여넣기 병합

- **슬라이드 표 N×M 병합**(3d1b3d6 · PG-134 ④) - 페이지 표와 같은 조작. 우클릭 처음 화면 = 칸 하나면 '오른쪽 칸과 합치기' · '아래 칸과 합치기', 여러 칸이면 '고른 칸 합치기'(직사각형이 아니면 꺼짐 · 서식 줄 ⊞ 는 알림 "직사각형으로 고른 칸만 합칠 수 있습니다"). '셀 글 편집' · '병합 풀기' 는 칸 › 안으로(처음 화면 14 유지). 합치면 글은 왼쪽 위 칸에 읽는 순서로 모음(페이지 · 워드 · 파워포인트와 같다).
- **칸 범위 붙여넣기 병합** - 복사한 범위 · 밖 HTML 표(colspan/rowspan)의 병합을 붙인 자리에 다시 합침(걸친 옛 병합은 없앰 - 시트와 같다).
- 공용 순수 함수 `nexa-table.js` mergeTargets · mergePlan(반쯤 걸친 옛 병합까지 넓히기 · 띄엄띄엄 거절) · pastePlan(표 늘리기 · 상한 · 한 칸 채우기). 페이지 mergeTargets 도 공용 계산(무작위 3천 표 결과 같음).
- **페이지 표 칸 메뉴도 같은 규칙**(c5c6f3b) - 범위면 '고른 칸 합치기' 하나 · 칸 › 에 '병합 풀기'(슬라이드와 같은 문구 · 자리).
- 시험: 단위 tblcellsplan 39사례 · ctx_menu14 칸 하나/여러 칸 · 새 시나리오 `cellsmerge_test`(슬라이드 ①~⑤ · 페이지 ⑥) · tblmerge · ux7 · ctxover 문구 맞춤.
- 검증: engine_regress 35 same · check_parity 같음 · 단위 · 시나리오 31종 · quick 51/51 · full `20261219-133657 126/127(ctxover 문구 - 고친 뒤 단독 OK)`.

## 0.26.5 - 2026-12-19 · 공용 스타일 남은 차이 정리(PG-012 끝)

- **서식 도구줄 한 규칙**(1647560 · 457590f) - 페이지 · 시트 `#tools` · 슬라이드 `#ftb` 한 줄 · 칸 사이 **2px**(시트 값 - 슬라이드 +1px · 페이지 -2px · 넘침을 늘리지 않게) · 자식 flex none · 선택 상자 3px 4px · 모서리 6. 페이지 `.sep` 도 `.vsep` 과 같은 구분선.
- 슬라이드가 `nexa-side.css` 를 실음(shell → side → 화면) - 변경 탭 묶음 · 칩 · 필터 · 동작 단추 · 출처 배지 · 기록 탭 중복 규칙 지움. `.chg-tg` 2px → 공용 `.chip.sm` · 추가/삭제 배지 색이 슬라이드에도.
- 슬라이드 속성 · 댓글 · 기록 · 변경 패널 = `spanel scroll` · 안쪽 여백 4px 12px 30px(전 40px). 페이지 `#side button.chip` 중복 규칙 지움.
- 새 시나리오 `shellcss2_test`(세 화면 계산 스타일 대조 - 도구줄 · 선택 상자 · 구분선 · 변경 칩 · 배지 · 패널 여백 · 페이지 칩 색) · toolbar_prio 가늠 사례 gap 2.
- 검증: engine_regress 35 same · check_parity 같음 · 단위 · 시나리오 29종 · quick 51/51 · full `20261219-113321 126/126`.

## 0.26.4 - 2026-12-19 · 시트 테두리 후속 - 겹친 변 접기 · 쇄선 읽기

- **겹친 변 접기**(d85c0df · PG-194 후속) - XLSX 가져오기 끝과 HTML 붙여넣기 뒤에 맞닿은 두 칸의 변을 하나로: 같은 값은 위·왼쪽 칸의 b · r 하나 · 다르면 굵은 쪽 · 줄 밖으로 이어지는 병합 변은 남김. JS `sheetborder.js` fold 와 새 파이썬 `sheet_border.py` 가 같은 규칙 · 공용 사례 `tests/sheet_border_fold_cases.json`.
- **Excel HTML 쇄선** - dot-dash · dot-dot-dash · dot-dash-slanted = 대시(hairline 은 가는 실선 그대로).
- **XLSX 가져오기 병합 칸** - 가려진 칸의 bd 를 버리고 왼쪽 위 칸에 바깥 변만(위·왼쪽 = 왼쪽 위 · 아래 = 왼쪽 아래 · 오른쪽 = 오른쪽 위 칸).
- html_grid 기준선 갱신(시트 읽기만 - 겹침 접기) · 새 예제 excel_dashdot. `sheetbd_test` ⑨(Excel 꼴 2×2 붙여넣기 → 접힘 · 1.0pt dot-dash → 대시).
- 검증: engine_regress 35 same · check_parity 같음 · 단위 · 시나리오 26종 · quick 51/51 · full `20261219-093234 126/126`.

## 0.26.3 - 2026-12-19 · 메뉴를 열자마자 End · Home

- **공용 메뉴 End/Home**(9f61695) - 짚은 항목이 없어도 End = 마지막 · Home = 첫 항목(전에는 ↓ 를 먼저 눌러야 했다). 세 화면 오른쪽 메뉴 · 도구줄 ▾ 메뉴 공통.
  - '다음에 짚을 항목' 계산을 순수 함수 `NexaShell.menuStep(n, at, key)` 로 뺌. 꺼진 항목 · 구분선 · 머리는 전처럼 건너뜀(하위 묶음 안도) · ↓ ↑ Enter → ← Esc 는 그대로.
  - 시트는 메뉴가 떠 있으면 End/Home 이 메뉴로 가고 격자 현재 칸은 그대로.
- 새 단위 menukeys(33사례) · `menu14_test` 에 ⑤ End · ⑤b Home · 시트 ⑥b · 슬라이드 표 칸 메뉴 ⑦b.
- 검증: engine_regress 35 same · check_parity 같음 · 단위 20 · 시나리오 26종 · quick 51/51 · full `20261219-073055 126/126`.

## 0.26.2 - 2026-12-19 · 시트 칸 테두리 굵기 · 색 · 선 모양

- **시트 칸 테두리 굵기 · 색 · 선 모양**(44f3192 · PG-194 마지막) - 셀 키 `bd` 의 변이 색 글 또는 `{c, w(pt), dash}`(dash · dot). 1pt 이하 실선은 색 글(옛 문서 그대로) · 형식 = `docs/sheets.md`.
  - **한 변은 소유 칸 한 곳에만** - 그으면 이웃의 맞닿은 변을 지우고 범위 안 칸 사이 변은 위 · 왼쪽 칸의 b · r · 겹치면 굵은 쪽 · 병합 이웃의 변이 긋는 줄 밖으로 이어지면 남김.
  - 그리기는 격자 1px 폭 고정(칸 폭이 바뀌지 않음) - 굵은 실선 = inset 그림자 · 굵은 대시/점선 = 배경 띠 · 가는 대시 = border-style.
  - 공용 `NexaColor.openBorder`(시트 도구줄 테두리 ▾ - 굵기 · 색 · 모양 · 어디에 8 · 견본 · 지우기) · 왼쪽 단추 = 마지막 설정 전부.
  - XLSX thin/medium/thick/dashed/mediumDashed/dotted 양방향 · Excel HTML 붙여넣기 .5/1.0/2.0pt → 0.75/1.5/2.25 · 다른 화면 표 붙여넣기도 굵기 유지(전에는 색만).
  - html_grid 기준선 갱신(옛 bdOfCss 가 0.5pt 를 '없음'으로 읽던 것 고침). 가는 실선만 있는 문서의 XLSX 내부 XML · 가져오기 결과는 전과 같음.
- 새 단위 sheetbd(48) · sheetbdx · 새 시나리오 `sheetbd_test`(▾ 창 · 소유 칸 · 이웃 변 지움 · 그리기 · 칸 폭 · 채움/병합/틀 고정/눈금선/확대 · 복사 → 슬라이드). clip224 PG-160c · g 기대를 변 객체 · 굵기 유지로 맞춤.
- 검증: engine_regress 35 same · check_parity 같음 · 단위 · 시나리오 27종 · quick 51/51 · full `20261219-034901 124/125(editor 의 clip224 기대 - 고침 · 단독 통과)`. 실제 Excel 대조는 개발 세션이 따로.

## 0.26.1 - 2026-12-19 · 오른쪽 클릭 메뉴 처음 화면 14개(세 화면)

- **페이지 표 칸 · 시트 칸 메뉴도 처음 화면 14개 이하**(2c0fcb4 · PG-195 · DR-P29 를 세 화면으로) - 페이지 표 칸 16~17 → 13~14: 묶음은 슬라이드와 같은 고르기 › · 칸 ›(칸 나누기 · 정렬) · 모양 ›(머리글 행 · 채우기 · 테두리 · 행 높이) · 표 ›(옮기기 6 · 표 나누기/합치기 · 표를 글로 · 표 지우기). 시트 칸 18~19 → 12~13: 그림 · 도형 5 · 글 상자 = '넣기 ›'. 문구 · 단축키 · 키보드 동작은 그대로(옮기기만).
- 항목 목록을 순수 함수로(page tableMenuItems · sheet gridMenuItems · slide tableCtxMenu) · 새 단위 ctxmenu14(옛 항목 빠짐 0).
- 새 시나리오 `menu14_test`(세 화면 처음 화면 ≤14 · 묶음 안 항목 동작 + 실행 취소 · 메뉴 키 ↓ End ↑ → ← Esc). 기대 맞춤: sheetx(도형 넣기 = '넣기 ›' 안) · tblsplit ⑩(정렬 = '칸 ›' 안) · ux7 열 띠 끌기의 놓을 자리 표시를 기다려 봄(full 에서 두 번 간헐).
- 검증: engine_regress 35 same · check_parity 같음 · 단위 · 시나리오 23종 · quick 51/51 · full `20261219-014445 122/123(editor 의 ux7 간헐 - 시험 고침 · 단독 통과)`.

## 0.26.0 - 2026-12-18 · 댓글(세 화면 · Office 댓글 주고받기)

- **댓글(MS 식 스레드 댓글)** - 슬라이드 · 페이지 · 시트 세 화면에 '댓글' 탭(옆 패널 다섯째 탭). 공용 `nexa-comments.js` + 화면별 어댑터 · 스레드 = 작성자 · 시각 · 글 · 답글 · 해결. 설계 = `docs/dev/comments-design.md` · DR-P50.
  - 슬라이드: `slide.comments` · 요소 또는 빈 자리에 달기 · 요소 · 빈 자리 우클릭 '새 댓글'. PPTX 최신 댓글(modern comments) 내보내기 · 가져오기(옛 형식도 읽음).
  - 페이지: `doc.comments` + 글 조각 표지 `cm`(겹친 댓글 · 붙여넣기 때 복제 금지 · 지워진 범위는 '위치 없음'). '새 댓글' = Ctrl+Alt+M · 패널 ＋ · 더보기 · 표 칸 메뉴. DOCX comments · commentsExtended · people 주고받기(댓글 없는 DOCX 는 바이트 동일).
  - 시트: 셀 키 `cm`(칸당 스레드 하나 · 보라 표지 · 메모와 함께 오면 메모를 답글로 접음). XLSX 스레드 댓글(threadedComments · persons) 주고받기.
  - 병합(deckmerge · nexa-merge)은 스레드 · 답글 id 단위 · 글 조각 cm 은 글자 단위 · 삭제 대 답글 = 답글이 이김. 변경 원장 '댓글' 종류. 보기 전용 공유 응답에서 댓글 · cm 을 뺀다.
  - 카드를 누르면 그 자리를 보이고 강조 · 지우기는 누구나 · 고치기는 작성자만.
- 옆 패널 탭 줄(세 화면 공용 .nx-tabs): 좁은 패널(240)에서 다섯 탭이 잘리지 않게 - 탭 폭은 내용에 비례(flex auto) · 줄 간격 3px · 여백 10 10 6 · 탭 안 1px 4px.
- 슬라이드 표 칸 우클릭 처음 화면은 14개 그대로(DR-P29) - '새 댓글' 을 넣고 겹치던 '이 요소에 요청 메모' 는 '표 ›' 안에만.
- 개발 커밋: 2fa4023 · 3c4db6f · 75fbccd · fb39c82 · 62be384 · a4cdbe4 · 334340a · ac1fe82 · 0c36ada · 36af37b · 7c6b81e · b1b8bdb · b7139a3 · d612e88 · 19557c5 · acd7cda · 71a26d4 · 51a7632 · 4cda347.
- 새 시나리오 `comments_slide_test` · `comments_page_test` · `comments_sheet_test` · `comments_misc_test`(생성기 `mk_comments.py`) · 단위 comments · cmtpptx · cmtdocx · sheetcmt · cmtxlsx. 기존 시험 기대를 다섯 탭 · 새 여백 · '새 댓글' 메뉴에 맞춤(sheetx · pageui · paneresize · tblsplit · shellrest).
- 검증: engine_regress 33 same · check_parity 같음 · 단위 · 시나리오 22종 · quick · full `20261218-182245 121/122(editor 의 common · ux7 간헐 - 단독 재실행 통과)`. 실제 Office 대조는 개발 세션이 함(PowerPoint · Word · Excel 16.0 - 복구 없이 열림 · 스레드/답글/해결 일치).

## 0.25.249 - 2026-12-18 · 슬라이드 표 칸 채움 투명도

- **표 칸 채움 · 머리 행 채움 투명도**(f8c7e5c · PG-194) - 색 창에 투명도 줄 → `#rrggbbaa` 저장. 화면 = rgba 반투명(render.js 칸 배경이 strokeCss - 전에는 8자리 값이 검정으로 보였다) · PPTX = 칸 `a:solidFill` + `a:alpha`(불투명 · 6자리 · 테마 토큰은 전과 같은 XML). 0% = 6자리 그대로.
- 투명도가 없는 곳은 색만: 페이지 · 시트 분리형 왼쪽 단추(마지막 색이 8자리면 base6) · DOCX 음영 · 글자색(8자리면 통째로 빠지던 것 → 색만) · XLSX 칸 색(rgb6).
- check_parity 에 칸 채움 #RRGGBBAA 사례 · export_pptx --selftest 칸 alpha.
- 새 시나리오 `cellalpha_test`(머리 행 · 본문 칸 50% · 왼쪽 단추 재적용 · 0% = 6자리 · 시트 배경 = 6자리).
- 검증: engine_regress 33 same · check_parity 같음 · 단위(tableobj · clippaste 포함) · 시나리오 · quick · full `20261218-141825 117/117`. 실제 PowerPoint 대조(compare.py)는 하지 않음.

## 0.25.248 - 2026-12-18 · 시트 · 슬라이드 도구줄도 넘침 우선순위

- **시트 도구줄(#tools) · 슬라이드 서식 줄(#ftb) 넘침 우선순위**(35d804b) - 페이지와 같은 규칙(data-prio · 낮은 것부터 ⋯ · 화면 차례 그대로). 시트: 10 B/I/U/S · 글자색 · 배경 / 9 크기 / 8 글꼴 · 정렬 / 7 표시 형식 · 줄바꿈 / 6 ↶↷ · % · 쉼표 / 5 색 지우기 · 자릿수 · 테두리 · 서식 복사 / 4 병합 · 행열 · 자동 합계 / 3 틀 고정 · 정렬 / 2 눈금선 · 데이터 / 1 셀 스타일 · 찾기. 슬라이드: studio.js `FTB_PRIO`(data-f 열쇠 · 표에 없는 것 3 · 차례 표 = index.html #ftb 주석) - 10 굵게 · 글자색 · 셀 B/I/채우기/글자색 … 1 요청 메모 · 안내 글. 서식 줄을 다시 그릴 때마다 단다.
- 공용 `NexaShell.unpop(n)`(⋯ 창으로 옮긴 요소를 바꾸기 전에 제자리로 - 페이지 unpopMore 대체 · 시트 첫 로드 자리표 교체 다섯 곳) · 구분선은 `.sep` · `.vsep` 둘 다 · 분리형 왼쪽과 ▾ 는 한 덩어리(planOverflow `tie` - a5c9537).
- 줄어드는 단위(안내 글 min-width 0)를 폭 0 으로 재어 안내 글이 남고 서식 단추가 ⋯ 로 가던 것 · 그 수정 뒤 넉넉한데도 메모가 ⋯ 로 가던 것(f8632dd · 3a00989 - 잴 때만 flex-shrink 0 으로 제 폭).
- 시트 ↶↷ 는 prio 6(페이지와 같은 차례 · Ctrl+Z/Y) - 좁은 창에서는 ⋯ 안일 수 있다(sheetundo_ui_test ③ 기대 변경).
- 시나리오 `tbprio_test` 에 시트 ⑨~⑩ · 슬라이드 ⑪~⑮(폭별 · 분리형 함께 · 요소 바꿔 고름 · 글 편집 중).
- 검증: engine_regress 33 same · check_parity 같음 · 단위 · 시나리오 · quick · full `20261218-121018 116/117 · pageui 레일 ⑨ 간헐 - 단독 다시 통과`.

## 0.25.247 - 2026-12-18 · 페이지 도구줄 넘침 우선순위

- **페이지 도구줄 넘침(⋯) 우선순위**(44e20f3) - 단추 · 묶음마다 `data-prio`(10 = 남김 … 1 = 먼저 ⋯), `NexaShell.planOverflow` 가 prio 낮은 것부터 ⋯ 로 보내고 화면 차례는 그대로(자리 표시로 제자리에 돌아옴 · 남는 구분선은 숨김). 폭이 남으면 낮은 prio 단추도 채운다. 시트 · 슬라이드 도구줄(prio 없음)은 전처럼 뒤에서부터.
- 크기 칸이 도구줄 끝으로 가던 것(06b001b - 바꿔 그리기 전에 ⋯ 안의 것을 제자리로) · 양쪽 맞춤 prio 7(왼 · 가운데 · 오른쪽 8).
- 좁은 창(1000px)에서 글자 서식 묶음이 ⋯ 로 가고 글꼴 · 정렬이 남던 것(11156f1 - `#fmtMarks` prio 10).
- 새 단위 `toolbarprio` · 새 시나리오 `tbprio_test`(2600 · 1800 · 1384 · 1000px · 차례 · ⋯ 창 · 시트 그대로).
- 검증: engine_regress 33 same · check_parity 같음 · 단위 · 시나리오 · quick · full `20261218-080551 117/117`.

## 0.25.246 - 2026-12-18 · 남은 크기 칸도 공용(pt) · 0.25.245 새 문구 영어

- **슬라이드 속성 탭 크기 칸 = 공용 크기 칸**(cb8cbad) - 글자 · 차트 · 코드 · 실행계획 · 글머리(하위 크기 = 빈 값 '자동') · 렌더 표 · 표 객체 크기가 서식 줄 · 페이지 · 시트와 같은 칸(숫자 · ▲▼ · 목록 · pt). 저장은 전처럼 px(= pt ÷ 0.75). 여러 요소를 골라 크기가 섞이면 빈 값 + '섞임' - 고르지 않고 나가면 지우지 않는다. 섞이지 않은 칸을 비우면 키를 지운다(기본).
- **시트 셀 서식 창(Ctrl+1) · 속성 칸 크기**도 공용 칸 - 창 안의 Enter 는 값만 반영(창은 [확인]으로 닫음) · 속성 칸 섞임의 빈 값은 적용하지 않음.
- 크기 숫자 칸에 Enter 뒤 초점이 빠질 때 한 번 더 적용되어 실행 취소를 두 번 눌러야 하던 것(00a94c8 - 반영한 값을 기억).
- **영어 사전 약 45개** - 분리형 단추 · 색 창(최근 쓴 색 · 직접 고르기 · #hex · 투명도 = Transparency · 표준 색) · 크기 칸 · 선 모양 · 표 테두리 풍선말. 테마 색 묶음 이름은 작업 공간 테마 정의 글이라 번역하지 않는다. 페이지 · 시트 화면은 전처럼 도움말 · 알림만 번역(data-i18n-scope).
- 새 시나리오 `sizecommon_test`(슬라이드 · 시트 · ?lang=en) · slidemix 는 공용 pt 칸에 맞춤.
- 검증: engine_regress 33 same · check_parity 같음 · 단위 · 시나리오 · quick · full `20261218-060715 116/116`.

## 0.25.245 - 2026-12-18 · 색 · 투명도 · 글꼴 · 크기 지정을 세 편집기 공통으로 · 최근 색 · 선 다시 적용(PPT 방식)

- **분리형 색 단추**(f5545a3) - 왼쪽 = 창 없이 **마지막에 고른 색**을 바로 적용 · ▾ = 공용 색 창. 마지막 색은 종류별(글자 · 형광 · 채움 · 선 · 칸 · 테두리)로 기억하고 세 화면이 같이 쓴다(새로고침 · 다른 화면에서도). 색 창에 `#hex` 칸(틀린 값은 빨간 테두리) · 최근 색 10개 · 채움 · 선 · 테두리는 투명도 줄(0 = 불투명 · `#rrggbbaa` 로 저장 · 실행 취소 한 번).
- **글꼴 · 크기 고르기 공용**(d3ba579) - 크기 칸 = 숫자 입력 · ▲▼ · 목록(pt · 목록에 없는 13pt 도). 슬라이드는 pt → px(11pt = 14.67). 글꼴 역할 키를 heading 으로 통일(페이지 문서에는 전처럼 title 로 저장).
- **슬라이드 그림 투명도 % = 0 이 불투명**(4390050 · 전에는 불투명도로 읽혀 반대) · 슬라이드에서도 선 투명도 칸.
- **선 모양 · 표 테두리도 마지막 설정 다시 적용**(df6a83a) - 슬라이드 선 모양 · 표 칸 테두리 · 페이지 표 '선 적용' · 시트 테두리가 같은 분리형 단추.
- 페이지 크기 숫자 칸에 치고 Enter 하면 고른 글에 붙지 않던 것 → 잡아 둔 범위에 바로 건다(e9792a3 · 새 NexaText `setMarkAt` - 선택 · 초점을 옮기지 않음).
- 이번에 안 한 것: 표 칸 채움 투명도(렌더 변경 필요) · 시트 테두리 색 · 굵기 · 속성 탭 크기 칸 · 영어 문구.
- 새 시나리오 `colorunify_test`(세 화면) · textcolor · sheetfzdraw 는 분리형 단추에 맞춤.
- 검증: engine_regress 33 same · check_parity 같음 · 단위 · 시나리오 · quick · full `20261218-013919 114/116 - 실패 2묶음(editor · pageui)은 분리형 단추 · heading · 선 투명도 칸에 맞지 않던 시험 기대값 4건 → af259f9 로 고친 뒤 shellrest · ux5 · slidedrag · pageui 단독 재실행 통과`.

## 0.25.244 - 2026-12-17 · 옆 패널 탭 · 속성 폼 · 단추 묶음 · 페이지 도구줄을 공용 모양 하나로

- **세 편집기가 같은 모양**(PG-012 나머지 · cc66227 · fc1ff10 · 77f98a7 · 3a0ffad · 1280529) - 화면마다 따로 있던 규칙을 공용 `nexa-shell.css` 로 옮겼다.
  - 옆 패널 탭 줄 = 공용 `.nx-tabs`(슬라이드 오른쪽 패널도 페이지 · 시트와 같은 알약 30px · 고른 탭 굵게 · 배지 #BA1A1A) - 마크업 · 동작 그대로.
  - 속성 폼 `.pp` = 이름 칸 76px · 색 칸 36px(시트는 64 → 76 · 34 → 36 - 입력 칸이 12px 좁아짐) · 메모 칸 · `.two` 공용.
  - 시트 단추 묶음 `.pseg` = 공용 모양(테두리 없음 · 회색 바탕 · 고른 것 검정 바탕 흰 글자 - 전에는 테두리 · 흰 바탕 · 파란 선택).
  - 페이지 도구줄 단추 `.btn` → 공용 `.ib`(테두리 없음 · 높이 30 · 켠 상태 검정) - 슬라이드 서식 줄 · 시트 도구줄과 같다. 도구줄 높이(48)는 그대로라 종이 자리는 안 바뀜. 단추가 조금 넓어져 같은 창에서 ⋯ 메뉴로 들어가는 단추가 하나 늘 수 있다(1384 창 = 🔗 링크).
  - 페이지 · 시트는 `nexa-shell.css` → `nexa-side.css` 순서로 싣는다(공용 → 개별). 변경 탭의 작은 칩 2px 규칙을 지우고 공용 `.chip.sm` 3px 10px(페이지에서 보이던 값).
- 새 시나리오 `shellrest_test`(8ee9376 - 세 화면 계산 스타일 비교) · shell_css_test 시트 폼 기대값.
- 검증: engine_regress 33 same · check_parity 같음 · 단위 · 시나리오 · quick · full `20261217-234245 116/116 · quick 46/46 · regress same 33 · 시나리오 9개 OK`.

## 0.25.243 - 2026-12-17 · HTML 표 병합 읽기를 브라우저 규칙 하나로

- **붙여넣은 HTML 표의 colspan · rowspan 을 네 읽기(슬라이드 표 · 페이지 본문 · 페이지 표 칸 · 시트)가 같은 규칙으로**(PG-185 ③ · 0563bee) - 공용 낮은 층 `nexa-htmlgrid.js` 새 `spanAttrs(colspan, rowspan, r, n)` 하나를 넷이 쓴다(htmlGrid 의 `from` · `clip` 옵션은 없앰). 바뀌는 것 셋:
  - `colspan="3px"` = 3칸(브라우저와 같음 - 전에 슬라이드는 1칸)
  - 표 끝을 넘는 rowspan 은 **표 끝에서 자름**(전에 슬라이드 · 시트는 넘는 만큼 빈 행이 늘었다)
  - `rowspan="0"` = 표 끝까지(전에 넷 다 1)
- 모형 크기 상한(슬라이드 200 · 500 · 페이지 칸 50 · 200 · 페이지 본문 20열)은 화면마다 그대로. 렌더 규칙은 안 바뀜(check_parity 같음). html_grid 기준선 18 예제 중 바뀐 것은 web_spans_edge 하나(의도대로).
- 새 시나리오 `htmlspan_test`(23a7408 - 같은 표를 네 화면에 붙여 넣어 병합 · 행 수 · 실행 취소를 판정 · rowspan 0 포함).
- 검증: engine_regress 33 same · check_parity 같음 · 단위 · 클립 시나리오 · quick · full `20261217-212910 116/116 · quick 46/46 · regress same 33 · 클립 시나리오 8개 OK`.

## 0.25.242 - 2026-12-17 · 패널 손잡이 자리를 워드 기준 한 규칙으로

- **슬라이드 썸네일 목록의 스크롤바가 손잡이 바깥(오른쪽)에 있던 것을 페이지와 같게**(사용자 요청 · 5031d8f) - 전에는 `#left` 자체가 스크롤하고 손잡이 `#railSplit` 이 그 안에 있어 스크롤바가 손잡이 오른쪽에 그려지고, 손잡이가 스크롤과 같이 움직여 첫 화면 높이만 덮었다. 이제 `#left` = 스크롤하지 않는 바깥 상자 · 안쪽 새 `#railScroll` 이 스크롤 · 손잡이는 `#left` 의 직접 자식 → **[썸네일 | 스크롤바][손잡이][편집 영역]**. 오른쪽 패널은 거울상 [편집 영역][손잡이][탭 · 내용].
- **공용 규칙**(nexa-shell.css `--nx-split-w: 6px` · `.nx-pane` · `.nx-pane-r` / `.nx-pane-l`) - 패널이 손잡이 폭만큼 안쪽 여백으로 자리를 비우고 손잡이는 편집 영역 쪽 경계에 붙는다. 편집 영역 쪽 테두리가 있는 패널(페이지 #rail · #side · 시트 #side)은 두께만 `--nx-pane-bw` 로 선언 - 손잡이가 테두리를 덮어 바깥 끝 = 편집 영역 시작(세 화면 같은 자리 ±0.5). `NexaSide.resizer` 가 붙일 때 `placeSplit`(nexa-side.js · `paneMath.edge`)이 손잡이를 패널 직접 자식으로 옮기고 class 를 준다(패널이 스스로 스크롤하면 console 경고). 화면마다 따로 있던 #railSplit · #rightSplit · #sideSplit 자리 CSS 는 지움 - 슬라이드 · 페이지 · 시트가 같은 꼴 · 같은 자리.
- 보이는 변화: 슬라이드 레일 손잡이 5 → 6px · 페이지 · 시트 손잡이가 패널 경계를 걸치지 않고 안쪽 6px · 목록 · 패널 내용이 6px 좁아짐(패널 폭은 그대로).
- 새 시나리오 `splitplace_test`(925bf05 - 1200×520 창 · 12장 덱 · 세 화면 rect 판정 · 스크롤바를 잡을 수 있음 · 끝까지 내려도 손잡이 그대로 · PageDown · 썸네일 메뉴 · 접기) · imgload_test 는 `#railScroll` 을 스크롤 · pane_resize_check 6절.
- 검증: engine_regress 33 same · check_parity 같음 · 단위 · 시나리오 · quick · full `20261217-111415 115/116(editor: shell_css 고정값 → 360ff1d 로 고침 · common 단독 OK) + 1px 판 묶음 editor · pageui · paneresize 통과 · quick 46/46 · regress same 33`.

## 0.25.241 - 2026-12-17 · 이미지로 복사 - 찍기 실패를 흰 그림 대신 오류로

- **찍을 것이 없으면 서버가 422 + 까닭을 돌려준다**(PG-189 남은 것 · 693c8ef) - 전에는 없는 쪽 · 없는 장 · 쪽 사본 실패 · 슬라이드 그리기 실패 때 흰 그림이 200 으로 와서 클립보드에 흰 그림이 들어갔다. 이제 화면(page.js `shotMark` · slide.html `fail()`)이 흰 판 + 왼쪽 위 1px 칸 셋에 약속된 색 표식을 그리고, 서버(`/api/clip-png`)가 스크린샷 PNG 첫 줄을 풀어(PIL 없이 · 새 `studio/shotmark.py`) 표식이 있으면 422 '100쪽이 없습니다(전체 N쪽)' · '쪽 사본을 만들지 못했습니다' · 'N장이 없습니다(전체 M장)' · '슬라이드를 그리지 못했습니다'. 미리보기 알림 = '이미지를 만들지 못했습니다 - <까닭>' · 클립보드에 그림 없음. Chrome 은 한 번만(시간 그대로).
- 실측(실제 헤드리스 Chrome · 사용자 작업 공간 사본): 표식 색이 허용 오차(±4) 안에서 읽힘 · 정상 슬라이드 24장 · 쪽 4개 오탐 없음(PNG 바이트 수까지 전과 같음).
- 새 단위 `shotmark_check.py`(run_all shotmark) · `preview_shot_check` 422 사례 · shot_test ⑩d(7b7cea2 - 실제 서버 422 · 알림).
- 검증: engine_regress 33 same · check_parity 같음 · 단위 · clip 시나리오 · quick · full `full 20261217-064607 116/116 · quick 46/46 · regress same 33 · 시나리오 10개 OK`.

## 0.25.240 - 2026-12-17 · 슬라이드 표 합친 칸 바깥 변 · 격자 켠 표 객체의 예전 테두리 항목

- **PPTX 의 합친 칸 바깥 변을 화면과 같게**(PG-191 · 746572e) - 합친 영역마다 원점(왼쪽 위) 칸의 네 변 값(선 종류 포함 · 없으면 기본)을 그 변에 닿은 바닥 칸들(lnT 첫 행 · lnB 끝 행 · lnL 첫 열 · lnR 끝 열)에 쓴다(`export_pptx.table_merge_edges`). 덮인 칸의 자기 테두리는 바깥 변에서 무시 · 안쪽 변은 옛 XML 그대로 · 머리 행에서 본문으로 걸친 세로 병합은 아래 선 없음(화면과 같게). render.js 는 그대로(화면이 기준). check_parity 고정 예제에 재현 표 · 격자 켠 표 객체 span 추가.
- **격자(gridLines)를 켠 표 객체에서 ▢▾ 아래 예전 항목이 보인다**(PG-192 · 1c821d1) - 모든 변 · 위 · … · 굵은 선(2px) 위도 '선 적용'과 같은 길(`cellBorderApply`)로: 격자 켜짐 = 덧씌우기 borders · 꺼짐 = 칸 bd · 렌더 표 = borders(값 · 자리는 전과 같음). '테두리 지우기'는 표 객체에서 칸 bd 와 덧씌우기 둘 다 지운다. 합친 칸은 왼쪽 위 칸 하나에만 · 렌더 표의 줄 전체 항목([null, c, …])은 더 이상 안 지움(전에는 0행을 고르면 지워지던 결함).
- 새 시나리오 `tblmergebd_test`(2af28f0 - 격자 켠 표 객체 '모든 변' · 지우기 두 자리 · 실행 취소 · PPTX hMerge 칸 lnR 빨강 28575 · lnB ECE8E8 · 2×2 합친 칸 네 변 dash).
- 검증: engine_regress 33 same(사용자 작업 공간 덱 바뀜 없음) · check_parity 같음 · 단위 · 표 시나리오 · pageui · quick · full `20261217-045813 실패 0 · 115/115`.

## 0.25.239 - 2026-12-17 · 슬라이드 표 칸 나누기 · 열 기준 정렬

- **슬라이드 표 칸 나누기 N×M**(PG-134 ④ · bc8efb1 · 7986657) - 셀 서식 줄 ⊟ · 오른쪽 클릭 '칸 ›' 묶음 '칸 나누기…' = 열 수 × 행 수(기본 2×1 · 합친 칸이면 그 크기 = 병합 풀기 · 1~10). 렌더 표 · 표 객체 둘 다 · 계산은 페이지 표와 같은 공용(`NexaTable.gridBoxes` · `splitCell`). 가른 열 너비 · 행 높이는 조각 수만큼 고르게(표 크기 그대로) · 글은 첫 조각에 · 다른 조각은 원래 칸 서식(채움 · 글 서식 · 테두리)을 복제 · 같은 행 · 열의 다른 칸은 합쳐져 모양 그대로. 한도 20열 · 60행(넘으면 알림만). 칸 하나(또는 합친 칸 하나)를 골랐을 때만 켜짐.
- **렌더 표 머리 행을 아래로 나누면 표 객체로 바뀐다** - 렌더 표는 첫 행만 머리라 새 행을 머리로 적을 수 없음 · 알림 한 문장 '머리 행을 나누려고 표 객체로 바꾸고 칸을 N열 × M행으로 나눴습니다'(e936040 - 전에는 나누기 알림이 바뀜 알림을 덮었다).
- **열 기준 행 정렬** - 셀 서식 줄 ▲ ▼ · 오른쪽 클릭 '칸 ›' 묶음 '이 열로 정렬 - 오름차순 / 내림차순'(DR-P29 처음 화면 ≤14 를 지키려고 묶음 안에 · b918d88 · DP-P140)(공용 `NexaTable.sortRows` - 페이지 표와 같은 규칙: 머리 행 그대로 · 숫자는 수로 · 빈 칸은 끝). 행 높이 · 칸 채움 · 행 번호로 적은 테두리가 행을 따라간다 · 이미 그 차례면 '이미 그 차례입니다'(기록 없음) · 실행 취소 한 번 · 합친 칸이 있는 표는 꺼짐(알림).
- 페이지 표 칸 나누기 · 정렬도 같은 공용 함수를 쓴다(동작 그대로 - pageui 통과).
- 페이지 편집기 표 메뉴는 영어 설정에서도 한국어 그대로(번역 범위 #help · #toast · .nxc-back - PG-172) - '정렬' 묶음에 영어 이름을 따로 달지 않음(한 항목만 영어로 섞이지 않게).
- 새 시나리오 `tblsplit_test`(72aac76 · ①~⑩ - 렌더 표 3×2 · 머리 행 → 표 객체 · 서식 칸 복사 · 합친 칸 풀기 · 20열/60행 한도 · 숫자 열 정렬 · 합친 칸 표 정렬 꺼짐 · PPTX gridSpan/rowSpan · 정렬 결과 · 페이지 메뉴 한국어).
- 검증: engine_regress 33 same · check_parity 같음 · 단위 13묶음 · 표 시나리오 9개 · pageui · quick 46/46 · full `20261217-020944` = 114/115(editor 묶음 ux7_test - 칸 메뉴 처음 화면이 16개로 DR-P29 초과 → b918d88 로 고친 뒤 editor 묶음 · quick `20261217-041547` 통과).

## 0.25.238 - 2026-12-17 · 슬라이드 표 테두리 종류 · 굵기 · 색

- **슬라이드 표 칸 선을 페이지 표처럼 고른다**(PG-134 ④ 첫 조각 · 06da03a · bd0f832 · 5ad6b38 · 9746de8 · c76820a) - 셀 모드 ▢▾ 위에 '선 모양'(굵기 0.5 ~ 6px · 색 · 실선/긴 점선/점선)과 '선 적용'(바깥 · 안쪽 · 모두 · 위 · 아래 · 왼쪽 · 오른쪽 · 지우기 - 페이지 표와 같은 이름 · 순서). 예전 항목(모든 변 · 위 … · 테두리 지우기)은 아래에 그대로.
  - 걸 변 계산은 공용 `NexaTable.cellBoxes` · `borderSides`(페이지 표 setCellBordersX 도 이 함수로 - 옛 식과 무작위 3천 사례 같음). 합친 칸은 왼쪽 위 칸에 걸고 바깥 변은 합친 칸 상자 끝을 따른다. 실행 취소 한 단계.
  - 렌더 표 = `borders` 여섯째 자리 · 격자를 켠 표 객체도 `borders`(격자가 칸 bd 를 덮어서) · 격자를 끈 표 객체 = 칸 `bd` 변 값 셋째 자리.
- **덱 표기**: 칸 선 종류 `"dash"`(긴 점선) · `"dot"`(점선) - 없거나 `solid` · 모르는 값 = 실선(옛 덱 그대로). 렌더 규칙 두 곳(render.js `lineDash` · `cssDash` / common.py `line_dash`) · PPTX `a:prstDash` dash · sysDot(점선 없는 덱은 XML 글자 그대로 - regress same 33).
- **클립보드**: 슬라이드 ↔ 페이지 · 시트 칸 복사에서 선 종류가 남는다(nexa-clip slideDash · bdOfSlide · bdBorders · portableOf) - 전에는 점선이 실선으로 바뀌었다(clipgaps10 판정이 뒤집힘 · 의도). 페이지/시트 → PowerPoint 붙여넣기에서도 점선이 점선으로.
- 시험: 새 시나리오 tblborder_test(①~⑩ - 바깥 · 실행 취소 · 안쪽 · 합친 칸 · 격자 켠/끈 표 객체 · 지우기 · PPTX prstDash · 슬라이드 ↔ 페이지 칸 복사 · 색 창 뒤 메뉴 다시 열림 · 영어) · 단위 nexatable · slidecells · nexaclip · clipgaps10 · check_parity 같음 · engine_regress same 33(기준 origin/main ddd5b36) · 표 시나리오 tbl · tbledit · tblmerge · slidecells_ui · clipcells_pg · clipx · common · pageui 전부(1487초) · quick 20261217-000023 46/46 · full 20261217-000911.
- 남은 것: 실물 PowerPoint 에서 점선이 화면과 비슷하게 보이는지(결정 대기 · Office 허락) · 합친 칸 오른쪽 · 아래 변을 화면은 왼쪽 위 칸 bd 로, PPTX 는 덮인 칸마다 자기 bd 로 쓰는 차이(TODO) · 격자를 켠 표 객체에서 예전 '모든 변' 항목이 효과 없음(전부터 · TODO).

## 0.25.237 - 2026-12-16 · 패널 크기 조절 공용 컴포넌트 · 쪽 그림 아래 띠

- **세 편집기의 패널 크기 조절 띠를 공용 컴포넌트 하나로**(PG-190 · 사용자 요청 · c4afd0d) - 슬라이드 왼쪽 미리보기 · 오른쪽 · 아래 패널, 페이지 쪽 레일 · 옆 패널, 시트 옆 패널이 `NexaSide.resizer` 하나로 돈다.
  - 끌기 · 두 번 누름 = 처음 폭 · 키보드(손잡이에 초점 → ← → / ↑ ↓ 8px · Shift 32px · Home/End = 최소/최대) · role=separator · aria 값.
  - 가로 패널끼리 서로의 폭을 보고 가운데(편집 영역)를 최소 360px 로 지킨다. 창이 줄면 보이는 폭만 줄이고 기억은 그대로(다시 커지면 되살림).
  - 겉모습은 `nexa-shell.css .nx-split` 한 곳. 기억 키 · 범위 · 기본 폭은 전과 같다.
  - Tab 으로 손잡이에 초점을 준 뒤 슬라이드 개체를 누르고 ← 를 누르면 패널 폭이 바뀌던 것 - 다른 곳을 누르면 손잡이가 초점을 놓는다(477c291). 패널을 접어 손잡이가 숨으면 키를 받지 않는다(숨은 패널을 0 으로 재 최소 폭으로 줄고 저장되던 것).
- **페이지 쪽 그림(이미지로 복사) 맨 아래 2줄에 편집 화면이 비치던 것**(운영 0.25.236 에서 개발 세션이 찾음 · 1b7b675) - 쪽 사본은 쪽보다 1px 낮아(1121.5px) 그 아래로 레일 · 편집 영역이 보였다. 찍기 화면의 쪽 사본 판이 창 전체를 덮는다.
- 시험: 새 단위 paneresize(37) · 새 시나리오 paneresize_test(슬라이드 ①~⑪ · ⑥b Tab 초점 뒤 개체 누름 · ⑥c · ⑩b 접은 뒤 키 / 페이지 ⑫~⑭ / 시트 ⑮ ⑯) · shot_test ⑩b ⑩c(서버 PNG 맨 아래 12줄이 흼) · quick 20261216-221136 46/46 · full 20261216-205206 114/115(실패 = paneresize 단위 - 가짜 DOM 에 getClientRects 가 없어 멈춤 · cd00242 로 고친 뒤 단독 · quick 통과) · regress same 33(기준 70872b2) · pageui 전부(1525초) · sheetx · slidedrag · slideattach · sheetfzdraw · common OK.

## 0.25.236 - 2026-12-16 · 미리보기를 이미지로 복사

- **미리보기 오른쪽 클릭 → 이미지로 복사**(PG-189 · 사용자 요청 · aea2e06 · 1e105a5) - 두 항목 '선명한 이미지로 복사(100%)' · '썸네일 이미지로 복사(보이는 크기)'. 클립보드에 image/png 한 장.
  - 슬라이드: 왼쪽 썸네일 · PowerPoint 렌더 미리보기 칸(#vpPng - 렌더된 PNG 파일). 100% = 1280 × 720 - 서버 헤드리스 Chrome 이 그 장 전체를 찍는다(`/api/clip-png` 의 `whole: true` · 바탕 포함).
  - 페이지: 쪽 미리보기 레일의 오른쪽 메뉴. 100% = 쪽 크기 96dpi(A4 세로 794 × 1123 · 가로 1123 × 794) - 서버가 `page.html?print=1&shot=<쪽>`(인쇄 쪽 사본의 그 쪽만)을 찍는다(`/api/clip-png` 의 `page` · `box`). 고친 내용은 먼저 저장하고 찍는다.
  - 썸네일 = 화면에 보이는 크기로 줄인 그림. 만드는 동안 '이미지를 만드는 중…' · 끝나면 크기 알림 · 실패하면 까닭(Chrome 없음 · 권한 거절 · https 아님).
  - 쪽 번호가 범위 밖이거나 쪽 사본을 만들지 못하면 편집 화면이 찍히던 것 - 흰 판에 까닭 한 줄(c02dd6e · shotBlank).
  - 공용 `NexaClip.shotSize · scalePng · shotCopy · shotItems · SHOT · pagePx · shotFetch`. 시트는 미리보기가 없어 붙이지 않았다 · 시작 페이지 카드 · 보기/발표/인쇄 화면에도 아직 없음.
- 시험: 새 단위 previewshot · 새 시나리오 shot_test(슬라이드 ①~⑦ · 페이지 ①~⑩ · 가로 ⑪ ⑫ · 영어 ⑬ ⑭ - 메뉴 · 크기 · 서버가 찍는 쪽과 화면 그 쪽의 첫 글 · 머리말 · 꼬리말 · 쪽 번호 · 각주 · 개체 수 견줌 · 고친 직후 복사 · 실패 길 · 범위 밖 쪽) · paperclick_pg 오른쪽 여백 누름을 보이는 종이 안으로(Chrome 159 headless 창 폭 1378 - d45906e) · quick 20261216-183656 45/45 · full 20261216-184039 114/114(건너뜀 8 Office) · regress same 33(기준 fe90763) · pageui 전부(1476초).

## 0.25.235 - 2026-12-16 · 돌린 그림 글 비켜 가기 · 틀 고정 칸의 그림 · 나뉜 문단 진동

- **페이지: 돌린 그림을 글이 돌린 뒤 모양대로 비켜 간다**(PG-129 남은 것 · 3994c3b) - 전에는 돌리기 전 상자 기준이라 45° 로 돌린 긴 그림에 글이 겹쳤다. 이제 외접 상자(|w·cos| + |h·sin| · |w·sin| + |h·cos|) 기준 - 옆으로 흐름은 너비 w + 3 + 한쪽으로 넓어진 dx · 위 max(0, y - dy), 위아래 배치는 아래로 dy 만큼 더 비운다. 그림이 그려지는 자리는 그대로 · 0° · 180° 는 전과 같다.
- **시트: 틀 고정한 칸 위의 그림 · 도형이 고정 칸과 같이 고정되고, 스크롤 쪽 그림은 고정 칸 아래로 숨는다**(9ea8ca4) - 그림을 매인 칸의 사분면 층(스크롤 · 행 띠 · 열 띠 · 모서리)에 넣는다. 손잡이 · 도형 글 편집 칸도 그 사분면으로 따라가고 머리글이 맨 위. 끌어 놓으면 놓은 자리의 사분면으로 매인 칸이 정해진다. 틀 고정이 없으면 전과 같다.
- 시트 글자색 · 배경 단추를 페이지 · 슬라이드와 같은 공용 서식 단추로(46f3dba · PG-043 조각) - 모양 · 사용감 그대로(공용 색 창 · 실행 취소 한 단계 · 없음 = 그 색만 지움).
- **페이지: 너비가 다른 단에서 나뉜 문단이 쪽 나눔을 다시 돌릴 때마다 켜졌다 꺼졌다 하던 것**(PG-188 ② · ce1a940) - 조각이 끼워진 문단을 '나뉜 채' 높이로 재서 나눈 뒤엔 안 넘치는 것으로 보고 걷었다가 다시 나눴다. 이제 나뉘지 않은 사본 높이로 넘침을 본다. 긴 2단 문서(zcrlong) 다시 돌리기 passes 4 · changed 3 → passes 2 · changed 0(첫 배치 3 · 0 · 79ms - 전 118 ~ 248ms).
- 시험: 새 단위 pagerotwrap(21) · sheetdrawpane(22) · 새 시나리오 rotwrap(①~⑤ · 고정 덱 zrotwrap - 0 · 45 · 90 · 30 · 180°) · sheetfzdraw(사분면 층 ①~⑧ · 색 단추 ①~⑤) · clipx_run 이 자기 worktree 의 시험을 쓰게(전에는 page-collab 경로 고정 - 다른 worktree 실행이 page-collab 코드로 돌았음) · full 20261216-134950 112/113(paperclick_pg b2 · b4 오른쪽 여백 누름이 #scroll 에 맞음 - 0.25.233 코드(6d9e3a8) · main a1dc4d3 에서도 단독으로 같은 실패 = 이번 변경과 무관한 환경 쪽 · 원인 조사 중) · regress same 33(기준 a1dc4d3) · quick 20261216-134721 45/45 · pageui 전부(1435초).

## 0.25.234 - 2026-12-16 · 쪽 나눔 · 페이지 화면 배율을 반올림 없이

- **통째로 넘친 표 뒤 문단이 쪽 나눔을 다시 돌릴 때마다 1.6px 씩 기어가던 것**(PG-188 ①) - 쪽 나눔이 화면 배율 · mm 환산을 정수로 반올림된 본문 너비(`offsetWidth` - 170mm = 642.52px → 643)로 내서 모든 길이가 0.07% 부풀었고, 2000px 넘게 끌어올리는 밀기는 다시 잰 자리와 1.6px 어긋나 늘 '바뀜'으로 잡혔다. 이제 계산된 너비(소수까지)를 쓴다(쪽 나눔 `layoutW` · 페이지 화면 `edW` - 개체 · 블록의 쪽 자리 · 끌기 환산 · 틈 클릭 · 행 높이 · 열 너비 · 각주 높이 · 눈금이 같은 배율). 쪽 나눔이 다시 돌 때 2번에 조용해진다(전: 4번 상한에서 멈춤).
- 쪽 높이가 0.07%(쪽마다 0.7px 남짓) 정확해져 쪽 끝 줄이 드물게 앞뒤 쪽으로 옮을 수 있다 - 작업 공간 덱 33개 내보내기는 그대로(regress same).
- 시험: colrow101 ⑩(넓은 단 머리 통째 표) 다시 돌리기를 info → 판정(전 passes 4 · changed 1 → 후 passes 2 · changed 0) · pageui 개체 ⑩ 끌어 다른 쪽(첫 수정만 들었을 때 dy 0.6mm 로 걸림 → 보완 뒤 통과) · 배율 50 · 150 · 200% 쪽 나눔이 100% 와 같음(hold/zoomflow info) · full 20261216-112251 110/111(paperclick_pg b2 · b4 오른쪽 여백 누름이 #scroll 에 맞음 - 같은 판 단독 통과 · 앞 두 full 에서도 통과 = 간헐) · regress same 33 · quick 20261216-112027 45/45.

## 0.25.233 - 2026-12-16 · 슬라이드가 늦게 뜰 때도 바로 고르기 · 옛 끌기 코드 정리

- **슬라이드 덱을 연 직후 요소를 눌러도 고르지 못하던 것**(PG-186 - PG-117 과 같은 꼴) - 덱을 그린 뒤 변경 목록(`/api/changes`) · 렌더 그림 목록(`/api/render`)을 받을 때까지 입력을 받지 않았다. 이제 입력을 먼저 받고 그 둘은 나중에 채운다(다시 읽기 · 요청 목록은 전처럼 기다림). 변경 목록이 3초 늦어도 보이자마자 고르기 · 지우기가 먹고, 늦게 온 응답이 지운 것을 되살리지 않는다.
- **슬라이드 옛 끌기 코드를 지웠다**(PG-112 ⑨ · DP-P134) - 고르기 · 끌기 · 크기 조절 · 선 끝점 · 복사 · 붙여넣기는 0.25.185 부터 세 편집기 공용 배선(`NexaObjects.attach`)이 해 왔고, 되돌리는 스위치(localStorage `nexa-objAttach` = '0')와 그 길의 코드를 걷었다. 값이 남은 사용자도 공용 길로 돈다. 옛 길에만 있던 '끄는 중 휠 스크롤 따라가기'는 없어진다(DP-P76 에서 받아들인 차이).
- 시험: 새 slowapi_slide(변경 목록 3초 늦춤 - 고치기 전 FAIL 3 · 고친 뒤 통과) · slideattach ⑤ 를 '스위치 값이 남아도 공용 길'로 · initorder 슬라이드 판정 · quick 20261216-072925 45/45 · full 20261216-073142 110/111(clipnative_ui ①b - 두 호출 순서 조건 '늦게'가 같은 ms 를 못 받는 시험 결함 · 3117c9c 에서 2ms→0ms 로 늘 걸림 · 조건을 '같거나 늦게'로 고친 뒤 단독 통과) · regress same 34.

## 0.25.232 - 2026-12-16 · 너비가 다른 단에서도 긴 표를 행으로 나눔

- **페이지 다단에서 단 너비가 다르면 긴 표를 행으로 나누지 않고 통째로 두던 것**(PG-101 ②) - 표가 놓인 단이 그 구역에서 **가장 좁은 단**이면 같은 너비 단처럼 행 단위로 다음 단 · 다음 쪽으로 이어 그린다(표 너비 = 그 단 너비 · 넓은 단에서는 왼쪽에 붙음 · 머리글 행 되풀이 · 세로 합친 칸은 갈라지지 않음 · ↓ · Tab · 틈 클릭 · 행 추가 그대로). 넓은 단 가운데서 넘치면 전처럼 표째 다음 단으로 옮기고, 거기가 가장 좁은 단이면 거기서부터 나눈다. 넓은 단 머리에서 넘치는 표는 전과 같이 그 단에 통째. 다단 각주 칸이 표 행과 겹치지 않는다.
- 쪽 나눔을 다시 돌릴 때 '바뀜' 판정이 블록 조각의 차례까지 보던 것 - 차례를 보지 않게(`NexaPageFlow.sameBreaks`). 긴 2단 문서(13쪽 · 각주 · 표 12)에서 다시 돌릴 때마다 바뀜 44 → 3(남은 3 과 통째로 넘친 표 뒤 문단이 1.6px 씩 기어가는 것은 전부터 있던 것 - PG-188).
- 슬라이드 init 의 같은 틈(PG-186)은 재현에서 새 결함이 나와 이번 판에서 뺐다(되돌림 df18018).
- 시험: colrow101(31단계 · 너비가 다른 단의 표 - 1:2 · 1:2:1 · 2:1 · 쪽 넘김 · 각주 · 넓은 단 머리 · 첫 행이 안 들어가는 표 · 긴 문서 시간 덤프) 정식 묶음으로 · page_flow_check 97 · pageui 단 너비 ⑥ 기대를 새 규칙으로(2:1:1:1 에서 표가 좁은 단으로 옮겨 나뉨) · 진단 덤프 `host._pgLog`(pass 마다 바뀜으로 잡힌 블록) · smoke.js 쪽 `noReady`.

## 0.25.231 - 2026-12-16 · 시트가 늦게 뜰 때 입력이 안 먹던 것 · 다단 표 옆 틈 클릭

- **시트를 연 직후 칸을 고치거나 수식을 골라도 먹지 않던 것**(PG-117 · PG-114 - 오래된 간헐 실패의 원인) - 시트가 문서를 그린 뒤 요청 목록 · 판 번호(`/api/version`)를 받을 때까지 입력을 받지 않았다. 서버 응답이 늦으면(큰 작업 공간 · 바쁜 서버) 시트가 보여도 몇 초 동안 입력이 사라졌다. 이제 입력을 먼저 받고 그 둘은 나중에 채운다. 세 편집기 · 보기 화면에 준비 끝 표지(`body.dataset.ready`)를 두어 시험이 그것을 기다린다.
- **페이지 다단에서 표 옆 단 사이 틈을 누르면 커서가 문서 뿌리에 놓이던 것**(PG-101) - 그 높이의 표 행을 고른다(그림 등 다른 개체는 그 개체를 고름).
- 너비가 다른 단에서 표를 행으로 나누는 기능(PG-101 ②)은 검증에서 실패해 이번 판에서 뺐다(되돌림 7e04e42 · 그대로 통째로 놓임).
- 시험: 느린 서버 재현(smoke.js `slowApi` - 고르는 API 응답을 늦춤) · 새 slowapi_fmlref · slowapi_sheetbig(3초 늦춤 - 고치기 전 코드에서 실패 · 고친 뒤 통과) · 편집기 화면 이동 뒤 준비 표지 기다림(최대 8초) · init_order_check(initorder) · gap101 표 옆 틈 판정 2.
- 병합: full 검증 전 병합(사용자 지시 2026-12-16 01:35) - 병합 때까지 통과: 단위(initorder · pageflow · pageflowui 등) · quick 45/45 · fmlref · sheetbig · sheetx · live · guardreq · guardedit · sheetpv · shapeed · common · gap101. full 은 이어서 돈다.

## 0.25.230 - 2026-12-15 · 시트 도형 글을 도형 위에서 고치기 · 다단 틈 클릭

- **시트 도형 글을 도형 위에서 바로 고친다**(PG-129) - 도형을 두 번 누르면 도형 자리에 편집 칸이 뜬다(돌린 도형 · 확대에서도 도형과 같은 자리). Enter = 줄바꿈 · Ctrl+Enter · Esc · 밖을 누르기 = 넣기(슬라이드 · 페이지 글 편집과 같은 기준) · 바꾸지 않았으면 저장하지 않고 · 넣은 글은 Ctrl+Z 한 번에 되돌린다. 선 · 화살표는 전처럼 속성 탭.
- **엑셀로 내보낸 돌린 도형(45~134° · 225~314°)이 행 · 열을 넣어도 제자리에서 따라 움직이게**(PG-129) - 절대 자리 대신 칸에 붙는 앵커. 실물 Excel 확인은 따로(대기).
- **페이지 다단 구역에서 단 사이 틈을 누르면 커서가 같은 높이의 옆 단으로 가던 것**(PG-101) - 누른 쪽 단(틈은 가운데로 나눠 가까운 쪽)의 가장 가까운 줄로: 왼쪽 단이면 줄 끝 · 오른쪽 단이면 줄 처음. 단 · 구역 나누기 줄 근처를 누를 때도(검증에서 찾아 고침).
- 시험: 새 shapeed(15단계) · gap101(12단계 + info 3) · xlsxrot · nexa_objects 95 · page_flow_check · sheetx 의 '두 번 누르기 = 속성 탭' 기대를 편집 칸으로.

## 0.25.229 - 2026-12-15 · 엑셀 표 붙이기의 작은 차이 셋

- **엑셀에서 넘친 긴 글이 슬라이드 글 격자에서 병합으로 읽히던 것** - 표로 붙일 때와 같이 병합이 아니라 자리만 차지(PG-185 ①).
- **시트 붙여넣기가 `.a, .b { … }` 같은 쉼표 목록 서식 규칙의 끝 선택자만 읽던 것** - 목록의 선택자마다 적용(PG-185 ②). `td { … }` 처럼 태그에 건 규칙은 Excel 이 문서 기본 글꼴을 적어 모든 칸 서식이 바뀌므로 전처럼 읽지 않는다.
- **엑셀이 글이라고 적은 칸(`x:str` - 일반 서식 칸에 `'0012` 로 친 글)을 시트가 숫자 12 로 바꾸던 것** - 글 그대로(앞의 0 유지). 수식 칸의 `x:str`(글 결과값)은 해당 없음(PG-185 ⑤). 알려진 한계: 요즘 Excel 은 이런 칸을 HTML 에 표시 없이 주므로 HTML 만 오는 길(다른 기기 · 브라우저)에서는 여전히 숫자가 된다 - 같은 PC 에서는 Excel 형식으로 글이 지켜진다(실물 확인).
- 시험: html_grid 124(기준선은 시트 읽기 두 곳만 바뀜 - web_class 의 .hd 칸 서식 · excel_basic 의 '0012 칸 asText) · clip224 에 x:str 단계 · office_live 엑셀 X1b(실물 td 원문 INFO).

## 0.25.228 - 2026-12-15 · 작업 공간 정리 점검이 빨라짐

- **정리·보관 창의 점검(참조 없는 그림 찾기)이 그림이 많은 작업 공간에서 수십 초 걸리던 것** - 그림마다 모든 덱 · 내용 글을 처음부터 훑던 것을 참조 색인 하나로 바꿨다(`tidy._ref_index`). 판정 · 결과는 그대로(그림 1,436개 · 항목 1,737개 작업 공간에서 63.6초 → 1.6초 · 결과 글자 그대로 같음).
- `GET /api/tidy?only=image`(쉼표로 여럿) - 고른 범주만 계산. 없으면 전처럼 전체. 정리하기(POST)는 늘 전체를 다시 본다.
- 시험: 새 tidyfast(옛 구현과 판정 · scan 결과 동등 · 씨앗 12 · 5초 상한) · tidy · enginetidy · clip222 는 그림 목록을 `?only=image` 로 보고 시간 상한을 원래대로(단계 150초 · 묶음 900초 · 실측 852초 → 108초).
- 시험 작업 공간이 쌓이지 않게(시험만) - 화면 시험 고정물이 앞 실행이 남긴 붙여넣기 · 끌어 놓기 그림(`<날짜>-<시각>-*`) · 해시 시험 덱 · 휴지통을 먼저 지우고(꼴은 `editor_ui_test.TEST_MADE` 한 곳 · 첫 실행 1,861개 · 그림 1,449 → 29), slidedrag 가 끝에 zhash 덱을 지운다. `run_all.py` 는 실행 하나로 시험 작업 공간 파일이 200개 넘게 늘면 `주의` 줄(판정 무관).

## 0.25.227 - 2026-12-15 · HTML 표 읽기를 공용 층 하나로(동작 그대로)

- **같은 HTML 표를 읽는 길이 넷이던 것을 공용 낮은 층 하나 위로**(PG-159 · F15 · DR-P49 보강) - 새 `studio/nexa-htmlgrid.js`(칸 자리 · 칸 글 · CSS 색 · 선 · 출처 판정)를 슬라이드 · 페이지 칸 · 페이지 본문 · 시트 붙여넣기와 표 칸 배치(NexaTable.layout)가 같이 쓴다. 화면이 보이는 동작은 바뀌지 않는다(리팩터링). 세 화면(슬라이드 · 페이지 · 시트)이 이 파일을 먼저 싣는다.
- 알려진 차이 하나: 브라우저 DOMParser 가 없거나 던지면 페이지 · 시트 읽기가 오류 대신 빈 결과(브라우저에서는 일어나지 않음).
- 남긴 차이(통일 후보 - 동작이 바뀌어 따로): PG-185.
- 시험: 새 html_grid_check(고정 예제 19 · 기준선 · 낮은 층 검사 120) · 실제 Chrome 시나리오 20개가 기대값을 하나도 바꾸지 않고 통과 · verify full 의 editor 실패 2건은 main 에서도 같음(기대값이 앞선 의도된 변경을 못 따라감 - 따로 고침).

## 0.25.226 - 2026-12-15 · 슬라이드 글 속 `*` 가 기울임으로 읽히던 것 · 화면과 PPTX 의 기울임 판정 맞춤

- **슬라이드 글에 친 `*` · `**` · `[[` 가 서식 표기로 읽히던 것**(PG-183 · DP-P126~129) - 글 편집 · 서식 있는 붙여넣기 · PowerPoint 붙여넣기 · Word 가져오기가 글자 그대로의 표기 글자를 막아 둔다(별 뒤 U+200A · 겹친 표기 글자 사이 U+200B - 보이지 않음). 막는 규칙은 `render.js` `Render.markEsc` · `studio/markup_esc.py` 한 곳.
- **화면과 PPTX 의 기울임 판정이 갈리던 것** - `*강조*입니다` · `가*x*나` 가 화면은 기울임 · PPTX 는 글이었다. 화면을 기준으로 PPTX 도 기울임(낱말 글자 = A-Z a-z 0-9 _). `[[빨강|글]]` 처럼 한글 토큰은 둘 다 글.
- **의도된 PPTX 변화**: 한글이 붙은 `*…*` 와 한글 토큰 `[[…|…]]` 을 쓴 덱. 등록된 작업 공간 8곳 덱 33개 · 1171장은 바뀌지 않음(engine_regress) · starters lecture-course ch00 의 `[[토큰|색 글자]]` 1건이 바뀜(글로).
- 편집 상자를 열 때 막음 글자를 빼고 보여 주고, 손대지 않고 닫으면 덱 글은 그대로(헛저장 없음). `{page}` 줄을 고쳐도 쪽 번호 자리 유지.
- 시험: 새 시나리오 mark183_ui(①~⑤) + chk_mark183(PPTX ①②③⑤ · clip_paste · import_doc ⑥ · check_parity) · 기대값이 의도대로 바뀐 것 = clip_paste_check 기울임 양쪽 U+200B 1건.

## 0.25.225 - 2026-12-15 · 실물 Word 문단 + 표 → 시트에서 문단이 빠지던 것

- **실물 Word 의 '문단 + 표 + 문단' 을 시트에 붙이면 문단이 빠지고 표만 들어가던 것**(W14 · PG-179 · 0122401 · DP-P125) - Word 가 클립보드에 싣는 HTML 머리에도 엑셀 네임스페이스(`xmlns:x="urn:schemas-microsoft-com:office:excel"`)가 있어 시트의 표 읽기가 엑셀 꼴로 보고 표 + 문단 길을 건너뛰었다. ProgId 가 Word.Document 이면 엑셀로 보지 않는다 - Word 표만 붙일 때도 시험이 보던 동작(엑셀 꼴 아님)과 같아진다.
- 시험: clip222 의 가짜 Word HTML 머리를 실물 꼴로(xmlns:x · 조건부 주석 · StartFragment - 전에는 없어 놓쳤다) · 단위 clip_gaps10_check ④(35/35). office_live 경합 보완(PG-184) - 화면 붙이기 · 골라 붙여넣기 뒤에도 확인(서버가 클립보드를 다시 읽는 동안 덮이면 RACE · 197cbec · office_live_race_check 15/15).
- 검증: quick 44/44 · clip222 · clipword · clipxls · sheetx · clip221 · clip219 · clipgaps 통과.

## 0.25.224 - 2026-12-15 · 표 칸 서식 붙이기 · 시트 골라 붙여넣기 네 항목 · 문단 기준 개체 자리 · 칸마다 칸 선 · 메모장 글이 개체로 붙던 것

- **페이지 표 칸에 HTML 표를 붙이면 칸 서식이 빠지던 것**(PG-158 · F14 · aa32f1b · DP-P120) - 굵게 · 기울임 · 밑줄 · 글자색 · 채움 · 맞춤 · 칸 선이 따라온다(같은 문서 칸 범위 복사도). 병합은 만들지 않고 왼쪽 위 칸만 + '표 칸에 붙였습니다 - 바꾸지 못한 것: 병합' · 열 너비는 그대로.
- **시트 골라 붙여넣기에 서식만 · 수식만 · 행/열 바꿈 · 빈 칸 건너뛰기**(PG-165 · F21 · 6d07007 · 26880f6 · DP-P121) - 시트 범위 · Excel 표에서 Ctrl+Alt+V. 행/열 바꿈의 수식은 값 + 알림 · 잘라낸 범위에서는 고를 수 없음 · 실행 취소 한 번([sheets.md](docs/sheets.md)).
- **문단 기준 페이지 개체를 다른 문서에 붙이면 자리가 어긋나던 것**(PG-177 · 0dfa960 · DP-P122) - 본문 위끝에서 같은 높이 · 그 높이를 넘지 않는 마지막 블록에 맨다.
- **칸 선이 화면 사이에서 '가장 많은 색 하나'로 뭉개지던 것**(PG-160 · F16 · c2d9075 · 26880f6 · DP-P123) - 슬라이드 · 페이지 · 시트 · Excel 사이에서 칸마다 · 변마다 선(합계 행 위 굵은 선 등)이 그대로. Excel 의 windowtext 선도 기본 선으로 접힌다(처음 묶음에서 칸마다 선으로 늘던 것을 협업 세션 시험이 잡아 고침).
- **개체를 복사한 뒤 메모장 등에서 같은 글을 복사해 붙여도 개체로 붙던 것**(PG-170 뒤 절반 · 466a034 · DP-P124) - 복사 때 HTML 을 썼는데 붙일 때 HTML 이 없으면 글로 붙인다(세 화면 · 시트 메뉴 붙여넣기도).
- **차트를 그림으로 바꿀 때 브라우저가 답하지 않으면 붙여넣기가 멈추던 것**(nexa-clip svgPng) - 10초 안에 그려지지 않으면 그 차트는 못 가져온 그림으로 세어 '그림 n개는 가져오지 못했습니다' 알림으로 간다.
- 시험: clip222 차트 단계(6a · 6b · 6e · 8b)가 150초를 넘기던 것은 코드가 아니라 쌓인 시험 작업 공간 탓 - /api/tidy 한 번이 77초(그림 1215개 · 덱 134개)이고 단계마다 두 번 부른다. 그 단계만 상한 6분 · 시나리오 30분으로(같은 코드로 3번 실패 · 이전 판 nexa-clip.js 로 되돌려도 같음).
- 알려진 것(다음으로): 슬라이드 글 속 `*` 가 표기로 읽힐 수 있음(toMarkup 막음 · render.js 와 common.py 규칙 차이 - PG-183).
- 시험: 새 시나리오 clip224_ui(PG-158 · PG-165 a~g · PG-177 · PG-160 a~g · PG-170 - 판정 54) · 단위 clip_gaps9_check · clip_gaps10_check(windowtext 포함) · 의도된 변화 clip223 PG-178f(메모장 글 = 글) · clip220 PG-177 판정 · clipface ④c · clipx ⑩i(골라 붙여넣기 항목) · check_parity -W example 모두 같음(렌더 · 내보내기 코드는 이번 판에 바뀌지 않음) · verify quick PASS · 44/44 · clip224 · clip223 · clip222 · clip221 · clip220 · clip219 · clip218 · t2gaps · clipx · clipgaps · clippaste · clipcells_pg · sheetx · slidecells · clipface · clipword · pgword · slideface · clipxls · clipchart_ui · clipnative 통과 · pageui 통과(1340초)

## 0.25.223 - 2026-12-15 · 시트 오른쪽 클릭 붙여넣기 · 슬라이드 글 편집 중 서식 붙이기 · 다른 창 수식 · 페이지 웹 그림 · 본문 표 글

- **시트 오른쪽 클릭 '붙여넣기'가 글만 붙이던 것**(PG-178 · D11 · f2c9acb · DP-P118) - Ctrl+V 와 같은 길(서식 · 병합 · 그림 · 슬라이드 도형). 브라우저가 클립보드 읽기를 막으면 'Ctrl+V 로 붙여넣으세요' · 읽기를 못 하는 브라우저는 글만.
- **슬라이드 글 편집 중 붙여넣기가 서식을 버리던 것**(PG-182 · 42e16b9 · DP-P117) - 페이지 · Word · 웹의 굵게 · 기울임 · 밑줄 · 색 · 링크가 슬라이드 글 표기로 들어온다(표 칸 편집도). Ctrl+Shift+V · 표 · Excel HTML 은 글.
- **다른 창 · 다른 기기에서 시트 범위를 붙이면 수식이 값으로 붙던 것**(PG-181 · a61f40d · DP-P115) - 이 앱이 복사한 HTML 의 수식을 읽어 상대 참조로 되살린다. 절대 참조 · 모르는 함수는 값 + 알림 · Excel 이 만든 HTML 은 전과 같다.
- **페이지에 붙인 웹 HTML 의 그림이 외부 주소로 남던 것**(PG-163 · F19 · 848f393 · 7507569 · DP-P116) - 받아서 작업 공간에 올린다. 못 받은 그림은 주소 그대로 두고 '외부 주소 그대로 둔 그림 n개(오프라인에서는 보이지 않습니다)'. 같은 서버의 다른 작업 공간 그림은 웹 그림이 아니라 전처럼 절대 주소 그대로(처음 묶음에서 이것이 상대 경로로 바뀌던 것을 협업 세션 시험 clip219 ⑦ 이 잡아 고침).
- **페이지 본문 범위 복사의 표 글이 칸 범위 복사와 다르던 것**(PG-170 앞 절반 · F27 · e9d2342 · 7507569 · DP-P119) - 칸 안 여러 문단은 따옴표로 감싼 TSV(시트에 붙이면 한 칸 줄바꿈). 표만 고른 범위는 칸 범위 복사와 글자 그대로 같다(앞뒤 빈 줄 없음).
- 알려진 것(다음으로): 개체를 복사한 뒤 12시간 안에 같은 글만 든 클립보드를 붙이면 개체로 붙음(PG-170 뒤 절반 · 방향 = 복사 때 HTML 을 썼는지 기록).
- 시험: 새 시나리오 clip223_ui(PG-178 a~f · PG-182 · PG-181 · PG-163 받기 · 연결 거절 · 404 · 200 JSON · 영어 · PG-170 a~d - 판정 28 · info 3) · clip221_ui PG-175e 판정으로 · t2gaps_ui T2-7 수식 되살림 판정 · 단위 nexa_clip_check(webPics 같은 서버) · nexa_rich_check(toPlain tsv 양 끝) · verify quick PASS · 44/44 · clip223 · clip222 · clip221 · clip220 · clip219 · clip218 · t2gaps · clipx · clipgaps · clippaste · clipcells_pg · sheetx · slidecells · clipface · clipword · pgword · slideface · clipxls · clipchart_ui · clipnative 통과 · pageui 통과(1338초)

## 0.25.222 - 2026-12-15 · Word 문단 + 표 → 시트 · 슬라이드 차트 → 페이지 · 시트 그림 · 실물 Word 글 + 그림 · 받은 그림 확인

- **Word · 웹에서 문단과 표를 함께 복사해 시트에 붙이면 표 밖 문단이 사라지던 것**(PG-179 · a978de3 · DP-P111) - 위에서 아래로 문단은 첫 열 한 칸 · 표는 그 아래 · 실행 취소 한 번. 표 하나뿐이거나 Excel HTML 은 전과 같다.
- **슬라이드 개체에 표가 여럿이면 시트에서 같은 칸에 덮어쓰던 것**(F22 · 7b2722f · 39a591d · DP-P111) - 표 · 빈 행 하나 · 표 차례로 · 실행 취소 한 번. 서식 없는 표의 칸 값이 따옴표 해석으로 바뀌던 것(표 하나일 때)도 고침 - 칸 값 그대로.
- **슬라이드 차트를 페이지 · 시트에 붙이면 빠지던 것**(F23 일부 · 2092c56 · acfa57f · DP-P112) - 같은 자리 · 크기의 그림으로 붙고, 받는 화면의 결과 알림 뒤에 '차트 1개는 그림으로 붙였습니다'를 따로 알린다(못 가져온 그림 · 끊은 시트 연결 알림도 같은 방식). 붙이지 않으면 그림 파일이 남지 않는다.
- **실물 Word 에서 글 + 그림을 복사하면 슬라이드 · 시트에 글만 붙던 것**(F18 실물 · 4aca146 · DP-P113) - Windows Chrome 은 Word 그림을 data: 그림으로 주고 file:// 주소는 VML 주석 안에만 남겨 0.25.221 의 길을 타지 못했다(개발 세션 office_live W13 에서 찾음). 이제 슬라이드 = 글 상자 + 그림 요소 · 시트 = 칸 글 + 떠 있는 그림.
- **다른 작업 공간 개체의 빠진 그림이 오류 응답째 그림 파일로 저장되던 것**(39a591d · DP-P114 · 협업 세션 시험에서 찾음) - 응답이 실패거나 그림이 아니면 올리지 않고 '그림 n개는 가져오지 못했습니다'로 알린다.
- 슬라이드 글 편집 중 그림만 붙이면 알림 한 줄(PG-180 · 40e5a47) · 슬라이드에서 복사한 글(text/plain · 다른 화면에 붙는 글)에 폭 없는 빈칸이 남지 않음(PG-174 복사 쪽 · 82e3a4e - PPTX 는 그대로) · 영어 화면에서 합친 알림 번역(39a591d).
- 시험: 새 시나리오 clip222_ui(PG-179 · F22(서식 없는 표 · 따옴표 값) · PG-180 · PG-174 · F23 막대 · 선 · 원 그림(비지 않음 · 한글 글꼴 info) · 덧붙임 알림 순서 · 다른 작업 공간 · 빠진 그림 · 영어) · clip221_ui 실물 꼴 Word HTML + 옛 꼴 · 회귀(Word → 페이지 · 웹 data: 그림 · PowerPoint · Excel · 시트 문단 탭) · t2gaps_ui T2-4 · 8a 판정으로 · 의도된 변화 clip220_ui ② · ③c(덧붙임 알림이 따로) · clipx ⑦(차트가 그림으로) · chk_clip219_pptx OK(PPTX XML 변화 없음 · check_parity 같음) · office_live W14(Word 문단 + 표 → 시트) 추가 · P11 SKIP 까닭 · W13 그림 받기 판정(실물은 개발 세션) · 단위 nexa_clip_check(fetchPic) · i18n_check · verify quick PASS · 44/44 · clip222 · clip221 · clip220 · clip219 · clip218 · t2gaps · clipx · clipgaps · clippaste · clipcells_pg · sheetx · slidecells · clipface · clipword · pgword · slideface · clipxls · clipchart_ui · clipnative 통과 · pageui 통과(1307초)

## 0.25.221 - 2026-12-15 · 슬라이드 골라 붙여넣기 '개체로' · Word 글 + 그림 세 화면 · 페이지 개체를 고른 채 글 붙이기 · 붙여넣기 알림 영어

- **슬라이드 Ctrl+Alt+V 에 PowerPoint 도형 '개체로' 항목이 없던 것**(F17 · 209c9f8 · DP-P106) - Ctrl+V 와 같은 판정일 때 '개체로'를 고르면 편집 가능한 요소로 붙는다(서버가 못 바꾸면 그림 · 그림이 없으면 서식 글). 다른 기기로 본 뒤 · 고유 형식을 끈 때 · 화면이 막은 자리에서는 항목이 꺼지고 까닭을 보인다.
- **Word 에서 글과 그림을 함께 복사하면 페이지에서만 그림이 들어오던 것**(F18 · 91f38a9 · 6bc0cd3 · DP-P107) - 슬라이드는 글 상자 + 그림 요소로 차례대로, 시트는 글은 칸에 · 그림은 지금 칸에 떠 있는 그림으로(못 가져온 그림은 수를 알림). 페이지는 전과 같다. Excel HTML 은 전 길. (시트는 처음 묶음에서 nexa-rich.js 를 싣지 않아 동작하지 않았다 - 협업 세션 시험에서 찾아 고침)
- **페이지에서 개체만 고르고 캐럿이 없을 때 글 · HTML 붙여넣기가 아무 일도 하지 않던 것**(F20 · 7107c77 · DP-P108) - 마지막 캐럿 자리(없으면 본문 끝)에 붙이고 알림 한 줄. 그림만 붙이기 · 개체 복사 붙이기는 전과 같다.
- **슬라이드 글 편집 중 고른 글을 복사하면 서식이 빠지고 폭 없는 글자가 섞이던 것**(PG-175 · 91f38a9) - HTML 에 기울임 · 굵게 · 밑줄 · 색을 싣고 U+200B · U+200A 는 글 · HTML 어디에도 싣지 않는다. 페이지 본문에 서식째 · 캔버스에 붙이면 서식 표기로 돌아온다(시트는 글만).
- **PowerPoint 차트만 붙였을 때 페이지 · 시트에서 그림이 된 까닭을 알리지 않던 것**(F13 · 0f0b29b · DP-P109) - '차트는 그림으로 넣었습니다'. **큰 범위 복사에서 형식이 조용히 빠지던 것**(F25 · 0f0b29b · DP-P109) - 상한을 넘어 그림 · PowerPoint 표 · Excel 형식을 빼면 창마다 한 번 알린다.
- **페이지 · 시트가 영어 화면에서도 붙여넣기 알림 · 골라 붙여넣기 창이 한국어이던 것**(PG-172 · 02d9396 · 6bc0cd3 · DP-P110) - 번역 범위에 알림 · 창을 더했다(본문 · 칸 글은 그대로). 링크 주소처럼 사용자 글이 든 알림은 그 글을 번역하지 않는다.
- 알려진 것(다음으로): 슬라이드 글 편집 중 붙여넣기는 글만(서식 표기로 되살리기 - PG-182) · Word 문단 + 표 → 시트에서 표 밖 문단이 사라짐(PG-179 - 0.25.222).
- 시험: 새 시나리오 clip221_ui(F17 a~g · F18 슬라이드 · 시트 · 페이지 · Excel · F20 a~e · PG-175 a~f · F13 · F25 a~c · PG-172 a~i - 판정 55 · info 6) · clip218_ui ②e 는 의도된 변화(영어 까닭)로 · nexa_clip_check(세 화면 스크립트 정적 판정) · i18n_check(whole 패턴 · 조각 번역) · 소스 문구 273개 번역 견줌 변화 0 · office_live P10(F17) · P11(F13) · W13(F18) 단계 추가(실물은 개발 세션) · verify quick PASS · 44/44 · 단위 8종 PASS · clip221_ui · clip220_ui · clipx · clipgaps_ui · clippaste_ui · clip219_ui · clip218_ui · clipcells_pg · sheetx · slidecells_ui · clipface_ui · clipword_ui · pgword_ui · slideface_ui · clipxls_ui · clipchart_ui · clipnative_ui · t2gaps_ui 통과 · pageui 통과(1308초)

## 0.25.220 - 2026-12-15 · 다른 작업 공간의 개체를 원본 그대로 · 화면 사이 개체 이동에 회전 · 묶음 회전 · 글 서식

- **다른 작업 공간에서 복사한 개체가 같은 종류 화면에 손실 길로 붙던 것**(F5 · 030d992 · DP-P104) - 슬라이드 · 페이지 · 시트 모두, 다른 작업 공간에서 복사한 개체를 같은 종류 화면에 붙이면 원본 그대로 붙인다(차트 · 아이콘 · 도형 25종 · 묶음 · 회전 · 표 서식 · 자리 = 원래 자리 +16px). 안에 든 그림은 받아서 이 작업 공간에 올리고(같은 주소는 한 번), 다른 덱을 가리키는 시트 연결 · 차트 연결은 끊고 값만 남긴다(알림 '시트 연결 n개는 끊고 값만 붙였습니다'). 못 가져온 그림은 빼고 알린다('그림 n개는 가져오지 못했습니다') · 자식을 모두 잃은 묶음은 묶음째 뺀다. 글 링크 · 색 토큰은 그대로. 표 칸 일부 붙이기도 같은 길.
- **화면 사이 개체 이동에서 회전 · 묶음 회전 · 도형 글 서식이 사라지던 것**(F6 · 57002d7 · d37b37b · DP-P105) - 공용 모형에 회전(rot)과 글 서식(rich - 페이지 블록 꼴)을 싣는다. 슬라이드 ↔ 페이지 ↔ 시트에서 도형 · 그림 · 글 상자의 각도가 그대로(시트는 도형 · 글 상자만 - 시트 그림은 회전이 없다 · 선 · 화살표는 끝점으로). 회전 · 뒤집힌 묶음은 풀 때 자식의 자리 · 각도에 반영한다. 도형 글 서식(굵게 · 기울임 · 밑줄 · 색 · 크기 · 맞춤 · 웹 링크)은 슬라이드 ↔ 페이지에서 그대로 · 시트는 글만. 슬라이드 글 상자를 페이지에 붙일 때 기울임이 빠지던 것(PG-175 - 개체 길)도 고침. 옮길 수 없는 종류를 뺄 때 알림에 그 종류 이름(예: bracket-l).
- **묶음 밖 선 · 화살표가 든 슬라이드 복사가 통째로 비던 것**(F6 회귀 · 2b764af · 협업 세션 시험에서 찾음) - 맨 위 요소의 좌표 변환(NexaClip.xfPt)이 '변환 없음'을 받지 못해 공용 모형 전체가 실패했다(출시 전에 잡음). 이런 실패가 '아무것도 복사되지 않음'으로 숨지 않게, 복사 처리가 공용 모형과 글을 따로 만들고(공용 모형이 실패해도 글 · 이 화면 붙여넣기는 됨) 실패를 콘솔에 남긴다(84ff5de).
- 알려진 것(다음으로): 새 알림 4개가 영어 화면에서도 한국어(PG-172) · 문단 기준 페이지 개체를 다른 문서에 붙이면 자리가 어긋남(PG-177) · 슬라이드 → 다른 화면 공용 모형 글(text)에 U+200B 가 남음(PG-174).
- 시험: 새 시나리오 clip220_ui(① 다른 작업 공간 차트 · 아이콘 · 30° 도형 · 묶음 · 그림 +16 · 그림 한 번 받고 한 번 올림 ② 시트 연결 끊기 알림 ③ 없는 그림 · 빈 묶음 ④ 페이지 · 시트 다른 작업 공간 ⑤ 칸 일부 ⑥ 30 · 45 · 20° ⑦ 90° 묶음 선 끝점 ⑧ ⑨ ⑩ ⑪ 글 서식 · 링크 · 왕복 ⑫ bracket-l 알림) · clipgaps_ui ①c 는 의도된 변화(원래 자리 +16 · 원본 종류)로 · 단위 nexa_clip_check(xfPt null 포함) · nexa_objects_check · office_live P9 실물(2026-12-15 08:25 · 4974c57) 7/0 - 페이지 30° 도형 → PowerPoint Rotation 30 · 시트 20° → 20 · PowerPoint 30° 도형 + 그림 → 페이지 둘 다 rot 30 · 시트 도형 rot 30 / 그림 회전 없음 · verify quick PASS · 44/44 · runs_test · clip220_ui · clipx · clipgaps_ui · clippaste_ui · clip219_ui · clip218_ui · clipcells_pg · sheetx · slidecells_ui · clipface_ui · clipword_ui · pgword_ui · slideface_ui · clipxls_ui 통과 · pageui 통과(1320초 - xfPt 고치기 전 묶음) · 단위 nexa_clip_check · nexa_clip_ppt_check · nexa_objects_check 90/90 · nexa_rich_check · slide_cells_check · page_render_check PASS

## 0.25.219 - 2026-12-15 · Word · 웹 서식 글이 슬라이드에서 서식째 · 페이지 본문 범위 복사가 공용 클립보드 길로

- **Word · 웹 · 페이지의 서식 있는 글을 슬라이드에 붙이면 서식이 빠지던 것**(F8 · 35b4a67 · DP-P100) - 새 글 상자 하나에 슬라이드 글이 이미 가진 표기로 옮긴다: 굵게 `**` · 기울임 `*` · 밑줄 `__` · 취소선 `~~` · 위/아래 첨자 · 글자색 `[[#색|…]]` · 형광 `[[bg:#색|…]]` · 링크 · 글머리(• ◦ ▪) · 번호 · 확인 목록. 제목 문단은 그 줄 굵게(전부 같은 제목이면 요소 크기 · 굵게) · 맞춤(가운데 · 오른쪽)은 전부 같을 때만 요소에. 옮기지 않는 것(글로만): 들여쓰기 · 문단 채움 · 인용/캡션 모양 · 글꼴 이름 · 글자 크기 · 루비 · 양쪽 맞춤 · 섞인 맞춤 · 글 사이 그림. Ctrl+Shift+V · 골라 붙여넣기 [글로]는 전처럼 서식 없는 글. PPTX 내보내기에도 b · i · u · 색 · 형광이 실린다(render.js · common.py 그대로 - 새 필드 없음).
- **페이지 본문 범위 복사가 공용 클립보드 길을 타지 않던 것**(F4 · 7cecc56 · DP-P101) - 그림만 고르면 그림(PNG)도 같이 올라 Word · PowerPoint · 메신저에 그림으로 붙고, 표 하나만 고르면 PowerPoint 표 형식(Art::Table)이 실려 PowerPoint 에 표로 붙는다. 섞인 범위는 HTML(+ 페이지 블록)로 - 슬라이드에 붙이면 글 상자(서식째) · 표 객체 · 그림 요소로 차례로(같은 작업 공간의 그림은 경로 그대로 · 다른 작업 공간 · 다른 서버의 그림은 받아서 올림). 잘라내기는 PowerPoint 형식을 싣지 않는다.
- **작업 공간 서버를 직접 열면 페이지에서 복사한 그림이 슬라이드에 들어가지 않던 것**(D1 · 1e91797 · DP-P102 · 협업 세션 시험에서 찾음) - 복사할 때 싣는 작업 공간 주소(data-nexa-base)가 `/w/<id>` 없이 연 서버에서 페이지 주소 전체가 되어 같은 작업 공간 그림을 엉뚱한 주소로 받으러 갔다. 작업 공간 뿌리 주소 하나(`NexaClip.baseUrl`)로 맞춤.
- **같은 서버의 다른 작업 공간 페이지에서 복사한 그림이 이 작업 공간의 같은 이름 파일을 가리키던 것**(D2 · 1e91797 · DP-P102) - 페이지끼리 붙일 때 서버(origin)가 아니라 작업 공간 뿌리 주소 전체가 같을 때만 상대 경로를 그대로 쓴다(다르면 그 작업 공간의 절대 주소).
- **까닭 알림이 편집기 알림에 덮이던 것**(PG-173 후속 · 47b61b4 · 1e91797 · DP-P103) - 한 번뿐인 까닭 알림이 기다리는 동안 다른 알림(편집기 토스트 · 짧은 알림)이 뜨면 그 시각부터 다시 1.2초를 잰다. 까닭이 둘이면 차례로(이어 붙이지 않음).
- 알려진 것(다음으로): 슬라이드 글 상자를 페이지 · 시트에 붙이면 기울임이 빠지고(PG-175) · 기울임 표기 앞뒤의 폭 없는 빈칸(U+200B)이 PPTX · 복사한 글 · 페이지 · 시트에 남는다(PG-174).
- 시험: 새 시나리오 clip219_ui(① F8 Ctrl+V 표기 · DOM 서식 · 실행 취소 ② Ctrl+Shift+V · [글로] ③ 메모장 · `<p>` · Excel 한 칸 회귀 ④ 페이지 본문 범위 → 슬라이드(같은 작업 공간 · 직접 연 서버 D1 · 다른 작업 공간 올림) ⑤ F4 그림만 PNG · 표 하나 clip-native · 섞임 · 표 잘라내기 ⑥ U+200B 덤프 ⑦ D2) + chk_clip219_pptx(내보낸 XML b · i · u · 색 · 형광) · check_parity PASS · 단위 nexa_clip_check · nexa_clip_ppt_check(bump · baseUrl) · nexa_rich_check(D2) · slide_cells_check · page_render_check · office_live W11(Word 서식 글 → 슬라이드) · W12(페이지 그림만 → Word) · P5b(페이지 본문 표 하나 → PowerPoint 표 · 그림만 → 그림)(실물은 개발 세션) · clipchart 시험의 가짜 변환이 face= 를 받게 · clipxls_ui · slidecells_ui 는 알림 지연 0 · verify quick PASS · 44/44 · runs_test · clip219_ui · clipx · clippaste_ui · clipgaps_ui · clip218_ui · clipword_ui · pgword_ui · slideface_ui · clipxls_ui · slidecells_ui 통과 · pageui 통과(1325초) · 0.25.218 full = runall 102/104(실패 둘은 시험 쪽 - clipchart 가짜 변환 · 알림 지연이 덮은 판정 - 고침) · 실물 office_live(2026-12-15 07:11 전체 · 07:14 ppt · word 재실행 - 1ae7827) = 모두 FAIL 0: W11 Word 서식 글 → 슬라이드 3/0 · W12 페이지 그림 → Word 2/0 · P5b 페이지 본문 표 → PowerPoint 표 · 그림 → 그림 4/0 · 페이지 · 시트 → PowerPoint 14/0(P6b 포함) · PowerPoint → 페이지 · 시트 4/0 · D9 2/0 · Excel 9묶음 0. 처음 실행의 FAIL 2 는 시험 쪽(P6b 순서 · Word 본문 그림 자리 '/' - cc23403)

## 0.25.218 - 2026-12-15 · 클립보드 P2 1차 - 시트 잘라 붙이기 수식 · 시트 → PowerPoint 표 서식 · 다른 기기 알림 · 골라 붙여넣기 자리

- **시트 잘라 붙이기에서 수식이 따라가지 않던 것**(F7 · f4b086f · DP-P96) - 잘라낸 칸을 가리키던 참조(모든 탭의 수식 · 이름 정의 · 옮긴 칸 자신의 수식)가 옮긴 자리로 따라간다(Excel 과 같다 · `$` 절대 참조도). 옮긴 수식 칸의 다른 참조는 그대로(복사처럼 상대 이동하지 않음). 실행 취소 한 번. 한계: 범위 참조는 범위 전체가 잘라낸 범위 안일 때만 따라감 · 다른 탭으로 잘라 붙이면 따라가지 않음 · 덮인 칸을 가리키던 참조를 #REF! 로 바꾸지 않음 · 열 전체 · 행 전체 참조는 그대로.
- **시트 칸 범위를 PowerPoint 에 붙이면 병합 · 기울임 · 밑줄 · 칸 선이 빠지던 것**(F26 · 1445709 · DP-P97) - 시트가 페이지와 같은 공용 표 모형(spans · i · u · 변마다 선 색)을 싣고, 표 객체가 밑줄(`__…__` 표기 → PowerPoint u="sng")과 칸 선(borders)을 받는다. 덮인 칸의 글은 빈 글.
- **다른 기기에서 편집할 때 PowerPoint 형식 · Excel 수식이 말없이 낮춰 붙던 것**(F10 · F11 · e69312b · DP-P98) - 받기(nomatch 세 번 · platform · PowerPoint HTML 인데 nomatch) · 보내기(gone 세 번 · platform)에서 까닭을 창마다 한 번 알린다(설정으로 끈 것 · 허브 404 는 알리지 않음). Excel 수식 묻기(/api/clip-sheet)는 PowerPoint 와 따로 상태를 센다(404 면 묻기를 끔 · 1.5초를 넘기면 그때마다 짧게 알림).
- **골라 붙여넣기(Ctrl+Alt+V) 자리가 Ctrl+V 와 다르던 것**(F9 · 986c074 · DP-P99) - 페이지 표 칸 안 [표로] = 그 칸부터 글 격자(표 뒤 새 표가 아님) · 글 상자 안 = 창이 뜨고(전에는 안 뜸) [글로] · [그림으로]는 커서 자리 · [표로]는 꺼진 항목과 까닭 · 슬라이드 표 칸을 고른 채 [표로] = 그 칸부터 서식째(칸 없이 표만 골랐으면 새 표). 공용 창이 꺼진 항목과 까닭을 보인다(a.off).
- **까닭 알림이 바로 덮이던 것**(PG-173 · 협업 세션 시험에서 찾음) - 한 번뿐인 까닭 알림은 1.2초 뒤에 띄운다. 대체 길의 결과 알림('그림 1개를 … 넣었습니다')이 먼저 보이고 그 뒤 까닭이 덮는다(세 화면 공용 notice). 시간 넘김처럼 매번 뜨는 짧은 알림은 바로.
- 알려진 것(다음으로): 페이지 · 시트는 영어 화면에서도 골라 붙여넣기 창 · 붙여넣기 알림이 한국어(page.html · sheet.html 번역 범위가 단축키 창뿐 - 이번 변경 전부터 · PG-172).
- 시험: 새 시나리오 clip218_ui(① F7 · 이름 정의 · 다른 탭 수식 · 한계 둘 ② F9 페이지 표 칸 · 글 상자(꺼진 [표로] 까닭) · 슬라이드 칸 고른 채 · ?lang=en ③ F10 · F11 nomatch · platform · 404 · disabled · ok · 시간 넘김 ④ F26 clip-native 표 모형) · 단위 nexa_clip_check · nexa_clip_ppt_check · nexa_table_check · clip_native_check(F26 패키지 XML) · office_live P6b(시트 병합 · 기울임 · 밑줄 · 빨간 아래 선 → PowerPoint 표 - 실물 확인 0.25.219 때 · FAIL 0) · X6 F9 판정 3(실물은 개발 세션) · verify quick 5단계 PASS · 44/44 · clip218_ui · clipx · sheetx · clippaste_ui · clipcells_pg · clipgaps_ui · clipface_ui · clipword_ui 통과 · pageui 통과(1305초)

## 0.25.217 - 2026-12-15 · Excel 한 칸이 슬라이드에 그림으로 · Word 표 머리 굵게가 시트에서 빠지던 것(PG-145 T1 실물)

- **Excel 칸 하나를 슬라이드에 붙이면 그림이 되던 것**(F12 · PG-154) - Excel 은 칸을 복사할 때 칸 그림도 같이 싣고, 한 칸짜리는 표가 아니라서 슬라이드가 그림 파일을 먼저 넣었다. 그림과 글이 같이 오면 글이 먼저인지를 공용 판정 `NexaClip.textOverPic` 이 정한다 - Excel 의 칸 · 한 칸짜리 표 HTML 이면 글 상자. Word 글 + 그림 · PowerPoint 도형(글 없음) · 갈무리 그림(글 없음)은 그대로 그림 길. 페이지 · 시트는 글이 있으면 이미 글이 먼저라 바뀌지 않는다.
- **Word 표를 시트에 붙이면 머리 칸 굵게가 빠지던 것**(PG-171) - Word 는 굵게를 칸(td)이 아니라 칸 안쪽 `<b style='mso-bidi-font-weight:normal'>` 에 싣는데 시트의 HTML 표 읽기는 칸 style 만 봤다(Excel 은 칸 style). 칸 안의 글이 모두 `<b>` · `<strong>` · font-weight 굵게 아래면 굵게로 읽는다(일부만 굵으면 굵게 아님). 채움 · 값 · 병합은 전부터 맞았다.
- 실물 시험(PG-145 T1 ✅): 실물(2026-12-15 04:01~04:04 · 개발 세션 · 운영 658a0bc) = 21 묶음 · 실패 2 - 나머지 묶음 모두 0 FAIL(Excel → 슬라이드 · 페이지 · Ctrl+Alt+V 4 · 슬라이드 · 페이지 → Excel 8 · 잘라내기 2 · PowerPoint → 슬라이드 2 · D9 2 · 슬라이드 · 시트 → Word 7 · Word → 시트 · Word 글 + 그림 → 슬라이드 2 · Word → 슬라이드 3/0 등). 실패 2건이 위의 두 결함.
- 실물로 판정된 것: F9 = 슬라이드 표 객체를 고른 채 [표로] → 새 표 객체(고른 표 칸에 붙지 않음) · 페이지 본문 [표로] = 커서 문단 뒤 표(맞음) · **표 칸 안 [표로] = 그 표 뒤에 새 표 블록**(Ctrl+V 는 칸에 글 격자 - 다름) · **글 상자 안 Ctrl+Alt+V = 창이 뜨지 않음** / D9 = PowerPoint 선 + 글 상자 → 페이지 · 시트 개체 2개(문서 맞음) / W7 = Word 글 상자 복사 HTML 에 v:shape(v:textbox 는 없음)로 그리기 개체가 잡혀 슬라이드에 글이 들어감 / DP-P91 = 페이지 칸 안 두 문단 → Excel 한 칸.
- 시험: nexa_clip_ppt_check F12 textOverPic 2사례 · clipgaps_ui ②d(Word 표 HTML 굵게 = 칸 안쪽 b · span font-weight → parseHtmlTable · 시트에 붙이기 · 일부만 굵으면 굵게 아님) · verify quick 5단계 PASS · 44/44 · clippaste_ui · clipx · sheetx · clipword_ui · clipxls_ui · clipface_ui · clipgaps_ui 통과.

## 0.25.216 - 2026-12-15 · 표 · 글 · PowerPoint 도형이 다른 화면에서 말없이 바뀌던 것(F1 · F2 · F3)

- **다른 화면 · PowerPoint 에서 온 표가 서식 없이 들어가던 것**(F1 · bb60992 · DP-P93) - 슬라이드 · PowerPoint 표를 페이지 · 시트 · 다른 작업 공간 슬라이드에 붙이면 공용 모형의 칸 서식 · 병합 · 열 너비를 받는 쪽이 쓰지 않아 글 격자 · 값 · 렌더 표만 남았다. 받는 쪽이 이미 있는 변환기를 다시 쓴다: 페이지 = 공용 표 HTML → nexa-rich(Word · 웹 표 붙여넣기와 같은 길)로 표 블록 · 시트 = 공용 표 HTML → pasteHtml(Excel · 웹 표와 같은 길) · 다른 작업 공간 슬라이드 = 표 객체. 시트에 표 여러 개가 오면 한 행 띄어 아래로 차례로 · 그림 · 도형과 함께 실행 취소 한 번. PowerPoint 표의 병합 · 세로 맞춤 · 선 색도 공용 모형에 싣는다.
- 시트 회귀 막기(a229e77): 서식 없는 옛 표는 전처럼 글 붙여넣기(붙인 자리 칸 서식을 남김) · 원본에 선 색이 없으면 선을 만들지 않는다.
- **슬라이드에 표와 글이 섞인 HTML 을 붙이면 첫 표만 남던 것**(F2 · 0784813 · DP-P94) - Word · 웹 · 페이지 본문 범위를 붙이면 글 · 표가 말없이 버려졌다. 이제 글 상자 · 표 객체를 원래 차례대로 위에서 아래로 쌓는다(가운데 · 사이 16px · 쪽을 넘치면 위 32px 부터 쌓고 알림만) · 실행 취소 한 번 · 알림에 개수 · 잘린 표 · 빠진 그림 수(한국어 · 영어). 한 칸짜리 표는 글로 · 표 하나뿐이면 전과 같은 길. 슬라이드도 nexa-rich.js 를 읽는다(서버 ENGINE_UI 목록에도 넣음).
- **글 있는 PowerPoint 도형이 페이지 · 시트에서 글로 들어가던 것**(F3 · 13f2a37 · DP-P95) - 그림 + 글이 오면 페이지 · 시트가 도형 길(/api/clip-paste)을 묻지 않았다. 세 화면이 공용 판정 `pptAsk` 를 쓴다: 그림이 있거나 PowerPoint 글이면 묻고, 표식 · 표 든 HTML · Word · Excel 의 보통 글(VML 그리기 개체 없음) · 출처 모를 글만이면 묻지 않는다. 페이지는 본문에서만(표 칸 · 글 상자 안은 전과 같음) · 안 되면 잡아 둔 글 · HTML 로 원래 붙여넣기. 슬라이드는 Word · Excel 글 · 출처 모를 글만(html · png 없음)에서 서버 왕복이 없어졌다(결과는 같음 - 글 상자). 묶음 시험에서 찾은 회귀(페이지에 그림만 붙이면 그림이 빠짐 - pptFirst 가 그림만에도 먼저 받고 대체 길이 그림을 다루지 않음)를 고쳤다: 글이 없으면 pptFirst 를 건너뛰어 원래 그림 받기 길로.
- 알려진 한계: Ctrl+Alt+V [표로]는 첫 표만 · 슬라이드 글 상자는 서식 없는 글(F8 - 굵게 · 색 · 목록은 아직) · 쪽을 넘친 조각은 알림만.
- PG-136 E6 실물 확인 ✅(2026-12-15 · 개발 세션 · 실제 Excel): Excel → 시트 19/0 · 시트 → Excel 12/0 · X3d 1/0 · X3b 2/0 · X3c 2/0.
- 시험: 새 시나리오 clipgaps_ui(① F1 렌더 표 · 표 객체 → 페이지 본문 · 시트 B2 · 다른 작업 공간 슬라이드 + 실행 취소 ② 시트 서식 없는 표 = 칸 서식 남김 · 선 색 없으면 bd 없음 · 표 2개 + 도형 쌓기 ③ F2 글·표·글·표·글 = 5요소 · 실행 취소 · 알림 ko/en · 표 하나 회귀 · 한 칸 표 = 글 · 페이지 본문 범위 → 슬라이드 ④ F3 세 화면 pptAsk 경우별) · 단위 nexa_clip_check(F2 8 · 시트 회귀 2) · nexa_clip_ppt_check(F1 6 · F3 8) · slide_cells_check(F2 5 · F1 2) · office_live 새 P7(만든 PowerPoint: 글 있는 도형 → 페이지 · 시트 = 도형 · 병합 표 → 페이지 colspan · 시트 병합 · 고른 것별 클립보드 형식 info) · W7(Word 글 · 표 · 글 → 슬라이드 3요소 · Word 글 상자 → 슬라이드 + VML info) - 실물은 개발 세션 · verify quick(20261215 · 병합 직후) = 5단계 PASS · 44/44 · clipgaps_ui · clipx · clipcells_pg · sheetx · pgword_ui · clipxls_ui · clipword_ui · clippaste_ui · clippaste_ps · clipnative_ui · clipchart_ui 통과 · pageui 3번(1282 · 1314 · 1315초): 첫 실행에서 페이지 그림만 붙여넣기 회귀를 찾아 고침(6774061) · 뒤 두 번은 그림 · 클립보드 단계 모두 통과, 실행마다 다른 시간 판정 1건씩(새 문서 시트 테마 칸 300ms - 기다림으로 고침 · 실시간 ① 1초 안 반영이 1968ms) = 부하 흔들림으로 봄(이번 변경과 무관한 화면)

## 0.25.215 - 2026-12-15 · 시트 → Excel 글자색이 비슷한 색으로 바뀌던 것(PG-136 E6)

- **시트 셀을 Excel 에 붙이면 글자색이 달라지던 것** - #C00000 이 #FF0000 으로(#1F4E79 → #003366 등). 실제 Excel 실험으로 원인 확정: Excel 은 XML Spreadsheet 형식의 **글자색만** 기본 56색 팔레트의 가까운 색으로 바꿔 읽는다(채움 · 테두리 색은 그대로 · 문서에 팔레트를 실어도 무시 · HTML 과 함께 있으면 늘 XML 을 고름). HTML 은 글자색이 그대로이고, `<html xmlns:x>` 안의 `x:fmla` 로 수식도 간다.
- 고침(842d6df · DP-P92): 범위에 **팔레트 밖 글자색이 있고 모든 수식을 x:fmla 로 바르게 보낼 수 있으면** XML 을 Excel 이 고르지 않는 `NexaSlide XML Spreadsheet` 이름으로 실어 Excel 이 HTML 을 읽게 한다. 절대 참조(`$`) · 표 왼쪽 · 위 밖을 가리키는 수식이 있으면 전처럼 `XML Spreadsheet`(수식은 맞고 글자색만 팔레트 색 = 알려진 한계). 우리 시트끼리(다른 창 · 다른 문서) 붙일 때는 서버가 `NexaSlide XML Spreadsheet` 도 읽어 수식이 그대로 온다.
- 시트 셀 복사 HTML 의 수식 칸에 `x:fmla`(표 왼쪽 위 = A1 기준)가 붙는다.
- 시험 도구: `editor_ui_test.py` 가 인자를 받으면 시험을 시작하지 않고 사용법만 찍고 끝난다(`--help` = 0 · 그 밖 = 2 - 예전에는 인자를 무시하고 전체 UI 시험을 시작했다).
- 시험: clipxls_ui X1(B4 x:fmla) · 새 X2b(팔레트 밖 글자색 → 본문 excel:false · 절대 참조 수식이 끼면 excel 키 없음 · R1C1 =SUM(R2C2:R[-1]C)) · nexa_clip_ppt_check(xlsSend excel 플래그 · xlsFontKeeps 6사례 · xlHtmlFormula 10사례) · office_live X3 판정 갱신(NexaSlide XML Spreadsheet 만) + 새 X3b(팔레트 색만 = XML Spreadsheet · 수식 · 흰 글자) · X3c(절대 참조 + #C00000 = XML 길 · 수식 맞음 · 글자색은 info) · X3d(같은 클립보드를 다른 시트 문서에 = XLSN 에서 수식째) + 가짜 사례(xls_format_ok) · clipx · sheetx · clipxls_ui · clipnativeapi · clipppt · officeclip 통과 · verify quick 20261215-015112 = 5단계 PASS · 44/44. 실제 Excel(개발 세션): Excel → 시트 19/0 · 시트 → Excel 10/1(남은 1 = 이번에 고친 형식 이름 판정).

## 0.25.214 - 2026-12-13 · 페이지 표를 Word 에 붙이면 서식이 빠지던 것

- **페이지 표 → Word** - 칸 범위(칸 여러 개 고르기)로 복사하면 칸 채움 · 선 · 굵게 · 글자색 · 정렬 · 열 너비 · 병합이 빠지고 글만 붙던 것(본문 범위 복사도 일부 빠짐). 칸 범위 · 본문 범위 복사가 **같은 표 HTML 변환기**를 쓰고, 화면 CSS 로 보이던 모양(머리 행 채움 #F0F0F0 · 선 #8A8A8A 0.5pt · 굵은 선 1.5pt · 칸 여백 · 너비 pt · 행 높이)을 인라인 스타일과 `bgcolor` · `width` 속성으로 싣는다(61d9af8 · DP-P90). 한글 글꼴은 `mso-fareast-font-family` 로 같이.
- **페이지 표를 슬라이드에 붙이면 표 전체 글자색이 바뀌던 것** - 칸 하나만 글자색이 있어도 그 색이 표 전체 글자색(style.color)이 되었다. 색 없는 칸도 '기본'으로 세어 가장 많은 쪽을 표 색으로 한다(studio.js addTableObj).
- 실물 확인(2026-12-15 · 개발 세션 · 운영 79b6bb7): 페이지 표 → Word 18/0(칸 범위 · 본문 범위 - 머리 #F0F0F0 굵게 · 칸 채움 · 글자색 · 굵은 아래선 · 선 색 · 뒤 간격 0 · 너비 30:70 · 칸 안 줄바꿈) · 페이지 → Word 7/0. 시험 도구: office_live '통째로 굵은 문단' 판정에서 제목 문단을 뺌(새 Word 제목 스타일은 굵지 않아 '0개' FAIL 이 나던 것 - 제목은 제목 수준 판정이 봄) · `--work` 가 엔진 저장소 안이면 시작 전에 알리고 rc 2(전에는 '격리 서버가 뜨지 않았다(rc 1)'만).
- **칸 안 줄바꿈은 Excel 에서 한 칸으로** - 칸 안 여러 문단(보통 문단 · 맞춤 같음)은 한 문단에 `<br style="mso-data-placement:same-cell">` 로 이어 싣는다(d91c8fb 를 지킴 · DP-P91). Word 에서는 한 칸 안 줄바꿈. 목록 · 제목 · 맞춤이 다른 문단이 섞인 칸은 문단 그대로(Excel 에서 행이 쪼개질 수 있음).
- 알려진 한계: 표의 일부 행만 복사하면 줄무늬 짝홀이 복사한 범위 기준 · Word 표 스타일은 만들지 않음(칸마다 인라인) · 기본 글자 크기 9.75pt 고정.
- 확인: Chrome 이 async Clipboard API 로 다시 쓴 html 을 진짜 붙여넣기(Ctrl+V)로 되읽어도 `bgcolor` · `mso-fareast-font-family` · 1.5pt 선 · colspan · pt 너비 · 글자색이 남는다(헤드리스 - OS 클립보드가 아닌 브라우저 클립보드).
- 시험: 새 시나리오 pgword_ui(① 칸 범위 html 에 선 · 채움 · bgcolor · 너비 · 굵게 · 병합 · 굵은 선 · 정렬 · 색 · 행 높이 · mso-fareast ② 본문 범위 html 의 표 = 칸 범위 것 ③ 본문에 되붙이기 = 같은 표 ④ 칸 안에 붙이기 = 표 속 표 없음 ⑤ NexaClip.htmlTable ⑤b 칸 안 여러 문단 = same-cell br · 섞인 칸 = 문단 그대로 · htmlTable 줄바꿈 · 되붙이기 문단 3개 ⑥ 슬라이드 = 표 객체 · 병합 · 채움 · 그 칸에만 글자색 ⑦ 시트 = 값 · 병합 · 채움 · 굵게) · office_live W6 페이지 표 → Word(칸 범위 · 본문 범위 → Word COM 으로 칸 채움 · 선 · 굵게 · 색 · 정렬 · 문단 뒤 0 · 너비 비 · 병합 - 실물은 개발 세션) · office_live_clip_check 가짜 8사례 PASS · clipcells_pg · clipword_ui · clipx · pagetblmerge 통과 · verify quick 20261214-003040 = 5단계 PASS · 44/44 · pageui 통과(1419초)(낡은 기대 2건 갱신 - ⑫ 표식 정규식 · 큰칸 정확한 문자열 → 칸 글 비교) · office_live W6 합친 칸 = 두 문단 → Word 한 문단 안 줄바꿈 판정 추가.

## 0.25.213 - 2026-12-13 · PowerPoint → 슬라이드 자리 · 표가 그림으로 붙을 때 알림

- **PowerPoint 도형을 슬라이드에 붙이면 자리가 조금 달라지던 것**(P4) - 붙이는 것들이 쪽 안에 다 있어도 그 범위가 쪽보다 32px 이상 크지 않으면(쪽 −32px 를 넘으면) 줄여서 가운데로 옮겼다(실물 4장: 0.997배 · 위로 14px / 1장: 0.956배 · 오른쪽 51px). 쪽 안에 있으면(반올림 오차 0.5px 허용) 줄이지도 옮기지도 않는다 - PowerPoint 끼리 붙일 때처럼 제자리. 쪽을 넘칠 때만 전처럼 16px 여백으로 줄여 가운데로(DP-P88). 페이지 · 시트로 붙이는 길은 그대로.
- **PowerPoint 에서 표를 다른 도형과 같이 복사하면 표가 그림으로 붙던 것**(P3) - PowerPoint 가 이때 표를 그림으로 실어 보낸다(변환기 잘못 아님). 그림은 그대로 넣고 알림에 '표(그림으로 붙음 - 표만 따로 복사하면 표로)'를 띄운다(DP-P89). 표로 되살리기는 다른 클립보드 형식을 실물로 확인한 뒤.
- 붙인 도형 꾸러미에 새 판 도형 + 옛 판 대체(`mc:AlternateContent`)가 있으면 읽을 수 있는 쪽(Choice → Fallback)을 읽는다 - 전에는 조용히 버렸다. 둘 다 못 읽으면 알림에 남긴다.
- 시험: clippaste_ui ④c(쪽에 꽉 찬 도형들 → 자리 · 크기 그대로) · ④d(넘치는 큰 도형 → 줄여 가운데) 추가 · clip_paste_check(그림 이름 '표 n' · 'Table n' → 알림 · 보통 그림은 알림 없음 · AlternateContent 3사례) PASS · verify quick 20261213-225824 = 5단계 PASS · 44/44 · clippaste_ui · clippaste_ps · clipnative_ui 통과.

## 0.25.212 - 2026-12-13 · 시트 실행 취소 · 다시 실행 단추를 도구줄 맨 앞으로

- **시트 ↶ ↷** - 머리줄 오른쪽에 있던 실행 취소 · 다시 실행 단추가 처음엔 꺼진 채 흐리게 있어 눈에 띄지 않던 것(사용자 '시트에 실행 취소 아이콘이 없다'). 도구줄 맨 앞(굵게 앞 · 뒤에 구분선)으로 옮겼다 - 페이지와 같은 자리 · 같은 아이콘. 좁은 창(900px)에서도 보인다.
- 시험: 새 시나리오 sheetundo_ui(① 자리 · 머리줄에 없음 · 처음 꺼짐 ② 값 입력 → 켜짐 · 누르면 되돌리고 다시 실행 ③ 900px 창에서 보임) 통과 · 갈무리 out/status/shots/sheet-undo.png · verify quick 20261213-224634 = 5단계 PASS · 44/44 · sheetx · shell_css · sheetfill · clipkey 와 시트에서 #undoBtn 을 쓰는 시나리오(clipchart_ui · clippaste_ps · clipxls_ui · sheetmergeclip_ui · slidecells_ui · textcolor) 통과.

## 0.25.211 - 2026-12-13 · 골라 붙여넣기 '원본 글꼴 유지'(글꼴 이름 2단계)

- **슬라이드 Ctrl+Alt+V → [원본 글꼴 유지]** - Excel · Word · 웹 · PowerPoint 에서 복사한 표를 붙일 때 칸의 글꼴 이름을 그대로 남긴다(PowerPoint 의 '원본 서식 유지'와 같은 뜻). 표에서 가장 많은 글꼴은 표 전체 글꼴(`style.face`), 그와 다른 칸만 칸 글꼴(`face`). 항목은 붙일 HTML 표에 글꼴 이름이 있을 때만 [표로] 다음에 보인다.
- 보통 붙여넣기(Ctrl+V)는 전처럼 덱 글꼴(DR-P48 그대로). 페이지 · 시트에는 이 항목이 없다. 글꼴 이름 = 칸 글꼴 목록의 첫 이름(serif · sans-serif 같은 CSS 일반 이름 제외).
- 서버 `/api/clip-paste` 가 `face: true` 를 받으면 글 상자 · 도형 · 표 칸에 원본 글꼴 이름을 싣는다(없으면 전과 같은 응답) - 화면의 PowerPoint 도형 붙여넣기에 이 길을 쓰는 것은 후속(결정 대기).
- 시험: 새 시나리오 clipface_ui(① Ctrl+V = face 없음 ② 고르기에 face 가 표로 다음 ③ style.face · 칸 face · 칸 글꼴 표시 ④ 글꼴 없는 웹 표 · 페이지 · 시트 = 항목 없음 ⑤ PPTX 칸 a:latin = 이름 ⑥ 실행 취소 한 번 · 다시 실행) 통과 · verify quick 20261213-223729 = 5단계 PASS · 44/44 · clipx · clipkey · clippaste_ui · slideattach 통과 · 단위(8ed71d0) clip_paste_check · nexa_clip_check · slide_cells_check +25사례.

## 0.25.210 - 2026-12-13 · 슬라이드 글꼴 이름 지정(1단계)

- **요소 · 표 칸에 글꼴 이름** - 지금까지 슬라이드 글꼴은 역할 3개(본문 · 제목 · 고정폭)뿐이었다. 새 필드 `face`(글꼴 이름)를 두어 글자 요소 · 도형 · 글머리 · 표 · 표 객체 칸 · 차트가 이름을 가질 수 있다. 역할 `font` 의 뜻은 그대로이고 이름이 있으면 이름이 이긴다(DP-P87).
- 화면 = `'이름', 세트 본문 글꼴 목록`(그 PC 에 없으면 본문 글꼴로 보이고 속성 탭에 경고) · PPTX = `a:latin` · `a:ea` · `a:cs` 셋 다 그 이름 · 슬라이드 → PowerPoint 복사 꾸러미도 같다. `face` 가 없는 덱은 한 바이트도 바뀌지 않는다(engine_regress 32덱 1000장 · 화면 HTML 139장 같음).
- 편집기: 서식 막대 · 속성 패널의 글꼴 고르기 = 역할 3개 + 이름 목록(시트 · 페이지와 같은 목록). 표 객체는 표 전체(style) · 칸을 고르면 칸 글꼴(렌더 표는 표 객체로 바뀜) · 여러 요소를 고르고 값이 다르면 '섞임' · 서식 복사에 이름 포함 · 실행 취소 한 번.
- 아직 안 함(2단계): 다른 프로그램에서 붙인 글의 글꼴 이름 보존(골라 붙여넣기 '원본 글꼴 유지' - 개발 중).
- 실제 Office 시험(office_live) 기대 갱신: Word 문단 스타일 이름이 '문서 제목' · Title · '제목'이면 기대 = 페이지 제목 · 페이지의 제목 스타일 문단(h1~h3 · title)은 굵은 것으로 친다(0.25.209 의 제목 스타일 반영 뒤 낡은 기대 2건 - 개발 세션 실물 재실행 Word 30/2 의 2건).
- 시험: 새 시나리오 slideface_ui(① 서식 막대 고르기 구성 · 이름 → face ② 역할 → face 지움 ③ 표 객체 style.face ④ 칸 글꼴 · 렌더 표 → 표 객체 ⑤ 속성 패널 · 섞임 ⑥ 서식 복사 ⑦ 실행 취소 한 번 ⑧ 저장 · PPTX XML typeface · 다시 열기) 단독 통과 · clip_native_check(face → typeface 셋) · office_live_clip_check(가짜 3건 추가) PASS · check_parity 글꼴 이름 28건 같음. **full 검증 전 병합**(사용자 지시) - full 20261213-211021 은 진행 중이고, runall 72/104 시점에 실패 1묶음(editor - common_test '위험 창' 덱 탭을 못 찾음 · 열 띠 끌기 drop=0 · 원인 확인 전 · 새 시나리오 덱 zslface 로 탭이 밀린 시험 쪽 의심).

## 0.25.209 - 2026-12-13 · Word 붙여넣기 다듬기

- **Word 사용자 지정 제목 스타일** - Word 가 `<p class=1>` 처럼 이름 없는 클래스와 `mso-style-name:"제목 1"; mso-outline-level:1` 로 보낸 제목 문단이 본문으로 들어가던 것. 스타일 이름이 '문서 제목'(Title)이면 페이지 제목, 그 밖은 개요 수준대로 h1~h3(목록 문단은 제외 · DP-P84).
- **문단 끝으로 끝난 붙여넣기** - 여러 문단을 문단 끝까지 복사해 붙이면 마지막 문단이 커서 뒤 글과 이어지며 자기 속성(번호 · 제목)을 잃던 것. 마지막 문단은 자기 속성을 지키고 커서 뒤 글은 원래 문단으로 남는다(뒤 글이 없으면 빈 문단을 만들지 않는다 · 한 문단만 붙일 때는 그대로 · DP-P85).
- **Word 에서 그림만 복사** - 페이지에 붙이면 떠 있는 개체가 되던 것 → 커서 자리 본문 그림(갈무리 그림을 붙일 때와 같다). 그림과 다른 도형을 같이 붙이면 지금처럼 개체 · 슬라이드 · 시트는 그대로(DP-P86).
- 실제 Office 시험(office_live): 글 속 그림을 Word · 페이지 양쪽에서 같은 표지로 견준다 · 글 속 그림(runs 의 img)도 그림으로 센다 · 빈 문단 안 그림 사례 · Word 목록 종류를 서식 틀(NumberStyle 23 = 글머리)로 읽고 목록 글자를 INFO 로 · 준 파일을 읽는 단계마다 저장 상태를 INFO 로 남기고, 내용 서명(글 · 문단 · 표 · 그림 수)이 처음과 같을 때만 읽기 탓에 바뀐 저장 상태를 되돌린다(다르면 FAIL · Excel · PowerPoint 도).
- 시험: verify quick 20261213-203537 = 5단계 PASS · 44/44 · pageui(1314s) · 시나리오 clipword_ui · clippaste_ps(새 a④ 그림 하나 → 본문 그림 / 그림 + 사각형 → 개체) · proposal_page_ui 통과 · nexa_rich_check 36/36 · nexa_text_check 102사례 · office_live_clip_check(가짜 Word · Excel · PowerPoint 7건 추가) PASS. 기대 갱신: clipword_ui W2(번호 문단 번호 유지 · '갑' 따로 - DP-P85).

## 0.25.208 - 2026-12-13 · 시험 도구 - venv 런처 · Office 시험 뒷정리

- **시험이 venv 런처로 시작하면 실제 python 으로 다시 실행** - `verify.py` · `run_all.py` 가 venv(`.venv\Scripts\python.exe`)로 시작되면 경고 한 줄을 남기고 실제 python 으로 자신을 다시 실행한다(venv 의 패키지는 그대로 본다). 런처를 거치면 시험이 띄운 서버가 두 겹이 되어 '포트 이미 쓰임' · 부모 감시 실패가 났다(DP-P83).
- **Office 실물 시험(office_live) 뒷정리** - 시작 때 클립보드에 있던 형식을 요약에 적고, 끝날 때(실패 · 예외 포함) 클립보드를 비운다 - 남은 PowerPoint 형식에 뒤 시험이 걸리던 것. 붙여넣기 뒤 서버 응답이 끝날 때까지 기다린다(30초 넘으면 '응답 대기 초과') - 부하 때 응답 전 초기값을 '응답 없음'으로 읽던 것(제품 결함 아님).
- 시험: verify quick 20261213-201824(.venv 런처로 시작 → 실제 python 으로 다시 실행 · 요약 맨 위 경고) = 5단계 PASS · 44/44 · realpy 10항 · officeclip 11항(가짜 pywin32) · .venv 로 시작한 srvparent · mergesave · clipnativeapi 통과(전: 실패).

## 0.25.207 - 2026-12-13 · 슬라이드 요소를 PowerPoint 에 붙이면 자리가 밀리던 것

- **슬라이드 → PowerPoint** - 요소를 복사해 PowerPoint 에 붙이면 쪽의 절반(+480pt, +270pt)만큼 밀려 놓이던 것. PowerPoint 는 이 형식을 붙일 때 묶음 머리의 상자를 쪽 가운데에 놓는다 - 머리 상자를 쪽 전체로 적어 원래 자리에 붙는다(실제 PowerPoint 확인: 슬라이드 → PowerPoint 8/0 · 페이지 · 시트 → PowerPoint 10/0).
- 시험 등록(0.25.204 차트 주고받기): 처리기 시험 clipchart · 화면 시나리오 clipchart_ui · 페이지 빈 자리 붙여넣기 paperclick_pg.
- 검증 도구: verify 단계 상한의 이력 중앙값을 통과 기록만으로 - 몇 초 만에 끝난 실패가 섞여 상한이 120초로 떨어지던 것.
- 시험: verify quick 20261213-200943 = 5단계 PASS · run_all 44/44(상한 덮어쓰기 없이 - PG-138 확인) · clipnativeapi · clipnativeh · clipchart(새) 통과 · 시나리오 clipnative_ui · clippaste_ui · clippaste_ps · clipchart_ui(새) · paperclick_pg(새) 통과 · clip_native_check(묶음 머리 상자) · clip_paste_check(왕복 자리) PASS.

## 0.25.206 - 2026-12-13 · 요청 탭을 세 편집기에서 같은 모양으로

- **요청 탭 공통 구성**(사용자 지시) - 슬라이드 · 시트 · 페이지 요청 탭이 같은 순서 · 같은 크기: 제목 줄(제목 + 한 줄 안내) → 대상 줄 → 입력 칸 → [＋ 첨부 | 모아 두기 · 바로 보내기] → 화면 전용 칸 → 세션 안내 → 목록 머리 → 목록. 모양은 `nexa-requests.css` 한 곳에 두고 화면 html 에는 두지 않는다(DP-P82).
- 슬라이드 요청 탭: 제목이 'AI 요청'(세션이 있으면 'Claude 요청' 등 - 시트 · 페이지와 같다) · 대상 줄 '슬라이드 N'(장을 바꾸면 따라 바뀜) · 입력 칸은 서 있고 목록만 스크롤 · ＋ 첨부 단추를 화면 html 로 옮김.
- 그대로 남긴 차이: 슬라이드에는 '전체' 체크가 없다 · 페이지 목록 머리는 '최근 요청 n건' 글 · 시트의 추천 칩.
- 시험: verify quick 20261213-195313 = 5단계 PASS · run_all 44/44 · smoke · pageui(1318s) · 시나리오 shell_css · sheetx · slidereq · reqtab_common(새) 통과 · 갈무리 out/status/shots/reqtab-slide · reqtab-sheet · reqtab-page.png. 기대 갱신: slidereq · smoke_run 제목 'AI 요청'.

## 0.25.205 - 2026-12-13 · 실제 Office 로 확인한 클립보드 결함 고침

- **실제 Office 자동 시험**(`studio/tests/office_live.py` · run_all 밖 · 사람이 허락했을 때만) - 실제 Excel · PowerPoint · Word 에서 복사 → 편집기 붙여넣기, 편집기 복사 → Office 붙여넣기를 한 번에 돌려 결과를 대조한다(DP-P81).
- **Excel → 시트** - 옆 칸으로 넘쳐 보이는 긴 글(`colspan` + `mso-ignore:colspan`)을 병합 칸으로 만들던 것 · 글로 된 칸('2026-03-27' · '1')이 날짜 · 숫자로 바뀌던 것 · 칸 안 줄 끝 빈칸이 빠지던 것 · Excel 기본 형식 `#,##0.00`(Standard)이 `#,##0` 으로 되던 것을 고쳤다. 글 칸은 서버가 이 PC 클립보드의 XML Spreadsheet 에서 `ss:Type="String"` 칸을 읽어 글이 같을 때만 글로 넣는다(`/api/clip-sheet` 응답 `texts`).
- **시트 · 표 객체 → PowerPoint** - 붙인 PowerPoint 표 칸 글자색이 검정으로 나오던 것 - 문단 끝 표식이 서식을 갖지 않아 PowerPoint 가 칸 글꼴을 '섞임'으로 읽었다. 클립보드 꾸러미에서만 맞추고 PPTX 내보내기는 그대로.
- 실제 Office 확인: Excel(준 파일 5시트) → 시트 → Excel 56/0(전 36/20) · 만든 표 19/0 · 페이지 · 시트 → PowerPoint 10/0 · 슬라이드 → PowerPoint 7/1.
- 남은 것: 시트 → Excel 글자색(#C00000 이 #FF0000 으로) · 슬라이드 → PowerPoint 자리 밀림 · PowerPoint 에서 표를 다른 도형과 같이 복사하면 표가 그림으로 · Word 묶음 첫 실행(TODO PG-136).
- 시험: full 20261213-175210(main 코드 + 시나리오) = pycompile · nodecheck · midline · parity PASS · regress 32덱 같음 · run_all 94/101 → 실패 7 다시: editor 는 차트 기대 갱신 뒤 통과 · ledger · sessprof 통과 · clipnativeapi · mergesave · pageui · srvparent 는 venv 런처로 돈 탓(서버 두 겹)이라 pyenv python.exe 직접으로 모두 통과 → 실패 0 · 새 단언 clipxls X8(넘친 글 병합 없음) · X9(글 칸 texts) · X10(Standard 형식) · nexa_table/nexa_clip mso-ignore:colspan · clip_paste xls_formulas texts · clip_native 문단 끝 표식(표 · 도형).

## 0.25.204 - 2026-12-13 · 차트를 PowerPoint 와 주고받기 · 페이지 빈 자리 붙여넣기

- **슬라이드 차트 ↔ PowerPoint 차트(편집 가능)** - 슬라이드 차트를 복사하면 PowerPoint 에 데이터를 고칠 수 있는 차트로 붙는다(차트 부품 + 내장 워크북). PowerPoint 차트를 슬라이드에 붙이면 차트 요소로 - 막대(세로 · 가로 · 누적 · 100%) · 선 · 영역 · 원 · 도넛 · 콤보(보조 축) · 제목 · 범례 · 값 표시 · 계열 색 · 눈금선 · 축 제목 · 숫자 형식. 분산형 등은 그림으로. 페이지 · 시트에는 전처럼 그림으로.
- **고침(사용자 보고) - 페이지 종이의 빈 자리(마지막 문단 아래 · 옆 여백)를 누르면 붙여넣기 · 입력이 먹지 않던 것** - 이제 가장 가까운 문단에 커서가 간다(Word 와 같다).
- 시험: clip_paste_check 차트 꾸러미 · 왕복 11종 · 깨진 꼴 4가지 · nexa_clip_ppt_check · clip_native_check · 실제 PowerPoint 확인(슬라이드 차트 → PowerPoint 차트). · full 20261213-175210 통과(0.25.205 시험 줄) · 시나리오 기대 갱신: clipnative_ui ②·①c(차트도 clip-native 로) · clippaste_ui ①(본문 chart:true) · clippaste_ps 페이지 a① · 시트 b①(본문에 chart 없음).

## 0.25.203 - 2026-12-13 · 페이지 표 칸 범위를 PowerPoint 로 서식째 · 엑셀 붙여넣기 결함 고침(사용자 보고)

- **페이지 표 칸 범위 → PowerPoint 표 서식째** - 페이지 본문 표에서 칸 범위를 복사하면 PowerPoint 표 형식(Art::Table)에 칸 서식(채움 · 굵게 · 기울임 · 글자색 · 크기 · 가로 / 세로 맞춤) · 실제 열 너비 · 행 높이 · 병합이 실린다(전에는 값만 · 칸 120×28 고정 - 0.25.201 의 알려진 한계 · TODO PG-135). 칸 안 글 일부만 굵게처럼 섞인 서식은 싣지 않는다.
- **고침(사용자 보고) - 엑셀에서 붙인 칸 글이 Enter 친 것처럼 갈림** - 엑셀이 HTML 원문에서 긴 글과 줄바꿈(<br>) 뒤를 줄을 나눠 들여 적는 것을 그대로 읽어, 칸 글이 여러 줄로 갈리고 둘째 줄부터 앞에 빈칸이 붙었다. 이제 줄바꿈은 칸 안 줄바꿈(<br>)과 문단 경계에서만 · 원문의 줄바꿈 · 들여쓰기는 빈칸 하나 · 줄 앞뒤 빈칸은 뗌 · 띄어쓰기를 지키는 빈칸(&nbsp;)은 남긴다.
- **고침(사용자 보고) - 시트 안 복사 → 붙여넣기에서 합친 칸이 풀림** - 복사한 범위 안의 병합을 붙인 자리에 다시 합친다(다른 탭에 붙여도). 붙인 자리에 걸친 옛 병합은 지우고, 잘라내기면 원래 자리 병합을 없앤다. 병합이 없는 범위를 붙일 때는 붙인 자리 병합을 건드리지 않는다. 실행 취소 한 번.
- **고침(사용자 보고) - 엑셀의 이름 색을 못 읽음** - 엑셀은 기본 색을 이름(`color:white` · `red`)으로 적는데 #RRGGBB · rgb() 만 읽어 짙은 머리글의 흰 글자가 검게 붙었다. 이제 이름 색도 읽는다(공용 표 · `windowtext` 같은 시스템 색은 색 없음).
- 시험: 시나리오 통과(협업) · 새 시나리오 clipcells_pg · sheetmergeclip_ui(9단계) · clipxls X7(9단계). · full 20261213-175210 통과(0.25.205 시험 줄 - 16:10 의 full 161003 은 runall 도중 끊김).

## 0.25.202 - 2026-12-13 · Word ↔ 페이지 · Excel ↔ 시트 서식째 복사 · 붙여넣기

- **Word → 페이지** - Word(또는 웹)에서 복사해 붙이면 제목(h1~h3 · 제목 · 부제) · 번호 / 글머리 목록(Word 목록 포함) · 굵게 · 기울임 · 밑줄 · 취소선 · 첨자 · 색 · 형광 · 글꼴 · 크기 · 링크 · 맞춤 · 들여쓰기 · 음영 · 표(병합 · 열 너비 · 채움 · 세로 맞춤 · 머리글) · 그림이 페이지 블록으로 들어간다. 커서 자리에서 문단을 나눠 넣는다(전에는 커서 문단 아래). 표 칸 · 글 상자 안에는 문단으로. 실행 취소 한 번.
  - Word 그림(임시 폴더 msohtmlclip)은 서버가 이 PC 클립보드 HTML 에 그 주소가 있을 때만 그 그림 파일을 가져온다(`/api/clip-file`) · 붙여넣은 data: 그림은 작업 공간에 올림 · 웹 주소 그림은 그대로 · 그 밖은 빼고 알림. Word 에서 그림만 복사해도 그림으로 들어간다.
- **페이지 → Word · 페이지** - 본문 · 칸 · 글 상자에서 고른 범위를 복사하면 Word 용 HTML 로 올라가 Word 에 서식째 붙고, 페이지끼리는 블록 그대로(id 만 새로) 붙는다.
- **Excel ↔ 시트** - 셀 범위 복사 HTML 에 열 너비 · 행 높이 · 숫자 형식 · 테두리 · 글꼴 · 계산값(수식 칸 포함)을 실어 Excel 에 서식째 붙는다(숫자 꼴 글은 글로). Excel 에서 붙이면 원래 값 · 숫자 형식 · 테두리 · 글꼴 · 열 너비 · 행 높이가 들어온다.
  - **수식도 같이** - Excel → 시트: 서버가 이 PC 클립보드의 XML Spreadsheet 에서 수식(R1C1)을 읽어 A1 수식으로(`/api/clip-sheet`). 시트 → Excel: 복사(잘라내기 포함)할 때 XML Spreadsheet 를 만들어 서버가 표식 확인 뒤 이 PC 클립보드에 덧붙임(`/api/clip-xls`).
- PowerPoint 에서 표 하나를 복사해 붙여도 표로 받는다(Art::Table · 슬라이드 = 표 객체 · 페이지 · 시트 = 값).
- 조건: 서버 쪽(그림 파일 · 수식 · 고유 형식)은 Windows · 서버 PC 에서 편집할 때만 · 끄기 = `nativeClipboard: false`. HTML 변환(서식 · 표 · 목록)은 어디서나.
- 시험: full 20261213-144758 = 6단계 PASS · run_all 101/101(Office 8 건너뜀) · regress 32덱 같음 · clippaste_ps 18 · clippaste_ui · clipnative_ui · clipword 17 · clipxls 8 · clipx · sheetx · pageui · clipppt 통과.

## 0.25.201 - 2026-12-13 · 페이지 · 시트도 PowerPoint 와 서식째 주고받기

- **PowerPoint → 페이지 · 시트** - PowerPoint 에서 복사한 도형 · 글 상자 · 선 · 표를 페이지 · 시트에 붙이면 그림 한 장이 아니라 개체로 붙는다(페이지 = 떠 있는 개체 + 표는 본문 표 · 시트 = 도형 + 표는 셀 값). 못 바꾸면 전처럼 그림.
- **페이지 · 시트 → PowerPoint** - 페이지 개체 · 시트 도형을 복사하면 PowerPoint 도형 형식을, 시트 셀 범위 · 페이지 표 칸 범위를 복사하면 PowerPoint 표 형식(칸 서식)을 이 PC 클립보드에 덧붙여 PowerPoint 에서 그냥 Ctrl+V 로 서식째 붙는다(잘라내기는 제외).
- 세 화면이 같은 공용 길(nexa-clip.js)을 쓴다. 페이지 · 시트에 없는 꼴은 근사: 꺾은선 → 선 조각 · 페이지 · 시트에 없는 기본 도형 → 사각형 · 글의 서식 표기는 벗김.
- 알려진 한계: 페이지 표 칸 범위를 PowerPoint 로 보낼 때는 값만(칸 서식 · 실제 열 너비는 아직 - TODO PG-135) · PowerPoint 표를 그림만 있는 클립보드로 페이지 · 시트에 받으면 값만(보통은 HTML 이 같이 와서 서식째 받음).
- 조건 · 끄기는 슬라이드와 같다(Windows · 서버 PC 에서 편집할 때 · `nativeClipboard: false` · localStorage `nexa-clipNative` = `"0"`).
- 시험: full 20261213-144758 = 6단계 PASS · run_all 101/101(Office 8 건너뜀) · regress 32덱 같음 · clippaste_ps 18 · clippaste_ui · clipnative_ui · clipword 17 · clipxls 8 · clipx · sheetx · pageui · clipppt 통과.

## 0.25.200 - 2026-12-13 · PowerPoint 에서 복사한 도형을 슬라이드에 도형으로 붙이기(사용자 확인 2026-12-13)

- PowerPoint 에서 도형 · 글 상자 · 선 · 그림 · 묶음 · 표를 복사해 슬라이드에 Ctrl+V 하면 그림 한 장이 아니라 **편집할 수 있는 요소**로 붙는다(원래 자리 · 슬라이드 밖이면 가운데 · 거듭 붙이면 16px 씩). 사각형 둥근 모서리 · 타원 · 도형 24종 · 글 서식 · 선 / 화살표 · 채움 없는 자유형(곡선) · 그림(작업 공간 assets/images 에 저장) · 묶음 · 표(표 객체) · 테마 색.
- 서버(이 PC)가 클립보드의 PowerPoint 도형 형식(`Art::GVML ClipFormat`)을 읽어 바꾼다 - 브라우저가 붙여넣은 그림 · 글의 해시가 이 PC 클립보드와 같을 때만(서버 PC 클립보드를 다른 기기에 내주지 않음). 못 바꾸면 전처럼 그림 · 글.
- 제한: 서버 PC 에서 편집할 때만 · 차트는 빠짐 · 채운 자유형은 사각형으로 · 글꼴 이름은 덱의 역할 글꼴로 · Windows 만. 끄기 = `nativeClipboard: false` · localStorage `nexa-clipNative` = `"0"`(세 번 내리 맞지 않으면 그 화면에서 더 묻지 않음).
- 0.25.199 의 도형 형식(Art::GVML) PowerPoint 붙여넣기 = 사용자 확인(2026-12-13).
- 시험: full 20261213-113433 = 6단계 PASS · run_all 99/99(clippaste 포함 · Office 8 건너뜀) · regress 32덱 같음 · clippaste_ui 17단계 · clipx · slideattach · clipnative_ui.

## 0.25.199 - 2026-12-13 · 슬라이드에서 복사한 표 · 도형을 PowerPoint 에 그냥 Ctrl+V 로 서식째

- **표** - 슬라이드 표(표 · 표 객체 · 고른 칸)를 복사하면 서버가 이 PC 클립보드에 PowerPoint 고유 형식(`Art::Table ClipFormat` - PPTX 와 같은 표)을 덧붙여, PowerPoint 에서 그냥 Ctrl+V 해도 서식 있는 표로 붙는다(사용자 화면 확인).
- **도형 여러 개** - 도형 · 글 상자 · 선 등을 복사하면 PowerPoint 도형 형식(`Art::GVML ClipFormat`)을 덧붙인다(차트 제외 · **사용자 확인 2026-12-13**).
- 이 PC 의 브라우저에서 한 복사에만 - 서버가 클립보드 HTML 에 그 복사의 표식(난수 id)이 지금 있는지 읽어 보고 덧붙인다(비우지 않음 · 터널 주소로 편집해도 됨). 다른 기기에서 편집하면 덧붙이지 않는다(세 번 내리 안 되면 그 화면에서 더 묻지 않음). Windows 만.
- 끄기: 작업 공간 `nexa-slide.json` 의 `nativeClipboard: false` · 이 브라우저만 = localStorage `nexa-clipNative` = `"0"`.
- 제한: plan-table 은 빠짐 · 표 안 링크는 빠짐 · macOS/Linux 는 꺼짐.
- 시험: full 20261213-032337 = 6단계 PASS · run_all 98/98(clipnative · clipnativeh · clipnativeapi 포함 · Office 8 건너뜀) · regress 32덱 같음 · clipnative_ui 12단계 · clip_native_api 34항 · clip_native_handler 24항 · clipx · slidecells_ui · slideattach.

## 0.25.198 - 2026-12-13 · 슬라이드 표에서 고른 칸만 복사 · 잘라내기 · 붙여넣기(PowerPoint 처럼)

- **바뀐 동작** - 표의 칸을 고른 채(한 칸이어도) Ctrl+C 하면 **그 칸 범위만** 복사한다(전에는 표 전체 · 합친 칸은 통째로 들어오게 범위를 넓힘). 표 전체를 복사하려면 Esc 로 칸 선택을 푼 뒤. Ctrl+X 는 칸은 두고 **글만 비운다**(전에는 표를 지움 · 잠긴 표는 막음).
- **칸에 붙이기** - 칸을 고른 채 Ctrl+V 하면 그 칸부터 글과 서식(채움 · 글자색 · 굵게 · 기울임 · 맞춤 · 크기)이 들어간다 - 이 편집기에서 복사한 칸 · PowerPoint · Excel 표 모두. 탭 구분 글만이면 글만 · Ctrl+Shift+V 는 글만. **표가 모자라면 행 · 열을 늘린다**(최대 60 × 30). 서식 있는 칸을 보통 표에 붙이면 표 객체로 바뀐다. 실행 취소 한 번.
- 칸을 고르지 않은 채 칸 복사를 붙이면 새 표(그 범위만). 페이지 · 시트에 붙이면 표 · 셀.
- 칸 메뉴에 '셀 잘라내기'(새) · '셀 복사' · '셀에 붙여넣기'(클립보드에 HTML 표가 있으면 서식까지).
- 행 · 열 넣기: 새 줄 크기가 옆 줄과 같다(전에는 1 - 붙여넣은 PowerPoint 표에서 새 열이 실처럼 가늘어지던 것).
- 시험: full 20261213-021216 = 6단계 PASS · run_all 95/95(slidecells 포함 · Office 8 건너뜀) · regress 32덱 같음 · slidecells_ui 15단계 · clipx · tblmerge · ux7 · slideattach.

## 0.25.197 - 2026-12-13 · 복사한 표 · 글을 PowerPoint 에 붙일 때 글꼴도 그대로

- 슬라이드 표 · 글 상자를 복사해 PowerPoint · Word 에 '원본 서식 유지'로 붙이면 서식은 따라가는데 글꼴만 테마 글꼴로 바뀌던 것 - 복사하는 HTML 에 글꼴 이름을 실음(영문 = `font-family` · 한글 = `mso-fareast-font-family` · 작업 공간 `fontPresets` 의 latin · ea)(aec99c7).
- 시험: full 20261213-010225 = 6단계 PASS · run_all 94/94(Office 8 건너뜀) · regress 32덱 같음 · clipx 55([글꼴] 포함) · slideattach · sheetx · clipkey.

## 0.25.196 - 2026-12-13 · 화면 사이 복사 · 붙여넣기 · 복사할 때 그림도 같이 · 밖에서 온 표는 표로

- **화면 사이 붙여넣기** - 슬라이드에서 복사한 글 상자 · 그림 · 표 · 선을 페이지(개체 · 본문 표)나 시트(그림 · 도형 · 셀 값)에 붙일 수 있고, 페이지 · 시트의 도형도 슬라이드에 붙는다. 새로 고친 뒤 · 다른 탭에서도 붙는다(DR-P31 개정).
- **복사할 때 그림(PNG)도 같이** - 개체 · 시트 셀 범위 · 페이지 표 칸 범위를 복사하면 글 · HTML 과 함께 그림이 클립보드에 올라가 PowerPoint · Word · 메신저에 그림으로도 붙는다(슬라이드 개체 = 서버가 그린 그림 · 투명 바탕 · 그 밖 = 화면에서 그린 그림). 끄려면 Ctrl+Alt+V 창의 스위치(DR-P45).
- **바뀐 동작** - 밖(PowerPoint · Excel · Word · 웹)에서 복사한 표를 Ctrl+V 하면 편집 가능한 표로 붙는다(슬라이드 = **표 객체** - 칸 채움 · 글자색 · 굵게 · 기울임 · 맞춤 · 글자 크기 · 열 너비 · 행 높이 · 병합 · 선 색 유지(최대 60행 × 30열) · 탭 글만 있으면 표 요소 · 페이지 = 표 · 시트 = 셀 - 전에는 슬라이드에서 그림). 슬라이드 표를 복사하면 HTML 이 PowerPoint 가 올리는 꼴(열 너비 · 행 높이 · 칸 색 · 글자 서식)이라 PowerPoint · Excel 에 서식째 붙는다(3e919ce). 글만 있는 클립보드를 슬라이드에 Ctrl+V 하면 새 글 상자가 생긴다(전에는 아무 일 없음). 개체를 복사하면 시스템 클립보드의 글은 '[nexa 개체 N개 …]' 표식 대신 개체의 실제 글(표는 탭 구분)(DR-P44).
- **Ctrl+Shift+V = 글로 붙이기 · Ctrl+Alt+V = 골라 붙여넣기**(표로 · 그림으로 · 글로) - 세 화면 같게. 도움말(F1)에 붙여넣기 줄.
- 글 편집 중 · 입력칸에서는 개체로 붙이지 않고 글이 들어간다.

## 0.25.195 - 2026-12-12 · 개체 표식 글이 다른 화면에 글자로 들어가던 것(engine-request #35)

- 다른 화면 · 새로 고친 뒤 개체를 붙여넣으면 표식 글이 페이지 본문 · 시트 셀에 글자로 들어가던 것을 막고 알림(b5742c0).

## 0.25.194 - 2026-12-12 · 시작 페이지 첫 불러오기 진행 표시(engine-request #34)

- 시작 페이지를 처음 열 때 최근 작업 · 서버 요청 자리에 불러오는 중 표시(66c3ec3).

## 0.25.193 - 2026-12-11 · 접근 로그에 접속 IP · 경로 구분이 다시 남음

- **보안 기록 결함 고침** - 허브 접근 로그(hub/logs/access-*.log)에 접속 IP(`ip`)와 경로 구분(`via` = cloudflare · hub · local)이 남지 않던 것. 2026-10-17 공유 토큰 가림 수정(8168866)에서 기록 줄 가운데에 들어간 주석이 뒤의 두 항목을 삼킨 것으로, 그날부터 이 판 전까지의 접근 로그에는 IP · 경로 구분이 없음(다른 항목 · 서버 로그는 그대로).
- id 없이 부른 `/api/history` · `/api/changes` 가 500 대신 400 'deck id required'.
- 검증(verify quick · full)에 '줄 가운데 주석이 사전 항목을 삼키는 꼴' 검사 단계(midline)를 더함 - 문법 검사로는 안 잡히는 종류.

## 0.25.192 - 2026-12-11 · 페이지 글꼴 목록을 시트와 같게 · 줄 간격 메뉴 하나로

- 페이지 서식 막대의 글꼴 목록이 시트와 같음 - 역할(본문 · 제목 · 고정폭) 아래에 문서 글꼴 세트와 글꼴 목록의 이름들. 글꼴 이름을 고르면 그 글꼴로 보이고(없으면 본문 글꼴로 대체) Word 로 내보낼 때도 그 이름. 목록에 없는 글꼴(가져온 문서)이 든 글자를 고르면 그 이름이 목록에 보임. 페이지도 작업 공간 fonts/ 의 글꼴을 읽음.
- 슬라이드 글 상자 '줄 간격' · 글머리 '줄 높이' 메뉴가 공용 목록(1 · 1.15 · 1.2 · 1.4 · 1.5 · 1.6 · 1.8 · 2 · 2.5 · 3) - 지금 값이 목록에 없으면 그 값도 보임.

## 0.25.191 - 2026-12-11 · 슬라이드 요청 탭을 공용 요청 패널로 · 세션 시작 창 다듬기

- **바뀐 동작** - 슬라이드 요청 탭이 시트 · 페이지와 같은 공용 요청 패널: 요청 칸 Enter = 모아 두기 · Ctrl+Enter = 바로 보내기 · Shift+Enter = 줄바꿈, 모아 둔 요청은 막대의 [요청 N개 보내기]로 한꺼번에. 요청 카드를 누르면 그 장으로 가고(카드 안의 단추 · 제안 항목은 이동하지 않음) 장마다 적던 글은 따로 남음. 목록 기본은 전처럼 '이 슬라이드'.
- 세션 시작 창: 에이전트 · 모델을 한 줄에, '이 작업 공간 기본으로 저장'은 프로필 카드 아래에 · 카드 강조색이 화면의 주색 · 서버 작업 창은 엔진 요청 처리에 맞는 안내 문구 · 저장 범위 글 '이 PC 만'(파일 이름은 풍선말) · 프로젝트 아이콘 📦.

## 0.25.190 - 2026-12-11 · 접속 프로필 '전체' 권한 범위 바로잡음

- 웹 세션 접속 프로필 '전체'가 제한 모드를 풀고 돌아, 작업 공간 `.claude/settings.local.json` 에 수동 세션이 쌓아 둔 '항상 허용'(예: 파이썬 실행)이 웹 세션 허용에 합쳐질 수 있던 것을 고침 - 이제 '전체'도 제한 모드 그대로이고 읽을 범위만 드라이브 뿌리까지 넓힘(쓰기는 여전히 저장소 안 · 비밀 자리는 읽기도 막음).

## 0.25.189 - 2026-12-11 · 허브 서버 작업 카드 빨라짐 · 줄 간격 목록 하나로

- 허브 서버 작업 카드(/api/engine)가 열 때마다 git 을 서너 번 띄우던 것을 3초 기억(느린 요청 로그에서 0.4~0.9초 → 기억한 동안 바로).
- 줄 간격 목록이 세 화면에서 같음(기본 · 1 · 1.15 · 1.2 · 1.4 · 1.5 · 1.6 · 1.8 · 2 · 2.5 · 3) - 페이지 도구줄 · 페이지 속성 칸 · 슬라이드 줄 간격 메뉴.

## 0.25.188 - 2026-12-11 · 선 끝점 다듬기 · 정렬 단추 넘침

- 선 · 화살표 끝점을 끈 뒤 반대쪽 끝이 0.1mm(페이지) · 1px(시트) 움직일 수 있던 것을 고침(두 끝을 따로 반올림).
- 시트 선 끝점 손잡이에 십자 커서.
- 정렬 단추가 서식 막대에 바로 놓여 좁은 창에서 단추 하나씩 ⋯ 메뉴로 넘침(전에는 묶음째).

## 0.25.187 - 2026-12-11 · 찾기 상자 하나로 · 웹 세션 접속 프로필 · 선 끝점 세 화면

- 찾기 · 바꾸기가 세 화면에서 같은 작은 떠 있는 상자(찾을 칸 + Aa ab .* + 다음 · 바꿀 칸 + 바꾸기 · 모두 바꾸기 · 화면별 체크 + 결과 수)로(DR-P34). 슬라이드는 결과 목록 대신 다음/이전으로 옮겨 다니고 글자 그대로 찾음(퍼지 없음 · DR-P37).
- 결과 수 = 지금 위치 / 일치 수(한 칸 · 한 요소에 둘이면 2 · DR-P35) · [바꾸기] = 지금 짚은 일치 하나(DR-P36) · 알림 '찾는 내용이 없습니다' · 'n곳을 바꿨습니다'. 찾기 상자의 Esc 는 상자만 닫음(DP-P77).
- 웹 세션 시작 창 = AI + 접속 프로필 카드(작업 공간 · 프로젝트 · 전체) + 기본 저장. 프로젝트 · 전체는 관리자 · 이 PC 직접 접속만 · 허브 설정은 권한 스위치 6개 대신 상한 하나(sessionProfileMax). 서버 작업 세션은 '기본 · 개발' 프로필(DR-P38~P43).
- 선 · 화살표의 두 끝을 따로 끌어 길이 · 기울기를 바꿈(페이지 · 시트 · 슬라이드 같은 규칙 - 끝점은 격자에 · Ctrl 풀기 · Shift 15° · DP-P78).
- 정렬 단추가 세 화면 같은 그림 · 풍선말, 글자 크기 · 줄 간격 목록이 같음(서식 막대 공용화 1단계).
- 응답 gzip 압축(1KB 넘는 JSON · 스크립트 · HTML) · 세션 시작 창 · 허브 설정이 에이전트 확인(1~2초)을 기다리지 않음.

## 0.25.186 - 2026-12-11 · 서버 응답 줄이기

- 덱 목록(/api/decks)이 바뀌지 않은 덱 파일을 다시 읽지 않음(수정 시각 · 크기가 같으면 지난 요약을 씀) - 메모리가 모자랄 때 첫 목록이 수 초씩 걸리던 것.
- 엔진 화면의 .js · .css 를 ETag 로 재검증(304) - 편집기를 열 때 스크립트를 다시 받지 않음. 새로 고침으로 반영되는 것은 전과 같음 · HTML 은 그대로 no-store.
- 300ms 넘은 요청은 서버 접근 로그에 걸린 시간을 붙임(' · 1234ms').
- 시트: 첫 화면을 그릴 때 공용 모듈(서식 단추 등)이 아직 안 실려 초기화가 멈추던 경합을 고침 - 격자 키 · 실행 취소가 안 먹던 것(4601897).

## 0.25.185 - 2026-12-10 · 개체 키 세 화면 통일(복제 거리 · 복사 · 붙여넣기 · 화살표)

- 개체 복제(Ctrl+D) 거리를 화면별 격자 두 칸으로 - 슬라이드 16px · 시트 12 → 16px · 페이지 5 → 2mm(DR-P30).
- 개체를 고른 채 Ctrl+C · X · V · A 가 세 화면에서 같게 - 시트 그림 · 도형 · 페이지 개체도 복사 · 잘라내기 · 붙여넣기 · 모두 고르기(전에는 시트에서 셀 범위가 복사됨). 거듭 붙이면 조금씩 어긋나게(DR-P31).
- 화살표 = 한 걸음 · Shift 큰 걸음만 - 슬라이드의 Ctrl · Alt+화살표 1px 이동은 없앰(DR-P32).
- 슬라이드: 맨 앞 요소에서 Ctrl+] 를 눌러도 빈 실행 취소 기록이 생기지 않음 · 한글 조합 중 키를 개체 명령으로 받지 않음.

## 0.25.184 - 2026-12-10 · 문서 검사 · 내보내기의 도형 종류 목록도 하나로

- 페이지 · 시트 문서 검사와 XLSX 내보내기가 같은 도형 종류 목록(shape_style)을 씀 - 동작은 전과 같음(2f65020 · PG-133 ⑤ 2단계).

## 0.25.183 - 2026-12-10 · 페이지 · 시트 도형 종류 목록을 하나로

- 페이지 · 시트의 도형 넣기 메뉴 · 모양 칸이 같은 공용 목록을 씀(값 · 보이는 이름 · 순서는 전과 같음 · f0f7484 · PG-133 ⑤ 1단계).

## 0.25.182 - 2026-12-10 · 슬라이드 요소 크기 조절도 공용 배선으로

- 슬라이드 요소의 손잡이로 크기를 바꾸는 동작이 페이지 · 시트와 같은 공용 배선을 씀(계산은 전과 같음 - 끈 변 격자 · Ctrl 1px · 그림 모서리 비율 · 도형 Shift 비율 · 돌린 요소 · a4a9703 · PG-112 ⑧ 2단계).
- 크기를 바꾸는 도중에도 Delete · 화살표 키를 받지 않음 · 손잡이를 Shift 로 눌러도 선택이 바뀌지 않음. 선 끝점은 전과 같음.

## 0.25.181 - 2026-12-10 · 슬라이드 요소 끌기를 공용 배선으로 · 끄는 중 키 무시

- 슬라이드 요소 고르기 · 끌어 옮기기가 페이지 · 시트와 같은 공용 배선을 씀(동작 같음 · 7870eee · PG-112 ⑦⑧ 1단계).
- 끌어 옮기는 도중 Delete 가 끌던 요소를 지우거나 화살표가 한 번 더 옮기던 것 - 이제 끄는 중에는 개체 키를 받지 않음(세 화면 같은 기준 · 8914ddd).

## 0.25.180 - 2026-12-10 · 표 줄 옮기기 계산 공용 · 긴 문서 성능 측정

- 슬라이드 표의 행 · 열 옮기기와 경계 끌기 계산을 공용 표 모듈로 옮김(동작 같음 · 4f34b3b · PG-134 ③).
- 페이지 긴 문서 성능을 재어 보니 64쪽(문단 1000 · 표 5 · 각주 20)에서도 글자 하나의 쪽 나눔이 7ms 안팎이라, 부분 갱신은 넣지 않기로 함(DP-P74).

## 0.25.179 - 2026-12-10 · 거의 동시에 한 두 저장이 서로를 덮던 것 고침

- 두 창 · AI 가 아주 짧은 간격(Windows 파일 시각 눈금 ~15.6ms 안)으로 저장하면 같은 판 번호를 받아, 뒤 저장이 병합 없이 앞 저장을 덮거나 기준본이 어긋나 남의 칸을 되돌릴 수 있었다 - 판 번호가 저장마다 반드시 올라가게(967ee0f).
- 저장 중에 같은 기록으로 또 되돌리면 다음 보통 저장이 원장에 '되돌리기'로 남던 것(1d98714 · 세 편집기 공용).
- 페이지 긴 문서 성능 측정용 계측(동작 변화 없음 · 1f94b89).
- 시험: 서버 시작 확인을 시험 16개에 · 다중 창 시뮬레이터가 원장의 같은 판 저장을 잡음 · 페이지 두 창 되돌리기 · 영어 표 메뉴 'Layout'.

## 0.25.178 - 2026-12-09 · 영어 화면에 남은 문구 3곳

- 표 메뉴 묶음 '모양' 이 영어 화면에서 'Layout'(도형 종류의 'Shape type' 과 구분 · 뒤로 단추 '‹ Layout' · 한글 화면은 그대로 · d12db0c).
- 시작 페이지 가져오기 안내('materials/' 로 나뉜 두 조각) · 검토 페이지 '템플릿 유형' · '레이아웃 유형' 이 영어로(전에는 'template 유형' 처럼 반쪽).
- full 검증 전 병합(사용자 지시) - 화면 시험 · 시험 서버 시작 확인 16개 · 페이지 두 창 되돌리기 시험은 다음 묶음에서.

## 0.25.177 - 2026-12-09 · 영어 화면 문구 보강

- 시작 페이지 템플릿 추천(추천 · 추천 이유 '만든 작업 공간 N개 · 미리 보기 N회 (점수)' · 맨 위 N개 안내 · 추천 7개만 보기) · 세션 권한 · 설정 창 '추가 읽기 폴더 허용' · '도구 실행 허용' · 자료 첨부 안내 · 튜토리얼 문단이 영어로.
- 편집기: 슬라이드 요청 탭 입력 칸 안내(모아 두기 · 바로 보내기) · 요청 기록 찾기 칸 · 변경 탭의 지난 시간(N시간 · N일)이 영어로(ee19fe7).
- 남은 것(소스를 고쳐야 함): 가져오기 안내(요소로 나뉨) · 표 메뉴 '모양' 문맥 번역 · 검토 페이지 'template 유형' · 'layout 유형'.

## 0.25.176 - 2026-12-09 · 페이지 · 시트 도형도 여럿 골라 한 번에 · 요청 목록 읽기·쓰기 겹침 500 고침

- 페이지 도형 · 글 상자를 여럿 고르면 모양 칸(채움 · 선 · 선 색 · 굵기 · 그림자)이 같은 무리(닫힌 도형끼리 · 선 · 화살표끼리) 모두에 적용 - 실행 취소 한 단계 · 안내문 'N개 선택' · 값이 다른 칸은 '섞임'. 그림이나 다른 무리를 섞어 고르면 전처럼 주 선택만(DP-P73 · 2077c40).
- 시트 도형을 여럿 고르면 '도형 N개' 패널에 모양 칸이 나와 고른 도형 모두에 적용 · 섞임 표시(그림이 섞이면 모양 칸 없음 · DP-P73).
- 섞임 판정을 공용 `NexaShape.mixedOf` 하나로 - 슬라이드 면·테두리도 같은 규칙(880940f).
- 요청 목록(`/api/requests/<덱>`)을 읽는 순간 다른 요청이 파일을 바꿔 쓰면 500 이 나던 것 - 읽기 재시도(99cf074) + 서버 안 읽기와 바꿔 쓰기를 짧은 잠금으로 묶음 · request_status 직접 쓰기도 재시도(39b663d).
- 영어 화면: 슬라이드 표 메뉴 묶음 '고르기' = Select 로 되돌림(016ec2b 에서 빠졌던 것 · 837d1d8) · 하위 메뉴 뒤로 단추 이름도 영어(d5364f0).
- 시험: 시나리오 shapemix(페이지 · 시트 도형 섞임 · 페이지 밖의 변경 뒤 Ctrl+Z 알림) · opsave 두 창 되돌리기(DR-P23) · ux7 영어 묶음 이름 · reqstatus GET 되풀이 중 POST 50번 500 0건 · nexa_shape_check mixedOf · smoke.js 평가 중 화면 이동 재평가.

## 0.25.175 - 2026-12-09 · 여러 요소 · 범위를 고르면 값이 다른 칸은 '섞임'

- 슬라이드에서 같은 종류 요소를 여럿 고르면 속성 패널의 값이 다른 칸(크기 · 굵게 · 정렬 · 글자색 · 숫자 · 색 목록 등)이 주 선택 값 대신 '섞임' - 켜진 단추 없음 · 빈 칸 placeholder '섞임' · 빈 값은 저장하지 않음. 서식 줄 굵게 · 정렬도 켜짐 없음(DP-P71 · dc2ffd3).
- 슬라이드 굵게 켜고 끄기(서식 줄 [B] · Ctrl+B) = 고른 글 요소 가운데 하나라도 보통이면 모두 굵게, 전부 굵을 때만 끔(시트와 같은 규칙 - 전에는 서식 줄 = 주 선택 기준 · Ctrl+B = 각자 뒤집기 · DP-P71).
- 면·테두리(채움 · 선 · 선 색 · 굵기 · 그림자)와 모서리도 섞임 - 공용 모양 칸(NexaShape.rows opt.mixed · 잠긴 요소는 판정·적용에서 빠짐 · 페이지 · 시트 글은 그대로 · DP-P72 · 1f14ca3).
- 위치 · 크기(x y w h · 선은 x1 y1 x2 y2) · 회전 칸도 함께 고치는 요소끼리 값이 다르면 빈 칸 '섞임'(28954c7).
- 시트 속성 탭 · 도구줄의 표시 형식 · 글자 크기 · 글꼴 · 줄바꿈도 섞임(도구줄 굵게 · 기울임 · 밑줄 · 취소선 · 맞춤 · 줄바꿈 켜짐 없음 · 판정은 sheet.js selMix 하나 · DP-P70 · 6b4e62b).
- 영어 사전: 섞임 = Mixed · 표 메뉴 묶음 이름 · 되돌리기 알림(e250fb0) · 편집기 · 시작 페이지 문구 40여 개 보강 · 겹친 항목 빼기(eb731e5 · 016ec2b).
- 시험: 시나리오 slidemix(15단계) · nexa_shape_check 섞임 사례 · 표 칸 묶음 메뉴 키보드(ux7) · 밖의 변경 뒤 Ctrl+Z 알림(merge_edit · sheetmerge).

## 0.25.174 - 2026-12-09 · 되돌리기는 병합 저장 · Ctrl+Z 는 내 변경만 · AI 는 덱 폴더 JSON 을 직접 쓰지 않는다 · 시트 선·화살표 엑셀로

- 슬라이드 · 페이지 변경 기록의 [되돌리기 / 직전으로] = 덮어쓰기(force) 대신 **병합 저장**(merge=1 · action=restore) - 그 사이 다른 창 · AI 가 저장한 다른 곳은 남는다(시트와 같다 · DR-P23 · fb6a0cb).
- 실행 취소(세 편집기 공용): 밖(다른 창 · AI)에서도 고친 같은 곳은 밖의 값을 남기고 "그 뒤 다른 창·AI 가 고친 N곳은 되돌리지 않았습니다" 알림(DR-P27 · fb6a0cb).
- 시트 굵게 · 기울임 · 밑줄 · 취소선 · 줄바꿈 켜고 끄기 = 엑셀 방식 - 고른 범위에 하나라도 꺼진 칸이 있으면 전부 켜고, 전부 켜져 있을 때만 끈다(속성 탭 · 도구줄 · 단축키 같은 판정 · DR-P24 · 344d470).
- 슬라이드 표 칸 오른쪽 메뉴를 묶음으로 - 처음 화면 = 행·열 넣기 · 지우기 · 병합 · 셀 글 편집 · 셀 비우기 + 고르기 › · 칸 › · 모양 › · 표 ›(개체 공용 항목) · 요청 메모(35개 넘던 것 → 14개 · 기능 · 문구 그대로 · DR-P29 · 6bff1cd).
- AI 세션은 덱 폴더의 JSON(`decks/<덱>.json` · `<덱>.requests.json`)을 Edit · Write 로 직접 고치지 않는다 - 권한 거부(작업 공간 settings · 웹 세션 · 덱 폴더 이름을 바꾼 작업 공간은 그 폴더) · 요청 상태 · 답은 새 도구 `nexa.py request_status <덱> <요청 id> working|done|open [--reply … | --reply-file …]`(서버가 떠 있으면 서버가 잠금 안에서 쓰고, 없으면 원자적 파일 쓰기). 기존 작업 공간은 `python nexa.py update_launcher` 를 돌릴 때 적용(DR-P25 · ded1469).
- 시트의 선 · 화살표 도형이 엑셀로 나간다 - 직선 연결선(자리 · 크기 · 색 · 굵기 · 점선 · 투명도 · 머리 시작/끝/양쪽 · 뒤집힘 · 그릴 수 없는 선은 빠짐 · Excel 로 한 번 열어 확인 · DR-P28 · ce6c9af).
- `NEXA_SLIDE_NO_OFFICE=1` 을 서버도 따른다 - PDF 내보내기는 Chrome 인쇄 길로, PowerPoint 렌더는 503(67a80d6). 시험이 띄운 서버는 띄운 시험이 끝나면 스스로 끝난다(d88f64e).
- 시험: full 은 Office(Excel · Word · PowerPoint)를 띄우는 시험을 기본으로 건너뛰고 '건너뜀 N(Office)' 로 센다 - 내보내기(DOCX · PPTX · XLSX · PDF)를 건드린 변경은 `verify.py --level full --office` 로 한 번 더(DR-P26) · 시험 서버가 포트를 못 잡거나 먼저 끝나면 바로 실패(남은 옛 서버에 붙어 돌지 않게) · 새 시험 reqstatus · srvparent · 시나리오 opsave · ux7 · ctxover · tblmerge · sheetmix · sheet_roundtrip 선·화살표.

## 0.25.173 - 2026-12-09 · 표 넣기 격자를 키보드로 · 고른 칸·범위 속성의 '섞임' 표시

- 페이지 [표] 메뉴 격자를 키로 고른다 - 화살표 = 크기(첫 키 1×1 · 8×10 안에서 멈춤) · Enter = 넣기(안 골랐으면 아무 일 없음) · 맨 아래 행에서 ↓ = 아래 항목('크기 직접 입력…') · Esc 는 메뉴 공용 그대로(DP-P67 · 6c9b55c · ea2bee6).
- 페이지 표 칸을 여럿 고르면 속성 탭의 채우기 · 세로 맞춤 · 칸 여백이 서로 다를 때 기준 칸 값 대신 '섞임'(켜진 단추 없음 · 여백 칸은 빈 값) - 값을 고르면 고른 칸 전부(DP-P68 · aaf7007).
- 시트 속성 탭에서 범위(2칸 이상 · 2,000칸 이하 · 합친 칸에 가려진 칸 제외)의 꾸밈 · 글자색 · 채우기 · 가로 · 세로 맞춤이 서로 다르면 '섞임'(DP-P69 · 6902c86).
- 고침: [표] 격자에서 크기를 고르지 않은 채 Enter 를 누르면 본문으로 새어 메뉴 뒤에 문단이 생기던 것(ea2bee6).
- 시험: page_ui_test 표 넣기 격자 키 · 칸 속성 섞임 · 시나리오 sheetmix.

## 0.25.172 - 2026-12-08 · 시작 페이지의 페이지 템플릿 추천 · 제안 받기 전 '그 사이 바뀜' 표시

- 시작 페이지에서 종류 '페이지'를 고르면 최근 작업 공간들의 페이지 문서가 많이 쓴 템플릿 넷까지 앞에 오고 칩에 'N회'가 붙는다(같은 횟수면 기본 순서 · 기본 선택은 그대로). `/api/home` 의 `pageTemplates[].rec = {score, used}`(`hub.page_template_rec` · 횟수 세기는 `page_templates.count_used` 를 작업 공간 새 문서 창과 같이 씀 · PG-071 · e7e441d).
- AI 제안을 받기 전에, 제안이 만들어진 뒤 누가 고친 곳과 겹치는 항목(같은 요소·셀 + 그 장·탭 · 페이지 블록 · 지워진 장 · 양쪽 다 바꾼 장 속성·순서·문서 설정)에 '그 사이 바뀜'을 붙인다 - 받으면 그곳은 제안 값이 이기므로 남기려면 체크를 끈다. `GET /api/proposals/<덱>` 목록·`?request=` 미리 보기에 `touched`(`proposals.touched` · 받기 규칙은 그대로 · 82e3314).
- 시험: pgtplrec(격리 허브 5751 - 추천 횟수 · 칩 순서 · 최근 없음 = 예전 화면) · proptouch(격리 5753 - touched · 빼고 받기 = 사람 값 · 켠 채 받기 = 제안 값 · 페이지 · 시트) · 시나리오 proposal_touched_ui.

## 0.25.171 - 2026-12-08 · 백업 50개 상한이 사람 변경 보호의 기준본을 지우지 않게 · 페이지 제안을 블록 단위로

- 페이지 문서의 AI 제안(`save_deck --propose`)을 본문 블록마다 골라 받는다 - 항목 `b:<블록 id>`(수정 · 추가 · 삭제 · 제목 = 블록 글 · 설명 = 바뀐 속성 + 글 전 → 후) · 순서가 바뀌면 '블록 순서' 한 항목. 전에는 blocks 전체가 '문서 설정' 한 항목이었다(PG-081 · 45ed695).

- 고침: 편집 중 저장마다 백업이 생겨 50개가 금방 차면, 요청 뒤 사람의 첫 저장 직전 백업(AI 저장 보호 `_guard_human` 의 기준본)이 지워져 더 늦은 백업을 기준본으로 삼았고 - 그 사이 사람이 고친 것을 AI 가 옛 내용으로 다시 쓰면 AI 값이 이겼다. 이제 끝나지 않은 요청의 기준본 백업은 상한에서 뺀다(`ledger.pinned_backups` · 최대 30 · `prune_backups` 를 서버와 save_deck 이 같이 씀 · f803640).
- 시험: ledgerpin(단위) · backuppin(서버 - 요청 뒤 사람 저장 56번 · AI 옛 내용 저장 → 사람 값 유지 · 요청 done 뒤 50개로 정리).

## 0.25.170 - 2026-12-08 · 슬라이드 덮개 층 오른쪽 클릭 · NEXA_SLIDE_NO_OFFICE

- 고침: 슬라이드에서 표 칸을 고른 뒤 같은 자리를 다시 오른쪽 클릭하면 메뉴가 뜨지 않던 것(전부터) - 고른 요소 위의 덮개 층(표 경계 손잡이 · 띠 · 크기 손잡이)을 눌러도 그 요소의 메뉴가 뜬다(7c7e933). 칸 글 편집 중 오른쪽 클릭은 그대로 브라우저 메뉴.
- 환경 변수 `NEXA_SLIDE_NO_OFFICE=1` - XLSX 가져오기가 Excel(COM)로 그림 · 도형을 떠내지 않고 파일 안 그림 길로(5fcd3ff · [configuration.md](docs/configuration.md)). AI 세션의 탐침 · 시험이 사용자 화면에 Excel 을 띄우지 않게.
- 시험: ctxover_test(11단계 - 덮개 층 우클릭 · '행 높이 고르게' 실제 클릭 · 편집 중 우클릭) · no_office_test(5 · 안전장치 가짜 which) · smoke_run 세션 시작 창 · 승인 대기 알림을 조건 대기로.

## 0.25.169 - 2026-12-08 · 공통화 묶음 120~122(그림 효과 · 자르기 · 투명도 · 화살표 머리 · 원래 크기 · 도형 바꾸기 · 표 고르게 · 페이지 표)

- 그림 효과(둥근 모서리 · 원 · 부드러운 가장자리 + 세기 1~3)를 페이지 그림 개체 · 시트 그림에 - Word · Excel 내보내기(PG-133 ⑤).
- 그림 자르기(crop [왼, 위, 오른, 아래])를 페이지 · 시트 그림에 - 공용 칸 '자르기(%)' · Word · Excel 내보내기(⑥).
- 시트 그림 투명도 · 페이지 그림 대체 텍스트 칸(⑦) · 화살표 머리 방향(없음 · 끝 · 시작 · 양쪽)을 페이지 · 시트 화살표에(⑧).
- 가져오기(DOCX · XLSX)가 자르기 · 효과 · 투명도 · 화살표 머리를 읽음(⑨) · 그림 '원래 크기'를 공용 계산으로 - 페이지 떠 있는 그림 · 슬라이드 그림 메뉴(⑩) · 도형 바꾸기 공용 규칙 · 페이지 도형 '모양' 칸(⑪).
- 표: 열 너비 · 행 높이 고르게(공용 evenSizes · 슬라이드 표 메뉴 - PG-134 ④) · 페이지 표 열 옮기기(Alt+Shift+←/→ · 메뉴 - ⑤) · 고침 - 페이지 표에서 합친 칸이 걸칠 때 행을 지우거나 넣으면 표가 어긋나던 두 곳(③).
- 알려진 한계: 페이지 · 시트 화면에서 부드러운 가장자리 + 그림자를 같이 쓰면 그림자가 안 보임(내보낸 파일에는 있음) · 머리 '없음' 화살표는 Word 왕복에서 선으로 · 가져오기는 그림 테두리 · 그림자 값을 읽지 않음 · 시트 선 · 화살표 XLSX 내보내기(fb79200)는 Excel 확인 전이라 빼 둠.
- 시험: pagetblmerge · nexashape(86) · shapestyle(297) · nexatable(evenSizes) · nexaobjects(naturalSize).

## 0.25.168 - 2026-12-08 · 사람 변경 보존(사고 보완 - AI 저장이 사람의 글을 되돌리지 않게)

- 고침(사고) - 사람이 고쳐 저장한 뒤 AI 가 요청 때 읽어 둔 옛 내용으로 저장하면 사람의 글이 원래대로 돌아가던 것: 서버가 AI 저장에서 '그 내용이 나온 판 · 요청 시각 뒤의 사람 저장'을 원장에서 찾아 그 첫 저장 직전 백업을 기준본으로 3-way 병합한다(같은 곳은 사람이 이김 · 사람이 지운 것은 되살리지 않음). AI 가 덱 파일을 직접 쓴 것도 같은 보호(원래 내용은 `-raw` 백업) · 시트에서 사람이 행 · 열을 넣거나 지운 뒤의 저장도 옮겨 맞춘 뒤 합침 · 기준 백업이 없으면 덮지 않고 409.
- 편집기: 요청을 보내기 전에 편집을 끝내고 저장 · 슬라이드 글을 고치는 사이 병합 저장으로 문서가 바뀌어도 친 글이 남음 · 페이지 한글 조합 중에는 밖의 저장을 다시 읽지 않음 · 충돌 배너 '밖의 것 다시 읽기' 뒤 Ctrl+Z 한 번 = 버린 내 문서(세 편집기).
- 병합 기준본이 서버 기억에 없으면(재시작 뒤) 원장 백업에서 찾아 409 없이 합침 · `build_deck` 이 장 속성 · 순서 · 덱 설정의 사람 편집도 보고 멈춤 · `import_pptx --deck --force` 가 덮기 전 판을 백업하고 원장에 남김.
- 원장 줄: `after.updated` · `evidence.guard`(since · row · kept · raw) · action `import`.
- 남은 길(아직 안 막음): 제안 받기(prefer ours) · 슬라이드/페이지 '되돌리기'가 force · AI 의 decks 직접 쓰기 권한(`agents/permissions.json` - 결정 대기) · 원장 백업 50개 상한.
- 시험: humanguard(13) · humankeep(15) · buildedits(8) · impforce(7) · merge_save 재시작 사례 · 편집기 시나리오 guardedit_test · guardreq_test.

## 0.25.167 - 2026-12-07 · 표 병합 결함 · 셀 복사/붙여넣기 · 그림자 값 공용

- 고침 - 슬라이드 표(렌더 표 · 표 객체)에서 합친 칸이 있을 때: 병합 안에 행/열을 넣으면 병합이 늘어남 · 지우면 줄어듦(시작 줄을 지워도 남은 줄로) · 걸친 병합이 있는 범위를 다시 합치면 하나로 넓힘 · 병합 밖 줄을 병합 너머로 옮기면 병합이 통째로 따라감 · 병합을 가르게 되는 줄 옮기기는 하지 않고 알림(실행 취소 기록 없음). 전에는 덮였던 칸이 드러나거나 병합이 사라졌다. 표 객체의 span 도 같은 규칙(전에는 고치지 않음) - PG-134 2단계.
- 표 공용 계산 3단계: 시트 · 페이지의 병합 범위 계산을 `nexa-table.js` 로(동작 같음).
- 새 기능 - 슬라이드 표 오른쪽 메뉴 '셀 복사' · '셀에 붙여넣기': 고른 범위를 탭 구분 글 + HTML 표(합친 칸 colspan/rowspan)로 클립보드에 · 여러 칸 붙이기 · 한 칸으로 범위 채우기 · 표 끝에서 잘리면 알림 · 시트 · 페이지 표와 같은 형식. Ctrl+C/V(요소 복사)는 그대로.
- 그림자 값을 세 화면 공용으로(PG-133 ④): `shadow = true | {blur, dx, dy, color, alpha}`(px) - 켜면 값 한 줄(흐림 · 가로 · 세로 · 색 · 투명도) · 모두 기본값이면 `true` · 시트 그림에도 그림자(속성 칸 · 오른쪽 메뉴 · XLSX) · 슬라이드 그림 속성의 그림자 칸을 공용 칸으로(액자 그림은 그림자 칸만) · DOCX · XLSX · PPTX outerShdw.
- 고침 - 엔진 회귀 검사가 차트에 들어간 엑셀의 '만든 시각'만 달라도 다르다고 하던 것(측정 결함 · 내용이 다르면 그대로 실패).
- 알려진 한계: `true` 의 XML 은 전부터 쓰던 고정 값이라 모든 값이 기본인 객체와 1~2 단위 다름 · 페이지 · 시트 화면에서 부드러운 가장자리 + 그림자를 같이 쓰면 그림자가 안 보임(내보낸 파일에는 있음).
- 시험: editor 시나리오 tblmerge_test(렌더 표 · 표 객체 × 9사례 + 셀 복사) · engine_regress_test (h) 내장 xlsx 4사례 · nexa_table_check 36.

## 0.25.166 - 2026-12-07 · 단축키 표 영어 · 공통 모양(그라데이션 · 그림 테두리) · 표 공용 계산 1단계

- 단축키 도움말(F1) 표를 영어로(PG-132): 시트 · 페이지는 표시 언어를 단축키 창(#help) 안에만 적용 - 셀 · 본문 글은 그대로 · 제목 · 확인 창 · ☰ 메뉴 언어 고르기 없음. 단축키 창 전용 사전 `i18n/en.keys.js`.
- 공통 모양(PG-133): 도형 채움에 [그라데이션](시작 · 끝 색 · 방향 4가지 - 세 화면 같은 칸) · DOCX · XLSX · PPTX 로 a:gradFill. 새 `shape_style.py`.
- 그림 테두리: 페이지 떠 있는 그림 · 시트 그림 · 슬라이드 그림에 테두리(없음 · 실선 · 긴 점선 · 점선 · 색 · 굵기 · 투명도) - 상자 안쪽에 그려 크기는 그대로 · DOCX · XLSX · PPTX 로 a:ln. 액자(effect frame) 그림은 테두리 칸이 없고 액자가 이긴다.
- 표 공용 계산 `nexa-table.js` 1단계(PG-134): 탭 구분 글 쓰기 · 읽기와 HTML 표 칸 배치(합친 칸)를 페이지 · 시트가 같이 씀 - 페이지는 시트 규칙으로(닫는 따옴표 뒤 글이 이어지면 글자 그대로 · 마지막 빈 따옴표 줄도 빈 행).
- 알려진 한계: 화면 테두리는 상자 안쪽 · PPTX 는 가장자리 가운데라 굵은 테두리는 반 굵기만큼 어긋남 · 묶음 안 액자 그림은 PPTX 에 액자가 안 나감(전부터) · XLSX 테두리 색이 토큰이면 기본 검정.
- 시험: keys_i18n_check(표 조각 186개 · 한글 0) · i18nscope_test(시트 · 페이지 범위 제한) · run_all 에 nexatable(18).

## 0.25.165 - 2026-12-07 · 개체 조작 기준 통일(PG-112 · 사용자 결정)

- 그림 모서리 크기 조절 비율 = 더 많이 끈 쪽 기준(세 화면 같음 - 슬라이드가 너비 기준에서 바뀜).
- 슬라이드: 잠긴 요소는 복제(Ctrl+D) · 겹침 순서 바꾸기(Ctrl+] [ · 맨 앞/뒤 · 메뉴)에서 뺌(페이지 · 시트와 같음 - 삭제는 그대로).
- 시트 · 페이지의 떠 있는 개체(그림 · 도형)에 격자 맞춤: 옮기기(누른 개체) · 크기 조절의 끈 변 - 시트 8px · 페이지 종이 기준 1mm · Ctrl = 풀기 · 비율 유지 · 선 · 돌린 개체는 크기 조절 때 맞추지 않음 · 안내선은 격자 뒤에 붙음(슬라이드와 같은 순서). 공용 NexaObjects.snapEdges.
- 시험: nexa_objects_check 58/58(그림 비율 사례 새 기준 · snapEdges 2사례) · sheetx 그림 e 손잡이 · page_ui 같이 끌기 기대값을 새 기준으로.

## 0.25.164 - 2026-12-07 · 슬라이드 크기 조절 계산 공용(PG-112)

- 슬라이드 요소 크기 조절 계산(끈 변을 격자에 · 그림은 모서리에서 너비 기준 비율 · 도형은 Shift 로 비율 · 돌린 요소 · 최소 4)을 공용 NexaObjects.resizeEdges 하나로. 화면 동작은 그대로.
- 시험: nexa_objects_check 크기 조절 5사례(56/56).

## 0.25.163 - 2026-12-07 · 고르기 계산 공용 · 개체 끌기 격자 옵션(PG-112)

- 눌러 고르기(그냥 누름 · Shift/Ctrl 로 더하기 · 빼기)와 고무줄 상자 · 상자 안에 든 것 고르기를 공용 NexaObjects.pick · marquee · marqueePick 하나로(슬라이드 · 페이지 · 시트가 같은 함수). 화면 동작은 그대로.
- 공용 개체 끌기(attach)에 격자(o.place) · 안내선 붙음 범위(o.snapTol) 옵션 - 슬라이드가 공용 끌기를 쓸 준비(지금 쓰는 화면은 없어 동작 그대로).
- 시험: nexa_objects_check 고르기 · 고무줄 · 격자 이동 9사례(51/51).
- 시험 고침(기대값 그대로): 요청 보내기 · 모아 둔 요청 · 대화 상자 확인 뒤와 페이지 그림 저장 · 넣기 뒤의 고정 대기 23곳 → 조건이 될 때까지(250ms · 상한 30초 · 고정 대기는 최소 대기로 남김). '안 일어남'을 확인하는 단계 등 13곳은 그대로.

## 0.25.162 - 2026-12-06 · 개체 키 판정 공용(PG-112)

- 개체를 고른 상태의 키(Esc · Delete · Ctrl+D · Ctrl+] / Ctrl+[ · 화살표)를 명령으로 바꾸는 판정을 공용 NexaObjects.keyCmd 하나로(슬라이드 · 페이지 · 시트가 같은 함수). 화면 동작은 그대로.
- 슬라이드 순서 키(Ctrl+] · Ctrl+[ · Ctrl+Alt+] · Ctrl+Alt+[)를 자판 배열과 무관하게 알아본다(키 글자가 ']' 가 아니어도 자리가 같으면 - 페이지 · 시트는 전부터 그랬다).
- 시험: nexa_objects_check 키 판정 7사례 · page_ui_test 여러 요소 순서에 자판 배열 2단계.
- 시험 고침(기대값 그대로): sheetlink 표 · 차트 넣기 · 새로 고침과 새 문서 창 시험 도우미의 고정 대기 → 바뀔 때까지(상한 30초) · 새 문서 파일 가져오기 단계가 내보내기 실패를 바로 알리고 사유를 기록에 남김 · 페이지 화면 시나리오를 둘로 나눔(쪽 · 단계 그대로 · 각 상한 1200초) · 쪽마다 걸린 초와 시간 초과 때 서버 로그 끝 20줄 · 콘솔 오류를 기록에 남김.

## 0.25.161 - 2026-12-06 · 슬라이드 - 여러 요소 순서 바꾸기 고침 · 정렬 · 순서 · 끌기 계산 공용(PG-112)

- **고침: 맨 위(또는 맨 아래)에 붙어 있는 여러 요소를 골라 앞으로(Ctrl+]) · 뒤로(Ctrl+[) 보내면 고른 요소끼리 순서가 뒤바뀌던 것** - 이제 끝에 막힌 요소는 그대로 둔다.
- 정렬 · 같은 간격 분배 · 앞뒤 순서 · 끌어 옮기기 계산을 공용 nexa-objects.js 한 곳으로(슬라이드 · 페이지 · 시트가 같은 함수). 동작은 그대로.
- 시험: page_ui_test 여러 요소 순서(슬라이드) · nexa_objects_check 정렬 · 분배 9사례.

## 0.25.160 - 2026-12-06 · 페이지 - 표 칸 편집기 정리

- 밖에서 바뀐 문서를 받거나 기록에서 되돌려 표가 다시 그려질 때도 사라진 칸의 편집기를 바로 정리한다(전에는 다음 편집 때까지 남음). 화면 동작은 그대로.
- 시험: page_ui_test 칸 편집기 정리(밖의 변경 · 기록 되돌리기 · 칸 나누기/합치기 되풀이).

## 0.25.159 - 2026-12-06 · 스타일 정리(PG-012)

- 시트 · 페이지의 도움 글(.hint) · 세션 창 줄을 공용 nexa-shell.css 로 · 슬라이드 아래 탭(최대화 배치 포함) · 차트 데이터 창 바탕막 규칙을 한 줄로. 화면은 바뀌지 않는다.
- 시험: shell_css_test ⑬ 시트 · ⑭ 페이지.
- 시험 고침: smoke 허브 첫 화면 · 서버 작업 카드 승인 대기 단계의 고정 대기 → 화면이 바뀔 때까지(상한 30초 · 기대값 그대로).

## 0.25.158 - 2026-12-06 · 옆 패널 요청 칸 스타일 공용(PG-012)

- **시트 · 페이지 옆 패널의 손잡이 · 숨김 · 요청 칸 규칙을 공용 nexa-side.css 한 곳으로** - 두 화면이 같은 값으로 따로 두던 13개 규칙. 화면은 바뀌지 않는다(계산 값 · 상자 위치가 앞 판과 같음).
- 시험: shell_css_test ⑪ 시트 · ⑫ 페이지 옆 패널 요청 칸(고정값 · 두 화면 같음 · 요청 칸 글꼴 = 화면 글꼴 · 숨김).
- 시험 고침: smoke 허브 서버 작업 카드 'landed false' 단계가 고정 6.5초만 기다려 부하 때 실패하던 것을 - 화면이 바뀔 때까지(상한 30초) 기다리게. 기대값은 그대로.

## 0.25.157 - 2026-12-06 · 실행 취소 키를 세 편집기 공용으로

- **Ctrl+Z · Ctrl+Y · Ctrl+Shift+Z 를 세 편집기가 같은 규칙으로 처리** - 글 편집 상자 · 입력 칸 · 대화상자 안에서는 그쪽(또는 브라우저)이 맡고, 슬라이드는 발표 중 · 추가 창 · 단축키 도움말이 떠 있을 때 문서를 건드리지 않는다.
- **시트: 초점이 격자 밖(옆 패널 · 도구 단추)일 때도 실행 취소 · 다시 실행이 된다** - 끝나면 초점이 격자로 돌아온다.
- 슬라이드 Ctrl+Alt+Z 는 더 이상 실행 취소가 아니다(시트 · 페이지와 같게 아무 일 없음).
- 시험: page_ui_test 실행 취소 키(슬라이드 · 시트 - 한 번씩만 · 편집 중 · 발표 중 · Ctrl+Alt+Z · 격자 밖).

## 0.25.156 - 2026-12-06 · 슬라이드 - 편집 화면 링크 알림

- **Ctrl 을 누르고 있으면 링크 위 커서가 손 모양** - 편집 화면에서 링크를 Ctrl+클릭으로 따라갈 수 있다는 것이 보이지 않았다. 떼거나 창을 떠나면 원래대로, 글을 고치는 중에는 바뀌지 않는다.
- **링크에 머무르면 말풍선** - 'Ctrl+클릭 = 슬라이드 #5 로 이동' · 'Ctrl+클릭 = https://… 열기'(요소 링크 · 글 속 링크 · 표 칸 링크). 영어 화면은 영어. 저장되는 덱에는 들어가지 않는다.
- 시험: page_ui_test 링크 알림(Ctrl 누름 · 뗌 · 창 떠남 · 글 편집 중 · 말풍선 · 시트 연결 표 · 저장 · 영어 화면).

## 0.25.155 - 2026-12-06 · 페이지 - 반복된 머리글 행을 두 번 누르면 원래 머리글 칸으로

- **다음 쪽 · 옆 단에 되풀이된 머리글 행의 칸을 두 번 누르면 원래 머리글 칸으로 옮겨 간다** - 되풀이된 행은 보기 전용이라 눌러도 반응이 없었다. 이제 원래 칸에 커서를 두고 그 칸이 보이게 굴린 뒤 알림을 띄운다. 거기서 고친 글은 모든 쪽의 머리글에 반영된다(Word 와 같이 반복 머리글은 첫 쪽에서 고친다).
- 머리글 칸이 합쳐진 표 · 머리글 행이 2개인 표 · 다단 구역의 표에서도 누른 그 칸으로 간다. 한 번 누르기 · 열 너비 끌기는 전과 같다.
- 영어 화면: 단축키 도움말 '링크' 줄(0.25.151)을 영어 사전에 넣음.
- 시험: page_ui_test 반복 머리글 두 번 누르기(둘째 · 셋째 쪽 · 글자 반영 · Ctrl+Z · 합친 머리글 · 머리글 2행 · 2단 · 한 번 누르기 · 본문 칸 낱말 고르기).

## 0.25.154 - 2026-12-06 · 페이지 - 다단 구역의 표 조각에서도 행 · 열 고르기

- **2단 등 다단 구역에서 옆 단으로 넘어간 표 조각도 가장자리로 고른다** - 조각마다 위 = 열 · 왼쪽(단 사이 틈) = 행 · 왼쪽 위 모서리 = 표 전체. 끌기 · Shift+클릭도 조각을 건너 된다. 전에는 첫 단에서만 됐다.
- 시험: page_ui_test 다단 표 조각(둘째 단 열 · 누른 그 행 · 모서리 · 단을 건너는 Shift).

## 0.25.153 - 2026-12-06 · 최근 쓴 색 · 남은 색 지정 자리

- **색 고르기 창에 '최근 쓴 색' 줄** - 표준 색에 없는 색을 직접 고르면 다음부터 표준 색 아래 '최근 쓴 색' 줄에 나온다(8개까지 · 새 것이 앞 · 세 편집기 공용 - 브라우저에 저장 · 표준 색 줄과 같은 8칸 모양).
- **페이지 표 칸 '선 모양'의 선 색 · 시트 셀 서식 창(Ctrl+1)의 글자색 · 채우기도 공용 색 창** - 브라우저 색 창 대신. 서식 창에서는 색 창이 대화 상자 위에 뜨고, 없음을 고르면 '지정'이 꺼진다. Esc 는 색 창만 닫는다.
- 시험: page_ui_test 최근 쓴 색(페이지 · 시트) · 표 칸 선 색 · 셀 서식 창 색.

## 0.25.152 - 2026-12-06 · 페이지 - 쪽을 넘어 이어진 표에서도 열 고르기

- **표가 다음 쪽으로 이어진 조각의 위 가장자리에서도 열 · 표 전체를 고른다** - 전에는 표 맨 위에서만 됐다. 어느 쪽의 조각에서 골라도 그 열 전체(모든 쪽)가 골라지고, 끌기 · Shift+클릭 · 왼쪽 위 모서리(표 전체)도 같다.
- **다음 쪽에 되풀이된 머리글 행의 칸을 오른쪽 클릭하면 원래 머리글 칸의 메뉴** - 전에는 메뉴가 뜨지 않았다.
- 시험: page_ui_test 이어진 표 조각(열 · Shift 범위 · 모서리 · 머리글 없는 표 · 빈 행은 열 구역 아님 · 머리글 사본 메뉴 · 머리글 칸이 합쳐진 표).

## 0.25.151 - 2026-12-06 · 슬라이드 편집 화면에서 링크 Ctrl+클릭으로 이동

- **편집 화면에서 링크를 Ctrl+클릭하면 이동한다** - 다른 장(#번호 · #슬라이드 id)은 그 장으로, 웹 주소 · 메일은 새 탭. 전에는 발표 화면에서만 이동하고 편집 화면에서는 선택에 더해졌다. 링크가 걸린 요소를 선택에 더하려면 Shift+클릭. 단축키 도움말에 '링크' 줄.
- 시트 연결 표를 발표 화면에서 누르면 빈 탭('[object Object]')이 열리던 것도 막았다.
- 시험: page_ui_test 링크 Ctrl+클릭(머리 줄 작은 글 링크 3개 · 표 칸 글 링크 · 없는 장 · Shift+클릭 · 시트 연결 표 · 발표 화면).

## 0.25.150 - 2026-12-05 · 저장 단축키 다듬기 - 편집 중 Ctrl+S · Ctrl+Shift/Alt+S

- **슬라이드에서 글 상자 · 표 칸을 고치는 중에도 Ctrl+S 가 저장한다** - 전에는 편집 상자가 키를 모두 막아 저장도 안 되고 브라우저의 '페이지 저장' 창이 떴다. 이제 편집을 끝내(친 글을 반영) 저장한다. 개체는 골라진 채로 남는다.
- **Ctrl+Shift+S · Ctrl+Alt+S 는 저장하지 않는다** - 페이지 본문 · 표 칸 · 글상자, 슬라이드, 시트 격자에서 Shift · Alt 를 보지 않아 이 키도 저장하던 것을 막았다(Ctrl+S 만 저장).
- 시험: page_ui_test - 페이지 · 시트의 Ctrl+Shift/Alt+S 저장 0 · 슬라이드 글 상자 · 표 칸 편집 중 Ctrl+S 저장 1번 · 편집 중 Ctrl+Shift+S 는 편집 계속.

## 0.25.149 - 2026-12-05 · Ctrl+S 가 어디서나 저장

- **세 편집기 모두 Ctrl+S 가 초점이 어디 있든 문서를 저장한다** - 전에는 페이지는 본문 · 표 칸에서만, 시트는 격자에서 편집 중이 아닐 때만, 슬라이드는 발표 중이 아닐 때만 저장되고, 그 밖(개체를 고른 뒤 · 옆 패널 입력 칸 · 찾기 창 · 쪽 설정 · 셀 서식 창 · 시트 칸 편집 중 · 발표 중)에서는 브라우저의 '페이지 저장' 창이 떴다. 이제 한 곳(NexaShell.keys)에서 받아 한 번만 저장한다. 시트 매크로 편집 칸의 Ctrl+S 는 전처럼 매크로 적용.
- 시험: page_ui_test Ctrl+S 공용(페이지 - 개체를 고른 뒤 · 찾기 창 / 시트 - 칸 편집 중).

## 0.25.148 - 2026-12-05 · 페이지 - 지운 칸의 편집기도 정리

- **표에서 행 · 열을 지우거나 칸을 합치거나 표를 지우면, 화면에서 빠진 칸의 글 편집기도 떼어 낸다** - 전에는 지운 칸의 편집기가 남아 선택이 바뀔 때마다 계속 돌았다(0.25.147 에서 다시 그린 칸 · 글상자는 정리했고, 이번에 지운 칸까지). 지운 뒤 되돌리면 칸이 돌아오고 그 칸에 그대로 친다.
- 시험: page_ui_test 편집기 정리에 '행 지우기 뒤 듣개 = 남은 칸 수 · 되돌린 뒤 칸에 치기' 3단계.

## 0.25.147 - 2026-12-05 · 페이지 - 오래 편집해도 느려지지 않게(편집기 정리)

- **페이지 문서에서 되돌리기 · 표 고치기 · 개체 다시 그리기를 거듭해도 선택이 바뀔 때 하는 일이 늘지 않는다** - 전에는 표 칸 · 글상자가 다시 그려질 때마다 옛 글 편집기가 떼어지지 않고 남아, 선택이 바뀔 때마다 그만큼 돌았다(되돌리기 20번이면 100개 · 두 쪽에 걸친 표는 한 번에 칸 수만큼 쌓임 - 오래 편집하면 느려짐). 이제 다시 그려진 칸 · 지운 글상자의 옛 편집기를 뗀다.
- 시험: page_ui_test 되돌린 뒤 초점 묶음에 '되돌리기 20번 뒤 selectionchange 듣개 수 그대로' 2단계.

## 0.25.146 - 2026-12-05 · 페이지 - 표 칸 · 글상자 안에서 되돌린 뒤 이어 친다

- **표 칸이나 글상자 안에서 글을 치다 Ctrl+Z · Ctrl+Y 를 해도 초점과 캐럿이 그 자리에 남아, 이어 친 글자가 그대로 들어간다** - 전에는 되돌리면 칸 · 글상자가 다시 그려지며 초점이 빠져 이어 친 글자가 버려졌다. 여러 칸을 오가며 고친 뒤 되돌리면 캐럿이 되돌린 칸으로 옮겨 간다.
- **빠르게 이어 친 글의 실행 취소 묶음은 같은 자리에서만** - 전에는 1.2초 안에 다른 칸 · 글상자 · 본문으로 옮겨 친 글이 한 단계로 묶여 Ctrl+Z 한 번에 두 자리가 함께 되돌려졌다. 같은 자리에서 이어 친 글은 전처럼 한 번에 되돌린다.
- 시험: page_ui_test 되돌린 뒤 초점 · 옮겨 치기 18단계(표 칸 · 글상자 · 쉬지 않고 옮겨 친 글 - 실제 클릭 · 실제 키).

## 0.25.145 - 2026-12-05 · 페이지 - 되돌린 뒤에도 고른 개체에 키가 간다

- **페이지에서 개체를 고른 채 Ctrl+Z · Ctrl+Y 를 한 뒤에도 Delete · 화살표 · Ctrl+D · Ctrl+] 같은 개체 키가 그 개체에 간다** - 전에는 되돌린 뒤 초점이 본문으로 가서, 개체는 골라진 채 보이는데 키가 본문 글로 갔다(**Delete 를 누르면 개체 대신 본문 글자가 지워졌다**). 개체를 고르지 않았을 때(글을 치다 되돌릴 때)는 전과 같다.
- 시험: page_ui_test 겹침 순서 14단계(되돌린 뒤 다시 누르지 않고 Alt+Ctrl+] · Ctrl+] - 페이지 · 시트).

## 0.25.144 - 2026-12-05 · 개체 겹침 순서 단축키 - 세 화면 같게

- **Ctrl+] 앞으로 · Ctrl+[ 뒤로 · Alt+Ctrl+] 맨 앞 · Alt+Ctrl+[ 맨 뒤**가 페이지 개체와 시트 그림 · 도형에도 듣는다(전에는 슬라이드만). 오른쪽 클릭 메뉴와 같은 동작이고, 여럿을 고르면 서로의 순서를 지킨 채 옮긴다. 고른 개체가 있을 때만 듣는다 - 본문 · 칸 편집 중에는 그대로 글자 쪽 키다.
- **페이지: 개체 순서를 바꾸면 화면의 겹침도 바뀐다** - 전에는 메뉴로 맨 앞 · 맨 뒤를 해도 저장되는 순서만 바뀌고 화면의 겹침은 새로 고칠 때까지 그대로였다(3b10e9f).
- **시트: 이미 맨 앞(맨 뒤)인 그림을 다시 앞으로(뒤로) 보내면 아무것도 하지 않는다** - 전에는 '옮겼습니다' 알림과 빈 실행 취소 단계가 생겼다(페이지와 같게).
- 단축키 도움말: 페이지 '개체' 줄 · 시트 '그림 · 도형' 줄에 겹침 순서 키를 더했다.
- 시험: page_ui_test 겹침 순서 12단계(페이지 · 시트 - Ctrl+] · Alt+Ctrl+[ · Ctrl+Z 뒤 목록 · 화면 순서 · 겹친 자리 맨 위 · 고른 표시 / 이미 맨 앞에서 Alt+Ctrl+] = 실행 취소 단계 없음).

## 0.25.143 - 2026-12-05 · 단축키 도움말 - 세 화면 같은 창(F1)

- **단축키 도움말이 시트 · 페이지에도 생겼다**: 슬라이드에만 있던 단축키 창을 공용으로 옮겨 세 화면이 같은 창을 쓴다. **F1**(세 화면 · 글 · 칸을 편집하는 중에도) · **?**(슬라이드의 글 칸 밖에서만 - 시트 격자 · 페이지 본문에서는 글자) · **☰ 메뉴의 [단축키]**(편집기에서만)로 열고 Esc · F1 · ? · 아무 곳이나 누르기로 닫는다.
- 표는 화면마다 자기 단축키(슬라이드 20줄 · 시트 11줄 · 페이지 9줄)에 공용 줄(저장 · 되돌리기 · 요청 · 확대 · 도움말)을 더한다. 슬라이드 찾기 줄에 Ctrl+F 를 더했다.
- **편집 중에 열어도 편집이 이어진다**: 도움말은 초점을 가져가지 않는다 - 떠 있는 동안 친 글자 · Enter · 편집 키는 밑의 칸에 들어가지 않고(화살표 · PageUp/Down 은 창을 굴림), 닫으면 치던 자리에서 그대로 이어 친다(d9399ba).
- 찾기 창 · 명령 팔레트 위에서 열면 도움말이 위에 뜨고 Esc 는 도움말부터 닫는다. 확인 창이 떠 있을 때와 발표 중에는 열지 않는다.
- 엔진 갱신 알림: `nexa-keys.js` · `search.js` · `lightbox.js` 만 바뀐 엔진 갱신도 열린 편집기에 '새로 고침'을 알린다(전에는 빠져 있었다).
- 시험: common_test 159단계(+11 · 세 화면 F1 → 열림 · 줄 > 5 · 초점 그대로 / Esc / 편집 중 F1 → 'x' 안 들어감 → Esc → 이어 친 글).

## 0.25.142 - 2026-12-05 · 슬라이드 찾기 - 고른 글로 찾을 글 미리 채우기

- **슬라이드 찾기/바꾸기(Ctrl+F · Ctrl+H)가 고른 글을 찾을 칸에 미리 넣는다**: 고른 글이 한 줄 · 80자 이하이면 찾을 칸에 넣고 전체 선택한다(바로 덮어 칠 수 있게). 여러 줄이거나 80자를 넘으면 넣지 않는다(빈 칸 - 전과 같음). 고른 글이 없으면 전과 같다.
- **글 상자 · 표 칸을 편집하는 중에도 Ctrl+F · Ctrl+H 가 찾기 창을 연다**: 전에는 편집 중이면 키가 먹지 않았다. 편집 중에 고른 글을 칸에 넣고 편집을 끝낸다(고친 글은 덱에 남는다). 편집을 막 시작해 글 전체가 골라진 상태면 그 글 전체가 들어간다(76158c9 · 9db39ee).
- 미리 채우기 규칙은 화면마다 다르다(DP-P57): **슬라이드 · 페이지** = 고른 글로 덮어씀 · **시트** = 찾을 칸이 비었을 때만 지금 칸 값으로(그대로 둠 - 시트도 맞출지는 결정 대기).
- 시험: common_test 148단계(+8 · 세 화면 '찾기 미리 채우기' - 슬라이드 e1 더블클릭 → Ctrl+F = e1 글 · 전체 선택 · 초점 · 편집 끝남 / 시트 빈 칸으로 닫은 뒤 '제목' 칸 → Ctrl+F = '제목' / 페이지 낱말 더블클릭 → Ctrl+F = 고른 글).

## 0.25.141 - 2026-12-05 · 슬라이드 '모아 둔 요청' 막대 - 시트 · 페이지와 같게

- **슬라이드 요청 탭의 '모아 둔 요청' 표시가 시트 · 페이지와 같은 막대가 됐다**: 단추 줄 끝의 [요청 N개 보내기] 대신, 입력 칸 아래 막대에 "모아 둔 요청 N개" · **[요청 N개 보내기]** · **[지우기]**가 보인다. [지우기]는 확인 창(처음 초점 [취소])을 거쳐 모아 둔 요청을 모두 지운다. 수는 덱 전체 초안(요소 메모 · 영역 메모 · 탭 요청)이며 다른 장으로 넘겨도 그대로다. 모아 둔 것이 없으면 막대가 없다.
- **캔버스 아래 막대 [취소]**: 이 장에 모아 둔 요청이 있으면 전처럼 확인 없이 이 장 것만 지운다. 이 장에 없어 **다른 장의 요청까지 모두 지우게 될 때는 확인 창**을 먼저 띄운다(처음 초점 [취소] - 전에는 말없이 지웠다).
- **덱 탭 줄**: 터치패드 가로 스크롤 · 스크롤바 · 탭 보이기(scrollIntoView)로 옮긴 자리도 '사용자가 옮긴 자리'로 본다 - 전에는 끌기 · 휠 · ‹ › 만 쳐서, 머리줄 폭이 조금 바뀌면(칩이 늦게 채워질 때) 지금 탭 쪽으로 되돌아가 방금 보이게 한 탭이 달아났다(오른쪽 클릭이 빗나감). 우리가 직접 맞춘 스크롤은 자리가 실제로 바뀐 경우만 뺀다(5f50c0f · cb3d04c).
- 시험: common_test 140단계(+24 · 세 화면 같은 선택자 '모아 둔 요청 막대' #reqDrafts · #reqDraftMsg · #reqDraftSend · #reqDraftDrop · [지우기] 확인 / 슬라이드 아래 막대 [취소] - 이 장 것만 · 덱 전체면 확인 창) · reloadrace · tplrec 은 덱 · 템플릿을 읽기 전이면 그 사유를 남긴다(판정 그대로) · page_ui 공용 머리가 편집기를 읽을 때까지 기다린다(없으면 'page not loaded' 사유) · 덱 탭 오른쪽 클릭 6곳은 탭 자리가 멈춘 뒤 누르고 누른 자리를 남긴다(판정 그대로) · run_all 이 시험이 남긴 headless Chrome 을 잡는다(묶음 앞뒤 비교 - 남으면 실패 · 시작 때 앞선 잔여를 알림)와 15초 넘은 단계(SLOW)를 기록에 남긴다.

## 0.25.140 - 2026-12-05 · 요청 칸 단추 id 세 화면 같게 · 슬라이드 찾기 Esc

- **요청 칸 단추를 세 화면 같게**: 슬라이드 요청 탭의 단추 id 가 시트 · 페이지 공용 패널과 같아졌다 - `#reqHold`(모아 두기 · Enter) · `#reqSend`(바로 보내기 · Ctrl+Enter) · `#reqDraftSend`(요청 N개 보내기). 옛 `#reqAdd` · `#reqNow` 는 없다. 동작은 그대로다(슬라이드 아래 막대 `#markSend` 도 그대로).
- **슬라이드 찾기 창**: 초점이 옵션 단추(Aa · ab · .*)에 있어도 Esc 로 닫힌다(시트 · 페이지와 같게).
- 시험: common_test 116단계(+12 · 세 화면: 요청 칸 단추 id · 옵션 단추를 실제로 눌러 초점을 둔 채 Esc → 찾기 닫힘) · 슬라이드 요청 방식 단계와 reqhist_test 는 새 id 로.

## 0.25.139 - 2026-12-05 · 찾기 통일 - 세 화면 같은 옵션 · 같은 바꾸기 규칙

- **찾기 옵션을 세 화면 같게**: 페이지 찾기 줄 · 시트 찾기 상자에도 슬라이드와 같은 옵션 단추 **Aa**(대소문자 구분) · **ab**(단어 단위) · **.\***(정규식)가 생겼다. 고른 옵션은 화면마다 기억한다. 옵션을 모두 끄면 전과 같다. 정규식이 틀리면 '정규식 오류'로 알린다. 시트의 '대소문자' 체크는 Aa 단추로 바뀌었다(셀 전체 일치 · 수식 안 · 모든 탭은 그대로).
- **바꾸기 규칙을 세 화면 같게**(공용 `NexaSearch.exact`): 바꾸기는 글자 그대로 찾는다(퍼지 없음 - 슬라이드의 찾기 목록은 전처럼 퍼지). 바꿀 글도 글자 그대로 들어간다(`$&` · `$1` 을 풀지 않는다). ab(단어 단위)는 유니코드 글자 기준 - 한글에 붙은 낱말(예: '가ab')은 단어가 아니다. 페이지 표 칸 모두 바꾸기도 같은 규칙.
- 시작 페이지: 클립보드가 막혀 복사하지 못하면 브라우저 기본 입력 창 대신 공용 대화 상자에 글을 골라 둔 채 보여 준다(세션 ID · 엔진 수동 명령).
- 시험: common_test 104단계(+29 · 세 화면: Ctrl+F → 옵션 단추 세 개 · ab 결과 · .* 결과 · '(' 정규식 오류 · 옵션 끄고 Esc) · fmlref_test '고른 조각 미리 보기' 실패 때 덤프(미리 보기 상자 변화 · 선택 이벤트 시각 · 페이지 오류) · 고정 대기를 조건 대기로(판정 그대로).

## 0.25.138 - 2026-12-05 · 세션 권한 등록 화면 · 요청 방식 2단계 · 위험 확인 창 · 덱 탭 고침

- **세션 권한 등록 화면**(사용자 지시): 시작 페이지 작업 공간 줄의 🔑(관리자만) → 그 작업 공간의 웹 세션에 열 **추가 읽기 폴더**(더하기 · 폴더 고르기 · 빼기)와 **도구**(이름 · 명령 · 실행 폴더 · 같이 고정할 파일 · 인자 허용 · 등록 · 빼기)를 등록한다. 등록 뒤 파일이 달라진 도구는 ⚠ 로 보이고 [다시 고정]으로 지금 내용을 고정한다. 전역 스위치가 꺼져 있으면 안내가 나온다. 터미널 `python nexa.py session_grants …` 와 같은 함수(같은 등록 파일). 서버 API `GET/POST /api/session-grants`(관리자만 - 일반 사용자 403 · 접근 로그 `grants.<작업>` · `grants.rejected` · `grants.denied`).
- **요청 방식 통일 2단계**: 슬라이드의 요청 쓰기(메모 저장 · 모아 둔 것 보내기 · 지우기 · 바로 요청)가 시트 · 페이지와 같은 공용 요청 모듈을 쓴다(화면은 그대로). 페이지에도 **요청이 걸린 문단 표시** - 왼쪽 띠: 모아 둔 것(빨강) · 대기(노랑) · 처리 중(파랑) · 끝나면 사라짐 · 인쇄에는 없음(슬라이드의 요소 표시 · 시트의 범위 테두리와 같은 뜻).
- 요청 칸: 모아 두기 · 바로 보내기 뒤에도 초점이 칸에 남는다(슬라이드 - 이어 친 글이 사라지던 것) · 요청 탭을 다시 그릴 때(다른 탭이 요청을 바꿈) 입력 칸의 초점 · 커서 · 글을 되살린다.
- **위험한 확인 창은 처음 초점이 [취소]**(덱 삭제 · 탭 삭제 · 도구 빼기 · 사용자 삭제 · 세션 중지 · 엔진 배포 등) - 열자마자 Enter 를 눌러도 아무 일이 없다. 초점이 [취소]면 Enter = 취소.
- 덱 탭 줄: 창 · 패널 폭이 바뀔 때 지금 탭 쪽으로 튕기던 것 - 끌거나 휠로 옮겨 둔 자리는 그대로, 옮기지 않았으면 지금 탭이 보이게(0.25.136 의 튕김 고침이 폭 변화는 놓쳤다).
- 탭 제목: 알림 수 '(n)' 을 붙일 때 처음 제목으로 덮어 덱 제목이 사라지던 것 · 내가 덱 탭에서 제목을 바꾼 뒤 '밖에서 바뀐 … 다시 불러왔습니다' 알림이 뜨던 것(세 화면).
- 시험: common_test 75단계(+15 · 세 화면: 요청이 걸린 대상 표시 → 다른 탭이 지우면 사라짐 · 모아 두기 뒤 초점 + 이어 친 글 · 덱 삭제 위험 창 처음 초점 [취소] · Enter = 그대로) · session_grants_test 45사례(+12 · split_cmd · view · apply · CLI 가 같은 등록을 봄 · 허브 등록 API 관리자만 403 · 잘못된 값 400 · 접근 로그).

## 0.25.137 - 2026-12-05 · 공통화 - 요청 방식 · 확대·축소 · 대화 상자 · 작업 공간은 새 탭

- **AI 요청 방식을 세 화면 같게**(사용자 결정 - 기본 = 모아 두기): 요청 칸에서 **Enter = 모아 두기**(초안) · **Ctrl+Enter = 바로 보내기** · Shift+Enter = 줄바꿈. 모아 둔 것이 있으면 입력 칸 아래 막대 '모아 둔 요청 N개 · 요청 N개 보내기 · 지우기'. 전에 시트 · 페이지는 Enter = 바로 보내기뿐이었다. 슬라이드: '메모 남기기' → [모아 두기] · [바로 보내기] 단추와 Ctrl+Enter · '초안 N개 보내기' → '요청 N개 보내기'.
- **확대·축소 공용**(`nexa-zoom.js` · PG-013): Ctrl+휠(1.1배 · 마우스 자리 기준) · 단추 한 걸음 1.15배(시트는 전에 10%p 씩). 페이지는 Ctrl+= − 0(폭 맞춤) 1 이 새로 되고 목록에 없는 배율('NN%')도 기억한다(30 ~ 300%). 시트는 키를 받지 않는다(Ctrl+− · Ctrl++ = 행·열 지우기·넣기).
- **확인·입력 대화 상자 공용**(`nexa-dialog.js` · PG-012): 브라우저 기본 창 대신 가운데 상자 - Enter 확인 · Esc · 바깥 누름 = 취소 · Tab 은 상자 안에서만 · 닫으면 초점이 돌아간다 · 상자가 떠 있는 동안 화면 단축키(Delete · 화살표 · 시트 단축키)가 뒤에서 돌지 않는다. 옮긴 곳: 공용(덱 탭 제목 · 복제 · 삭제 · 요청 · 시점 되돌리기 · 세션 중지) · 슬라이드 3 · 시트 14(링크 · 병합 · 탭 삭제 · 표시 형식 · VBA · 중복 제거 · 텍스트 나누기 · 드롭다운 · 그림 설명) · 페이지 9(칸 나누기 · 표 크기 · 그림 설명 · 단 너비 · 링크 · 각주 · 미주 · 윗주) · 관리 화면 17(엔진 요청 · 배포 확인 · 세션 · 정리 · 샘플 · 공유 링크 · 사용자 삭제 · 권한 · 비밀번호 재설정).
- **작업 공간은 새 탭에서**(사용자 지시): 시작 페이지 목록 · 앱 메뉴(☰)의 작업 공간을 누르면 새 탭에서 열린다(멈춘 작업 공간은 '작업 공간을 여는 중…' 탭이 먼저 뜬다 · 열지 못하면 그 탭을 닫는다). Shift+누름 = 이 탭에서. 경로를 적어 열기 · 새로 만든 뒤 열기는 전처럼 이 탭에서.
- 슬라이드 찾기를 Ctrl+F 로도 연다 · Shift+Enter = 이전(시트 · 페이지와 같은 키).
- 시험: common_test 에 세 화면 같은 단계 21개(요청 방식 ①②③ 실제 키 · 덱 제목 대화 상자(오른쪽 클릭 → 항목 → Delete · Esc 가 뒤에서 돌지 않음) · Ctrl+휠 확대) - 60단계 · sheetx_test 의 + 단추 기대 210% → 230%(한 걸음 1.15배) · session_grants_test 가 이 프로세스의 agents 도 격리된 사용자 폴더를 읽게(전역 스위치를 켠 PC 에서 '전역 기본은 꺼짐'이 깨지던 것).

## 0.25.136 - 2026-12-04 · 공통화 - 내보내기 · 문서 읽기 · 패널 크기 띠 · 시트 서식 단추 · 돌림 표시

- 내보내기(세 화면 같게): 내보내는 동안 단추가 꺼지고 돌림 표시가 돈다 · 끝나면 파일을 **바로 받는다**(슬라이드도 - 전에는 ⬇ 를 눌러야 했다) · 머리줄의 ⬇ 로 방금 내보낸 파일을 다시 받는다(시트 · 페이지에도 생김 · 링크는 ⬇ 한 글자, 파일 이름은 풍선말 '다시 받기: <이름>'). 실패 알림은 '내보내기 실패: <오류> <기록>'. 도는 동안 다시 눌러도 한 번만 내보낸다(전에 페이지는 막지 않았다). 공용 모듈 `nexa-export.js`.
- 문서 읽기(세 화면 같게): 읽지 못하면 상태 '읽기 실패' + 알림 '<덱을|시트를|문서를> 불러오지 못했습니다 (<코드>)'(전에 페이지는 '열기 실패' · 슬라이드는 상태 표시 없음) · 서버에 닿지 않을 때도 같은 알림 · 페이지도 로그인이 끊기면(401) 로그인 화면으로 · 다른 종류의 문서를 열면 그 편집기로 옮기며 뒤로 가기에 남기지 않는다. 공용 `NexaDoc.read` · `accept`.
- 슬라이드 왼쪽 레일 · 오른쪽 패널 · 아래 패널의 크기 띠가 시트 · 페이지 옆 패널과 같은 공용 띠(`NexaSide.resizer`)를 쓴다 - 범위 · 두 번 눌러 처음 크기 · 기억은 전과 같다.
- 시트 도구줄: 굵게 · 기울임 · 밑줄이 슬라이드 · 페이지와 같은 글자 서식 단추('가')가 되고 **취소선 단추**가 생겼다(Ctrl+5 와 같다).
- 돌림 표시 크기를 세 화면 12px 로 맞췄다(시트 · 페이지는 10px 이었다).
- 덱 탭 줄: 다른 창 · 사람이 덱을 만들거나 제목을 바꾸면 끌어 옮겨 둔 탭 줄이 지금 탭 쪽으로 튕기던 것 - 이제 자리가 그대로이고, 덱을 바꿀 때만 새 지금 탭이 보이게 옮긴다(세 화면 · d159eba).
- 시험: 세 화면 공용 동작 시나리오 common_test(같은 단계로 세 화면 - 내보내기 진행 표시 · ⬇ · 실패 알림 · 밖의 변경 다시 읽기 뒤 실행 취소 · 덱 탭 줄 끌기 · 밖의 덱 변경 중 자리 유지 · 덱 바꾸기) · nexa_export_check 18사례 · nexa_doc_check 에 읽기 13사례 · 편집기 시험이 갈래 둘의 출력을 동시에 읽는다(차례로 읽어 한 갈래의 출력 통로가 차면 그 갈래가 통째로 서던 것 - ftbh 가 240초 상한에 걸리던 원인).

## 0.25.135 - 2026-12-04 · 시트 큰 글자 위 잘림 · 짧은 글 넘침

- 시트: 행 높이에 빠듯한 큰 글자(예: 30px 행의 16pt 굵은 제목 · 20pt 글)는 위가 잘렸다 - 줄 높이를 칸 높이에 맞춰 글자가 칸 안에 보인다(엑셀처럼). 넉넉한 칸 · 줄바꿈 칸은 전과 같다.
- 시트: 칸보다 긴데도 넘치지 않고 잘리던 짧은 글(예: 96px 열의 11pt '보통 글 gy 프로', 큰 글자 몇 자)이 이제 빈 옆 칸으로 넘친다 - '분명히 들어가는 글은 재지 않는다'의 어림을 글자 크기 기준의 위쪽 어림으로 바꿨다. 그리기 시간은 늘지 않았다(5,000행 시험).
- 시험: sheetfz_test 에 큰 글자 · 짧은 글 넘침 · 행 높이 끌기 4단계.

## 0.25.134 - 2026-12-04 · 시트 참조 테두리 · 요청 범위도 틀 고정 칸을 따라감

- 시트: 수식 참조 테두리 · 요청 범위 상자 · AI 변경 칸 · 함께 보는 사람 표시가 틀 고정된 칸을 따라간다. 스크롤 쪽 표시가 고정 칸 밑으로 들어가면 그만큼 잘리고, 다 들어가면 감춘다(전에는 내용과 같이 스크롤돼 고정된 칸을 떠났다).
- `session_grants.py`: `-W`/`--workspace` 를 하위 명령 뒤에 적어도 된다(안내문과 맞춤).
- 시험: sheetfz_test 에 참조 테두리 · 요청 범위 5단계 · session_grants_test 에 -W 앞 · 뒤.

## 0.25.133 - 2026-12-04 · 웹 세션 권한 굳히기 · 추가 읽기 폴더 · 도구 실행 · 시트 유효성 ▼ 틀 고정

- **웹 세션이 제 권한을 넓히는 길을 막음**(engine-request #33 선행 · 사용자 결정 "빈틈 먼저" - [dev/session-hardening.md](docs/dev/session-hardening.md)):
  - 권한 파일을 작업 공간 밖(`<사용자 폴더>/hub/.studio/wsettings/<작업 공간 키>.json`)에 두고 턴마다 다시 쓴다. 전에는 `out/.studio/sessions/claude-settings.json` 이라 세션이 고칠 수 있었다.
  - 세션이 고치지 못하는 파일: `nexa.py` · `.env` · `nexa-slide.json` · `nexa-slide.local.json` · `.claude/**` · 서버 상태 파일(`out/.studio/` 의 sessions · wsession.json · session.json · server.json · server.log · flush.json · 잠금). 편집 사본(`draft-<덱>.json`) · 엔진 요청 본문은 그대로 쓸 수 있다.
  - 관리 명령(auth · engine_deploy · service(url · status 제외) · update_launcher · init_workspace · share · engine_tidy · devboard · engine_regress · watch_engine_requests · server)은 웹 세션 안에서 거절된다(`sessguard`).
  - 새 실행기(`nexa.py`)는 웹 세션이면 허용 목록(`studio/agents/session_tools.json`)의 도구만 부른다. 엔진 위치는 서버가 준 것만 쓰고, `.env` 로 환경을 덮어쓰지 않는다.
  - **이미 만든 작업 공간은 `python nexa.py update_launcher` 로 실행기를 갱신해야 허용 목록이 걸린다**(그 전에도 엔진 쪽 가드는 동작). 웹 세션은 이제 `install_fonts` 를 부르지 못한다 - 글꼴 설치는 사용자가 터미널에서.
- **웹 세션 추가 읽기 폴더 · 도구 실행**(engine-request #33): 관리자가 작업 공간마다 `python nexa.py session_grants source add <폴더>` · `tool add <이름> --cwd <폴더> -- <명령>` 으로 등록한다. 전역 설정의 '추가 읽기 폴더 허용' · '도구 실행 허용'을 켜고, 세션 시작 창에서 세션마다 체크해야 열린다(관리자만 · claude 만).
  - 추가 폴더는 읽기만 한다(`--add-dir` · Read allow · Edit/Write deny).
  - 도구는 `nexa.py tool <이름>` 으로만 돈다(셸 없이 · 등록한 폴더에서). 등록 때 고정한 파일이 달라지면 실행을 거절한다(`tool repin`). 실행은 접근 로그 `tool.run:<이름>` 에 남는다.
  - 등록이 없으면 시작을 거절한다.
- 시트: 데이터 유효성 ▼ 단추 · 목록 밖 값 삼각형도 틀 고정된 칸을 따라간다(0.25.132 의 필터 단추와 같은 증상 · 같은 길).
- 시험: session_guard_test 52사례 · session_grants_test 30사례(run_all 등록) · c2 · c3 · c3b 새 권한 파일 자리 · c3 에 실제 편집 흐름 턴.

## 0.25.132 - 2026-12-04 · 시트 틀 고정 칸에서도 긴 글 넘침 · 고정된 머리글의 필터 단추

- 시트: 틀 고정된 칸에서도 긴 글이 빈 옆 칸으로 넘쳐 보인다(엑셀과 같다 · 사용자 지시). 고정 칸은 화면에 붙어 있어(sticky) 글을 칸 밖으로 내보낼 수 없으므로, 이어지는 칸마다 같은 글을 제 자리만큼 밀어 넣어 잘라 보인다(조각 · 글꼴 · 조건부 서식은 시작 칸 것). 고정 열에서 시작한 글은 고정 경계를 넘어 스크롤 쪽 칸으로 이어지고(경계선은 그대로), 스크롤 쪽 글은 고정 열로 들어가지 않는다. 고정 열의 열 머리(A·B…)는 가로로 스크롤해도 제 칸 위에 남는다(전에는 머리만 밀려 A 열 위에 D 가 보였다). 틀 고정 없는 시트는 전과 같다.
- 시트: 틀 고정된 머리글의 필터 단추(▼)가 세로 스크롤 때 머리글을 떠나 위로 올라가던 것 - 이제 머리글 칸을 따라가고, 스크롤 쪽 단추가 고정 칸 밑으로 들어가면 감춘다(사용자 지시).
- 시험: 새 시나리오 sheetfz_test 17단계(실제 휠 · 마우스 · 키 · 확대 50/150%).

## 0.25.131 - 2026-12-04 · 승인 대기 요청을 수동 세션에서도 확인 · 페이지 제목 칸 Enter

- 수동 엔진 세션(터미널 · VS Code 의 Claude Code 가 `watch_engine_requests.py --stream` 으로 큐를 맡는 경우)이 연결돼 있으면, 작업 공간 세션이 넘긴 **승인 대기** 요청도 그 세션에 알린다(`{"event":"triage"}`). 세션은 사용자에게 보이고 승인을 묻고, 사용자가 정하면 `engine_request.py approve <id>`(→ 처리 대기) 또는 `reject <id> --reply "이유"` 를 쓴다. 세션이 스스로 승인하지 않는다. 시작 페이지 서버 작업 카드에서 승인하는 길도 그대로다(먼저 정한 쪽이 이기고, 이미 정해진 요청의 approve 는 거부된다). `--no-triage` 로 이 알림을 끈다. 작업 공간 세션 안에서는 approve · reject · 승인 대기 요청의 상태 변경이 거부된다(제 요청을 스스로 승인하지 못하게). Codex 의 1회 대기 반복 모드는 승인 대기를 받지 않는다(전과 같음).
- 페이지 머리줄 제목 칸: Enter 로 바로 반영되고 Esc 로 그만둔다(전에는 다른 곳을 눌러야 반영됐다) · 최소 폭 140px(덱 탭이 넘쳐도 제목이 보이게).
- 시험: 엔진 요청 CLI 12사례(감시 알림 · approve · reject · 작업 공간 거부) · 페이지 제목 칸 실제 키.

## 0.25.130 - 2026-12-03 · 머리줄 배치를 세 화면 같게(1단계)

- 페이지 · 시트의 머리줄을 슬라이드와 같은 순서로 맞췄다: ☰ 앱 메뉴 → 덱 탭 줄 → 제목 → 빈칸 → 상태 → (시트 테마 · 글꼴 칩) → 세션 → 화면 고유 → 내보내기 → ⋯ → 패널. 상태 · 세션 칩이 오른쪽 묶음으로 가고 제목 폭을 줄여(페이지 360 → 220px · 좁으면 제목이 먼저 줄어듦 · 시트 32vw → 18vw) 덱 탭 줄이 넓어졌다(예: 1280px 창에서 시트 257 → 329px · 페이지 319 → 365px).
- 페이지에도 맨 왼쪽에 ☰ 앱 메뉴(슬라이드 · 시트와 같은 메뉴)가 생겼다.
- 시트의 '← 편집기' 링크를 뺐다 - 다른 문서로는 덱 탭 줄 · ☰ 덱 목록 · 앱 메뉴로 간다(고치던 중이면 전처럼 저장하고 떠난다).
- 시험: 페이지 · 시트 머리줄 순서 · 페이지 앱 메뉴.

## 0.25.129 - 2026-12-03 · 덱 탭 끌어서 좌우 이동 - 세 화면 같게

- 덱 탭 줄을 끌어서 좌우로 옮기기 · 세로 휠로 좌우로 옮기기가 슬라이드에서만 되던 것을 페이지 · 시트에서도 같게 했다(탭이 넘칠 때 · 끈 뒤 놓은 자리의 탭으로는 가지 않는다 · 끌지 않고 누르면 그 덱으로). 탭 글도 세 화면이 같다 - 슬라이드 탭에도 종류 기호(▭ 슬라이드 · ▦ 시트 · ¶ 페이지)가 붙는다.
- 페이지 개체를 끌어 안내선에 붙였을 때 위치가 0.1mm 어긋나던 것을 고쳤다(가로는 문서 값으로 맞춘다).
- 시험: 세 화면의 덱 탭 끌기 · 휠 · 붙음 값.

## 0.25.128 - 2026-12-03 · 끌 때 안내선·붙음을 페이지 · 시트에도(공통화 9단계)

- 슬라이드에만 있던 끌기 안내선을 페이지 개체(도형 · 글 상자 · 그림)와 시트 그림 · 도형에도 넣었다. 끌면 다른 개체의 왼쪽 · 가운데 · 오른쪽(위 · 가운데 · 아래)에 화면 6px 안에서 붙고 빨간 점선 안내선이 보인다. 페이지는 본문 영역의 왼쪽 · 가운데 · 오른쪽에도 붙는다. 끄는 중에 Ctrl 을 잡으면 붙지 않고, Shift 로 한 축만 움직일 때 잠긴 축은 붙지 않는다. 놓으면 안내선은 사라지고 인쇄 · 내보내기에는 들어가지 않는다. 크기 조절 · 회전 · 화살표 밀기는 전과 같다.
- 고침: `/api/version` 을 문서 id 없이 부르면 내부 오류 문구가 응답으로 나가던 것 → 400 과 안내(`/api/version/<id>`).
- 시험: 페이지 개체 안내선(실제 마우스) · 시트 도형 붙음.

## 0.25.127 - 2026-12-03 · 슬라이드 끌기 안내선 계산을 공용 모듈로(공통화 8단계 첫 조각)

- 슬라이드에서 요소를 끌 때 다른 요소 · 슬라이드 가운데 · 가장자리에 붙는 계산을 페이지 · 시트와 같은 공용 함수(`NexaObjects.guideSnap`)로 바꿨다. 보이는 동작은 같다(같은 좌표에 붙고 같은 안내선이 그려진다).
- 시험: 슬라이드 끌기의 안내선 · 붙음을 실제 마우스로 확인하는 시험을 새로 넣었다(다른 요소에 붙음 · 격자와 겹칠 때 · Shift 한 축 · 범위 밖 · Ctrl 자유 · 가장자리 · 여럿 끌기). 전의 안내선 시험은 끌기가 실제로 일어나지 않아 늘 통과하던 것을 고쳤다. 범위 선택 · Delete · 변의 격자 붙음 · 선 끝점 · 묶음 크기 조절도 지금 동작을 시험으로 남겼다.

## 0.25.126 - 2026-12-03 · 슬라이드 선·화살표 속성도 공용 칸으로(공통화 7단계) · 속성 패널 숫자 칸 Enter

- 슬라이드 선 · 화살표의 속성 절이 페이지 · 시트 선과 같은 칸이다: 선(실선 · 긴 점선 · 점선) → 선 색(검정 = 기본 색 · [색…] 에 템플릿 색 토큰) → 선 굵기(가늘게 · 보통 · 굵게) → 굵기(px · 기본 2), 그 뒤 슬라이드 고유 '머리'. 전의 '파선'은 '긴 점선'으로 이름이 바뀌었다(값은 같다). 같은 종류 여러 개에 한 번에 걸린다.
- 슬라이드 속성 패널의 숫자 칸(위치 · 크기 · 회전 · 글자 크기 · 굵기 · 투명도 등)이 Enter 로 바로 반영된다(페이지 · 시트와 같다). 전에는 다른 곳을 눌러야 반영돼 그 누름이 한 번 먹히거나, 슬라이드 요소를 바로 누르면 입력 값이 사라졌다. Enter 뒤에는 화살표 · Delete · Ctrl+Z 가 고른 요소에 바로 걸린다.
- 시험: 슬라이드 실제 키 · 누름(숫자 칸 Enter · 다음 요소 첫 누름 · 선 칸 · 끝점 그대로 · 머리).

## 0.25.125 - 2026-12-03 · 슬라이드 속성 패널 면·테두리를 페이지 · 시트와 같은 칸으로(공통화 6단계)

- 슬라이드 속성 패널의 **면·테두리** 절이 페이지 · 시트 도형 속성과 같은 이름 · 순서 · 단추를 쓴다: 채움(없음 · 흰색 · 회색 · 노랑 · [색…]) → 채움 투명도(%) → 선(없음 · 실선 · 긴 점선 · 점선) → 선 색 → 선 굵기(가늘게 · 보통 · 굵게) → 굵기(px) → 모서리(토큰) → 그림자, 그 뒤 효과. [색…] 창에는 템플릿 색 토큰이 함께 나오고 고르면 토큰 이름으로 저장된다. 여러 요소를 고르면 같은 종류에 한 번에 걸린다(잠긴 요소는 빼고). 그라데이션 채움은 꺼진 '그라데이션' 단추로 보이고 다른 칸을 바꿔도 그대로 남는다(색 · 없음을 고르면 단색 · 없음).
- 고침: 선이 없는 요소에서 '실선'을 골라도 테두리가 생기지 않던 것 · 선 색 '검정'을 골라도 지금 색이 남던 것(오른쪽 메뉴도 같다).
- 슬라이드에만 있는 것: 굵기 단위 px · 선 투명도 칸 없음 · 회전은 위치·크기 절 · 모서리는 토큰. 선·화살표 절 · 서식 줄 · 회전·뒤집기 · 효과는 아직 슬라이드 고유.
- 시험: 슬라이드 실제 누름(칸 구성 · 실선 · 검정 · 굵게 · 그라데이션 유지). 바뀐 칸에 맞춰 그림자 · 채우기 [색…] 시험의 표식을 고침(판정은 그대로).

## 0.25.124 - 2026-12-03 · 시트 - 메뉴를 Esc 로 닫은 뒤 화살표가 셀로

- 시트에서 셀 · 행 · 열 머리 · 도형의 오른쪽 클릭 메뉴를 Esc 로 닫은 뒤 화살표 · Enter 가 셀을 옮기지 않던 것(오른쪽 클릭이 초점을 화면 밖으로 떨어뜨림)을 고쳤다 - 메뉴를 닫으면 격자가 초점을 다시 받는다. 도형을 고른 채면 화살표는 전처럼 도형을 민다. 수식 줄 · 찾기 창 · 옆 패널 입력 칸 · 단추에 초점이 있던 메뉴는 그 초점을 그대로 둔다. 바깥을 눌러 닫을 때는 전과 같다.
- 시험: 시트 셀 · 열 머리 메뉴 → Esc → ↓ 실제 키.

## 0.25.123 - 2026-12-03 · 공용 메뉴 키 이동(세 화면)

- 오른쪽 클릭 메뉴 · 단추 메뉴를 키로: ↓ ↑ = 항목 짚기(끝에서 돎 · 꺼진 항목 건너뜀) · Home/End · Enter = 짚은 항목 실행 · → = 묶음 열기 · ← = 묶음에서 돌아가기 · Esc = 닫기. 페이지 · 시트 · 슬라이드가 같다. 메뉴가 열려 있으면 ↓ ↑ 는 메뉴가 받는다(전에는 화면으로 가서 표 칸 · 시트 셀 · 슬라이드 요소가 움직였다). 키로 짚지 않았으면 Enter · → · ← · Home · End 는 전처럼 화면 몫이다. 메뉴 안 입력 칸(언어 찾기 등) · 한글 조합 중 · Ctrl · Alt · Shift 와 함께 누른 키는 받지 않는다.
- 시트 목록(▼ · Alt+↓)도 ↓ ↑ 로 고르고 Enter 로 넣는다(엑셀과 같다).
- 시험: 페이지 표 메뉴 키 · 시트 목록 실제 키.

## 0.25.122 - 2026-12-03 · 페이지 표 - 칸마다 여백

- 칸마다 여백: 속성 탭 칸 절 [칸 여백(mm)] - 고른 칸(한 칸 · 범위 · 떨어진 칸)에만 0~10mm 여백을 준다(네 변 같게 · 표의 칸 여백을 덮어씀). 비우면 표의 칸 여백을 따른다. 내용에 맞춤 · 행 높이 · 세로 맞춤 · 합친 칸 · 쪽을 넘는 표 · 인쇄 · 다단에서도 같다. Word 로 내보내기(tcMar) · 가져오기도 같다(Word 에서 네 변이 서로 다른 칸 여백은 읽지 않는다).
- 시험: 화면 시험에 칸 여백 입력 · 형식 검사 · Word 출력 · 가져오기 · 화면 규칙. 허브 스모크의 '지난 배포' 배지 단계가 엔진 브랜치 상태(이미 main 에 들어간 커밋)에 따라 흔들리던 것을 고쳤다.

## 0.25.121 - 2026-12-03 · 페이지 표 - 떨어진 칸 여러 개 고르기 · 표 들여쓰기

- 떨어진 칸 고르기: Ctrl+누름으로 칸을 하나씩 더하거나 뺀다(워드와 같다). 고른 칸에 글자 서식 · 칸 채우기 · 테두리(칸마다) · Delete · 복사 · 잘라내기가 걸리고, 행 · 열 넣기 · 지우기는 누른 칸의 한 줄에만. 합치기는 직사각형일 때만. Shift+누르기 · 끌기로 보통 범위로 돌아가고 Esc · 글자 입력으로 풀린다.
- 표 들여쓰기: 속성 탭 표 절 [들여쓰기(mm)] - 왼쪽 정렬 표를 왼쪽에서 띄운다(본문 너비 표는 오른쪽 끝을 본문에 맞춰 좁아지고, 너비 % 표가 넘치면 본문 안으로 줄인다 · 가운데 · 오른쪽 정렬이면 무시). 다단 문서의 단 안에서도 같다. Word 로 내보내기(tblInd) · 가져오기도 같다(Word 의 0.5mm 미만 · 음수 · 가운데 정렬 표의 들여쓰기는 읽지 않는다).
- 시험: 화면 시험에 떨어진 칸 · 들여쓰기 입력 · 모형 검사 · Word 출력 · 가져오기 · 화면 규칙.

## 0.25.120 - 2026-12-03 · 오른쪽 메뉴 - Esc 로 닫기 · 묶음 하위가 누른 자리 곁에

- 세 화면의 오른쪽 메뉴 · 넘침(⋯) 창 · [표] 격자 창을 Esc 로 닫는다 - 메뉴만 닫히고 뒤의 상태(표 칸 범위 · 개체 선택 · 시트 칸 선택 · 슬라이드 선택)는 그대로다. 메뉴가 없을 때의 Esc 는 전과 같다(범위 풀기 · 선택 풀기 · 끌기 · 회전 취소).
- 묶음을 누르면 하위 항목이 누른 묶음의 높이에서 뜬다(화면 아래쪽에서 위로 뒤집혀 열린 메뉴에서도 누른 자리 곁 · 화면 밖으로 안 나감). '‹' 로 돌아가면 원래 자리.
- 고침: 묶음을 연 뒤 Esc 로 닫으면 칸의 입력 초점을 잃던 것(이어서 친 글자 · Esc 가 칸으로 안 가던 것).
- 시험: 화면 시험에 범위 → 메뉴 → Esc → 범위 그대로 · 묶음 → Esc → 범위 그대로 · 메뉴 없을 때 Esc.

## 0.25.119 - 2026-12-02 · 페이지 표 메뉴를 묶음으로 짧게

- 표 칸 오른쪽 메뉴: 맨 위에 자주 쓰는 것(행 · 열 넣기 · 지우기 · 합치기 · 칸 나누기 · 머리글 행)만 두고 나머지는 묶음 5개(고르기 · 옮기기 · 모양 · 정렬 · 표)로 - 묶음을 누르면 같은 자리에서 그 항목들로 바뀌고 '‹ 이름'을 누르면 돌아온다. 메뉴가 짧아져 작은 창에서도 스크롤 없이 보인다(약 30개 → 19줄).
- 공용 메뉴에 묶음 항목을 넣을 수 있게 했다(세 화면 공용 - 묶음을 쓰지 않는 다른 메뉴는 그대로).
- 시험: 묶음 안으로 들어간 항목을 누르는 화면 시험은 묶음을 먼저 열도록.

## 0.25.118 - 2026-12-02 · 페이지 표 - 행 · 표 위아래로 옮기기

- 행 옮기기: 칸에 커서를 두고 Alt+Shift+↑/↓(워드와 같은 키) 또는 칸 메뉴 '행 위로 · 아래로 옮기기' - 이웃 행과 자리를 바꾸고 커서는 같은 칸에 남는다. 행 높이 · 칸 테두리 · 글은 행을 따라가고, 머리글 표시는 자리에 남는다(맨 위로 올라온 행이 머리글). 세로로 합친 칸이 걸친 행은 알림만 띄우고 그대로.
- 표 옮기기: 칸 메뉴 '표 위로 · 아래로 옮기기' - 앞 · 뒤 블록(문단 · 그림 · 다른 표 · 구역 나누기)과 한 칸씩 자리를 바꾼다(문단에 매인 도형은 그 문단과 같이 · 처음 · 끝이면 꺼짐).
- 시험: 화면 시험에 실제 키 행 옮기기 · 머리글 자리 · 메뉴로 표 옮기기 · 실행 취소.

## 0.25.117 - 2026-12-02 · 페이지 표 '내용에 맞춤' · 엑셀 가져오기가 Excel 을 남기던 것

- 속성 탭 표 절 [내용에 맞춤](열 너비 고르게 앞 · 워드의 자동 맞춤): 열마다 가장 긴 글이 한 줄에 들어가는 너비로 - 다 더해 본문보다 좁으면 표 너비도 줄이고, 넘으면 표는 본문 너비에 맞추고 짧은 열은 제 너비 · 긴 열들이 남은 너비를 글 길이 비율로 나눈다(긴 글만 줄이 바뀐다). 합친 칸은 재지 않는다 · 칸 여백 · 테두리 · 글자 크기 · 다단의 좁은 단도 반영.
- 고침: 그림 · 도형이 든 엑셀 파일을 가져올 때 도형을 떠내려고 띄운 Excel 이 창 없이 남을 수 있던 것 - 띄운 Excel 을 기억해 끝에서 그것만 정리하고(시간 상한 · 실패 때도), 서버 로그에 한 줄씩 남긴다.
- 시험: 화면 시험에 내용에 맞춤(줄어듦 · 다시 눌러도 같음 · 실행 취소).

## 0.25.116 - 2026-12-02 · 페이지 표 - 위 표와 합치기

- 표 칸 오른쪽 메뉴 '위 표와 합치기'(여기서 표 나누기 바로 아래): 바로 위 블록이 표이거나 빈 문단 하나를 건너 표이고 열 수가 같으면, 이 표의 행을 위 표 아래에 붙인다(표 나누기의 반대). 너비 · 테두리 · 스타일 · 열 너비는 위 표 것, 붙는 행의 머리글 표시는 지운다. 사이에 글 · 그림이 있거나 열 수가 다르면 꺼진다.
- 고침: 사이 빈 문단에 매인 도형 · 글 상자는 앞 문단에 다시 매어 사라지지 않는다(문단 지우기와 같은 규칙 · 그래서 화면 자리가 위로 옮겨질 수 있다) · 옮길 문단이 하나도 없으면 합치지 않고 알린다.
- 행 높이 고르게 단추 설명을 실제 동작(가장 높은 행에 맞춤)대로.
- 시험: 화면 시험에 표 나누기 → 합치기 = 원래 표 · 꺼지는 경우 · 실행 취소.

## 0.25.115 - 2026-12-02 · 페이지 표 - 복사한 표의 합친 칸을 그대로

- 엑셀 · 워드 · 웹에서 복사한 표를 본문에 붙여 새 표를 만들면 합친 칸(가로 · 세로 · 둘 다)도 합친 채로 들어온다(전에는 풀려서 왼쪽 위 칸에만 글). 표 끝을 넘는 세로 합침은 표 끝까지, 20열 · 200행 한도를 넘는 합침은 한도까지.
- 페이지 표의 칸 범위를 복사하면 HTML 에 합친 칸이 colspan · rowspan 으로 적혀, 워드 · 웹 · 다른 페이지 문서에 붙일 때 같은 모양이 된다(탭 구분 글은 전과 같은 네모).
- 표 칸 안에 붙일 때는 전과 같다(합침 없이 칸마다 채움).
- 시험: 화면 시험에 합친 칸 표 붙이기 · 범위 복사 HTML · 칸 안 붙이기.

## 0.25.114 - 2026-12-02 · Word 가져오기 - 표 머리글 색 · 줄무늬를 표 속성으로

- Word 문서를 가져올 때 머리글 행 칸이 모두 같은 색이면 표의 '머리글 색'으로, 본문 둘째 · 넷째 … 행이 모두 옅은 회색(#f5f5f5)이면 '줄무늬'로 읽는다(전에는 칸마다 채우기로 들어와 표 스타일 '줄무늬' 켜짐이 풀렸다). 한 칸만 칠한 표 · 머리글 칸 색이 서로 다른 표는 전처럼 칸 채우기.
- 고침: 표 스타일 켜짐을 값으로 판정 - Word 에서 가져온 '굵은 선' 표나 선 굵기를 먼저 · 색을 나중에 바꾼 표에서 '굵은 선'이 안 켜지던 것.
- 알아 둘 것: 본문이 1행뿐인 줄무늬 표는 가져오면 줄무늬 표시가 사라지고(보이는 차이 없음), 손으로 둘째 · 넷째 행을 #f5f5f5 로 칠한 표는 줄무늬로 읽힌다(모양 같음).
- 시험: 가져오기 접기 규칙(스타일 5가지 왕복 · 두 번 왕복 · 접지 않을 것 · 알려진 한계) · 화면 스타일 켜짐(굵기 먼저 순서).

## 0.25.113 - 2026-12-02 · 고침 - 표 칸 빈 자리 누름 · 끌기 중 Esc · 슬라이드 메뉴 표시

- 페이지 표: 높이를 키운 행에서 칸의 글 아래 빈 자리를 눌러도 그 칸 글 끝에 커서가 들어간다(전에는 칸에 들어가지 않고 속성 탭이 '문단'에 머물렀다). 빈 자리에서 끌기 · Shift+누르기로 칸 범위도 고른다.
- 페이지 표: 열 너비 · 행 높이를 끄는 중에 Esc 를 누르면 취소된다(원래 값 · 실행 취소 기록 없음).
- 슬라이드 요소 메뉴: 그라데이션 채움 요소에 '채움 없음' ✓ 이 잘못 뜨던 것 · 잠긴 요소만 골랐을 때 순서 · 채움 · 선 · 회전 · 그림자 항목이 꺼진다(복제 · 복사는 그대로 · 잠긴 요소와 안 잠긴 요소를 같이 고르면 안 잠긴 요소에만).
- 시험: 화면 시험에 표 칸 빈 자리 누름 · 끌기 중 Esc 취소 · 슬라이드 그라데이션 메뉴 표시 · 잠긴 요소 메뉴.

## 0.25.112 - 2026-12-02 · 세 화면의 도형 속성 · 개체 메뉴 · 회전 손잡이를 한 기준으로 · 페이지 표 행 높이 끌기 · 표 스타일

사용자 지시 "동작, 모양, 기능, 순서, 배치 등 모두 동일하게 구성되도록 공통화 계속 진행"의 2~5단계와 페이지 표 6·7차.

- **도형 속성 칸 공용**: 페이지 도형과 시트 도형의 속성 칸이 같은 순서 · 같은 단추다(채움 → 채움 투명도 → 선 → 선 색 → 선 굵기 → 선 투명도 → 회전 → 모서리 → 그림자). 색을 바꿔도 투명도는 그대로.
- **개체 오른쪽 메뉴 공용**: 페이지 개체(도형 · 글 상자 · 선 · 그림) · 시트 그림 · 도형 · 슬라이드 요소의 메뉴가 같은 순서다(복제 · 지우기 → 순서 4가지 → 채움 → 선 → 회전 · 그림자 → 화면 고유 항목 → 속성…). 페이지에 복제 · 앞뒤 순서 · 속성…, 시트에 채움 · 선 · 회전 · 그림자 · 뒤집기가 새로 생겼다. 슬라이드 메뉴의 '삭제'는 '지우기'로.
- **슬라이드 회전 손잡이**: 페이지 · 시트와 같은 손잡이 · 같은 규칙(1° · 0 · 90 · 180 · 270 ±3° 붙음 · Shift 15° · Esc 취소). 돌린 요소의 선택 상자와 손잡이가 같이 돌고, 크기 조절은 요소 축 기준(반대쪽 모서리 제자리).
- **페이지 표 행 높이 끌기**: 행 아래 선(±3px)에서 커서가 ↕ 로 바뀌고 끌면 그 행의 최소 높이가 된다(열 경계와 만나는 자리는 열 너비가 먼저 · 글 높이보다 작아지지 않음 · Word 로 내보내도 같은 높이).
- **표 스타일**: 속성 탭 표 절에서 기본 · 줄무늬 · 옅은 선 · 굵은 선 · 선 없음을 한 번에 고른다(지금 모양과 같은 것이 켜짐).
- 고침: 칸 범위 복사의 칸 안 줄바꿈이 엑셀에서 아래 행으로 나뉘던 것(이제 한 칸) · 범위를 고른 채 한글을 치면 범위가 안 풀리던 것.
- 시험: 슬라이드 회전 손잡이(실제 마우스) · 페이지 표 행 높이 끌기 · 표 스타일 · 범위 복사 줄바꿈 · 한글 조합. 도형 속성 칸 표식이 바뀐 시험(페이지 옆 패널 · 시트 도형 속성)은 새 표식으로(판정은 그대로).

## 0.25.111 - 2026-12-02 · 페이지 표를 워드처럼 다루기

사용자 지시 "표로 동작하지 않아. 워드의 표 관리 기능을 모두 구현해줘 · 행, 열 선택도 가능하도록 하고, 셀도 다중셀 선택이 되도록"의 1~5차.

- **고르기**: 표 왼쪽 바깥(행) · 위쪽 바깥(열) · 왼쪽 위 모서리(표 전체)에 마우스를 대면 커서가 바뀌고, 누르면 그 줄을 고른다. 끌면 여러 줄 · Shift+누르기로 이어 고르기. 범위는 또렷한 파란 채움(글 초점 테두리와 구별).
- **키**: 칸 끝에서 화살표 = 옆 칸 · Shift+화살표 = 칸 범위 · 마지막 칸 Tab = 새 행 · Delete = 고른 칸 글 비우기(실행 취소 한 번에 돌아옴) · Esc = 범위 풀기 · Ctrl+A = 칸 → 표 전체. 범위에서 Ctrl+B · I · U · 서식 단추 · 정렬 · 스타일은 고른 칸 모두에. 범위 중 글자를 치면 범위를 풀고 그 칸에 친다.
- **클립보드**: 고른 칸 복사 · 잘라내기 = 탭 구분 글 + HTML 표(엑셀 · 워드에 표로 붙음). 칸에 붙이면 엑셀 · 워드 · 웹 · 다른 표의 범위를 칸마다 채운다(행이 모자라면 늘림 · 넘치는 열은 알림 · 합친 칸은 풀어 읽음 · 값 하나를 범위에 붙이면 범위 채우기). 본문에 표를 붙이면 새 표.
- **표 넣기 · 바꾸기**: [표] 단추 = 격자(8×10)에서 끌어 크기 고르기 · 크기 직접 입력 · 고른 문단을 표로(칸 = 탭). 열 기준 정렬(오름 · 내림 - 수는 수로 · 빈 칸은 아래 · 머리글 행 그대로 · 합친 칸이 있는 표는 막음) · 표를 글로 · 여기서 표 나누기(세로로 합친 칸이 걸치면 막음) · 행 높이 고르게(가장 높은 행에 맞춤 - 다시 눌러도 같음).
- **합친 칸**: 합친 칸이 있는 표에서도 열 넣기 · 지우기 · 행 지우기(걸친 칸은 넓히고 · 좁히고 · 아래 행으로 옮김 - 전에는 막혔다) · 칸 나누기 N×M(워드의 셀 분할 - 합치지 않은 칸도).
- **테두리 및 음영**: 표 선 굵기 · 색 · 칸 여백(mm) · 줄무늬 · 머리글 색 · 칸 테두리를 변마다 굵기 · 색 · 종류(실선 · 긴 점선 · 점선 · 두 줄)로, 고른 범위의 바깥 · 안쪽 · 모두 · 위 · 아래 · 왼쪽 · 오른쪽에. Word 로 내보내기 · 가져오기도 같다(새 필드를 안 쓴 표의 Word 출력은 전과 같음).
- 고침: 범위 Ctrl+B · I · U 가 아무 칸에도 안 걸리던 것 · 행 높이 고르게가 평균을 써서 내용이 많은 행이 그대로 남던 것.
- 시험: 화면(실제 마우스 · 키) 워드식 표 49단계 · 모형 검사 · Word 출력 · 가져오기 왕복 · 화면 규칙(5차 필드).

## 0.25.110 - 2026-12-02 · 내부 정리 - 회전 손잡이를 공용 모듈 하나로

- 페이지 · 시트의 회전 손잡이 끌기를 공용 `nexa-objects.js` 의 `rotator` · `rotAngle` 하나로 옮겼다(사용자 지시 "동작 · 모양 · 기능 · 순서 · 배치 등 모두 동일하게 구성되도록 공통화 계속 진행"의 1단계). **보이는 동작은 같다** - 실제 마우스로 같은 동작을 고치기 전 판과 나란히 돌려 값이 모두 같음을 확인(90° 붙음 · Shift 15° · 위쪽 → 0 · Esc · 틀 고정 · 확대 · 글 뒤 개체 · 여럿 중 하나 · 실행 취소).
- 시험: `nexa_objects_check` 회전 각도 4사례.

## 0.25.109 - 2026-12-01 · 시트 도형을 저장할 때 형식 검사

- **시트 도형은 저장할 때 형식을 검사한다**(PG-129): 편집기 저장(통째 · 병합 · 작업 단위)과 AI 세션의 `save_deck` 이 같은 검사(`sheet_doc.validate`)를 쓴다. 틀린 도형이 있으면 저장하지 않고 이유를 알린다("시트 형식 아님 - 탭 S 도형 shape1: shadow = true"). 그림 · 옛 항목 · 모르는 종류 · 도형의 모르는 필드는 보지 않아 기존 문서는 그대로 열리고 저장된다(등록된 작업 공간의 시트 문서 48개 · 도형 26개 모두 통과).
- 편집기에서 만드는 도형 값은 모두 통과한다(넣기 · 속성 탭의 모든 칸 · 손잡이 · 회전 · 이름 · 복제 · 순서 · 지우기 · 실행 취소 · 행·열 삽입·삭제를 실제 화면에서 확인).
- 시험: 새 `sheet_doc_test`(통과 · 거절 사례 · 서버 저장 세 경로 400 · save_deck).

## 0.25.108 - 2026-12-01 · 시트에서 돌린 도형의 손잡이를 잡을 수 있게

- **고친 결함 - 시트에서 돌린 도형의 크기 손잡이를 마우스로 잡을 수 없던 것**: 돌린 도형에서는 손잡이 상자가 도형 아래에 깔려, 손잡이를 누르면 도형이 눌렸다(크기 조절이 안 되고 Shift 로 누르면 고르기가 풀림). 이제 30° · 90° · 200° 처럼 돌린 도형도 손잡이 8개와 회전 손잡이가 모두 잡히고, 회전 없는 도형처럼 고정 칸 · 열 머리글 위에 보인다(메뉴 · 셀 편집 칸은 손잡이보다 위).
- 시험: `sheetx` 돌린 도형 손잡이 - 손잡이 가운데의 맨 위 요소가 손잡이인지(elementFromPoint) · 실제 마우스로 좌표를 눌러 끌기(요소에 직접 보내는 합성 이벤트로는 이 결함을 못 잡았다).

## 0.25.107 - 2026-12-01 · 선 · 화살표를 Shift 로 끌면 각도 유지

- **선 · 화살표의 끝 손잡이를 Shift 로 끌면 각도를 지킨다**(시트 · 페이지 - 공용 `nexa-objects.js`): 가로선은 가로로만 · 세로선은 세로로만 · 기운 선은 같은 기울기로 길이만 바뀐다. Shift 없이 끌면 전처럼 자유롭게. 다른 도형(Shift = 비율) · 그림(Shift = 비율 풀기) · 돌린 도형 · 슬라이드는 그대로.
- 시험: `nexa_objects_check` 선 4사례 · `sheetx` Shift 가로선 끌기(실제 마우스).

## 0.25.106 - 2026-12-01 · 시트 도형을 엑셀에서도 제 모양으로(타원 · 둥근 모서리 · 회전 · 투명도 · 그림자)

- **엑셀로 내보낸 시트 도형이 제 모양**(PG-129): 전에는 모두 사각형 글 상자였다 - 이제 타원 · 둥근 모서리(모서리 크기 그대로) · 회전 · 채움·선 투명도 · 그림자가 엑셀에서도 보인다. 엑셀에서 열어 확인(복구 창 없음 · .xlsm 의 매크로 그대로 · 엑셀에서 다시 저장해도 같음).
- **고친 결함**(검증 중 발견): ① 45°~134° · 225°~314° 로 돌린 도형의 가로 · 세로가 엑셀에서 뒤바뀌던 것 ② 그 고침 뒤 그림과 도형이 같은 탭에 있으면 내보내기가 오류로 멈추던 것 - 모두 고쳤고, 예상 밖의 경우에는 도형을 사각형 글 상자로 두고 내보내기는 끝낸다.
- 한계: 45°~134° · 225°~314° 로 돌린 도형은 엑셀에서 칸과 같이 움직이지 않는다(절대 자리). 선 · 화살표는 여전히 빠지고, 엑셀에서 가져오면 도형은 없다(가져오기는 그림만).
- 여럿 고른 속성 탭 머리: 모두 도형 "도형 N개" · 모두 그림 "그림 N개" · 섞임 "그림·도형 N개" · 요청 단추 "고른 N개에 요청". 도형만 고른 오른쪽 메뉴에서는 "원래 크기" · "대체 텍스트…"를 뺐다.
- 시험: `sheet_roundtrip` 도형 표현(여러 탭 순서 · 그림과 섞임 · 모서리 크기 · 회전 · 투명도 · 그림자 · 글 · 도형 없는 문서는 그대로 · 수가 다르면 안 고침 · 회전 앵커 12각도).

## 0.25.105 - 2026-12-01 · 시트 도형 선 · 화살표

- **시트에 선 · 화살표**(PG-129 2단계): 셀 오른쪽 메뉴 "도형 넣기 - 선" · "도형 넣기 - 화살표"(가로 160px). 페이지의 선 · 화살표와 같은 필드 - 끝점까지의 가로 · 세로(한쪽은 0 가능) · 기울기 뒤집기(↗) · 선 색 · 굵기 · 종류(실선 · 긴 점선 · 점선) · 투명도. 채움 · 회전 · 모서리 · 그림자 · 글은 없다.
- 조작: 선 위아래 6px 안을 누르면 고른다 · 끌어 옮기기 · 손잡이는 끝 하나(오른쪽 아래)로 길이·기울기 · 화살표 키(Shift = 8px) · Ctrl+D · Delete · 실행 취소. 속성 탭에서 선 ↔ 화살표만 바꾼다(닫힌 도형과는 서로 바꾸지 않는다).
- **고친 결함**(검증 중 발견): 높이 0 인 가로선 · 폭 0 인 세로선이 화면에 그려지지 않던 것(그림 상자가 1px 보다 작아 브라우저가 칠하지 않음) - 메뉴로 넣은 선이 넣자마자 안 보였다. 선 굵기만큼 여유를 둔 상자로 그린다.
- 엑셀로 내보낼 때 선 · 화살표는 **빠진다**(알려진 한계 - XlsxWriter 에 선 도형이 없다). 같은 탭의 다른 도형 · 그림은 그대로.
- 시험: `sheetx` 선 · 화살표 7단계(실제 마우스로 누르기 · 끝 손잡이 끌기 · 속성 · 지우기 · **그림 상자 크기 ≥ 1px** - 같은 종류가 다시 빠지지 않게) · `sheet_roundtrip` 선은 내보내지 않음(한계). 시험 도구 `smoke.js` 가 그 자리에서 계산한 좌표로 실제 마우스 이벤트를 보낼 수 있다(`cdpJs`).

## 0.25.104 - 2026-12-01 · 시트 메뉴 뒤 격자 초점

- **시트 메뉴 항목을 고른 뒤 바로 Ctrl+Z · 화살표 · 글자 입력이 먹는다**: 전에는 메뉴 단추가 사라지며 초점이 body 에 남아 행 · 열 삽입 · 병합 · 서식 지우기 · 도형 넣기 같은 항목 뒤 키가 아무 일도 하지 않았다(격자를 한 번 눌러야 했다). 항목 실행 뒤 초점이 아무 데도 없으면 격자로 돌려준다 - 메모 · 탭 이름 · 요청 글 칸처럼 입력 칸을 연 항목, 다음 메뉴를 여는 항목은 그대로.
- 시험: sheetx '행 삽입이 도형 고정 칸도 옮김'을 격자를 누르지 않고 바로 Ctrl+Z 로.

## 0.25.103 - 2026-12-01 · 행·열 작업이 그림·도형도 같이 옮김

- **행·열 삽입·삭제 때 그림·도형의 고정 칸(`drawings[].at`)도 옮긴다**(PG-129 - 전에는 칸만 옮겨 가고 그림·도형은 제자리에 남았다). 화면(`shiftAxis`)과 서버 구조 작업(`sheet_struct.shift` - 동시 편집)이 같은 규칙: 삽입 자리 이후면 밀리고, 삭제 뒤면 당겨지고, **고정 칸 줄이 지워지면 지운 자리의 첫 줄에 붙이고 그 방향의 칸 안 위치(행이면 `dy` · 열이면 `dx`)를 지운다**. `at` 이 없던 항목은 A1 로 보고 옮긴 값을 적는다. 다른 탭은 그대로 · Ctrl+Z 로 `at` · `dx` · `dy` 까지 돌아온다.
- 여럿 고른 오른쪽 메뉴 머리글: 모두 도형 "도형 N개" · 모두 그림 "그림 N개" · 섞이면 "그림·도형 N개".
- 시험: sheet_struct 골든 사례 7개(행 삽입 앞/뒤 · 열 삽입 · 행 2~3 삭제 · 고정 칸 행/열 삭제 · 1행 삭제) · sheetx(메뉴 '위에 행 2개' → 도형 at · 화면 px · Ctrl+Z).

## 0.25.102 - 2026-12-01 · 시트 도형 회전 손잡이 · 두 번 누르기 · 문구

- **시트 도형 회전 손잡이**(PG-129): 도형 하나를 고르면 위쪽 가운데 바깥(−22px)에 둥근 손잡이(손잡이 상자와 같이 돈다 · 그림 · 여러 개 · 안 고름이면 없음). 페이지와 같은 규칙 - 1° 단위 · 0 · 90 · 180 · 270 근처 3° 는 붙음 · Shift = 15° · Esc = 그만(고르기 유지) · 놓으면 `rot`(0 이면 필드 삭제) · Ctrl+Z 한 번. 손잡이를 눌러도 칸 고르기 · 셀 편집은 그대로. 확대 · 틀 고정 · 1행에 붙은 도형(손잡이가 열 머리 위)도 된다.
- **도형 두 번 누르기** → 옆 패널 속성 탭의 글 칸에 초점 · 전체 선택(옆 패널이 닫혀 있으면 연다 · 셀 편집으로 가지 않는다). 그림을 두 번 누르면 전과 같다.
- **문구**: 지우기 알림 · 요청 대상 · 메뉴가 도형은 "도형", 그림은 "그림", 섞이면 "그림·도형"(메뉴 "이 도형에 요청 메모" · 여럿이면 "고른 N개에 요청 메모").
- **회전 손잡이를 끄는 중 Esc**: 공용 모듈의 Esc 가 먼저 받아 고르기까지 풀던 것 - 그만둔 뒤 그 개체를 다시 고른다(페이지 · 시트).
- 시험: sheetx(회전 손잡이 · Esc · 두 번 누르기 · 요청 대상 · 지우기 알림) · pageui 옆 패널 ⑩-14(Esc 뒤 고르기 유지).

## 0.25.101 - 2026-12-01 · 시트 도형 1단계

- **시트 도형**(PG-129 · DP-P39): 탭 `drawings[]` 에 `type: "shape"` - 사각형 · 둥근 사각형 · 타원 · 글 상자. 필드 이름 · 뜻은 페이지 도형과 같고(`fill` · `line{c,w(pt),dash}|null` · `rot` · `radius`(px) · `shadow` · `#RRGGBBAA` 투명도 · `text`), 자리 · 크기는 시트 그림과 같은 기준(`at` + `dx` · `dy` · `w` · `h` px). 그리기는 페이지와 같은 함수(`NexaPage.objectSvg`).
  - 넣기: 셀 오른쪽 메뉴 "도형 넣기 - 사각형 / 둥근 사각형 / 타원" · "글 상자 넣기"(지금 칸 · 160×80 · id `shapeN`).
  - 조작은 그림과 같은 공용 모듈: 누르기 · Ctrl · Shift 여럿(그림과 섞어도) · 끌기 · 손잡이 8개(반대쪽 고정) · 도형은 Shift 로 비율 유지(그림은 늘 비율 · Shift 로 풀기) · 돌린 도형은 손잡이도 같이 돌고 축 기준으로 크기 · 화살표(1px · Shift 8px) · Delete · Ctrl+D · Ctrl+Z/Y · 오른쪽 메뉴(순서 · 이름 · "원래 크기"는 꺼짐) · 요청 대상 · 확대 · 틀 고정 · 스크롤.
  - 속성 탭 도형 절: 이름 · 모양 · 고정 칸 · 위치 · 크기 · 채움 색/없음 · 채움 투명도 · 선 종류/색/굵기/투명도 · 회전 · 모서리(px - 타원은 없음) · 그림자 · 글(줄바꿈 · 글자 그대로) · 순서 · 복제 · 요청 · 지우기.
  - XLSX 내보내기: 글 상자로(채움 · 선 색 · 굵기 · 점선 · 글 · 자리 · 크기). **한계**: 둥근 모서리 · 타원 · 회전 · 그림자는 Excel 에서 사각형으로 · 투명도는 나가지 않음(XlsxWriter 3.3 글 상자가 무시) · 다시 가져오면 도형은 없다(가져오기는 그림만).
- 시험: sheetx 시나리오(도형 넣기 · 끌기 · Shift 크기 · 속성 · 지우기 · 되돌리기) · sheet_roundtrip_test(도형 → 글 상자 · 채움 · 선 · 글 · 한계).

## 0.25.100 - 2026-12-01 · 선 투명도 칸 · 글 뒤 개체 손잡이

- **선 투명도(%)**(PG-129): 속성 탭에 칸 - 선 색이 기본(검정) · 직접 색일 때 보임(테마 색 · 선 없음이면 안 보임). 기본 검정에 투명도를 주면 `line.c = "#333333AA"`, 0 으로 되돌리면 기본 검정은 필드를 지우고 다른 색은 6자리. 선 색 단추 · 색 고르기 창으로 색을 바꿔도 투명도 유지 · 고른 색 단추가 켜져 있다. 화살표는 화살촉도 같은 색.
- **글 뒤 개체의 손잡이**: 글 뒤로 보낸 개체를 Alt+누름으로 고른 뒤, 본문 글에 가려진 크기 · 회전 손잡이 자리를 누르면 그 손잡이를 누른 것으로 친다(크기 · 반대쪽 고정 · Shift 비율 · 회전 · Ctrl+Z · 고르기와 본문 커서 그대로). 종이 안(본문 · 표 칸)을 눌렀을 때만 - 창 · 창 배경 · 메뉴 · 찾기 막대 · 옆 패널을 누르면 넘겨받지 않는다(쪽 설정 창 배경을 누르면 전처럼 창이 닫힌다). 손잡이가 아닌 본문 자리는 전처럼 본문 커서.
- 시험: pageui 옆 패널 ⑩-16(선 투명도) · ⑩-17(글 뒤 개체 손잡이 넘겨받기 · 창 배경은 안 넘겨받음).

## 0.25.99 - 2026-12-01 · 페이지 개체 회전 손잡이 · 투명도 뒷정리

- **회전 손잡이**(PG-129): 고른 도형 · 글 상자 · 그림 개체의 위쪽 가운데 바깥에 둥근 손잡이(개체와 같이 돈다). 끌면 개체 가운데에서 본 마우스 방향으로 돈다 - 1° 단위 · 0 · 90 · 180 · 270 근처 3° 는 붙음 · Shift = 15° 단위 · Esc = 그만. 놓은 값은 `rot`(0 이면 필드 삭제) · Ctrl+Z 한 번에 원래 각도 · 속성 탭 회전 칸도 같이 바뀜. 선 · 화살표에는 없음. 인쇄 · 쪽 미리보기 · 저장 사본에는 안 나옴. 여러 개 고른 상태에서는 그 손잡이의 개체만 돈다 · 확대 50% · 150% 에서도 같다 · 쪽 위 끝에 붙은 개체는 종이 밖 손잡이로 돌린다.
  - 한계: 글 뒤 개체(Alt 로 고른 것)는 손잡이가 본문 글 아래에 깔려 크기 손잡이처럼 회전 손잡이도 눌리지 않는다(속성 탭 회전 칸 · 오른쪽 클릭 메뉴로 돌린다).
- **투명도 뒷정리**: 투명도 없는 떠 있는 그림의 Word 출력이 다시 전과 바이트까지 같다(`<a:blip r:embed="…"/>`). 채움이 `#RRGGBBAA` 여도 속성 탭의 색 단추(회색 등)가 켜져 있다("지금 색" 단추가 따로 안 생김). 색 고르기 창은 8자리 지금 색을 앞 6자리로 견줘 고른 표시를 하고, "직접 고르기"의 처음 값이 지금 색이다(6자리 색도).
- 시험: pageui 옆 패널 ⑩-10 ~ ⑩-14(회전 손잡이 끌기 · Shift 15° · 실제 키 Ctrl+Z 두 번 · 누른 채 Esc) · ⑩-15(색 단추 · 색 창 고른 표시 · 직접 고르기 처음 값) · page_docx_test(투명도 없는 그림 a:blip 닫힌 요소).

## 0.25.98 - 2026-12-01 · 페이지 개체 투명도

- **도형 채움 · 선 투명도**(PG-129 · 슬라이드와 같은 표기): 색 `#RRGGBBAA`(끝 두 자리 = 불투명도). 속성 탭에 "채움 투명도(%)"(채움이 직접 색일 때만 보임 · 0 = 불투명 · 0~100 으로 자름) - 채움 색 단추 · 색 고르기 창으로 색을 바꿔도 투명도는 남는다. 선 투명도는 아직 속성 칸이 없다(모형 · 화면 · Word 는 된다).
- **그림 개체 투명도**: `opacity`(0~1 · 그림 개체만) - 속성 탭 그림 절 "투명도(%)"(0 이면 필드를 지운다). 화면 · 쪽 미리보기 · 인쇄 사본 같음. 글자처럼 · 본문 그림으로 바꾸면 회전 · 그림자처럼 버린다.
- **Word**: 8자리 색이 "채움 없음"으로 나가던 것을 고침 - 채움 · 선 `a:srgbClr` 안 `a:alpha`(Word 의 Fill.Transparency 0.5 · Line.Transparency 0.75) · 그림 `a:blip/a:alphaModFix`. 가져오기도(Word 가 다시 저장한 문서 포함). 투명도가 없는 색은 전과 같은 XML.
- 시험: page_doc_test(opacity 통과 · 거절) · page_docx_test(a:alpha · alphaModFix · 6자리 색 출력 불변) · page_import_test(왕복) · page_render_check(8자리 fill · img opacity) · page_word_test(투명도 문서) · pageui 옆 패널 ⑩-9(채움 투명도) · 글자처럼 ⑥-3(그림 투명도).

## 0.25.97 - 2026-12-01 · 떠 있는 그림도 회전 · 그림자 · Shift+손잡이 비율

- **떠 있는 그림 회전 · 그림자**(PG-129): 도형과 같은 필드(`rot` · `shadow`) - 옆 패널 속성 탭의 그림 절(회전(°) · 그림자)과 그림 오른쪽 클릭(회전 0 · 90 · 180 · 270 · ±15° · 그림자). 그림 상자째 돌고(테두리 · 손잡이도) 그림에 그림자. 쪽 미리보기 · 인쇄 사본 · Word(DOCX - 그림 `a:xfrm rot` · 바깥 그림자) 같음 · 가져오기도.
  - 한계: 위아래 · 옆으로 흐름 · 글 뒤 배치에서 본문이 비켜 가는 자리는 돌리기 전 상자 기준이다. 글자처럼 · 본문 그림으로 바꾸면 회전 · 그림자는 버린다(그 배치에는 없는 값).
- **Shift+손잡이 끌기**: 손잡이 위에서는 Shift · Ctrl 이 고르기를 바꾸지 않는다 - 도형은 Shift 로 비율 유지, 그림은 Shift 로 비율 풀기(전에는 Shift+손잡이가 고르기 더하기/빼기로 빠져 크기가 안 바뀌었다). 시트 그림 · 여러 개 고른 상태도 같다.
- 시험: page_render_check(그림 회전 · 그림자) · page_docx_test · page_import_test(그림 rot · shadow 왕복) · page_word_test(Word 그림 Rotation 30 · 270 · 그림자) · pageui 글자처럼 ⑥-2(떠 있는 그림 회전 · 그림자 · 손잡이 비율 · Shift 비율 풀기 · 글자처럼으로 돌아감) · 옆 패널 ⑩-8(도형 Shift+손잡이 비율 · 고르기 그대로).

## 0.25.96 - 2026-12-01 · 돌린 도형의 선택 테두리 · 손잡이가 도형을 따라 돈다 · Ctrl+Z

- **돌린 개체**: 회전을 개체 상자째 걸어 선택 테두리 · 크기 손잡이 · 그림 · 글이 함께 돈다(전에는 테두리 · 손잡이가 돌리지 않은 축에 남았다). 끄는 동안에도 회전 그대로.
- **돌린 개체 크기 조절**: 화면에 보이는 손잡이를 끌면 개체 축 방향으로 늘고 줄며, 반대쪽 모서리 · 변이 화면에서 제자리에 남는다(90° 로 돌린 상자의 화면 아래쪽 손잡이를 아래로 끌면 너비가 는다). 회전 없는 개체 · 선 · 그림 개체는 전과 같다.
- **Ctrl+Z · Ctrl+Y**(Ctrl+Shift+Z): 개체를 옮기거나 크기를 바꾼 직후처럼 초점이 글 밖에 있을 때도 되돌리기 · 다시 하기가 된다(전에는 단추로만). 글을 고치는 중 · 입력 칸 · 대화 상자 · 찾기 막대에서는 전과 같다.
- 시험: page_render_check(상자가 돈다 · 그림 · 글에는 transform 없음) · pageui 옆 패널 ⑩-5(상자 회전) · ⑩-6(90° 개체 e 손잡이 → 너비 · 반대쪽 제자리) · ⑩-7(실제 키 Ctrl+Z).

## 0.25.95 - 2026-12-01 · 페이지 도형 · 글 상자 - 회전 · 선 굵기 · 둥근 모서리 · 그림자

- **도형 · 글 상자 기본 기능 1차**(사용자 요청 "기능 공통화 - 도형·글 상자 기본은 동일하게"): 슬라이드 요소와 같은 이름 · 뜻으로 `rot`(도 · 시계 방향) · `radius`(mm · 사각형 · 둥근 사각형) · `shadow`(켬/끔) · 선 굵기 숫자(pt).
  - 옆 패널 속성 탭: 굵기(pt) · 회전(°) · 모서리(mm) · 그림자 / 오른쪽 클릭: 회전 0 · 90 · 180 · 270 · 오른쪽 · 왼쪽 15° · 그림자.
  - 화면: 도형 그림과 안의 글이 함께 돈다(개체의 선택 상자 · 손잡이는 돌리지 않은 축 그대로). 쪽 미리보기 · 인쇄 사본도 같다.
  - Word(DOCX): 회전 = `a:xfrm rot` · 모서리 = 둥근 사각형 조정값 · 그림자 = 바깥 그림자. 가져오기는 그 반대(모서리를 준 사각형은 둥근 사각형으로 돌아온다). Word 가 Shape.Rotation 30 · 270 · 조정값 · 그림자로 읽고, Word 가 다시 저장한 문서도 같은 값으로 들어온다.
- 시험: page_doc_test(통과 9 · 거절 13) · page_docx_test(rot · avLst · effectLst · ln) · page_import_test(왕복) · page_render_check(rx · 회전 · 그림자) · pagemerge(회전 대 채움 · 둘 다 회전) · page_word_test(Word 값) · page_word_import_test(Word 가 만든 둥근 사각형 · 그림자) · pageui 옆 패널 ⑩-5.

## 0.25.94 - 2026-12-01 · 다단 문단의 단 경계에서 ↑ ↓

- **↑ ↓**(PG-101): 여러 단으로 나뉜 문단에서 단의 마지막 줄에서 ↓ 이면 다음 단(다음 쪽 첫 단 포함)의 첫 줄, 첫 줄에서 ↑ 이면 앞 단의 마지막 줄로 - 가로 자리는 그 단 왼쪽 끝에서의 거리를 지킨다(줄이 짧으면 줄 끝). 전에는 단 경계 글자 자리로만 갔다. Shift 면 선택이 단을 넘는다. 갈 줄이 화면 밖이면 보이게 스크롤한다. 같은 너비 · 너비가 다른 단 모두.
- 시험: pageui "단 문단 나눔 경계" g · h(2:1 ↓ ↑ · 가로 자리 한 글자 안 · 제자리로) · i · j(1:2:1 다음 쪽 첫 단으로 ↓ · 화면 밖 줄로 ↑).

## 0.25.93 - 2026-12-01 · 너비가 다른 단의 문단 경계 조작

- **← →**(PG-101): 너비가 다른 단으로 나뉜 문단의 조각 경계(머리 조각 → 꼬리 조각 · 꼬리 조각 → 다음 꼬리 조각)에서 한 번 눌러 한 글자 넘어간다(전에는 경계에서 한 번 더 눌러야 했다) · Shift+← → 선택도 같다.
- **세 번 클릭**: 조각으로 나뉜 문단에서 세 번 누르면 문단 전체를 고른다(전에는 누른 조각만). 같은 너비 단에서도 문단 끝까지(전에는 다음 문단 머리까지).
- 시험: pageui "단 문단 나눔 경계" 단계(실제 키 - 머리 → 꼬리 경계 → · Shift+→ ×4 · 세 번 클릭 · 1:2:1 조각 사이 경계 → · ← · Shift+→ ×4).

## 0.25.92 - 2026-12-01 · 속성 탭에서도 같은 색 고르기 창

- **색 지정 자리 통일**(PG-127): 슬라이드 속성 탭의 색 선택 상자(요소 글자색 · 채우기 · 테두리 · 슬라이드 배경) 옆과 시트 속성 탭의 글자색 · 채우기 옆에 **색…** 단추 - 서식 줄 · 도구줄과 같은 색 고르기 창(테마 색 · 표준 색 · 직접 고르기 · 없음). 슬라이드는 고른 값이 선택 상자에 "(직접)" 항목으로 들어가고, 시트 값은 도구줄과 같은 대문자 `#RRGGBB`.
- 시험: `textcolor_test` ⑪ ~ ⑮(글자색 표준 · 테마 · 실행 취소 · 슬라이드 배경 · 그라데이션 채우기 도형 · 창이 뜬 채 다른 요소를 고르면 아무 일 없음 · 시트 속성 탭 글자색 · 채우기 없음 · 실행 취소).

## 0.25.91 - 2026-12-01 · 슬라이드 서식 줄도 ⋯ 창으로

- **세 편집기 같은 방식**(PG-128): 슬라이드 서식 줄도 가운데 칸 폭을 넘는 단추를 가로 스크롤 대신 끝의 **⋯** 창으로 모은다(페이지 · 시트와 같은 `NexaShell.overflowBar`). 높이 52px 고정 · 슬라이드 크기 · '맞춤' 배율은 요소를 고르기 전후로 같다.
- 서식 줄은 요소를 고를 때마다 다시 그려지므로 그때 열려 있던 ⋯ 창은 닫힌다(다시 ⋯ 를 눌러 이어감).
- 시험: `ftbh_test` ② ③ · `shell_css_test` ② ⑨ 의 가로 스크롤 기대를 "넘침 없음 + ⋯ 창"으로(의도된 변화).

## 0.25.90 - 2026-12-01 · 넘치는 도구줄 단추는 ⋯ 창으로

- **⋯ 창**(PG-128): 페이지 · 시트 도구줄에서 창 폭에 들어가지 못한 단추가 가로 스크롤 대신 줄 끝 **⋯** 의 창으로 모인다 - 창 폭 · 옆 패널 · 미리보기 접기 · 폭 조절 · 단추가 더해질 때(시트 엑셀 기능 단추 등) 다시 나뉜다. 창 안 단추는 도구줄에 있을 때와 같다(선택 유지 · 메뉴는 단추 아래 · 서식 상태 표시). 바깥 누름 · Esc 로 닫힘.
- 가로 막대가 없어져 막대가 생길 때 단추가 오르내리던 것(0.25.89)도 없다. 슬라이드 서식 줄은 가로 스크롤 그대로.
- 시험: `shell_css_test` ⑨(페이지 · 시트 - 넘침 없음 · ⋯ 보임 · 창에 단추 · 줄에 남은 단추가 도구줄 안 · 높이 고정) · ⑩(⋯ 열기 · 창 안 찾기 · Esc · 바깥 누름).

## 0.25.89 - 2026-12-01 · 페이지 · 시트 도구줄을 한 줄로

- **도구줄 한 줄**(뼈대 통일 뒤 페이지 도구줄이 1400 창 100px · 900 창 223px 로 접혀 본문을 가리던 것): 페이지 · 시트 도구줄이 슬라이드 서식 줄처럼 한 줄 - 넘치면 가로로 넘긴다(얇은 가로 막대 · 세로 휠로도 · 끝에서는 화면 스크롤로 · Ctrl+휠 확대 그대로).
- 높이 고정: 페이지 48 · 시트 49px(막대가 있든 없든 같음 - 본문 칸이 창 폭에 따라 흔들리지 않는다). 본문 칸: 페이지 804px(통일 전 783 · 통일 뒤 접힘 629 ~ 704) · 시트 733px(통일 전 743).
- 시험: `shell_css_test` ⑨(세 화면 도구줄 - nowrap · 가로로 넘김 · 막대가 있을 때와 없을 때 높이 같음 · 막대가 단추를 가리지 않음).

## 0.25.88 - 2026-12-01 · 페이지 · 시트 화면 뼈대를 슬라이드와 같게 · 쪽 미리보기 막대 자리

- **화면 뼈대 통일**(사용자 요청 "페이지/시트 모두 슬라이드와 같은 레이아웃으로"): 페이지 · 시트의 도구줄이 화면 전체 폭이 아니라 **가운데 칸 맨 위**로 - 쪽 미리보기(페이지)와 오른쪽 패널이 머리줄 바로 아래부터 끝까지. 시트는 도구줄과 수식 줄이 가운데 칸 위에.
  - 보이는 변화: 페이지 도구줄이 좁아져 여러 줄로 접힌다(1400px 창 69 → 100px · 900px 창 223px) - 그만큼 본문 칸이 낮아진다. 시트 도구줄 39 → 71px(1400px). 미리보기 · 패널이 69 ~ 72px 위로 늘어난다.
  - 엔진 변경 띠는 세 화면 모두 머리줄 바로 아래 같은 자리(0.25.86 에서 시트 · 페이지는 도구줄 아래였다).
- **페이지 쪽 미리보기**: 세로 스크롤 막대 자리를 늘 비워 둔다 - 쪽을 줄여 막대가 없어질 때 사본이 막대 폭만큼 좁게 남던 것(0.25.86 에서 남은 경우). 한 쪽짜리 문서에서도 미리보기 오른쪽에 약 15px 가 빈다.

## 0.25.87 - 2026-12-01 · 글자별 색 · 세 화면 같은 색 고르기 창

- **글자별 색**(사용자 요청): 한 글 상자 안에서 고른 글자 구간마다 다른 글자색 · 형광. 슬라이드 글 편집 중 서식 줄의 글자색 · 형광 단추, 페이지 서식 막대의 글자색 · 형광 단추가 같은 **색 고르기 창**을 띄운다 - 테마 색(이름으로 저장 - 템플릿을 바꾸면 따라 바뀜) · 표준 색 16 · 직접 고르기(`#rrggbb`) · 없음. 창이 떠 있는 동안 편집 · 선택이 그대로이고, 선택 없이 고르면 다음에 치는 글자에 걸린다.
- 표기: 글자색과 형광을 같이 거는 `[[색,bg:색|글]]`(예 `[[#c00000,bg:#ffd400|글]]`) - PPTX 는 한 run 에 글자색 + `a:highlight`.
- **같은 창을 쓰는 곳**: 슬라이드 요소 색(서식 줄의 글자색 · 채우기 · 테두리 · 선 색 · 표 칸 글자색/채우기 · 아이콘 색 - 이제 표준 색 · 직접 고르기도) · 시트 도구줄 글자색 · 배경(브라우저 색 입력 대신) · 페이지 옆 패널 속성 탭의 표 칸 채우기 · 개체 채움 · 문단 바탕(`색…` 단추) · 개체 **선 색** 줄(새로 생김).
- 시험: `textcolor_test`(슬라이드 · 시트 · 페이지 17단계 - 실제 클릭 순서) · `runs_test` 색+형광 사례 · pageui 서식 막대 글자색 · 형광 · 옆 패널 ⑩-1 ~ ⑩-4(표 칸 채우기 · 개체 채움 · 선 색 · 문단 바탕 · 칸 안 글자색).

## 0.25.86 - 2026-12-01 · 엔진·설정 변경 안내를 세 화면 같은 방식으로 · 쪽 미리보기가 새로 고친 직후 잘리던 것

- **엔진·설정 변경 안내 통일**(사용자 요청 "엔진/템플릿 변경 시 표시 방식이 각각이니 통일"): 공용 `NexaShell.engineNotice` - 같은 띠(`#engNotice`) · 같은 문구 · 같은 단추([새로 고침]/[저장하고 새로 고침] · ✕) · 같은 동작.
  - **슬라이드**: 엔진 안내가 다른 안내(새 덱 · 덱이 없어짐 · 합친 저장 등)와 같이 쓰던 범용 띠(가운데 칸 위) 대신 전용 띠(머리줄 아래 가로 전체)로 - 다른 안내가 떠도 엔진 안내가 덮이지 않는다. 설정이 바뀌면 전처럼 바로 다시 적용하고 이제 토스트로 알린다. 저장이 실패하면 새로 고치지 않는다(전에는 저장이 안 돼도 새로 고쳤다).
  - **시트 · 페이지**: 작업 공간 설정이 바뀌면 띠로 알린다(전에는 알림 없음). 페이지 띠 단추가 시트·슬라이드와 같은 작은 칩으로.
  - 띠가 뜨고 닫힐 때 화면 맞춤(슬라이드 무대 · 페이지 '맞춤' 배율)을 다시 잰다.
- **페이지 쪽 미리보기**: 여러 쪽 문서를 새로 고친 직후 사본의 오른쪽이 세로 막대 폭(약 15px)만큼 잘려 보이던 것(폭을 조절하면 정상) - 막대가 생긴 뒤의 너비로 다시 그린다.
- 시험: `engnotice_test`(세 화면 - 띠 · 문구 · 같은 값/다른 값 · ✕ · 설정 판 · 다른 안내와 겹침 · 무대 맞춤 · 저장 실패 때 새로 고치지 않음 · 저장 뒤 새로 고침 · 인쇄에서 숨김) · `sheetx_test` 엔진 단계를 공용 기준에 맞춤 · pageui 레일 ⑦ ~ ⑨(새로 연 직후 사본 너비).

## 0.25.85 - 2026-11-30 · 시트 옆 패널도 공용 스타일 파일을 씀

- **공용 스타일 4차**(PG-012): 시트가 공용 `nexa-side.css` 를 불러오고, 그 파일과 글자까지 같던 옆 패널 규칙 53줄(탭 · 패널 · 기록 · 변경 목록 · 출처 배지 · 변경 표)을 지웠다. 시트만 다른 것(속성 폼 · 이름 칸 64px · 테두리 있는 단추 묶음 · 색 칸 · AI 변경 줄 · 변경 표 이름 칸 64px)은 남겼다.
- 보이는 변화: 사실상 없음. 하나 - 시트 변경 탭 머리줄의 접기 단추가 2px 커짐(위아래 여백 2 → 3px · 그 아래 목록이 2px 내려감) - 공용 파일을 앞에 불러오면서 공용 작은 칩 값이 이겨 페이지와 같은 값이 됐다.
- 시험: `shell_css_test` ⑧(시트 옆 패널 - 탭 높이 30 · 이름 칸 64px · 단추 묶음 테두리 1px · 변경 표 이름 칸 64px).

## 0.25.84 - 2026-11-30 · 배너 · 엔진 알림 · 토스트도 세 화면이 같은 모양

- **공용 스타일 3차**(PG-012): 덮어쓰기 경고 배너 · "엔진이 바뀌었습니다" 알림 · 아래쪽 토스트를 `nexa-shell.css` 한 곳으로 옮겼다. 슬라이드 값(배너 · 알림 = 여백 8px 12px 의 둥근 상자 · 토스트 = 아래 70px 의 둥근 상자)으로 맞추고, 토스트는 여러 줄이 되게(최대 폭 80vw · 줄바꿈 유지).
- 화면별 보이는 변화:
  - **슬라이드**: 토스트 모서리가 알약(999px) → 12px · 긴 글은 여러 줄로. 그 밖은 같다.
  - **시트**: 배너 · 알림 여백 6px 10px → 8px 12px · 안쪽 여백 2px 커짐 · 알림 단추가 좁으면 줄을 바꿈 · 토스트 아래 60 → 70px · 바탕 #322F2F → 본문 잉크색 · 모서리 10 → 12 · 불투명도 1 → .95 · 겹침 순서 100 → 120.
  - **페이지**: 배너 · 알림이 화면 폭 가로 띠 → 여백 있는 둥근 상자 · 배너 색 연분홍(#fde2dd/#7d2414) → 슬라이드 · 시트와 같은 pc/onpc · 토스트 아래 28 → 70px · 미끄러져 올라오던 움직임 없이 나타나기만 · 바탕 #222 → 잉크 · 모서리 8 → 12 · 겹침 순서 50 → 120.
  - 배너 · 알림이 떠 있을 때 그 아래 화면이 밀리는 양: 시트 +6px · 페이지 +12px.
- 바뀌지 않는 것: 배너 · 알림 · 토스트가 없을 때 세 화면(페이지 종이 안 포함) · 인쇄에서 숨김 · 슬라이드 표시 막대가 떠 있을 때 토스트를 그 위로 올리는 것.
- 시험: `shell_css_test` ⑤ ~ ⑦(세 화면의 토스트 · 배너 · 알림 계산 값이 고정값 · 슬라이드 값과 같음).

## 0.25.83 - 2026-11-30 · 페이지 화면도 공용 스타일(슬라이드 · 시트와 같은 값)

- **페이지 화면의 뼈대가 nexa-shell.css 를 쓴다**(PG-012 2차): 페이지 편집기의 머리줄 · 칩 · 아이콘 단추 · 메뉴가 슬라이드 · 시트와 같은 값이 된다. 보이는 변화:
  - 머리줄 높이 44.5 → 48px · 아래 선 대신 옅은 그림자 · 단추 사이 10 → 8px(그 아래 화면이 약 2px 내려감).
  - 저장 상태 칩 너비 56 → 80px · 쪽 정보 칩 글자 11 → 12px · 상태 칩 색이 공용 토큰 값으로.
  - 화면 글꼴이 맑은 고딕(공용 `--font`) · 줄 높이 1.5 → 1.45 · 제목 칸 Arial → 맑은 고딕 · 단추·목록 상자 글자색이 본문 색 · 단추 글자 13.33 → 12~13px.
  - 메뉴: 테두리 없이 그림자 · 모서리 12 · 안쪽 여백 6 · 단추 사이 10 · 소제목 굵게. 쓸 수 없는 메뉴 항목(예: 지금과 같은 단 수)은 흐리게(0.4) · 손 모양 커서 없음.
  - 요청 **초안 배지**가 세 화면 모두 빨강 바탕 · 흰 글자(`--mark: #E5484D` 를 공용으로 - 페이지는 연노랑에 흰 글자라 안 보였고 시트는 색이 없었다).
- **바뀌지 않는 것**: 종이 안 문서(글꼴 · 크기 · 줄 높이 · 줄바꿈 · 쪽 수) · 인쇄 · 쪽 미리보기 · 슬라이드 · 시트 화면. 문서 쪽은 화면 글꼴을 물려받지 않게 예전 값(13px/1.5 Pretendard 줄)으로 묶었다.
- **허브가 뜰 때** 처리 커밋이 이미 들어간 완료 엔진 요청을 적용됨으로 닫는다(카드를 열지 않아도) · 서버 로그에 `엔진 요청 자동 적용됨: #n`(실패하면 `자동 적용 확인 실패: …`).
- 시험: `shell_css_test` ④ 페이지(고정값 · 슬라이드 값과 같음 · 쪽 정보 칩 · 종이의 물려받는 글꼴) · `engine_request_cli_test` 허브 시작(격리 사용자 폴더 · 허브 포트 5691 - 띄우기만 해도 적용됨 · 로그 줄).

## 0.25.82 - 2026-11-30 · 서버 작업 카드 - 배포가 필요 없는 상태를 바로 보여 줌

- **"main 에 반영됨 · 배포 불필요"**(사용자 요청): 엔진 작업 브랜치(engine-dev)의 커밋 내용이 이미 main 에 들어 있으면(cherry-pick 등 다른 경로로 병합) 카드의 작업 브랜치 배지가 `engine-dev <해시> (main 에 반영됨)` · 머리줄이 "+N 커밋" 대신 **main 에 반영됨 · 배포 불필요** 배지 · 단추가 [배포 준비] 대신 [지난 배포 보기]. 펼친 계획도 "배포할 변경 없음 - … 내용이 이미 main 에 들어 있다(배포 불필요)" 한 줄.
- **완료 요청이 저절로 적용됨으로**: 처리 커밋(같은 내용 포함)이 이미 운영 엔진에 들어 있는 완료(적용 대기) 요청은 카드가 상태를 읽을 때 적용됨으로 닫히고(기록 by auto · 적용 커밋 = 지금 main) 원 요청이 다시 열린다. 서버가 아직 옛 코드로 도는 동안(재시작 전)에는 하지 않는다. [적용됨] 을 누를 때도 같은 내용이 들어간 커밋이면 막지 않는다.
- 시험: `engine_request_cli_test`(임시 git 저장소 - landed · unmerged · settle · 작업 브랜치 landed · 배포 계획 noop) · `smoke_run` 허브 카드(landed 흉내 - 배지 · 단추).

## 0.25.81 - 2026-11-30 · 공용 스타일 파일 nexa-shell.css(슬라이드 · 시트)

- **공용 스타일 파일**(PG-012 1차): 슬라이드와 시트가 똑같이 쓰던 화면 뼈대 스타일(색 · 그림자 토큰 · 바탕 · 칩 · 아이콘 단추 · 머리줄 · 상태 칩 · 세션 칩 · 세션 창 · 메뉴)을 `studio/nexa-shell.css` 한 파일로 옮겼다 - 보이는 모양은 그대로(전후 계산 스타일 비교: 26개 화면 상태 · 요소 65,681개에서 아래 한 가지 말고 차이 0). 엔진 판(새로 고침 안내)에 이 파일도 센다.
- 보이는 변화 한 가지: 슬라이드 서식 줄이 꽉 찼을 때 단추 사이 구분선이 줄어들어 사라지지 않고 1px 로 남는다(시트와 같게 - 그만큼 뒤 단추가 1~6px 오른쪽으로 · 서식 줄은 넘치면 가로로 스크롤).
- 시험: 편집기 시나리오 `shell_css_test`(슬라이드 · 시트의 머리줄 · 주 단추 · 아이콘 단추 · 메뉴 계산 값 고정 · 두 화면이 같은 값 · 꽉 찬 서식 줄의 구분선 1px).

## 0.25.80 - 2026-11-30 · 너비가 다른 단에서도 긴 문단을 단 경계에서 나눔

- **너비가 다른 단의 문단 나눔**(PG-101): 2:1 · 1:2:1 같은 단에서도 단에 다 안 들어가는 글 문단을 넘치는 줄부터 다음 단(마지막 단이면 다음 쪽 첫 단)으로 이어 보낸다 - 이어지는 조각은 그 단의 너비로 다시 줄바꿈된다. 꼬리 조각 안에서도 글을 치고 지우고 Enter 로 나눌 수 있다. 각주가 꼬리 조각에 있으면 그 쪽 아래에 각주. 인쇄 · 쪽 미리보기도 같은 모양.
- 여전히 통째로 넘어가는 것: 표(너비가 다른 단에서는 행으로 나누지 않음) · 바탕색 · 테두리 · 윗주 · 그림(글자처럼 포함)이 든 문단 · 옆으로 흐름이 걸린 문단 · 한 줄짜리 문단.
- 시험: `page_flow_check` 너비가 다른 단 문단 나눔 7사례(한 번 · 세 조각과 쪽 넘김 · 첫 줄만 남음 · 끝 줄만 넘음 · 각주 자리 · 나누지 않는 문단 · 구역 끝 균형과 함께) · `page_ui_test` 단 문단 나눔 13단계(공백 아닌 글자 하나하나가 제 단 안 · 쪽 본문 안 · 겹침 0 · 꼬리 조각 안 진짜 입력 · Backspace · Enter · 실행 취소 · 다시 읽기 · 1:2:1 · 각주 · 목록 · 들여쓰기 · 바탕색 · 구역 균형 · 인쇄 · 쪽 미리보기 · 같은 너비 · 1단으로 되돌리면 조각이 걷힘) · 단 너비 ⑦ ⑨ 의 기대를 새 동작으로.

## 0.25.79 - 2026-11-30 · 슬라이드 서식 줄 높이 고정

- **고친 결함 - 슬라이드 서식 줄**(엔진 요청 #32): 표(렌더 표 · 표 객체)의 칸을 고르면 서식 줄 단추가 늘어 가로로 넘치고, 가로 스크롤 막대만큼 서식 줄이 높아져 무대가 줄고 '맞춤' 배율이 바뀌던 것(77% → 75%) - 이제 서식 줄 높이는 늘 같고(넘치면 가로로 스크롤), 무대 크기 · 배율이 그대로다.
- 시험 도구: `verify.py` 요약의 판정 줄 정규식에 섞여 들어간 백스페이스 문자를 바로잡음.
- 시험: 편집기 시나리오 `ftbh_test`(창 1000px · 글 요소 · 렌더 표 칸을 실제 포인터로 골라 서식 줄이 넘쳐도 높이 52 · 슬라이드 크기 그대로 · 가로 스크롤 · 단추가 잘리거나 스크롤 막대에 가리지 않음 · 표 객체도 같음).

## 0.25.78 - 2026-11-30 · 긴 미주 묶음이 쪽을 넘어 이어짐 · 구역이 여럿인 Word 문서의 머리말

- **미주 묶음을 표로**(PG-105): 미주가 많아 묶음이 길면 쪽을 넘어 이어진다 - 미주 하나가 한 행이라 쪽 경계에서 행이 잘리지 않고, 넘어간 쪽마다 "미주" 제목 행을 다시 단다. 다단 문서의 끝이면 미주 행이 단을 따라 흐른다. 보이는 모양은 그대로(구분선 · 제목 · `i. 글` - 칸 선 없음)이고, 보통 표의 기능(속성 탭 표 절 · 열 경계 끌기 · 칸 범위)은 걸리지 않는다.
- **고친 결함 - Word 가져오기**: 구역이 여럿이고 머리말 · 꼬리말이 앞 구역에만 있는 문서(Word 의 '앞과 같게')에서 머리말 · 꼬리말 · 쪽 번호가 빠지던 것 - 마지막 구역에서 못 찾으면 앞 구역으로 거슬러 찾는다.
- 시험: `page_ui_test` 미주 표 5단계(미주 90개 · 쪽 넘김 · 잘린 행 0 · 제목 되풀이 · 보통 표 기능 안 걸림 · 2단 흐름 · 인쇄 사본의 행 수) · 미주 10단계를 표 행으로 읽게 · `page_import_test`(앞 구역에만 머리말 참조가 있는 문서) · `page_word_import_test`(Word 원본 끝에 2:1 구역을 더함 - 머리말 '앞과 같게'에서도 머리말 · 쪽 번호).

## 0.25.77 - 2026-11-30 · 페이지 너비가 다른 단(단 너비) · 4단

- **단 너비**(PG-101 · DP-P30): 쪽 설정의 **단 너비**(같게 · 2:1 · 1:2 · 2:1:1 같은 미리 정한 비율 · 직접 입력)와 [단] 메뉴의 **단 너비**(지금 구역)로 단마다 너비를 달리한다 - 문서 전체와 구역 나누기 둘 다. 가장 좁은 단은 비율 합의 15% 이상(아니면 쪽 설정이 오류를 알림) · 모두 같으면 같은 너비로 되돌린다. 구역 나누기 표시 "여기서부터 3단 (2:1:1)" · 속성 탭 "2단 (너비 1.5:1)". 단 사이 구분선은 틈의 가운데, 구역 끝 단 균형 · 인쇄 · 쪽 미리보기도 같은 배치.
- **4단**: 쪽 설정 · [단] 메뉴에서 1~4단(전에는 화면에서 3단까지).
- Word 로 내보내면 너비가 다른 단(`w:cols` equalWidth 0 · 단마다 너비 · 간격 - 같은 너비면 전과 같은 출력), 가져오면 가장 좁은 단 = 1 인 비율로(15% 보다 좁으면 알리고 같은 너비).
- **한계**: 너비가 다른 구역에서는 단에 다 안 들어가는 글 문단 · 표를 나누지 않고 통째로 다음 단으로 보낸다(같은 너비 구역은 전처럼 줄 · 행부터 나눔). 해설지처럼 너비가 다른 2단은 배치용 표 대신 2:1 단으로도 만들 수 있다.
- 시험: `page_ui_test` 단 너비 9단계(2:1 · 구분선 · 균형 · 인쇄 사본 · 쪽 미리보기 · 같은 너비 · 직접 입력 오류 · 4단 · 구역 3단 · 다시 읽기 · 긴 문단 통째로) · `page_word_test`(실제 Word 의 단 너비 2:1 · 1:1:2) · `page_word_import_test`(Word 가 만든 2:1 단) · `page_flow_check` 66 · `page_doc` 103 · `page_docx` 111 · `page_import` 75.

## 0.25.76 - 2026-11-30 · 페이지 미주 · 목록 문단에도 '옆으로 흐름'

- **미주**(PG-105): 글을 고르고(또는 커서 앞 글자) 서식 줄 **[미주]** → 미주 글을 적는다. 그 글자 뒤에 번호 i, ii … 가 붙고(문서 차례 - 본문 문단과 표 칸 · 각주와 따로 · 한 글자에 둘 다면 "1,i"), 본문 맨 끝에 **미주 묶음**(구분선 · "미주" · 항목 `i. 글`)이 저절로 생긴다. 묶음의 항목을 누르면 고치고, 비우면 그 미주를 뗀다(마지막 미주를 떼면 묶음도 사라짐). 쪽 · 단 경계에서 나뉜 글 조각의 번호는 한 번만 붙는다. 글 상자 안에서는 넣지 않는다.
- Word 로 내보내면 진짜 미주(`endnotes.xml` · 번호 i, ii · 문서 끝), 머리말 · 글 상자 안의 미주는 "[미주: …]" 글로. Word 에서 가져오면 미주는 미주로(전의 "미주는 옮기지 않았다" 경고는 없어짐).
- **그림 '옆으로 흐름'을 목록 문단에서도**(DP-P29 - DP-P26 의 "목록 문단 제외"를 풂): 번호 · 글머리 기호 · 확인란 · 여러 단계 들여쓰기 모두. 그림이 왼쪽이면 글머리가 글과 함께 그림 오른쪽으로 가고(Word 와 같다), 그림 아래 줄은 목록 들여쓰기로 돌아온다.
- 글 편집 엔진(`nexa-text.js`)이 다시 그릴 때 남는 문단의 차례가 그대로면 넣고 뺀 문단만 고친다(페이지 본문 · 표 칸 · 글 상자 · 슬라이드 글 편집 공용).
- 시험: `page_ui_test` 미주 10단계(넣기 · 실행 취소 · 번호 다시 매김 · 각주와 섞임 · 표 칸 · 항목 고치기 · 묶음은 고르기 · Delete 대상 아님 · 저장 · 인쇄 사본 · 쪽 미리보기 · 비워서 떼기 · 쪽 경계 조각) · 목록 옆으로 흐름 5단계(번호 · 글머리 기호 · 확인란 · 2단계 · 오른쪽) · `pagemerge` 미주 3사례(두 창이 각각 넣어도 묶음 하나) · `page_word_test`(Word 로 열어 미주 3 · 소문자 로마) · `page_word_import_test`(Word 가 만든 미주 2개) · `nexa_text_check` 88 · `page_docx` 108 · `page_import` 74.

## 0.25.75 - 2026-11-30 · 쪽 미리보기 키보드 · 페이지 오른쪽 패널 처음 값

- **쪽 미리보기 키보드**(엔진 요청 #31): 카드를 누르면 미리보기에 초점이 가고, 그 상태에서 **↑ ↓** = 한 쪽 · **PageUp / PageDown** = 한 화면(보이는 카드 수 - 1) · **Home / End** = 처음 · 끝 쪽(슬라이드 미리보기와 같은 키). 고른 쪽으로 본문이 가고 미리보기 안에서도 그 카드가 보이게 따라간다. 끝 쪽이 짧아 본문이 끝까지 못 내려가도 고른 카드가 그대로 남고, 그 뒤 본문을 스크롤하면 다시 스크롤 위치를 따른다. 본문 · 표 칸에서 치는 키와 Ctrl · Alt 조합은 가로채지 않는다.
- **⚠ 페이지 오른쪽 패널의 처음 값 = 보임**(엔진 요청 #31 - 슬라이드 · 시트와 같다): 처음 여는 브라우저에서는 옆 패널이 펴진 채로 열린다. 접으면 접힌 채로 기억한다(전과 같음).
- 시험: `page_ui_test` 미리보기 키보드 5단계(처음 값 · 카드 초점 · ↑↓ · PageUp/Down · Home/End · 끝에서 멈춤 · 짧은 끝 쪽 · 본문 스크롤 따라감 · 본문·표 칸 키는 그대로 · Ctrl 조합 · ▤ 기억) · 패널이 접힌 채로 시작해야 하는 기존 단계는 기억 '0' 으로 시작.

## 0.25.74 - 2026-11-30 · 페이지 그림 '글자처럼'(줄 안 그림)

- **그림 배치 '글자처럼'**(PG-126 - 사용자 결정 DR-P19): 그림이 글 한 글자처럼 줄 안에 놓여 글과 함께 흐른다(배치 6가지 - 글자처럼 · 문단처럼 · 위아래 · 옆으로 흐름 · 글 앞 · 글 뒤). 그림을 누르면 그 한 글자를 고르고 속성 탭에 '그림 (글자처럼)' - 배치 · 너비. 그림 앞에서 치면 그림이 뒤로 밀리고, Backspace · Delete 한 번에 그림이 지워지며(실행 취소로 되돌림) 화살표는 그림을 한 칸으로 건너간다. 그림이 문단 맨 끝이어도 그 뒤에 글을 칠 수 있다. 서식(굵게 등)을 걸어도 그림은 그대로다.
- **표 칸 · 글 상자 안에도 그림**: 붙여넣기 · 끌어다 놓기 · [그림] 단추가 그 칸의 문단에 글자처럼 넣는다(전에는 넣을 수 없다고 알렸다). 칸 너비를 넘지 않는다.
- 큰 그림이 낀 줄도 쪽이 나뉘고(그림은 한 쪽 안에), 인쇄 · PDF(화면 그대로)에도 줄 안 그림이 나온다. 찾아 바꾸기는 그림을 건드리지 않는다.
- 문서 형식: 글 조각 `{t: "\uFFFC", img: {src, w(mm), h?, alt?}}`(길이 1 글자 · 이웃 조각과 합치지 않음 · DP-P27). Word 로 내보내면 줄 안 그림(inline), 가져올 때 글이 있는 문단 안의 그림은 글자처럼(문단이 쪼개지지 않는다), 그림만 있는 문단은 지금처럼 그림 블록. 슬라이드로 옮기는 표기에는 그림 조각이 새지 않는다.
- 시험: `page_ui_test` 글자처럼 12단계(배치 · 앞에서 치기 · Backspace · 진짜 화살표 · Delete 키 · 맨 끝 그림 뒤 입력 · 큰 그림 쪽 나눔 · 배치 오가기 · 찾아 바꾸기 · 인쇄 사본 · 표 칸 붙여넣기 · 저장) · `nexa_text_ui_test` 그림 조각 7 · `nexa_text_ime_test` 그림 앞 · 뒤 · 맨 끝에서 진짜 한글 조합 3 · `page_word_import_test`(Word 가 글 사이에 넣은 그림 → 글자처럼) · `nexa_text_check` 81 · `page_doc` 99 · `page_docx` 97 · `page_import` 73 · `page_render_check` 33.

## 0.25.73 - 2026-11-30 · 페이지 그림 배치 '옆으로 흐름' · 쪽 미리보기 배지 깜빡임

- **그림 배치 '옆으로 흐름'**(PG-103 - Word 의 정사각형 둘러싸기): 속성 탭 · 그림 오른쪽 클릭의 배치에 **옆으로 흐름** - 그림이 매인 문단의 왼쪽(기본) 또는 오른쪽 끝에 붙고, 글이 그 옆으로 흐르다 그림 아래에서 다시 온 너비가 된다(글이 짧으면 다음 문단도 옆으로 이어 흐른다). 놓는 쪽은 속성 탭 **[왼쪽] [오른쪽]** · 개체 메뉴 "오른쪽에 놓기 / 왼쪽에 놓기". 인쇄 · PDF(화면 그대로)도 같은 흐름. 목록 문단에 매이면 흐름을 쓰지 않는다(글머리 자리와 겹치므로). 다른 배치로 바꾸면 흐름 설정이 지워진다.
- 문서 형식: 그림 개체 `wrap: "square"` · `side: "left"(기본 - 적지 않음) | "right"`(rel para 일 때 · 그림만). Word 로 내보내면 정사각형 둘러싸기(`wrapSquare` · 가로 맞춤 왼쪽/오른쪽), 가져올 때는 정사각형 · 빽빽하게 · 투과 둘러싸기(문단 기준)를 모두 옆으로 흐름으로(맞춤이 없으면 가로 자리가 60mm 를 넘을 때 오른쪽).
- **고친 결함 - 쪽 미리보기 배지**: 밖에서 바뀐 문서를 다시 읽은 직후 배지가 잠깐 앞쪽 카드에 붙던 것(이제 쪽 나눔이 자리를 잡은 뒤에 센다).
- 시험: `page_ui_test` 옆으로 흐름 7단계(붙여넣은 그림 → 옆으로 흐름 · 줄이 그림과 겹치지 않음 · 그림 아래 줄 온 너비 · 놓는 쪽 · 인쇄 사본도 같음 · 목록 문단은 안 씀 · 글 앞으로 바꾸면 지워짐 · 저장) · 배지 ③ 판정을 '처음부터 맞는 쪽'으로(100ms 간격 표본에 틀린 쪽 0) · `page_doc`(square · side 통과 · 거절) · `page_docx`(wrapSquare · align) · `page_import`(왕복 · 빽빽하게 · 투과 · 맞춤 없는 자리) · `page_render_check`(floatOf · applyFloat · CSS) · `page_word_import_test`(Word 가 만든 정사각형 둘러싸기 그림 왼쪽 · 오른쪽).

## 0.25.72 - 2026-11-30 · 페이지 쪽 미리보기 배지

- **쪽 미리보기 배지**: 쪽 카드에 그 쪽에 걸린 **요청N**(AI 요청 대기) · **처리N**(세션이 처리 중) · **변경N**(확인하지 않은 변경) - 슬라이드 미리보기의 배지와 같은 모양 · 같은 뜻. 요청은 대상 블록이 놓인 쪽에(문서 전체 요청 · 끝난 요청은 달지 않음), 변경은 옆 패널 변경 탭의 점선 블록 수. 요청 · 변경 표시가 바뀔 때와 쪽 나눔 뒤에 다시 센다.
- 시험: `page_ui_test` 배지 4단계(실제 흐름 - 블록을 골라 요청 보내기 → 요청1 · 세션이 working 으로 → 처리1 · 다른 창 저장 → 그 쪽에 변경1 · [확인함] · 문서 전체 요청 · done → 배지 0).

## 0.25.71 - 2026-11-30 · 페이지 표 3차 - 행 · 열 · 표 통째 고르기 · 칸별 테두리

- **행 · 열 · 표 통째 고르기**(PG-123): 속성 탭 칸 절의 **고르기 [행] [열] [표 전체]** · 칸 오른쪽 클릭의 **행 전체 고르기 · 열 전체 고르기 · 표 전체 고르기** - 지금 칸을 기준으로 여러 칸 고르기와 같은 범위(합친 칸이 걸치면 그 칸도). 다른 칸을 누르면 풀린다.
- **칸별 테두리**: 속성 탭 칸 절의 **테두리 [기본] [바깥 굵게] [아래 굵게] [없음]** - 고른 칸들(또는 지금 칸)에. 바깥 굵게 = 고른 범위의 바깥 변만 1.5pt · 아래 굵게 = 범위의 아래 변만 · 없음 = 네 변 선 없음 · 기본 = 표의 테두리로. 문서 형식은 칸 `border` = `{top|right|bottom|left: "none" | "thick"}`(적지 않은 변은 표의 테두리 그대로 · 형식 검사가 모르는 변 · 값을 막는다).
- Word 로 내보내기 · 가져오기: 칸 `tcBorders`(없음 = nil · 굵게 = single 1.5pt). 가져올 때 Word 의 보통 굵기 칸 선은 표의 테두리로 읽는다(옮기지 않는다).
- 시험: `page_ui_test` 표 3차 5단계(통째 고르기 3가지 · 테두리 4가지 · 고른 범위가 남음 · 칸 메뉴 · 저장) · `page_doc`(border 통과 · 거절 5가지) · `page_docx`(tcBorders nil · sz 12 · tcPr 순서) · `page_import`(왕복 · 보통 굵기는 버림) · `page_render_check`(cellLook 변 스타일) · `page_word_import_test`(Word 가 만든 굵은 칸 선 - Word 자동화는 '선 없음'을 nil 로 적지 않아 없음은 왕복 시험에서만 본다).

## 0.25.70 - 2026-11-30 · 페이지 쪽 미리보기 · 슬라이드 미리보기 접기 · 글 요소 편집 상자의 글꼴

- **페이지 왼쪽 쪽 미리보기**(사용자 지시 - PG-125): 슬라이드 미리보기와 같은 모양 · 같은 기본 폭(226px). 쪽마다 축소 카드 · 쪽 번호 · 지금 쪽 표시(스크롤을 따라감) · 누르면 그 쪽으로 · 오른쪽 클릭 메뉴 · 폭 조절(120 ~ 480 · 두 번 누르면 처음 폭) · 접기/펴기(◧ · Ctrl+Shift+\\ · 더보기 메뉴 · 브라우저에 기억). 치다 멈추면 다시 그린다. 미리보기 사본은 문서와 섞이지 않고(Shadow DOM) 인쇄에는 나오지 않는다.
- **슬라이드 미리보기 접기/펴기**: 머리줄 **◧** · Ctrl+Shift+\\ · 명령 팔레트 - 페이지의 쪽 미리보기와 같은 단추 · 같은 키. 접으면 무대가 넓어지고, 상태는 브라우저에 기억한다(화면 배치 초기화에 포함).
- **고친 결함 - 슬라이드 글 요소 편집 상자의 글꼴**(엔진 요청 #30): 더블클릭해 고칠 때 편집 상자가 늘 맑은 고딕이던 것 - 이제 화면에 그려진 요소의 글꼴 · 굵기 그대로(덱 · 작업 공간 글꼴 세트 · 역할을 따름).
- 시험: `page_ui_test` 쪽 미리보기 8단계(틀 수 = 쪽 수 · Shadow 사본 · 문서 선택자 개수 그대로 · 누르면 그 쪽 · 스크롤 따라감 · 다시 그림 · 폭 끌기 226 → 326 → 최대 → 두 번 눌러 226 · ◧ / Ctrl+Shift+\\ · 인쇄 사본에 없음) · `editfont_test`(편집기 시나리오 4단계 - 편집 상자 글꼴 · 굵기 = 그려진 글꼴 · 미리보기 접기/펴기 · 무대 폭 · 축소 비율 그대로).

## 0.25.69 - 2026-11-30 · 페이지 그림 붙여넣기 · 배치(문단처럼 · 위아래 · 글 앞 · 글 뒤) · 표 열 경계 끌기 · 여러 칸 고르기 · 머리줄 메뉴

- **페이지에 그림 붙여넣기 · 끌어다 놓기**(사용자 지시): 클립보드에 그림만 있으면 커서 자리 다음에 그림을 넣는다(글이 같이 있으면 글 붙여넣기가 먼저 - 시트와 같은 규칙). 파일을 화면에 끌어다 놓아도 된다. 표 칸 · 글 상자 안에서는 본문 문단에 커서를 두라고 알린다.
- **그림 배치**(오피스의 '텍스트 배치'): 속성 탭 · 그림 오른쪽 클릭의 배치 - **문단처럼**(본문 그림) · **위아래**(매인 문단 위에 자리를 차지하고 글을 아래로 민다) · **글 앞** · **글 뒤**(자유 배치 - 끌어서 옮긴다 · 크기 손잡이는 비율 유지). 바꿔도 보이던 자리 · 크기 그대로. Word 로 내보내면 떠 있는 그림(글 앞 · 글 뒤 · 위아래 둘러싸기), 가져오기도 같다(정사각형 · 빽빽하게 둘러싸기는 아직 - 글 앞/뒤로 놓고 알린다).
- **페이지 표**: 칸 사이 세로 선을 끌어 **열 너비**를 바꾼다(양쪽 두 열만 · 표 너비 그대로). 칸을 끌거나 Shift+누르기로 **여러 칸**을 고르면 속성 탭에 "칸 N개 선택" - 채우기 · 세로 맞춤이 모두에, **고른 칸 합치기**(직사각형일 때).
- **머리줄**(사용자 지시 - 슬라이드와 같은 구성): 페이지 [⎙ 인쇄] [내보내기 ▾ - Word · PDF 두 가지 · 인쇄…] [⋯ - 쪽 설정 · 찾기·바꾸기 · 화면 배치 초기화] [▤] / 시트 [내보내기 ▾ - 📊 엑셀 내보내기 (.xlsx)] [⋯ - 시트 테마 · 글꼴 세트 · VBA · 화면 배치 초기화] [▤]. 시트의 내보내기 단추는 이제 메뉴를 연다(바로 받지 않는다).
- **슬라이드 미리보기의 복제 · 삭제 단추**를 오른쪽 위의 작은 아이콘 단추(⧉ · 🗑)로(사용자 지시 - 미리보기를 고르려다 잘못 누르지 않게).
- 그림 넣기를 세 편집기 공용 `nexa-image.js` 로(읽기 · 크기 재기 · 올리기가 같은 함수 - 처음 크기 · 자리 규칙은 화면마다 그대로).
- **고친 결함 - 페이지에서 개체를 고른 채 속성 탭 단추를 누르면** 누르는 순간 선택이 풀려 단추가 사라지던 것(도형에도 있던 결함).
- **고친 결함 - 덱 탭 막대**: 창 크기는 그대로인데 머리줄이 나중에 채워져 탭 줄만 좁아지면 지금 덱 탭이 보이는 자리 밖에 남던 것(페이지 - 덱이 많을 때) · 이제 탭 줄 너비가 바뀌면 다시 맞춘다.
- 시험: `page_ui_test` 머리줄 메뉴(페이지 · 시트) · 그림 붙여넣기 · 배치 4가지 · 표 열 경계 끌기 · 칸 범위·합치기 · `page_doc`(그림 개체 검사) · `page_docx`·`page_import`(떠 있는 그림 3종 왕복) · `page_render_check`(위아래 자리) · `page_word_import_test`(Word 가 만든 떠 있는 그림 - 글 뒤 · 위아래).

## 0.25.68 - 2026-11-29 · 세 편집기 머리줄·오른쪽 패널을 같게 · 페이지 표 속성(너비·정렬·행 높이·세로 맞춤) · 슬라이드 덱 탭 공용화

- **⚠ 페이지 · 시트 머리줄**(사용자 지시 - 슬라이드와 같은 UX): 오른쪽 패널 단추가 슬라이드와 같은 **▤**(Ctrl+\\). 페이지의 "AI 요청" 글 단추는 없어졌다 - AI 요청은 옆 패널의 **요청** 탭에서, 열린 요청 수는 ▤ 의 풍선 도움말("열린 AI 요청 N건"). 패널을 펴면 **보던 탭 그대로**(전에는 요청 탭으로 갔다). 내보내기는 강조 단추 · 인쇄는 보통 단추.
- **오른쪽 패널 폭**(페이지 · 시트): 기본 392px(슬라이드와 같음) · 패널 왼쪽 가장자리를 끌어 240 ~ min(720, 화면 절반) · 두 번 누르면 처음 폭. 폭은 브라우저에 기억한다.
- **페이지 표 속성**: 칸에 커서를 두면 속성 탭에 **표 · 행 · 열 · 칸** 절 - 표: 테두리 · **너비**(본문 너비의 10~100%) · **정렬**(왼쪽·가운데·오른쪽 - 너비가 100 보다 작을 때) · 열 비율 · 열 너비 고르게 · 표 지우기 / 행: 머리글 행 · **높이**(최소 mm - 글이 더 많으면 늘어난다) · 위·아래에 넣기 · 지우기(세로로 합친 칸이 걸친 행은 막는다) / 열: 너비 · 왼쪽·오른쪽에 넣기 · 지우기 / 칸: 채우기 · **세로 맞춤** · 합치기 · 나누기. Word 로 내보내기·가져오기도 같은 값(표 너비 %·가운데/오른쪽 · 행 최소 높이 - Word 의 '정확히' 높이는 최소 높이로 읽는다).
- **슬라이드 덱 탭 막대도 공용 `nexa-decktabs.js`** - 세 편집기가 같은 모듈. 달라진 것: ‹ › · 휠로 넘긴 뒤 지금 덱 탭으로 되돌아가지 않는다 · 화살표 한 번에 넘기는 폭이 조금 넓다 · 지금 덱을 지운 뒤 첫 덱이 시트·페이지면 그 편집기로 간다.
- 슬라이드 머리줄의 '기록' 단추를 없앴다(사용자 지시 - 옆 패널의 기록 탭과 같은 일).
- 페이지 편집기 화면 색을 슬라이드 · 시트와 같은 값으로(강조색 · 바탕 · 선). 각주 번호 색도 화면 강조색을 따라 조금 달라진다. 문서 글의 색 이름은 그대로.
- **고친 결함 - 슬라이드 표**: 글이 칸보다 커서 위로 넘친 칸을 더블클릭하면 편집 상자의 글이 보기와 다른 자리에서 시작하던 것.
- 시험: `page_ui_test` 표 속성 7단계 · 오른쪽 패널 폭(페이지 · 시트) · ▤ 단추와 펴면 보던 탭(기대를 새 동작으로 고쳐 씀) · `tbledit_test` 넘친 칸 · `page_doc`·`page_docx`·`page_import`·`page_render_check` 표 너비·정렬·행 높이·세로 맞춤 · `page_word_import_test` Word 가 만든 둘째 표(너비 60% · 가운데 · 최소/정확한 행 높이).

## 0.25.67 - 2026-11-29 · ⚠ 표 열 너비 자동(colMode) · 글꼴의 빈 글자 · 슬라이드 표 손잡이·칸 편집 · 슬라이드 옆 패널 공용화

- **⚠ 표 열 너비 자동**(사용자 결정 2026-11-29 - 개발 세션이 전달): 렌더 표(`table`)의 `colMode` - 없으면 **자동**(짧은 열은 글 폭만큼, 남는 너비는 글이 긴 열에 글 양에 비례 · 그다음 행 높이를 글에 맞춤), `"manual"` = 사용자 지정(`colW` 그대로). **기존 표는 `colMode` 가 없어 자동이 된다** - 다음 빌드 · `scale_fonts --fit-tables` · 편집기에서 칸 글을 고칠 때 열이 다시 나뉜다(저장된 덱을 내보내기만 하면 그대로). 병합 칸이 있는 표 · `plan-table` · 표 객체(`table-obj`)는 그대로.
- 편집기(슬라이드): 표 속성에 **열 너비 [자동] · [사용자 지정]** · 표 메뉴에 같은 항목. 열 경계를 끌거나 열 비율(`colW`)을 적으면 사용자 지정이 되고, 칸 글을 고치면 엔진과 같은 기준으로 다시 맞춘다(서버 `POST /api/fittables/<덱>` - 덱 파일은 건드리지 않고 맞춘 장을 돌려준다).
- **고친 결함 - 슬라이드 표의 행 손잡이·행 띠가 실제 선보다 6px 아래**에 있던 것 · **칸 편집 상자의 글 자리**가 보기와 달랐던 것(이제 그려진 칸과 같은 글꼴 · 줄 높이 · 줄 나눔 · 글 자리).
- **고친 결함 - 글꼴의 빈 글자**: 어떤 회사 서체는 — – • 같은 기호를 자리만 두고 그리지 않아(빈 글자) 화면 · PowerPoint 에서 빈칸이었다. 화면은 그 글자를 `@font-face` 의 `unicode-range` 에서 빼 다음 글꼴이 그리고(같은 파일을 "이름 굵기" 별칭으로도 등록 - 내 PC 에 설치된 같은 글꼴보다 이 규칙이 이긴다), PPTX 는 그 글자만 맑은 고딕 조각으로 나눈다(재는 글꼴 파일 `measure` 가 없는 세트는 그대로).
- 슬라이드 옆 패널의 기록 · 변경 탭을 공용 `nexa-side.js` 로 옮겼다 - 세 편집기가 같은 모듈(보이는 동작은 같다).
- 시험: 편집기 `tbledit_test`(손잡이 = 칸 선 1px 안 · 편집 상자 = 그려진 칸 · 자동/사용자 지정 · 칸 글 → 행 높이) · `tblfit_test` 26사례(열 자동 · `/api/fittables`) · 새 `pptx_blank_test`(빈 글자 조각 나눔). 등록된 작업 공간의 PPTX 비교(engine_regress): 달라진 46장은 모두 빈 글자 조각 나눔(글 · 위치 · 표 같음).

## 0.25.66 - 2026-11-29 · `scale_fonts --fit-tables`(표 행 높이만 맞춤) · scale_fonts 가 서버로 저장할 때 죽던 것

- **`scale_fonts <덱> --fit-tables`**: 글자 크기는 그대로 두고 표의 행 높이만 칸의 글에 맞춘다 - 이미 만든 덱 · 글꼴 세트를 바꾼 뒤 표의 글이 이웃 행과 겹칠 때. 넘치는 행이 없는 장은 건드리지 않는다 · `--dry-run` · `--out` 그대로.
- **고친 결함 - 서버가 떠 있을 때 `scale_fonts` 저장이 죽던 것**(`--ratio` 도 같았다 - 전부터 있던 결함): 저장 경로가 보는 선택 항목이 빠져 AttributeError 로 끝났다(덱은 바뀌기 전에 죽어 그대로였다). 이제 서버로 저장한다(원장 · 백업).
- 시험: `tblfit_test` 명령 5사례(미리 보기 · 파일로 · 인자 없음 오류 · 서버가 떠 있을 때 저장 = 회귀 · 다시 돌리면 바꿀 것 없음) - 고치기 전 코드에서는 서버 저장 사례가 그 AttributeError 로 실패함을 확인.

## 0.25.65 - 2026-11-29 · 페이지·시트에도 덱 탭 막대 · 시트 옆 패널 공용화 · 표 행 높이를 글에 맞춤

- **페이지 · 시트 머리줄에도 덱 탭 막대**(슬라이드와 같은 모양 - 공용 `nexa-decktabs.js`): ☰(덱 목록) · 덱 탭들(유형 기호 + 제목 · ★ 시작 덱 · 지금 덱 강조) · ＋(새 덱 - 유형 선택) · 탭 오른쪽 클릭(제목 바꾸기 · 복제 · 시작 덱으로 · 덱 삭제(휴지통) · 새 덱…) · 탭이 넘치면 ‹ ›. 전에는 "☰ 목록" 단추 하나뿐이라 다른 덱이 보이지 않았다. 고치는 중에 다른 탭을 누르면 저장한 뒤 옮긴다 · 다른 창이 덱을 만들거나 지우면 탭이 저절로 따라온다.
- 시트 옆 패널의 탭 전환 · 기록 · 변경을 페이지와 같은 공용 모듈(`nexa-side.js`)로 옮겼다 - 보이는 동작은 같다(변경 탭의 접기·표시 전환이 바로 그려진다).
- **고친 결함 - 표 글이 이웃 행과 겹치던 것**: 칸의 글이 여러 줄로 나뉘어도 행 높이가 레이아웃 값(예: 46px)에 고정돼 화면에서 아래 행과 겹쳤다(글꼴 세트를 폭이 넓은 것으로 바꾸면 더 잦다). 이제 행 높이 = max(레이아웃 값, 글 높이)이고, 빌드가 표를 맞춘 뒤 아래 요소를 민다(`fontScale` 이 없어도). 검사에 `t2.cutoff.cell`(칸의 글이 행 높이를 넘침)을 더했다.
- **고친 결함 - 쪽 번호 꼬리표가 장마다 '한 줄 폭 넘침'으로 잡히던 것**: 검사가 `{page}` 자리표시를 그 장의 쪽 번호로 바꿔서 잰다.
- 시험: `page_ui_test` 덱 탭 막대 페이지 · 시트 각 11단계 · `tblfit_test`(11사례 - `run_all`·`verify quick` 에 등록). 예제 덱 검사 결과는 고치기 전과 같다(`t2.cutoff.cell` 0).

## 0.25.64 - 2026-11-29 · 페이지 옆 패널(속성 · 요청 · 기록 · 변경) · 실시간 연결 다시 붙기 · 시작 페이지 유형 표시

- **페이지에도 오른쪽 옆 패널**(사용자 지시 2026-11-29 "슬라이드·시트처럼 객체 정보 · AI 요청 목록 · 기록 · 변경을 페이지에도 동일하게"): 탭 넷 - **속성**(문단: 스타일·정렬·줄 간격·바탕·목록 / 표 칸의 문단 / 그림: 너비·정렬·설명 / 도형·글 상자: 위치·크기·채움·선·순서 / 선택이 없으면 문서) · **AI 요청**(전과 같음 - 처음 탭) · **기록**(저장 전 백업 목록 · [되돌리기]) · **변경**(원장 - 확인하지 않은 변경의 블록에 파란 점선 · [확인함] · [최근 3개 표시] · [표시 끄기] · 묶음 [표시/숨기기] · [직전으로] · 출처 필터 전체·편집·협업·AI·빌드·외부 · 항목을 누르면 그 블록으로). 슬라이드·시트와 같은 동작이고, 공용 모듈 `nexa-side.js` 로 만들었다(시트·슬라이드를 이 모듈로 옮기는 것은 다음).
- 페이지에서도 **엔진이 바뀌면 갱신 알림**("새로 고침" · 고치는 중이면 "저장하고 새로 고침" · ✕) · 밖에서 바뀐 문서를 다시 불러오면 알림("… 무엇이 바뀌었는지는 변경 탭").
- **고친 결함 - 서버를 재시작한 뒤 '함께 보는 사람'이 0 으로 남던 것**(세 편집기): 재시작하는 동안 허브 중계가 502 를 주면 실시간 연결이 영영 닫혀, 새로 고칠 때까지 다른 창이 보이지 않았다(판은 폴링으로 따라왔다). 이제 닫히면 3초 뒤 · 그 뒤 7초마다 살펴 스스로 다시 붙는다. 함께 보는 사람이 없으면 "함께" 칩을 숨긴다("함께 0" 이 보이던 것).
- **시작 페이지의 유형 표시**: 페이지 덱만 있는 작업 폴더가 "슬라이드" 로 표시되던 것 - 유형 배지가 슬라이드 · 시트 · 페이지를 따로 센다.
- 시험: `page_ui_test` 옆 패널 15단계(새 문서 pgside) · `live_test` 다시 붙기 · 함께 0 칩(슬라이드 · 시트) · `hub_page_test` 페이지 유형 배지.


## 0.25.63 - 2026-11-29 · ⚠ ☰ 덱 목록을 세 편집기에서 같게 · "새 덱…" 하나로

- **⚠ 메뉴가 바뀜**(사용자 결정 2026-11-29 "덱이라고 구분하고 덱의 유형이 슬라이드, 페이지, 시트 중 선택 · 페이지에서도 새 덱 추가가 보이게"): 슬라이드 · 시트 · 페이지 편집기의 ☰ 덱 목록이 같은 모양이다 - 머리 "덱 N개" · 덱마다 유형 기호(▭ ▦ ¶)와 제목(★ 시작 덱 · 슬라이드는 장 수) · 맨 아래 **"새 덱…" 하나**. 전의 "새 문서 · 새 덱 · 새 시트"(슬라이드) · "새 문서 · 새 시트"(시트) · "새 문서"(페이지)가 모두 "새 덱…"이 됐다. 슬라이드 덱 탭 오른쪽 클릭 메뉴의 맨 아래도 "새 덱…".
- 새 덱 창: 제목 "새 덱" · 유형 칩 위에 "유형" · 제목 자리 글 "새 덱 제목"(세 유형 같음). 고른 유형의 편집기로 연다.
- 페이지 화면의 목록 단추는 "☰ 목록"(시트와 같게).
- 시험: `page_ui_test` 새 덱 왕복(슬라이드 → 시트 → 페이지 → 슬라이드 - 메뉴 글이 세 편집기에서 같은 규칙 · 창 제목·유형) · `ux4_test` · `deck_test` 를 새 메뉴로 고쳐 씀.

## 0.25.62 - 2026-11-29 · 종류 이름을 슬라이드 · 시트 · 페이지로 · 홈에 ＋ 새 페이지 · 다단 표 머리글 사본 높이

- **⚠ 화면 문구가 바뀜 - 종류 이름에서 괄호와 제품 이름을 뺐다**(사용자 지시 2026-11-29): 새 문서 만들기의 종류 칩 "시트(엑셀)" · "페이지(워드)" → **슬라이드 · 시트 · 페이지**, 새 문서 창의 종류 설명 "발표 자료 (PowerPoint)" · "표 · 계산 (Excel)" · "문서 (Word · Pages)" → "발표 자료" · "표 · 계산" · "문서", 덱 목록 메뉴 "새 시트(엑셀)" → "새 시트", 새 시트 창 제목 · 시트 테마 안내 · 종류 칩·홈 단추의 마우스 설명(title)에서도 제품 이름을 뺐다("(실험 기능)" 표시도 - 페이지는 기본으로 켜져 있다). 파일 형식을 말하는 단추("Excel 가져오기" · "Word 문서 (.docx)" 등)는 그대로.
- **홈 우측 상단에 ＋ 새 페이지**(사용자 지시 2026-11-29): ＋ 새 시트 옆. 누르면(또는 주소 `#new-page`) 종류 '페이지'가 골라진 채 새 문서 만들기가 열린다. 페이지가 꺼진 허브에서는 보이지 않는다.
- **고친 결함 - 다단 표의 머리글 사본이 원본보다 낮던 것**(PG-121): 조각 머리에 되풀이한 머리글 행이 윗선만큼 낮아 뒤 블록이 사본 수만큼 위로 올라가, 150% 에서 다음 쪽 머리의 글 줄이 쪽 본문 밖에 걸쳤다(100% 에서도 2px 올라가 있었다). 사본도 원본과 같은 높이로 그린다.
- 시험: `hub_page_test` ＋ 새 페이지(켬·꺼짐 · #new-page) · `page_ui_test` 새 문서 창 칩 글에 괄호·제품 이름 없음 · 다단 배율(3단 조합)의 150% 걸친 줄을 판정으로 · 머리글 사본 높이 = 원본 · `ux4_test` 메뉴 문구.


## 0.25.61 - 2026-11-29 · 페이지 - 배율을 되돌린 뒤 다단 배치가 달라지던 것

- 배율을 바꾸면 쪽 나눔을 처음부터 다시 잰다. 전에는 끼워 둔 것을 둔 채 이어 재서, 150% 로 키웠다가 100% 로 되돌리면 다단 문서의 배치가 처음과 달라질 수 있었다(문단 조각 수 · 단 끝 자리 - 3단 · 각주 · 구분선이 같이 있는 문서에서 확인).
- 알려진 한계(그대로): 100% 가 아닌 배율에서는 글자 자리 반올림 때문에 줄 나눔이 100% 와 조금 달라 단 끝 자리가 20px 안팎 다를 수 있다(쪽 수는 같았다).
- 관찰(고치지 않음 · PG-121): 3단 조합 문서를 150% 로 키우면 글 줄 2개가 쪽 본문 밖에 걸친다(100% 에서는 없음 · 이번 수정 전부터). 시험은 값을 덤프로 남긴다.
- 시험: `page_ui_test` 다단 배율 - 2단 문서(pgcth2)와 3단 조합 문서(pgzm - 구분선·단 균형·머리글 표·각주). 3단 조합 단계는 고치기 전 코드에서 실패하는 것을 확인했다(문단 조각 2 → 3 · 단 끝 자리).


## 0.25.60 - 2026-11-29 · 페이지 - 단 사이 구분선

- **단 사이 구분선**: 다단 구역의 단 사이에 세로선을 그을 수 있다 - 서식 막대 [단] → "단 사이 구분선"(지금 구역이 2단 이상일 때. 켜져 있으면 표시). 선은 단 사이 간격의 가운데에, 쪽마다 그 구역의 글이 놓인 높이만큼 그려지고 인쇄·"PDF(화면 그대로)" 에도 나온다.
- 형식: 단 설정에 `line: true` - 문서 전체(`page.columns`)와 구역 나누기 블록의 `columns` 가 같은 모양. 쪽 설정에서 단 수를 바꿔도 남는다. 저장 검사는 true/false 만 받는다.
- Word: 내보내면 그 구역의 `w:cols` 에 `w:sep="1"`, 가져오면 `w:sep` 이 `line` 이 된다.
- 시험: `page_ui_test` 단 구분선(새 문서 pgcln · pgcln2 · pgcln3) · 본 시나리오의 시간 상한을 600초로(시험 문서가 늘어 러너 기본 240초를 넘음).


## 0.25.59 - 2026-11-29 · 페이지 - 다단 표의 머리글 행 되풀이 · 머리글을 고쳐도 사본이 옛 글로 남던 것

- **다단 구역의 표 - 머리글 행 되풀이**: 표가 다음 단·다음 쪽 첫 단으로 이어질 때 머리글 행을 그 조각의 머리에 되풀이한다(1단 표가 쪽을 넘을 때와 같은 조건 - 머리글 높이가 쪽의 반보다 작을 때). 사본은 화면·인쇄에만 있다 - 편집되지 않고 저장 문서·DOCX 에는 머리글 행이 한 번만 있다.
- **고친 결함 - 머리글 칸의 글을 고쳐도 되풀이한 사본이 옛 글로 남던 것**(1단 표의 쪽 넘김 사본에도 전부터 있던 문제): 행 높이가 그대로인 편집이면 쪽 나눔이 "바뀐 것 없음"으로 끝나 사본이 다시 만들어지지 않았다. 이제 쪽 나눔이 끝날 때 원본과 달라진 사본의 내용을 새로 채운다.
- 시험: `page_flow_check` 57 · 58 · `page_ui_test` 다단 표 머리글 8단계(새 문서 pgcth · pgcth2) · 1단 표 머리글 사본(pgh1).


## 0.25.58 - 2026-11-29 · 페이지 - 구역 나누기 표시 줄을 본문 너비로

- 다단 구역을 끝내는 구역 나누기 표시 줄("여기서부터 N단")이 마지막 단 너비로만 그려지던 것을 본문 너비로 고쳤다(구역 나누기 블록 자체는 늘 한 단). 2단 → 3단처럼 다단에서 다단으로 바뀔 때도 앞 구역의 단 높이를 고르게 맞춘다.
- 시험: `page_ui_test` 단 균형 2단계(표시 줄 너비 · 2단 → 3단).


## 0.25.57 - 2026-11-29 · 페이지 - 구역 끝에서 단 높이를 고르게

- **바뀐 동작 - 다단 구역이 구역 나누기로 끝날 때**(뒤에 단 수가 다른 구역이 이어질 때): 그 구역의 마지막 쪽에서 **단 높이를 고르게** 맞춘다(Word 의 "이어서" 구역 나누기와 같다). 전에는 왼쪽 단부터 채워 글이 왼쪽에만 몰리고 뒤 구역이 그 아래에서 시작했다. 뒤 구역은 고르게 맞춘 높이 아래에서 시작한다.
- 그대로인 것: 문서 끝에서 끝나는 다단 구역(왼쪽 단부터 채움) · 쪽 나누기·단 나누기가 든 구역 · 여러 쪽에 걸친 구역의 앞쪽 쪽(꽉 채움 - 마지막 쪽만 고르게).
- 시험: `page_flow_check` 51~56 · `page_ui_test` 단 균형 6단계(새 문서 pgbal · pgbal2).


## 0.25.56 - 2026-11-29 · ⚠ 페이지 인쇄가 모든 문서에서 화면 그대로 · 다단 구역의 표를 단 경계에서 나눔

- **⚠ 바뀐 동작 - 페이지 문서의 인쇄·"PDF(화면 그대로)"**: 1단 문서도 다단 문서처럼 **쪽 사본 방식**으로 찍는다(화면 배치를 쪽마다 그대로). 달라지는 것: **쪽 아래 각주가 그 쪽에** 찍힌다(전에는 문서 끝에 모았다) · **도형·글 상자가 화면 자리 그대로** 찍힌다(전에는 매인 문단 안으로 옮겨 찍어 다른 쪽에 나올 수 있었다) · 머리말·꼬리말·쪽 번호도 화면의 것이 찍힌다. 쪽 수와 쪽마다 들어가는 글은 화면과 같다. 쪽 사본을 만들다 오류가 나면 예전 방식으로 찍는다(대비).
- **다단 구역의 표를 단 경계에서 행 단위로 나눈다**: 전에는 표가 통째로 다음 단으로 갔다. 이제 넘치는 행부터 다음 단(마지막 단이면 다음 쪽 첫 단)으로 이어진다. 세로로 합친 칸이 단 끝에 걸리면 그 묶음째 넘어간다. 머리글 행 되풀이는 다단에서 아직 없다.
- 시험: `page_flow_check` 45~50 · `page_ui_test` 다단 표 7단계(새 문서 pgctb · pgctb2) · 인쇄 5단계를 새 동작으로 고쳐 씀 · 1단 문서 PDF 의 각주·글 상자 쪽.


## 0.25.55 - 2026-11-29 · 다시 읽는 사이 저장까지 끝난 편집이 화면에서 덮이던 것 · 요청 표시가 '처리 중'으로 안 바뀌던 것

- **밖의 변경을 다시 읽는 사이 내 편집의 저장까지 끝나면**(세 편집기 공통): 읽기 요청을 보낸 뒤 내가 고치고 저장까지 끝나면 "고치는 중·저장 중" 검사를 모두 지나, 읽어 온 옛 문서가 화면을 덮었다 - 서버에는 값이 있는데 화면만 옛 값이 되고 다음 판 확인(길면 15초 뒤)에야 바로잡혔다. 이제 읽기를 시작할 때의 저장 시각을 찍어 두고(`NexaDoc.readMark`), 끝났을 때 달라졌으면 읽은 것을 버리고 잠시 뒤 다시 확인한다. 큰 시트의 "친 수식이 안 들어가고 원래 값이 남는" 간헐(PG-114)의 원인 후보다(확정은 아님).
- **요청 표시가 '처리 중'으로 안 바뀌던 것**(간헐): 요청 패널이 목록을 읽은 뒤 판을 읽어, 그 사이 요청 상태가 바뀌면(열림 → 처리 중) 새 판을 이미 본 것으로 쳐 화면이 옛 상태로 남았다 - 판을 먼저 읽는다.
- 배포 상태 읽기(`engine_deploy.status`)도 바꿔 쓰기와 겹치면 잠깐 다시 읽는다(0.25.44 의 `procutil.read_json` 을 이 자리에도).
- 시험: `nexa_doc_check` 12 · 13 · `sheetbig`·`live_test`·`fmlref` 실패 덤프 보강.

## 0.25.54 - 2026-11-29 · 페이지 - 쪽 사본 인쇄를 가볍게(그 쪽에 보이는 것만 복제)

- 다단 문서의 인쇄·"PDF(화면 그대로)"(0.25.52 의 쪽 사본 방식)가 쪽마다 문서 전체를 복제하던 것을, **그 쪽에 보이는 블록과 층(쪽 아래 각주 · 개체 · 머리말·쪽 번호)만** 복제하게 바꿨다 - 쪽 수가 많은 문서에서 인쇄 준비가 가벼워진다. 찍히는 결과는 같다(쪽 수 · 쪽마다 든 글 · 각주·글 상자의 쪽).
- 시험: `page_ui_test` 다단 인쇄(부분 복제) - 새 문서 pgprm(문단 48 · 각주 2 · 글 상자 2 · 6쪽) · 시험 러너(smoke)가 200자 넘는 실패 사유를 버리던 것을 1,500자까지 찍게.

## 0.25.53 - 2026-11-28 · 페이지 - 인쇄 뒤 쪽 나눔 다시 재기

- **인쇄가 끝났는데 아직 인쇄 매체일 때**(브라우저가 "인쇄 끝"을 매체 복귀보다 먼저 알리는 경우): 그 사이에 쪽 나눔이 인쇄 규칙으로 다시 계산돼 화면 쪽 수가 틀어질 수 있었다(예: 3쪽 → 2쪽). 이제 화면 매체로 돌아올 때까지 쪽 나눔 계산(예약된 것 포함)을 쉬고, 돌아온 뒤 한 번 다시 잰다 - 다단·1단 문서 모두.
- 시험: `page_ui_test` 인쇄 뒤 다시 재기 4단계(다단 pgprn · 1단 pgflow).

## 0.25.52 - 2026-11-28 · 페이지 - 다단 문서의 인쇄·PDF(화면 그대로)가 화면과 같다

- **다단 구역이 있는 문서의 브라우저 인쇄·"PDF(화면 그대로)"**: 쪽 수와 쪽마다 들어가는 글이 화면과 같다(전에는 쪽 수가 달랐다 - 알려진 한계 DP-P17 을 풂). 인쇄할 때 종이를 쪽 수만큼 복제해 쪽 크기 상자에 넣고 그 쪽 구간만 보이게 한다(화면 배치 그대로 찍는다).
- 다단 문서에서는 **쪽 아래 각주가 인쇄에도 그 쪽에** 나오고(문서 끝에 모으지 않는다), 머리말·꼬리말·쪽 번호와 도형·글 상자도 화면 자리 그대로 찍힌다.
- 1단 문서의 인쇄는 예전 방식 그대로다(쪽 아래 각주는 아직 문서 끝에 모인다).
- 시험: `page_ui_test` 다단 인쇄(새 문서 pgprn - PDF 쪽 수·쪽별 글 = 화면 · 각주 · 머리말·쪽 번호 · 글 상자 · 인쇄 진입/복귀) · PDF 쪽 수 세기를 `pdf_text` 로(글자 세기는 Chrome PDF 의 쪽을 덜 세는 경우가 있었다).

## 0.25.51 - 2026-11-28 · ⚠ 시트 선택 표시가 바뀜(엑셀처럼) · 선택이 남던 것 · 다단 문서 인쇄 쪽 수

- **⚠ 모양이 바뀜 - 시트의 선택 표시**(사용자 제보: "100% 에서 선택 상자가 조금 벗어나고 어색" · "G8 선택 후 I10 을 고르면 G8 상자가 남음"):
  - **상자가 격자선 위에 놓인다**: 선택 상자의 오른쪽·아래 변이 격자선보다 1~2px 바깥에 그려지던 것을 네 변 모두 칸의 격자선 위로 맞췄다(50~150% 배율 모두). 복사 점선 · 채우기 미리 보기 · 변경 표시도 같이 1px 옮겨졌다.
  - **범위는 굵은 테두리 하나**: 범위를 고르면 기준 칸에 굵은 상자가 따로 겹쳐 그려지던 것을 없앴다 - 엑셀처럼 범위 테두리 하나에 기준 칸만 색을 비운다. 칸 하나(합친 칸 하나)를 고르면 전처럼 굵은 상자.
  - **선택이 남거나 계속 늘어나던 것**: 마우스를 뗀 것을 화면이 놓치면(창 밖에서 떼는 등) 버튼 없이 움직이기만 해도 선택이 처음 칸에서 계속 늘어났다. 칸 고르기 · 수식 참조 고르기 · 채우기 · 행·열 크기 끌기 모두, 버튼이 떨어진 채 움직이면 끌기를 끝낸다.
- **페이지 - 다단 문서의 인쇄·"PDF(화면 그대로)" 쪽 수**: 단 나누기·구역 나누기 블록도 인쇄에서 쪽을 넘기던 것을 쪽 나누기 블록만 넘기게 고쳤다 - 다단 문서의 Chrome PDF 쪽 수가 화면과 ±1 안으로 맞는다(시험 문서: 화면 2쪽 · PDF 3쪽, 전에는 4~5쪽). 단 경계에서 나뉜 문단이 쪽 끝을 넘는 문서의 인쇄는 아직이다(PG-110 2단계).
- 시험: `sheetsel_test`(선택 표시 4단계) · `page_ui_test` 다단 Chrome PDF 쪽 수를 일반 판정으로.

## 0.25.50 - 2026-11-28 · 페이지 - 다단 구역에서 각주가 달린 문단도 단 경계에서 나눈다

- **바뀐 동작**: 0.25.49 에서 통째로 넘기던 "각주가 달린 문단"도 넘치는 줄부터 다음 단(마지막 단이면 다음 쪽 첫 단)으로 잇는다. 줄마다 그 줄의 각주 높이를 그 쪽의 각주 자리로 잡고(1단의 줄 나눔과 같은 규칙), 꼬리가 다음 쪽으로 가면 꼬리 줄의 각주도 다음 쪽 아래에 놓인다. 각주 번호는 한 번씩만 보인다.
- 여전히 통째로: 바탕색/테두리가 있는 문단 · 윗주 · 그림/개체가 든 문단 · 표. 저장 문서·DOCX(`footnotes.xml`)는 그대로.
- 시험: `page_flow_check` 43 · 44 · `page_ui_test` 다단 각주 나눔 6단계(새 문서 pgcsf).

## 0.25.49 - 2026-11-28 · 페이지 - 다단 구역의 문단을 단 경계에서 나눈다

- **⚠ 바뀐 동작 - 다단 구역에서 단에 다 안 들어가는 문단**: 전에는 문단이 통째로 다음 단으로 갔다. 이제 **넘치는 줄부터 다음 단**(마지막 단이면 다음 쪽 첫 단)으로 이어진다. 외톨이 줄 규칙은 1단과 같다.
- 나누지 않는 것(전처럼 통째로): 각주가 달린 문단 · 바탕색/테두리가 있는 문단 · 윗주 · 그림/개체가 든 문단 · 표.
- 문서는 그대로다 - 화면에서 꼬리 줄을 보이는 곳만 옮길 뿐이라 저장한 문서·DOCX 내보내기(`w:cols`)는 바뀌지 않는다. 글 치기·한글 조합·화살표·실행 취소·확대(150%)도 나뉜 문단에서 그대로 된다.
- 알려진 한계(그대로): 다단 문서의 브라우저 인쇄·"PDF(화면 그대로)" 는 쪽 수가 화면과 다르다(PG-110).
- 시험: `page_flow_check` 33~42 · `page_flow_ui_test` 3단계 · `page_ui_test` 다단 나눔 7단계(새 문서 pgcsp).

## 0.25.48 - 2026-11-28 · 슬라이드 - 여럿 고른 것 중 하나를 누르면 그것만 · 지워진 문서로 나가던 변경 목록 404

- **⚠ 바뀐 동작 - 슬라이드에서 여럿 고른 상태로 그중 하나를 (끌지 않고) 누르기만 하면 그것만 남는다**(페이지·시트와 같은 기준 - DP-P20 · PowerPoint 와 같음). 끌면 고른 것이 모두 같이 움직이고 여럿 선택은 유지된다. Shift/Ctrl 누르기(더하기·빼기)와 오른쪽 클릭(여럿 유지)은 그대로.
- 슬라이드의 화살표 걸음(1px / Shift 8px)과 범위 고르기 판정이 공용 함수(`NexaObjects.nudge` · `inBox`)를 쓴다 - 값·판정은 그대로.
- **지워진 문서로 나가던 변경 목록·검사 요청의 404**: 0.25.45 가 막은 것은 덱 다시 읽기뿐이라, 원장이 자랐다는 판 정보를 받은 직후 문서가 지워지면 변경 목록(`/api/changes`)·레이아웃 검사(`/api/check`) 요청이 404 를 냈다. 두 요청도 `?gone=ok` 로 읽고 없으면 `{gone: true}` 를 받아 버린다(슬라이드 · 시트 옆 패널).
- 시험: `slidedrag_test` 여럿 고르기 · 지워진 덱의 변경 목록 단계.

## 0.25.47 - 2026-11-28 · 원장 재생 검사 - 백업 이름 중복을 따로 알림

- `ledger verify`(`python3 nexa.py ledger verify <덱>`)가 원장 두 줄 이상이 같은 백업 이름을 쓰는 것을 찾아 "백업 이름 … 을 줄 [a, b] 이 같이 쓴다"로 알린다(`backup.dup`) - 0.25.46 이전에 연달아 저장해 뒤 저장이 앞 백업을 덮은 흔적을 가릴 수 있다. 시험: `ledger_verify_test` b2.

## 0.25.46 - 2026-11-28 · ⚠ 연달아 저장하면 기록(백업)이 덮이던 결함 · 시트 수식 조각 미리 보기 보강

- **⚠ 고친 결함 - 연달아 저장하면 앞 백업이 덮였다**: 저장 전 백업(`decks/.history/<덱>/<시각>.json`)의 이름이 시각뿐이고 겹침 처리가 없었다. Windows 의 Python 3.12 이하는 시계가 약 15.6ms 눈금이라, 그 안에 저장이 두 번 들어가면 같은 이름이 되어 **뒤 저장이 앞 백업을 덮어썼다**(여러 창·AI 가 동시에 저장할 때 - 그 백업으로 되돌리거나 원장을 재생하면 틀린 내용을 본다). 이제 `ledger.backup_name` 이 이름을 겹치지 않게 잡는다(같은 시각이 있으면 마이크로초를 하나씩 올림 - 이름 형식·정렬 순서는 그대로). 서버 저장 · `save_deck.py` · `build_deck.py` 가 같이 쓴다. 이미 덮인 과거 백업은 되살아나지 않는다.
- **시트 - 고른 수식 조각 미리 보기**: 선택만 바꿨을 때 미리 보기를 띄우는 길이 `selectionchange` 이벤트 하나뿐이라, 그 이벤트가 늦거나 빠지면 풍선이 뜨지 않았다(간헐). 셀 편집기·수식 줄의 select · keyup · mouseup 에서도 띄운다(원인은 미확정 - 보강).
- 시험: `backupname` 묶음(이름 300번 - 안 겹침 · 순서) · `collab_sim` 원장 재생 실패 덤프 · `fmlref_test` 미리 보기 실패 덤프.

## 0.25.45 - 2026-11-28 · 지운 문서를 다시 읽던 404 · 슬라이드 실행 취소 기록 정리

- **다시 읽기 직전에 지워진 문서**: 밖의 변경을 알고 다시 읽으러 가는 사이 그 문서가 지워지면 404 오류가 났다(슬라이드는 읽지도 않았는데 "다시 불러왔습니다"까지 뜸). 다시 읽기는 `GET /api/deck/<id>?gone=ok` 로 읽고, 없으면 서버가 404 대신 `{gone: true}` 로 답해 세 편집기가 조용히 넘어간다(다음 판 확인이 '지워진 문서'로 처리). 처음 열기는 그대로 404.
- **슬라이드 실행 취소 기록**: 끌기·글 편집의 기록도 공용 모듈(`NexaDoc.history`)로 넣는다(150개 상한을 같이 따름). 바뀐 것이 없을 때(표의 마지막 행·열 지우기 거절 · 바꾸기에서 바꿀 곳 없음)는 되돌리지 않고 기록만 버린다 - 다시 실행 단추가 켜지지 않고 저장도 예약되지 않는다.
- 시험: `slidedrag_test` 에 바꿀 곳 없음 · 다시 읽기 직전에 지워진 덱 단계.

## 0.25.44 - 2026-11-28 · 실행 취소·다시 실행을 공용 모듈로 · 상태 파일 읽기 재시도

- **실행 취소·다시 실행 `NexaDoc.history`**: 기록(snapshot) · 되돌리기 · 다시 실행 · 밖의 변경을 받을 때의 봉인이 `nexa-doc.js` 의 한 기준으로(슬라이드·시트·페이지). 동작은 그대로다 - 페이지 고유는 선택 기억, 슬라이드의 끌기·글 편집 기록 자리는 그대로.
- **상태 파일 읽기를 재시도로(`procutil.read_json`)**: 감시가 1초마다 하트비트 파일을 바꿔치기하는 순간에 허브가 읽으면 Windows 에서 읽기가 실패해, 수동 세션 끊기가 "끊을 세션 없음"으로 답하거나 엔진 요청 큐가 빈 것으로 보일 수 있었다 - 하트비트 · 세션 상태 · 엔진 요청 큐 읽기를 재시도로 바꿨다(배포 상태 읽기는 아직).
- 시험: `nexahistory` 묶음(계산 16사례).

## 0.25.43 - 2026-11-28 · 페이지 편집기에 실시간 연결 - 밖의 변경 즉시 반영 · 함께 보는 사람

- **밖의 저장을 바로 받는다**: 페이지 편집기도 실시간 연결(`nexa-live.js`)을 쓴다 - 다른 창·AI 의 저장이 1초 안에 화면에 반영되고, 3초 폴링은 연결이 살아 있는 동안 15초 안전망만 돈다.
- **함께 보는 사람 표시**: 머리줄에 "함께 N" 칩, 그 사람이 있는 문단 왼쪽에 색 띠(이름은 띠에 마우스를 올리면). 그 창이 나가면 사라진다.
- 문서가 지워지면 실시간 연결도 끊는다(`NexaLive.stop()` - 위치도 더 보내지 않는다).
- 시험: `page_ui_test` 실시간 5단계(연결 건강 · 즉시 반영·판 호출 수 · 칩·띠와 사라짐 · 내 저장 직후 밖의 저장은 1.5초쯤 뒤 반영).

## 0.25.42 - 2026-11-28 · 시트 - 다시 읽는 사이 옮긴 선택이 되돌아가던 것

- **밖의 변경을 다시 읽는 사이 다른 칸·탭으로 갔으면 그 자리를 지킨다**: 전에는 읽기 시작할 때의 칸으로 선택을 되돌려, 이어 친 값이 옛 칸에 들어갔다(옛 칸의 값이 덮임).
- **다시 읽는 사이의 편집이 덮일 수 있던 틈**: "읽는 사이 고쳤는가" 검사와 문서 교체 사이에 있던 기다림(테마·VBA 준비)을 검사 앞으로 옮겼다.
- 시험: `reloadrace_test` 시트 단계(다시 읽는 사이 옮긴 선택 - 고치기 전 판으로는 실패 확인) · `sheetbig_test` 먼 칸 고치기 실패 덤프 늘림.

## 0.25.41 - 2026-11-28 · 페이지 편집기도 공용 밖의 변경 따라가기로

- **페이지 편집기가 `NexaDoc.follower` 를 쓴다** - 자체 poll 을 걷어 세 편집기가 같은 기준이 됐다. 달라진 동작: 내 저장이 끝난 뒤 1.5초 안이면 다시 읽기를 미룬다 · 지워진 문서 판정에 판 "0"/없음이 더해졌다 · 처리 중에 온 판은 버리지 않고 마지막 하나를 이어서 처리한다.
- 그대로인 것: 3초 주기 · 충돌 배너가 떠 있거나 가려진 창에서는 쉼 · 지워지면 폴링 멈춤 · 선택과 표 칸 초점 지키기 · 토스트 문구.

## 0.25.40 - 2026-11-28 · 밖의 변경 따라가기를 공용 모듈로 · 목록에 없는 덱 주소

- **밖의 변경 따라가기 `NexaDoc.follower`**: 슬라이드·시트가 판 폴링 · 실시간 연결 · 처리 중에 온 판(마지막 하나만) · 지워진 문서 판정 · 고치는 중이면 저장/아니면 다시 읽기를 `nexa-doc.js` 의 한 기준으로 쓴다(페이지는 다음). 동작은 그대로이고, 시트에 "목록에 없으면 지워진 문서" 판정이 하나 더해졌다.
- **주소(해시)의 덱이 목록에 없을 때**(슬라이드): 조용히 지금 덱에 남던 것을, 목록을 다시 받아 있으면 넘어가고 그래도 없으면 "찾을 수 없습니다" 로 알린다.
- 시험: `nexafollow` 묶음(계산 18사례) · `slidedrag_test` 에 그림 모서리(늘 비율 유지 · Shift 로 풀기) · 목록에 없는 덱 주소 단계.

## 0.25.39 - 2026-11-28 · 슬라이드 끌기의 Shift·Ctrl 을 공용 기준으로 · 요청 id 겹침 고침

- **⚠ 바뀐 동작 - 슬라이드에서 Shift 끌기의 뜻**: 요소를 옮길 때 **Shift = 가로·세로 한 축으로만**(페이지·시트와 같은 기준). 전에 Shift 가 하던 **격자·안내선 끄기(자유 이동)는 Ctrl** 로 옮겼다.
- **크기 조절의 Shift**(새로 생김): 도형·글 상자는 모서리 손잡이에서 **Shift = 비율 유지**, 그림·아이콘은 모서리가 늘 비율 유지이고 **Shift 로 풀기**. 도움말 문구도 바꿨다.
- **요청 id 가 같은 밀리초에 겹치던 것**: 후속 요청의 id 가 앞 요청과 같아질 수 있었다(자기 자신이 parent) - 겹치면 하나 뒤 번호로 만든다.
- 시험: `slidedrag_test`(Shift 한 축 · 그냥 = 격자 8 · Ctrl 자유 · 도형 se 손잡이 Shift 비율).

## 0.25.38 - 2026-11-27 · 저장과 개체 조작을 세 문서 종류가 같은 기준으로(nexa-doc · nexa-objects)

- **⚠ 바뀐 동작 - 시트 그림 크기 조절**: 모서리 손잡이는 이제 **늘 비율을 유지**하고 **Shift 를 누르면 풀린다**(전에는 반대 - Shift 가 비율 유지). 가운데(변) 손잡이는 한쪽 길이만 바꾼다.
- **개체 조작 공용 모듈 `nexa-objects.js`**(사용자 지시 - 선택·이동·편집이 같은 기준으로): 페이지 개체와 시트 그림이 같은 모듈을 쓴다.
  - 페이지 개체: 손잡이 8방향 · Shift/Ctrl 로 여럿 고르기 · 화살표 0.5mm(Shift 5mm) · Ctrl+D 복제(+5mm) · Shift 끌기 = 한 축 · Esc 로 고르기 풀기 · 여럿 고른 것 중 하나를 누르기만 하면 그것만 남는다.
  - 시트 그림: 손잡이 8방향 · 화살표 1px(Shift 8px, 셀 커서는 그대로) · Ctrl+D 복제(그림을 골랐을 때만 - 아니면 아래로 채우기 그대로) · Esc 로 그림 선택 풀기.
- **문서 저장 공용 모듈 `nexa-doc.js`**: 페이지·시트·슬라이드의 자동 저장(병합 저장 · 저장 중 더 고침 · 409 · 예약)이 한 상태기계를 쓴다. 동작은 전과 같다.
- **지운 덱을 다시 읽어 404**(남아 있던 경우): 밖의 변경을 다시 읽기 직전에 지금 판을 다시 본다 - 방금 끝난 내 저장(1.5초 안)이면 다시 읽지 않고 잠시 뒤 다시 확인한다(슬라이드·시트 공용 `NexaDoc.stillChanged`, 서버 요청은 늘지 않는다).
- 시험: 묶음 `nexadoc` · `nexaobjects`(기본 64) · page_ui_test 개체 조작 11단계 · sheetx_test 그림 4단계(배율 60% 포함) · editor_ui_test 3회 반복에서 deck_test 404 · live_test 실패 0.

## 0.25.37 - 2026-11-27 · 지운 덱을 다시 읽어 404 나던 것 고침

- **지운 덱을 다시 읽으려다 404**: 서버는 파일이 없는 덱의 판을 `"0"` 으로 돌려준다 - 판이 `"0"`(또는 없음)이면 지워진 덱으로 보고 다시 읽지 않는다(슬라이드·시트). 0.25.36 의 판정은 값이 없는 경우만 봐서 여전히 났다.
- 시험: editor_ui_test 3회 반복에서 deck_test 404 0회(404 덤프 단계 '없음').

## 0.25.36 - 2026-11-27 · 밖의 변경을 다시 읽는 사이 편집이 사라짐 고침 · 시트 먼 행 그리기 · 수식 줄 Esc

- **밖의 변경을 다시 읽는 사이 한 편집이 알림 없이 사라지던 것**(시트·슬라이드): 다른 창 저장으로 판이 올라 다시 읽는 도중 화면에서 고치면, 돌아온 문서가 그 편집을 덮어썼다(409·안내 없음). 이제 다시 읽은 뒤 고친 것이 있으면 읽은 것을 버리고 저장한다(서버에서 병합, 안 되면 충돌 안내).
- **지운 덱을 다시 읽으려다 404**: 판이 없는 덱(지워진 덱)에 온 바깥 판 알림으로는 다시 읽지 않는다.
- **큰 시트에서 먼 행으로 가면 칸이 빈 채로 남던 것**: 이동한 행이 그린 범위 밖이면 바로 다시 그린다. 스크롤 뒤 다시 그리기는 화면 그리기(rAF)가 150ms 안에 안 오면 타이머로 한다(창이 가려졌거나 바쁠 때).
- **수식 줄 Esc 뒤 참조 표시가 남던 것**: 수식 줄의 초점을 먼저 떼고 참조 표시를 걷는다.
- 시험: `reloadrace_test`(다시 읽기 응답 직전에 화면 편집 → 화면·서버에 둘 다 - 수정 전에는 시트·슬라이드 모두 실패로 재현) · 간헐 실패 시나리오(sheetbig·ftb·fmlref·group·sheetreq·opsave)의 고정 대기를 조건 대기로(기대값 그대로) · smoke 콘솔 자원 오류에 요청 주체(호출 스택 3줄) · deck_test 404 덤프 · sheetbig·fmlref 실패 덤프.

## 0.25.35 - 2026-11-27 · 시트 축소 배율에서 선택 상자 어긋남 고침

- **시트 60%·50% 등 축소 배율에서 선택 상자가 칸과 어긋나던 것**(사용자 요청): 그린 격자의 열 너비·행 높이를 재서 선택·칸 위치 계산에 맞춘다(격자를 그린 뒤 · 배율을 바꿀 때). 고치기 전 세로 어긋남 -15.6px(60%) · -19.5px(50%) · -25.6px(33%) → 뒤 ±0.6px.
- 시험: `sheetx_test` 축소·확대 배율 단계 · `deck_test` 복제 단계 실패 덤프(응답·탭 목록).

## 0.25.34 - 2026-11-27 · 공용 요청 패널(nexa-reqpanel) · 시트 틀 고정 고침

- **공용 AI 요청 패널 배선 `nexa-reqpanel.js`**(PG-109): 세션 표시·요청 만들기·보내기·목록·이벤트·판 따라가기를 한 컴포넌트로 - 페이지 편집기와 시트 편집기가 같이 쓴다(화면 모양·동작은 그대로). 슬라이드 편집기는 그대로.
- **시트 틀 고정**(engine-request #28): 고정 행의 행 번호가 따로 스크롤되던 것 · 고정 영역이 화면보다 크면 아래 행을 볼 수 없던 것 - 70% 를 넘으면 그 화면에서만 풀고 알린다(문서의 고정은 그대로).
- 시험: `sheetx_test` 틀 고정 3단계 · smoke 가 페이지 진입 중 필수 파일이 네트워크 변경(`net::ERR_NETWORK_CHANGED` 등)으로 끊기면 그 페이지를 한 번 다시 연다(`RETRY` 줄 - 판정은 그대로).

## 0.25.33 - 2026-11-27 · 공용 글자 서식 단추 · 페이지 낱말 풀이 표

- **공용 글자 서식 단추 `nexa-format.js`**(PG-043): 페이지 서식 막대와 슬라이드 글 편집 중 서식 줄이 같은 단추(`[data-mark]`)를 쓴다.
- **페이지 [낱말 풀이]**: 커서 문단을 낱말마다 칸인 테두리 없는 표(윗줄 낱말 · 아랫줄 뜻 칸)로 - 단어 아래 주석(D-P01)의 추천안 · Word 에도 그대로([pages.md](docs/pages.md)).
- 고침: 새 문서 창 가져오기 경고를 보이고 [열기] 로 넘어감 · `import_docx --blocks` 에 개체 · 단 수 4단까지 · 페이지가 꺼진 까닭 안내 · 시험 묶음 `pageflowui` 를 기본 묶음으로(62개).
- 시험: `pageui` 낱말 풀이 6단계 + DOCX 표·테두리 · Word 열기 · 내보내기·가져오기 호출 240초 상한.

## 0.25.32 - 2026-11-27 · 슬라이드 글 편집 중 서식 줄(PG-108)

- **슬라이드 편집기에서 글을 고치는 중에 서식 줄**: 고른 글에 굵게·기울임·밑줄·취소선·첨자·강조 색·형광. 단추를 눌러도 편집 상자가 닫히지 않는다.
- 시험: 시나리오 `richedit_test` +1단계 · `opsave_test` f 단계의 판정 시점을 "첫 작업 응답이 온 순간의 dirty" 로 고정(기대는 그대로).

## 0.25.31 - 2026-11-27 · 새 문서 창 세 종류(템플릿 + 파일 가져오기) · PowerPoint 가져오기 API

- **새 문서 창이 슬라이드·시트도 한 창에서 템플릿 고르기 + 파일 가져오기**: 슬라이드 = 빈 덱 + 시작용 내용 + PowerPoint(.pptx) · 시트 = 빈 시트 + 테마 + Excel(.xlsx·.xlsm) · 페이지 = 템플릿 + Word(.docx). 시트는 [만들기] 가 바로 만들고, 넣을 페이지·문서 정보까지 고르는 예전 창은 [자세히…].
- **작업 공간 서버 API**([server.md](docs/server.md)):
  - `GET /api/starters` - 슬라이드 시작용 내용 목록(덱 내용 원본이 있는 것만).
  - `POST /api/decks {action: "create", starter}` - 시작용 내용의 덱 내용을 새 id 로 복사해 빌드(디자인 템플릿은 그 작업 공간 것).
  - `POST /api/decks {action: "import", name: "*.pptx", data}` - PowerPoint 를 슬라이드 덱으로(`import_pptx --deck`, 60MB 까지, zip 이 아니면 400).
- **Word 가져오기 - 떠 있는 도형·글 상자를 개체로**(PG-103): 기본 도형(사각형·둥근 사각형·타원·선·화살표·괄호)의 자리·크기·모양·선·채움·안의 글·글 뒤를 매인 문단의 개체로. 모르는 모양·묶음·떠 있는 그림은 전처럼 글만 꺼내고 알리며, 표 칸·머리말 안의 도형은 옮기지 않는다.
- **슬라이드 표 칸 편집도 공용 글 편집 엔진(nexa-text)으로**(PG-108).
- 시험: `pageui` 새 문서 창 8단계 · 시작용 내용·PowerPoint 가져오기 API 5건 · `page_import` 왕복 · 시나리오 `richedit_test` 표 칸 2단계 · smoke '서버 작업' 배지를 고정 대기 대신 그려질 때까지(최대 3초) 기다림.

## 0.25.30 - 2026-11-27 · 페이지 다단(PG-101 1차) · 슬라이드 글 편집을 nexa-text 로 · 시험 서버 누수 검사

- **페이지 다단**(PG-101 1차): 문서의 단 수(`page.columns`, 쪽 설정에서 1~3) · 구역 나누기([단] 메뉴 "여기서부터 1·2·3단") · 단 나누기. 단이 여럿인 구역에서는 문단·표를 나누지 않고 통째로 넘긴다. DOCX 는 구역마다 `sectPr`(continuous · `w:cols`), 가져오기는 구역별 단을 구역 나누기로.
  - 알려진 한계: 다단 문서의 Chrome PDF 쪽 수가 화면과 다를 수 있다(시험은 `KNOWN` 으로 표시 - DP-P17).
- **인쇄 준비**: 이미 인쇄 배치일 때는 쪽 나눔을 다시 재지 않는다.
- **페이지 템플릿**: 논문·해설지에 각주 예시.
- **슬라이드 글 편집을 공용 글 편집 엔진(nexa-text)으로**(PG-108 첫 단계): 글·도형의 글을 표기 원문(`**굵게**` 등) 대신 보이는 서식으로 편집 · Ctrl+B·I·U · 편집 상자 안 실행 취소. 덱에는 전과 같은 표기 글로 적고 손대지 않은 줄은 원래 표기 그대로, 표기로 못 적는 조합은 빼고 알린다.
- **시험 서버 누수**: `run_all` 이 묶음마다 이 엔진 사본의 `server.py` 프로세스가 늘었는지 보고 늘었으면 "서버 프로세스 누수" 로 실패한다. `hub_page_test` 가 만든 작업 공간 서버를 내리게 고쳤다. `enginetidy` 는 같은 때 도는 다른 시험의 임시 폴더를 보지 않는다(간헐 실패).
- [operation.md](docs/operation.md): 엔진 새 판 뒤 허브뿐 아니라 떠 있는 작업 공간 서버도 재시작.
- 시험: `pageui` 다단 13단계·각주 10단계 · 다단/각주·도형 문서 Chrome PDF 쪽 수 비교 · Word 구역별 단 수·각주 수 · `textmodel` · 시나리오 `richedit_test`.

## 0.25.29 - 2026-11-26 · 페이지 쪽 나눔·도형·각주·AI 요청 · import_docx --blocks · 덱 전환 저장 경합

- **실시간 쪽 나눔**(PG-102, `page-flow.js`): 본문 구조는 그대로 두고 쪽 경계에 빈 자리만 끼운다(블록째 밀기 · 문단 줄 사이 빈 줄 · 표 행 사이 빈 행). 외톨이 줄 2줄 규칙, 합친 칸·머리글 아래는 나누지 않음, 표 머리글 행을 다음 쪽 머리에 되풀이. 종이를 쪽마다 그리고 머리말·꼬리말·쪽 번호를 쪽마다. 본문 너비가 바뀌면(쪽 설정·글꼴) 다시 잰다.
- **도형·글 상자**(PG-103 1차): `objects`(사각형·둥근 사각형·타원·선·화살표·괄호, 본문 문단에 매이고 쪽·문단 기준 자리, mm) - 형식 검사·Word 내보내기(`wp:anchor` + `wps:wsp`)·화면(넣기·끌어 옮기기·크기·채움·선·글 뒤로·안의 글 편집).
- **각주**(PG-105 1차): 글 조각의 `fn` → Word 각주(`w:footnoteReference` + footnotes.xml), 가져오기는 앞 글자의 `fn` 으로. 화면은 [각주] 단추, 그 참조가 놓인 쪽의 본문 아래에 각주 글. 각주를 받지 않는 자리(머리말·꼬리말·글 상자)는 `[주: …]` 글로 푼다.
- **인쇄를 화면 쪽 나눔 그대로**(PG-054): 쪽 경계의 빈 자리를 강제 쪽 나눔으로, `@page` 여백 상자로 머리말·꼬리말·쪽 번호, 도형은 매인 문단 안으로 옮겨 찍고 각주는 문서 끝 목록으로.
- **페이지 편집기 AI 요청 패널**(PG-081, 공용 `nexa-requests`·`wsession`): 고른 문단(블록)이 요청 대상 - `slide`·`element` = 첫 블록, 여럿이면 `elements`, 없으면 문서 전체. 페이지 요청에는 제안(`--propose`)을 쓰지 않는다([claude-session.md](docs/claude-session.md)).
- **`import_docx <파일> --blocks`**: Word 첨부를 문서를 만들지 않고 페이지 블록(JSON)으로 `out/import/<이름>/page.json` 에 꺼낸다 - 있는 페이지 문서에 서식째 넣을 때. 세션 안내에 Word 첨부 분석(`import_doc`)·넣기(`--blocks`) 방법.
- **슬라이드 편집기 - 저장이 가는 중에 다른 덱으로 넘어가면 앞 덱의 남은 편집을 잃고 다음 저장이 409** 이던 것(editor 묶음 간헐 실패의 원인): 덱 전환은 가고 있는 저장이 끝나기를 기다린 뒤 남은 편집을 저장하고, 늦게 온 저장 응답은 덱이 바뀌었으면 버린다.
- **엑셀 가져오기**: 그림·도형·차트가 없으면 Excel 을 띄우지 않는다(가져오기 15초 시간 초과와 그동안 쓰기 락을 쥐고 있던 원인).
- 홈에서 고른 페이지 템플릿이 만들 때 빠지던 것 · `export_docx`·`import_docx` 가 `-W <작업 공간>` 을 받는다 · 숨김 해제 뒤 옛 '실험 기능' 문구·칩 정리 · 도움말에 `export_docx`·`import_docx`.
- 시험: `pageflow`(계산)·`pageflowui`(화면) · `pageui` 쪽 나눔 15단계·도형 16단계·AI 요청 12단계·각주·인쇄 · `page_doc`·`page_docx`·`page_import` 개체·각주 사례 · 시나리오 `switch_save_test`(고치기 전 3/3 실패, 뒤 5/5 통과) · `enginetidy` 간헐 실패 수정.

## 0.25.28 - 2026-11-26 · 페이지 문서 숨김 해제(기본 켬)

- **페이지 문서(세 번째 문서 종류)를 기본 켬으로**(DR-P13, 사용자 결정): 엔진 기본값 `RELEASED` 에 `page`. 끄려면 작업 공간 `nexa-slide.json` 에 `"experimental": {"page": false}` 또는 서버를 띄울 때 환경 변수 `NEXA_SLIDE_EXPERIMENTAL=-page`(환경 변수가 먼저, 시작 페이지(허브)는 환경 변수만 본다) - [configuration.md](docs/configuration.md).
- **DOCX 내보내기**: 내려받는 중·Word·백신이 쥐고 있는 파일 바꿔치기를 약 9초까지 다시 시도한다(`pageui` 'PDF (Word 로 변환)' 500 의 원인).

## 0.25.27 - 2026-11-24 · 공개 웹의 그림·글꼴 파일 가져오기(fetch_asset)

- **`python3 nexa.py fetch_asset <https 주소> --to assets/brand/logo.png`**(엔진 요청 #17): 공개 웹의 그림·글꼴 파일을 작업 공간에 받는다. 웹 세션은 WebFetch 로 글은 읽어도 파일을 저장할 길이 없었고, `image` 요소 `src` 에 https 주소를 넣으면 PPTX 에서 "이미지 없음" 이 됐다.
  - 그림(.png .jpg .jpeg .svg)은 `assets/` 아래, 글꼴(.ttf .otf)은 `fonts/` 아래로만. 그 밖의 확장자·폴더·`..` 는 거절.
  - 내용이 확장자와 맞아야 한다(파일 머리 확인 - 오류 쪽 HTML 이 logo.png 로 저장되지 않는다). SVG 는 스크립트·이벤트 속성·foreignObject·엔티티 선언이 있으면 거절.
  - 크기 제한: 그림 10 MB · SVG 2 MB · 글꼴 30 MB, 전체 60초.
  - 주소는 https(443)만. 호스트가 가리키는 IP 가 모두 공인 주소여야 하고(사설·루프백·링크 로컬 거절), 리다이렉트마다 다시 검사하며, 검사한 그 IP 로 접속한다. 쿠키·인증 머리는 보내지 않는다. 환경 변수의 프록시는 쓰지 않는다.
  - 이미 있는 파일은 덮어쓰지 않는다. `--force` 면 기존 파일을 `out/.history/fetch/<시각>/` 에 백업하고 바꾼다.
  - 주소에 `&` 가 있으면 `--url-file <작업 공간 안 글 파일>`(Windows python 래퍼가 인자를 자른다).
- **`--brand logo|wordmark|favicon`**: 받은 그림을 공유 설정 `nexa-slide.json` 의 `brand.<키>` 로 적는다(서버 재시작 뒤 새로 빌드하는 장·편집기 머리 로고에 반영). 이미 만든 덱의 로고 요소는 자동으로 바꾸지 않고, 옛 경로를 쓰는 요소 목록(덱 · 장 · 요소 id)과 새 그림의 비율을 출력한다 - `draft_deck` → `save_deck` 으로 바꾼다(덱 파일은 원장을 거치지 않고 고치지 않는다).
- **`--preset <세트>`**(엔진 요청 #22 - 받은 글꼴을 작업 공간에 적용): `--to fonts/<파일> --preset <세트>` 는 받은 글꼴로 공유 설정의 `fontPresets.<세트>`(본문·제목 = 이 글꼴, 코드 글꼴은 템플릿 것 - 마법사가 만드는 것과 같은 모양)를 만들고 `fontPreset` 으로 고른다. 패밀리 이름은 글꼴 파일의 name 표에서 읽고(`--family` 로 직접 줄 수 있다), 굵은 파일은 이어서 `--weight bold`. 템플릿의 세트와 같은 이름·fonts/ 하위 폴더는 거절.
- **zip 묶음 안의 글꼴**(엔진 요청 #24 - 회사 서체는 zip 으로만 배포되는 경우가 많다): `--to fonts/<파일>.ttf|.otf` 인데 받은 내용이 zip 이면 안의 글꼴 **하나만** 꺼내 `--to` 에 쓴다(묶음은 디스크에 풀지 않고, 안의 경로는 저장 자리에 쓰지 않는다). `--to` 와 확장자가 같은 것 가운데 하나면 그것, 여러 개면 굵기 낱말(`--weight bold` 또는 `--to` 이름의 Bold → Bold, 아니면 Regular)로 고르고, 못 고르면 안의 글꼴 목록을 보여 주고 거절한다 - `--member <안의 경로·파일 이름·낱말>` 로 고른다. `--preset`(보통 굵기)이면 묶음 안의 Bold(하나로 정해질 때)도 `fonts/` 에 꺼내 세트의 굵은 파일로 짝짓는다(그 자리에 다른 파일이 있으면 덮어쓰지 않고 알린다). 크기 한도(묶음·꺼낸 파일 모두 30 MB - 풀린 크기를 직접 잰다)와 글꼴 머리 검사는 그대로. 암호가 걸린 묶음·.ttc·.woff 는 받지 않는다.
- **`set_fonts <세트> --from <보통.ttf> [--bold <굵게.ttf>] [--family "이름"]`**(엔진 요청 #23): 내려받을 주소가 없는 글꼴 - 작업 공간 `fonts/` 에 손으로 넣어 둔 파일로 같은 글꼴 세트를 만들고 고른다(웹 접근 불필요, `nexa-slide.json` 을 손으로 고치지 않는다). 코드 글꼴이 없는 작업 공간 세트가 있으면 `set_fonts` 목록이 KeyError 로 죽던 것도 고쳤다.
- **적용됨(applied)은 처리 커밋이 엔진에 병합된 뒤에만**(엔진 요청 #23): #17 이 main 에 병합되기 전에 적용됨으로 바뀌어, 작업 공간 세션이 "적용됨" 알림을 받고 없는 명령(`fetch_asset`)을 쓰려 했다. 이제 처리 커밋이 이 엔진의 HEAD 에 없으면 거절하고 [배포]를 안내한다(커밋을 알 수 없으면 막지 않는다 - git 없음·모르는 해시). 적용됨은 되돌릴 수 없는 상태다.
- **웹 세션에서는 '웹 검색 허용'(관리자가 켬) 세션에서만 동작한다**(아니면 종료 코드 2). 세션이 받은 환경 변수가 아니라 작업 공간 서버(`/api/wsession`)에 물어 정한다. 웹 검색 허용 세션의 턴 안내에 이 명령을 더했다.
- 시험: `fetch_asset_test`(run_all `fetch`, 136항목 · `reqcli` 에 병합 전 적용됨 거절 3항목 - 접속은 가짜로 바꿔 인터넷에 나가지 않는다). 실제 사이트를 상대로 한 내려받기는 엔진 개발 세션에서 하지 않았다(외부 접속이 막혀 있다) - 운영 반영 뒤 웹 검색 허용 세션에서 확인 필요.

## 0.25.26 - 2026-11-22 · 시트 - 다른 창의 행·열 작업 뒤 옛 판 저장

- **다른 창이 행·열을 넣거나 지운 뒤, 그 전 판을 든 창의 저장이 한 행(열) 어긋나던 것.** 고친 셀이 옮겨진 자리가 아니라 옛 주소에 새 칸으로 들어가고 원래 값은 그대로 남았다.
  - 이제 서버가 그 판 뒤의 행·열 작업(원장에 남은 것)만큼 기준본과 보낸 문서를 옮긴 뒤 합친다. 수식 참조도 같이 옮겨진다. 행을 지운 경우 그 행에서 고친 값은 행과 함께 사라진다.
  - 작업 저장(바뀐 셀만 보내기)은 그 사이 행·열이 바뀌었으면 거절하고, 화면은 통째 저장으로 다시 보내 같은 방식으로 합친다.
  - **양쪽 창이 모두 행·열을 넣거나 지웠으면** 자동으로 합치지 않고 409(`struct-both`)로 알린다. 시트 화면은 "다른 창도 행·열을 넣거나 지웠습니다" 안내와 [내 것으로 덮어쓰기]·[밖의 것 다시 읽기] 를 띄운다(전에는 한 행씩 어긋난 채 합쳐졌다).
  - 서버가 다시 시작돼 기준본이 없으면 예전처럼 409(`no-base`).
- 원장의 행·열 작업 기록 상한 50 → 500개.
- 시험: `merge_save_test` 시트 구조 작업 뒤 옛 판 저장 11항목 · 시나리오 `sheetstructstale_test` · `collab_sim` 에 행 넣기 섞기(저장마다 병합 결과의 내 열 = 보낸 것, 씨앗 1·7·42·100·2024 통과 - 고치기 전 서버에서는 씨앗 1·7 에서 15·11건).

## 0.25.25 - 2026-11-22 · 원장 재생(동시 편집 3-5)

- **`ledger verify <덱>`**(`python3 nexa.py ledger verify <덱> [--json]`, 어긋나면 종료 코드 1): 변경 원장을 처음부터 따라가며 네 가지를 본다.
  - 사슬: 줄마다 시작 해시 = 앞 줄의 결과 해시(원장에 없는 쓰기가 없었다).
  - 백업: 남은 백업 파일의 해시 = 원장. 지워진 백업은 "없음"으로 센다(실패 아님).
  - 재생: 작업 저장은 백업 문서에 같은 작업을 다시 얹어 그 저장의 결과와 같은지(오래된 판 위 작업은 그 판 문서를 찾으면 기준본으로). 통째·병합 PUT 은 보낸 문서가 원장에 없어 재생하지 않는다.
  - 끝: 마지막 결과 해시 = 지금 파일.
- 원장 줄에 재생용 `replay`: 작업 저장은 작업 목록(8KB 이하일 때만), 시트 행·열 작업이 든 PUT 은 구조 작업(기록용). 변경 목록 API(`/api/changes`)에는 내보내지 않는다.
- **원장에 안 남던 쓰기 두 가지**(검사가 찾음):
  - 같은 장 안에서 요소 순서(겹침 순서)만 바꾼 저장 - 이제 변경 줄로 남고 변경 탭에 "요소 순서" 로 보인다.
  - 내용 변화 없이 파일만 다시 쓴 저장(저장 시각만 바뀜) - `quiet` 줄로 남긴다. 변경 탭에는 나오지 않는다.
- 시험: `ledger_verify_test`(run_all `ledger`) · 시나리오 `ledgerorder_test` · `collab_sim` 끝에 원장 재생(씨앗 1·7·42·100·2024 통과).

## 0.25.24 - 2026-11-22 · 화면 저장을 작업 저장으로(동시 편집 3-4)

- **편집기·시트가 큰 문서에서 조금 고쳤으면 바뀐 것만 보낸다**(`POST /api/ops`). 전에는 0.7초마다 덱 전체를 PUT 했다.
  - 큰 덱(장 60·그림 180, 405KB)에서 글 한 글자 저장: 405,132 바이트 → 111 바이트.
  - 문서가 200KB(UTF-8 바이트) 이상이고 작업이 200개 이하일 때만. 작은 문서·구조 작업(행·열 삽입)·되돌리기·강제 저장은 지금처럼 PUT ?merge=1.
  - 서버가 작업 저장을 모르거나 거절·오류면 PUT 으로 되돌아가 다시 합친다.
  - 그 사이 다른 창이 저장했으면 서버가 지금 파일에 얹고 결과 문서를 돌려준다. 화면은 병합 저장처럼 받는다. 그 사이 지워진 곳의 변경은 "반영되지 않은 변경 n건" 으로 알린다.
- 편집기: 저장하는 사이 더 고친 것이 저장본에 섞여 다음 저장에서 빠질 수 있던 것을 고쳤다. 저장본은 보낸 문서이고, 더 고친 것은 저장 대기로 남아 다시 저장된다.
- `planSave` 문턱을 글자 수가 아니라 UTF-8 바이트로 잰다 - 한글 덱(16만 글자 = 405KB)이 "작은 문서"로 판정되던 것.
- 시험: 시나리오 `opsave_test`·`sheetops_test`(editor 묶음) · `nexa_ops_check` 작업 저장 사례 +10.

## 0.25.23 - 2026-11-22 · 시험이 실제 저장소에 엔진 worktree 를 만들던 것

- **e3·e4 시험이 시험 중인 저장소(= 실제 엔진 저장소)에 `engine-dev` worktree 를 만들 수 있었다.** 시험용 허브에 웹 엔진 세션 시작을 보내면 `wsession.EngineProfile.check_start → ensure_worktree` 가 그 저장소에 `git worktree add` 를 했다. 평소에는 engine-dev 브랜치가 이미 쓰이고 있어 실패했지만, 비어 있으면 만들어졌고 worktree 가 이미 있으면 실제 세션까지 뜰 수 있었다.
  - 고침: 환경 변수 `NEXA_SLIDE_TEST_NO_ENGINE_START` 가 있으면 `check_start` 가 수동 세션 검사 뒤 "시험 모드" 로 거절한다. e3·e4 시험의 환경에만 넣는다(운영 동작은 그대로).
  - 확인: e4 의 시작 요청이 400 "시험 모드…" 로 끝나고, 시험 전후 `git worktree list`·claude 프로세스가 같다.

## 0.25.22 - 2026-11-22 · VBA 위험 경고 보강 · 템플릿 추천 중복 · 파이썬 경고

- **VBA 위험 경고 목록**(`vba.js` RISKS - 화면 코드 창·가져오기·내보내기가 같이 쓴다)에 세 가지를 더했다. 실행기의 차단 동작은 그대로다(원래 이 셋도 돌지 않는다).
  - 파일 이름 바꾸기 `Name <원래> As <새 이름>`: 문장 머리의 Name 문만 잡는다(`Dim Name`·`Name =`·`.Name`·`Name:=` 는 아님).
  - 폴더 파일 목록 `Dir(…)` · 환경 변수 `Environ(…)`: 함수로 부를 때만 잡는다(`myDir`·`obj.Dir()`·`environment` 는 아님).
  - 쓰기 계열 `Open … For Output/Append/Binary/Random` 은 이미 있었다.
- **템플릿 추천에 색이 같은 lecture·lecture-large 가 함께 보이던 것**(시작 페이지 새로 만들기): 기본으로 고른 템플릿을 추천 목록 끝자리에 끼워 넣을 때 같은 색 묶음(`rec.dup`)을 보지 않았다. 이제 같은 묶음이 이미 보이면 그 자리를 고른 템플릿으로 바꾼다(`home.html`, 시험 `tplrec_test` 10회 반복 - 고치기 전 8/10 → 10/10).
- `procutil.py` 문서 문자열의 `\p` 가 SyntaxWarning(파이썬 3.12 부터) 이던 것을 고쳤다. 뜻은 같다.
- 시험: `vba_safety_test`(run_all `vbasafe`) 위험 낱말 사례 +5.

## 0.25.21 - 2026-11-22 · 엑셀 가져오기 매크로 차단 · smoke 시간 상한

- **보안 - xlsm 을 가져오면 그 파일의 매크로가 서버 PC 에서 돌 수 있었다.**
  - 원인: 도형을 PNG 로 떠낼 때(`xlsx_shapes.ps1`, Windows + Excel) Excel 을 자동화로 띄워 파일을 연다. 자동화로 연 문서는 매크로가 기본으로 켜져 `Workbook_Open` 이 돌았다.
  - 고침: 열기 전에 `AutomationSecurity = 3`(강제로 끔)·`EnableEvents = false`. 도형을 떠내는 데는 매크로가 필요 없다.
  - 확인: 열 때 표식 파일을 쓰는 xlsm 으로 시험했다. 고치기 전에는 표식이 생겼고, 고친 뒤에는 생기지 않는다. 테이블 정의서의 도형 PNG 13개·shapes.json 은 고치기 전과 바이트까지 같다.
- **`smoke.js` 시간 상한**: 멈춘 페이지·응답 없는 Chrome 에 `run_all`·배포 시험이 붙잡히던 것.
  - 단계 상한: 기본 90초, `NX_SMOKE_STEP_SEC` 나 단계 `timeout`(ms)으로 바꾼다.
  - 시나리오 상한: 기본 240초, `NX_SMOKE_SCENARIO_SEC` 나 시나리오 `timeout`(초)으로 바꾼다. 넘으면 `FAIL TIMEOUT <파일> - n초를 넘김 (멈춘 곳: …)`.
  - 두 번 넘기면 남은 시나리오는 돌지 않고 FAIL 로 적는다.
- `run_all` 요약이 끝 12줄 밖의 `FAIL` 줄도 보인다 - 실패 뒤에 OK 가 길게 이어지면 "실패 2" 만 남고 어느 단계인지 안 보이던 것.

## 0.25.20 - 2026-11-22 · PDF 내장 읽개(엔진 요청 #16)

- **PDF 첨부를 추가 설치 없이 읽는다**(`import_doc` - `studio/pdf_text.py`, 표준 라이브러리만): 쪽별 글·책갈피·JPEG 그림.
  - 전에는 PyMuPDF·pypdf 가 없으면 읽지 못했다. 읽는 순서는 PyMuPDF(글·표·그림) → pypdf(글만) → 내장 읽개다. 내장 읽개는 암호 PDF·표 구조를 못 하고, 표는 줄글로 나온다.
  - 원 요청: 영어독해 작업 공간 세션이 PDF 첨부를 읽지 못해 넘긴 엔진 요청.

## 0.25.19 - 2026-10-30 · 세션의 python3 · 엑셀 문서 글꼴 회귀

- **웹 세션에서 `python3 nexa.py` 가 실행되지 않던 것**(종료 코드 49):
  - 원인: Windows PATH 에서 스토어 대리 실행기(`WindowsApps\python3.exe`)가 pyenv 등 실제 파이썬보다 앞에 있었다. 그래서 세션이 엔진 요청 등록·저장을 하지 못했다.
  - 고침: 세션을 띄울 때 PATH 맨 앞에 `python3`·`python` 대리 파일(사용자 설정 `hub/bin/`, Git Bash 용 스크립트 + `.cmd`)을 둔다. 대리 파일은 그 서버의 파이썬을 부른다(`procutil.py_shims`).
  - pyenv-win `.bat` 대리 실행기가 인자를 깨던 문제도 함께 피한다.
- **0.25.18 회귀**: 엑셀에서 가져온 문서를 통합 문서 '표준' 글꼴(예: 굴림체)로 그리던 것을 되돌렸다.
  - 칸들은 대개 맑은 고딕 같은 다른 글꼴을 따로 지정하는데, 0.25.18 전에 가져온 문서에는 칸 글꼴이 없어 엑셀과 달라졌다.
  - 이제 문서 기본 글꼴은 문서 세트 → 테마 → 작업 공간 세트 순으로 정한다.
- 셀 글자 폭을 잴 때 캔버스 글꼴에 CSS 변수가 들어가 무시되던 것을 고쳤다. 넘침·열 너비 맞춤의 폭이 정확해졌다.
- 시험: `py_shims_test`(run_all `pyshim`).

## 0.25.18 - 2026-10-30 · 시트 글꼴 - 슬라이드의 글꼴 기능을 시트에도

- 시트 화면이 작업 공간 `fonts/` 글꼴을 바로 쓴다(`../api/fontcss`).
- 머리줄 **글꼴 칩**: 슬라이드와 같은 글꼴 세트를 문서 세트(`fontPreset`)로 고른다. 메뉴에서 글꼴 안내 페이지와 편집기 글꼴 창으로도 간다.
- 서식 줄 **글꼴 상자**: 셀 글꼴(`font`)을 고른다. 제목·고정폭 역할(그 세트의 글꼴), 세트에 든 글꼴, 무료/시스템 글꼴 목록 가운데에서 고른다.
- 엑셀 내보내기·가져오기에도 반영한다.
  - 내보내기: 문서 세트의 본문이 기본 글꼴이 되고, 셀 역할은 글꼴 이름으로 바꿔 쓴다.
  - 가져오기: 기본과 다른 칸 글꼴을 되살린다.
- 글꼴 상자를 넣어도 서식 줄이 한 줄에 들도록 표시 형식 상자를 줄였다.
- 시험: `sheet_font_test`(run_all `sheetfont`) · 시나리오 `sheetfont_test`.

## 0.25.17 - 2026-10-30 · 시트 글 넘침(엑셀처럼 빈 옆 칸으로)

- 칸보다 긴 글이 오른쪽(또는 정렬에 따라 왼쪽·양쪽) 빈 칸으로 이어 보인다. 전에는 칸 너비에서 잘렸다.
  - 대상: 줄바꿈 없는 글. 수식 결과 글도 포함하고, 숫자와 오류는 넘치지 않는다.
  - 값이나 수식이 있는 칸을 만나면 거기서 멈추고, 이어진 칸 사이 눈금선은 감춘다.
- 시험: 시나리오 `sheetovf_test`.

## 0.25.16 - 2026-10-30 · 시트 수식 참조 표시 · 고른 조각 계산(F9)

- 수식을 고칠 때 엑셀처럼 참조 셀을 색으로 표시한다(셀 편집 칸·수식 줄 모두).
  - 격자의 참조 범위에 참조마다 다른 색 테두리를 두르고, 수식 글자에 같은 색을 입힌다. 같은 참조는 같은 색이다.
  - 탭 이름 참조·열/행 전체도 표시하고, 글 상수 안은 참조로 보지 않는다.
- 수식 안의 일부를 고르면 그 값을 미리 보이고, **F9** 로 그 조각을 값으로 바꾼다(엑셀 F9). 계산기 `NexaCalc.evalText` 를 새로 더했다.
- 시험: 시나리오 `fmlref_test`.

## 0.25.15 - 2026-10-30 · 템플릿 추천 7개 + 더 보기

- 시작 페이지(새 슬라이드 양식·템플릿 탭)의 템플릿 목록을 바꿨다. 맨 위에는 **추천 7개 + 회사 템플릿 만들기**만 보이고, **[더 보기]** 를 누르면 전체 17개가 보인다.
- 추천 점수:
  - 사용: 그 템플릿으로 만든 작업 공간 1개당 10 (높음)
  - 미리 보기: 1회당 3, 최대 10회 (중간)
  - 그 둘과 비슷한 색: 최대 2 (낮음)
- `1 + 점수` 를 무게로 뽑으므로 새로 고칠 때마다 추천이 바뀐다.
- 색이 거의 같은 템플릿(lecture · lecture-large)은 함께 나오지 않는다.
- 카드에 추천 이유가 붙는다. 미리 보기 기록은 사용자 설정 폴더 `hub/template-stats.json` 에 남는다.
- 시험: `template_rec_test`(run_all `tplrec`) · 시나리오 `tplrec_test`.

## 0.25.14 - 2026-10-30 · 슬라이드도 PPT 파일로 시작

- 새 슬라이드 양식에 **"또는 PPT 파일로 시작"** 을 더했다. 시트의 "엑셀 파일로 시작"과 같은 흐름이다.
  - .pptx 를 고르면 시작용 내용 대신 그 파일이 첫 덱이 된다. 글·글머리·표·그림·차트·도형을 가져오고(`import_pptx.py --deck`), 원본은 `materials/` 에 남긴다.
  - 제목 칸이 비어 있으면 파일 이름을 제목으로 쓴다.
- `init_workspace.py --pptx-import <파일>`(시작용 교안과는 함께 쓸 수 없다) · 새로 만들기 API `deckFrom`.
- 시험: `pptx_start_test`(run_all `pptstart`).

## 0.25.13 - 2026-10-30 · 시트 테마 '화면 설계서'

- 엔진 시트 테마 `screen-spec`(화면 설계서)을 더했다. 실제 화면 설계서 엑셀에서 구조와 서식만 옮겼고, 내용은 일반 예시로 바꿨다(고객 정보 없음).
  - 10페이지: 개요 · 변경이력 · 사용테이블목록 · 테이블정의 · 화면_Tab1(조회조건·그리드 컬럼·버튼·팝업·저장 규칙) · 화면레이아웃 · 코드소스 · 쿼리 · 동작 · 유효성검증
  - 화면레이아웃은 셀 병합과 채우기로 그린 와이어프레임이다.
  - 서식: 남색 제목 띠 · 파란 절 띠 · 회색 라벨 · 테두리 표 · 코드 블록
- 시작 페이지 시트 테마 카드·새 시트 양식에서 고르고 미리 볼 수 있다. 테마는 `studio/sheet_themes/screen-spec/build.py` 로 만든다.
- 시험: `sheetpv_test` 에 화면 설계서 미리 보기 단계를 더했다.

## 0.25.12 - 2026-10-30 · 새 시트 양식의 미리 보기 단추를 슬라이드와 같게

- 새 시트 양식의 [미리 보기] 를 슬라이드 양식과 같은 모양으로 바꿨다(눈 아이콘 + "미리 보기", 제목 줄 "템플릿" 오른쪽).

## 0.25.11 - 2026-10-30 · 시트 테마 미리 보기

- 시트에도 템플릿 미리 보기가 생겼다. 시작 페이지 템플릿 탭에 **시트 테마** 카드([이 테마로 새 시트] · [미리 보기])를, 새 시트 양식에 [미리 보기]를 더했다.
  - 창 안에 시트 화면 그대로 표지·이력·개요·요약·상세목록 탭을 보인다. 서식·병합·로고도 실제 새 시트와 같다.
  - 창에서 테마를 바꿔 볼 수 있다. 양식에 적은 제목은 표지 자리에 들어간다.
  - 고쳐 볼 수는 있지만 저장되지 않는다.
- 서버 `GET /api/sheet-preview?key=&title=`(·`&f=` 그림) - 새 시트와 같은 탭을 파일 없이 만든다. 목록에 있는 테마만 읽는다.
- 시트 화면 `sheet.html?preview=<테마 키>` - 저장·요청·세션·실시간 연결 없는 미리 보기 판.
- 시험: 시나리오 `sheetpv_test`(미리 보기 판·서버에 보내지 않음·없는 키 거절·시작 페이지 창·양식 제목).

## 0.25.10 - 2026-10-30 · 엔진 배포는 시험을 기본으로 건너뛴다

- 배포 시간 대부분(약 7분)이 전체 시험(run_all 38묶음)이었다. 이제 기본은 시험 없이 병합 → 재시작 → push → 적용됨(1분 안팎)이다.
  - 요청을 처리한 세션이 커밋 전에 관련 시험을 돌린다.
  - 전체 시험이 필요하면 배포 판의 **[시험도 돌리기]**(예상 시간 함께 표시) 또는 `engine_deploy.py run --tests` 로 켠다. 켜면 예전처럼 새로 생긴 실패만 막는다.
  - 기본값은 `engine_deploy.TESTS_DEFAULT`. `--no-tests` 는 예전 이름으로 남겼다.
- 시험: `engine_deploy_test` 가 플래그 없는 배포에서 시험을 건너뛰는지 본다.

## 0.25.9 - 2026-10-30 · 시트 AI 변경 표시를 변경 탭에서 (engine-request #14)

- 요청이 끝나 켜진 **AI 변경**(초록 테두리)을 변경 탭에서 끄고 되돌릴 수 있다. 전에는 요청 카드의 [강조 끄기] 로만 꺼서, 카드가 안 보이면 표시가 계속 남았다.
  - 초록 표시 중이면 변경 탭 맨 위에 "AI 바꾼 셀 n개" 줄이 뜬다. [확인] 은 표시를 끄고, [되돌리기] 는 그 뒤 아무도 고치지 않은 셀만 AI 전 값으로 돌린다.
  - AI 요청으로 저장된 묶음마다 [AI 보기]/[AI 확인] 단추가 있다. 그 요청으로 바뀐 셀을 초록으로 켜고 끈다.
  - [확인함]·[표시 끄기]·그 묶음 [숨기기] 도 초록 표시를 끈다.
- 시험: `sheetai_test` 에 변경 탭 단계를 더했다.

## 0.25.8 - 2026-10-30 · 시트 VBA 보안 보완

- **실행 한도**:
  - VBA 실행기(`vba.js`)에 한도를 두었다. 넘으면 그 칸은 `#VALUE!`.

    | 한도 | 값 |
    |---|---|
    | 배열 | 100만 칸 |
    | 문자열 | 1천만 자 |
    | 부르기 깊이 | 500 |
    | 한 번 부르기 | 2초 |

    전에는 `Dim a(1 To 300000000)` 같은 코드 한 줄에 브라우저 탭이 메모리 부족으로 죽었다.
  - `Like` 를 정규식 없이 다시 짰다. 전에는 `"*a*a*a…b"` 패턴이 화면을 수십 초 멈췄다. 잘못된 패턴은 오류 93.
  - 형식 이름을 조회할 때 그 표에 실제로 정의된 이름만 본다(`constructor` 같은 JS 기본 속성이 값으로 새지 않게). 깨지거나 아주 깊게 중첩된 모듈도 오류 목록으로 끝난다.
- **Worker 실행**:
  - 화면의 VBA 계산을 Worker(`vbaworker.js`, `NexaVBA.client`)로 옮겼다. 처음 보는 부르기는 그 칸과 그 칸에 기대는 칸의 저장값을 그대로 두고, 결과가 오면 다시 계산한다(`sheetcalc.js` Pending).
  - Worker 가 답이 없으면 끝내고, 그 부르기만 오류로 둔다.
- **위험 매크로 알림**:
  - 자동 실행(`Workbook_Open` 등), `Shell`·`CreateObject`·`Declare`, 파일·레지스트리·코드 고치기, 네트워크·명령을 줄마다 찾는다(`NexaVBA.risks` = `vba_project.risks`, 규칙은 vba.js `RISKS` 한 곳).
  - 가져오기 경고, 코드 창(⛨ 줄·모듈 개수), 내보내기 기록에 알린다.
  - 내보낼 때 위험 줄이 있으면 확인창에서 매크로 포함(.xlsm)·매크로 빼기(.xlsx)·취소를 고른다(`?macros=0`, `export_xlsx.py --no-macros`).
- **소스 기준 내보내기**:
  - .xlsm 의 VBA 프로젝트를 늘 모듈 소스로 다시 써서 원본 p-code 를 버린다. 화면에 보이는 소스만 엑셀에서 돈다(VBA stomping 차단).
  - 다시 쓰지 못하면 매크로를 빼고 .xlsx 로 내보낸다.
- 시험:
  - 새 시험 `vba_safety_test.py` 를 더했다.
  - `vba_test.js` 에 한도·Like·Worker 주고받기·Pending 사례를 넣었다(40가지).
  - `sheetx_test` 에 Worker 감시·코드 창 위험 표시·내보내기 확인창을 넣었다.

## 0.25.7 - 2026-10-30 · 시트 변경 표시 위치 바로잡기

- **변경 표시(파란 점선)가 엉뚱한 칸에 보이던 문제**: 다른 탭에서 열고 탭을 바꾸면, 떠난 탭의 표시가 새 탭 격자 위에 남고 새 탭의 표시는 그려지지 않았다.
  이제 탭 바꾸기·스크롤·행 높이 변경 등 선택 표시를 다시 놓을 때마다 같은 좌표로 다시 놓는다(`NexaSheetSide.onPlace`).
- **셀·그림 같은 기준**: 셀은 그 칸이 그려진 사각형(병합이면 병합 전체)에, 그림은 그림 경계에 같은 2px 파란 점선. 틀 고정 칸의 표시는 스크롤을 따라가고, 스크롤 쪽 표시는 고정 칸 밑으로 가린다(선택 표시와 같은 규칙).
- 시험: `sheetx_test` 에 "변경 표시 위치"(다른 탭·틀 고정·높은 행·병합·스크롤 뒤 점선 상자 = 칸 사각형).

## 0.25.6 - 2026-10-30 · 시트 패널 속성·기록·변경 탭 · 그림 오른쪽 클릭 메뉴

- **시트 오른쪽 패널을 편집기처럼 네 탭으로**: 속성 · 요청 · 기록 · 변경(고른 탭은 브라우저에 기억).
- **속성 탭** - 고른 것을 바로 고친다(실행 취소·저장·다시 계산 함께):
  - 셀·범위: 값·수식(지금 칸) · 표시 형식(목록·직접, 보기) · 굵게/기울임/밑줄/취소선 · 크기 · 글자색 · 채우기(기본으로·없음) · 가로/세로 맞춤 · 줄바꿈 · 메모 · 열 너비·행 높이(고른 열·행 모두, 비우면 기본) · 탭 눈금선.
  - 그림: 미리보기 · 이름(id - 요청 대상) · 고정 칸·칸 안 위치 · 크기(비율 고정) · 대체 텍스트 · 순서(맨 뒤·뒤로·앞으로·맨 앞) · 원래 크기 · 복제 · 요청 · 지우기. 여럿을 고르면 크기·순서·지우기.
- **그림 오른쪽 클릭 메뉴**(슬라이드 요소 메뉴처럼): 누른 그림을 고르고 복제 · 지우기 · 앞으로/뒤로/맨 앞/맨 뒤 · 원래 크기 · 이름 바꾸기 · 대체 텍스트 · 속성 · 요청 메모 · 새 탭에서 열기.
- **기록 탭**: 저장 전 자동 백업 목록 - 되돌리면 그 시점 문서로(Ctrl+Z 로 다시), 원장에 `restore` 로 남는다.
- **변경 탭**(편집기와 같은 원장 `/api/changes`):
  - 서버가 시트 문서를 **탭 = 장, 셀·그림 = 요소** 로 비교한다(`deckdiff.diff_sheet`). 셀은 값·수식·서식·메모·링크·추가·삭제와 글 전→후, 그림은 위치·크기·모양·추가·삭제, 탭은 열 너비·행 높이·병합·필터·조건부 서식·틀 고정 등. 수식 칸의 계산값만 바뀐 것은 세지 않는다.
  - 출처 필터(전체·편집·협업·AI·빌드·외부) · 최근 수정 대상(탭별) · 묶음별 직전으로·표시/숨기기 · 확인함 · 최근 3개 표시 · 표시 끄기.
  - 확인하지 않은 변경은 **격자에 파란 점선**(셀)·그림 점선, 탭 단추에 개수 배지. 항목을 누르면 그 탭·칸·그림으로.
  - 0.25.6 전에 남은 시트 원장 줄은 셀 상세가 없다(문서 수준 변경으로만 보인다).
- 엔진 변경 안내 감시 파일에 `vba.js`·`sheetside.js` 를 더했다(시트 화면의 "엔진이 바뀌었습니다" 막대).

## 0.25.5 - 2026-10-30 · 엑셀 ↔ 시트 복사·붙여넣기 서식 유지

- **복사하면 HTML 표도 클립보드에 넣는다**: 엑셀·워드에 붙이면 굵게·기울임·밑줄·취소선·글자색·채우기·맞춤·크기·줄바꿈·병합이 따라가고, 숫자는 숫자로 간다(`x:num`).
- **엑셀(또는 웹 표)에서 복사해 붙이면 서식도 가져온다**:
  - 값은 입력처럼 알아본다(1,200 → 숫자). 서식은 인라인 style 과 엑셀 HTML 의 `.xlNN` 클래스 규칙에서 읽는다.
  - 병합은 병합으로 넣고, 붙인 자리에 걸친 옛 병합은 지운다.
  - 이 화면에서 복사한 것은 지금처럼 수식·서식을 그대로 붙인다(수식 상대 참조 이동).
- 문서: 0.25.2~0.25.4 내용을 `docs/sheets.md`·`docs/claude-session.md` 에 반영(협업 세션 `047a7be`).

## 0.25.4 - 2026-10-30 · 시트 그림 고르기·요청 · 엑셀 자주 쓰는 기능

- **그림 고르기·요청 대상**(슬라이드 요소 요청과 같다):
  - 그림을 누르면 고르고, Ctrl·Shift 로 여럿을 고른다. 요청 대상이 "탭 · 그림 d02-01 외 1" 이 되고, 보낸 요청에 `element`·`elements`(그림 id)가 들어간다. 카드를 누르면 그 그림을 다시 고른다.
  - 그림 id = `drawings[].id`, 없으면 파일 이름(d02-01), 그것도 없으면 순번.
- **그림 편집**: 끌어 옮기기(놓은 자리의 칸 + 남는 px 로 `at`·`dx`·`dy`) · 모서리 손잡이로 크기(Shift = 비율 그대로) · Delete 로 지우기(Ctrl+Z) · **그림 넣기**(붙여넣기 · 끌어 놓기 · 오른쪽 클릭 "그림 넣기…", 작업 공간 그림 폴더에 올려 지금 칸에 고정).
- **단축키**:
  - Ctrl+End(데이터 마지막 칸) · Ctrl+Space(열 전체) · Shift+Space(행 전체) · Ctrl+Shift+Space(모두)
  - Ctrl+;(오늘 날짜) · Ctrl+PageUp/PageDown(탭)
  - Ctrl+5 또는 Alt+Shift+5(**취소선** - 가져오기·내보내기도) · Ctrl+9/0(행·열 숨기기) · Ctrl+-/+(행·열 전체를 골랐을 때 지우기·넣기)
  - Ctrl+K(하이퍼링크 넣기 → `=HYPERLINK`) · Ctrl+1(셀 서식 창) · Shift+F2(메모)
  - Ctrl+Shift+%·!·$(백분율·쉼표 스타일)
  - Ctrl+숫자는 브라우저가 탭 바꾸기로 가져갈 수 있다 - 같은 일을 하는 메뉴·단추·Alt 조합이 있다.
- **셀 서식 창**(Ctrl+1 · 오른쪽 클릭 "셀 서식…"): 표시 형식(목록·직접 입력, 보기)·가로/세로 맞춤·줄바꿈·굵게/기울임/밑줄/취소선·크기·글자색·채우기. 바꾼 속성만 고른 범위 모두에 넣는다.
- **표시 형식 단추**: % · 쉼표(,) · 자릿수 늘림(.0+) · 줄임(.0−). 일반 칸은 지금 값의 소수 자릿수부터 늘리고 줄인다.
- **서식 복사 붓**(🖌): 누르면 한 번, 두 번 누르면 계속(Esc 끝). 원본 범위의 서식을 붙일 범위에 바둑판처럼 놓고, 값·수식·메모는 그대로 둔다.
- **열 너비·행 높이 자동 맞춤**: 머리 경계를 두 번 누르면 내용에 맞춘다(고른 열·행 모두).
- **메모**: Shift+F2 · 오른쪽 클릭 메뉴로 넣기·고치기·지우기. 칸 오른쪽 위에 빨간 삼각형이 보인다.
- **데이터 ▾**: 중복된 항목 제거(모든 열이 같은 행 - 처음 것만, 머리글 확인) · 텍스트 나누기(한 열 → 여러 열, 쉼표·탭·공백·직접).
- **확대·축소**: 아래 막대 − 100% ＋(배율 목록) · Ctrl+휠(마우스 자리 고정). 문서마다 기억하고, 틀 고정·선택 상자·가상 스크롤·끌기가 배율을 따른다.
- 시험: 시트 시나리오 +12단계(단축키·서식 창·형식 단추·서식 복사·자동 맞춤·메모·중복 제거·텍스트 나누기·확대·그림 고르기/옮기기/크기/지우기/넣기) · 왕복 시험 취소선.

## 0.25.3 - 2026-10-30 · VBA 실행기 · VBA 코드 창 · 시트 엔진 변경 안내

- **VBA 사용자 함수를 이 화면에서 계산한다**(`studio/vba.js`, 엑셀 없이 - 서버가 Mac 이어도 브라우저에서 돈다). 표준 모듈의 Function 을 칸에서 `=이름(…)` 으로 부르면 계산기(sheetcalc.js)가 실행기를 부른다.
  - 문법: Function·Sub · Dim·ReDim(Preserve)·Const · If/ElseIf/Else(한 줄 If) · For/Next(Step) · For Each · Do/Loop(While·Until) · While/Wend · Select Case(Is·To·목록) · Exit · On Error Resume Next · 콜론 여러 문장 · 줄 이음.
  - 값: Variant 비교 규칙, Long 짝수 반올림, 배열(여러 차원, 대입은 복사), ByRef·ByVal, 선택 인수 기본값, ParamArray.
  - Range 인자: `.Value`·`.Cells(i, j)`·`.Count`·`.Rows.Count`·`.Row`·`.Address`·`For Each`. 그 밖에 내장 함수 약 70개와 `WorksheetFunction.<시트 함수>`(계산기 함수 그대로)를 쓸 수 있다.
  - 못 쓰는 문법(With·GoTo·New·날짜 상수·시트 쓰기 등)이 든 함수는 계산하지 않는다. 그 칸은 엑셀이 저장한 값을 그대로 둔다.
  - 실행 오류는 `#VALUE!`, 끝나지 않는 반복은 한도(500만 단계)에서 멈춘다. 문서·클래스 모듈의 함수와 모듈 이름과 같은 함수는 엑셀처럼 칸에서 못 부른다(`#NAME?`).
- **VBA 코드 창**(시트 머리줄 **{ } VBA**, 매크로가 있는 문서):
  - 모듈 목록 · 코드 편집(Tab 들여쓰기, Ctrl+S = 적용) · 모듈 더하기·지우기(표준 모듈)
  - 못 쓰는 문법 경고(누르면 그 줄로) · 칸에서 부를 수 있는 함수 목록
  - **적용·다시 계산**하면 문서 `macros.modules` 에 저장되고, 계산할 수 있게 된 함수를 쓰는 칸을 다시 계산한다.
- 가져오기: xlsm 의 모듈 소스를 문서 `macros.modules` 에 넣는다. 전에 가져온 문서는 서버가 vbaProject.bin 에서 읽어 준다(`GET /api/vba/<id>`).
- 내보내기: `macros.modules` 가 원본 프로젝트와 다르면 소스를 고쳐 쓴 vbaProject.bin 을 넣는다(`vba_project.write_modules` - 엑셀이 열 때 다시 컴파일).
- 교차 검증(`tests/xlsm_crosscheck.py`):
  - 화면 계산기는 엑셀 저장값을 지우고 VBA 실행기로 계산해 견준다 - 테이블 정의서 336칸(`SortedJoinWithout` 5칸 포함)이 엑셀과 같다.
  - **VBA 코드 고치기** 단계: 새 모듈·함수를 더해 저장한 파일을 엑셀이 계산한다(`=NexaCheck(21)` → "확인 42"), 원래 모듈 소스는 그대로다.
- **시트 화면에도 엔진 변경 안내**: 편집기처럼 `/api/version` 의 engine 이 바뀌면 "편집기 코드·템플릿(엔진)이 바뀌었습니다 · 새로 고침"(고친 게 있으면 저장하고 새로 고침) 막대를 띄운다.
- 시험: `tests/vba_test.js`(run_all `vba`, 25사례) · 시트 시나리오(VBA 실행·코드 창·엔진 안내).

## 0.25.2 - 2026-10-30 · 엑셀 교차 검증 · 열 너비·그림 크기 맞춤 · VBA 프로젝트 읽기·쓰기

- **결함 - 맑은 고딕 같은 글꼴의 통합 문서를 가져와 저장하면 그림이 엑셀에서 약 14% 커졌다**(테이블 정의서 표지·이력의 그림 13개).
  - 원인: 엑셀은 표준 글꼴의 숫자 폭(맑은 고딕 11 = 8px)으로 열 너비를 px 로 바꾸고, 높이를 정하지 않은 행은 글꼴로 정한다(맑은 고딕 11 = 22px). 가져오기와 xlsxwriter 는 Calibri 기준(7px·20px)으로 계산했다.
  - 수정: 가져올 때 테마 한글 글꼴까지 풀어 실제 글꼴의 숫자 폭·기본 행 높이를 재고, 그 값으로 열 너비를 px 로 바꾼다. 재는 값은 엑셀에서 글꼴·크기별로 잰 표(`sheet_import.mdw_of`·`row_px_of`)를 쓴다.
  - 잰 값은 문서 `font.mdw`·`font.rowPx` 에 남긴다. 내보내기는 같은 값으로 xlsxwriter 의 숫자 폭·기본 행 높이를 맞춘다.
  - 편집기에서 만든 문서는 한국어 엑셀이 그릴 글꼴(맑은 고딕 11 또는 테마 글꼴) 기준으로 내보낸다 - 엑셀 열 너비가 편집기 px 와 같아진다.
  - 0.25.2 전에 가져온 문서는 열 너비 글자 단위가 그대로이게 7 기준을 유지한다. 그림까지 정확히 맞추려면 원본 xlsm 을 다시 가져온다.
- **교차 검증 도구** `tests/xlsm_crosscheck.py <원본.xlsm>`: 가져오기 → 계산 → 저장 → 다시 가져오기, 엑셀(Windows COM)로 원본·저장본을 각각 다시 계산해 견준다.
  - 견주는 것: 계산기(파이썬·JS) 값 = 엑셀 저장값 · 문서 전체 · VBA 모듈 소스 · 칸 서식(파일에서 바로 풀어 읽음, `tests/xlsx_styles.py` - 테마 색 밝기는 엑셀 방식 HSL) · 엑셀 수식·다시 계산한 값(VBA 사용자 함수 포함) · 탭 표시·숨긴 행열·열 너비·행 높이·자동 필터·그림·도형·단추(자리·크기·매크로)·코드 이름·이름 정의.
  - 테이블 정의서.xlsm 은 모든 항목이 같다(칸 1,763 · 서식 2,303 · 그림 13 · VBA 모듈 13).
- `studio/vba_project.py`: vbaProject.bin 의 모듈 소스 읽기·고쳐 쓰기(외부 라이브러리 없이 MS-CFB·MS-OVBA 압축). 다시 쓴 프로젝트는 컴파일된 코드를 버리고 판을 0xFFFF 로 둬 엑셀이 소스에서 다시 컴파일한다 - 엑셀에서 고친 함수·새 모듈이 그대로 도는 것을 확인했다. VBA 실행기·코드 창(다음 판)의 바탕.

## 0.25.1 - 2026-10-30 · 필터에 더하기 · 색 기준 정렬

- 필터 ▼ 에서 검색하면 **"현재 선택 영역을 필터에 추가"** 체크가 나온다(엑셀과 같다). 켜고 확인하면 지금 걸린 값은 그대로 두고, 검색해서 고른 값을 더한다.
- 필터 ▼ 에 **색 기준 정렬 ▸**(셀 색·글꼴 색): 고른 색인 줄을 위로 올리고, 나머지 줄은 순서를 그대로 둔다. `sortRange(desc, header, byColor)`.

## 0.25.0 - 2026-10-30 · 시트 자동 필터(엑셀과 같이 저장)

- **필터를 문서에 저장한다**(전에는 이 화면에서만 걸렸다). 다른 창·사람에게도 같은 필터가 보이고, 엑셀 가져오기·내보내기에서 필터가 유지된다. 탭 형식: `filter: {ref: "A1:D20", cols: {열 문자: 조건}, rows: [가린 행]}`.
  - 조건 형식: `{vals: [보일 글, ""=빈 칸]}` · `{cond: [{op, v}, {op, v}], or}` · `{top: n, bottom, pct}` · `{fill: "#RRGGBB"}` · `{font: "#RRGGBB"}`.
  - op 값: eq·ne·gt·ge·lt·le·begins·ends·contains·notContains. 같음·같지 않음에서는 `*`·`?` 와일드카드를 쓸 수 있다.
  - 가린 행은 엑셀처럼 조건을 바꾸거나 **다시 적용** 할 때만 다시 계산한다. 값을 고쳐도 그 행이 바로 사라지지 않는다.
  - 다시 적용할 때 범위 바로 아래에 이어 붙인 줄이 있으면 범위를 넓힌다.
- **Ctrl+Shift+L** = 필터 켜기·끄기. 데이터 ▾ 메뉴에 필터 지우기(모든 조건)·다시 적용을 더했다.
- 머리글 ▼ 메뉴:
  - 오름차순·내림차순 정렬
  - "열 이름"에서 필터 해제
  - **색 기준 필터**(셀 색·글꼴 색)
  - **텍스트 필터 / 숫자 필터** - 같음·같지 않음·시작·끝·포함·포함하지 않음, 숫자는 보다 큼·작음·해당 범위·**상위 10**(상위·하위, 항목·%)·사용자 지정(조건 둘, 그리고·또는)
  - **값 검색 상자**(맞는 값만 남기고 모두 체크)
  - 값 목록은 다른 열 조건을 통과한 행의 값만 보인다.
- 조건이 걸린 필터의 데이터 행 번호는 파랗게 보인다(엑셀과 같다).
- 행·열을 넣거나 지우면 필터 범위·가린 행·조건 열이 따라간다(`sheet.js` shiftAxis = `sheet_struct.py`, 구조 사례 2개 추가).
- 엑셀 파일:
  - 가져오기: `<autoFilter>` 의 값 목록·사용자 지정(와일드카드 → 포함·시작·끝)·상위 10·색 필터를 옮기고, 범위 안 숨긴 행은 `filter.rows` 로 옮긴다. 날짜 묶음·평균 위/아래 같은 동적 조건은 경고와 함께 뺀다.
  - 내보내기: 자동 필터·열 조건·가린 행을 쓴다. 상위 10 은 xlsxwriter 가 `<top10>` 을 못 써서 직접 쓴다. 색 기준 조건은 xlsxwriter 가 못 써서 범위·가린 행만 남는다.

## 0.24.14 - 2026-10-29 · 틀 고정 중 선택 표시

- **결함 - 틀 고정 상태로 범위를 고르고 스크롤하면 선택 상자가 고정 행·열 위에 그려졌다**. 선택 상자는 내용과 같이 스크롤되는데 고정 칸(sticky)은 제자리라 둘이 겹쳤다.
  - 수정: 선택·현재 칸·복사 범위 상자를 고정 행·열 경계로 사분면(최대 4개)으로 나눈다. 고정 칸 쪽 조각은 스크롤만큼 같이 옮기고, 스크롤 쪽 조각은 고정 칸 밑으로 잘라 가린다(엑셀과 같다). 채우기 핸들도 고정 칸에 덮이면 감춘다.
  - 조각 사이 경계에는 테두리를 그리지 않아, 스크롤하지 않았을 때는 지금처럼 한 상자로 보인다.
- 시트 사용 문서에 HYPERLINK 이동 규칙(협업 세션 `e3e6d6c`).

## 0.24.13 - 2026-10-29 · 시트 HYPERLINK 이동 · 세션 창 문구

- **시트 `HYPERLINK` 칸 Ctrl+클릭(⌘+클릭) = 링크로 이동**. 그냥 누르면 지금처럼 칸을 고르고, 링크 칸에는 "Ctrl+클릭 = 링크로 이동" 풍선 도움말이 뜬다.
  - `#탭!A1`·`#'탭 이름'!A1:B2` 는 그 탭으로 옮겨 그 칸·범위를 고르고, `#A1` 은 이 탭, `#이름` 은 이름 정의(탭 것이 먼저)를 따른다.
  - `https:`·`http:`·`mailto:`·`ftp:`·`www.` 주소는 새 탭으로 연다. 그 밖의 주소(파일 경로 등)나 없는 탭·칸은 알림만 띄운다.
  - 계산기 `sheetcalc.js` 가 칸마다 마지막으로 계산한 HYPERLINK 주소를 기억하고 `NexaCalc.link(doc, 탭, 칸)` 으로 준다. 칸 값(보이는 글)은 그대로여서 `sheet_calc.py` 와 같다.
- 웹 세션 시작 창·허브의 웹 검색 경고에서 "슬라이드·요청 내용"을 "작업 내용·요청 내용"으로, "편집기 요청"을 "화면에서 보낸 요청"으로 바꿨다 - 슬라이드 편집기와 시트가 같은 창(`wsession.js`)을 쓴다.

## 0.24.12 - 2026-10-29 · 같은 요소 이동 충돌 · 다중 창 시뮬레이터

- **결함 - 두 창이 같은 요소를 다르게 옮기면 병합 저장(PUT ?merge=1)이 500**(협업 세션 `8d9f748`):
  - 원인: 위치 묶음(x·y·w·h·rot)이 충돌하면 충돌 기록에 내부 표식(없는 rot)이 섞여 들어가 JSON 으로 바꾸지 못했다.
  - 수정: `deckmerge.py`·`nexa-merge.js` 둘 다 충돌 기록을 `{키: 값}` 으로만 남긴다. 병합 골든 사례 21 을 더했다.
- **다중 창 시뮬레이터** `tests/collab_sim.py`(동시 편집 3-5, 협업 세션 `c1af6bc`): 창 여러 개가 같은 덱을 고치는 상황을 흉내 낸다. 시험 묶음 `sim`(약 8초)으로 넣었다.
  - `POST /api/ops` 는 판이 오래됐거나(stale) 빠진 작업(dropped)이 있으면 결과 deck 도 함께 준다. 화면 연결(3-4 (다))에서는 이 deck 을 새 저장본으로 받아야 한다 - 판만 받고 다음 저장을 병합으로 보내면 남의 변경이 지워진다(시뮬레이터 `--naive` 로 재현).

## 0.24.11 - 2026-10-29 · 시트 선택 상자 어긋남 · 첨부 미리보기

- **결함 - 시트 선택 상자가 클릭한 칸과 어긋남**: 내용과 이름 상자는 클릭한 칸(O10)인데, 상자는 몇 칸 왼쪽(L10)에 그려졌다.
  - 원인: 격자 표에 너비가 없어서 브라우저가 `table-layout: fixed` 를 무시했다. 그래서 줄바꿈 없는 긴 글이 좁은 열을 넓혔다(45px → 97px, 115px → 560px). 상자는 정해진 열 너비로 계산하니 넓어진 만큼 밀렸다.
  - 수정: 표 너비를 열 너비의 합으로 정한다. 이제 열은 엑셀에서 정한 너비 그대로이고, 넘치는 글은 칸 안에서 잘린다.
- **결함 - 붙여넣은 첨부 그림을 눌러도 미리보기가 안 뜸**: 요청 입력란의 첨부 축소판은 단추가 아니라서 공용 클릭 처리가 먼저 빠져나갔다. 이제 라이트박스로 연다(✕ 는 빼기만). 슬라이드 편집기·시트 둘 다.
- 시트 요청의 `＋ 첨부` 단추에 슬라이드 편집기와 같은 클립 아이콘을 넣었다.
- 시험 `editor`: `sheetx` 시나리오에 두 단계를 넣었다 - 좁은 열에 긴 글이 있어도 상자가 칸 위에 그려지는지, 그림을 붙여넣고 축소판을 누르면 미리보기가 뜨는지.

## 0.24.10 - 2026-10-29 · GROUPBY·PIVOTBY 나머지 · 배열 상수

- **GROUPBY·PIVOTBY 에서 안 되던 네 가지**(0.24.2 에서 미룬 것):
  - 소계: 합계 깊이 2 이상이면 1 ~ 깊이-1 단계에 소계 줄을 넣고, 이때 합계 이름은 `Grand Total` 이 된다. 음수면 소계·합계가 묶음 앞에 온다.
  - 머리글 만들기 `2`: `Row Field 1`·`Column Field 1`·`Value 1`.
  - PIVOTBY 여러 열: 행 필드·열 필드·값 모두 여러 열을 받는다. 열 머리글은 열 필드 수만큼의 줄이 되고, 머리글을 보이면 맨 위에 `제품, 분기` 처럼 필드 이름 줄이 붙는다.
  - 값으로 정렬: 정렬 번호가 키 열 수보다 크면 값 열로, 단계마다 그 묶음의 집계값으로 정렬한다. `{-1,2}` 처럼 배열이면 단계별로 정렬한다.
- **규칙은 엑셀(365, 빌드 20326)이 계산한 결과에 맞췄다.** 엑셀을 COM 으로 불러 받은 결과 배열 69개를 공통 사례 `pivot` 에 넣었고, 두 계산기가 모두 같다.
  - 엑셀 고유의 규칙도 따른다: 정렬 0 과 값 열이 섞인 정렬 배열은 `#VALUE!`, PIVOTBY 열 쪽은 소계가 없는 바깥 단계를 키로 정렬, 값이 여럿이면 합계 열이 빈 칸.
  - 값이 여럿인 PIVOTBY 에 열 소계를 켜면 엑셀은 소계 칸에 다른 행의 합계 같은 값을 넣는다. 결함으로 보고 따라 하지 않는다(빈 칸으로 둔다).
- **배열 상수** `{1,-3;"가",TRUE}`: 쉼표는 열, 세미콜론은 행으로 읽는다. 지금까지는 해석하지 못해 `#NAME?` 였다. 두 계산기에 모두 넣었다.
- 시트 화면의 함수 인수 안내(GROUPBY·PIVOTBY)를 새 인수에 맞게 고쳤다.
- 시험:
  - `sheetcalc`: 사례 299개(배열 결과 전체와 넘친 크기까지 비교), 두 계산기 모두 통과.
  - `sheetrt`: 배열 상수가 든 GROUPBY 가 파일 형식·수식 글·넘친 값 그대로 왕복하는지 확인.

## 0.24.9 - 2026-10-29 · 서버 연결 대기열

- **결함 - 동시에 열면 연결 거절**: 서버(허브·작업 공간)의 연결 대기열이 파이썬 기본 5 였다. 페이지 하나가 스크립트·글꼴 20여 개를 한꺼번에 받으므로 창 둘만 동시에 열어도 넘쳐 나머지가 `ERR_CONNECTION_REFUSED` 로 거절됐다(화면이 반쯤 안 뜸) - 128 로. 배포 시험 smoke 가 가끔 Studio 페이지 콘솔 오류로 흔들리던 것도 같은 원인으로 보인다.
- 편집기 시험(editor)을 두 갈래(시트 덱만 / 슬라이드 덱만) 동시에 - 205초 → 158초. 둘 다 쓰는 시나리오는 뒤에 혼자.

## 0.24.8 - 2026-10-29 · 허브 자동 시작 명령 · 작업 저장 서버

- **허브 자동 시작 명령** `python <운영 엔진>/studio/service.py autostart on|off|status [--dry-run]` - Windows 작업 스케줄러 "로그온 시 실행"(관리자 권한 불필요, 이 사용자·작업 폴더는 사용자 폴더). 10-29 오전 PC 재시작 뒤 허브가 꺼진 채였던 것 - 손으로 PowerShell 을 치던 server-admin 6절 절차를 한 줄로. 개발용 worktree·작업 공간 안에서는 켜지 않는다. 다른 OS 는 안내만. 시험 `autostart`(이 PC 설정은 바꾸지 않음).
- **저장 방식 고르기**(3-4 (다) 공용 함수, 협업 세션 `4d37472`): `NexaMerge.planSave`·`saveOps` - 큰 문서·작은 변경이면 작업으로, 아니면 지금처럼 병합 저장. 화면 연결은 다음 판.
- **작업 저장 서버**(동시 편집 3-4 (나), 협업 세션 `1711e37`): `POST /api/ops/<덱>` · 원장 `evidence.ops` - 편집기 저장만, 화면은 아직 부르지 않는다.

## 0.24.7 - 2026-10-29 · 작업 단위 저장 첫 조각 · 시험 진단

- **작업(op) 단위 저장 첫 조각**(동시 편집 3-4 (가), 협업 세션 `5b392ed`): `deckops.py`·`NexaMerge.ops/applyOps` - 저장본과 지금의 차이를 작업으로 바꾸고 다시 적용하면 같은 문서(골든 35, 화면 = 서버). 화면 동작은 그대로. 시험 묶음 `ops`.
- 시험 실행기: 콘솔 오류를 한 줄로 찍는다 - 배포 기록에 `FAIL 콘솔 오류: [` 까지만 남아 원인을 알 수 없던 것(0.24.6 배포 때 smoke 한 번 흔들림, 5회 반복 재현 안 됨).

## 0.24.6 - 2026-10-29 · 시트 요청 예시 칩 · 오류 칸 뜻

- **오류 칸 뜻**: `#DIV/0!`·`#REF!`·`#NAME?` 등에 마우스를 올리면 한 줄 설명(메모가 있으면 메모), [오류 칸 원인 설명] 칩은 지금 칸이 오류면 "K12 의 #DIV/0! 원인을 설명하고 고쳐 주세요" 로.
- 시트 요청 칸 아래 **예시 칩**(합계 행 추가 · 이 열은 % 형식으로 · 빈칸은 0 으로 · 머리글 굵게·채우기 · 상위 3개 강조 · 오류 칸 원인 설명) - 누르면 요청 칸에 문장이 들어가고(글이 있으면 다음 줄) 보내지는 않는다. 시험 `sheetx`.

## 0.24.5 - 2026-10-29 · 시트 가상 스크롤 · AI 제안 미리 보기

- **시트 가상 스크롤**: 행이 300개를 넘으면 보이는 행 ± 40 만 그린다(틀 고정 행은 늘, 걸친 병합은 끝까지, 숨긴 행 위치 그대로). 5,000행 × 26열 시트에서 진입 9.3초 → 0.9초, 다시 그리기 1.2초 → 76ms, 칸 고치고 Enter 4.3초 → 0.36초. 시험 `sheetbig`(2,000행 - 그린 칸 수·위치·틀 고정·병합·숨긴 행·먼 칸 고치기).
- **AI 제안 미리 보기 [보기]**(동시 편집 3-3 완료, 협업 세션 `30070e8`): 슬라이드는 장마다 지금 | 제안을 나란히, 바뀐 요소에 테두리 · 시트는 바뀐 셀 범위를 표로(바뀐 칸 초록, 전 값 취소선). `GET /api/proposals/<덱>?request=<요청>`.

## 0.24.4 - 2026-10-29 · 시트 문서·세션 안내

- AI 세션 안내 - 요약 표는 `GROUPBY`·`PIVOTBY` 수식으로, 되풀이 계산은 이름 정의 `LAMBDA` 로(협업 세션 `3b7b3fe`). `docs/sheets.md` 에 이름 정의·GROUPBY·PIVOTBY·LAMBDA 계열.

## 0.24.3 - 2026-10-29 · 시트 LAMBDA · AI 제안 하나씩 받기

- **`LAMBDA`·`MAP`·`BYROW`·`BYCOL`·`REDUCE`·`SCAN`·`MAKEARRAY`**(엑셀 365, 계산기 두 곳): `=SUM(MAP(B2:B5,LAMBDA(x,x*2)))` · `=BYROW(B2:C5,LAMBDA(r,SUM(r)))` · `=REDUCE(0,범위,LAMBDA(a,v,a+v))`. LET 이름에 담아 `f(2,3)` 으로 부르고, **이름 정의에 담으면 사용자 함수**(이름 관리자 `세후 = LAMBDA(x,x*0.9)` → `=세후(1000)`, 자기를 부르는 재귀도 깊이 200까지). 칸 값이 함수면 `#CALC!`, 인수 개수가 틀리면 `#VALUE!`.
- `GROUPBY`·`PIVOTBY` 집계에 LAMBDA(`=GROUPBY(D2:D5,B2:B5,LAMBDA(v,SUM(v)/2))`)와 이름 정의 함수.
- 엑셀 파일: LAMBDA 매개변수는 `_xlpm.`, 이름 정의에 담은 LAMBDA·새 함수도 `_xlfn.`(XlsxWriter `define_name` 은 붙이지 않는다) - 가져올 때 뗀다.
- **AI 제안을 장·탭 안의 요소·셀 하나씩 골라 받기**(요청 카드 "하나씩 고르기", 동시 편집 3-3 첫 조각, 협업 세션 `d70fbb0`).
- 시트 화면 시나리오 `sheetx` 에 GROUPBY 넘침·이름 정의 사용자 함수.
- 시험: `sheetcalc` 사례 230개(LAMBDA 17, 두 곳 같음), `sheetrt` LAMBDA·이름 정의 사용자 함수 왕복.

## 0.24.2 - 2026-10-29 · 시트 이름 정의 · GROUPBY·PIVOTBY

- **수식형 요약 `GROUPBY`·`PIVOTBY`**(엑셀 365, 넘침): `=GROUPBY(D2:D5,B2:B5,SUM)` 은 상태별 합계 + 맨 아래 `Total`, `=PIVOTBY(행 필드,열 필드,값,SUM)` 은 행×열 표 + 행·열 합계. 집계는 SUM·AVERAGE·COUNT·COUNTA·MAX·MIN·MEDIAN·PRODUCT(함수 이름 그대로). GROUPBY 는 행 필드·값 여러 열, 머리글(0·1·3, 생략하면 자동), 합계(1 아래·-1 위·0 없음), 정렬(열 ±n), 거르기 배열. 엑셀 파일은 `_xlfn.GROUPBY(…,_xleta.SUM)` 으로 쓰고 가져올 때 뗀다(XlsxWriter 가 모르는 새 함수). 아직 안 되는 것: LAMBDA 집계·소계(합계 깊이 2)·머리글 만들기(2)·PIVOTBY 여러 열 필드·값 열로 정렬.
- 시트 화면 함수 인수 안내에 GROUPBY·PIVOTBY.
- **이름 정의(엑셀 이름 관리자)**: 문서 `names`(통합 문서 범위)·탭 `names`(시트 범위) - `{"매출": "데이터!$B$2:$B$5", "세율": "0.1", "합계": "=SUM(…)"}`. 계산기 두 곳이 `=SUM(매출)`·`=1000*세율`·`ROW(기준)`·`OFFSET(기준,1,0)` 을 계산한다(대소문자 무시, 탭 이름이 먼저, LET 이름이 가린다, 자기를 부르면 `#REF!`). 가져오기는 엑셀 내부 이름(`_xlnm.`)·숨은 이름·다른 통합 문서 참조를 빼고 옮기고, 내보내기는 이름 관리자에 다시 쓴다.
- 행·열 넣기·지우기에 이름 정의도 따라 옮긴다 - 범위 안에 넣으면 늘고, 지운 칸만 가리키면 `#REF!`(협업 세션 `2cda5b7`·`d6dc6c1`, 화면 = 서버 골든 8).
- **결함**: 이름 정의가 든 수식을 가져오면 계산기가 엑셀이 계산해 둔 값을 `#NAME?` 로 덮었다 - 이제 이름을 계산하고, 정의를 모르는 이름이면 엑셀 값을 그대로 둔다(매크로 함수와 같은 규칙).
- 시험: `sheetcalc` 사례 213개(이름 17 · GROUPBY·PIVOTBY 22 · 엑셀 값 유지, 두 곳 같음), `sheetrt` 이름 정의 왕복·원본 칸을 고치면 다시 계산·GROUPBY 파일 형식.

## 0.24.1 - 2026-10-29 · 시트 행·열 병합 · 시험 실행기 단축 · 0.24.0 검토 고침

- **헤드리스 실행기 `smoke.js`**: 시나리오 파일을 여럿 받아 Chrome 을 한 번만 띄우고 시나리오마다 새 브라우저 컨텍스트(저장소·쿠키 분리)에서 돈다. 각 시나리오 뒤 `## RESULT <파일> OK|FAIL <실패 수> <초>`.
  페이지 진입은 고정 대기(이동 0.8초 + 그려진 뒤 0.7초 + `wait` 1.5초) 대신 새 문서가 그려지고 네트워크가 조용해지면(진행 중 요청 0 이 0.25초) 넘어간다 - `wait` 은 상한. 단계 JS 에서 `until(() => 조건, 최대ms)` 를 쓸 수 있다. 단계 끝 `//` 주석이 감싸는 괄호를 먹던 것도 고침.
- **편집기 시험(editor)** 338초 → 226초(26개 시나리오, 한 번의 Chrome). 시나리오 11개의 "고정 대기 + 바로 뒤 확인" 43곳을 `until` 로. smoke 58초.
- **배포 시험 판정 결함**: 새 실패를 병합본에서 다시 돌리는 재시도가 곧바로 죽으면(10-29 04:14 메모리 부족) 고른 묶음이 모두 '다시 돌려 통과'가 되어 시험 없이 통과할 수 있었다 - 끝까지 돌지 못한 묶음은 실패로 세고, 재시도가 죽으면 막는다. 시험 `deploy` (e3)·(f2).
- **덱 삭제 직후 404**: 지운 덱의 버전 변화가 실시간 연결로 먼저 오면 다음 덱을 열기 전에 지운 덱을 다시 읽어 콘솔에 404 가 남았다(smoke 간헐 실패) - 지우는 중인 덱은 다시 읽지 않는다.
- **시트 행·열 삽입·삭제도 병합**(동시 편집 3-2, 협업 세션 `459f897`): 저장에 구조 작업(`__struct`)을 붙여 서버가 기준본·지금 파일에도 같은 이동을 먼저 하고 셀 병합한다 - 행을 넣는 사이 다른 창이 고친 셀이 옮겨진 칸으로 간다. 수식 참조 고쳐 쓰기가 열 전체·행 전체·`H2#` 가 든 수식을 건너뛰던 것도 고침. 시험 `struct`(골든 6 - 서버·화면 같음).
- 0.24.0 검토(협업 세션, `237aca5`): presence 재연결 깜빡임 · AI 가 바꾼 셀에서 사람 셀 빼기.

## 0.24.0 - 2026-10-29 · 시트 동적 배열·엑셀 표 · 시트 → 슬라이드 연결 · 동시 편집 2단계·AI 제안

시트가 M365 엑셀의 동적 배열과 엑셀 표를 계산하고, 슬라이드는 시트 범위를 표·차트로 이어 받는다. 동시 편집은 실시간 연결(SSE)·함께 보는 사람·AI 제안 부분 수락까지. 설계 [docs/sheets.md](docs/sheets.md) · [docs/collab.md](docs/collab.md).

- **동적 배열(넘침)**: `FILTER`·`SORT`·`SORTBY`·`UNIQUE`·`SEQUENCE`·`TRANSPOSE`·`TAKE`·`DROP`·`CHOOSECOLS`·`CHOOSEROWS`·`HSTACK`·`VSTACK`·`TOCOL`·`TOROW`·`TEXTSPLIT`. 결과가 여러 칸이면 오른쪽·아래로 넘치고(넘친 칸 `{v, sp}`), 막히면 `#SPILL!`, 결과가 없으면 `#CALC!`. 넘친 범위 참조 `H2#`. 동적 배열 함수를 쓰지 않은 수식은 예전과 같다(기존 문서 계산값 그대로).
- **함수**: `LET`·`XMATCH`·`DATEDIF`·`NETWORKDAYS`·`WORKDAY` - 계산기 두 곳(Python·화면) 같은 사례 174개.
- **엑셀 표·구조적 참조**: 탭 `tables` - `표1[열]`·`[@열]`(이 행)·`표1[[#Headers],[열]]`·`#All`·열 범위. 가져오기(`xl/tables`)·내보내기(`add_table`).
- **엑셀 파일과 맞춤**(내보낸 파일을 Excel 로 열어 값 확인): 동적 배열은 `write_dynamic_array_formula`, 새 함수는 `_xlfn.`(전에는 TEXTJOIN 등이 엑셀에서 `#NAME?`), LET 이름 `_xlpm.`, `H2#` ↔ `ANCHORARRAY(H2)`, 이 행 `@` ↔ `[#This Row],`. 가져오기에 셀 메모를 더했다.
- **결함**: 구조적 참조·외부 통합 문서 참조처럼 계산기가 읽지 못하는 수식이 엑셀 값을 `#NAME?` 로 덮었다 - 이제 엑셀이 마지막에 계산한 값을 둔다.
- **시트 → 슬라이드 연결**: 편집기 ＋ 추가 → "시트에서 표·차트" - 시트 범위를 표(보이는 글)·차트(첫 열 범주·첫 줄 계열)로 넣고 요소에 `link` 를 남긴다. 덱을 열 때 원본이 바뀌었으면 따라 바꾼다(실행 취소 한 번). `sheet_link.py`·`GET /api/sheet-range`.
- **시작 페이지 "엑셀 파일로 시작"**: 새 시트에서 .xlsx·.xlsm 을 고르면 그 파일이 첫 시트(값·수식·서식·그림·매크로), 원본은 `materials/`.
- **동시 편집 2단계 - 실시간 연결**(협업 세션): `GET /api/stream/<덱>` SSE 로 밖의 저장이 폴링 없이 반영, `POST /api/presence` 로 함께 보는 사람의 위치(색 테두리·이름표·"함께 n" 칩), AI 처리 중 표시. 편집기·시트 공용 `nexa-live.js`.
- **AI 가 바꾼 셀**(협업 세션): 시트 요청 카드에 "AI 가 바꾼 셀 n개 · 보기 · 되돌리기" - 완료되면 바뀐 셀을 강조하고, 되돌리기는 사람이 고친 셀은 둔다(`GET /api/reqdiff`).
- **변경 탭에 병합 저장·충돌**(협업 세션): 병합된 묶음에 "병합 · 충돌 n" - 어디서 누구 값이 남았는지.
- **AI 제안 - 골라 받기**(동시 편집 3단계 첫 조각, 협업 세션): 큰 변경은 `save_deck --propose` 로 파일에 바로 쓰지 않고, 요청 카드에서 장·탭마다 골라 받기·모두 받기·버리기(받는 사이 사람 변경은 3-way 병합으로 남는다). `/api/proposals/<덱>`.
- **AI 처리 중인 곳을 고치면 알림**(협업 세션): 편집기는 working 요청의 대상 요소·장, 시트는 working 범위와 겹치면 안내 띠로 한 번 알린다(잠그지 않음).
- 시험: `sheetcalc`(두 곳 같은 사례 174개 - 넘침·표 포함), 새 `sheetrt`(엑셀 왕복 - 내보내기 → 가져오기), 편집기 시나리오 `sheetx`(넘침 2단계)·`sheetlink`·`sheetai`·`live`·`proposal`. `e4`(Windows venv 실행기 pid)·`ux6`(표 줄무늬 대기) 흔들림을 고쳤다.

## 0.23.0 - 2026-10-29 · 시트(엑셀) 문서 · 동시 편집 1단계 · 관리 기능 한 뿌리(engine-request #12·#13)

슬라이드와 함께 **엑셀 같은 시트**를 AI 와 주고받으며 만든다. 슬라이드와 시트는 편집 대상·편집 기능만 다르고 세션·서버·요청·저장은 한 뿌리다. 설계 [docs/sheets.md](docs/sheets.md), 조사 [research/sheet-survey.md](docs/research/sheet-survey.md), 동시 편집 계획 [docs/collab.md](docs/collab.md).

- **시트 문서**: `decks/<id>.json` 에 `"kind": "sheet"` + `sheets[]`(cells·cols·rows·merges·freeze·숨김·유효성·조건부 서식). 저장·409·백업·원장·요청 큐·세션 규약을 덱과 같이 쓴다. 만들기는 편집기 덱 메뉴 "새 시트(엑셀)"(대화 상자 - 테마·페이지·과제명/작성자/버전·엑셀 파일 가져오기)와 시작 페이지 "＋ 새 시트"(시트 테마 고르기).
- **시트 화면**(`sheet.html`·`sheet.js`·`sheetx.js`): 격자·서식·표시 형식·병합·틀 고정·탭·테두리·눈금선, 채우기 핸들(#13 - 1,4 → 7,10 · 글+숫자 · 요일·월 · 날짜 · 수식 상대 이동), 상태 표시줄 합계·평균·개수, 찾기·바꾸기, Ctrl+D/R·Ctrl+Enter·값만 붙여넣기·자동 합계, 정렬, 필터(이 화면에서만), 행·열 숨기기, 드롭다운(목록 유효성), 조건부 서식(11종), 함수 자동 완성·인수 안내.
- **수식 계산기 두 곳 동일**: `sheet_calc.py`(Python - 내보내기 계산값·`nexa.py sheet_calc` 오류 확인)와 `sheetcalc.js`(화면) - 엑셀 함수 약 70개·배열 수식·다른 탭·열 전체 참조·INDIRECT/OFFSET. 사례 93개와 실제 엑셀 파일 수식 451개가 두 곳 모두 엑셀 값과 같다. 매크로 사용자 함수는 엑셀이 마지막에 계산한 값을 둔다.
- **엑셀 가져오기·내보내기**: `sheet_import.py`(값·수식·공유 수식·서식·색·테두리·병합·너비·틀 고정·눈금선·숨김·유효성·조건부 서식) · `export_xlsx.py`(같은 것 + 테마 스타일·그림·인쇄). **매크로 통합 문서(.xlsm)**는 VBA 를 옮겨 두고 내보내면 `.xlsm`(엑셀에서 매크로·사용자 함수 동작 확인).
- **시트 테마**: 색·셀 스타일·표지/이력/개요/요약/상세목록 페이지·로고. 엔진 `studio/sheet_themes/basic`, 회사 테마는 작업 공간 `assets/sheet-themes/<이름>/`. `nexa.py sheet_theme import <샘플.xlsx>` 가 샘플 엑셀에서 팔레트·표지 글 크기·로고(Excel 이 있으면 도형 묶음까지)를 뽑는다.
- **요청에 셀 범위**: 시트 요청은 `slide` = 탭, `range` = `B2:D5`. `draft_deck --range` 가 줄 번호를, 세션 안내가 셀 스타일(`s`)·`sheet_calc` 확인을 알려 준다.
- **관리 기능 한 뿌리**: 세션 칩·웹 세션 시작/진행은 `wsession.js`, 요청 패널(목록·후속·첨부·Enter 전송·24시간 보기·기록 창)은 `nexa-requests.js/css` - 편집기와 시트가 같은 코드.
- **동시 편집 1단계(병합 저장)**: 서버 3-way 병합(`deckmerge.py`, `PUT ?merge=1` - 슬라이드는 장·요소·속성, 시트는 탭·셀(내용/서식)·열·행 단위). 다른 곳을 고치면 둘 다 남고, 같은 곳은 사람 > AI · 수정 > 삭제. AI 저장(`save_deck`)은 사람 우선 병합. 편집기는 충돌 배너 대신 "합쳐 저장" 알림, **Ctrl+Z 는 내 편집만**(시트 화면 연결은 다음 판).
- **AI 저장이 사람 변경을 덮던 결함**: `draft_deck` 이 사본을 만든 때의 기준을 남기고 `save_deck` 이 그것을 보낸다.
- **시작 페이지**: 새 슬라이드·시트의 참고 자료에 클립보드·파일 첨부(작업 공간 `materials/` + BRIEF.md), 최근 작업의 슬라이드(주황)·시트(초록) 아이콘, 서버/세션 버튼을 왼쪽·설명은 오른쪽 줄바꿈.
- **배포 견고화**: `deploy.json` 쓰기 경합(WinError 5)으로 배포가 죽고 시험 폴더·서버가 남던 문제 - 재시도·try/finally 정리·남은 프로세스 정리·다른 이름으로 다시.
- 시험: `sheetcalc`(Python·화면 같은 사례), `merge`·`mergesave`, 편집기 시나리오 `sheetfill`·`sheetreq`·`sheetx`·`merge_edit`.

## 0.22.42 - 2026-10-28 · 배포가 끝난 뒤에도 결과를 볼 수 있게

- 배포가 성공하면 배포할 것(앞선 커밋·완료 요청)이 없어져 서버 요청 카드의 배포 판이 **통째로 사라졌다** - 허브 재시작으로 화면이 다시 읽히면 '배포 완료' 배지도 펼침 단추도 없어 결과를 확인할 수 없었다.
- 이제 지난 배포 기록이 있으면 머리줄(결과 배지 `배포 완료 · 시각`)과 **[지난 배포 보기]**를 남긴다. 펼치면 빈 계획(커밋 -, 파일 0개, 노란 경고, 흐린 [배포 시작]) 대신 "배포할 변경 없음 - engine-dev 가 main 과 같다" 한 줄과 **지난 배포의 단계·시험 결과**를 보인다(0.22.39 의 '끝난 배포는 숨김'은 배포할 것이 있을 때만).
- 시험 `smoke` 에 "지난 배포(완료)가 있으면 배포할 것이 없어도 결과 배지·펼침 단추가 남음"을 더했다.

## 0.22.41 - 2026-10-28 · 시험 동시 실행 막기 - 배포가 한 번에 되게

- 0.22.37~39 배포가 content_i18n(`['ui시험']`)·uxpack(PDF 404) "새 실패"로 막혔다. 변경 탓이 아니라 **배포 시험과 엔진 세션의 시험이 동시에 돌았기** 때문이다 - 시험들은 고정 포트(5667·5799·9333)와 같은 임시 폴더를 쓰므로, 세션 쪽 editor 시험의 `ui시험` 서버가 5667 을 잡은 사이 배포 쪽 시험이 그 서버에 물었다.
- **시험 잠금**(`studio/tests/testlock.py`): 이 PC 에서 시험 실행은 한 번에 하나. `run_all` 과 각 시험 파일이 머리에서 `import testlock` 으로 잡고, 이미 잡혀 있으면 `== 대기 · 다른 시험 실행이 끝나길 기다림(pid · 시작 · 명령)` 을 찍고 기다린다. OS 파일 잠금이라 잡은 프로세스가 죽으면 저절로 풀린다. `run_all` 이 잡으면 자식 시험은 다시 잡지 않는다(`NEXA_TEST_LOCK`).
- 배포: 기다리는 동안 진행 줄에 '시험(병합본) 대기 · …' 를 보이고 기다린 시간은 시험 제한(30분)에 넣지 않는다. **새 실패는 병합본에서 한 번 더** 돌려(`재시도`) 통과하면 막지 않고 노란 '다시 돌려 통과'(`tests.병합본.flaky`)로 보인다 - 기준 기록에는 다시 돌려도 실패한 것만 남긴다.
- 시험 `deploy` 에 (e2) 재시도 통과 경우를 더했다. 분류 표: `docs/dev/engine-deploy-design.md` 5절.
- 0.22.40(#11)부터 배포 중에도 엔진 세션이 살아 있어 세션이 시험을 돌릴 일이 더 잦다 - 이 잠금이 그 겹침을 기다림으로 바꾼다.

## 0.22.40 - 2026-10-28 · 배포 중 엔진 세션을 재시작 직전까지 유지(engine-request #11)

- 배포를 시작하면 허브가 **바로** 웹 엔진 세션을 꺼서(이유 `deploy`) 시험(몇 분) 중에 세션이 끊긴 것처럼 보였다. 재시작하면 어차피 끊기니 자식 프로세스가 남지 않게 미리 끈 의도된 동작이었지만 너무 일렀다.
- 이제 세션은 병합·시험 동안 그대로 요청을 처리하고, '턴 마무리 대기' 단계가 끝나면 허브가 끈다(`server._deploy_stop_engine`). 배포 프로세스는 하트비트가 꺼지길 최대 20초 기다린 뒤 허브를 재시작한다. 배포가 실패로 끝나면 세션은 켜진 채 남는다.

## 0.22.39 - 2026-10-28 · 배포 판에 진행 예정 먼저 보이기(engine-request #10)

- [배포 준비]로 판을 펼치면 **지난 배포 기록**(모든 단계 ✓)이 그대로 그려져 시작도 안 했는데 이미 끝난 것처럼 보였다.
  펼칠 때 이미 끝나 있던 배포(`DEP.hide` = 그 `started`)는 진행판에 그리지 않고, 모든 단계를 번호(아직)로 둔 **진행 예정** 표시줄을 보인다.
  [배포 시작]을 누르거나 진행 중인 배포를 펼치면 지금처럼 단계·시험 진행이 보이고, 끝난 뒤에도 그 결과는 판에 남는다(지난 배포 상태는 머리줄 배지로).

## 0.22.38 - 2026-10-28 · 엔진 세션 진행 상태 표시 - 맥박(engine-request #9)

- 엔진 세션이 긴 도구(시험 `run_all` 약 5분·회귀 등)를 돌리는 동안에는 에이전트 출력이 없어 [진행] 창·카드에 몇 분씩 아무 기록이 없었고, 일하는 중인지 멈췄는지 알 수 없었다.
- **맥박**(`WebSession.pulse`, `studio/wsession.py`) - 처리 중 턴마다 턴 경과·도구 횟수·지금 도는 도구(이름·명령 요약·경과, 결과가 아직 안 온 것)·마지막 출력 뒤 경과·에이전트 프로세스 생존을 들고 있다. `GET /api/engine/session/pulse`(작업 공간은 `/api/wsession/pulse`, git 을 묻지 않는 가벼운 조회)와 세션 정보의 `pulse`.
- 화면(`studio/home.html`): 카드의 세션 줄 아래 `● 턴 n · 4분 12초째 · 도구 7회 · 도구 실행 중: Bash python3 studio/tests/run_all.py · 3분 50초째 · 프로세스 살아 있음`(5초마다 갱신). [진행] 창 맨 위에 같은 줄을 4초마다 확인·1초마다 경과 갱신. 점 색 - 초록 정상 · 노랑(도구 15분 넘음 / 도구 없이 출력 5분 넘게 없음) · 빨강(턴 중인데 에이전트 프로세스 없음). 창의 도구 결과도 `↳ 도구 결과 받음|오류` 로 보인다.

## 0.22.37 - 2026-10-28 · 배포 시험 오류 분류·환경 탓 실패 없애기(engine-request #8)

- 배포 기록(0.22.33~)마다 시험 smoke·editor·thread 가 실패(✕)로 떠 "배포 중 오류"처럼 보였다. 판정은 '원래 있던 실패'라 배포는 됐지만 원인은 모두 **시험 환경**이었다:
  - **글꼴 404**(smoke·editor) - 이 PC 에 Pretendard 가 없으면 `fonts.css` 의 `/api/fontfile/Pretendard-*` 가 404 → 헤드리스 Chrome 콘솔 오류로 셌다. 대체 글꼴로 그려지는 환경 차이라 `smoke.js` 기본 무시 목록에 `api/fontfile/`·`wsfonts` 를 넣었다(englist·share 시험은 이미 무시하던 것).
  - **포트 충돌**(thread) - 데모 작업 공간 서버를 설정 포트 5600 으로 띄웠는데 운영 작업 공간 서버가 그 포트를 쓰고 있어 바로 끝났다. `--port auto`(빈 포트)로 띄운다.
- 배포 판: 병합 전 main 에서도 실패한 묶음(`tests.병합본.known`)은 빨간 ✕ 대신 노란 **! 기존 실패**(막지 않음)로 보인다 - 빨간 ✕ 는 배포를 막는 새 실패만.

## 0.22.36 - 2026-10-27 · 배포 진행 판 깜빡임 줄이기(engine-request #7)

- 펼친 배포 판이 진행 갱신(2.5초)마다 통째로 다시 그려지며 펼침 애니메이션(`depOpen`)·단계 줄 등장 애니메이션이 매번 다시 돌아 "접혔다 펼쳐지듯" 깜빡였다.
  이제 판 애니메이션은 [배포 준비]로 펼칠 때 한 번(`.dep-panel.anim`), 단계 줄은 새로 생긴 줄만(`.dep-line.new`) 움직인다. 내용이 같으면 DOM 을 그대로 두고, 새로 그릴 때는 스피너 위상을 문서 시계에 맞춰(`--spin-d`) 회전이 처음부터 다시 돌지 않게 했다(`studio/home.html`).

## 0.22.35 - 2026-10-27 · 엔진 개발 영역 정리(engine-request #6)

- **엔진 개발 영역 정리**(`studio/engine_tidy.py`) - 작업 공간 정리(`tidy.py`)의 엔진 쪽 짝. 허브 서버 요청 카드의 **🧹**(관리자)가 작업 공간 정리와 같은 창을 엔진 범주로 연다.
  범주: **고아 첨부**(큐에 없는 요청의 `attach/<id>/`·하루 넘은 `_new/` - 전부터 있던 `/api/engine/tidy` 의 대상) · **worktree 첨부 사본**(`engine-dev/.nexa/attach/<id>/` 중 끝난·없는 요청) · **회귀 확인 사본·임시 파일**(`scratch/regress-*`·`engine-*.zip`·`*.tmp`, 한 시간 지난 것) · **오래된 로그**(엔진 세션 턴 로그 최근 10개·배포 로그 최근 20개 밖, 기본으로 고르지 않음) · **남은 시험용 worktree**(`.claude/worktrees/deploy-*`, `git worktree remove`·`prune`).
  다시 생기거나 기록뿐인 파일이라 옮겨 두지 않고 바로 지운다(확인을 받음). 배포 중이면 배포 로그·worktree 는 건너뛰고, 큐·배포 기록·기준 엔진 사본·`.nexa/outbox` 는 건드리지 않는다.
- `GET/POST /api/engine/tidy` 가 `engine_tidy` 를 쓴다(POST `{action: clean, categories: […]}`, 범주가 없으면 기본 범주). CLI: `python3 studio/engine_tidy.py [--apply] [--only …] [--json]`.

## 0.22.34 - 2026-10-27 · 엔진 세션 도구 한도 분리 · 한도에 걸리면 이어 하기 · 카드 [다시 수행]

엔진 요청 #6(정리 로직 추가)이 탐색·구현·시험까지 하고 커밋·done 직전에 `--max-turns 40`(웹 세션 기본)에 걸려 "마무리하지 못함(코드 1)"으로 멈췄다 - 변경 9개가 worktree 에 커밋 없이 남고, 요청은 사람 응답 대기라 다시 돌릴 단추가 없었다.

- **엔진 세션 한도를 따로**: 턴당 도구 반복 `engineMaxTurns` 150(웹 세션 `sessionMaxTurns` 40 은 그대로) · 턴 시간 `engineTurnMinutes` 60분(웹 20분). 전역 설정(`settings.json`·`POST /api/settings`, 관리자).
- **한도에 걸리면 이어 하기**: `error_max_turns` 면 같은 대화(`--resume`)에 "처음부터 다시 탐색하지 말고 남은 일(시험·커밋·done)만 + worktree 의 커밋 안 한 변경 목록"을 넣어 `engineContinue`(2)번까지 이어 간다. 비용은 합쳐 기록.
- **그래도 못 끝내면 까닭을 분명히**: reply 에 "도구 사용 한도(150회)에 걸려 끊김(이어 하기 2번 포함) - worktree 에 커밋 안 한 변경 n개(파일…)" - 전에는 "코드 1"만.
- **카드 [다시 수행]**(관리자): 세션이 끝내지 못했거나 되묻고 멈춘(awaiting) 요청에 주 색 단추. 상태는 open 그대로 두고 대기만 풀어 세션이 1초 안에 다시 받는다(세션이 꺼져 있으면 그렇다고 알림). 터미널은 `python3 studio/engine_request.py status <id> open --by <이름>`.
- **턴 프롬프트에 남은 변경 안내**: worktree 에 커밋 안 한 변경이 있으면 "이 요청 것이면 검토해 이어서, 다른 요청 것이면 손대지 말고 open" 을 덧붙인다.
- 시험 `engcommit` (g) 5항목(가짜 에이전트 실행: 3번 이어 하기·첫 프롬프트 안내·reply 까닭·[다시 수행]·이어 하기로 끝나면 그침).

## 0.22.33 - 2026-10-27 · 엔진 배포 진행을 단계·시험 묶음별로 · 배포 시간 단축 · 요청 전 main 따라잡기

- **진행 표시**: 펼친 배포 판에 큰 단계 표시줄(확인→병합→시험→턴 대기→main 반영→재시작→push→적용됨, 끝난 것 ✓·지금 것 돌아감), 끝난 단계마다 한 줄과 걸린 시간, 지금 단계의 경과 시간, **시험 묶음별 진행 막대·칩**(26개 묶음이 끝날 때마다 ✓/✕·초), 경과·예상 시간. 계획 판에도 예상 시간.
  `run_all` 이 묶음마다 `-- 통과|실패 <이름> <초>s` 를 바로 찍고(`--exact` 이름 그대로 고르기 추가), `engine_deploy` 가 출력을 줄 단위로 따라가 `deploy.json` 의 `tests` 에 남긴다.
- **시간 단축**(지난 배포 13분 39초):
  - 비교 시험 재실행 생략 - 병합 전 main 의 시험 기록(`test-baseline.json`)이 있으면 그것과 비교한다. 배포한 병합본의 결과가 다음 배포의 기준이 되므로 연속 배포에서는 시험을 한 번만 돈다(지난번 비교 재실행 약 5분).
  - `race` 시험 2분 15초 → 몇 초: 포트 50개를 하나씩 0.4초 기다리며 두드리던 것을 한꺼번에(Windows 는 닫힌 localhost 포트도 시간 초과까지 기다린다).
  - 문서(`docs/`·`*.md`)만 바뀐 배포는 시험을 건너뛴다.
- **엔진 세션이 요청을 처리하기 전에 `engine-dev` 를 main 으로 따라잡는다**(`wsession.EngineProfile.sync_main`, 턴마다) - 전에는 배포 끝에만 맞춰서, 터미널에서 main 에 직접 병합한 뒤 온 요청은 옛 코드 위에서 고쳐졌다. 배포 안 한 커밋이 없으면 ff, 있으면 main 병합, 충돌·커밋 안 한 변경이면 그대로 두고 세션 로그에 경고.
- README "AI 세션 준비": [세션 시작] 은 서버가 `claude`·`codex` CLI 를 직접 실행하므로 서버 PC·같은 사용자에 설치·로그인이 필요하다는 안내와 AI 별(Claude Code·Codex CLI) 펼침 단락으로 설치·로그인·확인 명령.
- `englist` 시험: 이 PC 에 없는 글꼴(Pretendard)의 `/api/fontfile` 404 를 콘솔 오류로 치지 않는다(`share` 와 같음).
- 참고(엔진 밖 환경): 운영 PC 의 Python 에 `python-pptx`·`Pillow` 가 없어 PPTX 시험 9개(deck·effect·tableobj·uxpack·chart·docstruct 등)가 0초에 실패하고 있었다 - `pip install -r requirements.txt` 로 설치했다. 운영 허브의 PPTX 내보내기도 같은 까닭으로 안 되던 상태였다. 설치 뒤 전체 시험 실패는 12개 → 4개(smoke·englist 는 Pretendard 글꼴 미설치 404, thread 는 smoke 에 딸림, editor 는 fx_test 시나리오 하나 - 모두 병합 전에도 같음).

## 0.22.32 - 2026-10-27 · 카드 배포 단추를 펼침 단추로 · 진행 중 단계 표시

- 시작 페이지 "서버 요청" 카드의 `[배포…]`(회색 기본 단추)를 주 색 **[🚀 배포 준비 ▾]** 로. 누르면 커밋·요청·[배포 시작] 판이 아래로 펼쳐지고 단추는 판과 이어진 **[▴ 접기]** 탭이 된다(`닫기` 글자 단추 대신). 진행 중이면 접힌 단추는 `배포 진행 보기`.
- 배포가 오래 걸리는 단계(병합본 시험, 병합 전 비교 시험, 렌더 동일성, 턴 대기, 허브 재시작, push)를 시작할 때 `deploy.json` 에 `cur` 를 남겨, 카드 배지 옆과 펼친 판에 "지금 하는 단계 · 시작 시각"이 보인다 - 전에는 시험 몇 분 동안 `배포 중` 만 보였다.

## 0.22.31 - 2026-10-27 · 시각 템플릿 casebook·electric(승인 참고 덱 024·025)

엔진 요청 #5(사용자: "24, 25 번 템플릿을 추가 승인했어. 선택할 수 있도록 반영해줘"). 템플릿 검토에서 승인한 참고 덱 둘을 `graphite`(참고 덱 101) 선례대로 `lecture` 바탕 시각 템플릿으로 — 색·모서리·부품만 바꾸고 레이아웃 코드는 그대로.

- **`casebook`**(024 campaign-case-study-deck — 캠페인 사례집): 따뜻한 크림 바탕, 갈색 먹 글자, 테라코타 강조 하나, 굵은 고딕 제목(명조인 `archive` 와 다름), 고정폭 키커(`labels: mono`), 어두운 사진 표지·마감 패널(`panel`), 거대 흐린 쪽번호(`pageGhost`), 작은 모서리 2·4·6.
- **`electric`**(025 campaign-strategy-deck — 캠페인 전략 기획안): 흰 바탕, 먹색 글자, 전기 파랑 강조 하나(`swiss` 의 빨강 자리), 고정폭 키커, 어두운 표지·결정 요청 패널, 모서리 없음, 바닥글은 기본 가는 줄.
- 시작 페이지·`set_template` 목록에 바로 보인다(폴더가 목록). 문서 `templates.md`·`starters.md`·README, 영어 라벨·설명 `en.js`. 검토 등록부의 "구현" 기록은 승인 상태가 운영 트리 등록부에만 있어 이 가지에서는 손대지 않았다(`/review` 메모로 남길 것).

## 0.22.30 - 2026-10-27 · 허브 페이지 새 판 안내 · 모델 목록 고성능 순(fable 별칭)

- **허브 페이지 [새로 고침] 안내**(사용자 지적: 작업 공간 편집기는 서버가 바뀌면 갱신 단추가 뜨는데 5599 시작 페이지는 반응이 없다): 편집기만 `/api/version` 의 `engine` 값으로 새 판을 알았고 허브 페이지에는 그 감지가 없었다. `/api/engine/notice`(공통 메뉴가 10초마다 부름)에 허브 화면 판 `ui`(studio/*.html·*.js·i18n/*.js 최신 수정 시각)를 싣고, `menu.js` 가 처음 본 값과 달라지면 하단에 "화면이 새 판으로 바뀌었습니다 [새로 고침] ✕" 를 띄운다(시작 페이지·/engine·글꼴·계정 등 메뉴가 있는 허브 페이지 모두, 중계 편집기 /w/… 는 제외 - 자기 안내가 있다). 배포·병합으로 화면 파일이 바뀌면 열린 창이 옛 스크립트로 남던 것(입력란 수정이 안 보이던 원인)을 알 수 있다. 시험 `englist_test` 에 notice.ui 변화.
- **Claude 모델 목록**: `["fable", "opus", "sonnet", "haiku"]` - 고성능 순, Fable 은 전체 ID 대신 별칭 `fable`(CLI 2.1.308 에서 `--model fable` → claude-fable-5-1 실측). 판을 고정하려면 세션 시작 창의 직접 입력. 기본 선택은 그대로 opus.

## 0.22.29 - 2026-10-27 · 엔진 배포 - 카드 [배포] 로 병합·시험·재시작·push·적용됨

사용자 지적(2026-10-27): 관리자로 로그인했는데도 승인한 엔진 요청이 main·운영에 반영되지 않는다 - 엔진 세션은 규약상 merge·push·재시작이 막혀 있고(요청 #4 거절), 허브에는 그 단계를 실행할 기능이 없었다. 사람 승인은 두고 실행만 자동으로 바꿨다. 설계 `docs/dev/engine-deploy-design.md`.

- **`studio/engine_deploy.py`**: `plan`(들어갈 커밋·요청·파일·막는 이유) · `run`(시험용 worktree 에서 `--no-ff` 병합 → `run_all` 후 실패 묶음만 병합 전 main 에서 다시 돌려 새 실패만 막음 · 렌더 파일이면 `check_parity` → 처리 중 턴 대기 → 운영 트리 ff → 허브 재시작·생존 확인(실패하면 `reset --keep` 후 재시작 = rolledback) → 떠 있던 작업 공간 서버 재시작 → push → done 요청 applied(병합 커밋·판) → engine-dev ff) · `status`. 허브가 떼어 낸 프로세스로 실행해 허브 재시작에도 끊기지 않는다. 기록 `hub/engine/deploy.json`·`deploy-logs/`.
- **API**: `GET /api/engine/deploy`(계획+기록, `?fetch=0` 기록만) · `POST /api/engine/deploy {action: run}` - 관리자만, 엔진 세션 턴 처리 중이면 409, 시작 전에 웹 엔진 세션을 끈다. `GET /api/engine` 에 `deploy`(관리자).
- **카드**: 완료 요청·앞선 커밋이 있으면 `[배포…]` - 요청·커밋·파일·막는 이유·순서, [배포 시작], 단계별 진행(✓/✕)·마지막 배포 배지. 손으로 하는 [적용됨]은 그대로 남김.
- 시험 `engine_deploy_test`(임시 저장소 + bare origin: 계획·병합 커밋·push·applied·engine-dev 맞춤·충돌 시 main 불변·겹치는 미커밋 변경 막음·새 실패만 막는 비교) · `englist_test` 에 배포 API 조회.
- 문서: `engine-request-design.md` 10절 결정 3 변경, `server-admin.md` 9절 카드 [배포].

## 0.22.28 - 2026-10-18 · 엔진 세션 상태 갱신을 outbox 로 · 고아 working 되돌리기 · 카드 제목 '서버 요청'

Codex 엔진 세션 둘째 운영 시험(2026-10-17 21시, 사용자 요청 #13 "카드 제목 '서버 작업' → '서버 요청'")에서: 세션이 `.nexa/engine_request.py status …` 로 큐 파일(사용자 설정 폴더)을 쓰는 것도 샌드박스 안에서 30초 넘게 멈췄고(작업 공간 세션의 `add` 와 같은 현상), 허브 재시작으로 세션이 끊기자 #13 이 `working` 으로 고아가 됐다. 0.22.27 의 반복 방지·허브 커밋은 재시작 전 세션이라 아직 적용 전이었다.

- **outbox**: worktree 의 `.nexa/engine_request.py`(세션용 실행 파일)가 `status` 를 큐에 직접 쓰지 않고 `.nexa/outbox/<id>-<ms>.json` 에 적는다(즉시 "턴 끝에 반영" 안내). 턴이 끝나면 `EngineProfile.apply_outbox` 가 시각 순으로 `engine_requests.update` 에 반영(applied 면 appliedCommit) → 이어서 허브 대신 커밋·반복 방지. `list`·`show`·`add` 는 그대로 CLI. 턴 프롬프트에 "같은 턴에서 show 로 확인해도 안 바뀐 것이 정상".
- **고아 working 되돌리기**: 새 엔진 세션 시작(`check_start`) 때 `engine_requests.reclaim_stale()` 이 남은 `working` 을 `open`(+"[세션이 끊겨 되돌림]")으로 - `awaiting` 아님이라 새 세션이 바로 받는다.
- **#13**: 시작 페이지 엔진 세션 카드 제목 `서버 작업` → **`서버 요청`**(Codex 엔진 세션이 `home.html` 수정, 커밋은 개발 세션 대행 1e83e70) + `en.js` "Server requests". 메뉴 배지·`/engine` 목록 제목·안내 문구의 "서버 작업" 은 그대로(요청 범위 = 카드 제목).
- 시험 `engine_commit_test` 에 (d) 고아 되돌리기 (e) shim → outbox → reconcile 반영·커밋 추가.

## 0.22.27 - 2026-10-17 · Codex 샌드박스에서 엔진 요청 등록 - 작업 공간 서버 경유

사용자 지적(편집기: Codex 가 "엔진 요청 등록 명령이 50초 넘게 응답 없음"). 현상: 작업 공간 Codex 세션 안에서만 `engine_request add --request … --deck …` 가 첫 시도는 멈추고 둘째는 빈 출력으로 실패했다(샌드박스 밖에서는 1초; 엔진 세션의 `status` 쓰기는 같은 큐 파일인데 된다 — 큐 파일 쓰기 자체보다 CLI 가 작업 공간 서버로 되돌아가는 `link_origin` POST 경로가 의심되나 확정하지 못함). 턴은 실패하지 않아 편집기에는 "대기 + 사유" 로만 보였다. 서버 경유로 바꾸자 같은 요청이 바로 등록됐다.

- 작업 공간 서버에 **`POST /api/engine_request`**(로컬 직접 접속만, 허브 중계 403, 허브 서버 404): `{title, body, request?, deck?, slide?, evidence?}` → `engine_requests.add(kind=session)` + `link_origin`(원 요청 배지) → `{ok, item, note}`. 접근 로그 `engine.request:<id>`. 사용자는 `X-Nexa-Session-User`(세션 CLI 가 `NEXA_SLIDE_USER` 로 보냄).
- `engine_request.py add`: 작업 공간 안(`NEXA_SLIDE_WORKSPACE`)이고 서버가 떠 있으면 그 API 로(`via_server`), 서버가 없거나 실패하면 전처럼 파일에 직접(안내 한 줄). 출력은 같다 - 턴 프롬프트·명령 파일 변경 없음.
- 시험 `engine_link_test` 에 API·CLI 경유 등록 검사. 문서 `openai-codex.md`·`server.md`.
- **Codex 엔진 세션(서버 작업)**: 샌드박스가 `.git` 쓰기를 막아 worktree 에서 `git commit` 이 'index.lock: Permission denied' 로 실패한다(`--add-dir`·`writable_roots` 로도 안 풀림, 실측). → 엔진 턴 프롬프트 `{commit}` 자리에 Codex 용 안내(커밋하지 말고 `--commit auto`), 턴이 끝나면 **허브가 worktree 변경을 대신 커밋**(`EngineProfile.commit_for`: `engine-request #<n>` 메시지, 해시를 큐에 적음). 또 세션이 스스로 `open` 으로 되돌린 항목(질문·실패)을 큐가 턴마다 다시 보내 **같은 요청을 무한 반복**(#11 에서 턴 3~5, 토큰 280만)하던 것 — 마지막 이력이 engine-session 의 open 이면 사람이 손대기 전까지 다시 보내지 않는다(`EngineQueueSource.returned_by_session`). 시험 `engine_commit_test`.

## 0.22.26 - 2026-10-17 · 회사 템플릿 만들기 마법사 · 작업 공간 템플릿(extends+tokenOverrides)

엔진 요청 #3(협업 세션 설계 메모 `docs/dev/template-wizard-design.md`, 0절 원칙 충돌은 **안 A** 로 확정). 회사 색·로고·서체를 공개 엔진 저장소에 넣지 않고도 "회사 템플릿"을 쓸 수 있다.

- **작업 공간 템플릿**: `<작업 공간>/templates/<이름>/template.json` 하나 — 반드시 엔진 템플릿을 `extends` 하고 `tokenOverrides`(색)·`label`·`description`·`parts`(·`i18n`)만 바꾼다. `tokens`·`design`·`sizes`·`check` 는 금지(로더가 무시하고 `알림:` 경고), `extends` 가 엔진 템플릿이 아니면 `lecture` 바탕+경고, 엔진과 같은 이름은 엔진 것이 쓰인다(마법사는 생성 거부). 찾는 순서 엔진 `studio/templates/` → 작업 공간 `templates/` — `common.template_dir/template_dirs/load_template/list_templates`, `set_template`(목록에 `[작업 공간]`), `hub.templates(ws)`(그 작업 공간 서버의 시작 페이지에만 `작업 공간` 배지로), `hub.preview`(작업 공간 템플릿은 `template.json`·`assets/brand/*.png` 를 임시 작업 공간에 복사해 빌드), `init_workspace --template`, `workspace_stamp` 가 작업 공간 `templates/**.json` 도 감시. render.js 는 토큰으로 받으므로 변경 없음. **작업 공간 템플릿이 없으면 출력은 그대로**(`engine_regress` 차이 0).
- **`studio/palette.py`**(새, 순수 함수·CLI): 색 5개(주색 `primary` · 바탕 `surface` · 본문 `on-surface` · 보조 `accent1`→`day1` · `accent2`→`day2`) → `lecture/tokens.json` 의 역할 색 23개 파생 — container = 그 색을 surface 쪽으로 85%(어두운 바탕 75%), on-색 = 대비가 큰 흑/백, `on-*-container` = on-surface 쪽 60%(대비 4.5 보장 순서로 대체), `surface-dim/container/-high` 4·6·10%, `on-surface-variant` 는 대비 4.5 가 되는 데까지만 옅게, `outline-variant` 78%, `panel/on-panel`, `day3` = primary·accent2 중간. WCAG 대비 4.5:1 미만인 짝은 `warnings`. `check_layout` 의 `_lum`·`contrast` 가 여기 것을 쓴다(공식 한 곳).
- **허브 API**: `POST /api/project {action: "palette", colors}`(파생 미리 보기, 쓰기 없음) · `{action: "template", ws, name, base, colors, label?, description?, brand?{name, logo PNG(base64), wordmark?}, font?{preset} | {name, family, files{regular, bold?}}, overwrite?}` → `templates/<이름>/template.json` · `assets/brand/logo.png`(PNG 만) · `fonts/<파일>` + `nexa-slide.json` 의 `template`(·`brand`·`fontPresets`·`fontPreset`, 공유 파일에만 — `set_template` 과 같은 처리) → 응답에 만든 파일·파생 색·경고·`restart{needed, running, url, id, hubUrl}`·안내. 관리자, 또는 이 허브에서 연 작업 공간(최근 작업)에 한해 로그인 사용자(아니면 403) · 작업 공간 서버는 자기 작업 공간만. 접근 로그 `event=template.create:<작업 공간>:<이름>`. `create` 에 `wizard` 를 주면 새 작업 공간을 만든 뒤 서버를 띄우기 전에 함께 만든다(재시작 불필요).
- **시작 페이지**(`home.html`): 템플릿 탭 맨 앞 **"＋ 회사 템플릿 만들기"** 카드와 새로 만들기 ① 템플릿 격자 끝의 같은 카드 → 마법사(기반 템플릿 · 색 5개(시작값 = 기반 템플릿 색) · 로고 PNG · 회사 이름 · 글꼴(기반 세트 또는 전용 글꼴 파일 올리기) · 이름·표시 이름 · 적용할 작업 공간 · "고급" 파생값 하나씩 고치기). **브라우저 미리 보기**: 기반 템플릿의 `/api/preview` 결과에 파생 토큰을 `Render.setTokens` 로 덮어 레이아웃 견본을 그리고(색을 바꾸면 즉시), 올린 로고는 object URL 로 바꿔 보이며, 대비 경고를 띄운다. 만들면 **[지금 다시 시작]**(허브에서 `stop`→`start`; 작업 공간 서버 자신이면 `nexa.py restart` 안내) + "기존 덱의 글자 크기 하한은 `build_deck --force` 때" 안내. 새로 만들기에서는 ✎ 카드로 골라 두고 작업 공간과 함께 만든다. i18n ko/en.
- 고침: `hub.preview` 의 stamp 계산이 `int + str` 로 `TypeError` 를 내던 것(0.22.9 부터 `/api/preview` 가 500) → `str()`.
- **엔진 요청 #7(협업 세션 검토)**: 템플릿 이름이 Windows 예약 이름(`con`·`aux`·`com1`…)이면 로고를 먼저 덮어쓴 뒤 폴더 만들기에서 `NotADirectoryError` 로 끝나 반쪽 상태가 남던 것 — 예약 이름을 먼저 거부하고(엔진 이름 검사보다 앞, `con` 은 "엔진 템플릿과 같은 이름" 으로 잘못 안내되던 것도 고침), 템플릿 폴더를 **먼저** 만든 뒤 파일을 쓴다. 기존 로고·글꼴 파일과 바이트가 다르면 `out/.history/wizard/<시각>/` 에 백업하고 덮어쓴다(응답 `backups`·안내). `assetRoot` 가 작업 공간 밖이면 로고는 설정대로 그 폴더에 쓰인다(응답 `files` 에 절대 경로). **#8**: 백업 폴더가 초 단위라 같은 초에 두 번 만들면 앞 백업이 덮이던 것 — 밀리초 + 겹치면 `_2`, `_3` 순번.
- `studio/tests/smoke.js` 단계에 `shot: "<파일>"` — 그 단계 뒤 화면을 PNG 로 남긴다(사람이 보는 점검용). 임시 관리자로 마법사·공유 링크 대화상자·계정 공유 카드·보기 페이지를 헤드리스 Chrome 으로 점검해 이상 없음(계정·링크는 점검 뒤 삭제·회수).
- 시험 `template_wizard_test`(`palette` 단위 · API 로 생성 → 파일 3종 · `resolve_tokens` 색 일치 · `export_pptx --out` 의 `srgbClr` 에 primary · 엔진 이름·PNG 아님·없는 세트·이상한 이름 거부 · 금지 키 무시·경고 · 같은 이름 폴더 무시 · 전용 글꼴 → `fonts/`+`fontPresets` · 비관리자 권한 · 작업 공간 서버의 `/api/templates`·`/api/home`·`/api/preview` · 엔진 저장소 `git status` 불변), `run_all wizard`. 문서 `templates.md`(원칙 문구 — 작업 공간 템플릿은 extends+tokenOverrides 만)·`home.md`·`configuration.md`·`tests.md`.

## 0.22.25 - 2026-10-17 · 보기 전용 공유 링크

엔진 요청 #2(협업 세션 설계 메모 `docs/dev/share-link-design.md`). 로그인 없이 토큰 URL 하나로 **덱 1개를 보기만** 한다(외부 검토자·청중).

- **허브 주소 `/s/<토큰>/`**(`studio/share.py`·`server.py share_route`): `AUTH_FREE` 와 별도로 `authenticate` 전에 접두 분기. 토큰(`token_urlsafe(32)`, 파일에는 sha256 만) → 만료·회수 확인 → (비밀번호 링크면) 쿠키 `nexa_share`(무상태 HMAC, `Path=/s/<토큰>/`, 링크 만료와 세션 7일 중 짧은 쪽) → **허용 목록만** 그 작업 공간 서버로 중계(`proxy()` 재사용, `X-Nexa-User: share:<id>`·`X-Nexa-Role: viewer`): `view.html`·`render.js`·`i18n*`·`tokens.json`·`code_langs.json`·`fonts.css`·`/api/fontcss`·`/api/fontfile/*`·`/wsfonts/*`·그 덱의 `/api/deck/<덱>`(허브가 **`notes` 와 `hidden` 슬라이드를 걸러 낸다**, 보이는 장의 원래 번호는 `page`)·덱이 참조하는 그림(`src`)만. 그 밖 경로·모든 POST/PUT 은 403. 잘못된 토큰·만료·회수는 **같은 안내 페이지**(404/410 으로만 구분, 본문 같음). 로그·경로에는 토큰 대신 `/s/<id>`.
- **보기 페이지 `studio/view.html`**(새): 전체 화면 슬라이드 넘기기(← → · Home/End · 터치 밀기 · 왼쪽/오른쪽 클릭 · `#n`), 쪽 번호·전체 화면 단추, 노트·편집 UI 없음, `render.js` 재사용. 비밀번호 링크는 먼저 입력 화면. `fonts.css` 의 절대 경로(`/api/fontfile/`)를 링크 접두 아래로 바꿔 넣는다.
- **저장 `hub/share.json`**(사용자 설정 폴더, `filelock`): `{links: {<id>: {tokenHash, ws, wsId, deck, by, created, expires, pw: {hash, salt}|null, revoked, views, lastView}}}`. 비밀번호는 `auth.py` scrypt. 실패 잠금은 `auth._FAILS` 에 링크 id 키로 5회/15분(429). CLI `python3 studio/share.py list|revoke <id>`.
- **정책(전역 설정)**: 만들기는 로그인 사용자 누구나(`shareCreate: "any"`, `"admin"` 이면 관리자만), 회수는 만든 사람 또는 관리자, 관리자는 전체 목록. 만료 기본 7일·최대 `shareMaxDays`(기본 90), 영구 링크 없음.
- **UI**: Studio 내보내기 ▾ **공유 링크… (보기 전용)**(허브 경유로 열었을 때만, 명령 팔레트에도) - 만료 1/7/30일·직접, 비밀번호(선택), 만들기 → 주소 한 번만 표시·복사·열어 보기, 이 덱의 링크 목록·[회수]. `/account` 에 **공유 링크** 카드(내 것, 관리자는 전체·회수). 허브 API `GET /api/share?ws=&deck=` · `POST /api/share {action: "create", ws, deck, days?, password?}` · `POST /api/share/<id> {action: "revoke"}`. i18n ko/en.
- **접근 로그 이벤트** `share.create:<id>` `share.revoke:<id>` `share.view:<id>`(조회 수 +1) `share.auth:<id>` `share.auth.fail:<id>` `share.auth.locked:<id>` `share.denied:<id>:<expired|revoked|path|method|owner>` `share.denied:-:unknown|policy`. 토큰 원문은 어디에도 남지 않는다.
- `api_get_fontcss` 가 `X-Forwarded-Prefix` 를 읽어 `/wsfonts/` 앞에 접두를 붙인다 - `/w/<이름>/` 중계에서도 작업 공간 글꼴이 허브로 새지 않는다.
- **엔진 요청 #6(협업 세션 검토)**: 공유 토큰 원문이 허브 `server.log`(`log_message` → stderr, 정상 요청 줄 전부)와 접근 로그의 **이른 거부**(share_route 가 경로를 `/s/<id>` 로 바꾸기 전에 거절되는 잘못된 Host 400·hub-key 위조 403)에 남던 것 — `share.mask_path()` 로 두 곳 모두 `/s/-` 로 가린다. `share_test` 가 이른 거부 두 경우와 `server.log` 까지 grep 하고, 정리 단계에서 허브가 띄운 작업 공간 서버도 끝낸다.
- 문서 `auth.md`(공유 링크 절·설정·API·로그 이벤트) · `editor.md` · `server.md` · `server-admin.md` · `home.md`/`configuration.md`(설정 키) · `tests.md`. 시험 `share_test`.

## 0.22.24 - 2026-10-17 · 엔진 요청 검증 ④ - 전체 작업 공간 PPTX XML 회귀(`engine_regress.py`)

엔진 요청 #1(협업 세션 설계 메모 `docs/dev/engine-regress-design.md`). 엔진 변경이 **다른 작업 공간**을 깨는지 한 명령으로 본다.

- `studio/engine_regress.py [--base main] [--ws …] [--no-example] [--allow <덱>[:<장>]…] [--max-seconds 600] [--deck-seconds 120] [--json] [--keep]`: 사용자 설정 `settings.json` `recent` 의 작업 공간(+ 엔진 `example`)을 사용자 설정 폴더 `hub/engine/scratch/regress-<시각>/` 에 복사하고(out·.history·.studio·fonts·.git 제외, 밖을 가리키는 assetRoot·content·decks 는 사본 local 설정에 절대 경로), 기준 엔진(`git archive <base> studio` → `scratch/engine-<해시>/`, 재사용)과 지금 트리 엔진으로 덱마다 `export_pptx --out` 해 PPTX zip 의 모든 항목을 비교한다 — `docProps/core.xml`(시각) 제외, XML·rels 는 canonicalize, `presentation.xml` 구역 id 는 순번 치환, 미디어는 바이트. 차이는 **장별**(slideN·rels·notesSlideN)과 기타 부품으로 보고하고 첫 차이 줄을 보여 준다. 원본에는 쓰지 않고 사본은 끝나면 지운다.
- 판정: `--allow` 로 표시한 차이는 의도한 변경(expected). 종료 코드 0 동일/전부 의도 · 1 예상 밖 · 2 실패·시간 초과(조용히 통과하지 않는다). 이 PC(작업 공간 2 · 덱 2 · 12장) 6초.
- 규약: `engine_turn_prompt.md` 검증 단계 ④, `/nexa-slide-server`·`$nexa-slide-server`(엔진·작업 공간 명령 파일) 검증 목록에 추가 — 렌더·내보내기·레이아웃·템플릿을 건드렸으면 돌리고 결과 요약을 reply 에.
- 시험 `engine_regress_test`(엔진 복제본에서 변경 없음 0 · `lecture` 토큰 변경 → demo 7장 unexpected 1 · `--allow` · 깨진 덱 2 · 원본 mtime 불변 · 사본 정리). 문서 `tests.md`·`engine-request-design.md`.
- **최근 작업 오염 가드**(협업 세션 발견 - 시험 작업 공간 `Temp/nexa-slide-tests/…/docstruct…` 가 실제 `settings.json` recent 에 들어감): `paths.remember` 가 OS 임시 폴더 안의 작업 공간은 `NEXA_SLIDE_USER_DIR` 격리가 없으면 기록하지 않는다(격리된 시험은 그대로 기록). 원인은 시험 스크립트가 아니라 임시 작업 공간에서 격리 없이 띄운 서버·`init_workspace` 였다. 시험 `settings_guard_test`.
- **Codex 두 번째 턴 실패 고침**(사용자 지적 - 편집기에 "턴이 비정상 종료(코드 2)"): `codex exec resume` 뒤에 `--sandbox`·`-m`·`--json` 을 두면 "Usage: codex exec resume --json [SESSION_ID]" 로 거절된다 — exec 옵션을 **`resume` 앞에** 둔다(`codex exec [옵션] resume <thread_id> -`, 실측). 고친 뒤 "버전 0.5·작성자" 요청을 Codex 가 draft_deck → apply_patch → save_deck → content 반영 → done 으로 끝까지 처리함.
- **엔진 요청 #5(협업 세션 검토)**: ① Windows pyenv-win 의 `python` 래퍼(.bat)가 인자를 cmd 로 다시 해석해 여러 줄 `--body` 가 첫 줄에서 잘리고(`|| goto :error` 가 붙음) `< > | &` 가 리다이렉트가 되던 것 — `engine_request.py add --body-file <파일>|-`·`status --reply-file`, 잘린 값은 **거부**(안내), 턴 프롬프트·`CLAUDE.md` 에 주의. 그 리다이렉트로 저장소 루트에 생겨 791b652 에 섞여 들어간 빈 파일 `10.0` 삭제. ② `status <n> applied --applied-commit <해시>`(문서대로; 옛 `--commit` 도 같은 뜻), `server-admin.md` 9절. ③ `engine_regress.py` 의 기준 엔진 사본은 최근 3개만 남긴다. 시험 `engine_request_cli_test`.
## 0.22.23 - 2026-10-17 · 선·테두리 투명도 · 순서도 도형 4종

엔진 요청 #4 의 A·B(설계 메모 `docs/dev/small-items-2026-10-17.md`).

- **선·테두리 투명도**: 도형·상자·글 상자의 `stroke`, 선·화살표·곡선의 `color`, 표 셀 테두리(`borders`·셀 `bd`), 그림 액자 `frameColor` 에 `#RRGGBBAA`(끝 두 자리 = 불투명도) - 전에는 길이 7 이 아니면 **검정**이 됐다. 편집기는 `rgba()`(`render.strokeCss`), PPTX 는 `a:ln > a:solidFill > a:srgbClr > a:alpha`(`export_pptx.stroke_rgb`·`set_line_color`, 1 미만일 때만 - **불투명한 선의 XML 은 전과 바이트 동일**, example 덱 회귀 0). 채우기와 같은 규칙(`common.color_alpha` ↔ `render.colorAlpha`). 편집기 색 선택 상자는 단색 토큰만 - 투명도는 요소 JSON 으로("(직접)" 으로 보임).
- **순서도 도형 4종** `flowChartProcess`(프로세스) · `flowChartDecision`(판단) · `flowChartDocument`(문서) · `flowChartInputOutput`(데이터) - 도형 21 → 25종. 모양은 사각형·마름모·평행사변형과 비슷하지만 prstGeom 이 달라 PowerPoint 가 순서도 기호로 인식한다. 기하·글 영역은 ECMA-376 presetShapeDefinitions(문서 = 21600 격자, 밑변 (21600,17322)→(0,20172) 3차 곡선, 글 영역 높이 17322/21600 · 데이터 = 5×5 격자 평행사변형, 글 영역 w/5~4w/5). `render.js SHAPES`·`export_pptx.SHAPE_PRESETS`(`MSO_SHAPE.FLOWCHART_*`)·`common.shape_text_rect`·`import_pptx.PRST_TO_SHAPE`(왕복 이름 유지)·`studio.js SHAPE_SIZE`. 삽입 패널·속성 "도형 종류" 는 `shapeNames()` 로 자동. 편집기 이름은 "순서도: 프로세스" 식(다이어그램 "프로세스 (갈매기)"·메뉴 "문서" 와 구별, en "Flowchart: Process").
- 시험: `check_parity` 에 선 색 표본(알파 80 · 토큰 · 잘못된 값 · FF · 00 · 모르는 토큰)과 **모든 도형의 글 영역**(`render.shapeRect` ↔ `common.shape_text_rect`, 25종 × 4 크기) · `export_pptx --selftest` 에 테두리·선의 `a:ln` 안 `a:alpha`, 순서도 prst, 불투명 테두리에 alpha 없음 · `shape_menu.json` 21→25 · `editor_ui_test` 도형 목록. 문서 `deck-format.md`·`editor.md`·`pptx-feature-gap.md`(두 항목 완료)·`web-session-design.md`.

## 0.22.22 - 2026-10-17 · Codex 웹 세션 실동작 · Codex 스킬 $nexa-slide-session / $nexa-slide-server

사용자 요청("Codex 로 작업 폴더 세션·서버 작업 세션을 만들어 동작", "VS Code 의 `/nexa-slide-server`·`/nexa-slide-session` 처럼 Codex 에서도"). 작업 공간 `테스트1` 에서 Codex 웹 세션 턴을 끝까지 확인(Windows · codex-cli 0.163 · gpt-6-luna).

- **Codex 어댑터 결함 셋 고침**(`studio/agents/codex.py`): ① `turn_cmd()` 가 wsession 이 넘기는 `allow_web`·`add_dirs`·`new_session_id`·`name` 을 받지 않아 첫 턴이 `TypeError` 로 끝나던 것(`base.py` 서명도 맞춤) ② Windows 에서 chocolatey·npm 판 `codex.exe` 옆에 `codex-code-mode-host.exe` 가 없어 명령 실행이 전부 "fail closed" 되던 것 — `executable()` 이 host 가 있는 **데스크톱 앱 동봉 CLI**(`%LOCALAPPDATA%/OpenAI/Codex/bin/<해시>/codex.exe`)를 우선하고 probe 가 `codeModeHost`·안내를 준다 ③ `--ignore-user-config` 가 `[windows] sandbox = "elevated"` 까지 버려 기본 샌드박스가 `CreateProcess` 실패하던 것 — 사용자 `config.toml` 의 값을 읽어 `-c windows.sandbox=…` 로 넘긴다(없으면 elevated). `verified = True`, 기본 모델 목록 `gpt-6-luna`.
- **턴 프롬프트 `{shell}` 자리**(`turn_prompt.md`·`engine_turn_prompt.md` + `Agent.shell_note`): Claude 용 "다른 Bash 는 거절 · Edit 로 고친다" 문구를 Codex 가 그대로 믿고 "파일 도구가 없다"며 멈추던 것 — Codex 에는 "Read 는 셸 읽기, Edit 는 `apply_patch`, 작업 공간 안은 셸로 읽고 고쳐도 된다" 를 넣는다.
- **Codex 스킬**: 엔진 저장소 `.codex/skills/nexa-slide-server/SKILL.md`, 작업 공간에는 `init_workspace.ensure_codex_skills`(새 작업 공간·`update_launcher`, 저장소형이면 루트에도)가 `.codex/skills/nexa-slide-session/`·`nexa-slide-server/` 를 둔다 — Codex 대화창에 `$nexa-slide-session`/`$nexa-slide-server` 한 줄로 Claude 의 슬래시 명령과 같은 연결. Monitor 가 없으므로 **1회 대기 명령 반복**: `watch_requests --ttl 600`(요청 묶음을 내고 끝남 / `ttl`) · `watch_engine_requests --wait --ttl 600`(**새 `--wait`** — 요청이 생길 때까지 기다렸다가 한 건 내고 끝남 / `expired`). `.gitignore` 에 `.codex/*` + `!.codex/skills/`.
- 문서 `openai-codex.md`(Windows 주의·스킬·확인됨 표), `claude-session.md`. 시험 `codex_adapter_test`(설치 없이: 인자·실행 파일 고르기·windows.sandbox·`{shell}`) · `e3` 재확인. VS Code 작업 공간 설정 `.vscode/settings.json`(git 제외)에 pyenv 인터프리터 경로.

## 0.22.21 - 2026-10-16 · 노트 패널 재배치

- **노트 패널**(사용자 지적 - ✨ 칩과 입력 칸이 너무 붙어 있음): 위 줄은 **발표자 노트 · 글자 수**(왼쪽)와 **✨ 이 장 노트 쓰기 · ✨ 빈 노트 모두 쓰기 · 지우기**(오른쪽, 지우기는 노트가 있을 때만), 아래 입력 칸은 남은 높이를 다 쓰는 세로 배치. 아래 패널 기본 높이 98 → 132(최소 72, `LAYOUT_VER` 3 으로 저장된 높이 초기화). 입력 중 제목 옆 글자 수·탭 배지·지우기 표시를 같이 갱신. 안내 문구를 "이 슬라이드에서 말할 내용 - PPTX 노트·발표자 보기에 들어간다"로.
- 점검: 입력 → 저장 대기·PPTX 노트·발표자 보기·노트 페이지 PDF 경로, ✨ 칩 → 세션 요청(`quickRequest`) 확인. `ux7_test` 에 노트 단계.

## 0.22.20 - 2026-10-16 · 셀 편집 캐럿 위치 고침

- **셀 더블클릭 직후 캐럿이 여백 밖(셀 왼쪽 끝)에 붙던 문제**(사용자 지적 - 글을 치기 시작해야 제자리로 옴): 편집 상자를 flex 로 세로 가운데 맞추던 것을 블록으로 바꾸고 위 여백을 `(행 높이 − 줄 높이)/2`(셀 `valign` 위/아래면 그에 맞게)로 계산 - 빈 상자에서 Chrome 이 flex 컨테이너의 캐럿을 여백을 무시하고 그리는 동작을 피한다. 셀 `pad`·`align` 도 편집 상자에 반영. `ux7_test` 에 빈 셀 편집 단계.

## 0.22.19 - 2026-10-16 · 표 오른쪽 클릭 메뉴 · 띠 끌어 행/열 옮기기 · 덱 탭 메뉴 정리

- **표 오른쪽 클릭 메뉴**(사용자 요청): 표 안을 오른쪽 클릭하면 그 셀을 고르고(이미 고른 범위 안이면 범위 유지) 메뉴 앞에 셀 기준 항목 - **행 위/아래에 삽입 · 열 왼쪽/오른쪽에 삽입 · 행/열 삭제**(여러 줄이면 "행 n개 삭제") · **셀 병합/병합 풀기 · 셀 비우기 · 셀 서식 지우기**(덧씌우기·셀 객체 서식만 지우고 글은 유지) · **셀 글 편집 · 행/열/표 전체 선택 · ↕ 행 높이를 글에 맞춤**. 렌더 표·표 객체 모두.
- **띠 끌어 행/열 옮기기**: 이미 고른 열(행)의 띠(파란 표시, `grab` 커서)를 끌면 놓을 자리에 파란 선이 뜨고 놓으면 그 자리로 **순서가 바뀐다** - 렌더 표는 `rows`·`colW`/`rowH`·`colFont`·`align` 과 `cellFill`·`borders`·`merge` 좌표를 같이 옮기고, 표 객체는 `rows`/`cols`/`cells`. 되돌리기 가능(토스트에 안내). 고르지 않은 띠를 끌면 전과 같이 범위 선택.
- **덱 탭 오른쪽 클릭 메뉴**: "새 덱"을 맨 끝(구분자 뒤)으로.
- 시험: `ux7_test`(메뉴 항목·삽입 → 행/열 +1·띠 끌어 첫 열을 끝으로·Ctrl+Z).

## 0.22.18 - 2026-10-16 · 표 이동 손잡이·행/열 띠·경계 끌기·행 높이 맞춤·줄무늬 · 그림 톤 · 도형 광선/부드러운 가장자리

- **표 이동**(사용자 지적 - 표 안이 셀 선택이 되자 옮기기 어려움): PowerPoint 처럼 **바깥 점선 띠(10px)와 왼쪽 위 ✥ 손잡이**를 끌면 표가 움직이고, **Alt+끌기**도 이동. 표 안은 셀 선택(가장자리 여유 2px).
- **행/열 띠**: 표 위·왼쪽의 얇은 띠를 누르면 열·행 전체 선택(끌면 여러 줄, Shift 범위, Ctrl 더하기). **경계 끌기**: 안쪽 열·행 경계를 끌어 이웃 열 폭·행 높이를 바꾼다(표 크기는 그대로, `colW`·`rowH`/`cols[].w`·`rows[].h`). **↕ 글에 맞춤**(서식 줄·속성): 셀 글 양을 재서 행 높이를 다시 나누고 표 높이를 맞춘다.
- **줄무늬** `banding`(렌더 표)·`style.banding`(표 객체): 본문 둘째 행부터 한 줄 걸러 `bandFill`(기본 `surface-container`) - 두 렌더러·PPTX 같은 규칙.
- **그림 톤** `tone`: 흑백(`a:grayscl`)·흐리게(`a:blur`)·어둡게(`a:lum`)·세피아(`a:duotone`) - 편집기 CSS filter, 속성 "톤".
- **도형 광선·부드러운 가장자리**: rect·ellipse·pill·text·shape 에 `effect: glow|softEdge`(+`effectLevel`·`effectColor`) - 속성 "효과", PPTX `a:effectLst`.
- 시나리오 `ux6_test`.

## 0.22.17 - 2026-10-16 · 표 객체(table-obj) · 캔버스 셀 선택·셀 편집·셀 서식 · 렌더 표 ↔ 표 객체 상호 변환

`docs/dev/table-model-design.md` 를 사용자 방향(렌더 표는 유지하고 표 객체를 따로 두되 서로 변환)으로 구현. 편집기 시나리오 `ux5_test`, 시험 `tableobj_test`, `check_parity` 에 표 객체·변환 왕복 예제.

- **표 객체** 요소 `table-obj`: 표 → 행(`h`·`header`·행 기본 서식) → 셀(`{v, fill, color, bold, italic, align, valign, font, size, pad, bd, span}` 또는 문자열)의 중첩 구조, 열 `cols[{w, font, align}]`, 표 기본 `style{headFill, headColor, rule, gridLines, size, font, color, header}`. 우선순위 셀 > 행 > 열 > style. 두 렌더러(`common.table_obj_grid` ↔ `render.tableObjGrid`)가 같은 격자로 풀고, PPTX 는 셀마다 크기·세로 정렬·여백·기울임·채움·테두리·병합(`gridSpan`)을 쓴다. ＋ 추가 "표 객체" 타일.
- **상호 변환**: 렌더 표 → 표 객체(`table_to_obj`/`tableToObj` - 글·열 폭·열 글꼴·정렬·행 높이·머리·셀 채움·테두리·병합 그대로), 표 객체 → 렌더 표(`obj_to_table`/`objToTable` - 셀·행 단위 글자 서식은 버리고 버린 목록을 안내). 서식 줄 "⇄ 객체/렌더", 속성 탭 단추, 오른쪽 클릭 메뉴. 렌더 표에서 셀 글자 서식(색·굵게·크기·세로·기울임)을 넣으면 **자동으로 표 객체로 바뀐다**(채움·테두리·병합은 렌더 표의 덧씌우기로 그대로).
- **캔버스 셀 선택**(렌더 표·표 객체 공통): 고른 표 안을 누르면 셀, 끌면 범위, Shift+클릭 범위, Ctrl+클릭 더하기/빼기(가장자리 6px 는 표 이동). 방향키로 셀 커서(Shift = 범위), Tab/Shift+Tab 옆 셀(마지막이면 행 추가), Delete 비우기, Enter/F2·두 번 클릭 = **그 셀만 편집**(Tab 으로 다음 셀 계속), Esc 셀 선택 해제. 셀 서식 줄: 채우기·글자색·굵게·기울임·가로 3·세로·크기·테두리(변 고르기·굵은 위 선·지우기)·병합/풀기·고른 셀 기준 행/열 삽입·삭제. 속성 탭에 고른 셀 안내.
- 표 속성 공통: 행·열 삽입·삭제가 렌더 표의 덧씌우기(cellFill·borders·merge) 좌표를 같이 옮긴다. 찾기/바꾸기·유형 바꾸기(내용 옮김)·서식 복사가 표 객체도 다룬다. `check_layout` 는 표 객체의 가장 작은 셀 크기로 최소 글자 검사.

## 문서 - 2026-10-16 · 표 셀 선택·중첩 모델 검토

- `docs/dev/table-model-design.md`: 캔버스 셀 선택(클릭·끌기·Shift/Ctrl·행/열 띠·셀 단위 편집·탭 복사/붙여넣기)과 PowerPoint 식 표 → 행 → 셀 중첩 모델(간결형 `string[][]` 과 상호 변환, 우선순위 셀 > 행 > 열 > 표) 설계·단계·비용(P1 M~L · P2 L · P3 M, 합계 4~6일)·위험 - 사용자 결정 대기.

## 0.22.16 - 2026-10-16 · 덱 탭(긴 제목 말줄임·끌어서 이동·☰ 덱 목록·새 덱 메뉴) · 메뉴 줄임표 제거

- **덱 탭**: 긴 제목은 앞에서부터 20em(한글 약 20자·영문 약 40자)까지 보이고 끝은 …(제목 전체는 툴팁). 탭 줄은 스크롤바 없이 **끌어서**·휠·‹ › 화살표(넘칠 때만 보임)로 좌우 이동하고, 덱을 바꾸면 그 탭이 보이게 맞춘다. 맨 앞 **☰ 덱 목록** 단추 - 드롭다운(★ 시작 덱·✓ 지금 덱·장 수)에서 골라 이동, 맨 아래 "새 덱". 덱 탭 오른쪽 클릭 메뉴에 **새 덱** 복원.
- **메뉴 줄임표 제거**(사용자 지시): 제목 바꾸기·복제·덱 삭제(휴지통)·유형 바꾸기·아래에 새 슬라이드·다른 덱에서 장 가져오기·차트 데이터 표로 편집·턴 로그·웹 세션 시작·모델 바꾸기·글꼴 설정 보기·수정·그림 파일·다이어그램 코드·▦ 표로 편집·그림 바꾸기·다이어그램 코드 수정·직접 입력(시작 페이지 포함). 관례상 "…"은 "눌러도 바로 실행되지 않고 창·입력이 더 열린다"는 표시였는데, 이 편집기는 모든 창이 Esc 로 닫히고 되돌릴 수 있어 표시를 뺐다. 영어 사전 키도 같이 갱신. 시나리오 `ux4_test`.

## 0.22.15 - 2026-10-16 · 내용 유지 유형 전환 · 입력 중 넘침 경고 · 섹션 접기 · 차트 데이터 표 · 자동 정리 · UI 다듬기

`docs/dev/feature-comparison.md` 의 M 묶음. 편집기 시나리오 `ux3_test`.

- **유형 바꾸기**가 내용을 옮긴다(`carryContent`): 같은 역할의 글(제목·부제·라벨·각주), 첫 글머리·표·차트·코드·그림(로고 제외), 글머리가 없는 유형이면 본문 글자 상자로, 표만 있던 장을 글머리 유형으로 바꾸면 행을 항목으로. 섹션·숨김도 유지. 안내 토스트에 옮긴 것을 적는다.
- **입력 중 넘침 경고**: 글자 편집 중 상자 높이보다 글이 길어지면 상자 아래에 "넘침 예상 +Npx"(차단하지 않음).
- **섹션 접기**: 왼쪽 레일에 구분 머리(슬라이드 `section` 또는 장 표지 레이아웃) - 누르면 그 구분의 장을 접고(장 수 표시) 다시 누르면 펼침(브라우저 기억, 덱별).
- **차트 데이터 표**: 차트 속성 "▦ 표로 편집…" - 범주 × 계열 격자에서 셀 편집, 행·열 추가/삭제, 적용(데이터 모델은 그대로). 팔레트 "차트 데이터 표로 편집…".
- **⚒ 자동 정리**(검사 탭·팔레트): AI 없이 - 슬라이드 밖 요소를 안으로, 글자 높이·폭이 넘치는 상자를 자리가 있는 만큼 늘린다. 저장·재검사 뒤 적용, Ctrl+Z 되돌림.
- UI 다듬기(캡처 점검): 속성 라벨 줄바꿈 없이(이 장 글꼴·덱 글꼴·섹션·대체 글), 글자 절의 긴 표기 안내는 ⓘ 툴팁으로, 삽입 타일 라벨 두 줄, 차트 이름 짧게(세로 100%·누적 가로·콤보 막대+선), 내보내기 메뉴 구분선, 오른쪽 클릭 "서식 적용"은 복사한 서식이 있을 때만, Ctrl+H 는 입력 칸에서도.

## 0.22.14 - 2026-10-16 · 편집 편의 묶음 - 찾기/바꾸기 · 서식 복사 · 다른 덱에서 장 가져오기 · 유인물·노트 PDF · 대체 텍스트·대비 검사 · 발표 펜·레이저 · 노트 칩

`docs/dev/feature-comparison.md` 의 S 묶음(사용자 "구현 가능한 기능은 바로 진행" 지시). 편집기 시나리오 `ux2_test`, 시험 `uxpack_test`.

- **찾기/바꾸기** `Ctrl+H`(팔레트 "찾기/바꾸기"): 덱 전체의 글·글머리(하위 포함)·표 셀·실행계획 표·차트 제목/범주/계열·묶음 안 요소·노트. 찾기는 공용 NexaSearch(퍼지, Aa/ab/.* 토글), 바꾸기는 글자 그대로(또는 정규식). 결과를 누르면 그 장·요소로, "이것만"/"모두 바꾸기"(Ctrl+Z 되돌림).
- **서식 복사** 🖌(서식 줄·오른쪽 클릭·`Ctrl+Shift+C`/`V`): 요소 종류별 서식 키(글자류 크기·굵게·색·글꼴·정렬·채우기·테두리·모서리·그림자…, 선 색·두께·점선·화살, 표 머리·격자, 그림 효과…)를 복사해 누른 요소에 적용, 🖌 두 번 클릭 = 여러 요소에 계속. **기본 서식**: 오른쪽 클릭 "이 서식을 새 ○○ 요소의 기본으로" → 이후 ＋ 추가 때 적용(브라우저 기억).
- **다른 덱에서 장 가져오기…**(썸네일 메뉴·팔레트): 덱 고르기 → 장 체크 → 지금 장 다음에(슬라이드 id 새로, 숨김 해제).
- **표·차트 데이터 칸**: Excel 에서 붙여 넣은 탭 구분 줄도 칸으로 읽는다.
- **그림 대체 텍스트** `alt`(속성) → 편집기 `<img alt>`·PPTX `descr`(없으면 빈 값). **검사 규칙** `t6.contrast.low`(글자색 ↔ 채우기/슬라이드 배경 대비 < 3:1, WARNING)·`t7.alt.missing`(INFO - 목록에만, 건수·고치기 요청에서 제외).
- **유인물·노트 PDF**: 내보내기 ▾ "유인물 PDF - 쪽당 3장 + 메모 줄 / 6장", "노트 페이지 PDF"(`print.html?layout=h3|h6|notes`, A4 세로, Chrome 으로만, 파일 꼬리 `-handout3`·`-handout6`·`-notes`).
- **발표 중** `Ctrl+P` 펜(장 넘기면 지움) · `Ctrl+L` 레이저 · `E` 지우기. 글 편집·노트·메모에 브라우저 맞춤법 검사 켬.
- **AI 세션 칩**: 글자 빠른 칩에 "비즈니스 어투로·영어로 번역·다른 표현 2안", 글머리에 "더 짧게·비즈니스 어투로"; 노트 탭에 "✨ 이 장 노트 쓰기 / 빈 노트 모두 쓰기"(본문 불변). 레이아웃 고치기 요청은 보낼 때 검사 건수를 적고 완료 뒤 "검사 n → m건" 배지.

## 문서 - 2026-10-16 · 다른 PPT 제작 도구·MS Office 대비 추가 구현 후보

- `docs/dev/feature-comparison.md`: Gamma·Canva·Beautiful.ai·Pitch·Genspark·Manus·Google/Figma Slides 와 PowerPoint 저작 기능 기준으로 nexa-slide 에 없는 기능을 범주별 표(현재·추가 구현·크기·권장)로 정리 - 적용 대상 판단용. 기존 조사(`docs/research/diagram-table-editing-survey.md`)의 15개 후보와 `pptx-feature-gap.md` 를 잇는다.

## 0.22.13 - 2026-10-16 · 차트 - 누적 가로·100% 누적·콤보(보조 축)·축 제목·숫자 형식

PowerPoint 차트와 호환되는 수준으로(모두 네이티브 `c:chart`, PowerPoint 에서 편집 가능), 데이터 입력은 기존 `범주 | 계열…` 표 그대로(사용자 지시).

- 종류 추가: `stackedBar`(누적 가로) · `stackedColumn100`·`stackedBar100`(100% 누적 — 축 0~100%, 값 표시는 원래 값) · `combo`(막대 + 선: `lineSeries` 로 선 계열 지정(이름·번호, 기본 마지막), `secondaryAxis` 면 선은 오른쪽 보조 축 — PPTX 는 `c:barChart` + `c:lineChart`, 보조 축은 둘째 `c:valAx`(crosses max), 데이터는 같은 내장 워크북). 편집기 ＋ 추가 → 차트… 11종, 서식 줄 종류 상자, 속성 "선 계열"·"보조 축".
- 축 제목 `axisTitle`(값)·`catTitle`(범주)·`axisTitle2`(보조) · 숫자 형식 `numFmt`·`numFmt2`(Excel 식 `#,##0` `0.0` `0%` `#,##0"억"` — 편집기 `chartFmt`, PPTX `formatCode`, 눈금과 값 표시 모두) · `axisMax2`.
- 주 값 축 선택 수정: python-pptx `value_axis` 는 값 축이 둘이면 둘째를 고르므로 첫 `c:valAx` 를 직접 쓴다. 시험 `chart_test`(PPTX XML: barDir·grouping·lineChart·둘째 valAx·축 제목·formatCode, render.js: 가로 누적·100%·콤보 선·보조 축 눈금·축 제목 회전).

## 0.22.12 - 2026-10-16 · 표 셀별 채움·테두리·격자

- 표 `cellFill`(셀·행·열 바탕색) · `borders`(셀·행·열의 변별 선 - 색·두께) · `gridLines`(모든 칸 격자) - `common.table_cell_styles` ↔ `render.tableCellStyles`(`check_parity` 표 예제 2개 추가), PPTX 셀 채움·`a:lnT/B/L/R`. 편집기 표 속성에 "셀 채움"·"셀 테두리"(`행,열,…; …`, `*` = 줄 전체)·"격자" 칸. 상태 표·합계 행(위 굵은 선)·열 구분선용. `docstruct_test` 에 표 확인 추가.
- 정리: `common.table_merges`·`render.tableMerges` 가 세 번 정의돼 있던 것을 하나로.

## 0.22.11 - 2026-10-16 · 글 표기 4종 · 숨김 슬라이드·구분(섹션)·문서 속성 · 테두리 점선·액자 색 · SVG 그림 PPTX

PowerPoint 미구현 기능 목록(`docs/dev/pptx-feature-gap.md`)의 "후보" 중 글 표기·문서 구조·도형·그림 묶음(사용자 "진행" 지시). 편집기(`render.js`)·PPTX(`common.py`·`export_pptx.py`) 같은 규칙, `runs_test`·`check_parity`·새 시험 `docstruct_test`.

- **인라인 표기**(text·pill·rect·ellipse·shape·표 셀·글머리): `~~취소선~~`(PPTX `strike`), `^{위첨자}`·`_{아래첨자}`(글자 65%, `baseline` ±), `[[bg:토큰|형광펜]]`(글자 배경 = run 강조색 `a:highlight`), `[[link:https://…|글]]`·`[[link:#3|글]]`·`[[link:#s07|글]]`(글자 단위 링크 - 밑줄, 글자색 유지 `hlinkClr`(Office 2019+), 발표 화면에서 누르면 이동). 겹쳐 쓸 수 있다. 속성 탭 힌트·사전 갱신.
- **숨김 슬라이드** `hidden`: 속성 탭(슬라이드) 스위치, 썸네일 배지, 발표·인쇄·PDF 건너뜀(`pStep`), PPTX `show="0"`. **구분(섹션)** `section`: 속성 탭 입력, 장 표지(`chapter`) 레이아웃은 제목으로 자동 → PPTX `p14:sectionLst`. **문서 속성**: 제목 = 덱 제목, 작성자 = 작업 공간 `author`(없으면 `brand.name`).
- **도형 테두리 점선·파선** `strokeDash`(rect·ellipse·pill·text·shape; 속성 "테두리 선" 두께·실선/파선/점선) - 편집기는 SVG 점선, PPTX `prstDash`. **액자 색·두께** `frameColor`·`frameWidth`(그림 `frame` 효과, 속성에 테두리 색·px).
- **SVG 그림 내보내기**: 지금까지 `add_picture` 가 SVG 를 읽지 못해 실패했다(결함) → PowerPoint 2016+ `asvg:svgBlip` 으로 넣고 대체 PNG(옆 같은 이름 `.png`, 없으면 1×1 투명).
- 표·차트는 묶기(Ctrl+G) 대상에서 막고 안내한다(PPTX 묶음에 넣지 못해 조용히 빠지던 것).

## 0.22.10 - 2026-10-16 · 시작용 내용 24종 영어 번역 · 슬라이드 유형 `when` 영어 · PPTX 미구현 기능 목록

- **시작용 내용 번역본**: `studio/i18n/content.en.starters1~3.json`(시작용 내용 24종의 글 1,251개 - 보고·제안·RFP·회고·온보딩·강의 교안 등). `content_i18n.load_map` 이 `content.<lang>.json` 과 `content.<lang>.*.json` 을 합쳐 쓰므로 `init_workspace --starter … --lang en` 과 시작 페이지 미리 보기·**새로 만들기**(영어 표시일 때 `lang` → `--lang en`)가 번역본 폴더(`content.en/`) 없이도 사전으로 번역해 복사한다(번역본 폴더가 있으면 그것이 우선). 시험 `content_i18n_test` 에 "26개 파일 한글 없음"·`init_workspace --lang en` 확인 추가.
- 슬라이드 유형 43개에 `i18n.en.when`(언제 쓰는지) 추가 - 검토 페이지·`I18N.pick(type, "when")`.
- `docs/dev/pptx-feature-gap.md`: PowerPoint 에서 동작하지만 엔진(편집기·PPTX 내보내기)에 아직 없는 기능 목록 - 적용 대상 판단용(2026-10-16 코드 조사).
- 진행 현황: 정리·보관 창(🧹) 운영 작업 공간 확인, 그림 프레임 효과(#11) 사용자 PowerPoint 확인.

## 0.22.9 - 2026-10-16 · 견본 내용 영어화(빌드 단계) · 튜토리얼 새 기능 안내

- **견본 내용 언어**: `studio/i18n/content.en.json`(레이아웃 견본·슬라이드 유형 예시·레이아웃이 넣는 자리 글 약 330개) + `content_i18n.tr`. 편집기 슬라이드 추가 창(`/api/slidetypes?lang=`)·시작 페이지 미리 보기(`/api/preview?lang=`, 레이아웃 견본)·`nexa.py layout_samples --lang en` 이 영어 견본을 보인다. 시작용 내용은 `starters/<이름>/content.<lang>/` 가 있을 때만(`init_workspace --lang`) - 번역본은 아직 없어 한국어 그대로(알려진 한계).
- 튜토리얼에 "최근 추가된 기능" 카드(요청 기록 창·엔진 요청 배지·덱 복제·시작 덱·그림 효과·정리·보관·표시 언어)와 서식 줄·내보내기 설명 갱신.
- 시험 `content_i18n_test.py`(run_all `content_i18n`). 설계 `docs/dev/i18n.md` 3절.

## 0.22.8 - 2026-10-16 · 데이터 라벨 i18n 필드(`I18N.pick`) · 시험 실행기 Chrome 포트·종료 보강

- 템플릿(`templates/*/template.json`)·시작용 내용(`starters/*/starter.json`)·슬라이드 유형(`studio/slide_types.json` 묶음·유형)에 **`i18n: {en: {label, description|desc|purpose}}`** 를 넣었다(영어 사전에서 옮김). 서버 목록(`list_templates`·`hub.templates/starters`·`/api/slidetypes`)이 `i18n` 을 그대로 주고, 화면은 **`I18N.pick(obj, "label")`**(언어 파일의 값 → 없으면 원문을 사전으로)로 고른다 - 시작 페이지 템플릿·시작용 내용 카드·선택 상자·미리 보기, 편집기 슬라이드 추가 창·⋯ 메뉴. 데이터를 고칠 때 그 파일의 `i18n` 만 같이 고치면 된다(`docs/dev/i18n.md` 2절). 유형의 `when` 은 화면에 쓰지 않아 비워 둠.
- `smoke.js`: 실행마다 다른 Chrome 디버그 포트(앞선 실행의 창에 붙던 것), Windows 에서 Chrome 프로세스 트리 종료.

## 0.22.7 - 2026-10-16 · 엔진 요청 ↔ 원 요청 연결 · 적용 뒤 자동 재개

- 세션이 엔진 요청으로 넘긴 원 요청(작업 공간 requests.json)에 `engineRequest: N` 이 기록되고 편집기 카드에 **엔진 요청 #N** 배지(중계면 `/engine?q=#N` 링크)가 보인다(`engine_request add --request --deck` → `engine_requests.link_origin`).
- 큐 상태가 바뀌면 원 요청에 `engineNote` 로 알린다 - done(처리됨, 적용되면 다시 처리) · rejected(거절). **applied(적용됨)** 가 되면 원 요청 `status` 를 `open` 으로 되돌려 작업 공간 세션이 이어서 처리한다(`engine_requests.resume_origin`, CLI·허브 API 공통). 작업 공간 서버 `update` 에 `engineRequest`·`engineNote` 허용.
- 시험 `engine_link_test.py`(run_all `englink`). 설계 `docs/dev/engine-request-design.md` 12.2.

## 0.22.6 - 2026-10-16 · 그림 많은 덱 - lazy 로딩·실패 재시도·재검증 캐시

- **문제**: 그림이 많은 덱에서 썸네일(모든 장)과 캔버스가 바뀔 때마다 그림 수십 장을 한꺼번에 다시 내려받아(서버가 모든 파일을 `no-store` 로 주고, 다시 그릴 때 요청이 끊김 `ERR_ABORTED`) 일부가 깨진 그림으로 남았다.
- **수정** ① 그림은 보일 때 읽는다(`<img loading="lazy" decoding="async">`, `render.js` - 인쇄·캡처·발표자 보기는 `Render.setLazy(false)` 로 바로 다 읽음). ② 읽기 실패는 0.5·1.5·4초 뒤 캐시를 우회해 3번까지 다시 시도(`studio.js` 그림 error 위임 처리). ③ 서버가 그림·글꼴·산출물에 `ETag`·`Last-Modified`·`Cache-Control: private, max-age=0, must-revalidate` 를 주고 `If-None-Match` 면 304 - 엔진 화면 파일(HTML·JS·토큰)은 전처럼 `no-store`.
- 시험: 편집기 시나리오 `imgload_test.json`(12장×6 그림 덱 - 캔버스·썸네일 72장 깨짐 0, 틀린 src 재시도 복구), `deck_test` 에 304 재검증.
- `smoke.js`: 시나리오의 `ignoreErrors`(정규식)로 일부러 내는 콘솔 오류를 뺄 수 있다.

## 0.22.5 - 2026-10-16 · 내보내기 파일 이름 = 덱 제목

- PPTX·글꼴 포함 PPTX·PDF 를 **덱 제목** 이름으로 받는다(예: `가정형호스피스 사례관리.pptx`, 글꼴 포함은 `… - 글꼴 포함.pptx`). 파일 이름에 못 쓰는 글자(`\ / : * ? " < > |`)는 공백으로. 저장 자체는 전처럼 `out/<id>.pptx` 라 렌더·비교·글꼴 도구는 그대로 - `/api/export` 응답의 `name`, 편집기 ⬇ 링크의 `download`, 그리고 `/out/<id>.pptx|.pdf` 를 직접 열 때도 `Content-Disposition` 으로 같은 이름(`server.export_name`·`studio.js exportName`).
- 시험 `deck_test` 에 export 이름·헤더 확인.

## 0.22.4 - 2026-10-16 · 인라인 강조 겹치기(엔진 요청 #12)

- `**굵게**`·`==강조==`·`[[토큰|색]]`·`__밑줄__`·`*기울임*` 을 **겹쳐** 쓸 수 있다 — `[[s1|**굵은 색 글자**]]`, `**[[s1|색]]**` 처럼 안쪽 표기를 다시 풀어 바깥 스타일과 합친다(`render.js runs`·`common.runs` 재귀, 같은 규칙). 전에는 안쪽 기호가 글자로 남았다.
- 시험 `runs_test.py`(run_all `runs`): 겹친 표기 8가지를 Python·render.js 양쪽에서 같은 결과로. 문서 `deck-format.md`.

## 0.22.3 - 2026-10-16 · 그림 프레임 효과(엔진 요청 #11)

- 그림(`image`) 요소에 **프레임 효과** `effect`(`softEdge` 부드러운 가장자리 · `round` 둥근 모서리 · `circle` 원형 · `frame` 흰 테두리+그림자 · `glow` 빛) 와 `effectLevel`(1~3, 기본 2), `effectColor`(glow 색, 기본 primary). 원본 파일은 바꾸지 않고 속성으로만 적용된다. 편집기(`render.js effectCss`: mask·border-radius·border·box-shadow)와 PPTX(`export_pptx.apply_effect`: `a:softEdge`·`a:glow`·`prstGeom roundRect/ellipse`·`a:ln`+그림자)가 같은 수치(`EFFECT_PX`).
- 속성 탭 "효과" 선택 상자 + 수준 세그, 서식 줄의 그림 효과 선택 상자. 시험 `effect_test.py`(run_all `effect`)·`ftb_test` 단계. 문서 `deck-format.md`·`editor.md`(오래된 "회전·그림자·투명도 미지원" 한계 문구도 고침).

## 0.22.2 - 2026-10-16 · PPT 줄 배치 보정을 글꼴 메트릭으로 자동 계산(엔진 요청 #10)

- **문제**: 편집기의 세로 보정 `pptTextShift` 가 맑은 고딕·Consolas 에서 잰 상수였고 `measuredFor` 가 맞을 때만 적용돼, 기본 세트(Pretendard)·KoPub 등 다른 글꼴에서는 보정이 전혀 없었다 — 타원·상자의 글이 PowerPoint 보다 줄 높이 1.0 에서 2~4px 위, 1.6 에서 4~8px 아래로 어긋남(가정형호스피스 로마자 원, KoPub Bold 28px lineHeight 1).
- **수정**: `common.ppt_text_shift` 가 역할별 글꼴 파일(`measure.regular`, 작업 공간 `fonts/`·설치 폴더)의 세로 메트릭 C = (winAscent+winDescent)/unitsPerEm 을 읽어 `[0.355, −0.362×C]` 를 `fonts.pptTextShift` 와 각 `fontPresets[*].pptTextShift` 에 넣고, `render.js shift()` 가 역할(body·heading·mono)별로 쓴다. 상수는 Pretendard·KoPub돋움체 Medium/Bold·JetBrains Mono 를 PowerPoint 렌더와 대조해 맞춤(잔차 ±1px, 크기 16~44·줄 높이 1.0~1.6·pad 유무·타원/상자). 글꼴 파일이 없으면 C=1.2 로 계산. 옛 측정 상수(`tokens.json pptTextShift`)는 뺐다.
- 벤치 `studio/tests/shift_bench.py`(PowerPoint 필요, 수동). 문서 `editor.md`·`configuration.md`·`operation.md`·`templates.md`·`dev/tests.md`.

## 0.22.1 - 2026-10-15 · 덱 탭 제목 표시 · 덱 복제 · 짧은 해시 id · 시작 덱

- 덱 탭이 **제목**으로 보인다(시작 덱은 ★). 덱 id 는 엔진이 만드는 **짧은 해시 8자**(`deck_admin.new_id`) - 툴팁·메뉴 머리에 표시만. ＋ 는 제목만 묻는다. 오른쪽 클릭 메뉴는 제목 바꾸기 · **복제…**(`deck_admin.copy` - 새 id, content 도 복사) · **시작 덱으로/해제**(`nexa-slide.json` `startDeck`, 편집기가 주소에 덱이 없을 때 처음 여는 덱) · 삭제. "덱 이름(id) 바꾸기"·"새 덱…" 항목은 뺐다(rename 은 CLI 에만).
- API `POST /api/decks` 에 `copy`·`start`, `create` 는 id 생략 가능, `GET /api/decks` 에 `start`. CLI `nexa.py deck create [<id>] | copy <id> | start [<id>]`, `list` 에 ★.
- 시험 `deck_test.py`(run_all `deck`) · 편집기 시나리오 `deck_test.json`. 문서 `docs/editor.md` 덱 관리.
- 시험 실행기 `smoke.js`: 단계가 **글(문자열)을 돌려주면 실패**로 친다(`dump` 단계만 결과 글). 그동안 글을 돌려주고도 통과로 찍히던 숨은 실패 3건을 고침 - `shape_menu` 실행 취소 6번, `group_test` 배지 높이(단추는 숨겨져 0), `ux_test` 삽입 패널 6묶음(아이콘 묶음 추가 이후).
- `smoke_run.py` 의 덱 단계를 새 방식(제목만 묻기·해시 id·복제)으로 고치고, 결과 글을 보여 주는 두 단계는 `dump` 로 표시.

## 0.22.0 - 2026-10-15 · 작업 공간 관리 - 정리(임시·산출물·끊어진 그림·고아 첨부·세션 로그)·압축 보관

- **`studio/tidy.py`**: `scan`(범주별 보고 - output 산출물·attach 고아 첨부·log 세션 로그·image 참조 없는 그림(백업·휴지통 참조는 `kept` 표시)·backup 백업·휴지통), `clean`(지우지 않고 `out/.tidy/<시각>/` 로 옮김, mermaid `.mmd` 는 `.png` 와 짝), `restore`, `purge`, `archive`(zip - 기본 제외 `out/`(첨부 제외)·`.history`·`.trash`·`.env`·`nexa-slide.local.json`·`.git`, `--all`). CLI `nexa.py tidy|archive`(실행기 안내에 추가).
- 작업 공간 서버 **`GET/POST /api/tidy`**(허브 관리자 중계 또는 로컬 직접 접속) · 시작 페이지 카드 **🧹 정리·보관 창**(범주 체크·목록·[고른 범주 정리]·[비우기]·[zip 으로 보관]).
- 원인 쪽: 요청 `discard`·`update` 가 첨부 파일을 지우고, 엔진 요청 `remove` 가 `attach/<id>/` 를 지운다. 허브 `GET/POST /api/engine/tidy`(관리자) - 큐에 없는 요청의 첨부·하루 넘은 `_new/` 파일.
- 시험 `studio/tests/tidy_test.py`(run_all `tidy`). 문서 `docs/home.md` "작업 공간 관리", `docs/dev/tests.md`.
- 시험 기반: `smoke.js` 가 페이지 이동 뒤 문서·편집기 슬라이드가 그려질 때까지 기다린다(묶음 실행에서 `tbl_test` 가 가끔 너무 일찍 돌던 것) · `smoke_run.py` 단독 실행 시 `tempfile` 누락 수정 · 엔진 갱신 표식(`ENGINE_UI`)에 언어 파일(`en.js`·`en.pages.js`·`en.review.js`) 포함.

## 0.21.42 - 2026-10-15 · 다국어 체계 - 언어 파일 분리(`studio/i18n/en.js`) · 검사·스캔 도구 · 설계 문서

- **사전·패턴을 `studio/i18n/en.js` 로 분리** — 글만 있는 언어 파일(`window.NEXA_LOCALES.en = { name, dict, patterns }`). 엔진 `i18n.js` 는 어느 언어든 `NEXA_LOCALES` 에서 읽고(`langs()`·`options()` 가 파일에서 자동), 새 언어 = 파일 하나. 같은 언어를 영역별 여러 파일로 나눌 수 있다(예: `en.review.js` - 협업 세션 영역). 모든 페이지(편집기·시작·서버 작업·계정·로그인·글꼴·발표자·인쇄·슬라이드·**템플릿/슬라이드 유형 검토**)에 언어 파일 → 엔진 순서로 태그.
- 검사 `studio/tests/i18n_check.js`(언어 파일 문법·중복 키·대표 문구 번역, 실패 시 종료 코드 1) · 런타임 스캔 `studio/tests/i18n_scan.py [editor|home]`(편집기 5667·격리 허브 5798 을 영어로 띄워 탭·메뉴·창 상태마다 남은 한글을 모음, 검토 페이지 포함).
- 설계 `docs/dev/i18n.md`: 층 구조(엔진·언어 파일·페이지·검사), 키 규칙, 데이터 라벨(`i18n` 필드 + `I18N.pick`) 다음 단계, 슬라이드 안 글(견본 내용) 현지화는 빌드 단계 `--lang`(언어별 내용 파일) 설계, 협업 세션과의 영역 분담.
- 시험 `tbl_test` 첫 단계가 속성 탭·요소 목록이 뜰 때까지 기다린다(다른 시나리오 뒤에 돌 때 가끔 실패하던 것).

## 0.21.41 - 2026-10-15 · 다국어 보강(런타임 스캔) · 설정·새로 만들기·미리보기 UI 손질

- **영어 표시 보강 332개 키 + 패턴 40여 개** — 편집기(서식 줄 종류별 툴팁·속성·메뉴·삽입 패널 아이콘 이름·단축키 도움말 조각·슬라이드 추가 창의 유형 묶음·이름·설명·글꼴 페이지)와 시작 페이지(설정 창 문서 폴더·기본·환경변수·git 경고·에이전트 상태, 설치 안내 창, 세션 시작 창 한도·기본 모델, 서버 작업 카드 ⋯ 메뉴, 계정, 서버 작업 목록). 검사 방법: 편집기·허브를 영어(`?lang=en`)로 띄워 여러 화면 상태에서 한글이 남은 텍스트 노드·title·placeholder 를 모으는 런타임 스캔(개발 메모 `docs/dev/i18n.md`).
- 새로 만들기: 제목이 비었을 때 명령·경로의 자리 글이 표시 언어를 따른다(`plan` 의 `defaultTitle`, 영어 = Title). 작업 공간 폴더 입력칸 폭 고정(영어에서 글이 길어져 칸이 사라지던 것) · 예시 문구의 "면" 이 "Face" 로 번역되던 것(`ppt → <폴더>/ppt`) · 쉘 토글 이름 "Bash".
- 설정 창: 숫자 칸 라벨 한 줄(Concurrent sessions 줄바꿈으로 깨지던 것)·칸 사이 세로 간격.
- 미리 보기 창: **내용 → 템플릿 순서**로 바꾸고 "내용을 바꾸면 어울리는 템플릿으로 자동으로 바뀐다(템플릿을 바꿔도 내용은 그대로)" 안내 - 새로 만들기 폼의 내용 선택에도 같은 안내. 바닥줄(n장 · 안내) 번역.
- 서식 줄: 그림 투명도 칸 폭(100 이 잘리던 것). 썸네일 배지 높이 고정(변경 배지가 두껍게 보이던 것)·"변경1" 로 숫자 붙여 쓰기·영어 "Changes 1".
- 알려진 한계: 미리 보기·레이아웃 견본·시작용 내용의 **슬라이드 안 글(견본 내용)** 은 한국어 데이터라 영어로 바뀌지 않는다 - 내용 현지화 설계는 `docs/dev/i18n.md`.

## 0.21.40 - 2026-10-15 · 서식 줄 종류별 설정 · 긴 값 표시 규칙(선택 상자 말줄임+보조 글줄 · 목록 가로 스크롤)

- **서식 줄이 요소 종류마다 자주 쓰는 설정을 바로 보인다**(속성 탭과 같은 값, `renderFtb`/`onFtb`): 글머리 = 글꼴·글머리 종류 ▾(항목·하위·번호 감지)·● 점 색·↕ 줄 높이·항목 간격·하위 크기·T 글자 상자로; 표 = ＋행 －행 ＋열 －열(행×열)·머리 면·머리 글자; 도형/차트/아이콘 = 맨 앞 종류 선택 상자, 차트 범례(순환)·값·눈금선, 아이콘 색·대비 색; 그림 = 투명도 %·✂ 자르기 ▾·🖼 바꾸기·mermaid 코드; 묶음 = 풀기; 코드 = # 줄 번호; 글자 = ≡ 글머리로. 공통 = 🔗 링크 ▾(입력·지우기)·◱ 그림자·↻ 회전(0/90/180/270·±15°)·뒤집기. 켜진 상태는 단추가 진하게. 표 행·열 조작은 `tableOp` 로 모아 속성 탭과 공유.
- **긴 값 표시 규칙**(일관성): 값 하나를 고르는 **선택 상자**는 칸 안에서 말줄임(`select.ell`) + 아래 **보조 글줄**(`.sub`)에 고른 값의 전체 설명(글꼴 세트 = 세트 이름 · 글꼴 구성, 기본이면 실제 쓰이는 세트) + 툴팁; 펼친 목록은 브라우저가 내용 폭대로 그린다. 여러 줄 **목록**(요소 목록 `.ellist`, 변경 탭 최근 수정 대상 `.hscroll`)은 줄을 자르지 않고 목록 전체를 가로로 넘긴다. 전에 글꼴 세트 선택 상자를 감싸던 가로 스크롤 칸(`.scrollx`)은 없앴다.
- 시험 `scenarios/ftb_test.json`(표·글머리·그림·상자·도형의 서식 줄 단추와 메뉴 동작) · `fontsel_test.json` 을 새 규칙으로.

## 0.21.39 - 2026-10-15 · 요청 탭 최근 보기 + 요청 기록 창 · 공용 찾기(퍼지 · Aa/ab/.* 토글)

- 0.21.39.2: 번호 지정 `NexaSearch.split` — 요청 기록 창의 **`#4`** 는 슬라이드 4 의 요청(`#4,5,7-10` 처럼 여러 장·범위), 서버 작업 목록의 `#9`·`#1,5,8-9` 는 요청 번호 — 나머지 낱말만 글 찾기에 쓴다(`#4 세로` = 슬라이드 4 안에서 '세로'). 필터 줄에 "범위" 라벨(상태와 같은 꼴).
- 0.21.39.1: 요청 기록 창의 머리줄 클래스가 편집기의 크기 조절 손잡이 `.hd`(절대 위치·빨간 원)와 겹쳐 제목이 입력칸 위에 떠 있던 것 — 창 안 클래스를 `rh-` 접두로 바꾸고 입력칸 위·옆 여백을 늘렸다.
- **요청 탭 기본 보기 = 최근**: 최근 24시간에 진행(만듦·보냄·상태 변경·답)된 요청과 아직 끝나지 않은 요청만("이 슬라이드"/"최근 (n)"). 서버가 요청 갱신 때 `updated` 를 적는다(`api_post_requests` update·send - **재시작 필요**). 카드에 마지막 진행 시각(↻).
- **[더보기 · 이전 n]** → **요청 기록 창**(`#reqHist`): 서버 작업 목록처럼 페이지를 옮기지 않고 편집 화면 위에 겹쳐 뜨는 창 - 편집 중인 덱·선택·저장 상태를 벗어나지 않는다(Esc·바깥·✕ 닫기). 찾기(내용·답·요소·첨부 이름, 강조, 대화 묶음 단위)·범위(전체/이 슬라이드)·상태 필터, "슬라이드 n" 링크는 창을 닫고 이동, 완료/다시 열기/삭제 가능. 요청 카드 그리기를 `reqCardHtml` 로 모아 탭과 창이 같이 쓴다.
- **공용 찾기 `studio/search.js`(NexaSearch)**: 기본 **퍼지**(낱말마다 부분 일치 → 없으면 글자 순서대로 틈 2자까지 - 띄어쓰기·한두 글자 차이 허용), 토글 **Aa 대소문자 · ab 단어 단위 · .\* 정규식**(일반 편집기의 찾기와 같음, localStorage `nexa-search-<key>`), 정규식 오류 표시. 서버 작업 목록(`/engine`)도 같은 모듈로 바꿈(입력칸 옆 토글). API `?q=` 는 부분 일치 그대로(CLI 용).
- 시험 `scenarios/reqhist_test.json`(메모 → 더보기 창 → 퍼지 '글머리기호' → 단어 단위 → 정규식·오류 → Esc). 영어 사전에 새 문구. 문서 `editor.md`·`home.md`·`dev/tests.md`.

## 0.21.38 - 2026-10-15 · 줄바꿈 일치 - 도형 글 영역 들여넣기

- 편집기(`render.js elBox`)와 배치 검사(`check_layout`, `common.text_pad_effective`)의 글 영역 여백을 PowerPoint 의 도형 글 영역 들여넣기와 같게 — 타원은 폭·높이 × 0.14645, 둥근 사각형·칩은 반경 × 0.29289(`export_pptx.text_pad` 와 같은 규칙). 전에는 편집기가 도형 폭 전체에 글을 놓아 PowerPoint 보다 한 줄 적게 접혔다.
- 검증 도구 `studio/lines_pptx.ps1`(PowerPoint COM 줄 수 JSON). 글 상자 60개 60/60, 기호·굵게·숫자+단위·괄호를 섞은 120개 116~117/120 — 남은 차이(숫자+단위·괄호·가운뎃점·굵은 낱말이 줄 끝에 올 때)는 글꼴 폭 계산의 미세한 차이로 알려진 한계(`docs/editor.md`).

## 0.21.37 - 2026-10-15 · 알려진 한계 확정

- 편집기 기능의 세부 한계 11항목(회전 손잡이·크기 조절 가이드·변환 색·차트 세부·묶음·그림자 옵션·mermaid·PDF·발표자 보기·아이콘·글머리 위치)을 사용자 결정으로 **알려진 한계**로 두고 완료 처리 — `docs/editor.md` "알려진 한계" 절.

## 0.21.36 - 2026-10-15 · 발표 단추 툴팁

- ▶ 발표 단추 툴팁에 발표 중 키(N 노트·시간, **P 발표자 보기** - 새 창, 두 창 동기화, Esc 끝)를 적었다(영어 사전 포함).

## 0.21.35 - 2026-10-15 · 마무리 - 편집기 UI 시험 저장소 반영 · 옛 메뉴 제거 · 영어 사전 보강 · 링크 표시

- `studio/tests/editor_ui_test.py` + `scenarios/*.json`(7개): 그림·도형/차트/아이콘/다이어그램 타일·표 단추·묶음·링크/그림자/자르기·발표자 보기·명령 팔레트·스마트 가이드·선택 상자 넘침 — 시험용 작업 공간을 스스로 만들고 `run_all.py` 기본 묶음에 포함. 실행기 `smoke.js` 는 작업 공간 서버의 엔진 알림 404 와 시험이 일부러 보낸 `/api/image` 400 을 오류로 치지 않는다.
- 삽입 패널로 바뀐 뒤 남아 있던 옛 메뉴 함수 제거. 영어 표시 사전에 새 안내문(차트·아이콘·묶음·mermaid·삽입 패널·발표자 보기)과 패턴(덱 목록 `(n장)`, `자동 (포트)`, `세트 …`, 마지막 세션, 세션 연결 없음) 추가.
- 편집 화면에서 링크가 걸린 요소 오른쪽 위에 🔗 표시(발표 화면·내보내기에는 없음).

## 0.21.34 - 2026-10-15 · 글머리 기호 세로 가운데

- 편집기 글머리(●·–·기호·번호)가 글자 기준선에 붙어 작은 ● 가 아래로 처지던 것 — 첫 줄 상자의 세로 가운데에 절대 배치(`.rs-bu`), 글자 크기와 무관하게 글줄 가운데. 글 들여쓰기는 내어쓰기 대신 왼쪽 여백으로(줄바꿈 정렬 같음). PPTX 는 PowerPoint 가 기준선에 두는 그대로.

## 0.21.33 - 2026-10-15 · PPTX → 덱 자동 변환

- `import_pptx <파일> --deck <id> [--title …] [--force]`: 분석 결과를 바로 `decks/<id>.json` 으로 — 글 상자(글머리·수준이 있으면 `bullets`, 번호·기호는 글 앞에 적어 자동 감지), 표, 그림(`assets/import/<id>/` 로 복사), 차트(종류 매핑), 프리셋 도형(`shape`), SmartArt 글. 위치·크기는 원본(1280×720 환산), 글자 크기는 pt×4/3, 색·글꼴은 템플릿 기본. 노트·숨김 유지. `docs/claude-session.md`·`editor.md`.

## 0.21.32 - 2026-10-15 · 아이콘 요소

- 새 요소 `icon`(내장 33종: 확인·닫기·더하기·화살표·꺾쇠·재생·정보·경고·물음·집·사람·메일·문서·폴더·달력·시계·위치·말풍선·하트·번개·찾기·별·깃발·톱니 …): 삽입 패널 "아이콘" 타일, 속성 종류·아이콘 색·대비 색. 편집기는 24×24 채움꼴 경로를 SVG 로, PPTX 는 같은 경로를 `custGeom` 자유형 도형으로(층마다 도형, 둘 이상이면 묶음) — PowerPoint 에서 색·크기를 고칠 수 있는 벡터. 상표·외부 아이콘 세트는 쓰지 않는다(MIT).

## 0.21.31 - 2026-10-15 · UX - 삽입 패널 · 명령 팔레트 · 스마트 가이드 · 접는 절

- ＋ 추가가 긴 메뉴·하위 메뉴 대신 **검색 가능한 삽입 패널**(기본·데이터·미디어·도형·다이어그램 타일, 글자를 치면 걸러짐, Enter = 첫 항목)로. **명령 팔레트** `Ctrl+K`·`/`: 넣기와 동작(발표·내보내기·검사·고치기·슬라이드/요소 복제·삭제·묶기·배치·확대·도움말)을 한 곳에서, 최근 쓴 것이 위. **스마트 가이드**: 끌 때 다른 요소의 가장자리·가운데와 슬라이드 가운데에 붙고 빨간 점선(Shift = 자유). 속성의 드문 절(글머리 종류)은 접힘(상태 기억). `?` 도움말 보강. 지침 `docs/dev/ux-guidelines.md`.

## 0.21.30 - 2026-10-15 · 차트 요소

- 새 요소 `chart`(세로·누적 세로·가로 막대, 꺾은선, 영역, 원형, 도넛): 편집기는 데이터에서 SVG 로(축 눈금 1·2·5 단위, 범례 아래/오른쪽, 값 표시, 눈금선, 색 팔레트), PPTX 는 PowerPoint 원래 차트(python-pptx `add_chart` — 같은 색·범례·값 표시·눈금·gapWidth 80, 편집 가능). ＋ 추가 → 차트…, 속성 "차트" 절(종류·제목·데이터 표·범례·값 표시·눈금선·글자 크기·축 최댓값). `docs/deck-format.md`.

## 0.21.29 - 2026-10-15 · 하이퍼링크 · 그림자 · 그림 자르기·투명도 · 발표자 보기 · PDF 내보내기

- 요소 `link`(주소·`#번호`·`#슬라이드 id`): 속성 "링크" 칸, 발표 화면에서 눌러 이동, PPTX click_action. `shadow`(기본 또는 {blur,dx,dy,color,alpha}): 속성 "그림자" 스위치, 편집기 drop-shadow ↔ PPTX outerShdw. 그림 `crop`(왼·위·오른·아래 %)·`opacity`: 속성 칸, PPTX crop·alphaModFix.
- **발표자 보기** `studio/presenter.html`(발표 모드에서 **P**): 지금·다음 슬라이드·노트·경과 시간, BroadcastChannel 로 발표 화면과 쪽을 맞춤.
- **PDF 내보내기**(내보내기 ▾): PowerPoint(pwsh, `render_pptx.ps1 -Pdf`)가 있으면 PPTX → PDF, 없으면 Chrome/Edge 헤드리스가 `studio/print.html`(슬라이드마다 한 쪽 1280×720)을 인쇄. `POST /api/export/<id>?pdf=1` → `/out/<id>.pdf`.

## 0.21.28 - 2026-10-15 · 편집기 패널 넘침 방지

- 속성·요청·기록·변경 패널에서 자식이 부모(절·행·패널)를 벗어나지 않게 — 긴 선택지(글꼴 세트·덱 글꼴 세트·색)는 칸 안에서 가로 스크롤, 그 밖의 긴 글·코드·표는 절 안에서 스크롤 또는 줄바꿈(`.sec`·`.row`·`.panel` 공통 규칙).

## 0.21.27 - 2026-10-15 · 요소 묶음 · 도형 글 영역 검사

- 새 요소 `group`(`children`, 묶음 상자 기준 좌표): 편집기 **Ctrl+G** 묶기 / **Ctrl+Shift+G**·[묶음 풀기] 풀기(오른쪽 클릭 메뉴에도), 묶음 안 자식을 눌러도 묶음이 잡힘, 크기 조절은 자식 비율, 묶음의 회전·뒤집기는 전체에. PPTX 는 묶음 도형(`grpSp`, 표는 못 넣음). `docs/deck-format.md`·`editor.md`.
- `check_layout`·`scale_fonts` 가 `shape` 요소의 글 영역(프리셋 글 상자, `common.shape_text_rect`)으로 넘침을 본다.
- 슬라이드 축소판의 요청·처리 배지를 복제·삭제 단추와 같은 크기(11px, 2px 8px)로 맞추고(처리 배지가 더 크게 보이던 것), 칸이 좁아 숫자를 붙여 쓴다(`요청1`·`처리1`).

## 0.21.26 - 2026-10-15 · 표 셀 병합 · mermaid 다이어그램 요소

- 표 `merge: [[행, 열, 행수, 열수], …]`(편집기 표 속성 "셀 병합" 칸) — 편집기는 왼쪽 위 셀을 넓혀 그리고 덮인 셀은 비우며(`tableMerges`/`common.table_merges` 같은 규칙), PPTX 는 셀 병합.
- ＋ 추가 → **다이어그램 코드(mermaid)…**: 코드 창(Ctrl+Enter) → `POST /api/mermaid`(작업 공간 서버, mermaid-cli·npx, 처음엔 내려받기) → `assets/images/diagram-<날짜-시각>.png`(+`.mmd`) → 그림 요소(`mermaid` 코드 보관, 속성 [다이어그램 코드 수정…]로 다시 그림). Node 가 없으면 안내.

## 0.21.25 - 2026-10-15 · 밑줄·기울임 · 회전·뒤집기 · 감시 하트비트 쓰기 재시도

- 인라인 강조에 **`__밑줄__`**·**`*기울임*`** 추가(편집기·PPTX 동일, `runs()` 양쪽 — 표 셀·글머리·도형 글 포함). `docs/deck-format.md`.
- 요소 **회전·뒤집기**: `rot`(도, 시계 방향, 중심 기준)·`flipH`·`flipV` — 편집기는 CSS transform(뒤집은 뒤 회전), PPTX 는 `a:xfrm` rot·flipH·flipV(PowerPoint 와 같은 뜻). 속성 "위치·크기" 아래 회전 칸과 ⇋ 좌우·⇅ 상하 단추(text·pill·rect·ellipse·shape·image).
- 수동 감시(`watch_engine_requests`·`watch_requests`)의 하트비트 쓰기가 Windows 파일 공유 충돌(허브가 읽는 순간 `PermissionError`)로 조용히 끝나던 것 — 바꿔치기를 잠깐 뒤 다시(최대 10회), 한 번 실패해도 감시는 계속, 출력 오류로 끝날 때는 stderr 에 이유를 남긴다.

## 0.21.24 - 2026-10-15 · 표 행·열 단추 · 글머리 감지 스위치 · import_pptx 도형·글머리 · 적용 커밋 필드

- 편집기 표 속성 **＋행 −행 ＋열 −열**(머리 행·첫 열은 남김, `colW`·`colFont` 같이 맞춤). 글머리 속성 **글 앞 번호·기호 감지 켬/끔**(`autoNum`).
- `import_pptx`: 프리셋 도형의 `prst` 와 덱 `shape` 종류(`PRST_TO_SHAPE`, 글 없는 화살표·별 같은 도형도 남김), 단락 글머리(자동 번호 → `marker` 종류·`start`, 글자 글머리 `bullet`, 없음) — slides.md 에 `[1.]`·`[•]` 로. `docs/claude-session.md`.
- `engine_request.py status <id> applied --commit` 이 처리 커밋(`commit`)을 덮어쓰던 것 → `appliedCommit` 에 기록.

## 0.21.23 - 2026-10-15 · 시험 모음을 저장소에 (`studio/tests/`)

- 그동안 개발 세션의 임시 폴더에만 있던 자동 시험을 `studio/tests/` 로 옮겼다 — `run_all.py`(기본 묶음: i18n·smoke(헤드리스 클릭 50여 단계)·e3·e4(수동 세션 수명)·englist·race·thread, 약 5분 · `--sessions` 로 실제 claude 턴 시험 c2·c3·c3b·c4), 헤드리스 실행기 `smoke.js`. 격리된 허브(5799)·작업 공간(`<임시 폴더>/nexa-slide-tests/`, 저장소 밖)을 쓰고 운영 서버를 건드리지 않는다. 작업 공간형 시험은 `init_workspace`+`build_deck` 으로 픽스처를 스스로 만든다. `docs/dev/tests.md`.

## 0.21.22 - 2026-10-15 · 서버 작업 목록 - 카드는 최근 5건, 전체 목록·검색 페이지

- 시작 페이지 서버 작업 카드의 요청 목록을 **최근 5건**으로 줄이고 **[더 보기 (전체 n건)]** 를 둔다 → 새 페이지 **`/engine`**(`studio/engine.html`, 허브 전용): 검색(제목·내용·답·요청자·커밋·`#번호`, 일치 강조)·상태별 칩(건수)·30건씩 더 보기·제목 클릭으로 내용·답·검증·첨부(라이트박스) 펼치기·관리자 승인·거절·적용됨·삭제. `GET /api/engine/requests?q=` 검색과 `total` 추가. `docs/home.md`.

## 0.21.21 - 2026-10-15 · 그림 삽입

- 편집기 ＋ 추가 → **그림 파일…**, 캔버스에 **끌어다 놓기**(놓은 자리), 글 입력 중이 아닐 때 **Ctrl+V**(클립보드 그림) → `POST /api/image`(작업 공간 서버, png·jpg·gif·webp·svg, 12MB)가 `assetRoot/assets/images/<날짜-시각>-<이름>` 에 저장하고 `image` 요소로 넣는다(640×400 안에 비율 유지, 여러 장은 겹쳐 넣고 모두 선택). 그림 속성 **[그림 바꾸기…]**(폭 유지, 높이는 비율). `docs/editor.md`.

## 0.21.20 - 2026-10-15 · 도형 삽입 · 다이어그램 삽입

- 새 요소 `shape`(PowerPoint 기본 도형 21종: 삼각형·직각 삼각형·마름모·평행사변형·사다리꼴·오각형·육각형·팔각형·오른쪽/왼쪽/위/아래/좌우 화살표·갈매기·오각 화살표·별·십자·사각형/둥근 설명선·원기둥·정육면체). 편집기는 PowerPoint 프리셋의 기본 조정값 기하를 SVG 경로(clip-path)로 그리고 글은 프리셋의 글 영역에 가운데(`render.js SHAPES`), PPTX 는 `prstGeom`(python-pptx `MSO_SHAPE`)으로 내보내 PowerPoint 에서 그대로 편집된다. 채우기(단색·투명도·그라데이션)·테두리·글 속성은 상자와 같다.
- 편집기 ＋ 추가 → **도형…**(아이콘 격자) · **다이어그램…**(프로세스(갈매기)·흐름(상자·화살표)·순환·계층(조직도)·열 목록·벤·타임라인·매트릭스 2×2·피라미드 — SmartArt 대신 요소 묶음을 넣고 요소마다 고친다). 속성 "도형 > 종류"로 바꾸기. `docs/deck-format.md`·`docs/editor.md`.

## 0.21.19 - 2026-10-15 · 글머리 종류 고르기 · 글머리 목록 요소 추가 · 글자 상자 ↔ 글머리 변환

- 편집기 ＋ 추가 메뉴에 **글머리 목록**(항목·하위 항목이 든 `bullets` 요소). 글자 상자 속성의 **[≡ 글머리 목록으로 바꾸기]**(줄 = 항목, 앞 공백 두 칸 = 하위)와 글머리 요소의 **[글자 상자로 바꾸기]**(위치·크기·글자색 유지).
- 글머리 요소 속성 **글머리 종류**(`marker`·`subMarker`): 기호(● ○ ■ □ ◆ ▪ ▸ – ✓ · ◦)·번호 매기기(`1.` `1)` `(1)` `a.` `a)` `A.` `A)` `①` `가.` — 순번 자동, 하위는 상위 항목마다 1부터, PPTX `a:buAutoNum`)·없음(`none`, PPTX `a:buNone`, 내어쓰기 없음). 글 앞에 직접 적은 번호·기호(0.21.17·18 감지)가 우선. 편집기·PPTX 동일 규칙(`common.marker_num`/`render.js markerNum`), 동일성 검사 예제 4개 추가. `docs/deck-format.md`·`docs/editor.md`.

## 0.21.18 - 2026-10-15 · 글머리 기호 자동 감지

- 0.21.17 의 번호 감지에 더해 항목 글 앞의 **글머리 기호**(`* ` `- ` `+ ` 는 공백 필요 · `· ‧ ∙ ㆍ • ● ○ ◦ ◎ ■ □ ▪ ▫ ◆ ◇ ◈ ▲ △ ▼ ▽ ▶ ► ▸ ▹ ▷ → ➜ ➤ ➢ ✓ ✔ ✗ ✘ ✦ ✧ ★ ☆ ※ ◉ ⦁` 는 공백 없어도)를 감지해 ● 대신 그 기호를 글머리 색으로 그린다(편집기·PPTX `buChar` 동일, ● ■ ◆ ▲ ▼ ★ 은 60% 크기). `a-b`·`**굵게**` 는 아님. `autoNum: false` 로 함께 끔. 동일성 검사 예제 추가.

## 0.21.17 - 2026-10-15 · 글머리 번호 자동 감지 (엔진 요청 #9)

- `bullets` 항목 글 앞의 번호(`1. ` `1) ` `(1) ` `a. ` `A) ` `①` `가. ` + 공백)를 자동 감지해 ● 대신 그 번호로 표기 — 편집기(render.js `bulletNum`)와 PPTX(`a:buAutoNum` type·startAt, 가. 같은 것은 `buChar` 글자 그대로) 동일 규칙(`common.bullet_num`, 동일성 검사 예제 추가). 글(덱·content)은 그대로라 손으로 적은 번호를 지울 필요가 없다. 번호는 글 색·크기, 내어쓰기는 번호 폭만큼(`num_hang`). 두 자리까지만(`2024. 매출` 제외), 공백 없는 `1.5배` 제외. 요소 `autoNum: false` 로 끔. `scale_fonts` 높이 계산도 반영.

## 0.21.16 - 2026-10-15 · 수동 감시의 stdout 닫힘 오판 방지

- 운영에서 Monitor(Node 파이프)에 한 줄 쓴 뒤 0바이트 WriteFile 판정이 '닫힘'으로 오판해 감시가 45초 만에 스스로 끝난 것(협업 세션 재현) — `procutil.StdoutWatch`: 판정이 3초 이상 이어지고 실제 한 줄 `{"event":"ping"}` 쓰기도 실패할 때만 끝낸다(쓰기가 되면 오판으로 보고 계속). 두 감시 스크립트가 이것을 쓴다. 서버 변경 없음(감시를 다시 걸면 적용).

## 0.21.15 - 2026-10-15 · 수동 세션에 모델·세션 ID 표시

- `watch_engine_requests`·`watch_requests` 에 `--agent`·`--model`(기본: Claude Code 안이면 claude, `NEXA_SLIDE_MODEL`/`ANTHROPIC_MODEL`), Claude Code 환경변수에서 세션 ID(`CLAUDE_CODE_SESSION_ID`)·연 곳(`CLAUDE_CODE_ENTRYPOINT` → vscode/cli)을 자동으로 하트비트에 담는다(`procutil.session_meta`). 서버 작업 카드·최근 작업 카드의 수동 세션 줄에 "이름 · claude <모델> · vscode · #세션ID(복사)" 표시. 슬래시 명령 `/nexa-slide-server`·`/nexa-slide-session` 과 작업 공간 `CLAUDE.md` 가 자기 모델 ID 를 `--model` 로 넘기도록 안내. `watch_engine_requests --stream` 은 연결 직후 `{"event":"idle","connected":true,"open":n,"triage":n}` 한 줄을 내 세션이 바로 "연결됨" 을 알린다(협업 세션 제안).

## 0.21.14 - 2026-10-15 · 수동 세션 수명 - 세션이 닫히면 감시 종료 · 웹 [끊기] · takeover 수정

- `studio/procutil.py`(새): `pid_alive`·`kill_tree`·`stdout_closed`·`stop_manual`. `watch_engine_requests`·`watch_requests --stream` 은 Monitor 를 건 세션(터미널·VS Code)이 닫혀 표준 출력의 읽는 쪽이 사라지면 1초 안에 스스로 끝난다(전에는 Windows pyenv 래퍼 아래에서 고아로 남아 카드가 계속 "수동 세션"). `--takeover` 가 이전 감시를 실제로 끝낸다(전에는 둘이 같이 돌았다).
- 웹에서 끊기: 서버 작업 카드의 **[끊기]**(관리자) · 최근 작업 카드의 수동 세션 [끊기] — 세션 stop API(`/api/engine/session`·`/api/wsession`·허브 `/api/project session stop`)가 웹 세션이 없으면 하트비트의 수동 감시 프로세스를 자식까지 끝내고 `stopped` 로 표시한다. 작업 공간 서버가 꺼져 있어도 허브가 하트비트 파일로 끝낸다. 응답 `manual {stopped, pid, label}`.
- 슬래시 명령 안내에 수명·[끊기] 뒤 동작(다시 띄우지 않음) 추가.

## 0.21.13 - 2026-10-15 · ⓘ 설정 안내 - clone 이후 할 일 · 슬래시 명령 /nexa-slide-server · /nexa-slide-session

- 슬래시 명령 개명·분리(0.21.12 의 `/nexa-engine` →): **`/nexa-slide-server`** = 서버 작업(엔진 요청 큐) 세션 하나(엔진 저장소·작업 공간 어디서 연 세션이든), **`/nexa-slide-session`** = 그 작업 폴더의 슬라이드 세션(편집기 요청 처리, `watch_requests --stream`). 작업 공간은 `init_workspace`·`update_launcher` 가 두 파일을 작업 공간과 **저장소 루트**(VS Code 를 보통 루트에서 열고 Claude Code 는 cwd 의 명령만 읽으므로, 루트 판은 `python3 slides/nexa.py`) 양쪽에 두고 엔진이 만든 옛 `nexa-engine.md` 는 지운다. 명령 안에 예외 처리: 이미 이 세션이 연결돼 있으면 다시 띄우지 않음, 웹(엔진) 세션이 맡고 있으면 `refused` → [세션 중지] 안내, 다른 터미널 세션이면 물은 뒤 `--takeover`, 서버 꺼짐 → `nexa.py start`, 엔진 못 찾음 → `nexa.py engine <폴더>`, Monitor 만료(`ttl`) → 다시.
- 시작 페이지 머리 **ⓘ 설정 안내**(최근 작업 카드 ⓘ 도 같음): 엔진·작업 공간 저장소를 받은 뒤 이 PC 에서 할 일을 실제 경로가 채워진 명령(엔진 clone·pip·server.py·git pull·`/nexa-slide-server`, 작업 공간 `nexa.py engine`·`update_launcher`·`start`·`/nexa-slide-session`)과 복사 단추로. 작업 공간 선택 가능.
- 문서: `install.md` "저장소를 받은 뒤 할 일(clone 이후)" 절(`update_launcher` 가 `.claude/commands/nexa-slide-server.md`·`.claude/settings.json`·`.env.example` 을 자동 생성, 커밋해 둘 파일과 PC 별 파일), `new-project.md` 2.2·명령 요약, `configuration.md`, `home.md`.

## 0.21.12 - 2026-10-15 · /nexa-slide-server - 열린 세션에서 한 줄로 서버 작업 맡기

- 슬래시 명령 `/nexa-slide-server`(엔진 `.claude/commands/nexa-slide-server.md`, 작업 공간은 `init_workspace`·`update_launcher` 가 `.claude/commands/nexa-slide-server.md` 를 둠): 이미 열려 있는 Claude Code 세션(터미널·VS Code)에서 입력하면 큐 감시를 Monitor 로 띄우고 요청 처리 절차(엔진 worktree·engine_request 상태)를 따른다. 카드 ⋯ 상자에 안내. 세션 ID 로 밖에서 연결하는 방식은 Claude Code 에 외부 입력 주입 API 가 없어 불가(문서·실험 확인).

## 0.21.11 - 2026-10-15 · 서버 작업 ⋯ 메뉴는 항상

- 서버 작업 카드의 ⋯(터미널 세션으로 맡기기)가 웹 엔진 세션이 켜져 있으면 숨겨져 연결 방법을 찾을 수 없던 것 — 관리자에게 항상 보이고, 웹 세션이 켜져 있으면 "먼저 [세션 중지]"를, 수동 세션이면 누가 맡고 있는지를 상자 위에 알린다.

## 0.21.10 - 2026-10-15 · 표 글꼴 역할 적용 · 표 유형 선택 (engine-request #7·#8)

- 표(table) 요소의 `font`·`colFont`(열별) 글꼴 역할이 렌더·PPTX·편집기에 적용되지 않던 것 — 글꼴 역할 정규화(`fontRole`/`font_role`: body·heading·mono, "code" 는 mono)를 두고 표 본문 셀 = `colFont[열]` > `el.font` > 본문(머리 행은 본문)으로 통일. `check_layout` 글자 폭 측정·`layouts` table 레이아웃(content 의 font 전달)도 같은 규칙. 속성 패널 "적용 글꼴"이 표를 무조건 코드로 보이던 것 수정, 열별 역할 표시, 서식 줄 글꼴 선택을 표에도.
- 표 속성에 **유형** 선택(일반 = 본문 글꼴 · 코드 = 고정폭 · 제목 글꼴)과 열별 글꼴 입력. `docs/deck-format.md`(font·colFont 값 형식)·`editor.md`·`fonts.md`.
- 엔진 개발 세션(engine-request #7·#8)이 만들어 main 에 병합·적용. 검증: `check_parity`(표 글꼴 역할 예제 3개 포함) 모두 같음 · `export_pptx --selftest` · 스모크.

## 0.21.9 - 2026-10-15 · 요소 목록 클릭 때 목록이 움직이지 않게 · 토스트 위치

- 서버 작업 요청 양식의 내용 칸: Enter = 큐에 넣기, Shift+Enter = 줄바꿈(편집기 요청 칸과 같게).
- 메모를 남길 때 뜨는 토스트가 아래의 "보낼 요청" 바와 겹치던 것 — 바가 떠 있으면 토스트를 그 위로 올린다.
- 속성 탭 요소 목록에서 요소를 고르면 위쪽 절(글자·면 등)이 바뀌어 목록이 위아래로 움직이던 것 — 다시 그린 뒤 목록이 화면의 같은 자리에 있도록 패널 스크롤을 맞춘다(연속 클릭·Ctrl/Shift 선택이 편하게).

## 0.21.8 - 2026-10-15 · 요소 목록 선택

- 속성 탭 요소 목록: 클릭 = 선택, Ctrl+클릭 = 더하거나 빼기, Shift+클릭 = 기준점(마지막 클릭)부터 범위 선택. 고른 행이 보이도록 스크롤.
- **회귀 수정**: 속성 패널의 클릭 처리기 등록이 코드 주석 뒤에 묻혀(0.18.x 코드 언어 기능 때) 패널 안 단추(맨 앞·맨 뒤·복제·삭제·JSON 적용·요소 목록 선택·정렬 세그먼트)가 눌러도 동작하지 않던 것.

## 0.21.7 - 2026-10-15 · 수동 엔진 세션(터미널이 서버 작업 큐를 맡기)

- `python3 studio/watch_engine_requests.py --stream`(Monitor) — 터미널의 Claude Code 세션이 엔진 요청 큐를 맡는다. 하트비트(kind=manual)로 시작 페이지 서버 작업 카드에 "수동 세션 · <이름> · <폴더>" 가 보이고 [세션 시작]은 "터미널이 맡음"으로. 처리할 요청(open)이 생기면 Monitor 알림, 상태 변경은 `engine_request.py status …`. 웹 엔진 세션과 서로 배타(둘 다 거절). 승인 대기 알림의 "세션 꺼짐" 판정에도 반영.

## 0.21.6 - 2026-10-15 · 도형 안 글자 세로 중심 보정(글꼴 세트별)

- 원·칩 등 도형 안의 글자가 브라우저에서 PowerPoint 보다 2.5px 위에 보이던 것: 맑은 고딕·Consolas 로 잰 PPT 줄 배치 보정(`pptTextShift`)이 다른 글꼴 세트(KoPub돋움체 등)에도 그대로 적용돼서. 보정은 **측정한 글꼴(`measuredFor`)을 쓸 때만** 적용하고, 다른 세트는 세트 자체의 `pptTextShift` 가 있으면 그것, 없으면 0. 측정: 원(56px) 안 I·II·III — PowerPoint dy −1.0px, 브라우저 −3.5px → 보정 뒤 −1.0px.
- ▶ 발표 단추를 **Shift+클릭**하면 현재 슬라이드부터 발표(Shift+F5 와 같다).
- 작업 공간 서버로 직접 연 페이지에서 승인 대기 알림 폴링이 404 를 반복 기록하던 것 - 한 번 보고 그만.

## 0.21.5 - 2026-10-15 · 속성 패널 재설계 · 적용 글꼴 · 세션 ID 배지(턴 전)

- **속성 패널**: 그룹 카드(위치·크기 / 순서 / 글자 / 면·테두리 / 선 / 코드 … / 동작 / JSON(접힘))로 다시 배치. 누를 수 있는 것은 모두 테두리 있는 단추(맨 뒤·뒤로·앞으로·맨 앞 네 단추, 복제·요청·삭제), x·y·w·h 는 2×2 격자, 잠금은 머리의 스위치, 정렬·세로는 아이콘 세그먼트, 입력칸에 테두리·포커스 표시.
- **적용 글꼴**(글자가 있는 요소): 역할(본문/코드) · 라틴 + 한글 글꼴 · px = pt · 굵게 · 어느 세트(덱/작업 공간/템플릿)에서 왔는지 · CSS 이름 · 이 브라우저에 없으면 경고.
- 글꼴 역할에 **제목(heading)** 선택지(서식 줄·속성) — 세트의 제목 글꼴을 쓰는 요소가 "본문 글꼴"로 보이던 것. 글머리·실행계획에도 적용 글꼴 카드. 세트의 역할 글꼴 자체가 굵은 서체(KoPub돋움체 Bold 등)면 "굵게 토글과 별개"로 알린다.
- 세션 ID 배지: 첫 턴 전(대화 파일 없음)이면 점선 "ID … · 턴 전" 으로 보이고 복사 때 `claude --resume` 로는 아직 열리지 않는다고 안내한다(재시작 직후 세션에서 "No conversation found" 가 난 사례).
- 엔진 요청 #6(채우기 투명도·선형 그라데이션, 아래 0.21.4)을 main 에 병합·적용.

## 0.21.4 - 2026-10-15 · 도형 채우기 투명도·선형 그라데이션 (engine-request #6)

- rect·ellipse·pill·text·plan 의 `fill` 에 **투명도·선형 그라데이션**: `"#RRGGBBAA"`(끝 두 자리 = 불투명도) · `{"color": "primary", "alpha": 0.5}` · `{"gradient": {"angle": 0, "stops": [[0, "#002F7B00"], [1, "#002F7B"]]}}`(angle 0 = 왼→오, 90 = 위→아래, 시계 방향 = PPT `a:lin`; 정지점 `[위치, 색, (불투명도)]` 또는 색 나열 = 고른 간격). 편집기는 CSS `rgba`·`linear-gradient`, PPTX 는 `a:alpha`·`a:gradFill`(gsLst + lin, scaled=0) — `common.fill_spec` ↔ `render.fillSpec` 같은 규칙, `check_parity` 가 예제 20개 + 덱의 모든 fill 을 비교. `docs/deck-format.md`.
- 편집기 서식 줄·속성 탭: 그라데이션 채우기는 견본에 그대로 보이고 이름은 "그라데이션·투명도 (요소 JSON 에서 고침)" — 토큰을 고르면 단색으로 바뀐다. 입력은 "요소 JSON (고급)" 에서.
- `export_pptx --selftest [--out x.pptx]`: 채우기 견본 6개를 내보내 슬라이드 XML(gradFill 위치·정지점·각도·alpha·단색 불변) 8항목 점검. 단색 채우기의 XML 은 전과 같다(solidFill 경로 불변).

## 0.21.3 - 2026-10-15 · 여러 요소에 한 요청 메모

- 서버 작업 카드 [적용됨]이 병합 커밋 해시(기본값 = 지금 main HEAD)를 물어 `appliedCommit` 으로 기록한다. 협업 세션: `docs/server-admin.md` 9절 "엔진 요청 적용 절차", `docs/mechanism.md` 엔진 요청 큐·개발 세션 흐름과 0.19~0.21 API, i18n 사전에 템플릿·시작 내용 설명문 46개.
- 요소를 여러 개 고른 채(Shift/Ctrl+클릭·범위 선택) 오른쪽 클릭 "이 요소 n개에 요청 메모" 또는 서식 줄 💬 — 팝오버에 "요소 n개 (글자 e03, 원 e05 …)", 요청에 `elements` 목록(`element` 는 첫 요소), 캔버스에 요소마다 테두리, 요청 카드에 "e03 외 2". 세션에는 `elements` 가 전달되고 `draft_deck --element e03,e05`(쉼표)로 줄 번호를 본다. 전에는 여러 개를 골라도 첫 요소 하나만 담겼다.

## 0.21.2 - 2026-10-15 · 글자 크기 일괄 확대 scale_fonts · content fontScale (engine-request #5)

- **`scale_fonts <덱> --ratio 1.2 [--role body,title] [--slides …] [--dry-run] [--keep-ratio] [--no-fit]`**(`studio/scale_fonts.py`): 덱 전체 글자 크기를 비율로 키우고(바닥 부품·잠긴 요소는 `--role` 로 고르지 않으면 그대로) 글이 상자보다 커지면 상자 높이(칩은 폭, 표는 `rowH`)를 늘려 아래 요소를 내린다. 바닥을 넘치면 그 장만 비율을 0.02 씩 낮춘다. 저장은 `save_deck` 과 같은 경로(변경 원장·백업·충돌 검사).
- content `"fontScale": 1.2 | {ratio, roles, keep}`(장 전체·슬라이드별, 0 = 뺌)을 `build_deck` 이 같은 규칙으로 적용 — 다시 빌드해도 유지. `docs/operation.md` "글자 크기 일괄 확대" · `deck-format.md` · `templates.md`(lecture-large 와의 차이).
- 엔진 개발 세션(engine-request #5)이 만들어 main 에 병합·적용. 검증: `check_parity` 모두 같음 · 시험 덱 ×1.2 저장 뒤 `check_layout` ERROR 0.

## 0.21.1 - 2026-10-15 · 덱 관리 · 세션 ID 복사·검색 · 엔진 요청 #4 적용

- **덱 관리**(`studio/deck_admin.py`, `POST /api/decks`, `nexa.py deck …`): 편집기 덱 탭 끝 **＋** = 새 덱(이름·제목 → 표지 1장), 탭 **오른쪽 클릭** = 제목 바꾸기(덱 + `content/<id>.json`) · 덱 이름(id) 바꾸기(요청·기록 `.history`·첨부 `out/attach`·content 를 함께 옮기고 안의 id·첨부 경로도) · 새 덱 · 삭제(`decks/.trash/<id>-<시각>/` 로 이동). 웹 세션 턴이 도는 중에는 이름 바꾸기·삭제 거절. `docs/editor.md` 덱 관리 절.
- 세션 ID 배지: 누르면 **ID 복사**, Shift+누르면 확인 명령(`cd "<폴더>"; claude --resume <ID>`) 복사. 클립보드 API 가 막힌 환경은 숨은 입력칸으로. Studio 칩 메뉴도 두 항목. claude 세션 표시 이름을 `nexa-slide web: <폴더> #<ID 앞 8자리>` 로 — `claude --resume` 목록에서 `#56e85d12` 로 검색해 고를 수 있다.
- 서버 작업 카드: 세션이 꺼진 채 할 일이 있어 배너가 보일 때 세션 줄의 [세션 시작]을 감춰 버튼이 둘 되지 않게. 배너 문구는 승인 대기/처리 대기 수.
- 엔진 요청 #4(`place`·`extra`·`spread`·`rowH`·`rowSpread`, 아래 0.20.3) 를 main 에 병합·적용.
- 검증: 덱 관리 CLI 전 과정(만들기·중복/잘못된 이름 거절·이름 바꾸기와 딸린 것 이동·제목·휴지통) · 헤드리스 스모크 44단계(＋·제목·이름·삭제 포함) · `check_parity` · 회귀(웹 검색·후속·서버 작업·B-5·동시 기동).

## 0.21.0 - 2026-10-15 · 세션 식별자 · 상태 자동 갱신 · 승인 대기 알림 · Word·Excel·PDF 내용 추출

- **세션 식별자**: 웹 세션·엔진 개발 세션이 시작할 때 claude 세션 ID 를 정해(`--session-id`, 이후 `--resume`) 턴 0 부터 시작 페이지 세션 줄·서버 작업 카드·Studio 세션 칩 메뉴에 `ID 1a2b3c4d` 표시 — 누르면 `cd "<폴더>"; claude --resume <ID>` 복사.
- **새로 고침 없이 갱신**: 시작 페이지가 5초마다 최근 작업의 서버·세션 상태와 서버 작업 카드를 다시 읽는다(`/api/home/live`, 창이 열려 있거나 입력 중이면 건너뜀).
- **승인 대기 알림**(관리자): 메뉴 단추 숫자 배지·탭 제목 `(n)`·새 요청 토스트(+선택: 데스크톱 알림), 모든 페이지에서 10초마다(`/api/engine/notice`). 폴링 줄은 접근 로그에서 뺀다.
- **`import_doc <파일>`**(`studio/import_doc.py`): Word(.docx — 제목 수준·문단(굵게)·목록 수준·표·각주·그림) · Excel(.xlsx/.xlsm — 시트별 표·날짜 변환·수식(계산값이 없으면 수식 그대로)·병합·숨긴 시트·차트 계열 값(캐시가 없으면 참조를 셀에서 찾음)) · PDF(책갈피·쪽별 글·표·그림, PyMuPDF — 없으면 pypdf 로 글만) → `out/import/<이름>/content.md`·`content.json`·`images/`. Word·Excel 은 추가 설치 없음, PyMuPDF 는 선택(`requirements.txt`). 입력·출력은 작업 공간 안만. `--selftest`. 웹 세션 턴 프롬프트·help·실행기·문서.
- 검증: import_doc selftest 10항목 · 실제 엑셀(차트·병합·날짜)·PDF(표·그림·책갈피) 추출 · 밖 파일 거절, 실제 sonnet 턴이 엑셀·PDF 첨부를 import_doc 로 읽어 값을 답함 + 세션 ID 가 턴 전후 같고 claude 세션 파일 생성, 헤드리스 스모크 40단계(승인 대기 배지·탭 제목·토스트·주기 갱신·표시 언어와 제목 접두), 회귀(웹 검색·후속·서버 작업·B-5·git 실제 턴).
## 0.20.3 - 2026-10-15 · content 에서 요소 자리·앞뒤 순서·추가 요소 · 글머리/행 균등 간격 (engine-request #4)

- **`place`·`extra`**(모든 레이아웃, `layouts.apply_place`): content 의 슬라이드에 `"place": {키: {x, y, w, h, z, fill, color, text, …} | null}` 로 레이아웃이 놓은 요소를 덮어쓰거나 빼고, `"extra": [덱 요소…]` 로 레이아웃에 없는 요소(출처·질문 글상자 등)를 더한다. 키 = 요소 id(`e05`) · 역할(`title`·`crumb`…) · 유형#순번(`image#1`·`pill#2`). 원본 PPT 를 옮기는 덱이 덱에 덧입히던 것(다음 build 가 편집기 수정으로 보고 멈춰 매번 `--discard-edits`)을 content 로 옮긴다 — 다시 build 해도 같은 결과. 없는 키는 경고만. `docs/deck-format.md`.
- **글머리 균등 간격** `bullets.spread`(render.js `bulletRows` ↔ common.py `bullet_rows` — export_pptx 에서 옮김): 행 높이(줄바꿈 수 + 1 줄)를 뺀 나머지를 행 사이에 고르게 나눠 상자 높이를 채운다(마지막 행 뒤 0). `check_parity` 가 글머리 행(기본·spread·행 하나)도 비교한다.
- **행 간격** `rowH`(px)·`rowSpread`(본문 영역을 행 수로 고르게) — `summary`·`lab`·`agenda`·`numbered_rows`(`layouts.row_pitch`). 주지 않으면 전과 같다.
- 검증: `check_parity -W example`(글머리 4개 포함 모두 같음) · 임시 작업 공간에서 place(id·역할·유형#순번·null 삭제·없는 키)·extra(z·직접 id)·spread·rowSpread·rowH 빌드 → `--force` 재빌드가 편집 감지 없이 통과 · `export_pptx` · `check_layout` ERROR 0 · 예제 덱(`demo`) 재빌드 결과의 행 좌표·필드 수가 저장소 덱과 같음(place·extra 가 없으면 전과 같은 코드 경로).

## 0.20.2 - 2026-10-14 · 서버 시작 출력의 pid

- `nexa.py start`·`restart`(`service.py start`)가 "시작: … (pid ?)" 로 찍히던 것 - 포트는 답하는데 `server.json` 이 아직 안 쓰인 순간(설정 포트로 찾음)을 잡았기 때문. 실제 pid 가 보일 때까지 잠깐(최대 3초) 더 기다린다. 동시 기동 시험 통과.

## 0.20.1 - 2026-10-14 · PPTX 내용 추출 · 템플릿 고르기 명령 (engine-request #3)

- **`import_pptx <파일.pptx> [--out <폴더>]`**(`studio/import_pptx.py`): AI 세션이 Read 로 열 수 없는 PPTX 첨부에서 슬라이드별 제목·본문(수준·굵게 `**…**`·가장 큰 글자 pt)·표(행×열)·차트(종류·제목·범주·계열 값)·SmartArt 글·발표자 노트·숨긴 슬라이드를 `out/import/<이름>/slides.md`·`slides.json`(도형마다 kind·role·box 1280×720 기준) 으로, 그림을 `images/`(같은 그림은 한 번, emf·wmf·bmp 는 Pillow 로 PNG) 로 꺼낸다. 그룹 안 도형 좌표는 슬라이드 기준으로 환산, 제목 자리가 없는 덱은 위쪽 1/3 의 가장 큰 글을 제목으로 추정(`title?`). 입력 파일과 `--out` 은 작업 공간 안만(웹 세션이 저장소 루트 접근을 받았으면 그 루트 안까지) - 이 명령으로 작업 공간 밖 파일을 읽지 못하게. `--selftest` 로 견본 PPTX(제목·노트·굵게·수준·표·차트·그림·그룹) 추출 점검.
- **`set_template [<이름>] [--json]`**(`studio/set_template.py`): 고를 수 있는 템플릿 목록(이름·라벨·설명, 숨긴 것 제외)과 현재 선택을 보이고, 이름을 주면 `nexa-slide.json` 의 `template` 을 바꾼다(`set_fonts` 와 같은 방식 - 공유 파일에만, PC 별 덮어쓰기 알림). 숨긴 템플릿은 `replacedBy` 를 안내. 반영에는 서버 재시작·`build_deck --force` 가 필요하다고 출력.
- `help`·실행기 설명·웹 세션 턴 프롬프트(PPTX 첨부는 `import_pptx` 로, 테마 변경은 `set_template` 로 하되 웹 세션 안에서는 재시작하지 않고 안내)·`docs/claude-session.md`·`docs/templates.md`·`docs/editor.md`.

## 0.20.0 - 2026-10-14 · 웹 세션 git·push·저장소 루트 권한

- 관리자 "AI 세션 전역 기본"에 **git 기록 허용 · push 허용 · 저장소 루트 접근**(사용자 설정 `sessionAllowGit`·`sessionAllowPush`·`sessionRepoRoot`, 기본 끔, 경고문). 세션 시작 창(허브·Studio)에 전역이 켜진 항목만 "이 세션에 … 허용" 체크(관리자만, 기본 해제, push 를 고르면 git 기록도). 작업 공간 설정에 `false` 로 끌 수 있다.
- 권한: git 기록 = `add`·`commit`·`switch`/`checkout`·`merge`·`branch`·`stash`·`tag`(+조회), push = `push`·`pull`·`fetch`, 저장소 루트 = `--add-dir <루트>` + 루트 아래 Read/Edit/Write(`.git/` 직접 수정 금지). 강제 push·`reset --hard`·`clean`·`rebase`·`config`·`remote`·`git -C`·`restore` 등은 켜도 거절. git 이 대화형으로 묻지 않게(`GIT_TERMINAL_PROMPT=0`·`GCM_INTERACTIVE=never`·`GIT_MERGE_AUTOEDIT=no`).
- 턴 프롬프트(허용 세션만): 저장소 규칙을 따른 커밋 메시지 + `Requested-by: <사용자>` 트레일러, 요청대로 브랜치→병합, push 전 확인·실패는 reply 에.
- 칩·세션 줄·시작 토스트에 `git`·`push`·`root` 배지, 접근 로그 `settings.sessionAllow…:on|off`·`session.start:…:git:push:root`.
- 검증: 임시 저장소(루트 작업일지 + `slides/` 작업 공간 + bare 원격)에서 **실제 sonnet 턴**으로 루트 문서 수정 → commit(트레일러) → push 확인, 거절 경로(전역 꺼짐·codex·권한 JSON) · 권한 강제 확인(`claude -p` 로 강제 push·reset --hard·config·`git -C` 가 DENIED, `git status` 는 ALLOWED, 저장소 변화 없음).

## 0.19.1 - 2026-10-14 · 후속 요청(대화)

- 요청 탭 카드의 **[후속 요청]** — 앞선 요청에 이어 묻거나 답한다(인라인 입력칸, 앞선 답 접어서 인용, ＋ 첨부·Ctrl+V, Enter 보내기). 새 요청에 `parent`·`thread` 가 붙고 대상(슬라이드·요소·영역)은 물려받으며, 원 요청은 그대로 둔다. 세션에는 같은 대화의 앞선 요청·답이 `context`(최근 6개)로 함께 간다.
- 요청 탭은 같은 대화를 한 묶음(연결선·들여쓰기·"후속" 표시)으로, 썸네일 배지는 대화 단위로 하나. 열린 요청의 답(질문)은 노란 줄. "다시 열기" 툴팁에 "답을 달려면 후속 요청".
- 처리 규약: 사용자에게 묻는 reply 면 `done` 으로 하지 않는다(`turn_prompt.md`·`claude-session.md`), 웹 세션은 질문으로 끝나는 reply 인데 `done` 이면 경고 이벤트.
- 검증: 후속 요청 서버 시험 9건(물려받기·후속의 후속·없는 parent 400·brief context·질문 판정) · 헤드리스 스모크(후속 요청 입력·Enter·묶음 표시) · 회귀(c1 실제 턴·c2·e2·b5) 통과.

## 0.19.0 - 2026-10-14 · 표시 언어(영어) · 웹 세션 웹 검색 허용 · 첨부 미리보기 · 서버 작업 카드 개편 · 기동 잠금

- **표시 언어**: 기본 메뉴(☰) "표시 언어" — `System (한국어)` · `English` · `한국어`(✓ 표시). 고르면 새로 고침 없이 즉시 바뀐다. `studio/i18n.js` 사전(약 920개 + 변수 문구 패턴)으로 DOM 글·placeholder·title·`<title>`·confirm/prompt 를 바꾸며, 동적 화면도 `MutationObserver` 로 반영. 시스템 기본 = 브라우저 언어. 저장 `localStorage nexa-lang`, 주소 `?lang=en|ko|system`. 템플릿·시작 내용·글꼴 목록 설명과 슬라이드 내용(데이터)은 번역하지 않는다. `docs/home.md` 표시 언어 절.
- **웹 세션 웹 검색 허용**(관리자): 설정 모달 "AI 세션 전역 기본 → 웹 검색 허용" 을 켜면 세션 시작 창에 "이 세션에 웹 검색 허용"(관리자만, claude 만)이 생기고 그 세션에서만 `WebSearch`·`WebFetch` 가 열린다(curl·wget·powershell·mcp 는 계속 거절). 칩·세션 줄에 "웹 허용", 접근 로그 `settings.sessionAllowWeb:on|off` · `session.start:…:web`, 턴 프롬프트에 출처 URL·`research/<주제>.md`·검색어에 내부 정보 금지 규칙. `docs/server-admin.md` 보안 주의.
- **요청 첨부**: 작은 📎 → 테두리 있는 **＋ 첨부** 버튼(요청 탭·메모 팝오버·서버 작업 요청 양식). 축소판을 누르면 새 창 대신 **화면 위 미리보기(라이트박스+캐러셀, `studio/lightbox.js`)** — ◀ ▶·← →·스와이프·축소판 줄·"n / m", 휠 확대·끌어 이동·두 번 누르기, Esc·바깥·✕, [원본 열기]·[내려받기], PDF iframe, "이 슬라이드의 모든 요청 첨부" 토글. 붙여넣기·끌어다 놓기가 두 번 올라가던 것 수정.
- **요청 탭**: 제목이 연결된 세션의 에이전트에 따라 "Claude/Codex 에게 요청", 세션이 없으면 "AI 에게 요청". 세션이 없는데 대기 요청이 있으면 "세션이 꺼져 있어 처리되지 않습니다 — 웹 세션 시작…", 마지막 웹 세션이 서버 재시작·유휴로 끝났으면 그 사유·시각을 안내 줄·칩 툴팁·칩 메뉴에.
- **서버 작업 카드**(시작 페이지): 최근 작업 항목과 같은 4줄 틀(제목 · 엔진 경로 · 배지 main/작업 브랜치/상태별 요청 수 · 세션 줄 + 오른쪽 끝 알약 버튼), 요청 목록(첨부 축소판), 맨 아래 [요청 추가]. 요청 양식에 첨부(Ctrl+V·끌어다 놓기·＋ 첨부 → `hub/engine/attach/<요청 id>/`, 엔진 세션은 worktree `.nexa/attach/` 사본으로 Read). 처리·승인 대기가 있는데 엔진 세션이 꺼져 있으면 배너 — 관리자 [세션 시작] / 일반 사용자 [관리자에게 시작 요청](묶음 기록, 접근 로그 `engine.start_requested`), 메뉴 "서버 작업" 배지. 요청을 넣을 때·CLI 출력에 "엔진 개발 세션이 꺼져 있어 관리자가 시작해야 처리됩니다" 안내(작업 공간 세션은 원 요청 reply 에 옮겨 적음).
- **서버 2중 기동 경합 수정**: `service.py start` 가 작업 공간 잠금 `out/.studio/start.lock` 으로 줄을 세우고, 서버는 포트를 연 뒤 다른 서버가 먼저 떴으면 물러난다(허브 중계 자동 기동 + `nexa.py restart` 가 같은 초에 들어온 사례).
- 시작 페이지 [세션 시작] 창이 열리지 않던 결함(04f26a4 회귀, `#sessSaveRow` 를 그리기 전에 접근) 핫픽스. `engine_request.py` 는 작업 공간·세션 환경에서 `--kind/--user` 를 무시하고 `session`(승인 대기)으로 강제.
- 검증(격리 환경, worktree 엔진): 웹 검색 허용 25건 · 서버 작업 16건 · 동시 기동 ×4 ×3회 · 첨부 실제 턴(ZEBRA) · B-4/B-5/중계 회귀 · **헤드리스 클릭 스모크**(관리자·일반 사용자, 시작 페이지·Studio 주요 버튼, 콘솔 오류 0 — `scratchpad/smoke.js`).

## 0.18.4 - 2026-10-14 · 언어 이름표 표시 스위치

- 속성 탭 코드 언어 칸 옆에 **표시** 스위치(켜짐 초록) - 캔버스 언어 이름표 표시 여부, ⋯ 더보기 설정과 같은 값(기본 켜짐).
- 이름표의 "· 번호 없음" 표시 제거.
- 줄 번호 보기/숨김 단추도 같은 스위치로.

## 0.18.3 - 2026-10-14 · 코드 언어 이름표 설정

- ⋯ 더보기 → **코드 언어 이름표 표시**(기본 켜짐, 브라우저 기억). 화면 배치 초기화 때 함께 되돌린다.

## 0.18.2 - 2026-10-14 · 언어 이름 Bash

- 코드 언어 이름 "Bash · Shell" → **Bash**(별칭 sh·shell·zsh 는 그대로).

## 0.18.1 - 2026-10-14 · 코드 언어 이름표

- 편집 캔버스의 코드 블록 오른쪽 위에 설정된 언어 이름표(SQL · Rust …, 줄 번호를 숨겼으면 "· 번호 없음"). 편집 화면에만 - 슬라이드·발표·PPTX 에는 없음, 확대와 무관하게 같은 크기.

## 0.18.0 - 2026-10-14 · 코드 언어 35종 하이라이트 · 줄 번호 보기 · 복사

- 코드 요소 `lang` 에 언어 35종: Bash · PowerShell · C · C++ · C# · Java · Kotlin · Scala · JavaScript · TypeScript · JSON · YAML · INI/TOML · HTML/XML · CSS · SCSS/Less · Markdown · Diff · Python · Ruby · Perl · PHP · Go · Rust · Swift · Dart · Objective-C · VB.NET · Lua · R · GraphQL · Makefile · Dockerfile · SQL(기존 전용 규칙) · 일반 글자. 별칭(sh·cs·js·py·rs·html·ini·mssql …) 대소문자 무시. 정의는 `studio/code_langs.json` 한 파일, 화면(`render.js`)과 PPTX(`common.py`)가 같은 알고리즘(주석·문자열·변수·전처리·장식자·숫자·예약어·타입·함수 호출·키·태그·속성).
- `lineNo: false` = 줄 번호 숨김(화면·PPTX).
- 편집기: 속성 탭 언어 = 찾기 목록(입력하면 좁혀짐), 줄 번호 보기/숨김, 📋 복사. 서식 줄에 언어 단추(찾기 메뉴)와 📋. 여러 코드 요소에 함께 적용.
- 편집기 화면 글의 "—" 를 "-" 로, 코드 속성 제목의 설명 제거.
- 검증: `check_parity` 코드 43개(언어 35종 · 별칭 · 모르는 이름 · 대문자 · 이모지 · 줄 번호 숨김) 화면·PPTX 모두 같음(`tests/fixtures/code_samples.json`), 교재 ch00 PPTX 슬라이드 XML 53장 전후 동일(SQL 회귀 없음), PPTX 줄 번호 숨김 확인, headless 편집기에서 언어 찾기(rs → Rust, json)·줄 번호 숨김 확인.

## 0.17.2 - 2026-10-14 · 기본 화면 배치

- 기본 폭: 왼쪽 썸네일 레일 210 → 226px, 오른쪽 패널 330 → 392px. 노트·개요·검사는 아래(최대화 아님)가 기본.
- 이 배치로 처음 열 때 한 번, 브라우저에 저장된 패널 크기·최대화 상태를 비워 새 기본값으로 시작한다(`layoutVer`). 이후 조절한 크기는 다시 기억한다.

## 0.17.1 - 2026-10-14 · 최대화 배치

- 아래 줄 "⤢ 맞춤" 옆 **⛶ 최대화**: 노트·개요·검사 탭과 패널을 오른쪽 패널 아래로 옮겨 가운데를 슬라이드에 쓴다(자동 맞춤). 최대화 중에는 **🗗 복원** 으로 바뀌어 원래 배치로 돌린다. Ctrl+Shift+M, 브라우저 기억, 오른쪽 패널을 숨기면 먼저 복원. 높이는 아래 패널과 같은 스플리터·값을 쓴다.
- 오른쪽 패널에 가로 스크롤바가 생기던 것 정리.
- 최대화 배치에서 높이 스플리터가 노트 탭과 노트 사이에 걸리던 것 - 오른쪽 아래 영역 맨 위(노트 탭 위)로.

## 0.17.0 - 2026-10-14 · 여러 요소 선택·이동·공통 속성 · 패널 크기 조절

- **다중 선택**: Shift/Ctrl+클릭(캔버스·속성 탭 요소 목록), 빈 곳을 끌어 범위 선택, Ctrl+A(이 장 전체). 요소마다 얇은 선택 상자 + 묶음 점선 상자, 서식 줄 맨 앞에 "N개 선택".
- **함께 이동**: 끌기·방향키로 고른 요소 모두(잡은 요소 기준 격자 맞춤, 잠긴 요소 제외). 복제·복사·잘라내기·붙여넣기·삭제·앞뒤 순서도 여러 개(상대 순서 유지).
- **공통 속성**: 서식 줄의 값은 그 속성이 있는 요소 모두에 같은 값으로(글자 크기·글꼴·색·굵게·정렬·줄 간격·채우기·테두리·선·잠금). 속성 탭은 같은 종류 요소 모두에(위치·크기는 선이 아닌 모든 요소, 글자 내용은 주 선택만).
- **✥ 위치 조정(여러 개)**: 선택 묶음 기준 맞춤 6종, 가로·세로 같은 간격 분배, 주 선택과 같은 너비·높이·크기.
- **패널 크기 조절**: 왼쪽 레일에 더해 아래 패널(노트·개요·검사) 높이와 오른쪽 패널 폭도 경계를 끌어 조절, 두 번 클릭 = 처음 크기, 브라우저 기억. 크기가 바뀌면 슬라이드를 새 영역에 맞춰 다시 그린다(확대 "맞춤") - 창 크기·패널 접기도 같은 방식(ResizeObserver). 노트 패널 기본 높이 140 → 98px(70%).
- 검증: headless 브라우저에서 범위 선택 8개 · Shift+클릭 2개 · 함께 이동(둘 다 40px) · 아래 패널 98 → 181px · 오른쪽 330 → 432px 와 그때마다 확대 자동 맞춤 확인.

## 0.16.13 - 2026-10-14 · 내 편집도 "확인함" 전까지 표시

- 현재 편집기에서 수정한 변경(편집)도 다른 변경처럼 썸네일 배지·캔버스 파란 점선으로 표시한다 - 방금 고친 것을 바로 확인하고, "확인함" 으로 숨긴다. (0.16.0~0.16.12 는 내 편집을 기본으로 표시하지 않았다.)

## 0.16.12 - 2026-10-14 · 최근 수정 대상 - 제목 칸 넓힘

- 번호 · 출처 · 시각 칸을 최소 폭으로(시각은 "20분" 처럼 "전" 생략, 툴팁에 절대 시각) - 제목 칸이 남는 폭을 모두 쓴다.

## 0.16.11 - 2026-10-14 · 출처 배지 = 필터 칩 글자 · 단추 묶음 구분선

- 변경 목록·최근 수정 대상의 출처 배지 글자를 필터 칩과 같게: **편집**(현재 편집기, 초록) · **협업**(다른 편집기, 청록) · **AI** · **빌드** · **외부**. "편집기 · 나" 표기는 없앰.
- 필터 칩(무엇을 볼지)과 동작 단추(확인함 · 최근 3개 표시 · 표시 끄기) 사이에 구분선 - 다른 묶음으로 보이게.

## 0.16.10 - 2026-10-14 · 변경 필터·배지 "Claude" → "AI"

- 필터 칩과 출처 배지의 "Claude" 를 **AI** 로(툴팁 "AI에서 수정, 파일 직접 수정은 추정"). 원장 값(`origin: claude`)과 API 는 그대로.

## 0.16.9 - 2026-10-14 · 변경 필터 이름

- 필터 "내 편집" → **편집**(현재 편집기에서 수정), "다른 창" → **협업**(다른 편집기에서 수정). 편집기 배지 툴팁도 같은 말로.

## 0.16.8 - 2026-10-14 · 변경 탭 칩·단추·최근 수정 대상 표 다듬기

- 필터 칩: 높이 고정(개수 숫자 유무와 상관없이 같음), 미선택은 회색 · 선택만 검정 바탕 흰 글자, 마우스를 올리면 글자색 강조.
- 확인함 · 최근 3개 표시 · 표시 끄기: 진한 회색 바탕 기본, 마우스를 올리면 글자색 강조, 칩과의 간격을 조금 넓힘.
- 최근 수정 대상 표가 패널 밖으로 넘치던 문제 - 칸 폭 고정(번호 · 제목 · 출처 · 시각), 긴 제목은 말줄임, 바뀐 종류는 제목 툴팁으로.

## 0.16.7 - 2026-10-14 · 변경 탭 머리 정리

- 제목 오른쪽 **ⓘ** 단추로 설명 보기/숨기기(토글). 다른 단추·객체를 누르면 자동으로 숨긴다.
- 출처 필터를 색 칩으로(전체 · 내 편집 · 다른 창 · Claude · 빌드 · 외부 - 고른 칩은 진한 색), 칩마다 대상 설명 툴팁.
- 확인함 · 최근 3개 표시 · 표시 끄기 를 같은 폭으로 나눈 단추로.

## 0.16.6 - 2026-10-14 · 변경 표시 단추 정리 · 복제한 요소가 표시에서 빠지던 문제

- 변경 탭 단추를 목적별로: **확인함**(최근 변경까지 확인 - 모든 묶음을 미표시로, 이후 묶음마다 "표시"로 다시 확인) · **최근 3개 표시**(최근 묶음 3개의 "표시"를 대신 누름) · **표시 끄기/켜기**(변경 기록을 보지 않고 작업 - 묶음별 상태는 두고 화면 표시만 감춤, 브라우저 기억). 0.16.5 의 "표시 지우기"·"모두 다시 표시"를 대신한다.
- 수정: 묶음 안에서 같은 요소가 추가 → 삭제 → 다시 추가되면(복제 후 지웠다 다시 복제) 중간 삭제의 "사라짐" 이 남아 그 요소가 표시·점선에서 빠지던 문제 - 마지막 상태를 따른다(`ledger._merge_item`). 묶음 응답에 내부 키 `_els` 가 새던 것도 정리.

## 0.16.5 - 2026-10-14 · 변경 표시 - 내 편집도 켜기 · 모두 다시 표시

- 변경 탭 묶음마다 **표시/숨기기** 를 내 편집 묶음에도 - 기본은 표시하지 않지만 "표시" 를 누르면 썸네일 배지·캔버스 파란 점선으로 보인다.
- **모두 다시 표시**: "표시 지우기"(확인한 것으로) 나 숨기기를 되돌려 내 편집이 아닌 변경을 다시 표시한다. 전에는 되돌릴 방법이 없었다.

## 0.16.4 - 2026-10-14 · 변경 탭 "편집기" 배지가 스크롤되지 않던 문제

- 변경 탭 출처 배지 "편집기 · 나" 가 패널을 스크롤해도 제자리에 떠 있고 빨간 테두리가 붙던 문제: 배지 클래스 `editor` 가 글자 편집 상자 규칙 `.editor`(position:absolute · outline)와 이름이 겹쳤다. 배지 클래스를 `o-editor` · `o-claude` · `o-build` · `o-external` 로.

## 0.16.3 - 2026-10-14 · 기록 탭에 last-build.json 이 끼던 문제

- 기록 탭 맨 위에 "빌드 전 · 마지막 빌드 시각" 항목이 보이던 문제: `last-build.json`(백업이 아니라 마지막 빌드 결과 - build 의 편집 보호용)의 이름 `last-build` 도 "-build" 로 끝나 빌드 백업으로 분류됐다. 먼저 걸러 목록에서 뺀다(0.15.x 부터 있던 버그). 이름 정렬상 늘 맨 위에 와서, 되돌리면 "빌드 전" 이 아니라 마지막 빌드 결과로 돌아갔다.

## 0.16.2 - 2026-10-14 · 빈 슬라이드

- 슬라이드 추가 창 맨 위에 **빈 슬라이드** - 템플릿 기본 항목(로고 · 바닥 경로 · 워드마크 · 쪽번호)만 있는 장. 레이아웃 `blank`(레이아웃 탭·content 에서도 쓸 수 있다, 필드 `crumb`). 기본 항목은 템플릿 구조 부품(`foot_parts`)을 따른다.

## 0.16.1 - 2026-10-14 · 레일 "+ 새 슬라이드" = 맨 아래에 추가

- 왼쪽 레일 맨 아래 **＋ 새 슬라이드** 는 지금 슬라이드 다음이 아니라 **맨 마지막**에 넣는다. 특정 슬라이드 다음에 넣을 때는 그 썸네일 오른쪽 클릭 메뉴 "아래에 새 슬라이드…"(기존 동작). 추가 창 안내문도 위치에 맞게.

## 0.16.0 - 2026-10-14 · 변경 원장 - 편집기·Claude·빌드·외부 변경을 덱당 1,000건 보존

- **변경 원장** `decks/.history/<덱>/changes.jsonl`(`studio/ledger.py`): 덱 파일의 모든 쓰기를 한 줄씩 - 출처(editor · claude · build · external)와 확신도(exact · inferred · unknown), 행위(save · restore · build · detect · startup), 주체(세션 라벨 · 편집기 탭 id · 요청 id · 메모), 전후 (버전 · 크기 · sha256 · 직전 백업 파일), 장·요소 단위 diff. 덱당 최근 1,000줄(`nexa-slide.json` `ledger.keep`, `keep+100` 넘으면 압축, `seq` 유지). 교차 프로세스 잠금은 `out/.studio/ledger-<덱>.lock`(msvcrt / fcntl). 찢어진 마지막 줄은 무시. 문서 [docs/change-ledger.md](docs/change-ledger.md).
- 기록 지점 넷: ① `PUT /api/deck`(편집기 저장 · `?origin=claude` 세션 저장 · `?action=restore` 되돌리기, 헤더 `X-Nexa-Tab` 으로 이 창/다른 창 구분, 응답 `seq`) ② `build_deck.py --force`(원자적 쓰기로 바꾸고 build 줄) ③ `GET /api/version` 폴링에서 밖에서 바뀐 덱 발견 - (mtime_ns, size) 서명 → sha256, 1.5초 유예 뒤 원장 꼬리와 대조, 덮이기 직전 상태를 `<시각>-ext.json` 으로 저장(기록 탭 `ext`), 출처는 세션 연결 + `working` 요청 / 감시 세션 작업 중 / 다른 세션 작업 중 → "Claude 추정"(근거를 `evidence` 에), 아니면 "외부" ④ 서버 기동 때 마지막 줄과 파일 해시가 다르면 `startup` 한 줄.
- **`save_deck.py`**: Claude 세션용 저장 CLI - 서버가 있으면 `X-Deck-Version` 을 base 로 PUT(백업·409·원장은 서버가), 없으면 직접 쓰고 원장 줄. `claude-session.md` §3 과 작업 공간 CLAUDE.md 템플릿의 처리 규약을 "파일 직접 쓰기" 에서 "`save_deck` 으로 저장" 으로.
- **비교 규칙을 서버로**(`studio/deckdiff.py`): 0.15.3 편집기 JS `diffDeck` 을 1:1 이식(GEO/TXT 분류 · 60자 전→후 · 엄격 증가 LIS 이동 판정 · 추가/수정/이동/삭제 순서). 동등 비교는 키 정렬 canon + 정수값 float 정규화라 키 순서만 다른 같은 객체는 변경이 아니다(JS 와 다른 점 - 가짜 변경 제거). 요소 200개 상한(`truncated`), 덱 수준 키 변경은 `fields`. 편집기의 JS diff 는 제거(기준 구현은 `tests/deckdiff_ref.js`).
- **변경 탭 재작성**(같은 자리·같은 CSS 축): 출처 필터(전체 · 내 편집 · 다른 창 · Claude · 빌드 · 외부, 브라우저 기억) · **최근 수정 대상** 표(슬라이드별 마지막 변경 - 출처 배지 · 상대 시각 · 종류, 누르면 이동) · 묶음 목록(같은 출처·창에서 `ledger.groupGap` 60초 안의 저장은 한 묶음, 빌드·되돌리기·외부·요청 전환이 경계; 저장 N회(요약)) · 출처 배지(`.org` - 편집기 초록 · Claude 파랑 · 빌드 호박 · 외부 회색 · 추정은 점선 + 툴팁 근거) · **직전으로**(그 변경 직전 백업으로 되돌리기 - 백업이 50개 상한으로 지워졌으면 비활성) · 더 보기. 썸네일 배지·개요 배지·캔버스 점선은 "표시 지우기" 이후의 **내 편집이 아닌** 변경만. 기록 탭 되돌리기도 같은 경로(`restore`).
- API: `GET /api/changes/<id>`(`limit · before · since · origin · slide · group · recent · seq`, 각 줄 `backupExists`), `GET /api/version` 응답 `changes`. `atomic_write` 는 `ledger.py` 로 옮겨 서버·build·save_deck 가 같은 것을 쓴다.
- 검증: `check_changes.py --js` 33건(JS 기준과 동일 - 키 순서·이모지 길이 2건은 의도된 차이) + 속성 검사 3,000회; 임시 작업 공간 서버 시나리오 28건(편집기 저장 · 같은 내용 생략 · 다른 창 · 409 · save_deck 서버/직접 · 직접 쓰기 → Claude 추정 + `-ext` 백업 · 하트비트 없는 외부 쓰기 · 서버 켠 채 build(중복 없음) · touch 무시 · 재시작 startup · group/recent/필터/seq · 복원 · 찢어진 줄 · 압축) 모두 통과; `check_parity -W example` 같음; build 결과 JSON 이 main 과 동일; 교재 ch11 PPTX 슬라이드 XML 전후 동일. 설계 보고서 [docs/research/change-ledger-design.md](docs/research/change-ledger-design.md), 개발 과정 [docs/dev/0.16.0-change-ledger.md](docs/dev/0.16.0-change-ledger.md).

## 0.15.3 - 2026-10-14 · 표 행별 높이 `rowH`

- 표(`table`·`plan-table`)에 **행별 높이 `rowH`**(머리 행부터, `colW` 처럼 비율 - `h` 에 맞춰 나눔, 합을 `h` 와 같게 두면 px 그대로). 없으면 지금처럼 고르게. 모자란 행은 준 값의 평균, 0 이하·숫자 아님이 섞이면 무시. 화면(`render.js rowHeights`)·PPTX(`common.row_heights`) 같은 규칙, 실행계획 해설 표 콜아웃도 행별 위치를 따른다.
- 편집기 표 속성에 "행 비율" 입력. content `table` 레이아웃의 `rowH` 는 숫자(모든 행 같음) 외에 행별 목록(px)도 받는다.
- 검증: `check_parity` 예제·교재 작업 공간(표 30개) 모두 같음, `rowH` 없는 덱의 PPTX 슬라이드 XML 변화 없음.

## 0.15.2 - 2026-10-14 · 최근 작업 상태 표시 간소화 · 세 줄 배치

- 최근 작업 상태 글자("실행 중"·"중지됨")를 빼고 포트만 — 실행 중이면 초록 `포트 N`(실제로 쓰는 포트) + **중지**, 꺼져 있으면 회색 `포트 N`(설정 포트) + **시작**. 버튼으로 상태가 구분된다.
- 최근 작업 항목을 세 줄로: 1줄 제목 · 2줄 경로 · 3줄(오른쪽 정렬) 덱 개수 · 포트 · 시작/중지 · ✕.

## 0.15.1 - 2026-10-14 · 최근 작업 실행 상태 · 시작/중지, 저장소 루트 표식

- 최근 작업 항목마다 **실행 상태와 포트**: 실행 중이면 `실행 중 · 포트 N`(실제로 쓰는 포트) + **중지** 버튼, 꺼져 있으면 `포트 N`(설정 포트) + **시작** 버튼. 상태는 `server.json` 의 주소가 실제로 그 작업 공간을 내주는지 두드려 확인한다(항목들을 동시에).
- 시작은 서버만 띄우고 페이지는 그대로, 중지는 그 작업 공간 서버만 끈다(이 페이지를 내주는 서버 자신은 끄지 않음). `POST /api/project` 의 `start`·`stop`.
- 항목을 누르면 예전처럼 연다 — 이미 떠 있으면 서버를 다시 띄우지 않고 바로 이동(더 빠름).
- **저장소 루트 표식 `.nexa-slide.json`**(커밋): `{"workspace": "ppt"}` — 작업 공간 폴더 이름(slides · ppt · 그 밖의 이름)을 루트에 남긴다. 시작 페이지 열기·엔진 도구(`common.py`)·세션 훅·`init_workspace.py` 가 이것으로 작업 공간을 찾는다 — 이름을 바꾼 작업 공간도 루트에서 `service.py status` 등이 동작하고, 같은 루트에 다시 만들면 기존 작업 공간을 쓴다. 예전 저장소는 `nexa.py update_launcher` 가 더한다.

## 0.15.0 - 2026-10-14 · 여러 PC 에서 같은 저장소 — PC 별 설정 주입

- **PC 별 설정 `nexa-slide.local.json`**(작업 공간, git 제외): 공유 `nexa-slide.json` 위에 덮어써 읽는다(dict 는 안쪽 항목만). 엔진 위치·포트 등 PC 마다 다른 값을 커밋하지 않고 넣는다. 편집기·`set_fonts` 의 설정 저장은 공유 파일에만.
- **`.env` 로 엔진 위치 주입**: 작업 공간 `.env`(git 제외)의 `NEXA_SLIDE_HOME` 이 가장 먼저 쓰인다. 만들 때 샘플 `.env.example`(커밋)과 이 PC 의 `.env`(지금 엔진 위치)를 함께 둔다 — 다른 PC 는 샘플을 복사해 고친다. `.env` 의 다른 값도 엔진 도구에 환경변수로 넘긴다.
- **엔진 위치 순서**: 실행기(`nexa.py`)가 `.env` > `nexa-slide.local.json` > 셸 환경변수 `NEXA_SLIDE_HOME` > 이 PC 의 사용자 설정 > `nexa-slide.json` 순으로 실제로 엔진이 있는 첫 경로를 쓴다. 엔진을 한 번 실행하면(시작 페이지·`service.py start`·`init_workspace.py`) 그 PC 의 엔진 위치가 사용자 설정에 기록된다 — 엔진을 옮기면 새 위치에서 한 번 실행하면 된다.
- 실행기 명령 `engine`(엔진 위치 보기 · `engine <폴더>` 로 이 PC 전용 지정 · `--clear`), 엔진을 못 찾으면 찾아본 곳과 지정 방법을 안내.
- 예전 작업 공간: `python3 <작업 공간>/nexa.py update_launcher`(새 도구 `studio/update_launcher.py`) — 실행기를 바꾸고 `.gitignore` 에 `.env`·`nexa-slide.local.json` 을 더하며, 없으면 `.env.example`·`.env` 를 둔다.
- 시작 페이지 최근 작업·빈 포트 판정이 PC 별 포트까지 본다. `SLIDES.md` 에 "여러 PC 에서 쓰기".

## 0.14.0 - 2026-10-14 · 저장소형 작업 공간 (지정 폴더 = 저장소 루트, 슬라이드 = slides/)

- **지정한 폴더 = 저장소 관리 기준 폴더**: `init_workspace.py <폴더>` 가 폴더 자체가 아니라 `<폴더>/slides/` 에 작업 공간을 만든다 — 실행은 `python3 <폴더>/slides/nexa.py start`. 루트는 사용자가 기초 자료를 모아 정리하고 관련 소스도 개발하는 곳(구조 자유), 슬라이드는 그 자료를 근거로 `slides/` 에서 만든다.
- **루트에는 폴더를 만들지 않는다**: 만드는 폴더는 `slides/` 하나. 루트에는 md 만 — `SLIDES.md`(개념·구조·슬라이드 서버 실행 방법), 없을 때만 `CLAUDE.md`(`@slides/CLAUDE.md` 를 불러옴)·`AGENTS.md`. 이미 있는 파일은 건드리지 않고 넣을 한 줄을 알린다. `slides/CLAUDE.md` 에 "저장소 자료를 근거로" 안내를 덧붙인다.
- `nexa-slide.json` 에 `repo.root`. 폴더 이름이 `slides` 면 그 폴더가 작업 공간(상위 = 루트), 이미 작업 공간이 있는 폴더는 그대로 쓴다. `--flat`(예전 방식) · `--slides-dir`.
- 작업 공간 찾기(`common.py`)·세션 훅이 저장소 루트에서 `slides/` 를 찾는다 — 루트에서 `studio/service.py status` 도 동작.
- 시작 페이지: 만들 위치 = 저장소 루트(작업 공간 `slides/` 표시), git 저장소를 고르면 하위 폴더를 비움, 저장소 루트를 열면 `slides/` 를 연다. 미리보기·데모는 예전처럼 폴더 하나.
- 시작 페이지 **작업 공간 폴더** 칸(저장 위치 아래, 기본 `slides`) — 예: `ppt` 면 `<폴더>/ppt`(`--slides-dir ppt`). 열기는 루트 바로 아래의 작업 공간 폴더도 찾는다.
- 수정: 0.9.0 에서 빠진 시작 페이지 **열기·데모**(`open_ws`·`demo` 없음 → `NameError`, 최근 작업 열기 실패) 되살림.
- 시작 페이지 "명령으로 만들기"의 **bash · zsh** 명령은 경로 구분자를 `/` 로(Windows 도 `D:/…`) — PowerShell 명령은 그대로.
- 수정: 시작 페이지 기준 폴더 설정의 **찾아보기** 창이 설정 창 뒤에 가려지던 문제, **시작용 내용**을 골라도 "빈 시작"으로 돌아가던 문제(템플릿 목록을 다시 그릴 때 선택이 풀림).
- macOS·Linux: 서버 포트 재사용(`SO_REUSEADDR`)을 Windows 에서만 끔 — POSIX 에서 `restart`·다시 열기가 방금 끈 포트를 30~60초 열지 못하던 문제. 빈 포트 판정도 같은 규칙.
  세션 훅의 파이썬 이름을 실행할 때 고름(`python3` 없으면 `python`) — 만든 PC 와 여는 PC 의 OS 가 달라도 동작. 글꼴 포함 저장(`embed_fonts`)은 Windows 가 아니면 글꼴 설치 전에 안내하고 끝냄.
  `service.py stop` 이 이미 끝난 pid 에서 트레이스백 대신 정리. 낡은 `install_fonts.ps1` 안내 → `python3 nexa.py install_fonts`.

## 0.13.4 - 2026-10-13 · Windows venv 서비스 시작 시 콘솔 창 수정

- Windows 에서 venv 의 Python(`.venv\Scripts\python.exe <작업 공간>\nexa.py start`)으로 서비스를 시작하면 빈 콘솔 창이 뜨고, 그 창을 닫으면 서버가 끝나던 문제 수정. venv 의 `python.exe` 는 기본 Python 을 자식으로 띄우는 런처라 `DETACHED_PROCESS`(콘솔 없음)로 띄우면 자식이 새 콘솔을 연다 - `service.py` 가 `DETACHED_PROCESS` 없이 `CREATE_NO_WINDOW` 의 숨은 콘솔을 물려주도록 바꿨다. 시작한 터미널을 닫아도 서버가 유지되는 동작은 그대로(시스템 Python·venv 모두 start·restart·stop 확인).

## 0.13.3 - 2026-10-02 · 시각 템플릿 graphite

- 승인한 참고 덱 101(디자인 시스템 관리자처럼 콘텐츠 덱 정리하기)을 **`graphite`** 템플릿으로: 흰 바탕, 검정 글자, 강조색 없이 회색 단계와 검정 굵기만, 가는 회색 선 구획, 큰 검정 숫자, 모서리 없음, 쪽 번호만(`foot: minimal`). `lecture` 바탕. 등록부에 구현 기록.

## 0.13.2 - 2026-10-02 · 추천 시각 템플릿 4개

- **추천 시각 템플릿 4개** 엔진에 추가(`lecture` 바탕, 색·글꼴·모서리·부품만): `editorial`(미색·명조·진홍, 고정폭 라벨 + 검정 띠) · `ledger`(크림·남색·금색, 명조, 모서리 없음, 남색 띠) · `signal`(노랑·검정·빨강, 굵은 고딕, 검정 띠) · `forest`(숲녹색·크림·테라코타, 명조, 큰 장식 쪽 번호). 레이아웃 견본·시작용 짝 모두 검사 ERROR 0.
- 검토 등록부에는 "추천" 상태 그대로 구현 기록만 남겼다 — `/review` 에서 승인·보류를 계속 정한다.

## 0.13.1 - 2026-10-02 · 템플릿 유형 15개 시작용 기본 구성

- **템플릿 유형 15개 모두 시작용 내용으로**: 목적별로 슬라이드 유형 11~14가지를 섞은 기본 구성(11~17장, 긴 덱은 장 구분 포함). 새로 10개 — `research-report` · `investor-pitch` · `sales-proposal` · `case-story` · `marketing-campaign` · `consulting` · `training-course` · `classroom` · `public-policy` · `talk-story`. 기존 5개(`periodic-report` 등)도 같은 방식으로 늘렸다. 내용은 유형별 예시 — 장을 더하거나 바꾸는 것은 편집기 "유형으로"·"유형 바꾸기".
- 15개 모두 빌드·레이아웃 검사 ERROR 0. 검토 등록부의 템플릿 유형에 구현 기록(승인 상태는 그대로 — 검토는 계속).

## 0.13.0 - 2026-10-02 · 템플릿 부품 · 유형 바꾸기 · 덱·슬라이드 글꼴 · 세션 활동 · 이미지 자리 보완

- **템플릿 부품 `parts`**: 레이아웃 코드는 그대로 두고 공통 부품 모양만 템플릿이 고른다 — `labels: "mono"`, `foot: "band" | "titleblock" | "minimal"`, `pageGhost`. `swiss`(고정폭 라벨 + 아래 띠) · `blueprint`(고정폭 라벨 + 도면 테두리·SHEET) · `archive`(큰 옅은 쪽 번호) · `keynote`(쪽 번호만). 장식은 `role: "decor"` 로 검사에서 뺀다.
- 편집기 **유형 바꾸기**: 썸네일 메뉴 "유형 바꾸기…" — 제목 글자·노트·id 를 남기고 다른 슬라이드 유형으로 바꾼다.
- **덱·슬라이드별 글꼴 세트**(`fontPreset`): 슬라이드 > 덱 > 작업 공간. 슬라이드 속성에서 고르고 편집기·PPTX·검사·쓴 글꼴 기록이 같은 규칙(`preset_fonts` ↔ `presetFonts`).
- **세션 활동 표시**: 새 작업 공간에 Claude Code 훅(`.claude/settings.json` → `nexa.py session_hook`)을 만들어 세션 칩에 "대화 작업 중 N분째 · 요청 n 대기" / "요청 처리 중" / "대기 — 요청 바로 처리" / "다른 세션 N" 을 보인다(`out/.studio/activity.json`).
- 새 작업 공간에 **`AGENTS.md`**(Codex·Gemini CLI·Cursor 용 같은 규칙 — 요청은 1회 대기 반복).
- 시작 페이지: 경로에 `&` 가 있으면 경고하고 명령을 실제 파이썬 실행 파일 경로로 안내(pyenv-win `python3` .bat 대리 실행기 문제).
- `lecture` 알약·태그 글자 15px 로(최소 글자 크기 검사 통과).
- Genspark 이미지 자리: CSS 배경(style 속성·`<style>` 클래스)으로 넣은 사진 11개 보완 — 199개(`04-image-slots.md`).

## 0.12.0 - 2026-10-02 · 승인 템플릿 반영 · 겹치는 기존 것 정리 · 슬라이드 유형 = 장 선별 기준

- **승인한 시각 템플릿 4개** 엔진에 추가: `keynote`(어두운 무대·금색·명조) · `archive`(종이 미색·테라코타·명조) · `blueprint`(도면 청록·주황·각진 모서리) · `swiss`(흰 바탕·빨강 하나·모서리 없음). 레이아웃 56종 견본 검사 ERROR 0.
- **승인한 템플릿 유형 5개 → 시작용 내용**: `periodic-report`(swiss) · `board-decision`(brief) · `ir-finance`(proposal) · `strategy-plan`(proposal) · `lecture-theory`(swiss) — 대표 장 흐름대로, 장마다 노트에 유형·목적(`build_type_starters.py`).
- **겹치는 기존 것은 숨기고 검토 대상으로**: 템플릿 `story`(→ archive)·`report`(→ swiss), 시작용 내용 `weekly-report`·`monthly-report`(→ periodic-report)·`decision-brief`(→ board-decision). `hidden: true` — 목록에서만 빠지고 이미 쓰는 작업 공간·`--starter` 는 그대로. `story-retro` 는 `archive` 로.
- 레이아웃 2종 추가(승인): `donut`(원호를 굵은 곡선으로 — PPTX 편집 가능) · `heatmap`(값 4단 색, 코호트 빈 칸). 결론 패널 색 토큰 `panel`·`on-panel`(어두운 템플릿에서도 읽히게).
- **슬라이드 유형 = 장 선별 기준**: 54개로(도넛·히트맵 추가), 유형마다 고를 신호 `when`. `nexa.py slide_types [낱말] [--json] [--group]`, 작업 공간 `CLAUDE.md` 에 "초안·요청 처리 때 내용 성격에 맞는 유형으로 고른다". 문서 `docs/slide-types.md` 선별 기준.
- 검토 등록부: 승인 안 된 대상 상태 초기화, 승인 대상에 구현 기록("구현됨"), 숨긴 기존 템플릿·시작용 내용을 검토 대상으로(그 템플릿으로 빌드한 미리보기).

## 0.11.0 - 2026-10-02 · 슬라이드 유형 52개 · 새 레이아웃 17종 · 템플릿 유형 15개 · 유형 검토

- **새 레이아웃 17종**(`studio/layouts_more.py`, 기존 요소만 — 렌더러 그대로): 본문 + 결론 패널 · 선 그래프 · 숫자 + 근거 차트 · 범위 막대 · 깔때기 · 선택지 열(추천 강조) · 사분면 · 큰 번호 행 · 트리 · 인물 카드 · 사례 제시 · 사진 도판 · 사진 + 한 문장 · 단계별 풀이 · 확인 문제 · 참고문헌 · 예상 질문. Genspark 전수 조사의 새 유형(03-slide-archetypes) 1·2순위 구현.
- **슬라이드 유형 52개**(`studio/slide_types.json`, 문서 `docs/slide-types.md`): 색·배치가 아닌 목적·구성 기준 8묶음. 유형마다 레이아웃 + 목적에 맞는 예시 내용 + 이미지 자리 안내. `GET /api/slidetypes`(유형별로 빌드한 슬라이드).
- 편집기 **슬라이드 추가 창**: "＋ 새 슬라이드" → 유형으로(목적별 미리보기 카드·찾기) / 레이아웃으로.
- **템플릿 유형 15개**(추천): 156개 덱을 목적·구성·시각 유사성으로 묶음 — 근거 덱·어울리는 시각 템플릿·대표 장 흐름(`docs/research/genspark-skills/05-template-types.md`).
- **검토 등록부**: 추천 상태("추천")와 분석 대상("등록") 구분, **슬라이드 유형 검토**(`/review/slides`, 기본 메뉴) 추가 — 엔진으로 그린 예시 + 근거 장, 템플릿 유형은 대표 장 흐름을 엔진으로 그려 미리보기.

## 0.10.2 - 2026-10-02 · 템플릿 검토를 시작 페이지에

- 검토 등록부를 별도 서버 첫 화면이 아니라 **시작 페이지(허브)에 붙는 페이지** `/review` 로 — 시작 페이지 탭·기본 메뉴 "템플릿 검토", 검토 화면에도 기본 메뉴. API 는 `/api/review/…`, 원본은 `/review/gs/…`(허브 서버가 `review_server` 모듈을 불러 처리, 따로 실행도 같은 경로).

## 0.10.1 - 2026-10-02 · 검토 등록부

- `docs/research/review/` - 템플릿·레이아웃 후보와 참고 자료(덱·사이트·파일)를 등록·미리보기·검토·승인하는 로컬 도구(`review_server.py` → http://127.0.0.1:5590/). 등록일·검토일·승인일·이력·메모를 `registry.json` 에 남기고 최근 등록 순으로 검토한다. 참고 덱은 전체 장 썸네일과 원본 HTML 실제 비율 보기. Genspark 조사 결과(템플릿 후보 8 · 레이아웃 28 · 참고 덱 156)를 `import_genspark.py` 로 등록. 원본은 저장소 밖에서 읽기만 한다.

## 0.10.0 - 2026-10-02 · 변경 기록 · 작업 공간 글꼴 · 글꼴 포함 PPTX · Genspark 전수 조사

- 편집기 **변경** 탭: 밖에서(Claude 등) 바뀐 덱을 다시 불러올 때 전·후를 비교해 장(수정·추가·삭제·이동 - 순서 유지 최장 흐름 밖만 이동)·요소(글자 전 → 후·위치·크기·모양·그림)별로 남긴다. 썸네일·개요 배지, 캔버스 파란 점선, 변경 묶음별 표시·숨기기.
- **작업 공간 글꼴**: 글꼴 파일은 엔진에 두지 않는다(`.gitignore`) — 작업 공간 `fonts/` + `nexa-slide.json` 의 `fontPresets`(전용 세트, 템플릿 세트보다 우선). 서버가 `fonts/` 를 내보내고(`/wsfonts/…`, `GET /api/fontcss` 자동 @font-face), 레이아웃 검사도 `fonts/` 로 잰다. `nexa.py install_fonts`(현재 사용자 설치), 새 작업 공간에 `fonts/README.md`. 추천 글꼴 내려받기 캐시는 엔진 밖으로.
- 편집기 글꼴 표시: 작업 공간 세트를 쓰면 머리줄 칩, ⋯ 메뉴 세트를 템플릿 기본/작업 공간 지정으로 나눔, **글꼴 창**(역할별 글꼴·견본·측정 파일, fonts/ 파일·설치 여부, 세트 JSON 수정·저장 - `POST /api/fonts savePreset`).
- **쓴 글꼴 기록**: 내보낼 때마다 `out/<덱>.fonts.json`(세트·역할별 글꼴·PPTX 에 실제로 들어간 글꼴마다 무료/시스템/전용·원본 파일·설치·포함 허용 fsType) — `font_report.py`.
- **글꼴 포함 PPTX**: 내보내기 메뉴 "PPTX — 글꼴 포함" · `nexa.py embed_fonts <덱>` → `out/<덱>-fonts.pptx`(PowerPoint COM, 쓴 글자만). 작업 공간 글꼴이 설치 안 됐으면 설치할지 묻는다.
- **무료 글꼴 목록·안내 페이지**: `studio/font_catalog.json`(무료 OFL 10종 · 시스템 기본 2종, 이름·라이선스·공식 받는 곳만), `/studio/fonts.html`(규칙, 이 작업 공간 글꼴 상태, 받기 링크, OS별 설치) · `GET /api/fontguide`. 목록 밖 글꼴은 "전용"으로 경고.
- 문서 `docs/fonts.md`, 엔진 `CLAUDE.md` 규칙(글꼴 파일 금지).
- 조사 `docs/research/genspark-skills/` - Genspark 공개 스킬 156개(2,274장) 전수 조사: 01 전수 표 · 02 시각 계열 9묶음과 템플릿 후보 8개 · 03 기존 레이아웃 대응 76% 와 새 유형 28개(우선순위) · 04 이미지 자리 6형태·역할 8가지·어울리는 이미지, `data/`(우리 말 요약만 — 원본은 저장소 밖).

## 0.9.0 - 2026-10-02 · 미리 보기 · 명령으로 만들기 · AI 연결 문서 · 새 덱 안내

- 시작 페이지 **미리 보기**: 템플릿 카드·시작용 내용 카드·새로 만들기 양식에서 템플릿 × 내용으로 실제 빌드한 슬라이드를 창으로 본다(썸네일 → 크게 보기·← →, 덱 탭, "이 조합으로 만들기"). 내용을 고르지 않으면 레이아웃 견본(레이아웃마다 한 장). 사용자 설정 폴더 `hub/preview/<템플릿>--<내용>/` 에 임시 작업 공간을 만들어 빌드하고 엔진·템플릿·내용이 바뀌면 다시 만든다(`GET /api/preview`).
- **명령으로 만들기**: 새로 만들기 양식 아래에 양식 값으로 채운 `init_workspace.py` 명령과 서버 시작 명령을 보여 준다(PowerShell · bash, 복사 버튼, 경고). 서버 `plan`(`POST /api/project action=plan`)이 폴더·포트·명령을 정하고 "만들고 Studio 열기"도 같은 명령을 실행한다.
- 포트 칸: 비우면 비어 있고 최근 작업 공간 설정이 쓰지 않는 포트(허브 포트 제외)를 제안, 적으면 그 포트. 하위 폴더는 폴더·저장소 지정일 때 제목으로 자동 채움(저장소면 `slides`, 직접 고치면 유지, 기본 위치로 돌아가면 비움).
- `init_workspace.py`: `--port N|auto`(쓰는 포트·허브 포트 거절, 다른 작업 공간 설정과 겹치면 알림, 기존 작업 공간은 포트만 변경) · `--build` · `--purpose` `--audience` `--direction`… `--material`…(BRIEF.md) · `--ask-draft` · `--no-remember`. 만든 작업 공간을 최근 작업에 올리고, 끝에 붙여 넣을 수 있는 절대 경로 명령을 안내한다. 브리프·빌드·초안 요청 로직을 허브에서 옮겨 와 버튼과 명령이 같은 결과를 낸다.
- 편집기: 2초 확인에 덱 목록·설정·엔진 버전을 함께 받아(`/api/version` 의 `deckIds`·`decksVer`·`config`·`engine`) 새 덱이 생기면 덱 탭을 바로 갱신하고 "새 덱 — [열기]" 안내, 설정이 바뀌면 자동 다시 적용, 엔진이 바뀌면 [새로 고침] 안내.
- 문서 `docs/ai-editing.md` - 새로 만든 작업 공간에서 AI 로 고치기: Claude Code(터미널·VS Code·Desktop) 상시 감시, 그 밖의 AI(Codex·Gemini CLI·Cursor) 1회 대기 반복·수동 방식, 요청·초안·마무리·문제 해결.
- 수정: `column_chart`·`stack_bars` 필드 예시가 비어 있어 "새 슬라이드"·레이아웃 견본에서 빌드 오류가 나던 문제.
- 조사 `docs/research/genspark-skills/` - Genspark 공개 슬라이드 스킬 156개 전수 조사 계획·원칙·진행 현황(원본은 저장소 밖).

## 0.8.0 - 2026-10-02 · 목적별 시작용 교안 8종 · 목적별 디자인 6종 · 레이아웃 16종

- 시작용 교안(`starters/`): `weekly-report`(8장) · `monthly-report`(11장) · `decision-brief`(2장) · `schedule`(7장) · `story-retro`(12장) · `notice-onboarding`(10장) · `rfp-owner`(12장) · `rfp-response`(14장), `lecture-course` 보강(3일 시간표·한 문장 장). 용도별 인기 템플릿 조사에서 나온 공통 규칙(제목 = 결론, 결론 2장 안, 마지막 장 = 다음 행동, 숫자에 기준·실명·기한, 나쁜 소식 같은 무게)대로 예시를 썼다. `init_workspace.py --starter` 는 시작용 교안이 정한 디자인 템플릿을 기본으로 고른다.
- 디자인 템플릿 6종(`lecture` 바탕, `tokenOverrides` 로 색·글꼴·모서리만): `report`(네이비) · `brief`(차콜·딥 틸) · `story`(미색·테라코타·명조 제목) · `notice`(오렌지·큰 모서리) · `schedule`(블루) · `proposal`(인디고·골드). 칩·글자 최소 15px.
- 토큰: 상태색 `ok`·`caution`·`bad`·`info`·`idle`(+`-container`), 글꼴 키 `heading`(제목용, 기본 = 본문). `template.json` 의 `tokenOverrides` 를 `resolve_tokens` 가 적용(편집기·PPTX·허브 미리보기 공통).
- 레이아웃 16종(`studio/layouts_extra.py`, 기존 요소만 조합): `status_table` · `kpi_tiles` · `issue_cards` · `grid_cards` · `statement` · `quote` · `big_number` · `decision_brief` · `milestones` · `roadmap` · `gantt` · `week_grid` · `photo_text` · `agenda` · `column_chart`(누적·워터폴·합계 막대·여러 판) · `stack_bars`. 공통 필드 `action`(행동 띠)·`footnote`·`kick`.
- `bullets` 에 `aside`(오른쪽 작은 개념 차트 - 세로 막대·가로 누적 막대·범례).
- 문서 `docs/starters.md`(목록·디자인·공통 작성 규칙·레이아웃 필드).

## 0.7.0 - 2026-10-02 · 시작 페이지 · 기본 메뉴 · 제작 도구와 내용 분리

- 엔진에 슬라이드 내용을 두지 않는다: 작업 공간을 못 찾으면 현재 폴더를 쓰지 않고, 서버는 **허브(시작 페이지)** 로 뜬다(포트 5599, 실행 정보는 사용자 설정 폴더). 엔진 폴더 안의 작업 공간(`example/`)은 서버가 열지 않는다. 작업 공간이 필요한 도구는 안내를 내고 끝난다.
- 기준 폴더: 운영체제 기본 문서 폴더(Windows 알려진 폴더 - OneDrive 이동 포함, macOS `~/Documents`, Linux XDG) 아래 `NexaSlide/`, 제작마다 하위 폴더. `NEXA_SLIDE_PROJECTS` · 사용자 설정 `projectsRoot` 로 바꾼다. 사용자가 폴더·저장소를 지정하면 그 아래에 내용과 서버 실행 정보를 넣는다(`studio/paths.py`).
- 시작 페이지 `studio/home.html`(`hub.py`): 새 슬라이드 만들기(템플릿 · 목적·대상·작성 방향·참고 자료 → `BRIEF.md` · 저장 위치 · 첫 초안 요청), 폴더·저장소 열기(폴더 고르기 창, 작업 공간 없으면 그 자리에 만들기), 최근 작업, 튜토리얼, 데모(예제를 기준 폴더로 복사해 열기), 템플릿 목록, 샘플 사이트 등록·둘러보기.
- `/` 이동: 작업할 덱이 있으면 Studio, 없으면 시작 페이지. 만들기·열기는 그 작업 공간 서버를 띄워 Studio 로 넘긴다.
- 기본 메뉴 `studio/menu.js`: Studio·시작 페이지 머리줄 왼쪽 위 메뉴 단추 → 왼쪽 서랍(GitHub 방식) - 홈 · 새로 만들기 · 열기 · Studio · 튜토리얼 · 데모 · 템플릿 · 샘플 · 최근 작업(찾기) · 기준 폴더 설정.
- API: `GET /api/home` · `POST /api/project`(create/open/demo/forget) · `POST /api/settings` · `GET /api/fs`. 문서 `docs/home.md`.
- 0.6.0 시작용 교안(`starters/`)과 함께 병합 - 시작 페이지는 `starters/<이름>/starter.json` 을 인식한다.

## 0.6.0 - 2026-10-02 · 강의 교안 시작용(lecture-course)

- `starters/lecture-course/` - 실제 강의 교재(3일 과정)의 구성을 익명화한 시작용 교안: 공통 표지·전체 목차·EoD(`_common.json`), 과정 안내 장 ch00(본문 24장, 레이아웃 17종 예시)·이론 장 ch01(본문 12장, Mermaid 다이어그램), 일차 이름·표지 배지 선택값. 로고는 자리 표시, 내용은 자리 표시와 일반 예제(주문 관리).
- `init_workspace.py --starter lecture-course` - 시작용 내용·그림 복사, `partLabels`·`coverBadge` 반영, 빌드할 덱 안내.
- `docs/lecture-starter.md` - 구성 순서, 장·절·소분류·실습 번호 체계(장 번호 = 교육 순서), 각주·노트(원문) 규약, 작성 규칙.
- 수정: 작업 공간이 엔진과 다른 드라이브(Windows)에 있으면 실행기 `nexa.py` 안내 문구의 절대 경로 역슬래시가 문법 오류(유니코드 이스케이프)를 내던 문제 - 경로를 `/` 로 쓴다.

## 0.5.3 - 2026-10-02 · 요청 칸 Enter 남기기

- 편집기 요청 탭의 슬라이드 요청 칸: Enter = 메모 남기기(초안), Shift+Enter = 줄바꿈 - 요소 메모 팝오버와 같은 동작. 보내기는 그대로 아래 바 "요청 N개 보내기".

## 0.5.2 - 2026-10-02 · 바닥 각주 가로 배치 · 요청 입력 보관

- 바닥 각주(`role: footnotes`): 위치 표시(crumb)는 각주가 없는 슬라이드와 같은 왼쪽 아래 자리에 고정하고, 각주는 그 바로 위(아래 끝 668, 쪽번호 칩 위)에 9pt(12px)로 1, 2, 3 순서대로 가로로 잇는다. 한 줄 폭을 넘으면 각주 단위로 줄을 바꾼다(`layouts.foot_lines`).
- 바닥 각주 번호는 위첨자 대신 보통 숫자를 굵은 강조색(`==n==`)으로 - 작은 글씨에서도 번호가 잘 보이게. 본문 표식(`[[theory|¹]]`)은 그대로.
- 편집기: 아직 남기지 않은 요청 입력(요청 탭 슬라이드 요청 칸 · 요소 메모)을 덱·슬라이드·요소별로 브라우저에 보관 - 슬라이드를 옮기거나 새로 고쳐도 유지, 메모를 남기면 지움.

## 0.5.1 — 2026-10-01 · 새 프로젝트 시작 도구·설명서

- `studio/init_workspace.py <폴더>` — 작업 공간 뼈대(선택만 담은 nexa-slide.json · 실행기 nexa.py · CLAUDE.md 세션 안내 · 시작용 content · .gitignore · 자리 표시 로고), 빈 포트 자동 선택.
- `studio/layout_samples.py` — 레이아웃 21종과 필드 예시(초안 작성용, 실행기 `nexa.py layout_samples`).
- `docs/new-project.md` — 다른 폴더·저장소에서 VS Code(Claude Code)·Claude Desktop 으로 연결해 초안 작성·검토·내보내기까지, macOS·Windows 명령 병기.

## 0.5.0 — 2026-10-01 · 편집기 UI 개편 (Genspark 작업 화면 방식 차용, 슬라이드 디자인 불변)

- 모드 3분할 **편집(E) · 선택(M) · 그리기(D)** — 선택은 요소를, 그리기는 박스·펜·핀 영역을 눌러 그 자리 **메모 팝오버**(개체 종류별 빠른 칩, Enter = 추가) → 번호 배지·레일 ✎ 배지 → 아래 바 **"요청 N개 보내기"**(초안 → 대기, 즉시 전달). 취소 범위 = 이 슬라이드(없으면 전체).
- 모드 바 아래 **붙박이 서식 줄**: 글꼴 · 크기 px(프리셋)·pt · 글자색 · 굵게 · 정렬 · 줄 간격·세로 정렬 · 채우기 · 테두리 · 선 속성 · 복제 · 삭제 · 잠금 · **위치 조정 ▾**(정렬 6 · 순서 4 · 너비/높이/X/Y). 색은 템플릿 토큰 팔레트.
- 오른쪽 클릭 메뉴, 순서 단축키(Ctrl+] [ · Alt+Ctrl+] [), Ctrl+X/B, 모드 키 E/M/D, 도움말 ?.
- ✨ 레이아웃 고치기(검사 결과를 담아 바로 요청) · ✨ 다듬기.
- 바닥줄: 노트 · 개요 · 검사 탭, ◀ n/N ▶, **확대 10~300%**(Ctrl+휠 포인터 기준 · Ctrl+= - 0 1) · Space+끌기 화면 이동.
- 머리줄: 덱 탭 · ▶ 발표(F5 · Shift+F5 · N 노트·시간) · 기록(자동 백업 되돌리기) · 내보내기 ▾ · 더보기(글꼴 세트·템플릿·단축키).
- **바뀐 것이 없으면 저장하지 않음**. 레일 폭 조절·오른쪽 패널 접기·배치 기억.
- 서버: 요청 `draft`·`region`·`send`·`discard`, `GET /api/history/<id>`. 감시 이벤트에 `region` 포함.

## 0.4.1 — 2026-10-01 · 요청 감시 "가짜 연결" 방지

- Monitor 만료 시 셸만 끝나고 python 감시가 남아 하트비트만 쓰던 문제(편집기는 "연결됨", 요청은 전달 안 됨)를 막음:
  - `--ttl`(`--stream` 기본 1780초) 뒤 `{"event":"ttl"}` 을 내고 스스로 종료
  - `--takeover` 로 남은 이전 감시를 끝내고 넘겨받기

## 0.4.0 — 2026-10-01 · 디자인 템플릿

- `studio/templates/<이름>/`(template.json · tokens.json · design/) — 색·글꼴·글자 크기·검사 기준·디자인 기준 문서를 템플릿으로 묶음.
  - `lecture`(기본): 기존 디자인·크기 그대로(0.3 까지와 결과 동일 확인), 검사 기준 11·8·9pt — 크기 조정은 장 단위 검토에서
  - `lecture-large`: 글자만 일괄 확대(본문 15px · 각주 11px · 경로·쪽번호 12px) — 선택 사항
  - 원칙: 기능(검사·세션 연결·템플릿)은 Genspark 등에서 차용하되 구성·디자인은 기존 형태 유지
- 작업 공간은 선택만: `template`·`fontPreset`. 작업 공간 `tokens.json`·`designCss`·`check.minFontPt` 는 더 쓰지 않는다(`check` 는 ignore·ignoreSlides 만).
  - 글꼴 선택(`set_fonts.py`·편집기)은 `nexa-slide.json` 의 `fontPreset` 을 바꾼다
  - `/studio/tokens.json` 은 템플릿 + 선택을 매번 계산해 준다. `GET /api/templates`
  - `NEXA_SLIDE_TEMPLATE` 로 설정을 바꾸지 않고 미리보기
- 디자인 기준 문서(concept.html·tokens.css)를 템플릿으로 옮기고 회사 로고·문구를 자리 표시로 바꿈.

## 0.3.0 — 2026-10-01 · 레이아웃 검사

- `check_layout.py` + `GET /api/check/<id>` + 편집기 "검사" 탭(저장마다 자동 · 항목 클릭 = 요소로 이동·영역 표시 · 썸네일 ⚠ 배지).
- 규칙: `t1.overlap.text-text` · `t1.overlap.text-crosses-border` · `t2.cutoff.spill` · `t2.cutoff.container` · `t3.offslide` · `t4.font.min`(역할별 최소 pt) · `t5.mono.align`(실행계획 열 정렬).
  Genspark `check_slide_layout` 실측(규칙 id·기하 판정)을 본뜨고, Genspark 에 없는 최소 글자·고정폭 정렬·요소 이동을 더했다.
- 기준 설정 `nexa-slide.json` `check`(minFontPt · ignore · ignoreSlides).
- 검사로 찾은 실제 결함 예(교재 덱): 파일 경로 줄바꿈 겹침, 장 표지 설명 넘침, 8.25pt 글자.

## 0.2.0 — 2026-10-01 · 독립 저장소로 분리

sql-tutorial-with-oracle 저장소의 `ppt/studio`(슬라이드 스튜디오 v0)를 엔진으로 분리했다. 렌더·PPTX 규칙은 그대로다
(분리 전후 ch00·ch18 덱 빌드 JSON 과 PPTX 184·259 파트가 완전히 같음).

- **작업 공간 분리**: `--workspace` / `NEXA_SLIDE_WORKSPACE` / 위로 찾기, 설정 `nexa-slide.json`(경로·`assetRoot`·토큰·브랜드·부 이름·표지 배지·EoD 안내·포트).
  - URL `/studio/`(엔진) · `/out/`(산출물) · 그 밖 `assetRoot`.
- **여러 작업 공간 동시 운영**:
  - 작업 공간별 포트
  - 작업 공간당 서버 하나(중복 시작 거부)
  - 배타적 포트 열기(Windows `SO_EXCLUSIVEADDRUSE`)
  - `service.py start|stop|restart|status|url` 백그라운드 서비스, `status.py`
  - 실행 정보 `out/.studio/server.json`
- **Claude 세션 연결**:
  - `watch_requests.py --stream`(요청 묶음마다 JSON 한 줄 — Monitor 알림), 하트비트 `out/.studio/session.json`
  - 작업 공간당 감시 하나(중복 시 `refused`)
  - 편집기 세션 칩(연결됨/처리 중/연결 없음) · "요청 보내기"/"지금 보내기"(flush) · 요청 상태 `working`
- **배포**: MIT `LICENSE`, `THIRD_PARTY_NOTICES.md`(외부 구성요소 재배포 없음, 회사 CI 미포함), 예제 작업 공간 `example/`(자리 표시 로고), 문서 `docs/` 7편.

## 0.1 — 2026-09 · 슬라이드 스튜디오 v0 (sql-tutorial-with-oracle `ppt/studio`)

덱 JSON 단일 원본, 브라우저 편집기, python-pptx 기본 도형 PPTX, PowerPoint 렌더 미리보기·픽셀 비교, 요청 메모 → 세션 전달(1회 감시).
이력은 원 저장소 git 기록에 있다.
