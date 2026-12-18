# 댓글(MS 식 comments) 설계 - 개발 세션 확정안 (2026-12-18)

> 저장소로 옮긴 것(협업 세션 2026-12-18 · 원본 = 개발 세션 작업 메모). 구현 = feat/comments(387b1d9) · 판 0.26.0 · 결정 DR-P50.
> 공용 모듈의 API · 어댑터 · 저장 형식의 기준은 `studio/nexa-comments.js` 머리 주석이다(이 문서와 다르면 코드 주석이 맞다).

이름: 세 화면 '댓글'(요청 메모 · 시트 메모(노트)와 구분). 공용 컴포넌트 nexa-comments.js + 화면별 adapter.
스레드: { id, author, at(ISO UTC), text, resolved?, replies?: [{id, author, at, text}], anchor }
작성자: /api/config user.id → localStorage nexa-author → "사용자".
앵커 대상이 사라지면(anchorRect null) '위치 없음' 묶음으로 남긴다(조용히 지우지 않는다 - 동시 편집 병합으로 표지가 사라질 수 있어서).

## 1단계 슬라이드
slide.comments[] · anchor {el} | {x,y} · PPTX modern comments 내보내기 + modern/옛 형식 가져오기.

## 2단계 페이지 (DOCX)
- 저장: doc.comments[] (최상위) · deckmerge deck() special 에 id 단위 ilist(답글도 id 단위면 더 좋음).
- 앵커: runs 의 mark `cm` = 공백으로 이은 **정렬된 스레드 id 문자열**("c1 c7") - 겹친 댓글 표현 · sameMarks 의 !== 비교 유지. MARKS 두 곳(nexa-text.js 10 · page_doc.py 19) + _check_runs 형식 검사.
  - 순수 함수: cmAdd(blocks, a, f, id) · cmRemove(blocks, id) · cmIds(blocks) → Set · (nexa-text.js, 표 칸·글 상자 blocks 포함 walk)
  - 번짐: typingMarks alsoLink 목록에 cm(끝에서 치면 빠짐) · 가운데서 치면 범위 안(Word 와 같음) · replaceText 는 잇는다.
  - 서식 지우기(clearMarks)는 cm 을 벗기지 않는다(img 처럼 남김). setMark("cm") 일반 경로 금지 - 전용 함수만.
  - 붙여넣기: 붙는 runs 의 cm id 중 **문서에 이미 있는 id 는 뗀다**(복사 = 복제 금지), 없는 id 는 남긴다(잘라 붙이기 = 이동). 다른 문서에서 온 id(doc.comments 에 없음)는 뗀다.
  - 다 지워진 범위: 스레드는 '위치 없음'(anchor.quote = 달 때의 원문 앞 40자 스냅숏을 스레드에 저장해 패널에 보임).
- 화면: paintRun 이 data-cm · 옅은 배경(해결된 것은 더 옅게 · 고른 스레드는 진하게) · 표지 위치 = [data-cm~=id] getClientRects 첫 사각형의 쪽 오른쪽 여백.
- 머리말/꼬리말(<input>)에는 못 단다(각주와 같은 제한).
- NexaSide showTab 하드코딩 탭 목록(58행)을 일반화(추가 탭 허용).
- DOCX: export_docx _runs 에서 cm 집합이 바뀌는 경계에 commentRangeStart/End(ctx 에 열린 집합 · 문단 넘김) + 끝에 commentReference run · comments.xml(w14:paraId) · commentsExtended.xml(답글 = 별도 w:comment + paraIdParent · done = resolved) · people.xml · rels · [Content_Types] 판정식(632) 수정 · NS w14/w15 · 스타일 CommentReference/CommentText. '위치 없음' 스레드는 anchor.block 문단 머리(없으면 문서 첫 문단)에 점 범위로.
  댓글 없는 문서의 DOCX 는 지금과 바이트 동일.
- import_docx: commentRangeStart/End(w:p 자식 · 502~517) · commentReference(_run 204) · comments/commentsExtended/people lazy → doc.comments + cm 표지.

## 3단계 시트 (XLSX)
- 저장: 셀 키 `cm` = 스레드 객체 하나(Excel: 셀당 스레드 하나) - 셀과 함께 행·열 삽입/정렬/잘라 붙이기로 이동(기존 note 와 같은 경로). 복사 붙여넣기는 cm 을 복제하지 않는다(값·서식만) · 잘라 붙이기는 이동.
- note(메모)와 cm(댓글)은 한 칸에 함께 못 둔다(Excel 과 같음): note 있는 칸에 '새 댓글' → "메모를 댓글로 바꿉니다" 확인 뒤 note 를 첫 글로 옮김 · 댓글 있는 칸의 Shift+F2 는 토스트로 안내.
- 표지: 칸 오른쪽 위 보라 표지(note 의 빨간 삼각형과 구분 · 공용 .nx-cmt 색).
- adapter.label = 'Sheet1!B3' · reveal = 그 시트·칸 선택.
- 병합: deckmerge cell 에서 cm 은 키 하나 = 값 하나(같은 칸 동시 답글은 한쪽이 이김) - 간단하면 답글 id 단위 병합.
- XLSX: xlsxwriter 한계 → wb.close() 뒤 zip 후처리(새 함수 · _shape_fx 선례): xl/threadedComments/threadedCommentN.xml · xl/persons/person.xml · 옛 comments 자리표("[Threaded comment] …" + xr:uid 대응 · write_comment 로 자리표 글 생성) · workbook.xml.rels(person) · sheetN.xml.rels(threadedComment) · [Content_Types]. 댓글 없는 통합 문서는 지금과 동일.
- sheet_import: threadedComment 관계 읽어 cell.cm · 자리표 옛 comment 는 note 로 넣지 않는다 · persons 로 작성자.

## 확인(Office 허락 필요)
PowerPoint · Word · Excel 에서 열어 댓글 창에 스레드·답글·해결이 보이는지, 복구 경고가 없는지.

## 설계 뒤 바뀐 것(구현 중 확정 - 개발 세션 2026-12-18)

- 페이지 anchor = `{ cm: 스레드 id, block: 달 때 문단, quote: 달 때 글 앞 40자 }`.
- 병합: deckmerge(`deckmerge.py` · `nexa-merge.js`)에 runs 의 cm 을 글자 단위로 합치는 `merge_runs_cm`. 댓글 · 답글은 id 단위 병합 · 삭제 대 답글 = 수정(답글)이 이긴다.
- 시트 표지 = `td.cm::before`(보라 · 공용 `--cmt*` 색) · 칸 오른쪽 위 모서리 12px 를 누르면 그 스레드. 붙일 자리의 댓글은 보존.
- 시트 병합 · 가져오기 · 내보내기에서 한 칸에 메모(note)와 댓글이 함께 오면 메모를 답글(author "메모")로 접는다.
- 페이지 본문 우클릭은 브라우저 메뉴 그대로 - '새 댓글' = Ctrl+Alt+M · 댓글 패널 ＋ · 더보기 메뉴 · 표 칸 메뉴. 슬라이드(요소 · 빈 자리) · 시트(칸) 우클릭 메뉴에는 '새 댓글'.
- DOCX: `w:date` = 지역 시각 + `commentsExtensible` 의 dateUtc(Word 16 대조). 글 상자 안 댓글은 그 글 상자가 매인 문단 머리에 점 범위로.
- PPTX: modern comments(`pptx_comments.py`) + commentRel ext.
- 보기 전용 공유(server `share_filter_deck`)는 응답에서 comments · 셀 cm 을 뺀다. 변경 원장에 '댓글' 종류.
- 옆 패널 탭 일반화(nexa-side.js) · 공용 스타일 `.nx-cmt*`(nexa-shell.css).

## 구성

- 공용 `studio/nexa-comments.js`(NexaComments.mount({host, adapter}) · 순수 로직 core) + 어댑터 셋: `studio.js`(슬라이드) · `page.js`(페이지) · `sheet.js` / `sheetcmt.js`(시트).
- 파일 형식: `pptx_comments.py` · `xlsx_comments.py`(xlsxwriter 뒤 zip 후처리) · `export_docx.py` / `import_docx.py` · `import_pptx.py` · `sheet_import.py`.
- 시험: 단위 `nexa_comments_check.js` · `sheet_comments_check.js` · `nexa_text_check.js`(cm) · `comments_pptx_test.py` · `comments_docx_test.py` · `comments_xlsx_test.py` · `deckmerge_cases.json` · 화면 시나리오(협업 세션 `mk_comments.py`).
- 실제 Office 대조(개발 세션 · 2026-12-18): PowerPoint · Word · Excel 16.0 - 복구 없이 열림 · 스레드/답글/해결/작성자 일치 · Office 가 답글을 더해 저장한 파일 되읽기 OK. 댓글 없는 문서의 DOCX 50개는 바이트 동일.
