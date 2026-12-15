# 클립보드 덮임 점검 - 세 편집기 · Office 사이 복사 · 붙여넣기 (2026-12-15)

> 사용자 지시(2026-12-15): "페이지/슬라이드/시트 각각 간은 물론 파워포인트/엑셀/워드 와의 텍스트, 객체, 도형, 차트의 복사 붙여넣기 기능을 구현했는데 누락된 내용이 없는지 점검해줘".
> 방법 = **읽기 전용 조사**(코드 · 문서 · 시나리오 · office_live 를 읽기만 - 시험 · 클립보드 · Chrome 실행 없음 · main 743cf6e 기준). 협업 세션 + Opus 조사 4개(슬라이드 · 페이지 · 시트 · Office 실물 지도 + 문서 대조).
> **추측은 '추측'으로 적었다** - O 는 코드에서 길을 확인한 것이고, 실제로 지금 통과하는지는 시험 칸이 말한다. P1 세 건(F1 · F2 · F3)은 협업 세션이 해당 줄을 다시 읽어 확인했다.

## 0. 읽는 법

- 상태: **O** = 편집 가능한 꼴로 됨 · **△** = 낮춰서 됨(그림 · 글 · 글 격자로만) · **X** = 안 됨 · **-** = 해당 없음 · **?** = 코드로 판정 못함(실물 클립보드 형식에 달림)
- 종류: ①글 ②표/칸 범위 ③그림 ④도형 ⑤차트 ⑥떠 있는 개체 통째 ⑦섞어 고른 것 ⑧잘라내기 · 골라 붙여넣기 · 실행 취소
- 시험: sc = 시나리오(studio/tests/scenarios · editor 묶음이 모두 돌림) · OL = office_live 실물 · 단위 = clip_*.py · nexa_clip*_check.js · office_live_clip_check.py
- 이미 아는 남은 일(**알려짐**으로만 표시): E6 시트 → Excel 글자색 · P3 PowerPoint 표가 그림으로 실려 올 때 되살리기(DP-P89) · PowerPoint 도형 원본 글꼴 유지(DR-P48 보강 2) · 섞인 칸 Excel 행 쪼개짐(DP-P91)

## 1. 요약 표 - 보내는 쪽(행) × 받는 쪽(열)

칸 = ①②③④⑤ 순 한 글자(⑥ · ⑦ · ⑧은 아래 2절). 받는 쪽 Office 열의 판정은 '그 프로그램이 받는 꼴'을 코드로 추정한 것 - 실물 여부는 3절.

| 보내는 쪽 ↓ / 받는 쪽 → | 슬라이드 | 페이지 | 시트 | PowerPoint | Excel | Word |
|---|---|---|---|---|---|---|
| **슬라이드** | OOOOO | O△OOX | O△OOX | OOOOO¹ | ?O??△ | △O??△ |
| **페이지** | △OOO- | OOOO- | △OOO- | ?OOO-¹ | ?O??- | OO??- |
| **시트** | -OOO-² | -OOO-² | -OOO- | -△OO-¹ | -O??- | -O??-² |
| **PowerPoint** | △OOOO¹ | OOOO△¹ | ?OO△△¹ | - | - | - |
| **Excel** | -O??? | -O??△² | -O???³ | - | - | - |
| **Word** | △O△-- | OOO?- | OO△--² | - | - | - |
| 브라우저 · 메모장 | △O--- | OO△-- | OO--- | - | - | - |
| 그림 파일 · 갈무리 | --O-- | --O-- | --O-- | - | - | - |

¹ PowerPoint 고유 형식(GVML · Art::Table)은 **서버 PC 에서만** - 다른 기기는 그림 · HTML 로 낮춰지고 알림 없음(F10). ² 코드상 길은 있으나 시험 없음(추측 O). ³ 수식은 서버 PC 에서만 수식으로(F11).
눈에 띄는 △ · X: 슬라이드 → 페이지 · 시트 ② 표 = 글 격자 · 값(F1) · ⑤ 차트 = 빠짐(F23) / 페이지 본문 → 슬라이드 · 시트 = 글 상자 · 줄마다 칸(F4) / 시트 → PowerPoint ② 병합 빠짐(F26) / PowerPoint → 시트 ④ 글 있는 도형 = 칸 글(F3) / Word · 웹 → 슬라이드 ① = 서식 없는 글(F8) / 슬라이드 → Excel · Word ⑤ = PNG 만(F23).

## 2. 자세한 표

### 2.1 받는 쪽 = 슬라이드 (studio.js 붙여넣기 처리기 2832~2854 · nexa-objects pasteRec 373)

| 보내는 쪽 | 종류 | 상태 | 근거 | 시험 | 한계 |
|---|---|---|---|---|---|
| 슬라이드(같은 작업 공간) | ①~⑦ | O | pasteRec → dupEl(사본 그대로 · 차트 · 묶음 · 회전 포함) | sc slideattach Ⓙ~Ⓝ · clipx ⑧a ⑧b ⑤a | - |
| 슬라이드 | ② 칸 범위 | O | cellsPart · cellsPastePart · DR-P46 | sc slidecells ①~⑦ | 60×30 상한(알림) |
| 슬라이드(**다른 작업 공간**) | ②④⑤⑥ | ✅ 원본 그대로(+16) | pasteRec here=false → o.assets · fetchPic | sc clip220_ui ① ~ ⑤ | 그림은 옮겨 올림 · 다른 덱 연결은 끊고 값만 · 못 가져온 그림은 빼고 알림 (F5 ✅) |
| 슬라이드 | ⑧ | O | 잘라내기 · Ctrl+Shift+V · Ctrl+Alt+V(special → pasteAs 3716) · snapshot | sc clipx ⑥a ⑩c ⑩d · slidecells ④a ⑨ | Ctrl+Alt+V 가 칸 선택을 안 봄 (F9) |
| 페이지 개체 | ③④ | O | objPortable → addPortable | sc clipx ④a · clip220_ui ⑥ ⑧ ⑪ | 회전 · 글 서식(slideText) 그대로 (F6 ✅) |
| 페이지 칸 범위 | ② | O | markHtml → htmlTable → addTableObj | sc pgword ⑥ | 칸 선 = 색 하나 |
| 페이지 본문 범위 | ① | ✅ 글 상자(서식째) · 표 객체 · 그림 차례로 | pasteHtmlParts · picPlan | 있음(0.25.219) | 같은 작업 공간 그림 = 경로 그대로 · 다른 곳 = 받아서 올림 (F2 · F4 ✅ · D1 ✅) |
| 시트 칸 범위 | ② | O(추측) | htmlTable → addTableObj | 없음 | 수식 · 숫자 형식 = 보이는 글 · 한 칸이면 그림일 수 (F12) |
| 시트 개체 | ③④ | O(근사) | drawPortable → addPortable | sc clipx ④b | 회전 · 그라데이션 · 도형 글 서식 빠짐 |
| PowerPoint | ④⑥⑦ | O(서버 PC) / △(다른 기기 = 그림 · 알림 없음) | pptPaste → /api/clip-paste → addPptEls · DR-P48 · DP-P88 | sc clippaste_ui ①~⑩ · 단위 clip_paste_check · OL P1(--pptx 일 때만) | 다른 기기 까닭 알림 없음 (F10) |
| PowerPoint | ② 표만 | O | htmlTable 우선 | sc clipx [PPT]① · OL P2(조건부) | - |
| PowerPoint | ② 표 + 도형 | △ 그림 + 알림 | _pic · DP-P89 | 단위 clip_paste_check | **알려짐 P3** |
| PowerPoint | ⑤ 차트 | O(저장된 값) | _chart · chart:true | sc clipchart s① · 단위 | 실물은 준 파일에 차트가 있을 때만 |
| PowerPoint | ⑧ Ctrl+Alt+V | △ | special 이 pptPaste 를 안 탐 → 그림 · 글만 | 없음 | '개체로' 항목 없음 (F17) · 원본 글꼴 = 알려짐 |
| Excel | ② 범위 | O(값 · 채움 · 색 · 굵게 · 맞춤 · 크기 · 너비 · 높이 · 병합) | htmlTable → addTableObj · DR-P44 | sc clipface ①③ · clipx ⑩a(가짜) | 수식 X · 숫자 형식 = 보이는 글 · 칸 선 = 가장 많은 색 하나 (F16) · **실물 없음** |
| Excel | ② 한 칸 | ?(추측 = 그림) | 1칸 표는 표가 아님 → plainPaste 가 files 먼저 | sc clipx 검토5(그림 없는 가짜) | 주석 의도는 '글로' (F12) |
| Excel | ④⑤ | ? | Excel 이 GVML 을 싣는지 미확인 | 없음 | - |
| Excel | ⑧ 원본 글꼴 유지 | O | special · addTableObj face | sc clipface ②③⑥ | - |
| Word | ② 표 | O(코드상) | htmlTable | 없음(Word 꼴 가짜도 없음) | **실물 없음** |
| Word | ① 서식 글 | ✅ 글 상자 하나에 서식째 | NexaClip.slideText | 있음(0.25.219) | 굵게 · 기울임 · 밑줄 · 색 · 형광 · 목록 · 제목 → 슬라이드 글 표기 · 들여쓰기 · 글꼴 · 크기는 글로만 (F8 ✅) |
| Word | ③ 그림 · 글+그림 | △ / ? | files 만 봄 · /api/clip-file 안 씀 | 없음 | file:// 그림 빠짐 · 글+그림이면 그림만 (F12 · F18) |
| 브라우저 · 메모장 | ① | O(일반 글) / △(서식 글) | addTextEl | sc clipx ⑩b 검토6 · 7 | - |
| 그림 파일 · 갈무리 | ③ | O | pptPaste 해시 → addImageFiles · 끌어 놓기 | sc clippaste_ui ①⑤⑦⑧b · clipx ⑩d | 붙일 때마다 서버 한 번 |

### 2.2 받는 쪽 = 페이지 (page.js - 개체 표식 nexa-objects onPaste · 서식 HTML richPaste 1310 · 그림 bindImageIntake 1650 · 칸 pasteGrid 1275)

| 보내는 쪽 → 자리 | 종류 | 상태 | 근거 | 시험 | 한계 |
|---|---|---|---|---|---|
| 슬라이드 → 개체 | ③④ 글 상자 | O | pastePortable 2046 | sc clipx ② ②' ⑦ · clip220_ui ⑥ ⑦ ⑨ ⑩ | 회전 · 묶음 회전(풀어 자식에) · 글 서식(rich) 그대로 (F6 ✅) |
| 슬라이드 → 본문 | ② 표 요소 | △ 글 격자 | pastePortable 2074 → insertTableGrid(t.rows 만) | sc clipx ② [PPT]⑤ | **칸 서식 · 병합 · 너비 버림 · 알림 없음 (F1)** |
| 슬라이드 → | ⑤ 차트 · 아이콘 | X(알림) / △ Ctrl+Alt+V 그림으로 | portable other | sc clipx ⑦ | - |
| 페이지 → 본문 | 본문 범위 | O | data-nexa-page | sc clipword W9~W11 · pgword ③ | - |
| 페이지 → 본문 | 칸 범위 | O(코드 · 표 블록 되살림) | rangeBlock → richCopy | 직접 단계 없음 (F15) | - |
| 페이지 · Excel · Word → 표 칸 | 칸 범위 · 표 | △ 글 격자 | pasteGrid | sc pgword ④ · pageui ㉝ | 서식 · 병합 버림 · 알림 없음 (F14) → ✅ 0.25.224 칸 서식(굵게 · 색 · 채움 · 맞춤 · 칸 선 · 밑줄) 옮김 · 병합은 왼쪽 위 칸만 + 알림 · 너비 그대로(PG-158 · clip224_ui) |
| 페이지 → 개체 | ⑥ | O(회전 포함 JSON 사본) | OBJ.paste | sc clipx ⑤b 검토1b 검토8 | - |
| 페이지 → | ⑧ 잘라내기 | O | onCopy cut · clearRangeText | sc clipword W10 · clipcells C3 | - |
| 시트 → 본문 | ② 칸 범위 | O(추측) | richPaste(NexaRich) | **없음** | 수식 = 값 |
| 시트 → 개체 | ③④ | O | drawPortable → pastePortable | **없음** | - |
| PowerPoint → 개체 | ④⑦ | O(서버 PC) | pasteImageFiles → pptPaste → portableOf | OL P3(--pptx 조건부) · sc clippaste_ps a①a③ | 묶음 풀림 · 회전 · 별 등 → 사각형(알림) · 원본 글꼴 = 알려짐 |
| PowerPoint → 본문 | ③ 그림 하나 | O 본문 그림(DP-P86) | pastePpt | sc clippaste_ps a④ | - |
| PowerPoint → 본문 | ② 표만 | O | richPaste | sc clipx [PPT]②(가짜) | 실물 없음 |
| PowerPoint → | ⑤ 차트 | △ 그림 | 서버가 차트를 거름 | sc clipchart p① p② | 차트만이면 '그림을 넣었습니다'뿐 (F13) |
| Excel → 본문 | ② 범위 | O(추측) | richPaste | sc clipx ⑩e · clipface ④b(가짜) | 수식 = 값 · 숫자 형식 = 보이는 글 · **실물 없음** |
| Word → 본문 | ①②③ 제목 · 목록 · 글자 서식 · 병합 표 · 그림 · 쪽 나누기 | O | richPaste · /api/clip-file | OL W1 W2 W5 · sc clipword W1 W6~W8 W12 | - |
| Word → 표 칸 · 글 상자 | ① | O 문단 | richPaste flat | OL W3 · sc clipword W2 W3 | 표 → 칸에선 글 격자 |
| 브라우저 · 메모장 → 본문 | ①② | O | richPaste · 글 붙여넣기 | sc clipword W4~W6 · clipx ⑩f | 웹 http 그림은 외부 주소 그대로 (F19) |
| 그림 파일 → 본문 · 칸 · 글 상자 | ③ | O | putImageSrc | pageui | 글 상자 단계 없음 |
| 아무 곳 → (개체만 고르고 캐럿 없음) | ①② | X(추측 · 아무 일 없음) | paste 듣개가 #ed · .pg-obj-body 만 | 없음 | (F20) |
| Ctrl+Alt+V | 개체로 · 표로 · 그림으로 · 글로 | 개체 O · 표 △ 글 격자 · 그림 O · 글 O | pasteAs 2267 | sc clipx ⑩g ⑩g' · clipface ④b | [표로]가 칸 · 글 상자 안이면 문서 끝에 들어갈 수 있음(추측 · F9) · Ctrl+V(서식째)와 결과가 다름 |

### 2.3 받는 쪽 = 시트 (sheet.js copyCells 2650 · paste 처리기 2662 · 개체 NexaObjects.attach 1042 · 값만 sheetx pasteValues)

| 보내는 쪽 → 자리 | 종류 | 상태 | 근거 | 시험 | 한계 |
|---|---|---|---|---|---|
| 시트(같은 창) → 격자 | ② 값 · 수식(상대 참조 옮김) · 서식 · 병합 | O | copyRange · pasteText · shiftFormula | sc sheetmergeclip a c1 c2 d1 d2 | 열 너비 · 행 높이는 안 따라감 |
| 시트(다른 창 · 다른 덱) → 격자 | ② 수식 | △ | S.clip 은 창마다 → HTML 길 · xlFormulas(서버 PC) | 없음 | 다른 기기면 값만 · 알림 없음 (F11) |
| 시트 → 격자 | ⑧ 잘라 붙이기 | △ | pasteText 2050 `!clip.cut` 일 때만 shiftFormula | sc sheetmergeclip b(값만) | **옮긴 범위 안 수식 참조가 옛 자리를 가리킴 · 밖의 참조도 안 따라감 (F7)** |
| 시트 → 격자 | ⑧ 값만(Ctrl+Shift+V) | O | pasteValues | sc clipx ⑥c | - |
| 시트 → 격자 | ⑧ 서식만 · 행/열 바꿈 · 수식만 · 빈칸 건너뛰기 · 연결 | X | pasteAs = default · picture · text 뿐 | 없음 | (F21) → ✅ 0.25.224 서식만 · 수식만 · 행/열 바꿈 · 빈 칸 건너뛰기(PG-165 · clip224_ui) · 연결은 아직 |
| 시트 → 개체 | ③④⑥ | O | NexaObjects copy · paste | sc clipx ⑤c | - |
| 슬라이드 → 개체 | ③④ 글 상자 | O / △ | pastePortable 1005(글 상자 = 테두리 없는 사각형) | sc clipx ③ | - |
| 슬라이드 → 격자 | ② 표 | △ 값만 | pastePortable 1029 → pasteText(TSV) | sc clipx ③ [PPT]⑤ | 서식 · 병합 · 너비 버림 · 알림 '붙였습니다'뿐 (F1) |
| 슬라이드 → | ② 표 여러 개 | X(추측) | 1029 반복이 같은 자리에 덮어씀 | 없음 | (F22) |
| 슬라이드 → | ⑤ 차트 | X | kind other → 빠짐(알림) | 없음 | 그림으로도 안 붙음 (F23) |
| 페이지 → 격자 | ② 칸 범위 | O | parseHtmlTable → pasteHtml | sc pgword ⑦ | - |
| 페이지 → 개체 | ③④ | O | pastePortable | sc clipx 검토9 | 괄호 도형 빠짐(알림) |
| PowerPoint → 격자 | ② 표 | O(가짜) | parseHtmlTable | sc clipx [PPT]② | 실물 없음 |
| PowerPoint → 개체 | ④ 글 없는 도형 | O(서버 PC) | 2667~2669 pptPaste | sc clippaste_ps b① | - |
| PowerPoint → | ④ 글 있는 도형 | X(칸 글로 들어감) | 2667 `imgs.length && !t` 일 때만 pptPaste | OL P3(조건부) | **알려짐 P3 의 원인 후보 = 이 줄 (F3)** |
| PowerPoint → | ⑤ 차트 | △ 그림 | 서버가 시트엔 그림만 | sc clipchart h① | 그림이 된 까닭 알림 없음 |
| Excel → 격자 | ② 값 · 숫자 형식 · 서식 · 병합 · 너비 · 높이 · 줄바꿈 | O | parseHtmlTable 1923 · pasteHtml 1997 | OL X1 X2 X4 · sc clipxls X4~X10 | 열 너비는 기본 열에만 |
| Excel → 격자 | ② 수식 | O / △ | xlFormulas → r1c1ToA1 · 알림 '수식 N개' | OL X1 X2 · sc clipxls X5 | 서버 PC 만 · 4자 미만 · 1.5초 넘으면 값만 · 알림 없음 (F11) |
| Excel → | ③④⑤ | ?(추측 △) | 그림만이면 pptPaste → 대개 그림 | 없음 | - |
| Word → 격자 | ②① | O(추측) | parseHtmlTable · pasteText | **없음** | 글+그림이면 그림이 조용히 빠짐 (F18) |
| 브라우저 · 메모장 → 격자 | ①② | O | parseTsv · parseHtmlTable | sc clipx ⑩h | - |
| 그림 파일 · 갈무리 | ③ | O | insertImages · 끌어 놓기 | sc clipchart h① | - |
| 밖 → Ctrl+Alt+V | ⑧ | O | pasteAs | sc clipx ⑩i · clipface ④c | 원본 글꼴 유지 없음(슬라이드만 · DR-P48 보강 2) |

### 2.4 보내는 쪽 = 편집기 → Office

| 보내는 쪽 → 받는 쪽 | 종류 | 상태 | 근거 | 시험 | 한계 |
|---|---|---|---|---|---|
| 슬라이드 → PowerPoint | ①~⑦(표 · 표 객체 · 차트 · 묶음) | O(서버 PC) / △(다른 기기 = HTML · PNG · 알림 없음) | elNative → clip_native · DR-P47 | OL P4 · 단위 clip_native_check · sc clipnative_ui | P4 가 회전 · 선/화살표 · 그림 · 아이콘 · 도형 25종 · 글 run 서식을 안 봄 (F24) |
| 슬라이드 칸 범위 → PowerPoint | ② | O Art::Table | cellsPart → native | sc clipnative ①b(가짜) | 실물 없음 |
| 슬라이드 → Excel | ② | O(코드상 · HTML) | tableHtml 85 | 가짜 HTML 모양만 | XML Spreadsheet 없음 · 칸마다 선 없음 · **실물 없음** |
| 슬라이드 → Excel · Word | ⑤ 차트 | △ PNG | html 이 비어 있음 | 없음 | 데이터 없음 · 알림 없음 (F25) |
| 슬라이드 → Word | ①② | △ / O(코드상) | html 문단 css · tableHtml | 없음 | 글 run 서식 · bullets 목록 사라짐 · **실물 없음** |
| 페이지 개체 → PowerPoint | ④⑥ | O GVML(서버 PC) | nativeSend | OL P5 · P9 · sc clippaste_ps c① | 회전 그대로 (F6 ✅ · 실물 P9 7/0) |
| 페이지 칸 범위 → PowerPoint | ② | O Art::Table(서식 · 너비 · 병합) | rangeTable 1210 | OL P5 · sc clipcells C1 C2 | - |
| 페이지 본문 범위 → PowerPoint | ① | ✅ 표 하나 = PowerPoint 표 · 그림만 = 그림 · 섞임 = HTML | page.js bodyCopy | 있음(0.25.219 · office_live P5b) | (F4 ✅) |
| 페이지 → Word | ①② 본문 · 칸 범위 | O | toHtml · DP-P90 · DP-P91 | OL W4 W6 · sc pgword | - |
| 페이지 개체 → Word · Excel | ③④ | ? | NexaClip.html + png + GVML 중 받는 쪽이 고름 | **없음** | - |
| 페이지 칸 범위 → Excel | ② | O(추측 · HTML + same-cell br) | DP-P91 | sc pgword ⑤b(가짜만) | 섞인 칸 = 알려짐 · xlsSend 없음 · **실물 없음** |
| 시트 칸 범위 → PowerPoint | ② | △ | rangeItem 1843 → tableObj | OL P6(2×2 병합 없음) · sc clippaste_ps d② | **병합(spans) · 기울임 · 밑줄 · 테두리 안 실림 (F26)** · 3000칸 넘으면 표 형식 빠짐(알림 없음) |
| 시트 개체 → PowerPoint | ④ | O | native → slideEls | OL P6 | 회전 · 글 서식 빠짐 · 원본 글꼴 = 알려짐 |
| 시트 그림 → PowerPoint | ③ | O(추측) | slideEls 그림 | 단위만 | 실물 없음 |
| 시트 → Excel | ② 값 · 수식 · 형식 · 서식 · 병합 · 너비 · 높이 | O | copyHtml 1863 · rangeXls 1888 · /api/clip-xls | OL X3 X4 · sc clipxls X1~X3 | **E6 알려짐** · 5만 칸 넘으면 XML 없음 · 너비 · 높이는 Excel 기본 붙여넣기가 안 옮김(OL 은 판정 안 함) |
| 시트 → Word | ② | O(추측) | copyHtml(same-cell br · 병합 · 인라인 서식) | **없음** | - |

## 3. Office 가 낀 18 조합 - 실물(office_live) 유무

| 조합 | 실물 | 가짜 클립보드 단위 · 시나리오 |
|---|---|---|
| 슬라이드 → PowerPoint | 있음(P4) | 있음 |
| 슬라이드 → Excel | 있음(X7 · X8 잘라내기 · 12-15) | HTML 모양만 |
| 슬라이드 → Word | 있음(W8 · 12-15) | HTML 모양만 |
| PowerPoint → 슬라이드 | 있음(P8 만든 문서 · 12-15) + `--pptx` 준 파일 | 있음 |
| Excel → 슬라이드 | 있음(X5 · X6 Ctrl+Alt+V · 12-15) | 부분(clipface · nexa_clip_check htmlTable) |
| Word → 슬라이드 | 있음(W7 · W10 · 12-15) | 없음 |
| 페이지 → PowerPoint | 있음(P5) | 부분 |
| 페이지 → Excel | 있음(X7 · 12-15) | 없음(pgword ⑤b 가 HTML 만) |
| 페이지 → Word | 있음(W4 · W6) | 부분 |
| PowerPoint → 페이지 | 있음(P7 · D9 만든 문서 · 12-15) + `--pptx` | 있음 |
| Excel → 페이지 | 있음(X5 · X6 [표로] · 12-15) | 없음 |
| Word → 페이지 | 있음(W1~W3 · W5) | 부분 |
| 시트 → PowerPoint | 있음(P6) | 부분 |
| 시트 → Excel | 있음(X3 · X4) | 있음 |
| 시트 → Word | 있음(W8 · 12-15) | 없음 |
| PowerPoint → 시트 | 있음(P7 · D9 만든 문서 · 12-15) + `--pptx` | 부분 |
| Excel → 시트 | 있음(X1 · X2 · X4) | 있음 |
| Word → 시트 | 있음(W9 · 12-15) | 없음 |

- (12-15 PG-145 T1 뒤) 18 조합 모두 실물 있음 - 실물(2026-12-15 04:01~04:04 · 개발 세션 · 운영 658a0bc) = 21 묶음 · 실패 2(F12 · Word → 시트 굵게 → 0.25.217 에서 고침). ⑧ 잘라내기(슬라이드 → Excel) · 골라 붙여넣기(Excel → 슬라이드 · 페이지) 실물 단계 생김. (그 전: 실물 없음 8 · 조건부 3 · 있음 7 · ⑧ 실물 0) ⑤ 차트는 슬라이드 → PowerPoint 한 방향만 · ③ 그림은 Word → 페이지만.

## 4. 문서 ↔ 코드 불일치

| # | 문서 자리 | 문서 | 코드 실제 | 판정 |
|---|---|---|---|---|
| D1 | docs/server.md:75 | clip-native = "Art::GVML(차트 제외)" | clip_native 가 차트 부품 + 내장 워크북을 싣는다(1221f6b) · OL P4 확인 | P2 낡음 · ✅ 문서가 이미 맞음(2026-12-15 대조) |
| D2 | docs/editor.md:127 | PowerPoint 도형 붙이기에서 "차트는 빠지고" | 슬라이드는 chart:true 로 차트를 받는다(studio.js 2637) - 빠지는 건 페이지 · 시트 | P2 낡음 · ✅ 문서가 이미 맞음(2026-12-15 대조) |
| D3 | docs/editor.md:119 | Ctrl+V 로 밖의 "탭 글만 있으면 표 요소" | htmlTable 이 없으면 plainPaste → 글 상자. 표 요소는 Ctrl+Alt+V [표로]만 | P2 문서가 된다 · 코드 없음 · ✅ 문서가 이미 맞음(2026-12-15 대조) |
| D4 | docs/sheets.md:181 | 셀 범위 복사 → "열 너비 · 행 높이 … Excel 에 붙는다" | rangeXls 는 싣지만 Excel 기본 붙여넣기가 옮기지 않는다(office_live 664 info) | P2 과장 · ✅ 문서가 이미 맞음(2026-12-15 대조) |
| D5 | docs/editor.md:120 · 도움말 studio.js 3351 | 골라 붙여넣기 = 표로 · 그림으로 · 글로 | '원본 글꼴 유지'(0.25.211)가 있다 | P3 문서 없음 · ✅ 문서 고침 2026-12-15(협업 세션) |
| D6 | docs/editor.md:125 | PowerPoint 고유 형식 = 표 · 도형 | 차트 · 묶음도 | P3 · ✅ 문서 고침 2026-12-15(협업 세션) |
| D7 | docs/server.md:75 | clip-native 본문 {deck, n, els, marker} | fontPreset? 도 받음 | P3 · ✅ 문서 고침 2026-12-15(협업 세션) |
| D8 | docs/server.md:74 | clip-paste `chart?` 이름만 | false 면 차트를 skipped '차트' · 차트뿐이면 empty → 그림 | P3 설명 부족 · ✅ 문서 고침 2026-12-15(협업 세션) |
| D9 | docs/pages.md:103 · sheets.md:183 | PowerPoint 도형 · 글 상자 · 선이 개체로 들어옴 | 페이지 · 시트는 글이 함께 오면 pptPaste 를 안 부름(F3) | ✅ 문서 맞음 - F3(0.25.216 pptAsk) 뒤 실물 D9: 선 + 글 상자 → 페이지 · 시트 개체 2개(12-15) |
| D10 | docs/editor.md:72 vs 120 | Ctrl+Shift+V = 서식 적용 / 글로 붙이기 | S.fmt && selEl() 이면 서식 적용 · 아니면 글로 - 도움말에 조건 없음 | P3 · ✅ 문서 고침 2026-12-15(협업 세션) |
| D11 | sheets.md(메뉴) | 오른쪽 클릭 '붙여넣기' = Ctrl+V 같음으로 읽힘 | readText → 글만(서식 · 수식 · 그림 · PowerPoint 없음) | P3 · ✅ 문서를 사실대로(2026-12-15 · 오른쪽 클릭 = 글만) · 코드(메뉴도 Ctrl+V 와 같게)는 PG-178 · 코드 ✅ 0.25.223(f2c9acb · 메뉴 = Ctrl+V 와 같은 길) · 남는 차이: 옛 브라우저(clipboard.read 없음)는 글만 · 브라우저가 다듬은 HTML · 그림은 한 장 · 메뉴에 Ctrl+Shift+V 없음 |
| D12 | docs/pages.md:105 | 칸 범위 복사 → "엑셀 · 워드에 표로" | Excel 은 HTML 만(xlsSend 없음) · 실물 · 단위 없음 | P3 근거 없음 · ✅ 근거 있음 - office_live X7(페이지 표 칸 → Excel 칸 글 · 채움 · 병합) · W6(칸 범위 → Word 표) 실물 12-15 통과 · 문서 그대로 |
| D13 | docs/dev/clipboard-review.md:3~9 · 75 · 84~90 | '지금 동작' = 표식 글만 · 0.25.202 에서 끝 | 0.25.196 뒤 실제 글 · 차트(1221f6b) · face(0.25.211) · DP-P86/88/91 · 0.25.214 빠짐 | P3 낡음 · ✅ 문서 고침 2026-12-15(협업 세션) |
| D14 | docs/dev/feature-comparison.md:84(+82 · 146) | 표 가져오기 = 탭 구분 붙여넣기(0.22.14) | 지금은 서식 · 병합 · 너비째 표 객체 + PowerPoint 고유 형식 | P3 낡음 · ✅ 문서 고침 2026-12-15(협업 세션) |

## 5. 누락 · 약한 곳 (우선순위)

크기: S = 함수 하나 · 반나절 이하 / M = 길 하나 손보기 · 하루 / L = 여러 화면 · 설계 필요. (a)~(g) = 사용자 지시의 분류.

| ID | 순위 | 분류 | 무엇 | 까닭 | 근거 | 크기 |
|---|---|---|---|---|---|---|
| F1 | **P1** ✅ 0.25.216 · bb60992 · a229e77 · DP-P93 · 시험 clipgaps_ui | (d)(e)(g) | 다른 화면 · PowerPoint 에서 온 **표가 페이지 · 시트 · 다른 작업 공간 슬라이드에서 글(격자 · 값 · 렌더 표)로만** - 공용 모형이 cells · colW · rowH · spans 를 싣는데 받는 쪽이 rows 만 씀 · 알림 '개체 n개를 붙였습니다'뿐. 반대 방향(페이지 → 슬라이드)은 서식째라 비대칭 | 사용자가 가장 자주 하는 '표 옮기기'에서 서식이 말없이 사라짐 | page.js pastePortable 2074 → insertTableGrid · sheet.js pastePortable 1029 → pasteText · studio.js addPortable 2570(렌더 표) · nexa-clip portableOf 515 · **협업 세션 확인** | M |
| F2 | **P1** ✅ 0.25.216 · 0784813 · DP-P94 · 시험 clipgaps_ui | (d)(a) | 슬라이드에 **표와 글이 섞인 HTML**(Word · 웹 · 페이지 본문 범위)을 붙이면 첫 표만 표 객체 · 나머지 글은 버림 · 알림 없음 | 말없이 내용이 사라짐 | studio.js 2849~2850(htmlTable 이 먼저 return) · **협업 세션 확인** · 시험 없음 | S~M |
| F3 | **P1** ✅ 0.25.216 · 13f2a37 · DP-P95 · 시험 clipgaps_ui | (e) | 글 있는 PowerPoint 도형이 **페이지 · 시트에서 도형이 아니라 글로** - 그림+글이 오면 pptPaste 를 안 부름(슬라이드는 글 해시로 부름) | 알려진 P3 실물 결과의 원인 후보 · 세 화면이 다르게 판단 | sheet.js 2667~2669 `imgs.length && !t` · page.js 1645 · 1653 hasText · studio.js 2852 · **협업 세션 확인(시트 줄)** | S |
| F4 | P2 ✅ 0.25.219 · 7cecc56 · DP-P101 · clip219_ui ⑤ · office_live W12 · P5b | (g)(a) | 페이지 **본문 범위 복사는 nexa-clip 을 안 탐**(markHtml · png · native · localStorage 없음) → 슬라이드에서 글 상자 하나 · 그림만이면 아무 일 없음(알림 없음) · PowerPoint 엔 HTML 만 | 공용 모듈 밖 길 · 시험 0 | nexa-text onCopy 637 · nexa-rich toPlain 539 | M |
| F5 | P2 ✅ 0.25.220 · 030d992 · DP-P104 · clip220_ui | (e) | **다른 작업 공간의 슬라이드 → 슬라이드**가 손실 길(addPortable) - 차트 · 아이콘 · 도형 25종 빠짐 · 알림 글 틀림 · 묶음 · 회전 · 표 서식 사라짐 | 같은 종류 문서끼리인데 낮춰짐 | nexa-objects pasteRec 373 here=false | M |
| F6 | P2 ✅ 0.25.220 · 57002d7 · d37b37b · DP-P105 · clip220_ui · OL P9 | (d)(e) | 화면 사이 개체 이동에서 **회전 · 묶음 · 도형 글 서식(크기 · 굵게 · 색 · 맞춤)** 이 조용히 사라짐 - 공용 모형에 rot · 글 run 서식 없음 | 같은 화면 안에선 남아 비대칭 | nexa-clip 머리 주석 8~12 · page.js objPortable 2033 · objPlain 2026 · sheet drawPortable 996 | M~L(공용 모형 확장) |
| F7 | P2 ✅ 0.25.218 · DP-P96 · clip218_ui | (a) | 시트 **잘라 붙이기 수식 참조** - 옮긴 범위 안 참조가 옛 자리를 가리키고 밖의 참조도 안 따라감(Excel 은 둘 다 따라감) | 계산이 틀어짐 | sheet.js pasteText 2050 | M |
| F8 | P2 ✅ 0.25.219 · 35b4a67 · DP-P100 · clip219_ui ① · PPTX XML · office_live W11 | (a) | Word · 웹 **서식 글 → 슬라이드** 변환 없음(굵게 · 색 · 목록 · 제목 → 글만) - 페이지는 nexa-rich 가 함 | 슬라이드 글 표기 · bullets 가 있는데 안 씀 | studio.js addTextEl | M |
| F9 | P2 ✅ 0.25.218 · DP-P99 · clip218_ui | (e) | **Ctrl+Alt+V 자리 문제** - 슬라이드는 칸 선택을 안 봐 새 표 · 글 상자가 생김 · 페이지 [표로]는 칸 · 글 상자 안이면 문서 끝(추측) · **실물 확인 12-15**: 슬라이드 표 객체 고른 채 [표로] = 새 표 객체 · 페이지 표 칸 안 [표로] = 그 표 뒤에 새 표 블록(Ctrl+V 는 칸 글 격자) · 글 상자 안 Ctrl+Alt+V = 창이 뜨지 않음 · 본문 [표로] = 커서 문단 뒤(맞음) · [표로]는 글 격자라 Ctrl+V(서식째)와 다름 | 골라 붙여넣기만 다른 데로 감 | studio.js pasteAs 3716 · page.js pasteAs 2271 · insertTableGrid 1297 | S~M |
| F10 | P2 ✅ 0.25.218 · DP-P98 · clip218_ui | (d) | **다른 기기**에서 PowerPoint 고유 형식이 안 될 때(받기 = 그림 · 보내기 = HTML · PNG) 까닭 알림 없음 | 사용자가 왜 그림인지 모름 | nexa-clip nativeSend 539~541 · pptPaste fallback | S |
| F11 | P2 ✅ 0.25.218 · DP-P98 · clip218_ui | (d) | Excel · 다른 창 시트 → 시트 **수식이 값으로** 바뀔 때 알림 없음(다른 기기 · 4자 미만 · 1.5초 초과) · xlFormulas 가 PowerPoint 끄기 판정(PPT.pOff)을 같이 씀 | 수식을 잃은 줄 모름 | nexa-clip xlFormulas 587~598 · sheet.js 2022 | S |
| F12 | P2 ✅ 0.25.217(textOverPic) | (a) | Excel **한 칸** · Word **글+그림**이 슬라이드에서 그림으로 붙을 수 있음(plainPaste 가 files 먼저) - 실물 12-15: Excel 한 칸 = 그림(결함 확정 → 고침) · Word 글 + 그림 = 글 들어감(문제 없음) | 실물 클립보드 형식 확인 필요 | studio.js 2851 | S(실물 확인 뒤) |
| F26 | P2 ✅ 0.25.218 · DP-P97 · clip218_ui | (e) | 시트 칸 범위 → PowerPoint 표에 **병합(spans) · 기울임 · 밑줄 · 테두리 안 실림**(페이지 rangeTable 은 spans 를 줌) · OL P6 은 병합 없는 2×2 만 봄 | 세 편집기 중 시트만 | sheet.js rangeItem 1843 | S |
| T1 | **P1** ✅ 12-15 실물 21 묶음 · 실패 2(→ 0.25.217) | (c) | **실물 없는 Office 조합 8개**(슬라이드 ↔ Excel · Word · 페이지 ↔ Excel · 시트 ↔ Word) + PowerPoint → 편집기 3개는 `--pptx` 일 때만 · ⑧ 실물 0 | 가짜로 통과해도 실제 Office 가 다르게 읽은 예가 많았음(PG-136) | office_live.py case_excel 571 · case_word 1273 · case_ppt 919 | M(office_live 묶음 추가 · 실행은 개발 세션) |
| T2 | P2 ✅ 2026-12-15 · t2gaps_ui(판정 11 · info 3) · 결함 PG-179 · 180 · 181 | (b) | 구현 있는데 시험 없음 - 시트 칸 범위 → 슬라이드 · 페이지 · Word / 시트 개체 → 페이지 / Word → 시트 / Word 표 → 슬라이드 / 페이지 칸 범위 → 페이지 본문 / 다른 창 시트 → 시트(XML 수식) / 슬라이드 잘라내기 → PowerPoint / 그림 → 글 상자 | 회귀를 못 잡음 | 각 절 '없음' 칸 | M(시나리오 한두 개) |
| D1~D4 | P2 | (f) | 문서가 낡거나 과장(차트 · Ctrl+V 표 요소 · Excel 너비/높이) | 사용자 안내가 틀림 | 4절 | S |
| F13 | P3 ✅ 0.25.221 · 0f0b29b · DP-P109 · clip221_ui | (d) | PowerPoint **차트만** 붙이면 페이지 · 시트에서 그림이 되는데 '그림을 넣었습니다'뿐(skipped '차트'를 버림) | 섞였을 땐 알리는데 혼자면 안 알림 | nexa-clip 561~563 · server.py 3035 | S |
| F14 | P3 ✅ 0.25.224 · aa32f1b · DP-P120 · clip224_ui | (d) | 표 칸에 HTML 표를 붙이면 칸 서식 · 병합 · 너비 버림 · 알림 없음(열이 넘칠 때만) | - | page.js pasteGrid 1281 | S |
| F15 | P3 ✅ 0.25.227 · PG-159 · 공용 낮은 층 nexa-htmlgrid.js(네 읽기 = 어댑터 · 동작 그대로 · html_grid_check 기준선 + 실제 Chrome 시나리오 20 기대값 그대로) · 남긴 차이 PG-185(0.25.229 ①②⑤ 고침 · ③④ 남음) | (g)(e) | **같은 HTML 표를 읽는 길이 넷**(페이지 칸 parseHtmlGrid · 페이지 본문 NexaRich · 슬라이드 NexaClip.htmlTable · 시트 parseHtmlTable) + 시트 복사 copyHtml 단독 - DR-P49('Excel HTML ↔ 시트 셀 서식은 nexa-clip 에서')와 어긋남 | 서식 규칙이 따로 놀 위험 | sheet.js 1923 · 1863 · page.js 1240 | L |
| F16 | P3 ✅ 0.25.224 · c2d9075 · 26880f6 · DP-P123 · clip224_ui | (a) | 칸 선(칸마다 색 · 굵기)이 양방향에서 '가장 많은 색 하나'로 | - | htmlTable 355 · 367 · elPortable cells | M |
| F17 | P3 ✅ 0.25.221 · 209c9f8 · DP-P106 · clip221_ui | (e) | 슬라이드 Ctrl+Alt+V 에 PowerPoint 도형 **'개체로'** 항목 없음(그림 · 글만) | Ctrl+V 와 비대칭 | nexa-clip special 422 | S |
| F18 | P3 ✅ 0.25.221 · 91f38a9 · 6bc0cd3 · 4aca146(실물 data: 그림) · DP-P107 · DP-P113 · clip221_ui | (d)(g) | Word **/api/clip-file**(file:// 그림) 길이 페이지에만 · 시트 · 슬라이드는 글+그림이면 그림 또는 글 한쪽만 | - | studio.js 2837 · sheet.js 2667 | S~M |
| F19 | P3 ✅ 0.25.223(페이지만 - 슬라이드 · 시트는 전과 같음) · 848f393 · 7507569 · DP-P116 · clip223_ui | (d) | 웹 HTML 의 http 그림을 작업 공간에 안 올리고 외부 주소 그대로(png · jpg · gif 규칙 우회 · 오프라인 깨짐) | - | page.js richPaste 1337 | S |
| F20 | P3 ✅ 0.25.221 · 7107c77 · DP-P108 · clip221_ui | (a) | 페이지에서 개체만 고르고 캐럿이 없을 때 밖의 글 · HTML 붙이기 = 아무 일 없음(추측) | - | page.js 1367 | S |
| F21 | P3 ✅ 0.25.224 · 6d07007 · 26880f6 · DP-P121 · clip224_ui | (a) | 시트 골라 붙여넣기에 서식만 · 행/열 바꿈 · 수식만 · 빈칸 건너뛰기 없음 | Excel 사용자 기대 | sheet.js pasteAs 1112 | M |
| F22 | P3 ✅ 0.25.222 · 7b2722f · 39a591d · DP-P111 · clip222_ui | (a) | 슬라이드 개체에 표가 여러 개면 시트에서 같은 칸에 덮어씀(추측) · 표마다 실행 취소 기록 따로(추측) | - | sheet.js 1029 | S |
| F23 | P3 일부 ✅ 0.25.222(슬라이드 차트 → 페이지 · 시트 = 그림) · 2092c56 · DP-P112 · clip222_ui | (e) | 슬라이드 차트 → 페이지 · 시트는 빠짐(그림으로도 안 붙음) · PowerPoint 차트는 그림으로 붙음 · 슬라이드 차트 → Excel · Word = PNG 만(데이터 없음 · 알림 없음) | 길마다 다름 | elPortable 2525 other | S~M |
| F24 | P3 ✅ 시험 추가 · office_live P4b 실물 8/0(2026-12-15 08:32 · 84cdf17) | (c) | OL P4(슬라이드 → PowerPoint)가 회전 · 선/화살표 · 그림 · 아이콘 · 도형 25종 · 글 run 서식을 안 봄 | 실물 덮임 빈틈 | office_live case_ppt P4 | S |
| F25 | P3 ✅ 0.25.221 · 0f0b29b · DP-P109 · clip221_ui | (d) | 큰 범위 복사(3000칸 = 그림 · PowerPoint 표 / 5만 칸 = Excel XML)에서 형식이 조용히 빠짐 | - | sheet.js rangeItem 1844 · rangeXls 1890 | S |
| F27 | P3 ✅ 0.25.224(앞 절반 0.25.223 · 뒤 절반 466a034) · DP-P119 · DP-P124 · clip223_ui · clip224_ui | (e) | 칸 안 여러 문단의 TSV 가 길마다 다름(본문 범위 = 빈칸 · 칸 범위 = 줄바꿈) · 12시간 안 같은 글이면 메모장 글도 개체로 붙음(세 화면 공통) | - | nexa-rich toPlain 544 · page.js cellText 1173 · nexa-clip match 43 | S |

알려짐(다시 넣지 않음): E6 · P3 표 되살리기 · PowerPoint 도형 원본 글꼴 · 섞인 칸 Excel 행 쪼개짐.

## 6. 권하는 순서(협업 세션 의견 - 결정은 개발 세션)

1. **F1 + F2 + F3** - 말없이 내용 · 서식이 사라지는 세 길. F1 은 공용 모형에 이미 있는 cells · spans 를 받는 쪽이 쓰게(공용 NexaClip.tableObj 로 모으면 F15 일부도 같이).
2. **T1** - office_live 에 Excel ↔ 슬라이드 · 페이지 / Word ↔ 슬라이드 · 시트 묶음 + 만든 PowerPoint 문서로 P1~P3(준 파일 없이). 실물이 F9 · F12 · D9 의 추측을 판정한다.
3. **F4 · F5 · F6 · F7** - 공용 모듈 밖 길 정리 · 개체 모형(rot · run 서식) 확장 · 시트 잘라 붙이기 참조.
4. 문서 D1~D4(협업 세션이 바로 고칠 수 있음 - 결정 받으면).
