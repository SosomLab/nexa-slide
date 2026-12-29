# -*- coding: utf-8 -*-
"""nexa-slide 시험 모음 실행기 - 격리된 허브(5799)·작업 공간을 띄워 API·화면(헤드리스 Chrome)·세션 수명을 확인한다. docs/dev/tests.md

    python3 studio/tests/run_all.py                 # 기본 묶음(claude 가 필요한 것은 뺀다)
    python3 studio/tests/run_all.py --sessions      # 웹 세션 시험(c2 - claude CLI·로그인 필요)까지
    python3 studio/tests/run_all.py smoke e4        # 이름 일부로 고르기
    python3 studio/tests/run_all.py --exact e3 deck # 이름 그대로 고르기(엔진 배포가 실패 묶음만 다시 돌릴 때)
    NEXA_TEST_DIR=<폴더>                            # 시험 산출물 자리(기본 <임시 폴더>/nexa-slide-tests - 저장소 밖이어야 한다)

순서가 뜻이 있다: smoke 가 데모 작업 공간(_work/projects/nexa-slide-demo)을 만들고 thread 가 그것을 쓴다.
필요: Python 3.10+, Chrome(헤드리스 화면 시험), Node(헤드리스 실행기·i18n 검사). 운영 포트(5599·5600~)는 쓰지 않는다(5799·565x·5799).
"""
import argparse
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import realpy  # noqa: E402 - venv 런처로 시작했으면 실제 python 으로 다시 실행(PG-137 · 시험 잠금을 잡기 전에)
realpy.ensure("run_all.py")
if realpy.note():
    print(realpy.note().strip(), flush=True)
import testlock  # noqa: F401,E402 - 이 PC 에서 시험은 한 번에 하나(고정 포트·임시 폴더를 같이 쓴다, testlock.py)

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import tmpfiles  # noqa: E402
TESTS = [  # (이름, 실행, 설명, claude 필요)
    ("i18n", ["node", "i18n_check.js"], "i18n.js 문법·중복 키·번역 표본", False),
    ("keysi18n", ["node", "keys_i18n_check.js"], "단축키 도움말 표 조각(공용 · 시트 · 페이지 · 슬라이드)이 영어 사전(en.js + en.keys.js)으로 모두 바뀜 - PG-132", False),
    ("initorder", ["node", "init_order_check.js"], "편집기 init 순서 정적 판정(PG-117 · PG-114) - 문서를 읽은 뒤 입력 리스너를 달기 전에 await 가 없다(시트 · 페이지) · 준비 끝 표지 body.dataset.ready 가 리스너 뒤 · init 안(세 편집기)", False),
    ("smoke", [sys.executable, "smoke_run.py"], "허브·Studio 헤드리스 클릭 스모크(데모 작업 공간 생성)", False),
    ("codex", [sys.executable, "codex_adapter_test.py"], "Codex 어댑터 - turn_cmd 인자·host 있는 실행 파일·windows.sandbox·{shell} 프롬프트(설치 불필요)", False),
    ("engcommit", [sys.executable, "engine_commit_test.py"], "엔진 세션 - 허브 대신 커밋(commit auto)·세션이 되돌린 open 은 다시 보내지 않음", False),
    ("pulse", [sys.executable, "pulse_test.py"], "처리 중 턴의 맥박(wsession.pulse) - 긴 도구 동안 지금 도구·경과·프로세스 생존(가짜 에이전트)", False),
    ("guard",[sys.executable, "settings_guard_test.py"], "paths.remember 가드 - 임시 폴더 작업 공간은 격리 없이는 최근 작업에 올리지 않음", False),
    ("reqcli", [sys.executable, "engine_request_cli_test.py"], "엔진 요청 CLI - --body-file/stdin·래퍼에 잘린 값 거부·applied --applied-commit·--reply-file", False),
    ("reqlife", [sys.executable, "request_lifecycle_test.py"], "요청 수명 주기(reqlive) - 단계 시각(sentAt · deliveredAt · startedAt · doneAt) · 다시 열면 초기화 · 전달 표시가 updated/history/awaiting · 지문을 안 건드림 · 진행 메모 live.json(서버 · Chrome 없음)", False),
    ("regress", [sys.executable, "engine_regress_test.py"], "엔진 회귀(검증 ④) - 복제 엔진에서 변경 없음 0 · 토큰 변경 1(장별) · --allow · 깨진 덱 2 · 원본 불변 · 내장 xlsx 시각만 다르면 같음", False),
    ("wizard", [sys.executable, "template_wizard_test.py"], "회사 템플릿 마법사(0.22.26) - palette 파생·/api/project template·작업 공간 파일 3종·resolve_tokens·PPTX srgbClr·거부·금지 키·권한·git status 불변", False),
    ("e3", [sys.executable, "e3_manual_test.py"], "수동 엔진 세션(watch_engine_requests) 상태·거절", False),
    ("e4", [sys.executable, "e4_manual_stop_test.py"], "수동 세션 수명 - 파이프 닫힘·takeover·웹 끊기", False),
    ("share", [sys.executable, "share_test.py"], "보기 전용 공유 링크(/s/<토큰>/) - 만들기·열람(노트·숨김 장 없음)·허용 목록·비밀번호 잠금·회수·만료·로그에 토큰 없음", False),
    ("reqstagelive", [sys.executable, "reqstage_live_test.py"], "요청 수명 주기 동작 - 실제 서버 · 감시 · 도구 · 화면: 후속 입력칸 보존 · 진행 메모 · 다시 열기(신호로 바로) · 되물음 · 감시 다시 걸기 · 세 편집기 단계 줄 · 영어 · 시작 페이지 · /engine 저절로 갱신", False),
    ("englist", [sys.executable, "englist_test.py"], "서버 작업 목록 - 카드 5건·검색 API·/engine 페이지", False),
    ("editor", [sys.executable, "editor_ui_test.py"], "편집기 UI - 그림·도형·차트·묶음·표·링크·그림자·삽입 패널·팔레트·발표자 보기(scenarios/*.json)", False),
    ("tidy", [sys.executable, "tidy_test.py"], "작업 공간 정리·보관(tidy.py) - 보고·옮김·되돌림·비움·zip, 요청 첨부 정리 API", False),
    ("tidyfast", [sys.executable, "tidy_fast_test.py"], "정리 점검 그림 갈래 빠르게(tidy._ref_index) - 옛 _referenced 기준 구현과 판정·scan 결과 글자 그대로 같음(씨앗 12) · scan(['image']) · 그림 1500·참조 6만 5초 안(서버 없음)", False),
    ("enginetidy", [sys.executable, "engine_tidy_test.py"], "엔진 개발 영역 정리(engine_tidy) - 고아 첨부·worktree 사본·회귀 사본·오래된 로그·시험용 worktree, 남길 것·배포 중 건너뜀", False),
    ("deck", [sys.executable, "deck_test.py"], "덱 관리(deck_admin) - 짧은 해시 id·복제·시작 덱·목록, /api/decks copy·start", False),
    ("clipnative", [sys.executable, "clip_native_check.py"], "PowerPoint 고유 클립보드 형식(clip_native) - 이 PC 에서 한 복사인가(클립보드의 표식 · 읽기만) · 표 형식 패키지(부품 · 표 XML · EMU · 칸 서식 · 테마) · 도형 형식 패키지(lockedCanvas · 도형 · 선 · 묶음 · 그림 부품 · 표) · 차트 제외 · 표식 없으면 쓰지 않음(클립보드는 읽기만 · PowerPoint 안 띄움)", False),
    ("cliprich", ["node", "nexa_rich_check.js"], "서식 있는 HTML ↔ 페이지 블록(nexa-rich.js) - Word 꼴(제목 · mso-list 번호/글머리 · 서식 · 기본 글꼴/크기 빼기 · 빈 문단) · 표(병합 · 열 너비 · 채움 · 머리글) · 그림(블록 · 글자처럼 · 주소 바꾸기) · 웹 목록 · 엑셀 표 · flat · 페이지 → HTML → 페이지 왕복", False),
    ("symbols", ["node", "nexa_symbols_check.js"], "기호 삽입 창(공용 nexa-symbols.js) - 묶음 · 한 글자 · 겹침 없음 · 최근 목록", False),
    ("pageprops", ["node", "page_props_check.js"], "페이지 속성 패널 배선 정적 검사 - 칸 묶음 속성(data-pt · po · pb · pr · toc)이 블록 종류마다 하나 · onPropsChange 분기가 제 묶음 · 목차 분기는 블록 종류 확인", False),
    ("clipgaps9", ["node", "clip_gaps9_check.js"], "클립보드 P3 3차(화면 미연결 - page.js · sheet.js 함수를 떼어) - PG-158 표 칸에 HTML 표 서식 · PG-165 시트 골라 붙여넣기(서식만 · 수식만 · 행/열 바꿈 · 빈 칸 건너뛰기) · PG-177 문단 기준 개체를 다른 문서에 붙일 때 자리", False),
    ("clipgaps10", ["node", "clip_gaps10_check.js"], "클립보드 P3 4차(화면 미연결 - nexa-clip.js · page.js 함수를 떼어) - PG-160 칸 선 칸마다 · 변마다(htmlTable · tableHtml · portableOf · tableObj · 페이지 칸 border) · PG-170 메모장 글이 개체로 붙지 않게(rec.html - match 판정 · 복사 길마다 표시)", False),
    ("htmlgrid", ["node", "html_grid_check.js"], "HTML 표 읽기 특성 고정(PG-159 · F15 - 화면 미연결 · 작은 DOM) - 고정 예제 19개(Excel · Word · PowerPoint · 웹 · 이 앱이 내보내는 표)를 네 읽기(페이지 칸 parseHtmlGrid · 페이지 본문 NexaRich · 슬라이드 NexaClip.htmlTable/htmlGrid · 시트 parseHtmlTable)에 넣은 출력 = 기준선(baseline.json) 글자 그대로", False),
    ("clipppt", ["node", "nexa_clip_ppt_check.js"], "PowerPoint 형식 공용 길(nexa-clip.js - 세 화면) - 공용 모형 → 슬라이드 요소(slideEls · tableObj 칸 서식 · 병합 · pt→px) · 서버가 바꾼 도형 → 공용 모형(portableOf - 표기 벗김 · 화살표 방향 · 꺾은선 조각 · 묶음 · 그림 주소 · 표) · markHtml · nativeSend · pptPaste(그림 · 글 해시 · 대체 · 끄기) - 가짜 fetch", False),
    ("clippaste", [sys.executable, "clip_paste_check.py"], "PowerPoint 도형 → 슬라이드 요소(clip_paste) - 이 PC 의 붙여넣기인가(그림 · 글 sha256 · IEND 뒤 군더더기 · 짧은 글 거절) · 해로운 입력(zip 아님 · DOCTYPE) 거절 · 왕복(요소 → Art::GVML → 요소: rect 반경 · 테두리 · 회전 · 글 표기 · text 줄 간격 · 여백 · ellipse · shape · line · arrow 양쪽 머리 · curve · image 자르기 · 투명도 · group · table-obj 병합) · 예제 덱 전수(클립보드는 읽기만 · PowerPoint 안 띄움)", False),
    ("clipnativeh",[sys.executable, "clip_native_handler_test.py"], "/api/clip-native 처리기(서버 안 띄움 · 가짜 요청) - 입력 검사 400/404/413 · 꺼짐 disabled · 표식 없음 gone(패키지 안 만듦) · 잠김 busy · 표 = Art::Table · 여러 개 = Art::GVML · 둘째 요청은 마지막 패키지 · 차트뿐 type · 만들다 실패 500 · 동시 요청 8초 뒤 busy(클립보드 has/add 바꿔치기 - 사용자 클립보드 안 건드림 · 되돌림)", False),
    ("clipchart",[sys.executable, "clip_chart_handler_test.py"], "차트 주고받기(1221f6b · 0.25.204) 처리기(서버 안 띄움 · 클립보드 바꿔치기) - PowerPoint 꼴 차트 부품 → 슬라이드 차트(chart:true) · 페이지/시트는 그림 · 못 읽는 차트는 그림 · clip-native 차트 꾸러미(차트 부품 + 내장 워크북)", False),
    ("realpy",[sys.executable, "realpy_check.py"], "시험 진입점이 venv 런처로 시작하면 실제 python 으로 다시 실행하는 계획(PG-137) - 명령 · PYTHONPATH(venv site-packages) · 반복 방지 표시 · 요약 경고 줄", False),
    ("officeclip",[sys.executable, "office_live_clip_check.py"], "office_live 클립보드 뒷정리(PG-139) · 서버 응답 대기(PG-136) - 가짜 pywin32 · 시작 줄 · 끝에 비움(예외 · Env 실패 때도) · wait_calls 대기/초과", False),
    ("officerace",[sys.executable, "office_live_race_check.py"], "office_live 클립보드 경합(PG-184) - 가짜 순번 · 임자 · 복사부터 한 번 다시 · 두 번째도 경합이면 RACE · 닫기 · 비우기 거듭", False),
    ("clipnativeapi", [sys.executable, "clip_native_api_test.py"], "/api/clip-native 서버(포트 5669 · 클립보드 읽기만) - 표식 없음 gone(빠름 · 형식 목록 그대로) · marker · els · 본문 꼴 400 · 덱 404 · 413 · nativeClipboard:false = disabled(off)", False),
    ("clippng", [sys.executable, "clip_png_test.py"], "개체 복사 그림 /api/clip-png - 실제 헤드리스 Chrome · 투명 바탕 · 그 요소만 · 작은 상자 · 입력 검사 · chrome.exe · Temp 잔여 없음(클립보드 2단계 ddbeab4)", False),
    ("merge", [sys.executable, "deckmerge_test.py"], "덱·시트 3-way 병합(deckmerge, 동시 편집 1단계) - 요소·속성·셀 단위, 삭제 대 수정, 순서, 수식 계산값 골든", False),
    ("mergesave", [sys.executable, "merge_save_test.py"], "병합 저장(PUT ?merge=1·save_deck) - 편집기 둘·AI 대 사람(사람 우선)·원장 evidence·--no-merge 409·no-base·시트 셀", False),
    ("humanguard", [sys.executable, "guard_human_test.py"], "사람 변경 보호(server._guard_human · 4aefc50) - AI 가 요청 때 읽은 옛 내용으로 저장해도 그 뒤 사람이 고친 곳은 남고 AI 의 다른 변경은 들어감 · 요청 전 사람 변경 · force · 사람 저장 없음 · 같은 내용(13사례)", False),
    ("humankeep", [sys.executable, "human_keep_test.py"], "사람 변경 보존 보완(04200d3 · 6a5a469) - merge3 keep_delete · AI 직접 쓰기 detect 보호(-raw 백업) · external 그대로 · 원장 기준본 · no-base 409 · quiet · 시트 행·열 뒤 AI 옛 판 저장(15사례 · 프로세스 안)", False),
    ("ledgerpin", [sys.executable, "ledger_pin_test.py"], "백업 붙들기 단위(f803640) - ledger.request_ts · pinned_backups(끝나지 않은 요청마다 그 뒤 사람 첫 저장 직전 백업 · 상한 30) · prune_backups(11사례 · 서버 없음)", False),
    ("backuppin", [sys.executable, "backup_pin_test.py"], "백업 50개 상한이 사람 변경 보호 기준본을 지우지 않음(f803640) - 요청 뒤 사람 저장 56번 → AI 옛 내용 저장에도 사람 값 · guard.row = 첫 사람 줄 · 요청 done 뒤 50개로(격리 5743)", False),
    ("proppage", [sys.executable, "proposal_page_test.py"], "페이지 제안 블록 단위(PG-081 · 45ed695) - b:<블록> 수정 · 추가 · 삭제 · '블록 순서' · 골라 받기 · 슬라이드 · 시트 제안은 그대로(서버 없음)", False),
    ("proppagesrv", [sys.executable, "proposal_page_server_test.py"], "페이지 제안 서버 흐름(격리 5747) - save_deck --propose → 블록마다 항목 · 제안 뒤 사람 저장 · b:X 만 받기 · 원장 accept", False),
    ("proptouch", [sys.executable, "proposal_touched_test.py"], "제안 받기 전 '그 사이 바뀜'(82e3314) - proposals.touched 대조 · 격리 5753 목록·미리 보기 touched · 표시된 곳 빼고/켠 채 받기 · 같은 장 다른 요소 [] · 페이지 블록 · 시트 셀", False),
    ("buildedits", [sys.executable, "build_edits_test.py"], "build_deck 사람 편집 검사 확대(59feb7b) - 장 속성 · 순서 · 덱 설정 · last-build 없을 때 원장 editor 저장이면 멈춤 · --discard-edits(8사례)", False),
    ("ops", [sys.executable, "deckops_test.py"], "작업(op) 저장(deckops, 동시 편집 3-4) - 저장본 → 지금 차이를 작업으로·남의 변경 위에 얹기(수정 > 삭제·되살리기·버리기) 골든 - 화면 nexa-merge.js 와 같음", False),
    ("sim", [sys.executable, "collab_sim.py", "--seed", "1"], "다중 창 시뮬레이터(collab_sim, 동시 편집 3-5) - 창 3개가 무작위 편집을 작업 저장·PUT 병합으로 섞어 보내도 자기 몫을 잃지 않고 같은 문서로 모임(덱·시트)", False),
    ("tmpfiles", [sys.executable, "tmpfiles_test.py"], "임시 파일(tmpfiles) - temp_dir·process_dir 정리, 엔진 이름·하루 넘은 것만 쓸어내기(다른 앱 nexa-* 제외), engine_tidy temp 범주, 상태 경고", False),
    ("backupname", [sys.executable, "backup_name_test.py"], "백업 파일 이름(ledger.backup_name) - 한 폴더에 300번 잡아도 이름·시각이 겹치지 않고 순서 그대로(연달아 저장하면 앞 백업을 덮던 것 - PG-118)", False),
    ("sheetdoc", [sys.executable, "sheet_doc_test.py"], "시트 형식 검사(sheet_doc - 도형 통과·거절 · 서버 통째·병합·작업 단위 400 · save_deck)", False),
    ("pptxblank", [sys.executable, "pptx_blank_test.py"], "PPTX 빈 글자 나눔(57e9f0a - 글꼴이 그림 없이 자리만 둔 글자만 BLANK_FALLBACK 조각으로 · blank_chars 흉내)", False),
    ("tblfit", [sys.executable, "tblfit_test.py"], "표 행 높이·열 너비 자동 맞춤(table_row_need · table_col_fit · fit_tables · 검사 t2.cutoff.cell · scale_fonts --fit-tables · /api/fittables) · 쪽 번호 자리표시({page})를 그 장의 쪽 번호로 재기", False),
    ("ledger", [sys.executable, "ledger_verify_test.py"], "원장 재생(ledger verify, 동시 편집 3-5) - 사슬·백업·작업 저장 재생·끝, 변조 감지, 백업 삭제, replay 크기 한도·시트 struct, 요소 순서·quiet 줄, /api/changes 에 replay 없음", False),
    ("reqstage", ["node", "nexa_reqstage_check.js"], "요청 단계 줄 nexa-reqstage.js - 상태 문구 · 옛 항목 · 다시 열기 · 되물음 · 이스케이프 · 타이머 · 영어 + 세션 상태 변화 판정(wsession.js) · 진행 메모만 바뀌면 목록만 다시 읽기 · 후속 입력칸 보존(nexa-requests.js)", False),
    ("comments", ["node", "nexa_comments_check.js"], "댓글 공용 모듈 nexa-comments.js - 순수 로직(add · reply · edit · remove · resolve · sort · clean · ago) + 가짜 어댑터(시트 꼴)로 새 댓글 · 답글 · 해결 · 삭제 · 표지 위치 · reveal · 위치 없음 · 작성자 이름 · Ctrl+Alt+M", False),
    ("cmtpptx", [sys.executable, "comments_pptx_test.py"], "슬라이드 댓글 ↔ PPTX 왕복(pptx_comments.py) - 최신 댓글 파트 · 관계 · 콘텐츠 타입 · creationId · 요소/좌표 · 답글 · 해결 · 한글 · 작성자 2명 · 댓글 없는 덱 무변 · 옛 형식 읽기", False),
    ("cmtdocx", [sys.executable, "comments_docx_test.py"], "페이지 댓글 ↔ DOCX 왕복(export_docx · import_docx) - comments · commentsExtended · people 파트 · 관계 · 콘텐츠 타입 · 범위 Start/End/참조 · 겹침 · 문단 넘김 · 표 칸 · 답글 · 해결 · 한글 · 위치 없음 · 댓글 없는 문서 무변 · page_doc 검사", False),
    ("sheetcmt", ["node", "sheet_comments_check.js"], "시트 댓글(셀 키 cm - sheetcmt.js) - 셀 ↔ 스레드 · 저장 · 메모 → 댓글 · 복사 · 채우기는 복제 안 함 · 잘라 붙이기는 옮김 · 골라 붙여넣기 · 탭 복제 id", False),
    ("nexaborder", ["node", "nexa_border_check.js"], "표 칸 테두리 codec(nexa-border.js · PG-134 ⑤) - 네 형식(슬라이드 borders · 표 객체 bd · 페이지 border · 시트 bd) ↔ 기준 꼴 왕복 · 껍데기(nexa-clip · sheetborder) = 옛 식 · 시트 얇은 실선 보존 · '없음' · '지우기'(세 화면) · 표 객체 붙여넣기 · 두 겹 선", False),
    ("sheetbd", ["node", "sheet_border_check.js"], "시트 칸 테두리(셀 키 bd - sheetborder.js · PG-194) - 읽기(옛 꼴 · {c, w, dash}) · 저장 꼴 · 적용 계획(where 8가지 · 소유 칸 한 곳 · 이웃 변 지움 · 병합) · 겹침(굵은 쪽) · 복사 · 붙여넣기 꼴", False),
    ("sheetbdx", [sys.executable, "sheet_border_xlsx_test.py"], "시트 칸 테두리 굵기 · 모양 XLSX 왕복(export_xlsx 스타일 번호 · sheet_import 역매핑 · 가는 실선 문서는 전과 같음 · 테마 팔레트 · sheet_doc bd 검사 - PG-194)", False),
    ("cmtxlsx", [sys.executable, "comments_xlsx_test.py"], "시트 댓글 ↔ XLSX 스레드 댓글(xlsx_comments.py) - threadedComments · persons · 관계 · 콘텐츠 타입 · 자리표 작성자 tc= · 답글 · 해결 · 한글 · 작성자 2명 · 메모 칸 그대로 · 같은 GUID · 댓글 없는 문서 무변", False),
    ("textmodel", ["node", "nexa_text_check.js"], "글 편집 엔진 nexa-text 모델 연산(runs 정규화·넣기·지우기·쪼개기·합치기·서식) - 페이지 편집기 B1", False),
    ("pagedoc", [sys.executable, "page_doc_test.py"], "페이지 문서 page_doc.py - 새 문서·검사·정규화 - 페이지 편집기 B2", False),
    ("pagerender", ["node", "page_render_check.js"], "페이지 렌더 page-render.js - 블록 → 화면(스타일·목록·표·그림) 규칙 - 페이지 편집기 B2", False),
    ("pagerotwrap", ["node", "page_rotwrap_check.js"], "돌린 그림의 글 비켜 가기(PG-129 · 0.26.9 Word 규칙) - wrapBox = max(Word 레이아웃 상자, 돌린 외접) · floatOf(옆으로 흐름) · reserveOf(위아래) · floatX 단 끝 맞춤 · 0° · 180° 는 전과 같은 값", False),
    ("pageflow", ["node", "page_flow_check.js"], "페이지 쪽 나눔 계산 page-flow.js plan - 밀기·문단 줄 나눔·표 행 나눔·외톨이 줄 - 페이지 편집기 PG-102", False),
    ("nexadoc", ["node", "nexa_doc_check.js"], "문서 뼈대 nexa-doc.js - 자동 저장 상태기계(병합 저장·저장 중 더 고침·409·force·예약) - PG-109", False),
    ("nexasavecycle", ["node", "nexa_save_cycle_check.js"], "자동 저장 한 주기의 중복 직렬화 줄이기(nexa-doc.js saver · stamped · nexa-merge.js planSave · take - 세 편집기 공용 · 화면 미연결) - 저장본 바이트 · 보낸 본문 · 작업 · planSave 결과 = 전 규칙 · 큰 JSON 호출 시트 4·4 → 2·2 · 덱 5·3 → 3·2", False),
    ("nexaclip", ["node", "nexa_clip_check.js"], "개체 클립보드 nexa-clip.js + 공용 배선의 복사·붙여넣기 흐름 62사례(화면 미연결) - 실제 글 + HTML 표식 · 보관 · 화면 사이(슬라이드 → 페이지) · Ctrl+Shift+V 글로 · 옛 표식 · 입력칸 · PowerPoint 표 ↔ 표 객체(3e919ce)", False),
    ("previewshot", ["node", "preview_shot_check.js"], "미리보기를 이미지로 복사(nexa-clip.js shotSize · shotItems · shotCopy - 화면 미연결) - 선명한 100% · 썸네일 보이는 크기 · 메뉴 두 항목 · image/png Promise 쓰기 · 만들기 실패 · 권한 거절 알림", False),
    ("shotmark", [sys.executable, "shotmark_check.py"], "찍기 실패 표식 shotmark.py(서버 · 브라우저 없이 - 작은 PNG) - /api/clip-png 가 흰 판 대신 422 + 까닭: 다섯 필터 · RGB/RGBA · 배율 · 전체 수 · 흔들림 · 정상 그림 = None · 깨진 PNG · 까닭 글(PG-189)", False),
    ("slidecells", ["node", "slide_cells_check.js"], "슬라이드 표의 고른 칸만 복사 · 잘라내기 · 붙여넣기 18사례(화면 미연결 - studio.js 의 함수를 떼어 가짜 표로) - 범위만 든 표 객체 · 서식 굽기 · 합친 칸 · 글만 비우기 · 칸에 붙이기(서식 · 표 늘리기) · 새 줄 크기 = 옆 줄", False),
    ("tblcellsplan", ["node", "table_cells_plan_check.js"], "표 칸 합치기 · 범위 붙여넣기(PG-134 ④) 39사례 - 공용 mergeTargets · mergePlan(N×M · 반쯤 걸친 병합 넓히기 · 띄엄띄엄 거절) · pastePlan(늘리기 · 상한 · 한 칸 채우기 · 병합 실어 옴) · 페이지 mergeTargets = 옛 규칙(무작위 3천) · 페이지 병합 풀기 격자 온전 · 슬라이드 합치기 · 풀기 · 칸 붙여넣기 병합", False),
    ("nexaobjects", ["node", "nexa_objects_check.js"], "개체 조작 nexa-objects.js - 선택·이동·크기 계산 18사례(화면 미연결) - PG-112 · 원래 크기 naturalSize(단위 · max 무작위 5천 · 페이지/슬라이드 원문 함수 · PG-133 ⑩)", False),
    ("sheetdrawpane", ["node", "sheet_draw_pane_check.js"], "시트 틀 고정과 그림 · 도형(sheet.js 원문 순수 함수를 떼어 - 화면 미연결) - 매인 칸 → 사분면 · sticky 층의 이동량(끌어 놓기 · 안내선) · 끌어 놓은 자리의 사분면 · 손잡이 층 = 고른 그림의 사분면 · 스크롤 때 옮기지 않음 · 틀 고정 없으면 불변(배선 정적)", False),
    ("sheetchart", ["node", "sheet_chart_check.js"], "시트 차트(sheetchart.js 순수 - 화면 미연결) - 범위 글 ↔ 범위 · 범위 → 차트 데이터(머리 규칙 · 행/열 · 숨김 · 숫자 형식) · 기본 색 · 그리기 = render.js elChart(슬라이드 renderElement 와 같은 SVG) · 배선 정적", False),
    ("sheettablefilter", ["node", "sheet_table_filter_check.js"], "표 → 범위로 변환 때 같이 지울 탭 필터(sheetx.js tableFilterOwned - 표 범위 · 요약 행을 뺀 머리+본문 · 다른 범위 필터는 남김)", False),
    ("sheetcells", ["node", "sheet_cells_check.js"], "시트 셀 단위 삽입 · 삭제(sheet.js cellShift · cellBlock 원문을 떼어) = sheet_struct.shift_cells 골든(sheet_struct_cases 셀 단위 - JS = Python) · 병합/표/조건부 서식/필터가 걸치면 막기", False),
    ("sheettabrename", ["node", "sheet_tab_rename_check.js"], "시트 탭 이름 바꾸기(sheet.js renameRefs 원문을 떼어) - 칸 수식 · 조건부 서식 수식 · 유효성 · 이름 정의 · 차트 범위 · 칸 링크의 옛 이름! 참조를 새 이름으로(따옴표 규칙 같음)", False),
    ("sheetrowcolmenu", ["node", "sheet_rowcol_menu_check.js"], "시트 행 · 열 삽입/삭제 메뉴 = 엑셀(sheet.js 원문 headMenuItems · gridMenuItems · rowColMenu · insDel · insDelKey 를 떼어 - 화면 미연결) - 머리 메뉴 한 단계(삽입 · 삭제 바로 · 행 높이…/열 너비… · 숨기기 취소 켜짐) · 칸 메뉴 삽입…/삭제…(창 - 행/열 전체면 바로) · 창 고르기 · 기본값 · 단축키 Ctrl++ · Ctrl+- · 보호 · 머리 오른쪽 클릭 선택 · 도구줄 ≤ 14", False),
    ("sheettabzoom", ["node", "sheet_tab_zoom_check.js"], "시트 탭마다 배율(sheet.js 원문 tabZoom · zoomPut · zoomFit · applyTabZoom · keepZoom 을 떼어 - 화면 미연결) - 100% = 필드 없음 · 탭 전환 · 밖의 변경 때만 다시 맞춤 · 미리 보기는 그 화면에서만 · 실행 취소 기록 밖 · 변경 원장 밖 · 선택 영역에 맞춤 · 복제 · XLSX 배선", False),
    ("sheetpicux",["node", "sheet_pic_ux_check.js"], "시트 그림 UX(sheet.js 원문 drawNeed 를 떼어 - 화면 미연결) - 개체 끝이 격자 밖이면 행 · 열 늘리기(끝 칸 + 여유 · 경계 · 선 · 기본 크기 · 숨긴 행 · 한도) · 넣기 · 옮기기 · 크기 · 복제 · 붙여넣기 · 속성 패널 · 차트가 같은 mutate 안에서(실행 취소 한 번) · 열 때는 그리기만(viewDims)", False),
    ("sheetpanelayers", ["node", "sheet_pane_layers_check.js"], "시트 겹층 사분면 층(sheet.js 원문 paneParts · partBox 를 떼어 - 화면 미연결) - 범위 → 사분면 조각(모서리 → 고정 행 띠 → 고정 열 띠 → 스크롤) · 층 좌표 상자(스크롤 값 없음) · 조각 사이 변 · 기준 칸 구멍 · 고정 쪽 층 sticky · 쌓임(띠 칸 2 · 모서리 4 · 머리글 6·7) · 스크롤 때 좌표를 다시 놓지 않음(배선 정적)", False),
    ("sheetfillopts", ["node", "sheet_fill_opts_check.js"], "시트 자동 채우기 옵션 · 빠른 채우기(sheetfill.js 순수 + sheet.js 원문 fillSeries · fillKind 를 떼어 - 화면 미연결) - 셀 복사 · 연속 · 서식만 · 서식 없이 · 일/평일/월/연 단위(값 · 서식 키) · 기본값(메뉴 표시 = 실제 적용) · 항목 조건 · 빠른 채우기 추정 17건(조각 · 앞뒤 글자 · 조합 · 대소문자 · 못 찾음) · 다시 채우기는 기록 없이 · 숨김 · 단축키 · 번역(배선 정적)", False),
    ("sheetfltbtn", ["node", "sheet_filter_btn_check.js"], "시트 필터 ▼ 단추 자리(sheetx.js 원문 fltOff 를 떼어 - 화면 미연결) - 머리 칸 td 안 · 칸 기준 right·bottom · 틀 고정 경계 2px 선 · 병합 머리 칸 · 스크롤 이벤트로 옮기지 않음(배선 정적)", False),
    ("sheetfxbar", ["node", "sheet_fxbar_check.js"], "시트 수식 입력줄 펼치기 · 접기 · 높이(sheetfxbar.js - 가짜 DOM · 화면 미연결) - 줄 수 ↔ 높이 · 끌기 줄 맞춤 · 키 한 줄 · 기억 읽기/쓰기 · 접힘 1줄 휠 · 쉐브론 · Ctrl+Shift+U · textarea 마크업 · Alt+Enter 배선", False),
    ("sheetarghelp", ["node", "sheet_arg_help_check.js"], "시트 수식 인수 도움말(sheetfnargs.js - 화면 미연결) - argAt 지금 함수 · 몇 번째 인수(중첩 · 따옴표 · 배열 상수 · 시트 이름 · 구조적 참조 · 닫지 않은 괄호) · 인수 자료 237개 = FUNCS 1:1 · 선택은 필수 뒤 · 반복은 마지막 · 반복 자리 · 서명 굵게 · 값 제안 거르기 · 함수 · 이름 · 표 · 열 · 탭 후보와 넣기 · 화면 배선", False),
    ("sheetpoint", ["node", "sheet_point_check.js"], "시트 수식 편집 중 칸 · 범위 고르기(엑셀 point 모드 - sheetpoint.js 순수 · 화면 미연결) - 참조를 받을 자리 · 칸/범위/열/행 참조 글 · 넣기 · 바꾸기 · Shift 넓히기 · Ctrl 쉼표 · 탭 이름 따옴표 · F4 순환 · 화살표 걸음(숨김 건너뜀) · + - 수식 확정 · 칸 안/입력줄 배선 정적", False),
    ("sheetrangefinder", ["node", "sheet_range_finder_check.js"], "시트 범위 찾기(Excel Range Finder - sheetpoint.js rfParse · rfMove · rfSize · rfApply 순수 + 화면 배선 원문) - 편집 중 참조 색 상자의 변을 끌어 옮기기 · 네 모서리로 크기 · $ · 열/행 전체 · 탭 앞머리 · 시트 끝 · 뒤집힘 정규화 · 그 구간만 · Esc = 끌기만 취소", False),
    ("sheetgridprep", ["node", "sheet_grid_prep_check.js"], "시트 격자 다시 그리기 빠르게(sheet.js gridPrep · prepOk · merges · sheetx.js dvMarks 를 떼어 + 배선 원문 - 화면 미연결) - 스크롤로 다시 그릴 때 · 탭 전환 때만 그 탭의 사전 결과를 다시 씀(탭별 · 최근 8개) · 문서를 바꾸는 길마다 모두 버림 · 유효성 표지는 그린 칸만 · 그리기 한 번에 한 번 · 탭 전환 한 번 그리기", False),
    ("sheetcalcretain", ["node", "sheet_calc_retain_check.js"], "시트 끝난 계산기 남기기(sheetcalc.js recalc retain · forget - 화면 미연결) - 조건부 서식 · 유효성 판정이 마지막 recalc 의 칸 값 기억을 다시 씀: 계산기 사례 전부 · 조건부 서식 사례 값 = 새 계산기 · 더 계산해도 기억 그대로 · 수동 계산 · VBA 대기 · 순환 · 되돌림 · 순서 의존 · 넘친 칸 모양이 바뀌면 남기지 않음 · forget · 다른 문서 · 배선", False),
    ("sheetcfonce", ["node", "sheet_cf_once_check.js"], "시트 조건부 서식 수식 규칙 한 번만 구문 분석(sheetcalc.js cfTemplate · cfTree · condEval - 화면 미연결) - 칸마다 상대 좌표만 옮긴 트리 = parse(shiftRefs(…)): 수식 풀 + 무작위 3천 × 옮김 16(시트 밖 #REF! · 세 글자 넘는 열) · 판정 condEval 새 길 = 옛 길(cfOld) 3,690규칙(상대/절대/섞임 · 범위 · 열/행 전체 · 다른 탭 · 이름 · 표 [@열] · ROW · INDIRECT · OFFSET · 넘침 · 따옴표 글 · 구문 오류 · 배열 상수) · 보이는 글은 글로 견주는 규칙만", False),
    ("sheetcalcinc", ["node", "sheet_calc_inc_check.js"], "시트 부분 재계산 차등 시험(sheetcalc.js recalc retain 의 부분 길 - 화면 미연결) - 사례 문서 · 생성 문서에 씨앗 고정 무작위 편집 수만 번(상수 · 형 · 수식 · 탭 크기 밖 · 넘침 자리 · 숨긴 행 · 필터 · 이름 · 표 · 탭 · 새 객체(실행 취소) · 여러 칸 · forget · keep) 뒤 부분 길 결과 = 전체 재계산(모든 칸 값 · sp · 반환값) · 부분 길 비율 · 전체로 떨어지는 조건 · 의존 종류별 정해진 사례", False),
    ("sheetfarref", ["node", "sheet_farref_check.js"], "가져오기 한도 밖 칸을 참조하는 수식(PG-232 · 표지 farRef - 화면 미연결) - 표지 칸은 가져온 v 그대로 · 의존 수식은 그 값으로 · 글이 바뀌거나 직접 고치면 풀림 · 부분 재계산(incVerify) 같음 · 화면 배선(setInput · putCell · td.far · 풍선말 en.js) 정적", False),
    ("paneresize", ["node", "pane_resize_check.js"], "패널 크기 조절 띠 공용 컴포넌트(NexaSide.resizer · paneMath - 가짜 DOM · 화면 미연결) - 범위 · 가운데 최소 360(양쪽 패널 함께) · 끌기(live → 놓을 때 기억) · 두 번 누름 · 키(← → ↑ ↓ 8 · Shift 32 · Home/End) · 창이 줄면 보이는 폭만 · 옛 키 옮기기 · 좁은 창 끔 · aria · 세 화면 배선 정적", False),
    ("toolbarprio", ["node", "toolbar_prio_check.js"], "도구줄 넘침 우선순위(PG-194 - 공용 NexaShell.planOverflow · 가짜 DOM · 화면 미연결) - 낮은 것부터 ⋯ · 같으면 뒤에서부터 · 되넣기 · 구분선 정리 · 세 화면(페이지 #tools · 시트 #tools · 슬라이드 #ftb - PG-128) data-prio · 좁은 폭 가늠 · 공용 unpop · data-prio 없는 줄은 끝에서부터 그대로", False),
    ("menukeys", ["node", "menu_keys_check.js"], "공용 메뉴 키 이동(NexaShell.menuStep - 화면 미연결) - 짚은 것 없이도 End = 마지막 · Home = 첫 항목 · ↓ = 첫 · ↑ = 마지막 · 끝에서 돌기 · 꺼진 항목 · 구분선 · 머리 건너뜀 · 하위 묶음 · 맡지 않는 키 · openMenu 배선 정적", False),
    ("nexaprefs", ["node", "nexa_prefs_check.js"], "옵션 창 공용(nexa-prefs.js NexaPrefs - 가짜 localStorage · 화면 미연결) - 끈 것만 \"0\" · 켜면 키 삭제 · 기본 모두 켬 · store 항목이 기존 키(nexa-clipPng · ChgOff · nexaPageRail · langTag) 그대로 · reset · 편집기별 묶음(공통 + 그 편집기) · 설명 · 영어 사전 · ⋯ 더보기 · ☰ 진입점 · 항목마다 끄는 지점 배선 · 번역 범위 .nxp-back", False),
    ("sheetimportui", ["node", "sheet_import_ui_check.js"], "엑셀 가져오기 한도 옵션(0.26.60 - 가짜 문서로 새 문서 창을 돌린다) - '큰 파일도 전부 가져오기' 체크 · 기억 키 · 요청 noLimit · 잘리면 '제한 없이 다시 가져오기'(reimport) · 큰 문서 한 줄 · 시트 띠 · 허브/CLI 인자 · 영어 사전", False),
    ("nexacmd", ["node", "nexa_cmd_check.js"], "기능 찾기 + 넣기 공용(nexa-cmd.js NexaCmd - 가짜 문서 · 화면 미연결) - 등록 · 찾기(화살표 · arrow · 부분 일치) · 최근 쓴 것이 위 · 못 쓰는 항목(흐리게 + 까닭) · Alt+Q · 넣기 패널 묶음(#menu .insq · .insg · .tile[data-ins] 그대로) · 세 편집기 진입점(🔍 · ⋯ 맨 위 · ☰) · 시트 · 페이지 등록표에 공용 도형 목록 전부 · ENGINE_UI · 영어 사전", False),
    ("nexatable", ["node", "nexa_table_check.js"], "표 공용 계산 nexa-table.js - 탭 구분 글 쓰기·읽기 · HTML 표 칸 배치(병합) · 직렬화 18사례 - PG-134 · 고르게 evenSizes(16 + 무작위 5천 · PG-134 ④)", False),
    ("pagetblmerge", ["node", "page_table_merge_check.js"], "페이지 표 합친 칸 계산 - page.js 원문 cellBoxes · mergeRange · tAddRow · tRemRow · tMoveCol: 재현 2건 · 무작위 합치기/행 넣기·지우기 2만 · 열 옮기기(세로 병합 같이 · 가로 병합 거절 · 되돌리기) 2만 - 격자 온전(PG-134 ③⑤)", False),
    ("ctxmenu14", ["node", "ctx_menu14_check.js"], "표 칸 · 시트 칸 오른쪽 메뉴 처음 화면 ≤ 14(DR-P29 · PG-195 - studio.js tableCtxItems·tableCtxMenu · page.js tableMenuItems · sheet.js gridMenuItems 를 떼어 화면 미연결) - 옛 항목(0.26.0) 문구·단축키 빠짐 0 · 묶음 이름 고르기·칸·모양·표(슬라이드 = 페이지) · 시트 넣기", False),
    ("nexashape", ["node", "nexa_shape_check.js"], "공용 모양 칸 nexa-shape.js - 그라데이션 apply · rows · objectSvg · 그림 테두리 apply · rows · 메뉴 · borderCss · 슬라이드 어댑터 테두리 왕복(PG-133 ①②)", False),
    ("nexaprops", ["node", "nexa_props_check.js"], "속성 패널 공용 칸(0.26.56 nexa-shape.js) - 크기 묶음 sizeRows(가로 🔗 세로 · 그림 배율 · 원본 크기 · 원래 크기 · 원본 미확인) · 비율 고정 기억 lockOn · lockedSize · bindSize · 순서 그림 단추 orderRow · orderCan · 세 편집기 배선 · 영어 사전", False),
    ("nexaalign", ["node", "nexa_align_check.js"], "맞춤 · 간격 같게 · 맞춤 안내선 배선(0.26.57 nexa-shape.js alignRow · alignItems · alignMenu · alignCommands · alignTo / nexa-prefs.js guides - 가짜 localStorage · 화면 미연결) - 8단추 title/aria-label/disabled(하나 · 둘 · 셋 · 시트 하나 · 토글) · 메뉴 맞춤 › · 기능 찾기 8개 · 세 편집기 배선 · 안내선 그리기 공용 · 옵션 편집 탭 · 영어 사전 · CSS 한 곳", False),
    ("shapestyle", [sys.executable, "shape_style_test.py"], "공용 모양 DrawingML · 검사 · 내보내기/가져오기 - 그라데이션 · 그림 테두리 · 자르기 · 투명도/대체 텍스트 · 화살표 머리 · DOCX/XLSX 왕복(PG-133 ①②⑥⑦⑧⑨ · 297사례)", False),
    ("impforce", [sys.executable, "import_force_test.py"], "import_pptx --deck --force(5ef42dc) - 새 덱은 백업 없음 · --force 없으면 거절 · 덮을 때 .history/<덱>/*-import.json = 직전 판 · 원장 import 한 줄(origin external · before.backup)", False),
    ("nexafollow", ["node", "nexa_follow_check.js"], "밖의 변경 따라가기 NexaDoc.follower - 판 폴링·실시간 연결·재진입·지워진 문서 판정 계산 18사례(화면 미연결) - PG-109", False),
    ("nexahistory", ["node", "nexa_history_check.js"], "실행 취소·다시 실행 NexaDoc.history - snapshot·undo·redo·봉인 계산 16사례(화면 미연결) - PG-109", False),
    ("nexahistoryshare", ["node", "nexa_history_share_check.js"], "큰 시트 실행 취소 기록 조각 공유(0.26.75) - NexaDoc.sheetPieces split/unsplit 동일성(무작위 덱 · 숫자 키 · __proto__ · cells 없는 탭) · 칸 3.6만 50번 고침 = 조각 묶음 · 같은 조각 ≥95% · 글자 수 <5% · 힙 < 전 방식 20% · undo/redo 50번 왕복 · 섞은 편집 왕복 · 작은 덱 문자열 그대로 · 봉인 · revive · drop · reset · 한도 150(화면 미연결)", False),
    ("nexaexport", ["node", "nexa_export_check.js"], "내보내기 흐름 NexaExport - 진행 표시 · 두 번 누름 · before · onStatus · 실패 알림 · ⬇ 링크 · 받는 이름 18사례(DOM 없음) - PG-013", False),
    ("pageflowui", [sys.executable, "page_flow_ui_test.py"], "페이지 쪽 나눔 화면 page-flow.js - 빈 자리 끼우기(밀기·빈 줄·빈 행)·글 편집 유지·걷기 - 헤드리스 Chrome - PG-102", False),
    ("pagedocx", [sys.executable, "page_docx_test.py"], "페이지 DOCX 내보내기 export_docx.py - 구조(XML) 사례 - 페이지 편집기 C1", False),
    ("pagetpl", [sys.executable, "page_templates_test.py"], "페이지 템플릿 11종 page_templates.py - 형식·미리 보기·만들기 - 페이지 편집기 C2", False),
    ("pagemerge", [sys.executable, "pagemerge_test.py"], "페이지 문서 병합(deckmerge) - 블록·표·쪽 설정·머리말·스타일 단위 - 페이지 편집기 C3", False),
    ("pagemergejs", ["node", "pagemerge_check.js"], "페이지 문서 병합 화면판(nexa-merge.js) - pagemerge 와 같은 사례", False),
    ("pagediff", [sys.executable, "pagediff_test.py"], "페이지 문서 변경 비교 deckdiff.diff_page - 페이지 편집기 C3", False),
    ("pageword", [sys.executable, "page_word_test.py"], "페이지 DOCX 를 Word 로 열기(템플릿 11종·종합 문서·PDF) - Word 가 없거나 사용자 Word 가 떠 있으면 SKIP", False),
    ("hubpage", [sys.executable, "hub_page_test.py"], "첫 문서로 페이지 - init_workspace --kind page · 허브(실험 꺼짐/켬) 계획·만들기 · 시작 페이지 종류 단추(격리 허브 5799)", False),
    ("pageimport", [sys.executable, "page_import_test.py"], "Word 문서 가져오기 import_docx - 우리 내보내기와 왕복 - 페이지 편집기", False),
    ("linestyle", [sys.executable, "line_style_test.py"], "선 모양 · 화살촉(0.26.62) - shape_style 이름 · 값 = 슬라이드(common · render.js · nexa-shape.js) · check_arrows · ends_xml · ends_from_ln · page_doc · sheet_doc 검사 · DOCX prstDash · headEnd/tailEnd type · w · len · 가져오기 왕복 · 옛 꼴 a:ln 글 그대로(Office 없음)", False),
    ("objlink", [sys.executable, "obj_link_test.py"], "개체 링크(0.26.61) - 거르기 link_safe(화면 linkSafe 와 같은 규칙) · page_doc · sheet_doc 검사 · DOCX 도형 · 그림 a:hlinkClick + 관계 · 문서 안 책갈피 · 가져오기 왕복(Office 없음)", False),
    ("pictone", [sys.executable, "pic_tone_test.py"], "그림 톤 · 효과(0.26.63) - 페이지 · 시트 그림 tone · frame · glow · 도형 glow · softEdge = 슬라이드 값(render.js · export_pptx 원문) · page_doc · sheet_doc 검사 · DOCX · XLSX(메모리) a:grayscl · a:lum · a:duotone · a:glow · a:softEdge · 액자 · 가져오기 되읽기 · 옛 꼴 글 그대로(Office · 임시 폴더 없음)", False),
    ("picborder", [sys.executable, "pic_border_dash_test.py"], "그림 테두리 선 모양 9가지(0.26.65) - border.dash = 도형 선과 같은 이름 · 화면 CSS(render.js · page-render.js 가까운 dotted · dashed) · 슬라이드 PPTX prstDash · 옛 값 spPr 그대로 · PPTX 가져오기 되읽기 · DOCX · XLSX(메모리) prstDash · page_doc · sheet_doc 검사(Office · 임시 폴더 없음)", False),
    ("importborder", [sys.executable, "import_border_test.py"], "가져오기 그림 테두리(0.26.66) - shape_style.border_from_ln = line_xml 의 역(선 모양 9가지 · 색 · 투명도 · 굵기 · 없음 · noFill · 테마 색 · 못 푼 색 lost) · DOCX 떠 있는 그림 왕복 · 테마 색 경고 · 줄 안 그림은 붙이지 않음 · XLSX(메모리) _pic_props · _theme_rgb(Office · 임시 폴더 없음)", False),
    ("docxgroup", [sys.executable, "docx_group_import_test.py"], "DOCX 묶음 도형 가져오기(0.26.70) - wp:anchor 안 wpg:wgp 를 풀어 wsp → 도형 · pic → 그림 개체(좌표 = 앵커 + (off - chOff) × extent/chExt · 중첩 합성 · 배율 · chOff) · 자식 링크 · 대체 글 · 못 옮긴 자식(lost grp_child · 글 상자 글은 문단) · 돌린 묶음 = 전과 같이 · AlternateContent 한 번만 · 글 뒤 · 문서 차례 · page_doc 검사(메모리 · Office · 임시 폴더 없음)", False),
    ("exportnotice", [sys.executable, "export_notice_test.py"], "내보내기 알림(0.26.65) - 흐림 톤 그림 수(shape_style.export_notes) · export_docx · export_xlsx 의 notice: 줄 · server.export_warnings → 응답 warnings(DOCX · XLSX) · 편집기 끝 알림(nexa_export_check W1 · W2)(서버 · Office · 임시 폴더 없음)", False),
    ("mermaidreuse", [sys.executable, "mermaid_reuse_test.py"], "다이어그램 PNG 다시 쓰기(0.26.74) - /api/mermaid 가 임시 폴더에 그린 뒤 같은 바이트 PNG + 같은 코드 .mmd 면 그 파일 · 다른 코드 · 짝 없는 그림은 새 파일 · 실패면 그림 폴더에 남기지 않음(가짜 npx - mermaid-cli · Chrome 안 띄움 · 함수만 떼어 · 임시 폴더 tmpfiles)", False),
    ("docxmediadedup", [sys.executable, "docx_media_dedup_test.py"], "DOCX 내보내기 그림 중복 제거(0.26.74) - 같은 바이트 · 같은 확장자 그림은 media 파트 · 관계 하나(블록 · 떠 있는 개체 · 줄 안 그림) · docPr id 그대로 · 겹침 없는 문서는 전과 같다(메모리 · 파일 없음)", False),
    ("samebytes", [sys.executable, "same_bytes_test.py"], "같은 바이트 그림 다시 쓰기(0.26.74) - same_bytes.same_bytes_path(크기 먼저 · 해시 기억 · 바이트 직접 견줌 · 확장자 · 숨김 · accept) · /api/image 같은 그림 두 번 → 파일 하나 · 응답 꼴 그대로(함수만 떼어 · 임시 폴더 tmpfiles)", False),
    ("deckgzip", [sys.executable, "deck_gzip_test.py"], "덱 읽기 응답 압축(0.26.74) - GET /api/deck 이 _gz 를 거친다(1KB 이상 · gzip 받음) · 풀면 파일 바이트 그대로 · X-Deck-Version · no-store 유지 · 작은 덱 · gzip 안 받음은 전과 같다(server.py 에서 함수만 떼어 · 서버 · 파일 없음)", False),
    ("pagewordimp", [sys.executable, "page_word_import_test.py"], "Word(COM)가 만든 .docx 가져오기 - 스타일·서식·목록·표 병합·그림·머리말·경고(Word 없으면 SKIP)", False),
    ("pageui", [sys.executable, "page_ui_test.py"], "페이지 문서 화면(헤드리스 Chrome) - 숨김 스위치·만들기·저장 검사·종류별 이동·page.html 편집·두 창 관찰", False),
    ("textui", [sys.executable, "nexa_text_ui_test.py"], "글 편집 엔진 nexa-text 입력(헤드리스 Chrome · contenteditable 호스트 · 파일로 연다) - 페이지 편집기 B1", False),
    ("textime", [sys.executable, "nexa_text_ime_test.py"], "글 편집 엔진 nexa-text 한글 조합(CDP Input.imeSetComposition·insertText·dispatchKeyEvent 로 실제 조합 이벤트) - 페이지 편집기 PG-032", False),
    ("autostart", [sys.executable, "autostart_test.py"], "허브 자동 시작(service.py autostart) - 로그온 시 실행 명령·worktree·작업 공간 거절(이 PC 설정은 바꾸지 않음)", False),
    ("struct", [sys.executable, "sheet_struct_test.py"], "시트 행·열 구조 작업(sheet_struct, 동시 편집 3-2) - 셀 키·병합·너비·틀 고정·수식 참조(열 전체·행 전체·H2#) 골든 - 화면 shiftAxis 와 같음(sheetstruct_test)", False),
    ("deploy", [sys.executable, "engine_deploy_test.py"], "엔진 배포(engine_deploy) - 계획·병합 커밋·push·적용됨·충돌 시 main 불변·겹치는 미커밋 변경·새 실패만 막는 시험 비교(임시 저장소)", False),
    ("englink", [sys.executable, "engine_link_test.py"], "엔진 요청 ↔ 원 요청 연결(engineRequest 배지)·done 알림·applied 자동 재개", False),
    ("content_i18n", [sys.executable, "content_i18n_test.py"], "견본 내용 언어(content_i18n) - layout_samples --lang en · /api/slidetypes?lang=en · tr()", False),
    ("numfmt", [sys.executable, "numfmt_test.py"], "표시 형식 엔진(numfmt.py · nexa-numfmt.js 같은 사례 파일 numfmt_cases.json) - 구역 1~4 · 조건 · 색 · 0 # ? · 천 단위 · % · 지수 · 분수 · 회계 · 날짜·시간 · 경과 시간 · 로캘 기호 · 내장 형식 번호", False),
    ("sheetcalc", [sys.executable, "sheetcalc_test.py"], "시트 수식 계산기(sheet_calc·sheetcalc.js 같은 사례 174개 - 집계·조건·조회·글·날짜·배열·넘침·표·다른 탭·순환 참조)", False),
    ("sheetfarrefpy", [sys.executable, "sheet_farref_test.py"], "가져오기 한도 밖 참조 표지(PG-232) - sheet_import.far_mark · import_xlsx(메모리 xlsx · 작은 한도 - 잘림 · 안 잘림 · 전체) · sheet_calc.recalc 표지 칸 v 그대로 · sheet_doc farRef 검사 · server._import_norm 이 farRef 를 해시에서 뺌(Excel · 임시 폴더 없음)", False),
    ("xlsxstream", [sys.executable, "xlsx_stream_import_test.py"], "큰 XLSX 가져오기 흘려 읽기(0.26.72 · PG-233) - 시트 칸 · 공유 문자열을 iterparse 로(_stream_cells · _stream_si) · 옛 구현(통째로 fromstring)과 결과 · 경고가 같음(병합 · 숨김 · 수식 · 공유 수식 · 한도 밖 · farRef · 조건부 서식 · 링크 · 서식 있는 글 · 12000 행) · 3만 행 최대 메모리 상한(Excel · 파일 없음)", False),
    ("vba", ["node", "vba_test.js"], "VBA 실행기(vba.js) - 셀에서 부르는 Function·제어문·배열·Range·ByRef·내장 함수·못 쓰는 문법은 엑셀 값 유지", False),
    ("tplrec", [sys.executable, "template_rec_test.py"], "템플릿 추천 점수(0.25.15) - 사용 ×10 · 미리 보기 ×3 · 비슷한 색 ×2 · 중복 묶음", False),
    ("reqstatus", [sys.executable, "request_status_test.py"], "요청 상태·답 쓰기 도구(ded1469 · DR-P25) - 파일 길 12가지(working · done · open · 답만 · --reply-file · 표준 입력 · 잘린 값 거부 · 오류들 · 주의) · 서버 길(격리 5756) · 권한 deny ./<덱 폴더>/*.json(작업 공간 · 덱 폴더 이름 바꿈 · 웹 세션) · 세션 지침", False),
    ("srvparent", [sys.executable, "server_parent_test.py"], "시험이 띄운 서버는 띄운 프로세스가 끝나면 끝난다(d88f64e · EXIT_WITH_PARENT) - 가운데 프로세스 강제 종료 → self 10초 안 포트 닫힘 · none/other 남음 · 남은 서버는 시험이 끝냄(격리 5755)", False),
    ("pgtplrec", [sys.executable, "page_tpl_rec_test.py"], "허브의 페이지 템플릿 추천(PG-071 · e7e441d) - count_used · page_template_rec · /api/home rec.used · 시작 페이지 칩 순서·N회·계획 본문 · 최근 없음 = 예전 화면(격리 허브 5751 · NO_OFFICE)", False),
    ("pptstart", [sys.executable, "pptx_start_test.py"], "PPT 파일로 시작(0.25.14) - 새로 만들기 deckFrom → init_workspace --pptx-import → 가져온 덱이 첫 덱", False),
    ("vbasafe", [sys.executable, "vba_safety_test.py"], "VBA 보안(0.25.8) - 위험 코드 검사 화면·Python 같음, 내보내기는 늘 소스로 다시 쓴 프로젝트(p-code 버림)·--no-macros·깨진 프로젝트는 매크로 없이", False),
    ("pyshim", [sys.executable, "py_shims_test.py"], "세션 python3 대리 파일(0.25.19) - 스토어 대리 실행기가 PATH 앞에 있어도 cmd·PowerShell·Git Bash 의 python3 = 서버 파이썬", False),
    ("sheetfont", [sys.executable, "sheet_font_test.py"], "시트 글꼴(0.25.18) - 문서 fontPreset·셀 font(역할·이름) → xlsx 글꼴, 가져오기는 칸 글꼴을 되살린다", False),
    ("sheetrt", [sys.executable, "sheet_roundtrip_test.py"], "시트 엑셀 왕복(내보내기 → 가져오기 - 값·수식·서식·병합·숨김·유효성·조건부 서식·메모·넘침·표)", False),
    ("xlsxprep", [sys.executable, "xlsx_prep_test.py"], "시트 XLSX 내보내기 수식 준비 빠른 길(0.26.48 _fast_prepare) - 수식 27꼴 결과 = XlsxWriter 원래 함수 · 판이 바뀌어 소스 꼴이 다르거나 못 읽으면 원래 함수 그대로 · `if _PREP:` 안에서만 바꿔 끼움", False),
    ("xlsxrot", [sys.executable, "xlsx_rot_anchor_test.py"], "시트 도형 XLSX 회전 앵커(PG-129) - 45~134°·225~314° 도 twoCellAnchor(돌린 상자의 칸 · 숨긴 열) · 그 밖의 앵커는 예전 출력과 글자 그대로(내보내기만 · Office 없음)", False),
    ("xlsxlinestyle", [sys.executable, "xlsx_line_style_test.py"], "시트 선 모양 · 화살촉 XLSX(0.26.62) - 연결선 a:ln prstDash + headEnd/tailEnd type · w · len · 닫힌 도형 테두리 prstDash 같은 이름 · 옛 꼴 a:ln 글 그대로(Office 없음)", False),
    ("xlsxobjlink", [sys.executable, "xlsx_obj_link_test.py"], "시트 개체 링크 XLSX(0.26.61) - 그림 · 도형 xdr:cNvPr a:hlinkClick + drawing 관계(주소 External · #탭!A1) · 링크 없으면 전과 같은 글 · 가져오기 _pic_link(Office 없음)", False),
    ("nooffice", [sys.executable, "no_office_test.py"], "NEXA_SLIDE_NO_OFFICE=1 - XLSX 가져오기가 Excel(COM)을 띄우지 않고 파일 안 그림 길로(5fcd3ff · 안전장치 = 가짜 which)", False),
    ("xlsxshapeimp", [sys.executable, "xlsx_shape_import_test.py"], "XLSX 도형 · 선 가져오기(0.26.68) - Excel 이 없을 때 xdr:sp · xdr:cxnSp → 시트 벡터 도형(sheet_import._sp_drawing · 모양 다섯 · radius · 회전 · 뒤집기 · 선 flip 네 조합 · 화살촉 · 선 모양 9 · 채움 테마/색 변형/style/그라데이션 · 그림자 · 효과 · 링크 · 글 · 근사 · 건너뜀) · _import_pictures 메모리 zip · XlsxWriter 메모리 왕복 · validate(Office · 임시 폴더 없음)", False),
    ("xlsxshapert", [sys.executable, "xlsx_shape_roundtrip_test.py"], "XLSX 도형 · 선 왕복(0.26.68) - export_xlsx → NEXA_SLIDE_NO_OFFICE=1 to_doc 로 다시 가져오면 닫힌 도형 · 글 상자 · 선 · 화살표가 벡터 도형으로 · 그림 이름 그대로 · validate(안전장치 = 가짜 which · tmpfiles)", False),
    ("fetch", [sys.executable, "fetch_asset_test.py"], "공개 웹 파일 가져오기(fetch_asset, 엔진 요청 #17) - https·공인 주소만·리다이렉트 재검사·크기·assets/·fonts/ 만·내용 검사·--force 백업·--brand·웹 검색 허용 세션만(인터넷 접속 없음)", False),
    ("runs", [sys.executable, "runs_test.py"], "인라인 강조 겹치기(runs) - Python·render.js 같은 결과", False),
    ("effect", [sys.executable, "effect_test.py"], "그림 프레임 효과(effect·effectLevel) - PPTX XML(softEdge·glow·roundRect·ellipse·테두리)·render.js CSS", False),
    ("tableobj", [sys.executable, "tableobj_test.py"], "표 객체(table-obj, 0.22.17) - 리졸버 우선순위·span·변환 왕복·PPTX 셀 서식", False),
    ("uxpack", [sys.executable, "uxpack_test.py"], "편집 편의 묶음(0.22.14) - 검사 대비·대체 텍스트, PPTX descr, 유인물·노트 PDF(Chrome)", False),
    ("chart", [sys.executable, "chart_test.py"], "차트(0.22.13) - 누적 가로·100% 누적·콤보(보조 축)·축 제목·숫자 형식 PPTX XML·render.js", False),
    ("docstruct", [sys.executable, "docstruct_test.py"], "문서 구조·마무리(0.22.11) - 숨김·섹션·문서 속성·테두리 점선·액자 색·SVG·글 표기(취소선·첨자·형광펜·글자 링크) PPTX XML·render.js", False),
    ("race", [sys.executable, "race_test.py"], "서버 시작 경쟁(잠금)", False),
    ("sessguard", [sys.executable, "session_guard_test.py"], "웹 세션 권한 굳히기(7ea9566) - 권한 파일 작업 공간 밖 · 보호 파일 deny · 관리 명령 가드(sessguard) · 실행기 허용 목록 · 엔진 위치 고정", False),
    ("sessgrants", [sys.executable, "session_grants_test.py"], "웹 세션 추가 읽기 폴더 · 도구 실행 권한(engine-request #33 · 8758f12) - 등록 CLI · 서버 검증 · 권한 파일 · --add-dir · tool 고정 파일 해시 · 등록 함수(apply·view·split_cmd) · 허브 등록 API(관리자만 · 403)", False),
    ("sessprof", [sys.executable, "session_profile_test.py"], "웹 세션 접속 프로필(DR-P38~P43) - 상한 · 프로필 계획 · 권한 JSON · 실행 인자 · 개발 프로필 권한 · /api/agent · 거절 경로(에이전트는 띄우지 않음)", False),
    ("c4", [sys.executable, "c4_doc_test.py"], "웹 세션이 첨부 Word·Excel·PDF 를 읽어 답하는 실제 턴(claude · 표본 문서 NEXA_TEST_DOCS)", True),
    ("thread", [sys.executable, "thread_test.py"], "후속 요청(대화) 문맥·턴 프롬프트", False),
    ("c3", [sys.executable, "c3_git_test.py"], "웹 세션 git·push·저장소 루트 권한(허용) + 실제 턴(claude)", True),
    ("c3b", [sys.executable, "c3b_git_deny_test.py"], "웹 세션 git 권한(거절) + 실제 턴(claude)", True),
    ("c2", [sys.executable, "c2_web_test.py"], "웹 세션 실제 턴(claude CLI 필요)", True),
]


def servers():
    """이 엔진 사본(STUDIO)의 server.py 로 떠 있는 프로세스 pid 집합 - 시험이 띄우고 내리지 않은 서버(프로세스 누수)를 잡는다.
    다른 worktree·운영 엔진의 서버는 경로가 달라 세지 않는다. 못 읽으면 None(판정하지 않음)."""
    me = str(HERE.parent / "server.py").lower()
    try:
        if os.name == "nt":
            ps = ("Get-CimInstance Win32_Process -Filter \"Name like 'python%'\" | ForEach-Object { \"$($_.ProcessId)`t$($_.CommandLine)\" }")
            out = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30).stdout
        else:
            out = subprocess.run(["ps", "-eo", "pid=,args="], capture_output=True, text=True, timeout=30).stdout.replace(" ", "\t", 1)
    except (OSError, subprocess.SubprocessError):
        return None
    pids = set()
    for line in out.splitlines():
        pid, _, cmd = line.strip().partition("\t")
        if pid.isdigit() and me in cmd.lower():
            pids.add(int(pid))
    return pids


def chromes():
    """시험이 띄운 headless Chrome(프로필 Temp\\nx-smoke-*) 의 브라우저 프로세스 pid 집합 - 자식(--type=)은 세지 않는다.
    smoke.js 는 정상 끝에 taskkill /T 로 내리지만, 바깥에서 강제로 끝나면(시간 초과 등) 부모 없이 남는다(2026-12-05 04:29 남은 것 - bundle82 full 내내 떠 있었음). 못 읽으면 None."""
    try:
        if os.name == "nt":
            ps = ("Get-CimInstance Win32_Process -Filter \"Name='chrome.exe'\" | ForEach-Object { \"$($_.ProcessId)`t$($_.CommandLine)\" }")
            out = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30).stdout
        else:
            out = subprocess.run(["ps", "-eo", "pid=,args="], capture_output=True, text=True, timeout=30).stdout.replace(" ", "\t", 1)
    except (OSError, subprocess.SubprocessError):
        return None
    pids = set()
    for line in out.splitlines():
        pid, _, cmd = line.strip().partition("\t")
        if pid.isdigit() and "nx-smoke-" in cmd and "--headless" in cmd and "--type=" not in cmd:
            pids.add(int(pid))
    return pids


def chrome_leak(before):
    """묶음 뒤 새로 남은 시험 Chrome - 방금 끝나는 중일 수 있어 3초까지 다시 본다."""
    if before is None:
        return []
    for _ in range(4):
        now = chromes()
        if now is None:
            return []
        left = sorted(now - before)
        if not left:
            return []
        time.sleep(1)
    return left


def proc_leak(before):
    """묶음 뒤 새로 남은 server.py - 방금 내린 서버가 끝나는 중일 수 있어 3초까지 다시 본다."""
    if before is None:
        return []
    for _ in range(4):
        now = servers()
        if now is None:
            return []
        left = sorted(now - before)
        if not left:
            return []
        time.sleep(1)
    return left


PILE_WARN = 200  # 실행 하나가 시험 작업 공간(<NEXA_TEST_DIR>/projects)에 이만큼 넘게 남기면 알린다 - 실행마다 같은 폴더를 다시 쓰므로 지우지 않는 산출물은 쌓인다(2026-12-15 그림 1,449개 · /api/tidy 77초)


def pile_count(work):
    """시험 작업 공간의 파일 수(없으면 0)."""
    p = Path(work) / "projects"
    return sum(1 for f in p.rglob("*") if f.is_file()) if p.is_dir() else 0


def leak_check(before):
    """시험 뒤 새로 남은 것(tmpfiles.PATTERNS) - 방금 끝난 자식이 아직 지우는 중일 수 있어 2초까지 다시 본다."""
    for _ in range(5):
        leaked = sorted(tmpfiles.leftovers() - before)
        if not leaked:
            return []
        time.sleep(0.4)
    return leaked


def main():
    ap = argparse.ArgumentParser(description="nexa-slide 시험 모음")
    ap.add_argument("names", nargs="*", help="이름 일부로 고르기(비우면 기본 묶음)")
    ap.add_argument("--sessions", action="store_true", help="claude 가 필요한 시험도")
    ap.add_argument("--exact", action="store_true", help="이름 일부가 아니라 그대로 고른다(e3 가 c3·c3b 를 끌어오지 않게)")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    work = Path(os.environ.get("NEXA_TEST_DIR") or Path(tempfile.gettempdir()) / "nexa-slide-tests")  # 저장소 밖 - 허브는 엔진 안의 작업 공간을 거절한다
    work.mkdir(parents=True, exist_ok=True)
    env = {**os.environ, "PYTHONIOENCODING": "utf-8", "NEXA_TEST_DIR": str(work)}
    env.pop("NEXA_SLIDE_WORKSPACE", None)
    hit = (lambda n, t: n == t) if a.exact else (lambda n, t: n in t)
    picked = [t for t in TESTS if (not a.names or any(hit(n, t[0]) for n in a.names)) and (a.sessions or not t[3])]
    print(f"== 묶음 {len(picked)}개: {' '.join(t[0] for t in picked)}", flush=True)
    swept, busy = tmpfiles.sweep()  # 앞선 실행이 시간 초과·Ctrl+C 로 끝나 남긴 것(하루 넘은 tmpfiles.PATTERNS)
    if swept or busy:
        print(f"== Temp 잔여물 정리: 지움 {swept} · 사용 중 {busy}", flush=True)
    old = chromes()
    if old:  # 앞선 실행이 남긴 시험 Chrome - 판정에는 넣지 않고 알린다(내리지 않는다)
        print(f"== 떠 있는 시험 Chrome {len(old)}개(pid {', '.join(map(str, sorted(old)[:6]))} - 앞선 실행의 잔여 · 부하가 될 수 있음)", flush=True)
    pile0 = pile_count(work)
    results, noff = [], {}  # noff = 묶음별 Office 건너뜀 수(officeutil.skip 이 남긴 'SKIP … (NO_OFFICE)' 줄 - DR-P26)
    for name, cmd, desc, _ in picked:
        print(f"\n== {name} · {desc}", flush=True)
        t0 = time.time()
        before, sv0, ch0 = tmpfiles.leftovers(), servers(), chromes()
        r = subprocess.run(cmd, cwd=str(HERE), env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
        out = (r.stdout or "") + (r.stderr or "")
        marks = [l.strip() for l in out.splitlines() if l.lstrip().startswith(("OK", "FAIL", "실패", "전부 통과", "SKIP", "KNOWN", "SLOW", "TIME")) or "오류" in l]  # 들여 쓴 판정 줄(시나리오 안의 "   FAIL …")도 - 어느 단계가 왜 실패했는지 runall 기록에 남게
        tail = marks[-12:]
        tail = [l for l in marks[:-12] if l.startswith(("FAIL", "SLOW"))][:16] + [l for l in marks[:-12] if l.startswith("TIME")][:60] + tail  # SLOW = 15초 넘게 걸린 단계(smoke.js · 판정 무관) - 실패가 늦어서인지 대기 없이 읽어서인지 가르는 데 쓴다  # 끝 12줄 밖의 FAIL 줄도 보인다 - 실패 뒤에 OK 가 길게 이어지면 "실패 2" 만 남고 어느 단계인지 안 보였다
        print("\n".join("   " + l for l in tail) if tail else out[-600:])
        rc = r.returncode
        n_off = sum(1 for l in out.splitlines() if l.lstrip().startswith("SKIP") and l.rstrip().endswith("(NO_OFFICE)"))
        if n_off:
            noff[name] = n_off
            print(f"   건너뜀 {n_off}(Office) - NEXA_SLIDE_NO_OFFICE=1 · 실패로 세지 않음")
        if rc and tail and not any(l.startswith(("FAIL", "실패")) for l in tail):  # 판정 줄 없이 끝났다(예외·강제 종료) - 마지막 출력을 보인다
            print("   -- 판정 줄 없이 끝남(rc %s) · 마지막 출력:\n%s" % (rc, "\n".join("      " + l for l in out.strip().splitlines()[-12:])))
        leaked = leak_check(before)
        if leaked:  # 누수 시험 - 시험이 Temp 에 남긴 것(docs/dev/temp-files-design.md). 지우고 실패로
            print(f"   FAIL 임시 파일 누수 {len(leaked)}개: {', '.join(leaked[:5])}{' …' if len(leaked) > 5 else ''} - studio/tmpfiles.py 로 만들고 지운다")
            for n in leaked:
                tmpfiles.remove(tmpfiles.root() / n)
            rc = rc or 1
        left = proc_leak(sv0)
        if left:  # 프로세스 누수 - 시험이 띄운 서버를 내리지 않았다(내리지는 않고 알린다: 그 시험의 정리 경로를 고친다)
            print(f"   FAIL 서버 프로세스 누수 {len(left)}개(pid {', '.join(map(str, left[:6]))}) - 시험이 띄운 server.py 를 끝낼 때 내린다(작업 공간 nexa.py stop)")
            rc = rc or 1
        cl = chrome_leak(ch0)
        if cl:  # 시험 Chrome 누수 - 시험이 띄운 headless Chrome 을 내리지 않았다(내리지는 않고 알린다)
            print(f"   FAIL 시험 Chrome 누수 {len(cl)}개(pid {', '.join(map(str, cl[:6]))}) - 시험이 띄운 headless Chrome 을 끝낼 때 자식까지 내린다(taskkill /T)")
            rc = rc or 1
        results.append((name, rc, time.time() - t0))
        print(f"-- {'통과' if rc == 0 else '실패'} {name} {time.time() - t0:.0f}s", flush=True)  # 묶음마다 바로 - 엔진 배포가 이 줄로 진행을 보인다
    print("\n---- 결과")
    for name, rc, dt in results:
        print(f"{'통과' if rc == 0 else '실패'}  {name:8s} {dt:5.0f}s")
    bad = [n for n, rc, _ in results if rc]
    if noff:
        print(f"\n건너뜀 {sum(noff.values())}(Office) - " + " · ".join(f"{k} {v}" for k, v in noff.items()))
    pile1 = pile_count(work)
    if pile1 - pile0 > PILE_WARN:  # 판정에는 넣지 않는다 - 시험이 남긴 것을 고정물(editor_ui_test.TEST_MADE)이 지우는지 본다
        print(f"\n주의 시험 작업 공간 파일 {pile0} → {pile1}(+{pile1 - pile0}) - 시험이 만든 것을 지우지 않는다(editor_ui_test.TEST_MADE 에 꼴을 더한다 · test_cleanup.py)")
    print("\n전부 통과" if not bad else f"\n실패: {', '.join(bad)}")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
