/* nexa-slide 영어 표시 사전 - 옵션 창(nexa-prefs.js · .nxp-back)과 그 진입점(⋯ 더보기 · ☰ 메뉴의 "옵션…" · "옵션"). 형식은 en.js 머리 주석과 같다(docs/dev/i18n.md).
   시트 · 페이지는 번역 범위가 제한돼 있어 html 의 data-i18n-scope 에 .nxp-back 을 더했다. 항목 글(이름 · 설명 · 묶음)을 고치면 여기도 같이 - tests/nexa_prefs_check.js 가 빠진 것을 잡는다. */
(function () {
  const L = (window.NEXA_LOCALES = window.NEXA_LOCALES || {});
  const en = (L.en = L.en || { name: "English", dict: {}, patterns: [] });
  Object.assign(en.dict, {
    // ---- 창 뼈대 · 진입점
    "옵션…": "Options…", "옵션": "Options", "성능": "Performance", "공통": "Common", "변경 표시": "Show changes",  // 닫기 · 슬라이드 · 페이지 · 시트는 en.js 에 있다(같은 키를 두 파일에 두지 않는다)
    "끄면 그 기능을 쓰지 않아 화면이 가벼워집니다. 문서 내용 · 저장 · 내보내기 결과는 바뀌지 않습니다.": "Turning an item off skips that feature so the screen gets lighter. Document content, saving and export results do not change.",
    "모두 켜기(기본값)": "Turn all on (default)",
    // ---- 편집 탭(0.26.57)
    "맞춤 안내선": "Smart guides",
    "끄면 개체를 옮기거나 크기를 바꿀 때 이웃 개체 · 같은 간격 · 같은 크기에 달라붙지 않고 안내선도 뜨지 않습니다. 격자 맞춤은 그대로입니다(Ctrl 을 누른 채 끌면 늘 자유)": "Off: moving or resizing an object no longer snaps to neighboring objects, equal spacing or equal size, and no guides appear. Grid snapping stays (dragging with Ctrl is always free)",
    "다시 열면 적용": "Applies when reopened",
    "시트 · 고급(문제가 있을 때만 끄세요)": "Sheet · Advanced (turn off only if something is wrong)",
    // ---- 공통
    "복사할 때 그림도 함께 담기": "Include a picture when copying",
    "끄면 복사가 빨라집니다. 다른 프로그램에 그림으로 붙여넣을 수 없습니다": "Off: copying gets faster. You cannot paste into other programs as a picture",
    "끄면 저장할 때마다 변경 기록을 불러와 표시하지 않아 가벼워집니다. 밖에서 바뀐 곳의 파란 점선과 배지가 나오지 않습니다(변경 탭을 열면 목록은 봅니다)": "Off: the change log is not loaded and shown after every save, so it gets lighter. Blue dashed outlines and badges for outside changes do not appear (the list still shows when you open the Changes tab)",
    "함께 보는 사람 표시": "Show people viewing together",
    "끄면 다른 창이 고른 곳의 색 테두리 · 이름을 그리지 않아 가벼워집니다. 내 위치는 계속 보내므로 남에게는 내가 보입니다(머리줄의 '함께' 칩은 그대로)": "Off: colored outlines and names where other windows have a selection are not drawn, so it gets lighter. Your position is still sent, so others still see you (the 'together' chip in the header stays)",
    // ---- 슬라이드
    "저장할 때마다 자동 검사": "Check automatically on every save",
    "끄면 저장 뒤의 레이아웃 검사를 건너뛰어 가벼워집니다. 검사 결과는 [다시 검사]를 눌러야 새로 나옵니다(그 전 결과는 '지난 결과'로 표시)": "Off: the layout check after saving is skipped, so it gets lighter. Press [Check again] for new results (older results are marked as previous)",
    "편집 중 미리보기 바로 갱신": "Update thumbnails while editing",
    "끄면 고칠 때마다 왼쪽 미리보기를 다시 그리지 않고 편집이 멈춘 뒤 한 번에 그립니다. 슬라이드를 바꾸거나 저장하면 바로 맞춥니다": "Off: the left thumbnails are not redrawn on every edit but once after editing pauses. Switching slides or saving updates them at once",
    "넘침 예상 표시": "Show expected overflow",
    "끄면 글을 고치는 동안 상자 높이를 재지 않아 입력이 가벼워집니다. '넘침 예상' 안내가 나오지 않습니다(다음 편집부터)": "Off: the box height is not measured while you edit text, so typing gets lighter. The expected-overflow hint does not appear (from the next edit)",
    "코드 언어 이름표": "Code language label",
    "끄면 캔버스의 코드 블록 오른쪽 위 언어 이름표를 그리지 않습니다(⋯ 더보기의 같은 항목과 값을 같이 씁니다)": "Off: the language label at the top right of code blocks on the canvas is not drawn (shares its value with the same item in ⋯ More)",
    "지난 검사 결과입니다 - 저장할 때마다 자동 검사를 껐습니다(옵션). [다시 검사]로 새로 봅니다": "These are previous check results - checking on every save is off (Options). Press [Check again] for new results",
    "지난 검사 결과 - 저장할 때마다 자동 검사를 껐습니다(옵션)": "Previous check results - checking on every save is off (Options)",
    // ---- 페이지
    "쪽 미리보기 보이기": "Show page thumbnails",
    "끄면 왼쪽 쪽 미리보기를 숨기고 그리지 않아 가벼워집니다(⋯ 더보기 · Ctrl+Shift+\\ 와 값을 같이 씁니다)": "Off: the left page thumbnails are hidden and not drawn, so it gets lighter (shares its value with ⋯ More · Ctrl+Shift+\\)",
    "입력 중 쪽 미리보기 바로 갱신": "Update page thumbnails while typing",
    "끄면 글을 치는 동안 쪽 미리보기를 다시 그리지 않고 입력이 멈춘 뒤(3초) 한 번에 그립니다": "Off: page thumbnails are not redrawn while you type but once after typing pauses (3 seconds)",
    "글자 수 바로 세기": "Count characters as you type",
    "끄면 쪽 나눔마다 문서 전체 글자 수를 세지 않고 입력이 멈춘 뒤(1.5초) 셉니다. 쪽 수 표시는 그대로입니다": "Off: the whole document's character count is not recounted on every page layout but after typing pauses (1.5 seconds). The page count stays as is",
    // ---- 시트
    "선택 범위 합계 · 평균 · 개수 표시": "Show sum · average · count of the selection",
    "끄면 큰 범위를 고를 때 빨라집니다. 상태 줄에 합계가 나오지 않습니다": "Off: selecting large ranges gets faster. The status bar shows no sum",
    "함수 자동 완성 · 인수 도움말": "Function autocomplete · argument help",
    "끄면 수식을 칠 때 후보 목록과 인수 도움말 상자를 띄우지 않아 입력이 가벼워집니다. 수식 입력 · 칸 고르기 · F4 는 그대로입니다": "Off: no suggestion list or argument help box while you type a formula, so typing gets lighter. Formula entry, picking cells and F4 stay the same",
    "유효성 검사에 어긋난 칸 표시": "Mark cells that fail data validation",
    "끄면 다시 그릴 때마다 칸 값을 검사해 붉은 삼각형을 다는 일을 건너뜁니다. 입력할 때의 검사 · 경고와 ▼ 목록은 그대로입니다": "Off: cell values are not checked on every redraw to add the red triangle. Checks and warnings on entry and the ▼ list stay the same",
    "차트 바로 갱신": "Update charts right away",
    "끄면 칸을 고칠 때마다 차트를 다시 그리지 않고 편집이 멈춘 뒤(1.5초) 한 번에 그립니다. 차트를 옮기거나 크기를 바꾸면 바로 따라갑니다": "Off: charts are not redrawn on every cell edit but once after editing pauses (1.5 seconds). Moving or resizing a chart follows at once",
    "바뀐 칸만 다시 계산": "Recalculate only changed cells",
    "끄면 고칠 때마다 모든 수식을 처음부터 다시 계산합니다(느려짐). 계산 결과가 이상할 때 비교용으로만 끄세요": "Off: every formula is recalculated from scratch on each edit (slower). Turn off only to compare when results look wrong",
    "조건부 서식 빠른 판정": "Fast conditional formatting",
    "끄면 조건부 서식 규칙을 칸마다 새로 읽어 판정합니다(느려짐). 서식 결과가 이상할 때 비교용으로만 끄세요": "Off: conditional formatting rules are re-read for every cell (slower). Turn off only to compare when formatting looks wrong",
  });
})();
