# 개체 복사 - PowerPoint 처럼 "그냥 붙이면 그림 · Shift 붙이면 글" 기술 검토 (engine-request #35, 2026-12-12)

> **지난 검토(2026-12-12 기준)** - 아래 '지금 동작'은 그때의 동작이다. 그 뒤 0.25.196(실제 글 · HTML · 그림을 클립보드에 · 화면 사이 개체) · 0.25.204(차트) · 0.25.211(원본 글꼴 face) · DP-P86/88/91 · 0.25.214~220(표 · 서식 · 회전 · 다른 작업 공간)으로 바뀌었다. 지금 동작 = [클립보드 덮임 점검](page-editor/clipboard-coverage.md) · `docs/editor.md` · `docs/pages.md` · `docs/sheets.md`.

## 1. 지금 동작(확인 결과)

- 개체를 고른 채 Ctrl+C 를 누르면 공용 모듈(`studio/nexa-objects.js` attach · DR-P31)이 개체 사본을 **그 화면 문서 안의 변수(CLIP)** 에 넣는다. 시스템 클립보드에는 표식 글 `[nexa 개체 N개 · xxxxxx]` 하나만 쓴다(nexa-clip 에 그렇게 보이는 까닭).
- 붙일 때는 시스템 클립보드의 글이 그 표식과 같을 때만 CLIP 의 사본을 붙인다. 그래서 **같은 화면 안**(같은 덱 · 같은 문서에서 덱 탭 전환)에서는 잘 된다.
- **슬라이드 → 페이지는 되지 않는다.** 페이지 편집기는 다른 HTML 문서(`page.html`)라서 덱을 바꾸면 CLIP 이 사라진다. 게다가 이번 수정 전에는 표식 글이 그냥 글로 흘러가 **페이지 본문(시트는 셀)에 `[nexa 개체 1개 · …]` 가 글자로 들어갔다.** 새로 고친 뒤 붙여넣거나 다른 탭에서 붙여넣어도 마찬가지였다.
  - 이번 커밋에서 바로 고친 것: 이 화면의 CLIP 에 없는 표식 글이 붙여넣기로 들어오면 삼키고 "다른 화면에서 복사한 개체라 여기에 붙일 수 없습니다" 라고 알린다(세 화면 공통, `nexa-objects.js` onPaste).
  - 화면 사이에 개체를 붙이는 것은 DR-P31 에서 "하지 않는다" 로 정했다. 슬라이드(px · 요소 모형)와 페이지(mm · 개체 · 블록 모형)는 모형이 달라 변환표가 있어야 하므로 아래 3단계로 넣는다.

## 2. PowerPoint 가 하는 일

PowerPoint 는 개체를 복사하면 클립보드에 **여러 형식을 한꺼번에** 올린다 - 자체 형식(PowerPoint 끼리 개체로) · PNG/EMF(그림) · HTML/RTF(서식 있는 글) · 일반 글. 받는 프로그램이 형식을 고른다: nexa-clip 은 기본 붙여넣기에 그림을, Shift 붙여넣기에 일반 글을 쓴다. 즉 "그림 · 글" 동작은 **보내는 쪽이 여러 형식을 같이 올리는 것**으로 생긴다.

## 3. nexa-slide 로 같은 일을 할 수 있는가 - **된다(단계적으로)**

브라우저도 클립보드에 여러 형식을 올릴 수 있다. 다만 형식마다 쓰는 길이 다르다.

| 형식 | 쓰는 길 | 지원 |
|---|---|---|
| `text/plain` · `text/html` | copy 이벤트의 `clipboardData.setData`(동기) 또는 `navigator.clipboard.write` | 모든 브라우저 |
| `image/png` | `navigator.clipboard.write([new ClipboardItem({...})])` 만(비동기 · 사용자 키 입력 안에서 · https 또는 localhost) | Chrome · Edge · Safari 13.1+ · Firefox 127+ |
| 자체 형식(`application/x-nexa…`) | Chrome 은 `"web application/x-nexa"` 사용자 형식 · Safari 는 async 쓰기에서 사용자 형식을 받지 않음 | 브라우저마다 다름 → **쓰지 않고 `text/html` 안에 표식을 숨긴다** |

설계 요지:

1. **표식은 글이 아니라 HTML 안으로** - `text/html` 에 `<meta name="nexa-clip" content="<표식>">`(또는 `data-nexa-clip`)을 넣어 개체 붙여넣기를 알아보고, `text/plain` 에는 **개체의 실제 글**(글상자 글 · 표는 탭 구분 TSV · 그림은 대체 글/파일 이름)을 쓴다. 그러면 nexa-clip 목록에도 표식 대신 내용이 보이고 Shift 붙여넣기가 글을 준다.
2. **그림(PNG) 같이 올리기** - Ctrl+C keydown(사용자 입력) 안에서 `navigator.clipboard.write` 한 번으로 `text/plain + text/html + image/png` 를 함께 쓴다(copy 이벤트의 동기 쓰기와 섞으면 나중 것이 앞의 것을 지운다). `ClipboardItem` 은 Promise<Blob> 을 받으므로 PNG 를 만드는 동안 기다려 준다(Safari 도 이 꼴을 요구).
   - 그림 개체: 원본 파일을 읽어 canvas 에 자르기 · 회전 · 뒤집기를 반영해 PNG - 어렵지 않음.
   - 글상자 · 표 · 도형: 화면 렌더(HTML)를 그림으로 바꿔야 한다. Chrome 은 SVG `foreignObject` → canvas 로 되지만(작업 공간 글꼴을 data URL 로 넣어야 함), **Safari 는 foreignObject 를 그린 canvas 를 오염(tainted)으로 보아 PNG 를 꺼낼 수 없다.** 사용자 환경이 Safari 이므로 이 경우는 서버가 이미 PDF 에 쓰는 헤드리스 Chrome 으로 개체 한 개를 찍는 API(`/api/clip-png`)가 필요하다(1~3초 - Promise 로 기다림). 
   - 사본 크기: 화면 배율이 아니라 슬라이드 1:1(또는 2배 · 레티나) px.
3. **nexa 안에서 붙여넣기**
   - 그냥 붙이기(Ctrl/Cmd+V) = 지금처럼 **개체**로(같은 화면). PowerPoint 끼리 붙이면 개체로 붙는 것과 같다.
   - Shift 붙이기 = **글로** - 슬라이드는 새 글상자 · 페이지는 커서 자리에 문단/표 · 시트는 셀(TSV). CLIP 에 사본이 있으므로 클립보드를 다시 읽지 않아도 된다.
   - 브라우저 차이: Windows Chrome/Edge 의 Ctrl+Shift+V 는 '서식 없이 붙여넣기'로 paste 이벤트가 오고, macOS Safari 의 Cmd+Shift+V 는 paste 이벤트가 오지 않는다(메뉴에 없는 키). 그래서 Shift 는 **keydown 에서 기억**하고, paste 이벤트가 안 오면 CLIP 의 글로 처리한다.
   - 다른 화면(슬라이드 → 페이지)에서 온 것: HTML 표식에 개체 JSON 을 함께 실으면 문서가 바뀌어도 읽을 수 있다. 모형 변환(px→mm · 요소 → 페이지 개체)이 필요하므로 그림 · 글상자 · 표부터. 변환이 없는 종류는 PNG 그림으로 붙인다(PowerPoint 에서 다른 앱으로 붙일 때와 같다).
4. **바깥 프로그램에 붙여넣기**(nexa-clip · 워드 · 엑셀 · 메일): PNG 가 있으면 그림, Shift/서식 없이 붙이면 글, 워드 · 메일의 기본 붙여넣기는 HTML(표는 표로). PowerPoint 표 복사와 같은 결과.

## 4. 단계 · 크기 · 결정할 것

| 단계 | 내용 | 크기 | 위험 |
|---|---|---|---|
| 0 (b5742c0 · 0.25.195) | 다른 화면 · 새로 고친 뒤 표식이 본문 · 셀에 글자로 들어가던 것 막기 + 알림 | 완료 | - |
| 1 | 표식을 `text/html` 로 옮기고 `text/plain` = 실제 글 · `text/html` = 표/글/그림 태그. Shift 붙이기 = 글(세 화면) | 중(공용 모듈 + 화면마다 `o.text(ids)` · `o.html(ids)` · `o.pasteText`) | 시험 `slideattach` · `sheetx` · `page_ui` 의 표식 기대값 수정 · **✅ 1455bfe(0.25.196)** |
| 2a | 그림 개체 PNG 같이 올리기(브라우저 canvas) | 소~중 | 권한 거절 시 1단계 동작으로 물러남 · **✅ ddbeab4 · 0db1a5d(canvas - 페이지 · 시트 개체 · 셀 범위 · 표 칸)** |
| 2b | 글상자 · 표 · 도형 PNG - Chrome 은 foreignObject, Safari 는 서버 헤드리스 Chrome API | 대 | 글꼴 · 그림 포함 · 속도(1~3초) · 서버에 Chrome 이 없으면 PNG 없음 · **✅ ddbeab4(슬라이드 개체 = 서버 /api/clip-png 헤드리스 Chrome · Chrome foreignObject 길은 안 씀)** |
| 3 | 화면 사이 개체 붙여넣기(슬라이드 ↔ 페이지 · 시트 그림) | 대 | DR-P31 개정 필요 · 모형 변환표 · **✅ 1455bfe · dfebea6(DR-P31 개정 · 밖에서 온 표 = DR-P44)** |

결정할 것(사용자):
- D1. 1단계부터 진행할지(추천: 1 → 2a → 2b 순서 · 3은 따로).
- D2. nexa 안에서 Ctrl+V 의 기본 = **개체**(추천 · PowerPoint 끼리와 같다) / 그림.
- D3. 2b 의 Safari 길(서버 헤드리스 Chrome API)을 넣을지 - 넣지 않으면 Safari 에서 글상자 · 표 복사는 PNG 없이 글 · HTML 만 올라간다.

## 5. 진행(2026-12-12 ~ 13 · 0.25.196)

- 1 ~ 3단계와 4단계(시트 셀 범위 · 페이지 표 칸 범위 복사에도 그림)를 한 판으로 넣음. 사용자 결정 = DR-P44(밖에서 온 표 Ctrl+V = 편집 가능 · Ctrl+Shift+V 글 · Ctrl+Alt+V 골라 붙여넣기) · DR-P45(그림 항상 같이 · 끌 수 있게) · DR-P31 개정.
- 시험: full 20261212-233748 = 6단계 PASS · run_all 94/94(Office 8 건너뜀) · regress 32덱 같음 · clipx 54 · clipkey · slideattach · sheetx · pageui · clippng 13항 · 붙인 꼴 table-obj check_parity/export_pptx OK.
- 남은 것(다음 후보): 페이지 · 시트 개체의 서버 렌더 그림(지금은 canvas 근사) · 페이지 본문(표 밖) 복사에 그림 · Safari 실기 확인 · 실제 PowerPoint · Excel 클립보드로 붙여넣기 확인(사람 눈).

## 6. 글꼴 이름(2026-12-13 · 0.25.197)

- 사용자 보고: PowerPoint 에 '원본 서식 유지'로 붙이면 글꼴만 바뀜 → text/html 의 칸 · span · 글 문단 style 에 `font-family:'X';mso-ascii-font-family:'X';mso-fareast-font-family:'Y';mso-bidi-font-family:'X'`(Office 는 mso-fareast 가 없으면 한글을 테마 글꼴로 바꾼다). 이름은 `Render.fontNames(역할)` = 작업 공간 fontPresets 의 latin · ea(없으면 css 첫 이름 · 일반 이름이면 싣지 않음). 공용 모형에 `ff` · `ffe`(한글 글꼴이 다를 때만).
- 시험: full 20261213-010225 = 6단계 PASS · run_all 94/94(Office 8 건너뜀) · regress 32덱 같음 · clipx 55([글꼴] 포함) · slideattach · sheetx · clipkey.

## 7. PowerPoint 고유 형식(2026-12-13 · 0.25.199)

- 왜: 브라우저는 text/html · image/png 만 올릴 수 있어 PowerPoint 의 기본 Ctrl+V 는 HTML 표를 서식 없이(또는 테마로) 받는다. → 서버(이 PC)가 `Art::Table ClipFormat`(OPC zip · PPTX 와 같은 a:tbl) · `Art::GVML ClipFormat`(도형)을 덧붙인다(DR-P47).
- 흐름: 복사 직후 한 번 + 브라우저가 그림을 더해 클립보드를 다시 쓴 뒤 한 번(그 쓰기가 덧붙인 형식을 지우므로). 서버는 마지막 패키지를 기억(같은 marker · 같은 내용은 다시 만들지 않음) · CLIP_NATIVE_LOCK(동시 요청 8초 뒤 busy).
- 판정: 클립보드 HTML 의 표식(crypto 난수) - 주소 판정(루프백만)은 터널로 편집하는 서버 PC 사용자를 막아 걷어냄(b67f616).
- 확인: 표 = 사용자 화면에서 PowerPoint 그냥 Ctrl+V 로 서식 있는 표(02시쯤) · 도형(GVML) = 사용자 확인 2026-12-13.
- 시험: full 20261213-032337 = 6단계 PASS · run_all 98/98(clipnative · clipnativeh · clipnativeapi 포함 · Office 8 건너뜀) · regress 32덱 같음 · clipnative_ui 12단계 · clip_native_api 34항 · clip_native_handler 24항 · clipx · slidecells_ui · slideattach.

## 8. 반대 방향 - PowerPoint → 슬라이드 요소(2026-12-13 · 0.25.200)

- studio/clip_paste.py(표준 라이브러리만): Art::GVML → rect(반경) · ellipse · shape 24종 · text(서식 표기) · line/arrow · 채움 없는 custGeom = curve · image · group · 표 → table-obj · 테마 색.
- /api/clip-paste: 붙여넣은 그림 · 글 sha256 이 이 PC 클립보드와 같을 때만 변환(DR-P48). 화면은 그림(또는 앞뒤 빈칸을 뺀 4글자 이상 글) 붙일 때만 부른다. 해시: png = IEND 까지(pngCore) · text = \r\n → \n · 끝 줄바꿈만 떼고 앞뒤 빈칸은 그대로(서버 norm_text 와 같음). 끄기: **그림이 있는 붙여넣기**가 한 번도 성공 못 한 채 nomatch 세 번이면 그 화면에서 끔(글만은 다른 프로그램 글이 대부분이라 세지 않음) · off:true(platform · disabled) 나 404(허브) 는 한 번에 끔. 같은 편집기 표식 · 글 편집 중 · 표 칸 선택 · Ctrl+Shift+V · 밖 HTML 표(2칸 이상)는 부르지 않음. 슬라이드보다 크면 가운데로 옮기며 줄임.
- 시험: full 20261213-113433 = 6단계 PASS · run_all 99/99(clippaste 포함 · Office 8 건너뜀) · regress 32덱 같음 · clippaste_ui 17단계 · clipx · slideattach · clipnative_ui.

## 9. 세 화면 공용(2026-12-13 · 0.25.201)

- 19c510a: 공용 nexa-clip.js 에 pptPaste · nativeSend · slideEls(공용 모형 → 슬라이드 요소) · tableObj · portableOf(서버가 바꾼 도형 → 공용 모형) · markHtml. 슬라이드는 같은 함수를 부르게만(동작 같음) · 페이지 · 시트는 attach native + 그림 붙여넣기에서 pptPaste + 칸 · 셀 범위 복사에 표식 + Art::Table.
- 시험: full 20261213-144758 = 6단계 PASS · run_all 101/101(Office 8 건너뜀) · regress 32덱 같음 · clippaste_ps 18 · clippaste_ui · clipnative_ui · clipword 17 · clipxls 8 · clipx · sheetx · pageui · clipppt 통과.

## 10. Word · Excel(2026-12-13 · 0.25.202)

- Word ↔ 페이지: nexa-rich.js(새 · HTML → 블록) · nexa-text.js(sliceBlocks · insertBlocks · richCopy) · page.js richPaste(본문 = 블록 · 칸 · 글 상자 = 문단(flat) · 서식 없는 HTML 은 옛 글 붙여넣기 · HTML 표도 richPaste 가 먼저 · 칸 안 HTML 표는 격자). MsoTitle = title · MsoSubtitle = h2 · 선 없는 웹 표 = border none.
- Word 그림: file://…msohtmlclip… = /api/clip-file(글 해시 + 클립보드 HTML 의 주소 + 임시 폴더 그림만) · data: = /api/image · http = 그대로. 그림만 복사(글 4글자 미만) = pasteImageFiles 로(80fad7c - 그림이 빠지던 퇴행).
- Excel ↔ 시트: 복사 HTML(col width · tr height · mso-number-format · .5pt 테두리 · font-family · 수식 칸 x:num · 숫자 꼴 글 \@ · 칸 안 줄바꿈) · 붙여넣기 HTML(x:num 원값 · 형식 → fmt · 테두리 → bd · 기본 아닌 글꼴 → font · 열 너비 · 큰 행 높이). 수식: /api/clip-sheet(ProgId Excel.Sheet 또는 시트 표식일 때 · x:num 만이면 안 부름) · /api/clip-xls(잘라내기 포함).
- PowerPoint 표 하나(Art::Table) 받기(c22755d · 서버 clip_paste.convert).
- 시험: full 20261213-144758 = 6단계 PASS · run_all 101/101(Office 8 건너뜀) · regress 32덱 같음 · clippaste_ps 18 · clippaste_ui · clipnative_ui · clipword 17 · clipxls 8 · clipx · sheetx · pageui · clipppt 통과.
