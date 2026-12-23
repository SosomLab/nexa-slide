# 페이지(Page) 편집기 - 설계

> 세 번째 문서 종류. 슬라이드(PowerPoint) · 시트(Excel)에 이어 **페이지(Word · Pages)**.
> 결정 = [decisions.md](decisions.md) · 할 일 = [TODO.md](TODO.md) · 지금 상태 = [STATUS.md](STATUS.md) · 무인 진행 규칙 = [../autodev.md](../autodev.md)

## 1. 목표와 범위

- **1단계(범용 워드)**: 문단·글자 서식, 스타일, 목록, 표, 그림, 머리말·꼬리말·쪽 번호, 용지·여백, 쪽 경계 표시, DOCX·PDF 내보내기, 템플릿, AI 요청·변경 이력·병합 저장.
- **2단계**: 편집 중 실시간 쪽 나눔, 구역·다단(너비가 다른 2단 포함), 글 상자·도형(문단/쪽 고정), 윗주(루비), 각주, DOCX 가져오기, 해설지 템플릿 완성(예시 PDF 재현).
- **3단계**: 변경 내용 추적·메모, 목차·상호 참조, 표 스타일, 개요 보기.
- 예시 문서(수능특강 해설지, 한글에서 만든 12쪽 A4, 너비가 다른 2단 + 단어 주석 + 도형 + 떠 있는 상자)는 **2단계의 수락 기준**이다. 단어 주석·도형은 Word·Pages 에 대응 기능이 있는 것(윗주 · 글자 테두리/음영/형광펜 · 고정 도형 · 글 상자)으로만 만든다(DR-P03). 단어 **아래** 주석처럼 Word 에 대응 기능이 없는 것은 D-P01(미정).

## 2. 원칙

1. **문서 모델은 하나** - 흐르는 본문 + 쪽 고정 개체(DR-P02). Pages 식 2모드는 두지 않는다.
2. **JSON 이 진실의 원본** - DOCX·PDF 는 내보내기 산출물. 렌더 규칙은 화면(JS)과 내보내기(Python) 두 곳에 있고 동일성 시험으로 묶는다(슬라이드의 `check_parity` 와 같은 방식).
3. **외부 편집 라이브러리 없음** - 글 편집 엔진을 자체 구현하고 세 종류가 같이 쓴다(DR-P04). 빌드 단계 없는 순수 JS 를 유지한다.
4. **공용 뼈대 먼저** - 슬라이드·시트의 중복을 공용 모듈로 뽑고 그 위에 페이지를 만든다(DR-P09). 공용화는 동작을 바꾸지 않는다(회귀: run_all · PPTX XML 동일).
5. **kind 는 등록부로** - `== "sheet"` 2분기(19개 파일 약 57곳)를 종류 등록부 조회로 바꾼다. 모르는 kind 가 슬라이드로 떨어지지 않게 한다. (2026-11-27: 서버 쪽 `kinds.py` 는 미룸 - PG-020, 지금은 `page` 갈래 분기 추가. 화면 쪽은 `nexa-kinds.js`)
6. **같은 기준 하나**(DR-P14) - 개체 선택·이동·크기·편집·지우기와 문서 저장·불러오기·밖의 변경 따라가기·실행 취소는 세 종류가 공용 모듈 하나의 기준을 따른다(저장 `nexa-doc.js` · 개체 조작 `nexa-objects.js`). 화면은 어댑터(문서 읽기·쓰기·그리기 훅)만 갖고, 새 기능을 한 화면에만 따로 만들지 않는다.

## 3. 문서 형식 (`decks/<id>.json`, kind = "page")

```json
{"id": "report1", "title": "…", "kind": "page", "version": 1, "updated": "…", "slides": [],
 "page": {"size": "A4", "orient": "portrait", "margin": {"t": 25, "r": 20, "b": 25, "l": 20},
          "header": {"blocks": []}, "footer": {"blocks": []}, "first": null, "number": {"show": true, "pos": "footer-center"},
          "columns": {"count": 2, "gap": 8}},
 "styles": {"body": {"font": "body", "size": 10.5, "line": 1.6}, "h1": {"based": "body", "size": 20, "bold": true}},
 "blocks": [
   {"id": "b01", "type": "p", "style": "h1", "runs": [{"t": "제목"}]},
   {"id": "b02", "type": "p", "align": "justify", "runs": [{"t": "본문 "}, {"t": "굵게", "b": 1}, {"t": " 색", "c": "accent"}, {"t": "뜻", "fn": "각주 글"}]},
   {"id": "b03", "type": "p", "list": {"kind": "bullet", "level": 0}, "runs": [{"t": "항목"}]},
   {"id": "b04", "type": "table", "cols": [40, 60], "width": 80, "align": "center", "rows": [{"id": "r1", "head": true, "h": 12, "cells": [{"id": "c1", "valign": "middle", "blocks": []}]}]},
   {"id": "b05", "type": "image", "src": "assets/…", "w": 80, "align": "center"},
   {"id": "b06", "type": "break", "kind": "page"},
   {"id": "b07", "type": "break", "kind": "section", "columns": {"count": 1}},
   {"id": "b08", "type": "break", "kind": "column"}
 ],
 "objects": [{"id": "o1", "type": "shape", "shape": "ellipse", "anchor": "b02", "rel": "para", "x": 10, "y": 2, "w": 30, "h": 12,
              "fill": null, "line": {"c": "accent", "w": 1, "dash": "solid"}, "z": "front"}]}
```

- `slides: []` 는 서버 검증 호환용으로 둔다(시트와 같은 이유) - 종류 등록부가 자리 잡으면 뺀다.
- 길이 단위 = mm, 글자 크기 = pt. 색·글꼴은 토큰 이름(`accent`, `body`) 또는 값 - 슬라이드와 같은 `tokens.json`·`fontPresets` 를 쓴다.
- **블록마다 id** - 병합·diff·작업(op)·AI 제안의 단위. 표는 행·셀 id.
- **표 5차 필드**(bundle45 · DP-P50): 표 `line{c,w}` · `pad` · `band` · `headFill`, 칸 `border` 변 개체 `{w, c, dash}` - 화면은 CSS 변수(`--tb-w` · `--tb-c` · `--tb-pad` · `--tb-head`)와 `bandOf`(머리글 뺀 짝수 번째) · DOCX 는 tblBorders · tblCellMar · shd · tcBorders.
- **칸마다 여백**(bundle57 · 57e396d): 칸 `pad`(mm · 0~10 · 네 변 같게) - 화면 td padding(표 `--tb-pad` 를 덮어씀 · 맞춤은 계산된 padding 을 재므로 따라감) · 속성 탭 칸 절 data-ptn=cellpad(고른 칸들에 한 번에 · 비우거나 음수면 필드 지움 · 10 넘으면 10 · 섞인 범위는 빈 값 + placeholder '섞임' · `data-mixed=pad` - 채우기 · 세로 맞춤도 섞이면 켜진 단추 없이 '섞임'(DP-P68 · aaf7007)) · DOCX tcPr 의 tcMar(shd 뒤 · vAlign 앞 · mm×56.7 dxa) · 가져오기는 네 변이 같은 dxa 일 때만.
- **표 들여쓰기**(bundle56 · b48ec57): 표 `indent`(mm · 0 초과 100 이하 · 왼쪽 정렬 표만) - 화면 marginLeft + 본문 너비 표는 calc(100% − indent) · 너비 % 표는 min(w%, 100% − indent) · 다단은 page-flow 가 단 너비에서 뺌(data-ind) · DOCX tblInd(넘치면 tblW dxa = 본문 − indent) · 가져오기는 jc 가 왼쪽이고 0.5mm 이상일 때만. 칸 고르기 `S.csel.loose`(Ctrl+누름 - 떨어진 칸 · 줄 수 계산에 안 씀 · 테두리는 칸마다).
- **표 모양**(5c4f9b2): 표 `width`(본문 너비의 % 10~100 · 없으면 100) · `align`(블록 공통 규칙 - 내보내기는 center/right 만 `w:jc`, 너비 100 이면 무시) · `border`(all | none | inner-v) / 행 `h`(mm 양수 · 최소 높이 - DOCX `trHeight atLeast`, 가져오기는 exact 도 최소로) · `head` / 칸 `fill` · `valign`(top | middle | bottom) · `border`(PG-123 - `{top|right|bottom|left: "none" | "thick"}` - 적지 않은 변은 표의 테두리 그대로 · none = 선 없음(화면 border-style hidden · DOCX `tcBorders` nil) · thick = 1.5pt(화면 1.5pt solid #333 · DOCX single sz 12 · tcPr 안 순서 tcW → gridSpan → vMerge → tcBorders → shd → vAlign) · 가져오기는 nil·none → none, sz 8 넘음 → thick, 보통 굵기는 옮기지 않음) · `colspan`·`rowspan`. 그리기는 `NexaPage.tableLook · rowLook · cellLook` 한 기준(편집 화면 · 인쇄).
- **목록은 문단의 속성**(`list: {kind: bullet|number|check, level, restart?, done?}`) - Word 의 번호 매기기와 같다. 이어진 목록 문단이 한 목록이고 번호는 그릴 때 센다(DP-P06).
- `runs` = [{t, b, i, u, s, c, hl, sup, sub, font, size, link, ruby, fn, img}] - 인접한 같은 서식은 합쳐 저장한다(정규화). **그림 조각**(f2de9c0 · PG-126 · DP-P27) = `{t: "\uFFFC", img: {src, w(mm), h?, alt?}}` - 길이 1 글자 · 이웃과 합치지 않음 · 서식은 걸려도 그림은 그대로(`img` 는 setMark/toggleMark 로 걸고 떼지 않음 · 치는 글에 번지지 않음 - typingMarks) · 붙여넣기 · 치기 글의 U+FFFC 는 지움 · 슬라이드 표기(markupRuns)에서는 버림. 화면 = `span.nt-img[contenteditable=false] > img + span.nt-img-ch(U+FFFC · 숨김)`, 쪽 나눔(page-flow linesOf/split)은 그림 사각형을 한 단위로. DOCX = 줄 안 그림(`_pic_run` - 블록과 공용), 가져오기는 글이 있는 문단의 inline 그림 → 조각 · 그림만 있는 문단 → 블록. `fn` = 그 글 조각 뒤에 다는 **각주 글**(화면은 조각 뒤에 위 첨자 번호 `[data-fn]::after`)(1~2000자, 번호는 문서 순서로 센다 - `page_doc.footnotes`). 본문·표 칸의 fn 만 각주가 된다(머리말·꼬리말·개체 안은 Word 가 받지 않는다).
- **나누기** `{type: "break", kind}` - `kind` = `page`(기본, 쪽 나누기) · `column`(다음 단으로) · `section`(구역 나누기 - 그 뒤부터 `columns` 의 단 수). `columns` 는 `kind: "section"` 에만 둔다.
- **단** `columns` = `{count: 1~4, gap?: mm 0~50(기본 8), line?, widths?}` - 문서 전체는 `page.columns`, 구역 나누기 뒤는 그 블록의 `columns`(`page_doc.columns_of`). **단 너비**(53771bd · DP-P30) `widths` = 길이 count 인 양수 비율(가장 좁은 단 ≥ 합의 15% · count 1 이면 무시 · 모두 같으면 정규화가 지움 - `_check_columns` · `col_ratio` · `_norm_columns`). 화면의 단 고르기는 1~4단.
- **옆으로 흐름**(2cf1c00 · DP-P26 → 목록 문단도 DP-P29 · 598e363 · 727f91f) = 그림 개체 `wrap: "square"`(rel para · 그림만) + `side`(left 기본 - 적지 않음 | right). 매인 문단의 `::before` 를 그림 크기(w + 1.5×2 · h + 1.5mm · margin-top y)의 float 으로 만들어 글이 옆으로 흐른다 - `NexaPage.floatOf/applyFloat`(편집·인쇄 공용 · 문단 `data-fl` · `--pg-fw/--pg-fh/--pg-fy`), 목록 문단(`.pg-li` - ::before 가 글머리)은 쓰지 않는다. 그림은 drawObjects 가 문단 왼쪽/오른쪽 끝에 붙인다. DOCX = `wp:wrapSquare bothSides` + `positionH relativeFrom column · align left/right`, 가져오기는 wrapSquare · wrapTight · wrapThrough(문단 기준) → square(맞춤이 없으면 x > 60mm 를 오른쪽) · x 0.
- **떠 있는 그림**(d1dc664) = `objects[]` 의 `{id, type: "image", src, alt?, anchor, rel, x, y, w, h, z?, wrap?: "topbottom" | "square", side?: "right"}` - 자리·크기·앞뒤는 도형과 같고 모양 대신 `src`, 안의 글(`blocks`)은 없다. `wrap: "topbottom"`(그림만 · `rel: "para"` 일 때) = 매인 문단의 위에 `y + h + 1.5mm` 자리를 둔다 - 문단의 투명한 위 테두리(`--pg-res` · `data-res`)라 쪽 나눔이 문단 높이로 같이 센다(`NexaPage.reserveOf · applyReserve` - 편집 · 인쇄 공용, DP-P25). DOCX = `wp:anchor` + `pic:pic`(behindDoc · wrapTopAndBottom), 가져오기는 square/tight 를 경고.
- **시트 형식 검사**(bundle43 · DP-P46): `sheet_doc.validate(deck)` - 탭의 `drawings` 가 목록 · 항목이 객체 · `type: "shape"` 만 필드 규칙(sheets.md 표) · 탭 안 도형 id 겹침. 서버 통째 저장(탭 id 검사 뒤) · 작업 단위 저장(ops 를 얹은 결과) · `save_deck` 이 부른다. 그림 · 모르는 종류 · 모르는 필드는 보지 않는다.
- **시트 도형의 XLSX 표현**(bundle40 · DP-P45): XlsxWriter 가 쓴 사각형 글 상자를 `wb.close()` 뒤 `export_xlsx._shape_fx` 가 drawing XML 에서 고친다 - 앵커 하나씩(그림 앵커는 그대로) 쓴 순서대로 도형과 맞춰 `prst`(ellipse · roundRect + adj = 모서리/짧은 변) · `a:xfrm rot` · `a:alpha` · `effectLst`. 회전 [45,135)·[225,315) 은 돌린 상자(가로·세로 맞바꿈 · 가운데 그대로)가 덮는 칸으로 `twoCellAnchor` from/to(0.25.230 · PG-129 · `_rot_cells` · `_shape_anchor` - 행·열을 넣으면 칸과 같이 움직인다 · 칸 계산이 안 되면 예전 `absoluteAnchor`) · xfrm 은 돌리기 전 그대로. 글 상자 수 ≠ 도형 수 · 어긋남 · 예외면 파일을 그대로 둔다.
- **시트 도형의 선 · 화살표**(bundle39 · DP-P44): 탭 `drawings[]` 의 `{type: "shape", shape: "line"|"arrow", at, dx, dy, w, h, flip?, line?}` - `w`·`h` = 끝점까지의 가로 · 세로 px(한쪽 0 가능 · 둘 다 0 은 안 됨) · 페이지 `objects` 의 선과 같은 필드 · 그리기도 `NexaPage.objectSvg`(바깥 svg 만 선 굵기 4배 · 12px 이상 여유 상자 - 0 높이 선이 칠해지게). XLSX 는 내보내지 않음.
- `objects`(2단계, PG-103) = 떠 있는 도형·글 상자: `{id, type: "shape", shape, anchor, rel, x, y, w, h, fill?, line?: {c, w(pt 0~20), dash: solid|dash|dot} | null, flip?, z?: "front"|"behind", blocks?(안의 글 - 선에는 없음), valign?: top|middle|bottom, pad?(mm), rot?(도 -3600~3600 · 선 · 화살표 제외), radius?(mm 0~1000 · rect | round), shadow?: true(선 · 화살표 제외)}` - rot · radius · shadow 는 슬라이드 요소와 같은 이름 · 뜻(DP-P38). 회전은 **개체 상자(.pg-obj)째** `transform: rotate()`(가운데 기준 · eccfa72 - 선택 테두리 · 손잡이 · 그림 · 글이 같이 돈다). 끌기 미리 보기는 `translate(…) rotate(…)`, 크기 조절은 `NexaObjects.attach` 의 `rules(id).rot` 로 끈 거리를 개체 축으로 돌리고 반대쪽을 화면에 고정(rot 가 없으면 전과 같은 계산 - 슬라이드 · 시트는 rot 를 넘기지 않음). 그림 개체도 같은 `rot` · `shadow`(f93b9bc - 상자째 회전 · img 에 drop-shadow · DOCX `pic:spPr` 의 `a:xfrm rot` · `a:effectLst/a:outerShdw`). 회전 손잡이(76846e2): 고른 개체 안의 `.pg-rot`(위쪽 가운데 −24px · 개체 상자와 같이 돎) - `bindRotate()` 가 document 의 pointerdown · mousedown 을 capture 로 잡아 NexaObjects 의 개체 끌기 · 고르기로 넘기지 않고, 개체 바깥 사각형의 가운데에서 본 마우스 방향(위쪽 = 0°)을 끄는 동안 상자 transform 에만 쓰다가 놓을 때 `changeObj`(되돌리기 한 번). 인쇄 · 쪽 미리보기 · 저장 사본 복제에서 `.pg-rot` 를 지운다. 글 뒤 층(#objsBack)의 손잡이는 본문 아래라 직접 눌리지 않아, 같은 capture 처리의 `behindHandle` 이 고른 글 뒤 개체의 `.nx-h` · `.pg-rot` 사각형(±2px) 안을 누른 것을 손잡이로 넘긴다(c49ede6) - 회전은 바로 시작, 크기는 같은 자리의 pointerdown 을 손잡이에 다시 보내 NexaObjects 가 받게 하고 원래 누름은 막는다. 넘겨받는 것은 종이 안(#paper · #objs · #objsBack 밖 = 본문 · 표 칸)을 눌렀을 때만(db474c1 - 창 배경 · 메뉴 · 찾기 막대 같은 덮개는 종이 밖). 선 투명도 칸(`lalpha`)은 채움과 같은 표기 - 기본 검정은 `#333333` 에 붙이고 0 이면 지운다. 시트 도형(42885fe · DP-P39): 탭 `drawings[]` 의 `type: "shape"` - 필드는 페이지 도형과 같고 자리 · 크기만 시트 그림 관례(at + dx · dy · px). `sheet.html` 이 `page-render.js` 를 싣고 `shapeHtml` 이 `NexaPage.objectSvg`(px → mm)로 그린다(`div.drw.shape` - 상자째 회전 · 글 `.drw-text` · 그림자 = svg drop-shadow). 조작은 그림과 같은 `attachDrawings`(선택자 `#draws .drw`) · `rules` = 도형 `{ratio:"shift", rot}` · 돌린 도형은 `#drawHandles` 상자를 도형 가운데 기준으로 돌림. XLSX 는 `insert_textbox`(사각형 글 상자). 회전 손잡이(0c96bd3)는 `#drawHandles` 안 `i.drw-rot`(도형 하나일 때만) · `bindDrawRotate()` 가 페이지 `bindRotate` 와 같은 규칙으로 document capture 누름을 잡아 `mutate` 로 `rot` - 끄는 중 Esc 는 `stopImmediatePropagation` 뒤 고르기를 다시 세운다(페이지 `pickObj` 도 같이). 도형 dblclick(#gridIn capture) → 속성 탭 글 칸. 문구는 `drawWord(ids)`(도형 · 그림 · 그림·도형). 행 · 열 작업(42e63c7): 화면 `shiftAxis`(mutate 안 · 병합 처리 뒤)와 서버 `sheet_struct.shift` 가 `drawings[].at` 을 같은 `mv` 로 옮기고, 지워지는 줄이면 `at` = 지운 자리 첫 줄 + 그 방향 dx/dy 삭제. 투명도(ee68a60): 도형 채움 · 선은 색 `#RRGGBBAA`(슬라이드와 같은 표기 · 화면은 safeColor 그대로 · DOCX `a:srgbClr` 안 `a:alpha`(1/1000 %) - 투명도가 없으면 전과 같은 닫힌 요소) · 그림 개체는 `opacity`(0~1 · 그림 개체만 · img opacity · DOCX `a:blip/a:alphaModFix amt`) - 배치를 글자처럼 · 본문 그림으로 바꾸면 버린다. 손잡이 위에서는 Shift · Ctrl 이 고르기를 바꾸지 않음(fcfe969 - Shift = 비율 규칙: 도형 shift · 그림 keep).
  `shape` = rect · round · ellipse · line · arrow · bracket-l · bracket-r · brace-l · brace-r. `anchor` = 본문 맨 위 단계 **문단의 id**(Word 처럼 문단에 매인다 - DP-P15), `rel` = `page`(그 문단이 놓인 쪽의 왼쪽 위 기준) | `para`(그 문단의 왼쪽 위 기준), x·y·w·h 는 mm. 매인 문단이 없어지면 정규화가 첫 문단에 다시 맨다. 그림 개체(`type: "image"` · 둘러싸기 `wrap`)는 PG-103 · PG-126 에서 생겼다.

## 4. 구성

### 4-1. 화면(공용)

| 모듈 | 내용 | 뽑는 곳 |
|---|---|---|
| `nexa-shell.js` · `nexa-shell.css`(js 는 api·toast·상태·배너·메뉴까지 - PG-010, 나머지는 PG-011 · css 1차 bd1bfe1 = 슬라이드·시트 공통 규칙 - 세 화면 인라인 `<style>` 약 1,055줄(개발 세션 실측) 가운데 index.html 44줄 · sheet.html 43줄을 옮김: `:root` 색·그림자 토큰 · 바탕 · `.chip` · `.ib` · `.vsep`(flex none - DP-P31) · `header` · `#status` · `#sessChip` · `#sessDlg` · `.menu`. 화면만의 토큰(시트 `--grid`)과 시트 `.menu` min-width 190 은 화면에 남김 · **2차 88b50c7 = page.html 도 링크**(페이지만의 것 = `--accent` · `--muted` · `--paper` · body overflow · `#pageInfo` · `.menu` min-width 160 · `--mark` 초안 배지는 공용으로 옮김) · **종이 안 문서(`#paper` · `#printPages` · `#railMini`)는 화면 글꼴을 물려받지 않게 13px/1.5 Pretendard 줄로 묶음**(DP-P32 · fca68d2) · **3차 352e04b = `#banner` · `#notice, #engNotice` · `#toast` 도 공용**(DP-P33 - 세 화면의 것을 지움) · **4차 dcccf94 = 시트가 `nexa-side.css` 를 불러옴**(nexa-shell.css 앞 - 같은 규칙 53줄 지움 · 시트만 다른 `.pp` 64px · `.pp .pseg` 테두리 단추 · `.pclr` · `.chg-ai` · `.chg-mg` · `.chg-tbl col.n` 64px 는 남김 · 불러오는 순서 때문에 `.chg-h .chg-tg` · `.chg-fold .chip` 의 2px 여백은 공용 `.chip.sm` 3px 에 짐 - 페이지와 같음) · **나머지 0.25.244**(PG-012 - `.pp`(76px · 색 36 · textarea · .two) · `.pp .pseg` · 옆 패널 탭 `.nx-tabs`(슬라이드 `#right .tabs` · 페이지 · 시트 `#sideTabs` 가 class 로) · 페이지 도구줄 `.ib` · 싣는 순서 nexa-shell.css → nexa-side.css(공용 → 개별) · 시험 shellrest_test)) | api · toast · 상태 칩 · 배너 · 메뉴(openMenu) · 실행 취소 뼈대 · save/scheduleSave · loadDeck/poll/applyVersion · 확대 · 머리 막대·옆 패널 뼈대 | studio.js · sheet.js 의 중복 약 250줄, 인라인 스타일 약 880줄 |
| `nexa-newdoc.js` | "새 문서" 대화 상자 - 슬라이드/시트/페이지 선택 + 종류별 템플릿(추천 순). 홈·세 편집기가 같이 쓴다 | home.html setKind · studio deckCreate · sheetnew.js |
| `nexa-text.js` | **글 편집 엔진**(§5) | 새로 |
| `nexa-format.js`(PG-043·PG-108 - 글자 서식 단추 b01a5cb · 글자색 · 형광 ea0091e) | 글자·문단 서식 막대, 글꼴·색 고르기 | studio.js palette·colorOptions·글꼴 세트, sheet.js 글꼴 |
| `nexa-export.js`(PG-013 - 7ef64d1 · 0.25.136) | 내보내기 메뉴·진행·내려받기 | studio doExport · sheet exportXlsx |
| 기존 공용 | nexa-merge · nexa-live · nexa-requests · wsession · menu · search · lightbox | 그대로(kind 분기만 등록부로) |

### 4-2. 화면(페이지 고유)

`page.html` · `page.js`(편집기) · `page-render.js`(블록 → DOM) · `page-flow.js`(실시간 쪽 나눔 - 10-1). 인쇄용 페이지를 따로 두지 않는다 - 인쇄·서버 Chrome PDF 모두 `page.html`(`?print=1`)이 화면 쪽 나눔 그대로 찍는다(처음 계획한 `page-print.html` 은 만들지 않았다).

### 4-3. 서버

| 모듈 | 내용 |
|---|---|
| `kinds.py`(미룸 - PG-020) | 종류 등록부: 이름 · 편집기 html · 새 문서 만들기 · 형식 검증 · 병합 단위 · 내보내기 · 확장자 · 템플릿 폴더 |
| `page_doc.py` | 새 문서 · 검증 · 정규화 · 스타일 풀기 |
| `export_docx.py` | 표준 라이브러리 zip + XML 직접 작성(document · styles · numbering · header/footer · media) |
| PDF | Word 가 있으면 DOCX → Word COM(`render_docx.ps1`, 매크로·이벤트 끔), 없으면(또는 `?via=chrome`) 서버 Chrome 인쇄로 `page.html?deck=<id>&print=1`(DR-P06) |
| `import_docx.py` | Word 문서 가져오기(DP-P14) - 문단·서식·목록·표·그림·머리말 · 각주 → 앞 글자의 `fn` · 떠 있는 기본 도형·글 상자 → 개체 · 구역 `w:cols` → 단. `--blocks` = 문서를 만들지 않고 블록만 꺼냄(요청 첨부) |
| `deckmerge` · `deckops` · `deckdiff` · `proposals` · `ledger` | `blocks`(id 목록) 병합기·작업·diff 추가 - JS 쪽 nexa-merge 와 같은 사례 파일로 맞춘다 |
| `page_templates/` | 페이지 템플릿(§7) |

## 5. 글 편집 엔진 `nexa-text.js`

- **모델**: 문단 = `runs[]`. 엔진은 DOM 을 진실로 삼지 않는다 - 입력을 가로채 모델을 고치고 DOM 을 다시 그린다.
- **입력**: `contenteditable` 호스트 + `beforeinput` 가로채기(insertText · deleteContent* · insertParagraph · insertFromPaste · formatBold 등). **한글 조합(IME)** 중에는 브라우저가 DOM 을 고치게 두고 `compositionend` 에서 그 문단만 모델로 읽어 들인다.
- **선택**: 모델 좌표 `{block, offset}` ↔ DOM Range 변환. 서식 명령은 선택 범위의 runs 를 쪼개고 합친다.
- **붙여넣기**: HTML → runs 정규화(허용 서식만), 일반 글, 다른 문서의 블록.
- **실행 취소**: 공용 뼈대(문서 스냅숏 + NexaMerge.seal)를 쓰되 입력은 묶는다(단어·시간 단위).
- **쓰임**: 페이지 본문·표 셀·머리말 → 1단계. 슬라이드 글 상자·시트 셀 편집에 넣는 것은 페이지에서 안정된 뒤(2단계, 기존 `**굵게**` 표기와 runs 의 변환기를 둔다).
- **시험**: 모델 연산은 node 단위 시험(사례 파일), 입력·조합은 헤드리스 시나리오(CDP `Input.insertText` · `Input.imeSetComposition`).

## 6. 쪽 나눔

- 1단계(끝): 편집 화면은 이어진 본문에 **쪽 경계선**(근사)과 수동 쪽 나누기.
- 2단계(1차 끝 - PG-102 · 10-1): 편집 화면에서 실시간으로 쪽을 나눈다(줄 단위 분할 · 표 행 분할·머리글 행 반복 · 외톨이 줄 · 각주 자리). 인쇄는 그 결과를 그대로 쓴다(PG-054).

## 7. 템플릿

- `studio/page_templates/<이름>/template.json`(page · styles · 예시 blocks · 미리 보기 정보). 로고·전용 글꼴은 넣지 않는다.
- 기본 세트(DR-P07): 빈 문서 · 보고서 · 기획서/제안서 · 회의록 · 공문/레터 · 매뉴얼 · 이력서 · 논문/리포트 + 학습 자료 3종(2단 해설지 틀 · 문제지 · 어휘 정리).
- 추천 순서: 슬라이드와 같은 점수(만든 작업 공간·미리 보기·비슷함) - `hub.template_rec` 를 종류별로 쓰게 넓힌다.

## 8. 작업 공간·덱

- 작업 공간을 만들 때 첫 문서 종류를 셋 중에서 고른다. 그 뒤 덱 추가는 어느 화면에서든 셋 중 아무 유형(공용 "새 덱" 창 - `NexaNewDoc.open`).
- 이름(사용자 결정 2026-11-29): 문서 하나 = **덱**, 덱의 **유형** = 슬라이드 · 시트 · 페이지. 세 편집기의 ☰ 덱 목록은 같은 메뉴(`NexaNewDoc.menu` - 머리 "덱 N개" · 덱마다 `[★ ]<유형 기호> <제목>[ (N장)]` · 맨 아래 "새 덱…" 하나).
- 내보내기는 덱 단위: 슬라이드 → PPTX/PDF · 시트 → XLSX · 페이지 → DOCX/PDF.
- 완성 전에는 **숨김**(DR-P11)이었고 2026-11-26 **기본 켬**으로 풀었다(DR-P13 · `RELEASED`). 끄기 = 작업 공간 `nexa-slide.json` 의 `"experimental": {"page": false}` 또는 환경 변수 `NEXA_SLIDE_EXPERIMENTAL=-page`.

## 9. 단계(백로그의 묶음)

| 묶음 | 내용 | 끝났다는 기준 |
|---|---|---|
| A0 | 무인 진행 체계(규칙 · 백로그 · 작업판 · 검증 진입점 · 권한) | `verify.py --level quick` 요약 한 화면, 작업판 갱신 |
| A1 | 공용 뼈대 - nexa-shell(js·css) 뽑기 | run_all 통과 · 슬라이드·시트 동작 같음 · PPTX XML 같음 |
| A2 | 종류 등록부 + 새 문서 대화 상자(세 화면·홈) | 어느 화면에서든 슬라이드·시트 추가, 페이지는 숨김(→ DR-P13 · 3ace57c 로 기본 켬) |
| B1 | nexa-text 엔진(모델 연산 → 입력 → 조합 → 붙여넣기) | 단위 시험 + 한글 조합 시나리오 |
| B2 | 페이지 편집기 뼈대(page.html·js·render, 문단·글자 서식, 스타일) | 만들기 → 편집 → 저장 → 다시 열기 |
| B3 | 목록 · 표 · 그림 · 쪽 설정 · 머리말/꼬리말/쪽 번호 · 쪽 경계 | 시나리오 |
| C1 | DOCX 내보내기 + PDF(Word/Chrome) + 동일성 시험 | Word 에서 열림(COM 검증) · 구조 비교 |
| C2 | 템플릿 11종 + 추천 | 홈·새 문서에서 고르기 |
| C3 | 병합·작업·diff·원장·제안·AI 요청(세션 규약) | 두 창 시나리오 · collab_sim 페이지 덱 |
| D | 1단계 마감 - 숨김 해제 판단(사용자) · 문서 | 보고 |
| E… | 2단계(실시간 쪽 나눔 · 구역/다단 · 개체 · 윗주 · 각주 · 가져오기 · 해설지 재현) | 예시 PDF 와 나란히 비교 |

## 10. 2단계 - 구현된 방식 (2026-11-26 메모를 2026-11-27 코드대로 고침)

공통 전제: 본문은 **한 호스트의 평평한 블록 목록**(nexa-text 가 `#ed` 의 자식으로 블록을 그린다)이고, 2단계의 쪽 나눔 · 다단 · 개체 · 각주 · 인쇄는 **이 구조를 바꾸지 않는다**. 처음 메모(쪽 요소 `.pg-sheet` 안에 블록을 옮겨 넣고 한 문단을 `data-part` 두 요소로 쪼개기)는 쓰지 않았다 - 글 편집 엔진(위치 계산·한글 조합·선택)과 병합·변경 기록이 "블록 하나 = DOM 하나"를 전제로 하기 때문이다. 표 칸은 칸마다 따로 붙인 편집기(편집기 안의 편집기 - `mine()` 이 가린다).

### 10-1. 실시간 쪽 나눔 = 빈 자리 끼우기 (PG-102 · `page-flow.js`)
- 모델·DOM 은 그대로 두고 쪽 경계에 **글이 없는 빈 자리**만 끼운다. 빈 자리에는 글자가 없어 nexa-text 의 글자 수 위치·조합·선택이 그대로 돈다.
  - 블록째 다음 쪽으로(`push`) = 그 블록의 위 여백(`margin-top`)을 늘린다. 쪽 머리로 민 블록에는 `.pg-pushed`.
  - 문단 가운데 줄 사이(`split`) = 그 줄 앞에 `span.pg-gap`(글 없는 너비 100% inline-block)을 끼운다. 줄 경계는 `Range.getClientRects()`.
  - 표의 행 사이(`row`) = 빈 행 `tr.pg-gaprow` 를 끼우고, 머리글 행이 있으면 그 사본 `tr.pg-headrep` 를 다음 쪽 머리에 되풀이(사본은 `data-id` 없음 · 편집 불가). 합친 칸이 걸친 행·머리글 바로 아래는 나누지 않는다.
- 계산은 순수 함수 `NexaPageFlow.plan(items, H, G, linesOf, opt)` → `{breaks, notes}`(시험 `page_flow_check.js`), 화면 붙이기는 `NexaPageFlow.create(opts)` → `{schedule, run, clear, pages}`. 좌표는 빈 자리를 뺀 자연 위치, 외톨이 줄 규칙 포함.
- 종이는 `#paper` 뒤에 쪽 수만큼 `.pg-sheet` 를 그리고(덮개 = 여백 가림 · 쪽 틈 · 쪽마다 머리말·꼬리말·쪽 번호 `.pg-hf`), 본문은 그 위의 `#ed` 하나다.
- 다시 재기: 바뀔 때 `schedule()` 이 16ms 뒤 **전체**를 다시 잰다(바뀐 쪽부터만 · 가상 스크롤은 하지 않음 - 측정으로 닫음 DP-P74: 문단 1000 + 표 5 + 각주 20(64쪽)에서도 글자 하나의 쪽 나눔 7ms · 키 → 다음 프레임 약 17ms · 다시 볼 조건 = 글자 입력 flow 중앙값 16ms 초과 문서 또는 체감 보고). 본문 너비가 바뀌면(쪽 설정·글꼴) 빈 자리를 걷고 다시 잰다.

### 10-2. 구역·다단 = 단 너비로 좁힌 한 줄기 + 음수 밀기 (PG-101 1차 · DP-P16)
- 형식: 문서 `page.columns {count, gap, line}`, 구역 나누기 `{type: "break", kind: "section", columns}` 뒤부터 그 단 수, 단 나누기 `{type: "break", kind: "column"}`(3절). 단 너비 `widths`(DP-P30 - DP-P07 의 "너비가 다른 2단은 배치용 표"를 갈음): page-flow `colGeom(cw, c)` 가 단마다 너비 ws · 왼쪽 xs(같은 너비면 예전 식), 블록은 놓인 단의 너비로 좁히고(`_pgWc`) 그 너비에서 높이를 다시 재며(`it.hs(c)` · 너비가 바뀌면 최대 6번), 구분선은 `regions[].xs`. 너비가 다른 구역의 **글 문단은 uPara 로 나눈다**(f68a81c · 0.25.80 - `it.seg(off, c)` → `{lines: [{top, bottom, fn}](조각 위 끝 기준), offs: [줄 머리 글자 위치], h}` 를 단마다 그 너비로 다시 잼 · 화면 `segOf` 가 문단 사본을 그 단 너비로 잠깐 붙여 잼 · 낸 것 `{type: "colsplit", off, ucol, dcol, dy, page}` · 꼬리 조각 `.pg-colpart` = display block · 그 단의 글 너비 · text-indent 0 · left = xs[ucol] - xs[머리 단] · 문단 뒤에 `it.padB`). **표(colrow)와 바탕색 · 테두리 · 윗주 · 그림 · 옆으로 흐름 · 한 줄 문단은 여전히 통째로 다음 단으로**. DOCX = `w:cols w:equalWidth="0"` + `w:col w:w w:space`(같은 너비면 전과 같은 출력), 가져오기는 가장 좁은 단 = 1 · 소수 둘째 자리 · 15% 보다 좁으면 경고 후 같은 너비. 구역마다 다른 쪽 설정은 없다.
- **단 사이 구분선**(d18a296): 단 설정의 `line: true`(문서·구역 나누기 같은 모양 · 저장 검사는 bool 만). 쪽 나눔이 구역마다 쪽별로 글이 놓인 세로 범위(`regions[].spans`)를 내고, page.js `drawColLines` 가 덮개 층(`#covers`)에 `div.pg-colline`(단 사이 간격의 가운데 · 그 쪽에서 구역이 차지한 높이)을 그린다 - 인쇄의 쪽 사본이 덮개 층을 복제하므로 인쇄에도 그대로 나온다. 구역 나누기 블록에는 `data-line="1"`. DOCX 는 `w:cols … w:sep="1"`(1단 구역은 `w:cols` 를 쓰지 않는다), 가져오기는 `w:sep` → `line`.
- 화면: 다단 구역의 블록마다 너비를 단 너비 `(본문 너비 - (n-1)·gap) / n` 로 좁혀 **한 줄기로** 쌓고, 다음 단에 놓일 블록은 위 여백을 음수로 줘서(앞 블록의 아래 여백만큼 빼서) 그 단의 위로 끌어올린 뒤 `position: relative; left = 단 번호 × (단 너비 + gap)` 로 옆으로 옮긴다(`plan` 의 `type: "col"`). 블록이 단을 넘치면 다음 단(마지막 단이면 다음 쪽 첫 단)으로 - 1차에서는 통째로 넘겼고, 지금은 글 문단은 줄부터 · 표는 행부터 나눈다(아래 "문단 나눔" · "표는 행 단위로").
- **빈 자리 클릭**(PG-101 · 0.25.230): 다단 구역에서 블록 밖(단 사이 틈 · 옆 여백 · 문단 사이)을 누르면 page.js `gapPick` 이 보이는 조각(블록 · 나뉜 문단의 머리/꼬리 조각 · 옮긴 표 행 - 나누기 블록은 빼고)과 단 자리를 모아 순수 함수 `NexaPageFlow.pickNear` 로 고른다: 누른 x 의 단(틈은 가운데로 나눠 가까운 쪽 · 왼쪽 여백 = 첫 단 · 오른쪽 여백 = 마지막 단) · 같은 구역 · 같은 쪽에서 세로로 가장 가까운 줄 - 왼쪽 단이면 줄 끝 · 오른쪽 단이면 줄 처음. 1단 구역은 예전 규칙. 고른 조각이 표 · 그림이면 손대지 않는다(브라우저 기본 - 커서가 블록 밖 `#ed` 에 남는다). 시험 page_flow_check · gap101.
- DOCX: 구역마다 `w:sectPr` + `w:cols w:num w:space`(둘째 구역부터 `w:type continuous`, 머리말·꼬리말 참조는 첫 구역에만). 가져오기는 `w:cols` → `page.columns` / 구역 나누기 블록.
- 브라우저 인쇄·"PDF(화면 그대로)"(PG-110 · DP-P23): **모든 문서가 쪽 사본 방식**(2889d3f · DP-P24 - 처음에는 다단 구역이 있는 문서만이었다 d8fadfd) - 인쇄에 들어갈 때(`enterPrint`) `printSheets()` 가 `#paper` 를 쪽 수만큼 복제해 `#printPages` 아래 `.pg-printpage`(쪽 너비 × 쪽 높이 · `overflow: hidden` · `break-after: page`)에 넣고 위 여백을 음수로 줘 그 쪽 구간만 보이게 한다(`body.print-sheets` · `@page { margin: 0 }` - 끝나면 되돌림). 사본에서는 종이 장·손잡이·편집 속성·선택 표시를 뗀다. 쪽 사본은 문서 전체가 아니라 **그 쪽에 보이는 것만** 담는다(ad223b2): 종이를 한 번 통째로 복제해(본) 자리를 잰 뒤, 쪽마다 `#ed` 는 그 쪽과 세로로 겹치는 블록의 처음~마지막만(앞 블록들 대신 높이를 맞춘 `div.pg-printskip` 하나) · 다른 층(덮개 · 각주 · 개체)은 절대 배치된 자식을 쪽으로 거른다 - 본은 재고 나서 지운다. 화면의 덮개(머리말·꼬리말·쪽 번호)·개체 층·쪽 아래 각주가 그대로 찍힌다. **예전 방식**(빈 자리·밀린 블록 앞에서 `break-before: page` · 머리말·쪽 번호는 `@page` 여백 상자 · 도형은 매인 문단 안으로 · 각주는 문서 끝 `.pg-endnotes`)은 `printSheets()` 가 예외를 던질 때만 타는 대비 길로 남아 있다(`body:not(.print-sheets)` 규칙). 인쇄에서 쪽을 넘기는 블록은 쪽 나누기뿐이다(단·구역 나누기는 넘기지 않는다 - 234c7f3). 인쇄가 끝났는데 아직 인쇄 매체면(`afterprint` 가 매체 복귀보다 먼저) 화면 매체로 돌아올 때까지 쪽 나눔을 쉰다(`S.printBack` - 예약된 계산 포함) - 돌아온 뒤 한 번 다시 잰다(9f814eb · 9d99af9). Word 로 내보낸 문서·Word 변환 PDF 는 구역·단으로 맞다.

- **문단 나눔(PG-101 2차 · DP-P22 - 방식 D "꼬리를 보이는 곳만 옮긴다")**: 단에 다 안 들어가는 글 문단은 넘치는 줄부터 다음 단(마지막 단이면 다음 쪽 첫 단)으로 잇는다. 문단 요소는 하나 그대로 두고, 꼬리 줄을 `span.pg-colpart`(`position: relative` · `left` = 단 차 × 단 걸음 · `top` = 세로 이동)로 감싸 **보이는 곳만** 옮긴다(`plan` 의 `type: "colsplit"` · `at` = 꼬리가 시작하는 글자 위치) - 글자 수·위치 계산·한글 조합·선택은 그대로이고, 뒤 블록이 그 이동을 위 여백으로 받는다. 꼬리 자리는 1단의 줄 나눔과 같은 기준(앞 줄 아래 끝과 이 줄 위 끝의 가운데를 단 머리에 - 글자 상자의 위 끝을 맞추면 줄 간격의 반만큼 본문 밖으로 나가 150% 에서 걸친다). 외톨이 줄 규칙은 1단과 같다. 조합 중에는 다시 나누지 않고 끝난 뒤 나눈다. 글이 줄거나 단을 끄면 조각을 걷는다. 저장 문서·DOCX 에는 흔적이 없다.
  - 나누지 않는 것(통째로 다음 단): 바탕색/테두리 · 윗주 · 그림/개체가 든 문단(같은 너비 · 너비가 다른 단 모두). 너비가 다른 단의 표는 **놓인 단이 가장 좁은 단일 때만** 행 단위로 나눈다(0.25.232 · DP-P131 - `uTable` · `rowsAt`: 너비별 행 높이를 끼워 둔 빈 행 · 머리글 사본 · 행 옮김을 걷은 사본으로 재고 · 조각마다 놓인 단의 x 차이(ucol)로 옮겨 그림 · 표 너비 = 그 단). 넓은 단에서 넘치면 예전 통째 길 그대로(단 가운데 = 표째 다음 단 · 단 머리 = 그 단에 통째). 수렴 판정은 차례를 보지 않는다(`NexaPageFlow.sameBreaks` · DP-P132).
  - 표는 행 단위로 나눈다(217e600 - `plan` 의 `type: "colrow"`): 넘치는 행부터를 `tr.pg-colrow`(`position: relative` · `left` = 단 차 × 단 걸음 · `top` = 세로 이동)로 보이는 곳만 옮기고, 조각의 첫 행(`tr.pg-colfirst`)에 윗선을 준다. 다단 구역의 표는 늘 `.pg-coltable`(칸마다 제 선 - `border-collapse: separate`. 겹친 선은 옮긴 행을 따라가지 않는다). 세로로 합친 칸(rowspan)은 묶음째 넘긴다. 머리글 행(`tr.head` - 맨 위에 이어진 것)은 조각마다 되풀이한다(77c644d): 사본 = `tr.pg-headrep.pg-colrow`(data-id·편집 속성 없음 · 조각과 같은 자리) - 표 안에 실제로 끼우는 행이라 그 높이만큼 그 단에 행이 덜 들어간다. 사본은 만들 때 원본 내용과 몇 번째 머리글 행인지를 적어 두고, 쪽 나눔이 끝날 때 원본과 달라진 사본의 내용만 새로 채운다(ab122e7 `syncHeads` - 행 높이가 그대로인 편집은 쪽 나눔이 "바뀐 것 없음"으로 끝나 사본이 옛 글로 남던 것 · 1단 쪽 넘김의 사본도 같은 길).
- **구역 끝 단 균형**(0bc87c3): 다단 구역이 구역 나누기로 끝나면 그 구역의 마지막 쪽에서 단 높이를 고르게 한다. 쪽 나눔 계산(`plan`)을 한 번 더 감싸, 그 쪽에서 단이 쓸 수 있는 높이를 이분 탐색한다(구역이 같은 쪽에서 끝나고 쪽 수가 늘지 않는 가장 낮은 높이) - 화면 쪽 새 종류는 없다(밀기 · 문단 조각 · 표 조각 · 놓인 단 그대로, page.js 는 `balance: true` 만). 문서 끝에서 끝나는 구역 · 쪽/단 나누기가 든 구역은 균형을 잡지 않는다. 구역 나누기 블록 자체는 늘 한 단(본문 너비)으로 놓는다(75e825e - 전에는 앞 구역의 단 너비라 표시 줄이 마지막 단 너비로만 보였다) - 그래서 다단 → 다단(2단 → 3단)에서도 앞 구역이 그 블록에서 끝나 균형이 걸린다.
  - 각주가 달린 문단도 나눈다(1974d97): 줄마다 그 줄의 각주 높이를 그 쪽의 각주 자리로 잡는다(1단의 줄 나눔과 같은 규칙) · 꼬리가 다음 쪽으로 가면 꼬리 줄의 각주도 다음 쪽 아래 · 나뉜 글 조각의 각주 번호는 뒤 조각에만(`data-fn` 을 `data-fn-hold` 로 잠시 옮김 - 걷으면 되돌림).
  - 시험의 겹침 판정은 "보이는 자리"로: 나뉜 문단의 실제 상자는 한 단에 길게 남으므로 `.pg-colpart` 가 든 문단은 글 줄 사각형으로 본다(나뉘지 않은 문단은 상자 그대로).

### 10-3. 개체 = 본문 문단에 매기 (PG-103 1차 · DP-P15)
- 형식은 3절 `objects`(`type: "shape"` · 9모양 · `anchor` = 본문 문단 id · `rel: "page" | "para"` · x·y·w·h mm · `z: "front" | "behind"` · 안의 글 `blocks`). 처음 메모의 `anchor: "page:<n>"`(쪽 번호 고정)은 쓰지 않는다 - 내보낸 DOCX 에서 줄 나눔이 달라져도 개체가 그 문단을 따라가게.
- 화면: 쪽 위의 층(`#objs`, 글 뒤는 `#objsBack`)에 절대 위치로 그린다. 자리 = 매인 문단이 놓인 쪽의 왼쪽 위(`rel page`) 또는 그 문단의 왼쪽 위(`rel para`)에서 잰 mm. 끌기·크기·메뉴(채움·선·글 뒤로·다른 문단에 다시 매기)는 page.js 안에 있다(슬라이드 편집기와 공용화는 PG-109). 매인 문단이 지워지면 남은 문단에 다시 맨다.
- 둘러싸기(`wrap`)는 아직 없다 - 개체는 글 위에 겹친다. 그림 개체도 아직 없다(그림은 본문 블록 `type: "image"`). → 그 뒤 생김(PG-103): 떠 있는 그림 개체(`type "image"` · d1dc664) · 위아래 둘러싸기(`wrap "topbottom"` · DP-P25) · 옆으로 흐름(`wrap "square"` · DP-P26 · 2cf1c00).
- DOCX: `wp:anchor`(positionH/V relativeFrom page|paragraph, EMU · `behindDoc` = z behind) + `wps:wsp`(도형·글 상자 · 회전 `a:xfrm rot` = 도 × 60000 · 모서리 `roundRect` + `adj` = 반지름 / 짧은 변 × 100000(최대 50000) · 그림자 `a:ln` 뒤 `a:effectLst/a:outerShdw`). 가져오기(`import_docx.py`)는 떠 있는 기본 도형·글 상자를 개체로(자리·크기·모양·선·채움·안의 글·글 뒤 - 모르는 모양·묶음·그림은 개체로 만들지 않고, 글 상자의 글은 문단으로 남긴다 - DP-P14).
- 예시 해설지의 타원·괄호·끊어 읽기 사선·단어를 잇는 화살표는 **글 범위에 붙어야** 줄이 바뀌어도 따라간다. Word 에는 그런 기능이 없다(도형은 문단에 매일 뿐). 지금: 문단에 맨 도형을 손으로 놓기. 글 범위 표시(`mark`)로 그리고 DOCX 로는 그 순간의 위치에 도형으로 굳혀 내보내기는 Word 호환을 벗어나므로 사용자 결정(D-P04).

### 10-3a. 각주 = 글 조각의 `fn` (PG-105 1차)
- 형식: run 의 `fn`(각주 글). 번호는 문서 순서(머리글 사본 행 안의 것은 세지 않음), 화면은 조각 뒤 위 첨자 번호(`[data-fn]::after`).
- 쪽 나눔: 블록·줄·행마다 달린 각주 높이 합(`fn`)을 재서(`noteH` - 본문 너비로 그려 잼, 글·자릿수로 기억) 그 참조가 놓인 쪽의 아래에 자리를 내주고 본문은 그만큼 덜 들어간다(구분선 높이 `noteSep` 포함). 한 줄도 안 들어가면 한 줄은 둔다.
- DOCX: `w:footnoteReference` + `word/footnotes.xml`. 가져오기는 각주를 그 앞 글자의 `fn` 으로.
- **미주**(251d315 · PG-105 · DP-P28) = 글 조각 서식 `en`(fn 과 같은 규칙 - 1~2000자) + 본문 맨 끝의 묶음 블록 `{id: "endnotes", type: "endnotes"}` 하나(미주가 있으면 자동 · 없으면 빠짐 - page.js `syncEndnotes`(afterChange 첫머리) · page_doc `normalize` 가 같은 규칙). 번호 = 소문자 로마(i, ii …) · 문서 차례(본문 문단 · 표의 행·칸) · 각주와 따로 · 한 글자에 둘 다면 표시 "1,i". 화면 = `table.pg-endnotes`(61656c8 - tbody > `tr.head.pg-en-head`(td colspan 2 · .pg-en-rule 구분선 + .pg-en-title "미주") + `tr.pg-en-item[data-k]`(td.pg-en-no · td.pg-en-text) · 칸 선 없음 · 행을 누르면 prompt 로 고침 · 비우면 뗌 · tableEl 을 거치지 않아 표 속성 · 열 경계 · 칸 범위 리스너 없음) - 쪽 나눔은 표의 행 단위 규칙(gaprow · 머리글 행 되풀이 headrep) · 다단이면 pg-coltable 로 행이 단을 따라 흐름, 쪽 나눔 page-flow `enHold`(나뉜 조각의 번호 한 번). DOCX = `w:endnoteReference` · `word/endnotes.xml` · settings `endnotePr`(docEnd · lowerRoman), 머리말 · 글 상자 안은 `[미주: …]` 글, 가져오기 `__en` → `en`. 예전 인쇄 경로의 문서 끝 각주 목록은 class `pg-printnotes`(이름이 겹치지 않게). (전 한계 '묶음은 쪽 사이에서 나뉘지 않는다'는 표로 그려 풀림 - 0.25.78.)

### 10-3b. 인쇄 = 화면 쪽 나눔 그대로 (PG-054)
> 2026-11-29(0.25.56)부터 인쇄는 모든 문서에서 **쪽 사본 방식**이다(10-2 의 "브라우저 인쇄" 줄 · DP-P23 · DP-P24). 아래는 **예전 방식** - 쪽 사본을 만들다 오류가 날 때만 타는 대비 길로 남아 있다(개체를 문단 안으로 · 각주를 문서 끝으로 · 빈 자리를 강제 쪽 나눔으로).
- `beforeprint`(또는 `?print=1`)에 인쇄 상태로 들어간다: 쪽 나눔을 한 번 더 재고(이미 인쇄 매체면 다시 재지 않음 - 4075c35), 개체를 매인 문단 안으로 옮겨 붙이고, 각주는 문서 끝 목록(`.pg-endnotes`)으로 모은다. `afterprint` 에 원래대로.
- 인쇄 매체(`page.html` 의 `@media print`): 빈 자리는 **높이 0 + `break-before: page`**(`.pg-gap` · `tr.pg-gaprow` · `#ed > .pg-pushed` 의 위 여백 0) - 화면에서 끼운 자리가 그대로 강제 쪽 나눔이 된다. 쪽 나누기 블록 `.pg-break` 는 `break-after: page`. 머리말·꼬리말·쪽 번호는 `@page` 여백 상자(`#pg-print` 스타일), 확대는 1.
- 서버 Chrome PDF 는 `page.html?deck=<id>&print=1`(글꼴이 뜬 뒤, 최대 3초 기다림). ~~한계: 다단 구역(10-2) · 쪽 아래 각주(브라우저 인쇄에서는 문서 끝) - PG-110.~~ → PG-110 으로 풀림(2026-11-29 - 모든 문서를 쪽 사본 방식으로 · d8fadfd · 2889d3f · DP-P23 · DP-P24 · 위의 문서 끝 각주는 예전 방식 - 대비 길).

### 10-4. 단어 아래 주석 (D-P01)
- 후보: ① 윗주를 "아래"에도(run 의 `gloss`) - 화면은 `::after`, DOCX 는 대응 기능이 없어 **조합 문자 배치(EQ 필드 `\\o`/`\\s`)나 표(단어마다 칸 2줄)**로 근사 ② 줄 사이에 주석 줄을 따로 두고 탭으로 맞춤(글이 바뀌면 어긋난다) ③ 낱말 표(배치용 표 한 행에 단어 칸, 아래 행에 뜻). Word 에서 정확히 나가는 것은 ③뿐이다. 사용자 결정이 필요하다.

### 10-5. 공용화 나머지 (PG-109 · PG-108)

**공용 컴포넌트 - 누가 쓰는지**(2026-11-27, 각 화면 html 의 `<script>` 기준 · ● = 쓴다):

| 파일 | 하는 일 | 슬라이드(index.html) | 시트(sheet.html) | 페이지(page.html) |
|---|---|---|---|---|
| `nexa-shell.js` | 화면 도우미 - api · 토스트 · 상태 · 배너 · 메뉴(PG-010) · 한 줄 도구줄의 넘친 단추를 ⋯ 창으로 `overflowBar(#tools)`(PG-128 · 0.25.90) · 엔진·설정 변경 안내 `engineNotice({dirty, save, onChange?, config?})` → `{check(v), shown()}`(7971fce - 띠 #engNotice · 저장된 뒤에만 새로 고침 · DP-P34) | ● | ● | ● |
| `nexa-kinds.js` | 문서 종류 등록부(슬라이드·시트·페이지 - 서버 kinds 와 같은 이름) | ● | ● | ● |
| `nexa-newdoc.js` | 새 덱 창(세 유형 템플릿 + 파일 가져오기 · 가져오기 경고 → [열기]) · ☰ 덱 목록 메뉴 `menu()`(4057c30 - 세 편집기 같은 항목) | ● | ● | ● |
| `nexa-text.js` | 글 편집 엔진(runs 모델·입력·한글 조합·선택) - 페이지 본문·표 칸·머리말, 슬라이드 글·도형 글·표 칸(PG-108) | ● | - | ● |
| `nexa-color.js` | 공용 색 고르기 창 `NexaColor.open(anchor, {value, groups, color, presets, allowNone, noneLabel, custom, onPick, onClose})` · `close()` · `dismiss()`(공용 closeMenu - 예약은 남김) · `busy()` · `STD`(표준 색 16) - 창 `.menu.nx-color`(견본 `[data-nc]`=`[data-c]` · 테마 묶음 `.nx-pal.pal`). 누름이 끝난 뒤(다음 틱) 뜬다(화면의 '밖을 누르면 닫기'에 지워지지 않게 - ea0091e · 81b9040 · 9a026d3 · DP-P35) | ● | ● | ● |
| `nexa-format.js` | 글자 서식 단추 `[data-mark]`(NexaFormat.html/bind/sync) - 페이지 서식 막대 `#fmtMarks` · 슬라이드 편집 중 서식 줄 `#ftb`(PG-043) · 시트 도구줄 굵게 · 기울임 · 밑줄 · 취소선(9db3624 · 0.25.136 - editor 는 `{toggle}` 만 · `html` 의 `attr` · `title` 옵션 · 마우스는 mousedown, 키보드 · 스크립트 click() 은 detail 0 으로) | ● | ● | ● |
| `nexa-zoom.js` | 확대·축소 조작 공용 `NexaZoom.bind` · `step(z, dir)`(PG-013 · 7e4de45 · 0.25.137) - Ctrl+휠 1.1배(마우스 자리 기준) · Ctrl+= − 0 1 · 한 걸음 1.15배. 시트는 휠만(키 = 행·열 단축키) | ● | ● | ● |
| `nexa-dialog.js` | 확인·입력 대화 상자 `NexaDialog.confirm · prompt · open · busy`(PG-012 · 05b5e67 · f5c75d4 · 341b7b7 · 0.25.137) - `.nx-dlg-back`(z 400) > `.nx-dlg` · 입력 `.nx-dlg-in` · 단추 `[data-nx=ok\|cancel]` · Enter 확인(초점이 [취소]면 취소) · `danger: true` 면 처음 초점 [취소](9cf5f74 · e23c785 - 덱 · 탭 삭제 · 도구 빼기 · 사용자 삭제 · 세션 중지 · 엔진 배포) · Esc · 막 누름 = 취소 · Tab 가두기 · 키는 window 캡처(화면 단축키보다 먼저) · 자동화가 바꿔 둔 confirm·prompt 는 그대로 부름(i18n 감싼 함수는 표식 `__nxNative`) | ● | ● | ● |
| `nexa-keys.js` | 단축키 도움말 공용 `NexaKeys.set(rows, {typing, off})` · `show · close · isOpen · ready` · `ROW`(저장 · 요청 · 확대 · 도움말 공용 줄) - F1(capture · 편집 중에도) · ?(글 칸 밖) · ☰ [단축키]. 창 `#help` 는 초점을 가져가지 않고 떠 있는 동안 키를 capture 에서 막는다(df9a7dc · d9399ba · 0.25.143) | ● | ● | ● |
| `search.js` | 찾기 공용 `NexaSearch` - `matcher(q, o)`(퍼지 · 목록 찾기 - 슬라이드 찾기 · 요청 기록) · **`exact(q, {caseSens, word, regex})`** → `{empty, error, spans(str), replace(str, rep)}`(글자 그대로 · 바꿀 글도 글자 그대로 · 빈 일치 건너뜀 · ab = `\p{L}\p{N}_` 경계) · `toggles(host, key, onChange)` 옵션 단추 Aa · ab · .*(localStorage `nexa-search-<key>`) - 08c38fd 페이지 찾기 · 5324507 시트 찾기 · 슬라이드 바꾸기(0.25.139) | ● | ● | ● |
| `nexa-requests.js` | 요청 관리(요청 만들기·목록·상태) | ● | ● | ● |
| `nexa-reqpanel.js` | AI 요청 패널 배선(NexaReqPanel.mount - 세션 표시·요청 모듈·보내기·목록·이벤트·판 따라가기, 화면별 차이는 어댑터) - 98c19d1 페이지 · 9251708 시트. 슬라이드는 초안·메모 흐름이 달라 묶지 않음 · **2단계**(0.25.138): 슬라이드 쓰기 길도 `RQ.add` · `RQ.post`(48f784f) · 페이지 요청이 걸린 문단 `#ed > [data-req=draft|open|working]` 왼쪽 띠(7153f2a · 인쇄에서 숨김) · 요청 탭 다시 그릴 때 입력 칸 초점·커서 되살림(51173d1) · **요청 방식은 세 화면 같게**(e4a491a · 0.25.137 - Enter = 모아 두기 · Ctrl+Enter = 바로 보내기 · 모아 둔 막대 `#reqDrafts` · 슬라이드도 같은 id `#reqHold` · `#reqSend` · `#reqDraftSend`(1be32e0 · 0.25.140 - 옛 `#reqAdd` · `#reqNow` 없음) · 아래 막대 `#markSend` 는 그대로 · **모아 둔 요청 막대**도 같은 모양(091a845 · 0.25.141 - 입력 칸 아래 `#reqDrafts` = `#reqDraftMsg` + `#reqDraftSend` + `#reqDraftDrop`(위험 확인 뒤 모두 지움). 슬라이드는 요청 탭을 통째로 다시 그리므로 초안이 없으면 요소가 없고, 시트 · 페이지는 `hidden`) · 아래 막대 `#markDiscard` 는 덱 전체를 지우게 될 때만 위험 확인(1caa758 · DP-P56) - 공용 패널로 옮기기는 2단계) | - | ● | ● |
| `nexa-side.js` · `nexa-side.css` | 옆 패널 공통(NexaSide.mount - 탭 전환·기억 · 기록 · 변경: 원장 묶음·확인함·최근 N개·표시 끄기·출처 필터·직전으로·항목→블록 · 화면별 차이는 어댑터) - 9724444 페이지 · 7cb7883 시트(sheetside.js 에는 셀·그림 속성 · 격자 점선 · AI 초록 표시만) · 7756bfb 슬라이드(기록·변경 - ownTabs·keys·heading·say·groupExtra·itemHead·recentRow·reset 선택 항목) · **크기 띠 `NexaSide.resizer`**(f73f5a0 · 0.25.136 - axis x/y · dir · min · max(숫자 = min(max, 화면×ratio) · 함수) · measure · pointer+mouse) · **공용 컴포넌트로 넓힘**(PG-190 · c4afd0d · 0.25.237 - 끌기(포인터 캡처) · 두 번 누름 = 처음 폭 · 키(손잡이 초점 ← → / ↑ ↓ 8 · Shift 32 · Home/End - window 캡처라 개체 키보다 먼저) · role=separator · aria-valuenow/min/max · 가로 패널끼리 가운데 최소 360 · 창이 줄면 보이는 폭만(기억 그대로) · oldKeys · narrow · onResize(w, {live, by}) · 순수 계산 `paneMath` · 다른 곳을 누르면 손잡이가 초점을 놓음 · 숨은 손잡이는 키를 안 받음 · 겉모습 `nexa-shell.css .nx-split` · 시험 paneresize · paneresize_test) · **손잡이 자리 규칙**(0.25.242 · 5031d8f - 워드 기준 [목록 | 스크롤바][손잡이][편집 영역] · 오른쪽은 거울상 · 패널 `.nx-pane` = 스크롤하지 않는 바깥 상자(스크롤은 안쪽 목록 - 슬라이드 · 페이지 `#railScroll` · 오른쪽 패널 탭 내용) · `.nx-pane-r/-l` 이 `--nx-split-w`(6px)만큼 여백으로 자리를 비움 · `placeSplit`(`paneMath.edge`)이 손잡이를 패널 직접 자식 + `.nx-split-x` 로 · 패널이 스스로 스크롤하면 경고 · 화면별 자리 CSS 없음 · 시험 splitplace_test) = 시트 · 페이지 #sideSplit(240 ~ min(720, 절반)) · 슬라이드 #railSplit(120 ~ min(480, 폭×0.35)) · #rightSplit(240 ~ min(720, 절반)) · #bottomSplit(72 ~ max(132, 높이×0.55)) | ● | ● | ● |
| 머리줄 순서 | **세 화면 같은 기준 순서**(bundle67 · 71b6a85 = 1단계): ☰ 앱 메뉴 → 덱 탭 줄 → 제목 → 빈칸 → 상태 → (시트 테마 · 글꼴 칩) → 세션 → 화면 고유 → 내보내기 → ⋯ → 패널 - 빈칸(.sp)은 제목 바로 뒤(덱 탭 줄이 넓게) · 제목 폭: 페이지 `flex 0 100 220px`(min 90 - 좁으면 제목이 먼저 줄어듦) · 시트 h1 `max-width 18vw` · 슬라이드는 로고 · 앱 이름이 탭 앞. **남은 차이(2단계 후보)**: 시트 테마 · 글꼴 칩(늘 보임) · 시트 ↶ ↷ 가 머리줄에 · 세션 칩 글(슬라이드 '세션 확인 중' · 시트 '세션 연결 없음 ▾' · 페이지 '세션') · id 이름(#btnExport/#exportBtn · #rightBtn/#sideBtn · #btnDecks/#deckList) · 슬라이드 앱 메뉴만 '표시 언어' 절 · 페이지 1024px 은 ☰ 추가로 탭 줄이 12px 좁아짐 · 페이지 제목은 탭이 넘치면 늘 최소 90px | ● (☰ 새로 · 0.25.130) | ● ('← 편집기' 뺌) | ● (기준) |
| `nexa-decktabs.js` | 덱 탭 막대(NexaDeckTabs.mount - ☰ · 덱 탭(유형 기호 + 제목 · ★ · on) · ＋ · 오른쪽 클릭 제목·복제·시작 덱·삭제·새 덱… · 넘치면 ‹ › · onVersion 으로 다른 창의 덱 변화 따라가기) - 161e72c · **끌기 · 세로 휠 좌우 이동 = 공용 기본 동작**(bundle66 · c6e08a9 - 옵션은 `drag: false` · `wheel: false` 로 끄기만 · 탭 글 · 안내 문구도 공용 기본 - DP-P52) | ● (공용 기본 · 0.25.129) | ● | ● |
| `wsession.js` | 세션 칩·웹 AI 세션 | ● | ● | ● |
| `nexa-merge.js` | 3-way 병합(서버 deckmerge.py 와 같은 규칙) | ● | ● | ● |
| `nexa-live.js` | 실시간 동시 편집 2단계 - 페이지는 ae76948(밖의 저장 즉시 반영 · "함께 N" 칩 · 문단 왼쪽 색 띠 · 지워진 문서는 `NexaLive.stop()`) | ● | ● | ● |
| `nexa-doc.js` | 문서 저장 상태기계(저장·예약 저장·병합 저장·409 · 다시 읽기 직전 판 확인 `stillChanged` - DR-P14 · PG-109) - f21af7c 페이지 · c7ff9fb 시트 · 06e2da5 슬라이드 · **문서 읽기 `read` · `accept`**(91f4b53 · 0.25.136 - 401 = 로그인 화면 · 읽기 실패 = 상태 '읽기 실패' + 알림(새로 열 때만) · 다른 종류 = location.replace · 다시 읽기는 ?gone=ok · accept = 다시 읽는 사이 고쳤으면 버림, 받으면 기록 봉인 / 새로 열기는 기록 비움) | ● | ● | ● |
| `nexa-export.js` | 내보내기 한 번의 흐름(`NexaExport.create({button, link, api, base, toast, id, title, before}).run({query, busy, ext, done, fail, onStatus})` · `fileName` - PG-013 · 7ef64d1 · 00a1d1e · 0.25.136): 도는 동안 단추 끔 + `.spin` · 두 번 누름은 무시 · before false 면 그만 · onStatus true 면 화면이 처리 · 바로 받기 + ⬇ 링크(한 글자 · 풍선말 '다시 받기: 이름' · flex none) · 실패 '<fail>: <error> <log>'. 메뉴 항목 · 서버 질의는 화면 고유 | ● | ● | ● |
| `nexa-doc.js` 의 `follower` | 밖의 변경 따라가기(판 폴링 · 실시간 연결 겸용 · 처리 중 온 판은 마지막 하나 · 지워진 문서 = 판 없음/"0"/목록에 없음 · 고치는 중이면 저장, 아니면 `stillChanged` 뒤 다시 읽기 - DR-P14 · PG-109) - 8e2fd68 슬라이드·시트 · 5eb8732 페이지(고유 = 3초 폴링 · 충돌 배너/가려진 창에서 쉼 · 선택·표 칸 초점 지키기) · 세 화면 모두 실시간 연결(SSE)이 살아 있으면 폴링은 15초 안전망(페이지 ae76948) | ● | ● | ● |
| `nexa-doc.js` 의 `history` | 실행 취소·다시 실행(snapshot · undo · redo · 밖의 변경을 받을 때 봉인 - 기록 항목 = 문자열 또는 `{b, sel?, a?}` - DR-P14 · PG-109) - ae20ef2 세 편집기(페이지 고유 = 선택 기억 · 슬라이드의 끌기·글 편집 기록 자리는 그대로) | ● | ● | ● |
| `nexa-objects.js` | 개체 조작(고르기·이동·크기·복제·지우기 계산 + attach - DR-P14 · PG-112) - a522140 페이지 개체 · a838578 시트 그림 · 7870eee 슬라이드 요소 고르기 · 이동(PG-112 ⑦⑧ 1단계 · a4a9703 2단계 크기 조절 - attach 의 `o.resizeRect(id, start, handle, dx, dy, e)` 훅으로 화면이 크기 계산을 줌(없으면 공용 식 - 시트 · 페이지 그대로) · 선 끝점 p1 · p2 도 공용(endRect 훅) - studio.js onDown 이 슬라이드 고유(팬 · 그리기 · 링크 · 서식 복사 · 표 · 범위 선택)를 가른 뒤 요소 · 손잡이 누름만 `e._nxMove` 로 넘김 · 옛 길과 `nexa-objAttach` 스위치는 0.25.233 에서 지움 - PG-112 ⑨ · DP-P134) · 끄는 중 개체 키 무시 `dragging()`(8914ddd · DP-P75) · **겹침 순서 훅 `order(how, ids)`**(how = front · fwd · bwd · back) - 공용 onKey 가 Ctrl+] · Ctrl+[ (Alt = 맨 앞 · 맨 뒤 · e.code BracketRight/Left 도 받음)를 잠기지 않은 고른 개체로 부른다. 페이지 = objOrder(여럿이면 서로의 순서 유지 · 바뀔 것 없으면 그대로 · drawObjects 가 레이어마다 DOM 을 목록 순서로 다시 놓음) · 시트 = NexaSheetSide.drawOrder(S.drawSel)(36661ba · 3b10e9f · 0.25.144). 슬라이드 요소는 계산 함수만(axisLock · guideSnap · resize · resizeRot · inBox · nudge · rotator) - 이벤트 배선(attach)은 아직 화면 고유 · 개체 글 그 자리 편집 열쇠 `textKey` · 넣을지 `textResult`(0.25.230 · PG-129 - 시트 도형 글) | ● (계산) | ● | ● |
| `nexa-clip.js` 의 `shot*` | 미리보기를 이미지로 복사(PG-189 · 0.25.236) - `shotItems(o)` = 오른쪽 메뉴 두 항목(`SHOT.full` '선명한 이미지로 복사(100%)' · `SHOT.thumb` '썸네일 이미지로 복사(보이는 크기)') · `shotCopy(o, which)` = 메뉴 누름 안에서 `navigator.clipboard.write` 에 PNG Promise 를 넘김(o = `{make, full, shown, say}`) · `shotSize` · `scalePng`(절반씩 줄임) · `pagePx(box mm)` · `shotFetch({base, body, w, h, flush})` = 저장 뒤 서버 `/api/clip-png`(슬라이드 `whole: true` → slide.html 그 장 전체 · 페이지 `{page, box}` → `page.html?print=1&shot=<쪽>` - 범위 밖 · 실패는 흰 판 + 까닭 `shotBlank`) | ● 썸네일 · #vpPng(렌더 PNG) | - (미리보기 없음) | ● 쪽 레일 |
| `nexa-table.js` | 공통 표 계산(PG-134 · DR-P22 - 화면 고유 배선은 각 화면) - 격자 배치 · 범위 넓히기 · 병합 보정 · 줄 옮기기 · 고르게(evenSizes) · **칸 선 걸 변 `cellBoxes(cells, merges)` · `borderSides(boxes, where)`**(where = box · inner · all · top · bottom · left · right - 합친 칸은 왼쪽 위 칸 · 바깥은 상자 끝 · 0.25.238 - 슬라이드 셀 모드 ▢▾ '선 적용' · 페이지 setCellBordersX) · **칸 나누기 · 행 정렬 `gridBoxes(nr, nc, merges)` · `splitCell(grid, r, c, n, m)`(조각 · 새 병합 · 옛 줄 → 새 줄 rowAt/colAt) · `sortRows(rows, col, opt)`**(0.25.239 - 슬라이드 cellSplitAsk · cellSort · 페이지 tSplitCell · tableSort) | ● ▢▾ 선 적용 · 병합 · 줄 옮기기 | ● 병합 · 범위 | ● 표 메뉴 · 테두리 |

**동작 기준표 - 개체 조작·다시 읽기**(DR-P14 · 2026-11-27 · 시험 = page_ui_test 개체 조작 · sheetx_test 그림 단계):

| 동작 | 기준(공용) | 페이지 개체 | 시트 그림 | 슬라이드 요소 |
|---|---|---|---|---|
| 손잡이 | 8방향(`.nx-h[data-nxh=nw…w]`) - 맞은편이 고정 · 변 손잡이는 한쪽 길이만 | ● (선 도형은 se 하나) | ● (se = `#drawHandle`, 상자 `#drawHandles`) · **모서리는 늘 비율 유지, Shift 로 풀기** | 8방향(`#ov .hd[data-h]`) - 그림·아이콘 모서리는 늘 비율 유지 · Shift 로 풀기 / 도형·글 상자는 Shift = 비율 유지(DP-P21 · 공용 attach + resizeRect 훅 a4a9703 - 계산식 resizeEdges 그대로 · 손잡이 위 Shift 는 고르기 아님 · 선 끝점은 옛 길) |
| 여럿 고르기 | Shift/Ctrl+누르기로 더하기 · 같이 끌기 | ● | ● | ● (공용 attach - 7870eee · 시험 slidedrag · slideattach) |
| 여럿 고른 것 중 하나를 누르기만 | 그것만 남는다(DP-P20 - PowerPoint 와 같음), 끌면 모두 같이 | ● | 공용 기준(시험 없음) | ● (f4fa1c6 - 공용 기준 함수 · 오른쪽 클릭은 여럿 유지 · 시험 slidedrag_test) |
| 화살표 | 한 걸음 / Shift 큰 걸음만(Ctrl · Alt+화살표는 옮기지 않음 - DR-P32) | 0.5mm / 5mm | 1px / 8px(셀 커서는 그대로) | 1px / 8px(공용 attach 키 - 1603708 · 옛 Ctrl/Alt+화살표 1px 없앰 · 시험 slidedrag · slideattach) |
| Ctrl+D | 복제하고 새 것을 고른다 · 거리 = 화면별 격자 두 칸(DR-P30) | +2mm | +16px(그림을 골랐을 때만 - 아니면 아래로 채우기) | +16px(공용 attach 키 → dupEl - 1603708) |
| Ctrl+C · X · V · A | 개체를 고른 채 복사 · 잘라내기(잠긴 것은 남음) · 붙여넣기(거듭 붙이면 n 번째만큼 어긋남) · 모두 고르기(DR-P31) - attach 가 document capture 의 copy · cut · paste **이벤트**를 받고 클립보드에 text/plain = 실제 글(표 = 탭 구분) · text/html = `<div data-nexa-clip>` 표식 + 내용 · image/png(DR-P45 · navigator.clipboard.write) · 사본은 localStorage `nexa-clip` · 붙여넣기 = 같은 종류 화면은 o.paste · 다른 종류는 공용 형식(portable)으로 o.pasteForeign(DR-P31 개정) · Ctrl+Shift+V = o.pasteText · Ctrl+Alt+V = NexaClip.special(DR-P44) · 글 편집 중 · 입력칸은 글로(0.25.196) · 받을 자리는 o.keys(없으면 입력칸 · 대화 상자만 막음) | ● 2mm × n · 매인 문단이 없어졌으면 첫 블록에 | ● 16px × n(셀 클립보드 · 셀 전체 선택으로 가지 않음) | ● 16px × n · 오른쪽 메뉴 · Ctrl+G(묶기)는 슬라이드만 |
| Shift 끌기 | 한 축으로만 | ● | 공용 기준(같은 코드, 시험 없음) | ● (DP-P21 - 예전 Shift = 격자 끄기는 Ctrl 로 · 시험 slidedrag_test) |
| Ctrl 끌기 | (슬라이드) 격자 8px·스마트 가이드 끄기 = 자유 이동 | - | - | ● |
| Esc · Delete | 고르기 풀기 · 고른 것 지우기(실행 취소 한 번 = 조작 한 번) · 입력칸 · 본문 편집기 · 대화 상자에서는 개체 키를 받지 않음(c1adb90 - 시험 page_ui_test '가드') | ● | ● | ● (Delete/Backspace = 공용 attach 키 → delEl - 1603708 · 발표 · 넣기 창 · 도움말 · 입력칸 · 글 편집 · 고르기 모드에서는 받지 않음 · 표 칸을 고른 중이면 칸 글 지우기(onKey) · Esc 는 onKey: 서식 복사 → 메모 → 칸 → 선택) |
| 끌기 시작 | 화면 3px 넘게 움직여야 끌기 | 공용 기준(시험 없음) | ● | ● (이동 · 크기 = 공용 attach - 7870eee · a4a9703 · 선 끝점 · 범위 선택 = studio.js onMove 화면 3px) |
| 끌기 안내선 · 붙음 | **공통화 9단계**(bundle65 · 2e974b9 · 끄는 중에는 개체 키를 받지 않음 - DP-P75): 공용 `attach` 옵션 `guides(ids) → {x, y}` · `box(id)`(목표선과 같은 좌표 공간 - 페이지는 종이 mm 감싸는 상자) · `showGuides(lines | null)` - 이동 끌기에서만 · 끄는 중 Ctrl/Meta = 안 붙음 · 놓으면 지움 · 안내선 `.nx-guide`(nexa-shell.css · 페이지 #paper · 시트 #gridIn) · 슬라이드는 자체 onMove 가 같은 guideSnap. `NexaObjects.guideSnap(상자, {x:[목표선], y:[목표선]}, 허용)` - 움직이는 (묶음) 상자의 왼쪽·가운데·오른쪽(위·가운데·아래)을 허용 범위(슬라이드 6/scale+2) 안의 가장 가까운 목표선에 · 격자 붙음 뒤에 · Shift 로 잠긴 축은 안 붙음 · Ctrl = 격자 · 안내선 끄기. **공통화 8단계 계획**(bundle63 · 350d6e1 = 첫 조각): ① 안내선 계산(끝) → ② 크기 계산 한 길 → ③ `attach` 로 배선 · 남기는 슬라이드 고유: 범위 선택 · 선 끝점 · 표 · 묶음(자식 비율) · 회귀 그물 = slidedrag zguide(실제 마우스 · main 과 같은 좌표) | ● attach(다른 개체 + 본문 영역 · 0.25.128) | ● attach(다른 그림·도형 · 0.25.128) | ● 계산만 공용(0.25.127) |
| 맞춤 안내선 · 맞춤 줄 | **0.26.57**(2cddf1c · 750ed8d · 4653942 · ff5efd9 · DP-P200): 공용 nexa-objects `resizeSnap`(크기 조절 때 끄는 변만 목표선에 - 격자 뒤 · 비율 유지면 한 축 · 돌린 개체 · 선 · Ctrl 제외 · 같은 크기 표시 `.nx-guide.eq`) · `gapSnap`(같은 간격 `.nx-guide.gap` - 가까운 40개 · 가장자리 목표와 더 가까운 쪽 하나) · `targetsOf` · `lineSpan`(선은 두 상자 사이 범위만 · 틀 선은 전체) · `guideHtml`(선은 층 바로 아래 · 표시 `.nx-gmarks`) · `guidesOn`(옵션 `nexa-guides` - 끌기 시작 때 한 번 읽음 · 끄면 격자만) · 축마다 가장 가까운 하나. 맞춤 = `alignWhy` · `alignPlan` + `NexaShape.alignRow`(맞춤 6 + 간격 같게 2 · 하나 = 틀 기준 · 둘 이상 = 둘레 상자 · 토글 `nexa-alignTo:<편집기>` - 저장은 document capture 단계 · 실행 취소 단계 없음) · 메뉴 '맞춤 ›' · 기능 찾기 `align:l|c|r|t|m|b|dx|dy` | ● 같은 쪽 개체 + 본문 위 · 가운데 · 아래 · 쪽 가운데 세로선 · 문단 기준(rel para) 개체 · 선은 뺌(DP-P200 결정 대기) | ● 다른 그림 · 도형 · 하나 고름 맞춤은 꺼짐(틀 없음 + 까닭) | ● `slideTargets` 한 함수(공용 배선 · 표 끌기 옛 길 · 안전 여백 64 · 묶음 자식 상자 · 돌린 요소 감싸는 상자) |
| 표 범위 고르기 | `S.csel {tid, ids}` 하나 - 표 바깥 가장자리(왼쪽 22px 행 · 위쪽 14px 열 · 모서리 표) · 끌기 · Shift · 키(DP-P47) | ● | (시트는 격자 범위 - 따로) | - |
| 오른쪽 메뉴 묶음 | 공용 `openMenu` 항목 `{label, sub:[…]}` - 단추에 `data-sub` · › 표시, 누르면 같은 자리(left/top 그대로)에서 `[‹ 이름, -, …sub]` 로 바뀌고 '‹ 이름'으로 원래 메뉴(a0248a2). 꺼짐 · ✓ 은 하위에서도 같다. Esc = 그 메뉴만 닫는다(window 캡처 · stopImmediatePropagation - 화면의 다른 Esc 동작으로 안 넘김 · 메뉴 안 입력 칸의 Esc 는 그 칸 몫) · 하위는 누른 묶음 단추의 높이에서(아래가 모자라면 화면 안으로) · **Esc 뒤 훅**(bundle60 · 4b118ec): `NexaShell.create({menuAfterEsc})` - Esc 로 닫은 직후 부른다(없으면 아무 일 없음) · 시트는 초점이 body 이고 편집 중이 아니면 `focusGrid()`(오른쪽 클릭이 초점을 body 로 떨어뜨려 화살표가 셀로 안 가던 것 · 단추 · 입력 칸에 초점이 있으면 손대지 않음) · 페이지 · 슬라이드는 훅 없음 · **키 이동**(bundle59 · 6c89ade): 같은 window 캡처 onKey 에서 ↓ ↑(켜진 `button[data-i]` 사이 · 끝에서 돎 · 짚은 단추 `.kb` = hover 바탕) · Home/End · Enter(click) · →(묶음 열고 첫 항목) · ←('‹' 로 돌아가 나온 묶음을 짚음) - Enter · ← · → · Home · End 는 짚은 뒤에만(아니면 화면 몫) · 수식 키 · isComposing · 메뉴 안 입력 칸이면 안 받음 · 단추가 없는 메뉴(html 만)는 안 받음 · **예외 - 페이지 [표] 격자**(DP-P67 · 6c9b55c): 격자 항목의 bind 가 같은 window 캡처에 먼저 걸려 짚은 항목(.kb)이 없는 동안 화살표 = 격자 크기 · Enter = 넣기를 먼저 받고, 맨 아래 행의 ↓ 는 넘겨 공용 키가 아래 항목을 짚는다(그 뒤로는 공용 그대로 · Esc 는 늘 공용) · 색 창(NexaColor) · ⋯ 넘침 창은 openMenu 가 아니라 해당 없음 | ● (표 칸 메뉴 - 묶음 5개) | ● (쓰지 않음 - 그대로) | ● (쓰지 않음 - 그대로) |
| 개체 글 그 자리 편집 | 열쇠 `NexaObjects.textKey(e, multi)` - Enter = 줄바꿈(여러 줄 글) · Ctrl/Cmd+Enter · Esc · 밖을 누르기 = 넣기 · 한글 조합 중에는 조합만 / 넣을지 `textResult(old, next)` - 같으면 모형을 고치지 않음(헛저장 · 빈 실행 취소 없음) · 공백만 = 글 지움 | ● (글 상자 · 도형 안 글 = nexa-text 편집기 - 치는 대로 들어감) | ● (0.25.230 · PG-129 - 도형을 두 번 누르면 도형 자리 textarea `#shapeEd` · 회전 · 확대 따름 · 선 · 화살표는 속성 탭) | ● (글 편집 `endEdit(true)` - Esc 도 넣기) |
| 회전 손잡이 | `NexaObjects.rotator({find, target, show, commit, cancel})` · 각도 `rotAngle`(위쪽 0 · 시계 방향 · 0/90/180/270 ±3° 붙음 · Shift 15°) · Esc = 그만(값 그대로 · 고르기 유지) - 화면은 어댑터만(ae2dee8) | ● (`.pg-rot` · 글 뒤 개체 손잡이 넘겨받기는 따로) | ● (`#drawHandles .drw-rot` · 손잡이 상자도 같이 돎) | ● (`#ov .hdrot` · `.selrot` 가 요소와 같이 돎 · 돌린 요소 크기 조절은 요소 축 기준 - d5a3ede) |
| 도형 속성 칸 | `NexaShape.rows(o, {unit, tokens, lwUnit, no, only})` · `bind(host, {target, set, color, groups})` - 칸 순서 채움 → 채움 투명도 → 선 → 선 색 → 선 굵기 → 굵기 숫자 → 선 투명도 → 회전 → 모서리 → 그림자 · 표식 `data-ns` + `data-v` · [색…] `data-ns-more` · 색을 바꿔도 투명도 유지(9876a8e) · `o.fillOther` = 꺼진 '그라데이션' 단추 · 폼 모양 `.pp`/`.pseg` 는 nexa-shell.css(세 화면) · **공통화 6단계**(bundle61 · 9d1e4a8): 슬라이드 면·테두리 = `rows(toShape(el), {unit:'px', lwUnit:'px', no:[rot, radius, lalpha, (선 없는 종류) line, shadow]})` + 슬라이드 모서리 토큰 select + `rows(.., {only:[shadow]})` · 같은 종류 모두(잠김 제외)에 `fromShape(x, fn(toShape(x)))` · 색 창 = `S.tokens.groups` · **공통화 7단계**(bundle62 · 2c0d627): 슬라이드 선·화살표 절 = `rows(toShape(el), {unit:'px', lwUnit:'px', lw0:2, no:['lalpha']})` + 슬라이드 고유 머리 seg(`lw0` = 굵기를 적지 않았을 때의 값 · 안 주면 1) · 숫자 칸 Enter(949bd4e · 9e0cc13): #tab-props keydown 에서 input[type=number] Enter → preventDefault · stopPropagation · blur(문서 Enter 단축키로 새면 글 편집이 열려 다음 누름이 먹혔다) · **크기 · 순서 칸**(0.26.56 · 1465b0e · DP-P199): `sizeRows`(가로 🔗 세로 · 그림 = 배율 % · 원본 크기 · [원래 크기] · 원본 미확인이면 배율 끔) · `bindSize`(치는 동안 따라 보이기) · `lockOn`/`setLock`(`nexa-sizelock:<편집기>:<종류>` · 그림 기본 켬) · `lockedSize` · `orderRow`/`orderCan`/`orderIcon`(겹친 사각형 SVG 4개 · title = 이름 + 단축키 · 메뉴 orderItems 도 같은 그림) · 맞춤 줄 `alignRow`(0.26.57 - 위 '맞춤 안내선 · 맞춤 줄') · 문서 JSON 그대로 · 남은 차이: ~~슬라이드 굵기 px~~(0.26.58 · 0857654 - 보이기 pt · 저장 px · `lwPt`/`lwPx` 같은 pt 면 옛 px 그대로) · 선 투명도 없음 · 회전은 위치·크기 절 · 모서리 토큰 · 서식 줄 · 효과는 슬라이드 고유 · 차트 계열 색 = 공용 `seriesRow`/`seriesColors`(0.26.58 · d5f125b - 슬라이드 `data-sercolor` · 시트 `data-d="c-color"` · 값은 `colors` 그대로) · 2단계 후보 = PG-230 | ● (mm · 순서 `data-po-ord` · 옛 순서 = '글과의 관계' · 글자처럼 그림은 크기 묶음 없음) | ● (px · 🔗 = `label.nx-lock`) | ● 면·테두리 · 선(px · 0.25.125 · 0.25.126) · 크기 · 자르기 · 투명도 · 대체 텍스트 칸(0.26.56) |
| 개체 오른쪽 메뉴 | `NexaShape.menu(o, {title, dup, del, order, set, rotate, extra, props})` - 머리 → 복제 · 지우기 → 순서 4 → 채움 → 선 → 회전 · 그림자 → 화면 고유(extra) → 속성…(1f8ecf7 · 8604a0f) · 지우기 바로 뒤 **잠금 / 잠금 풀기**(`a.lock` · 0.26.58 - 잠기면 복제 · 지우기 · 잠금 말고 꺼짐) · 회전 묶음에 좌우 · 상하 뒤집기(0.26.59 · `rotItems` 넷째 인자) | ● | ● | ● (`toShape`/`fromShape` - 손대지 않은 그라데이션 · 그림자 객체 · 모서리 토큰은 그대로 · 잠긴 요소는 지우기 없음) |
| 개체 잠금 | **0.26.58**(c1814d4 · DP-P201): 세 편집기 같은 필드 `locked: true`(없으면 안 잠김 · 내보내기 그대로) · 공용 `NexaShape.lockBtn`(패널 머리 오른쪽 `button.nx-lockb[data-nx-lockb]` · aria-pressed) · `lockPanel`(자물쇠 · 복사 · `data-nx-keep` 만 남기고 칸 끔) · 메뉴 `lockItem` · 기능 찾기 `lockCommand`(id `lock`) · 공용 attach 가 고른 잠긴 개체에 `nx-locked`(손잡이 감춤 · 점선) · 붙여넣기 · 복제 사본은 `NexaObjects.unlocked`(0.26.59 · 84ee696 - 같은 종류 · 다른 화면 · 잘라 붙이기 · moveIn) · 알려진 차이: 모서리 토큰 · 슬라이드 id 편집은 통일에서 뺌(DP-P201) | ● changeObj/changeObjs 가드(메뉴 · 패널 · 회전 · 순서 · 원래 크기) · 맞춤 · 순서 대상에서 뺌 · 잠긴 글 상자는 고르기 | ● drawDelete · drawEdit · drawChange · drawOrder 가드 · 도형 글 편집 막음 · 맞춤에서 뺌 · `drawLock` | ● `toggleLock` 한 함수(서식 줄 🔒 `data-f="lock"` · 패널 · 메뉴 · 기능 찾기) · 여럿 고름은 `editEls`(안 잠긴 것만 - ebd9588) · 모두 잠김이면 패널 칸 · 서식 줄 바꾸는 단추 끔 |
| 회전 · 뒤집기 대상 | **0.26.59**(0bfc0f7 · 2331add · a581e2b · 6c34a5b · 84ee696 · DP-P202): 공용 `NexaShape.canTurn`(있음 · 안 잠김 · 선 · 화살표 아님 · 차트 아님) - `apply` rot · flipH · flipV 가 이 판정으로 막음 · 공용 `rotRow`(회전(°) + `.nx-flip-b[data-flip]` H · V · 대상 없으면 opt.disabled) · `flipCommands`(기능 찾기 `flipH` · `flipV`) · 그리기 차례 rotate → scaleX(-1) → scaleY(-1)(render.js 와 같음 · 좌우는 글을 되돌림 · 상하는 글도 뒤집힘) · 잠긴 요소 하나만 고르면 메뉴에 회전 · 그림자 묶음 없음(DP-P202) | ● `flIds` · 회전 손잡이 canTurn · 바깥 상자 rotate + 안쪽 그림 scale(손잡이 그대로) · DOCX `a:xfrm` flipH/flipV 왕복 | ● 그림 `rot`(0bfc0f7) · `flipIds` · 여럿 고른 패널 rotRow(84ee696) · `drwXf` · XLSX 그림 `xfrm rot` · 45°~134° · 225°~314° 앵커 교체 · `_pic_unrot` | ● `TURNABLE`(= ROTATABLE && 안 잠김) - 패널 ⇋⇅ · 회전 칸(여럿이면 TURNABLE 전부 · '섞임'도 그 대상 - 6c34a5b) · 서식 줄 ↻ ▾ · 오른쪽 메뉴(some) · 기능 찾기 |
| 개체 링크 | **0.26.61**(65b7f9d · 3931576 · 832a0d0 · DP-P203): 세 편집기 같은 필드 `link`(글 · 없으면 뺌 · 내보내기 글 그대로) · 공용 `NexaShape.linkSafe`(http(s) · mailto · `#대상`만 · `www.` → `https://` · javascript:/data:/file: 등 "") · `linkWhy(값, check)`(못 쓰는 꼴 = `LINK_BAD` · 없는 대상 = 화면 check 의 까닭) · `setLink`(빈 값 = 키 삭제 · 시트 연결 객체는 그대로) · `canLink`(선 · 화살표 · 차트 아님) · `linkRow`(`input[data-nx-link]` + [열기] `button[data-nx-linkopen][data-nx-keep]`) · `bindLink`(change 캡처 - 막을 값이면 알림 + 칸 되돌림 · set 이 없으면(슬라이드 data-k) 막기만 · 잠긴 개체는 되돌림) · `linkOpen`(주소 = 새 창 noopener · `#` = go) · `linkClick`(Ctrl/⌘+누르기 = 열기 · Shift · Alt 는 전처럼) · `linkTip` · `linkCommand`(기능 찾기 id `objLink` "개체 링크…") · 없는 #대상은 저장 전 거절 · 이미 저장된 값 · 가져오기 · 붙여넣기 값은 그대로(열 때 알림 "열 수 없는 링크: …") | ● 그림 · 도형 · 글 상자(`objects[].link`) · check = `P.refTarget`(#책갈피 · #블록 id) "그런 책갈피 · 제목이 없습니다" · 열기 goRef · page-render `data-link` · page_doc 검사 · DOCX `wp:docPr` 안 `a:hlinkClick` 왕복 | ● 그림 · 닫힌 도형(`drawings[].link` · 하나 고를 때만) · check = `drawLinkWhy`(`hrefCell` - #탭!A1 · #A1 · #이름) "그런 탭 · 칸이 없습니다" · 열기 followHref · sheet_doc 검사 · XLSX `xdr:cNvPr` 안 `a:hlinkClick` · 가져오기 `_pic_link`(그림 길만 - PG-234) · 탭 이름 바꾸기 renameRefs 에 아직 없음(PG-234) | ● 요소 `link`(전과 같은 칸 `data-k="link"` → 공용 linkRow) · check = `slideLinkWhy`(#번호 · #슬라이드 id) "그런 슬라이드가 없습니다" · 서식 줄 메뉴 같은 검사 · 차트에도 칸 · PPTX 그대로 |
| 밖의 변경 다시 읽기 직전 확인 | `NexaDoc.stillChanged` - 서버에 더 묻지 않는다. 방금 끝난 내 저장(1.5초 안, `S.savedAt`)이면 다시 읽지 않고 잠시 뒤 한 번 다시 확인 · 판 "0"·없음(지워진 문서)은 읽지 않음 | (페이지는 자체 저장 흐름) | ● | ● |
| 미리보기 이미지로 복사 | 오른쪽 클릭 두 항목 · 100% = 서버 헤드리스 Chrome 이 저장된 문서를 찍음 · 썸네일 = 보이는 크기로 줄임 · 공용 `NexaClip.shot*`(PG-189 · 시험 shot_test · previewshot) | ● 쪽 레일(쪽 크기 96dpi) | - (시트는 미리보기 없음) | ● 썸네일 · 렌더 칸(1280 × 720) |

- 저장·실행 취소·밖의 변경 따라가기(page.js 의 save · sealUndo · poll)는 studio.js·sheet.js 와 뼈대가 같다 → `nexa-shell.js` 에 `createDoc({load, dump, merge, onExternal})` 로 올리고 세 화면이 쓴다. 실시간 연결(nexa-live)·함께 보는 사람도 그때 페이지에 붙는다.
  ~~지금(2026-11-27): 아직 page.js 안에 있다(`save` · `sealUndo` · 밖의 변경 따라가기) - `nexa-shell.js` 는 api·toast·상태·배너·메뉴까지(PG-010).~~ → 2026-11-29 `nexa-shell.js` 대신 `nexa-doc.js` 하나로 세 편집기 공용(저장 saver · 따라가기 follower · 실행 취소 history · readMark · stillChanged - DR-P14 · PG-109 2~4차) · 불러오기 `NexaDoc.read` · `accept`(91f4b53 · 0.25.136) · 페이지 실시간 연결(ae76948).
- 서식 막대 중 글자 서식 단추는 `nexa-format.js` 로 뽑았다(b01a5cb - 페이지 `#fmtMarks` · 슬라이드 `#ftb`). 문단·스타일·글꼴/색 단추는 아직 page.js bindTools 안에 있고, 시트 셀은 nexa-text 를 쓰지 않는다.
- PG-108 1차(끝): 슬라이드 글·도형 글·표 칸 편집이 nexa-text(studio.js `richEdit` - `Render.runs` 표기 → runs, 저장은 전과 같은 표기 글 · 손대지 않은 줄은 원문 그대로)이고, 편집 중 서식 줄이 있다(eae1b41). 글머리·코드 요소는 원문 편집, 시트 셀은 nexa-text 를 쓰지 않는다.
