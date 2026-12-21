/* nexa-slide 영어 표시 사전 - 단축키 도움말 창(#help · nexa-keys.js) 전용. i18n.js 가 #help 안의 글에만 이 사전을 먼저 본다(없으면 en.js 의 dict).
   '쪽' · '개체' · '다음 ·' 같은 짧은 낱말이 다른 화면 글에 새지 않게 따로 둔다. 키 = <kbd> 사이에서 잘린 글 조각(앞뒤 공백 뺌) - 표를 고치면 여기도 같이.
   시트 · 페이지는 이 창만 번역한다(html 의 data-i18n-scope="#help"). 누락 검사: tests/i18n_check.js. docs/dev/i18n.md */
(function () {
  const L = (window.NEXA_LOCALES = window.NEXA_LOCALES || {});
  const en = (L.en = L.en || { name: "English", dict: {}, patterns: [] });
  en.keys = Object.assign(en.keys || {}, {
    // ---- 세 화면에 같은 줄(NexaKeys.ROW)
    "즉시 저장 ·": "save now ·", "실행 취소 ·": "undo ·", "다시 실행": "redo",
    "요청 칸에서": "in the request box:", "모아 두기 ·": "queue ·", "바로 보내기 ·": "send now ·", "줄바꿈": "new line",
    "새 댓글 · 댓글 칸에서": "new comment · in a comment box:", "달기 ·": "post ·",
    "도움말": "Help", "이 도움말 · ☰ 메뉴의 [단축키] ·": "this help · [Shortcuts] in the ☰ menu ·",
    // ---- 시트
    "찾기 ·": "find ·", "바꾸기 ·": "replace ·", "다음 · Aa/ab/.* 토글 ·": "next · Aa/ab/.* toggles ·",
    "글자 서식": "Text format", "기울임 ·": "italic ·", "밑줄 ·": "underline ·", "취소선 ·": "strikethrough ·", "셀 서식 ·": "format cells ·",
    "전체 ·": "all ·", "열 전체 ·": "whole column ·", "첫 칸 ·": "first cell ·", "마지막 칸": "last cell",
    "아래로 ·": "down ·", "오른쪽으로 · 편집 중": "right · while editing:", "고른 범위에 채우기 ·": "fill the selected range ·", "오늘 날짜": "today's date", "오늘 날짜 ·": "today's date ·", "빠른 채우기 · 채운 뒤": "Flash Fill · after filling",
    "행 · 열": "Rows · columns", "행·열 전체를 고르고": "select whole rows or columns, then", "지우기 ·": "delete ·", "넣기 ·": "insert ·",
    "행 숨기기 ·": "hide rows ·", "열 숨기기": "hide columns",
    "삽입 ·": "insert ·", "삭제 - 행·열 전체를 골랐으면 바로, 아니면 셀 삽입/삭제 창(↑↓ 로 고르고 Enter) ·": "delete - right away if whole rows or columns are selected, otherwise the Insert/Delete cells dialog (↑↓ to choose, Enter) ·",
    "고른 뒤": "with a selection:", "복제 ·": "duplicate ·", "복사 · 잘라내기 · 붙여넣기 ·": "copy · cut · paste ·", "모두 고르기 ·": "select all ·", "뒤로(": "backward (", "를 더하면 맨 앞/맨 뒤) ·": "adds: to front / to back) ·", "선택 풀기": "clear the selection", "선택 풀기 · 도형을 두 번 누르면 그 자리에서 글 고치기(": "clear the selection · double-click a shape to edit its text in place (", "줄바꿈 ·": "new line ·", "또는 밖을 누르기 = 넣기 ·": "or click outside = apply ·", "도 넣기)": "also applies)",
    "시트 탭": "Sheet tabs", "펼치기/접기 · 입력줄에서": "expand/collapse · in the formula bar:", "다음 ·": "next ·", "+휠": "+wheel", "오른쪽 패널": "right panel",
    "수식 편집": "Formula editing", "참조 절대/상대 바꾸기(A1 → $A$1 → A$1 → $A1 → A1 · 고른 글이면 걸친 참조 모두) · 칸을 누르면 참조 넣기(참조 뒤에서 누르면 바꾸기) · 색 상자의 변을 끌면 옮기기 · 모서리 = 크기": "toggle absolute/relative reference (A1 → $A$1 → A$1 → $A1 → A1 · every reference in the selection) · click a cell to insert a reference (click after a reference to replace it) · drag a colored box edge to move it · a corner to resize",
    "계산": "Calculation", "지금 계산 ·": "calculate now ·", "시트 계산 ·": "calculate sheet ·", "전체 다시 계산 · 수식 편집 중": "full recalculation · while editing a formula", "고른 조각을 값으로": "replace the selected part with its value",
    // ---- 페이지
    "- 문서 전체 ·": "- whole document ·", "이전 · Aa/ab/.* 토글 ·": "previous · Aa/ab/.* toggles ·",
    "쪽": "Pages", "쪽 나누기 ·": "page break ·", "인쇄": "print",
    "개체": "Objects", "글 뒤로 보낸 개체는": "objects sent behind the text:", "+클릭으로 고르기 ·": "+click to select ·", "쪽 미리보기": "page thumbnails",
    // ---- 슬라이드(en.js 에 없던 조각)
    "- 덱 전체의 글·글머리·표·차트 라벨·노트. 글자 그대로 찾고 바꾼다": "- text, bullets, tables, chart labels and notes in the whole deck. Find and replace are literal",
    "복사 · 요소 클릭 또는": "copy · click an element or", "적용 · 서식 줄 🖌 두 번 클릭 = 여러 요소에 계속": "apply · double-click 🖌 on the format bar = keep applying to several elements",
    "그대로(개체 · 표) ·": "as is (objects · tables) ·", "글로 ·": "as text ·", "골라 붙여넣기(개체 · 표 / 그림 / 글)": "paste special (objects · tables / picture / text)",
    "노트 ·": "notes ·", "발표자 보기 ·": "presenter view ·", "펜 ·": "pen ·", "레이저 ·": "laser ·",
    "= 자유 ·": "= free ·", "= 가로·세로 한 축으로) · 크기 = 그림은 모서리에서 비율 유지(": "= one axis, horizontal or vertical) · resize = pictures keep their ratio from a corner (",
    "풀기), 도형은": "to release), shapes keep it with", "로 비율 유지 · 방향키 1px /": "· arrow keys 1px /",
  });
})();
